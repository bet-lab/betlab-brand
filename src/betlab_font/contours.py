"""Font outlines as Bezier contours whose point structure is the same at every master.

Drawing units like `reference`: y up, baseline 0, ascender 365, glyph box left x = 0.
Orientation follows PostScript/UFO in y-up coordinates: outer contours counter-clockwise,
counters (holes) clockwise.

A `Contour` is a closed list of segments; its start point is the end point of its last segment.
Every convex corner that the oracle rounds becomes a fillet of radius `params["corner"]`, kept
as a curve segment however small, so the segment sequence never depends on the weight, size or
corner rounding: at round 0 (sharp corners) every fillet shrinks to its corner, a zero-length curve.
Concave corners stay sharp.
"""
import math

from shapely.geometry import LinearRing, LineString, MultiPolygon, Polygon
from shapely.geometry import Point as ShapelyPoint
from shapely.ops import unary_union

from .reference import full_params

Point = tuple[float, float]
Segment = tuple[str, tuple[Point, ...]]  # ("line", (p,)) or ("curve", (c1, c2, p))
Contour = list[Segment]

_EPS = 1e-6

ADVANCE_SPACE = 132.5  # advance width of `space`, drawing units (265 font units at FONT_SCALE 2)


def _sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def _unit(v: Point) -> Point:
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def _check_fits(need: float, have: float, what: str) -> None:
    """A fillet or a straight run must not use more length than its edge provides."""
    if need > have + 1e-9:
        raise ValueError(f"{what}: needs {need:.4f}, has {have:.4f}")


class Pen:
    """Builds one closed contour from a start point; every method draws from the current point."""

    def __init__(self, start: Point):
        self.start = start
        self.cur = start
        self.segments: Contour = []

    def line_to(self, p: Point) -> "Pen":
        self.segments.append(("line", (p,)))
        self.cur = p
        return self

    def arc(self, center: Point, rx: float, a0: float, a1: float, ry: float | None = None,
            end: Point | None = None, pieces: int | None = None) -> "Pen":
        """Elliptical arc around `center` from parametric angle a0 to a1 (degrees; a1 < a0 runs clockwise).

        The current point must lie at angle a0. The sweep is cut into `pieces` equal cubics (default: as
        few as keep each piece within 90 degrees), each with handles 4/3 tan(piece / 4) times the radius
        (0.5523 r for a quarter). Pass `pieces` whenever the sweep varies between masters, so the point
        structure does not. `end`, if given, replaces the computed final point exactly.
        """
        ry = rx if ry is None else ry
        cx, cy = center
        n = pieces if pieces is not None else max(1, math.ceil(abs(a1 - a0) / 90 - _EPS))
        step = math.radians(a1 - a0) / n
        k = 4 / 3 * math.tan(step / 4)
        t0 = math.radians(a0)
        for i in range(n):
            t1 = t0 + step
            p0 = (cx + rx * math.cos(t0), cy + ry * math.sin(t0))
            p1 = (cx + rx * math.cos(t1), cy + ry * math.sin(t1))
            c1 = (p0[0] - k * rx * math.sin(t0), p0[1] + k * ry * math.cos(t0))
            c2 = (p1[0] + k * rx * math.sin(t1), p1[1] - k * ry * math.cos(t1))
            if i == n - 1 and end is not None:
                p1 = end
            self.segments.append(("curve", (c1, c2, p1)))
            self.cur = p1
            t0 = t1
        return self

    def arc_to(self, end: Point, center: Point, pieces: int | None = None) -> "Pen":
        """Circular arc from the current point to `end` around `center`, the short way.

        A half turn has no short way, so a sweep of 180 degrees raises ValueError.
        """
        r = math.hypot(*_sub(self.cur, center))
        assert abs(math.hypot(*_sub(end, center)) - r) < 1e-6 * max(1.0, r), "end is not on the circle"
        a0 = math.degrees(math.atan2(self.cur[1] - center[1], self.cur[0] - center[0]))
        a1 = math.degrees(math.atan2(end[1] - center[1], end[0] - center[0]))
        sweep = (a1 - a0 + 180) % 360 - 180
        if abs(sweep) > 180 - 1e-6:
            raise ValueError(f"arc from {self.cur} to {end} is a half turn: direction is ambiguous")
        return self.arc(center, r, a0, a0 + sweep, end=end, pieces=pieces)

    def curve_to(self, c1: Point, c2: Point, p: Point) -> "Pen":
        self.segments.append(("curve", (c1, c2, p)))
        self.cur = p
        return self

    def round_corner(self, corner: Point, toward: Point, radius: float) -> "Pen":
        """Line toward `corner`, then a circular fillet tangent to both edges instead of the corner itself.

        The incoming edge runs from the current point to `corner`; the outgoing edge runs from `corner`
        toward `toward`. Works for any line-line angle; for a right angle the fillet is a quarter circle.
        Raises ValueError if the fillet needs more of either edge than the edge has.
        """
        u = _unit(_sub(corner, self.cur))
        v = _unit(_sub(toward, corner))
        turn = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        t = radius * math.tan(abs(turn) / 2)
        _check_fits(t, math.dist(self.cur, corner), f"fillet at {corner}: incoming edge")
        _check_fits(t, math.dist(corner, toward), f"fillet at {corner}: outgoing edge")
        t1 = (corner[0] - u[0] * t, corner[1] - u[1] * t)
        t2 = (corner[0] + v[0] * t, corner[1] + v[1] * t)
        side = 1 if turn > 0 else -1  # centre lies on the inside of the turn: left of u for a left turn
        center = (t1[0] - side * u[1] * radius, t1[1] + side * u[0] * radius)
        return self.line_to(t1).arc_to(t2, center, pieces=1)

    def close(self) -> Contour:
        """Finish the contour; the last segment must end at the start point (snapped exactly)."""
        assert math.hypot(*_sub(self.cur, self.start)) < 1e-6, f"contour ends at {self.cur}, not {self.start}"
        kind, pts = self.segments[-1]
        self.segments[-1] = (kind, pts[:-1] + (self.start,))
        return self.segments


def _b(p: dict) -> list[Contour]:
    """Stem with rounded top corners + teardrop loop (outer and counter squared off at the top left)."""
    S, R, H, c = p["S"], p["R"], p["H"], p["corner"]
    r = R - S
    outer = (Pen((0, H - c)).line_to((0, R))
             .arc((R, R), R, 180, 450)
             .line_to((S, 2 * R))  # concave corner where the loop top meets the stem
             .round_corner((S, H), (0, H), c)
             .round_corner((0, H), (0, 0), c)
             .close())
    counter = (Pen((S, R + r)).line_to((R, R + r))
               .arc((R, R), r, 90, -180)
               .line_to((S, R + r))
               .close())
    return [outer, counter]


def _l(p: dict) -> list[Contour]:
    """Bar of width lw with four rounded corners."""
    w, H, c = p["lw"], p["H"], p["corner"]
    return [Pen((0, H - c))
            .round_corner((0, 0), (w, 0), c)
            .round_corner((w, 0), (w, H), c)
            .round_corner((w, H), (0, H), c)
            .round_corner((0, H), (0, 0), c)
            .close()]


def _t(p: dict) -> list[Contour]:
    """Stem + bottom-left quarter ring + bottom arm + crossbar on the right (image y 150..tbar[1])."""
    S, R, H, c = p["S"], p["R"], p["H"], p["corner"]
    r = R - S
    tw = R + S / 2 + p["tw_extra"]
    bar_lo, bar_hi = H - p["tbar"][1], H - p["tbar"][0]
    return [Pen((0, H - c)).line_to((0, R))
            .arc((R, R), R, 180, 270)
            .round_corner((tw, 0), (tw, S), c)
            .round_corner((tw, S), (R, S), c)
            .line_to((R, S))
            .arc((R, R), r, 270, 180)
            .line_to((S, bar_lo))  # concave: crossbar underside meets the stem
            .round_corner((tw, bar_lo), (tw, bar_hi), c)
            .round_corner((tw, bar_hi), (S, bar_hi), c)
            .line_to((S, bar_hi))  # concave: crossbar top meets the stem
            .round_corner((S, H), (0, H), c)
            .round_corner((0, H), (0, 0), c)
            .close()]



def _step_handles(a: Point, b: Point, center: Point, end: Point) -> tuple[Point, Point]:
    """Handles of one cubic from a up the straight step to b, then round the fillet (centre `center`, radius
    |b - center|) to `end`. The cubic's two handle lengths are fitted so it stays within a few hundredths of
    a drawing unit of that line-and-arc path: a blend of the arc's handles and the step's middle is 0.5 off
    for small radii (round 0.07 at S 80, opsz_h 11.68)."""
    (_, (_, g2, _)), = Pen(b).arc_to(end, center, pieces=1).segments
    d = _unit(_sub(end, g2))
    path = LineString([a, b] + _cubic(b, *(Pen(b).arc_to(end, center, pieces=1).segments[0][1]), 24))
    L = math.dist(a, end)

    def err(t0: float, t1: float) -> float:
        pts = _cubic(a, (a[0], a[1] + t0), (end[0] - t1 * d[0], end[1] - t1 * d[1]), end, 24)
        curve = LineString(pts)
        return max(max(path.distance(ShapelyPoint(q)) for q in pts),
                   max(curve.distance(ShapelyPoint(path.interpolate(i / 48, normalized=True))) for i in range(49)))

    best = (L / 3, L / 3)
    span = L
    for _ in range(14):
        cands = [(best[0] + i * span / 4, best[1] + j * span / 4) for i in range(-2, 3) for j in range(-2, 3)]
        best = min(((max(t0, 0.0), max(t1, 0.0)) for t0, t1 in cands), key=lambda t: err(*t))
        span /= 2.5
    t0, t1 = best
    return (a[0], a[1] + t0), (end[0] - t1 * d[0], end[1] - t1 * d[1])


def _bisect(f, lo: float, hi: float, what: str) -> float:
    """Root of f on [lo, hi]; f(lo) and f(hi) must have opposite signs, else ValueError naming `what`."""
    flo = f(lo)
    if (flo > 0) == (f(hi) > 0):
        raise ValueError(f"{what}: no solution on [{lo}, {hi}]")
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _ellipse_point(center: Point, rx: float, ry: float, deg: float, offset: float = 0.0) -> Point:
    """Point at parametric angle `deg` on the ellipse, moved `offset` along the outward normal."""
    t = math.radians(deg)
    nx, ny = ry * math.cos(t), rx * math.sin(t)
    n = math.hypot(nx, ny)
    return (center[0] + rx * math.cos(t) + offset * nx / n, center[1] + ry * math.sin(t) + offset * ny / n)


def _circle_fillet(center: Point, R: float, y: float, c: float, above: bool) -> tuple[Point, Point, Point]:
    """Fillet of radius c inside the circle (centre, R) at its right-hand meeting with the horizontal line
    at height y, on the ink side of the line (above or below). Returns (fillet centre, point on the line,
    point on the circle)."""
    oy = y + c if above else y - c
    o = (center[0] + math.sqrt((R - c) ** 2 - (oy - center[1]) ** 2), oy)
    k = R / (R - c)
    return o, (o[0], y), (center[0] + (o[0] - center[0]) * k, center[1] + (o[1] - center[1]) * k)


def _e(p: dict) -> list[Contour]:
    """Ring (outer circle, elliptical counter) + bar - slot on the right below the bar.

    The upper counter is a hole. The lower counter opens through the slot, so its edge belongs to the
    outer contour: bar underside -> fillet onto the outer circle -> once round the circle -> fillet onto
    the slot bottom -> slot bottom -> lower terminal fillet -> counter ellipse back to the bar underside.

    Lower terminal, normal case (slot bottom above the counter bottom): the fillet is tangent to the slot
    bottom and the ellipse. Deep case (slot bottom below the counter bottom, e.g. S 80 at opsz_h 11.68):
    the oracle has a short vertical step at x = 137 from its sharp lower corner (137, yb) up to the
    counter bottom. The slot bottom ends at that lower corner and one curve segment climbs to the ellipse:
    - c at least the step's reach: the opening replaces the step's top corner by a radius-c arc through
      the lower corner, tangent to the ellipse; the segment is that arc.
    - smaller c: the step keeps a straight part up to a radius-c fillet tangent to the step and the
      ellipse. The segment runs from the lower corner to the fillet's end on the ellipse with the
      fillet's own handles: at the switch the straight part is empty and it is the arc above, and at
      c = 0 both handles sit on the ellipse bottom, so the segment is the sharp step itself (a straight
      line with its handles on it).
    So every case, and every corner rounding, shares one point structure.
    """
    S, R, c = p["S"], p["Rr"], p["corner"]
    C = (R, R)
    rx, ry = R - S, R - p["e_tb"]
    y_top, y_bot = R - p["bar"][0], R - p["bar"][1]  # bar top and underside (bar is y-down in params)
    yb = y_bot - p["slot"]  # slot bottom

    def ellipse_deg_at(y: float, right: bool) -> float:
        s = (y - R) / ry
        return math.degrees(math.atan2(s, math.sqrt(1 - s * s) * (1 if right else -1)))

    # lower terminal: start of its fillet on the slot bottom (a), centre (o3), angle on the ellipse (t3)
    if yb >= R - ry:
        t3 = _bisect(lambda d: _ellipse_point(C, rx, ry, d, c)[1] - (yb - c), -90.0, 0.0,
                     "e lower terminal fillet")
        o3 = _ellipse_point(C, rx, ry, t3, c)
        a = (o3[0], yb)
    step = None  # deep case with a straight part left on the step: (c1, c2) of the step-and-fillet curve
    if yb < R - ry:
        a = (R, yb)
        mid = (R, (yb + R - ry) / 2)  # middle of the sharp step
        if c <= _EPS:
            t3 = -90.0
            step = (mid, mid)
        else:  # fillet tangent to the step x = R: its centre lies on x = R - c
            t3 = _bisect(lambda d: _ellipse_point(C, rx, ry, d, c)[0] - (R - c), -180.0, -90.0,
                         f"e slot step {R - ry - yb:.2f} vs corner {c:.2f}: fillet on the step")
            o3 = _ellipse_point(C, rx, ry, t3, c)
            if o3[1] >= yb:  # the fillet starts above the lower corner: the step keeps a straight part
                step = _step_handles((R, yb), (R, o3[1]), o3, _ellipse_point(C, rx, ry, t3))
            else:  # the fillet would start below the lower corner: an arc through that corner instead
                t3 = _bisect(lambda d: math.dist(_ellipse_point(C, rx, ry, d, c), a) - c, -180.0, -90.0,
                             f"e slot step {R - ry - yb:.2f} vs corner {c:.2f}: fillet through the step corner")
                o3 = _ellipse_point(C, rx, ry, t3, c)

    t_end = ellipse_deg_at(y_bot, right=False)  # bar underside meets the counter on the left (sharp)
    if t_end > 0:  # a raised bar (light weight, ebar up) puts its underside above the centre: keep the angle
        t_end -= 360  # continuous through the left extreme (-180), so the lower counter arc still runs clockwise
    start = _ellipse_point(C, rx, ry, t_end)
    o1, bar_end, on_circle1 = _circle_fillet(C, R, y_bot, c, above=True)
    o2, slot_end, on_circle2 = _circle_fillet(C, R, yb, c, above=False)
    a1 = math.degrees(math.atan2(on_circle1[1] - R, on_circle1[0] - R))
    a2 = math.degrees(math.atan2(on_circle2[1] - R, on_circle2[0] - R)) + 360
    _check_fits(0.0, bar_end[0] - start[0], "e bar underside")
    _check_fits(0.0, slot_end[0] - a[0], "e slot bottom")
    _check_fits(0.0, t3 - t_end, "e lower counter arc")
    _check_fits(0.0, a2 - 270, "e outer circle: bottom extreme")
    # The circle's inner on-curve points sit at its four extremes in every master. Points that slide along
    # the circle between masters would interpolate along a chord and cut into the ring (IoU 0.983 at S 48
    # between the S 32 and S 64 masters), and on-curve extremes keep the control box equal to the ink box.
    # A raised bar (ebar up, light weights) can put the fillet's end above the right extreme (a1 > 0):
    # the right extreme then lies in the slot, the ink's rightmost point is the fillet's end itself, and the
    # piece up to the extreme becomes a zero-length curve there, so the structure stays the same.
    outer = Pen(start).line_to(bar_end).arc_to(on_circle1, o1, pieces=1)
    if a1 <= 0:
        outer.arc(C, R, a1, 0, pieces=1).arc(C, R, 0, 90)
    else:
        outer.curve_to(on_circle1, on_circle1, on_circle1).arc(C, R, a1, 90, pieces=1)
    outer = (outer.arc(C, R, 90, 180).arc(C, R, 180, 270)
             .arc(C, R, 270, a2, end=on_circle2, pieces=1)
             .arc_to(slot_end, o2, pieces=2)
             .line_to(a))
    if step is not None:
        outer.curve_to(*step, _ellipse_point(C, rx, ry, t3))
    else:  # a zero-radius fillet (c = 0, normal case) is a zero-length curve at a
        outer.arc_to(_ellipse_point(C, rx, ry, t3), o3, pieces=1)
    outer = outer.arc(C, rx, t3, t_end, ry=ry, end=start, pieces=2).close()

    t_top = ellipse_deg_at(y_top, right=True)  # bar top meets the counter on both sides (sharp)
    left = _ellipse_point(C, rx, ry, 180 - t_top)
    upper = (Pen(left)
             .arc(C, rx, 180 - t_top, t_top, ry=ry, end=_ellipse_point(C, rx, ry, t_top), pieces=2)
             .line_to(left)
             .close())
    return [outer, upper]


def _a(p: dict) -> list[Contour]:
    """Teardrop ring: outer circle and counter, each squared off in the bottom-right quadrant."""
    S, R, c = p["S"], p["Rr"], p["corner"]
    r = R - S
    outer = (Pen((2 * R, R))
             .arc((R, R), R, 0, 270, pieces=3)
             .round_corner((2 * R, 0), (2 * R, R), c)
             .line_to((2 * R, R))
             .close())
    counter = (Pen((R + r, R))
               .line_to((R + r, R - r))  # the counter's square corner stays sharp (concave in the ink)
               .line_to((R, R - r))
               .arc((R, R), r, -90, -360, pieces=3)
               .close())
    return [outer, counter]


_GLYPH = dict(b=_b, e=_e, t=_t, l=_l, a=_a)

NOTDEF_HEIGHT = 265  # x-height: 530 font units at FONT_SCALE 2
NOTDEF_WIDTH = 160   # 320 font units
NOTDEF_STROKE = 20   # 40 font units


def notdef() -> list[Contour]:
    """`.notdef`: a hollow box on the baseline, NOTDEF_WIDTH x NOTDEF_HEIGHT drawing units with a
    NOTDEF_STROKE wall, box left x = 0. Outer counter-clockwise, hole clockwise."""
    w, h, s = NOTDEF_WIDTH, NOTDEF_HEIGHT, NOTDEF_STROKE
    outer = Pen((0, 0)).line_to((w, 0)).line_to((w, h)).line_to((0, h)).line_to((0, 0)).close()
    hole = Pen((s, s)).line_to((s, h - s)).line_to((w - s, h - s)).line_to((w - s, s)).line_to((s, s)).close()
    return [outer, hole]


def glyph_contours(ch: str, S: float, opsz_h: float | None = None, round: float = 1.0,
                   ebar: float = 0.0) -> list[Contour]:
    """Contours of one glyph at weight S, optical size opsz_h and corner rounding `round` (1 = the full
    fillets, 0 = sharp corners), in drawing units (y up, box left x = 0). `ebar` (e bar moved up, drawing
    units; negative = down) as in `reference.params`; the point structure does not depend on it either."""
    return _GLYPH[ch](full_params(S, opsz_h, round, ebar))


def signature(contours: list[Contour]) -> tuple:
    """Point structure: one tuple of segment kinds per contour, in order. Equal signatures interpolate."""
    return tuple(tuple(kind for kind, _ in contour) for contour in contours)


def _cubic(p0: Point, c1: Point, c2: Point, p1: Point, n: int) -> list[Point]:
    out = []
    for i in range(1, n + 1):
        t = i / n; s = 1 - t
        a, b, c, d = s ** 3, 3 * s * s * t, 3 * s * t * t, t ** 3
        out.append((a * p0[0] + b * c1[0] + c * c2[0] + d * p1[0], a * p0[1] + b * c1[1] + c * c2[1] + d * p1[1]))
    return out


def flatten(contour: Contour, steps: int = 64) -> list[Point]:
    """The contour as a closed polyline (each curve cut into `steps` straight pieces). Points within
    1e-9 of the previous one are dropped: a zero-length fillet (sharp corners) would otherwise leave
    rounding-noise duplicates that make the ring invalid."""
    cur = contour[-1][1][-1]
    pts = []
    for kind, seg in contour:
        for q in [seg[0]] if kind == "line" else _cubic(cur, *seg, steps):
            if not pts or math.dist(pts[-1], q) > 1e-9:
                pts.append(q)
        cur = seg[-1]
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) <= 1e-9:
        pts.pop()
    return pts


def signed_area(contour: Contour) -> float:
    """Shoelace area of the flattened contour: positive = counter-clockwise (y up)."""
    pts = flatten(contour)
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))


def to_polygon(contours: list[Contour]) -> Polygon | MultiPolygon:
    """Ink as a shapely polygon: counter-clockwise contours fill, clockwise contours cut holes in them."""
    rings = [LinearRing(flatten(c)) for c in contours]
    outers = [Polygon(r) for r, c in zip(rings, contours) if signed_area(c) > 0]
    holes = [Polygon(r) for r, c in zip(rings, contours) if signed_area(c) <= 0]
    return unary_union(outers).difference(unary_union(holes))
