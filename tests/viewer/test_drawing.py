"""
drawing.html: a 2D CAD drawing, a DXF, drawn on a canvas.

A picture here is a screenshot measured rather than compared with a reference, as in
test_model.py: where the ink is, and what colour it is. The reader in drawing-dxf.js is also
driven directly in the page, with drawings written by each test, because what matters most about
it is where it puts things, which is a number before it is a picture.
"""

import io

from PIL import Image

DONE = (
    "() => ['drawn', 'failed'].includes("
    "document.getElementById('drawing').getAttribute('data-state'))"
)

LIGHT_GROUND = (255, 255, 255)
DARK_GROUND = (0x17, 0x13, 0x0A)


def open_drawing(viewer, page, fixture, **params):
    viewer("drawing.html", fixture, ext="dxf", **params)
    page.wait_for_function(DONE, timeout=20000)
    return page


def state(page):
    return page.get_attribute("#drawing", "data-state")


def card(page):
    return page.evaluate(
        "() => { const e = document.getElementById('vw-status');"
        "return e && e.style.display !== 'none' ? e.textContent : null; }"
    )


def picture(page):
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


def ink(img, ground, foot=80):
    """The box round every pixel that is not the ground, above the size line at the foot."""
    px = img.load()
    w, h = img.size
    xs, ys = [], []
    for y in range(0, h - foot, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if abs(r - ground[0]) + abs(g - ground[1]) + abs(b - ground[2]) > 40:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def count(img, test, foot=80):
    px = img.load()
    w, h = img.size
    return sum(1 for y in range(0, h - foot, 2) for x in range(0, w, 2) if test(px[x, y]))


# The lines are thin and smoothed, so a red one is mostly pink at its edges: red over the rest
def red(p):
    return p[0] > 120 and p[0] - max(p[1], p[2]) > 60


def blue(p):
    return p[2] > 180 and p[0] < 120 and p[1] < 120


def dxf(*entities, header=(), tables=(), blocks=()):
    """A text DXF from group code and value pairs, a section of each kind as needed."""
    pairs = []
    if header:
        pairs += [(0, "SECTION"), (2, "HEADER")] + list(header) + [(0, "ENDSEC")]
    if tables:
        pairs += [(0, "SECTION"), (2, "TABLES")] + list(tables) + [(0, "ENDSEC")]
    if blocks:
        pairs += [(0, "SECTION"), (2, "BLOCKS")] + list(blocks) + [(0, "ENDSEC")]
    pairs += [(0, "SECTION"), (2, "ENTITIES")]
    for e in entities:
        pairs += list(e)
    pairs += [(0, "ENDSEC"), (0, "EOF")]
    return "".join("%d\n%s\n" % (c, v) for c, v in pairs)


def sketch(page, text):
    """What the reader makes of [text]: its extents, groups and words, in plain numbers."""
    return page.evaluate("""(text) => {
      const s = vwDxfRead(text, 1e7);
      const strokes = [];
      for (const k in s.strokes) strokes.push({ colour: s.strokes[k].colour, dashes: s.strokes[k].dashes,
        xy: s.strokes[k].xy, runs: s.strokes[k].runs });
      const fills = [];
      for (const k in s.fills) fills.push({ colour: s.fills[k].colour, faint: s.fills[k].faint, xy: s.fills[k].xy });
      return { min: s.min, max: s.max, shape: s.shape, count: s.count, units: s.units,
        strokes: strokes, fills: fills, texts: s.texts, skipped: s.skipped };
    }""", text)


def reader(viewer, page, fixture_path):
    """The page with drawing-dxf.js loaded, for driving the reader directly."""
    return open_drawing(viewer, page, fixture_path("plate.dxf"))


# ---------------------------------------------------------------------------
# The plate
# ---------------------------------------------------------------------------

def test_the_plate_opens_at_its_size_in_its_unit(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    assert state(page) == "drawn"
    assert card(page) is None
    # The line on a layer that is off runs from -500 to 500, and is not counted
    assert page.text_content("#size") == "120 \u00d7 80 mm"


def test_a_screen_reader_is_told_what_the_drawing_is(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    assert page.get_attribute("#drawing", "aria-label") == "Drawing, 120 by 80 millimetres"
    assert page.get_attribute("#drawing", "role") == "img"


def test_the_plate_is_fitted_to_the_screen_and_centred(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    img = picture(page)
    box = ink(img, LIGHT_GROUND)
    assert box is not None
    w, h = img.size
    left, top, right, bottom = box
    # Wider than tall, so the width fills the screen but for the margin
    assert 0.8 * w < right - left < 0.95 * w
    assert abs((left + right) / 2 - w / 2) < 0.03 * w
    # 120 by 80
    assert abs((right - left) / (bottom - top) - 1.5) < 0.05


def test_colours_come_from_layers_and_from_the_entity(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    img = picture(page)
    # The bolt holes are on a red layer, inserted from a block drawn on layer 0
    assert count(img, red) > 30
    # The slot is filled in blue, its own colour
    assert count(img, blue) > 100


def test_a_dark_phone_draws_light_ink_on_a_dark_ground(viewer, page):
    page.emulate_media(color_scheme="dark")
    open_drawing(viewer, page, "plate.dxf")
    img = picture(page)
    px = img.load()
    assert px[5, 5] == DARK_GROUND
    box = ink(img, DARK_GROUND)
    assert box is not None
    # The outline is colour 7: light on dark
    left = px[box[0] + 1, (box[1] + box[3]) // 2]
    assert sum(left) > 3 * 120 or sum(px[box[0], (box[1] + box[3]) // 2]) > 3 * 120


def test_a_colour_too_faint_for_the_ground_is_darkened(viewer, page, made):
    yellow = [(0, "LINE"), (62, 2), (10, 0), (20, 0), (11, 100), (21, 0),
              (0, "LINE"), (62, 2), (10, 0), (20, 50), (11, 100), (21, 50)]
    open_drawing(viewer, page, made("yellow.dxf", dxf(yellow)))
    colour = page.evaluate("() => vwDrawn.strokes[0].colour")
    rgb = [int(v) for v in colour[4:-1].split(",")]
    # Pure yellow on white is 1.07 to 1; drawn, it keeps its hue and stands out
    assert rgb[0] > rgb[2] and rgb[1] > rgb[2]
    assert rgb != [255, 255, 0]


# ---------------------------------------------------------------------------
# Moving and zooming
# ---------------------------------------------------------------------------

def zoom(page):
    return page.evaluate("() => vwDrawView.scale / vwDrawFitScale")


# A tap as a finger gives it, by pointer events on the canvas: Playwright's touchscreen needs a
# touch context, which the shared one is not
TAP = """([x, y]) => {
  const canvas = document.getElementById('drawing');
  const send = type => canvas.dispatchEvent(new PointerEvent(type, {
    pointerId: 7, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y,
    bubbles: true, cancelable: true }));
  send('pointerdown');
  send('pointerup');
}"""


def double_tap(page, x, y):
    page.evaluate(TAP, [x, y])
    page.wait_for_timeout(60)
    page.evaluate(TAP, [x, y])


def test_a_double_tap_zooms_in_and_the_next_zooms_back_out(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    assert abs(zoom(page) - 1) < 1e-9
    double_tap(page, 200, 300)
    assert abs(zoom(page) - 3) < 1e-6
    page.wait_for_timeout(400)
    double_tap(page, 200, 300)
    assert abs(zoom(page) - 1) < 1e-9


def test_a_drag_moves_the_drawing_under_the_finger(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    before = page.evaluate("() => [vwDrawView.x, vwDrawView.scale]")
    page.mouse.move(200, 300)
    page.mouse.down()
    for i in range(1, 11):
        page.mouse.move(200 - 6 * i, 300)
    page.mouse.up()
    after = page.evaluate("() => vwDrawView.x")
    # Dragged 60 px to the left: the view's middle moved 60 px' worth to the right
    assert abs((after - before[0]) * before[1] - 60) < 1


def test_a_wheel_zooms_about_the_pointer(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    page.mouse.move(100, 200)
    where = "([x, y]) => [vwDrawView.x + (x - vwDrawCss.w / 2) / vwDrawView.scale, vwDrawView.y - (y - vwDrawCss.h / 2) / vwDrawView.scale]"
    before = page.evaluate(where, [100, 200])
    page.mouse.wheel(0, -300)
    page.wait_for_function("() => vwDrawView.scale / vwDrawFitScale > 1.5")
    after = page.evaluate(where, [100, 200])
    assert abs(after[0] - before[0]) < 1e-6 and abs(after[1] - before[1]) < 1e-6


# ---------------------------------------------------------------------------
# Files it refuses, and says why
# ---------------------------------------------------------------------------

def test_a_binary_dxf_says_it_cannot_be_read_yet(viewer, page, made):
    open_drawing(viewer, page, made("binary.dxf", b"AutoCAD Binary DXF\r\n\x1a\x00" + b"\x00" * 40))
    assert state(page) == "failed"
    assert "binary DXF" in page.text_content("body")


def test_a_file_that_is_not_a_dxf_says_so(viewer, page, made):
    open_drawing(viewer, page, made("notes.dxf", "shopping list\nmilk\neggs\n"))
    assert state(page) == "failed"
    assert "not a DXF drawing" in page.text_content("body")


def test_a_drawing_of_only_3d_solids_says_what_it_holds(viewer, page, made):
    solid = [(0, "3DSOLID"), (8, "0"), (1, "acis data")]
    open_drawing(viewer, page, made("solid.dxf", dxf(solid, solid)))
    assert state(page) == "failed"
    body = page.text_content("body")
    assert "Nothing in this drawing can be shown" in body
    assert "3D solids" in body


def test_a_drawing_without_a_unit_says_so(viewer, page, made):
    lines = [(0, "LINE"), (8, "CUT"), (10, 0), (20, 0), (11, 30), (21, 20)]
    open_drawing(viewer, page, made("cut.dxf", dxf(lines)))
    assert page.text_content("#size") == "30 \u00d7 20, no unit given"


# ---------------------------------------------------------------------------
# The reader
# ---------------------------------------------------------------------------

def test_a_bulge_draws_the_arc_between_two_corners(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # Bulge 1 is a half circle, turning anticlockwise from the first corner: below the chord
    s = sketch(page, dxf([(0, "LWPOLYLINE"), (90, 2), (70, 0), (10, 0), (20, 0), (42, 1), (10, 10), (20, 0)]))
    assert abs(s["min"][1] + 5) < 1e-3 and abs(s["max"][1]) < 1e-9
    assert abs(s["min"][0]) < 1e-9 and abs(s["max"][0] - 10) < 1e-9


def shapes(page, text):
    """A drawing's thin lines, bands and fills as lists of corners, a band with its width before them."""
    return page.evaluate("""(text) => {
      const s = vwDxfRead(text, 1e7), pairs = (xy) => xy.reduce((a, v, i) => (i % 2 ? a[a.length - 1].push(v) : a.push([v]), a), []);
      const runs = (groups) => Object.values(groups).flatMap(g => { let at = 0;
        return g.runs.map(n => pairs(g.xy.slice(2 * at, 2 * (at += n)))); });
      return { thin: runs(s.strokes), wide: s.wide.map(b => [b.width, ...pairs(b.xy)]), fills: runs(s.fills) };
    }""", text)


def test_a_polyline_s_width_is_each_stretch_s_own(viewer, page, fixture_path):
    """A line and its arrowhead are often one polyline: thin, then narrowing from 10 to nothing"""
    reader(viewer, page, fixture_path)
    light = [(0, "LWPOLYLINE"), (8, "0"), (90, 4), (70, 0), (10, 0), (20, 0), (10, 50), (20, 0),
             (10, 100), (20, 0), (40, 10), (41, 0), (10, 120), (20, 0), (40, 7), (41, 7)]
    old = [(0, "POLYLINE"), (8, "0"), (70, 0)]
    for corner in ([(10, 0)], [(10, 50)], [(10, 100), (40, 10), (41, 0)], [(10, 120), (40, 7), (41, 7)]):
        old += [(0, "VERTEX"), (8, "0"), (20, 0)] + corner
    old += [(0, "SEQEND")]
    for arrow in (light, old):
        got = shapes(page, dxf(arrow))
        # The two thin stretches are one line, the last corner's width belongs to no stretch, and
        # the arrowhead has a thin line down its middle to keep its tip in sight
        assert got["thin"] == [[[0, 0], [50, 0], [100, 0]], [[100, 0], [120, 0]]]
        assert got["wide"] == []
        assert got["fills"] == [[[100, 5], [120, 0], [120, 0], [100, -5], [100, 5]]]


def test_a_polyline_of_one_width_is_one_band_all_along(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    corners = [(10, 0), (20, 0), (10, 50), (20, 0), (10, 50), (20, 30)]
    band = [[2, [0, 0], [50, 0], [50, 30]]]
    assert shapes(page, dxf([(0, "LWPOLYLINE"), (8, "0"), (43, 2)] + corners))["wide"] == band
    vertices = [p for x, y in ((0, 0), (50, 0), (50, 30)) for p in ((0, "VERTEX"), (10, x), (20, y))]
    old = [(0, "POLYLINE"), (8, "0"), (70, 0), (40, 2), (41, 2)] + vertices + [(0, "SEQEND")]
    assert shapes(page, dxf(old))["wide"] == band


def test_a_circle_in_a_mirrored_plane_is_drawn_on_the_other_side(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # CAM programs write many arcs with the plane facing down: X runs the other way
    s = sketch(page, dxf([(0, "CIRCLE"), (10, 10), (20, 0), (30, 0), (40, 1), (210, 0), (220, 0), (230, -1)]))
    assert abs(s["min"][0] + 11) < 1e-3 and abs(s["max"][0] + 9) < 1e-3


def test_a_block_is_drawn_where_it_is_inserted_scaled_and_turned(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    blocks = [(0, "BLOCK"), (2, "TICK"), (70, 0), (10, 1), (20, 0),
              (0, "LINE"), (8, "0"), (10, 1), (20, 0), (11, 2), (21, 0), (0, "ENDBLK")]
    # Base point 1, 0; inserted at 100, 100, twice the size, turned a quarter
    s = sketch(page, dxf([(0, "INSERT"), (2, "TICK"), (10, 100), (20, 100), (41, 2), (42, 2), (50, 90)],
                         blocks=blocks))
    xy = s["strokes"][0]["xy"]
    assert [round(v, 9) for v in xy] == [100, 100, 100, 102]


def test_byblock_takes_the_colour_of_its_insert(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    blocks = [(0, "BLOCK"), (2, "B"), (70, 0), (10, 0), (20, 0),
              (0, "LINE"), (8, "0"), (62, 0), (10, 0), (20, 0), (11, 1), (21, 0), (0, "ENDBLK")]
    s = sketch(page, dxf([(0, "INSERT"), (2, "B"), (62, 1), (10, 0), (20, 0)], blocks=blocks))
    assert s["strokes"][0]["colour"] == 0xFF0000


def test_a_block_inserted_on_a_layer_that_is_off_keeps_what_is_on_others(viewer, page, fixture_path):
    """Only a frozen layer hides a whole block; one that is off hides what is on it"""
    reader(viewer, page, fixture_path)

    def drawn(flags, colour, *more):
        tables = [(0, "TABLE"), (2, "LAYER"), (0, "LAYER"), (2, "PARTS"), (70, flags), (62, colour), (0, "ENDTAB")]
        blocks = [(0, "BLOCK"), (2, "B"), (70, 0), (10, 0), (20, 0)]
        for layer, y in (("SHOWN", 0), ("0", 5), ("PARTS", 9)):
            blocks += [(0, "LINE"), (8, layer), (10, 0), (20, y), (11, 10), (21, y)]
        blocks += [(0, "ENDBLK"), (0, "BLOCK"), (2, "E"), (70, 0), (10, 0), (20, 0),
                   (0, "LINE"), (8, "0"), (10, 0), (20, 0), (11, 1), (21, 0), (0, "ENDBLK")]
        s = sketch(page, dxf(*(more or [insert("B")]), tables=tables, blocks=blocks))
        return [xy for g in s["strokes"] for xy in g["xy"][1::4]]

    def insert(name):
        return [(0, "INSERT"), (8, "PARTS"), (2, name), (10, 0), (20, 0)]

    assert drawn(0, 7) == [0, 5, 9]
    assert drawn(0, -7) == [0]
    assert drawn(1, 7) == []
    # An insert that shows nothing leaves model space empty, so the paper layout is still drawn
    assert drawn(0, -7, insert("E"), [(0, "LINE"), (8, "0"), (67, 1), (10, 0), (20, 3), (11, 1), (21, 3)]) == [3]


def test_a_block_that_inserts_itself_is_drawn_once(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    blocks = [(0, "BLOCK"), (2, "LOOP"), (70, 0), (10, 0), (20, 0),
              (0, "LINE"), (10, 0), (20, 0), (11, 1), (21, 0),
              (0, "INSERT"), (2, "LOOP"), (10, 5), (20, 0), (0, "ENDBLK")]
    s = sketch(page, dxf([(0, "INSERT"), (2, "LOOP"), (10, 0), (20, 0)], blocks=blocks))
    assert s["strokes"][0]["runs"] == [2]


def test_mtext_formatting_is_dropped_and_its_lines_kept(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    s = sketch(page, dxf([(0, "MTEXT"), (10, 0), (20, 0), (40, 2.5),
                          (1, "{\\fArial|b1;Bold}\\Pnext \\S1/2; %%c10\\~mm")]))
    assert s["texts"][0]["lines"] == ["Bold", "next 1/2 \u230010\u00a0mm"]


def mtext(words):
    return dxf([(0, "MTEXT"), (8, "0"), (10, 0), (20, 0), (40, 2.5), (1, words)])


def test_a_stacked_fraction_stands_apart_from_the_whole_number_before_it(viewer, page, fixture_path):
    """AutoCAD writes two and a half inches this way, which must not read as twenty-one halves"""
    reader(viewer, page, fixture_path)
    for words in ("2\\S1/2;\"", "2{\\H0.7x;\\S1#2;}\""):
        assert sketch(page, mtext(words))["texts"][0]["lines"] == ['2 1/2"']
    assert sketch(page, mtext("\\S1/2;\""))["texts"][0]["lines"] == ['1/2"']


def test_a_note_s_tabs_and_line_ends_are_not_shown_as_their_codes(viewer, page, fixture_path):
    """DXF writes a control character as a caret and a letter, and a caret as itself and a space"""
    reader(viewer, page, fixture_path)
    assert sketch(page, mtext("1.^IFirst^J2.^ISecond"))["texts"][0]["lines"] == ["1. First", "2. Second"]
    assert sketch(page, mtext("a^ b"))["texts"][0]["lines"] == ["a^b"]
    # In a stack the caret is what the two halves are stacked by
    assert sketch(page, mtext("\\SI^I;"))["texts"][0]["lines"] == ["I/I"]


def test_a_table_s_cell_margins_do_not_scale_it(viewer, page, fixture_path):
    """41 is an insert's scale across, and the margin over and under a table's words"""
    reader(viewer, page, fixture_path)
    s = sketch(page, dxf(
        [(0, "ACAD_TABLE"), (8, "0"), (2, "*T1"), (10, 0), (20, 0), (40, 0.06), (41, 0.06)],
        blocks=[(0, "BLOCK"), (8, "0"), (2, "*T1"), (70, 1), (10, 0), (20, 0),
                (0, "LINE"), (8, "0"), (10, 0), (20, 0), (11, 100), (21, 50), (0, "ENDBLK"), (8, "0")]))
    assert s["min"] == [0, 0] and s["max"] == [100, 50]


def test_text_aligned_to_its_middle_is_placed_by_its_second_point(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    s = sketch(page, dxf([(0, "TEXT"), (10, 0), (20, 0), (11, 50), (21, 20), (40, 2), (72, 1), (73, 2),
                          (1, "MIDDLE")]))
    t = s["texts"][0]
    assert (t["x"], t["y"], t["h"], t["v"]) == (50, 20, 0.5, 0.5)


def test_entities_written_in_many_sections_are_all_drawn(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    one = "0\nSECTION\n2\nENTITIES\n0\nLINE\n10\n0\n20\n0\n11\n1\n21\n0\n0\nENDSEC\n"
    s = sketch(page, one * 3 + "0\nEOF\n")
    assert s["count"] == 3


def test_a_patterned_hatch_is_drawn_as_its_lines_inside_its_boundary(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    hatch = [(0, "HATCH"), (10, 0), (20, 0), (30, 0), (2, "ANSI31"), (70, 0), (71, 0), (91, 1),
             (92, 3), (72, 0), (73, 1), (93, 4), (10, 0), (20, 0), (10, 10), (20, 0), (10, 10), (20, 10),
             (10, 0), (20, 10), (97, 0), (75, 0), (76, 1), (52, 0), (41, 1), (77, 0), (78, 1),
             # Lines across, 1 apart
             (53, 0), (43, 0), (44, 0.5), (45, 0), (46, 1), (79, 0), (98, 0)]
    s = sketch(page, dxf(hatch))
    lines = s["strokes"][0]
    assert len(lines["runs"]) == 10
    xs = lines["xy"][0::2]
    assert min(xs) >= -1e-9 and max(xs) <= 10 + 1e-9


def square_hatch(edges, pattern, sides=4):
    """A hatch with one edge-defined path and the pattern given, as AutoCAD 2000 to 2007 write it."""
    return ([(0, "HATCH"), (10, 0), (20, 0), (30, 0), (2, "P"), (70, 0), (71, 0), (91, 1),
             (92, 1), (93, sides)] + edges +
            [(97, 0), (75, 0), (76, 1), (52, 0), (41, 1), (77, 0), (78, 1)] + pattern +
            [(98, 1), (10, 500), (20, 500)])


ACROSS = [(53, 0), (43, 0), (44, 0.5), (45, 0), (46, 1), (79, 0)]


def test_a_hatch_ending_in_a_spline_before_autocad_2010_keeps_its_pattern(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # Only 2010's files count a spline edge's fit points with 97; before them the 97 after it is
    # the path's, and the pattern and seed point follow
    edges = [(72, 1), (10, 0), (20, 0), (11, 10), (21, 0),
             (72, 4), (94, 3), (73, 0), (74, 0), (95, 8), (96, 4),
             (40, 0), (40, 0), (40, 0), (40, 0), (40, 1), (40, 1), (40, 1), (40, 1),
             (10, 10), (20, 0), (10, 10), (20, 10), (10, 0), (20, 10), (10, 0), (20, 0)]
    s = sketch(page, dxf(square_hatch(edges, ACROSS, sides=2)))
    assert s["strokes"] and not s["fills"]
    # The seed point at 500, 500 is not a corner of the boundary
    assert s["max"][0] <= 10 + 1e-9 and s["max"][1] <= 10 + 1e-9


def test_a_hatch_ellipse_edge_runs_between_its_angles(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # Half as tall as wide, from 45 to 135 degrees: true angles, not the ellipse's parameter
    pts = page.evaluate("""() => vwDxfEdge({ tol: 1e-3 }, VW_DXF_IDENTITY, 3,
      { 10: 0, 20: 0, 11: 10, 21: 0, 40: 0.5, 50: 45, 51: 135, 73: 1 }, [], [], [], [])""")
    assert abs(pts[0] - pts[1]) < 1e-9 and abs(pts[-2] + pts[-1]) < 1e-9


def test_mtext_turned_by_its_angle_alone_turns_in_degrees(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    s = sketch(page, dxf([(0, "MTEXT"), (10, 0), (20, 0), (40, 1), (50, 90), (1, "UP")]))
    t = s["texts"][0]
    assert abs(t["ax"]) < 1e-9 and abs(t["ay"] - 1) < 1e-9


def curve_points(s):
    return sum(len(g["xy"]) // 2 for g in s["strokes"])


def test_curves_far_from_the_origin_are_cut_as_finely_as_near_it(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)

    # A small circle and a note with a direction, on a surveyed site and at the origin
    def site(x, y):
        return dxf([(0, "CIRCLE"), (10, x), (20, y), (40, 2)],
                   [(0, "MTEXT"), (10, x), (20, y + 10), (40, 1), (11, 1), (21, 0), (1, "WELL")])
    assert curve_points(sketch(page, site(500000, 4000000))) == curve_points(sketch(page, site(0, 0)))


def test_a_drawing_that_is_one_insert_is_measured_by_its_block(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    blocks = [(0, "BLOCK"), (2, "RING"), (70, 0), (10, 0), (20, 0),
              (0, "CIRCLE"), (8, "0"), (10, 0), (20, 0), (40, 1000), (0, "ENDBLK")]
    s = sketch(page, dxf([(0, "INSERT"), (2, "RING"), (10, 0), (20, 0)], blocks=blocks))
    # Measured as a drawing of size 1, the circle would be cut into the most runs a curve may have
    assert curve_points(s) < page.evaluate("() => VW_DXF_CURVE_MOST")


def test_a_multileader_text_hangs_as_its_context_says(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # 171 in the context data is the text's attachment, top left; the 171 after it, the lines' weight
    s = sketch(page, dxf([(0, "MULTILEADER"), (8, "0"), (300, "CONTEXT_DATA{"), (40, 1), (10, 0), (20, 0),
                          (41, 2.5), (140, 1), (290, 1), (304, "NOTE"), (12, 10), (22, 10), (42, 0),
                          (43, 0), (171, 1), (301, "}"), (340, "1F"), (170, 1), (171, 5),
                          (42, 4), (43, 0.7)]))
    t = s["texts"][0]
    assert (t["h"], t["v"]) == (0, 1)
    # Level and unwrapped as the context's 42 and 43 have it: the later pair are the arrowhead's
    # size and the turn of a block
    assert (t["ax"], t["ay"], t["wrap"]) == (2.5, 0, 0)


def too_large(page, text):
    """Whether the reader gives up on [text] as too large, rather than drawing it or hanging."""
    return page.evaluate("""(text) => {
      try { vwDxfRead(text, 1e7); return false; } catch (e) { if (e.tooMany) return true; throw e; }
    }""", text)


def test_an_arc_with_an_enormous_angle_is_still_drawn(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # A turn added to an angle that large changes nothing, so counting turns never ends
    s = sketch(page, dxf([(0, "ARC"), (10, 0), (20, 0), (40, 5), (50, 1e20), (51, 0)],
                         [(0, "ELLIPSE"), (10, 0), (20, 0), (11, 5), (21, 0), (40, 0.5), (41, 1e20), (42, 0)]))
    assert len(s["strokes"][0]["runs"]) == 2


def test_a_hatch_of_vanishing_dashes_is_filled_faint(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    edges = [(72, 1), (10, 0), (20, 0), (11, 10), (21, 0), (72, 1), (10, 10), (20, 0), (11, 10), (21, 10),
             (72, 1), (10, 10), (20, 10), (11, 0), (21, 10), (72, 1), (10, 0), (20, 10), (11, 0), (21, 0)]
    # Dashes too short to move a line on, and gaps alone, which draw nothing to count
    for dashes in ([(49, 1e-300), (49, -1e-300)], [(49, -1e-7), (49, -1e-7)]):
        pattern = [(53, 0), (43, 0), (44, 0.5), (45, 0), (46, 1), (79, 2)] + dashes
        s = sketch(page, dxf(square_hatch(edges, pattern)))
        assert not s["strokes"] and s["fills"][0]["faint"]


def nest(bottom):
    """Twenty blocks, each inserting the next ten times over, the last holding [bottom]."""
    blocks = []
    for b in range(20):
        blocks += [(0, "BLOCK"), (2, "B%d" % b), (70, 0), (10, 0), (20, 0)]
        if b < 19:
            for j in range(10):
                blocks += [(0, "INSERT"), (2, "B%d" % (b + 1)), (10, j), (20, 0)]
        else:
            blocks += bottom
        blocks.append((0, "ENDBLK"))
    return dxf([(0, "INSERT"), (2, "B0"), (10, 0), (20, 0)], blocks=blocks)


def test_filled_shapes_that_overlap_leave_no_hole(viewer, page, made):
    def square(x):
        return [(0, "SOLID"), (8, "0"), (62, 1), (10, x), (20, 0), (11, x + 10), (21, 0),
                (12, x), (22, 10), (13, x + 10), (23, 10)]

    # Two squares sharing the stretch from 5 to 10, and a hatch of one colour with them, from 21
    # to 27, whose own island from 22 to 26 is still clear
    island = [p if p[0] not in (10, 20) else (p[0], p[1] + (20 if p[0] == 10 else 0)) for p in nested_squares(2, 0)]
    island[4:4] = [(62, 1)]
    open_drawing(viewer, page, made("fills.dxf", dxf(square(0), square(5), island)))
    colours = page.evaluate("""() => [2, 7.5, 12, 21.5, 23].map(x => {
      const at = vwDrawToScreen(vwDrawView, vwDrawCss, x - vwDrawn.ox, 3 - vwDrawn.oy), k = vwDrawCss.dpr;
      return [...vwDrawCtx.getImageData(at[0] * k, at[1] * k, 1, 1).data].slice(0, 3); })""")
    assert colours == [[255, 0, 0]] * 4 + [[255, 255, 255]]


def test_filled_shapes_that_touch_show_no_line_between_them(viewer, page, made):
    """An area written as triangles, some wound one way and some the other, is one area to the eye"""
    def triangle(*corners):
        (ax, ay), (bx, by), (cx, cy) = corners
        return [(0, "SOLID"), (8, "0"), (62, 1), (10, ax), (20, ay), (11, bx), (21, by), (12, cx), (22, cy), (13, cx), (23, cy)]

    cells = [(x, y) for x in range(0, 40, 4) for y in range(0, 40, 4)]
    text = dxf(*[triangle((x, y), (x + 4, y), (x + 4, y + 4)) for x, y in cells],
               *[triangle((x, y), (x, y + 4), (x + 4, y + 4)) for x, y in cells])
    open_drawing(viewer, page, made("triangles.dxf", text))
    palest = page.evaluate("""() => {
      const c = document.createElement('canvas'), x = c.getContext('2d');
      c.width = c.height = 200;
      x.fillStyle = '#fff'; x.fillRect(0, 0, 200, 200);
      // Turned a little, or every side would fall on the edge of a pixel
      x.setTransform(2.74, 0.42, -0.42, 2.74, 100, 100);
      vwDrawFill(x, vwDrawn.fills[0]);
      const box = x.getImageData(70, 70, 60, 60).data;
      let most = 0;
      for (let i = 1; i < box.length; i += 4) most = Math.max(most, box[i]);
      return most;
    }""")
    assert palest <= 16


def test_blocks_nested_without_end_are_too_large_rather_than_endless(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    # Ten to the nineteenth copies, of words, a point or nothing, none of them lines to count
    assert too_large(page, nest([(0, "TEXT"), (10, 0), (20, 0), (40, 1), (1, "x")]))
    assert too_large(page, nest([(0, "POINT"), (10, 0), (20, 0)]))
    assert too_large(page, nest([]))


def test_text_in_a_legacy_code_page_is_read_in_it(viewer, page, made):
    text = dxf([(0, "TEXT"), (10, 0), (20, 0), (40, 2), (1, "Привет")],
               header=[(9, "$ACADVER"), (1, "AC1015"), (9, "$DWGCODEPAGE"), (3, "ANSI_1251")])
    open_drawing(viewer, page, made("cyrillic.dxf", text.encode("cp1251")))
    assert page.evaluate("() => vwDrawn.texts[0].lines[0]") == "Привет"


def test_a_line_pattern_is_kept_as_dash_and_gap_in_drawing_units(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    tables = [(0, "TABLE"), (2, "LTYPE"), (0, "LTYPE"), (2, "CENTER"), (73, 4), (40, 50),
              (49, 31.75), (49, -6.35), (49, 6.35), (49, -6.35), (0, "ENDTAB"),
              (0, "TABLE"), (2, "LAYER"), (0, "LAYER"), (2, "AXES"), (62, 7), (6, "CENTER"), (0, "ENDTAB")]
    s = sketch(page, dxf([(0, "LINE"), (8, "AXES"), (48, 2), (10, 0), (20, 0), (11, 100), (21, 0)],
                         header=[(9, "$LTSCALE"), (40, 0.5)], tables=tables))
    # Scaled by LTSCALE and the line's own scale: 0.5 times 2
    assert s["strokes"][0]["dashes"] == [31.75, 6.35, 6.35, 6.35]


def test_a_slow_drawing_moves_as_a_picture_and_is_drawn_in_full_when_still(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    # Taken as slow, as a drawing of hundreds of thousands of lines is, and every full draw counted
    page.evaluate("""() => { VW_DRAW_SLOW_POINTS = 0; vwDrawFrame();
      window.fullDraws = 0; const full = vwDrawFull;
      window.vwDrawFull = function () { window.fullDraws++; full(); }; }""")
    page.mouse.move(200, 300)
    page.mouse.down()
    for i in range(1, 16):
        page.mouse.move(200 - 4 * i, 300)
        page.wait_for_timeout(16)
    assert page.evaluate("() => window.fullDraws") == 0
    # Held still before lifting, so nothing is flicked on and only the wait for stillness can
    # bring the full picture back, with the finger still down
    page.wait_for_function("() => window.fullDraws > 0", timeout=2000)
    page.mouse.up()
    assert page.evaluate("() => vwDrawSnap.view.x === vwDrawView.x")


def read_time(page, text):
    """How long the reader takes over [text], in milliseconds."""
    return page.evaluate("(text) => { const t = performance.now(); vwDxfRead(text, 1e7); return performance.now() - t; }", text)


def test_a_spline_of_a_degree_no_drawing_uses_is_read_at_once(viewer, page, fixture_path):
    """
    The degree came from the file with no cap but the control point count, and each step of the
    curve costs its square: one spline of 2,000 points at degree 1,999, 34 KB, took 30 s.
    """
    reader(viewer, page, fixture_path)
    points = []
    for i in range(2000):
        points += [(10, i), (20, (i * 37) % 100)]
    text = dxf([(0, "SPLINE"), (71, 1999)] + points)
    took = read_time(page, text)
    assert took < 500, f"{took:.0f} ms"
    assert sketch(page, text)["count"] == 1


def nested_squares(n, style, solid=True):
    """A hatch of [n] squares one inside the next, of island style [style]."""
    paths = []
    for k in range(n):
        a, b = k + 1, 2 * n - k + 1
        paths += [(92, 3), (72, 0), (73, 1), (93, 4), (10, a), (20, a), (10, b), (20, a), (10, b), (20, b),
                  (10, a), (20, b), (97, 0)]
    head = [(0, "HATCH"), (8, "0"), (10, 0), (20, 0), (30, 0), (2, "SOLID" if solid else "P"),
            (70, 1 if solid else 0), (71, 0), (91, n)]
    tail = [(75, style), (76, 1)] + ([] if solid else [(52, 0), (41, 1), (77, 0), (78, 1)] + ACROSS) + [(98, 0)]
    return head + paths + tail


def round_hatch(corners):
    """A patterned hatch whose one path is a circle of radius 25 drawn with [corners] corners."""
    import math
    path = [(92, 3), (72, 0), (73, 1), (93, corners)]
    for i in range(corners):
        a = 2 * math.pi * i / corners
        path += [(10, round(25 * math.cos(a), 6)), (20, round(25 * math.sin(a), 6))]
    return ([(0, "HATCH"), (8, "0"), (10, 0), (20, 0), (30, 0), (2, "P"), (70, 0), (71, 0), (91, 1)] + path +
            [(97, 0), (75, 0), (76, 1), (52, 0), (41, 1), (77, 0), (78, 1)] + ACROSS + [(98, 0)])


def arrayed(entity, cols, rows):
    """[entity] in a block, inserted as an array of [cols] by [rows] copies."""
    blocks = [(0, "BLOCK"), (2, "H"), (70, 0), (10, 0), (20, 0)] + entity + [(0, "ENDBLK")]
    return dxf([(0, "INSERT"), (2, "H"), (10, 0), (20, 0), (70, cols), (71, rows), (44, 1000), (45, 1000)],
               blocks=blocks)


def test_a_hatch_of_dots_alone_is_measured_and_counted(viewer, page, fixture_path):
    reader(viewer, page, fixture_path)
    edges = [(72, 1), (10, 0), (20, 0), (11, 100), (21, 0), (72, 1), (10, 100), (20, 0), (11, 100), (21, 100),
             (72, 1), (10, 100), (20, 100), (11, 0), (21, 100), (72, 1), (10, 0), (20, 100), (11, 0), (21, 0)]
    dots = square_hatch(edges, [(53, 0), (43, 0.5), (44, 0.5), (45, 0), (46, 1), (79, 2), (49, 0), (49, -1)])
    s = sketch(page, dxf(dots))
    # A drawing of nothing else is fitted to them
    assert s["min"] == [0.5, 0.5] and s["max"] == [99.5, 99.5]
    # Ten thousand a copy, held in memory as a drawing's points are
    assert too_large(page, arrayed(dots, 40, 40))


def test_a_hatch_in_an_arrayed_block_is_worked_out_once(viewer, page, fixture_path):
    """
    Its outline was worked out again for every copy, islands and all: 300 nested squares in a
    block inserted 2,000 times, 24 KB, took 12 s, far inside the budgets for entities and points.
    """
    reader(viewer, page, fixture_path)
    # Each about a quarter of its limit once worked out once, on a Mac; the last is a pattern's
    # lines cut against a boundary of thousands of corners
    cases = {
        "solid": (arrayed(nested_squares(300, 1), 40, 50), 1000),
        "patterned": (arrayed(nested_squares(300, 1, solid=False), 40, 50), 2000),
        "round": (arrayed(round_hatch(5000), 40, 50), 800),
    }
    slow = {}
    for name, (text, most) in cases.items():
        took = read_time(page, text)
        if took >= most:
            slow[name] = round(took)
    assert slow == {}
    # Each copy still keeps the outside and the islands just inside it, where it was put
    s = sketch(page, arrayed(nested_squares(3, 1), 2, 1))
    xy = s["fills"][0]["xy"]
    # Two copies of two squares, each closed in six points
    assert len(xy) == 2 * 2 * 6 * 2
    assert min(xy[0::2]) == 1 and max(xy[0::2]) == 1007


def test_a_hatch_of_thousands_of_islands_keeps_them_all_rather_than_sort_them(viewer, page, fixture_path):
    """Sorting which path holds which costs paths times points: 594 ms for 6,000 squares on a Mac."""
    reader(viewer, page, fixture_path)
    text = dxf(nested_squares(6000, 1))
    took = read_time(page, text)
    assert took < 200, f"{took:.0f} ms"
    assert len(sketch(page, text)["fills"][0]["xy"]) == 6000 * 6 * 2
