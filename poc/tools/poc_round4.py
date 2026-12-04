import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import sys, os, json, importlib.util as u
sys.path.insert(0, os.path.dirname(__file__))
import detail
s = u.spec_from_file_location('r2h', os.path.join(os.path.dirname(__file__), 'r2_helpers.py')); m = u.module_from_spec(s); s.loader.exec_module(m)
CSS, page, svg = m.CSS, m.page, m.svg
OUT = POC + ""
BASE = [100, 108, 122, 112]
def word(w, ab): return detail.compose2(w=w, gaps=tuple(BASE + [ab]))
AB = [120, 108, 96]
WS = {ab: word(700, ab) for ab in AB}
json.dump({str(k): v for k, v in WS.items()}, open(OUT + "w700.json", "w"))
g = 'style="grid-template-columns:repeat(3,minmax(0,1fr))"'
b = f'<h2>① 흐리게 보기 — 글자를 뭉개면 빈 공간의 고르기만 남는다</h2><div class="g" {g}>' + "".join(f'<div class="ch">a–b {ab}</div>' for ab in AB)
b += '<div class="rl">선명하게</div>' + "".join(f'<div class="c l">{svg(WS[ab], "#121316")}</div>' for ab in AB)
b += '<div class="rl">흐리게 — 밝은 띠가 보이면 그 자리가 넓고, 진하게 뭉치면 좁다</div>' + "".join(f'<div class="c l blur">{svg(WS[ab], "#121316")}</div>' for ab in AB)
b += '<div class="rl">더 흐리게</div>' + "".join(f'<div class="c l blur2">{svg(WS[ab], "#121316")}</div>' for ab in AB)
b += '<div class="rl">lab만 크게 · 흐리게</div>' + "".join(f'<div class="c l blur">{svg(WS[ab], "#121316", vb=f"{WS[ab][chr(120)+chr(115)][3]+20} -880 1520 960")}</div>' for ab in AB)
b += '</div>'
css = CSS + '.blur svg{filter:blur(5px)} .blur2 svg{filter:blur(9px)}'
html = page("betlab a–b 간격 — 판단 기준", "굵기 700. 다른 간격은 그대로이고 a–b만 다르다. 흐리게 보면 글자 모양은 사라지고 글자 사이 흰 공간의 양만 회색 농도로 남는다. 고른 간격은 회색 띠가 고르게 이어지고, 넓은 자리는 밝은 틈으로, 좁은 자리는 진한 덩어리로 보인다.", b).replace(CSS, css)
open(OUT + "site/ab-criteria.html", "w").write(html)
print("ok")
