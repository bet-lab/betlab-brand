import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json
OUT = POC + ""
V = json.load(open(OUT + "blend.json")); J = json.load(open(OUT + "eflat.json"))
INK = "#17181b"
ROWS = [("now", "지금 · Comfortaa 800 수정판", "기준"),
        ("v0", "A · Poiret One 원본", "x-높이를 Comfortaa에 맞춤. 가는 아르데코 기하형"),
        ("v1", "B · Poiret One 굵게 · 둥근 끝", "윤곽을 36.5씩 불림(세로획 112 = Comfortaa 800). 끝이 둥글게 — Comfortaa의 결"),
        ("v2", "C · Poiret One 굵게 · 각진 끝", "같은 굵기, 모서리를 각지게 — 옛 로고의 결"),
        ("v3", "D · B를 Comfortaa 키에 맞춤", "Poiret은 위로 솟은 획이 길어서, b·l 높이를 Comfortaa(781)에 맞추면 x-높이가 작아짐"),
        ("v4", "E · Comfortaa + Poiret e", "b·t·l·a는 Comfortaa 800, e만 Poiret One 굵게"),
        ("v5", "F · Poiret 동그라미 글자 + Comfortaa 곧은 획", "b·e·a는 Poiret One 굵게, t·l은 Comfortaa"),
        ("v6", "G · Poiret 원으로 만든 수평 e + 둥근 끝", "Poiret One의 완전한 원 o에 수평 가로줄·수평 끝(옛 로고의 e)을 내고 모서리를 둥글게. 곧은 l, 키는 Comfortaa(D와 같음)")]
def word(v, h=None):
    st = f"height:{h}px;width:auto" if h else "width:100%"
    return f'<svg viewBox="-40 -1000 3720 1150" style="{st};display:block"><path d="{v["d"]}" fill="{INK}" fill-rule="evenodd"/></svg>'
def ez(k):
    d = J["e_flat"]["d"] if k == "now" else V[k]["e"]
    return f'<svg viewBox="0 -700 720 780" style="height:120px;width:auto;display:block;margin:0 auto"><path d="{d}" fill="{INK}" fill-rule="evenodd"/></svg>'
rows = ""
for k, lab, desc in ROWS:
    rows += f'<div class="row"><div class="meta"><b>{lab}</b><span>{desc}</span></div><div class="c big">{word(V[k])}</div><div class="c">{ez(k)}</div><div class="c sm">{word(V[k], 27.6)}{word(V[k], 16.1)}</div></div>'
css = '''
:root { --bg:#f4f4f1; --card:#fff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; }
* { box-sizing:border-box; margin:0; } body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 12px; }
.ref { background:#fff; border:1px solid var(--line); border-radius:12px; padding:14px; margin-bottom:12px; display:grid; grid-template-columns:150px 1fr; gap:12px; align-items:center }
.ref img { width:100%; display:block } .ref b { font-size:12px }
.row { display:grid; grid-template-columns:190px 1.6fr 0.6fr 0.8fr; gap:8px; margin-bottom:8px; align-items:stretch }
.meta { display:flex; flex-direction:column; gap:4px; font-size:12px; padding:6px 2px } .meta b { font-size:12.5px } .meta span { color:var(--mute); font-size:11.5px }
.c { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; display:flex; align-items:center; justify-content:center }
.c.sm { flex-direction:column; gap:8px }
.hd { display:grid; grid-template-columns:190px 1.6fr 0.6fr 0.8fr; gap:8px; font-size:11px; color:var(--mute); margin-bottom:4px }
'''
html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab Comfortaa + Poiret One</title><style>{css}</style></head><body>
<h1>Comfortaa와 Poiret One 섞기</h1><div class="sub">옛 로고는 Poiret One을 굵게 확장해 고친 것으로 보인다. Poiret One을 Comfortaa 크기(x-높이 547)에 맞추고 윤곽을 불려 굵기를 맞춘 뒤, 두 서체를 섞었다. 간격은 지금 값(b–e 100, e–t 108, t–l 122, l–a 112, a–b 96) 그대로.</div>
<div class="ref"><b>옛 로고</b><img src="current-logo.png" alt="옛 로고"></div>
<div class="hd"><span></span><span>큰 크기</span><span>e 확대</span><span>24px · 14px</span></div>{rows}</body></html>'''
open(OUT + "site/blend.html", "w").write(html); print("ok")
