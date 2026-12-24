"""Gold, a gold leaf bug.

Gold leaf is gold that is beaten thinner than paper. A leaf katydid is a bug
that passes for a leaf. This one is both, and it follows the maintainer's photo
of a real one: long oval wings that rise to the rear with a net of pale veins,
a saddle behind a small steep head, very long feelers, hind legs with knees as
high as the back, and a dark curved spike at the tail. It rocks, as the real
insect does, to look like a leaf in the wind. On defeat an unseen hammer beats
it flat, and one leaf of gold comes down.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import lerp, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, metadata, mix, publish, scene, star, track, tube

TARGET_NAME = 'gold_elemental'
FRAME_SIZE = (420, 270)
CX, GROUND = 176., 236.
BODY_BOX = (100, 128, 232, 239)
YAW = 66.
WINDUP, ACTIVE, RECOVERY = .56, .16, .72
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',32,80),('walk',20,60),('run',16,42),('turnaround',13,40),('notice',12,60),
        ('windup',14,40),('attack_side',36,40),('hit',8,60),('death',44,55),('death_idle',1,200)]
WALK, RUN = Gait(stride=22.,stance=.62,lift=8.), Gait(stride=34.,stance=.55,lift=12.)
GOLD = Tones(shadow=(186,100,30),base=(240,174,42),light=(255,220,98),stroke=(255,250,208))
INK = Ink(edge=(70,32,22),crease=1.5)
WHITE = (255,252,240)
REAR, SHOULDER = -88., 30.
SPIKE = (126,52,30)


def leaf_half(z):
    """The half height of the wing, from its round end to its shoulder."""
    u=np.clip((z-REAR)/(SHOULDER-REAR),0,1)
    return 31*np.maximum(np.sin(math.pi*u**.90),0)**.56*(1-.38*u**2.6)


def leaf_frame(x,y,z):
    """Out of the wing, and down it from its main vein."""
    X=np.abs(x)
    # The wing rises to the rear. The two wings lean together at the top.
    rib=6+.235*(z-28)
    down=(y-rib)*.975+(X-7)*.22
    out=(X-7)*.975-(y-rib)*.22-4.5*(1-np.clip(down/31,-1,1)**2)
    return out,down


def net(u,v,size):
    """The distance to the edge between the cells of an insect wing."""
    iu,iv=np.floor(u/size),np.floor(v/size)
    first=np.full(u.shape,1e9);second=first.copy()
    for i in (-1,0,1):
        for j in (-1,0,1):
            a,b=iu+i,iv+j
            jitter=np.sin(a*127.1+b*311.7)*43758.5453;jitter-=np.floor(jitter)
            other=np.sin(a*269.5+b*183.3)*43758.5453;other-=np.floor(other)
            d=np.hypot(u-(a+.15+.7*jitter)*size,v-(b+.15+.7*other)*size)
            second=np.where(d<first,first,np.minimum(second,d));first=np.minimum(first,d)
    return second-first


def wing(side):
    def field(x,y,z):
        out,down=leaf_frame(x,y,z)
        edge=np.maximum(np.abs(down+1.)-leaf_half(z),np.maximum(REAR-z,z-SHOULDER))
        leaf=np.maximum(np.abs(out)-1.9,edge*.75)
        # The main vein stands up from the wing.
        rib=np.maximum(np.hypot(out-1.5,down+2.5)-(.7+.012*(z-REAR)),np.maximum(REAR+16-z,z-SHOULDER))
        return np.maximum(blend(leaf,rib*.85,2),-side*x)*.9
    return field


def wing_marks(x,y,z,rgb):
    rgb=rgb.copy()
    out,down=leaf_frame(x,y,z)
    half=leaf_half(z);a=np.abs(down+2.5)
    # Branches leave the main vein and bend to the rear. A net fills the rest.
    branch=np.abs(((z+a*1.05-.006*a*a+(down>0)*9)%24)-12)
    mix(rgb,net(z*1.+down*.2,down*1.1,9.5)<1.15,(206,134,34))
    mix(rgb,(branch<1.5)&(a>2),GOLD.shadow);mix(rgb,(branch<.8)&(a>2),GOLD.stroke)
    mix(rgb,(a<2.9)&(z>REAR+14),GOLD.shadow);mix(rgb,(a<1.7)&(z>REAR+16),GOLD.stroke)
    # A pale hem.
    mix(rgb,np.abs(down+1.)>half-2.2,GOLD.light)
    return rgb


def body(x,y,z):
    # The abdomen is thin and hides under the wings.
    d=tube(x,y,z,[(0,-10,-70,4.5),(0,10,-24,8.5),(0,18,12,9.5)],4)
    # The saddle behind the head.
    X=np.abs(x)
    saddle=ellipsoid(x,y,z,(0,11,29),(11.5,13,13))
    return blend(np.minimum(d,np.maximum(saddle,z-37)),ellipsoid(X,y,z,(5,22,22),(6,7,10)),2)


def body_marks(x,y,z,rgb):
    rgb=rgb.copy()
    mix(rgb,(z>17)&(np.abs(np.abs(z-28)-7.5)<.7)&(y<20),GOLD.shadow)
    mix(rgb,(z<-10)&(np.abs(((z+y*.3)%9)-4.5)<.7),GOLD.shadow)
    return rgb


def spike(x,y,z):
    """The egg blade of a female katydid: short, flat and curved up."""
    d=tube(x*1.6,y,z,[(0,-16,-76,5.4),(0,-22,-90,5.),(0,-34,-98,3.4),(0,-47,-99,.8)],2)
    return d*.8


def spike_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,y<-19,SPIKE);mix(rgb,(y<-22)&(np.abs(z+93.5+(y+34)*.24)<1.1),(226,150,70));return rgb


def head(lid,x,y,z):
    # A steep face, with the jaws under it.
    d=blend(ellipsoid(x,y,z,(0,11,43),(9.5,11.5,9.5)),ellipsoid(x,y,z,(0,22,46),(6.5,7.5,6)),4)
    d=blend(d,tube(np.abs(x),y,z,[(3,27,47,2.6),(1.5,32,48,1.5)],1),1)
    return blend(d,ellipsoid(np.abs(x),y,z,(7.6,6.5,46),(5.2,6.2,5.8)),2)


def head_marks(lid,x,y,z,rgb):
    rgb=rgb.copy();X=np.abs(x)
    # The eyes are at the sides of the head, so mark them on the bulge.
    on=(X>3.5)&(z>39.5);u,v=z-47.6,y-6.2
    r=np.sqrt((u/5.8)**2+(v/5.9)**2+((X-11.)/6.)**2*.3)
    if lid==1:mix(rgb,on&(np.abs(v-.5-.05*u*u)<1.2)&(np.abs(u)<5.6),DARK)
    elif lid==2:
        mix(rgb,on&(r<1.02),DARK);mix(rgb,on&(r<.95)&(np.minimum(np.abs(u-v),np.abs(u+v))<1.3),WHITE)
    else:
        mix(rgb,on&(r<1.03),DARK);mix(rgb,on&(r<.79)&(v>(-3.0+.25*u if lid==0 else -9)),WHITE)
        mix(rgb,on&(np.hypot(u-1.3,v-.8)<(2.2 if lid==0 else 1.5)),DARK)
    mix(rgb,(z>44)&(np.abs(y-24.5+.05*x*x)<.7)&(X<6),DARK)
    return rgb


def feeler(side):
    return lambda x,y,z:tube(x,y,z,[(side*2.5,2,50,1.9),(side*6,-9,70,1.35),(side*10,-17,94,1.1),(side*14,-21,120,.9),(side*17,-21,144,.7)],1)


def hind_femur(x,y,z,a,b):
    """The jumping leg: thick at the hip and thin at the knee."""
    m=[p+(q-p)*.36 for p,q in zip(a,b)]
    return tube(x,y,z,[(*a,6.6),(*m,6.),(*b,2.5)],3)


def spines(x,y,z,a,b):
    """The row of small spines on the rear of a shin."""
    d=tube(x,y,z,[(*a,2.5),(*b,1.9)])
    for k in (.25,.40,.55,.70,.85):
        p=[u+(v-u)*k for u,v in zip(a,b)]
        d=blend(d,capsule(x,y,z,p,(p[0],p[1]+1.5,p[2]-5.),1.1,.4),.6)
    return d


# Hip, knee, ankle and toe.
LEGS = {'fore':((7,23,33),(17,25,53),(20,52,57),(20,60,65)),
        'mid':((8,25,16),(25,20,22),(31,52,10),(31,60,17)),
        'rear':((9,20,-2),(25,-27,-52),(31,51,-84),(31,60,-93))}
BONES = {
    'body':Bone((0,16,0),None,body,(-88,-46,50,32),body_marks),
    'spike':Bone((0,-14,-72),'body',spike,(-40,-46,18,18),spike_marks,layer=-4,root=7),
    'head':Bone((0,12,36),'body',head,(-20,-24,32,30),head_marks,layer=10,varies=True),
}
for side in (-1,1):
    BONES[f'feeler_{side:+d}']=Bone((side*2.5,2,50),'head',feeler(side),(-16,-36,104,18),layer=6 if side<0 else -12)
    BONES[f'wing_{side:+d}']=Bone((side*5,2,24),'body',wing(side),(-122,-74,26,50),wing_marks,layer=34 if side<0 else -34)
    for leg,points in LEGS.items():
        a,b,m,e=((side*p[0],p[1],p[2]) for p in points)
        n=f'{leg}_{side:+d}';f={'fore':46,'mid':40,'rear':70}[leg] if side<0 else -60
        rear=leg=='rear'
        BONES[n+'_femur']=Bone(a,'body',(lambda x,y,z,a=a,b=b:hind_femur(x,y,z,a,b)) if rear else
            (lambda x,y,z,a=a,b=b:tube(x,y,z,[(*a,3.6),(*b,2.6)])),(-66,-66,40,26) if rear else (-24,-26,40,24),layer=f,root=7)
        BONES[n+'_tibia']=Bone(b,n+'_femur',(lambda x,y,z,b=b,m=m:spines(x,y,z,b,m)) if rear else
            (lambda x,y,z,b=b,m=m:tube(x,y,z,[(*b,2.6),(*m,2.)])),(-50,-16,24,100) if rear else (-28,-14,26,48),layer=f+1,root=4)
        # The foot is a short row of pads.
        BONES[n+'_claw']=Bone(m,n+'_tibia',lambda x,y,z,m=m,e=e:np.maximum(tube(x,y,z,[(*m,2.1),(*[(p+q)/2 for p,q in zip(m,e)],2.7),(*e,2.3)],1.5),y-FLOOR),(-22,-10,22,24),layer=f+2,root=3)
PUPPET = Puppet(TARGET_NAME,GOLD,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX,sink=6)
PHASE = {'fore_-1':0.,'mid_+1':.04,'rear_-1':.08,'fore_+1':.5,'mid_-1':.54,'rear_+1':.58}


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    rock: float = 0.
    freeze: float = 0.
    load: float = 0.
    reap: float = 0.
    hurt: float = 0.
    flare: float = 0.
    lid: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':return Pose(t,rock=1.,lid=1 if .70<t<.76 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.,rock=.5 if row=='walk' else 0.)
    if row=='turnaround':return Pose()
    if row=='notice':
        # It is a leaf. There is no bug here. Then it looks.
        return Pose(freeze=track(t,[(0,0),(.22,1),(.70,1),(1,.2)]),lid=1 if t<.45 else -1,flare=track(t,[(.68,0),(.82,1),(1,.2)]))
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        return Pose(load=track(s,[(0,0),(.72*A,1),(A-.05,1.08),(A,0),(1,0)]),reap=track(s,[(0,0),(A-.05,0),(A,1),(B,1),(B+.2,.3),(1,0)]),
                    flare=track(s,[(0,0),(.7*A,.55),(A,1.2),(B+.1,.6),(1,0)]),lid=-1 if .3*A<s<B+.05 else 0,impact=0. if s<A else max(0.,1-(s-A)/.18))
    return Pose(hurt=math.sin(math.pi*t),flare=.8*math.sin(math.pi*t),lid=1)


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK
    bx,by=PUPPET.base(view)
    # The rock of a leaf in light wind: two slow swings and a late flutter.
    rock=p.rock*(math.sin(wave)+.35*math.sin(3*wave+.6))
    root=(bx+turn*(3.6*rock-15*p.load+47*p.reap-9*p.hurt),
          by+1.1*abs(rock)+p.move*1.7*math.cos(2*wave)+1*p.load-19*p.reap+4*p.freeze+3*p.hurt)
    goals={}
    for n,phase in PHASE.items():
        side=1 if n.endswith('+1') else -1
        x,y=PUPPET.step(view,n+'_claw',gait if p.move else None,p.t,phase)
        toe=0.
        if n.startswith('fore'):
            # A pounce: the front legs reach, and the hind legs push.
            lx,ly=root[0]+turn*(62+6*side),root[1]-2-5*side
            x,y=lerp(x,lx,min(1.,p.load)*.8),lerp(y,ly,min(1.,p.load)*.8)
            rx,ry=root[0]+turn*(89+7*side),root[1]+18-6*side
            x,y=lerp(x,rx,min(1.,p.reap)),lerp(y,ry,min(1.,p.reap));toe=-38*p.reap-20*p.load
        elif n.startswith('mid'):
            x+=turn*(30*p.reap-9*p.load);y-=20*p.reap;toe=26*p.reap
        else:
            x+=turn*9*p.reap;toe=17*p.reap
        goals[n+'_femur']=(n+'_tibia',n+'_claw',(x,y),None,toe)
    late=math.sin(wave-1.)*(p.rock+.8*p.move)
    world=PUPPET.solve(view,root,deg=1.9*rock+5*p.load-6*p.reap-8*p.hurt+2*p.freeze+p.move*1.4*math.sin(2*wave),goals=goals,
        rot={'head':-1.8*rock+7*p.load-3*p.reap-13*p.hurt+18*p.freeze,
             'feeler_-1':4*late+9*p.freeze-34*p.load-26*p.reap-30*p.hurt-14*p.move,'feeler_+1':5*late-7+16*p.freeze-40*p.load-32*p.reap-36*p.hurt-18*p.move,
             'spike':3*late-6*p.load+8*p.reap,
             'wing_-1':1.2*late+8*p.flare,'wing_+1':.9*late+22*p.flare})
    PUPPET.paint(c,view,world,variants={'head':p.lid})
    if p.impact>.4:star(c,'glint',(world['fore_-1_claw'][0][0]+turn*14,world['fore_-1_claw'][0][1]-4),25*p.impact)
    return c


def whole(x,y,z):
    d=None
    for bone in BONES.values():
        v=bone.field(-1,x,y,z) if bone.varies else bone.field(x,y,z)
        d=v if d is None else np.minimum(d,v)
    return d


def flat(k):
    """The bug after a blow. k is its height as a share of the first."""
    wide=1+.22*(1-k)
    def back(x,y,z):return x/wide,FLOOR-(FLOOR-y)/k,z/wide
    def field(x,y,z):return np.maximum(whole(*back(x,y,z))*k*.9,y-FLOOR)
    def marks(x,y,z,rgb):
        X,Y,Z=back(x,y,z)
        out,down=leaf_frame(X,Y,Z)
        leaf=(np.abs(out)<4.5)&(np.abs(down)<leaf_half(Z)+3)&(Z<SHOULDER)
        rgb=np.where(leaf[:,None],wing_marks(X,Y,Z,rgb),rgb)
        return np.where((Z>38)[:,None],head_marks(2,X,Y,Z,rgb),rgb)
    return field,marks


def gold_leaf(x,y,z,wave,limp):
    """What is left: one leaf, thinner than paper, with its stem."""
    # Its length goes across the view.
    lift=(6*np.sin(x*.058+wave)+3.5*np.sin(z*.11+1.7*wave))*limp
    edge=np.abs(z)-34*np.maximum(np.sin(math.pi*np.clip((x+66)/122,0,1)**1.12),0)**.78
    leaf=np.maximum((np.abs(y-lift)-1.4)*.7,np.maximum(edge*.6,np.abs(x)-66))
    stem=np.maximum(np.hypot(y-lift,z-.0016*(x-56)**2)-(1.7),np.maximum(50-x,x-92))
    return blend(leaf,stem*.8,1)


def leaf_marks(x,y,z,rgb):
    rgb=rgb.copy();a=np.abs(z)
    mix(rgb,((x*.9+z)%44<6),GOLD.stroke)
    mix(rgb,net(x,z,10.5)<1.1,(206,134,34))
    branch=np.abs(((x+a*.8)%19)-9.5);mix(rgb,(branch<1.4)&(a>2),GOLD.shadow)
    mix(rgb,a<1.7,GOLD.shadow)
    return rgb


BLOWS=((.13,.66),(.25,.40),(.37,.18))


def dying(t):
    if t<BLOWS[0][0]:
        # It tries to be a leaf.
        return standing(Pose(freeze=smoothstep(t/BLOWS[0][0]*1.8),lid=-1 if t>.06 else 1))
    c=scene(sys.modules[__name__]);view=PUPPET.view();x,_=PUPPET.base(view)
    if t<.47:
        last=max(b for b in BLOWS if t>=b[0])
        u=(t-last[0])/.12
        # Each blow lands at once, then the metal rings.
        k=last[1]+.035*math.sin(u*14)*math.exp(-3.5*u)
        field,marks=flat(max(.15,k))
        cast(c,view,'plate',field,(-140,-10-124*k,130,84),(x,GROUND-61),0.,tones=GOLD,key=('plate',round(t,4)),decal=marks)
        c.align_ground(GROUND+3)
        star(c,'blow',(x-14,GROUND-22-104*k),46*max(0.,1-u*2.2),'#fff3b8',9)
        puffs(c,(x-8,0),max(0.,1-u*1.3),74,GROUND)
        return c
    u=(t-.47)/.53
    # The leaf peels off the floor, rides the air, and settles.
    up=math.sin(math.pi*min(1.,u*1.12))**.8 if u<.893 else 0.
    wave=round(u*11,2) if u<.9 else 9.9
    limp=round(lerp(1.35,.42,smoothstep((u-.62)/.27)),3)
    # In the air it shows its face. On the floor it lies down.
    roll=-round(lerp(.34,1.0,up),2)
    cr,sr=math.cos(roll),math.sin(roll)
    cast(c,PUPPET.view(0.),'leaf',lambda a,b,d:gold_leaf(a,cr*b+sr*d,-sr*b+cr*d,wave,limp),(-76,-56,102,56),
         (x-12+34*math.sin(u*9)*up,GROUND-10-104*up),20*math.sin(u*9+1.1)*up,tones=GOLD,
         key=('leaf',wave,limp,roll),decal=lambda a,b,d,rgb:leaf_marks(a,cr*b+sr*d,-sr*b+cr*d,rgb))
    if u>=.86:c.align_ground(GROUND+3)
    for j in range(5):
        # Flecks come down after it.
        f=min(1.,u*1.05+.05*j);a=(-1)**j*(26+17*j)
        with c.part(f'fleck_{j}',at=(x+a+9*math.sin(7*f+j),GROUND-1-(74-9*j)*max(0.,math.sin(math.pi*f))),degrees=220*f*(-1)**j,key=('fleck',j%2)):
            r=4.+j%2;c.poly([(-r,-1.2),(0,-2.6),(r,.4),(.3*r,2.2)],'#ffd95e','#46201a',1.1)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'gold',plan='Hexapod',mass='Heavy',motion='Walk',traits=['insect'],preset='gold_elemental_toss',
    look='A leaf katydid of gold. Its long folded wings are two veined leaves. It has very long feelers, high hind knees and a dark curved spike at its tail.',
    play='It rocks like a leaf in the wind, freezes when it sees its target, then pounces off its long hind legs. A hammer beats it into gold leaf on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
