"""PVN sea serpent: a limbed sea dragon, with a traveling body wave.

The normal and ignited poses share anatomy. Fire is local to the crest,
back and fluke; it is not an alternative flattened body. Flight permissions,
ignition state changes, collision and damaging breath are game-owned.
"""
from __future__ import annotations

from itertools import chain
import math
import sys
from pathlib import Path

from ...authoring.rig import add, sub, rotate_point as rot, smooth_track as track, frame_phase as phase
from ...authoring.common_draw import draw_curve, stroke_curve
from ...authoring.part_scene import PartScene
from ._rat_parts import limb_segment
from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

from ._serpentine_contours import fixed_length_x_chain

TARGET_NAME = 'sea_serpent'
FRAME_SIZE = (560, 320)
GROUND = 257.
BODY_BOX = (136, 115, 424, 258)
ROWS = [('idle', 12, 110), ('walk', 12, 90), ('run', 12, 65),
        ('swim_idle', 12, 100), ('swim', 16, 70), ('ignite', 12, 80),
        ('fly_idle', 12, 90), ('fly', 16, 70), ('extinguish', 10, 80),
        ('brain_windup', 10, 70), ('attack_side', 16, 75), ('shoot', 14, 75),
        ('fire_breath', 14, 75), ('dive', 12, 65), ('jump', 8, 75),
        ('fall', 8, 80), ('notice', 6, 85), ('hit', 6, 80),
        ('death', 12, 100), ('death_idle', 1, 200), ('turnaround', 5, 100),
        ('ignited_turnaround', 5, 100)]
LOOPS = {'idle','walk','run','swim_idle','swim','fly_idle','fly','fall','death_idle'}
TWEENS = ['idle','walk','run','swim_idle','swim','fly_idle','fly','fall']
SPIT_RELEASE = 4
TRAITS = ['pvn','pirate','beast','aquatic','amphibious','serpent','fire','no_hands']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Sea Serpent'},
    'body': {'body_plan': 'Serpentine', 'body_kind': 'Snake', 'mass_class': 'Heavy',
             'locomotion_hint': 'Slither', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'crawl': True, 'jump': True,
                                  'swim': True, 'fly': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {k: {'animation': a, 'events': []} for k,a in (
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.swim','swim'),('locomotion.fly','fly'),('locomotion.jump','jump'),
        ('locomotion.fall','fall'),('locomotion.turnaround','turnaround'),
        ('action.melee.primary','attack_side'),('action.ranged.primary','shoot'),
        ('action.special.dive','dive'),('combat.hurt','hit'),('combat.death','death'))},
    'tags': TRAITS,
    'authoring_description': 'Long blue sea dragon with cream belly scutes, teal fins, ivory horns, whiskers and two clawed forelimbs. Its fins and crest ignite to enable wingless flight.',
    'gameplay_description': 'Crawls on land, undulates in water and flies while ignited. Ignite/extinguish and fire breath clips are visual authoring; game logic must select modes and gate flight.',
}
INK = '#203546'; BLUE = '#32658a'; DARK = '#294b70'; LIGHT = '#528eaa'; DEEP = '#263f62'
BELLY = '#e3d6ad'; BELLY_D = '#b6a78d'; BELLY_L = '#f6eac9'
FIN = '#509c9e'; FIN_D = '#2f707d'; FIN_L = '#90cdb2'; FIN_PALE = '#d6e7b6'
HORN = '#eadab3'; HORN_D = '#b9a689'; GOLD = '#d79b4e'; EYE = '#f6bb54'
MOUTH = '#572b3c'; TONGUE = '#bd6670'
LENGTHS = (28,28,29,29,29,29,28,27,25,23,21,19)
RADII = (18,21,24,24,23,22,20,17,14,11,8.5,6,4.4)
N = len(LENGTHS)


def curve(c, start, *segments, fill, edge=INK, w=1.5):
    draw_curve(c, (start, *chain.from_iterable(segments)), fill, edge, w, samples=12)


def stroke(c,start,*segments,color,width=1.2):
    stroke_curve(c, (start, *chain.from_iterable(segments)), color, width, samples=12)


def angle(a,b):
    # Local +x points toward the head, so the ventral side is local +y.
    dx,dy=sub(a,b)
    return math.degrees(math.atan2(dy,dx))


def segment(c,j,a,b,r0,r1,view):
    """Rigid overlapping tapered rasters, with open join edges and scutes.

    No circular 'bead' outline at a joint. Outer edges overlap and the ventral
    band is part of the segment so it follows the local body orientation.
    """
    L=round(math.dist(a,b),1)
    r0,r1=round(r0,1),round(r1,1)
    with c.part(f'body_{j}',key=('segment',j,L,r0,r1,view)):
        # Overlap neighboring bones in their own frames. The caps are hidden
        # by the preceding segment, never painted with transverse outlines.
        e0=min(r0*.72,12);e1=min(r1*.78,12)
        top=[(-L-e1,-r1*.66),(-L,-r1),(-L*.48,-(r0+r1)*.51),(0,-r0),(e0,-r0*.66)]
        bot=[(-L-e1,r1*.60),(-L,r1),(-L*.48,(r0+r1)*.51),(0,r0),(e0,r0*.60)]
        c.poly(top+bot[::-1],BLUE,None)
        c.poly([top[0],top[1],top[2],top[3],top[4],(e0,-r0*.25),(0,-r0*.48),(-L*.48,-(r0+r1)*.32),(-L,-r1*.46),(-L-e1,-r1*.23)],DARK,None)
        sc=[(-L-e1,r1*.20),(-L,r1*.37),(-L*.48,(r0+r1)*.19),(0,r0*.37),(e0,r0*.23)]
        c.poly(sc+bot[::-1],BELLY,None)
        c.poly([(-L-e1,r1*.50),(-L,r1*.78),(-L*.48,(r0+r1)*.41),(0,r0*.78),(e0,r0*.51)]+bot[::-1],BELLY_D,None)
        c.line(top[1:4],INK,1.65);c.line(bot[1:4],INK,1.55)
        c.line(sc[1:4],DEEP,.9)
        # Scales staggered across the visible flank, avoiding artificial
        # rings around every body bone. Larger plates toward the shoulders.
        for row,rel in enumerate((-.68,-.25,.12)):
            for q in range(2):
                x=-L+5+q*L*.48+(row%2)*3
                if x>-3:continue
                r=r1+(r0-r1)*(x+L)/L
                y=rel*r;w=min(8.0,L*.29);h=max(2.,r*.25)
                stroke(c,(x-w*.4,y-h),((x+w*.65,y-h),(x+w*.80,y),(x+w*.1,y+h)),
                       ((x-w*.25,y+h),(x-w*.45,y+h*.8),(x-w*.65,y+h*.62)),color=LIGHT if row else '#487ba0',width=.85)
        # Two belly plate divisions, pale bevel and dark edge.
        for x in (-L*.73,-L*.22):
            r=r1+(r0-r1)*(x+L)/L
            stroke(c,(x,r*.37),((x+2,r*.53),(x+2,r*.82),(x-1,r*.96)),color=BELLY_D,width=1.15)
            c.line([(x+2,r*.45),(x+4,r*.62)],BELLY_L,.85)


def sail(c,name,j,r):
    """Swept fin with scalloped membrane, branching rays and a pale margin."""
    h=16+r*.72+(j%3)*3; w=25+r*.32
    with c.part(name,key=('sail',j,round(r,1))):
        curve(c,(8,4),((7,-h*.6),(-w*.12,-h*.91),(-w*.68,-h)),
              ((-w*.43,-h*.76),(-w*.24,-h*.39),(-w*.45,-h*.25)),
              ((-w*.66,-h*.51),(-w*.86,-h*.50),(-w,-h*.43)),
              ((-w*.73,-h*.23),(-w*.75,-3),(-w*.75,5)),
              ((-w*.4,8),(1,6),(8,4)),fill=FIN)
        curve(c,(6,0),((0,-h*.5),(-w*.23,-h*.7),(-w*.59,-h*.93)),
              ((-w*.30,-h*.48),(-w*.08,-h*.24),(-2,2)),
              ((1,3),(4,2),(6,0)),fill=FIN_L,edge=None)
        for u,v in ((-.68,-1),(-.45,-.25),(-1,-.43)):
            stroke(c,(3,1),((-w*.10,h*v*.35),(w*u*.6,h*v*.65),(w*u,h*v)),color=FIN_D,width=1.)
        stroke(c,(5,-2),((2,-h*.48),(-w*.18,-h*.7),(-w*.58,-h*.92)),color=FIN_PALE,width=1.3)


def fluke(c,at,d,view='side'):
    with c.part('fluke',key=('fluke',view),at=at,degrees=d,parent=f'body_{N-1}'):
        curve(c,(6,-4),((-8,-7),(-10,-27),(-40,-43)),
              ((-32,-27),(-46,-23),(-57,-17)),
              ((-43,-15),(-37,-9),(-48,-2)),
              ((-62,6),(-40,17),(-46,34)),
              ((-21,29),(-15,13),(6,4)),
              ((8,0),(8,-2),(6,-4)),fill=FIN)
        curve(c,(0,-1),((-15,-8),(-16,-23),(-36,-36)),
              ((-31,-22),(-36,-15),(-45,-13)),
              ((-28,-8),(-24,0),(-37,19)),
              ((-21,15),(-10,4),(0,-1)),fill=FIN_L,edge=None)
        for x,y in ((-40,-43),(-57,-17),(-48,-2),(-46,34)):
            stroke(c,(3,0),((-16,y*.12),(x*.55,y*.78),(x,y)),color=FIN_D,width=1.35)
        stroke(c,(-12,-7),((-24,-11),(-33,-16),(-26,-22)),((-17,-26),(-13,-15),(-22,-15)),color=FIN_PALE,width=2.2)


def horn(c,name,far=False,sign=1):
    with c.part(name,key=('horn',far,sign)):
        def P(x,y):return (sign*x,y)
        curve(c,P(-7,5),(P(-12,-4),P(-22,-16),P(-25,-35)),
              (P(-26,-43),P(-22,-47),P(-18,-42)),
              (P(-18,-29),P(-13,-21),P(-4,-17)),
              (P(-7,-28),P(-2,-31),P(0,-25)),
              (P(0,-18),P(3,-13),P(8,-9)),
              (P(15,0),P(3,8),P(-7,5)),fill=HORN_D if far else HORN)
        stroke(c,P(-8,0),(P(-15,-10),P(-22,-25),P(-23,-38)),color=BELLY_L,width=1.6)


def cheek_fin(c,name,front_side=0,far=False):
    # Paired gill fans. Front and quarter use independently authored rays;
    # they are not a squeezed copy of the profile skull.
    s=front_side or -1
    with c.part(name,key=('cheek',s,far,front_side)):
        def P(x,y):return (s*x,y)
        curve(c,P(-4,-10),(P(17,-27),P(28,-21),P(47,-32)),
              (P(39,-14),P(36,-10),P(49,-5)),
              (P(36,2),P(34,9),P(40,22)),
              (P(20,19),P(7,12),P(-5,9)),
              (P(-10,1),P(-9,-3),P(-4,-10)),fill=FIN_D if far else FIN)
        curve(c,P(1,-7),(P(18,-19),P(28,-21),P(42,-28)),
              (P(30,-12),P(23,-6),P(35,13)),
              (P(19,9),P(8,4),P(1,-7)),fill=FIN_L,edge=None)
        for x,y in ((47,-32),(49,-5),(40,22)):
            stroke(c,P(0,0),(P(x*.35,y*.28),P(x*.72,y*.64),P(x,y)),color=FIN_D,width=1.2)


def whisker(c,name,side=1):
    with c.part(name,key=('whisker',side)):
        def P(x,y):return (x*side,y)
        stroke(c,P(0,0),(P(15,-3),P(31,5),P(27,21)),
               (P(25,35),P(10,40),P(7,31)),color=INK,width=2.8)
        stroke(c,P(0,0),(P(15,-3),P(31,5),P(27,21)),
               (P(25,35),P(10,40),P(7,31)),color=HORN,width=1.5)


def head(c,at,d,view,jaw,blink,wiggle):
    c.bind('head', at, degrees=d, parent='body_0')
    if view=='front':
        for s in (-1,1):
            gill, horn_name = f'gill_{s}', f'horn_{s}'
            c.attach(gill, 'head', offset=(s*18, -2))
            c.attach(horn_name, 'head', offset=(s*13, -21), degrees=s*8)
            cheek_fin(c, gill, front_side=s)
            horn(c, horn_name, sign=-s)
        c.attach('jaw', 'head', offset=(0, 17))
        with c.part('jaw',key=('jaw','front',jaw>16)):
            curve(c,(-20,-4),((-20,10),(-9,18),(0,20)),((9,18),(20,10),(20,-4)),((9,-9),(-9,-9),(-20,-4)),fill=BELLY)
            if jaw>16:c.oval((0,3),13,7,MOUTH,INK,1.1)
        with c.part('head',key=('head','front',blink)):
            curve(c,(-26,-11),((-28,-32),(-15,-38),(0,-36)),((15,-38),(28,-32),(26,-11)),((35,2),(25,16),(14,20)),((6,26),(-6,26),(-14,20)),((-25,16),(-35,2),(-26,-11)),fill=BLUE)
            c.poly([(-24,-12),(-16,-29),(0,-21),(16,-29),(24,-12),(12,-9),(0,-16),(-12,-9)],LIGHT,None)
            for s in (-1,1):
                c.poly([(s*26,-5),(s*15,-10),(s*6,-3),(s*16,4)],DEEP,INK,1.2)
                if not blink:
                    c.oval((s*15,-2),8,4.5,EYE,INK,.9,angle=s*-19)
                    c.oval((s*15,-2),1.6,4.1,INK,None)
                    c.disk((s*15-1,-4),1.0,BELLY_L,None)
                c.poly([(s*25,2),(s*17,7),(s*22,12),(s*9,14)],FIN_L,None)
            curve(c,(-16,8),((-9,0),(-7,1),(0,5)),((7,1),(9,0),(16,8)),((22,13),(13,22),(0,23)),((-13,22),(-22,13),(-16,8)),fill=BELLY_L)
            c.oval((-8,9),3,1.8,DEEP,None);c.oval((8,9),3,1.8,DEEP,None)
            c.line([(-14,18),(-5,16),(5,16),(14,18)],INK,1.35)
            for s in (-1,1):c.poly([(s*13,18),(s*18,15),(s*16,24)],BELLY_L,INK,.8)
            c.poly([(-5,-33),(0,-49),(5,-33),(0,-22)],FIN,INK,1.2)
        for s in (-1,1):
            name = f'whisker_{s}'
            c.attach(name, 'head', offset=(s*14, 13), degrees=s*wiggle)
            whisker(c, name, s)
        return
    q=view=='quarter'
    # A separately drawn quarter skull with both brow ridges, a broad nose,
    # and an offset far eye. The profile has one visible eye and long muzzle.
    c.attach('gill_far', 'head', offset=(-12, -6), degrees=-14)
    c.attach('horn_far', 'head', offset=(4, -24), degrees=26)
    c.attach('horn_near', 'head', offset=(-17, -20), degrees=9)
    c.attach('jaw', 'head', offset=(5, 9), degrees=jaw)
    cheek_fin(c, 'gill_far', far=True)
    horn(c, 'horn_far', far=True)
    horn(c, 'horn_near')
    with c.part('jaw',key=('jaw',view)):
        end=30 if q else 42
        curve(c,(-15,-3),((-8,-7),(end-7,-4),(end,0)),
              ((end+2,8),(end-9,15),(end-19,16)),
              ((2,20),(-17,12),(-15,-3)),fill=BELLY)
        c.poly([(-7,-2),(end-3,0),(end-10,5),(3,8)],MOUTH,None)
        for x in (10,23,end-5):c.poly([(x-2,3),(x+3,2),(x, -3)],BELLY_L,INK,.65)
        stroke(c,(-9,8),((0,13),(end-10,12),(end-4,6)),color=BELLY_L,width=1.5)
    with c.part('head',key=('head',view,blink)):
        end=35 if q else 49
        curve(c,(-25,11),((-31,-7),(-25,-26),(-10,-31)),
              ((5,-33),(16,-22),(20,-16)),((end-12,-15),(end-3,-12),(end,-6)),
              ((end+5,1),(end,8),(end-8,10)),((18,15),(-6,16),(-25,11)),fill=BLUE,w=1.9)
        curve(c,(-24,-7),((-19,-29),(-4,-29),(11,-22)),((14,-18),(20,-17),(23,-14)),((9,-19),(-3,-13),(-6,-6)),((-11,-3),(-17,-2),(-24,-7)),fill=LIGHT,edge=None)
        # Angular eyebrows, thick upper lip, two nostrils in three-quarter.
        if q:
            c.poly([(13,-17),(24,-18),(30,-10),(20,-5)],DEEP,INK,1.2)
            if not blink:c.oval((22,-11),6,3.6,EYE,INK,.85,angle=18);c.oval((23,-11),1.4,3.1,INK,None)
        c.poly([(-14,-14),(-3,-19),(15,-12),(5,-3),(-9,-4)],DEEP,INK,1.1)
        if not blink:
            c.oval((0,-10),9,4.6,EYE,INK,1.,angle=13)
            c.oval((2,-11),1.9,5.,INK,None,angle=-8);c.disk((-1,-13),1.2,BELLY_L,None)
        c.poly([(-15,-19),(-4,-22),(17,-13),(11,-11),(-3,-16),(-12,-15)],DARK,INK,1.)
        curve(c,(-9,3),((1,0),(11,-3),(18,-5)),((end-9,-7),(end-2,-6),(end,0)),((end+1,6),(end-8,9),(end-14,9)),((10,12),(-1,15),(-9,3)),fill=BELLY_L)
        c.oval((end-8,-2),3.1,1.8,DEEP,None,angle=-18)
        if q:c.oval((end-17,-3),2.3,1.5,DEEP,None)
        c.line([(end-3,6),(end-13,9),(12,10),(3,8)],INK,1.3)
        for x in (16,end-8):c.poly([(x-3,9),(x+4,8),(x+1,19 if x==end-8 else 15)],BELLY_L,INK,.9)
        c.poly([(-17,0),(-24,-8),(-28,0),(-19,11),(-7,10)],FIN_L,INK,1.)
        for x,y in ((-17,-12),(-13,-20),(-7,-25),(10,-22)):
            c.line([(x-3,y),(x,y+2),(x+3,y)],'#6da2b2',1.)
    c.attach('gill_near', 'head', offset=(-20, 3), degrees=wiggle)
    c.attach('whisker_near', 'head', offset=(30 if q else 42, 7), degrees=wiggle)
    cheek_fin(c, 'gill_near')
    whisker(c, 'whisker_near')
    if q:
        c.attach('whisker_far', 'head', offset=(25, 5), degrees=-18-wiggle)
        whisker(c, 'whisker_far')


def foreleg(c,side,shoulder,goal,view,swim=False):
    far=side=='far'
    # Same anatomical bend convention in all clips. The forearm hinges
    # back toward the tail; paw is attached to the solved wrist.
    bend=1 if view=='front' and not far else -1
    k,p=two_bone_ik_points(shoulder,goal,23.,27.,bend=bend,fold_margin=5.,extension_margin=1.)
    color,hi=(DARK,'#467693') if far else (BLUE,LIGHT)
    upper, lower = side + '_upper', side + '_lower'
    limb_segment(c,upper,shoulder,k,10.5,7.8,color,hi,INK,parent='body_2')
    limb_segment(c,lower,k,p,7.9,5.2,color,hi,INK,parent=upper)
    # The wrist fin follows the lower bone rather than covering the elbow.
    a=math.degrees(math.atan2(p[1]-k[1],p[0]-k[0]))-90
    with c.part(side+'_wrist_fin',key=('wristfin',far),at=k,degrees=a,parent=lower):
        curve(c,(-3,5),((-13,7),(-19,15),(-24,19)),((-13,18),(-9,21),(-4,23)),((2,19),(3,9),(-3,5)),fill=FIN_D if far else FIN)
        c.line([(-3,8),(-13,16),(-22,18)],FIN_L,1.1)
    if view=='front':a=-12 if far else 12
    elif swim:a=-28
    else:a=0
    with c.part(side+'_paw',key=('paw',far,view),at=p,degrees=a,parent=lower):
        if view=='front':
            curve(c,(-7,-7),((-13,0),(-14,10),(-10,11)),((-5,12),(8,12),(11,8)),((13,2),(8,-7),(-7,-7)),fill=color)
            toes=[(-8,8),(0,10),(8,8)]
            for x,y in toes:c.poly([(x-3,y-3),(x+3,y-3),(x,y+5)],HORN,INK,.9)
        else:
            curve(c,(-7,-7),((-10,-1),(-7,5),(-2,6)),((7,8),(17,7),(17,1)),((14,-4),(5,-7),(-7,-7)),fill=color)
            for x,y in ((5,5),(11,4),(16,1)):
                c.poly([(x-4,y-3),(x+1,y-3),(x+6,y+4),(x,y+2)],HORN,INK,.8)
        c.line([(-5,-5),(3,-4),(9,-2)],hi,1.2)


def flame(c,name,at,d,kind,step,strength,*,parent):
    """Connected, multi-tongued flame patches. Distinct silhouettes per
    anatomical region and six animated rasters, not repeated little icons.
    """
    # Discrete intensity variants avoid a baked, full-frame squash effect.
    level=max(1,min(3,round(strength*3)))
    t=step/6*math.tau
    size=(1.0 if kind==0 else .76 if kind==1 else 1.15)*(.48+.52*level/3)
    with c.part(name,key=('flame',kind,step,level),at=at,degrees=d,parent=parent):
        # Flame tongues lean toward the tail. The crest, body and tail have
        # different widths and beats, all with contiguous roots.
        def P(x,y):return (x*size,y*size)
        sway=math.sin(t+kind*1.7)*5
        def shape(f,color):
            def Q(x,y):return P(x*f,y*f)
            curve(c,Q(13,5), (Q(23,-5),Q(13,-20),Q(17,-34+sway*.25)),
                (Q(1,-30),Q(0,-17),Q(-7,-17)),
                (Q(-1,-39),Q(-15,-48-sway),Q(-21,-53+sway)),
                (Q(-20,-38),Q(-33,-35),Q(-31,-22)),
                (Q(-47,-26),Q(-54,-37+sway),Q(-60,-38+sway)),
                (Q(-49,-20),Q(-48,-10),Q(-50,-6)),
                (Q(-61,-4),Q(-68,-13),Q(-71,-16)),
                (Q(-63,6),Q(-42,10),Q(-20,8)),
                (Q(-9,12),Q(8,10),Q(13,5)),fill=color,edge=None)
        shape(1.,'#d64a2c');shape(.78,'#ff9b35');shape(.53,'#ffdb70');shape(.27,'#fff1bb')


def breath(c,step,fire):
    """Short cast flash only; actual projectile is not baked into the actor."""
    with c.part('breath',key=('breath',step,fire)):
        p=step/4;col='#ff9a38' if fire else '#76c7d8';hi='#ffeb9a' if fire else '#d8f7ef'
        curve(c,(0,-3),((12,-8),(23,-18-p*7),(28+p*8,-12)),
              ((27,-6),(36+p*7,-4),(40+p*9,0)),
              ((34,5),(25,13),(10,7)),((4,4),(0,3),(0,-3)),fill=col,edge=None)
        curve(c,(0,-2),((10,-5),(26,-8),(34+p*12,0)),((22,4),(10,5),(0,2)),((0,1),(0,-1),(0,-2)),fill=hi,edge=None)


def spit_glow(c, level):
    c.attach('spit_glow', 'head', offset=(46, 12))
    with c.part('spit_glow',key=('spit_glow',level)):
        radius = 2+level*2
        c.disk((0,0),radius,'#e8832b',None)
        c.oval((1,-1),radius*.61,radius*.51,'#ffefad',None)


LAND_Y=(164,185,204,220,226,219,208,204,212,225,225,212,196)
# Exact length sagittal chain; land wave propagates along the belly, swim
# amplitude and flight curvature have independent authored envelopes.
WALK=Gait(26,.67,8);RUN=Gait(38,.59,13)


def landmarks(anim,t,view):
    w=t*math.tau
    aquatic=anim in ('swim','swim_idle')
    airborne=anim in ('fly','fly_idle','fire_breath','dive')
    dead=track(t,[(0,0),(1,1)]) if anim=='death' else float(anim=='death_idle')
    lunge=track(t,[(0,0),(.25,-.35),(.48,1),(.72,.7),(1,0)]) if anim=='attack_side' else 0
    wind=track(t,[(0,0),(.85,1),(1,1)]) if anim=='brain_windup' else 0
    spit=track(t,[(0,0),(.13,0),(.31,1),(.50,.6),(1,0)]) if anim=='shoot' else 0
    if anim=='shoot':
        wind=1-track(t,[(0,0),(.12,0),(.30,1),(1,1)])
    cast=track(t,[(0,0),(.25,.8),(.48,1),(.8,.7),(1,0)]) if anim=='fire_breath' else 0
    dive=track(t,[(0,0),(.2,-.4),(.6,1),(1,.2)]) if anim=='dive' else 0
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    headshift=18*lunge-8*wind+8*cast+12*spit
    if anim=='hit':headshift-=12*math.sin(math.pi*t)
    if anim=='notice':headshift+=4*math.sin(math.pi*t)
    if view=='front':
        # A foreshortened, receding coil, behind the two shoulder joints.
        # Distinct landmarks and front head/chest rather than affine warping.
        pts=[(260,145),(260,171),(260,197),(260,218),(245,227),(226,226),
             (209,216),(201,202),(207,186),(220,178),(238,179),(254,184),(270,184)]
        return pts,0.,0.
    if view=='quarter':
        pts=[(332,158),(318,183),(303,205),(280,224),(252,229),(224,221),
             (198,212),(173,211),(151,219),(129,227),(109,220),(93,207),(83,193)]
        return pts,-6.,0.
    if aquatic or airborne:
        base=148 if aquatic else 135
        amp=17 if aquatic else 27
        if anim in ('swim_idle','fly_idle'):amp*=.72
        ys=[base+amp*math.sin(w-j*.68) + (j/N)*8 + dive*(13-3*j) for j in range(N+1)]
        ys[0]-=10*cast
        x=408+headshift
    else:
        ys=[float(y)+ (3 if gait else 1.5)*math.sin(w-j*.72) for j,y in enumerate(LAND_Y)]
        ys[0]-=13*wind+8*cast;ys[0]+=18*lunge+4*spit
        if dead:ys=[y+(226-y)*dead for y in ys]
        if anim in ('jump','fall'):ys=[y-19+6*math.sin(w-j*.7) for j,y in enumerate(ys)]
        if anim=='ignite':ys[0]-=7*math.sin(math.pi*t)
        x=410+headshift
    pts=fixed_length_x_chain(x,ys,LENGTHS)
    pitch=(-6 if not aquatic and not airborne else angle(pts[0],pts[1])*.38)+dive*24+dead*12-wind*9+12*lunge+9*spit
    jaw=2+35*max(0,lunge)+17*wind+30*cast+31*spit+9*dive
    return pts,pitch,jaw


def pose(anim,i,n,view='side',force_fire=False,*,flame_phase=None):
    """Draw one pose. Set flame_phase in cycles to sample the flicker separately."""
    t=phase(i,n,anim in LOOPS);w=t*math.tau
    c=PartScene(sys.modules[__name__],subpixel=True)
    pts,pitch,jaw=landmarks(anim,t,view)
    pts=[(x+20,y) for x,y in pts]
    moving=anim in ('swim','swim_idle','fly','fly_idle','fire_breath','dive','jump','fall')
    fire=1. if force_fire or anim in ('fly','fly_idle','fire_breath','dive') else 0.
    if anim=='ignite':fire=track(t,[(0,0),(.25,0),(.65,.8),(1,1)])
    if anim=='extinguish':fire=1-track(t,[(0,0),(.3,.25),(1,1)])
    if force_fire:
        pts=[(x,y-35) for x,y in pts]
    rr=RADII if view!='front' else (20,23,26,26,23,20,18,16,13,10,8,6,4.4)
    ds=[angle(a,b) for a,b in zip(pts,pts[1:])]
    for j, degrees in enumerate(ds):
        c.bind(f'body_{j}', pts[j], degrees=degrees, parent=f'body_{j-1}' if j else None)
    # For the front coil, a separate frontal chest covers its receding
    # roots. The coil is still made of the same articulated named bones.
    if fire>.03:
        flicker = int((t if flame_phase is None else flame_phase % 1.) * 6)
        for k,j in enumerate((0,3,6,9,11)):
            # Lift the burning crest above the skull and attach each
            # dorsal flame to the upper skin, so fins do not hide the fire.
            off=(-15,-42) if j==0 else (-10,-rr[j]-14) if j<11 else (-12,-19)
            at=add(pts[j],rot(off,ds[j] if view!='front' else 0))
            flame(c,f'fire_{j}',at,ds[j]*.65 if view!='front' else 0,
                  0 if j==0 else 2 if j==11 else 1,(flicker+k*2)%6,fire,parent=f'body_{j}')
    fluke(c,pts[-1],ds[-1]+5*math.sin(w-2),view)
    for j in reversed(range(N)):
        if j in (2,4,6,8,10):
            name = f'dorsal_{j}'
            c.attach(name, f'body_{j}', offset=(-8, -rr[j]*.83), degrees=4*math.sin(w-j*.7))
            sail(c, name, j, rr[j])
        segment(c,j,pts[j],pts[j+1],rr[j],rr[j+1],view)
    # Front-facing chest has a genuinely different ventral view.
    if view=='front':
        with c.part('chest_front',key=('chest','front'),at=pts[1],parent='body_1'):
            curve(c,(-20,-20),((-26,-5),(-32,23),(-28,37)),((-24,57),(-11,66),(0,66)),((11,66),(24,57),(28,37)),((32,23),(26,-5),(20,-20)),((10,-25),(-10,-25),(-20,-20)),fill=BLUE)
            curve(c,(-12,-20),((-17,7),(-20,36),(-15,52)),((-10,65),(10,65),(15,52)),((20,36),(17,7),(12,-20)),((6,-24),(-6,-24),(-12,-20)),fill=BELLY)
            for y in (-5,8,21,34,47):stroke(c,(-16,y),((-7,y+5),(7,y+5),(16,y)),color=BELLY_D,width=1.25)
    # Forelimbs on the shoulder, far arm behind a small near shoulder cap.
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    dead=anim in ('death','death_idle')
    for side,j in (('far',0),('near',1)):
        if view=='front':sh=add(pts[1],(-22 if j==0 else 22,22));goal=add(sh,(-20 if j==0 else 20,33))
        else:
            sh=add(pts[2],(-6 if not j else 12,-3 if not j else 2))
            if moving or force_fire:
                goal=add(sh,(-22+8*math.sin(w+j*math.pi),22+5*math.cos(w+j*math.pi)))
            else:
                dx,lift=gait.foot_offset(t,j*.5) if gait else (0.,0.)
                goal=(sh[0]+(9 if j else 24)+dx,GROUND-14-lift-(5 if not j else 0))
                if anim=='attack_side':goal=add(goal,(12*math.sin(math.pi*t),-8*math.sin(math.pi*t)))
                if dead:goal=add(sh,(25,12))
        foreleg(c,side,sh,goal,view,moving or force_fire)
        if j:
            with c.part('shoulder',key=('shoulder',view),at=sh,parent='body_2'):
                c.oval((-3,-2),13,10,BLUE,INK,1.25,angle=25)
                stroke(c,(-11,-3),((-7,-9),(3,-10),(8,-5)),color=LIGHT,width=1.5)
    blink=(anim=='idle' and i==8) or anim in ('hit','death','death_idle')
    head(c,pts[0],pitch,view,jaw,blink,3*math.sin(w))
    if anim=='fire_breath' and .30<t<.78:
        c.attach('breath', 'head', offset=(45, 12))
        breath(c,min(3,int((t-.30)*8)),True)
    if anim=='brain_windup' and i>=4:
        spit_glow(c, min(3, i-3))
    elif anim=='shoot' and i<=SPIT_RELEASE:
        spit_glow(c, 3 if i<SPIT_RELEASE else 1)
    return c.finish(ground_lock=dead)


def render_frame(anim,i,n):
    if anim in ('turnaround','ignited_turnaround'):
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view,force_fire=anim=='ignited_turnaround')
        return rigdoc.mirrored_canvas(im) if i<2 else im
    return pose(anim,i,n)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
        tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
