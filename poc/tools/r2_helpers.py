"""간격(a–b)과 굵기 세분 PoC. 큰 크기·작은 크기, 흰·어두운 바탕을 함께 본다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
import detail
OUT = POC + ""
BASE = [100, 108, 122, 112]
AB = [132, 120, 108, 96]
cache = {}
def word(w, ab, tr=0):
    k = (w, ab, tr)
    if k not in cache: cache[k] = detail.compose2(w=w, gaps=tuple(g + tr for g in BASE + [ab]))
    return cache[k]
def fav(w):
    k = ("fav", w)
    if k not in cache: cache[k] = detail.favicon_b(w, 690)
    return cache[k]
W = 3260
def svg(v, fill, h=None, vb=None, mark_ab=None, cls=""):
    vb = vb or f"-40 -1000 {max(W, v['w'])+80} 1150"
    m = ""
    if mark_ab:
        x0, x1 = mark_ab
        m = f'<g class="marks"><rect x="{x0-18}" y="-610" width="{x1-x0+36}" height="660" class="mk"/><text x="{(x0+x1)/2}" y="-660" class="mn">1</text></g>'
    hh = f' style="height:{h}px;width:auto"' if h else ''
    return f'<svg viewBox="{vb}"{hh}><path d="{v["d"]}" fill="{fill}"/>{m}</svg>'
def ab_box(w, ab):
    # a 오른쪽 잉크 끝 ~ b 왼쪽 잉크 시작 (x-높이 띠에서)
    gl = detail.glyphs_B(w); x = 0; placed = []
    gaps = BASE + [ab]
    for i, (ch, p) in enumerate(gl):
        if i: x = gaps[i - 1] - detail.ink_gap(placed[-1][1], placed[-1][2], p, 0)
        placed.append((ch, p, x))
    (_, pa, xa), (_, pb, xb) = placed[4], placed[5]
    return (pa.bounds[2] + xa, pb.bounds[0] + xb)
def fav_svg(v, size, fg="#f5f4f0", bg="#121316"):
    x0, y0, x1, y1 = v["bounds"]; h = y1 - y0; S = h / 0.72; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    return f'<svg width="{size}" height="{size}" viewBox="{cx-S/2} {-cy-S/2} {S} {S}"><rect x="{cx-S/2}" y="{-cy-S/2}" width="{S}" height="{S}" rx="{S*0.22}" fill="{bg}"/><path d="{v["d"]}" fill="{fg}"/></svg>'
CSS = '''
:root { --bg:#111214; --fg:#ececee; --mute:#9a9ba1; --tile:#0c0e12; --mark:rgba(194,65,12,.9); }
* { box-sizing:border-box; margin:0; }
body { background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:16px; }
h1 { font-size:15px; font-weight:600; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 12px; }
h2 { font-size:13px; font-weight:600; margin:16px 0 6px; }
.g { display:grid; gap:6px; } .rl { grid-column:1/-1; font-size:11.5px; color:var(--mute); margin-top:6px; }
.ch { font:600 12px -apple-system,sans-serif; } .ch.now { color:#f59e5b; }
.c { border-radius:8px; padding:10px; display:flex; align-items:center; justify-content:center; min-height:44px; overflow:hidden; }
.c svg { width:100%; display:block; } .c.s svg { width:auto; }
.l { background:#fff; } .d { background:var(--tile); }
.mk { fill:none; stroke:var(--mark); stroke-width:10; stroke-dasharray:3 24; stroke-linecap:round; }
.mn { fill:var(--mark); font:700 130px -apple-system,sans-serif; text-anchor:middle; }
.favs { display:flex; gap:12px; align-items:flex-end; justify-content:center; background:#f5f4f0; }
body.clean .marks { display:none; }
'''
def page(title, sub, body):
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body><h1>{title}</h1><div class="sub">{sub}</div>{body}<script>if(location.search.includes("clean"))document.body.classList.add("clean")</script></body></html>'
