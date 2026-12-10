"""
The channel from the app, which every page takes through app.js: only from the message named
vw-search-port, with each command handed to the page's one handler and an error in it kept off
the page.
"""

import pytest

from helpers import wait_for_page, wait_for_pdf, wait_until_done
from port import Port
from test_pdf_simple import opened as simple_opened

ERROR_CARD = (
    "() => { const e = document.getElementById('vw-status');"
    " return !!e && e.className.indexOf('vw-error') >= 0 && getComputedStyle(e).display !== 'none'; }"
)

# Commands no page knows, or knows with nothing sensible after the letter
NONSENSE = ["Z", "", "g", "gx", "g-1", "e", "ex", "e99999", "i", "\u0000"]


def ready_pdf(page):
    wait_for_pdf(page)
    wait_for_page(page, 0)


def ready_book(page):
    page.wait_for_function("() => !document.querySelector('#epub-bar').hidden", timeout=20000)


def ready_web(page):
    page.wait_for_function(
        "() => { const host = document.getElementById('content');"
        " return !!host.shadowRoot && !!host.shadowRoot.querySelector('body'); }",
        timeout=20000,
    )
    wait_until_done(page)


PAGES = [
    ("pdf.html", "six-pages.pdf", ready_pdf),
    ("text.html", "plain.txt", wait_until_done),
    ("md.html", "notes.md", wait_until_done),
    ("docx.html", "report.docx", wait_until_done),
    ("pptx.html", "deck.pptx", wait_until_done),
    ("xlsx.html", "budget.xlsx", wait_until_done),
    ("prose.html", "memo.rtf", wait_until_done),
    ("html.html", "page.htm", ready_web),
    ("epub.html", "harbour.epub", ready_book),
]


@pytest.mark.parametrize("html,fixture,ready", PAGES, ids=[p[0] for p in PAGES])
def test_every_page_shrugs_off_commands_it_does_not_know_and_still_searches(viewer, page, html, fixture, ready):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    viewer(html, fixture)
    ready(page)
    p = Port(page)
    for command in NONSENSE:
        p.send(command)
    p.query("e")
    p.wait_for(r"\d+ \d+ 1")
    assert not page.evaluate(ERROR_CARD)
    assert errors == []


def test_the_simple_view_shrugs_off_commands_it_does_not_know_and_still_goes_to_a_page(page, server):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    simple_opened(page, server, sizes=[(600, 800)] * 3)
    p = Port(page)
    for command in NONSENSE:
        p.send(command)
    p.go_to_page(3)
    p.wait_for(r"page 3 3")
    assert not page.evaluate(ERROR_CARD)
    assert errors == []


def test_a_port_in_any_other_message_is_not_taken(viewer, page):
    viewer("text.html", "plain.txt")
    wait_until_done(page)
    page.evaluate(
        "() => { const stray = new MessageChannel();"
        " window.__stray = []; stray.port1.onmessage = (e) => window.__stray.push(String(e.data));"
        " window.postMessage('not-ours', '*', [stray.port2]); }"
    )
    p = Port(page)
    p.query("e")
    p.wait_for(r"\d+ \d+ 1")
    assert page.evaluate("() => window.__stray") == []


def test_a_command_that_throws_leaves_the_document_up(viewer, page):
    viewer("text.html", "plain.txt")
    wait_until_done(page)
    page.evaluate(
        "() => vwOnCommand(function () { throw new Error('a command went wrong'); },"
        " function () { window.__failed = true; })"
    )
    p = Port(page)
    p.send("q")
    page.wait_for_function("() => window.__failed === true", timeout=5000)
    assert not page.evaluate(ERROR_CARD)
