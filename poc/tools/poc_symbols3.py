"""정사각형 틀(1000×1000)에서 그린 연구실 로고 스케치 3차 — 덩어리감. 점·면·입체·선 네 방식 × 넷. 한 색으로 찍혀도 명암이 보이게 회색 대신 점 크기·선 굵기를 쓴다(입체 일부는 농도)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math
OUT = POC + ""
WM = json.load(open(OUT + "w700.json"))["108"]
INK = "#17181b"; C = 500
def dot(x, y, r, op=1): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="currentColor" opacity="{op}"/>' if r > 0.5 else ""
def norm(v): l = math.sqrt(sum(a*a for a in v)); return [a/l for a in v]
LIGHT = norm([-0.55, -0.65, 0.55])
def sphere_shade(x, y, cx, cy, R):
    nx, ny = (x-cx)/R, (y-cy)/R; d = nx*nx + ny*ny
    if d > 1: return None
    nz = math.sqrt(1-d); s = max(0, nx*LIGHT[0] + ny*LIGHT[1] + nz*LIGHT[2]); return s
def hexgrid(s, x0=0, y0=0, x1=1000, y1=1000):
    pts = []; j = 0; y = y0
    while y <= y1:
        x = x0 + (s/2 if j % 2 else 0)
        while x <= x1: pts.append((x, y)); x += s
        y += s*0.866; j += 1
    return pts
def in_poly(x, y, poly):
    c = False; n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1) + x1: c = not c
    return c
S = {}
def add(k, fam, name, desc, body): S[k] = (fam, name, desc, body)
# ---------- 점 덩어리
s = 52; p1 = ""
for x, y in hexgrid(s, 60, 60, 940, 940):
    sh = sphere_shade(x, y, C, C, 430)
    if sh is None: continue
    dark = 1 - sh * 0.92; p1 += dot(x, y, s/2 * math.sqrt(dark) * 1.08)
add("P1", "점 덩어리", "점으로 그린 구", "점 크기로 명암을 낸 공 — 한 색으로도 입체", p1)
ga = math.pi*(3-math.sqrt(5)); p2 = ""; N = 230
for i in range(1, N+1):
    r = 440*math.sqrt(i/N); t = i*ga; p2 += dot(C + r*math.cos(t), C + r*math.sin(t), 31*(1 - 0.55*(i/N)))
add("P2", "점 덩어리", "빽빽한 해바라기", "가운데 점이 커 뭉친 원반 — A2를 덩어리로", p2)
p3 = dot(C, C, 120)
for ring, (R, n, r) in enumerate([(205, 10, 62), (310, 16, 46), (400, 22, 32), (465, 28, 18)]):
    for k in range(n): t = 2*math.pi*k/n + ring*0.3; p3 += dot(C + R*math.cos(t), C + R*math.sin(t), r)
add("P3", "점 덩어리", "빛나는 점 원반", "중심에서 바깥으로 작아지는 점 고리 — A3를 덩어리로", p3)
# 점으로 그린 육면체(아이소메트릭)
a = 430; top = [(C, 90), (C+a*0.866, 90+a*0.5), (C, 90+a), (C-a*0.866, 90+a*0.5)]
left = [(C-a*0.866, 90+a*0.5), (C, 90+a), (C, 90+2*a), (C-a*0.866, 90+1.5*a)]
right = [(C, 90+a), (C+a*0.866, 90+a*0.5), (C+a*0.866, 90+1.5*a), (C, 90+2*a)]
p4 = ""
for poly, f in [(top, 0.32), (left, 0.62), (right, 0.95)]:
    for x, y in hexgrid(44, 40, 40, 960, 960):
        if in_poly(x, y, poly): p4 += dot(x, y, 22*f)
add("P4", "점 덩어리", "점으로 그린 상자", "면마다 점 크기를 달리한 육면체 — 건물 덩어리", p4)
# ---------- 면
q1 = f'<path fill="currentColor" fill-rule="evenodd" d="' + " ".join(f"M{cx-280},{cy} a280,280 0 1,0 560,0 a280,280 0 1,0 -560,0" for cx, cy in [(380, 380), (620, 380), (500, 590)]) + '"/>'
add("Q1", "면", "겹친 원판 셋", "겹친 자리를 비워 낸 세 원 — 여러 분야가 만나는 자리", q1)
q2 = f'<path fill="currentColor" d="M60,620 A440,440 0 0,1 940,620 L940,700 A60,60 0 0 1 880,760 L120,760 A60,60 0 0 1 60,700 Z"/>' + f'<rect x="60" y="820" width="880" height="110" rx="55" fill="currentColor"/>'
add("Q2", "면", "떠오르는 반원", "지평선 위의 굵은 반원 — 해·에너지", q2)
q3 = f'<path fill="currentColor" fill-rule="evenodd" d="M240,60 H760 A180,180 0 0 1 940,240 V760 A180,180 0 0 1 760,940 H240 A180,180 0 0 1 60,760 V240 A180,180 0 0 1 240,60 Z M610,330 m-150,0 a150,150 0 1,0 300,0 a150,150 0 1,0 -300,0"/>'
add("Q3", "면", "구멍 난 덩어리", "둥근 사각 덩어리에 치우친 원 구멍 — 공간 안의 측정점", q3)
q4 = "".join(f'<path fill="currentColor" d="{d}"/>' for d in [
    "M60,470 A410,410 0 0 1 470,60 L470,470 Z", "M530,60 L530,470 L940,470 A410,410 0 0 0 530,60 Z",
    "M60,530 L470,530 L470,940 A410,410 0 0 1 60,530 Z", "M530,530 L940,530 L940,940 L530,940 Z"])
add("Q4", "면", "사분원 넷", "세 사분원과 사각 하나 — 둥근 것과 곧은 것(건축)", q4)
# ---------- 입체
iso_top = [(C, 120), (C+390, 345), (C, 570), (C-390, 345)]
iso_l = [(C-390, 345), (C, 570), (C, 900), (C-390, 675)]
iso_r = [(C, 570), (C+390, 345), (C+390, 675), (C, 900)]
def poly(pts, op=1, shrink=0):
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    pts = [(cx+(x-cx)*(1-shrink), cy+(y-cy)*(1-shrink)) for x, y in pts]
    return f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="currentColor" opacity="{op}" stroke="currentColor" stroke-opacity="{op}" stroke-width="40" stroke-linejoin="round"/>'
add("R1", "입체", "세 면 상자", "농도가 다른 세 면 — 가장 직접적인 입체", poly(iso_top, .22, .06) + poly(iso_l, .62, .06) + poly(iso_r, 1, .06))
r2 = ""
for i, y0 in enumerate([90, 330, 570]):
    t = [(C, y0), (C+400, y0+160), (C, y0+320), (C-400, y0+160)]
    side = [(C-400, y0+160), (C, y0+320), (C+400, y0+160), (C+400, y0+215), (C, y0+375), (C-400, y0+215)]
    r2 += poly(side, 1, 0) + f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in t)}" fill="white" stroke="currentColor" stroke-width="40" stroke-linejoin="round"/>'
add("R2", "입체", "쌓인 판 셋", "층층이 쌓인 판 — 건물의 층, 데이터의 층", r2)
add("R3", "입체", "공과 그림자", "꽉 찬 원과 바닥 그림자 — 무게감", f'<ellipse cx="{C}" cy="880" rx="300" ry="60" fill="currentColor" opacity=".25"/>' + dot(C, 440, 380) + f'<circle cx="370" cy="310" r="95" fill="white" opacity=".9"/>')
r4 = f'<path fill="currentColor" d="M140,300 V760 A360,130 0 0 0 860,760 V300 A360,130 0 0 1 140,300 Z"/><ellipse cx="{C}" cy="250" rx="360" ry="130" fill="currentColor" opacity=".3"/>'
add("R4", "입체", "원기둥", "윗면을 띄운 원기둥 — 저장·에너지 탱크·탑", r4)
# ---------- 선으로 만든 덩어리
l1 = '<defs><clipPath id="cl1"><circle cx="500" cy="500" r="440"/></clipPath></defs><g clip-path="url(#cl1)">'
for i in range(14):
    y = 60 + i*68 + 34; t = 8 + 52*(i/13)**1.3; l1 += f'<rect x="40" y="{y-t/2:.1f}" width="920" height="{t:.1f}" fill="currentColor"/>'
add("L1", "선", "선으로 칠한 구", "아래로 갈수록 굵어지는 가로선 — 해가 지는 구·무게", l1 + '</g>')
l2 = "".join(f'<ellipse cx="{C}" cy="{560 - i*55}" rx="{440 - i*80}" ry="{330 - i*60}" fill="none" stroke="currentColor" stroke-width="{34 + i*6}"/>' for i in range(5))
add("L2", "선", "등고선 언덕", "위로 갈수록 좁아지는 등고선 — 열·지형의 덩어리", l2)
l3 = "".join(f'<circle cx="{C}" cy="{C}" r="{r}" fill="none" stroke="currentColor" stroke-width="{w}"/>' for r, w in [(430, 22), (350, 34), (265, 48), (175, 64)]) + dot(C, C, 70)
add("L3", "선", "물결 동심원", "안으로 갈수록 굵어지는 고리 — 퍼지는 에너지", l3)
l4 = '<defs><clipPath id="cl4"><rect x="60" y="60" width="880" height="880" rx="190"/></clipPath></defs><g clip-path="url(#cl4)">'
for i in range(-14, 15):
    t = 10 + 44*((i + 14)/28); x = 500 + i*72; l4 += f'<line x1="{x-600}" y1="1100" x2="{x+600}" y2="-100" stroke="currentColor" stroke-width="{t:.1f}"/>'
add("L4", "선", "빗금 덩어리", "굵기가 변하는 빗금으로 채운 둥근 사각 — 그라데이션", l4 + '</g>')
def sq(k, size, frame=True):
    body = S[k][3]; fr = '<rect x="2" y="2" width="996" height="996" fill="none" stroke="#d9d9d4" stroke-width="4" stroke-dasharray="14 14"/>' if frame else ""
    return f'<svg viewBox="0 0 1000 1000" width="{size}" height="{size}" style="color:{INK};display:block">{fr}{body}</svg>'
def lockup(k, h):
    body = S[k][3]; sc = 0.95; gap = 260; W = 1000*sc + gap + WM["w"]
    return f'<svg viewBox="-20 -980 {W+40} 1010" style="height:{h}px;width:auto;color:{INK};display:block"><g transform="translate(0,-950) scale({sc})">{body}</g><path transform="translate({1000*sc+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
fams = []
for k, v in S.items():
    if v[0] not in fams: fams.append(v[0])
out = ""
for fam in fams:
    cards = ""
    for k, (f, name, desc, body) in S.items():
        if f != fam: continue
        cards += f'<div class="card"><div class="hd"><b>{k}</b> {name}</div><div class="desc">{desc}</div><div class="big">{sq(k, 132)}</div><div class="sm"><span>{sq(k, 32, False)}</span><span>{sq(k, 16, False)}</span><em>32 · 16px</em></div><div class="lk">{lockup(k, 30)}</div></div>'
    out += f'<h2>{fam}</h2><div class="grid">{cards}</div>'
css = open(OUT + "site/symbols2.html").read().split("<style>")[1].split("</style>")[0]
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 로고 3차</title><style>{css}</style></head><body><h1>betlab 로고 — 정사각형 틀, 덩어리감</h1><div class="sub">점선이 정사각형 틀이다. 네 방식(점 덩어리·면·입체·선) × 넷. 큰 그림, 파비콘 32·16px, betlab과 나란히 놓은 모습. 거친 스케치라 비율·디테일은 고른 뒤에 다듬는다.</div>{out}</body></html>'
open(OUT + "site/symbols3.html", "w").write(html); print(len(S))
