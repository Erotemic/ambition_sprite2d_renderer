"""Silver, a silverback: black tarnish in front, a polished saddle behind.

Silver tarnishes black where the air reaches it. An old male gorilla has a
silver back. This one keeps its back polished. On defeat it sits down, the
tarnish creeps over the last bright metal, and a black statue is left.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, lerp_tuple, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, metadata, mix, publish, retone, scene, star, track, tube

TARGET_NAME = 'silver_elemental'
FRAME_SIZE = (400, 300)
CX, GROUND = 176., 266.
BODY_BOX = (104, 146, 236, 269)
YAW = 52.
WINDUP, ACTIVE, RECOVERY = .92, .18, .90
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,85),('walk',24,65),('run',16,48),('turnaround',13,40),('notice',10,60),
        ('windup',23,40),('attack_side',50,40),('hit',8,60),('death',44,60),('death_idle',1,200)]
WALK, RUN = Gait(stride=30.,stance=.68,lift=8.), Gait(stride=46.,stance=.55,lift=13.)
SILVER = Tones(shadow=(120,132,166),base=(188,200,220),light=(232,240,248),stroke=(255,255,255))
TARNISH = Tones(shadow=(40,36,52),base=(70,64,84),light=(104,98,122),stroke=(170,166,190))
INK = Ink(edge=(24,20,32),crease=1.6)
SKIN = (128,122,146)


def torso(tar,x,y,z):
    d=blend(ellipsoid(x,y,z,(0,-6,-4),(37,33,33)),ellipsoid(x,y,z,(0,20,-34),(28,25,23)),16)
    return blend(d,ellipsoid(x,y,z,(0,-20,16),(20,18,18)),8)


def tarnish(tar,x,y,z,rgb):
    """The bright saddle. tar runs from 0 to 5 as the black creeps in."""
    rgb=rgb.copy();X=np.abs(x)
    wave=5*np.sin(x*.16+1)*np.sin(z*.13)+3*np.sin(y*.3+x*.1)
    bright=(z+.55*(y+6)<9+wave-15*tar)&(y<34+wave)&((X<41)|(y<-8+wave))
    if tar>=5:bright[:]=False
    retone(rgb,SILVER,TARNISH,~bright)
    for a in (-12,2,16):mix(rgb,bright&(np.abs(z*.5+y+18-a+2.*np.sin(x*.2))<.8)&(X<24),SILVER.shadow)
    return rgb


def head(state,x,y,z):
    X=np.abs(x)
    d=blend(ellipsoid(x,y,z,(0,-27,32),(18,20,18)),ellipsoid(x,y,z,(0,-45,22),(12,14,15)),9)
    d=blend(d,capsule(X,y,z,(0,-33,47),(15,-31,43),5,4.5),2)
    return blend(d,ellipsoid(x,y,z,(0,-15,46),(14,11,10)),3)


def head_marks(state,x,y,z,rgb):
    lid,roar,tar=state
    rgb=tarnish(max(tar,.0),x,y,z,rgb);X=np.abs(x)
    mix(rgb,(z>44)&(X<13)&(y>-26)&(y<-6),SKIN)
    eyes(rgb,(z>36)&(y>-32),x,y,(8,-26.4),(5.2,4.6),(250,226,150),lid,slope=.3,cover=-1.4,pupil=.32,look=.4)
    mix(rgb,(z>50)&(np.hypot(X-4.,y+18)<2.),DARK)
    if roar:
        m=(z>42)&((x/9.5)**2+((y+9.5)/5.6)**2<1);mix(rgb,m,(96,24,40));mix(rgb,m&(np.abs(X-6)<1.8)&(y<-8+(6-X)*.4),(255,250,236))
    else:mix(rgb,(z>44)&(np.abs(y+10.5+.02*x*x)<1.)&(X<9.5),DARK)
    return rgb


def limb(points,k=4.):
    return lambda tar,x,y,z:tube(x,y,z,points,k)


BONES = {
    'torso':Bone((0,10,-16),None,torso,(-62,-62,62,52),tarnish,varies=True),
    'head':Bone((0,-20,22),'torso',head,(-44,-54,56,36),head_marks,layer=26,varies=True),
}
for s in (-1,1):
    f=30 if s<0 else -34
    BONES[f'arm_{s:+d}']=Bone((s*34,-14,10),'torso',limb([(s*34,-14,10,17),(s*50,18,20,14)]),(-44,-30,46,58),tarnish,layer=f,root=22,varies=True)
    BONES[f'fore_{s:+d}']=Bone((s*50,18,20),f'arm_{s:+d}',limb([(s*50,18,20,14),(s*45,48,34,12.5)]),(-34,-24,38,54),tarnish,layer=f+1,root=16,varies=True)
    BONES[f'fist_{s:+d}']=Bone((s*45,48,35),f'fore_{s:+d}',lambda tar,x,y,z,s=s:np.maximum(ellipsoid(x,y,z,(s*45,53,38),(15,11.5,14.5)),y-FLOOR),(-28,-24,30,24),tarnish,layer=f+2,root=9,varies=True)
    g=2 if s<0 else -40
    BONES[f'thigh_{s:+d}']=Bone((s*20,28,-36),'torso',limb([(s*20,28,-36,15),(s*27,46,-24,12)]),(-34,-24,36,42),tarnish,layer=g,root=15,varies=True)
    BONES[f'shank_{s:+d}']=Bone((s*27,46,-24),f'thigh_{s:+d}',limb([(s*27,46,-24,12),(s*27,55,-28,10)]),(-24,-22,26,28),tarnish,layer=g+1,root=12,varies=True)
    BONES[f'foot_{s:+d}']=Bone((s*27,55,-27),f'shank_{s:+d}',lambda tar,x,y,z,s=s:np.maximum(blend(ellipsoid(x,y,z,(s*28,57,-20),(12,7.4,17)),ellipsoid(x,y,z,(s*27,54,-28),(10,9,10)),3),y-FLOOR),(-28,-18,34,18),tarnish,layer=g+2,root=8,varies=True)
PUPPET = Puppet(TARGET_NAME,SILVER,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX,sink=4)
# A knuckle walk: the arm swings with the leg of the other side.
WALKS = {'foot_-1':0.,'fist_+1':.08,'foot_+1':.5,'fist_-1':.58}
RUNS = {'foot_-1':0.,'foot_+1':.10,'fist_-1':.48,'fist_+1':.58}


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    rear: float = 0.
    raise_: float = 0.
    slam: float = 0.
    beat: float = 0.
    sit: float = 0.
    bow: float = 0.
    alert: float = 0.
    hurt: float = 0.
    breath: float = 0.
    lid: int = 0
    roar: bool = False
    tar: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':return Pose(t,breath=math.sin(math.tau*t),lid=1 if .62<t<.70 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.4,1),(1,.7)]),lid=-1,roar=t>.45)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        u=s/A
        # Up, beat, beat, beat, then both fists over the head and down.
        return Pose(rear=track(u,[(0,0),(.26,1),(.90,1.06),(1,0)]) if u<1 else 0.,
                    beat=0. if not .24<u<.70 else (u-.24)/.46,
                    raise_=track(u,[(.62,0),(.86,1),(.92,1),(1,0)]) if u<1 else 0.,
                    slam=track(s,[(0,0),(.92*A,0),(A,1),(B+.04,1),(B+.24,.25),(1,0)]),
                    lid=-1 if .24<u<1.1 else 1 if 1.1<=u<1.3 else 0,roar=.24<u<1.25,impact=0. if s<A else max(0.,1-(s-A)/.24))
    return Pose(hurt=math.sin(math.pi*t),lid=1)


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK;phases=RUNS if p.move>.9 else WALKS
    bx,by=PUPPET.base(view)
    pitch=-34*p.rear+10*p.slam-9*p.hurt-7*p.alert-13*p.sit+p.move*(2.2 if p.move<.9 else 6)*math.sin((2 if p.move<.9 else 1)*wave+.4)
    root=(bx+turn*(-16*p.rear+26*p.slam-9*p.hurt-6*p.sit),
          by+1.3*p.breath-15*p.rear+5*p.slam+17*p.sit+3*p.hurt+p.move*2.2*math.cos((2 if p.move<.9 else 1)*wave))
    goals={}
    for s in (-1,1):
        foot,fist=f'foot_{s:+d}',f'fist_{s:+d}'
        fx,fy=PUPPET.step(view,foot,gait if p.move else None,p.t,phases[foot],ahead=20*p.sit)
        goals[f'thigh_{s:+d}']=(f'shank_{s:+d}',foot,(fx+turn*4*p.slam,fy),None,-8*p.sit)
        hx,hy=PUPPET.step(view,fist,gait if p.move else None,p.t,phases[fist])
        place=(hx+turn*(34*p.slam-5*p.hurt-16*p.sit),hy)
        up=max(p.rear,0.)
        if up>.02:
            # The chest, for the beats, and the air over the head.
            strike=0.
            if p.beat:
                a=p.beat*3*math.pi+(0 if s<0 else math.pi/2)
                strike=max(0.,math.sin(a*2))
            sx,sy=root
            chest=(sx+turn*(33+20*(1-strike))+(s*-5),sy-13-4*strike)
            wide=(sx+turn*12+s*-16,sy-92)
            goal=lerp_tuple(chest,wide,smoothstep(p.raise_))
            place=lerp_tuple(place,goal,smoothstep(up))
        goals[f'arm_{s:+d}']=(f'fore_{s:+d}',fist,place,None,-20*up*(1-p.raise_)+34*p.raise_)
    world=PUPPET.solve(view,root,deg=pitch,goals=goals,
        rot={'head':24*p.rear-8*p.slam-9*p.alert-13*p.hurt+27*p.bow+7*p.sit+1.6*p.breath-10*p.raise_-pitch*.25})
    v={n:p.tar for n in BONES};v['head']=(p.lid,p.roar,p.tar)
    PUPPET.paint(c,view,world,variants=v)
    if p.impact:
        at=lerp_tuple(world['fist_-1'][0],world['fist_+1'][0],.5)
        puffs(c,(at[0],0),p.impact,34,GROUND)
        if p.impact>.6:star(c,'blow',(at[0]+turn*20,GROUND-30),44*(p.impact-.25),'#f4f8ff',9)
    if p.beat:
        for s in (-1,1):
            a=p.beat*3*math.pi+(0 if s<0 else math.pi/2)
            if math.sin(a*2)>.86:star(c,f'beat_{s:+d}',add(world[f'fist_{s:+d}'][0],(turn*12,-9)),12,'#f4f8ff',6)
    return c


def dying(t):
    # It beats its chest once more, sits, and goes black from the front.
    if t<.20:
        u=t/.20
        return standing(Pose(rear=.55*math.sin(math.pi*u),beat=.24+.2*u if .2<u<.8 else 0.,hurt=.35*u,lid=1 if u>.6 else -1,roar=u<.5))
    u=(t-.20)/.80
    sit=smoothstep(u/.24)
    tar=min(5,int(max(0.,(u-.16)/.50)*6))
    # One last look over the shoulder, then the head goes down for good.
    bow=track(u,[(0,.1),(.24,.5),(.44,.35),(.70,1),(1,1)])
    c=standing(Pose(sit=sit,bow=bow,breath=math.sin(u*18)*(1-smoothstep(u/.7)),lid=0 if .28<u<.50 else 1,tar=tar))
    if .10<u<.30:puffs(c,(CX-14,0),1-(u-.10)/.20,40,GROUND)
    if .72<u<.86:star(c,'ting',(CX-34,GROUND-92),15*math.sin(math.pi*(u-.72)/.14)+4,'#f4f8ff',4)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'silver',plan='Quadruped',mass='Heavy',motion='Walk',traits=['gorilla','ape'],preset='silver_elemental_slam',
    look='A silverback gorilla of tarnished silver. Only its back is polished.',
    play='A heavy bruiser. It rears, beats its chest three times and brings both fists down. It tarnishes into a black statue on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
