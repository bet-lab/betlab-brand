import re

import pytest

from helpers import _hb_font, _ink_of, area_iou, e_slot, ink_gaps, instance, recording_ink, slot_of

from betlab_font import build, contours, export, raster, reference

E = export.LOGO_EBAR
NORMAL = [s for s in export.PATH_STATES if s[1] == 56 and s[3] == 100 and s[4] == E]
TOKEN = re.compile(r"([MLCZ])([^MLCZ]*)")


def _letters(state):
    return [c[0] for c in state["commands"]]


def _poly(commands, to_draw):
    """Polygon from commands via the repo's own contour flattening (to_polygon)."""
    cons, cur = [], None
    for c in commands:
        op, v = c[0], c[1:]
        pts = [to_draw(*v[i:i + 2]) for i in range(0, len(v), 2)]
        if op == "M":
            cur = []
        elif op == "L":
            cur.append(("line", tuple(pts)))
        elif op == "C":
            cur.append(("curve", tuple(pts)))
        else:
            cons.append(cur)
    return contours.to_polygon(cons)


def _parse_d(d):
    return [[op, *[float(x) for x in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", args)]]
            for op, args in TOKEN.findall(d)]


def test_same_command_structure_in_every_state():
    for ch, states in export.glyph_paths().items():
        assert len({tuple(_letters(s)) for s in states}) == 1, ch


def test_midpoint_of_extremes_matches_s56():
    paths = export.glyph_paths(NORMAL[:1] + NORMAL[-1:])
    for ch, (lo, hi) in paths.items():
        lsb = (reference.sidebearings(32)[ch][0] + reference.sidebearings(80)[ch][0]) / 2
        mid = [[a[0], *[(x + y) / 2 for x, y in zip(a[1:], b[1:])]] for a, b in zip(lo["commands"], hi["commands"])]
        shape = _poly(mid, lambda x, y: (x / 2 - lsb, (730 - y) / 2))
        iou = raster.iou(shape, reference.glyph(ch, 56, ebar=E))
        # e is not linear in S (its curl's radius and sweep: the font has e-only sources every 8 from S 32): the
        # S 32/80 midpoint scores 0.947.
        assert iou >= (0.94 if ch == 'e' else 0.97), (ch, iou)


def test_d_matches_contours():
    for S, opsz, opsz_h, corner, ebar in export.PATH_STATES:
        paths = export.glyph_paths([(S, opsz, opsz_h, corner, ebar)])
        for ch, (st,) in paths.items():
            cons, lsb, _ = export.state_glyph(ch, S, opsz_h, corner, ebar)
            shape = _poly(_parse_d(st["d"]), lambda x, y: (x / 2 - lsb, (730 - y) / 2))
            truth = contours.to_polygon(cons)
            iou = area_iou(shape, truth)
            assert iou >= 0.999, (ch, S, opsz, corner, ebar)


def test_corner_midpoint_matches_round_half():
    paths = export.glyph_paths([(56, 56, None, 0, E), (56, 56, None, 100, E)])
    for ch, (sharp, rnd) in paths.items():
        lsb = reference.sidebearings(56)[ch][0]
        mid = [[a[0], *[(x + y) / 2 for x, y in zip(a[1:], b[1:])]] for a, b in zip(sharp["commands"], rnd["commands"])]
        shape = _poly(mid, lambda x, y: (x / 2 - lsb, (730 - y) / 2))
        iou = raster.iou(shape, reference.glyph(ch, 56, round=0.5, ebar=E))
        print("corner-mid IoU", ch, round(iou, 4))
        assert iou >= 0.98, (ch, iou)


def test_paths_json_state_contract(tmp_path):
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    assert data["upm"] == 1000 and data["ascender"] == 730
    assert data["descender"] == -9  # the round e, a dip 9 under the baseline (2026-12-10)
    assert "spacing" in data and "interpolation" in data
    assert export.PATH_WEIGHTS == build.E_WEIGHTS and export.PATH_MASTER_WEIGHTS == build.WEIGHTS
    assert export.PATH_EBARS == build.EBAR_SOURCES
    expected = (
        {(S, op, 100, 4) for S in build.E_WEIGHTS for op in (16, 21.9178, 32.8767, 56)}
        | {(S, 56, c, 4) for S in build.E_WEIGHTS for c in (0, 50)}
        | {(56, 56, 100, e) for e in (-10, -2, 10, 16)}
    )
    assert len(expected) == 46
    for g in "betla":
        states = data["glyphs"][g]
        for st in states:
            assert {"S", "opsz", "corner", "ebar", "advance", "commands", "d"} <= set(st)
        got = [(st["S"], st["opsz"], st["corner"], st["ebar"]) for st in states]
        assert len(got) == len(set(got)) == 46
        assert set(got) == expected
        # the e bar states share the command structure of the default ones, and only the e moves
        assert len({tuple(c[0] for c in st["commands"]) for st in states}) == 1
        by = {(st["S"], st["opsz"], st["corner"], st["ebar"]): st["d"] for st in states}
        moved = {by[(56, 56, 100, e)] for e in build.EBAR_SOURCES}
        assert len(moved) == (5 if g == "e" else 1), g


def test_letters_without_a_source_blend_the_weight_masters():
    """At the e's own weights (S 40, 56, 72) the font has no source for b, t, l or a and blends its weight masters
    linearly, so their states there are that blend: the t at S 72 halfway between S 64 and 80, not the oracle's t
    there, whose crossbar (65/64 of 64 sqrt(S / 64)) is not linear above S 64. The e has its own source there."""
    paths = export.glyph_paths([(S, 56, None, 100, E) for S in (64, 72, 80)])
    for ch, (lo, mid, hi) in paths.items():
        blend = [v for a, b in zip(lo["commands"], hi["commands"]) for v in ((x + y) / 2 for x, y in zip(a[1:], b[1:]))]
        got = [v for c in mid["commands"] for v in c[1:]]
        off = max(abs(x - y) for x, y in zip(blend, got))
        assert (off <= 0.01) == (ch != "e"), (ch, off)
        assert (mid["advance"] == pytest.approx((lo["advance"] + hi["advance"]) / 2, abs=0.01)) or ch == "e"
    t72 = export._commands(contours.glyph_contours("t", 72, None, 1.0, E), export._state_bearings(72, None)["t"][0])
    assert max(abs(x - y) for a, b in zip(t72, paths["t"][1]["commands"]) for x, y in zip(a[1:], b[1:])) > 0.1


def _bracketed(data, ch, axis, value, at):
    """Commands of glyph ch at `value` on `axis` (S, opsz, corner or ebar), with the other axes at `at`, by the JSON's
    own `interpolation` rule: the two neighbouring states that bracket the value and share the other axis values."""
    keys = ("S", "opsz", "corner", "ebar")
    row = [st for st in data["glyphs"][ch] if all(st[k] == at[k] for k in keys if k != axis)]
    lo = max((st for st in row if st[axis] <= value), key=lambda st: st[axis])
    hi = min((st for st in row if st[axis] >= value), key=lambda st: st[axis])
    t = 0 if hi is lo else (value - lo[axis]) / (hi[axis] - lo[axis])
    return [[a[0], *((1 - t) * x + t * y for x, y in zip(a[1:], b[1:]))] for a, b in zip(lo["commands"], hi["commands"])]


def test_json_states_are_the_fonts_glyphs(built, tmp_path):
    """The written JSON against the font's own logo glyphs, which HarfBuzz draws at the location: every state (the e
    from its own sources, the other letters at the e's weights from the blend of the weight masters), and the JSON's
    linear interpolation between neighbouring states along the weight (every corner, the normal and the small cuts),
    the corner and the e bar (S 56: -10, -2, 4, 10, 16, the font's e sources). With corner states only at S 32, 56 and
    80 the e was 8.95 font units off at S 64, CRNR 0, and the t 5.72. The font turns the cubics into quadratics and
    rounds its masters and its compiled variations to whole units (at the worst state, the e at S 48, CRNR 0, each
    step alone moves the outline 0.32, 0.57 and 0.47 font units), so they are up to 1.25 apart (measured 1.04 there;
    the other letters 0.72)."""
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    ttf = built.with_suffix(".ttf")

    def off(ch, cmds, S, opsz, corner, ebar):
        font = _ink_of(_hb_font(ttf, 10 * S, opsz, corner, ebar), build.logo_name(ch))
        return recording_ink(_recording(cmds)).boundary.hausdorff_distance(font.boundary)

    for ch, states in data["glyphs"].items():
        for st in states:
            d = off(ch, st["commands"], st["S"], st["opsz"], st["corner"], st["ebar"])
            assert d <= 1.25, (ch, st["S"], st["opsz"], st["corner"], st["ebar"], d)
    between = ([("S", S, dict(opsz=56, corner=c, ebar=E)) for c in (0, 50, 100) for S in (36, 44, 52, 60, 68, 76)]
               + [("S", S, dict(opsz=op, corner=100, ebar=E)) for op in (16, 21.9178) for S in (44, 60, 76)]
               + [("corner", c, dict(S=56, opsz=56, ebar=E)) for c in (25, 75)]
               + [("ebar", eb, dict(S=56, opsz=56, corner=100)) for eb in (-6, 1, 7, 13)])
    for axis, value, at in between:
        loc = dict(at, **{axis: value})
        for ch in data["glyphs"]:
            d = off(ch, _bracketed(data, ch, axis, value, at), loc["S"], loc["opsz"], loc["corner"], loc["ebar"])
            assert d <= 1.25, (ch, axis, value, at, d)


def test_ebar_midpoint_matches_reference():
    """Halfway between the EBAR -10 and 16 states (S 56, normal cut) is the oracle e at ebar 3."""
    lo, hi = export.glyph_paths([(56, 56, None, 100, -10), (56, 56, None, 100, 16)])["e"]
    lsb = reference.sidebearings(56)["e"][0]
    mid = [[a[0], *[(x + y) / 2 for x, y in zip(a[1:], b[1:])]] for a, b in zip(lo["commands"], hi["commands"])]
    shape = _poly(mid, lambda x, y: (x / 2 - lsb, (730 - y) / 2))
    assert area_iou(shape, reference.glyph("e", 56, ebar=3)) >= 0.99


def _json_states(data, ch, S):
    """{opsz: state} of glyph ch at weight S, corner 100, the logo's e bar, from the path JSON."""
    return {st["opsz"]: st for st in data["glyphs"][ch]
            if st["S"] == S and st["corner"] == 100 and st["ebar"] == E}


def _interpolated(data, ch, S, opsz):
    """Glyph ch at (S, opsz) by linear interpolation between the two neighbouring opsz states, as the JSON's
    `interpolation` note tells consumers to: (commands, advance)."""
    states = _json_states(data, ch, S)
    lo = max(o for o in states if o <= opsz)
    hi = min(o for o in states if o >= opsz)
    t = 0 if hi == lo else (opsz - lo) / (hi - lo)
    a, b = states[lo], states[hi]
    cmds = [[ca[0], *((1 - t) * x + t * y for x, y in zip(ca[1:], cb[1:]))] for ca, cb in zip(a["commands"], b["commands"])]
    return cmds, (1 - t) * a["advance"] + t * b["advance"]


def _recording(commands):
    """JSON commands (font units, y down) as a RecordingPen recording in font units, y up."""
    def up(v):
        return tuple((v[i], 730 - v[i + 1]) for i in range(0, len(v), 2))
    ops = {"M": "moveTo", "L": "lineTo", "C": "curveTo", "Z": "closePath"}
    return [(ops[c[0]], up(c[1:])) for c in commands]


def _json_gaps(data, S, opsz, text="betla"):
    """Ink gaps (font units) between neighbouring glyphs of `text` laid out by the interpolated JSON advances."""
    x, boxes = 0, []
    for ch in text:
        cmds, advance = _interpolated(data, ch, S, opsz)
        x0, _, x1, _ = recording_ink(_recording(cmds)).bounds
        boxes.append((x + x0, x + x1))
        x += advance
    return [b[0] - a[1] for a, b in zip(boxes, boxes[1:])]


@pytest.mark.parametrize("h", [13, 17, 19, 21, 23, 24, 26, 30, 36])
@pytest.mark.parametrize("S", [32, 48, 64, 80])
def test_json_opsz_interpolation_matches_the_font(built, tmp_path, S, h):
    """Interpolating the JSON linearly between neighbouring opsz states gives the font's e gap (below the bar, above
    the curl's end) within 1 font unit and its letter gaps within 1.5 at every size: the font interpolates both
    linearly in opsz between the same states. From h 24 the e is the normal cut's, the oracle's own gap. (The gaps:
    the font rounds glyph points and advances to whole units, measured up to 1.30 off at the t-l gap, S 48, h 17.)"""
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    opsz = h / 0.73
    cmds, _ = _interpolated(data, "e", S, opsz)
    rec = _recording(cmds)
    ttf = built.with_suffix(".ttf")
    font_slot = e_slot(instance(ttf, 10 * S, opsz))
    json_slot = slot_of(recording_ink(rec))
    if h >= 24:
        assert json_slot == pytest.approx(2 * slot_of(reference.glyph("e", S, None, 1.0, E)), abs=1.0)
    assert json_slot == pytest.approx(font_slot, abs=1.0)
    assert _json_gaps(data, S, opsz) == pytest.approx(ink_gaps(ttf, "betla", 10 * S, opsz, logo=True), abs=1.5)


@pytest.mark.parametrize("h", [11.68, 16, 24])
def test_json_weight_interpolation_in_small_band_matches_the_font(built, tmp_path, h):
    """Between the JSON's weight stations at one small height (the font's e weights, every 8 from S 32), linear
    interpolation in S gives the font's e gap within 1.0 font unit at S 50..70."""
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    opsz = 16 if h == 11.68 else round(h / 0.73, 4)
    states = sorted((st for st in data["glyphs"]["e"] if st["opsz"] == opsz and st["corner"] == 100
                     and st["ebar"] == E), key=lambda st: st["S"])
    ttf = built.with_suffix(".ttf")
    for S in (50, 54, 58, 62, 66, 70):
        lo = max((st for st in states if st["S"] <= S), key=lambda st: st["S"])
        hi = min((st for st in states if st["S"] >= S), key=lambda st: st["S"])
        t = 0 if hi is lo else (S - lo["S"]) / (hi["S"] - lo["S"])
        cmds = [[a[0], *((1 - t) * x + t * y for x, y in zip(a[1:], b[1:]))]
                for a, b in zip(lo["commands"], hi["commands"])]
        rec = _recording(cmds)
        err = abs(slot_of(recording_ink(rec)) - e_slot(instance(ttf, 10 * S, opsz)))
        assert err <= 1.0, (h, S, err)
