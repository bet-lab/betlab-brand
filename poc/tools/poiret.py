"""Poiret One(가는 기하형)을 x-높이 기준으로 Comfortaa에 맞추고 윤곽을 바깥으로 불려(굵게) betlab을 만든다. Comfortaa 글자와 섞을 수 있다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import math, json, sys, os
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
ROOT = POC
def flatten(rec, steps=16):
    rings = []; cur = []; start = None; p0 = None
    for op, args in rec.value:
        if op == "moveTo": cur = [args[0]]; p0 = args[0]
        elif op == "lineTo": cur.append(args[0]); p0 = args[0]
        elif op == "qCurveTo":
            pts = list(args); offs, end = pts[:-1], pts[-1]
            ons = [((offs[i][0] + offs[i+1][0]) / 2, (offs[i][1] + offs[i+1][1]) / 2) for i in range(len(offs) - 1)] + [end]
            a = p0
            for c, b in zip(offs, ons):
                for k in range(1, steps + 1):
                    t = k / steps; cur.append(((1-t)**2*a[0] + 2*(1-t)*t*c[0] + t*t*b[0], (1-t)**2*a[1] + 2*(1-t)*t*c[1] + t*t*b[1]))
                a = b
            p0 = end
        elif op == "curveTo":
            c1, c2, b = args; a = p0
            for k in range(1, steps + 1):
                t = k / steps; mt = 1 - t
                cur.append((mt**3*a[0] + 3*mt*mt*t*c1[0] + 3*mt*t*t*c2[0] + t**3*b[0], mt**3*a[1] + 3*mt*mt*t*c1[1] + 3*mt*t*t*c2[1] + t**3*b[1]))
            p0 = b
        elif op in ("closePath", "endPath"):
            if len(cur) > 2: rings.append(cur)
            cur = []
    return rings
def glyph_geom(font, ch):
    gs = font.getGlyphSet(); g = font.getBestCmap()[ord(ch)]; rec = RecordingPen(); gs[g].draw(rec)
    geom = None
    for r in flatten(rec):
        p = Polygon(r).buffer(0)
        geom = p if geom is None else geom.symmetric_difference(p)
    return geom, font["hmtx"][g][0]
POIRET = TTFont(ROOT + "fonts/poiret/PoiretOne-Regular.ttf")
def poiret(ch, xh=547, grow=0, join="round"):
    g, adv = glyph_geom(POIRET, ch); s = xh / 450
    g = affinity.scale(g, s, s, origin=(0, 0))
    if grow: g = g.buffer(grow, join_style={"round": 1, "mitre": 2}[join], mitre_limit=3)
    return g
def stem_width(g, y):
    from shapely.geometry import LineString
    inter = g.intersection(LineString([(-100, y), (1200, y)]))
    segs = [inter] if inter.geom_type == "LineString" else list(getattr(inter, "geoms", []))
    return [round(s.length) for s in segs]
def compose(geoms, gaps):
    placed = []; x = 0
    for i, g in enumerate(geoms):
        if i:
            pg, px = placed[-1]
            # 앞 글자 오른쪽 끝에 붙여 놓고 최소 거리로 간격을 맞춘다
            g0 = affinity.translate(g, px + pg.bounds[2] - g.bounds[0] + 200, 0)
            d = affinity.translate(pg, px, 0).distance(g0)
            x = px + pg.bounds[2] - g.bounds[0] + 200 - (d - gaps[i - 1])
        placed.append((g, x))
    shapes = [affinity.translate(g, x, 0) for g, x in placed]
    return unary_union(shapes), shapes
def to_svg_d(geom):
    gs = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    d = ""
    for p in gs:
        for ring in [p.exterior] + list(p.interiors):
            d += "M" + " L".join(f"{x:.1f},{-y:.1f}" for x, y in ring.coords) + " Z "
    return d
if __name__ == "__main__":
    g = poiret("b"); print("poiret b stem widths @650 (scaled):", stem_width(g, 650), "@300", stem_width(g, 300))
    e = poiret("e"); print("e widths @150:", stem_width(e, 150), "bounds", [round(v) for v in e.bounds])
