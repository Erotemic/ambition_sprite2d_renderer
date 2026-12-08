"""Person-sized triped, an alien with mineral armor and living manipulators.

The three physical legs are arranged around the ventral core in object space.
Shared spatial IK and stance/swing trajectories pose each upper and lower limb;
projection and depth order change with yaw. The carapace, eyes, core, limb
plates, joints and articulated tendrils are reusable runtime tracks. Nothing
here simulates movement or assigns a faction or combat capability.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (add, sub, frame_phase, rotate_point, smoothstep,
                              two_bone_ik_spatial, yaw_camera)
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'triped_walker'
FRAME_SIZE = (248, 210)
CX, GROUND = 124., 191.
BODY_BOX = (52., 26., 196., 192.)
SIDE_YAW = 62.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/12 for i in range(13))
LEG_LENGTHS = (50., 80.)
BASE_ROWS = [('idle', 12, 100), ('walk', 24, 50), ('run', 18, 42),
             ('turnaround', 13, 45), ('talk', 12, 95), ('notice', 8, 65),
             ('windup', 8, 65), ('attack_side', 14, 55), ('hit', 6, 75),
             ('death', 14, 85), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','talk'}
# Reusable part poses are interpolated in the continuous motion rows. Turns
# have distinct yaw-dependent art and depth ordering at each sampled view.
TWEENS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
ACTOR_METADATA = {
    'actor': {'character_id':'npc_triped_walker','display_name':'Triped'},
    'body': {'body_plan':'Multileg','body_kind':'Standard','mass_class':'Medium',
             'locomotion_hint':'Walk', 'traits':['alien','triped','biomechanical','tendrils']},
    'visual': {'default_pose':'idle','portrait':{'animation':'talk','frame':0}},
    'tags':['alien','triped','townsfolk'],
    'authoring_description': ('An intelligent person-sized tripod with a swept segmented '
        'mineral carapace, cyan sensory organs, dark living joints and magenta '
        'manipulators. The reference is a biological or hybrid retro alien, not '
        'a piloted giant vehicle.'),
    'animation_bindings': {semantic:{'animation':row,'events':[]} for semantic,row in (
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'), ('dialogue.talk','talk'),
        ('combat.notice','notice'), ('combat.windup','windup'),
        ('action.melee.primary','attack_side'), ('combat.hurt','hit'),
        ('combat.death','death'))},
}

INK = '#20212b'
DARK = '#2b303d'
DEEP = '#181f2a'
METAL = '#475665'
STEEL = '#6d8291'
STEEL_LIGHT = '#a2b8c0'
BONE_DARK = '#857d70'
BONE = '#c6b79e'
IVORY = '#e6d8bd'
LITE = '#fff5dc'
GOLD_DARK = '#765940'
GOLD = '#bd9862'
GOLD_LIGHT = '#e8ca89'
ORGAN_DARK = '#482d49'
ORGAN = '#83556f'
ORGAN_LIGHT = '#c98aa0'
TENDON = '#523c55'
AQUA_DARK = '#1e7183'
AQUA = '#36dce5'
AQUA_LIGHT = '#c2ffff'

# Radial leg names are anatomical, not "near"/"far" camera labels.
# A forward leg and two rear legs yield a recognizably tripedal stance.
LEGS = (('fore',0.),('port',120.),('starboard',240.))

@dataclass(frozen=True)
class Pose:
    phase: float = 0.
    stride: float = 0.
    lift: float = 0.
    bob: float = 0.
    pitch: float = 0.
    reach: float = 0.
    recoil: float = 0.
    alert: float = 0.
    dead: float = 0.
    talk: float = 0.


def pose(row,t):
    a=math.tau*t
    if row=='idle': return Pose(t,bob=.8*math.cos(a),pitch=1.1*math.sin(a))
    if row=='talk': return Pose(t,bob=.9*math.sin(a*2),pitch=-3+2*math.sin(a),talk=.5+.5*math.sin(a*3))
    if row in ('walk','run'):
        run=row=='run'
        return Pose(t,stride=19. if run else 13.,lift=15. if run else 10.,
                    bob=(10. if run else 6.)-2*math.cos(3*a),pitch=(8. if run else 3.)+2*math.sin(a))
    if row=='notice':
        v=math.sin(math.pi*t)
        return Pose(t,bob=-2*v,pitch=-6*v,alert=v)
    if row=='windup':
        v=smoothstep(t)
        return Pose(t,bob=8*v,pitch=-13*v,reach=-.8*v,alert=v,recoil=-3*v)
    if row=='attack_side':
        # Uncoil a front manipulator, then withdraw. A separate future move
        # contract would own real range and damage; there is no baked beam.
        v=math.sin(math.pi*min(1.,t/.77)) if t<.77 else 0.
        return Pose(t,bob=8*(1-smoothstep(t/.3)),pitch=-13*(1-smoothstep(t/.3))+10*v,
                    reach=-.8*(1-smoothstep(t/.22))+1.55*v,alert=v,recoil=5*v)
    if row=='hit':
        v=(1-smoothstep(t))
        return Pose(t,bob=10*v,pitch=-14*v,recoil=-5*v,alert=v)
    if row in ('death','death_idle'):
        v=smoothstep(t) if row=='death' else 1.
        return Pose(t,bob=93*v,pitch=16*v,dead=v,reach=-.55*v)
    return Pose(t)


def spline(c,pts,fill,edge=INK,w=1.4):
    c.spline_polygon(pts,fill,edge,w,steps=5)


def leg_plate(c,length,upper,far):
    """Sculpted limb along +y, fixed physical length, pivot at its joint."""
    # The socket and exposed connective tissue remain visible between plates.
    r=6.1 if upper else 5.5
    end=length
    core=ORGAN_DARK if far else TENDON
    c.spline_line([(0,0),(-1.4,end*.33),(0,end*.78),(0,end)],INK,r*1.65,steps=5)
    c.spline_line([(0,0),(-1.4,end*.33),(0,end*.78),(0,end)],core,r*1.22,steps=5)
    c.spline_line([(-2,3),(-2.8,end*.36),(-1.1,end*.83)],ORGAN if far else ORGAN_LIGHT,1.15,steps=5)
    if upper:
        contour=[(-4,10),(-8,15),(-10,24),(-7,33),(-3,end-9),(1.5,end-5),(4,end-13),(7,25),(8,14),(3,8)]
        spline(c,contour,DARK if far else METAL,INK,1.6)
        spline(c,[(-4,12),(-7,17),(-8,24),(-4,33),(-2,end-10),(1,end-9),(3,end-16),(5,24),(5,15),(2,10)],METAL if far else BONE_DARK,None)
        spline(c,[(-4,13),(-6,19),(-6,26),(-2,33),(-1,end-15),(1,29),(3,19),(2,12)],STEEL if far else IVORY,None)
        c.spline_line([(-7,18),(-6,30),(-3,end-10)],GOLD_DARK if far else GOLD,1.4,steps=5)
        c.spline_line([(5,16),(7,26),(3,end-12)],DEEP,1.0,steps=5)
        # The leading edge has a raised sculpted crest and an overlapping
        # smaller shell scale beside the exposed sinew.
        spline(c,[(-7,17),(-10,23),(-7,32),(-4,end-7),(-5,32),(-5,24)],
               METAL if far else BONE,INK,.8)
        c.spline_line([(-8,21),(-6,29),(-4,end-11)],STEEL_LIGHT if far else LITE,.7,steps=5)
        c.oval((2,19),2.7,5.8,DARK,INK,1.,angle=-12)
        c.oval((1.7,18),1.25,3.5,AQUA_DARK if far else AQUA,None,angle=-12)
    else:
        # Tall narrow scythe-like tibial carapace; ends taper to a dark foot.
        contour=[(-5,5),(-7,13),(-8,24),(-6,end*.51),(-3,end*.80),(-1.6,end-1),
                 (1.8,end-2),(3.5,end*.72),(5,end*.40),(6,12),(3,5)]
        spline(c,contour,DARK if far else METAL,INK,1.55)
        spline(c,[(-4,8),(-5,16),(-5.5,25),(-3,end*.50),(-.9,end-5),(1.2,end-4),
                  (2.6,end*.57),(3.7,14),(2,7)],METAL if far else BONE_DARK,None)
        spline(c,[(-3,10),(-4,20),(-3,31),(-1.1,end*.58),(.1,end*.74),(1,end*.43),(1.6,11)],STEEL if far else IVORY,None)
        c.spline_line([(5,11),(5,end*.32),(2,end*.71)],GOLD_DARK if far else GOLD,1.05,steps=5)
        c.line([(-4,end*.48),(-.7,end*.54),(2.8,end*.5)],METAL,1.)
        spline(c,[(-3,end*.54),(-2.6,end*.66),(-1.6,end*.88),(-.6,end*.98),
                  (.5,end*.81),(.5,end*.62)],STEEL if far else BONE_DARK,INK,.7)
        c.line([(-2,end*.62),(-1.4,end*.82)],STEEL_LIGHT if far else IVORY,.7)
        # A pointed mineral spur on the back of the tibia, an uneven layered
        # silhouette rather than a symmetric cast metal rod.
        spline(c,[(4,end*.29),(7,end*.35),(6,end*.47),(2,end*.62),(3,end*.43)],
               METAL if far else BONE_DARK,INK,.9)
        c.line([(5,end*.35),(4.3,end*.47)],STEEL if far else GOLD_LIGHT,.8)
    # Joint collar at the articulation: distinct anatomy, not a straight rod.
    c.oval((0,2),r*.91,r*.82,DARK,INK,1.5)
    c.oval((-.6,1.0),r*.63,r*.55,STEEL if far else METAL,GOLD_DARK if far else GOLD,1.)
    c.oval((-1.3,-.3),r*.28,r*.20,STEEL_LIGHT,None)
    c.disk((1.1,2),1.4,DEEP,None)


def limb(c,name,a,b,length,upper,far):
    dx,dy=sub(b,a)
    span=math.hypot(dx,dy)
    with c.part(name,key=('limb',upper,far),at=a,degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.05,span/length)):
        if not c.cached: leg_plate(c,length,upper,far)


def foot_art(c,yaw,radial,far):
    # Three organic talons, their orientation comes from the radial leg.
    P,_=yaw_camera(yaw,0,depth_to_y=.12)
    a=math.radians(radial)
    def p(lateral,down,forward):
        return P((lateral*math.cos(a)+forward*math.sin(a),down,
                  forward*math.cos(a)-lateral*math.sin(a)))
    c.oval((0,1),2.7,3.2,DARK,INK,1.05)
    for lateral,forward in ((-2.8,5),(2.8,5),(0,8),(0,-3)):
        base=p(lateral*.18,.8,forward*.1); mid=p(lateral*.7,3.2,forward*.64); tip=p(lateral,3.3,forward)
        c.spline_line([base,mid,tip],INK,4.1,steps=5)
        c.spline_line([base,mid,tip],METAL if far else STEEL,2.6,steps=5)
        c.line([(mid[0],mid[1]-.65), (tip[0],tip[1]-.4)],STEEL if far else BONE, .85)


def shell_art(c,yaw):
    """Low swept prow, overlapping chitin plates and a dark structural rim."""
    sin=math.sin(math.radians(yaw)); face=1 if sin>=0 else -1
    u=abs(sin)
    def path(front,side):
        return [(face*(a+(x-a)*u),b+(y-b)*u) for (a,b),(x,y) in zip(front,side)]
    def patch(front,side,color,edge=INK,w=1.2):
        spline(c,path(front,side),color,edge,w)
    front=[(-34,2),(-29,-10),(-17,-21),(0,-25),(17,-21),(29,-10),(34,2),(21,6),(0,5),(-21,6)]
    side=[(-46,-6),(-39,-16),(-24,-24),(-7,-25),(14,-20),(32,-10),(47,8),(36,11),(8,5),(-27,-2)]
    patch(front,side,DEEP,INK,2.)
    patch([(-33,0),(-28,-11),(-16,-22),(0,-26),(16,-22),(28,-11),(33,0),(20,3),(0,2),(-20,3)],
          [(-45,-8),(-37,-18),(-23,-26),(-6,-26),(15,-21),(32,-11),(46,6),(35,7),(8,1),(-26,-4)],BONE_DARK,INK,1.45)
    # Cream dorsal armor flows over a dark, blue-black frontal rim.
    patch([(-31,-1),(-26,-12),(-16,-21),(0,-24),(16,-21),(26,-12),(31,-1),(21,1),(0,-2),(-21,1)],
          [(-43,-9),(-36,-18),(-22,-24),(-6,-24),(14,-20),(31,-11),(43,4),(31,2),(9,-5),(-26,-7)],BONE,None)
    patch([(-26,-4),(-21,-14),(-10,-21),(0,-24),(10,-21),(21,-14),(26,-4),(12,-7),(0,-8),(-12,-7)],
          [(-38,-11),(-30,-19),(-17,-24),(-2,-23),(13,-18),(26,-11),(35,-2),(17,-5),(2,-12),(-21,-12)],IVORY,None)
    # The forward brow is a long mineral blade, visibly overlapping the eyes.
    patch([(-34,1),(-27,-6),(-17,-7),(0,-4),(17,-7),(27,-6),(34,1),(21,5),(0,4),(-21,5)],
          [(-45,-7),(-31,-7),(-17,-10),(1,-6),(20,-6),(35,-2),(47,7),(35,10),(10,2),(-27,-3)],METAL,INK,1.25)
    patch([(-30,-1),(-23,-5),(-14,-5),(0,-2),(14,-5),(23,-5),(30,-1),(19,1),(0,1),(-19,1)],
          [(-41,-7),(-31,-7),(-17,-8),(2,-5),(19,-4),(33,0),(43,6),(32,7),(9,0),(-26,-5)],STEEL,None)
    # Long swept gold seams and dark vents, instead of circular side panels.
    c.spline_line(path([(-31,1),(-16,2),(0,3),(16,2),(31,1)],[(-43,-6),(-25,-4),(-3,-1),(22,4),(44,7)]),GOLD_LIGHT,1.3,steps=6)
    patch([(-25,-9),(-22,-15),(-14,-16),(-11,-12),(-17,-8),(-23,-7)],
          [(-32,-17),(-23,-20),(-11,-20),(-5,-16),(-17,-14),(-29,-12)],DARK,GOLD_DARK, .85)
    patch([(25,-9),(22,-15),(14,-16),(11,-12),(17,-8),(23,-7)],
          [(25,-10),(17,-16),(7,-17),(9,-13),(18,-9),(29,-5)],DARK,GOLD_DARK,.85)
    c.spline_line(path([(-23,-10),(-19,-13),(-15,-13)],[(-29,-16),(-21,-18),(-12,-17)]),AQUA,1.35,steps=5)
    c.spline_line(path([(23,-10),(19,-13),(15,-13)],[(24,-9),(18,-13),(10,-15)]),AQUA,1.1,steps=5)
    c.spline_line(path([(-11,-21),(-15,-14),(-17,-8)],[(-8,-24),(-3,-18),(-5,-9)]),BONE_DARK,1.,steps=5)
    c.spline_line(path([(11,-21),(15,-14),(17,-8)],[(12,-20),(17,-16),(19,-6)]),BONE_DARK,1.,steps=5)
    c.spline_line(path([(-7,-23),(0,-24),(7,-23)],[(-24,-23),(-8,-25),(8,-22)]),LITE,1.7,steps=5)
    # Thin overlapping ridge, asymmetric by view but physically mirrored.
    patch([(-14,-20),(-5,-25),(5,-25),(14,-20),(8,-19),(0,-23),(-8,-19)],
          [(-29,-19),(-15,-27),(1,-28),(18,-21),(8,-20),(-8,-24),(-23,-18)],
          IVORY,BONE_DARK,.85)
    c.spline_line(path([(-30,-1),(-23,1),(-18,1)],[(-41,-5),(-31,-2),(-25,-2)]),AQUA,1.25,steps=5)

def core_art(c,yaw):
    facing=math.sin(math.radians(yaw))
    x=facing*6
    # The exposed mantle hangs below the armor. Curved ribs and skin folds
    # contrast the harder shell. All are attached rather than a generic blob.
    spline(c,[(-26,-1),(-22,7),(-13,16),(-5,24),(9,22),(23,15),(27,6),(14,-6),(-14,-7)],DEEP,INK,1.7)
    spline(c,[(-17,3),(-14,12),(-6,19),(6,21),(14,16),(19,8),(11,2),(-10,-1)],ORGAN_DARK,INK,1.1)
    for i in range(5):
        y=4+i*3.0
        w=12-i*1.35
        c.spline_line([(-w,y),(-w*.42,y+3),(x*.4,y+3.8),(w*.65,y+2.6),(w,y-.4)],ORGAN,2.6,steps=5)
        c.spline_line([(-w*.72,y+.1),(x*.3,y+2.5),(w*.55,y+1.7)],ORGAN_LIGHT,.65,steps=5)
    # Ventral shell flanges curl around the root sockets.
    for sign in (-1,1):
        spline(c,[(sign*24,2),(sign*25,9),(sign*18,19),(sign*10,23),(sign*15,13),(sign*17,4)],METAL,INK,1.2)
        c.line([(sign*22,5),(sign*20,12),(sign*13,20)],STEEL_LIGHT,1.1)


def face_art(c,yaw,alert,dead):
    P,depth=yaw_camera(yaw,0,depth_to_y=.10)
    face_x=math.sin(math.radians(yaw))*20.
    # Recessed mask across the frontal edge; under the brow, not on the cap.
    w=21-4*abs(math.sin(math.radians(yaw)))
    spline(c,[(face_x-w,4),(face_x-12,-1),(face_x+9,-1),(face_x+w,5),
              (face_x+w+2,13),(face_x+10,20),(face_x-10,20),(face_x-w,13)],DARK,INK,1.4)
    c.spline_line([(face_x-w+3,14),(face_x,19),(face_x+w-1,13)],GOLD,.95,steps=5)
    eyes=[]
    for lat,forward,ry in ((-13,23,4.0),(0,29,7.2),(13,23,4.0)):
        p=(lat,11.0,forward)
        q=P(p)
        # Lens normals fan outward: the eye on the hidden side is occluded.
        normal=math.degrees(math.atan2(lat,forward))
        vis=math.cos(math.radians(yaw+normal))
        if vis>.12: eyes.append((depth(p),q,ry,vis))
    for _,(x,y),r,vis in sorted(eyes):
        rx=max(1.8,r*(.67+.33*vis))
        c.oval((x,y),rx+2.6,r+2.3,DEEP,GOLD_DARK,1.2)
        c.oval((x,y),rx+1.1,r+1.0,STEEL,INK,.75)
        c.oval((x,y),rx,r,AQUA_DARK,DEEP,.65)
        if not dead:
            c.oval((x-.28,y-.3),rx*.8,r*.80,AQUA,None)
            c.oval((x-.6,y-.7),rx*.55,r*.65,AQUA_LIGHT,None)
            c.oval((x-rx*.37,y-r*.42),rx*.22,r*.24,LITE,None)
            c.spline_line([(x-rx*.75,y+r*.35),(x,y+r*.8),(x+rx*.68,y+r*.3)],AQUA_LIGHT,.75,steps=5)
        if alert: c.spline_line([(x-rx*.83,y-r*.4),(x,y-r*.92),(x+rx*.82,y-r*.4)],AQUA_LIGHT,1.1,steps=5)


def tendril_art(c,length,tip,far):
    # A tapered, ribbed organic flexible segment, not a mechanical cable.
    r=1.8 if tip else 2.65
    curve=1.5 if tip else .95
    body=[(-r,-1),(-r*1.05-curve,length*.25),(-r*.74-curve,length*.68),(-r*.35,length+1),
          (r*.35,length+1),(r*.72-curve,length*.68),(r*.83-curve,length*.25),(r,-1)]
    spline(c,body,ORGAN_DARK if far else ORGAN,INK,1.0)
    c.spline_line([(-r*.5,1),(-r*.58-curve,length*.38),(-r*.29-curve*.4,length*.82)],ORGAN if far else ORGAN_LIGHT,.95,steps=5)
    for k in (.42,.72):
        c.line([(-r*.77-curve,k*length),(r*.56-curve,k*length+1.0)],ORGAN_DARK,.55)
    if tip:
        c.oval((0,length-1),1.1,1.8,ORGAN_LIGHT,ORGAN_DARK,.55)
    else:
        c.oval((0,length-1),r*.65,r*.8,ORGAN,None)


def tendrils(c,p,yaw,center,pitch):
    # Object-space attachment positions on the ventral face. Each manipulator
    # has three named articulated parts with staggered bends and reach.
    P,depth=yaw_camera(yaw,0,depth_to_y=.1)
    facing=math.sin(math.radians(yaw))
    hand_roots=[(-15,19,22),(0,21,27),(15,19,22)]
    for k,root in sorted(enumerate(hand_roots),key=lambda q:depth(q[1])):
        a=add(center,rotate_point(P(root),pitch))
        far=depth(root)<9
        phase=math.tau*(p.phase+k*.17)
        swing=math.sin(phase)
        spread=-(k-1)*30*math.cos(math.radians(yaw))
        # Rest curl is shaped; the centre manipulator extends in attack.
        reach=p.reach*(1. if k==1 else .48)
        bends=(spread-13*facing+9*swing-36*reach*facing,
               spread-29*facing-(k-1)*22+9*swing-42*reach*facing,
               spread+35*facing+(k-1)*19+11*math.cos(phase)-46*reach*facing)
        if p.dead:
            target=(36*facing+spread, -55*facing+spread, 110*facing+spread)
            bends=tuple(x+(y-x)*p.dead for x,y in zip(bends,target))
        lengths=(15.,17.,14.)
        for j,(l,deg) in enumerate(zip(lengths,bends)):
            deg+=pitch+22*p.talk*math.sin(phase+j*.6)
            name=f'tendril{k}_{j}'
            with c.part(name,key=('tendril',j,far),at=a,degrees=deg):
                if not c.cached:tendril_art(c,l,j==2,far)
            a=add(a,rotate_point((0.,l-1.),deg))


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P,depth=yaw_camera(yaw,0.,depth_to_y=.08)
    facing=math.sin(math.radians(yaw))
    center=(CX+p.recoil*facing,GROUND-137.+p.bob)
    pitch=p.pitch*facing
    def project(v): return add(center,rotate_point(P(v),pitch))
    legs=[]
    for k,(name,angle) in enumerate(LEGS):
        a=math.radians(angle)
        radial=(math.sin(a),0.,math.cos(a))
        dx,lift,_=sample_step(p.phase+k/3.,0.,p.stride,p.lift,stance=.71 if p.stride<16 else .67) if p.stride else (0.,0.,0.)
        root=(radial[0]*16.,22.,radial[2]*16.)
        lateral=radial[0]*(67+5*p.dead)
        forward=radial[2]*(67+5*p.dead)+dx
        # Plant all stance feet on the actual screen ground in every view.
        q=project((lateral,0.,forward))
        foot_y=(GROUND-4.8-lift-q[1])/math.cos(math.radians(pitch))
        target=(lateral,foot_y,forward)
        bend=(.50 if k else -1.)*(1-p.dead)+.65*p.dead
        knee,ankle=two_bone_ik_spatial(root,target,*LEG_LENGTHS,
                                      (radial[0]*bend,-.20-1.6*p.dead,radial[2]*bend),
                                      fold_margin=.4,extension_margin=.3)
        legs.append((depth(root),name,angle,project(root),project(knee),project(ankle)))
    # Leg mounts are under the body, so the shell hides their root seams.
    for depth_value,name,angle,root,knee,ankle in sorted(legs):
        far=depth_value < -2.0
        limb(c,name+'_upper',root,knee,LEG_LENGTHS[0],True,far)
        limb(c,name+'_lower',knee,ankle,LEG_LENGTHS[1],False,far)
        with c.part(name+'_foot',key=('foot',round(yaw,4),angle,far),at=ankle):
            if not c.cached: foot_art(c,yaw,angle,far)
    with c.part('core',key=('core',round(yaw,4)),at=center,degrees=pitch):
        if not c.cached:core_art(c,yaw)
    tendrils(c,p,yaw,center,pitch)
    with c.part('face',key=('face',round(yaw,4),p.alert>.35,p.dead>.65),at=center,degrees=pitch):
        if not c.cached:face_art(c,yaw,p.alert>.35,p.dead>.65)
    with c.part('shell',key=('shell',round(yaw,4)),at=center,degrees=pitch):
        if not c.cached:shell_art(c,yaw)
    return c.finish()


def render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,base in LOOPS)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else (-SIDE_YAW if left else SIDE_YAW)
    return render_pose(pose(base,t),yaw)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
        mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,tween_rows=TWEENS,
        row_looping={r:r in LOOPS for r,_,_ in BASE_ROWS})
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
                                tween_rows=TWEENS,require_parts=True)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
