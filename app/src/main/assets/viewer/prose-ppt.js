"use strict";

/*
 * PowerPoint 97-2003 (.ppt, .pps, .pot) read as an outline: each slide's title, text and
 * pictures in order, without the slide's layout.
 *
 * A .ppt is a compound file (docCompound in prose-doc.js). Its "PowerPoint Document"
 * stream is a tree of records, each an 8-byte header (version and instance, type, length)
 * and a body, which for a container is more records ([MS-PPT] 2.3). The file is a log
 * of saves, so an object's place is looked up in the persist directories, newest first.
 */

var PPT_MAX_SLIDES = 10000;
var PPT_MAX_DEPTH = 16;

/* Text types ([MS-PPT] 2.13.33): which text is a title, and which is a body of bullets */
var PPT_TITLE = { 0: 1, 6: 1 };
var PPT_BULLETED = { 1: 1, 7: 1, 8: 1 };
var PPT_NOTES = 2;

/* The atoms that say what a "*" in a text stands for ([MS-PPT] 2.13.24): the slide's
   number, then the three kinds of date, the header and the footer */
var PPT_SLIDE_NUMBER = 0x0FD8;
var PPT_FIELDS = { 0x0FD8: 1, 0x0FF7: 1, 0x0FF8: 1, 0x1015: 1, 0x0FF9: 1, 0x0FFA: 1 };

function pptRecord(b, at, end) {
  if (at + 8 > end) return null;
  var head = docU16(b, at);
  return { ver: head & 15, inst: head >> 4, type: docU16(b, at + 2), at: at + 8,
    end: Math.min(end, at + 8 + docU32(b, at + 4)) };
}

/* The records directly inside a container, or inside [at, end) */
function pptChildren(b, at, end) {
  var out = [];
  var r;
  while ((r = pptRecord(b, at, end))) {
    out.push(r);
    at = r.end;
  }
  return out;
}

function pptChild(b, r, type) {
  var all = pptChildren(b, r.at, r.end);
  for (var i = 0; i < all.length; i++) if (all[i].type === type) return all[i];
  return null;
}

/* ------------------------------------------------------------------------------------
 * Text
 * ---------------------------------------------------------------------------------- */

/*
 * The paragraph levels and bullet flags from a StyleTextPropAtom: its paragraph runs
 * come first, each a character count, an indent level and a TextPFException whose mask
 * says which of its optional fields follow, in the format's fixed order ([MS-PPT] 2.9.20).
 */
function pptParagraphStyles(b, r, length) {
  var out = [];
  if (!r) return out;
  var at = r.at;
  var covered = 0;
  while (covered <= length && at + 10 <= r.end && out.length <= length) {
    var count = docU32(b, at);
    var level = docU16(b, at + 4);
    var mask = docU32(b, at + 6);
    at += 10;
    var bullet = null;
    if (mask & 0xF) {
      // The flags can be there for the bullet's font, colour or size alone, and then whether
      // there is one is still the body's own default
      if (mask & 1) bullet = !!(docU16(b, at) & 1);
      at += 2;
    }
    if (mask & 0x80) at += 2;        // bulletChar
    if (mask & 0x10) at += 2;        // bulletFontRef
    if (mask & 0x40) at += 2;        // bulletSize
    if (mask & 0x20) at += 4;        // bulletColor
    if (mask & 0x800) at += 2;       // textAlignment
    if (mask & 0x1000) at += 2;      // lineSpacing
    if (mask & 0x2000) at += 2;      // spaceBefore
    if (mask & 0x4000) at += 2;      // spaceAfter
    if (mask & 0x100) at += 2;       // leftMargin
    if (mask & 0x400) at += 2;       // indent
    if (mask & 0x8000) at += 2;      // defaultTabSize
    if (mask & 0x100000) {           // tabStops
      if (at + 2 > r.end) break;
      at += 2 + docU16(b, at) * 4;
    }
    if (mask & 0x10000) at += 2;     // fontAlign
    if (mask & 0xE0000) at += 2;     // wrapFlags
    if (mask & 0x200000) at += 2;    // textDirection
    if (at > r.end || count === 0) break;
    out.push({ from: covered, to: covered + count, level: Math.min(level, 8), bullet: bullet });
    covered += count;
  }
  return out;
}

/*
 * One text's paragraphs: { text, level, bullet }. A carriage return ends a paragraph and
 * a vertical tab breaks a line inside one. A field is a "*" the file marks with an atom
 * after the text: a slide number becomes the number, and a date, header or footer is
 * dropped, since the outline has no master to take them from.
 */
function pptParagraphs(t, slideNumber) {
  var raw = t.text;
  var chars = raw.split("");
  for (var f = 0; f < t.fields.length; f++) {
    var at = t.fields[f].at;
    if (chars[at] !== "*") continue;
    chars[at] = t.fields[f].type === PPT_SLIDE_NUMBER ? String(slideNumber) : "";
  }
  var styles = t.styles;
  var out = [];
  var start = 0;
  for (var i = 0; i <= raw.length; i++) {
    if (i < raw.length && raw.charAt(i) !== "\r") continue;
    var text = chars.slice(start, i).join("").replace(/\u000B/g, "\n").replace(/[\u0000-\u0008\u000E-\u001F]/g, "");
    var style = null;
    for (var s = 0; s < styles.length; s++) {
      if (styles[s].from <= start && start < styles[s].to) { style = styles[s]; break; }
    }
    var bullet = style && style.bullet !== null ? style.bullet : !!PPT_BULLETED[t.type];
    if (text.replace(/\s+/g, "")) out.push({ text: text, level: style ? style.level : 0, bullet: bullet });
    start = i + 1;
  }
  return out;
}

/*
 * The texts in a run of records, as they come in a SlideListWithText or a text box: a
 * TextHeaderAtom starts each, then its characters, its style and its fields.
 */
function pptTexts(b, records) {
  var out = [];
  var cur = null;
  for (var i = 0; i < records.length; i++) {
    var r = records[i];
    if (r.type === 0x0F9F) {
      cur = { type: docU32(b, r.at), text: "", styleRecord: null, styles: [], fields: [] };
      out.push(cur);
    } else if (r.type === 0x0FA0 || r.type === 0x0FA8) {
      if (!cur) {
        cur = { type: 4, text: "", styleRecord: null, styles: [], fields: [] };
        out.push(cur);
      }
      var s = "";
      var j;
      if (r.type === 0x0FA0) for (j = r.at; j + 1 < r.end; j += 2) s += String.fromCharCode(b[j] | (b[j + 1] << 8));
      else for (j = r.at; j < r.end; j++) s += String.fromCharCode(b[j]);
      cur.text = s;
    } else if (cur && r.type === 0x0FA1) {
      cur.styleRecord = r;
    } else if (cur && PPT_FIELDS[r.type]) {
      cur.fields.push({ type: r.type, at: docU32(b, r.at) });
    }
  }
  for (var k = 0; k < out.length; k++) out[k].styles = pptParagraphStyles(b, out[k].styleRecord, out[k].text.length);
  return out;
}

/* ------------------------------------------------------------------------------------
 * Shapes
 * ---------------------------------------------------------------------------------- */

/*
 * A shape container's parts: its flags, its picture (an index into the blip store), any
 * WordArt text, its size, and its text. Complex property values follow the property
 * table in the order of the properties that have them.
 */
function pptShape(b, r) {
  var shape = { flags: 0, pib: 0, wordArt: "", width: 0, height: 0, texts: null, refs: [] };
  var parts = pptChildren(b, r.at, r.end);
  for (var i = 0; i < parts.length; i++) {
    var p = parts[i];
    if (p.type === 0xF00A && p.at + 8 <= p.end) {
      shape.flags = docU32(b, p.at + 4);
    } else if (p.type === 0xF00B || p.type === 0xF122) {
      var count = p.inst;
      var complex = p.at + count * 6;
      for (var k = 0; k < count && p.at + k * 6 + 6 <= p.end; k++) {
        var opid = docU16(b, p.at + k * 6);
        var op = docU32(b, p.at + k * 6 + 2);
        var pid = opid & 0x3FFF;
        if (pid === 0x0104 && !(opid & 0x8000)) shape.pib = op;
        if (opid & 0x8000) {
          if (pid === 0x00C0 && complex + op <= p.end) {
            var s = "";
            for (var c = complex; c + 1 < complex + op; c += 2) {
              var ch = b[c] | (b[c + 1] << 8);
              if (!ch) break;
              s += String.fromCharCode(ch);
            }
            shape.wordArt = s;
          }
          complex += op;
        }
      }
    } else if (p.type === 0xF010) {
      // Master units are 576 to the inch: eight to a point
      if (p.end - p.at >= 16) {
        shape.width = (docI32(b, p.at + 8) - docI32(b, p.at + 4)) / 8;
        shape.height = (docI32(b, p.at + 12) - docI32(b, p.at)) / 8;
      } else if (p.end - p.at >= 8) {
        shape.width = (docI16(b, p.at + 4) - docI16(b, p.at + 2)) / 8;
        shape.height = (docI16(b, p.at + 6) - docI16(b, p.at)) / 8;
      }
    } else if (p.type === 0xF00D) {
      var inner = pptChildren(b, p.at, p.end);
      shape.texts = pptTexts(b, inner);
      for (var j = 0; j < inner.length; j++) {
        if (inner[j].type === 0x0F9E && inner[j].at + 4 <= inner[j].end) shape.refs.push(docU32(b, inner[j].at));
      }
    }
  }
  return shape;
}

/* Every shape in a drawing, in drawing order, groups opened; not the background */
function pptShapes(b, r, out, depth) {
  var parts = pptChildren(b, r.at, r.end);
  for (var i = 0; i < parts.length && out.length < 100000; i++) {
    var p = parts[i];
    if (p.type === 0xF004) {
      var shape = pptShape(b, p);
      // The group's own record (patriarch, or a group's first), the background, a deleted shape
      if (!(shape.flags & (0x1 | 0x4 | 0x8 | 0x400))) out.push(shape);
    } else if ((p.type === 0xF003 || p.type === 0xF002 || p.type === 0x040C) && depth < PPT_MAX_DEPTH) {
      pptShapes(b, p, out, depth + 1);
    }
  }
  return out;
}

/* ------------------------------------------------------------------------------------
 * The presentation
 * ---------------------------------------------------------------------------------- */

function pptOpen(bytes) {
  var file = docCompound(bytes, "PowerPoint presentation");
  // A PowerPoint 95 file saved with a 97 copy keeps that copy in a storage of its own
  var dual = file.stream("PP97_DUALSTORAGE/PowerPoint Document");
  var doc = dual || file.stream("PowerPoint Document");
  var user = dual ? file.stream("PP97_DUALSTORAGE/Current User") : file.stream("Current User");
  if (!doc) {
    if (file.stream("EncryptionInfo")) docFail("This presentation is protected by a password, and Gander cannot open password-protected presentations.");
    if (file.stream("PP40") || file.stream("Header")) docFail("This is a PowerPoint 95 presentation or older, which Gander cannot read.");
    docFail("This is not a PowerPoint presentation.");
  }
  if (user && user.length >= 20 && docU32(user, 12) === 0xF3D1C4DF) {
    docFail("This presentation is protected by a password, and Gander cannot open password-protected presentations.");
  }

  // The last save, from Current User, or failing that the last one in the stream
  var edit = user && user.length >= 20 ? docU32(user, 16) : -1;
  var r = pptRecord(doc, edit, doc.length);
  if (!r || r.type !== 0x0FF5) {
    edit = -1;
    var top = pptChildren(doc, 0, doc.length);
    for (var t = 0; t < top.length; t++) if (top[t].type === 0x0FF5) edit = top[t].at - 8;
  }

  // The persist directories, newest first, so that the first word on an object stands
  var persist = {};
  var docRef = -1;
  var seen = {};
  var hops = 0;
  while (edit >= 0 && !seen[edit] && hops++ < 10000) {
    seen[edit] = 1;
    var ue = pptRecord(doc, edit, doc.length);
    if (!ue || ue.type !== 0x0FF5 || ue.at + 20 > ue.end) break;
    if (docRef < 0) docRef = docU32(doc, ue.at + 16);
    var dir = pptRecord(doc, docU32(doc, ue.at + 12), doc.length);
    if (dir && dir.type === 0x1772) {
      var p = dir.at;
      while (p + 4 <= dir.end) {
        var head = docU32(doc, p);
        var id = head & 0xFFFFF;
        var n = head >>> 20;
        p += 4;
        for (var k = 0; k < n && p + 4 <= dir.end; k++, p += 4) {
          if (!((id + k) in persist)) persist[id + k] = docU32(doc, p);
        }
      }
    }
    var last = docU32(doc, ue.at + 8);
    if (!last) break;
    edit = last;
  }

  function persisted(ref, type) {
    var rec = ref in persist ? pptRecord(doc, persist[ref], doc.length) : null;
    return rec && rec.type === type ? rec : null;
  }

  var docRec = persisted(docRef, 0x03E8);
  if (!docRec) {
    var tops = pptChildren(doc, 0, doc.length);
    for (var d = 0; d < tops.length; d++) if (tops[d].type === 0x03E8) docRec = tops[d];
  }
  if (!docRec) docFail("This PowerPoint presentation is damaged.");

  // The pictures: the blip store's entries, each holding its picture or pointing into
  // the Pictures stream, decoded only when a slide shows one
  var store = [];
  var group = pptChild(doc, docRec, 0x040B);
  var dgg = group && pptChild(doc, group, 0xF000);
  var bstore = dgg && pptChild(doc, dgg, 0xF001);
  if (bstore) store = pptChildren(doc, bstore.at, bstore.end);
  var pictures = null;
  function blip(pib) {
    var fbse = store[pib - 1];
    if (!fbse || fbse.type !== 0xF007 || fbse.at + 36 > fbse.end) return null;
    var embedded = fbse.at + 36 + doc[fbse.at + 33];
    if (embedded + 8 <= fbse.end) return docBlip(doc, embedded, fbse.end);
    if (!pictures) pictures = file.stream(dual ? "PP97_DUALSTORAGE/Pictures" : "Pictures") || new Uint8Array(0);
    var at = docU32(doc, fbse.at + 28);
    return at < pictures.length ? docBlip(pictures, at, pictures.length) : null;
  }

  // The slides in order, and the notes, from the lists of slides with their text
  var slides = [];
  var notesById = {};
  var parts = pptChildren(doc, docRec.at, docRec.end);
  for (var i = 0; i < parts.length; i++) {
    if (parts[i].type !== 0x0FF0 || (parts[i].inst !== 0 && parts[i].inst !== 2)) continue;
    var list = parts[i].inst;
    var entries = pptChildren(doc, parts[i].at, parts[i].end);
    var run = [];
    var cur = null;
    for (var e = 0; e <= entries.length; e++) {
      if (e < entries.length && entries[e].type !== 0x03F3) {
        run.push(entries[e]);
        continue;
      }
      if (cur) cur.texts = pptTexts(doc, run);
      run = [];
      if (e === entries.length) break;
      cur = { persist: docU32(doc, entries[e].at), id: docU32(doc, entries[e].at + 12), texts: [] };
      if (list === 0 && slides.length < PPT_MAX_SLIDES) slides.push(cur);
      else if (list === 2) notesById[cur.id] = cur;
    }
  }
  if (!slides.length) {
    // No list: every slide container at the stream's top level, in the order saved
    var all = pptChildren(doc, 0, doc.length);
    for (var a = 0; a < all.length && slides.length < PPT_MAX_SLIDES; a++) {
      if (all[a].type === 0x03EE) slides.push({ record: all[a], texts: [] });
    }
  }

  return { slides: slides.map(function (s, index) { return pptSlide(doc, s, index + 1, persisted, notesById, blip); }) };
}

/*
 * One slide: { title, blocks, notes }. The blocks are its shapes in drawing order, each
 * a list of paragraphs or a picture; a placeholder's text lives in the slide list and
 * its shape refers to it, and any listed text no shape refers to comes after.
 */
function pptSlide(doc, s, number, persisted, notesById, blip) {
  var out = { title: [], blocks: [], notes: [] };
  var rec = s.record || persisted(s.persist, 0x03EE);
  var used = {};
  function put(t) {
    var paras = pptParagraphs(t, number);
    if (!paras.length) return;
    if (PPT_TITLE[t.type]) out.title = out.title.concat(paras);
    else out.blocks.push({ paragraphs: paras });
  }
  var notesRef = 0;
  if (rec) {
    var atom = pptChild(doc, rec, 0x03EF);
    if (atom && atom.at + 20 <= atom.end) notesRef = docU32(doc, atom.at + 16);
    var drawing = pptChild(doc, rec, 0x040C);
    var shapes = drawing ? pptShapes(doc, drawing, [], 0) : [];
    for (var i = 0; i < shapes.length; i++) {
      var sh = shapes[i];
      for (var r = 0; r < sh.refs.length; r++) {
        var listed = s.texts[sh.refs[r]];
        if (listed && !used[sh.refs[r]]) {
          used[sh.refs[r]] = 1;
          put(listed);
        }
      }
      if (sh.texts) for (var t = 0; t < sh.texts.length; t++) put(sh.texts[t]);
      if (sh.wordArt.replace(/\s+/g, "")) out.blocks.push({ paragraphs: [{ text: sh.wordArt, level: 0, bullet: false }] });
      if (sh.pib) {
        out.blocks.push({ picture: { bytes: blip(sh.pib), width: sh.width, height: sh.height } });
      }
    }
  }
  for (var k = 0; k < s.texts.length; k++) if (!used[k]) put(s.texts[k]);

  // Speaker notes: the notes list's text for this slide, or the notes page's own text boxes
  var notes = notesById[notesRef];
  var noteTexts = notes ? notes.texts : [];
  if (!noteTexts.length && notes) {
    var page = persisted(notes.persist, 0x03F0);
    var nd = page && pptChild(doc, page, 0x040C);
    var ns = nd ? pptShapes(doc, nd, [], 0) : [];
    for (var n = 0; n < ns.length; n++) if (ns[n].texts) noteTexts = noteTexts.concat(ns[n].texts);
  }
  for (var m = 0; m < noteTexts.length; m++) {
    if (noteTexts[m].type === PPT_NOTES) out.notes = out.notes.concat(pptParagraphs(noteTexts[m], number));
  }
  return out;
}

/* ------------------------------------------------------------------------------------
 * The page
 * ---------------------------------------------------------------------------------- */

/* A bullet for each indent level, as PowerPoint's default master gives them */
var PPT_BULLETS = ["•", "–", "•", "–", "»"];

/*
 * Draws the presentation in buffer into container as an outline and answers the prose it
 * drew, the way vwReadDoc does: one sheet, and on it each slide's number, title, text,
 * pictures and speaker notes in turn. One sheet and not one a slide, because these sheets
 * are paper: a slide of three bullets would be a page of white, and Print would print it so.
 *
 * A note above the sheet says what this is, since a reader expecting slides would otherwise
 * take an outline for a broken rendering, and offers the file to an app that draws slides.
 */
function vwReadPpt(buffer, container) {
  var deck = pptOpen(new Uint8Array(buffer));
  if (!deck.slides.length) docFail("This presentation has no slides.");
  var prose = vwProseOpen(container);
  vwPptNote(prose);

  prose.base = vwProseClass(prose, { font: vwProseFont("Arial", "swiss"), size: 14 });
  vwProseSheet(prose, { width: 612, height: 792, top: 54, right: 54, bottom: 54, left: 54 });
  var body = prose.body;

  var number = vwProseClass(prose, { size: 10, color: "#6b6b6b", before: 20, after: 2 });
  var firstNumber = vwProseClass(prose, { size: 10, color: "#6b6b6b", after: 2 });
  var title = vwProseClass(prose, { size: 20, bold: true, after: 8 });
  var picture = vwProseClass(prose, { before: 4, after: 8 });
  var empty = vwProseClass(prose, { italic: true, color: "#6b6b6b" });
  var notesBox = vwProseClass(prose, { before: 6, after: 4, left: 0, padLeft: 10,
    borderLeft: { width: 2, color: "#b8b3a7" } });
  var notesHead = vwProseClass(prose, { size: 10, bold: true, color: "#6b6b6b", after: 2 });

  function paragraphs(into, list, size) {
    for (var i = 0; i < list.length; i++) {
      var para = list[i];
      var level = Math.max(0, Math.min(para.level || 0, 4));
      var p = document.createElement("p");
      var bag = { after: 4, left: level * 18 };
      if (size) bag.size = size;
      if (para.bullet) {
        bag.left += 18;
        bag.first = -18;
      }
      p.className = vwProseClass(prose, bag);
      p.appendChild(document.createTextNode(para.text));
      if (para.bullet) vwProseLabel(prose, p, PPT_BULLETS[level], {}, 18);
      into.appendChild(p);
    }
  }

  for (var s = 0; s < deck.slides.length; s++) {
    var slide = deck.slides[s];
    var label = "Slide " + (s + 1);
    var named = slide.title.map(function (t) { return t.text; }).join("\n").replace(/^\s+|\s+$/g, "");

    // The slide's number over its title, or as its heading when it has none, so that a
    // screen reader moving by heading moves slide by slide either way. Each is kept on a
    // printed sheet with what follows it, where a number could end one sheet and its title
    // start the next
    var head = document.createElement("h2");
    if (named) {
      var tag = document.createElement("p");
      tag.className = (s ? number : firstNumber) + " vw-keep-next";
      tag.textContent = label;
      body.appendChild(tag);
      head.className = title + " vw-keep-next";
      head.textContent = named;
    } else {
      head.className = (s ? number : firstNumber) + " " + vwProseClass(prose, { bold: true }) + " vw-keep-next";
      head.textContent = label;
    }
    body.appendChild(head);

    var blocks = slide.blocks;
    for (var b = 0; b < blocks.length; b++) {
      if (blocks[b].paragraphs) {
        paragraphs(body, blocks[b].paragraphs);
      } else if (blocks[b].picture) {
        var pic = blocks[b].picture;
        var holder = document.createElement("p");
        holder.className = picture;
        holder.appendChild(vwProsePicture(prose, pic.bytes, pic.width, pic.height, "Picture on slide " + (s + 1)));
        body.appendChild(holder);
      }
    }
    if (!named && !blocks.length && !slide.notes.length) {
      var none = document.createElement("p");
      none.className = empty;
      none.textContent = "No text or pictures on this slide";
      body.appendChild(none);
    }

    if (slide.notes.length) {
      var notes = document.createElement("div");
      notes.className = notesBox;
      var nh = document.createElement("p");
      nh.className = notesHead + " vw-keep-next";
      nh.textContent = "Notes";
      notes.appendChild(nh);
      paragraphs(notes, slide.notes, 12);
      body.appendChild(notes);
    }
  }
  return Promise.resolve(prose);
}

/*
 * The note above the outline. Its button asks the app to offer the file to another app,
 * which the app allows this page once it has said "outline": see ViewerActivity. The button
 * comes with the channel, as the error card's does, so a page with no app behind it has none.
 */
function vwPptNote(prose) {
  var note = document.createElement("div");
  note.className = "vw-outline-note";
  var text = document.createElement("p");
  text.textContent = "An outline of this presentation: the text and pictures of each slide, " +
    "without their layout.";
  note.appendChild(text);
  prose.wrap.appendChild(note);
  vwTellApp("outline");
  vwOnAppPort(function () {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "vw-elsewhere-btn";
    button.textContent = "Open in another app";
    button.addEventListener("click", function () { vwTellApp("elsewhere"); });
    note.appendChild(button);
  });
}
