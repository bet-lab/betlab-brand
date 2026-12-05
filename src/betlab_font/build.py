"""UFO masters, designspace and the variable font (TTF + WOFF2) for the betlab wordmark.

Axes: wght = 10 S (stroke thickness S in drawing units), opsz = CSS font-size in px, with the wordmark
height h = 0.73 * font-size, and CRNR ("Corner") = 100 x the corner rounding: 100 = the full fillets
(the default look), 0 = sharp corners. Masters sit on a full grid of WEIGHTS x OPSZ_MASTERS x CORNERS
(48 masters), so the font interpolates trilinearly inside each cell. CNTR ("Contrast") = 100 x the
horizontal-stroke contrast (60..100, e and t only) and EBAR ("E Bar") = the e bar moved up in drawing units
(0..6, e only) are carried by sparse sources holding just those glyphs at every master location
(`sparse_sources`). Three more e-only sources sit on the small cut's slot branch point (KINK_S). Drawing units
(365 = ascender) are scaled by FONT_SCALE.

Usage: python -m betlab_font.build OUT_DIR   (writes OUT_DIR/betlabWordmarkDraft-VF.ttf and .woff2, and
the static default-weight instance OUT_DIR/betlabWordmarkDraft-S54.ttf and .woff2)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import ufoLib2
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.ttLib import TTFont, woff2
from fontTools.varLib import instancer

from . import reference
from .export import LOGO_FS, LOGO_S
from .contours import ADVANCE_SPACE, NOTDEF_WIDTH, Contour, glyph_contours, notdef

FONT_SCALE = 2  # drawing 365 -> 730 font units
UPM, ASCENDER, X_HEIGHT, DESCENDER = 1000, 730, 530, 0
FAMILY = "betlab Wordmark Draft"
FILE_STEM = "betlabWordmarkDraft-VF"
STATIC_STEM = f"betlabWordmarkDraft-S{LOGO_S}"  # placeholder default weight, normal cut
UNICODES = {"space": 0x20, "b": 0x62, "e": 0x65, "t": 0x74, "l": 0x6C, "a": 0x61}
GLYPH_ORDER = [".notdef", "space", "b", "e", "t", "l", "a"]

# Masters. Stroke thickness S per weight master; wght user value = 10 S. S 48 is there because the
# e between the S 32 and S 64 masters drifts from the oracle (IoU 0.989 at S 48, h 12 px, without it).
WEIGHTS = (32, 48, 64, 80)
# (opsz user value, opsz_h for the oracle). Below h = 24 px the small cut widens the e slot and the
# letter gaps as 1 / h. Masters at h 11.68 (font-size 16, the axis minimum), 16 and 24 follow that
# curve: without the h 24 master the e slot at h 24 interpolates to 0.61 px (S 32); without the h 16
# master the e drifts to IoU 0.984 at h 16 (S 48). From font-size 24 / 0.73 to 56 (h 24 to 40.88) the
# oracle's e slot shrinks linearly in font-size to the normal cut (reference.NORMAL_FS), so plain
# interpolation between the h 24 master and the normal master at 56 reproduces it (the e within 0.15
# drawing units of the oracle there; nothing else changes between them).
OPSZ_MASTERS = ((16, 0.73 * 16), (16 / 0.73, 16), (24 / 0.73, 24), (reference.NORMAL_FS, None))
DEFAULT = (64, reference.NORMAL_FS)  # (S, opsz): wght 640, opsz 56 (and CRNR 100)
# Corner axis: CRNR user value = 100 x round (reference.params). The fillets shrink linearly with round,
# so two masters would carry it, but the e's fillets onto its outer circle slide along the circle and the
# deep-slot connection is nonlinear: with only CRNR 0 and 100 the font was up to 1.6 drawing units off the
# oracle at CRNR 50 (S 80, h 11.68). A middle master at CRNR 50 brings that down.
CORNER_TAG, CORNER_NAME = "CRNR", "Corner"
CORNERS = (0, 50, 100)
CORNER_DEFAULT = 100
# Horizontal-stroke contrast: CNTR user value = 100 x contrast (reference.params), 100 = today's strokes,
# 60 = the lightest (e bar, e top/bottom and t crossbar at 0.6 of their thickness). Below about 0.57 the
# corner radius would follow the thinner bar and change b, l and a too; at 0.6 it is still 0.2 S.
CONTRAST_TAG, CONTRAST_NAME = "CNTR", "Contrast"
CONTRAST_RANGE = (60, 100)
CONTRAST_DEFAULT = 100
# e bar height: EBAR user value = ebar, drawing units up. The axis must keep checks.verdict passing at every
# weight and contrast: at S 80 and CNTR 100 the lower opening is already at its limit (0.45 S, room 0.38
# down) and the upper counter has 7.09 of room up (checks.ebar_room), so the bar can only move up, by at
# most 6 (about 1 unit of margin). At CNTR 60 or at lighter weights there is far more room.
EBAR_TAG, EBAR_NAME = "EBAR", "E Bar"
EBAR_RANGE = (0, 6)
EBAR_DEFAULT = 0
# Sparse sources (only the glyphs an axis changes) at every (wght, opsz, CRNR) master location, on the grid
# CONTRAST_SOURCES x EBAR_SOURCES. The ends alone are not enough: where the e's slot bottom nears the counter
# bottom, the lower terminal's end slides along the slot bottom as a square root, so with CNTR 60 and 100
# only the e was 9.97 drawing units off the oracle at CNTR 80 (S 80, font-size 16) and 2.65 even in the
# normal cut; with CNTR 80 added, 4.85 at CNTR 90. EBAR 0 and 6 alone left 2.53 at EBAR 3 (S 80, size 16).
# Near CNTR 100 at the heavy weights and the small cut the lower terminal's tangency moves sharply (the
# deep-slot regime): with 60, 80, 90 and 100 the e was 3.13 drawing units off at CNTR 97 (S 80, font-size 16,
# EBAR 0); with 95 added 2.66 at CNTR 98, with 95 and 98 still 1.55 at CNTR 97. With 95, 97 and 99 the worst
# error over CNTR 90..100 x EBAR 0/3/6 x S 64/80 x CRNR 0/50/100 at the opsz masters is 0.87.
CONTRAST_SOURCES = (60, 80, 90, 95, 97, 99, 100)
EBAR_SOURCES = (0, 3, 6)
# The small cut's e slot is max(0.28 S, 1.3 * 365 / h): at the h 24 master its branch point S = KINK_S (70.30)
# falls between the S 64 and S 80 masters, and through the transition (h 24 to 40.88) the slot keeps a kink there.
# Interpolating straight across it left the e slot 2.4 font units wide of the rule and the e 1.27 drawing units
# off the oracle (Hausdorff, S 70.3, h 24, CRNR 0). An e-only sparse source at wght 10 KINK_S on the h 24 master
# (each CRNR master, CNTR 100, EBAR 0) makes the slot piecewise linear in S like the rule; at h 16 and below the
# branch point is past S 80 and in the normal cut there is none, so no other opsz location needs it.
KINK_S = 1.3 * reference.H / reference.SMALL_H * 64 / 18
KINK_OPSZ = (reference.SMALL_H / 0.73, reference.SMALL_H)  # (opsz, opsz_h) of the h 24 master


def _draw(pen, contours: list[Contour], dx: float) -> None:
    """Draw drawing-unit contours into a UFO pen at FONT_SCALE, shifted right by dx drawing units."""
    def pt(p):
        return ((p[0] + dx) * FONT_SCALE, p[1] * FONT_SCALE)
    for contour in contours:
        pen.moveTo(pt(contour[-1][1][-1]))
        for kind, pts in contour:
            if kind == "line":
                pen.lineTo(pt(pts[0]))
            else:
                pen.curveTo(*map(pt, pts))
        pen.closePath()


def master(S: float, opsz: float, opsz_h: float | None, corner: float = CORNER_DEFAULT,
           contrast: float = CONTRAST_DEFAULT, ebar: float = EBAR_DEFAULT,
           glyphs: tuple[str, ...] | None = None) -> ufoLib2.Font:
    """One master UFO. Sidebearings are G/2 on each side of the glyph's nominal box (the oracle word's
    spacing); `l` is lw wide on a nominal width S, so it reaches (lw - S)/2 into each sidebearing.
    `corner` is the CRNR value (0..100), `contrast` the CNTR value (60..100), `ebar` the EBAR value; spacing
    depends on none of them. `glyphs` (of "betla") makes a sparse source holding only those glyphs."""
    p = reference.full_params(S, opsz_h)
    G = p["G"]
    bearings = reference.sidebearings(S, opsz_h)
    font = ufoLib2.Font()
    info = font.info
    info.familyName = FAMILY
    info.styleName = ("Regular" if (S, opsz, corner, contrast, ebar) == (*DEFAULT, CORNER_DEFAULT, *_NEW_DEFAULTS)
                      else f"wght{10 * S:g} opsz{opsz:.2f} CRNR{corner:g} CNTR{contrast:g} EBAR{ebar:g}")
    info.versionMajor, info.versionMinor = 0, 1
    info.unitsPerEm, info.ascender, info.descender, info.xHeight = UPM, ASCENDER, DESCENDER, X_HEIGHT
    info.openTypeOS2TypoLineGap = 0  # line box = the wordmark box (hhea ascent 730, descent 0, no gap)
    info.openTypeOS2WeightClass = round(10 * S)
    font.glyphOrder = [n for n in GLYPH_ORDER if glyphs is None or n in glyphs]

    if glyphs is None:
        g = font.newGlyph(".notdef")
        _draw(g.getPen(), notdef(), G / 2)
        g.width = (NOTDEF_WIDTH + G) * FONT_SCALE
        g = font.newGlyph("space")
        g.width = ADVANCE_SPACE * FONT_SCALE
    for ch, (lsb, advance) in bearings.items():
        if glyphs is not None and ch not in glyphs:
            continue
        g = font.newGlyph(ch)
        _draw(g.getPen(), glyph_contours(ch, S, opsz_h, corner / 100, contrast / 100, ebar), lsb)
        g.width = advance * FONT_SCALE
    for name, code in UNICODES.items():
        if name in font:
            font[name].unicodes = [code]
    return font


_NEW_DEFAULTS = (CONTRAST_DEFAULT, EBAR_DEFAULT)


def sparse_sources() -> list[tuple[float, float, tuple[str, ...]]]:
    """(CNTR, EBAR, glyphs) of the sparse sources added at every (wght, opsz, CRNR) master location. The e
    is in every one: its bar ends, fillets and counter angles depend on CNTR and EBAR together. The t only
    changes with CNTR, and linearly (its crossbar edges are straight lines a fixed fillet apart), so it
    needs the CNTR ends at EBAR 0 only; b, l and a never change."""
    out = []
    for contrast in CONTRAST_SOURCES:
        for ebar in EBAR_SOURCES:
            if (contrast, ebar) == _NEW_DEFAULTS:
                continue
            t = ebar == EBAR_DEFAULT and contrast in CONTRAST_RANGE
            out.append((contrast, ebar, ("e", "t") if t else ("e",)))
    return out


def write_masters(out_dir: Path) -> Path:
    """Write every master UFO and the designspace into out_dir; return the designspace path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = DesignSpaceDocument()
    for tag, name, lo, default, hi in (("wght", "Weight", 10 * WEIGHTS[0], 10 * DEFAULT[0], 10 * WEIGHTS[-1]),
                                       ("opsz", "Optical size", OPSZ_MASTERS[0][0], DEFAULT[1], OPSZ_MASTERS[-1][0]),
                                       (CORNER_TAG, CORNER_NAME, CORNERS[0], CORNER_DEFAULT, CORNERS[-1]),
                                       (CONTRAST_TAG, CONTRAST_NAME, CONTRAST_RANGE[0], CONTRAST_DEFAULT, CONTRAST_RANGE[1]),
                                       (EBAR_TAG, EBAR_NAME, EBAR_RANGE[0], EBAR_DEFAULT, EBAR_RANGE[1])):
        axis = AxisDescriptor()
        axis.tag, axis.name, axis.minimum, axis.default, axis.maximum = tag, name, lo, default, hi
        doc.addAxis(axis)
    def add(S, opsz, opsz_h, corner, contrast, ebar, glyphs):
        ufo = master(S, opsz, opsz_h, corner, contrast, ebar, glyphs)
        path = out_dir / (f"{FILE_STEM}-wght{10 * S:.6g}-opsz{opsz:.2f}-crnr{corner:g}"
                          f"-cntr{contrast:g}-ebar{ebar:g}.ufo")
        ufo.save(path, overwrite=True)
        source = SourceDescriptor()
        source.path, source.filename = str(path), path.name
        source.familyName, source.styleName = FAMILY, ufo.info.styleName
        source.location = {"Weight": 10 * S, "Optical size": opsz, CORNER_NAME: corner,
                           CONTRAST_NAME: contrast, EBAR_NAME: ebar}
        doc.addSource(source)

    for S in WEIGHTS:
        for opsz, opsz_h in OPSZ_MASTERS:
            for corner in CORNERS:
                for contrast, ebar, glyphs in [(*_NEW_DEFAULTS, None), *sparse_sources()]:
                    add(S, opsz, opsz_h, corner, contrast, ebar, glyphs)
    for corner in CORNERS:
        add(KINK_S, *KINK_OPSZ, corner, *_NEW_DEFAULTS, ("e",))
    ds = out_dir / f"{FILE_STEM}.designspace"
    doc.write(ds)
    return ds


def build_variable(out_dir: Path) -> Path:
    """Build out_dir/betlabWordmarkDraft-VF.ttf with fontmake and compress it to .woff2 beside it;
    return the WOFF2 path. The UFO masters live in a temporary directory; fontmake's log is kept out of
    the way unless the build fails."""
    out_dir = Path(out_dir).resolve()  # fontmake runs in the temporary directory
    out_dir.mkdir(parents=True, exist_ok=True)
    ttf = out_dir / f"{FILE_STEM}.ttf"
    with tempfile.TemporaryDirectory() as tmp:
        ds = write_masters(Path(tmp))
        run = subprocess.run([sys.executable, "-m", "fontmake", "-m", str(ds), "-o", "variable",
                              "--output-path", str(ttf)], cwd=tmp, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"fontmake failed ({run.returncode}):\n{run.stdout}\n{run.stderr}")
    out = ttf.with_suffix(".woff2")
    woff2.compress(str(ttf), str(out))
    build_static(ttf)
    return out


def build_static(vf_ttf: Path) -> Path:
    """Static instance of the variable font at the placeholder default weight (export.LOGO_S), the
    normal cut (opsz export.LOGO_FS) and the default corners (CRNR 100), written beside it as
    STATIC_STEM.ttf and .woff2; return the TTF."""
    vf_ttf = Path(vf_ttf)
    font = TTFont(vf_ttf)
    pins = {"wght": 10 * LOGO_S, "opsz": LOGO_FS, CORNER_TAG: CORNER_DEFAULT,
            CONTRAST_TAG: CONTRAST_DEFAULT, EBAR_TAG: EBAR_DEFAULT}
    present = {a.axisTag for a in font["fvar"].axes}
    inst = instancer.instantiateVariableFont(font, {t: v for t, v in pins.items() if t in present},
                                             updateFontNames=False)
    name = inst["name"]
    for nid, value in ((1, FAMILY), (2, "Regular"), (4, f"{FAMILY} S{LOGO_S}"),
                       (6, f"{FAMILY.replace(' ', '')}-S{LOGO_S}")):
        name.setName(value, nid, 3, 1, 0x409)
    for nid in (16, 17, 25):
        name.removeNames(nameID=nid)
    ttf = vf_ttf.with_name(f"{STATIC_STEM}.ttf")
    inst.save(str(ttf))
    woff2.compress(str(ttf), str(ttf.with_suffix(".woff2")))
    return ttf


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m betlab_font.build OUT_DIR")
    path = build_variable(Path(sys.argv[1]))
    print(path.with_suffix(".ttf"))
    print(path)
    print(path.with_name(f"{STATIC_STEM}.ttf"))
    print(path.with_name(f"{STATIC_STEM}.woff2"))
