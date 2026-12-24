"""Ready and damage poses use the same anatomical and part rig."""
from pathlib import Path
import math

import pytest
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.authoring.rig import add, vec
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_reactions as R
from ambition_sprite2d_renderer.targets.characters.goblin_side import GoblinEnemyGenerator, SideGoblinGenerator

CONFIG=Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'
CASES=[('goblin.yaml',False,False,False),('goblin_raider.yaml',False,False,False),
       ('goblin_squat.yaml',False,False,False),('goblin_intro_raider.yaml',True,False,False),
       ('goblin_forest_spear.yaml',True,False,True),('review/goblin_brute_hammer.yaml',True,True,False)]


@pytest.mark.parametrize('cfg,enemy,heavy,spear',CASES)
def test_ready_and_reaction_geometry(cfg,enemy,heavy,spear):
    gen=GoblinEnemyGenerator(heavy,spear) if enemy else SideGoblinGenerator()
    job=CharacterJob.load(CONFIG/cfg);spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    assert set(R.REACTIONS)<=set(job.animations)
    idle=gen.pose_at('idle',0.)
    assert gen.pose_at('idle',1.).by==pytest.approx(idle.by)
    assert gen.pose_at('idle',1.).nleg==idle.nleg
    # The generic hit starts in recoil and returns to the guard.
    first=gen.pose_at('hit',0.)
    assert first.head < idle.head-12
    assert first.fx.get('hit', 0.) == 0.
    for key, value in vars(idle).items():
        got=getattr(gen.pose_at('hit',1.),key)
        assert got==pytest.approx(value) if isinstance(value,float) else got==value
    # Directional reactions hold a hurt pose. No timed idle reset during hitstun.
    assert gen.pose_at('hit_mid',1.).by>idle.by+3
    assert gen.pose_at('hit_high',1.).head<idle.head-15
    assert gen.pose_at('hit_low',1.).nleg[2]>0
    assert gen.pose_at('hit_air',1.).nleg[0]=='a'
    assert gen.pose_at('launch_horizontal',1.).spin>25
    hits=gen.attack_hitboxes(size)
    assert not set(R.REACTIONS)&hits.keys()
    clips=('idle',*R.REACTIONS)+(('notice',) if enemy else ())
    for clip in clips:
        for i in range(33):
            p=gen.pose_at(clip,i/32);lay=gen._layout(spec,p,1.);k=lay['Sk']
            assert p.fx.get('hit', 0.) == 0.
            assert p.x==p.y==0.
            if clip not in ('hit_air','launch_horizontal'):
                assert p.spin==0.
                assert p.nleg[0]==p.fleg[0]=='g'
                assert min(p.nleg[2],p.fleg[2])==0.
                assert max(y for _,y in gen._strike_points(spec,'slash',p,1.))<=lay['ground']+1.
            else:
                assert p.nleg[0]==p.fleg[0]=='a'
            for side in ('near','far'):
                hip,knee,ankle,_=lay[side+'_leg']
                sh,elbow,hand=lay[side+'_arm']
                for a,b,length in ((hip,knee,spec.leg_upper),(knee,ankle,spec.leg_lower),
                                   (sh,elbow,spec.arm_upper),(elbow,hand,spec.arm_lower)):
                    assert math.dist(a,b)/k==pytest.approx(length,abs=.002),(cfg,clip,i,side)
            if heavy:
                assert p.grip==1.
                assert lay['far_arm'][2]==pytest.approx(add(lay['near_arm'][2],vec(7.5*k,lay['wa'])))
    # A reaction is not a strike. The generic reaction timing is unchanged.
    assert gen.animations()['hit']=={'frames':5,'duration_ms':90}


def test_reactions_record_as_parts():
    # The hammer case exercises two-hand IK and directional chest parts.
    gen=GoblinEnemyGenerator(True)
    job=CharacterJob.load(CONFIG/'review/goblin_brute_hammer.yaml');spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    rows=[(name,gen.animations()[name]['frames'],gen.animations()[name]['duration_ms']) for name in ('idle','hit_mid','hit_air')]
    def render(a,i,n):
        im=gen.render_animation_frame(spec,a,i,n,size,supersample=2)
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,size[0]-r,size[1]-b)>0,(a,i)
        return im
    book=build_rig_flipbook(gen.name,rows,render,None,gen._figure(spec,1.)[1],size,(),paint=True)
    book.pack()
    assert not book.baked_clips
    for _, frames in book.clips.values():
        for frame in frames:
            assert all('hit' not in (draw.track or '').split('+') for draw in frame)
    assert book.frame_count()==sum(n for _,n,_ in rows)


def test_damage_clips_do_not_author_contact_bursts():
    # Include the older reaction rows and death/pummel poses, not just the
    # recently polished high, mid and low reaction clips.
    gen = SideGoblinGenerator()
    for clip in (*R.REACTIONS, 'death', 'launch', 'meteor', 'launch_up',
                 'launch_down', 'prone_damage', 'grabbed_pummel'):
        for i in range(33):
            assert gen.pose_at(clip, i/32).fx.get('hit', 0.) == 0., clip
