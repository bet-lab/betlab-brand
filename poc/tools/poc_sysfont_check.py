"""굵기(S) × 크기 검증. 큰 크기에서 속공간이 막히는지, 작은 크기에서 흰 공간이 1px 아래로 떨어지는지."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sysfont as F, systematic as SY
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image, ImageDraw
from paths import POC
OUT = POC
INK = "#17181b"
def u_of(S, opsz=None):
    W = F.word(S, opsz); return unary_union([g for _, g, _, _ in W])
def svg(u, h=None):
    x0, y0, x1, y1 = u.bounds; st = f"height:{h}px;width:auto" if h else "width:100%"
    return f'<svg viewBox="{x0-10:.0f} -6 {x1-x0+20:.0f} 377" style="{st};display:block;color:{INK}"><path d="{SY.svg_d(u)}" fill="currentColor" fill-rule="evenodd"/></svg>'
def pixels(u, h, name, zoom=8):
    """h px 높이로 실제 화면처럼 안티에일리어싱해 그린 뒤, 픽셀이 보이게 nearest로 키운다."""
    x0, y0, x1, y1 = u.bounds; ss = 8; sc = h / 365 * ss
    W = int((x1 - x0 + 20) * sc) + 2; H = int(365 * sc) + 2
    im = Image.new("L", (W, H), 255); dr = ImageDraw.Draw(im)
    g = affinity.affine_transform(u, [sc, 0, 0, sc, -(x0 - 10) * sc, 0])
    for poly in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
        dr.polygon(list(poly.exterior.coords), fill=23)
        for hole in poly.interiors: dr.polygon(list(hole.coords), fill=255)
    small = im.resize((max(1, W // ss), max(1, H // ss)), Image.BOX)
    big = small.resize((small.width * zoom, small.height * zoom), Image.NEAREST)
    big.save(OUT + "site/" + name); return name
LIMIT = 0.45
def verdict(S, h, opsz=None):
    f = F.features(S, opsz); issues = []
    for k in ("e 위 속공간", "e 아래 속공간", "t 가로획 아래"):
        if f[k] < LIMIT * S: issues.append(f"{k} 막힘({f[k]:.0f})")
    if h:
        for k, v in f.items():
            if v * h / 365 < 1.0: issues.append(f"{k} {v*h/365:.1f}px")
    return issues
SS = [32, 40, 48, 56, 64, 72, 80, 88]; HS = [120, 48, 24, 16, 12]
head = '<div></div>' + "".join(f'<div class="ch">{"큰 크기" if h == 120 else f"{h}px"}</div>' for h in HS)
grid = ""
for S in SS:
    u = u_of(S); cells = ""
    for h in HS:
        iss = verdict(S, None if h == 120 else h)
        bad = bool(iss); cls = "c bad" if bad else "c"
        note = "<div class='nt'>" + "<br>".join(iss[:2]) + "</div>" if bad else "<div class='nt ok'>문제 없음</div>"
        cells += f'<div class="{cls}">{svg(u, None if h == 120 else h)}{note}</div>'
    grid += f'<div class="rl">S {S}{" · 옛 로고 굵기" if S == 64 else ""}</div>' + cells
sec1 = f'<h2>① 굵기 × 크기</h2><div class="sub">점선 칸이 문제가 생기는 칸. 큰 크기에서는 e 속공간·t 가로획 아래 흰 공간이 획의 {LIMIT:.2f}배보다 작으면 막혀 보인다고 판정했다. 작은 크기에서는 흰 공간이 1px보다 작으면 화면에서 사라진다.</div><div class="grid">{head}{grid}</div>'
# ② 작은 크기 판
rows = ""
for h in (24, 16, 12):
    base = pixels(u_of(64), h, f"px-base-{h}.png"); op = pixels(u_of(64, h), h, f"px-opsz-{h}.png")
    fb, fo = F.features(64)["e 틈"] * h / 365, F.features(64, h)["e 틈"] * h / 365
    rows += f'<div class="rl">{h}px 높이 · 픽셀 8배 확대</div><div class="c"><img src="{base}" class="px"><div class="nt">e 틈 {fb:.1f}px</div></div><div class="c frame"><span class="tag">1 · e 틈</span><img src="{op}" class="px"><div class="nt ok">e 틈 {fo:.1f}px</div></div>'
sec2 = f'<h2>② 작은 크기 판 — e 틈만 넓힘(S 64)</h2><div class="sub">e의 오른쪽 틈은 18이라 24px 높이 아래에서는 1px보다 좁아져 e가 o처럼 닫혀 보인다. 작은 크기 판은 틈을 화면에서 1.3px 이상으로 넓힌다(다른 곳은 그대로). 서체에서는 크기 축(opsz)이나 작은 크기용 판으로 둔다. 왼쪽 지금, 오른쪽 작은 크기 판.</div><div class="g2">{rows}</div>'
css = '''
:root { --bg:#f4f4f1; --card:#fff; --ink:#17181b; --mute:#6f7177; --line:#e4e4e0; --mark:rgba(194,65,12,.9); }
* { box-sizing:border-box; margin:0; } body { background:var(--bg); color:var(--ink); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:18px; }
h1 { font-size:16px; font-weight:650; } h2 { font-size:13.5px; font-weight:650; margin:20px 0 6px; } .sub { color:var(--mute); font-size:12.5px; margin:2px 0 10px; }
.grid { display:grid; grid-template-columns:110px 2.4fr 1.4fr 1fr 1fr 1fr; gap:6px; align-items:stretch }
.g2 { display:grid; grid-template-columns:1fr 1fr; gap:8px } .g2 .rl { grid-column:1/-1 }
.rl { font-size:12px; font-weight:650; display:flex; align-items:center } .g2 .rl { font-weight:500; color:var(--mute); margin-top:6px }
.ch { font-size:11px; color:var(--mute) }
.c { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:8px; display:flex; flex-direction:column; justify-content:center; align-items:center; gap:4px; position:relative }
.c.bad { outline:2px dotted var(--mark); outline-offset:3px } .frame { outline:2px dotted var(--mark); outline-offset:3px }
.tag { position:absolute; top:4px; right:8px; font:700 11px -apple-system,sans-serif; color:#c2410c }
.nt { font-size:10.5px; color:#c2410c; text-align:center; line-height:1.3 } .nt.ok { color:var(--mute) }
img.px { image-rendering:pixelated; max-width:100%; display:block }
'''
html = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>betlab 시스템 서체 검증</title><style>{css}</style></head><body><h1>시스템 서체 v2 — 굵기와 크기 검증</h1><div class="sub">모든 세부를 획 굵기 S의 비율로 두었다: e 가로줄 0.875S, e 틈 0.28S, e 위아래 0.92S, l 1.05S(간격 안으로), 모서리 반지름 0.2S, t 가로획 1.0S. 높이·반지름·간격은 그대로. 밝은 바탕.</div>{sec1}{sec2}</body></html>'
open(OUT + "site/sysfont-check.html", "w").write(html); print("ok")
