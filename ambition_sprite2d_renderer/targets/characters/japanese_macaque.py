"""The Japanese Macaque of the History dimension: the snow monkey of the Jomon woods.

The Japanese macaque (Macaca fuscata) lives farther north than any other
monkey: in the snowy woods of Honshu, where the Jomon people lived. Its fur
is thick and grey-brown, with a hood of fur round its face. Its face is bare
and red, and so is its rump. Its tail is short. It walks and runs on all
fours, and it is quick and bold.

At rest it sits hunched in its thick fur and looks round. It walks on all
fours with alternating support. When it sees you it sits up, raises its
brows and opens its mouth (a macaque's threat). Its windup is a crouch: low, the rump up, the teeth
bared. Its strike is a leap: it springs at you with its hands out to grab,
and lands. A hit makes it shut its eyes and duck; at its death it slumps
forward and fades.

The frame is 128 by 112 px: the body box is 40 by 40 world units, and the
macaque faces right.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from ...authoring.surface_gait import Gait

from . import _art_cast_kit as K
from . import _history_africa_kit as H
from . import _history_europe_kit as E
from ...core.curves import bezier
from . import _stage_kit as S

TARGET_NAME = "japanese_macaque"
FRAME_SIZE = (128, 112)
ROWS = K.ENEMY_ROWS
HIND_WALK = Gait(21.0, 0.5, 9.0, swing="cosine")
FORE_WALK = Gait(24.0, 0.5, 10.0, swing="cosine")
#: Nothing is drawn nearer the edge of the frame than this.
MARGIN = 6.0
GROUND = 104.0
#: The macaque is drawn in design units and made larger about this point
#: on the ground, so that it fills its body box.
SIZE = 1.3
PIVOT = (52.0, GROUND)

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Japanese Macaque", "Quadruped", "Standard", "Light", "Walk", ["monkey", "macaque", "leap", "grab"],
    "The Japanese macaque (the snow monkey) of the History dimension's Jomon room: thick grey-brown fur, a bare red face "
    "and a red rump, and a short tail. It walks on all fours, crouches low with its teeth bared, and leaps at you with "
    "its hands out to grab.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "jomon"]

Point = Tuple[float, float]

FUR = (151, 139, 123, 255)
FUR_SHADE = (96, 86, 77, 255)
FUR_LIGHT = (208, 195, 173, 255)
FACE = (202, 102, 94, 255)
FACE_SHADE = (144, 65, 64, 255)
FACE_LIGHT = (231, 151, 133, 255)
PALM = (120, 84, 74, 255)
MOUTH = (110, 34, 38, 255)
TEETH = (246, 238, 220, 255)
EYE = (70, 44, 26, 255)
DUST = (196, 176, 140, 255)
#: The length of the back from the hips to the shoulders, and of each bone
#: of a limb.
BACK = 24.0
ARM = 14.5
LEG = 14.0


def _fur_body(f: K.Frame, hip: Point, sh: Point, theta: float) -> None:
    """The snow monkey's pear-shaped trunk and long directional winter coat."""
    cx, cy = (hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2
    ax, ay = math.cos(theta), math.sin(theta)

    def B(points):
        return [(cx + x * ax - y * ay, cy + x * ay + y * ax) for x, y in points]

    # The winter coat hangs from the shoulder and broad haunch, not a
    # capsule around the spine. In a sitting pose the long dorsal hair
    # makes a rounded, hooded silhouette above the folded thigh.
    back = bezier((-19, 1), (-23, -7), (-15, -16), (-5, -14), 14)
    back += bezier((-5,-14),(2,-16),(11,-15),(17,-11),12)[1:]
    back += bezier((17,-11),(22,-9),(23,-4),(21,1),12)[1:]
    belly = bezier((21,1),(19,5),(15,9),(10,10),10)[1:]
    belly += [(7,12),(4,10.5),(1,12),(-3,11),(-6,13),(-9,11)]
    belly += bezier((-9,11),(-17,11),(-22,7),(-19,1),12)[1:]
    f.poly(B(back+belly),FUR)
    # Warm undercoat on the chest and belly. Broad curved shade shapes
    # follow the torso rather than straight stripes across it.
    f.poly(B(bezier((-19,1),(-12,8),(7,4),(20,1),14)+
             bezier((20,1),(15,13),(-13,16),(-19,1),14)[1:]),FUR_SHADE,body=False)
    f.poly(B(bezier((-17,-6),(-10,-15),(8,-15),(17,-10),16)+
             bezier((17,-10),(12,-10),(7,-7),(3,-8),12)[1:]+
             bezier((3,-8),(-2,-7),(-9,-8),(-15,-2),14)[1:]),FUR_LIGHT,body=False)
    f.poly(B(bezier((-15,0),(-10,-5),(1,-5),(8,-3),14)+
             bezier((8,-3),(2,-2),(-2,2),(-8,1),14)[1:]+[(-12,3)]),(178,165,145,255),body=False)
    # Body-locked tapered accents. Their narrow curved shapes describe
    # fur flow rather than disconnected scratches.
    for x,y,l in [(-13,-3,4),(-7,0,5),(2,-3,5),(11,-5,3)]:
        f.poly(B(bezier((x+l,y-.7),(x+1,y),(x-.3,y+1),(x-2,y+2),8)+
                 bezier((x-2,y+2),(x-1,y+.2),(x+1,y-.9),(x+l,y-.7),8)[1:]),FUR_SHADE,body=False)


def _render_frame(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in K.LOOPS)
    cyc = math.tau * t
    f = K.ScaledFrame(FRAME_SIZE, SIZE, PIVOT)

    # Articulated action: body and contact points have independent tracks.
    # Air is a displacement from the ground, never a rescaling of limbs.
    dx, up, crouch, air, tilt, head_turn = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    brow, mouth, eyes, fade, alarm, slump = 0.0, 0.0, "open", 1.0, False, 0.0
    walk_phase, grab = None, 0.0
    if anim == "idle":
        up = 0.79 + 0.025 * math.sin(cyc)
        head_turn = 5.0 * math.sin(cyc)
        eyes = "shut" if i == 3 else "open"
    elif anim == "walk":
        # A primate's diagonal-sequence walk: one hind foot reaches
        # beneath the trunk while the other hand catches its weight.
        walk_phase = t
        air = 1.2 + 1.2 * math.cos(2.0 * cyc)
        tilt = 5.0 * math.sin(2.0 * cyc)
        head_turn = -0.65 * tilt + 3.0 * math.sin(cyc)
    elif anim == "notice":
        up = [0.77, 0.91, 0.96, 0.78][i]
        head_turn = [0, -13, -8, 1][i]
        brow = [0, 1, .8, .45][i]
        mouth = [0, .4, .8, .25][i]
        eyes, alarm = "wide", i in (1, 2)
    elif anim == "windup":
        # Low hips, shoulders dipping between the planted hands.
        dx, crouch, tilt = -5.0 + 1.0*math.sin(cyc), .9, 11.0 + 3.0*math.sin(cyc)
        head_turn = -8.0 + 2.0*math.sin(cyc)
        mouth, brow, eyes = .5, .8, "narrow"
    elif anim == "attack_side":
        # Load, release, reach, gather, land, recover. The airborne
        # contact tracks below lead and lag the torso independently.
        dx, air, tilt, crouch, head_turn, grab = [
            (-5, 0, 12, .9, -8, 0),
            (-1, 7, -22, .0, 4, 0),
            (-2, 19, -9, .0, 0, 0),
            (6, 10, 16, .0, -12, .85),
            (9, 0, 10, .65, -11, .5),
            (5, 0, 1, .10, 0, .1),
        ][i]
        mouth, eyes = [.5,.75,.7,.35,.15,.05][i], "narrow"
    elif anim == "hit":
        dx, up, crouch, tilt, head_turn = [(-3,.1,.2,-10,-17),(-8,.22,.35,-7,-24),(-2,.05,.15,3,-3)][i]
        eyes, mouth = "shut", .35
    elif anim == "death":
        slump = [0, .25, .55, .83, 1, 1][i]
        head_turn, eyes = 23.0*slump, "shut"
        fade = 1.0 - max(0.0, t - 0.75) / 0.25

    # The body: the hips, and the shoulders on the angle of the back.
    hip = (46.0 + dx + 4.0 * up, 81.0 + 10.0 * up + 4.0 * crouch - air + 9.0 * slump)
    theta = math.radians(-6.0 - 76.0 * up + tilt + 13.0 * slump)
    back = BACK + (2.0 if anim == "attack_side" and i in (1, 2) else 0.0) - 2.0 * crouch
    sh = (hip[0] + back * math.cos(theta), hip[1] + back * math.sin(theta) - 4.5*crouch - 5.5*slump)
    theta = math.atan2(sh[1] - hip[1], sh[0] - hip[0])
    ax, ay = math.cos(theta), math.sin(theta)

    def leg(near: bool) -> None:
        colour = (139, 129, 117, 255) if near else FUR_SHADE
        root = (hip[0] + (1.0 if near else -2.0), hip[1] + (3.0 if near else 1.0))
        # Rest positions are in frame space; do not carry a planted
        # foot along with the moving hip. Far and near feet are staggered.
        fx, fy = 49.0 + (0 if near else -5), GROUND - (2.2 if near else 4.0)
        if up > .5:
            fx = 55.0 + (0 if near else 5.0)
        elif walk_phase is not None:
            sx, walk_lift = HIND_WALK.foot_offset(walk_phase, 0.0 if near else .5)
            fx, fy = fx + sx, fy - walk_lift
        elif anim == "attack_side":
            # The rear foot pushes off last, trails, then folds forward
            # under the hips before the second landing contact.
            fx, fy = [(43,102),(28,97),(26,75),(48,82),(58,102),(54,102)][i]
            if not near:
                fx += [-5,5,8,8,-6,-6][i]
                fy -= [2,9,8,3,5,2][i]
        elif crouch:
            fx = 46.0 + (0 if near else -5)
        if slump:
            fx = 50.0 + 11.0*slump - (5.0 if not near else 0.0)
        # A hind knee always folds forward; no bend-side selection that
        # can flip between frames as a foot passes its root.
        knee, foot = S.joint(root, (fx, fy), LEG, LEG, -1.0)
        # A rounded thigh covers the joint; the shin narrows sharply at
        # the naked ankle. The folded sitting thigh is a distinct mass.
        E.taper(f,[root,knee,foot],12.0,3.9,colour)
        tx,ty=(root[0]+knee[0])*.5,(root[1]+knee[1])*.5
        f.ellipse(tx,ty,6.8 if near else 5.7,5.7,colour)
        if near:
            f.ink(E.smooth([(root[0]-4,root[1]+1),(tx-3.8,ty+3),(knee[0]-2,knee[1]+3),(foot[0]-1.6,foot[1]-1)]),.85,FUR_SHADE)
            f.poly(bezier((tx-4,ty-1),(tx-3,ty-4),(tx+2,ty-5),(tx+4,ty-3),9)+[(tx+1,ty-2),(tx-1,ty+1)],(179,164,144,255),body=False)
        px,py=foot
        # Long primate toes, not a dog paw. The first toe splays inward.
        skin=PALM if near else FUR_SHADE
        toe_angle = 0.0
        if anim == "attack_side" and i in (1,2,3):
            toe_angle = [0, 48, 23, -28, 0, 0][i] + (8 if not near else 0)
        elif walk_phase is not None and fy < GROUND - 5:
            toe_angle = 22.0 * math.sin(math.tau*(walk_phase + (0 if near else .5)))
        def toes(points): return K.turn(points, px, py, toe_angle)
        sole=bezier((px-2.4,py-1.2),(px+.3,py-2.8),(px+5.3,py-2.2),(px+6.5,py-.9),10)
        sole+=bezier((px+6.5,py-.9),(px+8.2,py+1.1),(px+4.4,py+2.6),(px-1.6,py+1.8),10)[1:]
        f.poly(toes(sole),skin)
        f.poly(toes(K.ellipse_points(px+1.3,py-.9,1.9,1.0,24)),skin)
        for k in range(3):
            f.ink(toes([(px+4.1+k*.75,py-.9),(px+4.6+k*.75,py+.7)]),.55,FACE_SHADE if near else (62,53,48,255))

    def arm(near: bool) -> None:
        colour = (166, 153, 138, 255) if near else FUR_SHADE
        root = (sh[0] + (1.0 if near else -2.0), sh[1] + 3.0)
        hx, hy = 74.0 + (0 if near else -6), GROUND - (2.4 if near else 4.0)
        if up > .5:
            # In the seated stance the arms relax forward of the knees.
            hx, hy = (64.0 if near else 71.0), GROUND - (4.0 if near else 6.0)
            if anim == "notice":
                hx += [0,0,2,0][i]
                hy -= [0,5,8,0][i] if near else 0
        elif walk_phase is not None:
            sx, walk_lift = FORE_WALK.foot_offset(walk_phase, .70 if near else .20)
            hx, hy = hx+sx, hy-walk_lift
        elif anim == "attack_side":
            hx, hy = [(74,100),(82,79),(100,62),(99,82),(93,100),(80,102)][i]
            if not near:
                hx += [-7,-9,-10,-4,-12,-7][i]
                hy += [-2,6,6,8,-3,-2][i]
        elif crouch:
            hx = 74.0 - (7.0 if not near else 0.0)
            hy -= 2.0
        if slump:
            hx = 79.0 + 15.0*slump - (6.0 if not near else 0.0)
            hy -= 2.0*slump
        # The elbows fold back in support, but in a deep crouch the
        # upper arm rotates outward rather than penetrating the ground.
        elbow, hand = S.joint(root, (hx, hy), ARM, ARM, 1.0)
        if crouch > .5 or slump > .25:
            if elbow[1] > GROUND - 5.5:
                elbow, hand = S.joint(root, (hx, hy), ARM, ARM, -1.0)
        E.taper(f,[root,elbow,hand],9.0,3.5,colour)
        f.ellipse(root[0],root[1],4.8,5.1,colour)
        if near:
            f.ink(E.smooth([(root[0]-2.8,root[1]+2),(elbow[0]-1.8,elbow[1]),(hand[0]-1.1,hand[1]-1)]),.95,FUR_SHADE)
            f.ink(E.smooth([(root[0]+.9,root[1]-1),(elbow[0]+1.4,elbow[1]-.8),(hand[0]+.4,hand[1]-3)]),.9,FUR_LIGHT)
        hx,hy=hand
        a = 0.0
        if anim == "attack_side" and i in (1, 2, 3):
            a = math.degrees(math.atan2(hand[1]-elbow[1],hand[0]-elbow[0]))
        elif walk_phase is not None and hy < GROUND - 5:
            a = 22.0*math.sin(math.tau*(walk_phase + (.70 if near else .20)))
        def fingers(points):
            return K.turn([(hx+x,hy+y) for x,y in points],hx,hy,a)
        skin=PALM if near else FUR_SHADE
        # The palm and the four long fingers articulate as a grasp. No
        # circular mitten at the wrist.
        curl=min(1.0,grab*1.3)
        f.poly(fingers(bezier((-2,-1.7),(0,-2.4),(2.1,-2.5),(3,-1.4),9)+[(3.3,1.5),(1.1,2.2),(-2,1.5)]),skin)
        for k in range(4):
            y=-1.55+k*1.0
            length=(3.5-.42*abs(k-1.5))*(1.0-.54*curl)
            f.limb(fingers([(2.0,y),(2.2+length,y+.2),(2.1+length-.6*curl,y+.8+1.1*curl)]),.95,skin)
            if near:
                f.ink(fingers([(3.1,y+.35),(3.4+length*.3,y+.5)]),.45,FACE_SHADE)
        f.limb(fingers([(0,-1.4),(1.4,-3.1),(2.5,-2.7+curl)]),1.25,skin)

    leg(False)
    arm(False)

    # The tail: short and thick, up and back from the hips.
    root = (hip[0] - 9.0 * ax + ay * 4.0, hip[1] - 9.0 * ay - ax * 4.0)
    tail_ang = math.radians(math.degrees(theta) + 200.0 + 40.0 * up + 30.0 * slump + 3.0 * air)
    tip = (root[0] + 4.7 * math.cos(tail_ang), root[1] + 4.7 * math.sin(tail_ang))
    # A short rounded furred stump, rather than a rigid stick.
    E.taper(f,[root,tip],6.4,4.8,FUR_SHADE)

    _fur_body(f, hip, sh, theta)

    # The red rump, under the tail.
    rpx, rpy = hip[0] - 7.6 * ax - ay * 2.4, hip[1] - 7.6 * ay + ax * 2.4
    f.poly(E.smooth([(rpx-2.7,rpy-2.3),(rpx+.4,rpy-2.8),(rpx+2.4,rpy-1.5),(rpx+1.8,rpy+2.3),(rpx-1.8,rpy+2.7),(rpx-2.7,rpy-2.3)]), FACE_SHADE, body=False)
    f.ellipse(rpx+.2,rpy,1.5,1.8,FACE,body=False)

    leg(True)

    # The head: in front of the shoulders on all fours, on top when it sits.
    hc = (sh[0] + 8.0 - 4.0 * up + 3.0 * slump, sh[1] - 6.0 - 3.0 * up + 7.0 * slump - 2.0 * crouch)
    hturn = head_turn

    def Hd(*p: Point) -> List[Point]:
        return K.turn([(hc[0] + x, hc[1] + y) for x, y in p], hc[0], hc[1], hturn)

    # The crown, short ears and swept cheek fur surround the red face.
    # Separate upper face and hinged chin: nothing fills the opening.
    def C(points, fill, body=True):
        f.poly(Hd(*points), fill, body=body)

    # Individual tufts on the cheeks and nape, and a domed crown. A
    # monkey's pink skin is surrounded by a pale, swept-back winter ruff.
    hood=bezier((-11,3),(-14,-3),(-14,-10),(-8,-13),12)
    hood+=bezier((-8,-13),(-4,-17),(4,-17),(9,-13),12)[1:]
    hood+=bezier((9,-13),(11,-12),(11.5,-11.4),(11,-11),6)[1:]
    hood+=bezier((11,-11),(13,-7),(11,-3),(9,0),10)[1:]
    hood += [(8,4),(5,8),(3,11),(1,9),(-2,12),(-4,9),(-7,10),(-8,7),(-11,8),(-11,5),(-13,5)]
    C(hood,FUR)
    C(bezier((-12,-3),(-11,-10),(-5,-15),(4,-14),12)+
      bezier((4,-14),(7,-13),(7,-11),(6,-10),8)[1:]+
      bezier((6,-10),(1,-10),(-3,-6),(-5,-4),10)[1:]+[(-6,-6),(-9,0),(-12,2)],FUR_LIGHT,False)
    for x,y in [(-8,-8),(-4,-11),(0,-12)]:
        C(bezier((x,y),(x+1.5,y-1),(x+2,y-1.2),(x+3.5,y-1.0),8)+bezier((x+3.5,y-1.0),(x+1.6,y+.8),(x+.5,y+1.7),(x-1.1,y+2.2),8)[1:],(174,158,139,255),False)
    C([(-12,2),(-8,0),(-6,3),(-2,1),(2,4),(6,6),(3,11),(1,8),(-2,11),(-4,8),(-7,10),(-8,6),(-11,7)],FUR_LIGHT,False)
    C([(-11,2),(-8,3),(-6,6),(-3,7),(-4,9),(-7,8),(-9,5)],(178,164,145,255),False)
    # The small ear is nested inside the winter coat; curved inner rim.
    C(bezier((-8,-5),(-12,-6),(-12,2),(-7,3),12)+[(-5,1),(-5,-3)],FUR_SHADE)
    C(bezier((-8,-3),(-10,-4),(-10,1),(-7,1.3),10)+[(-6,-.7),(-6.7,-2.6)],PALM,False)
    f.ink(Hd((-8.2,-2.4),(-8.7,-.5),(-7.5,.5)),.65,FACE_SHADE)
    # The forehead overhangs the orbit; the snout slopes from the nose
    # bridge, with distinct nostrils, cheekbone and upper lip.
    upper=bezier((-1,-5),(1,-10),(8,-11-1.2*brow),(10,-6),12)
    upper+=bezier((10,-6),(10,-3),(8.8,-1.7),(11.4,-.5),10)[1:]
    upper+=bezier((11.4,-.5),(14,-.1),(15.2,2.4),(13.6,4.1),10)[1:]
    upper+=bezier((13.6,4.1),(10.5,5.1),(6.3,4.5),(3.3,4.6),10)[1:]+[(.3,3),(-1.8,-.4)]
    C(upper,FACE)
    C(bezier((.2,-5),(2,-8),(7,-9),(9,-6),10)+[(8,-4.2),(5.2,-4.8),(2.2,-3.1)],FACE_LIGHT,False)
    C(bezier((-.3,-.2),(1,2.4),(4,2.8),(7,1.5),10)+bezier((7,1.5),(9,3),(5,4.5),(2,4.0),10)[1:],FACE_SHADE,False)
    C(bezier((9.8,-2.0),(9.2,-.4),(13.5,-.4),(13.4,1.5),10)+[(11.5,2.5),(9.5,1.9),(8.7,.3)],FACE_LIGHT,False)
    f.ink(Hd((10.6,.7),(12.7,1.3)),.8,MOUTH)
    f.ink(Hd((11.0,-1.2),(12.6,-.6),(13.5,.15)),.65,FACE_SHADE)
    f.dot(*Hd((13.2,1.1))[0],.45,MOUTH)
    # Solid lower jaw hinges at the cheek, with no filled pocket.
    jaw_angle=42.0*mouth
    jaw_shape=bezier((2.8,3.5),(5.7,4.5),(11.3,4.5),(13.6,4.1),10)
    jaw_shape+=bezier((13.6,4.1),(13.8,7.1),(9.4,9.5),(5.2,8.1),12)[1:]+[(2.2,6)]
    C(K.turn(jaw_shape,2.8,3.5,jaw_angle),FACE)
    C(K.turn(bezier((3.5,6.0),(7.0,8.0),(11.0,7.6),(12.5,6.1),10)+[(10.2,8.3),(6.6,8.6)],2.8,3.5,jaw_angle),FACE_SHADE,False)
    if mouth>.25:
        C([(9.0,4.2),(11.0,4.3),(10.5,6.7)],TEETH)
        C(K.turn([(10.1,4.8),(11.4,3.2),(12.2,4.5)],2.8,3.5,jaw_angle),TEETH)
    else:
        f.ink(Hd((6.5,4.6),(10.8,4.9),(13.4,4.1)),.85,MOUTH)
    # The lower eyelid and arched brow are visible even at sprite size.
    ex,ey=6.4,-3.5-.6*brow
    if eyes=='shut':
        f.ink(Hd((ex-2.3,ey),(ex,ey+.55),(ex+2.0,ey-.2)),1.0,MOUTH)
    else:
        r={'open':1.6,'wide':2.1,'narrow':.85}[eyes]
        C(bezier((ex-3.0,ey),(ex-1.4,ey-r-1),(ex+1.9,ey-r-.7),(ex+2.9,ey),10)+bezier((ex+2.9,ey),(ex+1.7,ey+r),(ex-1.3,ey+r),(ex-3,ey),10)[1:],MOUTH,False)
        f.ellipse(*Hd((ex+.45,ey))[0],1.67,r*.81,(139,96,58,255),body=False)
        f.dot(*Hd((ex+.9,ey))[0],.93,EYE)
        f.dot(*Hd((ex+.45,ey-.53))[0],.45,TEETH)
        f.ink(Hd((ex-3.0,ey-r-.1),(ex-.7,ey-r-.8),(ex+2.6,ey-r+.3)),.9,MOUTH)
        f.ink(Hd((ex-2.4,ey+r+.55),(ex+.3,ey+r+.75),(ex+2.2,ey+r+.2)),.55,FACE_SHADE)

    arm(True)

    if walk_phase is not None and i in (0, 4):
        H.dust(f, hip[0] + 6.0, GROUND - 1.0, 0.35, f"mac:step:{i}", spread=0.6, colour=DUST)
    if anim == "attack_side" and i in (0, 4):
        H.dust(f, hip[0] + 4.0, GROUND - 1.0, 0.6, f"mac:leap:{i}", spread=0.8, colour=DUST)
    if anim == "death" and t > 0.3:
        H.dust(f, 60.0, GROUND - 1.0, min(1.0, (t - 0.3) * 2.0), f"mac:death:{i}", spread=1.6, colour=DUST)
    if alarm:
        # Keep the symbol in unscaled canvas space, independently of
        # the raised skull and the character magnification.
        ax0,ay0=f.at(hc[0]+4,hc[1]-24)
        out=f.finish(outline=H.SEPIA_INK,width=1.5,fade=fade)
        g=K.Frame(FRAME_SIZE)
        H.alarm_mark(g,min(FRAME_SIZE[0]-12,ax0),max(17.0,ay0))
        out.alpha_composite(g.finish(outline=H.SEPIA_INK,width=1.5))
        return out
    return f.finish(outline=H.SEPIA_INK, width=1.5, fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
