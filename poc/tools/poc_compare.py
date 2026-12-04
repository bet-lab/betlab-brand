import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import detail
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
OUT = POC + ""
GAPS = (100, 108, 122, 112, 96)
# 원본 Comfortaa: 서체에 든 간격(커닝 포함 la −30) 그대로, 원래 l
def typed(w):
    f = detail.inst(w); gs = f.getGlyphSet(); cm = f.getBestCmap(); x = 0; d = []
    kern = {("l", "a"): -30}
    prev = None
    for ch in "betlab":
        if prev: x += kern.get((prev, ch), 0)
        g = cm[ord(ch)]; pen = SVGPathPen(gs); gs[g].draw(TransformPen(pen, (1, 0, 0, -1, x, 0))); d.append(pen.getCommands())
        x += f["hmtx"][g][0]; prev = ch
    return {"d": " ".join(d), "w": x}
V = {"orig600": typed(600), "orig700": typed(700), "now800": detail.compose2(w=800, gaps=GAPS),
     "wide800": detail.compose2(w=800, gaps=GAPS, e_mode="wide"), "geo800": detail.compose2(w=800, gaps=GAPS, e_mode="geo")}
E = {"orig700": detail.glyph_svg(detail.glyph_path(700, "e")), "now800": detail.glyph_svg(detail.glyph_path(800, "e")),
     "wide800": detail.glyph_svg(detail.e_wide(800)), "geo800": detail.glyph_svg(detail.e_geo(800))}
O = detail.glyph_svg(detail.glyph_path(800, "o"))
json.dump({"V": V, "E": E, "O": O}, open(OUT + "compare.json", "w"))
print({k: round(v["w"]) for k, v in V.items()}, {k: [round(b) for b in v["bounds"]] for k, v in E.items()})
