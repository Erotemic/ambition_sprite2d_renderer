"""Kiore: a tiny, round-eared Pacific rat using the shared rat part rig.

Keep the original 96x64 authoring scale, body anchor and enemy clip clock.
The large dungeon rats have deliberately different (hunched, aggressive)
cranial proportions; this species owns its own small, gentle landmarks.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.rig import add, sub, mul, unit, perp, rotate_point as rot, lerp_tuple as mix
from ...authoring.rig import frame_phase, smooth_track as track
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from . import _history_americas_kit as A
from ._rat_parts import PartScene, limb_segment, reflect

TARGET_NAME = 'pacific_rat'
FRAME_SIZE = (96, 64)
GROUND = 59.
# Preserve the original published body metrics, including its tail.
BODY_BOX = (8, 30, 82, 60)
ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 100)]
TWEENS = ['idle', 'walk', 'windup']
WALK = Gait(9., .55, 4., swing='cosine')
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Pacific Rat', 'rapa_nui', 'Quadruped', 'Small', 'Light', 'Walk',
    ['rat', 'rodent', 'bite', 'fast'],
    'The Pacific rat (the kiore) of the History dimension\'s Rapa Nui: small, brown and quick, with big ears and a long tail. It crouches low, then darts in and bites.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#44312b'
FUR = '#98714f'
LIGHT = '#bc936b'
SHADE = '#805b43'
FAR = '#78543e'
FAR_LIGHT = '#9b7558'
BELLY = '#dfc9a6'
PINK = '#d99c99'
PINK_LIGHT = '#f1bbb0'
PINK_DARK = '#b47b78'
EYE = '#211b1a'
TOOTH = '#f6e4bd'


def shape(c, points, color, edge=None, width=.85):
    c.spline_polygon(points, color, edge, width, steps=7)


def line(c, points, color, width=.65):
    c.spline_line(points, color, width, steps=6)


@dataclass
class Pose:
    origin: tuple[float, float] = (48., 45.5)
    pitch: float = 0.
    head_angle: float = 0.
    ear: float = 0.
    sniff: float = 0.
    lash: float = 0.
    crouch: float = 0.
    rear: float = 0.
    mouth: float = 0.
    eye: str = 'open'
    step: float | None = None
    roll: float = 0.
    fade: float = 1.


def pose(anim, i, n):
    t = frame_phase(i, n, anim in K.LOOPS)
    w = math.tau*t
    p = Pose()
    dx = dy = 0.
    if anim == 'idle':
        p.sniff = math.sin(3*w)
        p.head_angle = 2.5*math.sin(3*w)
        p.ear = 3*math.sin(w)
        p.lash = .35*math.sin(w)
        dy = .45*math.sin(w)
    elif anim == 'walk':
        p.step = t
        p.pitch = 3.2*math.sin(w)
        p.head_angle = -p.pitch*.65
        p.ear = -3 + 3*math.sin(w-.4)
        p.lash = .65*math.sin(w-.7)
        dy = -1.8*math.sin(w)**2
    elif anim == 'notice':
        p.rear = track(t, [(0,0),(.45,1),(1,.8)])
        p.pitch = -37*p.rear
        p.head_angle = 13*p.rear
        p.ear = -9*p.rear
        p.eye = 'wide'
        p.sniff = .6*math.sin(4*w)
        dx = -3*p.rear
        dy = -3*p.rear
    elif anim == 'windup':
        p.crouch = 1.
        p.pitch = 5.
        p.ear = -11.
        p.eye = 'narrow'
        p.lash = math.sin(2*w)
        dx, dy = -1., 2.5
    elif anim == 'attack_side':
        # The old enemy contract has six samples: dart, bite, recover.
        dx = track(t, [(0,-1),(.4,6.5),(.6,6.5),(1,0)])
        dy = track(t, [(0,2),(.4,-2.8),(.65,0),(1,0)])
        p.pitch = track(t, [(0,4),(.4,-5),(.65,6),(1,0)])
        p.crouch = track(t, [(0,1),(.35,0),(.7,.35),(1,0)])
        p.mouth = track(t, [(0,0),(.2,1),(.6,1),(.8,0),(1,0)])
        p.step = t*2
        p.eye = 'narrow'
        p.ear = -8*(1-t)
        p.lash = .7*math.sin(w)
    elif anim == 'hit':
        k = math.sin(math.pi*(i+1)/(n+1))
        dx, dy = -5*k, -2*k
        p.pitch, p.head_angle = -12*k, 5*k
        p.eye, p.ear, p.mouth = 'shut', -15*k, .4*k
    elif anim == 'death':
        p.roll = min(1.,t*1.5)**.55
        p.pitch = 180*p.roll
        p.eye = 'dead'
        p.ear = -9*p.roll
        p.fade = max(0.,1-max(0.,t-.7)/.3)
        dx, dy = -3*p.roll, -3*math.sin(math.pi*p.roll)
    else:
        raise ValueError(anim)
    p.origin = add(p.origin, (dx,dy))
    return p


def tail(c, at, angle, lash, view, roll=0.):
    """Tapered, ringed tail using the same contour construction as the rat kit.

    Curvature is quantized independently of the body transform, so held
    poses and repeated gait cycles reuse the same local tail textures.
    """
    q = round(lash*3)/3
    length = 24 if view == 'side' else 22 if view == 'quarter' else 19
    # Curl the tail during the roll so it does not prop up the corpse.
    if roll:
        length = max(8, round(length*(1-.52*math.sin(math.pi*roll)-.22*roll)))
    with c.part('tail', at=at, degrees=angle, key=('tail',view,q,length), parent='torso'):
        path = catmull_rom_path([(0,0),(-length*.29,2.1),(-length*.57,3.2),
            (-length*.80,2.1),(-length,-3.2-3*q)], closed=False, steps=8)
        left, right = [], []
        for j, xy in enumerate(path):
            u = j/(len(path)-1)
            normal = perp(unit(sub(path[min(j+1,len(path)-1)],path[max(j-1,0)])))
            r = 1.5*(1-u)**.72+.36
            left.append(add(xy,mul(normal,r)))
            right.append(add(xy,mul(normal,-r)))
        c.poly(left+right[::-1], PINK, INK, .66)
        c.line([mix(a,b,.28) for a,b in zip(left,right)], PINK_LIGHT,.48)
        for j in range(3,len(path)-2,4):
            c.line([mix(left[j],right[j],.13),mix(left[j],right[j],.88)],PINK_DARK,.48)


def draw_scene(p, view):
    c = PartScene(sys.modules[__name__],subpixel=True)
    f, q = view == 'front', view == 'quarter'
    origin = p.origin
    if f or q:
        origin = (44.5 if f else 43.5,45.5)
    pitch = p.pitch if view == 'side' else 0.
    def B(x,y):
        return add(origin,rot((x,y),pitch))

    tail_angle = pitch if p.roll else pitch*(.10 if p.rear else .45)
    tail(c,B(-16 if not f else -7,3 if not f else 6),tail_angle,p.lash,view,p.roll)
    # All four chains have separate paw targets. As in the large rat rig,
    # distal parts paint first and the upper limb overlaps the torso.
    def leg(near, fore, hip, rest, phase_offset):
        name = ('near' if near else 'far')+('_fore' if fore else '_hind')
        col, hi = (FUR,LIGHT) if near else (FAR,FAR_LIGHT)
        skin = PINK if near else PINK_DARK
        top = B(*hip)
        gx,gy = rest
        if p.step is not None:
            sx, lift = WALK.foot_offset(p.step,phase_offset)
            gx += sx
            gy -= lift
        if p.rear and fore:
            foot = B(11.5 if near else 9.,6.-2*p.rear)
        elif p.roll:
            foot = B(hip[0]+(3. if fore else -3.),10.5)
        else:
            foot = (gx,gy)
        # Broad folded haunch, narrow shoulder and a distinctly bent elbow.
        # These are the giant rat family's reach-style landmarks at kiore scale.
        knee = add(mix(top,foot,.46),((-1.6 if fore else 2.9),-1.1 if fore else -2.))
        if p.roll:
            knee = B(hip[0]+(2. if fore else -2.),7.)
        ankle = add(mix(knee,foot,.79),(-.6 if not f else 0.,-.4))
        a = (2.05,1.35,.78) if fore else (3.1,1.95,.95)
        if not near: a = tuple(x*.83 for x in a)
        with c.part(name+'_paw',at=foot,degrees=pitch if p.roll else 0.,key=('paw',view,near,fore),parent=name+'_wrist'):
            if f:
                shape(c,[(-1.5,-1.4),(1.4,-1.4),(2.5,.4),(1.7,1.7),(-1.8,1.7),(-2.5,.5)],skin,INK,.65)
                for x in (-.8,.8):c.line([(x,.4),(x,1.45)],PINK_DARK,.45)
            else:
                shape(c,[(-2,-1),(-.8,-2),(1.4,-1.6),(3.3,-.5),(4,.7),(2.6,1.35),(-1.8,1.25)],skin,INK,.65)
                c.line([(1.8,-.45),(2.8,.5)],PINK_DARK,.48)
                c.line([(.5,-.65),(1.3,.45)],PINK_DARK,.48)
        limb_segment(c,name+'_wrist',ankle,foot,a[2],.72,skin,PINK_LIGHT,INK,parent=name+'_lower')
        limb_segment(c,name+'_lower',knee,ankle,a[1],a[2],col,hi,INK,parent=name+'_upper')
        limb_segment(c,name+'_upper',top,knee,a[0],a[1],col,hi,INK,parent='torso')

    if f:
        legs = [(False,False,(-8,4),(34,54),.5),(False,True,(-5,5),(39,56),0),
                (True,False,(8,4),(55,54),0),(True,True,(5,5),(50,57),.5)]
    elif q:
        legs = [(False,False,(-10,3),(30,54),.5),(False,True,(10,2),(60,54),0),
                (True,False,(-8,4),(34,57),0),(True,True,(5,5),(50,57),.5)]
    else:
        legs = [(False,False,(-11,3),(35,54.5),.5),(False,True,(10,3),(62,54.5),0),
                (True,False,(-10,4),(38,57.5),0),(True,True,(9,4),(58,57.5),.5)]
    # For a head-on stance draw both hind limbs behind the body.
    if f:
        rear_legs = [a for a in legs if not a[1]]
        front_legs = [a for a in legs if a[1]]
    else:
        rear_legs, front_legs = legs[:2],legs[2:]
    for args in rear_legs:leg(*args)

    squash = round(p.crouch*3)/3
    sy = 1-.21*squash
    with c.part('torso',at=origin,degrees=pitch,key=('torso',view,squash)):
        def S(points,col,edge=None,w=.85):shape(c,[(x,y*sy) for x,y in points],col,edge,w)
        if f:
            outline = [(-9,7),(-12,0),(-10,-6),(-6,-10),(0,-11),(6,-10),(10,-6),(12,0),(9,7),(0,10)]
            bright = [(-9,-2),(-7,-7),(0,-9),(7,-7),(9,-2),(0,-4)]
            underside = [(-8,3),(-5,1),(5,1),(8,3),(6,7),(0,9),(-6,7)]
        else:
            h = 15. if q else 17.5
            outline = [(-h,5),(-h-.3,-1),(-h+4,-6.8),(-h+10,-8.8),(0,-8.6),(8,-6.5),(12,-2),(13,4),(7,7.9),(-5,9.2),(-h+4,8.2)]
            bright = [(-h+2,-1),(-h+5,-5.5),(-h+11,-7.5),(1,-7),(7,-5),(3,-3),(-7,-3.4),(-h+5,.1)]
            underside = [(-h+2,4),(-h+6,6),(-4,6),(6,5),(11,2.8),(10,6),(3,8),(-7,8.6),(-h+4,7.7)]
        S(outline,FUR,INK,.95)
        S(bright,LIGHT)
        S(underside,BELLY)
        if not f:
            line(c,[(-12,1.1*sy),(-8,2.4*sy),(-7,4.8*sy)],SHADE,.65)
            # Just a few directional fur strokes, not dense texture noise.
            for x,y in [(-11,-3),(-6,-4.4),(2,-3.8),(-13,2.3)]:
                c.line([(x,y*sy),(x+2,(y+.8)*sy)],LIGHT,.48)
    for args in front_legs:leg(*args)

    # Same overlap convention as the rat family: far ear, skull, near ear,
    # then face detail. Head and ears have their own articulated pivots.
    head = B(16.5 if not (f or q) else 0. if f else 9.5,-2.8 if not f else -5.2)
    ha = pitch + p.head_angle
    def H(x,y):return add(head,rot((x,y),ha))
    def ear(name, root, radius, angle, near):
        with c.part(name,at=H(*root),degrees=ha+angle,key=('ear',view,near,radius),parent='skull'):
            rx,ry=radius
            c.oval((0,-ry*.38),rx,ry,FUR if near else FAR,INK,.85,angle=-10 if near else 12)
            c.oval((.4,-ry*.42),rx*.72,ry*.73,PINK if near else PINK_DARK,None,angle=-10 if near else 12)
            shape(c,[(-rx*.48,0),(-rx*.43,-ry*.44),(-rx*.15,-ry*.74),(-rx*.23,-ry*.12),(.3,ry*.18)],PINK_DARK)
            line(c,[(-rx*.30,-ry*.9),(.2,-ry*1.02),(rx*.37,-ry*.75)],PINK_LIGHT,.52)
    if f:
        far_root,near_root=(5.7,-4.8),(-5.7,-4.8)
        radii=(4.5,5.0),(4.5,5.0)
    elif q:
        far_root,near_root=(3.9,-5.4),(-5.8,-6.0)
        radii=(3.5,4.0),(4.7,5.1)
    else:
        far_root,near_root=(-2.0,-6.0),(-5.0,-6.4)
        radii=(3.45,4.2),(4.6,5.1)
    ear('far_ear',far_root,radii[0],-p.ear*.55,False)
    with c.part('skull',at=head,degrees=ha,key=('skull',view),parent='torso'):
        if f:
            shape(c,[(-7,-4),(-5,-7),(0,-8),(5,-7),(7,-4),(8,0),(5.3,5),(0,8),(-5.3,5),(-8,0)],FUR,INK,.9)
            shape(c,[(-5,-4),(0,-6),(5,-4),(2,-2),(-2,-2)],LIGHT)
        else:
            L=10.5 if not q else 8.4
            # The back of the skull overlaps the shoulder in the same coat
            # colour, without an outline that would cut across the neck.
            skull=[(-8,-3.8),(-5.7,-6),(0,-6.5),(3.7,-4.9),(L-2,0),(L,1.7),(L-1.1,3.5),(3.7,5.8),(-2.6,6.8),(-7,4)]
            shape(c,skull,FUR)
            line(c,skull[1:9],INK,.85)
            shape(c,[(-6,-3),(-3,-5),(1.6,-4.8),(5,-2.8),(3,-2.2),(-2,-3)],LIGHT)
    ear('near_ear',near_root,radii[1],p.ear,True)
    # A small hinged jaw: the skin, whisker pad and nose stay with the skull.
    jaw_pivot=(0,4) if f else (0.6,3.)
    mouth = round(p.mouth*4)/4
    with c.part('jaw',at=H(*jaw_pivot),degrees=ha+(25*mouth if not f else 0),key=('jaw',view,mouth),parent='skull'):
        if f:
            if mouth:shape(c,[(-3,-.7),(3,-.7),(3,2.8+mouth),(0,4+mouth),(-3,2.8+mouth)],BELLY,INK,.7)
        else:
            L=8.7 if not q else 6.7
            jaw=[(-2,-.5),(3,-.7),(L,0),(L-1.2,2.3),(2,3),(-2,1.5)]
            shape(c,jaw,BELLY)
            line(c,jaw[2:5],INK,.65)
            if mouth:
                shape(c,[(2,-.3),(L,.1),(L-1.3,1.5),(2,1.5)],'#694043')
                c.poly([(L-2,-.2),(L-.7,-.3),(L-1.2,1.7),(L-2,1.7)],TOOTH,None)
    sniff = round(p.sniff*2)/2
    with c.part('face',at=head,degrees=ha,key=('face',view,p.eye,sniff,mouth),parent='skull'):
        if f:
            for s in (-1,1):
                shape(c,[(s*.1,2),(s*2.8,1.3),(s*5,3.2),(s*4,5.7),(s*1.8,7),(0,6)],BELLY)
            nose=(0,4.0+.35*sniff)
            eyes=[(-4.2,-.7),(4.2,-.7)]
            roots=[(-2.4,4.5,-1),(2.4,4.5,1)]
            c.line([(-1.4,6.3),(0,6.7),(1.4,6.3)],SHADE,.55)
        else:
            L=10.5 if not q else 8.4
            shape(c,[(-4.5,3.2),(1.8,2.3),(L-1.2,.9),(L-.2,2.1),(L-1.3,3.8),(2.8,5.8),(-3.5,5.7)],BELLY)
            nose=(L+.1,1.55+.35*sniff)
            eyes=[(1.9,-1.7)] if not q else [(0.5,-1.9),(5.2,-2.1)]
            roots=[(L-2,2.6,1)] if not q else [(L-2,2.7,1),(L-3,2.8,-1)]
            c.line([(L-6,4.3),(L-3,4.1),(L-1,3.5)],SHADE,.58)
        for j,(x,y) in enumerate(eyes):
            r=(1.65 if p.eye=='wide' else 1.43)*(.73 if q and j==1 else 1.)
            if p.eye in ('shut','dead'):
                c.line([(x-r,y-.1),(x,y+.45),(x+r,y-.1)],EYE,.72)
                if p.eye=='dead':c.line([(x-.8,y+.8),(x+.8,y-.8)],EYE,.55)
            else:
                c.oval((x,y),r+.35,r*.94+.25,SHADE,None)
                c.oval((x,y),r,r*(.62 if p.eye=='narrow' else .95),EYE,None)
                c.disk((x+.45,y-.43),.42,'#fff5e2',None)
        c.oval(nose,1.35 if f else 1.55,1.12,PINK,INK,.58)
        c.oval((nose[0]-.25,nose[1]-.3),.63,.35,PINK_LIGHT,None)
        for x,y,s in roots:
            for j in range(3):
                dy=(j-1)*2.1+.6*sniff
                c.line([(x,y),(x+s*3.4,y+dy*.45),(x+s*6.2,y+dy)],'#ad917b',.48)
    return c


def _render_frame(anim,i,n):
    if anim == 'turnaround':
        view = 'front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=draw_scene(pose('idle',0,6),view).finish(ground_lock=True)
        return reflect(sys.modules[__name__],im) if i<2 else im
    p = pose(anim,i,n)
    c = draw_scene(p,'side')
    if anim == 'notice':
        # Preserve the original awareness cue as a separate published part.
        at = (78., max(8., p.origin[1]-26.-12*p.rear))
        with c.part('notice_mark',at=at,key='notice_mark'):
            c.poly([(-1,-4),(1,-4),(.6,0),(-.6,0)],'#b85b45',INK,.5)
            c.disk((0,2),.8,'#b85b45',None)
    im = c.finish(ground_lock=anim=='death')
    return rigdoc.faded_canvas(im,p.fade) if p.fade < 1. else im


def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        sits_on_ground=True,parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
        tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
