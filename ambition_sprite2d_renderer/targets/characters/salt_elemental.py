"""A halite creature for Science and Noodle. Cubic crystal habit, not metal or ice."""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rig import add, sub, rotate_point, frame_phase, smoothstep, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'salt_elemental'
FRAME_SIZE = (320, 216)
CX, GROUND = 160., 186.
BODY_BOX = (112, 48, 208, 187)
YAW = 39.
WINDUP, ACTIVE, RECOVERY = 480, 160, 640
TOTAL = WINDUP + ACTIVE + RECOVERY
BASE_ROWS = [('idle',16,80),('walk',16,75),('run',16,50),('turnaround',13,40),
        ('notice',8,65),('windup',12,40),('attack_side',32,40),
        ('hit',8,55),('season',24,55),('death',24,55),('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS if r!='turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS if r!='turnaround']
LOOPS = {'idle','walk','run','death_idle'}
WALK = Gait(stride=26.,stance=.68,lift=7.)
RUN = Gait(stride=38.,stance=.60,lift=12.)
EDGE = '#535c68'
DEEP = '#667480'
SHADE = '#a9b5b4'
SIDE = '#cbd0ca'
FRONT = '#eeebe0'
TOP = '#faf8ef'
GLINT = '#fffdf5'
INNER = '#d5d9d1'
EYE = '#30414b'


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    gait: float = 0.
    load: float = 0.
    strike: float = 0.
    recoil: float = 0.
    alert: float = 0.
    hurt: float = 0.
    death: float = 0.
    blink: float = 0.
    season: float = 0.


def attack(ms):
    # Complete the thrust at the active boundary. Both clips use this clock.
    load = smoothstep(ms/320.) * (1-smoothstep((ms-400.)/80.))
    strike = smoothstep((ms-400.)/80.) * (1-smoothstep((ms-WINDUP-ACTIVE)/RECOVERY))
    return Pose(load=load,strike=strike,
                recoil=smooth_track(ms/TOTAL,[(0,0),(.5,0),(.68,1),(1,0)]))


def pose(row,i,n):
    t = frame_phase(i,n,row in LOOPS)
    if row=='idle':
        return Pose(t=t,blink=smooth_track(t,[(0,0),(.65,0),(.71,1),(.77,0),(1,0)]))
    if row in ('walk','run'):
        return Pose(t=t,gait=.65 if row=='walk' else 1.)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(alert=smoothstep(t))
    if row in ('windup','attack_side'): return attack(i*40)
    if row=='hit': return Pose(hurt=math.sin(math.pi*t))
    if row=='season': return Pose(t=t,season=smooth_track(t,[(0,0),(.22,1),(.78,1),(1,0)]))
    if row in ('death','death_idle'): return Pose(death=1. if row=='death_idle' else t)
    raise ValueError(row)


def project(yaw):
    a=math.radians(yaw); co,si=math.cos(a),math.sin(a)
    return lambda x,y,z:(co*x+si*z,y+.28*(si*x-co*z))


def block(c,yaw,rx,ry,rz,*,face=None,seed=0):
    """Draw three exposed planes of a cuboid and its cleavage marks."""
    P=project(yaw)
    def quad(points,fill): c.poly([P(*p) for p in points],fill,EDGE,1.2)
    x=-rx if yaw>=0 else rx
    quad([(x,-ry,-rz),(x,-ry,rz),(x,ry,rz),(x,ry,-rz)],SIDE)
    quad([(-rx,-ry,rz),(rx,-ry,rz),(rx,ry,rz),(-rx,ry,rz)],FRONT)
    quad([(-rx,-ry,-rz),(rx,-ry,-rz),(rx,-ry,rz),(-rx,-ry,rz)],TOP)
    # Translucent-looking interior bands follow the faces, not a radial glow.
    def F(u,v): return P(rx*u,ry*v,rz)
    def S(u,v): return P(x,ry*v,rz*u)
    c.poly([F(-.95,.69),F(.95,.43),F(.95,.96),F(-.95,.96)],INNER,None)
    c.poly([S(-.96,-.83),S(-.50,-.96),S(-.14,.96),S(-.96,.96)],SHADE,None)
    c.line([P(-rx,-ry,rz),P(rx,-ry,rz)],GLINT,1.8)
    c.line([P(x,-ry,-rz),P(x,-ry,rz)],GLINT,1.1)
    c.line([F(-.92,-.85),F(-.92,.26)],GLINT,1.1)
    if rx>=22:
        c.line([S(-.73,-.75),S(.31,-.75),S(.31,-.49)],GLINT,1.2)
        c.line([S(-.63,.39),S(-.14,.39),S(-.14,.78)],DEEP,.75)
        c.line([P(-rx*.65,-ry,-rz*.65),P(rx*.55,-ry,-rz*.65),P(rx*.55,-ry,rz*.20)],'#d9ded6',1.1)
    if rx>=9 and face is None:
        q=.22 if seed%2 else -.48
        c.line([F(q,-.91),F(q,-.58),F(q+.34,-.58)],'#b5c1c3',.8)
    if face is not None:
        ready,hurt,blink,alert=face
        # The eyes lie on the front crystal plane. No detached mask.
        for sign in (-1,1):
            u=sign*.43
            h=.22*(1-.84*max(hurt,blink))
            slant=sign*(.06+.12*ready)
            c.poly([F(u-.24,-.14+slant),F(u+.24,-.14-slant),
                    F(u+.20,-.14-slant+h*2),F(u-.20,-.14+slant+h*2)],EYE,None)
            if h>.10:
                c.poly([F(u-.13,-.09+slant),F(u+.02,-.09+slant),
                        F(u+.02,.04+slant),F(u-.13,.04+slant)],GLINT,None)
        if alert>.5:
            c.oval(F(0,.53),2.3,3.,EYE,None)
        else:
            c.line([F(-.21,.50),F(0,.57-.15*ready),F(.23,.46)],EYE,1.65)


def crystal(c,name,at,angle,yaw,size,*,parent=None,seed=0,face=None):
    # Cache rigid crystal rasters. Only the face changes with expression.
    with c.part(name,at=at,degrees=angle,parent=parent,
                key=('crystal',size,round(yaw,3),seed,face)):
        if not c.cached: block(c,yaw,*size,face=face,seed=seed)


def chain(c,name,root,goal,lengths,bend,yaw,kind,parent):
    elbow,end=two_bone_ik_points(root,goal,*lengths,bend,extension_margin=.04)
    def angle(a,b):
        x,y=sub(b,a)
        return math.degrees(math.atan2(-x,y))
    for j,(a,b) in enumerate(((root,elbow),(elbow,end))):
        ang=angle(a,b)
        size=(8.5 if kind=='arm' else 9.5,lengths[j]/2+2.,8.)
        track=name+('_upper' if j==0 else '_lower')
        # Paint about the anatomical joint, not the centre of the block.
        with c.part(track,at=a,degrees=ang,parent=parent if j==0 else name+'_upper',
                    key=('link',kind,j,round(yaw,3))):
            if not c.cached:
                # The local art is offset along the bone from its pivot.
                class Offset:
                    def poly(self,pts,*args): c.poly([add(pt,(0,lengths[j]/2)) for pt in pts],*args)
                    def line(self,pts,*args): c.line([add(pt,(0,lengths[j]/2)) for pt in pts],*args)
                block(Offset(),yaw,*size,seed=j)
    if kind=='leg':
        crystal(c,name+'_end',end,0.,yaw,(13.,8.,11.),parent=name+'_lower',seed=2)
    else:
        crystal(c,name+'_end',end,angle(elbow,end)*.32,yaw,(15.,14.,13.),parent=name+'_lower',seed=3)
    return end


def living(p,yaw,*,blank_face=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    direction=math.sin(math.radians(yaw))/math.sin(math.radians(YAW))
    cycle=math.tau*p.t
    gait=RUN if p.gait>.9 else WALK
    bob=1.1*math.sin(cycle)*(1-p.gait)+1.8*p.gait*math.cos(2*cycle)
    root=(CX+direction*(-6*p.load+10*p.strike-5*p.hurt),
          GROUND-55+bob+5*p.load-4*p.strike+2*p.recoil-3*p.alert)
    tilt=direction*(-10*p.load+13*p.strike-12*p.hurt+4*p.gait)
    P=project(yaw)
    def at(x,y,z=0.): return add(root,rotate_point(P(x,y,z),tilt))
    near=-1 if yaw>=0 else 1
    def limbs(side,kind):
        if kind=='leg':
            root_pt=at(side*23,13)
            dx,lift=gait.foot_offset(p.t,0. if side==near else .5) if p.gait else (0.,0.)
            goal=(CX+P(side*27,0,0)[0]+direction*dx,GROUND-12-lift)
            chain(c,f'leg_{side:+d}',root_pt,goal,(21.,22.),direction or 1.,yaw,'leg','body')
        else:
            root_pt=at(side*38,-17)
            forward=direction*(9+54*p.strike-20*p.load)
            swing=direction*12*p.gait*math.sin(cycle+(0 if side==near else math.pi))
            if side==near: forward*=1.-.60*p.strike
            else: forward*=.25+.75*p.strike
            hand=(root_pt[0]+side*math.cos(math.radians(yaw))*24+forward+swing,
                  root_pt[1]+36-24*p.load-13*p.strike-5*p.alert)
            if side==near and p.load>.1:
                hand=(hand[0],hand[1]-10*p.load)
            if side!=near and p.season:
                hand=(hand[0]+direction*13*p.season,
                      hand[1]-p.season*(40+5*math.sin(6*cycle)))
            return chain(c,f'arm_{side:+d}',root_pt,hand,(27.,27.),-direction or -1.,yaw,'arm','body')
    limbs(-near,'leg');season_hand=limbs(-near,'arm');limbs(near,'leg')
    # Uneven intergrown cubes break the silhouette. All are rigid children.
    crystal(c,'body',root,tilt,yaw,(37.,27.,27.))
    for j,(x,y,z,s,ang) in enumerate(((-32,-17,-13,15,-9),(28,9,8,13,8),(-15,15,21,11,4))):
        crystal(c,f'growth_{j}',at(x,y,z),tilt+ang,yaw,(s,s,s*.8),parent='body',seed=j)
    head=at(0,-41,4)
    crystal(c,'head',head,tilt*.65,yaw,(29.,23.,24.),parent='body',
            face=None if blank_face else tuple(round(x*5)/5 for x in (p.load+p.strike,p.hurt,p.blink,p.alert)))
    for j,(x,y,z,s,ang) in enumerate(((-22,-60,-13,14,-12),(18,-66,-5,11,9),(2,-69,-12,8,-3))):
        crystal(c,f'crown_{j}',at(x,y,z),tilt*.65+ang,yaw,(s,s,s*.85),parent='head',seed=j)
    limbs(near,'arm')
    if p.season>.15:
        # The grains are a visual cue. The game owns the seasoning effect.
        for j in range(7):
            f=(p.t*3+j/7)%1.
            if f>.85 or f<.05: continue
            point=(season_hand[0]+direction*(15+8*f)+((j%3)-1)*5,
                   season_hand[1]+9+40*f*f)
            crystal(c,f'grain_{j}',point,35*j+90*f,yaw,(1.8,1.8,1.8),seed=j)
    return c


def render_frame(row,i,n):
    mirrored=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    p=pose(row,i,n)
    yaw=(-YAW+2*YAW*i/max(1,n-1)) if row=='turnaround' else -YAW if mirrored else YAW
    if p.death:
        # The same crystals settle into a pile. No separate corpse painting.
        from dataclasses import replace
        c=living(Pose(hurt=min(1.,4*p.death)),yaw,blank_face=p.death>.38)
        t=smoothstep(p.death)
        ops=[]
        for j,d in enumerate(c.ops):
            a=(d.at[0]/c.s,d.at[1]/c.s)
            x=CX+(a[0]-CX)*1.20+((j%3)-1)*7
            bottom=d.image.getbbox()[3]-d.pivot[1]
            y=GROUND-bottom/c.s-((j*7)%12)
            end=(a[0]+(x-a[0])*t,a[1]+(y-a[1])*t)
            ops.append(replace(d,at=tuple(round(v*c.s) for v in end),
                               degrees=d.degrees+((j%5)-2)*16*t))
        c.ops=ops
        c.align_ground(GROUND+1,weight=t)
    else:
        c=living(p,yaw)
    return c.finish()


TRACK_PARENTS={'head':'body',**{f'growth_{i}':'body' for i in range(3)},
               **{f'crown_{i}':'head' for i in range(3)}}
for side in (-1,1):
    for kind in ('arm','leg'):
        name=f'{kind}_{side:+d}'
        TRACK_PARENTS.update({name+'_upper':'body',name+'_lower':name+'_upper',name+'_end':name+'_lower'})

TRAITS=['enemy','elemental','science','noodle','mineral','salt','halite','crystal']
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Salt Elemental'},
    'body':{'body_plan':'Biped','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk','traits':TRAITS},
    'capabilities':{'traversal':{'walk':True}},
    'actions':{'default_preset':'salt_elemental_strike'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags':TRAITS,
    'authoring_description':'A living cluster of pale cubic halite crystals. Sodium and chlorine elementals can combine to form it.',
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
