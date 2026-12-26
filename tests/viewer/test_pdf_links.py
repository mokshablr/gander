"""
Links in a PDF, issue #91 as books and web pages have it: a tap on a link's box hands a web,
mail or phone address to the app to offer, and goes to a place in the document itself.

links.pdf is A4, 595 by 842 points. Page 1 has a link on each line, at the heights
make_fixtures.py gives them, and page 3 of 5 has a "Notes" heading its internal link goes to.
"""

import io

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen import canvas

from helpers import RECORD_OFFERS, offered, pan, set_page_scale, wait_for_pdf, wait_for_page

A4_W, A4_H = 595, 842

# The middle of each line's link on page 1, in PDF points from the bottom left
WEBSITE = (150, 705)
MAIL = (120, 665)
NOTES = (130, 625)
SCRIPT = (150, 585)
NOWHERE = (150, 545)

# A tap waits this long for a second one before it counts as a link's, and a little more
SETTLE_MS = 500


def opened(viewer, page):
    page.add_init_script(RECORD_OFFERS)
    viewer("pdf.html", "links.pdf")
    wait_for_pdf(page, pages=5)
    wait_for_page(page, 0)


def at(page, point, index=0):
    """Where [point] on page [index] is on the screen, in CSS px."""
    box = page.evaluate(
        "(i) => { const r = document.querySelectorAll('#pages .pg')[i].getBoundingClientRect();"
        " return [r.left, r.top, r.width, r.height]; }", index)
    x, y = point
    return box[0] + box[2] * x / A4_W, box[1] + box[3] * (A4_H - y) / A4_H


def tap(page, point, index=0):
    page.mouse.click(*at(page, point, index))


@pytest.mark.parametrize("point,shown", [
    (WEBSITE, ["https://example.com/press"]),
    (MAIL, ["mailto:desk@example.com"]),
    (SCRIPT, []),
    (NOWHERE, []),
], ids=["website", "email", "javascript", "no link"])
def test_which_taps_offer_an_address(viewer, page, point, shown):
    opened(viewer, page)
    tap(page, point)
    page.wait_for_timeout(SETTLE_MS)
    assert offered(page) == shown
    assert page.evaluate("() => window.scrollY") == 0


def test_a_tap_just_beside_a_small_link_still_finds_it(viewer, page):
    """A finger is wider than the box a word's link makes: a few dp of room round it"""
    opened(viewer, page)
    # The box's top edge is at 714 points
    page.mouse.click(*at(page, (WEBSITE[0], 714 + 1)))
    page.wait_for_timeout(SETTLE_MS)
    assert offered(page) == ["https://example.com/press"]


def test_a_double_tap_on_a_link_zooms_and_offers_nothing(viewer, page):
    opened(viewer, page)
    x, y = at(page, WEBSITE)
    page.mouse.click(x, y)
    page.wait_for_timeout(120)
    page.mouse.click(x, y)
    page.wait_for_timeout(SETTLE_MS)
    assert offered(page) == []


def test_a_tap_that_puts_a_selection_away_follows_no_link(viewer, page):
    opened(viewer, page)
    page.wait_for_function("() => document.querySelector('.textLayer span')")
    page.evaluate(
        "() => { const s = document.querySelector('.textLayer span');"
        " getSelection().selectAllChildren(s); }")
    tap(page, WEBSITE)
    page.wait_for_timeout(SETTLE_MS)
    assert offered(page) == []


def test_a_link_to_a_place_goes_to_it_partway_down_its_page(viewer, page):
    """XYZ with a top: the Notes heading on page 3 comes to the top of the screen"""
    opened(viewer, page)
    tap(page, NOTES)
    page.wait_for_function(
        "() => document.querySelectorAll('#pages .pg')[2].getBoundingClientRect().top < 0",
        timeout=5000)
    page.wait_for_timeout(200)
    # The destination's top is 320 points up page 3
    top = at(page, (0, 320), 2)[1]
    assert abs(top) <= 2, f"Notes' place is {top} px from the top of the screen"
    assert offered(page) == []


def test_a_link_to_a_place_goes_to_the_top_of_a_pinched_screen(viewer, page):
    """The screen shows a third of the page then, and need not show the part of it scrolled to"""
    opened(viewer, page)
    assert set_page_scale(page, 3) > 2
    # Down and across the first page, where the screen is no longer at the page's top left
    pan(page, 100, 300)
    left = page.evaluate("() => visualViewport.pageLeft")
    x, y = at(page, NOTES)
    page.evaluate("([x, y]) => document.querySelector('.pg').dispatchEvent("
                  "new MouseEvent('click', { bubbles: true, clientX: x, clientY: y }))", [x, y])
    page.wait_for_function("() => scrollY > 1000", timeout=5000)
    page.wait_for_timeout(200)
    top = at(page, (0, 320), 2)[1] - page.evaluate("() => visualViewport.offsetTop")
    assert abs(top) <= 2, f"Notes' place is {top} px from the top of the screen"
    assert page.evaluate("() => visualViewport.pageLeft") == left


def test_a_link_works_in_a_file_that_asked_for_its_password(viewer, page, made):
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4, encrypt=StandardEncryption("swan"))
    c.linkURL("https://example.com/press", (60, 690, 300, 720))
    c.showPage()
    c.save()
    page.add_init_script(RECORD_OFFERS)
    viewer("pdf.html", made("locked.pdf", out.getvalue()))
    page.fill("#vw-pw", "swan")
    page.keyboard.press("Enter")
    wait_for_pdf(page, pages=1)
    wait_for_page(page, 0)
    # Enter clicks the card's button, and a tap straight after that is a double tap's second
    page.wait_for_timeout(SETTLE_MS)
    tap(page, WEBSITE)
    page.wait_for_timeout(SETTLE_MS)
    assert offered(page) == ["https://example.com/press"]
