import functools
import tempfile
from pathlib import Path

import pytest
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from betlab_font import build, export, raster, reference
from helpers import area_iou, e_slot, ink_gaps, instance, outline_of, reference_gaps

E = build.EBAR_DEFAULT  # the font's default e bar (export.LOGO_EBAR): the oracle at ebar 4


def test_axes_and_glyphs(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} == {"wght": (320, 640, 800), "opsz": (16, 56, 56), "CRNR": (0, 100, 100),
                                                                                       "EBAR": (-10, 4, 16)}
    assert f.getGlyphOrder() == build.GLYPH_ORDER == [".notdef", "space", "b", "e", "t", "l", "a"]


def test_names_and_cmap(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert f["name"].getDebugName(1) == "betlab Sans"
    assert f.getBestCmap() == {0x20: "space", 0x61: "a", 0x62: "b", 0x65: "e", 0x6C: "l", 0x74: "t"}
    assert f["head"].unitsPerEm == 1000 and f["OS/2"].sxHeight == 530
    assert (f["hhea"].ascent, f["hhea"].descent, f["hhea"].lineGap) == (730, 0, 0)


def test_woff2_is_the_same_font(built):
    woff2, ttf = TTFont(built), TTFont(built.with_suffix(".ttf"))
    assert woff2.flavor == "woff2" and woff2.getGlyphOrder() == ttf.getGlyphOrder()


@pytest.mark.parametrize("S,fs", [(48, 56), (72, 56), (64, 18), (32, 16), (80, 16), (48, 44)])
def test_instances_match_reference(built, S, fs):  # Review Focus 1
    inst = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"wght": S * 10, "opsz": fs})
    op = 0.73 * fs  # the oracle picks the cut (small, transition, normal) from the height
    for ch in "betla":
        assert raster.iou(outline_of(inst, ch, unscale=2.0), reference.glyph(ch, S, op, ebar=E)) >= 0.99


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


def test_corner_does_not_change_spacing(built):
    ttf = built.with_suffix(".ttf")
    assert ink_gaps(ttf, "betlab", 640, 56, 0) == pytest.approx(ink_gaps(ttf, "betlab", 640, 56), abs=1)


def test_spacing(built):  # 기본 위치(wght 640, opsz 56)에서 betlab을 짠 잉크 상자 사이
    assert ink_gaps(built.with_suffix(".ttf"), "betlab", wght=640, opsz=56) == pytest.approx([2 * g for g in reference_gaps(64)], abs=1)


GRID_S = (32, 40, 48, 56, 64, 72, 80)


def _opsz(h: float) -> float:
    """opsz (CSS font-size) for wordmark height h px, clamped to the axis."""
    return min(max(h / 0.73, 16), 56)


@pytest.mark.parametrize("h", [12, 16, 24, 26, 30, 36, 40, 41])
@pytest.mark.parametrize("S", GRID_S)
def test_small_sizes_keep_white_open(built, S, h):
    """Spec check on the built font: up to h 41 (small cut and transition) the e slot and every letter gap are
    >= 1 px. With the old jump to the normal cut above h 24 the slot was 0.74 px at h 30 (S 32)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    px = h / 730  # px per font unit at wordmark height h
    assert e_slot(inst) * px >= 1.0
    assert min(ink_gaps(built.with_suffix(".ttf"), "betlab", S * 10, _opsz(h))) * px >= 1.0


@pytest.mark.parametrize("h", [12, 16, 24, 30, 36, 48])
@pytest.mark.parametrize("S", GRID_S)
def test_grid_matches_reference(built, S, h):
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    op = h  # 48 px is past font-size 56: the normal cut
    for ch in "betla":
        assert area_iou(outline_of(inst, ch, unscale=2.0), reference.glyph(ch, S, op, ebar=E)) >= 0.99, ch


TRANSITION = [(S, fs) for S in (32, 40, 48, 64) for fs in (36, 41.1, 44, 49.3, 52)]


@pytest.mark.parametrize("S,fs", TRANSITION)
def test_transition_instances_follow_reference(built, S, fs):
    """Between the h 24 master (font-size 32.88) and the normal master (56) the font interpolates the oracle's
    transition: area IoU >= 0.99 and every glyph within 1 drawing unit (Hausdorff). (Raster IoU is not used:
    the l at S 40 scores 0.988 at every opsz, the instancer rounding its 83.75-unit width to whole units.)"""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs)
    for ch in "betla":
        ref = reference.glyph(ch, S, 0.73 * fs, ebar=E)
        ours = outline_of(inst, ch, unscale=2.0)
        assert area_iou(ours, ref) >= 0.99, ch
        d = ours.boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


@pytest.mark.parametrize("S", (32, 40, 48))
def test_transition_e_slot_measured_in_the_font(built, S):
    """The e slot measured in the built font follows the oracle within 1.5 font units through the band (the glyf
    table rounds both edges and their end points to whole font units: S 48 measures 1.1 over the oracle even at
    the masters with the 0.36 S slot), and stays >= 1 px."""
    for h in (26, 30, 36, 40):
        slot = e_slot(instance(built.with_suffix(".ttf"), S * 10, _opsz(h)))
        assert slot == pytest.approx(2 * reference.params(S, h)["slot"], abs=1.5), h
        assert slot * h / 730 >= 1.0, h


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
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100, E)
        d = outline_of(inst, ch, unscale=2.0).boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


# (S, font-size, EBAR, CRNR): between and at the e-only EBAR sources, between the e-only weight sources
# (S 40, 56, 72), at the axis ends, away from the deep-slot switch (test below).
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


@pytest.mark.parametrize("fs", [fs for fs, _ in build.OPSZ_MASTERS])
def test_e_follows_reference_along_ebar(built, fs):
    """The e against the oracle over S 32..70 (the editor's weights), CRNR 0/50/100 and EBAR -10..16 at each
    opsz master: within 1 drawing unit everywhere but the deep-slot switch at font-size 16 (S 57..70, EBAR <= 2,
    where the lower terminal moves as a square root), which stays within 3.5 (measured 3.2 at S 63, EBAR -10,
    CRNR 0: 0.1 px at that size)."""
    ttf = built.with_suffix(".ttf")
    worst_in, worst_out = 0.0, 0.0
    for S in range(32, 71, 3):
        for crnr in (0, 50, 100):
            for ebar in range(-10, 17, 2):
                d = _e_error(ttf, S, fs, crnr, ebar)
                if fs == 16 and S >= 57 and ebar <= 2:
                    worst_in = max(worst_in, d)
                else:
                    worst_out = max(worst_out, d)
    assert worst_out <= 1.0 and worst_in <= 3.5, (worst_out, worst_in)


def test_ebar_changes_only_e(built):
    """EBAR moves the e alone; b, t, l, a and the spacing stay as at the default."""
    ttf = built.with_suffix(".ttf")
    base = instance(ttf, 640, 56)
    for ebar in build.EBAR_RANGE:
        moved = instance(ttf, 640, 56, 100, ebar)
        for ch in "btla":
            assert area_iou(outline_of(moved, ch), outline_of(base, ch)) >= 0.9999, ch
        assert area_iou(outline_of(moved, "e"), outline_of(base, "e")) < 0.99
        assert ink_gaps(ttf, "betlab", 640, 56, 100, ebar) == pytest.approx(ink_gaps(ttf, "betlab", 640, 56), abs=1)


@pytest.mark.parametrize("ebar", list(build.EBAR_RANGE))
@pytest.mark.parametrize("h", [12, 16, 24, 30, 36])
@pytest.mark.parametrize("S", GRID_S)
def test_small_sizes_keep_white_open_at_ebar_ends(built, S, h, ebar):
    """The e slot stays open (>= 1 px) at the EBAR ends: the bar moves and the slot with it."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h), 100, ebar)
    assert e_slot(inst) * h / 730 >= 1.0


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


def test_sources(built):
    """894 sources: the 48 full masters plus the e alone at the rest of E_WEIGHTS x EBAR_SOURCES, at every
    (opsz, CRNR) master location (504); the full e grid at the e-only opsz locations h 18, 20, 22 (378); and the
    e on the small cut's slot branch curve at h 18, 20, 22 and 24 per CRNR (12)."""
    assert len(build.sparse_sources()) == 7 * 6 - 4
    assert len(build.OPSZ_MASTERS) * len(build.CORNERS) * (len(build.WEIGHTS) + len(build.sparse_sources())) == 504
    assert [h for _, h in build.E_OPSZ] == [18, 20, 22]
    assert len(build.E_OPSZ) * len(build.CORNERS) * len(build.E_WEIGHTS) * len(build.EBAR_SOURCES) == 378
    assert [(round(S, 2), h) for S, _, h, _ in build.kink_sources()] == [(73.23, 18), (65.9, 20), (59.91, 22),
                                                                        (54.92, 24)]
    assert len(build.CORNERS) * len(build.kink_sources()) == 12
    assert build.EBAR_DEFAULT in build.EBAR_SOURCES and set(build.EBAR_RANGE) <= set(build.EBAR_SOURCES)
    with tempfile.TemporaryDirectory() as tmp:
        doc = DesignSpaceDocument.fromfile(build.write_masters(Path(tmp)))
        assert len(doc.sources) == 894


@pytest.mark.parametrize("ebar", [-10, 4, 16])
@pytest.mark.parametrize("crnr", [0, 50, 100])
@pytest.mark.parametrize("h", [24, 24.5, 25, 26])
@pytest.mark.parametrize("S", [53, build.KINK_S, 56])
def test_e_across_the_small_cut_slot_branch_point(built, S, h, crnr, ebar):
    """At the h 24 master the small cut's slot max(0.36 S, 1.3 * 365 / h) switches branch at S 54.92, between the
    S 48 and S 56 e sources, and keeps that kink through the transition. The e-only sources at build.KINK_S keep
    the e within 1 drawing unit of the oracle (Hausdorff, worst 0.52) and its slot within 1 font unit of the rule;
    without them the slot was 1.41 font units off at S 54.92, h 24, CRNR 0, EBAR -10."""
    inst = instance(built.with_suffix(".ttf"), S * 10, h / 0.73, crnr, ebar)
    ref = reference.glyph("e", S, h, crnr / 100, ebar)
    d = outline_of(inst, "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)
    assert d <= 1.0, d
    assert e_slot(inst) == pytest.approx(2 * reference.params(S, h, ebar=ebar)["slot"], abs=1.0)


def _rule_slot(S, h, ebar):
    return 2 * reference.params(S, h, ebar=ebar)["slot"]  # font units


def _e_at(ttf, S, h, crnr, ebar):
    """The e at (S, h, CRNR, EBAR) straight from the variable font's glyph set (no instancer rounding):
    (slot in font units, Hausdorff distance to the oracle e in drawing units)."""
    font = _GlyphSetFont(_font(ttf).getGlyphSet(location={"wght": 10 * S, "opsz": h / 0.73, "CRNR": crnr,
                                                          "EBAR": ebar}))
    ref = reference.glyph("e", S, h, crnr / 100, ebar)
    return e_slot(font), outline_of(font, "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)


def test_e_follows_the_small_cut_between_h16_and_h24(built):
    """Between the h 16 and h 24 masters the small cut's slot max(0.36 S, 1.3 * 365 / h) is 1 / h, and its branch
    point S = 1318 / h runs through the editor's weights (S 70 at h 18.83). Over S 54..70 x h 16..24 (0.5 px) x
    CRNR 0/50/100 x EBAR -10/4/16 the font's e slot stays within 1.5 font units of the rule and the e within 1
    drawing unit of the oracle (measured 1.12 and 0.97). With only the opsz masters it was 5.7 font units and 4.0
    drawing units off (S 66, h 20 and S 68, h 19.5); at S 70, h 19 the slot measured 55.81 against 50.40."""
    ttf = str(built.with_suffix(".ttf"))
    worst_slot, worst_d = (0.0, None), (0.0, None)
    for S in range(54, 71, 2):
        for h in [16 + i / 2 for i in range(17)]:
            for crnr in (0, 50, 100):
                for ebar in (-10, 4, 16):
                    slot, d = _e_at(ttf, S, h, crnr, ebar)
                    worst_slot = max(worst_slot, (abs(slot - _rule_slot(S, h, ebar)), (S, h, crnr, ebar)))
                    worst_d = max(worst_d, (d, (S, h, crnr, ebar)))
    assert worst_slot[0] <= 1.5 and worst_d[0] <= 1.0, (worst_slot, worst_d)


@pytest.mark.parametrize("ebar", [-10, 4, 16])
@pytest.mark.parametrize("crnr", [0, 50, 100])
@pytest.mark.parametrize("dh", [-0.75, -0.25, 0.25, 0.75])
@pytest.mark.parametrize("S", [60, 65, 70])
def test_e_around_the_slot_branch_inside_the_small_cut(built, S, dh, crnr, ebar):
    """Just below (1 / h branch) and above (0.36 S branch) the branch height h_b = 1318 / S (21.97, 20.28 and 18.83
    px for S 60, 65, 70), the instanced font's e slot is within 1.5 font units of the rule and the e within 1
    drawing unit of the oracle (Hausdorff)."""
    h = 1.3 * reference.H / (reference._K["slot"] * S) + dh
    assert (reference.params(S, h)["slot"] > reference._K["slot"] * S) == (dh < 0)
    inst = instance(built.with_suffix(".ttf"), S * 10, h / 0.73, crnr, ebar)
    ref = reference.glyph("e", S, h, crnr / 100, ebar)
    assert e_slot(inst) == pytest.approx(_rule_slot(S, h, ebar), abs=1.5)
    d = outline_of(inst, "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)
    assert d <= 1.0, d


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
    regions = font["HVAR"].table.VarStore.VarRegionList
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
    static = build.build_static(built.with_suffix(".ttf"))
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
