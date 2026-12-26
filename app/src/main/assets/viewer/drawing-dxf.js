"use strict";

/*
 * drawing-dxf.js: a DXF drawing read into what drawing.js puts on the screen.
 *
 * Written for Gander, as model-stl.js is. The readers that exist were weighed first: dxf-viewer
 * draws with three.js, which with its fonts is over a megabyte for one kind of file, dxf-parser
 * only reads and has not moved since 2022, and the dxf package's drawing leaves out every word
 * on the page. A DXF is text, a pair of lines at a time, so reading one is short work; what takes
 * the space here is the drawing, and that is the part none of them did whole.
 *
 * vwDxfRead takes the file's text and answers a sketch: lines to stroke, grouped by colour and
 * line pattern, areas to fill, words to write, and the drawing's extents. Everything is flattened
 * to the drawing's top view, X to the right and Y up, as a CAD program shows model space. Curves
 * become short straight runs, fine enough to look round at the deepest zoom the page allows.
 *
 * Nothing here touches the page, so the same file runs under Node for the corpus checks.
 */

/* AutoCAD's 256 colours by index, six hex digits each, from ezdxf's DXF_DEFAULT_COLORS. Index 7
   is never read from here: it is the ink, black on a light ground and white on a dark one. */
var VW_DXF_ACI_HEX =
  "000000ff0000ffff0000ff0000ffff0000ffff00ffffffff808080c0c0c0ff0000ff7f7fa50000a55252" +
  "7f00007f3f3f4c00004c2626260000261313ff3f00ff9f7fa52900a567527f1f007f4f3f4c13004c2f26" +
  "260900261713ff7f00ffbf7fa55200a57c527f3f007f5f3f4c26004c3926261300261c13ffbf00ffdf7f" +
  "a57c00a591527f5f007f6f3f4c39004c4226261c00262113ffff00ffff7fa5a500a5a5527f7f007f7f3f" +
  "4c4c004c4c26262600262613bfff00dfff7f7ca50091a5525f7f006f7f3f394c00424c261c2600212613" +
  "7fff00bfff7f52a5007ca5523f7f005f7f3f264c00394c261326001c26133fff009fff7f29a50067a552" +
  "1f7f004f7f3f134c002f4c2609260017261300ff007fff7f00a50052a552007f003f7f3f004c00264c26" +
  "00260013261300ff3f7fff9f00a52952a567007f1f3f7f4f004c13264c2f00260913581700ff7f7fffbf" +
  "00a55252a57c007f3f3f7f5f004c26264c3900261313581c00ffbf7fffdf00a57c52a591007f5f3f7f6f" +
  "004c39264c4200261c13585800ffff7fffff00a5a552a5a5007f7f3f7f7f004c4c264c4c002626135858" +
  "00bfff7fdfff007ca55291a5005f7f3f6f7f00394c26427e001c26135858007fff7fbfff0052a5527ca5" +
  "003f7f3f5f7f00264c26397e001326131c58003fff7f9fff0029a55267a5001f7f3f4f7f00134c262f7e" +
  "0009261317580000ff7f7fff0000a55252a500007f3f3f7f00004c26267e0000261313583f00ff9f7fff" +
  "2900a56752a51f007f4f3f7f13004c2f267e0900261713587f00ffbf7fff5200a57c52a53f007f5f3f7f" +
  "26004c39267e1300261c1358bf00ffdf7fff7c00a59152a55f007f6f3f7f39004c42264c1c0026581358" +
  "ff00ffff7fffa500a5a552a57f007f7f3f7f4c004c4c264c260026581358ff00bfff7fdfa5007ca55291" +
  "7f005f7f3f6f4c00394c264226001c581358ff007fff7fbfa50052a5527c7f003f7f3f5f4c00264c2639" +
  "26001358131cff003fff7f9fa50029a552677f001f7f3f4f4c00134c262f260009581317000000656565" +
  "666666999999ccccccffffff";

var vwDxfAci = null;

function vwDxfAciColour(i) {
  if (!vwDxfAci) {
    vwDxfAci = [];
    for (var k = 0; k < 256; k++) vwDxfAci.push(parseInt(VW_DXF_ACI_HEX.substr(k * 6, 6), 16));
  }
  return vwDxfAci[i];
}

/*
 * How finely a curve is cut into straight runs: the most a run may stray from the true curve, as
 * a share of the drawing's size. At the deepest zoom drawing.js allows, that is under a pixel or
 * two on a phone.
 */
var VW_DXF_TOLERANCE = 2e-6;
var VW_DXF_CURVE_MOST = 4096;
/* The highest degree of curve drawn as the file gives it. Each point of a curve costs the degree
   squared, and CAD programs stop well short of this. */
var VW_DXF_DEGREE_MOST = 16;

/* Blocks inside blocks, as deep as any real drawing goes and well short of a loop's. */
var VW_DXF_DEPTH = 24;

/* The copies one insert may make of its block, across and down, before it is drawn as one. */
var VW_DXF_ARRAY_MOST = 10000;

// ---------------------------------------------------------------------------
// Reading the file
// ---------------------------------------------------------------------------

function vwDxfProblem(title, detail) {
  var e = new Error(detail);
  e.title = title;
  return e;
}

function vwDxfNotDxf() {
  return vwDxfProblem("Could not open this drawing",
    "This file is not a DXF drawing that Gander can read.");
}

/*
 * The file's bytes as text. A DXF from AutoCAD 2007 on is UTF-8; an older one is in the Windows
 * code page its header names. Many programs write UTF-8 whatever version they claim, so UTF-8 is
 * tried first, strictly, and the code page only when that fails.
 */
var VW_DXF_PAGES = {
  "ANSI_874": "windows-874", "ANSI_932": "shift_jis", "ANSI_936": "gbk", "ANSI_949": "euc-kr",
  "ANSI_950": "big5", "ANSI_1250": "windows-1250", "ANSI_1251": "windows-1251",
  "ANSI_1252": "windows-1252", "ANSI_1253": "windows-1253", "ANSI_1254": "windows-1254",
  "ANSI_1255": "windows-1255", "ANSI_1256": "windows-1256", "ANSI_1257": "windows-1257",
  "ANSI_1258": "windows-1258", "DOS866": "ibm866"
};

function vwDxfDecode(bytes) {
  var start = String.fromCharCode.apply(null, bytes.subarray(0, Math.min(18, bytes.length)));
  if (start === "AutoCAD Binary DXF") {
    throw vwDxfProblem("Could not open this drawing",
      "It is saved as a binary DXF, which Gander can't read yet. Saved as a text DXF, it opens.");
  }
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch (ignored) {
    // Not UTF-8: the header says which code page, near the start
  }
  var head = String.fromCharCode.apply(null, bytes.subarray(0, Math.min(8192, bytes.length)));
  var m = /\$DWGCODEPAGE\s*\r?\n\s*3\s*\r?\n([^\r\n]*)/.exec(head);
  var page = (m && VW_DXF_PAGES[m[1].trim().toUpperCase()]) || "windows-1252";
  try {
    return new TextDecoder(page).decode(bytes);
  } catch (ignored2) {
    return new TextDecoder("windows-1252").decode(bytes);
  }
}

/*
 * The file as a scanner of group code and value pairs.
 *
 * The text is walked in place rather than split into lines first, which for a file of tens of
 * megabytes would hold millions of strings at once. A value keeps its leading spaces, since words
 * on the drawing can start with them, and loses only its line ending.
 */
function vwDxfScanner(text) {
  var at = 0;
  var n = text.length;
  var s = { code: -1, value: "", held: false };

  function line() {
    if (at >= n) return null;
    var end = text.indexOf("\n", at);
    if (end < 0) end = n;
    var out = text.substring(at, end);
    at = end + 1;
    if (out.length && out.charCodeAt(out.length - 1) === 13) out = out.substring(0, out.length - 1);
    return out;
  }

  s.next = function () {
    if (s.held) {
      s.held = false;
      return true;
    }
    var c = line();
    var v = line();
    if (c === null || v === null) return false;
    var code = parseInt(c, 10);
    if (isNaN(code)) throw vwDxfNotDxf();
    s.code = code;
    s.value = v;
    return true;
  };
  /* Keeps the pair just read for the next reader. */
  s.back = function () { s.held = true; };
  return s;
}

/*
 * An entity as written: its type and every pair after it, in order. Most entities say each thing
 * once, but a polyline's corners, a spline's knots and a hatch's edges repeat their codes, so the
 * pairs are kept in order for each kind to read as it needs.
 */
function vwDxfReadEntity(s, type) {
  var ent = { type: type, codes: [], values: [], children: null };
  // From 101 on, AutoCAD 2018 repeats an MTEXT's codes for an embedded copy, whose 11 is a point
  // and not a direction: everything after it is passed over
  var embedded = false;
  while (s.next()) {
    if (s.code === 0) {
      s.back();
      break;
    }
    if (s.code === 101) embedded = true;
    if (embedded) continue;
    ent.codes.push(s.code);
    ent.values.push(s.value);
  }
  return ent;
}

/*
 * Entities up to the end of a section or a block, with a polyline's vertices and an insert's
 * attributes gathered into it, as far as the SEQEND that closes them.
 */
function vwDxfReadEntities(s, until) {
  var list = [];
  var open = null;
  while (s.next()) {
    if (s.code !== 0) continue;
    var type = s.value.trim();
    if (type === until || type === "ENDSEC" || type === "EOF") {
      if (type !== until) s.back();
      break;
    }
    var ent = vwDxfReadEntity(s, type);
    if (type === "VERTEX" || type === "ATTRIB") {
      if (open) open.children.push(ent);
      continue;
    }
    open = null;
    if (type === "SEQEND") continue;
    if (type === "POLYLINE" || (type === "INSERT" && vwDxfInt(ent, 66, 0) === 1)) {
      ent.children = [];
      open = ent;
    }
    list.push(ent);
  }
  return list;
}

function vwDxfFind(ent, code) {
  var codes = ent.codes;
  for (var i = 0; i < codes.length; i++) if (codes[i] === code) return i;
  return -1;
}

function vwDxfNum(ent, code, fallback) {
  var i = vwDxfFind(ent, code);
  if (i < 0) return fallback;
  var v = parseFloat(ent.values[i]);
  return isFinite(v) ? v : fallback;
}

function vwDxfInt(ent, code, fallback) {
  var i = vwDxfFind(ent, code);
  if (i < 0) return fallback;
  var v = parseInt(ent.values[i], 10);
  return isFinite(v) ? v : fallback;
}

function vwDxfStr(ent, code, fallback) {
  var i = vwDxfFind(ent, code);
  return i < 0 ? fallback : ent.values[i];
}

function vwDxfName(ent, code, fallback) {
  return vwDxfStr(ent, code, fallback).trim().toUpperCase();
}

/* The header's variables, each by its first value. */
function vwDxfReadHeader(s) {
  var vars = {};
  var name = null;
  while (s.next()) {
    if (s.code === 0) {
      if (s.value.trim() === "ENDSEC") break;
      continue;
    }
    if (s.code === 9) name = s.value.trim();
    else if (name && !(name in vars)) vars[name] = s.value.trim();
  }
  return vars;
}

/* The tables drawing needs: layers, line patterns and text styles, each by its name. */
function vwDxfReadTables(s, d) {
  while (s.next()) {
    if (s.code !== 0) continue;
    var type = s.value.trim();
    if (type === "ENDSEC") break;
    if (type === "TABLE" || type === "ENDTAB") continue;
    var ent = vwDxfReadEntity(s, type);
    var name = vwDxfName(ent, 2, "");
    if (type === "LAYER") {
      var colour = vwDxfInt(ent, 62, 7);
      d.layers[name] = {
        colour: Math.abs(colour) || 7,
        rgb: vwDxfTrueColour(ent),
        off: colour < 0,
        frozen: (vwDxfInt(ent, 70, 0) & 1) !== 0,
        linetype: vwDxfName(ent, 6, "CONTINUOUS")
      };
    } else if (type === "LTYPE") {
      var dashes = [];
      for (var i = 0; i < ent.codes.length; i++) {
        if (ent.codes[i] === 49) dashes.push(parseFloat(ent.values[i]) || 0);
      }
      d.linetypes[name] = dashes;
    } else if (type === "STYLE") {
      d.styles[name] = {
        height: vwDxfNum(ent, 40, 0),
        width: vwDxfNum(ent, 41, 1) || 1,
        oblique: vwDxfNum(ent, 50, 0)
      };
    }
  }
}

function vwDxfReadBlocks(s, d) {
  while (s.next()) {
    if (s.code !== 0) continue;
    var type = s.value.trim();
    if (type === "ENDSEC") break;
    if (type !== "BLOCK") continue;
    var head = vwDxfReadEntity(s, "BLOCK");
    var entities = vwDxfReadEntities(s, "ENDBLK");
    d.blocks[vwDxfName(head, 2, "")] = {
      x: vwDxfNum(head, 10, 0),
      y: vwDxfNum(head, 20, 0),
      // An external reference names a drawing in another file, which is not here to draw
      xref: (vwDxfInt(head, 70, 0) & 4) !== 0,
      entities: entities
    };
  }
}

/*
 * The whole file into header, tables, blocks and entities. Only the parts a drawing is drawn
 * from: classes, objects and the thumbnail are passed over.
 */
function vwDxfParse(text) {
  var s = vwDxfScanner(text);
  var d = { header: {}, layers: {}, linetypes: {}, styles: {}, blocks: {}, entities: [] };
  var sections = 0;
  while (s.next()) {
    if (s.code !== 0) continue;
    var v = s.value.trim();
    if (v === "EOF") break;
    if (v !== "SECTION") continue;
    if (!s.next() || s.code !== 2) continue;
    sections++;
    var name = s.value.trim();
    if (name === "HEADER") d.header = vwDxfReadHeader(s);
    else if (name === "TABLES") vwDxfReadTables(s, d);
    else if (name === "BLOCKS") vwDxfReadBlocks(s, d);
    // Some programs write the entities in many sections, one after another
    else if (name === "ENTITIES") d.entities = d.entities.concat(vwDxfReadEntities(s, "ENDSEC"));
  }
  if (!sections) throw vwDxfNotDxf();
  return d;
}

// ---------------------------------------------------------------------------
// Colours and line patterns
// ---------------------------------------------------------------------------

/* A true colour, 420, as 0xRRGGBB, or -1 for none. */
function vwDxfTrueColour(ent) {
  var i = vwDxfFind(ent, 420);
  if (i < 0) return -1;
  var v = parseInt(ent.values[i], 10);
  return isFinite(v) ? v & 0xFFFFFF : -1;
}

/*
 * The colour an entity is drawn in: -1 for the ink, or 0xRRGGBB. ByLayer takes the layer's, and
 * ByBlock the colour of the insert it is drawn through, which is the ink at the top.
 */
function vwDxfColour(d, ent, layer, ctx) {
  var aci = vwDxfInt(ent, 62, 256);
  if (aci === 0) return ctx.colour;
  var rgb = vwDxfTrueColour(ent);
  if (rgb >= 0) return rgb;
  if (aci < 1 || aci > 255) {
    var l = d.layers[layer];
    if (!l) return -1;
    if (l.rgb >= 0) return l.rgb;
    aci = l.colour;
  }
  if (aci === 7 || aci < 1 || aci > 255) return -1;
  return vwDxfAciColour(aci);
}

/*
 * The dashes an entity is drawn with, as world lengths, dash and gap in turn as a canvas takes
 * them, or null for a solid line. A pattern's lengths are scaled by the drawing's LTSCALE, the
 * entity's own scale and the block's. A dot, written as 0, stays 0, and drawing.js gives the line
 * round ends so that it shows.
 */
function vwDxfDashes(d, ent, layer, ctx, m) {
  var name = vwDxfName(ent, 6, "BYLAYER");
  if (name === "BYBLOCK") return ctx.dashes;
  if (name === "BYLAYER") {
    var l = d.layers[layer];
    name = l ? l.linetype : "CONTINUOUS";
  }
  var pattern = d.linetypes[name];
  if (!pattern || pattern.length < 2) return null;
  var scale = (parseFloat(d.header.$LTSCALE) || 1) * vwDxfNum(ent, 48, 1) * vwDxfScaleOf(m);
  if (!(scale > 0)) return null;
  var out = [];
  var gaps = false;
  for (var i = 0; i < pattern.length; i++) {
    var v = Math.abs(pattern[i]) * scale;
    var dash = pattern[i] >= 0;
    if (!dash) gaps = true;
    // Two dashes or two gaps running together are one; the last is a dash when there is an odd
    // number so far
    if (out.length && (out.length % 2 === 1) === dash) out[out.length - 1] += v;
    else if (!out.length && !dash) out.push(0, v);
    else out.push(v);
  }
  if (!gaps) return null;
  if (out.length % 2) out.push(0);
  return out;
}

// ---------------------------------------------------------------------------
// Placing: transforms
// ---------------------------------------------------------------------------

/* A 2D affine transform, [a, b, c, d, e, f]: x' = a x + c y + e, y' = b x + d y + f. */
var VW_DXF_IDENTITY = [1, 0, 0, 1, 0, 0];

function vwDxfMul(m, n) {
  return [
    m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1],
    m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
    m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]
  ];
}

/* How much [m] stretches a length, on average: the root of how much it stretches an area. */
function vwDxfScaleOf(m) {
  return Math.sqrt(Math.abs(m[0] * m[3] - m[1] * m[2])) || 1;
}

/*
 * The plane an entity is drawn in, its object coordinate system, as a transform onto the top
 * view, or null for the ground itself. 2D entities give their points in a plane facing their
 * extrusion direction, by AutoCAD's arbitrary axis rule. The common case off the ground is a
 * mirror, (0, 0, -1), which CAM programs write a lot. A tipped plane shows as its shadow.
 */
function vwDxfOcs(ent, elevation) {
  var nx = vwDxfNum(ent, 210, 0), ny = vwDxfNum(ent, 220, 0), nz = vwDxfNum(ent, 230, 1);
  var len = Math.sqrt(nx * nx + ny * ny + nz * nz);
  if (!(len > 0)) return null;
  nx /= len;
  ny /= len;
  nz /= len;
  if (Math.abs(nx) < 1e-12 && Math.abs(ny) < 1e-12 && nz > 0) return null;
  var ax = Math.abs(nx) < 1 / 64 && Math.abs(ny) < 1 / 64 ? [nz, 0, -nx] : [-ny, nx, 0];
  var al = Math.sqrt(ax[0] * ax[0] + ax[1] * ax[1] + ax[2] * ax[2]);
  ax = [ax[0] / al, ax[1] / al, ax[2] / al];
  var ay = [ny * ax[2] - nz * ax[1], nz * ax[0] - nx * ax[2], nx * ax[1] - ny * ax[0]];
  // The plane's height along the normal moves it sideways in the top view once it is tipped
  var e = elevation || 0;
  return { m: [ax[0], ax[1], ay[0], ay[1], e * nx, e * ny], z: [nx, ny, nz], x3: ax, y3: ay };
}

/*
 * The transform from an entity's own plane onto the top view, through the block's. Its height
 * is its first point's Z, or 38 for a light polyline.
 */
function vwDxfPlane(ctx, ent) {
  var ocs = vwDxfOcs(ent, ent.type === "LWPOLYLINE" ? vwDxfNum(ent, 38, 0) : vwDxfNum(ent, 30, 0));
  return ocs ? vwDxfMul(ctx.m, ocs.m) : ctx.m;
}

// ---------------------------------------------------------------------------
// The sketch
// ---------------------------------------------------------------------------

function vwDxfSketch(most) {
  return {
    // Lines to stroke and areas to fill, by colour and pattern: { colour, dashes, faint, xy, runs }
    strokes: {},
    fills: {},
    // Bands: polylines drawn with a width, { colour, width, xy }
    wide: [],
    // Words, as vwDxfAddText leaves them
    texts: [],
    // Points, { x, y, colour, mode }
    points: [],
    rays: [],
    // How many entities were drawn, and which kinds were passed over, by name
    count: 0,
    skipped: {},
    vertices: 0,
    most: most || Infinity,
    // Blocks of words, points or nothing at all, nested and inserted many times over, draw no
    // lines to count, but could take for ever to visit or fill the memory. So the entities
    // visited, blocks' insides each time over, are held to VW_DXF_VISITS_MOST, and the words
    // and points kept count with the points against [most].
    visits: 0,
    held: 0,
    // Everything drawn, words included, which the view fits to
    min: [Infinity, Infinity],
    max: [-Infinity, -Infinity],
    // The lines and shapes alone, which the size line measures: a title block's words are not
    // part of a plate's size
    shape: { min: [Infinity, Infinity], max: [-Infinity, -Infinity] }
  };
}

/* A text kept weighs about as much as this many points; a point, two; a filled shape, for the path
   of its own it is drawn from, 650 bytes in Chromium, these beside its corners. */
var VW_DXF_TEXT_WEIGHT = 32;
var VW_DXF_FILL_WEIGHT = 16;

/*
 * The most entities one drawing may visit: four times the 200,000-line drawing tried on the
 * phone, and a second or two of nothing but visiting on this Mac.
 */
var VW_DXF_VISITS_MOST = 4000000;

function vwDxfTooLarge() {
  var e = new Error("too many");
  e.tooMany = true;
  return e;
}

function vwDxfGrow(sk, x, y, words) {
  vwDxfStretch(sk, x, y);
  if (!words) vwDxfStretch(sk.shape, x, y);
}

function vwDxfStretch(box, x, y) {
  if (x < box.min[0]) box.min[0] = x;
  if (y < box.min[1]) box.min[1] = y;
  if (x > box.max[0]) box.max[0] = x;
  if (y > box.max[1]) box.max[1] = y;
}

function vwDxfGroup(map, colour, dashes, faint) {
  var key = colour + "|" + (dashes ? dashes.join(",") : "") + (faint ? "|f" : "");
  return map[key] || (map[key] = { colour: colour, dashes: dashes, faint: !!faint, xy: [], runs: [], shapes: [] });
}

/*
 * A run of points, [x0, y0, x1, y1, ...] in an entity's own plane, placed by [m] and added to
 * the group for its look. A point that is not a number, or is out past anything a drawing holds,
 * breaks the run there rather than draw a line to nowhere.
 */
function vwDxfRun(sk, m, pts, closed, look, fill) {
  var g = fill
    ? vwDxfGroup(sk.fills, look.colour, null, look.faint)
    : vwDxfGroup(sk.strokes, look.colour, look.dashes, false);
  var start = g.xy.length;
  var n = pts.length / 2;
  var whole = true;
  for (var i = 0; i < n; i++) {
    var x = pts[2 * i], y = pts[2 * i + 1];
    var wx = m[0] * x + m[2] * y + m[4];
    var wy = m[1] * x + m[3] * y + m[5];
    if (!(Math.abs(wx) < 1e15 && Math.abs(wy) < 1e15)) {
      vwDxfEndRun(g, start);
      start = g.xy.length;
      whole = false;
      continue;
    }
    g.xy.push(wx, wy);
    vwDxfGrow(sk, wx, wy);
  }
  if (closed && whole && g.xy.length - start >= 6) g.xy.push(g.xy[start], g.xy[start + 1]);
  vwDxfEndRun(g, start);
  sk.vertices += n;
  if (sk.vertices + sk.held > sk.most) throw vwDxfTooLarge();
}

/*
 * One filled shape: its outline and any holes in it, as runs. Where each shape's runs end is kept
 * in the group's shapes, since only a shape's own runs may cut holes in it: two shapes that
 * overlap, filled as one, would leave a hole where they do.
 */
function vwDxfFill(sk, m, paths, look) {
  for (var i = 0; i < paths.length; i++) vwDxfRun(sk, m, paths[i], true, look, true);
  var g = vwDxfGroup(sk.fills, look.colour, null, look.faint);
  g.shapes.push(g.runs.length);
  sk.held += VW_DXF_FILL_WEIGHT;
  if (sk.vertices + sk.held > sk.most) throw vwDxfTooLarge();
}

/* A point at ([x], [y]) in an entity's own plane, placed by [m]; false where that is nowhere. */
function vwDxfPoint(sk, m, x, y, colour, mode) {
  var wx = m[0] * x + m[2] * y + m[4], wy = m[1] * x + m[3] * y + m[5];
  if (!(Math.abs(wx) < 1e15 && Math.abs(wy) < 1e15)) return false;
  sk.points.push({ x: wx, y: wy, colour: colour, mode: mode });
  sk.held += 2;
  if (sk.vertices + sk.held > sk.most) throw vwDxfTooLarge();
  vwDxfGrow(sk, wx, wy);
  return true;
}

function vwDxfEndRun(g, start) {
  var len = (g.xy.length - start) / 2;
  if (len >= 2) g.runs.push(len);
  else g.xy.length = start;
}

// ---------------------------------------------------------------------------
// Curves
// ---------------------------------------------------------------------------

/* How many straight runs a curve of world radius [r] needs over [sweep] radians. */
function vwDxfSteps(ctx, r, sweep) {
  var least = Math.max(2, Math.ceil(Math.abs(sweep) / (Math.PI / 8)));
  if (!(r > ctx.tol)) return least;
  var n = Math.ceil(Math.abs(sweep) / (2 * Math.acos(1 - ctx.tol / r)));
  return Math.max(least, Math.min(VW_DXF_CURVE_MOST, n || least));
}

/*
 * A sweep brought within one turn and made positive, a whole turn when it is none at all, as a
 * CAD program reads an arc whose ends meet. By remainder rather than a turn at a time, which an
 * angle such as 1e20 would never finish: a turn no longer changes a number that large.
 */
function vwDxfTurn(sweep) {
  var t = sweep % (2 * Math.PI);
  if (!(t > 0)) t += 2 * Math.PI;
  return t > 0 && t <= 2 * Math.PI ? t : 2 * Math.PI;
}

function vwDxfArcPoints(cx, cy, r, a0, sweep, n, out) {
  for (var i = 0; i <= n; i++) {
    var a = a0 + sweep * i / n;
    out.push(cx + r * Math.cos(a), cy + r * Math.sin(a));
  }
  return out;
}

/*
 * The arc a bulge stands for between two corners of a polyline, as the points after the first.
 * A bulge is the tangent of a quarter of the arc's angle, positive turning anticlockwise.
 */
function vwDxfBulge(ctx, m, x0, y0, x1, y1, bulge, out) {
  var dx = x1 - x0, dy = y1 - y0;
  var chord = Math.sqrt(dx * dx + dy * dy);
  if (!(chord > 0) || !bulge || !isFinite(bulge)) {
    out.push(x1, y1);
    return;
  }
  var sweep = 4 * Math.atan(bulge);
  var r = chord / (2 * Math.abs(Math.sin(sweep / 2)));
  // The centre sits off the chord's middle, at r cos(sweep / 2) to the left of it
  var h = r * Math.cos(sweep / 2) * (bulge > 0 ? 1 : -1);
  var cx = (x0 + x1) / 2 - h * dy / chord;
  var cy = (y0 + y1) / 2 + h * dx / chord;
  var a0 = Math.atan2(y0 - cy, x0 - cx);
  var n = vwDxfSteps(ctx, r * vwDxfScaleOf(m), sweep);
  for (var i = 1; i < n; i++) {
    var a = a0 + sweep * i / n;
    out.push(cx + r * Math.cos(a), cy + r * Math.sin(a));
  }
  out.push(x1, y1);
}

/*
 * A NURBS curve's points, by de Boor's algorithm, at even steps along its knots. [ctrl] is
 * [x, y, ...]; [weights] is empty for a curve that is not rational.
 */
function vwDxfNurbs(ctx, m, degree, knots, ctrl, weights, out) {
  var n = ctrl.length / 2;
  if (n < 2) return out;
  var p = Math.max(1, Math.min(degree, n - 1, VW_DXF_DEGREE_MOST));
  // Knots missing or wrong in number: a clamped uniform set, as the curve most likely had
  if (knots.length !== n + p + 1) {
    knots = [];
    for (var k = 0; k < n + p + 1; k++) knots.push(k <= p ? 0 : k >= n ? n - p : k - p);
  }
  var t0 = knots[p], t1 = knots[n];
  if (!(t1 > t0)) return out;
  // Enough steps for the control polygon's length at the drawing's tolerance
  var len = 0;
  for (var i = 1; i < n; i++) {
    var ex = ctrl[2 * i] - ctrl[2 * i - 2], ey = ctrl[2 * i + 1] - ctrl[2 * i - 1];
    len += Math.sqrt(ex * ex + ey * ey);
  }
  var steps = Math.max(8 * (n - 1), Math.ceil(Math.sqrt(len * vwDxfScaleOf(m) / ctx.tol)));
  steps = Math.min(VW_DXF_CURVE_MOST, steps);
  var rational = weights.length === n;
  var dx = [], dy = [], dw = [];
  for (var s = 0; s <= steps; s++) {
    var t = s === steps ? t1 : t0 + (t1 - t0) * s / steps;
    var span = p;
    while (span < n - 1 && t >= knots[span + 1]) span++;
    for (var j = 0; j <= p; j++) {
      var c = span - p + j;
      var w = rational ? weights[c] : 1;
      dx[j] = ctrl[2 * c] * w;
      dy[j] = ctrl[2 * c + 1] * w;
      dw[j] = w;
    }
    for (var r = 1; r <= p; r++) {
      for (var q = p; q >= r; q--) {
        var lo = knots[span - p + q], hi = knots[span + 1 + q - r];
        var a = hi > lo ? (t - lo) / (hi - lo) : 0;
        dx[q] = (1 - a) * dx[q - 1] + a * dx[q];
        dy[q] = (1 - a) * dy[q - 1] + a * dy[q];
        dw[q] = (1 - a) * dw[q - 1] + a * dw[q];
      }
    }
    var ww = dw[p] || 1;
    out.push(dx[p] / ww, dy[p] / ww);
  }
  return out;
}

/*
 * A curve given by the points it passes through alone: a Catmull-Rom curve through them, near
 * enough the cubic AutoCAD fits to show the same shape.
 */
function vwDxfThrough(pts, closed, out) {
  var n = pts.length / 2;
  if (n < 3) {
    for (var z = 0; z < pts.length; z++) out.push(pts[z]);
    return out;
  }
  function at(i) {
    i = closed ? (i + n) % n : Math.max(0, Math.min(n - 1, i));
    return [pts[2 * i], pts[2 * i + 1]];
  }
  var last = closed ? n : n - 1;
  for (var i = 0; i < last; i++) {
    var p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
    for (var k = i ? 1 : 0; k < 16; k++) {
      var t = k / 16, t2 = t * t, t3 = t2 * t;
      for (var c = 0; c < 2; c++) {
        out.push(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t +
          (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2 +
          (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t3));
      }
    }
  }
  var end = at(last);
  out.push(end[0], end[1]);
  return out;
}

/* An elliptical arc from parameter [t0] through [sweep]: centre, major axis and minor axis. */
function vwDxfEllipsePoints(cx, cy, mx, my, nx, ny, t0, sweep, n, out) {
  for (var i = 0; i <= n; i++) {
    var t = t0 + sweep * i / n;
    var c = Math.cos(t), s = Math.sin(t);
    out.push(cx + mx * c + nx * s, cy + my * c + ny * s);
  }
  return out;
}

// ---------------------------------------------------------------------------
// Words
// ---------------------------------------------------------------------------

/* AutoCAD's codes in a line of text: %%c a diameter, %%d a degree, %%p plus or minus. */
function vwDxfSpecials(text) {
  return text
    .replace(/\\U\+([0-9a-fA-F]{4})/g, function (all, h) { return String.fromCharCode(parseInt(h, 16)); })
    .replace(/%%[cC]/g, "⌀")
    .replace(/%%[dD]/g, "°")
    .replace(/%%[pP]/g, "±")
    .replace(/%%[uUoOkK]/g, "")
    .replace(/%%(\d{3})/g, function (all, n) { return String.fromCharCode(parseInt(n, 10)); })
    .replace(/%%%/g, "%");
}

/* What a caret and the letter after it stand for in MTEXT: a tab, a line's end, and a caret itself. */
var VW_DXF_CARETS = { I: " ", J: "\n", M: "", " ": "^" };

/*
 * MTEXT's lines without its formatting. \P is a new line and \~ a space that does not break; the
 * fonts, heights and colours it sets are dropped, since the words are drawn in one face. A
 * stacked fraction, \S1/2; or \S1^2;, is written across the line.
 */
function vwDxfMtextLines(raw) {
  var out = "";
  for (var i = 0; i < raw.length; i++) {
    var ch = raw.charAt(i);
    if (ch === "{" || ch === "}") continue;
    if (ch === "^" && VW_DXF_CARETS[raw.charAt(i + 1)] !== undefined) {
      out += VW_DXF_CARETS[raw.charAt(++i)];
      continue;
    }
    if (ch !== "\\") {
      out += ch;
      continue;
    }
    var code = raw.charAt(++i);
    if (code === "P") out += "\n";
    else if (code === "~") out += " ";
    else if (code === "\\" || code === "{" || code === "}") out += code;
    else if (code === "U" && raw.charAt(i + 1) === "+") {
      out += String.fromCharCode(parseInt(raw.substr(i + 2, 4), 16) || 32);
      i += 5;
    } else if (code === "S") {
      var end = raw.indexOf(";", i + 1);
      if (end < 0) end = raw.length;
      // A whole number runs into its fraction once both are on one line: 2 and 1/2 is not 21/2
      if (/\d$/.test(out)) out += " ";
      out += raw.substring(i + 1, end).replace(/[\^#]/, "/").replace(/^\s+|\s+$/g, "");
      i = end;
    } else if (/[ACcFfHQTWp]/.test(code)) {
      // A code with a value, up to a semicolon: \A1; \C3; \fArial|b0; \H2.5x;
      var semi = raw.indexOf(";", i + 1);
      i = semi < 0 ? raw.length : semi;
    }
    // \L \l \O \o \K \k \N and anything unknown: dropped
  }
  return vwDxfSpecials(out).split("\n");
}

/*
 * Words to write, kept for drawing.js as a frame: the anchor in world space, then the world
 * vectors one text height long along the line (x) and up the letters (y), which carry the
 * entity's angle, width factor, slant and the blocks' transforms, a mirror included.
 *
 * [h] places the anchor across the line: 0 left, 0.5 centre, 1 right. [v] up it: for one line,
 * 0 the baseline, 1 the top of the capitals, -0.25 the bottom of the descenders; for a block of
 * lines (MTEXT), 1 its top, 0.5 its middle, 0 its bottom. [spacing] is baseline to baseline in
 * heights. [fit] stretches the line to that many heights, for TEXT aligned or fitted.
 */
function vwDxfAddText(sk, m, x, y, angle, height, widthFactor, oblique, lines, h, v, colour, opts) {
  if (!(height > 0) || !lines.length) return;
  var wx = m[0] * x + m[2] * y + m[4];
  var wy = m[1] * x + m[3] * y + m[5];
  if (!(Math.abs(wx) < 1e15 && Math.abs(wy) < 1e15)) return;
  var c = Math.cos(angle), s = Math.sin(angle);
  var tan = Math.tan(oblique);
  // Along the line, and up the letters with their slant, in the text's plane
  var lx = c * height * widthFactor, ly = s * height * widthFactor;
  var ux = (-s + tan * c) * height, uy = (c + tan * s) * height;
  var t = {
    x: wx, y: wy,
    ax: m[0] * lx + m[2] * ly, ay: m[1] * lx + m[3] * ly,
    bx: m[0] * ux + m[2] * uy, by: m[1] * ux + m[3] * uy,
    lines: lines, h: h, v: v, colour: colour,
    block: !!(opts && opts.block),
    spacing: (opts && opts.spacing) || 5 / 3,
    wrap: (opts && opts.wrap) || 0,
    fit: (opts && opts.fit) || 0
  };
  sk.texts.push(t);
  sk.held += VW_DXF_TEXT_WEIGHT;
  if (sk.vertices + sk.held > sk.most) throw vwDxfTooLarge();
  // About how far the words reach, for the extents: a letter is about 0.7 of a height wide
  var longest = 0;
  for (var i = 0; i < lines.length; i++) longest = Math.max(longest, lines[i].length);
  var wide = t.fit || (t.wrap ? Math.min(t.wrap, longest * 0.7) : longest * 0.7);
  var tall = 1 + (lines.length - 1) * t.spacing;
  var low = t.block ? -v * tall : -0.25 - (lines.length - 1) * t.spacing - v;
  for (var cu = 0; cu < 2; cu++) {
    for (var cv = 0; cv < 2; cv++) {
      var pu = (cu - h) * wide, pv = cv ? low + tall : low;
      vwDxfGrow(sk, wx + t.ax * pu + t.bx * pv, wy + t.ay * pu + t.by * pv, true);
    }
  }
  sk.count++;
}

/*
 * A TEXT, ATTRIB or ATTDEF: one line. Left on its baseline it sits at its first point; otherwise
 * at its second, placed by 72 across and 73 up (74 for an attribute).
 */
function vwDxfText(d, sk, ent, m, colour) {
  var type = ent.type;
  var raw = type === "ATTDEF" ? vwDxfStr(ent, 2, "") : vwDxfStr(ent, 1, "");
  var words = vwDxfSpecials(raw);
  if (!/\S/.test(words)) return;
  var style = d.styles[vwDxfName(ent, 7, "STANDARD")] || {};
  var height = vwDxfNum(ent, 40, 0) || style.height || 2.5;
  var widthFactor = vwDxfNum(ent, 41, 0) || style.width || 1;
  var oblique = vwDxfNum(ent, 51, style.oblique || 0) * Math.PI / 180;
  var angle = vwDxfNum(ent, 50, 0) * Math.PI / 180;
  var h = vwDxfInt(ent, 72, 0);
  var v = vwDxfInt(ent, type === "TEXT" ? 73 : 74, 0);
  var x = vwDxfNum(ent, 10, 0), y = vwDxfNum(ent, 20, 0);
  var fit = 0;
  if (h || v) {
    var x2 = vwDxfNum(ent, 11, x), y2 = vwDxfNum(ent, 21, y);
    if ((h === 3 || h === 5) && !v) {
      // Aligned and fit run from the first point to the second; aligned scales the height too
      var dx = x2 - x, dy = y2 - y;
      var span = Math.sqrt(dx * dx + dy * dy);
      if (span > 0) {
        angle = Math.atan2(dy, dx);
        if (h === 3) height = span / Math.max(1, words.length * 0.7 * widthFactor);
        fit = span / (height * widthFactor);
      }
    } else {
      x = x2;
      y = y2;
    }
  }
  var across = h === 1 || h === 4 ? 0.5 : h === 2 ? 1 : 0;
  var up = h === 4 ? 0.5 : [0, -0.25, 0.5, 1][v] || 0;
  // 71 can write the words backwards, 2, or upside down, 4: a mirror in the text's own frame
  var flags = vwDxfInt(ent, 71, 0);
  var frame = m;
  if (flags & 6) {
    var c = Math.cos(angle), s = Math.sin(angle);
    var fx = flags & 2 ? -1 : 1, fy = flags & 4 ? -1 : 1;
    // About the anchor, along and across the line: R F R^-1, moved to the anchor
    var r = [c * c * fx + s * s * fy, c * s * (fx - fy), c * s * (fx - fy), s * s * fx + c * c * fy];
    var ax = h || v ? vwDxfNum(ent, 11, x) : x, ay = h || v ? vwDxfNum(ent, 21, y) : y;
    if (fit) {
      ax = x;
      ay = y;
    }
    frame = vwDxfMul(m, [r[0], r[1], r[2], r[3], ax - r[0] * ax - r[2] * ay, ay - r[1] * ax - r[3] * ay]);
  }
  vwDxfAddText(sk, frame, x, y, angle, height, widthFactor, oblique, [words], fit ? 0 : across, up,
    colour, { fit: fit });
}

/*
 * An MTEXT: lines from 3 and 1, attached to their point by 71, turned by 50 or the direction in
 * 11, and wrapped by drawing.js to the width in 41 when there is one.
 */
function vwDxfMtext(d, sk, ctx, ent, colour) {
  var raw = "";
  for (var i = 0; i < ent.codes.length; i++) if (ent.codes[i] === 3) raw += ent.values[i];
  raw += vwDxfStr(ent, 1, "");
  var lines = vwDxfMtextLines(raw);
  if (!/\S/.test(lines.join(""))) return;
  var style = d.styles[vwDxfName(ent, 7, "STANDARD")] || {};
  var height = vwDxfNum(ent, 40, 0) || style.height || 2.5;
  // Unlike TEXT, MTEXT gives its point and its direction, 11, in world space; without a
  // direction its angle, 50, turns its plane's X axis. The angle is in degrees, as AutoCAD,
  // ezdxf and LibreCAD write it, though the DXF reference says radians.
  var ocs = vwDxfOcs(ent, 0);
  var n = ocs ? ocs.z : [0, 0, 1];
  var dir;
  if (vwDxfFind(ent, 11) >= 0) dir = [vwDxfNum(ent, 11, 1), vwDxfNum(ent, 21, 0), vwDxfNum(ent, 31, 0)];
  else {
    var a = vwDxfNum(ent, 50, 0) * Math.PI / 180;
    var ax = ocs ? ocs.x3 : [1, 0, 0], ay = ocs ? ocs.y3 : [0, 1, 0];
    dir = [0, 1, 2].map(function (k) { return ax[k] * Math.cos(a) + ay[k] * Math.sin(a); });
  }
  var dl = Math.sqrt(dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2]);
  if (!(dl > 0)) return;
  dir = [dir[0] / dl, dir[1] / dl, dir[2] / dl];
  // Up the letters: the normal crossed with the direction
  var up = [n[1] * dir[2] - n[2] * dir[1], n[2] * dir[0] - n[0] * dir[2]];
  var m = vwDxfMul(ctx.m, [dir[0], dir[1], up[0], up[1], vwDxfNum(ent, 10, 0), vwDxfNum(ent, 20, 0)]);
  var at = vwDxfInt(ent, 71, 1);
  if (at < 1 || at > 9) at = 1;
  var width = vwDxfNum(ent, 41, 0);
  vwDxfAddText(sk, m, 0, 0, 0, height, 1, 0, lines,
    [0, 0.5, 1][(at - 1) % 3], [1, 0.5, 0][Math.floor((at - 1) / 3)], colour, {
      block: true,
      spacing: Math.max(0.25, Math.min(4, vwDxfNum(ent, 44, 1))) * 5 / 3,
      wrap: width > 0 ? width / height : 0
    });
}

// ---------------------------------------------------------------------------
// Hatches
// ---------------------------------------------------------------------------

/*
 * A hatch's boundary paths, each [x, y, ...] in the hatch's plane, and where its pattern starts.
 * A path is a polyline, with bulges, or a loop of edges: lines, arcs, elliptical arcs, splines.
 */
function vwDxfHatchPaths(ctx, m, ent) {
  var codes = ent.codes, values = ent.values;
  var paths = [];
  var num = function (k) { return parseFloat(values[k]) || 0; };
  var i = vwDxfFind(ent, 91);
  if (i < 0) return { paths: paths, next: codes.length };
  var count = parseInt(values[i], 10) || 0;
  i++;
  for (var p = 0; p < count && i < codes.length; p++) {
    while (i < codes.length && codes[i] !== 92) i++;
    if (i >= codes.length) break;
    var type = parseInt(values[i], 10) || 0;
    i++;
    var pts = [];
    if (type & 2) {
      var corners = [], bulges = [];
      while (i < codes.length && codes[i] !== 93) i++;
      var n = parseInt(values[i], 10) || 0;
      i++;
      while (i < codes.length && (corners.length < 2 * n || codes[i] === 42)) {
        var k = codes[i];
        if (k === 10) {
          corners.push(num(i));
          bulges.push(0);
        } else if (k === 20) corners.push(num(i));
        else if (k === 42) bulges[bulges.length - 1] = num(i);
        else if (k === 97 || k === 92) break;
        i++;
      }
      var cn = corners.length / 2;
      if (cn) pts.push(corners[0], corners[1]);
      for (var c = 0; c < cn; c++) {
        var nx = (c + 1) % cn;
        vwDxfBulge(ctx, m, corners[2 * c], corners[2 * c + 1], corners[2 * nx], corners[2 * nx + 1],
          bulges[c], pts);
      }
    } else {
      while (i < codes.length && codes[i] !== 93) i++;
      var edges = parseInt(values[i], 10) || 0;
      i++;
      for (var e = 0; e < edges && i < codes.length; e++) {
        while (i < codes.length && codes[i] !== 72) i++;
        var kind = parseInt(values[i], 10) || 0;
        i++;
        var f = {};
        var knots = [], ctrl = [], weights = [], fit = [];
        // From AutoCAD 2010's files on, a spline edge counts its fit points with 97. Before
        // them a 97 after a spline is the path's own count of source objects, which ends it,
        // as it ends any other edge's path. Fit points or tangents, or the path's 97, follow
        // a fit count; the source objects' handles, the next path or the pattern follow the
        // path's.
        var fitCount = kind === 4;
        while (i < codes.length && codes[i] !== 72 && codes[i] !== 92 &&
            (codes[i] !== 97 || (fitCount && vwDxfFitFollows(codes[i + 1])))) {
          var kc = codes[i];
          if (kc === 97) fitCount = false;
          if (kind === 4 && kc === 40) knots.push(num(i));
          else if (kind === 4 && (kc === 10 || kc === 20)) ctrl.push(num(i));
          else if (kind === 4 && kc === 42) weights.push(num(i));
          else if (kind === 4 && (kc === 11 || kc === 21)) fit.push(num(i));
          else if (!(kc in f)) f[kc] = num(i);
          i++;
        }
        var edge = vwDxfEdge(ctx, m, kind, f, knots, ctrl, weights, fit);
        // Each edge carries the path on; a corner it shares with the last is written once
        var from = 0;
        if (pts.length && edge.length) {
          var lx = pts[pts.length - 2], ly = pts[pts.length - 1];
          var near = 1e-9 * (1 + Math.abs(lx) + Math.abs(ly));
          if (Math.abs(lx - edge[0]) < near && Math.abs(ly - edge[1]) < near) from = 2;
        }
        for (var q = from; q < edge.length; q++) pts.push(edge[q]);
      }
    }
    if (pts.length >= 6) paths.push(pts);
  }
  return { paths: vwDxfIslands(paths, vwDxfInt(ent, 75, 0)), next: i };
}

function vwDxfFitFollows(code) {
  return code === 11 || code === 12 || code === 13 || code === 97 || code === 72;
}

/*
 * The paths a hatch's style keeps. Normal hatches every other level of nesting, which the
 * even-odd rule does by itself; outer keeps the outside and the islands just inside it; ignore
 * keeps the outside alone. How deep a path is nested is how many others hold its first corner,
 * which costs paths times points: past VW_DXF_ISLANDS_MOST every path is kept, and drawn as a
 * normal hatch is.
 */
var VW_DXF_ISLANDS_MOST = 1000000;

function vwDxfIslands(paths, style) {
  if (style !== 1 && style !== 2) return paths;
  var points = 0;
  for (var p = 0; p < paths.length; p++) points += paths[p].length / 2;
  if (paths.length * points > VW_DXF_ISLANDS_MOST) return paths;
  var keep = [];
  for (var i = 0; i < paths.length; i++) {
    var depth = 0;
    for (var j = 0; j < paths.length; j++) {
      if (j !== i && vwDxfInside(paths[j], paths[i][0], paths[i][1])) depth++;
    }
    if (depth <= (style === 1 ? 1 : 0)) keep.push(paths[i]);
  }
  return keep.length ? keep : paths;
}

function vwDxfInside(pts, x, y) {
  var inside = false;
  var n = pts.length / 2;
  for (var i = 0, j = n - 1; i < n; j = i++) {
    var xi = pts[2 * i], yi = pts[2 * i + 1], xj = pts[2 * j], yj = pts[2 * j + 1];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function vwDxfEdge(ctx, m, kind, f, knots, ctrl, weights, fit) {
  var out = [];
  var ccw = f[73] !== 0;
  if (kind === 1) return [f[10] || 0, f[20] || 0, f[11] || 0, f[21] || 0];
  if (kind === 2 || kind === 3) {
    var a0 = (f[50] || 0) * Math.PI / 180, a1 = (f[51] || 0) * Math.PI / 180;
    var full = Math.abs((f[51] || 0) - (f[50] || 0)) >= 360;
    var ratio = f[40] || 1;
    // An ellipse edge gives true angles from its centre, not the ellipse's parameter, which
    // differ off the axes of a flattened one, as ezdxf reads them
    if (kind === 3) {
      a0 = Math.atan2(Math.sin(a0) / ratio, Math.cos(a0));
      a1 = Math.atan2(Math.sin(a1) / ratio, Math.cos(a1));
    }
    // A clockwise edge's angles are written as its mirror's
    if (!ccw) {
      a0 = -a0;
      a1 = -a1;
    }
    var sweep = a1 - a0;
    if (full) sweep = ccw ? 2 * Math.PI : -2 * Math.PI;
    else sweep = ccw ? vwDxfTurn(sweep) : -vwDxfTurn(-sweep);
    var cx = f[10] || 0, cy = f[20] || 0;
    if (kind === 2) {
      var r = f[40] || 0;
      return vwDxfArcPoints(cx, cy, r, a0, sweep, vwDxfSteps(ctx, r * vwDxfScaleOf(m), sweep), out);
    }
    var mx = f[11] || 0, my = f[21] || 0;
    var major = Math.sqrt(mx * mx + my * my);
    return vwDxfEllipsePoints(cx, cy, mx, my, -my * ratio, mx * ratio, a0, sweep,
      vwDxfSteps(ctx, major * vwDxfScaleOf(m), sweep), out);
  }
  if (kind === 4) {
    if (ctrl.length >= 4) return vwDxfNurbs(ctx, m, f[94] || 3, knots, ctrl, weights, out);
    return vwDxfThrough(fit, false, out);
  }
  return out;
}

/*
 * A hatch's paths, and its pattern's lines once asked for, in its own plane, worked out once for
 * each scale it is drawn at: a block inserted thousands of times would otherwise flatten and sort
 * them again for every copy, work no budget counts. The scale is all of the transform that
 * changes them, through how finely a curve is flattened.
 */
function vwDxfHatchOnce(ctx, m, ent) {
  var kept = ent.vwHatches || (ent.vwHatches = {});
  var key = vwDxfScaleOf(m) + " " + ctx.tol;
  return kept[key] || (kept[key] = { hp: vwDxfHatchPaths(ctx, m, ent), lines: undefined });
}

/* The pattern's lines through [m], or false for a pattern too fine to draw line by line. */
function vwDxfHatchPattern(sk, m, hatch, ent, look) {
  if (hatch.lines === undefined) hatch.lines = vwDxfHatchLines(ent, hatch.hp.next, hatch.hp.paths);
  var lines = hatch.lines;
  if (!lines) return false;
  var pieces = lines.pieces, dots = lines.dots;
  for (var q = 0; q < pieces.length; q++) vwDxfRun(sk, m, pieces[q], false, look, false);
  for (var z = 0; z < dots.length; z += 2) vwDxfPoint(sk, m, dots[z], dots[z + 1], look.colour, 0);
  return true;
}

/*
 * The lines of a patterned hatch, cut to its boundary.
 *
 * Each line of a pattern is a family of parallel lines, through its base point at its angle and
 * again at every offset from there; in a DXF they are written already scaled and turned by the
 * hatch's own scale and angle. Each line is cut where it crosses the boundary, keeping what lies
 * inside by the even-odd rule, which is how islands stay clear, and then broken into its dashes
 * from its own origin. Answers null for a pattern so fine it would be thousands of lines across
 * the hatch, which is drawn as a faint fill instead, as it would read at that size anyway.
 */
var VW_DXF_HATCH_LINES = 2000;
var VW_DXF_HATCH_PIECES = 100000;

function vwDxfHatchLines(ent, from, paths) {
  var codes = ent.codes, values = ent.values;
  var families = [];
  var f = null;
  for (var i = from; i < codes.length; i++) {
    var k = codes[i], v = parseFloat(values[i]) || 0;
    if (k === 53) {
      f = { angle: v * Math.PI / 180, bx: 0, by: 0, ox: 0, oy: 0, dashes: [] };
      families.push(f);
    } else if (f) {
      if (k === 43) f.bx = v;
      else if (k === 44) f.by = v;
      else if (k === 45) f.ox = v;
      else if (k === 46) f.oy = v;
      else if (k === 49) f.dashes.push(v);
      else if (k !== 79) f = null;
    }
  }
  if (!families.length) return null;
  var edges = [];
  var min = [Infinity, Infinity], max = [-Infinity, -Infinity];
  for (var p = 0; p < paths.length; p++) {
    var pts = paths[p];
    var n = pts.length / 2;
    for (var j = 0; j < n; j++) {
      var jn = (j + 1) % n;
      edges.push(pts[2 * j], pts[2 * j + 1], pts[2 * jn], pts[2 * jn + 1]);
      min[0] = Math.min(min[0], pts[2 * j]);
      min[1] = Math.min(min[1], pts[2 * j + 1]);
      max[0] = Math.max(max[0], pts[2 * j]);
      max[1] = Math.max(max[1], pts[2 * j + 1]);
    }
  }
  var lines = 0;
  var pieces = [];
  var dots = [];
  // Every step along the dashes, drawn or not: a pattern of gaps alone draws nothing to count,
  // and one of dashes too short to move a line on never ends
  var steps = 0;
  for (var fi = 0; fi < families.length; fi++) {
    f = families[fi];
    var dx = Math.cos(f.angle), dy = Math.sin(f.angle);
    // How far apart the lines are, across them
    var across = f.oy * dx - f.ox * dy;
    if (!(Math.abs(across) > 1e-12)) continue;
    var lo = Infinity, hi = -Infinity;
    for (var c = 0; c < 4; c++) {
      var cx = c & 1 ? max[0] : min[0], cy = c & 2 ? max[1] : min[1];
      var off = ((cy - f.by) * dx - (cx - f.bx) * dy) / across;
      lo = Math.min(lo, off);
      hi = Math.max(hi, off);
    }
    var k0 = Math.floor(lo), k1 = Math.ceil(hi);
    lines += k1 - k0 + 1;
    if (lines > VW_DXF_HATCH_LINES) return null;
    var total = 0;
    for (var di = 0; di < f.dashes.length; di++) total += Math.abs(f.dashes[di]);
    var dashed = f.dashes.length > 1 && total > 0;
    for (var kk = k0; kk <= k1; kk++) {
      var ox = f.bx + kk * f.ox, oy = f.by + kk * f.oy;
      var ts = [];
      for (var e = 0; e < edges.length; e += 4) {
        var ex = edges[e + 2] - edges[e], ey = edges[e + 3] - edges[e + 1];
        var den = dx * ey - dy * ex;
        if (!den) continue;
        var wx = edges[e] - ox, wy = edges[e + 1] - oy;
        var u = (wx * dy - wy * dx) / den;
        // Half open, so a line through a corner shared by two edges counts it once
        if (u < 0 || u >= 1) continue;
        ts.push((wx * ey - wy * ex) / den);
      }
      ts.sort(function (a, b) { return a - b; });
      for (var t = 0; t + 1 < ts.length; t += 2) {
        var s0 = ts[t], s1 = ts[t + 1];
        if (!dashed) {
          pieces.push([ox + dx * s0, oy + dy * s0, ox + dx * s1, oy + dy * s1]);
        } else {
          // From the start of the repeat at or before s0, element by element
          var at = s0 - (((s0 % total) + total) % total);
          var idx = 0;
          while (at <= s1) {
            var dash = f.dashes[idx];
            var end = at + Math.abs(dash);
            if (dash > 0 && end > s0) {
              var a = Math.max(at, s0), b = Math.min(end, s1);
              if (b > a) pieces.push([ox + dx * a, oy + dy * a, ox + dx * b, oy + dy * b]);
            } else if (dash === 0 && at >= s0) dots.push(ox + dx * at, oy + dy * at);
            at = end;
            idx = (idx + 1) % f.dashes.length;
            if (pieces.length + dots.length / 2 > VW_DXF_HATCH_PIECES) return null;
            if (++steps > 4 * VW_DXF_HATCH_PIECES) return null;
          }
        }
        if (pieces.length > VW_DXF_HATCH_PIECES) return null;
      }
    }
  }
  return { pieces: pieces, dots: dots };
}

// ---------------------------------------------------------------------------
// Entities
// ---------------------------------------------------------------------------

/*
 * Draws one entity into the sketch, through what [ctx] carries down from the inserts above it:
 * { m, colour, dashes, layer, depth, stack, tol, top }.
 */
function vwDxfDraw(d, sk, ctx, ent) {
  if (++sk.visits > VW_DXF_VISITS_MOST) throw vwDxfTooLarge();
  if (vwDxfInt(ent, 60, 0) === 1) return;
  var layer = vwDxfName(ent, 8, "0");
  // In a block, what is on layer 0 takes the layer of the insert it is drawn through
  if (layer === "0" && ctx.layer) layer = ctx.layer;
  var l = d.layers[layer];
  // An insert on a layer that is off still shows what its block has on other layers, as ezdxf
  // draws it; only a frozen layer hides the block whole
  if (l && (l.frozen || (l.off && ent.type !== "INSERT"))) return;
  var type = ent.type;
  var colour = vwDxfColour(d, ent, layer, ctx);
  var look = { colour: colour, dashes: null };
  var plane = vwDxfPlane(ctx, ent);
  var num = function (code, fallback) { return vwDxfNum(ent, code, fallback); };

  switch (type) {
    case "LINE": {
      // A line's ends are in world space, not a plane of its own
      look.dashes = vwDxfDashes(d, ent, layer, ctx, ctx.m);
      vwDxfRun(sk, ctx.m, [num(10, 0), num(20, 0), num(11, 0), num(21, 0)], false, look);
      sk.count++;
      return;
    }
    case "XLINE":
    case "RAY": {
      // Lines with no end, drawn across the rest of the drawing once its extents are known
      var m0 = ctx.m;
      var px = num(10, 0), py = num(20, 0), qx = num(11, 1), qy = num(21, 0);
      sk.rays.push({
        x: m0[0] * px + m0[2] * py + m0[4], y: m0[1] * px + m0[3] * py + m0[5],
        dx: m0[0] * qx + m0[2] * qy, dy: m0[1] * qx + m0[3] * qy,
        both: type === "XLINE", look: { colour: colour, dashes: vwDxfDashes(d, ent, layer, ctx, m0) }
      });
      sk.count++;
      return;
    }
    case "CIRCLE":
    case "ARC": {
      var r = num(40, 0);
      if (!(r > 0)) return;
      look.dashes = vwDxfDashes(d, ent, layer, ctx, plane);
      var a0 = 0, sweep = 2 * Math.PI;
      if (type === "ARC") {
        a0 = num(50, 0) * Math.PI / 180;
        sweep = vwDxfTurn(num(51, 360) * Math.PI / 180 - a0);
      }
      vwDxfRun(sk, plane, vwDxfArcPoints(num(10, 0), num(20, 0), r, a0, sweep,
        vwDxfSteps(ctx, r * vwDxfScaleOf(plane), sweep), []), false, look);
      sk.count++;
      return;
    }
    case "ELLIPSE": {
      // Centre and major axis in world space; the minor axis is the normal crossed with the
      // major, at the ratio's length, so a mirrored ellipse runs the other way round
      look.dashes = vwDxfDashes(d, ent, layer, ctx, ctx.m);
      var mx = num(11, 1), my = num(21, 0), mz = num(31, 0);
      var ratio = num(40, 1);
      var ocs = vwDxfOcs(ent);
      var nz = ocs ? ocs.z : [0, 0, 1];
      var t0 = num(41, 0), es = vwDxfTurn(num(42, 2 * Math.PI) - t0);
      var major = Math.sqrt(mx * mx + my * my + mz * mz);
      vwDxfRun(sk, ctx.m, vwDxfEllipsePoints(num(10, 0), num(20, 0), mx, my,
        (nz[1] * mz - nz[2] * my) * ratio, (nz[2] * mx - nz[0] * mz) * ratio, t0, es,
        vwDxfSteps(ctx, major * vwDxfScaleOf(ctx.m), es), []), false, look);
      sk.count++;
      return;
    }
    case "LWPOLYLINE": {
      look.dashes = vwDxfDashes(d, ent, layer, ctx, plane);
      var corners = [], bulges = [], widths = [];
      var width = num(43, 0);
      for (var ci = 0; ci < ent.codes.length; ci++) {
        var code = ent.codes[ci], val = parseFloat(ent.values[ci]) || 0;
        if (code === 10) {
          corners.push(val);
          bulges.push(0);
          widths.push(width, width);
        } else if (code === 20) corners.push(val);
        else if (code === 42 && bulges.length) bulges[bulges.length - 1] = val;
        else if (code === 40 && widths.length) widths[widths.length - 2] = val;
        else if (code === 41 && widths.length) widths[widths.length - 1] = val;
      }
      vwDxfPolyline(sk, ctx, plane, corners, bulges, (vwDxfInt(ent, 70, 0) & 1) !== 0, look, widths);
      sk.count++;
      return;
    }
    case "POLYLINE": {
      vwDxfOldPolyline(d, sk, ctx, ent, layer, look);
      sk.count++;
      return;
    }
    case "SPLINE": {
      look.dashes = vwDxfDashes(d, ent, layer, ctx, ctx.m);
      var knots = [], ctrl = [], weights = [], fit = [];
      for (var si = 0; si < ent.codes.length; si++) {
        var sc = ent.codes[si], sv = parseFloat(ent.values[si]) || 0;
        if (sc === 40) knots.push(sv);
        else if (sc === 41) weights.push(sv);
        else if (sc === 10 || sc === 20) ctrl.push(sv);
        else if (sc === 11 || sc === 21) fit.push(sv);
      }
      var sp = ctrl.length >= 4
        ? vwDxfNurbs(ctx, ctx.m, vwDxfInt(ent, 71, 3), knots, ctrl, weights, [])
        : vwDxfThrough(fit, (vwDxfInt(ent, 70, 0) & 1) !== 0, []);
      vwDxfRun(sk, ctx.m, sp, false, look);
      sk.count++;
      return;
    }
    case "POINT": {
      var mode = parseInt(d.header.$PDMODE, 10) || 0;
      if ((mode & 7) === 1 && !(mode & 96)) return;
      if (vwDxfPoint(sk, ctx.m, num(10, 0), num(20, 0), colour, mode)) sk.count++;
      return;
    }
    case "SOLID":
    case "TRACE":
    case "3DFACE": {
      var q = [num(10, 0), num(20, 0), num(11, 0), num(21, 0), num(12, 0), num(22, 0),
        num(13, num(12, 0)), num(23, num(22, 0))];
      if (type === "3DFACE") {
        // Its corners in world space, in order, an edge hidden where its flag says
        var hidden = vwDxfInt(ent, 70, 0);
        for (var fe = 0; fe < 4; fe++) {
          if (hidden & (1 << fe)) continue;
          var ne = (fe + 1) % 4;
          vwDxfRun(sk, ctx.m, [q[2 * fe], q[2 * fe + 1], q[2 * ne], q[2 * ne + 1]], false, look);
        }
      } else {
        // A solid's corners go 1, 2, 4, 3 round, the order they were picked in
        vwDxfFill(sk, plane, [[q[0], q[1], q[2], q[3], q[6], q[7], q[4], q[5]]], look);
      }
      sk.count++;
      return;
    }
    case "HATCH": {
      var hatch = vwDxfHatchOnce(ctx, plane, ent);
      var hp = hatch.hp;
      if (!hp.paths.length) return;
      var solid = vwDxfInt(ent, 70, 0) === 1;
      if (solid || !vwDxfHatchPattern(sk, plane, hatch, ent, look)) {
        // A solid fill, or a pattern too fine to draw line by line, drawn faint
        vwDxfFill(sk, plane, hp.paths, { colour: colour, faint: !solid });
      }
      sk.count++;
      return;
    }
    case "TEXT":
    case "ATTRIB":
    case "ATTDEF": {
      // An attribute's definition shows only where it was drawn, not in each insert of its block
      if (type === "ATTDEF" && !ctx.top) return;
      if (type !== "TEXT" && (vwDxfInt(ent, 70, 0) & 1)) return;
      vwDxfText(d, sk, ent, plane, colour);
      return;
    }
    case "MTEXT": {
      vwDxfMtext(d, sk, ctx, ent, colour);
      return;
    }
    case "INSERT":
    case "ACAD_TABLE": {
      // A table is drawn by AutoCAD into a block, and placed as an insert places one
      vwDxfInsert(d, sk, ctx, ent, plane, layer, colour, look);
      return;
    }
    case "IMAGE": {
      // The picture itself is a file beside the drawing, not in it: its frame shows where it goes
      var u = [num(11, 1), num(21, 0)], w = [num(12, 0), num(22, 1)];
      var iw = num(13, 1), ih = num(23, 1);
      var ix = num(10, 0), iy = num(20, 0);
      vwDxfRun(sk, ctx.m, [ix, iy, ix + u[0] * iw, iy + u[1] * iw,
        ix + u[0] * iw + w[0] * ih, iy + u[1] * iw + w[1] * ih, ix + w[0] * ih, iy + w[1] * ih], true, look);
      sk.count++;
      return;
    }
    case "MLINE": {
      vwDxfMline(sk, ctx, ent, look);
      return;
    }
    case "DIMENSION":
    case "ARC_DIMENSION":
    case "LARGE_RADIAL_DIMENSION": {
      // AutoCAD draws a dimension into a block of its own, in place, which is drawn as it stands
      var name = vwDxfName(ent, 2, "");
      var block = d.blocks[name];
      if (!block) {
        vwDxfSkip(sk, type);
        return;
      }
      vwDxfBlock(d, sk, ctx, name, block, ctx.m, layer, colour, vwDxfDashes(d, ent, layer, ctx, ctx.m));
      sk.count++;
      return;
    }
    case "LEADER": {
      var lp = [];
      for (var li = 0; li < ent.codes.length; li++) {
        if (ent.codes[li] === 10 || ent.codes[li] === 20) lp.push(parseFloat(ent.values[li]) || 0);
      }
      if (lp.length < 4) return;
      // 72 says the leader was drawn as a curve through its points
      vwDxfRun(sk, ctx.m, vwDxfInt(ent, 72, 0) === 1 ? vwDxfThrough(lp, false, []) : lp, false, look);
      if (vwDxfInt(ent, 71, 1)) {
        var size = (parseFloat(d.header.$DIMASZ) || 0.18) * (parseFloat(d.header.$DIMSCALE) || 1);
        vwDxfArrow(sk, ctx.m, lp, size, look);
      }
      sk.count++;
      return;
    }
    case "MULTILEADER":
    case "MLEADER": {
      vwDxfMleader(sk, ctx, ent, look);
      return;
    }
    case "VIEWPORT":
    case "SEQEND":
    case "ENDBLK":
      return;
    default:
      vwDxfSkip(sk, type);
  }
}

function vwDxfSkip(sk, type) {
  sk.skipped[type] = (sk.skipped[type] || 0) + 1;
}

/*
 * A polyline's corners, [x, y, ...], with the bulge of the stretch after each and the widths,
 * [from, to, ...], that stretch starts and ends at. Stretches of one width running together are
 * one line, so that their corners join and a pattern runs on through them.
 */
function vwDxfPolyline(sk, ctx, m, corners, bulges, closed, look, widths) {
  var n = corners.length / 2;
  if (n < 1) return;
  var last = closed ? n : n - 1;
  var i = 0;
  do {
    var from = widths[2 * i], to = widths[2 * i + 1];
    var pts = [corners[2 * i], corners[2 * i + 1]];
    while (i < last) {
      var j = (i + 1) % n;
      vwDxfBulge(ctx, m, corners[2 * i], corners[2 * i + 1], corners[2 * j], corners[2 * j + 1],
        bulges[i], pts);
      i++;
      if (from !== to || widths[2 * i] !== from || widths[2 * i + 1] !== from) break;
    }
    if (n === 1) pts.push(corners[0], corners[1]);
    if (from !== to) vwDxfTaper(sk, m, pts, from, to, look);
    else if (from > 0) vwDxfBand(sk, m, pts, from, look);
    else vwDxfRun(sk, m, pts, false, look);
  } while (i < last);
}

/* A line of one width, which drawing.js strokes that wide. */
function vwDxfBand(sk, m, pts, width, look) {
  var xy = [];
  for (var k = 0; k < pts.length; k += 2) {
    var x = m[0] * pts[k] + m[2] * pts[k + 1] + m[4];
    var y = m[1] * pts[k] + m[3] * pts[k + 1] + m[5];
    if (!(Math.abs(x) < 1e15 && Math.abs(y) < 1e15)) return;
    xy.push(x, y);
    vwDxfGrow(sk, x, y);
  }
  sk.wide.push({ colour: look.colour, width: width * vwDxfScaleOf(m), xy: xy });
  sk.vertices += xy.length / 2;
  if (sk.vertices + sk.held > sk.most) throw vwDxfTooLarge();
}

/*
 * A stretch that starts [from] wide and ends [to] wide, as an arrowhead does: its outline
 * filled, up one side and back down the other, with a thin line along its middle that keeps the
 * narrow end in sight at any zoom.
 */
function vwDxfTaper(sk, m, pts, from, to, look) {
  var n = pts.length / 2;
  var along = [0];
  for (var i = 1; i < n; i++) {
    var ex = pts[2 * i] - pts[2 * i - 2], ey = pts[2 * i + 1] - pts[2 * i - 1];
    along.push(along[i - 1] + Math.sqrt(ex * ex + ey * ey));
  }
  var len = along[n - 1];
  if (!(len > 0)) return;
  var up = [], down = [];
  for (var k = 0; k < n; k++) {
    // Square to the line from the point before to the point after
    var a = Math.max(0, k - 1), b = Math.min(n - 1, k + 1);
    var dx = pts[2 * b] - pts[2 * a], dy = pts[2 * b + 1] - pts[2 * a + 1];
    var half = (from + (to - from) * along[k] / len) / 2 / (Math.sqrt(dx * dx + dy * dy) || 1);
    up.push(pts[2 * k] - dy * half, pts[2 * k + 1] + dx * half);
    down.unshift(pts[2 * k] + dy * half, pts[2 * k + 1] - dx * half);
  }
  vwDxfFill(sk, m, [up.concat(down)], look);
  vwDxfRun(sk, m, pts, false, { colour: look.colour, dashes: null });
}

/* A POLYLINE with its VERTEX children: a 2D or 3D polyline, a mesh, or a polyface. */
function vwDxfOldPolyline(d, sk, ctx, ent, layer, look) {
  var flags = vwDxfInt(ent, 70, 0);
  var verts = ent.children || [];
  var is3d = (flags & (8 | 16 | 64)) !== 0;
  var m = is3d ? ctx.m : vwDxfPlane(ctx, ent);
  look.dashes = vwDxfDashes(d, ent, layer, ctx, m);
  if (flags & 64) {
    // A polyface: its corners, then faces naming them, an edge hidden where its number is negative
    var pos = [];
    for (var i = 0; i < verts.length; i++) {
      var v = verts[i];
      var vf = vwDxfInt(v, 70, 0);
      if ((vf & 128) && !(vf & 64)) {
        var face = [];
        for (var k = 71; k <= 74; k++) {
          var ix = vwDxfInt(v, k, 0);
          if (ix) face.push(ix);
        }
        for (var e = 0; e < face.length; e++) {
          if (face[e] < 0) continue;
          var pa = pos[Math.abs(face[e]) - 1], pb = pos[Math.abs(face[(e + 1) % face.length]) - 1];
          if (pa && pb) vwDxfRun(sk, m, [pa[0], pa[1], pb[0], pb[1]], false, look);
        }
      } else pos.push([vwDxfNum(v, 10, 0), vwDxfNum(v, 20, 0)]);
    }
    return;
  }
  if (flags & 16) {
    // A mesh, M by N corners, drawn as its grid
    var mc = vwDxfInt(ent, 71, 0), nc = vwDxfInt(ent, 72, 0);
    if (mc < 1 || nc < 1 || mc * nc > verts.length) return;
    for (var r = 0; r < mc; r++) {
      var row = [];
      for (var c = 0; c < nc; c++) row.push(vwDxfNum(verts[r * nc + c], 10, 0), vwDxfNum(verts[r * nc + c], 20, 0));
      vwDxfRun(sk, m, row, (flags & 32) !== 0, look);
    }
    for (var c2 = 0; c2 < nc; c2++) {
      var col = [];
      for (var r2 = 0; r2 < mc; r2++) col.push(vwDxfNum(verts[r2 * nc + c2], 10, 0), vwDxfNum(verts[r2 * nc + c2], 20, 0));
      vwDxfRun(sk, m, col, (flags & 1) !== 0, look);
    }
    return;
  }
  var corners = [], bulges = [], widths = [];
  var from = is3d ? 0 : vwDxfNum(ent, 40, 0), to = is3d ? 0 : vwDxfNum(ent, 41, 0);
  for (var j = 0; j < verts.length; j++) {
    var vv = verts[j];
    // A spline's frame: the polyline before it was smoothed, whose smoothed corners follow
    if (vwDxfInt(vv, 70, 0) & 16) continue;
    corners.push(vwDxfNum(vv, 10, 0), vwDxfNum(vv, 20, 0));
    bulges.push(is3d ? 0 : vwDxfNum(vv, 42, 0));
    widths.push(is3d ? 0 : vwDxfNum(vv, 40, from), is3d ? 0 : vwDxfNum(vv, 41, to));
  }
  vwDxfPolyline(sk, ctx, m, corners, bulges, (flags & 1) !== 0, look, widths);
}

/*
 * A multiline: several lines side by side along the same corners. Each corner, 11, gives each
 * line's offset along that corner's mitre, 13, as the first of its 41 values.
 */
function vwDxfMline(sk, ctx, ent, look) {
  var codes = ent.codes, values = ent.values;
  var lines = Math.max(0, vwDxfInt(ent, 73, 0));
  var closed = (vwDxfInt(ent, 71, 0) & 2) !== 0;
  var paths = [];
  for (var k = 0; k < lines; k++) paths.push([]);
  var vx = 0, vy = 0, mx = 0, my = 0, line = -1, first = false;
  for (var i = 0; i < codes.length; i++) {
    var c = codes[i], v = parseFloat(values[i]) || 0;
    if (c === 11) {
      vx = v;
      line = -1;
    } else if (c === 21) vy = v;
    else if (c === 13) mx = v;
    else if (c === 23) my = v;
    else if (c === 74) {
      line++;
      first = true;
    } else if (c === 41 && first && line >= 0 && line < lines) {
      paths[line].push(vx + mx * v, vy + my * v);
      first = false;
    }
  }
  var any = false;
  for (var p = 0; p < paths.length; p++) {
    if (paths[p].length >= 4) {
      vwDxfRun(sk, ctx.m, paths[p], closed, look);
      any = true;
    }
  }
  if (any) sk.count++;
  else vwDxfSkip(sk, ent.type);
}

/* An arrowhead [size] long at the first point of [pts], pointing back along the first stretch. */
function vwDxfArrow(sk, m, pts, size, look) {
  var dx = pts[2] - pts[0], dy = pts[3] - pts[1];
  var len = Math.sqrt(dx * dx + dy * dy);
  if (!(len > 0) || !(size > 0)) return;
  dx /= len;
  dy /= len;
  var bx = pts[0] + dx * size, by = pts[1] + dy * size;
  var w = size / 6;
  vwDxfFill(sk, m, [[pts[0], pts[1], bx - dy * w, by + dx * w, bx + dy * w, by - dx * w]], look);
}

/*
 * An insert: its block drawn at its point, scale and angle, as many times as its rows and
 * columns say, and its attributes after it. The rows and columns step in the insert's turned
 * axes but are not scaled with the block.
 */
function vwDxfInsert(d, sk, ctx, ent, plane, layer, colour, look) {
  var name = vwDxfName(ent, 2, "");
  var block = d.blocks[name];
  if (!block || block.xref) {
    vwDxfSkip(sk, block ? "XREF" : "INSERT");
  } else {
    // A table's 41, 70 and 71 are its own, not an insert's scale, columns and rows
    var array = ent.type === "INSERT";
    var sx = array ? vwDxfNum(ent, 41, 1) || 1 : 1, sy = array ? vwDxfNum(ent, 42, 1) || 1 : 1;
    var a = vwDxfNum(ent, 50, 0) * Math.PI / 180;
    var cols = array ? Math.max(1, vwDxfInt(ent, 70, 1)) : 1;
    var rows = array ? Math.max(1, vwDxfInt(ent, 71, 1)) : 1;
    var cs = vwDxfNum(ent, 44, 0), rs = vwDxfNum(ent, 45, 0);
    if (cols * rows > VW_DXF_ARRAY_MOST) cols = rows = 1;
    var c = Math.cos(a), s = Math.sin(a);
    var dashes = vwDxfDashes(d, ent, layer, ctx, plane);
    for (var r = 0; r < rows; r++) {
      for (var k = 0; k < cols; k++) {
        var ox = k * cs, oy = r * rs;
        var local = [
          c * sx, s * sx, -s * sy, c * sy,
          vwDxfNum(ent, 10, 0) + c * (ox - sx * block.x) - s * (oy - sy * block.y),
          vwDxfNum(ent, 20, 0) + s * (ox - sx * block.x) + c * (oy - sy * block.y)
        ];
        vwDxfBlock(d, sk, ctx, name, block, vwDxfMul(plane, local), layer, colour, dashes);
      }
    }
    sk.count++;
  }
  var attribs = ent.children || [];
  for (var i = 0; i < attribs.length; i++) vwDxfDraw(d, sk, ctx, attribs[i]);
}

/* A block's entities, drawn through [m], with the look ByBlock entities inside it take. */
function vwDxfBlock(d, sk, ctx, name, block, m, layer, colour, dashes) {
  if (ctx.depth >= VW_DXF_DEPTH || ctx.stack.indexOf(name) >= 0) return;
  var inner = {
    m: m,
    colour: colour,
    dashes: dashes,
    layer: layer,
    depth: ctx.depth + 1,
    stack: ctx.stack.concat([name]),
    tol: ctx.tol,
    top: false
  };
  for (var i = 0; i < block.entities.length; i++) vwDxfDraw(d, sk, inner, block.entities[i]);
}

/*
 * A multileader: its leader lines, arrowheads and words. They sit in its context data, each
 * leader between 302 LEADER{ and 303, each of its lines between 304 LEADER_LINE{ and 305. A line
 * runs from its points to the leader's landing point, then along the dogleg.
 */
function vwDxfMleader(sk, ctx, ent, look) {
  var codes = ent.codes, values = ent.values;
  var leader = null, line = null;
  var text = null, tx = 0, ty = 0, th = 0, rot = 0, arrow = 0, attach = 0, width = 0;
  // The text's 171, how it hangs from its point, is in the context data; the multileader's
  // own 171 after it is the weight of its lines
  var context = false;
  var drawn = false;
  var num = function (i) { return parseFloat(values[i]) || 0; };
  for (var i = 0; i < codes.length; i++) {
    var c = codes[i], v = values[i];
    var marker = v.trim();
    if (c === 300 && marker === "CONTEXT_DATA{") context = true;
    else if (c === 301 && marker === "}" && !leader && !line) context = false;
    else if (c === 302 && marker === "LEADER{") {
      leader = { x: 0, y: 0, dx: 0, dy: 0, dog: 0, lines: [] };
    } else if (c === 303 && leader) {
      for (var l = 0; l < leader.lines.length; l++) {
        var pts = leader.lines[l].concat([leader.x, leader.y]);
        vwDxfRun(sk, ctx.m, pts, false, look);
        vwDxfArrow(sk, ctx.m, pts, arrow, look);
        drawn = true;
      }
      if (leader.dog > 0) {
        vwDxfRun(sk, ctx.m, [leader.x, leader.y, leader.x + leader.dx * leader.dog,
          leader.y + leader.dy * leader.dog], false, look);
      }
      leader = null;
    } else if (c === 304 && marker === "LEADER_LINE{") {
      line = [];
    } else if (c === 305 && line) {
      if (leader && line.length >= 2) leader.lines.push(line);
      line = null;
    } else if (line) {
      if (c === 10 || c === 20) line.push(num(i));
    } else if (leader) {
      if (c === 10) leader.x = num(i);
      else if (c === 20) leader.y = num(i);
      else if (c === 11) leader.dx = num(i);
      else if (c === 21) leader.dy = num(i);
      else if (c === 40) leader.dog = num(i);
    } else if (c === 304 && text === null) text = v;
    else if (c === 12) tx = num(i);
    else if (c === 22) ty = num(i);
    else if (c === 41 && !th) th = num(i);
    else if (c === 42 && context && !rot) rot = num(i);
    else if (c === 43 && context && !width) width = num(i);
    else if (c === 140 && !arrow) arrow = num(i);
    else if (c === 171 && context && !attach) attach = parseInt(v, 10) || 1;
  }
  if (text !== null && th > 0) {
    var lines = vwDxfMtextLines(text);
    if (/\S/.test(lines.join(""))) {
      if (attach < 1 || attach > 9) attach = 1;
      vwDxfAddText(sk, ctx.m, tx, ty, rot, th, 1, 0, lines, [0, 0.5, 1][(attach - 1) % 3],
        [1, 0.5, 0][Math.floor((attach - 1) / 3)], look.colour,
        { block: true, wrap: width > 0 ? width / th : 0 });
      drawn = true;
    }
  }
  if (drawn) sk.count++;
  else vwDxfSkip(sk, ent.type);
}

// ---------------------------------------------------------------------------
// The whole drawing
// ---------------------------------------------------------------------------

/*
 * Roughly how large the drawing is, for the curve tolerance: from the points its entities give,
 * and when those are all one point, as in a drawing that is a single insert, from its blocks'.
 * Only codes that are places count. A hatch's first point is its elevation, always nought; 11 is
 * a direction for MTEXT, XLINE, RAY and others and an axis for ELLIPSE, measured from 10. Either
 * read as a place would stretch a drawing far from the origin, as a surveyed site is, to reach
 * back to it, and cut its curves coarse.
 */
function vwDxfRoughSize(d) {
  var box = { min: [Infinity, Infinity], max: [-Infinity, -Infinity] };
  vwDxfRoughPoints(d.entities, box);
  var size = Math.max(box.max[0] - box.min[0], box.max[1] - box.min[1]);
  if (!(size > 0)) {
    for (var name in d.blocks) vwDxfRoughPoints(d.blocks[name].entities, box);
    size = Math.max(box.max[0] - box.min[0], box.max[1] - box.min[1]);
  }
  return size > 0 && isFinite(size) ? size : 1;
}

/* The kinds whose 11 and 21 are a second place, not a direction. */
var VW_DXF_SECOND_PLACE = {
  LINE: true, TEXT: true, ATTRIB: true, ATTDEF: true, DIMENSION: true, SOLID: true, TRACE: true,
  "3DFACE": true
};

function vwDxfRoughPoints(list, box) {
  for (var i = 0; i < list.length; i++) {
    var e = list[i];
    var from = e.type === "HATCH" ? Math.max(0, e.codes.indexOf(91)) : 0;
    var second = VW_DXF_SECOND_PLACE[e.type] === true;
    // A circle reaches its radius round its centre, an ellipse its major axis
    var reach = 0;
    if (e.type === "CIRCLE" || e.type === "ARC") reach = Math.abs(vwDxfNum(e, 40, 0));
    else if (e.type === "ELLIPSE") reach = Math.sqrt(Math.pow(vwDxfNum(e, 11, 0), 2) + Math.pow(vwDxfNum(e, 21, 0), 2));
    if (!(reach < 1e15)) reach = 0;
    for (var k = from; k < e.codes.length; k++) {
      var c = e.codes[k];
      var place = c === 10 || c === 20;
      if (!place && !(second && (c === 11 || c === 21))) continue;
      var v = parseFloat(e.values[k]);
      if (!(Math.abs(v) < 1e15)) continue;
      var axis = c === 10 || c === 11 ? 0 : 1;
      var r = place ? reach : 0;
      if (v - r < box.min[axis]) box.min[axis] = v - r;
      if (v + r > box.max[axis]) box.max[axis] = v + r;
    }
  }
}

/* The drawing's unit, from $INSUNITS, as the size line names it, or "" for none said. */
var VW_DXF_UNITS = {
  1: "in", 2: "ft", 3: "mi", 4: "mm", 5: "cm", 6: "m", 7: "km", 8: "µin", 9: "mil",
  10: "yd", 11: "Å", 12: "nm", 13: "µm", 14: "dm"
};

/*
 * The drawing in [text] as a sketch to draw, holding at most [most] points. Model space is
 * drawn, as a CAD program opens on; a file with nothing there and something on a paper layout
 * has the layout drawn instead.
 */
function vwDxfRead(text, most) {
  var d = vwDxfParse(text);
  var sk = vwDxfSketch(most);
  var ctx = {
    m: VW_DXF_IDENTITY, colour: -1, dashes: null, layer: null, depth: 0, stack: [],
    tol: vwDxfRoughSize(d) * VW_DXF_TOLERANCE, top: true
  };
  var paper = [];
  for (var i = 0; i < d.entities.length; i++) {
    var e = d.entities[i];
    if (vwDxfInt(e, 67, 0) === 1) paper.push(e);
    else vwDxfDraw(d, sk, ctx, e);
  }
  // Told by the extents and not by the count, which has inserts that showed nothing
  if (!(sk.max[0] >= sk.min[0]) && !sk.rays.length && paper.length) {
    for (var p = 0; p < paper.length; p++) vwDxfDraw(d, sk, ctx, paper[p]);
  }
  vwDxfRays(sk);
  sk.units = VW_DXF_UNITS[parseInt(d.header.$INSUNITS, 10)] || "";
  // A point's mark: its size in the drawing's units, or when 0 or less a share of the screen
  sk.pointSize = parseFloat(d.header.$PDSIZE) || 0;
  return sk;
}

/* Rays and construction lines, drawn across the drawing's extents and a little past them. */
function vwDxfRays(sk) {
  if (!sk.rays.length) return;
  var w = sk.max[0] - sk.min[0], h = sk.max[1] - sk.min[1];
  if (!(w >= 0)) {
    // Nothing else drawn: the lines are the drawing, around their own points
    for (var k = 0; k < sk.rays.length; k++) vwDxfGrow(sk, sk.rays[k].x, sk.rays[k].y);
    w = sk.max[0] - sk.min[0];
    h = sk.max[1] - sk.min[1];
  }
  var reach = 2 * Math.max(w, h, 1);
  var cx = (sk.min[0] + sk.max[0]) / 2, cy = (sk.min[1] + sk.max[1]) / 2;
  for (var i = 0; i < sk.rays.length; i++) {
    var r = sk.rays[i];
    var len = Math.sqrt(r.dx * r.dx + r.dy * r.dy);
    if (!(len > 0)) continue;
    var ux = r.dx / len, uy = r.dy / len;
    // As far as the extents' far side, measured from the ray's point
    var far = reach + Math.abs(r.x - cx) + Math.abs(r.y - cy);
    var g = vwDxfGroup(sk.strokes, r.look.colour, r.look.dashes, false);
    var from = r.both ? -far : 0;
    g.xy.push(r.x + ux * from, r.y + uy * from, r.x + ux * far, r.y + uy * far);
    g.runs.push(2);
  }
}
