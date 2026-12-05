# betlab Sans 소문자 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** betlab Sans를 다섯 글자에서 소문자 26자로 넓힌다. 먼저 글자 모양과 무관한 기반(로고 e, 본문 간격·최소 거리 커닝·'betlab' 위치 규칙, 빌드·시험 틀, 견본 페이지 틀)을 짓고, 새 글자 21자는 소문자 일관성 분석(이슈 #14)이 끝난 뒤 그 틀에 넣는다.

**Architecture:** 글자 모양은 지금처럼 shapely 기준 판(`reference.py`)과 점 구조가 고정된 윤곽(`contours.py`) 두 벌로 짓고 서로 대조한다. 간격은 새 모듈 `spacing.py`가 기준 판 다각형에서 계산한다(흰 공간 맞춤 SB = h − w(20), 최소 거리 커닝). 서체에는 본문 간격을 가진 글자(`b` 등)와 로고 간격을 가진 대체 글자(`b.logo` 등)를 함께 두고, `calt`가 'betlab' 순서를 대체 글자로 바꾼다. 그래서 로고 파일·편집 페이지·경로 데이터는 지금과 같은 로고 글자를 쓰고, 본문에 친 betlab도 같은 배치가 된다.

**Tech Stack:** Python 3.12+, uv, shapely, fontTools(feaLib·varLib·instancer), ufoLib2, fontmake, uharfbuzz(시험 전용 shaper), pytest, Playwright(chromium·webkit), harfbuzzjs(편집 페이지, 고정판), GitHub Actions(ubuntu-latest), GitHub Pages.

**Spec:** `docs/superpowers/specs/2026-12-05-betlab-sans-lowercase-design.md`(이번 일), `docs/superpowers/specs/2026-12-04-betlab-brand-design.md`(축·검증 기준)

## 진행 상황

- 2026-12-06: Task 1~6 구현(커밋 b21e22f…b3817bb). 계획과 달라진 점:
  - e 희소 격자는 측정 결과 굵기 마스터 그대로(E_WEIGHTS = WEIGHTS) × EBAR −10·−2·4·10·16으로 충분했다(소스 240개, 기준 판과 0.41 이내). 경로 데이터 상태 축소도 Task 3에서 같이 했다(`kink_s`를 지우며).
  - 본문 글자의 윤곽은 정수 서체 단위만큼 옮긴다(`spacing.QUANTUM`). 소수만큼 옮기면 S 40의 l이 반올림으로 0.33 넓어져 기준 판 대조(면적 IoU 0.99)를 못 넘었다.
  - 파비콘과 편집 페이지 아이콘도 로고 대체 글자 `b.logo`를 쓴다(다른 스레드 범위의 함수에서 글리프 이름 한 줄씩). 본문 b를 쓰면 파비콘이 1 서체 단위 흔들려 해시가 바뀌었다. 이제 파비콘은 main과 같다.
  - 크롬은 자간을 주면 `calt`를 꺼서(Review Focus 1이 실제로 일어남), 편집 페이지 미리보기에 `font-feature-settings: "calt" 1`을 준다.
  - 편집 페이지 「크기 판」 설명에서 'e 틈을 서서히 줄인다'를 뺐다(e가 크기 축을 따르지 않는다).
  - 빌드 10.0초(전 5.8초, 커닝·흰 공간 계산), 가변 WOFF2 5,948 B(전 19,540 B).
- 2026-12-06: 계획 작성. 원 세션 알림 — 소유자가 소문자 전체의 일관성·체계성 분석을 추가로 요청해, 새 글자의 치수·규칙(가로획 두께, g·r의 각진 모서리, 사선 글자 폭 등)이 바뀔 수 있다. 그래서 PR ①·②(기반·견본 틀)를 먼저 하고, PR ③(새 글자 21자)은 분석 결과가 이슈 #14에 올라온 뒤 한다.

- 2026-12-06: ①(#19)·②(#20) 머지. 체계 점검으로 소문자 형태 확정(`feat/full-alphabet` e270c35를 병합). PR ③ 구현:
  - 기준 판 21자(`reference.py`, 견본 기준 구현과 0.25 이내), 고정 구조 윤곽(`contours.py`, 시험 6,268개), 26자 빌드.
  - 계획과 달라진 점: 간격·커닝을 모서리 마스터마다 잰다(CRNR 0의 예각 끝 때문). 세로 치수를 730/−265로 정식화하고 편집 페이지 상자는 CSS로 지킨다. i·j 점 틈을 작은 판에서 넓힌다. c 끝 높이를 속공간 바닥에서 멈추고 c만 담은 소스를 S 72·78.44에 둔다. 커닝은 다각형 단순화로 빨라졌다(100초 → 6초).
  - S 54 보통 판 커닝 41쌍, 빌드 약 21초, 가변 WOFF2 약 17.6 KB.

## PR 나누기

| PR | 내용 | 막는 것 |
| --- | --- | --- |
| ① 기반 | 로고 e(수평 팔), e 희소 소스 축소, 본문 간격·최소 거리 커닝·로고 대체 글자와 `calt`, 내보내기·경로 데이터, 시험 | 없음 |
| ② 견본 페이지 틀 | `site/type.html`(글자 입력, 굵기·모서리·e 가로줄·크기, 주소 인자), 게시 | ① |
| ③ 소문자 21자 | 기준 판 규칙·고정 구조 윤곽·대조 시험, 작은 판 흰 공간, 내림 세로 치수, 커닝 전체 | 이슈 #14의 일관성 분석 |

①·②는 소유자가 화면(로고 e 전후, b·e·t·l·a로 된 단어의 본문 간격, 견본 페이지)을 확인한 뒤 머지한다.

## Global Constraints

- 그림 단위: 위로 솟은 획 365, x높이 265, 기준선 0. 서체는 FONT_SCALE 2(UPM 1000). 축 wght 320~800(= 10·S), opsz 16~56, CRNR 0~100(기본 100), EBAR −10~16(기본 4). 기본 위치 wght 640·opsz 56.
- 획: H = S(S ≤ 64), 64·√(S/64)(S > 64). 가로획·사선 T = 0.92·H. 볼록 모서리 반지름 c = CRNR/100 · min(0.2·S, 0.45·가로줄, 0.45·틈 + 6). 오목 모서리는 그대로.
- 로고 e: 아래 획이 고리 바닥(x = Rr)에서 수평 팔로 바뀌어 x = 2Rr(274)까지 가고 끝은 수직. 팔 두께 T. 가로줄·위쪽은 그대로, EBAR이 가로줄을 옮긴다. 오른쪽 틈 = 가로줄 아랫변 − T(S 54·EBAR 4에서 65).
- 본문 간격: 옆면 흰 공간 w(20) = x높이 띠(0~265)의 265줄(y = (i + 0.5)) 각각에서 띠 안 가장 바깥 잉크부터 그 줄 잉크까지의 거리를 20에서 잘라 평균(잉크 없는 줄은 20). SB = h − w(20). h = 로고 간격에서 betlab 다섯 쌍(be·et·tl·la·ab)의 흰 공간 평균의 절반. 작은 판에서 h에 (G − 26)/2를 더한다. 글자는 띠 안 잉크 끝을 기준으로 놓는다. 간격은 CRNR 100 다각형으로 재고 CRNR·EBAR을 따르지 않는다.
- 최소 거리 커닝: 두 글자 잉크 사이가 dmin보다 가까운 쌍만 dmin이 될 때까지 띄운다. 보통 판 dmin = 0.6·G(15.6).
- 'betlab' 위치 규칙: 본문에 친 betlab은 로고 파일과 같은 배치. 로고 파일·편집 페이지·경로 데이터는 로고 간격 그대로.
- 다섯 글자 가운데 b·t·l·a의 로고 윤곽은 바뀌지 않는다. 로고 해시는 e 변경만큼만 바뀐다.
- 흰 공간 검증: S 32·40·48·56·64·72·80 × h 12·16·24·30·36·48 px·큰 크기. 작은 크기·전환 구간 흰 공간 ≥ 1 px, 큰 크기 속공간 ≥ 0.45·S(S 70까지).
- 기준 판 대조 문턱: IoU ≥ 0.995, 윤곽 사이 거리(Hausdorff) ≤ 0.5 그림 단위(윤곽 대 기준 판). 빌드한 서체 대 기준 판은 지금 시험의 문턱(면적 IoU ≥ 0.99, 1 그림 단위)을 쓴다.
- 다른 서체의 윤곽 데이터를 쓰지 않는다. 옛 로고 그림 원본·미리보기 주소·tailnet 호스트 이름·개인 작업 폴더 경로를 리포에 넣지 않는다.
- 다른 스레드의 범위: `export.py`의 파비콘·아이콘 함수, `logo/` 산출물 가운데 파비콘·아이콘, `site/editor.js`의 아이콘 묶음 부분은 고치지 않는다. 골든 해시 파일은 양쪽이 고칠 수 있다.
- 결과물(견본·편집 페이지)에 제작 메모를 넣지 않고, 링크 옆 장식 화살표를 달지 않는다. 둥근 상자에 한쪽 강조선을 달지 않는다.
- main 직접 커밋 금지. PR 전 마지막 커밋을 Codex로 독립 리뷰한다. WOFF2 크기와 빌드 시간을 PR 본문에 적는다.

## 이 계획이 정한 것 (설계 문서에 함께 적는다)

1. **로고 대체 글자와 `calt`**: 서체의 `b e t l a`는 본문 간격, `b.logo e.logo t.logo l.logo a.logo`는 로고 간격(지금 글자와 같은 윤곽·자리)이다. `calt`의 문맥 치환이 `b e t l a b`를 `.logo` 여섯으로 바꾼다. 로고 글자는 지금 마스터 윤곽을 그대로 쓰므로 로고 파일의 b·t·l·a 경로 숫자가 바뀌지 않는다(본문 글자의 자리를 옮기면 보간 반올림 때문에 1 서체 단위씩 흔들린다). `calt`를 지원하지 않는 프로그램에서는 betlab도 본문 간격으로 보인다.
2. **h는 지금 로고(새 e)로 잰다**: 견본은 옛 e(EBAR 0)로 잰 h(S 54에서 21.11)를 썼다. 규칙대로 새 로고 e(EBAR 4)로 재면 20.82다(본문 간격이 모든 쌍에서 0.58 그림 단위 좁아진다).
3. **작은 판의 최소 거리**: 0.6·G는 작은 판에서 0.78 px라 '흰 공간 ≥ 1 px'를 못 넘는다. 작은 판(h ≤ 24)에서 dmin = 1.3·365/h(1.3 px, e 틈·글자 사이와 같은 기준), 전환 구간(h 24~40.88)에서는 h에 선형으로 h 24 값(19.77)에서 15.6까지 줄인다.
4. **e는 크기 축을 따르지 않는다**: 새 e의 오른쪽 틈은 아래 속공간과 같은 높이다(가로줄 아랫변 − T). 이 값은 S 70까지 EBAR 전 범위, S 80까지 EBAR 4에서 작은 크기에도 1 px 이상이라 작은 판에서 넓히지 않는다. 그래서 작은 판 e 틈의 분기점 소스(h 18·20·22·24)와 e 전용 opsz 위치(h 18·20·22)를 없앤다. S 72 이상에서 EBAR 끝값의 아래 속공간은 바탕 문서대로 기준 밖이다(편집 페이지 상한 S 70).
5. **경로 데이터 상태**: e 분기점 상태와 h 18·20·22 상태를 뺀다(서체가 h 16~24를 선형 보간하므로 두 끝 상태로 정확하다). JSON의 설명 글도 고친다.

## Review Focus

1. 편집 페이지 미리보기에 자간(letter-spacing ≠ 0)을 줄 때 브라우저가 `calt`를 끄면 미리보기만 본문 간격으로 바뀐다 — 미리보기와 내보내기가 같은 로고 배치여야 한다. Task 6이 chromium·webkit에서 시험한다.
2. 'betlab'이 다른 글자에 붙거나 되풀이될 때(`betlabs`, `betlab betlab`, `betlabetlab`) — 완전한 betlab 순서마다 로고 배치, 나머지는 본문 간격. Task 5가 시험한다.
3. 마스터 사이 굵기·크기(S 40·56·72, h 13·20·30)에서 커닝 값이 보간될 때 — 모든 쌍의 잉크 사이가 dmin − 1 서체 단위 이상. Task 5가 시험한다.
4. 모서리 CRNR 0에서 — 커닝은 CRNR 100 다각형으로 쟀으므로 날카로운 모서리 쪽이 가까워진다. 작은 크기에서도 모든 쌍이 1 px 이상이어야 한다. Task 5가 시험한다.
5. 견본 페이지에 서체에 없는 글자(대문자·숫자·한글)나 빈 문자열, 아주 긴 문자열을 주소로 넣을 때 — 없는 글자는 `.notdef` 상자로 보이고 페이지가 깨지지 않으며 주소 왕복이 유지된다. Task 8이 시험한다.

---

## PR ① 기반

### Task 1: 새 로고 e — 기준 판과 흰 공간 판정

**Files:**
- Modify: `src/betlab_font/reference.py`(`_e`), `src/betlab_font/checks.py`(`white_features`, `ebar_room`)
- Test: `tests/test_reference.py`

**Interfaces:**
- Produces: `reference.glyph("e", S, opsz_h, round, ebar)` — 새 e. `opsz_h`가 e 윤곽을 바꾸지 않는다. `reference.e_levels(S, ebar) -> tuple[float, float]`(가로줄 윗변·아랫변, y 위쪽). `checks.white_features(S, opsz_h, ebar)`의 `"e 틈"` = 가로줄 아랫변 − T.

- [ ] **Step 1: 실패하는 시험을 쓴다**

```python
def test_new_e_arm_and_slot():
    p = R.full_params(54)
    top, under = R.e_levels(54, 4)
    e = R.glyph("e", 54, ebar=4, round=0)
    assert e.bounds[2] == pytest.approx(274) and e.bounds[1] == pytest.approx(0)
    assert under - p["e_tb"] == pytest.approx(65, abs=0.5)  # the right gap at S 54, EBAR 4 (spec)
    assert C.white_features(54, None, 4)["e 틈"] == pytest.approx(under - p["e_tb"])

def test_e_does_not_follow_opsz():
    for S in (32, 54, 80):
        assert R.glyph("e", S, 11.68, ebar=4).symmetric_difference(R.glyph("e", S, None, ebar=4)).area < 1e-6
```

`test_values_at_S64`의 e 틈 기대값과 `test_small_size_widens_slot_and_gap`의 slot 부분은 c(Task ③)용 `params["slot"]` 그대로라 남긴다. `test_grid_passes`의 EBAR 4 격자는 그대로 통과해야 한다.

- [ ] **Step 2: `uv run pytest tests/test_reference.py -q` — 새 시험 둘이 실패**
- [ ] **Step 3: `reference._e`를 새 모양으로 바꾼다** — 고리(바깥 Rr 원, 안 Rr − S × Rr − e_tb 타원) + 가로줄(지금과 같음)에서 오른쪽 반(x ≥ Rr)의 가로줄 아랫변 아래를 지우고, 팔 `box(Rr, 0, 2Rr, e_tb)`를 더한다(y 아래쪽 좌표계에서 짓고 `_finish`가 뒤집는 지금 방식을 따른다). `e_levels`를 더한다. `checks.white_features`의 `"e 틈"`을 아랫변 − e_tb로 바꾸고 `ebar_room` 설명을 고친다.
- [ ] **Step 4: `uv run pytest tests/test_reference.py -q` — 통과**
- [ ] **Step 5: 커밋** `feat: 로고 e의 아래 획을 수평 팔로 바꾼다(기준 판)`

### Task 2: 새 e의 고정 구조 윤곽

**Files:**
- Modify: `src/betlab_font/contours.py`(`_e`; 깊은 틈 갈래와 `_step_handles` 중 쓰지 않게 된 것 삭제)
- Test: `tests/test_contours.py`

**Interfaces:**
- Produces: `contours.glyph_contours("e", S, opsz_h, round, ebar)` — 바깥 윤곽 하나 + 위 속공간 하나. 점 구조는 S 32~80·opsz 마스터·CRNR·EBAR 어디서나 같다.

- [ ] **Step 1: 시험을 고친다** — `test_matches_reference`·`test_outline_follows_reference`·`test_same_structure_at_every_master`·`test_same_structure_at_every_ebar`·`test_ebar_follows_reference`는 그대로 두고(새 기준 판과 대조하게 된다), 깊은 틈 시험(`test_deep_slot_*`)을 지운다. 새 시험:

```python
@pytest.mark.parametrize("S", [32, 54, 80])
def test_e_arm_end_is_vertical(S):
    poly = contours.to_polygon(contours.glyph_contours("e", S, None, 0.0, 4.0))
    xs = [x for x, y in poly.exterior.coords if x > 273.99]
    assert xs and max(xs) == pytest.approx(274)
```

- [ ] **Step 2: `uv run pytest tests/test_contours.py -q -k e` — 실패**
- [ ] **Step 3: `contours._e`를 다시 짓는다** — 바깥 윤곽: 가로줄 아랫변 왼쪽 끝(타원 위, 날카로움) → 아랫변 → 바깥 원으로 붙는 필렛(`_circle_fillet`, 지금 그대로) → 바깥 원(극점 0·90·180·270°에 곡선 점을 두는 지금 규칙) → 270°에서 팔 밑변 → (274, 0) 필렛 → (274, T) 필렛 → 팔 윗변 → (Rr, T)에서 아래 속공간 타원(오목, 날카로움) → 타원을 따라 가로줄 아랫변까지. 위 속공간은 지금 그대로. 바깥 원 270° 다음은 직선이라 접선이 이어진다.
- [ ] **Step 4: `uv run pytest tests/test_contours.py -q` — 통과**
- [ ] **Step 5: 커밋** `feat: 새 e를 고정 구조 윤곽으로 짓는다`

### Task 3: e 희소 소스를 줄이고 빌드 시험을 맞춘다

**Files:**
- Modify: `src/betlab_font/build.py`(`E_OPSZ`·`kink_s`·`kink_sources`·`KINK_*` 삭제, `E_WEIGHTS`·`EBAR_SOURCES` 재측정), `src/betlab_font/export.py`(`small_weights`가 `build.kink_s`를 쓰지 않게), `tests/test_build.py`
- Create: `scripts/measure_e_sources.py`(희소 격자 후보별로 varLib 모형으로 보간한 e와 기준 판의 최대 거리를 잰다; 빌드 없이)

**Interfaces:**
- Produces: `build.E_WEIGHTS`, `build.EBAR_SOURCES`(재측정 값), `build.sparse_sources()`. `build.write_masters` 소스 수 = 48 + 4·3·len(sparse_sources()).

- [ ] **Step 1: 측정** — `uv run python scripts/measure_e_sources.py`가 후보 격자(E_WEIGHTS ⊂ {32,40,48,56,64,72,80}, EBAR_SOURCES ⊂ {−10,−6,−2,4,10,16})마다 S 32~70(3 간격)·CRNR 0/50/100·EBAR −10~16(2 간격)·opsz 마스터에서 최대 Hausdorff를 출력한다. 1 그림 단위 이하인 가장 작은 격자를 고른다.
- [ ] **Step 2: 시험을 고친다** — 지울 것: `test_transition_e_slot_measured_in_the_font`, `test_e_across_the_small_cut_slot_branch_point`, `test_e_follows_the_small_cut_between_h16_and_h24`, `test_e_around_the_slot_branch_inside_the_small_cut`. `test_e_follows_reference_along_ebar`는 깊은 틈 예외 없이 `worst <= 1.0`. `test_sources`는 새 소스 수. `test_small_sizes_keep_white_open_at_ebar_ends`는 EBAR 끝값을 S ≤ 70에서, S 72·80은 EBAR 4에서. 더할 것:

```python
def test_e_is_the_same_at_every_opsz(built):
    ttf = built.with_suffix(".ttf")
    for S in (32, 54, 80):
        shapes = [outline_of(instance(ttf, 10 * S, fs), "e") for fs in (16, 24, 41, 56)]
        assert all(area_iou(s, shapes[-1]) >= 0.999 for s in shapes)
```

- [ ] **Step 3: `uv run pytest tests/test_build.py -q` — 소스 수·e 시험 실패 확인**
- [ ] **Step 4: `build.py`에서 분기점·opsz 전용 e 소스를 지우고 측정한 격자를 넣는다. 머리 주석과 상수 주석을 새 측정값으로 고친다.**
- [ ] **Step 5: `uv run pytest -q` — 전부 통과(로고 해시 시험은 Task 6까지 실패 허용, `-k "not golden"`)**
- [ ] **Step 6: 커밋** `build: 새 e에 맞춰 e 희소 소스를 줄인다`

### Task 4: 간격 모듈 — 흰 공간 맞춤과 최소 거리 커닝

**Files:**
- Create: `src/betlab_font/spacing.py`
- Test: `tests/test_spacing.py`

**Interfaces:**
- Consumes: `reference.glyph`, `reference.sidebearings`(로고 간격), `reference.full_params`.
- Produces:
  - `spacing.DEPTH = 20`, `spacing.KERN_RATIO = 0.6`
  - `spacing.side_white(poly, depth=DEPTH) -> tuple[float, float, float, float]` — (w왼, w오, 띠 xmin, 띠 xmax)
  - `spacing.half_gap(S, opsz_h=None) -> float` — 보통 판 값 + (G − 26)/2
  - `spacing.text_metrics(ch, S, opsz_h=None) -> tuple[float, float, float]` — (윤곽을 옮길 dx = LSB − 띠 xmin, LSB, 전진폭), 그림 단위
  - `spacing.min_gap(opsz_h=None) -> float` — dmin
  - `spacing.kerning(S, opsz_h=None, glyphs=...) -> dict[tuple[str, str], float]` — 띄울 쌍과 값(그림 단위, 0보다 큼). `glyphs`는 본문 글자와 `.logo` 글자의 이름. `.logo`끼리의 쌍은 넣지 않는다.
  - 모두 `functools.lru_cache`로 (ch, S, opsz_h)마다 한 번 계산한다.

- [ ] **Step 1: 실패하는 시험을 쓴다**

```python
def test_half_gap_from_the_logo_pairs():
    assert spacing.half_gap(54) == pytest.approx(20.82, abs=0.01)
    assert spacing.half_gap(54, 11.68) == pytest.approx(spacing.half_gap(54) + (1.3 * 365 / 11.68 - 26) / 2)

def test_every_side_white_pair_is_2h():
    h = spacing.half_gap(54)
    for a, b in [("b", "e"), ("l", "l"), ("a", "t")]:
        _, lsb_b, _ = spacing.text_metrics(b, 54)
        _, lsb_a, adv_a = spacing.text_metrics(a, 54)
        wl_a, wr_a, x0_a, x1_a = spacing.side_white(R.glyph(a, 54, ebar=4))
        wl_b = spacing.side_white(R.glyph(b, 54, ebar=4))[0]
        rsb_a = adv_a - lsb_a - (x1_a - x0_a)
        assert rsb_a + wr_a + lsb_b + wl_b == pytest.approx(2 * h)

def test_l_gets_h_on_both_sides():
    dx, lsb, adv = spacing.text_metrics("l", 54)
    assert lsb == pytest.approx(spacing.half_gap(54)) and adv - lsb - 1.05 * 54 == pytest.approx(lsb)

def test_min_gap_rule():
    assert spacing.min_gap(None) == pytest.approx(15.6)
    assert spacing.min_gap(16) == pytest.approx(1.3 * 365 / 16)
    assert spacing.min_gap(24) == pytest.approx(1.3 * 365 / 24)
    assert spacing.min_gap(32.44) == pytest.approx((1.3 * 365 / 24 + 15.6) / 2, abs=0.01)

def test_kerning_brings_every_pair_to_min_gap():
    for (a, b), k in spacing.kerning(54).items():
        assert spacing.ink_distance(a, b, 54, None, k) == pytest.approx(spacing.min_gap(None), abs=0.05)
    names = ["b", "e", "t", "l", "a"]
    for a in names:
        for b in names:
            k = spacing.kerning(54).get((a, b), 0.0)
            assert spacing.ink_distance(a, b, 54, None, k) >= spacing.min_gap(None) - 0.05
```

(`spacing.ink_distance(a, b, S, opsz_h, kern=0.0) -> float`도 Produces에 넣는다: 본문 간격으로 놓은 두 글자 잉크 사이의 최단 거리.)

- [ ] **Step 2: `uv run pytest tests/test_spacing.py -q` — ImportError로 실패**
- [ ] **Step 3: `spacing.py`를 쓴다** — `side_white`는 Global Constraints의 정의(265줄)를 그대로. `half_gap`은 로고 간격(`reference.sidebearings`)으로 놓은 다섯 쌍의 (오른쪽 SB + w오 + 왼쪽 SB + w왼) 평균 / 2를 보통 판·EBAR 4·CRNR 100에서 재고, 작은 판은 (G − 26)/2를 더한다. 커닝은 두 다각형을 놓고 오른쪽 글자를 0~4·G에서 이분 탐색(30회)해 거리 ≥ dmin이 되는 가장 작은 값을 쓰고, 서체 단위로 올림할 수 있게 그림 단위 값을 그대로 돌려준다. 상자 사이가 이미 dmin 이상인 쌍은 거리 계산을 건너뛴다.
- [ ] **Step 4: `uv run pytest tests/test_spacing.py -q` — 통과**
- [ ] **Step 5: 커밋** `feat: 본문 간격(흰 공간 맞춤)과 최소 거리 커닝 계산을 더한다`

### Task 5: 서체에 본문 간격·커닝·로고 대체 글자를 넣는다

**Files:**
- Modify: `src/betlab_font/build.py`(`GLYPH_ORDER`, `UNICODES`, `master`, 기능 파일), `tests/helpers.py`(uharfbuzz shaping 도우미)
- Test: `tests/test_build.py`, `tests/test_text.py`(새)

**Interfaces:**
- Consumes: `spacing.text_metrics`, `spacing.kerning`, `reference.sidebearings`.
- Produces:
  - `build.LETTERS = "betla"`(글자가 늘면 여기에 더한다), `build.LOGO_TEXT = "betlab"`, `build.logo_name(ch) -> str`(`f"{ch}.logo"`)
  - `build.GLYPH_ORDER == [".notdef", "space", *LETTERS(알파벳 순), *[logo_name(c) for c in "betla"]]`
  - `build.features(S, opsz_h) -> str` — `calt`(betlab → .logo)과 `kern`(PairPos, 모든 마스터에서 같은 쌍 목록; 값은 서체 단위 올림)
  - `helpers.shape(path, text, wght, opsz, crnr=100, ebar=4, features=None) -> list[tuple[str, int, int]]` — (글리프 이름, x 위치, 전진폭), 서체 단위
- 희소 e 소스는 `e`와 `e.logo`를 함께 담고, 기능 파일을 넣지 않는다.

- [ ] **Step 1: 실패하는 시험을 쓴다(`tests/test_text.py`)**

```python
def test_typed_betlab_is_the_logo(built):
    for wght, opsz, crnr, ebar in [(540, 56, 100, 4), (320, 16, 0, -10), (700, 30, 50, 16)]:
        got = shape(ttf, "betlab", wght, opsz, crnr, ebar)
        assert [g for g, _, _ in got] == ["b.logo", "e.logo", "t.logo", "l.logo", "a.logo", "b.logo"]
        assert [x for _, x, _ in got] == logo_pen_positions(ttf, wght, opsz, crnr, ebar)  # hmtx of the .logo glyphs

def test_betlab_inside_text():
    names = [g for g, _, _ in shape(ttf, "betlabs betlab betlabetlab", 540, 56)]
    # every complete betlab -> .logo; the rest stays text

def test_text_spacing_matches_spacing_module(built):
    for S, fs in [(54, 56), (32, 16), (80, 24)]:
        for ch in "betla":
            assert advance_of(ch, S, fs) == pytest.approx(2 * spacing.text_metrics(ch, S, 0.73 * fs if fs < 56 else None)[2], abs=1)

@pytest.mark.parametrize("S", [32, 40, 48, 54, 56, 64, 72, 80])
@pytest.mark.parametrize("h", [11.68, 13, 16, 20, 24, 30, 41])
def test_every_pair_keeps_min_gap(built, S, h):  # Review Focus 3
    for a in "betla":
        for b in "betla":
            assert font_ink_distance(ttf, a + b, 10 * S, h / 0.73) >= 2 * spacing.min_gap(h) - 1.0

@pytest.mark.parametrize("h", [11.68, 16, 24, 30])
def test_sharp_corners_keep_one_px(built, h):  # Review Focus 4
    for a in "betla":
        for b in "betla":
            assert font_ink_distance(ttf, a + b, 540, h / 0.73, crnr=0) * h / 730 >= 1.0
```

`test_build.py`: `test_axes_and_glyphs`(새 글리프 순서), `test_names_and_cmap`(cmap은 본문 글자만), `test_spacing`·`test_corner_does_not_change_spacing`·`test_small_sizes_keep_white_open`·`test_ebar_changes_only_e`는 `ink_gaps`를 로고 글자 이름으로 재게 고친다(로고 간격 시험). 윤곽 대조 시험은 본문 글자와 `.logo` 글자 모두.

- [ ] **Step 2: `uv run pytest tests/test_text.py -q` — 실패**
- [ ] **Step 3: `build.master`를 고친다** — 본문 글자는 `spacing.text_metrics`의 dx로 그리고 전진폭을 넣는다. `.logo` 글자는 지금 `master`가 그리던 그대로(로고 LSB·전진폭). 전체 마스터마다 `font.features.text = features(S, opsz_h)`. 커닝 쌍 목록은 모든 (WEIGHTS × OPSZ_MASTERS)에서 0보다 큰 쌍의 합집합이고, 그 마스터에서 필요 없는 쌍은 0이다(CRNR 마스터끼리 같은 값).
- [ ] **Step 4: `uv run pytest tests/test_text.py tests/test_build.py -q` — 통과**
- [ ] **Step 5: 커밋** `feat: 본문 간격·최소 거리 커닝·betlab 로고 대체 글자(calt)를 서체에 넣는다`

### Task 6: 로고 파일·경로 데이터·편집 페이지

**Files:**
- Modify: `src/betlab_font/export.py`(`wordmark_svg`의 글리프 이름, 경로 상태·설명 글), `site/editor.css`(미리보기에 `font-feature-settings: "calt" 1`이 필요하면), `tests/test_export.py`, `tests/test_paths.py`, `tests/test_editor.py`, `tests/golden/logo-hashes.json`

**Interfaces:**
- Consumes: `build.logo_name`.
- Produces: `export.wordmark_svg(...)`는 `.logo` 글리프로 짠다. `export.path_states()` — 보통 판 굵기 6 + 작은 판 opsz 16·h 16·h 24 × S 32·48·64·80 + 모서리 6 + e 가로줄 2.

- [ ] **Step 1: 시험을 고친다** — `test_logo_files_stay_the_normal_cut`는 e도 S 48·64 보간(새 e는 Task 3 격자로). 새 시험:

```python
def test_logo_b_t_l_a_paths_are_unchanged(built):
    """b, t, l and a in the light logo SVG keep the path data of the five-letter font (main before this PR)."""
    paths = dict(zip("betlab", _paths(_svg(built, 54, 56))))
    for ch in "btla":
        assert hashlib.sha256(paths[ch].encode()).hexdigest() == GOLDEN_GLYPHS[ch]
```

`GOLDEN_GLYPHS`는 main(1668a18)에서 빌드한 로고 SVG의 b·t·l·a 경로 해시로 한 번 만들어 `tests/golden/logo-hashes.json`의 `"glyph_paths"`에 넣는다. `test_editor.py`의 `test_preview_letter_spacing_is_exact`·`test_ebar_preview_matches_export`는 그대로 통과해야 한다(Review Focus 1).

- [ ] **Step 2: `uv run pytest tests/test_export.py tests/test_paths.py -q` — 실패 확인**
- [ ] **Step 3: `export.wordmark_svg`가 `build.logo_name(ch)`로 글리프를 고르게 하고, 경로 상태와 JSON 설명 글을 고친다. 편집 페이지 미리보기가 자간에서 `calt`를 잃으면 `site/editor.css`의 미리보기 글자에 `font-feature-settings: "calt" 1`을 준다.**
- [ ] **Step 4: 골든 해시를 다시 쓴다** — `BETLAB_UPDATE_GOLDEN=1 uv run pytest tests/test_export.py -k golden`. 바뀐 SVG에서 e 경로만 달라졌는지 main 빌드의 SVG와 경로별로 대조해 PR 본문에 적는다.
- [ ] **Step 5: `uv run pytest -q` — 전부 통과**
- [ ] **Step 6: 커밋** `feat: 로고 파일을 로고 대체 글자로 짜고 경로 데이터 상태를 줄인다`

### Task 7: 설계 문서·README·PR

**Files:**
- Modify: `docs/superpowers/specs/2026-12-05-betlab-sans-lowercase-design.md`(위 「이 계획이 정한 것」 1~5), `docs/superpowers/specs/2026-12-04-betlab-brand-design.md`(만들 것·소스 수), `README.md`(글리프·축·소스 수), 이 계획의 진행 상황

- [ ] **Step 1: 문서를 고친다.**
- [ ] **Step 2: WOFF2 크기와 빌드 시간을 잰다** — `/usr/bin/time -p scripts/build_font.sh`, `ls -l dist/font`.
- [ ] **Step 3: 소유자 확인용 화면** — 실제 서체 렌더(기기 배율 3), 지금 | 바뀐 판을 양옆에. 로고 betlab(바뀐 e에 2px 점선 #c2410c와 번호), b·e·t·l·a로 된 단어·문장(table, label, ballet, tablet, abate …)을 여러 크기로, 본문 간격은 글자 사이 옅은 배경만.
- [ ] **Step 4: Codex 독립 리뷰** — 마지막 커밋을 리뷰시킨다:

```sh
off=$(grep -qs '^\[mcp_servers\.github\]' ~/.codex/config.toml && echo --config=mcp_servers.github.enabled=false)
codex exec ${off:+"$off"} "<브리프>" < /dev/null
```

- [ ] **Step 5: PR을 연다(betlab-master), 이슈 #14에 진행을 남긴다. 머지는 소유자 확인 뒤.**

## PR ② 견본 페이지 틀

### Task 8: `site/type.html`

**Files:**
- Create: `site/type.html`, `site/type.js`, `site/type.css`
- Modify: `site/index.html`(견본 페이지로 가는 글 링크, 화살표 없이), `tests/conftest.py`(페이지 경로 인자), `tests/test_type.py`(새)

**Interfaces:**
- 주소 인자: `t`(문장, 기본 견본 문장), `w`(굵기 S, 32~80, 기본 54), `cr`(0~100, 기본 100), `eb`(−10~16, 기본 4), `px`(글자 크기 CSS px, 8~400, 기본 64). 범위 밖은 끝값으로, 숫자가 아니면 기본값으로.
- 렌더: `@font-face`로 가변 WOFF2, `font-variation-settings`에 wght·CRNR·EBAR, opsz는 `font-optical-sizing: auto`(opsz = CSS px). 커닝·`calt`는 켜 둔다.
- 화면: 입력란, 조절 넷, 큰 견본(입력 글), 고정 견본(소문자 전체, 단어, 문장), 크기 줄(12·16·24·36·64·120 px). 그림 내려받기 없음. 편집 페이지와 같은 Shoelace·토큰을 쓴다.
- `window.betlabType = { ready: Promise, state }`(시험용).

- [ ] **Step 1: 실패하는 시험** — `test_query_roundtrip`(t·w·cr·eb·px가 입력과 주소에 반영), `test_clamps`(w=20 → 32, cr=500 → 100, px=abc → 64), `test_missing_glyphs_show_notdef`(t=ABC가 렌더되고 콘솔 오류 없음; Review Focus 5), `test_betlab_uses_logo_spacing`(견본의 betlab 폭 = 편집 페이지 내보내기 폭), `test_no_external_requests_or_console_errors`(chromium·webkit).
- [ ] **Step 2: 실패 확인 → Step 3: 페이지를 짓는다 → Step 4: 통과 → Step 5: 커밋** `feat: 서체 견본 페이지를 더한다`

### Task 9: 확인과 게시

- [ ] 견본 페이지를 로컬 미리보기에 띄워 소유자가 단어를 쳐 본다(주소를 준다). 바뀐 화면은 전후 캡처로.
- [ ] Codex 리뷰 → PR → 소유자 확인 → ①·② 머지 → Pages 게시 확인(공개 페이지의 WOFF2가 새 서체인지 글리프 순서로 확인).

## PR ③ 소문자 21자 (이슈 #14의 일관성 분석 뒤)

분석 결과로 치수가 정해지면 아래를 글자마다 같은 틀로 한다. 세부 Task는 그때 이 계획에 이어 쓴다.

- `reference.py`: 글자 규칙(설계 문서 표, S의 함수). 기준 구현과 대조하는 일회 측정(리포에 넣지 않는다).
- `contours.py`: 고정 구조 윤곽. `tests/test_contours.py`의 대조 시험을 글자 목록으로 넓힌다(IoU ≥ 0.995, Hausdorff ≤ 0.5, S 32~80 × opsz 마스터 × CRNR 0·50·100).
- `checks.py`: c 열림, s 속공간 둘, k·x 갈래, m 속공간, i·j 점과 줄기 사이. 못 미치는 곳은 작은 판에서 넓히고 설계 문서에 적는다.
- `build.py`: 내림(D = 117.8, 서체 −236) 세로 치수(OS/2 win·typo, hhea)를 정한다 — 편집 페이지의 워드마크 상자(0~730)와 따로.
- 커닝: 26자 + 로고 대체 글자 전체. S 54에서 38쌍 안팎인지 확인.
- 견본 페이지의 고정 견본을 26자로.
