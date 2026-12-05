import math

import pytest
from shapely.geometry import Point, Polygon

from betlab_font import build, contours, raster, reference

# The font masters: weights S x optical sizes (opsz_h None = large, 24, 16 and 0.73 * 16 px).
LOC = [(S, op) for S in build.WEIGHTS for _, op in build.OPSZ_MASTERS]
IOU_LOC = LOC + [(56, None), (40, 16), (72, 16)]
GLYPHS = ["b", "e", "t", "l", "a"]
ROUNDS = [0.0, 0.5, 1.0]  # corner rounding: the CRNR 0, 50 and 100 masters
SMALL_ROUNDS = [0.07, 0.25]  # between masters, where the small-radius approximation shows


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_matches_reference(ch, S, op, r):
    assert raster.iou(contours.glyph_contours(ch, S, op, r), reference.glyph(ch, S, op, r)) >= 0.995


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_corners_match_reference_closely(ch, S, op, r):
    """Tighter than the IoU bar: at S = 80 a b drawn without its two fillets still has IoU 0.998,
    but its outline differs from the oracle by 0.21 % of the ink area (0.11 % at S = 32; ours: <= 0.06 %)."""
    ref = reference.glyph(ch, S, op, r)
    assert contours.to_polygon(contours.glyph_contours(ch, S, op, r)).symmetric_difference(ref).area <= 1e-3 * ref.area


@pytest.mark.parametrize("r", ROUNDS + SMALL_ROUNDS)
@pytest.mark.parametrize("ch", GLYPHS)
@pytest.mark.parametrize("S,op", IOU_LOC)
def test_outline_follows_reference(ch, S, op, r):
    """Every point of either outline within 0.5 drawing units (1 font unit) of the other. The area test
    misses a single wrong fillet: the deep-slot e at (80, 0.73 * 16) drawn with a sharp step corner
    instead of its fillet is off by only 0.05 % of the ink, but by 3.1 units here (ours: <= 0.15)."""
    ours = contours.to_polygon(contours.glyph_contours(ch, S, op, r)).boundary
    assert ours.hausdorff_distance(reference.glyph(ch, S, op, r).boundary) <= 0.5


@pytest.mark.parametrize("ch", GLYPHS)
def test_same_structure_at_every_master(ch):
    """One point structure for every weight, size and corner rounding, so all 48 masters interpolate."""
    assert len({contours.signature(contours.glyph_contours(ch, S, op, r)) for S, op in LOC for r in ROUNDS}) == 1


def test_round_one_is_todays_outline():
    """round = 1 is the default and reproduces the corner radius of the original formula exactly."""
    for S, op in LOC:
        p = reference.params(S, op, 1.0)
        assert p == reference.params(S, op)
        assert p["corner"] == min(0.2 * S, 0.45 * (p["bar"][1] - p["bar"][0]), 0.45 * p["slot"] + 6)
        assert reference.params(S, op, 0.0)["corner"] == 0


@pytest.mark.parametrize("S,op", [(32, None), (80, 0.73 * 16)])
def test_sharp_corners_have_no_fillet(S, op):
    """At round 0 the l is its plain box and every fillet is a zero-length curve at its corner."""
    l = contours.to_polygon(contours.glyph_contours("l", S, op, 0.0))
    w = reference.params(S, op)["lw"]
    assert l.symmetric_difference(Polygon([(0, 0), (w, 0), (w, 365), (0, 365)])).area < 1e-9
    for ch in GLYPHS:
        for contour in contours.glyph_contours(ch, S, op, 0.0):
            cur = contour[-1][1][-1]
            for kind, pts in contour:
                if kind == "curve" and math.dist(cur, pts[-1]) < 1e-9:
                    assert all(math.dist(cur, q) < 1e-9 for q in pts), (ch, pts)
                cur = pts[-1]


def test_deep_slot_step_is_a_straight_segment_when_sharp():
    """At (80, 0.73 * 16) and round 0 the curve after the slot bottom is the sharp step: it runs straight up
    x = 137 from the slot bottom to the counter's bottom, its handles on that segment."""
    outer = contours.glyph_contours("e", 80, 0.73 * 16, 0.0)[0]
    i = next(i for i, (kind, pts) in enumerate(outer) if kind == "line" and pts[0][0] == 137)
    kind, (c1, c2, end) = outer[i + 1]
    p = reference.full_params(80, 0.73 * 16)
    assert kind == "curve" and end == pytest.approx((137, p["e_tb"]))
    lo, hi = outer[i][1][0][1], end[1]
    assert all(q[0] == pytest.approx(137) and lo - 1e-9 <= q[1] <= hi + 1e-9 for q in (c1, c2))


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


# e bar height (EBAR): the axis ends, the font default, the original bar and the e-only sources between.
EBARS = [build.EBAR_RANGE[0], build.EBAR_RANGE[1], build.EBAR_DEFAULT, 0, *build.EBAR_SOURCES, 7]
# The e sources sit at every E_WEIGHTS x OPSZ_MASTERS location, not only at the full masters.
E_LOC = [(S, op) for S in build.E_WEIGHTS for _, op in build.OPSZ_MASTERS]


def _deep(S, op, e):
    """The e's slot bottom lies below its counter bottom (contours._e's deep case)."""
    p = reference.full_params(S, op, 1.0, e)
    return p["Rr"] - p["bar"][1] - p["slot"] < p["e_tb"]


def test_deep_slot_case_is_covered_at_every_opsz_master():
    """With the 0.36 S slot the deep case reaches the normal cut (S 80, EBAR -10) as well as the small cuts, so
    the structure and outline tests below run through it at every opsz master."""
    for _, op in build.OPSZ_MASTERS:
        deep = {(S, e) for S, o in E_LOC if o == op for e in EBARS if _deep(S, o, e)}
        assert (80, -10) in deep, op
        assert any(not _deep(S, o, e) for S, o in E_LOC if o == op for e in EBARS)


@pytest.mark.parametrize("ch", GLYPHS)
def test_same_structure_at_every_ebar(ch):
    """Including the light weights where a raised bar's underside passes above the counter centre (S 32 at
    EBAR 16): the lower counter arc then runs through the counter's left extreme, with the same segments."""
    sigs = {contours.signature(contours.glyph_contours(ch, S, op, r, e))
            for S, op in E_LOC for r in ROUNDS for e in EBARS}
    assert len(sigs) == 1


@pytest.mark.parametrize("e", sorted(set(EBARS)))
@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("S,op", E_LOC)
def test_ebar_follows_reference(S, op, r, e):
    """The e with its bar moved: area difference <= 0.1 % and Hausdorff <= 0.5. (No raster IoU: at S 48 with
    the bar at EBAR -6 or 7 the bar edges fall on the sample rows and flip whole rows, 0.9945 for an outline
    within a few hundredths of a unit.)"""
    ours = contours.to_polygon(contours.glyph_contours("e", S, op, r, e))
    ref = reference.glyph("e", S, op, r, e)
    assert ours.symmetric_difference(ref).area <= 1e-3 * ref.area
    assert ours.boundary.hausdorff_distance(ref.boundary) <= 0.5


@pytest.mark.parametrize("ch", ["b", "t", "l", "a"])
def test_ebar_leaves_b_t_l_a_alone(ch):
    """Only the e carries the bar height, so the font's EBAR sources hold just the e."""
    for S, op in LOC:
        for r in ROUNDS:
            base = contours.glyph_contours(ch, S, op, r)
            assert all(contours.glyph_contours(ch, S, op, r, e) == base for e in EBARS)
