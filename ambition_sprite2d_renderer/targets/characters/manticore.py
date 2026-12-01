"""Ground manticore with a human face, lion body, wings and a segmented tail."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from ...authoring.rig import (
    add, sub, mul, lerp_tuple as mix, rotate_point as rot, frame_phase as phase, smooth_track as track,
)
from ...core.curves import bezier
from ._imp_parts import ImpScene, bone, turn_frame, quant
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'manticore'
FRAME_SIZE = (440, 320)
ORIGIN = (219.5, 204.)
GROUND = 76.
# Wings and tail do not increase the collision body.
BODY_BOX = (101, 98, 339, 283)
WINDUP, FIRING, RECOVERY = .72, .18, 1.10
ROWS = [('idle', 12, 90), ('walk', 16, 75), ('run', 16, 55),
        ('turnaround', 5, 52), ('notice', 8, 65), ('aim', 12, 60),
        ('windup', 12, 60), ('shoot', 9, 20), ('hit', 8, 55),
        ('death', 18, 65), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'death_idle'}
TRAITS = ['enemy', 'fantasy', 'monster', 'manticore', 'quadruped', 'winged']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Manticore'},
    'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
             'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'brain': {'default_preset': 'skirmisher_ranger'},
    'actions': {'default_preset': 'manticore_spine'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'action.ranged.primary': {'animation': 'shoot', 'events': [
            {'t': 0., 'event': 'projectile_release', 'source': 'manticore.spine'}]},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
    'tags': TRAITS,
    'authoring_description': ('A tawny lion body, a red-brown mane around a humanlike '
                              'face, leather wings and an armored scorpion tail.'),
    'gameplay_description': ('The manticore stalks its target and braces all four paws. '
                             'It straightens its tail above its head, fires a spine, '
                             'then curls the tail back. The wings do not provide flight.'),
}

INK = '#382728'
FUR = '#b87a40'
GOLD = '#dfa45d'
PALE = '#ebc693'
SHADOW = '#8b5436'
MANE = '#793f32'
MANE_LIGHT = '#b26444'
MANE_DARK = '#47282a'
SKIN = '#c59061'
SKIN_LIGHT = '#e5b17e'
SKIN_DARK = '#986044'
WING = '#81494c'
WING_LIGHT = '#b8786b'
TAIL = '#844a34'
TAIL_LIGHT = '#c18853'
TAIL_DARK = '#59352f'
HORN = '#e6d1a2'
EYE = '#ebc64e'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    gait: float = 0.
    bob: float = 0.
    load: float = 0.
    aim: float = 0.
    recoil: float = 0.
    notice: float = 0.
    hurt: float = 0.
    dead: float = 0.


def _pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    p = math.tau*t
    if anim == 'idle':
        return Pose(cycle=p, bob=.9*math.sin(p))
    if anim in ('walk', 'run'):
        g = 1. if anim == 'walk' else 1.65
        return Pose(cycle=p, gait=g, bob=-2.5*g*math.sin(p)**2)
    if anim == 'notice':
        a = track(t, [(0,0),(.35,1),(1,.65)])
        return Pose(notice=a,bob=-3*a,aim=.20*a)
    if anim in ('aim', 'windup'):
        load = track(t, [(0,0),(.35,1),(.7,.88),(1,.72)])
        aim = track(t, [(0,0),(.24,.18),(.76,1),(1,1)])
        return Pose(bob=8*load,load=load,aim=aim)
    if anim == 'shoot':
        a = track(t, [(0,1),(.20,.96),(.6,.42),(1,0)])
        r = track(t, [(0,0),(.25,1),(.55,.45),(1,0)])
        return Pose(bob=5.76*a+3*r,load=.72*a,aim=a,recoil=r)
    if anim == 'hit':
        h = track(t, [(0,.25),(.25,1),(.7,.22),(1,0)])
        return Pose(bob=4*h,hurt=h,recoil=.4*h)
    if anim in ('death', 'death_idle'):
        d = 1. if anim == 'death_idle' else track(t,[(0,0),(.25,.25),(.7,1),(1,1)])
        return Pose(bob=32*d,dead=d,hurt=math.sin(math.pi*d))
    raise ValueError(anim)


def shape(c, start, *segments, fill, edge=INK, w=2.):
    pts = [start]
    for a,b,d in segments:
        pts.extend(bezier(pts[-1],a,b,d,n=15)[1:])
    c.poly(pts,fill,edge,w)


def oval(c, p, rx, ry, fill, edge=INK, w=1.4, angle=0.):
    c.oval(p,rx,ry,fill,edge,w,angle)


def line(c, pts, fill=INK, w=1.5):
    c.line(pts,fill,w)


# The tail uses fixed segment lengths. Change its joint angles, not the
# length of the tail. Front and quarter projections have their own joints.
TAIL_LENGTHS = (28,29,31,32,31,30,29,27,24,27)
TAIL_REST = (-153,-120,-100,-78,-48,-15,5,29,58,95)
TAIL_AIM = (-140,-105,-80,-55,-24,-9,5,10,8,0)


def tail_joints(q):
    root = (-85-4*q.load, -5+q.bob)
    points = [root]
    for k,(length,a,b) in enumerate(zip(TAIL_LENGTHS,TAIL_REST,TAIL_AIM)):
        sway = 4*math.sin(q.cycle-.38*k)*(1-q.aim)*(1-q.dead)
        angle = (a*(1-q.aim)+b*q.aim+sway+q.recoil*(5+1.2*k))
        points.append(add(points[-1],rot((length,0),angle)))
    return points


def tail(c, points, angle, *, view='side', loaded=False, indices=None, stinger=True):
    # Each plate has its own pivot and local length. The same texture is
    # used in every side pose; the rotation and axial scale carry the motion.
    # Draw distal first so the joint collar of the proximal plate covers it.
    for k in reversed(range(len(points)-1) if indices is None else indices):
        a,b = points[k:k+2]
        dx,dy = sub(b,a)
        length = max(1.,math.hypot(dx,dy))
        r = 12.3-.63*k
        rb = r-.5
        L = 29.
        name = f'tail_{k:02d}'
        with c.part(name,key=('plate',k),at=a,degrees=math.degrees(math.atan2(-dx,dy)),scale_y=length/L):
            shape(c,(-r*.58,-3),((-r*1.08,0),(-r*1.1,L*.30),(-r*.86,L*.53)),
                  ((-rb*.91,L*.84),(-rb*.8,L),(-rb*.47,L+2)),
                  ((-rb*.1,L+4),(rb*.2,L+4),(rb*.63,L+1)),
                  ((rb*1.01,L*.75),(r*1.08,L*.33),(r*.72,1)),
                  ((r*.4,-4),(-r*.32,-5),(-r*.58,-3)),fill=TAIL,w=1.9)
            shape(c,(-r*.52,2),((-r*.82,L*.12),(-r*.75,L*.36),(-r*.54,L*.54)),
                  ((-r*.28,L*.38),(-r*.08,L*.18),(r*.13,3)),
                  ((0,-1),(-r*.28,-1),(-r*.52,2)),fill=TAIL_LIGHT,edge=None)
            line(c,[(-r*.84,L*.62),(-r*.27,L*.7),(r*.39,L*.68),(r*.83,L*.57)],TAIL_DARK,1.6)
            line(c,[(r*.53,6),(r*.65,L*.29),(r*.5,L*.53)],TAIL_DARK,1.35)
            shape(c,(-r*.72,L*.68),((-r*.35,L*.78),(r*.25,L*.81),(r*.68,L*.69)),
                  ((r*.57,L*.91),(r*.23,L*.98),(-r*.14,L*.97)),
                  ((-r*.48,L*.93),(-r*.64,L*.8),(-r*.72,L*.68)),fill=TAIL_DARK,edge=None)
            line(c,[(-r*.60,L*.13),(-r*.37,L*.08),(r*.15,L*.12)],'#e0aa71',1.1)
    # The scorpion bulb has small barbs at the base of its long stinger.
    # The tip stays visible in the shooting pose; the projectile is separate.
    if not stinger:
        return
    tip = points[-1]
    with c.part('stinger',key=('stinger',view,loaded),at=tip,degrees=angle):
        shape(c,(-8,-6),((-4,-13),(8,-14),(15,-8)),
              ((20,-5),(20,5),(12,9)),((4,13),(-5,10),(-8,4)),
              ((-10,1),(-10,-3),(-8,-6)),fill=TAIL,w=2.)
        shape(c,(-4,-6),((1,-10),(8,-11),(12,-7)),
              ((9,-4),(4,-3),(-4,-3)),((-6,-4),(-6,-5),(-4,-6)),fill=TAIL_LIGHT,edge=None)
        shape(c,(10,-8),((17,-13),(22,-9),(23,-5)),
              ((27,-4),(30,-2),(32,0)),((25,0),(23,6),(15,10)),
              ((17,5),(13,1),(10,-8)),fill='#563033',w=1.65)
        line(c,[(15,-7),(21,-6),(26,-3),(30,-1)],'#cc865f',1.6)
        shape(c,(7,-10),((12,-13),(16,-12),(18,-9)),((15,-5),(13,3),(16,9)),
              ((11,12),(7,9),(6,5)),((9,1),(8,-5),(7,-10)),fill=HORN,w=1.3)
        if loaded:
            line(c,[(14,-6),(19,-3),(24,-1)],'#f2ba78',1.8)


def wing(c, name, at, *, far=False, view='side', flare=0., angle=0., dead=0.):
    # Only the membrane shape variants are rasterized. Each wing rotates
    # independently about its shoulder. Landmarks differ for each yaw.
    f = quant(flare,.5)
    d = quant(dead,.5)
    if view == 'side':
        if far:
            wrist = (-31-7*f,-78-5*f)
            tips = [(-75-8*f,-103-7*f),(-88-8*f,-52),(-64-6*f,-3),(-17,8)]
        else:
            wrist = (-47-9*f,-65-11*f)
            tips = [(-108-10*f,-90-7*f),(-111-7*f,-30),(-76-7*f,23),(-19,23)]
    elif view == 'quarter':
        if far:
            wrist = (45+7*f,-67)
            tips = [(86+5*f,-89),(105+7*f,-28),(68,19),(15,20)]
        else:
            wrist = (-53-5*f,-61)
            tips = [(-112,-88),(-121,-24),(-74,24),(-13,24)]
    else:
        s = 1 if far else -1
        wrist = (s*49,-63)
        tips = [(s*102,-88),(s*117,-25),(s*74,22),(s*14,24)]
    side = 1 if wrist[0]>0 else -1
    def fold(p): return (p[0]*(1-.55*d),p[1]*(1-.38*d)+15*d)
    wrist = fold(wrist)
    tips = [fold(p) for p in tips]
    sh = (0,0)
    thumb = add(wrist,(side*3,-13*(1-.4*d)))
    with c.part(name,key=(view,f,d),at=at,degrees=angle):
        pts=[sh,add(mix(sh,wrist,.55),(side*4,-2)),wrist,thumb,add(wrist,(side*9,-3)),tips[0]]
        for a,b in zip(tips,tips[1:]):
            pts.extend(bezier(a,mix(a,wrist,.36),mix(b,wrist,.42),b,n=15)[1:])
        pts.append(sh)
        c.poly(pts,WING,INK,2.4)
        for k,(a,b) in enumerate(zip(tips,tips[1:])):
            aa=mix(wrist,a,.78); bb=mix(wrist,b,.73)
            mid=mix(mix(aa,bb,.5),wrist,.22)
            c.poly([wrist,aa,mid,bb],(WING_LIGHT if k==0 else '#995958'),None,1.)
            # The creases follow the curved membrane panel, not world axes.
            p=mix(wrist,mix(a,b,.38),.43)
            q=mix(wrist,mix(a,b,.58),.58)
            line(c,bezier(mix(wrist,mix(a,b,.24),.24),p,mix(p,q,.65),q,n=13),
                 '#c08777',.85)
            edge_curve=bezier(a,mix(a,wrist,.36),mix(b,wrist,.42),b,n=15)
            line(c,[mix(v,wrist,.08) for v in edge_curve[1:-1]],
                 '#653942',1.2)
        for k,t in enumerate(tips[:-1]):
            a=mix(wrist,t,.48)
            c.poly([add(wrist,(0,-2)),add(a,(0,-1.3)),t,add(a,(0,1.7)),add(wrist,(0,3))],
                   '#57373b',INK,.9)
            line(c,bezier(add(wrist,(0,-1)),mix(wrist,t,.25),mix(wrist,t,.64),mix(wrist,t,.88),n=12),
                 '#e1aa86',1.45 if k==0 else 1.1)
        line(c,[sh,add(mix(sh,wrist,.55),(side*4,-2)),wrist],INK,9)
        line(c,[sh,add(mix(sh,wrist,.55),(side*4,-2)),wrist],SHADOW,6)
        line(c,[mix(sh,wrist,.15),mix(sh,wrist,.9)],GOLD,1.7)
        c.poly([add(wrist,(-side*4,2)),thumb,add(wrist,(side*8,-7)),add(wrist,(side*6,2))],HORN,INK,1.35)


def paw(c, name, at, *, view='side', angle=0.):
    """Broad feline paws; individual toe ridges, pads and hooked claws."""
    # Occlusion and geometry, not a different coat, distinguish far paws.
    fur, light, dark = FUR, GOLD, SHADOW
    with c.part(name,key=('paw',view),at=at,degrees=angle):
        if view == 'side':
            shape(c,(-14,-6),((-12,-13),(-2,-14),(7,-8)),
                  ((13,-7),(22,-7),(26,-2)),((29,2),(27,7),(21,7)),
                  ((15,8),(7,7),(1,7)),((-8,9),(-17,6),(-17,0)),
                  ((-17,-3),(-16,-5),(-14,-6)),fill=fur,w=2.)
            shape(c,(-12,-5),((-10,-10),(-2,-11),(5,-6)),
                  ((13,-6),(19,-5),(21,-2)),((15,1),(6,0),(-5,1)),
                  ((-9,1),(-13,-2),(-12,-5)),fill=light,edge=None)
            for x in (7,15,23):
                line(c,[(x-3,-2),(x-1,1),(x,5)],dark,1.3)
                shape(c,(x-2,4),((x+1,2),(x+5,4),(x+5,7)),
                      ((x+3,7),(x+1,8),(x,9)),((x-2,8),(x-3,6),(x-2,4)),fill='#483034',w=.8)
        else:
            shape(c,(-15,-6),((-12,-13),(7,-13),(14,-7)),
                  ((20,-4),(22,3),(18,6)),((12,9),(-8,9),(-15,6)),
                  ((-20,3),(-20,-2),(-15,-6)),fill=fur,w=2.)
            shape(c,(-13,-4),((-10,-10),(8,-10),(13,-4)),
                  ((11,0),(-9,1),(-13,-4)),fill=light,edge=None)
            for x in (-11,-3,5,13):
                line(c,[(x-2,-1),(x,2),(x,6)],dark,1.2)
                shape(c,(x-2,4),((x,2),(x+4,4),(x+4,7)),
                      ((x+2,8),(x,9),(x-1,8)),((x-3,7),(x-4,5),(x-2,4)),fill='#483034',w=.8)


def lion_upper(c,name,a,b,*,near,fore):
    """Local curved muscle raster, reused at every joint rotation/length."""
    dx,dy=sub(b,a)
    length=max(.5,math.hypot(dx,dy))
    r=18.0 if fore else 25.0
    r*=1.0 if near else .84
    L=44.0
    col, light, dark = FUR, GOLD, SHADOW
    with c.part(name,key=('upper',near,fore),at=a,
                degrees=math.degrees(math.atan2(-dx,dy)),scale_y=length/L):
        shape(c,(-r*.56,-9),((-r*1.02,-5),(-r*1.05,L*.20),(-r*.82,L*.48)),
              ((-r*.65,L*.75),(-r*.55,L*.90),(-r*.49,L+5)),
              ((-r*.12,L+10),(r*.27,L+8),(r*.48,L+3)),
              ((r*.53,L*.79),(r*.97,L*.50),(r*.96,L*.25)),
              ((r*.91,-6),(r*.33,-13),(-r*.56,-9)),fill=col,w=1.9)
        shape(c,(-r*.53,-3),((-r*.83,L*.08),(-r*.68,L*.39),(-r*.49,L*.62)),
              ((-r*.36,L*.49),(-r*.04,L*.24),(r*.13,L*.08)),
              ((r*.06,-6),(-r*.34,-9),(-r*.53,-3)),fill=light,edge=None)
        shape(c,(r*.80,L*.22),((r*.79,L*.51),(r*.51,L*.72),(r*.42,L+2)),
              ((r*.20,L+6),(r*.03,L+6),(-r*.04,L+3)),
              ((r*.13,L*.74),(r*.58,L*.57),(r*.80,L*.22)),fill=dark,edge=None)
        line(c,[(-r*.30,L*.57),(-r*.15,L*.71),(-r*.19,L*.85)],dark,1.4)


def leg(c, name, hip, knee, ankle, foot, *, near, fore, view='side', angle=0.):
    col, light = FUR, GOLD
    paw(c,name+'_paw',foot,view=view,angle=angle)
    bone(c,name+'_wrist',ankle,foot,8.7,8.,col,light,INK,bulk=1.0)
    bone(c,name+'_lower',knee,ankle,12.0 if fore else 13.5,8.8,col,light,INK,bulk=1.15)
    lion_upper(c,name+'_upper',hip,knee,near=near,fore=fore)


def torso(c, at, *, view='side', angle=0.):
    with c.part('torso',key=view,at=at,degrees=angle):
        if view == 'side':
            shape(c,(-101,-6),((-110,-24),(-96,-47),(-75,-48)),
                  ((-54,-55),(-28,-44),(-10,-39)),((16,-39),(42,-56),(63,-52)),
                  ((90,-47),(102,-27),(93,-4)),((93,16),(71,36),(50,36)),
                  ((12,32),(-7,20),(-32,25)),((-60,37),(-85,25),(-99,12)),
                  ((-105,5),(-104,0),(-101,-6)),fill=FUR,w=2.8)
            shape(c,(-91,-23),((-87,-39),(-67,-47),(-49,-39)),
                  ((-30,-32),(-5,-29),(18,-36)),((38,-43),(56,-47),(73,-42)),
                  ((60,-29),(41,-24),(22,-24)),((-14,-20),(-40,-27),(-64,-27)),
                  ((-78,-26),(-84,-20),(-91,-23)),fill=GOLD,edge=None)
            shape(c,(-78,11),((-58,21),(-45,16),(-20,15)),
                  ((7,13),(30,24),(55,25)),((60,36),(37,33),(12,28)),
                  ((-16,23),(-35,22),(-57,24)),((-70,22),(-78,17),(-78,11)),fill=PALE,edge=None)
            shape(c,(-92,-8),((-87,-27),(-67,-35),(-53,-21)),
                  ((-67,-16),(-76,-1),(-76,19)),((-89,17),(-95,6),(-92,-8)),fill=SHADOW,edge=None)
            shape(c,(35,-29),((47,-44),(76,-42),(85,-25)),
                  ((68,-25),(63,-8),(51,6)),((44,3),(38,-12),(35,-29)),fill=GOLD,edge=None)
            line(c,[(-81,-27),(-66,-12),(-70,7)],SHADOW,2.1)
            line(c,[(36,-32),(26,-18),(34,-5)],SHADOW,2.)
            for x,y in [(-85,-11),(-64,-24),(-41,-22),(-25,-16),(2,-14),(26,-10)]:
                line(c,[(x,y),(x+8,y+3),(x+13,y+1)],SHADOW,1.25)
        elif view == 'quarter':
            shape(c,(-96,-17),((-102,-41),(-80,-57),(-55,-49)),
                  ((-30,-47),(-19,-38),(5,-43)),((36,-56),(65,-50),(78,-26)),
                  ((94,-5),(75,24),(53,37)),((26,40),(2,27),(-18,25)),
                  ((-42,30),(-69,16),(-90,6)),((-98,-1),(-100,-9),(-96,-17)),fill=FUR,w=2.7)
            shape(c,(-84,-27),((-78,-46),(-62,-49),(-45,-42)),
                  ((-22,-32),(2,-32),(21,-41)),((39,-46),(59,-43),(66,-33)),
                  ((39,-24),(21,-21),(1,-23)),((-32,-22),(-55,-33),(-84,-27)),fill=GOLD,edge=None)
            shape(c,(-50,9),((-24,17),(-6,21),(16,19)),((34,20),(48,26),(56,34)),
                  ((29,34),(8,29),(-16,24)),((-36,20),(-46,15),(-50,9)),fill=PALE,edge=None)
            shape(c,(-83,-9),((-79,-32),(-57,-35),(-42,-20)),(( -53,-14),(-59,0),(-56,15)),
                  ((-72,11),(-83,4),(-83,-9)),fill=SHADOW,edge=None)
            line(c,[(-75,-27),(-60,-11),(-63,7)],SHADOW,2.)
        else:
            shape(c,(-58,-34),((-51,-59),(-23,-58),(0,-48)),
                  ((23,-58),(51,-59),(58,-34)),((72,-5),(65,26),(43,36)),
                  ((19,48),(-19,48),(-43,36)),((-65,26),(-72,-5),(-58,-34)),fill=FUR,w=2.7)
            shape(c,(-24,-20),((-14,-38),(14,-38),(24,-20)),
                  ((35,0),(32,26),(12,35)),((-9,41),(-29,28),(-30,9)),
                  ((-31,-3),(-29,-11),(-24,-20)),fill=PALE,edge=None)
            for s in (-1,1):
                line(c,[(s*40,-23),(s*35,-7),(s*36,12)],SHADOW,2.)


def hair_lock(c, root, bend, tip, width, color, *, gleam=False):
    """A tapered, curved lock with a broad root and a pointed free end.

    Root, bend and tip are local anatomical landmarks, authored per view.
    Both sides use the same curved centerline so the tips read as hair,
    rather than disconnected spots. No outline is added around the root.
    """
    a,b,d=root,bend,tip
    def normal(v):
        length=max(.001,math.hypot(*v))
        return (-v[1]/length,v[0]/length)
    na=normal(sub(b,a)); nb=normal(sub(d,a)); nd=normal(sub(d,b))
    def offset(p,n,w):return add(p,mul(n,w))
    left=bezier(offset(a,na,-width*.52),offset(b,nb,-width*.68),
                offset(mix(b,d,.70),nd,-width*.34),d,n=16)
    right=bezier(offset(a,na,width*.52),offset(b,nb,width*.68),
                 offset(mix(b,d,.68),nd,width*.30),d,n=16)
    c.poly(left+right[::-1],color,None,1.)
    if gleam:
        # Keep the highlight inside its own curved surface and taper it.
        curve=[mix(u,v,.33) for u,v in zip(left,right)]
        line(c,curve[2:-4],'#c47a51',1.05)


def mane(c, at, *, view='side', angle=0):
    """The rear mane and throat ruff are one connected volume.

    Crown hair is painted with the same palette in the head part, with
    overlapping roots; the head can still turn and tilt over this ruff.
    """
    with c.part('mane',key=view,at=at,degrees=angle):
        if view=='side':
            shape(c,(-53,-23),((-57,-43),(-35,-64),(-13,-68)),
                  ((-3,-74),(17,-69),(28,-59)),((45,-54),(49,-24),(42,-9)),
                  ((48,5),(45,18),(35,25)),((37,32),(29,40),(18,39)),
                  ((17,46),(10,52),(1,58)),((-5,49),(-13,45),(-13,38)),
                  ((-17,45),(-27,44),(-34,34)),((-43,35),(-51,27),(-50,17)),
                  ((-58,20),(-63,8),(-55,0)),((-63,-4),(-61,-15),(-53,-23)),fill=MANE,w=2.6)
            locks=[
                ((9,-62),(-27,-69),(-52,-38),23,MANE_LIGHT,True),
                ((-3,-51),(-37,-42),(-55,-8),21,'#93513c',True),
                ((-25,-35),(-52,-18),(-49,20),20,MANE_DARK,False),
                ((-17,-41),(-39,-22),(-37,28),25,MANE_LIGHT,True),
                ((-9,-20),(-27,1),(-22,43),23,'#93513c',True),
                ((-4,-10),(-12,12),(1,55),23,MANE_DARK,False),
                ((6,0),(6,25),(1,54),15,MANE_LIGHT,True),
                ((25,-13),(22,12),(16,39),19,'#93513c',True),
                ((38,-11),(44,9),(31,26),12,MANE_DARK,False),
            ]
        elif view=='quarter':
            shape(c,(-57,-28),((-59,-53),(-33,-72),(-10,-70)),
                  ((15,-77),(40,-62),(46,-43)),((61,-30),(57,-8),(53,3)),
                  ((61,18),(54,30),(40,32)),((41,38),(32,45),(20,42)),
                  ((19,50),(7,59),(0,62)),((-8,52),(-13,46),(-16,43)),
                  ((-26,49),(-36,43),(-40,35)),((-50,38),(-56,28),(-53,20)),
                  ((-65,21),(-65,8),(-59,-1)),((-68,-11),(-63,-22),(-57,-28)),fill=MANE,w=2.6)
            locks=[
                ((4,-64),(-31,-70),(-55,-36),23,MANE_LIGHT,True),
                ((-14,-53),(-45,-41),(-60,-6),22,'#93513c',True),
                ((-34,-32),(-57,-9),(-47,25),22,MANE_DARK,False),
                ((-22,-40),(-42,-15),(-35,35),24,MANE_LIGHT,True),
                ((-15,-8),(-29,16),(-18,43),22,'#93513c',True),
                ((-3,2),(-15,23),(0,60),26,MANE_DARK,False),
                ((6,12),(8,37),(0,57),14,MANE_LIGHT,True),
                ((23,-5),(34,21),(19,43),20,'#93513c',True),
                ((32,-48),(52,-26),(49,13),22,MANE_DARK,False),
                ((27,-55),(42,-32),(44,4),15,MANE_LIGHT,True),
                ((37,1),(50,16),(39,30),12,'#93513c',True),
            ]
        else:
            shape(c,(-56,-29),((-58,-52),(-35,-70),(-14,-70)),
                  ((-4,-75),(4,-75),(14,-70)),((35,-70),(58,-52),(56,-29)),
                  ((65,-14),(59,5),(59,15)),((65,25),(55,34),(43,32)),
                  ((42,42),(30,47),(21,40)),((17,50),(7,58),(0,64)),
                  ((-7,58),(-17,50),(-21,40)),((-30,47),(-42,42),(-43,32)),
                  ((-55,36),(-67,29),(-59,15)),((-59,5),(-65,-14),(-56,-29)),fill=MANE,w=2.6)
            locks=[]
            for side in (-1,1):
                def S(p):return (side*p[0],p[1])
                for a,b,d,w,col,gl in [
                    ((12,-65),(41,-64),(56,-30),23,MANE_LIGHT,True),
                    ((26,-48),(52,-30),(59,10),20,'#93513c',True),
                    ((37,-22),(56,4),(43,32),22,MANE_DARK,False),
                    ((26,-36),(41,-10),(36,35),23,MANE_LIGHT,True),
                    ((22,3),(35,22),(20,42),21,'#93513c',True),
                    ((12,8),(19,35),(0,61),25,MANE_DARK,False),
                    ((12,16),(13,35),(1,57),11,MANE_LIGHT,True),
                ]:locks.append((S(a),S(b),S(d),w,col,gl))
        for a,b,d,w,col,gl in locks:
            hair_lock(c,a,b,d,w,col,gleam=gl)


def crown(c, view):
    """Draw the visible hairline and its continuous roots into the ruff.

    The crown shares the ruff's local color. Its rear overlap has no
    enclosing black contour: only the exposed hairline has an edge.
    Each projection is authored, including the asymmetric quarter view.
    """
    if view=='side':
        # Rearward sweep covers the scalp edge and merges with the upper mane.
        shape(c,(-49,-22),((-54,-40),(-34,-58),(-15,-56)),
              ((-5,-65),(17,-57),(26,-47)),((30,-43),(26,-38),(22,-35)),
              ((13,-41),(8,-35),(3,-31)),((-3,-36),(-7,-34),(-12,-27)),
              ((-20,-30),(-26,-17),(-29,-12)),((-35,-11),(-44,-12),(-49,-22)),fill=MANE,edge=None)
        line(c,bezier((-15,-56),(-4,-65),(19,-57),(26,-47),n=18),INK,1.9)
        line(c,bezier((26,-47),(31,-43),(25,-39),(22,-35),n=10),INK,1.6)
        line(c,[(22,-35),(15,-39),(9,-35),(3,-31),(-4,-35),(-12,-27)],MANE_DARK,1.2)
        hair_lock(c,(18,-46),(-7,-58),(-42,-29),18,MANE_LIGHT,gleam=True)
        hair_lock(c,(3,-40),(-22,-49),(-49,-9),15,'#93513c',gleam=True)
        # Sideburn continues down past the ear into the cheek ruff.
        shape(c,(-27,-17),((-23,-11),(-25,0),(-23,11)),
              ((-21,21),(-16,28),(-7,32)),((-17,36),(-29,28),(-34,19)),
              ((-41,8),(-37,-4),(-33,-13)),fill=MANE,edge=None)
        hair_lock(c,(-32,-11),(-39,9),(-17,30),12,MANE_LIGHT,gleam=True)
    elif view=='quarter':
        shape(c,(-47,-20),((-51,-42),(-37,-58),(-14,-57)),
              ((-3,-65),(18,-59),(29,-48)),((34,-43),(32,-36),(26,-32)),
              ((15,-41),(9,-35),(2,-29)),((-6,-34),(-14,-34),(-19,-25)),
              ((-24,-27),(-30,-14),(-33,-10)),((-40,-8),(-44,-13),(-47,-20)),fill=MANE,edge=None)
        line(c,bezier((-14,-57),(-3,-65),(18,-59),(29,-48),n=18),INK,1.9)
        line(c,bezier((29,-48),(35,-43),(32,-36),(26,-32),n=12),INK,1.5)
        line(c,[(26,-32),(16,-39),(9,-35),(2,-29),(-7,-34),(-19,-25)],MANE_DARK,1.2)
        hair_lock(c,(21,-46),(-10,-61),(-43,-28),20,MANE_LIGHT,gleam=True)
        hair_lock(c,(4,-40),(-23,-51),(-46,-6),17,'#93513c',gleam=True)
        # Near cheek has more visible volume; far cheek is partially hidden.
        shape(c,(-29,-15),((-25,-3),(-27,8),(-21,17)),
              ((-15,29),(-4,31),(1,34)),((-12,39),(-29,30),(-35,19)),
              ((-43,6),(-36,-6),(-33,-14)),fill=MANE,edge=None)
        hair_lock(c,(-34,-12),(-42,7),(-13,33),13,MANE_LIGHT,gleam=True)
    else:
        shape(c,(-43,-19),((-47,-43),(-33,-59),(-11,-58)),
              ((-3,-64),(5,-63),(13,-58)),((34,-61),(47,-43),(43,-19)),
              ((37,-19),(30,-25),(25,-29)),((18,-37),(9,-40),(0,-29)),
              ((-9,-40),(-18,-37),(-25,-29)),((-31,-25),(-37,-19),(-43,-19)),fill=MANE,edge=None)
        line(c,bezier((-39,-42),(-27,-61),(-14,-63),(-4,-60),n=14),INK,1.8)
        line(c,bezier((4,-60),(17,-63),(32,-58),(39,-42),n=14),INK,1.8)
        line(c,[(-25,-29),(-16,-37),(-8,-37),(0,-29),(8,-37),(16,-37),(25,-29)],MANE_DARK,1.2)
        for side in (-1,1):
            def S(p):return (side*p[0],p[1])
            hair_lock(c,S((4,-48)),S((25,-63)),S((41,-22)),17,MANE_LIGHT,gleam=True)
            hair_lock(c,S((15,-42)),S((34,-51)),S((42,-8)),13,'#93513c',gleam=True)
            def Q(a,b):return (side*a,b)
            shape(c,Q(30,-13),(Q(34,-4),Q(30,9),Q(25,18)),
                  (Q(22,29),Q(13,33),Q(8,36)),(Q(22,39),Q(35,30),Q(40,18)),
                  (Q(45,5),Q(40,-6),Q(36,-15)),fill=MANE,edge=None)
            hair_lock(c,S((37,-10)),S((42,10)),S((17,34)),12,MANE_LIGHT,gleam=True)


def head(c, at, *, view='side', angle=0., snarl=0., dead=0.):
    # The human face has a projecting nose, defined cheekbones, visible
    # lips and a square jaw. No cat muzzle or lion nose is used.
    expression=quant(snarl,.5)
    dead=quant(dead,.5)
    with c.part('head',key=view,at=at,degrees=angle):
        if view == 'side':
            shape(c,(-30,-31),((-18,-48),(2,-51),(18,-40)),
                  ((27,-31),(27,-22),(30,-14)),((33,-7),(42,-5),(43,0)),
                  ((43,4),(33,4),(31,8)),((34,12),(32,15),(29,18)),
                  ((32,27),(20,36),(5,34)),((-11,36),(-24,22),(-29,11)),
                  ((-36,-5),(-36,-19),(-30,-31)),fill=SKIN,w=2.4)
            shape(c,(-26,-24),((-13,-41),(4,-43),(17,-34)),
                  ((10,-33),(-7,-27),(-12,-17)),((-20,-12),(-29,-16),(-26,-24)),fill=SKIN_LIGHT,edge=None)
            shape(c,(-22,0),((-12,-5),(-2,0),(9,8)),((15,8),(17,13),(11,23)),
                  ((-3,27),(-15,20),(-20,13)),((-22,9),(-24,4),(-22,0)),fill=SKIN_DARK,edge=None)
            line(c,[(-8,-5),(2,1),(13,3)],'#a46b4d',1.1)
            c.poly([(21,-15),(30,-15),(42,-1),(31,2),(25,-3)],SKIN_LIGHT,None,1.)
        else:
            if view == 'front':
                pts=[(-36,-30),(-24,-45),(0,-49),(24,-45),(36,-30),(33,-6),(29,19),(16,34),(0,37),(-16,34),(-29,19),(-33,-6)]
                nose=(0,0); far=False
            else:
                pts=[(-36,-26),(-26,-43),(-2,-48),(22,-40),(32,-26),(33,-12),(43,-2),(39,6),(34,7),(34,17),(21,32),(0,35),(-22,24),(-32,7)]
                nose=(29,0); far=True
            # A curved outline and separately painted facial planes give
            # the three-quarter skull depth without scaling the side raster.
            smooth_pts=[]
            for k,p in enumerate(pts):
                a,b=pts[k-1],pts[(k+1)%len(pts)]
                smooth_pts.extend(bezier(mix(p,a,.25),p,p,mix(p,b,.25),n=7))
            c.poly(smooth_pts,SKIN,INK,2.4)
            if far:
                c.poly([(-27,-22),(-17,-38),(3,-40),(14,-31),(2,-23),(-10,-10),(-20,-11)],SKIN_LIGHT,None,1.)
                c.poly([(-25,0),(-12,3),(0,10),(13,8),(6,24),(-10,24),(-23,14)],SKIN_DARK,None,1.)
                c.poly([(24,-17),(33,-13),(41,-2),(34,3),(27,-1)],SKIN_LIGHT,None,1.)
            else:
                c.poly([(-26,-22),(-15,-38),(0,-40),(15,-38),(26,-22),(12,-25),(0,-17),(-12,-25)],SKIN_LIGHT,None,1.)
                for s in (-1,1):
                    c.poly([(s*29,0),(s*14,4),(s*9,15),(s*16,24),(s*25,17)],SKIN_DARK,None,1.)
        crown(c,view)
        # Ears emerge through the temple locks. The roots disappear into
        # the mane, rather than leaving a bare band around the entire face.
        def ear(s, x, y, width=1.):
            def E(u,v):return (x+s*u*width,y+v)
            shape(c,E(-1,-7),(E(6,-13),E(13,-13),E(12,-9)),
                  (E(9,-4),E(10,3),E(5,7)),(E(1,11),E(-2,4),E(-1,-7)),fill=SKIN,w=1.55)
            shape(c,E(2,-6),(E(5,-10),E(9,-10),E(8,-7)),
                  (E(5,-3),E(7,2),E(3,4)),(E(1,1),E(1,-4),E(2,-6)),fill=SKIN_DARK,edge=None)
            line(c,[E(2,-7),E(5,-9),E(8,-9)],SKIN_LIGHT,1.05)
        if view=='side':
            ear(-1,-24,-3,1.)
        elif view=='quarter':
            ear(-1,-29,-4,.94)
        else:
            ear(-1,-31,-5,.90)
            ear(1,31,-5,.90)
    with c.part('face',key=(view,expression,dead),at=at,degrees=angle):
        if view == 'side':
            eyes=[(15,-14,8.8,3.0)]; nose=(32,3); mouth=(23,17); mw=12
        elif view == 'quarter':
            eyes=[(1,-14,9.6,3.3),(27,-16,5.1,2.5)]; nose=(32,3); mouth=(18,18); mw=16
        else:
            eyes=[(-15,-14,9.5,3.2),(15,-14,9.5,3.2)]; nose=(0,3); mouth=(0,18); mw=19
        for x,y,rx,ry in eyes:
            if dead>.5:
                line(c,[(x-rx,y),(x,y+2),(x+rx,y)],MANE_DARK,2.1)
            else:
                # Narrow eyes, with the inner corners pulled down toward the nose.
                inner=1 if (view=='side' or x<10) else -1
                shape(c,(x-rx,y-inner*1.2),((x-rx*.36,y-ry-inner),(x+rx*.45,y-ry+inner),(x+rx,y+inner*1.2)),
                      ((x+rx*.42,y+ry),(x-rx*.42,y+ry),(x-rx,y-inner*1.2)),fill='#ecd7a4',w=1.1)
                oval(c,(x+rx*.13,y),rx*.36,ry*.94,EYE,None)
                oval(c,(x+rx*.16,y),rx*.15,ry*.85,INK,None)
                oval(c,(x+rx*.1,y-ry*.4),.85,.85,'#fff0c9',None)
            # A furrowed brow on the human face, not a flat eye mask.
            sign = 1 if view=='side' or (view=='front' and x<0) or (view=='quarter' and x<14) else -1
            shape(c,(x-rx-2,y-ry-3-sign*2),((x-rx*.4,y-ry-7),(x+rx*.35,y-ry-4),(x+rx+2,y-ry-1+sign*2)),
                  ((x+rx*.45,y-ry+1+sign),(x-rx*.45,y-ry-2),(x-rx-2,y-ry-3-sign*2)),fill=MANE_DARK,edge=None)
            line(c,[(x-rx+1,y+ry+3),(x+rx*.45,y+ry+4)],SKIN_DARK,1.15)
        nx,ny=nose
        if view=='front':
            line(c,[(-4,-13),(-6,-2),(-9,3),(-4,6),(0,4),(4,6),(9,3),(6,-2),(4,-13)],SKIN_DARK,1.45)
            c.poly([(-4,-11),(3,-10),(4,1),(0,3),(-4,1)],SKIN_LIGHT,None,1.)
            oval(c,(-5,4),2.4,1.25,MANE_DARK,None);oval(c,(5,4),2.4,1.25,MANE_DARK,None)
        else:
            line(c,[(nx-8,-11),(nx-7,-4),(nx+1,1),(nx+3,4),(nx-3,5)],SKIN_DARK,1.6)
            oval(c,(nx-2,4),2.8,1.4,MANE_DARK,None)
        x,y=mouth
        # The beard follows the jaw, and the fanged mouth is a separate
        # expression. The teeth evoke the manticore's multiple rows.
        shape(c,(x-mw-6,y-2),((x-mw+1,y+5),(x-mw*.55,y+11),(x-mw*.36,y+14)),
              ((x-mw*.10,y+18),(x+mw*.10,y+19),(x+mw*.30,y+15)),
              ((x+mw*.74,y+9),(x+mw+2,y+5),(x+mw,y-1)),
              ((x+mw*.38,y+4),(x-mw*.29,y+4),(x-mw-6,y-2)),fill=MANE,edge=None)
        hair_lock(c,(x-mw-3,y+1),(x-mw*.5,y+12),(x-mw*.15,y+17),
                  5.5,'#93513c',gleam=True)
        gape=2.2+9*expression+3*dead
        shape(c,(x-mw,y+1),((x-mw*.4,y-3),(x+mw*.55,y-2),(x+mw,y-1)),
              ((x+mw*.7,y+gape),(x-mw*.65,y+gape),(x-mw,y+1)),fill='#39262a',w=1.4)
        for k in range(5 if view!='side' else 4):
            u=x-mw*.7+2*mw*.7*k/(4 if view!='side' else 3)
            fang=2.1+expression*(4.4 if k in (0,3) else 1.2)
            c.poly([(u-2,y-1),(u+2,y-1),(u+.4,y+fang)],HORN,INK,.55)
        if gape>5:
            for k in range(3):
                u=x+(k-1)*mw*.47
                c.poly([(u-2,y+gape),(u+2,y+gape),(u,y+gape-3)],HORN,INK,.5)
        line(c,[(x-mw*.4,y+gape+2),(x+mw*.35,y+gape+2)],'#ad7255',1.25)


def _gait(t,stride,lift,stance=.64):
    t%=1.
    if t<stance:
        return stride*(.5-t/stance),0.
    s=(t-stance)/(1-stance)
    return stride*(-.5+.5*(1-math.cos(math.pi*s))),-lift*math.sin(math.pi*s)


def side_landmarks(q):
    # Four independent support points. The paws do not follow body bob.
    # The forepaws spread under the firing load; rear paws brace the recoil.
    ret={}
    for near in (False,True):
        for fore in (False,True):
            x=(51 if fore else -73)+(0 if near else 19)
            fx=x+(14 if fore else -3)
            fy=GROUND-9-(0 if near else 13)
            if q.gait:
                offset=(0 if fore else .48)+(0 if near else .5)
                dx,dy=_gait(q.cycle/math.tau+offset,32*q.gait,11*q.gait,.69 if q.gait<1.1 else .53)
                fx+=dx;fy+=dy
            fx+=(15 if fore else -10)*q.load+(4 if fore else -13)*q.recoil
            hip=(x-2,(-4 if fore else -8)+q.bob)
            knee=(x+(-10 if fore else 22)+.24*(fx-x),24+q.bob*.6)
            ankle=(fx-7,fy-11)
            if q.dead:
                fx+=(22 if fore else -13)*q.dead
                fy=GROUND-9-(0 if near else 10)
                hip=mix(hip,(x,35),q.dead)
                knee=mix(knee,(x+(18 if fore else -7),51),q.dead)
                ankle=(fx-11,fy-5*q.dead)
            ret[('near' if near else 'far')+'_'+('fore' if fore else 'hind')]=(hip,knee,ankle,(fx,fy),near,fore)
    return ret


def _render_side(anim,i,n):
    q=_pose(anim,i,n)
    c=ImpScene(TARGET_NAME,FRAME_SIZE,ORIGIN)
    legs=side_landmarks(q)
    # Collapse the tail beside the torso at death. The folded projection
    # is drawn from the same plates rather than a full-body death texture.
    pts=tail_joints(q)
    if q.dead:
        # A folded side projection avoids an off-canvas straight tail.
        folded=[(-85,30),(-112,36),(-139,44),(-150,61),(-129,66),(-101,66),(-74,65),(-49,65),(-28,64),(-12,64),(10,64)]
        pts=[mix(p,d,q.dead) for p,d in zip(pts,folded)]
    flare=max(q.aim,q.notice)* (1-q.dead)
    wing(c,'far_wing',(4,-38+q.bob),far=True,flare=flare,
         angle=3-10*q.aim+8*q.recoil+18*q.dead,dead=q.dead)
    direction=math.degrees(math.atan2(*reversed(sub(pts[-1],pts[-2]))))
    # The stinger flexes forward into the firing lane.
    angle=direction*(1-q.aim)+0*q.aim-24*q.recoil
    tail(c,pts,angle,indices=range(4),stinger=False)
    if q.dead:
        tail(c,pts,angle,indices=range(4,10))
    for name,(hip,knee,ankle,foot,near,fore) in legs.items():
        if not near: leg(c,name,hip,knee,ankle,foot,near=near,fore=fore)
    torso(c,(-4*q.load-8*q.recoil,q.bob),angle=4*q.load-7*q.hurt+4*q.dead)
    for name,(hip,knee,ankle,foot,near,fore) in legs.items():
        if near: leg(c,name,hip,knee,ankle,foot,near=near,fore=fore)
    wing(c,'near_wing',(-5,-30+q.bob),flare=flare,
         angle=-9+5*math.sin(q.cycle)-9*q.aim+12*q.recoil-18*q.dead,dead=q.dead)
    if not q.dead:
        tail(c,pts,angle,indices=range(4,10),loaded=q.aim>.8 and q.recoil<.4)
    neck=(55-10*q.load+5*q.notice-11*q.hurt+7*q.recoil,-35+q.bob-5*q.notice+5*q.load)
    neck=mix(neck,(69,19),q.dead)
    head_at=add(neck,mix((19,-18+5*q.load),(24,6),q.dead))
    head_angle=-7*q.notice+12*q.load-12*q.hurt-13*q.recoil+30*q.dead
    mane(c,neck,angle=head_angle*.55)
    head(c,head_at,angle=head_angle,snarl=max(q.aim*.9,q.hurt,q.notice*.5),dead=q.dead)
    return c.finish()


def _view_frame(view):
    c=ImpScene(TARGET_NAME,FRAME_SIZE,ORIGIN)
    if view=='quarter':
        # Receding rump at left, shoulders and head toward the camera.
        # Tail arcs from the rump behind the head, not out of its neck.
        pts=[(-72,-14),(-94,-28),(-101,-53),(-100,-81),(-86,-111),(-61,-129),(-36,-132),(-16,-123),(-5,-103),(-10,-83),(-27,-69)]
        legs=[('far_hind',(-63,-6),(-43,19),(-65,40),(-61,48),False,False),
              ('far_fore',(44,-4),(58,16),(73,43),(77,52),False,True),
              ('near_hind',(-53,-4),(-34,22),(-43,54),(-39,63),True,False),
              ('near_fore',(24,-3),(16,23),(28,57),(30,67),True,True)]
        wing(c,'far_wing',(21,-40),far=True,view=view,angle=-7)
        tail(c,pts,115,view=view,indices=range(4),stinger=False)
        for a,h,k,w,f,near,fore in legs[:2]:leg(c,a,h,k,w,f,near=near,fore=fore,view=view)
        torso(c,(-8,0),view=view)
        for a,h,k,w,f,near,fore in legs[2:]:leg(c,a,h,k,w,f,near=near,fore=fore,view=view)
        wing(c,'near_wing',(-9,-32),view=view,angle=-7)
        tail(c,pts,115,view=view,indices=range(4,10))
        mane(c,(36,-36),view=view)
        head(c,(44,-54),view=view)
    else:
        # The head is centered; both shoulders are visible. Hind legs are
        # higher on the ground plane. The tail is directly behind the mane.
        pts=[(0,-22),(0,-44),(-4,-68),(-7,-95),(-3,-121),(8,-146),(24,-152),(39,-141),(46,-119),(44,-101),(35,-84)]
        wing(c,'far_wing',(28,-38),far=True,view=view,angle=-5)
        wing(c,'near_wing',(-28,-38),view=view,angle=5)
        tail(c,pts,85,view=view,indices=range(6),stinger=False)
        for s,label in ((-1,'left'),(1,'right')):
            leg(c,'rear_'+label,(s*40,3),(s*51,21),(s*57,43),(s*60,50),near=False,fore=False,view=view)
        torso(c,(0,0),view=view)
        for s,label in ((-1,'left'),(1,'right')):
            leg(c,'fore_'+label,(s*33,-4),(s*34,24),(s*29,58),(s*30,67),near=True,fore=True,view=view)
        mane(c,(0,-34),view=view)
        tail(c,pts,75,view=view,indices=range(6,10))
        head(c,(0,-54),view=view)
    return c.finish()


def _render_frame(anim,i,n):
    if anim=='turnaround':
        return turn_frame(i,n,lambda:_render_side('idle',0,12),
                          lambda:_view_frame('front'),lambda:_view_frame('quarter'),BODY_BOX)
    return _render_side(anim,i,n)


TRACK_PARENTS={'head':'mane','face':'head','mane':'torso','near_wing':'torso','far_wing':'torso','tail_00':'torso','stinger':'tail_09'}
for k in range(1,len(TAIL_LENGTHS)):
    TRACK_PARENTS[f'tail_{k:02d}']=f'tail_{k-1:02d}'
for side in ('near','far'):
    for limb in ('fore','hind'):
        prefix=f'{side}_{limb}'
        TRACK_PARENTS[prefix+'_upper']='torso'
        TRACK_PARENTS[prefix+'_lower']=prefix+'_upper'
        TRACK_PARENTS[prefix+'_wrist']=prefix+'_lower'
        TRACK_PARENTS[prefix+'_paw']=prefix+'_wrist'


def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},
        pose_bodies='authored',sits_on_ground=True,parts=True,frame_transform_out=transform,
        track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
