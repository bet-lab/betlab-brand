#!/bin/sh
# Build the variable wordmark font into dist/font (betlabWordmarkDraft-VF.ttf and .woff2).
set -eu
cd "$(dirname "$0")/.."
uv run python -m betlab_font.build dist/font
