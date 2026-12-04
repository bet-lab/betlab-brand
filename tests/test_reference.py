import pytest

from betlab_font import reference as R, checks as C


def test_old_logo_values_at_S64():
    f = C.white_features(64)
    assert round(f["e 틈"], 1) == 18.0 and round(f["e 위 속공간"], 1) == 53.0 and round(f["e 아래 속공간"], 1) == 47.0


def test_square_root_contrast_above_64():
    assert R.params(80)["e_tb"] == pytest.approx(0.922 * 64 * (80 / 64) ** 0.5, rel=1e-3)


def test_small_size_widens_slot_and_gap():
    p = R.params(64, opsz_h=16)
    assert p["slot"] == pytest.approx(1.3 * 365 / 16) and p["G"] == pytest.approx(1.3 * 365 / 16)


@pytest.mark.parametrize("S", [32, 40, 48, 56, 64, 72, 80])
@pytest.mark.parametrize("h", [12, 16, 24, 48, None])
def test_grid_passes(S, h):
    assert C.verdict(S, h, opsz_h=h if h and h <= 24 else None) == []


def test_S88_fails():
    assert C.verdict(88, None) != []


def test_glyph_y_up_and_box_at_zero():
    g = R.glyph("b", 64)
    assert g.bounds[0] == pytest.approx(0) and g.bounds[1] >= -1 and g.bounds[3] == pytest.approx(365)


from betlab_font import build as B  # noqa: E402

CNTR_ENDS = [c / 100 for c in B.CONTRAST_RANGE]
EBAR_ENDS = list(B.EBAR_RANGE)


def test_new_arguments_default_to_todays_values():
    for S in (32, 54, 64, 80):
        for op in (None, 11.68, 16, 24):
            assert R.params(S, op, 1.0, 1.0, 0.0) == R.params(S, op)


@pytest.mark.parametrize("ebar", EBAR_ENDS)
@pytest.mark.parametrize("contrast", CNTR_ENDS)
@pytest.mark.parametrize("S", [32, 40, 48, 56, 64, 72, 76, 80])
@pytest.mark.parametrize("h", [12, 16, 24, 48, None])
def test_grid_passes_at_contrast_and_ebar_ends(S, h, contrast, ebar):
    assert C.verdict(S, h, h if h and h <= 24 else None, contrast, ebar) == []


def test_ebar_range_is_inside_the_envelope():
    """For every weight 32..80 and both contrast ends, the EBAR range stays inside the room the counters have
    above 0.45 S. At S 80, CNTR 100 the lower opening is at its limit already, so the bar cannot go down."""
    lo, hi = B.EBAR_RANGE
    for contrast in CNTR_ENDS:
        for S in [32 + i / 2 for i in range(97)]:
            down, up = C.ebar_room(S, contrast)
            assert -down <= lo and hi <= up, (S, contrast, down, up)
    assert C.ebar_room(80, 1.0) == pytest.approx((0.38, 7.09), abs=0.01)


def test_contrast_scales_the_horizontal_strokes_only():
    p, q = R.params(64), R.params(64, contrast=0.6)
    assert q["bar"][1] - q["bar"][0] == pytest.approx(0.6 * (p["bar"][1] - p["bar"][0]))
    assert sum(q["bar"]) == pytest.approx(sum(p["bar"]))  # the bar centre stays
    assert q["e_tb"] == pytest.approx(0.6 * p["e_tb"])
    assert q["tbar"][1] - 150 == pytest.approx(0.6 * (p["tbar"][1] - 150))
    assert {k: q[k] for k in ("S", "slot", "lw", "corner", "G")} == {k: p[k] for k in ("S", "slot", "lw", "corner", "G")}


def test_ebar_moves_the_bar_up():
    p, q = R.params(64), R.params(64, ebar=6)
    assert q["bar"] == pytest.approx((p["bar"][0] - 6, p["bar"][1] - 6))  # image y is down
    assert {k: v for k, v in q.items() if k != "bar"} == {k: v for k, v in p.items() if k != "bar"}


def test_corner_does_not_follow_contrast_inside_the_axis():
    """The radius is min(0.2 S, 0.45 bar, ...): inside CNTR 60..100 the bar term never wins, so b, l and a
    do not change along CNTR (the font keeps them out of the contrast sources)."""
    for S in [32 + i / 2 for i in range(97)]:
        for op in (None, 24, 16, 0.73 * 16):
            assert R.params(S, op, 1.0, CNTR_ENDS[0])["corner"] == R.params(S, op)["corner"]
