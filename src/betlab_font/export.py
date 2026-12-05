"""Logo files from the variable wordmark font: SVG (outlines, y flipped upright) and PNG (Chromium).

The wordmark box is exactly y 0..730 in font units (ascender 730, descender 0); the viewBox width is
the word's total advance, sidebearings included. The font has no kerning, so laying glyphs out by hmtx
advances is what a shaper would do.

Usage: python -m betlab_font.export OUT_DIR   (needs dist/font/ from betlab_font.build)
       python -m betlab_font.export --paths OUT_DIR   (betlab-paths.json; no font needed)
"""
import json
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

from . import reference
from .contours import glyph_contours

DEFAULT_FONT = Path(__file__).resolve().parents[2] / "dist/font/betlabSans-VF.ttf"
HEIGHT = 730  # wordmark box height in font units
OPSZ_RANGE = (16, reference.NORMAL_FS)  # font-size 56 and up: the normal cut

# Logo colours and weight, kept in one place. The colours are the only standard ones (owner decision 2026-12-05:
# no separate brand colour; other editor colours are variations). Every logo file has a transparent background.
FG_LIGHT_BG = "#17181b"  # ink on light backgrounds
FG_DARK_BG = "#ffffff"  # ink on dark backgrounds
LOGO_S, LOGO_FS = 54, reference.NORMAL_FS  # default weight (stroke thickness S, owner decision 2026-12-04) and size
# of the logo files: the normal cut (opsz 56)
LOGO_EBAR = 4  # e bar of the logo files, the static instance and the font default: 4 drawing units up (2026-12-05)
LOGO_PNG_HEIGHT = 256
FAVICON_FG = FG_LIGHT_BG
FAVICON_SIZES = (16, 32)
FAVICON_PAD = 0.08  # share of the canvas left empty on each side
FAVICON_GAP = 0.5  # b-to-dot gap, in dot diameters


CORNER_DEFAULT = 100  # CRNR of the logo files and the default everywhere: the full rounded corners
# Optional axes, (tag, name in errors, keyword, default): a font without one (an instance pinned at its
# default) can draw only that default.
_OPTIONAL_AXES = (("CRNR", "corner", "corner", CORNER_DEFAULT), ("EBAR", "e bar", "ebar", LOGO_EBAR))


@lru_cache(maxsize=None)
def _instance(font: Path, wght: float, opsz: float, corner: float = CORNER_DEFAULT,
              ebar: float = LOGO_EBAR) -> TTFont:
    ttf = TTFont(font)
    location = {"wght": wght, "opsz": opsz}
    tags = {a.axisTag for a in ttf["fvar"].axes}
    for (tag, what, key, default), value in zip(_OPTIONAL_AXES, (corner, ebar)):
        if tag in tags:
            location[tag] = value
        elif value != default:
            raise ValueError(f"{Path(font).name} has no {what} axis ({tag}), so {key}={value:g} cannot be drawn")
    return instancer.instantiateVariableFont(ttf, location)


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
                 font: Path | None = None, tracking: float = 0, corner: float = CORNER_DEFAULT,
                 ebar: float = LOGO_EBAR) -> str:
    """The word "betlab" at stroke thickness S and CSS font-size fs (px); transparent unless bg is given.
    `tracking` (font units) is added to every gap between letters, not after the last one. `corner` is the
    CRNR axis value: 100 = rounded corners (the logo files), 0 = sharp. `ebar` is the EBAR value: the e bar
    moved up from its original height, drawing units, -10..16, LOGO_EBAR (4) in the logo files. A font without
    one of these axes draws only its default value."""
    ttf = _instance(Path(font or DEFAULT_FONT), 10 * S, _opsz(fs), corner, ebar)
    cmap, hmtx = ttf.getBestCmap(), ttf["hmtx"]
    x, paths = 0, []
    for ch in "betlab":
        name = cmap[ord(ch)]
        paths.append(f'<path fill="{fg}" d="{_glyph_path(ttf, name, x)}"/>')
        x += hmtx[name][0] + tracking
    return _svg(x - tracking, HEIGHT, "".join(paths), bg)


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
        svg = wordmark_svg(LOGO_S, LOGO_FS, fg, font=font, ebar=LOGO_EBAR)
        for suffix, data in ((".svg", svg.encode()), (".png", png(svg, LOGO_PNG_HEIGHT))):
            path = out_dir / f"betlab-wordmark-{name}{suffix}"
            path.write_bytes(data)
            written.append(path)
    for size in FAVICON_SIZES:
        path = out_dir / f"favicon-{size}.png"
        path.write_bytes(favicon(size, font=font))
        written.append(path)
    return written


# Path data for morphing: per-glyph outlines whose command structure is identical in every state.
# Every state carries its CRNR value (`corner`, round = CRNR / 100) and its EBAR value (`ebar`): the weight
# states are fully rounded (CRNR 100) with the logo's e bar (LOGO_EBAR), plus normal-cut corner states S 32/56/80
# at CRNR 0 and 50 and e bar states S 56 at EBAR -10 and 16 (the axis ends). Command structure is identical in all.
# The small-cut weights S 32/48/64/80 (the font's e sources at every small height) plus, where inside 32-80, the
# slot branch weight S_b(h) = build.kink_s(h) (S 54.92 h 24, 59.91 h 22, 65.90 h 20, 73.23 h 18) sit at the font's opsz masters: font-size 16 (h 11.68), h 16, 18, 20, 22 and 24
# (the e-only sources at h 18/20/22 follow the e slot's branch inside 16-24 px)
# (opsz 16 / 0.73 and 24 / 0.73, rounded to 4 decimals in the JSON) and the normal cut at 56. Between h 24 and 56
# the e slot shrinks linearly in font-size, so linear interpolation in opsz between those two states is exact;
# without the h 16 and h 24 states, interpolating 16 to 56 made the e slot 54.56 font units at S 32, h 24
# (the rule then: 39.54) and shrank the letter gap through the transition.
PATH_SCALE = 2  # drawing units -> font units (build.FONT_SCALE)
PATH_SMALL_OPSZ = ((16, 0.73 * 16),) + tuple((round(h / 0.73, 4), h) for h in (16, 18, 20, 22, 24))  # (opsz, opsz_h)


def small_weights(opsz_h: float) -> tuple[float, ...]:
    """Weight stations of the small-cut states at height opsz_h: the font's e sources there (S 32, 48, 64, 80)
    plus the slot branch weight build.kink_s(h) where it lies inside the axis, in order (4 decimals)."""
    stations = {32, 48, 64, 80}
    from . import build  # lazy: build imports this module's constants
    k = build.kink_s(opsz_h)
    if build.E_WEIGHTS[0] < k < build.E_WEIGHTS[-1]:
        stations.add(round(k, 4))
    return tuple(sorted(stations))


def path_states() -> tuple:
    """(S, opsz, opsz_h, CRNR, EBAR) of every state."""
    return tuple((S, 56, None, 100, LOGO_EBAR) for S in (32, 48, 56, 64, 72, 80)) + \
        tuple((S, opsz, opsz_h, 100, LOGO_EBAR) for opsz, opsz_h in PATH_SMALL_OPSZ for S in small_weights(opsz_h)) + \
        tuple((S, 56, None, c, LOGO_EBAR) for c in (0, 50) for S in (32, 56, 80)) + \
        tuple((56, 56, None, 100, e) for e in (-10, 16))  # (S, opsz, opsz_h, CRNR, EBAR)


def __getattr__(name):  # PATH_STATES is built lazily (small_weights needs build, which imports this module)
    if name == "PATH_STATES":
        return path_states()
    raise AttributeError(name)


PATH_GLYPHS = "betla"


def _r(v: float) -> float:
    return round(v, 2) + 0.0  # + 0.0 turns -0.0 into 0.0


def _commands(contours, lsb: float) -> list[list]:
    """Contours (drawing units, y up) as M/L/C/Z commands in font units, y down, LSB included."""
    def pt(p):
        return [_r(PATH_SCALE * (p[0] + lsb)), _r(HEIGHT - PATH_SCALE * p[1])]
    cmds = []
    for contour in contours:
        cmds.append(["M", *pt(contour[-1][1][-1])])
        for kind, pts in contour:
            cmds.append(["L" if kind == "line" else "C", *(v for p in pts for v in pt(p))])
        cmds.append(["Z"])
    return cmds


def _d(commands: list[list]) -> str:
    return "".join(c[0] + " ".join(f"{v:g}" for v in c[1:]) for c in commands)


# The font's non-e glyphs have masters only at h 16 and 24, so between them its letter gap G is linear in opsz
# (the e-only sources at h 18/20/22 move only e's own gap, which follows 1/h); the states at those heights carry that gap.
PATH_FONT_GAP_H = (18, 20, 22)


def _font_gap_bearings(S, opsz_h, bearings):
    g = {h: reference.full_params(S, h)["G"] for h in (16, 24)}
    t = (opsz_h - 16) / 8
    G = (1 - t) * g[16] + t * g[24]
    G0 = reference.full_params(S, opsz_h)["G"]
    return {ch: (lsb, adv) if ch == "e" else (lsb + (G - G0) / 2, adv + (G - G0))
            for ch, (lsb, adv) in bearings.items()}


def _state_bearings(S, opsz_h):
    bearings = reference.sidebearings(S, opsz_h)
    return _font_gap_bearings(S, opsz_h, bearings) if opsz_h in PATH_FONT_GAP_H else bearings


def glyph_paths(states=None) -> dict:
    """{ch: [{S, opsz, corner, ebar, advance, commands, d}, ...]} straight from glyph_contours, one entry per
    state."""
    states = path_states() if states is None else states
    out = {ch: [] for ch in PATH_GLYPHS}
    for S, opsz, opsz_h, corner, ebar in states:
        bearings = _state_bearings(S, opsz_h)
        for ch in PATH_GLYPHS:
            lsb, advance = bearings[ch]
            cmds = _commands(glyph_contours(ch, S, opsz_h, corner / 100, ebar), lsb)
            out[ch].append(dict(S=S, opsz=opsz, corner=corner, ebar=ebar, advance=_r(PATH_SCALE * advance),
                                commands=cmds, d=_d(cmds)))
    return out


def write_paths_json(out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = dict(
        upm=1000, ascender=HEIGHT, descender=0,
        spacing=dict(
            unit="font units (2 x drawing units); x includes the left sidebearing, y is down (y = 730 - 2 y_draw)",
            gap="normal cut: 52 (= 2 x 26); small cut: max(52, 2 x 1.3 x 365 / h), h = wordmark height in px. "
                "At h 18, 20 and 22 the e states use that height's own bearings (gap 52 at h 20), while b, t, l "
                "and a use bearings interpolated linearly between h 16 and h 24 (about 55.66 at h 20), as in the font",
            sidebearings="LSB = RSB = gap / 2 around each glyph's nominal box; l is 1.05 S wide, so its "
                         "sidebearings are reduced by (lw - S) in total (lw - S)/2 per side",
            advance="2 (w + G), w the nominal width in drawing units, G the gap in drawing units"),
        interpolation="Pick the axis to interpolate (S, opsz, corner or ebar), then use the two neighbouring "
                      "states that bracket the target and share the other axis values. opsz states: 16, 21.9178 "
                      "(h 16), 24.6575 (h 18), 27.3973 (h 20), 30.137 (h 22), 32.8767 (h 24) and 56 (the normal "
                      "cut), h = 0.73 x opsz; the e slot is not linear across 16-24 px, so use the neighbouring "
                      "states, 18/20/22 included. Small-cut states exist at S 32, 48, 64 and 80 for every small "
                      "height, plus a branch state at h 18, 20, 22 and 24 (S 73.23, 65.9, 59.91, 54.92): within the "
                      "small-cut band interpolate weight only between neighbouring states at the same height (the "
                      "branch states have height-specific S), as the font does between its e sources; between 32.8767 and 56 the "
                      "e slot shrinks linearly in opsz, so that span is exact, and the letter gap stays 52 from h 24 "
                      "up. The full e weight ladder (32, 48, 56, 64, 72, 80) exists only at opsz 56 (the normal "
                      "cut), corner 100, ebar 4 (the logo's e bar); ebar -10, 4 and 16 exist at S 56, opsz 56, "
                      "corner 100. ebar moves only the e.",
        glyphs=glyph_paths())
    path = out_dir / "betlab-paths.json"
    path.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n")
    return path


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--paths":
        print(write_paths_json(Path(args[1])))
    elif len(args) == 1:
        for path in export_logos(Path(args[0])):
            print(path)
    else:
        sys.exit("usage: python -m betlab_font.export OUT_DIR | --paths OUT_DIR")
