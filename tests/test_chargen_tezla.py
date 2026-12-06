"""Tezla's custom clothes and head use the shared character rig."""
from copy import deepcopy

from ambition_sprite2d_renderer.chargen import overlay
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views
from dataclasses import replace
import pytest
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load, publication_rows


def test_tezla_overlay_contract():
    spec, game = load(SPECS / 'science_nikobolt.chargen.yaml')
    assert spec.body.height_cm == 188
    assert game['character_id'] == 'npc_science_nikobolt'
    assert game['rows'] == 'full'
    assert {'idle', 'talk', 'walk', 'attack_side', 'item_hold'} <= set(publication_rows(game))
    art = overlay.load(spec.overlay)
    assert set(art.cells) == {v.key for v in VIEWS} | {'front~mirrored', 'front_3q~mirrored', 'side~mirrored'}
    for groups in art.cells.values():
        assert not {'near_hand', 'far_hand', 'near_hand_open', 'far_hand_open'} & {g.part for g in groups}
        assert not any(g.part.startswith(('face_eyes__', 'face_brows__', 'face_mouth__')) for g in groups)


@pytest.mark.parametrize("view", [VIEWS[0], VIEWS[1], VIEWS[2], VIEWS[3], VIEWS[4],
                                  replace(VIEWS[1], mirrored=True)],
                         ids=lambda view: view.key + ("_mirror" if view.mirrored else ""))
def test_tezla_overlay_parts_follow_existing_bones(view):
    spec, _ = load(SPECS / "science_nikobolt.chargen.yaml")
    plain = deepcopy(spec)
    plain.overlay = ''
    _, drawn = draw_views(spec, (view,))
    _, base = draw_views(plain, (view,))
    for dv, original in zip(drawn, base):
        parts = {p.name: p for p in dv.parts}
        reference = {p.name: p for p in original.parts}
        assert {k: v for k, v in dv.joints.items() if k in original.joints} == original.joints
        assert set(dv.joints) - set(original.joints) == {'near_coat', 'far_coat'}
        assert not any('__outer_drape' in name for name in parts)
        for side in ('near', 'far'):
            panel = parts[f'{side}_skirt__outer']
            assert panel.bone == f'{side}_coat' and panel.attachment[0] == 'torso'
            assert panel.z < parts['torso__outer'].z
        if dv.view.key in ('side', 'front_3q'):
            assert parts['far_skirt__outer'].z < parts['far_leg_u__legwear'].z
            assert parts['near_skirt__outer'].z > parts['near_leg_u__legwear'].z
        for side in ('near', 'far'):
            for name in (side + '_hand', side + '_hand_open'):
                assert parts[name].els == reference[name].els
                assert parts[name].bone == reference[name].bone
            for name in (side + '_arm_l__outer', side + '_foot__footwear'):
                assert parts[name + '__overlay'].bone == parts[name].bone
                assert parts[name + '__overlay'].z >= parts[name].z
        if dv.view.key in ('front', 'front_3q', 'side'):
            for name in ('face_eyes__neutral', 'face_eyes__happy', 'face_mouth__neutral__rest', 'face_mouth__neutral__a'):
                assert name in parts
                assert parts[name].bone == 'head'
                assert parts[name].els == reference[name].els


def test_coat_panels_are_waist_hung_in_all_overlay_cells():
    spec, _ = load(SPECS / 'science_nikobolt.chargen.yaml')
    for key, groups in overlay.load(spec.overlay).cells.items():
        for side in ('near', 'far'):
            panel = next(g for g in groups if g.part == f'{side}_skirt__outer')
            assert panel.bone == f'{side}_coat' and panel.parent == 'torso'
            assert panel.anchor == 'waist' and panel.els
            drape = next(g for g in groups if g.part == f'{side}_leg_u__outer_drape')
            assert drape.mode == 'replace' and not drape.els
            if key.split('~')[0] in ('side', 'front_3q') and side == 'far':
                assert panel.z == 5.4
            else:
                assert 31.9 < panel.z < 33.0


def test_coat_uses_shared_secondary_motion_and_ignores_leg_targets(tmp_path):
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, sample_channel_spec
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.motion import library_clips
    from ambition_sprite2d_renderer.chargen.rig import view_document

    spec, _ = load(SPECS / 'science_nikobolt.chargen.yaml')
    view = VIEW_BY_KEY['side']
    fig, (dv,) = draw_views(spec, [view])
    doc = view_document(spec, fig, dv, tmp_path / 'probe.svg', tmp_path)
    doc['clips'] = library_clips(fig, view, doc, names=['idle', 'walk', 'run', 'crouch', 'jump', 'land'])
    rig = RigDocument(doc)
    for name, clip in doc['clips'].items():
        for side in ('near', 'far'):
            bone = f'{side}_coat'
            track = clip['channels'][bone]
            assert max(abs(sample_channel_spec(track, t/16, clip['loop'])) for t in range(17)) <= 20.0
        for t in (0, .125, .25, .5, .75, 1):
            a, channels = rig.solve(name, t)
            b, _ = rig.solve(name, t, channel_overrides={
                'near_foot_x': channels['near_foot_x'] + 15,
                'far_foot_x': channels['far_foot_x'] - 15,
                'near_foot_lift': channels['near_foot_lift'] + 12,
                'far_foot_lift': channels['far_foot_lift'] + 5,
            })
            assert a['near_coat'] == b['near_coat']
            assert a['far_coat'] == b['far_coat']
            assert a['near_leg_l'] != b['near_leg_l']
    # The two coat tracks are articulated, not a static replacement image.
    run = doc['clips']['run']
    assert 'keys' in run['channels']['near_coat']


@pytest.mark.parametrize('key', ['front', 'back'])
def test_axial_idle_preserves_drawn_leg_stance(key, tmp_path):
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.motion import library_clips
    from ambition_sprite2d_renderer.chargen.rig import view_document

    spec, _ = load(SPECS / 'science_nikobolt.chargen.yaml')
    view = VIEW_BY_KEY[key]
    fig, (dv,) = draw_views(spec, [view])
    doc = view_document(spec, fig, dv, tmp_path / 'probe.svg', tmp_path)
    doc['clips'] = library_clips(fig, view, doc, names=['idle', 'walk'])
    rig = RigDocument(doc)
    rest, _ = rig.solve('', 0, sampled_channels={})
    for t in (0, .125, .25, .375, .5, .625, .75, .875, 1):
        world, _ = rig.solve('idle', t)
        for side in ('near', 'far'):
            for suffix in ('leg_u', 'leg_l', 'leg_foot'):
                bone = f'{side}_{suffix}'
                assert world[bone].origin == pytest.approx(rest[bone].origin)
                assert world[bone].angle == pytest.approx(rest[bone].angle)
    # Do not freeze real walking motion.
    a, _ = rig.solve('walk', .125)
    b, _ = rig.solve('walk', .625)
    assert a['near_leg_l'] != b['near_leg_l']


def test_inventor_profile_is_opt_in_and_keeps_action_library():
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.chargen.motion import build_library
    from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, validate
    from ambition_sprite2d_renderer.chargen.sheets import row_demand

    spec, game = load(SPECS / 'science_nikobolt.chargen.yaml')
    standard = replace(spec, motion_profile='standard')
    assert 'motion_profile' not in standard.to_dict()
    assert CharacterSpec.from_dict(spec.to_dict()).motion_profile == 'inventor'
    assert not validate(spec)
    base = build_library(build(standard))
    inventor = build_library(build(spec))
    gestures = {'think', 'adjust_cuffs', 'inspect_palm', 'contemplative_idle', 'explain_excited'}
    for key, clip in base.items():
        if key not in gestures | {'idle', 'idle_side', 'idle_back', 'talk'} and not key.startswith('talk_'):
            assert inventor[key] == clip, key
    assert gestures <= set(inventor)
    assert set(inventor) - set(base) <= gestures
    assert gestures <= set(publication_rows(game))
    demand = row_demand(publication_rows(game), inventor, [v.key for v in VIEWS])
    assert gestures <= demand['front_3q']


def test_inventor_social_hand_and_spark_tracks(tmp_path):
    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.motion import library_clips
    from ambition_sprite2d_renderer.chargen.rig import view_document

    spec, _ = load(SPECS / 'science_nikobolt.chargen.yaml')
    view = VIEW_BY_KEY['front_3q']
    fig, (dv,) = draw_views(spec, [view])
    doc = view_document(spec, fig, dv, tmp_path / 'probe.svg', tmp_path)
    rows = ['idle', 'talk', 'think', 'adjust_cuffs', 'inspect_palm',
            'contemplative_idle', 'explain_excited', 'item_hold']
    doc['clips'] = library_clips(fig, view, doc, names=rows)
    rig = RigDocument(doc)
    spark = next(p for p in dv.parts if p.name == 'inventor_spark')
    assert spark.bone == 'near_grip' and spark.opacity_default == 0
    for name in rows:
        peak = 0.0
        for i in range(65):
            world, channels = rig.solve(name, i / 64)
            for side in ('near', 'far'):
                visibility = [channels.get(f'{side}_{shape}_vis', float(shape == 'hand'))
                              for shape in ('hand', 'hand_open', 'hand_relaxed')]
                assert sum(visibility) == pytest.approx(1.0), (name, i, side)
                assert all(v in (0.0, 1.0) for v in visibility)
                if name == 'idle':
                    assert visibility == [0.0, 0.0, 1.0]
                    u, l = (world[f'{side}_arm_{suffix}'] for suffix in ('u', 'l'))
                    assert abs((u.angle - l.angle + 180) % 360 - 180) < 15
            peak = max(peak, channels.get('inventor_spark_vis', 0.0))
            if channels.get('inventor_spark_vis', 0.0) > 0.2:
                assert name == 'inspect_palm'
                assert channels['near_hand_open_vis'] == 1.0
        assert (peak > 0.8) == (name == 'inspect_palm')
