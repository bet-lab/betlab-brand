"""The built font as text: text spacing, minimum-distance kerning and the position rule for "betlab", shaped by
HarfBuzz (calt and kern on, as in browsers)."""
import pytest

from betlab_font import build, export, reference, spacing, symbols
from helpers import instance, shape, shaped_inks  # noqa: F401

LOGO = [build.logo_name(ch) for ch in "betlab"]


def _ttf(built):
    return built.with_suffix(".ttf")


def _hmtx_positions(font, names):
    x, out = 0, []
    for name in names:
        out.append(x)
        x += font["hmtx"][name][0]
    return out


@pytest.mark.parametrize("wght,opsz,crnr,ebar", [(10 * export.LOGO_S, export.LOGO_FS, 100, export.LOGO_EBAR),
                                                 (320, 16, 0, -10), (800, 56, 100, 16), (480, 24 / 0.73, 50, 4)])
def test_typed_betlab_is_the_logo(built, wght, opsz, crnr, ebar):
    """betlab typed in text is set with the logo alternates at the logo's places: the glyphs and pen positions the
    logo files use (export.wordmark_svg lays the alternates out by their advances)."""
    got = shape(_ttf(built), "betlab", wght, opsz, crnr, ebar)
    assert [g for g, _, _ in got] == LOGO
    inst = instance(_ttf(built), wght, opsz, crnr, ebar)
    assert [x for _, x, _ in got] == pytest.approx(_hmtx_positions(inst, LOGO), abs=1)


def test_betlab_inside_text(built):  # Review Focus 2
    """Every complete betlab takes the alternates, also two that share a b ("betlabetlab"); letters around it, and a
    betlab cut short, stay text."""
    names = [g for g, _, _ in shape(_ttf(built), "betlabe betlab betlabetlab bet betla", 540, 56)]
    assert names == [*LOGO, "e", "space", *LOGO, "space", *LOGO, *LOGO[1:], "space", "b", "e", "t", "space",
                     "b", "e", "t", "l", "a"]
    shared = shape(_ttf(built), "betlabetlab", 540, 56)
    single = shape(_ttf(built), "betlab", 540, 56)
    assert [x - shared[5][1] for _, x, _ in shared[5:]] == [x for _, x, _ in single]  # the second is the logo too


def test_logo_layout_without_calt_is_the_text_spacing(built):
    """With calt off the word falls back to the text letters (the text spacing)."""
    names = [g for g, _, _ in shape(_ttf(built), "betlab", 540, 56, features={"calt": False})]
    assert names == list("betlab")


@pytest.mark.parametrize("S,fs", [(54, 56), (32, 16), (80, 24 / 0.73), (64, 16 / 0.73)])
def test_text_advances_follow_spacing(built, S, fs):
    op = None if fs >= reference.NORMAL_FS else 0.73 * fs
    advances = {g: a for g, _, a in shape(_ttf(built), "abelt", 10 * S, fs, features={"kern": False})}
    for ch in "abelt":
        assert advances[ch] == pytest.approx(build.FONT_SCALE * spacing.text_metrics(ch, S, op)[2], abs=1)


def _char(name):
    return symbols.CHARS.get(name.removesuffix(symbols.TABULAR), name)


def _pair_text(a, b):
    """Text whose first two shaped glyphs are the pair (a logo alternate only at the outer end of betlab), and the
    features that set it: a tabular figure is its figure with tnum on that character alone."""
    if b == build.logo_name("b"):
        text, (i, j) = _char(a) + "betlab", (0, 1)
    elif a == build.logo_name("b"):
        text, (i, j) = "betlab" + _char(b), (5, 6)
    else:
        text, (i, j) = _char(a) + _char(b), (0, 1)
    tnum = [(k, k + 1, 1) for k, n in ((i, a), (j, b)) if n.endswith(symbols.TABULAR)]
    return text, (i, j), {"tnum": tnum} if tnum else {}


def _font_distance(ttf, a, b, wght, opsz, crnr=100):
    text, (i, j), _ = _pair_text(a, b)
    inks = shaped_inks(ttf, text, wght, opsz, crnr)
    assert (inks[i][0], inks[j][0]) == (a, b)
    return inks[i][1].distance(inks[j][1])


LETTER_NAMES = tuple(n for n in spacing.glyph_names() if n.removesuffix(reference.LOGO_SUFFIX) in reference.LETTERS)


def _pair_distances(ttf, wght, opsz, crnr=100, names=LETTER_NAMES):
    """{(a, b): ink distance} for every pair of spacing.pairs(names) as HarfBuzz sets it at the location: each glyph's
    ink drawn once, the pair's offset from shaping it (kern applied). names=None: every glyph, figures and symbols
    with the letters."""
    from shapely import affinity

    from helpers import _hb_font, _ink_of
    font = _hb_font(ttf, wght, opsz, crnr, build.EBAR_DEFAULT)
    inks = {name: _ink_of(font, name).simplify(0.02) for name in build.GLYPH_ORDER[2:]}
    out = {}
    for a, b in spacing.pairs(names):
        text, (i, j), features = _pair_text(a, b)
        got = shape(ttf, text, wght, opsz, crnr, features=features)
        assert (got[i][0], got[j][0]) == (a, b)
        out[(a, b)] = affinity.translate(inks[a], got[i][1], 0).distance(affinity.translate(inks[b], got[j][1], 0))
    return out


@pytest.mark.parametrize("S,h,crnr", [(S, h, c) for S in (32, 42, 51.7875, 80) for h in (11.68, 16, 41) for c in (100, 0)]
                         + [(64, 16, 25), (66, 11.68, 25), (42, 16, 75), (46, 16, 0), (66, 16, 75), (70, 16, 100)])
def test_every_pair_with_figures_and_symbols_keeps_min_gap(built, S, h, crnr):
    """The same rule over every pair the figures and symbols make with the letters and each other (every one), on a
    coarser grid than the letters' (each location shapes every pair). A pair of letters keeps the letters' 1.5 font
    units; a pair with a figure or symbol keeps 2: the compiled figures and symbols are up to 0.8 drawing units (1.6
    font units) off their oracle (the glyf table's rounding and the interpolation together: ^ at S 80), and the kern
    table measures on the oracle. A scan of 220 locations (S 34..78, every opsz master, CRNR 0..100 in steps of 25)
    found at most 1.77 (2x at S 70, h 16: 0.04 px), in the last six locations here; before the kern table checked
    eighths and corner middles, _j was 3.6 short at S 42 and c~ 2.5 at CRNR 25."""
    target = build.FONT_SCALE * spacing.min_gap(h)
    short = {pair: round(d, 2) for pair, d in _pair_distances(_ttf(built), 10 * S, h / 0.73, crnr, None).items()
             if d < target - (1.5 if pair[0] in LETTER_NAMES and pair[1] in LETTER_NAMES else 2.0)}
    assert not short, short


@pytest.mark.parametrize("h", [11.68, 13, 16, 20, 24, 30, 41])
@pytest.mark.parametrize("S", [32, 40, 48, 51.7875, 54, 58.5, 64, 72, 80])
def test_every_pair_keeps_min_gap(built, S, h):  # Review Focus 3
    """After kerning every pair that can meet is at least min_gap apart, within 1.5 font units: the font rounds the
    advances and the outline points to whole units (measured 1.05 short at a weight master: l-x, S 48, h 16), and
    between the masters it interpolates kerns and glyph places linearly while the rule is not linear in S (measured
    1.32: t-a, S 51.79, h 11.68; 0.03 px at that size)."""
    tol = 1.5
    target = build.FONT_SCALE * spacing.min_gap(h) - tol
    short = {pair: round(d, 2) for pair, d in _pair_distances(_ttf(built), 10 * S, h / 0.73).items() if d < target}
    assert not short, short


@pytest.mark.parametrize("crnr", [0, 50])
@pytest.mark.parametrize("h", [11.68, 16, 24, None])
@pytest.mark.parametrize("S", [40, 54, 58, 60.4, 72])
def test_every_pair_keeps_min_gap_at_sharper_corners(built, S, h, crnr):
    """The spacing and kerning are measured on each CRNR master's outline, and the kern table checks the weight
    intervals in between (build.KERN_CHECK): every pair keeps min_gap within 1.5 font units at CRNR 0 and 50 as at
    100 (measured 1.31: sharp v-v at S 58, h 16; 1.27 at CRNR 50: w-x at S 54, h 16). Before the quarter checks
    sharp f-z was 2.51 short at S 60.4 in the normal cut, where it needs no kern up to S 57 and 3.4 by S 60."""
    target = build.FONT_SCALE * spacing.min_gap(h) - 1.5
    fs = reference.NORMAL_FS if h is None else h / 0.73
    short = {pair: round(d, 2) for pair, d in _pair_distances(_ttf(built), 10 * S, fs, crnr).items() if d < target}
    assert not short, short


@pytest.mark.parametrize("h", [11.68, 16, 24, 30])
@pytest.mark.parametrize("S", [32, 54, 70])
def test_sharp_corners_keep_one_px(built, S, h):  # Review Focus 4
    """The kerning is measured with the full corners; at CRNR 0 the corners reach further, and every pair still keeps
    1 px at small sizes."""
    short = {pair: d for pair, d in _pair_distances(_ttf(built), 10 * S, h / 0.73, crnr=0).items() if d * h / 730 < 1.0}
    assert not short, short


@pytest.mark.parametrize("wght,opsz,crnr", [(540, 56, 100), (320, 16, 0), (800, 24 / 0.73, 50), (440, 20, 25)])
def test_punctuation_closes_after_overhangs(built, wght, opsz, crnr):
    """The closing kerns as HarfBuzz sets them (2026-12-10): . , - after an overhang (r f v 7 k) sit clearly closer
    than without kerning, the period after the outer b of betlab (a bowl, only a little further than
    n's stem) closer at all; after n they do not move. The kern is on X's advance (as in the review's simulation), so
    the glyph after the punctuation moves with it and keeps its place against it: the same as after n (in the small
    cut a punctuation mark and n may be kerned apart, by their own pair)."""
    ttf = _ttf(built)
    for text, by in (("r.n", 10), ("f,n", 10), ("v.n", 10), ("7.n", 10), ("k-n", 10), ("betlab.n", 0)):
        kerned = shape(ttf, text, wght, opsz, crnr)
        plain = shape(ttf, text, wght, opsz, crnr, features={"kern": False})
        after_n = shape(ttf, "n" + text[-2:], wght, opsz, crnr)
        i = len(text) - 2  # the punctuation
        assert kerned[i][1] - kerned[i - 1][1] < plain[i][1] - plain[i - 1][1] - by, (text, kerned, plain)
        assert kerned[i + 1][1] - kerned[i][1] == after_n[2][1] - after_n[1][1], text
    for text in ("n.", "n-", "n,"):
        kerned, plain = shape(ttf, text, wght, opsz, crnr), shape(ttf, text, wght, opsz, crnr, features={"kern": False})
        assert kerned[1][1] == plain[1][1], text
    tnum = {"tnum": True}  # a tabular column: nothing pulls the decimal point toward a tabular figure
    for text in ("7.4", "7,4", "9.4", "4.4"):
        kerned = shape(ttf, text, wght, opsz, crnr, features=tnum)
        plain = shape(ttf, text, wght, opsz, crnr, features={**tnum, "kern": False})
        assert kerned[0][0].endswith(symbols.TABULAR) and kerned[1][1] >= plain[1][1], (text, kerned, plain)


@pytest.mark.parametrize("wght,opsz,crnr", [(540, 56, 100), (320, 16, 0), (800, 24 / 0.73, 50), (440, 20, 25)])
def test_ellipsis_closes_as_the_period(built, wght, opsz, crnr):
    """… is the period's dots (2026-12-10): after every letter and proportional figure, and after the outer b of betlab,
    HarfBuzz sets it as far in as the period. After a tabular figure it does not move in either."""
    ttf = _ttf(built)

    def kern(text, feats=None):
        kerned = shape(ttf, text, wght, opsz, crnr, features=feats)
        plain = shape(ttf, text, wght, opsz, crnr, features={**(feats or {}), "kern": False})
        return (kerned[-1][1] - kerned[-2][1]) - (plain[-1][1] - plain[-2][1])

    for x in "abcdefghijklmnopqrstuvwxyz0123456789":
        assert kern(x + "…") == kern(x + "."), x
    assert kern("betlab…") == kern("betlab.") < 0
    assert kern("r…") < -10 and kern("7…") < -10
    for x in "0123456789":
        assert shape(ttf, x + "…", wght, opsz, crnr, features={"tnum": True})[0][0].endswith(symbols.TABULAR), x
        assert kern(x + "…", {"tnum": True}) >= 0, x


def test_closing_quote_closes_after_a_bold_six(built):
    """’ ” take the closing kern too (2026-12-10). Their reference n’ is among the widest, so few pairs move: after the
    bold 6 they do (wght 800, opsz 56, CRNR 0), not after the tabular 6."""
    ttf = _ttf(built)
    for q in "’”":
        for feats, closes in (({}, True), ({"tnum": True}, False)):
            kerned = shape(ttf, "6" + q, 800, 56, 0, features=feats)
            plain = shape(ttf, "6" + q, 800, 56, 0, features={**feats, "kern": False})
            k = kerned[1][1] - plain[1][1]
            assert (k < 0) == closes, (q, feats, k)


@pytest.mark.kern_tables
def test_kerning_feature_lists_the_same_pairs_at_every_master():
    pairs = build.kern_pairs()
    for S in build.WEIGHTS:
        for _, op in build.OPSZ_MASTERS:
            fea = build.features(S, op)
            assert [tuple(line.split()[1:3]) for line in fea.splitlines() if line.strip().startswith("pos ")] == \
                [tuple(p) for p in pairs]
