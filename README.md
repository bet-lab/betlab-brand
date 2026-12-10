# betlab-brand

전남대학교 건축학부 Building Energy Technology lab(betlab)의 워드마크 서체, 연구실 로고, 브랜드 파일을 만들고 관리한다.
홈페이지(`bet-lab.github.io`), 발표, 포스터, 논문, GitHub 프로필에서 이 리포가 내놓은 파일을 가져다 쓴다.

## 현재 상태

- 디자인을 정하는 단계다. 정한 것과 남은 것은 [설계 문서](docs/superpowers/specs/2026-12-04-betlab-brand-design.md)에 있다.
- 워드마크는 옛 로고의 글자를 규칙으로 다시 지은 시스템 서체로 만든다(굵기 축 S 32~80, 편집 페이지는 S 44~70, 작은 크기 판).
- 정사각형 틀에서 그린 연구실 심볼은 보류했다.
- 워드마크 서체(가변 판과 기본 굵기 정적 판), 로고 파일, 편집 페이지가 생겼다. 기본 굵기는 S 54로 정했다. 서체 이름은 betlab Sans로 정했다(2026-12-05). 소문자 a~z, 숫자 0~9(고정폭 숫자는 `tnum`), ASCII 문장부호·기호 32자와 문장부호 10자(`’ ‘ ” “ – — … · × °`, 2026-12-10)가 들었고, 대문자가 다음이다(이슈 #14, [숫자·문장부호 설계](docs/superpowers/specs/2026-12-06-betlab-sans-figures-punctuation-design.md)). 로고 e의 아래 획은 가로줄 아래로 말려 올라가고, 끝을 획에 수직으로 자른다(2026-12-10 소유자 결정, 2026-12-05의 수평 팔을 대신한다). 라이선스는 서체 OFL 1.1·로고 사용 지침·코드 MIT로 정했다(2026-12-05). 로고 색은 먹색(밝은 바탕)과 흰색(어두운 바탕) 두 가지로 정했다(2026-12-05, 대표색은 따로 두지 않는다). 한글 병기는 하지 않는다(2026-12-05).

## 폴더

| 경로 | 내용 |
| --- | --- |
| `docs/superpowers/specs/` | 설계 문서 |
| `src/` | 서체 소스(윤곽·굵기 축 정의)와 빌드 코드 |
| `tests/` | 서체·내보내기·편집 페이지 시험(pytest, Playwright chromium·webkit) |
| `scripts/` | `build_font.sh`, `export_logos.sh`, `build_site.sh` |
| `site/` | 워드마크 편집 페이지(아래 「편집 페이지」)와 서체 견본 페이지(`type.html`, 아래 「서체 견본 페이지」). `scripts/build_site.sh`가 `site/font/`·`site/logo/`를 채운다 |
| `poc/tools/` | 디자인 결정을 위해 만든 PoC 스크립트(Python, fontTools·skia-pathops) |
| `poc/sheets/` | 초기 견본 페이지(대소문자 구성, 서체, 굵기, 쓰임) |

## 만들고 시험하기

```sh
uv sync --locked
uv run playwright install chromium webkit   # 처음 한 번
uv run pytest -n auto                       # 서체·내보내기·편집 페이지 시험(서체는 한 번 빌드해 워커들이 나눠 쓴다)
scripts/build_site.sh                       # dist/ 와 site/font·site/logo 를 채운다
```

서체 빌드의 대부분은 커닝 계산이다. 이 계산은 쓸 수 있는 CPU 수만큼 프로세스를 띄워 나눠 돈다. pytest-xdist 워커 안에서는 다른 워커와 코어를 다투지 않게 기본으로 한 프로세스에서 돈다. `BETLAB_FONT_JOBS`를 주면 이 둘보다 앞서 그 수를 쓴다(`1`이면 한 프로세스에서). 프로세스는 spawn으로 띄워 워커가 메인 스크립트를 다시 불러오므로, 서체나 커닝 표를 계산하는 `betlab_font.build`의 함수(`build_variable`·`write_masters`·`master`·`features`·`kern_pairs`·`kern_value`·`fill_kern_tables` 등, 이 모듈 밖에서 커닝 표를 부르는 길도 모두)를 부르는 스크립트는 `if __name__ == "__main__":` 아래에서 불러야 한다. 그럴 수 없으면 `BETLAB_FONT_JOBS=1`로 한 프로세스에서 돌린다(`fill_kern_tables`에 수를 직접 넘기면 그 수가 앞서므로 `jobs=1`). 표준 입력으로 넘긴 스크립트(`python -`)는 워커가 다시 불러올 파일이 없어, 무엇을 주든 한 프로세스에서 돈다. 결과는 프로세스 수와 무관하게 같다. 커닝 표를 계산하는 시험(`kern_tables` 표시)은 그 계산을 프로세스마다 새로 하므로, CI처럼 나눠 돌리면 빠르다. `scripts/build_site.sh`를 방금 돌렸다면 서체도 다시 빌드하지 않는다(`BETLAB_FONT_DIR`에는 이 checkout의 지금 코드로 만든 빌드만 준다).

```sh
scripts/build_site.sh
BETLAB_FONT_DIR=dist/font uv run pytest -n auto -m "not kern_tables"
uv run pytest -m kern_tables                # 서체를 직접 빌드해 커닝 표를 한 번만 계산한다
```

편집 페이지는 HTTP로 띄워야 열린다(`index.html`을 파일로 바로 열면 서체와 harfbuzzjs를 불러오지 못한다).

```sh
scripts/build_site.sh && uv run python -m http.server -d site -b 127.0.0.1 8000
```

## 편집 페이지

워드마크를 고쳐 보고 파일로 받는 페이지다. 설정은 모두 주소(URL)에 남아 링크로 그대로 나눌 수 있다.

- **글자**: 굵기 S 44~70(바로 고르기: 가볍게 S 44, 기본 S 54, 옛 로고 S 64), 자간(−40~120, 글자 사이마다 더하는 폰트 단위), 모서리 0~100(0 각지게, 100 둥글게), e 가로줄 −10~+16(기본 +4, 음수는 아래로·양수는 위로, 그림 단위).
- **색**: 글자색 프리셋(먹색 `#17181b`, 검정, 회색, 흰색, 남색, 청록)과 미리보기 바탕색 프리셋(흰색, 연회색, 짙은 남색, 검정), 색 고르개와 16진수 입력. 미리보기 바탕은 흰색이 기본이다. 글자색과 바탕색이 거의 같으면 미리보기의 글자에 가는 윤곽을 두르고 알림과 「글자색 바꾸기」를 보인다.
- **크기**: 크기 판(자동·작은 판·보통 판)과 미리보기 높이·자동 맞춤. 자동은 미리보기 높이로 판을 고르고(워드마크 높이 24 px 이하 작은 판, 41 px 이상 보통 판), 작은 판·보통 판을 고르면 미리보기·24·14 px 견본·내려받기 모두 그 판으로 그린다. 자동일 때 내려받는 파일은 보통 판이다.
- **내려받기**: SVG, PNG(높이 256·512·1024·2048 px 또는 16~4096 px 직접 입력), SVG 코드 복사, PNG 복사(모두 지금 굵기·자간·모서리·e 가로줄로), 아이콘 묶음 ZIP(b와 점으로 된 정사각형 표시 — `logo/favicon-*.png`와 같은 그림을 지금 굵기·모서리·글자색으로 — 16·32·512 px PNG, 180 px `apple-touch-icon.png`, SVG). **내려받거나 복사하는 파일은 모두 바탕 없이 투명하다.** 바탕색은 미리보기에만 쓰인다.
- **그 밖**: 링크 복사, 처음 값으로.

주소의 값: `w`(굵기 S), `ls`(자간), `cr`(모서리), `eb`(e 가로줄, 기본 4), `fg`·`bg`(16진수 색, `bg` 기본 `ffffff`), `cut`(`small`·`normal`, 없으면 자동), `png`(PNG 높이, 기본 512), `size`(미리보기 높이, 없으면 자동 맞춤). 범위를 벗어난 값은 가장 가까운 끝값으로, 읽을 수 없는 값은 기본값으로 바뀐다.

## 서체 견본 페이지

`type.html`은 betlab Sans로 글을 쳐 보는 페이지다. 편집 페이지와 달리 그림을 내려받지 않고, 서체 파일(가변 TTF·WOFF2, 기본 굵기 S 54 TTF)과 라이선스로 가는 링크를 둔다.

- **글자**: 굵기 S 32~80(바로 고르기 S 44·54·64), 모서리 0~100, e 가로줄 −10~+16.
- **크기**: 글자 크기 12~240 px. 크기 축(opsz)은 글자 크기를 따라간다(33 px 이하 작은 판, 56 px 이상 보통 판).
- **견본**: 친 글을 큰 크기와 12·16·24·36·64·120 px로 보이고, 서체에 들어 있는 글자와 그 글자로만 된 단어·문장을 보인다. 커닝과 `calt`가 켜져 있어 betlab을 치면 로고 배치로 보인다. 표처럼 자릿수를 맞추려면 CSS `font-variant-numeric: tabular-nums`(`tnum`)를 쓴다.

주소의 값: `t`(글, 처음 글이면 생략), `w`(굵기 S), `cr`(모서리), `eb`(e 가로줄), `px`(글자 크기). 범위를 벗어난 값은 가장 가까운 끝값으로, 읽을 수 없는 값은 기본값으로 바뀐다. 글은 500자까지다.

GitHub Actions(`.github/workflows/build.yml`)는 PR과 `main` push마다 서체·로고·`site/`를 빌드하고, 그 빌드로 시험한다. 커닝 표를 계산하는 시험(`kern_tables` 표시)은 서체를 직접 빌드하는 `kern-tables` 잡에서 나란히 돈다. 서체와 로고 파일은 `betlab-wordmark` 아티팩트(`dist/font/`, `dist/logo/`, 모핑용 글자별 경로 데이터 `dist/paths/betlab-paths.json`, 무게·모서리·e 가로줄 상태별 경로)로 받을 수 있다. `main`에서 도는 실행은 자기가 빌드·시험한 `site/`만 GitHub Pages로 게시하고, 차례가 왔을 때 `main`에 더 새 커밋이 있으면 배포 잡에 들어가기 전에(기다리다 새 커밋이 오면 그 배포를 실패로 남기고) `main` 최신으로 워크플로를 다시 돌려 결국 시험을 통과한 최신이 게시되는데, 저장소 설정에서 Pages를 켠 뒤에야 게시가 된다.

## 게시되는 파일

GitHub Pages 뿌리 기준 경로다.

| 경로 | 내용 |
| --- | --- |
| `index.html` | 워드마크 편집 페이지 |
| `font/betlabSans-VF.woff2`, `font/betlabSans-VF.ttf` | 가변 서체(굵기 `wght` 320~800, 크기 `opsz` 16~56 — CSS font-size px, 56부터 보통 판, 모서리 `CRNR` 0~100 — 100은 지금의 둥근 모서리, 0은 날카롭게 자른 모서리, e 가로줄 높이 `EBAR` −10~16 — 원래 높이에서 그림 단위로 e 가로줄을 올리고(+) 내린다(−), 기본 +4) |
| `font/betlabSans-S54.woff2`, `font/betlabSans-S54.ttf` | 기본 굵기(S 54, 보통 판) 정적 서체 |
| `logo/betlab-wordmark-light.svg`, `logo/betlab-wordmark-light.png` | 먹색(#17181b) 워드마크, 바탕 투명. 흰 바탕이나 밝은 화면에 놓는다 |
| `logo/betlab-wordmark-dark.svg`, `logo/betlab-wordmark-dark.png` | 흰색(#ffffff) 워드마크, 바탕 투명. 어두운 바탕에 놓는다 |
| `logo/favicon-16.png`, `logo/favicon-32.png` | 파비콘 자리표시 |

로고 색은 이 두 가지다. 대표색은 따로 두지 않으며, 편집 페이지에서 고르는 다른 글자색은 같은 워드마크의 변형이다. 로고 파일과 편집 페이지에서 내려받는 파일은 모두 바탕 없이 투명하다.

가변 서체의 기본값은 마스터에 맞춰 굵기 640(S 64)이고, 로고와 편집 페이지의 기본은 S 54다. 서체를 웹에 넣을 때는 `font-weight: 540`을 주거나 S54 정적 파일을 쓴다.

크기 축은 워드마크 높이 24 px(font-size 32.88)까지 작은 판이고, 41 px(font-size 56)부터 보통 판이다. 작은 판은 글자 사이를 화면에서 1.3 px 이상으로 넓힌다(로고 간격은 높이 18 px 아래에서 넓어진다). 본문 간격의 최소 거리도 작은 판에서 1.3 px이고, 그 사이 전환 구간에서 보통 판 값으로 서서히 줄어든다. e의 틈은 끝의 중심선에서 잰 값(끝 중심선의 위끝에서 가로줄 아랫변까지)이 글자 사이와 같아서 높이 18.25 px 아래에서 함께 넓어진다. 틈은 아래 속공간의 2/3를 넘지 않지만, 작은 판에서는 그 상한보다 1 px를 먼저 지킨다(속공간의 0.995까지; 그러면 끝은 0.5 px도 안 되게 오르고, e는 옛 수평 팔에 가까워진다). 서체는 크기 마스터 사이를 선형으로 섞으므로 글자 사이와 e의 틈이 높이 24 px 마스터까지 조금씩 달라진다. 획에 수직으로 자른 끝의 안쪽 모서리는 그보다 낮아, 실제로 보이는 가장 좁은 흰 공간은 더 넓다(S 54 보통 판에서 26 대신 30.6, 둥근 모서리 34.6). 로고 파일은 보통 판(opsz 56)이다.

세로 치수는 위 730, 아래 −265(서체 단위, UPM 1000)다. 소문자의 내림(g·j·p·q·y)까지 들어가는 줄 상자이고, 여러 줄을 칠 때 줄 높이 'normal'은 0.995em이다. 로고와 편집 페이지의 워드마크 상자는 위 730에서 기준선까지다.

둥근 획은 선을 위아래로 같은 만큼 넘는다(2026-12-10 소유자 결정): o·c·e의 둥근 획은 x높이 530 위로 9, 기준선 아래로 9(−9 ~ 539)이고, 둥근 바닥이 곧은 밑변으로 이어지는 a·g는 고리가 기준선에 서서 위로만 9 넘는다(0 ~ 539). 숫자와 기호는 둥근 끝만 넘는다: 둥근 위는 숫자 높이 680 위로 9, 둥근 밑은 기준선 아래로 9다(0·3·8·%·&는 위아래, 2·9·?는 위만, 5·6은 밑만, @·°는 위 끝을 689에 맞춘다). 줄기 끝·가로획처럼 곧은 끝은 선 위에 그대로 있다(a의 줄기 발, 2·9의 밑, 5·6의 윗변). 그래서 로고 파일(SVG·PNG)과 편집 페이지에서 내려받는 그림의 틀은 워드마크 상자에 e가 기준선 아래로 내려간 9를 더한 0~739다. t·f 가로획은 다른 가로획과 같은 두께(0.92·H, S 54에서 99·100 서체 단위)다.

본문 간격: 글자마다 x높이 안 옆면 흰 공간을 깊이 20까지 잰다. 소문자는 그 흰 공간의 60 %만 맞추고 나머지는 소문자 평균으로 둔다. 그래서 둥근 어깨(n·u) 옆이 덜 벌어지고 본문 밀도는 그대로다. 숫자·기호는 흰 공간을 다 맞추되 옆 간격을 h/2보다 줄이지 않는다. 잉크 사이가 0.6·G(15.6 그림 단위)보다 가까운 쌍만 커닝으로 띄운다(작은 판은 1.3 px). 글자·숫자 뒤의 `.` `,` `:` `;` `-`는 n 뒤보다 먼 만큼의 절반을 커닝으로 좁힌다(r. f. v. 7. k- 같은 받침 없는 글자 뒤). 모두 그 모서리(CRNR) 값의 윤곽으로 잰다(2026-12-10 개정, 소문자 설계 문서 「간격」). 로고 글자 b·e·t·l·a에는 로고 간격을 가진 대체 글자(`b.logo` 등)가 따로 있어, 본문에 betlab을 치면 `calt`가 그 글자로 바꿔 로고와 같은 배치가 된다. 로고 파일·편집 페이지·경로 데이터는 이 대체 글자를 쓴다.

e 가로줄은 원래 높이보다 그림 단위 4만큼 올린 것이 기본이다(서체 기본값 `EBAR` 4, 로고 파일·S54 정적 판·경로 데이터의 기본 상태). 축은 −10(아래)~16(위)이고, 편집 페이지의 굵기 상한 S 70까지는 e 위·아래 속공간이 모두 0.45·S 이상이다. 서체는 S 80까지 그리지만 S 72에서 −10이면 e 아래 속공간이, S 80에서 16이면 위 속공간도 그 기준 아래로 줄어든다. 가장 작은 크기에서는 가로줄이 낮을수록 e의 틈이 좁다. 작은 판은 e의 틈을 1 px 이상으로 지키고, S 70까지는 모든 가로줄 값에서 지킨다. 그보다 굵고 가로줄이 낮으면 1 px 아래 칸이 남는다. −10에서는 아래 속공간 자체가 1 px 남짓이고, 서체는 가로줄 소스(−10·−2) 사이와 크기 마스터 사이를 직선으로 섞어 그 칸이 조금 넓다. 그 칸은 모두 S 70 초과, 가로줄 약 −2.5 이하, 높이 약 16 px 이하 안에 있다(가로줄이 높거나 크기가 클수록 더 굵어야 1 px 아래로 내려간다). 가장 좁은 곳은 S 80, −10, 높이 11.68 px의 0.85 px다(높이 12 px에서 S 73 0.99 px, S 80 0.86 px). 수평 팔 e의 칸도 S 72.8 이상, −5.25 이하, 높이 13.75 px 이하 안에 있었다.

## PoC 다시 만들기

```sh
poc/fetch-fonts.sh                       # Comfortaa, Limn Sans를 poc/fonts/ 에 받는다
uv run --with fonttools --with skia-pathops python poc/tools/make_wordmarks.py
uv run --with fonttools --with skia-pathops python poc/tools/poc_compare.py
```

스크립트는 `poc/site/`에 HTML 페이지를, `poc/` 아래에 중간 JSON을 만든다(둘 다 git이 무시한다).
`systematic.py`는 옛 로고 글자를 규칙(획 굵기·반지름·간격)으로 다시 짓는 생성기다. 옛 로고와 겹쳐 맞추는 검증에는 원본 그림이 필요하다(리포에 넣지 않음).
`poc_symbols3.py`·`poc_symbols4.py`는 `poc/site/symbols2.html`의 스타일을 다시 쓰므로 `poc_symbols2.py`를 먼저 돌린다.

## 라이선스

| 대상 | 라이선스 | 파일 |
| --- | --- | --- |
| 서체 betlab Sans (`dist/`·`site/font/`의 서체 파일) | SIL Open Font License 1.1, 예약 글꼴 이름 "betlab" | [`OFL.txt`](OFL.txt) |
| 로고 파일 (워드마크·파비콘·아이콘, 편집 페이지에서 내보낸 그림) | 오픈 라이선스 아님, 사용 지침 | [`LOGO.md`](LOGO.md) |
| 코드 (`src/`·`scripts/`·`tests/`·`site/`의 편집·견본 페이지 코드·`poc/` 도구) | MIT | [`LICENSE`](LICENSE) |
| 외부 코드 (`site/vendor/`) | 각자의 라이선스 | `site/vendor/harfbuzzjs/LICENSE`, `site/vendor/shoelace/LICENSE.md`, `site/vendor/shoelace/THIRD_PARTY_LICENSES.md` |

- 워드마크 서체는 다른 서체의 윤곽 데이터를 쓰지 않고 잰 치수와 규칙으로 새로 그린다.
- 편집 페이지에 넣은 harfbuzzjs 1.6.4(`site/vendor/harfbuzzjs/`)와 Shoelace 2.20.1의 컴포넌트 다섯(`site/vendor/shoelace/`, 약 240 KB)은 MIT 라이선스다. Shoelace 묶음 안에는 Lit(lit-html·lit-element·@lit/reactive-element, BSD-3-Clause), @floating-ui/core·dom·utils(MIT), @shoelace-style/localize(MIT), composed-offset-position(MIT)이 함께 들어 있어, 각 라이선스 전문과 저작권 표시를 `site/vendor/shoelace/THIRD_PARTY_LICENSES.md`에 둔다.
- PoC 비교에 쓰는 Comfortaa·Poiret One·Limn Sans는 각자의 OFL 1.1을 따르며, `poc/fetch-fonts.sh`로 받아 쓰고 리포에 넣지 않는다.
