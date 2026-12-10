import hashlib
import io
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

from betlab_font import export, reference

SVG = "{http://www.w3.org/2000/svg}"
GOLDEN = Path(__file__).resolve().parent / "golden" / "logo-hashes.json"


def _svg(built, *args, **kwargs):
    return export.wordmark_svg(*args, font=built.with_suffix(".ttf"), **kwargs)


def _view_box(svg: str) -> list[float]:
    return [float(v) for v in ET.fromstring(svg).get("viewBox").split()]


def test_svg_is_the_wordmark_box_without_background(built):
    svg = _svg(built, 56, 56)
    root = ET.fromstring(svg)
    x, y, w, h = _view_box(svg)
    assert (x, y, h) == (0, 0, export.FRAME) == (0, 0, 739) and w > 739  # the 730 box + the e, a undershoot (9)
    assert export.UNDER == 2 * reference.O
    assert svg.count("<path") >= 1 and "<rect" not in svg
    assert root.find(f"{SVG}path").get("fill") == "#17181b"


def test_svg_background_rect_comes_first_and_covers_the_view_box(built):
    svg = _svg(built, 56, 56, bg="#101114")
    root = ET.fromstring(svg)
    first = root[0]
    assert first.tag == f"{SVG}rect" and first.get("fill") == "#101114"
    assert (float(first.get("width")), float(first.get("height"))) == tuple(_view_box(svg)[2:])


def test_png_height_is_the_requested_height_and_ink_is_drawn(built):
    svg = _svg(built, 56, 56)
    img = Image.open(io.BytesIO(export.png(svg, 120))).convert("RGBA")
    w, h = _view_box(svg)[2:]
    assert img.height == 120 and abs(img.width - 120 * w / h) <= 1
    alpha = img.getchannel("A")
    assert alpha.getextrema()[0] == 0 and alpha.getextrema()[1] == 255  # transparent ground, solid ink


def test_favicon_is_a_square_of_the_requested_size(built):
    for size in (16, 32):
        img = Image.open(io.BytesIO(export.favicon(size, font=built.with_suffix(".ttf")))).convert("RGBA")
        assert img.size == (size, size)
        assert img.getchannel("A").getextrema()[1] == 255


def test_favicon_svg_has_a_b_path_and_a_dot(built):
    svg = export.favicon_svg(32, font=built.with_suffix(".ttf"))
    assert svg.count("<path") == 1 and len(re.findall(r"<circle", svg)) == 1
    _, _, w, h = _view_box(svg)
    assert w == h


def _alpha(data: bytes):
    return Image.open(io.BytesIO(data)).convert("RGBA").getchannel("A")


def _ink(alpha, box) -> int:
    return int((np.asarray(alpha.crop(box)) > 127).sum())


def test_wordmark_is_upright_and_fills_the_box_vertically(built):
    """The b has a narrow ascender on top and a wide bowl at the bottom; the box is exactly y 0..730."""
    alpha = _alpha(export.png(_svg(built, 56, 56), 200))
    w, h = alpha.size
    b = w // 6  # the b is the first of six glyphs of similar width
    assert _ink(alpha, (0, 0, b, 10)) > 0 and _ink(alpha, (0, h - 10, b, h)) > 0  # touches both box edges
    assert _ink(alpha, (0, 0, b, h // 10)) < _ink(alpha, (0, h - h // 10, b, h))  # stem above, bowl below
    assert _ink(alpha, (0, 0, w, 1)) > 0 and _ink(alpha, (0, h - 1, w, h)) > 0


def test_favicon_dot_sits_bottom_right_on_the_baseline(built):
    alpha = _alpha(export.favicon(32, font=built.with_suffix(".ttf")))
    assert _ink(alpha, (21, 0, 32, 14)) == 0  # nothing top right: the b is on the left
    assert _ink(alpha, (21, 20, 32, 32)) > 0  # the dot, low
    ys = [y for y in range(32) if _ink(alpha, (21, y, 32, y + 1))]
    assert max(ys) >= 32 - 32 * 0.08 - 3  # dot reaches down to the baseline row (b bottom)


def test_corner_cuts_the_wordmark_sharp(built):
    """corner 0 = sharp: the l's top corners are inked; the default (100) keeps them round and equals the logo."""
    sharp, round_ = _svg(built, 56, 56, corner=0), _svg(built, 56, 56)
    assert round_ == _svg(built, 56, 56, corner=100) and sharp != round_
    assert _view_box(sharp) == _view_box(round_)  # spacing does not move
    ink = [_alpha(export.png(svg, 365)) for svg in (sharp, round_)]
    assert _ink(ink[0], (0, 0, ink[0].width, 2)) > _ink(ink[1], (0, 0, ink[1].width, 2))



def test_two_axis_font_still_exports(built, tmp_path):
    """A font without the CRNR and EBAR axes (an instance pinned at their defaults) draws at the default corner
    and e bar; other values fail clearly."""
    import pytest
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    two = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"CRNR": 100, "EBAR": export.LOGO_EBAR})
    assert {a.axisTag for a in two["fvar"].axes} == {"wght", "opsz"}
    path = tmp_path / "two-axis.ttf"
    two.save(path)
    assert export.wordmark_svg(56, 56, font=path) == _svg(built, 56, 56)
    with pytest.raises(ValueError, match="no corner axis"):
        export.wordmark_svg(56, 56, font=path, corner=0)
    with pytest.raises(ValueError, match=r"no e bar axis \(EBAR\), so ebar=6"):
        export.wordmark_svg(56, 56, font=path, ebar=6)


def test_three_axis_font_still_exports(built, tmp_path):
    """A font with CRNR but without EBAR draws at the logo's e bar and refuses others."""
    import pytest
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    three = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"EBAR": export.LOGO_EBAR})
    path = tmp_path / "three-axis.ttf"
    three.save(path)
    assert export.wordmark_svg(56, 56, font=path, corner=0) == _svg(built, 56, 56, corner=0)
    with pytest.raises(ValueError, match="no e bar axis"):
        export.wordmark_svg(56, 56, font=path, ebar=0)


def test_ebar_changes_the_wordmark(built):
    """The default e bar is the logo's (LOGO_EBAR 4); EBAR -10 and 16 move it down and up; the spacing stays.
    The contrast parameter is gone with the CNTR axis."""
    import pytest

    base = _svg(built, 56, 56)
    assert export.LOGO_EBAR == 4 and base == _svg(built, 56, 56, ebar=4)
    low, high = _svg(built, 56, 56, ebar=-10), _svg(built, 56, 56, ebar=16)
    assert len({base, low, high, _svg(built, 56, 56, ebar=0)}) == 4
    assert _view_box(low) == _view_box(high) == _view_box(base)
    with pytest.raises(TypeError):
        _svg(built, 56, 56, contrast=60)


def _svg_ink(d: str):
    """Ink of one SVG path (font units, y down), even-odd over its flattened contours."""
    from fontTools.svgLib.path import parse_path
    from shapely.geometry import Polygon
    from helpers import _FlattenPen

    pen = _FlattenPen(None)
    parse_path(d, pen)
    ink = Polygon()
    for ring in pen.rings:
        ink = ink.symmetric_difference(Polygon(ring).buffer(0))
    return ink


def _lerp(a, b, t):
    return [[(k, tuple(tuple((1 - t) * pa[i] + t * pb[i] for i in range(2)) for pa, pb in zip(xa, xb)))
             for (k, xa), (_, xb) in zip(ca, cb)] for ca, cb in zip(a, b)]


def test_logo_files_stay_the_normal_cut(built):
    """The logo files (S 54, opsz LOGO_FS = 56, EBAR LOGO_EBAR = 4) are the normal-cut outline: every glyph of the
    light SVG within 0.6 font units (Hausdorff) of the opsz_h None contours at ebar 4, interpolated to S 54 the way
    the font does: from the S 48 and S 64 masters, the e from its own sources at S 48 and S 56 (build.E_WEIGHTS; the
    glyf table rounds the sources' points and the instance's to whole units). Larger font-sizes clamp to the same
    file."""
    from shapely import affinity

    from betlab_font import build, contours, reference

    assert export.LOGO_FS == export.OPSZ_RANGE[1] == reference.NORMAL_FS == 56
    svg = _svg(built, export.LOGO_S, export.LOGO_FS)
    assert svg == _svg(built, export.LOGO_S, 200)
    paths = [p.get("d") for p in ET.fromstring(svg).iter(f"{SVG}path")]
    E = export.LOGO_EBAR
    lo, hi = reference.sidebearings(48), reference.sidebearings(64)
    x = 0
    weights = sorted(build.WEIGHTS)
    for ch, d in zip("betlab", paths):
        t = (export.LOGO_S - 48) / (64 - 48)
        lsb, advance = ((1 - t) * lo[ch][i] + t * hi[ch][i] for i in (0, 1))  # spacing does not depend on S
        ws = sorted(build.E_WEIGHTS) if ch == "e" else weights
        w0 = max(w for w in ws if w <= export.LOGO_S)
        w1 = min(w for w in ws if w > export.LOGO_S)
        truth = contours.to_polygon(_lerp(contours.glyph_contours(ch, w0, None, 1.0, E),
                                          contours.glyph_contours(ch, w1, None, 1.0, E),
                                          (export.LOGO_S - w0) / (w1 - w0)))
        truth = affinity.affine_transform(truth, [2, 0, 0, -2, 2 * (x + lsb), 730])
        assert _svg_ink(d).boundary.hausdorff_distance(truth.boundary) <= 0.6, ch
        x += advance


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_logo_files_match_the_golden_hashes(built, tmp_path):
    """The six logo files against tests/golden/logo-hashes.json, made from the committed font rules. SVGs by their
    bytes; PNGs by the bytes of the SVG they rasterise plus their pixel size (Chromium's anti-aliasing may differ
    between machines, the SVG it draws may not). A change to the logos must update the golden file on purpose:
    BETLAB_UPDATE_GOLDEN=1 uv run pytest tests/test_export.py -k golden"""
    import pytest

    ttf = built.with_suffix(".ttf")
    written = {p.name: p for p in export.export_logos(tmp_path, font=ttf)}
    sources = {f"betlab-wordmark-{name}.png": export.wordmark_svg(export.LOGO_S, export.LOGO_FS, fg, font=ttf)
               for name, fg in (("light", export.FG_LIGHT_BG), ("dark", export.FG_DARK_BG))}
    sources |= {f"favicon-{n}.png": export.favicon_svg(n, font=ttf) for n in export.FAVICON_SIZES}
    got = {}
    for name, path in sorted(written.items()):
        data = path.read_bytes()
        if name.endswith(".svg"):
            got[name] = {"sha256": _sha(data)}
        else:
            got[name] = {"source_sha256": _sha(sources[name].encode()), "size": list(Image.open(io.BytesIO(data)).size)}
    assert len(got) == 6
    if os.environ.get("BETLAB_UPDATE_GOLDEN"):
        GOLDEN.parent.mkdir(exist_ok=True)
        kept = json.loads(GOLDEN.read_text()).get("glyph_paths", {}) if GOLDEN.exists() else {}
        GOLDEN.write_text(json.dumps({"update": "BETLAB_UPDATE_GOLDEN=1 uv run pytest tests/test_export.py -k golden",
                                      "files": got, "glyph_paths": kept}, indent=2) + "\n")
        pytest.skip("golden logo hashes rewritten")
    assert got == json.loads(GOLDEN.read_text())["files"]


def test_logo_b_t_l_a_paths_are_unchanged(built):
    """b, t, l and a in the light logo SVG keep their exact path data (golden "glyph_paths"): the first b and l from
    the five-letter font (commit 1668a18, before the e change of 2026-12-05); t, a and the last b since the owner
    decisions of 2026-12-10 (the t bar T = 0.92 H; the a's bowl on the baseline, radius (X + O) / 2, A2, which makes
    the a O narrower and moves the last b O left), which changed only them and the e."""
    golden = json.loads(GOLDEN.read_text())["glyph_paths"]
    paths = [p.get("d") for p in ET.fromstring(_svg(built, export.LOGO_S, export.LOGO_FS)).iter(f"{SVG}path")]
    assert len(paths) == 6
    for i, ch in enumerate("betlab"):  # both b's: the first and the last
        if ch != "e":
            assert _sha(paths[i].encode()) == golden[f"b{i}" if ch == "b" else ch], (i, ch)
