/*
 * docx-preview draws a Word file's embedded HTML part, an altChunk, which some tools that
 * turn web pages into Word files write, in an iframe whose srcdoc is that HTML, and gives
 * the frame no sandbox. Unsandboxed, a srcdoc frame shares this page's origin, so script
 * in the part would run as the page the moment the file opened. The page's policy carries
 * into the frame and forbids that already; the sandbox takes script, forms and navigation
 * away from the frame outright, whatever any policy says. It is set as the element is
 * made because a frame's sandbox is fixed when its document loads, and docx-preview fills
 * in srcdoc a moment later. The library stays as upstream ships it (docs/VENDORED.md), so
 * the change is made from here.
 */
var vwMakeElement = document.createElement;
document.createElement = function (name, options) {
  var el = vwMakeElement.call(document, name, options);
  if (String(name).toLowerCase() === "iframe") el.setAttribute("sandbox", "");
  return el;
};

/*
 * docx-preview draws a run set as subscript or superscript twice and keeps the second
 * drawing: renderRun, in 0.4.0 and still in 0.4.1 and on its main branch. Whatever the
 * first drawing did besides make elements stays done. A tab in it joins the tabs that are
 * lined up against their paragraph's stops half a second after the document is up, though
 * it sits in no paragraph, and that pass throws on it. That put "Cannot read properties of
 * null (reading 'getBoundingClientRect')" over a lab report that had drawn whole, and left
 * every tab after it unaligned. A footnote marker in such a run is counted twice the same
 * way, so the first note is numbered 2 and listed twice under the page.
 *
 * The renderer makes every element through the h function in its options, calling it as
 * its own method, and its first call is for the stylesheet, before any run is drawn. That
 * is the one way to the renderer from outside, so it is where this renderer is given a
 * renderRun that draws such a run once, as though it were level, and then moves what it
 * drew into the sub or sup the run asked for, the element the library would have kept.
 */
function makeElement(spec) {
  if (this && this.renderRun && !this.vwRunsOnce) {
    vwSplitAsWordDid(this);
    drawRunsOnce(this);
    drawLrTbAcross(this);
    vwWordLines(this);
  }
  if (this && this.renderParagraph && !this.vwOutlineMarked) vwMarkOutline(this);
  var custom = vwWordElement(spec);
  var el = docx.defaultOptions.h(spec);
  for (var name in custom) el.style.setProperty(name, custom[name]);
  return el;
}

function drawRunsOnce(renderer) {
  var draw = renderer.renderRun;
  renderer.vwRunsOnce = true;
  renderer.renderRun = function (run) {
    if (!run.verticalAlign) return draw.call(this, run);
    var span = draw.call(this, Object.assign({}, run, { verticalAlign: null }));
    if (span) {
      var raised = this.h({ tagName: run.verticalAlign });
      while (span.firstChild) raised.appendChild(span.firstChild);
      span.appendChild(raised);
    }
    return span;
  };
}

/*
 * docx-preview draws a cell whose text direction is lrTb, Word's plain left-to-right text, as
 * vertical. lrTb is the only direction it makes vertical-lr, so that one is taken back off.
 */
function drawLrTbAcross(renderer) {
  var draw = renderer.renderTableCell;
  renderer.renderTableCell = function (cell) {
    if (cell.cssStyle && cell.cssStyle["writing-mode"] === "vertical-lr") {
      delete cell.cssStyle["writing-mode"];
      delete cell.cssStyle.transform;
    }
    return draw.call(this, cell);
  };
}

/* Word bullet lists use Symbol/Wingdings private-use characters (U+F000 range)
   that Android has no glyphs for. Swap them for Unicode equivalents: by the font's own table in
   symbol-fonts.js where the text names one of these fonts, or else by the few Word uses most. */
function fixSymbolChars(root) {
  var map = {
    0xF0B7: "•", 0xF0A7: "▪", 0xF0A8: "◦", 0xF076: "❖",
    0xF0D8: "➢", 0xF0FC: "✓", 0xF0B0: "°", 0xF0D0: "➔"
  };
  var pua = new RegExp("[\\uF000-\\uF0FF]", "g");
  var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  var n;
  while ((n = walker.nextNode())) {
    pua.lastIndex = 0;
    if (pua.test(n.nodeValue)) {
      pua.lastIndex = 0;
      var face = getComputedStyle(n.parentNode).fontFamily.split(",")[0].replace(/["']/g, "");
      var known = vwIsSymbolFont(face);
      n.nodeValue = n.nodeValue.replace(pua, function (c) {
        return known ? vwSymbolBullet(face, c) : map[c.charCodeAt(0)] || "•";
      });
    }
  }
}

/*
 * Scales the pages so the widest fills the screen, for the zoom in the stylesheet. The widest
 * rather than the first, so a document mixing portrait and landscape keeps every page whole and
 * in proportion: its portrait pages go from 80.2% of the screen to 76.1%, and its landscape page
 * from 103.7%, needing a sideways drag, to 98.5%. A document of one orientation goes from 83% to
 * 98%.
 *
 * The zoom is reset to 1 before measuring, because two roundings of a zoomed width would drift,
 * and because engines disagree on whether getBoundingClientRect includes zoom (WebView 152 does,
 * 103 does not) but agree at 1. Not re-run on rotation: with no viewport meta the layout width
 * is 980 CSS px either way.
 */
function fitPageWidth() {
  var wrap = document.querySelector(".docx-wrapper");
  var pages = wrap ? wrap.querySelectorAll("section.docx") : [];
  if (!pages.length) return;

  wrap.style.setProperty("--vw-page-zoom", "1");
  var pad = getComputedStyle(wrap);
  var room = wrap.clientWidth -
    parseFloat(pad.paddingLeft || 0) - parseFloat(pad.paddingRight || 0);

  var widest = 0, widestPage = null;
  for (var i = 0; i < pages.length; i++) {
    var width = pages[i].getBoundingClientRect().width;
    if (width > widest) { widest = width; widestPage = pages[i]; }
  }
  if (room > 0 && widest > 0) {
    wrap.style.setProperty("--vw-page-zoom", room / widest);
    /* 1 where a zoomed page's rect includes its zoom, 1 / zoom where it does not, so the
       page counter can read a rect either way. The widest page now fills the room. */
    vwPages.rectScale = widestPage.getBoundingClientRect().width / room;
  }
}

/* A page this much taller than its paper still prints on one sheet, as lines set in the phone's fonts can run */
var VW_PRINT_OVER = 0.02;

/*
 * docx-preview sets a footer in the bottom margin with a negative margin below it, and print
 * keeps each sheet's whole margin free, so the footer printed on a sheet of its own. In print
 * the part of the margin it reaches into is the page's instead (docx.html), which leaves the
 * footer where it was. A page that runs a little past its paper gives up the part of the margin
 * it runs into as well, and prints on one sheet with its foot that much lower, where it took a
 * second sheet for a line or less. Read before fitPageWidth zooms the pages.
 */
function vwPrintFooters(sheets) {
  for (var i = 0; i < sheets.length; i++) {
    var footer = sheets[i].querySelector(":scope > footer");
    var into = footer ? Math.max(0, -parseFloat(getComputedStyle(footer).marginBottom) || 0) : 0;
    var style = getComputedStyle(sheets[i]);
    var paper = parseFloat(style.minHeight) || 0;
    var over = Math.max(0, sheets[i].getBoundingClientRect().height - paper);
    var pad = parseFloat(style.paddingBottom) || 0;
    /* A page too long for one sheet keeps its whole margin, which it repeats on every sheet. A
       rounding's worth over is not too long: a page reads a hair past paper that is not a whole
       number of pixels tall, as A4 is not, and a footer can fill the whole margin. */
    if (!(into + over > 0.5) || over > paper * VW_PRINT_OVER || into + over > pad + VW_SLACK) continue;
    sheets[i].style.setProperty("--vw-print-pad", Math.max(0, pad - into - over) + "px");
    sheets[i].classList.add(into > 0 ? "vw-print-footer" : "vw-print-fit");
  }
}

/* What the app sends besides search: "g<n>" to go to a page, "e<n>" to go to an entry of the
   contents list, "i1" and "i0" for night mode */
window.vwPageCommand = function (msg) {
  var verb = msg.charAt(0);
  if (verb === "g") vwGoToPage(Math.floor(Number(msg.slice(1))));
  else if (verb === "e") vwGoToEntry(vwContentsEntry(vwContentsKept, msg));
  else if (verb === "i") vwSetNight(msg.charAt(1) === "1");
};

/* The page the document was left at, which the app hands back as resume=<n> (issue #92), as it
   does a PDF's. It forgets the first and the last, so neither comes back here. */
function vwResume() {
  var n = Math.floor(Number(vwParams.get("resume")));
  if (n >= 2 && n <= vwSheets().length) vwGoToPage(n);
}

function vwGoToEntry(entry) {
  if (entry && entry.place) vwGoToPage(entry.place);
}

/* The document may be up before the port arrives, and would otherwise say nothing until scrolled */
window.vwPortReady = function () {
  vwPageSent = 0;
  vwReportPage();
  if (vwContentsSaid) vwFind.post(vwContentsSaid);
};

/*
 * The document's headings as its contents list, issue #79, the way Word's navigation pane makes
 * one: a paragraph with an outline level, set on the paragraph itself or by its style, Heading 1
 * to 9 and any style based on one. Each is marked data-vw-outline as it is drawn (vwMarkOutline)
 * and read here once the pages are final. Levels are counted from the highest one used, so a
 * document whose headings start at Heading 2 is not all set in by one. See vwContents in
 * app.js.
 */
var vwContentsSaid = "";
/* The entries sent, in their order, which an "e" command counts in */
var vwContentsKept = [];

/*
 * Each paragraph style's outline level, kept on it as vwOutline, read before drawing. A style
 * takes the level of the one it is based on unless it sets its own, 9 for body text included.
 * Drawing merges each style's settings with its base's, but the base's level wins there, which
 * would make a style that sets body text over Heading 2 a heading, so the chain is walked here
 * while each style still holds only its own.
 */
function vwOutlineLevels(doc) {
  var styles = doc.stylesPart && doc.stylesPart.styles;
  if (!styles) return;
  var byId = {};
  styles.forEach(function (style) { if (style.id) byId[style.id] = style; });
  styles.forEach(function (style) {
    var level = null;
    for (var s = style, n = 0; s && level == null && n < 20; s = byId[s.basedOn], n++) {
      level = s.paragraphProps ? s.paragraphProps.outlineLevel : null;
    }
    style.vwOutline = typeof level === "number" ? level : -1;
  });
}

/*
 * Marks each paragraph drawn with an outline level of 0 to 8 as data-vw-outline: its own level, a
 * paragraph's setting outranking its style's as in Word, else its style's (vwOutlineLevels). Some
 * writers set the level on each heading paragraph and on no style at all.
 */
function vwMarkOutline(renderer) {
  var draw = renderer.renderParagraph;
  renderer.vwOutlineMarked = true;
  renderer.renderParagraph = function (p) {
    var el = draw.call(this, p);
    var style = p.styleName ? this.findStyle(p.styleName) : null;
    var level = typeof p.outlineLevel === "number" ? p.outlineLevel : style ? style.vwOutline : -1;
    if (el && level >= 0 && level <= 8) el.setAttribute("data-vw-outline", level);
    return el;
  };
}

function vwReadContents() {
  var sheets = vwSheets();
  if (sheets.length < 2) return;
  var pageOf = new Map();
  for (var i = 0; i < sheets.length; i++) pageOf.set(sheets[i], i + 1);
  var found = [];
  var top = 9;
  var heads = document.querySelectorAll(".docx-wrapper > section.docx > article p[data-vw-outline]");
  for (var j = 0; j < heads.length && found.length < VW_CONTENTS_MOST; j++) {
    var p = heads[j];
    /* The rest of a heading a page cut in two is the same heading */
    if (p.classList.contains("vw-cont") || !p.textContent.trim()) continue;
    var level = Number(p.getAttribute("data-vw-outline"));
    found.push({ level: level, place: pageOf.get(p.closest("section.docx")) || 0, title: p.textContent });
    top = Math.min(top, level);
  }
  var sent = vwContents(found.map(function (e) {
    return { depth: e.level - top, place: e.place, title: e.title };
  }));
  vwContentsSaid = sent.message;
  vwContentsKept = sent.kept;
  if (vwContentsSaid) vwFind.post(vwContentsSaid);
}

var VW_DRAW = {
  inWrapper: true,
  breakPages: true,
  renderHeadersFooters: true,
  ignoreLastRenderedPageBreak: true,
  experimental: true,
  keepOrigin: true,
  h: makeElement
};

/*
 * renderAsync in its two halves, so docx-lines.js can read what docx-preview leaves out of the
 * styles from the XML it has just parsed (keepOrigin keeps it) instead of parsing it again, and
 * docx-pages.js can write in the page records it measured on the first drawing.
 */
function vwDrawWord(buf) {
  return vwWordObjectsAsPictures(buf)
    .then(function (word) { return docx.parseAsync(word, VW_DRAW); })
    .then(function (doc) {
      vwWordMetafiles(doc);
      vwContextualSpacing(doc);
      vwOutlineLevels(doc);
      var model = vwNumberModel(doc);
      if (vwPages.turns) vwAddTurns(model, vwPages.turns);
      return docx.renderDocument(doc, VW_DRAW);
    })
    .then(function (nodes) {
      var container = document.getElementById("container");
      container.innerHTML = "";
      nodes.forEach(function (node) { container.appendChild(node); });
      vwPicturesInLine(container);
    });
}

/*
 * Windows metafiles, WMF and EMF, which no browser draws, are drawn as SVG by metafile.js
 * (#100). docx-preview fetches every picture through loadDocumentImage, a picture placed in
 * the text and one in a VML shape alike, so a metafile is drawn there before it reaches the
 * page, in the place the document gives it. One metafile.js cannot draw, as on a WebView
 * below Chromium 80, goes on as before, a picture the page cannot show.
 */
function vwWordMetafiles(doc) {
  if (typeof vwDrawMetafile !== "function" || typeof doc.loadDocumentImage !== "function") return;
  var load = doc.loadDocumentImage;
  doc.loadDocumentImage = function (id, part) {
    var self = this, args = arguments;
    var path = null;
    try {
      path = this.getPathById(part || this.documentPart, id);
    } catch (e) {
      // A part with no relationships of its own: the picture is missing, as it is for load
    }
    if (!path || !/\.(wmf|emf)$/i.test(path)) return load.apply(this, args);
    return this._package.load(path, "arraybuffer")
      .then(function (bytes) {
        if (!bytes || !vwIsMetafile(bytes)) throw new Error("not a metafile");
        return vwDrawMetafile(bytes);
      })
      .catch(function () { return load.apply(self, args); });
  };
}

/*
 * An object embedded in the text, such as a formula from Office's old equation editor, is a
 * w:object holding the VML shape that shows it, usually with a WMF for its picture (#100).
 * docx-preview reads a VML picture only inside a w:pict and leaves a w:object out, so such
 * formulas were not drawn at all. Each becomes a w:pict around the same shape before
 * docx-preview reads the file; the object itself, which no viewer can run, is let go. The
 * parts are read first, and a file with no w:object goes on as it came.
 */
var VW_WORD_TEXT_PARTS = /^word\/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$/;

function vwWordObjectsAsPictures(buf) {
  if (typeof JSZip === "undefined") return Promise.resolve(buf);
  return JSZip.loadAsync(buf).then(function (zip) {
    var parts = zip.file(VW_WORD_TEXT_PARTS);
    return Promise.all(parts.map(function (part) {
      return part.async("string").then(function (xml) { return { name: part.name, xml: xml }; });
    })).then(function (read) {
      var objects = read.filter(function (part) { return part.xml.indexOf("<w:object") >= 0; });
      if (!objects.length) return buf;
      objects.forEach(function (part) { zip.file(part.name, vwObjectsAsPictures(part.xml)); });
      // JSZip passes an entry on unread where it is asked for the method it already has, and
      // otherwise inflates it, every picture and embedded file in the document at once. The
      // parts changed here are stored: the zip is read once, and deflating them only costs time
      zip.forEach(function (name, entry) {
        var had = entry._data && entry._data.compression;
        if (had && had.magic === "\x08\x00") entry.options.compression = "DEFLATE";
      });
      return zip.generateAsync({ type: "arraybuffer", compression: "STORE" });
    });
  }).catch(function () { return buf; });
}

/* Read once from end to end, so that a file crafted to look like many objects costs no more */
function vwObjectsAsPictures(xml) {
  var kept = [], from = 0, at, end;
  var open = "<o:OLEObject", close = "</o:OLEObject>";
  while ((at = xml.indexOf(open, from)) >= 0) {
    end = xml.indexOf(">", at);
    if (end >= 0 && xml.charAt(end - 1) !== "/") {
      end = xml.indexOf(close, end);
      if (end >= 0) end += close.length - 1;
    }
    if (end < 0) break;
    kept.push(xml.slice(from, at));
    from = end + 1;
  }
  return (kept.join("") + xml.slice(from))
    .replace(/<w:object\b([^<>]*)>/g, function (tag, rest) { return /\/$/.test(rest) ? "<w:pict/>" : "<w:pict>"; })
    .replace(/<\/w:object>/g, "</w:pict>");
}

/*
 * docx-preview draws a VML picture in a div, which takes a line of its own, where Word sets one
 * that does not float in its line as a letter is, such as a formula in a sentence.
 */
function vwPicturesInLine(container) {
  [].forEach.call(container.querySelectorAll("svg image"), function (image) {
    var svg = image.ownerSVGElement;
    var box = svg.parentNode;
    if (box && box.tagName === "DIV" && box.parentNode.tagName === "SPAN" && svg.style.position !== "absolute") {
      box.style.display = "inline-block";
    }
  });
}

/*
 * A second drawing makes its pictures afresh, so the first one's are let go. The first drawing
 * leaves the page before the second is parsed: docx-preview lines up every tab half a second
 * after it draws, laying the page out once per tab, and on the first drawing's pages that pass
 * came in the middle of the second parse. On a 498-page file it took over 3 s; on pages already
 * gone it lays nothing out.
 */
function vwDrawWordAgain(buf) {
  var container = document.getElementById("container");
  var pictures = [].map.call(container.querySelectorAll('img[src^="blob:"]'),
    function (img) { return img.src; });
  container.innerHTML = "";
  return vwDrawWord(buf).then(function () {
    pictures.forEach(function (url) { URL.revokeObjectURL(url); });
  });
}

/*
 * Word can save a document as a single XML file, a pkg:package holding every part a .docx
 * zips together, XML parts as they are and binary ones in base64. Some systems hand these out
 * named .doc, and the app sends those here once their first bytes show what they are
 * (wordFileOpensAs). docx-preview reads only the zip, so the parts are zipped back up first.
 * Anything that is not such a package, a .docx included, goes on to docx-preview untouched.
 */
var VW_XML_PACKAGE = "http://schemas.microsoft.com/office/2006/xmlPackage";

function vwEscapeXml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
}

function vwWordFromPackage(buf) {
  var head = new Uint8Array(buf, 0, Math.min(buf.byteLength, 2));
  if (head[0] === 0x50 && head[1] === 0x4B) return Promise.resolve(buf);
  var xml = new DOMParser().parseFromString(new TextDecoder().decode(buf), "application/xml");
  var root = xml.documentElement;
  if (!root || root.namespaceURI !== VW_XML_PACKAGE || root.localName !== "package") {
    return Promise.resolve(buf);
  }
  var zip = new JSZip();
  var serializer = new XMLSerializer();
  var types = "";
  var parts = root.getElementsByTagNameNS(VW_XML_PACKAGE, "part");
  for (var i = 0; i < parts.length; i++) {
    var part = parts[i];
    var name = String(part.getAttributeNS(VW_XML_PACKAGE, "name") || "").replace(/^\/+/, "");
    if (!name) continue;
    var xmlData = part.getElementsByTagNameNS(VW_XML_PACKAGE, "xmlData")[0];
    var binaryData = part.getElementsByTagNameNS(VW_XML_PACKAGE, "binaryData")[0];
    if (xmlData && xmlData.firstElementChild) {
      zip.file(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
        serializer.serializeToString(xmlData.firstElementChild));
    } else if (binaryData) {
      zip.file(name, binaryData.textContent.replace(/\s+/g, ""), { base64: true });
    } else {
      continue;
    }
    types += '<Override PartName="/' + vwEscapeXml(name) + '" ContentType="' +
      vwEscapeXml(part.getAttributeNS(VW_XML_PACKAGE, "contentType") || "") + '"/>';
  }
  zip.file("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + types + "</Types>");
  return zip.generateAsync({ type: "arraybuffer" });
}

/* Nothing is read below docx-preview's floor. The card is already up, and the library
   in the head may not even have parsed, which below Chromium 80 it cannot: issue #31,
   where this said "docx is not defined" instead. See vwWebViewTooOld in app.js. */
if (!vwWebViewTooOld("Word documents")) {
  vwFetchDoc("buffer")
    .then(vwWordFromPackage)
    .then(function (buf) {
      return vwDrawWord(buf)
        .then(function () {
          /* Out of sight until its pages are final, or a second drawing would move them on screen */
          document.getElementById("container").style.visibility = "hidden";
          return vwFindMissingPages();
        })
        .then(function (missing) { if (missing) return vwDrawWordAgain(buf); });
    })
    .then(function () {
      /* Tabs are lined up once the fonts are in, which docx-preview's own pass waited half a second for */
      document.body.getBoundingClientRect();
      return document.fonts.ready;
    })
    .then(function () {
      vwPages.settled = true;
      var container = document.getElementById("container");
      vwNightSheets = container.querySelectorAll("style");
      container.style.visibility = "";
      vwDisarmLinks(container);
      fixSymbolChars(container);
      vwNumberPages(vwSheets());
      vwLineUpTabs();
      if (vwNightOn) vwPrepareNight();
      vwHideTails(vwSheets());
      vwPrintFooters(vwSheets());
      /* Width first: it decides whether the document still overflows 980, which is the
         one thing that moves the height vwFitHeight is about to read. */
      fitPageWidth();
      vwFitHeight();
      vwPrintSizes(vwSheets());
      vwStatusDone();
      vwFollowPages();
      vwResume();
      vwReadContents();
    })
    .catch(function (e) { vwOpenFailed("Could not render this Word document", String(e)); });
}
