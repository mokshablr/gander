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

# emf-converter draws Windows metafiles (WMF and EMF), the format of many diagrams and equations
# in older decks, which no browser draws (#100). Only its browser build and the parts that build
# loads for every metafile ship, 210 KB under gzip of the build's 730. The rest it loads only for some
# pictures, such as a CMYK JPEG or a Korean font name, and a picture that asks for a part
# left out keeps its box, as every metafile had before. The part names carry a hash that
# changes with each release, so a new version means measuring again (docs/VENDORED.md).
EMF_VER="5.0.16"
EMF_TMP="$(mktemp -d)"
curl -sfL --retry 2 "https://registry.npmjs.org/emf-converter/-/emf-converter-$EMF_VER.tgz" \
  | tar xz -C "$EMF_TMP"
rm -rf "$LIB/emf"
mkdir -p "$LIB/emf/browser-chunks"
for f in browser.mjs browser-chunks/chunk-6M4YGIQZ.mjs browser-chunks/chunk-AKFBI6HO.mjs \
         browser-chunks/chunk-B73K37N6.mjs browser-chunks/chunk-DOQZZ5LA.mjs \
         browser-chunks/chunk-GB3YMP7Z.mjs browser-chunks/chunk-PO4H7QFT.mjs \
         browser-chunks/chunk-VQRM3TC4.mjs browser-chunks/chunk-VSFHXEGM.mjs \
         browser-chunks/svg-context-MQL34HRH.mjs browser-chunks/png-encoder-J4262WS7.mjs; do
  cp "$EMF_TMP/package/dist/$f" "$LIB/emf/$f"
done
cp "$EMF_TMP/package/LICENSE" "$EMF_TMP/package/THIRD_PARTY_NOTICES" "$LIB/emf/"
rm -rf "$EMF_TMP"
echo "fetched emf/ (emf-converter $EMF_VER)"

# Pinned to the release Gander ships. master is PPTXjs 2.0 since November 2026, a rewrite
# without js/pptxjs.js, so fetching from it found nothing to patch.
P="https://cdn.jsdelivr.net/gh/meshesha/PPTXjs@v1.21.1"
get pptx/jquery.min.js  "$P/js/jquery-1.11.3.min.js"
get pptx/jszip2.min.js  "$P/js/jszip.min.js"
get pptx/filereader.js  "$P/js/filereader.js"
get pptx/d3.min.js      "$P/js/d3.min.js"
get pptx/nv.d3.min.js   "$P/js/nv.d3.min.js"
get pptx/pptxjs.js      "$P/js/pptxjs.js"
# PPTXjs's own drawing of each preset shape goes first, 6,700 lines that Gander draws from the
# format's definitions instead (the fourteenth change), so that the patch need not carry them.
# So does its spacing of paragraphs (the twentieth).
PPTXJS="$LIB/pptx/pptxjs.js"
LC_ALL=C sed -e '/^                switch (shapType) {/,/^                }/d' \
  -e '/^        function shapePie(/,/^        }/d' -e '/^        function shapeGear(/,/^        }/d' \
  -e '/^        function shapeSnipRoundRect(/,/^        }/d' -e '/^        function shapePolygon(/,/^        }/d' \
  -e '/^        function getVerticalMargins(/,/^        }/d' \
  "$PPTXJS" > "$PPTXJS.cut"
mv "$PPTXJS.cut" "$PPTXJS"
# Gander's twenty-one changes to PPTXjs, each told in docs/VENDORED.md.
# patch stops this script if upstream's file has moved under it, rather than the change
# going quietly: on a line of its own, since set -e lets a command fail unnoticed on the
# left of &&.
patch -s "$PPTXJS" < "$(dirname "$0")/pptxjs.patch"
echo "patched pptx/pptxjs.js"
# The format's own definitions of its preset shapes, which pptx-shapes.js draws them from.
POI_VER="REL_6_0_1"
PRESETS="$(mktemp)"
curl -sfL --retry 2 -o "$PRESETS" \
  "https://raw.githubusercontent.com/apache/poi/$POI_VER/poi/src/main/resources/org/apache/poi/sl/draw/geom/presetShapeDefinitions.xml"
python3 "$(dirname "$0")/make-pptx-presets.py" "$PRESETS" "$LIB/pptx/presets.js"
rm "$PRESETS"
# Not upstream's dingbat.js: pptx.js makes PPTXjs's Wingdings 2 and 3 table itself (docs/VENDORED.md).
get pptx/pptxjs.css     "$P/css/pptxjs.css"
get pptx/nv.d3.min.css  "$P/css/nv.d3.min.css"

echo "done"
