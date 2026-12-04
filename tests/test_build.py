import pytest
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from betlab_font import build, export, raster, reference
from helpers import area_iou, e_slot, ink_gaps, instance, outline_of, reference_gaps


def test_axes_and_glyphs(built):
    f = TTFont(built.with_suffix(".ttf"))
    assert {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} == {"wght": (320, 640, 800), "opsz": (16, 33, 33)}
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
    assert "fvar" not in f and f.getGlyphOrder() == build.GLYPH_ORDER
    assert f["name"].getDebugName(1) == "betlab Wordmark Draft"
    vf = instance(built.with_suffix(".ttf"), 10 * export.LOGO_S, export.LOGO_FS)
    # saving rounds coordinates to whole font units; the in-memory instance keeps fractions
    assert area_iou(outline_of(f, "b"), outline_of(vf, "b")) >= 0.999
    assert TTFont(static.with_suffix(".woff2")).getGlyphOrder() == build.GLYPH_ORDER
