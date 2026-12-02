"""Check ground contacts and attachment frames of the shared rabbit rig."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.targets.characters._lagomorph import (
    LagomorphArt, STANCE, gait_phase,
)


@pytest.mark.parametrize('species', ['rabbit', 'jackalope'])
@pytest.mark.parametrize('row', ['walk', 'run'])
def test_bounding_contacts(species, row):
    art = LagomorphArt(species)
    previous = {}
    for i in range(128):
        scene = art.scene(row, i, 128)
        for draw in scene.ops:
            if not draw.name.endswith('_paw'):
                continue
            fore, near = 'fore' in draw.name, 'near' in draw.name
            t = gait_phase(i/128, fore, near)
            if t < STANCE:
                x, y = (v / scene.s for v in draw.at)
                ground = art.GROUND - 7 + (0 if near else -5)
                assert y == pytest.approx(ground, abs=.35)
                if draw.name in previous and previous[draw.name][0] < t:
                    assert x <= previous[draw.name][1] + .35
                previous[draw.name] = (t, x)
            else:
                previous.pop(draw.name, None)


@pytest.mark.parametrize('species', ['rabbit', 'jackalope'])
def test_head_attachment_frames(species):
    art = LagomorphArt(species)
    reference = {}
    for row in ['idle', 'run', 'jump', 'fall', 'death']:
        for i in range(8):
            scene = art.scene(row, i, 8)
            draws = {draw.name: draw for draw in scene.ops}
            head = draws['head']
            names = ['far_ear', 'near_ear', 'face']
            if art.antlered:
                names += ['far_antler', 'near_antler']
            else:
                assert not any('antler' in name for name in draws)
            for name in names:
                child = draws[name]
                assert child.parent == 'head'
                offset = rotate_point(tuple(v / scene.s for v in sub(child.at, head.at)),
                                      -head.degrees)
                if name not in reference:
                    reference[name] = offset
                assert math.dist(offset, reference[name]) < .6
                if 'antler' in name:
                    assert child.degrees == pytest.approx(head.degrees)
