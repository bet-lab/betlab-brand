#!/bin/sh
# Build the editor page into site/: the font (WOFF2 for the preview, TTF for the harfbuzzjs export)
# into site/font and the logo files into site/logo. Both folders are generated and ignored by git.
set -eu
cd "$(dirname "$0")/.."
scripts/build_font.sh
scripts/export_logos.sh
mkdir -p site/font site/logo
cp dist/font/*.woff2 dist/font/*.ttf site/font/
cp dist/logo/* site/logo/
# Licence files people download with the font and logos; OFL.txt and LOGO.md at the repo root stay the single source.
mkdir -p site/license
cp OFL.txt LOGO.md site/license/
