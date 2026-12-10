import base64
import re
import struct
import zipfile
import xml.etree.ElementTree as ET

import pytest

from betlab_font import export

SVG = "{http://www.w3.org/2000/svg}"
ENGINES = ["chromium", "webkit"]


@pytest.mark.parametrize("engine", ENGINES)
def test_clamps_weight(page_for, engine):  # Review Focus 3
    p = page_for(engine, "?w=100"); assert p.evaluate("betlab.getState().S") == 70
    p = page_for(engine, "?w=20");  assert p.evaluate("betlab.getState().S") == 44
    p = page_for(engine, "?w=43");  assert p.evaluate("betlab.getState().S") == 44
    p = page_for(engine, "?w=44");  assert p.evaluate("betlab.getState().S") == 44
    assert p.evaluate("[document.getElementById('weight').min, document.getElementById('weight-num').min]") == ["44", "44"]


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


@pytest.mark.parametrize("engine", ENGINES)
def test_ebar_clamps_and_falls_back(page_for, engine):
    for query, want in (("?eb=99", 16), ("?eb=-50", -10), ("?eb=abc", 4), ("?eb=5px", 4), ("?eb=", 4),
                        ("?eb=3.6", 4), ("?eb=-2.4", -2), ("?eb=-7", -7), ("", 4)):
        assert page_for(engine, query).evaluate("betlab.getState().eb") == want, query


@pytest.mark.parametrize("engine", ENGINES)
def test_ebar_reaches_preview_export_url_and_link(page_for, engine):
    p = page_for(engine, "?eb=-10")
    settings = p.evaluate("getComputedStyle(document.querySelector('.preview')).fontVariationSettings")
    assert '"EBAR" -10' in settings
    assert p.evaluate("document.getElementById('eb').value") == "-10"
    assert "e 가로줄 -10" in p.evaluate("document.getElementById('meta').textContent")
    assert "-eb-10" in p.evaluate("document.getElementById('file-name').textContent")
    assert p.evaluate("betlab.exportSVG()") != page_for(engine, "?eb=4").evaluate("betlab.exportSVG()")
    p.evaluate("""() => {
        const c = document.getElementById("eb");
        c.value = 12;
        c.dispatchEvent(new Event("input", { bubbles: true }));
    }""")
    assert p.evaluate("betlab.getState().eb") == 12
    assert p.evaluate("document.getElementById('eb-num').value") == "12"
    p.wait_for_function("new URLSearchParams(location.search).get('eb') === '12'", timeout=3000)
    p.evaluate("""() => {
        const n = document.getElementById("eb-num");
        n.value = "40";
        n.dispatchEvent(new Event("change", { bubbles: true }));
    }""")
    assert p.evaluate("betlab.getState().eb") == 16
    p.wait_for_function("new URLSearchParams(location.search).get('eb') === '16'", timeout=3000)
    assert "아래 -10 · 위 +16" in p.evaluate("document.querySelector('label[for=eb]').closest('.field').textContent")
    assert p.console_errors == [] and p.external_requests == []


_OVERLAY = """async ([svg, mode]) => {
    const prev = document.querySelector('.preview');
    // the preview box is the 730-unit wordmark box; the SVG frame adds the round letters' undershoot below it, which
    // the preview's text draws below the box: both images are compared over the whole frame
    const frame = Number(svg.match(/viewBox="[^"]* ([0-9.]+)"/)[1]);
    document.querySelectorAll('.parity').forEach((n) => n.remove());
    prev.style.color = mode === 'text' ? '#000' : 'transparent';
    if (mode === 'svg') {
        const r = prev.getBoundingClientRect();
        const img = new Image();
        img.className = 'parity';
        img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg.replaceAll('#17181b', '#000'));
        await img.decode();
        Object.assign(img.style, { position: 'fixed', left: r.left + 'px', top: r.top + 'px',
                                   height: (r.height * frame / 730) + 'px' });
        document.body.append(img);
    }
    await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)));
    const r = prev.getBoundingClientRect();
    // whole pixels around the frame, rounded outward: engines truncate a fractional clip's origin and size apart
    const x = Math.floor(r.left), y = Math.floor(r.top);
    return { clip: { x, y, width: Math.ceil(r.right) - x, height: Math.ceil(r.top + r.height * frame / 730) - y },
             top: r.top, box: r.height };
}"""


def _dark(png: bytes):
    import io

    import numpy as np
    from PIL import Image

    return np.asarray(Image.open(io.BytesIO(png)).convert("L")) < 128


def _capture(p, svg: str, mode: str):
    """Ink mask of the preview ('text') or of the export laid over it ('svg'), over the whole frame: the screenshot
    is exactly the clip _OVERLAY rounds outward to whole pixels, and that clip reaches the frame's bottom (the
    export.FRAME-unit frame below the 730-unit box's top)."""
    import math

    got = p.evaluate(_OVERLAY, [svg, mode])
    clip = got["clip"]
    assert clip["y"] == math.floor(got["top"])
    assert clip["height"] == math.ceil(got["top"] + got["box"] * export.FRAME / 730) - clip["y"], got
    mask = _dark(p.screenshot(clip=clip))
    assert mask.shape[:2] == (clip["height"], clip["width"]), (mask.shape, clip)
    return mask


def _bar_centre(mask, x: int) -> float:
    """Vertical centre (px from the top) of the e bar in pixel column x through the e's centre: the middle one of
    the three ink runs there (ring top, bar, ring bottom)."""
    runs, start = [], None
    for i, ink in enumerate(list(mask[:, x]) + [False]):
        if ink and start is None:
            start = i
        elif not ink and start is not None:
            runs.append((start, i)); start = None
    assert len(runs) == 3, runs
    return (runs[1][0] + runs[1][1]) / 2


def _lowest_ink(mask, path_d: str) -> int:
    """Lowest inked pixel row (px from the top) in the columns under one exported letter path."""
    import numpy as np

    x0, _, x1, _ = _ink(path_d).bounds
    rows = np.nonzero(mask[:, round(x0 * 200 / 730):round(x1 * 200 / 730)].any(axis=1))[0]
    return int(rows.max())


@pytest.mark.parametrize("engine", ENGINES)
def test_ebar_preview_matches_export(page_for, built, engine):
    """At EBAR -10, 4 and 16 the export (harfbuzz) is the Python wordmark_svg at that ebar, and the preview (CSS
    font-variation-settings) draws the same e bar as the export: the bar centre within 1 px (at 200 px the axis
    moves it 7.7 px from -10 to 4), and the whole word closer to the export of its own EBAR than to any other.
    (Pixel for pixel WebKit draws text a little heavier than the same outline as an image, 5 % of the ink at
    every EBAR alike; Chromium matches to 59 px.)"""
    svgs, shots = {}, {}
    for eb in (-10, 4, 16):
        p = page_for(engine, f"?w=56&size=200&eb={eb}")
        svgs[eb] = svg = p.evaluate("betlab.exportSVG()")
        reference = export.wordmark_svg(56, 56, font=built.with_suffix(".ttf"), ebar=eb)
        assert float(ET.fromstring(svg).get("viewBox").split()[2]) == pytest.approx(
            float(ET.fromstring(reference).get("viewBox").split()[2]), abs=0.5)
        ref_paths = [q.get("d") for q in ET.fromstring(reference).findall(f"{SVG}path")]
        paths = [q.get("d") for q in ET.fromstring(svg).findall(f"{SVG}path")]
        assert len(paths) == len(ref_paths) == 6
        for ours, theirs in zip(paths, ref_paths):
            assert _ink(ours).symmetric_difference(_ink(theirs)).area <= 1e-3 * _ink(theirs).area, eb
        p.evaluate("document.fonts.ready")
        shots[eb] = (p, _capture(p, svg, "text"))
    x0, _, x1, _ = _ink(ET.fromstring(svgs[4]).findall(f"{SVG}path")[1].get("d")).bounds
    x = round((x0 + x1) / 2 * 200 / 730)  # the e's centre column, px
    letters = {ch: ET.fromstring(svgs[4]).findall(f"{SVG}path")[i].get("d") for ch, i in (("b", 0), ("e", 1), ("l", 3), ("a", 4))}
    bars = {}
    for eb, (p, text) in shots.items():
        drawn = {e2: _capture(p, svgs[e2], "svg") for e2 in svgs}
        # both captures cover the whole 739-unit frame (_capture) and reach below the baseline (row 200 plus the box
        # top's fraction of a pixel): the e's round bottom dips 9 font units (2.47 px) under the b's bowl, which
        # touches the baseline, at least 2 whole rows at any sub-pixel offset; the a stands on the baseline (A2): its
        # straight bottom ends in the same pixel row as the l's flat foot (the b's lowest ink is a round tangent,
        # which may ink a row less)
        for mask in (text, drawn[eb]):
            low = {ch: _lowest_ink(mask, d) for ch, d in letters.items()}
            assert low["e"] >= 200 and low["e"] >= low["b"] + 2 and low["a"] == low["l"], (eb, low)
        bars[eb] = _bar_centre(text, x)
        assert bars[eb] == pytest.approx(_bar_centre(drawn[eb], x), abs=1.0), eb
        diff = {e2: int((text ^ m).sum()) for e2, m in drawn.items()}
        assert diff[eb] < min(v for e2, v in diff.items() if e2 != eb), (eb, diff)
        assert p.console_errors == [] and p.external_requests == []
    px = 2 * 200 / 730  # px per drawing unit
    assert bars[-10] - bars[4] == pytest.approx(14 * px, abs=1.0) and bars[4] - bars[16] == pytest.approx(12 * px, abs=1.0)


def test_small_preview_uses_small_master(page_for):  # Review Focus 2
    p = page_for("webkit", "?size=10"); assert "opsz\" 16" in p.evaluate("getComputedStyle(document.querySelector('.preview')).fontVariationSettings")


def test_downloads_never_carry_the_background(page_for):  # Review Focus 4
    """The background colour is a preview setting: the SVG has no rect and the PNG stays transparent."""
    for query in ("?bg=none", "?bg=101114", "?bg=ffffff", ""):
        svg = page_for("chromium", query).evaluate("betlab.exportSVG()")
        assert "<rect" not in svg and "101114" not in svg and "ffffff" not in svg


def test_preview_ground_is_white_by_default(page_for):
    p = page_for("chromium", "")
    white = "rgb(255, 255, 255)"
    assert p.evaluate("getComputedStyle(document.getElementById('stage')).backgroundColor") == white
    assert p.evaluate("getComputedStyle(document.body).backgroundColor") == white
    assert p.evaluate("getComputedStyle(document.getElementById('stage')).backgroundImage") == "none"
    assert page_for("chromium", "?bg=none").evaluate("betlab.getState().bg") == "ffffff"


def test_state_from_query_and_fallbacks(page_for):
    p = page_for("chromium", "?w=48&fg=ffffff&bg=101114&size=40")
    assert p.evaluate("betlab.getState()") == {"S": 48, "ls": 0, "cr": 100, "eb": 4, "fg": "ffffff", "bg": "101114", "cut": "auto",
                                               "png": 512, "size": 40, "fit": False}
    assert page_for("chromium", "?ls=12px").evaluate("betlab.getState().ls") == 0
    assert page_for("chromium", "?w=60abc").evaluate("betlab.getState().S") == 54
    p = page_for("chromium", "?w=abc&fg=red&bg=xyz")
    state = p.evaluate("betlab.getState()")
    assert (state["S"], state["fg"], state["bg"]) == (54, "17181b", "ffffff")  # S_DEFAULT, white preview
    state = page_for("chromium", "?cut=tiny&png=99999").evaluate("betlab.getState()")
    assert (state["cut"], state["png"]) == ("auto", 4096)
    assert page_for("chromium", "?fg=FFF").evaluate("betlab.getState().fg") == "ffffff"


@pytest.mark.parametrize("ls,cr", [(0, 100), (40, 100), (-20, 100), (0, 0), (40, 0)])
def test_exported_svg_matches_the_python_convention(page_for, built, ls, cr):
    # bg is in the query to show it is ignored: the editor export matches wordmark_svg without bg
    svg = page_for("chromium", f"?w=56&fg=17181b&bg=101114&ls={ls}&cr={cr}").evaluate("betlab.exportSVG()")
    root = ET.fromstring(svg)
    x, y, w, h = [float(v) for v in root.get("viewBox").split()]
    assert (x, y, h) == (0, 0, export.FRAME)  # the 730 box + the e, a undershoot (9), like wordmark_svg
    paths = root.findall(f"{SVG}path")
    assert paths and all(p.get("d") and p.get("fill") == "#17181b" for p in paths)
    reference = export.wordmark_svg(56, 56, font=built.with_suffix(".ttf"), tracking=ls, corner=cr)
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
def test_export_png_is_a_transparent_png_blob(page_for, engine):
    p = page_for(engine, "?bg=101114")
    kind, size = p.evaluate("betlab.exportPNG().then(b => [b.type, b.size])")
    assert kind == "image/png" and size > 0
    height, corner_alpha, max_alpha = p.evaluate(_PNG_PROBE, "betlab.exportPNG()")
    assert height == 512 and corner_alpha == 0 and max_alpha == 255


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
            w.value = 44 + (i % 27);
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
        assert p.evaluate("document.fonts.check('200px \"betlab Sans\"')")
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


# (expression giving a PNG blob) -> [height, alpha of the top-left pixel, largest alpha]
_PNG_PROBE = """async (expr) => {
    const blob = await eval(expr);
    const img = new Image();
    img.src = URL.createObjectURL(blob);
    await img.decode();
    const c = document.createElement("canvas");
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext("2d");
    g.drawImage(img, 0, 0);
    const data = g.getImageData(0, 0, c.width, c.height).data;
    let max = 0;
    for (let i = 3; i < data.length; i += 4) max = Math.max(max, data[i]);
    return [c.height, data[3], max];
}"""


def _opsz(p, selector=".preview"):
    settings = p.evaluate("s => getComputedStyle(document.querySelector(s)).fontVariationSettings", selector)
    return float(re.search(r'"opsz" ([\d.]+)', settings).group(1))


@pytest.mark.parametrize("engine", ENGINES)
def test_size_cut_forces_the_preview_and_samples(page_for, engine):
    assert _opsz(page_for(engine, "?size=200")) == 56
    assert _opsz(page_for(engine, "?size=200&cut=small")) == 16
    assert _opsz(page_for(engine, "?size=10&cut=normal")) == 56
    assert _opsz(page_for(engine, "?size=10")) == 16
    p = page_for(engine, "?size=200")
    assert _opsz(p, ".sample-word[data-h='14']") < 56
    p.click("#cut sl-radio-button[value='normal']")
    assert p.evaluate("betlab.getState().cut") == "normal"
    assert _opsz(p, ".sample-word[data-h='14']") == 56
    p.wait_for_function("new URLSearchParams(location.search).get('cut') === 'normal'", timeout=3000)
    p.click("#cut sl-radio-button[value='auto']")
    p.wait_for_function("!new URLSearchParams(location.search).has('cut')", timeout=3000)
    assert p.console_errors == []


@pytest.mark.parametrize("size,name", [(24, "작은 판"), (30, "전환 구간"), (40, "전환 구간"), (41, "보통 판")])
def test_cut_name_follows_the_height(page_for, size, name):
    """Up to 24 px the small cut, from 41 px (opsz 56) the normal cut, in between the transition."""
    p = page_for("chromium", f"?size={size}")
    assert _opsz(p) == pytest.approx(min(size / 0.73, 56), abs=0.01)
    assert p.evaluate("document.getElementById('meta').textContent").endswith(f"({name})")
    assert "41 px 이상이면 보통 판" in p.evaluate("document.getElementById('cut-note').textContent")


@pytest.mark.parametrize("cut,fs", [("small", 16), ("normal", 56), ("auto", 56)])
def test_export_follows_the_size_cut(page_for, built, cut, fs):
    svg = page_for("chromium", f"?w=56&cut={cut}").evaluate("betlab.exportSVG()")
    reference = export.wordmark_svg(56, fs, font=built.with_suffix(".ttf"))
    assert ET.fromstring(svg).get("viewBox") == ET.fromstring(reference).get("viewBox")
    paths = [p.get("d") for p in ET.fromstring(svg).findall(f"{SVG}path")]
    ref_paths = [p.get("d") for p in ET.fromstring(reference).findall(f"{SVG}path")]
    for ours, theirs in zip(paths, ref_paths):
        assert _ink(ours).symmetric_difference(_ink(theirs)).area <= 1e-3 * _ink(theirs).area


def test_weight_presets_and_swatches(page_for):
    p = page_for("chromium", "?w=50")
    assert p.evaluate("document.getElementById('weight-preset').value") == ""
    p.click("#weight-preset sl-radio-button[value='64']")
    assert p.evaluate("betlab.getState().S") == 64
    assert p.evaluate("document.getElementById('weight-num').value") == "64"
    p.click("#bg-swatches .swatch[data-hex='141c2e']")
    p.click("#fg-swatches .swatch[data-hex='ffffff']")
    state = p.evaluate("betlab.getState()")
    assert (state["bg"], state["fg"]) == ("141c2e", "ffffff")
    assert p.evaluate("getComputedStyle(document.getElementById('stage')).backgroundColor") == "rgb(20, 28, 46)"
    assert p.evaluate("document.querySelector('#fg-swatches [aria-checked=true]').dataset.hex") == "ffffff"
    p.wait_for_function("new URLSearchParams(location.search).get('bg') === '141c2e'", timeout=3000)
    p.focus("#fg-swatches .swatch[data-hex='ffffff']")
    p.keyboard.press("ArrowRight")  # arrow keys move the choice like a radio group
    assert p.evaluate("betlab.getState().fg") == "1f3d73"
    p.fill("#bg-hex", "#ABC")
    p.press("#bg-hex", "Enter")
    assert p.evaluate("betlab.getState().bg") == "aabbcc"
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_same_text_and_ground_colour_warns_and_fixes(page_for, engine):
    p = page_for(engine, "?fg=ffffff")
    status = p.locator("#contrast-status")
    assert status.get_attribute("role") == "status" and status.get_attribute("aria-live") == "polite"
    assert "거의 같아" in status.inner_text()
    assert p.locator("#contrast-fix").is_visible()
    stroke = p.evaluate("getComputedStyle(document.querySelector('.preview')).webkitTextStrokeWidth")
    assert stroke == "1px"  # the word stays visible on the white ground
    p.click("#contrast-fix")
    assert p.evaluate("betlab.getState().fg") == "17181b"
    assert status.inner_text() == "" and p.locator("#contrast-fix").is_hidden()
    # Focus moves to the selected text-colour swatch, not into the void.
    assert p.evaluate("document.activeElement.classList.contains('swatch') && document.activeElement.dataset.hex") == "17181b"
    assert p.evaluate("document.activeElement.closest('#fg-swatches') !== null")
    assert page_for(engine, "").locator("#contrast-status").inner_text() == ""
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_png_height_choice(page_for, engine):
    p = page_for(engine, "?png=1024")
    assert p.evaluate(_PNG_PROBE, "betlab.exportPNG()")[0] == 1024
    p.click("#png-preset sl-radio-button[value='256']")
    assert p.evaluate("betlab.getState().png") == 256
    p.wait_for_function("new URLSearchParams(location.search).get('png') === '256'", timeout=3000)
    p.fill("#png-num", "300")
    p.dispatch_event("#png-num", "change")
    assert p.evaluate("betlab.getState().png") == 300
    assert p.evaluate("document.getElementById('png-preset').value") == ""
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_icon_set(page_for, engine):
    p = page_for(engine, "?bg=101114")
    for size in (16, 32, 180, 512):
        height, corner, ink = p.evaluate(_PNG_PROBE, f"betlab.iconPNG({size})")
        assert (height, corner, ink) == (size, 0, 255)
    names = p.evaluate("""async () => {
        const bytes = new Uint8Array(await (await betlab.exportIcons()).arrayBuffer());
        const v = new DataView(bytes.buffer), end = bytes.length - 22;
        if (v.getUint32(end, true) !== 0x06054b50) return null;
        const names = [];
        let p = v.getUint32(end + 16, true);
        for (let i = 0; i < v.getUint16(end + 10, true); i++) {
            const n = v.getUint16(p + 28, true), extra = v.getUint16(p + 30, true), note = v.getUint16(p + 32, true);
            names.push(new TextDecoder().decode(bytes.slice(p + 46, p + 46 + n)));
            p += 46 + n + extra + note;
        }
        return names;
    }""")
    assert names == ["icon-16.png", "icon-32.png", "apple-touch-icon.png", "icon-512.png", "icon.svg"]
    assert p.console_errors == []


def test_icon_matches_the_python_favicon(page_for, built):
    svg = page_for("chromium", "").evaluate("betlab.iconSVG(32)")
    reference = export.favicon_svg(32, font=built.with_suffix(".ttf"))
    side = float(ET.fromstring(svg).get("viewBox").split()[2])
    assert side == pytest.approx(float(ET.fromstring(reference).get("viewBox").split()[2]), abs=1)
    ours, theirs = ET.fromstring(svg).find(f"{SVG}circle"), ET.fromstring(reference).find(f"{SVG}circle")
    for k in ("cx", "cy", "r"):
        assert float(ours.get(k)) == pytest.approx(float(theirs.get(k)), abs=1)
    b, ref_b = ET.fromstring(svg).find(f"{SVG}path").get("d"), ET.fromstring(reference).find(f"{SVG}path").get("d")
    assert _ink(b).symmetric_difference(_ink(ref_b)).area <= 2e-3 * _ink(ref_b).area


def test_copy_svg_and_link(page_for):
    p = page_for("chromium", "?w=60&cut=small")
    p.context.grant_permissions(["clipboard-read", "clipboard-write"])
    p.click("#copy-svg")
    p.wait_for_function("navigator.clipboard.readText().then(t => t.startsWith('<svg'))", timeout=3000)
    assert p.evaluate("navigator.clipboard.readText()") == p.evaluate("betlab.exportSVG()")
    p.click("#copy-link")
    p.wait_for_function("navigator.clipboard.readText().then(t => t.startsWith('http'))", timeout=3000)
    link = p.evaluate("navigator.clipboard.readText()")
    assert "w=60" in link and "cut=small" in link
    assert p.locator("sl-alert").count() >= 1  # a short notice confirms the copy
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_reset_returns_to_defaults(page_for, engine):
    p = page_for(engine, "?w=48&ls=30&cr=0&eb=-10&fg=1f3d73&bg=000000&cut=small&png=2048&size=60")
    p.click("#reset")
    assert p.evaluate("betlab.getState()") == {**p.evaluate("betlab.getState()"), "S": 54, "ls": 0, "cr": 100, "eb": 4,
                                               "fg": "17181b", "bg": "ffffff", "cut": "auto", "png": 512, "fit": True}
    assert p.evaluate("document.getElementById('eb-num').value") == "4"
    p.wait_for_function("location.search === '?w=54&fg=17181b&bg=ffffff&ls=0&cr=100&eb=4'", timeout=3000)
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("width", [1440, 390])
def test_layout_fits_desktop_and_phone(page_for, engine, width):
    p = page_for(engine, "")
    p.set_viewport_size({"width": width, "height": 900})
    assert p.evaluate("document.documentElement.scrollWidth") <= width
    stage = p.evaluate("document.getElementById('stage').getBoundingClientRect().width")
    assert stage > (800 if width == 1440 else 300)
    for sel in ("#dl-svg", "#dl-png", "#dl-icons", "#cut", "#weight"):
        box = p.locator(sel).bounding_box()
        assert box and box["width"] > 40 and box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5
    assert p.console_errors == []


_PNG_DIMS = """async (expr) => {
    const blob = await eval(expr);
    const img = new Image();
    img.src = URL.createObjectURL(blob);
    await img.decode();
    return [img.naturalWidth, img.naturalHeight, blob.type];
}"""


@pytest.mark.parametrize("engine", ENGINES)
def test_png_is_capped_to_canvas_limits(page_for, engine):
    p = page_for(engine, "?png=4096&ls=120")
    cap = p.evaluate("betlab.pngMaxHeight()")
    assert 1000 < cap < 4096
    width, height, kind = p.evaluate(_PNG_DIMS, "betlab.exportPNG()")
    assert kind == "image/png" and height == cap
    assert width * height <= 16_777_216 and max(width, height) <= 8192
    note = p.locator("#png-cap")
    assert note.is_visible() and f"최대 {cap} px" in note.inner_text()
    # normal sizes are unchanged and show no cap
    p = page_for(engine, "?png=1024")
    assert p.locator("#png-cap").is_hidden()
    width, height, _ = p.evaluate(_PNG_DIMS, "betlab.exportPNG()")
    assert height == 1024 and width > height
    p = page_for(engine, "?png=4096")
    width, height, _ = p.evaluate(_PNG_DIMS, "betlab.exportPNG()")
    assert width * height <= 16_777_216 and max(width, height) <= 8192


@pytest.mark.parametrize("engine", ENGINES)
def test_png_download_button_exports_capped_size(page_for, engine, tmp_path):
    p = page_for(engine, "?png=4096&ls=120")
    with p.expect_download() as info:
        p.click("#dl-png")
    path = tmp_path / "w.png"
    info.value.save_as(path)
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert width * height <= 16_777_216 and height == p.evaluate("betlab.pngMaxHeight()")
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_icon_set_download_button(page_for, engine, tmp_path):
    p = page_for(engine, "?bg=101114")
    with p.expect_download() as info:
        p.click("#dl-icons")
    path = tmp_path / "icons.zip"
    info.value.save_as(path)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None  # every CRC checks
        assert z.namelist() == ["icon-16.png", "icon-32.png", "apple-touch-icon.png", "icon-512.png", "icon.svg"]
        out = tmp_path / "unzipped"
        z.extractall(out)
    for name, size in (("icon-16.png", 16), ("icon-32.png", 32), ("apple-touch-icon.png", 180), ("icon-512.png", 512)):
        data = (out / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", data[16:24]) == (size, size)
        assert data[25] == 6  # RGBA colour type
        corner = p.evaluate("""async (b64) => {
            const img = new Image();
            img.src = "data:image/png;base64," + b64;
            await img.decode();
            const c = document.createElement("canvas");
            c.width = img.naturalWidth; c.height = img.naturalHeight;
            const g = c.getContext("2d");
            g.drawImage(img, 0, 0);
            return [...g.getImageData(0, 0, 1, 1).data];
        }""", base64.b64encode(data).decode())
        assert corner[3] == 0, name
    assert b"<svg" in (out / "icon.svg").read_bytes()
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_copy_png_button(page_for, engine):
    p = page_for(engine, "?png=256")
    readable = engine == "chromium"
    if readable:
        p.context.grant_permissions(["clipboard-read", "clipboard-write"])
    p.click("#copy-png")
    p.wait_for_selector("sl-alert[open]", timeout=5000)
    text = p.locator("sl-alert").last.inner_text()
    if readable:
        assert "복사했습니다" in text
        info = p.evaluate("""async () => {
            const [item] = await navigator.clipboard.read();
            const blob = await item.getType("image/png");
            const bmp = await createImageBitmap(blob);
            const c = document.createElement("canvas");
            c.width = bmp.width; c.height = bmp.height;
            const g = c.getContext("2d");
            g.drawImage(bmp, 0, 0);
            const d = g.getImageData(0, 0, c.width, c.height).data;
            let max = 0;
            for (let i = 3; i < d.length; i += 4) max = Math.max(max, d[i]);
            return [blob.type, bmp.height, d[3], max];
        }""")
        assert info == ["image/png", 256, 0, 255]
    else:
        # WebKit cannot read the clipboard back under Playwright: assert the success notice and no page error.
        assert "복사했습니다" in text
    assert p.console_errors == []


@pytest.mark.parametrize("engine", ENGINES)
def test_space_selects_the_focused_preset(page_for, engine):
    """Shoelace's radio group answers Space by re-selecting the checked button; the editor picks the focused one."""
    p = page_for(engine, "")
    _focus(p, '#weight-preset', '64')
    p.keyboard.press("Space")
    assert p.evaluate("betlab.getState().S") == 64
    _focus(p, '#cut', 'small')
    p.keyboard.press("Space")
    assert p.evaluate("betlab.getState().cut") == "small"
    _focus(p, '#png-preset', '2048')
    p.keyboard.press("Space")
    assert p.evaluate("betlab.getState().png") == 2048
    _focus(p, '#weight-preset', '64')
    p.keyboard.press("ArrowLeft")  # arrow keys still move the choice (Shoelace's own handler)
    assert p.evaluate("betlab.getState().S") == 54


def _focus(p, group, value):
    """Focus a radio button's inner button, where Tab puts the focus (the host itself is not focusable)."""
    p.evaluate("([g, v]) => document.querySelector(`${g} sl-radio-button[value='${v}']`)"
               ".shadowRoot.querySelector('button').focus()", [group, value])
