"""Shared pose transforms preserve contact and the rigid weapon grip."""
from pathlib import Path
from math import dist

import pytest

from ambition_sprite2d_renderer.authoring.rig import add, vec
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_look as look
from ambition_sprite2d_renderer.targets.characters import _goblin_moves as moves
from ambition_sprite2d_renderer.targets.characters.goblin_side import (
    GoblinEnemyGenerator, GoblinPose, SideGoblinGenerator, _rot,
)

CONFIG = Path(__file__).resolve().parents[1] / 'ambition_sprite2d_renderer/configs'


def test_spine_rotates_about_pelvis_and_heel_keeps_toe_contact():
    gen = SideGoblinGenerator()
    spec = gen.sample_spec(CharacterJob.load(CONFIG/'goblin.yaml'))
    p = GoblinPose.from_moves(moves.S())
    a = gen._layout(spec, p, 1.)
    q = GoblinPose.from_moves(moves.S(spine=20, fheel=30))
    b = gen._layout(spec, q, 1.)
    assert a['pelvis'] == pytest.approx(b['pelvis'])
    for side in ('near', 'far'):
        assert a[f'{side}_leg'][0] == pytest.approx(b[f'{side}_leg'][0])
        pivot = a['pelvis']
        original = a[f'{side}_arm'][0]
        relative = (original[0]-pivot[0], original[1]-pivot[1])
        assert b[f'{side}_arm'][0] == pytest.approx(add(pivot, _rot(relative, 20)))
    k = 1+.3*(look.LOOKS[spec.look]['limb']-1)
    toe = (16.8*k*a['Sk'], 3.6*a['Sk'])
    assert add(a['far_leg'][2],toe) == pytest.approx(add(b['far_leg'][2],_rot(toe,30)))
    assert b['far_leg'][2][1] < a['far_leg'][2][1]
    assert a['near_leg'][2] == pytest.approx(b['near_leg'][2])


@pytest.mark.parametrize(("weapon", "config", "clip"), [
    ("hammer", "review/goblin_brute_hammer.yaml", "attack_side"),
    ("hammer", "review/goblin_brute_hammer.yaml", "shoulder_check"),
    ("spear", "goblin_forest_spear.yaml", "attack_side"),
    ("spear", "goblin_forest_spear.yaml", "spear_butt"),
])
def test_full_weapon_grip_keeps_bone_lengths_and_handle_contact(weapon, config, clip):
    gen = GoblinEnemyGenerator(heavy=weapon == "hammer", spear=weapon == "spear")
    spec = gen.sample_spec(CharacterJob.load(CONFIG / config))
    n = gen.animations()[clip]['frames']
    checked = 0
    for i in range(n):
        p = gen.pose_for_animation(clip, i, n)
        if p.grip < .999:
            continue
        lay = gen._layout(spec,p,1.)
        scale = lay['Sk']
        for side in ('near','far'):
            shoulder,elbow,hand = lay[side+'_arm']
            assert dist(shoulder,elbow) == pytest.approx(spec.arm_upper*scale)
            assert dist(elbow,hand) == pytest.approx(spec.arm_lower*scale)
        separation = scale * (-gen.LEAD_HAND_SPACING if weapon in gen.SUPPORT_HAND_LEADS else gen.WEAPON_HAND_SPACING[weapon])
        assert lay['far_arm'][2] == pytest.approx(add(lay['near_arm'][2], vec(-separation, lay['wa'])))
        checked += 1
    assert checked > 0


def test_joint_interpolation_does_not_wrap_elbow_or_wrist():
    # Both keys describe almost the same arm. Different representations
    # of an angle must not make the forearm swing through the chest.
    a = moves.S(nu=150, nl=-150, wa=-140)
    b = moves.S(nu=160, nl=200, wa=210)
    mid = moves.lerp_pose(a, b, .5)
    assert moves._local_angle(mid['nl']-mid['nu']) == pytest.approx(50)
    assert moves._local_angle(mid['wa']-mid['nl']) == pytest.approx(10)
    # The shoulder arc can still deliberately sweep more than 180 degrees.
    a = moves.S(nu=-150, nl=-155, wa=-170)
    b = moves.S(nu=90, nl=85, wa=70)
    mid = moves.lerp_pose(a,b,.5)
    assert mid['nu'] == pytest.approx(-30)
    assert mid['nl'] == pytest.approx(-35)


def test_hammer_grip_elbow_branches_stay_consistent():
    gen = GoblinEnemyGenerator(True)
    spec = gen.sample_spec(CharacterJob.load(CONFIG/'review/goblin_brute_hammer.yaml'))
    # The entire action uses one rigid grip. A bend never flips sides.
    for i in range(141):
        p = gen.pose_at('attack_side',i/140)
        assert p.grip == pytest.approx(1.)
        lay = gen._layout(spec,p,1.)
        for side, sign in [('near',1),('far',-1)]:
            s,e,h = lay[side+'_arm']
            cross=(h[0]-s[0])*(e[1]-s[1])-(h[1]-s[1])*(e[0]-s[0])
            assert sign*cross >= -1e-7
        assert lay['far_arm'][2] == pytest.approx(add(lay['near_arm'][2],vec(11.*lay['Sk'],lay['wa'])))


def test_arm_depth_layers(monkeypatch):
    from PIL import Image
    from ambition_sprite2d_renderer.authoring import shape_rig
    draws=[]
    monkeypatch.setattr(shape_rig,'place',lambda img,part,at,deg,name:draws.append(name))
    for gen,cfg,anim in [(GoblinEnemyGenerator(True),'review/goblin_brute_hammer.yaml','attack_side'),
                         (SideGoblinGenerator(),'goblin.yaml','jab_2')]:
        spec=gen.sample_spec(CharacterJob.load(CONFIG/cfg))
        painter=look.Painter(spec.look)
        n=gen.animations()[anim]['frames']
        for i in range(n):
            p=gen.pose_for_animation(anim,i,n)
            lay=gen._layout(spec,p,1.)
            draws.clear()
            gen._draw_goblin(Image.new('RGBA',(176,176)),spec,painter,p,lay)
            assert len(draws)==len(set(draws))
            assert draws.index('far_arm_upper') < draws.index('torso') < draws.index('near_arm_upper')
            # The chest hides the far arm of a two-hand grip. A free far
            # forearm can cross the front of the chest.
            if p.grip <= .99 and p.fz>=.5:
                assert draws.index('torso') < draws.index('far_arm_lower') < draws.index('near_arm_upper')
            else:
                assert draws.index('far_arm_lower') < draws.index('torso')
            if p.grip>.99:
                assert draws.index('weapon') < draws.index('far_hand') < draws.index('near_hand')
