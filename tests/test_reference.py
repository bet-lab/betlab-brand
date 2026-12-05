import pytest

from betlab_font import build as B, reference as R, checks as C


def test_values_at_S64():
    """The old logo's counters (53 and 47); the e slot is 0.36 S = 23.04 (owner decision 2026-12-05; the old logo
    had 18 = 0.28 S)."""
    f = C.white_features(64)
    assert round(f["e 틈"], 2) == 23.04 and round(f["e 위 속공간"], 1) == 53.0 and round(f["e 아래 속공간"], 1) == 47.0
    assert R.params(54)["slot"] == pytest.approx(0.36 * 54)


def test_square_root_contrast_above_64():
    assert R.params(80)["e_tb"] == pytest.approx(0.922 * 64 * (80 / 64) ** 0.5, rel=1e-3)


def test_small_size_widens_slot_and_gap():
    p = R.params(64, opsz_h=16)
    assert p["slot"] == pytest.approx(1.3 * 365 / 16) and p["G"] == pytest.approx(1.3 * 365 / 16)


GRID_H = [12, 16, 24, 26, 30, 36, 40, 40.88, 41, 48, None]


@pytest.mark.parametrize("S", [32, 40, 48, 56, 64, 72, 80])
@pytest.mark.parametrize("h", GRID_H)
def test_grid_passes(S, h):
    """Every white space >= 1 px at h px drawn with the cut for h (transition included); counters at large sizes.
    At the product's e bar (EBAR 4, build.EBAR_DEFAULT), passed explicitly: verdict's own default is the original
    bar (0)."""
    assert C.verdict(S, h, opsz_h=h, ebar=B.EBAR_DEFAULT) == []


def test_normal_cut_from_font_size_56():
    """opsz_h at or above NORMAL_H (font-size 56) is the normal cut, exactly params(S, None)."""
    assert R.NORMAL_H == pytest.approx(0.73 * 56)
    for S in (32, 54, 64, 80):
        for h in (R.NORMAL_H, 41, 48, 200):
            assert R.params(S, h) == R.params(S, None)


@pytest.mark.parametrize("S", [32, 40, 48, 54, 64, 80])
def test_transition_slot_is_linear_in_font_size(S):
    """Between h 24 and NORMAL_H the e slot runs linearly (in h, so in font-size) from the small cut at h 24 to
    the normal 0.36 S, never below it; G stays as at h 24; nothing else changes."""
    small, normal = R.params(S, 24), R.params(S, None)
    for t in (0.1, 0.25, 0.5, 0.75, 0.9):
        h = 24 + t * (R.NORMAL_H - 24)
        p = R.params(S, h)
        assert p["slot"] == pytest.approx((1 - t) * small["slot"] + t * normal["slot"])
        assert normal["slot"] <= p["slot"] <= small["slot"] and p["G"] == small["G"] == 26
        assert {k: v for k, v in p.items() if k != "slot"} == {k: v for k, v in normal.items() if k != "slot"}


def test_transition_keeps_the_e_slot_open_at_light_weights():
    """S 32: the slot is >= 1 px everywhere in the band (it was 0.74 px at 30 px with the jump to the normal cut)."""
    for i in range(0, 1001):
        h = 24 + i * (R.NORMAL_H - 24) / 1000
        assert R.params(32, h)["slot"] * h / 365 >= 1.0, h


def test_S88_fails():
    assert C.verdict(88, None, ebar=B.EBAR_DEFAULT) != []


def test_glyph_y_up_and_box_at_zero():
    g = R.glyph("b", 64)
    assert g.bounds[0] == pytest.approx(0) and g.bounds[1] >= -1 and g.bounds[3] == pytest.approx(365)


EBAR_ENDS = list(B.EBAR_RANGE)


def test_new_arguments_default_to_todays_values():
    for S in (32, 54, 64, 80):
        for op in (None, 11.68, 16, 24, 30):
            assert R.params(S, op, 1.0, 0.0) == R.params(S, op)


@pytest.mark.parametrize("ebar", EBAR_ENDS + [B.EBAR_DEFAULT])
@pytest.mark.parametrize("S", [32, 40, 48, 54, 56, 64, 70])
@pytest.mark.parametrize("h", [12, 16, 24, 30, 36, 48, None])
def test_grid_passes_at_ebar_ends(S, h, ebar):
    """Up to S 70 (the editor's heaviest weight) every EBAR value passes the legibility checks."""
    assert C.verdict(S, h, h, ebar) == []


def test_ebar_range_is_inside_the_envelope_up_to_S70():
    """For every weight 32..70 the EBAR range stays inside the room the counters have above 0.45 S. Heavier it
    does not: at S 72 EBAR -10 closes the lower opening and at S 80 EBAR 16 the upper counter as well, which
    is why the editor stops at S 70 (the font axis still reaches S 80)."""
    lo, hi = B.EBAR_RANGE
    for S in [32 + i / 2 for i in range(77)]:
        down, up = C.ebar_room(S)
        assert -down <= lo and hi <= up, (S, down, up)
    assert C.ebar_room(72)[0] < -lo and C.verdict(72, None, None, lo) == ["e 아래 속공간 막힘(32)"]
    assert C.ebar_room(80) == pytest.approx((0.38, 7.09), abs=0.01) and C.verdict(80, None, None, hi) != []


def test_ebar_moves_the_bar_up_or_down():
    p = R.params(64)
    for e in (6, -10, 16):
        q = R.params(64, ebar=e)
        assert q["bar"] == pytest.approx((p["bar"][0] - e, p["bar"][1] - e))  # image y is down
        assert {k: v for k, v in q.items() if k != "bar"} == {k: v for k, v in p.items() if k != "bar"}
