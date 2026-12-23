"""
xlsx.html on workbooks encrypted with a password: issue #107.

tests/fixtures/README.md says how each fixture is encrypted. The same code was run by hand on
files LibreOffice wrote and on msoffcrypto-tool's samples, which came from Office.
"""

import pytest

from server import FIXTURES
from test_cards import contrast
from test_xlsx import wait_for_sheet

LOCKED = ["locked.xlsx", "locked-2007.xlsx", "locked.xls", "locked-97.xls", "locked-xor.xls"]


def asked(viewer, page, name, **params):
    viewer("xlsx.html", name, **params)
    page.wait_for_selector("#vw-pw", timeout=20000)


def answer(page, password):
    page.fill("#vw-pw", password)
    page.click(".vw-ask-btn")


@pytest.mark.parametrize("name", LOCKED)
def test_a_locked_workbook_opens_with_its_password(viewer, page, name):
    asked(viewer, page, name)
    assert "This spreadsheet is password protected" in page.text_content("#vw-status")
    assert page.text_content("#sheet").strip() == ""

    answer(page, "gander")

    wait_for_sheet(page)
    assert "Surveying" in page.text_content("#sheet")
    assert page.query_selector_all("#tabs button")[2].text_content() == "Notes"
    # The password is not left lying in the page
    assert page.query_selector("#vw-pw") is None


@pytest.mark.parametrize("name", LOCKED)
def test_a_wrong_password_says_so_and_can_be_tried_again(viewer, page, name):
    asked(viewer, page, name)
    answer(page, "Gander")

    page.wait_for_selector("#vw-pw-alert", timeout=20000)
    assert page.text_content("#vw-pw-alert") == "That password did not work."
    assert page.text_content("#sheet").strip() == ""

    answer(page, "gander")
    wait_for_sheet(page)
    assert "Surveying" in page.text_content("#sheet")


def test_a_protected_workbook_that_needs_no_password_just_opens(viewer, page):
    """Excel encrypts one under a password of its own, and opens it without asking."""
    assert b"\x2f\x00" in (FIXTURES / "protected.xls").read_bytes()
    viewer("xlsx.html", "protected.xls")
    wait_for_sheet(page)
    assert "Surveying" in page.text_content("#sheet")
    assert page.query_selector("#vw-pw") is None


def test_a_file_set_to_hash_for_minutes_asks_at_once(viewer, page, made):
    """Excel's built-in password is tried first, which froze the page for 24 s before it asked."""
    locked = (FIXTURES / "locked.xlsx").read_bytes()
    # The digit added comes off the spaces the XML ends with, so the stream keeps its length
    slow = locked.replace(b'spinCount="100000"', b'spinCount="9999999"').replace(b"</encryption> ", b"</encryption>")
    assert len(slow) == len(locked) and slow != locked
    # Read once first: Windows' antivirus tries the same password on a new file, and holds it for as long
    file = made("locked.xlsx", slow)
    assert file.read_bytes() == slow
    viewer("xlsx.html", file)
    page.wait_for_selector("#vw-pw", timeout=5000)


def test_encryption_gander_cannot_read_is_not_asked_about(viewer, page, made):
    """Asking would only turn down the right password."""
    locked = (FIXTURES / "locked.xlsx").read_bytes()
    assert locked.count(b'cipherAlgorithm="AES"') == 2
    viewer("xlsx.html", made("locked.xlsx", locked.replace(b'cipherAlgorithm="AES"', b'cipherAlgorithm="RC2"')))
    page.wait_for_selector(".vw-error", timeout=15000)
    said = page.text_content(".vw-error-detail")
    assert said.startswith("It is encrypted, but not in a way Gander can read")
    assert page.query_selector("#vw-pw") is None


@pytest.mark.parametrize("scheme, night", [("light", 0), ("dark", 0), ("light", 1)])
def test_the_prompt_is_readable_and_fits_the_screen(viewer, page, scheme, night):
    page.emulate_media(color_scheme=scheme)
    page.set_viewport_size({"width": 360, "height": 640})
    asked(viewer, page, "locked.xls", night=night)
    answer(page, "wrong")
    page.wait_for_selector("#vw-pw-alert", timeout=15000)

    for part in ("#vw-pw-alert", ".vw-ask-btn", "#vw-pw", ".vw-ask-title"):
        assert contrast(page, part) >= 4.5, part
    card, field = (page.evaluate(f"getComputedStyle(document.querySelector('{part}')).backgroundColor")
                   for part in ("#vw-status", "#vw-pw"))
    # A sheet goes dark with Night mode and not with the phone, and the field with its card
    assert (card == "rgb(255, 255, 255)") == (field == "rgb(255, 255, 255)") == (not night)
    card, button = page.query_selector("#vw-status").bounding_box(), page.query_selector(".vw-ask-btn").bounding_box()
    assert card["x"] >= 0 and card["x"] + card["width"] <= 360
    assert button["height"] >= 48 and button["x"] + button["width"] <= card["x"] + card["width"]
