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
        strokes: strokes, fills: fills, texts: s.texts, skipped: s.skipped, paper: !!s.paper };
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


def test_a_layer_that_is_off_is_not_drawn(viewer, page):
    open_drawing(viewer, page, "plate.dxf")
    img = picture(page)
    w, h = img.size
    px = img.load()
    # The off line runs corner to corner through where the plate is drawn; outside the plate,
    # on that diagonal, there would be ink
    box = ink(img, LIGHT_GROUND)
    assert box is not None
    for t in (0.1, 0.2):
        x, y = int(box[0] * t), int(box[3] + (h - 80 - box[3]) * (1 - t))
        assert px[x, y] == LIGHT_GROUND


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
