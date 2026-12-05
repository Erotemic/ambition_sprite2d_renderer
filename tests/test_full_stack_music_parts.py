"""Check Full Stack's named music tracks and fixed encounter geometry."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.targets.characters.full_stack_giant import RIG_PATH, _art


def test_full_stack_music_parts():
    doc = RigDocument.load(RIG_PATH)
    art = _art()
    parts = {p['name']: p for p in doc.parts}
    for name in (*art.SPEAKERS, *art.METERS, 'volume_knob'):
        assert parts[name]['bone'] == name
        assert parts[name]['pivot'] == list(art.JOINTS[name])
    for name in art.SPEAKERS:
        assert name + '_glow' not in parts
    for name in (*art.METERS, *art.VALVES):
        assert parts[name + '_glow']['opacity_channel'] == name + '_light'
    for name in art.ROBOT_EYES:
        assert parts[name + '_light']['bone'] == name
        assert parts[name + '_light']['opacity_channel'] == name + '_light'
    assert parts['antenna_glow']['opacity_channel'] == 'antenna_light'
    for name in art.PICK_FINGER_BASES:
        assert parts[name]['bone'] == name
        assert doc.bone(name)['parent'] == 'near_hand'
    assert {'idle', 'strum', 'riff', 'solo', 'outro', 'hurt', 'feedback',
            'windmill', 'rock_salute', 'slap', 'pick'} <= set(doc.clips)
    assert len(doc.data['ik_chains']) == 2
    base_world, _ = doc.solve('idle', 0)
    for clip in doc.clips:
        for i in range(101):
            t = i/100
            world, params = doc.solve(clip, t)
            for bone in ('body', 'torso', 'head', 'guitar', 'far_leg', 'near_leg'):
                assert world[bone].origin == pytest.approx(base_world[bone].origin)
                assert world[bone].angle == pytest.approx(base_world[bone].angle)
            for name in art.SPEAKERS:
                assert .94 - 1e-9 <= params[f'bone.{name}.scale_y'] <= 1.06 + 1e-9
                assert name + '_light' not in params
            for name in (*art.METERS, *art.VALVES, *art.ROBOT_EYES):
                assert 0 <= params[name + '_light'] <= 1
            # One visible hand variant at each sample.
            assert sum(params[key] for key in ('pick_grip_vis', 'slap_vis', 'rock_horns_vis')) == 1
            assert params['volume_knob'] == 0
            for side in ('near', 'far'):
                x, y = world[side+'_hand'].origin
                assert x == pytest.approx(doc.frame['center_x'] + params[side+'_hand_x'], abs=1e-4)
                assert y == pytest.approx(doc.frame['ground_y'] + params[side+'_hand_y'], abs=1e-4)
    world, params = doc.solve('idle', .2, channel_overrides={
        'bone.speaker_ul.scale_y': 1.06, 'vu_left': 10, 'tube_right_light': .9,
        'eye_left_light': 1., 'eye_right_light': .15, 'pick_index': 15.})
    assert params['bone.speaker_ul.scale_y'] == 1.06
    assert params['tube_right_light'] == .9
    assert params['eye_left_light'] == 1.
    assert params['eye_right_light'] == .15
    assert world['pick_index'].angle-world['near_hand'].angle == pytest.approx(15)
    assert world['vu_left'].angle == pytest.approx(10)
    assert world['torso'].origin == pytest.approx(base_world['torso'].origin)


def test_playing_contacts_and_rare_windmill():
    doc = RigDocument.load(RIG_PATH)
    art = _art()
    dx, dy = art.BASS_NECK_DIRECTION
    length = math.hypot(dx,dy)
    ux,uy = dx/length,dy/length
    for clip in ('idle','strum','riff','outro','hurt','feedback','pick','slap'):
        for i in range(101):
            params = doc.sample(clip,i/100)
            x = art.CENTER_X + params['near_hand_x'] - art.BASS_HEEL[0]
            y = art.GROUND_Y + params['near_hand_y'] - art.BASS_HEEL[1]
            # The palm stays on the pickup side, not at the control knobs.
            assert x*ux+y*uy == pytest.approx(art.PICK_T,abs=1e-5)
            assert 25 < -x*uy+y*ux < 40
            assert abs(params['near_hand_pitch']) < 12
    solo = doc.clips['solo']
    assert solo['frames']*solo['duration_ms'] >= 5000
    normal = 0
    for i in range(100):
        params = doc.sample('solo',i/100)
        x = art.CENTER_X + params['near_hand_x']
        y = art.GROUND_Y + params['near_hand_y']
        if math.hypot(x-art.PICK_WRIST[0],y-art.PICK_WRIST[1]) < 3:
            normal += 1
    assert normal >= 78
