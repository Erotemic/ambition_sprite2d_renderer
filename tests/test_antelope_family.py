"""Check antelope articulation, species profiles and runtime publication."""
from dataclasses import replace
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.characters import giant_sable as sable
from ambition_sprite2d_renderer.targets.characters import _antelope_family as family
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_legacy_combat_contract():
    assert sable.ROWS[:len(family.K.ENEMY_ROWS)] == family.K.ENEMY_ROWS
    assert sable.ART.ACTOR_METADATA['animation_bindings']['locomotion.turnaround']['animation'] == 'turnaround'


def test_hoof_targets_and_bone_lengths():
    art = sable.ART
    for row, count, _ in sable.ROWS:
        for i in range(count):
            pose = art.pose(row, i, count)
            for name in ('far_hind', 'far_fore', 'near_hind', 'near_fore'):
                pts, goal, lengths, _, _ = art.leg_geometry(row, i, count, pose, name)
                assert math.dist(pts[0], pts[1]) == pytest.approx(lengths[0])
                assert math.dist(pts[1], pts[2]) == pytest.approx(lengths[1])
                assert pts[-1] == pytest.approx(goal)
                assert math.dist(pts[2], pts[3]) == pytest.approx(math.hypot(2 if name.endswith('fore') else 4, art.b.cannon))


def test_horns_and_turnaround():
    a = family.horn_points(family.SABLE, 1, 90)
    b = family.horn_points(family.SABLE, -1, 90)
    for (x, y), (xx, yy) in zip(a, b):
        assert x == pytest.approx(-xx)
        assert y == pytest.approx(yy)
    turns = [sable._render_frame('turnaround', i, 5) for i in range(5)]
    assert turns[0].tobytes() == family.reflect(sable.ART, turns[4]).tobytes()
    assert turns[1].tobytes() == family.reflect(sable.ART, turns[3]).tobytes()
    assert len({im.tobytes() for im in turns}) == 5


def test_independent_profile():
    # Exercise a shorter-necked, longer-bodied variant without a new renderer.
    profile = replace(family.SABLE, name='test_antelope', neck_rise=35., hip=66.,
                      head_width=13., horn_rise=48., horn_sweep=35.,
                      horn_spread=24., horn_ridges=9, face_markings=False,
                      pale_belly=False, stride=12., mane=0.)
    art = family.AntelopeArt(profile, sable.ACTOR_METADATA)
    assert family.horn_points(profile, 1, 45) != family.horn_points(family.SABLE, 1, 45)
    for i in (2, 3, 4):
        frame = art.render_frame('turnaround', i, 5)
        assert frame.getbbox()
        assert frame.tobytes() != sable._render_frame('turnaround', i, 5).tobytes()
    for i in range(8):
        p = art.pose('walk', i, 8)
        for name in ('far_hind', 'far_fore', 'near_hind', 'near_fore'):
            pts, goal, _, _, _ = art.leg_geometry('walk', i, 8, p, name)
            assert pts[-1] == pytest.approx(goal)


def test_authored_frames_fit():
    for row, count, _ in sable.ROWS:
        for i in range(count):
            frame = sable._render_frame(row, i, count)
            box = visible_bbox(frame)
            assert box is not None, (row, i)
            assert min(box[0], box[1], frame.width-box[2], frame.height-box[3]) >= 2, (row, i, box)


def test_runtime_publication(tmp_path):
    sable.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / 'giant_sable_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {name for name, _, _ in sable.ROWS}
    for row in family.TWEENS:
        n = len(book.clips[row][1])
        for i in range(n if row in family.LOOPS else n-1):
            draws = tween_draws(book, row, i, .5)
            for flip in (False, True):
                im = Image.new('RGBA', book.frame_size)
                book.draw_frame(im, row, i, book.feet, flip=flip, draws=draws)
                box = visible_bbox(im)
                assert box is not None
                assert min(box[0], box[1], im.width-box[2], im.height-box[3]) >= 2, (row, i, flip, box)
