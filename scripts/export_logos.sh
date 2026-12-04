#!/bin/sh
# Export the wordmark SVG/PNG and favicon placeholders into dist/logo. Needs dist/font (scripts/build_font.sh).
set -eu
cd "$(dirname "$0")/.."
uv run python -m betlab_font.export dist/logo
uv run python -m betlab_font.export --paths dist/paths
