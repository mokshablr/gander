/*
 * Formulas in Markdown, written as GitHub, Obsidian and ChatGPT write them: $$...$$ and \[...\]
 * for a formula on its own line, $...$ and \(...\) within one, and a ```math block. marked only
 * marks each formula with its TeX as plain text, and KaTeX draws them after DOMPurify has run,
 * loaded only for a file that has one.
 */
var vwMath = (function () {
  /*
   * A formula on its own lines, which no blank line can be inside of. It ends at its first closing
   * mark, so that "$$a$$ and $$b$$" is two formulas in a line of text, not one from a to b.
   */
  var BLOCK = /^ {0,3}(?:\$\$((?:[^\n$]|\$(?!\$)|\n(?![ \t]*\n))+?)\$\$|\\\[((?:[^\n\\]|\\(?!\])|\n(?![ \t]*\n))+?)\\\])[ \t]*(?:\n+|$)/;
  var DISPLAY = /^\$\$((?:\\[\s\S]|[^\\$])+?)\$\$/;
  var PAREN = /^\\\(((?:\\[\s\S]|[^\\\n])+?)\\\)/;
  /*
   * Pandoc's rule, so that prices stay prices: no space just inside either $, and no digit just
   * after the closing one. "$5 and $10" is text. The tokenizer adds that no digit comes just
   * before the opening one, for prices written "5$, 6$", as much of Europe and Russia writes them.
   */
  var DOLLAR = /^\$(?![\s$])((?:\\[\s\S]|[^\\$\n])+?)\$(?!\d)/;
  /*
   * How far ahead a closing mark is looked for. Without a limit, a file of openers that never
   * close takes time that grows with the square of its length.
   */
  var LONGEST = 8000;

  /* The start of src, if a closing mark is in it */
  function closed(src, opener, closer) {
    var head = src.slice(0, LONGEST);
    return head.indexOf(closer, opener) < 0 ? null : head;
  }

  /* The formula on its own lines at the start of src, if one is there */
  function block(src) {
    var open = /^ {0,3}(\$\$|\\\[)/.exec(src);
    var head = open && closed(src, open[0].length, open[1] === "$$" ? "$$" : "\\]");
    var m = head && BLOCK.exec(head);
    // A closing mark at the end of a head cut short is followed by more of the line
    if (m && m[0].length === head.length && head.length < src.length && !/\n$/.test(m[0])) return null;
    return m;
  }

  /*
   * Lines that end a paragraph in marked, and a setext heading's text too: a heading, a fence, a
   * quote, a rule or a list item. Only those both stop, so that stopping here changes nothing.
   */
  var ENDS = / {0,3}(?:#{1,6}(?:\s|$)|`{3,}(?=[^`\n]*(?:\n|$))|~~~|>|(?:(?:-[\t ]*){3,}|(?:_[ \t]*){3,}|(?:\*[ \t]*){3,})(?:\n|$)|(?:[*+-]|1[.)]) [ \t]*[^ \t\n])/;
  var LINE = new RegExp("\\n[ \\t]*(?=\\n)|\\n(?=" + ENDS.source + ")|\\n {0,3}(\\$\\$|\\\\\\[)", "g");

  /*
   * Where the first line after the first of src starts a formula of its own, before the paragraph
   * ends anyway and within LONGEST, else -1. Only a real one, since marked ends the paragraph at
   * whatever this answers. Stopping where the paragraph ends keeps a file of short paragraphs with
   * no blank line between them from being read up to LONGEST ahead at every one. Once an opener
   * fails, later ones of its kind up to the closing mark it found are skipped, as they would end
   * at that mark too.
   */
  function nextBlock(src) {
    var head = src.slice(0, LONGEST);
    var failedTo = {};
    var line = new RegExp(LINE);
    var m;
    while ((m = line.exec(head))) {
      if (!m[1]) return -1;
      var open = m.index + m[0].length;
      if (open <= failedTo[m[1]]) continue;
      if (block(src.slice(m.index + 1))) return m.index + 1;
      var close = head.indexOf(m[1] === "$$" ? "$$" : "\\]", open);
      failedTo[m[1]] = close < 0 ? Infinity : close;
    }
    return -1;
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function mark(tex, display, block) {
    var tag = block ? "div" : "span";
    return "<" + tag + ' class="vw-math' + (display ? " vw-math-display" : "") + '">' +
      escapeHtml(tex.trim()) + "</" + tag + ">" + (block ? "\n" : "");
  }

  var extension = {
    extensions: [{
      name: "vwMathBlock",
      level: "block",
      // So that a formula on the lines just under a text line ends its paragraph
      start: function (src) {
        var i = nextBlock(src);
        return i >= 0 ? i : undefined;
      },
      tokenizer: function (src) {
        var m = block(src);
        if (m) return { type: "vwMathBlock", raw: m[0], tex: m[1] || m[2] };
      },
      renderer: function (token) { return mark(token.tex, true, true); }
    }, {
      name: "vwMathInline",
      level: "inline",
      // Past LONGEST it answers a place where nothing starts, which only splits the text there
      start: function (src) {
        var i = src.slice(0, LONGEST).search(/\$|\\\(/);
        return i >= 0 ? i : src.length > LONGEST ? LONGEST : undefined;
      },
      tokenizer: function (src, tokens) {
        var head = src.slice(0, 2) === "$$" ? closed(src, 2, "$$") : null;
        var m = head && DISPLAY.exec(head);
        if (m) return { type: "vwMathInline", raw: m[0], tex: m[1], display: true };
        head = src.slice(0, 2) === "\\(" ? closed(src, 2, "\\)") : null;
        m = head && PAREN.exec(head);
        if (m) return { type: "vwMathInline", raw: m[0], tex: m[1], display: false };
        var before = tokens.length ? tokens[tokens.length - 1].raw : "";
        m = /\d$/.test(before) ? null : DOLLAR.exec(src);
        if (m && !/\s$/.test(m[1])) return { type: "vwMathInline", raw: m[0], tex: m[1], display: false };
      },
      renderer: function (token) { return mark(token.tex, token.display, false); }
    }],
    /*
     * A setext heading's text ends where a formula starts. Without that bound marked looks for its
     * underline as far as the next blank line again after every formula, which grows with the
     * square of a file that has none.
     */
    tokenizer: {
      lheading: function (src) {
        var i = nextBlock(src);
        return i < 0 ? false : marked.Tokenizer.prototype.lheading.call(this, src.slice(0, i)) || undefined;
      }
    },
    renderer: {
      code: function (token) {
        return (token.lang || "").trim() === "math" ? mark(token.text, true, true) : false;
      }
    }
  };

  function load() {
    return new Promise(function (resolve, reject) {
      var left = 2;
      function one() { if (--left === 0) resolve(); }
      var css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = "lib/katex/katex.min.css";
      var js = document.createElement("script");
      js.src = "lib/katex/katex.min.js";
      css.onload = js.onload = one;
      css.onerror = js.onerror = reject;
      document.head.appendChild(css);
      document.head.appendChild(js);
    });
  }

  /*
   * Draws every formula under root. One KaTeX cannot read shows its TeX in red, and if KaTeX
   * itself fails to load, the TeX stays as text, as it read before formulas were drawn.
   */
  function draw(root) {
    var found = root.querySelectorAll(".vw-math");
    // Formulas read left to right in a document of any language, and stay out of the sample
    // that decides its direction.
    found.forEach(function (el) { el.dir = "ltr"; });
    if (!found.length) return Promise.resolve();
    return load().then(function () {
      found.forEach(function (el) {
        // KaTeX throws past throwOnError for a formula nested too deep for the stack, and that
        // one formula keeps its TeX as text rather than taking the whole file down with it
        try {
          katex.render(el.textContent, el, {
            displayMode: el.classList.contains("vw-math-display"),
            throwOnError: false,
            strict: "ignore",
            // A file could otherwise ask for a rule or space thousands of screens wide
            maxSize: 20,
            maxExpand: 1000
          });
        } catch (e) {}
      });
    }, function () {});
  }

  return { extension: extension, draw: draw };
})();
