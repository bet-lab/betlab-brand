import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json
OUT = POC + ""
J = json.load(open(OUT + "compare.json")); V, E, O = J["V"], J["E"], J["O"]
INK = "#17181b"; MK = "rgba(194,65,12,.9)"
def word(v, h=None):
    hh = f"height:{h}px;width:auto" if h else "width:100%"
    return f'<svg viewBox="-40 -1000 {3480} 1150" style="{hh};display:block"><path d="{v["d"]}" fill="{INK}"/></svg>'
def eclose(k):
    e = E[k]; x0, y0, x1, y1 = e["bounds"]; R = (O["bounds"][2] - O["bounds"][0]) / 2
    cx, cy = x0 + R, (O["bounds"][1] + O["bounds"][3]) / 2
    guide = f'<circle cx="{cx}" cy="{-cy}" r="{R+6}" fill="none" stroke="{MK}" stroke-width="7" stroke-dasharray="2 18" stroke-linecap="round"/>'
    wtxt = f'<text x="{(x0+x1)/2}" y="110" text-anchor="middle" font-size="60" font-family="-apple-system,sans-serif" fill="#6f7177">폭 {round(x1-x0)}</text>'
    return f'<svg viewBox="0 -620 680 780" style="width:100%;display:block"><path d="{e["d"]}" fill="{INK}"/>{guide}{wtxt}</svg>'
css = '''
:root { --bg:#f4f4f1; --card:#fff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; }
* { box-sizing:border-box; margin:0; } body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 6px; } h2 { font-size:13px; font-weight:650; margin:18px 0 8px; }
.g { display:grid; gap:8px; } .rl { grid-column:1/-1; font-size:11.5px; color:var(--mute); margin-top:4px; } .ch { font-weight:650; font-size:12.5px; }
.c { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; display:flex; justify-content:center; align-items:center; } .c.s { min-height:48px; }
ul { font-size:12px; color:var(--mute); padding-left:18px; margin-top:6px; } b.n { color:#c2410c; }
'''
g3 = 'style="grid-template-columns:repeat(3,minmax(0,1fr))"'; g4 = 'style="grid-template-columns:repeat(4,minmax(0,1fr))"'
s1 = f'<h2>① 원본 Comfortaa와 지금 로고</h2><div class="g" {g3}><div class="ch">원본 600 · 처음 고른 판</div><div class="ch">원본 700 · 원본의 가장 굵은 판</div><div class="ch">지금 로고 · 800</div>'
s1 += '<div class="rl">큰 크기</div>' + "".join(f'<div class="c">{word(V[k])}</div>' for k in ("orig600", "orig700", "now800"))
s1 += '<div class="rl">머리말 24px</div>' + "".join(f'<div class="c s">{word(V[k], 27.6)}</div>' for k in ("orig600", "orig700", "now800")) + '</div>'
s1 += '<ul><li><b class="n">1</b> 굵기 600 → 800: 원본 300·700 판의 차이를 늘려 만듦(세로획 92 → 112, 글자 크기 1000 기준)</li><li><b class="n">2</b> l: 아래 꼬리를 떼고 곧은 막대로</li><li><b class="n">3</b> 간격: 원본보다 전체 폭 약 5% 좁음(3368 → 3199). 특히 b–e, l–a, a–b를 눈으로 맞춤</li><li>글자 모양 자체(b·e·t·a)는 원본 그대로이고 굵기만 바뀜</li></ul>'
s2 = f'<h2>② e만 크게 — 점선 원은 b·a의 동그라미 크기</h2><div class="g" {g4}><div class="ch">원본 700 e</div><div class="ch">지금 800 e</div><div class="ch">후보 A · e 넓힘</div><div class="ch">후보 B · 동그라미로 다시</div>'
s2 += "".join(f'<div class="c">{eclose(k)}</div>' for k in ("orig700", "now800", "wide800", "geo800")) + '</div>'
s2 += '<ul><li>원본부터 e가 b·a의 동그라미보다 약 6% 좁다(522 대 550). 동그라미 둘 사이에 살짝 눌린 타원이 끼어 어색해 보인다.</li><li>가로줄 대 세로획 굵기 비율은 600·700·800 모두 약 0.78~0.80으로 같다 — 굵기를 늘린 탓은 아니다.</li><li><b class="n">A</b> 원래 e를 가로로 5.4% 늘려 폭을 맞춤(곡선은 원본, 왼쪽 획이 그만큼 조금 굵어짐)</li><li><b class="n">B</b> b·a와 같은 고리(o)에 가로줄과 틈을 내어 다시 그림 — 세 글자의 동그라미가 똑같아지고, 틈 끝은 둥글게</li></ul>'
s3 = f'<h2>③ 고친 e를 넣은 워드마크</h2><div class="g" {g3}><div class="ch">지금 800</div><div class="ch">A · e 넓힘</div><div class="ch">B · 동그라미로 다시</div>'
for lab, h in (("큰 크기", None), ("머리말 24px", 27.6), ("작은 로고 14px", 16.1)):
    s3 += f'<div class="rl">{lab}</div>' + "".join(f'<div class="c{" s" if h else ""}">{word(V[k], h)}</div>' for k in ("now800", "wide800", "geo800"))
s3 += '</div>'
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 원본 비교</title><style>{css}</style></head><body><h1>원본 Comfortaa와 지금 로고 — 그리고 e</h1><div class="sub">밝은 바탕. 숫자는 글자 크기 1000 기준.</div>{s1}{s2}{s3}</body></html>'
open(OUT + "site/compare.html", "w").write(html); print("ok")
