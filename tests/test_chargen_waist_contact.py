"""Surface-derived social targets work across figures and garment fits."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import body, drape, spec, wear
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3, norm3, scale3, sub3
from ambition_sprite2d_renderer.chargen.limb_projection import solve3
from ambition_sprite2d_renderer.chargen.motion import Kit
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.experiments.mallory_mesh.mallory_chargen import character_spec


@pytest.mark.parametrize('waist,hips,belly',[(.89,.98,0.),(1.23,1.24,.25),(.85,1.5,.05),(1.45,1.15,.75)])
def test_formal_coat_contact_uses_rendered_surface(waist,hips,belly):
    s=character_spec()
    f=body.build(replace(s,body=replace(s.body,waist=waist,hips=hips,belly=belly)))
    ctx=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    y=f.y_belt+.065*f.T
    shell, yy=wear.waist_contact_surface(ctx,y)
    assert yy==y
    assert shell is drape.formal_coat_release(ctx)
    check_contact(f,shell,yy)


@pytest.mark.parametrize('base,outer', [('slim_male','none'),('heavy_male','coat'),('average_female','jacket')])
def test_waist_contact_reuses_ordinary_garment_surfaces(base,outer):
    s=spec.generate(base,17,{'outfit':{'top':'shirt','outer':outer,'outer_length':'ankle' if outer=='coat' else 'hip',
                          'outer_open':False,'outer_vent':0.,'outer_drape':'hanging' if outer=='coat' else 'legged',
                          'bottom':'trousers','accessories':[],'wardrobe':[]}})
    f=body.build(s)
    ctx=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    shell,y=wear.waist_contact_surface(ctx,f.y_belt+.065*f.T)
    check_contact(f,shell,y)


def check_contact(f,shell,y):
    kit=Kit(f)
    for side,sign in [('left',1.),('right',-1.)]:
        target=kit.hand_on_waist(side)
        root=f.joints[side+'_shoulder']
        L=math.dist(f.joints[side+'_wrist'],f.joints[side+'_handtip'])
        elbow,end=solve3(root,add3(root,target.at),kit.rest.ua[side],kit.rest.fa[side],target.pole)
        palm=add3(end,scale3(norm3(sub3(end,elbow)),.42*L))
        expected=shell.point(sign*74.,y,.11*L)
        assert math.dist(palm,expected)<.05*f.k
        assert math.dist(root,elbow)==pytest.approx(kit.rest.ua[side])
        assert math.dist(elbow,end)==pytest.approx(kit.rest.fa[side])
        assert math.dist(root,end)<kit.rest.ua[side]+kit.rest.fa[side]


def test_unsupported_contacts_fail_explicitly():
    kit=Kit(body.build(character_spec()))
    with pytest.raises(ValueError,match='flank'):
        kit.hand_on_waist('left',azimuth=0.)
    with pytest.raises(ValueError,match='clearance'):
        kit.hand_on_waist('left',clearance=-1.)


def test_sewn_panel_waist_follows_torso_not_just_pelvis():
    from ambition_sprite2d_renderer.authoring.skeleton import Skeleton
    sk=Skeleton().bone('pelvis',None,(0.,0.)).bone('torso','pelvis',(0.,-15.))
    for bone in drape.PANEL_BONES:
        sk.bone(bone,'pelvis',(2.,-8.))
    rest=sk.world()
    for lean in (-42.,0.,35.):
        pose={'pelvis':17.,'torso':lean}
        world=sk.world(pose,root=(12.,-5.))
        target,channels=drape.sewn_waist_channels(world,rest)
        offsets={b:(channels[f'bone.{b}.x'],channels[f'bone.{b}.y']) for b in drape.PANEL_BONES}
        # Different panel swings do not move their shared attachment.
        final=sk.world({**pose,drape.PANEL_BONES[0]:23.,drape.PANEL_BONES[1]:-18.},
                       root=(12.,-5.),offsets=offsets)
        for bone in drape.PANEL_BONES:
            assert final[bone].origin==pytest.approx(world['torso'].to_world((2.,7.)))
            assert final[bone].origin==pytest.approx(target[bone])
        assert (math.hypot(*offsets[drape.PANEL_BONES[0]])>0.01)==(lean!=0.)
