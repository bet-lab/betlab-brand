import functools

import pytest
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
    assert f["name"].getDebugName(1) == "betlab Wordmark Draft"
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
    static = built.with_name(f"betlabWordmarkDraft-S{export.LOGO_S}.ttf")
    assert static.exists() and static.with_suffix(".woff2").exists()
    f = TTFont(static)
    assert "fvar" not in f and f.getGlyphOrder() == build.GLYPH_ORDER  # CRNR 100 and EBAR 4 pinned as well
    assert f["name"].getDebugName(1) == "betlab Wordmark Draft"
    vf = instance(built.with_suffix(".ttf"), 10 * export.LOGO_S, export.LOGO_FS)
    # saving rounds coordinates to whole font units; the in-memory instance keeps fractions
    assert area_iou(outline_of(f, "b"), outline_of(vf, "b")) >= 0.999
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
    """507 sources: the 48 full masters plus the e alone at the rest of E_WEIGHTS x EBAR_SOURCES, at every
    (opsz, CRNR) master location, plus the e at the small cut's slot branch point (KINK_S, h 24) per CRNR."""
    assert len(build.sparse_sources()) == 7 * 6 - 4
    assert len(build.OPSZ_MASTERS) * len(build.CORNERS) * (len(build.WEIGHTS) + len(build.sparse_sources())) == 504
    assert len(build.CORNERS) * len(build.KINK_EBARS) == 3
    assert build.EBAR_DEFAULT in build.EBAR_SOURCES and set(build.EBAR_RANGE) <= set(build.EBAR_SOURCES)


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
