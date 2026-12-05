"""UFO masters, designspace and the variable font (TTF + WOFF2) for the betlab wordmark.

Axes: wght = 10 S (stroke thickness S in drawing units), opsz = CSS font-size in px, with the wordmark
height h = 0.73 * font-size, and CRNR ("Corner") = 100 x the corner rounding: 100 = the full fillets
(the default look), 0 = sharp corners. Masters sit on a full grid of WEIGHTS x OPSZ_MASTERS x CORNERS
(48 masters), so the font interpolates trilinearly inside each cell. EBAR ("E Bar") = the e bar moved up in
drawing units (-10..16, default 4, e only) is carried by sparse sources holding just the e (`sparse_sources`).
More e-only sources sit at h 18, 20 and 22 inside the small cut (E_OPSZ) and on its slot branch curve
(`kink_sources`). Drawing units (365 = ascender) are scaled
by FONT_SCALE.

Usage: python -m betlab_font.build OUT_DIR   (writes OUT_DIR/betlabSans-VF.ttf and .woff2, and
the static default-weight instance OUT_DIR/betlabSans-S54.ttf and .woff2)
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
FAMILY = "betlab Sans"
COPYRIGHT = ('Copyright (c) 2026, betlab (Building Energy Technology Lab, Chonnam National University), '
             'with Reserved Font Name "betlab".')  # name ID 0; the same line heads OFL.txt
LICENSE_DESCRIPTION = "This Font Software is licensed under the SIL Open Font License, Version 1.1."  # ID 13
LICENSE_URL = "https://openfontlicense.org/open-font-license-official-text/"  # ID 14
FILE_STEM = "betlabSans-VF"
STATIC_STEM = f"betlabSans-S{LOGO_S}"  # default weight (S 54, owner decision 2026-12-04), normal cut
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
# The small cut's e slot is max(0.36 S, 1.3 * 365 / h). Between the h 16 and h 24 masters the 1 / h branch is not
# linear in opsz (2 font units off at h 20 with only those masters), and the branch point S = kink_s(h) = 1318 / h
# moves from S 82.4 (h 16, past the axis) to 54.92 (h 24) through the editor's weights (S 70 at h 18.83), so the
# font interpolated the e straight across it: at S 70, h 19 the slot was 55.81 font units against the rule's 50.40.
# E_OPSZ adds e-only opsz locations at h 18, 20 and 22 with the full e grid (E_WEIGHTS x EBAR_SOURCES x CORNERS:
# varLib needs it complete there as well), and kink_sources() puts e-only sources on the branch curve at every
# small-cut opsz location where it lies inside the weight axis (h 18, 20, 22, 24: S 73.23, 65.90, 59.91, 54.92),
# per CRNR at EBAR_DEFAULT. Measured over S 32..70, h 16..24 (0.5 px), CRNR 0/50/100, EBAR -10/4/16: the slot
# within 1.17 font units of the rule and the e within 0.97 drawing units of the oracle (Hausdorff); before, 5.7 and
# 4.0. Sources at every px (h 17..23) did worse (1.9 and 1.1: the branch sources past S 72 at h 17 and 18 spill),
# as did the kink sources at every EBAR_SOURCES value (1.06 drawing units at S 66, h 18) and an h 20 grid alone
# with kink sources at h 18 and 22 (1.53 and 1.09). At h 16 and below the branch point is past S 80 and in the
# transition and normal cut there is none.
E_OPSZ_H = (18, 20, 22)
E_OPSZ = tuple((h / 0.73, h) for h in E_OPSZ_H)
KINK_EBARS = (EBAR_DEFAULT,)


def kink_s(h: float) -> float:
    """Weight S at which the small cut's slot max(0.36 S, 1.3 * 365 / h) switches branch at height h <= 24."""
    return 1.3 * reference.H / min(h, reference.SMALL_H) / reference._K["slot"]


KINK_S = kink_s(reference.SMALL_H)


def kink_sources() -> list[tuple[float, float, float, float]]:
    """(S, opsz, opsz_h, EBAR) of the e-only sources on the slot branch curve: one per opsz location of the small
    cut (full master or E_OPSZ) whose branch point lies inside the weight axis, per KINK_EBARS."""
    levels = sorted([*((o, h) for o, h in OPSZ_MASTERS if h is not None), *E_OPSZ], key=lambda l: l[1])
    return [(kink_s(h), opsz, h, ebar) for opsz, h in levels if h <= reference.SMALL_H
            and E_WEIGHTS[0] < kink_s(h) < E_WEIGHTS[-1] for ebar in KINK_EBARS]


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
    info.copyright, info.openTypeNameLicense, info.openTypeNameLicenseURL = COPYRIGHT, LICENSE_DESCRIPTION, LICENSE_URL
    info.openTypeOS2VendorID = VENDOR_ID
    info.openTypeOS2Type = []  # fsType 0 (installable embedding): OFL forbids restricting embedding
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
    for opsz, opsz_h in E_OPSZ:
        for corner in CORNERS:
            for S in E_WEIGHTS:
                for ebar in EBAR_SOURCES:
                    add(S, opsz, opsz_h, corner, ebar, ("e",))
    for S, opsz, opsz_h, ebar in kink_sources():
        for corner in CORNERS:
            add(S, opsz, opsz_h, corner, ebar, ("e",))
    ds = out_dir / f"{FILE_STEM}.designspace"
    doc.write(ds)
    return ds


def build_variable(out_dir: Path) -> Path:
    """Build out_dir/betlabSans-VF.ttf with fontmake and compress it to .woff2 beside it;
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


VENDOR_ID = "BETL"  # placeholder 4-char vendor; also the vendor field of name ID 3

STATIC_PINS = {"wght": 10 * LOGO_S, "opsz": LOGO_FS, CORNER_TAG: CORNER_DEFAULT, EBAR_TAG: LOGO_EBAR}


def static_location(font: TTFont) -> dict[str, float]:
    """Axis location of the static instance: every axis in the font's fvar pinned, at its default unless
    STATIC_PINS names it (so a font with an axis this build no longer makes, such as an older CNTR, still
    comes out without fvar), and STATIC_PINS axes the font lacks left out."""
    location = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
    location.update({t: v for t, v in STATIC_PINS.items() if t in location})
    return location


def build_static(vf_ttf: Path) -> Path:
    """Static instance of the variable font at the default weight (export.LOGO_S), the
    normal cut (opsz export.LOGO_FS), the default corners (CRNR 100) and the logo's e bar (EBAR
    export.LOGO_EBAR), written beside it as STATIC_STEM.ttf and .woff2; return the TTF. Any other axis of the
    font is pinned at its default (`static_location`)."""
    vf_ttf = Path(vf_ttf)
    font = TTFont(vf_ttf)
    inst = instancer.instantiateVariableFont(font, static_location(font), updateFontNames=False)
    name = inst["name"]
    ps_name = f"{FAMILY.replace(' ', '')}-S{LOGO_S}"
    version = name.getDebugName(5).removeprefix("Version ").split(";")[0].strip()
    for nid, value in ((1, FAMILY), (2, "Regular"), (3, f"{version};{VENDOR_ID};{ps_name}"),
                       (4, f"{FAMILY} S{LOGO_S}"), (6, ps_name)):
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
