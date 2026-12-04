"""Comfortaa 600 글자 윤곽을 뽑아 betlab을 SVG로 조판한다. 간격(gaps)을 직접 줄 수 있다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import RecordingPen

import os
FONT = os.environ.get("WM_FONT", POC + "fonts/comfortaa/Comfortaa-600.ttf")
f = TTFont(FONT); gs = f.getGlyphSet(); cmap = f.getBestCmap(); hmtx = f["hmtx"]

def glyph(ch):
    g = cmap[ord(ch)]; bp = BoundsPen(gs); gs[g].draw(bp)
    return g, hmtx[g][0], bp.bounds

def ink_profile(ch, ys):
    """각 높이 y에서 글자 잉크의 왼쪽·오른쪽 끝 x (없으면 None). 간격을 광학적으로 재는 데 쓴다."""
    from fontTools.pens.basePen import BasePen
    import math
    rec = RecordingPen(); gs[cmap[ord(ch)]].draw(rec)
    # 곡선을 잘게 펴서 선분 목록을 만든다
    segs = []; cur = None; start = None
    def lerp(a,b,t): return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
    for op, args in rec.value:
        if op == "moveTo": cur = start = args[0]
        elif op == "lineTo": segs.append((cur,args[0])); cur = args[0]
        elif op == "qCurveTo":
            pts = list(args); p0 = cur
            # TrueType implied on-curve points
            offs = pts[:-1]; end = pts[-1]
            ons = []
            for i in range(len(offs)-1):
                ons.append(((offs[i][0]+offs[i+1][0])/2,(offs[i][1]+offs[i+1][1])/2))
            ons.append(end)
            a = p0
            for c, b in zip(offs, ons):
                prev = a
                for k in range(1, 13):
                    t = k/12; p = ((1-t)**2*a[0]+2*(1-t)*t*c[0]+t*t*b[0], (1-t)**2*a[1]+2*(1-t)*t*c[1]+t*t*b[1])
                    segs.append((prev,p)); prev = p
                a = b
            cur = end
        elif op == "curveTo":
            c1,c2,b = args; a = cur; prev = a
            for k in range(1,13):
                t=k/12; mt=1-t
                p=(mt**3*a[0]+3*mt*mt*t*c1[0]+3*mt*t*t*c2[0]+t**3*b[0], mt**3*a[1]+3*mt*mt*t*c1[1]+3*mt*t*t*c2[1]+t**3*b[1])
                segs.append((prev,p)); prev=p
            cur = b
        elif op in ("closePath","endPath"):
            if cur and start and cur != start: segs.append((cur,start))
            cur = start
    out = []
    for y in ys:
        xs = []
        for (x0,y0),(x1,y1) in segs:
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y-y0)*(x1-x0)/(y1-y0))
        out.append((min(xs), max(xs)) if xs else None)
    return out

def compose(text, gaps=None, tracking=0):
    """gaps: 이웃 글자의 잉크 사이 최소 간격(폰트 단위) 목록. None이면 원래 advance(+tracking)를 쓴다."""
    x = 0; parts = []; placed = []
    for i, ch in enumerate(text):
        g, adv, (xmin,ymin,xmax,ymax) = glyph(ch)
        if gaps is not None and i > 0:
            pch, px = placed[-1]
            ys = list(range(0, 781, 10))
            pl = ink_profile(pch, ys); cl = ink_profile(ch, ys)
            # 같은 높이에서 앞 글자 오른쪽 끝과 이 글자 왼쪽 끝의 최소 거리가 gaps[i-1]이 되도록 x를 정한다
            need = max((p[1] + px) - c[0] for p, c in zip(pl, cl) if p and c)
            x = need + gaps[i-1]
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (1,0,0,-1,x,0))
        gs[g].draw(tp)
        parts.append(pen.getCommands()); placed.append((ch, x))
        if gaps is None: x += adv + tracking
    last_ch, last_x = placed[-1]
    width = last_x + glyph(last_ch)[2][2]
    return " ".join(parts), width, placed

if __name__ == "__main__":
    spec = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    d, w, placed = compose("betlab", spec.get("gaps"), spec.get("tracking", 0))
    print(json.dumps({"d": d, "width": w, "placed": placed}))
