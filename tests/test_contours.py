import math

import pytest
from shapely.geometry import Point, Polygon

from betlab_font import build, contours, raster, reference

# The font masters: weights S x optical sizes (opsz_h None = large, 24, 16 and 0.73 * 16 px).
LOC = [(S, op) for S in build.WEIGHTS for _, op in build.OPSZ_MASTERS]
IOU_LOC = LOC + [(56, None), (40, 16), (72, 16)]
GLYPHS = list(reference.LETTERS)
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
    misses a single wrong fillet: a b drawn with one sharp corner at S 80 is off by a fraction of a percent of the
    ink, but by several units here."""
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


HOLES = {"a": 1, "b": 1, "d": 1, "e": 1, "g": 1, "o": 1, "p": 1, "q": 1}  # letters with a closed counter
TWO_PARTS = {"i", "j"}  # stem and dot


@pytest.mark.parametrize("ch,expected", [(ch, [1, 1] if ch in TWO_PARTS else [1] + [-1] * HOLES.get(ch, 0))
                                         for ch in GLYPHS])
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


@pytest.mark.parametrize("S,op", [(64, None), (64, 16), (80, None), (80, 0.73 * 16)])
def test_e_gap_open(S, op):  # 틈이 열려 있어야 e가 o로 닫혀 보이지 않는다
    """White between the bar's underside and the curled end, ink along the stroke up to the end."""
    g = contours.to_polygon(contours.glyph_contours("e", S, op))
    q = reference.e_curl(S, op)
    (ex, ey), T, phi = q["end"], q["T"], q["phi"]
    inner_top = ey + T / 2 * math.cos(phi)  # the end's highest point (its inner corner)
    assert not g.contains(Point(ex - T / 2 * math.sin(phi), (inner_top + q["y_bot"]) / 2))
    for t in (0.1, 0.5, 0.95):  # the stroke's centreline, from the ring's bottom to just before the end
        assert g.contains(Point(137 + q["rho"] * math.sin(t * phi),
                                T / 2 + q["rho"] * (1 - math.cos(t * phi)) - reference.O))  # the e drawn O lower


@pytest.mark.parametrize("S", [32, 54, 80])
@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("ebar", [-10, 4, 16])
def test_e_end_is_cut_square_to_the_stroke(S, r, ebar):
    """The curl ends in a straight cut along the radius of its centreline circle (square to the stroke), from the
    outer corner on x = 2 Rr (274) towards the inner one; with sharp corners the cut runs the stroke's whole thickness,
    with fillets the straight part between them (each corner's fillet r * corner)."""
    p = reference.full_params(S, None, r, ebar)
    q = reference.e_curl(S, None, ebar)
    (ex, ey), T, phi, c = q["end"], q["T"], q["phi"], p["corner"]
    u = (math.sin(phi), -math.cos(phi))  # outward along the radius at the end
    outer, cur, cuts = contours.glyph_contours("e", S, None, r, ebar)[0], None, []
    cur = outer[-1][1][-1]
    for kind, pts in outer:
        if kind == "line" and cur[0] > 140 and pts[0][1] < q["y_bot"] - 1:
            cuts.append((cur, pts[0]))
        cur = pts[-1]
    (a, b), = cuts
    d = (b[0] - a[0], b[1] - a[1])
    assert d[0] * u[1] - d[1] * u[0] == pytest.approx(0, abs=1e-9)  # along the radius
    ro, ri = q["rho"] + T / 2, q["rho"] - T / 2  # each fillet's centre: c off the cut, c inside/outside its circle
    assert math.hypot(*d) == pytest.approx(math.sqrt((ro - c) ** 2 - c * c) - math.sqrt((ri + c) ** 2 - c * c))
    assert (d[0] * u[0] + d[1] * u[1]) < 0  # from the outer corner inwards
    if c == 0:
        assert a == pytest.approx((ex + T / 2 * u[0], ey + T / 2 * u[1])) and a[0] == pytest.approx(274)
        assert b == pytest.approx((ex - T / 2 * u[0], ey - T / 2 * u[1]))
        poly = contours.to_polygon(contours.glyph_contours("e", S, None, r, ebar))
        assert max(x for x, _ in poly.exterior.coords) == pytest.approx(274)


@pytest.mark.parametrize("S,op", [(32, None), (54, None), (80, None), (54, 0.73 * 16), (80, 0.73 * 16)])
@pytest.mark.parametrize("r", ROUNDS)
def test_e_end_cut_switch(monkeypatch, S, op, r):
    """reference.E_END_CUT is the one place that picks the e's end cut. "vertical" (the figures and punctuation rule
    for a stroke lying flatter than 45 degrees, against the owner's "square") cuts the end on x = 2 Rr with its inner
    corner the gap below the bar, flattening the curl (S 54: centreline radius 284.7 against 211.9); the oracle and
    the font outline follow it together, with the same point structure as "square"."""
    square = contours.signature(contours.glyph_contours("e", S, op, r, 4.0))
    monkeypatch.setattr(reference, "E_END_CUT", "vertical")
    q = reference.e_curl(S, op, 4.0)
    ref = reference.glyph("e", S, op, r, 4.0)
    ours = contours.glyph_contours("e", S, op, r, 4.0)
    assert contours.signature(ours) == square
    assert contours.to_polygon(ours).boundary.hausdorff_distance(ref.boundary) <= 0.5
    assert ref.bounds[2] == pytest.approx(274) and reference.e_gap_white(S, op, 4.0) == pytest.approx(q["gap"])
    if S == 54 and op is None:
        assert q["rho"] == pytest.approx(284.7, abs=0.05)
    if r == 0:  # the cut: a vertical line on x = 2 Rr across the stroke, its top the gap below the bar
        poly = contours.to_polygon(ours)
        right = [(x, y) for x, y in poly.exterior.coords if x > 274 - 1e-6]
        assert min(y for _, y in right) == pytest.approx(q["centre"][1] - math.sqrt((q["rho"] + q["T"] / 2) ** 2 - 137 ** 2))
        assert max(y for _, y in right if y < q["y_bot"]) == pytest.approx(q["y_bot"] - q["gap"])
    monkeypatch.setattr(reference, "E_END_CUT", "slanted")
    with pytest.raises(ValueError):
        reference.e_curl(S, op, 4.0)


def test_e_follows_the_letter_gap_below_h18():
    """The e's gap is the letter gap G: the same e at h 24 as in the normal cut; at the small masters (G > 26) only
    the curl moves, to the gap min(G, max(2/3 of the lower counter, min(1 px, 0.995 of it)))."""
    for S in build.WEIGHTS:
        assert contours.glyph_contours("e", S, 24, 1.0, 4.0) == contours.glyph_contours("e", S, None, 1.0, 4.0)
        for op in (0.73 * 16, 16):
            q, G = reference.e_curl(S, op, 4.0), reference.params(S, op)["G"]
            floor = min(365 / op, reference.E_GAP_MAX * q["counter"])
            assert G > 26 and q["gap"] == pytest.approx(min(G, max(2 / 3 * q["counter"], floor)))
            assert contours.glyph_contours("e", S, op, 1.0, 4.0) != contours.glyph_contours("e", S, None, 1.0, 4.0)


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


# Overshoot both ways (owner decision 2026-12-10, review option B): a round stroke that passes the x-height or the
# figure line by O (4.5 drawing units, 9 font units) passes the baseline by O as well; straight ends, stems and bars
# stay on the lines. The same O at every weight, optical size and corner master. The a's and g's bowl, which ends in a
# straight bottom on the baseline, passes only the x-height (A2, 2026-12-10).
O = reference.O
ROUND_LETTERS = {"o": (-O, reference.X + O), "c": (-O, reference.X + O), "e": (-O, reference.X + O),
                 "a": (0.0, reference.X + O)}


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("S,op", LOC)
def test_round_letters_overshoot_both_ways_at_every_master(S, op, r):
    assert O == pytest.approx(4.5)
    for ch, (lo, hi) in ROUND_LETTERS.items():
        _, y0, _, y1 = contours.to_polygon(contours.glyph_contours(ch, S, op, r, 4.0)).bounds
        assert (y0, y1) == pytest.approx((lo, hi), abs=1e-6), ch
    # the g: its bowl (the a's) stands on the baseline above the foot, and rises O over the x-height
    g = contours.to_polygon(contours.glyph_contours("g", S, op, r))
    assert g.bounds[3] == pytest.approx(reference.X + O, abs=1e-6)
    Ra = (reference.X + O) / 2
    bowl = g.intersection(Polygon([(0, -O - 2), (Ra, -O - 2), (Ra, 100), (0, 100)]))
    assert bowl.bounds[1] == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("S,op", LOC)
def test_a_and_g_bowls_stand_on_the_baseline(S, op, r):
    """A2 (owner decision 2026-12-10, "바닥 0, 꼭대기 +9"): the a's and g's bowl is a circle of radius (X + O) / 2
    standing on the baseline, so it rises O over the x-height like the o and runs level into the straight bottom: no
    step where they meet (with the bowl lowered O like the o's there was one, about 35 drawing units (70 font units)
    wide and 9 font units deep). The counter keeps the stroke S all round: its circle (radius Ra - S, the same
    centre) runs level into its straight bottom S over the baseline."""
    from shapely.geometry import LineString
    Ra = (reference.X + O) / 2
    assert reference.a_bowl(reference.full_params(S, op, r)) == pytest.approx(Ra)
    for ch in "ag":
        g = contours.to_polygon(contours.glyph_contours(ch, S, op, r))
        assert g.bounds[1] == pytest.approx(0 if ch == "a" else -reference.D, abs=1e-6), ch
        assert (g.bounds[0], g.bounds[2], g.bounds[3]) == pytest.approx((0, 2 * Ra, reference.X + O), abs=1e-6), ch
        # the round part (left of the bowl's lowest point, below its centre) is the circle, outer and counter
        for ring, rad in ((g.exterior, Ra), (g.interiors[0], Ra - S)):
            pts = [q for q in ring.coords if q[0] < Ra - 1e-9 and 0 <= q[1] < Ra]  # (the g's foot is below)
            assert pts and max(abs(math.dist(q, (Ra, Ra)) - rad) for q in pts) < 0.05, ch
        # level: the outline runs along the baseline from the bowl's lowest point on (and the counter S above it)
        assert g.exterior.buffer(1e-6).contains(LineString([(Ra, 0), (Ra + 20, 0)])), ch
        assert g.interiors[0].buffer(1e-6).contains(LineString([(Ra, S), (Ra + 2, S)])), ch
        assert g.intersection(Polygon([(-1, -1e-3), (Ra + 20, -1e-3), (Ra + 20, -O - 1), (-1, -O - 1)])).is_empty, ch


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("op", [op for _, op in build.OPSZ_MASTERS])
def test_overshoot_at_the_sparse_sources(op, r):
    """The c-only sources (build.C_WEIGHTS, emitted at the default EBAR) and the e at every EBAR source keep the
    same O."""
    for S in build.C_WEIGHTS:
        _, y0, _, y1 = contours.to_polygon(contours.glyph_contours("c", S, op, r, build.EBAR_DEFAULT)).bounds
        assert (y0, y1) == pytest.approx((-O, reference.X + O), abs=1e-6), S
    for S in build.E_WEIGHTS:
        for ebar in build.EBAR_SOURCES:
            _, y0, _, y1 = contours.to_polygon(contours.glyph_contours("e", S, op, r, ebar)).bounds
            assert (y0, y1) == pytest.approx((-O, reference.X + O), abs=1e-6), (S, ebar)


@pytest.mark.parametrize("r", ROUNDS)
@pytest.mark.parametrize("S,op", LOC)
def test_straight_ends_stay_on_the_baseline(S, op, r):
    """The a's stem foot and the letters without a round bottom (b d n u l t ...) end on the baseline."""
    Ra = (reference.X + O) / 2
    a = contours.to_polygon(contours.glyph_contours("a", S, op, r))
    foot = a.intersection(Polygon([(2 * Ra - S / 2, -10), (2 * Ra, -10), (2 * Ra, 10), (2 * Ra - S / 2, 10)]))
    assert foot.bounds[1] == pytest.approx(0, abs=1e-6)
    for ch in "abdhiklmnrtuvwxz":
        assert contours.to_polygon(contours.glyph_contours(ch, S, op, r)).bounds[1] == pytest.approx(0, abs=1e-6), ch


@pytest.mark.parametrize("S", build.WEIGHTS)
@pytest.mark.parametrize("r", ROUNDS)
def test_t_and_f_bars_are_t_thick(S, r):
    """The t and f bars are T = e_tb (0.92 H) thick like the other horizontals (2026-12-10; before 65/64 H). The t keeps
    its bar's top edge (215 = 365 - 150), the f the edge that was its top before (150 + 65/64 H)."""
    p = reference.full_params(S, None, r)
    T, H = p["e_tb"], reference._hthick(S)
    assert T == pytest.approx(59 / 64 * H)
    for ch, top in (("t", 365 - 150), ("f", 150 + 65 / 64 * H)):  # the f's old top edge, from the old t bar
        g = contours.to_polygon(contours.glyph_contours(ch, S, None, r))
        x = g.bounds[2] - p["corner"] - 0.5  # the bar's right end, clear of its fillets
        ys = [y for y in (top - T - 0.01, top - T + 0.01, top - 0.01, top + 0.01)]
        assert [g.contains(Point(x, y)) for y in ys] == [False, True, True, False], ch
