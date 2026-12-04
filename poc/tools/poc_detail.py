import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import json
o = json.load(open(POC + "detail.json"))
W = 3260
def word(v, fill, marks=None, vb=None, cls=""):
    vb = vb or f"-60 -1000 {W+120} 1150"
    m = ""
    for i, (x, y) in enumerate(marks or []):
        m += f'<rect x="{x-70}" y="{-y-70}" width="140" height="140" rx="0" class="mk"/><text x="{x}" y="{-y+ (185 if y < 200 else -95)}" class="mn">{i+1}</text>'
    return f'<svg class="{cls}" viewBox="{vb}"><path d="{v["d"]}" fill="{fill}"/><g class="marks">{m}</g></svg>'
def fav(v, size, box_ratio=0.72):
    x0, y0, x1, y1 = v["bounds"]; h = y1 - y0; S = h / box_ratio; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    vb = f"{cx - S/2} {-cy - S/2} {S} {S}"
    return f'<svg width="{size}" height="{size}" viewBox="{vb}"><rect x="{cx-S/2}" y="{-cy-S/2}" width="{S}" height="{S}" rx="{S*0.22}" fill="#121316"/><path d="{v["d"]}" fill="#f5f4f0"/></svg>'
def favset(v): return "".join(f'<div class="fv">{fav(v, s)}<span>{s}px</span></div>' for s in (64, 32, 16))
B, T, D = o["B"], o["T"], o["D"]
marks = T["marks"]
zoom_b = "-40 -830 860 900"; zoom_ab = "2280 -830 1000 900"
html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>betlab 로고 디테일</title><style>
:root {{ --bg:#111214; --fg:#ececee; --mute:#9a9ba1; --tile:#0c0e12; --mark:rgba(194,65,12,.9); }}
* {{ box-sizing:border-box; margin:0; }}
body {{ background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,'Pretendard',sans-serif; padding:16px; }}
h1 {{ font-size:15px; font-weight:600; }} .sub {{ color:var(--mute); font-size:12.5px; margin:2px 0 14px; }}
h2 {{ font-size:13px; font-weight:600; margin:18px 0 6px; }}
.pair {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
.col h3 {{ font-size:12px; font-weight:600; color:var(--mute); margin-bottom:5px; }}
.panel {{ border-radius:10px; padding:12px; margin-bottom:6px; }} .panel svg {{ width:100%; display:block; }}
.light {{ background:#fff; }} .dark {{ background:var(--tile); }}
.zooms {{ display:grid; grid-template-columns:0.86fr 1fr; gap:6px; }}
.small {{ height:48px; display:flex; align-items:center; padding:0 12px; border-radius:10px; }} .small svg {{ height:24px; width:auto; }}
.favs {{ display:flex; align-items:flex-end; gap:18px; padding:14px; background:#f5f4f0; border-radius:10px; }}
.fv {{ display:grid; justify-items:center; gap:4px; font:10px ui-monospace,monospace; color:#777; }}
.mk {{ fill:none; stroke:var(--mark); stroke-width:10; stroke-dasharray:3 24; stroke-linecap:round; }}
.mn {{ fill:var(--mark); font:700 120px -apple-system,sans-serif; text-anchor:middle; }}
.frame {{ outline:2px dotted var(--mark); outline-offset:4px; position:relative; }}
.tag {{ position:absolute; right:8px; top:6px; font:700 12px -apple-system,sans-serif; color:#f59e5b; }}
.diff {{ list-style:none; font-size:12px; color:var(--mute); padding:2px; }} .diff b {{ color:#f59e5b; margin-right:4px; }}
body.clean .marks {{ display:none; }} body.clean .frame {{ outline:none; }} body.clean .tag {{ display:none; }}
</style></head><body>
<h1>betlab 로고 디테일 — B(간격 + 곧은 l) 위에 얹기</h1>
<div class="sub">왼쪽이 지금(B), 오른쪽이 후보. 점선 번호가 바뀐 자리. 표시 끄기: 주소 끝에 <code>?clean</code></div>

<h2>① 어두운 바탕용 판 — 흰 글자가 번져 보이는 만큼 가늘게</h2>
<div class="pair">
 <div class="col"><h3>지금 · 600</h3><div class="panel dark">{word(B, "#f3f4f6")}</div><div class="small dark">{word(B, "#f3f4f6")}</div></div>
 <div class="col"><h3>후보 · 570</h3><div class="panel dark frame"><span class="tag">1 · 화면 전체</span>{word(D, "#f3f4f6")}</div><div class="small dark">{word(D, "#f3f4f6")}</div></div>
</div>
<ul class="diff"><li><b>1</b> 굵기 600 → 570 (세로획 92 → 90, 글자 크기 1000 기준). 흰 바탕 판은 600 그대로</li></ul>

<h2>② 파비콘 b — 작은 사각형을 채우게</h2>
<div class="pair">
 <div class="col"><h3>지금 · 600, 원래 b</h3><div class="favs">{favset(o["fav_now"])}</div></div>
 <div class="col"><h3>후보 · 700, 세로획 짧게</h3><div class="favs frame"><span class="tag">2·3</span>{favset(o["fav_new"])}</div></div>
</div>
<ul class="diff"><li><b>2</b> 세로획 높이 781 → 690 (동그라미 대비 1.42 → 1.25배) · <b>3</b> 굵기 600 → 700 · 사각형 안 b 높이를 72%로 맞춤(지금 판도 같은 비율)</li></ul>
<script>if (location.search.includes('clean')) document.body.classList.add('clean');</script>
</body></html>'''
open(POC + "poc-detail.html","w").write(html)
