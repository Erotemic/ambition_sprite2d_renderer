"""PVN siren: amphibious biped with an independently articulated fish tail.

The same anatomy walks, swims, sings and strikes. All movement is authored
as local part transforms; song rings are presentation cues, not forces or
projectiles. The five turnaround landmarks are drawn as distinct views.
"""
from __future__ import annotations

from itertools import chain
import math
import sys
from pathlib import Path

from ...authoring.rig import add, rotate_point as rot, frame_phase as phase, smooth_track as track
from ...authoring.common_draw import draw_curve
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from ._rat_parts import limb_segment
from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'siren'
FRAME_SIZE = (352, 300)
GROUND = 260.
ORIGIN = (182., 171.)
BODY_BOX = (157, 53, 211, 261)
ROWS = [('idle', 10, 120), ('walk', 12, 85), ('run', 12, 60),
        ('swim', 16, 75), ('swim_idle', 12, 100), ('turnaround', 5, 90),
        ('notice', 6, 80), ('talk', 8, 110), ('windup', 10, 70),
        ('shoot', 16, 80), ('attack_side', 12, 55), ('jump', 8, 70),
        ('fall', 8, 85), ('hit', 7, 75), ('death', 12, 90),
        ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'swim', 'swim_idle', 'talk', 'fall', 'death_idle'}
TWEENS = ['idle', 'walk', 'run', 'swim', 'swim_idle', 'fall']
WALK, RUN = Gait(35, .65, 10), Gait(51, .54, 19)
TRAITS = ['pvn', 'aquatic', 'amphibious', 'siren', 'npc']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Siren'},
    'body': {'body_plan': 'Biped', 'body_kind': 'Standard', 'mass_class': 'Medium',
             'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'jump': True, 'swim': True},
                     'interactions': {'talk': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {k: {'animation': a, 'events': []} for k,a in (
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.swim','swim'), ('locomotion.jump','jump'), ('locomotion.fall','fall'),
        ('locomotion.turnaround','turnaround'), ('action.melee.primary','attack_side'),
        ('action.ranged.primary','shoot'), ('combat.hurt','hit'), ('combat.death','death'))},
    'tags': TRAITS,
    'authoring_description': 'Amphibious sea singer with sea-green skin, gill fins, dark flowing hair, webbed limbs and an articulated fish tail.',
    'gameplay_description': 'Walks on land and swims with a traveling tail wave. Singing and claw attack poses support friendly or hostile placement; attraction and sonic damage are game-owned behavior.',
}
INK = '#253442'
SKIN = '#78adad'; SKIN_L = '#b0d3c2'; SKIN_D = '#477e86'; SKIN_F = '#588f99'
SCALE = '#367f87'; SCALE_L = '#66b5aa'; SCALE_D = '#285865'
HAIR = '#214652'; HAIR_D = '#1d3548'; HAIR_L = '#447983'
FIN = '#cb827e'; FIN_D = '#93586b'; FIN_L = '#e7b29a'
CLOTH = '#4c4c67'; CLOTH_D = '#35384d'; CLOTH_L = '#77718a'
PEARL = '#eee8c8'; GOLD = '#bf9a65'; EYE = '#e5bb68'


def contour(c, start, *segments, fill, edge=INK, w=1.55):
    """Cubic paths in local anatomical coordinates."""
    draw_curve(c, (start, *chain.from_iterable(segments)), fill, edge, w, samples=12)


def fin(c, name, sign=1, small=False):
    """Rayed fin: local tip geometry, rotation about its root."""
    f = .72 if small else 1.
    def P(x,y): return (x*sign*f,y*f)
    with c.part(name, key=('fin',sign,small)):
        c.poly([P(0,-5),P(9,-12),P(29,-18),P(22,-7),P(33,-2),
                P(25,5),P(26,16),P(10,9),P(0,5)], FIN,INK,1.4)
        c.poly([P(1,-3),P(8,-8),P(23,-14),P(12,-2),P(23,10),P(7,5)], FIN_L,None)
        for x,y in ((29,-18),(33,-2),(26,16)):
            c.line([P(2,0),P(12,y*.37),P(x,y)],FIN_D,1.05)
        c.line([P(1,-5),P(8,-10),P(22,-16)],PEARL,.9)


def hair_lock(c, name, at, degrees, size, far):
    # Each lock is a soft S-shaped overlapping piece, rather than a ribbon
    # scaling the whole head. Distal locks have their own pivot.
    f = size
    def P(x,y): return (x*f,y*f)
    with c.part(name,key=('hair_lock',size,far),at=at,degrees=degrees,parent='head'):
        contour(c,P(-9,-9),(P(-21,-4),P(-18,19),P(-13,32)),
                (P(-8,43),P(-20,53),P(-28,58)),
                (P(-5,59),P(8,43),P(9,32)),
                (P(15,14),P(15,-4),P(9,-10)),
                (P(1,-13),P(-5,-12),P(-9,-9)),fill=HAIR_D if far else HAIR)
        c.line([P(-6,-6),P(-8,13),P(-3,29),P(-7,43),P(-19,54)],HAIR_L,1.5)
        c.line([P(6,-3),P(8,13),P(5,29)],'#345e69',1.0)


def hair(c, at, head_angle, drift, view):
    # Four visible locks in front/quarter; two rear locks in profile.
    roots = [(-16,-10),(-20,5),(-13,12)] if view=='side' else [(-18,-6),(18,-5),(-20,7),(20,8)]
    for j,p in enumerate(roots):
        root=add(at,rot(p,head_angle))
        a=drift + (-14+j*12 if view=='side' else (-18 if j%2 else 17))
        hair_lock(c,f'hair_{j}',root,a,1.23 if j<2 else 1.03,j==0)


def head(c, view, mouth, blink):
    # Only expressions use alternate local rasters. Yaw changes the actual
    # face contour, far eye and nose rather than a scaled side sprite.
    if view=='side': fins=[((-19,2),-1)]
    elif view=='quarter': fins=[((15,-2),1),((-20,1),-1)]
    else:fins=[((-20,0),-1),((20,0),1)]
    for j,(p,s) in enumerate(fins):
        name = f'gill_fin_{j}'
        c.attach(name, 'head', offset=p)
        fin(c, name, s, True)
    with c.part('head',key=('head',view,mouth,blink)):
        if view=='side':
            contour(c,(-19,-12),((-18,-27),(-7,-30),(7,-28)),
                ((19,-25),(22,-18),(21,-7)),((20,-3),(29,0),(29,3)),
                ((28,6),(23,6),(22,8)),((25,11),(24,15),(21,17)),
                ((18,23),(10,26),(0,23)),((-15,21),(-24,9),(-19,-12)),fill=SKIN,w=1.9)
            c.poly([(-6,16),(4,20),(13,18),(20,15),(21,18),(13,24),(1,25),(-9,21)],SKIN_L,None)
            eyes=[(12,-7,6.3)]
            lip=(20,11)
        elif view=='quarter':
            contour(c,(-22,-10),((-22,-25),(-5,-31),(10,-27)),
                ((21,-25),(26,-11),(24,-4)),((25,3),(30,5),(24,7)),
                ((25,20),(12,28),(1,27)),((-13,26),(-25,15),(-24,4)),
                ((-24,-2),(-23,-6),(-22,-10)),fill=SKIN,w=1.9)
            c.poly([(-7,14),(4,16),(19,11),(23,14),(17,22),(5,26),(-5,23)],SKIN_L,None)
            eyes=[(-7,-7,6.2),(19,-8,4.0)];lip=(12,13)
        else:
            contour(c,(-22,-13),((-22,-27),(-11,-30),(0,-30)),
                ((11,-30),(22,-27),(22,-13)),((28,6),(19,21),(8,25)),
                ((3,28),(-3,28),(-8,25)),((-19,21),(-28,6),(-22,-13)),fill=SKIN,w=1.9)
            c.poly([(-15,14),(-6,18),(0,17),(6,18),(15,14),(11,23),(0,26),(-11,23)],SKIN_L,None)
            eyes=[(-11,-7,6.5),(11,-7,6.5)];lip=(0,13)
        # Hairline curves across the forehead; loose bangs stay joined to
        # the skull and reveal the eyes in all three views.
        if view=='side':
            contour(c,(-22,11),((-32,-8),(-25,-32),(-4,-34)),
                ((10,-37),(25,-26),(24,-16)),((18,-20),(12,-21),(8,-19)),
                ((1,-13),(-6,-11),(-9,-2)),((-13,8),(-13,14),(-22,11)),fill=HAIR)
            c.line([(-21,-9),(-18,-22),(-7,-29),(8,-29)],HAIR_L,1.8)
        else:
            contour(c,(-24,8),((-29,-8),(-26,-30),(-7,-34)),
                ((4,-38),(21,-32),(25,-18)),((27,-8),(25,1),(23,7)),
                ((17,-3),(18,-13),(13,-20)),((6,-14),(-5,-11),(-16,-8)),
                ((-18,0),(-20,6),(-24,8)),fill=HAIR)
            c.line([(-22,-12),(-18,-25),(-6,-30),(9,-28)],HAIR_L,1.7)
        for x,y,r in eyes:
            if blink:
                c.line([(x-r,y),(x,y+2),(x+r,y)],INK,1.35)
            else:
                c.poly([(x-r,y),(x-r*.65,y-3.6),(x+r*.45,y-4),
                        (x+r,y-1),(x+r*.55,y+3),(x-r*.3,y+3.3)],'#e4dcae',INK,1.15)
                c.oval((x+(1 if view!='front' else 0),y-.2),2.4,3.5,EYE,INK,.65)
                c.oval((x+.8 if view!='front' else x,y-.2),.85,2.7,INK,None)
                c.disk((x-.5,y-1.8),.8,'#fff6df',None)
                c.line([(x-r-1,y-1),(x-r*.5,y-5),(x+r*.55,y-4.2)],INK,1.5)
            c.line([(x-r,y-7),(x,y-9),(x+r,y-7.5)],HAIR_D,1.7)
        if view!='side': c.line([(lip[0]-2,1),(lip[0]-3,5),(lip[0]+1,6)],SKIN_D,1.05)
        x,y=lip
        if mouth:
            c.oval((x,y),3.2 if view=='side' else 5.8,3.6 if mouth==1 else 5.7,'#62495b',INK,1.0)
            c.line([(x-2.2,y-1.7),(x+2.1,y-1.7)],PEARL,1.05)
        else:
            c.line([(x-4 if view!='side' else x-5,y),(x,y+.7),(x+3 if view!='side' else x+2,y-.5)],'#664e60',1.45)
        # Three small lateral gill lines and iridescent cheek scales.
        for j in range(3):
            p=(-15+j*.7,8+j*3.2) if view!='front' else (-16,7+j*3.1)
            c.line([p,(p[0]+4,p[1]+1)],SKIN_D,.95)
            if view=='front':c.line([(-p[0],p[1]),(-p[0]-4,p[1]+1)],SKIN_D,.95)
        for p in [(-10,-1),(-8,3),(-13,3)] if view!='front' else [(-16,1),(-14,4),(16,1),(14,4)]:
            c.disk(p,1.1,SKIN_L,None)
        # Shell hair ornament and pearl drop, symmetric material language.
        for sx in ([-17] if view=='side' else [-16,16]):
            c.poly([(sx-6,-18),(sx-3,-25),(sx+2,-27),(sx+7,-20),(sx,-15)],PEARL,INK,.9)
            for xx in (-3,0,3):c.line([(sx,-17),(sx+xx,-23)],GOLD,.8)


def torso(c, at, angle, view):
    with c.part('torso',key=('torso',view),at=at,degrees=angle):
        if view=='side':
            contour(c,(-12,-62),((-20,-57),(-23,-49),(-20,-38)),
                ((-16,-23),(-16,-10),(-20,2)),((-23,13),(-16,22),(-4,23)),
                ((13,25),(23,14),(21,1)),((18,-14),(15,-25),(20,-36)),
                ((25,-45),(20,-54),(12,-57)),((7,-61),(8,-67),(8,-68)),
                ((1,-69),(-4,-69),(-8,-67)),((-8,-64),(-9,-62),(-12,-62)),fill=SKIN,w=1.9)
        else:
            contour(c,(-11,-67),((-11,-61),(-23,-61),(-27,-53)),
                ((-31,-45),(-24,-31),(-18,-20)),((-14,-10),(-24,3),(-22,14)),
                ((-17,25),(-4,26),(0,25)),((4,26),(17,25),(22,14)),
                ((24,3),(14,-10),(18,-20)),((24,-31),(31,-45),(27,-53)),
                ((23,-61),(11,-61),(11,-67)),((6,-68),(-6,-68),(-11,-67)),fill=SKIN,w=1.9)
        # High-neck overlapping scale armor, no hard artificial depth planes.
        half=18 if view=='side' else 24
        contour(c,(-half,-46),((-half,-54),(-10,-60),(-7,-59)),
                ((-4,-51),(4,-51),(8,-59)),((12,-59),(half,-53),(half,-46)),
                ((half-2,-30),(12,-18),(14,-7)),((10,-2),(-10,-2),(-14,-7)),
                ((-12,-19),(-half+2,-31),(-half,-46)),fill=SCALE_D,w=1.3)
        for row in range(6):
            y=-49+row*7
            width=half-2 if row<3 else half-3-(row-2)*2
            for x in range(-int(width)+3,int(width)-2,8):
                xx=x+(3 if row%2 else 0)
                if abs(xx)+4>width:continue
                c.poly([(xx-4,y-3),(xx+4,y-3),(xx+3,y+2),(xx,y+5),(xx-3,y+2)],
                       SCALE if (row+x)%3 else SCALE_L,SCALE_D,.65)
                c.line([(xx-2,y-2),(xx+1,y-2)],SKIN_L,.7)
        c.line([(-half+1,-45),(-10,-54),(-6,-58)],GOLD,1.45)
        c.line([(half-1,-45),(10,-54),(7,-58)],GOLD,1.45)
        c.disk((0,-52),3.5,PEARL,GOLD,1.0)
        # Waist sash and scalloped tunic hem. Side and front remain flat.
        c.poly([(-16,-9),(16,-9),(22,9),(19,24),(10,20),(4,26),(-4,22),
                (-13,26),(-22,18),(-21,5)],CLOTH,INK,1.6)
        c.poly([(-16,-10),(16,-10),(18,-3),(-18,-3)],GOLD,INK,1.1)
        c.oval((1,-6),4.1,3.2,PEARL,GOLD,1.)
        for x in (-13,-5,5,13):c.line([(x,-1),(x+1,9),(x*.92,19)],CLOTH_L,1.15)
        c.line([(-20,15),(-13,21),(-4,17),(5,21),(11,16),(18,20)],CLOTH_D,1.2)


def tail_segment(c,name,length,r0,r1,kind):
    with c.part(name,key=('tail',kind,length,r0,r1)):
        # Overlapping contours leave the joint seam open like the shared limb
        # art; side edges and scales continue through the articulated chain.
        left=bezier((-r0*.75,-6),(-r0,-1),(-r0*.8,length*.62),(-r1*.82,length+5),n=16)
        right=bezier((r0*.75,-6),(r0,-1),(r0*.8,length*.62),(r1*.82,length+5),n=16)
        c.poly(left+right[::-1],SCALE,None)
        c.line(left[1:-1],INK,1.4);c.line(right[1:-1],INK,1.4)
        c.poly([(0,-5),(-r0*.6,-3),(-r0*.52,length*.55),(-r1*.5,length+4),(0,length+4)],SCALE_L,None)
        for y in range(5,int(length)-1,7):
            r=r0+(r1-r0)*y/length
            for x in (-r*.43,r*.28):
                c.line([(x-2.5,y-1),(x,y+2.5),(x+2.5,y-1)],SCALE_D,.85)
        if kind!=2 and length>=19:
            contour(c,(-r0*.8,1),((-r0-2,4),(-r0-8,6),(-r0-9,9)),
                    ((-r0-7,15),(-r1-4,length-7),(-r1*.7,length+3)),
                    ((-r1*.7,length-3),(-r0*.6,8),(-r0*.8,1)),fill=FIN_D,edge=INK,w=1.)
            for y in (8,15,21):
                c.line([(-r0*.72,y+2),(-r0-3,y-2)],FIN_L,.85)


def tail(c,at,angles,view):
    p=at
    parent = 'torso'
    # A frontal animal's tail projects behind its trunk. Paint shorter
    # anatomical sections for this view rather than flipping a side pose.
    lengths={'side':(31.,28.,24.),'quarter':(26.,23.,19.),'front':(12.,10.,8.)}[view]
    for j,(a,L,r0,r1) in enumerate(zip(angles,lengths,(12.,9.2,6.2),(9.2,6.2,3.8))):
        name = f'tail_{j}'
        c.bind(name, p, degrees=a, parent=parent)
        tail_segment(c, name, L, r0, r1, j)
        parent = name
        p=add(p,rot((0,L),a))
    with c.part('tail_fluke',key=('fluke',),at=p,degrees=angles[-1],parent=parent):
        contour(c,(0,-6),((-9,-3),(-16,3),(-25,11)),
            ((-28,16),(-31,24),(-28,29)),((-15,25),(-6,21),(0,14)),
            ((6,21),(15,25),(28,29)),((31,24),(28,16),(25,11)),
            ((16,3),(9,-3),(0,-6)),fill=FIN,w=1.7)
        c.poly([(0,-3),(-13,5),(-23,18),(-11,16),(0,11),(11,16),(23,18),(13,5)],FIN_L,None)
        for s in (-1,1):
            for x,y in ((14,21),(23,25),(25,17)):
                c.line([(0,1),(s*x*.47,y*.45),(s*x,y)],FIN_D,1.0)
        c.line([(0,-5),(0,13)],SCALE_D,1.35)


def foot(c,name,at,angle,view,near,*,parent):
    with c.part(name,key=('foot',view,near),at=at,degrees=angle,parent=parent):
        col=SKIN if near else SKIN_F
        if view=='front':
            pts=[(-5,-5),(-7,0),(-11,7),(-6,10),(-2,8),(1,11),(4,8),(9,10),(11,6),(6,0),(5,-5)]
        else:
            pts=[(-4,-6),(-6,0),(-7,5),(-4,8),(9,9),(17,5),(19,2),(14,2),(12,-1),(8,1),(5,-5)]
        c.poly(pts,col,INK,1.25)
        if view=='front':
            for x in (-5,0,5):c.line([(x*.55,2),(x,8)],SKIN_D,.85)
        else:
            c.line([(4,1),(14,2),(17,5)],SKIN_D,.85)
            c.line([(6,4),(12,5),(15,6)],SKIN_D,.85)
        c.line([(-3,-3),(-2,1),(5,3)],SKIN_L,1.15)


def leg(c,name,hip,goal,view,near,angle,bend):
    knee,ankle=two_bone_ik_points(hip,goal,31.8,31.8,bend=bend,extension_margin=.4)
    col=SKIN if near else SKIN_F; light=SKIN_L if near else SKIN
    thigh, shin = name + '_thigh', name + '_shin'
    limb_segment(c,thigh,hip,knee,9.5,6.4,col,light,INK,parent='torso')
    limb_segment(c,shin,knee,ankle,6.4,3.7,col,light,INK,parent=thigh)
    foot(c,name+'_foot',ankle,angle,view,near,parent=shin)


def hand(c,name,at,angle,near,spread,*,parent):
    col=SKIN if near else SKIN_F
    with c.part(name,key=('hand',near,spread),at=at,degrees=angle,parent=parent):
        if spread:
            pts=[(-4,-5),(-5,0),(-10,5),(-9,8),(-5,6),(-7,15),(-4,16),
                 (-1,10),(0,18),(3,18),(4,10),(7,15),(10,13),(8,7),(12,9),
                 (13,6),(8,0),(5,-5)]
        else:
            pts=[(-4,-5),(-6,1),(-5,8),(-1,11),(5,11),(8,6),(7,1),(5,-5)]
        c.poly(pts,col,INK,1.1)
        c.poly([(-4,1),(0,0),(5,2),(4,7),(0,9),(-3,6)],SKIN_L,None)
        if spread:
            for x,y in ((-4,14),(0,16),(7,13),(11,7)):
                c.line([(x*.42,6),(x,y)],SKIN_D,.8)
                c.poly([(x-1,y),(x+1,y),(x+.4,y+2)],PEARL,INK,.55)
        else:c.line([(-3,5),(1,8),(5,7)],SKIN_D,.9)


def arm(c,name,shoulder,goal,near,view,bend,spread):
    elbow,wrist=two_bone_ik_points(shoulder,goal,29.,29.,bend=bend,extension_margin=.4)
    col=SKIN if near else SKIN_F; light=SKIN_L if near else SKIN
    upper, lower = name + '_upper', name + '_lower'
    limb_segment(c,upper,shoulder,elbow,6.6,4.7,col,light,INK,parent='torso')
    a = limb_segment(c,lower,elbow,wrist,4.7,3.3,col,light,INK,parent=upper)
    # The fin grows along the posterior/outboard forearm, not out of the
    # elbow hinge. Both sagittal arms have the same anatomical side.
    fin_name = name + '_fin'
    c.bind(fin_name, add(elbow, rot((0,6),a)), degrees=a, parent=lower)
    fin(c,fin_name,1 if view=='front' and near else -1,True)
    hand(c,name+'_hand',wrist,a,near,spread,parent=lower)


def sound_ring(c,name,at,size):
    # Three reusable sizes; opacity and spacing are authored, while the
    # game owns the actual ranged attack and any attraction mechanic.
    r=(9,15,23)[size]
    with c.part(name,key=('song',size),at=at):
        col=('#c3e5de','#8bbebc','#5f979e')[size]
        for offset in (0,3):
            pts=[(math.cos(a)*(r+offset)*.55,math.sin(a)*(r+offset)) for a in [(-1.20+2.40*j/20) for j in range(21)]]
            c.line(pts,col,1.35 if offset==0 else .75)


def pose(anim,i,n,view,*,tail_phase=None):
    """Draw one pose. Set tail_phase in cycles to sample the tail separately."""
    t=phase(i,n,anim in LOOPS); w=math.tau*t
    c=PartScene(sys.modules[__name__])
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    swim=anim in ('swim','swim_idle'); moving_swim=anim=='swim'
    attack=track(t,[(0,0),(.18,.3),(.35,1),(.58,.85),(1,0)]) if anim=='attack_side' else 0.
    load=track(t,[(0,0),(.75,1),(1,1)]) if anim=='windup' else 0.
    singing=track(t,[(0,.2),(.16,1),(.76,1),(1,0)]) if anim=='shoot' else 0.
    hurt=math.sin(math.pi*t) if anim=='hit' else 0.
    dead=1. if anim=='death_idle' else track(t,[(0,0),(.45,.45),(.85,1),(1,1)]) if anim=='death' else 0.
    air=anim in ('jump','fall')
    pitch=(8 if anim=='run' else 0)+13*attack-10*load-7*singing-16*hurt+80*dead
    bob=(1.5*math.cos(2*w) if gait else .9*math.sin(w))+4*load+5*attack
    head_pitch=pitch*.35-7*singing-8*load-5*hurt
    origin=(ORIGIN[0]+5*attack-5*hurt,ORIGIN[1]+bob+36*dead)
    if swim:
        pitch=(76+7*math.sin(w)) if moving_swim else 10+4*math.sin(w)
        origin=(178,148+4*math.sin(w));head_pitch=4+3*math.sin(w) if moving_swim else 0
    elif air:
        pitch=-10 if anim=='jump' else 8; origin=(182,158);head_pitch=-4
    if view!='side':pitch=head_pitch=0
    def B(p):return add(origin,rot(p,pitch))
    if view=='front':
        hips=[(-12,16),(12,16)]; shoulders=[(-24,-49),(24,-49)]; feet=[(-13,78),(13,78)]
        head_p=(0,-79);tail_p=(0,12);ta=[0,0,0]
    elif view=='quarter':
        hips=[(12,13),(-11,16)];shoulders=[(20,-51),(-23,-49)];feet=[(15,75),(-12,78)]
        head_p=(5,-79);tail_p=(-14,13);ta=[83,94,104]
    else:
        hips=[(9,13),(-8,16)];shoulders=[(13,-51),(-15,-49)];feet=[(12,75),(-8,78)]
        head_p=(4,-79);tail_p=(-15,13);ta=[76,97,111]
    tail_angle = w if tail_phase is None else math.tau * tail_phase
    if swim:
        if moving_swim:ta=[pitch+10*math.sin(tail_angle-j*.9) for j in range(3)]
        else:ta=[34+14*math.sin(tail_angle-j*.9)+j*16 for j in range(3)]
    else:ta=[a+5*math.sin(tail_angle-j*.7)-20*attack-22*dead for j,a in enumerate(ta)]
    if view=='front':ta=[0,0,0]
    tail(c,B(tail_p),ta,view)
    hp=B(head_p)
    c.bind('head', hp, degrees=head_pitch, parent='torso')
    hair(c,hp,head_pitch,(70 if moving_swim else -8+6*math.sin(w))+12*attack,view)
    def draw_leg(j):
        x,y=feet[j]; angle=0
        if gait:
            dx,lift=gait.foot_offset(t,j*.5);x+=dx;y-=lift
        if moving_swim:
            x=hips[j][0]+(-2 if j else 4); y=76+3*math.sin(w+j*1.3);angle=pitch+7
        elif swim:
            x=hips[j][0]+(-16 if j else 16);y=68+7*math.sin(w+j*math.pi);angle=12*math.sin(w+j)
        elif air:
            x+=(-16 if j else 14);y-=18+5*math.sin(w+j);angle=-12 if j else 18
        elif dead:
            x+=9*dead;y-=12*dead;angle=pitch
        if swim or air or dead:goal=B((x,y))
        else:goal=(ORIGIN[0]+x,ORIGIN[1]+y)
        leg(c,('far' if j==0 else 'near')+'_leg',B(hips[j]),goal,view,j==1,
            angle,(-1 if view!='front' else (1 if j else -1)))
    def draw_arm(j):
        sx,sy=shoulders[j]
        # Neutral wrists are close to full extension: relaxed arms hang
        # along the torso, with the forearms slightly forward of the elbows.
        if view=='front':
            gx,gy=sx+(-3 if j==0 else 3),sy+56
        else:
            gx,gy=sx+7,sy+55
        def reach(x,y,f):
            # Continuous pose transitions, not a new IK branch at a state
            # threshold. Targets are relative to each anatomical shoulder.
            nonlocal gx,gy
            gx+=(sx+x-gx)*f;gy+=(sy+y-gy)*f
        if gait:
            swing=(-1 if j else 1)*math.sin(w)
            gx+=19*swing;gy-=5*abs(swing)
        if moving_swim:
            # Alternate compact pull/recovery strokes in body coordinates.
            # The tail provides the main thrust; arms never reverse hinges.
            sw=math.sin(w+j*math.pi)
            reach(7+13*sw,43+9*math.cos(w+j*math.pi),1.)
        elif swim:
            reach(13+10*math.sin(w+j*math.pi),39+5*math.cos(w+j*math.pi),1.)
        elif air:
            reach(20 if j else 13,35,1.)
        if singing:
            # Open palms in front of the chest, at distinct heights.
            reach(40 if j else 35,23 if j else 11,singing)
        if load:
            reach(12 if j else 25,31 if j else 30,load)
        if attack:
            reach(57 if j else 21,12 if j else 37,attack)
        gx-=7*hurt;gy+=8*dead
        # bend=-1 puts the elbow behind a downward chain facing +x.
        # Both arms share that sagittal flexion direction, regardless of
        # locomotion, attack, or singing. Front-view elbows point outward;
        # the authored turnaround mirrors the entire anatomical pose.
        bend=1 if view=='front' and j==1 else -1
        arm(c,('near' if j else 'far')+'_arm',B((sx,sy)),B((gx,gy)),j==1,view,bend, bool(singing>.12 or attack>.15 or swim or load>.4))
    draw_leg(0);draw_arm(0);draw_leg(1)
    torso(c,origin,pitch,view)
    draw_arm(1)
    mouth=2 if singing>.35 else 1 if (anim=='talk' and i%4 in (1,2)) or singing>.12 else 0
    blink=(anim=='idle' and i==7) or hurt>.5 or dead>.6
    head(c,view,mouth,blink)
    if singing>.3:
        for j in range(3):
            p=(t*1.5+j/3)%1
            if p>.83:continue
            sound_ring(c,'song_'+str(j),add(hp,(30+58*p,11-5*p)),min(2,int(p*3.6)))
    return c.finish(ground_lock=dead>.02)


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,10,view)
        return rigdoc.mirrored_canvas(im) if i<2 else im
    return pose(anim,i,n,'side')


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
