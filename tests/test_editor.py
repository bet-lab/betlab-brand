import re
import xml.etree.ElementTree as ET

import pytest

from betlab_font import export

SVG = "{http://www.w3.org/2000/svg}"
ENGINES = ["chromium", "webkit"]


@pytest.mark.parametrize("engine", ENGINES)
def test_clamps_weight(page_for, engine):  # Review Focus 3
    p = page_for(engine, "?w=100"); assert p.evaluate("betlab.getState().S") == 70
    p = page_for(engine, "?w=20");  assert p.evaluate("betlab.getState().S") == 32


@pytest.mark.parametrize("engine", ENGINES)
def test_letter_spacing_clamps_and_widens_the_export(page_for, engine):
    p = page_for(engine, "?ls=999"); assert p.evaluate("betlab.getState().ls") == 120
    p = page_for(engine, "?ls=abc"); assert p.evaluate("betlab.getState().ls") == 0
    p = page_for(engine, "?ls=-500"); assert p.evaluate("betlab.getState().ls") == -40

    def width(ls):
        svg = page_for(engine, f"?ls={ls}").evaluate("betlab.exportSVG()")
        return float(ET.fromstring(svg).get("viewBox").split()[2])

    assert width(40) - width(0) == pytest.approx(200, abs=0.5)
    assert width(-20) - width(0) == pytest.approx(-100, abs=0.5)


@pytest.mark.parametrize("engine", ENGINES)
def test_corner_clamps_and_falls_back(page_for, engine):
    p = page_for(engine, "?cr=250"); assert p.evaluate("betlab.getState().cr") == 100
    p = page_for(engine, "?cr=-5"); assert p.evaluate("betlab.getState().cr") == 0
    p = page_for(engine, "?cr=abc"); assert p.evaluate("betlab.getState().cr") == 100
    p = page_for(engine, "?cr=37.6"); assert p.evaluate("betlab.getState().cr") == 38
    p = page_for(engine, ""); assert p.evaluate("betlab.getState().cr") == 100


def test_corner_reaches_preview_export_and_url(page_for):
    p = page_for("chromium", "?cr=0")
    settings = p.evaluate("getComputedStyle(document.querySelector('.preview')).fontVariationSettings")
    assert '"CRNR" 0' in settings
    assert p.evaluate("betlab.exportSVG()") != page_for("chromium", "?cr=100").evaluate("betlab.exportSVG()")
    p.evaluate("""() => {
        const c = document.getElementById("cr");
        c.value = 25;
        c.dispatchEvent(new Event("input", { bubbles: true }));
    }""")
    assert p.evaluate("betlab.getState().cr") == 25
    assert p.evaluate("document.getElementById('cr-num').value") == "25"
    p.wait_for_function("new URLSearchParams(location.search).get('cr') === '25'", timeout=3000)
    assert p.console_errors == []


def test_small_preview_uses_small_master(page_for):  # Review Focus 2
    p = page_for("webkit", "?size=10"); assert "opsz\" 16" in p.evaluate("getComputedStyle(document.querySelector('.preview')).fontVariationSettings")


def test_export_svg_background(page_for):  # Review Focus 4
    p = page_for("chromium", "?bg=none"); assert "<rect" not in p.evaluate("betlab.exportSVG()")
    p = page_for("chromium", "?bg=101114"); assert 'fill="#101114"' in p.evaluate("betlab.exportSVG()")


def test_state_from_query_and_fallbacks(page_for):
    p = page_for("chromium", "?w=48&fg=ffffff&bg=101114&size=40")
    assert p.evaluate("betlab.getState()") == {"S": 48, "ls": 0, "cr": 100, "fg": "ffffff", "bg": "101114", "size": 40, "fit": False}
    assert page_for("chromium", "?ls=12px").evaluate("betlab.getState().ls") == 0
    assert page_for("chromium", "?w=60abc").evaluate("betlab.getState().S") == 54
    p = page_for("chromium", "?w=abc&fg=red&bg=xyz")
    state = p.evaluate("betlab.getState()")
    assert (state["S"], state["fg"], state["bg"]) == (54, "17181b", "none")  # S_DEFAULT


@pytest.mark.parametrize("ls,cr", [(0, 100), (40, 100), (-20, 100), (0, 0), (40, 0)])
def test_exported_svg_matches_the_python_convention(page_for, built, ls, cr):
    svg = page_for("chromium", f"?w=56&fg=17181b&ls={ls}&cr={cr}").evaluate("betlab.exportSVG()")
    root = ET.fromstring(svg)
    x, y, w, h = [float(v) for v in root.get("viewBox").split()]
    assert (x, y, h) == (0, 0, 730)
    paths = root.findall(f"{SVG}path")
    assert paths and all(p.get("d") and p.get("fill") == "#17181b" for p in paths)
    reference = export.wordmark_svg(56, 33, font=built.with_suffix(".ttf"), tracking=ls, corner=cr)
    ref_w = float(ET.fromstring(reference).get("viewBox").split()[2])
    assert w == pytest.approx(ref_w, abs=0.5)
    # Same glyph outlines as the Python exporter: compare the first point of every path.
    def first(d):
        return [float(v) for v in re.match(r"M\s*([\d.\-e]+)[ ,]([\d.\-e]+)", d).groups()]

    ref_paths = ET.fromstring(reference).findall(f"{SVG}path")
    assert len(paths) == len(ref_paths)
    for path, ref in zip(paths, ref_paths):
        assert first(path.get("d")) == pytest.approx(first(ref.get("d")), abs=1)
    # and the whole ink: the corner axis moves points inside the outlines, not only the first one
    for path, ref in zip(paths, ref_paths):
        ours, theirs = _ink(path.get("d")), _ink(ref.get("d"))
        assert ours.symmetric_difference(theirs).area <= 1e-3 * theirs.area


def _ink(d: str):
    """Even-odd ink of an absolute M/L/H/V/Q/C/Z path (the commands both exporters write), curves flattened."""
    from functools import reduce

    from shapely.geometry import Polygon

    rings, ring = [], []
    for op, args in re.findall(r"([MLHVQCZ])([^MLHVQCZ]*)", d):
        v = [float(x) for x in re.findall(r"-?[\d.]+(?:e-?\d+)?", args)]
        pts = list(zip(v[::2], v[1::2]))
        if op == "H":
            ring += [(x, ring[-1][1]) for x in v]
        elif op == "V":
            ring += [(ring[-1][0], y) for y in v]
        elif op == "M":
            ring = [pts[0]]
        elif op == "L":
            ring += pts
        elif op in "QC":
            n = 2 if op == "Q" else 3  # a command may carry several curves in a row
            for k in range(0, len(pts), n):
                ctrl = [ring[-1], *pts[k:k + n]]
                for i in range(1, 9):
                    t = i / 8
                    q = ctrl
                    while len(q) > 1:  # de Casteljau
                        q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(q, q[1:])]
                    ring.append(q[0])
        else:
            rings.append(Polygon(ring).buffer(0))
    return reduce(lambda a, b: a.symmetric_difference(b), rings)


@pytest.mark.parametrize("engine", ENGINES)
def test_export_png_is_a_png_blob(page_for, engine):
    p = page_for(engine, "?bg=none")
    kind, size = p.evaluate("betlab.exportPNG().then(b => [b.type, b.size])")
    assert kind == "image/png" and size > 0


@pytest.mark.parametrize("engine", ENGINES)
def test_no_external_requests_or_console_errors(page_for, engine):
    p = page_for(engine, "?w=60&bg=101114")
    p.evaluate("betlab.exportPNG()")
    assert p.external_requests == []
    assert p.console_errors == []


def test_rapid_weight_changes_keep_the_url(page_for):  # WebKit rate-limits history.replaceState
    p = page_for("webkit", "?w=56")
    p.evaluate("""() => {
        const w = document.getElementById("weight");
        for (let i = 0; i < 300; i++) {
            w.value = 32 + (i % 39);
            w.dispatchEvent(new Event("input", { bubbles: true }));
        }
        w.value = 68;
        w.dispatchEvent(new Event("input", { bubbles: true }));
    }""")
    assert p.evaluate("betlab.getState().S") == 68
    p.wait_for_function("new URLSearchParams(location.search).get('w') === '68'", timeout=3000)
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("ls", [4, -5])
def test_preview_letter_spacing_is_exact(page_for, engine, ls):
    measure = """() => {
        const e = document.querySelector('.preview'), cs = getComputedStyle(e);
        return [parseFloat(cs.fontSize), parseFloat(cs.letterSpacing), e.getBoundingClientRect().width];
    }"""
    p = page_for(engine, f"?w=56&size=240&ls={ls}")
    fs, spacing, width = p.evaluate(measure)
    assert spacing == pytest.approx(ls / 1000 * fs, abs=0.01)
    vb = float(ET.fromstring(p.evaluate("betlab.exportSVG()")).get("viewBox").split()[2])
    width0 = page_for(engine, "?w=56&size=240&ls=0").evaluate(measure)[2]
    # The tracking itself: the box grows by one gap per letter (the trailing one is the box's, cancelled by the
    # negative margin), so preview and export differ by exactly the tracking — independent of how the engine
    # rounds glyph advances (Linux Chromium snaps them to pixels, ~0.1 % narrower than the font's advances).
    assert width - width0 == pytest.approx(6 * spacing, abs=0.5)
    # the box includes the trailing gap, which the negative margin cancels
    assert width - spacing == pytest.approx(vb * 240 / 730, rel=0.003)


@pytest.mark.parametrize("engine", ENGINES)
def test_corner_changes_the_rendered_wordmark(page_for, engine):
    """cr=0 and cr=100 render differently in the engine, and both use the wordmark font (not a fallback)."""
    def shot(query, family=None):
        p = page_for(engine, query)
        p.evaluate("document.fonts.ready")
        if family:
            p.evaluate("f => { document.querySelector('.preview').style.fontFamily = f }", family)
            p.evaluate("document.fonts.ready")
        assert p.evaluate("document.fonts.check('200px \"betlab Wordmark\"')")
        return p.locator(".preview").screenshot()

    rounded, sharp = shot("?w=60&size=200&cr=100"), shot("?w=60&size=200&cr=0")
    fallback = shot("?w=60&size=200&cr=100", "monospace")
    assert rounded != sharp, "the corner axis changed nothing in the rendering"
    assert fallback != rounded and fallback != sharp, "the preview is not drawn with the wordmark font"


@pytest.mark.parametrize("engine", ENGINES)
def test_auto_fit_checkbox_returns_to_fit(page_for, engine):
    p = page_for(engine, "?size=30")
    assert p.evaluate("betlab.getState().fit") is False
    assert p.evaluate("document.getElementById('size-fit').checked") is False
    p.click("#size-fit")
    assert p.evaluate("betlab.getState().fit") is True
    assert p.evaluate("document.getElementById('size-fit').checked") is True
    fitted = p.evaluate("betlab.getState().size")
    assert fitted != 30 and p.evaluate("document.getElementById('size-num').value") == str(fitted)
    p.wait_for_function("!new URLSearchParams(location.search).has('size')", timeout=3000)
    p.evaluate("""() => {
        const s = document.getElementById("size");
        s.value = 50;
        s.dispatchEvent(new Event("input", { bubbles: true }));
    }""")
    assert p.evaluate("betlab.getState().fit") is False
    assert p.evaluate("document.getElementById('size-fit').checked") is False
    p.click("#size-fit")  # fit again, then uncheck: the fitted height stays as the manual size
    p.click("#size-fit")
    assert p.evaluate("betlab.getState().fit") is False
    assert p.evaluate("betlab.getState().size") == fitted
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_wide_manual_preview_scrolls_inside_the_stage(page_for, engine):
    p = page_for(engine, "?size=240")
    p.set_viewport_size({"width": 390, "height": 800})
    dims = p.evaluate("(() => { const s = document.querySelector('.stage'); return [s.scrollWidth, s.clientWidth]; })()")
    assert dims[0] > dims[1]
    p.evaluate("document.querySelector('.stage').scrollLeft = 1e6")
    right = p.evaluate("(() => { const s = document.querySelector('.stage'); return s.scrollLeft + s.clientWidth - s.scrollWidth; })()")
    assert abs(right) <= 1
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_overflowing_stage_is_keyboard_reachable_and_both_edges_show(page_for, engine):
    p = page_for(engine, "?size=240")
    p.set_viewport_size({"width": 390, "height": 800})
    stage = "document.getElementById('stage')"
    p.wait_for_function(f"{stage}.getAttribute('tabindex') === '0'", timeout=3000)
    assert p.evaluate(f"{stage}.getAttribute('aria-label')") == "워드마크 미리보기"
    edges = "(() => { const a = document.getElementById('stage').getBoundingClientRect(), b = document.querySelector('.preview').getBoundingClientRect(); return [b.left - a.left, a.right - b.right]; })()"
    p.evaluate(f"{stage}.scrollLeft = 0")
    assert p.evaluate(edges)[0] >= -1
    p.evaluate(f"{stage}.scrollLeft = 1e6")
    assert p.evaluate(edges)[1] >= -1
    p.click("#size-fit")
    assert p.evaluate(f"{stage}.scrollLeft") == 0
    assert p.evaluate(f"{stage}.hasAttribute('tabindex')") is False
    left, right = p.evaluate(edges)
    assert abs(left - right) <= 2
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_editing_height_after_auto_fit_unchecks_and_survives_reload(page_for, engine):
    p = page_for(engine, "?size=240")
    p.click("#size-fit")
    p.fill("#size-num", "64")
    p.dispatch_event("#size-num", "change")
    assert p.evaluate("document.getElementById('size-fit').checked") is False
    p.wait_for_function("new URLSearchParams(location.search).get('size') === '64'", timeout=3000)
    p.reload()
    p.wait_for_function("window.betlab && betlab.getState", timeout=10000)
    assert p.evaluate("betlab.getState().size") == 64
    assert p.evaluate("document.getElementById('size-fit').checked") is False


@pytest.mark.parametrize("engine", ENGINES)
def test_height_slider_stays_usable_at_320(page_for, engine):
    p = page_for(engine, "")
    p.set_viewport_size({"width": 320, "height": 800})
    assert p.evaluate("document.getElementById('size').getBoundingClientRect().width") >= 120
