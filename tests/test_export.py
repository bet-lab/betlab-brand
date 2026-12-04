import io
import re
import xml.etree.ElementTree as ET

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
