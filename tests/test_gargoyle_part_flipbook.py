"""The gargoyle publishes anatomical parts and uses five distinct turn views."""
from PIL import ImageChops

from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import gargoyle


def test_turnaround_views():
    row = next(row for row in gargoyle.ROWS if row[0] == 'turnaround')
    assert row[1:] == (5, 51)
    frames = [gargoyle._render_frame('turnaround', i, 5) for i in range(5)]
    for frame in frames:
        x0, y0, x1, y1 = frame.getchannel('A').getbbox()
        assert 0 < x0 < x1 < frame.width
        assert 0 < y0 < y1 < frame.height
    assert ImageChops.difference(frames[3], gargoyle.quarter_frame()).getbbox() is None
    assert ImageChops.difference(frames[2], gargoyle.front_frame()).getbbox() is None
    assert ImageChops.difference(frames[4], gargoyle.side_frame('idle', 0, 12)).getbbox() is None


def test_part_tracks_and_reuse():
    rows = [row for row in gargoyle.ROWS if row[0] in ('walk', 'turnaround')]
    flipbook = build_rig_flipbook(gargoyle.TARGET_NAME, rows, gargoyle._render_frame,
                                 None, (210., 261.), gargoyle.FRAME_SIZE, (), paint=False)
    flipbook.pack()
    assert not flipbook.baked_clips
    assert flipbook.frame_count() == 21
    assert flipbook.packed_texels() < 21 * gargoyle.FRAME_SIZE[0] * gargoyle.FRAME_SIZE[1]
    assert flipbook.track_parents['fore_near_paw'] == 'fore_near_shin'
    assert flipbook.track_parents['fore_near_shin'] == 'fore_near_upper'
    assert flipbook.track_parents['fore_near_upper'] == 'torso'
    assert flipbook.track_parents['wing_far'] == 'torso'
    assert flipbook.track_parents['jaw'] == 'head'
    _, walk = flipbook.clips['walk']
    # The shoulder and shin each carry independent, rotating tracks. The
    # wing and head stay separate in front-to-back draw order.
    for frame in walk:
        tracks = [draw.track for draw in frame]
        assert 'fore_near_upper' in tracks and 'fore_near_shin' in tracks
        assert tracks.index('wing_far') < tracks.index('torso') < tracks.index('wing_near')
        assert len(frame) < 64
    assert len({draw.part for frame in walk for draw in frame}) < sum(map(len, walk))
    assert any(draw.rotation for frame in walk for draw in frame if draw.track == 'fore_near_shin')


def test_all_frames_fit_canvas():
    for animation, count, _ in gargoyle.ROWS:
        for i in range(count):
            frame = gargoyle._render_frame(animation, i, count)
            x0, y0, x1, y1 = frame.getchannel('A').getbbox()
            assert min(x0, y0, frame.width - x1, frame.height - y1) > 0, (animation, i)
            if animation.startswith('death'):
                assert abs(y1 - gargoyle.GROUND) <= 5, (animation, i)


def test_quarter_view_depth_and_parts():
    rows = [('turnaround', 5, 51)]
    flipbook = build_rig_flipbook(gargoyle.TARGET_NAME, rows, gargoyle._render_frame,
                                 None, (210., 261.), gargoyle.FRAME_SIZE, (), paint=False)
    flipbook.pack()
    assert not flipbook.baked_clips
    _, frames = flipbook.clips['turnaround']
    tracks = [draw.track for draw in frames[3]]
    assert tracks.index('quarter_wing_far') < tracks.index('quarter_torso')
    assert tracks.index('quarter_fore_far_leg') < tracks.index('quarter_torso')
    assert tracks.index('quarter_torso') < tracks.index('quarter_fore_near_leg')
    assert tracks.index('quarter_torso') < tracks.index('quarter_wing_near')
    assert tracks.index('quarter_wing_near') < tracks.index('quarter_wing_root') < tracks.index('quarter_head')
    assert tracks.index('quarter_head') < tracks.index('quarter_eyes_and_nose') < tracks.index('quarter_jaw')
    for name in ('hind_far', 'fore_far', 'hind_near', 'fore_near'):
        assert f'quarter_{name}_leg' in tracks
        assert f'quarter_{name}_paw' in tracks


def test_claw_rake_anticipation_and_recovery():
    # Separate windup and the full-action attack share the same curve.
    count = next(n for name, n, _ in gargoyle.ROWS if name == 'windup')
    assert gargoyle.pose('windup', 0, count) == gargoyle.pose('attack_side', 0, 42)
    warning = [gargoyle.pose('windup', i, count) for i in range(count)]
    assert any(pose.ready == 1 and pose.strike == 0 and pose.load > 0 for pose in warning)
    assert 0 < warning[-1].strike < 1
    samples = [(i/42, gargoyle.pose('attack_side', i, 42)) for i in range(42)]
    contact = [pose for t, pose in samples if gargoyle.CONTACT <= t < gargoyle.B]
    assert contact and all(pose.plant > .95 for pose in contact)
    assert any(t > gargoyle.B and q.plant > .99 and q.recover > .5 for t,q in samples)
    assert any(t > gargoyle.B and q.gather > .5 for t,q in samples)
    assert samples[-1][1] == gargoyle.Pose()
    events = gargoyle.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert [event['t'] for event in events] == [gargoyle.CONTACT, gargoyle.B]


def test_claw_rake_rotates_reusable_parts():
    rows = [('windup', 5, 132), ('attack_side', 12, 140)]
    book = build_rig_flipbook(gargoyle.TARGET_NAME, rows, gargoyle._render_frame,
                             None, (210., 261.), gargoyle.FRAME_SIZE, (), paint=False)
    book.pack()
    assert not book.baked_clips
    _, attack = book.clips['attack_side']
    _, windup = book.clips['windup']
    def draw_for(frame, track):
        return next(d for d in frame if track in (d.track or '').split('+'))
    for frame in attack + windup:
        tracks = [d.track for d in frame]
        assert tracks.index('wing_far') < tracks.index('torso') < tracks.index('wing_near')
        assert abs(draw_for(frame, 'head').rotation - draw_for(frame, 'jaw').rotation) < 1e-6
    for track in ('torso', 'head', 'fore_near_upper', 'fore_near_shin', 'fore_near_paw'):
        draws = [draw_for(frame, track) for frame in attack+windup]
        assert len({round(d.rotation, 2) for d in draws}) > 2, track
    assert len({draw_for(frame, 'torso').part for frame in attack+windup}) == 1
