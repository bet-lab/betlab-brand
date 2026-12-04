"""UFO masters, designspace and the variable font (TTF + WOFF2) for the betlab wordmark.

Axes: wght = 10 S (stroke thickness S in drawing units), opsz = CSS font-size in px, with the wordmark
height h = 0.73 * font-size. Masters sit on a full grid of WEIGHTS x OPSZ_MASTERS, so the font
interpolates bilinearly inside each cell. Drawing units (365 = ascender) are scaled by FONT_SCALE.

Usage: python -m betlab_font.build OUT_DIR   (writes OUT_DIR/betlabWordmarkDraft-VF.ttf and .woff2, and
the static default-weight instance OUT_DIR/betlabWordmarkDraft-S56.ttf and .woff2)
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
# master the e drifts to IoU 0.984 at h 16 (S 48). From font-size 24 / 0.73 to 33 it is the normal cut.
OPSZ_MASTERS = ((16, 0.73 * 16), (16 / 0.73, 16), (24 / 0.73, 24), (33, None))
DEFAULT = (64, 33)  # (S, opsz): wght 640, opsz 33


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


def master(S: float, opsz: float, opsz_h: float | None) -> ufoLib2.Font:
    """One master UFO. Sidebearings are G/2 on each side of the glyph's nominal box (the oracle word's
    spacing); `l` is lw wide on a nominal width S, so it reaches (lw - S)/2 into each sidebearing."""
    p = reference.full_params(S, opsz_h)
    G = p["G"]
    nominal = {ch: w for ch, _, _, w in reference.word(S, opsz_h, "betla")}
    font = ufoLib2.Font()
    info = font.info
    info.familyName = FAMILY
    info.styleName = "Regular" if (S, opsz) == DEFAULT else f"wght{10 * S:g} opsz{opsz:.2f}"
    info.versionMajor, info.versionMinor = 0, 1
    info.unitsPerEm, info.ascender, info.descender, info.xHeight = UPM, ASCENDER, DESCENDER, X_HEIGHT
    info.openTypeOS2TypoLineGap = 0  # line box = the wordmark box (hhea ascent 730, descent 0, no gap)
    info.openTypeOS2WeightClass = round(10 * S)
    font.glyphOrder = GLYPH_ORDER

    g = font.newGlyph(".notdef")
    _draw(g.getPen(), notdef(), G / 2)
    g.width = (NOTDEF_WIDTH + G) * FONT_SCALE
    g = font.newGlyph("space")
    g.width = ADVANCE_SPACE * FONT_SCALE
    for ch, w in nominal.items():
        overhang = (p["lw"] - S) / 2 if ch == "l" else 0
        g = font.newGlyph(ch)
        _draw(g.getPen(), glyph_contours(ch, S, opsz_h), G / 2 - overhang)
        g.width = (w + G) * FONT_SCALE
    for name, code in UNICODES.items():
        font[name].unicodes = [code]
    return font


def write_masters(out_dir: Path) -> Path:
    """Write every master UFO and the designspace into out_dir; return the designspace path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = DesignSpaceDocument()
    for tag, name, lo, default, hi in (("wght", "Weight", 10 * WEIGHTS[0], 10 * DEFAULT[0], 10 * WEIGHTS[-1]),
                                       ("opsz", "Optical size", OPSZ_MASTERS[0][0], DEFAULT[1], OPSZ_MASTERS[-1][0])):
        axis = AxisDescriptor()
        axis.tag, axis.name, axis.minimum, axis.default, axis.maximum = tag, name, lo, default, hi
        doc.addAxis(axis)
    for S in WEIGHTS:
        for opsz, opsz_h in OPSZ_MASTERS:
            ufo = master(S, opsz, opsz_h)
            path = out_dir / f"{FILE_STEM}-wght{10 * S:g}-opsz{opsz:.2f}.ufo"
            ufo.save(path, overwrite=True)
            source = SourceDescriptor()
            source.path, source.filename = str(path), path.name
            source.familyName, source.styleName = FAMILY, ufo.info.styleName
            source.location = {"Weight": 10 * S, "Optical size": opsz}
            doc.addSource(source)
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
    """Static instance of the variable font at the placeholder default weight (export.LOGO_S) and the
    normal cut (opsz export.LOGO_FS), written beside it as STATIC_STEM.ttf and .woff2; return the TTF."""
    vf_ttf = Path(vf_ttf)
    inst = instancer.instantiateVariableFont(TTFont(vf_ttf), {"wght": 10 * LOGO_S, "opsz": LOGO_FS},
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
