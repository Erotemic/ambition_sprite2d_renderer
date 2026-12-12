"""A toothless Age of Sail sailor, haunting his ship in search of a lemon.

The face and costume are ghost-specific artwork. The local part compositor,
curved cloth painter, IK, soft limb painter, and frame opacity are shared.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import (add, sub, rotate_point as rot, frame_phase as phase,
                             smooth_track as track, two_bone_ik_points)
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from ._sheet_ghost_cloth import shape, fold
from ._rat_parts import limb_segment

TARGET_NAME = 'scurvy_ghost'
FRAME_SIZE = (128, 128)
BODY_BOX = (42, 28, 74, 109)
ROWS = [
    (row, 30, 33) if row == 'attack_side' else (row, count, ms)
    for row, count, ms in K.ENEMY_ROWS
] + [('turnaround', 5, 100)]
TWEENS = ['idle', 'walk', 'windup', 'attack_side', 'death']
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Scurvy Ghost', 'Blob', 'Small', 'Light', 'Float',
    ['history', 'sail', 'ghost', 'floating'],
    'The ghost of a toothless sailor, in a striped jersey and knitted cap. '
    'He reaches out and bites with his gums, dreams of lemons, and departs '
    'smiling when a lemon at last falls into his hands.',
)
ACTOR_METADATA['tags'] = ['enemy', 'history']
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#274a49'
SKIN = '#c6e7d7'
LIGHT = '#e9f8e5'
SHADE = '#83b9ae'
FAR = '#79a9a7'
DEEP = '#527e80'
SHIRT = '#c9dcd5'
SHIRT_L = '#e5eee0'
SHIRT_D = '#93b5b6'
STRIPE = '#527b91'
STRIPE_D = '#446677'
CAP = '#527b8d'
CAP_L = '#82a6ad'
CAP_D = '#385b70'
SCARF = '#b77a78'
SCARF_D = '#845c65'
SOCKET = '#263e46'
EYE = '#b5ffc9'
GUM = '#c78591'
GUM_L = '#efb6ad'
MOUTH = '#493445'


def contour(c, points, fill, edge=INK, w=1.1):
    shape(c, points, fill, edge, w)


@dataclass(frozen=True)
class Pose:
    root: tuple[float, float]
    pitch: float = 0.
    nod: float = 0.
    tail: float = 0.
    jaw: float = 0.
    expression: str = 'sad'
    hands: str = 'hang'
    dream: float = 0.
    lemon: float | None = None
    opacity: float = .94


def pose(anim, i, n):
    t = phase(i, n, anim in K.LOOPS)
    w = math.tau*t
    x, y = 58., 72.
    pitch, nod, tail = -2., 2., 6*math.sin(w)
    jaw, expression, hands, dream, lemon, opacity = 3., 'sad', 'hang', 0., None, .94
    if anim == 'idle':
        y += 2*math.sin(w)
        nod += 3*math.sin(w+.6)
        jaw += 2*math.sin(w)**2
        dream = max(0., math.sin(math.pi*t))
    elif anim == 'walk':
        pitch = -12 + 2*math.sin(w)
        nod = 5 + 3*math.sin(w+.6)
        y += 2*math.sin(w)
        tail = -12 + 7*math.sin(w-.9)
        hands, jaw = 'reach', 9.
    elif anim == 'notice':
        k = math.sin(math.pi*t)
        y -= 3*k
        pitch, nod, jaw = 10*k, -9*k, 12*k
        expression, hands = 'surprise', 'up'
    elif anim == 'windup':
        pitch, nod, tail = 12., -12., 12+3*math.sin(w)
        x -= 3
        jaw = 35+3*math.sin(w)
        expression, hands = 'glare', 'up'
    elif anim == 'attack_side':
        draw_back = track(t, [(0,0),(.24,1),(.32,1),(.40,0),(1,0)])
        bite = track(t, [(0,0),(.32,0),(.40,1),(.50,1),(.73,.2),(1,0)])
        pitch = -2 + 14*draw_back + 52*bite
        nod = 2 - 14*draw_back - 30*bite
        x += 5*bite - 3*draw_back
        y += 7*bite
        tail = 12*draw_back - 20*bite
        jaw = track(t, [(0,3),(.24,37),(.37,37),(.46,1),(.68,2),(1,3)])
        expression = 'glare' if draw_back + bite > .15 else 'sad'
        hands = 'up' if draw_back > bite else 'grab' if bite > .15 else 'hang'
    elif anim == 'hit':
        k = math.sin(math.pi*t)
        x -= 5*k
        pitch, nod, tail = 17*k, -11*k, 16*k
        jaw, expression, hands = 17*k, 'hurt', 'flail'
        opacity -= .13*k
    elif anim == 'death':
        lemon = min(1., t/.3)
        y -= 13*track(t, [(0,0),(.38,0),(1,1)])
        pitch, nod = -3., 7.
        tail = 4*math.sin(w)
        expression = 'happy' if lemon >= 1 else 'surprise'
        hands = 'hold'
        jaw = 0. if lemon >= 1 else 8.
        opacity *= 1-track(t,[(0,0),(.48,0),(1,1)])
    return Pose((x,y), pitch, nod, tail, jaw, expression, hands, dream, lemon, opacity)


def tail(c, at, pitch, sway, view):
    # The wide root overlaps the shirt. A continuous curved taper, not a
    # stack of hard segments, preserves the silhouette while it sways.
    q = round(sway/3)*3
    d = q*.60
    if view == 'front':
        d *= .65
    pts = [(-12,-4),(11,-4),(13,7),(9,17),(2+d*.35,24),
           (-7+d*.7,30),(-18+d,30),(-23+d,23),(-20+d,20),
           (-18+d,25),(-11+d*.8,24),(-7+d*.4,18),(-11,10)]
    with c.part('tail', at=at, degrees=pitch, parent='torso', key=('tail',view,q)):
        contour(c, pts, SKIN)
        contour(c, [(5,-2),(10,5),(8,15),(1+d*.35,23),(-7+d*.7,29),
                    (-16+d,29),(-10+d*.8,24),(-3+d*.3,15),(0,6)], SHADE, None)
        fold(c, [(-8,3),(-7,10),(-3+d*.25,16),(-9+d*.7,24),(-15+d,26)], LIGHT, 1.5)
        # Short separated wisps at the fading tip, rather than glowing noise.
        c.oval((-24+d,29),1.7,.8, (161,208,195,145), None, angle=-20)


def shirt(c, at, pitch, view):
    front = view == 'front'
    w = 15 if front else 13 if view == 'quarter' else 12
    with c.part('torso', at=at, degrees=pitch, key=('torso',view)):
        contour(c,[(-w,-22),(-6,-26),(5,-25),(w,-20),(w+1,-11),
                   (w-2,0),(w-2,10),(6,13),(1,10),(-5,13),(-w,10),(-w-1,-4)], SHIRT)
        contour(c,[(-w+1,-19),(-5,-23),(1,-21),(-3,-13),(-4,-2),
                   (-6,10),(-w+2,9),(-w+1,-5)],SHIRT_L,None)
        contour(c,[(w-4,-19),(w,-14),(w-2,-1),(w-3,10),(6,11),(5,2),(8,-12)],SHIRT_D,None)
        for j, (y, a) in enumerate([(-17,.91),(-10,.98),(-3,.92),(4,.84)]):
            L, R = -w*a+1,w*a-1
            # Bands wrap around the rounded jersey and stay within the hem.
            contour(c,[(L,y),(L*.43,y+1.2),(R*.42,y+1.5),(R,y),
                       (R-.25,y+2.7),(R*.36,y+4),(L*.43,y+3.7),(L,y+2.6)],STRIPE,None)
        fold(c,[(-w+2,-9),(-w+3,-1),(-w+2,6)],STRIPE_D,.8)
        fold(c,[(w-5,-7),(w-5,0),(w-4,6)],SHIRT_D,.9)
        # Neck opening and tied kerchief, aged muted red rather than a pirate hat.
        contour(c,[(-8,-24),(-3,-27),(6,-26),(8,-22),(2,-18),(-3,-19)],DEEP,None)
        contour(c,[(-7,-23),(-2,-20),(4,-19),(7,-23),(8,-20),(3,-16),(-3,-17)],SCARF,INK,.8)
        contour(c,[(1,-17),(6,-16),(9,-10),(5,-12),(2,-9),(0,-14)],SCARF_D,INK,.65)
        c.oval((2,-17),3,2.2,SCARF,INK,.7)


def cap(c, at, angle, view):
    front = view == 'front'
    with c.part('cap', at=at, degrees=angle, parent='head', key=('cap',view)):
        if front:
            pts=[(-12,-3),(-11,-10),(-7,-15),(0,-17),(7,-15),(12,-10),(12,-3),(0,-1)]
        else:
            pts=[(-13,-2),(-15,-8),(-13,-13),(-7,-17),(0,-18),(8,-15),(12,-9),(12,-3),(0,-1)]
        contour(c,pts,CAP)
        contour(c,[(-11,-8),(-9,-13),(-3,-15),(4,-15),(8,-12),(-1,-12),(-6,-9)],CAP_L,None)
        for x in (-10,-6,-2,2,6,10):
            top = -13+abs(x)*.43
            fold(c,[(x,-6),(x*.8,top+2),(x*.68,top)],CAP_D,.8)
        contour(c,[(-13,-5),(-4,-4),(5,-5),(12,-6),(13,-2),(6,1),(-4,1),(-13,-1)],CAP_D)
        fold(c,[(-11,-3),(-3,-2),(5,-3),(11,-4)],CAP_L,.85)


def face(c, at, angle, view, expression, jaw):
    front = view == 'front'
    quarter = view == 'quarter'
    # Jaw hinge, expression and upper mouth are in head coordinates. The
    # dark cavity bridges the hinge; the moving gum rim has no tooth shapes.
    jaw = round(jaw/2)*2
    hinge = (0,7) if front else (-5,4)
    tip = (0,16) if front else (11,10)
    with c.part('mouth', at=at, degrees=angle, parent='head', key=('mouth',view,jaw)):
        if jaw > 0:
            low = add(hinge,rot(sub(tip,hinge),jaw if not front else 0))
            if front:
                low = (0,16+jaw*.24)
                contour(c,[(-7,7),(0,6),(7,7),(8,low[1]-2),(0,low[1]+1),(-8,low[1]-2)],MOUTH,INK,.8)
            else:
                contour(c,[(-5,4),(6,6),(13,9),low,(low[0]-5,low[1]+3),(-5,10)],MOUTH,INK,.8)
    lower_angle = angle + (0 if front else jaw)
    lower_at = add(at,rot(add(hinge,(0,jaw*.23 if front else 0)),angle))
    with c.part('jaw', at=lower_at, degrees=lower_angle, parent='head', key=('jaw',view,expression)):
        if front:
            contour(c,[(-9,0),(-8,7),(-5,11),(0,12),(5,11),(8,7),(9,0),(0,4)],SKIN)
            contour(c,[(-7,1),(0,2),(7,1),(5,4),(0,5),(-5,4)],GUM,None)
            fold(c,[(-5,7),(0,8),(5,7)],SHADE,.8)
        else:
            contour(c,[(-3,-1),(3,2),(12,3),(17,4),(16,8),(12,11),(5,10),(0,6)],SKIN)
            contour(c,[(3,2),(10,2),(16,3),(16,5),(10,6),(4,4)],GUM,INK,.65)
            fold(c,[(7,4),(12,4.5),(15,4)],GUM_L,.8)
            fold(c,[(2,6),(7,8),(13,8)],SHADE,.85)
    with c.part('head', at=at, degrees=angle, parent='torso', key=('head',view,expression)):
        if front:
            contour(c,[(-12,-5),(-9,-11),(0,-13),(9,-11),(12,-5),(11,5),
                       (7,10),(3,7),(-3,7),(-7,10),(-11,5)],SKIN)
            for s in (-1,1):
                c.oval((s*12,2),3.1,5,SKIN,INK,.85,angle=s*10)
                fold(c,[(s*12,-.5),(s*11,2),(s*12,4)],SHADE,.85)
                contour(c,[(s*10,2),(s*6,4),(s*7,8),(s*11,6)],SHADE,None)
            contour(c,[(-2,-3),(2,-3),(4,4),(2,6),(-2,6),(-4,4)],LIGHT,INK,.8)
            eyes=[(-6,-2,3.4,3.8),(6,-2,3.4,3.8)]
            contour(c,[(-7,7),(0,6),(7,7),(6,9),(0,8),(-6,9)],GUM,INK,.65)
        else:
            # A long nose, receding cheek and low brow make a recognizable
            # human profile rather than an emoji face on a floating oval.
            contour(c,[(-13,-4),(-10,-11),(-1,-13),(8,-11),(11,-7),
                       (12,-3),(17,0),(16,3),(12,4),(14,7),(10,9),
                       (5,7),(0,7),(-3,10),(-10,9),(-13,3)],SKIN)
            c.oval((-12,1),3.8,5.3,SKIN,INK,.9,angle=-12)
            fold(c,[(-13,-1),(-11,0),(-12,3)],SHADE,.85)
            contour(c,[(-11,4),(-7,3),(-4,6),(-3,9),(-9,8)],SHADE,None)
            contour(c,[(-7,-9),(1,-11),(6,-9),(1,-7),(-5,-6)],LIGHT,None)
            fold(c,[(10,-6),(11,-2),(16,0),(15,2),(11,2)],DEEP,.8)
            c.oval((13.5,2.4),1.2,.65,DEEP,None)
            eyes=[(-1,-3,3.8,4.1),(9,-3.5,2.4,3.0)] if quarter else [(3,-3,4.0,4.1)]
            contour(c,[(3,6),(8,5.7),(13,5),(14,7),(11,8),(7,7),(4,8)],GUM,INK,.65)
            fold(c,[(5,7),(9,6.9),(12,6.5)],GUM_L,.8)
        for x,y,rx,ry in eyes:
            if expression in ('hurt','happy'):
                k = -1 if expression=='happy' else 1
                fold(c,[(x-rx,y),(x,y+k*1.8),(x+rx,y)],INK,1.25)
            else:
                height = ry*(1.14 if expression=='surprise' else .8 if expression=='glare' else 1.)
                c.oval((x,y),rx+1,height+1,SHADE,None)
                c.oval((x,y),rx,height,SOCKET,None)
                c.disk((x+.7 if not front else x,y+.2),max(.75,rx*.42),EYE,None)
                c.disk((x+.7 if not front else x,y+.1),.6,LIGHT,None)
                if expression=='glare':
                    fold(c,[(x-rx,y-height-1),(x+rx,y-height+1)],INK,1.5)
                else:
                    fold(c,[(x-rx,y-height-.2),(x,y-height-1),(x+rx,y-height+.3)],DEEP,.9)
        # The mouth corners are drawn into the cheek; no isolated face discs.
        if not front:
            fold(c,[(-4,2),(-5,5),(-2,7)],DEEP,.8)
            fold(c,[(-7,-3),(-7,0),(-6,2)],SHADE,.8)
    cap(c,add(at,rot((0,-7),angle)),angle,view)


def arm(c, label, shoulder, goal, near, gesture, view):
    upper, lower, hand = (label+'_upper',label+'_lower',label+'_hand')
    elbow,wrist = two_bone_ik_points(shoulder,goal,12.,12.,bend=1 if near else -1,
                                    extension_margin=.25,fold_margin=2.)
    dx,dy = sub(wrist,elbow)
    angle = math.degrees(math.atan2(-dx,dy))
    col,hi = (SKIN,LIGHT) if near else (FAR,SKIN)
    # Distal contour first, sleeve overlaps elbow. Fixed length in each arm.
    limb_segment(c,lower,elbow,wrist,3.1,2.2,col,hi,INK,parent=upper)
    dx,dy = sub(elbow,shoulder)
    sleeve_angle = math.degrees(math.atan2(-dx,dy))
    with c.part(upper,at=shoulder,degrees=sleeve_angle,parent='torso',key=('sleeve',near)):
        contour(c,[(-4,-2),(-5,3),(-4,10),(-3.5,13),(3.5,13),(4,9),(5,3),(3,-2)],SHIRT if near else SHIRT_D)
        contour(c,[(-4.5,2),(4.5,2.5),(4.1,5.2),(-4.6,5)],STRIPE,None)
        contour(c,[(-3.9,9),(3.8,9),(3.6,12.8),(-3.5,12.8)],STRIPE_D,INK,.7)
        fold(c,[(-2.5,0),(-3,4),(-2.6,8)],SHIRT_L,.8)
    with c.part(hand,at=wrist,degrees=angle,parent=lower,key=('hand',near,gesture)):
        if gesture in ('reach','grab','up','flail'):
            # Splayed soft fingers; one connected silhouette, no hard joints.
            pts=[(-2,-2),(-4,1),(-5,4),(-4,5),(-2,3),(-3,7),(-2,8),(0,4),
                 (0,8),(1.3,8),(2,4),(3,7),(4.4,6),(4.4,2),(2,-2)]
        else:
            pts=[(-2,-2),(-4,2),(-4.5,5),(-2,6),(1,6.6),(3.5,5),(4,2),(2,-2)]
        contour(c,pts,col)
        fold(c,[(-2,0),(-2,2),(0,3)],hi,.8)
        if gesture in ('hang','hold'):
            fold(c,[(1,2),(2,4),(1,5)],DEEP,.7)
    return wrist


def lemon(c,name,at,angle,parent=None):
    c.bind(name,at,degrees=angle,parent=parent)
    with c.part(name,key=('lemon',name)):
        contour(c,[(-5,0),(-4,-3),(0,-4),(4,-2),(6,0),(4,2),(1,4),(-3,3)],'#edbd45','#8c672e',.75)
        contour(c,[(-3,-1),(-1,-3),(2,-2),(0,-1)],'#fff1a1',None)
        contour(c,[(-4,-2),(-6,-5),(-2,-5),(0,-3)],'#75a16b','#45694b',.65)


def _render_frame(anim,i,n):
    view = ('front' if i==2 else 'quarter' if i in (1,3) else 'side') if anim=='turnaround' else 'quarter'
    p = pose('idle' if anim=='turnaround' else anim,0 if anim=='turnaround' else i,6 if anim=='turnaround' else n)
    c = PartScene(sys.modules[__name__],subpixel=True)
    def B(q):return add(p.root,rot(q,p.pitch))
    tail(c,B((0,7)),p.pitch,p.tail,view)
    front = view=='front'
    near_sh = (-10,-18) if front else (-8,-18)
    far_sh = (10,-18) if front else (9,-18)
    hands = {
        'hang': ((-11,4),(17,1)), 'reach': ((10,-2),(29,-10)),
        'up': ((-14,-36),(24,-34)), 'grab': ((12,-13),(31,-16)),
        'flail': ((-23,-25),(24,-29)), 'hold': ((4,-1),(10,-5)),
    }[p.hands]
    far_goal,near_goal = hands[1],hands[0] if front else hands[1]
    if not front:
        far_goal = (hands[1][0]-4,hands[1][1]-5)
        near_goal = hands[0] if p.hands in ('hang','up','flail','hold') else hands[1]
    far = arm(c,'far_arm',B(far_sh),B(far_goal),False,p.hands,view)
    shirt(c,p.root,p.pitch,view)
    head_at = B((0 if front else 2,-34))
    face(c,head_at,p.pitch+p.nod,view,p.expression,p.jaw)
    near = arm(c,'near_arm',B(near_sh),B(near_goal),True,p.hands,view)
    if p.lemon is not None:
        # It arrives between the two hands; after capture it follows the hand.
        lx,ly = ((near[0]+far[0])/2,(near[1]+far[1])/2-3)
        lemon(c,'held_lemon',(lx,ly-32*(1-p.lemon)**2),-20+80*(1-p.lemon), 'near_arm_hand' if p.lemon>=1 else None)
    if p.dream>.28:
        # Preserve the original lemon thought, but keep it outside the body box.
        bx,by=26.,22.
        c_r=8.5
        with c.part('dream',at=(bx,by),key='dream'):
            c.oval((0,0),c_r,7.3,'#e5f3e3',DEEP,.9)
            c.disk((8,9),2.1,'#e5f3e3',DEEP,.65)
            c.disk((12,13),1.2,'#e5f3e3',DEEP,.65)
        lemon(c,'dream_lemon',(bx,by),-20,'dream')
    if anim == 'notice' and i in (1,2):
        with c.part('notice',at=add(head_at,(26,-17)),key='notice'):
            contour(c,[(-1.5,-5),(1.5,-5),(1,1),(-1,1)],'#d99b76',INK,.65)
            c.disk((0,4),1.15,'#d99b76',INK,.55)
    im = c.finish()
    if anim=='turnaround' and i<2:
        im = reflect(sys.modules[__name__],im)
    return rigdoc.faded_canvas(im,p.opacity)


def render(out_dir, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        sits_on_ground=False,parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
