"""Legibility checks for the system typeface (ported from poc/tools sysfont.features and the PoC verdict)."""
from .reference import full_params

LIMIT = 0.45


def white_features(S: float, opsz_h: float | None = None, ebar: float = 0.0) -> dict[str, float]:
    """White-space sizes in picture units (365 high); used to judge clogging at small sizes."""
    p = full_params(S, opsz_h, 1.0, ebar); Rr, R = p["Rr"], p["R"]
    ry = Rr - p["e_tb"]
    up = ry + p["bar"][0]
    lo = ry - p["bar"][1]
    # the e's right gap runs from its level arm (thickness e_tb) to the bar's underside: the lower counter's height
    return {"e 위 속공간": up, "e 틈": lo, "e 아래 속공간": lo, "a 속공간": 2 * (Rr - S), "b 속공간": 2 * (R - S),
            "글자 사이": p["G"] - ((p["lw"] - S) / 2), "t 가로획 아래": (p["H"] - S) - p["tbar"][1]}


def verdict(S: float, h: float | None, opsz_h: float | None = None, ebar: float = 0.0) -> list[str]:
    """Issues for weight S rendered `h` px tall (None = large). Empty list = pass.
    Large: e inner spaces and below-crossbar space must be >= LIMIT * S. At h: no white feature under 1 px."""
    f = white_features(S, opsz_h, ebar); issues = []
    for k in ("e 위 속공간", "e 아래 속공간", "t 가로획 아래"):
        if f[k] < LIMIT * S: issues.append(f"{k} 막힘({f[k]:.0f})")
    if h:
        for k, v in f.items():
            if v * h / 365 < 1.0: issues.append(f"{k} {v*h/365:.1f}px")
    return issues


def ebar_room(S: float) -> tuple[float, float]:
    """(down, up): how far (drawing units) the e bar can move from its original position (ebar 0) before the
    lower opening (the lower counter, which is also the e's right gap) or the upper counter falls below LIMIT * S. The
    letter gaps do not depend on the bar position, so this is the whole e envelope of `verdict` for the bar height. The EBAR axis
    (-10..16) fits inside it up to S 70, the editor's heaviest weight; at S 72 EBAR -10 closes the lower
    opening (room 9.14) and at S 80 EBAR 16 the upper counter too (room 7.09)."""
    f = white_features(S, None, ebar=0.0)  # room is measured from the original bar, not the font's default EBAR 4
    return f["e 아래 속공간"] - LIMIT * S, f["e 위 속공간"] - LIMIT * S
