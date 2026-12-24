"""Iridium, the rock that ended the dinosaurs.

A thin layer of clay that is rich in iridium lies under the whole world, where
an asteroid fell 66 million years ago. The name comes from Iris, for the
rainbow colors of the metal's salts. This small meteorite has a bad temper, a
rainbow sheen, and one attack. On defeat it breaks up and leaves the layer.
"""
from __future__ import annotations

import colorsys
from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, smoothstep
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, carve, ellipsoid, planes
from ._precious_metals import Bone, Puppet, clock, eyes, luma, metadata, mix, publish, scene, star, track

TARGET_NAME = 'iridium_elemental'
FRAME_SIZE = (360, 300)
CX, GROUND = 160., 264.
HOVER = 34.
BODY_BOX = (116, 142, 204, 230)
YAW = 31.
WINDUP, ACTIVE, RECOVERY = .68, .16, .84
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,80),('walk',20,60),('run',16,45),('turnaround',13,40),('notice',10,55),
        ('windup',17,40),('attack_side',42,40),('hit',8,60),('death',38,55),('death_idle',1,200)]
IRIDIUM = Tones(shadow=(26,24,44),base=(56,54,84),light=(98,100,140),stroke=(206,220,255))
INK = Ink(edge=(12,10,24),crease=1.6)
PITS = ((.5,-.5,13),(1.9,.2,12),(-.9,.35,11),(2.9,-.45,14),(-2.1,.1,12),(.15,.75,11),(-1.5,-.75,13),(1.2,-.9,10),(.9,.45,9))


def rock(x,y,z):
    d=ellipsoid(x,y,z,(0,0,0),(41,38,40))+4*np.sin(x*.15+1)*np.sin(y*.17+2)*np.sin(z*.16)
    for a,b,r in PITS:
        # The thumbprints that the air melts into a meteorite.
        c=(43*math.sin(a)*math.cos(b),41*math.sin(b),43*math.cos(a)*math.cos(b))
        d=carve(d,ellipsoid(x,y,z,c,(r,r,r)),3)
    return d


def sheen(x,y,z,rgb,heat=0):
    """Rainbow bands in clean steps, and the cracks that glow with heat."""
    rgb=rgb.copy()
    q=x*.05-y*.055+z*.03+.35*np.sin(x*.09+y*.05)
    hue=np.round(((q*.42+.55)%1)*9)/9
    color=np.array([colorsys.hsv_to_rgb(h,.62,1.) for h in np.linspace(0,1,10)])[np.round(hue*9).astype(int)]*255
    k=((np.sin(q*3.1+1)>.25)*np.clip((luma(rgb)-50)/70,0,1)*.62)[:,None]
    rgb[:]=rgb*(1-k)+color*k
    crack=np.abs(np.sin(x*.075+1.6*np.sin(y*.06+1))+np.sin(y*.085-z*.05))
    if heat:mix(rgb,crack<.10+.09*heat,(255,120,60))
    mix(rgb,crack<.055+.035*heat,(255,240,250) if heat<2 else (255,232,150))
    return rgb


def face_marks(state,x,y,z,rgb):
    lid,heat=state
    rgb=sheen(x,y,z,rgb,heat)
    eyes(rgb,(z>18)&(np.abs(x)<30),x,y,(14,-3),(9.,8.4),(255,250,255),lid,slope=.45,cover=-1.5,pupil=.32)
    return rgb


def chip(r,seed):
    faces=[((1,.3,0),r),((-1,.2,.3),r*(.8+.1*seed)),((0,-1,.3),r),((.2,1,0),r*.9),((0,.2,1),r),((.1,0,-1),r)]
    return lambda x,y,z:planes(x,y,z,faces,1.5)


CHIPS = ((-46,-34,-20,6),(44,-42,-10,5),(-52,8,-26,4.4),(30,-56,-24,4))
# The rock's center is the figure's origin. It hovers over the floor.
BONES = {'rock':Bone((0,0,0),None,lambda s,x,y,z:rock(x,y,z),(-54,-54,54,54),face_marks,varies=True)}
for j,(x,y,z,r) in enumerate(CHIPS):
    BONES[f'chip_{j}']=Bone((x,y,z),'rock',lambda a,b,c,x=x,y=y,z=z,r=r,j=j:chip(r,j)(a-x,b-y,c-z),(-r*2.4,-r*2.4,r*2.4,r*2.4),
                            lambda a,b,c,rgb:sheen(a,b,c,rgb),layer=-20 if z<-15 else 30)
PUPPET = Puppet(TARGET_NAME,IRIDIUM,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    rise: float = 0.
    drop: float = 0.
    ahead: float = 0.
    tilt: float = 0.
    alert: float = 0.
    hurt: float = 0.
    lid: int = 0
    heat: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':return Pose(t,lid=1 if .70<t<.78 else 0)
    if row in ('walk','run'):
        k=.62 if row=='walk' else 1.
        return Pose(t,move=k,tilt=13*k)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.4,1),(1,.6)]),lid=-1)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        fall=max(0.,min(1.,(s-(A-.085))/.085))
        # It climbs, hangs for a moment, and comes down all at once.
        return Pose(t=0.,rise=track(s,[(0,0),(.66*A,1),(A-.085,1.05)])*(s<A-.085)+(1.05*(1-fall*fall) if A-.085<=s<=A else 0.),
                    drop=track(s,[(A,1),(B+.06,1),(B+.30,.0)]) if s>=A else 0.,
                    ahead=track(s,[(0,0),(.66*A,-.25),(A-.085,-.25),(A,1),(B+.10,1),(1,0)]),
                    tilt=track(s,[(0,0),(.6*A,-20),(A-.085,-24),(A,14),(B+.05,8),(B+.3,-4),(1,0)]),
                    lid=-1 if A-.09<s<A+.02 else 1 if A+.02<=s<B+.12 else 0,heat=0 if s<.3*A or s>B+.16 else 1 if s<.66*A or s>B else 2,
                    impact=0. if s<A else max(0.,1-(s-A)/.30))
    return Pose(hurt=math.sin(math.pi*t),lid=1)


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    axis=(BODY_BOX[0]+BODY_BOX[2])/2
    wave=math.tau*p.t
    float_=(1-p.drop)*(1-min(1.,p.rise))*(3.4 if not p.move else 2.2)*math.sin(wave)
    root=(axis+(CX-axis)*turn+turn*(58*p.ahead-10*p.hurt),
          GROUND-HOVER-42+float_-74*p.rise+HOVER*p.drop-9*p.alert)
    deg=p.tilt-13*p.hurt-7*p.alert+2.2*math.sin(wave+1.)*(1-p.drop)
    shift,rot={},{}
    for j in range(len(CHIPS)):
        # The chips are caught in its pull. They lag, and they bunch before the fall.
        a=wave+1.7*j
        shift[f'chip_{j}']=((4*math.sin(a)-13*p.move-9*p.ahead*(p.rise>.2)+(8 if j%2 else -8)*p.drop),
                           4*math.cos(a)+20*p.rise*(j%2)-26*p.drop*(1-.2*j)-6*p.hurt)
        rot[f'chip_{j}']=16*math.sin(a+.5)+30*p.rise
    world=PUPPET.solve(view,root,deg=deg,shift=shift,rot=rot)
    PUPPET.paint(c,view,world,variants={'rock':(p.lid,p.heat)})
    if p.impact:
        puffs(c,(root[0],0),p.impact,40,GROUND)
        if p.impact>.72:
            for side in (-1,1):star(c,f'spark_{side:+d}',(root[0]+side*52,GROUND-9),26*(p.impact-.4),'#fff0f8',7)
    return c


# The break: each piece is the part of the rock that is nearest to its seed.
SEEDS = ((-18,-20,8),(16,-22,10),(0,2,24),(-26,12,4),(26,8,2),(-6,26,10),(10,-4,-24),(-14,-6,-26))
REST = ((-74,-28),(66,36),(4,8),(-46,-100),(44,82),(-14,176),(94,-60),(-100,48))


def piece(j):
    sx,sy,sz=SEEDS[j]
    def field(x,y,z):
        X,Y,Z=x+sx,y+sy,z+sz
        d=rock(X,Y,Z)
        for i,(a,b,c) in enumerate(SEEDS):
            if i!=j:
                n=(a-sx,b-sy,c-sz);l=math.hypot(*n)
                d=np.maximum(d,(x*n[0]+y*n[1]+z*n[2])/l-l/2+.8)
        return d
    return field


def strata(k):
    """The layer: a thin dark band in the ground, with a rainbow in it."""
    def field(x,y,z):
        lip=1.6*np.sin(x*.12)+1.1*np.sin(x*.31+1)
        return np.maximum(np.maximum(np.abs(y+3)-3.6-.35*lip,np.abs(x)-112*k-2*lip),np.abs(z)-14)*.8
    def marks(x,y,z,rgb):
        rgb=rgb.copy()
        hue=np.clip(((x/112)+1)/2,0,.999)
        color=np.array([colorsys.hsv_to_rgb(h,.55,1.) for h in np.linspace(0,.86,9)])[(hue*9).astype(int)]*255
        band=np.abs(y+3.2-.5*np.sin(x*.12))<1.1
        rgb[band]=color[band]
        return rgb
    return field,marks


def dying(t):
    if t<.24:
        u=t/.24
        return standing(Pose(t=0.,hurt=.35*u,lid=-1,heat=1 if u<.5 else 2,alert=.25*math.sin(u*math.tau*4)*u))
    c=scene(sys.modules[__name__]);view=PUPPET.view();x,_=PUPPET.base(view)
    y=GROUND-HOVER-42
    band=smoothstep((t-.55)/.30)
    if band>.02:
        field,marks=strata(max(.08,round(band,3)))
        cast(c,PUPPET.view(0.),'layer',field,(-130,-22,130,18),(x+4,GROUND-1),0.,tones=IRIDIUM,key=('layer',round(band,3)),decal=marks)
    u=(t-.24)/.76
    for j in range(len(SEEDS)):
        side,spin=REST[j]
        span=.34+.03*(j%4)
        f=min(1.,u/span)
        start=add((x,y),view.project(*SEEDS[j]))
        rest=GROUND-9-3*(j%3)
        px=lerp(start[0],x+side,1-(1-f)**1.6)
        py=lerp(start[1],rest,f*f)-30*math.sin(math.pi*f)*(1-.05*j)
        v=(u-span)/.12
        if 0<v<1:py-=7*math.sin(math.pi*v)
        # The pieces are used up: they turn to dust, and the dust is the layer.
        size=1-.74*smoothstep((u-.42-.02*j)/.30)
        cooled=0 if u>.4 else 1
        q=round(size,2)
        cast(c,view,f'piece_{j}',lambda a,b,d,q=q,j=j:piece(j)(a/q,b/q,d/q)*q,(-44*q,-44*q,44*q,44*q),(px,py),spin*(f+.1*min(1.,max(0.,v))),
             tones=IRIDIUM,key=('piece',j,q,cooled),
             decal=lambda a,b,d,rgb,q=q,j=j,h=cooled:sheen(a/q+SEEDS[j][0],b/q+SEEDS[j][1],d/q+SEEDS[j][2],rgb,h))
    if u<.16:star(c,'flash',(x,y),86*(1-u/.16)**.6,'#fff0f8',10)
    puffs(c,(x+4,0),1-min(1.,max(0.,(u-.32)/.34)) if u>.32 else 0.,46,GROUND,color=(120,112,142))
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'iridium',plan='Orb',mass='Heavy',motion='Fly',traits=['meteorite','floating'],preset='iridium_elemental_impact',
    look='A small scowling meteorite with thumbprint pits and a rainbow sheen. Chips of rock hang in its pull.',
    play='A floating rock. It climbs, hangs for a moment and falls on its target. It breaks into a thin rainbow layer on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE)


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
