"""Movement attacks share the same rig, with independently authored contact."""
from dataclasses import replace
import math
from pathlib import Path

import pytest
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.authoring.rig import add, vec
from ambition_sprite2d_renderer.targets.characters import _goblin_moves as M
from ambition_sprite2d_renderer.targets.characters import _goblin_look as LOOK
from ambition_sprite2d_renderer.targets.characters._goblin_motion import MOVEMENT_ATTACKS
from ambition_sprite2d_renderer.targets.characters.goblin_side import (
    GoblinEnemyGenerator, SideGoblinGenerator,
)

from test_goblin_locomotion import assert_same_pose

CONFIG = Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'
CASES = [
    ('goblin.yaml',False,False,False),
    ('goblin_raider.yaml',False,False,False),
    ('goblin_squat.yaml',False,False,False),
    ('goblin_intro_raider.yaml',True,False,False),
    ('goblin_forest_spear.yaml',True,False,True),
    ('review/goblin_brute_hammer.yaml',True,True,False),
]


@pytest.mark.parametrize('cfg,enemy,heavy,spear',CASES)
def test_movement_attack_geometry(cfg,enemy,heavy,spear):
    gen = GoblinEnemyGenerator(heavy,spear) if enemy else SideGoblinGenerator()
    job = CharacterJob.load(CONFIG/cfg); spec = gen.sample_spec(job)
    size = (job.render.frame_width,job.render.frame_height)
    candidates = set(job.animations) & MOVEMENT_ATTACKS.keys()
    assert candidates == set(gen.animations()) & MOVEMENT_ATTACKS.keys()
    assert candidates == ({'jumping_overhead','landing_strike'} if heavy else
                          {'aerial_thrust'} if spear else set(MOVEMENT_ATTACKS))
    hits=gen.attack_hitboxes(size)
    assert not (set(hits)&MOVEMENT_ATTACKS.keys())-candidates
    assert 'air_land' not in hits
    for name in candidates:
        n,ms,first,end=MOVEMENT_ATTACKS[name]
        assert gen.animations()[name] == {'frames':n,'duration_ms':ms}
        assert hits[name]['active_frames']==list(range(first,end))
        for i in range(n):
            p=gen.pose_for_animation(name,i,n)
            # Contact is not inferred from FX; even a silent thrust hits.
            assert gen._strike_frame_active(name,i,replace(p,fx={}))==(first<=i<end)
        for i in range(65):
            p=gen.pose_at(name,i/64)
            lay=gen._layout(spec,p,1.);k=lay['Sk']
            assert (p.x,p.y,p.spin)==(0.,0.,0.)
            for side in ('near','far'):
                hip,knee,ankle,_=lay[side+'_leg']
                shoulder,elbow,hand=lay[side+'_arm']
                assert math.dist(hip,knee)/k==pytest.approx(spec.leg_upper,abs=.002)
                assert math.dist(knee,ankle)/k==pytest.approx(spec.leg_lower,abs=.002)
                assert math.dist(shoulder,elbow)/k==pytest.approx(spec.arm_upper,abs=.002)
                assert math.dist(elbow,hand)/k==pytest.approx(spec.arm_lower,abs=.002)
            if heavy:
                assert p.grip==1.
                assert lay['far_arm'][2]==pytest.approx(add(lay['near_arm'][2],vec(7.5*k,lay['wa'])))
            if name in ('running_cut','retreating_slash','landing_strike'):
                assert max(y for _,y in gen._strike_points(spec,name,p,1.))<=lay['ground']+1.0
            else:
                assert p.nleg[0]==p.fleg[0]=='a'
        if name=='aerial_thrust':
            for i in hits[name]['active_frames']:
                p=gen.pose_for_animation(name,i,n)
                assert abs(math.sin(math.radians(p.wa)))<.15
            _,_,_,h=hits[name]['bbox']
            assert h<18
    if not enemy:
        assert_same_pose(gen.pose_at('running_cut',0.),gen.pose_at('run',0.))
        assert_same_pose(gen.pose_at('running_cut',1.),gen.pose_at('run',0.))
        chop = hits['air_forward']
        assert chop['active_frames'] == [2, 3]
        high, low = chop['frames'][2:4]
        assert high['bbox']['y'] + high['bbox']['h'] < low['bbox']['y'] + low['bbox']['h']


@pytest.mark.parametrize('cfg,heavy,spear',[
    ('goblin_intro_raider.yaml',False,False),
    ('goblin_forest_spear.yaml',False,True),
    ('review/goblin_brute_hammer.yaml',True,False),
])
def test_movement_attacks_part_packing(cfg,heavy,spear):
    gen=GoblinEnemyGenerator(heavy,spear)
    job=CharacterJob.load(CONFIG/cfg);spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    names=set(job.animations)&MOVEMENT_ATTACKS.keys()
    rows=[(a,*MOVEMENT_ATTACKS[a][:2]) for a in sorted(names)]
    def render(a,i,n):
        im=gen.render_animation_frame(spec,a,i,n,size,supersample=3)
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,size[0]-r,size[1]-b)>0,(a,i)
        return im
    book=build_rig_flipbook(gen.name,rows,render,None,gen._figure(spec,1.)[1],size,(),paint=True)
    book.pack()
    assert not book.baked_clips
    assert book.frame_count()==sum(n for _,n,_ in rows)
