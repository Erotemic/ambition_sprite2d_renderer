"""The five Power Creeps share one articulated body plan.

Combat poses use a 24-sample clock with explicit startup, strike and recovery
beats. The game content pack owns damage and movement; the paired RON
windows use the same frame boundaries. Wings and jaw are articulated.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...authoring.rig import rotate_point
from ...core.measure import body_metrics_for_box
from ...core.curves import bezier_segments
from ._rat_parts import limb_segment

INK = '#32233f'
SKIN = '#837098'
LIGHT = '#b19dc3'
SHADE = '#59476f'
BELLY = '#eed8ad'
CREST = '#943f68'
CREST_LIGHT = '#cf6996'
HORN = '#d8d0c9'
ELECTRIC = '#13b9ed'
CORE = '#d8fbff'
CRYSTAL_DARK = '#185c97'
CRYSTAL_MID = '#35a9d7'
CRYSTAL_LIGHT = '#93e6f5'
SCALE_DARK = '#675378'
KERATIN_SHADE = '#aa9699'
EYE = '#f6d24f'
ROWS = [('idle', 8, 110), ('walk', 8, 95), ('run', 8, 70),
        ('notice', 8, 80), ('attack_side', 24, 65),
        ('attack_dash', 24, 65), ('hit', 4, 90), ('death', 8, 110),
        ('turnaround', 5, 85)]
# Do not publish a generic `windup` row: the telegraph system would pin it
# over every melee startup, hiding the selected move's distinctive tell.
# The ranged brain has its own dedicated warning row on form V.
RANGED_ROWS = [('brain_windup', 12, 85), ('shoot', 8, 65)]

# (seconds per authored sample, active frame ranges), zero-based, end exclusive.
# Runtime phase selects floor(phase * 24). The matching game content windows
# are checked against this table by the combat authoring verification script.
STRIKES = {1: (.04, ((9, 13),)), 2: (.05, ((9, 13),)),
           3: (.07, ((8, 11), (14, 17))), 4: (.08, ((10, 14),)),
           5: (.10, ((10, 13), (15, 18)))}
RUSHES = {2: (.05, ((8, 14),)), 3: (.06, ((9, 15),)),
          4: (.07, ((9, 15),)), 5: (.08, ((9, 15),))}


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3.-2.*x)


def track(frame, keys):
    """Piecewise eased pose controls; explicit holds, not one generic bump."""
    if frame <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if frame <= b:
            return x+(y-x)*ease((frame-a)/(b-a))
    return keys[-1][1]


@dataclass(frozen=True)
class CombatPose:
    crouch: float = 0.
    rear: float = 0.
    lean: float = 0.
    reach: float = 0.
    lift: float = 0.
    gape: float = 0.
    wings: float = 0.
    charged: bool = False
    impact: int = 0
    far_reach: float = 0.
    far_lift: float = 0.
    # Upper-tier controls: feet tuck during a REAL native launch, not a
    # baked translation of the body's world position. Signed head movement
    # is relative to the shoulder, and brace widens the load-bearing stance.
    hind_tuck: float = 0.
    hind_reach: float = 0.
    head_up: float = 0.
    brace: float = 0.
    wing_beat: float = 0.
    mouth_energy: float = 0.


def combat_pose(level, anim, frame):
    """The selected move's own silhouette through its complete clock."""
    def k(*keys): return track(frame, keys)
    if anim == 'brain_windup':
        # The native warning row runs on a global clock, so every sample
        # must remain a readable charge (never briefly return to idle).
        u = .5+.5*math.sin(math.tau*frame/12.)
        return CombatPose(crouch=.12+.05*u, lean=-.22, rear=.08,
                          head_up=.29+.07*u, gape=.78+.16*u,
                          wings=.48, wing_beat=.04*u, brace=.22,
                          charged=True, mouth_energy=.68+.32*u)
    if anim == 'shoot':
        # A sharp forward exhale then a recoil and visibly deflated jaw.
        # The projectile is native; the expanding ring is muzzle-local FX.
        return CombatPose(crouch=k((0,.11),(1,.23),(3,.17),(7,0.)),
            lean=k((0,.52),(1,.60),(3,-.12),(7,0.)),
            head_up=k((0,-.13),(1,-.20),(3,.14),(7,0.)),
            gape=k((0,1.),(1,1.),(3,.62),(5,.18),(7,0.)),
            brace=k((0,.36),(3,.26),(7,0.)),
            wings=k((0,.68),(2,-.28),(7,0.)),
            wing_beat=k((0,-.24),(2,.12),(7,0.)),
            charged=frame<4, mouth_energy=k((0,1.),(1,.73),(3,.18),(5,0.),(7,0.)))
    if anim == 'attack_dash' and level >= 4:
        a,b = RUSHES[level][1][0]
        # Compression, wing flare, launch, airborne tuck, then a wide
        # landing/brake. These beats are matched by timed native impulses.
        # The rig remains body-relative during the jump.
        big = level == 5
        return CombatPose(
            crouch=k((0,0.),(a-4,.27),(a-1,.38),(a,0.),(a+2,-.07),
                     (b-2,.02),(b,.25),(b+3,.17),(23,0.)),
            lean=k((0,0.),(a-2,-.23),(a-1,-.24),(a,.66),(a+2,.75),
                   (b-2,.56),(b,.12),(b+3,-.08),(23,0.)),
            reach=k((0,0.),(a-1,-.34),(a,.92),(a+2,1.12 if big else .98),
                    (b-2,.72),(b,.40),(b+3,.10),(23,0.)),
            lift=k((0,0.),(a-1,0.),(a,.27),(a+2,.33),(b-2,.19),(b,0.),(23,0.)),
            hind_tuck=k((0,0.),(a-1,0.),(a,.15),(a+2,.43),(b-2,.32),(b,0.),(23,0.)),
            hind_reach=k((0,0.),(a-1,.14),(a,-.22),(a+2,.22),(b-2,.32),(b,0.),(23,0.)),
            gape=k((0,0.),(a-1,.25),(a,.72),(b-1,.46),(b+3,0.),(23,0.)),
            head_up=k((0,0.),(a-1,-.28),(a,.07),(a+2,-.18),(b,-.13),(23,0.)),
            brace=k((0,0.),(a-1,.18),(a+1,-.17),(b-2,-.14),(b,.38),(b+3,.22),(23,0.)),
            wings=k((0,0.),(a-4,-.80),(a-1,1.),(a,.72),(a+2,.92),(b-1,.30),
                    (b,-.32),(b+3,-.20),(23,0.)),
            wing_beat=k((0,0.),(a-1,.22),(a,-.33),(a+2,-.20),(b-2,.20),(b,-.08),(23,0.)),
            charged=a-4<=frame<b, impact=int(a<=frame<b))
    if anim == 'attack_dash' and level >= 2:
        a,b = RUSHES[level][1][0]
        # Lower the head and fold the wings before the actual body rush.
        c = k((0,0.),(a-3,.25),(a-1,.31),(a+1,.12),(b,.10),(23,0.))
        thrust = k((0,0.),(a-1,-.10),(a,.85),(a+2,1.),(b-1,.85),(b+3,0.),(23,0.))
        return CombatPose(crouch=c, lean=.30*thrust, reach=.52*thrust,
                          lift=.09*max(0.,thrust), gape=.42*max(0.,thrust),
                          wings=k((0,0.),(a-1,-.48),(a,.55),(a+2,.68),(b,-.16),(23,0.)),
                          charged=level>=3 and a-4<=frame<b, impact=int(a<=frame<b))
    if anim not in ('attack_side','attack_dash'): return CombatPose()
    if level == 1:
        # A small nervous pull-back, unmistakable open jaws, then a snap.
        return CombatPose(crouch=k((0,0.),(7,.24),(9,.04),(15,.12),(23,0.)),
            lean=k((0,0.),(7,-.24),(9,.43),(12,.37),(18,0.)),
            gape=k((0,0.),(7,1.),(8,1.),(9,.22),(10,.03),(16,0.)),
            impact=int(9<=frame<13))
    if level == 2:
        return CombatPose(crouch=k((0,0.),(6,.12),(9,.05),(13,.08),(23,0.)),
            lean=k((0,0.),(7,-.10),(9,.22),(12,.25),(20,0.)),
            reach=k((0,0.),(7,-.24),(8,-.20),(9,.92),(12,.86),(20,0.)),
            lift=k((0,0.),(7,.55),(8,.58),(9,.17),(12,.08),(17,0.)),
            impact=int(9<=frame<13))
    if level == 3:
        # Two independent swipes, alternating anatomical forelimbs.
        reach=k((0,0.),(6,-.30),(7,-.25),(8,1.08),(10,.95),(13,0.))
        lift=k((0,0.),(6,.62),(7,.66),(8,.18),(10,.12),(13,0.))
        far_reach=k((0,0.),(10,0.),(13,-.32),(14,1.12),(16,.98),(21,0.))
        far_lift=k((0,0.),(10,0.),(13,.66),(14,.20),(16,.10),(21,0.))
        return CombatPose(crouch=.08*max(0.,reach,far_reach),
            lean=.18*(reach+far_reach), reach=reach, lift=lift,
            far_reach=far_reach, far_lift=far_lift, charged=4<=frame<17,
            impact=1 if 8<=frame<11 else 2 if 14<=frame<17 else 0)
    # The heavy forms plant their hind feet, rear, hold, and actually bring
    # the forepaws DOWN at the active boundary (not up during the hit).
    if level == 4:
        return CombatPose(
            rear=k((0,0.),(4,-.08),(7,.39),(9,.48),(10,0.),(23,0.)),
            crouch=k((0,0.),(4,.17),(7,0.),(9,0.),(10,.30),(13,.26),(17,.19),(23,0.)),
            lean=k((0,0.),(4,-.11),(9,-.14),(10,.26),(13,.24),(23,0.)),
            reach=k((0,0.),(6,.03),(9,.25),(10,.60),(13,.56),(19,.12),(23,0.)),
            lift=k((0,0.),(7,.85),(9,.98),(10,0.),(23,0.)),
            gape=k((0,0.),(9,.84),(10,.46),(14,.10),(23,0.)),
            head_up=k((0,0.),(9,.34),(10,-.17),(14,-.11),(23,0.)),
            brace=k((0,0.),(9,.13),(10,.32),(14,.32),(23,0.)),
            wings=k((0,0.),(4,-.48),(9,1.),(10,.28),(14,-.48),(23,0.)),
            wing_beat=k((0,0.),(9,.16),(10,-.27),(14,-.08),(23,0.)),
            charged=4<=frame<14, impact=int(10<=frame<14))
    # V: a tremendous physical slam, then a second, visibly distinct
    # discharge. The second beat is electrical, not another hidden punch.
    return CombatPose(
        rear=k((0,0.),(4,-.08),(8,.42),(9,.48),(10,0.),(23,0.)),
        crouch=k((0,0.),(4,.17),(8,0.),(9,0.),(10,.28),(12,.24),(14,.05),
                 (15,.34),(18,.27),(20,.22),(23,0.)),
        lean=k((0,0.),(9,-.13),(10,.26),(12,.24),(14,-.15),(15,.28),(18,.18),(23,0.)),
        reach=k((0,0.),(9,.24),(10,.68),(12,.60),(14,.40),(15,.56),(18,.50),(23,0.)),
        lift=k((0,0.),(8,.84),(9,.94),(10,0.),(23,0.)),
        gape=k((0,0.),(9,.86),(10,.20),(12,.12),(14,.98),(15,.82),(18,.25),(23,0.)),
        head_up=k((0,0.),(9,.27),(10,-.16),(12,-.15),(14,.40),(15,-.25),(18,-.15),(23,0.)),
        brace=k((0,0.),(9,.13),(10,.32),(14,.34),(15,.45),(18,.45),(23,0.)),
        wings=k((0,0.),(4,-.50),(9,1.),(10,.10),(12,-.24),(14,.98),(15,.75),(18,-.35),(23,0.)),
        wing_beat=k((0,0.),(9,.14),(10,-.29),(12,-.13),(14,.18),(15,-.23),(18,-.10),(23,0.)),
        charged=4<=frame<18, impact=1 if 10<=frame<13 else 2 if 15<=frame<18 else 0)



@dataclass(frozen=True)
class Form:
    level: int
    half: float
    shoulder: float
    depth: float
    head: float
    fore: float
    hind: float
    spine: float
    tail: float
    horn: float
    height: float
    wing: float = 0.


FORMS = (
    # Grow the front half disproportionately: the last animal is a walking
    # siege engine, not a uniformly enlarged version of the first.
    Form(1, 18, 15, 12, 12, 4.5, 3.8, 6, 18, 7, 24),
    Form(2, 31, 31, 19, 19, 10, 6, 15, 32, 19, 48),
    Form(3, 48, 56, 30, 29, 22, 11, 30, 46, 39, 85, 24),
    Form(4, 77, 94, 49, 42, 43, 18, 55, 62, 76, 150, 106),
    Form(5, 108, 134, 65, 57, 58, 27, 77, 107, 102, 240, 203),
)


def smooth(c, points, fill, edge=INK, width=1.4):
    c.spline_polygon(points, fill, edge, width, steps=7)


def arc(c, points, width=2.):
    c.line(points, '#167bb0', width + 4.)
    c.line(points, ELECTRIC, width + 2.)
    c.line(points, CORE, width)


def vein(c, points, width=1., *, branch=True):
    """A branching electric fissure on the skin or membrane."""
    c.line(points, '#226d9a', width*3.0)
    c.line(points, ELECTRIC, width*1.8)
    c.line(points, CORE, width*.75)
    for j in range(1,len(points)-1,2) if branch else ():
        a,b=points[j-1],points[j+1]
        x,y=points[j]
        dx,dy=b[0]-a[0],b[1]-a[1]
        # Scale the branch by the two neighboring segments, so it remains
        # local to the underlying material even on the small variants.
        e=(x+.22*dx-.19*dy,y+.22*dy+.19*dx)
        t=(e[0]+.12*dx-.14*dy,e[1]+.12*dy+.14*dx)
        c.line([(x,y),e,t],ELECTRIC,width*.95)
        c.line([(x,y),e],CORE,width*.55)


def storm_path(points, phase=0., roughness=.10):
    """Refine a lightning channel without moving its authored anchors.

    Subdivision depends on segment length, so a broad corona does not look
    like a scaled copy of a tiny skin fissure. Repeated anchors are harmless.
    """
    if not points:
        return []
    out=[points[0]]
    for j,(a,b) in enumerate(zip(points,points[1:])):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        if length<1e-6:
            continue
        count=1 if length<3. else max(2,min(5,math.ceil(length/12.)))
        for k in range(1,count):
            t=k/count
            bend=roughness*math.sin(phase+j*2.37+k*4.13)*math.sin(math.pi*t)
            out.append((a[0]+dx*t-dy*bend,a[1]+dy*t+dx*bend))
        out.append(b)
    return out


def current_arc(c,points,width=1.,*,phase=0,branch=True):
    """A continuous electric channel with variable core and tapered forks.

    Retain the projected rig's material anchors, per-part ownership and
    animation phase. Membrane channels can suppress forks at their edges.
    """
    path=storm_path(points,phase)
    if len(path)<2:
        return
    c.line(path,'#205f92',max(.65,width*3.0))
    c.line(path,ELECTRIC,max(.6,width*1.8))
    for j,(a,b) in enumerate(zip(path,path[1:])):
        w=width*(.58+.34*math.sin(j*1.7+phase)**2)
        c.line([a,b],CORE,max(.45,w))
    if branch:
        for j in range(1,len(points)-1,2):
            a,b=points[j-1],points[j+1]
            x,y=points[j]
            dx,dy=b[0]-a[0],b[1]-a[1]
            if math.hypot(dx,dy)<1e-6:
                continue
            side=1 if math.sin(j*2.7+phase)>=0 else -1
            elbow=(x+.13*dx-side*.15*dy,y+.13*dy+side*.15*dx)
            tip=(elbow[0]+.13*dx-side*.12*dy,elbow[1]+.13*dy+side*.12*dx)
            fork=storm_path([(x,y),elbow,tip],phase+j,.15)
            c.line(fork,ELECTRIC,max(.5,width*.85))
            c.line(fork[:-1],CORE,max(.4,width*.42))


def curved(c, start, segments, fill, edge=INK, width=1.4):
    c.poly(bezier_segments(start, segments, samples=12), fill, edge, width)


@dataclass(frozen=True)
class ViewBasis:
    """Shared anatomical axes for attachment points, toes and paint depth.

    x is forward, z is toward the animal's camera-side flank, h is up.
    This is an oblique illustration of a 3D rig, not a new runtime mesh.
    """
    cos: float
    sin: float
    pitch: float = .23

    def depth(self, x, z):
        return self.sin*x + self.cos*z

    def project(self, x, z, h=0.):
        return (self.cos*x-self.sin*z, self.pitch*self.depth(x,z)-h)


VIEWS = {
    'side': ViewBasis(1., 0., .14),
    'quarter': ViewBasis(math.cos(math.radians(53)), math.sin(math.radians(53))),
    'front': ViewBasis(0., 1.),
}


def paw_size(f, fore):
    r = f.fore if fore else f.hind
    return r*((.96+.055*f.level) if fore else .97)


def convex_hull(points):
    points=sorted(set(points))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def half(ps):
        out=[]
        for q in ps:
            while len(out)>=2 and cross(out[-2],out[-1],q)<=0:out.pop()
            out.append(q)
        return out[:-1]
    return half(points)+half(reversed(points))

def paw(c, view, pr, fore, level):
    """One anatomically oriented paw. Toe roots span the animal's width;
    nails curve forward and down along the same axis in every view.
    The nearer toe hides the farther one in profile, instead of drawing
    three front-facing nails across the side of a foot.
    """
    v = VIEWS[view]
    # Coordinates below are relative to the wrist's projection on the ground.
    # Reserve one sole plane for the entire foot, including the claw tips.
    sole = pr*v.pitch*(1.31*v.sin+.83*v.cos)
    def P(x,z,h=0.):
        a,b=v.project(pr*x,pr*z,pr*h)
        return (a,b-sole)
    # Silhouette of a rounded metacarpal, projected from its back, sides,
    # knuckle ridge and underside. The seam between arm and paw is internal.
    angles=[math.tau*i/40 for i in range(40)]
    samples=[]
    for a in angles:
        for h,scale in ((.03,.86),(.18,1.02),(.39,.83),(.60,.40)):
            samples.append(P(.03+.94*scale*math.cos(a),.83*scale*math.sin(a),h))
    c.poly(convex_hull(samples),SKIN,INK,max(.8,pr*.032))
    smooth(c,[P(-.59,-.40,.34),P(-.33,-.40,.48),P(.02,-.31,.55),
              P(.40,-.15,.44),P(.18,.29,.40),P(-.29,.26,.37)],LIGHT,None)
    # Toe volume and curved keratin. The outer toes are slightly shorter.
    # Paint along actual camera depth; the material is identical on both sides.
    # At exact profile, the nearer digit occludes the other two almost
    # completely. Show the tip of the centre nail just ahead of it; drawing
    # three full nail silhouettes in that view creates a six-clawed rake.
    offsets=(-.53,0.,.53) if view!='side' else (0.,.53)
    for z in sorted(offsets,key=lambda z:v.depth(.64,z)):
        end=1.15-.22*abs(z)
        # A rounded toe extends from the paw's metacarpal. Use its visible
        # projected hull, then add a tapered nail rooted above the tip.
        samples=[]
        for a in angles:
            for h,scale in ((.035,.84),(.18,1.),(.36,.74),(.43,.40)):
                samples.append(P(.59+.51*scale*math.cos(a),z+.285*scale*math.sin(a),h))
        c.poly(convex_hull(samples),SKIN,INK,max(.7,pr*.024))
        if level>=3:
            smooth(c,[P(.23,z-.16,.29),P(.38,z-.17,.38),P(.55,z-.08,.43),
                      P(.65,z+.09,.35),P(.39,z+.12,.31)],LIGHT,None)
        # The outline is a curved patch on the digit's dorsal/distal surface.
        # Its two basal edges narrow to a tip in the forward direction.
        if view=='side':
            curved(c,P(.67,z,.36),[(P(.83,z,.44),P(1.07,z,.32),P(end+.16,z,.045)),
                   (P(1.00,z,.06),P(.82,z,.08),P(.72,z,.13)),
                   (P(.66,z,.19),P(.64,z,.29),P(.67,z,.36))],HORN,INK,max(.6,pr*.023))
            if level>=3:
                curved(c,P(.73,z,.16),[(P(.82,z,.17),P(1.06,z,.11),P(end+.16,z,.045)),
                    (P(1.00,z,.065),P(.84,z,.08),P(.72,z,.13)),
                    (P(.70,z,.14),P(.72,z,.15),P(.73,z,.16))],KERATIN_SHADE,None)
            c.line([P(.76,z,.36),P(.96,z,.28)],'#f5e9dc',max(.6,pr*.035))
        else:
            curved(c,P(.65,z-.22,.29),[(P(.61,z-.16,.45),P(.67,z+.16,.45),P(.74,z+.23,.31)),
                   (P(.99,z+.18,.26),P(1.10,z+.07,.09),P(end+.16,z,.045)),
                   (P(1.04,z-.13,.075),P(.81,z-.21,.14),P(.65,z-.22,.29))],HORN,INK,max(.6,pr*.023))
            if level>=3:
                curved(c,P(.72,z+.20,.26),[(P(.91,z+.15,.24),P(1.08,z+.06,.10),P(end+.16,z,.045)),
                    (P(1.04,z-.02,.07),P(.85,z+.02,.14),P(.72,z+.20,.26))],KERATIN_SHADE,None)
            c.spline_line([P(.70,z-.12,.35),P(.81,z-.10,.31),P(.98,z-.055,.20)],'#f5e9dc',max(.6,pr*.035),steps=8)
    if fore and level>=2:
        points=[P(-.32,-.46,.44),P(-.12,-.28,.56),P(-.22,-.07,.57),P(.15,.17,.52),P(.04,.36,.43)]
        if level>=3:
            if level>=4:
                current_arc(c,points,max(.55,pr*.020),phase=2)
            else:
                vein(c,points,max(.55,pr*.020))
        else:
            c.line(points,ELECTRIC,max(.8,pr*.043))


def bump(t, a, b, d):
    """Rise to a peak at b, then fall to zero at d."""
    return max(0., min(1., (t-a)/(b-a), (d-t)/(d-b)))


class PowerCreep:
    def __init__(self, f):
        self.f = f
        # The common unit is an art pixel, not a normalized cell. Smaller
        # creatures do not pay for the huge creature's animation canvas.
        self.FRAME_SIZE = ((160, 120), (240, 180), (352, 256), (640, 480), (880, 720))[f.level-1]
        self.CX = (self.FRAME_SIZE[0]-1)*.5
        self.GROUND = self.FRAME_SIZE[1] - (18, 23, 31, 44, 55)[f.level-1]
        self.TARGET_NAME = f'power_creep_{f.level}'
        self.rows = ROWS + (RANGED_ROWS if f.level==5 else [])
        # The infant has no dash attack; do not publish an unused duplicate.
        if f.level==1: self.rows = [row for row in self.rows if row[0]!='attack_dash']
        # Standalone playback uses the same sample clock as the move contract.
        self.rows = [(name, n, round(1000*STRIKES[f.level][0]) if name == 'attack_side'
                      else round(1000*RUSHES[f.level][0]) if name == 'attack_dash' else ms)
                     for name, n, ms in self.rows]
        self.tweens = [name for name, _, _ in self.rows if name != 'turnaround']
        # The core is the torso and load-bearing limbs. Exclude tail, horns,
        # crest, electric effects and extended jaws/claws from the body box.
        self.BODY_BOX = (round(self.CX-f.half), round(self.GROUND-f.shoulder-f.depth),
                         round(self.CX+f.half+1), round(self.GROUND+1))
        self.ACTOR_METADATA = {
            'actor': {'character_id': self.TARGET_NAME, 'display_name': f'Power Creep {("I", "II", "III", "IV", "V")[f.level-1]}'},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
                     'mass_class': ('Light','Medium','Heavy','Heavy','Heavy')[f.level-1],
                     'traits': ['enemy', 'beast', 'quadruped', 'no_hands', 'power_creep'],
                     'locomotion_hint': 'Walk'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'tags': ['enemy', 'beast', 'power_creep'],
            'authoring_description': 'A purple reptilian animal with a cream jaw, magenta dorsal plates and electric horns. It progresses from a timid tiny crawler to a towering armored storm dragon with massive forelimbs and articulated wings.',
            'animation_bindings': {key: {'animation': row, 'events': []} for key, row in (
                ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
                ('locomotion.turnaround','turnaround'), ('combat.hurt','hit'),
                ('combat.death','death'), ('attack.bite','attack_side'),
                ('attack.lunge','attack_dash')) if row in {name for name, _, _ in self.rows}},
        }
        if f.level==5:
            self.ACTOR_METADATA['animation_bindings']['action.ranged.primary'] = {'animation':'shoot','events':[]}

    def tail(self, c, at, angle, view):
        f = self.f
        L = f.tail * (.40 if view == 'front' else .73 if view == 'quarter' else 1.)
        with c.part('tail', at=at, degrees=angle, parent='torso', key=('tail',view)):
            k = (.43,.74,1.,1.75,2.65)[f.level-1]
            smooth(c, [(6*k,-8*k),(-L*.22,-3*k),(-L*.53,6*k),(-L*.81,8*k),(-L,2*k),
                       (-L*.82,12*k),(-L*.52,15*k),(-L*.22,10*k),(7*k,10*k)], SKIN)
            if f.level>=3:
                smooth(c,[(5*k,2*k),(-L*.22,3*k),(-L*.53,10*k),(-L*.83,9*k),
                          (-L*.55,13*k),(-L*.20,8*k),(5*k,8*k)],SHADE,None)
            # Keep the baby's tail tip proportionally tiny.
            k = (.49,.72,.90,1.12,1.63)[f.level-1]
            curved(c, (-L+4*k,8*k), [((-L-3*k,5*k),(-L-6*k,-1*k),(-L-3*k,-10*k)),
                    ((-L-13*k,-6*k),(-L-18*k,2*k),(-L-20*k,12*k)),
                    ((-L-15*k,10*k),(-L-11*k,14*k),(-L-10*k,18*k)),
                    ((-L-6*k,14*k),(-L+k,11*k),(-L+4*k,8*k))], CREST)
            c.spline_line([(-L*.90,9*k),(-L*.56,12*k),(-L*.25,4*k)], LIGHT, max(.65,1.3*k), steps=8)

    def torso(self, c, at, view):
        f = self.f
        H = f.half * (.67 if view == 'front' else .79 if view == 'quarter' else 1.)
        D = f.depth
        bulk = min(1.15, (f.level-1)/3)
        with c.part('torso', at=at, key=('torso',view)):
            smooth(c,[(-H,D*.12),(-H*.78,-D*(.53-.14*bulk)),(-H*.20,-D*.89),(H*.52,-D*(1.07+.13*bulk)),
                      (H+3,-D*.25),(H*.76,D*.74),(H*.10,D*.98),(-H*.70,D*.60)],SKIN)
            smooth(c,[(-H*.81,-D*.26),(-H*.44,-D*.63),(H*.30,-D*.79),(H*.60,-D*.52),
                      (H*.14,-D*.36),(-H*.38,-D*.14)], LIGHT, None)
            smooth(c,[(-H*.80,D*.17),(-H*.38,D*.33),(H*.22,D*.14),(H*.75,-D*.16),
                      (H*.68,D*.65),(H*.10,D*.84),(-H*.55,D*.53)],BELLY, None)
            for k in (-.35,-.02,.31,.56):
                c.spline_line([(H*k,D*.35),(H*(k+.07),D*.53),(H*(k+.12),D*.68)], '#bba18c', 1.15, steps=8)
            smooth(c,[(-H*.76,D*.34),(-H*.20,D*.59),(H*.40,D*.58),(H*.26,D*.77),(-H*.48,D*.68)], '#d4b995',None)
        # Swept, overlapping dorsal fins: curved leading edges, sharp tips.
        count = (4,5,6,7,9)[f.level-1]
        for j in range(count):
            u=j/(count-1)
            x = -H*.84+u*H*1.50
            y = -D*(.38+.50*u)
            h = f.spine*(.46+.63*math.sin(u*math.pi*.86))
            with c.part(f'crest_{j}',at=(at[0]+x,at[1]+y),parent='torso',key=('crest',j,view)):
                if view == 'front':
                    curved(c, (-h*.43,4), [((-h*.47,-h*.22),(-h*.20,-h*.83),(0,-h)),
                           ((h*.17,-h*.72),(h*.48,-h*.38),(h*.48,4)),
                           ((h*.19,7),(-h*.16,7),(-h*.43,4))], CREST)
                    c.spline_line([(-h*.26,0),(-h*.18,-h*.40),(0,-h*.83)],CREST_LIGHT,1.5,steps=8)
                else:
                    curved(c, (-h*.42,5), [((-h*.43,-h*.33),(-h*.68,-h*.74),(-h*1.12,-h*.98)),
                           ((-h*.25,-h*1.03),(h*.44,-h*.73),(h*.70,-h*.18)),
                           ((h*.79,1),(h*.63,5),(h*.49,7)),
                           ((h*.16,9),(-h*.18,8),(-h*.42,5))], CREST)
                    curved(c, (-h*.85,-h*.86), [((-h*.22,-h*.87),(h*.26,-h*.64),(h*.48,-h*.29)),
                           ((h*.15,-h*.42),(-h*.23,-h*.52),(-h*.43,-h*.40)),
                           ((-h*.53,-h*.60),(-h*.68,-h*.75),(-h*.85,-h*.86))], CREST_LIGHT,None)
                    if f.level>=3:
                        curved(c,(-h*.40,4),[((-h*.12,-h*.12),(h*.13,-h*.17),(h*.48,-h*.10)),
                            ((h*.64,-h*.05),(h*.60,3),(h*.48,6)),
                            ((h*.12,8),(-h*.18,7),(-h*.40,4))], '#713656',None)
                        c.spline_line([(-h*.85,-h*.85),(-h*.30,-h*.72),(h*.18,-h*.47),(h*.40,-h*.15)],
                                      '#e38bae',max(.65,h*.018),steps=9)

    def wing(self, c, root, view, sign, spread, flap):
        """Project the paired bat wings from the same articulated 3D landmarks.

        The humerus, wrist and three finger tips are all expressed in the
        torso frame. Membrane and spars share these joints, including during
        folding. Both sides use the same palette; paint order handles depth.
        """
        f = self.f
        if not f.wing:
            return
        v = VIEWS[view]
        span = f.wing
        # Dorsolateral mount: behind and above the foreleg socket.
        rx, rz, rh = -f.half*.14, sign*f.depth*.62, f.depth*.76
        ox, oy = v.project(rx, rz, rh)
        # A small side-view stagger exposes the far wing without a tint.
        if view == 'side':
            ox += -sign*span*.08
        # Wrist bends outward on opening. All trailing finger endpoints
        # follow the same folding motion, rather than sliding on the torso.
        sweep = .62+.38*spread
        def P(x,z,h):
            return v.project(span*x*(.87-.41*spread),
                             sign*span*z*sweep,
                             span*(h*(.67+.33*spread)+flap*z))
        mount=P(0,0,0)
        elbow=P(-.31,.35,.44)
        wrist=P(-.12,.71,1.06)
        outer=P(-1.16,1.55,.65)
        mid=P(-1.08,1.12,.10)
        inner=P(-.69,.60,-.12)
        base=P(-.18,.17,-.13)
        # A local pivot in the middle of the span keeps large wing rasters
        # inside PartScene's existing local paint canvas.
        points=[mount,elbow,wrist,outer,mid,inner,base]
        px=(min(x for x,y in points)+max(x for x,y in points))*.5
        py=(min(y for x,y in points)+max(y for x,y in points))*.5
        def Q(x,z,h):
            a,b=P(x,z,h); return a-px,b-py
        def mix(a,b,t):return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
        def off(p):return p[0]-px,p[1]-py
        m,e,w,o,d,k,b=map(off,points)
        # The wing has a curved leading edge and three scalloped trailing
        # membranes. Finger tips are not independent floating triangles.
        name=('near_' if sign==1 else 'far_')+'wing'
        size=(f.level,view,sign,round(spread,4),round(flap,4))
        with c.part(name, at=(root[0]+ox+px,root[1]+oy+py),parent='torso',key=('wing',size)):
            curved(c,m,[ (mix(m,e,.38),mix(m,e,.82),e),
                (Q(-.40,.42,.70),Q(-.34,.61,1.04),w),
                (Q(-.27,1.03,1.12),Q(-.80,1.40,.92),o),
                (mix(o,w,.49),mix(d,w,.43),d),
                (mix(d,w,.43),mix(k,w,.43),k),
                (mix(k,w,.28),mix(b,w,.22),b),
                (Q(-.05,.10,-.10),Q(.02,.02,-.06),m)], '#414777', INK, max(1.,span*.014))
            # Highlight each membrane panel within its own projected
            # edges. No view-specific far-side pigment and no highlights
            # crossing a concave trailing edge in an edge-on view.
            for u,tip,next_tip in ((0,o,d),(1,d,k),(2,k,b)):
                a0=mix(w,tip,.77)
                a1=mix(w,next_tip,.64)
                c0=mix(a0,a1,.46)
                curved(c,w,[(mix(w,a0,.35),mix(w,a0,.75),a0),
                    (mix(a0,w,.30),mix(c0,w,.22),a1),
                    (mix(a1,w,.62),mix(w,a1,.22),w)],
                    '#657bb0' if u==0 else '#6c669c' if u==1 else '#7971a9',None)
            # Three spars share the wrist. The supporting arm is magenta
            # chitin, not a separate dark-colored far-side wing.
            width=max(1.2,span*.043)
            for end in (o,d,k):
                joint=mix(w,end,.42)
                # A subtle bowed tendon, tapering toward the claw tip.
                joint=(joint[0],joint[1]-span*.025)
                c.spline_line([w,joint,end],INK,width*.57,steps=8)
                c.spline_line([w,joint,end],CREST,width*.33,steps=8)
                c.spline_line([w,mix(w,joint,.86)],CREST_LIGHT,width*.22,steps=8)
            if f.level>=4:
                # Short horn at the wing wrist; it is a physical joint, not
                # a circular dot pasted onto the membrane.
                curved(c,w,[(Q(-.22,.69,1.08),Q(-.35,.69,1.13),Q(-.48,.65,1.11)),
                    (Q(-.31,.73,1.04),Q(-.19,.77,1.01),Q(-.11,.75,.99)),
                    (Q(-.10,.73,1.02),Q(-.12,.71,1.05),w)],HORN,INK,max(.8,span*.009))
            c.spline_line([m,e,w],INK,width*1.55,steps=12)
            c.spline_line([m,e,w],CREST,width*1.15,steps=12)
            c.spline_line([m,e,w],CREST_LIGHT,width*.35,steps=12)
            c.oval(w,width*.46,width*.38,CREST,None)
            # Jagged light veins belong to the membrane (same joints).
            if f.level>=4:
                # Interpolate between the shared spars, so a charge line
                # remains on the membrane in every yaw and folded pose.
                path=[mix(w,o,.24),mix(mix(w,o,.42),mix(w,d,.42),.28),
                      mix(mix(w,o,.46),mix(w,d,.46),.61),
                      mix(mix(w,o,.64),mix(w,d,.64),.39),mix(w,d,.75)]
                current_arc(c,path,max(.65,span*.006),phase=2,branch=False)
                if f.level==5:
                    current_arc(c,[mix(w,k,.20),mix(mix(w,k,.38),mix(w,d,.38),.35),
                        mix(mix(w,k,.56),mix(w,d,.56),.55),mix(w,k,.70)],1.0,phase=3,branch=False)


    def heavy_forelimb(self,c,name,top,elbow,ankle,foot,view,charged,phase):
        """Sculpted upper arm, lower arm and attached shoulder carapace.

        Use the existing projected joints and preserve the four named tracks.
        End caps overlap without transverse ink seams; each muscle has a
        tapered contour along its own bone instead of a screen-space ball.
        """
        f=self.f; r=f.fore; pr=paw_size(f,True)
        def bone(a,b):
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=max(.5,math.hypot(dx,dy))
            L=max(4,4*round(length/4))
            return L,math.degrees(math.atan2(-dx,dy)),length/L
        L,angle,scale=bone(top,elbow)
        # Front-facing shoulder armor is mirrored outward on the paired arm;
        # this changes geometry, not the colors/material.
        mirror=-1 if view=='front' and name.startswith('far_') else 1
        with c.part(name+'_upper',at=top,degrees=angle,scale_y=scale,
                    parent=name+'_shoulder',key=('heavy_upper',L,mirror)):
            # The broad deltoid tapers into a flexed bicep and elbow. Keep
            # the lower edge open so the forearm covers the join.
            cap=min(r*.35,L*.45)
            end=L+min(r*.42,L*.26)
            left=bezier_segments((-r*.78,-cap),[((-r*1.02,-cap*.30),(-r*1.05,L*.22),(-r*.90,L*.40)),
                ((-r*.73,L*.64),(-r*.57,L*.80),(-r*.58,end))],samples=12)
            right=bezier_segments((r*.75,-cap),[((r*.99,-cap*.20),(r*.98,L*.17),(r*.89,L*.36)),
                ((r*.70,L*.55),(r*.78,L*.79),(r*.57,end))],samples=12)
            # Rounded shoulder apex joins both longitudinal edges.
            roof=bezier_segments(left[0], [((-r*.69,-r*.84),(r*.57,-r*.84),right[0])],samples=15)
            c.poly(roof+right[1:]+left[::-1],SKIN,None)
            c.line(roof,INK,max(1.,r*.033));c.line(left,INK,max(1.,r*.033));c.line(right,INK,max(1.,r*.033))
            curved(c,(-r*.69,-cap*.56),[((-r*.50,-r*.56),(r*.17,-r*.66),(r*.48,-r*.36)),
                ((r*.62,-r*.12),(r*.57,L*.12),(r*.36,L*.30)),
                ((r*.13,L*.20),(-r*.25,L*.19),(-r*.47,L*.12)),
                ((-r*.59,L*.02),(-r*.69,-cap*.27),(-r*.69,-cap*.56))],LIGHT,None)
            curved(c,(-r*.84,L*.28),[((-r*.60,L*.49),(-r*.25,L*.60),(r*.12,L*.44)),
                ((r*.40,L*.33),(r*.54,L*.20),(r*.63,L*.16)),
                ((r*.53,L*.53),(r*.25,L*.77),(-r*.14,L*.72)),
                ((-r*.47,L*.66),(-r*.70,L*.53),(-r*.84,L*.28))],SHADE,None)
            curved(c,(-r*.43,L*.66),[((-r*.11,L*.50),(r*.20,L*.55),(r*.45,L*.72)),
                ((r*.35,L*.89),(r*.05,L*.94),(-r*.24,L*.86)),
                ((-r*.35,L*.83),(-r*.42,L*.75),(-r*.43,L*.66))],LIGHT,None)
        # Armor is anchored on the shoulder socket, follows the upper arm's
        # articulation, and remains a separate native part.
        with c.part(name+'_shoulder',at=top,degrees=angle*.55,parent='torso',key=('heavy_carapace',view,mirror)):
            def A(x,y): return (mirror*r*x,r*y)
            # Swept scalloped pauldron with a hooked posterior tip. Its
            # opening hugs the upper arm rather than covering a floating disc.
            curved(c,A(-.92,-.26),[(A(-1.05,-.55),A(-.79,-.98),A(-.44,-1.03)),
                (A(-.42,-1.18),A(-.58,-1.28),A(-.69,-1.40)),
                (A(-.13,-1.34),A(.27,-1.02),A(.47,-.79)),
                (A(.64,-.72),A(.78,-.49),A(.90,-.29)),
                (A(.62,-.47),A(.33,-.33),A(.09,-.06)),
                (A(-.23,-.31),A(-.64,-.39),A(-.92,-.26))],HORN,INK,max(1.,r*.028))
            curved(c,A(-.92,-.26),[(A(-.58,-.39),A(-.19,-.31),A(.09,-.06)),
                (A(.37,-.39),A(.61,-.49),A(.90,-.29)),
                (A(.55,-.61),A(.15,-.51),A(-.06,-.37)),
                (A(-.38,-.55),A(-.68,-.48),A(-.92,-.26))],KERATIN_SHADE,None)
            curved(c,A(-.77,-.47),[(A(-.70,-.79),A(-.41,-.99),A(-.26,-1.03)),
                (A(-.15,-1.02),A(.10,-.86),A(.36,-.67)),
                (A(.04,-.75),A(-.30,-.77),A(-.77,-.47))],'#f9e8d6',None)
            if f.level==5:
                curved(c,A(.45,-.77),[(A(.64,-.93),A(.82,-1.05),A(1.02,-1.00)),
                    (A(.83,-.82),A(.80,-.61),A(.72,-.46)),
                    (A(.62,-.57),A(.55,-.69),A(.45,-.77))],HORN,INK,max(.8,r*.024))
            current_arc(c,[A(-.75,-.36),A(-.48,-.47),A(-.13,-.36),A(.09,-.12)],r*.018,phase=1,branch=False)
        L,angle,scale=bone(elbow,ankle)
        with c.part(name+'_lower',at=elbow,degrees=angle,scale_y=scale,parent=name+'_upper',key=('heavy_lower',L)):
            cap=min(r*.42,L*.34);end=L+min(r*.38,L*.27)
            left=bezier_segments((-r*.56,-cap),[((-r*.82,L*.04),(-r*.94,L*.23),(-r*.89,L*.43)),
                ((-r*.84,L*.69),(-r*.70,L*.93),(-r*.68,end))],samples=12)
            right=bezier_segments((r*.56,-cap),[((r*.77,L*.04),(r*.93,L*.24),(r*.89,L*.43)),
                ((r*.83,L*.71),(r*.68,L*.92),(r*.67,end))],samples=12)
            c.poly(left+right[::-1],SKIN,None)
            c.line(left,INK,max(1.,r*.032));c.line(right,INK,max(1.,r*.032))
            # Longitudinal volume follows the moving forearm instead of
            # horizontal stripes across a flat cylinder.
            curved(c,(-r*.40,-cap*.46),[((-r*.63,L*.07),(-r*.72,L*.28),(-r*.63,L*.47)),
                ((-r*.38,L*.43),(-r*.17,L*.34),(-r*.02,L*.18)),
                ((-r*.03,L*.02),(-r*.21,-cap*.24),(-r*.40,-cap*.46))],LIGHT,None)
            curved(c,(r*.56,L*.14),[((r*.72,L*.33),(r*.75,L*.57),(r*.57,L*.79)),
                ((r*.34,L*.76),(r*.21,L*.65),(r*.14,L*.49)),
                ((r*.40,L*.42),(r*.48,L*.29),(r*.56,L*.14))],SHADE,None)
            # Raised, swept wrist scutes. They are broad on V, modest on IV.
            for u in (.35,.67):
                y=L*u;k=min(L*.23,r*.26)
                curved(c,(-r*.72,y-k),[((-r*.25,y-k*1.42),(r*.28,y-k*1.04),(r*.72,y-k*.65)),
                    ((r*.48,y+k*.14),(r*.22,y+k*.65),(-r*.02,y+k)),
                    ((-r*.33,y+k*.36),(-r*.58,y-k*.04),(-r*.72,y-k))],SCALE_DARK,None)
                c.spline_line([(-r*.55,y-k*.95),(-r*.06,y-k*.84),(r*.45,y-k*.50)],LIGHT,max(.8,r*.030),steps=10)
            current_arc(c,[(-r*.47,L*.18),(-r*.22,L*.35),(-r*.30,L*.50),(.05*r,L*.60),(.36*r,L*.83)],r*.020,phase=0,branch=True)
        with c.part(name+'_paw',at=foot,parent=name+'_lower',key=('paw',True,view)):
            paw(c,view,pr,True,f.level)
        if charged:
            with c.part(name+'_charge',at=elbow,degrees=angle,scale_y=scale,parent=name+'_lower',key=('heavy_charge',L,phase%8)):
                current_arc(c,[(-r*.65,-r*.15),(-r*.22,L*.11),(r*.21,L*.32),(-r*.12,L*.54),(r*.67,L*.72)],r*.032,phase=phase%8)

    def limb(self,c,name,top,elbow,ankle,foot,fore,view,charged,phase=0):
        f=self.f
        if fore and f.level>=4:
            self.heavy_forelimb(c,name,top,elbow,ankle,foot,view,charged,phase)
            return
        r=f.fore if fore else f.hind
        pr=paw_size(f,fore)
        # Same proportions, pigments and markings on both sides. Depth is
        # expressed by projection and occlusion, not a far-side paint color.
        parent=name+'_shoulder' if fore else 'torso'
        limb_segment(c,name+'_upper',top,elbow,r*(.74 if fore else 1.06),r*(.65 if fore else .78),SKIN,LIGHT,INK,parent=parent)
        if not fore and f.level>=3:
            # A broad haunch follows the thigh, not a disconnected circle.
            # Same anatomical shading on both flanks.
            ang=math.degrees(math.atan2(-(elbow[0]-top[0]),elbow[1]-top[1]))
            with c.part(name+'_haunch',at=top,degrees=ang,parent='torso',key=('haunch',view)):
                smooth(c,[(-r*.79,r*.72),(-r*1.20,r*.04),(-r*.91,-r*.65),
                          (-r*.10,-r*.92),(r*.89,-r*.49),(r*1.07,r*.30),
                          (r*.64,r*.95),(r*.08,r*1.16)],SKIN,INK,max(.8,r*.042))
                smooth(c,[(-r*.83,-r*.05),(-r*.66,-r*.48),(-r*.14,-r*.68),
                          (r*.45,-r*.43),(r*.24,-r*.13),(-r*.33,r*.10)],LIGHT,None)
                smooth(c,[(-r*.73,r*.34),(-r*.18,r*.72),(r*.48,r*.70),
                          (r*.22,r*.93),(-r*.27,r*.89)],SHADE,None)
        if fore:
            with c.part(name+'_shoulder',at=top,parent='torso',key=('shoulder',view,name.startswith('far_') if view=='front' and f.level==5 else False)):
                smooth(c,[(-r*.84,r*.30),(-r*.94,-r*.30),(-r*.57,-r*.86),(r*.22,-r*.99),
                          (r*.82,-r*.54),(r*.94,r*.12),(r*.48,r*.78),(-r*.38,r*.67)],SKIN,INK,max(.9,r*.037))
                smooth(c,[(-r*.72,-r*.25),(-r*.40,-r*.73),(r*.18,-r*.80),(r*.52,-r*.47),
                          (r*.26,-r*.20),(-r*.22,-r*.08)],LIGHT,None)
                if f.level>=3:
                    curved(c,(-r*.72,-r*.02),[((-r*.59,r*.14),(-r*.36,r*.31),(-r*.09,r*.32)),
                        ((r*.19,r*.39),(r*.50,r*.20),(r*.64,r*.12)),
                        ((r*.46,r*.43),(r*.21,r*.53),(-r*.08,r*.46)),
                        ((-r*.42,r*.39),(-r*.64,r*.21),(-r*.72,-r*.02))],SCALE_DARK,None)
                    c.spline_line([(-r*.52,r*.02),(-r*.29,r*.13),(-r*.11,r*.14)],LIGHT,max(.6,r*.025),steps=9)
                if f.level>=2:
                    for x,y,sz in ((-.32,-.53,.12),(-.06,-.64,.10),(.19,-.45,.14)):
                        c.oval((x*r,y*r),sz*r,sz*r*.62,'#786186',None,angle=-20)
                if f.level>=4:
                    # Swept ivory shoulder carapace, rooted on the joint.
                    curved(c,(-r*.82,-r*.35), [((-r*.72,-r*.90),(-r*.20,-r*1.13),(r*.25,-r*.98)),
                        ((r*.49,-r*.86),(r*.67,-r*.61),(r*.81,-r*.44)),
                        ((r*.43,-r*.58),(r*.14,-r*.47),(-r*.12,-r*.21)),
                        ((-r*.37,-r*.36),(-r*.64,-r*.35),(-r*.82,-r*.35))],HORN,INK,max(.9,r*.027))
                    curved(c,(-r*.80,-r*.35),[((-r*.51,-r*.36),(-r*.28,-r*.30),(-r*.12,-r*.21)),
                        ((r*.13,-r*.43),(r*.45,-r*.60),(r*.81,-r*.44)),
                        ((r*.49,-r*.53),(r*.10,-r*.58),(-r*.15,-r*.40)),
                        ((-r*.43,-r*.42),(-r*.65,-r*.40),(-r*.80,-r*.35))],KERATIN_SHADE,None)
                    c.spline_line([(-r*.70,-r*.47),(-r*.34,-r*.82),(r*.17,-r*.87),(r*.54,-r*.65)],'#f8eadb',max(.8,r*.035),steps=10)
                    if f.level==5:
                        # Front-view spikes face outward on the two
                        # corresponding shoulders. The same posterior
                        # direction is visible in profile and quarter.
                        side=-1 if view=='front' and name.startswith('far_') else 1
                        def P(x,y): return (side*r*x,r*y)
                        curved(c,P(-.69,-.61),[(P(-.72,-.83),P(-.78,-.99),P(-.96,-1.13)),
                            (P(-.62,-1.10),P(-.28,-.91),P(-.18,-.76)),
                            (P(-.36,-.76),P(-.57,-.65),P(-.69,-.61))],HORN,INK,max(.8,r*.023))
                        c.spline_line([P(-.85,-1.05),P(-.55,-.95),P(-.32,-.80)],'#f8eadb',max(.6,r*.023),steps=8)

                if f.level>=3:
                    vein(c,[(-r*.68,-r*.24),(-r*.50,-r*.39),(-r*.35,-r*.33),(-r*.22,-r*.17),(r*.01,-r*.21)],.75 if f.level==3 else 1.1)
        # Shoulder/elbow/wrist are distinct projected anatomical landmarks.
        # Overlap joint interiors, taper at the wrist and keep the limb's
        # visible silhouette continuous. Paint the forearm and paw last.
        lower = min(.86, .78+.06*(f.level-3)) if fore and f.level>=3 else .69
        def armor(c,left,right,L):
            # Locally evaluated, tapered carpal scales. The broad highlights
            # describe the forearm's volume, and don't rely on a far-side tint.
            for u in (.31,.62):
                y=L*u
                k=min(r*.10,L*.09)
                if f.level>=4:
                    curved(c,(-r*.43,y-k),[((-r*.20,y-k*2.1),(r*.10,y-k*1.3),(r*.40,y-k)),
                        ((r*.30,y+k*.25),(r*.12,y+k*.85),(0,y+k*1.20)),
                        ((-r*.17,y+k),(-r*.35,y+k*.12),(-r*.43,y-k))],SCALE_DARK,None)
                    c.spline_line([(-r*.34,y-k*.95),(-r*.07,y-k*1.43),(r*.21,y-k*.75)],LIGHT,max(.6,r*.026),steps=8)
                else:
                    c.spline_line([(-r*.48,y-k),(-r*.18,y+k),(r*.19,y),(r*.50,y-k)],SHADE,max(.7,r*.035),steps=8)
                    c.spline_line([(-r*.42,y-2*k),(-r*.15,y),(r*.14,y-k)],LIGHT,max(.6,r*.025),steps=8)
            if f.level>=4:
                vein(c,[(-r*.34,L*.16),(-r*.12,L*.27),(-r*.19,L*.43),
                        (r*.12,L*.50),(r*.05,L*.66),(r*.36,L*.81)],1.1)
        limb_segment(c,name+'_lower',elbow,ankle,r*(.65 if fore else .78),r*lower,SKIN,LIGHT,INK,parent=name+'_upper',
                     markings=armor if fore and f.level>=3 else None,
                     mark_key=('scutes',f.level) if fore and f.level>=3 else None)
        with c.part(name+'_paw',at=foot,parent=name+'_lower',key=('paw',fore,view)):
            paw(c,view,pr,fore,f.level)
        if charged and fore:
            with c.part(name+'_charge',at=elbow,parent=name+'_lower',key=('charge',fore)):
                arc(c,[(-r*.68,-r*.40),(-r*.15,-r*.25),(r*.31,-r*.09),(-r*.07,r*.14),(r*.70,r*.43)],1.35)

    def head(self,c,at,view,gape,blink,alarm):
        f=self.f; h=f.head
        if f.level==5:
            self.dragon_head(c,at,view,gape,blink,alarm)
            return
        front=view=='front'; quarter=view=='quarter'
        # The quarter view has an independent broad face, not a profile with a second eye pasted on.
        face=front or quarter
        offset=h*.16 if quarter else 0.
        # The jaw opens around its rear hinge; the oral cavity is visible
        # between the moving mandible and the fixed upper teeth.
        gape=max(0.,min(1.,gape))
        drop=gape*h*.42
        with c.part('mouth',at=at,parent='skull',key=('mouth',view,round(gape,4))):
            if gape>.02:
                if face:
                    smooth(c,[(-h*.72+offset,h*.14),(offset,h*.20),(h*.75+offset,h*.14),
                              (h*.56+offset,h*.40+drop),(offset,h*.45+drop),(-h*.52+offset,h*.38+drop)],INK,None)
                else:
                    smooth(c,[(-h*.55,h*.12),(h*.99,h*.12),(h*.85,h*.32+drop),
                              (h*.30,h*.40+drop),(-h*.40,h*.30)],INK,None)
        with c.part('jaw',at=(at[0]-gape*h*.08*(not face),at[1]+h*.24+drop),degrees=(0 if face else gape*12),parent='skull',key=('jaw',view)):
            if face:
                smooth(c,[(-h*.86+offset,-h*.12),(-h*.70+offset,h*.38),(offset,h*.62),(h*.70+offset,h*.36),(h*.92+offset,-h*.12),(offset,-h*.18)],BELLY)
                if f.level>=3:
                    smooth(c,[(-h*.66+offset,h*.28),(-h*.28+offset,h*.46),(h*.25+offset,h*.48),
                              (h*.65+offset,h*.28),(h*.48+offset,h*.44),(offset,h*.56),(-h*.44+offset,h*.45)],'#c6a787',None)
                c.spline_line([(-h*.76+offset,-h*.06),(-h*.31+offset,h*.13),(offset,h*.18),(h*.47+offset,h*.12),(h*.81+offset,-h*.10)],INK,1.6,steps=8)
            else:
                smooth(c,[(-h*.66,-h*.19),(h*.29,-h*.13),(h*1.11,-h*.22),(h*.96,h*.31),(h*.42,h*.57),(-h*.45,h*.40)],BELLY)
                if f.level>=3:
                    smooth(c,[(-h*.49,h*.24),(-h*.05,h*.39),(h*.47,h*.43),(h*.90,h*.22),
                              (h*.65,h*.43),(h*.27,h*.52),(-h*.35,h*.38)],'#c6a787',None)
                c.spline_line([(-h*.42,-h*.02),(-h*.08,h*.13),(h*.44,h*.20),(h*.97,-h*.06)],INK,1.6,steps=8)
        # Ear fins tuck behind the cheeks; the head covers their roots.
        for j in (-1,1):
            ex=(j*h*.82+offset*.5 if face else -h*.67+j*h*.13)
            ey=-h*.40-(0 if j==1 else h*.12)
            with c.part(f'ear_{j}',at=(at[0]+ex,at[1]+ey),parent='skull',key=('ear',view,j)):
                sign=j if face else -1
                curved(c,(0,4), [((sign*h*.23,-h*.04),(sign*h*.48,-h*.27),(sign*h*.77,-h*.35)),
                        ((sign*h*.60,-h*.04),(sign*h*.57,h*.26),(sign*h*.27,h*.32)),
                        ((sign*h*.12,h*.24),(0,5),(0,4))],CREST)
                c.spline_line([(0,2),(sign*h*.29,-h*.06),(sign*h*.58,-h*.24)],CREST_LIGHT,1.2,steps=8)
        with c.part('skull',at=at,parent='torso',key=('skull',view)):
            if face:
                smooth(c,[(-h*.97,-h*.09),(-h*.79,-h*.66),(-h*.27,-h*.92),(h*.36,-h*.91),
                          (h*.87,-h*.59),(h*1.02,-h*.10),(h*.70+offset,h*.28),(offset,h*.34),(-h*.66,h*.28)],SKIN)
                smooth(c,[(-h*.70,-h*.55),(-h*.30,-h*.78),(h*.26,-h*.77),(h*.67,-h*.53),
                          (h*.34,-h*.39),(0,-h*.48),(-h*.38,-h*.38)],LIGHT,None)
                smooth(c,[(-h*.69+offset,h*.08),(-h*.21+offset,-h*.01),(h*.25+offset,-h*.01),(h*.73+offset,h*.08),(offset,h*.29)],SCALE_DARK,None)
                if f.level>=3:
                    smooth(c,[(-h*.33+offset,-h*.24),(offset,-h*.44),(h*.27+offset,-h*.21),
                              (h*.29+offset,-h*.02),(offset,h*.03),(-h*.30+offset,-h*.04)],LIGHT,None)
                    c.spline_line([(-h*.35+offset,-h*.09),(offset,-h*.16),(h*.34+offset,-h*.08)],SKIN,max(.7,h*.025),steps=9)
                for x in (-.18,.18): c.oval((offset+x*h,h*.075),h*.048,h*.030,INK,None,angle=18 if x>0 else -18)
            else:
                smooth(c,[(-h*.89,-h*.10),(-h*.76,-h*.70),(-h*.21,-h*.90),(h*.40,-h*.72),(h*.69,-h*.38),
                          (h*1.10,-h*.10),(h*1.04,h*.11),(h*.46,h*.29),(-h*.51,h*.23)],SKIN)
                smooth(c,[(-h*.60,-h*.52),(-h*.21,-h*.75),(h*.26,-h*.59),(h*.47,-h*.36),(h*.03,-h*.38)],LIGHT,None)
                smooth(c,[(h*.20,-h*.04),(h*.63,-h*.14),(h*1.02,-h*.04),(h*.76,h*.17),(h*.35,h*.19)],SCALE_DARK,None)
                if f.level>=3:
                    smooth(c,[(h*.42,-h*.35),(h*.64,-h*.30),(h*.93,-h*.14),(h*.77,-h*.06),(h*.52,-h*.12)],LIGHT,None)
                    c.spline_line([(-h*.60,-h*.10),(-h*.39,h*.08),(-h*.08,h*.14)],SHADE,max(.7,h*.030),steps=9)
                c.oval((h*.89,-h*.015),h*.068,h*.042,INK,None,angle=-17)
            # Fangs hang over the cream lower jaw, and remain attached to the skull.
            for x in ((-.58,.60) if face else (.19,.72)):
                xx=h*x+offset
                yy=h*(.24 if face else .16)
                curved(c,(xx-h*.095,yy),[((xx-h*.04,yy-h*.025),(xx+h*.055,yy-h*.02),(xx+h*.095,yy)),
                    ((xx+h*.075,yy+h*.065),(xx+h*.046,yy+h*.13),(xx+h*.028,yy+h*(.22 if f.level>=3 else .17))),
                    ((xx-h*.03,yy+h*.12),(xx-h*.07,yy+h*.045),(xx-h*.095,yy))], '#fff3d9', INK,.65)
            if f.level>=3:
                # Smaller cheek scales, deliberately not a different flank material.
                for j in ((-1,1) if face else (-1,)):
                    for u in range(3):
                        x=(j*(.67+.065*u) if face else -.62+.12*u)*h
                        y=(.03+.09*u)*h
                        c.oval((x,y),h*.055,h*.036,LIGHT,None,angle=j*25)
        self.horns(c,at,view)
        eyes=[(-.43,1),(.43,-1)] if front else ([(-.45,1),(.51,-1)] if quarter else [(.22,1)])
        for j,(x,slant) in enumerate(eyes):
            with c.part(f'eye_{j}',at=(at[0]+h*x,at[1]-h*.28),parent='skull',key=('eye',view,j,blink,alarm)):
                if blink:
                    c.line([(-h*.30,0),(h*.30,h*.04*slant)],INK,1.9)
                else:
                    # The baby is wide-eyed and anxious; its successors get
                    # steadily more confident and predatory.
                    w=h*(.87 if quarter and j==1 else 1.)
                    if f.level==1:
                        c.oval((0,h*.065),w*.32,h*.24,EYE,INK,1.)
                        c.oval((w*.06,h*.08),h*.085,h*.13,INK,None)
                        c.oval((w*.03,h*.015),h*.032,h*.045,'#fff7e5',None)
                        continue
                    if f.level>=3:
                        smooth(c,[(-w*.42,-h*.19*slant),(-w*.27,-h*.26),(w*.10,-h*.20),
                                  (w*.40,h*.07*slant),(w*.32,h*.16*slant),(w*.05,-h*.05),
                                  (-w*.35,-h*.08*slant)],SCALE_DARK,None)
                        c.spline_line([(-w*.33,-h*.20*slant),(-w*.10,-h*.20),(w*.15,-h*.10)],LIGHT,max(.65,h*.023),steps=8)
                    smooth(c,[(-w*.32,-h*.12*slant),(-w*.05,-h*.06),(w*.32,h*.10*slant),
                              (w*.22,h*(.30 if alarm else .25)),(-w*.06,h*(.32 if alarm else .27)),(-w*.27,h*.14)],EYE,INK,1.15)
                    c.oval((w*.065,h*.10),h*.064,h*.115,INK,None)
                    if f.level>=3:
                        c.oval((w*.038,h*.040),h*.025,h*.030,'#fff4c4',None)
                    c.spline_line([(-w*.34,-h*.17*slant),(-w*.04,-h*.08),(w*.34,h*.06*slant)],INK,1.5+.55*f.level,steps=8)

    def dragon_head(self,c,at,view,gape,blink,alarm):
        """A long, plated skull and a genuinely hinged mandible.

        The cross sections, teeth, eyes and horn sockets share the same
        anatomical coordinates. Only the face is projected; the simulation
        and existing animation clock are unchanged.
        """
        h=self.f.head; v=VIEWS[view]
        gape=max(0.,min(1.,gape))
        def P(p):
            x,z,y=p
            return v.project(h*x,h*z,h*y)
        def depth(p):
            x,z,y=p
            return v.depth(x,z)+v.pitch*y
        def poly(points,fill,edge=None,w=1.):
            c.poly([P(p) for p in points],fill,edge,w)
        def line(points,fill,w=1.):
            c.line([P(p) for p in points],fill,w)
        def jaw(p):
            x,z,y=p
            a=math.radians(31*gape)
            dx,dy=x+.62,y+.17
            return (-.62+math.cos(a)*dx+math.sin(a)*dy,z,
                    -.17-math.sin(a)*dx+math.cos(a)*dy)
        def tooth(x,z,y,length,upper=True):
            # Teeth have a width in both horizontal axes, so a turn never
            # reduces a front fang to a floating one-pixel line.
            d=-1 if upper else 1
            pts=[(x-.065,z,y),(x,z-.056,y),(x+.067,z,y),(x,z+.056,y),
                 (x+.025,z*.96,y+d*length)]
            if not upper:
                pts=[jaw(p) for p in pts]
            q=convex_hull([P(p) for p in pts])
            c.poly(q,'#fff1d6',INK,max(.55,h*.010))
        # A loft of cross-sections in local x,z,height. Twelve-sided rings
        # give a deliberately sculpted cel-shaded form, not an inflated oval.
        def rings(sections):
            # section: x, half-width, high point, low point
            return [[(x,w*math.sin(a),(hi+lo)*.5+(hi-lo)*.5*math.cos(a))
                     for a in (math.tau*k/12 for k in range(12))]
                    for x,w,hi,lo in sections]
        def shell(rs,colors):
            # Closed convex loft. Sort by view depth; identical angular
            # bands on both sides share one material palette.
            faces=[]
            for k,(r,s) in enumerate(zip(rs,rs[1:])):
                for j in range(len(r)):
                    l=(j+1)%len(r)
                    pts=[r[j],r[l],s[l],s[j]]
                    # Use local normal orientation bands, not a near/far tint.
                    col=colors[0] if min(j,len(r)-1-j)<2 else colors[2] if min(j,len(r)-1-j)>=5 else colors[1]
                    faces.append((sum(depth(p) for p in pts)/4,pts,col))
            for r,col in ((rs[0],colors[1]),(rs[-1],colors[1])):
                faces.append((sum(depth(p) for p in r)/len(r),r,col))
            # The silhouette is the projected hull of the entire loft;
            # internal polygon boundaries are not black mesh wireframes.
            outline=convex_hull([P(p) for r in rs for p in r])
            c.poly(outline,colors[1],None)
            for _,pts,col in sorted(faces,key=lambda item:item[0]):
                poly(pts,col)
            c.line(outline+[outline[0]],INK,max(1.,h*.026))
        upper=rings([(-.92,.40,.48,-.23),(-.70,.67,.72,-.26),(-.60,.79,.83,-.27),
                     (-.28,.99,.96,-.26),(.18,.88,.75,-.25),
                     (.65,.61,.43,-.22),(.97,.50,.34,-.21),
                     (1.14,.43,.27,-.19),(1.22,.25,.12,-.18)])
        lower=rings([(-.78,.48,-.19,-.42),(-.34,.77,-.20,-.68),
                     (.22,.73,-.20,-.66),(.78,.55,-.20,-.54),
                     (1.14,.40,-.18,-.35),(1.20,.27,-.18,-.25)])
        # Throat and oral cavity are attached to the fixed upper palate
        # and the rotating jaw. The tongue is visible only during a gape.
        if gape>.015:
            with c.part('mouth',at=at,parent='skull',key=('dragon_mouth',view,round(gape,4))):
                for sign in (-1,1):
                    lip=[(-.63,sign*0.58,-.19),(-.14,sign*0.82,-.21),
                         (.56,sign*0.54,-.20),(1.16,sign*0.30,-.17)]
                    poly(lip+[jaw(p) for p in lip[::-1]],'#38203c')
                # The front of the oral cavity is an arch joining the two
                # lip strips. Without this surface the head-on view exposes
                # a hole and the cream jaw reads as a solid mask.
                lip=[(.73,-.49,-.20),(1.13,-.36,-.19),(1.20,0,-.16),
                     (1.13,.36,-.19),(.73,.49,-.20)]
                poly(lip+[jaw(p) for p in lip[::-1]],'#38203c')
        # Rear cheek spines are a three-dimensional pair, not screen-space ears.
        for sign in (-1,1):
            with c.part(f'ear_{sign}',at=at,parent='skull',key=('dragon_fin',view,sign)):
                fin=[(-.49,sign*0.76,.34),(-.98,sign*1.01,.65),(-1.26,sign*1.20,.79),
                     (-.94,sign*1.05,.19),(-1.14,sign*1.16,-.02),(-.65,sign*0.74,-.13)]
                poly(fin,CREST,INK,h*.024)
                poly([fin[0],fin[2],fin[3]],CREST_LIGHT)
                line([fin[0],fin[3],fin[5]],'#713656',h*.025)
        # Draw the movable lower jaw and its lower row of teeth together.
        with c.part('jaw',at=at,parent='skull',key=('dragon_jaw',view,round(gape,4))):
            shell([[jaw(p) for p in r] for r in lower],('#f7e6c7',BELLY,'#c6a787'))
            if gape>.13:
                # At a head-on angle the opened mandible exposes the top
                # of its oral cavity, not a solid cream-colored chin.
                # The inner rim and tongue move with the same hinge.
                rim=[(-.57,-.27,-.19),(-.22,-.53,-.18),(.40,-.48,-.18),
                     (.94,-.30,-.17),(1.10,0,-.16),(.94,.30,-.17),
                     (.40,.48,-.18),(-.22,.53,-.18),(-.57,.27,-.19)]
                poly([jaw(p) for p in rim],'#563148')
                tongue=[(-.27,-.18,-.16),(.22,-.25,-.16),(.70,-.19,-.15),
                        (.86,0,-.15),(.70,.19,-.15),(.22,.25,-.16),(-.27,.18,-.16)]
                poly([jaw(p) for p in tongue],'#b46a80')
                line([jaw(p) for p in ((-.12,0,-.155),(.33,0,-.15),(.65,0,-.145))],'#8b4662',max(.65,h*.015))
                for sign in (-1,1):
                    if v.cos*sign+v.sin*.34<-.08: continue
                    for x,z,t in ((.22,.54,.105),(.48,.46,.12),(.77,.35,.15),(1.00,.27,.10)):
                        tooth(x,sign*z*1.21,-.19,t,upper=False)
                if view!='side':
                    for z in (-.22,.22): tooth(1.12,z,-.17,.14,upper=False)
        with c.part('skull',at=at,parent='torso',key=('dragon_skull',view)):
            shell(upper,(LIGHT,SKIN,SCALE_DARK))
            # The nose ridge and sharp cheek armor belong to the same head.
            poly([(-.37,0,.95),(.20,-.32,.66),(.95,-.22,.28),(1.19,0,.18),(.95,.22,.28),(.20,.32,.66)],'#9c88b0')
            poly([(-.37,0,.95),(.20,0,.71),(.95,0,.31),(.54,.16,.45),(.04,.22,.70)],LIGHT)
            for sign in (-1,1):
                if v.cos*sign+v.sin*.65<-.05: continue
                # Layered cheek plate and the darker, narrow muzzle band.
                poly([(-.65,sign*0.80,.12),(-.29,sign*0.97,.28),(.08,sign*0.88,.18),
                      (.38,sign*0.71,-.05),(-.10,sign*0.82,-.20),(-.51,sign*0.70,-.18)],SHADE)
                poly([(-.62,sign*0.83,.12),(-.25,sign*0.98,.26),(.08,sign*0.88,.18),(-.25,sign*0.91,.04)],'#a692b9')
                poly([(.60,sign*0.57,.12),(1.09,sign*0.44,.14),(1.19,sign*0.28,.02),(1.05,sign*0.40,-.10),(.60,sign*0.57,-.09)],SCALE_DARK)
                # Nostril as a tapered inset, not a round smiley-face dot.
                poly([(.91,sign*0.45,.18),(1.08,sign*0.36,.15),(1.04,sign*0.42,.07),(.93,sign*0.47,.09)],INK)
                # Upper fangs taper toward the mandible; more than two
                # teeth become visible during the roar without changing jaw pose.
                for x,z,t in ((.12,.64,.12),(.37,.54,.16),(.64,.43,.11),(.91,.34,.20),(1.10,.27,.09)):
                    if gape<.12 and x not in (.37,.91): continue
                    tooth(x,sign*z*1.21,-.19,t)
                # Two small scales in the recessed cheek, not a new flank color.
                for x,z,y in ((-.47,.67,-.02),(-.25,.71,-.06)):
                    poly([(x-.05,sign*z*1.21,y),(x+.03,sign*(z*1.21+.015),y+.04),(x+.09,sign*z*1.21,y),(x+.02,sign*z*1.21,y-.04)],LIGHT)
            if view!='side':
                for z in (-.19,.19):
                    poly([(1.17,z-.045,.06),(1.22,z+.043,.04),
                          (1.22,z+.037,-.035),(1.17,z-.04,-.015)],INK)
                if gape>.10:
                    for z in (-.27,0,.27): tooth(1.16,z,-.17,.14 if z else .10)
        self.horns(c,at,view)
        # The brows are on forward-facing planes of the skull. Both eyes
        # share geometry; a side view hides the opposite eye by projection.
        for sign in (-1,1):
            if v.cos*sign+v.sin*1.10<.05: continue
            if abs(v.cos*.58+sign*v.sin*.66)<.20: continue
            with c.part(f'eye_{0 if sign==1 else 1}',at=at,parent='skull',key=('dragon_eye',view,sign,blink,alarm)):
                def E(u,y):
                    return (-.25+.58*u,sign*(.97-.66*u),y)
                if blink:
                    line([E(.03,.43),E(.55,.34),E(.97,.27)],INK,h*.045)
                    continue
                socket=[E(-.09,.60),E(.26,.71),E(.74,.55),E(1.08,.38),E(.85,.11),E(.28,.14),E(-.05,.30)]
                poly(socket,SHADE)
                eye=[E(.00,.55),E(.42,.51),E(.98,.36),E(.83,.19),E(.35,.16),E(.10,.27)]
                if alarm:
                    eye[0]=E(.03,.60); eye[1]=E(.41,.58)
                poly(eye,EYE,INK,h*.019)
                poly([E(.48,.50),E(.61,.47),E(.55,.19),E(.45,.28)],INK)
                poly([E(.49,.47),E(.53,.464),E(.51,.41),E(.47,.415)],'#fff4c4')
                # Overhanging angular bone makes the glare readable at scale.
                poly([E(-.12,.65),E(.27,.73),E(.70,.58),E(1.14,.36),E(.92,.35),E(.37,.54),E(.00,.58)],SKIN,INK,h*.021)
                line([E(-.06,.64),E(.27,.69),E(.69,.56),E(1.03,.39)],LIGHT,h*.027)

    def horns(self,c,at,view):
        f=self.f; h=f.head
        front=view=='front'; quarter=view=='quarter'; face=front or quarter
        offset=h*.16 if quarter else 0.
        # Solid, broad lightning silhouettes with a blue edge and luminous inner face.
        for j in (-1,1):
            if f.level==5:
                # Same paired sockets in all three views. Near-side horn
                # covers the brow; the opposite root can recede behind it.
                hx,hy=VIEWS[view].project(-h*.36,j*h*.50,h*.83)
            else:
                hx=(j*h*.43+offset*.3 if face else -h*.29+j*h*.39)
                hy=-h*.76-(0 if j==1 else h*.07)
            H=f.horn*(.84 if j==-1 and not front else 1.)
            sign=(-j if f.level==5 else j) if front else -1 if j==-1 or not quarter else 1
            with c.part(f'horn_{j}',at=(at[0]+hx,at[1]+hy),parent='skull',key=('horn',view,j)):
                def P(x,y): return sign*x*H,y*H
                pts=[P(-.15,.13),P(-.04,-.37),P(.20,-.30),P(-.01,-.72),P(.80,-1.06),
                     P(.40,-.62),P(.64,-.54),P(.25,-.06),P(.13,.13)]
                if f.level>=4:
                    # A swept crystalline horn with a continuous root and a
                    # fork, rather than a flat lightning-bolt pictogram.
                    # All facets use the same local material on each side.
                    w=max(.8,H*.016)
                    curved(c,P(-.20,.13),[
                        (P(-.23,-.08),P(-.22,-.27),P(-.12,-.43)),
                        (P(-.01,-.63),P(.36,-.83),P(.79,-1.06)),
                        (P(.53,-.80),P(.31,-.61),P(.25,-.43)),
                        (P(.39,-.48),P(.61,-.53),P(.72,-.72)),
                        (P(.65,-.43),P(.46,-.24),P(.28,-.18)),
                        (P(.25,-.06),P(.20,.08),P(.13,.13)),
                        (P(.02,.17),P(-.09,.16),P(-.20,.13))],CRYSTAL_DARK,'#21456a',w)
                    curved(c,P(-.13,.07),[
                        (P(-.13,-.29),P(.02,-.55),P(.23,-.70)),
                        (P(.44,-.86),P(.63,-.98),P(.79,-1.06)),
                        (P(.50,-.76),P(.24,-.44),P(.12,-.21)),
                        (P(.08,-.03),P(.08,.04),P(.07,.09)),
                        (P(-.01,.12),P(-.08,.12),P(-.13,.07))],CRYSTAL_MID,None)
                    c.poly([P(-.06,.05),P(.03,-.34),P(.23,-.63),P(.79,-1.06),
                            P(.32,-.55),P(.14,-.19),P(.07,.09)],CRYSTAL_LIGHT,None)
                    c.poly([P(.19,-.26),P(.37,-.45),P(.72,-.72),P(.49,-.34),P(.28,-.18)],CRYSTAL_MID,None)
                    c.spline_line([P(-.03,-.06),P(.08,-.41),P(.31,-.69),P(.65,-.95)],CORE,max(.8,H*.025),steps=12)
                    c.spline_line([P(.25,-.25),P(.43,-.42),P(.62,-.58)],ELECTRIC,max(.65,H*.016),steps=8)
                    # The dark annular base merges into the forehead.
                    curved(c,P(-.20,.09),[(P(-.08,.13),P(.02,.13),P(.14,.10)),
                        (P(.17,.14),P(.15,.19),P(.10,.20)),
                        (P(-.01,.24),P(-.13,.21),P(-.20,.16)),
                        (P(-.22,.14),P(-.22,.10),P(-.20,.09))],SCALE_DARK,None)
                else:
                    c.poly(pts,'#159fdb','#087fb5',1.0 if f.level<3 else 1.5)
                    c.poly([P(-.07,.04),P(.03,-.27),P(.27,-.22),P(.09,-.68),P(.65,-.95),
                            P(.32,-.56),P(.50,-.49),P(.16,-.01)],CORE,None)
        if view=='side':
            # The second horn grows from the opposite side of the cranium.
            # It cannot cover the visible brow or the near horn's root.
            back=[op for op in c.ops if op.name=='horn_-1']
            if back:
                c.ops=[op for op in c.ops if not any(op is x for x in back)]
                idx=next(i for i,op in enumerate(c.ops) if op.name=='skull')
                c.ops[idx:idx]=back

    def scene(self,anim,i,n,view='side'):
        f=self.f; c=PartScene(self,subpixel=True)
        if f.level>=4:
            # The extended wing stroke needs a larger local raster, not a
            # clipped membrane or an artificial reduction in wingspan.
            c.local_size=(640, 560)
            c.center=(320, 280)
        t=i/max(1,n-1); a=math.tau*i/max(1,n)
        walk=anim in ('walk','run'); strike=anim in ('attack_side','attack_dash'); dash=anim=='attack_dash'
        pose=combat_pose(f.level,anim,(i/n*24 if strike else i))
        charge=pose.charged
        impact=pose.impact
        dead=min(1,t*1.6) if anim=='death' else 0.
        hurt=math.sin(math.pi*t) if anim=='hit' else 0.
        notice=math.sin(math.pi*t) if anim=='notice' else 0.
        # Rear on the planted haunches rather than stretching both hind
        # legs with a rigid upward translation of the entire torso.
        rear=max(0.,pose.rear) if f.level>=4 else 0.
        root=(self.CX-f.head*.22*hurt+pose.lean*f.half*.30,
              self.GROUND-f.shoulder + (1.1*math.sin(a) if anim=='idle' else 0.)
              - (2.2*abs(math.sin(2*a)) if walk else 0.)
              + f.shoulder*(pose.crouch-pose.rear+.48*rear+.08*hurt)+dead*(f.shoulder-f.depth-3)*.85)
        H=f.half*(.67 if view=='front' else .79 if view=='quarter' else 1.)
        front=view=='front'; q=view=='quarter'
        basis=VIEWS[view]
        tilt=-math.degrees(math.atan2(f.shoulder*rear*.48,max(1.,H*.70)))*(0. if front else .72 if q else 1.)
        def tilted(point):
            if not tilt: return point
            x,y=rotate_point((point[0]-root[0],point[1]-root[1]),tilt)
            return (root[0]+x,root[1]+y)
        def tilt_ops(start):
            if not tilt: return
            # Move each existing local raster with the same rigid torso
            # transform; preserve parent identity and its local pivot.
            for j in range(start,len(c.ops)):
                op=c.ops[j]
                x,y=tilted((op.at[0]/c.s,op.at[1]/c.s))
                c.ops[j]=replace(op,at=(round(x*c.s),round(y*c.s)),degrees=op.degrees+tilt)
        # Build the four legs from paired anatomical landmarks. Front view
        # has two symmetrical shoulders, not one "far" arm. In profile and
        # quarter, the depth of the *same* limb determines its draw order.
        # x is forward, z is lateral and h is height relative to the root.
        specs=[]
        def stance_width(fore):
            return (f.half*.38+f.fore*.45) if fore else f.half*.28
        # The closest planted forefoot defines the illustrated ground line.
        # Others recede on that same ground plane, rather than being assigned
        # arbitrary pixel offsets based on a near/far boolean.
        floor_depth=max(basis.depth(f.half*.63+f.fore*.24,sign*(stance_width(True)+f.fore*.12))
                        for sign in (-1,1))
        def ground_point(x,z,lift):
            px,py=basis.project(x,z,lift)
            return (self.CX+px,self.GROUND+py-basis.pitch*floor_depth)
        def root_point(x,z,h):
            px,py=basis.project(x,z,h)
            return tilted((root[0]+px,root[1]+py))
        for sign in (-1,1):
            for fore in (False,True):
                r=f.fore if fore else f.hind
                pr=paw_size(f,fore)
                sx=f.half*(.48 if fore else -.70)
                sz=sign*stance_width(fore)
                sh=r*.15 if fore else (-f.depth*.12 if f.level>=3 else -f.depth*.22)
                # The shoulders belong inside the torso. Feet are somewhat
                # wider and more forward; elbows fold back under the body.
                fx=f.half*(.63 if fore else -.73)+(r*.24 if fore else -r*.10)
                # Slight stagger of the support pair exposes the second paw
                # in profile without a material change. Both front legs
                # remain symmetrical laterally.
                if view!='front':fx-=sign*r*.13
                fz=sz+sign*r*(.12+pose.brace*.50)
                lift=0.
                near=sign==1
                if walk:
                    fx,lift,_=sample_step(i/n+(.5 if near else 0)+(.5 if fore else 0),fx,
                        f.half*(.30 if anim=='walk' else .43),f.shoulder*(.17 if anim=='walk' else .29),stance=.61)
                if strike and fore and f.level>1:
                    bilateral=dash or f.level>=4
                    reach=pose.reach if near or bilateral else pose.far_reach
                    raised=pose.lift if near or bilateral else pose.far_lift
                    fx+=reach*(f.half*.42+f.fore*.30)
                    lift+=raised*f.shoulder
                if dash and not fore and f.level>=4:
                    fx+=pose.hind_reach*f.half*.44
                    lift+=pose.hind_tuck*f.shoulder
                if anim=='notice' and fore:
                    lift+=notice*f.shoulder*.04
                if dead: fx+=(-13 if not fore else 13)*dead
                if front:
                    sh+=rear*f.shoulder*(.25 if fore else -.48)
                top=root_point(sx,sz,sh)
                foot=ground_point(fx,fz,lift)
                # The wrist enters the paw above its metacarpal, not at its
                # forward claw tips or under its sole.
                sole=pr*basis.pitch*(1.31*basis.sin+.83*basis.cos)
                dx,dy=basis.project(-pr*.10,0.,pr*.49)
                ankle=(foot[0]+dx,foot[1]+dy-sole)
                # Bend in anatomical forward/lateral coordinates, not by
                # guessing which half of the canvas a limb occupies.
                bx,bdy=basis.project((-r*.32 if fore else r*.51),sign*r*.09)
                elbow=((top[0]+ankle[0])*.5+bx,(top[1]+ankle[1])*.5+bdy)
                name=('near_' if near else 'far_')+('fore' if fore else 'hind')
                specs.append((basis.depth(sx,sz),name,top,elbow,ankle,foot,fore,near))
        self.tail(c,tilted((root[0]+(H*.20 if front else -H*.82),root[1]+f.depth*.20)),
                  tilt-(5-.6*f.level)*math.sin(a)-dead*10,view)
        # Depth buckets are stable across gait samples. In front, both hind
        # legs recede behind the torso, both forelegs are in front. In other
        # views the far flank recedes behind it. Distal forelimbs that lift
        # in front of the muzzle receive their own foreground paint group.
        behind=[]; ahead=[]
        for spec in sorted(specs):
            _,name,top,elbow,ankle,foot,fore,near=spec
            (behind if (not fore if front else not near) else ahead).append(spec)
        def paint(spec):
            _,name,top,elbow,ankle,foot,fore,near=spec
            self.limb(c,name,top,elbow,ankle,foot,fore,view,charge,i)
        # Wings spread on windup and settle on recovery. They are visual
        # appendages, not extra collision bodies or a claim of flight AI.
        spread=max(.10,min(1.,.66+pose.wings*.56-.56*dead+.06*math.sin(a)))
        flap=(.075*math.sin(a) if walk else .035*math.sin(a))+pose.wings*.12+pose.wing_beat-.15*dead
        start=len(c.ops)
        self.wing(c,root,view,-1,spread,flap)
        tilt_ops(start)
        if front:
            self.wing(c,root,view,1,spread,flap)
        for spec in behind:paint(spec)
        start=len(c.ops)
        self.torso(c,root,view)
        if not front:
            self.wing(c,root,view,1,spread,flap)
        tilt_ops(start)
        hx=root[0]+(0 if front else H*.65 if q else H*.90)+(0 if front else pose.lean*f.head*.9)
        hy=root[1]-pose.head_up*f.head-f.depth*.48+f.fore*.35*(f.level-1)/3-pose.rear*f.head*.25-notice*f.head*.20+pose.crouch*f.head*.14+dead*f.head*.33-(f.depth*.72*(1-.70*dead) if f.level==5 else 0.)
        hx,hy=tilted((hx,hy))
        if front:
            hy-=rear*f.shoulder*.25
        if f.level==5:
            # The mature dragon lifts its head on a distinct neck, instead
            # of scaling the infant's face on top of a pair of paws.
            nx=hx-(0 if front else f.head*.40)
            ny=hy+f.head*.54
            with c.part('neck',at=(nx,ny),parent='torso',key=('neck',view)):
                h=f.head
                smooth(c,[(-h*.61,-h*.48),(-h*.69,h*.13),(-h*.64,h*.71),
                          (-h*.27,h*.98),(h*.33,h*.89),(h*.64,h*.35),
                          (h*.60,-h*.39),(h*.12,-h*.62)],SKIN,INK,2.0)
                dx=0 if front else h*.25
                smooth(c,[(dx-h*.30,-h*.33),(dx-h*.43,h*.16),
                          (dx-h*.40,h*.68),(dx,h*.87),(dx+h*.36,h*.67),
                          (dx+h*.37,h*.16),(dx+h*.27,-h*.35)],BELLY,None)
                for u in (.08,.34,.59):
                    c.spline_line([(dx-h*.32,h*u),(dx,h*(u+.13)),(dx+h*.32,h*u)],'#bba18c',1.7,steps=8)
                    c.spline_line([(dx-h*.25,h*(u-.035)),(dx,h*(u+.055)),(dx+h*.24,h*(u-.035))],
                                  '#f8e6c4',1.3,steps=8)
        for spec in ahead:paint(spec)
        self.head(c,(hx,hy),view,max(pose.gape,.35*hurt,.22*dead),
                  anim in ('hit','death') or anim=='idle' and i==6, anim=='notice')
        # Head may occlude upper shoulder, but a lifted paw in front of the
        # muzzle must occlude the face. Move only distal forearm/paw tracks,
        # and only when their anatomical pose puts them in that foreground.
        if strike:
            names={spec[1] for spec in ahead if spec[6] and spec[5][1] < hy+f.head*1.10}
            lifted=[op for op in c.ops if any(op.name in (name+'_lower',name+'_paw',name+'_charge') for name in names)]
            if lifted:
                c.ops=[op for op in c.ops if not any(op is x for x in lifted)]+lifted
        if f.level>=3 and (charge or f.level>=4 and anim=='idle'):
            start=len(c.ops)
            with c.part('crest_charge',at=(root[0],root[1]-f.depth),parent='torso',key=('crest_charge',i%(8 if f.level>=4 else 3),view)):
                z=((i%8 if f.level>=4 else i%3)%3-1)*5
                path=[(-H*.8,0),(-H*.64,-f.spine*.47),(-H*.69,-f.spine*.69),(-H*.55,-f.spine-z),
                      (-H*.35,-f.spine*.76),(-H*.10,-f.spine*.6),(H*.17,-f.spine-5),(H*.49,-f.spine*.45)]
                if f.level>=4:
                    current_arc(c,path,1.25,phase=i%8)
                else:
                    vein(c,path,1.3)
                if f.level>=4:
                    phase=i%8
                    # Alternating channels connect the crest tips instead
                    # of repeating a single uniform polygonal halo.
                    wave=math.sin(phase*math.tau/8)
                    current_arc(c,[(-H*.91,-f.spine*.31),(-H*1.04,-f.spine*.66),
                        (-H*.80,-f.spine*(1.12+.10*wave)),(-H*.48,-f.spine*.94),
                        (-H*.22,-f.spine*(1.12-.08*wave)),(H*.10,-f.spine*.98),
                        (H*.38,-f.spine*(1.16+.08*wave)),(H*.67,-f.spine*.59)],
                        1.5 if f.level==5 else 1.15,phase=phase)
            tilt_ops(start)
        if impact and f.level>=2 and view=='side':
            # One body-local FX part per strike. Ground electricity has a
            # low profile that can actually be jumped; dash sparks follow
            # the claws, not a giant invisible wall ahead of the creature.
            x=self.CX+H*.7
            if f.level>=4 and not dash:
                anchor=(x,self.GROUND-4)
            else:
                name='far_fore' if f.level==3 and impact==2 and not dash else 'near_fore'
                anchor=next(spec[5] for spec in specs if spec[1]==name)
            with c.part('strike_arc',at=anchor,key=('strike_arc',anim,f.level,impact,i)):
                reach={2:20,3:48,4:98,5:148}[f.level]
                if f.level>=4 and not dash:
                    extent=reach*(1.32 if impact==2 else .68 if f.level==5 else 1.)
                    # Bright low sweeping fronts and forked ground arcs.
                    # These are body-local cues, not separate projectiles.
                    phase=(i-(15 if impact==2 else 10))/max(1, (3 if f.level==5 else 4)-1)
                    phase=max(0.,min(1.,phase))
                    if f.level>=4:
                        front=extent*(.58+.39*phase)
                        h=7+9*(1-phase)
                        curved(c,(-extent*.45,0),[((-extent*.20,-h*.4),(front*.48,-h*.75),(front, -h)),
                            ((front*.87,-h*.25),(front*.80,1),(front*.65,2)),
                            ((front*.17,-h*.12),(-extent*.15,2),(-extent*.45,0))],ELECTRIC,None)
                        c.spline_line([(-extent*.38,0),(front*.14,-h*.34),(front*.66,-h*.51),(front,-h)],CORE,2.0,steps=8)
                    current_arc(c,[(-extent*.48,-2),(-extent*.26,-8),(-extent*.12,-2),(0,-11),
                           (extent*.30,-2),(extent*.62,-13),(extent,-1)],2.1 if impact==1 else 3.6,phase=i)
                    for u in (-.24,.16,.52,.85):
                        current_arc(c,[(extent*u,-3),(extent*(u+.035),-12),
                               (extent*(u+.015),-19),(extent*(u+.065),-25)],1.1,phase=i,branch=False)
                elif f.level==2:
                    # A short curved swipe, not an electricity attack yet.
                    curved(c,(reach*.02,-f.fore*.66),[
                        ((reach*.82,-f.fore*1.45),(reach*1.15,-f.fore*.35),(reach*.92,-f.fore*.10)),
                        ((reach*.78,-f.fore*.62),(reach*.41,-f.fore*.88),(reach*.02,-f.fore*.66))],
                        '#e7d9f5',None)
                else:
                    # Draw the discharge around the striking paw instead of
                    # a separate stripe at a fixed floor height.
                    path=[(reach*.08,-f.fore*.55),(reach*.35,-f.fore*.83),
                          (reach*.57,-f.fore*.38),(reach*.78,-f.fore*.59),(reach,-f.fore*.05)]
                    if f.level>=4:
                        current_arc(c,path,1.5,phase=i*.8)
                    else:
                        arc(c,path,1.5)
        if f.level==5 and anim in ('brain_windup','shoot'):
            # No painted projectile: the engine spawns the actual bolt.
            # The charge core stays at the mouth and fades on the shoot row.
            u=pose.mouth_energy
            if u>.03:
                dx,dy=basis.project(f.head*.98,0.,-f.head*(.23+.18*pose.gape))
                x,y=hx+dx,hy+dy
                with c.part('mouth_charge',at=(x,y),parent='skull',key=('mouth_charge',anim,view,i)):
                    r=f.head*(.09+.27*u)
                    # A live corona rather than a perfectly circular token.
                    # The existing projected muzzle location remains fixed.
                    pts=[(r*(1.+.17*math.sin(j*2.7+i*.7))*math.cos(math.tau*j/12),
                          r*(1.+.17*math.sin(j*2.7+i*.7))*math.sin(math.tau*j/12)) for j in range(12)]
                    smooth(c,pts,ELECTRIC,'#087fb5',1.1)
                    c.oval((0,0),r*.66,r*.66,CORE,None)
                    for j in range(7):
                        a0=math.tau*j/7+i*.40
                        current_arc(c,[(r*.53*math.cos(a0),r*.53*math.sin(a0)),
                               (r*1.23*math.cos(a0+.19),r*1.23*math.sin(a0+.19)),
                               (r*1.85*math.cos(a0-.12),r*1.85*math.sin(a0-.12))],
                               max(.65,r*.065),phase=i*.8+j,branch=False)
                    if anim=='shoot' and i<4:
                        # Local expanding muzzle flash; no painted bolt.
                        rr=r*(1.25+i*.65)
                        c.oval((r*.30 if view!='front' else 0,0),rr,rr*.76,None,ELECTRIC,2.5)
                        c.oval((r*.30 if view!='front' else 0,0),rr*.85,rr*.65,None,CORE,1.25)
        return c

    def render_frame(self,anim,i,n):
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.scene('idle',0,8,view).finish()
            return reflect(self,im) if i<2 else im
        return self.scene(anim,i,n).finish()

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.rows,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.rows},pose_bodies='authored',
            parts=True,frame_transform_out=transform,tween_rows=self.tweens)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.rows,self.render_frame,out,transform,
            out_dir,tween_rows=self.tweens,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


ARTS = [PowerCreep(f) for f in FORMS]
TARGETS = {a.TARGET_NAME: {'render': a.render, 'actor_metadata': a.ACTOR_METADATA} for a in ARTS}
