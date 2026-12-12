"use strict";

/*
 * Where in a document the reader was, which the app keeps so that it opens there next time
 * (Positions.kt), for the viewers that count no pages: text, Markdown, a saved web page, a .odt,
 * .rtf or .doc, a deck and a sheet. Issue #92. A PDF and a Word document keep the page they were
 * on instead, and a book keeps its own place in a chapter (epub.js).
 *
 * Said to the app in a book's words, "at <part> <past>" (PortMessage.kt), once the screen has
 * stopped moving, and handed back on the URL as at=<part>.<past>. What the two numbers count is
 * each viewer's own: letters and pictures above the screen for a document that reads as prose
 * (keep), the slide at the top for a deck (keepParts), and the sheet and how far down it for a
 * workbook (xlsx.js). Nought and nought is the start, which the app forgets rather than keeps,
 * and so is the end: a document read to its foot opens at the top again, as a PDF does.
 *
 * ES5 throughout, since prose.html carries it and runs from Chromium 51.
 */
var vwSpot = (function () {
  /* How long the screen has to be still before where it stopped is worked out and said */
  var REST_MS = 300;

  /* How long a place put on screen is held there while pictures and fonts arrive and move it */
  var HOLD_MS = 10000;

  /* How long a deck's slide to reopen at is waited for, while the deck puts its slides in */
  var WAIT_MS = 60000;

  /* Elements counted as one each, as a book counts its pictures */
  var PICTURE = /^(img|svg|video|canvas)$/;

  var asked = (function () {
    var m = /^(\d+)\.(\d+)$/.exec(vwParams.get("at") || "");
    return m ? { part: Number(m[1]), past: Number(m[2]) } : null;
  })();

  var told = "";

  /* Whether the reader has touched the page, after which nothing moves it for them */
  var touched = false;
  function touch() { touched = true; }
  ["touchstart", "wheel", "keydown", "mousedown"].forEach(function (name) {
    addEventListener(name, touch, { passive: true, capture: true });
  });

  function tell(part, past) {
    var say = "at " + part + " " + past;
    if (say === told) return;
    told = say;
    vwTellApp(say);
  }

  /* Where on the screen the document comes out from under the title bar, in the page's px */
  function edge() {
    var vv = window.visualViewport;
    return Math.max(0, vwTopPx - vwBarGonePx) + (vv ? vv.offsetTop : 0);
  }

  /* Whether the screen has come to the foot of a document longer than a screen */
  function atEnd() {
    var el = document.scrollingElement || document.documentElement;
    var height = window.innerHeight;
    return el.scrollHeight > height + 1 && window.pageYOffset + height >= el.scrollHeight - 2;
  }

  /*
   * Calls [measure] once the screen is still, and says what it answers: [part, past]. Answers
   * the function that starts the wait again, for a change that moves no scroll, as a sheet chosen
   * while the screen is at the top of the one before.
   */
  function follow(measure) {
    var resting = 0;
    function rest() {
      resting = 0;
      var at = null;
      try { at = measure(); } catch (e) { return; }
      if (at) tell(at[0], at[1]);
    }
    function moved() {
      if (resting) clearTimeout(resting);
      resting = setTimeout(rest, REST_MS);
    }
    addEventListener("scroll", moved, { passive: true });
    addEventListener("resize", moved);
    if (window.visualViewport) {
      window.visualViewport.addEventListener("scroll", moved, { passive: true });
      window.visualViewport.addEventListener("resize", moved);
    }
    rest();
    return moved;
  }

  /*
   * Puts the screen at its place again by [place] whenever [el] changes size, until the reader
   * touches the page or HOLD_MS is up. Pictures come in after the words, and each one that
   * arrives above the place would otherwise push it down the screen.
   */
  function hold(place, el) {
    if (!window.ResizeObserver || !el) return;
    var until = Date.now() + HOLD_MS;
    var watch = new ResizeObserver(function () {
      if (touched || Date.now() > until) { watch.disconnect(); return; }
      place();
    });
    watch.observe(el);
  }

  /*
   * A place in a document as the count of what comes before it: every letter of its text, and
   * one for each picture. Unlike a distance down the page, that is the same place at any size of
   * type and whichever way the phone is held. epub.js counts a chapter the same way.
   */
  function counted(root) {
    return document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: function (n) {
        return n.nodeType === 3 || PICTURE.test(local(n)) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
      }
    });
  }

  function local(el) {
    return (el.localName || "").toLowerCase();
  }

  /* Whether enough of a box is below [top] to be what the reader is looking at */
  function showing(box, top) {
    return !!box && box.height > 0 && box.bottom - top >= Math.min(box.height / 2, 24);
  }

  /*
   * The box of the line letter [k] of a text is on, or of the nearest letter after it that has
   * one, or before it for [back]: a space a line was broken at has none. Asked of one letter at
   * a time, since a text file is a single text of megabytes, and a range to its end would be
   * asked for the boxes of every line in it.
   */
  function lineOf(text, k, back) {
    var range = document.createRange();
    var n = text.data.length;
    for (var i = 0; i < 256; i++) {
      var j = back ? k - i : k + i;
      if (j < 0 || j >= n) break;
      range.setStart(text, j);
      range.setEnd(text, j + 1);
      var boxes = range.getClientRects();
      for (var b = 0; b < boxes.length; b++) {
        if (boxes[b].height > 0) return boxes[b];
      }
    }
    return null;
  }

  /*
   * The first letter or picture in [el], in reading order, showing below [top]: { node, at }. A
   * box wholly above the edge is passed over with all that is in it, so a long document costs a
   * look at each of its paragraphs and at the letters of one.
   */
  function firstShowing(el, top) {
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 3) {
        if (!/\S/.test(n.data)) continue;
        var end = lineOf(n, n.data.length - 1, true);
        if (!showing(end, top)) continue;
        // Its lines run down the page, so the first of them showing is found by halving
        var lo = 0;
        var hi = n.data.length - 1;
        while (lo < hi) {
          var mid = (lo + hi) >> 1;
          if (showing(lineOf(n, mid) || end, top)) hi = mid;
          else lo = mid + 1;
        }
        return { node: n, at: lo };
      }
      if (n.nodeType !== 1) continue;
      var box = n.getBoundingClientRect();
      if (PICTURE.test(local(n))) {
        if (showing(box, top)) return { node: n, at: 0 };
        continue;
      }
      // Something with no height is not a box at all, and what is in it may be anywhere
      if (box.height > 0 && box.bottom <= top) continue;
      var found = firstShowing(n, top);
      if (found) return found;
    }
    return null;
  }

  function countBefore(root, node, at) {
    var walk = counted(root);
    var sum = 0;
    for (var n = walk.nextNode(); n; n = walk.nextNode()) {
      if (n === node) return sum + at;
      sum += n.nodeType === 3 ? n.data.length : 1;
    }
    return 0;
  }

  /* The box of what comes after [past] letters and pictures, or of the first thing after that
     which has one, since hidden words have none */
  function boxAt(root, past) {
    var walk = counted(root);
    var left = past;
    for (var n = walk.nextNode(); n; n = walk.nextNode()) {
      var size = n.nodeType === 3 ? n.data.length : 1;
      if (left >= size) {
        left -= size;
        continue;
      }
      var box = n.nodeType === 3 ? lineOf(n, left) : n.getBoundingClientRect();
      if (box && box.height > 0) return box;
      left = 0;
    }
    return null;
  }

  /* How many letters and pictures of [root] are above the screen */
  function here(root) {
    var vv = window.visualViewport;
    if (window.pageYOffset <= 0 && !(vv && vv.offsetTop > 0)) return 0;
    var first = firstShowing(root, edge());
    return first ? countBefore(root, first.node, first.at) : 0;
  }

  function scrollToBox(box) {
    window.scrollTo(window.pageXOffset, window.pageYOffset + box.top - edge());
  }

  /*
   * Keeps the place in a document that reads as prose, all of which is in [rootOf()]: puts the
   * screen back at the place the app asked for, once the page has drawn the document, and says
   * where the reader is from then on. Call it then. [opts], all of them optional:
   *   reach(past)  a promise that the document is drawn as far as [past], for a text file that
   *                draws its first megabytes until asked for more
   *   whole()      whether all of the document is drawn, without which its foot is not its end
   *   skip         true where the page cannot measure itself truly, in which case nothing is
   *                said and the app keeps the place it had
   */
  function keep(rootOf, opts) {
    opts = opts || {};
    if (opts.skip) return;
    var wanted = asked && asked.part === 0 && asked.past > 0 ? asked.past : 0;
    var ready = wanted && opts.reach ? opts.reach(wanted) : null;
    Promise.resolve(ready).then(function () {
      var root = rootOf();
      if (!root) return;
      if (wanted && !touched) {
        var go = function () {
          var box = boxAt(root, wanted);
          if (box) scrollToBox(box);
        };
        go();
        hold(go, root.host || root);
      }
      follow(function () {
        if (atEnd() && (!opts.whole || opts.whole())) return [0, 0];
        return [0, here(root)];
      });
    }).catch(function () { /* the app keeps the place it had */ });
  }

  /* The number of the part in [parts] that the top of the screen is on */
  function partAt(parts) {
    var top = edge();
    for (var i = 0; i < parts.length; i++) {
      if (showing(parts[i].getBoundingClientRect(), top)) return i;
    }
    return 0;
  }

  /*
   * Keeps the place in a document of parts one under another, a deck's slides: the part at the
   * top of the screen, said as at=<part>.0. [partsOf()] answers them as they stand, which may be
   * a few short of the whole while a deck puts its slides in, so the part asked for is waited
   * for, for up to WAIT_MS, until the reader touches the page.
   */
  function keepParts(partsOf) {
    var wanted = asked && asked.part > 0 ? asked.part : 0;
    function start() {
      follow(function () {
        var parts = partsOf();
        return atEnd() ? [0, 0] : [partAt(parts), 0];
      });
    }
    if (!wanted) { start(); return; }
    var since = Date.now();
    var wait = setInterval(function () {
      var parts = partsOf();
      if (touched || Date.now() - since > WAIT_MS) { clearInterval(wait); start(); return; }
      if (parts.length <= wanted) return;
      clearInterval(wait);
      var go = function () {
        var box = partsOf()[wanted].getBoundingClientRect();
        window.scrollTo(window.pageXOffset, window.pageYOffset + box.top - edge());
      };
      go();
      hold(go, parts[0].parentNode);
      start();
    }, 250);
  }

  return {
    asked: asked,
    edge: edge,
    follow: follow,
    hold: hold,
    keep: keep,
    keepParts: keepParts,
    touch: touch,
    touched: function () { return touched; }
  };
})();
