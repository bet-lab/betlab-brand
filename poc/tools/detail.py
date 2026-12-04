"""B판(간격 + 곧은 l)을 굵기·이음새 깎기·파비콘 b를 바꿔 가며 SVG 경로로 만든다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import pathops, math, json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
VF = POC + "fonts/comfortaa/Comfortaa-wght.ttf"
_cache = {}
def inst(w):
    """굵기 w의 정적 인스턴스. 700을 넘으면 300→700 변화를 같은 방향으로 늘려(외삽) 만든다."""
    if w in _cache: return _cache[w]
    if w <= 700:
        _cache[w] = instantiateVariableFont(TTFont(VF), {"wght": w}); return _cache[w]
    lo, hi = inst(300), inst(700)
    f = instantiateVariableFont(TTFont(VF), {"wght": 700}); k = (w - 700) / 400
    for g in "b e t l a o".split():
        gn = f.getBestCmap()[ord(g)]
        cl, _, _ = lo["glyf"][gn].getCoordinates(lo["glyf"]); ch, _, _ = hi["glyf"][gn].getCoordinates(hi["glyf"])
        gl = f["glyf"][gn]
        if gl.isComposite(): continue
        new = [(round(xh + (xh - xl) * k), round(yh + (yh - yl) * k)) for (xl, yl), (xh, yh) in zip(cl, ch)]
        from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
        gl.coordinates = GlyphCoordinates(new); gl.recalcBounds(f["glyf"])
        al = lo["hmtx"][gn][0]; ah = hi["hmtx"][gn][0]
        f["hmtx"][gn] = (round(ah + (ah - al) * k), gl.xMin)
    _cache[w] = f; return f
def glyph_path(w, ch):
    f = inst(w); gs = f.getGlyphSet(); g = f.getBestCmap()[ord(ch)]
    p = pathops.Path(); gs[g].draw(p.getPen(glyphSet=gs)); return pathops.simplify(p)
def rrect(x0, y0, x1, y1, r):
    p = pathops.Path(); k = 0.5523 * r
    p.moveTo(x0 + r, y0); p.lineTo(x1 - r, y0); p.cubicTo(x1 - r + k, y0, x1, y0 + r - k, x1, y0 + r)
    p.lineTo(x1, y1 - r); p.cubicTo(x1, y1 - r + k, x1 - r + k, y1, x1 - r, y1); p.lineTo(x0 + r, y1)
    p.cubicTo(x0 + r - k, y1, x0, y1 - r + k, x0, y1 - r); p.lineTo(x0, y0 + r)
    p.cubicTo(x0, y0 + r - k, x0 + r - k, y0, x0 + r, y0); p.close(); return p
def circle(cx, cy, r):
    p = pathops.Path(); k = 0.5523 * r
    p.moveTo(cx + r, cy); p.cubicTo(cx + r, cy + k, cx + k, cy + r, cx, cy + r); p.cubicTo(cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    p.cubicTo(cx - r, cy - k, cx - k, cy - r, cx, cy - r); p.cubicTo(cx + k, cy - r, cx + r, cy - k, cx + r, cy); p.close(); return p
def row(p, y, x0=-50, x1=800):
    out = []; inside = False
    for x in range(x0, x1):
        c = p.contains((x + 0.5, y))
        if c and not inside: s = x; inside = True
        if not c and inside: out.append((s, x)); inside = False
    return out
def stem_edges(p, y): return row(p, y)[0]
def straight_l(w):
    p = glyph_path(w, "l"); x0, x1 = row(p, 600)[0]
    return rrect(x0, 0, x1, 781, (x1 - x0) * 0.42)
def crotches(p, ch):
    """바깥쪽 이음새(세로획과 동그라미가 만나는 오목한 모서리) 좌표."""
    if ch == "b":
        sx = stem_edges(p, 650)[1]; probe = sx + 2
    else:
        sx = row(p, 300)[-1][0]; probe = sx - 2
    top = next(y for y in range(560, 300, -1) if p.contains((probe, y)))
    bot = next((y for y in range(-4, 250) if p.contains((probe, y))), None)
    return sx, top, bot
def trap(p, ch, r, depth=0.45):
    """이음새 바깥 모서리를 이등분선 방향 바깥에 중심을 둔 원으로 살짝 판다(잉크 트랩). r: 원 반지름, depth: 파는 깊이 비율."""
    if r <= 0: return p, []
    sx, top, bot = crotches(p, ch); cut = pathops.Path(); marks = []
    # b 는 위쪽 이음새만(아래는 매끈하게 이어짐), a 는 위·아래 둘 다
    targets = [(top, +1)] if ch == "b" else [(top, +1), (bot, -1)]
    for y, sgn in targets:
        if y is None or y < 12: continue
        ang = math.radians(67.5) if ch == "b" else math.radians(112.5)
        if sgn < 0: ang = -ang
        d = r * (1 - depth)
        cx, cy = sx + d * math.cos(ang), y + d * math.sin(ang)
        cut = pathops.op(cut, circle(cx, cy, r), pathops.PathOp.UNION); marks.append((sx, y))
    return pathops.op(p, cut, pathops.PathOp.DIFFERENCE), marks
def ink_gap(pa, xa, pb, xb):
    """같은 높이에서 앞 글자 오른쪽 끝과 뒤 글자 왼쪽 끝의 최소 거리."""
    best = 1e9
    for y in range(0, 781, 8):
        ra = row(pa, y); rb = row(pb, y)
        if ra and rb: best = min(best, (rb[0][0] + xb) - (ra[-1][1] + xa))
    return best
def compose(w=600, gaps=(100,108,122,112,132), trap_r=0):
    shapes = []; marks = []
    for ch in "betlab":
        p = straight_l(w) if ch == "l" else glyph_path(w, ch)
        m = []
        if ch in "ba": p, m = trap(p, ch, trap_r)
        shapes.append((ch, p, m))
    x = 0; placed = []
    for i, (ch, p, m) in enumerate(shapes):
        if i:
            pch, pp, px = placed[-1]
            x = px + (gaps[i - 1] - ink_gap(pp, px, p, 0)) if False else None
            # 앞 글자 위치 px 에서 뒤 글자를 0에 두었을 때의 간격 g0 → 원하는 간격이 되도록 이동
            g0 = ink_gap(pp, px, p, 0); x = gaps[i - 1] - g0
        placed.append((ch, p, x))
        marks += [(mx + x, my) for mx, my in m]
    d = []
    for ch, p, x in placed:
        pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, x, 0)); p.draw(tp); d.append(pen.getCommands())
    lastch, lastp, lastx = placed[-1]
    width = lastx + lastp.bounds[2]
    return {"d": " ".join(d), "w": width, "marks": marks, "xs": [x for _, _, x in placed]}

def favicon_b(w=700, top=700):
    """파비콘용 b: 굵게(w), 세로획을 top까지만 올린다."""
    p = glyph_path(w, "b"); x0, x1 = stem_edges(p, 650)
    low = pathops.op(p, rrect(-100, -100, 900, 520, 0), pathops.PathOp.INTERSECTION)
    stem = rrect(x0, 0, x1, top, (x1 - x0) * 0.42)
    q = pathops.op(low, stem, pathops.PathOp.UNION)
    pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, 0, 0)); q.draw(tp)
    return {"d": pen.getCommands(), "bounds": q.bounds}
def plain_b(w=600):
    p = glyph_path(w, "b"); pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, 0, 0)); p.draw(tp)
    return {"d": pen.getCommands(), "bounds": p.bounds}

def counter_geom(p, ch):
    """안쪽 빈 동그라미(카운터)의 중심과 반지름을 윤곽에서 잰다."""
    ys = range(60, 500, 2)
    best = None
    for y in ys:
        r = row(p, y)
        if len(r) >= 2:
            gapw = r[1][0] - r[0][1]
            if best is None or gapw > best[0]: best = (gapw, y, r[0][1], r[1][0])
    gapw, cy, xl, xr = best; cx = (xl + xr) / 2
    col_top = next(y for y in range(cy, 700) if p.contains((cx, y)))
    col_bot = next(y for y in range(cy, -100, -1) if p.contains((cx, y)))
    return cx, (col_top + col_bot) / 2, ((xr - xl) + (col_top - col_bot)) / 4
def push(p, ch, delta):
    """카운터를 이음새 방향으로 delta만큼 민 원을 빼서, 이음새 근처 획을 점점 가늘게 만든다."""
    if delta <= 0: return p, []
    cx, cy, r = counter_geom(p, ch)
    dirs = [135] if ch == "b" else [45, 315]
    cut = pathops.Path(); marks = []
    for a in dirs:
        t = math.radians(a)
        cut = pathops.op(cut, circle(cx + delta * math.cos(t), cy + delta * math.sin(t), r), pathops.PathOp.UNION)
        marks.append((cx + (r + 45) * math.cos(t), cy + (r + 45) * math.sin(t)))
    return pathops.op(p, cut, pathops.PathOp.DIFFERENCE), marks
def compose2(w=600, gaps=(100,108,122,112,132), delta=0):
    shapes = []; marks = []
    for ch in "betlab":
        p = straight_l(w) if ch == "l" else glyph_path(w, ch); m = []
        if ch in "ba": p, m = push(p, ch, delta)
        shapes.append((ch, p, m))
    placed = []; x = 0
    for i, (ch, p, m) in enumerate(shapes):
        if i:
            pch, pp, px = placed[-1]; x = gaps[i - 1] - ink_gap(pp, px, p, 0)
        placed.append((ch, p, x)); marks += [(mx + x, my) for mx, my in m]
    d = []
    for ch, p, x in placed:
        pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, x, 0)); p.draw(tp); d.append(pen.getCommands())
    return {"d": " ".join(d), "w": placed[-1][2] + placed[-1][1].bounds[2], "marks": marks, "xs": [x for _, _, x in placed]}

def white_area(pa, xa, pb, xb, y0=0, y1=547, cap=140, step=4):
    """두 글자 사이 흰 면적(x-높이 띠 안, 행마다 가로 거리를 cap까지만 셈). 눈에 보이는 간격의 근사."""
    tot = 0; n = 0
    for y in range(y0, y1, step):
        ra = row(pa, y); rb = row(pb, y)
        if not ra or not rb: continue
        dist = (rb[0][0] + xb) - (ra[-1][1] + xa)
        # 행의 가로 거리 중 최소 간격을 넘는 부분은 cap까지만(곡선이 만드는 깊은 흰 공간을 덜 셈)
        tot += max(0, dist); n += 1
    return tot / max(n, 1)
def glyphs_B(w=600):
    return [(ch, straight_l(w) if ch == "l" else glyph_path(w, ch)) for ch in "betlab"]
def pair_metrics(w, gaps, cap=140):
    gl = glyphs_B(w); x = 0; placed = []
    for i, (ch, p) in enumerate(gl):
        if i: x = gaps[i - 1] - ink_gap(placed[-1][1], placed[-1][2], p, 0)
        placed.append((ch, p, x))
    out = []
    for i in range(5):
        (_, pa, xa), (_, pb, xb) = placed[i], placed[i + 1]
        mind = ink_gap(pa, xa, pb, xb)
        # 행 거리를 min+cap으로 잘라 평균
        tot = 0; n = 0
        for y in range(0, 547, 4):
            ra = row(pa, y); rb = row(pb, y)
            if not ra or not rb: continue
            dist = (rb[0][0] + xb) - (ra[-1][1] + xa); tot += min(dist, mind + cap); n += 1
        out.append((round(mind), round(tot / n)))
    return out

def _svg(p):
    pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, 0, 0)); p.draw(tp)
    return {"d": pen.getCommands(), "bounds": p.bounds}
def fav_concepts(w=700):
    """파비콘 후보: 원래 b / ab 합자 / b + 점 / 동그라미와 막대 분리 / 원형 배경 b."""
    b = glyph_path(w, "b"); a = glyph_path(w, "a"); o = glyph_path(w, "o")
    bx0, bx1 = stem_edges(b, 650)
    ar = row(a, 300); ax0 = ar[-1][0]
    ab = pathops.op(a, _shift(b, ax0 - bx0), pathops.PathOp.UNION)
    sw = bx1 - bx0
    bowl_right = b.bounds[2]
    dot = circle(bowl_right + sw * 0.55 + sw / 2, sw / 2, sw / 2)
    bdot = pathops.op(b, dot, pathops.PathOp.UNION)
    ob = o.bounds; gap = sw * 0.45
    bar = rrect(ob[0] - gap - sw, 0, ob[0] - gap, 781, sw * 0.42)
    ringbar = pathops.op(o, bar, pathops.PathOp.UNION)
    # 동그라미를 꽉 채운 b: 세로획 + 원판(데이터 점처럼)
    disc = circle((b.bounds[0] + b.bounds[2]) / 2, (b.bounds[1] + 551) / 2, (b.bounds[2] - b.bounds[0]) / 2)
    solid = pathops.op(pathops.op(b, disc, pathops.PathOp.UNION), rrect(bx0, 0, bx1, 781, sw * 0.42), pathops.PathOp.UNION)
    return {"b": _svg(b), "ab": _svg(ab), "bdot": _svg(bdot), "ringbar": _svg(ringbar), "solid": _svg(solid)}
def _shift(p, dx):
    q = pathops.Path(); pen = q.getPen()
    from fontTools.pens.transformPen import TransformPen as TP
    p.draw(TP(pen, (1, 0, 0, 1, dx, 0))); return q

OVERRIDE = {}
def e_wide(w):
    """원래 e를 b·a 동그라미 폭에 맞춰 가로로 넓힌다."""
    e = glyph_path(w, "e"); o = glyph_path(w, "o")
    s = (o.bounds[2] - o.bounds[0]) / (e.bounds[2] - e.bounds[0]); cx = (e.bounds[0] + e.bounds[2]) / 2
    q = pathops.Path(); e.draw(TransformPen(q.getPen(), (s, 0, 0, 1, cx - s * cx, 0))); return q
def e_geo(w, open_deg=-38):
    """o의 고리로 e를 다시 그린다: 고리 + 가로줄 − 오른쪽 아래 틈, 틈 끝은 둥글게."""
    o = glyph_path(w, "o"); e = glyph_path(w, "e")
    cx = (o.bounds[0] + o.bounds[2]) / 2; cy = (o.bounds[1] + o.bounds[3]) / 2; Ro = (o.bounds[2] - o.bounds[0]) / 2
    r = row(o, int(cy)); th = r[0][1] - r[0][0]; Ri = Ro - th
    # 원래 e의 가로줄 위치·두께
    cxe = int((e.bounds[0] + e.bounds[2]) / 2); runs = []; inside = False
    for y in range(-50, 600):
        c = e.contains((cxe + .5, y + .5))
        if c and not inside: s0 = y; inside = True
        if not c and inside: runs.append((s0, y)); inside = False
    by0, by1 = runs[1]
    bar = pathops.op(rrect(cx - Ri - 5, by0, cx + Ro + 20, by1, 0), circle(cx, cy, Ro), pathops.PathOp.INTERSECTION)
    # 틈: 가로줄 아래(0°)부터 open_deg까지의 쐐기
    wedge = pathops.Path(); a1 = math.radians(math.degrees(math.atan2(by0 - cy, Ro)) - 0.5); a2 = math.radians(open_deg)
    wedge.moveTo(cx, cy)
    for k in range(0, 21):
        t = a1 + (a2 - a1) * k / 20; wedge.lineTo(cx + 2 * Ro * math.cos(t), cy + 2 * Ro * math.sin(t))
    wedge.close()
    ring = pathops.op(o, wedge, pathops.PathOp.DIFFERENCE)
    rm = (Ro + Ri) / 2; cap = circle(cx + rm * math.cos(a2), cy + rm * math.sin(a2), th / 2)
    return pathops.op(pathops.op(ring, bar, pathops.PathOp.UNION), cap, pathops.PathOp.UNION)
_orig_compose2 = compose2
def compose2(w=600, gaps=(100,108,122,112,132), delta=0, e_mode=None):
    if e_mode:
        OVERRIDE["e"] = {"wide": e_wide, "geo": e_geo, "geo2": e_geo2}[e_mode]
    try:
        shapes = []; marks = []
        for ch in "betlab":
            if ch in OVERRIDE: p = OVERRIDE[ch](w)
            elif ch == "l": p = straight_l(w)
            else: p = glyph_path(w, ch)
            m = []
            if ch in "ba": p, m = push(p, ch, delta)
            shapes.append((ch, p, m))
        placed = []; x = 0
        for i, (ch, p, m) in enumerate(shapes):
            if i:
                pch, pp, px = placed[-1]; x = gaps[i - 1] - ink_gap(pp, px, p, 0)
            placed.append((ch, p, x)); marks += [(mx + x, my) for mx, my in m]
        d = []
        for ch, p, x in placed:
            pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, x, 0)); p.draw(tp); d.append(pen.getCommands())
        return {"d": " ".join(d), "w": placed[-1][2] + placed[-1][1].bounds[2], "marks": marks, "xs": [x for _, _, x in placed]}
    finally:
        OVERRIDE.pop("e", None)
def glyph_svg(p):
    pen = SVGPathPen(None); tp = TransformPen(pen, (1, 0, 0, -1, 0, 0)); p.draw(tp); return {"d": pen.getCommands(), "bounds": p.bounds}

def ray_edges(p, cx, cy, deg, rmax=400):
    """중심에서 deg 방향으로 나가며 잉크에 들어가고 나오는 반지름들."""
    t = math.radians(deg); out = []; inside = False
    r = 0.0
    while r < rmax:
        c = p.contains((cx + r * math.cos(t), cy + r * math.sin(t)))
        if c and not inside: s = r; inside = True
        if not c and inside: out.append((s, r)); inside = False
        r += 0.5
    return out
def ring_profile(w, degs):
    o = glyph_path(w, "o"); cx = (o.bounds[0] + o.bounds[2]) / 2; cy = (o.bounds[1] + o.bounds[3]) / 2
    return {d: ray_edges(o, cx, cy, d) for d in degs}
def e_geo2(w, open_deg=-38):
    """e_geo와 같되, 끝 마감 원의 지름을 그 자리 고리의 실제 굵기로 잡는다."""
    o = glyph_path(w, "o"); e = glyph_path(w, "e")
    cx = (o.bounds[0] + o.bounds[2]) / 2; cy = (o.bounds[1] + o.bounds[3]) / 2; Ro = (o.bounds[2] - o.bounds[0]) / 2
    r = row(o, int(cy)); th = r[0][1] - r[0][0]; Ri = Ro - th
    cxe = int((e.bounds[0] + e.bounds[2]) / 2); runs = []; inside = False
    for y in range(-50, 600):
        c = e.contains((cxe + .5, y + .5))
        if c and not inside: s0 = y; inside = True
        if not c and inside: runs.append((s0, y)); inside = False
    by0, by1 = runs[1]
    filled_o = pathops.op(o, circle(cx, cy, Ri + 8), pathops.PathOp.UNION)  # o의 실제 바깥 윤곽(살짝 네모진 원)
    bar = pathops.op(rrect(cx - Ri - 5, by0, cx + Ro + 20, by1, 0), filled_o, pathops.PathOp.INTERSECTION)
    # 틈의 윗변은 가로줄 아랫변과 같은 수평선(원본 e처럼), 아랫변은 open_deg 방향의 반지름
    a2 = math.radians(open_deg)
    wedge = pathops.Path(); wedge.moveTo(cx, by0); wedge.lineTo(cx + 2 * Ro, by0)
    wedge.lineTo(cx + 2 * Ro * math.cos(a2), cy + 2 * Ro * math.sin(a2))
    wedge.lineTo(cx + 0.3 * Ri * math.cos(a2), cy + 0.3 * Ri * math.sin(a2)); wedge.close()
    ring = pathops.op(o, wedge, pathops.PathOp.DIFFERENCE)
    (r1, r2) = ray_edges(o, cx, cy, open_deg)[-1]
    cap = circle(cx + (r1 + r2) / 2 * math.cos(a2), cy + (r1 + r2) / 2 * math.sin(a2), (r2 - r1) / 2)
    return pathops.op(pathops.op(ring, bar, pathops.PathOp.UNION), cap, pathops.PathOp.UNION)
