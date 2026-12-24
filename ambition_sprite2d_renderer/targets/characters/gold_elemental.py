"""Gold, a gold leaf bug.

Gold leaf is gold that is beaten thinner than paper. A leaf insect is a bug
that passes for a leaf. This one is both: it has the body and the horn of a
rhinoceros beetle, and its folded wings are two veined leaves.
On defeat an unseen hammer beats it flat, and it comes down as gold leaf.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, carve, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, metadata, mix, publish, scene, star, track, tube

TARGET_NAME = 'gold_elemental'
FRAME_SIZE = (420, 260)
CX, GROUND = 176., 226.
BODY_BOX = (92, 112, 272, 229)
YAW = 60.
WINDUP, ACTIVE, RECOVERY = .56, .16, .72
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,75),('walk',20,55),('run',16,42),('turnaround',13,40),('notice',10,55),
        ('windup',14,40),('attack_side',36,40),('hit',8,60),('death',44,55),('death_idle',1,200)]
WALK, RUN = Gait(stride=22.,stance=.62,lift=7.), Gait(stride=32.,stance=.55,lift=10.)
GOLD = Tones(shadow=(186,100,30),base=(240,174,42),light=(255,220,98),stroke=(255,250,208))
INK = Ink(edge=(70,32,22),crease=1.6)
WHITE = (255,252,240)


def wing(x,y,z):
    """Leaf coordinates of the folded wings: out of, down and along the leaf.

    The two wings stand as a tent over the back, as a leaf katydid holds them,
    so that each side shows a whole leaf.
    """
    X=np.abs(x)
    down=X*.50+(y+33)*.866-37+11*np.clip((-z-44)/46,0,1)**2
    out=X*.866-(y+33)*.50-6*(1-np.clip(down/37,-1,1)**2)
    u=np.clip((z+94)/108,0,1)
    return out,down,37*np.sin(math.pi*u**.86)**.80


def abdomen(x,y,z):
    out,down,half=wing(x,y,z)
    # Ragged edges: something has been eating it.
    edge=np.abs(down)-half-1.5*np.sin(z*.42)-.9*np.sin(z*1.1+1)
    edge=np.maximum(edge,7-np.hypot(down-31,z+38))
    edge=np.maximum(edge,np.maximum(-93-z,z-13))
    leaf=np.maximum(np.abs(out)-2.2,edge*.75)
    d=np.minimum(ellipsoid(x,y,z,(0,16,-18),(27,24,38)),leaf*.85)
    rib=np.maximum(np.hypot(out-2.2,down)-(1.2+.022*(z+94)),np.maximum(-93-z,z-13))
    return blend(d,rib*.8,2)


def thorax(x,y,z):
    d=np.maximum(ellipsoid(x,y,z,(0,12,26),(35,28,20)),-(z-13))
    return blend(d,tube(x,y,z,[(0,-8,18,8),(0,-26,26,4.),(0,-35,38,2.4),(0,-31,47,1.)]),4)


def face(lid,x,y,z):
    d=np.minimum(ellipsoid(x,y,z,(0,24,46),(21,16,15)),tube(x,y,z,[(0,14,56,6.5),(0,-10,72,5.5),(0,-34,68,4.5)]))
    return blend(d,tube(np.abs(x),y,z,[(0,-32,68,4.5),(9,-46,66,3.5),(8,-56,64,1.2)]),2)


def shell_marks(x,y,z,rgb):
    rgb=rgb.copy()
    out,down,half=wing(x,y,z)
    leaf=(np.abs(out)<4.5)&(np.abs(down)<half+4)&(z<13)
    v=np.abs(((z-np.abs(down)*.80)%17)-8.5)
    mix(rgb,leaf&(v<.95),GOLD.shadow)
    mix(rgb,leaf&(np.abs(v-2.2)<.7)&(np.abs(down)>3),GOLD.stroke)
    mix(rgb,leaf&(np.abs(np.abs(down)-3)<.7),GOLD.shadow)
    return rgb


def rim_marks(x,y,z,rgb):
    rgb=rgb.copy()
    rim=(z>13)&(z<19)&(np.hypot(x/35,(y-12)/28)>.80)&(y<32)
    mix(rgb,rim&(np.sin(np.arctan2(y-12,np.abs(x))*46)>.35),GOLD.shadow)
    return rgb


def face_marks(lid,x,y,z,rgb):
    rgb=rgb.copy()
    eyes(rgb,(z>48)&(y>8),x,y,(11.5,20),(7,6.6),WHITE,lid,slope=.35,cover=-2.2)
    mix(rgb,(z>54)&(np.abs(y-32+.02*x*x)<1.)&(np.abs(x)<9),DARK)
    return rgb


def lobe(x,y,z,a,b,wide):
    """The leafy flange on a leg, from joint a to joint b."""
    m=[(p+q)/2 for p,q in zip(a,b)];n=[q-p for p,q in zip(a,b)];l=math.hypot(*n);n=[v/l for v in n]
    X,Y,Z=x-m[0],y-m[1],z-m[2]
    along=X*n[0]+Y*n[1]+Z*n[2]
    side=np.sqrt(np.maximum(X*X+Y*Y-(X*n[0]+Y*n[1])**2/max(n[0]**2+n[1]**2,1e-6),0))
    return (np.sqrt((along/(l*.52))**2+(side/(wide+1.4*np.sin(along*.6)))**2+(Z/2.6)**2)-1)*2.4


def lobe_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.abs(((np.abs(x)*.6+y)%9)-4.5)<.6,GOLD.shadow);return rgb


LEGS = {'fore':(38,54),'mid':(6,8),'rear':(-26,-40)}
BONES = {
    'abdomen':Bone((0,12,-18),None,abdomen,(-96,-74,76,46),shell_marks),
    'thorax':Bone((0,12,12),'abdomen',thorax,(-52,-60,64,36),rim_marks,layer=6),
    'head':Bone((0,22,36),'thorax',face,(-44,-92,56,28),face_marks,layer=26,varies=True),
}
for side in (-1,1):
    for leg,(z0,z1) in LEGS.items():
        zm=(z0+z1)/2+2
        n=f'{leg}_{side:+d}'
        BONES[n+'_femur']=Bone((side*26,28,z0),'thorax' if leg=='fore' else 'abdomen',
            lambda x,y,z,s=side,a=z0,m=zm:np.minimum(tube(x,y,z,[(s*26,28,a,5.4),(s*50,16,m,5.2)]),lobe(x,y,z,(s*26,28,a),(s*50,16,m),9.5)),(-50,-40,50,32),lobe_marks,root=9,layer=-30 if side>0 else 14)
        BONES[n+'_tibia']=Bone((side*50,16,zm),n+'_femur',
            lambda x,y,z,s=side,b=z1,m=zm:tube(x,y,z,[(s*50,16,m,5.8),(s*54,40,b,4.4)]),(-26,-14,26,40),root=8,layer=-30 if side>0 else 15)
        BONES[n+'_claw']=Bone((side*54,40,z1),n+'_tibia',
            lambda x,y,z,s=side,b=z1:np.maximum(tube(x,y,z,[(s*54,40,b,4.8),(s*60,60,b+4,3.4)]),y-FLOOR),(-20,-12,24,30),root=6,layer=-30 if side>0 else 16)
PUPPET = Puppet(TARGET_NAME,GOLD,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX,sink=11)
# Three legs hold the floor at all times.
PHASE = {'fore_-1':0.,'mid_+1':.04,'rear_-1':.08,'fore_+1':.5,'mid_-1':.54,'rear_+1':.58}


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    load: float = 0.
    toss: float = 0.
    alert: float = 0.
    hurt: float = 0.
    breath: float = 0.
    lid: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':return Pose(t,breath=math.sin(math.tau*t),lid=1 if .70<t<.80 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.4,1),(1,.7)]),lid=-1)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL
        return Pose(load=track(s,[(0,0),(.75*A,1),(A-.04,1.05),(A+.02,0),(1,0)]),
                    toss=track(s,[(0,0),(A-.05,0),(A+.02,1),(B,1),(B+.2,.35),(1,0)]),
                    impact=0. if s<A else max(0.,1-(s-A)/.2),lid=-1 if A-.05<s<B+.05 else 0)
    return Pose(hurt=math.sin(math.pi*t),lid=1)


def standing(p,yaw=YAW):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK
    bx,by=PUPPET.base(view)
    root=(bx+turn*(-20*p.load+46*p.toss-9*p.hurt),
          by+1.2*p.breath+p.move*1.6*math.cos(2*wave)+7*p.load-3*p.toss-4*p.alert+3*p.hurt)
    goals={}
    for n,phase in PHASE.items():
        x,y=PUPPET.step(view,n+'_claw',gait if p.move else None,p.t,phase,ahead=0)
        side=1 if n.endswith('+1') else -1
        slide=turn*(14*p.toss-3*p.load)
        fore=n.startswith('fore')
        if fore:y-=16*p.alert+13*p.toss
        goals[n+'_femur']=(n+'_tibia',n+'_claw',(x+slide,y),(-1. if x-bx<0 else 1.),0.)
    world=PUPPET.solve(view,root,deg=10*p.load-13*p.toss-6*p.alert-7*p.hurt+p.move*1.2*math.sin(2*wave),
        rot={'thorax':4*p.load-7*p.toss-3*p.alert,'head':20*p.load-30*p.toss-7*p.alert+2.5*p.breath-12*p.hurt+p.move*3*math.sin(2*wave+1)},goals=goals)
    PUPPET.paint(c,view,world,variants={'head':p.lid})
    if p.impact>.45:star(c,'glint',(world['head'][0][0]+turn*44,world['head'][0][1]-62),20*p.impact)
    return c


def whole(x,y,z):
    d=None
    for bone in BONES.values():
        v=bone.field(-1,x,y,z) if bone.varies else bone.field(x,y,z)
        d=v if d is None else np.minimum(d,v)
    return d


def flat(k):
    """The bug after a blow. k is its height as a share of the first."""
    wide=1+.30*(1-k)
    def back(x,y,z):return x/wide,FLOOR-(FLOOR-y)/k,z/wide
    def field(x,y,z):return np.maximum(whole(*back(x,y,z))*k*.9,y-FLOOR)
    def marks(x,y,z,rgb):
        X,Y,Z=back(x,y,z)
        rgb=rim_marks(X,Y,Z,shell_marks(X,Y,Z,rgb))
        return face_marks(2,X,Y,Z,rgb)
    return field,marks


def leaf(x,y,z,wave,limp):
    """Gold leaf: a square of metal thinner than paper."""
    lift=(5*np.sin(x*.075+wave)+3.5*np.sin(z*.11+1.7*wave))*limp
    edge=np.maximum(np.abs(x)-46-1.6*np.sin(z*.31),np.abs(z)-40-1.6*np.sin(x*.27))
    return np.maximum((np.abs(y-lift)-1.4)*.7,edge)


def leaf_marks(x,y,z,rgb):
    """The print of the bug and of its veins stays in the leaf."""
    rgb=rgb.copy();X=np.abs(x)
    print_=np.abs(np.hypot(x/25,(z+6)/29)-1)<.045
    line=GOLD.shadow
    mix(rgb,print_|((X<.9)&(z>-34)&(z<8))|((np.abs(z-9)<1.)&(X<24)),line)
    for z0 in (-18,-2,14):mix(rgb,(np.abs(z-z0-(X-24)*.4)<1.)&(X>24)&(X<38),line)
    mix(rgb,(np.abs(X-(z-22)*.35)<1.)&(z>22)&(z<34),line)
    mix(rgb,(np.hypot(x/25,(z+6)/29)<1)&(np.abs(((z+X*.72)%12)-6)<.7),line)
    mix(rgb,((x*.8+z)%37<5),GOLD.stroke)
    return rgb


BLOWS=((.13,.70),(.25,.44),(.37,.20))


def dying(t):
    if t<BLOWS[0][0]:
        k=t/BLOWS[0][0]
        return standing(Pose(alert=.7*smoothstep(k*1.6),lid=-1))
    c=scene(sys.modules[__name__]);view=PUPPET.view();x,_=PUPPET.base(view)
    if t<.47:
        last=max(b for b in BLOWS if t>=b[0]);before=([1.]+[b[1] for b in BLOWS])[BLOWS.index(last)]
        u=(t-last[0])/.12
        # Each blow lands at once, then the metal rings.
        k=last[1]+(before-last[1])*.0+.035*math.sin(u*14)*math.exp(-3.5*u)
        field,marks=flat(max(.16,k))
        cast(c,view,'plate',field,(-150,-14-124*k,150,84),(x,GROUND-61),0.,tones=GOLD,key=('plate',round(t,4)),decal=marks)
        c.align_ground(GROUND+3)
        star(c,'blow',(x+18,GROUND-20-118*k),46*max(0.,1-u*2.2),'#fff3b8',9)
        puffs(c,(x+10,0),max(0.,1-u*1.3),74,GROUND)
        return c
    u=(t-.47)/.53
    # The leaf peels off the floor, rides the air, and settles.
    up=math.sin(math.pi*min(1.,u*1.12))**.8 if u<.893 else 0.
    side=30*math.sin(u*9)*up
    settle=smoothstep((u-.62)/.27)
    wave=round(u*11,2)
    limp=lerp(1.35,.42,settle)
    def field(a,b,d):return leaf(a,b,d,wave if u<.9 else 9.9,limp)
    cast(c,view,'leaf',field,(-86,-34,86,34),(x+10+side,GROUND-8-104*up),18*math.sin(u*9+1.1)*up,tones=GOLD,
         key=('leaf',wave if u<.9 else 9.9,round(limp,3)),decal=leaf_marks)
    if u>=.86:c.align_ground(GROUND+3)
    for j in range(5):
        # Flecks of leaf come down after it.
        f=min(1.,u*1.05+.05*j)
        a=(-1)**j*(26+17*j)
        with c.part(f'fleck_{j}',at=(x+a+9*math.sin(7*f+j),GROUND-1-(74-9*j)*max(0.,math.sin(math.pi*f))),degrees=220*f*(-1)**j,key=('fleck',j%2)):
            r=4.+j%2;c.poly([(-r,-1.2),(0,-2.6),(r,.4),(.3*r,2.2)],'#ffd95e','#46201a',1.1)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'gold',plan='Hexapod',mass='Heavy',motion='Walk',traits=['insect'],preset='gold_elemental_toss',
    look='A horned leaf bug of gold: a rhinoceros beetle whose folded wings are two veined gold leaves.',
    play='A slow armored beetle. It lowers its horn, slides forward and tosses its target. A hammer beats it into gold leaf on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE,gaits={'walk':WALK,'run':RUN})


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
