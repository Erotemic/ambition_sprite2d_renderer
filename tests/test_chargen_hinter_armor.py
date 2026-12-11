"""Wardrobe transitions use the actual articulated body and authored clock."""
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, part_channel_opacity
from ambition_sprite2d_renderer.experiments.hinter_chargen import __main__ as hinter


@pytest.fixture(scope='module')
def forms(tmp_path_factory):
    clips = ('idle', 'transform', 'detransform', 'manifold_shrinkwrap', 'block', 'hint')
    return tuple(hinter.write(tmp_path_factory.mktemp('armor' if armored else 'plain'),
                              clips=clips+(hinter.COMBAT_CLIPS if armored else ()), armored=armored)
                 for armored in (False, True))


@pytest.mark.parametrize('view', [v.key for v in hinter.VIEWS])
def test_armor_lock_and_handoff(forms, view):
    plain, armor = (RigDocument.load(form.rigs[view]) for form in forms)
    for doc, steady in ((plain, 0.), (armor, 1.)):
        for clip in ('transform', 'detransform', 'idle', 'manifold_shrinkwrap', 'block', 'hint'):
            for t in (0., .14, .23, .32, .41, .43999, .44, .50, .55999, .56, .57, .74, 1.):
                _, params = doc.solve(clip, t)
                expected = (float(t >= hinter.LOCK) if clip == 'transform' else
                            float(t < hinter.RELEASE) if clip == 'detransform' else steady)
                assert params['armor_vis'] == expected
                assert params['plain_armor_vis'] == 1. - expected
                hud=next(p for p in doc.parts if p['name']=='armor__hud')
                assert hud['bone']=='head'
                assert part_channel_opacity(hud,params)==expected
                for side in ('near', 'far'):
                    hands = [p for p in doc.parts if p['name'].removeprefix('armor__') in
                             (f'{side}_hand', f'{side}_hand_open', f'{side}_hand_relaxed', f'{side}_hand_point')]
                    assert len(hands) == 8
                    assert sum(part_channel_opacity(p, params) for p in hands) == 1.
                    assert all(p['bone'] == f'{side}_arm_hand' for p in hands)
                    assert sum(part_channel_opacity(p, params) for p in hands
                               if p['name'].startswith('armor__')) == expected
                assert sum(params.get(f'ability_manifold_{i}_vis', 0.) for i in
                           (*range(5), 'lock')) <= 1.
        for p in doc.parts:
            if p['name'].startswith('manifold_') and '__' in p['name']:
                assert p['bone'].endswith('_arm_hand')
    assert_same_pose(plain,'transform',1.,armor,'idle',0.)
    assert_same_pose(armor,'idle',0.,armor,'detransform',0.)
    assert_same_pose(armor,'detransform',1.,plain,'idle',0.)
    assert_same_pose(plain,'idle',0.,plain,'transform',0.)


def assert_same_pose(a, a_clip, a_phase, b, b_clip, b_phase):
    end, pa = a.solve(a_clip,a_phase)
    start, pb = b.solve(b_clip,b_phase)
    for key in pa.keys() | pb.keys():
        if key.startswith(('bone.','depth_group.')):
            default=1. if key.endswith(('.scale_x','.scale_y')) else 0.
            assert pa.get(key,default)==pytest.approx(pb.get(key,default),abs=1e-5)
    assert end.keys() == start.keys()
    for key in end:
        assert end[key].origin == pytest.approx(start[key].origin, abs=1e-5)
        assert (end[key].angle - start[key].angle + 180) % 360 - 180 == pytest.approx(0., abs=1e-5)


@pytest.mark.parametrize('view', [v.key for v in hinter.VIEWS])
def test_armored_combat_and_charge_handoffs(forms,view):
    import math
    plain,armor = (RigDocument.load(form.rigs[view]) for form in forms)
    assert not set(hinter.COMBAT_CLIPS).intersection(plain.clips)
    for name in hinter.COMBAT_CLIPS+('block',):
        for i in range(41):
            world,params=armor.solve(name,i/40)
            assert params['armor_vis']==1. and params['plain_armor_vis']==0.
            assert all(math.isfinite(v) for b in world.values() for v in (*b.origin,b.angle))
            for side in ('near','far'):
                hands=[p for p in armor.parts if p['name'].removeprefix('armor__') in
                       (f'{side}_hand',f'{side}_hand_open',f'{side}_hand_relaxed',f'{side}_hand_point')]
                assert sum(part_channel_opacity(p,params) for p in hands)==1.
                assert sum(part_channel_opacity(p,params) for p in hands if p['name'].startswith('armor__'))==1.
            assert sum(params.get(f'ability_block_spark_{size}_vis',0.) for size in ('big','small'))<=1.
        if name not in ('shield_hold','shield_hit') and not name.startswith('smash_charge'):
            assert_same_pose(armor,name,1.,armor,'idle',0.)
    for direction in ('forward','up','down'):
        assert_same_pose(armor,'smash_charge_'+direction,0.,armor,'smash_'+direction,0.)
    assert_same_pose(armor,'shield_hold',0.,armor,'shield_hit',0.)
    assert_same_pose(armor,'shield_hit',1.,armor,'shield_hold',0.)
    for name in ('block','shield_hit'):
        assert any(armor.solve(name,i/40)[1].get('ability_block_spark_big_vis',0.)==1. for i in range(41))
        assert any(armor.solve(name,i/40)[1].get('ability_block_spark_small_vis',0.)==1. for i in range(41))
    for p in armor.parts:
        if p['name'].startswith('block_spark_'):
            assert p['bone']=='near_grip'


def test_reversible_switch_contract():
    from ambition_sprite2d_renderer.chargen.surface_armor import ArmorSwitch, bind_armor_switches
    switch=ArmorSwitch(.56,False)
    assert switch.reversed()==ArmorSwitch(.44,True)
    assert switch.reversed().reversed()==switch
    for phase in (0.,1.,float('nan'),float('inf')):
        with pytest.raises(ValueError):ArmorSwitch(phase,False)
    with pytest.raises(TypeError):ArmorSwitch(.5,1)
    with pytest.raises(ValueError,match='cannot loop'):
        bind_armor_switches({'parts':[]},{'bad':{'loop':True}},transitions={'bad':switch})


def test_armor_combat_is_explicitly_opt_in(tmp_path):
    with pytest.raises(ValueError,match='armored=True'):
        hinter.write(tmp_path,clips=('jab',))


def test_editor_wardrobe_defaults_match_rigs(forms):
    for form in forms:
        nodes = {n.get('id'): n for n in ET.parse(form.svg_path).iter() if n.get('id')}
        for view, path in form.rigs.items():
            for p in RigDocument.load(path).parts:
                channel = p.get('opacity_channel') or ''
                if not channel.startswith(('plain_', 'armor_')):
                    continue
                node = nodes[view + '-' + p['name']]
                assert node.get('data-rig-opacity') == channel
                assert float(node.get('data-rig-opacity-default')) == p['opacity_default']
                assert (node.get('style') == 'display:none') == (p['opacity_default'] == 0.)
