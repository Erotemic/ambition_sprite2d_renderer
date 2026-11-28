"""Check the three enemy strikes and the selected fighter clip improvements."""
from pathlib import Path
import math
import pytest
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_enemy_motion as enemy
from ambition_sprite2d_renderer.targets.characters import _goblin_look as look
from ambition_sprite2d_renderer.targets.characters.goblin_side import (
    GoblinEnemyGenerator, SideGoblinGenerator, _rot,
)
from ambition_sprite2d_renderer.authoring.rig import add
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook

CONFIG = Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'
CASES = [(False,False,'goblin_intro_raider.yaml'),
         (False,True,'goblin_forest_spear.yaml'),
         (True,False,'review/goblin_brute_hammer.yaml')]


@pytest.mark.parametrize('heavy,spear,cfg', CASES)
def test_ground_attack_contact(heavy,spear,cfg):
    gen=GoblinEnemyGenerator(heavy,spear)
    job=CharacterJob.load(CONFIG/cfg)
    spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    a,b,c=enemy.attack_frames(heavy,spear)
    n=a+b+c
    hit=gen.attack_hitboxes(size)['attack_side']
    assert hit['active_frames']==list(range(a,a+b))
    events=job.animation_bindings['action.melee.primary']['events']
    assert [e['t'] for e in events]==pytest.approx([a/n,(a+b)/n])
    pose=gen.pose_for_animation('attack_side',a,n)
    lay=gen._layout(spec,pose,1.)
    sk=lay['Sk']; hand=lay[lay['weapon_side']+'_arm'][2]
    outline=look.weapon_contact_outline(look.LOOKS[spec.look],spec.held_item)
    assert gen._strike_points(spec,'attack_side',pose,1.)==[
        add(hand,_rot((x*sk,y*sk),pose.wa)) for x,y in outline]
    xs=[x for x,y in hit['poly']];ys=[y for x,y in hit['poly']]
    assert min(xs)>lay['root'][0]
    if spear:
        assert max(ys)-min(ys)<17
        assert max(xs)-min(xs)<20
    else:
        assert max(ys)-min(ys)>25
    # Contact geometry cannot include the drawn blade at the end of windup.
    prep=gen.pose_for_animation('attack_side',a-1,n)
    if not heavy:
        assert min(xs)>min(x for x,y in gen._strike_points(spec,'attack_side',prep,1.))
    assert gen.pose_for_animation('attack_side',n-1,n).fx.get('trail',0.)==0


@pytest.mark.parametrize('cfg',['goblin.yaml','goblin_raider.yaml','goblin_squat.yaml'])
def test_selected_fighter_attacks(cfg):
    gen=SideGoblinGenerator();job=CharacterJob.load(CONFIG/cfg)
    spec=gen.sample_spec(job);size=(job.render.frame_width,job.render.frame_height)
    hits=gen.attack_hitboxes(size)
    assert job.animation_bindings['action.special.side']['animation']=='headlong_charge'
    assert job.animation_bindings['action.special.down']['animation']=='dirt_kick'
    assert 'headlong_charge' in job.animations and 'dirt_kick' in job.animations
    assert 'headlong_charge' not in hits  # Explicit tackle body volume.
    assert hits['dirt_kick']['active_frames']==[2,3]
    assert hits['slash']['active_frames']==[2]
    assert hits['shiv_lunge']['active_frames']==[3,4]
    for clip in ('slash','shiv_lunge'):
        n=gen.animations()[clip]['frames']
        i=hits[clip]['active_frames'][0]
        pose=gen.pose_for_animation(clip,i,n)
        lay=gen._layout(spec,pose,1.)
        assert min(x for x,y in gen._strike_points(spec,clip,pose,1.))>lay['root'][0]
        assert abs(math.sin(math.radians(pose.wa)))<.2
    kick=gen.pose_for_animation('dirt_kick',2,11)
    assert math.cos(math.radians(kick.wa))<0  # Sword trails behind the boot.
    assert min(x for x,y in gen._strike_points(spec,'dirt_kick',kick,1.))>gen._layout(spec,kick,1.)['root'][0]


@pytest.mark.parametrize('kind', ['spear','fighter'])
def test_new_clips_pack_as_parts(kind):
    gen=GoblinEnemyGenerator(spear=True) if kind=='spear' else SideGoblinGenerator()
    job=CharacterJob.load(CONFIG/('goblin_forest_spear.yaml' if kind=='spear' else 'goblin.yaml'))
    spec=gen.sample_spec(job);size=(job.render.frame_width,job.render.frame_height)
    names=('attack_side',) if kind=='spear' else ('headlong_charge','dirt_kick','slash','shiv_lunge')
    rows=[(a,gen.animations()[a]['frames'],gen.animations()[a]['duration_ms']) for a in names]
    def render(a,i,n):
        im=gen.render_animation_frame(spec,a,i,n,size,supersample=3)
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,size[0]-r,size[1]-b)>0,(a,i)
        return im
    book=build_rig_flipbook(gen.name,rows,render,None,gen._figure(spec,1.)[1],size,(),paint=True)
    book.pack()
    assert not book.baked_clips
    assert book.frame_count()==sum(n for _,n,_ in rows)
