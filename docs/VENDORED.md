# Vendored viewer libraries

Gander renders Office formats, Markdown and spreadsheets with open source
JavaScript libraries bundled under `app/src/main/assets/viewer/lib/`. They are
vendored (not fetched at runtime) because the app has no network access at all.

`scripts/fetch-viewer-libs.sh` re-downloads every file below from its upstream.

This table is the provenance record. The *shipped* notice is
`app/src/main/assets/licences.md`, reachable from the app's About dialog, and it
carries the full licence texts because Apache-2.0 §4(a) and the MIT and BSD
notice clauses require them to travel with the binary rather than sit in a repo.
Adding, dropping or upgrading a library here means editing that file in the same
commit.

| File | Project | Version | License | Upstream |
| --- | --- | --- | --- | --- |
| `pdf.min.mjs` | pdf.js (legacy build) | 6.5.438 | Apache-2.0 | https://github.com/mozilla/pdf.js |
| `pdf.worker.min.mjs` | pdf.js worker (legacy build) | 6.5.438 | Apache-2.0 | https://github.com/mozilla/pdf.js |
| `cmaps/` (169 files) | Adobe CMap resources, redistributed by pdf.js | 1990-2009, via pdf.js 6.5.438 | BSD-3-Clause | https://github.com/adobe-type-tools/cmap-resources |
| `wasm/openjpeg.wasm` | OpenJPEG, compiled and redistributed by pdf.js | via pdf.js 6.5.438 | BSD-2-Clause | https://github.com/uclouvain/openjpeg |
| `wasm/jbig2.wasm` | PDFium's JBIG2 decoder, compiled and redistributed by pdf.js | via pdf.js 6.5.438 | BSD-3-Clause and Apache-2.0 | https://pdfium.googlesource.com/pdfium/ |
| `wasm/LICENSE_*` (4 files) | licence texts for the two decoders above | via pdf.js 6.5.438 | see above | https://github.com/mozilla/pdf.js |
| `jszip3.min.js` | JSZip | 3.10.1 | MIT or GPL-3.0 dual | https://github.com/Stuk/jszip |
| `docx-preview.min.js` | docx-preview | 0.4.1 | Apache-2.0 | https://github.com/VolodymyrBaydalka/docxjs |
| `xlsx.full.min.js` | SheetJS Community Edition | 0.20.3 | Apache-2.0 | https://git.sheetjs.com/sheetjs/sheetjs |
| `marked.umd.js` | marked | 18.1.1 | MIT | https://github.com/markedjs/marked |
| `purify.min.js` | DOMPurify | 3.4.17 | Apache-2.0 or MPL-2.0 dual | https://github.com/cure53/DOMPurify |
| `katex/katex.min.js`, `katex/katex.min.css` | KaTeX | 0.19.1 | MIT | https://github.com/KaTeX/KaTeX |
| `katex/fonts/` (12 of 20 files) | KaTeX fonts | 0.19.1 | SIL OFL 1.1 | https://github.com/KaTeX/katex-fonts |
| `pptx/pptxjs.js` | PPTXjs | 1.21.1, with twenty-one changes (below) | MIT | https://github.com/meshesha/PPTXjs |
| `pptx/presets.js` | Apache POI (its copy of ECMA-376's preset shapes, packed by `scripts/make-pptx-presets.py`) | 6.0.1 | Apache-2.0 | https://github.com/apache/poi |
| `pptx/filereader.js` | FileReader.js (PPTXjs bundle) | 0.99 | MIT | https://github.com/meshesha/PPTXjs |
| `pptx/jquery.min.js` | jQuery | 1.11.3 | MIT | https://github.com/jquery/jquery |
| `pptx/jszip2.min.js` | JSZip 2 (PPTXjs bundle) | 2.4.0 | MIT or GPL-3.0 dual | https://github.com/meshesha/PPTXjs |
| `pptx/d3.min.js` | D3 | 3.5.10 | BSD-3-Clause | https://github.com/d3/d3 |
| `pptx/nv.d3.min.js` | NVD3 | 1.8.1-dev | Apache-2.0 | https://github.com/novus/nvd3 |
| `pptx/pptxjs.css`, `pptx/nv.d3.min.css` | PPTXjs / NVD3 styles | see above | see above | see above |
| `emf/browser.mjs`, `emf/browser-chunks/chunk-6M4YGIQZ.mjs`, `emf/browser-chunks/chunk-AKFBI6HO.mjs`, `emf/browser-chunks/chunk-B73K37N6.mjs`, `emf/browser-chunks/chunk-DOQZZ5LA.mjs`, `emf/browser-chunks/chunk-GB3YMP7Z.mjs`, `emf/browser-chunks/chunk-PO4H7QFT.mjs`, `emf/browser-chunks/chunk-VQRM3TC4.mjs`, `emf/browser-chunks/chunk-VSFHXEGM.mjs`, `emf/browser-chunks/svg-context-MQL34HRH.mjs`, `emf/browser-chunks/png-encoder-J4262WS7.mjs` | emf-converter (browser build, 11 of its 27 files) | 5.0.16 | Apache-2.0 | https://github.com/ChristopherVR/emf-converter |
| `emf/LICENSE`, `emf/THIRD_PARTY_NOTICES` | emf-converter's licence and its bundled decoders' notices | 5.0.16 | see above | see above |

## The CMap tables

`cmaps/` is 1.2 MB of Adobe's predefined CMap tables, which pdf.js loads from
the assets on demand. They are not optional decoration: a PDF that uses a CJK
font without embedding it carries no glyph mapping of its own and names an
encoding like `UniGB-UCS2-H` instead, and without the matching table pdf.js
cannot resolve its character codes.

What makes it worth the weight is how it fails. There is no error, no exception
and no fallback boxes; the text is dropped from the canvas and the text layer
both, so the page renders looking finished while whole paragraphs are missing.
That was issue #21, reported against 1.13 as "all Chinese text is missing".

Keep them on the same version as the build above. Dropping the directory to
save space, or trimming it to the encodings that look current, re-opens the bug
silently for whatever was trimmed.

## The wasm image decoders

`wasm/` holds the two image decoders pdf.js keeps in WebAssembly rather than in
its bundle. Since pdf.js 4 the JPEG 2000 decoder (`openjpeg.wasm`, 221 KB) and
the JBIG2 one (`jbig2.wasm`, 104 KB) are fetched by the worker at the moment it
meets an image that needs one, and the `wasmUrl` option in `pdf.mjs` is the
only way to say where they are.

They fail exactly the way the CMaps do. The worker warns to the console, returns
nothing, and the image is left out of the page: no error, no placeholder, and no
gap that looks like anything other than the document's own layout. That was
issue #24, reported against 1.15 as "some PDFs not showing images", where the
sample was a book whose 190 images were 186 JPEG 2000.

The pure-JS fallbacks upstream ships beside them are deliberately not vendored.
They are the expensive route, not the cheap one: `openjpeg_nowasm_fallback.js`
alone is 452 KB, larger than both binaries together.

`qcms_bg.wasm`, which pdf.js uses for ICCBased colour spaces, is deliberately
**not** here. It is gated on pdf.js's `useWorkerFetch`, which also requires
`standardFontDataUrl` to be set, and neither is wired up; shipping the binary
alone would add weight that nothing could reach. Wiring up ICC is its own job.

**The licences.** Neither binary is copyleft. `openjpeg.wasm` is BSD-2-Clause
(UCLouvain and contributors). `jbig2.wasm` is built from **PDFium's** decoder,
not from Artifex's jbig2dec as the name suggests, and `LICENSE_JBIG2` carries
PDFium's BSD-3-Clause notice followed by the Apache-2.0 text. Mozilla's own
wrapper notices are the two `LICENSE_PDFJS_*` files. All four are attribution
licences whose notices have to travel with the binaries, which is why they are
fetched into `wasm/` beside them and repeated in
`app/src/main/assets/licences.md`.

## The Word and Markdown floors

`docx.html` and `md.html` show the same card as `pdf.html` when the WebView is too
old for the library that draws them: below Chromium 80 for docx-preview and 93 for
marked, which are `DOCX_PREVIEW_MIN_CHROMIUM_MAJOR` and `MARKED_MIN_CHROMIUM_MAJOR`
in `app/src/main/java/com/arjun/gander/WebViewFloor.kt`. Until issue #31 they had no
floor, and on WebView 64 a .docx said "docx is not defined" and a .md "marked is not
defined".

Neither library publishes a minimum, so both numbers are measurements, and a
measurement is of one file. `VendoredLibsTest` pins the SHA-256 of every file the
two pages load, JSZip, DOMPurify and KaTeX included, and fails when a refetch changes one,
which the newest-in-the-major fetches of marked and DOMPurify make likely. Measure
the new file before updating its fingerprint:

    node scripts/js-floor.mjs app/src/main/assets/viewer/lib/marked.umd.js

It lists every construct newer than ES2015 with the Chromium that shipped it, which
is exact, and the newer runtime names the file mentions, which are only candidates:
a name in the file is not a call every document makes. marked's `Object.hasOwn` is
one that counts: its check for a reference link runs on any text with a bracket in it,
as plain as "see [1]", which is why its floor is 93 rather than the 84 its syntax
alone would give. JSZip
and DOMPurify parse as ES2015 and reach for newer names only behind `typeof` checks,
so neither sets a floor today, and KaTeX parses from Chromium 51.

## KaTeX

KaTeX draws the formulas in a Markdown file (issue #83). `md-math.js` loads it only for a file
that has one, so other Markdown pays nothing for it at runtime.

Twelve of its twenty fonts ship: Main, Math, AMS, Caligraphic and the four Size fonts, which
cover common notation, the stretched brackets and the roots. Fraktur, script, sans-serif and
typewriter letters (`\mathfrak`, `\mathscr`, `\mathsf`, `\mathtt`) fall back to the page's
own font. Shipping the other eight costs 124 KB more.

The fonts are under the SIL OFL 1.1, as each file's own licence field says, although the
katex-fonts repository's LICENSE file is MIT. They derive from the MathJax fonts, so
`licences.md` follows the files and carries the OFL.

Temml, which hands TeX to the WebView's own MathML, was measured and not taken. Android ships
no font with an OpenType MATH table, so brackets don't stretch and scripts sit wrong without
one, and a math font subset to cover common notation is 240 KB, as much as KaTeX's fonts. It
also needs Chromium 109, where KaTeX parses from 51.

## Before upgrading docx-preview

docx-preview stays as upstream ships it, so `docx.js`, `docx-pages.js` and `docx-lines.js`
change it from outside, through the `h` option, which it calls as the renderer's own method.
From there they replace fourteen renderer methods by name: `renderRun` (subscript runs drawn
twice, docxjs#233, and the page-number fields), `splitBySection`, `groupByPageBreaks`,
`createPageElement`, `renderHeaderFooter`, `renderParagraph` and `renderTableRow` (Word's own
pages, issue #47), `renderText` and `createSectionContent` (measured pages, issue #55),
`refreshTabStops` (tabs lined up when Gander says, not on docx-preview's timer, with the page
laid out once for each tab a paragraph holds rather than once a tab, and again, a tab at a
time, for the paragraphs a float moved), `renderFootnoteReference`
and `renderNotes` (footnotes numbered through the document, each listed once), `styleToString`
(lines as Word sets them), and `renderTableCell` (a cell whose text direction is `lrTb`, Word's
plain left-to-right text, drawn on its side). They call two more as they are: `findStyle`, for
a paragraph's style and the styles it is `basedOn`, and `isPageBreakSection`, for whether a
continuous section still starts a page. `docx.js` also replaces one method of the parsed
document, `loadDocumentImage`, to draw Windows metafiles (#100), and calls `getPathById`,
`documentPart` and `_package.load` inside it; and it relies on docx-preview reading a VML
picture only inside a `w:pict`, which is why it turns each `w:object` into one before parsing.
The names survive minification. Check that each still exists in a new file, with the same
arguments, before upgrading; `test_docx.py` fails if the metafile drawing stops working.

Then read upstream's changes method by method. `splitBySection`, `groupByPageBreaks` and
`refreshTabStops` are replaced whole and never call upstream's, so a fix inside them never
reaches Gander: 0.4.1's fix for a paragraph's own "page break before" was one, and
`splitPieces` in `docx-pages.js` already did the same. The other eleven call upstream's, so a
fix inside them does reach Gander: 0.4.1's fix in `renderHeaderFooter`, which draws an even
page's own header only when the file asks for different odd and even pages, was one.

The tab pass is upstream's, copied. `vwTabPlan` and `vwSetTab` in `docx-pages.js` are its
`updateTabStop` (minified to `We`), cut where it stops reading and starts writing, and
`vwPointsPerPixel` is the probe its pass measures points with, so a change upstream makes to
how a tab is lined up has to be copied by hand. The copy makes one change: a right or centred
tab with nothing drawn after it, as at the end of a contents line, is placed from its own end
and never narrower than nothing, where upstream read the empty range after it as a box at the
page's left edge and drew the tab past its line. The copy also reads in a different order:
upstream reads each tab after every tab before it is set, where `vwLineUpTabs` reads one tab
of every paragraph before any moves, so where the page holds a float, beside which a paragraph's
growth moves the lines below it, it reads the page once more after its rounds and lines up the
paragraphs the float moved one at a time, as upstream reads them. The replacement reads the renderer's `currentTabs`,
each with its `span` and its paragraph's `stops`, each stop's `position`, `leader` and `style`,
and `defaultTabSize`, and finds what upstream floats by the inline `float` it sets on an
anchored drawing, a drop cap and a floating table. `test_docx_pages.py` fails if the copy and
upstream's pass line up a file's other tabs differently, beside a float too.

Two of them lean on how upstream's work inside. `renderNotes(ids, map)` lists the notes of
`ids` that `map` holds, in that order, returns the list for its caller to add, and is told
footnotes from endnotes by `map` being the renderer's `footnoteMap`. And `vwPages.pageRoom`
calls `createPageElement` and `renderHeaderFooter` itself, with the renderer's `className`,
to draw a page out of sight and measure the room it leaves.

`docx-lines.js` also rewrites the style objects `h` receives for `p` and `span`, so it reads
the three forms `parseSpacing` writes for `line-height`: a bare number for "auto",
`calc(100% + <length>)` for "atLeast" and a length for "exact". It reads the theme's fonts
from the `--docx-<name>-font` properties `renderTheme` writes, the paragraph mark's
`runProps.fontSize`, and the class `processStyleName` gives a style, `docx_` and its id.
`docx.js` draws through `parseAsync` and `renderDocument`, the two halves of `renderAsync`,
with `keepOrigin` set, so that `docx-lines.js` reads `contextualSpacing` from the styles
part's `_xmlDocument` rather than parsing `styles.xml` again, then clears every part's in
`document.parts`. `test_docx_lines.py` fails if any of these change shape.

They also read the shapes of the parsed document: a break whose `break` is
`"lastRenderedPageBreak"`, a run's `fieldRun` with `complexField` (by `charType`) and
`instruction` children, a paragraph's `sectionProps`, `styleName`, `pageBreakBefore`,
`keepNext` and `keepLines`, a style's `paragraphProps` and `basedOn`, a section's `type`,
`headerRefs` and `footerRefs` (each by its `type`), `pageNumber.start`, `pageNumber.format`
and `columns.numberOfColumns`, a row's `isHeader`, which is null for Word's
`<w:tblHeader/>`, and the page count Word saved, `document.extendedPropsPart.props.pages`.
For measured pages, `vwNumberModel` walks `documentPart.body` by each node's `type` and
`children`, and `vwAddTurns` writes runs holding that break into the parsed document before
it is drawn again, so docx-preview has to draw nodes it did not parse. The rest of a
paragraph a page cuts in two gets a `className`, which docx-preview draws as its class.
`test_docx_pages.py` fails if the pages stop splitting or numbering, or if a file that does
not ask for different odd and even pages shows its even-page header. Once upstream releases
the fix for #233 (PR #234), `drawRunsOnce` can go.

Print leans on how docx-preview lays out a page. `renderHeaderFooter` sets the footer in
the bottom margin with a negative `margin-bottom`, `calc(<footer> - <bottom>)` from the
section's `pageMargins`, and docx-preview's own stylesheet makes each page a flex column
whose `article` has `margin-bottom: auto`, which holds the footer at the foot of the page.
`vwPrintFooters` in `docx.js` reads that margin to give the page, in print, the part of its
bottom margin the footer reaches into. `test_print.py` fails if a Word page with a footer
prints on two sheets, or if its footer moves in print.

`test_docx.py` fails if a cell set `lrTb` is drawn vertical, or a cell set `tbRl` or `btLr`
is not. `drawLrTbAcross` can go once a release reads `lrTb` as horizontal text; 0.4.1,
which is upstream's c533f38 (21 September 2026), still reads it as vertical.

## emf-converter

emf-converter draws the Windows metafiles, WMF and EMF, that no browser draws (#100): diagrams
pasted from older programs, charts from MSGraph and formulas from Office's old equation editor,
all common in older decks and documents. `metafile.js` loads it the first time a page meets
one. `pptx.js` puts each such picture back drawn as SVG; `docx.js` draws one where docx-preview
fetches it (`vwWordMetafiles`), and turns each `w:object`, such as an old equation, into the
`w:pict` docx-preview reads (`vwWordObjectsAsPictures`); `prose-draw.js` draws one in a `.doc`,
`.odt` or `.rtf`, inflating the deflated ones Word 97 keeps (`vwProseMetafile`); and `xlsx.js`
draws one where a sheet anchors it (`vwSheetMetafile`).

It was chosen on 15 December 2026 against the other renderers in JavaScript, each run on the
36 metafiles in Apache POI's test decks and compared with LibreOffice 25.2's drawing of each.
It came within 0.8 of LibreOffice's picture on 18, wmf-emf-renderer 0.2.1 on 9 and rtf.js's
WMFJS and EMFJS 3.0.9 on 6. wmf-emf-renderer drew a file's own pictures as grey squares, and
rtf.js cut text short and has had no release since 2022. emf-renderer 0.1.0 reads no WMF, and
@s8fy/emf2svg is not open source. Java's wmf2svg was not tried.

Only the browser build and the parts it loads for every metafile ship, 210 KB under gzip of
the build's 730. Every one of the 36 loaded the same nine parts besides the build itself and
none of the rest, which it loads for some pictures only: a CMYK JPEG, a WebP, a TIFF, a Korean font name, a font passed
to it, or EMF+ colour curves. A picture that asks for a part left out fails, and keeps its box.
The PNG encoder ships too, 124 bytes that hand on a part already there, for an EMF+ picture
drawn with an effect.
The parts' names carry a hash that changes with each release, so upgrading means running a
deck of metafiles again and listing what it asks for, before changing the list in
`fetch-viewer-libs.sh`.

It parses from Chromium 80, by `scripts/js-floor.mjs`. `metafile.js` loads it with `import()`
from a module of its own, `metafile.mjs`, added only on an engine that has `import()`, so that
an older engine's parser never reaches `window.onerror`, where its complaint would put the
error card up over the deck. Below 80 the import fails, and the pictures keep their boxes.
`test_pptx.py` checks both.

## PPTXjs's twenty-one changes

`pptx/pptxjs.js` is upstream's 1.21.1 with twenty-one changes, all but the cuts the fourteenth
and the twentieth describe in `scripts/pptxjs.patch`, which `fetch-viewer-libs.sh` applies after each fetch,
stopping if upstream's file has moved under it. Everything else is still put right from outside,
in `pptx.js`, as the package opens.

The first is two catches added for issue #48, each marked `Gander, #48`. One is in
`processNodesInSlide`, which every shape comes through, a group's members and a layout's or
master's included; the other is around each chart nv.d3 draws once the slides are built. A
shape or chart PPTXjs throws on is left out and the rest of the deck drawn, where the throw
put the error card up in place of every slide, and `window.vwLeftOut` lists what was left
out. The first catch keeps the shape's place as an empty block marked with what it was
(`missingPlace`), and the second marks the chart's own box, so that `pptx.js` can put a box
there saying what is missing. `test_pptx.py` fails if either catch goes, or either mark.

The second, marked `Gander:`, is `base64ArrayBuffer`, which writes each picture out as the
text of a data: URL. Upstream added four characters at a time, so each picture became a chain
of short strings, and PPTXjs holds every slide's pictures before it draws any. A deck of
photos then needed many times its pictures' size in memory, and the viewer crashed on phones
with little of it. Gander's version hands the bytes to `btoa` in 32 KB pieces and returns the
same text. `test_pptx.py` checks that text against Python's base64, and opens a deck of
photos under a small JavaScript heap.

The third, marked `Gander, #86`, is in how pies are drawn. Upstream drew no doughnut chart, and
named a pie's slices by their numbers in nv.d3's own colours. A doughnut now goes to nv.d3's
pie with its hole, and both are named by their categories. `vwSlices` gives each slice the
fill the deck gives it, else the theme's accents in turn as Office does, and the labels the
chart asks for: percentages, values, names or none.
`test_pptx.py` checks names, fills, holes and labels on `slices.pptx`.

The fourth, marked `Gander:`, is in `genTextBody`. PPTXjs gathers a paragraph's runs and then
its fields, such as a slide number, and put them back in the paragraph's order only when the
paragraph had a line break, so a field came after the words that follow it: "Page 1 of 2" was
drawn "Page  of 21". The runs and fields are now always put in order. `test_pptx.py` checks
`slide-numbers.pptx`.

The fifth, marked `Gander:`, is in `getFontType`. A run's font name goes into a quoted
`style` attribute as the deck gives it, so a crafted name could close the attribute and add
markup or styles of its own. The name now keeps only letters, digits, spaces, dots and
dashes. `test_pptx.py` opens a deck whose font name tries it.

The sixth, marked `Gander, #100`, is in `processGraphicFrameNode`. An embedded object, such as a
formula or a chart pasted from Excel, comes with a picture of itself to show. PowerPoint 2010
and later put that picture in the slide, where PPTXjs draws it, but PowerPoint 2007 put it only
in the slide's VML drawing, where PPTXjs never looked, so such an object was drawn as nothing
at all, with no box either. `vmlObjectPicture` follows the object's `spid` to its shape in the
drawing and the shape's `o:relid` to the picture, and places that where the object is. An
object whose picture cannot be found that way gets the box `missingPlace` gives. Apache POI's
deck `aascu.org_workarea_downloadasset.aspx_id=5864.pptx` shows a chart on its tenth slide this
way. `test_pptx.py` checks `metafiles.pptx`.

The seventh, also marked `Gander, #100`, is a picture's brightness and contrast (`a:lum`),
which upstream left out: `pictureLum` and `pictureLumFilter`, used by `getSvgImagePattern` for
a shape filled with a picture and by `processPicNode` for a picture of its own. Formulas saved
as pictures are often white on a clear ground, which PowerPoint draws black by taking the
brightness to -100%, so they came out white on a white slide: 54 text boxes in the deck of #100.
Each channel goes through one straight line in an SVG filter, Office's own sum as LibreOffice
found it and draws it (`Bitmap::Adjust` with `msoBrightness`, `vcl/source/bitmap/bitmap.cxx`):
half the brightness added before contrast steepens or flattens the channel about its middle,
half after, and only the end held to black and white. That makes -100% black whatever the
picture, keeps Washout (+70% with -70% contrast) pale but visible, and gives slide 53 of the
deck, a scan at -12% and +72%, the white ground LibreOffice gives it. LibreOffice itself leaves
`a:lum` on a shape's fill out, and draws Washout as its own watermark mode. A picture of its
own takes the filter through CSS `filter: url()`, the filter kept beside it in an SVG of no
size. A fill with a duotone keeps upstream's duotone alone. `test_pptx.py` checks the third
slide of `metafiles.pptx`.

The eighth, also marked `Gander, #100`, is a picture's crop (`a:srcRect`), which upstream left
out, so a cropped picture was drawn whole and squeezed into its frame: in the deck of #100,
slide 63 showed one table twice, and slides 14, 15 and 62 the parts cut off. For a picture of
its own, `picCropStyle` draws it as much larger than its frame as the crop takes off, moved so
the part kept fills the frame, and its block clips the rest; a side below 0 leaves a margin, as
in PowerPoint. For a shape filled with a picture, `getSvgImagePattern` does the same inside the
pattern's tile. Those four slides match LibreOffice 25.2's. `test_pptx.py` checks the fourth
slide of `metafiles.pptx`.

The ninth, also marked `Gander, #100`, is in `processGroupSpNode`. A group's members are placed
in the group's own units (`a:chOff`, `a:chExt`), which PowerPoint maps onto the group's place
(`a:off`, `a:ext`). Upstream took the two as the same, so a moved or resized group's members
were drawn unmoved and unscaled. Decks from PowerPoint 97 keep a master's lines in groups of
units hundreds of times smaller than the slide's, which came out a fraction of a pixel long.
`groupInParentSpace` takes each member's place and size into the parent's units before the
group is drawn, and makes the group's own units those, so upstream's code is right as it is;
text and line widths keep their sizes, as in PowerPoint. An equation's picture, in an
`mc:AlternateContent`'s fallback, and an embedded object's, inside its frame, are members too.
Upstream also outlined every group in
red, a mark from its own testing: a dot in the corner of most slides with a group, and around
every slide of the deck of #100, whose master groups are resized. The outline is gone.
`test_pptx.py` checks the fifth slide of `metafiles.pptx`.

The tenth, marked `Gander:`, is in `genChart` and `processSingleMsg`. Upstream read a bar
chart's series and nothing else of it, so every bar chart was drawn as columns side by side:
bars running across came out standing up, stacked bars side by side, and each had nv.d3's own
switch between side by side and stacked over it, which no deck has. The chart's `c:barDir` and
`c:grouping` now choose nv.d3's chart across or up, stacked or not. `vwWhole` gives every
series a point for each category, 0 where a cell is empty or `#N/A`, which nv.d3 needs to stack
them and keeps the categories in order. `vwShares` turns each value of a chart stacked to 100%
into its share of its category's total of absolute values, so 3 and -1 are 75% and -25%. Bars
across list their first category at the foot, as PowerPoint does, unless the category axis, or
the date axis of a deck of dates, is reversed, and their left margin is the widest category
name where nv.d3 leaves 60 px, but no more than half the chart; a name still too long for the room
left is cut short with an ellipsis, so a narrow chart keeps its bars. Within a category, nv.d3
still lists the series from the top. `vwChartName`, in `extractChartData`, turns the XML's
entities back into text in the categories and series of every chart, the third change's pies
among them. nv.d3 writes those names as HTML into the box a tapped point opens, so
`processSingleMsg` escapes them there. `test_pptx.py` checks `bars.pptx`.

The eleventh, marked `Gander:`, is also in `genChart` and `processSingleMsg`, for combo charts:
columns with a line or an area, as PowerPoint makes them, which keep a group for each in one plot.
Upstream drew only the last group it read, so the columns went and the line was left. The columns
are now drawn as the tenth change draws them, and `vwLinesOverColumns` draws each line and area
with them on the bar chart's own scales, each point at the middle of its category. nv.d3's own
chart of bars and lines was not used: it puts the bars on a scale of their own, so its lines and
category names missed the bars. A line on the columns' axis stretches that axis to take it in, and
a line whose group names other axes gets an axis of its own on the other side, unless the deck
hides it. Areas go behind the columns and lines over them, as Office draws them; a group the deck
stacks is stacked, and one stacked to 100% on the columns' axis is stacked as it is, as LibreOffice
draws it. A blank cell leaves a gap, is 0 or is passed over, as the chart's `dispBlanksAs` says, and
a line runs on across an `#N/A`, as Office draws one, unless the chart's `dispNaAsBlank` asks for
it to be drawn as a blank. Of two groups of columns, one on each axis, the first is drawn, where
upstream read neither and said the chart had no data. nv.d3's legend is drawn in place of its own,
which made room for the columns' names alone: it names the lines and areas after the columns, a tap
there hides one and takes it off its axis, and the columns all come back when the last would go. A
tapped point of a line opens a box with its name and value, escaped as the tenth change escapes
them. The lines are drawn again straight after nv.d3 draws the columns again, on a resize or a tap,
and again when its animation ends. Bars across with a line are drawn as before, as only the last
group, since PowerPoint does not make that combination. `test_pptx.py` checks `combos.pptx`.

The twelfth, marked `Gander:`, is in `getContentTypes` and `processPPTX`. Upstream put the
slides in the order of the numbers in their files' names, which can stay as they were when a
slide is moved, so a rearranged deck could be drawn in its old order. `slidesInOrder` takes the order
from the deck's own list, `p:sldIdLst` in `ppt/presentation.xml`, by way of its relationships.
A slide the list leaves out is not drawn. Where there is no list, or it names a slide that
cannot be found, every slide is drawn in upstream's order. `test_pptx.py` checks
`deck.pptx` with its list changed.

The thirteenth, marked `Gander:`, is in `genSpanElement`. Upstream drew a slide number as the text
saved with its field, which is an old number once slides are moved: in one deck slide 9 said 19.
It is now the slide's place in the deck, counted from `firstSlideNum` in `ppt/presentation.xml`,
as PowerPoint draws it. `test_pptx.py` checks `slide-numbers.pptx` with its slides moved.

The fourteenth, marked `Gander:`, is in `genShape`: every preset shape is drawn from the format's
own definition of it. Upstream drew each from code of its own, 6,700 lines in one `switch`, which
left 13 of the 187 out, drew the curved connectors and two of the bent ones as straight lines and
another turned half round, and bent or stretched some 20 more, such as a triangle whose tip had
been moved. `vwPresetSvg`, in Gander's `pptx-shapes.js`, works the definitions in
`pptx/presets.js` out instead: guides, which are sums over the shape's size and its adjustments,
and paths through them. It draws the heads of lines too, all five kinds, where upstream drew one
and let it run past the line's end. `fetch-viewer-libs.sh` takes the `switch` and the four
functions only it used out of upstream's file with `sed`, by their first and last lines, before
it applies the patch, which would otherwise carry every line of them. LibreOffice 25.2's drawing
matches within 6% on all 177 presets python-pptx knows, upright and turned. It is no reference
for `bentConnector2`, `bentConnector4`, `curvedConnector2` and `curvedConnector4`, some of which
it turns or draws as the three-part kind. `test_pptx_shapes.py`
checks outlines, connectors and heads, and `test_pptx.py` where a wide shape's round and snipped
corners leave its edges.

The fifteenth, marked `Gander:`, is in `processSpNode` and `processNodesInSlide`. Upstream drew
the text of a layout's or master's own shape only if the shape was marked `userDrawn`, which
some programs leave out, so a footer typed into a layout was missing. Any such text is now
drawn, unless it is a placeholder's prompt or the slide hides its design's shapes with
`showMasterSp`. Upstream still draws those shapes themselves on such a slide. A shape or group
the layout or master itself hides, with `hidden`, is left out whole, where upstream drew it.
`test_pptx.py` checks each.

The sixteenth, marked `Gander:`, is in `getTableCellParams`. Upstream drew a table cell's picture
at its full size from the cell's top left corner, whatever its `a:fillRect` or `a:srcRect` said.
PowerPoint saves a table with formulas a second time, for programs that cannot draw them, with
one picture of the whole table in the formulas' cells, each placed to show its own part, so
every such cell showed the table's first words. `cellPicturePlace` gives the picture its size
and place in the cell. A tiled picture is drawn as before. `test_pptx.py` checks both.

The seventeenth, marked `Gander:`, is where text goes, in `genShape`, `genTextBody` and
`getTableCellParams`. Upstream gave text the whole of its shape's box, to the edges. It now keeps
the margins of the box (`lIns` and its kin, or a tenth of an inch at the sides and half that
above and below), which a placeholder takes from its layout or master, and the part of the shape
the format gives to text: a diamond's middle half, an oval's inscribed box. Text set to run up or
down (`vert`) does, text in a shape turned over by `flipV` is upside down as PowerPoint has it,
and SmartArt's text goes in the place the diagram gives it (`txXfrm`). A table cell has its
margins, its text at the top unless its `anchor` says otherwise, and its own `vert`.
`vwTextPlace` and `vwCellPlace` in `pptx-shapes.js` work these out, and `pptx.html` styles the
text set down the page. Text without a bullet fills the room it is drawn in, as a table can be
drawn wider than its columns add up to, and a word too long for its line by up to 15%, or 20
pixels, runs on whole, since a phone's fonts can be wider than the deck's. `test_pptx_shapes.py` checks each.

The eighteenth, marked `Gander:`, is what hid things on a slide. `getBorder` gave the one word
`hidden` for a shape with no line, which ran into the fill written after it in the same `style`,
and the browser threw both away. A placeholder that names its place but not its outline is drawn
that way, and PowerPoint saves a body with formulas as such a placeholder filled with a picture of
itself, so those slides were blank under their titles. The picture is now placed by
`cellPicturePlace`, as a cell's is, and a bullet beside words that are all hidden is left out. A
box with no fill took the slide's own colour and covered whatever lay behind it; it is now
see-through. A shape's picture fill is stretched to its `a:fillRect`, in `getSvgImagePattern`.
A placeholder with no type takes
what its layout leaves out from the master's body, in `processSpNode`, not from whatever the master
gives the same number: a second column was centred as the master's date is. A shape with
`useBgFill`, which PowerPoint's Designer lays over whole slides, is filled with the slide's
background in `getShapeFill`: it was painted in its style's accent, and only the boxes' old ground
kept the words on it readable. `test_pptx_shapes.py` checks each.

The nineteenth, marked `Gander:`, is in `genTable` and `getTableCellParams`. Upstream painted a
table style's fills on the table and its rows, where they showed through a cell that says it has
no fill, or has a picture with clear parts. In a table with such a cell the fills now go on the
other cells alone. `test_pptx_shapes.py` checks one.

The twentieth, marked `Gander:`, is the room between lines and paragraphs, in `genTextBody`.
Upstream set lines as close as their type is tall, turned a line spacing into padding around the
paragraph, and read no spacing given as a share. `vwParagraphSpacing`, in `pptx-shapes.js`, gives
each paragraph a line of 1.2 times its type, by the deck's own spacing, and the room before and
after it, from the paragraph, its shape, its layout or its master. A text's first paragraph has no
room before it, as PowerPoint draws it; LibreOffice gives a placeholder's some. Where text is
meant to fit its box and is too tall, `linesCloseUp`, in `pptx.js`, draws its lines in. `getVerticalMargins`, which
nothing calls any more, is cut out with `sed` as the shapes are. `test_pptx_shapes.py` checks it.

The twenty-first, marked `Gander:`, is in `getBgGradientFill`: a background whose colours go out in
circles is drawn so, where it was drawn from side to side. `test_pptx_shapes.py` checks where its
middle is.

Upstream's `js/dingbat.js` is not shipped. PPTXjs looks a Wingdings 2 or 3 bullet up in its
global `dingbat_unicode` and throws when there is none, and many of the characters upstream's
table gives are ones a phone has no glyph for. `pptx.js` makes that table from
`symbol-fonts.js` instead, and since it rewrites such bullets as the package opens, only a
part DOMParser cannot read still reaches it.

The file keeps upstream's Windows line endings, and so does the patch. A script that writes
it back with Unix ones, as Python's text mode does, leaves git showing every line changed.

## Before upgrading pdf.js

`pdf.html` is the only viewer loaded as an ES module, and a module the WebView
cannot parse never runs, so the page has no way to report the problem from inside
itself. That makes the Chromium floor a fact to check rather than a preference.

- The legacy build of 6.5.438 supports **Chromium 125 and newer**: pdf.js 6.0
  set that floor in PR 21152, the same number the FAQ gave for 5.7.284. That
  number is `PDFJS_MIN_CHROMIUM_MAJOR` in
  `app/src/main/java/com/arjun/gander/WebViewFloor.kt`, compared against the
  WebView actually in use. Below it, `pdfRoute` in the same file sends a PDF to
  the simple view, drawn by Android's own `PdfRenderer` in an isolated process,
  where the WebView can't be updated. Elsewhere `pdf.html` shows a card explaining
  that Android System WebView needs updating, with a button for the simple view
  from Android 9, instead of loading the renderer.
- **Every viewer page runs under the Content Security Policy in `ViewerPolicy.kt`.**
  It allows no eval and no fetch off the page's own host, and allows WebAssembly,
  which the worker compiles for its JPEG 2000 and JBIG2 decoders and for every
  PostScript function a PDF carries. A new version that needs anything else is
  refused quietly: the browser reports it and the page carries on without it. The
  viewer tests fail on any such report from a page, but the worker takes its policy
  from the header ViewerActivity sends, which the test server does not, so only the
  device tests see what the worker is refused.
- **Chromium 138 is the ceiling on Android 8.0, 8.1 and 9.0.** Chromium 139
  requires Android 10, so those releases will never receive a newer WebView, and
  minSdk here is 26. A pdf.js version needing more than 138 therefore does not
  degrade on API 26 to 28, it ends pdf.js there: Android 9 would be left with the
  simple view, and Android 8, which has none, with no PDFs at all. Check the new
  version's floor first: if it is above 138, this is a decision about those phones,
  not a version bump, and `pdfRoute` would have to treat them as locked.

- **The text layer CSS in `pdf.html` is a contract, and it fails silently.** pdf.js
  writes only `left`, `top`, `font-family` and three custom properties on each span:
  `--font-height`, `--scale-x` and `--rotate`. It never writes `font-size` or
  `transform`; the stylesheet has to turn those properties into both, and the scale
  hook in 6.5.438 is `--total-scale-factor` (the older `--scale-factor` is not read).
  Get any of it wrong and nothing throws and nothing looks broken, because the text is
  transparent and the picture underneath is still correct. It shows up only as a
  selection covering the wrong words or a search highlight stopping short of the word
  it found. The upstream rules are in `web/pdf_viewer.css` of the same version; diff
  the `.textLayer` block against the one in `pdf.html` on any upgrade.

- **The text layer's font is a second contract, and it fails the same silent way.**
  `pdf.mjs` rewrites `textContent.styles[key].fontFamily` to the PDF's own embedded
  face as the chunks stream past, so pdf.js measures each run in the typeface the page
  was set in rather than in a generic. Without it, `--scale-x` corrects a run's total
  width and leaves every character position inside it wrong, which is a search
  highlight landing short. Five things about 6.5.438 make it work, and none is
  documented API:
  - `textContent.styles` is keyed by `font.loadedName`, and `item.fontName` is that
    same key, so the mapping is direct rather than a lookup.
  - Embedded faces are registered as `new FontFace(font.loadedName, font.data, {})`,
    awaited inside `page.render()`. `pdf.mjs` builds the text layer only after the
    canvas render resolves, which is what makes the face present.
  - The name spaces are disjoint: embedded fonts are `g_d<n>_f<n>`, substituted system
    fonts `g_d<n>_s<n>`, failures `g_font_error`. That is what makes the
    `document.fonts` test exact rather than a guess, and what keeps a non-embedded
    document behaving as it did before.
  - `adjustMapping()` remaps every glyph into a Private Use Area for the canvas, but
    also carries a `toUnicodeExtraMap` that `createCmapTable()` writes into the same
    cmap. That second set of entries is the only reason the face can render the text
    layer's Unicode at all. If it goes, this stops working and nothing says so.
  - The rebuilt font keeps no `GSUB`, `GPOS` or `kern`, so the browser applies no
    ligatures and no kerning and lays a run out on bare `hmtx` advances, the model
    the PDF itself used. Do not add `font-kerning` or `font-variant-ligatures`: pdf.js
    measures on a canvas whose settings the stylesheet cannot reach, so disabling
    shaping on one side only would desynchronise the measurement from the paint.

  Upstream proposed the same idea as PR #19230 and rejected it, on the grounds that it
  breaks for non-embedded fonts and that a face need not carry every glyph. Both are
  answered here by checking `document.fonts` on the display side instead of asserting
  the name in the worker, and by keeping the generic behind the face as a real
  fallback. Read that PR before undoing this, not instead of this note.

- **Night mode's image coordinates are a third contract of the same shape.** Night mode
  turns a finished page bitmap over and clips the photographs out of the pass, so they
  stay as they were printed. Where the photographs are comes from `page.imageCoordinates`,
  filled when a render is asked for with `recordImages: true`. Neither is documented API,
  and the shape of the answer is not obvious:
  - **Six numbers per image, and they are fractions, not pixels** - each one is a
    proportion of the canvas that recorded them. That is what lets a zoom tile clip by
    the numbers the full-page render produced, and what lets them survive `page.cleanup()`.
  - **They are three corners of a parallelogram, not a rectangle**, so a rotated or
    sheared placement is exact. The first corner is the one *between* the other two, so
    the fourth is `B + C - A` and the area is the cross product of the two edges leaving
    `A`. Read them as `[minX, minY, maxX, maxY]` and the clip lands somewhere else on the
    page entirely.
  - **Recording happens once per page object**, guarded by `!this.imageCoordinates`, and
    the answer is kept. A second render of the same page measures nothing.
  - **The array is `Float16Array` above Chromium 135 and `Float32Array` below it**, so the
    precision available is not the same on every device the app supports. `imageQuads()`
    rounds to whole pixels partly for that and partly because an unrounded clip edge is
    antialiased, which leaves a grey hairline round every photograph.
  - **Only `paintInlineImageXObject` records, and `paintImageXObject` delegates to it.**
    `paintImageMaskXObject` does not, which is right: a stencil mask is bilevel line art
    and has to keep turning over with the text. `paintImageXObjectRepeat` does not either,
    so a tiled pattern turns over; that fails in the harmless direction.

  The failure mode is the usual one for this file: nothing throws. Pictures quietly start
  turning over, or a rectangle of the page stops. What the rectangles are *used* for is not
  pdf.js's business and is decided in `looksLikePaper()`, which measures each one and turns
  over the ones that look like paper rather than like a photograph; two simpler rules were
  tried and withdrawn first, and the comment above `imageQuads()` says which and why. Note
  that the page is read back **once** for that, not once per image: the per-image version
  measured 11 ms each on a phone against 0.04 ms on a desktop, so a page carrying sixty small
  figures spent 684 ms deciding what they were and nothing on the desktop said so.

Bumping pdf.js means editing together the two `pdf.*.mjs` rows above, `PDFJS_VER` in
`scripts/fetch-viewer-libs.sh`, and `PDFJS_MIN_CHROMIUM_MAJOR`. The card's
wording lives in `app.js`, called from `pdf-setup.js`, and reads both version
numbers out of the query string, so it needs no edit. It also reads `locked`,
which says the reader has no way to update the WebView and selects wording that
does not ask them to; that flag is about the phone rather than about pdf.js, so
a version bump does not affect it either. The card's button for the simple view
comes with `simple=1`, which `pdfCardOffersSimple` decides from the same floor,
so it follows the constant too.

Notes for packagers (F-Droid and friends): the minified files are unmodified
upstream distribution artifacts. If unminified sources are required, every
project above publishes them at the linked repository, and the fetch script can
be pointed at the unminified dist files where upstream provides them.
