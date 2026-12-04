"""Font outlines as Bezier contours whose point structure is the same at every master.

Drawing units like `reference`: y up, baseline 0, ascender 365, glyph box left x = 0.
Orientation follows PostScript/UFO in y-up coordinates: outer contours counter-clockwise,
counters (holes) clockwise.

A `Contour` is a closed list of segments; its start point is the end point of its last segment.
Every convex corner that the oracle rounds becomes a fillet of radius `params["corner"]`, kept
as a curve segment however small, so the segment sequence never depends on the weight or size.
Concave corners stay sharp.
"""
import math

from shapely.geometry import LinearRing, Polygon
from shapely.ops import unary_union

from .reference import full_params

Point = tuple[float, float]
Segment = tuple[str, tuple[Point, ...]]  # ("line", (p,)) or ("curve", (c1, c2, p))
Contour = list[Segment]

_EPS = 1e-6


def _sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def _unit(v: Point) -> Point:
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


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
            end: Point | None = None) -> "Pen":
        """Elliptical arc around `center` from parametric angle a0 to a1 (degrees; a1 < a0 runs clockwise).

        The current point must lie at angle a0. The sweep is cut into equal pieces of at most 90 degrees,
        each one cubic with handles 4/3 tan(piece / 4) times the radius (0.5523 r for a quarter).
        `end`, if given, replaces the computed final point exactly.
        """
        ry = rx if ry is None else ry
        cx, cy = center
        n = max(1, math.ceil(abs(a1 - a0) / 90 - _EPS))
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

    def arc_to(self, end: Point, center: Point) -> "Pen":
        """Circular arc from the current point to `end` around `center`, the short way (sweep < 180 degrees)."""
        r = math.hypot(*_sub(self.cur, center))
        assert abs(math.hypot(*_sub(end, center)) - r) < 1e-6 * max(1.0, r), "end is not on the circle"
        a0 = math.degrees(math.atan2(self.cur[1] - center[1], self.cur[0] - center[0]))
        a1 = math.degrees(math.atan2(end[1] - center[1], end[0] - center[0]))
        sweep = (a1 - a0 + 180) % 360 - 180
        return self.arc(center, r, a0, a0 + sweep, end=end)

    def round_corner(self, corner: Point, toward: Point, radius: float) -> "Pen":
        """Line toward `corner`, then a circular fillet tangent to both edges instead of the corner itself.

        The incoming edge runs from the current point to `corner`; the outgoing edge runs from `corner`
        toward `toward`. Works for any line-line angle; for a right angle the fillet is a quarter circle.
        """
        u = _unit(_sub(corner, self.cur))
        v = _unit(_sub(toward, corner))
        turn = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        t = radius * math.tan(abs(turn) / 2)
        t1 = (corner[0] - u[0] * t, corner[1] - u[1] * t)
        t2 = (corner[0] + v[0] * t, corner[1] + v[1] * t)
        side = 1 if turn > 0 else -1  # centre lies on the inside of the turn: left of u for a left turn
        center = (t1[0] - side * u[1] * radius, t1[1] + side * u[0] * radius)
        return self.line_to(t1).arc_to(t2, center)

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


_GLYPH = dict(b=_b, l=_l, t=_t)


def glyph_contours(ch: str, S: float, opsz_h: float | None = None) -> list[Contour]:
    """Contours of one glyph at weight S and optical size opsz_h, in drawing units (y up, box left x = 0)."""
    return _GLYPH[ch](full_params(S, opsz_h))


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
    """The contour as a closed polyline (each curve cut into `steps` straight pieces)."""
    cur = contour[-1][1][-1]
    pts = []
    for kind, seg in contour:
        pts.extend([seg[0]] if kind == "line" else _cubic(cur, *seg, steps))
        cur = seg[-1]
    return pts


def signed_area(contour: Contour) -> float:
    """Shoelace area of the flattened contour: positive = counter-clockwise (y up)."""
    pts = flatten(contour)
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))


def to_polygon(contours: list[Contour]) -> Polygon:
    """Ink as a shapely polygon: counter-clockwise contours fill, clockwise contours cut holes in them."""
    rings = [LinearRing(flatten(c)) for c in contours]
    outers = [Polygon(r) for r, c in zip(rings, contours) if signed_area(c) > 0]
    holes = [Polygon(r) for r, c in zip(rings, contours) if signed_area(c) <= 0]
    return unary_union(outers).difference(unary_union(holes))
