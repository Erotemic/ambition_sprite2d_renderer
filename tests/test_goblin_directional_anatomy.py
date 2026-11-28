"""The shared local parts, attachment landmarks, and runtime turn rows agree."""
from pathlib import Path
from math import dist
import pytest
from PIL import Image, ImageChops
from ambition_sprite2d_renderer.authoring import shape_rig
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_direction as direction, _goblin_look as look, _goblin_moves as moves
from ambition_sprite2d_renderer.targets.characters.goblin_side import GoblinEnemyGenerator, GoblinPose, SideGoblinGenerator, _rot
from ambition_sprite2d_renderer.authoring.rig import add, vec

CONFIG=Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'


@pytest.mark.parametrize('name',sorted(look.LOOKS))
def test_directional_bank_and_eye_variants(name):
    p=look.Painter(name)
    S=2.
    # All 12 costumes have actual view-specific geometry and local rasters.
    t=[p.torso(S,yaw=y) for y in (-.5,0.,.5,1.)]
    assert len({im.getchannel('A').tobytes() for im,_ in t})==4
    heads=[p.head(S,False,0.,False,0.),*[direction.head(p,S,y,False,0.,False,0.) for y in (.5,1.)]]
    assert len({im.getchannel('A').tobytes() for im,_ in heads})==3
    variant=look.Painter(name,eye_inset=.95,eye_socket_darkness=.95)
    for yaw in (.5,1.):
        h=direction.head(p,S,yaw,False,0.,False,0.)
        assert direction.head(p,S,yaw,False,0.,False,0.)[0] is h[0]
        assert direction.head(variant,S,yaw,False,0.,False,0.)[0].tobytes()!=h[0].tobytes()
        assert p.torso(S,yaw=yaw)[0] is variant.torso(S,yaw=yaw)[0]
        t += [direction.ear(p,S,yaw,far) for far in (False,True)]
        t += [direction.head(p,S,yaw,False,.8,False,1.)]
        t += [direction.foot(p,S,near,yaw) for near in (False,True)]
        t += [direction.hand(p,S,near,yaw) for near in (False,True)]
    for im,_ in t+heads:
        a,b,c,d=im.getchannel('A').getbbox()
        assert min(a,b,im.width-c,im.height-d)>0


@pytest.mark.parametrize('heavy',[False,True])
def test_chest_joints_share_anatomical_landmarks(heavy):
    gen=GoblinEnemyGenerator(heavy)
    spec=gen.sample_spec(CharacterJob.load(CONFIG/('review/goblin_brute_hammer.yaml' if heavy else 'goblin_intro_raider.yaml')))
    for twist in (-1.,-.5,0.,.5,1.):
        p=GoblinPose.from_moves(moves.S(twist=twist,spine=17,tilt=-9))
        lay=gen._layout(spec,p,1.)
        g=direction.chest_geometry(look.LOOKS[spec.look],lay['yaw'])
        for side in ('near','far','neck'):
            want=add(lay['body'],_rot(tuple(v*lay['Sk'] for v in g[side]),lay['torso_angle']))
            got=lay['neck_base'] if side=='neck' else lay[side+'_arm'][0]
            assert got==pytest.approx(want)
    # Every hammer key (including projected yaw) retains a rigid grip.
    if heavy:
        for i in range(71):
            p=gen.pose_at('attack_side',i/70)
            lay=gen._layout(spec,p,1.)
            assert lay['far_arm'][2]==pytest.approx(add(lay['near_arm'][2],vec(-7.5*lay['Sk'],p.wa)))


@pytest.mark.parametrize('target,cfg', [('smash','goblin.yaml'),('raider','goblin_intro_raider.yaml'),('brute','review/goblin_brute_hammer.yaml')])
def test_turn_row_publishes_parts(target,cfg):
    gen=SideGoblinGenerator() if target=='smash' else GoblinEnemyGenerator(target=='brute')
    job=CharacterJob.load(CONFIG/cfg);spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    anim=gen.animations()['turnaround'];n=anim['frames'];assert n==5
    poses=[gen.pose_for_animation('turnaround',i,n) for i in range(n)]
    assert [p.yaw for p in poses]==[0.,.5,1.,.5,0.]
    assert [p.head_yaw for p in poses]==[0.,.5,1.,.5,0.]
    assert [p.turn_mirror for p in poses]==[True,True,False,False,False]
    def render(a,i,count):
        im=gen.render_animation_frame(spec,a,i,count,size,supersample=3)
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,size[0]-r,size[1]-b)>0,(target,a,i)
        return im
    frames=[render('turnaround',i,n) for i in range(n)]
    assert len({im.tobytes() for im in frames})==5
    assert frames[-1].tobytes()==gen.render_animation_frame(spec,'idle',0,gen.animations()['idle']['frames'],size,supersample=3).tobytes()
    book=build_rig_flipbook(gen.name,[('turnaround',n,anim['duration_ms'])],render,None,
                            gen._figure(spec,1.)[1],size,(),paint=True)
    book.pack();assert not book.baked_clips
    assert book.frame_count()==5
    _,draws=book.clips['turnaround']
    assert len({d.part for frame in draws[1:4] for d in frame if d.track=='head'})>=2
    assert all(any(d.track=='torso' for d in frame) for frame in draws)
    assert all(any(d.track=='weapon' for d in frame) for frame in draws)
    assert any(d.track=='near_ear' for d in draws[2])
