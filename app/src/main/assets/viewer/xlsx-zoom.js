/*
 * A sheet's own zoom: a pinch, a finger's double tap, and Ctrl with the wheel, which is also how
 * Chromium sends a trackpad's pinch. Why the page zooms itself is under ZOOM_LEAST in xlsx.js.
 *
 * [sheetDiv] is what zooms, and [host] the sheet page: zoom() and setZoom(z) read the zoom and lay
 * the sheet out at another, phone is the zoom it opens at, rtl() and fullWidth() describe the sheet
 * on show, selected() is the cell selected, and putBack(was) selects again the cell a double tap's
 * first tap moved from. Answers under(), zoomTo() and zoomedAt(), when a double tap last zoomed.
 */
function vwSheetZoomer(sheetDiv, host) {
  /* The sheet's own px under a point on the screen, at the zoom it is drawn at */
  function under(x, y) {
    var box = sheetDiv.getBoundingClientRect(), left = gridLeft(box);
    return { x: (x - left) / host.zoom(), y: (y - box.top) / host.zoom(), box: box };
  }

  /* Where the grid starts across the screen: a sheet right to left is set at the page's right, so a
     grid narrower than the screen, zoomed out, starts past the sheet's left edge */
  function gridLeft(box) {
    return box.left + (host.rtl() ? Math.max(0, box.width - host.fullWidth() * host.zoom()) : 0);
  }

  /* The sheet laid out at [z], with the place [at] (from under()) where the finger is, at [x, y] */
  function settle(z, at, x, y) {
    sheetDiv.style.transform = "";
    sheetDiv.style.transformOrigin = "";
    sheetDiv.classList.remove("vw-moving");
    host.setZoom(z);
    var box = sheetDiv.getBoundingClientRect();
    window.scrollBy(gridLeft(box) + at.x * host.zoom() - x, box.top + at.y * host.zoom() - y);
  }

  var gesture = null;

  function distance(a, b) {
    return Math.sqrt((a.clientX - b.clientX) * (a.clientX - b.clientX) + (a.clientY - b.clientY) * (a.clientY - b.clientY));
  }

  function startPinch(e) {
    finishAnimation();
    var a = e.touches[0], b = e.touches[1];
    var x = (a.clientX + b.clientX) / 2, y = (a.clientY + b.clientY) / 2;
    var at = under(x, y);
    gesture = {
      apart: Math.max(1, distance(a, b)), from: host.zoom(), to: host.zoom(), at: at, x0: x, y0: y, x: x, y: y,
      sx: window.scrollX, sy: window.scrollY
    };
    sheetDiv.style.transformOrigin = (x - at.box.left) + "px " + (y - at.box.top) + "px";
    sheetDiv.classList.add("vw-moving");
  }

  function movePinch(e) {
    var a = e.touches[0], b = e.touches[1], g = gesture;
    g.x = (a.clientX + b.clientX) / 2;
    g.y = (a.clientY + b.clientY) / 2;
    g.to = Math.min(ZOOM_MOST, Math.max(ZOOM_LEAST, g.from * distance(a, b) / g.apart));
    // The WebView may pan the page with the fingers as well, which the picture must not count twice
    var tx = g.x - g.x0 + window.scrollX - g.sx, ty = g.y - g.y0 + window.scrollY - g.sy;
    sheetDiv.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + g.to / g.from + ")";
  }

  function endPinch() {
    var g = gesture;
    gesture = null;
    settle(g.to, g.at, g.x, g.y);
  }

  var tap = null, lastTap = null, zoomedAt = 0;

  document.addEventListener("touchstart", function (e) {
    if (e.touches.length === 2) {
      tap = lastTap = null;
      startPinch(e);
    } else if (e.touches.length === 1 && !gesture && sheetDiv.contains(e.target)) {
      finishAnimation();
      tap = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() };
    } else {
      // Only taps on the sheet make a double tap: two on a tab or on Copy are two taps there
      tap = lastTap = null;
    }
  }, { passive: true });

  document.addEventListener("touchmove", function (e) {
    if (gesture && e.touches.length === 2) movePinch(e);
    else if (tap && e.touches.length === 1 &&
      Math.abs(e.touches[0].clientX - tap.x) + Math.abs(e.touches[0].clientY - tap.y) > TAP_SLOP) tap = null;
  }, { passive: true });

  function touchEnded(e) {
    if (gesture && e.touches.length < 2) {
      endPinch();
      return;
    }
    if (!tap || e.touches.length) return;
    var now = Date.now();
    if (now - tap.t > DOUBLE_TAP_GAP_MS) { tap = null; return; }
    if (lastTap && now - lastTap.t < DOUBLE_TAP_GAP_MS &&
      Math.abs(tap.x - lastTap.x) + Math.abs(tap.y - lastTap.y) < DOUBLE_TAP_SLOP) {
      host.putBack(lastTap.was);
      lastTap = null;
      zoomedAt = now;
      doubleTap(tap.x, tap.y);
    } else {
      // What was selected before this tap's click, which comes after its touchend
      lastTap = { x: tap.x, y: tap.y, t: now, was: host.selected() };
    }
    tap = null;
  }
  document.addEventListener("touchend", touchEnded, { passive: true });
  document.addEventListener("touchcancel", function (e) {
    tap = lastTap = null;
    if (gesture && e.touches.length < 2) endPinch();
  }, { passive: true });

  // Only a finger's double tap zooms: a mouse's double click selects a word, as anywhere else
  var animation = null;

  function finishAnimation() {
    if (!animation) return;
    var a = animation;
    animation = null;
    cancelAnimationFrame(a.frame);
    settle(a.to, a.at, a.x, a.y);
  }

  /* Zooms to [z] about the screen's point [x, y], over [ms] */
  function zoomTo(z, x, y, ms) {
    finishAnimation();
    z = Math.min(ZOOM_MOST, Math.max(ZOOM_LEAST, z));
    var at = under(x, y);
    if (!ms) { settle(z, at, x, y); return; }
    sheetDiv.style.transformOrigin = (x - at.box.left) + "px " + (y - at.box.top) + "px";
    sheetDiv.classList.add("vw-moving");
    var from = host.zoom(), start = null;
    animation = { to: z, at: at, x: x, y: y, frame: 0 };
    function step(t) {
      if (!animation) return;
      if (start === null) start = t;
      var f = Math.min(1, (t - start) / ms);
      // Decelerating, and by ratio, so it grows at an even rate rather than fastest at the start
      var eased = 1 - (1 - f) * (1 - f);
      sheetDiv.style.transform = "scale(" + Math.pow(z / from, eased) + ")";
      if (f >= 1) { finishAnimation(); return; }
      animation.frame = requestAnimationFrame(step);
    }
    animation.frame = requestAnimationFrame(step);
  }

  /* In from the sheet's own size or near it, and back to it from further in, as a PDF's double tap goes */
  function doubleTap(x, y) {
    zoomTo(host.zoom() < host.phone * Math.SQRT2 ? host.phone * DOUBLE_TAP_ZOOM : host.phone, x, y, DOUBLE_TAP_MS);
  }

  /* Ctrl and the wheel, or a trackpad's pinch, which Chromium sends as the same */
  document.addEventListener("wheel", function (e) {
    if (!e.ctrlKey) return;
    e.preventDefault();
    zoomTo(host.zoom() * Math.exp(-e.deltaY / 300), e.clientX, e.clientY, 0);
  }, { passive: false });

  return {
    under: under,
    zoomTo: zoomTo,
    zoomedAt: function () { return zoomedAt; }
  };
}
