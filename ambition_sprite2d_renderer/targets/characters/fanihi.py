"""The Fanihi of the History dimension: the fruit bat of the Marianas.

The Mariana fruit bat (Pteropus mariannus), fanihi in Chamorro, is a large
flying fox of Guåhan (Guam) and the other Mariana Islands. Its body is about
20 cm long and its wings span about 1 m. It is dark brown, almost black, with
a golden-tan mantle over its neck and shoulders. It has a face like a fox's:
a long muzzle, big dark eyes and small round ears. It eats fruit, flowers
and leaves, and it roosts in the trees in colonies. It flies with slow,
deep beats of its wings, which are skin stretched between the long bones of
its fingers.

It flies. Its idle row hovers on slow beats of its wings; its walk flies on.
When it sees you it opens its wings wide and lifts its head. Its windup
draws back with its wings high; its strike is a swoop down at you with its
wings swept back and its mouth open, and it pulls up after. A hit makes it
flinch and crumple its wings; at its death it folds its wings and falls.

The frame is 160 by 128 px, and the bat faces right. Its body box (the body
and the head and the feet, without the wings) is about 76 by 40 px (frame
pixels): from x 45 to 120 and from y 47 to 87 in the middle of the idle row;
it rises and falls about 3 px as the wings beat. Its wings reach from about
y 8 to y 120.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List, Tuple

from . import _art_cast_kit as K
from . import _history_americas_kit as A
from . import _history_steppe_kit as H
from . import _stage_kit as S
from . import _bat_wing as W

TARGET_NAME = "fanihi"
FRAME_SIZE = (160, 128)
# Double only locomotion sampling, keeping their complete cycle durations
# and every combat cue unchanged. The membrane still deforms frame by frame.
ROWS = [(name, count * 2, ms // 2) if name in ("idle", "walk") else (name, count, ms)
        for name, count, ms in K.ENEMY_ROWS]
#: Nothing is drawn nearer the edge of the frame than this.
MARGIN = 6.0
#: The bat is drawn in small units about the middle of its body and made
#: this much larger.
BAT = 1.25

ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Fanihi", "marianas", "Flyer", "Small", "Light", "Float", ["bat", "fruit_bat", "floating", "swoop"],
    "The fanihi of the History dimension's Marianas, the Mariana fruit bat: a large flying fox, dark brown with a "
    "golden-tan mantle and a face like a fox's. It hovers on slow beats of its wings, opens them wide when it sees you, "
    "draws back with its wings high, and swoops down at you with its wings swept back.",
)

Point = Tuple[float, float]

FUR = (64, 46, 38, 255)
FUR_SHADE = (44, 32, 28, 255)
FUR_DARK = (30, 22, 20, 255)
FUR_SOFT = (82, 60, 48, 255)
#: The golden-tan mantle over the neck and the shoulders.
MANTLE = (190, 142, 78, 255)
MANTLE_LIGHT = (222, 182, 112, 255)
MANTLE_SHADE = (150, 106, 56, 255)
#: The wing skin and the long bones of the fingers in it.
SKIN = (74, 56, 52, 255)
SKIN_SHADE = (54, 40, 38, 255)
SKIN_FAR = (36, 28, 28, 255)
BONE = (136, 108, 92, 255)
FACE = (78, 56, 44, 255)
MUZZLE = (104, 76, 58, 255)
NOSE = (28, 22, 22, 255)
EYE = (24, 18, 18, 255)
GLINT = (236, 226, 210, 255)
MOUTH = (120, 44, 44, 255)
TOOTH = (236, 230, 216, 255)
CLAW = (30, 24, 22, 255)

# Shared wing anatomy, independent of the fanihi's face and body artwork.
WING = W.WingAnatomy()


def _wing(pen: H.ScaledPen, shoulder: Point, ankle: Point, pose: W.WingPose,
          skin, shade, bone) -> None:
    surface = W.surface(WING, pose, shoulder, ankle)
    # Subtle panel values and a continuous outline, not bright spokes on a
    # rigid fan. The old fur and membrane palette remains the foundation.
    for i, panel in enumerate(surface.panels):
        colour = shade if i == 0 else K.shade(skin, .96 if i % 2 else 1.)
        pen.poly(panel, colour)
    arm = surface.arm
    pen.limb(arm, 2.4, K.shade(bone, .82), body=True)
    for rib in reversed(surface.ribs):
        # Rounded joints, with lighter and finer distal membrane ribs.
        pen.ink(rib[:13], 1.25, K.shade(bone, .88))
        pen.ink(rib[12:], .75, K.shade(bone, .74))
    wrist = arm[-1]
    thumb = surface.thumb
    pen.limb([wrist, thumb], 1.65, K.shade(bone, .86))
    pen.ink([thumb, (thumb[0] + 1.1, thumb[1] + 1.2)], 1., CLAW)


def _flight_wing(phase: float, sweep: float, spread: float,
                 camber: float, *, far: bool = False) -> W.WingPose:
    """The shoulder leads, the elbow gathers on the recovery stroke, and the
    wrist and distal fingers follow with independent phase lags. Both wings
    beat in sync; the far side differs in projection rather than timing.
    """
    # Positive cos is the downward power stroke; the opposite half gathers.
    recovery = .5 - .5 * math.cos(phase - .22)
    hand_recovery = .5 - .5 * math.cos(phase - .65)
    return W.WingPose(sweep=sweep, elbow=.08 + .58 * recovery,
                      wrist=12. - 30. * hand_recovery,
                      spread=spread * (1.04 - .25 * hand_recovery),
                      curl=.06 + .76 * hand_recovery,
                      bank=(27. if far else 12.) + 17. * recovery,
                      camber=camber * (.72 + .52 * hand_recovery))


def _action_wing(sweep: float, spread: float, camber: float, curl: float,
                 *, far: bool = False) -> W.WingPose:
    # Folding has a joint-space definition; no shortening of the fingers.
    gather = max(0., min(1., (1. - spread) * 1.45 + .42 * curl))
    return W.WingPose(sweep=sweep, elbow=.12 + .65 * gather,
                      wrist=8. - 33. * gather, spread=.72 + .29 * min(1., spread),
                      curl=.10 + .80 * gather,
                      bank=(28. if far else 12.) + 22. * gather,
                      camber=camber)


def _render_frame(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in K.LOOPS)
    cyc = math.tau * t
    rng = random.Random(f"fanihi:{anim}:{i}")
    f = K.Frame(FRAME_SIZE)

    # `cx`, `cy`: body center. `tilt`: whole-bat pitch. `wing`: wing sweep
    # angle (0 up, 90 back along the body, 150 down/back). `spread`: opening
    # of the fingers. The extra pose values keep the wing root and torso motion
    # readable while preserving the cute, soft body language.
    cx, cy, tilt = 76.0, 75.0, 0.0
    wing = 60.0
    spread = 1.0
    mouth = 0.0
    eyes = "open"
    alarm = False
    fade = 1.0
    head_up = 0.0
    wing_camber = 1.0
    wing_curl = 0.0
    body_squash = 1.0
    neck_stretch = 0.0
    chest_lift = 0.0
    swipe = 0.0
    far_offset = -10.0
    far_spread = 0.92
    far_camber = 0.8
    feet_tuck = 0.0

    if anim == "idle":
        flap = math.sin(cyc)
        lift = math.sin(cyc + math.pi / 2.0)
        cy += 3.0 * lift
        tilt = -5.0 + 1.8 * lift
        wing = 74.0 + 48.0 * flap
        spread = 0.92 + 0.10 * max(0.0, flap)
        wing_camber = 1.2 - 0.35 * flap
        body_squash = 1.0 + 0.06 * max(0.0, flap) - 0.04 * max(0.0, -flap)
        chest_lift = 1.0 * lift
        neck_stretch = 0.6 * lift
        far_offset = -12.0 + 2.0 * lift
        far_spread = spread * 0.92
        far_camber = wing_camber * 0.9
        feet_tuck = 0.2 + 0.2 * max(0.0, flap)
    elif anim == "walk":
        flap = math.sin(cyc * 2.0)
        lift = math.sin(cyc * 2.0 + 1.0)
        cx += 1.8 * math.sin(cyc)
        cy += 2.2 * lift
        tilt = 4.0 + 4.0 * math.sin(cyc * 2.0 + 0.3)
        wing = 74.0 + 48.0 * flap
        spread = 0.95 + 0.08 * max(0.0, flap)
        wing_camber = 1.05 - 0.28 * flap
        body_squash = 1.0 + 0.04 * max(0.0, flap)
        chest_lift = 1.4 * lift
        neck_stretch = 0.8 * max(0.0, lift)
        far_offset = -11.0 + 2.0 * lift
        far_spread = spread * 0.93
        far_camber = wing_camber * 0.86
        feet_tuck = 0.25
    elif anim == "notice":
        k = math.sin(math.pi * min(1.0, t * 1.4))
        wing = 78.0 - 48.0 * k
        spread = 0.98 + 0.18 * k
        tilt = -8.0 * k
        eyes = "wide"
        alarm = True
        mouth = 0.25 * k
        head_up = 4.5 * k
        cy -= 2.4 * k
        chest_lift = 1.6 * k
        wing_camber = 0.95 - 0.15 * k
        far_offset = -14.0
        far_spread = spread * 0.94
        far_camber = wing_camber * 0.9
        feet_tuck = 0.12
    elif anim == "windup":
        k = math.sin(math.pi * min(1.0, t))
        wing = 34.0 + 6.0 * math.sin(cyc * 2.0)
        spread = 0.82 - 0.08 * k
        tilt = -15.0 - 3.0 * k
        eyes = "narrow"
        cx = 67.0 - 2.0 * k
        cy = 74.0 + 1.0 * math.sin(cyc * 2.0)
        head_up = 2.4 * k
        neck_stretch = 1.2 * k
        chest_lift = 2.0 * k
        wing_camber = 0.85
        wing_curl = 0.35
        far_offset = -8.0
        far_spread = spread * 0.90
        far_camber = wing_camber * 0.86
        feet_tuck = 0.35
    elif anim == "attack_side":
        u = min(1.0, t / 0.6)
        back = max(0.0, (t - 0.6) / 0.4)
        dive = math.sin(math.pi * 0.5 * u)
        cx = 68.0 + 17.0 * u - 8.0 * back
        cy = 70.0 + 10.0 * dive - 7.0 * back
        tilt = 26.0 * (1.0 - u) + 10.0 * u - 24.0 * back
        wing = 104.0 - 60.0 * back
        spread = 0.72 + 0.28 * back
        eyes = "narrow"
        mouth = 1.0 - 0.35 * back
        swipe = math.sin(math.pi * min(1.0, t * 1.4))
        wing_camber = 0.8 - 0.15 * back
        wing_curl = 0.42 * (1.0 - back)
        body_squash = 1.0 - 0.08 * u
        neck_stretch = 2.0 * u
        chest_lift = -1.0 * u
        far_offset = -6.0
        far_spread = spread * 0.88
        far_camber = wing_camber * 0.85
        feet_tuck = 0.45 + 0.25 * u
    elif anim == "hit":
        k = math.sin(math.pi * (i + 1) / (n + 1))
        cx = 76.0 - 7.0 * k
        cy = 75.0 + 1.4 * k
        tilt = -16.0 * k
        wing = 116.0
        spread = 0.56
        eyes = "shut"
        mouth = 0.55
        wing_camber = 1.3
        wing_curl = 0.35
        body_squash = 1.0 - 0.10 * k
        neck_stretch = -0.8 * k
        chest_lift = -1.0 * k
        far_offset = -5.0
        far_spread = 0.52
        far_camber = 1.1
        feet_tuck = 0.55
    elif anim == "death":
        fall = t
        cx = 76.0 - 4.0 * fall
        cy = 66.0 + 22.0 * fall * fall
        tilt = -18.0 - 142.0 * fall
        wing = 102.0 + 34.0 * fall
        spread = 0.90 - 0.58 * fall
        eyes = "shut"
        mouth = 0.25
        fade = 1.0 - max(0.0, t - 0.7) / 0.3
        wing_camber = 1.15 + 0.45 * fall
        wing_curl = 0.15 + 0.55 * fall
        body_squash = 1.0 - 0.16 * fall
        chest_lift = -1.5 * fall
        far_offset = -3.0
        far_spread = spread * 0.92
        far_camber = wing_camber * 0.9
        feet_tuck = 0.8

    pen = H.ScaledPen(f, (cx, cy), tilt, (0.0, 0.0), BAT)
    flat = S.Pen(f)

    shoulder = (cx + 5.0, cy - 5.0 - chest_lift * 0.15)
    ankle = (cx - 16.5, cy + 4.2 - feet_tuck * 0.5)

    # The wings have their own joint poses. The far wing has a modest
    # projection offset, not a delayed beat that would imply asymmetric lift.
    if anim in ("idle", "walk"):
        phase = cyc * (2. if anim == "walk" else 1.)
        near_pose = _flight_wing(phase, wing, spread, wing_camber)
        far_pose = _flight_wing(phase, wing + far_offset, far_spread, far_camber, far=True)
    else:
        near_pose = _action_wing(wing, spread, wing_camber, wing_curl)
        far_pose = _action_wing(wing + far_offset, far_spread, far_camber, wing_curl, far=True)
    _wing(pen, (shoulder[0] + 2.4, shoulder[1] - .8),
          (ankle[0] + 1.8, ankle[1] - 1.), far_pose,
          SKIN_FAR, FUR_DARK, FUR_SHADE)

    # The hind feet, small and hooked, with a little readable tuck / release
    # so the hover feels elastic.
    knee_drop = 2.2 + 2.0 * (1.0 - feet_tuck)
    for dx, colour in ((1.8, FUR_SHADE), (0.0, FUR)):
        thigh = (ankle[0] + 2.8 + dx, ankle[1] - 1.6)
        foot = (ankle[0] - 4.5 + dx - feet_tuck * 0.6, ankle[1] + knee_drop + feet_tuck * 1.2)
        pen.limb([thigh, foot], 2.4, colour)
        for k in range(3):
            toe_mid = (foot[0] - 2.0, foot[1] - 1.2 + k * 1.3)
            toe_tip = (foot[0] - 3.2 - 0.2 * feet_tuck, foot[1] - 0.2 + k * 1.3)
            pen.ink([foot, toe_mid, toe_tip], 0.7, CLAW)

    # Body: slightly deeper chest and shoulder volume, but still a soft,
    # compact silhouette.
    body_top = cy - 8.5 - chest_lift * 0.5
    body_bot = cy + 8.5 + (body_squash - 1.0) * 5.0
    body = [
        (cx + 15.0, cy - 6.8 - chest_lift * 0.3),
        (cx + 18.0, cy - 1.0),
        (cx + 15.0, cy + 6.3),
        (cx + 6.0, body_bot),
        (cx - 7.0, cy + 9.3),
        (cx - 17.0, cy + 6.8),
        (cx - 20.0, cy + 1.4),
        (cx - 17.0, cy - 5.2),
        (cx - 7.5, body_top),
        (cx + 6.5, cy - 9.2),
    ]
    pen.poly(body, FUR)
    belly = [
        (cx + 13.5, cy + 3.8),
        (cx + 5.5, cy + 7.0),
        (cx - 4.0, cy + 8.4),
        (cx - 14.8, cy + 6.2),
        (cx - 18.5, cy + 1.5),
        (cx - 6.0, cy + 3.2),
        (cx + 8.5, cy + 2.8),
    ]
    pen.poly(belly, FUR_SHADE, body=False)
    shoulder_mass = [
        (cx + 17.5, cy - 2.0),
        (cx + 16.0, cy - 8.6),
        (cx + 7.0, cy - 10.2),
        (cx - 1.5, cy - 9.0),
        (cx - 6.8, cy - 6.4),
        (cx - 1.5, cy - 1.0),
        (cx + 8.0, cy + 1.2),
        (cx + 15.5, cy + 2.2),
    ]
    pen.poly(shoulder_mass, MANTLE, body=False)
    mantle_high = [
        (cx + 13.8, cy - 8.8),
        (cx + 5.5, cy - 10.0),
        (cx - 2.0, cy - 8.4),
        (cx + 3.4, cy - 5.8),
        (cx + 11.8, cy - 4.2),
    ]
    pen.poly(mantle_high, MANTLE_LIGHT, body=False)
    for k in range(4):
        x = cx + 9.5 - k * 3.8
        pen.ink([(x, cy - 3.4 + k * 0.45), (x - 2.4, cy - 0.4 + k * 0.55)], 0.7, MANTLE_SHADE)
    for k in range(4):
        x = cx + 3.5 - k * 5.0
        pen.ink([(x, cy + 4.6), (x - 2.5, cy + 6.9)], 0.55, FUR_DARK)
    pen.ink([(cx - 6.0, cy - 6.6), (cx - 10.4, cy - 3.8), (cx - 12.0, cy + 0.2)], 0.7, FUR_SOFT)

    # Head: keep the big-eyed cute look, but attach it more cleanly to the
    # shoulders and neck so it animates as part of the body.
    hx = cx + 20.2 + neck_stretch
    hy = cy - 6.3 - head_up - chest_lift * 0.2
    neck = [
        (cx + 11.8, cy - 5.4),
        (cx + 16.0, cy - 7.5),
        (cx + 19.2, cy - 4.6),
        (cx + 14.5, cy - 1.0),
    ]
    pen.poly(neck, MANTLE_SHADE, body=False)
    head = [
        (cx + 13.4, cy - 6.0),
        (hx - 4.2, hy - 6.6),
        (hx + 2.6, hy - 6.8),
        (hx + 7.2, hy - 4.4),
        (hx + 13.6, hy - 1.2),
        (hx + 14.7, hy + 2.1),
        (hx + 11.4, hy + 4.8),
        (hx + 2.2, hy + 6.3),
        (cx + 15.2, cy + 2.2),
    ]
    pen.poly(head, FACE)
    # Ear: soft and round.
    ear = [(hx - 3.2, hy - 5.0), (hx - 4.7, hy - 11.2), (hx - 1.5, hy - 12.8), (hx + 1.7, hy - 6.5)]
    pen.poly(ear, FUR_SHADE)
    pen.ink([(hx - 2.6, hy - 6.6), (hx - 2.2, hy - 10.5)], 0.7, FUR_DARK)
    # Muzzle, nose and mouth.
    muzzle = [(hx + 4.8, hy - 1.8), (hx + 13.2, hy - 0.5), (hx + 13.7, hy + 2.7), (hx + 10.0, hy + 4.0), (hx + 4.2, hy + 2.8)]
    pen.poly(muzzle, MUZZLE, body=False)
    pen.poly([(hx + 12.2, hy - 1.0), (hx + 14.7, hy + 0.3), (hx + 14.0, hy + 2.2), (hx + 12.0, hy + 1.8)], NOSE, body=False)
    if mouth > 0.2:
        gape = 2.6 * mouth
        pen.poly([(hx + 4.1, hy + 3.0), (hx + 12.0, hy + 2.4), (hx + 11.2, hy + 3.2 + gape), (hx + 5.0, hy + 3.8 + gape * 0.6)], MOUTH)
        pen.poly([(hx + 10.3, hy + 2.7), (hx + 11.0, hy + 2.6), (hx + 10.6, hy + 4.3)], TOOTH, body=False)
    else:
        pen.ink([(hx + 5.0, hy + 3.1), (hx + 11.2, hy + 2.7)], 0.7, FUR_DARK)

    # Eye.
    ex, ey = hx + 3.8, hy - 2.0
    if eyes == "shut":
        pen.ink([(ex - 2.0, ey), (ex + 2.0, ey + 0.5)], 0.85, FUR_DARK)
    else:
        xr = 2.6 if eyes == "wide" else 2.2
        yr = xr * (0.72 if eyes == "narrow" else 0.95)
        pen.ellipse(ex, ey, xr, yr, EYE, body=False)
        pen.dot(ex + 0.8, ey - 0.7, 0.75, GLINT)
        if eyes == "narrow":
            pen.ink([(ex - 2.8, ey - 2.0), (ex + 2.6, ey - 1.0)], 0.85, FUR_DARK)
        else:
            pen.ink([(ex - 1.4, ey - 2.2), (ex + 1.2, ey - 2.0)], 0.45, K.alpha(GLINT, 0.5))

    # The near wing is drawn over the torso, keeping the original overlap.
    _wing(pen, shoulder, ankle, near_pose, SKIN, SKIN_SHADE, BONE)

    if swipe > 0.1:
        for k in range(3):
            x0, y0 = pen.at(cx - 20.0, cy - 6.0 + k * 6.0)
            f.glow_line([(x0, y0), (max(MARGIN + 4.0, x0 - 26.0), max(MARGIN + 4.0, y0 - 16.0))], 2.0, K.alpha(K.WHITE, 0.7 * swipe))
    if anim == "hit":
        for k in range(4):
            px = min(FRAME_SIZE[0] - MARGIN - 6.0, max(MARGIN + 6.0, cx + rng.uniform(-30.0, 30.0)))
            py = min(FRAME_SIZE[1] - MARGIN - 6.0, max(MARGIN + 6.0, cy + rng.uniform(-24.0, 16.0)))
            flat.ellipse(px, py, 2.4, 1.6, MANTLE if k % 2 else FUR)
    if alarm:
        ax, ay = pen.at(hx + 4.0, hy - 20.0)
        A.alarm_mark(f, min(FRAME_SIZE[0] - 16.0, ax), max(18.0, ay))
    return A.finish(f, fade=fade, width=1.6)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
