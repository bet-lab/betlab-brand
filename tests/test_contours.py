import pytest

from betlab_font import contours, raster, reference

# The font masters: weights S x optical sizes (None = large, 24 px, 0.73 * 16 px).
LOC = [(S, op) for S in (32, 64, 80) for op in (None, 24, 0.73 * 16)]
IOU_LOC = LOC + [(48, None), (56, None), (32, 16), (64, 16), (80, 16)]


@pytest.mark.parametrize("ch", ["b", "l", "t"])
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_matches_reference(ch, S, op):
    assert raster.iou(contours.glyph_contours(ch, S, op), reference.glyph(ch, S, op)) >= 0.995


@pytest.mark.parametrize("ch", ["b", "l", "t"])
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_corners_match_reference_closely(ch, S, op):
    """Tighter than the IoU bar: at S = 80 a b drawn without its two fillets still has IoU 0.998,
    but its outline differs from the oracle by 0.21 % of the ink area (0.11 % at S = 32; ours: <= 0.05 %)."""
    ref = reference.glyph(ch, S, op)
    assert contours.to_polygon(contours.glyph_contours(ch, S, op)).symmetric_difference(ref).area <= 1e-3 * ref.area


@pytest.mark.parametrize("ch", ["b", "l", "t"])
def test_same_structure_at_every_master(ch):
    assert len({contours.signature(contours.glyph_contours(ch, S, op)) for S, op in LOC}) == 1


@pytest.mark.parametrize("ch,expected", [("b", [1, -1]), ("l", [1]), ("t", [1])])
@pytest.mark.parametrize("S,op", LOC)
def test_outer_ccw_holes_cw(ch, expected, S, op):
    """PostScript/UFO orientation in y-up coordinates: outer contours counter-clockwise, counters clockwise."""
    signs = [1 if contours.signed_area(c) > 0 else -1 for c in contours.glyph_contours(ch, S, op)]
    assert signs == expected


def test_quarter_arc_handles():
    (kind, (c1, c2, p)), = contours.Pen((10.0, 0.0)).arc((0.0, 0.0), 10.0, 0.0, 90.0).segments
    assert kind == "curve" and p == pytest.approx((0, 10))
    assert c1 == pytest.approx((10, 5.523), abs=1e-3) and c2 == pytest.approx((5.523, 10), abs=1e-3)


def test_corner_fillet_is_tangent_quarter_circle():
    pen = contours.Pen((0.0, 0.0)).round_corner((10.0, 0.0), (10.0, 10.0), 2.0)
    (k1, (q,)), (k2, (c1, c2, p)) = pen.segments
    assert (k1, k2) == ("line", "curve")
    assert q == pytest.approx((8, 0)) and p == pytest.approx((10, 2))
    assert c1 == pytest.approx((8 + 2 * 0.5523, 0), abs=1e-3) and c2 == pytest.approx((10, 2 - 2 * 0.5523), abs=1e-3)
