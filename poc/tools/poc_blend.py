import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import poiret as P, detail
from fontTools.pens.recordingPen import RecordingPen
from shapely.geometry import Polygon
from shapely import affinity
OUT = P.ROOT
def pathops_to_shapely(pp):
    rec = RecordingPen(); pp.draw(rec); geom = None
    for r in P.flatten(rec):
        p = Polygon(r).buffer(0); geom = p if geom is None else geom.symmetric_difference(p)
    return geom
def comf(ch, w=800):
    return pathops_to_shapely(detail.straight_l(w) if ch == "l" else detail.glyph_path(w, ch))
GAPS = (100, 108, 122, 112, 96); GROW = 36.5
V = {}
def put(k, geoms):
    u, shapes = P.compose(geoms, GAPS); V[k] = {"d": P.to_svg_d(u), "w": u.bounds[2], "e": P.to_svg_d(affinity.translate(geoms[1], -geoms[1].bounds[0] + 60, 0))}
put("v0", [P.poiret(c) for c in "betlab"])
put("v1", [P.poiret(c, grow=GROW) for c in "betlab"])
put("v2", [P.poiret(c, grow=GROW, join="mitre") for c in "betlab"])
put("v3", [P.poiret(c, xh=469, grow=35.7) for c in "betlab"])
put("v4", [comf("b"), P.poiret("e", grow=GROW), comf("t"), comf("l"), comf("a"), comf("b")])
put("v5", [P.poiret("b", grow=GROW), P.poiret("e", grow=GROW), comf("t"), comf("l"), P.poiret("a", grow=GROW), P.poiret("b", grow=GROW)])
J = json.load(open(OUT + "eflat.json"))
V["now"] = {"d": J["flat"]["d"].replace("", ""), "w": J["flat"]["w"], "e": None, "now": True}
json.dump(V, open(OUT + "blend.json", "w"))
print({k: round(v["w"]) for k, v in V.items()})

# G: Poiret 원(o)으로 만든 수평 e + 둥근 끝, 곧은 l, Comfortaa 키(x-높이 469)
from shapely.geometry import box, LineString, Point
XH = 469; GR = 35.7
o = P.poiret("o", xh=XH, grow=GR); ox0, oy0, ox1, oy1 = o.bounds; cx, cy = (ox0 + ox1) / 2, (oy0 + oy1) / 2; Ro = (ox1 - ox0) / 2
th = 2 * GR + 39 * XH / 547 * (547 / 450) * (450 / 450)  # 대략의 획 굵기
th = P.stem_width(o, cy)[0]
bar_h = th * 0.92
bar = box(cx - Ro + th * 0.5, cy - bar_h / 2, cx + Ro, cy + bar_h / 2).intersection(Point(cx, cy).buffer(Ro, 128))
yt = oy0 + (cy - bar_h / 2 - oy0) * 0.45
cut = box(cx + th * 0.2, yt, cx + Ro + 50, cy - bar_h / 2)
eg = o.difference(cut).union(bar).buffer(-18, join_style=1).buffer(18, join_style=1)
pb = P.poiret("b", xh=XH, grow=GR)
asc = pb.bounds[3]; lx = 60
lst = LineString([(lx + th / 2, th / 2), (lx + th / 2, asc - th / 2)]).buffer(th / 2, cap_style=1)
put("v6", [pb, eg, P.poiret("t", xh=XH, grow=GR), lst, P.poiret("a", xh=XH, grow=GR), pb])
V["v6"]["th"] = th
json.dump(V, open(OUT + "blend.json", "w"))
print("v6", round(V["v6"]["w"]), "stroke", round(th))
