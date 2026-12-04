"""와일드카드 심볼 — 현재 로고와 무관하게, 정사각형 틀(1000)에서 여섯 갈래 스무 개. 밝은 바탕."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math, random
from shapely.geometry import Point, Polygon, box, MultiPoint, LineString
from shapely.ops import unary_union, voronoi_diagram
OUT = POC + ""
WM = json.load(open(OUT + "eflat.json"))["flat"]; INK = "#17181b"
def geom_d(g):
    gs = [g] if g.geom_type == "Polygon" else list(g.geoms)
    d = ""
    for p in gs:
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords); d += "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in c) + " Z "
    return d
def fill(g, op=1): return f'<path d="{geom_d(g)}" fill="currentColor" fill-rule="evenodd" opacity="{op}"/>'
def dot(x, y, r, op=1): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="currentColor" opacity="{op}"/>' if r > .5 else ""
def stroke(d, w, cap="round", op=1): return f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round" opacity="{op}"/>'
def poly(pts): return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
S = {}
def add(k, fam, name, desc, body): S[k] = (fam, name, desc, body)
random.seed(11)
# A 생성형 패턴
tr = ""; n = 3; c = 880 / n
orient = [0, 1, 1, 0, 0, 1, 1, 1, 0]
for i in range(n):
    for j in range(n):
        x0, y0 = 60 + i * c, 60 + j * c; o = orient[i * n + j]
        if o == 0: d = f"M{x0+c/2},{y0} A{c/2},{c/2} 0 0 1 {x0},{y0+c/2} M{x0+c},{y0+c/2} A{c/2},{c/2} 0 0 0 {x0+c/2},{y0+c}"
        else: d = f"M{x0+c/2},{y0} A{c/2},{c/2} 0 0 0 {x0+c},{y0+c/2} M{x0},{y0+c/2} A{c/2},{c/2} 0 0 1 {x0+c/2},{y0+c}"
        tr += stroke(d, 92, "butt")
add("X1", "생성형", "트루셰 타일", "사분원 아홉 칸이 이어져 흐르는 길 — 규칙으로 만든 무늬", tr)
seeds = MultiPoint([(random.uniform(90, 910), random.uniform(90, 910)) for _ in range(13)])
cells = voronoi_diagram(seeds, envelope=box(60, 60, 940, 940))
vor = unary_union([cl.intersection(box(60, 60, 940, 940)).buffer(-26).buffer(14) for cl in cells.geoms])
add("X2", "생성형", "보로노이 세포", "점들의 영역으로 나뉜 덩어리 — 데이터가 공간을 나눈다", fill(vor))
fl = ""
for i in range(7):
    for j in range(7):
        x, y = 130 + i * 123, 130 + j * 123; a = math.atan2(y - 500, x - 500) + math.pi / 2 + 0.5
        L = 40 + 24 * math.hypot(x - 500, y - 500) / 500
        fl += stroke(f"M{x - L*math.cos(a):.1f},{y - L*math.sin(a):.1f} L{x + L*math.cos(a):.1f},{y + L*math.sin(a):.1f}", 34)
add("X3", "생성형", "흐름장", "소용돌이를 따라 늘어선 짧은 선 — 바람·열의 흐름", fl)
lis = [(500 + 380 * math.sin(3 * t + math.pi / 2), 500 + 380 * math.sin(2 * t)) for t in [2 * math.pi * k / 400 for k in range(401)]]
add("X4", "생성형", "리사주 곡선", "두 진동이 그리는 고리 — 신호와 주기", stroke(poly(lis), 70))
# B 디지털·픽셀
bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
px = ""; N = 11; cs = 880 / N
L = [-0.55, -0.6, 0.58]; l = math.sqrt(sum(v * v for v in L)); L = [v / l for v in L]
for i in range(N):
    for j in range(N):
        cx, cy = 60 + (i + .5) * cs, 60 + (j + .5) * cs; nx, ny = (cx - 500) / 430, (cy - 500) / 430
        if nx * nx + ny * ny > 1: continue
        nz = math.sqrt(1 - nx * nx - ny * ny); sh = max(0, nx * L[0] + ny * L[1] + nz * L[2])
        if (1 - sh * 0.78) * 16 > bayer[i % 4][j % 4]: px += f'<rect x="{60+i*cs+3:.1f}" y="{60+j*cs+3:.1f}" width="{cs-6:.1f}" height="{cs-6:.1f}" rx="10" fill="currentColor"/>'
add("X5", "디지털·픽셀", "디더링 구", "픽셀을 켜고 꺼서 그린 공 — 디지털 덩어리", px)
hm = ""; N = 6; cs = 880 / N
for i in range(N):
    for j in range(N):
        v = math.exp(-(((i - 1.2) ** 2 + (j - 4.0) ** 2) / 7.5)); s = cs * (0.25 + 0.72 * v)
        cx, cy = 60 + (i + .5) * cs, 60 + (j + .5) * cs; hm += f'<rect x="{cx-s/2:.1f}" y="{cy-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" rx="{s*0.22:.1f}" fill="currentColor"/>'
add("X6", "디지털·픽셀", "칸 크기 열지도", "칸 크기로 값을 보인 지도 — 측정의 결", hm)
wv = ""; N = 9; cw = 880 / N
for i in range(N):
    h = 160 + 600 * (0.5 + 0.5 * math.sin(i / (N - 1) * 2 * math.pi * 0.9 + 0.6))
    wv += f'<rect x="{60+i*cw+12:.1f}" y="{500-h/2:.1f}" width="{cw-24:.1f}" height="{h:.1f}" rx="{(cw-24)/2:.1f}" fill="currentColor"/>'
add("X7", "디지털·픽셀", "파형 막대", "가운데 정렬된 막대의 물결 — 소리·신호·시계열", wv)
# C 입체·공간
def iso(x, y, z, s=170):  # 아이소메트릭 좌표
    return (500 + (x - y) * s * 0.866, 560 + (x + y) * s * 0.5 - z * s)
_PTS = []
def fit(body, pts, pad=110):
    xs = [a for a, b in pts]; ys = [b for a, b in pts]; w = max(xs) - min(xs); h = max(ys) - min(ys)
    sc = (1000 - 2 * pad) / max(w, h); tx = 500 - sc * (min(xs) + w / 2); ty = 500 - sc * (min(ys) + h / 2)
    return f'<g transform="translate({tx:.1f},{ty:.1f}) scale({sc:.4f})">{body}</g>'
def cube(x, y, z, h=1):
    t = [iso(x, y, z + h), iso(x + 1, y, z + h), iso(x + 1, y + 1, z + h), iso(x, y + 1, z + h)]
    lft = [iso(x, y + 1, z + h), iso(x + 1, y + 1, z + h), iso(x + 1, y + 1, z), iso(x, y + 1, z)]
    rgt = [iso(x + 1, y, z + h), iso(x + 1, y + 1, z + h), iso(x + 1, y + 1, z), iso(x + 1, y, z)]
    _PTS.extend(t + lft + rgt)
    f = lambda pts, op: f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="currentColor" opacity="{op}" stroke="white" stroke-width="10" stroke-linejoin="round"/>'
    return f(t, .25) + f(lft, .62) + f(rgt, 1)
_PTS.clear(); blocks = "".join(cube(*c) for c in [(-1, -1, 0, 2.2), (0, -1, 0, 1.4), (-1, 0, 0, 1), (0, 0, 0, 0.6)])
add("X8", "입체·공간", "블록 묶음", "높이가 다른 상자 넷 — 건물들의 덩어리", fit(blocks, list(_PTS)))
rib = f'<path d="M120,330 C380,150 620,150 880,330 L880,470 C620,290 380,290 120,470 Z" fill="currentColor"/><path d="M120,530 C380,710 620,710 880,530 L880,670 C620,850 380,850 120,670 Z" fill="currentColor" opacity=".45"/><path d="M880,330 L880,470 L120,530 L120,670" fill="none" stroke="currentColor" stroke-width="0"/>'
add("X9", "입체·공간", "두 겹 띠", "위로 휘고 아래로 휘는 두 띠 — 흐름의 앞과 뒤", rib)
sph = '<defs><clipPath id="cx10"><circle cx="500" cy="500" r="430"/></clipPath></defs><g clip-path="url(#cx10)">' + "".join(f'<ellipse cx="500" cy="{500 + 430*math.sin(t)}" rx="{430*math.cos(t)+2:.1f}" ry="{60*math.cos(t)+1:.1f}" fill="none" stroke="currentColor" stroke-width="{26+30*abs(math.sin(t)):.1f}"/>' for t in [k * math.pi / 9 - math.pi / 2 for k in range(1, 9)]) + '</g><circle cx="500" cy="500" r="430" fill="none" stroke="currentColor" stroke-width="40"/>'
add("X10", "입체·공간", "위도선 구", "기울어진 띠로 감은 공 — 지구·태양·에너지", sph)
_PTS.clear(); ter = "".join(cube(*c) for c in [(0, 0, 0, 0.6), (0, 0.6, 0, 1.2), (0, 1.2, 0, 1.8), (0, 1.8, 0, 2.4)])
add("X11", "입체·공간", "계단 매스", "한 단씩 높아지는 덩어리 — 성장, 쌓이는 층", fit(ter, list(_PTS)))
# D 유기·덩어리
mb = unary_union([Point(360, 600).buffer(250), Point(640, 420).buffer(210), Point(620, 720).buffer(150)]).buffer(70).buffer(-70)
add("X12", "유기·덩어리", "메타볼", "녹아 붙은 세 덩어리 — 합쳐지는 분야", fill(mb))
drop = Point(500, 600).buffer(330).union(Polygon([(500, 60), (210, 470), (790, 470)])).buffer(40).buffer(-40).difference(Point(500, 620).buffer(130))
add("X13", "유기·덩어리", "구멍 난 물방울", "물방울 덩어리와 둥근 빈 곳 — 물·열·순환", fill(drop))
pb = unary_union([Point(500, 800).buffer(1).buffer(1)])
peb = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="currentColor" transform="rotate({r} {x} {y})"/>' for x, y, rx, ry, r in [(500, 800, 380, 130, 0), (470, 545, 270, 105, -6), (520, 330, 165, 82, 8), (500, 165, 80, 52, 0)])
add("X14", "유기·덩어리", "쌓은 돌", "크기가 줄며 쌓인 돌 — 균형과 안정", peb)
def branch(x, y, a, L, w, dep):
    if dep == 0: return dot(x, y, w * 0.9)
    x2, y2 = x + L * math.cos(a), y - L * math.sin(a)
    return stroke(f"M{x:.1f},{y:.1f} L{x2:.1f},{y2:.1f}", w) + branch(x2, y2, a + 0.42, L * 0.72, w * 0.72, dep - 1) + branch(x2, y2, a - 0.42, L * 0.72, w * 0.72, dep - 1)
add("X15", "유기·덩어리", "가지", "두 갈래씩 나뉘는 가지 — 성장, 결정 트리", branch(500, 930, math.pi / 2, 300, 70, 4))
# E 광학·패턴
mo = "".join(f'<circle cx="430" cy="470" r="{r}" fill="none" stroke="currentColor" stroke-width="16"/>' for r in range(40, 440, 40)) + "".join(f'<circle cx="570" cy="530" r="{r}" fill="none" stroke="currentColor" stroke-width="16"/>' for r in range(40, 440, 40))
add("X16", "광학·패턴", "모아레", "두 겹 동심원이 만드는 물결 — 겹침에서 생기는 무늬", f'<defs><clipPath id="c16"><rect x="60" y="60" width="880" height="880" rx="440"/></clipPath></defs><g clip-path="url(#c16)">{mo}</g>')
sq = ""
for k in range(9):
    s = 860 * (0.84 ** k); a = k * 9
    sq += f'<rect x="{500-s/2:.1f}" y="{500-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" rx="{s*0.12:.1f}" fill="none" stroke="currentColor" stroke-width="{max(10, 40*0.86**k):.1f}" transform="rotate({a} 500 500)"/>'
add("X17", "광학·패턴", "도는 사각형", "조금씩 돌며 작아지는 사각형 — 회전과 수렴", sq)
hc = ""
for r in range(4):
    for cidx in range(4):
        x, y, R = 60 + cidx * 220 + 110, 60 + r * 220 + 110, 100
        up = (r + cidx) % 2 == 0
        hc += f'<path d="M{x-R},{y + (30 if up else -30)} A{R},{R} 0 0 {1 if up else 0} {x+R},{y + (30 if up else -30)} Z" fill="currentColor"/>'
add("X18", "광학·패턴", "반원 리듬", "엎고 젖힌 반원 열여섯 — 바우하우스식 리듬", hc)
# F 데이터 기호
pd = ""
for i in range(26):
    t = i / 25; x = 90 + 820 * t; yl = 820 - 640 * t
    sp = 230 * (1 - t) ** 1.6; y = yl + random.uniform(-sp, sp); pd += dot(x, y, 22 + 26 * t)
add("X19", "데이터 기호", "흩어짐에서 선으로", "흩어진 점이 한 줄로 모인다 — 데이터에서 모델로(학습)", pd)
sn = stroke(poly([(70 + 860 * k / 120, 500 - 230 * math.sin(2 * math.pi * k / 120 * 1.2)) for k in range(121)]), 58)
for _ in range(34):
    t = random.random(); x = 70 + 860 * t; y = 500 - 230 * math.sin(2 * math.pi * t * 1.2) + random.gauss(0, 95)
    if 70 < y < 930: sn += dot(x, y, 15)
add("X20", "데이터 기호", "신호와 잡음", "매끈한 곡선 둘레의 흩어진 점 — 측정과 추정", sn)
def sqsvg(k, size, frame=True):
    fr = '<rect x="2" y="2" width="996" height="996" fill="none" stroke="#d9d9d4" stroke-width="4" stroke-dasharray="14 14"/>' if frame else ""
    return f'<svg viewBox="0 0 1000 1000" width="{size}" height="{size}" style="color:{INK};display:block">{fr}{S[k][3]}</svg>'
def lockup(k, h):
    sc = 0.781; gap = 220; W = 1000 * sc + gap + WM["w"]
    return f'<svg viewBox="-20 -860 {W+40} 900" style="height:{h}px;width:auto;color:{INK};display:block"><g transform="translate(0,-781) scale({sc})">{S[k][3]}</g><path transform="translate({1000*sc+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
fams = []
for k, v in S.items():
    if v[0] not in fams: fams.append(v[0])
out = ""
for fam in fams:
    cards = "".join(f'<div class="card"><div class="hd"><b>{k}</b> {n}</div><div class="desc">{d}</div><div class="big">{sqsvg(k,140)}</div><div class="sm"><span>{sqsvg(k,32,False)}</span><span>{sqsvg(k,16,False)}</span><em>32 · 16px</em></div><div class="lk">{lockup(k,30)}</div></div>' for k, (f, n, d, b) in S.items() if f == fam)
    out += f'<h2>{fam}</h2><div class="grid">{cards}</div>'
css = open(OUT + "site/symbols2.html").read().split("<style>")[1].split("</style>")[0]
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 와일드카드 심볼</title><style>{css}</style></head><body><h1>betlab 심볼 — 와일드카드</h1><div class="sub">현재 로고와 상관없이 여섯 갈래로 넓게 그렸다. 정사각형 틀(점선), 밝은 바탕. 나란히 놓은 묶음에서는 심볼 한 변을 b 높이에 맞췄다(워드마크는 지금의 Comfortaa 수정판).</div>{out}</body></html>'
open(OUT + "site/wild.html", "w").write(html); print(len(S))
