"""Snake Eyes: a single-headed diamondback outlaw with a pair of dice for a rattle.

Flexible skin sections are local deforming rasters; the skull, jaw, hat and
individual dice are separate pivoted parts. The dice always show one on their
principal faces. No world-space attacks, shadows or gambling rules are baked.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from ...authoring import rigdoc
from ...core.curves import bezier
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    add, sub, mul, unit, perp, rotate_point as rot, lerp_tuple as mix, frame_phase as phase, smooth_track as track,
)
from ...authoring.part_scene import PartScene

TARGET_NAME = 'snake_eyes'
FRAME_SIZE = (320, 256)
GROUND = 238.
CX = 160.
BODY_BOX = (89, 78, 231, 239)
BASE_ROWS = [('idle', 12, 110), ('walk', 14, 80), ('run', 12, 65),
             ('notice', 8, 85), ('windup', 10, 75), ('attack_side', 20, 55),
             ('rattle', 12, 65), ('shoot', 12, 80), ('talk', 8, 110),
             ('hit', 6, 80), ('death', 12, 95), ('death_idle', 1, 200),
             ('turnaround', 5, 100)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','rattle','talk','death_idle'}
# The flexible skin needs discrete deformation samples; rigid named parts
# remain runtime parts even in clips that are not transform-interpolated.
TWEENS = ['idle','talk','rattle','idle~mirrored','talk~mirrored','rattle~mirrored']
TRAITS = ['western','enemy','outlaw','snake','gambling','no_hands']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Snake Eyes'},
    'body': {'body_plan': 'Serpentine', 'body_kind': 'Snake', 'mass_class': 'Medium',
             'locomotion_hint': 'Slither', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'crawl': True}, 'interactions': {'talk': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation':'idle','frame':0}},
    'animation_bindings': {k: {'animation': v, 'events': []} for k,v in (
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'), ('action.melee.primary','attack_side'),
        ('action.ranged.primary','shoot'), ('interaction.talk','talk'),
        ('combat.hurt','hit'), ('combat.death','death'))},
    'tags': TRAITS,
    'authoring_description': ('A single-headed desert diamondback in a worn gambler hat and red bandana. '
        'Two ivory casino dice replace the keratin rattle; both present a single pip.'),
    'gameplay_description': ('Rattles before a forward strike. Rattle and open-jaw cast gestures are visual poses only; '
        'projectiles, hit timing and enemy behavior are game-owned.'),
}
INK='#382521'; HIDE='#b77c44'; LIGHT='#e1b47a'; DARK='#875335'; DEEP='#684334'
BELLY='#eacb8d'; BELLY_D='#bd985e'; CREAM='#f7e4b0'
PATCH='#704434'; PATCH_L='#d4ab72'; RED='#a63836'; RED_D='#682b30'; RED_L='#d75b4b'
HAT='#614333'; HAT_D='#402d29'; HAT_L='#936746'; BAND='#302a2b'; BRASS='#d7a550'
MOUTH='#4d282b'; TONGUE='#bd4c55'; EYE='#f4c45a'; PUPIL='#292225'


def path(start, *sections):
    """Sample the authored cubic control points using the shared curve kernel."""
    pts=[start]
    for a,b,z in zip(sections[::3],sections[1::3],sections[2::3]):
        pts.extend(bezier(pts[-1],a,b,z,n=14)[1:])
    return pts


def skin(c, points, radii, *, diamonds=True, belly=True, caps=(True,True)):
    # Cross-sections of one local deforming skin raster, not a chain of
    # outlined circles. The same authored centerline locates the markings.
    ns=[perp(unit(sub(points[min(i+1,len(points)-1)], points[max(0,i-1)])))
        for i in range(len(points))]
    def side(i,f): return add(points[i],mul(ns[i],radii[i]*f))
    def strip(lo,hi,color):
        c.poly([side(i,lo) for i in range(len(points))]+[side(i,hi) for i in reversed(range(len(points)))],color,None)
    strip(-1,1,HIDE)
    strip(-.95,-.48,LIGHT)
    strip(.42,.98,BELLY if belly else DARK)
    strip(.76,.98,BELLY_D if belly else DEEP)
    # Arc-length sampling keeps diamond and belly plate spacing consistent
    # across poses. These are paint coordinates, not a second skeletal solver.
    length=0.; last=-100.
    for i in range(3,len(points)-3):
        length+=math.dist(points[i-1],points[i])
        if length-last < 17: continue
        last=length
        if radii[i]<6: continue
        tangent=unit(sub(points[i+1],points[i-1]))
        if diamonds:
            mid=side(i,-.24); r=radii[i]
            shape=[add(mid,mul(tangent,-min(9,r*.8))),side(i,-.88),
                   add(mid,mul(tangent,min(9,r*.8))),side(i,.30)]
            c.poly(shape,PATCH,PATCH_L,1.15)
            c.line([add(mid,mul(tangent,-r*.31)),side(i,-.66)],DEEP,.8)
        if belly:
            c.line([side(i,.43),add(side(i,.70),mul(tangent,1.8)),side(i,.98)],BELLY_D,1.15)
    c.line([side(i,-1) for i in range(len(points))],INK,2.)
    c.line([side(i,1) for i in range(len(points))],INK,2.)
    c.line([side(i,.42) for i in range(len(points))],DARK,1.)
    for i,enabled in zip((0,len(points)-1),caps):
        if enabled: c.line([side(i,-1),side(i,1)],INK,1.4)


def section(c,name,pts,r0,r1,*,diamonds=True,belly=True,key=None,caps=(True,True),parent=None):
    anchor=pts[0]
    # Radius follows the authored centerline rather than global x or y.
    dist=[0.]
    for a,b in zip(pts,pts[1:]): dist.append(dist[-1]+math.dist(a,b))
    rs=[r0+(r1-r0)*d/max(.01,dist[-1]) for d in dist]
    with c.part(name,anchor,key=key,parent=parent):
        skin(c,pts,rs,diamonds=diamonds,belly=belly,caps=caps)


def die(c,name,size):
    # The principal face is orthographic. A beveled ivory rim supplies
    # material, not a perspective extrusion. Each die shows precisely one.
    with c.part(name,key=('die',size)):
        r=size/2; b=2.6
        q=[(-r+b,-r),(r-b,-r),(r,-r+b),(r,r-b),(r-b,r),(-r+b,r),(-r,r-b),(-r,-r+b)]
        c.poly(q,CREAM,INK,1.7)
        c.poly([(-r+b,-r+1),(r-b,-r+1),(r-3,-r+4),(-r+3,-r+4),(-r+3,r-3),(-r+1,r-b),(-r+1,-r+b)],'#fff4d2',None)
        c.line([(-r+b,r-1),(r-b,r-1),(r-1,r-b),(r-1,-r+b)],BELLY_D,1.7)
        c.disk((0,0),r*.32,PUPIL,None)
        c.oval((-.65,-.85),r*.12,r*.08,'#705548',None)


def hat(c,view):
    front=view=='front'; quarter=view=='quarter'
    # A gambler's low crown and swept brim; crown crease is local paint.
    with c.part('hat',key=('hat',view)):
        if front:
            curve(c,[(-38,0),(-40,-7),(-30,-9),(-22,-8),(-18,-13),(-21,-29),(-10,-30),(-4,-32),(-2,-25),(0,-26),(9,-32),(20,-30),(21,-20),(21,-14),(24,-10),(26,-7),(43,-8),(43,8),(30,10),(12,16),(-16,16),(-38,8),(-40,6),(-40,2),(-38,0)],HAT,INK,2)
            c.poly([(-23,-10),(23,-10),(28,-4),(10,0),(-10,0),(-28,-4)],BAND,INK,1.3)
            c.line([(-10,-25),(0,-22),(10,-25)],HAT_D,1.6)
            c.line([(-35,4),(-21,9),(0,11),(21,9),(35,4)],HAT_L,1.6)
            x=0
        else:
            shift=3 if quarter else 0
            curve(c,[(-38,-3),(-31,0),(-26,0),(-22,-4),(-18,-12),(-19,-29),(-8,-31),(0,-34),(6,-26),(13,-27),(23,-31),(26,-22),(26,-11),(27,-7),(35,-8),(43,-14),(44,-6),(41,4),(29,7),(12,9),(-16,11),(-39,7),(-44,4),(-43,-1),(-38,-3)],HAT,INK,2)
            c.poly([(-22,-7),(-16,-12),(5,-9),(26,-11),(29,-4),(13,0),(-8,1),(-23,-1)],BAND,INK,1.3)
            c.line([(-10,-27),(3,-23),(16,-27)],HAT_D,1.8)
            c.line([(-37,3),(-20,6),(9,5),(29,3),(40,-4)],HAT_L,1.5)
            x=13-shift
        # Small brass buckle, not another big dice motif.
        c.poly([(x-5,-9),(x+5,-9),(x+5,-2),(x-5,-2)],BRASS,INK,1.)
        c.poly([(x-2.8,-7),(x+2.8,-7),(x+2.8,-4),(x-2.8,-4)],BAND,None)


def scarf(c,at,d,view,flutter):
    c.bind('scarf', at, degrees=d, parent='body')
    c.attach('scarf_tails', 'scarf', offset=(-22,-5), degrees=flutter)
    with c.part('scarf',key=('scarf',view)):
        if view=='front':
            c.poly([(-23,-8),(-14,-12),(14,-12),(24,-7),(22,3),(0,29),(-20,5)],RED,INK,2.)
            c.poly([(-21,-6),(-10,0),(16,0),(21,-6),(19,3),(0,9),(-18,1)],RED_D,None)
            c.line([(-17,4),(0,23),(16,4)],RED_L,1.4)
        else:
            c.poly([(-23,-10),(-12,-13),(16,-9),(21,-2),(14,9),(9,26),(-14,12),(-22,1)],RED,INK,2.)
            c.poly([(-21,-8),(-7,-4),(19,-5),(14,2),(-6,5),(-20,1)],RED_D,None)
            c.line([(-14,6),(8,20),(13,8)],RED_L,1.4)
        c.oval((-21,-5),6,5,RED_D,INK,1.25)
    with c.part('scarf_tails',key='scarf_tails'):
        curve(c,[(0,0),(-7,-9),(-15,-13),(-27,-9),(-21,-6),(-18,-2),(-17,1),(-9,4),(-3,4),(0,0)],RED,INK,1.4)
        curve(c,[(0,1),(-4,8),(-15,13),(-24,10),(-18,6),(-14,1),(-10,-1),(-6,-3),(-2,-2),(0,1)],RED_D,INK,1.4)
        c.line([(-4,0),(-14,-6),(-22,-7)],RED_L,1.)


def head(c,at,d,view,gape,blink,tongue):
    front=view=='front'; quarter=view=='quarter'
    c.bind('head', at, degrees=d, parent='body')
    c.attach('jaw', 'head', offset=(0, 8) if front else (-14, 7),
             degrees=None if front else gape)
    c.attach('hat', 'head', offset=(-4, -22 if front else -20))
    # Lower jaw behind skull; upper snout silhouette remains fixed while
    # the jaw opens around the same anatomical hinge.
    if front:
        with c.part('jaw',key=('jaw','front',round(gape,1))):
            c.oval((0,7+gape*.22),22,11+gape*.22,MOUTH,INK,2.)
            c.oval((0,10+gape*.4),21,7,BELLY,INK,1.7)
        with c.part('head',key=('head',view,blink)):
            curve(c,[(-29,-8),(-34,-23),(-20,-30),(0,-26),(20,-30),(34,-23),(29,-8),(27,0),(24,8),(14,12),(4,14),(-4,14),(-14,12),(-24,8),(-27,0),(-29,-8)],HIDE,INK,2.)
            c.poly([(-20,-18),(0,-24),(20,-18),(13,-10),(0,-6),(-13,-10)],PATCH,None)
            c.oval((0,8),21,7,BELLY,None)
            for s in (-1,1):
                x=s*16
                if blink: c.line([(x-7,-6),(x,-4),(x+7,-6)],INK,2.)
                else:
                    c.oval((x,-7),8.5,7,EYE,INK,1.3,angle=-s*18)
                    c.oval((x,-7),2.7,5.1,PUPIL,None)
                    c.disk((x-1.2,-9),1.2,CREAM,None)
                c.disk((s*6,7),1.4,INK,None)
            c.line([(-17,11),(0,13),(17,11)],INK,1.4)
    else:
        with c.part('jaw',key=('jaw','side')):
            curve(c,[(0,-4),(15,-4),(33,-4),(44,-1),(46,2),(40,7),(30,9),(18,11),(6,9),(-2,6),(-6,3),(-4,-3),(0,-4)],BELLY,INK,2.)
            c.poly([(0,-3),(43,0),(40,4),(19,6),(3,3)],MOUTH,None)
            c.line([(6,6),(20,8),(35,6)],CREAM,1.3)
        with c.part('head',key=('head',view,blink)):
            curve(c,[(-28,-1),(-34,-12),(-27,-24),(-12,-25),(0,-28),(10,-22),(15,-15),(25,-14),(36,-11),(37,-3),(38,3),(30,8),(20,9),(7,10),(-6,9),(-14,9),(-23,11),(-31,7),(-28,-1)],HIDE,INK,2.)
            curve(c,[(-26,-1),(-16,-3),(-8,-4),(2,-1),(13,3),(27,0),(35,-2),(35,4),(29,8),(20,9),(6,10),(-8,8),(-14,9),(-22,10),(-27,6),(-26,-1)],BELLY,None)
            c.poly([(-25,-14),(-16,-23),(-5,-24),(7,-17),(-3,-14),(-12,-15)],PATCH,None)
            c.line([(-23,-18),(-13,-23),(-5,-22)],LIGHT,1.6)
            if quarter and not blink:
                c.oval((20,-12),5.4,5.2,EYE,INK,1.2)
                c.oval((21,-12),1.7,3.5,PUPIL,None)
            if blink:
                c.line([(-7,-9),(1,-6),(10,-10)],INK,2.2)
            else:
                # The slanted upper lid and narrow vertical iris sell the
                # viper expression without obscuring the eye at sprite scale.
                c.poly([(-10,-14),(2,-15),(14,-10),(10,-3),(1,-1),(-7,-5)],EYE,INK,1.7)
                c.oval((5,-8),2.4,5.1,PUPIL,None,angle=-12)
                c.disk((4,-10),1.35,CREAM,None)
                c.line([(-12,-15),(1,-17),(15,-11)],DEEP,2.3)
            c.oval((30,-3),2.3,1.35,INK,None,angle=-20)
            c.line([(-14,9),(9,10),(27,8),(35,4)],INK,1.3)
        if gape>5:
            c.attach('fang', 'head', offset=(22,7))
            with c.part('fang',key='fang'):
                c.poly([(-2,-1),(4,-1),(3,8),(0,11)],CREAM,INK,.8)
        if tongue>0:
            c.attach('tongue', 'head', offset=(34,8))
            with c.part('tongue',key=('tongue',round(tongue,1))):
                L=9+13*tongue
                c.line([(0,0),(L*.65,1),(L,0)],TONGUE,2.5)
                c.line([(L*.68,1),(L+3,-4)],TONGUE,1.6)
                c.line([(L*.68,1),(L+4,4)],TONGUE,1.6)
    hat(c,view)


def render_pose(anim,i,n,view='side', *, scarf_phase=None, rattle_phase=None):
    """Draw a pose with optional scarf and dice phases in cycles."""
    t=phase(i,n,anim in LOOPS); w=math.tau*t
    walk=1. if anim=='walk' else 1.65 if anim=='run' else 0.
    wind=track(t,[(0,0),(.45,1),(1,1)]) if anim=='windup' else 0.
    lunge=0.
    if anim=='attack_side':
        wind=track(t,[(0,0),(.32,1),(.47,0),(1,0)])
        lunge=track(t,[(0,0),(.35,0),(.49,1),(.61,.9),(1,0)])
    notice=math.sin(math.pi*t) if anim=='notice' else 0.
    rattle=1. if anim=='rattle' else .75*wind
    if anim=='shoot': rattle=track(t,[(0,0),(.3,1),(.55,1),(1,0)])
    hurt=math.sin(math.pi*t) if anim=='hit' else 0.
    dead=track(t,[(0,0),(.8,1),(1,1)]) if anim=='death' else float(anim=='death_idle')
    x=178+3*math.sin(w)*(1-dead)+8*walk-26*wind+49*lunge-13*hurt
    y=104+2*math.cos(w)+9*walk-8*notice+9*wind+13*lunge+4*hurt
    x,y=mix((x,y),(214,194),dead)
    d=-5-14*wind+13*lunge+12*hurt+13*dead
    if view=='front': x=160.; d=0.
    elif view=='quarter': x=170.; d=-2.
    head_at=(x,y)
    c=PartScene(sys.modules[__name__],subpixel=True)
    # Tail tip is raised independently from the front of the coil. A wave
    # travels along the lower body while the rattle counter-rotates.
    tx=75+7*walk*math.sin(w-1.4)+4*math.sin(w)*rattle
    ty=137-5*math.sin(w)*rattle+37*dead
    if view=='front': tx=106.
    tip=(tx,ty)
    root=(113+5*walk*math.sin(w),199)
    p=path(tip,(tx-13,ty+18),(tx-17,183),(tx+8,193),
           (tx+18,207),(100,197),root)
    section(c,'tail',p,5.8,16.,belly=False,parent='coil_rear')
    tangent=unit(sub(tip,p[1])); da=math.degrees(math.atan2(tangent[1],tangent[0]))+90
    # Individual pivots on the rattle's axis; two one-pip faces.
    dice_angle = w if rattle_phase is None else math.tau * rattle_phase
    wiggle=12*math.sin(dice_angle*4)*rattle+4*math.sin(dice_angle)
    d1=add(tip,mul(tangent,9)); d2=add(d1,mul(rot(tangent,wiggle),19))
    c.bind('die_lower', d1, degrees=da+wiggle*.6, parent='rattle_cuff')
    c.bind('die_upper', d2, degrees=da-wiggle, parent='die_lower')
    with c.part('rattle_cuff',key='cuff',at=tip,degrees=da,parent='tail'):
        c.poly([(-6,-3),(6,-3),(7,5),(-7,5)],BRASS,INK,1.5)
        c.line([(-4,-1),(4,-1)],CREAM,1.)
    die(c,'die_lower',19)
    die(c,'die_upper',17)
    # Rear and foreground turns of the coil have distinct layering. Their
    # ground-level silhouettes overlap like a snake, not a pile of beads.
    drift=walk*math.sin(w)*6
    rear=path((112+drift,199),(83+drift,185),(118,177),(165,180),
              (207,181),(235-drift,192),(208,208))
    section(c,'coil_rear',rear,15,17.8,belly=True,caps=(True,False),parent='body')
    near=path((208,208),(179,224),(116+drift,223),(103+drift,207))
    root=(103+drift,207)
    neck_end=add(head_at,rot((-17,5),d))
    neck=path(root,(93+drift,191),(150+8*lunge,170),(143+14*lunge,145),
              (144+18*lunge,122+28*dead),(neck_end[0]-13,neck_end[1]+11),neck_end)
    if dead>.01:
        fallen=path(root,(94+drift,191),(178,189),(186,190),
                    (196,192),(neck_end[0]-8,neck_end[1]+3),neck_end)
        neck=[mix(a,b,dead) for a,b in zip(neck,fallen)]
    if view=='front':
        neck=path(root,(93+drift,191),(158,163),(160,145),(160,126),(160,118),(160,108))
    # Continuous visible skin across the foreground coil and raised neck.
    # A single deforming part avoids a seam at the bend.
    section(c,'body',near+neck[1:],17.8,13.2,belly=True,caps=(False,True))
    scarf_at=add(head_at,rot((-15,19),d)) if view!='front' else (160,126)
    scarf_angle = w if scarf_phase is None else math.tau * scarf_phase
    scarf(c,scarf_at,d,view,8*math.sin(scarf_angle)+10*walk)
    gape=3+25*lunge+10*wind+10*hurt
    if anim=='talk': gape=4+12*abs(math.sin(w*2))
    if anim=='shoot': gape=4+19*math.sin(math.pi*t)
    if dead: gape*=1-dead
    blink=(anim=='idle' and i==9) or hurt>.5 or dead>.5
    tongue=(.8 if anim=='idle' and i in (4,5) else 0.)
    head(c,head_at,d,view,gape,blink,tongue)
    return c.finish()


def render_frame(row,i,n):
    mirrored=row in MIRROR_OF
    base=MIRROR_OF.get(row,row)
    if base=='turnaround':
        # Left -> quarter -> front -> quarter -> right, like other turns.
        j=n-1-i if mirrored else i
        view='front' if j==2 else 'quarter' if j in (1,3) else 'side'
        im=render_pose('idle',0,12,view)
        return rigdoc.mirrored_canvas(im) if j<2 else im
    im=render_pose(base,i,n)
    return rigdoc.mirrored_canvas(im) if mirrored else im


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook

    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
        tween_rows=TWEENS)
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
