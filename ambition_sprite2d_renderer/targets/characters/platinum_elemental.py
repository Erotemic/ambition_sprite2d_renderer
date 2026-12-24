"""Platinum, the cat-alyst.

A catalyst makes other things react and is not used up. This cat does not
fight. It strolls, and it rubs on what it likes. It cannot be used up, so its
defeat is a performance: it flops over, looks to see who is watching, gets up,
and sits down with its back to the player.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, metadata, mix, publish, scene, star, track, tube

TARGET_NAME = 'platinum_elemental'
FRAME_SIZE = (360, 240)
CX, GROUND = 166., 206.
BODY_BOX = (112, 98, 220, 209)
YAW = 60.
ROWS = [('idle',32,85),('walk',24,55),('run',14,48),('turnaround',13,38),('notice',10,60),
        ('catalyze',30,60),('hit',8,60),('death',60,62),('death_idle',24,85)]
WALK, RUN = Gait(stride=26.,stance=.64,lift=8.), Gait(stride=44.,stance=.46,lift=14.)
PLATINUM = Tones(shadow=(112,116,150),base=(184,190,210),light=(230,234,244),stroke=(255,255,255))
INK = Ink(edge=(44,40,60),crease=1.5)
SKY, HORIZON, WARM, PINK, IRIS = (236,242,252), (82,84,122), (214,206,214), (232,176,190), (120,226,190)
COLLAR, COMB = (64,60,92), (255,190,70)


def polish(x,y,z,rgb):
    """Polished metal: a bright sky, a hard horizon and a warm floor."""
    wave=2.6*np.sin(z*.13)+1.6*np.sin(z*.31+x*.1)
    t=y-2+wave;q=y*.75+z*.65
    on=(y>-14)&(z<34)
    mix(rgb,on&(t<-6),SKY);mix(rgb,on&(np.abs(t-1.5)<2.6),HORIZON);mix(rgb,on&(t>4.1)&(t<13),WARM)
    mix(rgb,on&((q+10)%52<5)&(t<-1),PLATINUM.stroke)


def body(x,y,z):
    d=blend(tube(x,y,z,[(0,8,-26,16),(0,6,22,14.5)]),ellipsoid(x,y,z,(0,4,24),(15,19,14)),8)
    d=blend(d,ellipsoid(np.abs(x),y,z,(9,14,-28),(10,17,16)),5)
    return blend(d,tube(x,y,z,[(0,-2,28,11),(0,-20,35,10)]),6)


def body_marks(x,y,z,rgb):
    rgb=rgb.copy();polish(x,y,z,rgb)
    # The honeycomb of a catalytic converter, worn as a collar.
    v=(y+13)+(z-32)*.35
    collar=(np.abs(v)<4.8)&(np.hypot(x,z-32)<17)
    mix(rgb,collar,COLLAR);mix(rgb,collar&(np.hypot((np.arctan2(x,z-32)*11)%6-3,v)<1.9),COMB)
    return rgb


def head(lid,x,y,z):
    X=np.abs(x)
    d=blend(ellipsoid(x,y,z,(0,-34,42),(20,16.5,16)),ellipsoid(x,y,z,(0,-28,56),(8.5,6.5,6)),4)
    return blend(d,np.maximum(tube(X,y,z,[(11,-42,38,8.5),(16,-64,35,1.2)]),-(z-33)),2)


def head_marks(lid,x,y,z,rgb):
    rgb=rgb.copy();X=np.abs(x)
    mix(rgb,(np.abs(x*.8+y+52+z*.2)<2.2)&(y>-50),PLATINUM.stroke)
    f=(z>43)&(y>-54)&(y<-20);u,v=X-8.6,y+36
    if lid==1:mix(rgb,f&(np.abs(v-1+.07*u*u)<1.1)&(np.abs(u)<6.4),DARK)
    else:
        mix(rgb,f&((u/6.6)**2+(v/5.4)**2<1),DARK)
        i=f&((u/5.2)**2+(v/4.1)**2<1)&(v>(-.6 if lid==0 else -9))
        mix(rgb,i,IRIS);mix(rgb,i&(np.abs(u+.3)<(1.2 if lid==0 else 2.3)),DARK)
    mix(rgb,(z>56)&(np.abs(y+30.5)+X*.9<2.8)&(y>-32.5),(238,150,160))
    mix(rgb,(z>54)&(np.abs(y+25.2+.10*(X-3.4)**2)<.75)&(X<6),DARK)
    mix(rgb,(z>34)&(y<-44)&(np.abs(X-12-(-44-y)*.22)<3.4-(-44-y)*.15),PINK)
    return rgb


def rings(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.abs(((y+z*.4)%17)-8)<1.6,(120,124,160));return rgb


def plain(x,y,z,rgb):
    return rgb


BONES = {
    'body':Bone((0,6,-4),None,body,(-58,-48,62,40),body_marks),
    'head':Bone((0,-22,37),'body',head,(-34,-52,38,24),head_marks,layer=16,varies=True),
    'tail_0':Bone((0,2,-40),'body',lambda x,y,z:tube(x,y,z,[(0,2,-38,6.4),(0,2,-54,6.1),(0,-10,-65,5.8)]),(-40,-28,18,18),rings,layer=-12,root=8),
    'tail_1':Bone((0,-10,-65),'tail_0',lambda x,y,z:tube(x,y,z,[(0,-10,-65,5.8),(0,-28,-67,5.4),(0,-42,-61,5.)]),(-22,-46,24,14),rings,layer=-11,root=7),
    'tail_2':Bone((0,-42,-61),'tail_1',lambda x,y,z:tube(x,y,z,[(0,-42,-61,5.),(0,-56,-58,4.5),(0,-66,-66,3.6)]),(-24,-38,22,14),rings,layer=-10,root=6),
}
for s in (-1,1):
    f=10 if s<0 else -14
    BONES[f'arm_{s:+d}']=Bone((s*8,14,25),'body',lambda x,y,z,s=s:tube(x,y,z,[(s*8,14,25,7.6),(s*8,36,24,5.6)]),(-16,-14,18,34),plain,layer=f,root=12)
    BONES[f'wrist_{s:+d}']=Bone((s*8,36,24),f'arm_{s:+d}',lambda x,y,z,s=s:tube(x,y,z,[(s*8,36,24,5.6),(s*8,55,28,5.3)]),(-14,-12,18,30),plain,layer=f+1,root=8)
    BONES[f'paw_{s:+d}']=Bone((s*8,55,28),f'wrist_{s:+d}',lambda x,y,z,s=s:np.maximum(blend(ellipsoid(x,y,z,(s*8,58,32),(6.4,4.8,8.6)),ellipsoid(x,y,z,(s*8,55,28),(5.6,5.6,5.6)),2),y-FLOOR),(-16,-12,20,14),plain,layer=f+2,root=6)
    g=6 if s<0 else -20
    BONES[f'thigh_{s:+d}']=Bone((s*11,20,-26),'body',lambda x,y,z,s=s:tube(x,y,z,[(s*11,20,-26,10),(s*12,39,-38,5.8)]),(-28,-16,20,32),plain,layer=g,root=13)
    BONES[f'hock_{s:+d}']=Bone((s*12,39,-38),f'thigh_{s:+d}',lambda x,y,z,s=s:tube(x,y,z,[(s*12,39,-38,5.8),(s*12,55,-33,5.3)]),(-14,-12,18,28),plain,layer=g+1,root=8)
    BONES[f'hind_{s:+d}']=Bone((s*12,55,-33),f'hock_{s:+d}',lambda x,y,z,s=s:np.maximum(blend(ellipsoid(x,y,z,(s*12,58,-29),(6.4,4.8,8.6)),ellipsoid(x,y,z,(s*12,55,-33),(5.6,5.6,5.6)),2),y-FLOOR),(-16,-12,20,14),plain,layer=g+2,root=6)
PUPPET = Puppet(TARGET_NAME,PLATINUM,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX)
WALKS = {'hind_-1':0.,'paw_-1':.25,'hind_+1':.5,'paw_+1':.75}
RUNS = {'hind_-1':0.,'hind_+1':.09,'paw_-1':.5,'paw_+1':.59}


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    rub: float = 0.
    flop: float = 0.
    shake: float = 0.
    crouch: float = 0.
    alert: float = 0.
    hurt: float = 0.
    breath: float = 0.
    tail: float = 1.
    lid: int = 0


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':
        # Slow blinks are a compliment from a cat.
        return Pose(t,breath=math.sin(math.tau*t),lid=1 if .55<t<.68 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.4,1),(1,.6)]),lid=-1,tail=1.6)
    if row=='catalyze':return Pose(t,rub=track(t,[(0,0),(.25,1),(.75,1),(1,0)]),lid=1 if .16<t<.84 else 0,tail=1.5)
    return Pose(hurt=math.sin(math.pi*t),lid=1)


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK;phases=RUNS if p.move>.9 else WALKS
    bx,by=PUPPET.base(view)
    gallop=p.move>.9
    down=p.flop
    root=(bx+turn*(8*p.rub*math.sin(wave*2)-8*p.hurt+3*p.shake),
          by+.9*p.breath+p.move*(1.4*math.cos(2*wave) if not gallop else -7*max(0.,math.sin(wave+.5)))-3*p.alert+29*down+10*p.crouch+2*p.hurt)
    goals={}
    for s in (-1,1):
        for first,mid,end in ((f'arm_{s:+d}',f'wrist_{s:+d}',f'paw_{s:+d}'),(f'thigh_{s:+d}',f'hock_{s:+d}',f'hind_{s:+d}')):
            x,y=PUPPET.step(view,end,gait if p.move else None,p.t,phases[end])
            fore=end.startswith('paw')
            if down:
                # On its side, with the legs out toward the viewer's left and right.
                x+=turn*(39 if fore else 42)*down;y-=(4 if s<0 else 12)*down
            goals[first]=(mid,end,(x,y),None,(-14*down if fore else -8*down))
    lash=p.tail*math.sin(wave*(1 if not p.move else 1)+.3)
    world=PUPPET.solve(view,root,deg=-7*p.rub-6*p.hurt-3*p.alert+(5*math.sin(wave) if gallop else 0)+4*down,goals=goals,
        rot={'head':-9*p.alert-10*p.hurt+p.rub*(-12+9*math.sin(wave*2))+1.8*p.breath+22*down+10*p.crouch+13*p.shake,
             'tail_0':7*lash-10*p.move+(-28*p.rub)+(-64*down)+20*p.hurt,'tail_1':11*math.sin(wave-.5)*p.tail-8*p.move-10*p.alert+(-14*down),
             'tail_2':17*math.sin(wave-1.3)*p.tail+(-10*down)})
    PUPPET.paint(c,view,world,variants={'head':p.lid})
    if p.rub>.35:
        # What a catalyst does: rings go out, and the cat stays the same.
        for j in range(3):
            f=(p.t*2+j/3)%1.;r=round(20+52*f)
            if f<.9:
                with c.part(f'ring_{j}',at=(root[0]+turn*6,root[1]-6),key=('ring',r)):
                    c.line([(r*math.cos(a),.62*r*math.sin(a)) for a in np.linspace(0,math.tau,49)],(255,196,84,round(235*(1-f)**.6)),2.6*(1-.6*f)+.6)
    return c


def seated(x,y,z):
    """A cat that ignores you, from behind."""
    X=np.abs(x)
    d=blend(ellipsoid(x,y,z,(0,34,0),(25,28,22)),ellipsoid(x,y,z,(0,4,6),(15,24,15)),12)
    d=blend(d,ellipsoid(X,y,z,(19,48,4),(11,14,17)),5)
    h=ellipsoid(x,y,z,(0,-28,10),(20,17,16))
    h=blend(h,np.maximum(tube(X,y,z,[(11,-37,10,8.5),(16,-59,10,1.2)]),(z-15)),2)
    return np.maximum(np.minimum(blend(d,tube(x,y,z,[(0,-8,8,10),(0,-18,9,9)]),5),h),y-FLOOR)


def seated_marks(x,y,z,rgb):
    rgb=rgb.copy()
    t=y-34+2.4*np.sin(x*.17+1)+1.4*np.sin(x*.4)
    on=(y>-6)
    mix(rgb,on&(t<-9)&(((x*.8+y*.7)+8)%40<6),PLATINUM.stroke)
    mix(rgb,on&(np.abs(t)<2.5),HORIZON);mix(rgb,on&(t>2.5)&(t<11),WARM)
    collar=np.abs(y+13)<4.6;mix(rgb,collar&(np.hypot(x,z-8)<18),COLLAR)
    mix(rgb,collar&(np.hypot(x,z-8)<18)&(np.hypot((x%7)-3.5,y+13)<2.),COMB)
    mix(rgb,(np.abs(x*.7+y+33)<2.2)&(y<-20),PLATINUM.stroke)
    return rgb


def ignoring(t,*,look=0.):
    c=scene(sys.modules[__name__])
    view=PUPPET.view(180.)
    x,_=PUPPET.base(PUPPET.view());y=GROUND-61
    wave=math.tau*t
    # The tail lies on the floor and only its tip answers.
    base=(x+15,GROUND-9)
    a=add(base,(24,2));tip=5+9*max(0.,math.sin(wave))
    q=round(tip)
    with c.part('tail',at=base,key=('curl',q)):
        pts=[(0,0),(14,3),(28,2),(39,-3),(46,-9-q*.5),(48,-16-q)]
        dense=[(pts[int(k)][0]+(pts[min(5,int(k)+1)][0]-pts[int(k)][0])*(k%1),pts[int(k)][1]+(pts[min(5,int(k)+1)][1]-pts[int(k)][1])*(k%1)) for k in np.linspace(0,5,26)]
        c.line(dense,'#2c283c',14.4);c.line(dense,'#d4d9e6',10.6);c.line([(u-.5,v-1.8) for u,v in dense],'#f4f6fb',4.)
        for k in (9,15,21):c.line([(dense[k][0],dense[k][1]-5),(dense[k][0]+1.5,dense[k][1]+5)],'#787ca0',2.4)
    cast(c,view,'body',seated,(-46,-78,46,76),(x,y),0.,tones=PLATINUM,key=('seated',),decal=seated_marks)
    return c


def dying(t):
    # The flop, the peek, and the exit.
    if t<.14:
        u=t/.14
        return standing(Pose(hurt=math.sin(math.pi*min(1.,u*1.5))*.9,alert=.4*u,lid=1,tail=.3))
    if t<.66:
        u=(t-.14)/.52
        flop=track(u,[(0,0),(.05,-.12),(.17,1.05),(.22,.94),(.27,1),(.86,1),(1,0)])
        lid=1 if u<.50 else 0 if u<.60 else 1 if u<.70 else -1
        c=standing(Pose(t=(u*1.2)%1.,flop=flop,lid=lid,tail=.25 if u<.45 else .9,
                        shake=math.sin(u*150)*(1 if .88<u<.98 else 0)))
        if .15<u<.30:puffs(c,(CX,0),1-(u-.15)/.15,60,GROUND,color=(226,228,238))
        return c
    if t<.76:
        u=(t-.66)/.10
        # It gets up, shakes, and gathers itself.
        return standing(Pose(crouch=track(u,[(0,0),(.45,0),(1,1)]),shake=math.sin(u*40)*(u<.5),lid=0,tail=1.3))
    c=ignoring((t-.76)/.24)
    u=(t-.76)/.24
    if u<.4:puffs(c,(CX-4,0),1-u/.4,36,GROUND,color=(226,228,238))
    if .45<u<.8:star(c,'gleam',(CX-24,GROUND-96),13*math.sin(math.pi*(u-.45)/.35)+3,'#ffffff',4)
    return c


def render_frame(row,i,n):
    if row=='death':return dying(clock(row,i,n)).finish()
    if row=='death_idle':return ignoring(clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'platinum',plan='Quadruped',mass='Light',motion='Walk',traits=['cat','catalyst'],preset='peaceful',
    look='A slinky cat of polished platinum. Its collar has the honeycomb of a catalytic converter.',
    play='It does not fight. It strolls among other elementals and rubs on them. It is never used up: on defeat it sits down and ignores you.')


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
