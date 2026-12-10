import bisect
import functools
import shutil
import tempfile
from pathlib import Path

import pytest
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from betlab_font import build, export, raster, reference, spacing, symbols
from helpers import area_iou, e_slot, ink_gaps, instance, outline_of, reference_gaps, reference_ink, shape

E = build.EBAR_DEFAULT  # the font's default e bar (export.LOGO_EBAR): the oracle at ebar 4


def test_axes_and_glyphs(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} == {"wght": (320, 640, 800), "opsz": (16, 56, 56), "CRNR": (0, 100, 100),
                                                                                       "EBAR": (-10, 4, 16)}
    figures = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    assert f.getGlyphOrder() == build.GLYPH_ORDER == [".notdef", "space", *"abcdefghijklmnopqrstuvwxyz", *figures,
                                                      *sorted(symbols.PUNCT, key=lambda n: ord(symbols.PUNCT[n])),
                                                      "degree", "periodcentered", "multiply", "endash", "emdash",
                                                      "quoteleft", "quoteright", "quotedblleft", "quotedblright",
                                                      "ellipsis",
                                                      *(n + ".tf" for n in figures),
                                                      "a.logo", "b.logo", "e.logo", "l.logo", "t.logo"]


def test_names_and_cmap(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert f["name"].getDebugName(1) == "betlab Sans"
    assert f.getBestCmap() == {0x20: "space", **{ord(ch): ch for ch in "abcdefghijklmnopqrstuvwxyz"},
                               **{ord(c): n for n, c in symbols.CHARS.items()}}
    typographic = {0xB0, 0xB7, 0xD7, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026}  # ° · × – — ‘ ’ “ ” …
    assert set(f.getBestCmap()) == set(range(0x20, 0x7F)) - set(range(0x41, 0x5B)) | typographic  # ASCII but A-Z
    assert f["head"].unitsPerEm == 1000 and f["OS/2"].sxHeight == 530
    assert (f["hhea"].ascent, f["hhea"].descent, f["hhea"].lineGap) == (730, -265, 0)
    os2 = f["OS/2"]
    assert (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (730, -265, 0)
    assert (os2.usWinAscent, os2.usWinDescent) == (789, 265) and os2.fsSelection & (1 << 7)  # USE_TYPO_METRICS
    # Windows clips ink outside usWinAscent/usWinDescent: the $'s stem (394.4 drawing units) is the highest ink
    glyf = f["glyf"]
    assert max(glyf[n].yMax for n in f.getGlyphOrder() if glyf[n].numberOfContours) <= os2.usWinAscent
    assert f["head"].yMin == -265  # the descenders reach the line box's bottom


def test_woff2_is_the_same_font(built):
    woff2, ttf = TTFont(built), TTFont(built.with_suffix(".ttf"))
    assert woff2.flavor == "woff2" and woff2.getGlyphOrder() == ttf.getGlyphOrder()


@pytest.mark.parametrize("S,fs", [(48, 56), (72, 56), (64, 18), (32, 16), (80, 16), (48, 44)])
def test_instances_match_reference(built, S, fs):  # Review Focus 1
    inst = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"wght": S * 10, "opsz": fs})
    op = 0.73 * fs  # the oracle picks the cut (small, transition, normal) from the height
    for ch in "betla":
        for name in (ch, build.logo_name(ch)):  # the text letter and its logo alternate: one outline, two places
            assert raster.iou(outline_of(inst, name, unscale=2.0), reference.glyph(ch, S, op, ebar=E)) >= 0.99, name


@pytest.mark.parametrize("crnr", [0, 50])
@pytest.mark.parametrize("S,fs", [(48, 56), (72, 56), (64, 18), (40, 16), (80, 16), (32, 41)])
def test_corner_instances_match_reference(built, S, fs, crnr):
    """CRNR c is the oracle at round c / 100: 0 = sharp corners, 50 = fillets of half the radius."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    op = 0.73 * fs
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100, E)
        assert raster.iou(outline_of(inst, ch, unscale=2.0), ref) >= 0.99, ch
        assert area_iou(outline_of(inst, ch, unscale=2.0), ref) >= 0.99, ch


def test_corner_axis_default_is_the_rounded_master(built):
    """The default location (wght 640, opsz 56, CRNR 100, EBAR 4) is the round = 1 master; CRNR 0 cuts the l square."""
    ttf = built.with_suffix(".ttf")
    assert area_iou(outline_of(TTFont(ttf), "b", unscale=2.0), reference.glyph("b", 64)) >= 0.995
    l = outline_of(instance(ttf, 640, 56, 0), "l", unscale=2.0)
    assert area_iou(l, l.envelope) >= 0.999 and area_iou(outline_of(TTFont(ttf), "l", unscale=2.0), l.envelope) < 0.999


def test_corner_does_not_change_the_logo_spacing(built):
    """The logo alternates keep the wordmark's spacing at every CRNR; the text letters follow their outline at each
    CRNR (spacing.text_metrics measures the sharp corners too)."""
    ttf = built.with_suffix(".ttf")
    assert ink_gaps(ttf, "betlab", 640, 56, 0, logo=True) == pytest.approx(ink_gaps(ttf, "betlab", 640, 56, logo=True), abs=1)
    inst = instance(ttf, 640, 56, 0)
    for ch in "betlakvwx":
        assert inst["hmtx"][ch][0] == pytest.approx(2 * spacing.text_metrics(ch, 64, None, 0.0)[2], abs=1), ch


def test_spacing(built):  # 기본 위치(wght 640, opsz 56)에서 betlab 로고 글자를 짠 잉크 상자 사이
    assert ink_gaps(built.with_suffix(".ttf"), "betlab", wght=640, opsz=56, logo=True) == pytest.approx([2 * g for g in reference_gaps(64)], abs=1)


GRID_S = (32, 40, 48, 56, 64, 72, 80)


def _opsz(h: float) -> float:
    """opsz (CSS font-size) for wordmark height h px, clamped to the axis."""
    return min(max(h / 0.73, 16), 56)


@pytest.mark.parametrize("h", [11.68, 12, 16, 24, 26, 30, 36, 40, 41])
@pytest.mark.parametrize("S", GRID_S)
def test_small_sizes_keep_white_open(built, S, h):
    """Spec check on the built font: up to h 41 (small cut and transition) the e's gap (below the bar, above the
    curl's end) and every letter gap are >= 1 px at the default EBAR (the e's gap keeps 1 px over its 2/3 cap in the
    small cut, reference.e_curl), the e's gap with sharp corners too, the smallest of the CRNR axis (tightest: S 80
    at h 11.68, 1.008 px; 1.026 px at h 12). With the old slot's jump to the normal cut above h 24 the slot was
    0.74 px at h 30 (S 32)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    px = h / 730  # px per font unit at wordmark height h
    assert e_slot(inst) * px >= 1.0
    assert e_slot(instance(built.with_suffix(".ttf"), S * 10, _opsz(h), 0)) * px >= 1.0
    assert min(ink_gaps(built.with_suffix(".ttf"), "betlab", S * 10, _opsz(h), logo=True)) * px >= 1.0


# The e's area IoU floor where the glyf table rounds an e-only source (build.E_WEIGHTS: S 40, 56, 72) whose text e
# sits half a font unit off the grid: its leftmost point, which outline_of aligns on, lands 0.35 drawing units off at
# S 40 and the e scores 0.9888 at h 24..48 (the e.logo 0.994; 0.05 px at h 48).
E_IOU = 0.985


@pytest.mark.parametrize("h", [12, 16, 24, 30, 36, 48])
@pytest.mark.parametrize("S", GRID_S)
def test_grid_matches_reference(built, S, h):
    """Every letter against the oracle: area IoU >= 0.99 (the e >= E_IOU)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    op = h  # 48 px is past font-size 56: the normal cut
    for ch in reference.LETTERS:
        floor = E_IOU if ch == "e" else 0.99
        assert area_iou(outline_of(inst, ch, unscale=2.0), reference_ink(ch, S, op, ebar=E)) >= floor, ch


TRANSITION = [(S, fs) for S in (32, 40, 48, 64) for fs in (36, 41.1, 44, 49.3, 52)]


@pytest.mark.parametrize("S,fs", TRANSITION)
def test_transition_instances_follow_reference(built, S, fs):
    """Between the h 24 master (font-size 32.88) and the normal master (56) the font interpolates the oracle's
    transition: area IoU >= 0.99 (the e >= E_IOU) and every glyph within 1 drawing unit (Hausdorff). (Raster IoU is
    not used: the l at S 40 scores 0.988 at every opsz, the instancer rounding its 83.75-unit width to whole units.)"""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs)
    for ch in "betla":
        ref = reference.glyph(ch, S, 0.73 * fs, ebar=E)
        ours = outline_of(inst, ch, unscale=2.0)
        assert area_iou(ours, ref) >= (E_IOU if ch == "e" else 0.99), ch
        d = ours.boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


def test_static_default_weight(built):  # spec "만들 것" 1: 기본 굵기 정적 판
    static = built.with_name(f"betlabSans-S{export.LOGO_S}.ttf")
    assert static.exists() and static.with_suffix(".woff2").exists()
    f = TTFont(static)
    assert "fvar" not in f and f.getGlyphOrder() == build.GLYPH_ORDER  # CRNR 100 and EBAR 4 pinned as well
    assert f["name"].getDebugName(1) == "betlab Sans"
    vf = instance(built.with_suffix(".ttf"), 10 * export.LOGO_S, export.LOGO_FS)
    # saving rounds coordinates to whole font units; the in-memory instance keeps fractions
    assert area_iou(outline_of(f, "b"), outline_of(vf, "b")) >= 0.999
    # the e carries EBAR: the static e is the oracle at EBAR 4 (export.LOGO_EBAR), not at the original bar (0)
    e = outline_of(f, "e", unscale=2.0)
    assert e.boundary.hausdorff_distance(reference.glyph("e", export.LOGO_S, ebar=export.LOGO_EBAR).boundary) <= 1.0
    assert e.boundary.hausdorff_distance(reference.glyph("e", export.LOGO_S, ebar=0).boundary) > 3.0
    assert TTFont(static.with_suffix(".woff2")).getGlyphOrder() == build.GLYPH_ORDER


@pytest.mark.parametrize("crnr", [25, 50, 75])
@pytest.mark.parametrize("fs", [16, 44, 56])
@pytest.mark.parametrize("S", [48, 64, 80])
def test_corner_instances_follow_reference_outline(built, S, fs, crnr):
    """Between the corner masters the compiled font stays within 1 drawing unit (2 font units) of the oracle
    outline at round = CRNR / 100, Hausdorff distance, for every glyph. With only CRNR 0 and 100 masters the
    e was 1.6 units off at CRNR 50 (S 80, font-size 16)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    op = 0.73 * fs
    for ch in reference.LETTERS:
        ref = reference_ink(ch, S, op, crnr / 100, E)
        d = outline_of(inst, ch, unscale=2.0).boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


@pytest.mark.parametrize("crnr", [0, 25, 50, 75])
@pytest.mark.parametrize("fs", [16, 56])
@pytest.mark.parametrize("S", [32, 40, 56, 70, 76])
def test_letters_follow_reference_between_masters(built, S, fs, crnr):
    """Between the weight and corner masters every letter stays within 1 drawing unit of the oracle (Hausdorff; the
    glyf table's rounding included, measured up to 0.55: m at S 40) and area IoU >= 0.985 (thin strokes at S 32 lose
    the most to rounding: w 0.987). The c's cut slides along its counter, steeply near reference.c_kink: within 1.75
    up to S 70 (the editor's weights) and 3.0 heavier (measured 2.47 at S 76, CRNR 0; 0.04 px at font-size 56)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    op = None if fs >= reference.NORMAL_FS else 0.73 * fs
    for ch in reference.LETTERS:
        ours, ref = outline_of(inst, ch, unscale=2.0), reference_ink(ch, S, op, crnr / 100, E)
        limit = (1.75 if S <= 70 else 3.0) if ch == "c" else 1.0
        d = ours.boundary.hausdorff_distance(ref.boundary)
        assert d <= limit and area_iou(ours, ref) >= 0.985, (ch, d)


# (S, font-size, EBAR, CRNR): between and at the e-only EBAR sources, between the weight masters, at the axis ends.
EBAR_POINTS = [(48, 56, -8, 100), (64, 56, 13, 100), (54, 56, -10, 100), (54, 56, 16, 100), (70, 56, 1, 50),
               (32, 16, 16, 100), (40, 16, -10, 0), (52, 16, 7, 100), (56, 16, -4, 50), (64, 16, 12, 100),
               (36, 30, -3, 100), (52, 24 / 0.73, -9, 0), (70, 41, 9, 100), (44, 48, -5, 50), (66, 22, -10, 100)]


@pytest.mark.parametrize("S,fs,ebar,crnr", EBAR_POINTS)
def test_ebar_instances_match_reference(built, S, fs, ebar, crnr):
    """EBAR e is the oracle with the bar e drawing units up: area IoU >= 0.99 and the outline within 1 drawing
    unit (Hausdorff) for every glyph."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr, ebar)
    op = 0.73 * fs
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100, ebar)
        ours = outline_of(inst, ch, unscale=2.0)
        assert area_iou(ours, ref) >= 0.99, ch
        d = ours.boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


@functools.lru_cache(maxsize=None)
def _font(path):
    return TTFont(path)


def _e_error(ttf, S, fs, crnr, ebar):
    gs = _font(ttf).getGlyphSet(location={"wght": 10 * S, "opsz": fs, "CRNR": crnr, "EBAR": ebar})
    ref = reference.glyph("e", S, dict(build.OPSZ_MASTERS)[fs], crnr / 100, ebar)
    return outline_of(_GlyphSetFont(gs), "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)


class _GlyphSetFont:
    """Just enough of a TTFont for helpers.outline_of: the glyph set at a location, without instancing."""
    def __init__(self, gs):
        self.gs = gs

    def getGlyphSet(self):
        return self.gs


def _across_the_cap(S, opsz_h, ebar):
    """Whether (S, EBAR) lies in a cell of the e's source grid (E_WEIGHTS x EBAR_SOURCES) that a crease of the gap
    crosses: the gap is min(G, max(cap, min(1 px, max))) (reference.e_gap_term), folds no interpolation between the
    cell's corners follows."""
    ws, es = sorted(set(build.E_WEIGHTS) | set(build.WEIGHTS)), sorted(build.EBAR_SOURCES)
    i = min(max(bisect.bisect_right(ws, S), 1), len(ws) - 1)
    j = min(max(bisect.bisect_right(es, ebar), 1), len(es) - 1)
    corners = {reference.e_gap_term(s, opsz_h, b) for s in ws[i - 1:i + 1] for b in es[j - 1:j + 1]}
    return len(corners | {reference.e_gap_term(S, opsz_h, ebar)}) > 1


@pytest.mark.parametrize("fs", [fs for fs, _ in build.OPSZ_MASTERS])
def test_e_follows_reference_along_ebar(built, fs):
    """The e against the oracle over S 32..80, CRNR 0/50/100 and EBAR -10..16 at each opsz master: within 1 drawing
    unit (measured 0.77: scripts/measure_e_sources.py gives 0.42 before the glyf table rounds to whole font units),
    but for the grid cells a crease of the gap crosses (_across_the_cap), within 2.5 (measured 1.83 on this grid: S 53,
    CRNR 0, EBAR -2 at h 11.68; 2.11 at S 60.25, CRNR 0, EBAR -7.75 at h 16 between its samples, 0.09 px there; in the
    normal cut 1.34 on this grid, 1.63 at S 66.5, EBAR -6.25)."""
    ttf = built.with_suffix(".ttf")
    op = dict(build.OPSZ_MASTERS)[fs]
    worst = {False: (0.0, None), True: (0.0, None)}
    for S in range(32, 81, 3):
        for crnr in (0, 50, 100):
            for ebar in range(-10, 17, 2):
                across = _across_the_cap(S, op, ebar)
                worst[across] = max(worst[across], (_e_error(ttf, S, fs, crnr, ebar), (S, crnr, ebar)))
    assert worst[False][0] <= 1.0 and worst[True][0] <= 2.5, worst


def test_e_between_the_opsz_masters(built):
    """Between the opsz masters the font blends their e's linearly in font-size, while the oracle's gap follows G =
    max(26, 1.3 px), folded at h 18.25: the e stays within 0.2 px of the oracle (measured 3.02 drawing units, 0.15 px,
    at h 18.25, S 72, CRNR 0, EBAR 10; 0.54 drawing units in the transition above h 24)."""
    ttf = built.with_suffix(".ttf")
    masters = [fs for fs, _ in build.OPSZ_MASTERS]
    worst = (0.0, None)
    for lo, hi in zip(masters, masters[1:]):
        for t in (0.25, 0.5, 0.75):
            fs = lo + t * (hi - lo)
            for S in (32, 48, 56, 64, 72, 80):
                for crnr in (0, 100):
                    for ebar in (-10, 4, 10, 16):
                        gs = _font(ttf).getGlyphSet(location={"wght": 10 * S, "opsz": fs, "CRNR": crnr, "EBAR": ebar})
                        ref = reference.glyph("e", S, 0.73 * fs, crnr / 100, ebar)
                        d = outline_of(_GlyphSetFont(gs), "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)
                        worst = max(worst, (d * 0.73 * fs / 365, (round(fs, 2), S, crnr, ebar)))
    assert worst[0] <= 0.2, worst


def test_e_is_the_same_from_h_24(built):
    """The e's gap is the letter gap G, which is 26 from h 18.25 up (reference.params), so from there the oracle's e
    does not change with the size. The font blends its h 16 and h 24 masters linearly in font-size, so its e is the
    normal cut's only from the h 24 master up (at h 18.25 it is still up to 3.02 drawing units off the oracle:
    test_e_between_the_opsz_masters): font-size 32.88 (the h 24 master), 41 and 56 within 1 font unit of each other,
    only its place in the advance moves (the glyf table rounds the points after that fractional shift). At the
    smallest master the gap is wider and the curl ends lower: G 40.6, and at S 80, where the 2/3 cap would hold it at
    26.9, the 1 px floor 31.25 (26 in the normal cut)."""
    ttf = built.with_suffix(".ttf")
    for S in (32, 54, 80):
        shapes = [outline_of(instance(ttf, 10 * S, fs), "e") for fs in (24 / 0.73, 41, 56)]
        assert all(shape.boundary.hausdorff_distance(shapes[-1].boundary) <= 1.0 for shape in shapes)
        small = outline_of(instance(ttf, 10 * S, 16), "e").boundary.hausdorff_distance(shapes[-1].boundary)
        assert small > 4.0, (S, small)


def test_ebar_changes_only_e(built):
    """EBAR moves the e alone; b, t, l, a and the spacing stay as at the default."""
    ttf = built.with_suffix(".ttf")
    base = instance(ttf, 640, 56)
    for ebar in build.EBAR_RANGE:
        moved = instance(ttf, 640, 56, 100, ebar)
        for ch in "btla":
            assert area_iou(outline_of(moved, ch), outline_of(base, ch)) >= 0.9999, ch
        assert area_iou(outline_of(moved, "e"), outline_of(base, "e")) < 0.99
        for logo in (True, False):
            assert ink_gaps(ttf, "betlab", 640, 56, 100, ebar, logo) == pytest.approx(ink_gaps(ttf, "betlab", 640, 56, logo=logo), abs=1)


@pytest.mark.parametrize("crnr", [0, 100])
@pytest.mark.parametrize("ebar", list(build.EBAR_RANGE))
@pytest.mark.parametrize("h", [11.68, 12, 16, 24, 30, 36])
@pytest.mark.parametrize("S", [S for S in GRID_S if S <= 70] + [70])
def test_small_sizes_keep_white_open_at_ebar_ends(built, S, h, ebar, crnr):
    """The e's gap stays open (>= 1 px) at the EBAR ends up to S 70, the editor's heaviest weight, with sharp corners
    too: in the small cut it keeps 1 px over its 2/3 cap (reference.e_curl), which alone would leave 0.90 px at S 64,
    EBAR -10, h 12. Tightest: S 70, EBAR -10, CRNR 0, 1.0005 px at h 11.68 (1.009 px at h 12), between the e sources
    at S 64 and S 72, whose gap the font blends. (At the default EBAR test_small_sizes_keep_white_open covers S 72
    and 80.)"""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h), crnr, ebar)
    assert e_slot(inst) * h / 730 >= 1.0


@pytest.mark.parametrize("wght,opsz,crnr", [(320, 16, 0), (540, 56, 100), (800, 56, 0), (650, 30, 50)])
def test_logo_glyphs_overshoot_both_ways(built, wght, opsz, crnr):
    """In the built font the logo's ring letter e dips 9 font units under the baseline as it rises 9 over the x-height
    (2026-12-10), like the text e, o and c; the a and a.logo stand on the baseline and rise 9 (A2); b, t, l stay on the
    baseline. The e and e.logo keep it at every EBAR source (the sparse e-only sources sit at the non-default ones)."""
    from fontTools.pens.boundsPen import BoundsPen

    def ys(inst, name):
        gs = inst.getGlyphSet()
        pen = BoundsPen(gs)
        gs[name].draw(pen)
        return pen.bounds[1], pen.bounds[3]
    ttf = built.with_suffix(".ttf")
    inst = instance(ttf, wght, opsz, crnr)
    for name in ("e.logo", "e", "o", "c"):
        assert ys(inst, name) == pytest.approx((-9, 539), abs=0.5), name
    for name in ("a.logo", "a"):
        assert ys(inst, name) == pytest.approx((0, 539), abs=0.5), name
    assert ys(inst, "g") == pytest.approx((-265, 539), abs=0.5)
    for name in ("b.logo", "t.logo", "l.logo"):
        assert ys(inst, name)[0] == pytest.approx(0, abs=0.5), name
    for ebar in build.EBAR_SOURCES:
        moved = instance(ttf, wght, opsz, crnr, ebar)
        for name in ("e.logo", "e"):
            assert ys(moved, name) == pytest.approx((-9, 539), abs=0.5), (name, ebar)


def test_sparse_sources_overshoot_both_ways(built):
    """At every exact sparse source location of the built font (the e-only sources of build.sparse_sources() and the
    c-only ones of build.C_WEIGHTS, at every (opsz, CRNR) master), e, e.logo and c dip 9 font units under the
    baseline and rise 9 over the x-height: the tight bounds of the varied outline HarfBuzz draws (its glyph extents
    are the control-point box, which an off-curve point on the line would satisfy with the curve above it)."""
    from fontTools.pens.boundsPen import BoundsPen

    from helpers import _hb_font
    ttf = built.with_suffix(".ttf")
    sparse = ([(S, ebar, ("e", build.logo_name("e"))) for S, ebar in build.sparse_sources()]
              + [(S, build.EBAR_DEFAULT, ("c",)) for S in build.C_WEIGHTS])
    seen = 0
    for opsz, _ in build.OPSZ_MASTERS:
        for crnr in build.CORNERS:
            for S, ebar, names in sparse:
                font = _hb_font(ttf, 10 * S, opsz, crnr, ebar)
                for name in names:
                    pen = BoundsPen(None)
                    font.draw_glyph_with_pen(font.get_glyph_from_name(name), pen)
                    assert (pen.bounds[1], pen.bounds[3]) == pytest.approx((-9, 539), abs=0.5), (
                        name, S, ebar, opsz, crnr)
                    seen += 1
    assert seen == len(build.OPSZ_MASTERS) * len(build.CORNERS) * (2 * len(build.sparse_sources()) + len(build.C_WEIGHTS))
    assert len(build.sparse_sources()) == 31 and seen == 768


def test_static_skips_axes_the_font_lacks(built, tmp_path):
    """A three-axis (wght/opsz/CRNR) variable font, made by pinning EBAR, still gives a static instance without
    fvar instead of raising KeyError."""
    from fontTools.varLib import instancer
    three = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"EBAR": build.EBAR_DEFAULT})
    assert {a.axisTag for a in three["fvar"].axes} == {"wght", "opsz", "CRNR"}
    path = tmp_path / "three.ttf"
    three.save(str(path))
    static = TTFont(build.build_static(path))
    assert "fvar" not in static and static.getGlyphOrder() == build.GLYPH_ORDER


@pytest.mark.kern_tables
def test_sources(built):
    """432 sources: the 48 full masters plus, at every (opsz, CRNR) master location, the e alone at the rest of
    E_WEIGHTS x EBAR_SOURCES (31: the weight masters at EBAR -10, -2, 10 and 16, the e-only weights S 40, 56 and 72 at
    all five), the c at C_WEIGHTS (S 72 and the cut's kink) and the cut 2 3 5 ? at CUT_WEIGHTS (S 56). The c at S 72
    and the cut figures at S 56 share the e's sources there (build.glyph_sources): one source per location."""
    assert build.C_WEIGHTS[0] == 72 and build.C_WEIGHTS[1] == pytest.approx(78.44, abs=0.01)
    assert build.E_WEIGHTS == (32, 40, 48, 56, 64, 72, 80) and build.EBAR_SOURCES == (-10, -2, 4, 10, 16)
    assert set(build.WEIGHTS) <= set(build.E_WEIGHTS)
    assert len(build.sparse_sources()) == 7 * 5 - 4
    sources = build.glyph_sources()
    assert len(sources) == 31 + 1  # the c's kink weight is the only glyph-only location off the e's grid
    assert sources[(72, build.EBAR_DEFAULT)] == ("e", build.logo_name("e"), "c")
    assert sources[(56, build.EBAR_DEFAULT)] == ("e", build.logo_name("e"), *build.CUT_GLYPHS)
    assert build.EBAR_DEFAULT in build.EBAR_SOURCES and set(build.EBAR_RANGE) <= set(build.EBAR_SOURCES)
    per_location = len(build.WEIGHTS) + len(sources)
    with tempfile.TemporaryDirectory() as tmp:
        doc = DesignSpaceDocument.fromfile(build.write_masters(Path(tmp)))
        assert len(doc.sources) == len(build.OPSZ_MASTERS) * len(build.CORNERS) * per_location == 432
        locations = [tuple(sorted(s.location.items())) for s in doc.sources]
        assert len(set(locations)) == len(locations)


def _add_axis(src, dst, tag="CNTR"):
    """Copy of the variable font with one more fvar axis that nothing varies along (like an older build's CNTR)."""
    from fontTools.ttLib.tables import otTables
    from fontTools.ttLib.tables._f_v_a_r import Axis
    font = TTFont(src)
    for table in font.keys():
        font[table]  # decompile everything before fvar changes: gvar and HVAR read the axis count from it
    axis = Axis()
    axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue = tag, 0, 50, 100
    axis.axisNameID = font["fvar"].axes[0].axisNameID
    font["fvar"].axes.append(axis)
    for named in font["fvar"].instances:
        named.coordinates[tag] = 50
    stores = [font["HVAR"].table.VarStore]
    if "GDEF" in font and getattr(font["GDEF"].table, "VarStore", None):  # the kern feature's variations
        stores.append(font["GDEF"].table.VarStore)
    for store in stores:
        regions = store.VarRegionList
        regions.RegionAxisCount += 1
        for region in regions.Region:
            zero = otTables.VarRegionAxis()
            zero.StartCoord = zero.PeakCoord = zero.EndCoord = 0
            region.VarRegionAxis.append(zero)
    font.save(str(dst))
    return dst


def test_static_pins_axes_the_build_does_not_know(built, tmp_path):
    """A variable font with an extra axis (an older one with CNTR) still gives a static instance without fvar: every
    fvar axis is pinned, at its default unless the product pins it. Pinning only the named axes left fvar in."""
    five = _add_axis(built.with_suffix(".ttf"), tmp_path / "five.ttf")
    font = TTFont(five)
    assert [a.axisTag for a in font["fvar"].axes] == ["wght", "opsz", "CRNR", "EBAR", "CNTR"]
    assert build.static_location(font) == {"wght": 10 * export.LOGO_S, "opsz": export.LOGO_FS, "CRNR": 100,
                                           "EBAR": export.LOGO_EBAR, "CNTR": 50}
    partial = instancer.instantiateVariableFont(TTFont(five), {t: v for t, v in build.STATIC_PINS.items()})
    assert "fvar" in partial  # what the old pins gave
    static = TTFont(build.build_static(five))
    assert "fvar" not in static and static.getGlyphOrder() == build.GLYPH_ORDER


def test_unique_ids_differ_and_end_with_postscript_name(built, tmp_path):
    # build_static writes beside its input: a copy, so the shared build that other tests (and workers) read stays as is
    vf = shutil.copy(built.with_suffix(".ttf"), tmp_path)
    static = build.build_static(vf)
    ids = []
    for path in (built.with_suffix(".ttf"), static):
        n = TTFont(path)["name"]
        uid, ps = n.getDebugName(3), n.getDebugName(6)
        assert uid.endswith(ps) and ";BETL;" in uid
        ids.append(uid)
    assert ids[0] != ids[1]


def _font_files(built):
    static = built.with_name(f"betlabSans-S{export.LOGO_S}")
    return [built, built.with_suffix(".ttf"), static.with_suffix(".woff2"), static.with_suffix(".ttf")]


def test_license_names(built):  # OFL 1.1 with Reserved Font Name "betlab" (2026-12-05 owner decision)
    first = (Path(__file__).resolve().parent.parent / "OFL.txt").read_text(encoding="utf-8").splitlines()[0]
    for path in _font_files(built):
        n = TTFont(path)["name"]
        assert n.getDebugName(0) == first, path.name
        assert n.getDebugName(13) == "This Font Software is licensed under the SIL Open Font License, Version 1.1."
        assert n.getDebugName(14) == "https://openfontlicense.org/open-font-license-official-text/"


def test_embedding_is_unrestricted(built):  # OS/2.fsType 0 (installable); OFL does not allow restricting embedding
    for path in _font_files(built):
        assert TTFont(path)["OS/2"].fsType == 0, path.name


@pytest.mark.kern_tables
def test_full_master_at_an_intermediate_weight():
    """A full master can still be made at any location: it is the rule's design there, its advances and its kerns the
    rule's own (the variable font interpolates between its masters instead; the min_gap tests bound that)."""
    import math
    ufo = build.master(54, reference.NORMAL_FS, None)
    assert set(build.GLYPH_ORDER) <= set(ufo.keys()) and "feature kern" in ufo.features.text
    assert ufo["x"].width == pytest.approx(2 * spacing.text_metrics("x", 54)[2])
    for (a, b), S, op, r in ((("f", "z"), 54, 16, 0.0), (("f", "x"), 85, 16, 0.0), (("w", "f"), 85, 16, 1.0)):
        rule = math.ceil(2 * spacing.kerning(S, op, round=r).get((a, b), 0.0) - 1e-9)
        assert build.kern_value(a, b, S, op, r) == rule
        if rule:
            assert f"pos {a} {b} {rule};" in build.features(S, op, r)
    # at a full master location: the kern table (the rule raised for the interpolation between weight and corner
    # masters)
    assert build.kern_value("f", "z", 48, 16, 0.0) == math.ceil(2 * build._kern_tables(16)[0.0][("f", "z")][48] - 1e-9)


@pytest.mark.parametrize("S,h,crnr", [(48, 20, 0), (48, 16, 25), (54, None, 100)])  # off in opsz, CRNR, weight
def test_full_master_at_another_size_and_corner(S, h, crnr):
    """A full master made off the font's master locations (between the opsz or CRNR masters, or at another weight)
    lists exactly the pairs the rule kerns there, with the rule's values."""
    import math
    fs = reference.NORMAL_FS if h is None else h / 0.73
    fea = build.master(S, fs, h, corner=crnr).features.text
    rule = spacing.kerning(S, h, round=crnr / 100)
    lines = [line.strip() for line in fea.splitlines() if line.strip().startswith("pos ")]
    assert lines == [f"pos {a} {b} {math.ceil(2 * k - 1e-9)};" for (a, b), k in sorted(rule.items())]


@pytest.mark.kern_tables
def test_master_locations_are_recognised_however_named():
    """The normal cut is the normal cut whether named None or by a height from NORMAL_H up; an unkerned pair at a
    master location is 0."""
    assert build.kern_value("f", "z", 48, None, 0.0) == build.kern_value("f", "z", 48, reference.NORMAL_H, 0.0)
    assert build.kern_value("a", "b", 48, 16, 0.0) == 0
    assert build.kern_value("f", "z", 48 + 5e-8, 16, 0.0) == build.kern_value("f", "z", 48, 16, 0.0)
