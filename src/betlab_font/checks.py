"""Legibility checks for the system typeface (ported from poc/tools sysfont.features and the PoC verdict)."""
import math

from . import reference
from .reference import full_params

LIMIT = 0.45


def white_features(S: float, opsz_h: float | None = None, ebar: float = 0.0) -> dict[str, float]:
    """White-space sizes in picture units (365 high); used to judge clogging at small sizes."""
    p = full_params(S, opsz_h, 1.0, ebar); Rr, R = p["Rr"], p["R"]
    ry = Rr - p["e_tb"]
    up = ry + p["bar"][0]
    lo = ry - p["bar"][1]
    # the e's right gap runs from its curled end's highest point (sharp corners) up to the bar's underside
    gap = reference.e_gap_white(S, opsz_h, ebar)
    out = {"e 위 속공간": up, "e 틈": gap, "e 아래 속공간": lo, "a 속공간": 2 * (reference.a_bowl(p) - S), "b 속공간": 2 * (R - S),
           "글자 사이": p["G"] - ((p["lw"] - S) / 2), "t 가로획 아래": (p["H"] - S) - p["tbar"][1]}
    return out | lowercase_white(S, opsz_h)


def lowercase_white(S: float, opsz_h: float | None = None) -> dict[str, float]:
    """The new letters' white spaces (drawing units): c's opening, s's counters (both the same height), m's and n's
    counters, the i/j dot's gap, the foot's inside (g, j, y), and the crotches of k and v measured halfway from their
    point to the glyph's edge (vertically between k's arm and leg, across v's inside). x's side crotches are half the
    x-height there by construction, so they are not listed."""
    Rr, R, X, Hh = reference._P0["Rr"], reference._P0["R"], reference.X, reference._hthick(S)
    lo, hi = reference.c_levels(S)
    Ts = reference.K_SZ * Hh
    k = reference.k_geometry(S)
    ta, dv = math.tan(k["al"]), k["T"] / math.cos(k["al"])
    k_mid = (S + dv / (2 * ta) + reference.K_WIDTH) / 2 - S  # halfway from the crotch to the right edge, from the stem
    v = reference.vw_geometry("v", S)
    (a, vtx, _), W, T = v["pts"], v["W"], v["T"]
    v_al = math.atan2(a[1] - vtx[1], vtx[0] - a[0])
    inner_top = 2 * a[0]  # the left stroke's inner edge on the x-height (its level end runs 0 .. 2 tx)
    q_y = X - (W / 2 - inner_top) * math.tan(v_al)  # where the inner edges meet
    y_mid = (q_y + X) / 2
    return {"c 열림": hi - lo, "s 속공간": (X - 3 * Ts) / 2, "m 속공간": (reference.M_WIDTH - 3 * S) / 2,
            "n 속공간": 2 * (R - S), "o 속공간": 2 * (Rr - S), "i·j 점 틈": reference.dot_gap(S, opsz_h),
            "발 안": reference.D - S, "k 갈래": 2 * k_mid * ta - dv,
            "v 갈래": W - 2 * (inner_top + (X - y_mid) / math.tan(v_al))}


def verdict(S: float, h: float | None, opsz_h: float | None = None, ebar: float = 0.0) -> list[str]:
    """Issues for weight S rendered `h` px tall (None = large). Empty list = pass.
    Large: e inner spaces and below-crossbar space must be >= LIMIT * S. At h: no white feature under 1 px."""
    f = white_features(S, opsz_h, ebar); issues = []
    for k in ("e 위 속공간", "e 아래 속공간", "t 가로획 아래", "s 속공간"):
        if f[k] < LIMIT * S: issues.append(f"{k} 막힘({f[k]:.0f})")
    if h:
        for k, v in f.items():
            if v * h / 365 < 1.0: issues.append(f"{k} {v*h/365:.1f}px")
    return issues


def ebar_room(S: float) -> tuple[float, float]:
    """(down, up): how far (drawing units) the e bar can move from its original position (ebar 0) before the
    lower counter or the upper counter falls below LIMIT * S: the e envelope of `verdict` at large sizes. (At small
    sizes the e's gap, which takes a share of the lower counter when the bar is low, also counts: see build.EBAR_RANGE.)
    The EBAR axis (-10..16) fits inside it up to S 70, the editor's heaviest weight; at S 72 EBAR -10 closes the lower
    counter (room 9.14) and at S 80 EBAR 16 the upper counter too (room 7.09)."""
    f = white_features(S, None, ebar=0.0)  # room is measured from the original bar, not the font's default EBAR 4
    return f["e 아래 속공간"] - LIMIT * S, f["e 위 속공간"] - LIMIT * S
