import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import os, sys, json, importlib
sys.path.insert(0, os.path.dirname(__file__))
FD = POC + "fonts/comfortaa/"
NOW = [124,125,126,126,151]
CANDS = [
  ("now", "지금 · Comfortaa 600 그대로", "Comfortaa-600.ttf", NOW),
  ("A", "A · 간격만 다듬음", "Comfortaa-600.ttf", [100,108,118,108,132]),
  ("B", "B · 간격 + 곧은 l", "Comfortaa-600-straight-l.ttf", [100,108,122,112,132]),
]
PAIRS = ["b–e","e–t","t–l","l–a","a–b"]
def build(font, gaps):
    os.environ["WM_FONT"] = FD + font
    import outline; importlib.reload(outline)
    d, w, placed = outline.compose("betlab", gaps)
    boxes = []
    for i in range(5):
        (c0,x0),(c1,x1) = placed[i], placed[i+1]
        r = x0 + outline.glyph(c0)[2][2]; l = x1 + outline.glyph(c1)[2][0]
        boxes.append((min(r,l), abs(l-r)))
    lx = dict(placed)["l"]; lb = outline.glyph("l")[2]
    return d, w, boxes, (lx+lb[0], lb[2]-lb[0])
data = []
for key, title, font, gaps in CANDS:
    d, w, boxes, lbox = build(font, gaps)
    data.append(dict(key=key, title=title, d=d, w=w, gaps=gaps, boxes=boxes, lbox=lbox))
W = max(c["w"] for c in data)
def svg(c, fill, marks, h=None):
    pad = 70; vb = f"{-pad} -1010 {W+2*pad} 1210"
    m = ""
    if marks:
        for i,(x,wd) in enumerate(c["boxes"]):
            if c["key"] == "now" or c["gaps"][i] != NOW[i]:
                m += f'<rect x="{x-14}" y="-600" width="{wd+28}" height="640" class="mk"/><text x="{x+wd/2}" y="150" class="mn">{i+1}</text>'
        if c["key"] in ("now","B"):
            x,wd = c["lbox"]
            m += f'<rect x="{x-24}" y="-820" width="{wd+48}" height="850" class="mk"/><text x="{x+wd/2}" y="-845" class="mn">6</text>'
    hh = f' height="{h}"' if h else ''
    return f'<svg viewBox="{vb}"{hh} preserveAspectRatio="xMinYMid meet"><path d="{c["d"]}" fill="{fill}"/><g class="marks">{m}</g></svg>'
cols = ""
for c in data:
    diffs = "" if c["key"]=="now" else "".join(
        f'<li><b>{i+1}</b> {PAIRS[i]} {NOW[i]}→{g} ({(g-NOW[i])/NOW[i]*100:+.0f}%)</li>' for i,g in enumerate(c["gaps"]) if g != NOW[i])
    if c["key"]=="B": diffs += '<li><b>6</b> l 꼬리를 떼고 곧은 막대로</li>'
    if c["key"]=="now": diffs = '<li>글자 사이 잉크 간격(1~5)과 l의 꼬리(6)를 표시</li>'
    cols += f'''<section class="col"><h2>{c["title"]}</h2>
<div class="panel light">{svg(c,"#121316",True)}</div>
<div class="panel dark">{svg(c,"#f3f4f6",False)}</div>
<div class="small light"><span class="lbl">21px</span>{svg(c,"#121316",False,24)}</div>
<div class="small dark"><span class="lbl">21px</span>{svg(c,"#f3f4f6",False,24)}</div>
<ul class="diff">{diffs}</ul><div class="w">전체 폭 {round(c["w"])} ({(c["w"]-data[0]["w"])/data[0]["w"]*100:+.1f}%)</div></section>'''
html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>betlab 로고 다듬기</title>
<style>
:root {{ --bg:#111214; --fg:#ececee; --mute:#9a9ba1; --paper:#ffffff; --tile:#0c0e12; --mark:rgba(194,65,12,.9); }}
* {{ box-sizing:border-box; margin:0; }}
body {{ background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:16px; }}
h1 {{ font-size:15px; font-weight:600; margin-bottom:4px; }} .sub {{ color:var(--mute); font-size:12.5px; margin-bottom:14px; }}
.grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }}
@media (max-width:640px) {{ .grid {{ grid-template-columns:1fr; }} }}
h2 {{ font-size:12.5px; font-weight:600; margin-bottom:6px; }}
.panel {{ border-radius:10px; padding:14px 10px 8px; margin-bottom:6px; }} .panel svg {{ width:100%; display:block; }}
.light {{ background:var(--paper); }} .dark {{ background:var(--tile); }}
.small {{ border-radius:10px; height:48px; display:flex; align-items:center; gap:10px; padding:0 12px; margin-bottom:6px; }}
.small svg {{ height:24px; width:auto; }} .lbl {{ font:10px ui-monospace,monospace; color:#888; }}
.mk {{ fill:none; stroke:var(--mark); stroke-width:9; stroke-dasharray:4 22; stroke-linecap:round; vector-effect:none; }}
.mn {{ fill:var(--mark); font:700 110px -apple-system,sans-serif; text-anchor:middle; }}
.diff {{ list-style:none; padding:4px 2px 0; font-size:12px; color:var(--mute); }} .diff b {{ color:#f59e5b; margin-right:4px; }}
.w {{ font:11px ui-monospace,monospace; color:var(--mute); padding:2px; }}
body.clean .marks {{ display:none; }}
</style></head><body>
<h1>betlab 로고 다듬기 — Comfortaa 600</h1>
<div class="sub">둥근 글자끼리는 좁게, 곧은 획끼리는 넓게 — 눈에 보이는 빈 공간을 고르게 맞췄다. 글자 모양은 A에서 그대로, B에서는 l만 바꿨다. 수치는 글자 크기 1000 기준 잉크 사이 최소 간격. 표시 끄기: 주소 끝에 <code>?clean</code></div>
<div class="grid">{cols}</div>
<script>if (location.search.includes('clean')) document.body.classList.add('clean');</script>
</body></html>'''
open(POC + "poc-spacing.html","w").write(html)
print("ok", [round(c["w"]) for c in data])
