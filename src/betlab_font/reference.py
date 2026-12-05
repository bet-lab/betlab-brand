"""Oracle geometry for the betlab wordmark system typeface (ported from poc/tools).

Every detail is a ratio of stroke thickness S, measured on the old logo (S = 64).
`params` stays in the PoC picture coordinates (2000x365, y DOWN, top of the ascender = 0,
baseline = 365): `bar` and `tbar` are NOT flipped. `glyph` and `word` return y-UP polygons
(baseline y = 0, ascender top y = 365; y' = 365 - y).
"""
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

H = 365
_P0 = dict(S=64, R=132.5, Rr=137, H=H, G=26, bar=(-25, 31), slot=18, tbar=(150, 215), tw_extra=0.5,
           lw=None, x0=0, e_tb=None, a_S=None, corner=0)
_K = dict(bar=56 / 64, slot=0.36, e_tb=59 / 64, lw=67 / 64, corner=0.2, bar_off=3 / 64)


# Optical sizes, as wordmark heights h in px (CSS font-size = h / 0.73). Up to SMALL_H the small cut keeps the
# letter gaps >= 1.3 px on screen; from NORMAL_H (font-size 56) it is the normal cut. `slot` is the old e's slot rule
# (0.36 S, owner decision 2026-12-05; 1.3 px in the small cut, shrinking linearly in h through the transition): the
# e itself now opens through its level arm (its right gap is the lower counter) and no longer uses it; the c is
# opened at the old e's lower terminal height of the normal cut, and the corner radius keeps its cap.
SMALL_H = 24
NORMAL_FS = 56
NORMAL_H = 0.73 * NORMAL_FS  # 40.88


def _hthick(S: float) -> float:
    """Reference thickness of horizontal strokes (e bar, e top/bottom, t crossbar).
    Above S = 64 they grow with the square root, slower than the verticals."""
    return S if S <= 64 else 64 * (S / 64) ** 0.5


def params(S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> dict:
    """Ratio-defined parameters (keys S, bar, slot, e_tb, lw, corner, tbar, G).

    PoC image coordinates, y down: `bar` = (top, bottom) offsets from the e circle centre
    (+ = down); `tbar` = (top, bottom) of the t crossbar measured from the top of the 365 box.
    `opsz_h` (rendered height in px) picks the optical size: up to SMALL_H (24) the small cut, slot (the old e slot
    rule, see the note on SMALL_H) and G >= 1.3 px on screen; between SMALL_H and NORMAL_H (40.88, font-size 56) the transition, the slot linear in
    h from its SMALL_H value down to the normal 0.36 S (never below) and G as at SMALL_H; None or
    >= NORMAL_H the normal cut.
    `round` scales the corner radius: 1 = the full fillets (the font's CRNR 100), 0 = sharp corners.
    `ebar` moves the e bar centre up by that many drawing units (the font's EBAR; negative = down), after its
    offset below the circle centre. The defaults reproduce the original formula exactly (the font's default is
    EBAR 4, build.EBAR_DEFAULT).
    """
    k = _K; Hh = _hthick(S)
    bar_t = k["bar"] * Hh; off = k["bar_off"] * Hh - ebar
    slot = k["slot"] * S; G = 26
    if opsz_h and opsz_h < NORMAL_H:
        h = min(opsz_h, SMALL_H)
        small_slot = max(slot, 1.3 * H / h); G = max(G, 1.3 * H / h)
        t = max(opsz_h - SMALL_H, 0) / (NORMAL_H - SMALL_H)
        slot = max(slot, (1 - t) * small_slot + t * slot)
    c = round * min(k["corner"] * S, 0.45 * bar_t, 0.45 * slot + 6)
    return dict(S=S, bar=(off - bar_t / 2, off + bar_t / 2), slot=slot, e_tb=k["e_tb"] * Hh,
                lw=k["lw"] * S, corner=c, tbar=(150, 150 + 65 / 64 * Hh), G=G)


def e_levels(S: float, ebar: float = 0.0) -> tuple[float, float]:
    """(top, underside) of the e bar, y up (baseline 0), at weight S and EBAR `ebar`; the bar does not depend on the
    optical size."""
    bar = params(S, None, ebar=ebar)["bar"]
    return _P0["Rr"] - bar[0], _P0["Rr"] - bar[1]


def full_params(S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> dict:
    """`params` merged over the base constants (R, Rr, H, ...), still y down. For checks and tools."""
    return dict(_P0, **params(S, opsz_h, round, ebar))


def _disc(cx, cy, r):
    return Point(cx, cy).buffer(r, 256)


def _b(x0, p):
    S, R, H_ = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H_ - R
    outer = _disc(cx, cy, R).union(box(x0, cy - R, cx, cy)); inner = _disc(cx, cy, r).union(box(x0 + S, cy - r, cx, cy))
    return box(x0, 0, x0 + S, cy).union(outer.difference(inner)), 2 * R


def _e(x0, p):
    """Ring (outer circle, elliptical counter) + bar; below the bar the right half is open and the lower stroke runs
    out from the ring's bottom (x = Rr) as a level arm of thickness e_tb to the right end x = 2 Rr, cut vertically
    (owner decision 2026-12-05, round 12). The right gap is the lower counter's height, so the e does not depend on
    the optical size."""
    S, Rr, H_ = p["S"], p["Rr"], p["H"]; r = Rr - S; cx, cy = x0 + Rr, H_ - Rr
    tb = p["e_tb"] or S
    inner = affinity.scale(_disc(cx, cy, 1), r, Rr - tb, origin=(cx, cy))
    ring = _disc(cx, cy, Rr).difference(inner)
    bt, bb = cy + p["bar"][0], cy + p["bar"][1]
    bar = box(cx - r - 2, bt, cx + Rr, bb).intersection(_disc(cx, cy, Rr))
    opening = box(cx, bb, cx + Rr + 5, H_ + 5)  # the right half below the bar's underside (y down)
    arm = box(cx, H_ - tb, x0 + 2 * Rr, H_)
    return ring.union(bar).difference(opening).union(arm), 2 * Rr


def _t(x0, p):
    S, R, H_ = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H_ - R; tw = R + S / 2 + p["tw_extra"]
    hook = _disc(cx, cy, R).difference(_disc(cx, cy, r)).intersection(box(x0, cy, cx, H_))
    g = unary_union([box(x0, 0, x0 + S, cy), hook, box(cx, H_ - S, x0 + tw, H_), box(x0 + S, p["tbar"][0], x0 + tw, p["tbar"][1])])
    return g, tw


def _l(x0, p):
    w = p["lw"] or p["S"]; return box(x0, 0, x0 + w, p["H"]), w


def _a(x0, p):
    S, Rr, H_ = (p["a_S"] or p["S"]), p["Rr"], p["H"]; r = Rr - S; cx, cy = x0 + Rr, H_ - Rr
    outer = _disc(cx, cy, Rr).union(box(cx, cy, cx + Rr, H_)); inner = _disc(cx, cy, r).union(box(cx, cy, cx + r, cy + r))
    return outer.difference(inner), 2 * Rr


_GLYPH = dict(b=_b, e=_e, t=_t, l=_l, a=_a)
LETTERS = "".join(sorted(_GLYPH))  # the letters with oracle outlines, in alphabetical order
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


def glyph(ch: str, S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> Polygon:
    """One glyph, y up (baseline 0, ascender top 365). Ink starts at x = 0; for `l` it spans 0..lw (lw = 1.05 S).
    `round` scales the corner radius (0 = sharp corners, no opening); `ebar` as in `params`."""
    p = full_params(S, opsz_h, round, ebar)
    g, _ = _GLYPH[ch](0, p)
    return _finish(g, p)


def word(S: float, opsz_h: float | None = None, text: str = "betlab", round: float = 1.0,
         ebar: float = 0.0) -> list[tuple[str, Polygon, float, float]]:
    """The word, y up, as (char, polygon, nominal box left x, nominal width w); first glyph x0 = 0.

    PoC semantics: w is 2R (b), 2Rr (e, a), tw = R + S/2 + 0.5 (t), S (l); next x = x + w + G.
    The `l` polygon is wider (lw) and shifted left by (lw - S) / 2 from its nominal box,
    so it grows into the gaps without pushing the next glyph.
    """
    p = full_params(S, opsz_h, round, ebar); x = p["x0"]; out = []
    for ch in text:
        if ch == "l" and p["lw"]:
            g, _ = _l(x - (p["lw"] - p["S"]) / 2, p); w = p["S"]
        else:
            g, w = _GLYPH[ch](x, p)
        out.append((ch, _finish(g, p), x, w)); x += w + p["G"]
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
