"""심볼 방향 스케치. 워드마크(Comfortaa 700, a–b 108)와 같은 획 굵기로 그린 거친 시안."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json, math, os, importlib.util as u
s = u.spec_from_file_location('r2h', os.path.join(os.path.dirname(__file__), 'r2_helpers.py')); m = u.module_from_spec(s); s.loader.exec_module(m)
CSS, page = m.CSS, m.page
OUT = POC + ""
WM = json.load(open(OUT + "w700.json"))["108"]
SW = 102  # 워드마크 세로획 굵기(700)
def P(cx, cy, R, deg): t = math.radians(deg); return (cx + R * math.cos(t), cy - R * math.sin(t))
def arc(cx, cy, R, a0, a1):
    x0, y0 = P(cx, cy, R, a0); x1, y1 = P(cx, cy, R, a1); large = 1 if (a1 - a0) % 360 > 180 else 0
    return f'M{x0:.1f},{y0:.1f} A{R},{R} 0 {large} 0 {x1:.1f},{y1:.1f}'
st = f'fill="none" stroke="currentColor" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round"'
SY = {
 "S1": ("궤적", "열린 고리와 점 하나 — 흐름, 움직이는 데이터 점", 781,
        f'<path d="{arc(390,-390,330,40,320)}" {st}/><circle cx="{P(390,-390,330,0)[0]:.1f}" cy="-390" r="66" fill="currentColor"/>'),
 "S2": ("분포", "종 모양 곡선과 꼭대기의 점 — 확률·불확실성(베이지안)", 900,
        f'<path d="M51,-51 C250,-51 300,-640 450,-640 C600,-640 650,-51 849,-51" {st}/><circle cx="450" cy="-640" r="70" fill="currentColor"/>'),
 "S3": ("입자", "크기가 점점 커지는 점 격자 — 입자·데이터·빛", 781,
        "".join(f'<circle cx="{100+290*i}" cy="{-100-290*j}" r="{34+20*(i+j)}" fill="currentColor"/>' for i in range(3) for j in range(3))),
 "S4": ("지붕과 점", "둥근 지붕 선과 아래의 점 — 건물과 그 안의 데이터", 781,
        f'<path d="M70,-360 L390,-680 L710,-360" {st}/><circle cx="390" cy="-170" r="90" fill="currentColor"/>'),
 "S5": ("연결", "두 점을 잇는 곡선 — 연결·전이(전이학습)", 781,
        f'<path d="M140,-140 C140,-520 640,-260 640,-640" {st}/><circle cx="140" cy="-140" r="110" fill="currentColor"/><circle cx="640" cy="-640" r="110" fill="currentColor"/>'),
 "S6": ("고리와 막대", "워드마크의 동그라미·세로획으로 짠 에너지 기호", 781,
        f'<path d="{arc(390,-330,280,115,425)}" {st}/><path d="M390,-360 L390,-730" {st}/>'),
}
def icon(k, size):
    name, _, w, body = SY[k]; S = 781 / 0.62; cx = w / 2; cy = -390
    return f'<svg width="{size}" height="{size}" viewBox="{cx-S/2} {cy-S/2} {S} {S}" style="color:#f5f4f0"><rect x="{cx-S/2}" y="{cy-S/2}" width="{S}" height="{S}" rx="{S*0.22}" fill="#121316"/>{body}</svg>'
def lockup(k, h, color, bg):
    name, _, w, body = SY[k]; gap = 230; W = w + gap + WM["w"] + 40
    return f'<svg viewBox="-40 -900 {W+40} 1000" style="height:{h}px;width:auto;color:{color}"><g>{body}</g><path transform="translate({w+gap},0)" d="{WM["d"]}" fill="currentColor"/></svg>'
g = 'style="grid-template-columns:repeat(3,minmax(0,1fr))"'
cards = ""
for k, (name, desc, w, body) in SY.items():
    cards += f'''<div class="card"><div class="ch">{k} · {name}</div><div class="desc">{desc}</div>
<div class="c favs">{icon(k,64)}{icon(k,32)}{icon(k,16)}</div>
<div class="c s l">{lockup(k, 30, "#121316", "l")}</div>
<div class="c s d">{lockup(k, 30, "#f3f4f6", "d")}</div></div>'''
css = CSS + '.card{display:grid;gap:6px} .desc{font-size:11.5px;color:var(--mute);min-height:34px} .favs{gap:14px}'
html = page("betlab 심볼 — 방향 스케치", "betlab 앞에 놓고 파비콘으로도 쓸 심볼의 방향만 거칠게 그렸다. 획 굵기는 워드마크(700)의 세로획과 같다. 칸마다 앱 아이콘 64·32·16px, 흰 바탕·어두운 바탕에 betlab과 나란히 놓은 모습.", f'<div class="g" {g}>{cards}</div>').replace(CSS, css)
open(OUT + "site/symbols.html", "w").write(html); print("ok")
