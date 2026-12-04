import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import detail
import importlib.util as _u
_spec = _u.spec_from_file_location('r2h', os.path.join(os.path.dirname(__file__), 'r2_helpers.py')); _m = _u.module_from_spec(_spec); _spec.loader.exec_module(_m)
CSS, page, svg2 = _m.CSS, _m.page, _m.svg
OUT = POC + ""
BASE = [100, 108, 122, 112]
cache = {}
def word(w, ab=108, tr=0):
    k = (w, ab, tr)
    if k not in cache: cache[k] = detail.compose2(w=w, gaps=tuple(g + tr for g in BASE + [ab]))
    return cache[k]
def svg(v, fill, h=None, vb=None):
    return svg2(v, fill, h=h, vb=vb)
def cols(n): return f'style="grid-template-columns:repeat({n},minmax(0,1fr))"'
def head(labels, now):
    return "".join(f'<div class="ch {"now" if l==now else ""}">{"지금 · " if l==now else ""}{l}</div>' for l in labels)
# ① 굵기
LW = [600, 660, 680, 700]; DW = [570, 630, 650, 670]
b = f'<h2>① 굵기 — 흰 바탕 / 어두운 바탕(30 낮게)</h2><div class="g" {cols(4)}>' + head([f"{l} / {d}" for l, d in zip(LW, DW)], "600 / 570")
for lab, fn in [("큰 로고 · 흰", lambda l, d: f'<div class="c l">{svg(word(l), "#121316")}</div>'),
                ("큰 로고 · 어두운", lambda l, d: f'<div class="c d">{svg(word(d), "#f3f4f6")}</div>'),
                ("머리말 24px · 흰", lambda l, d: f'<div class="c s l">{svg(word(l), "#121316", h=27.6)}</div>'),
                ("머리말 24px · 어두운", lambda l, d: f'<div class="c s d">{svg(word(d), "#f3f4f6", h=27.6)}</div>'),
                ("작은 로고 14px · 흰", lambda l, d: f'<div class="c s l">{svg(word(l), "#121316", h=16.1)}</div>')]:
    b += f'<div class="rl">{lab}</div>' + "".join(fn(l, d) for l, d in zip(LW, DW))
b += '</div>'
# ② a–b at 700
AB = [132, 120, 108, 96]
b += f'<h2>② a–b 간격 — 700에서 다시</h2><div class="g" {cols(4)}>' + head([f"a–b {x}" for x in AB], "a–b 132")
for lab, fn in [("큰 로고 · 흰", lambda x: f'<div class="c l">{svg(word(700, x), "#121316")}</div>'),
                ("lab 확대", lambda x: f'<div class="c l">{svg(word(700, x), "#121316", vb=f"{word(700, x)[chr(120)+chr(115)][3]+20} -880 1520 960")}</div>'),
                ("머리말 24px · 흰", lambda x: f'<div class="c s l">{svg(word(700, x), "#121316", h=27.6)}</div>'),
                ("작은 로고 14px · 흰", lambda x: f'<div class="c s l">{svg(word(700, x), "#121316", h=16.1)}</div>')]:
    b += f'<div class="rl">{lab}</div>' + "".join(fn(x) for x in AB)
b += '</div>'
# ③ 작은 크기 간격 at 700
TR = [0, 20, 40]
b += f'<h2>③ 작은 크기 전용 간격 — 700, a–b 108 기준</h2><div class="g" {cols(3)}>' + head([f"+{t}" for t in TR], "+0")
for lab, h, w, bg, fill in [("작은 로고 14px · 흰", 16.1, 700, "l", "#121316"), ("작은 로고 14px · 어두운", 16.1, 670, "d", "#f3f4f6"), ("아주 작게 11px · 흰", 12.65, 700, "l", "#121316")]:
    b += f'<div class="rl">{lab}</div>' + "".join(f'<div class="c s {bg}">{svg(word(w, 108, t), fill, h=h)}</div>' for t in TR)
b += '</div>'
# ④ 파비콘
F = detail.fav_concepts(700)
def fav(v, size, shape="sq", ratio=0.66):
    x0, y0, x1, y1 = v["bounds"]; S = max(y1 - y0, (x1 - x0) * 1.0) / ratio; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    bg = f'<rect x="{cx-S/2}" y="{-cy-S/2}" width="{S}" height="{S}" rx="{S*0.22}" fill="#121316"/>' if shape == "sq" else f'<circle cx="{cx}" cy="{-cy}" r="{S/2}" fill="#121316"/>'
    return f'<svg width="{size}" height="{size}" viewBox="{cx-S/2} {-cy-S/2} {S} {S}">{bg}<path d="{v["d"]}" fill="#f5f4f0"/></svg>'
FC = [("F1 원래 b", F["b"], "sq", 0.70), ("F2 원형 배경 b", F["b"], "ci", 0.62), ("F3 ab 합자", F["ab"], "sq", 0.70),
      ("F4 b + 점", F["bdot"], "sq", 0.70), ("F5 꽉 찬 b", F["solid"], "sq", 0.70)]
b += f'<h2>④ 파비콘 새로 — 세로획을 자르지 않는 다섯 가지 (700)</h2><div class="g" {cols(5)}>' + "".join(f'<div class="ch">{n}</div>' for n, *_ in FC)
b += "".join(f'<div class="c favs" style="flex-direction:column;align-items:center;gap:8px">{fav(v,64,s,r)}<div style="display:flex;gap:10px;align-items:flex-end">{fav(v,32,s,r)}{fav(v,16,s,r)}</div></div>' for n, v, s, r in FC)
b += '</div>'
open(OUT + "site/round3.html", "w").write(page("betlab 3차 — 굵기를 올리고 다시 보기", "① 굵기를 100쯤 올린 후보(어두운 바탕은 30 낮게). ② ③ 같은 굵기 700에서 간격을 다시 본다(수치는 글자 크기 1000 기준). ④ 파비콘은 세로획을 자르지 않는 새 후보 다섯.", b))
print("ok")
