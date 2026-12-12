"""The Tanuki of the History dimension: the raccoon dog of the Heian gardens.

The tanuki (Nyctereutes viverrinus) is the raccoon dog of Japan. It is a
wild dog, not a raccoon. It is round and low, with thick grey-brown fur, a
black mask round the eyes, dark legs, a dark band over the shoulders and a
bushy tail with a dark tip. It lives at the edges of woods and towns, and
it came into the gardens of Heian-kyo.

At rest it stands on all fours and breathes slowly in its thick coat. It
trots with staggered diagonal footfalls and a lagging tail. When it
sees you it lifts its head and puts its ears up. Its windup is a puff: its
fur stands out, its tail grows bushy and it rocks back. Its strike is a
bowl: it tucks its head down and rushes at you like a round ball of fur,
bumps into you and bounces back. A hit makes it shut its eyes and flinch;
at its death it buckles onto its side and fades.

The frame is 160 by 96 px: the body box is 48 by 32 world units, and the
tanuki faces right.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from ...authoring.rig import smooth_track
from ...authoring.surface_gait import Gait

from . import _art_cast_kit as K
from . import _history_africa_kit as H
from . import _history_europe_kit as E
from . import _stage_kit as S
from ...core.curves import bezier

TARGET_NAME = "tanuki"
FRAME_SIZE = (160, 96)
BOWL_FRAMES = 16
BOWL_CONTACT = (6, 7)
BOWL_KEYS = (0, 4, 5, 7, 8, 11, 15)
ROWS = [('attack_side', BOWL_FRAMES, 80) if row == 'attack_side' else (row, count, ms)
        for row, count, ms in K.ENEMY_ROWS if row != 'windup']
WALK = Gait(19.0, 0.5, 7.2, swing="cosine")
#: Nothing is drawn nearer the edge of the frame than this.
MARGIN = 6.0
GROUND = 88.0
#: The tanuki is drawn in design units and made larger about this point on
#: the ground, so that it fills its body box.
SIZE = 1.0
PIVOT = (80.0, GROUND)

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Tanuki", "Quadruped", "Standard", "Light", "Walk", ["raccoon_dog", "tanuki", "puff", "bowl"],
    "The tanuki (the Japanese raccoon dog) of the History dimension's Heian room: round and low, with thick grey-brown "
    "fur, a black mask round the eyes, dark legs and a bushy tail. It waddles, puffs up its fur and rocks back, then "
    "makes a short low bound, then brakes and puts its feet back under its body.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "heian"]

Point = Tuple[float, float]

FUR = (150, 133, 108, 255)
FUR_SHADE = (100, 86, 72, 255)
FUR_LIGHT = (196, 178, 149, 255)
FUR_DARK = (75, 64, 55, 255)
MASK = (51, 43, 39, 255)
LEG = (58, 46, 40, 255)
CHEEK = (224, 211, 184, 255)
NOSE = (30, 22, 20, 255)
EYE = (250, 236, 200, 255)
PUPIL = (40, 26, 18, 255)
DUST = (196, 176, 140, 255)
#: The length of a leg from the body to the ground.
LEG_LEN = 16.7


def _brush(f: K.Frame, root: Point, middle: Point, tip: Point, width: float) -> None:
    """Dense tanuki tail: one tapered, dark-tipped brush, not a raccoon tail."""
    # The tail is broad near its base, softly tapered and ragged at the
    # end. The dark tips of the guard hairs do not form raccoon rings.
    dx,dy=tip[0]-root[0],tip[1]-root[1]
    norm=math.hypot(dx,dy) or 1.0
    nx,ny=-dy/norm,dx/norm
    def P(p,w): return (p[0]+nx*w,p[1]+ny*w)
    w=width*.59
    upper=bezier(P(root,w*.42),P(middle,w*1.25),P(tip,w*.85),P(tip,w*.18),18)
    lower=bezier(P(tip,-w*.10),P(tip,-w*.72),P(middle,-w*1.3),P(root,-w*.43),18)
    end=[(tip[0]+dx*.06,tip[1]+dy*.06),P(tip,-w*.10)]
    # Short, irregular fur locks at the lower edge. They follow the
    # animated tail instead of being separate floating tufts.
    k=7
    point=lower[k]
    lower[k:k+1]=[(point[0]-nx*w*.08,point[1]-ny*w*.08),
                  (point[0]+dx*.04-nx*w*.15,point[1]+dy*.04-ny*w*.15),point]
    f.poly(upper+end+lower[1:],FUR)
    f.poly(upper[11:]+end+lower[1:9]+bezier(lower[8],P(middle,-w*.15),P(tip,w*.2),upper[11],10)[1:],FUR_DARK,body=False)
    f.poly(bezier(P(root,-w*.18),P(middle,-w*.92),P(middle,-w*.54),P(tip,-w*.16),14)+
           bezier(P(tip,-w*.16),P(middle,-w*.12),P(middle,-w*.30),P(root,w*.17),14)[1:],FUR_LIGHT,body=False)
    f.poly(bezier(P(root,w*.30),P(middle,w*.85),P(tip,w*.44),P(tip,w*.12),14)+[P(middle,w*.36)],FUR_SHADE,body=False)


def _render_frame(anim: str, i: int, n: int, *, sample_attack: bool = False):
    t = K.phase(i, n, anim in K.LOOPS)
    cyc = math.tau * t
    f = K.ScaledFrame(FRAME_SIZE, SIZE, PIVOT)

    # The pose. `puff` makes the fur stand out; `tuck` lowers the head for
    # the bowl; `air` lifts the whole tanuki; `lie` 1 is on its back.
    dx, air, tilt, bob, breathe = 0.0, 0.0, 0.0, 0.0, 0.0
    puff, tuck, squash, lie, head_up, ears_back = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    eyes, mouth, fade, alarm, walk_ph, tail_lift = "open", 0.0, 1.0, False, None, 0.0
    if anim == "idle":
        # It stands and breathes slowly; its tail sways.
        breathe = math.sin(cyc)
        tail_lift = 0.15 * math.sin(cyc + 1.0)
        head_up = 0.15 * math.sin(cyc - 0.6)
        eyes = "shut" if i == 4 else "open"
    elif anim == "walk":
        # A compact, short-legged trot. The spine compresses as diagonal
        # pairs pass under it; its head and heavy tail lag that bounce.
        walk_ph = t
        tilt = 4.0 * math.sin(cyc * 2.0)
        bob = -1.8 + 1.8 * math.cos(cyc * 2.0)
        squash = .12 + .12 * math.cos(cyc * 2.0)
        head_up = -.22 * math.sin(cyc * 2.0 - .55)
        tail_lift = .25 * math.sin(cyc * 2.0 - 1.1)
    elif anim == "notice":
        # It lifts its head and puts its ears up; the fur stirs.
        k = math.sin(math.pi * min(1.0, t * 1.3))
        head_up, puff, eyes, alarm, tail_lift = 1.45 * k, 0.22 * k, "wide", True, 0.55 * k
    elif anim == "attack_side":
        rest = (0, 0, 0, 0, 0, 0, 0, 0)
        poses = [rest, (-5, 0, .45, .55, .90, 7, .75, .85),
                 (0, 0, .20, -.30, .50, -7, .80, -.30),
                 (9, 3, .18, -.65, .20, -3, 1, -.15),
                 (10, 0, .80, .45, .40, 8, 1, .65),
                 (1, 0, .22, .12, .20, -4, .50, .50), rest]
        dx, air, tuck, squash, puff, tilt, ears_back, tail_lift = (
            smooth_track(i, list(zip(BOWL_KEYS, values))) for values in zip(*poses))
        eyes = "shut" if i == 8 else "narrow" if i < 12 else "open"
        mouth = smooth_track(i, list(zip(BOWL_KEYS, (0, .22, .25, .42, .15, .12, 0))))
    elif anim == "hit":
        k = math.sin(math.pi * (i + 1) / (n + 1))
        dx, eyes, ears_back, tilt, squash, mouth = -7.0 * k, "shut", k, -6.0 * k, 0.5 * k, 0.4 * k
    elif anim == "death":
        # It buckles onto its side, then fades.
        lie = min(1.0, t / 0.75)
        lie = lie * lie * (3.0 - 2.0 * lie)
        eyes = "shut"
        fade = 1.0 - max(0.0, t - 0.7) / 0.3

    # The body: a round barrel of fur.
    rx = 25.0 + 2.0 * puff - 6.5 * squash + 4.0 * lie
    ry = 19.3 + 0.5 * breathe + 2.5 * puff + 2.8 * squash - 6.0 * lie
    leg_len = LEG_LEN - 3.5*tuck - 2.0*max(0.0,squash)
    cx = 66.0 + dx
    cy = GROUND - leg_len - ry * 0.75 - air + bob
    cy = cy + (GROUND - ry - 2.0 - cy) * lie
    ang = tilt + 4.0 * tuck - 8.0 * lie
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def B(x: float, y: float) -> Point:
        """A point on the body, in the frame of the turned body."""
        return cx + x * ca - y * sa, cy + x * sa + y * ca

    hx, hy = B(rx*.92 + 4.0 - 4.0*tuck, -ry*.38 - 6.0*head_up + 7.0*tuck)
    hy = hy + (GROUND - 13.0 - hy) * lie
    hx = hx + 3.0 * lie
    hturn = .65*ang + 7.0*tuck - 13.0*head_up + 18.0*lie - 5.0*ears_back

    def Hd(*p: Point) -> List[Point]:
        return K.turn([(hx + x, hy + y) for x, y in p], hx, hy, hturn)

    if sample_attack:
        cheek = Hd((-6, -8), (5, -12), (14, -4), (22, 0), (21, 5), (8, 10), (-7, 9))
        return [f.at(*point) for point in cheek]

    def leg(fore: bool, near: bool) -> None:
        colour = (69,55,46,255) if near else K.shade(LEG,0.76)
        bx = (rx * 0.59 if fore else -rx * 0.57) + (0.0 if near else (-7.5 if fore else 7.5))
        # Anatomical hip/shoulder roots follow the deforming trunk, but
        # the feet have independent tracks and fixed-length bone pairs.
        root = B(bx, ry * .48)
        rest_x = (88.0 if fore else 46.0) + (0.0 if near else (-7.5 if fore else 7.5))
        rest_y = GROUND - (2.3 if near else 4.4)
        fx, fy, paw_angle = rest_x, rest_y, 0.0
        if walk_ph is not None:
            ph = walk_ph + (0.0 if fore == near else .5) + (.10 if fore else 0.0)
            sx, walk_lift = WALK.foot_offset(ph)
            fx, fy = fx+sx, fy-walk_lift
            if walk_lift > .2: paw_angle = 34.0*math.sin(math.tau*(ph-.5))
        elif anim == "attack_side":
            rest_foot = (88, 86, 0) if fore else (46, 86, 0)
            if fore:
                keys = [rest_foot, (79,86,0), (87,78,-24), (111,75,-12),
                        (105,86,0), (91,86,0), rest_foot]
            else:
                keys = [rest_foot, (46,86,0), (39,86,24), (49,79,24),
                        (60,81,8), (49,86,0), rest_foot]
            fx, fy, paw_angle = (
                smooth_track(i, list(zip(BOWL_KEYS, values))) for values in zip(*keys))
            if not near:
                fx += -7.5 if fore else 7.5
                fy -= 2 + smooth_track(i, [(4, 0), (5, 3), (7, 3), (10, 0)])
        elif anim == "hit":
            fx += -2.0 if fore else -5.0
        if lie:
            fx += (15.0 if fore else 15.0) * lie
            fy -= (4.0 if fore else 7.0) * lie
            paw_angle = (-35 if fore else -18) * lie
        # The collapsing animal folds the forearm alongside the chest;
        # the elbow must not project through the support surface.
        bend = -1.0 if lie > .3 else (1.0 if fore else -1.0)
        mid, foot = S.joint(root,(fx,fy),12.0 if fore else 13.0,11.5,bend)
        # Short, furry legs with a genuine hock and a narrow wrist.
        # The proximal dark fur fades into the long tan coat on the rump.
        E.taper(f,[root,mid,foot],10.3 if fore else 14.0,5.3,colour)
        if near:
            f.ink(E.smooth([(root[0]-2.4,root[1]+2),(mid[0]-2.0,mid[1]+1),(foot[0]-1.5,foot[1]-1)]),.85,FUR_DARK)
            f.poly(bezier((root[0]-4,root[1]),(root[0]-4,root[1]+3),(mid[0]-4,mid[1]+1),(mid[0]-2,mid[1]+1),9)+[(root[0]+1,root[1]+1)],FUR_SHADE,body=False)
        px,py=foot
        direction=paw_angle
        paw=K.turn([(px-2.5,py-1.8),(px+1,py-2.4),(px+4,py-1.4),(px+5,py+.6),(px+3.5,py+2.2),(px-2.8,py+2.2)],px,py,direction)
        f.poly(E.smooth(paw+[paw[0]]),colour)
        if near:
            f.poly(K.turn([(px-1.7,py-1.1),(px+1.2,py-1.5),(px+3.9,py-.3),(px+1.8,py+.4),(px-.9,py+.15)],px,py,direction),FUR_DARK,body=False)
        f.ink(K.turn([(px+2.1,py+.2),(px+2.7,py+1.7)],px,py,direction),.65,FUR_SHADE)
        f.ink(K.turn([(px+3.7,py-.2),(px+4.1,py+1.2)],px,py,direction),.55,FUR_SHADE)

    leg(True, False)
    leg(False, False)

    # The tail: a thick brush with a dark tip that hangs out and down
    # behind. It rises when the tanuki puffs up.
    tr = B(-rx * 0.8, -ry * 0.25)
    t_ang = math.radians(182.0 + 40.0 * tail_lift - 12.0 * lie + ang)
    t_len = 28.0 + 3.0 * puff
    t_mid = (tr[0] + t_len * 0.5 * math.cos(t_ang), tr[1] + t_len * 0.5 * math.sin(t_ang) + 1.0)
    t_tip = (tr[0] + t_len * math.cos(t_ang - 0.2), tr[1] + t_len * math.sin(t_ang - 0.2) + 5.0)
    t_tip = (max(MARGIN + 8.0, t_tip[0]), min(GROUND - 8.0, t_tip[1]))
    t_w = 17.0 + 5.0 * puff
    _brush(f,tr,t_mid,t_tip,t_w)

    # The compact raccoon dog has a domed rump, sloping shoulders and
    # shaggy skirts over the short legs. Fur points are fixed to the coat.
    def coat(points, colour, body=True):
        f.poly([B(x*rx,y*ry) for x,y in points],colour,body)

    contour=bezier((-1,.15),(-1.06,-.35),(-.89,-.87),(-.46,-.98),14)
    contour+=bezier((-.46,-.98),(-.05,-1.12),(.50,-.92),(.76,-.67),14)[1:]
    contour+=bezier((.76,-.67),(1.09,-.36),(1.11,.18),(.82,.51),12)[1:]
    # Small swept locks form the ventral silhouette, rather than teeth
    # evenly distributed around a geometric barrel.
    contour += [(.78,.66),(.62,.67),(.49,.88),(.39,.74),(.19,.93),(.05,.78),(-.14,.90),(-.28,.79),(-.49,.84)]
    contour+=bezier((-.49,.84),(-.77,.75),(-.99,.43),(-1,.15),12)[1:]
    if puff:
        contour=[(x*(1+.03*puff), y*(1+.06*puff)) for x,y in contour]
    coat(contour,FUR)
    # Dark shoulder cape and underside in rounded, interlocking masses.
    coat(bezier((-.96,.13),(-.60,.49),(.13,.59),(.79,.23),14)+[(.73,.51),(.62,.66),(.49,.88),(.39,.74),(.19,.93),(.05,.78),(-.14,.90),(-.28,.79),(-.49,.84),(-.77,.63)],FUR_SHADE,False)
    coat(bezier((.31,-.88),(.63,-.84),(.88,-.53),(.99,-.19),14)+bezier((.99,-.19),(1.02,.17),(.80,.53),(.49,.75),12)[1:]+[(.42,.58),(.28,.64),(.38,.39),(.20,.40),(.31,.16),(.25,-.08),(.34,-.37)],FUR_DARK,False)
    # The dark-backed raccoon dog has buff tips to its guard hairs, with
    # diffuse, irregular transitions down the flanks.
    coat(bezier((-.94,-.25),(-.82,-.8),(-.37,-1.0),(.16,-.94),14)+
         bezier((.16,-.94),(.37,-.9),(.37,-.82),(.26,-.79),8)[1:]+
         bezier((.26,-.79),(.0,-.79),(-.50,-.64),(-.81,-.31),14)[1:],FUR_LIGHT,False)
    coat(bezier((-.76,-.65),(-.40,-.96),(.08,-.92),(.42,-.76),14)+
         bezier((.42,-.76),(.04,-.77),(-.28,-.71),(-.58,-.61),14)[1:],FUR_DARK,False)
    coat(bezier((-.85,-.16),(-.51,-.54),(-.08,-.52),(.19,-.43),14)+
         bezier((.19,-.43),(-.15,-.32),(-.33,-.19),(-.69,.03),14)[1:],(177,157,127,255),False)
    for x,y in [(-.67,.10),(-.37,.05),(-.10,.20),(.10,-.40)]:
        coat(bezier((x+.12,y-.07),(x+.06,y+.06),(x-.06,y+.18),(x-.12,y+.23),8)+
             bezier((x-.12,y+.23),(x-.06,y+.07),(x+.03,y-.03),(x+.12,y-.07),8)[1:],FUR_SHADE,False)

    leg(True, True)
    leg(False, True)

    # Rounded ears are partly buried in the dense coat. The far ear sits
    # slightly forward; the near ear is a cup with a fur-lined inner rim.
    def C(points,colour,body=True):
        f.poly(Hd(*points),colour,body)
    for ex0,near in [(3,False),(-5,True)]:
        back=4.0*ears_back
        ear=bezier((ex0-4,-8),(ex0-8-back,-13),(ex0-4-back,-19),(ex0+.8-back,-17),12)
        ear+=bezier((ex0+.8-back,-17),(ex0+5,-16),(ex0+6,-10),(ex0+3,-7.5),12)[1:]
        C(ear,FUR_DARK if near else K.shade(FUR_DARK,.75))
        if near:
            C(bezier((ex0-3,-10),(ex0-5-back,-14),(ex0-2-back,-16),(ex0+1-back,-14),9)+[(ex0+2,-11),(ex0+.3,-9)],FUR_SHADE,False)
            C([(ex0-3,-9),(ex0-2,-12),(ex0-1,-10),(ex0+1,-12),(ex0+1,-8)],FUR_LIGHT,False)
    # A wide forehead transitions to a short, tapered black nose. Swept
    # cheek fur is characteristic of the tanuki, not raccoon stripes.
    head=bezier((-15,0),(-14,-9),(-7,-14),(4,-12),14)
    head+=bezier((4,-12),(11,-11),(12,-5),(14,-2.1),12)[1:]
    head+=bezier((14,-2.1),(17,-1.2),(21,.2),(20.7,3.0),10)[1:]
    head+=bezier((20.7,3),(18.5,4.6),(12,4.4),(8,5),10)[1:]
    head += [(4,7),(1,10),(-2,8),(-5,10),(-8,6),(-10,7),(-12,4),(-15,5)]
    C(head,FUR)
    C(bezier((-12,-4),(-9,-10),(-2,-12),(5,-9),12)+[(9,-5),(4,-6),(0,-5),(-4,-3),(-6,-4),(-9,0)],FUR_LIGHT,False)
    C(bezier((-13,2),(-6,1),(-3,4),(3,2),10)+[(7,-1),(12,-1.3),(17,-.1),(20.7,3),(17.8,4.1),(12,4.5),(8,5),(4,7),(1,10),(-2,8),(-5,10),(-8,6),(-10,7),(-12,4)],CHEEK)
    C([(-12,3),(-7,4),(-4,6),(-1,7),(3,6),(6,6),(2,8),(1,10),(-2,8),(-5,10),(-8,6),(-10,7)],FUR_LIGHT,False)
    # A nearly oval dark patch runs back from the eye and down the cheek.
    # The cream eyebrow above it is part of the head's facial structure.
    mask=bezier((-7,-2),(-4,-7),(3,-8),(10,-3.6),14)
    mask+=bezier((10,-3.6),(11,-.8),(6,4),(0,5.8),12)[1:]
    mask += [(-2,4.2),(-5,5),(-5,2),(-7,1)]
    C(mask,MASK,False)
    C(bezier((-1,-7),(3,-10),(6,-9),(9,-5),10)+[(5,-6.5),(2,-6.0)],CHEEK,False)
    # Soft curved muzzle planes; the upper lip remains in the upper head.
    C(bezier((8,-1),(12,-2),(17,-.3),(20.4,1.8),10)+[(17.1,2.8),(13.6,2.6),(10.8,3.8),(8.5,3.2)],FUR_LIGHT,False)
    C(bezier((17.5,-.7),(19,-1.3),(21.8,-.1),(22,1.9),10)+[(20.4,3.3),(18.1,2.6),(17.3,1.0)],NOSE)
    f.ink(Hd((18.4,.2),(20.4,.2)),.75,(109,94,80,255))
    ex,ey=5.6,-2.5
    if eyes=='shut':
        f.ink(Hd((ex-2.1,ey),(ex,ey+.55),(ex+2.1,ey-.25)),.9,FUR_LIGHT)
    else:
        r={'open':1.85,'wide':2.3,'narrow':1.0}[eyes]
        C(bezier((ex-2.8,ey),(ex-1.4,ey-r-.8),(ex+1.3,ey-r-.65),(ex+2.8,ey),10)+bezier((ex+2.8,ey),(ex+1.2,ey+r),(ex-1.4,ey+r),(ex-2.8,ey),10)[1:],NOSE,False)
        f.ellipse(*Hd((ex+.3,ey))[0],1.9,r*.90,(181,126,67,255),body=False)
        f.ellipse(*Hd((ex+.65,ey))[0],1.18,r*.78,PUPIL,body=False)
        f.dot(*Hd((ex+.2,ey-.55))[0],.55,EYE)
        f.ink(Hd((ex-2.9,ey-r),(ex-.3,ey-r-.65),(ex+2.7,ey-r+.2)),.85,MASK)
    # The lower jaw is a separate solid shape, with an open alpha gap.
    hinge=(6.8,4.2)
    jaw=bezier(hinge,(11,4.7),(17,4.4),(19,3.9),10)+bezier((19,3.9),(18.4,6.4),(11,7.2),(7,6.6),10)[1:]+[(5.5,5.8)]
    C(K.turn(jaw,*hinge,46*mouth),CHEEK)
    C(K.turn([(7.0,5.4),(11,6.4),(16.1,5.8),(13.5,7.0),(8.0,6.9)],*hinge,46*mouth),FUR_LIGHT,False)
    if mouth>.25:
        C([(14.4,4.5),(15.9,4.4),(15.0,6.4)],EYE)
    else:
        f.ink(Hd((10.6,4.6),(15.7,4.5),(19.0,3.5)),.8,FUR_DARK)
    for x,y in [(13.1,1.6),(15.0,2.3),(12.2,3.0)]:
        f.dot(*Hd((x,y))[0],.43,FUR_SHADE)
    for k in (-1,1):
        f.ink(Hd((13.6,3.0),(19.7,3.0+k*2.0)),.45,FUR_DARK)

    if walk_ph is not None and walk_ph % 0.5 < 0.12:
        H.dust(f, cx - 4.0, GROUND - 1.0, 0.3, f"tan:walk:{i}", spread=0.6, colour=DUST)
    if anim == "attack_side":
        if i in BOWL_CONTACT:
            for y in (-4, 5):
                f.ink(Hd((23, y), (29, y*1.3)), 1.15, K.alpha(K.WHITE, .78))
        if i in (5, 8, 9):
            H.dust(f, cx, GROUND - 1.0, .48, f"tan:bowl:{i}", spread=.75, colour=DUST)
    if anim == "death" and 0.2 < t < 0.8:
        H.dust(f, cx, GROUND - 1.0, min(1.0, (t - 0.2) * 2.5), f"tan:death:{i}", spread=1.4, colour=DUST)
    if alarm:
        H.alarm_mark(f, min(FRAME_SIZE[0] - MARGIN - 4.0, hx + 2.0), max(MARGIN + 11.0, hy - 28.0))
    return f.finish(outline=H.SEPIA_INK, width=1.5, fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    frames = [{'poly': []} for _ in range(BOWL_FRAMES)]
    for i in BOWL_CONTACT:
        frames[i]['poly'] = _render_frame('attack_side', i, BOWL_FRAMES, sample_attack=True)
    xs, ys = zip(*(point for frame in frames for point in frame['poly']))
    shape = {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                      (max(xs), max(ys)), (min(xs), max(ys))]}
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE,
                           ACTOR_METADATA, out_dir, attack_hitboxes={'attack_side': shape}, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
