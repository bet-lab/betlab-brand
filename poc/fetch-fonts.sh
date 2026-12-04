#!/usr/bin/env bash
# PoC에 쓰는 서체를 poc/fonts/ 에 내려받는다(git이 무시하는 폴더).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; dst="$here/fonts"; mkdir -p "$dst/comfortaa"
curl -fsSL --retry 3 -o "$dst/comfortaa/Comfortaa-wght.ttf" 'https://github.com/google/fonts/raw/main/ofl/comfortaa/Comfortaa%5Bwght%5D.ttf'
curl -fsSL --retry 3 -o "$dst/comfortaa/OFL.txt" 'https://raw.githubusercontent.com/google/fonts/main/ofl/comfortaa/OFL.txt'
# Limn Sans 1.002 (견본 3~5에서 비교용)
tmp="$(mktemp -d)"; trap 'rm -rf "${tmp:?}"' EXIT
curl -fsSL --retry 3 -o "$tmp/limn.zip" 'https://github.com/dartworklabs/limn-sans/releases/download/v1.002/LimnSans-1.002.zip'
unzip -q -o "$tmp/limn.zip" -d "$tmp/limn"
find "$tmp/limn" -name 'LimnSans-*.woff2' -exec cp {} "$dst/" \;
echo "fonts ready in $dst"
mkdir -p "$dst/poiret"
curl -fsSL --retry 3 -o "$dst/poiret/PoiretOne-Regular.ttf" 'https://github.com/google/fonts/raw/main/ofl/poiretone/PoiretOne-Regular.ttf'
curl -fsSL --retry 3 -o "$dst/poiret/OFL.txt" 'https://raw.githubusercontent.com/google/fonts/main/ofl/poiretone/OFL.txt'
