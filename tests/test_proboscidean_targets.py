"""Check the proboscidean poses, contacts, and runtime publication."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from PIL import Image
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import elephant, woolly_mammoth
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters._proboscidean_family import (
    LEG_LENGTHS, PHASES, WALK,
)

TARGETS = [woolly_mammoth, elephant]


@pytest.mark.parametrize('target', TARGETS)
def test_clip_contract_and_metadata(target):
    authored = {'attack_side', 'windup'} if target is woolly_mammoth else set()
    assert [row for row in target.ROWS[:-1] if row[0] not in authored] == [
        row for row in K.ENEMY_ROWS if row[0] not in authored
    ]
    assert target.ROWS[-1][0] == 'turnaround'
    assert target.ACTOR_METADATA['body']['body_plan'] == 'Quadruped'
    assert target.ACTOR_METADATA['actor']['character_id'] == target.TARGET_NAME


@pytest.mark.parametrize('target', TARGETS)
def test_fixed_length_chains_and_reachable_contacts(target):
    art = target._art
    for row, frames, _ in target.ROWS[:-1]:
        count = 96 if row == 'walk' else frames
        for i in range(count):
            p = art.supported_pose(art.pose(row, i, count), 'side')
            for spec in art.leg_specs('side'):
                hip, knee, foot, goal = art.leg_geometry(p, spec, 'side')
                assert math.dist(hip, knee) == pytest.approx(LEG_LENGTHS[0])
                assert math.dist(knee, foot) == pytest.approx(LEG_LENGTHS[1])
                assert foot == pytest.approx(goal)
            points, length = art.trunk_geometry(p, 'side')
            for a, b in zip(points, points[1:]):
                assert math.dist(a, b) == pytest.approx(length)


def test_walk_support():
    for i in range(256):
        t = i / 256
        support = [WALK.foot_offset(t, phase)[1] == 0 for phase in PHASES.values()]
        assert sum(support) >= 3


@pytest.mark.parametrize('target', TARGETS)
def test_authored_frames_fit_cell(target):
    for row, count, _ in target.ROWS:
        for i in range(count):
            image = target.render_frame(row, i, count)
            box = visible_bbox(image)
            if row == 'death' and i == count - 1:
                assert box is None
            else:
                assert box is not None
                assert 0 < box[0] < box[2] < image.width
                assert 0 < box[1] < box[3] < image.height


@pytest.mark.parametrize('target', TARGETS)
def test_runtime_parts(target, tmp_path):
    target.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / (target.TARGET_NAME + '_parts.ron'))
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {row for row, _, _ in target.ROWS}
    assert book.feet[0] == pytest.approx(target._art.turn_center)
    # The trunk and eyes attach to the skull, not to the world.
    assert book.track_parents['trunk'] == 'head'
    assert book.track_parents['eyes'] == 'head'

    for row in book.tweens:
        frames = book.clips[row][1]
        count = len(frames)
        for i in range(count if row in K.LOOPS else count - 1):
            if row == 'death' and i == count - 2:
                continue
            for u in (.25, .5, .75):
                draws = blend_draws(frames[i], frames[(i + 1) % count], u, book.track_parents)
                tracks = {draw.track: draw for draw in draws}
                for spec in target._art.leg_specs('side'):
                    name = spec[0]
                    for a, b, length in [('upper', 'lower', LEG_LENGTHS[0]),
                                         ('lower', 'foot', LEG_LENGTHS[1])]:
                        assert math.dist(tracks[name + '_' + a].at,
                                         tracks[name + '_' + b].at) == pytest.approx(length, abs=.5)
                for flip in (False, True):
                    canvas = Image.new('RGBA', book.frame_size)
                    book.draw_frame(canvas, row, i, book.feet, flip=flip, draws=draws)
                    box = visible_bbox(canvas)
                    assert box is not None
                    assert 0 < box[0] < box[2] < canvas.width
                    assert 0 < box[1] < box[3] < canvas.height
