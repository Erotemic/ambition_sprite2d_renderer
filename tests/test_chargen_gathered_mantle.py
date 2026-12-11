"""Continuous shoulder cloth and sleeve joins, opt-in to the crew style."""
import math
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen import extras, mantle, rig
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve_chargen


def test_rounded_mantle_drapes_over_the_shoulder_before_falling():
    p = dict(neck_y=0., hem_y=20., collar_x=8., collar_z=6.,
             shoulder_x=18., shoulder_z=12., back_drop=4., front_opening=3.)
    for a in (0., math.pi/4, math.pi/2, 3*math.pi/4, math.pi):
        pts = [mantle.drape_point(a,i/100,**p,rounded=True) for i in range(101)]
        assert all(b[1] >= a[1] for a,b in zip(pts,pts[1:]))
        assert all(math.isfinite(x) for pt in pts for x in pt)
        for i in (0,25,50,75,100):
            x,y,z = mantle.drape_point(-a,i/100,**p,rounded=True)
            assert (x,y,z) == pytest.approx((-pts[i][0],pts[i][1],pts[i][2]))
    new = mantle.drape_point(math.pi/2,.25,**p,rounded=True)
    old = mantle.drape_point(math.pi/2,.25,**p)
    assert new[0] > old[0] and new[1] < old[1]
    assert mantle.drape_point(0.,1.,**p,rounded=True)[1] < mantle.drape_point(math.pi/2,1.,**p,rounded=True)[1]


def test_fold_crests_converge_without_crossing():
    for i in range(361):
        a=math.radians(i)
        levels=[mantle.gathered_fold(a,x) for x in (.2,.4,.6,.8)]
        assert all(0<x<1 for x in levels)
        assert all(a<b for a,b in zip(levels,levels[1:]))
    front=mantle.gathered_fold(0,.8)-mantle.gathered_fold(0,.2)
    shoulder=mantle.gathered_fold(math.pi/2,.8)-mantle.gathered_fold(math.pi/2,.2)
    assert front<.1*shoulder


@pytest.mark.parametrize('view',VIEWS,ids=lambda v:v.key)
def test_main_cloth_owns_binding_and_elbows_do_not_reintroduce_skin_cap(view):
    spec=eve_chargen.character_spec('down')
    with extras.using(eve_chargen.garment_parts):
        fig,drawn=rig.draw_views(spec,[view])
    parts={p.name:p for p in drawn[0].parts}
    main=parts['mantle_body']
    style=mantle.Mantle(cut='gathered')
    assert any(e.fill==style.trim for e in main.els)
    # Exactly one closed outlined shape owns the outer boundary.
    outlines=[e for e in main.els if e.width>0]
    assert len(outlines)==1
    for p in parts.values():
        if p.name.endswith('_mantle_flap'):
            assert p.z < main.z
            assert not any(e.fill==style.trim or e.fill==style.lining for e in p.els)
            assert p.attachment is not None
    # Both the covered skin and cloth use fill-only joint hubs; the first
    # element must not be an outlined disk (the source of the dark ring).
    for side in ('near','far'):
        for suffix in ('','__top'):
            p=parts[side+'_arm_l'+suffix]
            assert p.els[0].width == 0
            assert p.els[0].fill != 'none'
        back=parts[side+'_arm_l__top_joint_backing']
        assert back.backing_for==side+'_arm_l__top'
        assert back.z < min(parts[side+'_arm_u__top'].z,parts[side+'_arm_l__top'].z)
        assert back.bone==side+'_arm_l'
        assert back.els[0].width>0
    # The standard/soft options retain their old treatment for the skin.
    old=replace(spec,outfit=replace(spec.outfit,sleeve_joint_ink='soft'))
    with extras.using(eve_chargen.garment_parts):
        _,previous=rig.draw_views(old,[view])
    before={p.name:p for p in previous[0].parts}
    for side in ('near','far'):
        assert before[side+'_arm_l'].els[0].width > 0
        assert before[side+'_arm_l__top'].els[0].width == 0
        assert side+'_arm_l__top_joint_backing' not in before
    assert CharacterSpec.from_json(spec.to_json()).outfit.sleeve_joint_ink=='continuous'


def test_mantle_default_and_validation():
    assert mantle.Mantle().cut == 'classic'
    assert CharacterSpec().outfit.sleeve_joint_ink=='standard'
    with pytest.raises(ValueError):
        mantle.Mantle(cut='unknown')


def test_every_eve_authoring_entrypoint_uses_same_mantle_art():
    from ambition_sprite2d_renderer.experiments.mallory_mesh import hood_motion, hood_wardrobe
    spec=eve_chargen.character_spec('down')
    art=[]
    for fn in (eve_chargen.garment_parts,hood_motion.garment_parts,hood_wardrobe.garment_parts):
        with extras.using(fn):
            _,drawn=rig.draw_views(spec,[VIEWS[0]])
        parts={p.name:p for p in drawn[0].parts if p.feature==mantle.FEATURE}
        art.append({name:(p.els,p.bone,p.attachment) for name,p in parts.items()})
    assert art[0]==art[1]==art[2]
