"""Logo files from the variable wordmark font: SVG (outlines, y flipped upright) and PNG (Chromium).

The wordmark box is exactly y 0..730 in font units (ascender 730, descender 0); the viewBox width is
the word's total advance, sidebearings included. The font has no kerning, so laying glyphs out by hmtx
advances is what a shaper would do.

Usage: python -m betlab_font.export OUT_DIR   (needs dist/font/ from betlab_font.build)
"""
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

DEFAULT_FONT = Path(__file__).resolve().parents[2] / "dist/font/betlabWordmarkDraft-VF.ttf"
HEIGHT = 730  # wordmark box height in font units
OPSZ_RANGE = (16, 33)

# Placeholder colours and weight: open decisions of the user, kept in one place.
FG_LIGHT_BG = "#17181b"  # ink on light backgrounds
FG_DARK_BG = "#ffffff"  # ink on dark backgrounds
LOGO_S, LOGO_FS = 56, 33  # default weight (stroke thickness S) and size of the logo files
LOGO_PNG_HEIGHT = 256
FAVICON_FG = FG_LIGHT_BG
FAVICON_SIZES = (16, 32)
FAVICON_PAD = 0.08  # share of the canvas left empty on each side
FAVICON_GAP = 0.5  # b-to-dot gap, in dot diameters


@lru_cache(maxsize=None)
def _instance(font: Path, wght: float, opsz: float) -> TTFont:
    return instancer.instantiateVariableFont(TTFont(font), {"wght": wght, "opsz": opsz})


def _opsz(font_size: float) -> float:
    return min(max(font_size, OPSZ_RANGE[0]), OPSZ_RANGE[1])


def _glyph_path(font: TTFont, name: str, x: float, y: float = 0) -> str:
    """Outline of glyph `name` with its origin at x, y flipped so the SVG is upright: the y 0..730 box
    lands on SVG y = y..y + 730."""
    glyphs = font.getGlyphSet()
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:g}")
    glyphs[name].draw(TransformPen(pen, (1, 0, 0, -1, x, HEIGHT + y)))
    return pen.getCommands()


def _svg(width: float, height: float, body: str, bg: str | None) -> str:
    rect = f'<rect width="{width:g}" height="{height:g}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}">'
            f'{rect}{body}</svg>\n')


def wordmark_svg(S: float, fs: float, fg: str = FG_LIGHT_BG, bg: str | None = None,
                 font: Path | None = None) -> str:
    """The word "betlab" at stroke thickness S and CSS font-size fs (px); transparent unless bg is given."""
    ttf = _instance(Path(font or DEFAULT_FONT), 10 * S, _opsz(fs))
    cmap, hmtx = ttf.getBestCmap(), ttf["hmtx"]
    x, paths = 0, []
    for ch in "betlab":
        name = cmap[ord(ch)]
        paths.append(f'<path fill="{fg}" d="{_glyph_path(ttf, name, x)}"/>')
        x += hmtx[name][0]
    return _svg(x, HEIGHT, "".join(paths), bg)


def png(svg: str, height_px: int) -> bytes:
    """Render `svg` with headless Chromium at exactly height_px tall (width proportional), transparent ground."""
    from playwright.sync_api import sync_playwright

    w, h = [float(v) for v in re.search(r'viewBox="[\d.\-e]+ [\d.\-e]+ ([\d.\-e]+) ([\d.\-e]+)"', svg).groups()]
    width = max(1, math.ceil(height_px * w / h))
    html = (f"<style>html,body{{margin:0;background:transparent}}"
            f"svg{{display:block;width:{width}px;height:{height_px}px}}</style>{svg}")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": width, "height": height_px})
            page.set_content(html)
            return page.screenshot(omit_background=True,
                                   clip={"x": 0, "y": 0, "width": width, "height": height_px})
        finally:
            browser.close()


def favicon_svg(size: int, fg: str = FAVICON_FG, S: float = LOGO_S, font: Path | None = None) -> str:
    """Placeholder mark on a square canvas: the b glyph, then a round dot (diameter = stroke, on the
    baseline), centred. The small cut is picked from the b's height in px at `size`."""
    path = Path(font or DEFAULT_FONT)
    dot = 2 * S  # stroke thickness in font units

    def layout(opsz: float):
        ttf = _instance(path, 10 * S, opsz)
        pen = BoundsPen(ttf.getGlyphSet())
        ttf.getGlyphSet()["b"].draw(pen)
        x0, _, x1, _ = pen.bounds
        content = (x1 - x0) + FAVICON_GAP * dot + dot
        return ttf, x0, content, max(content, HEIGHT) / (1 - 2 * FAVICON_PAD)

    side = layout(OPSZ_RANGE[1])[3]
    ttf, x0, content, side = layout(_opsz(size * HEIGHT / side / (HEIGHT / 1000)))
    left = (side - content) / 2
    top = (side - HEIGHT) / 2
    body = (f'<path fill="{fg}" d="{_glyph_path(ttf, "b", left - x0, top)}"/>'
            f'<circle fill="{fg}" cx="{left + content - dot / 2:g}" cy="{top + HEIGHT - dot / 2:g}" r="{dot / 2:g}"/>')
    return _svg(side, side, body, None)


def favicon(size: int, font: Path | None = None) -> bytes:
    return png(favicon_svg(size, font=font), size)


def export_logos(out_dir: Path, font: Path | None = None) -> list[Path]:
    """Write the logo set into out_dir; return the files."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, fg in (("light", FG_LIGHT_BG), ("dark", FG_DARK_BG)):
        svg = wordmark_svg(LOGO_S, LOGO_FS, fg, font=font)
        for suffix, data in ((".svg", svg.encode()), (".png", png(svg, LOGO_PNG_HEIGHT))):
            path = out_dir / f"betlab-wordmark-{name}{suffix}"
            path.write_bytes(data)
            written.append(path)
    for size in FAVICON_SIZES:
        path = out_dir / f"favicon-{size}.png"
        path.write_bytes(favicon(size, font=font))
        written.append(path)
    return written


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m betlab_font.export OUT_DIR")
    for path in export_logos(Path(sys.argv[1])):
        print(path)
