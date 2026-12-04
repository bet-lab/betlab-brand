"""betlab 시스템 서체 v2 — 모든 세부를 획 굵기 S의 비율로 둔다(굵기를 바꿔도 비례가 유지되게).
비율은 옛 로고(S=64)에서 잰 값: 가로줄 56/64, 틈 18/64, e 위아래 59/64, l 67/64, 모서리 반지름 0.2S."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import systematic as SY
K = dict(bar=56 / 64, slot=18 / 64, e_tb=59 / 64, lw=67 / 64, corner=0.2, bar_off=3 / 64)
def hthick(S, contrast=True):
    """가로 방향 획(e 가로줄·e 위아래·t 가로획) 굵기의 기준. 64보다 굵어지면 세로획보다 천천히 굵어진다(굵은 서체의 일반 보정)."""
    return S if (S <= 64 or not contrast) else 64 * (S / 64) ** 0.5
def params(S, opsz_h=None, k=None, contrast=True):
    k = dict(K, **(k or {})); Hh = hthick(S, contrast)
    bar_t = k["bar"] * Hh; off = k["bar_off"] * Hh
    slot = k["slot"] * S; G = 26
    if opsz_h:  # 작은 크기 판: 틈과 글자 사이가 화면에서 최소 1.3px은 되게
        slot = max(slot, 1.3 * 365 / opsz_h); G = max(G, 1.3 * 365 / opsz_h)
    c = min(k["corner"] * S, 0.45 * bar_t, 0.45 * slot + 6)
    return dict(S=S, bar=(off - bar_t / 2, off + bar_t / 2), slot=slot, e_tb=k["e_tb"] * Hh, lw=k["lw"] * S, corner=c,
                tbar=(150, 150 + 65 / 64 * Hh), G=G)
def features(S, opsz_h=None, contrast=True):
    """흰 공간 크기(그림 단위). 작은 크기에서 막히는지 판정에 쓴다."""
    p = dict(SY.P0, **params(S, opsz_h, contrast=contrast)); Rr, R = p["Rr"], p["R"]
    ry = Rr - p["e_tb"]
    up = ry + p["bar"][0]                  # e 위 속공간 세로(가로줄 윗변 ~ 고리 안쪽 위)
    lo = ry - p["bar"][1]                  # e 아래 속공간 세로(가로줄 아랫변 ~ 고리 안쪽 아래)
    return {"e 위 속공간": up, "e 틈": p["slot"], "e 아래 속공간": lo, "a 속공간": 2 * (Rr - S), "b 속공간": 2 * (R - S),
            "글자 사이": p["G"] - ((p["lw"] - S) / 2), "t 가로획 아래": (p["H"] - S) - p["tbar"][1]}
def word(S, opsz_h=None, contrast=True):
    return SY.word(params(S, opsz_h, contrast=contrast))
