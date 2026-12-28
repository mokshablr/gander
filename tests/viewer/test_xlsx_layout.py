"""
xlsx.html as Excel draws a sheet: its grid, headings, sizes, alignment, borders, frozen panes and
tabs, a tapped cell shown whole in the bar above the tabs, and the page's own zoom.

Most of it is checked on layout.xlsx, which tests/fixtures/README.md describes cell by cell.
"""

from xml.sax.saxutils import quoteattr

import pytest

from helpers import big_sheet, near, small_xlsx, wait_until_done
from test_xlsx import LOOK, NONE, rgb, contrast, wait_for_sheet

# A cell's box and computed style, by its address
CELL = """(address) => {
  const td = vwCellAt(address);
  if (!td) return null;
  const cs = getComputedStyle(td), box = td.getBoundingClientRect();
  return {
    left: box.left, right: box.right, top: box.top, width: box.width, height: box.height,
    text: td.textContent, align: cs.textAlign, valign: cs.verticalAlign, white: cs.whiteSpace,
    family: cs.fontFamily, size: parseFloat(cs.fontSize), padLeft: parseFloat(cs.paddingLeft),
    right_: [cs.borderRightWidth, cs.borderRightStyle, cs.borderRightColor],
    bottom: [cs.borderBottomWidth, cs.borderBottomStyle, cs.borderBottomColor],
    colspan: td.colSpan, rowspan: td.rowSpan, classes: td.className, html: td.innerHTML,
    rowHeight: td.parentNode.getBoundingClientRect().height
  };
}"""

TABS = "() => [...document.querySelectorAll('#tabs button')].map(b => [b.textContent, b.getAttribute('aria-selected')])"

BAR = "() => { const b = document.getElementById('cellbar'); return b.hidden ? null : b.innerText; }"


def opened(viewer, page, name="layout.xlsx", **params):
    viewer("xlsx.html", name, **params)
    wait_for_sheet(page)
    wait_until_done(page)
    return lambda address: page.evaluate(CELL, address)


def tab(page, name):
    page.locator("#tabs button", has_text=name).click()
    page.wait_for_function(
        "(n) => [...document.querySelectorAll('#tabs button')].some(b => b.textContent === n && b.classList.contains('active'))",
        arg=name)


# ---------------------------------------------------------------------------
# The workbook: which sheet opens, which are hidden
# ---------------------------------------------------------------------------

def test_a_workbook_opens_on_the_sheet_it_was_saved_showing(viewer, page):
    """Gander always opened the first sheet, which a reader may never have been meant to look at"""
    opened(viewer, page)
    assert [name for name, selected in page.evaluate(TABS) if selected == "true"] == ["Layout"]


def test_a_hidden_sheet_has_no_tab_and_is_not_drawn(viewer, page):
    opened(viewer, page)
    assert [name for name, _ in page.evaluate(TABS)] == ["Cover", "Layout", "No grid", "No headings", "Right to left",
                                                         "Rules", "Table", "Art", "Frozen tall"]
    assert "Kept out of sight" not in page.text_content("#sheet")


def test_the_tabs_are_at_the_foot_of_the_screen_and_say_which_is_chosen(viewer, page):
    opened(viewer, page)
    box = page.evaluate("() => document.getElementById('tabs').getBoundingClientRect().toJSON()")
    assert box["bottom"] == pytest.approx(page.evaluate("innerHeight"), abs=1)
    assert box["height"] >= 48
    roles = page.evaluate("() => [document.getElementById('tabs').getAttribute('role'),"
                          " ...[...document.querySelectorAll('#tabs button')].map(b => b.getAttribute('role'))]")
    assert set(roles) == {"tablist", "tab"} and roles[0] == "tablist"


def test_a_tab_the_workbook_colours_shows_its_colour(viewer, page):
    opened(viewer, page)
    colours = page.evaluate(
        "() => [...document.querySelectorAll('#tabs button')].map(b => getComputedStyle(b, '::after').backgroundColor)")
    assert colours[1] == "rgb(192, 0, 0)"
    assert colours[0] in ("rgba(0, 0, 0, 0)", "")


# ---------------------------------------------------------------------------
# The grid: headings, sizes, what is hidden
# ---------------------------------------------------------------------------

def test_the_columns_have_their_letters_and_the_rows_their_numbers(viewer, page):
    opened(viewer, page)
    letters = page.evaluate("() => [...document.querySelectorAll('#grid .vw-head th.vw-ch')].map(t => t.dataset.n)")
    assert letters[:4] == ["A", "C", "D", "E"]
    numbers = page.evaluate("() => [...document.querySelectorAll('#grid th.vw-rh')].map(t => t.dataset.n)")
    assert numbers[:5] == ["1", "2", "3", "5", "6"]


def test_the_letters_and_numbers_are_no_text_a_search_or_a_copy_could_take(viewer, page):
    """Drawn from an attribute by CSS, so a search for 12 finds the 12 in a cell and never a row's number"""
    opened(viewer, page)
    assert page.evaluate("() => [...document.querySelectorAll('#grid th')].every(t => t.textContent === '')")
    assert page.evaluate(
        "() => getComputedStyle(document.querySelector('#grid th.vw-ch'), '::before').content") == '"A"'


def test_hidden_rows_and_columns_are_left_out_with_a_mark_where_they_were(viewer, page):
    cell = opened(viewer, page)
    assert cell("B3") is None and cell("A4") is None
    text = page.text_content("#sheet")
    assert "In a hidden column" not in text and "In a hidden row" not in text
    assert page.evaluate("() => document.querySelector('#grid th.vw-ch[data-n=\"C\"]').classList.contains('vw-gap')")
    assert page.evaluate("() => document.querySelector('#grid th.vw-rh[data-n=\"5\"]').classList.contains('vw-gap')")


def test_columns_are_as_wide_and_rows_as_tall_as_the_file_makes_them(viewer, page):
    """
    20 characters is 140 px, 6 is 42 and Excel's default 64, by ECMA-376's sum with Calibri's 7 px
    digit; 30 points is 40 px and the default 15 points 20. Gander sized every column to its widest
    text, and every row to its text, so an empty row was a sliver.
    """
    cell = opened(viewer, page)
    assert cell("A3")["width"] == pytest.approx(140, abs=0.5)
    assert cell("C3")["width"] == pytest.approx(42, abs=0.5)
    assert cell("D3")["width"] == pytest.approx(64, abs=0.5)
    assert cell("A2")["rowHeight"] == pytest.approx(40, abs=0.5)
    assert cell("A1")["rowHeight"] == pytest.approx(20, abs=0.5)
    assert cell("A7")["rowHeight"] == pytest.approx(20, abs=0.5)


def test_the_grid_runs_on_past_the_last_cell_to_fill_the_screen(viewer, page):
    """As Excel's does, rather than ending in a table at the top of an empty page"""
    opened(viewer, page, "budget.xlsx")
    rows = page.evaluate("() => document.querySelectorAll('#grid tr[data-r]').length")
    assert rows > 30
    width = page.evaluate("() => document.getElementById('grid').getBoundingClientRect().width")
    assert width == pytest.approx(page.evaluate("innerWidth"), abs=64)


def test_a_sheet_a_search_lays_out_over_the_keyboard_fills_the_screen_once_it_is_down(viewer, page, port):
    count = "() => document.querySelectorAll('#grid tr[data-r]').length"
    opened(viewer, page)
    tab(page, "Table")
    rows = page.evaluate(count)

    opened(viewer, page)
    size = page.viewport_size
    page.set_viewport_size({"width": size["width"], "height": 260})
    page.wait_for_function("() => innerHeight === 260")
    p = port()
    # The first search lays out every sheet
    p.query("nowhere in it")
    p.wait_for_count(0, 0)
    page.set_viewport_size(size)
    tab(page, "Table")
    assert page.evaluate(count) == rows


# ---------------------------------------------------------------------------
# Cells: alignment, fonts, borders, text running on
# ---------------------------------------------------------------------------

def test_numbers_go_to_the_right_text_to_the_left_and_true_to_the_middle(viewer, page):
    """Excel's General alignment, where Gander set everything to the left"""
    cell = opened(viewer, page)
    assert cell("F3")["align"] == "right"
    assert cell("A3")["align"] in ("left", "start")
    assert cell("G3")["align"] == "center"


def test_a_cells_alignment_indent_and_wrapping_are_the_files(viewer, page):
    cell = opened(viewer, page)
    assert cell("D3")["align"] == "right"
    assert cell("D5")["align"] == "center" and cell("D5")["valign"] == "middle"
    assert cell("A3")["valign"] == "bottom"
    assert cell("D7")["padLeft"] > 15
    assert cell("E3")["white"] == "pre-wrap"
    assert cell("E3")["rowHeight"] > 50


def test_a_row_set_short_by_hand_keeps_its_height_and_cuts_its_wrapped_text_off(viewer, page):
    cell = opened(viewer, page)
    assert cell("E6")["rowHeight"] == pytest.approx(16, abs=1)
    assert "vw-clip" in cell("E6")["html"]


def test_turned_text_is_turned(viewer, page):
    cell = opened(viewer, page)
    assert 'class="vw-up"' in cell("A8")["html"]
    assert 'class="vw-down"' in cell("E8")["html"]
    assert 'class="vw-stack"' in cell("F8")["html"]


def test_a_cells_font_and_size_are_the_files(viewer, page):
    """
    20 points is 26.67 px. Calibri, the workbook's own, is drawn in Roboto Condensed on a phone,
    whose digits are as wide as Calibri's, so text that fits a column in Excel fits it here.
    """
    cell = opened(viewer, page)
    big = cell("A9")
    assert big["size"] == pytest.approx(26.67, abs=0.05)
    assert big["family"].startswith('"Times New Roman"') and big["family"].endswith("serif")
    assert cell("A10")["family"].endswith("monospace")
    normal = cell("A11")
    assert normal["size"] == pytest.approx(14.67, abs=0.05)
    assert normal["family"].startswith("Calibri") and "sans-serif-condensed" in normal["family"]


def test_a_cells_borders_are_drawn_the_heavier_where_two_cells_give_one_edge(viewer, page):
    """E10's right side is thin, F10's left medium dashed red: the edge they share is the dashed one"""
    cell = opened(viewer, page)
    boxed = cell("E10")
    assert boxed["right_"] == ["2px", "dashed", "rgb(255, 0, 0)"]
    assert boxed["bottom"] == ["1px", "solid", "rgb(0, 0, 0)"]
    # Its top is the bottom of the cell above, which draws that edge
    assert cell("E9")["bottom"] == ["1px", "solid", "rgb(0, 0, 0)"]
    assert cell("E11")["bottom"] == ["2px", "solid", "rgb(0, 0, 255)"]
    assert cell("E12")["bottom"][:2] == ["3px", "double"]


def test_a_filled_cell_covers_the_gridlines_round_it(viewer, page):
    cell = opened(viewer, page)
    assert cell("G18")["right_"][2] == NONE
    assert cell("G18")["bottom"][2] == NONE
    assert cell("F18")["right_"][2] == NONE
    assert cell("E18")["right_"][2] != NONE


def test_the_colour_a_number_format_gives_a_value_shows(viewer, page):
    """#,##0;[Red]-#,##0: SheetJS writes the number and drops the colour"""
    opened(viewer, page)
    assert page.evaluate(LOOK, "E16")["ink"] == "rgb(255, 0, 0)"
    assert page.evaluate(LOOK, "F16")["ink"] == "rgb(0, 0, 0)"


def test_a_formats_colour_is_of_the_section_that_writes_the_value(viewer, page, made):
    """A section with a condition is picked by it: 80 was written by the blue section and drawn in red"""
    formats = ["[Red][<50]0;[Blue]0", "[Red][<0]0;[Blue][>=100]0;[Green]0", "[Red]0;[Blue][<-5]0;[Green]0", "[Red]0;[Blue]@"]
    cases = [(20, 0, "red"), (80, 0, "blue"), (-1, 1, "red"), (100, 1, "blue"), (50, 1, "lime"),
             (-9, 2, "blue"), (-2, 2, "blue"), (-2, 3, "red")]
    rows = "".join(f'<row r="{k + 1}"><c r="A{k + 1}" s="{f + 1}"><v>{v}</v></c></row>' for k, (v, f, _) in enumerate(cases))
    xfs = "".join(f'<xf numFmtId="{200 + k}"/>' for k in range(len(formats)))
    opened(viewer, page, small(made, rows, xfs, numfmts=formats))
    names = {"rgb(255, 0, 0)": "red", "rgb(0, 0, 255)": "blue", "rgb(0, 255, 0)": "lime"}
    assert [names.get(page.evaluate(LOOK, f"A{k + 1}")["ink"]) for k in range(len(cases))] == [ink for _, _, ink in cases]


def test_a_time_below_nought_is_written_where_the_workbook_counts_from_1904(viewer, page, made):
    """It was an empty cell; Excel allows one in such a workbook, as for hours owed"""
    rows = '<row r="1"><c r="A1" s="1"><v>-1.5</v></c><c r="B1" s="1"><v>1.5</v></c><c r="C1" s="2"><v>-1</v></c></row>'
    cell = opened(viewer, page, small(made, rows, '<xf numFmtId="46"/><xf numFmtId="200"/>', [14] * 3, ["yyyy-mm-dd"],
                                      book='<workbookPr date1904="1"/>'))
    assert [cell(a)["text"] for a in ("A1", "B1", "C1")] == ["-36:00:00", "36:00:00", "-1904-01-02"]
    tap(page, "A1")
    assert page.evaluate(BAR).split("\n") == ["A1", "-36:00:00"]


def test_a_half_is_rounded_away_from_nought_as_excel_rounds_it(viewer, page, made):
    """SheetJS rounds the double, a hair under 2.675, and -2.5 towards nought"""
    cases = [(2.675, "#,##0.00", "2.68"), (1.005, "0.00", "1.01"), (10.235, "$#,##0.00", "$10.24"), (0.285, "0%", "29%"),
             (0.0725, "0.0%", "7.3%"), (-2.5, "0", "-3"), (-1.005, '#,##0.00;[Red](#,##0.00)', "(1.01)"),
             (2500, "0,", "3"), (1.225, "0.00E+00", "1.23E+00"), (0.5, "0", "1"), (99.995, "0.00", "100.00"),
             # No half: as they were
             (2.6749, "0.00", "2.67"), (2.5, "# ?/?", "2 1/2"), (0.25, "h:mm", "6:00"), (2.675, "General", "2.675"),
             (123456789012345, "0.00", "123456789012345.00")]
    styles = (
        "<numFmts>" + "".join(f'<numFmt numFmtId="{200 + k}" formatCode={quoteattr(fmt)}/>' for k, (_, fmt, _) in enumerate(cases))
        + "</numFmts><cellXfs>" + "".join(f'<xf numFmtId="{200 + k}" applyNumberFormat="1"/>' for k in range(len(cases))) + "</cellXfs>"
    )
    rows = "".join(f'<row r="{k + 1}"><c r="A{k + 1}" s="{k}"><v>{value}</v></c></row>' for k, (value, _, _) in enumerate(cases))
    data = small_xlsx(rows, styles=styles, before_data='<cols><col min="1" max="1" width="40" customWidth="1"/></cols>')
    opened(viewer, page, made("halves.xlsx", data))
    assert [page.evaluate(CELL, f"A{n}")["text"] for n in range(1, len(cases) + 1)] == [shown for _, _, shown in cases]


def test_every_half_cent_is_rounded_up(viewer, page):
    opened(viewer, page)
    wrong = page.evaluate("""() => {
      const wrong = [];
      for (let n = 0; n < 100000; n += 7) {
        const v = Number(n + '.5e-2'), cell = { t: 'n', v, z: '0.00' }, up = ((n + 1) / 100).toFixed(2);
        const got = halfRounded(cell, XLSX.SSF.format('0.00', v));
        if (got !== up || vwRound(-v, 2) !== -Number(up)) wrong.push([v, got, vwRound(-v, 2)]);
      }
      return wrong;
    }""")
    assert wrong == []


def test_text_runs_on_over_the_empty_cells_beside_it(viewer, page):
    """
    A1's title runs on out of frozen column A into the columns that scroll, carried on in C1, the
    first of them, from where it begins; G19's, set right, runs left over F19 and stops at E19.
    """
    cell = opened(viewer, page)
    title = cell("A1")
    assert "vw-sp" in title["html"]
    assert page.evaluate("() => vwCellAt('A1').querySelector('.vw-sp').getBoundingClientRect().width") > 200
    carried = cell("C1")
    assert "on over the empty cells" in carried["text"]
    assert page.evaluate("() => vwCellAt('C1').querySelector('.vw-sp').getBoundingClientRect().left") == \
        pytest.approx(page.evaluate("() => vwCellAt('A1').querySelector('.vw-sp').getBoundingClientRect().left")
                      + 3, abs=1.5)
    runs = page.evaluate("() => vwCellAt('G19').querySelector('.vw-sp').getBoundingClientRect().toJSON()")
    assert runs["left"] >= cell("E19")["right"] - 0.5
    # The gridline between F19 and G19 goes under the text, the one it stops at stays
    assert cell("F19")["right_"][2] == NONE
    assert cell("E19")["right_"][2] != NONE


def test_a_number_too_wide_for_its_column_shows_as_excel_shows_it(viewer, page):
    """
    Fewer places for a General number, and ### for a date: cut off at its edge, as Gander drew it,
    1,234,567.891 read as 567.891, and that is a different number.
    """
    cell = opened(viewer, page)
    general = cell("C3")["text"]
    assert general == "#" * len(general) or general.replace(".", "").replace("E+", "").isdigit()
    assert set(cell("C5")["text"]) == {"#"}


def small(made, rows, xfs="", cols=(), numfmts=(), fonts="", dxfs="", before="", **parts):
    """
    A one-sheet workbook of [rows] as XML, whose styles 1 and on are [xfs], formats 200 and on
    [numfmts], a list of codes, columns [cols], a list of widths in characters, and whose style
    sheet begins with [fonts] and ends with [dxfs].
    """
    formats = "".join(f'<numFmt numFmtId="{200 + k}" formatCode={quoteattr(code)}/>' for k, code in enumerate(numfmts))
    widths = "".join(f'<col min="{k + 1}" max="{k + 1}" width="{w}" customWidth="1"/>' for k, w in enumerate(cols))
    return made("small.xlsx", small_xlsx(
        rows, styles=f"<numFmts>{formats}</numFmts>{fonts}<cellXfs><xf/>{xfs}</cellXfs>{dxfs}",
        before_data=before + (f"<cols>{widths}</cols>" if widths else ""), **parts))


@pytest.mark.parametrize("row", ["", ' ht="15" customHeight="1"'], ids=["row-grows", "row-set-by-hand"])
def test_a_number_too_wide_is_never_cut_or_broken_where_it_is_merged_wrapped_or_fills(viewer, page, made, row):
    """1,234,567.89 cut at a merge's edge read 1,234, and one broken across lines lost its end in a row set short"""
    xfs = ('<xf numFmtId="200"/>' '<xf numFmtId="200"><alignment wrapText="1"/></xf>'
           '<xf numFmtId="200"><alignment horizontal="fill"/></xf>' '<xf numFmtId="200"><alignment horizontal="justify"/></xf>'
           '<xf><alignment wrapText="1"/></xf>')
    value = "<v>1234567.89</v>"
    rows = (f'<row r="1"{row}><c r="A1" s="1">{value}</c><c r="C1"><v>1</v></c></row>'
            + "".join(f'<row r="{r}"{row}><c r="A{r}" s="{r}">{value}</c><c r="B{r}"><v>1</v></c></row>' for r in (2, 3, 4))
            + f'<row r="5"{row}><c r="A5" s="2"><v>1</v></c><c r="C5" s="5">{value}</c><c r="D5"><v>1</v></c></row>')
    cell = opened(viewer, page, small(made, rows, xfs, [5, 3, 9], ["#,##0.00"],
                                      after_data='<mergeCells count="1"><mergeCell ref="A1:B1"/></mergeCells>'))
    for r in (1, 2, 3, 4):
        assert set(cell(f"A{r}")["text"]) == {"#"}, r
        assert cell(f"A{r}")["height"] < 25, r
    # A General one is shown to fewer places instead, as it is in a cell that does not wrap
    assert float(cell("C5")["text"]) == pytest.approx(1234567.89, rel=1e-4) and cell("C5")["height"] < 25
    assert cell("A5")["text"] == "1.00"


def test_a_date_too_wide_for_a_cell_that_wraps_goes_on_more_lines_whole(viewer, page, made):
    """A course list from Google Sheets showed its dates as ###, in a column a phone cannot widen"""
    xfs = ('<xf numFmtId="200"><alignment wrapText="1"/></xf>' '<xf numFmtId="201"><alignment wrapText="1"/></xf>'
           '<xf numFmtId="200"/>')
    date = "<v>46405</v>"
    rows = (f'<row r="1"><c r="A1" s="1">{date}</c><c r="B1"><v>1</v></c></row>'
            f'<row r="2"><c r="A2" s="2">{date}</c><c r="B2"><v>1</v></c></row>'
            f'<row r="3"><c r="A3" s="3">{date}</c><c r="B3"><v>1</v></c></row>'
            f'<row r="4" ht="15" customHeight="1"><c r="A4" s="1">{date}</c><c r="B4"><v>1</v></c></row>')
    cell = opened(viewer, page, small(made, rows, xfs, [11, 9], ["mmmm d, yyyy", "yyyy-mm-dd-yyyy-mm-dd"]))
    assert cell("A1")["text"] == "January 18, 2027" and cell("A1")["height"] > 30
    # One with no space to break at, one not set to wrap, and one in a row that cannot grow
    for ref in ("A2", "A3", "A4"):
        assert set(cell(ref)["text"]) == {"#"}, ref


@pytest.mark.parametrize("points, code, chars, whole", [
    # Wide enough for the date's longest word, and not for all of it, in any font a machine has
    (30, "dd-mmm-yyyy hh:mm", 13, True), (25, "dd-mmm-yyyy hh:mm", 13, False),
    (45, "dddd mmmm dd yyyy", 11, True), (30, "dddd mmmm dd yyyy", 11, False),
])
def test_a_date_wraps_in_a_row_set_by_hand_only_where_all_its_lines_fit(viewer, page, made, points, code, chars, whole):
    """Every row set by hand showed ###, one tall enough for the date's lines too"""
    xfs = '<xf numFmtId="200"><alignment wrapText="1"/></xf>'
    rows = (f'<row r="1" ht="{points}" customHeight="1"><c r="A1" s="1"><v>46405.5</v></c>'
            '<c r="B1"><v>1</v></c></row>')
    cell = opened(viewer, page, small(made, rows, xfs, [chars, 9], [code]))
    shown = cell("A1")
    assert shown["rowHeight"] == pytest.approx(points * 4 / 3, abs=1)
    if not whole:
        assert set(shown["text"]) == {"#"}
        return
    assert "2027" in shown["text"]
    # None of it is cut off at the row's foot
    assert page.evaluate("""() => {
      const clip = vwCellAt('A1').querySelector('.vw-clip');
      return clip.scrollHeight <= clip.clientHeight && clip.clientHeight > 30;
    }""")


def test_a_number_whose_format_breaks_its_line_keeps_the_break_where_its_cell_wraps(viewer, page, made):
    rows = '<row r="1"><c r="A1" s="1"><v>12</v></c><c r="B1"><v>1</v></c></row>'
    xfs = '<xf numFmtId="200"><alignment wrapText="1"/></xf>'
    cell = opened(viewer, page, small(made, rows, xfs, [9, 9], ['0"\npieces"']))
    assert cell("A1")["html"] == "12<br>pieces" and cell("A1")["height"] > 30


def test_text_set_to_fill_its_cell_is_cut_off_at_its_edge(viewer, page, made):
    """It was drawn on over what the next cell holds"""
    rows = '<row r="1"><c r="A1" s="1" t="str"><v>Words that need far more room than this</v></c><c r="B1" t="str"><v>Next</v></c></row>'
    opened(viewer, page, small(made, rows, '<xf><alignment horizontal="fill"/></xf>', [9, 9]))
    assert page.evaluate("() => getComputedStyle(vwCellAt('A1')).overflowX") == "hidden"


def test_a_merged_range_spans_its_cells_with_its_text_in_the_first(viewer, page):
    cell = opened(viewer, page)
    merged = cell("E14")
    assert (merged["colspan"], merged["rowspan"]) == (3, 2)
    assert merged["text"] == "Merged" and merged["align"] == "center"


def test_a_note_is_marked_on_its_cell(viewer, page):
    cell = opened(viewer, page)
    assert "vw-cm" in cell("A12")["classes"]
    assert "vw-cm" not in cell("A11")["classes"]


# ---------------------------------------------------------------------------
# Sheets that turn things off, or run the other way
# ---------------------------------------------------------------------------

def test_a_sheet_with_its_gridlines_off_draws_only_its_borders(viewer, page):
    cell = opened(viewer, page)
    tab(page, "No grid")
    assert cell("A1")["right_"][2] == NONE and cell("C5")["bottom"][2] == NONE
    assert cell("B2")["bottom"] == ["1px", "solid", "rgb(0, 0, 0)"]


def test_a_sheet_that_hides_its_zeros_leaves_their_cells_empty(viewer, page, made):
    """And the bar still says what such a cell holds, as Excel's does"""
    rows = '<row r="1"><c r="A1"><v>0</v></c><c r="B1" s="1"><v>0</v></c><c r="C1"><v>5</v></c><c r="D1" t="str"><v>0</v></c></row>'
    view = '<sheetViews><sheetView showZeros="0" workbookViewId="0"/></sheetViews>'
    cell = opened(viewer, page, small(made, rows, '<xf numFmtId="20"/>', before=view))
    assert [cell(a)["text"] for a in ("A1", "B1", "C1", "D1")] == ["", "", "5", "0"]
    tap(page, "A1")
    assert page.evaluate(BAR).split("\n")[:2] == ["A1", "0"]


def test_an_xls_sheet_that_hides_its_zeros_does_too(viewer, page, made, fixture_path):
    """budget.xls with C2 made nought, and its first sheet's WINDOW2 record set to hide such cells"""
    data = bytearray(fixture_path("budget.xls").read_bytes())
    number = data.index(b"\x7e\x02\x0a\x00\x01\x00\x02\x00") + 10
    data[number:number + 4] = b"\x02\x00\x00\x00"
    assert opened(viewer, page, made("nought.xls", bytes(data)))("C2")["text"].startswith("0")
    data[data.index(b"\x3e\x02\x12\x00") + 4] &= ~0x10
    assert opened(viewer, page, made("nought.xls", bytes(data)))("C2")["text"] == ""


def test_a_sheet_with_its_headings_off_has_no_letters_or_numbers(viewer, page):
    opened(viewer, page)
    tab(page, "No headings")
    assert page.evaluate("() => document.querySelectorAll('#grid th').length") == 0
    assert "No letters or numbers" in page.text_content("#sheet")


def test_a_sheet_that_runs_right_to_left_has_column_a_at_the_right(viewer, page):
    cell = opened(viewer, page)
    tab(page, "Right to left")
    assert page.evaluate("() => document.documentElement.dir") == "rtl"
    assert cell("A1")["left"] > cell("B1")["left"]
    tab(page, "Layout")
    assert page.evaluate("() => document.documentElement.dir") == ""


# ---------------------------------------------------------------------------
# Conditional formatting, which Excel works out as a sheet opens
# ---------------------------------------------------------------------------

def rules(viewer, page):
    opened(viewer, page)
    tab(page, "Rules")
    return lambda address: page.evaluate(LOOK, address)


def test_a_value_over_a_limit_is_highlighted_as_its_rule_says(viewer, page):
    """Over 100: a light red fill and dark red text, Excel's own pair"""
    look = rules(viewer, page)
    assert look("B3")["fill"] == "rgb(255, 199, 206)" and look("B3")["ink"] == "rgb(156, 0, 6)"
    assert look("B2")["fill"] == NONE


RED = '<dxfs><dxf><fill><patternFill><bgColor rgb="FFFF0000"/></patternFill></fill></dxf></dxfs>'


def lit(viewer, page, made, rows, ref, rule, count, **parts):
    """Which of A1 down to A[count] a rule over [ref] fills red; styles 1 and 2 are a time and a date"""
    rule = f'<conditionalFormatting sqref="{ref}"><cfRule dxfId="0" priority="1" {rule}</cfRule></conditionalFormatting>'
    opened(viewer, page, small(made, rows, '<xf numFmtId="20"/><xf numFmtId="14"/>', [12], after_data=rule, dxfs=RED, **parts))
    return [n for n in range(1, count + 1) if page.evaluate(LOOK, f"A{n}")["fill"] == "rgb(255, 0, 0)"]


def test_a_rule_on_times_of_day_counts_them_as_shares_of_a_day(viewer, page, made):
    """6:00 was a day and a quarter to a rule for times after 9:00, as SheetJS dates one"""
    rows = "".join(f'<row r="{n}"><c r="A{n}" s="1"><v>{v}</v></c></row>' for n, v in enumerate((0.25, 0.5, 59.5), 1))
    assert lit(viewer, page, made, rows, "A1:A3", 'type="cellIs" operator="between"><formula>0.375</formula><formula>59.6</formula>', 3) == [2, 3]


@pytest.mark.parametrize("rule", ['type="cellIs" operator="greaterThan"><formula>44000</formula>',
                                  'type="expression"><formula>A1&gt;DATE(2024,6,19)</formula>',
                                  'type="expression"><formula>AND(YEAR(A1)=2024,MONTH(A1)=7)</formula>'])
def test_a_rule_on_dates_counts_from_1904_where_the_workbook_does(viewer, page, made, rule):
    """44000 is 19 June 2024 there; its dates were counted from 1900, so every one was past it"""
    rows = "".join(f'<row r="{n}"><c r="A{n}" s="2"><v>{v}</v></c></row>' for n, v in enumerate((43990, 44020), 1))
    assert lit(viewer, page, made, rows, "A1:A2", rule, 2, book='<workbookPr date1904="1"/>') == [2]


def test_a_rule_given_as_a_formula_is_worked_out_for_each_cell(viewer, page):
    """=$A1="Done", relative to the range's first row, so each row tests its own"""
    look = rules(viewer, page)
    assert look("A1")["fill"] == "rgb(198, 239, 206)" and look("A3")["fill"] == "rgb(198, 239, 206)"
    assert look("A2")["fill"] == NONE


@pytest.mark.parametrize("ref", ["A2:A3 A5:A6", "A5:A6 A2:A3"])
def test_a_formula_rule_counts_from_the_top_left_of_all_its_ranges(viewer, page, made, ref):
    """Counted from the range named first, the second of these lit the row three below"""
    rows = "".join(f'<row r="{n}"><c r="A{n}"><v>{n}</v></c>' + ('<c r="B3" t="str"><v>Done</v></c>' if n == 3 else "") + "</row>"
                   for n in range(1, 10))
    assert lit(viewer, page, made, rows, ref, 'type="expression"><formula>$B2="Done"</formula>', 9) == [3]


def test_a_colour_scale_runs_from_its_lowest_colour_to_its_highest(viewer, page):
    look = rules(viewer, page)
    low, high = rgb(look("C1")["fill"]), rgb(look("C6")["fill"])
    assert low == (0xF8, 0x69, 0x6B) and high == (0x63, 0xBE, 0x7B)
    middle = rgb(look("C4")["fill"])
    assert middle[0] > 200 and middle[1] > 200


def test_a_data_bar_is_as_long_as_its_number(viewer, page):
    rules(viewer, page)
    bars = page.evaluate("""() => ['D1', 'D6'].map(a => [vwCellAt(a).style.getPropertyValue('--vw-bar'),
      getComputedStyle(vwCellAt(a)).backgroundImage])""")
    assert [b[0] for b in bars] == ["10%", "90%"]
    assert all("linear-gradient" in b[1] for b in bars)


@pytest.mark.parametrize("colour", ['auto="1"', 'theme="99"', 'indexed="200"'])
def test_a_bar_or_a_scale_in_a_colour_that_cannot_be_made_out_costs_the_sheet_nothing_else(viewer, page, made, colour):
    """The bar kept the workbook from opening, and the scale took every other rule off its sheet"""
    ends = '<cfvo type="min"/><cfvo type="max"/>'
    rows = "".join(f'<row r="{n}"><c r="A{n}"><v>{n}</v></c><c r="B{n}"><v>{n}</v></c></row>' for n in (1, 2, 3))
    rules = (f'<conditionalFormatting sqref="A1:A3"><cfRule type="dataBar" priority="1"><dataBar>{ends}<color {colour}/></dataBar>'
             f'</cfRule></conditionalFormatting><conditionalFormatting sqref="B1:B3"><cfRule type="colorScale" priority="2"><colorScale>{ends}'
             f'<color {colour}/><color rgb="FF00FF00"/></colorScale></cfRule><cfRule type="cellIs" operator="greaterThan" dxfId="0" priority="3">'
             '<formula>2</formula></cfRule></conditionalFormatting>')
    opened(viewer, page, small(made, rows, after_data=rules, dxfs=RED))
    assert "rgb(99, 142, 198)" in page.evaluate("() => getComputedStyle(vwCellAt('A3')).backgroundImage")
    assert [page.evaluate(LOOK, f"B{n}")["fill"] for n in (1, 2, 3)] == [NONE, NONE, "rgb(255, 0, 0)"]


def test_the_top_value_and_text_containing_a_word_take_their_rules(viewer, page):
    look = rules(viewer, page)
    assert look("B3")["weight"] == "700" and look("B6")["weight"] == "400"
    assert look("A4")["ink"] == "rgb(255, 0, 0)"


def test_duplicate_values_are_marked(viewer, page):
    look = rules(viewer, page)
    for address in ("E1", "E3", "E2", "E6"):
        assert look(address)["fill"] == "rgb(255, 235, 156)", address
    assert look("E4")["fill"] == NONE


def test_a_rule_whose_formula_gander_does_not_work_out_draws_nothing(viewer, page):
    """A COUNTIF over a range: guessed, it would colour the cells black"""
    look = rules(viewer, page)
    assert look("F1")["fill"] == NONE


# ---------------------------------------------------------------------------
# A table, in a style Excel holds and the workbook only names
# ---------------------------------------------------------------------------

def test_a_table_is_drawn_in_its_style_header_bands_and_lines(viewer, page):
    """TableStyleMedium2, Excel's default: the accent under white bold text, light bands, tinted lines"""
    opened(viewer, page)
    tab(page, "Table")
    look = lambda a: page.evaluate(LOOK, a)
    cell = lambda a: page.evaluate(CELL, a)
    header = look("A1")
    accent = rgb(header["fill"])
    assert accent[2] > accent[0] + 60, "the header takes the theme's first accent, a blue"
    assert header["ink"] == "rgb(255, 255, 255)" and header["weight"] == "700"
    band, plain = rgb(look("A2")["fill"]), look("A3")["fill"]
    assert band[2] > band[0] and min(band) > 180, "the first band is the accent made pale"
    assert look("B2")["fill"] == look("A2")["fill"], "a band runs the width of the table"
    assert plain == NONE
    assert cell("A2")["bottom"][:2] == ["1px", "solid"]
    assert look("A2")["weight"] == "400"


def test_a_cells_own_fill_wins_over_its_tables(viewer, page):
    """C2 is in a band the style fills, and has a yellow fill of its own"""
    opened(viewer, page)
    tab(page, "Table")
    assert page.evaluate(LOOK, "C2")["fill"] == "rgb(255, 255, 0)"


# ---------------------------------------------------------------------------
# Pictures and charts over the cells
# ---------------------------------------------------------------------------

def test_a_picture_is_drawn_where_the_workbook_anchors_it(viewer, page):
    """At B2, 80 by 40 px. Gander drew no picture a sheet had."""
    opened(viewer, page)
    tab(page, "Art")
    page.wait_for_function("() => { const i = document.querySelector('#grid .vw-art img'); return i && i.complete && i.naturalWidth > 0; }")
    picture = page.evaluate("() => document.querySelector('#grid .vw-art img').getBoundingClientRect().toJSON()")
    anchor = page.evaluate(CELL, "B2")
    assert picture["left"] == pytest.approx(anchor["left"], abs=1)
    assert picture["top"] == pytest.approx(anchor["top"], abs=1)
    assert (picture["width"], picture["height"]) == (pytest.approx(80, abs=1), pytest.approx(40, abs=1))


def test_a_windows_metafile_picture_is_drawn_where_the_workbook_anchors_it(viewer, page, made):
    """
    No browser draws a WMF or an EMF, and each was a box saying the picture could not be
    shown (#100). metafile.js draws it, in the picture's place: layout.xlsx with its picture at
    B2 swapped for a blue WMF.
    """
    import io
    import zipfile
    from PIL import Image
    from server import FIXTURES
    with zipfile.ZipFile(FIXTURES / "word-metafiles.docx") as z:
        wmf = z.read("word/media/picture1.wmf")
    out = io.BytesIO()
    with zipfile.ZipFile(FIXTURES / "layout.xlsx") as z, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as w:
        for name in z.namelist():
            data = z.read(name)
            if name.startswith("xl/media/") and name.endswith(".png"):
                w.writestr(name[:-4] + ".wmf", wmf)
                continue
            if name.startswith("xl/drawings/_rels/"):
                data = data.replace(b".png", b".wmf")
            if name == "[Content_Types].xml":
                data = data.replace(b"</Types>", b'<Default Extension="wmf" ContentType="image/x-wmf"/></Types>')
            w.writestr(name, data)
    opened(viewer, page, made("metafile.xlsx", out.getvalue()))
    tab(page, "Art")
    page.wait_for_function("() => { const i = document.querySelector('#grid .vw-art img');"
                           " return i && i.src.startsWith('data:image/svg+xml') && i.complete && i.naturalWidth > 0; }",
                           timeout=15000)
    img = page.query_selector("#grid .vw-art img")
    picture = img.evaluate("i => i.getBoundingClientRect().toJSON()")
    anchor = page.evaluate(CELL, "B2")
    assert picture["left"] == pytest.approx(anchor["left"], abs=1)
    assert picture["top"] == pytest.approx(anchor["top"], abs=1)
    assert (picture["width"], picture["height"]) == (pytest.approx(80, abs=1), pytest.approx(40, abs=1))
    shot = Image.open(io.BytesIO(img.screenshot())).convert("RGB")
    colour = shot.getpixel((shot.width // 2, shot.height // 2))
    assert near(colour, (70, 130, 180)), colour
    assert "can't show" not in page.text_content("#grid")


def test_a_chart_gander_cannot_draw_is_a_box_with_its_title_where_it_would_be(viewer, page):
    """So that nobody reads a sheet without knowing a chart was on it"""
    opened(viewer, page)
    tab(page, "Art")
    box = page.evaluate("""() => { const b = document.querySelector('#grid .vw-art-missing');
      return b && Object.assign(b.getBoundingClientRect().toJSON(), { text: b.textContent }); }""")
    assert box and "Spend by city" in box["text"] and "chart" in box["text"].lower()
    anchor = page.evaluate(CELL, "E2")
    assert box["left"] == pytest.approx(anchor["left"], abs=1)
    assert box["top"] == pytest.approx(anchor["top"], abs=1)
    assert box["width"] > 100 and box["height"] > 100
    # Its title at its top left, which a phone shows even when the rest runs off the screen
    title = page.evaluate("() => document.querySelector('#grid .vw-art-missing b').getBoundingClientRect().toJSON()")
    assert title["left"] - box["left"] < 16 and title["top"] - box["top"] < 16


# ---------------------------------------------------------------------------
# Frozen panes
# ---------------------------------------------------------------------------

def test_frozen_rows_and_columns_stay_on_screen_as_the_rest_scrolls(viewer, page):
    """layout.xlsx is frozen at B3: rows 1 and 2 under the letters, column A beside the numbers"""
    cell = opened(viewer, page)
    page.set_viewport_size({"width": 300, "height": 400})
    before = cell("E9")
    page.evaluate("() => window.scrollTo(150, 300)")
    page.wait_for_timeout(100)
    sx, sy = page.evaluate("[scrollX, scrollY]")
    assert sx > 100 and sy > 100
    assert page.evaluate("() => document.querySelector('#grid .vw-head').getBoundingClientRect().top") == \
        pytest.approx(0, abs=0.5)
    letters_foot = page.evaluate("() => document.querySelector('#grid .vw-letters').getBoundingClientRect().bottom")
    assert cell("A1")["top"] == pytest.approx(letters_foot, abs=1)
    assert cell("A2")["top"] == pytest.approx(letters_foot + 20, abs=1)
    assert page.evaluate("() => document.querySelector('#grid th.vw-rh[data-n=\"9\"]').getBoundingClientRect().left") == \
        pytest.approx(0, abs=0.5)
    assert cell("A9")["left"] < 40
    # And the rest has scrolled under them
    assert cell("E9")["left"] == pytest.approx(before["left"] - sx, abs=0.5)
    assert cell("E9")["top"] == pytest.approx(before["top"] - sy, abs=0.5)


SHOWN_AT = """() => [...document.querySelectorAll('.vw-head .vw-tl tr[data-r]')].map(tr => +tr.dataset.r + 1)
  .concat('|', [...document.querySelectorAll('.vw-head .vw-tl .vw-ch')].map(th => th.dataset.n),
    '|', document.querySelector('.vw-p tr').dataset.r * 1 + 1)"""


@pytest.mark.parametrize("top, tall, shown", [
    ("B5", 20, [5, 6, "|", "B", "|", 7]),
    ("A1", 20, [1, 2, "|", "A", "|", 3]),
    # Too tall for a phone to freeze, so all its rows are there to scroll to
    ("B5", 400, ["|", "B", "|", 1]),
])
def test_the_panes_frozen_are_those_in_view_when_the_sheet_was_frozen(viewer, page, made, port, top, tall, shown):
    """Rows 5 and 6 frozen with 1 to 4 scrolled away showed 1 and 2 frozen, over 3 on"""
    rows = "".join(f'<row r="{n}" ht="{tall if n == 5 else 15}"><c r="A{n}" t="str"><v>a{n}</v></c><c r="B{n}" t="str"><v>b{n}.</v></c>'
                   f'<c r="C{n}"><v>{n}</v></c></row>' for n in range(1, 61))
    pane = (f'<sheetViews><sheetView topLeftCell="{top}" workbookViewId="0"><pane xSplit="1" ySplit="2" topLeftCell="C40" state="frozen"/>'
            '</sheetView></sheetViews>')
    page.set_viewport_size({"width": 400, "height": 800})
    cell = opened(viewer, page, small(made, rows, before=pane))
    assert page.evaluate(SHOWN_AT) == shown
    # Find brings a cell out from under the panes, zoomed too, and a tap picks the cell it is on
    page.evaluate("() => vwSheetZoom(2)")
    p = port()
    p.query("b50.")
    assert p.last_count() == "1 1 1"
    held = page.evaluate("() => document.querySelector('.vw-head').getBoundingClientRect().bottom")
    assert held <= cell("B50")["top"] < 800
    tap(page, "C50")
    assert page.evaluate(BAR).startswith("C50")


def test_words_past_the_freeze_line_are_found_once_and_lit_where_they_show(viewer, page, made, port):
    """Text that runs on out of a frozen column is drawn on both sides of the line, and each was counted"""
    rows = ('<row r="1"><c r="A1" t="str"><v>A heading naming the zebra and the lion</v></c></row>'
            '<row r="2"><c r="B2" t="str"><v>zebra</v></c></row>')
    pane = '<sheetViews><sheetView workbookViewId="0"><pane xSplit="1" topLeftCell="B1" state="frozen"/></sheetView></sheetViews>'
    opened(viewer, page, small(made, rows, cols=[9, 40], before=pane))
    p = port()
    p.query("zebra")
    assert p.last_count() == "1 2 1"
    drawn = page.evaluate("""() => [...CSS.highlights.get('vw-find-active')].map(r =>
      [r.toString(), !!r.startContainer.parentNode.closest('.vw-carried')])""")
    assert drawn == [["zebra", False], ["zebra", True]]


def test_frozen_panes_too_big_for_a_phone_scroll_like_the_rest(viewer, page):
    """Frozen rows taller than half the screen would leave a phone a sliver to scroll in"""
    opened(viewer, page)
    tab(page, "Frozen tall")
    assert page.evaluate("() => document.querySelectorAll('#grid .vw-head tr[data-r]').length") == 0
    assert "Row 1" in page.text_content("#sheet")


# ---------------------------------------------------------------------------
# A cell tapped
# ---------------------------------------------------------------------------

def tap(page, address):
    page.evaluate("(a) => vwCellAt(a).scrollIntoView({ block: 'center', inline: 'center' })", address)
    box = page.evaluate("(a) => vwCellAt(a).getBoundingClientRect().toJSON()", address)
    page.mouse.click(box["left"] + 5, box["top"] + box["height"] / 2)


def test_a_cell_tapped_is_outlined_its_letter_and_number_lit_and_shown_whole_in_the_bar(viewer, page):
    """A1's title is cut off where the columns end; the bar shows all of it"""
    opened(viewer, page)
    tap(page, "A1")
    page.wait_for_function(BAR)
    said = page.evaluate(BAR)
    assert said.startswith("A1")
    assert "A title long enough to run on over the empty cells beside it" in said
    assert page.evaluate("() => vwCellAt('A1').classList.contains('vw-sel')")
    lit = page.evaluate("() => [...document.querySelectorAll('#grid th.vw-lit')].map(t => t.dataset.n)")
    assert sorted(lit) == ["1", "A"]


def test_the_bar_shows_a_numbers_value_where_its_format_shows_less(viewer, page):
    """C3 is too wide for its column, and C5's date is written dd-mm-yyyy"""
    opened(viewer, page)
    tap(page, "C3")
    page.wait_for_function(BAR)
    assert "1234567.891" in page.evaluate(BAR)
    tap(page, "C5")
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('C5') === 0")
    said = page.evaluate(BAR)
    assert "21-10-2026" in said and "2026-10-21" in said


def test_the_bar_gives_a_number_to_excels_fifteen_digits(viewer, page, made):
    rows = '<row r="1"><c r="A1"><v>0.30000000000000004</v></c><c r="B1" s="1"><v>1234.5678901234567</v></c></row>'
    opened(viewer, page, small(made, rows, '<xf numFmtId="2"/>', [12, 12]))
    more = "() => document.querySelector('.vw-cb-more').textContent"
    tap(page, "A1")
    assert page.evaluate(more) == ""
    tap(page, "B1")
    assert page.evaluate(more) == "1234.56789012346"


@pytest.mark.parametrize("typed", ["1,5", "3/4", "1.234,56", "007"])
def test_the_bar_gives_a_csvs_cell_as_the_file_has_it_and_no_other_value(viewer, page, made, typed):
    """Under 1,5 it said 15, and under 3/4 the third of April 2001, as SheetJS read them"""
    opened(viewer, page, made("typed.csv", f"item;value\npear;{typed}\n"))
    tap(page, "B2")
    assert page.evaluate(BAR).split("\n")[:2] == ["B2", typed]
    assert page.evaluate("() => document.querySelector('.vw-cb-more').textContent") == ""


def test_a_csvs_number_too_wide_for_its_column_is_not_written_as_another(viewer, page, made):
    """Widths are fitted from the first 500 rows; past them 1.234567,8912345 was shown as 1.23457"""
    rows = "a;b\n" + "1;2\n" * 600 + "9;1.234567,8912345\n9;12345678.901234\n"
    opened(viewer, page, made("long.csv", rows))
    texts = page.evaluate("""() => { const s = document.createElement('div'); const out = [];
      for (let i = 0; i < vwFindParts.count(); i++) for (const tr of vwFindParts.root(i).querySelectorAll('tr[data-r="601"], tr[data-r="602"]'))
        if (tr.closest('.vw-tr')) out.push(tr.cells[1].textContent); return out; }""")
    # How many digits fit is the font's to say, 1.2346E+07 or 1.23E+07
    assert set(texts[0]) == {"#"} and float(texts[1]) == pytest.approx(12345678.9, rel=0.05)


def test_the_bar_shows_a_cells_note_and_link(viewer, page):
    opened(viewer, page)
    tap(page, "A12")
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('A12') === 0")
    assert "Asha: A note about this cell" in page.evaluate(BAR)
    url = page.url
    tap(page, "A13")
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('A13') === 0")
    assert "https://example.com/report" in page.evaluate(BAR)
    # A link in a document is never followed
    assert page.url == url


def test_a_merged_cell_tapped_is_selected_whole(viewer, page):
    opened(viewer, page)
    tap(page, "E14")
    page.wait_for_function(BAR)
    assert page.evaluate(BAR).startswith("E14:G15")


def test_the_arrow_keys_move_the_selection_and_escape_puts_it_down(viewer, page):
    """For a phone with a keyboard. Row 4 and column B are hidden, so the keys step over them."""
    opened(viewer, page)
    tap(page, "C3")
    page.wait_for_function(BAR)
    page.keyboard.press("ArrowDown")
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('C5') === 0")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('A5') === 0")
    assert page.evaluate("() => vwCellAt('A5').classList.contains('vw-sel')")
    page.keyboard.press("Escape")
    page.wait_for_function("() => document.getElementById('cellbar').hidden")


# Where a tap on a cell lands on text that runs on over it from another cell, and that cell
RUN_ON = """(a) => {
  const td = vwCellAt(a);
  td.scrollIntoView({ block: 'center', inline: 'center' });
  const box = td.getBoundingClientRect(), x = box.left + box.width / 2;
  const text = [...td.parentNode.querySelectorAll('.vw-sp')].map(s => s.getBoundingClientRect())
    .find(r => r.left < x && r.right > x && r.bottom > box.top && r.top < box.bottom);
  if (!text) return [x, 0, null];
  const y = (Math.max(box.top, text.top) + Math.min(box.bottom, text.bottom)) / 2;
  const hit = document.elementFromPoint(x, y);
  return [x, y, hit && hit.closest('.vw-sp') ? vwCellOf(hit.closest('td')) : null];
}"""


def test_a_tap_on_an_empty_cell_that_text_runs_over_selects_that_cell(phone):
    """A1's title runs on over D1, carried out of the frozen column in C1's box, and G19's text set
    right runs left over F19. The cell under the finger is the one meant, as in Excel. Zoomed, since
    the place tapped is measured against the cells."""
    open_sheet, touch = phone
    page = open_sheet("layout.xlsx", type=130)
    assert page.evaluate("() => vwSheetZoom()") == pytest.approx(1.3)
    for address, under in (("D1", "C1"), ("F19", "G19")):
        # The bar put away first, as the sheet near its foot moves when it goes
        page.keyboard.press("Escape")
        page.wait_for_function("() => document.getElementById('cellbar').hidden")
        x, y, drawn_by = page.evaluate(RUN_ON, address)
        assert drawn_by == under
        touch("touchStart", [(x, y)])
        touch("touchEnd", [])
        page.wait_for_function(BAR)
        assert page.evaluate(BAR).startswith(address)
        assert page.evaluate("(a) => vwCellAt(a).classList.contains('vw-sel')", address)


def test_a_click_with_no_finger_on_text_that_runs_on_selects_the_texts_own_cell(phone):
    """A click no finger made, as TalkBack's double tap or another accessibility click makes, carries 0
    or the middle of what it clicked rather than a place, so it picks the cell whose text it is"""
    open_sheet, _ = phone
    page = open_sheet("layout.xlsx", type=130)
    for address, own in (("D1", "C1"), ("F19", "G19")):
        for how in ("click()", "at the text"):
            page.keyboard.press("Escape")
            page.wait_for_function("() => document.getElementById('cellbar').hidden")
            x, y, drawn_by = page.evaluate(RUN_ON, address)
            assert drawn_by == own
            page.evaluate("""([x, y, how]) => {
              const text = document.elementFromPoint(x, y);
              if (how === 'click()') text.click();
              else text.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y }));
            }""", [x, y, how])
            page.wait_for_function(BAR)
            assert page.evaluate(BAR).startswith(own), (address, how)


def test_back_puts_the_selection_down_before_it_leaves(viewer, page, port):
    """The page says it has something for Back to do, and puts the bar away when Back comes"""
    opened(viewer, page)
    channel = port()
    tap(page, "A3")
    page.wait_for_function(BAR)
    channel.wait_for(r"cover 1")
    channel.clear_inbox()
    channel.close_over()
    page.wait_for_function("() => document.getElementById('cellbar').hidden")
    channel.wait_for(r"cover 0")
    assert page.evaluate("() => document.querySelectorAll('#grid .vw-sel, #grid .vw-lit').length") == 0


def test_the_bars_copy_puts_the_cells_text_on_the_clipboard(browser, server):
    context = browser.new_context(viewport={"width": 980, "height": 1600})
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    try:
        own = context.new_page()
        server.show("layout.xlsx")
        own.goto(server.url("xlsx.html"))
        wait_until_done(own)
        tap(own, "D3")
        own.wait_for_function(BAR)
        own.click("#cellbar .vw-cb-copy")
        assert own.evaluate("() => navigator.clipboard.readText()") == "Right"
    finally:
        context.close()


def test_switching_sheets_puts_the_selection_down(viewer, page):
    opened(viewer, page)
    tap(page, "A3")
    page.wait_for_function(BAR)
    tab(page, "No grid")
    assert page.evaluate(BAR) is None


# ---------------------------------------------------------------------------
# Zoom
# ---------------------------------------------------------------------------

@pytest.fixture
def phone(browser, server):
    """A page shaped like a phone, with touch, as the WebView lays a sheet out at the screen's width"""
    context = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2.625,
                                  is_mobile=True, has_touch=True)
    own = context.new_page()
    cdp = context.new_cdp_session(own)

    def open_sheet(name="budget.xlsx", **params):
        server.show(name)
        own.goto(server.url("xlsx.html", **params))
        wait_until_done(own)
        return own

    def touch(kind, points):
        cdp.send("Input.dispatchTouchEvent", {
            "type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)]})

    yield open_sheet, touch
    context.close()


def place(page, x, y):
    return page.evaluate("([x, y]) => vwSheetPlace(x, y)", [x, y])


def test_a_sheet_opens_at_excels_size_where_it_opened_too_small_to_read(phone):
    """Laid out at 980 px and zoomed to fit, 11 point text came out under 6 dp; now a px is a dp"""
    open_sheet, _ = phone
    page = open_sheet("layout.xlsx")
    assert page.evaluate("() => vwSheetZoom()") == 1
    assert page.evaluate("() => visualViewport.scale") == 1
    assert page.evaluate("() => parseFloat(getComputedStyle(vwCellAt('A11')).fontSize)") == pytest.approx(14.67, abs=0.05)


def test_a_sheet_opens_zoomed_to_the_phones_text_size(phone):
    open_sheet, _ = phone
    page = open_sheet("layout.xlsx", type=130)
    assert page.evaluate("() => vwSheetZoom()") == pytest.approx(1.3)


def test_a_pinch_zooms_the_sheet_about_the_fingers(phone):
    open_sheet, touch = phone
    page = open_sheet("budget.xlsx")
    before = place(page, 206, 300)
    touch("touchStart", [(156, 300), (256, 300)])
    for k in range(1, 11):
        touch("touchMove", [(156 - 5 * k, 300), (256 + 5 * k, 300)])
    touch("touchEnd", [])
    page.wait_for_function("() => Math.abs(vwSheetZoom() - 2) < 0.01")
    after = place(page, 206, 300)
    assert after[0] == pytest.approx(before[0], abs=2)
    assert after[1] == pytest.approx(before[1], abs=2)
    # The page itself was never zoomed: the WebView's own pinch is off
    assert page.evaluate("() => visualViewport.scale") == 1


def test_a_double_tap_zooms_in_twice_about_the_place_tapped_and_the_next_back(phone):
    open_sheet, touch = phone
    page = open_sheet("budget.xlsx")
    before = place(page, 120, 500)
    for expected in (2, 1):
        double_tap(page, touch, 120, 500, expected)
        after = place(page, 120, 500)
        assert after[0] == pytest.approx(before[0], abs=2)
        assert after[1] == pytest.approx(before[1], abs=2)


def double_tap(page, touch, x, y, zoom):
    for _ in range(2):
        touch("touchStart", [(x, y)])
        touch("touchEnd", [])
        page.wait_for_timeout(60)
    page.wait_for_function(f"() => Math.abs(vwSheetZoom() - {zoom}) < 0.01", timeout=5000)
    # Past the time a tap's click could still come in
    page.wait_for_timeout(400)


def test_a_double_tap_leaves_the_selection_as_it_was(phone):
    """Its first tap selects a cell at once, without waiting to see if a second follows, and the zoom puts it back"""
    open_sheet, touch = phone
    page = open_sheet("layout.xlsx")
    # One cell selected by a tap, then double taps on another
    box = page.evaluate("() => vwCellAt('D3').getBoundingClientRect().toJSON()")
    touch("touchStart", [(box["left"] + 5, box["top"] + 5)])
    touch("touchEnd", [])
    page.wait_for_function("() => (document.getElementById('cellbar').innerText || '').indexOf('D3') === 0")
    page.wait_for_timeout(400)
    box = page.evaluate("() => vwCellAt('A9').getBoundingClientRect().toJSON()")
    x, y = box["left"] + 5, box["top"] + 5
    for zoom in (2, 1):
        double_tap(page, touch, x, y, zoom)
        assert page.evaluate(BAR).startswith("D3")
        assert page.evaluate("() => [...document.querySelectorAll('#grid td.vw-sel')].map(t => vwCellOf(t))") == ["D3"]
    # Nothing selected, and nothing after
    page.evaluate("() => vwPageCommand('x')")
    double_tap(page, touch, x, y, 2)
    assert page.evaluate(BAR) is None
    assert page.evaluate("() => document.querySelectorAll('#grid .vw-sel').length") == 0


def two_taps(page, touch, box):
    x, y = box["left"] + box["width"] / 2, box["top"] + box["height"] / 2
    for _ in range(2):
        touch("touchStart", [(x, y)])
        touch("touchEnd", [])
        page.wait_for_timeout(60)
    page.wait_for_timeout(500)


def test_two_quick_taps_on_a_tab_or_on_the_bars_close_are_no_double_tap_on_the_sheet(phone):
    """The page's touches were the whole page's, so two taps on a tab zoomed the sheet about the tabs, and
    two on Close put back the cell it closed, opening the bar again"""
    open_sheet, touch = phone
    page = open_sheet("layout.xlsx")
    two_taps(page, touch, page.evaluate("() => document.querySelector('#tabs button').getBoundingClientRect().toJSON()"))
    assert page.evaluate("() => vwSheetZoom()") == 1
    page.evaluate("() => [...document.querySelectorAll('#tabs button')].find(b => b.textContent === 'Layout').click()")
    box = page.evaluate("() => vwCellAt('D3').getBoundingClientRect().toJSON()")
    touch("touchStart", [(box["left"] + 5, box["top"] + 5)])
    touch("touchEnd", [])
    page.wait_for_function(BAR)
    page.wait_for_timeout(400)
    two_taps(page, touch, page.evaluate("() => document.querySelector('.vw-cb-close').getBoundingClientRect().toJSON()"))
    # The second tap lands on the sheet the closed bar uncovers, and may select a cell there, as one tap does
    bar = page.evaluate(BAR)
    assert bar is None or not bar.startswith("D3"), "the cell Close closed is not put back"
    assert page.evaluate("() => vwSheetZoom()") == 1


def test_a_cell_brought_into_view_is_brought_clear_of_the_bar_once_it_opens(viewer, page):
    """The page's scroll padding at its foot was set as a sheet was shown, the tabs' height, and not as
    the bar opened above them, so the arrows brought each next cell to sit under the bar"""
    opened(viewer, page)
    page.evaluate("() => vwCellAt('A3').click()")
    page.wait_for_function(BAR)
    padding, under = page.evaluate("""() => [parseFloat(document.documentElement.style.scrollPaddingBottom),
      document.getElementById('cellbar').getBoundingClientRect().height + document.getElementById('tabs').getBoundingClientRect().height]""")
    assert padding == pytest.approx(under, abs=0.5)


def test_the_cell_bar_sits_on_the_tabs_with_no_sheet_showing_between(phone):
    """At a text size of 110% the tabs are 53.8 px tall, which offsetHeight rounds to 54. A phone gets
    such fractions at any size: its 1 px border is drawn as two device px, 0.76 px at a density of 2.625."""
    open_sheet, _ = phone
    page = open_sheet("layout.xlsx", type=110)
    page.evaluate("() => { const td = vwCellAt('A3'); td.click(); }")
    page.wait_for_function(BAR)
    bar, tabs, height = page.evaluate("""() => [document.getElementById('cellbar').getBoundingClientRect().bottom,
      document.getElementById('tabs').getBoundingClientRect().top, document.getElementById('tabs').getBoundingClientRect().height]""")
    assert height != round(height)
    assert bar == pytest.approx(tabs, abs=0.01)


def test_zoomed_in_the_letters_and_frozen_rows_stay_on_screen(phone, made):
    """What the WebView's own zoom could not do: a held row is held to the page it magnified"""
    open_sheet, _ = phone
    page = open_sheet(big_sheet(made, 300), top=56)
    page.evaluate("() => vwSheetZoom(2, 100, 400)")
    page.evaluate("() => window.scrollTo(200, 3000)")
    page.wait_for_timeout(100)
    assert page.evaluate("() => document.querySelector('#grid .vw-head').getBoundingClientRect().top") == \
        pytest.approx(56, abs=0.5)
    assert page.evaluate("() => document.querySelector('#grid .vw-p .vw-tl').getBoundingClientRect().left") == \
        pytest.approx(0, abs=0.5)


def test_a_zoom_lays_the_sheet_out_again_so_its_text_stays_sharp(phone):
    """Scaled as a picture while the fingers move, and laid out at the new size when they lift"""
    open_sheet, _ = phone
    page = open_sheet("layout.xlsx")
    page.evaluate("() => vwSheetZoom(2)")
    assert page.evaluate("() => document.getElementById('sheet').style.transform") == ""
    width = page.evaluate("() => vwCellAt('A3').getBoundingClientRect().width")
    assert width == pytest.approx(280, abs=1)


# ---------------------------------------------------------------------------
# Night, and a CSV
# ---------------------------------------------------------------------------

def test_at_night_the_gridlines_are_faint_and_the_selection_plain(viewer, page):
    opened(viewer, page, night="1")
    ground = rgb(page.evaluate("() => getComputedStyle(document.body).backgroundColor"))
    line = rgb(page.evaluate("() => getComputedStyle(vwCellAt('D9')).borderRightColor"))
    assert 1.5 <= contrast(line, ground) <= 3
    tap(page, "D9")
    page.wait_for_function(BAR)
    outline = rgb(page.evaluate("() => getComputedStyle(vwCellAt('D9')).outlineColor"))
    assert contrast(outline, ground) >= 3


def test_a_csvs_columns_are_fitted_to_its_text(viewer, page, made):
    """
    A CSV says nothing of its widths, and at Excel's default 64 px a full row cuts off any text longer
    than a short word, as every cell of this one would be.
    """
    rows = ["Description,Supplier,Delivered to"] + [
        f"A description long enough to need a wide column {n},Northwind Traders Limited,Harbour Road warehouse {n}"
        for n in range(1, 6)]
    viewer("xlsx.html", made("wide-text.csv", "\n".join(rows) + "\n"))
    wait_for_sheet(page)
    wait_until_done(page)
    cells = page.evaluate("""() => [...document.querySelectorAll('#grid .vw-p .vw-tr tr')].slice(0, 6)
      .map(tr => [...tr.cells].slice(0, 3).map(td => [td.textContent,
        td.classList.contains('vw-cut') || !!td.querySelector('.vw-sp'), td.getBoundingClientRect().width]))""")
    assert cells[1][0][0].startswith("A description")
    for row in cells:
        for text, cut_or_ran_on, width in row:
            assert not cut_or_ran_on, text
            assert width > 64, text
    assert page.evaluate("() => document.getElementById('tabs').hidden")


# ---------------------------------------------------------------------------
# An .xls, read from its own records
# ---------------------------------------------------------------------------

def test_an_xls_opens_on_the_sheet_it_was_saved_showing_and_hides_its_hidden_ones(viewer, page):
    opened(viewer, page, "layout.xls")
    assert page.evaluate(TABS) == [["Cover", "false"], ["Layout", "true"], ["No grid", "false"]]
    assert "Kept out of sight" not in page.text_content("#sheet")


def test_an_xls_lays_its_sheet_out_as_its_records_say(viewer, page):
    """Widths from COLINFO, heights from ROW and DEFAULTROWHEIGHT, the frozen panes from WINDOW2 and PANE"""
    cell = opened(viewer, page, "layout.xls")
    assert cell("A1")["width"] == pytest.approx(140, abs=0.5)
    assert cell("C1")["width"] == pytest.approx(42, abs=0.5)
    assert cell("A2")["rowHeight"] == pytest.approx(40, abs=0.5)
    assert cell("A1")["rowHeight"] == pytest.approx(17, abs=0.5)
    assert cell("B3") is None and cell("A4") is None
    held = page.evaluate("() => [...document.querySelectorAll('#grid .vw-head tr[data-r]')].map(r => r.dataset.r)")
    assert sorted(set(held)) == ["0", "1"]
    assert page.evaluate("() => !!document.querySelector('#grid .vw-p .vw-tl.vw-freeze')")


def test_an_xls_row_nought_high_is_drawn_at_the_sheets_height_unless_set_so_by_hand(viewer, page):
    """MS-XLS asks two twips at least. POI's 45322.xls gives every row nought, and drew as an empty sheet;
    LibreOffice draws its rows. A row set by hand to nought is as good as hidden."""
    cell = opened(viewer, page, "layout.xls")
    assert cell("E10")["rowHeight"] == pytest.approx(17, abs=0.5)
    assert page.evaluate("() => document.querySelector('#grid tr[data-r=\"5\"]')") is None


def test_an_xls_sets_its_cells_as_its_records_say(viewer, page):
    """Alignment, wrapping and turning from each XF, its borders, and its font's size and name"""
    cell = opened(viewer, page, "layout.xls")
    assert cell("D3")["align"] == "right"
    assert cell("D5")["align"] == "center" and cell("D5")["valign"] == "middle"
    assert cell("E3")["white"] == "pre-wrap"
    assert 'class="vw-up"' in cell("A8")["html"]
    big = cell("A9")
    assert big["size"] == pytest.approx(26.67, abs=0.05) and big["family"].startswith('"Times New Roman"')
    assert page.evaluate(LOOK, "A9")["weight"] == "700"
    assert cell("E10")["bottom"] == ["1px", "solid", "rgb(0, 0, 0)"]
    # Arial, the workbook's own font, is as wide as Roboto, and takes no condensed face
    assert cell("A1")["family"].startswith("Arial") and "condensed" not in cell("A1")["family"]


def test_an_xls_sheet_with_its_gridlines_off_has_none(viewer, page):
    """C5 is empty in both, so only the gridlines say what its edges are"""
    cell = opened(viewer, page, "layout.xls")
    assert cell("C5")["right_"][2] != NONE
    tab(page, "No grid")
    assert cell("C5")["right_"][2] == NONE and cell("C5")["bottom"][2] == NONE
