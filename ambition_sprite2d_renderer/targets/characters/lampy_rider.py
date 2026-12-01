"""Lampy Rider, a Western firefly (Lampyridae).

Six insect limbs, a soft segmented lantern abdomen, two protective elytra
and a separate pair of flight wings. A cattleman hat and a broad tied
neckerchief establish the frontier silhouette. No baked illumination of the world: the lantern is authored
colour; actual lighting, flight and combat remain game-owned.

Both facings and the five turn landmarks project the same anatomical sides.
The shared gait and IK solver provide foot goals and limb joints; reusable
local rasters are published through the existing part-first scene path.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import frame_phase as phase, smoothstep as smooth
from ...authoring.part_scene import PartScene

TARGET_NAME = 'lampy_rider'
FRAME_SIZE = (320, 264)
CX, GROUND = 160., 236.
BODY_BOX = (119, 53, 193, 237)
YAW = 65
TURN_YAWS = (-YAW, -35, 0, 35, YAW)
BASE_ROWS = [('idle', 8, 150), ('walk', 10, 95), ('run', 10, 70),
             ('turnaround', 5, 100), ('talk', 8, 120), ('gesture', 7, 110),
             ('fly', 8, 65), ('jump', 6, 80), ('fall', 6, 90),
             ('notice', 5, 100), ('hit', 5, 90), ('death', 7, 120),
             ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'run', 'talk', 'fly', 'fall', 'death_idle'}
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS]
WALK, RUN = Gait(30., .68, 10.), Gait(43., .55, 17.)
INK = '#282a2b'
SHELL = '#434e4d'
DARK = '#303b3d'
LITE = '#677675'
EDGE = '#9a9b7b'
RUST = '#bd6647'
AMBER = '#dfa767'
CREAM = '#edd5a0'
SCARF = '#43a6a4'
SCARF_D = '#21636b'
SCARF_L = '#a2ded0'
HAT = '#c28b52'
HAT_L = '#e3ba77'
HAT_D = '#795037'
HAT_BAND = '#514033'
LANTERN = ('#b1ba65', '#dce97d', '#f1f8ae')
LANTERN_DIM = ('#68764e', '#8d9b58', '#acb674')

TRAITS = ['western', 'insect', 'firefly', 'winged', 'npc']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Lampy Rider'},
    'body': {'body_plan': 'Biped', 'body_kind': 'Standard', 'mass_class': 'Light',
             'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'jump': True, 'fly': True},
                     'interactions': {'talk': True}},
    'brain': {'default_preset': 'patrol_peaceful'},
    'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {k: {'animation': r, 'events': []} for k, r in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.turnaround', 'turnaround'), ('locomotion.fly', 'fly'),
        ('locomotion.jump', 'jump'), ('locomotion.fall', 'fall'),
        ('interaction.talk', 'talk'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
    'tags': TRAITS + ['story'],
    'authoring_description': ('An upright firefly with six limbs, dark elongated wing cases, '
        'a warm orange pronotum, two antennae and a pale yellow-green lantern at the tip of '
        'its abdomen. A tan cattleman hat and a bright teal neckerchief mark it as a frontier resident.'),
    'gameplay_description': ('A potentially friendly Western resident, with grounded locomotion, '
        'conversation and flight art. Identity, dialogue and flight behavior are game-owned.'),
}


@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    stride: float = 0.
    time: float = 0.
    fast: bool = False
    air: float = 0.
    wing: float = 0.
    wave: float = 0.
    gesture: float = 0.
    mouth: bool = False
    blink: bool = False
    glow: bool = True
    slump: float = 0.


def pose(row, i, n):
    t = phase(i, n, row in LOOPS)
    q = math.tau*t
    if row == 'idle':
        return Pose(bob=1.3*math.sin(q), blink=i == n-2, glow=i != n-1)
    if row in ('walk', 'run'):
        return Pose(bob=-2.8*abs(math.sin(q)), stride=1., time=t, fast=row == 'run', wave=math.sin(q))
    if row == 'talk':
        return Pose(bob=math.sin(q), gesture=.3+.25*math.sin(q), mouth=i%3 != 0, blink=i == n-2)
    if row == 'gesture':
        return Pose(gesture=math.sin(math.pi*t), mouth=i%2 == 1)
    if row in ('fly', 'jump', 'fall'):
        opening = 1. if row == 'fly' else .25+.75*math.sin(math.pi*t)
        return Pose(bob=2*math.sin(q), air=1., wing=opening, wave=math.cos(q*2), glow=True)
    if row == 'notice':
        return Pose(bob=-4*math.sin(math.pi*t), gesture=.3, wave=.5)
    if row == 'hit':
        return Pose(bob=5*math.sin(math.pi*t), blink=True, glow=False, wave=-.5)
    if row in ('death', 'death_idle'):
        k = 1. if row == 'death_idle' else smooth(t)
        return Pose(bob=45*k, slump=k, blink=k>.3, glow=k<.65)
    return Pose()


def project(yaw, point):
    x, y, z = point
    a = math.radians(yaw)
    return CX + x*math.cos(a) + z*math.sin(a), y


def depth(yaw, side):
    return -side*math.sin(math.radians(yaw))


def angle(a, b):
    return math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))-90


def part_link(c, name, a, b, width, far=False):
    """A rigid articulated link, with longitudinal scale for foreshortening."""
    palette = (DARK, SHELL) if far else (SHELL, LITE)
    length = max(.1, math.dist(a, b))
    with c.part(name, key=('link', width, far), at=a, degrees=angle(a,b), scale_y=length/30.):
        c.disk((0,0), width*.82, DARK, INK, 1.2)
        curve(c, [(-width,1), (-width,9),(-width*.8,19),(-width*.55,29),
                  (-width*.2,33),(width*.4,33),(width*.6,29),
                  (width*.9,17),(width,8),(width,1),
                  (width, -3),(-width,-3),(-width,1)], palette[0], INK, 1.4)
        c.line([(-width*.5,4),(-width*.37,15),(-width*.29,26)],palette[1],1.3)


def arm(c, p, yaw, side, secondary, far, dy):
    # IK in the longitudinal plane, then project anatomical lateral identity.
    name = f'arm_{side:+d}_{"middle" if secondary else "upper"}'
    root = (0., 145.+dy) if secondary else (3., 120.+dy)
    reach = p.gesture if side == -1 else 0.
    if secondary:
        target = (15., 166.+dy-6*p.air)
        lengths, width, lateral = (16.,17.), 3.2, 13.
    else:
        target = (8.+29*reach+9*p.stride*p.wave*side,
                  167.+dy-47*reach-12*p.air-23*p.slump)
        lengths, width, lateral = (26.,28.), 4.7, 22.
    joint, tip = two_bone_ik_points(root,target,*lengths,bend=-1.,extension_margin=.4)
    points = [project(yaw,(side*lateral,z_y[1],z_y[0])) for z_y in (root,joint,tip)]
    a,b,d=points
    part_link(c,name+'_proximal',a,b,width,far)
    part_link(c,name+'_distal',b,d,width*.75,far)
    with c.part(name+'_hand',key=('hand',secondary,far),at=d,degrees=angle(b,d)):
        s=.72 if secondary else 1.
        c.oval((0,2*s),5*s,6*s,SHELL if not far else DARK,INK,1.2)
        for x in (-3,0,3):
            c.line([(x*s,3*s),(x*1.5*s,7*s),(x*1.4*s,11*s)],INK,2*s)
            c.line([(x*s,3*s),(x*1.4*s,7*s)],LITE if not far else SHELL,1*s)


def leg(c,p,yaw,side,far,dy):
    name=f'leg_{side:+d}'
    offset,lift=(0.,0.)
    if p.stride:
        offset,lift=(RUN if p.fast else WALK).foot_offset(p.time,.5 if side>0 else 0.)
    root=(0.,156.+dy)
    target=(9.+offset-14*p.air+15*p.slump,GROUND-6-lift-26*p.air)
    joint,tip=two_bone_ik_points(root,target,37.,42.,bend=1.,extension_margin=.4)
    lateral=14.
    a,b,d=[project(yaw,(side*lateral,v[1],v[0])) for v in (root,joint,tip)]
    part_link(c,name+'_thigh',a,b,6.,far)
    part_link(c,name+'_shin',b,d,4.5,far)
    direction=math.sin(math.radians(yaw))
    with c.part(name+'_foot',key=('foot',yaw,far),at=d):
        # Tarsal pads and a pair of short hooked claws, not human footwear.
        c.oval((3*direction,1.5),8,4.2,DARK,INK,1.2)
        c.line([(-2,1),(4*direction,3),(11*direction,3)],SHELL,3.)
        for q in (-1,1):
            c.line([(8*direction,2+q),(13*direction,3+q),(14*direction,5+q)],INK,1.5)


def abdomen(c, yaw, p, dy):
    root=project(yaw,(0,139+dy,-16))
    tip=project(yaw,(0,197+dy,-47))
    w=17.+3.*abs(math.cos(math.radians(yaw)))
    with c.part('abdomen',key=('abdomen',yaw,p.glow),at=root,degrees=angle(root,tip)):
        # Soft taper; the last two actual abdominal segments are the lantern.
        curve(c,[(0,-7),(-w,-7),(-w*1.18,13),(-w,31),
                 (-w*.9,49),(-w*.62,67),(0,69),
                 (w*.62,67),(w*.9,49),(w,31),
                 (w*1.18,13),(w,-7),(0,-7)],DARK,INK,1.7)
        c.oval((0,16),w*.93,17,SHELL,INK,1.2)
        c.oval((0,32),w*.86,12,SHELL,INK,1.2)
        lo,hi,core=LANTERN if p.glow else LANTERN_DIM
        curve(c,[(-w*.87,39),(-w*.45,43),(w*.45,43),(w*.87,39),
                 (w*.77,49),(w*.51,67),(0,68),
                 (-w*.51,67),(-w*.77,49),(-w*.87,39)],lo,INK,1.3)
        c.oval((0,50),w*.65,8,hi,None)
        c.oval((0,59),w*.42,5.8,core,None)
        c.line([(-w*.65,53),(0,56),(w*.65,53)],lo,1.5)
        c.line([(-w*.58,4),(-w*.68,16),(-w*.56,30)],LITE,1.3)


def wing(c,p,yaw,side,far,dy,case):
    """Separate rigid elytron and membranous hindwing share a dorsal socket."""
    a=project(yaw,(side*11,117+dy,-15))
    if case:
        end=project(yaw,(side*(12+47*p.wing),179+dy-42*p.wing,
                         -41-25*p.wing))
        width=11.0
        length=64.
    else:
        end=project(yaw,(side*(75+12*p.wave),133+dy-42*p.wave,
                         -83+12*p.wave))
        width=16.
        length=89.
    # The visible projected length changes, not the physical socket.
    extent=max(.2,math.dist(a,end))
    if not case:
        extent*=max(.12,p.wing)
    name=f'{"elytron" if case else "wing"}_{side:+d}'
    with c.part(name,key=('wing',case,far),at=a,degrees=angle(a,end),scale_y=extent/length):
        if case:
            curve(c,[(0,-4),(-width,-3),(-width,12),(-width,26),
                     (-width,43),(-6,60),(0,64),
                     (7,62),(width,42),(width,22),
                     (width,6),(7,-4),(0,-4)],DARK if far else SHELL,INK,1.6)
            c.line([(-5,4),(-7,19),(-7,38),(-3,56)],LITE,2.)
            c.line([(4,6),(5,24),(3,49)],EDGE,1.1)
        else:
            membrane=(180,215,206,195) if not far else (134,174,174,170)
            vein=(91,138,136,225)
            curve(c,[(0,0),(-width,8),(-width*1.3,28),(-width,47),
                     (-width*.6,74),(-3,88),(4,89),
                     (14,87),(20,55),(13,27),
                     (10,10),(4,1),(0,0)],membrane,vein,1.2)
            c.line([(0,1),(0,26),(3,57),(4,84)],vein,1.3)
            for y in (20,40,60):
                c.line([(1,y),(-9,y+10),(-12,y+18)],vein,.9)
                c.line([(1,y),(9,y+10),(12,y+18)],vein,.9)


def chest(c,yaw,dy):
    root=project(yaw,(0,124+dy,0))
    w=19+6*abs(math.cos(math.radians(yaw)))
    with c.part('thorax',key=('thorax',yaw),at=root):
        curve(c,[(0,-22),(-w,-23),(-w-2,-7),(-w,9),
                 (-w*.8,23),(-w*.45,31),(0,31),
                 (w*.45,31),(w*.8,23),(w,9),
                 (w+2,-7),(w,-23),(0,-22)],SHELL,INK,2.)
        c.oval((0,-8),w*.93,17,RUST,INK,1.4)
        c.oval((0,-8),w*.65,13,AMBER,None)
        c.oval((0,-7),w*.38,10,DARK,None)
        c.line([(-w*.7,10),(-w*.42,18),(0,21),(w*.42,18),(w*.7,10)],LITE,1.5)


def neckerchief(c, yaw, dy):
    """A tied scarf draped on the front of the thorax, independent of its shell."""
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    root=project(yaw,(0,112+dy,0))
    w=17+5*abs(co)
    front=12*f
    # Its wrap follows the neck; the triangle hangs off the chest in the
    # direction of the face, narrowing naturally in the profile views.
    a=12+7*abs(co)
    with c.part('neckerchief',key=('neckerchief',yaw),at=root):
        curve(c,[(-w,-6),(-w*.75,-10),(-w*.35,-7),(0,-5),
                 (w*.35,-7),(w*.75,-10),(w,-6),
                 (w+2,-1),(w,4),(w*.70,7),
                 (w*.2,11),(-w*.4,10),(-w*.78,5),
                 (-w,3),(-w-1,-2),(-w,-6)],SCARF_D,INK,1.4)
        c.line([(-w*.83,-3),(-w*.40,1),(0,3),(w*.44,0),(w*.82,-3)],SCARF_L,1.6)
        # Keep one broad readable cloth shape rather than little collar tabs.
        curve(c,[(front-a,4),(front-a*.65,1),(front+a*.5,1),(front+a,4),
                 (front+a*.81,13),(front+a*.40,22),(front+2*f,31),
                 (front-a*.45,24),(front-a*.78,12),(front-a,4)],SCARF,INK,1.5)
        c.line([(front-a*.78,7),(front-a*.37,16),(front+2*f,27)],SCARF_L,1.6)
        c.line([(front+a*.69,8),(front+a*.40,16),(front+2*f,25)],SCARF_D,1.5)
        # Knot and short cloth ends on the anatomical rear of the neck.
        knot=-w*.70*f
        c.oval((knot,-1),4.6,3.8,SCARF,INK,1.1)
        c.line([(knot-2,-2),(knot+2,-2)],SCARF_L,1.)


def cowboy_hat(c,yaw,dy):
    """Cattleman hat above the brows; the antennae emerge above the crown."""
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    center=project(yaw,(0,88+dy,6))
    # Longer front-to-back in profile, with the lateral brim curl visible
    # in frontal and three-quarter views. No perspective side extrusion.
    w=33+5*abs(f)
    cw=17+3*abs(f)
    shift=3*f
    l,r=-w,w
    with c.part('cowboy_hat',key=('cowboy_hat',yaw),at=center):
        curve(c,[(l,-22),(l-3,-25),(l-4,-30),(l,-30),
                 (l+9,-26),(l+12,-23),(-cw,-22),
                 (-cw*.1,-19),(cw*.4,-19),(cw,-23),
                 (r-12,-26),(r-5,-33),(r,-32),
                 (r+4,-30),(r+2,-24),(r-2,-21),
                 (r-12,-12),(13,-12),(0,-13),
                 (-18,-13),(l+9,-15),(l,-22)],HAT_D,INK,1.65)
        curve(c,[(l,-25),(l-1,-28),(l-1,-30),(l+1,-30),
                 (l+11,-26),(-cw,-23),(0,-23),
                 (cw,-24),(r-8,-29),(r,-32),
                 (r+2,-28),(r-1,-24),(r-7,-22),
                 (10,-13),(-14,-15),(l,-25)],HAT_L,INK,1.25)
        # Pinched crown with a central cattleman crease. The projected
        # peak moves toward the forward-facing end on the profile.
        curve(c,[(-cw,-23),(-cw,-33),(-cw+2,-43),(-cw+6,-46),
                 (-cw+10,-50),(shift-4,-47),(shift,-45),
                 (shift+5,-48),(cw-7,-51),(cw-4,-46),
                 (cw,-43),(cw,-32),(cw+1,-24),
                 (cw*.4,-20),(-cw*.5,-20),(-cw,-23)],HAT,INK,1.6)
        c.line([(-cw+5,-44),(-cw+10,-46),(shift,-42),(cw-8,-46),(cw-4,-44)],HAT_D,1.5)
        c.line([(-cw+3,-39),(-cw+2,-32),(-cw+3,-27)],HAT_L,1.5)
        c.poly([(-cw,-29),(-cw*.45,-26),(cw*.38,-26),(cw,-30),
                (cw+1,-24),(cw*.35,-21),(-cw*.5,-21),(-cw,-24)],HAT_BAND,INK,1.15)
        c.line([(-cw*.8,-27),(-cw*.3,-24),(cw*.55,-25)],HAT_D,1.)
        # Small brass pin at the front of the hat band.
        c.oval((7*f,-25),2.6,2.2,CREAM,HAT_D,.8)
        c.line([(l+3,-26),(l+11,-21),(l+16,-20)],HAT_L,1.1)
        c.line([(r-13,-22),(r-6,-26),(r-2,-29)],HAT,1.1)

def head(c,yaw,p,dy):
    center=project(yaw,(0,88+dy,6))
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    w=20+4*abs(co)
    with c.part('head',key=('head',yaw,p.blink,p.mouth),at=center):
        c.oval((0,0),w,24,DARK,INK,1.8)
        c.oval((-2*f,-8),w*.81,14,SHELL,None)
        # Compound eyes occupy the sides of the head, with a small cheek and
        # mouth on the forward-facing surface. No human nose or eyeballs.
        sides=sorted((-1,1),key=lambda s:depth(yaw,s))
        for s in sides:
            far=s==sides[0]
            ex=s*12*co+11*f
            ey=-1. if not far else -4.
            rx=(5.5 if far else 10.5)*(0.65+.35*abs(co))
            if p.blink:
                c.line([(ex-rx,ey),(ex,ey+2),(ex+rx,ey)],INK,2.5)
            else:
                c.oval((ex,ey),rx,13 if not far else 10,'#1c252b',INK,1.4,angle=-10*f)
                c.oval((ex-2.0,ey-4),rx*.48,5.2,'#83918c',None)
                c.disk((ex-2.3,ey-6),2.2,CREAM,None)
                c.line([(ex-rx*.55,ey+4),(ex,ey+6),(ex+rx*.43,ey+3)],'#394e50',1.)
        mx=10*f
        if p.mouth:
            c.oval((mx,15),5,3.3,INK,None)
        else:
            c.line([(mx-4,15),(mx,17),(mx+4,15)],INK,1.5)
    for s in (-1,1):
        root=project(yaw,(s*10,70+dy,5))
        mid=project(yaw,(s*17,39+dy,-1+3*p.wave))
        tip=project(yaw,(s*24,26+dy,8+5*p.wave))
        part_link(c,f'antenna_{s:+d}_base',root,mid,1.9,s==1)
        part_link(c,f'antenna_{s:+d}_tip',mid,tip,1.35,s==1)
        with c.part(f'antenna_{s:+d}_knob',key='antenna_tip',at=tip):
            c.oval((0,0),2.4,3.1,DARK,INK,.9)


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    dy=p.bob-17*p.air
    far,near=sorted((-1,1),key=lambda s:depth(yaw,s))
    # Back limbs and wings first; the illuminated abdomen is not concealed
    # behind an opaque jacket or a continuous full-length wing case.
    for s in (far,near):
        if p.wing>.01:
            wing(c,p,yaw,s,s==far,dy,False)
    leg(c,p,yaw,far,True,dy)
    arm(c,p,yaw,far,False,True,dy)
    arm(c,p,yaw,far,True,True,dy)
    abdomen(c,yaw,p,dy)
    wing(c,p,yaw,far,True,dy,True)
    wing(c,p,yaw,near,False,dy,True)
    leg(c,p,yaw,near,False,dy)
    chest(c,yaw,dy)
    arm(c,p,yaw,near,True,False,dy)
    neckerchief(c,yaw,dy)
    head(c,yaw,p,dy)
    cowboy_hat(c,yaw,dy)
    arm(c,p,yaw,near,False,False,dy)
    return c.finish()


def render_frame(row,i,n):
    mirrored=row in MIRROR_OF
    base=MIRROR_OF.get(row,row)
    if base=='turnaround':
        yaw=TURN_YAWS[n-1-i if mirrored else i]
    else:
        yaw=-YAW if mirrored else YAW
    return render_pose(pose(base,i,n),yaw)


TRACK_PARENTS={'head':'thorax','abdomen':'thorax',
               'cowboy_hat':'head','neckerchief':'thorax'}
for s in (-1,1):
    for name in ('elytron','wing'):
        TRACK_PARENTS[f'{name}_{s:+d}']='thorax'
    a=f'antenna_{s:+d}'
    TRACK_PARENTS.update({a+'_base':'head',a+'_tip':a+'_base',a+'_knob':a+'_tip'})
    l=f'leg_{s:+d}'
    TRACK_PARENTS.update({l+'_thigh':'thorax',l+'_shin':l+'_thigh',l+'_foot':l+'_shin'})
    for kind in ('upper','middle'):
        a=f'arm_{s:+d}_{kind}'
        TRACK_PARENTS.update({a+'_proximal':'thorax',a+'_distal':a+'_proximal',a+'_hand':a+'_distal'})


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook

    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)]+list(parts.values())


def render_canonical(out_dir, **opts):
    from ...authoring.sheet_build import write_canonical

    return write_canonical(TARGET_NAME, ROWS, render_frame, out_dir, auto_crop=False)


TARGETS = {
    TARGET_NAME: {
        "render": render,
        "render_canonical": render_canonical,
        "actor_metadata": ACTOR_METADATA,
    },
}
