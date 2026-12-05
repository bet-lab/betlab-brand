"""The type specimen page (site/type.html) in Chromium and WebKit."""
from urllib.parse import parse_qs, urlparse

import pytest
from fontTools.ttLib import TTFont

from betlab_font import build
from helpers import instance

ENGINES = ["chromium", "webkit"]


def _open(page_for, engine, query=""):
    return page_for(engine, query, path="type.html", ready="betlabType")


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
    assert (s["S"], s["cr"], s["eb"], s["px"]) == (54, 100, 4, 64) and s["text"] == "betlab table label"
    p.wait_for_function("location.search === '?w=54&cr=100&eb=4&px=64'", timeout=3000)


def test_set_lists_the_letters_in_the_font(page_for, built):
    p = _open(page_for, "chromium")
    cmap = TTFont(built.with_suffix(".ttf")).getBestCmap()
    letters = sorted(chr(c) for c in cmap if 0x21 <= c <= 0x7E)
    assert p.evaluate("document.getElementById('set').textContent") == " ".join(letters)
    words = p.evaluate("[...document.querySelectorAll('#words p')].map(e => e.textContent)")
    assert words and all(set(w) <= set(letters) | {" "} for w in words)


@pytest.mark.parametrize("engine", ENGINES)
def test_typed_betlab_takes_the_logo_spacing(page_for, built, engine):
    """At 200 px (the normal cut) the width the browser gives "betlab" is the logo alternates' advances: calt is on."""
    p = _open(page_for, engine, "?t=betlab&px=200")
    width = p.evaluate("""(() => { const r = document.createRange();
        r.selectNodeContents(document.getElementById('specimen')); return r.getBoundingClientRect().width; })()""")
    font = instance(built.with_suffix(".ttf"), 540, 56)
    logo = sum(font["hmtx"][build.logo_name(ch)][0] for ch in "betlab") * 200 / 1000
    text = sum(font["hmtx"][ch][0] for ch in "betlab") * 200 / 1000
    assert width == pytest.approx(logo, abs=0.05) and abs(logo - text) > 1  # 1.4 px apart at S 54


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
