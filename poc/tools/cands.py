import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import os, sys, json, importlib
sys.path.insert(0, os.path.dirname(__file__))
FD = POC + "fonts/comfortaa/"
def build(font, gaps):
    os.environ["WM_FONT"] = FD + font
    import outline; importlib.reload(outline)
    d, w, placed = outline.compose("betlab", gaps)
    return {"d": d, "w": w, "placed": placed}
C = {
  "now": build("Comfortaa-600.ttf", [124,125,126,126,151]),
  "A":   build("Comfortaa-600.ttf", json.loads(sys.argv[1])),
  "B":   build("Comfortaa-600-straight-l.ttf", json.loads(sys.argv[2])),
}
json.dump(C, open(POC + "cands.json","w"))
pad=50; rows=[]; y=0
for k,v in C.items():
    rows.append(f'<g transform="translate(0,{y+881})"><path d="{v["d"]}" fill="#111"/><text x="-40" y="-300" font-size="90" fill="#c2410c">{k}</text></g>'); y+=1000
W=max(v["w"] for v in C.values())
open(POC + "cands.svg","w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 0 {W+120} {y}" width="1300"><rect x="-60" width="{W+120}" height="{y}" fill="#fff"/>{"".join(rows)}</svg>')
print({k: round(v["w"]) for k,v in C.items()})
