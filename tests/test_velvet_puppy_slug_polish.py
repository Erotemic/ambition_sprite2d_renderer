"""The dream texture follows the soft body; jaw and appendages are parts."""
from dataclasses import replace
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.targets.characters import puppy_slug_velvet as velvet


def test_material_coordinates_follow_body():
    q = velvet._pose_for('walk', 3, 10)
    turn = replace(q, center=(55., 61.), angle=q.angle+90.)
    for u, v, *_ in velvet.DREAM_EYES:
        p = velvet._skin_point(q, u, v)
        actual = velvet._skin_point(turn, u, v)
        expected = (turn.center[0]-(p[1]-q.center[1]), turn.center[1]+p[0]-q.center[0])
        assert actual == pytest.approx(expected)


def test_mouth_hinge_and_ear_mounts():
    q = velvet.Pose()
    for angle in (0., -90., 180.):
        for opening in (0., .5, 1.):
            pose = replace(q, angle=angle, mouth_open=opening, head_lift=-3., head_reach=2.)
            stage = velvet._Stage()
            velvet._stage_face(stage, pose)
            by_name = {entry[-1]: entry for entry in stage.entries}
            head, jaw = by_name['head'], by_name['jaw']
            assert jaw[5]-head[5] == pytest.approx(27*opening)
            assert math.dist(jaw[4], head[4]) == pytest.approx(math.hypot(.5,5.3))
            assert jaw[2] == ('jaw', 1.)  # same local jaw texture at every angle
            for near in (False, True):
                _, _, base, _ = velvet._ear_shape(pose, near)
                assert math.dist(base, head[4]) < 16.


def test_published_hierarchy_and_reconstruction(tmp_path):
    velvet.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path/'puppy_slug_velvet_parts.ron')
    assert not book.baked_clips
    assert book.frame_count() == sum(n for _, n, _ in velvet.ROWS)
    assert book.track_parents == velvet.TRACK_PARENTS
    assert set(book.tweens) == set(velvet.TWEEN_ROWS)
    for row, (_, frames) in book.clips.items():
        for i in range(len(frames)):
            for t in ((0., .25, .5, .75) if row in book.tweens else (0.,)):
                draws = tween_draws(book,row,i,t)
                assert len(draws) <= 24
                im = Image.new('RGBA', book.frame_size)
                book.draw_frame(im,row,i,book.feet,draws=draws)
                box=im.getchannel('A').getbbox()
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3]) > 0, (row,i,t)
