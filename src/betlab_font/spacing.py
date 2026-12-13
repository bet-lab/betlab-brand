"""Text spacing of betlab Sans: side-white fit and minimum-distance kerning (owner decisions 2026-12-05, rounds 5 and 13).

Drawing units like `reference` (y up, baseline 0, x-height 265). Measured on the oracle outlines at the given corner
rounding (`round` = CRNR / 100: the sharp corners of k, v, w, x and c reach well past the rounded ones) and the font's
default e bar (EBAR 4); spacing does not follow EBAR.

- Side white w(d) of a glyph: in each of the 265 rows of the x-height band (y = i + 0.5), the distance from the
  band's outermost ink on that side to the row's ink, cut at d; the mean over the rows (a row without ink counts d).
- Each lowercase letter gets SB = h - ALPHA w(DEPTH) - (1 - ALPHA) w_mean on each side (owner decision 2026-12-10:
  the white is fitted 60 %; before, all of it, SB = h - w(DEPTH), which counted the white in the n's shoulder and set
  the straight stems apart unevenly: nu 57, nn 70, un 83 font units at S 54). w_mean is the mean w(DEPTH) of the 52
  sides of a..z at the same master (weight, cut and CRNR), so the mean sidebearing, the text's density, stays
  h - w_mean as before. A pair's white is 2h + (1 - ALPHA)(wr_a + wl_b - 2 w_mean). h is half the mean white of
  betlab's five pairs (be, et, tl, la, ab) under the logo spacing; the small cut adds (G - 26) / 2.
- Figures and symbols (docs/superpowers/specs/2026-12-06-betlab-sans-figures-punctuation-design.md) measure the white
  over their own band (a figure symbols.fig_band: from 0, or -O under a round bottom, to its height, or +O over a
  round top; a symbol its ink's height) and keep SB >= h / 2, so a side with much
  white (1, 4, 7, brackets) is not pulled in. The tabular figures (tnum) share the widest figure's advance, ink
  centred.
- Glyphs are placed by the band's ink extremes; ink outside the band (descender tails) may reach past them.
- Kerning opens: a pair whose inks come closer than `min_gap` is moved apart until they are exactly that far.
- Kerning closes (owner decision 2026-12-10): low and middle punctuation P (CLOSE_BEFORE: . , : ; -, and … ’ ” whose
  shapes are the period's dots and the comma raised; not the opening ‘ “, which go before a word) after a letter or
  proportional figure X (the outer end of the logo word too; not a tabular figure, whose column stays aligned, nor
  punctuation or symbols) sits under X's overhang, e.g. r. 267 font units of ink apart against n. 66.5 at S 54. With d
  the pair's ink distance after the spacing and the opening kern and d_n that of n + P at the same master, a pair with
  d > d_n is moved CLOSE_SHARE (half) of the excess closer: kern - 0.5 (d - d_n), never closer than min_gap. The only
  negative kerns. Like any pair kern it shortens X's advance, as the review's simulation did: P and the rest of the
  line move together, so P and the glyph after it keep their own spacing (no kern between them is added or changed).
- The logo-spaced alternates (`reference.logo_name`) keep the wordmark's box spacing (`reference.sidebearings`).
"""
import builtins
from functools import lru_cache

import numpy as np
import shapely
from shapely import affinity

from . import memo, reference, symbols

DEPTH = 20  # side-white depth, drawing units (round 5)
ALPHA = 0.6  # share of a lowercase side's own white the fit follows; the rest is the alphabet's mean (2026-12-10)
KERN_RATIO = 0.6  # minimum ink distance in the normal cut, as a share of G (round 13)
CLOSE_BEFORE = ("period", "comma", "colon", "semicolon", "hyphen",  # punctuation the closing kern moves (2026-12-10)
                "ellipsis", "quoteright", "quotedblright")  # the period's dots and the comma raised (2026-12-10)
CLOSE_SHARE = 0.5  # share of the excess over n + P the closing kern takes away (2026-12-10)
SMALL_PX = 1.3  # minimum ink distance in the small cut, px on screen (the small cut's rule for its other white)
EBAR = 4  # the e bar spacing is measured at: the font's default (build.EBAR_DEFAULT)
X_HEIGHT = 265
_ROWS = shapely.linestrings([[(-1000.0, i + 0.5), (2000.0, i + 0.5)] for i in range(X_HEIGHT)])


@lru_cache(maxsize=None)
def _rows(band: tuple[float, float]):
    y0, y1 = band
    n = max(8, int(builtins.round(y1 - y0)))
    return shapely.linestrings([[(-1000.0, y0 + (i + 0.5) * (y1 - y0) / n), (2000.0, y0 + (i + 0.5) * (y1 - y0) / n)]
                                for i in range(n)])


def band(name: str, poly) -> tuple[float, float] | None:
    """The rows a glyph's side white is measured over: None for the letters (the x-height band), the figure's band for a
    figure (symbols.fig_band: 0 or -O .. 340 or 340 + O, round bottoms and tops passing the lines), the ink's height
    for a symbol."""
    if name in reference.LETTERS:
        return None
    b = symbols.base(name)
    if b in symbols.FIGURES:
        return symbols.fig_band(b)
    return (builtins.round(poly.bounds[1], 3), builtins.round(poly.bounds[3], 3))


def side_white(poly, depth: float = DEPTH, band: tuple[float, float] | None = None) -> tuple[float, float, float, float]:
    """(left w, right w, band ink xmin, band ink xmax) of `poly` over the x-height band (or the rows of `band`)."""
    b = shapely.bounds(shapely.intersection(poly, _ROWS if band is None else _rows(band)))
    ink = ~np.isnan(b[:, 0])
    x0, x1 = b[ink, 0].min(), b[ink, 2].max()
    wl = np.where(ink, np.minimum(b[:, 0] - x0, depth), depth).mean()
    wr = np.where(ink, np.minimum(x1 - b[:, 2], depth), depth).mean()
    return float(wl), float(wr), float(x0), float(x1)


@lru_cache(maxsize=None)
def _outline(ch: str, S: float, opsz_h: float | None, round: float = 1.0):
    return reference.glyph(ch, S, opsz_h, round, EBAR)


@lru_cache(maxsize=None)
def _white(ch: str, S: float, opsz_h: float | None, round: float = 1.0) -> tuple[float, float, float, float]:
    poly = _outline(ch, S, opsz_h, round)
    return side_white(poly, DEPTH, band(ch, poly))


@lru_cache(maxsize=None)
def half_gap(S: float, opsz_h: float | None = None, round: float = 1.0) -> float:
    """h: half the mean white of betlab's five pairs under the logo spacing (normal cut), + (G - 26) / 2."""
    logo = reference.sidebearings(S, None)
    sides = {}
    for ch in reference.LOGO_LETTERS:
        lsb, adv = logo[ch]
        wl, wr, x0, x1 = _white(ch, S, None, round)
        sides[ch] = (lsb + x0, adv - lsb - x1, wl, wr)  # band-ink sidebearings (the oracle ink starts at x = 0)
    gaps = [sides[a][1] + sides[a][3] + sides[b][0] + sides[b][2] for a, b in zip("betla", "etlab")]
    G = reference.full_params(S, opsz_h)["G"]
    return sum(gaps) / len(gaps) / 2 + (G - 26) / 2


QUANTUM = 0.5  # one font unit (FONT_SCALE 2), drawing units


@lru_cache(maxsize=None)
def mean_white(S: float, opsz_h: float | None = None, round: float = 1.0) -> float:
    """w_mean: the mean side white w(DEPTH) of the 52 sides of the lowercase a..z at this master."""
    sides = [w for ch in reference.LETTERS for w in _white(ch, S, opsz_h, round)[:2]]
    return sum(sides) / len(sides)


@lru_cache(maxsize=None)
def text_metrics(ch: str, S: float, opsz_h: float | None = None, round: float = 1.0) -> tuple[float, float, float]:
    """(dx, LSB, advance) of text letter `ch`: draw the oracle outline shifted right by dx; LSB is measured to the
    band ink. dx is a whole number of font units (QUANTUM), so the font's rounding to whole units treats the outline
    as it treats the logo glyphs (a fractional shift made the l at S 40 up to 0.33 wider); the advance keeps the rule
    and the sidebearings take the shift (at most a quarter unit)."""
    h = half_gap(S, opsz_h, round)
    if ch.endswith(symbols.TABULAR):  # the widest figure's advance, the ink centred
        adv = max(text_metrics(f, S, opsz_h, round)[2] for f in symbols.FIGURES)
        _, _, x0, x1 = _white(ch, S, opsz_h, round)
        dx = QUANTUM * builtins.round(((adv - (x1 - x0)) / 2 - x0) / QUANTUM)
        return dx, dx + x0, adv
    wl, wr, x0, x1 = _white(ch, S, opsz_h, round)
    if ch in reference.LETTERS:  # the white fitted ALPHA of the way, the rest the alphabet's mean
        rest = (1 - ALPHA) * mean_white(S, opsz_h, round)
        lsb, rsb = h - ALPHA * wl - rest, h - ALPHA * wr - rest
    else:  # figures and symbols: the whole white, no side closer than h / 2
        lsb, rsb = max(h - wl, h / 2), max(h - wr, h / 2)
    dx = QUANTUM * builtins.round((lsb - x0) / QUANTUM)  # `round` here is the corner rounding
    return dx, dx + x0, lsb + (x1 - x0) + rsb


@memo.cache  # seeded by build.fill_kern_tables
def metrics(name: str, S: float, opsz_h: float | None = None, round: float = 1.0) -> tuple[float, float, float]:
    """`text_metrics` for a text letter, the wordmark's box spacing for a logo alternate (its oracle ink starts at
    x = 0, so dx = LSB)."""
    if name.endswith(reference.LOGO_SUFFIX):
        lsb, adv = reference.sidebearings(S, opsz_h)[name.removesuffix(reference.LOGO_SUFFIX)]
        return lsb, lsb, adv
    return text_metrics(name, S, opsz_h, round)


def min_gap(opsz_h: float | None = None) -> float:
    """dmin, drawing units: KERN_RATIO * G (15.6) in the normal cut. In the small cut (h <= SMALL_H) 0.6 G would be
    1.03 px at h 24 and 0.78 px where G is held at 1.3 px (below h 18.25), so SMALL_PX (1.3 px) controls throughout
    the small cut, its rule for the letter gaps (the e's gap has its own 1 px floor where its lower counter allows,
    reference.e_curl); through the transition it runs linearly in h (the font interpolates linearly in opsz between
    its h 24 and normal masters) from the h 24 value down to the normal one."""
    normal = KERN_RATIO * 26
    if opsz_h is None or opsz_h >= reference.NORMAL_H:
        return normal

    def small(h):
        return max(KERN_RATIO * reference.full_params(64, h)["G"], SMALL_PX * reference.H / h)
    if opsz_h <= reference.SMALL_H:
        return small(opsz_h)
    t = (opsz_h - reference.SMALL_H) / (reference.NORMAL_H - reference.SMALL_H)
    return (1 - t) * small(reference.SMALL_H) + t * normal


def glyph_names() -> list[str]:
    """Text letters, then the logo alternates."""
    return [*reference.LETTERS, *symbols.NAMES, *(f + symbols.TABULAR for f in symbols.FIGURES),
            *(reference.logo_name(c) for c in sorted(reference.LOGO_LETTERS))]


def pairs(names: list[str] | tuple[str, ...] | None = None) -> list[tuple[str, str]]:
    """The pairs that can meet in shaped text: text letter + text letter, and a logo alternate only on the outside of
    "betlab" (its first glyph after a text letter, its last before one). Inside the word the alternates keep the
    wordmark's spacing."""
    names = glyph_names() if names is None else list(names)
    first, last = (reference.logo_name(reference.LOGO_TEXT[i]) for i in (0, -1))
    text = [n for n in names if not n.endswith(reference.LOGO_SUFFIX)]
    tab = symbols.TABULAR
    out = [(a, b) for a in text for b in text if not (a.endswith(tab) and b.endswith(tab))]  # tabular: no kerning
    out += [(a, first) for a in text if first in names] + [(last, b) for b in text if last in names]
    return out


@lru_cache(maxsize=None)
def _placed(name: str, S: float, opsz_h: float | None, round: float = 1.0):
    dx, _, adv = metrics(name, S, opsz_h, round)
    # simplified within 0.01 drawing units: the oracle's arcs carry thousands of points, which only slow the distances
    poly = _outline(name.removesuffix(reference.LOGO_SUFFIX), S, opsz_h, round).simplify(0.01)
    return affinity.translate(poly, dx, 0), adv


def ink_distance(a: str, b: str, S: float, opsz_h: float | None = None, kern: float = 0.0, round: float = 1.0) -> float:
    """Shortest distance between the inks of `a` and `b` set side by side (b's pen at a's advance + kern)."""
    pa, adv = _placed(a, S, opsz_h, round)
    pb, _ = _placed(b, S, opsz_h, round)
    return pa.distance(affinity.translate(pb, adv + kern, 0))


def _opening(a: str, b: str, S: float, opsz_h: float | None, round: float) -> float:
    """The opening kern of a pair (drawing units, >= 0): 0 if its inks are min_gap apart already, else what moves the
    right glyph away until they are exactly that far."""
    target = min_gap(opsz_h)
    pa, adv = _placed(a, S, opsz_h, round)
    pb, _ = _placed(b, S, opsz_h, round)
    if pb.bounds[0] + adv - pa.bounds[2] >= target or ink_distance(a, b, S, opsz_h, 0.0, round) >= target:
        return 0.0
    lo, hi = 0.0, 4 * reference.full_params(S, opsz_h)["G"]
    for _ in range(16):  # to 4 G / 2^16 (< 0.003): the font rounds kerns up to whole units (0.5 drawing units)
        mid = (lo + hi) / 2
        if ink_distance(a, b, S, opsz_h, mid, round) >= target:
            hi = mid
        else:
            lo = mid
    return hi


def closes(a: str, b: str) -> bool:
    """Whether the closing kern can move the pair: punctuation of CLOSE_BEFORE after a letter or a proportional figure
    (a logo alternate too). Not after a tabular figure: tnum keeps the decimal points of a column in line."""
    if a.endswith(symbols.TABULAR):
        return False
    left = symbols.base(a.removesuffix(reference.LOGO_SUFFIX))
    return b in CLOSE_BEFORE and (left in reference.LETTERS or left in symbols.FIGURES)


def closing(a: str, b: str, S: float, opsz_h: float | None, kern: float, d_n: float, round: float = 1.0) -> float:
    """The pair's kern after the closing rule, from its opening kern `kern` and d_n (the ink distance of n + b): the
    excess of its ink distance over d_n taken away by CLOSE_SHARE, stopped at min_gap."""
    d = ink_distance(a, b, S, opsz_h, kern, round)
    if d <= d_n:
        return kern
    target = min_gap(opsz_h)
    k = kern - CLOSE_SHARE * (d - d_n)
    if ink_distance(a, b, S, opsz_h, k, round) >= target:
        return k
    lo, hi = k, kern  # at `kern` the inks are min_gap apart or more (the opening kern's rule)
    for _ in range(16):
        mid = (lo + hi) / 2
        if ink_distance(a, b, S, opsz_h, mid, round) >= target:
            hi = mid
        else:
            lo = mid
    return hi


@memo.cache  # seeded by build.fill_kern_tables
def kerning(S: float, opsz_h: float | None = None, names: tuple[str, ...] | None = None,
            round: float = 1.0) -> dict[tuple[str, str], float]:
    """{(left, right): kern} (drawing units) for every pair of `pairs(names)` the rule moves: kern > 0 moves the right
    glyph away until a pair closer than min_gap is exactly that far (opening); kern < 0 moves the punctuation of
    `closes` pairs toward the letter or figure (closing, measured after the opening)."""
    out = {}
    for a, b in pairs(names):
        k = _opening(a, b, S, opsz_h, round)
        if k:
            out[(a, b)] = k
    d_n = {}  # n + P at this master, with its own kern
    for a, b in pairs(names):
        if not closes(a, b):
            continue
        if b not in d_n:
            k_n = out[("n", b)] if ("n", b) in out else _opening("n", b, S, opsz_h, round)
            d_n[b] = ink_distance("n", b, S, opsz_h, k_n, round)
        k = closing(a, b, S, opsz_h, out.get((a, b), 0.0), d_n[b], round)
        if k != out.get((a, b), 0.0):
            out[(a, b)] = k
    return out
