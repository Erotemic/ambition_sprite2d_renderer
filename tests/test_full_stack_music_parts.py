"""Music hardware must remain independent of the performance pose."""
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
    for name in (*art.SPEAKERS, *art.METERS, *art.VALVES):
        assert parts[name + '_glow']['opacity_channel'] == name + '_light'
    assert parts['antenna_glow']['opacity_channel'] == 'antenna_light'
    assert {'windmill', 'rock_salute'} <= set(doc.clips)
    assert len(doc.data['ik_chains']) == 2
    base_world, base = doc.solve('idle', 0)
    for clip in doc.clips:
        for t in (0, .125, .25, .375, .5, .625, .75, .875, 1):
            world, params = doc.solve(clip, t)
            for bone in ('body', 'torso', 'head', 'guitar', 'far_leg', 'near_leg'):
                assert world[bone].origin == pytest.approx(base_world[bone].origin)
                assert world[bone].angle == pytest.approx(base_world[bone].angle)
            for name in art.SPEAKERS:
                assert .94 - 1e-9 <= params[f'bone.{name}.scale_y'] <= 1.06 + 1e-9
            for name in (*art.SPEAKERS, *art.METERS, *art.VALVES):
                assert 0 < params[name + '_light'] <= 1
    world, params = doc.solve('idle', .2, channel_overrides={
        'bone.speaker_ul.scale_y': 1.06, 'vu_left': 10, 'tube_right_light': .9})
    assert params['bone.speaker_ul.scale_y'] == 1.06
    assert params['tube_right_light'] == .9
    assert world['vu_left'].angle == pytest.approx(10)
    assert world['torso'].origin == pytest.approx(base_world['torso'].origin)
