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

from shapely.geometry import LinearRing, MultiPolygon, Polygon
from shapely.ops import unary_union

from . import reference, symbols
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


E_CURL_PIECES = 1  # cubics per arc of the e's curled stroke (its sweep phi runs 0.11..67.2 degrees over the masters:
# down to 0.11 where the small cut's 1 px floor leaves it nearly level, S 80, EBAR -10 at h 11.68)


def _cut_fillets(centre: Point, a_end: float, r_out: float, r_in: float, c: float, offset: float = 0.0) -> tuple:
    """Fillets of radius c at the two corners of a stroke end cut straight across a stroke between the circles
    r_in < r_out about `centre`. Built in the cut's own frame: x along the direction a_end (degrees), y its
    counter-clockwise normal, the cut the level line y = offset with the ink below it and the stroke on the side
    x > 0. A cut along the radius at angle a_end is offset 0; the vertical cut x = centre + d of a stroke below the
    centre is a_end -90, offset d. Returns ((fillet centre, point on the cut, point on the circle) on the outer circle,
    the same on the inner circle)."""
    a = math.radians(a_end)
    u, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

    def back(q: Point) -> Point:
        return (centre[0] + q[0] * u[0] + q[1] * n[0], centre[1] + q[0] * u[1] + q[1] * n[1])
    outer = _circle_fillet((0.0, 0.0), r_out, offset, c, above=False)
    inner = _circle_fillet_out((0.0, 0.0), r_in, offset, c, above=False)
    return tuple(map(back, outer)), tuple(map(back, inner))


def _e(p: dict) -> list[Contour]:
    """Ring (outer circle, elliptical counter) + bar; below the bar the right half is open and the lower stroke curls
    up from the ring's bottom to x = 2 Rr, its end cut square to the stroke or vertically, as reference.E_END_CUT
    says (reference._curl).

    The upper counter is a hole. The lower counter opens to the right above the curl, so its edge belongs to the
    outer contour: bar underside -> fillet onto the outer circle -> round the circle to its bottom -> the curl's outer
    edge -> the end's two fillets and the cut between them -> the curl's inner edge -> the counter ellipse from its
    bottom back to the bar underside. The curl's outer edge leaves the circle's bottom level, as its inner edge meets
    the ellipse's bottom, so neither junction has a corner. The curl's sweep and radii change with every location;
    its arcs keep E_CURL_PIECES cubics each, so the structure does not depend on the weight, size, corner rounding or
    bar height.
    """
    S, R, c = p["S"], p["Rr"], p["corner"]
    C = (R, R)
    rx, ry = R - S, R - p["e_tb"]
    q = reference._curl(p)
    T, rho, Cc = q["T"], q["rho"], q["centre"]
    r_out, r_in = rho + T / 2, rho - T / 2
    if reference.E_END_CUT == "vertical":  # the line x = 2 Rr, Rr right of the centreline circle's centre
        fillets = _cut_fillets(Cc, -90.0, r_out, r_in, c, offset=R)
    else:  # along the radius at the end
        fillets = _cut_fillets(Cc, -90 + math.degrees(q["phi"]), r_out, r_in, c)
    (o_o, line_o, circ_o), (o_i, line_i, circ_i) = fillets
    a_o, a_i = _deg(circ_o, Cc), _deg(circ_i, Cc)
    _check_fits(0.0, a_o + 90, "e curl outer edge")
    _check_fits(0.0, a_i + 90, "e curl inner edge")
    _check_fits(math.dist(Cc, line_i), math.dist(Cc, line_o), "e curl end cut")
    y_top, y_bot = R - p["bar"][0], R - p["bar"][1]  # bar top and underside (bar is y-down in params)

    def ellipse_deg_at(y: float, right: bool) -> float:
        s = (y - R) / ry
        return math.degrees(math.atan2(s, math.sqrt(1 - s * s) * (1 if right else -1)))

    t_end = ellipse_deg_at(y_bot, right=False)  # bar underside meets the counter on the left (sharp)
    if t_end > 0:  # a raised bar (light weight, ebar up) puts its underside above the centre: keep the angle
        t_end -= 360  # continuous through the left extreme (-180), so the lower counter arc still runs clockwise
    start = _ellipse_point(C, rx, ry, t_end)
    o1, bar_end, on_circle1 = _circle_fillet(C, R, y_bot, c, above=True)
    a1 = math.degrees(math.atan2(on_circle1[1] - R, on_circle1[0] - R))
    _check_fits(0.0, bar_end[0] - start[0], "e bar underside")
    _check_fits(0.0, -90 - t_end, "e lower counter arc")
    # The circle's on-curve points sit at its four extremes in every master. Points that slide along the circle
    # between masters would interpolate along a chord and cut into the ring, and on-curve extremes keep the control
    # box equal to the ink box. A raised bar (ebar up, light weights) can put the fillet's end above the right
    # extreme (a1 > 0): the piece up to the extreme then becomes a zero-length curve there.
    outer = Pen(start).line_to(bar_end).arc_to(on_circle1, o1, pieces=1)
    if a1 <= 0:
        outer.arc(C, R, a1, 0, pieces=1).arc(C, R, 0, 90)
    else:
        outer.curve_to(on_circle1, on_circle1, on_circle1).arc(C, R, a1, 90, pieces=1)
    outer = (outer.arc(C, R, 90, 180).arc(C, R, 180, 270)
             .arc(Cc, r_out, -90, a_o, end=circ_o, pieces=E_CURL_PIECES)
             .arc_to(line_o, o_o, pieces=1)
             .line_to(line_i)
             .arc_to(circ_i, o_i, pieces=1)
             .arc(Cc, r_in, a_i, -90, end=(R, T), pieces=E_CURL_PIECES)
             .arc(C, rx, -90, t_end, ry=ry, end=start, pieces=2)
             .close())

    t_top = ellipse_deg_at(y_top, right=True)  # bar top meets the counter on both sides (sharp)
    left = _ellipse_point(C, rx, ry, 180 - t_top)
    upper = (Pen(left)
             .arc(C, rx, 180 - t_top, t_top, ry=ry, end=_ellipse_point(C, rx, ry, t_top), pieces=2)
             .line_to(left)
             .close())
    return [outer, upper]


def _bowl_to_baseline(pen: Pen, C: Point, R: float) -> Pen:
    """From the right extreme of the circle (C, R) counter-clockwise over the top and the left to its bottom (O below
    the baseline) and on to where it rises through the baseline (a sharp concave corner: the straight bottom of the a
    or g goes on from there). The last piece's sweep (about 14.7 degrees) is the same at every master."""
    x = C[0] + math.sqrt(R * R - C[1] * C[1])
    return pen.arc(C, R, 0, 270, pieces=3).arc(C, R, 270, 360 + _deg((x, 0.0), C), end=(x, 0.0), pieces=1)


def _a(p: dict) -> list[Contour]:
    """Teardrop ring: outer circle and counter, each squared off in the bottom-right quadrant. The bowl is centred on
    the x-height's middle (reference._a): its round bottom passes the baseline by O, its straight bottom stays on it
    (the outer meets it at a concave corner, the counter, S higher, at a convex one with a fillet)."""
    S, R, c = p["S"], p["Rr"], p["corner"]
    r = R - S
    C = (R, R - reference.O)
    outer = (_bowl_to_baseline(Pen((2 * R, C[1])), C, R)
             .round_corner((2 * R, 0), (2 * R, C[1]), c)
             .line_to((2 * R, C[1]))
             .close())
    o, on_line, on_circle = _circle_fillet_out(C, r, S, c, above=False)
    counter = (Pen((R + r, C[1]))
               .line_to((R + r, S))  # the counter's square corner stays sharp (concave in the ink)
               .line_to(on_line)
               .arc_to(on_circle, o, pieces=1)  # where the round bottom leaves the straight one (convex in the ink)
               .arc(C, r, _deg(on_circle, C), -90, end=(R, C[1] - r), pieces=1)
               .arc(C, r, -90, -360, pieces=3)
               .close())
    return [outer, counter]


# ---------------- the rest of the lowercase (reference.py's y-up letters) ----------------
_X, _A, _D = reference.X, reference.H, reference.D


def _reverse(contour: Contour) -> Contour:
    """The same closed contour run the other way (a mirrored outline keeps its fill orientation this way)."""
    pts = [contour[-1][1][-1]]
    for _, seg in contour:
        pts.append(seg[-1])
    out = []
    for i in range(len(contour) - 1, -1, -1):
        kind, seg = contour[i]
        start = pts[i]  # the segment ran from pts[i] to pts[i + 1]
        out.append(("line", (start,)) if kind == "line" else ("curve", (seg[1], seg[0], start)))
    return out


def _mapped(contours: list[Contour], f, mirror: bool) -> list[Contour]:
    """Contours with every point mapped by f; a mirror image (mirror True) is run the other way."""
    out = [[(kind, tuple(f(q) for q in seg)) for kind, seg in c] for c in contours]
    return [_reverse(c) for c in out] if mirror else out


def _circle_fillet_out(center: Point, r: float, y: float, c: float, above: bool) -> tuple[Point, Point, Point]:
    """Fillet of radius c outside the circle (centre, r) at its right-hand meeting with the horizontal line at height
    y, on the ink side of the line (above or below). Returns (fillet centre, point on the line, point on the circle)."""
    oy = y + c if above else y - c
    o = (center[0] + math.sqrt(max((r + c) ** 2 - (oy - center[1]) ** 2, 0.0)), oy)
    k = r / (r + c)
    return o, (o[0], y), (center[0] + (o[0] - center[0]) * k, center[1] + (o[1] - center[1]) * k)


def _deg(p: Point, center: Point) -> float:
    return math.degrees(math.atan2(p[1] - center[1], p[0] - center[0]))


def _n_like(p: dict, top: float) -> list[Contour]:
    """n (top = X) or h (top = H): stem + arch, square top-left, round right shoulder."""
    S, R, c = p["S"], p["R"], p["corner"]
    r = R - S
    pen = (Pen((0, top - c)).round_corner((0, 0), (S, 0), c)
           .round_corner((S, 0), (S, _X - S), c)
           .line_to((S, _X - S))  # concave: the counter's square top-left
           .line_to((R, _X - S))
           .arc((R, R), r, 90, 0)
           .round_corner((2 * R - S, 0), (2 * R, 0), c)
           .round_corner((2 * R, 0), (2 * R, R), c)
           .line_to((2 * R, R))
           .arc((R, R), R, 0, 90))
    if top > _X:  # h: the arch's top meets the tall stem (concave), then the stem's top
        pen.line_to((S, _X)).round_corner((S, top), (0, top), c)
    return [pen.round_corner((0, top), (0, 0), c).close()]


def _n(p: dict) -> list[Contour]:
    return _n_like(p, _X)


def _h(p: dict) -> list[Contour]:
    return _n_like(p, _A)


def _u_like(p: dict, foot_end: float | None) -> list[Contour]:
    """u (n turned half round: square bottom right), or with foot_end the y: the bottom-right corner replaced by the long
    foot (centre (2R - D, 0), arm to x = foot_end)."""
    S, R, c = p["S"], p["R"], p["corner"]
    r = R - S
    pen = (Pen((2 * R, R)).round_corner((2 * R, _X), (2 * R - S, _X), c)
           .round_corner((2 * R - S, _X), (2 * R - S, S), c)
           .line_to((2 * R - S, S))  # concave: the counter's square bottom-right
           .line_to((R, S))
           .arc((R, R), r, 270, 180)
           .round_corner((S, _X), (0, _X), c)
           .round_corner((0, _X), (0, R), c)
           .line_to((0, R))
           .arc((R, R), R, 180, 270))
    if foot_end is None:
        pen.round_corner((2 * R, 0), (2 * R, R), c).line_to((2 * R, R))
    else:
        _foot_path(pen, 2 * R - _D, S, foot_end, c).line_to((2 * R, R))
    return [pen.close()]


def _foot_path(pen: Pen, hx: float, S: float, x_end: float, c: float) -> Pen:
    """From the bottom edge of a bowl or bar at y = 0, round t's foot turned over: to the stem's inner edge
    (x = hx + D - S, concave), down the inner quarter arc, the arm's two square corners at x_end, back along its
    bottom and up the outer quarter arc to (hx + D, 0)."""
    return (pen.line_to((hx + _D - S, 0))
            .arc((hx, 0), _D - S, 0, -90)
            .round_corner((x_end, -_D + S), (x_end, -_D), c)
            .round_corner((x_end, -_D), (hx, -_D), c)
            .line_to((hx, -_D))
            .arc((hx, 0), _D, -90, 0))


def _u(p: dict) -> list[Contour]:
    return _u_like(p, None)


def _y(p: dict) -> list[Contour]:
    return _u_like(p, reference.FOOT_ARM * 2 * p["R"])


def _m(p: dict) -> list[Contour]:
    """Two arches over a middle stem: the first square top-left; the outer circles cross (concave) over the middle
    stem. Every arc's sweep varies with the weight, so the pieces are fixed."""
    S, c = p["S"], p["corner"]
    W = reference.M_WIDTH
    wc = (W - 3 * S) / 2; w = 2 * S + wc; Ra = w / 2; ra = Ra - S; cy = _X - Ra
    c1, c2 = (Ra, cy), (w - S + Ra, cy)
    xm = w - S / 2
    dip = (xm, cy + math.sqrt(Ra * Ra - (xm - c2[0]) ** 2))
    a2 = _deg(dip, c2)
    a1 = _deg(dip, c1)
    return [(Pen((0, _X - c)).round_corner((0, 0), (S, 0), c)
             .round_corner((S, 0), (S, _X - S), c)
             .line_to((S, _X - S))  # concave: the first counter's square top-left
             .line_to((Ra, _X - S))
             .arc(c1, ra, 90, 0, pieces=1)
             .round_corner((w - S, 0), (w, 0), c)
             .round_corner((w, 0), (w, cy), c)
             .line_to((w, cy))
             .arc(c2, ra, 180, 0, pieces=2)
             .round_corner((W - S, 0), (W, 0), c)
             .round_corner((W, 0), (W, cy), c)
             .line_to((W, cy))
             .arc(c2, Ra, 0, a2, end=dip, pieces=2)
             .arc(c1, Ra, a1, 90, pieces=1)
             .round_corner((0, _X), (0, 0), c)
             .close())]


def _o(p: dict) -> list[Contour]:
    S, R = p["S"], p["Rr"]
    r = R - S
    outer = Pen((2 * R, R)).arc((R, R), R, 0, 360, pieces=4).close()
    inner = Pen((R + r, R)).arc((R, R), r, 0, -360, pieces=4).close()
    return [outer, inner]


def _c(p: dict) -> list[Contour]:
    """The ring opened on the right between the cut heights of reference.c_levels: each cut meets the outer circle and
    the counter at convex corners (fillets onto both circles). The circles keep their on-curve points at their
    extremes left of the opening; at the heaviest weights the lower cut runs through the counter's bottom, where that
    fillet shrinks to nothing."""
    S, R, c = p["S"], p["Rr"], p["corner"]
    C, r = (R, R), R - S
    lo, hi = reference.c_levels(S)
    o_lo, lo_line, lo_circ = _circle_fillet(C, R, lo, c, above=False)
    o_hi, hi_line, hi_circ = _circle_fillet(C, R, hi, c, above=True)
    i_lo, lo_in_line, lo_in_circ = _circle_fillet_out(C, r, lo, c, above=False)
    i_hi, hi_in_line, hi_in_circ = _circle_fillet_out(C, r, hi, c, above=True)
    a_hi, a_lo = _deg(hi_circ, C), _deg(lo_circ, C) + 360
    f_lo, f_hi = _deg(lo_in_circ, C), _deg(hi_in_circ, C) - 360
    return [(Pen(hi_in_line).line_to(hi_line)
             .arc_to(hi_circ, o_hi, pieces=1)
             .arc(C, R, a_hi, 90, pieces=1).arc(C, R, 90, 180).arc(C, R, 180, 270)
             .arc(C, R, 270, a_lo, end=lo_circ, pieces=1)
             .arc_to(lo_line, o_lo, pieces=1)
             .line_to(lo_in_line)
             .arc_to(lo_in_circ, i_lo, pieces=1)
             .arc(C, r, f_lo, -90, pieces=1).arc(C, r, -90, -180).arc(C, r, -180, -270)
             .arc(C, r, -270, f_hi, end=hi_in_circ, pieces=1)
             .arc_to(hi_in_line, i_hi, pieces=1)
             .close())]


def _d(p: dict) -> list[Contour]:
    R = p["R"]
    return _mapped(_b(p), lambda q: (2 * R - q[0], q[1]), True)


def _p(p: dict) -> list[Contour]:
    """Bowl + stem to -D: the bowl squared off at the bottom left (outer and counter), the stem's top end taken into the
    bowl's round top-left."""
    S, R, c = p["S"], p["R"], p["corner"]
    r = R - S
    outer = (Pen((0, R)).round_corner((0, -_D), (S, -_D), c)
             .round_corner((S, -_D), (S, 0), c)
             .line_to((S, 0))  # concave: the stem meets the bowl's bottom
             .line_to((R, 0))
             .arc((R, R), R, 270, 540, pieces=3)
             .close())
    counter = (Pen((R, S)).line_to((S, S))  # the counter's square corner stays sharp (concave in the ink)
               .line_to((S, R))
               .arc((R, R), r, 180, -90, pieces=3)
               .close())
    return [outer, counter]


def _q(p: dict) -> list[Contour]:
    R = p["R"]
    return _mapped(_p(p), lambda q: (2 * R - q[0], q[1]), True)


def _g(p: dict) -> list[Contour]:
    """a's bowl with the long foot in place of its square bottom-right corner; a's counter."""
    S, R, c = p["S"], p["Rr"], p["corner"]
    C = (R, R - reference.O)  # a's bowl: its round bottom passes the baseline by O, the foot stays on it
    outer = _bowl_to_baseline(Pen((2 * R, C[1])), C, R)
    _foot_path(outer, 2 * R - _D, S, reference.FOOT_ARM * 2 * R, c)
    outer = outer.line_to((2 * R, C[1])).close()
    return [outer, _a(p)[1]]


def _box(x0: float, y0: float, x1: float, y1: float, c: float) -> Contour:
    return (Pen((x0, y1 - c)).round_corner((x0, y0), (x1, y0), c)
            .round_corner((x1, y0), (x1, y1), c)
            .round_corner((x1, y1), (x0, y1), c)
            .round_corner((x0, y1), (x0, y0), c)
            .close())


def _i(p: dict) -> list[Contour]:
    S, c = p["S"], p["corner"]
    return [_box(0, 0, S, _X, c), _box(0, _X + reference.dot_gap(S, p["opsz_h"]), S, _A, c)]


def _j(p: dict) -> list[Contour]:
    S, c = p["S"], p["corner"]
    jx = _D - S / 2 + 0.5
    hx = jx + S - _D
    stem = (Pen((jx + S, 0)).round_corner((jx + S, _X), (jx, _X), c)
            .round_corner((jx, _X), (jx, 0), c)
            .line_to((jx, 0))
            .arc((hx, 0), _D - S, 0, -90)
            .round_corner((0, -_D + S), (0, -_D), c)
            .round_corner((0, -_D), (hx, -_D), c)
            .line_to((hx, -_D))
            .arc((hx, 0), _D, -90, 0)
            .close())
    return [stem, _box(jx, _X + reference.dot_gap(S, p["opsz_h"]), jx + S, _A, c)]


def _f(p: dict) -> list[Contour]:
    return _mapped(_t(dict(p, tbar=p["fbar"])), lambda q: (q[0], _A - q[1]), True)


def _r(p: dict) -> list[Contour]:
    S, R, c = p["S"], p["R"], p["corner"]
    r = R - S
    w = R + S / 2 + p["tw_extra"]
    return [Pen((0, R)).round_corner((0, 0), (S, 0), c)
            .round_corner((S, 0), (S, R), c)
            .line_to((S, R))
            .arc((R, R), r, 180, 90)
            .round_corner((w, _X - S), (w, _X), c)
            .round_corner((w, _X), (R, _X), c)
            .line_to((R, _X))
            .arc((R, R), R, 90, 180)
            .close()]


def _s(p: dict) -> list[Contour]:
    """Two bowls (outer circles, inner ellipses) + waist + arms, all joined on tangents; only the arms' ends have
    corners."""
    S, c = p["S"], p["corner"]
    Ts = reference.K_SZ * reference._hthick(S)
    W = reference.S_WIDTH * 2 * p["Rr"]
    ro = (_X + Ts) / 4; rxi, ryi = ro - S, ro - Ts
    cu, cl = (ro, _X - ro), (W - ro, ro)
    return [(Pen((W - c, _X)).line_to((cu[0], _X))
             .arc(cu, ro, 90, 180).arc(cu, ro, 180, 270)
             .line_to((cl[0], 2 * ro - Ts))
             .arc(cl, rxi, 90, 0, ry=ryi).arc(cl, rxi, 0, -90, ry=ryi)
             .round_corner((0, Ts), (0, 0), c)
             .round_corner((0, 0), (cl[0], 0), c)
             .line_to((cl[0], 0))
             .arc(cl, ro, -90, 0).arc(cl, ro, 0, 90)
             .line_to((cu[0], 2 * ro))
             .arc(cu, rxi, -90, -180, ry=ryi).arc(cu, rxi, -180, -270, ry=ryi)
             .round_corner((W, _X - Ts), (W, _X), c)
             .round_corner((W, _X), (0, _X), c)
             .close())]


def _k(p: dict) -> list[Contour]:
    """Stem + arm + leg, straight edges: the arm and the leg leave the stem from one point (S, y0) on their lower
    edges; the leg's upper edge runs into the arm's lower edge (concave); the ends are cut level."""
    S, c = p["S"], p["corner"]
    k = reference.k_geometry(S)
    al, y0, T, xa, xl = k["al"], k["y0"], k["T"], k["xa"], k["xl"]
    ta, dv, cut = math.tan(al), T / math.cos(al), T / math.sin(al)
    crotch = (S + dv / (2 * ta), y0 + dv / 2)
    return [(Pen((0, _A - c)).round_corner((0, 0), (S, 0), c)
             .round_corner((S, 0), (S, y0), c)
             .line_to((S, y0))
             .round_corner((xl, 0), (xl + cut, 0), c)
             .round_corner((xl + cut, 0), crotch, c)
             .line_to(crotch)
             .round_corner((xa, _X), (xa - cut, _X), c)
             .round_corner((xa - cut, _X), (S, y0 + dv), c)
             .line_to((S, y0 + dv))
             .round_corner((S, _A), (0, _A), c)
             .round_corner((0, _A), (0, 0), c)
             .close())]


def _bend(p0: Point, v: Point, p1: Point, rad: float) -> tuple[Point, float]:
    """Centre of the centreline arc of radius rad rounding the bend at v (from p0 to p1), and the turn's sign (+1 left,
    -1 right)."""
    u, w = _unit(_sub(p0, v)), _unit(_sub(p1, v))
    ang = math.acos(max(-1.0, min(1.0, u[0] * w[0] + u[1] * w[1])))
    b = _unit((u[0] + w[0], u[1] + w[1]))
    d = rad / math.sin(ang / 2)
    din, dout = _unit(_sub(v, p0)), w
    return (v[0] + b[0] * d, v[1] + b[1] * d), (1 if din[0] * dout[1] - din[1] * dout[0] > 0 else -1)


def _offset(a: Point, b: Point, d: float) -> tuple[Point, Point]:
    """Segment a-b moved d to its right (negative: to its left)."""
    t = _unit(_sub(b, a))
    n = (t[1], -t[0])
    return (a[0] + n[0] * d, a[1] + n[1] * d), (b[0] + n[0] * d, b[1] + n[1] * d)


def _cross(a: tuple[Point, Point], b: tuple[Point, Point]) -> Point:
    """Intersection of the lines through segments a and b."""
    (p, q), (r, s) = a, b
    d1, d2 = _sub(q, p), _sub(s, r)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    t = ((r[0] - p[0]) * d2[1] - (r[1] - p[1]) * d2[0]) / den
    return (p[0] + t * d1[0], p[1] + t * d1[1])


def _tangent(center: Point, seg: tuple[Point, Point]) -> Point:
    """Foot of the perpendicular from center on the line through seg (the arc's tangent point)."""
    (p, q) = seg
    t = _unit(_sub(q, p))
    k = (center[0] - p[0]) * t[0] + (center[1] - p[1]) * t[1]
    return (p[0] + k * t[0], p[1] + k * t[1])


def _level(seg: tuple[Point, Point], y: float) -> Point:
    """Where the line through seg crosses the horizontal at y."""
    (p, q) = seg
    return (p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1]), y)


def _v(p: dict) -> list[Contour]:
    """Two strokes, level ends on the x-height, the bottom bend's round outer side touching the baseline; the inner
    sides meet at a point."""
    c = p["corner"]
    g = reference.vw_geometry("v", p["S"])
    T, rad, (a, v, b) = g["T"], g["rad"], g["pts"]
    C, _ = _bend(a, v, b, rad)
    s1o, s2o = _offset(a, v, T / 2), _offset(v, b, T / 2)  # right of travel: the outer (lower) sides
    s1i, s2i = _offset(a, v, -T / 2), _offset(v, b, -T / 2)
    t1, t2 = _tangent(C, s1o), _tangent(C, s2o)
    q = _cross(s1i, s2i)
    return [(Pen(q).round_corner(_level(s1i, _X), _level(s1o, _X), c)
             .round_corner(_level(s1o, _X), t1, c)
             .line_to(t1)
             .arc_to(t2, C, pieces=2)
             .round_corner(_level(s2o, _X), _level(s2i, _X), c)
             .round_corner(_level(s2i, _X), q, c)
             .line_to(q)
             .close())]


def _flat_bend(pen: Pen, C: Point, rho: float, t_in: Point, t_out: Point, c: float) -> Pen:
    """The outer side of a bend whose round (centre C, radius rho, from t_in to t_out) dips below the baseline and is cut
    there: arc, a fillet onto the baseline, the baseline, a fillet back onto the arc, arc. At c = 0 the fillets shrink
    to the arc's crossings with the baseline."""
    oy = c
    dx = math.sqrt((rho - c) ** 2 - (oy - C[1]) ** 2)
    k = rho / (rho - c)
    fl, fr = (C[0] - dx, oy), (C[0] + dx, oy)
    on_l = (C[0] + (fl[0] - C[0]) * k, C[1] + (fl[1] - C[1]) * k)
    on_r = (C[0] + (fr[0] - C[0]) * k, C[1] + (fr[1] - C[1]) * k)
    a_in, a_l, a_r, a_out = (_deg(q, C) for q in (t_in, on_l, on_r, t_out))
    a_l = a_l if a_l >= a_in else a_l + 360  # counter-clockwise round the bottom
    return (pen.line_to(t_in)
            .arc(C, rho, a_in, a_l, end=on_l, pieces=1)
            .arc_to((fl[0], 0), fl, pieces=1)
            .line_to((fr[0], 0))
            .arc_to(on_r, fr, pieces=1)
            .arc(C, rho, a_r, a_out if a_out >= a_r else a_out + 360, end=t_out, pieces=1))


def _w(p: dict) -> list[Contour]:
    """Four strokes: level ends on the x-height, the two bottom bends' round outer sides cut by the baseline (as the
    oracle clips them), the middle peak's round outer side touching the x-height; the inner sides meet at points."""
    c = p["corner"]
    g = reference.vw_geometry("w", p["S"])
    T, rad, P = g["T"], g["rad"], g["pts"]
    segs = list(zip(P, P[1:]))
    out_ = [_offset(a, b, T / 2) for a, b in segs]  # right of travel: lower sides of 1 and 3, lower sides of 2 and 4
    in_ = [_offset(a, b, -T / 2) for a, b in segs]
    rho = rad + T / 2
    C1, _ = _bend(P[0], P[1], P[2], rad)
    Cm, _ = _bend(P[1], P[2], P[3], rad)
    C3, _ = _bend(P[2], P[3], P[4], rad)
    q_peak_low = _cross(out_[1], out_[2])  # below the peak: the right sides cross (concave)
    q1, q3 = _cross(in_[0], in_[1]), _cross(in_[2], in_[3])  # above the bottom bends (concave)
    top = _level(in_[0], _X), _level(out_[0], _X)
    mid = ((top[0][0] + top[1][0]) / 2, _X)  # start on the first stroke's level end, between its two corners
    pen = Pen(mid).round_corner(top[1], _tangent(C1, out_[0]), c)
    _flat_bend(pen, C1, rho, _tangent(C1, out_[0]), _tangent(C1, out_[1]), c)
    pen.line_to(q_peak_low)
    _flat_bend(pen, C3, rho, _tangent(C3, out_[2]), _tangent(C3, out_[3]), c)
    (pen.round_corner(_level(out_[3], _X), _level(in_[3], _X), c)
        .round_corner(_level(in_[3], _X), q3, c)
        .line_to(q3)
        .line_to(_tangent(Cm, in_[2]))
        .arc_to(_tangent(Cm, in_[1]), Cm, pieces=2)
        .line_to(q1)
        .round_corner(top[0], top[1], c)
        .line_to(mid))
    return [pen.close()]


def _x(p: dict) -> list[Contour]:
    """Two crossing strokes with level ends: eight end corners (fillets), four crossings (concave)."""
    S, c = p["S"], p["corner"]
    g = reference.x_geometry(S)
    tx, W = g["tx"], g["W"]
    b1l, b1r = ((0, _X), (W - 2 * tx, 0)), ((2 * tx, _X), (W, 0))  # band 1, top left to bottom right
    b2l, b2r = ((W - 2 * tx, _X), (0, 0)), ((W, _X), (2 * tx, 0))  # band 2, top right to bottom left
    q_left, q_bottom, q_right, q_top = _cross(b1l, b2l), _cross(b2r, b1l), _cross(b1r, b2r), _cross(b2l, b1r)
    return [(Pen(q_top).round_corner((2 * tx, _X), (0, _X), c)
             .round_corner((0, _X), q_left, c)
             .line_to(q_left)
             .round_corner((0, 0), (2 * tx, 0), c)
             .round_corner((2 * tx, 0), q_bottom, c)
             .line_to(q_bottom)
             .round_corner((W - 2 * tx, 0), (W, 0), c)
             .round_corner((W, 0), q_right, c)
             .line_to(q_right)
             .round_corner((W, _X), (W - 2 * tx, _X), c)
             .round_corner((W - 2 * tx, _X), q_top, c)
             .line_to(q_top)
             .close())]


def _z(p: dict) -> list[Contour]:
    """One stroke: top bar, diagonal, bottom bar (thickness 0.85 H); each bend's outer side a round (centreline radius
    0.35 x the stroke, + half the stroke), its inner side a point; the ends cut vertically at x = 0 and Z_WIDTH."""
    c = p["corner"]
    T = reference.K_SZ * reference._hthick(p["S"]); W = reference.Z_WIDTH; rad = reference.BEND * T
    P = [(-5, _X - T / 2), (W, _X - T / 2), (0, T / 2), (W + 5, T / 2)]
    s0, s1, s2 = list(zip(P, P[1:]))
    C1, _ = _bend(*P[0:3], rad)
    C2, _ = _bend(*P[1:4], rad)
    r0, r1, r2 = (_offset(a, b, T / 2) for a, b in (s0, s1, s2))  # right of travel
    l0, l1, l2 = (_offset(a, b, -T / 2) for a, b in (s0, s1, s2))
    q1, q2 = _cross(r0, r1), _cross(l1, l2)
    return [(Pen((0, _X - T / 2)).round_corner((0, _X - T), q1, c)
             .line_to(q1)
             .line_to(_tangent(C2, r1))
             .arc_to(_tangent(C2, r2), C2, pieces=2)
             .round_corner((W, 0), (W, T), c)
             .round_corner((W, T), q2, c)
             .line_to(q2)
             .line_to(_tangent(C1, l1))
             .arc_to(_tangent(C1, l0), C1, pieces=2)
             .round_corner((0, _X), (0, _X - T), c)
             .line_to((0, _X - T / 2))
             .close())]


_GLYPH = dict(b=_b, e=_e, t=_t, l=_l, a=_a, c=_c, d=_d, f=_f, g=_g, h=_h, i=_i, j=_j, k=_k, m=_m, n=_n, o=_o, p=_p,
              q=_q, r=_r, s=_s, u=_u, v=_v, w=_w, x=_x, y=_y, z=_z)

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
    units; negative = down) as in `reference.params`; the point structure does not depend on it either. Figures and
    symbols (glyph names, `symbols.NAMES`, and the tabular figures) come from `symbols` and do not follow `ebar`."""
    if ch not in _GLYPH:
        return symbols.contours(ch, S, opsz_h, round)
    out = _GLYPH[ch](dict(full_params(S, opsz_h, round, ebar), opsz_h=opsz_h))
    if ch in reference.DROPPED:  # a ring letter built on the baseline, drawn O lower (reference._drop)
        out = _mapped(out, lambda q: (q[0], q[1] - reference.O), False)
    return out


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
