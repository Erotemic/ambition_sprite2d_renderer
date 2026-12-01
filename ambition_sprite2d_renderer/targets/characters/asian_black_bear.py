"""The Asian Black Bear of the History dimension: the moon bear of the Jomon woods.

The Asian black bear (Ursus thibetanus) lives in the forests of Japan, Korea,
China and the Himalaya. Its coat is black and thick, with a ruff of longer
hair on its neck and shoulders. A white or cream V (a crescent: the "moon")
is on its chest. Its ears are large and round and set wide apart, and its
muzzle is short and tan. The Jomon people of north Japan hunted it and
shared the woods with it for thousands of years.

It walks on all fours with a slow roll. At rest it sniffs the air. When it
sees you it rears up on its hind legs to look and to smell (the notice
row). Its windup rears it up again with a forepaw high and back and its
claws out; its strike is a swipe of that forepaw, forward and down, and it
comes down on its four feet. A hit makes it flinch; at its death it lies
down and fades.

The frame is 192 by 160 px: the body box is 72 by 56 world units, and the
bear faces right.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from ...authoring.surface_gait import Gait

from . import _art_cast_kit as K
from . import _history_africa_kit as H
from . import _history_europe_kit as E
from ...core.curves import bezier
from . import _stage_kit as S

TARGET_NAME = "asian_black_bear"
FRAME_SIZE = (192, 160)
ROWS = K.ENEMY_ROWS
HIND_WALK = Gait(24.0, 0.5, 7.0, swing="cosine")
FORE_WALK = Gait(27.0, 0.5, 8.0, swing="cosine")
#: Nothing is drawn nearer the edge of the frame than this.
MARGIN = 6.0
GROUND = 154.0
#: The bear is drawn in design units and made smaller about this point on
#: the ground, so that it rears up inside the frame.
SIZE = 0.76
PIVOT = (96.0, GROUND)

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Asian Black Bear", "Quadruped", "Large", "Heavy", "Walk", ["bear", "claws", "rears", "swipe"],
    "The Asian black bear (the moon bear) of the History dimension's Jomon room: a black bear with a ruff of long hair, "
    "a cream V on its chest, large round ears set wide and a short tan muzzle. It rears up on its hind legs when it "
    "sees you, rears again with a forepaw high, and swipes at you with its claws.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "jomon"]

Point = Tuple[float, float]

FUR = (56, 54, 57, 255)
FUR_SHADE = (32, 31, 35, 255)
FUR_LIGHT = (93, 88, 88, 255)
MOON = (238, 228, 198, 255)
MOON_SHADE = (200, 186, 150, 255)
MUZZLE = (160, 128, 96, 255)
MUZZLE_SHADE = (113, 85, 70, 255)
EAR_INSIDE = (113, 94, 88, 255)
NOSE = (26, 22, 24, 255)
TEETH = (244, 236, 216, 255)
CLAW = (236, 226, 204, 255)
CLAW_SHADE = (190, 178, 152, 255)
EYE = (30, 22, 20, 255)
DUST = (196, 176, 140, 255)
UPPER, LOWER = 21.0, 22.0
HIP = (58.0, 102.0)




def _paw(f: K.Frame, x: float, y: float, near: bool, up: float, toward: float = 0.0) -> None:
    """A wide plantigrade bear paw. Short curved claws follow the toes."""
    colour = FUR_SHADE if not near else FUR
    edge = FUR_LIGHT if near else FUR_SHADE
    scale=1+.25*up
    angle=toward-42*up
    def P(pts): return K.turn([(x+px*scale,y+py*scale) for px,py in pts],x,y,angle)
    # Broad sole and curved knuckles, with the long claws projecting
    # from individual toes. The paws are flattened in stance and spread
    # when a forelimb is raised.
    outline=bezier((-7,-4),(-2,-7),(6,-7),(9,-3),12)+bezier((9,-3),(13,-2),(13,2),(10,4),10)[1:]+[(7,5.5),(3,5.6),(-4,5),(-8,2)]
    f.poly(P(outline),colour)
    if near:
        f.poly(P(bezier((-5,-3),(-2,-5),(5,-5),(8,-2),10)+[(5,-1),(2,-1.7),(-2,-1)]),edge,body=False)
    for k in range(4):
        yy=-2.8+k*2.1
        xx=8.6+.9*math.sin(k*math.pi/3)
        reach=2.2+3.2*up
        f.poly(P(bezier((xx,yy),(xx+reach*.8,yy-.45),(xx+reach,yy+.7),(xx+reach*.65,yy+1.8),9)+[(xx-.1,yy+.9)]),CLAW if near else CLAW_SHADE)
        if k<3:
            f.ink(P([(xx-2.8,yy+.85),(xx-.3,yy+1.05)]),.8,FUR_SHADE)

def _render_frame(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in K.LOOPS)
    cyc = math.tau * t
    f = K.ScaledFrame(FRAME_SIZE, SIZE, PIVOT)

    dx, dy, tilt, pitch, breathe = 0.0, 0.0, 0.0, 0.0, 0.0
    gait, gait_amp, rear, jaw, eyes, fade = 0.0, 0.0, 0.0, 0.0, "open", 1.0
    sniff, fold, alarm = 0.0, 0.0, False
    #: The angle of the near forearm in a windup or a swipe (degrees on the
    #: screen: -90 is up, 0 is forward), or None.
    swipe: Optional[float] = None
    trail = 0.0
    if anim == "idle":
        breathe = math.sin(cyc)
        pitch = 4.0 * math.sin(cyc)
        sniff = max(0.0, math.sin(cyc * 2.0))
        eyes = "shut" if i == 4 else "open"
    elif anim == "walk":
        gait, gait_amp = t, 1.0
        # Slow lateral-sequence, plantigrade walk. Shoulder and hip
        # masses rock between contacts instead of bouncing in unison.
        dy = -1.0 + 2.0*math.cos(cyc*2.0)
        tilt = 3.4*math.sin(cyc*2.0)
        pitch = 2.0 - .8*tilt + 3.0*math.sin(cyc-.7)
    elif anim == "notice":
        # It rears up on its hind legs to look and to smell the air.
        rear = [0.10, .50, .86, .76][i]
        pitch, eyes, alarm = -8.0 * rear, "wide", i in (1,2)
        sniff = rear
        dx, dy = 0.0, 5.0*rear
    elif anim == "windup":
        # Up on its hind legs, the near forepaw high and back, a roar.
        rear = .87 + .025*math.sin(cyc)
        swipe = -148.0 + 4.0*math.sin(cyc)
        jaw = .65 + .15*math.sin(cyc)
        pitch, eyes, dx, dy = -8.0, "narrow", -5.0, 10.0
    elif anim == "attack_side":
        # A loaded shoulder, accelerating reach, downward follow-through,
        # then a weighted landing. Hind feet anchor the first three poses.
        rear = [.87,.88,.69,.35,.03,0.0][i]
        swipe = [-148.0,-48.0,-2.0,47.0,None,None][i]
        trail = [0.0,.25,.8,.55,0.0,0.0][i]
        dx = [-5,-1,8,14,10,5][i]
        dy = [10,10,7,5,2,1][i]
        jaw = [.65,.90,.85,.55,.15,0][i]
        pitch, eyes = [-8,-2,3,12,9,2][i], "narrow"
        tilt = [-2,-5,-2,7,9,0][i]
    elif anim == "hit":
        k = math.sin(math.pi * (i + 1) / (n + 1))
        pitch, dx, tilt, eyes, jaw = -16.0 * k, -6.0 * k, -3.0 * k, "shut", 0.4 * k
    elif anim == "death":
        u = min(1.0, t / 0.8)
        fold = min(1.0, u * 1.4)
        dy = 14.0 * fold
        tilt = 6.0 * fold
        pitch, eyes = 18.0 * fold, "shut"
        fade = 1.0 - max(0.0, t - 0.75) / 0.25

    # Reared up, the hind feet come forward under the body: the bear stands
    # over the middle of its box.
    dx += 14.0 * rear
    hip = (HIP[0] + dx, HIP[1] + dy)
    angle = tilt - 72.0 * rear

    def B(pts: Sequence[Point]) -> List[Point]:
        """Points of the body: moved, breathing, then turned about the hip."""
        out = []
        for x,y in pts:
            q = max(0.0,min(1.0,(x-65.0)/75.0))
            shoulder = (2.6*math.sin(cyc*2.0-.7) if anim == "walk" else
                        [0,-3,-4,4,5,0][i] if anim == "attack_side" else 0.0)
            out.append((x+dx, y+dy+q*shoulder+(0.0 if y<90 else breathe)))
        return K.turn(out, hip[0], hip[1], angle)

    def hind(root: Point, phase: float, near: bool) -> None:
        colour = FUR if near else FUR_SHADE
        sx, walk_lift = HIND_WALK.foot_offset(phase) if gait_amp else (0.0,0.0)
        # The planted hind feet are independent of hip translation.
        base_x = (63.0 if near else 80.0) + (12.0*rear if anim not in ("windup","attack_side") else 11.0)
        if anim == "attack_side" and i >= 3:
            base_x += [0,0,0,1,9,5][i]
        foot = (base_x+sx, GROUND - (8.0 if near else 11.0) - walk_lift)
        if fold:
            knee = (root[0] - 4.0, min(GROUND - 10.0, root[1] + 14.0))
            foot = (root[0] + 16.0 * fold, GROUND - 8.0)
        else:
            knee, foot = S.joint(root, foot, UPPER, LOWER, -1.0)
        E.taper(f,[root,knee,foot],31.0,15.0,colour)
        # Full rounded haunch lies over the thigh joint.
        tx,ty=(root[0]*.7+knee[0]*.3),(root[1]*.7+knee[1]*.3)
        f.ellipse(tx,ty,15.1,15.8,colour)
        if near:
            f.ink(E.smooth([(root[0]+10,root[1]-6),(tx+9,ty+3),(knee[0]+5,knee[1]+1)]),1.05,FUR_SHADE)
            f.poly(bezier((tx-10,ty-4),(tx-8,ty-12),(tx+3,ty-12),(tx+7,ty-7),12)+[(tx+1,ty-6),(tx-5,ty-1)],FUR_LIGHT,body=False)
        _paw(f, foot[0] + 2.0, foot[1] + 2.0, near, 0.0)

    def fore(root: Point, phase: float, near: bool) -> None:
        colour = FUR if near else FUR_SHADE
        sx, walk_lift = FORE_WALK.foot_offset(phase) if gait_amp else (0.0,0.0)
        ground = ((139.0 if near else 122.0)+sx, GROUND - (8.0 if near else 11.0) - walk_lift)
        # One paw leads while the other folds toward the chest. On the
        # way down the far paw takes weight before the striking paw.
        raised = (root[0] + (20.0 if near else 15.0), root[1] + (19.0 if near else 25.0))
        u = min(1.0, rear * 1.35)
        if anim == "attack_side" and not near:
            u = [1.0,1.0,.7,.12,0.0,0.0][i]
            ground = (142.0 if i in (3,4) else 130.0,GROUND-11.0)
        if anim == "attack_side" and near and i>=4:
            ground = ([0,0,0,0,152,144][i], GROUND-8.0)
        target = (ground[0] + (raised[0]-ground[0])*u, ground[1]+(raised[1]-ground[1])*u)
        if fold:
            # In the collapsed pose the elbow must not project beneath
            # the ground; tuck it back beneath the chest.
            foot = (root[0] + 24.0 * fold, GROUND - (8.0 if near else 11.0))
            knee = (root[0] + 4.0, min(GROUND - 14.0, root[1] + 8.0))
        else:
            knee, foot = S.joint(root, target, UPPER, LOWER, 1.0)
        E.taper(f,[root,knee,foot],26,15.5,colour)
        f.ellipse(root[0],root[1],12.2,13.2,colour)
        if near:
            f.ink(E.smooth([(root[0]-7,root[1]+2),(knee[0]-6,knee[1]+1),(foot[0]-5,foot[1]-1)]),1.35,FUR_SHADE)
            f.poly(bezier((root[0]-5,root[1]-5),(root[0]+3,root[1]-10),(root[0]+8,root[1]-3),(root[0]+6,root[1]+4),10)+bezier((root[0]+6,root[1]+4),(root[0]+2,root[1]-2),(root[0]-1,root[1]-2),(root[0]-5,root[1]-5),10)[1:],(79,74,73,255),body=False)
        lift = min(1.0, rear*1.35)
        if anim == "attack_side" and not near: lift = [1,1,.6,0,0,0][i]
        if gait_amp: lift = min(.65, walk_lift / 8.0)
        _paw(f, foot[0]+2.0, foot[1]+2.0, near, lift, 14.0*lift)

    def swiping(root: Point, a: float) -> Point:
        """The near foreleg out at the angle `a`, claws first. Returns the paw."""
        r = math.radians(a)
        upper, lower = UPPER, LOWER
        # Same bone lengths in combat as in the locomotion rig. Reach
        # unfolds from a bent loaded elbow, then folds after the strike.
        fraction = .87 if anim=="windup" else [.87,.89,.995,.82,.7,.7][i]
        reach = (upper + lower) * fraction
        target = (root[0] + math.cos(r) * reach, root[1] + math.sin(r) * reach)
        elbow, paw = S.joint(root, target, upper, lower, 1.0)
        # Broad shoulder and powerful forearm, with an occlusion line only
        # where the raised arm crosses the body.
        E.taper(f,[root,elbow,paw],27,16,H.SEPIA_INK)
        E.taper(f,[root,elbow,paw],23,13,FUR)
        f.ellipse(root[0],root[1],11,12,FUR)
        f.ink([(root[0]-3,root[1]-4),(elbow[0]-3,elbow[1]-3)],1.2,FUR_LIGHT)
        _paw(f, paw[0], paw[1], True, 1.0, math.degrees(math.atan2(paw[1]-elbow[1],paw[0]-elbow[0]))+42)

        return paw

    # The far legs.
    hind(B([(72.0, 106.0)])[0], gait + .5, False)
    fore(B([(115.0, 104.0)])[0], gait + .75, False)

    # The back rises into the mane, and the belly curves back up into a
    # broad haunch. Fur tips along the brisket follow the shoulder.
    contour=bezier((30,100),(25,84),(44,68),(65,67),16)
    contour+=bezier((65,67),(84,62),(104,52),(126,53),16)[1:]
    contour+=bezier((126,53),(146,53),(162,72),(158,95),14)[1:]
    contour += [(155,105),(151,116),(145,114),(143,122),(137,119),(131,126)]
    contour+=bezier((131,126),(111,133),(83,128),(57,124),16)[1:]
    contour+=bezier((57,124),(38,122),(27,113),(30,100),12)[1:]
    f.poly(B(contour),FUR)
    f.poly(B(bezier((31,105),(57,119),(109,123),(151,104),18)+[(151,116),(145,114),(143,122),(137,119),(131,126),(106,129),(77,128),(52,122),(37,116)]),FUR_SHADE,body=False)
    f.poly(B(bezier((35,91),(50,73),(75,67),(104,63),14)+bezier((104,63),(119,57),(135,58),(146,69),14)[1:]+
             bezier((146,69),(126,64),(114,69),(99,74),14)[1:]+
             bezier((99,74),(81,79),(57,76),(45,91),16)[1:]),FUR_LIGHT,body=False)
    f.poly(B(bezier((40,92),(53,86),(71,82),(87,85),14)+
             bezier((87,85),(73,89),(57,94),(45,103),14)[1:]),(72,67,66,255),body=False)
    # Broad tapered locks describe the hanging mane and long side coat.
    for x,y,l in [(53,91,8),(75,88,9),(113,75,12),(132,80,11)]:
        f.poly(B(bezier((x+3,y-3),(x+3,y+1),(x-1,y+l*.7),(x-5,y+l),10)+
                 bezier((x-5,y+l),(x-2,y+l*.4),(x-1,y+1),(x+3,y-3),10)[1:]),FUR_SHADE,body=False)
    f.poly(B(bezier((35,86),(24,77),(21,84),(27,91),12)+[(32,94),(35,91)]),FUR_SHADE)

    # The near hind leg; the near foreleg goes on after the chest.
    hind(B([(54.0, 112.0)])[0], gait, True)

    # The head, on the neck: turned with the body, then by `pitch`. When it
    # rears it keeps its eyes on you.
    neck = B([(146.0, 80.0)])[0]
    # Reared up, the head comes forward over the chest: a raised forepaw
    # then shows behind it.
    neck = (neck[0] + 12.0 * rear, neck[1] + 6.0 * rear)
    pr = angle + pitch + 54.0 * rear

    def Hd(pts: Sequence[Point]) -> List[Point]:
        # Compress the muzzle, not the cranium or the neck mane.
        # This is an orthographic shape adjustment, not a perspective effect.
        return K.turn([(neck[0] + 1.04*(x-.20*max(0.0,x-17.0)), neck[1] + 1.04*y) for x,y in pts],neck[0],neck[1],pr)

    # Thick neck mane, with a few long uneven cheek locks. The large
    # moon-bear ears will be drawn above the skull, not buried in it.
    ruff=bezier((-27,-5),(-30,-18),(-15,-31),(2,-26),14)
    ruff+=bezier((2,-26),(12,-25),(19,-10),(15,9),14)[1:]
    ruff += [(13,15),(8,18),(5,25),(0,22),(-4,29),(-9,24),(-14,27),(-16,21),(-23,23),(-22,15),(-29,17),(-26,8),(-31,9)]
    f.poly(Hd(ruff),FUR)
    f.poly(Hd(bezier((-26,-7),(-25,-20),(-13,-26),(-2,-23),12)+
              bezier((-2,-23),(1,-22),(3,-21),(5,-20),8)[1:]+
              bezier((5,-20),(-9,-18),(-16,-12),(-20,-2),14)[1:]+[(-25,7)]),FUR_LIGHT,body=False)
    f.poly(Hd(bezier((-26,8),(-17,14),(-4,14),(8,18),14)+[(5,25),(0,22),(-4,29),(-9,24),(-14,27),(-16,21),(-23,23)]),FUR_SHADE,body=False)

    # Near swiping arm is layered in front of the chest; the far arm
    # stays behind the ruff.
    paw = None
    # Protract the scapula into the blow. Draw the near arm after
    # the skull so the loaded forepaw is not hidden by the mane.
    arm_root = B([(126.0,98.0)])[0]
    if anim == "attack_side":
        arm_root=(arm_root[0]+[0,5,9,5,0,0][i],arm_root[1]+[0,-1,3,3,0,0][i])

    # The moon: a cream V on the chest, below the throat. Its two arms meet
    # low on the chest; the far arm shows round the front of the chest.
    # Reared up, the chest turns to you and the V stands upright.
    apex = B([(150.0, 106.0)])[0]

    def V(pts: Sequence[Point]) -> List[Point]:
        # Reared, the V sits lower on the chest, under the jaw.
        return [(x - 10.0 * rear * math.cos(math.radians(angle)), y - 10.0 * rear * math.sin(math.radians(angle)))
                for x, y in K.turn(B(pts), apex[0], apex[1], 50.0 * rear)]

    # A crescent with natural fur edges; in a profile most of the far
    # branch is wrapped around the breast rather than a straight emblem.
    # Slightly irregular pale hair edges instead of a flat geometric V.
    crescent=bezier((129,81),(139,84),(145,94),(148,101),13)
    crescent+=bezier((148,101),(153,96),(156,88),(157,82),12)[1:]
    crescent += [(160,86),(160,91),(158,96),(159,98),(155,104),(151,113),(148,115),(145,112),(141,106),(138,98),(134,94),(134,91),(130,87)]
    f.poly(V(crescent),MOON,body=False)
    f.poly(V([(148,101),(154,94),(157,82),(160,86),(159,96),(155,104),(151,113)]),MOON_SHADE,body=False)

    # The near foreleg: on the ground, hanging in front of the chest, or
    # swiping.
    if swipe is None:
        fore(B([(132.0, 108.0)])[0], gait + .25, True)

    # Lower jaw pivots behind the cheek. The gap in front of the hinge
    # is empty; there is no opaque backing behind the teeth.
    hinge=(9.0,7.0)
    jaw_local=bezier((8,5),(17,7),(25,7),(34,5.6),12)+bezier((34,5.6),(35,12),(27,16),(19,16),12)[1:]+[(10,13),(5,9)]
    ja=42*jaw
    f.poly(Hd(K.turn(jaw_local,*hinge,ja)),MUZZLE)
    f.poly(Hd(K.turn(bezier((9,9),(16,13),(27,13),(32,9),12)+[(28,14),(20,16),(11,13)],*hinge,ja)),MUZZLE_SHADE,body=False)
    if jaw>.2:
        f.poly(Hd(K.turn([(27,7),(29,2.2),(31.3,6.7)],*hinge,ja)),TEETH)
    # Round ears with fur-lined cups. The near ear is noticeably larger
    # and farther back on the broad moon-bear head.
    for ex0,ey0,near in [(16,-24,False),(-7,-22,True)]:
        er=10.4 if near else 9.1
        f.poly(Hd(K.ellipse_points(ex0,ey0,er,er*1.05,40)),FUR if near else FUR_SHADE)
        if near:
            f.poly(Hd(K.ellipse_points(ex0+.5,ey0+.4,6.8,6.9,32)),EAR_INSIDE,body=False)
            f.poly(Hd(bezier((ex0-4,ey0-2),(ex0-2,ey0-6),(ex0+4,ey0-6),(ex0+5,ey0-1),10)+[(ex0+3,ey0+2),(ex0-2,ey0+1)]),FUR_SHADE,body=False)
            f.ink(Hd([(ex0-6,ey0-4),(ex0-2,ey0-7),(ex0+3,ey0-6)]),1.3,FUR_LIGHT)
    # A short, broad, slightly convex forehead and blunt nose. The
    # cheek overlaps the mane while the upper lip remains on the skull.
    skull=bezier((-13,-6),(-12,-21),(4,-26),(16,-21),16)
    skull+=bezier((16,-21),(24,-19),(25,-11),(29,-8),12)[1:]
    skull+=bezier((29,-8),(35,-7),(41,-4),(41,0),12)[1:]
    skull+=bezier((41,0),(42,5),(36,8),(29,7),12)[1:]
    skull += [(20,7),(12,9),(5,12),(-2,10),(-10,6)]
    f.poly(Hd(skull),FUR)
    f.poly(Hd(bezier((-10,-8),(-5,-20),(6,-23),(16,-18),12)+[(21,-12),(15,-14),(8,-13),(1,-9),(-4,-7)]),FUR_LIGHT,body=False)
    f.poly(Hd(bezier((-8,2),(-1,-1),(8,3),(14,7),10)+[(8,10),(2,11),(-5,7)]),(72,67,66,255),body=False)
    muzzle=bezier((20,-7),(27,-9),(37,-6),(40,-1),12)+bezier((40,-1),(41,5),(34,8),(27,7),12)[1:]+[(21,4),(19,-1)]
    f.poly(Hd(muzzle),MUZZLE,body=False)
    f.poly(Hd(bezier((21,-5),(26,-7),(33,-5),(36,-2),10)+[(34,1),(29,1),(25,0),(21,2)]),(183,149,110,255),body=False)
    f.poly(Hd([(20,3),(25,4),(31,5.2),(37,4),(35,7),(28,8),(23,7)]),MUZZLE_SHADE,body=False)
    if jaw>.2:
        for x in (30,24): f.poly(Hd([(x,7),(x+1.4,12.0),(x+3.8,7)]),TEETH)
    else:
        f.ink(Hd([(22,6.5),(29,7.6),(36,6)]),1.0,NOSE)
    nx,ny=Hd([(39,-.6)])[0]
    f.poly(Hd(bezier((33,-4),(36,-7),(41,-5),(42,-1),12)+bezier((42,-1),(42,2),(38,3),(35,1),10)[1:]+[(33,0)]),NOSE)
    f.ink(Hd([(35.5,-3.7),(39,-3.2)]),1.05,FUR_LIGHT)
    f.ink(Hd([(36,1),(35.1,3),(35.3,4.3)]),.95,MUZZLE_SHADE)
    ex,ey=17.0,-9.7
    if eyes=='shut':
        f.ink(Hd([(ex-3.2,ey),(ex,ey+.9),(ex+3.1,ey-.2)]),1.2,NOSE)
    else:
        r={'open':2.2,'wide':2.9,'narrow':1.3}[eyes]
        f.poly(Hd(bezier((ex-4,ey),(ex-2,ey-r-1),(ex+2,ey-r-1),(ex+4,ey),10)+bezier((ex+4,ey),(ex+2,ey+r),(ex-2,ey+r),(ex-4,ey),10)[1:]),NOSE,body=False)
        f.poly(Hd(K.ellipse_points(ex+.55,ey,2.4,r,(24))), (177,121,62,255),body=False)
        f.dot(*Hd([(ex+1.1,ey)])[0],1.22,EYE)
        f.dot(*Hd([(ex+.25,ey-.6)])[0],.65,TEETH)
        f.ink(Hd([(ex-4.5,ey-r-1),(ex-.5,ey-r-1.8),(ex+3.8,ey-r+.2)]),1.35,FUR_SHADE)

    if swipe is not None:
        paw = swiping(arm_root, swipe)
    if sniff > 0.3:
        # The bear sniffs: short lines of air at its nose.
        for k in range(2):
            y = ny - 2.0 + k * 4.0
            f.ink([(nx + 5.0, y), (nx + 9.0 + 2.0 * sniff, y - 1.0)], 1.1, K.alpha(K.WHITE, 0.7 * sniff))
    if jaw > 0.5 and anim == "windup":
        # The roar: lines out of the open mouth.
        mx, my = Hd([(36.0, 12.0)])[0]
        for k in range(3):
            a = math.radians(-30.0 + k * 30.0)
            f.ink([(mx + math.cos(a) * 8.0, my + math.sin(a) * 8.0), (mx + math.cos(a) * (8.0 + 8.0 * jaw), my + math.sin(a) * (8.0 + 8.0 * jaw))],
                  1.6, K.alpha(K.WHITE, jaw))
    if paw is not None and trail > 0.05:
        # The swipe: three pale arcs behind the claws.
        root = arm_root
        a1 = math.radians(swipe)
        for k in range(3):
            r = math.hypot(paw[0]-root[0],paw[1]-root[1]) + 8.0 + k*3.0
            arc = [(root[0] + math.cos(a1 - s * 0.9 * trail) * r, root[1] + math.sin(a1 - s * 0.9 * trail) * r) for s in (0.0, 0.25, 0.5, 0.75, 1.0)]
            f.glow_line(arc, 1.6, K.alpha(K.WHITE, 0.85 * trail * (1.0 - 0.2 * k)))
    if anim == "attack_side" and i >= 4:
        H.dust(f, B([(140.0, 0.0)])[0][0], GROUND - 2.0, 0.8 if i == 4 else 0.4, f"abb:land:{i}", spread=1.4, colour=DUST)
    if anim == "death" and t > 0.3:
        H.dust(f, 96.0, GROUND - 2.0, min(1.0, (t - 0.3) * 2.0), f"abb:death:{i}", spread=2.4, colour=DUST)
    out = f.finish(outline=H.SEPIA_INK, width=1.7, fade=fade)
    if alarm:
        # The "!" is drawn on a frame of its own, at full size.
        g = K.Frame(FRAME_SIZE)
        ax, ay = Hd([(8.0, -36.0)])[0]
        ax = PIVOT[0] + (ax - PIVOT[0]) * SIZE
        ay = PIVOT[1] + (ay - PIVOT[1]) * SIZE
        H.alarm_mark(g, min(FRAME_SIZE[0] - MARGIN - 4.0, ax), max(MARGIN + 11.0, ay))
        out.alpha_composite(g.finish(outline=H.SEPIA_INK, width=1.4))
    return out


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
