/*
 * A sheet's cells as the reader picks them: the cell a tap or an arrow key selects, its outline
 * with its letters and number lit, and the bar above the tabs that shows all of it, a long text,
 * a formula or a note included. Back while one is selected puts it down first.
 *
 * [grid] holds the sheet's blocks and [bar] is the cell bar; [host] is the sheet page: zoom() is
 * the sheet's zoom, probe the element that says how a box inside CSS zoom reads, bottomRoom()
 * keeps the sheet clear of the bar, place(k) draws a piece, and zoomedAt() is when a double tap
 * last zoomed. The page says which sheet is on show with showing(sheet).
 */
function vwSheetCells(grid, bar, host) {
  var current = null;
  var selected = null;

  /*
   * The cell a tapped element is in, as the sheet's row and column, or null. Given [x], where on
   * the screen the tap was: text that runs on over the empty cells beside its own is drawn inside
   * its own cell's td, and the cell under the finger is the one meant, as in Excel.
   */
  function cellOf(target, x) {
    var td = target && target.closest ? target.closest("td") : null;
    if (!td || !grid.contains(td)) return null;
    if (x !== undefined && target.closest(".vw-sp")) td = cellAcross(td.parentNode, x) || td;
    var tr = td.parentNode, table = tr.parentNode.closest ? tr.parentNode.closest("table") : null;
    var block = table && table.parentNode;
    if (!block || !current) return null;
    var r = +tr.getAttribute("data-r");
    var left = table.classList.contains("vw-tl");
    var rows = block.vwPiece !== undefined ? current.pieces[block.vwPiece].rows : current.heads;
    var index = td.cellIndex - (left && current.showHeads ? 1 : 0);
    var c = current.columnAt(r, left ? current.lefts : current.rights, rows, index);
    if (c < 0) return null;
    var merge = current.mergeAt(r, c);
    return merge ? { r: merge.top, c: merge.left, merge: merge } : { r: r, c: c, merge: null };
  }
  /* The td of row [tr] at [x] across the screen, or null */
  function cellAcross(tr, x) {
    // A box inside CSS zoom reads in the zoom's own px before Chromium 128, and in the page's since: see seen()
    var at = x * (host.probe.getBoundingClientRect().height / 100 || 1) / host.zoom();
    for (var i = 0; i < tr.cells.length; i++) {
      var box = tr.cells[i].getBoundingClientRect();
      if (tr.cells[i].tagName === "TD" && at >= box.left && at < box.right) return tr.cells[i];
    }
    return null;
  }
  window.vwCellOf = function (td) {
    var at = cellOf(td);
    return at ? columnName(at.c) + (at.r + 1) : null;
  };

  /* The block on the page holding row [r], the head or a piece, with that block's rows; or null */
  function blockOf(r) {
    if (current.head && current.heads.indexOf(r) >= 0) return [current.head, current.heads];
    var i = firstAtLeast(current.body, r);
    if (current.body[i] !== r) return null;
    for (var k = 0; k < current.pieces.length; k++) {
      var p = current.pieces[k];
      if (i >= p.from && i <= p.to) return p.block && p.block.parentNode === grid ? [p.block, p.rows] : null;
    }
    return null;
  }

  /* The td drawing a cell of the sheet on the page, or null where its piece is not drawn */
  function tdOf(r, c) {
    var found = blockOf(r);
    if (!found) return null;
    var left = current.lefts.indexOf(c) >= 0;
    var table = left ? found[0].vwLeft : found[0].vwRight;
    var tr = table && table.querySelector('tr[data-r="' + r + '"]');
    if (!tr) return null;
    var cells = current.cellsOf(r, left ? current.lefts : current.rights, found[1]);
    for (var k = 0; k < cells.length; k++) {
      if (cells[k][0] === c) return tr.cells[k + (left && current.showHeads ? 1 : 0)] || null;
    }
    return null;
  }
  window.vwCellAt = function (address) {
    var a = XLSX.utils.decode_cell(address);
    return tdOf(a.r, a.c);
  };

  /* The selected cell's outline, and its letters and number lit, on the page as it is now */
  var marked = [];

  function mark(on) {
    for (var i = 0; i < marked.length; i++) marked[i].classList.remove("vw-sel", "vw-lit");
    marked = [];
    if (!on || !selected) return;
    var td = tdOf(selected.r, selected.c);
    if (td) marked.push(td);
    var lastC = selected.merge ? selected.merge.e.c : selected.c;
    var lastR = selected.merge ? selected.merge.e.r : selected.r;
    if (current.head) {
      var letters = current.head.querySelectorAll(".vw-ch");
      for (var k = 0; k < letters.length; k++) {
        var c = XLSX.utils.decode_col(letters[k].getAttribute("data-n"));
        if (c >= selected.c && c <= lastC) marked.push(letters[k]);
      }
    }
    for (var r = selected.r; r <= lastR && r <= current.lastRow; r++) {
      var th = rowHeadOf(r);
      if (th) marked.push(th);
    }
    for (var j = 0; j < marked.length; j++) marked[j].classList.add(j === 0 && td ? "vw-sel" : "vw-lit");
  }

  /* The row number beside row [r], where it is drawn */
  function rowHeadOf(r) {
    var found = blockOf(r);
    var table = found && found[0].vwLeft;
    var tr = table && table.querySelector('tr[data-r="' + r + '"]');
    return tr && tr.cells[0] && tr.cells[0].classList.contains("vw-rh") ? tr.cells[0] : null;
  }

  function select(at) {
    if (selected) mark(false);
    selected = { sheet: current, r: at.r, c: at.c, merge: at.merge };
    mark(true);
    fillBar();
    vwFind.post("cover 1");
  }

  function clearSelection() {
    if (!selected) return;
    mark(false);
    selected = null;
    bar.hidden = true;
    host.bottomRoom();
    vwFind.post("cover 0");
  }

  /* Back while a cell is selected puts the selection down first, as the app asks: see PortMessage.Covered */
  window.vwPageCommand = function (msg) {
    if (msg === "x") clearSelection();
    else vwSheetCommand(msg);
  };

  var addressEl = bar.querySelector(".vw-cb-address");
  var valueEl = bar.querySelector(".vw-cb-value");
  var moreEl = bar.querySelector(".vw-cb-more");

  function line(cls, label, text) {
    var div = document.createElement("div");
    div.className = cls;
    if (label) {
      var b = document.createElement("span");
      b.className = "vw-cb-label";
      b.textContent = label;
      div.appendChild(b);
    }
    div.appendChild(document.createTextNode(text));
    return div;
  }

  /* Where a selection's value is: a merge's first cell, which may be in a hidden row or column */
  function home(at) {
    return at.merge ? { r: at.merge.s.r, c: at.merge.s.c } : at;
  }

  function fillBar() {
    var sheet = current, at = selected, first = home(at);
    var cell = sheet.cell(first.r, first.c);
    var address = columnName(first.c) + (first.r + 1);
    if (at.merge) address += ":" + columnName(at.merge.e.c) + (at.merge.e.r + 1);
    addressEl.textContent = address;
    var text = sheet.text(cell);
    valueEl.textContent = text;
    valueEl.classList.toggle("vw-cb-none", !text);
    if (!text) valueEl.textContent = "Empty";
    moreEl.textContent = "";
    if (cell && cell.f) moreEl.appendChild(line("vw-cb-formula", "", "=" + cell.f));
    else if (cell && !sheet.written && (cell.t === "n" || cell.t === "d") && cell.v !== undefined) {
      // What the number is, to Excel's 15 digits, where its format shows less of it, as Excel's formula
      // bar does. A CSV has no formats, and what it wrote is all there is.
      var raw = cell.t === "d" && cell.v instanceof Date ? dateValue(cell.v)
        : String(typeof cell.v === "number" ? Number(cell.v.toPrecision(15)) : cell.v);
      if (raw !== text && !(cell.v instanceof Date && text.charAt(0) === "-")) moreEl.appendChild(line("vw-cb-raw", "", raw));
    }
    if (cell && cell.l && cell.l.Target) moreEl.appendChild(line("vw-cb-link", "Link ", String(cell.l.Target)));
    if (cell && cell.c) {
      cell.c.forEach(function (note) {
        var who = note.a && note.a !== "sheetjsghost" ? note.a + ": " : "";
        moreEl.appendChild(line("vw-cb-note", note.T ? "Comment " : "Note ", who + (note.t || "")));
      });
    }
    bar.hidden = false;
    host.bottomRoom();
  }

  bar.querySelector(".vw-cb-close").onclick = clearSelection;
  bar.querySelector(".vw-cb-copy").onclick = function () {
    if (!selected) return;
    var text = current.text(current.cell(home(selected).r, home(selected).c));
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.className = "vw-copy";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    if (!ok && navigator.clipboard) navigator.clipboard.writeText(text).catch(function () {});
    var button = this;
    button.classList.add("vw-done");
    setTimeout(function () { button.classList.remove("vw-done"); }, 1200);
  };

  /*
   * Where across the screen a click's finger was, or undefined. A click no finger made, as
   * TalkBack's double tap or another accessibility click makes, carries 0 or the middle of what it
   * clicked, so only a click just after a pointer let go at about its place has a place to trust.
   */
  var lastUp = null;
  document.addEventListener("pointerup", function (e) {
    lastUp = { x: e.clientX, y: e.clientY, t: Date.now() };
  }, true);
  function fingerX(e) {
    var near = lastUp && Date.now() - lastUp.t < CLICK_AFTER_UP_MS &&
      Math.abs(e.clientX - lastUp.x) + Math.abs(e.clientY - lastUp.y) < CLICK_AFTER_UP_SLOP;
    return near ? e.clientX : undefined;
  }

  grid.addEventListener("click", function (e) {
    // A tap on a cell's link picks the cell, whose bar then shows the link's address
    var link = e.target.closest && e.target.closest("a");
    if (link) e.preventDefault();
    // The second tap of a double tap, which zoomed: see putBack
    if (Date.now() - host.zoomedAt() < DOUBLE_TAP_GAP_MS) return;
    var at = cellOf(e.target, fingerX(e));
    if (!at) return;
    if (selected && selected.r === at.r && selected.c === at.c) return;
    select(at);
  });

  /* Keys, for a phone with a keyboard: the arrows move the selection, Escape puts it down */
  document.addEventListener("keydown", function (e) {
    if (!selected || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "Escape") { clearSelection(); return; }
    var step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
    if (!step) return;
    if (current.style.rtl) step[1] = -step[1];
    var r = selected.r, c = selected.c;
    if (step[0]) {
      var ri = firstAtLeast(current.rows, (step[0] > 0 && selected.merge ? selected.merge.e.r : r)) + step[0];
      if (ri < 0 || ri >= current.rows.length) return;
      r = current.rows[ri];
    } else {
      var ci = firstAtLeast(current.cols, (step[1] > 0 && selected.merge ? selected.merge.e.c : c)) + step[1];
      if (ci < 0 || ci >= current.cols.length) return;
      c = current.cols[ci];
    }
    e.preventDefault();
    var merge = current.mergeAt(r, c);
    var at = merge ? { r: merge.top, c: merge.left, merge: merge } : { r: r, c: c, merge: null };
    var body = current.body, i = firstAtLeast(body, at.r);
    for (var k = 0; k < current.pieces.length; k++) {
      if (i >= current.pieces[k].from && i <= current.pieces[k].to) host.place(k);
    }
    select(at);
    var td = tdOf(at.r, at.c);
    if (td) td.scrollIntoView({ block: "nearest", inline: "nearest" });
  });

  /*
   * A double tap is for zooming, so the cell its first tap selected goes back to what was selected
   * before. The first tap selects at once rather than waiting to see whether a second follows,
   * which would make every tap slow.
   */
  function putBack(was) {
    if (!was || was.sheet !== current) clearSelection();
    else if (!selected || selected.r !== was.r || selected.c !== was.c) select(was);
  }

  return {
    showing: function (sheet) { current = sheet; },
    selected: function () { return selected; },
    select: select,
    clearSelection: clearSelection,
    mark: mark,
    putBack: putBack
  };
}
