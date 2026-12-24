"""Palladium, the owl of Pallas.

Palladium is named after the asteroid Pallas, and so after Pallas Athena, whose
bird is the owl. The metal takes up hundreds of times its own volume of
hydrogen, and it swells. This owl does the same: it fills itself and bounces
its target away. On defeat it swells too far, and the gas comes out.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid
from ._precious_metals import FLOOR, Bone, Puppet, ball, clock, eyes, metadata, mix, publish, scene, star, track, tube

TARGET_NAME = 'palladium_elemental'
FRAME_SIZE = (380, 300)
CX, GROUND = 170., 262.
BODY_BOX = (122, 134, 218, 265)
YAW = 36.
WINDUP, ACTIVE, RECOVERY = .60, .18, .76
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,85),('walk',20,60),('run',16,45),('turnaround',13,40),('notice',10,55),
        ('windup',15,40),('attack_side',38,40),('hit',8,60),('death',48,50),('death_idle',1,200)]
WALK, RUN = Gait(stride=18.,stance=.66,lift=8.), Gait(stride=28.,stance=.56,lift=13.)
PALLADIUM = Tones(shadow=(104,132,148),base=(174,200,204),light=(224,240,236),stroke=(255,255,255))
BRONZE = Tones(shadow=(92,58,48),base=(168,112,72),light=(222,170,112),stroke=(255,236,190))
INK = Ink(edge=(26,40,54),crease=1.5)
BEAK = (236,150,48)


def body(s,x,y,z):
    x,y,z=x/s,20+(y-20)/s,-2+(z+2)/s
    d=ellipsoid(x,y,z,(0,20,-2),(41,38,36))
    return blend(d,ellipsoid(x,y,z,(0,-14,2),(29,20,25)),10)*s


def body_marks(s,x,y,z,rgb):
    x,y,z=x/s,20+(y-20)/s,-2+(z+2)/s
    rgb=rgb.copy();X=np.abs(x)
    q=x*.8+y*.7;mix(rgb,(y>-8)&((q+6)%38<6),PALLADIUM.stroke)
    row=np.floor((y+2)/9.5);u=((x+(row%2)*6)%12)-6;v=(y+2)%9.5
    mix(rgb,(z>4)&(y>-2)&(X<34)&(y<50)&(np.abs(np.hypot(u,v-1.5)-5.4)<.75)&(v>2),PALLADIUM.shadow)
    return rgb


def head(lid,x,y,z):
    d=ellipsoid(x,y,z,(0,-26,2),(31,26,27))
    return np.minimum(d,tube(x,y,z,[(0,-24,28,5),(0,-15,36,3.6),(0,-9,35,1)],1))


def head_marks(lid,x,y,z,rgb):
    rgb=rgb.copy();X=np.abs(x)
    front=(z>12)&(y>-46)&(y<-8)
    mix(rgb,front&(np.hypot(X-13,y+24)<13),PALLADIUM.stroke)
    eyes(rgb,front,x,y,(13,-24),(10.5,10.5),(255,170,40),lid,slope=.3,cover=-5.,pupil=.42)
    mix(rgb,(z>27)&(X<6)&(y>-24)&(y<-6),BEAK)
    return rgb


def helmet(x,y,z):
    shell=ellipsoid(x,y,z,(0,-28,2),(34,29,30))
    d=np.minimum(np.maximum(shell,y+34),np.maximum(shell,np.maximum(np.abs(x)-3.4,np.maximum(y+15,24-z))))
    crest=np.maximum(np.abs(x)-3.4,np.abs(np.hypot(y+34,(z+4)*.8)-31)-8)
    return np.minimum(d,np.maximum(crest,y+36))


def helmet_marks(x,y,z,rgb):
    rgb=rgb.copy()
    crest=np.hypot(y+34,(z+4)*.8)
    mix(rgb,(y<-40)&(crest>25)&(np.abs(np.sin(np.arctan2(y+34,z+4)*17))<.22),BRONZE.shadow)
    return rgb


def wing(side):
    return lambda x,y,z:ellipsoid(x,y,z,(side*38,20,-4),(9,31,24))


def wing_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.abs(((y*.7+z*.8)%11)-5.5)<.7,PALLADIUM.shadow);return rgb


def foot(side):
    def field(x,y,z):
        d=None
        for a in (-8,0,8):
            v=capsule(x,y,z,(side*17,56,16),(side*17+a,59,31),5,3.6);d=v if d is None else np.minimum(d,v)
        return np.maximum(blend(d,capsule(x,y,z,(side*17,44,12),(side*17,56,16),5,5),2),y-FLOOR)
    return field


def orange(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.ones(len(x),bool),BEAK);mix(rgb,y>58.5,(176,92,40));return rgb


BONES = {
    'body':Bone((0,20,-2),None,body,(-72,-84,72,64),body_marks,varies=True),
    'tail':Bone((0,40,-28),'body',lambda x,y,z:tube(x,y,z,[(0,40,-28,14),(0,50,-52,9),(0,54,-62,6)]),(-52,-24,30,30),layer=-30,root=10),
    'head':Bone((0,-10,2),'body',head,(-46,-52,56,28),head_marks,layer=12,root=0,varies=True),
    'helmet':Bone((0,-34,2),'head',helmet,(-48,-48,50,28),helmet_marks,layer=22,tones=BRONZE),
}
for side in (-1,1):
    BONES[f'wing_{side:+d}']=Bone((side*36,-6,-2),'body',wing(side),(-40,-20,40,66),wing_marks,layer=8 if side<0 else 0)
    BONES[f'foot_{side:+d}']=Bone((side*17,54,14),None,foot(side),(-26,-20,32,18),orange,layer=-46)
PUPPET = Puppet(TARGET_NAME,PALLADIUM,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX,sink=2)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    swell: float = 0.
    ahead: float = 0.
    hop: float = 0.
    flap: float = 0.
    crouch: float = 0.
    alert: float = 0.
    hurt: float = 0.
    breath: float = 0.
    look: float = 0.
    lid: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':
        # An owl keeps still. Then its head goes round on its own.
        return Pose(t,breath=math.sin(math.tau*t),look=track(t,[(0,0),(.30,0),(.40,1),(.60,1),(.70,0),(1,0)]),lid=1 if .34<t<.40 or .64<t<.70 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.,flap=.15 if row=='walk' else .5+.3*math.sin(2*math.tau*t))
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.35,1),(1,.7)]),swell=track(t,[(0,0),(.4,.35),(1,.15)]),flap=track(t,[(0,0),(.35,.8),(1,.2)]),lid=-1)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        return Pose(swell=track(s,[(0,0),(.35*A,.45),(.42*A,.38),(.80*A,1),(A,1.05),(B,.7),(B+.12,-.10),(B+.25,.08),(1,0)]),
                    ahead=track(s,[(0,0),(.8*A,-.28),(A-.06,-.28),(A,1),(B,1),(1,0)]),
                    hop=math.sin(math.pi*max(0.,min(1.,(s-(A-.06))/(B+.04-(A-.06))))),
                    flap=track(s,[(0,0),(.8*A,.75),(A-.05,.6),(A,1.3),(B,1.1),(B+.2,.1),(1,0)]),
                    crouch=track(s,[(0,0),(.8*A,1),(A-.05,1.1),(A,0),(B+.05,.7),(1,0)]),lid=-1 if .3*A<s<B else 1 if B<=s<B+.12 else 0,
                    impact=0. if s<A else max(0.,1-(s-A)/.22))
    return Pose(hurt=math.sin(math.pi*t),flap=.7*math.sin(math.pi*t),lid=1)


def size_of(swell):
    return round((1+.27*swell)*25)/25


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK
    s=size_of(p.swell);more=s-1
    bx,by=PUPPET.base(view)
    waddle=7*p.move*math.sin(wave)
    root=(bx+turn*(52*p.ahead-8*p.hurt),
          by+1.1*p.breath-36*more+5*p.crouch-27*p.hop-5*p.alert+p.move*2.*math.cos(2*wave)+3*p.hurt)
    # The gas pushes the head up and the wings out.
    shift={'head':(0,-34*more-1.0*p.breath),'wing_-1':(-26*more,0),'wing_+1':(26*more,0),'tail':(-24*more,4*more)}
    rot={'head':-waddle/max(.3,abs(turn))*.8*(1 if turn>=0 else -1)-9*p.alert-10*p.hurt+6*p.look+3*p.crouch,
         'helmet':-4*p.alert-7*p.hurt+3*p.look+2*p.move*math.sin(2*wave+.7),
         'wing_-1':34*p.flap+3*p.breath,'wing_+1':-34*p.flap-3*p.breath,'tail':-8*p.flap}
    world=PUPPET.solve(view,root,deg=-7*p.crouch+11*p.ahead-8*p.hurt+waddle/max(.3,abs(turn))*(1 if turn>=0 else -1)*.6,rot=rot,shift=shift)
    for side in (-1,1):
        n=f'foot_{side:+d}'
        x,y=PUPPET.step(view,n,gait if p.move else None,p.t,0. if side<0 else .5)
        world[n]=(x+turn*52*p.ahead*(p.ahead>0),y-24*p.hop),turn*(24*p.hop)
    PUPPET.paint(c,view,world,variants={'body':s,'head':p.lid})
    if p.impact>.35:
        for j in range(5):
            # Gas leaves in front of the bounce.
            a=-50+25*j;r=30*(1-p.impact)+58
            ball(c,f'gas_{j}',add(world['body'][0],rotate_point((turn*r,0),turn*a)),9*p.impact,'#f2faf6','#5c7686')
    return c


def owl(x,y,z):
    d=np.minimum(body(1.,x,y,z),head(0,x,y,z))
    for side in (-1,1):d=np.minimum(d,np.minimum(wing(side)(x,y,z),foot(side)(x,y,z)))
    return np.minimum(d,BONES['tail'].field(x,y,z))


def owl_marks(lid,feet=True):
    def marks(x,y,z,rgb):
        rgb=np.where((y<-8)[:,None],head_marks(lid,x,y,z,rgb),body_marks(1.,x,y,z,rgb))
        side=ellipsoid(np.abs(x),y,z,(38,20,-4),(9,31,24))<.5
        rgb=np.where(side[:,None],wing_marks(x,y,z,rgb),rgb)
        mix(rgb,(y>50)&(z>10),BEAK)
        return rgb
    return marks


def flight(u):
    """The way of a balloon that somebody let go."""
    a=u*math.tau*1.25
    fade=1-.35*u
    return 92*math.sin(a)*fade, -62-56*math.sin(a*.73+.4)*math.sin(math.pi*min(1.,.12+u*.95))+34*u


def dying(t):
    if t<.26:
        u=t/.26
        # It takes in more and more, and it knows.
        s=.25+1.35*smoothstep(u)+.10*math.sin(u*math.tau*5)*u
        return standing(Pose(swell=s,flap=.5+.9*u,alert=.5*u,lid=-1))
    c=scene(sys.modules[__name__]);view=PUPPET.view();x,by=PUPPET.base(view)
    if t<.72:
        u=(t-.26)/.46
        dx,dy=flight(u);ex,ey=flight(min(1.,u+.02))
        q=round(lerp(1.02,.62,u),2)
        at=(x+dx,by+dy)
        angle=math.degrees(math.atan2(ey-dy,ex-dx))
        cast(c,view,'owl',lambda a,b,d:owl(a/q,b/q,d/q)*q,(-74*q,-64*q,74*q,70*q),at,angle+90,tones=PALLADIUM,key=('owl',q),
             decal=lambda a,b,d,rgb:owl_marks(-1)(a/q,b/q,d/q,rgb))
        for j in range(8):
            # The gas is the engine. It leaves a train of puffs.
            v=u-.025*(j+1)
            if v>0:
                gx,gy=flight(v);ball(c,f'gas_{j}',(x+gx+3*math.sin(9*j),by+gy+20*q),9.5-.9*j,'#f2faf6','#5c7686')
    else:
        u=(t-.72)/.28
        dx,dy=flight(1.)
        fall=min(1.,u/.22);limp=smoothstep((u-.12)/.22)
        k=lerp(.62,.17,limp);wide=lerp(.62,.92,limp)
        def back(a,b,d):return a/wide,FLOOR-(FLOOR-b)/k,d/wide
        cast(c,view,'owl',lambda a,b,d:np.maximum(owl(*back(a,b,d))*k*.9,b-FLOOR),(-92,FLOOR-130*k-8,92,FLOOR+22),
             (x+dx*(1-.6*fall)-6,by+(dy-18)*(1-fall*fall)),0.,tones=PALLADIUM,key=('limp',round(k,3)),
             decal=lambda a,b,d,rgb:owl_marks(2)(*back(a,b,d),rgb))
        if fall>=1:c.align_ground(GROUND+3)
        puffs(c,(x,0),1-min(1.,max(0.,(u-.2)/.3)) if u>.2 else 0.,44,GROUND,color=(226,238,234))
    # The helmet comes off with the first jump, falls, and rings on the floor.
    u=(t-.26)/.74
    f=min(1.,u/.30)
    hx=lerp(0,-66,f);hy=lerp(-64,FLOOR-14,f*f)-70*math.sin(math.pi*f)
    ring=max(0.,1-(u-.30)/.34)*(u>.30)
    turn_=-250*f-0+13*ring*math.sin(u*52)
    helm=PUPPET.bones['helmet']
    # A helmet with no head under it is a track of its own.
    cast(c,view,'lost_helmet',lambda a,b,d:helmet(a,b-34,d+2),helm.box,(x+hx,by+hy-5*abs(ring*math.sin(u*26))),turn_*1.0 if f<1 else -14+13*ring*math.sin(u*52),
         tones=BRONZE,key=('helmet',),decal=lambda a,b,d,rgb:helmet_marks(a,b-34,d+2,rgb))
    if .30<u<.42:star(c,'ring',(x+hx+16,GROUND-46),16*(1-(u-.30)/.12),'#ffe9b8',7)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'palladium',plan='Biped',mass='Medium',motion='Walk',traits=['bird','owl'],preset='palladium_elemental_bounce',
    look='A round pale owl with a crested bronze helmet and large amber eyes.',
    play='It fills itself with gas, swells and bounces its target away. On defeat it lets go of the gas and flies about like a balloon.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN},parents={'helmet':'head'})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
