"use strict";

/*
 * prose.html: OpenDocument text, Rich Text and Word 97-2003, the word processor formats
 * Gander reads with readers of its own, and PowerPoint 97-2003 read as an outline. Each
 * reader is a file beside this one and prose-draw.js is the half they share; this is only
 * the choosing between them.
 *
 * The file's first bytes choose, and its name does not. These three are the formats
 * whose names lie: a ".doc" is Rich Text about as often as not, because for twenty years
 * that was the easy way for a program that was not Word to produce something Word would
 * open, and Word never minded. Every one of the three starts with bytes that nothing
 * else starts with, so asking the file is both simpler and right more often than
 * asking its name.
 */

/* Which reader some bytes are for: "odt", "rtf", "doc", or null. */
function vwProseSniff(bytes) {
  function starts(at, text) {
    for (var i = 0; i < text.length; i++) {
      if (bytes[at + i] !== text.charCodeAt(i)) return false;
    }
    return true;
  }
  // A byte order mark or blank space ahead of the first real byte is tolerated by
  // every program that reads these, so it is here
  var at = 0;
  if (bytes[0] === 0xEF && bytes[1] === 0xBB && bytes[2] === 0xBF) at = 3;
  while (at < 64 && (bytes[at] === 0x20 || bytes[at] === 0x09 || bytes[at] === 0x0A || bytes[at] === 0x0D)) at++;

  if (starts(at, "{\\rtf")) return "rtf";
  if (starts(0, "PK")) return "odt";
  if (starts(at, "<?xml") || starts(at, "<office:document")) return "odt";
  if (bytes[0] === 0xD0 && bytes[1] === 0xCF && bytes[2] === 0x11 && bytes[3] === 0xE0) return "doc";
  return null;
}

/*
 * Whether an Office 97-2003 file is a Word document or a PowerPoint presentation. Both begin
 * with the same bytes, those of any compound file, and only the streams inside say which. A
 * file whose directory cannot be read, or that holds neither, goes by its name, so that its
 * own reader is the one to say what is wrong with it. A document holding a slide, or a deck
 * holding a document, has the other's streams too, in a storage, so the root's are asked
 * first, and one anywhere counts only where the root has neither.
 */
function vwCompoundKind(bytes) {
  try {
    var file = docCompound(bytes);
    if (file.has("PowerPoint Document", true) || file.has("PP97_DUALSTORAGE/PowerPoint Document")) return "ppt";
    if (file.has("WordDocument", true)) return "doc";
    if (file.has("PowerPoint Document")) return "ppt";
    if (file.has("WordDocument")) return "doc";
  } catch (e) {
    // Its reader will meet the same damage and say so
  }
  return vwExt === "ppt" || vwExt === "pps" || vwExt === "pot" ? "ppt" : "doc";
}

var VW_PROSE_READERS = { odt: vwReadOdt, rtf: vwReadRtf, doc: vwReadDoc, ppt: vwReadPpt };

/* What the app sends besides search: "i1" and "i0" for night mode */
window.vwPageCommand = function (msg) {
  if (msg.charAt(0) === "i") vwSetNight(msg.charAt(1) === "1");
};

vwFetchDoc("buffer")
  .then(function (buffer) {
    var kind = vwProseSniff(new Uint8Array(buffer, 0, Math.min(buffer.byteLength, 80)));
    if (!kind) {
      throw new Error("It does not begin the way an OpenDocument, Rich Text, Word " +
        "97-2003 or PowerPoint 97-2003 file does. If it was saved by an older Word, Word 2 " +
        "say, Gander cannot read it; re-saving it in any of those formats will help.");
    }
    if (kind === "doc") kind = vwCompoundKind(new Uint8Array(buffer));
    return VW_PROSE_READERS[kind](buffer, document.getElementById("container"));
  })
  .then(function (prose) {
    vwNightSheets = [prose.css.ownerNode];
    if (vwNightOn) vwPrepareNight();
    vwProseFit(prose);
    vwPrintSizes(prose.wrap.querySelectorAll(".vw-paper > section"));
    vwStatusDone();
    /* Below Chromium 128 a page under CSS zoom reports its boxes unzoomed, and a place read
       from them would be another place when put back, so there the app keeps what it had */
    vwSpot.keep(function () { return document.getElementById("container"); },
      { skip: Math.abs(vwProseRectScale - 1) > 0.02 });
  })
  .catch(function (e) {
    vwOpenFailed("Could not open this document", String(e && e.message || e));
  });
