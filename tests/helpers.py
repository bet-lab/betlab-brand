"""Test helpers that read outlines and spacing back out of a built font."""
from functools import lru_cache
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import replayRecording
from fontTools.ttLib import TTFont
import shapely
from fontTools.varLib import instancer
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from betlab_font import build, reference


class _FlattenPen(BasePen):
    """Collects each contour as a closed polyline (curves cut into `steps` straight pieces). A point within 1e-6 of
    the one before is dropped: a zero-length fillet (CRNR 0) flattens to one point repeated with last-digit jitter,
    which GEOS reads as a self-intersection, and buffer(0) can then drop the whole ring (the e's cut at fractional
    locations, e.g. wght 560, opsz 28.77, CRNR 0, EBAR 10)."""

    def __init__(self, glyphset, steps: int = 32):
        super().__init__(glyphset)
        self.steps, self.rings, self._ring = steps, [], []

    def _add(self, p):
        if not self._ring or abs(p[0] - self._ring[-1][0]) > 1e-6 or abs(p[1] - self._ring[-1][1]) > 1e-6:
            self._ring.append(p)

    def _moveTo(self, p):
        self._ring = [p]

    def _lineTo(self, p):
        self._add(p)

    def _curveToOne(self, c1, c2, p):
        p0 = self._getCurrentPoint()
        for i in range(1, self.steps + 1):
            t = i / self.steps; s = 1 - t
            self._add(tuple(s ** 3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t ** 3 * d
                            for a, b, c, d in zip(p0, c1, c2, p)))

    def _qCurveToOne(self, c, p):
        p0 = self._getCurrentPoint()
        for i in range(1, self.steps + 1):
            t = i / self.steps; s = 1 - t
            self._add(tuple(s * s * a + 2 * s * t * b + t * t * d for a, b, d in zip(p0, c, p)))

    def _closePath(self):
        self.rings.append(self._ring)
        self._ring = []


def _signed_area(ring) -> float:
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))


def _ink(font: TTFont, ch: str) -> Polygon:
    """Ink of glyph `ch` in font units. TrueType orientation decides fill: clockwise contours fill,
    counter-clockwise ones cut holes, so a font with reversed contours yields no ink instead of passing."""
    pen = _FlattenPen(font.getGlyphSet())
    font.getGlyphSet()[ch].draw(pen)
    # buffer(0) mends the hair-thin loops that a zero-length fillet (CRNR 0) leaves after the
    # instancer rounds its points to whole font units
    fills = [Polygon(r).buffer(0) for r in pen.rings if _signed_area(r) < 0]
    holes = [Polygon(r).buffer(0) for r in pen.rings if _signed_area(r) > 0]
    return unary_union(fills).difference(unary_union(holes))


def outline_of(font: TTFont, ch: str, unscale: float = 1.0) -> Polygon:
    """Ink of glyph `ch` as a shapely polygon, moved so the ink starts at x = 0 and divided by `unscale`
    (2.0 brings font units back to drawing units)."""
    ink = _ink(font, ch)
    return affinity.scale(affinity.translate(ink, -ink.bounds[0], 0), 1 / unscale, 1 / unscale, origin=(0, 0))


@lru_cache(maxsize=None)
def instance(path: Path, wght: float, opsz: float, crnr: float = 100,
             ebar: float = build.EBAR_DEFAULT) -> TTFont:
    """Static instance of the variable font at (wght, opsz, CRNR, EBAR), user coordinates. Cached: do not
    modify."""
    return instancer.instantiateVariableFont(TTFont(path), {"wght": wght, "opsz": opsz, "CRNR": crnr,
                                                            "EBAR": ebar})


def _font_ink_gaps(font: TTFont, text: str, logo: bool = False) -> list[float]:
    """Horizontal white between the ink boxes of neighbouring glyphs, font units, laid out by their hmtx advances
    (no shaping: no calt, no kern). `logo` draws the wordmark letters' logo alternates (build.logo_name), as the logo
    files do."""
    cmap, hmtx, glyphs = font.getBestCmap(), font["hmtx"], font.getGlyphSet()
    x, boxes = 0, []
    for ch in text:
        name = build.logo_name(ch) if logo else cmap[ord(ch)]
        pen = BoundsPen(glyphs)  # tight ink bounds, not the control box
        glyphs[name].draw(pen)
        x_min, _, x_max, _ = pen.bounds
        boxes.append((x + x_min, x + x_max))
        x += hmtx[name][0]
    return [b[0] - a[1] for a, b in zip(boxes, boxes[1:])]


def ink_gaps(path: Path, text: str, wght: float, opsz: float, crnr: float = 100,
             ebar: float = build.EBAR_DEFAULT, logo: bool = False) -> list[float]:
    """Ink gaps (font units) between neighbouring glyphs of `text` set in the built font at (wght, opsz, CRNR,
    EBAR); `logo` as in _font_ink_gaps."""
    return _font_ink_gaps(instance(path, wght, opsz, crnr, ebar), text, logo)


@lru_cache(maxsize=None)
def _hb_face(path: str):
    import uharfbuzz as hb
    return hb.Face(hb.Blob.from_file_path(path))


def _hb_font(path: Path, wght: float, opsz: float, crnr: float, ebar: float):
    import uharfbuzz as hb
    font = hb.Font(_hb_face(str(path)))
    font.set_variations({"wght": wght, "opsz": opsz, "CRNR": crnr, "EBAR": ebar})
    return font


def shape(path: Path, text: str, wght: float, opsz: float, crnr: float = 100, ebar: float = build.EBAR_DEFAULT,
          features: dict | None = None) -> list[tuple[str, int, int]]:
    """`text` shaped by HarfBuzz in the variable font at (wght, opsz, CRNR, EBAR), default features (calt, kern):
    (glyph name, x of its origin, advance) per glyph, font units."""
    import uharfbuzz as hb
    font = _hb_font(path, wght, opsz, crnr, ebar)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    x, out = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((font.glyph_to_string(info.codepoint), x + pos.x_offset, pos.x_advance))
        x += pos.x_advance
    return out


def _ink_of(font, name: str) -> Polygon:
    """Ink of glyph `name` drawn by a HarfBuzz font at its location, font units, at the origin."""
    pen = _FlattenPen(None)
    font.draw_glyph_with_pen(font.get_glyph_from_name(name), pen)
    fills = [Polygon(r).buffer(0) for r in pen.rings if _signed_area(r) < 0]
    holes = [Polygon(r).buffer(0) for r in pen.rings if _signed_area(r) > 0]
    return unary_union(fills).difference(unary_union(holes))


def shaped_inks(path: Path, text: str, wght: float, opsz: float, crnr: float = 100,
                ebar: float = build.EBAR_DEFAULT) -> list[tuple[str, Polygon]]:
    """(glyph name, ink placed where HarfBuzz puts it) per glyph of the shaped `text`, font units; outlines drawn by
    HarfBuzz at the location (no instancer rounding)."""
    font = _hb_font(path, wght, opsz, crnr, ebar)
    return [(name, affinity.translate(_ink_of(font, name), x, 0)) for name, x, _ in shape(path, text, wght, opsz, crnr, ebar)]


def area_iou(a: Polygon, b: Polygon) -> float:
    """Intersection over union of two polygons by exact area. The raster IoU samples every 0.5 drawing
    units, which is one font unit - the instancer's rounding step - so an integer-rounded edge that lands
    on a sample column flips the whole column: the S 40 `l` scores 0.988 rastered, 0.997 by area."""
    return a.intersection(b).area / a.union(b).area


def reference_gaps(S: float, opsz_h: float | None = None, text: str = "betlab") -> list[float]:
    """Ink gaps (drawing units) between neighbouring glyphs of the oracle word."""
    polys = [poly for _, poly, _, _ in reference.word(S, opsz_h, text)]
    return [b.bounds[0] - a.bounds[2] for a, b in zip(polys, polys[1:])]


def e_slot(font: TTFont) -> float:
    """The e's gap (font units): the shortest white from the curled lower stroke's end to the bar above it (slot_of)."""
    return slot_of(_ink(font, "e"))


def recording_ink(value) -> Polygon:
    """Ink of a RecordingPen recording (y up), even-odd over its flattened contours: for outlines that are not
    in a font, such as the path-data JSON."""
    pen = _FlattenPen(None)
    replayRecording(value, pen)
    ink = Polygon()
    for ring in pen.rings:
        ink = ink.symmetric_difference(Polygon(ring).buffer(0))
    return ink


def slot_of(ink: Polygon) -> float:
    """The e's gap (as in `e_slot`) of an e given as its ink, y up, in any units and placed anywhere.

    Right of the ring's centre and below its middle the ink holds the curled stroke (from the e's bottom, O under the baseline) and, when the
    bar sits low, the bar and the circle above the gap; the curl is the part that reaches the bottom. The gap is the
    shortest white from the curl to the ink above its highest point (the bar, and the ring beyond the bar's end):
    straight up to the bar's level underside where the end lies under the bar. Where the end reaches past the bar's
    end (sharp corners and a nearly level end, when the small cut's 1 px floor holds the gap: S 80, EBAR -10 at
    h 11.68), it runs diagonally to the bar's corner, wider than the drop to the bar's level (reference.e_gap_white),
    where a probe straight up would miss the bar and meet the ring's top. A closed gap measures 0 and cannot pass.
    Loose specks within about one font unit (0.002 of the e's height) of the letter, and no wider than that, count as
    part of the stroke they sit by: at sharp corners (CRNR 0) the zero-length fillets' coincident points round apart
    to whole font units and leave such loops beside the outline. main's font has them too (226 across the CRNR 0 grid,
    at most 0.15 font units across), and they cannot be removed at the source: every CRNR master needs the same
    points. The largest beside this e is 0.63 font units across (S 40, CRNR 0, EBAR 4 at h 16), 0.11 from the curl's
    end; as a separate piece above the curl it would stand in for the bar and measure the gap as 0.11. Joined to the
    curl it still counts as ink, so the gap is measured from it. Every other piece, such as ink loose in the middle of
    the gap, is measured as it is. The hairline between a joined speck and its stroke is not measured: it is not the
    e's gap, and on screen it is ink. slot_of reads an e drawn as the oracle draws it (the reference tests in
    test_build hold the font's e to that, across sizes, corners and EBAR); an e whose bar is cut away can measure some
    other opening."""
    x0, y0, x1, y1 = ink.bounds
    unit, eps = 0.002 * (y1 - y0), 1e-6 * (y1 - y0)
    pieces = list(getattr(ink, "geoms", [ink]))
    body = max(pieces, key=lambda g: g.area)
    bridges = [shapely.shortest_line(g, body).buffer(eps) for g in pieces
               if g is not body and g.distance(body) < unit
               and max(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]) < unit]
    ink = unary_union(pieces + bridges)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    parts = ink.intersection(box(cx + 0.01 * (x1 - x0), y0 - 1, x1 + 1, cy))
    curl = min(getattr(parts, "geoms", [parts]), key=lambda g: g.bounds[1])
    assert curl.bounds[1] <= y0 + 0.01 * (y1 - y0), f"no stroke along the bottom right of the ring: {curl.bounds}"
    top = curl.bounds[3]
    above = ink.intersection(box(cx + 0.01 * (x1 - x0), top + eps, x1 + 1, y1 + 1))
    assert not above.is_empty, f"nothing above the curl's top at y = {top}"
    gap = curl.distance(above)
    assert gap > 2 * eps, f"the gap is closed at y = {top}"
    return gap


def reference_ink(ch: str, S: float, opsz_h: float | None = None, round: float = 1.0, ebar: float = 0.0) -> Polygon:
    """reference.glyph moved so its ink starts at x = 0, as outline_of does with a font's glyph (the fillets of v, w and
    x pull their ink in from their box)."""
    ref = reference.glyph(ch, S, opsz_h, round, ebar)
    return affinity.translate(ref, -ref.bounds[0], 0)
