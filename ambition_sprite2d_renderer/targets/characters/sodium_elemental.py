"""Sodium, a pat of soft metal with one fresh cut.

Sodium is soft enough to cut with a knife. The cut face shines, and the rest
has a pale crust, because the metal tarnishes in minutes. The body squashes
and stretches as one soft lump.

NO FIRE IS DRAWN HERE. The game lights the character during its burst and its
death: see ``sodium_elemental`` in the content pack's ``ignition_looks``. On
defeat the metal melts into a ball, skitters and spits as sodium does on
water, shrinks, and pops. A dry crust is left.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

import numpy as np

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, frame_phase, lerp, rotate_point, smooth_track as track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import View, cast, hang, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, carve, ellipsoid, planes
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'sodium_elemental'
FRAME_SIZE = (352, 236)
CX, GROUND = 140., 204.
# The heavy side of the ink ends here.
SOLE = 206.
BODY_BOX = (90, 86, 190, 206)
YAW = 44.
WINDUP, ACTIVE, RECOVERY = .44, .22, .78
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,65),('walk',24,50),('run',24,38),('turnaround',13,35),('notice',10,55),
        ('windup',15,29),('attack_side',48,30),('hit',9,55),
        ('death',44,50),('death_idle',1,200)]
LOOPS = {'idle','walk','run','death_idle'}
WALK = Gait(stride=28, stance=.66, lift=9)
RUN = Gait(stride=40, stance=.56, lift=14)
SODIUM = Tones(shadow=(146,134,150),base=(208,202,192),light=(238,234,220),stroke=(255,253,244))
INK = Ink(edge=(40,32,42),crease=1.7)
CUT, SHEEN, STREAK = (196,206,218), (236,242,246), (150,162,184)
DARK, EYE, TOOTH = (50,32,40), (255,204,44), (250,241,208)
# The ball leaves the floor of the frame at these phases of the death.
SINK, POP = .30, .80


@dataclass(frozen=True)
class Pose:
    t: float=0.
    move: float=0.
    ready: float=0.
    strike: float=0.
    recover: float=0.
    alert: float=0.
    hurt: float=0.
    squash: float=0.
    lid: float=0.
    mouth: str='grin'


def pose(anim,i,n):
    t=frame_phase(i,n,anim in LOOPS)
    if anim=='idle':
        # It cannot keep still: two quick breaths, then a glance.
        return Pose(t,squash=.045*math.sin(2*math.tau*t),lid=track(t,[(0,0),(.55,0),(.61,1),(.67,0),(1,0)]))
    if anim in ('walk','run'):
        k=.65 if anim=='walk' else 1.
        return Pose(t,move=k,squash=.075*k*math.cos(2*math.tau*t),mouth='grin' if k<1 else 'open')
    if anim=='turnaround':return Pose()
    if anim=='notice':
        return Pose(alert=track(t,[(0,0),(.4,1),(1,.6)]),squash=track(t,[(0,0),(.22,.16),(.5,-.12),(.8,.03),(1,0)]),lid=-1,mouth='open')
    if anim=='windup':
        u=t*A*.94
        return burst(u)
    if anim=='attack_side':return burst(t)
    if anim=='hit':
        k=math.sin(math.pi*t);return Pose(hurt=k,lid=1,squash=.10*k,mouth='grit')
    raise ValueError(anim)


def burst(t):
    launch=A-.075/TOTAL
    return Pose(ready=track(t,[(0,0),(.78*launch,1),(launch,1),(A,0),(1,0)]),
        strike=track(t,[(0,0),(launch,0),(A,1),(B,1),(B+.13,.3),(1,0)]),
        recover=track(t,[(0,0),(B,0),(B+.15,1),(1,0)]),
        squash=track(t,[(0,0),(.70*launch,.20),(launch,.23),(A,-.16),(B,-.06),(B+.12,.13),(B+.28,-.03),(1,0)]),
        lid=0. if t<.02 else -1. if t<B+.1 else 1. if t<B+.22 else 0.,mouth='grit' if .02<t<launch else 'open' if t<B+.1 and t>=launch else 'grin')


# The metal. The floor is y = 0 of a foot, and y = 32 of the body.

def pat(x,y,z,mouth='grin'):
    lump=1.5*np.sin(x*.16+1)*np.sin(y*.19)*np.sin(z*.17+2)
    d=planes(x,y,z,[((0,-.22,1),25),((0,-1,-.30),40),((1,-.12,-.05),37),((-1,-.02,-.05),36),((0,1,.1),32),((0,-.1,-1),30),((-.8,-1,0),51)],9)+lump
    d=carve(d,planes(x,y,z,[((0,.22,-1),-24.2)],1),1)
    # A thumb was here.
    return carve(d,ellipsoid(x,y,z,(38,-6,-8),(7,10,9)),5)


def smile(x,y,mouth):
    """The mouth on the cut face: whether a point is in it, and its teeth."""
    if mouth=='grin':
        m=(np.abs(y-13+.012*x*x)<6.4-.018*x*x)&(np.abs(x)<18.5)
        return m,m&(y-13+.012*x*x<-1.3)
    if mouth=='open':
        m=(x/13.)**2+((y-14)/9.5)**2<1
        return m,m&(y<8.6+.01*x*x)
    v=np.abs(y-13-.006*x*x)
    return (np.abs(x)<17.5)&(v<5.4),(np.abs(x)<15.6)&(v<3.5)


def skin(mouth,lid,cut_face=True):
    def marks(x,y,z,rgb):
        rgb=rgb.copy();X=np.abs(x)
        def mix(k,color):
            k=np.clip(k*1.,0,1)[:,None]
            rgb[:]=rgb*(1-k)+np.asarray(color,float)*k
        cut=(z*.976-.215*y>21.6)&(z>8)&(y<34)&(X<38)&cut_face
        crust=np.sin(x*.31+2*np.sin(y*.17))+np.sin(y*.37+z*.29+1)+np.sin(z*.23-x*.19)
        mix((~cut)&(np.abs(crust)<.10)&(np.sin(x*.09+y*.07+z*.05)>.1),SODIUM.shadow)
        if not cut_face:return rgb
        band=x*.8+y*.75
        mix(cut,CUT);mix(cut&((band+12)%46<17),SHEEN);mix(cut&((band+40)%46<4),STREAK)
        m,teeth=smile(x,y,mouth)
        front=cut&(z>14)
        mix(front&m,DARK);mix(front&teeth&(np.abs((X%7)-3.5)<3),TOOTH)
        # Round eyes under a heavy lid that slopes to the middle.
        u,v=X-14,y+10
        ball=front&((u/9.2)**2+(v/8.6)**2<1)
        mix(ball,DARK)
        if lid<1:
            inner=front&((u/7.4)**2+(v/6.8)**2<1)&(v>(-3+.32*-u if lid==0 else -6.2-.15*u))
            mix(inner,EYE);mix(inner&(np.hypot(u+1.,v-(1.2 if lid==0 else 0))<(2.5 if lid==0 else 1.9)),DARK)
        else:
            mix(ball,CUT);mix(ball&(np.abs(v-1-.05*u*u)<1.5),DARK)
        return rgb
    return marks


def arm_bar(length,r0,r1):
    return lambda x,y,z:capsule(x,y,z,(0,0,0),(0,length,0),r0,r1)


def mitt(x,y,z):
    return blend(ellipsoid(x,y,z,(0,5,0),(14,13,14)),ellipsoid(x,y,z,(-3,-1,11),(6.5,8,6.5)),4)


def foot(x,y,z):
    d=blend(capsule(x,y,z,(0,-26,-3),(0,-9,-2),11.5,10.5),ellipsoid(x,y,z,(0,-6,4),(14.5,8.5,18)),5)
    return np.maximum(d,y)


ARM=(24.,22.)


def standing(p,yaw,*,dx=0.):
    c=PartScene(sys.modules[__name__],subpixel=True)
    view=View(yaw,INK,YAW)
    P,turn=view.project,view.turn
    wave=math.tau*p.t
    gait=RUN if p.move>.9 else WALK
    tall=1-p.squash
    lift=0.
    if p.move:
        # Both feet leave the floor in a run. It bounces more than it walks.
        lift=p.move*3.4*max(0.,math.sin(2*wave+.6))
    root=(CX+dx+turn*(-13*p.ready+20*p.strike-10*p.hurt+3*p.recover),GROUND-31-32*tall-lift-5*p.strike+3*p.ready)
    lean=turn*(-12*p.ready+15*p.strike-13*p.hurt+5*p.move-3*p.alert)+p.move*3*math.sin(wave)
    def at(x,y,z=0.):return add(root,rotate_point(P(x,y*tall,z),lean))
    feet={}
    for side in sorted((-1,1),key=lambda s:view.near(s,0)):
        fx,fl=gait.foot_offset(p.t,0. if side<0 else .5) if p.move else (0.,0.)
        stance=side*(20+3*p.ready+3*max(0.,p.squash)*10)
        sx,sy=P(stance,0,-3+fx+side*-9*p.strike)
        at_floor=(CX+dx+sx+turn*(5*p.strike-3*p.ready),GROUND-3+.35*sy-fl)
        cast(c,view,f'leg_{side:+d}',foot,(-26,-44,26,16),at_floor,turn*(-fl*1.6),tones=SODIUM,key=('foot',),parent='body',decal=skin('',0,False))
    def arm(side,upper=True,lower=True):
        shoulder=at(side*33,-6)
        x,y,z=side*51,24,14
        z+=15*p.move*math.sin(wave+(math.pi if side<0 else 0));y-=4*p.move
        y-=17*p.alert+8*p.hurt
        if side>0:
            x+=-4*p.ready-22*p.strike;y+=-22*p.ready-9*p.strike;z+=-34*p.ready+40*p.strike
        else:
            x+=4*p.ready;y+=-26*p.ready-2*p.strike;z+=14*p.ready-26*p.strike
        goal=add(root,rotate_point(P(x,y*tall,z),lean*.5))
        # The elbow points behind the body, and out from the front.
        bend=side if abs(turn)<.4 else (-1. if turn>0 else 1.)
        elbow,hand=two_bone_ik_points(shoulder,goal,*ARM,bend,extension_margin=.03)
        n=f'arm_{side:+d}'
        if upper:cast(c,view,n+'_upper',arm_bar(ARM[0],10.,9.2),(-18,-18,18,44),shoulder,hang(shoulder,elbow),tones=SODIUM,key=('upper',),root=13.,parent='body',decal=skin('',0,False))
        if not lower:return hand
        cast(c,view,n+'_fore',arm_bar(ARM[1],9.4,10.),(-18,-18,18,42),elbow,hang(elbow,hand),tones=SODIUM,key=('fore',),root=11.5,parent=n+'_upper',decal=skin('',0,False))
        cast(c,view,n+'_mitt',mitt,(-24,-20,24,28),hand,hang(elbow,hand)*.8,tones=SODIUM,key=('mitt',),root=10.5,parent=n+'_fore',decal=skin('',0,False))
        return hand
    far=1 if yaw>=0 else -1
    # In the punch the far arm comes round the body: only its fist is in front.
    round_=far==1 and p.strike>.25
    arm(far,lower=not round_)
    lid=-1 if p.lid<-.5 else 1 if p.lid>.5 else 0
    cast(c,view,'body',lambda *q:pat(*q),(-62,-60,62,48),root,lean,tones=SODIUM,key=('pat',p.mouth,lid),decal=skin(p.mouth,lid),scale_y=tall)
    hands={-far:arm(-far)}
    if far==1:hands[far]=arm(far,upper=False,lower=round_)
    if p.strike>.3:
        # The slap of soft metal. The fire of the burst is the game's.
        hand=hands[1];k=min(1.,(p.strike-.3)/.5)
        for j,a in enumerate((-58,-22,16,52)):
            v=rotate_point((turn*(24+9*(j%2)),0),turn*a)
            with c.part(f'snap_{j}',at=add(hand,v),degrees=turn*a+(180 if turn<0 else 0),key=('snap',round(k*6))):
                c.poly([(-9*k,-1.7),(10*k,0),(-9*k,1.7)],'#fff6ce',None)
    return c


def bead(m,wobble):
    """The melted metal. m runs from the lump to a ball; wobble rings it."""
    r=lerp(37.,29.,m)
    def field(x,y,z):
        ball=ellipsoid(x,y-lerp(0,63-r+0,1),z,(0,0,0),(r*(1+wobble),r*(1-wobble),r*(1+wobble)))
        lump=pat(x,y-lerp(4,34,m),z)
        legs=np.minimum(foot(np.abs(x)-24,y-63,z+3),1e3)
        soft=blend(lump,legs,10+20*m)
        d=soft*(1-m)+ball*m
        return np.maximum(d,y-63)
    def marks(x,y,z,rgb):
        # Molten sodium is bright: the crust slides off as the ball forms.
        dull=skin('open',-1)(x,y-lerp(4,34,m),z,rgb) if m<.45 else rgb
        band=x*.8+y*.75
        bright=rgb*.35+np.asarray(CUT,float)*.65
        bright=np.where((((band+18)%60)<15)[:,None],np.asarray(SHEEN,float),bright)
        # The melt line climbs from the floor. It is a clean cut.
        line=lerp(70.,-30.,smoothstep(m/.45))+4*np.sin(x*.17+1)+2*np.sin(x*.41)
        out=np.where((y>line)[:,None],bright,dull)
        if m>=.24:
            # The face slides down with the metal.
            X=np.abs(x);cy=lerp(lerp(4,34,m)-8,63-r-3,smoothstep((m-.22)/.4))
            on=z>r*.40
            u,v=X-10.5,y-cy
            ball_eye=on&((u/8.4)**2+(v/8.8)**2<1);white=on&((u/6.8)**2+(v/7.2)**2<1)
            out[ball_eye]=DARK;out[white]=EYE;out[white&(np.hypot(u+.5,v)<2.)]=DARK
            m_=on&((x/6.5)**2+((y-cy-15)/5.)**2<1);out[m_]=DARK
        return out
    return field,marks


def crust(x,y,z):
    """What is left: a broken dish of dry crust."""
    lip=1+.10*np.sin(3*np.arctan2(z,x)+1)+.07*np.sin(8*np.arctan2(z,x))
    d=ellipsoid(x,y,z,(0,0,0),(40,9,34))+(1-lip)*14
    d=carve(d,ellipsoid(x,y,z,(3,-9,3),(27,9,22)),2)
    for a,s,h in ((20,34,11),(95,30,8),(160,36,13),(230,31,9),(300,35,12)):
        cx,cz=s*math.cos(math.radians(a)),s*.86*math.sin(math.radians(a))
        d=blend(d,planes(x-cx,y,z-cz,[((1,-.4,0),6),((-1,-.3,.2),6),((0,-1,.25),h),((0,-.2,1),6),((0,-.2,-1),5),((0,1,0),4)],1.5),2)
    return np.maximum(d,y)


def dying(t):
    view=View(YAW,INK,YAW)
    if t<SINK*.45:
        u=t/(SINK*.45)
        # It feels the damp, looks up, and starts to shake.
        shake=2.6*math.sin(u*math.tau*4.5)*u
        return standing(Pose(alert=.8*smoothstep(u*1.6),squash=.05*math.sin(u*math.tau*3)+.10*u,lid=-1,mouth='open'),YAW,dx=shake)
    c=PartScene(sys.modules[__name__],subpixel=True)
    if t<POP:
        m=smoothstep((t-SINK*.45)/(SINK*.75))
        run=max(0.,(t-SINK)/(POP-SINK))
        # It skitters on its own gas, a little farther each way, as it burns down.
        x=CX+m*24*math.sin(run*math.tau*2.25)*(.55+.45*run)
        size=lerp(1.,.42,run**1.3)
        hop=abs(math.sin(run*math.tau*4.5))*9*(1-run)*m
        ring=round(.10*math.sin(run*math.tau*9)*m*(1-.4*run),2)
        field,marks=bead(m,ring)
        spin=math.cos(run*math.tau*2.25)*9*m
        # One raster, drawn small as the metal is used up.
        with_size=(lambda x,y,z:field(x/size,63+y/size,z/size)*size)
        cast(c,view,'bead',with_size,(-66*size-6,-122*size-6,66*size+6,14),(x,GROUND-hop),spin,tones=SODIUM,
             key=('bead',round(t,4)),decal=lambda x,y,z,rgb:marks(x/size,63+y/size,z/size,rgb))
        c.align_ground(SOLE-hop)
        # White vapor, drawn as cartoon puffs behind the ball.
        if m>.3:
            trail=c.ops;c.ops=[]
            for j in range(7):
                f=(run*5+j/7)%1.
                px=x-24*math.cos(run*math.tau*2.25)*f+((j*37)%29-14)*size
                r=(3+7*math.sin(math.pi*f))*(.6+.4*size)
                with c.part(f'vapor_{j}',at=(px,GROUND-10-34*size-46*f),key=('vapor',round(r))):
                    r=round(r);c.oval((0,0),r,r*.92,'#f3efe6','#6b5f6e',1.5)
            c.ops+=trail
        return c
    u=(t-POP)/(1-POP)
    grow=smoothstep(min(1.,u/.25))
    cast(c,view,'crust',crust,(-52,-24,52,14),(CX+13,GROUND),0.,tones=SODIUM,key=('crust',),decal=skin('',0,False),scale_y=max(.15,grow))
    c.align_ground(SOLE)
    if u<.42:
        k=u/.42
        # The pop: a cartoon star of white vapor.
        r=16+34*smoothstep(k*1.5)
        for j in range(9):
            a=-90+(j-4)*27
            v=rotate_point((r*(1+.18*(j%2)),0),a)
            q=round(11*(1-k)**.7)
            if q>1:
                with c.part(f'vapor_{j}',at=add((CX+13,GROUND-14),v),key=('vapor',q)):
                    c.oval((0,0),q,q*.92,'#f3efe6','#6b5f6e',1.5)
    for j in range(6):
        # Flakes of crust land about the dish.
        a=min(1.,u/(.34+.05*j));side=1 if j%2 else -1
        x=CX+13+side*(20+13*j)*a;y=GROUND-2-44*math.sin(math.pi*a)*(1-.1*j)*(a<1)
        with c.part(f'flake_{j}',at=(x,y),degrees=(200+70*j)*a*side,key=('flake',j%3)):
            s=3.2+j%3
            c.poly([(-s,-1.4),(-.2*s,-2.6),(s,-.7),(.5*s,2.2),(-.8*s,1.8)],'#eeeadc','#3f3440',1.2)
    return c


def render_frame(anim,i,n):
    if anim in ('death','death_idle'):
        return dying(1. if anim=='death_idle' else frame_phase(i,n,False)).finish()
    return standing(pose(anim,i,n),turn_yaw(YAW,i,n) if anim=='turnaround' else YAW).finish()


TRACK_PARENTS={f'leg_{s:+d}':'body' for s in (-1,1)}
for side in (-1,1):
    n=f'arm_{side:+d}'
    TRACK_PARENTS.update({n+'_upper':'body',n+'_fore':n+'_upper',n+'_mitt':n+'_fore'})
TRAITS=['enemy','science','elemental','chemical_element','sodium','alkali_metal']
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Sodium Elemental'},
    'body':{'body_plan':'Biped','body_kind':'Standard','mass_class':'Light','locomotion_hint':'Walk','traits':TRAITS},
    'capabilities':{'traversal':{'walk':True}},'actions':{'default_preset':'sodium_elemental_burst'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},'tags':TRAITS,
    'authoring_description':'A pat of soft sodium metal with one bright knife-cut face, a pale crust, mitts and a grin. It has no fire in its art.',
    'gameplay_description':'A fast, light melee elemental. It squashes down, then lunges with one mitt. The game lights it yellow for the burst and for its death.',
    'animation_bindings':{'default':{'animation':'idle','events':[]},
        'locomotion.walk':{'animation':'walk','events':[]},'locomotion.run':{'animation':'run','events':[]},
        'locomotion.turnaround':{'animation':'turnaround','events':[]},
        'combat.notice':{'animation':'notice','events':[]},'combat.windup':{'animation':'windup','events':[]},
        'combat.hurt':{'animation':'hit','events':[]},'combat.death':{'animation':'death','events':[]},
        'action.melee.primary':{'animation':'attack_side','events':[
            {'t':A,'event':'hitbox_active_start','source':'sodium_elemental.burst'},
            {'t':B,'event':'hitbox_active_end','source':'sodium_elemental.burst'}]}}}


def render(out_dir: str|Path,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    tweens=['idle','walk','run','notice','windup','attack_side','hit']
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={a:a for a,_,_ in ROWS},parts=True,frame_transform_out=transforms,
        track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={'walk':WALK.stride/WALK.stance,'run':RUN.stride/RUN.stance})
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
