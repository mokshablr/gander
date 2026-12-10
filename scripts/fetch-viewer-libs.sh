#!/usr/bin/env bash
# Re-fetch the vendored viewer libraries from their upstreams.
# See docs/VENDORED.md for the provenance table.
set -euo pipefail

LIB="$(cd "$(dirname "$0")/.." && pwd)/app/src/main/assets/viewer/lib"
mkdir -p "$LIB/pptx"

get() { curl -sfL --retry 2 -o "$LIB/$1" "$2" && echo "fetched $1"; }

get jszip3.min.js       "https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"
# The legacy build, which is transpiled for older system WebViews.
# Needs Chromium 125+; read "Before upgrading pdf.js" in docs/VENDORED.md first,
# because Android 8 and 9 top out at 138 and cannot go past it.
PDFJS_VER="6.5.438"
PDFJS="https://cdn.jsdelivr.net/npm/pdfjs-dist@$PDFJS_VER/legacy/build"
get pdf.min.mjs         "$PDFJS/pdf.min.mjs"
get pdf.worker.min.mjs  "$PDFJS/pdf.worker.min.mjs"

# Adobe's predefined CMap tables, which pdf.js loads on demand.
# A PDF whose CJK font is not embedded names an encoding like UniGB-UCS2-H
# instead of carrying a glyph mapping of its own. Without these tables pdf.js
# cannot turn its character codes into glyphs, and the failure is silent: the
# text is dropped from both the canvas and the text layer, so the page renders
# looking complete while whole paragraphs are missing. Nothing throws.
# Kept on the same version as the build above, because the table names are
# read out of the worker.
# 169 small files, so this comes from the npm tarball in one request.
CMAPS="$LIB/cmaps"
rm -rf "$CMAPS"
mkdir -p "$CMAPS"
curl -sfL --retry 2 "https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-$PDFJS_VER.tgz" \
  | tar xz -C "$CMAPS" --strip-components=2 package/cmaps
echo "fetched cmaps/ ($(ls "$CMAPS" | wc -l | tr -d ' ') files)"

# The image decoders pdf.js keeps in WebAssembly rather than in the bundle, which
# the worker fetches the moment it meets an image needing one. openjpeg decodes
# JPEG 2000 and jbig2 decodes the bitonal format scanners produce. Without them
# the worker warns and returns nothing, so the image is left out of the page with
# no error and no placeholder. Kept on the same version as the build above.
# The pure-JS fallbacks are deliberately not fetched: openjpeg_nowasm_fallback.js
# alone is 452 KB, larger than both binaries together.
mkdir -p "$LIB/wasm"
for w in openjpeg.wasm jbig2.wasm \
         LICENSE_OPENJPEG LICENSE_JBIG2 \
         LICENSE_PDFJS_OPENJPEG LICENSE_PDFJS_JBIG2; do
  get "wasm/$w" "https://cdn.jsdelivr.net/npm/pdfjs-dist@$PDFJS_VER/wasm/$w"
done

# Pinned. Unpinned, this took whatever was latest, which on the first fetch was
# 0.4.0 while every record said 0.3.x, and a later run would have swapped the
# library silently.
get docx-preview.min.js "https://cdn.jsdelivr.net/npm/docx-preview@0.4.1/dist/docx-preview.min.js"
get xlsx.full.min.js    "https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js"
get marked.umd.js       "https://cdn.jsdelivr.net/npm/marked@18/lib/marked.umd.js"
get purify.min.js       "https://cdn.jsdelivr.net/npm/dompurify@3/dist/purify.min.js"

# KaTeX draws a Markdown file's formulas. Only the fonts common notation needs are kept, to
# save 124 KB: Fraktur, script, sans-serif and typewriter letters fall back to the page's font.
KATEX="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist"
rm -rf "$LIB/katex"
mkdir -p "$LIB/katex/fonts"
get katex/katex.min.js  "$KATEX/katex.min.js"
get katex/katex.min.css "$KATEX/katex.min.css"
for f in Main-Regular Main-Bold Main-Italic Main-BoldItalic Math-Italic Math-BoldItalic \
         AMS-Regular Caligraphic-Regular Size1-Regular Size2-Regular Size3-Regular Size4-Regular; do
  get "katex/fonts/KaTeX_$f.woff2" "$KATEX/fonts/KaTeX_$f.woff2"
done

P="https://cdn.jsdelivr.net/gh/meshesha/PPTXjs@master"
get pptx/jquery.min.js  "$P/js/jquery-1.11.3.min.js"
get pptx/jszip2.min.js  "$P/js/jszip.min.js"
get pptx/filereader.js  "$P/js/filereader.js"
get pptx/d3.min.js      "$P/js/d3.min.js"
get pptx/nv.d3.min.js   "$P/js/nv.d3.min.js"
get pptx/pptxjs.js      "$P/js/pptxjs.js"
# Gander's five changes to PPTXjs, for #48, decks of photos, pies, fields and font names (docs/VENDORED.md).
# patch stops this script if upstream's file has moved under it, rather than the change
# going quietly: on a line of its own, since set -e lets a command fail unnoticed on the
# left of &&.
patch -s "$LIB/pptx/pptxjs.js" < "$(dirname "$0")/pptxjs.patch"
echo "patched pptx/pptxjs.js"
# Not upstream's dingbat.js: pptx.js makes PPTXjs's Wingdings 2 and 3 table itself (docs/VENDORED.md).
get pptx/divs2slides.js "$P/js/divs2slides.js"
get pptx/pptxjs.css     "$P/css/pptxjs.css"
get pptx/nv.d3.min.css  "$P/css/nv.d3.min.css"

echo "done"
