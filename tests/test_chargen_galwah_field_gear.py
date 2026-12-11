"""Concept-art field gear uses one handed, complementary visual prop."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, part_channel_opacity
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.experiments.galwah_chargen import __main__ as galwah
from ambition_sprite2d_renderer.experiments.galwah_chargen.sidearm import holster_grip_point, holster_origin


@pytest.fixture(scope='module')
def rigs(tmp_path_factory):
    files=galwah.write(tmp_path_factory.mktemp('field_gear'),views=VIEWS,clips=('idle','walk','run','duel','coat_reveal'))
    assert len(files.rigs)==len(files.mirrored_rigs)==5
    return {mirror:{key:RigDocument.load(path) for key,path in paths.items()}
            for mirror,paths in ((False,files.rigs),(True,files.mirrored_rigs))}


@pytest.mark.parametrize('mirrored',[False,True])
@pytest.mark.parametrize('view', [v.key for v in VIEWS])
def test_handed_holster_and_prop_transfer(rigs,mirrored,view):
    d=rigs[mirrored][view]
    parts={p['name']:p for p in d.parts}
    grip='far_grip' if mirrored else 'near_grip'
    assert parts['pistol']['bone']==parts['muzzle_flash']['bone']==grip
    f=build(galwah.character_spec()); v=replace(VIEW_BY_KEY[view],mirrored=mirrored)
    ctx=make_ctx(f,v,Canvas(1.,(0.,0.)))
    angle,_=holster_origin(ctx)
    assert angle==58. if mirrored else angle==-58.
    visible=v.facing(angle)>.08
    assert ('field_holster' in parts)==visible
    assert ('holstered_pistol' in parts)==visible
    if visible:
        assert parts['field_holster']['bone']==parts['holstered_pistol']['bone']=='torso'
    for clip in ('idle','walk','duel'):
        for i in range(101):
            _,params=d.solve(clip,i/100.)
            held=part_channel_opacity(parts['pistol'],params)
            if visible:
                assert held+part_channel_opacity(parts['holstered_pistol'],params)==1.
            assert part_channel_opacity(parts['muzzle_flash'],params)<=held
        for t in (0.,1.):
            _,params=d.solve(clip,t)
            assert part_channel_opacity(parts['pistol'],params)==0.
    _,params=d.solve('duel',.60)
    assert part_channel_opacity(parts['muzzle_flash'],params)==1.


@pytest.mark.parametrize('mirrored',[False,True])
@pytest.mark.parametrize('view',[v.key for v in VIEWS])
def test_draw_contact_uses_actual_holster_position(rigs,mirrored,view):
    d=rigs[mirrored][view]; f=build(galwah.character_spec())
    v=replace(VIEW_BY_KEY[view],mirrored=mirrored); ctx=make_ctx(f,v,Canvas(1.,(0.,0.)))
    x,y=v.project(holster_grip_point(ctx)); a,b=v.project(f.joints['waist'])
    rest,_=d.solve('rest',0.)
    dx,dy=(x-a)*PX_PER_CM,(y-b)*PX_PER_CM
    angle=math.radians(-rest['torso'].angle)
    local=(dx*math.cos(angle)-dy*math.sin(angle),dx*math.sin(angle)+dy*math.cos(angle))
    world,_=d.solve('duel',.24)
    assert math.dist(world['torso'].to_world(local),world['far_grip' if mirrored else 'near_grip'].origin)<1.0


@pytest.mark.parametrize('mirrored',[False,True])
@pytest.mark.parametrize('view',[v.key for v in VIEWS])
def test_undercoat_and_one_active_sweep_cut(rigs,mirrored,view):
    from ambition_sprite2d_renderer.experiments.galwah_chargen.coat import CHANNELS,WORN
    from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
    d=rigs[mirrored][view]
    parts={p['name']:p for p in d.parts}
    if 'field_holster' in parts:
        # Gear never goes to the foreground when the coat opens.
        assert parts['pelvis__legwear']['z']<parts['holstered_pistol']['z']<parts['field_holster']['z']
        assert parts['field_holster']['z']<parts['torso__outer']['z']
        for p in d.parts:
            if p['name'].startswith('outer_drape_') and p['z']>20.:
                assert parts['field_holster']['z']<p['z']
    for name in ('idle','walk','run','duel','coat_reveal'):
        c=d.clips[name]; tracks=c['channels']; seen=set()
        for i in range(101):
            values=[sample_channel_spec(tracks[k],i/100.,c['loop']) for k in CHANNELS]
            assert all(v in (0.,1.) for v in values) and sum(values)==1.
            assert sample_channel_spec(tracks[WORN],i/100.,c['loop'])==1.
            seen.add(values.index(1.))
        assert 0 in seen
        if name in ('duel','coat_reveal'):assert seen=={0,1,2}
        if name=='idle':assert seen=={0}
    for p in d.parts:
        if '__sweep' in p['name']:
            base=p['name'].split('__sweep')[0]
            # Some far-facing slivers appear only in a wider opening;
            # all cuts nevertheless use the same native torso/panel bones.
            if base in parts:
                assert p['bone']==parts[base]['bone']
                assert p['z']==parts[base]['z']


def test_coatless_rig_keeps_shirt_belt_and_holster(tmp_path):
    files=galwah.write(tmp_path,views=[VIEW_BY_KEY['front_3q']],
                       clips=('idle','walk','duel','coat_reveal'),coatless=True)
    d=RigDocument.load(files.rigs['front_3q'])
    parts={p['name']:p for p in d.parts}
    assert 'field_holster' in parts and 'field_belt' in parts
    assert not any('__sweep' in p for p in parts)
    for name in ('idle','walk','duel','coat_reveal'):
        for t in (0.,.25,.5,.75,1.):
            _,params=d.solve(name,t)
            assert all(part_channel_opacity(p,params)==0. for p in d.parts if p.get('feature')=='outer:coat')
            assert part_channel_opacity(parts['field_holster'],params)==1.
            assert part_channel_opacity(parts['torso__top'],params)==1.
