"use strict";

/*
 * drawing.html: a 2D drawing, a DXF, drawn on a canvas by a page of Gander's own.
 *
 * drawing-dxf.js reads the file into a sketch: lines by colour and pattern, areas to fill, words
 * and points. This page turns that into paths once, centred on the drawing so that a canvas's
 * single-precision numbers stay exact far from the origin, and draws them again for each move.
 *
 * One finger moves the drawing and a flick carries it on; two pinch to zoom about the point
 * between them. A double tap zooms in on where it lands, and from there back out to the whole
 * drawing. The drawing opens fitted to the screen, as a CAD program zooms to extents.
 */

/* The room left round the drawing when it is fitted, as a share of the screen. */
var VW_DRAW_MARGIN = 0.06;

/* How far in and out a reader may zoom, against the drawing fitted to the screen. */
var VW_DRAW_ZOOM_MIN = 0.5;
var VW_DRAW_ZOOM_MAX = 2000;

/* A double tap's zoom in, against where the view stands. */
var VW_DRAW_DOUBLE_ZOOM = 3;

/* How wide a line is drawn, in CSS px, whatever the zoom: CAD programs draw them thin. */
var VW_DRAW_LINE = 0.8;

/*
 * Points the page will hold for each gigabyte the phone has: each is two numbers in the sketch and
 * two more in its path, about 40 bytes all told, so 4 million is some 160 MB a gigabyte, well
 * short of what a WebView is allowed.
 */
var VW_DRAW_POINTS_PER_GB = 4000000;

/* The pixels the canvas may have at most, as model.js keeps to for the same reason. */
var VW_DRAW_MAX_PIXELS = 2600000;

/* Letters drawn smaller than this many CSS px tall are left out: they would read as a smudge. */
var VW_DRAW_SMALLEST_TEXT = 2;

/* A capital is about this much of a font's size, in Roboto and the faces like it. */
var VW_DRAW_CAP = 0.71;

/*
 * A drawing whose full picture takes longer than this to draw is moved and zoomed as a picture of
 * itself, the last one drawn, scaled and shifted, and drawn again in full once the fingers have
 * been still for VW_DRAW_SETTLE_MS, lifted or not: a site plan of half a million lines took a second a frame
 * in headless Chromium, which would leave a pinch behind the fingers. Above VW_DRAW_SLOW_POINTS
 * it is taken as slow without waiting to find out, since a GPU canvas reports the time to record
 * the lines rather than to draw them.
 */
var VW_DRAW_SLOW_MS = 30;
var VW_DRAW_SLOW_POINTS = 150000;
var VW_DRAW_SETTLE_MS = 150;

/* Tap, double tap and flick, as model.js has them. */
var VW_DRAW_TAP_MS = 300;
var VW_DRAW_TAP_SLOP = 10;
var VW_DRAW_DOUBLE_MS = 350;
var VW_DRAW_DOUBLE_SLOP = 40;
var VW_DRAW_FLICK_MS = 80;
var VW_DRAW_FLICK_MIN = 0.1;
var VW_DRAW_COAST_MS = 325;
var VW_DRAW_COAST_STOP = 0.02;

var vwDrawCanvas = document.getElementById("drawing");
var vwDrawSizeLine = document.getElementById("size");
var vwDrawCtx = vwDrawCanvas.getContext("2d");

/* What is drawn, once read: see vwDrawPrepare. */
var vwDrawn = null;

/* The view: the world point at the middle of the screen, and CSS px for each unit of the drawing. */
var vwDrawView = { x: 0, y: 0, scale: 1 };
var vwDrawFitScale = 1;
var vwDrawCss = { w: 1, h: 1, dpr: 1 };
var vwDrawQueued = false;
var vwDrawGround = "#ffffff";
var vwDrawInk = "#000000";

/* The last full picture and the view it was drawn at, kept while the drawing is slow to draw. */
var vwDrawSnap = null;
var vwDrawSlow = false;
var vwDrawSettle = 0;
var vwDrawLastInput = 0;

// ---------------------------------------------------------------------------
// Opening
// ---------------------------------------------------------------------------

function vwDrawFail(title, detail) {
  vwDrawCanvas.setAttribute("data-state", "failed");
  vwError(title, detail);
}

function vwDrawStart() {
  vwDrawCanvas.setAttribute("data-state", "loading");
  vwFetchDoc("buffer")
    .then(function (buffer) {
      var sketch;
      try {
        sketch = vwDxfRead(vwDxfDecode(new Uint8Array(buffer)), vwMostForMemory(VW_DRAW_POINTS_PER_GB));
      } catch (e) {
        if (e && e.tooMany) {
          throw vwDxfProblem("This drawing is too large to show",
            "It has more lines and curves than Gander can draw on a phone with this much memory.");
        }
        throw e;
      }
      vwDrawPrepare(sketch);
      if (!vwDrawn.any) throw vwDrawNothing(sketch);
      vwDrawDescribe(sketch);
      vwDrawResize();
      vwDrawFit();
      vwDrawFrame();
      vwDrawCanvas.setAttribute("data-count", String(sketch.count));
      vwDrawCanvas.setAttribute("data-state", "drawn");
      vwStatusDone();
    })
    .catch(function (e) {
      vwDrawFail(e.title || "Could not open this drawing", String(e.message || e));
    });
}

/* The card for a drawing with nothing in it Gander can draw, naming what is in it. */
function vwDrawNothing(sketch) {
  var kinds = Object.keys(sketch.skipped);
  var NAMES = {
    "3DSOLID": "3D solids", "REGION": "regions", "BODY": "3D bodies", "MESH": "meshes",
    "SURFACE": "surfaces", "ACAD_PROXY_ENTITY": "objects from other programs",
    "IMAGE": "pictures", "WIPEOUT": "masks", "OLE2FRAME": "embedded objects"
  };
  if (!kinds.length) {
    return vwDxfProblem("This drawing is empty", "There is nothing in it to draw.");
  }
  var named = kinds.map(function (k) { return NAMES[k] || k.toLowerCase(); });
  return vwDxfProblem("Nothing in this drawing can be shown",
    "It holds only " + named.join(", ") + ", which Gander doesn't draw.");
}

var VW_DRAW_UNIT_WORDS = {
  "mm": "millimetres", "cm": "centimetres", "m": "metres", "km": "kilometres", "in": "inches",
  "ft": "feet", "yd": "yards", "mi": "miles"
};

/*
 * The size of what is drawn, across and up, on the line at the foot. In the drawing's unit where
 * its header gives one; many files, cutting files most of all, give none, and then the line says
 * so rather than guess, since a plate read as millimetres when it was drawn in inches would
 * mislead.
 */
function vwDrawDescribe(sketch) {
  var box = sketch.shape.max[0] >= sketch.shape.min[0] ? sketch.shape : sketch;
  var w = vwLength(box.max[0] - box.min[0]);
  var h = vwLength(box.max[1] - box.min[1]);
  var unit = sketch.units;
  vwDrawSizeLine.textContent = w + " × " + h + (unit ? " " + unit : ", no unit given");
  vwDrawCanvas.setAttribute("aria-label", "Drawing, " + w + " by " + h +
    (unit ? " " + (VW_DRAW_UNIT_WORDS[unit] || unit) : ""));
}

// ---------------------------------------------------------------------------
// Turning the sketch into what is drawn
// ---------------------------------------------------------------------------

/* The ground and the ink, read back from the page. */
function vwDrawColours() {
  var style = getComputedStyle(document.body);
  vwDrawGround = style.backgroundColor;
  vwDrawInk = style.color;
}

function vwDrawRgb(css) {
  var m = css.match(/\d+(\.\d+)?/g);
  return m ? [Number(m[0]), Number(m[1]), Number(m[2])] : [0, 0, 0];
}

function vwDrawLuminance(rgb) {
  var c = rgb.map(function (v) {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}

function vwDrawContrast(a, b) {
  var la = vwDrawLuminance(a), lb = vwDrawLuminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/*
 * A drawing's colour as it is drawn here. Colour 7 and its kind are the ink. Others keep their
 * hue, but one too close to the ground to see, yellow on white or dark blue on black, is moved
 * toward the ink until it stands out at 3 to 1, the least WCAG asks of lines in a graphic.
 */
function vwDrawPaint(colour) {
  if (colour < 0) return vwDrawInk;
  var rgb = [(colour >> 16) & 255, (colour >> 8) & 255, colour & 255];
  var ground = vwDrawRgb(vwDrawGround), ink = vwDrawRgb(vwDrawInk);
  var out = rgb;
  for (var t = 0; t <= 1.0001 && vwDrawContrast(out, ground) < 3; t += 0.1) {
    out = [0, 1, 2].map(function (i) { return Math.round(rgb[i] + (ink[i] - rgb[i]) * t); });
  }
  return "rgb(" + out.join(", ") + ")";
}

/*
 * The sketch as paths, each a group of runs in one look, with every point taken from the middle
 * of the drawing: the canvas works in single precision, and a site plan's coordinates in the
 * hundreds of thousands would lose their last digits and shake as the view moved.
 */
function vwDrawPrepare(sketch) {
  vwDrawColours();
  var ox = (sketch.min[0] + sketch.max[0]) / 2, oy = (sketch.min[1] + sketch.max[1]) / 2;
  if (!isFinite(ox) || !isFinite(oy)) {
    ox = 0;
    oy = 0;
  }
  // The sketch is kept, to be prepared again in the other theme's colours
  var d = { sketch: sketch, ox: ox, oy: oy, fills: [], strokes: [], wide: [], texts: [], points: [], any: false };
  var key;
  for (key in sketch.fills) {
    var f = sketch.fills[key];
    /*
     * Shapes that turn one way all round go in one path, wound alike, so that none cuts a hole in
     * another, and no hairline shows between those that touch, as the triangles many programs write
     * an area as do. Any other shape, one with holes above all, has a path of its own.
     */
    var joined = new Path2D(), shapes = [];
    var run = 0, point = 0;
    for (var s = 0; s < f.shapes.length; s++) {
      var turn = f.shapes[s] - run === 1 ? vwDrawTurn(f.xy, point, f.runs[run]) : 0;
      if (turn) vwDrawRun(joined, f.xy, ox, oy, point, f.runs[run], turn);
      else shapes.push(vwDrawPath(f, ox, oy, run, f.shapes[s], point));
      while (run < f.shapes[s]) point += f.runs[run++];
    }
    d.fills.push({ joined: joined, shapes: shapes, colour: vwDrawPaint(f.colour), faint: f.faint });
  }
  for (key in sketch.strokes) {
    var g = sketch.strokes[key];
    var dots = false;
    var total = 0;
    if (g.dashes) {
      for (var i = 0; i < g.dashes.length; i++) {
        total += g.dashes[i];
        if (i % 2 === 0 && g.dashes[i] === 0) dots = true;
      }
    }
    d.strokes.push({
      path: vwDrawPath(g, ox, oy, 0, g.runs.length, 0), colour: vwDrawPaint(g.colour),
      dashes: g.dashes, repeat: total, dots: dots
    });
  }
  for (var w = 0; w < sketch.wide.length; w++) {
    var band = sketch.wide[w];
    var p = new Path2D();
    for (var k = 0; k < band.xy.length; k += 2) {
      if (k) p.lineTo(band.xy[k] - ox, band.xy[k + 1] - oy);
      else p.moveTo(band.xy[k] - ox, band.xy[k + 1] - oy);
    }
    d.wide.push({ path: p, colour: vwDrawPaint(band.colour), width: band.width });
  }
  for (var t = 0; t < sketch.texts.length; t++) {
    var text = sketch.texts[t];
    d.texts.push({
      x: text.x - ox, y: text.y - oy, ax: text.ax, ay: text.ay, bx: text.bx, by: text.by,
      lines: vwDrawWrap(text), h: text.h, v: text.v, block: text.block, spacing: text.spacing,
      fit: text.fit, colour: vwDrawPaint(text.colour)
    });
  }
  for (var q = 0; q < sketch.points.length; q++) {
    var pt = sketch.points[q];
    d.points.push({ x: pt.x - ox, y: pt.y - oy, colour: vwDrawPaint(pt.colour), mode: pt.mode });
  }
  d.pointSize = sketch.pointSize || 0;
  d.min = [sketch.min[0] - ox, sketch.min[1] - oy];
  d.max = [sketch.max[0] - ox, sketch.max[1] - oy];
  d.any = d.fills.length + d.strokes.length + d.wide.length + d.texts.length + d.points.length > 0;
  d.vertices = sketch.vertices;
  vwDrawSnap = null;
  vwDrawMeasureTexts(d.texts);
  vwDrawn = d;
}

/* The group's runs from [from] up to [to] as one path, the first of them starting at point [at]. */
function vwDrawPath(group, ox, oy, from, to, at) {
  var p = new Path2D();
  for (var r = from; r < to; r++) {
    vwDrawRun(p, group.xy, ox, oy, at, group.runs[r], 1);
    at += group.runs[r];
  }
  return p;
}

/* The [n] points from [at] added to a path, last to first where [turn] is below nought. */
function vwDrawRun(p, xy, ox, oy, at, n, turn) {
  var k = 2 * (turn < 0 ? at + n - 1 : at), step = turn < 0 ? -2 : 2;
  p.moveTo(xy[k] - ox, xy[k + 1] - oy);
  for (var i = 1; i < n; i++) {
    k += step;
    p.lineTo(xy[k] - ox, xy[k + 1] - oy);
  }
}

/* Which way the outline of [n] points from [at] turns at every corner, 1 or -1, or 0 if it turns both. */
function vwDrawTurn(xy, at, n) {
  var turn = 0, dx = 0, dy = 0;
  // Round past the first corner again, so that the closing side's two corners count
  for (var i = 1; i <= n + 2; i++) {
    var a = 2 * (at + (i - 1) % n), b = 2 * (at + i % n);
    var ex = xy[b] - xy[a], ey = xy[b + 1] - xy[a + 1];
    if (!ex && !ey) continue;
    var cross = dx * ey - dy * ex;
    // Within the rounding of the points of a straight side, no corner
    if (Math.abs(cross) > 1e-9 * (Math.abs(dx * ex) + Math.abs(dy * ey) + Math.abs(dx * ey) + Math.abs(dy * ex))) {
      if (turn && turn > 0 !== cross > 0) return 0;
      turn = cross > 0 ? 1 : -1;
    }
    dx = ex;
    dy = ey;
  }
  return turn;
}

/* The font words are measured and drawn in, at [px] CSS px. */
function vwDrawFont(px) {
  return px + "px Roboto, sans-serif";
}

/*
 * An MTEXT's lines, wrapped to its width where it has one. Widths are measured once, in heights:
 * a letter's advance at a font whose capitals are one height tall.
 */
function vwDrawWrap(text) {
  if (!text.wrap) return text.lines;
  var ctx = vwDrawCtx;
  ctx.font = vwDrawFont(100);
  var unit = 100 * VW_DRAW_CAP;
  var out = [];
  for (var i = 0; i < text.lines.length; i++) {
    var words = text.lines[i].split(" ");
    var line = "";
    for (var k = 0; k < words.length; k++) {
      var next = line ? line + " " + words[k] : words[k];
      if (line && ctx.measureText(next).width / unit > text.wrap * 1.0001) {
        out.push(line);
        line = words[k];
      } else line = next;
    }
    out.push(line);
  }
  return out;
}

/* Each text's widest line, in heights, and so how far it reaches, to leave out what is off screen. */
function vwDrawMeasureTexts(texts) {
  var ctx = vwDrawCtx;
  ctx.font = vwDrawFont(100);
  var unit = 100 * VW_DRAW_CAP;
  for (var i = 0; i < texts.length; i++) {
    var t = texts[i];
    var widest = 0;
    t.widths = [];
    for (var k = 0; k < t.lines.length; k++) {
      var w = ctx.measureText(t.lines[k]).width / unit;
      t.widths.push(w);
      widest = Math.max(widest, w);
    }
    t.widest = t.fit || widest;
    t.reach = Math.max(t.widest, 1 + t.lines.length * t.spacing) + 1;
  }
}

// ---------------------------------------------------------------------------
// The view
// ---------------------------------------------------------------------------

function vwDrawResize() {
  var w = Math.max(1, vwDrawCanvas.clientWidth);
  var h = Math.max(1, vwDrawCanvas.clientHeight);
  var dpr = Math.min(window.devicePixelRatio || 1, Math.sqrt(VW_DRAW_MAX_PIXELS / (w * h)));
  vwDrawCss = { w: w, h: h, dpr: dpr };
  vwDrawCanvas.width = Math.max(1, Math.round(w * dpr));
  vwDrawCanvas.height = Math.max(1, Math.round(h * dpr));
  vwDrawFitScale = vwDrawFitting();
}

/* The scale that fits the whole drawing on the screen, clear of the size line at its foot. */
function vwDrawFitting() {
  var d = vwDrawn;
  var line = vwDrawSizeLine.getBoundingClientRect();
  var band = line.height > 0 ? vwDrawCss.h - line.top + 8 : 0;
  var w = vwDrawCss.w * (1 - 2 * VW_DRAW_MARGIN);
  var h = (vwDrawCss.h - 2 * band) * (1 - 2 * VW_DRAW_MARGIN);
  var dw = d.max[0] - d.min[0], dh = d.max[1] - d.min[1];
  if (!(dw > 0) && !(dh > 0)) return 1;
  return Math.min(dw > 0 ? w / dw : Infinity, dh > 0 ? h / dh : Infinity);
}

/* The whole drawing, centred. */
function vwDrawFit() {
  var d = vwDrawn;
  vwDrawView = { x: (d.min[0] + d.max[0]) / 2, y: (d.min[1] + d.max[1]) / 2, scale: vwDrawFitScale };
}

function vwDrawQueue() {
  if (vwDrawQueued) return;
  vwDrawQueued = true;
  requestAnimationFrame(vwDrawFrame);
}

/* Zooms by [factor], keeping the world point under ([x], [y]) where it is. */
function vwDrawZoomAt(x, y, factor) {
  var v = vwDrawView;
  var to = Math.max(vwDrawFitScale * VW_DRAW_ZOOM_MIN, Math.min(vwDrawFitScale * VW_DRAW_ZOOM_MAX, v.scale * factor));
  // The world point under the finger, before and after
  var wx = v.x + (x - vwDrawCss.w / 2) / v.scale, wy = v.y - (y - vwDrawCss.h / 2) / v.scale;
  v.scale = to;
  v.x = wx - (x - vwDrawCss.w / 2) / to;
  v.y = wy + (y - vwDrawCss.h / 2) / to;
}

/*
 * Moves the drawing with a finger, [dx, dy] CSS px, down the screen positive. Never so far that
 * the drawing leaves the screen: its middle is kept within its own extents.
 */
function vwDrawPan(dx, dy) {
  var v = vwDrawView, d = vwDrawn;
  v.x -= dx / v.scale;
  v.y += dy / v.scale;
  v.x = Math.max(d.min[0], Math.min(d.max[0], v.x));
  v.y = Math.max(d.min[1], Math.min(d.max[1], v.y));
}

// ---------------------------------------------------------------------------
// Drawing
// ---------------------------------------------------------------------------

function vwDrawFrame() {
  vwDrawQueued = false;
  if (vwDrawCoast) vwDrawCoasting();
  // A finger held still counts as still: the full picture comes back under it
  var busy = vwDrawCoast !== null || performance.now() - vwDrawLastInput < VW_DRAW_SETTLE_MS;
  if (vwDrawSlow && busy && vwDrawSnap) {
    vwDrawFromSnap();
    vwDrawWhenStill();
    return;
  }
  var started = performance.now();
  vwDrawFull();
  vwDrawSlow = performance.now() - started > VW_DRAW_SLOW_MS || vwDrawn.vertices > VW_DRAW_SLOW_POINTS;
  if (vwDrawSlow) vwDrawKeep();
}

/* The full picture, once the fingers have been still a moment. */
function vwDrawWhenStill() {
  clearTimeout(vwDrawSettle);
  vwDrawSettle = setTimeout(function () {
    if (vwDrawCoast || performance.now() - vwDrawLastInput < VW_DRAW_SETTLE_MS) {
      vwDrawWhenStill();
    } else vwDrawQueue();
  }, VW_DRAW_SETTLE_MS);
}

/* Keeps a copy of the picture just drawn, and the view it was drawn at. */
function vwDrawKeep() {
  var snap = vwDrawSnap;
  if (!snap || snap.canvas.width !== vwDrawCanvas.width || snap.canvas.height !== vwDrawCanvas.height) {
    var canvas = document.createElement("canvas");
    canvas.width = vwDrawCanvas.width;
    canvas.height = vwDrawCanvas.height;
    snap = vwDrawSnap = { canvas: canvas, view: null };
  }
  var ctx = snap.canvas.getContext("2d");
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(vwDrawCanvas, 0, 0);
  snap.view = { x: vwDrawView.x, y: vwDrawView.y, scale: vwDrawView.scale };
}

/* The filled shapes of one colour, the overlaps and the seams between them as solid as the rest. */
function vwDrawFill(ctx, fill) {
  ctx.fillStyle = fill.colour;
  ctx.fill(fill.joined, "nonzero");
  for (var i = 0; i < fill.shapes.length; i++) ctx.fill(fill.shapes[i], "evenodd");
}

/* The kept picture where the view now puts it: scaled about the screen's middle, then moved. */
function vwDrawFromSnap() {
  var ctx = vwDrawCtx, c = vwDrawCss, v = vwDrawView, snap = vwDrawSnap;
  var k = v.scale / snap.view.scale;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = vwDrawGround;
  ctx.fillRect(0, 0, vwDrawCanvas.width, vwDrawCanvas.height);
  ctx.setTransform(k, 0, 0, k,
    c.dpr * (c.w / 2 * (1 - k) + (snap.view.x - v.x) * v.scale),
    c.dpr * (c.h / 2 * (1 - k) - (snap.view.y - v.y) * v.scale));
  ctx.drawImage(snap.canvas, 0, 0);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
}

function vwDrawFull() {
  var d = vwDrawn;
  var ctx = vwDrawCtx;
  var c = vwDrawCss;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = vwDrawGround;
  ctx.fillRect(0, 0, vwDrawCanvas.width, vwDrawCanvas.height);
  var v = vwDrawView;
  var s = v.scale * c.dpr;
  // World, taken from the drawing's middle, to device pixels, Y up
  var e = c.dpr * c.w / 2 - s * v.x, f = c.dpr * c.h / 2 + s * v.y;
  ctx.setTransform(s, 0, 0, -s, e, f);
  ctx.lineJoin = "round";

  for (var i = 0; i < d.fills.length; i++) {
    var fill = d.fills[i];
    ctx.globalAlpha = fill.faint ? 0.25 : 1;
    vwDrawFill(ctx, fill);
  }
  ctx.globalAlpha = 1;
  for (var w = 0; w < d.wide.length; w++) {
    var band = d.wide[w];
    ctx.strokeStyle = band.colour;
    ctx.lineWidth = Math.max(band.width, VW_DRAW_LINE / v.scale);
    ctx.lineCap = "butt";
    ctx.stroke(band.path);
  }
  var hair = VW_DRAW_LINE / v.scale;
  ctx.lineWidth = hair;
  for (var k = 0; k < d.strokes.length; k++) {
    var g = d.strokes[k];
    ctx.strokeStyle = g.colour;
    // A pattern too small to tell from a solid line at this zoom is drawn solid, which is how
    // it would look anyway and far quicker than thousands of dashes a pixel long
    var dashed = g.dashes && g.repeat * v.scale >= 4;
    ctx.setLineDash(dashed ? g.dashes : []);
    ctx.lineCap = dashed && g.dots ? "round" : "butt";
    ctx.stroke(g.path);
  }
  ctx.setLineDash([]);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  vwDrawPoints(d, v, c);
  vwDrawTexts(d, v, c);
}

/* Where a world point, from the drawing's middle, is on the screen, in CSS px. */
function vwDrawToScreen(v, c, x, y) {
  return [c.w / 2 + (x - v.x) * v.scale, c.h / 2 - (y - v.y) * v.scale];
}

/*
 * Points, as the drawing's PDMODE has them: a dot, a cross, an X or a tick, with a circle or a
 * square round it. Their size is the drawing's PDSIZE in its own units, or when that is 0 or less
 * a share of the screen's height, as AutoCAD does.
 */
function vwDrawPoints(d, v, c) {
  if (!d.points.length) return;
  var ctx = vwDrawCtx;
  var size = d.pointSize > 0 ? d.pointSize * v.scale
    : c.h * (d.pointSize < 0 ? -d.pointSize / 100 : 0.05);
  var half = size / 2;
  ctx.lineWidth = c.dpr * VW_DRAW_LINE;
  for (var i = 0; i < d.points.length; i++) {
    var pt = d.points[i];
    var at = vwDrawToScreen(v, c, pt.x, pt.y);
    if (at[0] < -size || at[1] < -size || at[0] > c.w + size || at[1] > c.h + size) continue;
    var x = at[0] * c.dpr, y = at[1] * c.dpr, r = half * c.dpr;
    var mark = pt.mode & 7;
    ctx.strokeStyle = pt.colour;
    ctx.fillStyle = pt.colour;
    ctx.beginPath();
    if (mark === 0) {
      ctx.arc(x, y, 1.5 * c.dpr, 0, 2 * Math.PI);
      ctx.fill();
      ctx.beginPath();
    } else if (mark === 2) {
      ctx.moveTo(x - r, y);
      ctx.lineTo(x + r, y);
      ctx.moveTo(x, y - r);
      ctx.lineTo(x, y + r);
    } else if (mark === 3) {
      ctx.moveTo(x - r, y - r);
      ctx.lineTo(x + r, y + r);
      ctx.moveTo(x - r, y + r);
      ctx.lineTo(x + r, y - r);
    } else if (mark === 4) {
      ctx.moveTo(x, y);
      ctx.lineTo(x, y - r);
    }
    if (pt.mode & 32) {
      ctx.moveTo(x + r, y);
      ctx.arc(x, y, r, 0, 2 * Math.PI);
    }
    if (pt.mode & 64) ctx.rect(x - r, y - r, 2 * r, 2 * r);
    ctx.stroke();
  }
}

/*
 * The words, each line in its text's frame: along its line and up its letters, as drawing-dxf.js
 * left them, so a turned, slanted or mirrored text is drawn as it is placed. The font is set at
 * the size the letters come out on the screen, so they are drawn as sharp as any other words.
 */
function vwDrawTexts(d, v, c) {
  var ctx = vwDrawCtx;
  var diagonal = Math.sqrt(c.w * c.w + c.h * c.h);
  ctx.textBaseline = "alphabetic";
  ctx.textAlign = "left";
  for (var i = 0; i < d.texts.length; i++) {
    var t = d.texts[i];
    // On the screen, one height up the letters and one height along the line, in CSS px
    var ux = t.bx * v.scale, uy = -t.by * v.scale;
    var tall = Math.sqrt(ux * ux + uy * uy);
    if (tall < VW_DRAW_SMALLEST_TEXT) continue;
    var ax = t.ax * v.scale, ay = -t.ay * v.scale;
    var at = vwDrawToScreen(v, c, t.x, t.y);
    var far = t.reach * Math.max(tall, Math.sqrt(ax * ax + ay * ay));
    if (Math.abs(at[0] - c.w / 2) + Math.abs(at[1] - c.h / 2) > diagonal + far) continue;
    var px = tall / VW_DRAW_CAP;
    var n = t.lines.length;
    // The first baseline, in heights above the anchor
    var first;
    if (t.block) first = (1 - t.v) * (1 + (n - 1) * t.spacing) - 1;
    else first = -t.v;
    ctx.fillStyle = t.colour;
    ctx.font = vwDrawFont(px);
    for (var k = 0; k < n; k++) {
      var line = t.lines[k];
      if (!line) continue;
      var width = t.widths[k];
      // Along the line by its share of h, and down by the line's place
      var along = t.fit ? 0 : -t.h * width;
      var up = first - k * t.spacing;
      var squeeze = t.fit && width > 0 ? t.fit / width : 1;
      // The frame: x along the line a height at a time, y down the letters, then scaled so a
      // font px is a screen px when the letters are one height tall
      var ox = at[0] + ax * along + ux * up, oy = at[1] + ay * along + uy * up;
      var k1 = c.dpr / tall;
      ctx.setTransform(ax * k1 * squeeze, ay * k1 * squeeze, -ux * k1, -uy * k1, ox * c.dpr, oy * c.dpr);
      ctx.fillText(line, 0, 0);
    }
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
}

// ---------------------------------------------------------------------------
// Touch
// ---------------------------------------------------------------------------

var vwDrawFingers = {};
var vwDrawFingerCount = 0;
var vwDrawPress = null;
var vwDrawLastTap = null;
var vwDrawCoast = null;

function vwDrawOther(id) {
  for (var key in vwDrawFingers) if (key !== String(id)) return vwDrawFingers[key];
  return null;
}

function vwDrawDown(e) {
  vwDrawCoast = null;
  if (!vwDrawn) return;
  if (vwDrawFingers[e.pointerId]) return;
  try { vwDrawCanvas.setPointerCapture(e.pointerId); } catch (ignored) { /* touch has it */ }
  vwDrawFingers[e.pointerId] = { x: e.clientX, y: e.clientY, trail: [{ t: e.timeStamp, x: e.clientX, y: e.clientY }] };
  vwDrawFingerCount++;
  vwDrawPress = vwDrawFingerCount === 1
    ? { id: e.pointerId, x: e.clientX, y: e.clientY, t: e.timeStamp, moved: false }
    : null;
  e.preventDefault();
}

function vwDrawMove(e) {
  var finger = vwDrawFingers[e.pointerId];
  if (!finger) return;
  var x = e.clientX, y = e.clientY;
  var press = vwDrawPress;
  if (press && (Math.abs(x - press.x) > VW_DRAW_TAP_SLOP || Math.abs(y - press.y) > VW_DRAW_TAP_SLOP)) {
    press.moved = true;
  }
  if (vwDrawFingerCount === 1) {
    // Still a tap until the finger goes past the slop; then the drawing catches up with all of
    // it, so it stays under the finger
    if (press && !press.moved) {
      e.preventDefault();
      return;
    }
    vwDrawPan(x - finger.x, y - finger.y);
    finger.trail.push({ t: e.timeStamp, x: x, y: y });
    while (finger.trail.length > 2 && e.timeStamp - finger.trail[1].t > VW_DRAW_FLICK_MS) finger.trail.shift();
  } else {
    var other = vwDrawOther(e.pointerId);
    if (other) {
      var bx = finger.x - other.x, by = finger.y - other.y;
      var ax = x - other.x, ay = y - other.y;
      var before = Math.sqrt(bx * bx + by * by), after = Math.sqrt(ax * ax + ay * ay);
      var mx = (x + other.x) / 2, my = (y + other.y) / 2;
      vwDrawPan(mx - (finger.x + other.x) / 2, my - (finger.y + other.y) / 2);
      if (before > 0 && after > 0) vwDrawZoomAt(mx, my, after / before);
    }
  }
  finger.x = x;
  finger.y = y;
  vwDrawLastInput = performance.now();
  vwDrawQueue();
  e.preventDefault();
}

function vwDrawUp(e) {
  var finger = vwDrawFingers[e.pointerId];
  if (!finger) return;
  delete vwDrawFingers[e.pointerId];
  vwDrawFingerCount--;
  var press = vwDrawPress;
  var lifted = e.type === "pointerup" && press && press.id === e.pointerId;
  if (lifted && !press.moved && e.timeStamp - press.t < VW_DRAW_TAP_MS) {
    var last = vwDrawLastTap;
    if (last && e.timeStamp - last.t < VW_DRAW_DOUBLE_MS &&
        Math.abs(e.clientX - last.x) < VW_DRAW_DOUBLE_SLOP &&
        Math.abs(e.clientY - last.y) < VW_DRAW_DOUBLE_SLOP) {
      vwDrawLastTap = null;
      vwDrawDoubleTap(e.clientX, e.clientY);
    } else {
      vwDrawLastTap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
    }
  }
  if (lifted && press.moved) vwDrawFling(finger.trail, e.timeStamp);
  if (vwDrawFingerCount === 0) vwDrawPress = null;
}

/* In on the point tapped, as a photo zooms; from anywhere but the whole drawing, back out to it. */
function vwDrawDoubleTap(x, y) {
  if (vwDrawView.scale > vwDrawFitScale * 1.05) vwDrawFit();
  else vwDrawZoomAt(x, y, VW_DRAW_DOUBLE_ZOOM);
  vwDrawQueue();
}

function vwDrawFling(trail, t) {
  var first = trail[0], last = trail[trail.length - 1];
  if (t - last.t > VW_DRAW_FLICK_MS || !(last.t > first.t)) return;
  var vx = (last.x - first.x) / (last.t - first.t), vy = (last.y - first.y) / (last.t - first.t);
  if (!(Math.sqrt(vx * vx + vy * vy) > VW_DRAW_FLICK_MIN)) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  vwDrawCoast = { vx: vx, vy: vy, t: performance.now() };
  vwDrawQueue();
}

/* One frame of a flick: as far as its speed carries the drawing since the last, then slower. */
function vwDrawCoasting() {
  var c = vwDrawCoast;
  var now = performance.now();
  var dt = Math.max(0, Math.min(now - c.t, 50));
  var keep = Math.exp(-dt / VW_DRAW_COAST_MS);
  var travel = VW_DRAW_COAST_MS * (1 - keep);
  vwDrawPan(c.vx * travel, c.vy * travel);
  c.vx *= keep;
  c.vy *= keep;
  c.t = now;
  if (Math.sqrt(c.vx * c.vx + c.vy * c.vy) < VW_DRAW_COAST_STOP) vwDrawCoast = null;
  else vwDrawQueue();
}

function vwDrawWheel(e) {
  e.preventDefault();
  if (!vwDrawn) return;
  var dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
  vwDrawZoomAt(e.clientX, e.clientY, Math.exp(-dy * 0.002));
  vwDrawLastInput = performance.now();
  vwDrawQueue();
}

(function () {
  vwDrawCanvas.addEventListener("pointerdown", vwDrawDown);
  vwDrawCanvas.addEventListener("pointermove", vwDrawMove);
  vwDrawCanvas.addEventListener("pointerup", vwDrawUp);
  vwDrawCanvas.addEventListener("pointercancel", vwDrawUp);
  vwDrawCanvas.addEventListener("wheel", vwDrawWheel, { passive: false });
  vwDrawCanvas.addEventListener("contextmenu", function (e) { e.preventDefault(); });
  addEventListener("resize", function () {
    if (!vwDrawn) return;
    // The same part of the drawing stays in the middle, at the same zoom against the fit
    var zoom = vwDrawView.scale / vwDrawFitScale;
    vwDrawSnap = null;
    vwDrawResize();
    vwDrawView.scale = vwDrawFitScale * zoom;
    vwDrawQueue();
  });
  // The phone's theme changed with the drawing open: the ground, the ink and every colour
  // measured against them are read again
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
    if (!vwDrawn) return;
    vwDrawPrepare(vwDrawn.sketch);
    vwDrawQueue();
  });
  vwDrawStart();
})();
