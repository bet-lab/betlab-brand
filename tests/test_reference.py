import math

import pytest
from shapely.geometry import Point

from betlab_font import build as B, reference as R, checks as C


def test_values_at_S64():
    """The old logo's counters (53 and 47). The e's lower stroke curls up to an end the letter gap G below the bar
    (owner decision 2026-12-10), so its right gap is the white above that end, less than the lower counter.
    params["slot"] keeps the old e slot 0.36 S (owner decision 2026-12-05): the c is opened at that terminal height."""
    f = C.white_features(64)
    assert round(f["e 위 속공간"], 1) == 53.0 and round(f["e 아래 속공간"], 1) == 47.0
    assert f["e 틈"] == pytest.approx(R.e_gap_white(64)) and f["e 틈"] < f["e 아래 속공간"]
    assert R.params(54)["slot"] == pytest.approx(0.36 * 54)


@pytest.mark.parametrize("S,rho,phi", [(44, 167.0, 47.0), (54, 211.9, 35.35), (64, 328.6, 22.49)])
def test_new_e_curl(S, rho, phi):
    """"2·자름" (owner decision 2026-12-10): the lower stroke leaves the ring's bottom at 6 o'clock along a centreline
    circle (radius rho, centre (Rr, T/2 + rho)), rises by the lower counter less the gap G 26 and ends at phi from
    straight down, cut square to the stroke with its outer corner on x = 2 Rr (274). The values the owner saw (EBAR 4,
    the normal cut)."""
    q = R.e_curl(S, None, 4)
    T = R.params(S)["e_tb"]
    top, under = R.e_levels(S, 4)
    assert q["gap"] == 26 and q["y_bot"] == pytest.approx(under) and q["counter"] == pytest.approx(under - T)
    assert q["rho"] == pytest.approx(rho, abs=0.05) and math.degrees(q["phi"]) == pytest.approx(phi, abs=0.01)
    ex, ey = q["end"]
    assert ey + T / 2 == pytest.approx(under - 26)  # the end's top, by its centre: 88.84 at S 54
    assert ex - q["centre"][0] == pytest.approx(q["rho"] * math.sin(q["phi"]))
    assert ey == pytest.approx(T / 2 + q["rho"] * (1 - math.cos(q["phi"])))
    assert ex + T / 2 * math.sin(q["phi"]) == pytest.approx(274)  # the outer corner on the right end
    e = R.glyph("e", S, ebar=4, round=0)
    assert e.bounds[2] == pytest.approx(274) and e.bounds[1] == pytest.approx(0, abs=1e-6)
    back = (137 + q["rho"] * math.sin(0.9 * q["phi"]), T / 2 + q["rho"] * (1 - math.cos(0.9 * q["phi"])))
    assert e.contains(Point(back)) and not e.contains(Point(ex, under - 13))  # ink just before the end, white above
    inner = (ex - T / 2 * math.sin(q["phi"]), ey + T / 2 * math.cos(q["phi"]))  # the end's highest point
    assert R.e_gap_white(S, None, 4) == pytest.approx(under - inner[1])
    assert C.white_features(S, None, 4)["e 틈"] == pytest.approx(under - inner[1])


def test_e_curl_meets_the_ring_level():
    """The curl's outer edge (rho + T/2) touches the baseline and its inner edge (rho - T/2) the counter's bottom
    (y = T) at x = Rr, both level, so the stroke leaves the ring without a corner."""
    for S in (32, 54, 80):
        for ebar in (-10, 4, 16):
            q = R.e_curl(S, None, ebar)
            cx, cy = q["centre"]
            assert cx == 137 and cy - (q["rho"] + q["T"] / 2) == pytest.approx(0, abs=1e-9)
            assert cy - (q["rho"] - q["T"] / 2) == pytest.approx(q["T"])


def test_e_gap_cap():
    """The gap is G but at most 2/3 of the lower counter (E_GAP_CAP), so the stroke always rises by a third of the
    counter at least: G alone would bend it down at S 80, EBAR -10 in the small cut (rise -14.2 at h 11.68). In the
    normal cut the cap takes over only at a low bar: from about S 63 at EBAR -10 (S 64: 24.67), at S 80 from EBAR
    about 2.6, never at EBAR 4."""
    q = R.e_curl(80, 0.73 * 16, -10)
    G = R.params(80, 0.73 * 16)["G"]
    assert q["counter"] - G == pytest.approx(-14.2, abs=0.05)
    assert q["gap"] == pytest.approx(2 / 3 * q["counter"]) and q["h"] == pytest.approx(q["counter"] / 3)
    assert R.e_curl(64, None, -10)["gap"] == pytest.approx(24.67, abs=0.01)
    for S in range(32, 81):
        assert R.e_curl(S, None, 4)["gap"] == 26
    assert R.e_curl(80, None, 2)["gap"] < 26 < R.e_curl(80, None, 3)["gap"] + 1e-9


def test_e_follows_opsz_only_through_the_gap():
    """The e's gap is the letter gap G, which the small cut widens below h 18.25 (1.3 px); above that the e is the
    same at every size, and below it only the curl changes."""
    for S in (32, 54, 80):
        for op in (18.25, 24, 30):
            assert R.glyph("e", S, op, ebar=4).symmetric_difference(R.glyph("e", S, None, ebar=4)).area < 1e-6
        for op in (11.68, 16):
            q, G = R.e_curl(S, op, 4), R.params(S, op)["G"]
            assert G > 26 and q["gap"] == pytest.approx(min(G, 2 / 3 * q["counter"]))
            assert R.glyph("e", S, op, ebar=4).symmetric_difference(R.glyph("e", S, None, ebar=4)).area > 1


def test_square_root_contrast_above_64():
    assert R.params(80)["e_tb"] == pytest.approx(0.922 * 64 * (80 / 64) ** 0.5, rel=1e-3)


def test_small_size_widens_slot_and_gap():
    p = R.params(64, opsz_h=16)
    assert p["slot"] == pytest.approx(1.3 * 365 / 16) and p["G"] == pytest.approx(1.3 * 365 / 16)


GRID_H = [12, 16, 24, 26, 30, 36, 40, 40.88, 41, 48, None]
# (S, h, EBAR) of the grids below where the e's gap is under 1 px (owner decision 2026-12-10: the curl rises by the
# lower counter less the gap, at least a third of it): a heavy weight, a low bar and the smallest sizes.
E_GAP_UNDER_1PX = {(80, 12, 4), (64, 12, -10), (70, 12, -10), (70, 16, -10)}


@pytest.mark.parametrize("S", [32, 40, 48, 56, 64, 72, 80])
@pytest.mark.parametrize("h", GRID_H)
def test_grid_passes(S, h):
    """Every white space >= 1 px at h px drawn with the cut for h (transition included); counters at large sizes.
    At the product's e bar (EBAR 4, build.EBAR_DEFAULT), passed explicitly: verdict's own default is the original
    bar (0). One exception, E_GAP_UNDER_1PX: the e's curl needs a third of the lower counter to rise, so at S 80
    the gap above its end is 0.91 px at h 12 (the old level arm left the whole counter, 1.33 px)."""
    expected = [f"e 틈 {R.e_gap_white(S, h, B.EBAR_DEFAULT) * h / 365:.1f}px"] if (S, h, B.EBAR_DEFAULT) in E_GAP_UNDER_1PX else []
    assert C.verdict(S, h, opsz_h=h, ebar=B.EBAR_DEFAULT) == expected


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
    """Up to S 70 (the editor's heaviest weight) every EBAR value passes the legibility checks, but for the e's gap
    at the low end in the smallest sizes (E_GAP_UNDER_1PX: at EBAR -10 from S 59 at h 12, S 69 at h 16)."""
    expected = [f"e 틈 {R.e_gap_white(S, h, ebar) * h / 365:.1f}px"] if (S, h, ebar) in E_GAP_UNDER_1PX else []
    assert C.verdict(S, h, h, ebar) == expected


def test_e_gap_under_1px_only_at_a_low_bar_or_S_over_72():
    """Where the e's gap falls under 1 px (sharp corners, the smallest white of the CRNR axis): at the font's smallest
    size (h 11.68) from S 58 at EBAR -10, S 64 at EBAR -2 and S 72 at the default EBAR 4; at h 16 only from S 69 at
    EBAR -10. With the old level arm the white was the whole lower counter (under 1 px only at S 77+ at EBAR -10)."""
    def lightest(h, ebar):
        return min((S / 2 for S in range(64, 161) if R.e_gap_white(S / 2, h, ebar) * h / 365 < 1.0), default=None)
    assert [lightest(0.73 * 16, e) for e in (-10, -2, 4, 16)] == [58.0, 64.0, 72.0, None]
    assert [lightest(16, e) for e in (-10, -2, 4)] == [69.0, None, None]
    assert all(R.e_gap_white(S / 2, h, 4) * h / 365 >= 1.0 for S in range(88, 141) for h in (0.73 * 16, 12, 16, 24))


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


def test_dot_gap_keeps_1_3_px_at_the_small_masters():
    """The i/j dot's gap is H - X - S, widened in the small cut so S 80 keeps 1.3 px at the font's small masters
    (h 11.68, 16; at h 24 its natural 20 is enough), by an amount linear in S from 0 at S 32."""
    for h in (0.73 * 16, 16):
        assert R.dot_gap(80, h) * h / 365 == pytest.approx(1.3)
        assert R.dot_gap(32, h) == pytest.approx(R.H - R.X - 32)
    assert R.dot_gap(80, 24) == R.dot_gap(80, None) == pytest.approx(20)
    assert R.dot_gap(80, 20) == pytest.approx(20 + 0.5 * (1.3 * 365 / 16 - 20))  # linear in h between the masters


def test_c_opening_never_steps_into_the_counter():
    for S in (32, 54, 70, 78, 80):
        lo, hi = R.c_levels(S)
        assert lo >= S and hi == pytest.approx(2 * 137 - lo)
    assert R.c_levels(80)[0] == 80  # clamped: the old e terminal height (77.55) lies below the counter
