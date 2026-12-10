"""Text spacing (side-white fit, depth 20) and minimum-distance kerning, on the oracle outlines."""
import pytest

from betlab_font import reference as R
from betlab_font import spacing, symbols


def test_side_white_of_a_bar_and_a_disc():
    from shapely.geometry import Point, box
    wl, wr, x0, x1 = spacing.side_white(box(10, 0, 40, 265))
    assert (wl, wr, x0, x1) == pytest.approx((0, 0, 10, 40))
    wl, wr, x0, x1 = spacing.side_white(Point(132.5, 132.5).buffer(132.5, 256))
    assert wl == pytest.approx(wr, abs=1e-6) and 0 < wl < spacing.DEPTH and (x0, x1) == pytest.approx((0, 265), abs=0.01)
    # rows without ink count as the full depth
    wl, _, _, _ = spacing.side_white(box(0, 0, 30, 132))  # 133 of the 265 rows (y = 132.5 .. 264.5) are empty
    assert wl == pytest.approx(spacing.DEPTH * 133 / 265)


def test_half_gap_from_the_logo_pairs():
    """h = half the mean white of betlab's five pairs under the logo spacing, measured with today's logo e (EBAR 4,
    the curled lower stroke of 2026-12-10): 21.04 at S 54 (20.82 with the level arm before it; the specimens' 21.11
    was measured with the e at EBAR 0). The small cut adds (G - 26) / 2."""
    assert spacing.half_gap(54) == pytest.approx(21.04, abs=0.01)
    G = R.full_params(54, 11.68)["G"]
    assert spacing.half_gap(54, 11.68) == pytest.approx(spacing.half_gap(54) + (G - 26) / 2)
    assert spacing.half_gap(54, 30) == pytest.approx(spacing.half_gap(54))  # G is 26 again from h 18.25


@pytest.mark.parametrize("S,op", [(32, None), (54, None), (80, None), (54, 11.68), (70, 16)])
def test_every_pair_has_white_2h(S, op):
    """SB = h - w(20) on each side, so every pair's white (the gap between their band inks plus both side whites)
    is 2h."""
    h = spacing.half_gap(S, op)
    for a, b in [("b", "e"), ("l", "l"), ("a", "t"), ("e", "e"), ("t", "a")]:
        _, lsb_a, adv_a = spacing.text_metrics(a, S, op)
        _, lsb_b, _ = spacing.text_metrics(b, S, op)
        _, wr_a, x0_a, x1_a = spacing.side_white(R.glyph(a, S, op, 1.0, spacing.EBAR))
        wl_b = spacing.side_white(R.glyph(b, S, op, 1.0, spacing.EBAR))[0]
        rsb_a = adv_a - lsb_a - (x1_a - x0_a)
        assert rsb_a + wr_a + lsb_b + wl_b == pytest.approx(2 * h, abs=2 * spacing.QUANTUM / 2)


def test_text_metrics_place_the_band_ink():
    dx, lsb, adv = spacing.text_metrics("l", 54)
    wl, wr, x0, x1 = spacing.side_white(R.glyph("l", 54, None, 1.0, spacing.EBAR))
    assert wl < 0.2 and dx == pytest.approx(lsb - x0) and lsb == pytest.approx(spacing.half_gap(54) - wl, abs=0.25)
    assert (2 * dx) == round(2 * dx)  # whole font units
    assert adv == pytest.approx(spacing.half_gap(54) - wl + (x1 - x0) + spacing.half_gap(54) - wr)


def test_min_gap_rule():
    """0.6 G (15.6) in the normal cut; 1.3 px in the small cut; linear in h through the transition."""
    assert spacing.min_gap(None) == pytest.approx(15.6)
    assert spacing.min_gap(R.NORMAL_H) == pytest.approx(15.6) and spacing.min_gap(48) == pytest.approx(15.6)
    assert spacing.min_gap(16) == pytest.approx(1.3 * 365 / 16)
    assert spacing.min_gap(11.68) == pytest.approx(1.3 * 365 / 11.68)
    assert spacing.min_gap(24) == pytest.approx(1.3 * 365 / 24)
    mid = (24 + R.NORMAL_H) / 2
    assert spacing.min_gap(mid) == pytest.approx((1.3 * 365 / 24 + 15.6) / 2)
    for h in (8, 11.68, 16, 20, 24, 30, 40):
        assert spacing.min_gap(h) * h / 365 >= 1.0


NAMES = spacing.glyph_names()
LETTER_NAMES = tuple(n for n in NAMES if n.removesuffix(".logo") in R.LETTERS)  # the lowercase and its logo glyphs


def test_glyph_names():
    assert NAMES == [*"abcdefghijklmnopqrstuvwxyz", *symbols.NAMES, *(f + ".tf" for f in symbols.FIGURES),
                     "a.logo", "b.logo", "e.logo", "l.logo", "t.logo"]


def test_pairs_meet_logo_glyphs_only_outside_the_word():
    got = spacing.pairs()
    assert ("b", "b.logo") in got and ("b.logo", "e") in got and ("e", "e") in got
    assert ("b", "e.logo") not in got and ("e.logo", "a") not in got and ("b.logo", "e.logo") not in got
    text = 26 + len(symbols.NAMES) + len(symbols.FIGURES)
    assert len(got) == text * text - len(symbols.FIGURES) ** 2 + 2 * text  # tabular figures do not kern together


@pytest.mark.parametrize("S,op", [(32, None), (54, None), (80, None), (54, 11.68), (54, 24), (80, 16), (40, 30)])
def test_kerning_brings_close_pairs_to_min_gap(S, op):
    kern = spacing.kerning(S, op)
    dmin = spacing.min_gap(op)
    assert set(kern) <= set(spacing.pairs())
    for (a, b), k in kern.items():
        assert k > 0 and spacing.ink_distance(a, b, S, op, k) == pytest.approx(dmin, abs=0.01)
    for a, b in spacing.pairs():
        assert spacing.ink_distance(a, b, S, op, kern.get((a, b), 0.0)) >= dmin - 0.01, (a, b)


def test_kerning_at_the_logo_weight():
    """At S 54 in the normal cut the rule moves 42 pairs apart (the specimens had 39 with their slightly looser h):
    j after a descender, and diagonals and open sides whose top corners nearly meet. Nothing among b e t l a; in the
    small cut the 1.3 px rule also moves the round pairs (b-e 9.65 at h 11.68). (With the e's level arm, before
    2026-12-10: 41, with e-x and without e-d and e-q, both under 0.06 now.)"""
    kern = spacing.kerning(54, names=LETTER_NAMES)
    assert len(kern) == 42
    assert {("g", "j"), ("q", "j"), ("y", "j"), ("j", "j"), ("v", "v"), ("x", "x"), ("k", "v"), ("r", "v")} <= set(kern)
    assert not any(a in "betla" and b in "betla" for a, b in kern)
    assert spacing.kerning(54, 11.68, names=LETTER_NAMES)[("b", "e")] == pytest.approx(9.65, abs=0.05)


def test_logo_glyphs_keep_the_logo_spacing():
    """A .logo glyph sits where reference.sidebearings puts it."""
    for S, op in [(54, None), (32, 11.68)]:
        logo = R.sidebearings(S, op)
        for ch in "betla":
            dx, lsb, adv = spacing.metrics(R.logo_name(ch), S, op)
            assert (dx, lsb, adv) == pytest.approx((logo[ch][0], logo[ch][0], logo[ch][1]))
