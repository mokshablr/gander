/* Nothing is read below marked's floor. The card is already up, and the library in the
   head either did not parse, below Chromium 84, or would fail on its first document,
   below 93: issue #31, where this said "marked is not defined" instead. See
   vwWebViewTooOld in app.js. */
if (!vwWebViewTooOld("Markdown files")) {
  vwFetchDoc("text")
    .then(function (txt) {
      marked.use(vwMath.extension);
      var html = marked.parse(txt, { gfm: true, breaks: false });
      var content = document.getElementById("content");
      DOMPurify.addHook("uponSanitizeAttribute", notAHook);
      content.innerHTML = DOMPurify.sanitize(html, PURIFY);
      pointPicturesBeside(content);
      markToDos(content);
      // Code reads left to right in a document of any language, unless the code
      // itself says otherwise.
      content.querySelectorAll("pre, code").forEach(function (el) {
        if (!el.hasAttribute("dir") && !el.parentElement.closest("pre[dir], code[dir]")) el.dir = "ltr";
      });
      return vwMath.draw(content).then(function () {
        content.dir = vwMostlyRightToLeft(proseText(content)) ? "rtl" : "ltr";
        vwStatusDone();
        vwSpot.keep(function () { return content; });
      });
    })
    .catch(function (e) { vwOpenFailed("Could not render this Markdown file", String(e)); });
}

/* The file's HTML shares the page with Gander's card and title bar, so it may not bring a
   stylesheet. Nor may it name an element as one of Gander's own hooks, such as vwFindParts:
   the browser answers that name with the element wherever the page has set none. Other ids
   stay, since a link to a place in the file goes by them. */
var PURIFY = { FORBID_TAGS: ["style"] };
function notAHook(node, data) {
  if ((data.attrName === "id" || data.attrName === "name") && /^vw/i.test(data.attrValue)) data.keepAttr = false;
}

/* GitHub shows one of a light and a dark logo, by these endings; md.html hides the other. The
   pictures are then pointed beside the file, which app.js does for the HTML page too. */
function pointPicturesBeside(root) {
  root.querySelectorAll("img[src]").forEach(function (img) {
    var only = /#gh-(dark|light)-mode-only$/.exec(img.getAttribute("src"));
    if (only) img.setAttribute("data-vw-only", only[1]);
  });
  vwPointPicturesBeside(root);
}

/* A to-do item, which md.html draws with its checkbox in place of the bullet, as GitHub does (#89).
   marked puts the box first in the item, or first in its first paragraph when the list is loose. */
function markToDos(root) {
  root.querySelectorAll("li > input[type=checkbox]:first-child, li > p:first-child > input[type=checkbox]:first-child")
    .forEach(function (box) {
      if (!box.previousSibling) box.closest("li").classList.add("vw-todo");
    });
}

/* The text that decides the document's direction, up to VW_DIRECTION_SAMPLE characters of it.
   Code is left out, since it is mostly Latin whatever language surrounds it, and so is anything
   the author gave its own dir, as that part keeps its direction anyway. */
function proseText(root) {
  var walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), node, parts = [], length = 0;
  while (length < VW_DIRECTION_SAMPLE && (node = walk.nextNode())) {
    if (!node.parentElement.closest("[dir]")) {
      parts.push(node.data);
      length += node.data.length;
    }
  }
  return parts.join("").slice(0, VW_DIRECTION_SAMPLE);
}
