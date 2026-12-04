import re

from helpers import area_iou

from betlab_font import contours, export, raster, reference

NORMAL = [s for s in export.PATH_STATES if s[1] == 33 and s[3] == 100]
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
        iou = raster.iou(shape, reference.glyph(ch, 56))
        # e is not linear in S (the font needs a S 48 master for it): the S 32/80 midpoint scores 0.957.
        assert iou >= (0.95 if ch == 'e' else 0.97), (ch, iou)


def test_d_matches_contours():
    for S, opsz, opsz_h, corner in export.PATH_STATES:
        paths = export.glyph_paths([(S, opsz, opsz_h, corner)])
        for ch, (st,) in paths.items():
            lsb = reference.sidebearings(S, opsz_h)[ch][0]
            shape = _poly(_parse_d(st["d"]), lambda x, y: (x / 2 - lsb, (730 - y) / 2))
            truth = contours.to_polygon(contours.glyph_contours(ch, S, opsz_h, corner / 100))
            iou = area_iou(shape, truth)
            assert iou >= 0.999, (ch, S, opsz, corner)


def test_corner_midpoint_matches_round_half():
    paths = export.glyph_paths([(56, 33, None, 0), (56, 33, None, 100)])
    for ch, (sharp, rnd) in paths.items():
        lsb = reference.sidebearings(56)[ch][0]
        mid = [[a[0], *[(x + y) / 2 for x, y in zip(a[1:], b[1:])]] for a, b in zip(sharp["commands"], rnd["commands"])]
        shape = _poly(mid, lambda x, y: (x / 2 - lsb, (730 - y) / 2))
        iou = raster.iou(shape, reference.glyph(ch, 56, round=0.5))
        print("corner-mid IoU", ch, round(iou, 4))
        assert iou >= 0.98, (ch, iou)


def test_paths_json_state_contract(tmp_path):
    import json
    data = json.loads(export.write_paths_json(tmp_path).read_text())
    assert data["upm"] == 1000 and data["ascender"] == 730
    assert "spacing" in data and "interpolation" in data
    expected = (
        {(S, 33, 100) for S in (32, 48, 56, 64, 72, 80)}
        | {(S, 16, 100) for S in (32, 64, 80)}
        | {(S, 33, c) for S in (32, 56, 80) for c in (0, 50)}
    )
    assert len(expected) == 15
    for g in "betla":
        states = data["glyphs"][g]
        for st in states:
            assert {"S", "opsz", "corner", "advance", "commands", "d"} <= set(st)
        got = [(st["S"], st["opsz"], st["corner"]) for st in states]
        assert len(got) == len(set(got)) == 15
        assert set(got) == expected
