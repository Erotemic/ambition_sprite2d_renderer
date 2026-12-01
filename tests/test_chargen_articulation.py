"""Shared authoring contracts: optional expressions and articulated overlays."""
import json

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, sample_channel_spec
from ambition_sprite2d_renderer.authoring.secondary_motion import lagged_rotation_track
from ambition_sprite2d_renderer.chargen import face, overlay
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate


def test_expression_profiles_are_sparse_and_do_not_mutate_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr(face, 'EXPRESSION_PROFILES', tmp_path)
    (tmp_path / 'probe.json').write_text(json.dumps({'happy': {'smile': 0.4, 'gaze': [0.2, -0.3]}}))
    default = face.expression_palette()
    profile = face.expression_palette('probe')
    assert profile['happy'].smile == 0.4
    assert profile['happy'].gaze == (0.2, -0.3)
    assert profile['neutral'] == default['neutral']
    assert face.expression_palette()['happy'].smile == 1.0
    spec = generate('average_male', 1)
    assert 'expression_profile' not in spec.to_dict()['face']
    spec.face.expression_profile = 'probe'
    assert spec.to_dict()['face']['expression_profile'] == 'probe'
    (tmp_path / 'bad.json').write_text('{"happy":{"lid":9}}')
    with pytest.raises(ValueError, match='lid'):
        face.expression_palette('bad')


def test_secondary_track_is_bounded_periodic_and_uses_source_frame_count():
    clip = {'loop': True, 'frames': 12, 'duration_ms': 60,
            'channels': {'head': {'keys': [[0, 0], [.25, 25], [.5, 0], [.75, -25]]}}}
    track = lagged_rotation_track(clip, {'head': 1}, limit=12)
    assert track == lagged_rotation_track(clip, {'head': 1}, limit=12)
    assert len(track['keys']) == clip['frames']
    values = [key[1] for key in track['keys']]
    assert min(values) < -1 and max(values) > 1
    assert max(map(abs, values)) <= 12
    assert sample_channel_spec(track, 0, True) == pytest.approx(sample_channel_spec(track, 1, True))
    assert lagged_rotation_track(clip, {'missing': 1}) == {'const': 0}
    shot = dict(clip, loop=False)
    recovery = lagged_rotation_track(shot, {'head': 1}, settle_end=True)
    assert len(recovery['keys']) == clip['frames']
    assert recovery['keys'][0][1] == recovery['keys'][-1][1] == 0


def test_overlay_attachment_uses_parent_frame_and_independent_z(tmp_path, monkeypatch):
    monkeypatch.setattr(overlay, 'OVERLAYS', tmp_path)
    spec = generate('average_male', 3, {'hair': {'style': 'short'}})
    spec.overlay = 'probe'
    (tmp_path / 'probe.overlay.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" data-overlay-ref="head:26">
      <g data-view="front"><g data-overlay-part="hair" data-overlay-mode="over"
      data-overlay-anchor="neck" data-overlay-scale="head head" data-overlay-bone="hair_tie"
      data-overlay-pivot="0 -50" data-overlay-z="60"><path d="M-5,-50 L5,-50 L0,-75 Z" fill="#aa3333"/>
      </g></g></svg>''')
    fig, views = draw_views(spec, [VIEW_BY_KEY['front']])
    dv = views[0]
    part = next(p for p in dv.parts if p.name == 'hair__overlay')
    assert part.bone == 'hair_tie' and part.z == 60
    doc = view_document(spec, fig, dv, tmp_path/'probe.svg', tmp_path)
    bone = next(b for b in doc['bones'] if b['name'] == 'hair_tie')
    assert bone['parent'] == 'head'
    rd = RigDocument(dict(doc, clips={}))
    base, _ = rd.solve('', 0, sampled_channels={})
    swing, _ = rd.solve('', 0, sampled_channels={'hair_tie': 20})
    assert swing['head'] == base['head']
    assert swing['hair_tie'].origin == base['hair_tie'].origin
    assert swing['hair_tie'].angle == pytest.approx(base['hair_tie'].angle + 20)


def test_secondary_rest_compensation_without_limb_driver():
    clip = {'loop': True, 'frames': 8, 'duration_ms': 75,
            'channels': {'torso': {'const': 16}, 'near_leg_u': {'const': -45}}}
    track = lagged_rotation_track(clip, {}, rest_drivers={'torso': -.65})
    assert -16 < track['const'] < 0
    clip['channels']['near_leg_u']['const'] = 45
    assert lagged_rotation_track(clip, {}, rest_drivers={'torso': -.65}) == track


def test_fia_coat_attachments_are_shared_and_independent_of_legs(tmp_path):
    from ambition_sprite2d_renderer.targets.characters.fia import load_spec, fia_clips, using_art

    view = VIEW_BY_KEY['side']
    docs = []
    for look in ('fia', 'fia_touched', 'fia_void'):
        spec = load_spec(look)
        with using_art(look):
            fig, views = draw_views(spec, [view])
        doc = view_document(spec, fig, views[0], tmp_path/'probe.svg', tmp_path)
        docs.append(doc)
        bones = {b['name']: b for b in doc['bones']}
        for side in ('near', 'far'):
            root = f'{side}_coat'
            hem = f'{root}_hem'
            assert bones[root]['parent'] == 'torso'
            assert bones[hem]['parent'] == root
            # The hem is painted first, but its parent must solve first.
            assert list(bones).index(root) < list(bones).index(hem)
        assert not any('__outer_drape' in p['name'] for p in doc['parts'])
        doc['clips'] = fia_clips(fig, view, doc, names=['walk', 'run', 'land'])
        rig = RigDocument(doc)
        for clip in doc['clips']:
            for t in (0, .25, .5, .75, 1):
                a, _ = rig.solve(clip, t)
                b, _ = rig.solve(clip, t, channel_overrides={'near_leg_u': 45, 'far_leg_u': -45})
                for n in ('near_coat', 'far_coat', 'near_coat_hem', 'far_coat_hem'):
                    assert a[n] == b[n]
    assert docs[0]['bones'] == docs[1]['bones'] == docs[2]['bones']
