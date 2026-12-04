"""연구실 로고 4차 — 확률분포·데이터 사이언스, 정사각형 틀(1000), 덩어리감, 라이트 모드."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math, random
OUT = POC + ""
WM = json.load(open(OUT + "w800e.json"))["wm"]
INK = "#17181b"
def g(x, mu, s): return math.exp(-0.5 * ((x - mu) / s) ** 2)
def bell_pts(mu, s, h, base, x0=60, x1=940, n=80):
    return [(x0 + (x1 - x0) * i / n, base - h * g(x0 + (x1 - x0) * i / n, mu, s)) for i in range(n + 1)]
def area(pts, base):
    return f"M{pts[0][0]:.1f},{base} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{base} Z"
def line(pts): return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
def dot(x, y, r, fill="currentColor"): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}"/>'
S = {}
def add(k, fam, name, desc, body): S[k] = (fam, name, desc, body)
# ---------- 분포 면
add("D1", "분포 면", "정규분포", "꽉 찬 종 모양과 바닥선 — 가장 곧은 표현",
    f'<path d="{area(bell_pts(500,165,700,820), 820)}" fill="currentColor"/><rect x="60" y="870" width="880" height="70" rx="35" fill="currentColor"/>')
add("D2", "분포 면", "사전과 사후", "넓은 분포와 좁은 분포가 겹친 자리를 비움 — 베이지안 갱신",
    f'<path fill="currentColor" fill-rule="evenodd" d="{area(bell_pts(430,230,430,900), 900)} {area(bell_pts(590,95,800,900), 900)}"/>')
add("D3", "분포 면", "좁아지는 분포", "겹겹이 좁아지는 종 — 배울수록 줄어드는 불확실성",
    f'<path fill="currentColor" fill-rule="evenodd" d="{area(bell_pts(500,270,470,900), 900)} {area(bell_pts(500,170,650,900), 900)} {area(bell_pts(500,90,820,900), 900)}"/>')
cdf = [(60 + 880 * i / 80, 900 - 800 / (1 + math.exp(-((60 + 880 * i / 80) - 500) / 95))) for i in range(81)]
add("D4", "분포 면", "누적분포", "S자로 차오르는 면 — 확률이 쌓인다",
    f'<defs><clipPath id="c4"><rect x="60" y="60" width="880" height="880" rx="170"/></clipPath></defs><path clip-path="url(#c4)" d="{line(cdf)} L940,940 L60,940 Z" fill="currentColor"/>')
# ---------- 점·표본
counts = [1, 2, 4, 6, 8, 9, 8, 6, 4, 2, 1]; d5 = ""
for i, c in enumerate(counts):
    for j in range(c): d5 += dot(100 + 80 * i, 900 - 38 - 80 * j, 36)
add("D5", "점·표본", "점 히스토그램", "쌓인 점이 종이 된다 — 표본이 모여 분포", d5)
d6 = ""
for r in range(5):
    for k in range(r + 1): d6 += dot(500 + (k - r / 2) * 110, 110 + r * 82, 16)
for i, c in enumerate([1, 3, 5, 6, 5, 3, 1]):
    for j in range(c): d6 += dot(500 + (i - 3) * 110, 900 - 50 - 92 * j, 46)
add("D6", "점·표본", "갈톤 보드", "못 사이로 떨어진 공이 종 모양으로 — 우연에서 질서", d6)
random.seed(7); d7 = ""
for _ in range(330):
    u1, u2 = random.random(), random.random(); r = math.sqrt(-2 * math.log(u1 + 1e-9)); t = 2 * math.pi * u2
    x, y = 500 + 175 * r * math.cos(t), 500 + 175 * r * math.sin(t)
    d = math.hypot(x - 500, y - 500)
    if d < 450: d7 += dot(x, y, 9 + 20 * math.exp(-(d / 230) ** 2))
add("D7", "점·표본", "2차원 표본", "가운데로 몰리는 점 구름 — 데이터의 덩어리", d7)
d8 = ""; s = 46; j = 0; y = 900 - s / 2
while y > 80:
    x = 60 + (s / 2 if j % 2 else 0)
    while x < 940:
        top = 880 - 760 * g(x, 500, 170)
        if y > top: d8 += dot(x, y, s / 2 * (0.35 + 0.6 * min(1, (y - top) / 260)))
        x += s
    y -= s * 0.866; j += 1
add("D8", "점·표본", "점묘 종", "아래로 갈수록 커지는 점으로 채운 종 — 점묘의 덩어리", d8)
# ---------- 입체
d9 = ""
for k in range(9):
    base = 330 + 68 * k; amp = 430 * math.exp(-0.5 * ((k - 4) / 2.0) ** 2)
    pts = [(60 + 880 * i / 90, base - amp * g(60 + 880 * i / 90, 500, 150)) for i in range(91)]
    d9 += f'<path d="{line(pts)} L940,{base+60} L60,{base+60} Z" fill="white"/><path d="{line(pts)}" fill="none" stroke="currentColor" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>'
add("D9", "입체", "가우시안 언덕", "겹겹의 능선으로 그린 2차원 분포 — 선이 만든 덩어리", d9)
d10 = '<path fill="currentColor" fill-rule="evenodd" d="' + " ".join(f"M{500-rx},{cy} a{rx},{ry} 0 1,0 {2*rx},0 a{rx},{ry} 0 1,0 {-2*rx},0" for rx, ry, cy in [(440, 330, 560), (350, 255, 520), (260, 185, 480), (170, 118, 440), (85, 58, 400)]) + '"/>'
add("D10", "입체", "등고선 봉우리", "위로 갈수록 작아지는 고리 — 확률의 봉우리", d10)
d11 = "".join(f'<rect x="{80 + i*122}" y="{900 - h}" width="92" height="{h}" rx="46" fill="currentColor"/>' for i, h in enumerate([150, 330, 560, 780, 560, 330, 150]))
add("D11", "입체", "둥근 막대 분포", "종 모양으로 선 둥근 막대 — 워드마크의 세로획 결", d11)
add("D12", "입체", "공 속의 종", "꽉 찬 원에서 종 모양을 비워 냄 — 덩어리 안의 분포",
    f'<defs><mask id="m12"><rect width="1000" height="1000" fill="white"/><path d="{area(bell_pts(500,120,430,830, 200, 800), 830)}" fill="black"/></mask></defs><circle cx="500" cy="500" r="440" fill="currentColor" mask="url(#m12)"/>')
# ---------- 데이터 + 기하
add("D13", "데이터 + 기하", "원을 지나는 종", "꽉 찬 원 위로 흰 종 곡선 — 공과 분포",
    f'<circle cx="500" cy="500" r="440" fill="currentColor"/><path d="{line(bell_pts(500,120,420,700, 120, 880))}" fill="none" stroke="white" stroke-width="58" stroke-linecap="round"/>')
mean = [(80 + 840 * i / 60, 640 - 260 * (i / 60) ** 1.4) for i in range(61)]
up = [(x, y - (20 + 150 * (x - 80) / 840)) for x, y in mean]; lo = [(x, y + (20 + 150 * (x - 80) / 840)) for x, y in mean]
add("D14", "데이터 + 기하", "예측과 불확실성", "앞으로 갈수록 넓어지는 띠 — 예측과 그 불확실성",
    f'<path d="{line(up)} L{lo[-1][0]:.0f},{lo[-1][1]:.0f} ' + " ".join(f"L{x:.1f},{y:.1f}" for x, y in reversed(lo)) + ' Z" fill="currentColor"/>' +
    f'<path d="{line(mean)}" fill="none" stroke="white" stroke-width="24" stroke-linecap="round"/>' + dot(160, 820, 34) + dot(300, 470, 34) + dot(420, 760, 34))
vio = []
for i in range(81):
    y = 80 + 840 * i / 80; w = 360 * (0.62 * g(y, 640, 120) + 0.48 * g(y, 330, 100)) + 18; vio.append((y, w))
vp = "M" + " L".join(f"{500+w:.1f},{y:.1f}" for y, w in vio) + " " + " ".join(f"L{500-w:.1f},{y:.1f}" for y, w in reversed(vio)) + " Z"
add("D15", "데이터 + 기하", "바이올린", "두 봉우리 분포를 세운 모양 — 데이터의 생김새", f'<path d="{vp}" fill="currentColor"/>' + dot(500, 640, 48, "white"))
add("D16", "데이터 + 기하", "창 속의 분포", "둥근 사각 덩어리에 종 모양 창 — 파비콘에 강함",
    f'<path fill="currentColor" fill-rule="evenodd" d="M230,60 H770 A170,170 0 0 1 940,230 V770 A170,170 0 0 1 770,940 H230 A170,170 0 0 1 60,770 V230 A170,170 0 0 1 230,60 Z {area(bell_pts(500,140,560,810, 150, 850), 810)}"/>')
def sq(k, size, frame=True):
    fr = '<rect x="2" y="2" width="996" height="996" fill="none" stroke="#d9d9d4" stroke-width="4" stroke-dasharray="14 14"/>' if frame else ""
    return f'<svg viewBox="0 0 1000 1000" width="{size}" height="{size}" style="color:{INK};display:block">{fr}{S[k][3]}</svg>'
def lockup(k, h):
    sc = 0.95; gap = 260; W = 1000 * sc + gap + WM["w"]
    return f'<svg viewBox="-20 -980 {W+40} 1010" style="height:{h}px;width:auto;color:{INK};display:block"><g transform="translate(0,-950) scale({sc})">{S[k][3]}</g><path transform="translate({1000*sc+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
fams = []
for k, v in S.items():
    if v[0] not in fams: fams.append(v[0])
out = ""
for fam in fams:
    cards = "".join(f'<div class="card"><div class="hd"><b>{k}</b> {n}</div><div class="desc">{d}</div><div class="big">{sq(k,132)}</div><div class="sm"><span>{sq(k,32,False)}</span><span>{sq(k,16,False)}</span><em>32 · 16px</em></div><div class="lk">{lockup(k,30)}</div></div>' for k, (f, n, d, b) in S.items() if f == fam)
    out += f'<h2>{fam}</h2><div class="grid">{cards}</div>'
css = open(OUT + "site/symbols2.html").read().split("<style>")[1].split("</style>")[0]
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 로고 4차</title><style>{css}</style></head><body><h1>betlab 로고 — 확률분포·데이터 사이언스</h1><div class="sub">정사각형 틀(점선), 덩어리감, 밝은 바탕. 네 갈래 × 넷. 나란히 놓은 워드마크는 굵기 800 · a–b 96 · 고친 e. 거친 스케치라 비율·디테일은 고른 뒤 다듬는다.</div>{out}</body></html>'
open(OUT + "site/symbols4.html", "w").write(html); print(len(S))
