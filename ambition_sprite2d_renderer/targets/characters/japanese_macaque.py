"""The Japanese Macaque of the History dimension: the snow monkey of the Jomon woods.

The Japanese macaque (Macaca fuscata) lives farther north than any other
monkey: in the snowy woods of Honshu, where the Jomon people lived. Its fur
is thick and grey-brown, with a hood of fur round its face. Its face is bare
and red, and so is its rump. Its tail is short. It walks and runs on all
fours, and it is quick and bold.

At rest it sits hunched in its thick fur and looks round. It walks on all
fours with alternating support. When it sees you it sits up, raises its
brows and opens its mouth (a macaque's threat). Its windup is a crouch: low, the rump up, the teeth
bared. It drives low and reaches with its hands, then gathers its feet.
A hit makes it shut its eyes and duck. At its death it slumps
forward and fades.

The frame is 128 by 112 px: the body box is 40 by 40 world units, and the
macaque faces right.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple
from types import SimpleNamespace
from functools import lru_cache

from PIL import Image, ImageOps, ImageFilter

from ...authoring.surface_gait import Gait

from . import _art_cast_kit as K
from . import _history_africa_kit as H
from . import _history_europe_kit as E
from ...core.curves import bezier
from . import _stage_kit as S
from ._primate_anatomy import (paint_macaque_body, paint_macaque_head,
                              paint_primate_hand, paint_primate_foot, FUR, FUR_SHADE,
                              FUR_LIGHT, FACE, FACE_SHADE, PALM, DUST)

TARGET_NAME = "japanese_macaque"
FRAME_SIZE = (128, 112)
ROWS = K.ENEMY_ROWS + [("turnaround", 5, 90)]
HIND_WALK = Gait(21.0, 0.5, 9.0, swing="cosine")
FORE_WALK = Gait(24.0, 0.5, 10.0, swing="cosine")
#: Nothing is drawn nearer the edge of the frame than this.
MARGIN = 6.0
GROUND = 104.0
#: The macaque is drawn in design units and made larger about this point
#: on the ground, so that it fills its body box.
SIZE = 1.3
PIVOT = (52.0, GROUND)
LOW_REACH = [
    (-5, 0, 12, .9, -8, 0),
    (-1, 5, -11, 0, 4, 0),
    (3, 5, -1, .14, -5, .68),
    (6, 3, 12, .34, -12, .5),
    (8, 0, 8, .55, -11, .33),
    (4, 0, 1, .10, 0, .1),
]
CONTACT_FRAME = 2

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Japanese Macaque", "Quadruped", "Standard", "Light", "Walk", ["monkey", "macaque", "reach", "grab"],
    "The Japanese macaque (the snow monkey) of the History dimension's Jomon room: thick grey-brown fur, a bare red face "
    "and a red rump, and a short tail. It walks on all fours, crouches with its teeth bare, and reaches low.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "jomon"]
ACTOR_METADATA["animation_bindings"]["locomotion.turnaround"] = {"animation": "turnaround", "events": []}

Point = Tuple[float, float]

#: The length of the back from the hips to the shoulders, and of each bone
#: of a limb.
BACK = 24.0
ARM = 14.5
LEG = 14.0


def _shoulder(dx, up, crouch, air, tilt, slump, extended):
    hip = (46.0 + dx + 4.0 * up, 81.0 + 10.0 * up + 4.0 * crouch - air + 9.0 * slump)
    theta = math.radians(-6.0 - 76.0 * up + tilt + 13.0 * slump)
    back = BACK + (2.0 if extended else 0.0) - 2.0 * crouch
    return hip, (hip[0] + back * math.cos(theta), hip[1] + back * math.sin(theta) - 4.5*crouch - 5.5*slump)


def _reach_target(i, near):
    x, y = [(74,100), (80,84), (99,79), (91,88), (89,100), (80,102)][i]
    if not near:
        x += [-7,-9,-10,-4,-12,-7][i]
        y += [-2,6,6,8,-3,-2][i]
    return x, y


def _arm_chain(shoulder, target, near, crouch):
    root = (shoulder[0] + (1.0 if near else -2.0), shoulder[1] + 3.0)
    elbow, hand = S.joint(root, target, ARM, ARM, 1.0)
    if crouch and elbow[1] > GROUND - 5.5:
        elbow, hand = S.joint(root, target, ARM, ARM, -1.0)
    return root, elbow, hand


def _reach_hitbox():
    dx, air, tilt, crouch, _, _ = LOW_REACH[CONTACT_FRAME]
    _, shoulder = _shoulder(dx, 0.0, crouch, air, tilt, 0.0, True)
    _, elbow, hand = _arm_chain(shoulder, _reach_target(CONTACT_FRAME, True), True, False)
    x, y = hand
    angle = math.degrees(math.atan2(y - elbow[1], x - elbow[0]))
    points = [(x-4, y-3), (x+4, y-4), (x+6, y), (x+3, y+4), (x-4, y+3)]
    frame = K.ScaledFrame(FRAME_SIZE, SIZE, PIVOT)
    poly = [frame.at(px, py) for px, py in K.turn(points, x, y, angle)]
    return {"poly": poly, "frames": [{"poly": poly if i == CONTACT_FRAME else []} for i in range(len(LOW_REACH))]}


@lru_cache(maxsize=1)
def _yaw_art():
    from . import _primate_family as family
    # Use the same yaw painters and anatomy as the other primates, with
    # the snow monkey's original palette and short-tail profile. The
    # established side frames stay in their native 128 x 112 layout.
    module = SimpleNamespace(TARGET_NAME='japanese_macaque_yaw',
                             FRAME_SIZE=family.FRAME_SIZE, GROUND=family.GROUND,
                             BODY_BOX=(107,100,229,217))
    return family.PrimateArt(family.JAPANESE,module)


def _turnaround_frame(i: int):
    # The existing side pose is the reference for scale and floor height.
    side = _render_frame('idle',0,K.ENEMY_ROWS[0][1])
    if i==0:
        return ImageOps.mirror(side)
    if i==4:
        return side
    art=_yaw_art()
    # One scale for both new views, based on the same reference pose.
    reference=art.render_frame('turnaround',4,5)
    box=side.getbbox()
    ref=reference.getbbox()
    scale=(box[3]-box[1])/(ref[3]-ref[1])
    view=art.render_frame('turnaround',2 if i==2 else 3,5)
    # Preserve the central turn axis and the existing visible ground row.
    # Translate uniformly, never independently stretch either dimension.
    size=tuple(round(v*scale) for v in view.size)
    view=view.resize(size,Image.Resampling.LANCZOS)
    # Match the original global silhouette outline at the smaller scale.
    rim=Image.new('RGBA',size,H.SEPIA_INK)
    rim.putalpha(view.getchannel('A').filter(ImageFilter.MaxFilter(3)))
    rim.alpha_composite(view)
    view=rim
    frame=Image.new('RGBA',FRAME_SIZE)
    y=box[3]-view.getbbox()[3]
    frame.alpha_composite(view,(round((FRAME_SIZE[0]-size[0])/2),y))
    return ImageOps.mirror(frame) if i==1 else frame


def _render_frame(anim: str, i: int, n: int):
    if anim=='turnaround':
        return _turnaround_frame(i)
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
        dx, air, tilt, crouch, head_turn, grab = LOW_REACH[i]
        mouth, eyes = [.5,.75,.7,.35,.15,.05][i], "narrow"
    elif anim == "hit":
        dx, up, crouch, tilt, head_turn = [(-3,.1,.2,-10,-17),(-8,.22,.35,-7,-24),(-2,.05,.15,3,-3)][i]
        eyes, mouth = "shut", .35
    elif anim == "death":
        slump = [0, .25, .55, .83, 1, 1][i]
        head_turn, eyes = 23.0*slump, "shut"
        fade = 1.0 - max(0.0, t - 0.75) / 0.25

    # The body: the hips, and the shoulders on the angle of the back.
    hip, sh = _shoulder(dx, up, crouch, air, tilt, slump, anim == "attack_side" and i in (1, 2))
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
            fx, fy = [(43,102),(34,99),(35,92),(49,97),(57,102),(53,102)][i]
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
        # Long primate toes, not a dog paw. The first toe splays inward.
        toe_angle = 0.0
        if anim == "attack_side" and i in (1,2,3):
            toe_angle = [0, 48, 23, -28, 0, 0][i] + (8 if not near else 0)
        elif walk_phase is not None and fy < GROUND - 5:
            toe_angle = 22.0 * math.sin(math.tau*(walk_phase + (0 if near else .5)))
        paint_primate_foot(f, foot, toe_angle, near)

    def arm(near: bool) -> None:
        colour = (166, 153, 138, 255) if near else FUR_SHADE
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
            hx, hy = _reach_target(i, near)
        elif crouch:
            hx = 74.0 - (7.0 if not near else 0.0)
            hy -= 2.0
        if slump:
            hx = 79.0 + 15.0*slump - (6.0 if not near else 0.0)
            hy -= 2.0*slump
        # The elbows fold back in support, but in a deep crouch the
        # upper arm rotates outward rather than penetrating the ground.
        root, elbow, hand = _arm_chain(sh, (hx, hy), near, crouch > .5 or slump > .25)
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
        paint_primate_hand(f, hand, a, grab, near)

    leg(False)
    arm(False)

    # The tail: short and thick, up and back from the hips.
    root = (hip[0] - 9.0 * ax + ay * 4.0, hip[1] - 9.0 * ay - ax * 4.0)
    tail_ang = math.radians(math.degrees(theta) + 200.0 + 40.0 * up + 30.0 * slump + 3.0 * air)
    tip = (root[0] + 4.7 * math.cos(tail_ang), root[1] + 4.7 * math.sin(tail_ang))
    # A short rounded furred stump, rather than a rigid stick.
    E.taper(f,[root,tip],6.4,4.8,FUR_SHADE)

    paint_macaque_body(f, hip, sh, theta)

    # The red rump, under the tail.
    rpx, rpy = hip[0] - 7.6 * ax - ay * 2.4, hip[1] - 7.6 * ay + ax * 2.4
    f.poly(E.smooth([(rpx-2.7,rpy-2.3),(rpx+.4,rpy-2.8),(rpx+2.4,rpy-1.5),(rpx+1.8,rpy+2.3),(rpx-1.8,rpy+2.7),(rpx-2.7,rpy-2.3)]), FACE_SHADE, body=False)
    f.ellipse(rpx+.2,rpy,1.5,1.8,FACE,body=False)

    leg(True)

    # The head: in front of the shoulders on all fours, on top when it sits.
    hc = (sh[0] + 8.0 - 4.0 * up + 3.0 * slump, sh[1] - 6.0 - 3.0 * up + 7.0 * slump - 2.0 * crouch)
    hturn = head_turn

    paint_macaque_head(f, hc, hturn, brow, mouth, eyes)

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
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir,
                           attack_hitboxes={"attack_side": _reach_hitbox()}, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
