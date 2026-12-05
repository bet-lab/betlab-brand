import re

import pytest

from helpers import area_iou, e_slot, ink_gaps, instance, recording_ink, slot_of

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
        # e is not linear in S (the font needs a S 48 master for it): the S 32/80 midpoint scores 0.957.
        assert iou >= (0.95 if ch == 'e' else 0.97), (ch, iou)


def test_d_matches_contours():
    for S, opsz, opsz_h, corner, ebar in export.PATH_STATES:
        paths = export.glyph_paths([(S, opsz, opsz_h, corner, ebar)])
        for ch, (st,) in paths.items():
            lsb = export._state_bearings(S, opsz_h)[ch][0]
            shape = _poly(_parse_d(st["d"]), lambda x, y: (x / 2 - lsb, (730 - y) / 2))
            truth = contours.to_polygon(contours.glyph_contours(ch, S, opsz_h, corner / 100, ebar))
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
    assert "spacing" in data and "interpolation" in data
    expected = (
        {(S, 56, 100, 4) for S in (32, 48, 56, 64, 72, 80)}
        | {(S, op, 100, 4) for S in (32, 48, 64, 80) for op in (16, 21.9178, 24.6575, 27.3973, 30.137, 32.8767)}
        | {(round(build.kink_s(h), 4), op, 100, 4)
           for h, op in ((18, 24.6575), (20, 27.3973), (22, 30.137), (24, 32.8767))}
        | {(S, 56, c, 4) for S in (32, 56, 80) for c in (0, 50)}
        | {(56, 56, 100, e) for e in (-10, 16)}
    )
    assert len(expected) == 42
    for g in "betla":
        states = data["glyphs"][g]
        for st in states:
            assert {"S", "opsz", "corner", "ebar", "advance", "commands", "d"} <= set(st)
        got = [(st["S"], st["opsz"], st["corner"], st["ebar"]) for st in states]
        assert len(got) == len(set(got)) == 42
        assert set(got) == expected
        # the e bar states share the command structure of the default ones, and only the e moves
        assert len({tuple(c[0] for c in st["commands"]) for st in states}) == 1
        by = {(st["S"], st["opsz"], st["corner"], st["ebar"]): st["d"] for st in states}
        moved = {by[(56, 56, 100, e)] for e in (-10, 4, 16)}
        assert len(moved) == (3 if g == "e" else 1), g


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


@pytest.mark.parametrize("h", [17, 19, 21, 23, 24, 26, 30, 36])
@pytest.mark.parametrize("S", [32, 48, 64, 80])
def test_json_opsz_interpolation_matches_the_font(built, tmp_path, S, h):
    """Interpolating the JSON linearly between neighbouring opsz states gives the font's e slot and letter gaps
    within 1 font unit at h 24 and in the transition (h 26, 30, 36). With only the opsz 16 and 56 states the e slot
    was 54.56 instead of 39.54 at S 32, h 24 (with the 0.28 S slot then), and the gaps kept shrinking above h 24.
    S 48 has measured exceptions that lie in the font, not the JSON: the JSON e slot is within 0.2 font units of
    the rule 2 x slot(S, h) at S 48 (asserted below), but the built font's own S 48 e slot is up to 1.17 above its
    rule (1.12 in the whole transition and at the normal cut, h 41), (measured: the instance at the S 48 master
    location is not integer, the gvar deltas being whole font units under overlapping weight tents, and the
    S 48 e is not exactly its master). The JSON follows the rule, so its match to the font is 1.13 there."""
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    opsz = h / 0.73
    cmds, _ = _interpolated(data, "e", S, opsz)
    rec = _recording(cmds)
    ttf = built.with_suffix(".ttf")
    font_slot = e_slot(instance(ttf, 10 * S, opsz))
    json_slot = slot_of(recording_ink(rec), rec)
    # the JSON follows the rule (measured within 0.86 at S 80, h 17 where the rule's 1 / h branch is not linear)
    assert json_slot == pytest.approx(2 * reference.params(S, h)["slot"], abs=1.0)
    # S 48: font slot measured up to 1.127 off the JSON (h 24), within 1.0 at every other weight
    assert json_slot == pytest.approx(font_slot, abs=1.25 if S == 48 else 1.0)
    # known deviations of the font's own e slot from its rule (measured): 1.40 at S 80, h 17; at S 48 1.007 at
    # h 21, 1.167 at h 23 and 1.12 above (see the docstring)
    rule_tol = 1.5 if (S, h) == (80, 17) else 1.25 if (S == 48 and h >= 21) else 1.0
    assert font_slot == pytest.approx(2 * reference.params(S, h)["slot"], abs=rule_tol)
    # measured gap deviations: 1.035 at h 19 (all S), 1.02 at S 48, h 17 (the t-l gap)
    gap_tol = 1.25 if (h == 19 or (S == 48 and h == 17)) else 1.0
    assert _json_gaps(data, S, opsz) == pytest.approx(ink_gaps(ttf, "betla", 10 * S, opsz), abs=gap_tol)


@pytest.mark.parametrize("h", [18, 20, 22, 24])
def test_json_weight_interpolation_in_small_band_matches_the_font(built, tmp_path, h):
    """Between the JSON's weight stations at one small height (32, 48, branch S_b(h), 64, 80), linear interpolation
    in S gives the font's e slot within 1.0 font unit at S 50..70 (those bracketed by states at that height)."""
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    opsz = round(h / 0.73, 4)
    states = sorted((st for st in data["glyphs"]["e"] if st["opsz"] == opsz and st["corner"] == 100
                     and st["ebar"] == E), key=lambda st: st["S"])
    ttf = built.with_suffix(".ttf")
    worst = 0.0
    for S in (50, 54, 58, 62, 66, 70):
        lo = max((st for st in states if st["S"] <= S), key=lambda st: st["S"], default=None)
        hi = min((st for st in states if st["S"] >= S), key=lambda st: st["S"], default=None)
        assert lo and hi
        t = 0 if hi is lo else (S - lo["S"]) / (hi["S"] - lo["S"])
        cmds = [[a[0], *((1 - t) * x + t * y for x, y in zip(a[1:], b[1:]))]
                for a, b in zip(lo["commands"], hi["commands"])]
        rec = _recording(cmds)
        err = abs(slot_of(recording_ink(rec), rec) - e_slot(instance(ttf, 10 * S, opsz)))
        worst = max(worst, err)
        print("slot err h", h, "S", S, round(err, 3))
        assert err <= 1.0, (h, S, err)
    print("worst h", h, round(worst, 3))
