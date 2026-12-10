"""UFO masters, designspace and the variable font (TTF + WOFF2) for the betlab wordmark.

Axes: wght = 10 S (stroke thickness S in drawing units), opsz = CSS font-size in px, with the wordmark
height h = 0.73 * font-size, and CRNR ("Corner") = 100 x the corner rounding: 100 = the full fillets
(the default look), 0 = sharp corners. Masters sit on a full grid of WEIGHTS x OPSZ_MASTERS x CORNERS
(48 masters), so the font interpolates trilinearly inside each cell. EBAR ("E Bar") = the e bar moved up in
drawing units (-10..16, default 4, e only) is carried by sparse sources holding just the e (`sparse_sources`).
Drawing units (365 = ascender) are scaled by FONT_SCALE.

Usage: python -m betlab_font.build OUT_DIR   (writes OUT_DIR/betlabSans-VF.ttf and .woff2, and
the static default-weight instance OUT_DIR/betlabSans-S54.ttf and .woff2)
"""
import math
import multiprocessing
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
import tempfile
from pathlib import Path

import ufoLib2
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.ttLib import TTFont, woff2
from fontTools.varLib import instancer

from . import memo, reference, spacing, symbols
from .export import LOGO_EBAR, LOGO_FS, LOGO_S
from .contours import ADVANCE_SPACE, NOTDEF_WIDTH, Contour, glyph_contours, notdef

FONT_SCALE = 2  # drawing 365 -> 730 font units
# Vertical metrics: the ascender (730) is the wordmark box's top; the descender is the lowercase's (-D = -132.5 drawing
# units). hhea and OS/2 typo agree (995 units), and USE_TYPO_METRICS tells layout that honours it to space lines by
# them; legacy layout may still space by OS/2 win. OS/2 win reaches the highest ink, the $'s stem (symbols.INK_TOP,
# 789), so Windows clips neither that nor the descenders (win sum 1054). The editor keeps its 0..730 wordmark box with
# CSS (site/editor.css).
UPM, ASCENDER, X_HEIGHT, DESCENDER = 1000, 730, 530, -round(2 * reference.D)
WIN_ASCENT = max(ASCENDER, math.ceil(FONT_SCALE * symbols.INK_TOP))
FAMILY = "betlab Sans"
COPYRIGHT = ('Copyright (c) 2026, betlab (Building Energy Technology Lab, Chonnam National University), '
             'with Reserved Font Name "betlab".')  # name ID 0; the same line heads OFL.txt
LICENSE_DESCRIPTION = "This Font Software is licensed under the SIL Open Font License, Version 1.1."  # ID 13
LICENSE_URL = "https://openfontlicense.org/open-font-license-official-text/"  # ID 14
FILE_STEM = "betlabSans-VF"
STATIC_STEM = f"betlabSans-S{LOGO_S}"  # default weight (S 54, owner decision 2026-12-04), normal cut
# Text letters carry the text spacing (spacing.py); the wordmark's letters also have logo-spaced alternates with
# exactly the outlines and places of the five-letter font, and the calt feature sets "betlab" with them (the
# position rule: betlab typed in text is the logo). The logo files and the editor draw the alternates.
LETTERS = reference.LETTERS
LOGO_TEXT = reference.LOGO_TEXT
logo_name = reference.logo_name
LOGO_GLYPHS = [logo_name(ch) for ch in sorted(reference.LOGO_LETTERS)]
SYMBOLS = symbols.NAMES  # figures 0-9 and the ASCII punctuation and symbols, by glyph name
TABULAR = [f + symbols.TABULAR for f in symbols.FIGURES]  # tnum: the figures on one advance
UNICODES = {"space": 0x20, **{ch: ord(ch) for ch in LETTERS}, **{n: ord(c) for n, c in symbols.CHARS.items()}}
GLYPH_ORDER = [".notdef", "space", *LETTERS, *SYMBOLS, *TABULAR, *LOGO_GLYPHS]

# Masters. Stroke thickness S per weight master; wght user value = 10 S. S 48 is there because the
# e between the S 32 and S 64 masters drifts from the oracle (IoU 0.989 at S 48, h 12 px, without it).
WEIGHTS = (32, 48, 64, 80)
# (opsz user value, opsz_h for the oracle). Up to h = 24 px the small cut keeps the letter gaps at least 1.3 px on
# screen: G = max(26, 1.3 px) widens as 1 / h below h 18.25 (until 2026-12-10 the e slot also had a 1.3 px floor).
# Masters at h 11.68 (font-size 16, the axis minimum), 16 and 24 follow that curve: without the h 24 master the old e
# slot at h 24 interpolated to 0.61 px (S 32); without the h 16 master the e drifted to IoU 0.984 at h 16 (S 48). From
# font-size 24 / 0.73 to 56 (h 24 to 40.88) the oracle's old e slot, where that floor had widened it, shrank linearly
# in font-size to the normal cut (reference.NORMAL_FS), so plain interpolation between the h 24 master and the normal
# master at 56 reproduced it (the e within 0.15 drawing units of the oracle there; nothing else changes between them).
# Since 2026-12-10 the e has no slot: the e's construction gap below the bar (the end's centreline, _curl) is G, at
# most E_GAP_CAP of the lower counter; in the small cut a 1 px floor overrides that cap, the floor itself limited to
# E_GAP_MAX of the counter (S 80, h 16, EBAR -10: the cap 0.77 px, the gap 1.00 px); the visible gap at the square-cut
# tip is larger by (T/2)(1 - cos phi) (e_gap_white; S 54: 26 against 30.6). So below h 18.25 it widens with the letter
# gaps where neither the cap nor the floor holds. G folds at h 18.25 (max(26, 1.3 px)) while the font blends the h 16
# and h 24 masters linearly in font-size: the e is up to 3.02 drawing units off there (h 18.25, S 72, CRNR 0, EBAR 10;
# 0.15 px), which no e-only opsz location is added for.
OPSZ_MASTERS = ((16, 0.73 * 16), (16 / 0.73, 16), (24 / 0.73, 24), (reference.NORMAL_FS, None))
DEFAULT = (64, reference.NORMAL_FS)  # (S, opsz): wght 640, opsz 56 (and CRNR 100)
# Corner axis: CRNR user value = 100 x round (reference.params). The fillets shrink linearly with round,
# so two masters would carry it, but the e's fillets onto its outer circle slide along the circle and the
# deep-slot connection is nonlinear: with only CRNR 0 and 100 the font was up to 1.6 drawing units off the
# oracle at CRNR 50 (S 80, h 11.68). A middle master at CRNR 50 brings that down.
CORNER_TAG, CORNER_NAME = "CRNR", "Corner"
CORNERS = (0, 50, 100)
CORNER_DEFAULT = 100
# e bar height: EBAR user value = ebar, drawing units up from the original bar (negative = down); default +4
# (owner decision 2026-12-05). The range keeps checks.verdict's large-size counters passing up to S 70, the
# editor's heaviest weight (checks.ebar_room: at S 70 there is 11.38 of room down and 17.65 up). Heavier, the font
# still draws it, but at S 72 EBAR -10 closes the lower opening below 0.45 S, and from about S 71.5 EBAR 16 the
# upper counter. At the smallest sizes the low end narrows the e's gap (reference._curl): its 2/3 cap gives way to the
# small cut's 1 px floor (checks.verdict), which holds up to S 70; heavier at EBAR -10 the lower counter itself is
# barely 1 px and the gap falls under it from S 72.25 at h 11.68 (0.84 px at S 80).
EBAR_TAG, EBAR_NAME = "EBAR", "E Bar"
EBAR_RANGE = (-10, 16)
EBAR_DEFAULT = 4
# Sparse e-only sources on the grid E_WEIGHTS x OPSZ_MASTERS x CORNERS x EBAR_SOURCES (the full masters are the
# EBAR_DEFAULT layer of it). varLib needs the grid complete: a source missing at one opsz or weight makes the
# neighbours' regions spill over. The grid follows the bar (where its underside and top meet the counter ellipse and
# its fillet slides along the outer circle) and the curled lower stroke (reference._curl, owner decision 2026-12-10),
# whose radius and sweep change nonlinearly with the weight and the bar. Measured against the oracle e
# (scripts/measure_e_sources.py: Hausdorff, varLib's own model on unrounded points) over S 32..80, CRNR 0/50/100 and
# EBAR -10..16 at each opsz master: with the weight masters alone the curl's end is 1.5 drawing units off (S 56,
# CRNR 0, EBAR 6); with e-only weights every 8 (S 40, 56, 72 added) 0.42 (S 60, CRNR 0, EBAR 14). The one exception
# is the gap's creases, where its term changes (reference.e_gap_term: G, the 2/3 cap, the small cut's 1 px floor):
# creases no grid follows, so the cells across them are up to 2.1 off (S 60.25, CRNR 0, EBAR -7.75 at h 16; 2.04 at
# the floor's crease at h 11.68; 1.48 in the normal cut, S 66.5, EBAR -6.25). (The e with the old slot needed
# e-only opsz locations at h 18, 20 and 22 and sources on the slot's branch curve: 894 sources then.)
E_WEIGHTS = (32, 40, 48, 56, 64, 72, 80)
EBAR_SOURCES = (-10, -2, 4, 10, 16)
# The c's cut meets the counter at a corner that slides along it, steeply near the weight where the cut reaches the
# counter's bottom (reference.c_kink, S 78.44; c_levels holds the cut there beyond). Measured like the e (Hausdorff,
# varLib's model, S 32..80, CRNR 0/50/100): with the weight masters alone the c was 5.2 drawing units off (S 72,
# CRNR 0); c-only sources at S 72 and at the kink bring that to 2.3 (S 76, CRNR 0: where the corner moves as a square
# root; 0.04 px at font-size 56). Every other new letter is within 0.47 with the weight masters alone.
C_WEIGHTS = (72, reference.c_kink())
# The level cuts of 2 3 5 ? (symbols.cut_off) meet their small counters at a corner that also slides along them: between
# S 48 and 64, where the cut grows fastest against the counter, by about 30 degrees, and the font draws the chord. With
# the weight masters alone those glyphs were up to 1.8 drawing units off at S 56; sources holding only them at S 56
# halve the interval.
CUT_WEIGHTS = (56,)
# every tabular figure is in them, not only 2 3 5: a source's interpolated advance is rounded there, and the ten
# must round alike or tnum's advances part between the masters (569 against 568 font units at wght 580)
CUT_GLYPHS = (*symbols.CUT, *(f + symbols.TABULAR for f in symbols.FIGURES))


def _draw(pen, contours: list[Contour], dx: float) -> None:
    """Draw drawing-unit contours into a UFO pen at FONT_SCALE, shifted right by dx drawing units."""
    def pt(p):
        return ((p[0] + dx) * FONT_SCALE, p[1] * FONT_SCALE)
    for contour in contours:
        pen.moveTo(pt(contour[-1][1][-1]))
        for kind, pts in contour:
            if kind == "line":
                pen.lineTo(pt(pts[0]))
            else:
                pen.curveTo(*map(pt, pts))
        pen.closePath()


def master(S: float, opsz: float, opsz_h: float | None, corner: float = CORNER_DEFAULT,
           ebar: float = EBAR_DEFAULT, glyphs: tuple[str, ...] | None = None) -> ufoLib2.Font:
    """One master UFO. Text letters are placed by spacing.text_metrics (side-white fit, measured on the outline at
    this CRNR); the logo alternates keep the wordmark's box spacing: G/2 on each side of the glyph's nominal box, `l`
    lw wide on a nominal width S so it reaches (lw - S)/2 into each sidebearing. `corner` is the CRNR value (0..100),
    `ebar` the EBAR value; the logo spacing depends on neither, the text spacing only on CRNR. A full master carries the calt and kern features (`features`). `glyphs` makes a sparse
    source holding only those glyphs, without features."""
    p = reference.full_params(S, opsz_h)
    G = p["G"]
    font = ufoLib2.Font()
    info = font.info
    info.familyName = FAMILY
    info.styleName = ("Regular" if (S, opsz, corner, ebar) == (*DEFAULT, CORNER_DEFAULT, EBAR_DEFAULT)
                      else f"wght{10 * S:g} opsz{opsz:.2f} CRNR{corner:g} EBAR{ebar:g}")
    info.versionMajor, info.versionMinor = 0, 1
    info.copyright, info.openTypeNameLicense, info.openTypeNameLicenseURL = COPYRIGHT, LICENSE_DESCRIPTION, LICENSE_URL
    info.openTypeOS2VendorID = VENDOR_ID
    info.openTypeOS2Type = []  # fsType 0 (installable embedding): OFL forbids restricting embedding
    info.unitsPerEm, info.ascender, info.descender, info.xHeight = UPM, ASCENDER, DESCENDER, X_HEIGHT
    info.openTypeOS2TypoLineGap = info.openTypeHheaLineGap = 0
    info.openTypeOS2TypoAscender, info.openTypeOS2TypoDescender = ASCENDER, DESCENDER
    info.openTypeHheaAscender, info.openTypeHheaDescender = ASCENDER, DESCENDER
    info.openTypeOS2WinAscent, info.openTypeOS2WinDescent = WIN_ASCENT, -DESCENDER
    info.openTypeOS2Selection = [7]  # USE_TYPO_METRICS
    info.openTypeOS2WeightClass = round(10 * S)
    font.glyphOrder = [n for n in GLYPH_ORDER if glyphs is None or n in glyphs]

    if glyphs is None:
        g = font.newGlyph(".notdef")
        _draw(g.getPen(), notdef(), G / 2)
        g.width = (NOTDEF_WIDTH + G) * FONT_SCALE
        g = font.newGlyph("space")
        g.width = ADVANCE_SPACE * FONT_SCALE
    for name in GLYPH_ORDER[2:]:
        if glyphs is not None and name not in glyphs:
            continue
        # a full master is the rule's design at its location; a glyph-only source between the weight masters keeps
        # the spacing the font interpolates there (_source_metrics)
        if glyphs is None:
            dx, _, advance = spacing.metrics(name, S, opsz_h, corner / 100)
        else:
            dx, advance = _source_metrics(name, S, opsz_h, corner / 100)
        g = font.newGlyph(name)
        _draw(g.getPen(), glyph_contours(name.removesuffix(reference.LOGO_SUFFIX), S, opsz_h, corner / 100, ebar), dx)
        g.width = advance * FONT_SCALE
    for name, code in UNICODES.items():
        if name in font:
            font[name].unicodes = [code]
    if glyphs is None:
        font.features.text = features(S, opsz_h, corner / 100)
    return font


def _source_metrics(name: str, S: float, opsz_h: float | None, round: float) -> tuple[float, float]:
    """(dx, advance) of a glyph in a source at weight S. At a weight master, the spacing rule's. A glyph-only source
    between the weight masters (the c at C_WEIGHTS) corrects the outline only: it keeps the spacing the font
    interpolates from the bracketing weight masters, which the kern feature (made at the weight masters) assumes."""
    if S in WEIGHTS or not WEIGHTS[0] < S < WEIGHTS[-1]:
        dx, _, adv = spacing.metrics(name, S, opsz_h, round)
        return dx, adv
    lo = max(w for w in WEIGHTS if w < S)
    hi = min(w for w in WEIGHTS if w > S)
    t = (S - lo) / (hi - lo)
    (dx0, _, a0), (dx1, _, a1) = (spacing.metrics(name, w, opsz_h, round) for w in (lo, hi))
    return (1 - t) * dx0 + t * dx1, (1 - t) * a0 + t * a1


def _master_opsz_h(opsz_h: float | None) -> float | None:
    """opsz_h as the masters name it: the normal cut (None, or any height from NORMAL_H up) is None."""
    return None if opsz_h is None or opsz_h >= reference.NORMAL_H else opsz_h


def _is_full_master(S: float, opsz_h: float | None, round: float) -> bool:
    """Whether (S, opsz_h, CRNR = 100 round) is one of the font's full master locations (each within 1e-6)."""
    opsz_h = _master_opsz_h(opsz_h)
    return (any(abs(S - w) < 1e-6 for w in WEIGHTS)
            and any(h == opsz_h if h is None or opsz_h is None else abs(h - opsz_h) < 1e-6 for _, h in OPSZ_MASTERS)
            and any(abs(100 * round - c) < 1e-6 for c in CORNERS))


@memo.cache  # seeded by fill_kern_tables
def kern_pairs() -> tuple[tuple[str, str], ...]:
    """Every pair kerned at some full master (weight x opsz x CRNR; kerning does not follow EBAR). All masters list
    the same pairs, with 0 where a master needs none, so varLib can merge them."""
    jobs, missing = _jobs(), _kerning_missing()
    if jobs > 1 and missing:  # the masters' kerning in worker processes (fill_kern_tables)
        with _pool(min(jobs, len(missing))) as pool:
            _fill_kerning(pool)
    found = set()
    for S in WEIGHTS:
        for _, opsz_h in OPSZ_MASTERS:
            for corner in CORNERS:
                found |= set(spacing.kerning(S, opsz_h, round=corner / 100))
    return tuple(sorted(found))


# Between two weight masters the font interpolates a pair's kern linearly, while the kern the rule needs can rise
# steeply and level off (sharp f-z: 0 at S 48, 10.4 at S 54, 13.4 at S 64 at h 16), so the straight line between the
# masters falls short. The kern table checks the middle of every weight interval (and its quarters for a pair kerned at
# either end), and raises both masters' kerns by whatever the line lacks there (the font's own placement: the oracle
# outline at that weight, the spacing the font interpolates).
KERN_CHECK = tuple(lo + t * (hi - lo) for lo, hi in zip(WEIGHTS, WEIGHTS[1:]) for t in (0.25, 0.5, 0.75))


@lru_cache(maxsize=None)
def _placed_between(name: str, S: float, opsz_h: float | None, round: float):
    dx, adv = _source_metrics(name, S, opsz_h, round)
    poly = spacing._outline(name.removesuffix(reference.LOGO_SUFFIX), S, opsz_h, round).simplify(0.01)
    from shapely import affinity
    return affinity.translate(poly, dx, 0), adv


def _shortfall(a: str, b: str, S: float, opsz_h: float | None, round: float, kern: float) -> float:
    """How much more than `kern` (drawing units) the pair needs at weight S to keep min_gap, 0 if none."""
    from shapely import affinity
    (pa, adv), (pb, _) = _placed_between(a, S, opsz_h, round), _placed_between(b, S, opsz_h, round)
    target = spacing.min_gap(opsz_h)

    def dist(k):
        return pa.distance(affinity.translate(pb, adv + k, 0))
    if dist(kern) >= target:
        return 0.0
    lo, hi = kern, kern + 4 * reference.full_params(S, opsz_h)["G"]
    for _ in range(16):
        mid = (lo + hi) / 2
        if dist(mid) >= target:
            hi = mid
        else:
            lo = mid
    return hi - kern


@memo.cache  # seeded by fill_kern_tables
def _kern_table(opsz_h: float | None, round: float) -> dict[tuple[str, str], dict[float, float]]:
    """{pair: {weight master: kern}} at one opsz and CRNR master, drawing units: the rule's kern at each weight
    master, raised where the line between two masters falls short of min_gap at KERN_CHECK. A closing kern (< 0) is
    checked the same way (it is nonzero, so at the quarters): the line between its masters is raised only if it would
    bring the pair closer than min_gap; between the masters it closes by the line, not by the rule's half excess."""
    table = {pair: {S: spacing.kerning(S, opsz_h, round=round).get(pair, 0.0) for S in WEIGHTS} for pair in kern_pairs()}
    for (a, b), k in table.items():
        for lo, hi in zip(WEIGHTS, WEIGHTS[1:]):
            # a pair kerned at either end can rise anywhere inside (sharp f-z at the normal cut: 0 up to S 57, 3.4 by
            # S 60): look at the quarters too; otherwise the middle. (A pair needing kern only inside an interval and
            # at no weight master was measured over every whole S 32..80 at every opsz and CRNR master: at most 0.002
            # font units, c-d at S 39, CRNR 0, the normal cut.)
            raised = False
            for t in (0.25, 0.5, 0.75) if k[lo] or k[hi] else (0.5,):
                lack = _shortfall(a, b, lo + t * (hi - lo), opsz_h, round, (1 - t) * k[lo] + t * k[hi])
                if lack:
                    k[lo] += lack
                    k[hi] += lack
                    raised = True
            # a pair the quarters had to raise can still sag between them (_j at S 42, h 16: 3.6 font units short):
            # its eighths too
            for t in (0.125, 0.375, 0.625, 0.875) if raised else ():
                lack = _shortfall(a, b, lo + t * (hi - lo), opsz_h, round, (1 - t) * k[lo] + t * k[hi])
                if lack:
                    k[lo] += lack
                    k[hi] += lack
    return table


# The corner middle is measured on the rule's own spacing there, which the font approximates by interpolating its
# corner masters' spacing; shortfalls up to one font unit are of that order (most pairs: 0.25 drawing units at CRNR 75)
# and the min_gap tests' 1.5 font units already allow for them. Larger ones are the kern's own curve.
CORNER_SLACK = 0.5  # drawing units


@memo.cache  # seeded by fill_kern_tables
def _corner_raise(opsz_h: float | None, S: float) -> dict[float, dict[tuple[str, str], float]]:
    """{round: {pair: kern}} at one opsz and weight master for each corner master: _kern_table's kern, raised where
    the line between two corner masters falls short at their middle (`_kern_tables`). A pair's kern at one weight
    depends on nothing at another, so each weight is worked out on its own."""
    ks = {c / 100: {pair: k[S] for pair, k in _kern_table(opsz_h, c / 100).items()} for c in CORNERS}
    rounds = sorted(ks)
    for lo, hi in zip(rounds, rounds[1:]):
        for (a, b), k_lo in ks[lo].items():
            k_hi = ks[hi][(a, b)]
            if not (k_lo or k_hi):
                continue
            lack = _shortfall(a, b, S, opsz_h, (lo + hi) / 2, (k_lo + k_hi) / 2)
            if lack > CORNER_SLACK:
                ks[lo][(a, b)] = k_lo + lack
                ks[hi][(a, b)] = k_hi + lack
    return ks


@memo.cache  # filled from _kern_table and _corner_raise, which fill_kern_tables seeds
def _kern_tables(opsz_h: float | None) -> dict[float, dict[tuple[str, str], dict[float, float]]]:
    """{round: _kern_table} for the corner masters at one opsz master, raised where the line between two corner
    masters falls short at their middle (CRNR 25 and 75), at each weight master: the font interpolates a kern
    linearly along the corner axis too (c~ at S 64, h 16: 2.5 font units short at CRNR 25). Only pairs kerned at
    either corner master are checked (a pair needing kern at neither: none found over S 34..78, every opsz master)."""
    fill_kern_tables()  # every opsz master's tables in worker processes, when it can
    tables = {c / 100: {pair: dict(ks) for pair, ks in _kern_table(opsz_h, c / 100).items()} for c in CORNERS}
    for S in WEIGHTS:
        for r, ks in _corner_raise(opsz_h, S).items():
            for pair, k in ks.items():
                tables[r][pair][S] = k
    return tables


# fill_kern_tables: the kern tables in worker processes. Each step's units are independent (a full master's kerning;
# an (opsz, CRNR) master's _kern_table; an (opsz, weight) master's _corner_raise), and each runs the same function on
# the same arguments as a serial build, so the values are the same bit for bit; the workers' results are seeded into
# this process's caches by their arguments (memo.cache), where kern_pairs, _kern_tables and everything after them read
# them as if computed here. Nothing depends on the order the units finish in.
JOBS_ENV = "BETLAB_FONT_JOBS"  # worker processes for fill_kern_tables; 1 = serial, in this process
_FULL_MASTERS = [(S, h, c / 100) for _, h in OPSZ_MASTERS for c in CORNERS for S in WEIGHTS]  # (S, opsz_h, round)


def _jobs(jobs: int | None = None) -> int:
    """Worker processes: `jobs` if given; else BETLAB_FONT_JOBS if set; else 1 inside a pytest-xdist worker (its
    siblings hold the other cores); else the CPUs this process may run on. Always 1 when spawned workers could not
    start (`_spawnable`)."""
    if not _spawnable():
        return 1
    if jobs is not None:
        return max(1, jobs)
    if os.environ.get(JOBS_ENV):
        return max(1, int(os.environ[JOBS_ENV]))
    if os.environ.get("PYTEST_XDIST_WORKER"):
        return 1
    return len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1


def _spawnable() -> bool:
    """Whether a spawned worker can start: it imports the main module again, by name (python -m) or from its file
    (multiprocessing.spawn.get_preparation_data); a main read from stdin (python -) has neither. (A script that builds
    at import, without `if __name__ == "__main__":`, still fails loudly in its workers.)"""
    main = sys.modules.get("__main__")
    if getattr(getattr(main, "__spec__", None), "name", None):
        return True
    path = getattr(main, "__file__", None)
    if path is None:  # python -c, an interactive session: nothing to import again
        return True
    if not os.path.isabs(path) and multiprocessing.process.ORIGINAL_DIR is not None:
        path = os.path.join(multiprocessing.process.ORIGINAL_DIR, path)
    return os.path.isfile(path)


def _worker_init() -> None:
    os.environ[JOBS_ENV] = "1"  # a worker never starts workers of its own


def _master_kerning(S: float, opsz_h: float | None, round: float):
    """Worker: the rule's kerning at one full master and every glyph's metrics there (the masters' spacing)."""
    return spacing.kerning(S, opsz_h, round=round), {n: spacing.metrics(n, S, opsz_h, round) for n in GLYPH_ORDER[2:]}


def _cell_kern_table(opsz_h: float | None, round: float, pairs, kernings, metrics):
    """Worker: _kern_table at one (opsz, CRNR) master, from the kerning and metrics at its weight masters."""
    kern_pairs.seed(pairs)
    for S, kern in kernings.items():
        spacing.kerning.seed(kern, S, opsz_h, round=round)
    for (name, S), m in metrics.items():
        spacing.metrics.seed(m, name, S, opsz_h, round)
    return _kern_table(opsz_h, round)


def _cell_corner_raise(opsz_h: float | None, S: float, tables):
    """Worker: _corner_raise at one (opsz, weight) master, from the _kern_table of each corner master there."""
    for round, table in tables.items():
        _kern_table.seed(table, opsz_h, round)
    return _corner_raise(opsz_h, S)


def _pool(jobs: int) -> ProcessPoolExecutor:
    # spawn on every platform: a forked worker of a process with threads (pytest's page servers) can deadlock
    return ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("spawn"), initializer=_worker_init)


def _kerning_missing() -> list[tuple[float, float | None, float]]:
    return [(S, h, r) for S, h, r in _FULL_MASTERS if not spacing.kerning.cached(S, h, round=r)]


def _fill_kerning(pool: ProcessPoolExecutor) -> None:
    """Seed spacing.kerning and spacing.metrics at every full master (`_master_kerning` in the pool)."""
    todo = _kerning_missing()
    for (S, h, r), (kern, metrics) in zip(todo, pool.map(_master_kerning, *zip(*todo))):
        spacing.kerning.seed(kern, S, h, round=r)
        for name, m in metrics.items():
            spacing.metrics.seed(m, name, S, h, r)


def _fill_tables(pool: ProcessPoolExecutor) -> None:
    """Seed _kern_table at every (opsz, CRNR) master and _corner_raise at every (opsz, weight) master; an opsz's corner
    raises start as soon as its three tables are in."""
    pairs = kern_pairs()
    raises = {}

    def raise_corners(h):
        if all(_kern_table.cached(h, c / 100) for c in CORNERS):
            ts = {c / 100: _kern_table(h, c / 100) for c in CORNERS}
            raises.update({(h, S): pool.submit(_cell_corner_raise, h, S, ts) for S in WEIGHTS
                           if (h, S) not in raises and not _corner_raise.cached(h, S)})
    tables = {pool.submit(_cell_kern_table, h, r, pairs, {S: spacing.kerning(S, h, round=r) for S in WEIGHTS},
                          {(n, S): spacing.metrics(n, S, h, r) for S in WEIGHTS for n in GLYPH_ORDER[2:]}): (h, r)
              for _, h in OPSZ_MASTERS for r in (c / 100 for c in CORNERS) if not _kern_table.cached(h, r)}
    for _, h in OPSZ_MASTERS:  # an opsz whose tables were all here already
        raise_corners(h)
    for future in as_completed(tables):
        h, r = tables[future]
        _kern_table.seed(future.result(), h, r)
        raise_corners(h)
    for (h, S), future in raises.items():
        _corner_raise.seed(future.result(), h, S)


def fill_kern_tables(jobs: int | None = None) -> None:
    """Compute the kern tables (and below them the kerning and the metrics at every full master) in worker processes
    (`_jobs(jobs)`) and seed them into this process's caches; what is cached already is not computed again. Serially
    (1 process) it does nothing: the tables are computed here when first asked for."""
    jobs = _jobs(jobs)
    if jobs <= 1 or all(_kern_tables.cached(h) or all(_corner_raise.cached(h, S) for S in WEIGHTS)
                        for _, h in OPSZ_MASTERS):
        return
    with _pool(min(jobs, len(_FULL_MASTERS))) as pool:
        _fill_kerning(pool)
        _fill_tables(pool)


def kern_value(a: str, b: str, S: float, opsz_h: float | None, round: float = 1.0) -> int:
    """Kern of the pair, font units, rounded up so the inks stay at least min_gap apart (a closing kern, < 0, rounds
    toward 0: it closes up to a font unit less). At the font's full master
    locations the kern table's value (the rule, raised so the font's interpolation between the masters keeps
    min_gap); a full master made anywhere else (e.g. for a static instance) is the rule's own design for that
    location: the rule's kern, as its metrics are the rule's (`master`). It is not the variable font's interpolated
    kern there, which can differ by the interpolation error the min_gap tests bound."""
    if _is_full_master(S, opsz_h, round):
        h = next(h for _, h in OPSZ_MASTERS if (h is None) == (_master_opsz_h(opsz_h) is None)
                 and (h is None or abs(h - opsz_h) < 1e-6))
        c = next(c for c in CORNERS if abs(100 * round - c) < 1e-6)
        w = next(w for w in WEIGHTS if abs(S - w) < 1e-6)
        return math.ceil(FONT_SCALE * _kern_tables(h)[c / 100].get((a, b), {}).get(w, 0.0) - 1e-9)
    return math.ceil(FONT_SCALE * spacing.kerning(S, opsz_h, round=round).get((a, b), 0.0) - 1e-9)


def features(S: float, opsz_h: float | None, round: float = 1.0) -> str:
    """Feature file of the full master at weight S and optical size opsz_h: calt sets the sequence LOGO_TEXT with
    the logo alternates; kern moves the pairs of kern_pairs() by kern_value (apart, or the punctuation of a closing
    pair toward its letter or figure)."""
    sub = " ".join(f"{ch}' lookup LOGO" for ch in LOGO_TEXT)
    # an occurrence that shares its first b with the one before ("betlabetlab") starts after a substituted b.logo
    chained = logo_name(LOGO_TEXT[0]) + " " + " ".join(f"{ch}' lookup LOGO" for ch in LOGO_TEXT[1:])
    lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "",
             "lookup LOGO {", *(f"    sub {ch} by {logo_name(ch)};" for ch in sorted(reference.LOGO_LETTERS)),
             "} LOGO;", "", "feature calt {", f"    sub {sub};", f"    sub {chained};", "} calt;", "",
             "feature tnum {", f"    sub [{' '.join(symbols.FIGURES)}] by [{' '.join(TABULAR)}];", "} tnum;"]
    # the font's full masters list the same pairs (0 where one needs none) so varLib can merge them; a master made
    # anywhere else lists just the pairs its own rule kerns
    pairs = kern_pairs() if _is_full_master(S, opsz_h, round) else tuple(sorted(spacing.kerning(S, opsz_h, round=round)))
    if pairs:
        lines += ["", "feature kern {",
                  *(f"    pos {a} {b} {kern_value(a, b, S, opsz_h, round)};" for a, b in pairs), "} kern;"]
    return "\n".join(lines) + "\n"


def sparse_sources() -> list[tuple[float, float]]:
    """(S, EBAR) of the e-only sources added at every (opsz, CRNR) master location: the grid E_WEIGHTS x
    EBAR_SOURCES without the full masters (WEIGHTS at EBAR_DEFAULT). Only the e changes with EBAR."""
    return [(S, ebar) for S in E_WEIGHTS for ebar in EBAR_SOURCES
            if not (S in WEIGHTS and ebar == EBAR_DEFAULT)]


def glyph_sources() -> dict[tuple[float, float], tuple[str, ...]]:
    """{(S, EBAR): glyphs} of the glyph-only sources at every (opsz, CRNR) master location: the e (and its logo
    alternate) at sparse_sources, the c at C_WEIGHTS and the cut figures at CUT_WEIGHTS (both at EBAR_DEFAULT). Glyphs
    whose sources fall on one location share one source, as two sources at one location would clash."""
    out: dict[tuple[float, float], list[str]] = {}
    for S, ebar in sparse_sources():
        out.setdefault((S, ebar), []).extend(("e", logo_name("e")))
    for S in C_WEIGHTS:
        out.setdefault((S, EBAR_DEFAULT), []).append("c")
    for S in CUT_WEIGHTS:
        out.setdefault((S, EBAR_DEFAULT), []).extend(CUT_GLYPHS)
    return {k: tuple(v) for k, v in out.items()}


def write_masters(out_dir: Path) -> Path:
    """Write every master UFO and the designspace into out_dir; return the designspace path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fill_kern_tables()  # most of the build: the masters' kerning and kern tables, in worker processes
    doc = DesignSpaceDocument()
    for tag, name, lo, default, hi in (("wght", "Weight", 10 * WEIGHTS[0], 10 * DEFAULT[0], 10 * WEIGHTS[-1]),
                                       ("opsz", "Optical size", OPSZ_MASTERS[0][0], DEFAULT[1], OPSZ_MASTERS[-1][0]),
                                       (CORNER_TAG, CORNER_NAME, CORNERS[0], CORNER_DEFAULT, CORNERS[-1]),
                                       (EBAR_TAG, EBAR_NAME, EBAR_RANGE[0], EBAR_DEFAULT, EBAR_RANGE[1])):
        axis = AxisDescriptor()
        axis.tag, axis.name, axis.minimum, axis.default, axis.maximum = tag, name, lo, default, hi
        doc.addAxis(axis)
    def add(S, opsz, opsz_h, corner, ebar, glyphs):
        ufo = master(S, opsz, opsz_h, corner, ebar, glyphs)
        path = out_dir / f"{FILE_STEM}-wght{10 * S:.6g}-opsz{opsz:.2f}-crnr{corner:g}-ebar{ebar:g}.ufo"
        ufo.save(path, overwrite=True)
        source = SourceDescriptor()
        source.path, source.filename = str(path), path.name
        source.familyName, source.styleName = FAMILY, ufo.info.styleName
        source.location = {"Weight": 10 * S, "Optical size": opsz, CORNER_NAME: corner, EBAR_NAME: ebar}
        doc.addSource(source)

    full = [(S, EBAR_DEFAULT, None) for S in WEIGHTS]
    for opsz, opsz_h in OPSZ_MASTERS:
        for corner in CORNERS:
            for S, ebar, glyphs in full + [(S, ebar, g) for (S, ebar), g in glyph_sources().items()]:
                add(S, opsz, opsz_h, corner, ebar, glyphs)
    ds = out_dir / f"{FILE_STEM}.designspace"
    doc.write(ds)
    return ds


def build_variable(out_dir: Path) -> Path:
    """Build out_dir/betlabSans-VF.ttf with fontmake and compress it to .woff2 beside it;
    return the WOFF2 path. The UFO masters live in a temporary directory; fontmake's log is kept out of
    the way unless the build fails."""
    out_dir = Path(out_dir).resolve()  # fontmake runs in the temporary directory
    out_dir.mkdir(parents=True, exist_ok=True)
    ttf = out_dir / f"{FILE_STEM}.ttf"
    with tempfile.TemporaryDirectory() as tmp:
        ds = write_masters(Path(tmp))
        run = subprocess.run([sys.executable, "-m", "fontmake", "-m", str(ds), "-o", "variable",
                              "--output-path", str(ttf)], cwd=tmp, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"fontmake failed ({run.returncode}):\n{run.stdout}\n{run.stderr}")
    flag_overlaps(ttf)
    out = ttf.with_suffix(".woff2")
    woff2.compress(str(ttf), str(out))
    build_static(ttf)
    return out


def flag_overlaps(ttf: Path) -> None:
    """Set OVERLAP_SIMPLE on the glyphs drawn as overlapping contours (the &), so CoreText fills them without seams."""
    from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
    font = TTFont(ttf)
    glyf = font["glyf"]
    for name in OVERLAPPING:
        g = glyf[name]
        if g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
    font.save(ttf)


OVERLAPPING = [n for n in SYMBOLS if symbols.overlapping(n)]


VENDOR_ID = "BETL"  # placeholder 4-char vendor; also the vendor field of name ID 3

STATIC_PINS = {"wght": 10 * LOGO_S, "opsz": LOGO_FS, CORNER_TAG: CORNER_DEFAULT, EBAR_TAG: LOGO_EBAR}


def static_location(font: TTFont) -> dict[str, float]:
    """Axis location of the static instance: every axis in the font's fvar pinned, at its default unless
    STATIC_PINS names it (so a font with an axis this build no longer makes, such as an older CNTR, still
    comes out without fvar), and STATIC_PINS axes the font lacks left out."""
    location = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
    location.update({t: v for t, v in STATIC_PINS.items() if t in location})
    return location


def build_static(vf_ttf: Path) -> Path:
    """Static instance of the variable font at the default weight (export.LOGO_S), the
    normal cut (opsz export.LOGO_FS), the default corners (CRNR 100) and the logo's e bar (EBAR
    export.LOGO_EBAR), written beside it as STATIC_STEM.ttf and .woff2; return the TTF. Any other axis of the
    font is pinned at its default (`static_location`)."""
    vf_ttf = Path(vf_ttf)
    font = TTFont(vf_ttf)
    inst = instancer.instantiateVariableFont(font, static_location(font), updateFontNames=False)
    name = inst["name"]
    ps_name = f"{FAMILY.replace(' ', '')}-S{LOGO_S}"
    version = name.getDebugName(5).removeprefix("Version ").split(";")[0].strip()
    for nid, value in ((1, FAMILY), (2, "Regular"), (3, f"{version};{VENDOR_ID};{ps_name}"),
                       (4, f"{FAMILY} S{LOGO_S}"), (6, ps_name)):
        name.setName(value, nid, 3, 1, 0x409)
    for nid in (16, 17, 25):
        name.removeNames(nameID=nid)
    ttf = vf_ttf.with_name(f"{STATIC_STEM}.ttf")
    inst.save(str(ttf))
    flag_overlaps(ttf)
    woff2.compress(str(ttf), str(ttf.with_suffix(".woff2")))
    return ttf


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m betlab_font.build OUT_DIR")
    path = build_variable(Path(sys.argv[1]))
    print(path.with_suffix(".ttf"))
    print(path)
    print(path.with_name(f"{STATIC_STEM}.ttf"))
    print(path.with_name(f"{STATIC_STEM}.woff2"))
