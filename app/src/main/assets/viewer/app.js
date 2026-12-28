"use strict";

var vwParams = new URLSearchParams(location.search);
var vwName = vwParams.get("name") || "file";
var vwExt = (vwParams.get("ext") || "").toLowerCase();

/* The page's card, emptied and on screen as [className], made where the page has none */
function vwCard(className) {
  var el = document.getElementById("vw-status");
  if (!el) {
    el = document.createElement("div");
    el.id = "vw-status";
    document.body.insertBefore(el, document.body.firstChild);
  }
  el.className = className;
  el.style.display = "";
  el.textContent = "";
  return el;
}

function vwStatus(msg) {
  vwCard("vw-status").textContent = msg;
}

/* Set once the document is on the page, after which a stray script error must not take it away. */
var vwShown = false;

function vwStatusDone() {
  vwShown = true;
  var el = document.getElementById("vw-status");
  if (el) el.style.display = "none";
}

/*
 * The card saying the file could not be shown, in place of the document. Unless [kept] says some
 * of the document is still on the page, the app is told, so that it takes away Search, Night mode,
 * Print and the rest that would now act on nothing, and the card offers the file to another app,
 * which may read what Gander could not. Both go over the app's channel, so a page given none says
 * neither and has no button.
 */
function vwError(title, detail, kept) {
  var el = vwCard("vw-status vw-error");
  var t = document.createElement("div");
  t.className = "vw-error-title";
  t.textContent = title;
  var d = document.createElement("div");
  d.className = "vw-error-detail";
  d.textContent = detail || "";
  el.appendChild(t);
  el.appendChild(d);
  if (kept) return;
  vwTellApp("failed");
  vwOnAppPort(function () {
    // Not if the card has gone or been written over since, by a password prompt or a later card
    if (el.className.indexOf("vw-error") < 0 || el.querySelector(".vw-elsewhere-btn")) return;
    var button = document.createElement("button");
    button.type = "button";
    button.className = "vw-elsewhere-btn";
    button.textContent = "Open in another app";
    button.addEventListener("click", function () { vwTellApp("elsewhere"); });
    el.appendChild(button);
  });
}

/*
 * The card for a document that could not be opened, from the catch at the end of a page's
 * opening steps. Once the document is drawn, a step after that failing leaves it and its tools
 * on the page, as window.onerror does, and is only logged.
 */
function vwOpenFailed(title, detail) {
  if (vwShown) console.error(title + ": " + detail);
  else vwError(title, detail);
}

/*
 * Asks for the password of an encrypted file, on a card headed [heading], and hands what is typed
 * to [answer]. Called again with [wrong] when that password did not work.
 *
 * The prompt is drawn in the page rather than as a native dialog because Gander
 * has no JavascriptInterface in either direction, and that absence is most of
 * what keeps an untrusted document from reaching the app. GrapheneOS's PdfViewer
 * answers the same question over a bridge; this is the cheaper half of that
 * trade, not a worse version of it.
 *
 * There is no cancel. Back leaves the viewer, which is what a reader without the
 * password would do anyway, and a cancel button would only trade that for an
 * error card saying the same thing.
 */
function vwAskPassword(heading, wrong, answer) {
  var el = vwCard("vw-status vw-ask");

  var title = document.createElement("div");
  title.className = "vw-ask-title";
  title.textContent = heading;
  el.appendChild(title);

  /*
   * The retry line is a node of its own rather than a rewrite of the label, and
   * it carries role=alert.
   *
   * An alert is announced when it arrives, which is the only thing that works
   * here: this card is built from nothing on every ask, so a live region would
   * turn up already holding its text with no change for a screen reader to
   * notice. Compare the search counter in ViewerActivity, which is a live region
   * done the other way round, because that element stays put and only its text
   * moves.
   *
   * It also names the field through aria-describedby, so the message is read a
   * second time when focus lands below. Belt and braces on purpose: which of the
   * two a given reader hears depends on their screen reader, and hearing it twice
   * costs less than not hearing it.
   */
  var retryNote = null;
  if (wrong) {
    retryNote = document.createElement("div");
    retryNote.id = "vw-pw-alert";
    retryNote.className = "vw-ask-alert";
    retryNote.setAttribute("role", "alert");
    retryNote.textContent = "That password did not work.";
    el.appendChild(retryNote);
  }

  var label = document.createElement("label");
  label.className = "vw-ask-label";
  label.htmlFor = "vw-pw";
  label.textContent = "Enter its password to open it.";
  el.appendChild(label);

  /* A form, not a bare button, so the on-screen keyboard's Go key submits too. */
  var row = document.createElement("form");
  row.className = "vw-ask-row";

  var input = document.createElement("input");
  input.type = "password";
  input.id = "vw-pw";
  input.className = "vw-ask-input";
  if (retryNote) input.setAttribute("aria-describedby", retryNote.id);
  // A document password is not a site login; nothing should offer to save it.
  input.autocomplete = "off";
  input.setAttribute("autocapitalize", "none");
  input.setAttribute("autocorrect", "off");
  input.spellcheck = false;

  var btn = document.createElement("button");
  btn.type = "submit";
  btn.className = "vw-ask-btn";
  btn.textContent = "Open";

  row.appendChild(input);
  row.appendChild(btn);
  el.appendChild(row);

  row.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!input.value) {
      input.focus();
      return;
    }
    var pw = input.value;
    /* Drop the answer out of the DOM on the way past, and put the status line
       back so that decrypting a large document does not read as a dead tap. */
    input.value = "";
    vwStatus("Opening document…");
    answer(pw);
  });

  /* Focus, and not a keyboard. WebView raises the IME only for a field focused
     by a gesture, and this runs as the file is read, so the reader still taps
     to type either way. What it does buy is a screen reader landing on the field
     and reading the label, and the alert with it, without being sent looking. */
  input.focus();
}

/*
 * The app's end of the channel, for every page that is given one. Kotlin hands it over in one
 * message, named vw-search-port, which carries the port, and no other message is taken. A page
 * hears the app's commands through vwOnCommand and answers with vwTellApp.
 */
var vwAppPort = null;
var vwAppPortWaiters = [];
var vwCommandHandler = null;
var vwCommandFailed = null;
var vwCommandsEarly = [];
window.addEventListener("message", function (e) {
  if (e.data !== "vw-search-port" || !e.ports || !e.ports.length || vwAppPort) return;
  vwAppPort = e.ports[0];
  vwAppPort.onmessage = function (m) { vwCommand(String(m.data || "")); };
  var waiting = vwAppPortWaiters;
  vwAppPortWaiters = [];
  waiting.forEach(function (then) { then(); });
});

/* One command from the app, to the page's handler, or kept for it until the page names one. */
function vwCommand(msg) {
  // The reader moving the page from the app, by the scroll thumb or native find ("u"), a search,
  // Go to page or Contents, is as much a touch as a finger on the page, so a place reopened at
  // stops pulling the screen back to it
  if (msg === "u" || /^[qnpge]/.test(msg)) {
    if (typeof vwSpot !== "undefined") vwSpot.touch();
    if (msg === "u") return;
  }
  if (!vwCommandHandler) {
    vwCommandsEarly.push(msg);
    return;
  }
  // An error would reach window.onerror, which puts the error card over a document that is fine
  try {
    vwCommandHandler(msg);
  } catch (err) {
    console.error(err);
    if (vwCommandFailed) vwCommandFailed();
  }
}

/*
 * Hands every command the app sends to [handler], the page's one, and calls [failed], where
 * given, after a command that threw.
 */
function vwOnCommand(handler, failed) {
  vwCommandHandler = handler;
  vwCommandFailed = failed || null;
  var early = vwCommandsEarly;
  vwCommandsEarly = [];
  early.forEach(vwCommand);
}

/* Runs [then] once the page has the app's channel, at once if it has it already. */
function vwOnAppPort(then) {
  if (vwAppPort) then();
  else vwAppPortWaiters.push(then);
}

/* Says [msg] to the app, once there is a channel to say it on. */
function vwTellApp(msg) {
  vwOnAppPort(function () { vwAppPort.postMessage(msg); });
}

/*
 * The card a viewer shows instead of its document when the WebView is too old for the
 * library that draws it, and whether it showed it. Called before the viewer reads a
 * byte, and a true answer means stop: the card is the whole page.
 *
 * Kotlin decides, and says so on the URL. webview=<major>&needs=<floor> arrive only when
 * the engine about to render is older than the library supports; PDFs, Word documents
 * and Markdown each have a floor, and WebViewFloor.kt says where each number comes from.
 * That is a version read from the system rather than a timeout or a feature sniff, so
 * the same phone gets the same answer every time.
 *
 * locked=1 arrives when the reader has no way to update the WebView, which is the case on
 * a phone whose manufacturer supplies it and allows no replacement. Telling those readers
 * to go and update it is the one thing the card must not do. On such a phone the version
 * sometimes cannot be read at all, and then locked=1 arrives without a major beside it,
 * which is why this gates on either parameter rather than on the version.
 *
 * Once the card is up nothing may replace it, which is why window.onerror goes. pdf.html
 * fetches its renderer after this file whatever happens, an engine that old often cannot
 * parse it, and that failure would land in the handler at the foot of this file and swap
 * the card for the parser's complaint. That is what issue #31 was, on WebView 64. The
 * Word and Markdown libraries load ahead of this file, so their failures never reach it.
 */
function vwWebViewTooOld(what) {
  var have = vwParams.get("webview");
  var locked = vwParams.get("locked");
  if (!have && !locked) return false;
  vwNeedsNewerWebView(what, have, vwParams.get("needs"), locked);
  window.onerror = null;
  return true;
}

/*
 * what is the format as the sentences need it, plural and capitalised: "PDFs", "Word
 * documents", "Markdown files". No floor is written here. The number arrives in the query
 * string so that raising one stays a one-constant edit in Kotlin, which means every
 * sentence has to work without it too.
 *
 * No card says what else still opens. On the oldest engines that see one, other formats
 * fail as well: on the WebView 64 of issue #31, PDFs, Word documents and Markdown all did.
 */
function vwNeedsNewerWebView(what, have, needs, locked) {
  if (locked) {
    vwError(
      what + " cannot be shown on this phone",
      (needs
        ? what + " need the browser engine built into your phone to be version " +
          needs + " or newer, and this one is " + (have || "older") + ". "
        : what + " need a newer browser engine than the one built into your phone. ") +
      "On this phone that engine comes from the manufacturer and cannot be " +
      "updated or replaced, so installing Android System WebView will not help."
    );
    return;
  }
  vwError(
    "Android System WebView is too old to show " + what,
    "Gander opens " + what + " using Android System WebView, the browser engine built " +
    "into your phone. " +
    (have && needs
      ? what + " need version " + needs + " or newer, and this one is " + have + ". "
      : "") +
    "Updating Android System WebView and reopening the file will fix it."
  );
}

/*
 * How wide the WebView is in real device pixels, or 0 if that can't be established, which
 * pdf.mjs and pdfsimple.js divide by the visible layout width to draw their pages sharp. Asked
 * afresh each time, since the fit to the screen is applied after layout, and a pinch never moves
 * it. Checked against the screen's own width, because a wrong answer shows only as blurry pages:
 * 0 when it comes out wider than the screen, or under a quarter of it, which leaves split screen.
 */
function vwPhysicalWidth() {
  var vv = window.visualViewport;
  if (!vv || !(vv.width > 0)) return 0;
  var dpr = window.devicePixelRatio || 1;
  var seen = vv.width * dpr * (vv.scale > 0 ? vv.scale : 1);
  var screenWidth = window.screen && window.screen.width > 0
    ? window.screen.width * dpr
    : 0;
  if (!(seen > 0) || !(screenWidth > 0)) return 0;
  if (seen > screenWidth * 1.05 || seen < screenWidth * 0.25) return 0;
  return seen;
}

/*
 * Publish the height the reader can actually see as --vw-fit, for the viewers that
 * centre a document short enough to fit on the screen.
 *
 * 100vh is not reliably that height. These pages carry no viewport meta, so the WebView
 * lays out at 980 CSS px and scales that to the screen, and the initial containing block
 * is fixed at the 980-wide geometry. A page whose content is wider than 980 overflows,
 * loadWithOverviewMode zooms further out to fit it, and the reader can then see more CSS
 * px of height than 100vh reports. Measured on the phone: an ordinary widescreen deck is
 * 1279 px wide and shows 2467 px of height against a 100vh that stays at 1886.
 *
 * window.innerHeight is the number that is right, and it is the one to use rather than
 * visualViewport.height, which shrinks as the reader pinches in. Centring against that
 * would move the document under the gesture; innerHeight holds still through a pinch and
 * changes only when the screen does.
 *
 * Call this once the document is in the DOM, because it is the content overflowing that
 * changes the answer and no resize is fired when that happens. The listener bound here is
 * for rotation, which does fire one, and is the only word the page gets: ViewerActivity
 * declares configChanges and never rebuilds. It binds on first call rather than on load
 * so that the viewers with nothing to centre do not carry it.
 */
var vwFitBound = false;

function vwFitHeight() {
  if (!vwFitBound) {
    vwFitBound = true;
    addEventListener("resize", vwFitHeight);
  }
  document.documentElement.style.setProperty("--vw-fit", window.innerHeight + "px");
  // A document wider than the layout zooms the page out, which changes what a dp is here
  vwPlaceTop();
}

/*
 * The room a document leaves at its top for the title bar Gander floats over it, which goes up
 * out of sight as the reader scrolls down. Issue #40.
 *
 * top= on the URL, and "t" over the channel when it changes, give the bar's height in dp, and
 * --vw-top is that in this page's CSS px at its widest zoom, kept clear by app.css. vv.width *
 * vv.scale is the WebView's width in dp at any pinch and innerWidth what the page fits across it
 * at the widest, so the two say what a dp is here. --vw-bar-gone is how much of the bar is out
 * of sight, in the same px, for whatever on the page is held under it.
 */
var vwTopDp = Number(vwParams.get("top")) || 0;
var vwTopPx = 0;
var vwTopBound = false;
var vwBarGoneDp = 0;
var vwBarGonePx = 0;

/*
 * The room the phone's navigation bar takes at the foot of the screen, which the document runs
 * under, issue #90: foot= on the URL and "f" over the channel, in dp. Nothing while its buttons
 * are hidden. --vw-foot is that in this page's CSS px, for what is held at the foot of the screen,
 * and vwFootPx the same for a script; a "vw-foot" event says it changed.
 */
var vwFootDp = Number(vwParams.get("foot")) || 0;
var vwFootPx = 0;

/*
 * The room a document leaves at its end, so its last lines can be scrolled clear of the navigation
 * bar while the bar is up: --vw-foot-room, in this page's CSS px, kept clear by app.css. The most
 * the bar has needed rather than what it needs now, so the bar's coming and going as the reader
 * scrolls never changes how long the document is.
 */
var vwFootRoomDp = vwFootDp;
var vwFootRoomPx = 0;

function vwPlaceTop() {
  if (!vwTopDp && !vwTopPx && !vwFootDp && !vwFootPx) return;
  if (!vwTopBound) {
    vwTopBound = true;
    // Turning the phone changes the width a dp is measured against
    addEventListener("resize", vwPlaceTop);
  }
  var vv = window.visualViewport;
  var across = vv && vv.scale > 0 ? vv.width * vv.scale : 0;
  var perDp = across > 0 && window.innerWidth > 0 ? window.innerWidth / across : 1;
  var px = vwTopDp * perDp;
  var gone = vwBarGoneDp * perDp;
  var root = document.documentElement.style;
  if (px !== vwTopPx) {
    vwTopPx = px;
    root.setProperty("--vw-top", px + "px");
  }
  if (gone !== vwBarGonePx) {
    vwBarGonePx = gone;
    root.setProperty("--vw-bar-gone", gone + "px");
  }
  var foot = vwFootDp * perDp;
  if (foot !== vwFootPx) {
    vwFootPx = foot;
    root.setProperty("--vw-foot", foot + "px");
    window.dispatchEvent(new Event("vw-foot"));
  }
  vwFootRoomDp = Math.max(vwFootRoomDp, vwFootDp);
  var footRoom = vwFootRoomDp * perDp;
  if (footRoom !== vwFootRoomPx) {
    vwFootRoomPx = footRoom;
    root.setProperty("--vw-foot-room", footRoom + "px");
  }
}

vwPlaceTop();

/* How much of the page's width the screen shows: 1 with all of it, 0.5 pinched in to twice that.
   A bar covers this much of vwTopPx or vwFootPx, being the same height on the screen at any zoom. */
function vwAcross() {
  var vv = window.visualViewport;
  return vv && vv.width > 0 && window.innerWidth > 0 ? Math.min(1, vv.width / window.innerWidth) : 1;
}

/*
 * scrollIntoView(), clear of the bars for a reader who is pinched in too. app.css's scroll-padding
 * is what the bars cover with the whole page across the screen. Pinched in it would be that many
 * times too tall, enough to put a search hit behind the bar or off the foot of the screen.
 */
function vwIntoView(el, how) {
  var across = vwAcross();
  if (across > 0.999) {
    el.scrollIntoView(how);
    return;
  }
  var root = document.documentElement.style;
  var top = root.scrollPaddingTop, bottom = root.scrollPaddingBottom;
  root.scrollPaddingTop = vwTopPx * across + "px";
  root.scrollPaddingBottom = vwFootPx * across + "px";
  el.scrollIntoView(how);
  root.scrollPaddingTop = top;
  root.scrollPaddingBottom = bottom;
}

/*
 * The app on the bar, over the channel, from whichever script holds it: "t<dp>" its height, which
 * the search bar under it adds to, "b<dp>" how much of it has gone up out of sight, sent as it
 * follows the reader's scrolling, and "f<dp>" the room at the foot of the screen. Answers whether
 * the message was one of those.
 */
function vwBarSaid(msg) {
  var verb = msg.charAt(0);
  var dp = Number(msg.slice(1)) || 0;
  if (verb === "t") vwTopDp = dp;
  else if (verb === "b") vwBarGoneDp = dp;
  else if (verb === "f") vwFootDp = dp;
  else return false;
  vwPlaceTop();
  return true;
}

/*
 * Gives each sheet its own paper size for print, which Chromium then fits to the paper
 * chosen. Without it an A4 page printed on Letter runs on to a second, nearly empty sheet.
 * A named page per size, since a document can turn some of its pages sideways.
 */
function vwPrintSizes(sheets) {
  var rules = "";
  var names = {};
  for (var i = 0; i < sheets.length; i++) {
    var style = sheets[i].style;
    // A Word page's height is a minimum, since its text may run past it; a slide's is fixed
    var height = style.minHeight || style.height;
    if (!style.width || !height) continue;
    var size = style.width + " " + height;
    if (!names[size]) {
      names[size] = "vw-sheet-" + i;
      rules += "@page " + names[size] + " { size: " + size + "; } ";
    }
    style.page = names[size];
  }
  if (!rules) return;
  var css = document.createElement("style");
  css.textContent = "@media print { " + rules + "}";
  document.head.appendChild(css);
}

/*
 * Takes the address off every link in a rendered document that is not a web or mail
 * address, a phone number or a jump within the page.
 *
 * docx-preview copies a link's target out of the file into href without looking at it,
 * and PPTXjs and SheetJS write theirs into markup too, so a crafted document can carry
 * a javascript: link, or one to another of Gander's pages. The page's policy already
 * refuses to run the first and ViewerActivity to open the second; this makes both
 * plain text, which is also what they look like to anyone who taps them. A list of
 * what may stay rather than of what must go, because browsers read "java\nscript:" as
 * javascript: and a list of bad schemes would have to know every such spelling.
 */
function vwDisarmLinks(root) {
  // An SVG link may carry its address as xlink:href instead, which a[href] doesn't match
  var links = root.querySelectorAll("a[href], area[href], a[*|href]");
  for (var i = 0; i < links.length; i++) {
    var href = vwLinkAddress(links[i]).trim();
    if (href.charAt(0) === "#") continue;
    var scheme = /^([a-z][a-z0-9+.-]*):/i.exec(href);
    if (scheme && /^(https?|mailto|tel)$/i.test(scheme[1])) continue;
    links[i].removeAttribute("href");
    links[i].removeAttributeNS(VW_XLINK, "href");
  }
}

var VW_XLINK = "http://www.w3.org/1999/xlink";

/* Where [link] goes, by its href or, for an SVG link, its xlink:href */
function vwLinkAddress(link) {
  return link.getAttribute("href") || link.getAttributeNS(VW_XLINK, "href") || "";
}

/*
 * A document's contents list, issue #79, as the message the app reads (parseContents in
 * PortMessage.kt): "contents" and then a line for each entry, "<depth> <place> <dir> <lang>
 * <title>", from [entries] of { depth, place, title } and, for a book, the title's dir and lang. A PDF's comes from its outline (pdf.mjs), a Word
 * document's from its headings (docx.js) and a book's from its own list (epub.js). The app shows
 * it full screen (ContentsList.kt), the one list for all three, and sends back "e<n>" for the
 * entry tapped, counting from nought in the order sent.
 *
 * The place is a page for a PDF or a Word document, which the list shows beside the entry, and a
 * chapter in reading order for a book, from one. Both tell the app which entry the reader is in.
 * Place 0 is an entry that goes nowhere, a web address or a heading with nothing under it, which
 * is listed and cannot be tapped. The message is "" when no entry goes anywhere, since that is no
 * way round the document. The limits are a document's, which can say anything: an entry for every
 * line of a long legal code is well inside them, a list written to choke the app is not, and the
 * app drops a message past them.
 *
 * dir is auto, ltr or rtl, auto where none is given, as a book's labels say which way they read
 * (#54). lang is the title's language, or "-" for none said.
 *
 * Returns the message and the entries it holds, in its order, which "e<n>" is counted in.
 */
var VW_CONTENTS_MOST = 5000;
var VW_CONTENTS_TITLE_MOST = 300;

function vwContents(entries) {
  var lines = [];
  var kept = [];
  var any = false;
  for (var i = 0; i < entries.length && lines.length < VW_CONTENTS_MOST; i++) {
    /* On one line, since a line is an entry, and cut to a length a list can show */
    var title = String(entries[i].title || "").replace(/[\s\u0000-\u001f\u007f-\u009f]+/g, " ").trim();
    title = Array.from(title).slice(0, VW_CONTENTS_TITLE_MOST).join("");
    if (!title) continue;
    if (entries[i].place) any = true;
    var dir = /^(ltr|rtl)$/.test(entries[i].dir) ? entries[i].dir : "auto";
    var lang = /^[A-Za-z0-9-]{1,35}$/.test(entries[i].lang || "") ? entries[i].lang : "-";
    lines.push(entries[i].depth + " " + entries[i].place + " " + dir + " " + lang + " " + title);
    kept.push(entries[i]);
  }
  return any ? { message: "contents\n" + lines.join("\n"), kept: kept } : { message: "", kept: [] };
}

/*
 * The entry "e<n>" names, or null for a number the list does not have. The number is checked
 * here because it is only text off the port.
 */
function vwContentsEntry(kept, msg) {
  /* Digits only: Number reads "" and " " as nought */
  var digits = msg.slice(1);
  var n = /^\d{1,9}$/.test(digits) ? Number(digits) : -1;
  return n >= 0 && n < kept.length ? kept[n] : null;
}

/*
 * invert(1) hue-rotate(180deg), written out as pdf.html's #vw-invert has it. Night mode turns a
 * colour over with this, so dark ink goes light and a blue heading stays blue: night.js for a
 * Word or prose page and xlsx-styles.js for a sheet's own colours.
 */
var VW_NIGHT_MATRIX = [
  [0.574, -1.430, -0.144, 1],
  [-0.426, -0.430, -0.144, 1],
  [-0.426, -1.430, 0.856, 1]
];

/*
 * A picture named by a path from the file's own folder is asked of DocumentServer, which finds it
 * when the file was opened from a folder added in Gander: see PicturesBeside.kt. For the Markdown
 * page and the HTML page alike.
 */
function vwPointPicturesBeside(root) {
  root.querySelectorAll("img[src]").forEach(function (img) {
    var src = img.getAttribute("src");
    if (vwBesideTheFile(src)) img.setAttribute("src", vwBesideUrl(src));
  });
  // Such as the dark version of a logo. A srcset lists "address size" pairs, split at a comma
  // that ends an address.
  root.querySelectorAll("img[srcset], source[srcset]").forEach(function (el) {
    el.setAttribute("srcset", el.getAttribute("srcset").replace(/(^|,)(\s*)(\S*[^\s,])/g,
      function (all, comma, space, src) {
        return comma + space + (vwBesideTheFile(src) ? vwBesideUrl(src) : src);
      }));
  });
}

/* Not a URL, nor a path from the top of a website, nor a link within the page */
function vwBesideTheFile(src) {
  return !/^\s*([a-z][a-z\d+.-]*:|[\/\\#]|$)/i.test(src);
}

function vwBesideUrl(src) {
  return "/beside?path=" + encodeURIComponent(src);
}

/*
 * Gives [link] [href] to lead to where it is a website, an email address or a phone number, the
 * addresses the app offers a reader who taps a link (#91), and leaves it leading nowhere
 * otherwise. For a reader that builds its links itself rather than taking a document's markup.
 */
function vwLinkTo(link, href) {
  href = String(href || "").trim();
  if (/^(https?|mailto|tel):/i.test(href)) link.setAttribute("href", href);
}

/*
 * Hands the app [address], a website, email address or phone number a link the reader just
 * tapped leads to, for a page that takes the tap itself, as a book's does. It goes as the tap
 * on the link would have gone: the app stops it, shows the reader the address and opens it
 * only if they say so (addressToOffer in LinkOffer.kt). Called inside the tap, which is how
 * the app knows a person asked.
 */
function vwOfferAddress(address) {
  var a = document.createElement("a");
  a.href = address;
  a.click();
}

function vwDocUrl() {
  return "/doc/file" + (vwExt ? "." + vwExt : "");
}

/*
 * How large a document has to be before the card goes up for reading it.
 *
 * .vw-wait holds the card back for 700 ms by animating its visibility, and only the
 * page's main thread can end that. Every page but the PDF one reads its document in
 * one piece on that thread, and a document fetched well inside the hold gave it no
 * chance to: the hold ran out unseen, and a spreadsheet of thirty thousand rows left
 * the reader on a blank page for the seconds it took to read, where before the hold
 * they were shown the card. Past this size the card goes up at once, and is given a
 * frame to be drawn in, before the reading starts.
 *
 * A megabyte is a judgment rather than a measurement. Below it, reading is short
 * enough that the hold covers it in the files .vw-wait was measured on; above it, a
 * card that comes and goes quickly costs less than a blank page for a slow one.
 */
var VW_BUSY_BYTES = 1024 * 1024;

/* [doc], once the card is on screen if [size] says reading it will take a while. */
function vwShowBusy(doc, size) {
  var el = document.getElementById("vw-status");
  if (size < VW_BUSY_BYTES || !el || el.style.display === "none") return doc;
  el.classList.remove("vw-wait");
  return new Promise(function (resolve) {
    // The frame the card is drawn in comes after this callback, and the timeout after it
    requestAnimationFrame(function () { setTimeout(function () { resolve(doc); }, 0); });
  });
}

/*
 * Fetch the document being viewed. kind: "buffer" | "text". [guessed], where given, is told the code
 * page the app takes the file to be written in, or null: see vwEncodingOf.
 */
function vwFetchDoc(kind, guessed) {
  return fetch(vwDocUrl() + (guessed ? "?encoding=guess" : "")).then(function (r) {
    if (!r.ok) throw new Error("Could not read the file (HTTP " + r.status + ")");
    if (guessed) guessed(r.headers.get("X-Gander-Encoding"));
    return kind === "text" ? r.text() : r.arrayBuffer();
  }).then(function (doc) {
    return vwShowBusy(doc, kind === "text" ? doc.length : doc.byteLength);
  });
}

/* How many a phone with this much memory is allowed, at [perGb] for each GB. The browser says 8 at
   most, and nothing in some WebViews, which are taken to have 4. */
function vwMostForMemory(perGb) {
  var gb = navigator.deviceMemory;
  if (!(gb > 0)) gb = 4;
  return Math.round(Math.min(gb, 8) * perGb);
}

/* A length for the size line under a model or a drawing: whole from a hundred up, one decimal place
   from ten, two below that, and two significant figures under one. */
function vwLength(v) {
  if (v >= 100) return String(Math.round(v));
  if (v >= 10) return String(Math.round(v * 10) / 10);
  if (v >= 1) return String(Math.round(v * 100) / 100);
  return String(Number(v.toPrecision(2)));
}

function vwEscape(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/* Anything can be asked for as text, including a multi-gigabyte binary, so the
   text viewer reads a page at a time and lets the reader ask for the next one
   rather than committing the whole file to the DOM up front. */
var VW_TEXT_PAGE = 5 * 1024 * 1024;

/* Encoding of a file from its byte order mark, if it has one, else the code page
   Gander guessed it is in (TextEncoding.kt, issue #78, which never guesses for a
   file with a mark), else UTF-8. The decoder strips the mark itself. */
function vwEncodingOf(bytes, guessed) {
  if (bytes.length >= 2 && bytes[0] === 0xFF && bytes[1] === 0xFE) return "utf-16le";
  if (bytes.length >= 2 && bytes[0] === 0xFE && bytes[1] === 0xFF) return "utf-16be";
  return guessed || "utf-8";
}

/* A decoder for [label], or for UTF-8 should this engine not know it. */
function vwDecoder(label) {
  try {
    return new TextDecoder(label);
  } catch (e) {
    return new TextDecoder("utf-8");
  }
}

/*
 * Opens the document for paged reading. Resolves to { next }, where next()
 * resolves to { text, bytes, done } for the next VW_TEXT_PAGE bytes.
 */
function vwOpenText() {
  return vwOpenTextPages().then(function (doc) {
    // A page is read into the DOM in one piece, like any other document: see VW_BUSY_BYTES
    var next = doc.next;
    doc.next = function () {
      return next().then(function (page) { return vwShowBusy(page, page.bytes); });
    };
    return doc;
  });
}

function vwOpenTextPages() {
  return fetch(vwDocUrl() + "?encoding=guess").then(function (r) {
    if (!r.ok) throw new Error("Could not read the file (HTTP " + r.status + ")");
    var guessed = r.headers.get("X-Gander-Encoding");

    // One streaming decoder across every page, so a multi-byte character split
    // by a page boundary still comes out whole. Decoding stays lenient, so an
    // unfamiliar encoding degrades to replacement characters rather than an error
    var decoder = null;
    function decode(bytes, last) {
      if (!decoder) decoder = vwDecoder(vwEncodingOf(bytes, guessed));
      return { text: decoder.decode(bytes, { stream: !last }), bytes: bytes.length, done: last };
    }

    var reader = r.body.getReader();
    var pending = [];
    var held = 0;
    var ended = false;

    return {
      next: function () {
        // Overshoot the page by a chunk rather than stopping level with it, so
        // a file that ends exactly on the boundary is known to be finished and
        // does not offer an empty page
        function pump() {
          if (ended || held > VW_TEXT_PAGE) return Promise.resolve();
          return reader.read().then(function (res) {
            if (res.done) { ended = true; return; }
            pending.push(res.value);
            held += res.value.length;
            return pump();
          });
        }
        return pump().then(function () {
          var take = Math.min(held, VW_TEXT_PAGE);
          var page = new Uint8Array(take);
          var off = 0;
          while (off < take) {
            var chunk = pending[0];
            var n = Math.min(chunk.length, take - off);
            page.set(chunk.subarray(0, n), off);
            off += n;
            if (n === chunk.length) pending.shift();
            else pending[0] = chunk.subarray(n);
          }
          held -= take;
          return decode(page, ended && held === 0);
        });
      }
    };
  });
}

/*
 * Whether most of text's letters are in a right-to-left script, or null when it has none or the
 * engine cannot tell scripts apart. Not its first letter: a file in Arabic or Hebrew often opens
 * with an English name or header. Script extensions (scx) take in the tatweel, U+0640, which
 * Arabic and Persian text draws rules with: its own script is Common, so a rule of it would count
 * against. A \p{} literal would stop engines below Chromium 64 parsing this file, so the patterns
 * are built when asked for.
 */
function vwMostlyRightToLeft(text) {
  var letter, rtlLetter;
  try {
    letter = new RegExp("\\p{L}", "gu");
    rtlLetter = new RegExp("(?=\\p{L})[\\p{scx=Arabic}\\p{scx=Hebrew}\\p{scx=Syriac}" +
      "\\p{scx=Thaana}\\p{scx=Nko}\\p{scx=Adlam}]", "gu");
  } catch (e) {
    return null;
  }
  var all = (text.match(letter) || []).length;
  return all ? (text.match(rtlLetter) || []).length * 2 > all : null;
}

/* How much of a document the count reads. Its opening tells as well as the whole, and counting
   megabytes at once holds hundreds of megabytes of matches. */
var VW_DIRECTION_SAMPLE = 64 * 1024;

var VW_JSON_INDENT = "  ";

/*
 * The largest document worth laying out, in characters.
 *
 * Laying out costs little; drawing the result costs a great deal, because a
 * minified megabyte becomes about a hundred thousand lines. Measured at 390x844
 * with the processor slowed fourfold, which is roughly a mid-range phone: 1 MB
 * takes 1.0 s to lay out and draw against 0.4 s drawn as it came, 2 MB takes
 * 2.3 s against 0.7 s, and 5 MB takes 5.7 s against 1.8 s and needs 96 MB of
 * heap. Tripling the time a large file takes to open is not a trade its reader
 * asked for, and past a hundred thousand lines nobody is reading by scrolling
 * anyway: they are searching, which works either way.
 *
 * A first page shorter than this is also certain to be the whole file, since a
 * page that is not the last is always VW_TEXT_PAGE bytes, and that many bytes
 * cannot decode to fewer characters than this.
 */
var VW_JSON_MAX = 1024 * 1024;

/*
 * The most a layout may come to, past which the file is shown as it came.
 *
 * VW_JSON_MAX bounds what goes in, and what comes out can be far more. Every line
 * is indented by its depth, so a file nested deep grows with the square of how
 * deep: forty kilobytes of brackets inside brackets, which JSON.parse accepts, came
 * to more characters than a string can hold, and the page opened on an error rather
 * than on the file. And bare numbers are two characters a line, so a megabyte of
 * them is five times the hundred thousand lines the cap was measured against.
 */
var VW_JSON_MAX_OUT = 4 * VW_JSON_MAX;
var VW_JSON_MAX_LINES = 150 * 1000;

/*
 * Lays a JSON document out over several lines, indented by depth. Answers null
 * if the text is not JSON, and the caller then shows the file as it is.
 *
 * Only the whitespace between tokens is rewritten; every value is copied
 * through exactly as it was written. That distinction is the whole point. The
 * obvious implementation, JSON.parse followed by JSON.stringify, is a rewrite
 * rather than a reformat: it rounds any number past 2^53 to a different number,
 * turns 1.0 into 1 and 1e5 into 100000, keeps only the last of a set of
 * duplicate keys, and moves keys that look like integers to the front of their
 * object. A viewer that quietly altered what a file said would be worse than
 * one that was hard to read.
 *
 * JSON.parse is still what decides whether the text is JSON. With the grammar
 * proved sound, the pass below only has to know whether it is inside a string.
 */
function vwFormatJson(text) {
  try {
    JSON.parse(text);
  } catch (e) {
    return null;
  }

  var pads = [""];
  function pad(depth) {
    while (pads.length <= depth) pads.push(pads[pads.length - 1] + VW_JSON_INDENT);
    return pads[depth];
  }

  var out = [];
  var n = text.length;
  var depth = 0;
  var i = 0;
  var size = n;
  var lines = 1;

  function newline() {
    var indent = pad(depth);
    out.push("\n", indent);
    size += 1 + indent.length;
    lines++;
  }

  // A container that has just opened and is still empty. Breaking the line is
  // put off until something turns up inside it, so that {} and [] stay whole.
  var fresh = false;
  function begin() {
    if (fresh) {
      newline();
      fresh = false;
    }
  }

  while (i < n) {
    if (size > VW_JSON_MAX_OUT || lines > VW_JSON_MAX_LINES) return null;
    var c = text.charAt(i);

    if (c === '"') {
      begin();
      var str = i;
      i++;
      while (i < n) {
        var s = text.charAt(i);
        i++;
        if (s === "\\") i++;      // whatever follows an escape is not the end
        else if (s === '"') break;
      }
      out.push(text.slice(str, i));
    } else if (c === " " || c === "\t" || c === "\n" || c === "\r") {
      i++;                        // the spacing the file came with is dropped
    } else if (c === "{" || c === "[") {
      begin();
      out.push(c);
      depth++;
      fresh = true;
      i++;
    } else if (c === "}" || c === "]") {
      depth--;
      if (fresh) fresh = false;
      else newline();
      out.push(c);
      i++;
    } else if (c === ",") {
      out.push(",");
      newline();
      i++;
    } else if (c === ":") {
      out.push(": ");
      size++;
      i++;
    } else {
      // A number, or true, false or null. In sound JSON it runs until the next
      // structural character, so it can be copied in one piece.
      begin();
      var lit = i;
      while (i < n && '{}[],: \t\n\r"'.indexOf(text.charAt(i)) < 0) i++;
      out.push(text.slice(lit, i));
    }
  }

  return out.join("");
}

/* Byte count as a short human size, for "showing the first N" notices. */
function vwFormatSize(bytes) {
  var mb = bytes / (1024 * 1024);
  if (mb < 1) return Math.max(1, Math.round(bytes / 1024)) + " KB";
  return (mb >= 10 ? Math.round(mb) : Math.round(mb * 10) / 10) + " MB";
}

/*
 * Except ResizeObserver's notice that sizes changed again within a frame, which is no failure: the
 * observer gets them in the next one. Chromium 102 sends it as a sheet with wrapped text opens, and
 * the card covered a sheet that had drawn.
 */
window.onerror = function (message) {
  if (/ResizeObserver loop/.test(String(message))) return;
  /* A drawn document stays, with Search, Night mode and Print; the engine still logs the error,
     since this does not return true. */
  if (vwShown) return;
  vwError("Something went wrong while rendering", String(message));
};
