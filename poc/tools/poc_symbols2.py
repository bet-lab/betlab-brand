"""심볼 방향 스케치 2차 — 라이트 모드, 여섯 갈래 × 넷. 좌표: 왼쪽 위 원점, 높이 781(워드마크 b 높이), 획 102(워드마크 세로획)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math
OUT = POC + ""
WM = json.load(open(OUT + "w700.json"))["108"]
SW = 102; H = 781; INK = "#17181b"
st = f'fill="none" stroke="currentColor" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round"'
def dot(x, y, r, op=1): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="currentColor" opacity="{op}"/>'
def P(cx, cy, R, deg): t = math.radians(deg); return (cx + R * math.cos(t), cy - R * math.sin(t))
def arc(cx, cy, R, a0, a1, sweep_ccw=True):
    x0, y0 = P(cx, cy, R, a0); x1, y1 = P(cx, cy, R, a1); span = (a1 - a0) % 360
    return f'M{x0:.1f},{y0:.1f} A{R},{R} 0 {1 if span > 180 else 0} 0 {x1:.1f},{y1:.1f}'
def path(d, extra=""): return f'<path d="{d}" {st} {extra}/>'
def wave(y, amp, x0=60, x1=720, n=1.5):
    pts = []; N = 40
    for i in range(N + 1):
        x = x0 + (x1 - x0) * i / N; pts.append((x, y - amp * math.sin(2 * math.pi * n * i / N)))
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
S = {}
def add(k, fam, name, desc, w, body): S[k] = (fam, name, desc, w, body)
# A 점·입자
add("A1", "점·입자", "점 격자", "크기가 커지는 3×3 점", 781, "".join(dot(100 + 290 * i, 681 - 290 * j, 34 + 20 * (i + j)) for i in range(3) for j in range(3)))
ga = math.pi * (3 - math.sqrt(5)); a2 = ""
for i in range(1, 46):
    r = 345 * math.sqrt(i / 45); t = i * ga; a2 += dot(390 + r * math.cos(t), 390 + r * math.sin(t), 14 + 30 * (i / 45))
add("A2", "점·입자", "해바라기 배열", "황금각으로 퍼지는 점 — 자라는 데이터", 781, a2)
a3 = dot(390, 390, 92) + "".join(dot(*P(390, 390, 210, 60 * k), 52) for k in range(6)) + "".join(dot(*P(390, 390, 340, 30 * k + 15), 30) for k in range(12))
add("A3", "점·입자", "점 원반", "가운데서 바깥으로 작아지는 점 고리", 781, a3)
pts = [(110, 640), (230, 560), (330, 500), (430, 360), (540, 300), (660, 150)]
add("A4", "점·입자", "산점도와 추세선", "흩어진 점 위의 직선 — 데이터에서 규칙 찾기", 781,
    f'<path d="M90,690 L700,100" fill="none" stroke="currentColor" stroke-width="{SW*0.45}" stroke-linecap="round" opacity=".35"/>' + "".join(dot(x + (25 if i % 2 else -25), y, 58) for i, (x, y) in enumerate(pts)))
# B 선·흐름
add("B1", "선·흐름", "세 흐름선", "나란히 흐르는 물결 — 공기·열의 흐름", 781, path(wave(170, 70)) + path(wave(390, 70)) + path(wave(610, 70)))
add("B2", "선·흐름", "등고선", "중심이 어긋난 세 고리 — 열 분포의 등온선", 781,
    f'<ellipse cx="390" cy="400" rx="330" ry="300" {st}/><ellipse cx="430" cy="420" rx="185" ry="165" {st}/>' + dot(460, 430, 62))
sp = []; N = 120
for i in range(N + 1):
    t = 4.2 * math.pi * i / N; r = 40 + 330 * i / N; sp.append((390 + r * math.cos(t), 390 + r * math.sin(t)))
add("B3", "선·흐름", "나선", "안에서 밖으로 풀리는 선", 781, path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in sp)))
add("B4", "선·흐름", "돌아 흐르는 선", "점을 비켜 흐르는 유선 — 건물을 지나는 바람·열", 781,
    dot(390, 390, 120) + path("M40,200 C220,200 260,110 390,110 C520,110 560,200 740,200") + path("M40,580 C220,580 260,670 390,670 C520,670 560,580 740,580"))
# C 고리·모듈(워드마크의 동그라미·세로획)
add("C1", "고리·모듈", "궤적", "열린 고리와 점", 781, path(arc(390, 390, 330, 40, 320)) + dot(*P(390, 390, 330, 0), 66))
add("C2", "고리·모듈", "두 고리", "겹친 두 동그라미 — 여러 분야가 만나는 자리", 900, f'<circle cx="290" cy="390" r="235" {st}/><circle cx="610" cy="390" r="235" {st}/>')
add("C3", "고리·모듈", "반원과 수평선", "지평선 위의 반원 — 해·에너지", 781, path(arc(390, 560, 300, 0, 180)) + path("M51,700 L730,700"))
add("C4", "고리·모듈", "고리 안의 점", "한쪽으로 치우친 점 — 측정·센서", 781, f'<circle cx="390" cy="390" r="330" {st}/>' + dot(500, 300, 95))
# D 데이터 그림
add("D1", "데이터 그림", "분포", "종 모양 곡선과 바닥선 — 확률·불확실성", 900, path("M51,600 C250,600 300,110 450,110 C600,110 650,600 849,600") + path("M51,730 L849,730"))
add("D2", "데이터 그림", "막대 셋", "높아지는 둥근 막대", 781, path("M140,700 L140,520") + path("M390,700 L390,330") + path("M640,700 L640,90"))
nodes = [(150, 620), (390, 160), (630, 560), (420, 470)]
edges = [(0, 1), (1, 2), (0, 3), (3, 2), (1, 3)]
add("D3", "데이터 그림", "작은 네트워크", "네 점과 이음선 — 그래프·인공지능", 781,
    "".join(f'<path d="M{nodes[a][0]},{nodes[a][1]} L{nodes[b][0]},{nodes[b][1]}" fill="none" stroke="currentColor" stroke-width="{SW*0.4}" stroke-linecap="round"/>' for a, b in edges) + "".join(dot(x, y, 78) for x, y in nodes))
add("D4", "데이터 그림", "2×2 열지도", "농도가 다른 네 칸 — 측정값의 지도", 781,
    "".join(f'<rect x="{40+380*i}" y="{40+380*j}" width="320" height="320" rx="90" fill="currentColor" opacity="{op}"/>' for (i, j), op in zip([(0,0),(1,0),(0,1),(1,1)], [1, .55, .3, .12])))
# E 건축·환경
add("E1", "건축·환경", "창 격자", "네 개의 둥근 창 — 건물의 입면", 781, "".join(f'<rect x="{51+390*i}" y="{51+390*j}" width="290" height="290" rx="90" {st}/>' for i in range(2) for j in range(2)))
add("E2", "건축·환경", "지붕과 점", "지붕 선과 아래의 점", 781, path("M70,420 L390,100 L710,420") + dot(390, 600, 95))
add("E3", "건축·환경", "아치와 점", "둥근 아치 안의 점 — 공간과 그 안의 데이터", 781, path("M90,730 L90,390 A300,300 0 0 1 690,390 L690,730") + dot(390, 560, 90))
add("E4", "건축·환경", "해와 지붕", "지붕 선 위의 점 — 태양과 건물", 781, path("M70,700 L390,380 L710,700") + dot(390, 140, 95))
# F 연결·전이
add("F1", "연결·전이", "곡선으로 잇기", "두 점을 잇는 곡선 — 연결", 781, path("M140,640 C140,260 640,520 640,140") + dot(140, 640, 110) + dot(640, 140, 110))
add("F2", "연결·전이", "큰 점에서 작은 점으로", "호로 이어진 두 점 — 아는 데서 모르는 데로(전이)", 900, dot(220, 520, 170) + path("M330,330 Q560,60 760,330") + dot(760, 470, 75))
add("F3", "연결·전이", "커지는 세 점", "호를 따라 커지는 점 — 배움·진행", 900, dot(120, 600, 50) + dot(420, 380, 85) + dot(740, 230, 130))
add("F4", "연결·전이", "겹친 두 점", "큰 원과 작은 원이 살짝 겹침 — 합쳐지는 지식", 900, dot(330, 400, 300) + f'<circle cx="700" cy="400" r="150" fill="currentColor" opacity=".45"/>')
def sym(k, h, color=INK):
    fam, name, desc, w, body = S[k]; pad = 40
    return f'<svg viewBox="{-pad} {-pad} {w+2*pad} {H+2*pad}" style="height:{h}px;width:auto;color:{color};display:block">{body}</svg>'
def lockup(k, h, color=INK):
    fam, name, desc, w, body = S[k]; gap = 230; W = w + gap + WM["w"]
    return f'<svg viewBox="-30 -900 {W+60} 1000" style="height:{h}px;width:auto;color:{color};display:block"><g transform="translate(0,-781)">{body}</g><path transform="translate({w+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
fams = []
for k, v in S.items():
    if v[0] not in fams: fams.append(v[0])
html_f = ""
for fam in fams:
    cards = ""
    for k, (f, name, desc, w, body) in S.items():
        if f != fam: continue
        cards += f'''<div class="card"><div class="hd"><b>{k}</b> {name}</div><div class="desc">{desc}</div>
<div class="big">{sym(k, 92)}</div>
<div class="sm"><span>{sym(k, 32)}</span><span>{sym(k, 16)}</span><em>32 · 16px</em></div>
<div class="lk">{lockup(k, 26)}</div></div>'''
    html_f += f'<h2>{fam}</h2><div class="grid">{cards}</div>'
css = '''
:root { --bg:#f4f4f1; --card:#ffffff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; }
* { box-sizing:border-box; margin:0; }
body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 6px; }
h2 { font-size:13px; font-weight:650; margin:18px 0 8px; }
.grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; }
@media (max-width:700px) { .grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px; display:grid; gap:8px; }
.hd { font-size:12.5px; } .hd b { font-weight:700; margin-right:4px; }
.desc { font-size:11.5px; color:var(--mute); min-height:34px; }
.big { display:flex; justify-content:center; padding:10px 0; }
.sm { display:flex; align-items:center; gap:12px; } .sm em { font:10px ui-monospace,monospace; color:var(--mute); margin-left:auto; font-style:normal; }
.lk { border-top:1px solid var(--line); padding-top:10px; display:flex; justify-content:center; }
'''
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 심볼 2차</title><style>{css}</style></head><body><h1>betlab 심볼 — 방향 스케치 2차</h1><div class="sub">밝은 바탕 기준. 여섯 갈래 × 넷 = 스물넷. 획 굵기는 워드마크(굵기 700) 세로획과 같다. 칸마다 심볼 크게, 32·16px(파비콘 크기), betlab과 나란히 놓은 머리말 크기.</div>{html_f}</body></html>'
open(OUT + "site/symbols2.html", "w").write(html); print(len(S))
