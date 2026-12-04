"""옛 로고 글자를 규칙 몇 개(획 S, 반지름 R·Rr, 높이, 간격 G)로 다시 짓는 시스템 서체. 좌표는 옛 로고 그림(2000×365, y 아래로)과 같다."""
from shapely.geometry import Point, box
from shapely.ops import unary_union
from shapely import affinity
P0 = dict(S=64, R=132.5, Rr=137, H=365, G=26, bar=(-25, 31), slot=18, tbar=(150, 215), tw_extra=0.5, lw=None, x0=562, e_tb=None, a_S=None, corner=0)
def disc(cx, cy, r): return Point(cx, cy).buffer(r, 256)
def b(x0, p):
    S, R, H = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H - R
    # 물방울 고리: 왼쪽 위 모서리만 각지고(줄기와 만나는 곳) 나머지는 원
    outer = disc(cx, cy, R).union(box(x0, cy - R, cx, cy)); inner = disc(cx, cy, r).union(box(x0 + S, cy - r, cx, cy))
    return box(x0, 0, x0 + S, cy).union(outer.difference(inner)), 2 * R
def e(x0, p):
    S, Rr, H = p["S"], p["Rr"], p["H"]; r = Rr - S; cx, cy = x0 + Rr, H - Rr
    ry = Rr - (p["e_tb"] or S)  # 위아래 획 굵기만 따로(타원 속공간)
    inner = affinity.scale(disc(cx, cy, 1), r, ry, origin=(cx, cy))
    ring = disc(cx, cy, Rr).difference(inner)
    bt, bb = cy + p["bar"][0], cy + p["bar"][1]
    bar = box(cx - r - 2, bt, cx + Rr, bb).intersection(disc(cx, cy, Rr))
    slot = box(cx, bb, cx + Rr + 5, bb + p["slot"])
    return ring.union(bar).difference(slot), 2 * Rr
def t(x0, p):
    S, R, H = p["S"], p["R"], p["H"]; r = R - S; cx, cy = x0 + R, H - R; tw = R + S / 2 + p["tw_extra"]
    hook = disc(cx, cy, R).difference(disc(cx, cy, r)).intersection(box(x0, cy, cx, H))
    g = unary_union([box(x0, 0, x0 + S, cy), hook, box(cx, H - S, x0 + tw, H), box(x0 + S, p["tbar"][0], x0 + tw, p["tbar"][1])])
    return g, tw
def l(x0, p):
    w = p["lw"] or p["S"]; return box(x0, 0, x0 + w, p["H"]), w
def a(x0, p):
    S, Rr, H = (p["a_S"] or p["S"]), p["Rr"], p["H"]; r = Rr - S; cx, cy = x0 + Rr, H - Rr
    outer = disc(cx, cy, Rr).union(box(cx, cy, cx + Rr, H)); inner = disc(cx, cy, r).union(box(cx, cy, cx + r, cy + r))
    return outer.difference(inner), 2 * Rr
GLYPH = dict(b=b, e=e, t=t, l=l, a=a)
def word(p=None, text="betlab"):
    p = dict(P0, **(p or {})); x = p["x0"]; out = []
    for ch in text:
        if ch == "l" and p["lw"]:  # l만 굵게: 양옆 간격 안으로 반씩 넓히고, 뒤 글자는 밀지 않는다
            g, _ = l(x - (p["lw"] - p["S"]) / 2, p); w = p["S"]
        else:
            g, w = GLYPH[ch](x, p)
        c = p["corner"]
        if c: g = g.buffer(-c, join_style=1, quad_segs=32).buffer(c, join_style=1, quad_segs=32)  # 볼록한 모서리·획 끝을 반지름 c로
        out.append((ch, g, x, w)); x += w + p["G"]
    return out
def svg_d(g):
    gs = [g] if g.geom_type == "Polygon" else list(g.geoms); d = ""
    for poly in gs:
        for ring in [poly.exterior] + list(poly.interiors):
            d += "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in ring.coords) + " Z "
    return d
def raster(geoms, W=2000, H=365):
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(im)
    for g in geoms:
        for poly in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            dr.polygon(list(poly.exterior.coords), fill=255)
            for hole in poly.interiors: dr.polygon(list(hole.coords), fill=0)
    return np.array(im) > 127
