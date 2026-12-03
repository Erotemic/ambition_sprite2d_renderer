"""Check giraffid-family articulation and publication."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import masai_giraffe, okapi
from ambition_sprite2d_renderer.targets.characters import _okapi_family as family
from ambition_sprite2d_renderer.authoring.part_scene import reflect


@pytest.mark.parametrize('target', [okapi, masai_giraffe])
def test_profile_and_turnaround(target):
    turns = [target._render_frame('turnaround', i, 5) for i in range(5)]
    assert turns[0].tobytes() == reflect(target.ART, turns[4]).tobytes()
    assert turns[1].tobytes() == reflect(target.ART, turns[3]).tobytes()
    assert len({im.tobytes() for im in turns}) == 5


def test_species_distinction():
    assert masai_giraffe.ART.b.neck_rise > okapi.ART.b.neck_rise
    assert masai_giraffe.ART.FRAME_SIZE[1] > okapi.ART.FRAME_SIZE[1]
    assert masai_giraffe._render_frame('idle', 0, 12).tobytes() != okapi._render_frame('idle', 0, 12).tobytes()


@pytest.mark.parametrize('target', [okapi, masai_giraffe])
def test_hoof_targets_and_bone_lengths(target):
    art = target.ART
    for row, count, _ in target.ROWS:
        for i in range(count):
            pose = art.pose(row, i, count)
            for name in ('far_hind', 'far_fore', 'near_hind', 'near_fore'):
                pts, goal, lengths, _, _ = art.leg_geometry(row, i, count, pose, name)
                assert math.dist(pts[0], pts[1]) == pytest.approx(lengths[0])
                assert math.dist(pts[1], pts[2]) == pytest.approx(lengths[1])
                assert pts[-1] == pytest.approx(goal)


@pytest.mark.parametrize('target', [okapi, masai_giraffe])
def test_authored_frames_fit(target):
    for row, count, _ in target.ROWS:
        for i in range(count):
            frame = target._render_frame(row, i, count)
            box = visible_bbox(frame)
            assert box is not None, (target.TARGET_NAME, row, i)
            assert min(box[0], box[1], frame.width - box[2], frame.height - box[3]) >= 2, (target.TARGET_NAME, row, i, box)


@pytest.mark.parametrize('target_name', ['okapi', 'masai_giraffe'])
def test_runtime_publication(tmp_path, target_name):
    target = okapi if target_name == 'okapi' else masai_giraffe
    target.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / f'{target_name}_parts.ron')
    assert book.realize == 'parts'
    for row in family.TWEENS:
        n = len(book.clips[row][1])
        for i in range(n if row in family.LOOPS else n - 1):
            draws = tween_draws(book, row, i, .5)
            im = Image.new('RGBA', book.frame_size)
            book.draw_frame(im, row, i, book.feet, draws=draws)
            box = visible_bbox(im)
            assert box is not None
            assert min(box[0], box[1], im.width - box[2], im.height - box[3]) >= 2, (target_name, row, i, box)


def test_multiscale_coat_is_deterministic_and_has_pale_channels():
    import numpy as np
    from ambition_sprite2d_renderer.targets.characters._coat_patterns import cellular_patches
    x, y = np.meshgrid(np.arange(-80,81,.5), np.arange(-80,81,.5))
    cover, tone = cellular_patches(x,y,spacing=20.,channel=.124,roughness=.13)
    again, again_tone = cellular_patches(x,y,spacing=20.,channel=.124,roughness=.13)
    assert np.array_equal(cover, again)
    assert np.array_equal(tone, again_tone)
    assert .35 < (cover > .5).mean() < .78
    assert np.unique(tone).size > 30
    other, _ = cellular_patches(x,y,spacing=20.,seed=93)
    assert np.mean(abs(cover-other)) > .12


def test_pattern_clipped_to_anatomical_raster():
    import numpy as np
    from ambition_sprite2d_renderer.authoring.part_scene import PartScene
    from ambition_sprite2d_renderer.targets.characters._coat_patterns import cellular_patches, paint_surface
    c = PartScene(masai_giraffe.ART)
    with c.part('test_pattern'):
        c.oval((0,0), 17, 31, '#e6c79a', None)
        before = c.local.image.getchannel('A').tobytes()
        before_rgba = c.local.image.tobytes()
        paint_surface(c, lambda x,y: cellular_patches(x,y,spacing=9.), '#643a21')
        assert before == c.local.image.getchannel('A').tobytes()
        assert before_rgba != c.local.image.tobytes()


def test_masai_neck_uses_same_skin_across_poses():
    from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
    ops = []
    for row, i, n in [('idle',0,12),('walk',4,8),('attack_side',3,8),('graze',5,12)]:
        with recorded_paint(paint=False) as recording:
            frame = masai_giraffe._render_frame(row,i,n)
        draws = {op.name:op for op in recording.ops_for(frame)}
        assert not any('patch' in name or 'marking' in name for name in draws)
        ops.append(draws['neck'])
        assert draws['head'].parent == 'neck'
    assert len({op.sprite.tobytes() for op in ops}) == 1
    assert len({op.degrees for op in ops}) > 1
