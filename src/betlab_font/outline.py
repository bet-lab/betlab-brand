"""Analytic outlines for glyphs built from lines and circular (or axis-aligned elliptic) arcs.

The figures and symbols (`symbols.py`) are defined as boolean combinations of parts whose edges are lines and arcs:
boxes, polygons, discs, rings, pies, stadiums and strokes (a centreline of straight pieces and arcs, with bends of a
given radius, offset to a thickness). One definition gives both versions of a glyph:

- the oracle: the parts drawn as dense polygons (arcs every ARC_STEP), combined with shapely, and rounded the way the
  lowercase oracle is (an opening by the corner radius, `reference._open`);
- the contours: the same combination traced back to its analytic edges. Every vertex of the combined polygon lies on
  one of the parts' edges; consecutive vertices on the same edge form a run, and the point where two runs meet is
  solved exactly on both edges (a tangent point where they meet smoothly). Every convex corner gets a fillet of the
  corner radius (line, circle or both, tangent to each), a curve kept even at radius 0, so the point structure does not
  depend on the corner rounding. Arcs come out as a fixed number of cubic pieces, set once per run at the canonical
  location (S 54, the normal cut), so every master has the same point structure.

Drawing units, y up. Contours follow `contours.Contour`: outer counter-clockwise, counters clockwise.
"""
import math

import numpy as np
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient

ARC_STEP = math.radians(0.5)  # sampling of arcs for the polygons (sagitta 1e-5 r)
TOL = 0.05  # a polygon vertex or chord midpoint this close to an edge lies on it
TINY = 0.4  # runs shorter than this (sampling and overlap noise) merge into a neighbour
SMOOTH = math.radians(2.0)  # junctions turning less than this are smooth: no corner
PIECE = math.radians(85.0)  # arcs are cut into pieces of at most this sweep (at the canonical location)


def _unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


class Line:
    kind = "line"

    def __init__(self, p0, p1):
        self.p0, self.p1 = (float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))
        self.d = (self.p1[0] - self.p0[0], self.p1[1] - self.p0[1])
        self.len2 = self.d[0] ** 2 + self.d[1] ** 2

    def point(self, t):
        return (self.p0[0] + t * self.d[0], self.p0[1] + t * self.d[1])

    def deriv(self, t):
        return self.d

    def project(self, p):
        return ((p[0] - self.p0[0]) * self.d[0] + (p[1] - self.p0[1]) * self.d[1]) / self.len2

    def dist(self, xs, ys):
        """Distance of points to the segment (vectorized)."""
        t = np.clip(((xs - self.p0[0]) * self.d[0] + (ys - self.p0[1]) * self.d[1]) / self.len2, 0.0, 1.0)
        return np.hypot(xs - (self.p0[0] + t * self.d[0]), ys - (self.p0[1] + t * self.d[1]))


class Arc:
    """Arc of the ellipse centre c, radii rx, ry (a circle when equal), parameter angles a0 .. a1 (radians, signed)."""
    kind = "arc"

    def __init__(self, c, rx, ry, a0, a1):
        self.c, self.rx, self.ry = (float(c[0]), float(c[1])), float(rx), float(ry)
        self.a0, self.a1 = float(a0), float(a1)
        self.circle = abs(self.rx - self.ry) < 1e-12

    def point(self, t):
        return (self.c[0] + self.rx * math.cos(t), self.c[1] + self.ry * math.sin(t))

    def deriv(self, t):
        return (-self.rx * math.sin(t), self.ry * math.cos(t))

    def project(self, p):
        t = math.atan2((p[1] - self.c[1]) / self.ry, (p[0] - self.c[0]) / self.rx)
        if not self.circle:  # a few Newton steps on the squared distance
            for _ in range(8):
                q, d = self.point(t), self.deriv(t)
                dd = (-self.rx * math.cos(t), -self.ry * math.sin(t))
                f = (q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]
                g = d[0] ** 2 + d[1] ** 2 + (q[0] - p[0]) * dd[0] + (q[1] - p[1]) * dd[1]
                if abs(g) < 1e-12:
                    break
                t -= f / g
        return t

    def _in_range(self, t):
        lo, hi = min(self.a0, self.a1), max(self.a0, self.a1)
        if hi - lo >= 2 * math.pi - 1e-9:
            return np.ones_like(t, dtype=bool)
        return np.mod(t - lo, 2 * math.pi) <= (hi - lo) + 1e-9

    def dist(self, xs, ys):
        if self.circle:
            t = np.arctan2(ys - self.c[1], xs - self.c[0])
            d = np.abs(np.hypot(xs - self.c[0], ys - self.c[1]) - self.rx)
        else:  # first-order distance to the ellipse
            u, v = (xs - self.c[0]) / self.rx, (ys - self.c[1]) / self.ry
            t = np.arctan2(v, u)
            px, py = self.c[0] + self.rx * np.cos(t), self.c[1] + self.ry * np.sin(t)
            d = np.hypot(xs - px, ys - py)
        ends = np.minimum(np.hypot(xs - self.point(self.a0)[0], ys - self.point(self.a0)[1]),
                          np.hypot(xs - self.point(self.a1)[0], ys - self.point(self.a1)[1]))
        return np.where(self._in_range(t), d, ends)


class Kit:
    """Collects the edges of one glyph's parts and makes their polygons."""

    def __init__(self):
        self.edges = []
        self.tf = (1, 1, 0.0, 0.0)  # (sx, sy, dx, dy): every part drawn at (sx x + dx, sy y + dy)

    def _map(self, piece):
        sx, sy, dx, dy = self.tf
        if (sx, sy, dx, dy) == (1, 1, 0.0, 0.0):
            return piece
        m = lambda p: (sx * p[0] + dx, sy * p[1] + dy)  # noqa: E731
        if piece[0] == "line":
            return ("line", m(piece[1]), m(piece[2]))
        _, c, rx, ry, a0, a1 = piece
        f = (lambda a: a) if (sx, sy) == (1, 1) else (lambda a: math.pi - a) if (sx, sy) == (-1, 1) else \
            (lambda a: -a) if (sx, sy) == (1, -1) else (lambda a: a + math.pi)
        return ("arc", m(c), rx, ry, f(a0), f(a1))

    # -- loops: a loop is a list of pieces ("line", a, b) / ("arc", c, rx, ry, a0, a1), each ending where the next
    #    starts; the polygon gets every piece's samples, the kit every piece's edge.
    def _pts(self, piece):
        if piece[0] == "line":
            if math.dist(piece[1], piece[2]) > 1e-9:
                self.edges.append(Line(piece[1], piece[2]))
            return [tuple(piece[1])]
        _, c, rx, ry, a0, a1 = piece
        e = Arc(c, rx, ry, a0, a1)
        self.edges.append(e)
        n = max(2, math.ceil(abs(a1 - a0) / ARC_STEP))
        return [e.point(a0 + (a1 - a0) * i / n) for i in range(n)]

    def loop(self, pieces):
        pts = []
        for pc in pieces:
            pts += self._pts(self._map(pc))
        return pts

    def polygon(self, *loops):
        rings = [self.loop(lp) for lp in loops]
        pg = Polygon(rings[0], rings[1:])
        return pg if pg.is_valid else pg.buffer(0)

    # -- parts
    def box(self, x0, y0, x1, y1):
        return self.polygon([("line", (x0, y0), (x1, y0)), ("line", (x1, y0), (x1, y1)),
                             ("line", (x1, y1), (x0, y1)), ("line", (x0, y1), (x0, y0))])

    def poly(self, pts):
        return self.polygon([("line", a, b) for a, b in zip(pts, pts[1:] + pts[:1])])

    def disc(self, c, r, ry=None):
        ry = r if ry is None else ry
        return self.polygon([("arc", c, r, ry, 0.0, 2 * math.pi)])

    def ring(self, c, ro, ri, ri_y=None):
        ri_y = ri if ri_y is None else ri_y
        return self.polygon([("arc", c, ro, ro, 0.0, 2 * math.pi)], [("arc", c, ri, ri_y, 0.0, -2 * math.pi)])

    def pie(self, c, r, a0, a1):
        p0 = (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))
        p1 = (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1))
        return self.polygon([("line", c, p0), ("arc", c, r, r, a0, a1), ("line", p1, c)])

    def stadium(self, cx, y0, y1, r):
        """Two half circles of radius r (bottom centred (cx, y0 + r), top (cx, y1 - r)) and straight sides."""
        lo, hi = y0 + r, y1 - r
        return self.polygon(stadium_loop(cx, lo, hi, r))

    def stroke(self, pts, T, rads=0.0):
        """Polyline centreline of thickness T, flat caps; interior vertex i bends on a centreline arc of radius
        rads[i] (outer radius rad + T/2; inner rad - T/2, or the inner offset lines' corner when that is negative)."""
        return self.polygon(stroke_loop(pts, T, rads))

    def path_band(self, segs, T):
        """Like path_stroke for a path that crosses itself: the union of one band per segment."""
        g = None
        for sg in segs:
            if sg[0] == "line":  # lines reach 0.02 into their neighbours, so no seam is left between the bands
                d = _unit((sg[2][0] - sg[1][0], sg[2][1] - sg[1][1]))
                sg = ("line", (sg[1][0] - 0.02 * d[0], sg[1][1] - 0.02 * d[1]), (sg[2][0] + 0.02 * d[0], sg[2][1] + 0.02 * d[1]))
            band = self.polygon(path_loop([sg], T))
            g = band if g is None else g.union(band)
        return g

    def path_stroke(self, segs, T):
        """Tangent-continuous centreline of ("line", a, b) and ("arc", c, r, a0, a1) segments, thickness T, flat caps."""
        return self.polygon(path_loop(segs, T))

    # -- tracing back
    def outline(self, geom, corner, pieces=None):
        """Contours of `geom` (a polygon combined from this kit's parts) with fillets of radius `corner` at every
        convex corner. `pieces`: arc piece counts per run, as returned at the canonical location (None: set them
        here). Returns (contours, pieces)."""
        polys = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
        rings = []
        for pg in polys:
            if pg.is_empty:
                continue
            pg = orient(pg, 1.0)
            rings += [list(pg.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in pg.interiors]
        traced = [self._runs(r) for r in rings]
        traced.sort(key=lambda runs: min(r["e"] for r in runs))
        contours, out_pieces = [], []
        for k, runs in enumerate(traced):
            want = None if pieces is None else pieces[k]
            seg, used = _emit(self, runs, corner, want)
            contours.append(seg)
            out_pieces.append(used)
        if pieces is not None and len(pieces) != len(traced):
            raise ValueError(f"{len(traced)} contours, the canonical outline has {len(pieces)}")
        return contours, out_pieces

    def _label(self, pts):
        """Edge index of every segment pts[i] -> pts[i + 1]."""
        a = np.array(pts)
        b = np.roll(a, -1, axis=0)
        m = (a + b) / 2
        cost = np.full((len(self.edges), len(a)), np.inf)
        for k, e in enumerate(self.edges):
            cost[k] = np.maximum(np.maximum(e.dist(a[:, 0], a[:, 1]), e.dist(b[:, 0], b[:, 1])), e.dist(m[:, 0], m[:, 1]))
        lab = np.argmin(cost, axis=0)
        worst = cost[lab, np.arange(len(a))].max()
        if worst > TOL:
            i = int(np.argmax(cost[lab, np.arange(len(a))]))
            raise ValueError(f"outline segment {pts[i]} -> {pts[(i + 1) % len(pts)]} lies on no edge ({worst:.3f})")
        return lab, cost

    def _runs(self, pts):
        lab, cost = self._label(pts)
        n = len(pts)
        seglen = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
        # run-length encode around the ring, then merge tiny runs into a neighbour until none is left
        while True:
            starts = [i for i in range(n) if lab[i] != lab[i - 1]]
            if not starts:  # a whole circle (or ellipse): one closed run
                return [{"e": int(lab[0]), "pts": list(pts) + [pts[0]], "closed": True}]
            runs = []
            for j, s in enumerate(starts):
                e = starts[(j + 1) % len(starts)]
                idx = list(range(s, e if e > s else e + n))
                runs.append([i % n for i in idx])
            lengths = [sum(seglen[i] for i in r) for r in runs]
            k = min(range(len(runs)), key=lambda j: lengths[j])
            if lengths[k] >= TINY or len(runs) <= 2:
                break
            prev, nxt = runs[k - 1], runs[(k + 1) % len(runs)]
            cands = {int(lab[prev[0]]), int(lab[nxt[0]])}
            best = min(cands, key=lambda e: max(cost[e, i] for i in runs[k]))
            for i in runs[k]:
                lab[i] = best
        out = []
        for r in runs:
            e = int(lab[r[0]])
            out.append({"e": e, "pts": [pts[i] for i in r] + [pts[(r[-1] + 1) % n]]})
        return self._merge_collinear(out)

    def _same_curve(self, a, b):
        """Whether edges a and b lie on one line or one circle (parts sharing a side)."""
        ea, eb = self.edges[a], self.edges[b]
        if ea.kind != eb.kind:
            return False
        if ea.kind == "line":
            u = _unit(ea.d)
            return (abs(_cross(u, _unit(eb.d))) < 1e-9
                    and abs(_cross(u, (eb.p0[0] - ea.p0[0], eb.p0[1] - ea.p0[1]))) < 1e-7)
        return (math.dist(ea.c, eb.c) < 1e-7 and abs(ea.rx - eb.rx) < 1e-7 and abs(ea.ry - eb.ry) < 1e-7)

    def _merge_collinear(self, runs):
        """Neighbouring runs on one line (or one circle) are one run, on the lower edge index."""
        changed = True
        while changed and len(runs) > 1:
            changed = False
            for i in range(len(runs)):
                j = (i + 1) % len(runs)
                if i != j and self._same_curve(runs[i]["e"], runs[j]["e"]):
                    merged = {"e": min(runs[i]["e"], runs[j]["e"]), "pts": runs[i]["pts"] + runs[j]["pts"][1:]}
                    runs = [r for k, r in enumerate(runs) if k not in (i, j)]
                    runs.insert(min(i, j) if j != 0 else len(runs), merged)
                    changed = True
                    break
        if len(runs) == 1 and self.edges[runs[0]["e"]].kind == "arc":
            runs[0]["closed"] = True
        return runs


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _tangent_point(e1, e2, guess):
    """Where two curves meeting smoothly touch: line-circle, circle-circle, line-ellipse (axis-aligned line)."""
    if e1.kind == "line" and e2.kind == "line":
        return guess
    if e1.kind == "arc" and e2.kind == "line":
        e1, e2 = e2, e1
    if e1.kind == "line":
        a = e2
        if a.circle:
            t = e1.project(a.c)
            return e1.point(t)
        t = a.project(guess)  # ellipse: the extreme of the signed distance to the line, by Newton
        n = _unit((-e1.d[1], e1.d[0]))
        for _ in range(30):
            d = a.deriv(t)
            dd = (-a.rx * math.cos(t), -a.ry * math.sin(t))
            f, g = _dot(d, n), _dot(dd, n)
            if abs(g) < 1e-14:
                break
            t -= f / g
        return a.point(t)
    if e1.circle and e2.circle:
        v = (e2.c[0] - e1.c[0], e2.c[1] - e1.c[1])
        u = _unit(v)
        cands = [(e1.c[0] + s * e1.rx * u[0], e1.c[1] + s * e1.rx * u[1]) for s in (1, -1)]
        return min(cands, key=lambda q: math.dist(q, guess))
    raise ValueError("smooth junction of two ellipses")


def _solve(e1, e2, guess, reach=2.0):
    """Intersection of two curves near guess (Newton on e1(s) = e2(t)), at most `reach` from it."""
    s, t = e1.project(guess), e2.project(guess)
    for _ in range(50):
        p, q = e1.point(s), e2.point(t)
        fx, fy = p[0] - q[0], p[1] - q[1]
        if math.hypot(fx, fy) < 1e-11:
            break
        a, b = e1.deriv(s), e2.deriv(t)
        det = -a[0] * b[1] + a[1] * b[0]
        if abs(det) < 1e-14:
            break
        ds = (-fx * b[1] + b[0] * fy) / det  # Cramer on [a, -b] (ds, dt) = (fx, fy)
        dt = (a[0] * fy - a[1] * fx) / det
        s, t = s - ds, t - dt
    p = e1.point(s)
    if math.dist(p, guess) > reach or math.dist(p, e2.point(t)) > 1e-6:
        raise ValueError(f"no intersection near {guess}")
    return p


def _junction(e1, e2, guess):
    """The exact point where run on e1 hands over to run on e2, near guess."""
    t1, t2 = _unit(e1.deriv(e1.project(guess))), _unit(e2.deriv(e2.project(guess)))
    if abs(_cross(t1, t2)) < math.sin(SMOOTH):
        return _tangent_point(e1, e2, guess)
    return _solve(e1, e2, guess)


class _Run:
    """A run on one edge in travel direction: a line from p to q, or an arc of parameter t0 .. t1 (signed)."""

    def __init__(self, edge, pts):
        self.edge = edge
        self.pts = pts
        if edge.kind == "arc":
            ts = [edge.project(p) for p in pts]
            sweep = sum(_wrap(b - a) for a, b in zip(ts, ts[1:]))
            self.sweep_hint = sweep

    def set_ends(self, p, q):
        self.p, self.q = p, q
        if self.edge.kind == "arc":
            t0 = self.edge.project(p)
            t1 = self.edge.project(q)
            s = _wrap(t1 - t0)
            # the branch nearest the sampled sweep
            k = round((self.sweep_hint - s) / (2 * math.pi))
            self.t0, self.t1 = t0, t0 + s + 2 * math.pi * k

    def tangent(self, at_end):
        e = self.edge
        if e.kind == "line":
            return _unit(e.d) if _dot(e.d, (self.q[0] - self.p[0], self.q[1] - self.p[1])) >= 0 else _unit((-e.d[0], -e.d[1]))
        t = self.t1 if at_end else self.t0
        d = _unit(e.deriv(t))
        return d if self.t1 >= self.t0 else (-d[0], -d[1])

    def offset_curve(self, c):
        """The curve at distance c on the left of travel (the ink side): a Line or a circle Arc."""
        e = self.edge
        if e.kind == "line":
            d = _unit((self.q[0] - self.p[0], self.q[1] - self.p[1])) if math.dist(self.p, self.q) > 1e-12 else _unit(e.d)
            n = (-d[1], d[0])
            return Line((self.p[0] + n[0] * c, self.p[1] + n[1] * c), (self.q[0] + n[0] * c, self.q[1] + n[1] * c)), n
        if not e.circle:
            raise ValueError("fillet on an elliptic arc")
        ccw = self.t1 >= self.t0  # travelling counter-clockwise the centre is on the left
        r = e.rx - c if ccw else e.rx + c
        return Arc(e.c, r, r, 0.0, 2 * math.pi), None

    def foot(self, f):
        e = self.edge
        if e.kind == "line":
            return e.point(e.project(f))
        u = _unit((f[0] - e.c[0], f[1] - e.c[1]))
        return (e.c[0] + u[0] * e.rx, e.c[1] + u[1] * e.rx)

    def length(self):
        if self.edge.kind == "line":
            return math.dist(self.p, self.q)
        return abs(self.t1 - self.t0) * max(self.edge.rx, self.edge.ry)


def _fillet(r_in, r_out, P, c):
    """Fillet of radius c at the convex corner P from run r_in to run r_out: (start, centre, end)."""
    o1, _ = r_in.offset_curve(c)
    o2, _ = r_out.offset_curve(c)
    t1, t2 = r_in.tangent(True), r_out.tangent(False)
    n1, n2 = (-t1[1], t1[0]), (-t2[1], t2[0])
    g = (P[0] + (n1[0] + n2[0]) * c, P[1] + (n1[1] + n2[1]) * c)
    F = _solve(o1, o2, g, reach=20 * c + 5)
    return r_in.foot(F), F, r_out.foot(F)


def _arc_segments(edge, t0, t1, n, end):
    """n cubic pieces of the (elliptic) arc from parameter t0 to t1; the last ends exactly at `end`."""
    out = []
    step = (t1 - t0) / n
    k = 4 / 3 * math.tan(step / 4)
    for i in range(n):
        a, b = t0 + i * step, t0 + (i + 1) * step
        p0, p1 = edge.point(a), edge.point(b)
        d0, d1 = edge.deriv(a), edge.deriv(b)
        c1 = (p0[0] + k * d0[0], p0[1] + k * d0[1])
        c2 = (p1[0] - k * d1[0], p1[1] - k * d1[1])
        out.append(("curve", (c1, c2, end if i == n - 1 else p1)))
    return out


def _circle_segment(F, c, p, q):
    """One cubic for the fillet arc of centre F, radius c, from p to q (turning left)."""
    if c <= 0:
        return ("curve", (p, p, p))
    a0 = math.atan2(p[1] - F[1], p[0] - F[0])
    a1 = math.atan2(q[1] - F[1], q[0] - F[0])
    s = (a1 - a0) % (2 * math.pi)
    k = 4 / 3 * math.tan(s / 4)
    c1 = (p[0] - k * (p[1] - F[1]), p[1] + k * (p[0] - F[0]))
    c2 = (q[0] + k * (q[1] - F[1]), q[1] - k * (q[0] - F[0]))
    return ("curve", (c1, c2, q))


def _emit(kit, runs, corner, want):
    """Bezier contour of one ring's runs; `want` the arc piece counts per run (None: choose them)."""
    if runs[0].get("closed"):
        e = kit.edges[runs[0]["e"]]
        if e.kind != "arc":
            raise ValueError("a closed run must be an arc")
        pts = runs[0]["pts"]
        ts = [e.project(q) for q in pts]
        sign = 1 if sum(_wrap(b - a) for a, b in zip(ts, ts[1:])) > 0 else -1
        t0 = min(e.a0, e.a1)
        n = want[0] if want is not None else 4
        start = e.point(t0)
        return _arc_segments(e, t0, t0 + sign * 2 * math.pi, n, start), [n]
    m = len(runs)
    R = [_Run(kit.edges[r["e"]], r["pts"]) for r in runs]
    P = [_junction(R[i].edge, R[(i + 1) % m].edge, runs[i]["pts"][-1]) for i in range(m)]  # end of run i
    for i in range(m):
        R[i].set_ends(P[i - 1], P[i])
    # corners: smooth, concave (sharp) or convex (fillet)
    kinds, fil = [], []
    for i in range(m):
        a, b = R[i].tangent(True), R[(i + 1) % m].tangent(False)
        turn = math.atan2(_cross(a, b), _dot(a, b))
        if abs(turn) < SMOOTH:
            kinds.append("smooth"); fil.append(None)
        elif turn < 0:
            kinds.append("concave"); fil.append(None)
        else:
            kinds.append("convex")
            fil.append(_fillet(R[i], R[(i + 1) % m], P[i], corner) if corner > 0 else (P[i], P[i], P[i]))
    starts = [fil[i - 1][2] if kinds[i - 1] == "convex" else P[i - 1] for i in range(m)]
    ends = [fil[i][0] if kinds[i] == "convex" else P[i] for i in range(m)]
    for i in range(m):
        old = (R[i].p, R[i].q)
        R[i].set_ends(starts[i], ends[i])
        # a fillet must stay inside its run (no fillet larger than the edge it rounds)
        if R[i].edge.kind == "line":
            d = (old[1][0] - old[0][0], old[1][1] - old[0][1])
            if _dot((ends[i][0] - starts[i][0], ends[i][1] - starts[i][1]), d) < -1e-6:
                raise ValueError(f"fillets overlap on the run from {old[0]} to {old[1]}")
        elif (R[i].t1 - R[i].t0) * R[i].sweep_hint < -1e-9:
            raise ValueError(f"fillets overlap on the arc run from {old[0]} to {old[1]}")
    # runs on one edge (a bar crossed by stems) share y up to rounding noise: compare it rounded, then x
    first = min(range(m), key=lambda i: (runs[i]["e"], round(R[i].p[1], 6), round(R[i].p[0], 6)))
    order = [(first + j) % m for j in range(m)]
    seg, used = [], []
    for j, i in enumerate(order):
        r = R[i]
        if r.edge.kind == "line":
            seg.append(("line", (r.q,)))
            used.append(0)
        else:
            n = want[j] if want is not None else max(1, math.ceil(abs(r.t1 - r.t0) / PIECE - 1e-9))
            seg += _arc_segments(r.edge, r.t0, r.t1, n, r.q)
            used.append(n)
        if kinds[i] == "convex":
            a, F, b = fil[i]
            seg.append(_circle_segment(F, corner, a, b))
    if want is not None and len(want) != len(order):
        raise ValueError(f"{len(order)} runs, the canonical outline has {len(want)}")
    if want is not None and any((w == 0) != (u == 0) for w, u in zip(want, used)):
        raise ValueError("runs differ in kind from the canonical outline")
    return seg, used


# ---------------------------------------------------------------- loops of the parts
def stadium_loop(cx, lo, hi, r):
    return [("arc", (cx, lo), r, r, math.pi, 2 * math.pi), ("line", (cx + r, lo), (cx + r, hi)),
            ("arc", (cx, hi), r, r, 0.0, math.pi), ("line", (cx - r, hi), (cx - r, lo))]


def _bend(prev, v, nxt, rad):
    """Tangent points and centre of the centreline arc of radius rad at vertex v (prev -> v -> nxt), and the turn
    (+1 left, -1 right)."""
    u = _unit((prev[0] - v[0], prev[1] - v[1]))
    w = _unit((nxt[0] - v[0], nxt[1] - v[1]))
    ang = math.acos(max(-1.0, min(1.0, _dot(u, w))))
    t = rad / math.tan(ang / 2)
    a = (v[0] + u[0] * t, v[1] + u[1] * t)
    b = (v[0] + w[0] * t, v[1] + w[1] * t)
    bis = _unit((u[0] + w[0], u[1] + w[1]))
    d = rad / math.sin(ang / 2)
    c = (v[0] + bis[0] * d, v[1] + bis[1] * d)
    din = _unit((v[0] - prev[0], v[1] - prev[1]))
    turn = 1 if _cross(din, w) > 0 else -1
    return a, b, c, turn


def centreline(pts, rads=0.0):
    """Polyline with bends -> tangent-continuous segments ("line", a, b) / ("arc", c, r, a0, a1)."""
    n = len(pts)
    rads = [rads] * (n - 2) if not isinstance(rads, (list, tuple)) else list(rads)
    segs, cur = [], pts[0]
    for i in range(1, n - 1):
        rad = rads[i - 1]
        if rad <= 0:
            segs.append(("line", cur, pts[i]))
            cur = pts[i]
            continue
        a, b, c, turn = _bend(pts[i - 1], pts[i], pts[i + 1], rad)
        segs.append(("line", cur, a))
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        sweep = _wrap(a1 - a0)
        segs.append(("arc", c, rad, a0, a0 + sweep))
        cur = b
    segs.append(("line", cur, pts[-1]))
    return segs


def stroke_loop(pts, T, rads=0.0):
    return path_loop(centreline(pts, rads), T)


def _seg_dir(s, at_end):
    if s[0] == "line":
        return _unit((s[2][0] - s[1][0], s[2][1] - s[1][1]))
    _, c, r, a0, a1 = s
    t = a1 if at_end else a0
    d = (-math.sin(t), math.cos(t))
    return d if a1 >= a0 else (-d[0], -d[1])


def _seg_pt(s, at_end):
    if s[0] == "line":
        return s[2] if at_end else s[1]
    _, c, r, a0, a1 = s
    t = a1 if at_end else a0
    return (c[0] + r * math.cos(t), c[1] + r * math.sin(t))


def _side(segs, h):
    """Offset of the centreline at signed distance h (+ left of travel): pieces, with a sharp corner where an arc's
    offset radius would be negative (the neighbouring offset lines meet)."""
    out = []
    for s in segs:
        if s[0] == "line":
            d = _seg_dir(s, False)
            n = (-d[1], d[0])
            out.append(["line", (s[1][0] + n[0] * h, s[1][1] + n[1] * h), (s[2][0] + n[0] * h, s[2][1] + n[1] * h)])
        else:
            _, c, r, a0, a1 = s
            ccw = a1 >= a0
            rr = r - h if ccw else r + h  # the left side of a counter-clockwise arc is towards its centre
            if rr > 1e-9:
                out.append(["arc", c, rr, rr, a0, a1])
            else:
                out.append(["sharp"])
    # resolve sharp corners: the neighbouring lines meet
    res = []
    for i, pc in enumerate(out):
        if pc[0] != "sharp":
            res.append(pc)
            continue
        prev, nxt = res[-1], out[i + 1]
        if prev[0] == "line" and nxt[0] == "line":
            p = _line_cross(prev[1], prev[2], nxt[1], nxt[2])
        else:
            def curve(pc):
                return Line(pc[1], pc[2]) if pc[0] == "line" else Arc(pc[1], pc[2], pc[3], 0.0, 2 * math.pi)
            guess = _piece_pt(prev, True)
            p = _solve(curve(prev), curve(nxt), guess, reach=200.0)
        for pc, at_end in ((prev, True), (nxt, False)):
            if pc[0] == "line":
                pc[2 if at_end else 1] = p
            else:
                t = math.atan2((p[1] - pc[1][1]) / pc[3], (p[0] - pc[1][0]) / pc[2])
                k = 5 if at_end else 4
                pc[k] = pc[k] + _wrap(t - pc[k])
    return [tuple(pc) for pc in res]


def _line_cross(a, b, c, d):
    d1, d2 = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    den = _cross(d1, d2)
    t = _cross((c[0] - a[0], c[1] - a[1]), d2) / den
    return (a[0] + t * d1[0], a[1] + t * d1[1])


def _reverse(pc):
    if pc[0] == "line":
        return ("line", pc[2], pc[1])
    _, c, rx, ry, a0, a1 = pc
    return ("arc", c, rx, ry, a1, a0)


def path_loop(segs, T):
    """The closed outline of a centreline path of thickness T with flat caps."""
    left = _side(segs, T / 2)
    right = _side(segs, -T / 2)
    end_l, end_r = _piece_pt(left[-1], True), _piece_pt(right[-1], True)
    st_l, st_r = _piece_pt(left[0], False), _piece_pt(right[0], False)
    loop = list(left) + [("line", end_l, end_r)] + [_reverse(p) for p in reversed(right)] + [("line", st_r, st_l)]
    return loop


def _piece_pt(pc, at_end):
    if pc[0] == "line":
        return pc[2] if at_end else pc[1]
    _, c, rx, ry, a0, a1 = pc
    t = a1 if at_end else a0
    return (c[0] + rx * math.cos(t), c[1] + ry * math.sin(t))


def loop_bounds(pieces):
    """Exact bounds (x0, y0, x1, y1) of a loop of pieces (lines and circular arcs)."""
    xs, ys = [], []
    for pc in pieces:
        if pc[0] == "line":
            xs += [pc[1][0], pc[2][0]]; ys += [pc[1][1], pc[2][1]]
            continue
        _, c, rx, ry, a0, a1 = pc
        lo, hi = min(a0, a1), max(a0, a1)
        cands = [lo, hi] + [k * math.pi / 2 for k in range(math.floor(lo / (math.pi / 2)), math.ceil(hi / (math.pi / 2)) + 1)
                            if lo <= k * math.pi / 2 <= hi]
        for t in cands:
            xs.append(c[0] + rx * math.cos(t)); ys.append(c[1] + ry * math.sin(t))
    return min(xs), min(ys), max(xs), max(ys)
