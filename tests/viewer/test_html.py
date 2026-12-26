"""html.html: a web page saved as a file, through DOMPurify, into a shadow tree. Issue #93."""

from helpers import highlight_count

DRAWN = (
    "() => { const host = document.getElementById('content');"
    " const card = document.getElementById('vw-status');"
    " return !!host.shadowRoot && !!host.shadowRoot.querySelector('body h1') &&"
    " getComputedStyle(card).display === 'none'; }"
)


def opened(viewer, page, fixture="page.htm", **kw):
    viewer("html.html", fixture, **kw)
    page.wait_for_function(DRAWN, timeout=20000)
    return page


def shadow(page, script, arg=None):
    """[script], a function of the shadow root, run in the page."""
    return page.evaluate(
        "([script, arg]) => new Function('root', 'arg', script)("
        "document.getElementById('content').shadowRoot, arg)",
        [script, arg],
    )


def test_the_page_is_drawn_in_the_code_page_its_meta_element_names(viewer, page):
    opened(viewer, page)
    text = shadow(page, "return root.querySelector('p').textContent")
    assert "café on board" in text


def test_its_stylesheet_styles_it_and_nothing_of_ganders(viewer, page):
    opened(viewer, page)
    heading = shadow(page, "return getComputedStyle(root.querySelector('h1')).color")
    assert heading == "rgb(181, 137, 0)"
    # The rule for its body reaches the copy of its body, and its colour goes behind the screen
    ground = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert ground == "rgb(253, 246, 227)"
    # Gander's card is not set in the page's serif, nor is anything outside the shadow tree
    card_font = page.evaluate("getComputedStyle(document.getElementById('vw-status')).fontFamily")
    assert "serif" not in card_font.split(",")[0]


def test_a_link_to_the_top_or_to_a_name_with_a_percent_sign_is_followed(viewer, page, made):
    words = "<p>words</p>" * 200
    opened(viewer, page, made("links.html", f'<h1>Sale</h1>{words}<h2 id="50%">Half price</h2>{words}'
                              '<a href="#top">Back to top</a> <a href="#50%">Half price</a>'))

    def tapped(name):
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        shadow(page, "[...root.querySelectorAll('a')].find(a => a.textContent === arg).click()", name)
        return page.evaluate("scrollY")

    assert tapped("Back to top") == 0
    assert tapped("Half price") > 1000
    assert abs(shadow(page, "return root.querySelector('h2').getBoundingClientRect().top")) < 5


def test_nothing_in_it_runs_or_loads_another_page(viewer, page):
    opened(viewer, page)
    page.wait_for_timeout(300)
    assert page.title() == "Web page"
    assert page.evaluate("document.body.dataset.ran") is None
    found = shadow(page, """
        return {
          scripts: root.querySelectorAll('script').length,
          frames: root.querySelectorAll('iframe, frame, object, embed').length,
          handlers: root.querySelectorAll('[onerror], [onload], [onclick]').length,
          bodyHandler: root.querySelector('body').hasAttribute('onload'),
        };
    """)
    assert found == {"scripts": 0, "frames": 0, "handlers": 0, "bodyHandler": False}


def test_links_to_websites_stay_and_to_script_or_another_file_are_text(viewer, page):
    opened(viewer, page)
    links = shadow(page, """
        return [...root.querySelectorAll('a')].map(a => [a.textContent, a.getAttribute('href')]);
    """)
    assert links == [
        ["Winter sailings", "#winter"],
        ["Website", "https://example.com/ferry"],
        ["Run", None],
        ["Other page", None],
    ]


def test_a_link_within_the_page_scrolls_to_its_place(viewer, page):
    page.set_viewport_size({"width": 412, "height": 800})
    opened(viewer, page)
    assert page.evaluate("scrollY") == 0
    shadow(page, "root.querySelector('a[href=\"#winter\"]').click()")
    page.wait_for_function("() => scrollY > 1000")
    assert page.evaluate("location.hash") == ""


SVG_LINKS = (
    '<!doctype html><html><body><h1>Plan</h1><svg width="300" height="90" xmlns="http://www.w3.org/2000/svg"'
    ' xmlns:xlink="http://www.w3.org/1999/xlink">'
    '<a id="other" xlink:href="other.html"><rect width="300" height="30"/></a>'
    '<a id="web" xlink:href="https://example.com/"><rect y="30" width="300" height="30"/></a>'
    '<a id="near" xlink:href="#far"><rect y="60" width="300" height="30"/></a>'
    '</svg><div style="height:3000px"></div><h2 id="far">Far</h2></body></html>'
)


def svg_links(page):
    return shadow(page, """
        return [...root.querySelectorAll('svg a')].map(a =>
            [a.id, a.getAttribute('href') || a.getAttributeNS('http://www.w3.org/1999/xlink', 'href')]);
    """)


def test_an_svg_link_written_with_xlink_is_kept_or_made_text_as_any_link_is(viewer, page, made):
    opened(viewer, page, made("svg-links.htm", SVG_LINKS))
    assert svg_links(page) == [["other", None], ["web", "https://example.com/"], ["near", "#far"]]


def test_an_svg_link_within_the_page_scrolls_to_its_place(viewer, page, made):
    page.set_viewport_size({"width": 412, "height": 800})
    opened(viewer, page, made("svg-links.htm", SVG_LINKS))
    shadow(page, "root.getElementById('near').dispatchEvent(new MouseEvent('click', {bubbles: true, composed: true, cancelable: true}))")
    page.wait_for_function("() => scrollY > 1000")
    assert page.evaluate("location.hash") == ""


def test_a_picture_beside_the_file_is_asked_of_the_folder(viewer, page):
    opened(viewer, page)
    src = shadow(page, "return root.querySelector('img').getAttribute('src')")
    assert src == "/beside?path=x"


def test_find_searches_and_marks_the_page_in_its_shadow_tree(viewer, page, port):
    opened(viewer, page)
    p = port()
    p.query("Heronsgate")
    assert p.wait_for_count(1, 2, done=True)
    assert highlight_count(page, "vw-find-active") == 1
    assert highlight_count(page, "vw-find") == 1
    # The highlight is drawn, which takes a rule inside the shadow tree
    painted = shadow(page, """
        const sheet = [...root.querySelectorAll('style')].map(s => s.textContent).join('');
        return sheet.includes('::highlight(vw-find-active)');
    """)
    assert painted


def test_a_page_with_no_colours_of_its_own_is_black_on_white_in_a_dark_theme(viewer, page, made):
    page.emulate_media(color_scheme="dark")
    opened(viewer, page, made("bare.html", "<h1>Bare</h1><p>No colours here.</p>"))
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(255, 255, 255)"
    assert shadow(page, "return getComputedStyle(root.querySelector('p')).color") == "rgb(0, 0, 0)"
    # Nor set in Gander's own font, which the page around it is
    font = shadow(page, "return getComputedStyle(root.querySelector('p')).fontFamily")
    assert "Roboto" not in font


def test_a_page_with_no_meta_element_takes_the_guessed_code_page(viewer, page, made):
    opened(viewer, page, made("cyrillic.html", "<h1>Привет</h1>"
                              .encode("windows-1251")), encoding="windows-1251")
    assert shadow(page, "return root.querySelector('h1').textContent") == "Привет"


def test_a_meta_element_outranks_the_guess(viewer, page):
    opened(viewer, page, encoding="windows-1251")
    assert "café" in shadow(page, "return root.querySelector('p').textContent")


def test_a_tapped_link_to_a_website_asks_to_go_there(viewer, page):
    """
    As in a browser. The app stops it and offers the address to the reader (#91); nothing
    answers here, as the app would let nothing load, and the page stays.
    """
    went = []

    def answer(route):
        went.append((route.request.url, route.request.is_navigation_request()))
        route.fulfill(status=204)

    page.route("https://example.com/**", answer)
    opened(viewer, page)
    shadow(page, "root.querySelector('a[href^=\"https\"]').click()")
    page.wait_for_timeout(300)
    assert went == [("https://example.com/ferry", True)]
    assert shadow(page, "return root.querySelector('h1').textContent") == "Willowmere ferry timetable"


def test_a_style_for_print_is_not_used_on_screen(viewer, page, made):
    source = ('<html><head><style media="print">p { display: none }</style>'
              '<style media="screen">p { color: rgb(1, 2, 3) }</style></head>'
              '<body><h1>Kept</h1><p>words</p></body></html>')
    opened(viewer, page, made("printed.htm", source))
    p = shadow(page, "const s = getComputedStyle(root.querySelector('p')); return [s.display, s.color]")
    assert p == ["block", "rgb(1, 2, 3)"]
