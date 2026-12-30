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
    STEEL, STEEL_L, beam, box, paint_part, rivet, worn,
)

TARGET_NAME = 'train_robber_transform'
FRAME_SIZE = (660, 550)
CX, GROUND = 330., 510.
BODY_BOX = (CX-174, 26, CX+180, GROUND+1)
BODY_FRAMES, HAT_FRAMES = 40, 18
BODY_END = BODY_FRAMES/(BODY_FRAMES+HAT_FRAMES)
FRAME_COUNT = BODY_FRAMES + HAT_FRAMES + 1
FRAME_MS = 60
BASE_ROWS = [('idle',1,120),('transform',FRAME_COUNT,FRAME_MS),('robot_idle',1,120),('revert',FRAME_COUNT,FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
THIGH, SHIN, ARM, FORE = 85.,85.,65.,70.
DRIVER_OFFSET = 45.
BOOT_RADIUS = 19.
# All four drivers have one size and one axle line, so their rods lie level.
INNER_DRIVER_RADIUS = DRIVER_RADIUS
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
PILOT_REST = (238., 36.)
SHOE_HINGE = (-25., -2.)
SHOE_HULL = ((-4,-9),(25,-9),(37,-4),(65,4),(75,12),(72,28),(-6,28),(-8,14))
#: The plow is a wedge. On the rails it is seen from its side, with its nose
#: at the front; on the robot's hips it is seen from the front.
PILOT_SIDE = ((-24,-11),(24,-11),(66,36),(62,43),(-26,43),(-26,38))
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
    # The barrel is lit along its outer shoulder, which is its top on the rail.
    def seam(u):
        x=-57+96*u
        tuck=11*(2*u-1)**4
        return (x,-159+tuck),(x,6-tuck)
    parts.round_strips(c,seam,parts.JACKET,24)
    c.poly([seam(i/12)[0] for i in range(13)]+[seam(i/12)[1] for i in range(12,-1,-1)],None,INK,2.8)
    # The smokebox end is bare iron with two rows of rivets.
    parts.round_box(c,-58,-158,39,-137,parts.IRON_ROUND,across=True,w=1.8,count=16)
    for x in range(-50,38,11):
        rivet(c,x,-153,1.7,STEEL);rivet(c,x,-142,1.7,STEEL)
    for y in (-134,-104,-40,-8):
        parts.round_box(c,-59,y-4,40,y+4,parts.BRASS_ROUND,across=True,w=1.4,count=16)
        rivet(c,-30,y,1.9,GOLD)
    # Side inspection port, the same actual part in both modes. All of it
    # stays above the running board on the rail.
    port=(-21,-72)
    c.disk(port,28,BRASS_D,INK,2.4)
    c.disk(port,25,BRASS,INK,1.1)
    c.disk(port,20.5,BLACK,INK,1.5)
    c.disk(port,17.5,BOILER_D,INK,1.)
    c.line([add(port,polar(15,a)) for a in range(170,236,11)],'#8fa3b1',2.4)
    for a in range(15,375,45):rivet(c,*add(port,polar(22.8,a)),1.9,GOLD)
    for r,fill in ((11.5,BRASS_D),(8.,RED),(4.,GOLD)):
        c.poly([add(port,p) for p in ((0,-r),(r,0),(0,r),(-r,0))],fill,INK,1.1)
    # Steam and sand domes, and the bell between them. Their relief is part
    # of the vessel, so on the robot they are fittings on its left flank.
    for y,h,w in ((-88,25,13),(-24,20,11)):
        parts.round_box(c,-63,y-w-3,-54,y+w+3,parts.BRASS_ROUND,w=1.5)
        def dome(u):
            v=1-u
            rise=h*(1-abs(2*v-1)**3)**(1/3)
            return (-61,y-w+2*w*v),(-61-rise,y-w+2*w*v)
        parts.round_strips(c,dome,parts.BRASS_ROUND,14)
        c.poly([dome(i/14)[1] for i in range(15)],None,INK,1.9)
        c.line([(-67,y-w+1),(-67,y+w-1)],BRASS_D,1.4)
    c.poly([(-58,-66),(-80,-64),(-84,-56),(-80,-48),(-58,-46),(-58,-50),(-76,-52),(-79,-56),(-76,-60),(-58,-62)],RED,INK,1.3)
    c.poly([(-78,-58),(-74,-60),(-67,-61),(-63,-65),(-63,-47),(-67,-51),(-74,-52),(-78,-54)],GOLD,INK,1.3)
    c.line([(-74,-54),(-66,-53)],GOLD_L,1.6)
    c.disk((-61,-56),2.4,IRON,INK,.8)
    # Handrail along the pressure jacket: runs horizontally in rail mode,
    # vertically beside the robot's chest port in the upright pose.
    c.line([(-47,-151),(-47,-1)],INK,4.6)
    c.line([(-47.6,-151),(-47.6,-1)],GOLD,2.)
    for y in (-146,-112,-48,-14):
        c.disk((-47,y),3.3,BRASS_D,INK,1.);rivet(c,-47,y,1.6,GOLD)
    # Longitudinal exhaust guide and travel stops. The stack's saddle
    # moves along this actual guide rather than leaving the vessel.
    box(c,-56,-137,-44,-97,IRON,bevel=2)
    c.line([(-50,-133),(-50,-101)],STEEL_L,2.)
    # Feed pipe with its check valve, low on the side.
    c.line([(16,-132),(16,-100),(4,-90)],INK,5.4)
    c.line([(16,-132),(16,-100),(4,-90)],BRASS,2.8)
    c.disk((4,-90),5.,BRASS_D,INK,1.3);rivet(c,4,-90,2.2,GOLD)
    # The train running board becomes the robot's longitudinal side armor.
    c.poly([(32,-152),(43,-148),(44,-131),(41,-22),(38,-9),(31,-8),(34,-28),(33,-131)],IRON,INK,2.)
    c.line([(40,-144),(38,-128),(36,-21)],RED,3.)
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
    parts.lining(c,-78,-32,78,25)
    box(c,-85,28,85,40,RED,bevel=2)
    c.line([(-80,30),(80,30)],RED_L,2.2)
    # The cab rises above the stowed arms so its windows remain readable.
    # Its roof becomes a side rail on the backpack, without a cowboy hat.
    box(c,-2,-80,84,-37,RED_D,bevel=3)
    box(c,2,-77,80,-38,RED,bevel=2)
    c.line([(5,-74),(5,-41)],RED_L,1.8)
    for x in (10,45):
        # Two arched windows: a brass frame, dark glass and a glint.
        frame=[(x,-42),(x,-62),(x+4,-69),(x+13,-72),(x+22,-69),(x+26,-62),(x+26,-42)]
        c.poly(frame,BRASS_D,INK,1.6)
        c.poly([(x+13+(a-x-13)*.84,-56+(b+56)*.84) for a,b in frame],GOLD,None)
        pane=[(x+13+(a-x-13)*.72,-56+(b+56)*.74) for a,b in frame]
        c.poly(pane,GLASS_D,INK,1.1)
        c.poly([(x+5,-46),(x+5,-61),(x+10,-66),(x+17,-66)],GLASS,None)
        c.line([(x+13,-68),(x+13,-46)],BRASS_D,1.8)
        c.line([(x+4,-55),(x+22,-55)],BRASS_D,1.6)
    c.poly([(-14,-77),(-12,-84),(4,-91),(78,-91),(95,-84),(98,-77),(92,-73),(-8,-73)],BLACK,INK,2.2)
    c.poly([(-9,-82),(5,-88),(77,-88),(92,-82),(90,-79),(-7,-79)],IRON,None)
    c.line([(-8,-82),(6,-87),(77,-87),(90,-82)],STEEL_L,2.)
    c.line([(-9,-76),(92,-76)],BRASS,1.6)
    # A low enclosed coal load. It stays on the backpack; it is not a
    # rail-mode-only cosmetic that vanishes.
    lumps = () if worn().load else ((-74,-55,11),(-56,-61,12),(-37,-63,13),(-19,-58,11),(-66,-51,10),(-46,-53,11),(-27,-52,11))
    if worn().load:
        worn().load(c)
    for x,y,r in lumps:
        c.poly([(x-r,y+11),(x-r*.85,y-r*.1),(x-r*.1,y-r*.62),(x+r*.75,y-r*.3),(x+r,y+11)],parts.COAL,INK,1.6)
        c.line([(x-r*.7,y),(x-r*.1,y-r*.45),(x+r*.55,y-r*.2)],'#6d6871',1.4)
    parts.round_box(c,-93,-49,-5,-41,parts.IRON_ROUND,w=1.8)
    c.line([(-90,-47),(-8,-47)],STEEL_L,1.6)
    box(c,-3,-42,85,-37,IRON,bevel=2)
    box(c,-110,9,-88,23,STEEL,bevel=3)
    box(c,-112,5,-103,27,BLACK,bevel=2)
    rivet(c,-107,16,3.2,BRASS)
    # The hatch of the cab, on the robot the hatch of its pack.
    box(c,4,-26,70,20,RED_D,bevel=4)
    box(c,9,-21,65,15,RED,bevel=3)
    c.poly([(37,-13),(47,-3),(37,7),(27,-3)],GOLD,INK,1.2)
    for x in (-80,-3,80):
        for y in (-35,32):rivet(c,x,y,2.3,BRASS)
    # Vertical freight-hand dock. The stowed near grapple closes around
    # this bar; in robot mode it is a useful backpack lifting handle.
    box(c,-61,-30,-51,24,BRASS_D,bevel=2)
    c.line([(-56,-26),(-56,20)],STEEL_L,3.)
    for y in (-27,20):rivet(c,-56,y,3.,BRASS)


PILOT_TURNS = 8


def pilot_turn(rise):
    # How far the wedge has turned from its side view (0) to its front view
    # (1), in steps, so that the turn is a small set of pictures.
    return round(track(rise,[(0,0),(.12,0),(.72,1),(1,1)])*PILOT_TURNS)/PILOT_TURNS


def waist(c,turn=1.):
    # One rigid plow. The upper hinge is the carrier pivot, and the narrow
    # top mounts to the bumper. It retains the same grill and reinforced lip
    # in both views.
    def at(side,front):return tuple(mix(a,b,turn) for a,b in zip(side,front))
    c.poly([at(a,b) for a,b in zip(PILOT_SIDE,PILOT_HULL)],IRON,INK,2.7)
    box(c,-28,-13,28,-3,RED,bevel=3)
    if worn().solid_plow:
        # A sheet of plate that clears the line, with two ribs.
        c.poly([at((-22,0),(-21,0)),at((23,0),(21,0)),at((55,34),(41,34)),at((-23,34),(-41,34))],STEEL,INK,1.6)
        c.poly([at((-22,0),(-21,0)),at((23,0),(21,0)),at((33,11),(27,11)),at((-22,11),(-27,11))],STEEL_L,None)
        for j in (1,3,5):
            c.line([(-17+j*34/6,2),at((-17+j*10.6,33),((-17+j*34/6)*2.12,33))],IRON,2.6)
    else:
        plow_bars(c,at)
    c.poly([at((-28,34),(-46,34)),at((60,34),(46,34)),at((68,39),(46,38.5)),at((62,43),(46,43)),at((-28,43),(-46,43))],RED_D,INK,1.8)
    c.line([at((-24,36),(-42,36)),at((58,36),(42,36))],RED_L,2.)
    for x in (-20,20):rivet(c,x,-8,2.5,BRASS)


def plow_bars(c,at):
    c.poly([at((-21,1),(-20,1)),at((22,1),(20,1)),at((53,33),(39,33)),at((-21,33),(-39,33))],BLACK,None)
    for j in range(7):
        x=-17+j*34/6
        c.line([(x,1),at((-17+j*10.6,33),(x*2.12,33))],STEEL_L,3.)


# A genuine sliding faceplate, not a visibility switch. The pin slides in
# the plate's two long slots; it stays engaged over the full 48 px stroke.
MASK_TRAVEL = 48.
MASK_PIN_Y = 15.
MASK_PIN_X = 34.
MASK_CENTER = (4., -9.)


class Shifted:
    """Move the local art of a fitting to its place on a larger part."""

    def __init__(self, c, x, y, way=1):
        self.c, self.x, self.y, self.way = c, x, y, way

    def _at(self, p):
        return self.way*p[0]+self.x, self.way*p[1]+self.y

    def poly(self, pts, *args, **kwargs):
        self.c.poly([self._at(p) for p in pts], *args, **kwargs)

    def line(self, pts, *args, **kwargs):
        self.c.line([self._at(p) for p in pts], *args, **kwargs)

    def oval(self, p, *args, **kwargs):
        self.c.oval(self._at(p), *args, **kwargs)

    def disk(self, p, *args, **kwargs):
        self.c.disk(self._at(p), *args, **kwargs)


def helmet(c):
    headlight(c)
    # Armored helmet housing the folded brim leaves and telescoping crown.
    # On the rail it is the smokebox: rolled iron, with a riveted ring.
    hull=[(-36,-28),(-23,-41),(22,-41),(37,-28),(42,-10),(38,22),(24,35),(-24,35),(-39,22),(-43,-9)]
    c.poly(hull,BLACK,INK,2.7)
    def ring(u):
        y=-39+72*u
        half=40-15*abs(2*u-1)**3
        return (-half,y),(half,y)
    parts.round_strips(c,ring,parts.IRON_ROUND,16)
    c.poly([(-34,-19),(34,-19),(35,14),(-35,14)],IRON,INK,1.4)
    c.line([(-21,-36),(21,-36)],STEEL_L,2.2)
    # The cheek plates and red buffer stripe stay with the face housing.
    for x in (-35,35):
        c.poly([(x-5,-13),(x+5,-13),(x+5,17),(x-5,21)],BOILER_D,INK,1.3)
        rivet(c,x,5,2.1,BRASS)
    box(c,-36,18,36,30,RED_D,bevel=4)
    c.line([(-30,21),(30,21)],RED_L,1.8)
    for x in (-24,0,24):rivet(c,x,25.5,2.1,BRASS)


def headlight(c):
    # The lantern of the smokebox. It looks along the rail; on the robot it
    # is the lamp at the side of the helmet. Its middle is at (41,-13).
    c=Shifted(c,41,-13)
    box(c,-9,6,3,11,IRON,bevel=1)
    box(c,-9,-13,9,8,IRON,bevel=2)
    c.line([(-5,-10),(7,-10)],STEEL_L,1.6)
    c.poly([(-11,-13),(-5,-19),(5,-19),(11,-13)],BRASS_D,INK,1.4)
    c.line([(-6,-16),(5,-16)],GOLD,1.5)
    c.disk((0,-21),2.6,BRASS,INK,1.)
    box(c,9,-14,14,9,BRASS,bevel=1)
    c.oval((14.5,-2.5),3.4,9.5,'#fff1c6',INK,1.4)


def faceplate(c):
    # Closed: the bolted smokebox door, not a painted eye. Open: the same
    # panel is a rigid neck/chest gorget, with its guide slots retained.
    # The dark inset covers the whole lamp disk in rail mode.
    c.poly([(-37,-25),(37,-25),(42,-15),(42,16),(32,25),(-32,25),
            (-42,16),(-42,-15)],BOILER_D,INK,2.6)
    c.poly([(-35,-22),(35,-22),(39,-14),(39,-11),(-39,-11),(-39,-14)],BOILER_L,None)
    # A round dished door with two strap hinges and a brass boss.
    c.disk((0,0),24,BRASS_D,INK,1.7)
    c.disk((0,0),21.6,BRASS,None)
    c.disk((0,0),19.4,BOILER_D,INK,1.5)
    c.disk((-1.5,-1.5),15.,IRON,None)
    c.disk((-3,-3),10.5,'#5d5b65',None)
    c.line([polar(15.5,a) for a in range(195,256,10)],STEEL_L,1.9)
    for y in (-8,8):
        c.poly([(-27,y-2.4),(9,y-1.6),(12,y),(9,y+1.6),(-27,y+2.4)],STEEL,INK,1.)
        rivet(c,-24,y,1.9,BRASS)
    for a in range(20,380,60):rivet(c,*polar(21.6,a),1.6,GOLD_L)
    c.disk((0,0),5.6,BRASS_D,INK,1.3);c.disk((0,0),3.,GOLD,INK,.9)
    for x in (-34,34):
        box(c,x-3.6,-25,x+3.6,25,BLACK,bevel=2)
        c.line([(x-2,-22),(x-2,22)],STEEL,1.3)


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
    #: It pulls cars: a low drawbar is out behind it on the rails.
    couples: bool = False
    #: It flies: how far (frame pixels) its lowest sole is over the ground, how hard
    #: the jets in its shoes burn (0 is out), and where their flicker is (0 to 1).
    hover: float = 0.
    vents: float = 0.
    jets: float = 0.
    jet_phase: float = 0.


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
    # The carrier of the far arm slides down behind the barrel on the rail, so
    # no shoulder shows over the boiler.
    rise=35. if side<0 else track(t,[(0,14.),(.22,14.),(.46,35.),(1,35.)])
    mount=add(base,polar(rise,-90.))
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
    # On rails the plow hangs level from the front frame, and its nose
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
    return Pilot(root,elbow,mount,upper,lower,0.)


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
    origin=(CX,GROUND-support-motion.hover)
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
    # Local +x points rearward while stowed, and local +y points up. The rail
    # livery is real plate detail and is intentionally retained on the
    # robot's pauldrons/gauntlets.
    x0,x1,half = {'upper':(-7,71,33),'fore':(-5,74,33),'door':(-4,76,33)}[section]
    c.poly([(x0,-half+5),(x0+5,-half),(x1-6,-half),(x1,-half+5),
            (x1,half-6),(x1-6,half),(x0+5,half),(x0,half-5)],BOILER_D if far else BOILER,INK,2.3)
    # One sheet of plate, lit along its upper edge.
    parts.round_strips(c,lambda u:((x0+4,half-4-(2*half-8)*u),(x1-4,half-4-(2*half-8)*u)),
                       ((0.,BOILER_D),(1.,BLACK)) if far else ((0.,'#5b6270'),(.12,'#4a505d'),(.5,BOILER),(1.,BOILER_D)),12)
    parts.lining(c,x0+9,-half+16,x1-9,half-9,BRASS if far else GOLD)
    box(c,x0+3,-half+3,x1-3,-half+12,RED_D if far else RED,bevel=2)
    c.line([(x0+7,-half+10),(x1-7,-half+10)],RED_L,1.5)
    for x in (x0+5,x1-5):
        for y in (-half+16,0,half-7):rivet(c,x,y,1.8,BRASS)
    if section=='door':
        # Tender-side coal ventilation grille, now a forearm shield.
        for x in range(17,58,8):
            box(c,x,-8,x+3.4,15,INK,edge=None,bevel=1)
            c.line([(x+4,-7),(x+4,14)],STEEL,1.)
        c.disk((0,0),7,BRASS_D,INK,1.4);rivet(c,0,0,2.8,STEEL)
    elif section=='fore':
        if worn().badge:
            # The plate is stowed upside down on the rails, where it is read.
            return worn().badge(Shifted(c,34,4,-1))
        # The badge of the gang: a crossed diamond.
        for r,fill in ((14,BRASS_D),(10.5,RED),(5,GOLD)):
            c.poly([(34,4-r),(34+r*1.15,4),(34,4+r),(34-r*1.15,4)],fill,INK,1.2)
    else:
        for r,fill in ((10,BRASS_D),(6,GOLD)):
            c.poly([(30,3-r),(30+r,3),(30,3+r),(30-r,3)],fill,INK,1.1)


def running_board_angle(t,side,thigh):
    # Remains horizontal until the chassis unlocks; then follows its leg.
    return mix(180. if side<0 else 0.,thigh,track(t,[(0,0),(.14,0),(.29,.55),(.47,1),(1,1)]))


# The front frame carries the pilot on the rails. It slides back behind the
# running board before the front leg unlocks.
FRONT_FRAME_STROKE = 126.


def front_frame_slide(t):
    return -FRONT_FRAME_STROKE*track(t,[(0,0),(.02,0),(.15,1),(1,1)])


def front_frame(c):
    box(c,96,4,238,23,IRON,bevel=3)
    c.line([(100,7),(234,7)],STEEL,1.6)
    c.line([(100,19),(234,19)],BLACK,2.)
    for x in (122,146,170,194,218):rivet(c,x,13,1.9,BRASS)


def running_board(c,side):
    # The two pieces form a continuous level sill when folded. Their hinges
    # become the robot's armored thighs; the red edge is a true rail stripe.
    # It lies below the hinge line, so the barrel shows above it.
    def P(x,y):return (x,y if side>0 else -y)
    def po(pts,fill,edge=INK,w=1.6):c.poly([P(*v) for v in pts],fill,edge,w)
    def li(pts,fill,w=1.5):c.line([P(*v) for v in pts],fill,w)
    po([(-28,1),(110,1),(116,6),(110,17),(88,22),(-23,22),(-29,17)],BLACK)
    po([(-27,2),(110,2),(114,6),(110,11),(-27,11)],RED)
    li([(-25,4),(108,4)],RED_L,1.8)
    po([(-20,14),(100,14),(92,19),(-17,19)],IRON,None)
    for x in (-19,4,28,53,78,101):rivet(c,*P(x,14.5),1.8,BRASS)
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


#: Where the crank pins stand on the rail when the engine is at rest.
RAIL_CRANK = 52.


def crank_turn(side, rise, crank=0.):
    """Turn the cranks from their parked place on the leg.

    On the rail the four pins stand at one angle, so one level bar joins them.
    On the robot each pin lies on the line of its own shin.
    """
    rail_lower = math.degrees(_RAIL_SLOPE)
    if side < 0:
        rail_lower = 180.-rail_lower
    apart = (RAIL_CRANK-rail_lower-180.+180.) % 360. - 180.
    return crank + apart*(1.-rise)


def drawbar_angle(t, side, coupling):
    """The half of the middle bar: level on the rail, along the leg rod on the robot."""
    level = 180. if side > 0 else 0.
    return level + ((coupling-level+180.) % 360.-180.)*track(t,[(0,0),(.12,0),(.34,1),(1,1)])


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
# The crown comes up between the leaves, and the whole hat goes up clear of the
# helmet. There it goes from behind the helmet to in front of it, where the two
# do not touch, and it drops onto the brow.
CROWN_KEYS = ((0,6.),(.50,6.),(.58,-47.),(.62,-47.),(.74,-69.),(.83,-69.),(.88,-45.),(.91,-47.),(1,-47.))
HAT_TURNS = .82


def split_time(t):
    return min(1.,max(0.,t/BODY_END)), max(0.,min(1.,(t-BODY_END)/(1.-BODY_END)))


def hat_geometry(u):
    angle=track(u,BRIM_KEYS)
    # The four-pixel sliding hinge bed clears the helmet roof as the
    # leaves swing out. From the time the crown is between them, they go up
    # and down with it.
    crown=track(u,CROWN_KEYS)
    lift=track(u,[(0,0),(.08,0),(.39,4),(1,4)])+(-47.-crown if u>=.58 else 0.)
    return {s:(add(hinge,(0.,-lift)),s*angle) for s,hinge in HAT_HINGES.items()},(0.,crown)


def hat_lift(c):
    # One rod at the back lifts the hat and lowers it. It is fixed under the
    # crown and slides behind the helmet, so its length does not change.
    box(c,-5,0,5,28,STEEL,bevel=1)
    c.line([(-2,2),(-2,26)],STEEL_L,1.8)
    box(c,-11,-3,11,4,BRASS,bevel=1)


def hat_brim(c,side):
    if worn().brim:
        return worn().brim(c,side)
    # Rigid flared, slightly upswept brim with a recessed hinge pin.
    # Side-specific shape is simply a reflection about the center plane.
    def P(x,y):return (side*x,y)
    c.poly([P(*v) for v in [(-4,-3),(9,-5),(20,-5),(30,-9),(39,-13),
                           (43,-12),(43,-6),(38,0),(27,5),(11,7),(-4,5)]],BLACK,INK,2.2)
    c.poly([P(*v) for v in [(0,-2),(16,-3),(29,-6),(40,-10),(38,-5),(27,0),(10,3),(0,3)]],IRON,None)
    c.line([P(*v) for v in [(5,4),(19,3),(32,-1),(40,-7)]],STEEL_L,1.8)
    c.disk((0,0),4.8,BRASS_D,INK,1.1);rivet(c,0,0,2.,STEEL)


def hat_crown(c):
    if worn().crown:
        return worn().crown(c)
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
    # The front of the brim is the crown's bottom flange. It joins the
    # already-deployed leaves and locks the two hinges.
    parts.hat_front(c,BLACK,STEEL_L)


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


def jet_flame(c, power, phase):
    """A drawn flame under a sole: three flat tones in ink, its tip down."""
    wag = math.sin(math.tau*phase)
    long = 84.*power*(1.+.16*math.sin(math.tau*(2.*phase+.2)))
    def tongue(width, length, fill, ink=None, thick=0.):
        tip = (wag*7.*length/84., length)
        side = [(-width,0.),(-width*1.12,length*.22),(-width*.62,length*.56)]
        lick = [(width*.60,length*.50),(width*1.12,length*.20),(width,0.)]
        c.poly(side+[tip]+lick, fill, ink, thick)
    tongue(21., long, '#e2582a', INK, 2.6)
    tongue(14., long*.70, '#f7a52e')
    tongue(7.5, long*.40, '#fff0b8')


def coupling_link(c):
    beam(c,COUPLING_LINK,4.5,STEEL_L)
    c.disk((0,0),4.8,BRASS,INK,1.2)


def drawbar(c):
    beam(c,COUPLING_LINK,4.5,STEEL_L)
    c.disk((COUPLING_LINK,0),4.8,BRASS,INK,1.2)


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
    if motion.couples and t < .12:
        slide = COUPLER_STROKE*track(t,[(0,0),(.1,1),(1,1)])
        mounted('coupler',(slide-COUPLER_FACE,GROUND-COUPLER_HEIGHT-origin[1]),coupler)
    def leg(side):
        l=legs[side];far=side>0;name='front' if far else 'rear'
        segment(name+'_thigh',l.root,THIGH,l.upper,parts.thigh,far,parent='hip_crossmember')
        segment(name+'_shin',l.knee,SHIN,l.lower,parts.shin,far,parent=name+'_thigh')
        joint(name+'_hip',l.root,17,far,parent='hip_crossmember')
        joint(name+'_knee',l.knee,18,far,parent=name+'_thigh')
        mounted(name+'_inner_hanger',l.root,lambda d:beam(d,INNER_HANGER,7,IRON),
                inner_drive(l,side,rise,motion.crank).hanger_angle,far,parent=name+'_hip')
        joint(name+'_ankle',l.ankle,13,far)
        mounted(name+'_boot',l.ankle,lambda d:boot(d,far),key=far)
        h=shoe_hinge(l)
        mounted(name+'_heel_carrier',l.ankle,lambda d:beam(d,math.hypot(*SHOE_HINGE),7,IRON),
                direction_degrees(l.ankle,h),far,parent=name+'_shin')
        mounted(name+'_shoe',h,lambda d:shoe(d,far),l.foot_angle,far,parent=name+'_heel_carrier')
    def wheels(side):
        l=legs[side];far=side>0;name='front' if far else 'rear'
        turn = crank_turn(side, rise, motion.crank)
        wheel_angle = l.lower + 180. + turn
        rod_root, crank_pin, rod_angle = driver_rod(l, turn)
        mounted(name+'_link',rod_root,lambda d:beam(d,DRIVER_OFFSET-parts.CRANK_THROW,4.2,STEEL_L),
                rod_angle,far,parent=name+'_shin')
        mounted(name+'_driver',l.driver,lambda d:wheel(d,DRIVER_RADIUS,True),wheel_angle,far,parent=name+'_shin')
        mounted(name+'_crank_pin',crank_pin,lambda d:d.disk((0,0),5.1,BRASS,INK,1.25),key=far,parent=name+'_driver')
        mounted(name+'_truck',add(l.ankle,(side*10,1)),lambda d:wheel(d,BOOT_RADIUS,False),l.lower-90+motion.crank,far,
                parent=name+'_shin')
        g=inner_drive(l,side,rise,turn)
        mounted(name+'_inner_driver',g.center,lambda d:wheel(d,INNER_DRIVER_RADIUS,True),wheel_angle,far,
                parent=name+'_inner_hanger')
        # Half of the bar between the two pairs. The halves meet in the middle
        # on the rail, and each lies along the rod of its own leg on the robot.
        # They are as long as that rod, so nothing stretches.
        middle=drawbar_angle(t,side,direction_degrees(g.pin,g.elbow))
        mounted(name+'_drawbar',g.pin,drawbar,middle,far,parent=name+'_inner_driver')
        # The two rod links share the actual pin and hinge centers. A single
        # parked crank phase is used for this transformation clip.
        mounted(name+'_coupling_a',g.pin,coupling_link,
                direction_degrees(g.pin,g.elbow),far,parent=name+'_inner_driver')
        mounted(name+'_coupling_b',g.elbow,coupling_link,
                direction_degrees(g.elbow,g.outer_pin),far,parent=name+'_coupling_a')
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
    if motion.vents > 0.:
        def plate(d):
            d.poly([(-10., -4.), (10., -4.), (9., 4.), (-9., 4.)], '#c68a48', INK, 2.)
        for side in (1, -1):
            foot = legs[side]
            hinge = shoe_hinge(foot)
            name = 'front' if side > 0 else 'rear'
            for edge, sign in (('left', -1), ('right', 1)):
                x = 33. + sign * (10. + 12. * motion.vents)
                pivot = add(hinge, rot((x, 24.), foot.foot_angle))
                mounted(f'{name}_vent_{edge}', pivot, plate, foot.foot_angle + sign * motion.vents * 35.)
    if motion.jets > 0.:
        for side in (1,-1):
            l=legs[side]
            # The mouth of the jet is in the middle of the sole.
            mouth=add(shoe_hinge(l),rot((33.,24.),l.foot_angle))
            phase=(motion.jet_phase+(.4 if side>0 else 0.))%1.
            mounted(('front' if side>0 else 'rear')+'_jet',mouth,lambda d:jet_flame(d,motion.jets,phase),
                    l.foot_angle,key=(motion.jets,round(phase,4)))
    leg(1); leg(-1)
    # Rigid crossmember ties the two chassis halves together in both modes.
    # It is also the robot's actual pelvic bearing, not a new costume piece.
    def crossmember(d):
        box(d,-42,-17,42,17,BLACK,bevel=4)
        box(d,-38,-12,38,-5,RED_D,bevel=2)
        d.line([(-35,-10),(35,-10)],RED_L,1.6)
        for x in (-33,33):rivet(d,x,1,4.,BRASS)
        # The cylinder block of both pairs of drivers. The pilot covers it
        # on the hips of the robot.
        parts.round_box(d,-17,12,17,42,parts.IRON_ROUND,w=2.,count=12)
        for x in (-17,12):parts.round_box(d,x,10,x+5,44,parts.BRASS_ROUND,w=1.3)
        d.line([(-10,20),(10,20)],STEEL_L,1.6)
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
    front=legs[1]
    board=running_board_angle(t,1,front.upper)
    mounted('front_frame',add(front.root,polar(front_frame_slide(t),board)),front_frame,board)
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
    def hat():
        for side,(hinge,angle) in leaves.items():
            mounted('hat_brim_'+str(side),add(head,hinge),lambda d:hat_brim(d,side),angle,side,parent='head')
        mounted('hat_crown',add(head,crown),hat_crown,parent='head')
    # At the bottom it rests on its stop, all of it behind the helmet.
    mounted('hat_lift',add(head,(0.,min(crown[1]+8.,2.))),hat_lift,parent='head')
    if hat_t < HAT_TURNS:
        hat()
    mounted('head',head,helmet,parent='neck_link')
    expression = (motion.blink, motion.squint, motion.gaze)
    mounted('eye',add(head,(7,-9)),lambda d:parts.headlamp(d,blink=motion.blink,squint=motion.squint,gaze=motion.gaze),
            key=expression,parent='head')
    mounted('faceplate',add(head,add(MASK_CENTER,(0,mask_offset(t)))),faceplate,parent='head')
    for side in (-1,1):
        mounted('mask_guide_'+str(side),add(head,(MASK_CENTER[0]+side*MASK_PIN_X,MASK_PIN_Y)),
                lambda d:d.disk((0,0),3.4,BRASS,INK,1.2),key=side,parent='head')
    if hat_t >= HAT_TURNS:
        hat()
    for side in (-1,1):
        l=legs[side];name='front' if side>0 else 'rear'
        mounted(name+'_running_board',l.root,lambda d:running_board(d,side),
                running_board_angle(t,side,l.upper),side,parent=name+'_thigh')
    wheels(1);wheels(-1)
    # The pilot is the same plate in both forms, and is drawn on the near
    # face of the carrier and nose in rail form / hips in robot form.
    joint('pilot_mount',pilot.mount,13,False)
    turn=pilot_turn(rise)
    mounted('waist',pilot.mount,lambda d:waist(d,turn),pilot.angle,key=turn)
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
        mounted('steam', add(stack_at, (0., 4. - worn().mouth)), lambda d: exhaust_cloud(d, phase, power, upright),
                key=(phase, power, upright), parent='stack')
    return c, records


# The knuckle of the low drawbar: how far behind the hip its face is, and its
# height over the rail. It slides in as the locks open.
COUPLER_FACE, COUPLER_HEIGHT, COUPLER_STROKE = 230., 46., 95.


def coupler(c):
    box(c,8,-5,118,5,IRON,bevel=1)
    c.line([(12,-3),(114,-3)],STEEL_L,1.4)
    c.poly([(16,-5),(10,-8),(0,-8),(0,8),(10,8),(16,5)],STEEL,INK,1.8)
    c.line([(2,-5.5),(9,-5.5)],STEEL_L,1.3)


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
