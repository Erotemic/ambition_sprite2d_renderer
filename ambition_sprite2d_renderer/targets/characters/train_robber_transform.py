"""Mechanical transformation prototype: one fixed set of parts, two poses.

No silhouette crossfade, scale change, frame replacement or hidden spare limbs.
The rail and robot configurations are both evaluated by the same FK chain.
The rail configuration intentionally differs from the old three-driver train:
its four driving wheels are the robot's thigh and calf wheels, and its
leading/trailing small wheels are the wheels in the robot's boots. The
rail pilot folds back to become the robot's waist guard. This is a
planar kinematic design study, not yet a replacement gameplay actor.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import sys

from ...authoring.part_flipbook import publish_rig_flipbook, keep_distinct
from ...authoring.sheet_build import build_sheet, rendering_canonical_only
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, rotate_point as rot, smooth_track as track, smoothstep as smooth, vec as polar
from ...authoring.rig import clamp, direction_degrees, frame_phase, sub, two_bone_ik_points
from ...authoring.rig import lerp as mix
from . import _train_robber_parts as parts
from ._train_robber_parts import BOILER, BOILER_D, BOILER_L, DRIVER_RADIUS, GLASS, GLASS_D, wheel
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L,
    STEEL, STEEL_L, beam, box, paint_part, rivet,
)

TARGET_NAME = 'train_robber_transform'
FRAME_SIZE = (660, 550)
CX, GROUND = 330., 510.
BODY_BOX = (CX-174, 26, CX+180, GROUND+1)
BODY_FRAMES, HAT_FRAMES = 40, 12
BODY_END = BODY_FRAMES/(BODY_FRAMES+HAT_FRAMES)
FRAME_COUNT = BODY_FRAMES + HAT_FRAMES + 1
FRAME_MS = 60
BASE_ROWS = [('idle',1,120),('transform',FRAME_COUNT,FRAME_MS),('robot_idle',1,120),('revert',FRAME_COUNT,FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
THIGH, SHIN, ARM, FORE = 85.,85.,65.,70.
DRIVER_OFFSET = 45.
BOOT_RADIUS = 19.
INNER_DRIVER_RADIUS = 33.
# The inner pair of rail drivers occupies the long space between the two
# original drivers. In the biped the same wheels sit on the upper legs.
# Both axles use rigid swing links attached to the actual hip bearings.
INNER_DRIVER_RAIL_X = 49.

# Both configurations retain the same axle. Its small wheel is 20 px below
# the ankle; the deployed shoe sole carries weight below that plane.
BOOT_SUPPORT = 20.
_RAIL_SLOPE = math.asin((DRIVER_RADIUS-BOOT_SUPPORT)/(SHIN-DRIVER_OFFSET))
_RAIL_DRIVER_Y = THIGH*math.sin(math.radians(22.)) + DRIVER_OFFSET*math.sin(_RAIL_SLOPE)
_INNER_RAIL_Y = _RAIL_DRIVER_Y + DRIVER_RADIUS - INNER_DRIVER_RADIUS
INNER_HANGER = math.hypot(INNER_DRIVER_RAIL_X-28., _INNER_RAIL_Y)
INNER_RAIL_ANGLE = math.degrees(math.atan2(_INNER_RAIL_Y,INNER_DRIVER_RAIL_X-28.))
_OUTER_RAIL_X = 28. + THIGH*math.cos(math.radians(22.)) + DRIVER_OFFSET*math.cos(_RAIL_SLOPE)
COUPLING_LINK = .5*math.hypot(_OUTER_RAIL_X-INNER_DRIVER_RAIL_X, _RAIL_DRIVER_Y-_INNER_RAIL_Y)

PILOT_LINK = 125.
PILOT_REST = (234., 34.)
SHOE_HINGE = (-25., -2.)
SHOE_HULL = ((-4,-9),(25,-9),(37,-4),(65,4),(75,12),(72,28),(-6,28),(-8,14))
PILOT_HULL = ((-24,-11),(24,-11),(48,38),(39,43),(-39,43),(-48,38))

ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME, 'display_name':'Train Robber (Transformation Study)'},
    'body': {'body_plan':'Biped','body_kind':'Wide','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':['western','mechanical','locomotive','robot']},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': ['western','mechanical','locomotive','robot','prototype'],
    'authoring_description':'One fixed mechanical assembly unfolds from a four-driver locomotive into a biped. A two-link carrier transfers the forward cowcatcher to the hips; hinged rail splash guards deploy into load-bearing boots. The freight arms dock along the tender and boiler; a sliding armored faceplate conceals the eye on the rails and becomes a gorget. Hinged arm shields form the opaque locomotive bodywork and the split running board becomes thigh armor. Independent staged joint tracks reveal the robot without replacing parts. Swinging heel carriers retract the shoes behind the chassis, then deploy them below the truck wheels. After the body locks, two hinged helmet leaves swing outward and a recessed crown rises to form an armored cowboy hat.',
    'gameplay_description':'Visual transformation study; no collision or gameplay mode switching is defined.',
    'animation_bindings': {'default':{'animation':'idle','events':[]}},
}


def boiler(c):
    # One longitudinal pressure vessel. Rotating it 90 degrees produces the
    # train profile; the side inspection plate remains the robot breastplate.
    curve(c,[(-46,-3),(-56,-12),(-57,-30),(-57,-50),(-58,-87),(-58,-125),(-57,-143),
             (-56,-155),(-28,-160),(-4,-160),(16,-160),(35,-155),(38,-143),
             (40,-124),(39,-78),(38,-42),(37,-20),(35,-4),(31,1),
             (12,7),(-24,7),(-46,-3)],BOILER,INK,2.8)
    c.poly([(-58,-132),(-49,-145),(-38,-136),(-35,-22),(-27,2),(-43,-4),(-50,-25)],BOILER_D,None)
    c.line([(28,-145),(34,-130),(29,-26)],BOILER_L,4.)
    for y in (-142,-102,-43,-12):
        box(c,-57,y-4,38,y+4,BRASS_D,INK,1.5,2)
        c.line([(-54,y-2),(35,y-2)],GOLD,1.8)
        for x in (-47,28):rivet(c,x,y,2.1,BRASS)
    # Side inspection port, the same actual part in both modes.
    c.disk((-9,-75),41,BLACK,INK,2.4)
    c.disk((-9,-75),36,IRON,INK,1.7)
    c.disk((-9,-75),31,BOILER_D,INK,1.5)
    c.line([(-35,-96),(-40,-85),(-40,-68)],STEEL,2.6)
    for a in range(0,360,60):rivet(c,*add((-9,-75),polar(34,a)),2.5,BRASS)
    c.disk((-9,-75),10,BRASS_D,INK,1.3)
    c.poly([(-9,-83),(-1,-75),(-9,-67),(-17,-75)],GOLD,INK,1.1)
    # Prominent steam/sand domes give the rail profile its recognizable
    # silhouette. Their relief is part of the vessel, so they become the
    # robot's armored pressure fittings on its left flank.
    for y,h,w in ((-96,19,12),(-23,13,10)):
        box(c,-61,y-w-2,-51,y+w+2,BRASS_D,bevel=2)
        c.poly([(-59,y-w),(-65,y-w),(-59-h,y-w*.65),(-59-h-2,y-w*.35),
                (-59-h-2,y+w*.35),(-59-h,y+w*.65),(-65,y+w),(-59,y+w)],BRASS,INK,1.7)
        c.line([(-62,y-w+3),(-59-h+2,y-w*.5),(-59-h,y+w*.3)],GOLD,1.8)
        c.line([(-63,y+w-2),(-59-h+4,y+w*.7)],BRASS_D,2.)
    # Handrail along the pressure jacket: runs horizontally in rail mode,
    # vertically beside the robot's chest port in the upright pose.
    c.line([(-47,-151),(-47,-9)],BLACK,4.)
    c.line([(-48,-151),(-48,-9)],STEEL_L,1.65)
    for y in (-146,-113,-69,-27,-15):
        c.disk((-47,y),3.1,BRASS_D,INK,1.);rivet(c,-47,y,1.6,BRASS)
    # Longitudinal exhaust guide and travel stops. The stack's saddle
    # moves along this actual guide rather than leaving the vessel.
    box(c,-51,-134,-38,-48,IRON,bevel=2)
    c.line([(-45,-130),(-45,-51)],STEEL_L,2.3)
    for y in (-130,-51):rivet(c,-44,y,2.1,BRASS)
    # The train running board becomes the robot's longitudinal side armor.
    c.poly([(32,-152),(43,-148),(44,-131),(41,-22),(38,-9),(31,-8),(34,-28),(33,-131)],IRON,INK,2.)
    c.line([(40,-144),(38,-128),(36,-21)],RED_D,3.)
    for y,x in ((-142,38),(-95,38),(-30,36)):rivet(c,x,y,2.2,BRASS)


def boot(c,far):
    # One compact axle housing. The shoe below it has its own hinge; the
    # housing never touches the rail or makes a flat sole drag under a wheel.
    fill=IRON if far else BOILER
    c.poly([(-28,-19),(13,-19),(27,-8),(24,7),(10,13),(-23,13),(-32,3)],fill,INK,2.3)
    box(c,-24,-16,15,-9,RED_D if far else RED,bevel=2)
    c.line([(-21,-14),(12,-14)],RED_L,1.5)
    c.disk((-10,1),12,IRON,INK,1.5)
    for x in (-23,17):rivet(c,x,-5,2.3,BRASS)


def shoe(c,far):
    # Hinge at the heel: in rail mode this plate folds up into a wheel
    # splash guard, in robot mode it is the load-bearing foot. Coordinates
    # relative to the hinge (-25,-2) on the axle housing.
    c.poly(SHOE_HULL,
           IRON if far else BOILER,INK,2.5)
    c.poly([(1,-5),(25,-5),(37,1),(62,7),(68,10),(-3,10)],STEEL,INK,1.4)
    c.line([(2,-3),(24,-3),(36,3),(59,8)],STEEL_L,2.)
    box(c,-6,12,72,28,BLACK,bevel=2)
    box(c,-4,12,70,15,RED_D if far else RED,bevel=1)
    for x in (8,30,52,66):rivet(c,x,8,2.,BRASS)
    c.disk((0,0),8,IRON,INK,1.4);rivet(c,0,0,3.,BRASS)


def bunker(c):
    # One closed coal tender/cab module. Its long rail configuration rolls
    # onto the back as a vertical armored pack; no coal heap teleports.
    box(c,-91,-45,91,45,BLACK,bevel=6)
    box(c,-85,-39,85,37,BOILER,bevel=4)
    box(c,-85,28,85,40,RED,bevel=2)
    c.line([(-80,30),(80,30)],RED_L,2.2)
    # Coal compartment (secured by metal grating in either orientation).
    box(c,-78,-32,-8,22,IRON,bevel=4)
    box(c,-73,-28,-13,17,BOILER_D,bevel=2)
    for x in (-67,-52,-37,-22):
        c.poly([(x-6,13),(x-7,-6),(x+2,-23),(x+9,-11),(x+8,14)],BLACK,INK,1.2)
        c.line([(x-6,-6),(x+2,-23)],STEEL,1.)
    for y in (-23,-9,5,15):c.line([(-73,y),(-13,y)],IRON,2.5)
    # The cab rises above the stowed arms so its windows remain readable.
    # Its roof becomes a side rail on the backpack, without a cowboy hat.
    # The upper window is a recognizable engineer's cab, rather than a
    # tiny inspection slot. The gently arched roof is conventional rail
    # architecture, and is still the same rigid tender module on the robot.
    box(c,-2,-78,83,-37,RED_D,bevel=4)
    box(c,4,-74,77,-38,RED,bevel=3)
    box(c,10,-73,71,-42,BRASS_D,bevel=4)
    box(c,14,-70,67,-45,GLASS_D,bevel=3)
    c.poly([(16,-68),(40,-68),(16,-47)],GLASS,None)
    c.line([(41,-69),(41,-46)],BRASS,2.3)
    c.poly([(-12,-76),(-10,-83),(4,-88),(78,-88),(93,-83),(96,-76),(90,-72),(-7,-72)],IRON,INK,2.1)
    c.line([(-8,-81),(6,-85),(77,-85),(90,-81)],STEEL_L,2.1)
    # A low enclosed coal load, secured by grating. It stays on the
    # backpack; it is not a rail-mode-only cosmetic that vanishes.
    c.poly([(-86,-40),(-86,-48),(-77,-48),(-71,-54),(-60,-51),(-51,-57),
            (-40,-53),(-30,-55),(-21,-48),(-9,-48),(-9,-40)],BLACK,INK,1.8)
    for x,y in ((-74,-49),(-51,-53),(-31,-52)):
        c.line([(x-3,y+3),(x,y),(x+5,y+2)],STEEL,1.2)
    box(c,-89,-48,-6,-42,IRON,bevel=2)
    box(c,-3,-42,85,-38,IRON,bevel=2)
    box(c,-110,9,-88,23,STEEL,bevel=3)
    box(c,-112,5,-103,27,BLACK,bevel=2)
    rivet(c,-107,16,3.2,BRASS)
    # Cab panel: its window becomes the inspection window of the backpack.
    box(c,0,-36,77,24,RED_D,bevel=4)
    box(c,7,-30,70,18,RED,bevel=3)
    box(c,14,-24,62,6,BRASS_D,bevel=3)
    box(c,18,-20,58,2,GLASS_D,bevel=2)
    c.poly([(20,-18),(46,-18),(20,-3)],GLASS,None)
    c.line([(38,-19),(38,1)],BRASS,2.)
    c.poly([(38,7),(48,15),(38,23),(28,15)],GOLD,INK,1.2)
    for x in (-79,-5,78):
        for y in (-36,33):rivet(c,x,y,2.3,BRASS)
    c.line([(-80,-42),(80,-42)],STEEL_L,2.)
    # Vertical freight-hand dock. The stowed near grapple closes around
    # this bar; in robot mode it is a useful backpack lifting handle.
    box(c,-61,-30,-51,24,BRASS_D,bevel=2)
    c.line([(-56,-26),(-56,20)],STEEL_L,3.)
    for y in (-27,20):rivet(c,-56,y,3.,BRASS)


def waist(c):
    # One rigid raked plow, designed in the waist-guard pose. The upper
    # hinge is the carrier pivot. The narrow top mounts to the bumper and
    # the flared leading lip slopes forward toward the track. It retains
    # the same grill and reinforced lip as the deployed waist guard.
    c.poly(PILOT_HULL,IRON,INK,2.7)
    box(c,-28,-13,28,-3,RED,bevel=3)
    c.poly([(-20,1),(20,1),(39,33),(-39,33)],BLACK,None)
    for j in range(7):
        x=-17+j*34/6;c.line([(x,1),(x*2.12,33)],STEEL_L,3.)
    box(c,-46,34,46,43,RED_D,bevel=3)
    c.line([(-42,36),(42,36)],RED_L,2.)
    for x in (-20,20):rivet(c,x,-8,2.5,BRASS)


# A genuine sliding faceplate, not a visibility switch. The pin slides in
# the plate's two long slots; it stays engaged over the full 48 px stroke.
MASK_TRAVEL = 48.
MASK_PIN_Y = 15.
MASK_PIN_X = 34.
MASK_CENTER = (4., -9.)


def helmet(c):
    # Armored helmet housing the folded brim leaves and telescoping crown.
    c.poly([(-36,-28),(-23,-41),(22,-41),(37,-28),(42,-10),
            (38,22),(24,35),(-24,35),(-39,22),(-43,-9)],BLACK,INK,2.7)
    c.poly([(-34,-25),(-21,-35),(21,-35),(33,-23),(34,13),(-34,13)],IRON,INK,1.6)
    c.poly([(-29,-35),(-20,-40),(21,-40),(33,-31),(29,-25),(-29,-25)],STEEL,INK,1.5)
    c.line([(-20,-37),(20,-37)],STEEL_L,2.1)
    # The cheek plates and red buffer stripe stay with the face housing.
    for x in (-35,35):
        c.poly([(x-5,-13),(x+5,-13),(x+5,17),(x-5,21)],BOILER_D,INK,1.3)
        rivet(c,x,5,2.1,BRASS)
    box(c,-36,18,36,30,BOILER_D,bevel=4)
    c.line([(-29,21),(29,21)],STEEL,1.7)
    for x in (-24,0,24):rivet(c,x,25,2.1,BRASS)


def faceplate(c):
    # Closed: ordinary bolted smokebox armor, not a painted eye. Open:
    # the same panel is a rigid neck/chest gorget, with its guide slots
    # retained. The dark inset covers the whole lamp disk in rail mode.
    c.poly([(-37,-25),(37,-25),(42,-15),(42,16),(32,25),(-32,25),
            (-42,16),(-42,-15)],BOILER_D,INK,2.6)
    c.poly([(-26,-20),(26,-20),(30,-13),(30,15),(24,20),(-24,20),(-30,15),(-30,-13)],IRON,INK,1.5)
    # An ordinary circular bolted access hatch, not an expressive face.
    c.disk((0,0),19,BOILER_D,INK,1.6)
    c.disk((0,0),15,IRON,INK,1.2)
    c.line([(-10,-10),(-14,-4),(-14,4)],STEEL_L,1.5)
    for a in range(0,360,90):rivet(c,*polar(16,a),1.8,BRASS)
    box(c,-7,-3,7,3,BRASS_D,bevel=2)
    c.line([(-5,-1),(5,-1)],GOLD,1.3)
    for x in (-34,34):
        box(c,x-3.6,-25,x+3.6,25,BLACK,bevel=2)
        c.line([(x-2,-22),(x-2,22)],STEEL,1.3)
    for x in (-20,20):rivet(c,x,3,2.3,BRASS)


def mask_offset(t):
    # Deliberate end-of-sequence reveal, with a small latch movement first.
    return track(t,[(0,0),(.72,0),(.76,2),(.80,2),(.90,MASK_TRAVEL),(1,MASK_TRAVEL)])


@dataclass(frozen=True)
class Arm:
    mount: tuple[float,float]
    root: tuple[float,float]
    elbow: tuple[float,float]
    wrist: tuple[float,float]
    upper: float
    lower: float
    grip: float
    shoulder_angle: float


@dataclass(frozen=True)
class TrainMotion:
    """Motion of the same links in either locked form."""

    lean: float = 0.
    rear_foot: tuple[float, float] = (0., 0.)
    front_foot: tuple[float, float] = (0., 0.)
    near_hand: tuple[float, float] = (0., 0.)
    far_hand: tuple[float, float] = (0., 0.)
    grip: float | None = None
    crank: float = 0.
    pressure: float = .3
    blink: float = 0.
    squint: float = .26
    gaze: float = .35
    exhaust: float = 0.
    exhaust_phase: float = 0.
    sparks: float = 0.


# Separate mechanical phases. Explicit holds and follow-through poses, not
# a single interpolation scalar shared by all parts. Angles are absolute in
# the local side-view plane, and joints are reconstructed by fixed-length FK.
LEG_TIMING = ((0,0),(.14,0),(.27,.22),(.34,.22),(.57,.84),(.69,1),(.78,.97),(1,1))
BODY_TIMING = ((0,90),(.18,90),(.30,74),(.40,74),(.62,13),(.72,-4),(.86,0),(1,0))
ARM_KEYS = {
    -1: (
        ((0,180),(.12,180),(.27,151),(.39,147),(.57,127),(.71,142),(.88,125),(1,122)),
        ((0,180),(.12,180),(.27,153),(.39,153),(.57,83),(.71,48),(.88,103),(1,100)),
        ((0,.95),(.08,.95),(.14,.18),(.32,.18),(.46,.45),(.76,.48),(.90,.65),(1,.65)),
    ),
    1: (
        ((0,180),(.22,180),(.38,158),(.46,158),(.63,78),(.74,43),(.89,49),(1,52)),
        ((0,180),(.22,180),(.38,164),(.46,164),(.63,121),(.74,77),(.89,75),(1,78)),
        ((0,.95),(.16,.95),(.22,.20),(.47,.20),(.68,.44),(.88,.65),(1,.65)),
    ),
}


def arm_geometry(t,body_a,side,motion=TrainMotion()):
    base=rot((0,-92),body_a)
    mount=add(base,polar(35,-90.))
    shoulder_angle=0. if side>0 else 180.
    root=add(mount,polar(58,shoulder_angle))
    a,e,grip=(track(t,keys) for keys in ARM_KEYS[side])
    elbow=add(root,polar(ARM,a)); wrist=add(elbow,polar(FORE,e))
    offset = motion.near_hand if side < 0 else motion.far_hand
    if offset != (0., 0.):
        pole = sub(elbow, root)
        elbow, wrist = two_bone_ik_points(root, add(wrist, offset), ARM, FORE, pole=pole, fold_margin=6.)
        a, e = direction_degrees(root, elbow), direction_degrees(elbow, wrist)
    if motion.grip is not None:
        grip = motion.grip
    return Arm(mount,root,elbow,wrist,a,e,grip,shoulder_angle)


@dataclass(frozen=True)
class Pilot:
    root: tuple[float,float]
    elbow: tuple[float,float]
    mount: tuple[float,float]
    upper: float
    lower: float
    angle: float


def pilot_geometry(rise):
    # Equal, fixed-length links fold back on themselves inside the boiler
    # when the guard latches over the robot's hips. The mount follows an
    # explicit continuous path, never a detached interpolation of artwork.
    # On rails the plow must rake forward (negative angle) and its nose
    # must be above the wheel contact plane. As the boiler rises the
    # carrier folds through the otherwise empty space above the front axle.
    root=(0.,0.)
    u=smooth(rise)
    # Polar construction avoids an ill-conditioned IK solution at the fully
    # folded endpoint. Both endpoints share the hinge at the waist in robot form.
    d0=math.hypot(*PILOT_REST)
    axis0=math.degrees(math.atan2(PILOT_REST[1],PILOT_REST[0]))
    axis=mix(axis0,0.,u)
    half=mix(math.degrees(math.acos(d0/(2*PILOT_LINK))),90.,u)
    upper=axis-half;lower=axis+half
    elbow=polar(PILOT_LINK,upper)
    mount=add(elbow,polar(PILOT_LINK,lower))
    return Pilot(root,elbow,mount,upper,lower,mix(3.,0.,u))


@dataclass(frozen=True)
class Leg:
    root: tuple[float,float]
    knee: tuple[float,float]
    ankle: tuple[float,float]
    driver: tuple[float,float]
    upper: float
    lower: float
    foot_angle: float
    heel_angle: float


def shoe_hinge(leg):
    return add(leg.ankle,rot(SHOE_HINGE,leg.heel_angle))


def shoe_bottom(leg):
    return shoe_hinge(leg)[1]+max(rot(p,leg.foot_angle)[1] for p in SHOE_HULL)


def shoe_angles(t,side):
    # Stow the shoe toward the chassis, above and inboard of the truck.
    # As the frame rises, the heel carrier swings out first. Only then
    # does the sole swing down to take the weight. Preserve the original
    # robot endpoint and use the real hull for support throughout.
    heel0=120. if side<0 else 30.
    foot0=-60. if side<0 else -165.
    heel=track(t,[(0,heel0),(.28,heel0),(.48,heel0*.6),(.64,0),(1,0)])
    foot=track(t,[(0,foot0),(.26,foot0),(.43,-72 if side<0 else -100),(.60,-47),(.73,0),(1,0)])
    return foot,heel


def geometry(t, motion=TrainMotion()):
    """Joint centers before ground placement, with fixed-length links.

    Stage the action: legs unlock and torso pitches up; arms deploy while
    rising; then the robot settles. All quantities are continuous functions.
    Both large drivers stay tangent to the rail at t=0. At later times the
    lowest actual wheel or foot determines the vertical placement.
    """
    t=max(0.,min(1.,t))
    rise=track(t,LEG_TIMING)
    arms=t  # retained tuple slot; the arm joints evaluate their own tracks
    body_a=track(t,BODY_TIMING) + motion.lean
    legs={}
    for side in (-1,1):
        # Left/right refer to the two physical assemblies in this side view.
        # Their pivots and links never change length.
        a0=158 if side<0 else 22
        rail_slope=math.degrees(math.asin((DRIVER_RADIUS-BOOT_SUPPORT)/(SHIN-DRIVER_OFFSET)))
        b0=180-rail_slope if side<0 else rail_slope
        a1=115 if side<0 else 65
        b1=93 if side<0 else 87
        a=mix(a0,a1,rise); b=mix(b0,b1,rise)
        root=(side*28.,0.)
        knee=add(root,polar(THIGH,a)); ankle=add(knee,polar(SHIN,b))
        offset = motion.rear_foot if side < 0 else motion.front_foot
        if offset != (0., 0.):
            knee, ankle = two_bone_ik_points(root, add(ankle, offset), THIGH, SHIN,
                                            pole=(float(side), 0.), fold_margin=6.)
            a, b = direction_degrees(root, knee), direction_degrees(knee, ankle)
        driver=add(knee,polar(DRIVER_OFFSET,b))
        # The rail truck and the robot boot are the same rigid piece.
        fa,ha=shoe_angles(t,side)
        legs[side]=Leg(root,knee,ankle,driver,a,b,fa,ha)
    # The wheel treads carry the rail pose; the deployed soles take over
    # in the biped pose. Use the actual painted shoe hull during the fold.
    support=max(max(l.driver[1]+DRIVER_RADIUS,l.ankle[1]+BOOT_SUPPORT,
                    shoe_bottom(l)) for l in legs.values())
    origin=(CX,GROUND-support)
    return origin,body_a,arms,rise,legs



# Opaque bodywork is attached to the actual limbs. The two gauntlet-door
# leaves are hinge-mounted on the wrist and fold back before arm deployment.
# No rail-only art or visibility gates: the same local raster survives in
# the biped. The top surface in rail pose becomes layered arm armor.
DOOR_KEYS = ((0,0),(.07,0),(.17,105),(.23,184),(.38,180),(1,180))
DOOR_KEYS_FAR = ((0,0),(.18,0),(.29,105),(.36,184),(.48,180),(1,180))


def door_angle(t,side,fore):
    return fore + track(t,DOOR_KEYS if side<0 else DOOR_KEYS_FAR)


def arm_shell(c,section,far):
    # Local +x points rearward while stowed. The rail livery is real plate
    # detail and is intentionally retained on the robot's pauldrons/gauntlets.
    x0,x1,half = {'upper':(-7,71,29),'fore':(-5,74,32),'door':(-4,76,34)}[section]
    c.poly([(x0,-half+5),(x0+5,-half),(x1-6,-half),(x1,-half+5),
            (x1,half-6),(x1-6,half),(x0+5,half),(x0,half-5)],BOILER_D if far else BOILER,INK,2.3)
    box(c,x0+5,-half+5,x1-5,half-5,IRON if far else RED_D,bevel=3)
    box(c,x0+9,-half+10,x1-9,half-10,BOILER_D,bevel=3)
    c.line([(x0+10,half-10),(x1-10,half-10)],STEEL,1.7)
    box(c,x0+4,-half+4,x1-4,-half+12,RED_D if far else RED,bevel=2)
    c.line([(x0+7,-half+6),(x1-7,-half+6)],RED_L,1.5)
    for x in (x0+8,x1-8):
        for y in (-half+15,half-8):rivet(c,x,y,2.,BRASS)
    if section=='door':
        # Tender-side coal ventilation grille, now a forearm shield.
        for x in range(9,64,8):
            box(c,x,-13,x+3,15,BLACK,edge=None,bevel=1)
            c.line([(x+3,-12),(x+3,14)],STEEL,1.)
        c.disk((0,0),7,BRASS_D,INK,1.4);rivet(c,0,0,2.8,STEEL)
    elif section=='fore':
        # Tool-box inspection panel and recessed handle.
        box(c,17,-12,53,14,BOILER,bevel=3)
        box(c,27,0,43,5,BLACK,bevel=1)
        c.line([(29,1),(41,1)],STEEL_L,1.5)
    else:
        c.poly([(27,-9),(37,1),(27,11),(17,1)],BRASS_D,INK,1.1)
        c.poly([(27,-5),(33,1),(27,7),(21,1)],GOLD,None)


def running_board_angle(t,side,thigh):
    # Remains horizontal until the chassis unlocks; then follows its leg.
    return mix(180. if side<0 else 0.,thigh,track(t,[(0,0),(.14,0),(.29,.55),(.47,1),(1,1)]))


def running_board(c,side):
    # The two pieces form a continuous level sill when folded. Their hinges
    # become the robot's armored thighs; the red edge is a true rail stripe.
    def P(x,y):return (x,y if side>0 else -y)
    def po(pts,fill,edge=INK,w=1.6):c.poly([P(*v) for v in pts],fill,edge,w)
    def li(pts,fill,w=1.5):c.line([P(*v) for v in pts],fill,w)
    po([(-28,-9),(108,-9),(115,-2),(109,14),(85,20),(-23,20),(-29,12)],BLACK)
    po([(-24,-6),(108,-6),(112,0),(108,6),(-25,6)],RED)
    li([(-23,-4),(105,-4)],RED_L,1.8)
    po([(-20,9),(99,9),(94,15),(-17,15)],IRON,None)
    for x in (-19,4,28,53,78,103):rivet(c,*P(x,11),1.9,BRASS)
    c.disk((0,0),7,IRON,INK,1.2);rivet(c,0,0,2.8,BRASS)



@dataclass(frozen=True)
class InnerDrive:
    center: tuple[float,float]
    hanger_angle: float
    pin: tuple[float,float]
    outer_pin: tuple[float,float]
    elbow: tuple[float,float]


def inner_drive(leg,side,rise,crank_rotation=0.):
    # Identical eccentric phase at both wheels. The two connecting-rod
    # halves are straight on the rails and hinge as the wheels separate
    # into the thigh/calf assembly. Neither rod is stretched to fit.
    a=mix(INNER_RAIL_ANGLE if side>0 else 180.-INNER_RAIL_ANGLE,
          55. if side>0 else 125.,rise)
    center=add(leg.root,polar(INNER_HANGER,a))
    crank=polar(parts.CRANK_THROW,leg.lower+180.+crank_rotation)
    pin=add(center,crank);outer_pin=add(leg.driver,crank)
    dx,dy=outer_pin[0]-pin[0],outer_pin[1]-pin[1]
    dist=math.hypot(dx,dy)
    assert dist <= 2*COUPLING_LINK+1e-7
    height=math.sqrt(max(0.,COUPLING_LINK**2-(dist*.5)**2))
    elbow=((pin[0]+outer_pin[0])*.5+side*dy/dist*height,
           (pin[1]+outer_pin[1])*.5-side*dx/dist*height)
    return InnerDrive(center,a,pin,outer_pin,elbow)


def driver_rod(leg, crank_rotation):
    """Get the shin slider joint and the crank pin for the fixed rod."""
    angle = leg.lower + 180. + crank_rotation
    pin = add(leg.driver, polar(parts.CRANK_THROW, angle))
    if crank_rotation == 0.:
        return leg.knee, pin, leg.lower
    local_pin = rot(sub(pin, leg.knee), -leg.lower)
    rod_length = DRIVER_OFFSET - parts.CRANK_THROW
    slider = local_pin[0] - math.sqrt(rod_length ** 2 - local_pin[1] ** 2)
    root = add(leg.knee, polar(slider, leg.lower))
    return root, pin, direction_degrees(root, pin)



# The final beat is deliberately separate from every body track. The
# unextended leaves are inside the upper helmet; they rotate around their
# actual pivots on a short sliding bed. The crown telescopes along the centerline.
HAT_HINGES = {side:(side*23.,-32.) for side in (-1,1)}
BRIM_KEYS = ((0,105.),(.08,105.),(.39,-8.),(.50,0.),(1,0.))
CROWN_KEYS = ((0,6.),(.50,6.),(.56,6.),(.82,-49.),(.91,-45.),(1,-47.))


def split_time(t):
    return min(1.,max(0.,t/BODY_END)), max(0.,min(1.,(t-BODY_END)/(1.-BODY_END)))


def hat_geometry(u):
    angle=track(u,BRIM_KEYS)
    # The four-pixel sliding hinge bed clears the helmet roof as the
    # leaves swing out; the center flange latches onto it afterward.
    lift=track(u,[(0,0),(.08,0),(.39,4), (1,4)])
    return {s:(add(hinge,(0.,-lift)),s*angle) for s,hinge in HAT_HINGES.items()},(0.,track(u,CROWN_KEYS))


def hat_brim(c,side):
    # Rigid flared, slightly upswept brim with a recessed hinge pin.
    # Side-specific shape is simply a reflection about the center plane.
    def P(x,y):return (side*x,y)
    c.poly([P(*v) for v in [(-4,-3),(9,-5),(20,-5),(30,-9),(39,-13),
                           (43,-12),(43,-6),(38,0),(27,5),(11,7),(-4,5)]],BLACK,INK,2.2)
    c.poly([P(*v) for v in [(0,-2),(16,-3),(29,-6),(40,-10),(38,-5),(27,0),(10,3),(0,3)]],IRON,None)
    c.line([P(*v) for v in [(5,4),(19,3),(32,-1),(40,-7)]],STEEL_L,1.8)
    c.disk((0,0),4.8,BRASS_D,INK,1.1);rivet(c,0,0,2.,STEEL)


def hat_crown(c):
    # One solid cap, including the red band; when retracted the entire
    # painted silhouette is inside the armored helmet. No scale/visibility
    # changes during its final spring-loaded rise.
    c.poly([(-31,0),(-32,-10),(-28,-24),(-22,-30),(-13,-34),(-5,-29),
            (4,-29),(15,-34),(25,-30),(29,-24),(32,-10),(31,0)],BLACK,INK,2.5)
    c.poly([(-28,-12),(-25,-24),(-19,-29),(-12,-31),(-4,-26),(4,-26),(15,-31),(23,-27),(27,-20),(28,-12)],IRON,None)
    c.line([(-23,-26),(-13,-30),(-4,-25),(4,-25),(15,-30),(23,-26)],STEEL,1.9)
    c.poly([(-31,-12),(-17,-8),(17,-8),(31,-12),(31,-1),(17,2),(-17,2),(-31,-1)],RED_D,INK,1.4)
    c.line([(-28,-10),(-15,-7),(15,-7),(28,-10)],BRASS,1.8)
    c.poly([(-2,-10),(5,-5),(-2,0),(-9,-5)],GOLD,INK,1.)
    # The central brim plate is the crown's bottom flange. It emerges
    # between the already-deployed leaves and locks the two hinges.
    c.poly([(-34,-3),(-38,0),(-37,5),(-22,8),(22,8),(37,5),(38,0),(34,-3)],BLACK,INK,2.)
    c.line([(-34,3),(-20,5),(20,5),(34,3)],STEEL_L,1.8)


def exhaust_cloud(c, phase, power, upright):
    for i in range(4):
        travel = (phase + i / 4.) % 1.
        size = round(4. + 9. * travel)
        alpha = int(140. * power * (1. - travel))
        dx = (22. if upright else -30.) * travel
        dy = -5. - 30. * travel
        c.oval((dx, dy), size, size * .65, (107, 104, 109, alpha), None)
        c.oval((dx - size * .24, dy - size * .16), size * .57, size * .4,
               (179, 173, 166, alpha), None)


def _scene_at(t, hat_t, face, motion=TrainMotion()):
    origin,body_a,_,rise,legs=geometry(t, motion)
    c=PartScene(sys.modules[__name__],subpixel=True)
    records={}
    def world(p):return (origin[0]+face*p[0],origin[1]+p[1])
    def b(p):return rot(p,body_a)
    def mounted(name,p,paint,angle=0.,key=None,*,parent=None):
        assert name not in records,name
        at = world(p)
        records[name] = at, angle
        paint_part(c,name,at,(name,face,key),paint,face,angle*face,parent=parent)
    def joint(name,p,r,far,*,parent=None):
        mounted(name,p,lambda d:parts.joint(d,r,far),key=(r,far),parent=parent)
    def segment(name,p,L,a,paint,far,*,parent=None):
        mounted(name,p,lambda d:paint(d,L,far),a,(L,far),parent=parent)
    def leg(side):
        l=legs[side];far=side>0;name='front' if far else 'rear'
        segment(name+'_thigh',l.root,THIGH,l.upper,parts.thigh,far,parent='hip_crossmember')
        segment(name+'_shin',l.knee,SHIN,l.lower,parts.shin,far,parent=name+'_thigh')
        joint(name+'_hip',l.root,17,far,parent='hip_crossmember')
        joint(name+'_knee',l.knee,18,far,parent=name+'_thigh')
        joint(name+'_ankle',l.ankle,13,far)
        mounted(name+'_boot',l.ankle,lambda d:boot(d,far),key=far)
        h=shoe_hinge(l)
        mounted(name+'_heel_carrier',l.ankle,lambda d:beam(d,math.hypot(*SHOE_HINGE),7,IRON),
                direction_degrees(l.ankle,h),far,parent=name+'_shin')
        mounted(name+'_shoe',h,lambda d:shoe(d,far),l.foot_angle,far,parent=name+'_heel_carrier')
    def wheels(side):
        l=legs[side];far=side>0;name='front' if far else 'rear'
        wheel_angle = l.lower + 180. + motion.crank
        mounted(name+'_driver',l.driver,lambda d:wheel(d,DRIVER_RADIUS,True),wheel_angle,far,parent=name+'_shin')
        rod_root, crank_pin, rod_angle = driver_rod(l, motion.crank)
        mounted(name+'_link',rod_root,lambda d:beam(d,DRIVER_OFFSET-parts.CRANK_THROW,4.2,STEEL_L),
                rod_angle,far,parent=name+'_shin')
        mounted(name+'_crank_pin',crank_pin,lambda d:d.disk((0,0),5.1,BRASS,INK,1.25),key=far,parent=name+'_driver')
        mounted(name+'_truck',add(l.ankle,(side*10,1)),lambda d:wheel(d,BOOT_RADIUS,False),l.lower-90+motion.crank,far,
                parent=name+'_shin')
        g=inner_drive(l,side,rise,motion.crank)
        mounted(name+'_inner_hanger',l.root,lambda d:beam(d,INNER_HANGER,7,IRON),g.hanger_angle,far,
                parent=name+'_hip')
        mounted(name+'_inner_driver',g.center,lambda d:wheel(d,INNER_DRIVER_RADIUS,True),wheel_angle,far,
                parent=name+'_inner_hanger')
        # The two rod links share the actual pin and hinge centers. A single
        # parked crank phase is used for this transformation clip.
        mounted(name+'_coupling_a',g.pin,lambda d:beam(d,COUPLING_LINK,4.5,STEEL_L),
                direction_degrees(g.pin,g.elbow),far,parent=name+'_inner_driver')
        mounted(name+'_coupling_b',g.elbow,lambda d:beam(d,COUPLING_LINK,4.5,STEEL_L),
                direction_degrees(g.elbow,g.outer_pin),far,parent=name+'_coupling_a')
        for suffix,pos,parent in (('inner_pin',g.pin,'inner_driver'),('coupling_hinge',g.elbow,'coupling_a')):
            mounted(name+'_'+suffix,pos,lambda d:d.disk((0,0),4.8,BRASS,INK,1.2),key=far,parent=name+'_'+parent)
    shoulder_base=b((0,-92))
    shoulder_hinge=-90.
    def arm(side):
        far=side>0;name='far_arm' if far else 'near_arm'
        g=arm_geometry(t,body_a,side,motion)
        root,elbow,wrist,a,e,grip=(g.root,g.elbow,g.wrist,g.upper,g.lower,g.grip)
        mounted(name+'_crossmember',g.mount,lambda d:beam(d,58,9,IRON),g.shoulder_angle,far,
                parent='shoulder_carrier')
        segment(name+'_upper',root,ARM,a,parts.upper_arm,far,parent=name+'_crossmember')
        segment(name+'_fore',elbow,FORE,e,parts.forearm,far,parent=name+'_upper')
        joint(name+'_elbow',elbow,15,far,parent=name+'_upper')
        mounted(name+'_shoulder',root,lambda d:parts.shoulder(d,far),a-90,far,parent=name+'_upper')
        mounted(name+'_palm',wrist,lambda d:parts.palm(d,far),e,far,parent=name+'_fore')
        for digit,length in parts.gripper_digits(name,wrist,e,grip):
            mounted(digit.name,digit.at,lambda d,L=length:parts.finger(d,L,far),digit.degrees,far,parent=digit.parent)
        mounted(name+'_upper_shell',root,lambda d:arm_shell(d,'upper',far),a,far,parent=name+'_upper')
        mounted(name+'_fore_shell',elbow,lambda d:arm_shell(d,'fore',far),e,far,parent=name+'_fore')
        mounted(name+'_door',wrist,lambda d:arm_shell(d,'door',far),door_angle(t,side,e),far,parent=name+'_palm')
    leg(1); leg(-1)
    # Rigid crossmember ties the two chassis halves together in both modes.
    # It is also the robot's actual pelvic bearing, not a new costume piece.
    def crossmember(d):
        box(d,-42,-17,42,17,BLACK,bevel=4)
        box(d,-38,-12,38,-5,RED_D,bevel=2)
        d.line([(-35,-10),(35,-10)],RED_L,1.6)
        for x in (-33,33):rivet(d,x,1,4.,BRASS)
    mounted('hip_crossmember',(0,0),crossmember)
    pilot=pilot_geometry(rise)
    mounted('pilot_upper',pilot.root,lambda d:beam(d,PILOT_LINK,7,IRON),pilot.upper)
    mounted('pilot_lower',pilot.elbow,lambda d:beam(d,PILOT_LINK,7,STEEL),pilot.lower,parent='pilot_upper')
    joint('pilot_elbow',pilot.elbow,10,False,parent='pilot_upper')
    # The fixed-length carrier swings the enclosed tender from the rear of
    # the locomotive to the robot's back. Both end bearings remain visible.
    # The far arm is behind the boiler and tender throughout; the near
    # arm stows on the tender side, rather than poking above the roof.
    arm(1)
    ta=track(t,[(0,200),(.26,200),(.40,214),(.52,214),(.70,245),(.86,240),(1,240)])
    tp=polar(99,ta)
    mounted('tender_strut',(0,0),lambda d:beam(d,99,10,IRON),ta)
    mounted('tender',tp,bunker,track(t,[(0,0),(.28,0),(.45,35),(.54,35),(.72,96),(.86,90),(1,90)]))
    joint('tender_bearing',tp,13,False)
    mounted('shoulder_carrier',shoulder_base,lambda d:beam(d,35,9,IRON),shoulder_hinge)
    arm(-1)
    # Boiler pivots on the hip bearing. Counter-rotating neck and stack
    # bearings keep the helmet upright and the exhaust above its guide.
    mounted('boiler',(0,0),boiler,body_a)
    joint('body_pivot',(0,0),23,False)
    # The stack stays upright on the outer edge of the boiler jacket.
    stack_at=b((-49,track(t,[(0,-128),(.20,-128),(.38,-104),(.50,-104),(.69,-128),(1,-128)])))
    mounted('stack_carriage',stack_at,lambda d:box(d,-11,-13,11,13,STEEL,bevel=3),body_a)
    mounted('stack',stack_at,parts.stack,0.)
    mounted('gauge',b((-27,-125)),lambda d:parts.pressure_gauge(d,motion.pressure),body_a,key=motion.pressure)
    # The fixed-length neck link pivots from a forward smokebox mount
    # to an upright neck. The armored head keeps its upright bearing.
    neck_root=b((0,-158))
    neck_angle=track(t,[(0,-30),(.42,-30),(.54,-44),(.64,-44),(.76,-97),(.88,-90),(1,-90)])
    head=add(neck_root,polar(43,neck_angle))
    mounted('neck_link',neck_root,lambda d:beam(d,43,12,IRON),neck_angle)
    joint('neck_bearing',neck_root,15,False)
    leaves,crown=hat_geometry(hat_t)
    mounted('hat_crown',add(head,crown),hat_crown,parent='head')
    for side,(hinge,angle) in leaves.items():
        mounted('hat_brim_'+str(side),add(head,hinge),lambda d:hat_brim(d,side),angle,side,parent='head')
    mounted('head',head,helmet,parent='neck_link')
    expression = (motion.blink, motion.squint, motion.gaze)
    mounted('eye',add(head,(7,-9)),lambda d:parts.headlamp(d,blink=motion.blink,squint=motion.squint,gaze=motion.gaze),
            key=expression,parent='head')
    mounted('faceplate',add(head,add(MASK_CENTER,(0,mask_offset(t)))),faceplate,parent='head')
    for side in (-1,1):
        mounted('mask_guide_'+str(side),add(head,(MASK_CENTER[0]+side*MASK_PIN_X,MASK_PIN_Y)),
                lambda d:d.disk((0,0),3.4,BRASS,INK,1.2),key=side,parent='head')
    for side in (-1,1):
        l=legs[side];name='front' if side>0 else 'rear'
        mounted(name+'_running_board',l.root,lambda d:running_board(d,side),
                running_board_angle(t,side,l.upper),side,parent=name+'_thigh')
    wheels(1);wheels(-1)
    # The pilot is the same plate in both forms, and is drawn on the near
    # face of the carrier and nose in rail form / hips in robot form.
    joint('pilot_mount',pilot.mount,13,False)
    mounted('waist',pilot.mount,waist,pilot.angle)
    if motion.sparks > 0.:
        def paint_sparks(d):
            for index in range(4):
                p = (-9. * index * motion.sparks, -3. * index)
                d.line([p, add(p, (-4., -3.))], GOLD_L, 2.)
        rear = legs[-1].driver
        mounted('brake_sparks', add(rear, (0., DRIVER_RADIUS - 3.)), paint_sparks,
                key=motion.sparks, parent='rear_driver')
    elif motion.exhaust > 0.:
        phase, power = motion.exhaust_phase, motion.exhaust
        upright = t == 1.
        mounted('steam', add(stack_at, (0., -66.)), lambda d: exhaust_cloud(d, phase, power, upright),
                key=(phase, power, upright), parent='stack')
    return c, records


def frame_at(t,face=1,*,inspect=False,hat_phase=None,motion=TrainMotion()):
    """Draw the clip pose. Supply a hat phase to preview the hat track alone."""
    body_phase, hat_t = split_time(t)
    c, records = _scene_at(body_phase, hat_t if hat_phase is None else clamp(hat_phase), face, motion)
    im = c.finish()
    return (im,records) if inspect else im


def render_frame(row,i,n):
    base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,loop=False)
    if base=='idle':t=0.
    elif base=='robot_idle':t=1.
    elif base=='revert':t=1.-t
    return frame_at(t,-1 if row in MIRROR_OF else 1)


def assembly_tracks_for(target):
    if rendering_canonical_only():
        return ()
    _, records = _scene_at(0., 0., 1)
    assembly_tracks = tuple(sorted(records))
    keep_distinct(target, *assembly_tracks)
    return assembly_tracks


def render_form(out_dir, target, rows, mirror_of, render_frame, body_box, metadata):
    frame_transform = {}
    outputs = build_sheet(
        target=target, rows=rows, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, actor_metadata=metadata,
        body_metrics_fn=lambda w, h: body_metrics_for_box(body_box, w, h),
        pose_bodies="authored", mirror_of=mirror_of, parts=True,
        frame_transform_out=frame_transform, tween_rows=[],
        geometry_tracks=assembly_tracks_for(target),
    )
    parts = publish_rig_flipbook(
        target, rows, render_frame, outputs, frame_transform, out_dir, tween_rows=[],
    )
    products = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [outputs[key] for key in products if outputs.get(key)] + list(parts.values())


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    assembly_tracks = assembly_tracks_for(TARGET_NAME)
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,tween_rows=[],geometry_tracks=assembly_tracks)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,tween_rows=[])
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
