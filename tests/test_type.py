"""The type specimen page (site/type.html) in Chromium and WebKit."""
from urllib.parse import parse_qs, urlparse

import pytest
from fontTools.ttLib import TTFont

from betlab_font import build
from helpers import instance, shape

ENGINES = ["chromium", "webkit"]


def _open(page_for, engine, query="", drop=()):
    return page_for(engine, query, path="type.html", ready="betlabType", drop=drop)


def _state(p):
    return p.evaluate("betlabType.getState()")


def _query(p):
    return parse_qs(urlparse(p.url).query, keep_blank_values=True)


@pytest.mark.parametrize("engine", ENGINES)
def test_query_sets_the_specimen(page_for, engine):
    p = _open(page_for, engine, "?t=table%20label&w=60&cr=50&eb=-4&px=48")
    s = _state(p)
    assert (s["text"], s["S"], s["cr"], s["eb"], s["px"]) == ("table label", 60, 50, -4, 48)
    assert p.evaluate("document.getElementById('specimen').textContent") == "table label"
    assert p.evaluate("getComputedStyle(document.getElementById('specimen')).fontSize") == "48px"
    fvs = p.evaluate("getComputedStyle(document.getElementById('specimen')).fontVariationSettings")
    assert '"wght" 600' in fvs and '"CRNR" 50' in fvs and '"EBAR" -4' in fvs
    assert p.evaluate("document.getElementById('text').value") == "table label"
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_values_clamp_and_fall_back(page_for, engine):
    s = _state(_open(page_for, engine, "?w=20&cr=500&eb=abc&px=5"))
    assert (s["S"], s["cr"], s["eb"], s["px"]) == (32, 100, 4, 12)
    s = _state(_open(page_for, engine, "?w=100&cr=-3&eb=99&px=9999"))
    assert (s["S"], s["cr"], s["eb"], s["px"]) == (80, 0, 16, 240)
    s = _state(_open(page_for, engine, "?w=1e309&cr=-1e309"))  # numbers past any range still clamp
    assert (s["S"], s["cr"]) == (80, 0)


@pytest.mark.parametrize("engine", ENGINES)
def test_editing_writes_the_url(page_for, engine):
    p = _open(page_for, engine)
    p.fill("#text", "abate bleat")
    p.fill("#px-num", "120")
    p.dispatch_event("#px-num", "change")
    p.wait_for_function("new URLSearchParams(location.search).get('t') === 'abate bleat'", timeout=3000)
    q = _query(p)
    assert q["px"] == ["120"] and q["w"] == ["54"]
    assert p.evaluate("getComputedStyle(document.getElementById('specimen')).fontSize") == "120px"
    lines = p.evaluate("[...document.querySelectorAll('#waterfall .line')].map(e => e.textContent)")
    assert lines and set(lines) == {"abate bleat"}


@pytest.mark.parametrize("engine", ENGINES)
def test_characters_the_font_lacks_still_render(page_for, engine):  # Review Focus 5
    """Upper case, digits and Hangul are not in the font: they show as the .notdef box (or the browser's fallback)
    without breaking the page; an empty text and a very long one keep the page and the URL working."""
    p = _open(page_for, engine, "?t=ABC%20123%20%ED%95%9C%EA%B8%80")
    assert _state(p)["text"] == "ABC 123 한글"
    p.fill("#text", "")
    p.wait_for_function("new URLSearchParams(location.search).get('t') === ''", timeout=3000)
    long = "betlab " * 200
    p.fill("#text", long)
    assert len(_state(p)["text"]) == 500
    assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert p.console_errors == []


def test_reset_returns_to_defaults(page_for):
    p = _open(page_for, "chromium", "?t=bet&w=70&cr=0&eb=10&px=200")
    p.click("#reset")
    s = _state(p)
    assert (s["S"], s["cr"], s["eb"], s["px"]) == (54, 100, 4, 64) and s["text"] == "building energy technology lab"
    p.wait_for_function("location.search === '?w=54&cr=100&eb=4&px=64'", timeout=3000)


def test_set_lists_the_letters_in_the_font(page_for, built):
    p = _open(page_for, "chromium")
    cmap = TTFont(built.with_suffix(".ttf")).getBestCmap()
    letters = sorted(chr(c) for c in cmap if c > 0x20)  # every character but the space, ° · × – — ‘ ’ “ ” … too
    assert p.evaluate("document.getElementById('set').textContent") == " ".join(letters)
    words = p.evaluate("[...document.querySelectorAll('#words p')].map(e => e.textContent)")
    assert words and all(set(w) <= set(letters) | {" "} for w in words)
    assert set("’‘”“–—…·×°") <= set("".join(words))  # a sample sets the ten punctuation marks of 2026-12-10


def _width(p):
    return p.evaluate("""(() => { const r = document.createRange();
        r.selectNodeContents(document.getElementById('specimen')); return r.getBoundingClientRect().width; })()""")


def _matches(width, advances, px):
    """The browser's width of a run is the sum of its advances, exact (subpixel layout) or each rounded to whole px (as
    headless Chromium on Linux lays text out)."""
    exact = sum(advances) * px / 1000
    return min(abs(width - exact), abs(width - sum(round(a * px / 1000) for a in advances))) <= 0.05


@pytest.mark.parametrize("engine", ENGINES)
def test_typed_betlab_takes_the_logo_spacing(page_for, built, engine):
    """The specimen keeps kerning and calt on, and at 200 px (the normal cut) the width the browser gives "betlab" is
    the logo alternates' advances (HarfBuzz itself picks the alternates: tests/test_text.py)."""
    p = _open(page_for, engine, "?t=betlab&px=200")
    style = "getComputedStyle(document.getElementById('specimen'))"
    assert '"calt"' in p.evaluate(f"{style}.fontFeatureSettings") and p.evaluate(f"{style}.fontKerning") == "normal"
    font = instance(built.with_suffix(".ttf"), 540, 56)
    assert _matches(_width(p), [font["hmtx"][build.logo_name(ch)][0] for ch in "betlab"], 200), _width(p)


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("width", [1440, 390])
def test_layout_has_no_horizontal_scroll(page_for, engine, width):
    p = _open(page_for, engine)
    p.set_viewport_size({"width": width, "height": 900})
    assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.parametrize("engine", ENGINES)
def test_no_external_requests_or_console_errors(page_for, engine):
    p = _open(page_for, engine, "?t=table&w=44")
    p.fill("#text", "label")
    assert p.external_requests == [] and p.console_errors == []


def test_url_text_cap_keeps_characters_whole(page_for):
    """The URL's text is capped like the field's maxlength (500 UTF-16 code units, a CRLF newline counted once),
    never inside a surrogate pair."""
    from urllib.parse import quote
    p = _open(page_for, "chromium", "?t=" + quote("a" * 498 + "😀"))
    assert _state(p)["text"] == "a" * 498 + "😀"
    p = _open(page_for, "chromium", "?t=" + quote("a" * 499 + "😀"))
    assert _state(p)["text"] == "a" * 499
    p = _open(page_for, "chromium", "?t=" + quote("a" * 498 + "\r\nb"))
    assert _state(p)["text"] == "a" * 498 + "\nb"


@pytest.mark.parametrize("engine", ENGINES)
def test_controls_work_while_the_ttf_is_still_loading(page_for, engine):
    """With the TTF (the letters list) held back, the size control already works and the field is read-only; once the
    TTF arrives the default text and the letters fill in, and the early setting stays."""
    held = []

    def hold(page):
        page.route("**/font/betlabSans-VF.ttf", lambda route: held.append(route))

    p = page_for(engine, "", path="type.html", ready=None, before=hold)
    p.wait_for_function("document.querySelectorAll('#waterfall .line').length === 6", timeout=10_000)
    for _ in range(100):  # the route handler runs while Playwright waits
        if held:
            break
        p.wait_for_timeout(50)
    assert held and p.evaluate("document.getElementById('text').readOnly")
    p.fill("#px-num", "150")
    p.dispatch_event("#px-num", "change")
    assert p.evaluate("getComputedStyle(document.getElementById('specimen')).fontSize") == "150px"
    p.evaluate("document.getElementById('reset').click()")  # an early reset leaves the default text undecided
    assert _state(p)["text"] is None and _state(p)["px"] == 64
    p.fill("#px-num", "150")
    p.dispatch_event("#px-num", "change")
    for route in held:
        route.continue_()
    p.wait_for_function("window.betlabType && window.betlabType.ready", timeout=10_000)
    p.evaluate("betlabType.ready")
    s = _state(p)
    assert s["px"] == 150 and s["text"] == "building energy technology lab"
    ascii_ = "".join(chr(c) for c in range(0x21, 0x7F) if not "A" <= chr(c) <= "Z")  # ASCII but A-Z
    assert s["covered"] == ascii_ + "\u00b0\u00b7\u00d7\u2013\u2014\u2018\u2019\u201c\u201d\u2026"  # ° · × – — ‘ ’ “ ” …
    assert not p.evaluate("document.getElementById('text').readOnly")


@pytest.mark.parametrize("engine", ENGINES)
def test_opsz_follows_the_font_size(page_for, engine):
    """opsz is written out (= font size, clamped to 16..56) rather than left to the engine's optical sizing."""
    p = _open(page_for, engine, "?px=16")
    fvs = "getComputedStyle(document.querySelector(%r)).fontVariationSettings"
    assert '"opsz" 16' in p.evaluate(fvs % "#specimen")
    assert '"opsz" 16' in p.evaluate(fvs % "#waterfall li:first-child .line")  # 12 px: the axis minimum
    assert '"opsz" 56' in p.evaluate(fvs % "#waterfall li:last-child .line")  # 120 px
    p.fill("#px-num", "40")
    p.dispatch_event("#px-num", "change")
    assert '"opsz" 40' in p.evaluate(fvs % "#specimen")


@pytest.mark.parametrize("engine", ENGINES)
def test_text_is_kerned(page_for, built, engine):
    """The browser applies the font's kerning, both ways: at 200 px "gj" (kerned 63 drawing units apart at S 54) and
    "r." (the period closed 50 drawing units toward r, 2026-12-10) are as wide as HarfBuzz sets them with kerning,
    within 1 px of whatever rounding the engine does (headless Chromium on Linux rounds small text to whole pixels in
    its own way: "be" at 16 px came out 21 px against 19.79), and clearly wider or narrower than without kerning. The
    kerning values themselves, the small cut's too, are HarfBuzz's tests."""
    ttf = built.with_suffix(".ttf")
    for text, sign in (("gj", 1), ("r.", -1)):
        p = _open(page_for, engine, f"?t={text}&px=200")
        kerned = sum(a for _, _, a in shape(ttf, text, 540, 56)) * 200 / 1000
        plain = sum(a for _, _, a in shape(ttf, text, 540, 56, features={"kern": False})) * 200 / 1000
        assert sign * (kerned - plain) > 2.5 and abs(_width(p) - kerned) <= 1.0, (text, _width(p), kerned, plain)


@pytest.mark.parametrize("engine", ENGINES)
def test_page_works_without_the_ttf(page_for, engine):
    """If the TTF (read only for the list of letters) is missing, the controls still work and the text falls back."""
    p = _open(page_for, engine, "?px=30", drop=("font/betlabSans-VF.ttf",))
    assert _state(p)["text"] == "betlab table label"
    p.fill("#text", "label")
    p.fill("#px-num", "90")
    p.dispatch_event("#px-num", "change")
    assert p.evaluate("getComputedStyle(document.getElementById('specimen')).fontSize") == "90px"
    assert _state(p)["text"] == "label"


@pytest.mark.parametrize("engine", ENGINES)
def test_space_selects_the_focused_preset(page_for, engine):
    """Shoelace's radio group answers Space by re-selecting the checked button; the page picks the focused one."""
    p = _open(page_for, engine)
    _focus(p, '#weight-preset', '64')
    p.keyboard.press("Space")
    assert _state(p)["S"] == 64
    _focus(p, '#weight-preset', '44')
    p.keyboard.press("Enter")
    assert _state(p)["S"] == 44


def test_copy_link_carries_the_current_state(page_for):
    """The copied link is built from the state, not from the address bar, which lags when the browser refuses a
    history update (WebKit's rate limit, simulated here)."""
    p = _open(page_for, "chromium", "?t=table")
    p.context.grant_permissions(["clipboard-read", "clipboard-write"])
    p.evaluate("() => { history.replaceState = () => { throw new DOMException('rate limited', 'SecurityError'); }; }")
    p.fill("#text", "label")
    p.click("#copy-link")
    p.wait_for_function("navigator.clipboard.readText().then(t => t.includes('t=label'))", timeout=3000)
    assert "t=table" in p.url


@pytest.mark.parametrize("engine", ENGINES)
def test_typing_at_the_limit_keeps_the_text(page_for, engine):
    """At 500 characters a keystroke is refused (maxlength); nothing already there is dropped."""
    p = _open(page_for, engine)
    full = "a" * 499 + "z"
    p.fill("#text", full)
    p.evaluate("document.getElementById('text').setSelectionRange(0, 0)")
    p.focus("#text")
    p.keyboard.type("b")
    assert p.evaluate("document.getElementById('text').value") == full and _state(p)["text"] == full


@pytest.mark.parametrize("engine", ENGINES)
def test_page_works_without_the_woff2(page_for, engine):
    """If the display font is missing the text falls back to another face, and the page and its controls still work."""
    p = _open(page_for, engine, "?t=label", drop=("font/betlabSans-VF.woff2",))
    p.fill("#px-num", "90")
    p.dispatch_event("#px-num", "change")
    assert p.evaluate("getComputedStyle(document.getElementById('specimen')).fontSize") == "90px"
    p.fill("#text", "table")
    assert _state(p)["text"] == "table"


def test_text_field_is_read_only_until_the_page_is_ready():
    """The field starts read-only in the HTML, so text typed before the script knows the default text is not lost."""
    from pathlib import Path
    html = (Path(__file__).resolve().parents[1] / "site" / "type.html").read_text()
    field = html[html.index('<textarea id="text"'):].split(">", 1)[0]
    assert " readonly" in field and 'maxlength="500"' in field


def test_sdist_leaves_out_the_page_tests():
    """The page tests serve site/, which the source distribution does not carry."""
    import tomllib
    from pathlib import Path
    conf = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text())
    assert {"/tests/test_editor.py", "/tests/test_type.py"} <= set(conf["tool"]["hatch"]["build"]["targets"]["sdist"]["exclude"])


@pytest.mark.parametrize("engine", ENGINES)
def test_long_waterfall_rows_scroll_on_a_phone(page_for, engine):
    p = _open(page_for, engine)
    p.set_viewport_size({"width": 390, "height": 844})
    row = "document.querySelector('#waterfall li:last-child .line')"
    assert p.evaluate(f"getComputedStyle({row}).overflowX") == "auto"
    assert p.evaluate(f"{row}.scrollWidth > {row}.clientWidth")
    assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def _focus(p, group, value):
    """Focus a radio button's inner button, where Tab puts the focus (the host itself is not focusable)."""
    p.evaluate("([g, v]) => document.querySelector(`${g} sl-radio-button[value='${v}']`)"
               ".shadowRoot.querySelector('button').focus()", [group, value])
