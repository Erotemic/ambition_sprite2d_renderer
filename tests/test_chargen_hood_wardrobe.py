"""Shared rig wardrobe states use normal clips and one-hot art visibility."""
from copy import deepcopy

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec, part_channel_opacity
from ambition_sprite2d_renderer.chargen import wardrobe_motion as wm
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import Part
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve_chargen, hood_motion, hood_wardrobe as hw


def sample(clip,t):
    return {k:sample_channel_spec(v,t,clip['loop']) for k,v in clip['channels'].items()}


def synthetic_doc():
    # Exercise real compilation and opacity semantics with inexpensive parts.
    parts=[]
    for state in hw.STATES:
        art=[Part('head','head',50,[],'head'),
             Part('eye','head',54,[],'eye','face_eyes__neutral_vis',1),
             Part('mouth','head',54,[],'mouth','face_mouth__neutral__a_vis',0),
             Part('mouth_rest','head',54,[],'rest','face_mouth__neutral__rest_vis',1)]
        for p in wm.bank_parts(art,hw.SLOT,state,initial=state=='up'):
            parts.append({'name':p.name,'bone':p.bone,'opacity_channel':p.opacity,
                          'opacity_default':p.opacity_default})
    for i in range(1,hood_motion.STAGES-1):
        parts.append({'name':f'hood_stage_{i}_head','bone':'head',
                      'opacity_channel':hood_motion.stage_channel(i),'opacity_default':0})
    for name in ('hood_nape_vis','hood_folded_vis'):
        parts.append({'name':name,'bone':'torso','opacity_channel':name})
    body={'head':{'keys':[[0,0,'linear'],[.5,4,'linear']]},'near_arm_u':{'const':12}}
    talk={**body,'face_mouth__neutral__a_vis':{'keys':[[0,0,'hold'],[.5,1,'hold']]},
          'face_mouth__neutral__rest_vis':{'keys':[[0,1,'hold'],[.5,0,'hold']]}}
    def clip(channels,loop=True):
        return {'frames':32,'duration_ms':50,'loop':loop,'channels':deepcopy(channels)}
    clips={name:clip(talk if name=='talk' else body) for name in ('idle','walk','talk')}
    for name,source,target in hw.ACTIONS:
        clips[name]=clip({**body,'hood_progress':{'keys':[[0,float(source=='down'),'linear'],
                        [1,float(target=='down'),'linear']]}},False)
    return {'parts':parts,'clips':clips,'chargen':{'publish_views':{k:'front_3q' for k in clips}}}


def test_stateful_row_selection_across_actions_and_movement():
    layout=hw.layout(('idle','walk','talk'))
    player=wm.ReviewState(layout)
    assert player.row('walk')=='walk'
    assert player.request('down')=='hood_lower'
    assert player.row('talk')=='hood_lower'
    with pytest.raises(ValueError):player.request('up')
    with pytest.raises(ValueError):player.finish('hood_raise')
    player.finish('hood_lower')
    assert player.state=='down'
    assert player.row('walk')=='walk__hood_down'
    assert player.row('talk')=='talk__hood_down'
    assert player.request('down') is None
    assert player.request('up')=='hood_raise'
    player.cancel()
    assert player.row('idle')=='idle__hood_down'
    player.request('up');player.finish('hood_raise')
    assert player.row('talk')=='talk'
    assert wm.ReviewState(hw.layout(('idle',),initial='down')).row('idle')=='idle__hood_down'


def test_names_and_spec_contract():
    with pytest.raises(ValueError):hw.layout(('talk',))
    with pytest.raises(ValueError):hw.layout(('idle','idle'))
    with pytest.raises(ValueError):hw.layout(('idle','hood_lower'))
    assert hw.layout(('idle',)).record()['actions']['hood_raise']=={'from':'down','to':'up'}
    assert build(eve_chargen.character_spec('up')).joints==build(eve_chargen.character_spec('down')).joints


def test_visibility_banks_preserve_body_and_native_visemes():
    doc=synthetic_doc();original=deepcopy(doc['clips']);layout=hw.layout(('idle','walk','talk'))
    hw.compile_wardrobe(doc,layout)
    assert len(doc['clips'])==8
    assert doc['chargen']['wardrobe_motion']==layout.record()
    for motion in layout.motions:
        for state in layout.states:
            row=layout.row(motion,state);clip=doc['clips'][row]
            assert {k:clip['channels'][k] for k in original[motion]['channels']}==original[motion]['channels']
            for t in (0.,.125,.51,.99):
                p=sample(clip,t)
                for part in doc['parts']:
                    name=part['name']
                    if name.startswith('hood_stage_') or name.startswith(wm.bank_prefix('hood','down' if state=='up' else 'up')):
                        assert part_channel_opacity(part,p)==0.
                prefix=wm.bank_prefix('hood',state)
                assert p[prefix+'base_vis']==1.
                assert p[prefix+'face_eyes__neutral_vis']==1.
                assert p[prefix+'face_mouth__neutral__a_vis']+p[prefix+'face_mouth__neutral__rest_vis']==1.
                if motion=='talk':
                    assert p[prefix+'face_mouth__neutral__a_vis']==sample(original[motion],t)['face_mouth__neutral__a_vis']
                assert p['hood_nape_vis']==float(state=='up')
                assert p['hood_folded_vis']==float(state=='down')


@pytest.mark.parametrize('name,source,target',hw.ACTIONS)
def test_actions_select_exactly_one_head_between_keys(name,source,target):
    doc=hw.compile_wardrobe(synthetic_doc(),hw.layout(('idle','walk','talk')))
    clip=doc['clips'][name]
    assert not clip['loop']
    assert 'hood_progress' not in clip['channels']
    for t in np.linspace(0,1,513):
        p=sample(clip,float(t))
        up,down=(p[wm.bank_prefix('hood',s)+'base_vis'] for s in hw.STATES)
        stages=[p[hood_motion.stage_channel(i)] for i in range(1,hood_motion.STAGES-1)]
        assert sum([up,down,*stages])==1.
        assert set([up,down,*stages])<={0.,1.}
        assert p['hood_folded_vis']==down
        assert p['hood_nape_vis']==1.-down
        for state in hw.STATES:
            prefix=wm.bank_prefix('hood',state)
            assert p[prefix+'face_eyes__neutral_vis']==p[prefix+'base_vis']
    for t,state in ((0.,source),(1.,target)):
        p=sample(clip,t);idle=sample(doc['clips'][hw.layout(('idle',)).row('idle',state)],0.)
        for k,v in p.items():
            if k.startswith('wardrobe_') or k in ('hood_nape_vis','hood_folded_vis'):
                assert v==idle[k]


def test_actions_use_same_idle_endpoints_in_model_space():
    fig=build(eve_chargen.character_spec());lib=hw.library(fig)
    idle=lib['idle'].keys[0][1]
    for name,_,_ in hw.ACTIONS:
        assert lib[name].frames==hw.ACTION_FRAMES
        assert lib[name].ms==hw.ACTION_MS
        assert lib[name].frames*lib[name].ms==1600
        for _,pose in (lib[name].keys[0],lib[name].keys[-1]):
            assert pose.hands==idle.hands and pose.feet==idle.feet and pose.face==idle.face
            assert pose.head==idle.head and pose.root==idle.root
