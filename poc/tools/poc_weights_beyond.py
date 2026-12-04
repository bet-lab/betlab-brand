import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, os, importlib.util as u
sys.path.insert(0, os.path.dirname(__file__))
import detail
OUT = POC + ""
GAPS = (100, 108, 122, 112, 96)
WS = [700, 750, 800, 850]
V = {w: detail.compose2(w=w, gaps=GAPS) for w in WS}
INK = "#17181b"
def svg(v, h=None, vb=None, color=INK):
    vb = vb or f"-40 -1000 {max(3300, v['w'])+80} 1150"
    hh = f'height:{h}px;width:auto' if h else 'width:100%'
    return f'<svg viewBox="{vb}" style="{hh};display:block;color:{color}"><path d="{v["d"]}" fill="currentColor"/></svg>'
cols = "".join(f'<div class="ch">{w}{" · 원본 끝" if w==700 else " · 늘린 굵기"}</div>' for w in WS)
rows = [("큰 로고", lambda v: f'<div class="c">{svg(v)}</div>'),
        ("e·a 확대 — 안쪽 빈 곳이 막히는지", lambda v: f'<div class="c">{svg(v, vb=f"{v[chr(120)+chr(115)][1]-40} -640 {v[chr(120)+chr(115)][2]-v[chr(120)+chr(115)][1]+40} 700")}</div>'),
        ("머리말 24px", lambda v: f'<div class="c s">{svg(v, 27.6)}</div>'),
        ("작은 로고 14px", lambda v: f'<div class="c s">{svg(v, 16.1)}</div>'),
        ("어두운 바탕 24px (같은 굵기)", lambda v: f'<div class="c s dk">{svg(v, 27.6, color="#f3f4f6")}</div>')]
body = f'<div class="g">{cols}' + "".join(f'<div class="rl">{lab}</div>' + "".join(fn(V[w]) for w in WS) for lab, fn in rows) + '</div>'
css = '''
:root { --bg:#f4f4f1; --card:#fff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; }
* { box-sizing:border-box; margin:0; } body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 12px; }
.g { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; } .rl { grid-column:1/-1; font-size:11.5px; color:var(--mute); margin-top:6px; }
.ch { font-weight:650; font-size:12.5px; } .c { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; display:flex; justify-content:center; align-items:center; }
.c.s { min-height:48px; } .c.dk { background:#101114; border-color:#101114; }
'''
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 굵기 700 너머</title><style>{css}</style></head><body><h1>betlab 굵기 — 700 너머</h1><div class="sub">Comfortaa 원본은 700이 끝이다. 750·800·850은 원본의 가는 판(300)과 굵은 판(700) 사이 차이를 같은 방향으로 늘려 만든 것(외삽)이다. 간격은 a–b 96. 확대 줄에서 e와 a의 안쪽 빈 곳이 얼마나 줄어드는지 본다.</div>{body}</body></html>'
open(OUT + "site/weights-beyond.html", "w").write(html); print({w: round(V[w]["w"]) for w in WS})
