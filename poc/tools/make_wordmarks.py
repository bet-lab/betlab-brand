"""다른 PoC가 쓰는 워드마크 윤곽(JSON)을 만든다: 굵기 700(a–b 108), 800(a–b 96), 800 + 고친 e."""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import POC
import detail
GAPS = (100, 108, 122, 112)
json.dump({"108": detail.compose2(w=700, gaps=GAPS + (108,))}, open(POC + "w700.json", "w"))
json.dump({"96": detail.compose2(w=800, gaps=GAPS + (96,))}, open(POC + "w800.json", "w"))
json.dump({"wm": detail.compose2(w=800, gaps=GAPS + (96,), e_mode="geo2")}, open(POC + "w800e.json", "w"))
print("ok")
