import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
import detail
OUT = POC + ""
W = 800; A2 = -38
o = detail.glyph_path(W, "o"); cx = (o.bounds[0] + o.bounds[2]) / 2; cy = (o.bounds[1] + o.bounds[3]) / 2; Ro = (o.bounds[2] - o.bounds[0]) / 2
th = (lambda r: r[0][1] - r[0][0])(detail.row(o, int(cy))); Ri = Ro - th
r1, r2 = detail.ray_edges(o, cx, cy, A2)[-1]
old = detail.glyph_svg(detail.e_geo(W)); new = detail.glyph_svg(detail.e_geo2(W)); orig = detail.glyph_svg(detail.glyph_path(W, "e"))
t = math.radians(A2)
def pt(r): return (cx + r * math.cos(t), -(cy + r * math.sin(t)))
old_c = pt((Ro + Ri) / 2); new_c = pt((r1 + r2) / 2)
MK = "rgba(194,65,12,.9)"; BL = "rgba(37,99,235,.9)"
def zoom(e, cap_c, cap_r, note):
    x, y = cap_c
    ring_marks = f'<circle cx="{pt(r1)[0]:.1f}" cy="{pt(r1)[1]:.1f}" r="5" fill="{BL}"/><circle cx="{pt(r2)[0]:.1f}" cy="{pt(r2)[1]:.1f}" r="5" fill="{BL}"/>'
    ray = f'<line x1="{pt(150)[0]:.1f}" y1="{pt(150)[1]:.1f}" x2="{pt(310)[0]:.1f}" y2="{pt(310)[1]:.1f}" stroke="{BL}" stroke-width="3" stroke-dasharray="6 8"/>'
    cap = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{cap_r+5:.1f}" fill="none" stroke="{MK}" stroke-width="5" stroke-dasharray="2 12" stroke-linecap="round"/>'
    return f'<svg viewBox="{x-150:.0f} {y-150:.0f} 300 300" style="width:100%;display:block;background:#fff"><path d="{e["d"]}" fill="#17181b" opacity=".92"/>{ray}{ring_marks}{cap}</svg><div class="note">{note}</div>'
def full(e):
    return f'<svg viewBox="0 -620 680 700" style="width:100%;display:block"><path d="{e["d"]}" fill="#17181b"/></svg>'
V = {k: detail.compose2(w=W, gaps=(100, 108, 122, 112, 96), e_mode=m) for k, m in (("old", "geo"),)}
V["new"] = detail.compose2(w=W, gaps=(100, 108, 122, 112, 96), e_mode="geo2")
V["orig"] = detail.compose2(w=W, gaps=(100, 108, 122, 112, 96))
def word(v, h=None):
    hh = f"height:{h}px;width:auto" if h else "width:100%"
    return f'<svg viewBox="-40 -1000 3480 1150" style="{hh};display:block"><path d="{v["d"]}" fill="#17181b"/></svg>'
css = open(OUT + "site/compare.html").read().split("<style>")[1].split("</style>")[0] + ".note{font-size:11.5px;color:#6f7177;margin-top:6px;text-align:left} .c.v{flex-direction:column;align-items:stretch}"
g2 = 'style="grid-template-columns:repeat(2,minmax(0,1fr))"'; g3 = 'style="grid-template-columns:repeat(3,minmax(0,1fr))"'
b = f'<h2>① e 끝 확대 — 파란 점: 그 자리 고리의 안·바깥 가장자리 / 주황 점선: 끝 마감 원</h2><div class="g" {g2}><div class="ch">지금 B</div><div class="ch">고친 B</div>'
b += f'<div class="c v">{zoom(old, old_c, th/2, f"마감 원 지름 {th:.0f}(고리의 가장 굵은 옆 획에서 잰 값), 중심이 실제 획 가운데보다 {(r1+r2)/2-(Ro+Ri)/2:.0f} 안쪽 → 안쪽 빈 곳으로 {r1-((Ro+Ri)/2-th/2):.0f} 튀어나옴")}</div>'
b += f'<div class="c v">{zoom(new, new_c, (r2-r1)/2, f"마감 원 지름 {r2-r1:.0f}(그 자리 고리 굵기), 중심을 획 가운데에 맞춤 → 가장자리가 고리와 이어짐")}</div></div>'
b += f'<h2>② e 전체</h2><div class="g" {g3}><div class="ch">원본 e(좁음)</div><div class="ch">지금 B</div><div class="ch">고친 B</div>' + "".join(f'<div class="c">{full(e)}</div>' for e in (orig, old, new)) + '</div>'
b += f'<h2>③ 워드마크</h2><div class="g" {g3}><div class="ch">원본 e</div><div class="ch">지금 B</div><div class="ch">고친 B</div>'
for lab, h in (("큰 크기", None), ("머리말 24px", 27.6), ("작은 로고 14px", 16.1)):
    b += f'<div class="rl">{lab}</div>' + "".join(f'<div class="c{" s" if h else ""}">{word(V[k], h)}</div>' for k in ("orig", "old", "new"))
b += '</div>'
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab e 끝</title><style>{css}</style></head><body><h1>e 끝이 두꺼워진 까닭과 고친 판</h1><div class="sub">굵기 800. Comfortaa의 o는 살짝 네모진 원이라, 오른쪽 아래(끝 자리)에서 바깥 반지름이 옆보다 6 크고 획은 2 가늘다. 끝 마감 원을 완전한 원 기준으로 놓아 안쪽으로 밀려 있었다.</div>{b}</body></html>'
open(OUT + "site/terminal.html", "w").write(html)
print("old cap d", th, "center r", (Ro+Ri)/2, "| local", r1, r2, r2-r1, (r1+r2)/2)
