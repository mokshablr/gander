"""pptx.html: PPTXjs, which reports nothing and is polled instead."""

import base64
import io
import random
import re
import zipfile

import pytest
from PIL import Image
from playwright.sync_api import Error as PlaywrightError

from helpers import near, rewritten, status_text, wait_until_done


def test_the_slide_titles_are_there(viewer, page):
    viewer("pptx.html", "deck.pptx")
    page.wait_for_function(
        "() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000
    )
    # PPTXjs lays every run out with non-breaking spaces between the words
    said = page.text_content("#result").replace("\u00a0", " ")
    assert "Willowmere Kickoff" in said
    assert "What we found" in said
    assert "What happens next" in said


# ---------------------------------------------------------------------------
# The order of the slides: see the twelfth change in docs/VENDORED.md
# ---------------------------------------------------------------------------

KICKOFF, FOUND, NEXT = "Willowmere Kickoff", "What we found", "What happens next"
PRESENTATION, PRESENTATION_RELS = "ppt/presentation.xml", "ppt/_rels/presentation.xml.rels"


def slides_listed(*ids):
    """A change to ppt/presentation.xml that lists the slides with these relationship ids, in this order"""
    items = "".join(f'<p:sldId id="{300 + n}" r:id="{rid}"/>' for n, rid in enumerate(ids))
    return lambda xml: re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>", f"<p:sldIdLst>{items}</p:sldIdLst>", xml)


def titles_in_order(page, slides):
    wait_for_deck(page, slides)
    said = page.evaluate("() => [...document.querySelectorAll('#result .slide')].map((s) => s.textContent)")
    return [next(t for t in (KICKOFF, FOUND, NEXT) if t in s.replace("\u00a0", " ")) for s in said]


@pytest.mark.parametrize("changes, titles", [
    pytest.param({PRESENTATION: slides_listed("rId9", "rId7", "rId8")}, [NEXT, KICKOFF, FOUND], id="moved"),
    pytest.param({PRESENTATION: slides_listed("rId9", "rId7", "rId8"),
                  PRESENTATION_RELS: lambda xml: xml.replace('"slides/', '"/ppt/slides/')},
                 [NEXT, KICKOFF, FOUND], id="targets from the root"),
    pytest.param({PRESENTATION: slides_listed("rId9", "rId7")}, [NEXT, KICKOFF], id="one not listed"),
    # Nothing to go by, or not all of it: every slide is kept, by the numbers of their files
    pytest.param({PRESENTATION: slides_listed()}, [KICKOFF, FOUND, NEXT], id="none listed"),
    pytest.param({PRESENTATION: slides_listed("rId9", "rId70", "rId8")}, [KICKOFF, FOUND, NEXT], id="one not found"),
])
def test_the_slides_come_in_the_order_the_deck_lists_them(viewer, page, made, fixture_path, changes, titles):
    """PPTXjs went by the numbers in the slides' file names, which stay as they were when a slide is moved."""
    viewer("pptx.html", made("order.pptx", rewritten(fixture_path("deck.pptx"), changes)))
    assert titles_in_order(page, len(titles)) == titles


# ---------------------------------------------------------------------------
# PowerPoint's relatives, which FileKind sends here by extension
# ---------------------------------------------------------------------------

SLIDE_RELATIVES = {
    "deck.ppsx": "application/vnd.openxmlformats-officedocument.presentationml.slideshow.main+xml",
    "deck.pptm": "application/vnd.ms-powerpoint.presentation.macroEnabled.main+xml",
    "deck.potx": "application/vnd.openxmlformats-officedocument.presentationml.template.main+xml",
}


@pytest.mark.parametrize("fixture", sorted(SLIDE_RELATIVES))
def test_a_slide_show_a_macro_enabled_deck_and_a_template_render_as_a_pptx_does(
    viewer, page, main_part, fixture
):
    """
    Each is deck.pptx with its main part declared as its own format's. PPTXjs
    opens ppt/presentation.xml by name and finds the slides by their own type,
    which the four formats share, so what the main part was declared as never
    reaches it.
    """
    assert main_part(fixture) == [SLIDE_RELATIVES[fixture]]
    viewer("pptx.html", fixture)
    page.wait_for_function(
        "() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000
    )
    wait_until_done(page)
    said = page.text_content("#result").replace(" ", " ")
    assert "Willowmere Kickoff" in said
    assert "What we found" in said
    assert "What happens next" in said


# ---------------------------------------------------------------------------
# Decks PPTXjs could not open: see the foot of pptx.js
# ---------------------------------------------------------------------------

def wait_for_deck(page, slides):
    page.wait_for_function(
        f"() => document.querySelectorAll('#result .slide').length >= {slides}"
        " || document.querySelector('.vw-error')",
        timeout=40000,
    )
    assert page.query_selector(".vw-error") is None, status_text(page)
    wait_until_done(page)


def drawn_paths(page, name):
    """The path data PPTXjs wrote for the shape called [name]."""
    return page.evaluate(
        "(n) => [...document.querySelectorAll('#result svg')]"
        ".filter(s => s.getAttribute('_name') === n)"
        ".flatMap(s => [...s.querySelectorAll('path')].map(p => p.getAttribute('d')))",
        name,
    )


def test_a_deck_that_is_slow_to_arrive_is_drawn_when_it_does(viewer, page):
    held = []
    page.route("**/doc/file.pptx*", lambda route: held.append(route))
    page.clock.install()
    viewer("pptx.html", "deck.pptx")
    page.clock.run_for(60_000)
    assert held and "vw-error" not in page.get_attribute("#vw-status", "class")
    held[0].continue_()
    page.clock.resume()
    wait_for_deck(page, 3)


def test_a_deck_that_arrives_and_draws_nothing_still_says_so(viewer, page, made, fixture_path):
    """One whose list of parts names no slides, which PPTXjs passes over without a word"""
    deck = rewritten(fixture_path("deck.pptx"), {"[Content_Types].xml": lambda xml: re.sub(
        r'<Override[^>]*presentationml\.slide\+xml[^>]*>', "", xml)})
    page.clock.install()
    viewer("pptx.html", made("empty.pptx", deck))
    page.wait_for_function("() => vwDeckHere")
    page.clock.run_for(30_000)
    assert "vw-error" in page.get_attribute("#vw-status", "class")


def test_a_deck_with_no_app_properties_renders(viewer, page, fixture_path):
    """Google Slides writes no docProps/app.xml, and PPTXjs read it without looking."""
    with zipfile.ZipFile(fixture_path("deck-no-app-xml.pptx")) as z:
        assert "docProps/app.xml" not in z.namelist()
    viewer("pptx.html", "deck-no-app-xml.pptx")
    wait_for_deck(page, 3)
    said = page.text_content("#result").replace(" ", " ")
    assert "Willowmere Kickoff" in said
    assert "What happens next" in said


def test_a_shape_drawn_in_several_paths_draws_all_of_them(viewer, page):
    """A gate's outline and its two wires, which PPTXjs read as one path and threw on."""
    viewer("pptx.html", "freeforms.pptx")
    wait_for_deck(page, 1)
    paths = drawn_paths(page, "Gate")
    assert len(paths) == 1
    assert paths[0].count("M") == 3, paths[0]
    assert paths[0].count("L") == 6, paths[0]


def test_a_path_on_a_grid_of_its_own_is_drawn_to_its_shape(viewer, page):
    """
    The frame's grid is 1000 square and the diagonal's 500, so the diagonal's far
    end, at 500 on its own grid, is the frame's far corner.
    """
    viewer("pptx.html", "freeforms.pptx")
    wait_for_deck(page, 1)
    paths = drawn_paths(page, "Grid")
    corners = [tuple(round(float(v)) for v in pt.split(","))
               for pt in re.findall(r"[ML]\s*(-?[\d.]+,-?[\d.]+)", paths[0])]
    frame, diagonal_end = corners[2], corners[-1]
    assert diagonal_end == frame, paths[0]


def test_a_path_of_one_straight_segment_is_drawn(viewer, page):
    """A rule under a heading, a path PPTXjs drew as nothing, with no error to say so."""
    viewer("pptx.html", "freeforms.pptx")
    wait_for_deck(page, 1)
    paths = drawn_paths(page, "Rule")
    points = [tuple(round(float(v)) for v in pt.split(","))
              for pt in re.findall(r"[ML]\s*(-?[\d.]+,-?[\d.]+)", paths[0])]
    assert (0, 0) in points and (480, 0) in points, paths[0]


def painted(page, name, rgb):
    """How many pixels in and just around the shape called [name] are near [rgb]."""
    slide = page.query_selector("#result .slide")
    shot = Image.open(io.BytesIO(slide.screenshot())).convert("RGB")
    x, y, w, h = page.evaluate(
        "(n) => { const s = [...document.querySelectorAll('#result svg')]"
        ".find(e => e.getAttribute('_name') === n);"
        "const r = s.getBoundingClientRect(), o = s.closest('.slide').getBoundingClientRect();"
        "return [r.x - o.x, r.y - o.y, r.width, r.height]; }",
        name,
    )
    near = shot.crop((round(x) - 6, round(y) - 6, round(x + w) + 6, round(y + h) + 6))
    want = tuple(int(rgb[i:i + 2], 16) for i in (0, 2, 4))
    px = near.load()
    return sum(
        1 for i in range(near.width) for j in range(near.height)
        if all(abs(a - b) < 48 for a, b in zip(px[i, j], want))
    )


@pytest.mark.parametrize("name, rgb", [("Level", "C02020"), ("Upright", "2060C0"), ("Rule", "208040")])
def test_a_line_that_lies_flat_or_stands_upright_is_drawn(viewer, page, name, rgb):
    """Each is a shape of no height or no width, whose SVG was not drawn at all."""
    viewer("pptx.html", "lines.pptx")
    wait_for_deck(page, 1)
    assert painted(page, name, rgb) > 200


# ---------------------------------------------------------------------------
# Text: see spacesThatBreak in pptx.js
# ---------------------------------------------------------------------------

def text_lines(page, name):
    """The lines the text box called [name] is drawn on, as text, by where each character sits."""
    return page.evaluate(
        """(n) => {
             const lines = [];
             let top = null;
             const shape = document.querySelector(`#result div[_name="${n}"]`);
             for (const block of shape.querySelectorAll('.text-block')) {
               const walk = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
               for (let node; (node = walk.nextNode()); ) {
                 for (let i = 0; i < node.data.length; i++) {
                   const r = document.createRange();
                   r.setStart(node, i); r.setEnd(node, i + 1);
                   const box = r.getClientRects()[0];
                   if (!box) continue;
                   if (top === null || box.top - top > box.height / 2) { lines.push(''); top = box.top; }
                   lines[lines.length - 1] += node.data[i];
                 }
               }
             }
             return lines;
           }""",
        name,
    )


def test_a_line_too_long_for_its_box_breaks_between_words(viewer, page):
    """
    PPTXjs writes every space as a no-break space, so a line had nowhere to break and
    was cut wherever it ran out of room: "Language" on one line and "s" on the next.
    """
    viewer("pptx.html", "wrapping.pptx")
    wait_for_deck(page, 1)
    lines = text_lines(page, "Wrapped")
    assert len(lines) > 2, lines
    words = "Every word of this line stays whole when it wraps inside a narrow box".split()
    assert [w for line in lines for w in line.split()] == words, lines


def test_a_run_of_spaces_keeps_its_width(viewer, page):
    """The spaces PPTXjs wrote as no-break spaces kept their width, and ordinary ones must too."""
    viewer("pptx.html", "wrapping.pptx")
    wait_for_deck(page, 1)
    gap, space = page.evaluate(
        """() => {
             const block = document.querySelector('#result div[_name="Spaced"] .text-block');
             const node = document.createTreeWalker(block, NodeFilter.SHOW_TEXT).nextNode();
             const r = document.createRange();
             const at = (i) => { r.setStart(node, i); r.setEnd(node, i + 1); return r.getBoundingClientRect(); };
             const left = node.data.indexOf('left'), right = node.data.indexOf('right');
             return [at(right).left - at(left + 3).right, at(left + 4).width];
           }"""
    )
    assert space > 0
    assert gap > 6 * space, (gap, space)


# ---------------------------------------------------------------------------
# Weight: see regularWeight in pptx.js
# ---------------------------------------------------------------------------

def test_slide_text_that_is_not_bold_has_normal_weight(viewer, page):
    """
    PPTXjs gave every paragraph of a body or a shape font-weight 100, and its plain runs
    took it, which Android draws in Roboto Thin. A bold run must stay bold.
    """
    viewer("pptx.html", "weights.pptx")
    wait_for_deck(page, 1)
    weights = page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('#result .text-block')]
             .map((run) => [run.textContent.trim(), getComputedStyle(run).fontWeight]))"""
    )
    assert weights["Plain body text"] == "400", weights
    assert weights["plain"] == "400", weights
    assert weights["bold"] == "700", weights


# ---------------------------------------------------------------------------
# Bold and italic: see styleTheDesignGives in pptx.js
# ---------------------------------------------------------------------------

def test_text_is_bold_or_italic_where_its_design_says(viewer, page):
    """
    PPTXjs read bold and italic only from the run itself, so a title its master or layout
    makes bold drew regular. What the run says still wins, and the nearer design over the
    farther one, at the paragraph's own level.
    """
    viewer("pptx.html", "inherited-bold.pptx")
    wait_for_deck(page, 2)
    styles = page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('#result .text-block')]
             .map((run) => [run.textContent.trim(),
                            getComputedStyle(run).fontWeight + ' ' + getComputedStyle(run).fontStyle]))"""
    )
    assert styles["Bold from the master"] == "700 normal", styles
    assert styles["but not this"] == "400 normal", styles
    assert styles["Bold from the layout"] == "700 normal", styles
    assert styles["Plain at the second level"] == "400 normal", styles
    assert styles["Regular by its layout"] == "400 normal", styles
    assert styles["Italic from the layout"] == "400 italic", styles


# ---------------------------------------------------------------------------
# Line breaks: see breaksPptxjsKeeps in pptx.js
# ---------------------------------------------------------------------------

def test_every_line_break_in_a_paragraph_breaks_it(viewer, page):
    """PPTXjs dropped the first line break of a paragraph that had more than one."""
    viewer("pptx.html", "line-breaks.pptx")
    wait_for_deck(page, 1)
    assert text_lines(page, "Broken") == ["The first line", "the second", "and the third"]


# ---------------------------------------------------------------------------
# Fields: see Gander's fourth change to PPTXjs (docs/VENDORED.md)
# ---------------------------------------------------------------------------

def test_a_slide_number_is_drawn_among_the_words_around_it(viewer, page):
    """PPTXjs drew a paragraph's fields after its other runs: "Page  of 21" for "Page 1 of 2"."""
    viewer("pptx.html", "slide-numbers.pptx")
    wait_for_deck(page, 2)
    paragraphs = page.evaluate(
        """() => [...document.querySelectorAll('#result .slide')].map((slide) =>
             [...slide.querySelectorAll('div[_name="Numbered"] .slide-prgrph')].map((p) =>
               [...p.querySelectorAll('.text-block')].map((t) => t.textContent).join('')
                 .replace(/\\u00a0/g, ' ')))"""
    )
    assert paragraphs == [["Page 1 of 2", "1 is this slide"], ["Page 2 of 2", "2 is this slide"]]


def numbered_lines(page):
    wait_for_deck(page, 2)
    return page.evaluate(
        """() => [...document.querySelectorAll('#result .slide')].map((slide) =>
             slide.querySelector('div[_name="Numbered"] .slide-prgrph').textContent.replace(/\\u00a0/g, ' '))"""
    )


@pytest.mark.parametrize("change, lines", [
    pytest.param(slides_listed("rId8", "rId7"), ["Page 1 of 2", "Page 2 of 2"], id="moved"),
    pytest.param(lambda xml: xml.replace("<p:presentation ", '<p:presentation firstSlideNum="0" '),
                 ["Page 0 of 2", "Page 1 of 2"], id="counted from 0"),
])
def test_a_slide_number_is_the_slides_place_in_the_deck(viewer, page, made, fixture_path, change, lines):
    """PPTXjs drew the number saved with the field, which is an old one once a slide has been moved."""
    viewer("pptx.html", made("numbers.pptx", rewritten(fixture_path("slide-numbers.pptx"), {PRESENTATION: change})))
    assert numbered_lines(page) == lines


def test_a_number_alone_in_its_paragraph_is_the_slides_place_too(viewer, page, made, fixture_path):
    alone = {f"ppt/slides/slide{n}.xml": lambda xml: re.sub(r"<a:r>.*?</a:r>", "", xml) for n in (1, 2)}
    deck = rewritten(fixture_path("slide-numbers.pptx"), {PRESENTATION: slides_listed("rId8", "rId7"), **alone})
    viewer("pptx.html", made("alone.pptx", deck))
    assert numbered_lines(page) == ["1", "2"]


# ---------------------------------------------------------------------------
# Corners and a design's own text: see the fourteenth and fifteenth changes in docs/VENDORED.md
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("shape, guides, reach, meets", [
    # Where the outline leaves the top edge and the left, and how far down the diagonal from
    # the corner it passes, all in shares of the shorter side
    pytest.param("roundRect", {"adj": 25000}, 0.25, 0.25 * (1 - 0.5 ** 0.5), id="round"),
    pytest.param("roundRect", {"adj": 50000}, 0.5, 0.5 * (1 - 0.5 ** 0.5), id="round ended"),
    pytest.param("snip2SameRect", {"adj1": 25000, "adj2": 0}, 0.25, 0.125, id="snipped"),
    pytest.param("snipRoundRect", {"adj1": 25000, "adj2": 0}, 0.25, 0.25 * (1 - 0.5 ** 0.5), id="one of each"),
])
def test_a_wide_shapes_corners_are_as_long_across_as_down(viewer, page, made, fixture_path, shape, guides, reach, meets):
    """PPTXjs took a corner's share of each side by itself, so a wide shape's corners were stretched along it."""
    values = "".join(f'<a:gd name="{name}" fmla="val {value}"/>' for name, value in guides.items())
    drawn = f'<a:prstGeom prst="{shape}"><a:avLst>{values}</a:avLst></a:prstGeom><a:solidFill><a:srgbClr val="336699"/></a:solidFill>'
    deck = rewritten(fixture_path("slide-numbers.pptx"), {"ppt/slides/slide1.xml": lambda xml: re.sub(
        r'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>', drawn, xml)})
    viewer("pptx.html", made("corners.pptx", deck))
    wait_for_deck(page, 2)
    inside = page.evaluate(
        """([reach, meets]) => {
             const path = document.querySelector('#result .slide svg[_name="Numbered"] path');
             const box = path.getBBox(), side = Math.min(box.width, box.height);
             const at = (x, y) => path.isPointInFill(new DOMPoint(box.x + x * side, box.y + y * side));
             return { wide: box.width / box.height,
                      top: [at(reach - 0.03, 0.0005), at(reach + 0.03, 0.0005)],
                      left: [at(0.0005, reach - 0.03), at(0.0005, reach + 0.03)],
                      diagonal: [at(meets - 0.01, meets - 0.01), at(meets + 0.01, meets + 0.01)] };
           }""", [reach, meets])
    assert inside.pop("wide") > 3
    if reach == 0.5:
        inside["left"][1] = True  # nothing is left of a round end's side past its middle
    assert inside == {"top": [False, True], "left": [False, True], "diagonal": [False, True]}


def words_behind(nv_pr, hidden="", group=None):
    """
    A shape saying "From the design" with this p:nvPr, put last in a layout or master, with
    [hidden] among its attributes, or in a group with [group] among the group's
    """
    shape = (
        f'<p:sp><p:nvSpPr><p:cNvPr id="90" name="Design"{hidden}/><p:cNvSpPr/>{nv_pr}</p:nvSpPr><p:spPr><a:xfrm>'
        '<a:off x="914400" y="5486400"/><a:ext cx="5486400" cy="457200"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>'
        '<a:p><a:r><a:rPr lang="en-US" sz="1000"/><a:t>From the design</a:t></a:r></a:p></p:txBody></p:sp>'
    )
    if group is not None:
        shape = (f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="91" name="Group"{group}/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                 f'<p:grpSpPr/>{shape}</p:grpSp>')
    return lambda xml: xml.replace("</p:spTree>", shape + "</p:spTree>")


LAYOUT, MASTER = "ppt/slideLayouts/slideLayout7.xml", "ppt/slideMasters/slideMaster1.xml"


@pytest.mark.parametrize("part, nv_pr, slide, drawn", [
    pytest.param(LAYOUT, "<p:nvPr/>", None, [True, True], id="layout"),
    pytest.param(MASTER, "<p:nvPr/>", None, [True, True], id="master"),
    pytest.param(LAYOUT, '<p:nvPr><p:ph type="body" idx="40"/></p:nvPr>', None, [False, False], id="a prompt"),
    pytest.param(LAYOUT, "<p:nvPr/>", lambda xml: xml.replace("<p:sld ", '<p:sld showMasterSp="0" '),
                 [False, True], id="hidden by the first slide"),
])
def test_a_designs_own_text_is_drawn_behind_its_slides(viewer, page, made, fixture_path, part, nv_pr, slide, drawn):
    """PPTXjs drew it only where it was marked userDrawn, so a footer typed into a layout was missing."""
    changes = {part: words_behind(nv_pr)}
    if slide:
        changes["ppt/slides/slide1.xml"] = slide
    viewer("pptx.html", made("design.pptx", rewritten(fixture_path("slide-numbers.pptx"), changes)))
    wait_for_deck(page, 2)
    said = page.evaluate("() => [...document.querySelectorAll('#result .slide')].map((s) => s.textContent)")
    assert ["From the design" in s.replace("\u00a0", " ") for s in said] == drawn


@pytest.mark.parametrize("part", [LAYOUT, MASTER], ids=["layout", "master"])
@pytest.mark.parametrize("shape, drawn", [
    pytest.param({"hidden": ' hidden="1"'}, False, id="hidden"),
    pytest.param({"hidden": ' hidden="true"'}, False, id="hidden, spelled out"),
    pytest.param({"hidden": ' hidden="0"'}, True, id="not hidden"),
    pytest.param({"group": ""}, True, id="in a group"),
    pytest.param({"group": ' hidden="1"'}, False, id="in a hidden group"),
])
def test_a_designs_hidden_text_stays_hidden(viewer, page, made, fixture_path, part, shape, drawn):
    """Drawing a design's own text drew what its author had hidden in PowerPoint's Selection pane too"""
    changes = {part: words_behind("<p:nvPr/>", **shape)}
    viewer("pptx.html", made("hidden.pptx", rewritten(fixture_path("slide-numbers.pptx"), changes)))
    wait_for_deck(page, 2)
    said = page.evaluate("() => [...document.querySelectorAll('#result .slide')].map((s) => s.textContent)")
    assert ["From the design" in s.replace("\u00a0", " ") for s in said] == [drawn, drawn]


# ---------------------------------------------------------------------------
# No wrap: see linesLeftWhole in pptx.js
# ---------------------------------------------------------------------------

def text_span(page, name):
    """The left and right of the text box called [name], and of the text drawn in it."""
    return page.evaluate(
        """(n) => {
             const shape = document.querySelector(`#result div[_name="${n}"]`);
             const box = shape.getBoundingClientRect();
             const runs = [...shape.querySelectorAll('.text-block')].flatMap((b) => [...b.getClientRects()]);
             return [[box.left, box.right],
                     [Math.min(...runs.map((r) => r.left)), Math.max(...runs.map((r) => r.right))]];
           }""",
        name,
    )


def test_a_box_set_not_to_wrap_keeps_its_lines_whole(viewer, page):
    """
    PPTXjs never read wrap="none" and wrapped such a box at its width like any other. Its
    line runs on past the box instead: to the right of text aligned left, to the left of
    text aligned right, and both ways from centred text. A title takes the setting from its
    layout, and a box the layout draws behind the slide says for itself.
    """
    viewer("pptx.html", "unwrapped.pptx")
    wait_for_deck(page, 1)
    for name in ("Left", "Centred", "Right", "Inheriting", "Behind"):
        assert len(text_lines(page, name)) == 1, (name, text_lines(page, name))
    assert len(text_lines(page, "Wrapping")) > 1

    (box, text) = text_span(page, "Left")
    assert text[0] >= box[0] - 1 and text[1] > box[1] + 20, (box, text)
    (box, text) = text_span(page, "Right")
    assert text[1] <= box[1] + 1 and text[0] < box[0] - 20, (box, text)
    (box, text) = text_span(page, "Centred")
    assert text[0] < box[0] - 20 and text[1] > box[1] + 20, (box, text)
    assert abs((text[0] + text[1]) - (box[0] + box[1])) / 2 < 2, (box, text)


# ---------------------------------------------------------------------------
# Symbol bullets: see bulletsAPhoneDraws in pptx.js, and symbol-fonts.js
# ---------------------------------------------------------------------------

def bullets(page, name):
    """Each paragraph of the shape called [name], as its bullet and its text."""
    return page.evaluate(
        """(n) => [...document.querySelectorAll(`#result div.block[_name="${n}"] .slide-prgrph`)]
             .map(p => { const b = p.firstElementChild.textContent; return [b, p.textContent.slice(b.length)]; })""",
        name,
    )


def test_a_symbol_font_bullet_is_drawn_as_a_character_a_phone_has(viewer, page):
    """
    No phone has Wingdings, Symbol or their kin. PPTXjs drew the Circuit design's arrowhead
    from Wingdings 3 (#48) and PowerPoint's own arrow as characters Android has no glyph for,
    a bullet given in the private use area as an empty box, whatever its font, and a
    Webdings one as the digit it is stored as.
    """
    viewer("pptx.html", "symbol-bullets.pptx")
    wait_for_deck(page, 2)
    assert bullets(page, "Bullets") == [
        ["●", "A circle from Wingdings 2"],
        ["▶", "An arrowhead from Wingdings 3"],
        ["➢", "The arrow PowerPoint offers"],
        ["●", "A round bullet from Wingdings"],
        ["•", "A bullet from Symbol"],
        ["▶", "A triangle from Webdings"],
        ["•", "A printer from Wingdings 2"],
        ["•", "A private use bullet from StarSymbol"],
    ]


def test_a_bullet_the_design_sets_in_wingdings_is_not_drawn_as_a_letter(viewer, page):
    """PPTXjs looked for a bullet's font only in the paragraph, so the master's round one came out an l."""
    viewer("pptx.html", "symbol-bullets.pptx")
    wait_for_deck(page, 2)
    assert bullets(page, "Designed") == [["●", "A round bullet from the master"]]


def test_a_bullet_in_smartart_is_drawn_as_a_character_a_phone_has(viewer, page):
    """SmartArt is drawn from a part of its own, where bullets were not put right, so its round one came out an l."""
    viewer("pptx.html", "symbol-bullets.pptx")
    wait_for_deck(page, 3)
    assert bullets(page, "Round in SmartArt") == [["●", "A round bullet in SmartArt"]]
    assert bullets(page, "Arrowhead in SmartArt") == [["▶", "An arrowhead in SmartArt"]]


def test_a_bullet_in_a_part_domparser_cannot_read_is_still_one_a_phone_draws(viewer, page, made, fixture_path):
    """
    pptx.js puts bullets right only in a part DOMParser can read, and PPTXjs reads more than
    that, such as an attribute whose prefix nothing declares. There PPTXjs looks a Wingdings 2
    or 3 bullet up in a table of its own, and without one it threw and the shape was left out.
    pptx.js gives it that table, made of characters a phone has.
    """
    def unread(xml):
        return xml.replace("<p:sld ", '<p:sld vw:unread="1" ', 1)

    with zipfile.ZipFile(fixture_path("symbol-bullets.pptx")) as z:
        slide = z.read("ppt/slides/slide1.xml").decode()
    assert page.evaluate(
        "x => new DOMParser().parseFromString(x, 'application/xml').getElementsByTagName('parsererror').length",
        unread(slide),
    )
    viewer("pptx.html", deck_changed(made, fixture_path, "unread.pptx", unread))
    wait_for_deck(page, 3)
    assert bullets(page, "Bullets")[:2] == [
        ["●", "A circle from Wingdings 2"],
        ["▶", "An arrowhead from Wingdings 3"],
    ]


# ---------------------------------------------------------------------------
# Where a bullet sits: see bulletsHang in pptx.js
# ---------------------------------------------------------------------------

def deck_changed(made, fixture_path, name, change):
    """symbol-bullets.pptx with its first slide's XML put through [change]."""
    return made(name, rewritten(fixture_path("symbol-bullets.pptx"), {"ppt/slides/slide1.xml": change}))


def first_lines(page, name):
    """
    Each paragraph of the shape called [name]: where its bullet's glyph starts and ends,
    where its text starts, the baselines of the bullet and of the text's first line, each
    found by a probe of no size, which sits on the baseline, and how many lines the text
    takes. And how many px of the slide as drawn make an inch of the deck, 10 inches wide.
    """
    return page.evaluate(
        """(n) => [...document.querySelectorAll(`#result div.block[_name="${n}"] .slide-prgrph`)].map(p => {
             const firstText = (el) => {
               const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
               let node = walker.nextNode();
               while (node && !node.data.trim()) node = walker.nextNode();
               return node;
             };
             const box = (node) => { const r = document.createRange(); r.selectNodeContents(node);
                                     return r.getBoundingClientRect(); };
             const onBaseline = (node) => {
               const probe = document.createElement('span');
               probe.style.cssText = 'display:inline-block;width:0;height:0';
               node.parentNode.insertBefore(probe, node);
               const y = probe.getBoundingClientRect().bottom;
               probe.remove();
               return y;
             };
             const glyph = firstText(p.firstElementChild), text = firstText(p.lastElementChild);
             const start = document.createRange(); start.setStart(text, 0); start.setEnd(text, 1);
             const all = document.createRange(); all.selectNodeContents(p.lastElementChild);
             const lines = new Set([...all.getClientRects()].filter(r => r.width > 0).map(r => Math.round(r.bottom)));
             return {glyph: box(glyph).left, glyphEnd: box(glyph).right, text: start.getBoundingClientRect().left,
                     bulletBaseline: onBaseline(glyph), textBaseline: onBaseline(text), lines: lines.size,
                     inch: p.closest('.slide').getBoundingClientRect().width / 10};
           })""",
        name,
    )


def test_the_text_after_a_bullet_starts_at_its_paragraphs_margin_whatever_the_bullets_width(viewer, page):
    """
    PowerPoint hangs a bullet in the room the paragraph's indent leaves for it and starts the
    text at the paragraph's margin, here half an inch after the bullet. PPTXjs started the text
    after the bullet's glyph and then that room again, so text after a wide arrow began further
    right than text after a dot, and a list with both came out ragged.
    """
    viewer("pptx.html", "symbol-bullets.pptx")
    wait_for_deck(page, 2)
    lines = first_lines(page, "Bullets")
    assert len({round(line["glyphEnd"] - line["glyph"]) for line in lines}) > 2, "the bullets should differ in width"
    for line in lines:
        assert line["text"] - line["glyph"] == pytest.approx(line["inch"] / 2, abs=0.5)


def test_a_bullet_wider_than_its_room_pushes_its_text_along_rather_than_into_it(viewer, page, made, fixture_path):
    """A twentieth of an inch is less than a round bullet needs, so its text starts after it, as in PowerPoint."""
    deck = deck_changed(made, fixture_path, "narrow.pptx", lambda xml: xml.replace(
        'marL="457200" indent="-457200"', 'marL="45720" indent="-45720"', 1))
    viewer("pptx.html", deck)
    wait_for_deck(page, 2)
    first = first_lines(page, "Bullets")[0]
    assert first["glyphEnd"] - first["glyph"] > first["inch"] / 20
    assert first["text"] >= first["glyphEnd"] - 0.5


def test_a_bullet_sits_on_its_texts_first_line(viewer, page, made, fixture_path):
    """
    PowerPoint draws a bullet as a character on its text's first line. PPTXjs lined it up with
    the paragraph's top, middle or bottom by how the text is aligned, so a bullet sat above
    its line's middle, and beside the last line of a right-aligned paragraph of several.
    """
    long = "A circle from Wingdings 2, on a line that runs on past the end of its box. " * 3
    deck = deck_changed(made, fixture_path, "aligned.pptx", lambda xml: xml.replace(
        '<a:bodyPr wrap="none">', "<a:bodyPr>", 1
    ).replace(
        '<a:pPr marL="457200" indent="-457200">', '<a:pPr marL="457200" indent="-457200" algn="r">', 1
    ).replace(">A circle from Wingdings 2<", f">{long.strip()}<", 1))
    viewer("pptx.html", deck)
    wait_for_deck(page, 2)
    lines = first_lines(page, "Bullets")
    assert lines[0]["lines"] >= 3
    for line in lines:
        assert line["bulletBaseline"] == pytest.approx(line["textBaseline"], abs=0.5)


# What a bullet in Wingdings 2, Wingdings 3 or Webdings can become, every one found in a plain
# font of both Android 9 and Android 16, from their font files on 9 Oct 2026. A character
# joins this list only once a phone's fonts have it too.
ANDROID_DRAWS = (
    "&+•※‽⁂←↑→↓↔↕↖↗↘↙↨↯↰↱↲↳↵↶↹↺↻⇆⇇⇈⇉⇊"
    "⇞⇟⇠⇡⇢⇣⇤⇥⇦⇧⇨⇪⇱⇲⇵⊖⊗⊘⊙⋅⌃⌤⌥⍽⎋⏐⏭⏮␣①②③"
    "④⑤⑥⑦⑧⑨⑩Ⓟ⓪⓿■□▣▪▲△▴▵▶▷▸▹▼▽▾▿◀◁◂◃◆◇"
    "◈◊○●◒◓◖◗◢◣◤◥★☉☑☒☜☞☟☽☾⛷✂✄✎✓✔✕✖✗✚✝"
    "✦✯✱✳✶✷✹❖❧❶❷❸❹❺❻❼❽❾❿➡➤⤒⤓⤴⤵⤶⤷⦁⦸⦿⬅⬆"
    "⬇⬈⬉⬊⬋⬎⬏⬐⬑⬟⬢⬣⬤⬥⬧⬩⬪⭘⸿"
)


def test_every_wingdings_2_3_and_webdings_bullet_is_one_android_draws(viewer, page):
    viewer("pptx.html", "symbol-bullets.pptx")
    wait_for_deck(page, 2)
    drawn = page.evaluate(
        """() => { const out = new Set();
             for (const face of ["Wingdings 2", "Wingdings 3", "Webdings"])
               for (let code = 0x21; code <= 0xFF; code++) {
                 out.add(vwSymbolBullet(face, String.fromCharCode(code)));
                 out.add(vwSymbolBullet(face, String.fromCharCode(0xF000 + code)));
               }
             return [...out].join(""); }"""
    )
    assert len(drawn) > 150, drawn
    assert set(drawn) - set(ANDROID_DRAWS) == set()


# ---------------------------------------------------------------------------
# Placeholders: see placeTheDesignGives in pptx.js
# ---------------------------------------------------------------------------

def drawn_box(page, name):
    """Where the shape called [name] is drawn on its slide: left, top, width and height."""
    return page.evaluate(
        """(n) => { const s = document.querySelector(`#result div.block[_name="${n}"]`);
             const slide = s.closest('.slide'), r = s.getBoundingClientRect(), o = slide.getBoundingClientRect();
             return [r.x - o.x - slide.clientLeft, r.y - o.y - slide.clientTop, r.width, r.height]; }""",
        name,
    )


def test_a_placeholder_with_an_outline_but_no_place_sits_where_its_design_puts_it(viewer, page):
    """PPTXjs read the place of a shape with an outline from the shape alone, and threw (#48)."""
    viewer("pptx.html", "placed-by-design.pptx")
    wait_for_deck(page, 1)
    px = 96 / 914400
    masters_title = (457200, 274638, 8229600, 1143000)
    layouts_body = (4572000, 2286000, 3657600, 2743200)
    assert drawn_box(page, "From the master") == pytest.approx([v * px for v in masters_title], abs=1)
    assert drawn_box(page, "From the layout") == pytest.approx([v * px for v in layouts_body], abs=1)
    said = page.text_content("#result").replace(" ", " ")
    assert "Placed by the master" in said and "Placed by the layout" in said


# ---------------------------------------------------------------------------
# Size: see sizeWhereNoneIsGiven in pptx.js
# ---------------------------------------------------------------------------

def test_text_whose_size_nothing_gives_is_drawn_at_18_point(viewer, page):
    """
    PowerPoint's own size. PPTXjs left such text the size of its paragraph: 0 in a placeholder
    or shape, which drew nothing (#48), and the browser's 16 px in this text box.
    """
    viewer("pptx.html", "unsized.pptx")
    wait_for_deck(page, 1)
    sizes = page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('#result .text-block')]
             .map((run) => [run.textContent.trim(), getComputedStyle(run).fontSize]))"""
    )
    assert sizes["Eighteen point"] != "0px", sizes
    assert sizes["No size anywhere"] == sizes["Eighteen point"], sizes


# ---------------------------------------------------------------------------
# What PPTXjs cannot draw: see the lines marked Gander in lib/pptx/pptxjs.js
# ---------------------------------------------------------------------------

def test_what_pptxjs_cannot_draw_is_left_out_and_every_slide_drawn(viewer, page):
    """
    A chart whose part is missing ("reading 'c:chartSpace'") and a picture with no image on a
    layout each put the error card up in place of every slide (#48). Only they are left out:
    the chart's slide keeps its other shapes, and the layout its text. Each is marked where
    it would be, as is a shaded box with text, which PPTXjs also throws on. One with no text
    is left out unmarked, as is the layout's empty placeholder, which no slide shows.
    """
    viewer("pptx.html", "unreadable.pptx")
    wait_for_deck(page, 3)
    assert len(page.query_selector_all("#result .slide")) == 3
    assert len(page.query_selector_all("#all_slides_warpper")) == 1
    said = page.text_content("#result").replace(" ", " ")
    for text in ("A chart Gander cannot read", "Beside the chart", "The slide after it",
                 "On a layout with a broken picture", "Drawn by the layout"):
        assert text in said, text
    assert page.query_selector("#result [id^='chart']") is None
    assert missing(page) == [
        (1, "A chart that cannot be shown here", [96, 192, 384, 288]),
        (2, "A shape that cannot be shown here", [480, 192, 288, 96]),
        (3, "A picture that cannot be shown here", [48, 48, 96, 96]),
    ]


# nv.d3's bar chart throws as PPTXjs draws it, once its svg is in, the way an odd chart could
# inside nv.d3. nv.d3 sets window.nv before it fills nv.models, so the models are wrapped as
# they are read, and the chart keeps its axes, which PPTXjs sets before it draws.
CHART_THAT_THROWS = """
(() => {
  let nv;
  Object.defineProperty(window, "nv", {
    configurable: true,
    get: () => nv,
    set: (real) => {
      nv = new Proxy(real, { get: (target, key) => key !== "models" ? target[key]
        : new Proxy(target.models, { get: (models, name) => name !== "multiBarChart" ? models[name]
          : () => Object.assign(() => { throw new Error("a chart nv.d3 cannot draw"); }, models[name]()) }) });
    },
  });
})();
"""


def missing(page):
    """Each box pptx.js put where something is missing: its slide, its sentence, and its place there."""
    return [tuple(box) for box in page.evaluate("""
        [...document.querySelectorAll('#result .vw-missing')].map(box => {
          const slide = box.closest('.slide'), at = box.getBoundingClientRect(), on = slide.getBoundingClientRect();
          return [[...document.querySelectorAll('#result .slide')].indexOf(slide) + 1, box.textContent,
                  [at.left - on.left - slide.clientLeft, at.top - on.top - slide.clientTop, at.width, at.height]
                    .map(Math.round)];
        })""")]


def test_a_chart_that_throws_as_it_is_drawn_is_left_out_and_the_deck_drawn(viewer, page):
    """
    PPTXjs draws its charts with nv.d3 once every slide is built, and a throw there put the
    error card up in place of every slide (#48). The chart is left out and the rest drawn.
    """
    page.add_init_script(CHART_THAT_THROWS)
    viewer("pptx.html", "charted.pptx")
    wait_for_deck(page, 2)
    said = page.text_content("#result")
    for text in ("A chart nv.d3 draws", "Beside the chart", "The slide after it"):
        assert text in said, text
    # What nv.d3 drew before it threw goes, and the chart is marked where it would be
    assert page.query_selector("#result [id^='chart'] svg") is None
    assert missing(page) == [(1, "A chart that cannot be shown here", [96, 192, 384, 288])]


def test_a_picture_or_chart_that_never_draws_is_marked_where_it_would_be(viewer, page):
    """
    A TIFF is a picture no browser draws, a PNG cut short draws nothing either, and PPTXjs
    draws no radar chart. None of them throws, and each was left blank. Each is marked where
    it would be now, and the whole PNG beside them is drawn.
    """
    viewer("pptx.html", "undrawn.pptx")
    wait_for_deck(page, 2)
    page.wait_for_function("() => document.querySelectorAll('#result .vw-missing').length >= 3",
                           timeout=10000)
    assert missing(page) == [
        (1, "A picture in a format that cannot be shown here", [96, 192, 288, 192]),
        (1, "A picture that cannot be shown here", [528, 432, 288, 192]),
        (2, "A chart that cannot be shown here", [96, 192, 384, 288]),
    ]
    assert page.evaluate("[...document.querySelectorAll('#result img')].map(i => i.naturalWidth)") == [60]
    assert "Beside the chart" in page.text_content("#result")


# ---------------------------------------------------------------------------
# Windows metafiles: see metafile.js, and the lines marked Gander, #100 in lib/pptx/pptxjs.js
# ---------------------------------------------------------------------------

METAFILES_DRAWN = """() => [...document.querySelectorAll('#result img')]
    .filter(i => i.getAttribute('src').startsWith('data:image/svg+xml') && i.complete && i.naturalWidth).length"""


def middle_colour(page, img):
    """The colour in the middle of a picture as the page shows it, read off a screenshot of it."""
    shot = Image.open(io.BytesIO(img.screenshot())).convert("RGB")
    return shot.getpixel((shot.width // 2, shot.height // 2))


def test_windows_metafiles_are_drawn_where_they_are_and_those_that_cannot_be_are_marked(viewer, page):
    """
    No browser draws a WMF or an EMF, and each was a box (#100). metafile.js draws each as SVG,
    filled as the file says, and so the picture of an object PowerPoint 2007 kept only in the
    slide's VML drawing, which was drawn as nothing at all. A metafile cut short inside its
    headers keeps its box rather than coming out blank, and so does an object whose picture
    the drawing does not have.
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 2)
    page.wait_for_function(f"() => ({METAFILES_DRAWN})() === 3 && document.querySelectorAll('.vw-missing').length === 2",
                           timeout=15000)
    assert missing(page) == [
        (1, "A picture in a format that cannot be shown here", [528, 432, 288, 192]),
        (2, "An object that cannot be shown here", [528, 192, 288, 192]),
    ]
    drawn = [img for img in page.query_selector_all("#result img")
             if img.get_attribute("src").startswith("data:image/svg+xml")]
    places = [img.evaluate("""i => { const s = i.closest('.slide'), at = i.getBoundingClientRect(), on = s.getBoundingClientRect();
        return [[...document.querySelectorAll('#result .slide')].indexOf(s) + 1,
                [at.left - on.left - s.clientLeft, at.top - on.top - s.clientTop, at.width, at.height].map(Math.round)]; }""")
              for img in drawn]
    assert places == [[1, [96, 192, 288, 192]], [1, [528, 192, 288, 192]], [2, [96, 192, 288, 192]]]
    for img, fill in zip(drawn, [(70, 130, 180), (230, 140, 30), (60, 160, 90)]):
        img.scroll_into_view_if_needed()
        assert near(middle_colour(page, img), fill), (middle_colour(page, img), fill)


def test_a_picture_fill_darkened_to_black_is_drawn_black(viewer, page):
    """
    Formulas saved as pictures are often white on a clear ground, and PowerPoint draws them
    black by taking the picture's brightness to -100% (#100). PPTXjs left the brightness out,
    so they were white on a white slide. The picture comes out black, and its clear ground
    stays clear.
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 3)
    shape = page.evaluate_handle(
        "() => document.querySelectorAll('#result .slide')[2].querySelector('svg pattern image').closest('svg')")
    shape.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(shape.screenshot())).convert("RGB")
    assert near(shot.getpixel((shot.width // 2, shot.height // 2)), (0, 0, 0))
    assert near(shot.getpixel((shot.width // 20, shot.height // 20)), (255, 255, 255))


def test_a_washed_out_picture_fill_is_pale_and_still_there(viewer, page):
    """
    PowerPoint's Washout sets a picture's brightness to +70% and its contrast to -70%. Office
    adds half the brightness before contrast and half after, so the picture is pale but still
    shows, where adding all of it after contrast took the whole picture to white. Its black
    half stays darker than its white half.
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 3)
    shape = page.evaluate_handle(
        "() => [...document.querySelectorAll('#result .slide')[2].querySelectorAll('svg pattern image')][1].closest('svg')")
    shape.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(shape.screenshot())).convert("RGB")
    dark = shot.getpixel((shot.width // 4, shot.height // 2))
    light = shot.getpixel((shot.width * 3 // 4, shot.height // 2))
    assert all(170 < c < 240 for c in dark), dark
    assert all(light[i] - dark[i] >= 10 for i in range(3)), (dark, light)


def test_a_picture_darkened_to_black_on_its_own_is_drawn_black(viewer, page):
    """
    A picture of its own takes its brightness and contrast as a shape's picture fill does:
    a black and white picture at -100% brightness is black all over.
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 3)
    img = page.locator("#result .slide").nth(2).locator("img").element_handle()
    img.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(img.screenshot())).convert("RGB")
    for fx in (0.25, 0.75):
        assert near(shot.getpixel((int(shot.width * fx), shot.height // 2)), (0, 0, 0))


def test_a_cropped_picture_shows_only_the_part_kept_and_fills_its_frame(viewer, page):
    """
    PPTXjs left out a picture's crop, so a cropped picture was drawn whole and squeezed into
    its frame, and Raunak's deck in #100 showed one table twice. Each picture here is four
    coloured quarters, cropped to one, which fills the frame and nothing else shows.
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 4)
    blocks = page.locator("#result .slide").nth(3).locator("img").element_handles()
    assert len(blocks) == 2
    for img, place, kept in zip(blocks, [[96, 192, 288, 192], [528, 192, 288, 192]],
                                [(40, 170, 70), (240, 200, 30)]):
        assert img.evaluate("i => i.closest('.slide') === document.querySelectorAll('#result .slide')[3]")
        block = img.evaluate_handle("i => i.parentNode")
        assert block.evaluate("""b => { const s = b.closest('.slide'), at = b.getBoundingClientRect(), on = s.getBoundingClientRect();
            return [at.left - on.left - s.clientLeft, at.top - on.top - s.clientTop, at.width, at.height].map(Math.round); }""") == place
        block.scroll_into_view_if_needed()
        shot = Image.open(io.BytesIO(block.screenshot())).convert("RGB")
        for fx in (0.08, 0.5, 0.92):
            for fy in (0.08, 0.5, 0.92):
                colour = shot.getpixel((int(shot.width * fx), int(shot.height * fy)))
                assert near(colour, kept), (fx, fy, colour, kept)
    # A shape filled with the picture, cropped to its bottom left quarter
    shape = page.locator("#result .slide").nth(3).locator("svg pattern image").element_handle().evaluate_handle(
        "i => i.closest('svg')")
    shape.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(shape.screenshot())).convert("RGB")
    for fx in (0.08, 0.5, 0.92):
        for fy in (0.08, 0.5, 0.92):
            colour = shot.getpixel((int(shot.width * fx), int(shot.height * fy)))
            assert near(colour, (40, 80, 200)), (fx, fy, colour)


CELL_COLOURS = [(200, 40, 40), (40, 160, 70), (40, 80, 200), (230, 190, 40), (130, 50, 160), (40, 180, 190)]


def table_of_pictures(made, fixture_path, fill):
    """
    deck.pptx with a table of 2 columns and 3 rows of unlike sizes on its first slide, in the
    fallback PowerPoint saves beside a table with formulas. The cells share one picture, which
    has a colour for each of them, and [fill] gives what follows a:blip for a column and a row.
    """
    widths, heights = [2000000, 4000000], [400000, 800000, 600000]
    picture = Image.new("RGB", (600, 180))
    lefts, tops = [0, 200, 600], [0, 40, 120, 180]
    for n, colour in enumerate(CELL_COLOURS):
        row, col = divmod(n, 2)
        picture.paste(colour, (lefts[col], tops[row], lefts[col + 1], tops[row + 1]))
    png = io.BytesIO()
    picture.save(png, "PNG")

    def cell(row, col):
        return ('<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="800"/><a:t> </a:t></a:r></a:p>'
                '</a:txBody><a:tcPr><a:blipFill><a:blip r:embed="rIdCells"/>'
                f'{fill(widths, heights, row, col)}</a:blipFill></a:tcPr></a:tc>')

    rows = "".join(f'<a:tr h="{h}">{cell(r, 0)}{cell(r, 1)}</a:tr>' for r, h in enumerate(heights))
    frame = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
             '<mc:Choice xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" Requires="a14"/>'
             '<mc:Fallback><p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="90" name="Steps"/><p:cNvGraphicFramePr/>'
             '<p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="1000000" y="3000000"/><a:ext cx="6000000" cy="1800000"/></p:xfrm>'
             '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr/>'
             f'<a:tblGrid><a:gridCol w="{widths[0]}"/><a:gridCol w="{widths[1]}"/></a:tblGrid>{rows}</a:tbl>'
             '</a:graphicData></a:graphic></p:graphicFrame></mc:Fallback></mc:AlternateContent>')
    with zipfile.ZipFile(fixture_path("deck.pptx")) as z:
        parts = {part: z.read(part) for part in z.namelist()}
    slide, rels = "ppt/slides/slide1.xml", "ppt/slides/_rels/slide1.xml.rels"
    parts[slide] = parts[slide].replace(b"</p:spTree>", frame.encode() + b"</p:spTree>")
    parts[rels] = parts[rels].replace(
        b"</Relationships>", b'<Relationship Id="rIdCells" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                             b'relationships/image" Target="../media/cells.png"/></Relationships>')
    parts["ppt/media/cells.png"] = png.getvalue()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for part, data in parts.items():
            z.writestr(part, data)
    return made("cells.pptx", out.getvalue())


def share(part):
    """A share of a cell in the thousandths of a percent the format counts in."""
    return round(part * 100000)


def picture_over_the_table(widths, heights, row, col):
    """The picture laid over the whole table, as its edges lie from those of one cell."""
    w, h = widths[col], heights[row]
    return (f'<a:stretch><a:fillRect l="{share(-sum(widths[:col]) / w)}" t="{share(-sum(heights[:row]) / h)}" '
            f'r="{share(-sum(widths[col + 1:]) / w)}" b="{share(-sum(heights[row + 1:]) / h)}"/></a:stretch>')


def own_part_cropped(widths, heights, row, col):
    """The picture cropped to one cell's part of it, which fills the cell."""
    w, h = sum(widths), sum(heights)
    return (f'<a:srcRect l="{share(sum(widths[:col]) / w)}" t="{share(sum(heights[:row]) / h)}" '
            f'r="{share(sum(widths[col + 1:]) / w)}" b="{share(sum(heights[row + 1:]) / h)}"/>'
            '<a:stretch><a:fillRect/></a:stretch>')


@pytest.mark.parametrize("fill", [picture_over_the_table, own_part_cropped])
def test_each_cell_of_a_table_shows_its_own_part_of_a_shared_picture(viewer, page, made, fixture_path, fill):
    """
    PowerPoint saves a table with formulas a second time for programs that cannot draw them, its
    cells filled with one picture of the whole table, each placed to show its own part. PPTXjs
    left the place out, so every such cell showed the picture's top left corner at full size.
    """
    viewer("pptx.html", table_of_pictures(made, fixture_path, fill))
    wait_for_deck(page, 3)
    cells = page.query_selector_all("#result table td")
    assert len(cells) == 6
    for cell, colour in zip(cells, CELL_COLOURS):
        cell.scroll_into_view_if_needed()
        shot = Image.open(io.BytesIO(cell.screenshot())).convert("RGB")
        for fx, fy in ((0.08, 0.15), (0.5, 0.5), (0.92, 0.85)):
            seen = shot.getpixel((int(shot.width * fx), int(shot.height * fy)))
            assert near(seen, colour), (CELL_COLOURS.index(colour), fx, fy, seen)


def test_a_groups_members_are_placed_in_its_own_units_and_no_group_is_outlined(viewer, page):
    """
    A group's members are placed in the group's own units, which PowerPoint maps onto the
    group's place on the slide, and PPTXjs took the two as the same: a member of a group drawn
    in units of a tenth of an inch came out a hundredth of a pixel wide, and one of a group
    moved an inch down stayed where it was. PPTXjs also outlined every group in red, which on
    a deck from PowerPoint 97 framed every slide (#100).
    """
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 5)
    places = page.evaluate("""() => {
        const s = document.querySelectorAll('#result .slide')[4], on = s.getBoundingClientRect();
        return ['Member 1', 'Member 2'].map(n => { const at = s.querySelector(`svg[_name="${n}"]`).getBoundingClientRect();
            return [at.left - on.left - s.clientLeft, at.top - on.top - s.clientTop, at.width, at.height].map(Math.round); });
    }""")
    assert places == [[240, 288, 144, 96], [528, 288, 144, 96]]
    outlined = page.evaluate("""() => [...document.querySelectorAll('#result .group')]
        .filter(g => parseFloat(getComputedStyle(g).borderTopWidth) > 0).length""")
    assert outlined == 0


def test_an_equation_and_an_object_in_a_moved_group_are_placed_with_the_rest_of_it(viewer, page, made, fixture_path):
    """
    An equation's picture is in an AlternateContent's fallback and an embedded object's inside
    its frame, and neither was taken into the slide's units with the group's other members, so
    both were left where the group would be unmoved, apart from the diagram they belong to.
    """
    ns = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    place = '<a:off x="{0}" y="1828800"/><a:ext cx="914400" cy="914400"/>'
    pic = ('<p:pic><p:nvPicPr><p:cNvPr id="{0}" name="{1}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill>'
           '<a:blip r:embed="rId9"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm>{2}</a:xfrm>'
           '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
    equation = (f'<mc:AlternateContent {ns}><mc:Choice Requires="a14"/><mc:Fallback>'
                + pic.format(61, "Equation", place.format(5029200)) + '</mc:Fallback></mc:AlternateContent>')
    held = (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="62" name="Object"/><p:cNvGraphicFramePr/><p:nvPr/>'
            f'</p:nvGraphicFramePr><p:xfrm>{place.format(6858000)}</p:xfrm><a:graphic><a:graphicData '
            f'uri="http://schemas.openxmlformats.org/presentationml/2006/ole"><mc:AlternateContent {ns}>'
            '<mc:Choice Requires="v"/><mc:Fallback><p:oleObj progId="Equation.3">'
            + pic.format(63, "Object", place.format(6858000))
            + '</p:oleObj></mc:Fallback></mc:AlternateContent></a:graphicData></a:graphic></p:graphicFrame>')
    end = "</p:sp></p:grpSp></p:spTree>"
    deck = rewritten(fixture_path("metafiles.pptx"), {
        "ppt/slides/slide5.xml": lambda xml: xml.replace(end, "</p:sp>" + equation + held + "</p:grpSp></p:spTree>"),
        "ppt/slides/_rels/slide5.xml.rels": lambda xml: xml.replace("</Relationships>",
            '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"'
            ' Target="../media/image4.png"/></Relationships>'),
    })
    viewer("pptx.html", made("grouped.pptx", deck))
    wait_for_deck(page, 5)
    places = page.evaluate("""() => {
        const s = document.querySelectorAll('#result .slide')[4], on = s.getBoundingClientRect();
        return [...s.querySelectorAll('img')].map(i => { const at = i.getBoundingClientRect();
            return [at.left - on.left - s.clientLeft, at.top - on.top - s.clientTop, at.width, at.height].map(Math.round); });
    }""")
    # The group is moved an inch down, and so is everything in it
    assert places == [[528, 288, 96, 96], [720, 288, 96, 96]]


def test_a_metafile_fills_a_frame_of_another_shape(viewer, page, made, fixture_path):
    """PowerPoint stretches a picture to its frame. A WMF kept its own shape in the middle of it."""
    deck = rewritten(fixture_path("metafiles.pptx"), {
        "ppt/slides/slide1.xml": lambda xml: xml.replace('<a:ext cx="2743200" cy="1828800"/>',
                                                         '<a:ext cx="2743200" cy="457200"/>', 1)})
    viewer("pptx.html", made("stretched.pptx", deck))
    wait_for_deck(page, 2)
    page.wait_for_function(f"() => ({METAFILES_DRAWN})() === 3", timeout=15000)
    img = page.query_selector("#result img[src^='data:image/svg+xml']")
    img.scroll_into_view_if_needed()
    shot = Image.open(io.BytesIO(img.screenshot())).convert("RGB")
    for fx in (0.05, 0.5, 0.95):
        assert near(shot.getpixel((int(shot.width * fx), shot.height // 2)), (70, 130, 180)), fx


@pytest.mark.parametrize("withheld", ["metafile.mjs", "lib/emf/browser.mjs"])
def test_a_metafile_keeps_its_box_where_the_engine_cannot_draw_it(viewer, page, withheld):
    """
    On a WebView below Chromium 80 emf-converter cannot load, and below 63 neither can the
    module that loads it. Each metafile then keeps its box, as before #100, and the deck is
    drawn: no error card, which a parser's complaint reaching window.onerror would put up.
    Withholding the file is how a failed load looks from the page.
    """
    page.route(f"**/assets/viewer/{withheld}", lambda route: route.fulfill(status=404, body=""))
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 2)
    page.wait_for_function("() => document.querySelectorAll('.vw-missing').length === 5", timeout=15000)
    assert missing(page) == [
        (1, "A picture in a format that cannot be shown here", [96, 192, 288, 192]),
        (1, "A picture in a format that cannot be shown here", [528, 192, 288, 192]),
        (1, "A picture in a format that cannot be shown here", [528, 432, 288, 192]),
        (2, "A picture in a format that cannot be shown here", [96, 192, 288, 192]),
        (2, "An object that cannot be shown here", [528, 192, 288, 192]),
    ]
    assert page.query_selector(".vw-error") is None


def test_an_engine_without_import_keeps_the_box_and_the_deck(viewer, page):
    """
    Below Chromium 63 there is no import(), and metafile.js does not try one there: it never
    adds the module, so nothing is asked for and each metafile keeps its box. Promise's
    finally, which came in the same release, is how it tells.
    """
    page.add_init_script("delete Promise.prototype.finally")
    asked = []
    page.on("request", lambda r: asked.append(r.url) if "metafile.mjs" in r.url or "/lib/emf/" in r.url else None)
    viewer("pptx.html", "metafiles.pptx")
    wait_for_deck(page, 2)
    page.wait_for_function("() => document.querySelectorAll('.vw-missing').length === 5", timeout=15000)
    assert asked == []
    assert page.query_selector(".vw-error") is None


def test_a_deck_without_a_metafile_never_loads_the_library(viewer, page):
    """emf-converter is 210 KB of script, loaded only for a deck that has a metafile."""
    asked = []
    page.on("request", lambda r: asked.append(r.url) if "metafile.mjs" in r.url or "/lib/emf/" in r.url else None)
    viewer("pptx.html", "slices.pptx")
    wait_for_deck(page, 2)
    assert asked == []


# ---------------------------------------------------------------------------
# Pies and doughnuts: see the lines marked Gander, #86 in lib/pptx/pptxjs.js
# ---------------------------------------------------------------------------

SLICES = """
[...document.querySelectorAll("#result [id^='chart']")].map(chart => {
  const paths = [...chart.querySelectorAll('.nv-slice path')];
  return {
    fills: paths.map(p => getComputedStyle(p).fill),
    arcs: paths.map(p => (p.getAttribute('d').match(/A/g) || []).length),
    legend: [...chart.querySelectorAll('.nv-legend-text')].map(t => t.textContent),
    labels: [...chart.querySelectorAll('.nv-pieLabels text')].map(t => t.textContent).filter(Boolean),
  };
})"""


def rgb(hex_colour):
    return "rgb({}, {}, {})".format(*(int(hex_colour[i:i + 2], 16) for i in (0, 2, 4)))


def test_a_pie_and_a_doughnut_are_drawn_with_their_names_and_colours(viewer, page, fixture_path):
    """
    PPTXjs drew no doughnut, and named a pie's slices by their numbers in nv.d3's own colours
    (#86). The doughnut is drawn with its hole and both are named by their categories, an
    ampersand and all. A slice with a fill of its own keeps it, and one without takes the
    theme's accents in turn. Each shows the labels its chart asks for: percentages on the pie,
    and none on the doughnut.
    """
    with zipfile.ZipFile(fixture_path("slices.pptx")) as deck:
        theme = deck.read("ppt/theme/theme1.xml").decode()
    accents = [re.search(rf'<a:accent{n}><a:srgbClr val="(\w{{6}})"', theme).group(1) for n in (1, 2, 3)]
    viewer("pptx.html", "slices.pptx")
    wait_for_deck(page, 2)
    # nv.d3 eases each slice in over 500 ms, and the labels follow it
    page.wait_for_function(f"() => ({SLICES}).every(c => c.fills.length === 3)"
                           f" && ({SLICES})[0].labels.length === 3", timeout=10000)
    pie, doughnut = page.evaluate(SLICES)
    assert pie["legend"] == ["North", "South", "East"]
    assert pie["fills"] == [rgb(a) for a in accents]
    assert pie["arcs"] == [1, 1, 1]
    assert pie["labels"] == ["60%", "30%", "10%"]
    assert doughnut["legend"] == ["Plant & Machines", "Premises", "Vehicle"]
    assert doughnut["fills"] == [rgb(c) for c in ("0F172A", "0891B2", "F59E0B")]
    assert doughnut["arcs"] == [2, 2, 2]
    assert doughnut["labels"] == []
    assert missing(page) == []


# ---------------------------------------------------------------------------
# Bar charts: see the tenth change in docs/VENDORED.md
# ---------------------------------------------------------------------------

# Each chart's bars, by series, as [left, top, width, height], its categories in the order they
# are drawn, from the left or from the top, its value axis's labels, the widest of its category
# names and where its plot starts, and whether it has nv.d3's switch between side by side and
# stacked. nv.d3 puts "nv-bar" on the rect of a column and on the g around the rect of a bar
# across.
BARS = """
[...document.querySelectorAll("#result [id^='chart']")].map(chart => ({
  across: chart.querySelector('.nv-multiBarHorizontalChart') !== null,
  bars: [...chart.querySelectorAll('.nv-group')].map(g => [...g.querySelectorAll('.nv-bar rect, rect.nv-bar')]
    .map(r => { const b = r.getBoundingClientRect(); return [b.left, b.top, b.width, b.height].map(Math.round); })),
  categories: [...chart.querySelectorAll('.nv-x .tick')]
    .map(t => [t.getBoundingClientRect().top + t.getBoundingClientRect().left, t.textContent])
    .sort((a, b) => a[0] - b[0]).map(t => t[1]),
  values: [...chart.querySelectorAll('.nv-y .tick text')].map(t => t.textContent),
  labels: [...chart.querySelectorAll('.nv-y text')].map(t => [t.textContent, t.getBoundingClientRect().top]),
  names: Math.max(...[...chart.querySelectorAll('.nv-x .tick text')].map(t => t.getBoundingClientRect().width)),
  plot: chart.querySelector('.nv-barsWrap').getBoundingClientRect().left - chart.getBoundingClientRect().left,
  left: chart.getBoundingClientRect().left,
  width: chart.getBoundingClientRect().width,
  names_left: Math.min(...[...chart.querySelectorAll('.nv-x .tick text')].map(t => t.getBoundingClientRect().left))
    - chart.getBoundingClientRect().left,
  switch: chart.querySelectorAll('.nv-controlsWrap .nv-series').length,
  legend: [...chart.querySelectorAll('.nv-legend-text')].map(t => t.textContent),
}))"""


def bar_charts(page):
    """bars.pptx's charts, once nv.d3 has eased each bar into place, which takes it 500 ms."""
    wait_for_deck(page, 9)
    page.wait_for_timeout(1000)
    return page.evaluate(BARS)


def test_a_bar_chart_is_drawn_across_or_up_and_stacked_as_the_deck_says(viewer, page):
    """
    PPTXjs read a bar chart's series and nothing else of it, so bars across, stacked bars and
    bars stacked to 100% all came out as columns side by side, under nv.d3's switch between
    side by side and stacked. Each is now drawn as its deck says, without the switch. Bars
    across list their first category at the foot, as PowerPoint does.
    """
    viewer("pptx.html", "bars.pptx")
    across, stacked, across_stacked, shares = bar_charts(page)[:4]
    assert [c["across"] for c in (across, stacked, across_stacked, shares)] == [True, False, True, False]
    assert [c["switch"] for c in (across, stacked, across_stacked, shares)] == [0, 0, 0, 0]
    assert across["categories"] == ["East", "South", "North"]
    assert across_stacked["categories"] == ["East", "South", "North"]
    assert stacked["categories"] == ["North", "South", "East"]

    # Side by side: each category's two bars lie one beside the other
    visits, calls = across["bars"]
    assert len(visits) == len(calls) == 3
    assert all(v[1] != c[1] for v, c in zip(visits, calls))
    # Stacked: each category's two bars share a line, one running on from the other
    visits, calls = stacked["bars"]
    assert all(v[0] == c[0] and abs(v[1] - (c[1] + c[3])) <= 1 for v, c in zip(visits, calls))
    visits, calls = across_stacked["bars"]
    assert all(v[1] == c[1] and abs(c[0] - (v[0] + v[2])) <= 1 for v, c in zip(visits, calls))
    # Stacked to 100%: every category is as tall as the axis's 100%
    visits, calls = shares["bars"]
    heights = [v[3] + c[3] for v, c in zip(visits, calls)]
    assert max(heights) - min(heights) <= 1
    assert shares["values"][-1] == "100%"
    assert missing(page) == []


def category_bars(chart):
    """A bar chart's bars by category from the top, then by series: [[width, height], ...]."""
    rows = sorted(zip(*chart["bars"]), key=lambda row: row[0][1])
    return [[b[2:] for b in row] for row in rows]


def test_a_stacked_chart_with_an_empty_cell_or_an_na_is_drawn_whole(viewer, page):
    """
    A cell left empty has no point in a series, so a later series came out shorter than the
    others, and nv.d3 could not stack them: the whole chart was left out. Every series has a
    point for each category, 0 where a cell is empty or #N/A, and the categories stay in order.
    """
    viewer("pptx.html", "bars.pptx")
    gaps = bar_charts(page)[4]
    assert gaps["across"] and gaps["categories"] == ["East", "South", "North"]
    # Visits are 1, 2 and 3; Calls are 3, empty and #N/A, for North, South and East
    east, south, north = category_bars(gaps)
    assert [bar[0] > 0 for bar in east] == [True, False]
    assert [bar[0] > 0 for bar in south] == [True, False]
    assert [bar[0] > 0 for bar in north] == [True, True]
    assert east[0][0] > south[0][0] > north[0][0] > 0


def test_a_chart_stacked_to_100_divides_by_the_absolute_values(viewer, page):
    """3 and -1 are 75% and -25% of a category, not 150% and -50% of the 2 they add up to."""
    viewer("pptx.html", "bars.pptx")
    negative = bar_charts(page)[5]
    up, down = negative["bars"]
    # The pixels to a percent, from the value axis's labels, which reach from -75% to 75%
    labels = sorted((float(text.rstrip("%")), y) for text, y in negative["labels"] if text)
    assert [value for value, _ in labels] == [-75, 0, 75]
    per_percent = (labels[0][1] - labels[-1][1]) / 150
    shares = [[round(b[3] / per_percent) for b in series] for series in (up, down)]
    # Gain is 3 and -1, Loss is 1 and -3, None is 0 and 0, from the left
    assert shares == [[75, 25, 0], [25, 75, 0]]
    assert max(abs(float(v.rstrip("%"))) for v in negative["values"]) <= 100


def test_bars_across_leave_room_for_long_names_and_draw_an_ampersand_as_one(viewer, page):
    """
    The names of bars across came out cut off at the left, "Research and development" as
    "velopment", and in the XML's own spelling, "Research &amp; development".
    """
    viewer("pptx.html", "bars.pptx")
    long = bar_charts(page)[6]
    assert long["names"] > 120
    assert long["names_left"] >= 0
    assert long["plot"] >= long["names"]
    assert long["categories"] == ["General and administrative", "Sales and marketing", "Research & development"]
    assert long["legend"] == ["Budget", "Spent & owed"]


@pytest.mark.parametrize("fixture, name, slides, at, mark", [
    ("bars.pptx", "Spent &amp; owed", 9, 6, ".nv-series-1 .nv-bar"),
    ("bars.pptx", "Research &amp; development", 9, 6, ".nv-series-1 .nv-bar:last-child"),
    ("slices.pptx", "Plant &amp; Machines", 2, 1, ".nv-slice"),
    ("combos.pptx", "What last year came to", 9, 8, ".vw-line-1 .vw-hit"),
])
def test_a_charts_names_are_text_in_the_box_a_tapped_point_opens(viewer, page, made, fixture_path, fixture, name, slides, at, mark):
    """
    nv.d3 writes a point's names into its box as HTML, so a name in a crafted deck could put
    markup over the page, and a style of its own hid every slide.
    """
    with zipfile.ZipFile(fixture_path(fixture)) as deck:
        part = next(n for n in deck.namelist() if n.startswith("ppt/charts/chart") and name in deck.read(n).decode())
    crafted = "R&amp;D &lt;style&gt;.slide{display:none!important}&lt;/style&gt;"
    viewer("pptx.html", made("crafted.pptx", rewritten(fixture_path(fixture), {part: lambda xml: xml.replace(name, crafted)})))
    wait_for_deck(page, slides)
    page.wait_for_timeout(1000)
    chart = page.locator("#result [id^='chart']").nth(at)
    chart.scroll_into_view_if_needed()
    # The first category of bars across is the last bar, at the foot
    chart.locator(mark).first.dispatch_event("mouseover")
    page.wait_for_function("() => [...document.querySelectorAll('.nvtooltip')].some(t => t.textContent.includes('R&D <style>'))",
                           timeout=5000)
    assert page.evaluate("() => document.querySelectorAll('.nvtooltip style').length") == 0
    assert page.locator("#result .slide").first.evaluate("s => getComputedStyle(s).display") != "none"


def test_a_narrow_chart_with_a_long_name_keeps_its_bars_and_cuts_the_name_short(viewer, page):
    """
    A name of 79 characters took all of a chart 4 inches wide, and no bar was drawn. The margin
    now stops at half the chart's width, and a name too long for the room left ends in an ellipsis.
    """
    viewer("pptx.html", "bars.pptx")
    narrow = bar_charts(page)[8]
    assert narrow["across"]
    drawn = [bar for series in narrow["bars"] for bar in series]
    assert len(drawn) == 4 and all(bar[2] > 0 and bar[3] > 0 for bar in drawn)
    # Every bar lies inside the chart, which the margin would push them out of
    assert all(narrow["left"] <= bar[0] and bar[0] + bar[2] <= narrow["left"] + narrow["width"] + 1
               for bar in drawn)
    assert narrow["plot"] <= narrow["width"] / 2 + 1
    names = [name for name in narrow["categories"] if name != "Sales"]
    assert len(names) == 1 and names[0].endswith("\u2026") and len(names[0]) < 79
    assert narrow["names_left"] >= 0 and narrow["names"] <= narrow["plot"]


def test_bars_across_over_dates_in_reverse_list_the_first_date_at_the_top(viewer, page):
    """A reversed date axis is c:dateAx, where a reversed category axis is c:catAx."""
    viewer("pptx.html", "bars.pptx")
    reverse = bar_charts(page)[7]
    assert reverse["across"]
    assert reverse["categories"] == sorted(reverse["categories"])
    visits = sorted(reverse["bars"][0], key=lambda b: b[1])
    # Visits are 1, 3 and 2 from the first date, drawn from the top
    assert [round(b[2] / visits[0][2], 1) for b in visits] == [1.0, 3.0, 2.0]


@pytest.mark.parametrize("name", ["deck.pptx", "charted.pptx", "slices.pptx", "bars.pptx"])
def test_a_deck_drawn_whole_has_no_box(viewer, page, name):
    """A box goes only where something is missing: none on a deck whose pictures and chart draw."""
    viewer("pptx.html", name)
    wait_for_deck(page, 2)
    page.wait_for_function("() => [...document.querySelectorAll('#result img')].every(i => i.complete)")
    if name != "deck.pptx":
        assert page.query_selector("#result [id^='chart'] svg") is not None
    assert missing(page) == []


# ---------------------------------------------------------------------------
# What a slide is drawn on: see #result .slide in pptx.html
# ---------------------------------------------------------------------------

def ground(page, n):
    """The commonest colour near slide [n]'s bottom right corner, where nothing is drawn."""
    slide = page.query_selector_all("#result .slide")[n]
    shot = Image.open(io.BytesIO(slide.screenshot())).convert("RGB")
    patch = shot.crop((shot.width - 120, shot.height - 80, shot.width - 40, shot.height - 30))
    return max(patch.getcolors(1 << 16))[1]


def test_a_slide_with_no_background_is_white(viewer, page):
    """PowerPoint draws it on white, where PPTXjs drew it see-through on the page's grey (#53)."""
    viewer("pptx.html", "grounds.pptx")
    wait_for_deck(page, 3)
    assert ground(page, 1) == (255, 255, 255)


def test_a_background_pptxjs_cannot_draw_is_not_see_through(viewer, page):
    """A pattern on the master, as on the deck in #53. It comes out light, not the page's grey."""
    viewer("pptx.html", "grounds.pptx")
    wait_for_deck(page, 3)
    colour = ground(page, 0)
    assert min(colour) >= 0xE0, colour


def test_a_slide_keeps_its_own_background(viewer, page):
    viewer("pptx.html", "grounds.pptx")
    wait_for_deck(page, 3)
    colour = ground(page, 2)
    assert all(abs(a - b) <= 4 for a, b in zip(colour, (0x1F, 0x38, 0x64))), colour


# ---------------------------------------------------------------------------
# Pictures, which PPTXjs writes out as data: URLs: see base64ArrayBuffer in lib/pptx/pptxjs.js
# ---------------------------------------------------------------------------

def photo(size, comment=0):
    """A JPEG of noise, which compresses about as badly as a photo, made [comment] bytes longer."""
    noise = Image.frombytes("RGB", (size, size), random.Random(size).randbytes(size * size * 3))
    out = io.BytesIO()
    noise.save(out, "JPEG", quality=90, **({"comment": b"x" * comment} if comment else {}))
    return out.getvalue()


def deck_with_pictures(made, fixture_path, name, pictures, copies=1, slides=(1,)):
    """
    deck.pptx with [pictures] added to each of [slides], each one [copies] times. The copies
    point at one part, so the file stays small while PPTXjs still encodes each one.
    """
    with zipfile.ZipFile(fixture_path("deck.pptx")) as z:
        parts = {part: z.read(part) for part in z.namelist()}
    image = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
    for i, data in enumerate(pictures):
        parts[f"ppt/media/picture{i}.jpeg"] = data
    for s in slides:
        rels = parts[f"ppt/slides/_rels/slide{s}.xml.rels"].decode()
        rels = rels.replace("</Relationships>", "".join(
            f'<Relationship Id="rIdPicture{i}" Type="{image}" Target="../media/picture{i}.jpeg"/>'
            for i in range(len(pictures))) + "</Relationships>")
        pics = []
        for i in range(len(pictures)):
            for _ in range(copies):
                n = len(pics)
                pics.append(
                    f'<p:pic><p:nvPicPr><p:cNvPr id="{100 + n}" name="Picture {n}"/><p:cNvPicPr/>'
                    f'<p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rIdPicture{i}"/>'
                    '<a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm>'
                    f'<a:off x="{n % 8 * 1100000}" y="{2700000 + n // 8 % 4 * 1000000}"/>'
                    '<a:ext cx="1000000" cy="1000000"/></a:xfrm><a:prstGeom prst="rect">'
                    '<a:avLst/></a:prstGeom></p:spPr></p:pic>')
        slide = parts[f"ppt/slides/slide{s}.xml"].decode()
        parts[f"ppt/slides/slide{s}.xml"] = slide.replace(
            "</p:spTree>", "".join(pics) + "</p:spTree>").encode()
        parts[f"ppt/slides/_rels/slide{s}.xml.rels"] = rels.encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for part, data in parts.items():
            z.writestr(part, data)
    return made(name, out.getvalue())


def test_a_picture_is_written_out_byte_for_byte(viewer, page, made, fixture_path):
    """
    Pictures whose lengths leave 0, 1 and 2 over when cut into threes, two of them longer than
    the 32 KB pieces the encoder takes at a time and one shorter, against Python's base64.
    """
    pictures = [next(p for p in (photo(300, n) for n in (1, 2, 3)) if len(p) % 3 == left)
                for left in (0, 1, 2)] + [photo(24)]
    assert min(len(p) for p in pictures[:3]) > 2 * 0x8000 and len(pictures[3]) < 0x8000
    viewer("pptx.html", deck_with_pictures(made, fixture_path, "pictures.pptx", pictures))
    wait_for_deck(page, 3)
    written = page.eval_on_selector_all("#result img", "all => all.map(i => i.getAttribute('src'))")
    assert sorted(written) == sorted(
        "data:image/jpeg;base64," + base64.b64encode(p).decode() for p in pictures)


def test_a_deck_of_photos_opens_on_a_small_javascript_heap(launch_browser, server, made, fixture_path):
    """
    A phone with little memory gives the renderer a small JavaScript heap. For these 38 MB of
    photos upstream's encoder needed about 480 MB of it and Gander's about 120, so the cap sits
    halfway between, where upstream's crashes the renderer.
    """
    deck = deck_with_pictures(made, fixture_path, "photos.pptx", [photo(1000)], copies=14,
                              slides=(1, 2, 3))
    browser = launch_browser(args=["--js-flags=--max-old-space-size=240"])
    try:
        page = browser.new_page(viewport={"width": 360, "height": 640})
        crashed = []
        page.on("crash", lambda _: crashed.append(True))
        server.show(deck)
        page.goto(server.url("pptx.html"))
        try:
            page.wait_for_function(
                "() => document.querySelectorAll('#result img').length >= 42"
                " || document.querySelector('.vw-error')",
                timeout=60000,
            )
        except PlaywrightError:
            assert not crashed, "the renderer crashed, out of memory"
            raise
        assert page.query_selector(".vw-error") is None, status_text(page)
    finally:
        browser.close()


def test_a_font_name_cannot_carry_markup_or_styles_onto_the_slide(viewer, page, made, fixture_path):
    """PPTXjs writes a run's font name into a quoted style attribute as the deck gives it. Its runs are sapn elements."""
    name = "Arial;position:fixed;inset:0&apos;&gt;&lt;img src=x class=&apos;vw-bad"
    deck = deck_changed(made, fixture_path, "font.pptx", lambda xml: xml.replace(
        '<a:rPr sz="2400"/><a:t>A circle', f'<a:rPr sz="2400"><a:latin typeface="{name}"/></a:rPr><a:t>A circle', 1
    ).replace(
        '<a:rPr sz="2400"/><a:t>An arrowhead',
        '<a:rPr sz="2400"><a:latin typeface="Times New Roman"/></a:rPr><a:t>An arrowhead', 1))
    viewer("pptx.html", deck)
    wait_for_deck(page, 2)
    assert page.evaluate("() => document.querySelectorAll('#result img.vw-bad, #result img[src=x]').length") == 0
    assert page.evaluate(
        "() => [...document.querySelectorAll('#result *')].every(e => getComputedStyle(e).position !== 'fixed')")
    family = page.evaluate(
        "() => [...document.querySelectorAll('#result sapn')].find(e => e.textContent.startsWith('An arrowhead'))"
        ".style.fontFamily")
    assert "Times New Roman" in family


# ---------------------------------------------------------------------------
# Combo charts, columns with a line: see the eleventh change in docs/VENDORED.md
# ---------------------------------------------------------------------------

# Each chart's columns, as [middle, top], by series; its lines' points, as [x, y], and whether
# each has a gap; its areas' tops; the names along each value axis, as [text, y], and where
# across each stands; its legend's names and their rows; where its plot starts and its legend
# ends; and whether nv.d3 said it had no data
COMBO = """
[...document.querySelectorAll("#result [id^='chart']")].map(chart => {
  const at = e => { const b = e.getBoundingClientRect(); return [Math.round(b.left + b.width / 2), Math.round(b.top)]; };
  const centre = e => { const b = e.getBoundingClientRect(); return [Math.round(b.left + b.width / 2), Math.round(b.top + b.height / 2)]; };
  const ticks = s => [...chart.querySelectorAll(s + ' .tick text')].map(t => [t.textContent, centre(t)[1]]);
  const across = s => { const t = [...chart.querySelectorAll(s + ' .tick text')].map(t => centre(t)[0]); return t.length ? Math.min(...t) : null; };
  const wrap = chart.querySelector('g.nv-multiBarWithLegend');
  return {
    columns: [...chart.querySelectorAll('.nv-barsWrap .nv-group')].map(g => [...g.querySelectorAll('rect.nv-bar')].map(at)),
    lines: [...chart.querySelectorAll('.vw-line')].map(g => ({
      points: [...g.querySelectorAll('circle.vw-point')].map(centre),
      gap: (g.querySelector('path').getAttribute('d').match(/M/g) || []).length > 1,
      stroke: g.querySelector('path').style.stroke,
    })),
    areas: [...chart.querySelectorAll('.vw-area')].map(a => Math.round(a.getBoundingClientRect().top)),
    areasFirst: !!chart.querySelector('.vw-areas') && !!(chart.querySelector('.vw-areas').compareDocumentPosition(chart.querySelector('.nv-barsWrap')) & Node.DOCUMENT_POSITION_FOLLOWING),
    left: ticks('.nv-y'),
    right: ticks('.vw-y2'),
    leftX: across('.nv-y'),
    rightX: across('.vw-y2'),
    legend: [...chart.querySelectorAll('.nv-legend-text')].map(t => t.textContent),
    rows: new Set([...chart.querySelectorAll('.nv-legend .nv-series')].map(s => Math.round(s.getBoundingClientRect().top))).size,
    legendFoot: chart.querySelector('.nv-legendWrap').getBoundingClientRect().bottom,
    plotTop: wrap ? chart.querySelector('svg').getBoundingClientRect().top + wrap.transform.baseVal.consolidate().matrix.f : null,
    noData: !!chart.querySelector('.nv-noData'),
  };
})"""


def value_at(axis, value):
    """Where a value falls on an axis, from the two farthest of its labels: [[text, y], ...]."""
    marks = sorted((float(text.replace(",", "")), y) for text, y in axis if text)
    (low, low_y), (high, high_y) = marks[0], marks[-1]
    return low_y + (value - low) * (high_y - low_y) / (high - low)


def combos(page):
    """combos.pptx's charts, once they have settled."""
    wait_for_deck(page, 9)
    page.wait_for_timeout(1000)
    return page.evaluate(COMBO)


def tap_legend(page, chart, name):
    """A tap on the legend entry of a series by its name, in the chart-th chart."""
    page.locator("#result [id^='chart']").nth(chart).locator(".nv-legend .nv-series", has_text=name).dispatch_event("click")


def test_a_combo_chart_draws_its_columns_and_its_line(viewer, page):
    """
    PowerPoint's combo chart, columns with a line, has a group for each, and PPTXjs drew only
    the last: the columns went and the line was left. The columns are drawn, and the line over
    them, each point at the middle of its category, at its value on the columns' axis, which
    stretches to take it in. The legend names the line after the columns.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[0]
    visits, calls = chart["columns"]
    assert len(visits) == len(calls) == 3
    (line,) = chart["lines"]
    assert len(line["points"]) == 3 and not line["gap"]
    # Each point stands over the middle of its category, between its two columns
    for (x, _), v, c in zip(line["points"], visits, calls):
        assert abs(x - (v[0] + c[0]) / 2) <= 2
    # Target is 2, 2 and 4, and the axis reaches it
    for (_, y), value in zip(line["points"], (2, 2, 4)):
        assert abs(y - value_at(chart["left"], value)) <= 2
    assert chart["right"] == []
    assert chart["legend"] == ["Visits", "Calls", "Target"]
    # In a colour of its own, the next after the columns', as nv.d3 colours a third series
    assert line["stroke"] == "rgb(255, 127, 14)"
    assert missing(page) == []


def test_a_combo_charts_line_on_an_axis_of_its_own_gets_one_at_the_right(viewer, page):
    """
    Visits run to 300 and Share to 0.5, so Share has an axis of its own, which PowerPoint puts
    at the right. Drawn on the columns' axis it would lie flat along the foot.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[1]
    (visits,) = chart["columns"]
    (line,) = chart["lines"]
    assert chart["right"], "no axis at the right"
    assert chart["rightX"] > visits[-1][0] > chart["leftX"]
    assert max(float(t) for t, _ in chart["right"] if t) < 1
    for (x, y), column, value in zip(line["points"], visits, (0.2, 0.5, 0.3)):
        assert abs(x - column[0]) <= 2
        assert abs(y - value_at(chart["right"], value)) <= 2
    # The columns keep their own axis, which a line of fractions does not stretch
    assert abs(visits[1][1] - value_at(chart["left"], 300)) <= 2
    assert chart["legend"] == ["Visits", "Share"]


def test_a_combo_charts_line_runs_across_an_na_and_leaves_a_gap_at_a_blank(viewer, page):
    """
    Target is 2, #N/A, 4, a blank cell and 3. Office draws a line on across an #N/A, and leaves
    a gap at a blank cell where the chart says so, as PowerPoint's own charts do.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[2]
    (line,) = chart["lines"]
    assert len(line["points"]) == 3
    # One run from North to East, over South, and Centre on its own after the gap
    assert line["gap"]
    visits = chart["columns"][0]
    assert [x for x, _ in line["points"]] == [visits[0][0], visits[2][0], visits[4][0]]


def test_a_combo_chart_can_draw_an_na_as_a_blank_and_a_blank_as_0(viewer, page):
    """
    The same line, in a chart told to draw an #N/A as a blank cell, as Office 2019 can be,
    and a blank cell as 0: both are points at 0, with no gap.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[3]
    (line,) = chart["lines"]
    assert len(line["points"]) == 5 and not line["gap"]
    for (_, y), value in zip(line["points"], (2, 0, 4, 0, 3)):
        assert abs(y - value_at(chart["left"], value)) <= 2


def test_a_combo_chart_with_columns_on_both_axes_draws_the_first_and_its_line(viewer, page):
    """
    Columns on each axis come as two groups of columns, which PPTXjs read as none, so the
    chart said it had no data. The first group is drawn, and the line with it.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[4]
    assert not chart["noData"]
    (visits,) = chart["columns"]
    assert len(visits) == 3
    (line,) = chart["lines"]
    assert len(line["points"]) == 3
    assert chart["legend"] == ["Visits", "Target"]


def test_a_combo_chart_with_its_columns_on_the_right_axis_puts_the_lines_at_the_left(viewer, page):
    """
    Columns on the second axis, at the right, and a line on the first, at the left. Both
    axes were put at the right, the line's on its far side, as if the columns' were the first.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[5]
    (visits,) = chart["columns"]
    (line,) = chart["lines"]
    assert chart["leftX"] > visits[-1][0], "the columns' axis is not at the right"
    assert chart["rightX"] < visits[0][0], "the line's axis is not at the left"
    for (_, y), value in zip(line["points"], (0.2, 0.5, 0.3)):
        assert abs(y - value_at(chart["right"], value)) <= 2
    assert abs(visits[1][1] - value_at(chart["left"], 300)) <= 2


def test_a_combo_charts_line_on_a_hidden_axis_of_its_own_keeps_its_scale(viewer, page):
    """The deck hides the line's own axis: no axis is drawn for it, and the line keeps its scale."""
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[6]
    assert chart["right"] == []
    (line,) = chart["lines"]
    foot = value_at(chart["left"], 0)
    (_, low), (_, high), _ = line["points"]
    # 0.5 stands two and a half times as high as 0.2, and not along the foot
    assert foot - high > 100
    assert abs((foot - high) / (foot - low) - 2.5) < 0.1


def test_a_combo_charts_area_is_drawn_behind_its_columns(viewer, page):
    """Columns with an area: the area is drawn, behind the columns as Office draws it, up to 4."""
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[7]
    assert len(chart["columns"][0]) == 3
    (top,) = chart["areas"]
    assert chart["areasFirst"]
    assert abs(top - value_at(chart["left"], 4)) <= 2
    assert chart["legend"] == ["Visits", "Plan"]


def test_a_combo_charts_legend_of_two_rows_stays_above_the_plot(viewer, page):
    """
    nv.d3 made room above the plot for the columns' names alone, so when the lines' names took
    the legend to a second row it ran over the top of the plot.
    """
    viewer("pptx.html", "combos.pptx")
    chart = combos(page)[8]
    assert len(chart["legend"]) == 4
    assert chart["rows"] >= 2
    assert chart["legendFoot"] <= chart["plotTop"] + 1


def test_a_combo_charts_columns_come_back_when_the_last_is_hidden(viewer, page):
    """
    nv.d3 brings a chart's series back when the last is hidden, and counted the line among
    them, so hiding both columns left none, and the line lost its categories and went too.
    """
    viewer("pptx.html", "combos.pptx")
    combos(page)
    tap_legend(page, 0, "Visits")
    tap_legend(page, 0, "Calls")
    page.wait_for_timeout(1000)
    chart = page.evaluate(COMBO)[0]
    visits, calls = chart["columns"]
    assert len(visits) == len(calls) == 3
    (line,) = chart["lines"]
    assert len(line["points"]) == 3


def test_a_combo_charts_hidden_line_leaves_its_axis(viewer, page):
    """A line hidden from the legend no longer stretches the axis it was on."""
    viewer("pptx.html", "combos.pptx")
    # Visits' tallest column is 3, under a line that runs to 9; with the line hidden the axis
    # runs to 3, and the column stands three times as tall
    tallest = lambda chart: value_at(chart["left"], 0) - chart["columns"][0][1][1]
    before = combos(page)[8]
    tap_legend(page, 8, "Target for the year")
    page.wait_for_timeout(1000)
    after = page.evaluate(COMBO)[8]
    assert len(after["lines"]) == 1
    assert tallest(after) > 2.5 * tallest(before)


def test_a_combo_charts_tapped_line_point_opens_a_box_with_its_value(viewer, page):
    """A line's points opened nothing when tapped, where a column opens its name and value."""
    viewer("pptx.html", "combos.pptx")
    combos(page)
    chart = page.locator("#result [id^='chart']").first
    chart.scroll_into_view_if_needed()
    chart.locator(".vw-line .vw-hit").nth(2).dispatch_event("mouseover")
    page.wait_for_function("() => [...document.querySelectorAll('.nvtooltip')].some(t => t.textContent.includes('Target'))",
                           timeout=5000)
    text = page.evaluate("() => [...document.querySelectorAll('.nvtooltip')].map(t => t.textContent).join(' ')")
    assert "East" in text and "4" in text


def test_a_combo_charts_lines_and_legend_follow_a_resize_at_once(viewer, page):
    """
    nv.d3 draws the columns again on a resize, which on a phone comes with every slide of the
    title bar, and its legend then named the columns alone until its animation ended, and on a
    tap after a resize too. The lines and the legend are drawn again straight after, the points
    at their categories' new middles.
    """
    viewer("pptx.html", "combos.pptx")
    before = combos(page)[0]
    page.set_viewport_size({"width": 700, "height": 900})
    page.wait_for_timeout(100)
    after = page.evaluate(COMBO)[0]
    assert after["legend"] == ["Visits", "Calls", "Target"]
    assert after["lines"][0]["points"] != before["lines"][0]["points"]
    page.wait_for_timeout(1000)
    settled = page.evaluate(COMBO)[0]
    visits, calls = settled["columns"]
    for (x, _), v, c in zip(settled["lines"][0]["points"], visits, calls):
        assert abs(x - (v[0] + c[0]) / 2) <= 2
    assert settled["legend"] == ["Visits", "Calls", "Target"]
    tap_legend(page, 0, "Calls")
    tapped = page.evaluate(COMBO)[0]
    assert tapped["legend"] == ["Visits", "Calls", "Target"]
    assert len(tapped["lines"]) == 1
