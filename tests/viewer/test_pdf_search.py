"""
Find-in-document, over the message port ViewerActivity really uses.

Every assertion here is on the wire format PortMessage.kt parses, so the two
halves of the protocol are pinned against each other: PortMessageTest proves
Kotlin reads these strings, and this proves the page writes them.

six-pages.pdf contains "tenancy" exactly three times, in three different
cases, and nothing else in it matches.
"""

import io

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from helpers import (
    canvas_widths, highlight_count, pan, set_page_scale, wait_for_band, wait_for_page, wait_for_pdf,
    wait_for_text_layer,
)


def open_and_attach(viewer, page, port, fixture="six-pages.pdf", **params):
    """
    The document open, its first page finished with its words in place, and the port
    attached. paint() puts a hit's highlight on before report() sends its count, so a
    count arriving means the highlights on the pages drawn by then are on as well.
    """
    viewer("pdf.html", fixture, **params)
    wait_for_pdf(page)
    wait_for_page(page, 0)
    return port()


# ---------------------------------------------------------------------------
# Counting
# ---------------------------------------------------------------------------

def test_a_query_reports_how_many_it_found(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    assert p.wait_for_count(1, 3, done=True)


def test_matching_ignores_case(viewer, page, port):
    """The three hits are "tenancy", "Tenancy" and "TENANCY"."""
    p = open_and_attach(viewer, page, port)
    p.query("TENANCY")
    assert p.wait_for_count(1, 3, done=True)


def test_a_query_that_matches_nothing_reports_nothing(viewer, page, port):
    """
    Zero of zero, never one of zero: the readout would otherwise say "1/0" and
    TalkBack would read "Match 1 of 0" aloud.
    """
    p = open_and_attach(viewer, page, port)
    p.query("wombat")
    assert p.wait_for_count(0, 0, done=True)


def test_an_empty_query_clears_the_count(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)
    p.clear_inbox()

    p.query("")
    assert p.wait_for_count(0, 0)


# ---------------------------------------------------------------------------
# Text that takes care to read: search-runs.pdf, one line for each test here
# ---------------------------------------------------------------------------

def highlighted(page):
    """The words under the current hit's highlight, as the text layer holds them."""
    return page.evaluate(
        "() => { const h = CSS.highlights.get('vw-find-active');"
        " return h ? [...h].map(r => r.toString()).join('|') : null; }"
    )


def found_once(viewer, page, port, query):
    p = open_and_attach(viewer, page, port, "search-runs.pdf")
    p.query(query)
    assert p.wait_for_count(1, 1, done=True)
    return highlighted(page)


def test_a_word_in_two_runs_is_found(viewer, page, port):
    """
    "landlord" changes font after "land", so pdf.js hands it over as two runs. The gap
    between two runs of a line is nothing: a space there made the word unfindable.
    """
    assert found_once(viewer, page, port, "landlord") == "landlord"


def test_words_either_side_of_a_line_end_are_found(viewer, page, port):
    """A line end is a space to a search, as it is to a reader: "last" ends one line."""
    assert found_once(viewer, page, port, "last day") == "lastday"


def test_two_runs_of_a_line_are_not_joined_by_a_space(viewer, page, port):
    """The other half of the above: "land lord" is not what the page says."""
    p = open_and_attach(viewer, page, port, "search-runs.pdf")
    p.query("land lord")
    assert p.wait_for_count(0, 0, done=True)


def test_a_highlight_keeps_its_place_after_a_letter_lower_case_lengthens(viewer, page, port):
    """
    Four Turkish capital dotted I come before "depozito", and lower case writes each as
    two characters. The highlight was that many characters to the right of the word.
    """
    assert found_once(viewer, page, port, "depozito") == "depozito"


def test_an_accent_written_as_a_mark_matches_the_typed_letter(viewer, page, port):
    """The file says "citta" and a combining grave; a keyboard types the one letter."""
    assert found_once(viewer, page, port, "citt\u00e0") == "citta\u0300"


def test_a_typed_letter_and_mark_match_too(viewer, page, port):
    assert found_once(viewer, page, port, "citta\u0300") == "citta\u0300"


def test_a_radical_standing_for_its_character_is_found(viewer, page, port):
    """The file gives U+2F08, a radical, where the word has U+4EBA, which looks the same."""
    assert found_once(viewer, page, port, "\u627f\u79df\u4eba") == "\u627f\u79df\u2f08"


def test_a_final_sigma_matches_the_capital(viewer, page, port):
    """The capitals' last letter is typed in lower case as the final sigma."""
    assert found_once(viewer, page, port, "\u03bf\u03b4\u03bf\u03c2") == "\u039f\u0394\u039f\u03a3"


# ---------------------------------------------------------------------------
# Stepping
# ---------------------------------------------------------------------------

def test_next_wraps_round_at_the_end(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)
    p.next()
    p.wait_for_count(2, 3)
    p.next()
    p.wait_for_count(3, 3)

    p.clear_inbox()
    p.next()
    assert p.wait_for_count(1, 3)


def test_previous_wraps_round_at_the_start(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)

    p.prev()
    assert p.wait_for_count(3, 3)


# ---------------------------------------------------------------------------
# Highlighting
# ---------------------------------------------------------------------------

def test_the_hits_on_screen_are_highlighted(viewer, page, port):
    """
    Ranges through CSS.highlights rather than wrapping the text in elements,
    which would rebuild the text layer the selection depends on.

    A highlight is a Range over the text layer, and a text layer only exists
    for a page currently drawn. So the registry holds the hits on the pages in
    the band, never necessarily all of them: the count in the toolbar comes
    from the index, which does cover the whole document.
    """
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)

    shown = highlight_count(page, "vw-find")
    assert 1 <= shown <= 3, f"{shown} highlights for three hits over three pages"
    assert highlight_count(page, "vw-find-active") == 1


def test_clearing_takes_the_highlights_with_it(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)
    assert highlight_count(page) >= 1

    p.clear()
    p.wait_for_count(0, 0)
    assert highlight_count(page, "vw-find") == 0
    assert highlight_count(page, "vw-find-active") == 0


def test_exactly_one_hit_is_ever_the_active_one(viewer, page, port):
    """
    Two registries, and the active one holds a single range however far the
    reader steps. Two active highlights at once would read as two answers to
    "where am I".
    """
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)

    for expected in (2, 3, 1):
        p.next()
        p.wait_for_count(expected, 3)
        assert highlight_count(page, "vw-find-active") == 1


def test_stepping_to_a_hit_brings_its_page_into_view(viewer, page, port):
    """
    stepTo draws the target page before scrolling to it, so a hit on a page
    outside the band is not scrolled to and then found blank.
    """
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)
    p.next()
    p.next()
    p.wait_for_count(3, 3)
    wait_for_band(page)

    # the third hit is on page 3, which must now carry a bitmap
    assert canvas_widths(page)[2] > 300


def words_on(hits, pages=40):
    """A PDF of [pages] pages of plain words, with those [hits] has for a page on it instead."""
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4)
    for n in range(1, pages + 1):
        c.drawString(72, 700, hits.get(n, f"Plain page {n}"))
        c.showPage()
    c.save()
    return out.getvalue()


def test_a_first_query_sent_whole_goes_to_its_hit(viewer, page, port, made):
    """A pasted or swiped word comes in one piece, before any of the text has been read."""
    p = open_and_attach(viewer, page, port, made("far.pdf", words_on({30: "heron here"})))
    p.query("heron")
    p.wait_for_count(1, 1)
    wait_for_page(page, 29)
    middle = page.evaluate(
        "() => { const r = document.querySelectorAll('#pages .pg')[29].getBoundingClientRect();"
        " return r.top < innerHeight / 2 && r.bottom > innerHeight / 2; }")
    assert middle


def test_scrolling_on_with_a_search_open_stays_where_it_was_put(viewer, page, port, made):
    """Pages land as the reader scrolls, and none of them is a reason to go back to the hit."""
    p = open_and_attach(viewer, page, port, made("near.pdf", words_on({1: "heron here"})))
    p.query("heron")
    p.wait_for_count(1, 1)
    for y in range(400, 4400, 400):
        page.evaluate("y => window.scrollTo(0, y)", y)
        page.wait_for_timeout(100)
        wait_for_band(page)
        assert abs(page.evaluate("scrollY") - y) < 2


def pinched_on_the_first_of(viewer, page, port, made, hits, pages=8, **params):
    """A search for heron at its first hit, [hits] being page: its places, then pinched in to 3x."""
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4)
    for n in range(1, pages + 1):
        c.drawString(72, 770, f"Page {n}")
        for x, y in hits.get(n, ()):
            c.drawString(x, y, "heron")
        c.showPage()
    c.save()
    p = open_and_attach(viewer, page, port, made("birds.pdf", out.getvalue()), **params)
    assert set_page_scale(page, 3) > 2
    p.query("heron")
    p.wait_for_count(1, sum(map(len, hits.values())))
    page.wait_for_function("() => CSS.highlights.has('vw-find-active')")
    wait_for_band(page)
    return p


# How far inside the screen's edges the active hit is, the least of the four
HIT_INSIDE = """() => { const v = visualViewport,
  r = [...CSS.highlights.get('vw-find-active')][0].getBoundingClientRect();
  return Math.min(r.top - v.offsetTop, v.offsetTop + v.height - r.bottom,
    r.left - v.offsetLeft, v.offsetLeft + v.width - r.right); }"""
SCREEN = "() => [visualViewport.pageLeft, visualViewport.pageTop]"


def test_next_shows_the_hit_to_a_reader_who_is_pinched_in(viewer, page, port, made):
    """At either side of the page, at the foot of the last one, and on a page not drawn before"""
    places = {1: [(72, 600)], 2: [(500, 420)], 7: [(300, 420)], 8: [(20, 30)]}
    p = pinched_on_the_first_of(viewer, page, port, made, places)
    assert page.evaluate(HIT_INSIDE) >= 0
    for n in (2, 3, 4, 1):
        p.clear_inbox()
        p.next()
        p.wait_for_count(n, 4)
        page.wait_for_function("() => CSS.highlights.has('vw-find-active')")
        wait_for_band(page)
        assert page.evaluate(HIT_INSIDE) >= 0, f"hit {n} is off the screen"


def test_next_leaves_the_screen_alone_where_it_shows_the_hit_already(viewer, page, port, made):
    p = pinched_on_the_first_of(viewer, page, port, made, {2: [(200, 500), (170, 460)]})
    before = page.evaluate(SCREEN)
    p.next()
    p.wait_for_count(2, 2)
    assert page.evaluate(HIT_INSIDE) >= 0
    assert page.evaluate(SCREEN) == before


# The hit's middle, from the foot of the title bar down to the foot of the screen, 0 to 1
HIT_DOWN = """() => { const v = visualViewport, bar = vwTopPx * v.width / innerWidth,
  r = [...CSS.highlights.get('vw-find-active')][0].getBoundingClientRect();
  return ((r.top + r.bottom) / 2 - v.offsetTop - bar) / (v.height - bar); }"""


@pytest.mark.browser_context_args(
    viewport={"width": 412, "height": 400}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
def test_a_hit_is_clear_of_the_bars_on_the_short_screen_a_keyboard_leaves(viewer, page, port, made):
    """The bars are as tall on the screen however far in the reader is, and the screen is half gone"""
    places = {2: [(72, 420)], 4: [(300, 420)], 6: [(72, 500)]}
    p = pinched_on_the_first_of(viewer, page, port, made, places, top=140, foot=24)
    for n in (1, 2, 3):
        if n > 1:
            p.next()
            p.wait_for_count(n, 3)
            page.wait_for_function("() => CSS.highlights.has('vw-find-active')")
            wait_for_band(page)
        assert 0.3 < page.evaluate(HIT_DOWN) < 0.7, f"hit {n} is not in the middle"


def test_a_page_landing_leaves_a_reader_who_moved_while_pinched_in(viewer, page, port, made):
    """Moving about inside the pinched screen scrolls no page, and is still moving on from the hit"""
    p = pinched_on_the_first_of(viewer, page, port, made, {1: [(72, 700)]})
    page.evaluate("() => { window.wasY = scrollY; }")
    pan(page, 300, 400)
    before = page.evaluate(SCREEN)
    assert page.evaluate(HIT_INSIDE) < 0 and page.evaluate("scrollY === wasY")
    p.night_mode(True)
    page.wait_for_function("() => document.documentElement.classList.contains('vw-night')")
    wait_for_band(page)
    assert page.evaluate(SCREEN) == before


# ---------------------------------------------------------------------------
# The page indicator, the other message on the same channel
# ---------------------------------------------------------------------------

def test_the_page_number_is_reported_as_soon_as_the_port_arrives(viewer, page, port):
    """
    Unprompted, because somebody who opens a document and reads the first page
    without scrolling still has to be told how long it is, and go-to-page has
    no total to check against until this has been sent.
    """
    p = open_and_attach(viewer, page, port)
    assert p.wait_for(r"page 1 6")


def test_scrolling_to_the_end_reports_the_last_page(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.wait_for(r"page 1 6")

    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    assert p.wait_for(r"page 6 6")


def test_a_one_page_document_never_reports_a_page(viewer, page, port):
    """Nothing to indicate, so the pill and the go-to-page control stay away."""
    p = open_and_attach(viewer, page, port, fixture="embedded-font.pdf")
    # The page reports on the port the moment it arrives, ahead of any command, so a
    # report would be in the inbox before this count is.
    p.query("wombat")
    p.wait_for_count(0, 0)
    assert p.pages() == []


def test_a_page_report_still_comes_while_a_search_is_open(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.query("tenancy")
    p.wait_for_count(1, 3)
    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    assert p.wait_for(r"page 6 6")


# ---------------------------------------------------------------------------
# Go to page
# ---------------------------------------------------------------------------

def test_going_to_a_page_scrolls_to_it_says_so_and_draws_it(viewer, page, port):
    p = open_and_attach(viewer, page, port, fixture="forty-pages.pdf")
    p.wait_for(r"page 1 40")
    p.clear_inbox()

    p.go_to_page(25)

    assert p.wait_for(r"page 25 40")
    # The jump arrives over the port, so the band could settle on pages 1 and 2 before it
    wait_for_page(page, 24)
    assert canvas_widths(page)[24] > 300


def test_a_page_number_that_does_not_exist_is_ignored(viewer, page, port):
    """
    Bounds are checked in the page as well as in Kotlin, because an exception
    thrown inside the port's onmessage takes the channel down for the life of
    the document.
    """
    p = open_and_attach(viewer, page, port, fixture="forty-pages.pdf")
    p.wait_for(r"page 1 40")
    p.clear_inbox()

    p.go_to_page(0)
    p.go_to_page(41)
    p.go_to_page(-1)

    # and the channel is still alive afterwards: commands are handled in order, so
    # these three have been by the time the next is answered
    p.go_to_page(10)
    assert p.wait_for(r"page 10 40")


def test_a_command_that_is_nonsense_does_not_kill_the_channel(viewer, page, port):
    p = open_and_attach(viewer, page, port)
    p.send("")
    p.send("z")
    p.send("gnot-a-number")

    p.query("tenancy")
    assert p.wait_for_count(1, 3)


# ---------------------------------------------------------------------------
# The phone's font size
# ---------------------------------------------------------------------------

def _first_span_font_px(page):
    return page.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('#pages .pg .textLayer span')).fontSize)")


def test_the_text_layer_divides_its_type_by_the_text_zoom(viewer, page):
    """
    Android's WebView enlarges every font a page sets by the phone's font size, the text
    layer's included, while pdf.js measures each run on a canvas the zoom never reaches. At
    130% each run was drawn 30% wider than the words under it, and a Persian search
    highlight sat a word to the right. readTextZoom writes the zoom to --vw-text-zoom and the
    layer's type is divided by it. Desktop Chromium has no text zoom (no blink setting
    reproduces it), so it reads 1 here and the division is checked by setting it.
    """
    viewer("pdf.html", "six-pages.pdf")
    wait_for_pdf(page)
    wait_for_page(page, 0)
    wait_for_text_layer(page)
    zoom = page.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--vw-text-zoom').trim()")
    assert zoom == "1"
    plain = _first_span_font_px(page)
    page.evaluate("() => document.documentElement.style.setProperty('--vw-text-zoom', '1.3')")
    divided = _first_span_font_px(page)
    assert abs(divided - plain / 1.3) < 0.01, (plain, divided)
