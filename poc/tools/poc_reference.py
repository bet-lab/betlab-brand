"""현재 로고를 바탕으로: e 끝(수평)과 정사각형 심볼(덩어리 + 치우친 분포) 변형."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math
OUT = POC + ""
J = json.load(open(OUT + "eflat.json")); INK = "#17181b"; MK = "rgba(194,65,12,.9)"
TRACE = [(0, 364), (12, 364), (24, 364), (36, 364), (48, 364), (60, 363), (72, 362), (84, 361), (96, 358), (108, 356), (120, 353), (132, 349), (144, 346), (156, 341), (168, 337), (180, 331), (192, 326), (204, 319), (216, 311), (228, 303), (240, 296), (252, 290), (264, 284), (276, 280), (288, 277), (300, 276), (312, 277), (324, 278), (336, 282), (348, 287), (360, 296), (372, 306), (384, 319), (396, 333), (408, 345), (420, 354), (432, 360), (444, 364), (456, 364), (468, 364), (474, 364)]
def phi(z): return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
def Phi(z): return 0.5 * (1 + math.erf(z / math.sqrt(2)))
def skew_curve(x0, x1, base, height, alpha=-4.0, peak_frac=0.63, n=90):
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    # 위치·폭을 찾아 꼭대기가 peak_frac 자리에 오게
    sc = (x1 - x0) * 0.30; best = None
    for loc_i in range(400):
        loc = x0 + (x1 - x0) * loc_i / 400
        vals = [2 * phi((x - loc) / sc) * Phi(alpha * (x - loc) / sc) for x in xs]
        k = max(range(len(vals)), key=lambda i: vals[i]); fr = (xs[k] - x0) / (x1 - x0)
        if best is None or abs(fr - peak_frac) < best[0]: best = (abs(fr - peak_frac), loc)
    loc = best[1]; vals = [2 * phi((x - loc) / sc) * Phi(alpha * (x - loc) / sc) for x in xs]; m = max(vals)
    return [(x, base - height * v / m) for x, v in zip(xs, vals)]
def poly_d(pts): return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
def hill_from_trace(x0, x1, base, hscale):
    return [(x0 + (x1 - x0) * x / 474, base - (364 - y) * hscale) for x, y in TRACE]
_mid = [0]
def sym_box(x0, y0, x1, y1, rx, hill):
    """덩어리(사각 또는 둥근 사각)에서 언덕 모양을 마스크로 비운다 — 틀 밖으로 넘치는 선이 생기지 않게."""
    _mid[0] += 1; mid = f"mk{_mid[0]}"
    hp = "M" + " L".join(f"{x:.1f},{min(y, y1):.1f}" for x, y in hill) + f" L{hill[-1][0]:.1f},{y1+50} L{hill[0][0]:.1f},{y1+50} Z"
    return (f'<defs><mask id="{mid}"><rect width="1000" height="1000" fill="white"/><path d="{hp}" fill="black"/></mask></defs>'
            f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{rx}" fill="currentColor" mask="url(#{mid})"/>')
SY = {}
# R0: 현재 심볼 그대로(가로 1.3배) — 정사각형 틀 안 가로에 맞춤
w0 = 880; h0 = w0 * 365 / 475; y0 = 500 - h0 / 2
SY["R0"] = ("현재 심볼", "따낸 그대로(가로가 1.3배 긴 덩어리)", sym_box(60, y0, 940, y0 + h0, 0, hill_from_trace(60, 940, y0 + h0, h0 / 365)))
SY["R1"] = ("정사각형 · 같은 언덕", "정사각형 덩어리에 현재 곡선을 그대로", sym_box(60, 60, 940, 940, 0, hill_from_trace(60, 940, 940, 880 / 365)))
SY["R2"] = ("정사각형 · 높은 치우친 분포", "곡선을 진짜 치우친 분포로, 높이 45%", sym_box(60, 60, 940, 940, 0, skew_curve(60, 940, 940, 400)))
SY["R3"] = ("둥근 정사각형 · 치우친 분포", "워드마크의 둥근 결에 맞춘 모서리", sym_box(60, 60, 940, 940, 150, skew_curve(60, 940, 940, 400)))
dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="currentColor"/>' for x, y, r in [(470, 840, 30), (590, 790, 34), (700, 860, 28), (370, 880, 24)])
SY["R4"] = ("정사각형 · 분포와 표본점", "언덕 안에 떨어진 점 몇 개 — 데이터가 분포를 이룬다", sym_box(60, 60, 940, 940, 0, skew_curve(60, 940, 940, 400)) + dots)
circ = f'<defs><mask id="mr5"><rect width="1000" height="1000" fill="white"/><path d="{poly_d(skew_curve(185, 815, 800, 330))}" fill="black"/></mask></defs><circle cx="500" cy="500" r="440" fill="currentColor" mask="url(#mr5)"/>'
SY["R5"] = ("원 · 치우친 분포", "꽉 찬 원 아래를 분포로 비움(D12를 현재 곡선으로)", circ)
def sq(k, size, frame=True):
    fr = '<rect x="2" y="2" width="996" height="996" fill="none" stroke="#d9d9d4" stroke-width="4" stroke-dasharray="14 14"/>' if frame else ""
    return f'<svg viewBox="0 0 1000 1000" width="{size}" height="{size}" style="color:{INK};display:block">{fr}{SY[k][2]}</svg>'
WM = J["geo2"]
def lockup(k, h):
    sc = 0.95; gap = 260; W = 1000 * sc + gap + WM["w"]
    return f'<svg viewBox="-20 -980 {W+40} 1010" style="height:{h}px;width:auto;color:{INK};display:block"><g transform="translate(0,-950) scale({sc})">{SY[k][2]}</g><path transform="translate({1000*sc+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
def word(v, h=None):
    hh = f"height:{h}px;width:auto" if h else "width:100%"
    return f'<svg viewBox="-40 -1000 3500 1150" style="{hh};display:block"><path d="{v["d"]}" fill="{INK}"/></svg>'
def eglyph(v):
    return f'<svg viewBox="0 -620 760 700" style="width:100%;display:block"><path d="{v["d"]}" fill="{INK}"/></svg>'
css = open(OUT + "site/compare.html").read().split("<style>")[1].split("</style>")[0] + '''
.ref{background:#fff;border:1px solid #e4e4e0;border-radius:10px;padding:14px;position:relative} .ref img{width:100%;display:block}
.mk{position:absolute;border:2px dotted rgba(194,65,12,.9);} .mk b{position:absolute;top:-20px;left:0;font:700 12px -apple-system,sans-serif;color:#c2410c;white-space:nowrap}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px} .card{background:#fff;border:1px solid #e4e4e0;border-radius:12px;padding:12px;display:grid;gap:8px}
.hd{font-size:12.5px} .hd b{margin-right:4px} .desc{font-size:11.5px;color:#6f7177;min-height:32px} .big{display:flex;justify-content:center;padding:6px 0}
.sm{display:flex;align-items:center;gap:12px} .sm em{font:10px ui-monospace,monospace;color:#6f7177;margin-left:auto;font-style:normal} .lk{border-top:1px solid #e4e4e0;padding-top:10px;display:flex;justify-content:center}
'''
# 기준 이미지 주석: 2000×365 좌표를 %로
def box(x0, y0, x1, y1, label): return f'<div class="mk" style="left:calc(14px + {x0/2000*100:.2f}% * (100% - 28px) / 100%);"></div>'
ref = '''<div class="ref"><div style="position:relative"><img src="current-logo.png" alt="현재 로고">
<div class="mk" style="left:-0.6%;top:-3%;width:24.9%;height:106%"><b>1 심볼</b></div>
<div class="mk" style="left:42.2%;top:21%;width:14.4%;height:82%"><b>2 e</b></div>
<div class="mk" style="left:71.3%;top:21%;width:14.4%;height:82%"><b>3 a</b></div></div></div>
<ul><li><b class="n">1</b> 심볼: 꽉 찬 덩어리의 아래를 한쪽으로 치우친 언덕(꼭대기가 가로 63% 자리, 높이 24%)으로 파냄. 가로가 세로의 1.3배.</li>
<li><b class="n">2</b> e: b·a와 같은 동그라미, 가로줄, 끝을 <b>수평으로 잘라</b> 오른쪽으로 뻗음.</li>
<li><b class="n">3</b> 획 끝이 평평하게 잘리고, a의 속공간이 물방울(오른쪽 위가 뾰족) 모양 — 지금 Comfortaa 방향보다 더 단단하고 각진 기하형.</li></ul>'''
g3 = 'style="grid-template-columns:repeat(3,minmax(0,1fr))"'
es = f'<h2>② e 끝 — 지금 B와 현재 로고식 수평 끝</h2><div class="g" {g3}><div class="ch">지금 B · 비스듬한 둥근 끝</div><div class="ch">H · 수평으로 자른 끝</div><div class="ch">HX · 수평 끝 + 오른쪽으로 뻗음</div>'
es += "".join(f'<div class="c">{eglyph(J["e_" + m])}</div>' for m in ("geo2", "flat", "flatx"))
for lab, h in (("큰 크기", None), ("머리말 24px", 27.6), ("작은 로고 14px", 16.1)):
    es += f'<div class="rl">{lab}</div>' + "".join(f'<div class="c{" s" if h else ""}">{word(J[m], h)}</div>' for m in ("geo2", "flat", "flatx"))
es += '</div>'
cards = "".join(f'<div class="card"><div class="hd"><b>{k}</b> {n}</div><div class="desc">{d}</div><div class="big">{sq(k,140)}</div><div class="sm"><span>{sq(k,32,False)}</span><span>{sq(k,16,False)}</span><em>32 · 16px</em></div><div class="lk">{lockup(k,30)}</div></div>' for k, (n, d, b) in SY.items())
ss = f'<h2>③ 정사각형 심볼 — 현재 심볼에서 출발</h2><div class="grid">{cards}</div>'
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 현재 로고에서</title><style>{css}</style></head><body><h1>현재 로고에서 출발하기</h1><div class="sub">밝은 바탕. 워드마크는 굵기 800 · a–b 96.</div><h2>① 현재 로고</h2>{ref}{es}{ss}</body></html>'
open(OUT + "site/reference.html", "w").write(html); print("ok")
