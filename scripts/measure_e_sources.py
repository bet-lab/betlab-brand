"""Measure how far the variable font's e drifts from the oracle for candidate e-only source grids, without building.

The e does not depend on the optical size, so the opsz layers of the font are identical and only weight, corner
rounding and bar height (EBAR) matter. Each candidate is the full masters (build.WEIGHTS x build.CORNERS at
EBAR_DEFAULT) plus e-only sources on E_WEIGHTS x EBAR_SOURCES x CORNERS; the e is interpolated with varLib's own
VariationModel (on unrounded drawing-unit points) and compared with reference.glyph by Hausdorff distance.

Usage: uv run python scripts/measure_e_sources.py
"""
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


def worst(e_weights, ebar_sources, weights=range(32, 71, 3), crnrs=(0, 25, 50, 75, 100), ebars=range(-10, 17, 2)):
    sources = {(S, c, build.EBAR_DEFAULT) for S in build.WEIGHTS for c in build.CORNERS}
    sources |= {(S, c, e) for S in e_weights for c in build.CORNERS for e in ebar_sources}
    sources = sorted(sources)
    model = VariationModel([_loc(*s) for s in sources], axisOrder=["wght", "CRNR", "EBAR"])
    like = contours.glyph_contours("e", 64, None, 1.0, build.EBAR_DEFAULT)
    values = [_points(contours.glyph_contours("e", S, None, c / 100, e)) for S, c, e in sources]
    deltas = model.getDeltas(values)
    out = (0.0, None)
    for S, c, e in itertools.product(weights, crnrs, ebars):
        pts = model.interpolateFromDeltas(_loc(S, c, e), deltas)
        ours = contours.to_polygon(_contours(pts, like)).boundary
        d = ours.hausdorff_distance(reference.glyph("e", S, None, c / 100, e).boundary)
        out = max(out, (d, (S, c, e)))
    return out, len(sources)


if __name__ == "__main__":
    for e_weights, ebar_sources in [((32, 48, 64, 80), (-10, 4, 16)),
                                    ((32, 48, 64, 80), (-10, -2, 4, 10, 16)),
                                    ((32, 40, 48, 56, 64, 72, 80), (-10, 4, 16)),
                                    ((32, 40, 48, 56, 64, 72, 80), (-10, -2, 4, 10, 16)),
                                    ((32, 40, 48, 56, 64, 72, 80), (-10, -6, -2, 4, 10, 16))]:
        (d, at), n = worst(e_weights, ebar_sources)
        print(f"E_WEIGHTS {e_weights} EBAR {ebar_sources}: {n} sources per opsz, worst {d:.3f} at S/CRNR/EBAR {at}",
              flush=True)
