"""prose.html's PowerPoint 97-2003 outline, on outline.ppt.

The fixture is written by hand in make_fixtures.py: three slides, the first with a title,
bullets at two levels, a picture and a speaker note, the second with its text in the slide
list alone, the third empty. What is checked here is the page: that a compound file holding
a presentation reaches the outline whatever it is named, that each slide arrives in order
with its parts, and that the note over the outline says what it is and offers the file to
another app. How faithfully the reader follows real decks was measured against LibreOffice
over 400 of them when it was written.
"""

import pytest

from test_cards import contrast
from test_prose_doc import compound, record, u16, u32

TITLE = "Riverside Footbridge Survey"
SECOND_TITLE = "Timeline: Brücke Süd"


def wait_for_outline(page, timeout=20000):
    page.wait_for_function(
        "() => document.querySelector('.vw-paper > section') && "
        "document.querySelector('#container').textContent.includes('No text or pictures')",
        timeout=timeout,
    )


def sheet_text(page):
    return page.evaluate("() => document.querySelector('.vw-paper > section').innerText")


def test_each_slide_arrives_in_order_with_its_parts(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    text = sheet_text(page)
    order = ["Slide 1", TITLE, "Deck boards and railings", "North span first", "Drainage outlets",
             "Notes", "Bring the moisture meter.", "Slide 2", SECOND_TITLE, "Week one: north span",
             "Week two: south span", "Slide 3", "No text or pictures on this slide"]
    places = [text.index(part) for part in order]
    assert places == sorted(places)


def test_a_slide_is_a_heading_by_its_title_or_else_its_number(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    heads = page.evaluate("() => [...document.querySelectorAll('.vw-paper h2')].map(h => h.textContent)")
    assert heads == [TITLE, SECOND_TITLE, "Slide 3"]


def test_bullets_keep_their_levels(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    seen = page.evaluate("""() => {
      const out = {};
      for (const p of document.querySelectorAll('.vw-paper p')) {
        const label = p.querySelector('.vw-label');
        const text = p.textContent.slice(label ? label.textContent.length : 0);
        out[text] = { label: label ? label.textContent.trim() : null,
                      indent: parseFloat(getComputedStyle(p).marginLeft) };
      }
      return out;
    }""")
    top, deeper = seen["Deck boards and railings"], seen["North span first"]
    assert top["label"] == "•" and deeper["label"] == "–"
    assert deeper["indent"] > top["indent"]
    # Text in the slide list alone, in the one-byte encoding, is a body's bullets too
    assert seen["Week one: north span"]["label"] == "•"


def test_the_picture_comes_after_the_text_at_its_size_on_the_slide(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    page.wait_for_function("() => { const i = document.querySelector('.vw-paper img'); return i && i.complete; }")
    img = page.evaluate("""() => {
      const i = document.querySelector('.vw-paper img');
      const text = [...document.querySelectorAll('.vw-paper p')].find(p => p.textContent.includes('Drainage outlets'));
      return { natural: i.naturalWidth, width: i.style.width, alt: i.alt,
               after: !!(text.compareDocumentPosition(i) & Node.DOCUMENT_POSITION_FOLLOWING) };
    }""")
    assert img == {"natural": 64, "width": "144pt", "alt": "Picture on slide 1", "after": True}


def test_the_note_says_it_is_an_outline_and_tells_the_app(viewer, page, port):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    channel = port()
    assert channel.wait_for(r"outline") == "outline"
    note = page.text_content(".vw-outline-note p")
    assert "outline of this presentation" in note
    button = page.wait_for_selector(".vw-outline-note .vw-elsewhere-btn", timeout=5000)
    assert button.inner_text() == "Open in another app"

    button.click()
    assert channel.wait_for(r"elsewhere") == "elsewhere"


def test_a_page_given_no_channel_has_a_note_but_no_button(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    page.wait_for_timeout(300)
    assert page.query_selector(".vw-outline-note") is not None
    assert page.query_selector(".vw-outline-note .vw-elsewhere-btn") is None


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_note_is_readable_on_either_phone(viewer, page, port, scheme):
    page.emulate_media(color_scheme=scheme)
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    port()
    page.wait_for_selector(".vw-outline-note .vw-elsewhere-btn", timeout=5000)
    assert contrast(page, ".vw-outline-note p") >= 4.5
    assert contrast(page, ".vw-outline-note .vw-elsewhere-btn") >= 4.5


def test_night_mode_turns_the_outline_and_its_note_over(viewer, page, port):
    viewer("prose.html", "outline.ppt", night="1")
    wait_for_outline(page)
    page.wait_for_function("() => document.documentElement.classList.contains('vw-night-ready')")
    port()
    page.wait_for_selector(".vw-outline-note .vw-elsewhere-btn", timeout=5000)
    seen = page.evaluate("""() => ({
      paper: getComputedStyle(document.querySelector('.vw-paper > section')).backgroundColor,
      note: getComputedStyle(document.querySelector('.vw-outline-note')).backgroundColor,
    })""")
    assert seen["paper"] == "rgb(0, 0, 0)"
    assert seen["note"] == "rgb(45, 42, 35)"
    for selector in (".vw-outline-note p", ".vw-outline-note .vw-elsewhere-btn", ".vw-paper h2",
                     ".vw-paper > section .vw-body > p"):
        assert contrast(page, selector) >= 4.5, selector


def test_the_note_is_not_printed(viewer, page):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    page.emulate_media(media="print")
    assert page.evaluate("getComputedStyle(document.querySelector('.vw-outline-note')).display") == "none"


def test_a_slides_number_title_and_notes_head_stay_with_what_follows_on_paper(viewer, page):
    # On real decks a "Slide n" or "Notes" could end a printed sheet with its slide on the next
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    page.emulate_media(media="print")
    kept = page.evaluate(
        """() => {
          const sheet = document.querySelector('.vw-paper > section');
          const labels = [...sheet.querySelectorAll('p')].filter(p => /^(Slide \\d+|Notes)$/.test(p.textContent));
          return [...sheet.querySelectorAll('h2'), ...labels].map(e => [e.textContent, getComputedStyle(e).breakAfter]);
        }"""
    )
    # Three headings, the numbers over the two titled slides, and the first slide's notes head
    assert len(kept) == 6, kept
    assert all(rule == "avoid" for _, rule in kept), kept


def test_a_search_finds_words_in_the_slides_and_their_notes(viewer, page, port):
    viewer("prose.html", "outline.ppt")
    wait_for_outline(page)
    channel = port()
    channel.query("moisture")
    channel.wait_for_count(1, 1)
    channel.clear_inbox()
    channel.query("span")
    channel.wait_for_count(1, 3)


@pytest.mark.parametrize("fixture, name, expect", [
    # The streams inside choose, not the name, in either direction
    ("outline.ppt", "slides.doc", TITLE),
    ("legacy.doc", "report.ppt", "Field Survey, Willowmere"),
])
def test_the_streams_choose_the_reader_whatever_the_name(viewer, page, fixture, name, expect):
    viewer("prose.html", fixture, name=name, ext=name.rsplit(".", 1)[1])
    page.wait_for_function(
        "(t) => document.querySelector('#container').textContent.includes(t)", arg=expect, timeout=20000)
    shown = page.query_selector(".vw-outline-note") is not None
    assert shown == (fixture == "outline.ppt")


def deck(*texts):
    """
    A presentation of one slide, its texts in the slide list, each a list of records after its
    type: a TextHeaderAtom starts a text, and what says how it is set follows its characters.
    """
    listed = record(0, 0, 0x03F3, bytes(12) + u32(256) + bytes(4))
    for kind, words, *more in texts:
        listed += record(0, 0, 0x0F9F, u32(kind)) + record(0, 0, 0x0FA0, words.encode("utf-16-le")) + b"".join(more)
    return compound({"PowerPoint Document": record(15, 0, 0x03E8, record(15, 0, 0x0FF0, listed))})


def test_a_slides_number_is_shown_and_its_dates_header_and_footer_are_not(viewer, page, made):
    """
    Each is a star in the text, and the record after it says which. The number's was taken for a
    date's of the reader's own choosing, so a slide showed the star, and its number for its date,
    and a date in a format of its own was a star too.
    """
    texts = [(4, f"{name} * here", record(0, 0, kind, u32(len(name) + 1) + bytes(more)))
             for name, kind, more in [("Number", 0x0FD8, 0), ("Date", 0x0FF7, 4), ("Generic", 0x0FF8, 0),
                                      ("Custom", 0x1015, 128), ("Header", 0x0FF9, 0), ("Footer", 0x0FFA, 0)]]
    viewer("prose.html", made("fields.ppt", deck(*texts, (4, "A real * star"))))
    page.wait_for_function("() => document.querySelector('.vw-paper > section')")
    lines = page.eval_on_selector_all(".vw-body > p", "ps => ps.map(p => p.textContent)")
    assert lines == ["Number 1 here", "Date  here", "Generic  here", "Custom  here", "Header  here", "Footer  here",
                     "A real * star"]


@pytest.mark.parametrize("mask, flags, bullet", [(0x4, 0x4, True), (0x5, 0x4, False), (0x5, 0x5, True)],
                         ids=["coloured", "taken-off", "put-on"])
def test_a_bullet_given_a_colour_is_still_a_bullet(viewer, page, made, mask, flags, bullet):
    """A paragraph that said only how its bullet looks was read as one that said it has none."""
    styles = record(0, 0, 0x0FA1, u32(6) + u16(0) + u32(mask) + u16(flags) + u32(6) + u32(0))
    viewer("prose.html", made("bullet.ppt", deck((1, "Point", styles))))
    page.wait_for_function("() => document.querySelector('.vw-paper > section')")
    assert page.text_content(".vw-body > p") == ("\u2022Point" if bullet else "Point")
