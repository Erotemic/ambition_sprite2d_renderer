"""Rhodium, the Rhode-runner: a chrome bird that is all speed and reflection.

Rhodium is among the best mirrors of all metals, and most of it is used as a
bright skin over something plainer. The name comes from the Greek for a rose.
The bird's sides reflect a desert: sky, horizon and rose sand. On defeat it
trips at full speed, rolls, and its chrome comes off.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, metadata, mix, publish, retone, scene, star, tilted, track, tube

TARGET_NAME = 'rhodium_elemental'
FRAME_SIZE = (400, 260)
CX, GROUND = 176., 226.
BODY_BOX = (132, 112, 224, 229)
YAW = 64.
WINDUP, ACTIVE, RECOVERY = .44, .16, .64
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,70),('walk',16,48),('run',12,34),('turnaround',11,36),('notice',10,50),
        ('windup',11,40),('attack_side',31,40),('hit',8,55),('death',46,50),('death_idle',1,200)]
WALK, RUN = Gait(stride=30.,stance=.60,lift=11.), Gait(stride=58.,stance=.38,lift=20.)
RHODIUM = Tones(shadow=(92,84,122),base=(186,184,212),light=(238,236,248),stroke=(255,255,255))
# Under the chrome there is only dull steel.
BARE = Tones(shadow=(74,70,78),base=(118,114,120),light=(154,150,154),stroke=(182,178,180))
INK = Ink(edge=(34,24,46),crease=1.5)
SKY, HORIZON, SAND, ROSE = (214,232,252), (70,52,92), (255,206,212), (236,150,178)
LEG = (104,92,132)


def chrome(rgb,on,t):
    """A desert in a mirror. t runs from the top of the form to its base."""
    mix(rgb,on&(t<-.42),SKY);mix(rgb,on&(t<-.70),(255,255,255));mix(rgb,on&(np.abs(t+.02)<.17),HORIZON)
    mix(rgb,on&(t>.15),ROSE);mix(rgb,on&(t>.52),SAND)


def wave(x,z):
    return .10*np.sin(z*.16)+.05*np.sin(z*.4+x*.2)


def bird(x,y,z):
    v,w=tilted(y,z,4,-6,.28)
    d=ellipsoid(x,v,w,(0,0,0),(18,18,30))
    return blend(d,tube(x,y,z,[(0,-4,16,12),(0,-22,27,8.6)]),7)


def body(bare,x,y,z):
    return bird(x,y,z)


def body_marks(bare,x,y,z,rgb):
    rgb=rgb.copy()
    if bare:retone(rgb,RHODIUM,BARE,np.ones(len(x),bool));mix(rgb,np.abs(np.sin(x*.4+y*.3)+np.sin(z*.27-y*.2))<.10,BARE.shadow);return rgb
    v,_=tilted(y,z,4,-6,.28)
    chrome(rgb,(z<26)&(y>-22),v/18+wave(x,z));return rgb


def head(state,x,y,z):
    d=blend(tube(x,y,z,[(0,-22,27,8.4),(0,-38,32,8)]),ellipsoid(x,y,z,(0,-46,36),(12.5,11.5,14)),4)
    for k,(up,back) in enumerate(((-72,16),(-64,6),(-56,-2))):
        d=blend(d,capsule(x,y,z,(0,-52,33-k*4),(0,up,back),5,1.),2)
    return d


def head_marks(state,x,y,z,rgb):
    lid,bare=state;rgb=rgb.copy();X=np.abs(x)
    if bare:retone(rgb,RHODIUM,BARE,np.ones(len(x),bool))
    else:chrome(rgb,(z<34)&(y<-32)&(y>-60),(y+46)/12+wave(x,z)*.6)
    patch=(np.hypot(z-34,(y+48)*1.3)<9.5)&(X>5)&(z<43)
    mix(rgb,patch,(232,70,116) if not bare else (150,96,110))
    r=np.hypot(z-39,y+49);side=X>4.5
    if lid==1:mix(rgb,side&(np.abs(y+48-.06*(z-39)**2)<1.2)&(r<6.6),DARK);return rgb
    mix(rgb,side&(r<6.4),DARK)
    if lid==2:mix(rgb,side&(r<6.)&(np.minimum(np.abs((z-39)-(y+49)),np.abs((z-39)+(y+49)))<1.4),(255,240,190));return rgb
    mix(rgb,side&(r<5.)&(y>(-51.5+.25*(43-z) if lid==0 else -60)),(255,240,190))
    mix(rgb,side&(np.hypot(z-40.2,y+48.4)<(1.9 if lid==0 else 1.4)),DARK)
    return rgb


def bill(upper):
    if upper:return lambda x,y,z:tube(x,y,z,[(0,-46,45,5.8),(0,-45,64,3.9),(0,-41,78,1.6)],1)
    return lambda x,y,z:tube(x,y,z,[(0,-41,44,4.6),(0,-40,62,2.9),(0,-38,72,1.2)],1)


def bill_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.ones(len(x),bool),(70,60,92));mix(rgb,y<-46.5,(128,116,158));return rgb


def tail(x,y,z):
    d=None
    for i in (-1,0,1):
        u=x-i*(-(z+30))*.13;v,w=tilted(y,z,-12,-60,-.50)
        q=ellipsoid(u,v,w,(i*2,i*i*3,0),(6,3.6,39));d=q if d is None else blend(d,q,1)
    return d


def tail_marks(bare,x,y,z,rgb):
    rgb=rgb.copy()
    if bare:retone(rgb,RHODIUM,BARE,np.ones(len(x),bool))
    _,w=tilted(y,z,-12,-60,-.50);mix(rgb,np.abs((w%15)-7.5)<2.2,HORIZON if not bare else BARE.shadow)
    if not bare:mix(rgb,w<-30,ROSE)
    return rgb


def wing(x,y,z,s):
    v,w=tilted(y,z,2,-10,.42);return ellipsoid(x,v,w,(s*17,0,0),(5,13,24))


def wing_marks(bare,x,y,z,rgb):
    rgb=rgb.copy()
    if bare:retone(rgb,RHODIUM,BARE,np.ones(len(x),bool));return rgb
    v,_=tilted(y,z,2,-10,.42);chrome(rgb,np.ones(len(x),bool),v/13+wave(x,z)*1.3);return rgb


def leg_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,y>24,LEG);mix(rgb,(y>24)&(((y+2)%7)<1.2),(76,64,100));return rgb


def toes(x,y,z,s):
    d=ellipsoid(x,y,z,(s*9,57,0),(3.6,3.6,3.6))
    for q in (-6,0,6):d=blend(d,capsule(x,y,z,(s*9,57.5,0),(s*9+q,60,16),2.9,1.6),1)
    return np.maximum(blend(d,capsule(x,y,z,(s*9,57.5,0),(s*9,60,-9),2.6,1.5),1),y-FLOOR)


BONES = {
    'body':Bone((0,6,-6),None,body,(-44,-44,46,38),body_marks,varies=True),
    'tail':Bone((0,6,-30),'body',lambda bare,x,y,z:tail(x,y,z),(-84,-56,28,28),tail_marks,layer=-10,varies=True),
    'head':Bone((0,-20,26),'body',head,(-44,-62,36,18),head_marks,layer=8,root=10,varies=True),
    'lower':Bone((0,-41,45),'head',bill(False),(-10,-12,40,14),bill_marks,layer=6),
    'upper':Bone((0,-45,46),'head',bill(True),(-12,-14,46,16),bill_marks,layer=7),
}
for s in (-1,1):
    BONES[f'wing_{s:+d}']=Bone((s*16,-3,8),'body',lambda bare,x,y,z,s=s:wing(x,y,z,s),(-54,-22,20,42),wing_marks,layer=14 if s<0 else -20,varies=True)
    f=4 if s<0 else -24
    BONES[f'thigh_{s:+d}']=Bone((s*8,16,-4),'body',lambda x,y,z,s=s:tube(x,y,z,[(s*8,16,-4,8),(s*9,36,-15,4.4)]),(-22,-14,20,32),leg_marks,layer=f,root=11)
    BONES[f'shin_{s:+d}']=Bone((s*9,36,-15),f'thigh_{s:+d}',lambda x,y,z,s=s:tube(x,y,z,[(s*9,36,-15,4.4),(s*9,57,0,3.4)]),(-12,-10,26,32),leg_marks,layer=f+1,root=6)
    BONES[f'toes_{s:+d}']=Bone((s*9,57,0),f'shin_{s:+d}',lambda x,y,z,s=s:toes(x,y,z,s),(-18,-10,26,12),leg_marks,layer=f+2,root=4)
PUPPET = Puppet(TARGET_NAME,RHODIUM,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    coil: float = 0.
    dash: float = 0.
    brake: float = 0.
    alert: float = 0.
    hurt: float = 0.
    gape: float = 0.
    look: float = 0.
    flick: float = 0.
    lid: int = 0


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':
        # A real roadrunner: still, a sharp look, and the tail goes up and sinks.
        return Pose(t,look=track(t,[(0,0),(.20,0),(.24,1),(.44,1),(.48,-.6),(.62,-.6),(.67,0),(1,0)]),
                    flick=track(t,[(0,0),(.68,0),(.74,1),(1,0)]),lid=1 if .45<t<.50 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.35,1),(1,.7)]),flick=track(t,[(0,0),(.4,1),(1,.5)]),gape=track(t,[(.3,0),(.5,1),(.62,.1),(.75,1),(1,0)]),lid=-1)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        return Pose(coil=track(s,[(0,0),(.75*A,1),(A-.05,1.08),(A,0),(1,0)]),dash=track(s,[(0,0),(A-.05,0),(A,1),(B,1),(B+.24,.4),(1,0)]),
                    brake=track(s,[(0,0),(B,0),(B+.13,1),(1,0)]),gape=track(s,[(0,0),(A-.05,0),(A-.02,1),(A+.02,0),(1,0)]),lid=-1 if A-.05<s<B+.1 else 0)
    return Pose(hurt=math.sin(math.pi*t),gape=math.sin(math.pi*t),lid=1)


def figure(p,view,*,bare=0,flat=0.):
    """Solve one pose. Return the root, the places and the art of each bone."""
    turn=view.turn;w=math.tau*p.t;gait=RUN if p.move>.9 else WALK
    bx,by=PUPPET.base(view);fast=p.move>.9
    root=(bx+turn*(-17*p.coil+62*p.dash-9*p.hurt-3*p.brake),
          by+p.move*(2.2*math.cos(2*w))+11*p.coil+7*p.dash-3*p.alert+2*p.hurt-6*p.brake)
    # At speed the bird is one flat line from its bill to its tail.
    lean=(17 if fast else 4)*bool(p.move)-7*p.coil+23*p.dash-20*p.brake-8*p.hurt-7*p.alert
    root=(root[0],root[1]+36*flat);lean+=9*flat
    goals={}
    for s in (-1,1):
        foot=f'toes_{s:+d}'
        x,y=PUPPET.step(view,foot,gait if p.move else None,p.t,0. if s<0 else .5)
        trail=0.
        if p.move:
            _,lift=gait.foot_offset(p.t,0. if s<0 else .5);trail=2.2*lift
        x+=turn*(p.dash*(62+(30 if s<0 else -40))*(1-.0*p.brake)+12*p.brake*(1 if s<0 else .5));y-=(9 if s>0 else 0)*p.dash*(1-p.brake)
        # Flat on the floor, the legs trail behind it.
        x-=turn*(46+9*s)*flat;y-=(3 if s<0 else 8)*flat;trail+=(150 if s<0 else 128)*flat
        goals[f'thigh_{s:+d}']=(f'shin_{s:+d}',foot,(x,y),None,trail+(38*p.dash*(1-p.brake) if s>0 else 0))
    world=PUPPET.solve(view,root,deg=lean,goals=goals,
        rot={'head':61*flat-lean*.55+13*p.coil*-1-6*p.alert-13*p.hurt+p.look*9+7*p.dash+p.move*3*math.sin(2*w+.6),
             'upper':-9*p.gape,'lower':13*p.gape,'tail':-lean*.4+30*p.flick*1+(-9 if fast else 0)+16*p.brake*1+4*p.move*math.sin(2*w),
             'wing_-1':-30*flat-24*p.brake-9*p.hurt+5*p.coil-(8 if fast else 0),'wing_+1':-34*p.brake-9*p.hurt})
    art={n:bare for n in ('body','tail','wing_-1','wing_+1')};art['head']=(p.lid,bare)
    return root,world,art


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    root,world,art=figure(p,view)
    if p.dash>.35 or p.move>.9:
        # The world goes by in its sides.
        k=p.dash if p.dash>.35 else .55
        for j,(dy,l,color) in enumerate(((-30,66,'#d6e8fc'),(-8,92,'#ec96b2'),(16,58,'#ffced4'),(34,40,'#d6e8fc'))):
            off=((p.t*3+j*.37)%1.)*26
            with c.part(f'streak_{j}',at=(root[0]-turn*(34+off),root[1]+dy),degrees=180 if turn<0 else 0,key=('streak',j,round(k*4))):
                c.poly([(0,-1.7),(-l*k,0),(0,1.7)],color,None)
    PUPPET.paint(c,view,world,variants=art)
    if p.brake>.3:puffs(c,(root[0]+turn*14,0),p.brake,8,GROUND)
    return c


SHARDS = ((-34,-52,9),(12,-66,11),(46,-40,8),(-58,-24,7),(70,-18,9),(-12,-84,7),(30,-88,6),(-76,-46,6),(88,-52,7))


def dying(t):
    c=scene(sys.modules[__name__]);view=PUPPET.view()
    if t<.10:
        u=t/.10
        return standing(Pose(t=u*.9,move=1.,gape=u,lid=-1))
    u=(t-.10)/.90
    # A trip at full speed: two rolls, a skid, and the chrome lets go.
    roll=min(1.,u/.36);slide=1-(1-min(1.,u/.52))**2
    broken=u>.36
    bare=1 if broken else 0
    p=Pose(hurt=.6,gape=.8*(1-smoothstep((u-.5)/.2)),lid=2)
    flat=smoothstep((roll-.80)/.20)
    root,world,art=figure(p,view,bare=bare,flat=flat)
    spin=720*roll
    hop=(40*abs(math.sin(math.pi*2*roll)))*(1-.45*roll)
    center=(CX-6,GROUND-40)
    move=lerp(-46,38,slide)
    out={}
    for n,(at,deg) in world.items():
        x,y=rotate_point((at[0]-center[0],at[1]-center[1]),spin)
        out[n]=((center[0]+x+move,center[1]+y-hop),deg+spin)
    PUPPET.paint(c,view,out,variants=art)
    if roll>=1 or c.visible_y_bounds()[1]>(GROUND+3)*c.s:c.align_ground(GROUND+3)
    if u<.5:puffs(c,(center[0]+move-22,0),.35+.5*abs(math.cos(math.pi*2*roll))*(1-u),20,GROUND)
    if broken:
        v=(u-.36)/.64
        if v<.12:star(c,'crack',(center[0]+move,center[1]),66*(1-v/.12),'#ffffff',11)
        for j,(sx,sy,r) in enumerate(SHARDS):
            # The shards still show the sky and the sand.
            f=min(1.,v/(.36+.03*(j%4)))
            x=center[0]+move+sx*f*1.15;y=lerp(center[1]+4,GROUND-2,f*f)+sy*math.sin(math.pi*f)*.95
            with c.part(f'shard_{j}',at=(x,y),degrees=(300+60*j)*f*(1 if sx>0 else -1),key=('shard',j)):
                pts=[(-r,-.35*r),(-.1*r,-r*.8),(r,-.2*r),(.35*r,.75*r)]
                c.poly(pts,('#d6e8fc','#ec96b2','#ffffff')[j%3],'#22182e',1.4)
                c.line([(-.5*r,-.2*r),(.4*r,-.35*r)],'#ffffff' if j%3 else '#46345c',1.5)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'rhodium',plan='Biped',mass='Light',motion='Run',traits=['bird','roadrunner'],preset='rhodium_elemental_dash',
    look='A roadrunner of polished chrome. Its sides reflect a blue sky, a hard horizon and rose sand.',
    play='The fastest elemental. It coils, darts through with its bill and must brake to turn. Its chrome shell shatters on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
