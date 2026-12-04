import math

import pytest
from shapely.geometry import Point, Polygon

from betlab_font import contours, raster, reference

# The font masters: weights S x optical sizes (None = large, 24 px, 0.73 * 16 px).
LOC = [(S, op) for S in (32, 64, 80) for op in (None, 24, 0.73 * 16)]
IOU_LOC = LOC + [(48, None), (56, None), (32, 16), (64, 16), (80, 16)]
GLYPHS = ["b", "e", "t", "l", "a"]


@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_matches_reference(ch, S, op):
    assert raster.iou(contours.glyph_contours(ch, S, op), reference.glyph(ch, S, op)) >= 0.995


@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_corners_match_reference_closely(ch, S, op):
    """Tighter than the IoU bar: at S = 80 a b drawn without its two fillets still has IoU 0.998,
    but its outline differs from the oracle by 0.21 % of the ink area (0.11 % at S = 32; ours: <= 0.05 %)."""
    ref = reference.glyph(ch, S, op)
    assert contours.to_polygon(contours.glyph_contours(ch, S, op)).symmetric_difference(ref).area <= 1e-3 * ref.area


@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_outline_follows_reference(ch, S, op):
    """Every point of either outline within 0.5 drawing units (1 font unit) of the other. The area test
    misses a single wrong fillet: the deep-slot e at (80, 0.73 * 16) drawn with a sharp step corner
    instead of its fillet is off by only 0.05 % of the ink, but by 3.1 units here (ours: <= 0.15)."""
    ours = contours.to_polygon(contours.glyph_contours(ch, S, op)).boundary
    assert ours.hausdorff_distance(reference.glyph(ch, S, op).boundary) <= 0.5


@pytest.mark.parametrize("ch", GLYPHS)
def test_same_structure_at_every_master(ch):
    assert len({contours.signature(contours.glyph_contours(ch, S, op)) for S, op in LOC}) == 1


@pytest.mark.parametrize("ch,expected", [("b", [1, -1]), ("e", [1, -1]), ("t", [1]), ("l", [1]), ("a", [1, -1])])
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


@pytest.mark.parametrize("S,op", [(64, None), (64, 16), (80, None)])
def test_e_slot_open(S, op):  # 틈이 열려 있어야 e가 o로 닫혀 보이지 않는다
    g = contours.to_polygon(contours.glyph_contours("e", S, op))
    p = reference.params(S, op)  # bar는 그림 좌표(아래로 +)의 원 중심 기준 오프셋
    y_mid = 137 - p["bar"][1] - p["slot"] / 2   # y 위로: 가로줄 아랫변 바로 아래 틈의 가운데
    assert not g.contains(Point(137 + 0.9 * 137, y_mid))


def test_deep_slot_master_is_tested():
    """At (80, 0.73 * 16) the slot bottom lies below the e counter's bottom, so the oracle has a short
    vertical step at x = 137 and a fillet through its corner. The master list must keep exercising it."""
    p = reference.params(80, 0.73 * 16)
    slot_bottom = 137 - p["bar"][1] - p["slot"]
    counter_bottom = p["e_tb"]  # 137 - ry with ry = 137 - e_tb
    assert slot_bottom < counter_bottom and (80, 0.73 * 16) in LOC


def test_notdef_is_a_hollow_box_on_the_baseline():
    box = contours.notdef()
    assert [1 if contours.signed_area(c) > 0 else -1 for c in box] == [1, -1]
    assert contours.signature(box) == (("line",) * 4, ("line",) * 4)
    g = contours.to_polygon(box)
    x0, y0, x1, y1 = g.bounds
    assert (x0, y0, y1) == (0, 0, 265) and x1 > 0
    assert len(g.interiors) == 1


def test_space_advance():
    assert contours.ADVANCE_SPACE == 132.5


def test_arc_piece_count_can_be_fixed():
    segs = contours.Pen((10.0, 0.0)).arc((0.0, 0.0), 10.0, 0.0, 60.0, pieces=2).segments
    assert [k for k, _ in segs] == ["curve", "curve"]
    assert segs[0][1][2] == pytest.approx((10 * math.cos(math.radians(30)), 10 * math.sin(math.radians(30))))
    assert segs[1][1][2] == pytest.approx((5, 10 * math.sin(math.radians(60))))


def test_elliptical_quarter_arc_handles():
    (kind, (c1, c2, p)), = contours.Pen((10.0, 0.0)).arc((0.0, 0.0), 10.0, 0.0, 90.0, ry=4.0).segments
    assert kind == "curve" and p == pytest.approx((0, 4))
    assert c1 == pytest.approx((10, 4 * 0.5523), abs=1e-3) and c2 == pytest.approx((5.523, 4), abs=1e-3)


def test_arc_to_rejects_a_half_turn():
    with pytest.raises(ValueError):
        contours.Pen((10.0, 0.0)).arc_to((-10.0, 0.0), (0.0, 0.0))


def test_corner_fillet_at_a_60_degree_turn():
    """Turn 60 degrees left at (10, 0): tangent points r tan(30) from the corner, arc of radius r."""
    r = 3.0
    d = (math.cos(math.radians(60)), math.sin(math.radians(60)))
    pen = contours.Pen((0.0, 0.0)).round_corner((10.0, 0.0), (10 + 10 * d[0], 10 * d[1]), r)
    (k1, (q,)), (k2, (c1, c2, p)) = pen.segments
    t = r * math.tan(math.radians(30))
    assert (k1, k2) == ("line", "curve")
    assert q == pytest.approx((10 - t, 0)) and p == pytest.approx((10 + t * d[0], t * d[1]))
    center = (10 - t, r)
    mid = contours._cubic(q, c1, c2, p, 2)[0]
    assert math.dist(mid, center) == pytest.approx(r, rel=1e-3)
    # tangent continuity: the handles leave along the incoming edge and arrive along the outgoing edge
    assert c1[1] == pytest.approx(0) and (p[0] - c2[0]) * d[1] == pytest.approx((p[1] - c2[1]) * d[0])


def test_corner_fillet_that_does_not_fit_fails():
    with pytest.raises(ValueError):
        contours.Pen((0.0, 0.0)).round_corner((1.0, 0.0), (1.0, 10.0), 2.0)
    with pytest.raises(ValueError):
        contours.Pen((0.0, 0.0)).round_corner((10.0, 0.0), (10.0, 1.0), 2.0)


def test_iou_of_two_empty_shapes():
    assert raster.iou(Polygon(), Polygon()) == 1.0
