"""A slide's shapes, and where the text in them goes: pptx-shapes.js, with PPTXjs calling it."""

import io
import re
import zipfile

import pytest
from PIL import Image

from helpers import rewritten, status_text, wait_until_done

SLIDE = "ppt/slides/slide1.xml"
PX = 9525  # EMU


def shape(name, prst, w=200, h=100, guides=None, flips="", fill='<a:solidFill><a:srgbClr val="336699"/></a:solidFill>',
          ends="", body="", text=None, width=1, x=100, y=100):
    """A shape or connector [w] by [h] pixels, its guides as {name: value} and its text one paragraph."""
    given = "".join(f'<a:gd name="{k}" fmla="val {v}"/>' for k, v in (guides or {}).items())
    words = "" if text is None else (
        f'<p:txBody><a:bodyPr {body}/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="1000"/><a:t>{text}</a:t></a:r></a:p></p:txBody>')
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="90" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm {flips}>'
            f'<a:off x="{x * PX}" y="{y * PX}"/><a:ext cx="{w * PX}" cy="{h * PX}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst>{given}</a:avLst></a:prstGeom>{fill}'
            f'<a:ln w="{width * 12700}"><a:solidFill><a:srgbClr val="000000"/></a:solidFill>{ends}</a:ln></p:spPr>{words}</p:sp>')


@pytest.fixture
def draw(viewer, page, made, fixture_path):
    """Opens deck.pptx with these shapes added to its first slide."""
    def opened(*shapes):
        deck = rewritten(fixture_path("deck.pptx"), {
            SLIDE: lambda xml: xml.replace("</p:spTree>", "".join(shapes) + "</p:spTree>")})
        viewer("pptx.html", made("shapes.pptx", deck))
        page.wait_for_function(
            "() => document.querySelectorAll('#result .slide').length >= 3 || document.querySelector('.vw-error')", timeout=40000)
        assert page.query_selector(".vw-error") is None, status_text(page)
        wait_until_done(page)
    return opened


def filled_at(page, name, points):
    """Whether the shape called [name] is filled at each point, given in shares of its box."""
    return page.evaluate(
        """([name, points]) => {
             const svg = document.querySelector(`#result svg[_name="${name}"]`);
             const paths = [...svg.querySelectorAll('path')].filter((p) => p.getAttribute('fill') !== 'none');
             const w = parseFloat(svg.style.width), h = parseFloat(svg.style.height);
             // isPointInFill takes a point from before the path's own turn
             const back = (p) => p.getScreenCTM().inverse().multiply(svg.getScreenCTM());
             return points.map(([x, y]) => paths.some((p) =>
               p.isPointInFill(new DOMPoint(x * w, y * h).matrixTransform(back(p)))));
           }""", [name, points])


def corners(page, name):
    """The points the line called [name] goes through, the ends of its steps, in whole pixels."""
    d = page.evaluate("""(name) => document.querySelector(`#result svg[_name="${name}"] path`).getAttribute('d')""", name)
    steps = re.findall(r"([MLCQA])([^MLCQAZ]*)", d)
    return [tuple(round(float(v)) for v in numbers.split()[-2:]) for _, numbers in steps]


@pytest.mark.parametrize("prst, guides, size, inside, outside", [
    # An adjustment is a share, which PPTXjs took for a distance
    pytest.param("triangle", {"adj": 25000}, (200, 100), [(0.25, 0.05), (0.03, 0.97)], [(0.5, 0.05), (0.05, 0.5)], id="triangle"),
    pytest.param("trapezoid", {"adj": 50000}, (200, 100), [(0.27, 0.03), (0.73, 0.03)], [(0.22, 0.03), (0.78, 0.03)], id="trapezoid"),
    # A head's length goes by the shorter side
    pytest.param("upDownArrow", {}, (200, 400), [(0.5, 0.02), (0.05, 0.24), (0.3, 0.5)], [(0.05, 0.3), (0.2, 0.5)], id="upDownArrow"),
    pytest.param("rightArrow", {}, (400, 100), [(0.9, 0.3), (0.5, 0.3)], [(0.85, 0.2), (0.5, 0.2)], id="rightArrow"),
    pytest.param("plus", {}, (400, 100), [(0.03, 0.5), (0.08, 0.1)], [(0.05, 0.1)], id="plus"),
    pytest.param("pie", {}, (200, 100), [(0.25, 0.5), (0.5, 0.75), (0.25, 0.25)], [(0.75, 0.25), (0.02, 0.02)], id="pie"),
    pytest.param("flowChartMagneticDrum", {}, (100, 200), [(0.98, 0.5), (0.5, 0.02), (0.02, 0.5)], [(0.98, 0.03), (0.02, 0.03)], id="drum"),
    pytest.param("bracketPair", {}, (200, 100), [(0.5, 0.5), (0.02, 0.5)], [(0.002, 0.005)], id="bracketPair"),
    # Shapes PPTXjs did not draw
    pytest.param("flowChartOfflineStorage", {}, (200, 100), [(0.5, 0.95), (0.1, 0.05)], [(0.1, 0.5)], id="offline storage"),
    pytest.param("upDownArrowCallout", {}, (200, 200), [(0.5, 0.02), (0.05, 0.5), (0.5, 0.98)], [(0.05, 0.1)], id="two-way callout"),
])
def test_a_shape_has_the_outline_the_format_gives_it(draw, page, prst, guides, size, inside, outside):
    draw(shape("Drawn", prst, *size, guides=guides))
    assert filled_at(page, "Drawn", inside) == [True] * len(inside)
    assert filled_at(page, "Drawn", outside) == [False] * len(outside)


def test_every_shape_of_the_format_is_drawn(draw, page):
    """PPTXjs left a dozen out. Each is drawn upright and with no height, which divides by nothing."""
    draw(shape("Any", "rect"))
    drawn = page.evaluate(
        """() => Object.keys(VW_PRESETS).map((name) => {
             const svg = (h) => vwPresetSvg(name, undefined, 120, h, '#336699', { color: '#000', width: 1, dashes: '0' });
             return [name, / d='M/.test(svg(80)), /NaN|undefined|Infinity/.test(svg(80) + svg(0))];
           })""")
    assert len(drawn) == 187
    assert [name for name, outline, broken in drawn if broken or not outline] == []


def test_a_line_whose_width_is_not_given_is_still_drawn(draw, page):
    draw(shape("Plain", "ellipse").replace('<a:ln w="12700">', "<a:ln>"))
    assert page.get_attribute('#result svg[_name="Plain"] path', "stroke-width") == "1"


@pytest.mark.parametrize("prst, guides, points", [
    ("bentConnector2", {}, [(0, 0), (200, 0), (200, 100)]),
    ("bentConnector3", {}, [(0, 0), (100, 0), (100, 100), (200, 100)]),
    ("bentConnector3", {"adj1": 25000}, [(0, 0), (50, 0), (50, 100), (200, 100)]),
    ("bentConnector4", {"adj2": 25000}, [(0, 0), (100, 0), (100, 25), (200, 25), (200, 100)]),
    ("bentConnector5", {}, [(0, 0), (100, 0), (100, 50), (100, 50), (100, 100), (200, 100)]),
    ("curvedConnector2", {}, [(0, 0), (200, 100)]),
    ("curvedConnector3", {}, [(0, 0), (100, 50), (200, 100)]),
])
def test_a_connector_turns_where_the_format_says(draw, page, prst, guides, points):
    """PPTXjs drew one turned half round, one only if its guide was written, and the rest as straight lines."""
    draw(shape("Joins", prst, guides=guides, fill=""))
    assert corners(page, "Joins") == points


@pytest.mark.parametrize("kind", ["triangle", "arrow", "stealth", "diamond", "oval"])
def test_a_lines_head_ends_where_the_line_does(draw, page, kind):
    """A head went past the line's end, and three of the five kinds were not drawn."""
    draw(shape("Line", "straightConnector1", 200, 0, fill="", width=6, ends=f'<a:headEnd type="{kind}"/><a:tailEnd type="{kind}"/>'))
    ends = page.evaluate(
        """() => { const svg = document.querySelector('#result svg[_name="Line"]');
                   const at = svg.getBoundingClientRect().left, zoom = svg.getScreenCTM().a;
                   return [...svg.querySelectorAll('.vw-head')].map((p) => {
                     const b = p.getBoundingClientRect(); return [(b.left - at) / zoom, (b.right - at) / zoom]; }); }""")
    left, right = min(e[0] for e in ends), max(e[1] for e in ends)
    assert len(ends) == 2
    # A diamond and an oval sit on the end, and the corner of an open head's stroke is not in its box
    past = {"diamond": 9, "oval": 9, "arrow": -6.7}.get(kind, 0)
    assert left == pytest.approx(-past, abs=0.5)
    assert right == pytest.approx(200 + past, abs=0.5)
    if kind == "triangle":
        line = corners(page, "Line")
        assert 0 < line[0][0] < 18 and 182 < line[1][0] < 200, "the line's square end shows round the tip"


def words_in(page, name):
    """Where the words of the shape called [name] are in its box, in pixels: left, top, right, bottom."""
    return page.evaluate(
        """(name) => {
             const block = document.querySelector(`#result div.block[_name="${name}"]`);
             const range = document.createRange(); range.selectNodeContents(block.querySelector('.text-block'));
             const r = range.getBoundingClientRect(), b = block.getBoundingClientRect();
             return [r.left - b.left, r.top - b.top, r.right - b.left, r.bottom - b.top, b.width, b.height];
           }""", name)


@pytest.mark.parametrize("body, left, top", [
    pytest.param("", 9.6, 4.8, id="standard"),
    pytest.param('lIns="457200" tIns="228600"', 48, 24, id="given"),
    pytest.param('lIns="0" tIns="0"', 0, 0, id="none"),
])
def test_text_keeps_its_boxs_margins(draw, page, body, left, top):
    draw(shape("Box", "rect", body=body, text="Words"))
    x, *_ = words_in(page, "Box")
    assert x == pytest.approx(left, abs=1)
    # Down the page it is the line that is measured, since some fonts' letters stand out of theirs
    y = page.evaluate("""() => {
      const block = document.querySelector('#result div.block[_name="Box"]');
      return block.querySelector('.slide-prgrph').getBoundingClientRect().top - block.getBoundingClientRect().top;
    }""")
    assert y == pytest.approx(top, abs=1.5)  # PPTXjs draws each paragraph up by 1


@pytest.mark.parametrize("prst, widest", [("rect", 180.8), ("ellipse", 200 * 0.7071 - 19.2), ("flowChartDecision", 80.8)])
def test_text_wraps_in_the_part_of_a_shape_that_is_for_text(draw, page, prst, widest):
    """A diamond's text belongs in its middle half, and PPTXjs ran it from corner to corner."""
    draw(shape("Shape", prst, 200, 200, body='anchor="ctr"', text="one two three four five six seven eight nine ten eleven"))
    left, _, right, *_ = words_in(page, "Shape")
    assert right - left <= widest + 1
    assert left >= (200 - widest) / 2 - 1


def test_text_follows_a_flipped_shapes_body(draw, page):
    """The box of this callout is its top two thirds, and its bottom two once it is turned over, text and all."""
    draw(shape("Down", "downArrowCallout", 200, 150, body='anchor="ctr"', text="Words"),
         shape("Over", "downArrowCallout", 200, 150, body='anchor="ctr"', text="Words", flips='flipV="1"', y=300))
    _, top, _, bottom, _, _ = words_in(page, "Down")
    assert (top + bottom) / 2 == pytest.approx(150 * 0.325, abs=3)
    _, top, _, bottom, _, _ = words_in(page, "Over")
    assert (top + bottom) / 2 == pytest.approx(150 * 0.675, abs=3)
    assert "rotate(180deg)" in page.get_attribute('#result div.block[_name="Over"]', "style")


def test_smartart_text_goes_where_the_diagram_puts_it(draw, page):
    """A bar drawn as an upright shape turned a quarter has its text across the bar, in a place of its own."""
    draw(shape("Any", "rect"))
    place = page.evaluate(
        """() => {
             const at = (x, y, cx, cy) => ({ 'a:off': { attrs: { x, y } }, 'a:ext': { attrs: { cx, cy } } });
             const px = 9525;
             return vwTextPlace({ 'p:spPr': { 'a:xfrm': at(300 * px, 0, 50 * px, 400 * px) },
                                  'p:txXfrm': at(125 * px, 175 * px, 400 * px, 50 * px) }, undefined, undefined, 'v-mid');
           }""")
    assert "margin: 175px 0 0 -175px; width: 400px; height: 50px" in place["style"]
    assert place["width"] == pytest.approx(400 - 19.2)


@pytest.mark.parametrize("vert, side", [("vert", "right"), ("vert270", "left"), ("eaVert", "right"), ("wordArtVert", "left")])
def test_turned_text_runs_along_the_side_it_starts_from(draw, page, vert, side):
    draw(shape("Turned", "rect", 200, 200, body=f'vert="{vert}"', text="A few words"))
    left, top, right, bottom, width, _ = words_in(page, "Turned")
    assert bottom - top > 2 * (right - left)
    assert (left if side == "left" else width - right) == pytest.approx(9.6, abs=8)


def test_a_box_set_not_to_wrap_still_runs_past_its_sides(draw, page):
    draw(shape("Whole", "rect", 60, 60, body='wrap="none" anchor="ctr"', text="A line too long for it"))
    left, top, right, bottom, width, _ = words_in(page, "Whole")
    assert right > width and bottom - top < 30


def table(*cells):
    """A table of one row 60 pixels high, a column of 200 for each (a:tcPr's attributes, text)."""
    row = "".join(
        f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="1000"/><a:t>{text}</a:t></a:r></a:p></a:txBody>'
        f'<a:tcPr {given}/></a:tc>' for given, text in cells)
    return ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="91" name="Table"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{50 * PX}" y="{300 * PX}"/><a:ext cx="{200 * len(cells) * PX}" cy="{60 * PX}"/></p:xfrm><a:graphic>'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr/><a:tblGrid>'
            + f'<a:gridCol w="{200 * PX}"/>' * len(cells) +
            f'</a:tblGrid><a:tr h="{60 * PX}">{row}</a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame>')


def test_a_cells_text_keeps_its_margins_and_its_place_down_the_cell(draw, page):
    """PPTXjs put every cell's text at the cell's edge, halfway down it."""
    draw(table(("", "Top"), ('anchor="ctr"', "Middle"), ('anchor="b"', "Foot"), ('marL="457200" marT="0"', "Given"),
               ('vert="vert270"', "Up it")))
    cells = page.evaluate(
        """() => [...document.querySelectorAll('#result td')].map((td) => {
             const range = document.createRange(); range.selectNodeContents(td.querySelector('.text-block'));
             const r = range.getBoundingClientRect(), b = td.getBoundingClientRect();
             return { left: r.left - b.left, above: r.top - b.top, below: b.bottom - r.bottom, wide: r.width, high: r.height,
                      cell: [b.width, b.height] }; })""")
    top, middle, foot, given, up = cells
    for cell in cells:
        assert cell["cell"] == pytest.approx([200, 60], abs=1)
    assert [c["left"] for c in cells[:4]] == pytest.approx([9.6, 9.6, 9.6, 48], abs=1)
    # The margin, and the share of a line's height that stands above its letters
    assert top["above"] == pytest.approx(4.8 + 2, abs=3)
    assert middle["above"] == pytest.approx(middle["below"], abs=3)
    assert foot["below"] == pytest.approx(4.8, abs=3)
    assert given["above"] == pytest.approx(top["above"] - 4.8, abs=0.5)
    assert up["high"] > up["wide"]


def lines_of(page, where):
    """How many lines the words in [where] are on."""
    return page.evaluate(
        """(where) => { const range = document.createRange(); range.selectNodeContents(document.querySelector(where));
             return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size; }""", where)


def test_a_word_a_little_too_long_for_its_line_is_not_broken(draw, page):
    """Android's fonts are wider than the ones decks are made with, so a label that fits in PowerPoint lost its last letter."""
    word = "Conscientiousness"
    draw(shape("Free", "rect", body='wrap="none"', text=word))
    left, _, right, *_ = words_in(page, "Free")
    draw(shape("Near", "rect", w=round(right - left + 19.2 - 10), text=word),
         shape("Far", "rect", w=round(right - left + 19.2 - 40), text=word, y=300))
    assert lines_of(page, '#result div.block[_name="Near"] .text-block') == 1
    assert lines_of(page, '#result div.block[_name="Far"] .text-block') == 2


def test_a_narrow_box_still_sets_letters_one_under_another(draw, page):
    draw(shape("Stack", "rect", w=30, h=200, text="SUPPORT"))
    assert lines_of(page, '#result div.block[_name="Stack"] .text-block') == 7


def test_text_fills_a_cell_drawn_wider_than_its_column_says(draw, page):
    """PPTXjs draws a table as wide as its frame, and wrapped its text at the width its columns give."""
    draw(table(("", "Energy goes into school and friends and then some more of it")).replace(
        f'<a:gridCol w="{200 * PX}"/>', f'<a:gridCol w="{100 * PX}"/>'))
    cell, text = page.evaluate(
        """() => { const td = document.querySelector('#result td');
             return [td.getBoundingClientRect().width, td.querySelector('.slide-prgrph > div').getBoundingClientRect().width]; }""")
    assert cell == pytest.approx(200, abs=1)
    assert text == pytest.approx(cell - 19.2, abs=1)


def test_a_cells_text_has_the_room_its_column_gives(draw, page):
    draw(table(("", "Plain"), ("", "Plain")))
    wide = page.evaluate("() => [...document.querySelectorAll('#result td .slide-prgrph > div')].map((t) => t.getBoundingClientRect().width)")
    assert wide == [pytest.approx(200 - 19.2, abs=0.1)] * 2


def test_an_address_with_nowhere_to_break_does_not_widen_its_table(draw, page):
    """It breaks where the column ends. It pushed the table's other side off the slide."""
    draw(table(("", "Name"), ("", "https://www.example.org/a/long/address/of/a/page/that-has/nowhere_to_break_at_all.html")))
    assert page.evaluate("() => document.querySelector('#result table').offsetWidth") == pytest.approx(400, abs=25)


PICTURE = "ppt/media/picture.png"


def body_box(inside, paragraphs, lst=""):
    """A body placeholder that says where it is but not its outline, as PowerPoint saves one."""
    return ('<p:sp><p:nvSpPr><p:cNvPr id="91" name="Body"/><p:cNvSpPr/><p:nvPr><p:ph type="body" idx="77"/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{100 * PX}" y="{100 * PX}"/><a:ext cx="{400 * PX}" cy="{200 * PX}"/></a:xfrm>{inside}</p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle>{lst}</a:lstStyle>{paragraphs}</p:txBody></p:sp>')


@pytest.fixture
def draw_pictured(viewer, page, made, fixture_path):
    """Opens deck.pptx with these shapes on its first slide and a picture, red over blue, as rIdPic."""
    def opened(*shapes):
        picture = Image.new("RGB", (400, 200), (200, 40, 40))
        picture.paste((40, 80, 200), (0, 100, 400, 200))
        png = io.BytesIO()
        picture.save(png, "PNG")
        deck = rewritten(fixture_path("deck.pptx"), {
            SLIDE: lambda xml: xml.replace("</p:spTree>", "".join(shapes) + "</p:spTree>"),
            "ppt/slides/_rels/slide1.xml.rels": lambda xml: xml.replace(
                "</Relationships>", '<Relationship Id="rIdPic" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                                    'relationships/image" Target="../media/picture.png"/></Relationships>')})
        out = io.BytesIO(deck)
        with zipfile.ZipFile(out, "a") as z:
            z.writestr(PICTURE, png.getvalue())
        viewer("pptx.html", made("pictured.pptx", out.getvalue()))
        page.wait_for_function("() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000)
        wait_until_done(page)
    return opened


def seen_at(page, points):
    """The colours of the first slide at each point, in the slide's pixels."""
    slide = page.locator("#result .slide").first
    shot = Image.open(io.BytesIO(slide.screenshot())).convert("RGB")
    return [shot.getpixel(point) for point in points]


def is_near(seen, colour):
    return all(abs(a - b) < 30 for a, b in zip(seen, colour))


def test_a_body_kept_as_a_picture_is_drawn(draw_pictured, page):
    """
    A body with a formula in it is saved a second time as a picture of itself, over words that are
    hidden. Its border, which is none, ran into the fill after it and the slide was left empty.
    """
    draw_pictured(body_box(
        '<a:blipFill><a:blip r:embed="rIdPic"/><a:stretch><a:fillRect t="-100000"/></a:stretch></a:blipFill><a:ln w="15875"><a:noFill/></a:ln>',
        '<a:p><a:r><a:rPr lang="en-US"><a:noFill/></a:rPr><a:t> </a:t></a:r></a:p>',
        '<a:lvl1pPr><a:buChar char="&#8226;"/></a:lvl1pPr>'))
    # Stretched to twice the box's height from above it, so the box shows the picture's lower half alone
    for colour in seen_at(page, [(120, 110), (300, 200), (480, 290)]):
        assert is_near(colour, (40, 80, 200)), colour
    assert page.evaluate("""() => document.querySelector('#result div.block[_name="Body"]').innerText.trim()""") == ""


def test_a_shapes_picture_is_stretched_to_where_the_deck_says(draw_pictured, page):
    fill = '<a:blipFill><a:blip r:embed="rIdPic"/><a:stretch><a:fillRect t="50000"/></a:stretch></a:blipFill>'
    draw_pictured(shape("Drawn", "rect", 200, 100, fill=fill, x=600))
    above, red, blue = seen_at(page, [(700, 125), (700, 160), (700, 190)])
    assert is_near(red, (200, 40, 40)) and is_near(blue, (40, 80, 200)), (red, blue)
    assert not is_near(above, (200, 40, 40)) and not is_near(above, (40, 80, 200)), above


def test_a_box_with_no_fill_shows_what_is_behind_it(draw, page):
    """It took the slide's own colour, and hid any picture or shape of the design behind it."""
    draw(shape("Behind", "rect", 200, 100),
         body_box("", '<a:p><a:r><a:rPr lang="en-US" sz="800"/><a:t>over</a:t></a:r></a:p>'))
    assert is_near(seen_at(page, [(290, 190)])[0], (0x33, 0x66, 0x99))


def styled_table(cells, style):
    """A table of one row, 200 by 100 pixels a cell, in a style of the deck's own."""
    tcs = "".join(f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></a:txBody><a:tcPr>{c}</a:tcPr></a:tc>'
                  for c in cells)
    return ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="92" name="Table"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{100 * PX}" y="{100 * PX}"/><a:ext cx="{200 * len(cells) * PX}" cy="{100 * PX}"/></p:xfrm>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>'
            f'<a:tblPr firstRow="1"><a:tableStyleId>{style}</a:tableStyleId></a:tblPr><a:tblGrid>'
            + f'<a:gridCol w="{200 * PX}"/>' * len(cells) + f'</a:tblGrid><a:tr h="{100 * PX}">{tcs}</a:tr></a:tbl>'
            '</a:graphicData></a:graphic></p:graphicFrame>')


def test_a_cell_with_no_fill_shows_the_slide_and_not_its_tables_style(viewer, page, made, fixture_path):
    style = "{11111111-2222-3333-4444-555555555555}"
    green = '<a:tcStyle><a:tcBdr/><a:fill><a:solidFill><a:srgbClr val="28A046"/></a:solidFill></a:fill></a:tcStyle>'
    with zipfile.ZipFile(fixture_path("deck.pptx")) as z:
        assert "ppt/tableStyles.xml" in z.namelist()
    deck = rewritten(fixture_path("deck.pptx"), {
        SLIDE: lambda xml: xml.replace("</p:spTree>", styled_table(["", "<a:noFill/>"], style) + "</p:spTree>"),
        "ppt/tableStyles.xml": lambda xml: (
            '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="' + style + '">'
            f'<a:tblStyle styleId="{style}" styleName="Ours"><a:wholeTbl>{green}</a:wholeTbl><a:firstRow>{green}</a:firstRow>'
            '</a:tblStyle></a:tblStyleLst>')})
    viewer("pptx.html", made("table.pptx", deck))
    page.wait_for_function("() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000)
    wait_until_done(page)
    styled, clear = seen_at(page, [(200, 150), (400, 150)])
    assert is_near(styled, (0x28, 0xA0, 0x46)), styled
    assert clear == (255, 255, 255)


def line_tops(page, name):
    """Where each run of the block called [name] starts, and how far in, in pixels."""
    return page.evaluate("""(name) => {
      const block = document.querySelector(`#result div.block[_name="${name}"]`), at = block.getBoundingClientRect();
      return [...block.querySelectorAll('.text-block')].map((run) => {
        const r = run.getClientRects()[0];
        return r ? [r.top + r.height / 2 - at.top, r.left - at.left] : null;
      });
    }""", name)


def paragraph(text, inside="", size=2000):
    return f'<a:p><a:pPr>{inside}</a:pPr><a:r><a:rPr lang="en-US" sz="{size}"/><a:t>{text}</a:t></a:r></a:p>'


@pytest.mark.parametrize("inside, apart", [
    # 20 pt is drawn 25 px tall, and a line is 1.2 times that
    pytest.param("", 30, id="single"),
    pytest.param('<a:lnSpc><a:spcPct val="200000"/></a:lnSpc>', 60, id="double"),
    pytest.param('<a:lnSpc><a:spcPts val="3600"/></a:lnSpc>', 48, id="36 points"),
    pytest.param('<a:spcBef><a:spcPct val="50000"/></a:spcBef>', 45, id="half a line before"),
    pytest.param('<a:spcAft><a:spcPts val="1500"/></a:spcAft>', 50, id="15 points after"),
])
def test_paragraphs_stand_as_far_apart_as_the_deck_says(draw, page, inside, apart):
    lines = "".join(paragraph(word, inside) for word in ("one", "two", "three"))
    words = f"<p:txBody><a:bodyPr/><a:lstStyle/>{lines}</p:txBody></p:sp>"
    draw(shape("Spaced", "rect", 400, 300).replace("</p:sp>", words))
    tops = [top for top, _ in line_tops(page, "Spaced")]
    assert [b - a for a, b in zip(tops, tops[1:])] == [pytest.approx(apart, abs=1)] * 2


@pytest.mark.parametrize("fit, high, tight", [
    pytest.param("<a:normAutofit/>", 170, True, id="shrinks to fit"),
    pytest.param("<a:spAutoFit/>", 170, True, id="grows to fit"),
    pytest.param("<a:noAutofit/>", 170, False, id="may run over"),
    pytest.param("<a:normAutofit/>", 200, False, id="has the room"),
    # No closer than type is tall, however much there is
    pytest.param("<a:normAutofit/>", 90, True, id="never has the room"),
])
def test_lines_close_up_in_a_box_they_should_fit(draw, page, fit, high, tight):
    """Android's wider fonts make more lines than the deck had, and the last ones went off the slide's foot."""
    words = f"<p:txBody><a:bodyPr>{fit}</a:bodyPr><a:lstStyle/>" + "".join(paragraph("line") for _ in range(6)) + "</p:txBody></p:sp>"
    draw(shape("Full", "rect", 300, high).replace("</p:sp>", words))
    tops = [top for top, _ in line_tops(page, "Full")]
    apart = tops[1] - tops[0]
    # Six lines of 25 px type, 30 px apart as the deck says, are 180 px and the box's margins 10
    assert 24.9 <= apart <= (27.1 if tight else 30.1)
    assert tight or apart == pytest.approx(30, abs=0.1)


def test_lines_the_deck_has_close_already_do_not_run_into_each_other(draw, page):
    close = '<a:lnSpc><a:spcPct val="80000"/></a:lnSpc>'
    words = "<p:txBody><a:bodyPr><a:normAutofit/></a:bodyPr><a:lstStyle/>" + "".join(paragraph("line", close) for _ in range(6)) + "</p:txBody></p:sp>"
    draw(shape("Full", "rect", 300, 90).replace("</p:sp>", words))
    tops = [top for top, _ in line_tops(page, "Full")]
    assert tops[1] - tops[0] == pytest.approx(24, abs=0.2)


def test_the_first_paragraph_has_no_room_above_it(draw, page):
    """The space before a paragraph is from the one above, so a box's first starts at its top."""
    before = '<a:spcBef><a:spcPct val="50000"/></a:spcBef>'
    draw("".join(shape(name, "rect", 400, 100).replace("</p:sp>", "<p:txBody><a:bodyPr/><a:lstStyle/>" + words + "</p:txBody></p:sp>")
                 for name, words in (("Plain", paragraph("one")), ("Spaced", paragraph("one", before)))))
    assert line_tops(page, "Spaced")[0][0] == pytest.approx(line_tops(page, "Plain")[0][0], abs=0.5)


@pytest.mark.parametrize("ground", [
    '<a:solidFill><a:srgbClr val="2850C8"/></a:solidFill>',
    '<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="2850C8"/></a:gs><a:gs pos="100000"><a:srgbClr val="2850C8"/></a:gs>'
    '</a:gsLst><a:lin ang="0"/></a:gradFill>',
], ids=["a colour", "a gradient"])
def test_a_shape_filled_with_the_slides_background_is(viewer, page, made, fixture_path, ground):
    """PowerPoint's Designer lays one over the whole slide, which was painted in the theme's accent under dark words."""
    panel = shape("Panel", "rect", 400, 200, fill="").replace("<p:sp>", '<p:sp useBgFill="1">').replace(
        "</p:spPr>", '</p:spPr><p:style><a:lnRef idx="0"><a:schemeClr val="accent1"/></a:lnRef><a:fillRef idx="1">'
                     '<a:srgbClr val="E07020"/></a:fillRef><a:effectRef idx="0"><a:schemeClr val="accent1"/></a:effectRef>'
                     '<a:fontRef idx="minor"/></p:style>')
    assert "useBgFill" in panel and "E07020" in panel
    deck = rewritten(fixture_path("deck.pptx"), {SLIDE: lambda xml: re.sub(
        r"<p:cSld([^>]*)>(<p:bg>.*?</p:bg>)?", lambda m: f"<p:cSld{m[1]}><p:bg><p:bgPr>{ground}<a:effectLst/></p:bgPr></p:bg>", xml,
        count=1, flags=re.S).replace("</p:spTree>", panel + "</p:spTree>")})
    viewer("pptx.html", made("panel.pptx", deck))
    page.wait_for_function("() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000)
    wait_until_done(page)
    box = page.evaluate("""() => { const s = document.querySelector('#result .slide').getBoundingClientRect(),
      b = document.querySelector('#result [_name="Panel"]').getBoundingClientRect(); return [b.x - s.x + 20, b.y - s.y + 20]; }""")
    assert is_near(seen_at(page, [tuple(map(int, box))])[0], (40, 80, 200))


def test_a_second_column_hangs_from_its_top_as_the_masters_text_does(draw, page):
    """It is numbered 2, as the master's date is, and was centred up and down as the date is."""
    draw(body_box("", paragraph("one")).replace('type="body" idx="77"', 'sz="half" idx="2"'))
    assert line_tops(page, "Body")[0][0] < 40


def test_spaces_and_tabs_of_their_own_keep_their_room(draw, page):
    """Headings are set over columns with runs of nothing else, each of which came out as one space."""
    run = '<a:r><a:rPr lang="en-US" sz="1000"/><a:t>{}</a:t></a:r>'
    words = "".join(run.format(t) for t in ("          ", "first", "\t\t", "second"))
    draw(shape("Columns", "rect", 600, 100).replace(
        "</p:sp>", f'<p:txBody><a:bodyPr lIns="0"/><a:lstStyle/><a:p>{words}</a:p></p:txBody></p:sp>'))
    first, second = (line_tops(page, "Columns")[n][1] for n in (1, 3))
    assert first > 25
    assert second == pytest.approx(192, abs=1)


@pytest.mark.parametrize("rect, middle", [
    ('l="50000" t="50000" r="50000" b="50000"', (0.5, 0.5)),
    ('l="0" t="0" r="100000" b="100000"', (0, 0)),
])
def test_a_round_background_goes_out_from_its_middle(viewer, page, made, fixture_path, rect, middle):
    ground = ('<p:bg><p:bgPr><a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="C82828"/></a:gs><a:gs pos="100000">'
              f'<a:srgbClr val="2850C8"/></a:gs></a:gsLst><a:path path="circle"><a:fillToRect {rect}/></a:path></a:gradFill>'
              '<a:effectLst/></p:bgPr></p:bg>')
    deck = rewritten(fixture_path("deck.pptx"), {SLIDE: lambda xml: re.sub(
        r"(<p:cSld\b[^>]*>)(?:<p:bg>.*?</p:bg>)?", lambda m: m.group(1) + ground, xml, count=1, flags=re.S)})
    viewer("pptx.html", made("round.pptx", deck))
    page.wait_for_function("() => document.querySelectorAll('#result .slide').length >= 3", timeout=40000)
    wait_until_done(page)
    wide, high = page.evaluate("() => { const s = document.querySelector('#result .slide'); return [s.offsetWidth, s.offsetHeight]; }")
    at_middle, far = seen_at(page, [(int(20 + (wide - 40) * middle[0]), int(20 + (high - 40) * middle[1])), (wide - 20, high - 20)])
    assert is_near(at_middle, (0xC8, 0x28, 0x28)), at_middle
    assert is_near(far, (0x28, 0x50, 0xC8)), far
