# betlab 워드마크 시스템 서체 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 옛 로고를 규칙으로 다시 지은 `betlab` 워드마크를 굵기(wght)·크기(opsz) 축을 가진 가변 서체와, 굵기·색을 바꿔 SVG·PNG로 내보내는 편집 페이지로 만든다.

**Architecture:** PoC 생성기(`poc/tools/systematic.py`·`sysfont.py`, shapely 다각형)를 **기준 판(oracle)** 으로 옮겨 두고, 서체용 윤곽은 글자마다 점 구조가 고정된 베지어 윤곽으로 새로 짓는다. 고정 구조라 마스터끼리 보간이 되고, 기준 판과 래스터로 겹쳐 맞는지 시험한다. 마스터를 UFO로 써서 fontmake로 가변 서체를 빌드하고, 편집 페이지는 그 WOFF2를 harfbuzzjs로 읽어 윤곽을 내보낸다.

**Tech Stack:** Python 3.12+, uv, shapely, numpy, pillow, fontTools, ufoLib2, fontmake, pytest, Playwright(Python, chromium·webkit), harfbuzzjs(브라우저, 버전 고정), GitHub Actions(ubuntu-latest), GitHub Pages.

**Spec:** `docs/superpowers/specs/2026-12-04-betlab-brand-design.md`

## 진행 상황 (2026-12-04 18:45 KST)

- Task 1–7과 5b를 마치고 PR #1로 main에 머지했다(18:43). PR 검사는 초록이었고 산출물에 WOFF2·TTF·SVG·PNG가 들어 있었다. Pages를 켰다(워크플로 게시).
- 계획과 달라진 점: 마스터 16개(wght 320·480·640·800 × opsz 16·16/0.73·24/0.73·33), harfbuzzjs 1.6.4를 `site/vendor/`에 둠(CDN 없음), 내보내기는 TTF를 읽음(harfbuzzjs가 WOFF2를 못 읽음), Pages 게시는 같은 실행에서 시험을 통과한 산출물만 올리고 늦은 차례면 main 최신으로 다시 돌린다(`scripts/pages_gate.sh`).
- 소유자 결정: 기본 굵기 S 54(로고 파일·편집기 기본값·정적 판 `betlabWordmarkDraft-S54`).
- 이어 갈 곳 — 이슈 #2
  1. main 첫 실행의 Pages 게시가 성공했는지 확인한다(19:00 인터넷 차단 전에 끝나지 않았을 수 있다).
  2. 편집 페이지 소유자 요청: 굵기 상한 S 70, 자간 등 조절 옵션, 모서리를 날카롭게 자르는 옵션(서체에 모서리 축 또는 경로 데이터로 그리기).
     - 모서리: 서체에 모서리 축 `CRNR`(0 날카로움 ~ 100 둥긂, 기본 100)을 더하고 마스터를 32개(각 위치에 CRNR 0·100)로 늘렸다. 편집 페이지에 "모서리" 조절(0~100, 주소 인자 `cr`)이 있다. 로고 파일은 CRNR 100(둥근 모서리) 그대로이고, 경로 데이터 JSON에는 이제 모서리 상태(CRNR 0·50)가 있다.
     - 가로획 대비·e 가로줄 높이: 서체에 `CNTR`(60~100, 기본 100)과 `EBAR`(0~6, 기본 0) 축을 더했다. 마스터 48곳마다 e·t만 담은 희소 소스(CNTR 60·80·90·100 × EBAR 0·3·6)를 두어 소스는 576개다. 편집 페이지 조절은 아직 없다.
       2026-12-05 소유자 결정: 대비 축 `CNTR`을 뺐다. `EBAR`은 −10~16, 기본 4(로고 파일·S54 정적 판·경로 데이터 기본도 4)로 넓혔다. e만 담은 희소 소스를 굵기 S 32·40·48·56·64·72·80 × EBAR −10·−6·−2·4·10·16 격자로 두어 소스는 1008개에서 504개, 가변 WOFF2는 24,936 B에서 14,204 B로(아래 e 틈 변경 뒤 13,060 B) 줄었다. 오라클과의 차이는 S 32~70·opsz 마스터 전부·CRNR 0/50/100·EBAR −10~16에서 1 그림 단위 이하이고, font-size 16의 S 57~70·EBAR 2 이하(e 틈 바닥이 속공간 바닥을 지나는 구간)만 최대 3.2(그 크기에서 0.1 px)다. 편집 페이지에 「e 가로줄」 조절(−10~+16, 기본 +4, 주소 인자 `eb`)을 더했다. 같은 날 소유자 결정으로 e 틈을 0.28·S에서 0.36·S로 넓혔다(작은 판·전환 구간 규칙은 그대로). 로고 파일의 e가 바뀐다. 편집 페이지의 굵기는 S 44~70으로 좁혔다(서체 축은 320~800 그대로). 같은 날 리뷰 반영: h 16~24 px에서 e 틈의 1/h 가지와 분기점(S = 1318/h, S 70에서 h 18.83)을 따르도록 h 18·20·22에 e만 담은 opsz 위치(E 격자 전부)와 h 18·20·22·24의 분기점 소스를 더했다(소스 894개, 가변 WOFF2 19,312 B). S 32~70 · h 16~24에서 e 틈은 기준과 1.17 서체 단위, 윤곽은 0.97 그림 단위 이내다(전에는 5.7·4.0). S54 정적 판은 서체에 있는 축을 모두 고정한다.
  3. ~~S 54 아래에서 높이 24px 초과 ~40px 구간의 e 틈(1px 미만) — 크기 축 전환 폭을 넓힌다.~~ 2026-12-05: 크기 축을 16~56으로 넓히고 보통 판 마스터를 opsz 56에 두어, 높이 24~41px에서 e 틈이 서서히 보통 판으로 줄어든다(마스터 위치 48곳·소스 1008개 그대로, 기본 위치 wght 640 · opsz 56). 로고 파일은 전과 같다. 같은 날 리뷰 반영: 경로 데이터 JSON에 opsz 16/0.73·24/0.73 상태를 더하고, h 24 마스터의 e 틈 분기점에 e 희소 소스 셋을 더했다(이 가지에서는 e 틈 0.36·S 기준 분기점 S 54.92, 소스 507개). 로고 파일 여섯은 `tests/golden/logo-hashes.json`과 대조한다.
  4. 남은 결정: 서체 이름(자리표시 `betlab Wordmark Draft`), 라이선스, 색, 한글 병기.

## Global Constraints

- 표기는 모두 소문자 `betlab`. 글리프는 b·e·t·l·a와 `space`·`.notdef`만.
- 그림 단위(옛 로고 높이 365)에서 정한 규칙: 위로 솟은 획 365, b·t 고리 R = 132.5(x-높이 265), e·a 고리 Rr = 137, 글자 상자 사이 G = 26, t 가로획 윗변 150, t 폭 = R + S/2.
- 굵기 축 S 32 ~ 80. 비율: e 가로줄 0.875·H, e 위·아래 0.92·H, t 가로획 1.0·H, e 틈 0.28·S(2026-12-05부터 0.36·S), l 1.05·S(넓어진 만큼 양옆 간격 안으로), 볼록 모서리 반지름 0.2·S(단 ≤ 0.45·가로줄, ≤ 0.45·틈 + 6), H = S (S ≤ 64), H = 64·√(S/64) (S > 64).
- 작은 크기 판: 워드마크 높이 h px ≤ 24에서 e 틈과 G를 화면에서 1.3px 이상(그림 단위 e 틈 max(0.36·S, 1.3·365/h), G max(26, 1.3·365/h)). 전환 구간: h 24 ~ 40.88px(font-size 32.88 ~ 56)에서 e 틈이 font-size에 선형으로 보통 판의 0.36·S까지 줄고, G는 h 24 값(26) 그대로다. font-size 56 이상은 보통 판.
- 검증 기준: S 32·40·48·56·64·72·80 × h 12·16·24·48px·큰 크기에서 큰 크기 속공간(e 위·아래, t 가로획 아래) ≥ 0.45·S, 작은 크기의 모든 흰 공간 ≥ 1px. S 88은 실패해야 한다(축 밖).
- 서체 단위: FONT_SCALE = 2(그림 365 → 730), UPM 1000, ascender 730, xHeight 530, descender 0. 축: wght 사용자값 = S × 10 (320–800), opsz 16–56, 기본 위치 wght 640 · opsz 56(보통 판). opsz 사용자값 = font-size px, 워드마크 높이 h = 0.73 · font-size. 마스터 48곳: wght 320·480·640·800 × opsz 16·16/0.73(h 16)·24/0.73(h 24)·56(보통 판) × CRNR 0·50·100, 곳마다 e 희소 소스(굵기 S 32·40·48·56·64·72·80 × EBAR −10·−6·−2·4·10·16). 작은 판 안의 h 18·20·22(opsz h/0.73)에는 e만 담은 같은 격자(굵기 7 × EBAR 6 × CRNR 3)를 두고, h 18·20·22·24에는 작은 판 e 틈의 분기점(S = 1318/h: 73.23·65.90·59.91·54.92)에 e만 담은 희소 소스를 CRNR마다 하나씩(EBAR 4) 더 둔다(소스 894개).
- 서체 이름은 미정 — 자리표시 `betlab Wordmark Draft`로 빌드하고 이름이 정해지면 바꾼다. "Comfortaa"·"Poiret" 이름을 쓰지 않는다. 다른 서체의 윤곽 데이터를 쓰지 않는다.
- 옛 로고 그림 원본, 미리보기 주소(테일넷 호스트명)를 리포에 넣지 않는다.
- 화면 글은 한국어, 밝은 바탕 기준. 둥근 상자에 한쪽 강조선을 달지 않는다. 화면을 바꾸는 작업은 머지 전에 전후 캡처(바뀐 곳 2px 점선, 양옆 배치)와 주소를 사용자에게 보인다.
- CI는 GitHub 호스트 러너(공개 리포). main 직접 커밋 금지 — 브랜치와 PR, PR 전 독립 Codex 리뷰.

## Review Focus

1. 마스터 사이 굵기(S 48, 72)와 작은 판·보통 판 사이 크기(h 18)에서 보간한 윤곽이 기준 판과 어긋나는 경우 — √ 보정·모서리 반지름이 선형이 아니다. Task 4가 시험한다.
2. 편집 페이지에서 미리보기를 12px보다 작게 둘 때 — opsz가 16에 고정되고 e 틈이 보여야 한다. Task 6이 시험한다.
3. 굵기 값을 축 밖(20, 100)으로 넣을 때(주소 인자·입력) — 32·70으로 고정돼야 한다(편집 페이지 상한 S 70, 서체 축은 80). Task 6이 시험한다.
4. 어두운 바탕으로 내보낼 때 — 바탕을 고르면 SVG에 바탕 사각형이 들어가고, 투명이 기본이어야 한다. Task 6이 시험한다.
5. Figma·Keynote에서 다른 글자를 칠 때 — 빈 글리프 대신 `.notdef`가, 띄어쓰기에 `space`가 있어야 한다. Task 3이 시험한다.

---

### Task 1: 기준 판(oracle)과 검증 규칙을 패키지로

**Files:**
- Create: `pyproject.toml`, `src/betlab_font/__init__.py`, `src/betlab_font/reference.py`, `src/betlab_font/checks.py`
- Test: `tests/test_reference.py`

**Interfaces:**
- Produces: `reference.params(S: float, opsz_h: float | None = None) -> dict`(키: S, bar, slot, e_tb, lw, corner, tbar, G — PoC `sysfont.params`와 같은 값), `reference.word(S, opsz_h=None) -> list[tuple[str, Polygon, float, float]]`(글자, 다각형, 상자 왼쪽 x, 전진폭; 첫 글자 x0 = 0), `reference.glyph(ch: str, S: float, opsz_h: float | None = None) -> Polygon`(상자 왼쪽 x = 0, y는 위로 — 기준선 0), `checks.white_features(S, opsz_h=None) -> dict[str, float]`, `checks.verdict(S, h: float | None, opsz_h=None) -> list[str]`(빈 목록 = 통과).

- [x] **Step 1: Write the failing tests**

```python
from betlab_font import reference as R, checks as C

def test_old_logo_values_at_S64():
    f = C.white_features(64)
    assert round(f["e 틈"], 1) == 18.0 and round(f["e 위 속공간"], 1) == 53.0 and round(f["e 아래 속공간"], 1) == 47.0

def test_square_root_contrast_above_64():
    assert R.params(80)["e_tb"] == pytest.approx(0.922 * 64 * (80 / 64) ** 0.5, rel=1e-3)

def test_small_size_widens_slot_and_gap():
    p = R.params(64, opsz_h=16); assert p["slot"] == pytest.approx(1.3 * 365 / 16) and p["G"] == pytest.approx(1.3 * 365 / 16)

@pytest.mark.parametrize("S", [32, 40, 48, 56, 64, 72, 80])
@pytest.mark.parametrize("h", [12, 16, 24, 48, None])
def test_grid_passes(S, h):
    assert C.verdict(S, h, opsz_h=h if h and h <= 24 else None) == []

def test_S88_fails():
    assert C.verdict(88, None) != []

def test_glyph_y_up_and_box_at_zero():
    g = R.glyph("b", 64); assert g.bounds[0] == pytest.approx(0) and g.bounds[1] >= -1 and g.bounds[3] == pytest.approx(365)
```

- [x] **Step 2: Run** `uv run pytest tests/test_reference.py -v` — Expected: FAIL (module not found).
- [x] **Step 3: Implement** — `reference.py`는 `poc/tools/systematic.py`와 `sysfont.py`를 합쳐 옮기되 y축을 뒤집어(기준선 0, 위로 +) 반환한다. `checks.py`는 `sysfont.features`와 PoC `poc_sysfont_check.verdict`(LIMIT 0.45, 1px)를 옮긴다. `pyproject.toml`에 의존성(shapely, numpy, pillow, fonttools, ufoLib2, fontmake, pytest, playwright)과 `src` 레이아웃.
- [x] **Step 4: Run** the same command — Expected: PASS.
- [x] **Step 5: Commit** `git add pyproject.toml src tests && git commit -m "feat: 시스템 서체 기준 판과 검증 규칙을 패키지로 옮긴다"`

### Task 2: 점 구조가 고정된 윤곽 — b·l·t

**Files:**
- Create: `src/betlab_font/contours.py`, `src/betlab_font/raster.py`
- Test: `tests/test_contours.py`

**Interfaces:**
- Consumes: `reference.params`, `reference.glyph`
- Produces: `contours.Segment = tuple[str, tuple[tuple[float, float], ...]]`(`("line", (p,))` 또는 `("curve", (c1, c2, p))`), `contours.Contour = list[Segment]`(시작점은 마지막 세그먼트의 끝점, 닫힘), `contours.glyph_contours(ch: str, S: float, opsz_h: float | None = None) -> list[Contour]`(그림 단위, y 위로, 상자 왼쪽 x = 0), `contours.signature(contours) -> tuple`(윤곽 수·세그먼트 종류 순서), `raster.iou(a: list[Contour] | Polygon, b: Polygon, scale: float = 2.0) -> float`.

- [x] **Step 1: Write the failing tests**

```python
LOC = [(32, None), (64, None), (80, None), (32, 16), (64, 16), (80, 16)]

@pytest.mark.parametrize("ch", ["b", "l", "t"])
@pytest.mark.parametrize("S,op", LOC + [(48, None), (56, None)])
def test_matches_reference(ch, S, op):
    assert raster.iou(contours.glyph_contours(ch, S, op), reference.glyph(ch, S, op)) >= 0.995

@pytest.mark.parametrize("ch", ["b", "l", "t"])
def test_same_structure_at_every_master(ch):
    assert len({contours.signature(contours.glyph_contours(ch, S, op)) for S, op in LOC}) == 1
```

- [x] **Step 2: Run** `uv run pytest tests/test_contours.py -v` — Expected: FAIL.
- [x] **Step 3: Implement** — 원호는 4분의 1원 단위 3차 베지어(핸들 0.5523·r). 볼록 모서리는 반지름 `params["corner"]`의 4분의 1원 호로 바꾸고, 반지름이 아무리 작아도 그 호 세그먼트를 남겨 구조를 고정한다. 오목 모서리는 직각 그대로. b = 줄기(위 끝 두 모서리 둥글게) + 물방울 고리(왼쪽 위만 각짐), l = 둥근 모서리 막대(폭 lw), t = 줄기 + 왼쪽 아래 4분의 1 고리 + 아래 팔 + 오른쪽 가로획(높이 150 ~ `tbar[1]`).
- [x] **Step 4: Run** the same command — Expected: PASS.
- [x] **Step 5: Commit** `git commit -m "feat: b·l·t 윤곽을 점 구조가 고정된 베지어로 짓는다"`

### Task 3: e·a 윤곽, `space`·`.notdef`

**Files:**
- Modify: `src/betlab_font/contours.py`
- Test: `tests/test_contours.py`

**Interfaces:**
- Produces: `glyph_contours("e" | "a", …)`, `contours.notdef() -> list[Contour]`(높이 530 사각형 + 안쪽 구멍), `contours.ADVANCE_SPACE = 132.5`(그림 단위).

- [x] **Step 1: Write the failing tests** — Task 2의 두 시험에 `"e"`, `"a"`를 더하고, 다음을 추가한다.

```python
@pytest.mark.parametrize("S,op", [(64, None), (64, 16), (80, None)])
def test_e_slot_open(S, op):  # 틈이 열려 있어야 e가 o로 닫혀 보이지 않는다
    g = contours.to_polygon(contours.glyph_contours("e", S, op))
    p = reference.params(S, op)  # bar는 그림 좌표(아래로 +)의 원 중심 기준 오프셋
    y_mid = 137 - p["bar"][1] - p["slot"] / 2   # y 위로: 가로줄 아랫변 바로 아래 틈의 가운데
    assert not g.contains(Point(137 + 0.9 * 137, y_mid))
```

(`contours.to_polygon(contours) -> Polygon`도 이 Task에서 만든다. e·a의 원 중심은 (137, 137) — 상자 왼쪽 0, 기준선 0.)
- [x] **Step 2: Run** — Expected: FAIL.
- [x] **Step 3: Implement** — a = 물방울 고리(오른쪽 아래만 각짐). e = 원 고리 + 가로줄 − 오른쪽 틈. 위·아래 획 굵기가 옆과 달라(0.92·H) 속은 타원 호로 그린다. 아래 획 끝(틈 아래 변)은 수평이고 볼록 모서리 둘을 둥글게.
- [x] **Step 4: Run** — Expected: PASS.
- [x] **Step 5: Commit** `git commit -m "feat: e·a 윤곽과 빈 글리프를 더한다"`

### Task 4: UFO 마스터·designspace·가변 서체 빌드

**Files:**
- Create: `src/betlab_font/build.py`, `scripts/build_font.sh`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: `glyph_contours`, `reference.params`, `contours.notdef`, `ADVANCE_SPACE`
- Produces: `build.write_masters(out_dir: Path) -> Path`(designspace 경로), `build.build_variable(out_dir: Path) -> Path`(WOFF2 경로; TTF도 같은 폴더), 산출물 `dist/font/betlabWordmarkDraft-VF.ttf`·`.woff2`.

- [x] **Step 1: Write the failing tests**

```python
def test_axes_and_glyphs(built):  # built = build_variable(tmp_path) 픽스처(세션 범위)
    f = TTFont(built.with_suffix(".ttf"))
    assert {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} == {"wght": (320, 640, 800), "opsz": (16, 33, 33)}
    assert set(f.getGlyphOrder()) >= {".notdef", "space", "b", "e", "t", "l", "a"}

@pytest.mark.parametrize("S,fs", [(48, 33), (72, 33), (64, 18), (32, 16), (80, 16)])
def test_instances_match_reference(built, S, fs):  # Review Focus 1
    inst = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"wght": S * 10, "opsz": fs})
    h = 0.73 * fs; op = h if h <= 24 else None
    for ch in "betla":
        assert raster.iou(outline_of(inst, ch, unscale=2.0), reference.glyph(ch, S, op)) >= 0.99

def test_spacing(built):  # 기본 위치(wght 640, opsz 33)에서 hb로 betlab을 짠 잉크 상자 사이
    assert ink_gaps(built, "betlab", wght=640, opsz=33) == pytest.approx([2 * g for g in reference_gaps(64)], abs=1)
```

(`reference_gaps(S) -> list[float]` = `reference.word(S)`에서 이웃 다각형 사이 x 간격 — l 앞뒤만 26 − (lw − S)/2, 나머지 26. `ink_gaps(...)`도 `tests/helpers.py`.)

(`outline_of(font, ch, unscale) -> Polygon`은 시험 도우미 `tests/helpers.py`에 둔다 — fontTools RecordingPen으로 펴서 shapely.)
- [x] **Step 2: Run** `uv run pytest tests/test_build.py -v` — Expected: FAIL.
- [x] **Step 3: Implement** — 마스터 여섯(wght 320·640·800 × opsz 16·33), opsz 16 마스터는 `opsz_h = 0.73 * 16`. 좌표 × FONT_SCALE, LSB·RSB = G/2(l은 G/2 − (lw − S)/2). designspace 축 매핑은 사용자값 그대로(wght = S·10). 이름 `betlab Wordmark Draft`. `build_variable`은 `fontmake -m … -o variable` 후 `fontTools.ttLib.woff2.compress`. `scripts/build_font.sh`는 `uv run python -m betlab_font.build dist/font`.
- [x] **Step 4: Run** — Expected: PASS(빌드 포함 수 분).
- [x] **Step 5: Commit** `git commit -m "feat: 굵기·크기 축 가변 서체를 빌드한다"`

### Task 5: 로고 파일 내보내기

**Files:**
- Create: `src/betlab_font/export.py`, `scripts/export_logos.sh`
- Test: `tests/test_export.py`

**Interfaces:**
- Consumes: `build_variable` 산출물
- Produces: `export.wordmark_svg(S: float, fs: float, fg: str = "#17181b", bg: str | None = None) -> str`, `export.png(svg: str, height_px: int) -> bytes`, 산출물 `dist/logo/betlab-wordmark-{light,dark}.svg`·`.png`(기본 굵기는 자리표시 S 56), `dist/logo/favicon-{16,32}.png`(b + 점 자리표시).

- [x] **Step 1: Write the failing tests** — `wordmark_svg(56, 33)`이 `<path`를 하나 이상 담고 viewBox 높이 730이며 바탕 사각형이 없다; `bg="#101114"`이면 첫 요소가 그 색 사각형; PNG 높이가 요청값과 같다.
- [x] **Step 2: Run** — Expected: FAIL.
- [x] **Step 3: Implement** — 인스턴스(`instancer`) → `SVGPathPen`으로 SVG. PNG는 새 의존성 없이 Playwright chromium으로 SVG를 띄워 찍는다.
- [x] **Step 4: Run** — Expected: PASS.
- [x] **Step 5: Commit** `git commit -m "feat: 워드마크 SVG·PNG와 파비콘 자리표시를 내보낸다"`

### Task 5b: 경로 데이터 내보내기

모핑·점 모으기용으로 글자별 경로 데이터를 낸다. 상태(굵기·크기)가 달라도 명령 구조가 같아 숫자만 선형 보간할 수 있다. 서체를 거치지 않고 `glyph_contours`에서 바로 만든다.

**Files:**
- Modify: `src/betlab_font/export.py`, `src/betlab_font/reference.py`(`sidebearings` 추출, `build.master`가 같은 함수를 쓴다), `scripts/export_logos.sh`, `.github/workflows/build.yml`(아티팩트 경로 한 줄), `README.md`
- Test: `tests/test_paths.py`

**Interfaces:**
- Produces: `export.glyph_paths(states) -> dict`, `export.write_paths_json(out_dir) -> Path`(`betlab-paths.json`: `upm`, `ascender`, `descender`, `spacing`, `interpolation`, `glyphs`). 글자마다 상태 목록 `{S, opsz, corner, advance, commands, d}`, 명령은 `["M",x,y]`·`["L",x,y]`·`["C",x1,y1,x2,y2,x,y]`·`["Z"]`(글꼴 단위, y 아래로, x에 LSB 포함, 소수 둘째 자리). 산출물 `dist/paths/betlab-paths.json`. 모서리 상태: 보통 컷 S 32·56·80을 CRNR 0·50으로 더하고(`corner` 필드, 기존 상태는 100), 최상위 `interpolation`이 한 축씩 이웃 상태 사이만 보간하라고 안내한다.

- [x] **Step 1: Write the failing tests** — (1) 글자마다 모든 상태의 명령 문자열이 같다; (2) S 32·80 명령 숫자의 평균 모양이 `reference.glyph(ch, 56)`과 IoU ≥ 0.97(e는 S에 비선형이라 0.957이 나와 문턱 0.95); (3) `d`를 다시 읽은 다각형이 `to_polygon(glyph_contours)`와 면적 IoU ≥ 0.999.
- [x] **Step 2: Run** — Expected: FAIL.
- [x] **Step 3: Implement** — 위 인터페이스. `python -m betlab_font.export --paths dist/paths`, `scripts/export_logos.sh`가 호출.
- [x] **Step 4: Run** — Expected: PASS.
- [x] **Step 5: Commit** `git commit -m "feat: 글자별 경로 데이터를 내보낸다(모핑용)"`

### Task 6: 편집 페이지

**Files:**
- Create: `site/index.html`, `site/editor.js`, `site/editor.css`
- Test: `tests/test_editor.py`, `tests/conftest.py`(`page_for(engine, query) -> Page` — `site/`를 빈 포트의 http.server로 띄워 연다)

**Interfaces:**
- Consumes: `dist/font/betlabWordmarkDraft-VF.woff2`(빌드 때 `site/font/`로 복사)
- Produces: 주소 인자 `?w=<S>&fg=<hex>&bg=<hex|none>&size=<px>`, 전역 `window.betlab = { getState(), exportSVG(): string, exportPNG(): Promise<Blob> }`.

- [x] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("engine", ["chromium", "webkit"])
def test_clamps_weight(page_for, engine):  # Review Focus 3
    p = page_for(engine, "?w=100"); assert p.evaluate("betlab.getState().S") == 80
    p = page_for(engine, "?w=20");  assert p.evaluate("betlab.getState().S") == 32

def test_small_preview_uses_small_master(page_for):  # Review Focus 2
    p = page_for("webkit", "?size=10"); assert "opsz\" 16" in p.evaluate("getComputedStyle(document.querySelector('.preview')).fontVariationSettings")

def test_export_svg_background(page_for):  # Review Focus 4
    p = page_for("chromium", "?bg=none"); assert "<rect" not in p.evaluate("betlab.exportSVG()")
    p = page_for("chromium", "?bg=101114"); assert 'fill="#101114"' in p.evaluate("betlab.exportSVG()")
```

- [x] **Step 2: Run** `uv run pytest tests/test_editor.py -v` — Expected: FAIL.
- [x] **Step 3: Implement** — 굵기 슬라이더(S 32–70, `font-variation-settings: "wght" S·10, "opsz" clamp(font-size, 16, 33)`), 글자색·바탕색, 미리보기 크기 셋(큰 크기·24px·14px), 내보내기는 harfbuzzjs(jsdelivr, 버전 고정)로 `setVariations` 후 `glyphToPath`로 SVG를 만들고 PNG는 그 SVG를 canvas에 그린다. 화면 글은 한국어, 밝은 바탕.
  - 2026-12-05 현재(위 줄은 처음 구현 때 기록): 굵기 슬라이더는 S 44–70, `"opsz" clamp(font-size, 16, 56)`(크기 판을 고정하지 않을 때)에 `"CRNR"`·`"EBAR"`도 함께 건다. harfbuzzjs와 Shoelace는 CDN 없이 `site/vendor/`에 둔 판을 읽는다.
- [x] **Step 4: Run** — Expected: PASS.
- [x] **Step 5: PoC** — 데스크톱·휴대폰 폭 캡처(WebKit 포함)를 사용자에게 보이고 확인받는다.
- [x] **Step 6: Commit** `git commit -m "feat: 굵기·색 편집 페이지를 더한다"`

### Task 7: CI와 Pages

**Files:**
- Create: `.github/workflows/build.yml`

- [x] **Step 1: Write** — `ubuntu-latest`: `uv sync`, `uv run playwright install --with-deps chromium webkit`, `uv run pytest`, `scripts/build_font.sh`, `scripts/export_logos.sh`, `site/`에 `font/`·`logo/` 복사, main push에서만 `actions/deploy-pages`. PR에서는 빌드·시험만.
- [x] **Step 2: Verify** — PR에서 워크플로가 초록이고, 산출물(artifact)에 WOFF2·SVG가 있다.
- [x] **Step 3: Commit** `git commit -m "ci: 서체 빌드·시험과 Pages 게시를 더한다"`(Pages 켜기는 리포 설정 — 사용자 확인 뒤 `gh api`로)
