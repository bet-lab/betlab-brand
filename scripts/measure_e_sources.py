"""Measure how far the variable font's e drifts from the oracle for candidate e-only source grids, without building.

Each candidate is the full masters (build.WEIGHTS x build.CORNERS at EBAR_DEFAULT) plus e-only sources on E_WEIGHTS x
EBAR_SOURCES x CORNERS, at one opsz master at a time (the e depends on the optical size through its gap, the letter
gap G, below h 18.25). The e is interpolated with varLib's own VariationModel (on unrounded drawing-unit points) and
compared with reference.glyph by Hausdorff distance over S 32..80, CRNR 0/50/100 and EBAR -10..16. The worst is
reported apart for the grid cells the gap cap's crease crosses: the gap is min(G, 2/3 of the lower counter)
(reference.E_GAP_CAP), a fold that no interpolation between a cell's corners follows.

Usage: uv run python scripts/measure_e_sources.py
"""
import bisect
import itertools

import numpy as np
from fontTools.varLib.models import VariationModel

from betlab_font import build, contours, reference


def _norm(v, lo, default, hi):
    return (v - default) / (hi - default) if v > default else (v - default) / (default - lo) if v < default else 0.0


def _loc(S, crnr, ebar):
    return {"wght": _norm(10 * S, 320, 640, 800), "CRNR": _norm(crnr, 0, 100, 100),
            "EBAR": _norm(ebar, *build.EBAR_RANGE[:1], build.EBAR_DEFAULT, build.EBAR_RANGE[1])}


def _points(cons):
    out = []
    for contour in cons:
        out.append(contour[-1][1][-1])
        for _, pts in contour:
            out.extend(pts)
    return np.array(out, dtype=float)


def _contours(points, like):
    it = iter(map(tuple, points))
    out = []
    for contour in like:
        next(it)
        out.append([(kind, tuple(next(it) for _ in pts)) for kind, pts in contour])
    return out


def _capped(S, opsz_h, ebar):
    return reference.e_curl(S, opsz_h, ebar)["gap"] < reference.params(S, opsz_h)["G"] - 1e-9


def _across(S, opsz_h, ebar, weights, ebars):
    """Whether (S, ebar) lies in a source-grid cell whose corners (or itself) fall on both sides of the cap's crease."""
    i = min(max(bisect.bisect_right(weights, S), 1), len(weights) - 1)
    j = min(max(bisect.bisect_right(ebars, ebar), 1), len(ebars) - 1)
    states = {_capped(s, opsz_h, b) for s in weights[i - 1:i + 1] for b in ebars[j - 1:j + 1]}
    return len(states | {_capped(S, opsz_h, ebar)}) > 1


def worst(e_weights, ebar_sources, opsz_h=None, weights=range(32, 81, 2), crnrs=(0, 50, 100),
          ebars=range(-10, 17, 2)):
    """((away, at), (across, at), sources per opsz): the worst Hausdorff away from and across the cap's crease."""
    sources = {(S, c, build.EBAR_DEFAULT) for S in build.WEIGHTS for c in build.CORNERS}
    sources |= {(S, c, e) for S in e_weights for c in build.CORNERS for e in ebar_sources}
    sources = sorted(sources)
    model = VariationModel([_loc(*s) for s in sources], axisOrder=["wght", "CRNR", "EBAR"])
    like = contours.glyph_contours("e", 64, opsz_h, 1.0, build.EBAR_DEFAULT)
    deltas = model.getDeltas([_points(contours.glyph_contours("e", S, opsz_h, c / 100, e)) for S, c, e in sources])
    grid_w, grid_e = sorted(set(e_weights) | set(build.WEIGHTS)), sorted(ebar_sources)
    out = {False: (0.0, None), True: (0.0, None)}
    for S, c, e in itertools.product(weights, crnrs, ebars):
        pts = model.interpolateFromDeltas(_loc(S, c, e), deltas)
        d = contours.to_polygon(_contours(pts, like)).boundary.hausdorff_distance(
            reference.glyph("e", S, opsz_h, c / 100, e).boundary)
        k = _across(S, opsz_h, e, grid_w, grid_e)
        out[k] = max(out[k], (d, (S, c, e)))
    return out[False], out[True], len(sources)


if __name__ == "__main__":
    for e_weights in [(32, 48, 64, 80), (32, 40, 48, 56, 64, 72, 80)]:
        for _, opsz_h in build.OPSZ_MASTERS:
            (d, at), (dx, atx), n = worst(e_weights, (-10, -2, 4, 10, 16), opsz_h)
            print(f"E_WEIGHTS {e_weights} at h {opsz_h}: {n} sources per opsz; worst {d:.3f} at S/CRNR/EBAR {at}, "
                  f"in cells across the cap's crease {dx:.3f} at {atx}", flush=True)
