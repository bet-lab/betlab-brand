"""Figures 0-9 and the ASCII punctuation and symbols of betlab Sans
(docs/superpowers/specs/2026-12-06-betlab-sans-figures-punctuation-design.md).

Every glyph is a boolean combination of analytic parts (`outline.Kit`): `oracle` draws it as a dense polygon rounded
like the lowercase oracle, `contours` traces it back to Bezier contours with the same point structure at every master.

Drawing units, y up (baseline 0, x-height X 265, ascender H 365, descender -D). Figures stand at F 340 on the baseline;
a round top or bottom passes its line by O (4.5, as the o passes the x-height and the baseline; owner decision
2026-12-10), so 0 3 8 run from -4.5 to 344.5. Strokes: S (stems and curves), T = 0.92 H (independent horizontals and diagonals), 0.85 H for
letters with many horizontals (s, z; here $ and &). Every bend has z's curvature; open terminals are cut level like the
c's; steep strokes end level, flat ones vertical.
"""
import math
from functools import lru_cache

from shapely import affinity
from shapely.geometry import Polygon

from . import reference as ref
from .outline import Kit, centreline, loop_bounds, path_loop, stroke_loop

X, H, R, RR, D = ref.X, ref.H, 132.5, 137.0, ref.D
O = ref.O  # overshoot: a round stroke passes the line it reaches by O, above and below (4.5)
FF = 340.0  # figure height: flat tops
FR = FF + 2 * O  # a round figure's full height (349: 0 3 8 from -O to FF + O); its sizes scale with it
INK_TOP = 1.16 * FF  # the highest ink: the $'s stem, 0.16 F above the figure height (394.4)
# Positions and sizes of the symbols, anchored on the lowercase and the figures they are set with (owner review
# 2026-12-06: the medians of installed fonts sat the operators too high next to betlab's large x-height).
A = X / 2 + O  # the middle line of - + = < > ~ · × – — (137): the x-height's middle raised by the o's overshoot.
#                 Set 2026-12-06 as X / 2 + 9 (141.5), 4.5 over the o's ink centre while the o stood on the baseline
#                 and rose 9; when the overshoot became 4.5 both ways (2026-12-10) the owner chose to keep that
#                 relation to the o (PoC 283 | 274 | 265 font units, picked 274), so the line came down 4.5 with the
#                 o's centre. The < > keep their size, so their rounded tips now stop about O under the x-height at
#                 S 54 (260.8; the chevron grows with T: 252 at S 32, 267 at S 80)
WM = 244.0  # + = < > ~ ink width: the narrow lowercase's (k v x z)
HY, HYW = A, 146.0  # the hyphen on the same middle line; 0.6 of the operators
PB, PT = -0.75 * D, H  # ( [ { from three quarters of the descender to the ascender: centred on the x-height's middle
SL = (0.0, H)  # / \ from the baseline to the ascender, width half the height
QB, QT = X, H  # ' " span the ascender zone
US = -D / 3  # _ centre, close under the baseline (kept: the owner chose it over the descender line)
COMMA = D / 2  # , ; the tail reaches half the descender
AST = H  # * top on the ascender, with the quotes
NUMW = 2 * 137 * FR / H  # # as wide as the 0 (262)
PCTW = 385.0  # % as wide as the m
ATR, ATT = 385.0 / 2, FF + O  # @ as wide as the m, its round top passing the figure height by O
QK = 0.27  # ? bowl radius: QK * FR + S / 4 (ink width 205)
BRACEK = 0.485  # { } arm and nib: BRACEK * (R - 27 + 0.5) (ink width 172)
AMP_LAP = 1.0  # & body and leg run on along the loop for this many stroke thicknesses (centreline), past their joins
# The typographic punctuation (owner review 2026-12-10, drawn at S 54 in the normal cut; the rules carry it over the
# axes, docs/.../figures-punctuation "문장부호 10자"):
EMW = 2 * WM + 40  # the em dash: two operators and 40 (528); the en dash is one operator (WM)
ELLIPSIS = 40 / 54  # the ellipsis's gap between its dots as a share of S: the reviewed 40 at S 54
DEG_RC = 70 - 0.4 * 54  # the degree ring's centreline radius: S 54's (outer 70, stroke 0.8 H); the stroke grows both ways

# name: character
FIGURES = dict(zero="0", one="1", two="2", three="3", four="4", five="5", six="6", seven="7", eight="8", nine="9")
PUNCT = dict(exclam="!", quotedbl='"', numbersign="#", dollar="$", percent="%", ampersand="&", quotesingle="'",
             parenleft="(", parenright=")", asterisk="*", plus="+", comma=",", hyphen="-", period=".", slash="/",
             colon=":", semicolon=";", less="<", equal="=", greater=">", question="?", at="@", bracketleft="[",
             backslash="\\", bracketright="]", asciicircum="^", underscore="_", grave="`", braceleft="{", bar="|",
             braceright="}", asciitilde="~")
TYPO = dict(degree="°", periodcentered="·", multiply="×", endash="–", emdash="—",
            quoteleft="‘", quoteright="’", quotedblleft="“", quotedblright="”", ellipsis="…")
CHARS = {**FIGURES, **PUNCT, **TYPO}
NAMES = list(FIGURES) + sorted({**PUNCT, **TYPO}, key=lambda n: ord(CHARS[n]))  # figures, then by code point
ROUND_TOP = {"zero", "two", "three", "eight", "nine"}  # round tops: up to FF + O; the others' tops at FF
ROUND_BOTTOM = {"zero", "three", "five", "six", "eight"}  # round bottoms: down to -O; the others' on the baseline
CUT = ("two", "three", "five", "question")  # bowls cut level like the c (cut_off)
TABULAR = ".tf"  # suffix of the tabular figures (tnum)


def fig_band(name: str) -> tuple[float, float]:
    """(bottom, top) of a figure's ink: a round bottom O below the baseline, a round top O above FF."""
    return (-O if name in ROUND_BOTTOM else 0.0, FF + O if name in ROUND_TOP else FF)


def fig_height(name: str) -> float:
    return fig_band(name)[1]


def Hh(S):
    return ref._hthick(S)


def T_(S):
    return ref._K["e_tb"] * Hh(S)  # 0.92 H


def c_cut(S):
    """The c's terminal cut above its centre as a share of Rr (0.17 at S 32 .. 0.42 at S 80)."""
    return (ref.c_levels(S)[1] - RR) / RR


def on_masters(fn, S, opsz_h=None):
    """fn(S, opsz_h) as the font carries it: exact at the weight and size masters (build.WEIGHTS, build.OPSZ_MASTERS),
    linear in S and in h between them, as the font interpolates. A rule with a kink between two masters (a max or a
    min) is not linear there, and the font's linear interpolation would miss it by up to 4 drawing units."""
    from .build import OPSZ_MASTERS, WEIGHTS

    def bracket(v, knots):
        v = min(max(v, knots[0]), knots[-1])
        for i in range(len(knots) - 1):
            if v <= knots[i + 1]:
                t = (v - knots[i]) / (knots[i + 1] - knots[i])
                return ((knots[i], 1 - t), (knots[i + 1], t))
        return ((knots[-1], 1.0),)
    hs = tuple(ref.NORMAL_H if h is None else h for _, h in OPSZ_MASTERS)
    h = ref.NORMAL_H if opsz_h is None else opsz_h
    return sum(ws * wh * fn(s, None if hh >= ref.NORMAL_H else hh)
               for s, ws in bracket(S, WEIGHTS) for hh, wh in bracket(h, hs))


def cut_off(S, r_of):
    """How far from its centre a bowl of outer radius r = r_of(S) is cut level, like the c (c_cut x r), but never past
    0.85 of the counter's radius, so the cut always meets the counter (heavier than about S 70 the opening stops
    growing). Linear between the weight masters (on_masters): the clamp sets in between S 64 and 80."""
    return on_masters(lambda s, h: min(c_cut(s) * r_of(s), 0.85 * (r_of(s) - s)), S)


def small_white(opsz_h):
    """The least white a gap keeps in the small cut: 1.3 px at the font's small masters (h 11.68, 16, 24 px), as the
    lowercase's letter gaps; linear in h between the masters, none from the normal cut (as the font interpolates)."""
    if opsz_h is None or opsz_h >= ref.NORMAL_H:
        return 0.0
    hs = (0.73 * 16, 16.0, float(ref.SMALL_H), ref.NORMAL_H)
    vals = [1.3 * H / h for h in hs[:3]] + [0.0]
    h = max(opsz_h, hs[0])
    i = 0 if h <= hs[1] else 1 if h <= hs[2] else 2
    t = (h - hs[i]) / (hs[i + 1] - hs[i])
    return (1 - t) * vals[i] + t * vals[i + 1]


def bend_rc(S, t):
    """Centreline radius giving a stroke of thickness t z's outer bend radius 0.85 Tz (Tz = 0.85 H)."""
    return max(0.85 * ref.K_SZ * Hh(S) - t / 2, 0.0)


def _ext(a, b, d):
    v = (a[0] - b[0], a[1] - b[1]); n = math.hypot(*v)
    return (a[0] + v[0] / n * d, a[1] + v[1] / n * d)


def _tangent(P, C, r, side):
    """Tangent point on the circle (C, r) of the line from P; side +1 / -1 picks the two."""
    dx, dy = C[0] - P[0], C[1] - P[1]; d = math.hypot(dx, dy)
    beta = math.atan2(dy, dx); alpha = math.asin(r / d) * side
    L = math.sqrt(d * d - r * r)
    return (P[0] + L * math.cos(beta + alpha), P[1] + L * math.sin(beta + alpha))


def _internal_tangent(C1, r1, C2, r2, sign):
    dx, dy = C2[0] - C1[0], C2[1] - C1[1]; d = math.hypot(dx, dy)
    base = math.atan2(dy, dx); a = math.acos((r1 + r2) / d) * sign
    n = (math.cos(base + a), math.sin(base + a))
    return (C1[0] + r1 * n[0], C1[1] + r1 * n[1]), (C2[0] - r2 * n[0], C2[1] - r2 * n[1])


def _ang(p, c):
    return math.atan2(p[1] - c[1], p[0] - c[0])


def _fit(build, target, coord, v, it=6):
    """Move v until coordinate `coord` (0 x0, 1 y0, 2 x1, 3 y1) of loop_bounds(build(v)) is target."""
    for _ in range(it):
        v += target - loop_bounds(build(v))[coord]
    return v


# ---------------------------------------------------------------- figures
def _round_both(build):
    """A figure round at the top and the bottom (0 3 8), built standing on the baseline FR tall, then drawn O lower."""
    def drawn(k, p):
        k.tf = (1, 1, 0.0, -O)
        g = build(k, p)
        k.tf = (1, 1, 0.0, 0.0)
        return g
    return drawn


@_round_both
def _zero(k, p):
    S, F = p["S"], FR
    rb = RR * F / H
    from .outline import stadium_loop
    return k.polygon(stadium_loop(rb, rb, F - rb, rb), stadium_loop(rb, rb, F - rb, rb - S))


def _one(k, p):
    """Flag -> bend (z's curvature) -> stem, one stroke of thickness S: the flag rises at 30 degrees from 0.8 x t's arm
    left of the stem, its end cut vertical; the bend's top at F."""
    S, F = p["S"], FF
    a = 0.8 * (R - S / 2 + 0.5)
    cx = a + S / 2
    th = math.radians(30)
    rc = bend_rc(S, S)

    def pts(vy):
        p0 = (cx - (a + S), vy - (a + S) * math.tan(th))
        return [_ext(p0, (cx, vy), 40), (cx, vy), (cx, -40)]
    vy = _fit(lambda v: stroke_loop(pts(v), S, [rc]), F, 3, F - S / 2)
    return k.stroke(pts(vy), S, [rc]).intersection(k.box(0, 0, a + S + 50, F + 50))


def _two(k, p):
    """Top bowl (centreline circle) from its level-cut upper-left end over the top and down to the tangent point Q, the
    diagonal to the bend at the bottom left (z's curvature, its outer side at x = 0) and the base to the width. The
    bowl's top passes the figure height by O; the base stays on the baseline."""
    S, F = p["S"], FR
    W = 244 * F / H; r = W / 2
    C = (r, FF + O - r); rc = r - S / 2
    rb = bend_rc(S, S)

    def parts(px):
        P0 = (px, S / 2)
        Q = _tangent(P0, C, rc, -1)
        if Q[0] < C[0]:
            Q = _tangent(P0, C, rc, +1)
        return Q, P0
    def lower(px):
        Q, P0 = parts(px)
        return stroke_loop([Q, P0, (W, S / 2)], S, [rb])
    px = _fit(lower, 0.0, 0, 0.0)
    Q, P0 = parts(px)
    segs = [("arc", C, rc, math.pi + 0.25, _ang(Q, C))] + centreline([Q, P0, (W, S / 2)], [rb])
    g = k.path_stroke(segs, S)
    y_cut = C[1] + cut_off(S, lambda s: r)
    return g.difference(k.box(-50, C[1] - 0.33 * r, C[0] - 0.1 * r, y_cut))


@_round_both
def _three(k, p):
    S, F = p["S"], FR
    ratio, waist = 0.86, 0.22
    def rl_of(s):
        return (F + s) / 2 / (1 + ratio)
    rl = rl_of(S); ru = ratio * rl
    W = 2 * rl; cx = rl
    cu, cl = (cx, F - ru), (cx, rl)
    up = k.ring(cu, ru, ru - S)
    lo = k.ring(cl, rl, rl - S)
    xw = cx - waist * 2 * rl
    parts = [up.intersection(k.box(cx, cl[1], W + 10, F + 10)),
             up.intersection(k.box(-10, cu[1] + cut_off(S, lambda s: ratio * rl_of(s)), cx + 1, F + 10)),
             lo.intersection(k.box(cx, -10, W + 10, cu[1])),
             lo.intersection(k.box(-10, -10, cx + 1, cl[1] - cut_off(S, rl_of))),
             k.box(xw, 2 * rl - S, cx + 1, 2 * rl)]
    g = parts[0]
    for q in parts[1:]:
        g = g.union(q)
    return g


def _four(k, p):
    S, F = p["S"], FF
    T = T_(S); W = 265 * F / H
    xs = W - 0.13 * W - S; yb = 0.30 * F
    P1, P2 = (xs, F), (0.0, yb + T)
    ang = math.atan2(P1[1] - P2[1], P1[0] - P2[0])
    w = T / math.sin(ang)
    diag = k.poly([P2, (P2[0] + w, P2[1]), (P1[0] + w, P1[1]), P1]).intersection(k.box(-10, -10, xs + S, F + 10))
    return k.box(0, yb, W, yb + T).union(k.box(xs, 0, xs + S, F)).union(diag)


def _five(k, p):
    """Round bowl (diameter 0.70 F, as the 6's): the stem's outer edge runs on as the bowl's (the stem meets the bowl at
    its leftmost point), the bowl's upper-left end cut level 0.25 r above the centre with the stem, the lower-left end
    cut like the c's; the top bar 0.94 of the width. The bowl's bottom passes the baseline by O (the stem, which meets
    the bowl, is O longer); the top bar stays on the figure height."""
    S, F = p["S"], FF
    T = T_(S)
    rb = 0.70 * F / 2
    cy = rb - O; W = 2 * rb
    y1 = cy + 0.25 * rb
    rg = k.ring((rb, cy), rb, rb - S)
    g = k.box(0, y1, S, F)
    for q in (rg.intersection(k.box(-10, y1, rb + 1, W + 10)), rg.intersection(k.box(rb, -10, W + 10, W + 10)),
              rg.intersection(k.box(-10, -10, rb + 1, cy - cut_off(S, lambda s: rb))), k.box(0, F - T, 0.94 * W, F)):
        g = g.union(q)
    return g


def _six_like(k, S, F, flip):
    """Bowl (diameter 0.70 x 340) + a straight stroke tangent to it, cut level at the top (0.80 of the width), F high.
    The bowl's bottom passes the baseline by O, the stroke's end stays on F. The 9 is the 6 turned half round (F = FF
    for both): its bowl's top passes the figure height by O, its stroke's end stays on the baseline."""
    rb = 0.70 * FF / 2
    W = 2 * rb
    C = (rb, rb - O); rc = rb - S / 2
    Pt = (0.80 * W, F)
    Q = _tangent(Pt, C, rc, +1)
    if Q[0] > C[0]:
        Q = _tangent(Pt, C, rc, -1)
    if flip:
        k.tf = (-1, -1, W, F)
    g = k.ring(C, rb, rb - S).union(k.stroke([Q, _ext(Pt, Q, 80)], S).intersection(k.box(-10, -10, W + 10, F)))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _six(k, p):
    return _six_like(k, p["S"], FF, False)


def _nine(k, p):
    return _six_like(k, p["S"], FF, True)


def _seven(k, p):
    S, F = p["S"], FF
    T = T_(S); W = 244 * F / H
    rc = bend_rc(S, T)
    xb = 0.28 * W

    def pts(vx):
        return [(-20, F - T / 2), (vx, F - T / 2), _ext((xb, 0), (vx, F - T / 2), 40)]
    vx = _fit(lambda v: stroke_loop(pts(v), T, [rc]), W, 2, W)
    return k.stroke(pts(vx), T, [rc]).intersection(k.box(0, 0, W + 50, F + 50))


@_round_both
def _eight(k, p):
    S, F = p["S"], FR
    rl = (F + S) / 2 / 1.86; ru = 0.86 * rl
    cx = rl
    return (k.disc((cx, rl), rl).union(k.disc((cx, F - ru), ru))
            .difference(k.disc((cx, rl), rl - S)).difference(k.disc((cx, F - ru), ru - S)))


# ---------------------------------------------------------------- punctuation
def _dot(k, S, x=0.0, y=0.0):
    return k.box(x, y, x + S, y + S)


def _period(k, p):
    return _dot(k, p["S"])


def _colon(k, p):
    S = p["S"]
    return _dot(k, S).union(_dot(k, S, 0, X - S))


def _comma_shape(k, S, dx=0.0):
    h = COMMA
    sh = 0.30 * (S + h)
    return k.poly([(dx, -h), (dx + S, -h), (dx + sh + S, S), (dx + sh, S)]), sh * h / (S + h)


def _comma(k, p):
    return _comma_shape(k, p["S"])[0]


def _semicolon(k, p):
    S = p["S"]
    g, xd = _comma_shape(k, S)
    return g.union(_dot(k, S, xd, X - S))


def _exclam(k, p):
    S = p["S"]
    gap = ref.dot_gap(S, p["opsz_h"])
    return k.box(0, S + gap, S, FF).union(_dot(k, S))


def _question(k, p):
    """Bowl (diameter 0.48 F + S/2) from its level-cut upper-left end over the top and down the right side, then a
    straight stroke tangent to it down to the middle, cut level at the i's dot gap above the dot."""
    S = p["S"]
    gap = ref.dot_gap(S, p["opsz_h"])
    rq = QK * FR + S / 4
    C = (rq, FF + O - rq); rc = rq - S / 2  # the bowl's top passes the figure height by O
    V = (C[0], S + gap)
    Q = _tangent(V, C, rc, -1)
    if Q[0] < C[0]:
        Q = _tangent(V, C, rc, +1)
    segs = [("arc", C, rc, math.pi, _ang(Q, C)), ("line", Q, _ext(V, Q, 60))]
    g = k.path_stroke(segs, S).intersection(k.box(-50, S + gap, 2 * rq + 50, FR + 50))
    g = g.difference(k.box(-50, C[1] - 0.33 * rq, C[0] - 0.1 * rq, C[1] + cut_off(S, lambda s: QK * FR + s / 4)))
    return g.union(_dot(k, S, C[0] - S / 2, 0))


def _quotesingle(k, p):
    return k.box(0, QB, p["S"], QT)


def _quotedbl(k, p):
    S = p["S"]
    gap = on_masters(lambda s, h: max(0.8 * s, small_white(h)), S, p["opsz_h"])
    return k.box(0, QB, S, QT).union(k.box(S + gap, QB, 2 * S + gap, QT))


def _grave(k, p):
    T = 0.85 * T_(p["S"])
    al = math.atan2(80, 55)
    hw = T / 2 / math.sin(al)
    return k.poly([(0, H), (2 * hw, H), (55 + 2 * hw, H - 80), (55, H - 80)])


def _hyphen(k, p):
    T = T_(p["S"])
    return k.box(0, HY - T / 2, HYW, HY + T / 2)


def _underscore(k, p):
    T = T_(p["S"])
    return k.box(0, US - T / 2, 2 * RR, US + T / 2)


def _plus(k, p):
    S, T, w = p["S"], T_(p["S"]), WM
    return k.box(0, A - T / 2, w, A + T / 2).union(k.box(w / 2 - S / 2, A - w / 2, w / 2 + S / 2, A + w / 2))


def _equal(k, p):
    T, w = T_(p["S"]), WM
    g = on_masters(lambda s, h: max(0.8 * T_(s), small_white(h)), p["S"], p["opsz_h"])
    return k.box(0, A + g / 2, w, A + g / 2 + T).union(k.box(0, A - g / 2 - T, w, A - g / 2))


def _chevron(k, S, flip):
    T, w = T_(S), WM
    h = 0.42 * w
    rc = bend_rc(S, T)

    def pts(vx):
        return [(w + 40, A + h + 40 * h / w), (vx, A), (w + 40, A - h - 40 * h / w)]
    vx = _fit(lambda v: stroke_loop(pts(v), T, [rc]), 0.0, 0, 0.0)
    if flip:
        k.tf = (-1, 1, w, 0.0)
    g = k.stroke(pts(vx), T, [rc]).intersection(k.box(-10, -500, w, 1000))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _less(k, p):
    return _chevron(k, p["S"], False)


def _greater(k, p):
    return _chevron(k, p["S"], True)


def _asciicircum(k, p):
    S = p["S"]
    T = T_(S); w = 180.0; top = FF; h = 150.0  # ink width 240 (median 249), apart from the operators
    rc = bend_rc(S, T)
    a, b = (0.0, top - h), (w, top - h)

    def pts(vy):
        return [_ext(a, (w / 2, vy), 40), (w / 2, vy), _ext(b, (w / 2, vy), 40)]
    vy = _fit(lambda v: stroke_loop(pts(v), T, [rc]), top, 3, top - T / 2)
    return k.stroke(pts(vy), T, [rc]).intersection(k.box(-200, top - h, w + 200, top + 50))


def _asciitilde(k, p):
    """Two circular arcs (80 degrees each) joined tangentially into an S, thickness 0.9 T, centred on the math axis A,
    the ends cut vertical."""
    T = 0.9 * T_(p["S"])
    w = WM - T  # the centreline's span: the ink is as wide as + = < > (WM)
    h = math.radians(40)
    r = w / 2 / (2 * math.sin(h))
    a0, a1 = math.pi / 2 + h, math.pi / 2 - h
    P = (r * math.cos(a1), r * math.sin(a1))
    b0 = 3 * math.pi / 2 - h
    C2 = (P[0] - r * math.cos(b0), P[1] - r * math.sin(b0))
    x0, x1 = r * math.cos(a0) - 0.5 * T, C2[0] + r * math.cos(b0 + 2 * h) + 0.5 * T
    # the S's height: top of the first arc's outer side, bottom of the second's
    y_top, y_bot = r + T / 2, C2[1] - r - T / 2
    dy = A - (y_top + y_bot) / 2
    k.tf = (1, 1, -x0, dy)
    A0 = (r * math.cos(a0), r * math.sin(a0))
    d0 = (math.sin(a0), -math.cos(a0))  # travel direction at the start (clockwise)
    E = (C2[0] + r * math.cos(b0 + 2 * h), C2[1] + r * math.sin(b0 + 2 * h))
    d1 = (-math.sin(b0 + 2 * h), math.cos(b0 + 2 * h))
    segs = [("line", (A0[0] - 80 * d0[0], A0[1] - 80 * d0[1]), A0), ("arc", (0.0, 0.0), r, a0, a1),
            ("arc", C2, r, b0, b0 + 2 * h), ("line", E, (E[0] + 80 * d1[0], E[1] + 80 * d1[1]))]
    g = k.path_stroke(segs, T).intersection(k.box(x0, -1000, x1, 1000))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _level_band(k, xa, ya, xb, yb, t, flip=False):
    """A straight stroke of thickness t (across it) cut level at both ends, its ink from (xa, ya) at the bottom left to
    (xb, yb) at the top right; flip mirrors it in x (bottom right to top left). The ends are 2 hw wide and the sides run
    from one end to the other, so their slope depends on hw: solved by iteration."""
    hw = t / 2
    for _ in range(12):
        hw = t / 2 / math.sin(math.atan2(yb - ya, xb - xa - 2 * hw))
    if flip:
        return k.poly([(xb - 2 * hw, ya), (xb, ya), (xa + 2 * hw, yb), (xa, yb)])
    return k.poly([(xa, ya), (xa + 2 * hw, ya), (xb, yb), (xb - 2 * hw, yb)])


def _slant_poly(k, T, flip):
    y0, y1 = SL
    return _level_band(k, 0.0, y0, 0.5 * (y1 - y0), y1, T, flip)


def _slash(k, p):
    return _slant_poly(k, T_(p["S"]), False)


def _backslash(k, p):
    return _slant_poly(k, T_(p["S"]), True)


def _bar(k, p):
    return k.box(0, -D, p["S"], H)


def _paren(k, S, flip):
    hh = (PT - PB) / 2; yc = (PT + PB) / 2
    rp = 1.8 * hh
    xr = rp - math.sqrt((rp - S) ** 2 - hh * hh)  # the counter side's end: the ends are cut level only
    if flip:
        k.tf = (-1, 1, xr, 0.0)
    g = k.ring((rp, yc), rp, rp - S).intersection(k.box(-10, PB, xr + 10, PT))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _parenleft(k, p):
    return _paren(k, p["S"], False)


def _parenright(k, p):
    return _paren(k, p["S"], True)


def _bracket(k, S, flip):
    T = T_(S); arm = 0.6 * (R - S / 2 + 0.5)
    if flip:
        k.tf = (-1, 1, S + arm, 0.0)
    g = k.box(0, PB, S, PT).union(k.box(0, PT - T, S + arm, PT)).union(k.box(0, PB, S + arm, PB + T))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _bracketleft(k, p):
    return _bracket(k, p["S"], False)


def _bracketright(k, p):
    return _bracket(k, p["S"], True)


def _brace(k, S, flip):
    """One stroke of thickness S: arm -> stem -> a nib at the middle -> stem -> arm, every bend at z's curvature, the
    arms cut vertical."""
    arm = nib = BRACEK * (R - 27 + 0.5)  # fixed (S 54's): scaled with S the bends meet at S 80
    rc = bend_rc(S, S)
    yc = (PT + PB) / 2
    xs = nib + S / 2; e = 0.9 * nib
    W = xs + S / 2 + arm
    pts = [(W + 20, PT - S / 2), (xs, PT - S / 2), (xs, yc + e), (0.0, yc), (xs, yc - e), (xs, PB + S / 2),
           (W + 20, PB + S / 2)]
    x0 = loop_bounds(stroke_loop(pts, S, [rc] * 5))[0]
    k.tf = (-1, 1, W, 0.0) if flip else (1, 1, -x0, 0.0)
    g = k.stroke(pts, S, [rc] * 5).intersection(k.box(x0 - 10, PB, W, PT))
    k.tf = (1, 1, 0.0, 0.0)
    return g


def _braceleft(k, p):
    return _brace(k, p["S"], False)


def _braceright(k, p):
    return _brace(k, p["S"], True)


def _asterisk(k, p):
    t = 0.75 * T_(p["S"])
    ra = 0.24 * FF
    C = (ra, AST - ra)
    g = None
    for i in range(6):
        a = math.pi / 2 + 2 * math.pi * i / 6
        arm = k.stroke([C, (C[0] + 1.2 * ra * math.cos(a), C[1] + 1.2 * ra * math.sin(a))], t)
        g = arm if g is None else g.union(arm)
    return g.intersection(k.disc(C, ra))


def _numbersign(k, p):
    S = p["S"]
    T = T_(S); w = NUMW
    x1, x2 = 0.30 * w, 0.70 * w
    y1, y2 = 0.32 * FF, 0.68 * FF
    sh = 0.12 * FF
    g = k.box(0, y1 - T / 2, w, y1 + T / 2).union(k.box(0, y2 - T / 2, w, y2 + T / 2))
    for x in (x1, x2):
        g = g.union(k.poly([(x - S / 2 - sh / 2, 0), (x + S / 2 - sh / 2, 0), (x + S / 2 + sh / 2, FF),
                            (x - S / 2 + sh / 2, FF)]))
    return g


def _percent(k, p):
    """Two small 0s (stadiums, stroke 0.8 H) and the slash between them."""
    S = p["S"]
    tp = 0.8 * Hh(S)
    w = PCTW
    rp = 0.17 * FR + 0.8 * Hh(54) / 4  # fixed: heavier, the counters close in (the outer sides do not grow)
    hgt = 0.42 * FR

    def zero(cx, y0):
        return k.stadium(cx, y0, y0 + hgt, rp).difference(k.stadium(cx, y0 + tp, y0 + hgt - tp, rp - tp))
    sl = _level_band(k, 0.25 * w, 0.0, 0.75 * w, FF, tp)
    # the 0s' round top and bottom pass the figure height and the baseline by O, as the 0's; the slash stays 0 .. FF
    return zero(rp, FF + O - hgt).union(zero(w - rp, -O)).union(sl)


def _dollar(k, p):
    """The s at the figure height (round bowls, inner ellipses, straight waist and arms, horizontals 0.85 H) with short
    stems above and below."""
    S = p["S"]
    Ts = ref.K_SZ * Hh(S); Fh = FF; w = 240.0
    ro = (Fh + Ts) / 4; rxi, ryi = ro - S, ro - Ts
    cxu, cxl, cyu, cyl = ro, w - ro, Fh - ro, ro

    def half(cx, cy, right):
        rg = k.disc((cx, cy), ro).difference(k.disc((cx, cy), rxi, ryi))
        return rg.intersection(k.box(cx, cy - ro - 1, cx + ro + 1, cy + ro + 1) if right
                               else k.box(cx - ro - 1, cy - ro - 1, cx, cy + ro + 1))
    g = half(cxu, cyu, False)
    for q in (half(cxl, cyl, True), k.box(cxu, Fh - Ts, w, Fh), k.box(0, 0, cxl, Ts), k.box(cxu, 2 * ro - Ts, cxl, 2 * ro)):
        g = g.union(q)
    # the stems stay on the straight arms
    bw = on_masters(lambda s, h: min(0.8 * s, 0.9 * (w - (FF + ref.K_SZ * Hh(s)) / 2)), S); e = INK_TOP - FF
    return g.union(k.box(w / 2 - bw / 2, Fh - 1, w / 2 + bw / 2, Fh + e)).union(k.box(w / 2 - bw / 2, -e, w / 2 + bw / 2, 1))


def amp_loop(S):
    """The & upper loop at weight S: (centre, centreline radius, stroke thickness); its inner circle (radius r - t / 2)
    is the upper counter. Its top passes the figure height by O (2026-12-10)."""
    t = ref.K_SZ * Hh(S)
    rbo, ruo = 0.29 * FF + t / 4, 0.22 * FF + t / 4
    return (rbo + 0.04 * FF, FF + O - ruo), ruo - t / 2, t


def _ampersand(k, p):
    """The standard & (skeleton measured on Futura, Avenir, Helvetica) in circles and straights, one stroke 0.85 H:
    arm tip -> into the lower bowl's right side -> round the bottom and the left -> the inner common tangent up to the
    upper loop -> round the loop -> the leg from its lower left to the bottom right. Every join tangent, ends level.
    The upper counter is the loop's inner circle (owner's choice 2026-12-10). The bowl's bottom and the loop's top pass
    the baseline and the figure height by O; the arm's tip (0.48 F) and the leg's end (on the baseline) keep their
    heights, only the round parts move."""
    Cu, ru, t = amp_loop(p["S"])
    cap = FF
    rbo = 0.29 * cap + t / 4
    rb = rbo - t / 2
    Cb = (rbo, rbo - O)
    W = 0.92 * cap
    p_u, p_b = _internal_tangent(Cu, ru, Cb, rb, +1)
    if p_u[0] < Cu[0]:
        p_u, p_b = _internal_tangent(Cu, ru, Cb, rb, -1)
    Pe = (0.94 * W, t / 2)
    q = _tangent(Pe, Cu, ru, +1)
    if q[0] > Cu[0]:
        q = _tangent(Pe, Cu, ru, -1)
    A = (0.90 * W, 0.48 * cap)
    ta = min((_tangent(A, Cb, rb, s) for s in (-1, +1)), key=lambda pt: pt[1])
    a0, a1 = _ang(ta, Cb), _ang(p_b, Cb)
    while a1 > a0:
        a1 -= 2 * math.pi
    l0, l1 = _ang(p_u, Cu), _ang(q, Cu)
    while l1 < l0:
        l1 += 2 * math.pi
    # the stroke crosses itself: drawn as overlapping contours, each part keeps its point structure at every weight.
    # Each part is rounded on its own (`oracle`, the contours' fillets), so a part must not end where the stroke runs
    # on: the body and the leg run on along the loop for AMP_LAP (2026-12-10; ending at the tangent points, the four
    # rounded ends there left bumps on the upper counter and outside it). Their ends and the loop's lie inside ink.
    lap = AMP_LAP * t / ru
    segs = [("line", _ext(A, ta, 40), ta), ("arc", Cb, rb, a0, a1), ("line", p_b, p_u), ("arc", Cu, ru, l0, l0 + lap)]
    body = k.path_stroke(segs, t).intersection(
        k.box(-200, -200, A[0] + 200, A[1]).union(k.box(-200, A[1] - 1, A[0] - t, FR + 50)))
    loop = k.path_stroke([("arc", Cu, ru, l0, l1)], t)
    leg = k.path_stroke([("arc", Cu, ru, l1 - lap, l1), ("line", q, _ext(Pe, q, 100))], t).intersection(
        k.box(-200, 0, A[0] + 200, FR + 50))
    # The upper counter is the loop's inner circle (owner's choice 2026-12-10). The body's and the leg's inner edges are
    # tangent to that circle at l0 and l1 and cross below it, so the three parts alone leave a V under the counter
    # (132 to 133 degrees inside, 3.7 drawing units out of the circle at S 54). A fourth part fills it: the annular sector
    # between the inner circle and t/4 past the centreline, over the gap l1 .. l0 + 2 pi and on into the loop for half
    # the run-on at each side. Its edges other than the inner circle lie inside the other parts' ink: the run-on inside
    # the loop, the gap inside the body and the leg (each point at most 0.75 t past their inner edges). It is 0.75 t
    # wide, more than twice the corner radius, so its own fillets do not meet and rounding leaves the circle whole
    # across the gap. Its two rounded corners on the circle lie under the body's and the leg's run-ons, which keep the
    # circle through l0 and l1: at S 80, CRNR 100 the fill's fillet takes the last 21 degrees of the circle before the
    # fill's end and the loop's rounded end the first 21 past l0 (or before l1), so half the run-on (29 degrees) leaves
    # 12 degrees between them that only the run-ons cover. It is no fillet: the counter keeps the construction's own
    # circle, with no new radius. COUNTER_FILLS marks it (the oracle adds it without touching the outline).
    run = lap / 2
    fill = k.pie(Cu, ru + t / 4, l1 - run, l0 + 2 * math.pi + run).difference(k.disc(Cu, ru - t / 2))
    return [body, loop, leg, fill]


def _at(k, p):
    """The betlab a (square bottom right) whose bottom stroke runs on to the right and turns at once (z's curvature)
    into the outer circle, inside it and tangent; the circle runs on counter-clockwise to a flat end at 295 degrees."""
    S = p["S"]
    Ro = ATR
    ri = 0.5 * Ro  # the a: half the outer radius, as the reviewed @ (0.30 x 349 in 211); at S 80 16 of white remain
    C = (Ro, ATT - Ro)
    Roc = Ro - S / 2
    a = (k.disc(C, ri).union(k.box(C[0], C[1] - ri, C[0] + ri, C[1]))
         .difference(k.disc(C, ri - S).union(k.box(C[0], C[1] - ri + S, C[0] + ri - S, C[1]))))
    yb = C[1] - ri + S / 2
    rf = bend_rc(S, S)
    # fillet circle of radius rf: rf above the line y = yb, internally tangent to the centreline circle (Roc)
    fy = yb + rf
    fx = C[0] + math.sqrt((Roc - rf) ** 2 - (fy - C[1]) ** 2)
    Fc = (fx, fy)
    T1 = (fx, yb)
    u = _ang(Fc, C)
    T2 = (C[0] + Roc * math.cos(u), C[1] + Roc * math.sin(u))
    segs = [("line", (C[0], yb), T1), ("arc", Fc, rf, -math.pi / 2, u), ("arc", C, Roc, u, math.radians(295))]
    return a.union(k.path_stroke(segs, S))


# ---------------------------------------------------------------- typographic punctuation
def _quote(k, S, left, x=0.0):
    """The comma raised until its top is on the ascender (’); left mirrors it (‘): the comma is a parallelogram, so a
    turn by 180 degrees would give the same shape. Returns (glyph, ink width)."""
    w = S + 0.30 * (S + COMMA)  # the comma's ink width
    k.tf = (-1, 1, x + w, H - S) if left else (1, 1, x, H - S)
    g = _comma_shape(k, S)[0]
    k.tf = (1, 1, 0.0, 0.0)
    return g, w


def _quoteright(k, p):
    return _quote(k, p["S"], False)[0]


def _quoteleft(k, p):
    return _quote(k, p["S"], True)[0]


QUOTE_INSET = math.sqrt(1 + 0.30 ** 2) + 0.30 - 1  # cot(a / 2) - 1, a the comma's acute corners (73.3 degrees)


def _quotes(k, p, left):
    """Two of them, their rounded inks 0.8 S apart, as the "'s stems: the comma's acute corners round QUOTE_INSET c in
    from its sharp ink box on each side (c the corner radius), so the sharp boxes stand 0.8 S - 2 QUOTE_INSET c apart.
    Linear between the masters (on_masters): c is a min() of S. The slanted sides leave more white than the boxes
    (1.55 px at S 32, h 11.68), so the small cut needs no widening."""
    S, rnd = p["S"], p["round"]
    gap = on_masters(lambda s, h: 0.8 * s - 2 * QUOTE_INSET * ref.full_params(s, h, rnd)["corner"], S, p["opsz_h"])
    g, w = _quote(k, S, left)
    return g.union(_quote(k, S, left, w + gap)[0])


def _quotedblright(k, p):
    return _quotes(k, p, False)


def _quotedblleft(k, p):
    return _quotes(k, p, True)


def _endash(k, p):
    T = T_(p["S"])
    return k.box(0, A - T / 2, WM, A + T / 2)


def _emdash(k, p):
    T = T_(p["S"])
    return k.box(0, A - T / 2, EMW, A + T / 2)


def _ellipsis(k, p):
    """Three of the period's dots, ELLIPSIS S apart. The small cut keeps 1.3 px between them (small_white), that floor
    raised to the next whole font unit: S at the masters is whole font units too, so at the masters the glyf table's
    rounding moves both edges of a gap alike and the compiled gap keeps the floor (unraised, 40.625 at h 11.68
    compiled to 1.296 px). Between the masters the font interpolates, as every floor of the small cut."""
    from .build import FONT_SCALE

    def gap_at(s, h):
        return max(ELLIPSIS * s, math.ceil(small_white(h) * FONT_SCALE - 1e-9) / FONT_SCALE)
    S = p["S"]
    gap = on_masters(gap_at, S, p["opsz_h"])
    return _dot(k, S).union(_dot(k, S, S + gap)).union(_dot(k, S, 2 * (S + gap)))


def _periodcentered(k, p):
    S = p["S"]
    return _dot(k, S, 0, A - S / 2)


def _multiply(k, p):
    """The + turned 45 degrees (counter-clockwise) about its centre: its bar (T) runs up to the right, its stem (S)
    down to the right."""
    S, T, w = p["S"], T_(p["S"]), WM
    c, s = math.cos(math.pi / 4), math.sin(math.pi / 4)
    x0 = (w + S) / 2 * c  # the stem's ends reach furthest out (S > T)

    def turned(x0_, y0_, x1_, y1_):  # a box about the centre, turned
        return k.poly([(x0 + c * x - s * y, A + s * x + c * y) for x, y in
                       ((x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_))])
    return turned(-w / 2, -T / 2, w / 2, T / 2).union(turned(-S / 2, -w / 2, S / 2, w / 2))


def _degree(k, p):
    """A ring of stroke 0.8 H on the centreline radius DEG_RC (S 54: outer radius 70), its top on the round figures'
    top, FF + O: a round top on the figure line overshoots it by O like the 0's (2026-12-10)."""
    t = 0.8 * Hh(p["S"])
    ro = DEG_RC + t / 2
    return k.ring((ro, FF + O - ro), ro, ro - t)


_BUILD = dict(zero=_zero, one=_one, two=_two, three=_three, four=_four, five=_five, six=_six, seven=_seven,
              eight=_eight, nine=_nine, period=_period, colon=_colon, comma=_comma, semicolon=_semicolon,
              exclam=_exclam, question=_question, quotesingle=_quotesingle, quotedbl=_quotedbl, grave=_grave,
              hyphen=_hyphen, underscore=_underscore, plus=_plus, equal=_equal, less=_less, greater=_greater,
              asciicircum=_asciicircum, asciitilde=_asciitilde, slash=_slash, backslash=_backslash, bar=_bar,
              parenleft=_parenleft, parenright=_parenright, bracketleft=_bracketleft, bracketright=_bracketright,
              braceleft=_braceleft, braceright=_braceright, asterisk=_asterisk, numbersign=_numbersign,
              percent=_percent, dollar=_dollar, ampersand=_ampersand, at=_at, quoteright=_quoteright,
              quoteleft=_quoteleft, quotedblright=_quotedblright, quotedblleft=_quotedblleft, endash=_endash,
              emdash=_emdash, ellipsis=_ellipsis, periodcentered=_periodcentered, multiply=_multiply, degree=_degree)
assert set(_BUILD) == set(CHARS)
COUNTER_FILLS = dict(ampersand=1)  # the glyph's last parts that lie inside its outline and only shape a counter


def base(name: str) -> str:
    """The designed glyph behind a name: zero.tf draws zero."""
    return name.removesuffix(TABULAR)


def _make(name, S, opsz_h, round=1.0):
    """(kit, parts): a glyph is one part or several overlapping ones (the & crosses itself). `round` is the corner
    rounding, which only “ ” place their parts by."""
    k = Kit()
    g = _BUILD[base(name)](k, dict(S=S, opsz_h=opsz_h, round=round))
    return k, (g if isinstance(g, list) else [g])


def overlapping(name: str) -> bool:
    """Whether the glyph is drawn as overlapping contours."""
    return len(_make(base(name), 54.0, None)[1]) > 1


def _one_part(g, error):
    """The one polygon of g, specks dropped (under 1e-6 drawing units square: a corner radius of a few 1e-15 leaves
    some of 1e-28 after the opening); more than one real part raises ValueError(error)."""
    parts = [r for r in getattr(g, "geoms", [g]) if r.area > 1e-6]
    if len(parts) != 1:
        raise ValueError(error)
    return parts[0]


def _fill_counter(g, q):
    """g with the part q, which lies inside g's outline and joins its ink, added: only the counters change, the outer
    ring keeps its points and their order. The kerning measures that ring simplified (`spacing._placed`), and a ring
    re-noded by a union starts elsewhere and simplifies a little differently: it moved a kern across a rounding edge
    (q& at S 32, h 16, CRNR 0 by a font unit) though the outline was the same."""
    g = _one_part(g, "a counter's fill needs one outline around it")
    if not Polygon(g.exterior).covers(q):
        raise ValueError("a counter's fill reaches out of the outline")
    u = _one_part(g.union(q), "a counter's fill must join the ink around it")
    out = Polygon(g.exterior.coords, [r.coords for r in u.interiors])
    if not out.is_valid:
        raise ValueError("a counter's fill leaves an invalid glyph")
    return out


@lru_cache(maxsize=None)
def oracle(name: str, S: float, opsz_h: float | None = None, round: float = 1.0):
    """The glyph as a dense polygon, its convex corners rounded by the corner radius (the lowercase oracle's way); the
    parts of an overlapping glyph each rounded, then united (the last COUNTER_FILLS[name] parts, inside the outline,
    by `_fill_counter`)."""
    p = ref.full_params(S, opsz_h, round)
    _, parts = _make(name, S, opsz_h, round)
    n = len(parts) - COUNTER_FILLS.get(base(name), 0)
    g = ref._open(parts[0], p)
    for q in parts[1:n]:
        g = g.union(ref._open(q, p))
    for q in parts[n:]:
        g = _fill_counter(g, ref._open(q, p))
    return g


@lru_cache(maxsize=None)
def _canonical(name: str):
    k, parts = _make(name, 54.0, None)
    c = ref.full_params(54.0, None, 1.0)["corner"]
    return [k.outline(g, c)[1] for g in parts]


@lru_cache(maxsize=None)
def contours(name: str, S: float, opsz_h: float | None = None, round: float = 1.0):
    """Bezier contours with one point structure at every master (an overlapping glyph's parts one after another)."""
    p = ref.full_params(S, opsz_h, round)
    k, parts = _make(name, S, opsz_h, round)
    out = []
    for g, pieces in zip(parts, _canonical(base(name))):
        out += k.outline(g, p["corner"], pieces)[0]
    return out
