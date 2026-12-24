"""Ruthenium, the metal Ru: a kangaroo that boxes, with a joey that boxes.

The symbol of ruthenium is Ru. The metal hardens other metals. A red dye,
ruthenium red, gives the gloves their color. On defeat it is knocked out. The
joey climbs out, counts, and throws in the towel.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, lerp_tuple, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import cast, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, metadata, mix, publish, scene, star, track, tube

TARGET_NAME = 'ruthenium_elemental'
FRAME_SIZE = (400, 290)
CX, GROUND = 190., 256.
BODY_BOX = (142, 116, 238, 259)
YAW = 58.
WINDUP, ACTIVE, RECOVERY = .52, .16, .66
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',20,70),('walk',16,62),('run',14,50),('turnaround',13,40),('notice',10,55),
        ('windup',13,40),('attack_side',34,40),('hit',8,60),('death',56,60),('death_idle',1,200)]
WALK, RUN = Gait(stride=30.,stance=.50,lift=15.), Gait(stride=48.,stance=.36,lift=25.)
RUTHENIUM = Tones(shadow=(38,40,58),base=(80,86,110),light=(140,150,178),stroke=(226,234,248))
RED = Tones(shadow=(116,12,44),base=(200,34,66),light=(244,96,104),stroke=(255,214,204))
INK = Ink(edge=(16,14,26),crease=1.6)
CREAM = (255,250,236)


def torso(x,y,z):
    d=blend(ellipsoid(x,y,z,(0,18,-8),(23,25,22)),ellipsoid(x,y,z,(0,-16,2),(19,20,16)),14)
    return blend(d,tube(x,y,z,[(0,-30,6,10),(0,-42,12,8.5)]),6)


def torso_marks(x,y,z,rgb):
    rgb=rgb.copy()
    mix(rgb,(z>6)&(np.abs(x)<16-.012*(y-6)**2)&(y>-26)&(y<12),(116,124,152))
    q=x*.7+y*.8;mix(rgb,(y>14)&((q+6)%36<4),RUTHENIUM.light)
    return rgb


def pouch(x,y,z):
    return np.maximum(ellipsoid(x,y,z,(0,25,11),(18,16,14)),13+.020*x*x-y)


def pouch_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,np.abs(y-15.6-.020*x*x)<1.1,DARK);return rgb


def head(lid,x,y,z):
    return blend(ellipsoid(x,y,z,(0,-52,16),(12,12.5,13)),tube(x,y,z,[(0,-48,24,9),(0,-45,36,6.6)]),4)


def head_marks(lid,x,y,z,rgb):
    rgb=rgb.copy()
    eyes(rgb,(z>16)&(y<-44)&(y>-66),x,y,(6.8,-54),(5.4,5.),CREAM,lid,slope=.45,cover=-1.,pupil=.4,look=.6)
    mix(rgb,(z>38)&(np.hypot(x/5.,(y+48)/3.2)<1),DARK)
    mix(rgb,(z>28)&(np.abs(y+41.4-.03*x*x)<.9)&(np.abs(x)<6),DARK)
    return rgb


def ear(side):
    return lambda x,y,z:ellipsoid(x*.97+side*(y+60)*.24,y,z,(side*6,-76,8),(5.4,17,3.6))


def ear_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,(z>8.6)&(np.abs(np.abs(x)*.97+(y+60)*.24-6)<2.7),(200,96,112));return rgb


def joey(lid,x,y,z):
    X=np.abs(x)
    d=blend(ellipsoid(x,y,z,(0,3,20),(9,8.5,8.5)),ellipsoid(x,y,z,(0,6,27.5),(5,4,5)),2)
    d=blend(d,ellipsoid(X*.97+(y+4)*.2,y,z,(4,-11,17),(3.2,9.5,2.4)),1.5)
    return blend(d,ellipsoid(x,y,z,(0,15,17),(9,9,8)),3)


def joey_marks(lid,x,y,z,rgb):
    rgb=rgb.copy();X=np.abs(x)
    f=(z>21)&(y>-6)&(y<9)
    if lid==1:mix(rgb,f&(np.abs(y-1.4)<.7)&(np.abs(X-3.9)<2.2),DARK)
    else:
        mix(rgb,f&(np.hypot(X-4.1,y-1.2)<2.5),CREAM);mix(rgb,f&(np.hypot(X-3.8,y-1.5)<1.2),DARK)
    mix(rgb,(z>31)&(np.hypot(x/2.4,(y-4.6)/1.7)<1),DARK)
    return rgb


def cub(lid,x,y,z):
    """The joey on its own feet."""
    X=np.abs(x)
    d=blend(joey(lid,x,y,z),ellipsoid(x,y,z,(0,20,15),(9,12,9)),4)
    d=blend(d,ellipsoid(X,y,z,(6,31,20),(4,3.2,9)),2)
    d=blend(d,tube(x,y,z,[(0,26,8,5),(0,31,-6,2.4)]),2)
    return blend(d,capsule(X,y,z,(8,12,18),(10,11,27),3,3),1)


def small_glove(side):
    return lambda x,y,z:ellipsoid(x,y,z,(side*10.5,9,32),(6.,5.8,6.))


def glove(side):
    def field(x,y,z):
        d=blend(ellipsoid(x,y,z,(side*15,-22,42),(11.8,11.2,12.2)),ellipsoid(x,y,z,(side*7.5,-25,45),(5,7,6)),3)
        return blend(d,capsule(x,y,z,(side*18,-14,34),(side*20,-10,29),7,7.6),1)
    return field


def glove_marks(x,y,z,rgb):
    rgb=rgb.copy();mix(rgb,(np.abs(y*.8-z*.6+31.5)<1.3)&(np.abs(x)>9),(255,240,236));return rgb


def shade(x,y,z,rgb):
    return rgb


BONES = {
    'torso':Bone((0,12,-6),None,torso,(-40,-76,42,46),torso_marks),
    'tail':Bone((0,28,-24),'torso',lambda x,y,z:tube(x,y,z,[(0,28,-24,15),(0,46,-46,11.5),(0,50,-58,10)],4),(-58,-26,28,48),shade,layer=-24,root=17),
    'tip':Bone((0,50,-58),'tail',lambda x,y,z:np.maximum(tube(x,y,z,[(0,50,-58,10),(0,54,-76,7),(0,57,-98,3.5)],4),y-FLOOR),(-62,-20,24,28),shade,layer=-25,root=12),
    'head':Bone((0,-42,12),'torso',head,(-28,-38,52,24),head_marks,layer=14,root=9,varies=True),
    'ear_+1':Bone((6,-62,9),'head',ear(1),(-22,-46,26,14),ear_marks,layer=-14,root=5),
    'ear_-1':Bone((-6,-62,9),'head',ear(-1),(-22,-46,26,14),ear_marks,layer=4,root=5),
    'joey':Bone((0,14,18),'torso',joey,(-24,-46,30,20),joey_marks,layer=20,varies=True),
    'pouch':Bone((0,24,10),'torso',pouch,(-30,-26,32,30),pouch_marks,layer=44),
}
for s in (-1,1):
    BONES[f'mitt_{s:+d}']=Bone((s*10,13,25),'joey',small_glove(s),(-18,-18,22,14),None,layer=52 if s<0 else 30,tones=RED)
    f=40 if s<0 else -22
    BONES[f'arm_{s:+d}']=Bone((s*16,-20,4),'torso',lambda x,y,z,s=s:tube(x,y,z,[(s*16,-20,4,8),(s*29,-4,14,6.6)]),(-26,-18,30,34),shade,layer=f,root=11)
    BONES[f'fore_{s:+d}']=Bone((s*29,-4,14),f'arm_{s:+d}',lambda x,y,z,s=s:tube(x,y,z,[(s*29,-4,14,6.6),(s*18,-14,33,6)]),(-24,-28,34,18),shade,layer=f+1,root=8)
    BONES[f'glove_{s:+d}']=Bone((s*18,-15,34),f'fore_{s:+d}',glove(s),(-28,-32,32,22),glove_marks,layer=f+24,tones=RED)
    g=26 if s<0 else -30
    BONES[f'thigh_{s:+d}']=Bone((s*21,16,0),'torso',lambda x,y,z,s=s:blend(ellipsoid(x,y,z,(s*21,24,0),(11,20,19)),capsule(x,y,z,(s*22,30,-6),(s*23,38,-12),9,8),3),(-32,-22,32,46),shade,layer=g,root=13)
    BONES[f'shin_{s:+d}']=Bone((s*23,38,-12),f'thigh_{s:+d}',lambda x,y,z,s=s:tube(x,y,z,[(s*23,38,-12,8),(s*23,54,-10,6)]),(-20,-16,22,30),shade,layer=g-1,root=9)
    BONES[f'foot_{s:+d}']=Bone((s*23,55,-9),f'shin_{s:+d}',lambda x,y,z,s=s:np.maximum(blend(ellipsoid(x,y,z,(s*23,57,12),(7.6,5.6,27)),ellipsoid(x,y,z,(s*23,55,-9),(6,6,6)),3),y-FLOOR),(-22,-16,50,16),shade,layer=g-2,root=6)
PUPPET = Puppet(TARGET_NAME,RUTHENIUM,INK,BONES,home=YAW,center=CX,ground=GROUND,box=BODY_BOX,sink=2)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    coil: float = 0.
    jab: float = 0.
    cross: float = 0.
    guard: float = 0.
    alert: float = 0.
    hurt: float = 0.
    bob: float = 0.
    lid: int = 0
    small: int = 0
    impact: float = 0.


def pose(row,i,n):
    t=clock(row,i,n)
    if row=='idle':return Pose(t,bob=1.,lid=1 if .82<t<.90 else 0,small=1 if .40<t<.48 else 0)
    if row in ('walk','run'):return Pose(t,move=.62 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=track(t,[(0,0),(.4,1),(1,.5)]),guard=track(t,[(0,0),(.7,1),(1,1)]),lid=-1 if t<.7 else 0)
    if row in ('windup','attack_side'):
        s=i*.040/TOTAL;u=s/A
        # A quick jab finds the range. The cross does the work.
        return Pose(jab=track(u,[(.10,0),(.32,1),(.40,1),(.62,0)]),coil=track(u,[(.30,0),(.72,1),(.88,1.08),(1,0)]) if u<1 else 0.,
                    cross=track(s,[(0,0),(.88*A,0),(A,1),(B,1),(B+.16,.22),(1,0)]),guard=1-track(s,[(B+.1,0),(1,1)]),
                    lid=-1 if .85<u<1.25 else 0,impact=0. if s<A else max(0.,1-(s-A)/.20))
    return Pose(hurt=math.sin(math.pi*t),lid=1)


def hop(gait,t):
    """The height of the body in a hop, and how much its legs give."""
    u=(t-gait.stance)/(1-gait.stance)
    return (math.sin(math.pi*u),0.) if 0<u<1 else (0.,math.sin(math.pi*min(1.,t/gait.stance)))


def standing(p,yaw=YAW,*,joey_out=False,extra=None):
    c=scene(sys.modules[__name__]);view=PUPPET.view(yaw);turn=view.turn
    wave=math.tau*p.t;gait=RUN if p.move>.9 else WALK
    bx,by=PUPPET.base(view)
    air,give=hop(gait,p.t%1.) if p.move else (0.,0.)
    high=(22 if p.move<.9 else 36)*air
    bounce=p.bob*2.4*abs(math.sin(wave*2))
    root=(bx+turn*(-9*p.coil+24*p.cross+7*p.jab-10*p.hurt),
          by-high+8*give*bool(p.move)-bounce+7*p.coil+3*p.cross-5*p.alert+3*p.hurt)
    lean=16*p.move*(.4+.6*air)-9*p.coil+17*p.cross+6*p.jab-13*p.hurt-7*p.alert
    goals={}
    for s in (-1,1):
        foot=f'foot_{s:+d}'
        # Both feet leave the floor together.
        x,y=PUPPET.step(view,foot,gait if p.move else None,p.t,0. if s<0 else .04)
        x+=turn*((-7 if s<0 else 13)*p.cross)
        goals[f'thigh_{s:+d}']=(f'shin_{s:+d}',foot,(x,y-(10*air if p.move else 0)),None,(34*air-8*give)*bool(p.move)+(11*p.cross if s<0 else 0))
        gx,gy=(root[0]+view.project(s*14,0,37)[0],root[1]-26-3*s)
        circle=p.bob*3
        gx+=circle*math.cos(wave+(0 if s<0 else 2.4));gy+=circle*math.sin(wave+(0 if s<0 else 2.4))-bounce*.4+8*air
        gx-=turn*7*p.alert;gy-=9*p.alert+6*p.hurt
        if s>0:
            gx+=turn*(45*p.jab-9*p.cross);gy-=7*p.jab
        else:
            gx+=turn*(-37*p.coil+60*p.cross);gy+=10*p.coil-4*p.cross
        goals[f'arm_{s:+d}']=(f'fore_{s:+d}',f'glove_{s:+d}',(gx,gy),None,-9*p.coil*(s<0)+6*p.cross*(s<0))
    late=math.sin(wave*2-1.)
    swing=(-13*air+9*give)*bool(p.move)
    world=PUPPET.solve(view,root,deg=lean,goals=goals,
        rot={'head':-lean*.65-10*p.hurt+6*p.coil+p.bob*1.5*math.sin(wave*2),'ear_-1':-12*p.move*air-9*p.cross+15*p.hurt+3*late*p.bob,
             'ear_+1':-16*p.move*air-11*p.cross+18*p.hurt+3*late*p.bob,'tail':-lean*.8+swing+4*p.cross,'tip':-lean*.1+swing*.9+3*late*p.bob,
             'joey':-lean*.4+5*late*p.bob,'mitt_-1':-26*p.cross+10*math.sin(wave*3)*p.bob,'mitt_+1':-34*p.jab+10*math.sin(wave*3+2)*p.bob},
        shift={'joey':(0,-3*late*p.bob-6*p.alert+7*give*bool(p.move)-5*air),'mitt_-1':(7*p.cross+4*math.sin(wave*3)*p.bob,-3*p.cross),'mitt_+1':(7*p.jab+4*math.sin(wave*3+2)*p.bob,-3*p.jab)})
    skip=('joey','mitt_-1','mitt_+1') if joey_out else ()
    PUPPET.paint(c,view,world,variants={'head':p.lid,'joey':p.small},skip=skip,
        layers={'glove_-1':80} if p.cross>.2 else {'glove_-1':30} if p.coil>.4 else None)
    if p.impact>.3:star(c,'blow',add(world['glove_-1'][0],(turn*30,-9)),36*p.impact,'#fff1ec',9)
    return c


def lying(world,view,k):
    """Turn the solved figure about its heel, onto its back."""
    pivot=(CX-22,GROUND-4)
    out={}
    for name,(at,deg) in world.items():
        x,y=rotate_point((at[0]-pivot[0],at[1]-pivot[1]),-82*k)
        out[name]=((pivot[0]+x+34*k,pivot[1]+y-8*k),deg-82*k)
    return out


def dying(t):
    if t<.12:
        u=t/.12
        return standing(Pose(hurt=smoothstep(u*1.4),lid=2 if u>.5 else 1,small=0))
    c=scene(sys.modules[__name__]);view=PUPPET.view();turn=1.
    bx,by=PUPPET.base(view)
    u=(t-.12)/.88
    # It sways, and sways, and goes over like a tree.
    sway=math.sin(u*math.tau*4.2)*7*(1-smoothstep(u/.26))*(u<.26)
    fall=min(1.,max(0.,(u-.17)/.13));k=fall*fall
    bump=.06*math.sin(math.pi*min(1.,max(0.,(u-.30)/.05)))
    root=(bx-9+sway,by+3)
    goals={}
    for s in (-1,1):
        x,y=PUPPET.step(view,f'foot_{s:+d}')
        goals[f'thigh_{s:+d}']=(f'shin_{s:+d}',f'foot_{s:+d}',(x,y),None,0.)
        # The gloves drop, then lie out over its head.
        loose=lerp_tuple((root[0]+14+4*s,root[1]+6),(root[0]+16,root[1]-88) if s>0 else (root[0]-4,root[1]+14),k)
        goals[f'arm_{s:+d}']=(f'fore_{s:+d}',f'glove_{s:+d}',loose,None,-50*k)
    world=PUPPET.solve(view,root,deg=-9+1.2*sway,goals=goals,
        rot={'head':-13+2*sway-9*k,'ear_-1':22+16*k,'ear_+1':28+16*k,'tail':10-66*k,'tip':6-24*k})
    world=lying(world,view,k-bump)
    out=u>.36
    skip=['joey','mitt_-1','mitt_+1'] if out else []
    PUPPET.paint(c,view,world,variants={'head':2,'joey':0},skip=skip)
    if u<.98:
        # Stars go round its head until the count is over.
        hx,hy=world['head'][0];hx,hy=hx+lerp(9,-22,k),hy+lerp(-34,-13,k)
        for j in range(3):
            a=u*math.tau*4.5+j*math.tau/3
            star(c,f'dizzy_{j}',(hx+24*math.cos(a),hy+7*math.sin(a)-6*k),8,'#ffe27a',5,'#5c4210')
    if .30<u<.46:puffs(c,(CX-60,0),1-(u-.30)/.16,62,GROUND)
    if out:
        # The joey: out in one hop, then one, two, three, and the towel.
        v=(u-.36)/.64
        jump=min(1.,v/.14)
        x=lerp(bx+20,bx+82,jump);y=lerp(by+8,GROUND-26,jump)-34*math.sin(math.pi*jump)
        count=max(0.,min(1.,(v-.18)/.36));beat=math.sin(count*3*math.pi) if 0<count<1 else 0.
        throw=smoothstep((v-.58)/.07)*(1-smoothstep((v-.72)/.12))
        # One hop for each number, with a glove up.
        y=GROUND-31*math.cos(math.radians(PUPPET.tilt))-(34*math.sin(math.pi*jump) if jump<1 else 9*abs(beat))
        # It keeps the track of the joey, which owns the small gloves.
        cast(c,view,'joey',lambda a,b_,d:cub(0,a,b_,d+16),(-34,-34,34,40),(x,y),-7*throw+3*beat,tones=RUTHENIUM,
             key=('cub',1 if v>.86 else 0),parent='torso',decal=lambda a,b_,d,rgb:joey_marks(1 if v>.86 else 0,a,b_,d+16,rgb))
        for s in (-1,1):
            up=abs(beat)*30 if s<0 else 0.
            PUPPET.piece(c,view,f'mitt_{s:+d}',(x+(6 if s<0 else 13)+(15*throw if s<0 else 5*throw),y+13-up-22*throw*(s<0)),-40*(up>8)-50*throw*(s<0))
        w=(v-.61)/.24
        if w>0:
            w=min(1.,w)
            tx=lerp(x+10,world['head'][0][0]-13,w);ty=lerp(y-24,world['head'][0][1]-10,w)-52*math.sin(math.pi*w)
            still=w>=1
            with c.part('towel',at=(tx,ty),degrees=0 if still else 420*w,key=('towel',still)):
                if still:c.poly([(-19,-7),(-8,-11),(5,-10),(17,-6),(20,3),(17,15),(9,10),(2,15),(-7,10),(-14,16),(-20,6)],'#f6f3ee','#2a2534',1.8);c.line([(-13,-3),(-12,9)],'#c83246',2.4);c.line([(12,-3),(13,8)],'#c83246',2.4)
                else:c.poly([(-15,-8),(-3,-11),(13,-7),(15,5),(4,9),(-13,7)],'#f6f3ee','#2a2534',1.8);c.line([(-9,-7),(-8,5)],'#c83246',2.4)
    return c


def render_frame(row,i,n):
    if row in ('death','death_idle'):return dying(1. if row=='death_idle' else clock(row,i,n)).finish()
    return standing(pose(row,i,n),turn_yaw(YAW,i,n) if row=='turnaround' else YAW).finish()


ACTOR_METADATA = metadata(TARGET_NAME,'ruthenium',plan='Biped',mass='Medium',motion='Hop',traits=['kangaroo','boxer'],preset='ruthenium_elemental_cross',
    look='A dark metal kangaroo in deep red boxing gloves. The joey in its pouch has a small pair of its own.',
    play='It hops in, jabs to find the range and throws a heavy cross. It is counted out on defeat.',
    windup=WINDUP,active=ACTIVE,total=TOTAL)


def render(out_dir,**opts):
    return publish(PUPPET,ROWS,render_frame,out_dir,ACTOR_METADATA,frame_size=FRAME_SIZE)


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
