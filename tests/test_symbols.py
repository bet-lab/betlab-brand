"""Figures and symbols (docs/superpowers/specs/2026-12-06-betlab-sans-figures-punctuation-design.md): the contours
against the oracle at every master, one point structure, heights, spacing and the tabular figures."""
import math

import pytest
from shapely.geometry import Point, Polygon

from betlab_font import build, contours, outline, reference, spacing, symbols

LOC = [(S, op) for S in build.WEIGHTS for _, op in build.OPSZ_MASTERS]
IOU_LOC = LOC + [(56, None), (40, 16), (72, 16)]
ROUNDS = [0.0, 0.5, 1.0]
SMALL_ROUNDS = [0.07, 0.25]
NAMES = symbols.NAMES


@pytest.mark.parametrize("name", NAMES)
def test_contours_follow_the_oracle(name):
    """The lowercase thresholds at every master, between masters and at every corner rounding: IoU >= 0.995, area
    difference <= 0.1 %, every point of either outline within 0.5 drawing units of the other. IoU by exact area: the
    raster IoU samples every 0.5 drawing units, and an edge on a sample row flips the whole row (the + at S 32 scored
    0.9927 rastered with its outlines 0.002 apart)."""
    bad = []
    for S, op in IOU_LOC:
        for r in ROUNDS + SMALL_ROUNDS:
            ours = contours.glyph_contours(name, S, op, r)
            ref = reference.glyph(name, S, op, r)
            poly = contours.to_polygon(ours)
            hd = poly.boundary.hausdorff_distance(ref.boundary)
            area = poly.symmetric_difference(ref).area / ref.area
            iou = poly.intersection(ref).area / poly.union(ref).area
            if hd > 0.5 or area > 1e-3 or iou < 0.995:
                bad.append((S, op, r, round(hd, 3), round(area, 5), round(iou, 4)))
    assert not bad, bad


@pytest.mark.parametrize("name", NAMES)
def test_same_structure_at_every_master(name):
    assert len({contours.signature(contours.glyph_contours(name, S, op, r)) for S, op in LOC for r in ROUNDS}) == 1


@pytest.mark.parametrize("name", NAMES)
def test_same_structure_between_masters(name):
    """The point structure holds off the masters too, so a source added anywhere compiles: every even S 32..80 at the
    normal and the smallest cut, sharp and round (the #'s start point once hung on rounding noise in y: S 34 began at
    the other end of its bar)."""
    sigs = {contours.signature(contours.glyph_contours(name, S, op, r))
            for S in range(32, 81, 2) for op in (None, 0.73 * 16) for r in (0.0, 1.0)}
    assert len(sigs) == 1


@pytest.mark.parametrize("name", NAMES)
def test_sharp_corners_are_zero_length_curves(name):
    """At CRNR 0 every fillet shrinks to its corner: the outline is the unrounded geometry within 0.1 (what the curves'
    approximation of the arcs leaves: 0.076 at most, the parentheses at S 80; a right-angle fillet left round would be
    0.41 of its radius off), and a zero-length curve has all its points on the corner."""
    for S, op in [(32, None), (80, 0.73 * 16)]:
        sharp = contours.to_polygon(contours.glyph_contours(name, S, op, 0.0))
        assert sharp.boundary.hausdorff_distance(reference.glyph(name, S, op, 0.0).boundary) < 0.1
        for contour in contours.glyph_contours(name, S, op, 0.0):
            cur = contour[-1][1][-1]
            for kind, pts in contour:
                if kind == "curve" and math.dist(cur, pts[-1]) < 1e-9:
                    assert all(math.dist(cur, q) < 1e-9 for q in pts), (name, pts)
                cur = pts[-1]


HOLES = {"zero": 1, "four": 1, "six": 1, "eight": 2, "nine": 1, "numbersign": 1, "percent": 2, "at": 1, "degree": 1}


@pytest.mark.parametrize("name", NAMES)
def test_outer_ccw_counters_cw(name):
    """Outer contours counter-clockwise, counters clockwise; the & is four overlapping parts without counters of their
    own (its counters are the space the parts leave between them)."""
    signs = [contours.signed_area(c) > 0 for c in contours.glyph_contours(name, 54, None)]
    assert signs.count(False) == HOLES.get(name, 0), signs
    assert symbols.overlapping(name) == (name == "ampersand")


@pytest.mark.parametrize("name", list(symbols.FIGURES))
def test_figure_heights(name):
    """Flat ends on 0 and 340; a round top rises O (4.5) above 340 and a round bottom dips O under the baseline, the
    same O as the o's on each side (2026-12-10)."""
    x0, y0, x1, y1 = reference.glyph(name, 54, None, 1.0).bounds
    lo, hi = symbols.fig_band(name)
    assert lo == (-reference.O if name in symbols.ROUND_BOTTOM else 0.0)
    assert hi == (340 + reference.O if name in symbols.ROUND_TOP else 340.0) == symbols.fig_height(name)
    assert y0 == pytest.approx(lo, abs=0.01)
    assert y1 == pytest.approx(hi, abs=0.05)


def test_mid_line_symbols_share_one_middle_line():
    """- + = < > ~ centre on the x-height's middle raised by the o's overshoot (137, 4.5 over the o's ink centre as
    when the line was set; owner choice 2026-12-13); + = < > ~ as wide as k v x z (244, round corners), and the
    rounded tips of < > stop about the overshoot O under the x-height at S 54 (they reached it at the old line 141.5)."""
    xb = reference.glyph("x", 54, None, 1.0).bounds
    ob = reference.glyph("o", 54, None, 1.0).bounds
    for name in ("hyphen", "plus", "equal", "less", "greater", "asciitilde"):
        x0, y0, x1, y1 = reference.glyph(name, 54, None, 0.0).bounds
        assert (y0 + y1) / 2 == pytest.approx(reference.X / 2 + reference.O, abs=0.05), name
        assert (y0 + y1) / 2 == pytest.approx((ob[1] + ob[3]) / 2 + reference.O, abs=0.05), name
        if name != "hyphen":
            assert x1 - x0 == pytest.approx(xb[2] - xb[0], abs=0.5), name
    assert reference.glyph("less", 54, None, 1.0).bounds[3] == pytest.approx(reference.X - reference.O, abs=0.5)


def test_symbol_widths_follow_the_letters():
    """# as wide as the 0, % and @ as the m."""
    def width(n):
        b = reference.glyph(n, 54, None, 1.0).bounds
        return b[2] - b[0]
    assert width("numbersign") == pytest.approx(width("zero"), abs=0.5)
    assert width("percent") == pytest.approx(width("m"), abs=0.5)
    assert width("at") == pytest.approx(width("m"), abs=0.5)


@pytest.mark.parametrize("S,op", [(32, None), (80, None), (80, 0.73 * 16), (54, 16)])
def test_dots_follow_the_i(S, op):
    """The ! and ? dots are the i's (S x S) at the i's gap."""
    gap = reference.dot_gap(S, op)
    for name in ("exclam", "question"):
        g = reference.glyph(name, S, op, 0.0)
        dot = [p for p in g.geoms] if g.geom_type == "MultiPolygon" else None
        assert dot is not None and len(dot) == 2, name
        low = min(dot, key=lambda q: q.bounds[1])
        high = max(dot, key=lambda q: q.bounds[1])
        assert low.bounds[1] == pytest.approx(0, abs=1e-6) and low.bounds[3] == pytest.approx(S, abs=1e-6)
        assert high.bounds[1] - low.bounds[3] == pytest.approx(gap, abs=1e-3)


@pytest.mark.parametrize("S,op", [(54, None), (32, 16), (80, None)])
def test_symbols_keep_half_the_gap_at_each_side(S, op):
    """Figures and symbols: SB >= h / 2 on both sides (the lowercase rule with a floor)."""
    h = spacing.half_gap(S, op)
    for name in NAMES:
        dx, lsb, adv = spacing.text_metrics(name, S, op)
        _, _, x0, x1 = spacing._white(name, S, op)
        rsb = adv - lsb - (x1 - x0)
        assert lsb >= h / 2 - spacing.QUANTUM and rsb >= h / 2 - spacing.QUANTUM, (name, lsb, rsb)


@pytest.mark.parametrize("S,op,r", [(54, None, 1.0), (32, 16, 0.0), (80, None, 0.5)])
def test_tabular_figures_share_one_advance(S, op, r):
    """tnum: every figure on the widest figure's advance, ink centred within a quarter unit."""
    advs = {f: spacing.text_metrics(f + symbols.TABULAR, S, op, r)[2] for f in symbols.FIGURES}
    widest = max(spacing.text_metrics(f, S, op, r)[2] for f in symbols.FIGURES)
    assert set(advs.values()) == {widest}
    for f in symbols.FIGURES:
        dx, lsb, adv = spacing.text_metrics(f + symbols.TABULAR, S, op, r)
        _, _, x0, x1 = spacing._white(f, S, op, r)
        assert abs(lsb - (adv - lsb - (x1 - x0))) <= 2 * spacing.QUANTUM


def test_tabular_figures_do_not_kern_together():
    tab = [f + symbols.TABULAR for f in symbols.FIGURES]
    assert not [p for p in spacing.pairs() if p[0] in tab and p[1] in tab]


def test_band_of_figures_and_symbols():
    poly = reference.glyph("comma", 54)
    assert spacing.band("a", poly) is None
    assert spacing.band("seven", poly) == (0.0, 340.0) and spacing.band("eight.tf", poly) == (-4.5, 344.5)
    assert spacing.band("comma", poly) == (round(poly.bounds[1], 3), round(poly.bounds[3], 3))


def test_outline_engine_rounds_a_box_like_the_opening():
    """The engine on its own: a box's four corners become quarter circles of the corner radius."""
    k = outline.Kit()
    g = k.box(0, 0, 100, 200)
    (contour,), _ = k.outline(g, 10.0)
    poly = contours.to_polygon([contour])
    ref = g.buffer(-10, join_style=1, quad_segs=32).buffer(10, join_style=1, quad_segs=32)
    assert poly.boundary.hausdorff_distance(ref.boundary) < 0.01
    assert [kind for kind, _ in contour] == ["line", "curve"] * 4


def test_outline_engine_keeps_a_sharp_inner_bend():
    """A stroke bent tighter than half its thickness has a sharp inner corner and z's round outer side."""
    k = outline.Kit()
    T = 50.0
    g = k.stroke([(0, 300), (244, 300), (60, -40)], T, [0.35 * T]).intersection(k.box(0, 0, 400, 400))
    (contour,), _ = k.outline(g, 0.0)
    poly = contours.to_polygon([contour])
    assert poly.symmetric_difference(g).area < 1e-3 * g.area
    assert not Polygon(poly.exterior).is_empty


@pytest.mark.parametrize("h", [11.68, 16, 24])
@pytest.mark.parametrize("S", [32, 54, 80])
def test_small_cut_gaps_of_equal_and_quotes(S, h):
    """The gaps of = and " keep 1.3 px at the small masters, as the lowercase's letter gaps (symbols.small_white). This
    is the design; the compiled font rounds each edge to whole font units and can lose up to 0.02 px of it (" at S 32,
    h 16: 1.293 px)."""
    for name in ("equal", "quotedbl"):
        g = contours.to_polygon(contours.glyph_contours(name, S, h, 1.0))
        a, b = list(g.geoms)
        assert a.distance(b) * h / reference.H >= 1.3 - 1e-9, name


# ---------------------------------------------------------------- typographic punctuation (owner review 2026-12-10)
def _parts(name, S, op=None, r=1.0):
    g = reference.glyph(name, S, op, r)
    return sorted(g.geoms, key=lambda q: q.bounds[0]) if g.geom_type == "MultiPolygon" else [g]


@pytest.mark.parametrize("S", [32, 54, 80])
def test_quotes_are_the_comma_on_the_ascender(S):
    """’ is the comma raised until its top is on the ascender; ‘ is its mirror image; “ ” two of them whose rounded
    inks stand 0.8 S apart (every corner rounding), as the "'s stems."""
    from shapely import affinity
    comma = reference.glyph("comma", S)
    right = reference.glyph("quoteright", S)
    assert right.bounds[3] == pytest.approx(reference.H, abs=1e-6)
    moved = affinity.translate(comma, right.bounds[0] - comma.bounds[0], reference.H - comma.bounds[3])
    assert moved.symmetric_difference(right).area < 1e-6 * right.area
    left = reference.glyph("quoteleft", S)
    mirrored = affinity.scale(right, -1, 1, origin=(0, 0))
    mirrored = affinity.translate(mirrored, left.bounds[0] - mirrored.bounds[0], 0)
    assert mirrored.symmetric_difference(left).area < 1e-6 * left.area
    for r in (0.0, 0.5, 1.0):
        for name, single in (("quotedblright", "quoteright"), ("quotedblleft", "quoteleft")):
            a, b = _parts(name, S, None, r)
            assert b.bounds[0] - a.bounds[2] == pytest.approx(0.8 * S, abs=0.05), (name, r)
            one = reference.glyph(single, S, None, r)
            for part in (a, b):  # each of the two is the single quote, at its height
                assert part.symmetric_difference(affinity.translate(one, part.bounds[0] - one.bounds[0], 0)).area < 1e-3


@pytest.mark.parametrize("S", [32, 54, 80])
def test_dashes_dots_times_and_degree(S):
    """– one operator wide, — 2 WM + 40, both T thick on the middle line A; · the period's dot on A; … three dots
    40/54 S apart in the normal cut; × the + turned 45 degrees about its centre; ° a ring of stroke 0.8 H on the
    centreline radius of S 54's (outer radius 70), top on the round figures' top 344.5 (349 before the
    undershoot of 2026-12-10)."""
    from shapely import affinity
    A, T = symbols.A, symbols.T_(S)
    for name, w in (("endash", symbols.WM), ("emdash", 2 * symbols.WM + 40)):
        x0, y0, x1, y1 = reference.glyph(name, S, None, 0.0).bounds
        assert (x1 - x0, y1 - y0, (y0 + y1) / 2) == pytest.approx((w, T, A), abs=1e-6), name
    x0, y0, x1, y1 = reference.glyph("periodcentered", S, None, 0.0).bounds
    assert (x1 - x0, y1 - y0, (y0 + y1) / 2) == pytest.approx((S, S, A), abs=1e-6)
    for r in (0.0, 1.0):  # · and each dot of … are the period's dot, rounded alike
        period = reference.glyph("period", S, None, r)
        dots = _parts("ellipsis", S, None, r) + [reference.glyph("periodcentered", S, None, r)]
        assert len(dots) == 4
        for q in dots:
            moved = affinity.translate(period, q.bounds[0] - period.bounds[0], q.bounds[1] - period.bounds[1])
            assert q.symmetric_difference(moved).area < 1e-6 * period.area, r
    dots = _parts("ellipsis", S, None, 0.0)
    assert all(q.bounds[1] == pytest.approx(0, abs=1e-6) for q in dots)
    assert [b.bounds[0] - a.bounds[2] for a, b in zip(dots, dots[1:])] == pytest.approx([40 / 54 * S] * 2, abs=1e-6)
    plus, times = reference.glyph("plus", S, None, 1.0), reference.glyph("multiply", S, None, 1.0)
    turned = affinity.rotate(plus, 45, origin=plus.centroid)
    turned = affinity.translate(turned, times.centroid.x - turned.centroid.x, times.centroid.y - turned.centroid.y)
    assert turned.symmetric_difference(times).area < 2e-3 * times.area
    assert (times.bounds[1] + times.bounds[3]) / 2 == pytest.approx(A, abs=1e-6)
    ring = reference.glyph("degree", S, None, 0.0)
    t = 0.8 * symbols.Hh(S)
    ro = 70 + (t - 0.8 * 54) / 2
    assert ring.bounds[3] == pytest.approx(symbols.FF + reference.O, abs=1e-3)
    assert ring.bounds[2] - ring.bounds[0] == pytest.approx(2 * ro, abs=0.01)
    assert len(ring.interiors) == 1
    assert ring.area == pytest.approx(math.pi * (ro ** 2 - (ro - t) ** 2), rel=1e-3)


@pytest.mark.parametrize("h", [11.68, 16, 24])
@pytest.mark.parametrize("S", [32, 48, 54, 64, 80])
def test_small_cut_white_of_the_new_punctuation(S, h):
    """In the small cut the dots of … keep 1.3 px apart (symbols.small_white, as = and "), the two parts of “ ” keep
    more than that by their slant alone, and the ° counter keeps 1 px (its centreline radius is fixed, so the stroke
    grows both ways: with S 54's outer radius kept, the counter would close to 0.82 px at S 80, h 11.68)."""
    from shapely import maximum_inscribed_circle
    for name in ("ellipsis", "quotedblright", "quotedblleft"):
        parts = [contours.to_polygon([c]) for c in contours.glyph_contours(name, S, h, 1.0)]
        gap = min(a.distance(b) for i, a in enumerate(parts) for b in parts[i + 1:])
        assert gap * h / reference.H >= 1.3 - 1e-9, name
    ring = reference.glyph("degree", S, h, 0.0)
    counter = Polygon(ring.interiors[0])
    assert 2 * maximum_inscribed_circle(counter).length * h / reference.H >= 1.0


# ---------------------------------------------------------------- the compiled font
from helpers import area_iou, instance, outline_of, reference_ink, shape  # noqa: E402

E = build.EBAR_DEFAULT
BARS = ("hyphen", "endash", "emdash")


@pytest.mark.parametrize("crnr", [0, 50, 100])
@pytest.mark.parametrize("fs", [16, 24, 56])
@pytest.mark.parametrize("S", [32, 33, 40, 56, 70, 76, 80])
def test_compiled_symbols_follow_the_oracle(built, S, fs, crnr):
    """At and between the masters every figure and symbol of the compiled font stays within 1 drawing unit of the
    oracle (Hausdorff, the glyf table's rounding included; measured up to 0.80: ^ at S 80, h 11.68) and area IoU >=
    0.985, as the lowercase. One exception: the hyphen and the dashes (– —, the same bar T thick on the same line)
    under T 32. Their top and bottom edges sit a fraction of a drawing unit off the oracle after the glyf table's
    rounding, and a bar that thin loses IoU to that offset alone: 0.983 at S 32 (T 29.5), still under 0.985 at S 33
    (measured every 0.5 S over the sizes and CRNR 0/100), 0.993 at S 40. They pass on the mean offset instead (symmetric
    difference / perimeter <= 0.25; measured 0.21, – 0.23, — 0.24 at S 32). No other glyph falls under 0.985 (lowest
    0.988: % at S 32)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    op = None if fs >= reference.NORMAL_FS else 0.73 * fs
    bad = []
    for name in NAMES:
        ours, ref = outline_of(inst, name, unscale=2.0), reference_ink(name, S, op, crnr / 100, E)
        d, iou = ours.boundary.hausdorff_distance(ref.boundary), area_iou(ours, ref)
        offset = ours.symmetric_difference(ref).area / ref.boundary.length
        rounding_only = name in BARS and symbols.T_(S) < 32 and offset <= 0.25  # the thinnest bars alone
        if d > 1.0 or (iou < 0.985 and not rounding_only):
            bad.append((name, round(d, 2), round(iou, 4), round(offset, 3)))
    assert not bad, bad


@pytest.mark.parametrize("crnr", build.CORNERS)
@pytest.mark.parametrize("fs,h", [(fs, h) for fs, h in build.OPSZ_MASTERS if h is not None])
@pytest.mark.parametrize("S", build.WEIGHTS)
def test_compiled_ellipsis_keeps_the_small_cut_white(built, S, fs, h, crnr):
    """At every small master the compiled … has three dots at least 1.3 px apart, the glyf table's rounding included (its
    floor sits on whole font units, symbols._ellipsis; unraised it compiled to 1.296 px at S 32, h 11.68)."""
    ink = outline_of(instance(built.with_suffix(".ttf"), S * 10, fs, crnr), "ellipsis", unscale=2.0)
    parts = getattr(ink, "geoms", [ink])
    dots = sorted((q for q in parts if q.area > 0.5 * S * S), key=lambda q: q.bounds[0])  # the hair loops aside
    assert len(dots) == 3, [round(q.area, 1) for q in parts]
    gaps = [(b.bounds[0] - a.bounds[2]) * h / reference.H for a, b in zip(dots, dots[1:])]
    assert min(gaps) >= 1.3 - 1e-9, gaps


def test_tnum_sets_the_tabular_figures(built):
    ttf = built.with_suffix(".ttf")
    plain = [g for g, _, _ in shape(ttf, "2026", 540, 56)]
    tab = [g for g, _, _ in shape(ttf, "2026", 540, 56, features={"tnum": True})]
    assert plain == ["two", "zero", "two", "six"] and tab == ["two.tf", "zero.tf", "two.tf", "six.tf"]
    inst = instance(ttf, 540, 56)
    assert len({inst["hmtx"][f + ".tf"][0] for f in symbols.FIGURES}) == 1
    # one advance between the masters too, across the S 56 sources (all ten tabular figures are in them)
    for wght, opsz, crnr in [(580, 56, 100), (420, 16, 0), (700, 24 / 0.73, 50), (560, 20, 25)]:
        got = shape(ttf, "0123456789", wght, opsz, crnr, features={"tnum": True})
        assert len({adv for _, _, adv in got}) == 1, (wght, opsz, crnr, [adv for _, _, adv in got])


def _turns(ring, min_deg=4.0):
    """(x, y, turn in degrees) at the polygon ring's vertices that turn more than min_deg (zero-length steps skipped)."""
    pts = list(ring.coords)[:-1]
    out = []
    for i in range(len(pts)):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
        if math.dist(a, b) < 1e-6 or math.dist(b, c) < 1e-6:
            continue
        t1, t2 = math.atan2(b[1] - a[1], b[0] - a[0]), math.atan2(c[1] - b[1], c[0] - b[0])
        turn = math.degrees((t2 - t1 + math.pi) % (2 * math.pi) - math.pi)
        if abs(turn) > min_deg:
            out.append((b[0], b[1], turn))
    return out


def _main(g):
    return max(g.geoms, key=lambda q: q.area) if hasattr(g, "geoms") else g


def _upper(g):
    return max((h for h in g.interiors if Polygon(h).area > 1e-6), key=lambda ring: ring.centroid.y)


def _three_parts(S, op, r):
    """The & as its three stroke parts alone (body, loop, leg), each rounded, united: the glyph before its upper
    counter was filled (2026-12-10)."""
    _, parts = symbols._make("ampersand", S, op)
    p = reference.full_params(S, op, r)
    g = reference._open(parts[0], p)
    for q in parts[1:3]:
        g = g.union(reference._open(q, p))
    return _main(g)


@pytest.mark.parametrize("op", [None, 0.73 * 16])
@pytest.mark.parametrize("S", [32, 44, 54, 64, 72, 80])
def test_ampersand_joins_leave_no_corner_in_the_loop(S, op):
    """The & is overlapping parts, each rounded on its own; the body and the leg run on along the loop past their
    joins, so no part's rounded end lies on the outline (2026-12-10: ending at the tangent points, their rounded ends
    and the loop's left two cusps of 135..159 degrees on the upper counter at CRNR 100, bumps at 24 px). The upper
    counter has no corner at any CRNR (the V where the leg's and the body's inner edges cross is filled: the next
    test); outside, around the joins, the outline has only the two crotches where the body and the leg leave the loop
    (the same at every CRNR; the ends of the parts lie on the loop's edge and leave steps under 0.001 drawing units)."""
    outer = {}
    for r in (0.0, 0.5, 1.0):
        g = _main(reference.glyph("ampersand", S, op, r))
        upper = _upper(g)
        assert not _turns(upper.simplify(0.01)), (r, _turns(upper.simplify(0.01)))
        x0, y0, x1, y1 = upper.bounds
        near = [(x, y, t) for x, y, t in _turns(g.exterior.simplify(0.01))
                if x0 - 60 < x < x1 + 60 and y0 - 80 < y < (y0 + y1) / 2]
        inward = -1 if g.exterior.is_ccw else 1  # a concave corner turns away from the ink's side
        assert len(near) == 2 and all(inward * t > 85 for _, _, t in near), (r, near)
        outer[r] = sorted((x, y) for x, y, _ in near)
    for r in (0.5, 1.0):
        assert all(math.dist(p, q) < 1 for p, q in zip(outer[r], outer[0.0])), outer


@pytest.mark.parametrize("op", [None, 0.73 * 16])
@pytest.mark.parametrize("S", [32, 44, 54, 64, 72, 80])
def test_ampersand_upper_counter_is_the_loops_inner_circle(S, op):
    """The & upper counter is the loop's inner circle (owner's choice 2026-12-10): within 0.5 drawing units of it both
    ways at CRNR 0, 50 and 100. The three stroke parts alone leave a V under it, where the body's and the leg's inner edges,
    tangent to the circle, cross (47 to 48 degrees; 5.1 / 3.7 / 2.6 drawing units out of the circle at S 32 / 54 / 80). The
    fourth part fills that V and nothing else: the added ink is the area between the two tangents and the circle,
    ri^2 (tan(g / 2) - g / 2) for the V's turn g, all of it inside the V, and the outline outside (its ring point for
    point, so the spacing and the kerning, which read it, the kerning simplified, stay as they were) and the lower
    counter are the three parts'. The comparison isolates the fill: it holds whatever the three stroke parts are."""
    Cu, ru, t = symbols.amp_loop(S)
    ri = ru - t / 2
    circle = Point(Cu).buffer(ri, quad_segs=256).exterior
    for r in (0.0, 0.5, 1.0):
        g = _main(reference.glyph("ampersand", S, op, r))
        assert _upper(g).hausdorff_distance(circle) <= 0.5, r
        old = _three_parts(S, op, r)
        (v,) = _turns(_upper(old))  # the V: the three parts' only corner on the upper counter
        gap = math.radians(abs(v[2]))
        assert math.dist(v[:2], Cu) == pytest.approx(ri / math.cos(gap / 2), abs=0.05)
        added = g.difference(old)
        assert added.area == pytest.approx(ri ** 2 * (math.tan(gap / 2) - gap / 2), rel=0.02), r
        # outside the V only hairline slivers between two samplings of the circle (0.001 drawing units square)
        assert added.difference(Point(v[:2]).buffer(ri * math.tan(gap / 2) + 0.1)).area < 0.01, r
        assert old.difference(g).area < 0.01, r
        # the outer ring point for point: the kerning simplifies it, and a re-started ring moved q&'s kern by a unit
        assert list(g.exterior.coords) == list(old.exterior.coords), r
        lower = min(g.interiors, key=lambda ring: ring.centroid.y)
        assert lower.hausdorff_distance(min(old.interiors, key=lambda ring: ring.centroid.y)) < 0.01, r


@pytest.mark.parametrize("S,r", [(33, 7e-15), (32.25, 1e-15), (32, 7e-15), (47.5, 3e-15)])  # 47.5: a speck hole highest
def test_ampersand_counter_fill_survives_specks(S, r):
    """A corner radius of a few 1e-15 leaves specks of 1e-28 drawing units square after the opening, as parts or as
    holes, on main too (Codex review 2026-12-10): the oracle still adds the fill to the one outline, the two real
    counters stay, and the upper one is the inner circle."""
    g = reference.glyph("ampersand", S, None, r)
    assert g.is_valid and g.geom_type == "Polygon"
    assert len([h for h in g.interiors if Polygon(h).area > 1e-6]) == 2
    Cu, ru, t = symbols.amp_loop(S)
    assert _upper(g).hausdorff_distance(Point(Cu).buffer(ru - t / 2, quad_segs=256).exterior) <= 0.5


@pytest.mark.parametrize("crnr", [0, 100])
@pytest.mark.parametrize("fs", [16, 56])
@pytest.mark.parametrize("S", [32, 54, 80])
def test_compiled_ampersand_upper_counter_is_round(built, S, fs, crnr):
    """In the compiled font the & upper counter stays within 1 drawing unit of the loop's inner circle both ways (the
    glyf table's rounding and the curves included; the unfilled V reached 2.6 .. 5.1 out of it)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    op = None if fs >= reference.NORMAL_FS else 0.73 * fs
    Cu, ru, t = symbols.amp_loop(S)
    x0 = reference.glyph("ampersand", S, op, crnr / 100).bounds[0]  # outline_of moves the ink to x = 0
    circle = Point(Cu[0] - x0, Cu[1]).buffer(ru - t / 2, quad_segs=256).exterior
    upper = _upper(_main(outline_of(inst, "ampersand", unscale=2.0)))
    assert upper.hausdorff_distance(circle) <= 1.0


def test_ampersand_is_flagged_as_overlapping(built):
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
    for path in (built.with_suffix(".ttf"), built.with_name("betlabSans-S54.ttf")):
        assert TTFont(path)["glyf"]["ampersand"].flags[0] & flagOverlapSimple
    # the variable font flags the & alone (the static instance gets the flag on every glyph from the instancer)
    assert not TTFont(built.with_suffix(".ttf"))["glyf"]["eight"].flags[0] & flagOverlapSimple


@pytest.mark.parametrize("r", [0.0, 0.5, 1.0])
@pytest.mark.parametrize("S", sorted(set(build.WEIGHTS + build.CUT_WEIGHTS)))  # + the S 56 cut sources
@pytest.mark.parametrize("op", [op for _, op in build.OPSZ_MASTERS])
def test_round_figures_and_symbols_overshoot_both_ways(S, op, r):
    """At every master: the figures fill their band (a round top O over 340, a round bottom O under the baseline,
    2026-12-10); % and & reach both, ?, @ and ° the round top (the @ hangs under the baseline anyway)."""
    O = reference.O
    for name in list(symbols.FIGURES) + [n + symbols.TABULAR for n in symbols.FIGURES]:
        _, y0, _, y1 = contours.to_polygon(symbols.contours(name, S, op, r)).bounds
        assert (y0, y1) == pytest.approx(symbols.fig_band(symbols.base(name)), abs=0.02), name
    for name, lo in (("percent", -O), ("ampersand", -O), ("question", 0.0)):
        _, y0, _, y1 = contours.to_polygon(symbols.contours(name, S, op, r)).bounds
        assert (y0, y1) == pytest.approx((lo, 340 + O), abs=0.02), name
    for name in ("at", "degree"):
        assert contours.to_polygon(symbols.contours(name, S, op, r)).bounds[3] == pytest.approx(340 + O, abs=0.02), name
    # only the round parts move: the &'s arm tip keeps 0.48 F and its leg's end stays on the baseline
    amp = contours.to_polygon(symbols.contours("ampersand", S, op, r))
    W = 0.92 * 340
    _, y0, _, y1 = amp.intersection(Polygon([(0.85 * W, -50), (W + 50, -50), (W + 50, 400), (0.85 * W, 400)])).bounds
    assert (y0, y1) == pytest.approx((0.0, 0.48 * 340), abs=0.02)
