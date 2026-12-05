"""Test the shared hatch and the floor mask used in the two trap clips."""
import numpy as np
from PIL import Image

from ambition_sprite2d_renderer.authoring import stage_hatch as hatch, swing_effects
from ambition_sprite2d_renderer.authoring.part_flipbook import (
    CONTINUOUS_REPLAY_TOLERANCE, build_rig_flipbook, largest_wrong_blob, parity,
)
from ambition_sprite2d_renderer.targets.characters import performer
from ambition_sprite2d_renderer.targets.props import generic_world_fx as world


def test_closed_image_matches_hatch_painter_and_has_clear_border():
    closed = hatch.closed_texture()
    assert closed.size == (128, 36)
    assert closed.tobytes() == hatch.render((64, 18), (32, 8), openness=0,
                                          supersample=4, output_scale=2).tobytes()
    alpha = np.asarray(closed.getchannel('A'))
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    assert np.count_nonzero(alpha >= 192) > 1800


def test_leaf_pivots_stay_fixed_and_aperture_opens():
    center = (64, 64)
    closed, open_ = [hatch.render((128, 128), center, openness=p) for p in (0, 1)]
    # The center changes from the surface of the two leaves to the dark shaft.
    assert sum(open_.getpixel((64, 64))[:3]) < sum(closed.getpixel((64, 64))[:3])
    assert open_.getpixel((64, 64))[3] == 255
    assert open_.getpixel((64, 42))[3] == 0  # open middle; no suspended plank
    for i in range(11):
        image = hatch.render((128, 128), center, openness=i / 10, dust_age=i/10)
        alpha = np.asarray(image.getchannel('A'))
        assert not alpha[[0, -1], :].any()
        assert not alpha[:, [0, -1]].any()
        # The front rim does not move as the leaves rotate.
        assert image.getpixel((64, 71)) == closed.getpixel((64, 71))


def test_detached_hatch_contract_and_shared_closed_asset(tmp_path):
    assert next(row for row in world.ROWS if row[0] == 'trapdoor_boards') == ('trapdoor_boards', 8, 52)
    frames = [world._draw_frame('trapdoor_boards', i, 8) for i in range(8)]
    assert frames[-1].getbbox() is None
    assert len({f.tobytes() for f in frames}) == 7
    assert frames[3].tobytes() == frames[4].tobytes()
    for i, f in enumerate(frames):
        assert not np.asarray(f.getchannel('A'))[[0, -1], :].any(), i
    paths = world.render(tmp_path)
    path = tmp_path / hatch.CLOSED_FILE
    assert path in paths
    assert hatch.CLOSED_FILE in world.SHEET_FILES
    assert Image.open(path).tobytes() == hatch.closed_texture().tobytes()


def test_mask_stops_body_at_fixed_floor_and_does_not_move_with_feet():
    size = (128, 128)
    body = Image.new('RGBA', size, (255, 1, 255, 255))
    axes = [((64, 25), (64, 89)), ((64, 25), (64, 77)),
            ((64, 25), (64, 60)), ((64, 25), (64, 60))]
    frames = swing_effects.draw_trapdoor([body] * 4, active=[0, 1, 2], axes=axes, arriving=True)
    for i, frame in enumerate(frames[:3]):
        assert frame.getpixel((64, 80))[3] == 0, i
        assert frame.getpixel((64, 40)) == body.getpixel((64, 40))
    assert frames[3].tobytes() == body.tobytes()


def test_real_trap_clips_record_without_painting_and_replay():
    f = performer._FIGHTER
    rows = [r for r in f.doc().rows() if r[0] in {'blink_in', 'blink_out'}]
    assert {tuple(r) for r in rows} == {('blink_in', 8, 52), ('blink_out', 6, 52)}
    clip = lambda row, n: type(f)._clip_frames.__wrapped__(f, row, n)
    size = f.frame_size()
    flipbook = build_rig_flipbook('performer', rows, f.render_frame, None,
                                  (size[0]/2, size[1]), size,
                                  render_clip=clip, paint=False)
    for name, count, _ in rows:
        spec = f.spec_for(name)
        axes = f._strike_axes(name, count, f.padding())
        originals = clip(name, count)
        for i, reference in enumerate(originals):
            actual = flipbook.recompose(name, i)
            assert parity(reference, actual, **CONTINUOUS_REPLAY_TOLERANCE) <= .01, (name,i)
            assert largest_wrong_blob(reference, actual, **CONTINUOUS_REPLAY_TOLERANCE) <= 6, (name,i)
            if i in spec['trapdoor']['active']:
                tracks = [d.track for d in flipbook.clips[name][1][i]]
                assert tracks[0] == 'overlay:swing_under'
                assert 'overlay:trapdoor_visible_body' in tracks
                assert tracks[-1] == 'overlay:swing'
        # The stage apparatus is not an attack volume.
        assert all(not frame['poly'] for frame in swing_effects.authored_hit_frames(originals, spec, axes=axes))
