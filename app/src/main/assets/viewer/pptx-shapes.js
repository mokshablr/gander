/*
 * The outlines of a deck's shapes, and where the text in each goes.
 *
 * The format defines each of its preset shapes, from a rectangle to a curved connector, as
 * guides, sums over the shape's size and adjustments, and paths through them. PPTXjs drew
 * each from code of its own instead, 6,000 lines that left a dozen out and bent or stretched
 * many more. This works the definitions out as PowerPoint does, from lib/pptx/presets.js, and
 * PPTXjs calls it in their place (docs/VENDORED.md).
 *
 * The nodes it is given are PPTXjs's own: an element's children by name, a list where there
 * are several of one name, and its attributes under "attrs".
 */
var VW_EMU = 914400 / 96;

function vwAttrs(node) {
  return (node && node.attrs) || {};
}

function vwDown(node) {
  for (var i = 1; i < arguments.length && node; i++) node = node[arguments[i]];
  return node;
}

function vwList(node) {
  return node === undefined || node === "" ? [] : Array.isArray(node) ? node : [node];
}

/* The names every definition can use, for a shape w by h. Angles are in 60,000ths of a degree. */
function vwNames(w, h) {
  var ss = Math.min(w, h);
  // With nothing of Object's own in it, as a deck names its guides what it likes
  var names = Object.create(null);
  var given = {
    l: 0, t: 0, r: w, b: h, w: w, h: h, hc: w / 2, vc: h / 2, ss: ss, ls: Math.max(w, h),
    cd2: 10800000, cd4: 5400000, cd8: 2700000, "3cd4": 16200000, "3cd8": 8100000,
    "5cd8": 13500000, "7cd8": 18900000
  };
  for (var name in given) names[name] = given[name];
  [2, 3, 4, 5, 6, 8, 10, 12, 16, 32].forEach(function (n) {
    names["wd" + n] = w / n;
    names["hd" + n] = h / n;
    names["ssd" + n] = ss / n;
  });
  return names;
}

var VW_TURN = Math.PI / 10800000;

function vwWorkOut(formula, names) {
  var words = formula.trim().split(/\s+/);
  var v = words.slice(1).map(function (word) { return vwValue(word, names); });
  var x = v[0], y = v[1], z = v[2];
  var result;
  switch (words[0]) {
    case "val": result = x; break;
    case "*/": result = x * y / z; break;
    case "+-": result = x + y - z; break;
    case "+/": result = (x + y) / z; break;
    case "?:": result = x > 0 ? y : z; break;
    case "abs": result = Math.abs(x); break;
    case "at2": result = Math.atan2(y, x) / VW_TURN; break;
    case "cat2": result = x * Math.cos(Math.atan2(z, y)); break;
    case "sat2": result = x * Math.sin(Math.atan2(z, y)); break;
    case "cos": result = x * Math.cos(y * VW_TURN); break;
    case "sin": result = x * Math.sin(y * VW_TURN); break;
    case "tan": result = x * Math.tan(y * VW_TURN); break;
    case "max": result = Math.max(x, y); break;
    case "min": result = Math.min(x, y); break;
    case "mod": result = Math.sqrt(x * x + y * y + z * z); break;
    case "pin": result = y < x ? x : y > z ? z : y; break;
    case "sqrt": result = Math.sqrt(x); break;
  }
  // A shape with no height divides by it
  return isFinite(result) ? result : 0;
}

function vwValue(word, names) {
  return word in names ? names[word] : parseFloat(word) || 0;
}

function vwGuides(list, names) {
  list.forEach(function (guide) { names[guide[0]] = vwWorkOut(guide[1], names); });
}

function vwGuidesOf(node) {
  return vwList(vwDown(node, "a:gd")).map(function (gd) {
    return [vwAttrs(gd).name, String(vwAttrs(gd).fmla)];
  });
}

function vwPackedGuides(text) {
  return text ? text.split(";").map(function (guide) {
    var space = guide.indexOf(" ");
    return [guide.slice(0, space), guide.slice(space + 1)];
  }) : [];
}

/*
 * A preset worked out for a shape w by h pixels: its text rectangle and its paths, each with its
 * fill, whether it is stroked, and its steps. Undefined for a name the format does not have.
 */
function vwPreset(name, avLst, w, h) {
  if (!VW_PRESETS.hasOwnProperty(name)) return undefined;
  var parts = VW_PRESETS[name].split("|");
  var names = vwNames(w * VW_EMU, h * VW_EMU);
  vwGuides(vwPackedGuides(parts[0]), names);
  vwGuides(vwGuidesOf(avLst), names);
  vwGuides(vwPackedGuides(parts[1]), names);
  return {
    rect: parts[2] ? vwRect(parts[2].split(" "), names) : [0, 0, w, h],
    paths: parts[3].split(";").map(function (path) { return vwPath(path.split(" "), names, w, h); })
  };
}

function vwRect(sides, names) {
  return sides.map(function (side) { return vwValue(side, names) / VW_EMU; });
}

/* One path's steps in pixels: ["M", x, y], ["L", ...], ["C", ...], ["Q", ...], ["A", rx, ry, long, sweep, x, y], ["Z"]. */
function vwPath(words, names, w, h) {
  var path = { fill: "norm", stroke: true, steps: [] };
  var grid = {};
  var at = 0;
  for (; words[at].indexOf("=") > 0; at++) {
    var given = words[at].split("=");
    if (given[0] === "stroke") path.stroke = given[1] !== "false" && given[1] !== "0";
    else if (given[0] === "fill") path.fill = given[1];
    else grid[given[0]] = parseFloat(given[1]);
  }
  // A path can be on a grid of its own, stretched over the shape
  var sx = grid.w ? w / grid.w : 1 / VW_EMU;
  var sy = grid.h ? h / grid.h : 1 / VW_EMU;
  var x = 0, y = 0;
  var next = function () { return vwValue(words[at++], names); };
  while (at < words.length) {
    var letter = words[at++];
    if (letter === "Z") {
      path.steps.push(["Z"]);
    } else if (letter === "A") {
      var rx = next(), ry = next(), start = next(), sweep = next();
      // No arc goes round more than once, and SVG draws nothing for one that ends where it began
      sweep = Math.max(-21600000, Math.min(21600000, sweep));
      var from = vwOnEllipse(rx, ry, start);
      var cx = x - from[0], cy = y - from[1];
      for (var half = 1; half <= 2; half++) {
        var to = vwOnEllipse(rx, ry, start + sweep * half / 2);
        x = cx + to[0];
        y = cy + to[1];
        path.steps.push(["A", rx * sx, ry * sy, 0, sweep > 0 ? 1 : 0, x * sx, y * sy]);
      }
    } else {
      var step = [letter];
      for (var n = { M: 1, L: 1, Q: 2, C: 3 }[letter]; n > 0; n--) {
        x = next();
        y = next();
        step.push(x * sx, y * sy);
      }
      path.steps.push(step);
    }
  }
  return path;
}

/* The point of an ellipse seen from its centre at an angle, which is how the format gives an arc's ends. */
function vwOnEllipse(rx, ry, angle) {
  var a = angle * VW_TURN;
  var t = Math.atan2(rx * Math.sin(a), ry * Math.cos(a));
  if (!rx || !ry) t = a;
  return [rx * Math.cos(t), ry * Math.sin(t)];
}

function vwPathData(steps) {
  return steps.map(function (step) {
    var n = step.slice(1).map(function (v) { return Math.round(v * 1000) / 1000; });
    if (step[0] === "A") n.splice(2, 0, 0);
    return step[0] + n.join(" ");
  }).join(" ");
}

/* How much black or white the format lays over a part's fill, as LibreOffice reads it: a cube's darker side. */
var VW_SHADES = {
  darken: ["#000", 0.4], darkenLess: ["#000", 0.2], lighten: ["#fff", 0.4], lightenLess: ["#fff", 0.2]
};

/*
 * A preset as SVG, or undefined if the format has none of that name. fill is what PPTXjs
 * fills the shape with, and line its colour, width and dashes, and the heads at its ends.
 */
function vwPresetSvg(name, avLst, w, h, fill, line) {
  var preset = vwPreset(name, avLst, w, h);
  if (!preset) return undefined;
  var color = line.color || "none";
  // PPTXjs has no width for a line that gives none, which SVG then draws 1 pixel wide
  var width = parseFloat(line.width);
  if (isNaN(width)) width = 1;
  return preset.paths.map(function (path) {
    var heads = "";
    if (path.stroke && color !== "none" && !path.steps.some(function (step) { return step[0] === "Z"; })) {
      heads = vwHead(path.steps, line.tail, color, width);
      path.steps = vwReversed(path.steps);
      heads += vwHead(path.steps, line.head, color, width);
      path.steps = vwReversed(path.steps);
    }
    var d = vwPathData(path.steps);
    var filled = path.fill !== "none" && fill !== "none" && fill !== undefined;
    var svg = "<path d='" + d + "' fill='" + (filled ? fill : "none") + "'" + (path.stroke
      ? " stroke='" + color + "' stroke-width='" + width + "' stroke-dasharray='" + line.dashes + "'" : "") + " />";
    var shade = filled && VW_SHADES[path.fill];
    if (shade) svg += "<path d='" + d + "' fill='" + shade[0] + "' fill-opacity='" + shade[1] + "' />";
    return svg + heads;
  }).join("");
}

/* The same line drawn from its other end, for the head at its start. */
function vwReversed(steps) {
  var back = [];
  var point = function (step) { return step.slice(-2); };
  for (var i = steps.length - 1; i >= 0; i--) {
    var step = steps[i];
    if (i === steps.length - 1) back.push(["M"].concat(point(step)));
    if (i === 0) break;
    var to = point(steps[i - 1]);
    if (step[0] === "M") back.push(["M"].concat(to));
    else if (step[0] === "A") back.push(["A", step[1], step[2], step[3], 1 - step[4]].concat(to));
    else {
      var between = [];
      for (var k = step.length - 4; k > 0; k -= 2) between.push(step[k], step[k + 1]);
      back.push([step[0]].concat(between, to));
    }
  }
  return back;
}

/* A head's length or width, in line widths, and a line thinner than 2 points has the heads of one that wide. */
var VW_HEAD_SIZES = { sm: 2, med: 3, lg: 5 };
var VW_OPEN_HEAD_SIZES = { sm: 2.5, med: 4.5, lg: 7 };

/*
 * The head at the end of a line, its tip where the line ended. The line is shortened to end inside
 * it, or the corners of a thick line would show on either side of the tip.
 */
function vwHead(steps, head, color, width) {
  var kind = head && head.type;
  if (!kind || kind === "none") return "";
  // A step that goes nowhere has no direction
  var last = steps.length - 1;
  while (last > 0 && vwReach(steps, last) < 0.01) last--;
  if (last < 1) return "";
  steps.length = last + 1;
  var step = steps[last];
  var n = step.length;
  var x = step[n - 2], y = step[n - 1];
  var from = step[0] === "A" ? vwArcFrom(steps, last) : n > 3 ? [step[n - 4], step[n - 3]] : steps[last - 1].slice(-2);
  var angle = Math.atan2(y - from[1], x - from[0]);
  var sizes = kind === "arrow" ? VW_OPEN_HEAD_SIZES : VW_HEAD_SIZES;
  var unit = Math.max(width, 2 * 96 / 72);
  var long = (sizes[head.len] || sizes.med) * unit;
  var half = (sizes[head.w] || sizes.med) * unit / 2;
  var shape, cut = long / 2;
  if (kind === "oval") {
    shape = "M" + -long / 2 + " 0 A" + long / 2 + " " + half + " 0 0 1 " + long / 2 + " 0 A" +
      long / 2 + " " + half + " 0 0 1 " + -long / 2 + " 0 Z";
    cut = 0;
  } else if (kind === "diamond") {
    shape = "M" + -long / 2 + " 0 L0 " + half + " L" + long / 2 + " 0 L0 " + -half + " Z";
    cut = 0;
  } else if (kind === "stealth") {
    shape = "M0 0 L" + -long + " " + half + " L" + -long * 0.6 + " 0 L" + -long + " " + -half + " Z";
  } else if (kind === "arrow") {
    // Two strokes that meet short of the end by as much as their corner runs on
    cut = width / 2 / Math.sin(Math.atan2(half, long));
    shape = "M" + -long + " " + half + " L" + -cut + " 0 L" + -long + " " + -half;
  } else {
    shape = "M0 0 L" + -long + " " + half + " L" + -long + " " + -half + " Z";
  }
  if (cut && step[0] !== "A") {
    cut = Math.min(cut, vwReach(steps, last) * 0.9);
    step[n - 2] = x - cut * Math.cos(angle);
    step[n - 1] = y - cut * Math.sin(angle);
  }
  return "<path class='vw-head' d='" + shape + "' transform='translate(" + x + " " + y + ") rotate(" + angle * 180 / Math.PI + ")'" +
    (kind === "arrow" ? " fill='none' stroke='" + color + "' stroke-width='" + width + "' stroke-miterlimit='10'" : " fill='" + color + "'") + " />";
}

function vwReach(steps, i) {
  var to = steps[i].slice(-2), from = steps[i - 1].slice(-2);
  return Math.sqrt(Math.pow(to[0] - from[0], 2) + Math.pow(to[1] - from[1], 2));
}

/* A point an arc comes from as it ends: back along its tangent there, square to the way from its centre. */
function vwArcFrom(steps, last) {
  var step = steps[last], from = steps[last - 1].slice(-2);
  var rx = step[1] || 1, ry = step[2] || 1, clockwise = step[4];
  // On a circle of radius 1, where the ends are at most half a turn apart
  var x1 = from[0] / rx, y1 = from[1] / ry, x2 = step[5] / rx, y2 = step[6] / ry;
  var mx = (x2 - x1) / 2, my = (y2 - y1) / 2;
  var away = Math.sqrt(Math.max(0, 1 - mx * mx - my * my)) / (Math.sqrt(mx * mx + my * my) || 1);
  var side = clockwise ? 1 : -1;
  var outX = mx + my * away * side, outY = my - mx * away * side;
  return [step[5] + outY * rx * side, step[6] - outX * ry * side];
}

/* A setting of a shape's text body, from the shape, or else the layout's placeholder, or else the master's. */
function vwBodySetting(shapes, name) {
  for (var i = 0; i < shapes.length; i++) {
    var said = vwAttrs(vwDown(shapes[i], "p:txBody", "a:bodyPr"))[name];
    if (said !== undefined) return said;
  }
  return undefined;
}

/* Whether a shape's text is meant to fit it, by shrinking or by growing its box, looked up as a setting is. */
function vwMeantToFit(shapes) {
  for (var i = 0; i < shapes.length; i++) {
    var body = vwDown(shapes[i], "p:txBody", "a:bodyPr") || {};
    if (body["a:noAutofit"] !== undefined) return false;
    if (body["a:normAutofit"] !== undefined || body["a:spAutoFit"] !== undefined) return true;
  }
  return false;
}

/* A margin in pixels: as given, or else a tenth of an inch at the sides and half that above and below. */
function vwMargin(said, standard) {
  var emu = parseInt(said, 10);
  return (isNaN(emu) ? standard : emu) / VW_EMU;
}

/* What is left of a length between two margins, which share it out if they want more than all of it. */
function vwBetween(length, start, end) {
  if (start + end > length && start + end > 0) {
    var share = Math.max(0, length) / (start + end);
    return [start * share, end * share, 0];
  }
  return [start, end, length - start - end];
}

/* The part of a shape its text may fill, as left, top, right and bottom in pixels. */
function vwTextRect(node, w, h) {
  var own = vwDown(node, "p:spPr", "a:xfrm");
  var rect = [0, 0, w, h];
  var preset = vwDown(node, "p:spPr", "a:prstGeom");
  var custom = vwDown(node, "p:spPr", "a:custGeom");
  if (custom && custom["a:rect"]) {
    var names = vwNames(w * VW_EMU, h * VW_EMU);
    vwGuides(vwGuidesOf(custom["a:avLst"]), names);
    vwGuides(vwGuidesOf(custom["a:gdLst"]), names);
    var sides = vwAttrs(custom["a:rect"]);
    rect = vwRect([sides.l, sides.t, sides.r, sides.b], names);
  } else if (preset) {
    var worked = vwPreset(vwAttrs(preset).prst, preset["a:avLst"], w, h);
    if (worked) rect = worked.rect;
  }
  // Text goes with a mirrored shape but still reads left to right, and one turned over by flipV turns
  // its text half round, which PPTXjs does to the whole block, so its sides have changed over too
  if (vwOn(vwAttrs(own).flipH) !== vwOn(vwAttrs(own).flipV)) rect = [w - rect[2], rect[1], w - rect[0], rect[3]];
  return rect[2] > rect[0] && rect[3] > rect[1] ? rect : [0, 0, w, h];
}

function vwOn(flag) {
  return flag === "1" || flag === "true";
}

/*
 * Where a shape's text goes in its block: the padding that keeps it there, how wide its
 * lines may be, and what goes round it if it is turned. layout and master are the
 * placeholders it takes its design from. PPTXjs gave text the whole of the shape's box.
 */
function vwTextPlace(node, layout, master, anchor) {
  var shapes = [node, layout, master];
  var size;
  for (var i = 0; i < 3 && !size; i++) size = vwDown(shapes[i], "p:spPr", "a:xfrm", "a:ext");
  var moved = "";
  var given = vwDown(node, "p:txXfrm"), from = vwDown(node, "p:spPr", "a:xfrm", "a:off");
  if (from && vwDown(given, "a:off") && vwDown(given, "a:ext")) {
    // SmartArt gives its text a place of its own, which the block moves to from the shape's
    size = given["a:ext"];
    moved = "margin: " + (vwAttrs(given["a:off"]).y - vwAttrs(from).y) / VW_EMU + "px 0 0 " +
      (vwAttrs(given["a:off"]).x - vwAttrs(from).x) / VW_EMU + "px; width: " + vwAttrs(size).cx / VW_EMU +
      "px; height: " + vwAttrs(size).cy / VW_EMU + "px; ";
  }
  var w = parseInt(vwAttrs(size).cx, 10) / VW_EMU, h = parseInt(vwAttrs(size).cy, 10) / VW_EMU;
  if (isNaN(w) || isNaN(h)) return { style: "", open: "", close: "" };
  var rect = moved ? [0, 0, w, h] : vwTextRect(node, w, h);
  var across = vwBetween(rect[2] - rect[0], vwMargin(vwBodySetting(shapes, "lIns"), 91440),
    vwMargin(vwBodySetting(shapes, "rIns"), 91440));
  var down = vwBetween(rect[3] - rect[1], vwMargin(vwBodySetting(shapes, "tIns"), 45720),
    vwMargin(vwBodySetting(shapes, "bIns"), 45720));
  var left = rect[0] + across[0], top = rect[1] + down[0];
  var style = moved + "box-sizing: border-box; padding: " + Math.max(0, top) + "px " +
    Math.max(0, w - left - across[2]) + "px " + Math.max(0, h - top - down[2]) + "px " + Math.max(0, left) + "px;" +
    // For linesCloseUp in pptx.js
    (vwMeantToFit(shapes) ? " --vw-fits: 1;" : "");
  var turned = vwTurned(vwBodySetting(shapes, "vert"), across[2], down[2], anchor);
  turned.style = style;
  return turned;
}

/*
 * What goes round text that runs up or down a space w by h, and how long its lines may be: a
 * box of the space's size, and in it one turned to fill it. Chinese, Japanese and Korean
 * set down the page keep their letters upright, and so does stacked WordArt (pptx.html).
 */
var VW_TURNS = ["vert", "vert270", "eaVert", "mongolianVert", "wordArtVert", "wordArtVertRtl"];

function vwTurned(vert, w, h, anchor) {
  if (VW_TURNS.indexOf(vert) < 0) return { width: w, open: "", close: "" };
  var inner;
  if (vert === "vert" || vert === "vert270") {
    inner = "width: " + h + "px; height: " + w + "px; transform-origin: 0 0; transform: " +
      (vert === "vert" ? "translate(" + w + "px, 0) rotate(90deg);" : "translate(0, " + h + "px) rotate(-90deg);");
  } else {
    inner = "width: " + w + "px; height: " + h + "px;";
  }
  return {
    width: h,
    open: "<div style='position: relative; flex: none; width: " + w + "px; height: " + h + "px;'>" +
      "<div class='content " + anchor + " vw-" + vert + "' style='position: absolute; left: 0; top: 0; " + inner + "'>",
    close: "</div></div>"
  };
}

/* A table cell's margins, and how its text stands in it: PPTXjs gave it none, and put it mid-height. */
function vwCellPlace(cell, width, height) {
  var said = vwAttrs(vwDown(cell, "a:tcPr"));
  var across = vwBetween(width, vwMargin(said.marL, 91440), vwMargin(said.marR, 91440));
  var above = vwMargin(said.marT, 45720), below = vwMargin(said.marB, 45720);
  var place = vwTurned(said.vert, across[2], Math.max(0, height - above - below),
    said.anchor === "ctr" ? "v-mid" : said.anchor === "b" ? "v-down" : "v-up");
  place.style = "box-sizing: border-box; padding: " + above + "px " + across[1] + "px " + below + "px " + across[0] + "px;" +
    " vertical-align: " + (said.anchor === "ctr" ? "middle" : said.anchor === "b" ? "bottom" : "top") + ";";
  return place;
}

/*
 * The room above and below a paragraph and between its lines, as CSS. Each is the
 * paragraph's own, or else its shape's list style's, its layout's or its master's. A share
 * is of a line, which is 1.2 times the size of its type in PowerPoint's fonts, near enough.
 * PPTXjs set lines as close as their type is tall, and read no room given as a share.
 */
var VW_LINE = 1.2;

function vwParagraphSpacing(p, body, node, layout, styles, level, size) {
  var name = "a:lvl" + level + "pPr";
  var ph = vwDown(node, "p:nvSpPr", "p:nvPr", "p:ph");
  var type = vwAttrs(ph).type || vwAttrs(vwDown(layout, "p:nvSpPr", "p:nvPr", "p:ph")).type || "body";
  var style = !ph || /^(dt|ftr|sldNum|hdr)$/.test(type) ? "p:otherStyle" : /itle$/.test(type) && type !== "subTitle" ? "p:titleStyle" : "p:bodyStyle";
  var said = [vwDown(p, "a:pPr"), vwDown(body, "a:lstStyle", name),
    ph && vwDown(layout, "p:txBody", "a:lstStyle", name), vwDown(styles, style, name)];
  function spacing(kind) {
    for (var i = 0; i < said.length; i++) {
      var points = parseInt(vwAttrs(vwDown(said[i], kind, "a:spcPts")).val, 10);
      if (!isNaN(points)) return { px: points / 75 };
      var share = parseInt(vwAttrs(vwDown(said[i], kind, "a:spcPct")).val, 10);
      if (!isNaN(share)) return { share: share / 100000 };
    }
    return {};
  }
  function room(kind) {
    var given = spacing(kind);
    return Math.max(0, given.px || (given.share || 0) * VW_LINE * (size || 0));
  }
  // The space before is from the paragraph above, so a text's first has none
  var first = [].concat(vwDown(body, "a:p"))[0] === p;
  var line = spacing("a:lnSpc");
  // Text shrunk to fit its box has its lines drawn in by a share too
  var less = parseInt(vwAttrs(vwDown(body, "a:bodyPr", "a:normAutofit")).lnSpcReduction, 10) / 100000 || 0;
  // As a number, which each run takes of its own type: a length would be the paragraph's too, whose
  // type is of no size (genTextBody), and the two would not line up
  var high = line.px && size ? line.px / size : Math.max(0.1, (line.share || 1) - less) * VW_LINE;
  // linesCloseUp, in pptx.js, takes --vw-loose from 1 to 0 where the text is too tall for its box. Lines
  // go no closer than type is tall, or than the deck has them, and the room between paragraphs with them
  var least = Math.min(high, 1);
  function sixths(kind) {
    return "calc(" + room(kind) + "px * (5 + var(--vw-loose, 1)) / 6);";
  }
  return "line-height: calc(" + +least.toFixed(3) + " + " + +(high - least).toFixed(3) + " * var(--vw-loose, 1));" +
    "margin-top: " + (first ? "0;" : sixths("a:spcBef")) + "margin-bottom: " + sixths("a:spcAft");
}
