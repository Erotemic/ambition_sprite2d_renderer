"""A large, talkative oni with a kanabo. Placement selects allegiance.

The woodland scene and soft-contour bones provide reusable runtime parts.
Surface gait, two-bone IK and handgen supply the joints and grasp. The
right hand carries the club through both facings and the turnaround.
"""
from __future__ import annotations

import math
from pathlib import Path
from functools import lru_cache

from ... import handgen as HG
from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import rotate_point as rot, frame_phase as phase, smooth_track as track, direction_degrees
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._woodland_parts import ImpScene, bone, local, finish, metadata

TARGET_NAME = 'oni_gatekeeper'
FRAME_SIZE = (460, 424)
ORIGIN = (230., 282.)
GROUND = 389.
BODY_BOX = (173., 100., 287., 390.)
BASE_ROWS = [('idle',8,120),('walk',12,105),('run',12,85),('turnaround',5,80),
             ('notice',6,90),('windup',13,50),('attack_side',20,50),
             ('hit',6,85),('death',14,85),('death_idle',1,200),('talk',8,120)]
MIRROR_OF = {a+'~mirrored':a for a,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(a+'~mirrored',n,ms) for a,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','talk','death_idle'}
TWEENS = [a+s for a,_,_ in BASE_ROWS for s in ('','~mirrored') if a != 'turnaround']
WALK, RUN = Gait(39,.68,10), Gait(52,.58,17)
ARMS = (41.,39.)
LEGS = (50.,49.)
INK='#36262b'; SKIN='#b95848'; LIGHT='#e18b69'; SHADE='#893c38'; FAR='#98443c'; FAR_L='#bb6a55'
HAIR='#342d36'; HAIR_L='#60505a'; HAIR_D='#27222a'
HORN='#e3cca0'; HORN_L='#fff0ca'; HORN_D='#a58b6b'; TUSK='#f2e5c6'
GOLD='#edc26b'; EYE='#f8deb0'; PUPIL='#3b2a2b'; MOUTH='#522b30'
CLOTH='#4c455c'; CLOTH_L='#797088'; CLOTH_D='#363044'; PURPLE='#735285'; PURPLE_L='#ac80b5'
TIGER='#ca9952'; TIGER_L='#f0c678'; TIGER_D='#926437'; STRIPE='#40323b'
ROPE='#c4a46d'; ROPE_L='#f0d49c'; ROPE_D='#846641'
WRAP='#e3d6ba'; WRAP_D='#b7a487'; WRAP_L='#f8edd3'
WOOD='#80563d'; WOOD_L='#b98c5d'; WOOD_D='#503a32'; IRON='#54505a'; IRON_L='#9a9297'
HAND_STYLE = HG.HandStyle(flesh=(185,88,72,255),shade=(137,60,56,255),
    highlight=(225,139,105,255),seam=(132,57,54,255),ink=(54,38,43,255),
    nail=(121,72,63,255),ink_width=1.,palm_lines=False)
FAR_HAND_STYLE = HG.HandStyle(flesh=(152,68,60,255),shade=(116,48,46,255),
    highlight=(187,106,85,255),seam=(112,48,46,255),ink=(54,38,43,255),
    nail=(121,72,63,255),ink_width=1.,palm_lines=False)
HAND_SCALE = .70

ACTOR_METADATA = metadata(TARGET_NAME,'Oni Gatekeeper','Biped','Heavy','bugbear_club',
    ['fantasy','oni','ogre','npc','heavy'],
    'A broad red oni with ivory horns, tusks, wild hair, tiger cloth, prayer beads, rope belt and kanabo.',
    'A heavy club wielder. May be a town resident or a hostile guard. Raises the club, strikes, then recovers.',
    active=.20,recover=.80)
ACTOR_METADATA['animation_bindings']['interaction.talk'] = {'animation':'talk','events':[]}


def horn(shape,poly,line,x,y,side):
    def P(u,v): return (x+side*u,y+v)
    shape(P(-9,2),(P(-12,-8),P(-7,-23),P(4,-29)),
          (P(10,-35),P(15,-39),P(21,-40)),(P(15,-31),P(13,-15),P(10,-7)),
          (P(10,3),P(-3,8),P(-9,2)),fill=HORN,w=1.9)
    shape(P(3,1),(P(6,-10),P(7,-21),P(21,-40)),(P(15,-31),P(13,-15),P(10,-7)),
          (P(10,3),P(6,5),P(3,1)),fill=HORN_D,edge=None)
    line([P(-6,-5),P(-2,-17),P(6,-29),P(16,-36)],HORN_L,2.2)
    for j in range(3): line([P(-7+j*2,-5-j*7),P(8,-1-j*8)],HORN_D,.9)


def head(c,p,view,tilt,expression):
    with c.part('head',p,key=(view,expression),degrees=tilt):
        shape,poly,line,oval=local(c,p)
        # The broad jaw and low brow read independently of the hair silhouette.
        if view == 'front':
            ears=[(-31,-1,-1),(31,-1,1)]; horns=[(-19,-27,-1),(19,-27,1)]
            eyes=[(-15,-9,8.,1),(15,-9,8.,-1)]; nose=(0,4); mouth=(0,21,23)
            outline=(-31,-21); segs=[((-23,-40),(22,-40),(31,-21)),((39,-5),(36,19),(25,28)),((15,40),(-15,40),(-25,28)),((-36,19),(-39,-5),(-31,-21))]
        elif view == 'quarter':
            ears=[(-30,-1,-1),(25,-4,1)]; horns=[(-19,-28,-1),(17,-31,1)]
            eyes=[(-9,-9,9.,1),(22,-11,5.,-1)]; nose=(15,4); mouth=(10,21,21)
            outline=(-30,-21);segs=[((-21,-40),(15,-41),(28,-21)),((34,-14),(30,-2),(36,9)),((42,25),(22,37),(4,36)),((-16,37),(-32,22),(-33,5)),((-37,-5),(-37,-15),(-30,-21))]
        else:
            ears=[(-28,-2,-1)];horns=[(7,-33,-1),(-7,-28,-1)]
            eyes=[(14,-10,8.,1)];nose=(25,3);mouth=(22,22,17)
            outline=(-29,-22);segs=[((-18,-38),(11,-38),(24,-22)),((32,-12),(25,-2),(36,10)),((43,17),(37,25),(26,30)),((12,43),(-15,35),(-25,23)),((-35,12),(-39,-8),(-29,-22))]
        # Large, swept clumps of hair frame the skull, not a helmet border.
        shape((-39,9),((-48,-7),(-44,-26),(-27,-37)),((-25,-49),(-6,-48),(4,-39)),
              ((21,-49),(40,-38),(40,-21)),((50,-8),(46,8),(34,17)),
              ((29,35),(14,40),(0,33)),((-12,47),(-36,31),(-39,9)),fill=HAIR,w=2.4)
        poly([(-37,-22),(-51,-12),(-40,-9),(-53,4),(-40,4),(-49,18),(-31,13),(-32,29),(-17,20),(-17,37),(-5,29)],HAIR,INK,1.5)
        poly([(19,-32),(33,-39),(31,-27),(45,-28),(39,-17),(52,-10),(41,-6),(46,10),(32,5),(32,20)],HAIR,INK,1.5)
        for x,y,d in ears:
            shape((x-d*4,y-8),((x+d*5,y-11),(x+d*16,y-11),(x+d*22,y-16)),
                  ((x+d*17,y-1),(x+d*10,y+11),(x,y+11)),((x-d*7,y+10),(x-d*8,y-2),(x-d*4,y-8)),fill=SKIN,w=1.7)
            poly([(x,y-5),(x+d*13,y-9),(x+d*4,y+6)],SHADE,None)
        # Far horn sits behind the forehead.
        horn(shape,poly,line,*horns[0])
        shape(outline,*segs,fill=SKIN,w=2.1)
        shape((-26,-20),((-19,-29),(-8,-34),(4,-32)),((11,-24),(5,-19),(-4,-15)),((-11,-9),(-21,-11),(-26,-20)),fill=LIGHT,edge=None)
        shape((-28,5),((-16,10),(-12,29),(3,31)),((17,35),(25,28),(29,24)),((15,43),(-17,35),(-25,24)),((-29,20),(-32,9),(-28,5)),fill=SHADE,edge=None)
        # Tousled frontal hair locks and sideburns.
        poly([(-31,-23),(-24,-35),(-14,-40),(-17,-31),(-4,-44),(4,-34),(17,-40),(28,-29),(30,-20),(19,-26),(9,-24),(2,-16),(-4,-26),(-15,-20),(-25,-9)],HAIR,INK,1.5)
        line([(-25,-29),(-12,-34),(-16,-27)],HAIR_L,1.7);line([(1,-35),(5,-29),(1,-25)],HAIR_L,1.5)
        horn(shape,poly,line,*horns[1])
        for x,y,r,d in eyes:
            if expression == 'closed': line([(x-r,y),(x,y+1),(x+r,y)],INK,2.3)
            else:
                # Low brows, visible upper lids, restrained pupil size.
                k=1.5 if expression=='angry' else 0.
                poly([(x-r,y-4-d*2),(x+r,y-3+d*2),(x+r-1,y+2),(x+1,y+5),(x-r+2,y+3)],EYE,INK,1.1)
                oval(x+(1.4 if view!='front' else 0),y+.1,2.9,3.8,GOLD,None)
                oval(x+(1.7 if view!='front' else .2),y+.3,1.65,3.1,PUPIL,None)
                oval(x-.3,y-1.2,.8,.9,'#fff5d8',None)
                poly([(x-r-3,y-8-d*3),(x-2,y-11),(x+r+3,y-7+d*4+k),(x+r+1,y-3+d*2+k),(x-1,y-5),(x-r-3,y-5-d*2)],HAIR,INK,.9)
        nx,ny=nose
        shape((nx-8,ny-10),((nx-3,ny-14),(nx+3,ny-10),(nx+6,ny-5)),
              ((nx+16,ny-2),(nx+14,ny+8),(nx+6,ny+9)),((nx,ny+12),(nx-12,ny+9),(nx-11,ny+3)),
              ((nx-12,ny-2),(nx-9,ny-5),(nx-8,ny-10)),fill=SKIN,w=1.3)
        line([(nx-5,ny-5),(nx-1,ny-7),(nx+6,ny-3)],LIGHT,2.)
        oval(nx+5,ny+6,2.8,1.6,SHADE,None);oval(nx-5,ny+6,2.5,1.3,SHADE,None)
        mx,my,mw=mouth; gap=5 if expression in ('talk','angry') else 1.5
        shape((mx-mw*.7,my),((mx-5,my-3),(mx+5,my-3),(mx+mw*.7,my-1)),
              ((mx+mw*.55,my+gap),(mx-mw*.45,my+gap),(mx-mw*.7,my)),fill=MOUTH,w=1.1)
        # Beard follows the chin, leaving the lower lip and tusk roots exposed.
        shape((mx-12,my+11),((mx-6,my+14),(mx-2,my+12),(mx,my+12)),
              ((mx+5,my+13),(mx+9,my+12),(mx+12,my+10)),
              ((mx+13,my+18),(mx+7,my+21),(mx+1,my+24)),
              ((mx-4,my+21),(mx-10,my+19),(mx-12,my+11)),fill=HAIR,w=1.2)
        # Both tusks grow upward from the lower jaw. In profile only the
        # near tusk is exposed; the far one is occluded by the muzzle.
        tusks = [(-1,mx-mw*.54,my+3,1.)] if view=='side' else [
            (-1,mx-mw*.57,my+3,1.), (1,mx+mw*.57,my+3,.70 if view=='quarter' else 1.)]
        for d,x,y,k in tusks:
            def T(u,v): return x+d*u*k,y+v*k
            shape(T(-4,2),(T(-6,-2),T(-2,-6),T(2,-11)),
                  (T(3,-14),T(4,-17),T(3,-19)),
                  (T(8,-14),T(9,-7),T(6,-1)),
                  (T(4,4),T(0,5),T(-4,2)),fill=TUSK,w=1.1)
            shape(T(3,2),(T(5,-3),T(7,-9),T(3,-19)),
                  (T(8,-14),T(9,-7),T(6,-1)),
                  (T(5,1),T(4,2),T(3,2)),fill=HORN_D,edge=None)
        line([(mx-5,my+8),(mx+2,my+9),(mx+7,my+8)],SHADE,1.2)
        line([(-25,5),(-19,12),(-19,16)],SHADE,1.3)
        # A little earring on each visible ear.
        for x,y,d in ears:
            oval(x+d*7,y+9,4.8,5.7,ROPE,INK,1.3);oval(x+d*7,y+9,2.4,3.2,SHADE,None)


def torso(c,view,opposite):
    with c.part('torso',(0,0),key=(view,opposite)):
        shape,poly,line,oval=local(c,(0,0))
        w={'side':36,'quarter':47,'front':50}[view]
        f=8 if view=='side' else 4 if view=='quarter' else 0
        # Thick neck, broad shoulder girdle, solid belly. No six-pack grid.
        shape((-w,-74),((-w-12,-63),(-w-8,-39),(-w+2,-19)),
              ((-w+6,-8),(-w+1,6),(-w+6,17)),((-16,32),(22,30),(w+2,14)),
              ((w+11,-7),(w+7,-28),(w+7,-44)),((w+12,-68),(w-1,-79),(24,-84)),
              ((17,-87),(18,-94),(12,-99)),((0,-101),(-16,-101),(-19,-91)),
              ((-23,-82),(-w+8,-82),(-w,-74)),fill=SKIN,w=2.5)
        shape((-w,-68),((-w+9,-78),(-18,-78),(f-5,-68)),((f-1,-56),(f-12,-45),(-w+15,-46)),
              ((-w+4,-47),(-w+1,-55),(-w,-68)),fill=LIGHT,edge=None)
        if view!='side':
            shape((f+4,-69),((f+14,-77),(w-4,-78),(w+1,-61)),((w+2,-46),(f+17,-42),(f+6,-49)),((f+2,-55),(f+1,-62),(f+4,-69)),fill=LIGHT,edge=None)
        if view!='side':line([(f,-72),(f-1,-57),(f+1,-48)],SHADE,1.35)
        line([(-w+15,-43),(-w*.43,-40),(f-4,-44)],SHADE,1.35)
        if view!='side':line([(f+4,-44),(w*.47,-40),(w-7,-46)],SHADE,1.35)
        shape((-w+6,-29),((-w+9,-39),(w-11,-42),(w+3,-21)),((w+12,1),(w-7,13),(8,17)),
              ((-18,19),(-w+10,9),(-w+6,-29)),fill='#c26651',edge=None)
        shape((-w+5,6),((-w+17,15),(w-11,19),(w+4,4)),((w+6,13),(w-2,25),(12,26)),
              ((-10,27),(-w+12,24),(-w+5,6)),fill=SHADE,edge=None)
        oval(f+3,-6,2.7,1.9,SHADE,None)
        # The sash lies on the chest surface. The visible part of the
        # front wrap is clipped at the tangent meridian in profile, rather
        # than drawing the front-view diagonal over the side of the body.
        sash(shape,poly,line,view,opposite)
        # Prayer beads hang along a shallow catenary; the side views show
        # only the near arc. The cord is visible in the gaps.
        if view=='front':
            beads=[(math.cos(a)*33,-83+math.sin(a)*25) for a in (math.pi*i/10 for i in range(11))]
        elif view=='quarter':
            beads=[(4+math.cos(a)*30,-83+math.sin(a)*24) for a in (math.pi*i/9 for i in range(10))]
        else:
            beads=[(x,y) for x,y in ((-19,-83),(-10,-79),(0,-74),(10,-69),(20,-66),(29,-67),(35,-72))]
        line(beads,WOOD_D,2.5)
        for x,y in beads:
            oval(x,y,5.5,5.7,WOOD,INK,1.1)
            oval(x-1.5,y-1.9,2.2,1.9,WOOD_L,None)
        waistcloth(shape,poly,line,oval,w,f,view)


def sash(shape,poly,line,view,opposite):
    """Project a cloth band running diagonally around the convex torso."""
    yaw={'front':0.,'quarter':math.pi/4,'side':math.pi/2}[view]
    sign=-1. if opposite else 1.
    limit=math.pi/2-yaw
    # On the far side the fabric disappears at the tangent of the torso.
    # The y-dependent radii follow the rib cage and rounded belly.
    def surface(t,offset):
        y=-79+86*t
        phi=sign*(-1.03+2.01*t)+offset
        phi=min(limit,max(-math.pi/2-yaw,phi))
        rx=47.-5.*t+4.*math.sin(math.pi*t)
        rz=28.+11.*math.sin(math.pi*t*.85)
        x=rx*math.sin(phi)*math.cos(yaw)+rz*math.cos(phi)*math.sin(yaw)
        return x,y
    def visible(t,lo,hi):
        a=sign*(-1.03+2.01*t)
        return a+lo<limit and a+hi>-math.pi/2-yaw
    ts=[i/80 for i in range(81)]
    # Only trace edges where cloth actually has visible width; otherwise
    # the collapsed back-facing strip would ink a stray line on the belly.
    ts=[t for t in ts if visible(t,-.24,.24)]
    left=[surface(t,-.24) for t in ts]
    right=[surface(t,.24) for t in ts]
    # Vanishing width at the tangent prevents fabric from floating beyond
    # the silhouette. The borders and stripe share this same projection.
    poly(left+right[::-1],PURPLE,INK,1.3)
    inner=[surface(t,-.15) for t in ts]
    poly(left+inner[::-1],'#573e70',None)
    ht=[t for t in ts if visible(t,.13,.185)]
    hi=[surface(t,.13) for t in ht]
    hi2=[surface(t,.185) for t in ht]
    if len(hi)>1:poly(hi+hi2[::-1],PURPLE_L,None)


def waistcloth(shape,poly,line,oval,w,f,view):
    # The pants seat overlaps the leg roots, but its lower edge is kept
    # inside the hide wrap. A softer hem avoids a row of little pennants.
    shape((-w+7,6),((-w+8,1),(w-7,1),(w+1,7)),
          ((w+7,18),(w+6,31),(w+1,40)),
          ((w-7,45),(10,43),(0,34)),((-12,43),(-w+4,44),(-w,34)),
          ((-w-4,23),(-w+1,12),(-w+7,6)),fill=CLOTH,w=1.9)
    l,r=-w+3,w+2
    # A continuous curved skin, broad enough to show its actual weight.
    # Its asymmetrical hem follows the wrap; the fur edge is not a fringe
    # of disconnected triangles.
    shape((l,8),((l+17,12),(r-15,10),(r,6)),
          ((r+5,14),(r+7,23),(r+5,29)),
          ((r-3,34),(r-8,29),(r-13,37)),
          ((r-24,43),(r-30,42),(r-35,46)),
          ((r-45,43),(l+20,42),(l+13,35)),
          ((l+6,37),(l,29),(l-5,29)),
          ((l-6,20),(l-3,13),(l,8)),fill=TIGER,w=1.8)
    shape((l-2,20),((l+12,28),(f-12,32),(f+3,33)),
          ((r-16,32),(r-3,27),(r+5,23)),
          ((r+6,27),(r+5,29),(r+5,29)),
          ((r-3,34),(r-8,29),(r-13,37)),
          ((r-24,43),(r-30,42),(r-35,46)),
          ((r-45,43),(l+20,42),(l+13,35)),
          ((l+6,37),(l,29),(l-5,29)),
          ((l-5,25),(l-4,22),(l-2,20)),fill=TIGER_D,edge=None)
    # Curved, tapered stripes: broad roots hidden beneath the rope.
    for t in (.09,.30,.53,.76,.93):
        x=l+(r-l)*t
        k=.74 if view=='side' else 1.
        shape((x-5*k,11),((x+2*k,13),(x+8*k,12),(x+7*k,17)),
              ((x+5*k,24),(x-3*k,29),(x-8*k,31)),
              ((x-3*k,24),(x+1*k,18),(x-5*k,11)),fill=STRIPE,edge=None)
    # Belt centerline and each twist use the same curve. Rope is a single
    # material band, not a flat yellow bar with floating diagonal marks.
    def center(t):
        return l+(r-l)*t, 6+6.5*math.sin(math.pi*t)-1.5*t
    belt=[center(i/36) for i in range(37)]
    line(belt,INK,11.6);line(belt,ROPE,8.8)
    line([(x,y+2.6) for x,y in belt],ROPE_D,2.5)
    line([(x,y-2.7) for x,y in belt],ROPE_L,1.7)
    for i in range(1,19 if view!='side' else 13):
        t=i/(19 if view!='side' else 13);x,y=center(t)
        line([(x-2.5,y-3.2),(x+.5,y-.2),(x+2.5,y+3.1)],ROPE_D,1.0)
    # A compact loop knot and paired, tapered tassels hang from the rope.
    kx=f if view!='side' else f+14
    ky=center((kx-l)/(r-l))[1]
    for d in (-1,1):
        oval(kx+d*7,ky+1,8.2,5.2,ROPE,INK,1.2,angle=d*23)
        line([(kx+d*4,ky-2),(kx+d*10,ky),(kx+d*12,ky+2)],ROPE_L,1.4)
        line([(kx+d*2,ky+4),(kx+d*5,ky+13),(kx+d*8,ky+19)],INK,6.3)
        line([(kx+d*2,ky+4),(kx+d*5,ky+13),(kx+d*8,ky+19)],ROPE,4.6)
        x=kx+d*8;y=ky+17
        shape((x-3,y),((x-2,y-2),(x+2,y-2),(x+3,y)),
              ((x+3,y+4),(x+6,y+9),(x+5,y+12)),
              ((x+2,y+13),(x-3,y+13),(x-5,y+11)),
              ((x-4,y+6),(x-3,y+3),(x-3,y)),fill=ROPE,w=1.)
        line([(x-3,y+1),(x+3,y+1)],ROPE_D,1.8)
        for u in (-2,0,2):line([(x+u,y+3),(x+u*1.7,y+10)],ROPE_D,.85)
    oval(kx,ky+2,5.8,5.2,ROPE,INK,1.1,angle=-25)
    line([(kx-3,ky),(kx+1,ky-1),(kx+3,ky+2)],ROPE_L,1.4)


def wrapped(c,name,at,angle,wide,narrow,length):
    with c.part(name,at,key=(wide,narrow,length),degrees=angle):
        shape,poly,line,oval=local(c,at)
        poly([(-wide,-length),(wide,-length),(narrow,1),(-narrow,1)],WRAP,INK,1.4)
        poly([(wide*.40,-length),(wide,-length),(narrow,1),(narrow*.39,1)],WRAP_D,None)
        for y in (-length*.82,-length*.58,-length*.34,-length*.10):
            r=wide+(narrow-wide)*(1+y/length)
            line([(-r+1,y+1),(r-1,y-2)],WRAP_D,1.4)
            line([(-r+2,y-1),(r*.25,y-3)],WRAP_L,1.1)


def foot(c,name,ankle,view,far,lift,dead):
    with c.part(name,ankle,key=(view,far),degrees=-c.pitch*(1-dead)-min(12,lift)):
        shape,poly,line,oval=local(c,ankle)
        s=SKIN if not far else FAR
        if view=='front':
            shape((-14,-8),((-18,-4),(-19,4),(-17,8)),
                  ((-12,12),(12,12),(17,8)),((19,4),(18,-4),(14,-8)),
                  ((7,-12),(-7,-12),(-14,-8)),fill=ROPE_D,w=1.7)
            shape((-13,-8),((-16,-4),(-17,3),(-15,5)),
                  ((-9,8),(9,8),(15,5)),((17,3),(16,-4),(13,-8)),
                  ((5,-11),(-5,-11),(-13,-8)),fill=s,w=1.3)
            for x in (-9,-3,3,9):line([(x,2),(x,6)],SHADE,1.)
            line([(-15,7),(-7,9),(7,9),(15,7)],ROPE_L,1.6)
            line([(-14,4),(0,-4),(14,4)],INK,4.2)
            line([(-14,4),(0,-4),(14,4)],ROPE,2.8)
            return
        w=13; toe=23 if view=='quarter' else 30
        shape((-w,-8),((-w-2,-1),(-w-5,4),(-w-4,7)),((-w-4,11),(toe,11),(toe+2,7)),
              ((toe+6,1),(toe-3,-2),(9,-5)),((5,-10),(-5,-13),(-w,-8)),fill=ROPE_D,w=1.8)
        shape((-w,-8),((-w-2,-2),(-w-1,3),(-w,5)),((-3,8),(toe-2,8),(toe+1,4)),
              ((toe+4,-2),(toe-6,-6),(8,-8)),((4,-12),(-6,-13),(-w,-8)),fill=s,w=1.5)
        for y in (0,3,5):line([(toe-7,y-1),(toe,y)],SHADE,.9)
        line([(-w-3,8),(toe+1,8)],ROPE_L,1.6)
        # The straps form a V over the instep and join the sole.
        line([(-w,4),(3,-4),(toe*.74,4)],INK,4.2);line([(-w,4),(3,-4),(toe*.74,4)],ROPE,2.8)
        line([(-w,-3),(-3,-5),(9,-2)],ROPE_L,2.3)


def club(c,placement):
    with c.part(placement.name,placement.at,key='kanabo'):
        shape,poly,line,oval=local(c,placement.at)
        # Grip centered on the handgen contact point; the shaft grows away from it.
        shape((-23,-5),((-27,-4),(-27,4),(-23,5)),((3,5),(11,5),(23,8)),
              ((46,13),(79,17),(99,17)),((110,15),(110,-15),(99,-17)),
              ((72,-17),(42,-12),(23,-8)),((11,-5),(3,-5),(-23,-5)),fill=WOOD,w=2.3)
        shape((24,-5),((54,-12),(84,-14),(99,-12)),((105,-8),(104,-4),(100,-3)),((73,-5),(42,-3),(24,-5)),fill=WOOD_L,edge=None)
        shape((22,5),((51,6),(80,10),(104,9)),((104,14),(101,17),(96,16)),((66,15),(39,11),(22,5)),fill=WOOD_D,edge=None)
        for x in (-20,-14,-8,-2,4,10):line([(x,-5),(x+3,5)],WRAP_D,2.)
        for x,r in ((20,9),(99,17)):
            poly([(x-3,-r),(x+3,-r),(x+3,r),(x-3,r)],IRON,INK,1.4)
            line([(x-1,-r+2),(x-1,r-2)],IRON_L,1.4)
        for x,r in ((34,10),(52,13),(72,15),(89,16)):
            for d in (-1,1):
                poly([(x-4,d*(r-2)),(x,d*(r+6)),(x+5,d*(r-2))],IRON,INK,1.1)
                line([(x-3,d*(r-1)),(x,d*(r+4))],IRON_L,1.)
            poly([(x-4,-3),(x, -7),(x+5,-3),(x,3)],IRON,INK,1.)
            line([(x-3,-3),(x,-6),(x+2,-4)],IRON_L,1.)
        oval(-24,0,4,7,IRON,INK,1.4)


@lru_cache(maxsize=4)
def hand_geometry(mirrored,weapon):
    """Use the shared contact solver for the fixed-radius wooden handle."""
    spec=HG.SPECS['broad'].scaled(.94,1.40)
    if mirrored:spec=spec.mirrored()
    if weapon:
        pose,rod=HG.grip(spec,5./HAND_SCALE)
        return HG.HandGeometry(spec,pose),rod.centre
    pose=HG.HandPose((.33,.39,.43,.48),.35,spread=.13)
    return HG.HandGeometry(spec,pose),None


def arm_joints(shoulder,goal,view,far,weapon):
    """Choose the anatomical elbow branch in the canonical rightward view."""
    if view=='side':
        # For a forward grip the elbow stays below and behind the wrist.
        # Use the same rearward elbow branch for the relaxed arm.
        bend=-1
    else:
        # In front/quarter views the positive-x arm bends out to the right.
        bend=1 if shoulder[0]>0 else -1
    return two_bone_ik_points(shoulder,goal,*ARMS,bend=bend,extension_margin=.2)


def arm(c,identity,shoulder,goal,view,far,opposite,weapon,club_angle):
    label=identity+'_arm'
    # Outward elbows in the front, rearward elbows in profile.
    elbow,wrist=arm_joints(shoulder,goal,view,far,weapon)
    base,light=(FAR,FAR_L) if far else (SKIN,LIGHT)
    bone(c,label+'_lower',elbow,wrist,15.5,10.2,base,light,INK,bulk=1.25)
    bone(c,label+'_upper',shoulder,elbow,21.5,15.5,base,light,INK,bulk=1.36)
    # Rounded deltoid fills the shoulder root; it follows the upper bone.
    angle=direction_degrees(shoulder,elbow)-90
    with c.part(label+'_deltoid',shoulder,key=far,degrees=angle):
        shape,poly,line,oval=local(c,shoulder)
        shape((-17,15),((-23,3),(-18,-12),(-6,-15)),((9,-19),(20,-9),(20,5)),
              ((19,13),(13,20),(7,22)),((-4,25),(-14,22),(-17,15)),fill=base,edge=None)
        shape((-15,8),((-18,-1),(-10,-11),(0,-11)),((6,-11),(11,-8),(12,-4)),
              ((5,-6),(-2,-4),(-7,4)),((-9,8),(-12,10),(-15,8)),fill=light,edge=None)
    fore_angle=direction_degrees(elbow,wrist)
    wrapped(c,label+'_wrap',wrist,fore_angle-90,15.,10.4,23.)
    palm_angle=club_angle+90 if weapon else fore_angle
    # Match the handgen's wrist and palm plane to the physical side.
    roll=165. if not far else 30.
    if view=='front':roll=100. if identity=='right' else 260.
    geo,contact=hand_geometry((identity=='left') != opposite,weapon)
    hand=c.bind(label+'_hand',wrist,degrees=palm_angle,parent=label+'_lower')
    if weapon:
        offset=HG.Camera((0.,0.),0,roll,scale=HAND_SCALE).project(contact)
        club(c,c.attach('kanabo',hand.name,offset=offset,degrees=-90.))
    with c.part(hand.name,hand.at,key=(identity,far,view,opposite,weapon)):
        if not c.cached:
            drawing=HG.paint_hand(geo,HG.Camera(c.center,0,roll,scale=HAND_SCALE),c.local_size,FAR_HAND_STYLE if far else HAND_STYLE,c.s,wrist='none')
            c.local.image.alpha_composite(drawing.image)


def leg(c,identity,hip,goal,view,far,lift,dead):
    label=identity+'_leg'
    knee,ankle=two_bone_ik_points(hip,goal,*LEGS,bend=(-1 if identity=='right' else 1) if view=='front' else 1,extension_margin=.15)
    bone(c,label+'_lower',knee,ankle,16.,11.2,FAR if far else SKIN,FAR_L if far else LIGHT,INK,bulk=1.16)
    bone(c,label+'_upper',hip,knee,23.,16.,CLOTH_D if far else CLOTH,CLOTH_L,INK,bulk=1.25)
    wrapped(c,label+'_wrap',ankle,direction_degrees(knee,ankle)-90,15.,12.,25.)
    foot(c,label+'_foot',ankle,view,far,lift,dead)


def paint(view,anim,t,opposite=False):
    cyc=math.tau*t
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    load=track(t,[(0,0),(.72,1),(1,1)]) if anim=='windup' else 0.
    strike=track(t,[(0,0),(.105,1),(.20,1),(.42,.70),(1,0)]) if anim=='attack_side' else 0.
    hurt=math.sin(math.pi*t) if anim=='hit' else 0.
    notice=math.sin(math.pi*t*.8) if anim=='notice' else 0.
    dead=1. if anim=='death_idle' else track(t,[(0,0),(.4,.3),(.9,1),(1,1)]) if anim=='death' else 0.
    pitch=(9 if anim=='run' else 3 if gait else 0)-10*load+17*strike-16*hurt+83*dead
    if anim=='attack_side':pitch=track(t,[(0,-10),(.105,17),(.20,20),(.42,23),(1,0)])
    if view!='side':pitch=0.
    bob=(1.7*math.cos(2*cyc) if gait else 1.0*math.sin(cyc))+7*load+6*strike+25*dead
    if anim=='attack_side':bob=track(t,[(0,7),(.105,6),(.20,6),(1,0)])
    c=ImpScene(TARGET_NAME,FRAME_SIZE,(ORIGIN[0],ORIGIN[1]+bob),pitch)
    near,far=('left','right') if opposite else ('right','left')
    if view=='front':near,far='right','left'
    if view=='side':hips=[(9,7),(-13,8)];shoulders=[(22,-72),(-15,-73)];feet=[(16,96),(-18,96)]
    elif view=='quarter':hips=[(21,8),(-23,8)];shoulders=[(36,-73),(-39,-72)];feet=[(32,96),(-31,96)]
    else:hips=[(24,8),(-24,8)];shoulders=[(45,-73),(-45,-73)];feet=[(34,96),(-34,96)]
    ids=(far,near)
    def draw_leg(j):
        x,y=feet[j]; lift=0.
        if gait:
            dx,lift=gait.foot_offset(t,j*.5);x+=dx;y-=lift
        if dead:x+=22*dead*(1 if j else -1);y-=8*dead
        else:x,y=rot((x,y-bob),-pitch)
        leg(c,ids[j],hips[j],(x,y),view,j==0 and view!='front',lift,dead)
    def draw_arm(j):
        identity=ids[j];weapon=identity=='right';sx,sy=shoulders[j]
        if view=='side':
            gx,gy=(31,-15) if weapon else (-27 if j else 18,0)
            if gait and not weapon:gx+=18*math.sin(cyc+j*math.pi)
            if weapon:
                if anim=='windup':gx,gy=31-58*load,-15-81*load
                elif anim=='attack_side':
                    gx=track(t,[(0,-27),(.055,31),(.105,71),(.20,67),(.42,45),(1,31)])
                    gy=track(t,[(0,-96),(.055,-106),(.105,-44),(.20,-27),(.42,-21),(1,-15)])
                else:gx+=4*math.sin(cyc) if gait else 0
        else:
            gx,gy=(sx*1.5,1)
            if weapon:gx=sx*1.35;gy=-21
        gx-=9*hurt;gy+=12*dead
        if anim=='talk' and not weapon:
            gx+=12*math.sin(cyc);gy-=14*max(0,math.sin(cyc))
        a=-63. if view=='side' else (-125. if j else -55.)
        if view=='front':a=-115.
        if anim=='windup':a=-63-86*load
        elif anim=='attack_side':a=track(t,[(0,-149),(.055,-82),(.105,-5),(.20,18),(.42,38),(1,-63)])
        if dead:a+=65*dead
        arm(c,identity,(sx,sy),(gx,gy),view,j==0 and view!='front',opposite,weapon,a)
    draw_leg(0);draw_leg(1)
    if view!='front':draw_arm(0)
    torso(c,view,opposite)
    if view=='front':draw_arm(0)
    draw_arm(1)
    expression='closed' if hurt>.5 or dead>.5 or (anim=='idle' and .7<t<.87) else 'angry' if load>.3 or strike>.3 else 'talk' if anim=='talk' and math.sin(cyc*2)>0 else 'neutral'
    head(c,(5 if view=='side' else 2 if view=='quarter' else 0,-107),view,-5*notice+6*strike-10*hurt,expression)
    return finish(c,GROUND,dead)


PARENTS={'head':'torso','kanabo':'right_arm_hand'}
for side in ('left','right'):
    for limb,end in (('arm','hand'),('leg','foot')):
        name=side+'_'+limb
        PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',
                        name+'_wrap':name+'_lower',name+'_'+end:name+'_lower'})
    PARENTS[side+'_arm_deltoid']=side+'_arm_upper'


def render_frame(row,i,n):
    opposite=row.endswith('~mirrored');anim=row.removesuffix('~mirrored')
    if anim=='turnaround':
        j=4-i if opposite else i
        if j==2:return paint('front','idle',0.)
        other=j<2;view='quarter' if j in (1,3) else 'side'
        im=paint(view,'idle',0.,other)
        return rigdoc.mirrored_canvas(im) if other else im
    im=paint('side',anim,phase(i,n,anim in LOOPS),opposite)
    return rigdoc.mirrored_canvas(im) if opposite else im


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={a:a for a,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        pose_bodies='authored',sits_on_ground=True,parts=True,frame_transform_out=transform,
        track_parents=PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
        tween_rows=TWEENS,track_parents=PARENTS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
