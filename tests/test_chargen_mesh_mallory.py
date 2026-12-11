"""Native Mallory reuses the sculpt bridge, cloth bones, and motion library."""
from dataclasses import replace
import numpy as np
import pytest
from ambition_sprite2d_renderer.chargen import body, drape, face, rig, spec, family
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.motion import build_library
from ambition_sprite2d_renderer.experiments.mallory_mesh import mallory_chargen as m, eve_chargen as e
from ambition_sprite2d_renderer.experiments.mallory_mesh.poised_motion import social_library


def test_tailored_spec_and_hanging_modes():
    s=m.character_spec(); assert spec.validate(s)==[]
    assert spec.CharacterSpec.from_json(s.to_json())==s
    assert s.body.height_cm > e.character_spec().body.height_cm
    assert drape.hanging_enabled(s.outfit)
    assert not drape.hanging_enabled(replace(s.outfit,outer_open=False))
    assert not drape.hanging_enabled(replace(s.outfit,outer_vent=.2))
    assert not drape.hanging_enabled(replace(s.outfit,outer_length='hip'))
    assert not drape.hanging_enabled(replace(s.outfit,outer_drape='hanging'))
    assert family.family_of(s).body.hand < family.family_of(e.character_spec()).body.hand


def test_native_facial_regions_and_marks():
    expressions=face.expression_palette('mallory_mesh')
    frame=m.head_frame(45.,6.)
    for name,region in [('neutral','eyes'),('smug','brows'),('surprised','mouth')]:
        texture,marks=m.facial_art(expressions[name],region,size=256)
        assert all(frame.surface.point(x,y)[2]>-1 for pts,_,_ in marks for x,y in pts)
        assert frame.layer(texture,marks).getbbox() is not None
    a=m.facial_art(expressions['neutral'],'mouth',size=256)
    b=m.facial_art(face.with_viseme(expressions['neutral'],'a'),'mouth',size=256)
    assert not np.array_equal(a[0],b[0])


def test_poised_social_profile_preserves_travel_and_contacts():
    fig=body.build(m.character_spec());old=build_library(fig);new=social_library(fig)
    assert old.keys()==new.keys()
    for name in ('walk','run','crouch','jump'):
        assert new[name]==old[name]
    assert new['talk'].keys!=old['talk'].keys
    assert all(p.extra['relaxed_left']==1. for _,p in new['talk'].keys)


def test_native_parts_and_open_front_layering(tmp_path):
    s=m.character_spec();view=VIEWS[0]
    with m.using_art():fig,views=rig.draw_views(s,[view])
    dv=views[0];raw=rig.view_document(s,fig,dv,tmp_path/'mallory.svg',tmp_path)
    by={p['name']:p for p in raw['parts']}
    assert by['head']['bone']=='head'
    assert by['near_hand_relaxed']['bone']=='near_grip'
    assert {*drape.PANEL_BONES}<={b['name'] for b in raw['bones']}
    front=[p for p in raw['parts'] if p['name'].startswith(drape.PANEL_BONES[0]+'__outer_')]
    back=by[drape.PANEL_BONES[1]+'__outer_back']
    assert len(front)==2 and all(p['z']>back['z'] for p in front)
    assert back['z']<by['near_leg_u']['z']
    assert by['ga_formal_torso']['bone']=='torso'
    for dep in ('near','far'):
        for seg in ('arm_u','arm_l'):
            name=f'{dep}_{seg}'
            assert by[name+'_ga_braid']['bone']==name
            assert by[name+'_ga_braid']['depth_group']==name
    assert not any(p['name'].endswith('_skirt__outer') for p in raw['parts'])


def test_open_join_omits_attachment_edge_but_retains_hem():
    from ambition_sprite2d_renderer.chargen.geometry import Loft, RingKey
    from ambition_sprite2d_renderer.chargen.wear import _open_join_ink
    from types import SimpleNamespace
    # Record paths in cm before SVG serialization. A plain rectangular
    # screen projection makes the omitted edge unambiguous.
    view=replace(VIEWS[0],pitch=0.)
    ctx=SimpleNamespace(view=view)
    shell=Loft([RingKey(0.,3.,2.,2.),RingKey(10.,4.,2.,2.)])
    for omit,edge,other in [('top',0.,10.),('bottom',10.,0.)]:
        class Recorder:
            def __init__(self):self.paths=[]
            def line(self,pts,*args,**kwargs):
                if len(pts)>1:self.paths.append(pts)
        p=Recorder()
        polys=_open_join_ink(ctx,p,shell,0.,10.,None,omit=omit,solid=True)
        assert polys and p.paths
        segments=[(a,b) for path in p.paths for a,b in zip(path,path[1:])]
        assert not any(a[1]==b[1]==edge for a,b in segments)
        assert any(a[1]==b[1]==other for a,b in segments)
        assert any(a[1]!=b[1] for a,b in segments)


def test_formal_style_and_opaque_head_foundation():
    from PIL import Image
    from ambition_sprite2d_renderer.chargen import flat_art
    s=m.character_spec()
    assert s.outfit.outer_finish=='formal_piped'
    assert spec.validate(s)==[]
    im=Image.new('RGBA',(4,4)); im.paste((30,40,50,255),(1,1,3,3))
    ordinary=flat_art.fragment(im).xml
    backed=flat_art.fragment(im,backing='#221630').xml
    assert backed.count('<path ')==ordinary.count('<path ')+1
    assert backed.index('fill="#221630"')<backed.index('fill="#1e2832"')
    assert 'fill="#221630"' not in ordinary


@pytest.mark.parametrize('key,front', [('front',True),('front_3q',True),('side',True),('back',False)])
def test_ponytail_has_independent_head_attachment_and_view_depth(tmp_path,key,front):
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.limb_projection import ProjectedSolver
    from ambition_sprite2d_renderer.chargen.motion import pose_at
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts
    s=m.character_spec(); view=VIEW_BY_KEY[key]
    with m.using_art():fig,views=rig.draw_views(s,[view])
    raw=rig.view_document(s,fig,views[0],tmp_path/'mallory.svg',tmp_path)
    bones={b['name']:b for b in raw['bones']}
    parts={p['name']:p for p in raw['parts']}
    assert bones['ponytail']['parent']=='head'
    assert parts['ponytail']['bone']=='ponytail'
    assert 'depth_group' not in parts['ponytail']
    assert (parts['ponytail']['z']<parts['torso']['z']) if front else (parts['ponytail']['z']>parts['head']['z'])
    solver=ProjectedSolver(fig,view,raw,rig.PX_PER_CM,mode='readable')
    clip=social_library(fig)['run']
    for phase in (0.,.25,.5,.75):
        channels=solver.solve(pose_at(clip,phase,solver.rest))
        assert abs(channels['ponytail'])<=11.
        order=[p['name'] for p in ordered_parts(raw['parts'],channels)]
        assert (order.index('ponytail')<order.index('ga_formal_torso')) if front else (order.index('ponytail')>order.index('head'))


@pytest.mark.parametrize('hips,waist,belly',[(.98,.89,0.),(1.24,1.23,.25),(1.5,.85,.05),(1.15,1.45,.75)])
def test_formal_coat_release_clearance(hips,waist,belly):
    from ambition_sprite2d_renderer.chargen import wear, garment
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    s=m.character_spec()
    f=body.build(replace(s,body=replace(s.body,hips=hips,waist=waist,belly=belly)))
    ctx=make_ctx(f,VIEWS[0],Canvas(1,(0,0)))
    upper=garment.outer_shell(ctx)
    hem=ctx.plan['outer_hem']
    fitted=wear.skirt_loft(f,f.y_belt,hem,.55*f.k,1.2+.55*s.outfit.outer_flare,base=upper)
    coat=drape.tailored_hanging_loft(f,fitted,upper)
    old=drape.hanging_loft(f,fitted)
    assert coat.section(coat.top)==upper.section(coat.top)
    assert coat.bottom==old.bottom
    for axis in ('rx','rzf','rzb'):
        assert getattr(coat.section(hem),axis)>=getattr(old.section(hem),axis)-1e-8
        values=np.array([getattr(coat.section(y),axis) for y in np.linspace(coat.top,hem,201)])
        assert np.max(np.abs(np.diff(values,n=2)))<.12*f.k
        for y in np.linspace(coat.top,f.y_crotch,129):
            assert getattr(coat.section(y),axis)+.04*f.k>=getattr(upper.section(y),axis)


def test_hip_pose_targets_flank_not_trouser_opening():
    from ambition_sprite2d_renderer.chargen.motion import Kit
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.garment import outer_shell
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    f=body.build(m.character_spec());k=Kit(f)
    ctx=make_ctx(f,VIEWS[0],Canvas(1,(0,0)))
    for _,pose in social_library(f)['idle'].keys:
        target=pose.hands['left'].at
        x,y,z=(a+b for a,b in zip(f.joints['left_shoulder'],target))
        ring=outer_shell(ctx).section(y)
        assert abs(y-f.y_belt)<.10*f.T
        assert x>ring.rx
        assert abs(z-ring.cz)<.65*ring.rzf
        assert np.linalg.norm(target)<k.A
    assert f.spec.outfit.sleeve_joint_ink=='continuous'
    assert f.spec.body.rest_hand_style=='graceful'


def test_oblique_formal_coat_keeps_visible_far_facing_in_front_of_trousers():
    from ambition_sprite2d_renderer.chargen import wear, garment
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    f=body.build(m.character_spec())
    ctx=make_ctx(f,VIEW_BY_KEY['front_3q'],Canvas(1.,(0.,0.)))
    hem=ctx.plan['outer_hem']; shell=garment.outer_shell(ctx)
    loft=wear.skirt_loft(f,f.y_belt,hem,.55*f.k,1.2+.55*f.spec.outfit.outer_flare,base=shell)
    parts=wear.open_hanging_outer_parts(ctx,'outer:coat',loft,hem,f.spec.outfit.outer_color)
    far=[p for p in parts if p.name.endswith('_facing')]
    assert len(far)==1
    facing=far[0]; by={p.name:p for p in parts}
    lining=by[facing.name.removesuffix('_facing')]
    assert lining.z<20.<facing.z<33.
    assert facing.bone==lining.bone and facing.attachment==lining.attachment
    assert facing.feature==lining.feature and facing.depth_layer=='fixed'
    assert any(el.stroke==f.spec.outfit.accent_color for el in facing.els)


@pytest.mark.parametrize('view',VIEWS,ids=lambda v:v.key)
def test_standing_collar_outside_rotating_neck_and_no_cravat(view):
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    from ambition_sprite2d_renderer.chargen.draw import NECK_UPPER_Z
    f=body.build(m.character_spec())
    ctx=make_ctx(f,view,Canvas(1.,(0.,0.)))
    # Torso details are independent of the head mesh; braid needs arm depths.
    zmap={f'{side}_arm_{seg}':30. for side in ('near','far') for seg in ('u','l')}
    parts={p.name:p for p in m.uniform_parts(ctx,zmap)}
    collar=parts['ga_standing_collar']; badge=parts['ga_formal_torso']
    assert collar.bone=='torso' and collar.z>NECK_UPPER_Z
    assert collar.els and any(el.stroke==m.GOLD for el in collar.els)
    assert all(el.fill!='#f4e6cf' for el in badge.els)
    if view.key in ('front','front_3q'):
        assert any(el.fill==m.GOLD for el in badge.els)
