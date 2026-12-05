import pytest
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from betlab_font import build, export, raster, reference
from helpers import area_iou, e_slot, ink_gaps, instance, outline_of, reference_gaps


def test_axes_and_glyphs(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} == {"wght": (320, 640, 800), "opsz": (16, 33, 33), "CRNR": (0, 100, 100),
                                                                                       "CNTR": (60, 100, 100), "EBAR": (0, 0, 6)}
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


@pytest.mark.parametrize("S,fs", [(48, 33), (72, 33), (64, 18), (32, 16), (80, 16)])
def test_instances_match_reference(built, S, fs):  # Review Focus 1
    inst = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"wght": S * 10, "opsz": fs})
    h = 0.73 * fs; op = h if h <= 24 else None
    for ch in "betla":
        assert raster.iou(outline_of(inst, ch, unscale=2.0), reference.glyph(ch, S, op)) >= 0.99


@pytest.mark.parametrize("crnr", [0, 50])
@pytest.mark.parametrize("S,fs", [(48, 33), (72, 33), (64, 18), (40, 16), (80, 16)])
def test_corner_instances_match_reference(built, S, fs, crnr):
    """CRNR c is the oracle at round c / 100: 0 = sharp corners, 50 = fillets of half the radius."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    h = 0.73 * fs; op = h if h <= 24 else None
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100)
        assert raster.iou(outline_of(inst, ch, unscale=2.0), ref) >= 0.99, ch
        assert area_iou(outline_of(inst, ch, unscale=2.0), ref) >= 0.99, ch


def test_corner_axis_default_is_the_rounded_master(built):
    """The default location (wght 640, opsz 33, CRNR 100) is the round = 1 master; CRNR 0 cuts the l square."""
    ttf = built.with_suffix(".ttf")
    assert area_iou(outline_of(TTFont(ttf), "b", unscale=2.0), reference.glyph("b", 64)) >= 0.995
    l = outline_of(instance(ttf, 640, 33, 0), "l", unscale=2.0)
    assert area_iou(l, l.envelope) >= 0.999 and area_iou(outline_of(TTFont(ttf), "l", unscale=2.0), l.envelope) < 0.999


def test_corner_does_not_change_spacing(built):
    ttf = built.with_suffix(".ttf")
    assert ink_gaps(ttf, "betlab", 640, 33, 0) == pytest.approx(ink_gaps(ttf, "betlab", 640, 33), abs=1)


def test_spacing(built):  # 기본 위치(wght 640, opsz 33)에서 betlab을 짠 잉크 상자 사이
    assert ink_gaps(built.with_suffix(".ttf"), "betlab", wght=640, opsz=33) == pytest.approx([2 * g for g in reference_gaps(64)], abs=1)


GRID_S = (32, 40, 48, 56, 64, 72, 80)


def _opsz(h: float) -> float:
    """opsz (CSS font-size) for wordmark height h px, clamped to the axis."""
    return min(max(h / 0.73, 16), 33)


@pytest.mark.parametrize("h", [12, 16, 24])
@pytest.mark.parametrize("S", GRID_S)
def test_small_sizes_keep_white_open(built, S, h):
    """Spec check on the built font: at small sizes the e slot and every letter gap are >= 1 px."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    px = h / 730  # px per font unit at wordmark height h
    assert e_slot(inst) * px >= 1.0
    assert min(ink_gaps(built.with_suffix(".ttf"), "betlab", S * 10, _opsz(h))) * px >= 1.0


@pytest.mark.parametrize("h", [12, 16, 24, 48])
@pytest.mark.parametrize("S", GRID_S)
def test_grid_matches_reference(built, S, h):
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h))
    op = h if h <= 24 else None
    for ch in "betla":
        assert area_iou(outline_of(inst, ch, unscale=2.0), reference.glyph(ch, S, op)) >= 0.99, ch


def test_static_default_weight(built):  # spec "만들 것" 1: 기본 굵기 정적 판
    static = built.with_name(f"betlabWordmarkDraft-S{export.LOGO_S}.ttf")
    assert static.exists() and static.with_suffix(".woff2").exists()
    f = TTFont(static)
    assert "fvar" not in f and f.getGlyphOrder() == build.GLYPH_ORDER  # CRNR pinned at 100 as well
    assert f["name"].getDebugName(1) == "betlab Wordmark Draft"
    vf = instance(built.with_suffix(".ttf"), 10 * export.LOGO_S, export.LOGO_FS)
    # saving rounds coordinates to whole font units; the in-memory instance keeps fractions
    assert area_iou(outline_of(f, "b"), outline_of(vf, "b")) >= 0.999
    assert TTFont(static.with_suffix(".woff2")).getGlyphOrder() == build.GLYPH_ORDER


@pytest.mark.parametrize("crnr", [25, 50, 75])
@pytest.mark.parametrize("fs", [16, 33])
@pytest.mark.parametrize("S", [48, 64, 80])
def test_corner_instances_follow_reference_outline(built, S, fs, crnr):
    """Between the corner masters the compiled font stays within 1 drawing unit (2 font units) of the oracle
    outline at round = CRNR / 100, Hausdorff distance, for every glyph. With only CRNR 0 and 100 masters the
    e was 1.6 units off at CRNR 50 (S 80, font-size 16)."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr)
    h = 0.73 * fs; op = h if h <= 24 else None
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100)
        d = outline_of(inst, ch, unscale=2.0).boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


# (S, font-size, CNTR, EBAR, CRNR): between the CNTR and EBAR sources and at their ends, at weights and sizes
# where the default-contrast font itself is within 1 drawing unit of the oracle (between weight masters at
# small sizes it is not: 2.46 at S 72, font-size 16, before these axes).
CE_POINTS = [(48, 33, 70, 1.5, 100), (64, 33, 85, 4.5, 100), (80, 33, 60, 6, 100), (56, 33, 65, 4, 100),
             (32, 33, 100, 6, 100), (40, 16, 75, 3, 100), (64, 16, 90, 6, 100), (80, 16, 70, 2, 100),
             (48, 16, 60, 0, 100), (64, 33, 80, 3, 50), (80, 16, 85, 4.5, 0)]


@pytest.mark.parametrize("S,fs,cntr,ebar,crnr", CE_POINTS)
def test_contrast_and_ebar_instances_match_reference(built, S, fs, cntr, ebar, crnr):
    """CNTR c, EBAR e is the oracle at contrast c / 100 and the bar e drawing units up: IoU >= 0.99 (raster and
    area) and the outline within 1 drawing unit (Hausdorff) for every glyph."""
    inst = instance(built.with_suffix(".ttf"), S * 10, fs, crnr, cntr, ebar)
    h = 0.73 * fs; op = h if h <= 24 else None
    for ch in "betla":
        ref = reference.glyph(ch, S, op, crnr / 100, cntr / 100, ebar)
        ours = outline_of(inst, ch, unscale=2.0)
        assert raster.iou(ours, ref) >= 0.99, ch
        assert area_iou(ours, ref) >= 0.99, ch
        d = ours.boundary.hausdorff_distance(ref.boundary)
        assert d <= 1.0, (ch, d)


def test_contrast_and_ebar_change_only_e_and_t(built):
    """CNTR moves e and t, EBAR only e; b, l, a and the spacing stay as at the default."""
    ttf = built.with_suffix(".ttf")
    base, light = instance(ttf, 640, 33), instance(ttf, 640, 33, 100, 60, 6)
    for ch in "bla":
        assert area_iou(outline_of(light, ch), outline_of(base, ch)) >= 0.9999, ch
    assert area_iou(outline_of(instance(ttf, 640, 33, 100, 100, 6), "t"), outline_of(base, "t")) >= 0.9999
    for ch in "et":
        assert area_iou(outline_of(light, ch), outline_of(base, ch)) < 0.99, ch
    assert ink_gaps(ttf, "betlab", 640, 33, 100, 60, 6) == pytest.approx(ink_gaps(ttf, "betlab", 640, 33), abs=1)


@pytest.mark.parametrize("cntr,ebar", [(60, 0), (60, 6), (100, 6)])
@pytest.mark.parametrize("h", [12, 16, 24])
@pytest.mark.parametrize("S", GRID_S)
def test_small_sizes_keep_white_open_at_contrast_and_ebar_ends(built, S, h, cntr, ebar):
    """The e slot stays open (>= 1 px) at the CNTR and EBAR ends: the bar moves up and the slot with it."""
    inst = instance(built.with_suffix(".ttf"), S * 10, _opsz(h), 100, cntr, ebar)
    assert e_slot(inst) * h / 730 >= 1.0


@pytest.mark.parametrize("crnr", [0, 50, 100])
@pytest.mark.parametrize("ebar", [0, 3, 6])
@pytest.mark.parametrize("cntr", [93, 96, 97, 98])
def test_e_near_full_contrast_in_deep_slot_regime(built, cntr, ebar, crnr):
    """Heavy weight, small cut (S 80, font-size 16): the e's lower terminal tangency moves sharply along CNTR
    90..100. The e stays within 1 drawing unit of the oracle (it was 3.13 at CNTR 97, EBAR 0, CRNR 100)."""
    inst = instance(built.with_suffix(".ttf"), 800, 16, crnr, cntr, ebar)
    ref = reference.glyph("e", 80, round(0.73 * 16, 6), crnr / 100, cntr / 100, ebar)
    d = outline_of(inst, "e", unscale=2.0).boundary.hausdorff_distance(ref.boundary)
    assert d <= 1.0, d


def test_static_skips_axes_the_font_lacks(built, tmp_path):
    """A three-axis (wght/opsz/CRNR) variable font, made by pinning CNTR and EBAR, still gives a static
    instance without fvar instead of raising KeyError."""
    from fontTools.varLib import instancer
    three = instancer.instantiateVariableFont(TTFont(built.with_suffix(".ttf")), {"CNTR": 100, "EBAR": 0})
    assert {a.axisTag for a in three["fvar"].axes} == {"wght", "opsz", "CRNR"}
    path = tmp_path / "three.ttf"
    three.save(str(path))
    static = TTFont(build.build_static(path))
    assert "fvar" not in static and static.getGlyphOrder() == build.GLYPH_ORDER
