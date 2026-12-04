"""점·선·면으로 줄인 심볼. 정사각형 틀(1000), 요소 1~3개. 16·12px에서 모양이 남는지 먼저 본다."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json
OUT = POC + ""
V = json.load(open(OUT + "blend.json")); WM = V["v6"]; INK = "#17181b"
S = {}
def add(k, el, name, desc, body): S[k] = (el, name, desc, body)
sq = lambda: '<rect x="80" y="80" width="840" height="840" fill="currentColor"/>'
add("M1", "면 + 점", "빈 점이 있는 면", "사각 면에 치우친 빈 점 — 공간 안의 측정점", f'<path fill="currentColor" fill-rule="evenodd" d="M80,80 H920 V920 H80 Z M610,390 m-130,0 a130,130 0 1,0 260,0 a130,130 0 1,0 -260,0"/>')
add("M2", "면 + 선", "지평선이 있는 면", "사각 면을 가르는 빈 선 — 기준선, 문턱", f'<path fill="currentColor" fill-rule="evenodd" d="M80,80 H920 V920 H80 Z M80,600 H920 V710 H80 Z"/>')
add("M3", "면 + 선 + 점", "지평선 위의 점", "빈 선 위에 빈 점 — 기준 위의 관측", f'<path fill="currentColor" fill-rule="evenodd" d="M80,80 H920 V920 H80 Z M80,640 H920 V740 H80 Z M500,400 m-120,0 a120,120 0 1,0 240,0 a120,120 0 1,0 -240,0"/>')
add("M4", "점 + 선", "선 위의 점", "바닥선 위에 놓인 점 — 축 위의 데이터", '<circle cx="500" cy="420" r="250" fill="currentColor"/><rect x="80" y="760" width="840" height="140" rx="0" fill="currentColor"/>')
add("M5", "점 + 면", "면 위의 점", "아래 반 면 위에 뜬 점 — 떠오르는 해, 측정", '<circle cx="500" cy="300" r="210" fill="currentColor"/><rect x="80" y="580" width="840" height="340" fill="currentColor"/>')
add("M6", "선 + 면", "기울기", "삼각 면과 나란한 선 — 추세, 경사", '<path d="M920,180 V920 H180 Z" fill="currentColor"/><path d="M80,700 L700,80" stroke="currentColor" stroke-width="130" stroke-linecap="butt"/>')
add("M7", "면 + 면", "둥근 면과 곧은 면", "사분원과 사각 — 둥근 것과 곧은 것(건축)", '<path d="M80,500 A420,420 0 0 1 500,80 V500 Z" fill="currentColor"/><rect x="530" y="530" width="390" height="390" fill="currentColor"/>')
add("M8", "점 + 선 + 점", "이은 두 점", "두 점을 잇는 선 — 상관, 연결", '<path d="M250,750 L750,250" stroke="currentColor" stroke-width="120"/><circle cx="250" cy="750" r="170" fill="currentColor"/><circle cx="750" cy="250" r="170" fill="currentColor"/>')
add("M9", "선 셋", "높아지는 세 선", "높아지는 세 막대 — 성장, 시계열", "".join(f'<rect x="{110+i*300}" y="{920-h}" width="180" height="{h}" fill="currentColor"/>' for i, h in enumerate([330, 580, 840])))
add("M10", "면 + 점", "반원 위의 점", "반원 면 위의 점 — 건물(돔)과 해·에너지", '<path d="M80,920 A420,420 0 0 1 920,920 Z" fill="currentColor"/><circle cx="500" cy="210" r="130" fill="currentColor"/>')
add("M11", "면 + 점", "모서리의 면과 점", "구석의 사분원과 맞은편 점 — 방과 그 안의 센서", '<path d="M80,80 H640 A560,560 0 0 1 80,640 Z" fill="currentColor"/><circle cx="760" cy="760" r="160" fill="currentColor"/>')
add("M12", "점 셋", "커지는 세 점", "대각으로 커지는 점 — 진행, 배움", '<circle cx="190" cy="810" r="100" fill="currentColor"/><circle cx="440" cy="560" r="150" fill="currentColor"/><circle cx="740" cy="260" r="200" fill="currentColor"/>')
add("M13", "면 + 면", "어긋난 두 면", "겹치듯 어긋난 두 사각 — 층, 레이어", '<rect x="80" y="80" width="560" height="560" fill="currentColor"/><rect x="380" y="380" width="540" height="540" fill="currentColor" opacity=".45"/>')
add("M14", "면 + 선", "선이 지나는 원", "원 면을 가르는 빈 선 — 지평선과 해", '<defs><mask id="m14"><rect width="1000" height="1000" fill="white"/><rect x="0" y="560" width="1000" height="100" fill="black"/></mask></defs><circle cx="500" cy="500" r="420" fill="currentColor" mask="url(#m14)"/>')
add("M15", "면 + 점", "빈 점이 있는 원", "원 면에 치우친 빈 점 — 관측, 일식", '<path fill="currentColor" fill-rule="evenodd" d="M80,500 a420,420 0 1,0 840,0 a420,420 0 1,0 -840,0 Z M600,400 m-120,0 a120,120 0 1,0 240,0 a120,120 0 1,0 -240,0"/>')
add("M16", "선 + 점", "선과 점 — b를 줄인 것", "세로선 하나와 점 하나 — b(세로획 + 동그라미)를 점·선으로", '<rect x="150" y="80" width="170" height="840" fill="currentColor"/><circle cx="640" cy="660" r="260" fill="currentColor"/>')
def sqsvg(k, size, frame=True):
    fr = '<rect x="2" y="2" width="996" height="996" fill="none" stroke="#d9d9d4" stroke-width="4" stroke-dasharray="14 14"/>' if frame else ""
    return f'<svg viewBox="0 0 1000 1000" width="{size}" height="{size}" style="color:{INK};display:block">{fr}{S[k][3]}</svg>'
BH = 817  # G 워드마크의 b 높이
def lockup(k, h):
    sc = BH / 1000; gap = 200; W = 1000 * sc + gap + WM["w"]
    return f'<svg viewBox="-20 -900 {W+40} 960" style="height:{h}px;width:auto;color:{INK};display:block"><g transform="translate(0,{-BH}) scale({sc})">{S[k][3]}</g><path transform="translate({1000*sc+gap},0)" d="{WM["d"]}" fill="currentColor" fill-rule="evenodd"/></svg>'
cards = "".join(f'<div class="card"><div class="hd"><b>{k}</b> {n} <i>{el}</i></div><div class="desc">{d}</div><div class="big">{sqsvg(k,120)}</div><div class="sm"><span>{sqsvg(k,32,False)}</span><span>{sqsvg(k,16,False)}</span><span>{sqsvg(k,12,False)}</span><em>32 · 16 · 12px</em></div><div class="lk">{lockup(k,30)}</div><div class="lk s">{lockup(k,16)}</div></div>' for k, (el, n, d, b) in S.items())
css = open(OUT + "site/symbols2.html").read().split("<style>")[1].split("</style>")[0] + ".hd i{font-style:normal;color:#6f7177;font-size:11px;margin-left:4px} .lk.s{border-top:none;padding-top:0}"
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 점·선·면</title><style>{css}</style></head><body><h1>betlab 심볼 — 점·선·면으로</h1><div class="sub">작은 크기에서도 모양이 남도록 점·선·면 한두 개(많아야 셋)로만 짰다. 정사각형 틀(점선), 밝은 바탕. 32·16·12px로 먼저 판단하고, 아래는 워드마크 G(Poiret 원 + 수평 e)와 b 높이로 나란히 놓은 30px·16px.</div><div class="grid">{cards}</div></body></html>'
open(OUT + "site/dlp.html", "w").write(html); print(len(S))
