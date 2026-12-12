"""
Reopening every document where it was left, issue #92: a Word document at its page, as a PDF
is (test_pdf_resume.py), and the documents that count no pages at the place their page says,
"at <part> <past>", handed back on the URL as at=<part>.<past>. See spot.js.

The app keeps what the page last said and hands it back, so the place said on reopening has to
be the place asked for. A place put on screen and then read back as another would walk the
document a little further every time it was opened.
"""

import re
import time

import pytest

from helpers import big_sheet, wait_until_done

LINES = 600


def numbered_lines(n=LINES):
    return "".join(f"Line {i:04d} of a long file, with enough words to wrap on a phone.\n" for i in range(n))


def told_places(port):
    return [m for m in port.messages() if re.fullmatch(r"at \d+ \d+", m)]


def settled_place(page, port, timeout=8.0):
    """The last place the page said, once it has stopped changing."""
    deadline = time.time() + timeout
    previous, since = None, time.time()
    while time.time() < deadline:
        said = told_places(port)
        current = said[-1] if said else None
        if current != previous:
            previous, since = current, time.time()
        elif current is not None and time.time() - since > 0.8:
            return current
        page.wait_for_timeout(50)
    return previous


def scroll_to_middle(page):
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight * 0.45)")


def text_doc(made):
    return "text.html", made("long.txt", numbered_lines())


def md_doc(made):
    body = "\n\n".join(f"## Part {i}\n\nParagraph {i} of a long Markdown file, *with* some **marks**." for i in range(300))
    return "md.html", made("long.md", "# Notes\n\n" + body)


def html_doc(made):
    body = "".join(f"<h2>Part {i}</h2><p>Paragraph {i} of a long saved page.</p>" for i in range(300))
    return "html.html", made("long.htm", f"<!doctype html><html><body>{body}</body></html>")


def rtf_doc(made):
    body = "\\par ".join(f"Paragraph {i} of a long letter, set as Rich Text." for i in range(400))
    return "prose.html", made("long.rtf", "{\\rtf1\\ansi " + body + "}")


DOCUMENTS = [text_doc, md_doc, html_doc, rtf_doc]


def opened(viewer, page, port, html, path, **params):
    viewer(html, path, **params)
    wait_until_done(page, timeout=25000)
    return port()


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda d: d.__name__)
def test_a_place_said_is_the_place_reopened_at(viewer, page, port, made, document):
    html, path = document(made)
    p = opened(viewer, page, port, html, path)
    scroll_to_middle(page)
    left = settled_place(page, p)
    assert left and left != "at 0 0", f"no place said for a screen half way down: {left}"
    part, past = left.split()[1:]

    p = opened(viewer, page, port, html, path, at=f"{part}.{past}")
    assert settled_place(page, p) == left
    assert page.evaluate("() => window.scrollY") > 0


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda d: d.__name__)
def test_a_document_read_to_its_foot_is_forgotten(viewer, page, port, made, document):
    html, path = document(made)
    p = opened(viewer, page, port, html, path)
    scroll_to_middle(page)
    assert settled_place(page, p) != "at 0 0"
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    assert settled_place(page, p) == "at 0 0"


@pytest.mark.parametrize("told, held", [("u", False), ("qzqzqz", False), (None, True)],
                         ids=["thumb", "search", "nothing"])
def test_moving_the_page_from_the_app_lets_go_of_a_place_reopened_at(viewer, page, port, made, told, held):
    """
    The scroll thumb and a search move the page from outside it, with no touch on the page. Told
    of either, the page stops holding a reopened place, so a picture coming in afterwards doesn't
    pull the reader back up to it. Told nothing, it is still held there, as the pictures need.
    """
    html, path = md_doc(made)
    p = opened(viewer, page, port, html, path)
    scroll_to_middle(page)
    part, past = settled_place(page, p).split()[1:]
    p = opened(viewer, page, port, html, path, at=f"{part}.{past}")
    assert settled_place(page, p) == f"at {part} {past}"

    if told:
        p.send(told)
    page.evaluate("() => window.scrollTo(0, 0)")
    page.evaluate("""() => {
        const late = document.createElement("div");
        late.style.height = "400px";
        document.querySelector("#content").appendChild(late);
    }""")
    page.wait_for_timeout(600)
    assert (page.evaluate("() => window.scrollY") > 0) == held


def test_a_document_at_its_top_says_its_start(viewer, page, port, made):
    html, path = text_doc(made)
    p = opened(viewer, page, port, html, path)
    p.wait_for(r"at 0 0")


def test_the_place_is_the_line_at_the_top_of_the_screen(viewer, page, port, made):
    """Asked for line 300, the text file opens with line 300 just under the top."""
    html, path = text_doc(made)
    at = len(numbered_lines(300))
    p = opened(viewer, page, port, html, path, at=f"0.{at}")
    assert settled_place(page, p) == f"at 0 {at}"
    shown = page.evaluate("""() => {
      const text = document.getElementById('content').firstChild;
      const range = document.createRange();
      range.setStart(text, %d); range.setEnd(text, %d);
      return range.getBoundingClientRect().top;
    }""" % (at, at + 1))
    assert 0 <= shown < 40


def test_a_text_file_draws_on_to_a_place_past_its_first_part(viewer, page, port, made):
    """A file larger than the first part drawn reopens past it, drawing what comes between."""
    line = "x" * 99 + "\n"
    path = made("huge.txt", line * 60000)
    at = 100 * 55000
    p = opened(viewer, page, port, "text.html", path, at=f"0.{at}")
    said = settled_place(page, p, timeout=20)
    assert said == f"at 0 {at}"


def test_a_place_past_the_end_opens_at_the_top(viewer, page, port, made):
    html, path = text_doc(made)
    p = opened(viewer, page, port, html, path, at="0.99999999")
    assert settled_place(page, p) == "at 0 0"
    assert page.evaluate("() => window.scrollY") == 0


# ---------------------------------------------------------------------------
# A deck, by its slide
# ---------------------------------------------------------------------------

def wait_for_slides(page, n=3):
    page.wait_for_function(
        f"() => document.querySelectorAll('#result .slide').length >= {n}", timeout=40000
    )


def test_a_deck_reopens_at_its_slide(viewer, page, port):
    page.set_viewport_size({"width": 980, "height": 700})
    viewer("pptx.html", "deck.pptx")
    wait_for_slides(page)
    p = port()
    page.evaluate("() => document.querySelectorAll('#result .slide')[1].scrollIntoView()")
    assert settled_place(page, p) == "at 1 0"

    viewer("pptx.html", "deck.pptx", at="1.0")
    wait_for_slides(page)
    p = port()
    assert settled_place(page, p) == "at 1 0"
    top = page.evaluate("() => document.querySelectorAll('#result .slide')[1].getBoundingClientRect().top")
    assert abs(top) <= 2


# ---------------------------------------------------------------------------
# A sheet, by the sheet and how far down it
# ---------------------------------------------------------------------------

def wait_for_sheet(page):
    page.wait_for_function("() => document.querySelectorAll('#sheet td').length > 0", timeout=25000)
    wait_until_done(page, timeout=25000)


def test_a_sheet_reopens_where_it_was_scrolled_to(viewer, page, port, made):
    sheet = big_sheet(made, 3000)
    viewer("xlsx.html", sheet)
    wait_for_sheet(page)
    p = port()
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight * 0.4)")
    left = settled_place(page, p)
    assert left, "no place said for a sheet scrolled down"
    part, down = (int(n) for n in left.split()[1:])
    assert part == 1 and down > 0

    viewer("xlsx.html", sheet, at=f"{part}.{down}")
    wait_for_sheet(page)
    p = port()
    again = settled_place(page, p)
    assert again, "no place said on reopening"
    assert again.split()[1] == "1"
    assert abs(int(again.split()[2]) - down) <= 2


def test_a_sheet_at_its_top_says_its_start(viewer, page, port, made):
    viewer("xlsx.html", big_sheet(made, 3000))
    wait_for_sheet(page)
    p = port()
    p.wait_for(r"at 0 0")


def test_a_workbook_reopens_on_the_sheet_it_was_left_on(viewer, page, port):
    viewer("xlsx.html", "budget.xlsx")
    wait_for_sheet(page)
    tabs = page.evaluate("() => [...document.querySelectorAll('#tabs button')].map(b => b.textContent)")
    if len(tabs) < 2:
        pytest.skip("budget.xlsx has one sheet")
    p = port()
    page.click("#tabs button >> nth=1")
    assert settled_place(page, p) == "at 2 0"

    viewer("xlsx.html", "budget.xlsx", at="2.0")
    wait_for_sheet(page)
    active = page.evaluate("() => document.querySelector('#tabs button.active').textContent")
    assert active == tabs[1]


# ---------------------------------------------------------------------------
# A Word document, by its page
# ---------------------------------------------------------------------------

def test_a_word_document_reopens_at_its_page(viewer, page, port):
    viewer("docx.html", "word-pages.docx", resume=4)
    wait_until_done(page, timeout=25000)
    p = port()
    p.wait_for(r"page 4 6")
    top = page.evaluate(
        "() => document.querySelectorAll('.docx-wrapper > section.docx')[3].getBoundingClientRect().top"
    )
    assert abs(top) <= 2


@pytest.mark.parametrize("resume", [1, 7, "x"])
def test_a_word_document_asked_for_no_page_it_has_opens_at_the_top(viewer, page, port, resume):
    viewer("docx.html", "word-pages.docx", resume=resume)
    wait_until_done(page, timeout=25000)
    p = port()
    p.wait_for(r"page 1 6")
    assert page.evaluate("() => window.scrollY") == 0
