"""Raster comparison of outlines: sample pixel centres on a common grid and compare the ink masks."""
import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from .contours import Contour, to_polygon


def _mask(g: BaseGeometry, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    shapely.prepare(g)
    return shapely.contains_xy(g, xs, ys)


def iou(a: list[Contour] | BaseGeometry, b: BaseGeometry, scale: float = 2.0) -> float:
    """Intersection over union of the ink of `a` and `b`, rasterised at `scale` pixels per drawing unit."""
    if not isinstance(a, BaseGeometry):
        a = to_polygon(a)
    if a.is_empty and b.is_empty:
        return 1.0
    x0, y0, x1, y1 = a.union(b).bounds
    step = 1 / scale
    gx = np.arange(x0 - 1 + step / 2, x1 + 1, step)
    gy = np.arange(y0 - 1 + step / 2, y1 + 1, step)
    xs, ys = np.meshgrid(gx, gy)
    ma, mb = _mask(a, xs, ys), _mask(b, xs, ys)
    return float(np.logical_and(ma, mb).sum() / np.logical_or(ma, mb).sum())
