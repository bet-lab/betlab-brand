import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import POC
import numpy as np, systematic as SY
from shapely.ops import unary_union
from PIL import Image
OUT = POC
orig = np.load(OUT + "logo_ink.npy"); INK = "#17181b"; MK = "rgba(194,65,12,.9)"
def build(p=None):
    W = SY.word(p); u = unary_union([g for _, g, _, _ in W]); return W, u
def iou(W, ch_idx=None):
    rec = SY.raster([g for _, g, _, _ in W])
    if ch_idx is None: o, r = orig[:, 540:], rec[:, 540:]
    else:
        _, _, x, w = W[ch_idx]; x0, x1 = int(x) - 6, int(x + w) + 6; o, r = orig[:, x0:x1], rec[:, x0:x1]
    return float((o & r).sum() / (o | r).sum()) * 100
def svg(u, vb=None, h=None, marks="", extra=""):
    x0, y0, x1, y1 = u.bounds if vb is None else vb
    st = f"height:{h}px;width:auto" if h else "width:100%"
    yv, hv = (-48, 440) if marks else (-12, 389)
    return f'<svg viewBox="{x0-20:.0f} {yv} {x1-x0+40:.0f} {hv}" style="{st};display:block;color:{INK}"><path d="{SY.svg_d(u)}" fill="currentColor" fill-rule="evenodd"/>{extra}{marks}</svg>'
def mk(x0, y0, x1, y1, n): return f'<g><rect x="{x0-6}" y="{y0-6}" width="{x1-x0+12}" height="{y1-y0+12}" fill="none" stroke="{MK}" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/><text x="{x0-4}" y="{y0-14}" font-size="34" font-weight="700" fill="{MK}" font-family="-apple-system,sans-serif">{n}</text></g>'
# ---- ① 둥근 획 끝
CORN = [(0, "지금 · 각진 끝", {}), (12, "살짝 둥글게 · 반지름 12", {}), (24, "둥글게 · 반지름 24", {}), (31, "반원 끝 · 반지름 31 + e 가로줄 64", {"bar": (-29, 35)})]
sec1 = '<h2>① 둥근 획 끝 — 규칙 하나 더: 모든 볼록한 모서리·획 끝을 반지름 c로</h2><div class="sub">획 굵기 64의 반은 32라서 c가 32에 가까울수록 획 끝이 반원이 된다. 옛 로고의 e 가로줄은 56으로 획보다 가늘어서, 반지름이 28을 넘으면 가로줄이 깎인다. 그래서 반원 끝 판(오른쪽)은 가로줄도 64로 맞췄다. 안쪽으로 오목한 모서리(줄기와 고리가 만나는 곳)는 그대로 둔다.</div><div class="g4">'
for c, lab, extra in CORN:
    W, u = build(dict({"corner": c}, **extra)); fr = "" if c == 0 else ' frame'
    tag = "" if c == 0 else '<span class="tag">1 · 화면 전체</span>'
    sec1 += f'<div class="col"><div class="ch">{lab}</div><div class="c{fr}">{tag}{svg(u)}</div><div class="c">{svg(u, vb=(W[1][2]-10, 0, W[3][2]+W[3][3]+10, 365))}</div><div class="c sm">{svg(u, h=27.6)}{svg(u, h=16.1)}</div></div>'
sec1 += '</div><ul class="diff"><li><b>1</b> 모든 획 끝과 바깥 모서리(b 줄기 위, t 오른쪽 끝, l 위아래, e 가로줄 끝·아래 획 끝, b·a 물방울의 각진 모서리)가 반지름 c만큼 둥글어짐. 글자 크기·간격은 그대로. 오른쪽 판만 e 가로줄 56 → 64</li></ul>'
# ---- ② 미세 차이 셋
base_W, base_u = build(); base_all = iou(base_W)
def crop_orig(x0, x1):
    im = Image.open(OUT + "site/current-logo.png").crop((int(x0) - 20, 0, int(x1) + 20, 365)); fn = f"orig-{int(x0)}.png"; im.save(OUT + "site/" + fn); return fn
DIFFS = [
  ("D1", "e 위아래 획을 가늘게", {"e_tb": 59}, 1, "e의 위·아래 획 64 → 59(옆 획은 64 그대로). 속공간이 위아래로 5씩 커짐",
   lambda W: mk(W[1][2] + 60, 91, W[1][2] + 214, 150, 1) + mk(W[1][2] + 60, 306, W[1][2] + 214, 365, 2)),
  ("D2", "l을 조금 굵게", {"lw": 67}, 3, "l 폭 64 → 67(양옆으로 1.5씩, l 앞뒤 간격이 26 → 24.5). 다른 글자는 그대로",
   lambda W: mk(W[3][2] - 1.5, 0, W[3][2] + 65.5, 365, 1)),
  ("D3", "a 획을 조금 굵게", {"a_S": 66}, 4, "a의 고리·줄기 64 → 66(안쪽으로 2). 속공간이 2씩 작아짐",
   lambda W: mk(W[4][2], 91, W[4][2] + 274, 365, 1)),
]
sec2 = f'<h2>② 옛 로고의 미세한 차이 셋 — 하나씩 넣어 보기</h2><div class="sub">왼쪽 지금(규칙 그대로) · 가운데 차이 넣음 · 오른쪽 옛 로고. 점선 번호가 달라지는 곳. 아래 \'달라진 곳만\'은 두 판의 차이 면적만 검게 칠한 것(크게 키워야 보일 만큼 작다).</div>'
for code, title, prm, gi, desc, marks in DIFFS:
    W2, u2 = build(prm)
    x0 = base_W[gi][2]; x1 = x0 + base_W[gi][3]
    pad = 90 if code == "D2" else 10
    vb = (x0 - pad, 0, x1 + pad, 365)
    diff = base_u.symmetric_difference(u2).intersection(__import__("shapely.geometry", fromlist=["box"]).box(x0 - pad - 10, -20, x1 + pad + 10, 400))
    ib, iv = iou(base_W, gi), iou(W2, gi)
    of = crop_orig(x0 - pad + 10, x1 + pad - 10)
    sec2 += f'''<div class="drow"><div class="dh"><b>{code}</b> {title}<span>{desc}</span><span>옛 로고와 겹침: {ib:.1f}% → <b>{iv:.1f}%</b> (전체 {base_all:.1f}% → {iou(W2):.1f}%)</span></div>
<div class="g3"><div><div class="ch">지금</div><div class="c">{svg(base_u, vb=vb, marks=marks(base_W))}</div></div>
<div><div class="ch">{code} 넣음</div><div class="c">{svg(u2, vb=vb, marks=marks(W2))}</div></div>
<div><div class="ch">옛 로고</div><div class="c"><img src="{of}" alt="옛 로고 {title}"></div></div></div>
<div class="g3b"><div class="c"><div class="ch2">달라진 곳만</div>{svg(diff, vb=vb) if not diff.is_empty else ""}</div><div class="c sm"><div class="ch2">지금 · 24px · 14px</div>{svg(base_u, h=27.6)}{svg(base_u, h=16.1)}</div><div class="c sm"><div class="ch2">{code} · 24px · 14px</div>{svg(u2, h=27.6)}{svg(u2, h=16.1)}</div></div></div>'''
Wall, uall = build({"e_tb": 59, "lw": 67, "a_S": 66})
sec2 += f'<div class="drow"><div class="dh"><b>셋 모두</b><span>옛 로고와 겹침: 전체 {base_all:.1f}% → <b>{iou(Wall):.1f}%</b></span></div><div class="g2"><div><div class="ch">지금</div><div class="c">{svg(base_u)}</div></div><div><div class="ch">셋 모두 넣음</div><div class="c">{svg(uall)}</div></div></div></div>'
css = '''
:root { --bg:#f4f4f1; --card:#fff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; --mark:rgba(194,65,12,.9); }
* { box-sizing:border-box; margin:0; } body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } h2 { font-size:13.5px; font-weight:650; margin:20px 0 6px; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 10px; }
.g4 { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px } .g3 { display:grid; grid-template-columns:1fr 1fr 1fr; gap:10px } .g3b { display:grid; grid-template-columns:1fr 1fr 1fr; gap:10px; margin-top:8px; align-items:stretch } .g3b .c { justify-content:flex-start } .g3b svg { max-height:150px; width:auto !important; margin:0 auto } .g2 { display:grid; grid-template-columns:1fr 1fr; gap:10px }
.col { display:grid; gap:8px; align-content:start } .ch { font-size:12px; font-weight:650; margin-bottom:5px } .ch2 { font-size:11px; color:var(--mute); margin-bottom:6px; align-self:flex-start }
.c { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px; position:relative; display:flex; flex-direction:column; justify-content:center }
.c img { width:100%; display:block } .c.sm { gap:8px; align-items:center }
.frame { outline:2px dotted var(--mark); outline-offset:4px } .tag { position:absolute; top:6px; right:10px; font:700 11px -apple-system,sans-serif; color:#c2410c }
.drow { background:#ecebe6; border-radius:12px; padding:12px; margin-bottom:12px } .dh { font-size:12.5px; margin-bottom:8px; display:flex; flex-wrap:wrap; gap:4px 14px; align-items:baseline } .dh span { color:var(--mute); font-size:12px } .dh span b { color:var(--ink) }
ul.diff { font-size:12px; color:var(--mute); padding-left:18px; margin-top:8px } ul.diff b { color:#c2410c }
'''
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 시스템 서체 2</title><style>{css}</style></head><body><h1>시스템 서체 — 둥근 획 끝, 옛 로고의 미세한 차이</h1><div class="sub">밝은 바탕. 숫자는 옛 로고 그림의 픽셀 기준(높이 365).</div>{sec1}{sec2}</body></html>'
open(OUT + "site/systematic2.html", "w").write(html); print("ok")
