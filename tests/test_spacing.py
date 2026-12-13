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
    the curled lower stroke of 2026-12-10): 21.10 at S 54 since the undershoot, the t bar and the a's bowl of
    2026-12-10 (the t's bar, now the thickness T, leaves its right side whiter, 12.15 -> 12.53, and so does the a's
    bowl on the baseline with radius (X + O) / 2, 6.11 -> 6.31, 6.45 with the bowl dipped O; the e's whole dip moves
    its whites by under 0.02); 21.04 before them, 20.83 with the level arm before the
    curl (the specimens' 21.11 was measured with the e at EBAR 0). The small cut adds (G - 26) / 2."""
    assert spacing.half_gap(54) == pytest.approx(21.10, abs=0.01)
    G = R.full_params(54, 11.68)["G"]
    assert spacing.half_gap(54, 11.68) == pytest.approx(spacing.half_gap(54) + (G - 26) / 2)
    assert spacing.half_gap(54, 30) == pytest.approx(spacing.half_gap(54))  # G is 26 again from h 18.25


def _sides(ch, S, op=None, r=1.0):
    """(LSB, RSB) of a text letter to its band ink, drawing units."""
    _, lsb, adv = spacing.text_metrics(ch, S, op, r)
    _, _, x0, x1 = spacing.side_white(R.glyph(ch, S, op, r, spacing.EBAR))
    return lsb, adv - lsb - (x1 - x0)


@pytest.mark.parametrize("S,op", [(32, None), (54, None), (80, None), (54, 11.68), (70, 16)])
def test_every_pair_has_white_2h_and_its_own_share(S, op):
    """SB = h - ALPHA w(20) - (1 - ALPHA) w_mean on each side (2026-12-10), so a pair's white (the gap between their
    band inks plus both side whites) is 2h + (1 - ALPHA)(wr_a + wl_b - 2 w_mean): 2h where both sides are as white
    as the alphabet's mean, more where they are whiter."""
    h, wm = spacing.half_gap(S, op), spacing.mean_white(S, op)
    for a, b in [("b", "e"), ("l", "l"), ("a", "t"), ("e", "e"), ("t", "a"), ("n", "u"), ("u", "n"), ("r", "v")]:
        _, rsb_a = _sides(a, S, op)
        lsb_b, _ = _sides(b, S, op)
        wr_a = spacing.side_white(R.glyph(a, S, op, 1.0, spacing.EBAR))[1]
        wl_b = spacing.side_white(R.glyph(b, S, op, 1.0, spacing.EBAR))[0]
        want = 2 * h + (1 - spacing.ALPHA) * (wr_a + wl_b - 2 * wm)
        assert rsb_a + wr_a + lsb_b + wl_b == pytest.approx(want, abs=2 * spacing.QUANTUM / 2)


@pytest.mark.parametrize("S,op,r", [(32, None, 1.0), (54, None, 1.0), (80, None, 0.0), (54, 11.68, 0.5)])
def test_partial_fit_keeps_the_mean_sidebearing(S, op, r):
    """The partial fit moves white between the letters, not in or out of the text: the mean sidebearing over a..z is
    h - w_mean, as under the full fit (within the font unit each placement rounds to)."""
    sides = [s for ch in R.LETTERS for s in _sides(ch, S, op, r)]
    assert sum(sides) / len(sides) == pytest.approx(spacing.half_gap(S, op, r) - spacing.mean_white(S, op, r),
                                                    abs=spacing.QUANTUM / 2)


def test_partial_fit_at_the_logo_weight():
    """S 54, the normal cut, CRNR 100, font units (the review's simulation of the rule on the same outlines, 2026-12-10:
    n 35/27, u 27/34, o 20/19, r 27/15, k 35/15; nu 54, nn 62, un 69, oo 39). Under the full fit the stems stood nu 57,
    nn 70, un 83 apart. The e's curled stroke (2026-12-10) widens h by 0.21 (0.42 font units a side); the left sides
    keep their whole-unit shift, so each right side takes it, 0.78 more than under the level arm (n 35/26.5,
    nu 53.5). The undershoot, the t bar and the a's bowl (2026-12-10) widen h by 0.06 more, again taken on the right
    (n 35/27.3, nu 54.3 before them)."""
    fu = {ch: tuple(2 * s for s in _sides(ch, 54)) for ch in "nuork"}
    want = {"n": (35, 27.5), "u": (27, 35.5), "o": (20, 20.0), "r": (27, 16.4), "k": (35, 15.5)}
    for ch, (lsb, rsb) in want.items():
        assert fu[ch] == pytest.approx((lsb, rsb), abs=0.5), ch
    pairs = {p: fu[p[0]][1] + fu[p[1]][0] for p in ("nu", "nn", "un", "oo")}
    assert pairs == pytest.approx({"nu": 54.5, "nn": 62.5, "un": 70.5, "oo": 40.0}, abs=0.5)


def test_text_metrics_place_the_band_ink():
    dx, lsb, adv = spacing.text_metrics("l", 54)
    wl, wr, x0, x1 = spacing.side_white(R.glyph("l", 54, None, 1.0, spacing.EBAR))
    h, wm, a = spacing.half_gap(54), spacing.mean_white(54), spacing.ALPHA
    assert wl < 0.2 and dx == pytest.approx(lsb - x0) and lsb == pytest.approx(h - a * wl - (1 - a) * wm, abs=0.25)
    assert (2 * dx) == round(2 * dx)  # whole font units
    assert adv == pytest.approx(h - a * wl - (1 - a) * wm + (x1 - x0) + h - a * wr - (1 - a) * wm)


def test_figures_and_symbols_keep_the_full_fit():
    """The partial fit is the lowercase's: a figure or symbol still gets SB = h - w over its own band, at least h / 2."""
    h = spacing.half_gap(54)
    for name in ("zero", "seven", "period", "parenleft"):
        poly = R.glyph(name, 54, None, 1.0, spacing.EBAR)
        wl, wr, x0, x1 = spacing.side_white(poly, spacing.DEPTH, spacing.band(name, poly))
        _, lsb, adv = spacing.text_metrics(name, 54)
        assert lsb == pytest.approx(max(h - wl, h / 2), abs=0.25), name
        assert adv - lsb - (x1 - x0) == pytest.approx(max(h - wr, h / 2), abs=0.25), name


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
    """Opening kerns (> 0) bring a pair to exactly min_gap; closing kerns (< 0) are only the `closes` pairs (. , : ; -
    after a letter or figure), whose inks the opening left more than n + P's apart: they move half the excess closer,
    or as far as min_gap allows. Every pair ends min_gap apart or more."""
    kern = spacing.kerning(S, op)
    dmin = spacing.min_gap(op)
    assert set(kern) <= set(spacing.pairs())
    d_n = {p: spacing.ink_distance("n", p, S, op, kern.get(("n", p), 0.0)) for p in spacing.CLOSE_BEFORE}
    for (a, b), k in kern.items():
        if k > 0:
            assert spacing.ink_distance(a, b, S, op, k) == pytest.approx(dmin, abs=0.01)
            continue
        assert spacing.closes(a, b), (a, b)
        d = spacing.ink_distance(a, b, S, op, 0.0)  # a closing pair needs no opening (d > d_n > min_gap)
        assert d > d_n[b]
        half = -0.5 * (d - d_n[b])  # the owner's half, not read back from the code
        if spacing.ink_distance(a, b, S, op, half) >= dmin:  # always so far: a shift of x shortens a distance by x at
            assert k == pytest.approx(half, abs=1e-9), (a, b)  # most, so the half leaves (d + d_n) / 2 >= d_n >= dmin
        else:  # stopped at min_gap
            assert k > half and spacing.ink_distance(a, b, S, op, k) == pytest.approx(dmin, abs=0.01), (a, b)
    for a, b in spacing.pairs():
        assert spacing.ink_distance(a, b, S, op, kern.get((a, b), 0.0)) >= dmin - 0.01, (a, b)
        if spacing.closes(a, b) and (a, b) not in kern:  # left alone: no further apart than n + P
            assert spacing.ink_distance(a, b, S, op, 0.0) <= d_n[b] + 1e-6, (a, b)


def test_closing_only_moves_punctuation_after_letters_and_figures():
    assert spacing.closes("r", "period") and spacing.closes("seven", "comma") and spacing.closes("b.logo", "hyphen")
    assert not spacing.closes("seven.tf", "comma") and not spacing.closes("one.tf", "period")  # tnum columns stay in line
    assert not spacing.closes("parenright", "period") and not spacing.closes("period", "period")
    assert not spacing.closes("r", "parenright") and not spacing.closes("period", "r") and not spacing.closes("r", "v")
    # … ’ ” are the period's dots and the comma raised; the opening ‘ “ go before a word, not after a letter
    assert spacing.closes("r", "ellipsis") and spacing.closes("t", "quoteright") and spacing.closes("f", "quotedblright")
    assert not spacing.closes("r", "quoteleft") and not spacing.closes("f", "quotedblleft")
    assert not spacing.closes("seven.tf", "ellipsis") and not spacing.closes("six.tf", "quoteright")
    kern = spacing.kerning(54)
    assert all(spacing.closes(a, b) for (a, b), k in kern.items() if k < 0)
    # a tabular figure keeps its opening kern before punctuation (the light small cut, square corners: 0: opens)
    op = 16 * 0.73
    kern = spacing.kerning(32, op, round=0.0)
    tabular = {(a, b): k for (a, b), k in kern.items() if a.endswith(symbols.TABULAR) and b in spacing.CLOSE_BEFORE}
    assert tabular.get(("zero.tf", "colon"), 0) > 0
    assert all(k == spacing._opening(a, b, 32, op, 0.0) for (a, b), k in tabular.items())


def test_closing_at_the_logo_weight():
    """S 54, the normal cut, CRNR 100, font units: n. (and n-) 67.5 apart (67.3 before the undershoot of 2026-12-10,
    66.5 under the e's level arm, whose h was 0.21 narrower: see test_partial_fit_at_the_logo_weight); the closing kerns
    match the review's simulation of the rule (r. -100, 7. -98, v. -63, k- -53; f. -73 there, -77 since the f bar's
    underside rose to y 155 with the bar thickness T on 2026-12-10; k- -56 since the middle line came down to 137 on
    2026-12-13: the hyphen nears the k's waist at the x-height's middle, 173 -> 180 apart). The ink distances after them are not d - kern
    where the punctuation slides under an overhang and the nearest ink is no longer beside it (f.: the period goes under
    the bar, whose underside is then nearest, 221 -> 191)."""
    kern = spacing.kerning(54)
    fu = {p: 2 * kern.get(p, 0.0) for p in [("r", "period"), ("seven", "period"), ("f", "period"), ("v", "period"),
                                            ("k", "hyphen"), ("n", "period"), ("n", "hyphen")]}
    assert fu == pytest.approx({("r", "period"): -100.4, ("seven", "period"): -98.2, ("f", "period"): -76.9,
                                ("v", "period"): -63.4, ("k", "hyphen"): -56.3, ("n", "period"): 0.0,
                                ("n", "hyphen"): 0.0}, abs=0.5)
    assert 2 * spacing.ink_distance("n", "period", 54) == pytest.approx(67.5, abs=0.5)
    assert 2 * spacing.ink_distance("r", "period", 54, kern=kern[("r", "period")]) == pytest.approx(168.0, abs=0.5)


def test_closing_measures_n_with_its_own_kern():
    """d_n is n + P with n + P's own kern: in the small cut n: is kerned apart (the colon's dots reach the n's
    shoulder), and the closing pairs before the colon close toward that distance, not toward n: unkerned."""
    S, op = 54, 11.68
    kern = spacing.kerning(S, op)
    assert kern[("n", "colon")] > 1
    d_n = spacing.ink_distance("n", "colon", S, op, kern[("n", "colon")])
    assert d_n == pytest.approx(spacing.min_gap(op), abs=0.01)
    d = spacing.ink_distance("four", "colon", S, op, 0.0)
    assert kern[("four", "colon")] == pytest.approx(-0.5 * (d - d_n), abs=1e-9)


def test_kerning_at_the_logo_weight():
    """At S 54 in the normal cut the rule moves 9 letter pairs apart: j after a descender, and diagonals whose top
    corners nearly meet. Under the full white fit it was 41 (the specimens had 39 with their slightly looser h); the
    partial fit (2026-12-10) gives the diagonal and open sides more room (k right 8.5 -> 14.5 font units) and the
    straight sides less (j left), so fewer diagonals need kerning and the j's kerns grow (j j 106 -> 119 font units).
    The e's curled stroke (2026-12-10) leaves its right side more white (11.24 -> 13.35 at S 54), which widens h by
    0.21 and each pair by about 0.4: kx, rx, vx, wx, xx and r-w drop out and x-w comes in (17 under the level arm).
    The undershoot, the t bar and the a's bowl (2026-12-10) widen h by 0.06 more (the t's thinner bar and the a's
    bowl whiten their right sides; the e's whole dip hardly moves it): k-w, v-w and x-w, under 0.6 font units, drop
    out (12 before them). Nothing among b e t l a; in the small cut the 1.3 px rule also moves the round pairs (b-e
    5.77 at h 11.68; 5.85 before the undershoot, 6.75 under the level arm, 9.58 under the full fit)."""
    kern = spacing.kerning(54, names=LETTER_NAMES)
    assert len(kern) == 9
    assert {("g", "j"), ("q", "j"), ("y", "j"), ("j", "j"), ("v", "v"), ("k", "v"), ("r", "v")} <= set(kern)
    assert not any(a in "betla" and b in "betla" for a, b in kern)
    assert spacing.kerning(54, 11.68, names=LETTER_NAMES)[("b", "e")] == pytest.approx(5.77, abs=0.05)


def test_logo_glyphs_keep_the_logo_spacing():
    """A .logo glyph sits where reference.sidebearings puts it."""
    for S, op in [(54, None), (32, 11.68)]:
        logo = R.sidebearings(S, op)
        for ch in "betla":
            dx, lsb, adv = spacing.metrics(R.logo_name(ch), S, op)
            assert (dx, lsb, adv) == pytest.approx((logo[ch][0], logo[ch][0], logo[ch][1]))
