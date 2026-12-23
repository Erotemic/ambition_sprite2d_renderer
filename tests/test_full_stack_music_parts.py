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
    assert {'idle', 'groove', 'strum', 'riff', 'solo', 'outro', 'hurt', 'feedback',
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
    for clip in ('groove','strum','riff','outro','hurt','feedback','pick','slap'):
        for i in range(101):
            params = doc.sample(clip,i/100)
            x = art.CENTER_X + params['near_hand_x'] - art.BASS_HEEL[0]
            y = art.GROUND_Y + params['near_hand_y'] - art.BASS_HEEL[1]
            # The palm stays on the pickup side, not at the control knobs.
            assert x*ux+y*uy == pytest.approx(art.PICK_T,abs=1e-5)
            assert 25 < -x*uy+y*ux < 40
            assert abs(params['near_hand_pitch']) < 12
    # With no song, the picking hand is off the instrument, at its side.
    for i in range(101):
        params = doc.sample('idle',i/100)
        x = art.CENTER_X + params['near_hand_x'] - art.BASS_HEEL[0]
        y = art.GROUND_Y + params['near_hand_y'] - art.BASS_HEEL[1]
        assert abs(x*ux+y*uy - art.PICK_T) > 40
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


def test_fretting_contact_and_named_finger_tracks():
    """A held note's pad lands on the actual string/fret intersection."""
    from scripts.build_full_stack_rig import (
        FRETTING_PATTERNS, bass_fingerings, fret_note_channels,
    )

    doc = RigDocument.load(RIG_PATH)
    art = _art()
    parts = {p['name']: p for p in doc.parts}
    offset = (doc.frame['center_x']-art.CENTER_X,
              doc.frame['ground_y']-art.GROUND_Y)
    for finger,(t,l1,l2) in art.FRET_FINGERS.items():
        assert doc.bone(finger)['parent'] == 'far_hand'
        assert doc.bone(finger+'_tip')['parent'] == finger
        for name in (finger,finger+'_tip'):
            assert parts[name]['bone'] == name
            assert parts[name]['pivot'] == list(art.JOINTS[name])

    def fingertip(world,finger):
        t,l1,l2 = art.FRET_FINGERS[finger]
        end = art.fret_point(t,art.FRET_BASE_S-l1-l2)
        pivot = art.JOINTS[finger+'_tip']
        return world[finger+'_tip'].to_world((end[0]-pivot[0],end[1]-pivot[1]))

    def check_contact(world,string,fret,finger):
        expected = art.bass_fret_contact(string,fret)
        expected = tuple(v+d for v,d in zip(expected,offset))
        assert fingertip(world,finger) == pytest.approx(expected,abs=2e-4)

    # Test every reachable pitch and fingering, not just the demo notes.
    count = 0
    for midi in range(min(art.BASS_OPEN_MIDI),max(art.BASS_OPEN_MIDI)+art.BASS_FRET_COUNT+1):
        for string,fret,finger in bass_fingerings(midi):
            assert midi == art.BASS_OPEN_MIDI[string]+fret
            controls = fret_note_channels(string,fret,finger)
            world, _ = doc.solve('idle',.3,channel_overrides=controls)
            if fret:
                check_contact(world,string,fret,finger)
                count += 1
            else:
                assert controls == fret_note_channels(string,0,finger,pressure=0)
    assert count > 250
    with pytest.raises(ValueError,match='unreachable'):
        fret_note_channels(0,20,'fret_index')
    with pytest.raises(ValueError):
        fret_note_channels(4,5)
    with pytest.raises(ValueError):
        fret_note_channels(0,21)

    # Hold keys in the generated rig actually reach those notes; release
    # changes the selected joint without moving its wrist.
    for clip,notes in FRETTING_PATTERNS.items():
        for i,(string,fret,finger) in enumerate(notes):
            world,params = doc.solve(clip,(i+.5)/len(notes))
            check_contact(world,string,fret,finger)
            _,released = doc.solve(clip,(i+.15)/len(notes))
            if i == 0 and not doc.clips[clip]['loop'] or notes[i-1] != notes[i]:
                assert released[finger+'_tip'] != pytest.approx(params[finger+'_tip'])
            else:
                assert released[finger+'_tip'] == pytest.approx(params[finger+'_tip'])
            assert released['far_hand_x'] == pytest.approx(params['far_hand_x'])
            assert released['far_hand_y'] == pytest.approx(params['far_hand_y'])
