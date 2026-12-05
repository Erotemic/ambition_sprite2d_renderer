"""Geometry, timing and actual atlas checks for Emmy Ethereal's effects."""
from __future__ import annotations

import math

import numpy as np
import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.targets.props import noether_vfx as n

EXPECTED = [
    ('symmetry_axis_snap', 9, 50), ('invariant_core', 12, 70),
    ('conserved_pair_exchange', 12, 66), ('group_orbit', 12, 68),
    ('generator_steps', 10, 54), ('broken_symmetry_shards', 10, 50),
    ('ether_cancel', 9, 54), ('equivalence_bridge', 10, 58),
    ('conservation_transfer', 12, 64), ('proof_complete', 11, 58),
    ('paired_trajectory', 12, 62), ('conserved_current', 12, 66),
]
LOOPS = {'invariant_core', 'conserved_pair_exchange', 'group_orbit',
         'paired_trajectory', 'conserved_current'}


def draw(name, phase):
    c = n.Canvas(n.FRAME_SIZE, 4)
    n.DRAWERS[name](c, phase)
    return c.finish()


def premultiplied(image):
    a = np.asarray(image, dtype=np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def test_timing_and_fade_contract():
    assert n.ROWS == EXPECTED
    assert {name for name, spec in n.SPECS.items() if spec['loop']} == LOOPS
    assert n.FX == {'cue_family': 'noether', 'residency': 'OwnedByCharacter', 'fade': 'OverItsLife'}
    assert all(point == n.CENTER for point in n.ORIGINS.values())


@pytest.mark.parametrize('name,count,ms', EXPECTED)
def test_frames_are_distinct_readable_and_unclipped(name, count, ms):
    frames = [draw(name, i / (count if name in LOOPS else count - 1)) for i in range(count)]
    assert len(set(frame.tobytes() for frame in frames)) == count
    for image in frames:
        assert image.mode == 'RGBA' and image.size == n.FRAME_SIZE
        alpha = np.asarray(image.getchannel('A'))
        assert not alpha[[0, -1], :].any()
        assert not alpha[:, [0, -1]].any()
    assert max(np.count_nonzero(np.asarray(f.getchannel('A')) >= 128) for f in frames) >= 200
    assert frames[count // 2].tobytes() == draw(name, (count // 2) / (count if name in LOOPS else count - 1)).tobytes()
    if name not in LOOPS:
        assert not frames[-1].getbbox()


@pytest.mark.parametrize('name,count,ms', [row for row in EXPECTED if row[0] in LOOPS])
def test_loop_has_no_discontinuous_wrap(name, count, ms):
    start = draw(name, 0.)
    assert start.tobytes() == draw(name, 1.).tobytes()
    # Testing only phase zero against one would accept a reset at the seam.
    # Compare the actual last-to-first change with the other frame transitions.
    frames = [premultiplied(draw(name, i / count)) for i in range(count)]
    steps = np.array([np.mean(np.abs(b - a)) for a, b in zip(frames, frames[1:])])
    wrap = np.mean(np.abs(frames[-1] - frames[0]))
    assert wrap <= 1.35 * steps.max() + .0001


def test_reflection_and_antipodal_geometry():
    for left, right in zip(n._wing(-1), n._wing(1)):
        assert len(left) == len(right) == 3
        for a, b in zip(left, right):
            assert a[0] + b[0] == 144 and a[1] == b[1]
    for p in np.linspace(0, 1, 49):
        a, b = n._pair_positions(float(p))
        assert a[0] + b[0] == pytest.approx(144)
        assert a[1] + b[1] == pytest.approx(144)
        u = n._trajectory_parameter(float(p))
        a, b = n._trajectory_point(-1, u), n._trajectory_point(1, u)
        assert a[0] + b[0] == pytest.approx(144)
        assert a[1] == b[1]


def test_current_is_uniform_in_arclength_and_periodic():
    distances = []
    for u in np.arange(0, 1, .01):
        # Numerical length of one packet's path, using smaller arc steps
        # than the drawing model. The lengths should agree all around.
        points = [n._current_point(float(u + .116 * j / 100)) for j in range(101)]
        distances.append(sum(math.dist(a, b) for a, b in zip(points, points[1:])))
    assert max(distances) - min(distances) < .01
    for p in (0., .25, .7):
        offsets = [u for u, _ in n._current_packets(p)]
        assert np.diff(offsets) == pytest.approx([1/6] * 5)
    assert n._current_point(0) == n._current_point(1)


def test_transfer_amount_monotone_and_bounded():
    values = [n._transfer_amount(float(p)) for p in np.linspace(0, 1, 51)]
    assert values[0] == 0 and values[-1] == 1
    assert np.all(np.diff(values) >= 0)


def test_publish_preserves_every_pixel_and_centered_anchor(tmp_path):
    paths = n.render(tmp_path)
    assert len(paths) == 8
    assert all(path.is_file() and path.stat().st_size for path in paths)
    meta = yaml.safe_load((tmp_path / 'noether_vfx_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == n.FRAME_SIZE
    atlas = Image.open(tmp_path / meta['image']).convert('RGBA')
    for row, (name, count, ms) in zip(meta['rows'], EXPECTED, strict=True):
        assert (row['animation'], len(row['rects']), row['duration_ms']) == (name, count, ms)
        for i, rect in enumerate(row['rects']):
            assert rect['anchors']['origin'] == {'x': 72., 'y': 72.}
            anchor = n.SPECS[name].get('extra_anchor')
            if anchor:
                assert rect['anchors'][anchor] == rect['anchors']['origin']
            x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
            restored = Image.new('RGBA', n.FRAME_SIZE)
            restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
            expected = draw(name, i / (count if name in LOOPS else count - 1))
            a, b = premultiplied(restored), premultiplied(expected)
            assert np.array_equal(a, b), (name, i)
            assert rect['effect']['clear_frame'] == (name not in LOOPS and i == count - 1)
