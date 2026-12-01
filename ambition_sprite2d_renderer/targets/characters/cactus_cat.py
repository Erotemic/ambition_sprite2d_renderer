"""Western cactus cat: a prickly desert feline with a branching cactus tail.

Rigid local parts use the existing PartScene publisher. The gait and two-link
leg solver come from the shared authoring toolbox. No attacks, collision rules,
projectile effects, or floor shadows are baked into the artwork.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ...rigbuild.quadruped import WALK_PHASES, GALLOP_PHASES
from ...authoring.surface_gait import sample_step
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track, lerp_tuple as mix,
)
from ...authoring.part_scene import PartScene

TARGET_NAME = 'cactus_cat'
FRAME_SIZE = (304, 232)
GROUND = 212.
BODY_BOX = (87, 109, 217, 213)
BASE_ROWS = [('idle', 12, 100), ('walk', 16, 75), ('run', 16, 55),
             ('notice', 8, 85), ('windup', 10, 75), ('attack_side', 16, 55),
             ('hit', 8, 70), ('death', 14, 85), ('death_idle', 1, 200),
             ('turnaround', 5, 90)]
MIRROR_OF = {a+'~mirrored': a for a, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(a+'~mirrored', n, ms) for a,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','death_idle'}
# Each leg and tail piece retains its own rigid local pivot. View changes
# and expression swaps are stepped; the ordinary locomotion is interpolated.
TWEENS = [a+s for a in ('idle','walk','run','notice','windup','hit') for s in ('','~mirrored')]
TRAITS = ['western','enemy','wildlife','quadruped','cat','cactus']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Cactus Cat'},
    'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Medium',
             'locomotion_hint':'Walk','traits':TRAITS},
    'capabilities': {'traversal': {'walk':True}},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'animation_bindings': {k:{'animation':v,'events':[]} for k,v in (
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side'),
        ('combat.hurt','hit'),('combat.death','death'))},
    'tags':TRAITS,
    'authoring_description': ('A stocky green desert cat, with succulent ribs, cream cactus spines, '
                              'a branching tail, broad paws and golden slit eyes.'),
    'gameplay_description': ('Stalks and pounces. Spines are cosmetic here; contact damage and other '
                             'combat mechanics belong to the game.')}

INK='#25372e'; GREEN='#568c50'; DARK='#366747'; DEEP='#294b3a'; LIGHT='#83af62'
RIDGE='#b7cd82'; BELLY='#c9d49b'; SHADE='#72965d'; FAR='#416b48'; FAR_D='#31513f'
SPINE='#f1dfb0'; SPINE_D='#aa976d'; PINK='#b86f67'; PINK_D='#804d4e'
EYE='#f5c55a'; PUPIL='#26372b'; NOSE='#51453d'


def thorn(c,x,y,angle,length=8.,width=2.2):
    """Paint one tapered spine and its inset areole, in part-local space."""
    def p(a,b): return add((x,y),rot((a,b),angle))
    c.poly([p(-width,1),p(-width*.55,-length*.60),p(0,-length),
            p(width*.75,-length*.44),p(width,1)],SPINE,INK,.85)
    c.line([p(0,-length+2),p(.7,-2)],SPINE_D,.7)
    c.oval((x,y),2.2,1.5,DARK,None)


def areole(c,x,y,angle=0):
    c.oval((x,y),2.6,2.0,DARK,None)
    c.line([(x,y),add((x,y),rot((-4,-3.5),angle))],SPINE,.9)
    c.line([(x,y),add((x,y),rot((.8,-5.1),angle))],SPINE,1.05)
    c.line([(x,y),add((x,y),rot((3.6,-2.7),angle))],SPINE,.9)
    c.disk((x,y),1.25,SPINE_D,None)


def body(c,view):
    # Side silhouette is a cat's arched back, chest, and tucked waist rather
    # than an oval cactus with stick legs. Rib grooves follow that silhouette.
    with c.part('torso',key=('torso',view)):
        if view=='front':
            curve(c,[(0,-28),(-22,-30),(-36,-13),(-34,4),(-34,24),(-17,33),(0,33),
                     (17,33),(34,24),(34,4),(36,-13),(22,-30),(0,-28)],GREEN,INK,2.2)
            curve(c,[(0,-19),(-17,-20),(-22,-5),(-20,8),(-20,25),(-8,30),(0,31),
                     (8,30),(20,25),(20,8),(22,-5),(17,-20),(0,-19)],BELLY,None)
            for x in (-24,24):
                c.line([(x,-14),(x*1.12,1),(x,18)],DARK,2)
                for y in (-5,10):areole(c,x,y,90 if x>0 else -90)
            for x,s in ((-31,-1),(31,1)):thorn(c,x,-13,s*65,7)
        else:
            q=.80 if view=='quarter' else 1.
            def p(points):return [(x*q,y) for x,y in points]
            def cv(points,col,edge=INK,w=2.):curve(c,p(points),col,edge,w)
            cv([(-53,-4),(-55,-20),(-38,-29),(-23,-29),(-5,-29),(10,-20),(25,-24),
                (44,-30),(53,-12),(53,2),(55,20),(42,32),(26,29),
                (6,26),(-8,16),(-28,22),(-45,25),(-57,13),(-53,-4)],GREEN)
            cv([(-47,-7),(-40,-24),(-22,-26),(-10,-24),(8,-17),(17,-18),(34,-24),
                (43,-23),(47,-18),(45,-12),(21,-12),(6,-9),(-8,-13),
                (-25,-19),(-40,-15),(-47,-7)],LIGHT,None)
            cv([(-46,12),(-31,9),(-16,8),(-3,15),(12,21),(28,23),(46,14),
                (49,22),(38,30),(26,28),(6,26),(-8,16),(-28,22),(-39,24),(-47,19),(-46,12)],BELLY,None)
            # Each long rib curves with the flank; the highlight is inset.
            for x,ys in [(-36,-20),(-18,-24),(2,-20),(22,-22),(39,-18)]:
                c.line(p([(x,ys),(x+3,-8),(x+1,5),(x-2,15)]),DARK,1.9)
                c.line(p([(x+3,ys+2),(x+6,-7),(x+4,4)]),RIDGE,1.15)
            for x,y in [(-39,-5),(-20,-10),(-5,-3),(15,-8),(34,-5),(-30,10),(23,13)]:
                areole(c,x*q,y,-28)
            for x,y,a,L in [(-45,-19,-35,9),(-32,-27,-17,10),(-15,-27,4,8),(3,-23,12,9),
                            (23,-24,13,10),(41,-23,27,8),(-52,4,-80,8)]:
                thorn(c,x*q,y,a,L)


def leg_piece(c,name,at,angle,length,fore,near,upper):
    # The raster extends a little past each joint so that pivot rotations do
    # not expose gaps. Length is a constant rest-bone length, not a pose scale.
    col=GREEN if near else FAR; sh=DARK if near else FAR_D
    w=12.2 if upper and not fore else 8.8 if upper else 5.9
    tip=w*.68 if upper else w*.78
    with c.part(name,key=('leg',name,length),at=at,degrees=angle):
        curve(c,[(0,-5),(-w,-5),(-w,3),(-w,9),(-w*.95,length*.55),(-tip,length-3),(-tip,length),
                 (-tip,length+4),(tip,length+4),(tip,length),
                 (tip,length-3),(w*.85,length*.55),(w,9),(w,2),(w,-5),(0,-5)],col,INK,1.6)
        c.line([(-w*.49,2),(-w*.62,length*.43),(-tip*.5,length-2)],LIGHT if near else GREEN,1.8)
        c.line([(w*.55,5),(w*.44,length*.57),(tip*.5,length-1)],sh,1.55)
        if near:
            areole(c,-1,length*.43,-80)
            if upper:thorn(c,-w*.95,7,-76,6)
            elif fore:thorn(c,-w*.8,length*.40,-85,11); thorn(c,-w*.9,length*.70,-91,7)


def leg(c,name,root,goal,fore,near,pitch=0.):
    l1,l2=(25.,26.) if fore else (26.,29.)
    mid,end=two_bone_ik_points(root,goal,l1,l2,bend=1 if fore else -1,extension_margin=.15)
    angle=lambda a,b:math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))-90.
    leg_piece(c,name+'_upper',root,angle(root,mid),l1,fore,near,True)
    leg_piece(c,name+'_lower',mid,angle(mid,end),l2,fore,near,False)
    col=GREEN if near else FAR
    with c.part(name+'_paw',key=('paw',near),at=end,degrees=pitch):
        curve(c,[(-6,-4),(-10,-2),(-10,5),(-6,6),(-1,7),(10,7),(13,4),
                 (15,1),(12,-3),(7,-3),(3,-4),(-2,-7),(-6,-4)],col,INK,1.7)
        c.line([(3,1),(4,5)],DARK,1.2);c.line([(8,0),(9,5)],DARK,1.2)
        c.poly([(11,-1),(14,1),(11,3)],SPINE,INK,.8)
        c.line([(-5,-2),(3,-2),(8,-1)],LIGHT if near else GREEN,1.4)


def tail_piece(c,name,length,width,terminal=False):
    # Local positive x follows the cactus branch. The overlapping rounded
    # joints are hidden by the next proximal piece, like the ribs on a pad.
    with c.part(name,key=('tail',name,length,width)):
        w=width; r=w*.77
        curve(c,[(0,-w),(-w,-w),(-w,w), (0,w),
                 (length*.4,w),(length*.8,r),(length,r),
                 (length+r,r),(length+r,-r),(length,-r),
                 (length*.65,-r),(length*.3,-w),(0,-w)],GREEN,INK,1.9)
        c.line([(0,-w*.53),(length*.50,-w*.55),(length,-r*.5)],LIGHT,2.4)
        c.line([(1,w*.48),(length*.52,w*.51),(length,r*.47)],DARK,1.6)
        for x in (length*.24,length*.65):
            thorn(c,x,-w*.9,0,7 if not terminal else 6)
            thorn(c,x,w*.89,180,6)
            areole(c,x,0,-40)
        if terminal:thorn(c,length+r*.70,0,90,7)


def tail(c, socket, angles):
    base, middle, tip = angles
    base_length, middle_length = 30, 26
    c.attach('tail_base', 'torso', offset=socket, degrees=base)
    c.attach('tail_middle', 'tail_base', offset=(base_length, 0), degrees=middle - base)
    c.attach('tail_tip', 'tail_middle', offset=(middle_length, 0), degrees=tip - middle)
    c.attach('tail_branch', 'tail_tip', offset=(7, 0), degrees=-64)

    tail_piece(c, 'tail_branch', 17, 5.8, True)
    tail_piece(c, 'tail_tip', 24, 7.0, True)
    tail_piece(c, 'tail_middle', middle_length, 8.5)
    tail_piece(c, 'tail_base', base_length, 10.)


def ears(c,name,at,angle,far=False):
    col=FAR if far else GREEN
    with c.part(name,key=('ear',far),at=at,degrees=angle):
        curve(c,[(-9,7),(-13,-4),(-11,-17),(-4,-23),(2,-21),(8,-11),(12,3),
                 (11,11),(-5,13),(-9,7)],col,INK,1.9)
        c.poly([(-5,4),(-7,-8),(-4,-15),(1,-12),(6,4),(1,7)],PINK_D if far else PINK,None)
        c.line([(-6,-12),(-8,-4),(-5,3)],LIGHT if not far else GREEN,1.5)
        thorn(c,-4,-20,-15,6,1.7)


def head(c,at,angle,view,blink=False,snarl=False):
    front=view=='front'; quarter=view=='quarter'
    # A short cat muzzle, large triangular ears and cheek tufts keep it
    # feline even at small scale; the spines are not a mane of random spikes.
    ear_points=((-17,-18),(17,-18)) if front else ((12,-20),(-16,-19))
    for name,p,tilt,far in [('far_ear',ear_points[0],18 if not front else -15,True),
                              ('near_ear',ear_points[1],-19 if not front else 15,False)]:
        if snarl:tilt+=-22 if p[0]<0 else 22
        ears(c,name,add(at,rot(p,angle)),angle+tilt,far)
    with c.part('head',key=('head',view,blink,snarl),at=at,degrees=angle):
        if front:
            curve(c,[(0,-23),(-20,-25),(-28,-14),(-28,0),(-29,10),(-22,20),(-13,24),
                     (-6,28),(6,28),(13,24),(22,20),(29,10),(28,0),(28,-14),(20,-25),(0,-23)],GREEN,INK,2.1)
            c.poly([(-11,-20),(0,-23),(11,-20),(8,-8),(0,-4),(-8,-8)],LIGHT,None)
            for s in (-1,1):
                x=s*14
                c.oval((s*8,14),10,8,BELLY,None)
                c.line([(s*6,-19),(s*9,-12),(s*7,-7)],DARK,1.4)
                if blink:c.line([(x-7,-4),(x,-1),(x+7,-4)],INK,2.1)
                else:
                    c.oval((x,-4),8,6,EYE,INK,1.4,angle=s*10)
                    c.oval((x,-4),2.0,4.7,PUPIL,None)
                    c.disk((x-1,-6),1.3,'#fff3c5',None)
                for y in (10,15,20):thorn(c,s*(21 if y==15 else 19),y,s*90,7,1.5)
                c.line([(s*9,17),(s*27,15)],SPINE_D,1.2)
            c.poly([(-5,9),(5,9),(0,14)],NOSE,INK,1.2)
            c.line([(0,14),(0,18),(-7,21)],INK,1.4);c.line([(0,18),(7,21)],INK,1.4)
        else:
            curve(c,[(-27,1),(-32,-10),(-23,-24),(-9,-24),(7,-27),(19,-16),(21,-6),
                     (23,-4),(28,-1),(29,3),(30,8),(25,13),(21,14),
                     (22,24),(8,27),(-4,23),(-15,25),(-23,17),(-25,10),(-28,7),(-29,4),(-27,1)],GREEN,INK,2.1)
            curve(c,[(-2,11),(4,6),(15,5),(22,7),(25,8),(27,11),(21,15),
                     (20,24),(6,25),(-2,20),(-7,17),(-6,13),(-2,11)],BELLY,None)
            c.poly([(-21,-13),(-12,-23),(-1,-23),(8,-19),(0,-10),(-10,-8)],LIGHT,None)
            c.line([(-7,-23),(-5,-14),(-1,-8)],DARK,1.5)
            c.line([(-20,-10),(-15,-1),(-14,8)],DARK,1.5)
            if quarter and not blink:
                c.oval((20,-8),5.3,5.8,EYE,INK,1.1);c.oval((21,-8),1.6,4.2,PUPIL,None)
            if blink:c.line([(1,-7),(8,-4),(15,-7)],INK,2.1)
            else:
                c.oval((8,-6),9.2,7.0,EYE,INK,1.65,angle=-9)
                c.oval((11,-6),2.3,5.2,PUPIL,None)
                c.disk((9,-8),1.5,'#fff3c5',None)
                c.line([(-1,-13),(6,-15 if not snarl else -11),(17,-9)],DEEP,2.0)
            c.poly([(24,1),(29,3),(27,7),(24,5)],NOSE,INK,1.2)
            if snarl:
                c.poly([(10,13),(27,11),(22,20),(15,19)],PINK_D,INK,1.3)
                c.poly([(22,12),(26,12),(22,17)],SPINE,INK,.7)
            else:
                c.line([(27,7),(24,11),(17,13),(12,12)],INK,1.3)
                c.line([(24,11),(25,14),(21,17)],INK,1.)
            for x,y,a,L in [(-24,-3,-78,10),(-26,7,-96,11),(-20,17,-135,10),(-6,22,-160,6)]:thorn(c,x,y,a,L,1.7)
            for x,y in [(16,10),(20,12),(13,13)]:c.disk((x,y),.9,DARK,None)
            c.line([(18,12),(31,14),(39,13)],SPINE_D,1.2)
            c.line([(18,15),(30,19),(35,19)],SPINE_D,1.1)


def render_pose(anim,i,n,view='side', *, tail_phase=None):
    """Draw a body sample with an optional independent tail cycle phase."""
    t=phase(i,n,anim in LOOPS); w=math.tau*t
    walk=anim in ('walk','run'); speed=1. if anim=='walk' else 1.6 if anim=='run' else 0.
    wind=track(t,[(0,0),(.55,1),(1,1)]) if anim=='windup' else 0.
    leap=reach=0.
    if anim=='attack_side':
        wind=track(t,[(0,.8),(.15,1),(.32,0),(1,0)])
        leap=track(t,[(0,0),(.22,0),(.44,1),(.64,.65),(.78,0),(1,0)])
        reach=track(t,[(0,0),(.25,0),(.43,1),(.62,1),(.82,.15),(1,0)])
    hurt=math.sin(math.pi*t) if anim=='hit' else 0.
    notice=math.sin(math.pi*t) if anim=='notice' else 0.
    dead=track(t,[(0,0),(.7,1),(1,1)]) if anim=='death' else float(anim=='death_idle')
    x=152-9*wind+13*reach-6*hurt
    y=151+9*wind-29*leap+26*dead-2*speed*abs(math.sin(w))+.7*math.sin(w)*(1-dead)
    tilt=6*wind-10*leap+5*dead+3*hurt
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.bind('torso', (x, y), degrees=tilt)
    # Near and far limbs have stable identities. A front view projects the
    # shoulder and hip pairs separately rather than squeezing the side art.
    if view=='front':
        roots={'far_hind':(-24,4),'near_hind':(24,4),'far_fore':(-16,9),'near_fore':(16,9)}
        foot_x={'far_hind':-28,'near_hind':28,'far_fore':-17,'near_fore':17}
        headpos=(0,-29); tailroot=(-14,-15); angles=(-135,-105,-84)
    elif view=='quarter':
        roots={'far_hind':(-40,1),'near_hind':(-27,7),'far_fore':(27,1),'near_fore':(9,8)}
        foot_x={'far_hind':-43,'near_hind':-26,'far_fore':29,'near_fore':10}
        headpos=(35,-28); tailroot=(-40,-12); angles=(-156,-114,-75)
    else:
        roots={'far_hind':(-38,2),'near_hind':(-30,7),'far_fore':(38,2),'near_fore':(29,7)}
        foot_x={'far_hind':-38,'near_hind':-31,'far_fore':39,'near_fore':35}
        headpos=(47,-22); tailroot=(-47,-12); angles=(-158,-112,-65)
    def B(p):return add((x,y),rot(p,tilt))
    tail_angle = w if tail_phase is None else math.tau * tail_phase
    twitch=(4+7*wind+5*speed)*math.sin(tail_angle)
    tail(c, tailroot, tuple(a+twitch*(k+1)/3-dead*(20+18*k) for k,a in enumerate(angles)))
    def draw_leg(name):
        fore=name.endswith('fore');near=name.startswith('near'); root=B(roots[name])
        p=GALLOP_PHASES if anim=='run' else WALK_PHASES
        fx,lift,pitch=sample_step(t+p[name],foot_x[name],13*speed,9*speed) if walk else (foot_x[name],0.,0.)
        fx+=(-5 if fore else -9)*wind
        fx+=reach*(39 if fore else -23)
        lift+=leap*(53 if fore else 18)
        fx+=dead*(20 if fore else -17)
        if reach and fore: pitch-=28*reach
        if dead: pitch=15*dead
        goal=(x+fx,GROUND-7-lift-(0 if near else 5))
        leg(c,name,root,goal,fore,near,pitch)
    draw_leg('far_hind');draw_leg('far_fore')
    body(c,view)
    draw_leg('near_hind');draw_leg('near_fore')
    h=B((headpos[0]+7*reach,headpos[1]+8*wind-6*notice+13*dead))
    head(c,h,tilt-8*notice+7*wind+15*reach+16*dead,view,
         blink=(anim=='idle' and i==8) or hurt>.6 or dead>.55,snarl=wind>.35 or reach>.25 or hurt>.2)
    return c.finish()


def render_frame(row,i,n):
    mirrored=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    if base=='turnaround':
        j=n-1-i if mirrored else i
        view='front' if j==2 else 'quarter' if j in (1,3) else 'side'
        im=render_pose('idle',0,12,view)
        return rigdoc.mirrored_canvas(im) if j<2 else im
    im=render_pose(base,i,n)
    return rigdoc.mirrored_canvas(im) if mirrored else im


TRACK_PARENTS={'head':'torso','near_ear':'head','far_ear':'head'}
for name in ('far_hind','far_fore','near_hind','near_fore'):
    TRACK_PARENTS[name+'_upper']='torso'
    TRACK_PARENTS[name+'_lower']=name+'_upper'
    TRACK_PARENTS[name+'_paw']=name+'_lower'


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook

    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
        track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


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
