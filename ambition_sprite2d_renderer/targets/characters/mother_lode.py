"""Draw Mother Lode's bedrock shell and exposed mineral seams."""
from math import pi, sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageOps

from ...authoring.common_draw import Canvas
from ...authoring.rig import (
    direction_degrees,
    add, lerp_tuple as mix, frame_phase as phase, rotate_point as rot, smooth_track as track,
)
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = "mother_lode"
FRAME_SIZE = (768, 864)
# Center the unchanged 154x208 logical body in the expanded frame. The
# larger silhouette extends above and around it, not below the floor.
BODY = (307, 328, 461, 536)
ROWS = [
    ("idle", 8, 125), ("hammer_lift", 10, 90), ("side_sweep", 8, 49),
    ("fault_coil", 9, 95), ("fault", 8, 51), ("shed_tell", 10, 105),
    ("shed", 10, 54), ("hit", 5, 66), ("death", 18, 70), ("death_idle", 1, 250),
    ("split_tell", 12, 100), ("split", 8, 51), ("core_open", 12, 80),
    # Additional art-only locomotion clips. The existing boss sheet does not
    # select these until the encounter gains a locomotion policy.
    ("rise", 12, 100), ("stand_idle", 8, 125), ("walk", 16, 100), ("lower", 12, 100),
]

INK = (26, 19, 34)
BEDROCK = (73, 59, 82)
SLATE = (103, 83, 105)
IRON = (137, 101, 105)
GALENA = (121, 136, 148)
COPPER = (200, 122, 85)
AMBER = (255, 203, 117)
IVORY = (255, 239, 191)
JADE = (125, 238, 207)
VIOLET = (204, 135, 246)
ROSE = (255, 142, 182)
OXIDES = ((244, 173, 110), (231, 123, 170), (164, 113, 219), (105, 170, 214), (102, 213, 182))


def colour(a, b, t):
    return tuple(round(v) for v in mix(a, b, t))


def face_gradient(c, path, fill, light):
    """Shade the face within its bevel."""
    points = [(round(x * c.s), round(y * c.s)) for x, y in path]
    x0 = min(x for x, _ in points)
    y0 = min(y for _, y in points)
    size = (max(x for x, _ in points) - x0 + 1, max(y for _, y in points) - y0 + 1)
    mask = Image.new("L", size)
    draw_mask = ImageDraw.Draw(mask)  # raw-draw-ok: Write coverage in an L mask.
    draw_mask.polygon([(x - x0, y - y0) for x, y in points], fill=255)
    ramp = Image.linear_gradient("L").resize(size)
    shade = ImageOps.colorize(ramp, colour(fill, IVORY, light * 0.31), colour(fill, INK, 0.32))
    c.image.paste(shade, (x0, y0), mask)


def bevel(c, path, fill, *, light=0.6, width=0.13, seed=0):
    """Put an edge, a bevel and small mineral grains on a plate."""
    cx = sum(x for x, _ in path) / len(path)
    cy = sum(y for _, y in path) / len(path)
    land = [mix(p, (cx, cy), width) for p in path]
    c.poly(path, INK, INK, 2.8)
    rim = colour(fill, IVORY, light * 0.54)
    for i, a in enumerate(path):
        j = (i + 1) % len(path)
        b = path[j]
        facing = (b[0] - a[0]) * 0.77 - (b[1] - a[1]) * 0.55
        shade = rim if facing > 2 else colour(fill, INK, 0.52)
        c.poly([a, b, land[j], land[i]], shade, None)
    c.line(path, INK, 1.35, closed=True)
    face_gradient(c, land, fill, light)

    rng = Random(seed)
    for i, a in enumerate(land):
        b = land[(i + 1) % len(path)]
        for _ in range(round(abs((a[0]-cx)*(b[1]-cy) - (a[1]-cy)*(b[0]-cx)) / 230)):
            s = rng.uniform(0.1, 0.88)
            point = mix((cx, cy), mix(a, b, rng.random()), s)
            c.line([point, add(point, (rng.uniform(0.9, 3.3), rng.uniform(-0.8, 0.35)))],
                   colour(fill, IVORY if rng.random() < 0.57 else INK, rng.uniform(0.10, 0.34)), 0.8)


def vein(c, path, hue, power=0.0):
    c.line(path, colour(INK, hue, 0.26), 5.7 + 3 * power)
    c.line(path, colour(IRON, hue, 0.65 + 0.35 * power), 1.9 + 2.0 * power)
    if power >= 0.6:
        c.line(path[1:-1], colour(hue, IVORY, 0.54), 1.05)
    for i in range(1, len(path) - 1):
        x, y = path[i]
        if i % 2:
            c.line([(x, y), (x - 5, y + 1), (x - 8, y + 5)], colour(IRON, hue, 0.58), 1.15)


def crystal(c, base, tip, width, hue, *, light=0.0):
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = (dx * dx + dy * dy) ** 0.5
    side = (dy * width / length, -dx * width / length)
    left = add(mix(base, tip, 0.77), side)
    right = add(mix(base, tip, 0.61), (-side[0], -side[1]))
    left_heel = add(base, (side[0] * 0.73, side[1] * 0.73))
    right_heel = add(base, (-side[0] * 0.64, -side[1] * 0.64))
    ridge = mix(base, tip, 0.7)
    c.poly([left_heel, left, tip, right, right_heel], colour(hue, INK, 0.35), INK, 1.7)
    c.poly([left_heel, left, tip, ridge, base], colour(hue, INK, 0.16), None)
    c.poly([left, tip, ridge], colour(hue, IVORY, 0.45 + 0.3 * light), None)
    c.poly([ridge, tip, right], colour(hue, INK, 0.6), None)
    c.line([left, tip, right], colour(hue, IVORY, 0.38 + 0.40 * light), 1.12)
    c.line([base, ridge], colour(hue, IVORY, 0.48 + 0.29 * light), 1.12)
    c.line([mix(left_heel, left, 0.42), mix(base, ridge, 0.49), mix(right_heel, right, 0.43)],
           colour(hue, IVORY, 0.24), 1.05)


def hopper(c, base, size, angle, power, offset):
    """Draw a recessed bismuth crystal with stepped oxide bands."""
    def square(radius, depth):
        return [add(base, rot((radius * x, radius * y + depth), angle))
                for x, y in ((-1.0, -0.67), (0.70, -1.0), (1.0, 0.61), (-0.67, 1.0))]

    outer = square(size, 0)
    heel = square(size * 0.82, size * 0.70)
    c.poly([outer[0], outer[1], outer[2], heel[2], heel[3], heel[0]], (69, 41, 77), INK, 2.2)
    c.poly(square(size, 0), (37, 24, 53), INK, 2.2)
    for k in range(5):
        start = square(size * (1 - k * 0.166), k * size * 0.08)
        lip = square(size * (0.91 - k * 0.166), k * size * 0.08)
        inset = square(size * (0.834 - k * 0.166), (k + 1) * size * 0.08)
        for i in range(4):
            j = (i + 1) % 4
            hue = OXIDES[(offset + k + i) % len(OXIDES)]
            face = colour(hue, INK, 0.09 * k)
            c.poly([start[i], start[j], lip[j], lip[i]], colour(face, IVORY, power * 0.5), None)
            c.poly([lip[i], lip[j], inset[j], inset[i]], colour(face, INK, 0.53), None)
        c.line([start[3], start[0], start[1]], colour(OXIDES[(offset+k) % len(OXIDES)], IVORY, 0.50), 0.95)


def core(c, at, scale, power):
    def p(x, y):
        return add(at, (x * scale, y * scale))

    shell = [p(-19, 2), p(-10, -13), p(7, -18), p(23, -6), p(17, 11), p(1, 18), p(-14, 13)]
    bevel(c, shell, (98, 47, 64), light=0.48, width=0.24, seed=12)
    c.poly([p(-10, 3), p(-2, -8), p(9, -11), p(14, -1), p(8, 10), p(-4, 10)], COPPER, INK, 1.4)
    c.poly([p(-2, -8), p(9, -11), p(12, -4), p(-5, 2)], AMBER, None)
    c.poly([p(-5, 2), p(12, -4), p(5, 8), p(-4, 10)], colour(COPPER, AMBER, power), None)
    c.line([p(-7, 0), p(-1, -6), p(7, -8)], IVORY, 0.85 + power)
    c.line([p(-19, 3), p(-12, -11), p(-2, -14)], colour(COPPER, IVORY, 0.20), 1.15)


# Mineral painting helpers are shared with Listening Seam. Keep its existing
# bevel/core/vein vocabulary independent of the new boss-specific rig.
import math
import sys
from dataclasses import dataclass
from ...authoring.part_scene import PartScene
from .bismuth_elemental import crystal as bismuth_crystal
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.part_flipbook import publish_rig_flipbook

GROUND = 536
BODY_BOX = BODY
BASALT = (56, 48, 65)
SHALE = (94, 79, 88)
RUST = (147, 100, 84)
GNEISS = (156, 132, 112)
QUARTZ = (221, 198, 163)


def piece(scene, name, at, painter, *, key=(), angle=0., scale_y=1.):
    # Paint in the shared local canvas about its pivot; keep the raster in
    # object space. Rotations and movement happen in the recorded draw.
    with scene.part(name, at, key=(name,key), degrees=angle, scale_y=scale_y):
        if not scene.cached:
            painter(scene.local, scene.center)


def glow_piece(scene, name, at, path, hue, energy, angle=0.):
    # Deliberate finite colour states, rather than a new whole stone raster
    # at every animation frame. Keep the idle seams subdued.
    q = round(max(0.,min(1.,energy))*4)/4
    piece(scene,name,at,lambda c,o:vein(c,[add(o,p) for p in path],hue,q),
          key=(hue,q),angle=angle)


@dataclass(frozen=True)
class Pose:
    lift: float=0.
    impact: float=0.
    crouch: float=0.
    arch: float=0.
    flare: float=0.
    opening: float=0.
    hurt: float=0.
    fall: float=0.
    energy: float=.12
    hue: tuple=AMBER
    blink: float=0.
    gaze: float=0.
    shout: float=0.
    breath: float=0.
    rise: float=0.
    stride: float=0.
    locomoting: bool=False


def pose(row,i,n):
    t=phase(i,n,row in ('idle','stand_idle','walk'))
    if row in ('rise','lower'):
        u=t if row=='rise' else 1-t
        u=track(u,[(0,0),(.22,.12),(.72,.83),(1,1)])
        return Pose(rise=u,energy=.12+.12*sin(pi*u),gaze=.25)
    if row=='stand_idle':
        return Pose(rise=1.,breath=2.5*sin(tau*t),blink=1. if i==n-1 else .25,gaze=.25)
    if row=='walk':
        return Pose(rise=1.,stride=t,locomoting=True,breath=3.5*sin(2*tau*t),gaze=.8)
    if row=='idle':
        return Pose(breath=2.1*sin(tau*t),blink=1. if i==n-1 else .25,gaze=.25)
    if row=='hammer_lift':
        u=track(t,[(0,0),(.32,.26),(.77,1),(1,1)])
        return Pose(lift=u,energy=.12+.88*u,shout=.35*u)
    if row=='side_sweep':
        # Last tell and first strike coincide; then fists contact the floor.
        lift=track(t,[(0,1),(.20,0),(1,0)])
        slam=track(t,[(0,0),(.20,1),(.50,1),(1,.18)])
        return Pose(lift=lift,impact=slam,crouch=.65*slam,energy=max(lift,slam,.25),shout=max(lift*.35,slam),opening=.5*track(t,[(0,0),(.52,0),(1,1)]))
    if row=='fault_coil':
        u=track(t,[(0,0),(.40,.35),(.85,1),(1,1)])
        return Pose(crouch=u,energy=.12+.88*u,hue=JADE,shout=.2*u)
    if row=='fault':
        u=track(t,[(0,1),(.24,.4),(1,0)])
        return Pose(crouch=u,impact=track(t,[(0,0),(.24,.54),(1,0)]),energy=max(u,.35),hue=JADE,shout=.85*sin(pi*t),opening=.5*t)
    if row=='shed_tell':
        u=track(t,[(0,0),(.4,.35),(1,1)])
        return Pose(arch=u,energy=.12+.88*u,hue=VIOLET,gaze=-u,shout=.4*u)
    if row=='shed':
        u=track(t,[(0,1),(.28,.5),(1,0)])
        return Pose(arch=u,flare=sin(pi*t),energy=max(u,.35),hue=VIOLET,gaze=-u,shout=.65*u,opening=.5*t)
    if row=='split_tell':
        u=track(t,[(0,0),(.40,.2),(.85,1),(1,1)])
        return Pose(crouch=u,energy=.12+.88*u,hue=ROSE,shout=.25*u)
    if row=='split':
        u=track(t,[(0,1),(.24,0),(1,0)])
        f=track(t,[(0,0),(.24,1),(.5,.7),(1,0)])
        return Pose(crouch=u,arch=.7*f,impact=.9*f,flare=f,energy=max(u,f,.35),hue=ROSE,shout=f,opening=.5*t)
    if row=='core_open':
        u=track(t,[(0,.5),(.18,1),(.66,1),(.94,0),(1,0)])
        return Pose(opening=u,crouch=.38*u,energy=.23+.25*u,shout=.2*u,blink=.5*u)
    if row=='hit':
        u=sin(pi*t)
        return Pose(hurt=u,blink=u,energy=.15+.5*u,shout=.45*u)
    if row in ('death','death_idle'):
        u=1. if row=='death_idle' else track(t,[(0,0),(.18,.08),(.40,.23),(.72,.86),(1,1)])
        return Pose(fall=u,opening=min(1,2*u),hurt=sin(pi*u),energy=.25+.4*sin(pi*u),blink=min(1,4*u),shout=sin(pi*u))
    raise ValueError(row)


# A monumental seam spirit. Her mineral mantle is scenery-like; the face,
# articulated arms and hands deliberately have stronger foreground contrast.
# These are *art* groups only, not world render layers or collision shapes.
from ...core.curves import bezier, bezier_path

CX = FRAME_SIZE[0] / 2
MANTLE = (70, 63, 82)
MANTLE_LIGHT = (99, 89, 105)
MANTLE_EDGE = (42, 37, 52)
HAIR = (101, 94, 117)
FACE = (174, 151, 137)
FACE_SHADE = (128, 108, 105)
HAND = (161, 139, 123)

class ColossusScene(PartScene):
    # The mantle is wider than the regular local raster. All the other
    # tracks still have tightly cropped, reusable part rasters.
    local_size = (612, 480)
    center = (306, 240)


def softened(points, rounds=2):
    """Carved stone with eased corners, rather than flat mechanical plates."""
    for _ in range(rounds):
        points = [p for a,b in zip(points, points[1:]+points[:1])
                  for p in (mix(a,b,.19),mix(a,b,.81))]
    return points


def sculpt(c,o,pts,tone,*,edge=INK,light=.55,rim=.12,rounds=2,weight=2.3):
    pts = softened(list(pts),rounds)
    cx = sum(x for x,y in pts)/len(pts); cy=sum(y for x,y in pts)/len(pts)
    outer=[add(o,p) for p in pts]
    inner=[add(o,mix(p,(cx,cy),rim)) for p in pts]
    c.poly(outer,colour(tone,INK,.38),edge,weight)
    face_gradient(c,inner,tone,light)
    n=len(outer)
    for k in range(n):
        j=(k+1)%n
        a,b=outer[k],outer[j]
        facing=(b[0]-a[0])*.72-(b[1]-a[1])*.48
        if facing>0:
            c.poly([a,b,inner[j],inner[k]],colour(tone,QUARTZ,.19+light*.22),None)
    c.line(outer,edge,weight,closed=True)


def curved_line(c,o,points,hue,width):
    c.line([add(o, p) for p in bezier_path(points, samples=16)], hue, width)


def paint_mantle(c,o):
    """A curved, layered mountain carapace above a mobile torso."""
    outline=[(-230,98),(-237,54),(-209,10),(-193,-48),(-167,-96),
             (-120,-138),(-62,-158),(10,-166),(87,-150),(148,-124),
             (187,-86),(209,-28),(229,20),(240,67),(219,113),
             (153,148),(66,158),(-46,157),(-143,140)]
    sculpt(c,o,outline,MANTLE,edge=MANTLE_EDGE,light=.45,rim=.10,rounds=1,weight=3.6)
    # Shelves are broad bedding planes wrapping the upper back, with darker
    # exposed undersides and broken edges. Their edges remain visible outside
    # the foreground shoulders; they do not look like a dress or skirt.
    for pts,tone in [
        ([(-226,65),(-205,16),(-174,-3),(-143,-47),(-105,-64),(-61,-75),(-31,-51),(-69,-22),(-105,30),(-163,73),(-205,90)],(99,82,94)),
        ([(-205,2),(-183,-49),(-145,-79),(-111,-102),(-63,-113),(-31,-89),(-65,-72),(-111,-59),(-153,-26),(-188,14)],(114,93,96)),
        ([(43,-109),(99,-110),(151,-89),(184,-55),(209,-13),(183,2),(144,-32),(98,-56),(57,-64),(23,-84)],(108,92,101)),
        ([(88,-47),(147,-34),(185,-2),(215,42),(233,71),(205,92),(159,67),(119,29),(76,2)],(102,86,97)),
        ([(-174,98),(-133,56),(-91,38),(-43,15),(7,18),(58,37),(103,68),(151,99),(181,130),(136,150),(-139,150)],(92,81,99)),
        ([(-107,135),(-79,95),(-49,72),(6,65),(45,78),(72,102),(104,139),(58,154),(-65,153)],(117,98,105)),
    ]:
        sculpt(c,o,pts,tone,edge=colour(MANTLE_EDGE,tone,.25),rim=.16,light=.48,rounds=1,weight=2.6)
    # Broad sediment seams and discontinuous ore streaks.
    for j in range(4):
        for side in (-1,1):
            y=24*j
            curved_line(c,o,[(side*(211-j*7),57+y*.32),(side*174,35+y*.36),(side*138,0+y*.40),(side*(105-j*5),-43+y*.72)],colour(MANTLE,QUARTZ,.25-j*.025),2.4)
    for j in range(3):
        y=102+j*16
        curved_line(c,o,[(-106+j*9,y),(0,y+14),(52,y-8),(105-j*10,y+3)],colour(MANTLE_LIGHT,INK,.37),2.4)
    rng=Random(871)
    for _ in range(140):
        y=rng.uniform(-30,134); x=rng.uniform(-1,1)*(142+max(0,y)*.31)
        c.line([add(o,(x,y)),add(o,(x+rng.uniform(1.4,4.0),y-.6))],colour(MANTLE,QUARTZ,rng.uniform(.13,.30)),1.)


# Separate dorsal outcrops. Each is attached to the moving mantle, not the
# head. Opaque bases and overlapping exposed strata seat the crystals in rock.
def dorsal_outcrop(c,o,side):
    def P(x,y): return add(o,(side*x,y))
    def rock(pts,tone,light=.55):
        sculpt(c,o,[(side*x,y) for x,y in pts],tone,light=light,rim=.17,rounds=1,weight=2.7)
    rock([(-76,45),(-85,1),(-58,-34),(-13,-62),(45,-58),(88,-29),(101,19),(75,58),(7,72)],(90,72,88),.45)
    # Tall quartz forms in a fan, interrupted by an asymmetrical bismuth
    # hopper. Their faceted tips rise well above the shoulders.
    hues=((139,187,225),(187,143,232),(115,202,212)) if side<0 else ((144,193,227),(192,154,239),(127,209,194))
    for base,tip,w,hue in [((-60,-5),(-88,-103),15,hues[0]),((-34,-20),(-46,-145),21,hues[1]),((4,-29),(14,-164),23,hues[0]),((37,-17),(67,-117),16,hues[2]),((66,9),(93,-65),12,hues[1])]:
        crystal(c,P(*base),P(*tip),w,hue,light=.55)
    bismuth_crystal(c,P(-27,-61),36,40,side*(19 if side<0 else 27),seed=13 if side<0 else 18,levels=4,shade=.94)
    bismuth_crystal(c,P(36,-37),28,31,-side*(16 if side<0 else 9),seed=20 if side<0 else 22,levels=3,shade=.88)
    crystal(c,P(62,-2),P(91,-103 if side<0 else -119),17,hues[1],light=.53)
    crystal(c,P(77,6),P(111,-67),12,hues[2],light=.49)
    crystal(c,P(-1,-9),P(-9,-101),14,hues[0],light=.47)
    # The shelf occludes the crystal roots and creates the impression of a
    # continuous ore seam. Its bevels are far heavier than crown ornament.
    rock([(-91,5),(-60,-12),(-15,-17),(35,-9),(78,-1),(102,17),(75,32),(25,27),(-25,22),(-66,38)],(148,105,87),.66)
    rock([(-80,40),(-55,26),(-14,32),(35,36),(76,27),(96,40),(69,57),(18,70),(-38,63)],(98,77,92),.43)
    c.line([P(-80,6),P(-54,-7),P(-14,-12),P(37,-4),P(77,3)],colour(COPPER,QUARTZ,.58),2.6)
    for x,y in [(-50,41),(-25,48),(23,49),(56,40)]:
        crystal(c,P(x,y),P(x+6,y-19),4.5,colour(hues[2],MANTLE,.25),light=.24)


def dorsal_ridge(c,o):
    # Short central ridge, visible between the two large outcrops.
    sculpt(c,o,[(-93,40),(-101,-4),(-65,-48),(-26,-60),(16,-70),(68,-44),(100,-5),(93,42)],(92,75,95),light=.43,rim=.14,rounds=1,weight=3)
    for x,y,h,w,col in [(-59,-5,74,14,(182,148,234)),(-23,-10,112,20,(132,191,228)),(18,-19,96,18,(160,219,215)),(56,-1,78,14,(178,147,221))]:
        crystal(c,add(o,(x,y)),add(o,(x+(.18*x),y-h)),w,col,light=.35)
    bismuth_crystal(c,add(o,(8,-49)),36,34,-8,seed=8,levels=4,shade=.92)
    sculpt(c,o,[(-99,6),(-62,-9),(-20,-7),(19,-15),(65,-6),(101,11),(81,35),(24,34),(-29,27),(-78,34)],(126,95,100),light=.55,rim=.18,rounds=1,weight=2.5)


def torso_stone(c,o):
    # Front thorax/abdomen, visibly supported by the hips rather than a
    # single silhouette that terminates at the floor.
    sculpt(c,o,[(-118,-75),(-78,-101),(-12,-111),(67,-101),(110,-74),(131,-13),(105,50),(66,92),(-66,93),(-110,53),(-129,-4)],colour(HAIR,HAND,.20),light=.46,rim=.11,rounds=2,weight=3.)
    # Large interlocked sediment slabs; avoid uniform abdominal armour or
    # capsule-like shapes. These are broad rocks with natural discontinuities.
    for pts,tone in [
        ([(-111,-34),(-89,-65),(-34,-72),(14,-60),(48,-38),(33,-7),(-17,3),(-71,-6),(-114,-13)],(121,101,101)),
        ([(33,-61),(84,-59),(109,-38),(114,-8),(71,17),(28,8),(11,-15)],(135,110,106)),
        ([(-109,-5),(-71,-17),(-24,-9),(14,5),(52,5),(90,21),(104,49),(69,66),(-15,63),(-88,51),(-111,28)],(107,91,99)),
        ([(-74,48),(-24,38),(19,49),(67,40),(91,65),(62,85),(6,95),(-63,86),(-88,69)],(125,104,104)),
    ]:
        sculpt(c,o,pts,tone,light=.52,rim=.17,rounds=1,weight=2.35)
    for pts in [ [(-93,8),(-70,3),(-42,16),(-19,11),(3,21)], [(26,28),(48,24),(69,31),(86,29)], [(-65,62),(-34,55),(-11,67),(13,64),(35,72)] ]:
        c.line([add(o,p) for p in pts],colour(SHALE,QUARTZ,.27),1.6)
    for x,y in [(-77,-22),(65,-16),(-41,41),(34,66)]:
        c.line([add(o,(x-7,y)),add(o,(x-3,y-6)),add(o,(x+4,y-4)),add(o,(x+10,y-10))],colour(COPPER,SHALE,.46),2.4)


def leg_stone(c,o,upper):
    pts=[(-44,-19),(-16,-29),(25,-24),(44,-2),(42,34),(34,64),(23,90),(0,96),(-31,84),(-41,50),(-46,16)] if upper else [(-34,-18),(-7,-22),(25,-15),(39,13),(36,51),(29,80),(10,100),(-24,92),(-38,66),(-43,21)]
    arm_stone(c,o,pts,colour(HAIR,HAND,.33 if upper else .43),111 if upper else 112)


def foot_stone(c,o,side):
    pts=[(side*x,y) for x,y in [(-42,-8),(-28,-27),(14,-29),(41,-18),(55,-2),(55,15),(40,22),(-36,22),(-53,12),(-53,1)]]
    sculpt(c,o,pts,colour(HAND,HAIR,.34),light=.55,rim=.17,rounds=1,weight=2.8)
    for k,x in enumerate((-39,-13,13,36)):
        # Flat, individually shaped rock toes with an actual bevel, attached
        # to a shared foot rather than a boot-like seam.
        w=(13,14,13,11)[k]; tip=(21,22,21,19)[k]
        poly=[(side*(x-w),3),(side*(x-w+2),-2),(side*(x+w-3),-3),(side*(x+w),5),(side*(x+w-2),tip-2),(side*(x-w+2),tip)]
        sculpt(c,o,poly,colour(HAND,HAIR,.38+k*.025),light=.52,rim=.19,rounds=1,weight=1.65)

def paint_mane(c,o):
    # Smooth, cascading stone locks frame the face like a sculpted hood.
    shape=[(-109,51),(-112,15),(-97,-45),(-71,-72),(-41,-89),(-5,-96),
           (39,-91),(82,-72),(106,-36),(113,14),(107,54),(92,92),
           (49,111),(6,96),(-49,111),(-93,90)]
    sculpt(c,o,shape,HAIR,light=.45,rim=.11,weight=3.)
    for side in (-1,1):
        for j in range(3):
            x=side*(51+j*17)
            curved_line(c,o,[(side*(25+j*8),-78+j*5),(x,-50),
                             (x+side*11,20),(side*(62+j*13),79+j*3)],colour(HAIR,QUARTZ,.22-j*.035),2.8-j*.45)
    c.line([add(o,(-45,-77)),add(o,(-15,-85)),add(o,(24,-84)),add(o,(51,-72))],colour(HAIR,QUARTZ,.44),2.1)


def lock(c,o,side,index):
    # Interleaved elongated gneiss locks, with subtly different mineral veins.
    shapes=[[(2,-30),(17,-35),(36,-22),(43,4),(38,33),(24,60),(12,84),(-7,108),(-15,112),(-11,98),(1,70),(7,40),(4,14),(-6,-9)],
            [(8,-22),(25,-26),(38,-11),(42,15),(36,40),(18,64),(1,90),(-12,96),(-6,76),(5,48),(9,24),(4,1)]]
    points=[(side*x,y) for x,y in shapes[index]]
    tone=HAIR if index==0 else colour(HAIR,FACE_SHADE,.37)
    sculpt(c,o,points,tone,light=.50,rim=.13,weight=2.5)
    curved_line(c,o,[(side*17,-23),(side*42,10),(side*25,61),(side*-5,96)],colour(tone,QUARTZ,.30),2.)
    curved_line(c,o,[(side*8,-19),(side*28,10),(side*17,54),(side*2,73)],colour(tone,INK,.42),1.5)


def paint_visage(c,o):
    def P(x,y):return add(o,(x,y))
    # A broad, weathered forehead, high cheekbones and a softly tapering
    # chin. The face is a single continuous stone, not a muzzle or mask.
    path=[(-70,-32),(-61,-58),(-39,-72),(-5,-77),(33,-73),(58,-55),
          (70,-32),(68,0),(61,28),(44,46),(24,65),(0,72),(-24,65),
          (-44,46),(-61,28),(-68,0)]
    sculpt(c,o,path,FACE,light=.79,rim=.15,weight=3.)
    for side in (-1,1):
        c.poly([P(side*x,y) for x,y in [(59,-19),(49,-28),(18,-22),(10,-6),(23,8),(50,10),(64,1)]],colour(FACE,FACE_SHADE,.49),None)
        cheek=softened([(side*x,y) for x,y in [(52,6),(59,22),(45,36),(30,42),(20,28),(27,18)]])
        c.poly([P(*p) for p in cheek],colour(FACE,QUARTZ,.17),None)
        curved_line(c,o,[(side*49,12),(side*43,19),(side*36,23),(side*28,25)],colour(FACE,QUARTZ,.35),1.9)
        # Fine creases, not cosmetic eyelashes. They read as an old face.
        curved_line(c,o,[(side*51,-8),(side*56,-4),(side*58,1),(side*59,5)],colour(FACE,FACE_SHADE,.75),1.4)
        curved_line(c,o,[(side*42,27),(side*36,33),(side*33,39),(side*31,45)],colour(FACE,FACE_SHADE,.62),1.4)
    # Long stone nose: shaded side plane and a warm edge, integrated into face.
    c.poly([P(-8,-22),P(5,-28),P(12,-9),P(14,13),P(5,22),P(-10,19),P(-15,11)],colour(FACE,FACE_SHADE,.72),None)
    c.poly([P(-8,-22),P(0,-27),P(2,10),P(-6,17),P(-15,11)],colour(FACE,QUARTZ,.39),None)
    c.line([P(-7,17),P(1,20),P(8,17)],colour(FACE_SHADE,INK,.38),1.7)
    curved_line(c,o,[(-29,-38),(-20,-40),(-11,-39),(-5,-37)],colour(FACE,FACE_SHADE,.29),1.15)
    c.line([P(49,-40),P(42,-32),P(45,-24)],colour(FACE,FACE_SHADE,.59),1.4)
    c.line([P(-60,12),P(-54,17),P(-56,24)],colour(FACE,FACE_SHADE,.58),1.4)
    rng=Random(284)
    for _ in range(23):
        x=rng.uniform(-46,46); y=rng.uniform(-56,-32)
        c.line([P(x,y),P(x+1.8,y+.3)],colour(FACE,QUARTZ,.27),.8)


def maternal_eyes(c,o,blink,shout,gaze,hurt):
    def P(x,y):return add(o,(x,y))
    for side in (-1,1):
        # The tilted upper lids and brows make the resting expression calm,
        # but can become stern without changing the anatomy or pupil count.
        x=side*34; y=-9
        half=20.; h=10.6*(1-.91*blink)*(1-.28*shout)
        tilt=-side*(2.0+4.0*shout-2*hurt)
        a=(x-half,y+tilt); b=(x+half,y-tilt)
        upper=bezier(a,(x-11,y-h-2),(x+10,y-h-1),b,n=18)
        lower=bezier(b,(x+12,y+h),(x-12,y+h+1),a,n=18)
        c.poly([P(*p) for p in upper+lower[1:]],colour(FACE,QUARTZ,.52),INK,1.35)
        if h>2:
            # The iris is clipped to the actual almond aperture, including
            # half-closed eyes; a blink cannot leave a floating pupil.
            pts=[P(*p) for p in upper+lower[1:]]
            mask=Image.new('L',c.image.size)
            d = ImageDraw.Draw(mask)  # raw-draw-ok: Write the iris aperture in an L mask.
            d.polygon([(px*c.s,py*c.s) for px,py in pts],fill=255)
            layer=Canvas(c.size,c.s)
            iy=y+min(2.,h*.25)+2*gaze
            ix=x+side*1.5+gaze*2.
            layer.oval(P(ix,iy),8.6,10.4,colour(COPPER,AMBER,.72),INK,1.3)
            layer.oval(P(ix,iy),4.4,6.6,INK,None)
            layer.disk(P(ix-2.3,iy-3),1.65,IVORY,None)
            from PIL import ImageChops
            layer.image.putalpha(ImageChops.multiply(layer.image.getchannel('A'),mask))
            c.image.alpha_composite(layer.image)
        c.line([P(*p) for p in upper],colour(INK,FACE_SHADE,.18),2.5)
        c.line([P(*p) for p in lower[2:-2]],colour(FACE_SHADE,QUARTZ,.35),1.3)
        # Arching brow with a gentle inner rise; lower into an attack glare.
        in_y=-24+5*shout-3*hurt; out_y=-21-3*shout
        a=(side*13,in_y); b=(side*54,out_y)
        curve=bezier(a,(side*23,-37+5*shout),(side*42,-34-2*shout),b,n=18)
        c.line([P(*p) for p in curve],colour(HAIR,INK,.27),5.1)
        c.line([P(px,py-1.6) for px,py in curve],colour(HAIR,QUARTZ,.27),1.3)


def mouth(c,o,shout,hurt):
    def P(x,y):return add(o,(x,y))
    # Mouth overlay is local to the head. The outer face contour never
    # splits into a disconnected jaw plate when the expression changes.
    up=1.0+shout*2.; down=2.8+shout*14.+hurt*2.
    corner=-2.0+3*shout+2*hurt
    a=(-23,corner+.65); b=(24,corner-.3)
    upper=bezier(a,(-11,-up),(11,-up),b,n=18)
    lower=bezier(b,(13,down+2),(-13,down+2),a,n=18)
    c.poly([P(*p) for p in upper+lower[1:]],colour(FACE_SHADE,INK,.55),None)
    if shout>.45:
        c.poly([P(-17,1),P(17,1),P(13,5),P(-12,5)],colour(QUARTZ,FACE,.35),None)
    c.line([P(*p) for p in upper],colour(FACE_SHADE,INK,.53),2.1)
    c.line([P(*p) for p in lower[5:-5]],colour(FACE,QUARTZ,.45),2.)
    if shout<.3:
        curved_line(c,o,[(-11,13),(-4,16),(5,16),(11,13)],colour(FACE,FACE_SHADE,.36),1.3)


def crown_root(c,o):
    # Mineral outcrops rise from the rock behind the hair.
    sculpt(c,o,[(-68,27),(-71,-5),(-47,-31),(-16,-37),(15,-36),(49,-27),(71,-4),(67,28)],HAIR,light=.38,rim=.16)
    for side in (-1,1):
        crystal(c,add(o,(side*45,6)),add(o,(side*61,-38)),10,(155,175,188),light=.12)
        bismuth_crystal(c,add(o,(side*40,-13)),20,22,side*16,seed=4+side,levels=3,shade=.85)
    bismuth_crystal(c,add(o,(-2,-28)),20,20,-7,seed=11,levels=4,shade=.88)


def forehead_lock(c,o):
    """A stone fringe grows from the crown and sweeps to one temple."""
    pts=[(-53,-71),(-43,-86),(-22,-94),(3,-94),(23,-88),(30,-77),
         (17,-78),(0,-72),(-16,-61),(-32,-53),(-43,-39),(-46,-27),
         (-54,-36),(-59,-50),(-58,-62)]
    tone=colour(HAIR,QUARTZ,.09)
    sculpt(c,o,pts,tone,light=.61,rim=.14,rounds=1,weight=2.5)
    curved_line(c,o,[(-46,-48),(-38,-72),(-10,-85),(17,-84)],
                colour(tone,QUARTZ,.43),2.7)
    curved_line(c,o,[(-48,-39),(-37,-62),(-17,-72),(-3,-78)],
                colour(tone,INK,.38),1.65)
    c.line([add(o,p) for p in [(-38,-60),(-28,-61),(-24,-68)]],
           colour(tone,QUARTZ,.25),1.2)


# The fault is part of the forehead. Its endpoints and branches remain fixed
# as the rock edges separate. Coordinates are relative to the core pivot.
FOREHEAD_FAULT = [(-39,-8),(-26,-5),(-17,-9),(-6,1),(2,-2),
                  (21,5),(28,-2),(38,1),(45,-1)]
FOREHEAD_SPREAD = [0,.24,.57,1.,.84,.70,.38,.16,0]


def forehead_fault(c,o,opening,power):
    """Draw the recessed mineral fault and its illuminated stone edges."""
    def P(pts): return [add(o,p) for p in pts]
    seam=FOREHEAD_FAULT
    # The break follows a jagged seam, not the outline of a separate gem.
    # A narrow contact crack remains when the forehead is closed.
    upper=[(x-.8*opening*w,y-(1.0+8.5*opening)*w)
           for (x,y),w in zip(seam,FOREHEAD_SPREAD)]
    lower=[(x+1.4*opening*w,y+(1.0+9.5*opening)*w)
           for (x,y),w in zip(seam,FOREHEAD_SPREAD)]
    heat=min(1.,opening*.82+power*.36)
    shadow=colour(FACE_SHADE,INK,.65)
    # The branching fractures taper into the face stone. They do not move
    # with the widening central cavity.
    branches=[([upper[2],(-15,-17),(-20,-23)],(1.65,.85)),
              ([lower[3],(-10,14),(-5,18)],(1.7,.85)),
              ([upper[6],(30,-10),(38,-13)],(1.45,.7)),
              ([lower[7],(42,12)],(1.1,))]
    for pts,widths in branches:
        for (a,b),width in zip(zip(pts,pts[1:]),widths):
            c.line(P([a,b]),colour(shadow,COPPER,heat*.55),width)
    c.poly(P(upper+lower[::-1]),shadow,None)
    if opening>.01:
        # Recessed faces follow the irregular edges. The upper wall stays
        # in shade and the lower lip catches light from the ore.
        middle=[mix(a,b,.50) for a,b in zip(upper,lower)]
        inner_top=[mix(a,b,.40) for a,b in zip(upper,lower)]
        inner_bottom=[mix(a,b,.79) for a,b in zip(upper,lower)]
        gold=colour(COPPER,AMBER,.45+.45*heat)
        light=colour(AMBER,IVORY,.24+.60*heat)
        c.poly(P(upper+inner_top[::-1]),colour(shadow,COPPER,.28+.28*heat),None)
        c.poly(P(inner_bottom+lower[::-1]),colour(FACE,AMBER,.30+.32*heat),None)
        c.poly(P(inner_top+inner_bottom[::-1]),gold,None)
        for k in range(1,len(seam)-2):
            a,b=inner_top[k:k+2]
            d,e=inner_bottom[k:k+2]
            c.poly(P([a,b,d]),colour(gold,light,.28+.14*(k%3)),None)
            c.poly(P([b,e,d]),colour(gold,COPPER,.25+.09*(k%2)),None)
        c.line(P(middle[2:5]),light,.8+1.7*opening)
        c.line(P(middle[5:7]),colour(light,AMBER,.35),.7+opening)
    c.line(P(upper),colour(shadow,FACE_SHADE,.20),1.05)
    c.line(P(lower),colour(FACE_SHADE,AMBER,.20+.63*heat),.9+opening*.7)
    # A warm highlight along the surrounding forehead shows the emitted
    # light without a detached halo or a change to the face silhouette.
    if opening>.01:
        lip=[(x,y+2.3*w) for (x,y),w in zip(lower,FOREHEAD_SPREAD)]
        c.line(P(lip[1:-1]),colour(FACE,AMBER,.32+.47*heat),1.4+opening*.6)
    elif heat>.23:
        c.line(P(seam[2:7]),colour(FACE_SHADE,AMBER,min(1.,heat*1.5)),1.05)


UPPER_GIANT=[(-34,-17),(-12,-27),(17,-23),(34,-7),(35,26),(27,62),(22,94),(2,113),(-22,104),(-33,67),(-37,23)]
FORE_GIANT=[(-30,-17),(-10,-23),(18,-18),(33,2),(33,30),(26,69),(17,108),(-6,121),(-24,106),(-35,64),(-39,21)]


def arm_stone(c,o,pts,tone,seed):
    sculpt(c,o,pts,tone,light=.57,rim=.16,rounds=1,weight=2.8)
    for k in range(4):
        y=8+22*k
        curved_line(c,o,[(-22,y),(0,y-10),(11,y+7),(24,y-2)],colour(tone,INK,.24),2.5)
        curved_line(c,o,[(-22,y-2),(0,y-12),(11,y+5),(24,y-4)],colour(tone,QUARTZ,.28),1.)
    rng=Random(seed)
    for _ in range(22):
        x=rng.uniform(-16,16);y=rng.uniform(-4,93)
        c.line([add(o,(x,y)),add(o,(x+2.7,y-.6))],colour(tone,QUARTZ,.29),.85)
    c.line([add(o,(-19,24)),add(o,(-13,32)),add(o,(-16,39))],colour(tone,INK,.32),1.3)


def palm(c,o,side):
    # Flat broad metacarpal surface. The fingers are separate parts below.
    pts=[(side*x,y) for x,y in [(-63,-17),(-43,-31),(-6,-35),(37,-34),(61,-23),(69,-2),(61,22),(31,32),(-31,29),(-60,18)]]
    sculpt(c,o,pts,HAND,light=.83,rim=.15,weight=3.)
    # Deliberately readable upper edge for potential future foot support.
    c.line([add(o,(side*x,y)) for x,y in [(-43,-27),(-5,-31),(35,-30),(54,-23)]],colour(HAND,QUARTZ,.68),2.5)
    curved_line(c,o,[(side*-42,-4),(side*-18,-14),(side*6,5),(side*45,-2)],colour(HAND,FACE_SHADE,.65),2.2)
    curved_line(c,o,[(side*-28,11),(side*-13,4),(side*3,17),(side*28,11)],colour(HAND,QUARTZ,.43),1.6)
    c.line([add(o,(side*37,-19)),add(o,(side*31,-10)),add(o,(side*35,0))],colour(HAND,FACE_SHADE,.75),1.4)


def finger(c,o,number):
    length=(32,38,36,29)[number]; width=(14,15,14,12)[number]
    pts=[(-width,-8),(-width*.65,-14),(width*.52,-14),(width,-4),(width,length-12),
         (width*.65,length-3),(0,length),(-width*.65,length-4),(-width,length-14)]
    sculpt(c,o,pts,colour(HAND,FACE_SHADE,.12+number*.03),light=.65,rim=.20,weight=2.4)
    curved_line(c,o,[(-width*.68,7),(-4,3),(4,5),(width*.65,10)],colour(HAND,INK,.34),2.2)
    c.line([add(o,(-width*.48,length-8)),add(o,(0,length-6)),add(o,(width*.45,length-9))],colour(HAND,QUARTZ,.40),1.4)


def thumb(c,o,side):
    pts=[(side*x,y) for x,y in [(-14,-14),(3,-19),(16,-7),(17,9),(8,26),(-6,27),(-17,16),(-19,0)]]
    sculpt(c,o,pts,colour(HAND,FACE_SHADE,.17),light=.67,rim=.19,weight=2.4)
    c.line([add(o,(side*-10,7)),add(o,(side*1,2)),add(o,(side*12,5))],colour(HAND,INK,.34),2.1)


WALK_GAIT=Gait(stride=74.,stance=.68,lift=33.)


def body_pose(q):
    # Maintain the authored floor and center; only the artwork rises.
    sway=12*sin(tau*q.stride) if q.locomoting else 0.
    sy=.86-.49*q.fall
    lift=95*q.rise+q.breath-13*q.crouch+7*q.arch
    at=(CX+sway+13*q.fall,GROUND-48-158*sy-lift)
    return at,sy,sway,lift


def hand_pose(q,side):
    # Shoulders and wrists are spaced out; no elbows folding across the
    # chest. Keep palms broad and almost horizontal in climbing recovery.
    at=(CX+side*251,GROUND-45.)
    at=mix(at,(CX+side*229,GROUND-310.+(14 if side==1 else 0)),q.lift)
    at=mix(at,(CX+side*271,GROUND-45.),q.impact)
    at=mix(at,(CX+side*241,GROUND-45.),q.crouch*.65)
    at=mix(at,(CX+side*257,GROUND-103.+(15 if side<0 else -13)),q.arch*.8)
    rest=(CX-239,GROUND-100.) if side<0 else (CX+201,GROUND-198.)
    at=mix(at,rest,q.opening)
    at=mix(at,(CX+side*259,GROUND-45.),q.fall)
    # Rise begins with both palms on the floor, then lifts them once the
    # legs can support the torso. Reverse the exact pose for lowering.
    release=track(q.rise,[(0,0),(.45,0),(.83,.85),(1,1)])
    at=mix(at,(CX+side*229,GROUND-126.),release)
    if q.locomoting:
        swing=sin(tau*(q.stride+(.5 if side<0 else 0)))
        at=add(at,(22*swing,14*swing))
    curl=max(q.lift,q.impact,q.crouch*.65,.28*q.rise)*(1-.90*q.opening)*(1-q.fall)
    ang=side*(24*q.lift-6*q.impact+10*q.rise)*(1-q.opening)*(1-q.fall)
    if q.locomoting: ang+=9*sin(tau*(q.stride+(.5 if side<0 else 0)))
    return at,ang,curl


def leg_pose(q,side,body):
    # Both hind feet contact the same floor. During walking their alternating
    # support/swing arcs use the shared surface gait. The authored walk is a
    # frontal, lateral weight-shift cycle; world travel is still engine-owned.
    hip=(body[0]+side*(92-7*q.rise),body[1]+78*(1-.45*q.fall))
    ankle=(CX+side*(119+18*(1-q.rise)),GROUND-22.)
    if q.locomoting:
        x,lift=WALK_GAIT.foot_offset(q.stride,0. if side>0 else .5)
        ankle=add(ankle,(x,-lift))
    # Resting/defeated legs tuck behind the lower body and fold outward.
    length1=65+29*q.rise; length2=70+31*q.rise
    reach=math.dist(hip,ankle)
    ratio=max(1.,(reach+5)/(length1+length2))
    knee,solved=two_bone_ik_points(hip,ankle,length1*ratio,length2*ratio,bend=side)
    assert math.dist(ankle,solved)<.01
    return hip,knee,solved

def angle_down(a,b):
    return direction_degrees(a, b)-90.


def hand_art(scene,label,side,at,ang,curl,q):
    # Palm/wrist connection is at the inner side; five distinct digits
    # move with the palm pivot throughout the animation.
    piece(scene,label+'_palm',at,lambda c,o:palm(c,o,side),angle=ang)
    for i,dx in enumerate((-44,-14,16,44)):
        # The outward-facing little finger has the shortest phalanges.
        index=3-i if side<0 else i
        a=add(at,rot((dx*(1+.045*q.opening),15-5*curl),ang))
        piece(scene,label+'_finger_'+str(i),a,lambda c,o,k=index:finger(c,o,k),angle=ang+(dx/44)*5*(1-curl),scale_y=.74+.15*q.opening-.31*curl)
    a=add(at,rot((-side*56,3),ang))
    piece(scene,label+'_thumb',a,lambda c,o:thumb(c,o,side),angle=ang-side*(32-23*curl),scale_y=1-.25*curl)
    glow_piece(scene,label+'_palm_seam',at,[(-39,-12),(-18,-19),(4,-12),(17,-17),(37,-9)],q.hue,q.energy,ang)


def render_frame(row,index,count):
    q=pose(row,index,count); scene=ColossusScene(sys.modules[__name__],subpixel=True)
    f=q.fall
    body,mantle_sy,sway,lift=body_pose(q)
    # Legs are separate proximal/distal parts. The same IK target used for
    # the shin is the actual foot attachment; no floating toes.
    for side,label in ((-1,'left'),(1,'right')):
        hip,knee,ankle=leg_pose(q,side,body)
        piece(scene,label+'_thigh',hip,lambda c,o:leg_stone(c,o,True),angle=angle_down(hip,knee),scale_y=math.dist(hip,knee)/94)
        piece(scene,label+'_shin',knee,lambda c,o:leg_stone(c,o,False),angle=angle_down(knee,ankle),scale_y=math.dist(knee,ankle)/94)
        piece(scene,label+'_foot',ankle,lambda c,o,s=side:foot_stone(c,o,s))
    # Dorsal ridges overlap the mantle and track its pose. Collapse folds
    # the formations with the shell; the crystals are not root-fixed props.
    # Crystal scale stays constant as the creature stands up.
    ridge_at=add(body,(0,-110*mantle_sy))
    piece(scene,'dorsal_ridge',ridge_at,dorsal_ridge,angle=7*f,scale_y=1-.38*f)
    for side,label in ((-1,'left'),(1,'right')):
        at=add(body,(side*(151 if side<0 else 155),-(69 if side<0 else 60)*mantle_sy))
        piece(scene,label+'_dorsal_outcrop',at,lambda c,o,s=side:dorsal_outcrop(c,o,s),angle=side*(4+18*f),scale_y=1-.36*f)
    piece(scene,'background_mantle',body,paint_mantle,scale_y=mantle_sy)
    thorax=add(body,(0,42-10*q.rise))
    piece(scene,'thorax',thorax,torso_stone,scale_y=1-.63*f)
    head_dy=q.breath+17*q.crouch-9*q.lift-13*q.arch+11*q.impact+7*q.hurt
    head=(CX+sway+10*q.hurt+31*f,GROUND-255+head_dy+132*f-95*q.rise)
    ha=-5*q.hurt+24*f+2.5*q.locomoting*sin(tau*q.stride)
    sy=1-.17*f
    def hpos(x,y):return add(head,rot((x,y*sy),ha))
    crown=hpos(0,-65)
    piece(scene,'back_crown',crown,crown_root,angle=ha,scale_y=sy)
    piece(scene,'head_mane',head,paint_mane,angle=ha,scale_y=sy)
    hands=[]
    for side,label in ((-1,'left'),(1,'right')):
        at,ang,curl=hand_pose(q,side)
        # Wrist connects to the upper palm face, rather than its inside edge.
        # This yields a straighter, outward-moving shoulder/elbow/hand chain.
        wrist=add(at,rot((-side*12,-24),ang))
        shoulder=(CX+sway+side*(145+12*q.arch+10*f),GROUND-203+head_dy*.42+119*f-87*q.rise)
        reach=math.dist(shoulder,wrist)
        # Most rest poses use a comfortably bent arm. Allow the massive arm
        # length to project naturally in different depths of the 2D view.
        ratio=max(1.,(reach+8)/214.)
        elbow,solved=two_bone_ik_points(shoulder,wrist,104*ratio,110*ratio,bend=side)
        assert math.dist(wrist,solved)<.01
        # When the hand is overhead, guide the elbow out from the shoulder
        # (the IK bend direction alone otherwise flips to the inside).
        guide=(shoulder[0]+side*(87+6*q.lift),mix(shoulder,wrist,.46)[1]+10)
        elbow=mix(elbow,guide,q.lift)
        # Resting shoulders slope down toward the hand instead of forming
        # a right-angle, inward-splayed elbow. This is a projected limb,
        # so the rig records the final solved segment lengths.
        natural=(shoulder[0]+side*67,mix(shoulder,wrist,.50)[1])
        elbow=mix(elbow,natural,.66*(1-q.lift)*(1-q.opening)*(1-f)*(1-.44*q.rise))
        # Keep raised recovery hands supported from below, and do not bury
        # any limb under the ground on collapse.
        recover=(CX+side*(207 if side<0 else 198),GROUND-(68 if side<0 else 124))
        elbow=mix(elbow,recover,q.opening*(1-f))
        elbow=mix(elbow,(CX+side*212,GROUND-68),f)
        elbow=(elbow[0],min(elbow[1],GROUND-47.))
        aa=angle_down(shoulder,elbow); ab=angle_down(elbow,solved)
        piece(scene,label+'_upper_arm',shoulder,lambda c,o,s=side:arm_stone(c,o,UPPER_GIANT,colour(HAIR,HAND,.31),70+s),angle=aa,scale_y=math.dist(shoulder,elbow)/108)
        piece(scene,label+'_forearm',elbow,lambda c,o,s=side:arm_stone(c,o,FORE_GIANT,colour(HAIR,HAND,.65),74+s),angle=ab,scale_y=math.dist(elbow,solved)/115)
        hands.append((label,side,at,ang,curl))
    piece(scene,'head',head,paint_visage,angle=ha,scale_y=sy)
    for side,label in ((-1,'left'),(1,'right')):
        for k in range(2):
            a=hpos(side*(53+12*k),-23+11*k)
            piece(scene,label+'_stone_lock_'+str(k),a,lambda c,o,s=side,j=k:lock(c,o,s,j),angle=ha+side*(5+9*k+9*f),scale_y=sy)
    expr=tuple(round(v*4)/4 for v in (q.blink,q.shout,q.gaze,q.hurt))
    piece(scene,'eyes_brows',head,lambda c,o:maternal_eyes(c,o,*expr),key=expr,angle=ha,scale_y=sy)
    ex=(round(q.shout*4)/4,round(q.hurt*4)/4)
    piece(scene,'jaw',hpos(0,43),lambda c,o:mouth(c,o,*ex),key=ex,angle=ha,scale_y=sy)
    # The core stays attached to the forehead. Quantized aperture and
    # charge states reuse rasters across frames and retain the pose timing.
    crest=hpos(0,-51)
    opening=round(q.opening*8)/8
    charge=round(q.energy*4)/4
    piece(scene,'amber_core',crest,lambda c,o:forehead_fault(c,o,opening,charge),
          key=(opening,charge),angle=ha,scale_y=sy)
    piece(scene,'forehead_stone_lock',head,forehead_lock,angle=ha,scale_y=sy)
    for args in hands:hand_art(scene,*args,q)
    if q.flare>.01:
        for k in range(4):
            s=-1 if k<2 else 1
            a=hpos(s*(73+q.flare*(20+13*(k%2))),-68-q.flare*(20+6*(k%2)))
            piece(scene,'shard_'+str(k),a,lambda c,o,k=k:crystal(c,add(o,(0,7)),add(o,(0,-10)),3.5,OXIDES[k],light=.6),angle=s*(28+q.flare*65))
    return scene.finish()


ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Mother Lode'},
    'body': {'body_plan': 'Quadruped', 'body_kind': 'Wide', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk'},
    'animation_bindings': {'default': {'animation':'idle','events':[]}},
    'tags': ['boss','science','mine','elemental'],
    'authoring_description': 'An ancient maternal mountain spirit: massive quartz and bismuth outcrops on a layered mobile stone carapace, a weathered carved face, articulated legs and enormous hands. The amber core glows inside a fault in the forehead, framed by three prominent stone locks. Rise, stand_idle, walk and lower are art-only motion clips. World depth, hand platforms, collision and vulnerability remain runtime policy.',
}
# Keep existing rows/counts/timings. A future boss conductor may drive the
# hands independently and place the mantle behind the actors in world depth.
TWEENS=[r for r,_,_ in ROWS if r!='death_idle']
TRACK_PARENTS={'eyes_brows':'head','jaw':'head','head_mane':'head','back_crown':'head','amber_core':'head','forehead_stone_lock':'head',
               'dorsal_ridge':'background_mantle','thorax':'background_mantle'}
for label in ('left','right'):
    TRACK_PARENTS[label+'_dorsal_outcrop']='background_mantle'
    # Only dorsal and digit relationships are hierarchical. Limb placement
    # is solved in world space so tweening cannot apply a second FK transform.
    for k in range(2):TRACK_PARENTS[label+'_stone_lock_'+str(k)]='head'
    for k in range(4):TRACK_PARENTS[label+'_finger_'+str(k)]=label+'_palm'
    TRACK_PARENTS[label+'_thumb']=label+'_palm'
    TRACK_PARENTS[label+'_palm_seam']=label+'_palm'


# Keep the preceding redesign's per-row damage/body envelopes in world space.
# The art is much wider and taller now, but a new conductor, depth policy and
# hand/weak-spot collision rules must be authored together in a later pass.
# These are the previous publication's native-pixel rectangles, translated
# by the exact change of frame centre. Not inferred from the new silhouette.
_PREVIOUS_POSE_BOXES = {
    'core_open': (48, 31, 298, 243),
    'death': (27, 31, 339, 245),
    'death_idle': (27, 169, 339, 107),
    'fault': (49, 31, 295, 243),
    'fault_coil': (62, 31, 269, 243),
    'hammer_lift': (44, 19, 303, 255),
    'hit': (62, 31, 269, 243),
    'idle': (62, 29, 269, 245),
    'shed': (51, 18, 291, 256),
    'shed_tell': (62, 18, 269, 256),
    'side_sweep': (42, 19, 310, 256),
    'split': (30, 31, 333, 243),
    'split_tell': (62, 31, 269, 243),
}


def previous_pose_hurtboxes():
    dx=(FRAME_SIZE[0]-392)//2
    dy=(FRAME_SIZE[1]-336)//2
    return {name: {'bbox': {'x': x+dx, 'y': y+dy, 'w': w, 'h': h}}
            for name,(x,y,w,h) in dict(_PREVIOUS_POSE_BOXES, **{r:_PREVIOUS_POSE_BOXES['idle'] for r in ('rise','stand_idle','walk','lower')}).items()}


def render(out_dir: str | Path, **_opts):
    out_dir=Path(out_dir); transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
                        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                        animation_key_map={name:name for name,_,_ in ROWS},
                        hurtbox_parts=previous_pose_hurtboxes(),
                        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY,w,h),sits_on_ground=True,
                        parts=True,frame_transform_out=transform,tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)] + list(parts.values())
