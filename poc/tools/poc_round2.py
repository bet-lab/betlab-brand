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
# ---- 간격 페이지
cols = len(AB); g = f'style="grid-template-columns:repeat({cols},minmax(0,1fr))"'
heads = "".join(f'<div class="ch {"now" if i==0 else ""}">{"지금 · " if i==0 else ""}a–b {ab}</div>' for i, ab in enumerate(AB))
rows = [("큰 로고 · 흰 바탕", lambda ab: f'<div class="c l">{svg(word(600,ab), "#121316", mark_ab=ab_box(600,ab))}</div>'),
        ("lab 확대", lambda ab: f'<div class="c l">{svg(word(600,ab), "#121316", vb=f"{word(600,ab)[chr(120)+chr(115)][3]+20} -880 1500 960", mark_ab=ab_box(600,ab))}</div>'),
        ("큰 로고 · 어두운 바탕", lambda ab: f'<div class="c d">{svg(word(570,ab), "#f3f4f6")}</div>'),
        ("머리말 24px · 흰", lambda ab: f'<div class="c s l">{svg(word(600,ab), "#121316", h=27.6)}</div>'),
        ("머리말 24px · 어두운", lambda ab: f'<div class="c s d">{svg(word(570,ab), "#f3f4f6", h=27.6)}</div>'),
        ("작은 로고 14px · 흰", lambda ab: f'<div class="c s l">{svg(word(600,ab), "#121316", h=16.1)}</div>'),
        ("작은 로고 14px · 어두운", lambda ab: f'<div class="c s d">{svg(word(570,ab), "#f3f4f6", h=16.1)}</div>')]
body = f'<div class="g" {g}>{heads}' + "".join(f'<div class="rl">{lab}</div>' + "".join(fn(ab) for ab in AB) for lab, fn in rows) + '</div>'
TR = [0, 20, 40, 60]
tg = f'style="grid-template-columns:repeat({len(TR)},minmax(0,1fr))"'
small = f'<h2>② 작은 크기에서만 간격 더하기 (a–b 108 기준)</h2><div class="g" {tg}>' + "".join(f'<div class="ch {"now" if t==0 else ""}">{"그대로 · " if t==0 else ""}+{t}</div>' for t in TR)
for lab, h, w, bg, fill in [("작은 로고 14px · 흰", 16.1, 600, "l", "#121316"), ("작은 로고 14px · 어두운", 16.1, 570, "d", "#f3f4f6"), ("아주 작게 11px · 흰", 12.65, 600, "l", "#121316"), ("머리말 24px · 흰 (비교)", 27.6, 600, "l", "#121316")]:
    small += f'<div class="rl">{lab}</div>' + "".join(f'<div class="c s {bg}">{svg(word(w,108,t), fill, h=h)}</div>' for t in TR)
small += '</div>'
body = '<h2>① a–b 간격</h2>' + body + small
open(OUT + "site/spacing.html", "w").write(page("betlab 간격 — a와 b 사이", "① 다른 간격은 B 그대로 두고 a–b(점선 1)만 줄였다. 왼쪽이 지금. ② 작은 크기에서는 글자 사이를 고르게 더 벌려야 또렷할 수 있어 전용 간격을 따로 둔다(수치는 글자 크기 1000 기준, 모든 글자 사이에 같은 값을 더함). 어두운 바탕은 570. 표시 끄기: ?clean", body))
# ---- 굵기 페이지
LW = [560, 580, 600, 620, 640]; DW = [530, 550, 570, 585, 600]; FW = [600, 640, 670, 700]
def ladder(ws, now, bg, fill, lab):
    g = f'style="grid-template-columns:repeat({len(ws)},minmax(0,1fr))"'
    hd = "".join(f'<div class="ch {"now" if w==now else ""}">{"지금 · " if w==now else ""}{w}</div>' for w in ws)
    big = "".join(f'<div class="c {bg}">{svg(word(w,120), fill)}</div>' for w in ws)
    m = "".join(f'<div class="c s {bg}">{svg(word(w,120), fill, h=27.6)}</div>' for w in ws)
    s = "".join(f'<div class="c s {bg}">{svg(word(w,120), fill, h=16.1)}</div>' for w in ws)
    return f'<h2>{lab}</h2><div class="g" {g}>{hd}<div class="rl">큰 로고</div>{big}<div class="rl">머리말 24px</div>{m}<div class="rl">작은 로고 14px</div>{s}</div>'
fg = f'style="grid-template-columns:repeat({len(FW)},minmax(0,1fr))"'
favs = f'<h2>③ 파비콘 b</h2><div class="g" {fg}>' + "".join(f'<div class="ch {"now" if w==700 else ""}">{"지금 · " if w==700 else ""}{w}</div>' for w in FW) + "".join(f'<div class="c favs">{fav_svg(fav(w),64)}{fav_svg(fav(w),32)}{fav_svg(fav(w),16)}</div>' for w in FW) + '</div>'
body = ladder(LW, 600, "l", "#121316", "① 흰 바탕 기준 굵기") + ladder(DW, 570, "d", "#f3f4f6", "② 어두운 바탕 굵기") + favs
open(OUT + "site/weights.html", "w").write(page("betlab 굵기 — 촘촘하게", "Comfortaa 굵기 축(300~700)에서 20 안팎 간격으로 놓았다. 간격은 a–b 120 판. 지금 값은 주황 머리말. 파비콘은 700이 위쪽 끝이다.", body))
print("ok", len(cache))
