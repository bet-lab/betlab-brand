"""Oracle geometry for the betlab wordmark system typeface (ported from poc/tools).

Every detail is a ratio of stroke thickness S, measured on the old logo (S = 64).
`params` stays in the PoC picture coordinates (2000x365, y DOWN, top of the ascender = 0,
baseline = 365): `bar` and `tbar` are NOT flipped. `glyph` and `word` return y-UP polygons
(baseline y = 0, ascender top y = 365; y' = 365 - y).
"""
import math

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

H = 365
_P0 = dict(S=64, R=132.5, Rr=137, H=H, G=26, bar=(-25, 31), slot=18, tbar=(150, 215), tw_extra=0.5,
           lw=None, x0=0, e_tb=None, a_S=None, corner=0, px=0.0)
_K = dict(bar=56 / 64, slot=0.36, e_tb=59 / 64, lw=67 / 64, corner=0.2, bar_off=3 / 64)

# Overshoot (owner decision 2026-12-10, B "위아래 대칭", the logo included): a round stroke passes the line it reaches (the
# x-height, the baseline, the figures' height) by O, above and below alike. The ring letters' circle (Rr: c e o; the
# a's and g's bowl follows A2, below) is the stemmed letters' (R = X/2) plus O; it is centred on the x-height's
# middle, so it passes the x-height and the baseline by O each. Until then it stood on the baseline and passed only
# the x-height, by 2 O (18 font units). The stemmed letters' bowls (R: b d h m n p q u) meet the lines exactly and do
# not overshoot either way.
O = _P0["Rr"] - _P0["R"]  # 4.5 drawing units (9 font units)
# Ring letters: each is built standing on the baseline, as before, then drawn O lower as a whole (`_drop`), the e's
# lower stroke with its ring (the reviewed proposal moved the whole e, the logo e too).
DROPPED = ("c", "e", "o")
# The a and g (owner decision 2026-12-10, A2 "바닥 0, 꼭대기 +9", the logo a too): their bowl ends in a straight bottom
# and a square foot on the baseline, so it stands on the baseline like the stemmed letters' bowls and passes only the
# x-height by O, as the o does: radius (X + O) / 2 = Rr - O / 2 (a_bowl), the round bottom meeting the straight one
# level. (Lowering the bowl O like the o's left a 9 font units step where it met the straight bottom.)


def a_bowl(p: dict) -> float:
    """The a's and g's bowl radius: (X + O) / 2, from the baseline to O over the x-height (134.75)."""
    return p["Rr"] - O / 2

# t and f crossbars: T = 0.92 H like every other independent horizontal (e's strokes, z, the 5's and 7's top, the
# hyphen; owner decision 2026-12-10, A: t, f and the logo t). Until then they kept the old logo's measured bar, 65 at
# S 64 (TBAR_OLD H, "1.0 H"), heavier than the stem. Each keeps its top edge and raises its bottom edge: the t's top
# stays 150 below the ascender (215), the f's (the old bar turned over) at 150 + TBAR_OLD H.
TBAR_OLD = 65 / 64


# Optical sizes, as wordmark heights h in px (CSS font-size = h / 0.73). Up to SMALL_H the small cut keeps the letter
# gaps >= 1.3 px on screen (G = max(26, 1.3 px), wider than 26 below h 18.25); from NORMAL_H (font-size 56) it is the
# normal cut. `slot` is the old e's slot rule (0.36 S, owner decision 2026-12-05; in the small cut at least 1.3 px, and
# through the transition it ran linearly in h from its h 24 value down to 0.36 S, so it shrank only where that floor
# had widened it). The e no longer uses it: the e's construction gap below the bar (the end's centreline, _curl) is G,
# at most E_GAP_CAP of the lower counter; in the small cut a 1 px floor overrides that cap, the floor itself limited to
# E_GAP_MAX of the counter (S 80, h 16, EBAR -10: the cap 0.77 px, the gap 1.00 px); the visible gap at the square-cut
# tip is larger by (T/2)(1 - cos phi) (e_gap_white; S 54: 26 against 30.6). The c is opened at the old e's lower
# terminal height of the normal cut, and the corner radius keeps its cap.
SMALL_H = 24
NORMAL_FS = 56
NORMAL_H = 0.73 * NORMAL_FS  # 40.88


def _hthick(S: float) -> float:
    """Reference thickness of horizontal strokes (e bar, e top/bottom, t crossbar).
    Above S = 64 they grow with the square root, slower than the verticals."""
    return S if S <= 64 else 64 * (S / 64) ** 0.5


def params(S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> dict:
    """Ratio-defined parameters (keys S, bar, slot, e_tb, lw, corner, tbar, fbar, G, px).

    PoC image coordinates, y down: `bar` = (top, bottom) offsets from the e circle centre
    (+ = down); `tbar` = (top, bottom) of the t crossbar measured from the top of the 365 box, e_tb (T) thick; `fbar`
    the same for the f, in the t's frame before the f turns it over (see TBAR_OLD).
    `opsz_h` (rendered height in px) picks the optical size: up to SMALL_H (24) the small cut, slot (the old e slot
    rule, see the note on SMALL_H) and G >= 1.3 px on screen; between SMALL_H and NORMAL_H (40.88, font-size 56) the transition, the slot linear in
    h from its SMALL_H value down to the normal 0.36 S (never below) and G as at SMALL_H; None or
    >= NORMAL_H the normal cut.
    `px` is one screen px in drawing units (H / h) up to SMALL_H, where the e's gap keeps it as a floor (e_curl), and
    0 above: from h 24 up 1 px (15.2 at most) stays under the gap's cap (17.6 at least, S 80, EBAR -10), so the floor
    never holds there and the transition keeps the normal cut's e.
    `round` scales the corner radius: 1 = the full fillets (the font's CRNR 100), 0 = sharp corners.
    `ebar` moves the e bar centre up by that many drawing units (the font's EBAR; negative = down), after its
    offset below the circle centre. The defaults reproduce the original formula exactly (the font's default is
    EBAR 4, build.EBAR_DEFAULT).
    """
    k = _K; Hh = _hthick(S)
    bar_t = k["bar"] * Hh; off = k["bar_off"] * Hh - ebar
    slot = k["slot"] * S; G = 26; px = 0.0
    if opsz_h and opsz_h < NORMAL_H:
        h = min(opsz_h, SMALL_H)
        small_slot = max(slot, 1.3 * H / h); G = max(G, 1.3 * H / h)
        t = max(opsz_h - SMALL_H, 0) / (NORMAL_H - SMALL_H)
        slot = max(slot, (1 - t) * small_slot + t * slot)
        if opsz_h <= SMALL_H:
            px = H / opsz_h
    c = round * min(k["corner"] * S, 0.45 * bar_t, 0.45 * slot + 6)
    T = k["e_tb"] * Hh
    f_top = 150 + TBAR_OLD * Hh  # the f's bar keeps this edge (its top once turned over)
    return dict(S=S, bar=(off - bar_t / 2, off + bar_t / 2), slot=slot, e_tb=T,
                lw=k["lw"] * S, corner=c, tbar=(150, 150 + T), fbar=(f_top - T, f_top), G=G, px=px)


def e_levels(S: float, ebar: float = 0.0) -> tuple[float, float]:
    """(top, underside) of the e bar, y up (baseline 0), at weight S and EBAR `ebar`, in the e as drawn (O lower than
    its ring's construction, DROPPED); the bar does not depend on the optical size."""
    bar = params(S, None, ebar=ebar)["bar"]
    centre = _P0["Rr"] - O  # the x-height's middle
    return centre - bar[0], centre - bar[1]


def full_params(S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> dict:
    """`params` merged over the base constants (R, Rr, H, ...), still y down. For checks and tools."""
    return dict(_P0, **params(S, opsz_h, round, ebar))


def _disc(cx, cy, r):
    return Point(cx, cy).buffer(r, 256)


def _b(x0, p):
    S, R, H_ = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H_ - R
    outer = _disc(cx, cy, R).union(box(x0, cy - R, cx, cy)); inner = _disc(cx, cy, r).union(box(x0 + S, cy - r, cx, cy))
    return box(x0, 0, x0 + S, cy).union(outer.difference(inner)), 2 * R


E_GAP_CAP = 2 / 3  # the e's gap takes at most this share of the lower counter's height (see e_curl) ...
E_GAP_MAX = 0.995  # ... but for the small cut's 1 px floor, which may take up to this share (the stroke still rises)

# How the e's curled end is cut; the oracle (_curl, _curl_band, e_gap_white) and the font outline (contours._e) both
# read this one switch. "square" (owner decision 2026-12-10, "2·자름"): along the radius, square to the rising stroke.
# The figures and punctuation design cuts a stroke lying flatter than 45 degrees vertically, and this end rises at phi
# from level (35 degrees at S 54): "square" is an exception to that rule (owner decision 2026-12-10), as "vertical",
# which follows it (the end cut on x = 2 Rr, its inner (upper) corner the gap below the bar), flattens the curl to keep
# the same gap and end (S 54: centreline radius 285 against 212) and loses its curled look.
E_END_CUT = "square"


def _curl(p: dict) -> dict:
    """The e's curled lower stroke for the params `p` (full_params), y up, the glyph's box from x = 0.

    Owner decision 2026-12-10 ("2·자름", the B direction of a level bar and a Comfortaa-like curled end, with the gap G
    and the end cut square to the stroke). The stroke (thickness T = e_tb) leaves the ring's bottom at 6 o'clock along a
    centreline circle of radius rho centred (Rr, T/2 + rho): its outer edge (radius rho + T/2) meets the outer circle's
    bottom and its inner edge (rho - T/2) the counter ellipse's bottom, both level at x = Rr. It ends at angle phi
    (measured from straight down, so the stroke there rises at phi from level) with a cut square to the stroke, along
    the radius, whose outer (lower) corner lies on the letter's right end x = 2 Rr. The gap is measured on the end's
    centreline: the end's centre sits gap + T/2 below the bar's underside, so a level stroke would leave exactly the gap
    under the bar; the rising stroke's cut lowers its inner corner by (T/2)(1 - cos phi) more (e_gap_white). gap = G
    (the letter gap, which the small cut widens) but at most E_GAP_CAP of the lower counter's height (bar underside -
    T), which keeps the stroke rising where a low bar, a heavy weight and the small cut's wide G meet (S 80, EBAR -10
    at h 11.68: G alone would put the end below the start). In the small cut the gap keeps 1 px (p["px"]) over that
    cap, as every white does (checks.verdict), up to E_GAP_MAX of the counter: the stroke then rises less than a third
    of the counter, under 0.5 px at those sizes, and the e nears the old level arm, which kept the whole counter. Only
    where the counter itself is barely 1 px (EBAR -10 from S 72.25 at the smallest size) does the gap fall under it;
    E_GAP_MAX puts that past the e source at S 72 (build.E_WEIGHTS), so the font's e between S 64 and 72 keeps the
    floor up to the glyf table's rounding (at sharp corners, h 11.68: 1.0005 px at S 70, 0.998 px at S 71; 1.009 px
    at S 70, h 12). From h 12 up the font blends the h 11.68 master, which holds the gap at E_GAP_MAX from S 72.25,
    so heavier it falls under 1 px a little before this oracle (S 73 at h 12: 0.986 px against 1.000). e_gap_term
    names the term that holds.

    E_END_CUT "vertical" instead cuts the end on x = 2 Rr with its inner corner the gap below the bar: the inner edge
    (radius rho - T/2) passes through (2 Rr, bar underside - gap).

    Returns T, y_bot (bar underside), counter (y_bot - T), gap, rise h (counter - gap), rho, phi (radians, the
    centreline's end), phi_out and phi_in (where the cut meets the outer and inner edges; both phi for "square"), s
    (the end centre's x from Rr), centre (of the centreline circle) and end (the end's centre)."""
    Rr = p["Rr"]
    T = p["e_tb"] or p["S"]
    y_bot = Rr - p["bar"][1]
    counter = y_bot - T
    gap = min(p["G"], max(E_GAP_CAP * counter, min(p["px"], E_GAP_MAX * counter)))
    h = counter - gap
    if E_END_CUT == "vertical":
        rho = (Rr * Rr + h * h) / (2 * h) + T / 2  # the inner edge through (2 Rr, T + h)
        phi = math.asin(Rr / rho)
        return dict(T=T, y_bot=y_bot, counter=counter, gap=gap, h=h, rho=rho, phi=phi,
                    phi_out=math.asin(Rr / (rho + T / 2)), phi_in=math.asin(Rr / (rho - T / 2)), s=Rr,
                    centre=(Rr, T / 2 + rho), end=(2 * Rr, T / 2 + rho * (1 - math.cos(phi))))
    if E_END_CUT != "square":
        raise ValueError(f"E_END_CUT {E_END_CUT!r}: 'square' or 'vertical'")
    s = Rr - T / 2  # the end centre's reach: s + (T/2) sin(phi) = Rr puts the outer corner on x = 2 Rr
    for _ in range(200):
        rho = (s * s + h * h) / (2 * h)
        s_new = Rr - T / 2 * (s / rho)
        if abs(s_new - s) < 1e-13:
            break
        s = s_new
    rho = (s * s + h * h) / (2 * h)
    phi = math.asin(min(s / rho, 1.0))
    return dict(T=T, y_bot=y_bot, counter=counter, gap=gap, h=h, rho=rho, phi=phi, phi_out=phi, phi_in=phi, s=s,
                centre=(Rr, T / 2 + rho), end=(Rr + s, T / 2 + h))


def e_curl(S: float, opsz_h: float | None = None, ebar: float = 0.0) -> dict:
    """The e's curled lower stroke at weight S, optical size opsz_h and EBAR `ebar` (see _curl); it does not depend on
    the corner rounding. Its heights (y_bot, centre, end) are in the e as drawn, O lower than _curl's construction on
    the baseline (DROPPED), like e_levels; the lengths and angles are the construction's."""
    q = _curl(full_params(S, opsz_h, 1.0, ebar))
    return dict(q, y_bot=q["y_bot"] - O, centre=(q["centre"][0], q["centre"][1] - O), end=(q["end"][0], q["end"][1] - O))


def e_gap_term(S: float, opsz_h: float | None = None, ebar: float = 0.0) -> str:
    """Which term of the e's gap holds (see _curl): "G" (the letter gap), "cap" (E_GAP_CAP of the lower counter),
    "px" (the small cut's 1 px floor) or "max" (E_GAP_MAX of the counter, the floor's limit). The gap folds where
    the term changes, a crease no interpolation between the font's sources follows."""
    p = full_params(S, opsz_h, 1.0, ebar)
    counter = _P0["Rr"] - p["bar"][1] - (p["e_tb"] or p["S"])
    terms = {"G": p["G"], "cap": E_GAP_CAP * counter, "px": p["px"], "max": E_GAP_MAX * counter}
    gap = _curl(p)["gap"]
    return next(k for k in ("G", "cap", "px", "max") if abs(terms[k] - gap) < 1e-9)


def e_gap_white(S: float, opsz_h: float | None = None, ebar: float = 0.0) -> float:
    """White (drawing units) between the e bar's underside and the highest point of its curled end with sharp
    corners, the end's inner corner: with the "square" cut the gap plus (T/2)(1 - cos phi) (30.6 at S 54, EBAR 4, the
    normal cut), with the "vertical" one the gap itself. Rounded corners lower that corner, so this is the smallest of
    the CRNR axis."""
    q = e_curl(S, opsz_h, ebar)
    return q["y_bot"] - (q["centre"][1] - (q["rho"] - q["T"] / 2) * math.cos(q["phi_in"]))


def _curl_band(x0: float, q: dict, n: int = 512) -> Polygon:
    """The curled stroke as a polygon, y up, glyph box from x0: the band between rho -/+ T/2 from straight down to
    the cut, which joins the outer edge's end (phi_out) to the inner edge's (phi_in). Angles run from straight down
    (t = 0, where sin and cos are exact), so the start lies exactly on x = x0 + Rr, the ring's cut: a start a rounding
    error off it leaves a hairline crack in the union, which the corner opening then widens into a split."""
    (cx, cy), rho, T = q["centre"], q["rho"], q["T"]
    outer = [(x0 + cx + (rho + T / 2) * math.sin(t), cy - (rho + T / 2) * math.cos(t))
             for t in (q["phi_out"] * i / n for i in range(n + 1))]
    inner = [(x0 + cx + (rho - T / 2) * math.sin(t), cy - (rho - T / 2) * math.cos(t))
             for t in (q["phi_in"] * i / n for i in range(n, -1, -1))]
    return Polygon(outer + inner)


def _e(x0, p):
    """Ring (outer circle, elliptical counter) + bar; below the bar the right half is open and the lower stroke curls
    up from the ring's bottom (x = Rr) to the letter's right end x = 2 Rr, its end cut square to the stroke, the gap G
    below the bar (owner decision 2026-12-10, "2·자름"; the curl in _curl). The gap follows the small cut's wider G, so
    the e changes with the optical size below h 18.25 px, where G exceeds 26."""
    S, Rr, H_ = p["S"], p["Rr"], p["H"]; r = Rr - S; cx, cy = x0 + Rr, H_ - Rr
    tb = p["e_tb"] or S
    inner = affinity.scale(_disc(cx, cy, 1), r, Rr - tb, origin=(cx, cy))
    ring = _disc(cx, cy, Rr).difference(inner)
    bt, bb = cy + p["bar"][0], cy + p["bar"][1]
    bar = box(cx - r - 2, bt, cx + Rr, bb).intersection(_disc(cx, cy, Rr))
    opening = box(cx, bb, cx + Rr + 5, H_ + 5)  # the right half below the bar's underside (y down)
    curl = affinity.scale(_curl_band(x0, _curl(p)), 1, -1, origin=(0, H_ / 2))  # y up -> the picture's y down
    return ring.union(bar).difference(opening).union(curl), 2 * Rr


def _t(x0, p):
    S, R, H_ = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H_ - R; tw = R + S / 2 + p["tw_extra"]
    hook = _disc(cx, cy, R).difference(_disc(cx, cy, r)).intersection(box(x0, cy, cx, H_))
    g = unary_union([box(x0, 0, x0 + S, cy), hook, box(cx, H_ - S, x0 + tw, H_), box(x0 + S, p["tbar"][0], x0 + tw, p["tbar"][1])])
    return g, tw


def _l(x0, p):
    w = p["lw"] or p["S"]; return box(x0, 0, x0 + w, p["H"]), w


def _a(x0, p):
    """Ring squared off in its bottom-right quadrant (outer and counter). The bowl (radius a_bowl) stands on the
    baseline and passes the x-height by O: its round bottom runs level into the straight bottom, and the counter's
    into its straight bottom S above the baseline."""
    S, Ra, H_ = (p["a_S"] or p["S"]), a_bowl(p), p["H"]; r = Ra - S; cx, cy = x0 + Ra, H_ - Ra
    outer = _disc(cx, cy, Ra).union(box(cx, cy, cx + Ra, H_)); inner = _disc(cx, cy, r).union(box(cx, cy, cx + r, cy + r))
    return outer.difference(inner), 2 * Ra


_GLYPH = dict(b=_b, e=_e, t=_t, l=_l, a=_a)


# ---------------- the rest of the lowercase (docs/superpowers/specs/2026-12-05-betlab-sans-lowercase-design.md) ----
# Built y UP (baseline 0, x-height X, ascender H, descender -D), unlike the wordmark letters above (y down), because the
# descenders reach below the baseline. Owner decisions 2026-12-05 (rounds 1-14) and 2026-12-06 (consistency analysis).
X = 265.0  # x-height (= 2 R)
D = 132.5  # descender = the radius of every foot (t, f, r and the g, j, y tails)
FOOT_ARM = 0.1  # a long foot's arm runs left to x = FOOT_ARM x the letter's width (g, y)
K_SZ = 0.85  # s and z horizontals: 0.85 H (three horizontals each, so lighter to even the colour)
BEND = 0.35  # a diagonal's bend: centreline radius BEND x the stroke (inner side sharp, outer side round)
V_WIDTH, W_WIDTH, X_WIDTH, Z_WIDTH, K_WIDTH = 253.0, 380.0, 266.0, 244.0, 265.0
M_WIDTH = 385.0
S_WIDTH = 0.80  # s width as a share of 2 Rr (219.2)


def _ring(cx, cy, ro, ri):
    return _disc(cx, cy, ro).difference(_disc(cx, cy, ri))


def _up(g):
    """A wordmark letter's raw geometry (y down, box 0..H) turned y up."""
    return affinity.scale(g, 1, -1, origin=(0, H / 2))


def _foot(cx, S, x_end):
    """t's foot turned over below the baseline: the quarter ring of outer radius D centred (cx, 0) from the stem on its
    right (x = cx + D - S .. cx + D) down to the bottom, then a straight arm left to x_end (thickness S)."""
    q = _ring(cx, 0, D, D - S).intersection(box(cx, -D, cx + D, 0))
    return q.union(box(x_end, -D, cx, -D + S))


def dot_gap(S: float, opsz_h: float | None = None) -> float:
    """White between the i/j stem (top at X) and the dot (top at H): H - X - S, the dot S x S. In the small cut the
    gap widens so it keeps 1.3 px at S 80 at the font's small masters (h 11.68, 16, 24 px), by an amount linear in S
    (0 at S 32) and linear in the optical size between those masters, as the font interpolates; the dot gets lower,
    its top stays at H. (At h 24 and above S 80's natural gap of 20 already keeps 1.3 px.)"""
    natural = H - X - S
    if opsz_h is None or opsz_h >= SMALL_H:
        return natural
    hs = (0.73 * 16, 16.0, float(SMALL_H))
    extra = [max(0.0, 1.3 * H / h - (H - X - 80)) for h in hs]
    h = max(opsz_h, hs[0])
    i = 0 if h <= hs[1] else 1
    t = (h - hs[i]) / (hs[i + 1] - hs[i])
    e = (1 - t) * extra[i] + t * extra[i + 1]
    return natural + e * (S - 32) / 48


def _n_parts(p, top):
    """n with its stem up to `top`: stem + arch, the top-left corner square (the stem's side), the right shoulder a
    quarter circle (outer R, inner R - S)."""
    S, R = p["S"], p["R"]
    outer = unary_union([box(0, 0, S, top), box(0, 0, 2 * R, R), box(0, R, R, X), _disc(R, R, R)])
    inner = unary_union([box(S, -1, R, X - S), box(R, -1, 2 * R - S, R), _disc(R, R, R - S)])
    return outer.difference(inner), 2 * R


def _ln(p):
    return _n_parts(p, X)


def _lh(p):
    return _n_parts(p, H)


def _lu(p):
    g, w = _n_parts(p, X)
    return affinity.rotate(g, 180, origin=(p["R"], X / 2)), w


def _lm(p):
    """Two arches over a shared middle stem, width M_WIDTH: arch radius (M_WIDTH + S) / 4; the first arch keeps n's
    square top-left, so the outline dips where the two arches' outer circles cross over the middle stem."""
    S, W = p["S"], M_WIDTH
    wc = (W - 3 * S) / 2; w = 2 * S + wc; Ra = w / 2; ra = Ra - S; cy = X - Ra
    parts, cuts = [], []
    for i, x0 in enumerate((0.0, S + wc)):
        outer = box(x0, 0, x0 + w, cy).union(_disc(x0 + Ra, cy, Ra).intersection(box(x0, cy, x0 + w, X)))
        cut = box(x0 + S, -1, x0 + w - S, cy).union(_disc(x0 + Ra, cy, ra).intersection(box(x0 + S, cy, x0 + w - S, X)))
        if i == 0:
            outer = outer.union(box(x0, cy, x0 + Ra, X))
            cut = cut.union(box(x0 + S, cy, x0 + Ra, X - S))
        parts.append(outer); cuts.append(cut)
    return unary_union(parts).difference(unary_union(cuts)), W


def _lo(p):
    Rr = p["Rr"]
    return _ring(Rr, Rr, Rr, Rr - p["S"]), 2 * Rr


def c_levels(S: float) -> tuple[float, float]:
    """(lower, upper) cut heights of the c, y up, in its ring's construction (standing on the baseline; the c is drawn
    O lower, DROPPED): the old logo e's lower terminal (bar underside - 0.36 S) at EBAR 4 and the normal cut, and its
    mirror about the centre; never below the counter's bottom (S), so heavier than about S 78 the cut passes through
    the counter's bottom and the opening has no step."""
    q = params(S, None, ebar=4.0)
    lo = max(_P0["Rr"] - q["bar"][1] - q["slot"], S)
    return lo, 2 * _P0["Rr"] - lo


def c_kink() -> float:
    """The weight where the c's lower cut (the old e terminal height) reaches the counter's bottom (S 78.44): heavier,
    c_levels holds it there."""
    def rule(S):
        q = params(S, None, ebar=4.0)
        return _P0["Rr"] - q["bar"][1] - q["slot"]
    return _solve(lambda S: rule(S) - S, 64.0, 80.0)


def _lc(p):
    S, Rr = p["S"], p["Rr"]
    lo, hi = c_levels(S)
    return _ring(Rr, Rr, Rr, Rr - S).difference(box(Rr, lo, 2 * Rr + 1, hi)), 2 * Rr


def _ld(p):
    g, w = _b(0, p)
    return affinity.scale(_up(g), -1, 1, origin=(p["R"], 0)), w


def _lp(p):
    """Bowl (R) + stem from -D up to the bowl's centre: the bowl's square corner on the stem's side (bottom left), the
    stem's top end taken into the round top-left of the bowl."""
    S, R = p["S"], p["R"]
    outer = unary_union([_disc(R, R, R), box(0, 0, R, R), box(0, -D, S, R)])
    inner = _disc(R, R, R - S).union(box(S, S, R, R))
    return outer.difference(inner), 2 * R


def _lq(p):
    g, w = _lp(p)
    return affinity.scale(g, -1, 1, origin=(p["R"], 0)), w


def _lg(p):
    """a's bowl (a_bowl, square bottom right) + the long foot from its stem: centre (2 Ra - D, 0), arm to x = 0.1 x 2 Ra
    (Ra = a_bowl)."""
    S, Ra = p["S"], a_bowl(p)
    a, w = _a(0, dict(p, a_S=None))
    return _up(a).union(_foot(2 * Ra - D, S, FOOT_ARM * 2 * Ra)), w


def _ly(p):
    S, R = p["S"], p["R"]
    u, w = _lu(p)
    return u.union(_foot(2 * R - D, S, FOOT_ARM * 2 * R)), w


def _li(p):
    S = p["S"]
    return box(0, 0, S, X).union(box(0, X + dot_gap(S, p["opsz_h"]), S, H)), S


def _lj(p):
    """Stem + the short foot (its arm reaches x = 0, S/2 + 0.5 past the quarter ring) + the dot."""
    S = p["S"]
    jx = D - S / 2 + 0.5
    hx = jx + S - D
    g = unary_union([box(jx, 0, jx + S, X), _foot(hx, S, 0.0), box(jx, X + dot_gap(S, p["opsz_h"]), jx + S, H)])
    return g, jx + S


def _lf(p):
    g, w = _t(0, dict(p, tbar=p["fbar"]))
    return g, w  # t turned upside down: t's y-down geometry read y up (its bar keeps its own top edge, TBAR_OLD)


def _lr(p):
    """Stem + t's foot turned up: the top-left quarter ring (centre (R, R)) and a straight arm of t's length."""
    S, R = p["S"], p["R"]
    w = R + S / 2 + p["tw_extra"]
    q = _ring(R, R, R, R - S).intersection(box(0, R, R, X))
    return unary_union([box(0, 0, S, R), q, box(R, X - S, w, X)]), w


def _ls(p):
    """Two round bowls + a straight waist + straight arms (s6), horizontals Ts = 0.85 H: bowl outer radius
    ro = (X + Ts) / 4, inner ellipse ro - S by ro - Ts; the upper bowl's left half, the lower bowl's right half."""
    S = p["S"]; Ts = K_SZ * _hthick(S); W = S_WIDTH * 2 * p["Rr"]
    ro = (X + Ts) / 4; rxi, ryi = ro - S, ro - Ts
    cxu, cxl, cyu, cyl = ro, W - ro, X - ro, ro

    def half(cx, cy, right):
        ring = _disc(cx, cy, ro).difference(affinity.scale(_disc(cx, cy, 1), rxi, ryi, origin=(cx, cy)))
        return ring.intersection(box(cx, cy - ro - 1, cx + ro + 1, cy + ro + 1) if right
                                 else box(cx - ro - 1, cy - ro - 1, cx, cy + ro + 1))
    parts = [half(cxu, cyu, False), half(cxl, cyl, True), box(cxu, X - Ts, W, X), box(0, 0, cxl, Ts),
             box(cxu, 2 * ro - Ts, cxl, 2 * ro)]
    return unary_union(parts), W


def _solve(f, lo, hi):
    flo = f(lo)
    for _ in range(100):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def k_geometry(S: float) -> dict:
    """k (kK): arm and leg at one angle al, both lower edges from the stem at (S, y0), their far corners on x = K_WIDTH
    (n's width). Returns al, y0, T (the diagonal thickness 0.92 H), xa (arm's lower edge on the x-height) and xl (leg's
    lower edge on the baseline)."""
    T = _K["e_tb"] * _hthick(S); W = K_WIDTH
    al = _solve(lambda a: (2 * (W - S) - T / math.sin(a)) * math.tan(a) - X, 0.2, 1.4)
    y0 = X - (W - S) * math.tan(al)
    return dict(al=al, y0=y0, T=T, xa=S + (X - y0) / math.tan(al), xl=S + y0 / math.tan(al))


def _lk(p):
    S = p["S"]; k = k_geometry(S); al, y0, T = k["al"], k["y0"], k["T"]
    ta, dv = math.tan(al), T / math.cos(al)
    arm_low = lambda x: y0 + (x - S) * ta  # noqa: E731
    leg_low = lambda x: y0 - (x - S) * ta  # noqa: E731
    xa, xl = k["xa"], k["xl"]
    arm = Polygon([(S - 10, arm_low(S - 10)), (xa, X), (xa - T / math.sin(al), X), (S - 10, arm_low(S - 10) + dv)])
    leg = Polygon([(S - 10, leg_low(S - 10)), (xl, 0), (xl + T / math.sin(al), 0), (S - 10, leg_low(S - 10) + dv)])
    leg = leg.intersection(Polygon([(-10, -50), (900, -50), (900, arm_low(900) + dv), (-10, arm_low(-10) + dv)]))
    return unary_union([box(0, 0, S, H), arm, leg]), K_WIDTH


def _round_path(pts, rad, n=64):
    """Polyline with every inner corner replaced by a circular arc of radius rad."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = (a[0] - b[0], a[1] - b[1]); v = (c[0] - b[0], c[1] - b[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        u = (u[0] / lu, u[1] / lu); v = (v[0] / lv, v[1] / lv)
        ang = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
        t = rad / math.tan(ang / 2)
        p1 = (b[0] + u[0] * t, b[1] + u[1] * t); p2 = (b[0] + v[0] * t, b[1] + v[1] * t)
        bis = (u[0] + v[0], u[1] + v[1]); lb = math.hypot(*bis); bis = (bis[0] / lb, bis[1] / lb)
        dc = rad / math.sin(ang / 2); C = (b[0] + bis[0] * dc, b[1] + bis[1] * dc)
        a1 = math.atan2(p1[1] - C[1], p1[0] - C[0]); a2 = math.atan2(p2[1] - C[1], p2[0] - C[0])
        d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        out += [(C[0] + rad * math.cos(a1 + d * i / n), C[1] + rad * math.sin(a1 + d * i / n)) for i in range(n + 1)]
    out.append(pts[-1])
    return out


def vw_geometry(kind: str, S: float) -> dict:
    """Centreline of v or w: stroke T = 0.92 H with level ends, bends of centreline radius BEND x T, the bottom bends
    moved down (w's middle peak up) so the round outer side just reaches the baseline (x-height). Returns T, rad, the
    width W and the centreline points (before rounding)."""
    T = _K["e_tb"] * _hthick(S); rad = BEND * T
    W = V_WIDTH if kind == "v" else W_WIDTH
    q = W / 2 if kind == "v" else W / 4
    yb, yt, tx = 0.0, X, T
    for _ in range(60):
        al = math.atan2(X - yb, q - tx)
        tx = T / 2 / math.sin(al)
        yb = T / 2 - (rad / math.sin(math.pi / 2 - al) - rad)
        if kind == "w":
            al2 = math.atan2(yt - yb, W / 2 - q)
            yt = X - T / 2 + (rad / math.sin(math.pi / 2 - al2) - rad)
    pts = [(tx, X), (q, yb), (W - tx, X)] if kind == "v" else [(tx, X), (q, yb), (W / 2, yt), (3 * q, yb), (W - tx, X)]
    return dict(T=T, rad=rad, W=W, pts=pts)


def _vw(kind, p):
    g = vw_geometry(kind, p["S"]); T, rad, W, pts = g["T"], g["rad"], g["W"], g["pts"]

    def extend(a, b):
        d = (a[0] - b[0], a[1] - b[1]); n = math.hypot(*d)
        return (a[0] + d[0] / n * 40, a[1] + d[1] / n * 40)
    pts = [extend(pts[0], pts[1])] + pts[1:-1] + [extend(pts[-1], pts[-2])]
    shape = LineString(_round_path(pts, rad)).buffer(T / 2, cap_style=2, join_style=1, quad_segs=64)
    return shape.intersection(box(-50, 0, W + 50, X)), W


def _lv(p):
    return _vw("v", p)


def _lw(p):
    return _vw("w", p)


def x_geometry(S: float) -> dict:
    """x: two strokes of thickness T = 0.92 H crossing at mid x-height, level ends, each stroke's outer top corner on
    x = 0 or X_WIDTH. Returns T, tx (half the level end's length) and W."""
    T = _K["e_tb"] * _hthick(S); W = X_WIDTH
    tx = T / 2 / math.sin(math.atan2(X, W - T))
    for _ in range(40):
        tx = T / 2 / math.sin(math.atan2(X, W - 2 * tx))
    return dict(T=T, tx=tx, W=W)


def _band(p0, p1, T):
    (x0, y0), (x1, y1) = p0, p1
    hw = T / 2 / math.sin(math.atan2(abs(y1 - y0), abs(x1 - x0)))
    return Polygon([(x0 - hw, y0), (x0 + hw, y0), (x1 + hw, y1), (x1 - hw, y1)])


def _lx(p):
    g = x_geometry(p["S"]); T, tx, W = g["T"], g["tx"], g["W"]
    return _band((tx, X), (W - tx, 0), T).union(_band((W - tx, X), (tx, 0), T)).intersection(box(0, 0, W, X)), W


def _lz(p):
    """One stroke: top bar -> diagonal -> bottom bar, thickness Tz = 0.85 H, width Z_WIDTH; the two bends of centreline
    radius BEND x Tz, the stroke's ends cut vertically at x = 0 and x = Z_WIDTH."""
    T = K_SZ * _hthick(p["S"]); W = Z_WIDTH
    pts = [(-5, X - T / 2), (W, X - T / 2), (0, T / 2), (W + 5, T / 2)]
    g = LineString(_round_path(pts, BEND * T)).buffer(T / 2, cap_style=2, join_style=1, quad_segs=64)
    return g.intersection(box(0, 0, W, X)), W


_LOWER = dict(c=_lc, d=_ld, f=_lf, g=_lg, h=_lh, i=_li, j=_lj, k=_lk, m=_lm, n=_ln, o=_lo, p=_lp, q=_lq, r=_lr,
              s=_ls, u=_lu, v=_lv, w=_lw, x=_lx, y=_ly, z=_lz)
LETTERS = "".join(sorted({*_GLYPH, *_LOWER}))  # the letters with oracle outlines, in alphabetical order
LOGO_TEXT = "betlab"  # the wordmark: typed in text, the font's calt sets it with the logo alternates
LOGO_LETTERS = "betla"  # the wordmark's letters: each has a logo-spaced alternate besides its text-spaced glyph
LOGO_SUFFIX = ".logo"


def logo_name(ch: str) -> str:
    """Glyph name of the logo-spaced alternate of wordmark letter `ch` (the font's calt puts it in "betlab")."""
    return ch + LOGO_SUFFIX


def _finish(g, p):
    """Round convex corners and stroke ends with radius `corner` (opening), then flip to y up."""
    c = p["corner"]
    if c:
        g = g.buffer(-c, join_style=1, quad_segs=32).buffer(c, join_style=1, quad_segs=32)
    return affinity.scale(g, 1, -1, origin=(0, H / 2))


def _open(g, p):
    """Round convex corners and stroke ends with radius `corner` (opening), y up already."""
    c = p["corner"]
    if c:
        g = g.buffer(-c, join_style=1, quad_segs=32).buffer(c, join_style=1, quad_segs=32)
    return g


def _drop(ch: str, g):
    """A ring letter (DROPPED) built on the baseline, drawn O lower: its round top and bottom pass both lines by O."""
    return affinity.translate(g, 0, -O) if ch in DROPPED else g


def glyph(ch: str, S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> Polygon:
    """One glyph, y up (baseline 0, ascender top 365, descenders to -D). The wordmark letters' ink starts at x = 0 (for
    `l` it spans 0..lw, lw = 1.05 S); the others sit in their own box from x = 0 (j's foot and the long feet of g and
    y reach left of their stem). Round strokes pass the lines by O (the ring letters DROPPED; the a's and g's bowl only the x-height).
    `round` scales the corner radius (0 = sharp corners, no opening); `ebar` as in `params` (only the e follows it)."""
    if ch not in _GLYPH and ch not in _LOWER:  # figures and symbols, by glyph name (docs/.../figures-punctuation)
        from . import symbols
        return symbols.oracle(ch, S, opsz_h, round)
    p = full_params(S, opsz_h, round, ebar)
    if ch in _GLYPH:
        g, _ = _GLYPH[ch](0, p)
        return _drop(ch, _finish(g, p))
    g, _ = _LOWER[ch](dict(p, opsz_h=opsz_h))
    return _drop(ch, _open(g, p))


def advance_box(ch: str, S: float) -> float:
    """The letter's design width (its box from x = 0), drawing units."""
    p = full_params(S)
    return (_GLYPH[ch](0, p) if ch in _GLYPH else _LOWER[ch](dict(p, opsz_h=None)))[1]


def word(S: float, opsz_h: float | None = None, text: str = "betlab", round: float = 1.0,
         ebar: float = 0.0) -> list[tuple[str, Polygon, float, float]]:
    """The word, y up, as (char, polygon, nominal box left x, nominal width w); first glyph x0 = 0.

    PoC semantics: w is 2R (b), 2Rr (e), 2 Ra = 269.5 (a, a_bowl), tw = R + S/2 + 0.5 (t), S (l); next x = x + w + G.
    The `l` polygon is wider (lw) and shifted left by (lw - S) / 2 from its nominal box,
    so it grows into the gaps without pushing the next glyph.
    """
    p = full_params(S, opsz_h, round, ebar); x = p["x0"]; out = []
    for ch in text:
        if ch == "l" and p["lw"]:
            g, _ = _l(x - (p["lw"] - p["S"]) / 2, p); w = p["S"]
        else:
            g, w = _GLYPH[ch](x, p)
        out.append((ch, _drop(ch, _finish(g, p)), x, w)); x += w + p["G"]
    return out


def sidebearings(S: float, opsz_h: float | None = None, round: float = 1.0) -> dict[str, tuple[float, float]]:
    """Per glyph (left sidebearing, advance) in drawing units: LSB = RSB = G/2 around the nominal box,
    advance = w + G; `l` (lw wide on a nominal width S) reaches (lw - S)/2 into each sidebearing.
    Spacing does not depend on `round`; the argument is passed through for symmetry."""
    p = full_params(S, opsz_h, round)
    G = p["G"]
    out = {}
    for ch, _, _, w in word(S, opsz_h, "betla", round):
        overhang = (p["lw"] - S) / 2 if ch == "l" else 0
        out[ch] = (G / 2 - overhang, w + G)
    return out
