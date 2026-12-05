"""UFO masters, designspace and the variable font (TTF + WOFF2) for the betlab wordmark.

Axes: wght = 10 S (stroke thickness S in drawing units), opsz = CSS font-size in px, with the wordmark
height h = 0.73 * font-size, and CRNR ("Corner") = 100 x the corner rounding: 100 = the full fillets
(the default look), 0 = sharp corners. Masters sit on a full grid of WEIGHTS x OPSZ_MASTERS x CORNERS
(48 masters), so the font interpolates trilinearly inside each cell. EBAR ("E Bar") = the e bar moved up in
drawing units (-10..16, default 4, e only) is carried by sparse sources holding just the e (`sparse_sources`).
More e-only sources sit on the small cut's slot branch point (KINK_S). Drawing units (365 = ascender) are scaled
by FONT_SCALE.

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
from .export import LOGO_EBAR, LOGO_FS, LOGO_S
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
# e bar height: EBAR user value = ebar, drawing units up from the original bar (negative = down); default +4
# (owner decision 2026-12-05). The range keeps checks.verdict passing up to S 70, the editor's heaviest weight
# (checks.ebar_room: at S 70 there is 11.38 of room down and 17.65 up). Heavier, the font still draws it, but
# at S 72 EBAR -10 closes the lower opening below 0.45 S, and from about S 71.5 EBAR 16 the upper counter.
EBAR_TAG, EBAR_NAME = "EBAR", "E Bar"
EBAR_RANGE = (-10, 16)
EBAR_DEFAULT = 4
# Sparse e-only sources on the grid E_WEIGHTS x OPSZ_MASTERS x CORNERS x EBAR_SOURCES (the full masters are the
# EBAR_DEFAULT layer of it at WEIGHTS). varLib needs the grid complete: a source missing at one opsz or weight
# makes the neighbours' regions spill over (6.6 drawing units off at S 32, font-size 16, with extra weights at
# font-size 16 only). Measured against the oracle e (Hausdorff, simulated with varLib's own model) over S 32..70,
# every opsz master, CRNR 0/50/100 and EBAR -10..16: with the WEIGHTS alone 2.1 off at font-size 22 (S 70) and
# 5.4 at font-size 16; with the S 40/56/72 e sources the worst outside font-size 16 is 0.54. At font-size 16
# (h 11.68 px), S 57..70 with EBAR <= 2, the slot bottom crosses the counter bottom (the "deep slot" switch of
# contours._e), where the lower terminal moves as a square root and no affordable grid follows it: the worst
# there is 3.2 drawing units (0.1 px at that size; S 63, EBAR -10, CRNR 0). Doubling the sources only brings
# that to 2.8.
E_WEIGHTS = (32, 40, 48, 56, 64, 72, 80)
EBAR_SOURCES = (-10, -6, -2, 4, 10, 16)
# The small cut's e slot is max(0.36 S, 1.3 * 365 / h): at the h 24 master its branch point S = KINK_S (54.92)
# falls between the S 48 and S 56 e sources, and through the transition (h 24 to 40.88) the slot keeps a kink
# there. e-only sources at wght 10 KINK_S on the h 24 master (KINK_SOURCES) make the slot piecewise linear in S
# like the rule; at h 16 and below the branch point is past S 80 and in the normal cut there is none, so no other
# opsz location needs it.
KINK_S = 1.3 * reference.H / reference.SMALL_H / reference._K["slot"]
KINK_OPSZ = (reference.SMALL_H / 0.73, reference.SMALL_H)  # (opsz, opsz_h) of the h 24 master
KINK_EBARS = (EBAR_DEFAULT,)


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
           ebar: float = EBAR_DEFAULT, glyphs: tuple[str, ...] | None = None) -> ufoLib2.Font:
    """One master UFO. Sidebearings are G/2 on each side of the glyph's nominal box (the oracle word's
    spacing); `l` is lw wide on a nominal width S, so it reaches (lw - S)/2 into each sidebearing.
    `corner` is the CRNR value (0..100), `ebar` the EBAR value; spacing depends on neither (nor does the e's,
    on the weight: its advance is 2 Rr + G). `glyphs` (of "betla") makes a sparse source holding only those
    glyphs."""
    p = reference.full_params(S, opsz_h)
    G = p["G"]
    bearings = reference.sidebearings(S, opsz_h)
    font = ufoLib2.Font()
    info = font.info
    info.familyName = FAMILY
    info.styleName = ("Regular" if (S, opsz, corner, ebar) == (*DEFAULT, CORNER_DEFAULT, EBAR_DEFAULT)
                      else f"wght{10 * S:g} opsz{opsz:.2f} CRNR{corner:g} EBAR{ebar:g}")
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
        _draw(g.getPen(), glyph_contours(ch, S, opsz_h, corner / 100, ebar), lsb)
        g.width = advance * FONT_SCALE
    for name, code in UNICODES.items():
        if name in font:
            font[name].unicodes = [code]
    return font


def sparse_sources() -> list[tuple[float, float]]:
    """(S, EBAR) of the e-only sources added at every (opsz, CRNR) master location: the grid E_WEIGHTS x
    EBAR_SOURCES without the full masters (WEIGHTS at EBAR_DEFAULT). Only the e changes with EBAR."""
    return [(S, ebar) for S in E_WEIGHTS for ebar in EBAR_SOURCES
            if not (S in WEIGHTS and ebar == EBAR_DEFAULT)]


def write_masters(out_dir: Path) -> Path:
    """Write every master UFO and the designspace into out_dir; return the designspace path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = DesignSpaceDocument()
    for tag, name, lo, default, hi in (("wght", "Weight", 10 * WEIGHTS[0], 10 * DEFAULT[0], 10 * WEIGHTS[-1]),
                                       ("opsz", "Optical size", OPSZ_MASTERS[0][0], DEFAULT[1], OPSZ_MASTERS[-1][0]),
                                       (CORNER_TAG, CORNER_NAME, CORNERS[0], CORNER_DEFAULT, CORNERS[-1]),
                                       (EBAR_TAG, EBAR_NAME, EBAR_RANGE[0], EBAR_DEFAULT, EBAR_RANGE[1])):
        axis = AxisDescriptor()
        axis.tag, axis.name, axis.minimum, axis.default, axis.maximum = tag, name, lo, default, hi
        doc.addAxis(axis)
    def add(S, opsz, opsz_h, corner, ebar, glyphs):
        ufo = master(S, opsz, opsz_h, corner, ebar, glyphs)
        path = out_dir / f"{FILE_STEM}-wght{10 * S:.6g}-opsz{opsz:.2f}-crnr{corner:g}-ebar{ebar:g}.ufo"
        ufo.save(path, overwrite=True)
        source = SourceDescriptor()
        source.path, source.filename = str(path), path.name
        source.familyName, source.styleName = FAMILY, ufo.info.styleName
        source.location = {"Weight": 10 * S, "Optical size": opsz, CORNER_NAME: corner, EBAR_NAME: ebar}
        doc.addSource(source)

    full = [(S, EBAR_DEFAULT, None) for S in WEIGHTS]
    for opsz, opsz_h in OPSZ_MASTERS:
        for corner in CORNERS:
            for S, ebar, glyphs in full + [(S, ebar, ("e",)) for S, ebar in sparse_sources()]:
                add(S, opsz, opsz_h, corner, ebar, glyphs)
    for corner in CORNERS:
        for ebar in KINK_EBARS:
            add(KINK_S, *KINK_OPSZ, corner, ebar, ("e",))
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
    normal cut (opsz export.LOGO_FS), the default corners (CRNR 100) and the logo's e bar (EBAR
    export.LOGO_EBAR), written beside it as STATIC_STEM.ttf and .woff2; return the TTF."""
    vf_ttf = Path(vf_ttf)
    font = TTFont(vf_ttf)
    pins = {"wght": 10 * LOGO_S, "opsz": LOGO_FS, CORNER_TAG: CORNER_DEFAULT, EBAR_TAG: LOGO_EBAR}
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
