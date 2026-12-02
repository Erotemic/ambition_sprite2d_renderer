"""Mechanical Bull: the World Rustling Federation's autonomous rodeo machine.

Two armored chassis halves share a real pivot under the saddle. The rear
assembly bucks independently, with the actuator endpoints following the two
housings. Each leg is a fixed-length IK chain with a separate hoof. All art
is local to named runtime parts; the gait uses the shared surface sampler.
The saddle is mounted on the rear frame, so its rider socket follows a buck.
Game content owns locomotion, rider physics, scoring and damage.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.common_draw import draw_curve as curve, draw_star as star
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import (add, rotate_point as rot, vec, frame_phase,
                            smooth_track as track, smoothstep, two_bone_ik_points)
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from . import mechanical_bull_transform as transformation
from ._mechanical_bull_parts import (
    GREY, GREY_L, GUN, GUN_D, GUN_L, HORN_D, HORN_L, LEATHER, LEATHER_D,
    LEATHER_L, LOWER, PISTON, TEAL_D, UPPER, ear, eye, front_shell, hoof,
    horn, joint, lower, neck, nose_ring, rear_shell, stirrup, tail_link,
    tail_tuft, upper,
)
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, INK, IRON, STEEL, STEEL_L, Profile, beam,
    box, rivet,
)
from ._western_arrival import ArrivalLayout

TARGET_NAME = 'mechanical_bull'
FRAME_SIZE = (600, 360)
CX, GROUND = 300., 318.
BODY_BOX = (CX-114, GROUND-190, CX+114, GROUND+1)
BASE_ROWS = [('idle',12,110), ('walk',12,80), ('run',12,60), ('notice',8,80),
             ('windup',10,75), ('attack_side',16,65), ('buck',16,70),
             ('kick',12,70), ('hit',8,80), ('death',12,90), ('death_idle',1,200)]
ARRIVAL_LAYOUT = ArrivalLayout(FRAME_SIZE, GROUND, transformation)
ARRIVAL_ROWS = BASE_ROWS + [('transform', transformation.BODY_FRAMES, transformation.FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in ARRIVAL_ROWS}
ROWS = ARRIVAL_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in ARRIVAL_ROWS]
LOOPS = {'idle','walk','run','death_idle'}
# Keep the independently solved mechanical links synchronized. Rather than
# tween each link independently, sample the constraint solver at every frame.
TWEENS = []
TRAITS = ['western','mechanical','rodeo','bull','wrf']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Mechanical Bull'},
    'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': ['enemy',*TRAITS],
    'authoring_description': 'A heavy autonomous mechanical rodeo bull, with a red leather saddle, articulated bucking hinge, armored shoulders, curved metal horns, cloven hooves and hydraulic legs.',
    'gameplay_description': 'Charges and gores, bucks a rider, or kicks backward. The two chassis halves and saddle follow physical pivots. Mounting, movement and hit detection are game-owned.',
    'animation_bindings': {
        'default': {'animation':'idle','events':[]},
        'transform': {'animation':'transform','events':[]},
        'locomotion.walk': {'animation':'walk','events':[]},
        'locomotion.run': {'animation':'run','events':[]},
        'action.melee.primary': {'animation':'attack_side','events':[]},
        'action.special.primary': {'animation':'buck','events':[]},
        'combat.hurt': {'animation':'hit','events':[]},
        'combat.death': {'animation':'death','events':[]},
    },
}

TEAL = '#73d7ca'


@dataclass(frozen=True)
class Pose:
    shift:float=0.
    drop:float=0.
    pitch:float=0.
    rear:float=0.
    neck:float=0.
    head:float=0.
    jaw:float=0.
    tail:float=0.
    blink:float=0.
    mood:float=.15
    pressure:float=.35
    gait:float=0.
    stride:float=0.
    run:bool=False
    charge:float=0.
    hind_lift:float=0.
    hind_kick:float=0.
    fore_lift:float=0.
    death:float=0.
    time:float=0.


def pose_for(row,i,n):
    t=frame_phase(i,n,row in LOOPS); a=math.tau*t
    q=Pose(time=t,drop=.8*math.sin(a),neck=1.7*math.sin(a),tail=6*math.sin(a+.5),
           blink=max(0.,math.cos(a-4.7))**38)
    def k(*keys):return track(t,keys)
    if row in ('walk','run'):
        run=row=='run'
        return replace(q,gait=t,stride=1.,run=run,drop=-4*abs(math.sin(a)),pitch=(4 if run else 1)+2*math.sin(a),
                       rear=4*math.sin(a+.8),neck=5*math.sin(a-.4),head=-3 if run else 0,
                       pressure=.75 if run else .5,mood=.65 if run else .2)
    if row=='notice':
        u=math.sin(math.pi*t/2);return replace(q,neck=-18*u,head=-9*u,mood=-.45*u,pressure=.5+.25*u)
    if row=='windup':
        u=smoothstep(t);return replace(q,shift=-11*u,drop=10*u,pitch=6*u,rear=-8*u,
            neck=17*u,head=18*u,charge=-u,pressure=.35+.65*u,mood=.9*u,tail=18*u)
    if row=='attack_side':
        return replace(q,shift=k((0,-11),(.20,-15),(.40,23),(.55,27),(.80,8),(1,0)),
            drop=k((0,10),(.22,13),(.43,12),(.65,0),(1,0)),
            pitch=k((0,6),(.22,8),(.43,11),(.60,-9),(.77,-3),(1,0)),
            rear=k((0,-8),(.22,-12),(.42,2),(.69,1),(1,0)),
            neck=k((0,17),(.22,22),(.42,24),(.60,-13),(1,0)),
            head=k((0,18),(.22,20),(.42,15),(.60,-15),(1,0)),
            charge=k((0,-1),(.22,-1),(.43,1),(.58,1),(.85,.15),(1,0)),
            fore_lift=k((0,0),(.25,0),(.40,9),(.56,3),(.70,0),(1,0)),
            pressure=1.,mood=.95,tail=-20*math.sin(a))
    if row in ('buck','kick'):
        power=1. if row=='buck' else .78
        return replace(q,shift=k((0,0),(.20,5),(.41,12),(.64,4),(1,0)),
            drop=k((0,0),(.18,9),(.39,-17),(.55,-8),(.74,12),(1,0))*power,
            pitch=k((0,0),(.18,-5),(.40,13),(.55,12),(.74,-7),(1,0))*power,
            rear=k((0,0),(.18,-12),(.41,37),(.54,30),(.68,-14),(.80,5),(1,0))*power,
            neck=k((0,0),(.18,-9),(.4,19),(.55,22),(.74,-13),(1,0))*power,
            head=k((0,0),(.18,-5),(.4,16),(.55,12),(.74,-10),(1,0))*power,
            hind_lift=k((0,0),(.18,0),(.41,105),(.54,85),(.70,0),(1,0))*power,
            hind_kick=k((0,0),(.18,0),(.41,-39),(.54,-36),(.70,8),(1,0))*power,
            tail=k((0,0),(.20,14),(.42,-45),(.58,-30),(.77,22),(1,0))*power,
            pressure=.92,mood=.83,jaw=4*math.sin(math.pi*t))
    if row=='hit':
        u=math.sin(math.pi*t);return replace(q,shift=-14*u,drop=5*u,pitch=-8*u,rear=9*u,neck=-16*u,head=-8*u,blink=u,jaw=8*u,tail=18*u)
    if row in ('death','death_idle'):
        u=smoothstep(t) if row=='death' else 1.
        return replace(q,drop=54*u,pitch=8*u,rear=-8*u,neck=12*u,head=4*u,death=u,
                       blink=u,pressure=.35*(1-u),tail=-12*u,jaw=5*u)
    return q


def saddle(c):
    # Saddle tree, pommel, raised cantle, seat and the stitched skirt are
    # readable in profile; the seat is actually above the engine shell.
    c.poly([(-55,3),(-46,-6),(34,-5),(52,3),(48,13),(-50,16)],BLACK,INK,1.7)
    c.poly([(-47,-1),(-32,2),(33,0),(47,-1),(48,30),(34,41),(-34,41),(-50,30)],LEATHER_D,INK,2.1)
    c.poly([(-41,4),(-30,7),(30,5),(40,4),(40,26),(31,33),(-31,33),(-42,25)],LEATHER,INK,1.5)
    c.line([(-38,10),(-37,24),(-29,29),(29,29),(36,24),(36,10)],GOLD,1.6)
    # Stitched piping along the skirt (not lettering).
    for x in range(-28,30,7):c.line([(x,35),(x+3,35)],HORN_D,1.1)
    curve(c,[(-54,-10),(-58,-18),(-59,-27),(-54,-31),(-47,-33),(-43,-27),(-38,-18),
             (-26,-11),(5,-14),(24,-16),(32,-18),(33,-26),(39,-29),
             (47,-32),(51,-27),(52,-21),(51,-11),(52,-3),(47,1),
             (25,6),(-25,7),(-42,2),(-50,0),(-53,-5),(-54,-10)],LEATHER,INK,2.6)
    c.line([(-53,-25),(-47,-22),(-38,-12),(-23,-7),(9,-9),(27,-12),(43,-22)],LEATHER_L,2.8)
    c.line([(-43,0),(-23,3),(20,3),(45,-2)],GOLD,1.8)
    # Grab horn: a real saddle horn silhouette for the rodeo rider.
    c.poly([(35,-25),(34,-39),(41,-44),(47,-40),(48,-25)],LEATHER_D,INK,1.7)
    c.oval((41,-42),11,5,LEATHER_L,INK,1.5)
    c.line([(35,-44),(43,-45),(48,-43)],HORN_L,1.4)
    # Championship plate, symmetrical so facing does not invert lettering.
    c.oval((0,20),18,12,BRASS_D,INK,1.7);c.oval((0,20),14.5,9,GOLD,INK,1.2)
    star(c,(0,20),7,LEATHER_D,INK,points=5)
    for x in (-28,28):rivet(c,x,20,2.5,GOLD)


def skull(c):
    # Deep forehead plate, broad square muzzle, heavy brow. Not a horse's
    # long tapered snout: the muzzle is broad and the face slopes downward.
    curve(c,[(-21,-20),(-7,-37),(14,-39),(33,-31),(46,-22),(51,-3),(57,10),
             (61,23),(53,33),(41,33),(22,36),(4,26),(-11,16),(-25,10),(-31,-6),(-21,-20)],GUN,INK,2.6)
    c.poly([(-15,-24),(0,-33),(20,-34),(35,-26),(46,-12),(44,-5),(21,-14),(-9,-12)],GUN_L,INK,1.6)
    c.line([(-9,-26),(3,-30),(19,-30),(31,-24)],GREY_L,2.2)
    # Bronze forehead shield, with a tiny WRF-style star instead of text.
    c.poly([(21,-29),(34,-22),(41,-9),(35,-2),(25,-12),(16,-22)],BRASS_D,INK,1.4)
    star(c,(28,-20),4.7,GOLD,None,points=4)
    # Thick cheek and the covered jaw hinge.
    c.poly([(-25,-3),(-10,-12),(13,-10),(24,6),(17,21),(-6,23),(-23,11)],IRON,INK,1.8)
    c.disk((-3,10),12,BLACK,INK,1.3);c.disk((-3,10),8.8,BRASS_D,INK,1.4);c.disk((-3,10),4,STEEL,INK,1.)
    # Distinct broad, squared-off rubber/steel nose block.
    c.poly([(29,-4),(47,-6),(57,5),(64,18),(60,29),(48,34),(27,28),(20,16)],GUN_D,INK,2.2)
    c.poly([(31,1),(46,-1),(55,7),(59,16),(54,23),(34,21),(26,13)],GREY,INK,1.5)
    c.line([(32,3),(45,2),(53,9)],GREY_L,2.0)
    c.oval((44,9),6.5,3.8,BLACK,INK,1.1,15);c.oval((56,15),3.5,2.4,BLACK,INK,.9,32)
    c.line([(30,25),(46,29),(58,25)],BLACK,1.7)
    for x,y in [(-19,-6),(-12,16),(16,14),(25,-28),(35,23)]:rivet(c,x,y,2.1,BRASS)


def jaw(c):
    c.poly([(-7,-5),(12,-4),(33,5),(57,10),(61,18),(55,25),(31,23),(11,18),(-8,7)],GUN_D,INK,2.2)
    c.poly([(2,7),(19,11),(43,17),(55,15),(51,21),(30,20),(9,14)],IRON,None)
    c.line([(3,0),(23,6),(46,12)],STEEL,1.7)
    rivet(c,0,0,3.,BRASS)


def saddle_socket(q):
    """Seat center in right-facing frame coordinates, for a future rider."""
    _, _, rear, _ = geometry(q)
    return rear((-48,-67))


def geometry(q):
    """Evaluate rigid chassis and actual reachable four-leg endpoints."""
    origin=(CX+q.shift,GROUND-104+q.drop)
    def front(p):return add(origin,rot(p,q.pitch))
    def rear(p):return add(origin,rot(p,q.pitch+q.rear))
    requested={}
    for hind in (False,True):
        for far in (True,False):
            name=('far_' if far else 'near_')+('hind' if hind else 'fore')
            # Stable physical side identities; near/far project with an
            # intentional 16-px fore/aft offset in the profile view.
            off=24 if far else -5
            root=(rear if hind else front)((-77+off,4) if hind else (60+off,-1))
            center=(-82 if hind else 67)+off
            lift=0.;pitch=0.;x=center
            if q.stride:
                phase=q.gait + ((.48 if hind else 0)+(.16 if far else 0) if q.run else ((.5 if hind else 0)+(.5 if far else 0)))
                x,lift,pitch=sample_step(phase,center,22 if q.run else 15,22 if q.run else 13,stance=.58 if q.run else .64,pitch_per_lift=.5)
            if hind:
                lift+=q.hind_lift*(.92 if far else 1.);x+=q.hind_kick+8*q.charge
                if lift>4:pitch=-min(35.,lift*.40)
            else:
                x+=40*q.charge;lift+=q.fore_lift*(.8 if far else 1.)
                pitch+=min(14.,q.fore_lift*.6)
            x+=(-20 if hind else 24)*q.death
            # Correct foot target by the rotated sole's lowest point.
            bottom=max(rot(p,pitch)[1] for p in ((-17,13),(18,13),(-21,8),(21,7)))
            goal=(CX+x,GROUND-bottom-lift)
            requested[name]=(root,goal,pitch,lift,hind)
    # Keep stance feet within reach even through pitch, charge and rear
    # articulation. The same small suspension compression moves BOTH
    # chassis halves, and every attachment follows that corrected origin.
    reach=UPPER+LOWER-1.
    correction=0.
    for root,goal,_,lift,_ in requested.values():
        dx=goal[0]-root[0]
        correction=max(correction,goal[1]-root[1]-math.sqrt(max(0.,reach*reach-dx*dx)))
    origin=add(origin,(0.,correction))
    legs={}
    for name,(root,goal,pitch,_,hind) in requested.items():
        root=add(root,(0.,correction))
        # Both physical sides bend the same anatomical way. Front elbow
        # back; hind stifle forward. The shared solver enforces lengths.
        knee,ankle=two_bone_ik_points(root,goal,UPPER,LOWER,pole=(1.,0.) if hind else (-1.,0.),fold_margin=8.,extension_margin=.5)
        legs[name]=(root,knee,ankle,pitch,goal)
    return origin,front,rear,legs


def view_frame(q,face=1,*,inspect=False):
    q=replace(q,blink=round(q.blink*8)/8,mood=round(q.mood*8)/8,pressure=round(q.pressure*8)/8)
    c=PartScene(sys.modules[__name__],subpixel=True)
    origin,front,rear,legs=geometry(q)
    records={}
    def angle(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    def mount(name,at,paint,key=None,deg=0.,parent=None):
        p=(CX+face*(at[0]-CX),at[1]); records[name]=(p,deg*face)
        c.bind(name, p, degrees=deg * face, parent=parent)
        with c.part(name, key=(name, face, key)):
            if not c.cached:paint(Profile(c,face))
    def bearing(name,at,r,far,parent):mount(name,at,lambda d:joint(d,r,far),(r,far),parent=parent)
    def leg(name):
        root,knee,ankle,pitch,_=legs[name];far=name.startswith('far');fore=name.endswith('fore')
        parent='front_chassis' if fore else 'rear_chassis'
        a,b=angle(root,knee),angle(knee,ankle)
        mount(name+'_upper',root,lambda d:upper(d,UPPER,fore,far),far,a,parent)
        mount(name+'_lower',knee,lambda d:lower(d,LOWER,fore,far),far,b,name+'_upper')
        bearing(name+'_knee',knee,10 if not far else 8,far,name+'_upper')
        bearing(name+'_ankle',ankle,8,far,name+'_lower')
        mount(name+'_hoof',ankle,lambda d:hoof(d,far),far,pitch,name+'_lower')
        bearing(name+'_socket',root,17 if fore else 15,far,parent)
    # Draw the far legs behind both shells. Stable names and pivots survive
    # left-facing rendering; all mechanical ornament is bilaterally symmetric.
    leg('far_hind');leg('far_fore')
    # Tail is a three-link chain anchored to the rump, never a floating arrow.
    pos=rear((-106,-31)); a=q.pitch+q.rear+205+q.tail
    for j,L in enumerate((21.,19.,17.)):
        name='tail_'+str(j);parent='rear_chassis' if j==0 else 'tail_'+str(j-1)
        mount(name,pos,lambda d,L=L:tail_link(d,L),L,a,parent)
        pos=add(pos,vec(L,a));a+=(-8+q.tail*.18) if j==0 else -15
    mount('tail_tuft',pos,tail_tuft,deg=a,parent='tail_2')
    mount('rear_chassis',origin,rear_shell,deg=q.pitch+q.rear,parent='front_chassis')
    # The main axle bearing belongs to the front chassis. Rear rotation is
    # about this exact point. Opposing actuator halves are fixed-length
    # overlapping components with a continuously sliding contact.
    mount('front_chassis',origin,front_shell,deg=q.pitch)
    bearing('bucking_pivot',origin,25,False,'front_chassis')
    a=front((24,20)); b=rear((-38,15)); theta=angle(a,b)
    mount('buck_cylinder',a,lambda d:beam(d,42,7,IRON),deg=theta,parent='front_chassis')
    mount('buck_rod',b,lambda d:beam(d,38,3.8,PISTON),deg=theta+180,parent='rear_chassis')
    bearing('cylinder_pin',a,7,False,'front_chassis');bearing('rod_pin',b,7,False,'rear_chassis')
    # Saddle uses the same rear pose as the chassis (and the semantic seat).
    sat=rear((-48,-57));sa=q.pitch+q.rear
    mount('saddle',sat,saddle,deg=sa,parent='rear_chassis')
    st=rear((-24,-28));mount('stirrup',st,stirrup,deg=sa*.38+4*math.sin(math.tau*q.time),parent='saddle')
    # Neck, head, ears and curved horns are independently articulated parts.
    nr=front((80,-39));na=q.pitch+q.neck-9
    h=add(nr,vec(45,na));ha=na+q.head
    def hp(p):return add(h,rot(p,ha))
    mount('neck',nr,neck,deg=na,parent='front_chassis')
    mount('ear_far',hp((-15,-18)),lambda d:ear(d,True),True,ha-8,'head')
    mount('horn_far',hp((17,-29)),lambda d:horn(d,True),True,ha+14,'head')
    mount('jaw',hp((-4,9)),jaw,deg=ha+q.jaw,parent='head')
    mount('head',h,skull,deg=ha,parent='neck')
    mount('ear_near',hp((-19,-16)),lambda d:ear(d,False),False,ha+4,'head')
    mount('horn_near',hp((-3,-32)),lambda d:horn(d,False),False,ha-7,'head')
    mount('eye',hp((17,-5)),lambda d:eye(d,q.blink,q.mood),(q.blink,q.mood),ha,'head')
    mount('nose_ring',hp((55,32)),nose_ring,deg=ha*.35+4*math.sin(math.tau*q.time),parent='head')
    leg('near_hind');leg('near_fore')
    # Small pressure gauge by the engine intake, not a decorative lamp on
    # every joint. The gauge needle is a separate rigid rotating pointer.
    gauge_at=front((-15,-27))
    def gauge(d):
        d.disk((0,0),9.5,BRASS_D,INK,1.3);d.disk((0,0),7,TEAL_D,INK,1.)
        for aa in (205,250,295,340):d.line([vec(4.5,aa),vec(6,aa)],TEAL,1.)
    mount('pressure_gauge',gauge_at,gauge,deg=q.pitch,parent='front_chassis')
    mount('pressure_needle',gauge_at,lambda d:d.line([(0,0),(5,0)],HORN_L,1.5),deg=q.pitch+205+135*q.pressure,parent='pressure_gauge')
    # Pressure relief puffs originate at the nose, with no detached floor shadow.
    if q.pressure>.6 and q.death<.5:
        for j in range(3):
            u=(q.time*2+j/3)%1;size=round(3+6*u);alpha=int((100+45*q.pressure)*(1-u))//16*16
            if alpha<16:continue
            p=hp((56+14*u,13-5*u))
            def steam(d,size=size,alpha=alpha):
                d.oval((0,0),size,size*.64,(195,207,203,alpha),None)
                d.oval((-size*.24,-size*.18),size*.6,size*.42,(235,236,222,alpha),None)
            mount('snort_'+str(j),p,steam,(size,alpha),ha,parent='head')
    if q.death>.15:
        def damage(d):
            d.line([(9,-69),(20,-56),(14,-43),(27,-33)],BLACK,2.8)
            d.line([(11,-68),(22,-56),(16,-43)],STEEL_L,1.3)
            d.line([(75,-15),(63,-8),(68,1),(54,8)],BLACK,2.5)
        mount('damage',origin,damage,deg=q.pitch,parent='front_chassis')
    # In collapse only, settle the lowest painted part onto the ground.
    im=c.finish(ground_lock=q.death>.0)
    return (im,records) if inspect else im


def render_frame(row,i,n):
    base = MIRROR_OF.get(row, row)
    face = -1 if row in MIRROR_OF else 1
    if base == 'transform':
        frame = transformation.frame_at(1. - frame_phase(i, n, loop=False), face)
        return ARRIVAL_LAYOUT.frame(frame, arrival=True)
    return ARRIVAL_LAYOUT.frame(view_frame(pose_for(base, i, n), face))


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=ARRIVAL_LAYOUT.size,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(ARRIVAL_LAYOUT.pose_box(BODY_BOX),w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
