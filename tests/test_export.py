import io
import re
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from betlab_font import export

SVG = "{http://www.w3.org/2000/svg}"


def _svg(built, *args, **kwargs):
    return export.wordmark_svg(*args, font=built.with_suffix(".ttf"), **kwargs)


def _view_box(svg: str) -> list[float]:
    return [float(v) for v in ET.fromstring(svg).get("viewBox").split()]


def test_svg_is_the_wordmark_box_without_background(built):
    svg = _svg(built, 56, 33)
    root = ET.fromstring(svg)
    x, y, w, h = _view_box(svg)
    assert (x, y, h) == (0, 0, 730) and w > 730
    assert svg.count("<path") >= 1 and "<rect" not in svg
    assert root.find(f"{SVG}path").get("fill") == "#17181b"


def test_svg_background_rect_comes_first_and_covers_the_view_box(built):
    svg = _svg(built, 56, 33, bg="#101114")
    root = ET.fromstring(svg)
    first = root[0]
    assert first.tag == f"{SVG}rect" and first.get("fill") == "#101114"
    assert (float(first.get("width")), float(first.get("height"))) == tuple(_view_box(svg)[2:])


def test_png_height_is_the_requested_height_and_ink_is_drawn(built):
    svg = _svg(built, 56, 33)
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
    alpha = _alpha(export.png(_svg(built, 56, 33), 200))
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
    sharp, round_ = _svg(built, 56, 33, corner=0), _svg(built, 56, 33)
    assert round_ == _svg(built, 56, 33, corner=100) and sharp != round_
    assert _view_box(sharp) == _view_box(round_)  # spacing does not move
    ink = [_alpha(export.png(svg, 365)) for svg in (sharp, round_)]
    assert _ink(ink[0], (0, 0, ink[0].width, 2)) > _ink(ink[1], (0, 0, ink[1].width, 2))



def test_two_axis_font_still_exports(built, tmp_path):
    """A font without the CRNR axis (the older wght/opsz build) draws at the default corner; other corners fail clearly."""
    import pytest
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    two = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"CRNR": 100, "CNTR": 100, "EBAR": 0})
    assert {a.axisTag for a in two["fvar"].axes} == {"wght", "opsz"}
    path = tmp_path / "two-axis.ttf"
    two.save(path)
    assert export.wordmark_svg(56, 33, font=path) == _svg(built, 56, 33)
    with pytest.raises(ValueError, match="no corner axis"):
        export.wordmark_svg(56, 33, font=path, corner=0)
    with pytest.raises(ValueError, match="no contrast axis"):
        export.wordmark_svg(56, 33, font=path, contrast=60)
    with pytest.raises(ValueError, match="no e bar axis"):
        export.wordmark_svg(56, 33, font=path, ebar=6)


def test_three_axis_font_still_exports(built, tmp_path):
    """A font with CRNR but without CNTR and EBAR (the build before them) draws at their defaults and refuses others."""
    import pytest
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    three = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"CNTR": 100, "EBAR": 0})
    path = tmp_path / "three-axis.ttf"
    three.save(path)
    assert export.wordmark_svg(56, 33, font=path, corner=0) == _svg(built, 56, 33, corner=0)
    with pytest.raises(ValueError, match=r"no contrast axis \(CNTR\), so contrast=70"):
        export.wordmark_svg(56, 33, font=path, contrast=70)
    with pytest.raises(ValueError, match="no e bar axis"):
        export.wordmark_svg(56, 33, font=path, ebar=3)


def test_contrast_and_ebar_change_the_wordmark(built):
    """The defaults are the logo; CNTR 60 thins the e and t, EBAR moves the e bar; the spacing stays."""
    base = _svg(built, 56, 33)
    assert base == _svg(built, 56, 33, contrast=100, ebar=0)
    light, raised = _svg(built, 56, 33, contrast=60), _svg(built, 56, 33, ebar=6)
    assert light != base and raised != base and light != raised
    assert _view_box(light) == _view_box(raised) == _view_box(base)
    ink = [int((np.asarray(_alpha(export.png(svg, 365))) > 127).sum()) for svg in (base, light)]
    assert ink[1] < ink[0]  # thinner horizontals, less ink
