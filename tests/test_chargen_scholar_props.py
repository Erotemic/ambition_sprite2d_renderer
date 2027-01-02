"""The new prop and composed-view contracts are explicit and opt-in."""
from dataclasses import replace
from importlib import import_module
import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, part_channel_opacity
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.combat_turn import FULL_FACING_CYCLE, facing_at, publish_facing_cycle
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.limb_projection import REACTION_CLIPS
from ambition_sprite2d_renderer.chargen.sheets import row_demand, RiggedCharacter


@pytest.fixture(scope='module',params=['galwah','hylbert','neil','hinter'])
def rendered(request,tmp_path_factory):
    name=request.param
    mod=import_module(f'ambition_sprite2d_renderer.experiments.{name}_chargen.__main__')
    paths=mod.write(tmp_path_factory.mktemp(name),views=VIEWS)
    return name,mod,paths,{v:RigDocument.load(p) for v,p in paths.rigs.items()}


def test_legacy_catalog_is_explicit_and_complete(rendered):
    name,mod,paths,docs=rendered
    old=mod.old.ROWS
    # The shared person rig draws the reactions, and no scholar authors them.
    missing={n for n,_,_ in old}-set(mod.REVIEW_CLIPS)-REACTION_CLIPS
    assert not missing,(name,missing)
    for doc in docs.values():
        assert set(mod.REVIEW_CLIPS)<=doc.clips.keys()
        assert not doc.data['ik_chains']
        for clip in mod.REVIEW_CLIPS:
            for t in (0.,.34,.58,1.):
                world,_=doc.solve(clip,t)
                assert all(math.isfinite(x) for b in world.values() for x in (*b.origin,b.angle))


def test_hat_transfer_complement_and_grip(rendered):
    name,mod,paths,docs=rendered
    if name!='hylbert':return
    for view,doc in docs.items():
        held=next(p for p in doc.parts if p['name']=='hat_held')
        worn=next(p for p in doc.parts if p['name']==('head' if view=='front' else 'summer_hat'))
        assert held['bone']=='near_grip'
        for clip in ('idle','celebrate','hat_replace'):
            for i in range(101):
                t=i/100.;_,params=doc.solve(clip,t)
                assert part_channel_opacity(held,params)+part_channel_opacity(worn,params)==1.
        for t in (0.,.2,.7,1.):
            _,a=doc.solve('celebrate',t);_,b=doc.solve('hat_replace',1.-t)
            assert part_channel_opacity(held,a)==part_channel_opacity(held,b)


def test_duel_prop_and_effect_share_the_physical_grip(rendered):
    name,mod,paths,docs=rendered
    if name!='galwah':return
    for doc in docs.values():
        gun,flash=(next(p for p in doc.parts if p['name']==n) for n in ('pistol','muzzle_flash'))
        assert gun['bone']==flash['bone']=='near_grip'
        assert gun['depth_group']==flash['depth_group']=='near_grip'
        for i in range(101):
            _,p=doc.solve('duel',i/100.)
            assert part_channel_opacity(flash,p)<=part_channel_opacity(gun,p)
        _,p=doc.solve('duel',.60)
        assert part_channel_opacity(flash,p)==1.


def test_facing_cycle_is_complete_and_no_stage_contract_is_faked(rendered):
    name,mod,paths,docs=rendered
    if name!='hylbert':return
    lib=mod.motion_library(build(mod.character_spec()))
    clip=lib['full_turn']
    demand=row_demand(('full_turn',),lib,tuple(docs))
    assert all('full_turn' in names for names in demand.values())
    with pytest.raises(ValueError,match='missing facing-cycle'):
        row_demand(('full_turn',),lib,('side',))
    with pytest.raises(ValueError,match='in-place'):
        publish_facing_cycle(replace(clip,keys=[(0.,replace(clip.keys[0][1],root=(0.,0.,1.)))]))
    record=docs['side'].clips['full_turn']
    assert [facing_at(record,i/8.) for i in range(9)]==list(FULL_FACING_CYCLE)
    assert 'publish_turn' not in record
    sheet=RiggedCharacter(paths.rigs,rows=('full_turn',))
    assert sheet.rows()[0][0]=='full_turn'
