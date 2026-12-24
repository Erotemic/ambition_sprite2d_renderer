"""Salt, an old salt: a halite sailor with one eye from each of its parents.

An old salt is a sailor of long service. This one is a stack of intergrown
halite cubes with a crystal beard and the brim of a sou'wester. Sodium gives
it the yellow eye and chlorine the green one, so the figure is not symmetric
and has its own art for each facing. The solids come from
``authoring.toon_solid``. On defeat it splits along flat planes, as halite
does, and the hat lands last.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

import numpy as np

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, frame_phase, lerp, rotate_point, smooth_track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import View, cast, hang, puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones
from ...core.measure import body_metrics_for_box, transformed_visible_y_bounds

TARGET_NAME = 'salt_elemental'
FRAME_SIZE = (320, 216)
CX, GROUND = 160., 186.
# The heavy side of the ink ends here.
SOLE = 188.
BODY_BOX = (112, 52, 208, 188)
YAW = 42.
WINDUP, ACTIVE, RECOVERY = 480, 160, 640
TOTAL = WINDUP + ACTIVE + RECOVERY
BASE_ROWS = [('idle',24,80),('walk',16,75),('run',16,50),('turnaround',13,40),
        ('notice',8,65),('windup',12,40),('attack_side',32,40),
        ('hit',8,55),('season',24,55),('death',36,50),('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS if r!='turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS if r!='turnaround']
LOOPS = {'idle','walk','run','death_idle'}
WALK = Gait(stride=24.,stance=.68,lift=7.)
RUN = Gait(stride=36.,stance=.60,lift=12.)
SALT = Tones(shadow=(176,160,200),base=(232,222,232),light=(252,247,242),stroke=(255,255,255))
# The body is rose halite, so that the beard, the hands and the hat stand out.
ROSE = Tones(shadow=(164,134,182),base=(226,196,212),light=(247,224,226),stroke=(255,248,248))
INK = Ink(edge=(66,58,90),crease=1.6,simplify=1.4,shade=.08)
SOCKET, SODIUM_EYE, CHLORINE_EYE = (48,42,62), (255,196,44), (124,204,72)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    gait: float = 0.
    load: float = 0.
    strike: float = 0.
    recoil: float = 0.
    alert: float = 0.
    hurt: float = 0.
    lid: float = 0.
    season: float = 0.
    breath: float = 0.


def attack(ms):
    # Complete the thrust at the active boundary. Both clips use this clock.
    load = smoothstep(ms/320.) * (1-smoothstep((ms-400.)/80.))
    strike = smoothstep((ms-400.)/80.) * (1-smoothstep((ms-WINDUP-ACTIVE)/RECOVERY))
    return Pose(load=load,strike=strike,lid=-min(1.,load+strike),
                recoil=smooth_track(ms/TOTAL,[(0,0),(.5,0),(.68,1),(1,0)]))


def pose(row,i,n):
    t = frame_phase(i,n,row in LOOPS)
    if row=='idle':
        return Pose(t=t,breath=math.sin(math.tau*t),lid=smooth_track(t,[(0,0),(.64,0),(.70,1),(.76,1),(.82,0),(1,0)]))
    if row in ('walk','run'): return Pose(t=t,gait=.65 if row=='walk' else 1.)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(alert=smooth_track(t,[(0,0),(.4,1),(.7,.75),(1,.8)]),lid=-1)
    if row in ('windup','attack_side'): return attack(i*40)
    if row=='hit': return Pose(hurt=math.sin(math.pi*t),lid=1.)
    if row=='season': return Pose(t=t,season=smooth_track(t,[(0,0),(.22,1),(.78,1),(1,0)]))
    raise ValueError(row)


# The crystals. A block is (center, half size, turn), in coordinates of the
# whole figure: lateral, down, forward. The floor is y = 63.

def block(x,y,z,center,half,bevel=1.6,yaw=0.,pitch=0.,roll=0.):
    x,y,z=x-center[0],y-center[1],z-center[2]
    a=math.radians(yaw);x,z=x*math.cos(a)-z*math.sin(a),x*math.sin(a)+z*math.cos(a)
    a=math.radians(pitch);y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
    a=math.radians(roll);x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
    q=[np.abs(v)-h+bevel for v,h in zip((x,y,z),half)]
    return (np.sqrt(sum(np.maximum(v,0)**2 for v in q))
            +np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-bevel)


TORSO=(((0,14,0),(27,24,23),dict(yaw=8,roll=-3)),((23,3,12),(11,10,10),dict(yaw=30,roll=14)),
       ((-20,-3,-20),(12,11,10),dict(yaw=20,roll=-14)),((-22,26,-10),(12,12,12),dict(yaw=-20,roll=12)))
HEAD=(((0,-26,8),(22,18,18),dict(yaw=4)),((0,-18.5,28),(4.5,4.5,5),dict(yaw=20,roll=10)))
BROWS=(((-11,-35,26),(8.5,2.4,3),dict(roll=14)),((11,-35,26),(8.5,2.4,3),dict(roll=-14)))
# The brim slopes to the rear, as a sou'wester's does.
HAT=(((0,-47,3),(15,10,14),dict(yaw=-10,roll=5)),((5,-58,-1),(8,6,8),dict(yaw=25,roll=12)),
     ((0,-41.5,-5),(30,4.2,32),dict(pitch=-14)))
BEARD=(((-11,-7,24),(8,9,7),dict(roll=8,pitch=-8)),((10,-7,25),(8,9,7),dict(roll=-10,yaw=14)),
       ((0,-1,28),(9,11,7),dict(yaw=-9,roll=4)),((-7,9,28),(6,7,5),dict(roll=20)),((7,11,28),(6,8,5),dict(roll=-18)),
       ((0,20,27),(5,7,5),dict(roll=30)),((-19,-11,18),(5,8,6),dict(roll=14)),((19,-11,18),(5,8,6),dict(roll=-14)))
HAT_AT, HEAD_AT, BEARD_AT = (0.,-38.,2.), (0.,-10.,4.), (0.,-16.,20.)
ROSY = ('torso','upper','fore','thigh','half')
SHOULDER, HIP, ANKLE = (31.,-10.,1.), (14.,34.,0.), (15.,49.,2.)
UPPER, FORE = 23., 25.


def cluster(blocks,origin=(0,0,0)):
    def field(x,y,z):
        out=None
        for center,half,turn in blocks:
            d=block(x+origin[0],y+origin[1],z+origin[2],center,half,**turn)
            out=d if out is None else np.minimum(out,d)
        return out
    return field


def mix(rgb,k,color):
    k=np.clip(k,0,1)[:,None]
    rgb[:]=rgb*(1-k)+np.asarray(color,float)*k


def veins(seed=0.):
    """Rose and violet bands: the colors that halite takes in the ground."""
    def marks(x,y,z,rgb):
        rgb=rgb.copy()
        k=np.sin(x*.12+y*.10+1+seed)+np.sin(z*.13-y*.08+2*seed)
        mix(rgb,(k>.9)*.30,(236,170,176)); mix(rgb,(k<-1.05)*.28,(142,150,214))
        return rgb
    return marks


def face(lid):
    def marks(x,y,z,rgb):
        rgb=veins()(x,y,z,rgb)
        x,y,z=x+HEAD_AT[0],y+HEAD_AT[1],z+HEAD_AT[2]
        front=(z>22)&(z<28)&(y<-18)&(y>-36)
        for cx,color in ((-11,SODIUM_EYE),(11,CHLORINE_EYE)):
            u,v=np.abs(x-cx),y+26.5
            mix(rgb,front*((u<7.6)&(np.abs(v)<(5.8 if lid<=0 else 1.2))),SOCKET)
            if lid<=0:
                size=4.3 if lid==0 else 5.
                mix(rgb,front*((np.abs(x-cx-.5)<size)&(np.abs(v-.4)<size)),color)
                mix(rgb,front*((np.abs(x-cx-.8)<1.4)&(np.abs(v-.4)<2.)),SOCKET)
        return rgb
    return marks


def limb(length,half):
    return lambda x,y,z:block(x,y,z,(0,length/2,0),(half,length/2+3.,half),yaw=12)


def fist(x,y,z):
    return np.minimum(block(x,y,z,(0,4,0),(13.5,12.5,12.5),yaw=16,roll=-6),block(x,y,z,(6,-5,8),(6,6,6),yaw=30,roll=20))


def boot(x,y,z):
    return np.minimum(block(x,y,z,(0,-4,-2),(9.5,9,9.5)),block(x,y,z,(0,7,2),(13,7,15),yaw=6))


def part_box(blocks,origin):
    r=max(math.dist(c,origin)+math.hypot(*h) for c,h,_ in blocks)+4
    return (-r,-r,r,r)


# What each rigid part is made of, for the living figure and for the heap.
SHAPES={
    'torso':(cluster(TORSO),part_box(TORSO,(0,0,0)),('torso',),veins()),
    'hat':(cluster(HAT,HAT_AT),part_box(HAT,HAT_AT),('hat',),veins(.6)),
    'beard':(cluster(BEARD,BEARD_AT),part_box(BEARD,BEARD_AT),('beard',),veins(1.1)),
    'fist':(fist,(-24,-24,24,24),('fist',),veins(1.9)),
    'upper':(limb(UPPER,9.),(-18,-12,18,34),('upper',),veins(2.6)),
    'fore':(limb(FORE,8.),(-18,-12,18,34),('fore',),veins(3.1)),
    'thigh':(limb(15.,9.),(-18,-12,18,30),('thigh',),veins(.9)),
    'boot':(boot,(-24,-24,24,22),('boot',),veins(2.2)),
}
for side in (-1,1):
    # The heap splits the torso along one flat cleavage plane.
    SHAPES[f'half{side:+d}']=(lambda x,y,z,s=side:np.maximum(cluster(TORSO)(x+s*13,y+14,z),-(s*(x+s*13)+.30*(y))),
                             (-48,-48,48,48),('half',side),veins())
for lid in (-1,0,1):
    raised=tuple((( c[0],c[1]-(3 if lid<0 else -1.5 if lid>0 else 0),c[2]),h,r) for c,h,r in BROWS)
    SHAPES[f'head{lid:+d}']=(cluster(HEAD+raised,HEAD_AT),part_box(HEAD,HEAD_AT),('head',lid),face(lid))


def put(c,view,name,shape,at,degrees=0.,parent=None):
    field,box,key,marks=SHAPES[shape]
    cast(c,view,name,field,box,at,degrees,tones=ROSE if key[0] in ROSY else SALT,key=key,parent=parent,decal=marks)


def living(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    view=View(yaw,INK,YAW)
    P,turn=view.project,view.turn
    wave=math.tau*p.t
    gait=RUN if p.gait>.9 else WALK
    # A sailor's roll: the weight goes over each foot in turn.
    sway=p.gait*4.5*math.sin(wave)
    root=(CX+turn*(-7*p.load+13*p.strike-7*p.hurt),
          GROUND-61+.9*p.breath+1.8*p.gait*math.cos(2*wave)+4*p.load-1*p.strike+2*p.recoil-3*p.alert+2*p.hurt)
    tilt=turn*(-9*p.load+12*p.strike-11*p.hurt+4*p.gait-4*p.alert)+sway
    def at(x,y,z=0.): return add(root,rotate_point(P(x,y,z),tilt))

    def leg(side):
        dx,lift=gait.foot_offset(p.t,0. if side<0 else .5) if p.gait else (0.,0.)
        sx,sy=P(side*ANKLE[0],0,ANKLE[2]+dx)
        ankle=(CX+sx+turn*4*p.strike*(1 if side<0 else -1),GROUND-17+.35*sy-lift)
        hip=at(side*HIP[0],HIP[1],HIP[2])
        put(c,view,f'leg_{side:+d}_thigh','thigh',hip,hang(hip,ankle),'torso')
        put(c,view,f'leg_{side:+d}_boot','boot',ankle,-turn*lift*1.1,f'leg_{side:+d}_thigh')

    # The fist that strikes is the right one in the world, at either facing.
    def arm(side):
        shoulder=at(side*SHOULDER[0],SHOULDER[1],SHOULDER[2])
        x,y,z=side*41,22-1.2*p.breath,10
        z+=11*p.gait*math.sin(wave+(math.pi if side<0 else 0))
        y-=4*p.hurt+3*p.alert
        if side>0:
            x+=-6*p.load-26*p.strike;y+=-26*p.load-24*p.strike;z+=-30*p.load+40*p.strike
            if p.season:
                x+=(-8)*p.season;z+=16*p.season;y-=p.season*(38+5*math.sin(6*wave))
        else:
            x+=5*p.load;y+=-7*p.load+2*p.strike;z+=16*p.load-16*p.strike
        goal=add(root,rotate_point(P(x,y,z),tilt*.4))
        elbow,hand=two_bone_ik_points(shoulder,goal,UPPER,FORE,side if abs(turn)<.4 else (-1. if turn>0 else 1.),extension_margin=.03)
        n=f'arm_{side:+d}'
        put(c,view,n+'_upper','upper',shoulder,hang(shoulder,elbow),'torso')
        put(c,view,n+'_fore','fore',elbow,hang(elbow,hand),n+'_upper')
        put(c,view,n+'_fist','fist',hand,hang(elbow,hand)*.35+turn*(10*p.strike-16*p.load),n+'_fore')
        return hand

    far=1 if yaw>=0 else -1
    for side in sorted((-1,1),key=lambda s:view.near(s,0)): leg(side)
    hands={}
    # A thrust comes over the chest, so the striking arm paints last.
    reach=p.strike>.25 or p.season>.25
    hidden=[s for s in (far,) if not (reach and s==1)]
    for side in hidden: hands[side]=arm(side)
    put(c,view,'torso','torso',root,tilt)
    nod=tilt*.45+turn*(-5*p.load+3*p.strike-9*p.hurt-6*p.alert+2*p.breath)-sway*.8
    neck=at(*HEAD_AT)
    lid=-1 if p.lid<-.5 else 1 if p.lid>.5 else 0
    def on_head(pt):
        d=P(*(a-b for a,b in zip(pt,HEAD_AT)))
        return add(neck,rotate_point(d,nod))
    put(c,view,'head',f'head{lid:+d}',neck,nod,'torso')
    # The beard and the hat are loose. They answer the head a moment late.
    late=math.sin(wave-1.1)
    put(c,view,'beard','beard',on_head(BEARD_AT),nod*.4+turn*(5*p.load-9*p.strike+10*p.hurt)+1.6*late*(p.gait*2+.7*(1-p.gait)),'head')
    pop=7*p.alert*(1 if p.alert<1.01 else 1)+4*p.hurt+3*p.recoil
    hat=on_head(HAT_AT)
    put(c,view,'hat','hat',(hat[0],hat[1]-pop+.8*p.gait*math.cos(2*wave+.8)),nod*1.15-turn*(6*p.alert+7*p.hurt)+p.gait*1.6*late,'head')
    for side in (-far,far):
        if side not in hands: hands[side]=arm(side)
    if p.season>.15:
        # The grains are a visual cue. The game owns the seasoning effect.
        hand=hands[1]
        for j in range(8):
            f=(p.t*3+j/8)%1.
            if .05<f<.88:
                cast(c,view,f'grain_{j}',lambda x,y,z:block(x,y,z,(0,0,0),(2.4,2.4,2.4),.6),(-7,-7,7,7),
                     (hand[0]+turn*(6+9*f)+((j%3)-1)*6,hand[1]+13+46*f*f),35*j+140*f,tones=SALT,key=('grain',),parent=None)
    if p.recoil and p.strike>.6: puffs(c,(hands[1][0]+turn*8,0),0.,12,GROUND)
    return c


# The heap: (lateral place, turn, when it lets go, how long it falls, rest above the floor).
HEAP={'torso':(-26,-90,.16,.17,0),'half':(17,90,.19,.17,0),'head':(3,10,.24,.20,22),'beard':(44,64,.21,.20,0),
      'arm_-1_fist':(-58,-92,.10,.17,0),'arm_+1_fist':(62,86,.13,.18,0),'arm_-1_upper':(-44,88,.13,.18,0),'arm_+1_upper':(34,-86,.15,.19,0),
      'arm_-1_fore':(-70,-88,.11,.18,0),'arm_+1_fore':(76,95,.13,.20,0),'leg_-1_thigh':(-12,90,.17,.12,0),'leg_+1_thigh':(24,-90,.18,.12,0),
      'leg_-1_boot':(-19,0,.14,.05,0),'leg_+1_boot':(15,0,.14,.05,0),'hat':(6,-6,.26,.52,47)}


def falling(t,yaw):
    """Every crystal lets go, falls, clicks once, and lies still. The hat drifts."""
    shock=min(1.,t/.10)
    c=living(Pose(hurt=smoothstep(shock),lid=-1 if t<.5 else 1),yaw)
    if t<.10: return c
    turn=View(yaw,INK,YAW).turn
    view=View(yaw,INK,YAW)
    # The cleavage: two halves take the place of the torso.
    k=next(i for i,d in enumerate(c.ops) if d.name=='torso')
    body=c.ops[k];at=(body.at[0]/c.s,body.at[1]/c.s)
    split=len(c.ops)
    for side in (-1,1):
        # One half keeps the torso's track: the rig needs the root in each frame.
        put(c,view,'torso' if side<0 else 'half',f'half{side:+d}',add(at,rotate_point(view.project(side*13,14,0),body.degrees)),
            body.degrees,None if side<0 else 'torso')
    halves=c.ops[split:];c.ops=c.ops[:k]+halves+c.ops[k+1:split]
    out=[]
    for d in c.ops:
        x,spin,start,span,rest=HEAP[d.name]
        u=max(0.,min(1.,(t-start)/span))
        x0,y0=d.at[0]/c.s,d.at[1]/c.s
        end=turn*spin
        side=lerp(x0,CX+turn*x,u if d.name!='hat' else smoothstep(u))
        if d.name=='hat':
            # A flat plate rides the air: it swings as it comes down.
            hang_=(1-u)*math.sin(u*math.pi*3.2)
            deg=lerp(d.degrees,end,u)+20*hang_;side+=turn*15*hang_;fall=u**1.25
            y0-=16*math.sin(math.pi*min(1.,u*2.2))*(u<.4545)
        else:
            deg=lerp(d.degrees,end,smoothstep(u));fall=u*u
        bottom=transformed_visible_y_bounds(d.image,d.pivot,deg,1.)[1]/c.s
        floor=SOLE-rest-bottom-1/c.s
        y=lerp(y0,floor,fall)
        # One click against the floor.
        v=(t-start-span)/.09
        if 0<v<1 and d.name!='hat': y-=5.5*math.sin(math.pi*v);deg+=turn*5*math.sin(math.pi*v)
        out.append(replace(d,at=(round(side*c.s),round(min(y,floor)*c.s)),degrees=deg))
    # The hat lies over the head, and the head over the halves.
    order={'head':1,'hat':2}
    c.ops=sorted(out,key=lambda d:order.get(d.name,0))
    puffs(c,(CX,0),1-min(1.,max(0.,(t-.33)/.24)) if t>.33 else 0.,34,GROUND,color=(236,230,236))
    return c


def render_frame(row,i,n):
    mirrored=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    yaw=turn_yaw(YAW,i,n) if row=='turnaround' else -YAW if mirrored else YAW
    if row in ('death','death_idle'):
        return falling(1. if row=='death_idle' else frame_phase(i,n,False),yaw).finish()
    return living(pose(row,i,n),yaw).finish()


TRACK_PARENTS={'half':'torso','head':'torso','beard':'head','hat':'head'}
for side in (-1,1):
    TRACK_PARENTS.update({f'leg_{side:+d}_thigh':'torso',f'leg_{side:+d}_boot':f'leg_{side:+d}_thigh',
                          f'arm_{side:+d}_upper':'torso',f'arm_{side:+d}_fore':f'arm_{side:+d}_upper',f'arm_{side:+d}_fist':f'arm_{side:+d}_fore'})

TRAITS=['enemy','elemental','science','noodle','mineral','salt','halite','crystal']
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Salt Elemental'},
    'body':{'body_plan':'Biped','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk','traits':TRAITS},
    'capabilities':{'traversal':{'walk':True}},
    'actions':{'default_preset':'salt_elemental_strike'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags':TRAITS,
    'authoring_description':'An old sailor of intergrown halite cubes, with a crystal beard and hat, a yellow eye from sodium and a green eye from chlorine. Sodium and chlorine elementals can combine to form it.',
    'gameplay_description':'A mineral deposit enemy in Science and a source of seasoning in Noodle. It strikes with a crystal fist and breaks into a pile on defeat.',
    'animation_bindings':{
        'default':{'animation':'idle','events':[]},
        'locomotion.walk':{'animation':'walk','events':[]},
        'locomotion.run':{'animation':'run','events':[]},
        'locomotion.turnaround':{'animation':'turnaround','events':[]},
        'combat.hurt':{'animation':'hit','events':[]},
        'combat.death':{'animation':'death','events':[]},
        'combat.notice':{'animation':'notice','events':[]},
        'combat.windup':{'animation':'windup','events':[]},
        'action.melee.primary':{'animation':'attack_side','events':[
            {'t':WINDUP/TOTAL,'event':'hitbox_active_start','source':'salt_elemental.strike'},
            {'t':(WINDUP+ACTIVE)/TOTAL,'event':'hitbox_active_end','source':'salt_elemental.strike'}]}}}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','walk','run','notice','windup','attack_side','hit')]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,frame_transform_out=transforms,
        track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:g.stride/g.stance for row,g in [('walk',WALK),('run',RUN)] for r in (row,row+'~mirrored')})
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
