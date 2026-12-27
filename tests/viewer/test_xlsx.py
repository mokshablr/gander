"""xlsx.html: SheetJS into a table, one sheet at a time."""

import base64
import re
import time

import pytest

from helpers import ROW_DRAWN, big_sheet, bring_row, small_xlsx, wait_until_done


def wait_for_sheet(page, timeout=25000):
    page.wait_for_function(
        "() => document.querySelector('#sheet') && "
        "document.querySelector('#sheet').textContent.trim().length > 0",
        timeout=timeout,
    )


def test_a_workbook_shows_its_first_sheet(viewer, page):
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    assert "Surveying" in page.text_content("#sheet")


def test_choosing_a_tab_swaps_the_sheet(viewer, page):
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    page.wait_for_selector("#tabs button", timeout=10000)

    page.query_selector_all("#tabs button")[1].click()
    page.wait_for_function(
        "() => document.querySelector('#sheet').textContent.indexOf('detail-sheet') >= 0",
        timeout=10000,
    )
    assert "Surveying" not in page.text_content("#sheet")


def test_a_csv_opens_as_a_single_sheet(viewer, page):
    """A CSV goes to the spreadsheet viewer rather than the text one."""
    viewer("xlsx.html", "budget.csv")
    wait_for_sheet(page)
    assert "Surveying" in page.text_content("#sheet")


def test_a_web_page_excel_keeps_its_sheets_beside_says_so(viewer, page, made):
    """The script that draws such a page's tabs has a table in it, which was shown as the sheet"""
    viewer("xlsx.html", made("report.xls", (
        '<html xmlns:x="urn:schemas-microsoft-com:office:excel">\r\n<head>\r\n'
        '<meta name="Excel Workbook Frameset">\r\n<script>\r\n'
        'var s="<table><tr><td>"+\r\n"code</td></tr></table>";\r\n</script></head>\r\n'
        '<frameset rows="*,39"><frame src="report_files/sheet001.htm"></frameset></html>')))
    page.wait_for_selector(".vw-error", timeout=15000)
    said = page.text_content(".vw-error")
    assert "separate folder" in said and "Error:" not in said
    assert "code" not in page.text_content("#sheet")


def test_a_utf8_csv_with_no_byte_order_mark_reads_as_utf8(viewer, page):
    """Issue #37: handed bytes, SheetJS read this as Latin-1, and Флаг came out as Ð¤Ð»Ð°Ð³."""
    viewer("xlsx.html", "utf8.csv")
    wait_for_sheet(page)
    text = page.text_content("#sheet")
    for word in ("Флаг", "Straße", "東京", "\U0001F1EA\U0001F1FA"):
        assert word in text


def test_a_latin1_csv_still_reads_as_latin1(viewer, page):
    """Not UTF-8, so it goes to SheetJS as bytes, as every CSV did before #37."""
    viewer("xlsx.html", "latin1.csv")
    wait_for_sheet(page)
    text = page.text_content("#sheet")
    assert "Café" in text
    assert "Grüße" in text


# What a cell shows, by its address
SHOWN = "(address) => { const td = vwCellAt(address); return td && td.textContent; }"


@pytest.fixture
def csv(viewer, page, made):
    """Opens [data] as a file, a .csv unless [name] says otherwise, and answers a reader of its cells"""
    def opens(data, name="export.csv", **served):
        viewer("xlsx.html", made(name, data), **served)
        wait_for_sheet(page)
        wait_until_done(page)
        return lambda *cells: [page.evaluate(SHOWN, a) for a in cells]
    return opens


@pytest.mark.parametrize("head", ["TABLE_NAME", "ID;P", "<name>"])
def test_a_csv_is_not_taken_for_another_format_by_its_first_letters(csv, head):
    """TABLE is how a DIF file starts, and SheetJS showed an export of a database's tables as an empty sheet"""
    sep = ";" if ";" in head else ","
    cells = csv(f"{head}{sep}COLUMN{sep}LAST\norders{sep}id{sep}x\norders{sep}total{sep}y\n")
    assert cells("A2", "B3") == ["orders", "total"]


@pytest.mark.parametrize("name", ["export.csv", "export"])
def test_a_csv_in_a_windows_code_page_is_read_in_the_one_the_app_finds(csv, name):
    """The guess is TextEncoding.kt's, as in the text viewer; as Latin-1 both were garbage"""
    text = "Город,Цена\nМосква,5\n"
    assert csv(text.encode("cp1251"), name, encoding="windows-1251")("A1", "A2") == ["Город", "Москва"]


def test_a_csv_the_app_has_no_guess_for_keeps_windows_euro_sign_and_quotes(csv):
    text = "item,price\ncafé “Bon” – large,€5\n"
    assert csv(text.encode("cp1252"))("A2", "B2") == ["café “Bon” – large", "€5"]


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be", "utf-8"])
def test_a_csv_with_a_byte_order_mark_is_read_by_it(csv, encoding):
    """Excel's "Unicode text" is UTF-16 split at tabs"""
    cells = csv("\ufeffTABLE\tÅrs\nМосква\t1,5\n".encode(encoding))
    assert cells("A1", "B1", "A2", "B2") == ["TABLE", "Års", "Москва", "1,5"]


@pytest.mark.parametrize("text, shown", [
    ("x;y\n1,5;2,5\n3,5;4,5\n", ["1,5", "2,5"]),
    # No heading, so commas and semicolons are each on every line as often
    ("1,5;2,5\n3,5;4,5\n", ["3,5", "4,5"]),
    ("a\tb\n1,5\t2,5;3\n", ["1,5", "2,5;3"]),
    ("a|b\nx, y|z\n", ["x, y", "z"]),
    # Split at commas, with text or lists holding the others
    ("name,tags\nJo,red;blue;green;grey\n", ["Jo", "red;blue;green;grey"]),
    ("name,tags\n\"Lee; Jo\",\"a;b\"\n", ["Lee; Jo", "a;b"]),
    # Separators and line breaks inside quotes are the field's own
    ('name;note\n"one, two, three;\nfour, five";end\n', ["one, two, three; four, five", "end"]),
    ("sep=;\r\na,b;c\r\nd,e;f\r\n", ["d,e", "f"]),
    ("sep=^\na,b^c\nd,e^f\n", ["d,e", "f"]),
    ("title\nplain words\nmore\n", ["plain words", ""]),
    # A comma in every line's name, the heading's included, is on as many lines as the separator
    ("Nr;Name, Vorname;Ort;PLZ\n1;Smith, John;Paris;75001\n2;Doe, Jane;Rome;10000\n", ["1", "Smith, John"]),
    ("12;Smith, John;Paris;x\n13;Doe, Jane;Rome;y\n", ["13", "Doe, Jane"]),
    ("a, b|c|d\ne, f|g|h\n", ["e, f", "g"]),
    ("Smith, John;Doe, Jane\nRoe, Ann;Poe, Max\n", ["Roe, Ann", "Poe, Max"]),
    ("Smith, John;10,50\nDoe, Jane;20,75\n", ["Doe, Jane", "20,75"]),
    ("Jo,red;blue;green\nAl,tan;pink;grey\n", ["Al,tan", "pink"]),
    # And the other way about: a comma is still the separator where the others are the text's
    ("Jo, 5, red; blue\nAl, 6, tan; pink\n", ["Al", " 6"]),
    ("Jo,5,red;blue\nAl,6,tan;pink\n", ["Al", "6"]),
])
def test_a_csv_is_split_at_its_own_separator(csv, text, shown):
    """SheetJS takes the character there is most of, so numbers written 1,5 were split in two"""
    assert csv(text)("A2", "B2") == shown


@pytest.mark.parametrize("text, shown", [
    ("12;Smith, John;Paris;x", ["12", "Smith, John"]),
    ("Smith, John;Paris", ["Smith, John", "Paris"]),
    ("a,b;c", ["a", "b;c"]),
])
def test_a_csv_of_one_line_is_split_at_its_own_separator(csv, text, shown):
    assert csv(text)("A1", "B1") == shown


@pytest.mark.parametrize("fixture", ["budget.xlsx", "budget.xls", "budget.ods"])
def test_a_workbook_named_csv_opens_as_the_workbook_it_is(csv, page, fixture_path, fixture):
    csv(fixture_path(fixture).read_bytes())
    assert "Surveying" in page.text_content("#sheet")
    assert len(page.query_selector_all("#tabs button")) > 1


def test_a_web_page_named_csv_opens_as_the_table_in_it(csv):
    assert csv("<html><body><table><tr><td>City</td><td>5</td></tr></table></body></html>")("A1", "B1") == ["City", "5"]


@pytest.mark.parametrize("name, declared", [
    ("budget.xltx", "application/vnd.openxmlformats-officedocument.spreadsheetml.template.main+xml"),
    ("budget.xlsm", "application/vnd.ms-excel.sheet.macroEnabled.main+xml"),
])
def test_a_template_and_a_macro_enabled_workbook_open_as_a_workbook_does(viewer, page, main_part, name, declared):
    """
    budget.xlsx with its main part declared as a template's or an .xlsm's, which is all that
    tells either apart. SheetJS knows those types for a workbook, and would try xl/workbook.xml
    by name if it did not. The .xlsm carries no macros: no viewer here runs them.
    """
    assert main_part(name) == [declared]
    viewer("xlsx.html", name)
    wait_for_sheet(page)
    wait_until_done(page)
    assert "Surveying" in page.text_content("#sheet")
    assert len(page.query_selector_all("#tabs button")) == 3


@pytest.mark.parametrize("name", ["budget.xls", "budget.xlsb", "budget.ods"])
def test_a_workbook_in_another_format_opens_with_every_sheet(viewer, page, name):
    """
    The same three sheets in Excel 97-2003's format, Excel's binary format and
    OpenDocument, each read by a different SheetJS parser. The last sheet's second line
    needs UTF-16, which BIFF8 switches to for that string alone.
    """
    viewer("xlsx.html", name)
    wait_for_sheet(page)
    wait_until_done(page)
    first = page.text_content("#sheet")
    assert "Surveying" in first and "4200" in first
    tabs = page.query_selector_all("#tabs button")
    assert [t.text_content() for t in tabs] == ["Summary", "Detail", "Notes"]

    tabs[2].click()
    page.wait_for_function(
        "() => document.querySelector('#sheet').textContent.indexOf('Third sheet marker') >= 0",
        timeout=10000,
    )
    assert "Grüße aus Zürich, 東京" in page.text_content("#sheet")


# ---------------------------------------------------------------------------
# A large sheet, drawn a piece at a time
# ---------------------------------------------------------------------------

# Rows enough for many pieces: xlsx.js cuts a sheet this narrow every 500 rows
BIG = 20000

# The left edge of each cell in the row whose first cell reads n
CELL_LEFTS = """(n) => {
  const tr = [...document.querySelectorAll('#sheet tr')]
    .find(r => r.cells.length && r.cells[0].textContent === String(n));
  return [...tr.cells].map(td => Math.round(td.getBoundingClientRect().left * 100) / 100);
}"""


def test_a_large_sheet_draws_its_first_rows_and_leaves_room_for_the_rest(viewer, page, made):
    """Drawn whole, 20,000 rows took seconds to appear and froze the page while they did."""
    viewer("xlsx.html", big_sheet(made, BIG))
    wait_for_sheet(page)
    wait_until_done(page)
    assert page.evaluate(ROW_DRAWN, 1)
    assert not page.evaluate(ROW_DRAWN, BIG)
    assert 0 < page.evaluate("() => document.querySelectorAll('#sheet tr').length") < 1000
    # The page is already as long as the whole sheet, so the scroll bar tells the truth
    row = page.evaluate("() => document.querySelectorAll('#sheet tr')[1].getBoundingClientRect().height")
    assert page.evaluate("() => document.documentElement.scrollHeight") > row * BIG * 0.9


def test_scrolling_to_the_end_draws_the_last_rows_and_not_every_row_between(viewer, page, made):
    viewer("xlsx.html", big_sheet(made, BIG))
    wait_for_sheet(page)
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_function(ROW_DRAWN, arg=BIG, timeout=20000)
    assert page.evaluate("() => document.querySelectorAll('#sheet tr').length") < 3000


def test_a_piece_drawn_later_lines_its_columns_up_with_the_first(viewer, page, made):
    """Row 15,000 has a name far longer than any other, in a piece drawn long after the first."""
    long_name = "A name a great deal longer than any other in this column"
    viewer("xlsx.html", big_sheet(made, BIG, {15000: long_name}))
    wait_for_sheet(page)
    bring_row(page, 15000, BIG)
    assert page.evaluate(CELL_LEFTS, 15000) == page.evaluate(CELL_LEFTS, 1)
    assert page.evaluate(CELL_LEFTS, 15000) == page.evaluate(CELL_LEFTS, 14999)


def test_no_row_is_drawn_as_a_heading_the_file_does_not_make_one(viewer, page, made):
    """
    The page used to shade a sheet's first row and set it bold, which no file asked for and Excel
    does not do. A sheet's own looks are all there is now; its first row is under the column letters.
    """
    viewer("xlsx.html", big_sheet(made, BIG))
    wait_for_sheet(page)
    bring_row(page, 2000, BIG)
    weights = page.evaluate(
        "() => [...document.querySelectorAll('#grid > .vw-p .vw-tr')]"
        ".map(t => [...t.rows].find(r => r.cells[0] && r.cells[0].tagName === 'TD'))"
        ".map(r => getComputedStyle(r.cells[0]).fontWeight)"
    )
    assert len(weights) > 1
    assert set(weights) == {"400"}
    assert page.evaluate(LOOK, "A1")["fill"] == NONE


def test_rows_keep_their_spacing_from_one_piece_to_the_next(viewer, page, made):
    """
    Each piece is a table with borders of its own. Laid end to end, two tables put two lines
    between the pieces and push the second down; one table's rows share a line.
    """
    viewer("xlsx.html", big_sheet(made, BIG))
    wait_for_sheet(page)
    bring_row(page, 600, BIG)
    inside, across, after = page.evaluate("""() => {
      const [a, b] = document.querySelectorAll('#grid > .vw-p .vw-tr');
      const top = (row) => row.getBoundingClientRect().top;
      const n = a.rows.length;
      return [top(a.rows[n - 1]) - top(a.rows[n - 2]), top(b.rows[0]) - top(a.rows[n - 1]),
              top(b.rows[1]) - top(b.rows[0])];
    }""")
    assert abs(across - inside) < 0.25
    assert abs(after - inside) < 0.25


def test_a_merged_range_is_kept_whole_where_a_large_sheet_is_cut(viewer, page, made):
    """
    Rows 495 to 505 of the first column are merged, across where a sheet 20 columns wide is cut
    into pieces, every 62 rows. A piece ending at 495 would leave the merged cell ten rows short.
    """
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    workbook = page.evaluate("""() => {
      const rows = [['Group', 'Row'].concat(Array.from({ length: 18 }, (_, k) => 'V' + k))];
      for (let r = 1; r < 1200; r++) {
        rows.push([r === 495 ? 'Merged across the cut' : '', 'R' + r].concat(Array.from({ length: 18 }, (_, k) => r + k)));
      }
      const ws = XLSX.utils.aoa_to_sheet(rows);
      ws['!merges'] = [{ s: { r: 495, c: 0 }, e: { r: 505, c: 0 } }];
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Tall');
      return XLSX.write(wb, { type: 'base64', bookType: 'xlsx' });
    }""")
    viewer("xlsx.html", made("tall-merge.xlsx", base64.b64decode(workbook)))
    wait_for_sheet(page)
    wait_until_done(page)
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight * 496 / 1200)")
    page.wait_for_function("() => !!vwCellAt('A496')", timeout=10000)
    merged, same_table, cut_at = page.evaluate("""() => {
      const merged = vwCellAt('A496');
      const last = vwCellAt('B506');
      const firsts = [...document.querySelectorAll('#grid > .vw-p .vw-tr')].map(t => +t.rows[0].dataset.r);
      return [merged.rowSpan, !!last && last.closest('table') === merged.closest('table'), firsts];
    }""")
    assert merged == 11
    assert same_table
    # The one with the merge begins where 62 rows a piece would have it, and runs past 495
    assert 434 in cut_at and 496 not in cut_at


def test_an_engine_too_old_to_search_the_page_itself_gets_every_row_on_it(viewer, page, made):
    """
    Below Chromium 105 the app searches with Chromium's own find, which reads only what is on
    the page, and such an engine has no Highlight API. There the whole sheet goes onto the page,
    a piece at a time, with no scrolling to bring it.
    """
    page.add_init_script("delete CSS.highlights")
    viewer("xlsx.html", big_sheet(made, BIG))
    wait_for_sheet(page)
    assert page.evaluate("() => !(window.CSS && CSS.highlights)")
    page.wait_for_function(ROW_DRAWN, arg=BIG, timeout=30000)
    assert page.evaluate("() => window.scrollY") == 0


# ---------------------------------------------------------------------------
# Cell colours, read by xlsx-styles.js
# ---------------------------------------------------------------------------

# The drawn look of the cell at an address, such as A1, found through the page's own map of its tables
LOOK = """(address) => {
  const td = vwCellAt(address);
  if (!td) return null;
  const cs = getComputedStyle(td);
  return {fill: cs.backgroundColor, ink: cs.color, weight: cs.fontWeight};
}"""

NONE = "rgba(0, 0, 0, 0)"


def rgb(css):
    return tuple(int(v) for v in css[css.index("(") + 1:css.index(")")].split(",")[:3])


def contrast(a, b):
    def luminance(c):
        c = [v / 255 for v in c]
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] + 0.05
    x, y = luminance(a), luminance(b)
    return max(x, y) / min(x, y)


def open_colours(viewer, page, name="colours.xlsx", **params):
    viewer("xlsx.html", name, **params)
    wait_for_sheet(page)
    wait_until_done(page)
    return lambda address: page.evaluate(LOOK, address)


def test_a_filled_cell_shows_its_fill(viewer, page):
    """Drawn from SheetJS's reading alone, every cell of every sheet came out plain."""
    look = open_colours(viewer, page)
    assert look("A3")["fill"] == "rgb(255, 255, 0)"
    assert look("A2")["fill"] == NONE
    assert look("B3")["fill"] == NONE


def test_fills_named_by_a_theme_colour_or_a_palette_number_show(viewer, page):
    """Theme colour 0, the white Excel's greys are shades of, and number 43, FFFF99"""
    look = open_colours(viewer, page)
    assert look("A4")["fill"] == "rgb(217, 217, 217)"
    assert look("A5")["fill"] == "rgb(255, 255, 153)"


def test_a_pattern_shows_as_its_two_colours_mixed(viewer, page):
    """A quarter red over white"""
    look = open_colours(viewer, page)
    assert look("A8")["fill"] == "rgb(255, 191, 191)"


def test_a_gradient_shows_as_the_mean_of_its_colours(viewer, page):
    look = open_colours(viewer, page)
    assert look("C4")["fill"] == "rgb(128, 0, 128)"


def test_a_filled_row_fills_the_cells_not_written_in_it(viewer, page):
    look = open_colours(viewer, page)
    for address in ("A9", "B9", "C9"):
        assert look(address)["fill"] == "rgb(146, 208, 80)", address


def test_a_filled_column_fills_the_cells_not_written_in_it(viewer, page):
    look = open_colours(viewer, page)
    for address in ("D2", "D5", "D8", "D10"):
        assert look(address)["fill"] == "rgb(255, 192, 0)", address


def test_a_cell_written_where_a_filled_row_and_column_cross_keeps_its_own_style(viewer, page):
    """D9 is written with no style, so it is plain, under neither the row's green nor the column's orange"""
    look = open_colours(viewer, page)
    assert look("D9")["fill"] == NONE


def test_text_keeps_its_colour_and_weight(viewer, page):
    look = open_colours(viewer, page)
    assert look("A6")["ink"] == "rgb(255, 0, 0)"
    assert look("A7")["weight"] == "700"
    assert look("A2")["ink"] == "rgb(0, 0, 0)"


def test_a_first_row_keeps_the_workbooks_fill_and_a_plain_one_stays_plain(viewer, page):
    """The page shaded a sheet's first row as a heading, which Excel does not; the file's own fill stays"""
    look = open_colours(viewer, page)
    assert look("A1") == {"fill": "rgb(31, 78, 121)", "ink": "rgb(255, 255, 255)", "weight": "700"}
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    assert page.evaluate(LOOK, "A1")["fill"] == NONE


def test_at_night_fills_turn_over_keeping_their_colour_and_text_stays_readable(viewer, page):
    """
    Yellow goes dark but stays yellow and clear of the ground, the dark blue heading goes light
    with dark text on it, and an unfilled cell is the night's own ground and ink.
    """
    look = open_colours(viewer, page, night="1")
    ground = rgb(page.evaluate("() => getComputedStyle(document.body).backgroundColor"))

    yellow = look("A3")
    r, g, b = rgb(yellow["fill"])
    assert r > b + 40 and g > b + 40 and abs(r - g) < 20
    assert max(rgb(yellow["fill"])) > max(ground) + 30
    assert contrast(rgb(yellow["ink"]), rgb(yellow["fill"])) >= 4.5

    heading = look("A1")
    assert contrast(rgb(heading["fill"]), ground) > 3
    assert contrast(rgb(heading["ink"]), rgb(heading["fill"])) >= 4.5

    # Turned over, red is pale, and the black text on it the light night ink
    alert = look("C3")
    assert contrast(rgb(alert["fill"]), ground) > 3
    assert contrast(rgb(alert["ink"]), rgb(alert["fill"])) >= 4.5

    assert look("A2")["fill"] == NONE
    assert rgb(look("A2")["ink"]) == (0xE7, 0xE2, 0xD9)


PALETTE = ["--vw-ground", "--vw-card", "--vw-ink", "--vw-accent", "--vw-accent-ink", "--vw-error-ink",
           "--vw-shadow"]


def app_css_palette(dark):
    """app.css's day or night palette, as the file gives it"""
    from server import VIEWER
    css = (VIEWER / "app.css").read_text()
    block = css.split("@media (prefers-color-scheme: dark)")[1] if dark else css.split(":root {")[1]
    block = block.split("}")[0]
    return {name: re.search(re.escape(name) + r":\s*([^;]+);", block).group(1).strip().lower() for name in PALETTE}


@pytest.mark.parametrize("night", ["0", "1"])
def test_the_sheets_palette_is_app_css_s_by_day_and_by_night(viewer, page, night):
    """
    A sheet holds app.css's palette itself, the day's or the night's as Night mode says, since the
    system's theme no longer chooses (#87). xlsx-styles.js turns colours over between the night
    ground and ink, so its copies must follow it too.
    """
    page.emulate_media(color_scheme="light" if night == "1" else "dark")
    open_colours(viewer, page, night=night)
    said = page.evaluate("""(names) => {
      const root = getComputedStyle(document.documentElement);
      return names.map(n => root.getPropertyValue(n).trim().toLowerCase());
    }""", PALETTE)
    assert dict(zip(PALETTE, said)) == app_css_palette(dark=night == "1")
    if night == "1":
        consts = page.evaluate("() => [VW_SHEET_NIGHT_GROUND, VW_SHEET_NIGHT_INK]")
        assert [said[0], said[2]] == ["#" + c.lower() for c in consts]


def test_a_dark_phone_shows_a_sheet_in_its_own_colours_until_night_mode_is_on(viewer, page):
    """
    #87: the phone's dark theme turned a sheet over with no way back to its own colours. Now only
    Night mode does, and the app's toggle turns it over and back without a reload.
    """
    page.emulate_media(color_scheme="dark")
    look = open_colours(viewer, page, night="0")
    day = look("A3"), look("A2")
    assert rgb(day[0]["fill"]) == (255, 255, 0)
    assert rgb(page.evaluate("() => getComputedStyle(document.body).backgroundColor")) == (255, 255, 255)

    page.evaluate("() => window.vwPageCommand('i1')")
    assert rgb(look("A2")["ink"]) == (0xE7, 0xE2, 0xD9)
    assert rgb(look("A3")["fill"]) != (255, 255, 0)

    page.evaluate("() => window.vwPageCommand('i0')")
    assert (look("A3"), look("A2")) == day


def test_a_fill_far_down_a_long_sheet_shows_in_the_piece_drawn_for_it(viewer, page):
    open_colours(viewer, page)
    page.query_selector_all("#tabs button")[1].click()
    bring_row(page, 1100, 1200)
    assert page.evaluate(LOOK, "B1101")["fill"] == "rgb(255, 255, 0)"
    assert page.evaluate(LOOK, "B1100")["fill"] == NONE


def test_an_xls_shows_its_fills_and_its_texts_colour_and_weight(viewer, page):
    """Read from its own records: SheetJS reads an .xls's fills but no font, and no row or column"""
    look = open_colours(viewer, page, "colours.xls")
    # A first row the file does not fill is as plain as any other
    assert look("A1")["fill"] == NONE
    assert look("A2")["fill"] == "rgb(255, 255, 0)"
    # Blank cells, which SheetJS does not keep, written as one record for the two
    assert look("B2")["fill"] == "rgb(255, 255, 0)"
    assert look("C2")["fill"] == "rgb(255, 255, 0)"
    # Navy with text given no colour, which takes white
    assert look("A3")["fill"] == "rgb(0, 0, 128)"
    assert look("A3")["ink"] == "rgb(255, 255, 255)"
    assert look("A4")["ink"] == "rgb(255, 0, 0)"
    assert look("A4")["weight"] == "700"


def test_an_xls_fills_the_cells_not_written_in_a_filled_row_or_column(viewer, page):
    look = open_colours(viewer, page, "colours.xls")
    for address in ("B5", "C5"):
        assert look(address)["fill"] == "rgb(153, 204, 0)", address
    for address in ("D2", "D3", "D4"):
        assert look(address)["fill"] == "rgb(255, 153, 0)", address
    # Written with no style of its own where the row and the column cross
    assert look("D5")["fill"] == NONE


def test_a_workbook_whose_styles_cannot_be_read_is_drawn_plain_and_not_refused(viewer, page):
    """The readers in xlsx-styles.js are newer than the sheet's drawing, and must not stop it"""
    page.add_init_script(
        "document.addEventListener('DOMContentLoaded', () => {"
        " vwXlsxStyles = () => { throw new Error('unreadable styles'); }; })"
    )
    look = open_colours(viewer, page)
    assert "Yellow" in page.text_content("#sheet")
    assert look("A3")["fill"] == NONE


def rich_cell(made, runs):
    """A workbook whose one cell, A1, is a shared string of formatted runs."""
    return made("rich.xlsx", small_xlsx('<row r="1"><c r="A1" t="s"><v>0</v></c></row>', [runs]))


def test_formatted_runs_in_a_cell_keep_their_weight_slant_line_and_size(viewer, page, made):
    viewer("xlsx.html", rich_cell(made, (
        '<r><rPr><b/><sz val="20"/></rPr><t>Big</t></r>'
        '<r><rPr><i/><u/></rPr><t xml:space="preserve"> and slanted</t></r>'
    )))
    wait_for_sheet(page)
    cell = page.locator("#sheet td", has_text="Big").first
    assert cell.locator("b").inner_text() == "Big"
    assert cell.locator("i").inner_text().strip() == "and slanted"
    assert "underline" in cell.locator("i").evaluate("e => getComputedStyle(e.closest('span')).textDecorationLine")
    assert cell.locator("b").evaluate("e => getComputedStyle(e).fontSize") != cell.locator("i").evaluate(
        "e => getComputedStyle(e).fontSize")


def test_markup_in_a_cells_formatted_runs_stays_text(viewer, page, made):
    """
    SheetJS writes a formatted run's text into its HTML unescaped, and its size into a style
    attribute, so a crafted cell could put its own markup and styles on the page.
    """
    viewer("xlsx.html", rich_cell(made, (
        "<r><rPr><b/></rPr><t>&lt;style&gt;body{background:red}&lt;/style&gt;&lt;img src=\"x\"&gt;</t></r>"
        '<r><rPr><sz val="11;position:fixed;inset:0&quot;"/></rPr><t>pinned</t></r>'
    )))
    wait_for_sheet(page)
    page.wait_for_function("() => document.querySelector('#sheet').textContent.includes('pinned')")
    assert page.evaluate("() => document.querySelectorAll('#sheet img, #sheet style').length") == 0
    assert page.evaluate("() => getComputedStyle(document.body).backgroundColor") != "rgb(255, 0, 0)"
    assert page.evaluate(
        "() => [...document.querySelectorAll('#sheet *')].every(e => getComputedStyle(e).position !== 'fixed')")
    assert "body{background:red}" in page.locator("#sheet").inner_text()



def test_a_sheet_that_declares_itself_the_whole_grid_opens_at_once(viewer, page, made):
    """
    The sheet took its size from the <dimension> the file declares, not from its cells, so a
    one-cell file that called itself a million rows by 16,384 columns took 9.5 s to draw on a
    Mac, and 40 s with a colour scale over that range.
    """
    data = small_xlsx('<row r="1"><c r="A1"><v>7</v></c></row>', dimension="A1:XFD1048576")
    started = time.monotonic()
    viewer("xlsx.html", made("whole.xlsx", data))
    wait_for_sheet(page)
    wait_until_done(page)
    took = time.monotonic() - started
    assert took < 3, f"{took:.1f} s"
    assert page.locator("#sheet td", has_text="7").count() >= 1


def test_a_merge_down_a_long_column_leaves_the_sheet_in_pieces(viewer, page, made):
    """
    A piece was stretched to the foot of every merge begun in it, so one merge down 60,000 rows
    made the sheet one piece: 9.8 s and 120,002 rows on the page on a Mac, against 0.2 s without it.
    """
    data = small_xlsx(
        '<row r="1"><c r="A1"><v>1</v></c><c r="B1"><v>7</v></c></row>'
        '<row r="60000"><c r="A60000"><v>2</v></c></row>',
        after_data='<mergeCells count="1"><mergeCell ref="B1:B60000"/></mergeCells>',
    )
    started = time.monotonic()
    viewer("xlsx.html", made("tall-merge.xlsx", data))
    wait_for_sheet(page)
    wait_until_done(page)
    took = time.monotonic() - started
    assert took < 3, f"{took:.1f} s"
    # Pieces drawn, by their rows, and those standing in for pieces not drawn yet
    drawn = page.evaluate("() => [...document.querySelectorAll('#grid > .vw-p')].map(p => p.querySelectorAll('tr').length)")
    later = page.locator("#grid > .vw-later").count()
    assert len(drawn) + later > 1 and max(drawn) < 10000, (drawn, later)
    # The merge's value is drawn once, at its top
    assert page.locator("#sheet td", has_text="7").count() == 1


def test_a_colour_scale_too_large_for_the_rules_budget_is_left_off_before_it_is_read(viewer, page):
    """A colour scale reads every cell it covers for its lowest and highest, which was done before the budget was checked."""
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    took = page.evaluate(
        "() => { const started = performance.now();"
        "  const rule = { type: 'colorScale', ranges: [{ s: { r: 0, c: 0 }, e: { r: 1048575, c: 16383 } }],"
        "    cfvos: [{ type: 'min' }, { type: 'max' }], colours: ['#f8696b', '#63be7b'] };"
        "  const sheet = { style: { rules: [rule] }, lastRow: 1048575, lastCol: 16383, cell: () => ({ t: 'n', v: 1 }) };"
        "  if (vwConditional(sheet) !== null) return -1;"
        "  return performance.now() - started; }"
    )
    assert 0 <= took < 100, f"{took:.0f} ms"
