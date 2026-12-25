"""docx.html: docx-preview, plus the private-use bullet fix."""

import io
import zipfile

import pytest

from helpers import status_text, status_visible, wait_until_done


def wait_for_document(page, timeout=25000):
    page.wait_for_function(
        "() => document.querySelector('#container') && "
        "document.querySelector('#container').textContent.trim().length > 0",
        timeout=timeout,
    )


def test_a_document_renders_its_text(viewer, page):
    viewer("docx.html", "report.docx")
    wait_for_document(page)
    assert "Field Survey, Willowmere" in page.text_content("#container")


def test_paragraphs_keep_their_order(viewer, page):
    viewer("docx.html", "report.docx")
    wait_for_document(page)
    text = page.text_content("#container")
    assert text.index("A short report") < text.index("The paragraph after it")


def test_a_wingdings_bullet_becomes_a_real_character(viewer, page):
    """
    Word writes its bullets as private use codepoints in a font that is not on
    the phone, so they arrive as blank boxes. fixSymbolChars swaps the range
    U+F000 to U+F0FF for the Unicode characters they stand for.
    """
    viewer("docx.html", "report.docx")
    wait_for_document(page)
    page.wait_for_timeout(500)

    leftover = page.evaluate(
        "() => { const t = document.querySelector('#container').textContent;"
        "return [...t].filter(c => c >= '\\uF000' && c <= '\\uF0FF').length; }"
    )
    assert leftover == 0, f"{leftover} private use characters left in the document"


def test_a_symbol_is_the_character_its_own_font_has(viewer, page, made, fixture_path):
    """The same code is a different character in Symbol and in Wingdings, here alpha, at most and a club."""
    symbols = "".join(f'<w:r><w:sym w:font="{font}" w:char="{code}"/></w:r>' for font, code in
                      [("Symbol", "F061"), ("Symbol", "F0A3"), ("Symbol", "F0A7"), ("Wingdings", "F0A7")])
    out = io.BytesIO()
    with zipfile.ZipFile(fixture_path("report.docx")) as src, zipfile.ZipFile(out, "w") as z:
        for name in src.namelist():
            data = src.read(name)
            if name == "word/document.xml":
                data = data.replace(b"<w:body>", f"<w:body><w:p><w:r><w:t>Signs</w:t></w:r>{symbols}</w:p>".encode(), 1)
            z.writestr(name, data)
    viewer("docx.html", made("symbols.docx", out.getvalue()))
    wait_for_document(page)
    page.wait_for_function("() => document.querySelector('#container').textContent.includes('Signsα≤♣▪')")


def test_the_text_around_the_bullet_is_untouched(viewer, page):
    viewer("docx.html", "report.docx")
    wait_for_document(page)
    assert "A bullet that arrives as a private use codepoint." \
        in page.text_content("#container")


# ---------------------------------------------------------------------------
# Word's relatives, which FileKind sends here by extension
# ---------------------------------------------------------------------------

WORD_RELATIVES = {
    "report.docm": "application/vnd.ms-word.document.macroEnabled.main+xml",
    "report.dotx": "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml",
}


@pytest.mark.parametrize("fixture", sorted(WORD_RELATIVES))
def test_a_macro_enabled_document_and_a_template_render_as_a_docx_does(
    viewer, page, main_part, fixture
):
    """
    Each is report.docx with its main part declared as its own format's, which
    is all that tells them apart. docx-preview reaches that part through the
    package's relationships and never asks what it was declared as.
    """
    assert main_part(fixture) == [WORD_RELATIVES[fixture]]
    viewer("docx.html", fixture)
    wait_for_document(page)
    wait_until_done(page)
    text = page.text_content("#container")
    assert "Field Survey, Willowmere" in text
    assert text.index("A short report") < text.index("The paragraph after it")


# ---------------------------------------------------------------------------
# The too-old-WebView card, which Kotlin decides and app.js words
# ---------------------------------------------------------------------------

def test_an_engine_too_old_for_docx_preview_is_told_to_update_it(viewer, page, server):
    viewer("docx.html", "report.docx", webview=64, needs=80)
    page.wait_for_selector(".vw-error", timeout=15000)
    page.wait_for_load_state("networkidle")
    said = status_text(page)
    assert "too old to show Word documents" in said
    assert "64" in said and "80" in said
    assert "updating android system webview" in said.lower()
    # The card is the whole page: the document is never read
    assert server.full_requests() == []


def test_the_card_is_all_that_shows_when_docx_preview_cannot_parse(viewer, page):
    """
    Issue #31, WebView 64. docx-preview could not parse, the page rendered anyway,
    and the reader was told "docx is not defined". The browser here parses it, so
    the file is swapped for one that no engine can.
    """
    page.route(
        "**/assets/viewer/lib/docx-preview.min.js",
        lambda route: route.fulfill(content_type="text/javascript", body="var x = ;"),
    )
    with page.expect_event("pageerror"):
        viewer("docx.html", "report.docx", webview=64, needs=80)
    page.wait_for_load_state("networkidle")
    said = status_text(page)
    assert "too old to show Word documents" in said
    assert "not defined" not in said


def test_a_locked_engine_is_not_told_to_update_what_it_cannot(viewer, page):
    viewer("docx.html", "report.docx", webview=64, needs=80, locked=1)
    page.wait_for_selector(".vw-error", timeout=15000)
    said = status_text(page)
    assert "Word documents cannot be shown" in said
    assert "Updating Android System WebView" not in said


# ---------------------------------------------------------------------------
# Runs set as subscript or superscript, which docx-preview draws twice
# ---------------------------------------------------------------------------

def wait_for_the_tab_pass(page):
    """
    docx-preview lines each tab up against its paragraph's stops half a second
    after the document is up. The last tab is the last it reaches, so the pass is
    over once that one is spaced, or once the card is up because the pass threw.
    """
    wait_for_document(page)
    page.wait_for_function(
        "() => { const t = document.querySelectorAll('.docx-tab-stop');"
        "return (t.length && t[t.length - 1].style.wordSpacing) ||"
        " document.querySelector('.vw-error'); }",
        timeout=15000,
    )


def test_a_tab_in_a_subscript_run_leaves_the_document_up(viewer, page):
    """
    The run's first drawing queued its tab for the pass in no paragraph, and the
    pass threw on it, "Cannot read properties of null (reading
    'getBoundingClientRect')", which put the card up over a document that had drawn.
    """
    thrown = []
    page.on("pageerror", lambda e: thrown.append(str(e)))
    viewer("docx.html", "raised-runs.docx")
    wait_for_the_tab_pass(page)
    assert thrown == []
    assert not status_visible(page), status_text(page)


def test_every_tab_after_it_is_lined_up(viewer, page):
    viewer("docx.html", "raised-runs.docx")
    wait_for_the_tab_pass(page)
    spacing = page.evaluate(
        "() => [...document.querySelectorAll('.docx-tab-stop')].map(t => t.style.wordSpacing)"
    )
    assert len(spacing) == 7
    assert all(spacing), f"tabs left where they fell: {spacing}"


def test_a_footnote_raised_by_its_run_is_numbered_once(viewer, page):
    viewer("docx.html", "raised-runs.docx")
    wait_for_the_tab_pass(page)
    marks = page.evaluate(
        "() => [...document.querySelectorAll('#container p sup')]"
        ".filter(s => !s.querySelector('sup')).map(s => s.textContent)"
    )
    notes = page.evaluate(
        "() => [...document.querySelectorAll('#container ol li')].map(l => l.textContent)"
    )
    assert marks == ["1"]
    assert notes == ["Sampling began on the first dry day."]


def test_the_runs_are_still_lowered_and_raised(viewer, page):
    """Drawn once, but into the sub and sup the library would have kept."""
    viewer("docx.html", "raised-runs.docx")
    wait_for_the_tab_pass(page)
    assert page.evaluate("() => !!document.querySelector('#container sub .docx-tab-stop')")
    assert page.evaluate("() => document.querySelector('#container sub').textContent") \
        .startswith("3")
    assert page.evaluate("() => document.querySelector('#container sup sup').textContent") == "1"


# ---------------------------------------------------------------------------
# The way a cell's text runs: see drawLrTbAcross in docx.js
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text, mode", [
    ("Left to right", "horizontal-tb"),
    ("Unset", "horizontal-tb"),
    ("Downwards", "vertical-rl"),
    ("Upwards", "vertical-rl"),
])
def test_a_cell_runs_the_way_word_says(viewer, page, text, mode):
    """
    docx-preview took lrTb, Word's plain left-to-right text, for vertical text, which set
    a table that wrote it on its cells on its side. The vertical directions stay vertical.
    """
    viewer("docx.html", "cell-directions.docx")
    wait_for_document(page)
    wait_until_done(page)
    drawn = page.evaluate(
        "(t) => { const td = [...document.querySelectorAll('#container td')]"
        ".find(c => c.textContent.trim() === t);"
        "return td ? getComputedStyle(td).writingMode : 'no such cell'; }",
        text,
    )
    assert drawn == mode


# ---------------------------------------------------------------------------
# Word's single-file XML, which the app sends here when a .doc turns out to be one
# ---------------------------------------------------------------------------

def test_a_word_xml_package_is_zipped_up_and_drawn(viewer, page):
    """
    word-package.doc is a pkg:package under a .doc name, the shape of a file a user sent.
    vwWordFromPackage zips its parts back into a .docx for docx-preview: the Persian paragraph
    runs right to left, and the picture, which travels as base64, arrives as an image.
    """
    viewer("docx.html", "word-package.doc")
    wait_for_document(page)
    text = page.text_content("#container")
    assert "Willowmere package marker" in text
    assert "گزارش بازدید از سامانه ویلومیر" in text
    page.wait_for_function(
        "() => [...document.querySelectorAll('#container img')].some(i => i.complete && i.naturalWidth === 8)")
    rtl = page.evaluate(
        "() => [...document.querySelectorAll('#container p')]"
        ".filter(p => p.textContent.includes('سامانه'))"
        ".map(p => getComputedStyle(p).direction)")
    assert rtl == ["rtl"]


def test_windows_metafiles_and_an_old_equation_are_drawn(viewer, page):
    """
    No browser draws a WMF or an EMF, and each picture in one was a broken image (#100).
    metafile.js draws them as SVG, in the place and at the size the document gives, and so a
    formula as Office's old equation editor kept one: a w:object holding a VML shape whose
    picture is a WMF, which docx-preview left out altogether.
    """
    import io
    from PIL import Image
    viewer("docx.html", "word-metafiles.docx")
    wait_for_document(page)
    page.wait_for_function(
        "() => [...document.querySelectorAll('#container img')].filter(i => i.src.startsWith('data:image/svg+xml')"
        " && i.complete && i.naturalWidth).length === 2 && document.querySelectorAll('#container svg image').length === 1",
        timeout=15000)
    drawn = page.query_selector_all("#container img") + [
        page.evaluate_handle("() => document.querySelector('#container svg image').closest('svg')")]
    for picture, fill in zip(drawn, [(70, 130, 180), (230, 140, 30), (60, 160, 90)]):
        picture.scroll_into_view_if_needed()
        shot = Image.open(io.BytesIO(picture.screenshot())).convert("RGB")
        colour = shot.getpixel((shot.width // 2, shot.height // 2))
        assert all(abs(a - b) <= 3 for a, b in zip(colour, fill)), (colour, fill)
    # All three are 3 by 2 inches, whatever scale the page is drawn at
    sizes = page.evaluate(
        "() => [document.querySelector('#container img'), document.querySelector('#container svg image').closest('svg')]"
        ".map(e => { const r = e.getBoundingClientRect(); return [r.width, r.height]; })")
    assert abs(sizes[1][0] - sizes[0][0]) <= 1 and abs(sizes[1][1] - sizes[0][1]) <= 1, sizes
    text = page.text_content("#container")
    assert text.index("old equation editor") < text.index("After the formula")


def word_with(path, parts, add=None):
    """word-metafiles.docx with some of its parts changed and others added."""
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(path) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            data = old.read(name)
            if name in parts:
                changed = parts[name](data.decode())
                assert changed != data.decode(), f"{name} is as it was"
                data = changed.encode()
            new.writestr(name, data)
        for name, data in (add or {}).items():
            new.writestr(name, data)
    return out.getvalue()


def test_a_formula_in_a_sentence_stays_in_its_line(viewer, page, made, fixture_path):
    """docx-preview draws a VML picture in a block, so a formula inside a sentence broke it in three."""
    start = '<w:p><w:r><w:object '
    doc = word_with(fixture_path("word-metafiles.docx"), {
        "word/document.xml": lambda xml: xml.replace(start, '<w:p><w:r><w:t>where </w:t></w:r><w:r><w:object ')
        .replace("width:216pt;height:144pt", "width:36pt;height:24pt")
        .replace("</w:object></w:r></w:p>", "</w:object></w:r><w:r><w:t> is the mean</w:t></w:r></w:p>")})
    viewer("docx.html", made("sentence.docx", doc))
    wait_for_document(page)
    page.wait_for_function("() => document.querySelectorAll('#container svg image').length === 1", timeout=15000)
    ends = page.evaluate("""() => ['where ', ' is the mean'].map(words => {
        const span = [...document.querySelectorAll('#container span')].find(s => s.textContent === words);
        return Math.round(span.getBoundingClientRect().bottom); })""")
    assert ends[0] == ends[1]


def test_a_picture_in_a_header_that_names_none_leaves_the_document(viewer, page, made, fixture_path):
    """
    A header whose picture has no relationships part to be found by is a damaged file, and the
    document opened without that picture until metafiles were looked for, which threw.
    """
    ns = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
    header = (f'<w:hdr {ns}><w:p><w:r><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml" '
              'style="width:36pt;height:24pt"><v:imagedata r:id="rId1"/></v:shape></w:pict></w:r></w:p></w:hdr>')
    rel = ('<Relationship Id="rIdHead" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" '
           'Target="header1.xml"/></Relationships>')
    doc = word_with(fixture_path("word-metafiles.docx"), {
        "word/document.xml": lambda xml: xml.replace('<w:pgSz ', f'<w:headerReference {ns} w:type="default" r:id="rIdHead"/><w:pgSz '),
        "word/_rels/document.xml.rels": lambda xml: xml.replace("</Relationships>", rel),
        "[Content_Types].xml": lambda xml: xml.replace("</Types>",
            '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.'
            'wordprocessingml.header+xml"/></Types>'),
    }, {"word/header1.xml": header})
    viewer("docx.html", made("header.docx", doc))
    page.wait_for_function("() => document.querySelector('.vw-error') || document.querySelector('#container').textContent.includes('After the formula')",
                           timeout=15000)
    page.wait_for_timeout(500)
    assert page.query_selector(".vw-error") is None
    assert "After the formula" in page.text_content("#container")


def test_a_damaged_object_leaves_the_document_and_its_formula(viewer, page, made, fixture_path):
    """
    Every file in the zip was inflated to put the formulas in, so one damaged embedding that
    nothing shows took the document with it. Its size here is not the one the zip gives.
    """
    doc = bytearray(word_with(fixture_path("word-metafiles.docx"), {}, {"word/embeddings/unused.bin": b"x" * 5000}))
    entry = doc.rindex(b"word/embeddings/unused.bin") - 46
    assert doc[entry:entry + 4] == b"PK\x01\x02"
    doc[entry + 24:entry + 28] = (4999).to_bytes(4, "little")
    viewer("docx.html", made("damaged.docx", bytes(doc)))
    wait_for_document(page)
    page.wait_for_function("() => document.querySelector('.vw-error') || document.querySelectorAll('#container svg image').length === 1",
                           timeout=15000)
    assert page.query_selector(".vw-error") is None


def test_text_made_to_look_like_many_objects_costs_one_reading(viewer, page):
    """Eighty thousand openings of an object that never closes hung the page, at 40 KB zipped."""
    viewer("docx.html", "word-metafiles.docx")
    wait_for_document(page)
    for text in ("<o:OLEObject ", "<o:OLEObject>", "<w:object "):
        took = page.evaluate("t => { const s = t.repeat(80000), from = performance.now();"
                             " vwObjectsAsPictures(s); return performance.now() - from; }", text)
        assert took < 1000, f"{text}: {took:.0f} ms"
