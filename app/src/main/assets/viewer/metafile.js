/*
 * Draws a Windows metafile, WMF or EMF, which no browser draws, as an SVG picture (#100).
 * Diagrams pasted from older programs and formulas from Office's old equation editor are
 * kept in a deck this way, and each was a box saying it could not be shown.
 *
 * emf-converter does the drawing (lib/emf, docs/VENDORED.md). It is a module, loaded the
 * first time a page meets a metafile, so a deck without one pays nothing for it. It needs
 * Chromium 80. On an older WebView the load fails and the picture keeps its box, as every
 * metafile did before.
 */
var vwMetafileModule = null;

/*
 * Resolves to an SVG data: URL of the metafile in [bytes], an ArrayBuffer, and rejects when
 * it cannot be drawn whole. emf-converter answers null for a file it cannot read rather than
 * throwing, and draws a file cut short as far as it goes, which for one cut inside its
 * headers is an empty picture. Each of those is a rejection here, so that the picture is
 * marked rather than left blank or drawn in part. Of the 36 metafiles in Apache POI's
 * test decks, the two it calls cut short are fuzzer files from its crash tests.
 */
function vwDrawMetafile(bytes) {
  if (!vwMetafileModule) vwMetafileModule = vwLoadMetafileModule();
  return vwMetafileModule.then(function (lib) {
    return lib.getMetafileInfo(bytes).then(function (info) {
      if (!info || !info.recordCount || info.truncated) throw new Error("not a whole metafile");
      return lib.convertMetafileToSvgDataUrl(bytes);
    });
  }).then(function (url) {
    if (!url) throw new Error("not a metafile emf-converter can read");
    return vwFillingItsFrame(url);
  });
}

/* An SVG keeps its own shape inside a frame of another, where Office stretches a picture to fill it. */
function vwFillingItsFrame(url) {
  var head = "data:image/svg+xml;base64,";
  if (url.indexOf(head) !== 0) return url;
  return head + btoa(atob(url.slice(head.length)).replace("<svg ", '<svg preserveAspectRatio="none" '));
}

/*
 * import() is not written in this file. An engine below Chromium 63 cannot parse it, and the
 * parser's complaint would reach window.onerror in app.js and put the error card up over the
 * whole deck, as issue #31 did for PDFs. metafile.mjs makes the call instead, and is added
 * only on an engine that has import(), which came in the same release as Promise's finally.
 * A failure inside import() only rejects its promise, so the library failing to parse on an
 * engine below 80 never reaches window.onerror either.
 */
function vwLoadMetafileModule() {
  return new Promise(function (resolve, reject) {
    if (typeof Promise.prototype.finally !== "function") {
      reject(new Error("no import() on this engine"));
      return;
    }
    window.vwMetafileLoaded = resolve;
    window.vwMetafileFailed = reject;
    var script = document.createElement("script");
    script.type = "module";
    script.src = "metafile.mjs";
    script.onerror = reject;
    document.head.appendChild(script);
  });
}

/* The bytes of a base64 data: URL, as PPTXjs writes each picture into the page. */
function vwDataUrlBytes(url) {
  var text = atob(url.slice(url.indexOf(",") + 1));
  var bytes = new Uint8Array(text.length);
  for (var i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
  return bytes.buffer;
}

/*
 * Whether [bytes], a Uint8Array or ArrayBuffer, start as a Windows metafile does: a placeable
 * WMF's key, a WMF's own header (kept in memory or on disk, nine words long, Windows 3.0 or
 * later), or an EMF's first record with its signature. Formats that keep pictures under other
 * names, and RTF, which keeps a WMF with no placeable header, are told by these alone.
 */
function vwIsMetafile(bytes) {
  var b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  if (b.length < 18) return false;
  var word = function (i) { return b[i] | b[i + 1] << 8; };
  if (word(0) === 0xCDD7 && word(2) === 0x9AC6) return true;
  if ((word(0) === 1 || word(0) === 2) && word(2) === 9 && (word(4) === 0x0100 || word(4) === 0x0300)) return true;
  return b.length >= 44 && word(0) === 1 && word(2) === 0 &&
    b[40] === 0x20 && b[41] === 0x45 && b[42] === 0x4D && b[43] === 0x46;
}
