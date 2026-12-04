# betlab-brand

전남대학교 건축학부 Building Energy Technology lab(betlab)의 워드마크 서체, 연구실 로고, 브랜드 파일을 만들고 관리한다.
홈페이지(`bet-lab.github.io`), 발표, 포스터, 논문, GitHub 프로필에서 이 리포가 내놓은 파일을 가져다 쓴다.

## 현재 상태

- 디자인을 정하는 단계다. 정한 것과 남은 것은 [설계 문서](docs/superpowers/specs/2026-12-04-betlab-brand-design.md)에 있다.
- 워드마크는 옛 로고의 글자를 규칙으로 다시 지은 시스템 서체로 만든다(굵기 축 S 32~80, 작은 크기 판).
- 정사각형 틀에서 그린 연구실 심볼은 보류했다.

## 폴더

| 경로 | 내용 |
| --- | --- |
| `docs/superpowers/specs/` | 설계 문서 |
| `src/` | 서체 소스(윤곽·굵기 축 정의)와 빌드 코드 |
| `tests/` | 서체·내보내기·편집 페이지 시험(pytest, Playwright chromium·webkit) |
| `scripts/` | `build_font.sh`, `export_logos.sh`, `build_site.sh` |
| `site/` | 워드마크 편집 페이지(굵기·색·크기 미리보기, SVG·PNG 내려받기). `scripts/build_site.sh`가 `site/font/`·`site/logo/`를 채운다 |
| `poc/tools/` | 디자인 결정을 위해 만든 PoC 스크립트(Python, fontTools·skia-pathops) |
| `poc/sheets/` | 초기 견본 페이지(대소문자 구성, 서체, 굵기, 쓰임) |

## 만들고 시험하기

```sh
uv sync --locked
uv run playwright install chromium webkit   # 처음 한 번
uv run pytest                               # 서체·내보내기·편집 페이지 시험
scripts/build_site.sh                       # dist/ 와 site/font·site/logo 를 채운다
```

GitHub Actions(`.github/workflows/build.yml`)는 PR과 `main` push마다 같은 순서로 시험하고 빌드한다. 서체와 로고 파일은 `betlab-wordmark` 아티팩트(`dist/font/`, `dist/logo/`)로 받을 수 있다. `main`에 push하면 `site/`를 GitHub Pages로 게시하는 단계가 따라 도는데, 저장소 설정에서 Pages를 켠 뒤에야 게시가 된다.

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

- 워드마크 서체는 다른 서체의 윤곽 데이터를 쓰지 않고 잰 치수와 규칙으로 새로 그린다. 서체와 로고 파일의 라이선스는 아직 정하지 않았다.
- 편집 페이지에 넣은 harfbuzzjs 1.6.4는 MIT 라이선스다(`site/vendor/harfbuzzjs/`).
- PoC 비교에 쓰는 Comfortaa·Poiret One·Limn Sans는 각자의 OFL 1.1을 따르며, `poc/fetch-fonts.sh`로 받아 쓰고 리포에 넣지 않는다.
