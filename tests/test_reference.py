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
