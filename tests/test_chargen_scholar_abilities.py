"""Native ability part, visibility, and pointing contracts across the scholars."""
from dataclasses import replace
from importlib import import_module
import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, part_channel_opacity
from ambition_sprite2d_renderer.chargen import extras, limb_projection as lp, rig
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY


@pytest.fixture(scope='module',params=['galwah','hylbert','neil','hinter'])
def scholar(request,tmp_path_factory):
    name=request.param
    mod=import_module(f'ambition_sprite2d_renderer.experiments.{name}_chargen.__main__')
    path=tmp_path_factory.mktemp(name)
    files=mod.write(path,views=[VIEW_BY_KEY['front_3q']],clips=('idle',*mod.SPECIAL_CLIPS))
    return name,mod,RigDocument.load(files.rigs['front_3q'])


def test_native_ability_art_is_bound_and_hidden_in_idle(scholar):
    name,mod,doc=scholar
    parts=[p for p in doc.parts if (p.get('opacity_channel') or '').startswith('ability_')]
    assert parts
    assert all(p['opacity_default']==0. for p in parts)
    _,params=doc.solve('idle',.43)
    assert all(part_channel_opacity(p,params)==0. for p in parts)
    seen=set()
    for clip in mod.SPECIAL_CLIPS:
        assert clip in doc.clips
        for t in (i/40 for i in range(41)):
            world,params=doc.solve(clip,t)
            assert all(math.isfinite(v) for b in world.values() for v in (*b.origin,b.angle))
            active=[p for p in parts if part_channel_opacity(p,params)>0.]
            assert all(part_channel_opacity(p,params)==1. for p in active)
            seen.update(p['name'] for p in active)
            for prefix in ('roots_','scatter_','cosmos_'):
                assert sum(p['name'].startswith(prefix) for p in active)<=1
            for side in ('near','far'):
                hand=[p for p in doc.parts if p['name'].removeprefix('armor__') in (f'{side}_hand',f'{side}_hand_open',f'{side}_hand_relaxed',f'{side}_hand_point')]
                assert sum(part_channel_opacity(p,params) for p in hand)==pytest.approx(1.)
    # The two plate-impact parts are reserved for Hinter's armored form.
    armor_only={'block_spark_big','block_spark_small'} if name=='hinter' else set()
    assert seen=={p['name'] for p in parts}-armor_only
    # The pose compiler must never silently discard weapon orientation or
    # fixed-stage turn contracts simply because an author opts into a name.
    assert not doc.data['ik_chains'] and not doc.data['ik_legs']


def test_point_is_a_distinct_hand_on_the_wrist(scholar):
    name,mod,doc=scholar
    if name=='galwah':return
    clip,side={'neil':('point_sky','near'),'hinter':('hint','near'),'hylbert':('compressed_sense','far')}[name]
    p=next(p for p in doc.parts if p['name']==f'{side}_hand_point')
    assert p['bone']==f'{side}_arm_hand'
    _,params=doc.solve(clip,.45)
    assert part_channel_opacity(p,params)==1.
    _,params=doc.solve('idle',.45)
    assert part_channel_opacity(p,params)==0.


def test_custom_opt_in_does_not_allow_item_ik_or_stage_turn(tmp_path):
    mod=import_module('ambition_sprite2d_renderer.experiments.hinter_chargen.__main__')
    spec=mod.character_spec(); view=VIEW_BY_KEY['front_3q']
    with extras.using(head=mod.head_parts):
        fig,drawn=rig.draw_views(spec,[view])
    svg=tmp_path/'character.svg'; svg.write_text(rig.character_svg(spec,drawn=(fig,drawn)))
    doc=rig.view_document(spec,fig,drawn[0],svg,tmp_path)
    library=mod.motion_library(fig)
    with pytest.raises(ValueError,match='unsupported projected preview'):
        lp.compile_clips(fig,view,doc,['hint'],library=library)
    with pytest.raises(ValueError,match='stage turn not supported'):
        lp.compile_clips(fig,view,doc,['hint'],library={**library,'hint':replace(library['hint'],turn=((0.,90.),(1.,45.)))},authored_clips=('hint',))
    pose=library['hint'].keys[0][1]
    hand=replace(pose.hands['right'],item=(0.,0.,1.))
    bad=replace(library['hint'],keys=[(0.,replace(pose,hands={**pose.hands,'right':hand})),*library['hint'].keys[1:]])
    with pytest.raises(ValueError,match='item IK'):
        lp.compile_clips(fig,view,doc,['hint'],library={**library,'hint':bad},authored_clips=('hint',))


def test_ability_switches_use_authored_phase_not_fk_sampling(scholar):
    from ambition_sprite2d_renderer.chargen.ability_parts import visibility_tracks
    from ambition_sprite2d_renderer.chargen.body import build
    name,mod,doc=scholar
    library=mod.motion_library(build(mod.character_spec()))
    for clip in mod.SPECIAL_CLIPS:
        expected=visibility_tracks(library[clip])
        actual={k:v for k,v in doc.clips[clip]['channels'].items() if k.startswith('ability_')}
        assert actual==expected
