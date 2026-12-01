"""Marshal Gallus pose channels, body geometry, and shared choreography."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import TypeVar

from ...authoring.rig import Point, add, frame_phase, rotate_point, smoothstep

FLOOR = 340.0
THIGH = 40.0
SHANK = 44.0
UPPER_ARM = 32.0
FOREARM = 32.0


def along(point: Point, degrees: float, length: float) -> Point:
    """Move from the point at an angle from vertical down toward the right."""
    angle = math.radians(degrees)
    return (point[0] + math.sin(angle) * length, point[1] + math.cos(angle) * length)


@dataclass(frozen=True)
class Pose:
    #: Hip position in frame pixels. ``grounded`` sets its height.
    x: float = 192.0
    y: float = 206.0
    #: Positive lean tips the chest forward.
    lean: float = -4.0
    #: Positive head tilt lowers the beak.
    head: float = 0.0
    neck_reach: float = 0.0
    beak: float = 0.0
    puff: float = 0.0
    #: Shoulder angle from vertical down and elbow bend.
    #: Positive bend folds the forearm forward.
    near_arm: tuple[float, float] = (10.0, 40.0)
    far_arm: tuple[float, float] = (-6.0, 30.0)
    #: Hip angle from vertical down and hock bend.
    #: Positive bend folds the shank back.
    near_leg: tuple[float, float] = (16.0, 34.0)
    far_leg: tuple[float, float] = (-10.0, 30.0)
    #: Where the revolver is: "holster", "hand" or "none".
    revolver: str = "holster"
    #: Each flash uses a scale from 0 to 1. A negative value hides it.
    flash_far: float = -1.0
    flash_near: float = -1.0
    #: Cylinder opening and shell drop progress.
    cylinder_out: float = 0.0
    shells: float = -1.0
    #: The lasso: "none", "twirl" (``lasso_phase`` turns the loop), "throw"
    #: (``lasso_reach`` 0..1 out), "yank".
    lasso: str = "none"
    lasso_phase: float = 0.0
    lasso_reach: float = 0.0
    #: Dynamite sticks in the claw (0..3) and the fuse's spark.
    dynamite: int = 0
    fuse: float = 0.0
    #: Steam: the crow's jet from the whistle and its ring (0..1).
    steam: float = 0.0
    call: float = 0.0
    smoke: float = 0.3
    phase: float = 0.0
    tail_spread: float = 0.0
    #: "menace", "fury", "pain", "smug", "calm", "hoarse".
    expression: str = "smug"
    lens: float = 0.6
    #: Hat tilt in degrees and fall progress from 0 to 1.
    hat_back: float = 0.0
    hat_off: float = 0.0
    chest_glow: float = 0.0
    cracked: bool = False
    kneel: float = 0.0
    seated: bool = False


P = TypeVar("P", bound=Pose)


def body_point(pose: Pose, point: Point) -> Point:
    """Place a point relative to the body's hip pivot."""
    return add((pose.x, pose.y), rotate_point(point, pose.lean))


@dataclass(frozen=True)
class Skeleton:
    """Shoulder and neck positions for one look, in body coordinates."""

    near_shoulder: Point
    far_shoulder: Point
    neck: Point

    def shoulder(self, pose: Pose, near: bool) -> Point:
        return body_point(pose, self.near_shoulder if near else self.far_shoulder)

    def neck_top(self, pose: Pose) -> Point:
        return body_point(pose, (self.neck[0] + pose.neck_reach, self.neck[1]))

    def head_centre(self, pose: Pose) -> Point:
        return add(self.neck_top(pose), rotate_point((4.0, -12.0), pose.head * 0.5))

    def arm(self, pose: Pose, near: bool) -> tuple[Point, Point, Point]:
        """Return the shoulder, elbow, and hand."""
        upper_angle, bend = pose.near_arm if near else pose.far_arm
        shoulder = self.shoulder(pose, near)
        elbow = along(shoulder, upper_angle + pose.lean, UPPER_ARM)
        hand = along(elbow, upper_angle + pose.lean + bend, FOREARM)
        return shoulder, elbow, hand


def leg(pose: Pose, near: bool) -> tuple[Point, Point, Point]:
    """Return the hip, hock, and ankle."""
    upper_angle, hock = pose.near_leg if near else pose.far_leg
    hip = body_point(pose, (6.0, -6.0) if near else (-6.0, -8.0))
    knee = along(hip, upper_angle, THIGH)
    ankle = along(knee, upper_angle - hock, SHANK)
    return hip, knee, ankle


def forearm_deg(pose: Pose, near: bool) -> float:
    upper_angle, bend = pose.near_arm if near else pose.far_arm
    return upper_angle + pose.lean + bend


def grounded(pose: P) -> P:
    """Place the lower foot on the floor."""
    at_origin = replace(pose, y=0.0)
    lowest = max(leg(at_origin, near)[2][1] for near in (True, False))
    return replace(pose, y=FLOOR - 5.0 - lowest)


def initial_pose(pose_type: type[P], i: int, n: int) -> tuple[P, float, float]:
    t = frame_phase(i, n, loop=True)
    u = frame_phase(i, n, loop=False)
    w = math.sin(t * math.tau)
    return pose_type(phase=t, puff=0.15 + 0.1 * w, smoke=0.35, lens=0.6 + 0.15 * w), u, w


def common_pose(base: P, animation: str, i: int, u: float, w: float) -> P | None:
    """Sample the shared motion. Each look sets its lighting and death poses."""
    t = base.phase

    if animation == "idle":
        # He stands wide, chest out, thumbs at his belt; his breath lifts the
        # chest and the pipes puff.
        return grounded(replace(base, lean=-4.0 + 1.5 * w, head=-2.0 * w, near_arm=(-6.0, 92.0 + 4 * w), far_arm=(-62.0, 96.0),
                         near_leg=(24.0, 38.0), far_leg=(-20.0, 26.0), puff=0.35 + 0.1 * w))
    if animation == "walk":
        # A strut: the head goes forward with each step, the legs wide.
        s = w
        c = math.cos(t * math.tau)
        return grounded(replace(base, lean=4.0, neck_reach=4.0 + 4.0 * c, head=4.0 * c, x=192.0 + 2 * s,
                         near_leg=(10.0 + 26.0 * s, 34.0 + 14.0 * max(0.0, c)), far_leg=(10.0 - 26.0 * s, 34.0 + 14.0 * max(0.0, -c)),
                         near_arm=(4.0 - 20.0 * s, 50.0), far_arm=(-4.0 + 20.0 * s, 36.0), smoke=0.5))
    if animation == "quickdraw":
        if i <= 4:  # the tell: the wing drops to the holster; the lens lights
            k = smoothstep(i / 4.0)
            return grounded(replace(base, lean=-4.0 + 4.0 * k, far_arm=(-4.0 - 16.0 * k, 30.0 - 20.0 * k), near_arm=(8.0, 60.0),
                             expression="menace", lens=0.6 + 0.4 * k))
        if i <= 6:  # the draw: the gun comes up level
            k = (i - 4) / 2.0
            return grounded(replace(base, lean=4.0, far_arm=(-20.0 + 100.0 * k, 10.0 - 6.0 * k), revolver="hand", expression="fury", lens=1.0))
        if i <= 9:  # three shots
            k = i - 7
            return grounded(replace(base, lean=4.0 - 2.0 * k, far_arm=(80.0 - 6.0 * k, 6.0 + 4 * k), revolver="hand", expression="fury",
                             lens=1.0, flash_far=0.4, smoke=0.6))
        k = (i - 10) / 1.0  # recovery: he blows on the barrel, open
        return grounded(replace(base, lean=0.0, far_arm=(60.0 - 30.0 * k, 50.0), revolver="hand", head=8.0, expression="smug"))
    if animation == "spur_kick":
        if i <= 4:  # the tell: he rears back on the far leg, the near leg up
            k = smoothstep(i / 4.0)
            return grounded(replace(base, lean=-14.0 * k, near_leg=(18.0 - 50.0 * k, 34.0 + 50.0 * k), far_leg=(-6.0, 30.0),
                             near_arm=(8.0 - 30.0 * k, 50.0), far_arm=(-4.0 + 30.0 * k, 40.0), expression="menace", tail_spread=k))
        if i <= 7:  # the kick: the near leg straight out, the spur first
            k = (i - 5) / 2.0
            return grounded(replace(base, lean=-18.0 + 6.0 * k, near_leg=(80.0 + 14.0 * k, 4.0), far_leg=(-14.0, 26.0),
                             near_arm=(-30.0, 40.0), far_arm=(40.0, 30.0), expression="fury", tail_spread=1.0, lens=1.0))
        k = smoothstep((i - 8) / 3.0)  # recovery: the leg comes down slowly
        return grounded(replace(base, lean=-12.0 + 8.0 * k, near_leg=(90.0 - 72.0 * k, 4.0 + 30.0 * k), far_leg=(-14.0, 30.0),
                         near_arm=(-30.0 + 38.0 * k, 50.0), expression="calm", tail_spread=1.0 - k))
    if animation == "lasso":
        if i <= 7:  # the twirl: the near arm up, the loop turning over his hat
            return grounded(replace(base, lean=-6.0, near_arm=(168.0, 6.0 + 8 * math.sin(u * 20)), far_arm=(20.0, 70.0),
                             lasso="twirl", lasso_phase=i / 4.0, expression="smug", head=-6.0))
        if i <= 10:  # the throw: the arm comes over and the loop goes out
            k = (i - 7) / 3.0
            return grounded(replace(base, lean=-6.0 + 14.0 * k, near_arm=(150.0 - 70.0 * k, 20.0 - 10 * k), far_arm=(20.0, 70.0),
                             lasso="throw", lasso_reach=k, expression="menace", lens=1.0))
        k = (i - 11) / 2.0  # the yank: he leans back and hauls
        return grounded(replace(base, lean=-16.0 - 4.0 * k, near_arm=(60.0 - 30.0 * k, 50.0 + 20 * k), far_arm=(30.0, 80.0),
                         near_leg=(30.0, 30.0), far_leg=(-24.0, 40.0), lasso="yank", expression="fury", lens=1.0))
    if animation == "dynamite" and i > 4:
        if i <= 8:  # the throw: overhand
            k = (i - 5) / 3.0
            return grounded(replace(base, lean=6.0 - 22.0 * (1 - k) + 18.0 * k, near_arm=(170.0 - 110.0 * k, 10.0), far_arm=(-20.0, 40.0),
                             dynamite=3 if k < 0.6 else 0, fuse=1.0, expression="fury", lens=1.0))
        k = (i - 9) / 2.0
        return grounded(replace(base, lean=12.0 - 12.0 * k, near_arm=(60.0 - 40.0 * k, 30.0 + 30 * k), expression="smug"))
    if animation == "whistle":
        if i <= 5:  # he puffs the chest; the plates shake
            k = smoothstep(i / 5.0)
            shake = 1.5 * math.sin(i * 2.9) * k
            return grounded(replace(base, x=192.0 + shake, lean=-4.0 - 10.0 * k, puff=0.2 + 0.8 * k, head=-10.0 * k, near_arm=(-20.0 * k, 40.0),
                             far_arm=(-20.0 * k, 40.0), expression="menace", tail_spread=k))
        if i <= 9:  # the crow: the head thrown back, the beak wide, steam
            k = (i - 6) / 3.0
            return grounded(replace(base, lean=-16.0, puff=1.0, head=-30.0, beak=1.0, steam=0.3 + 0.7 * k, near_arm=(-40.0, 30.0),
                             far_arm=(-40.0, 30.0), expression="fury", tail_spread=1.0, lens=1.0))
        k = (i - 10) / 1.0
        return grounded(replace(base, lean=-6.0, puff=0.5, head=-6.0 + 6 * k, beak=0.2, steam=0.0, expression="smug", tail_spread=0.4))
    if animation == "call":
        # A short whistle, two feathers to the beak: the tumbleweeds come.
        k = math.sin(u * math.pi)
        return grounded(replace(base, lean=-2.0, head=-6.0 * k, far_arm=(110.0 * k, 90.0 * k), near_arm=(8.0, 60.0), call=u, beak=0.3 * k,
                         expression="smug"))
    if animation == "high_noon":
        if i <= 5:  # he squares up: wide stance, both hands hovering
            k = smoothstep(i / 5.0)
            return grounded(replace(base, lean=2.0 * k, near_leg=(18.0 + 10 * k, 34.0), far_leg=(-14.0 - 10 * k, 30.0),
                             near_arm=(8.0 + 8.0 * k, 60.0 - 40 * k), far_arm=(-4.0 - 14.0 * k, 30.0 - 20.0 * k),
                             expression="menace", lens=0.7 + 0.3 * k, head=6.0 * k, tail_spread=k))
        if i <= 13:  # six shots, high and low by turns, both guns
            k = i - 6
            high = k % 2 == 0
            return grounded(replace(base, lean=4.0, near_leg=(28.0, 34.0), far_leg=(-24.0, 30.0), revolver="hand",
                             near_arm=(84.0 if high else 120.0, 4.0), far_arm=(96.0 if not high else 70.0, 4.0),
                             flash_near=0.4 if k % 2 == 1 else -1.0, flash_far=0.4 if k % 2 == 0 else -1.0,
                             expression="fury", lens=1.0, smoke=0.9, tail_spread=1.0))
        return grounded(replace(base, lean=2.0, near_leg=(28.0, 34.0), far_leg=(-24.0, 30.0), revolver="hand",
                         near_arm=(100.0, 10.0), far_arm=(90.0, 10.0), expression="smug", lens=0.8, smoke=1.0, tail_spread=0.6))
    if animation == "reload":
        k = math.sin(u * math.pi)
        return grounded(replace(base, lean=6.0, head=14.0, near_arm=(40.0, 90.0), far_arm=(20.0, 100.0), cylinder_out=k,
                         shells=u if u < 0.7 else -1.0, expression="calm", lens=0.4, smoke=0.2))
    if animation == "enrage":
        # High noon comes: he pushes his hat back, his chest goes hot, the
        # pipes pour smoke and his lens burns.
        k = smoothstep(u * 1.4)
        shake = 2.0 * math.sin(i * 2.7) * k
        return grounded(replace(base, x=192.0 + shake, lean=-10.0 * k, puff=0.4 + 0.6 * k, head=-12.0 * k, hat_back=16.0 * k,
                         near_arm=(8.0 + 30.0 * k, 60.0 - 40 * k), far_arm=(-4.0 - 40.0 * k, 30.0), chest_glow=k, lens=1.0,
                         smoke=0.4 + 0.6 * k, tail_spread=k, beak=0.5 * k, expression="fury"))
    if animation == "turn":
        k = math.sin(u * math.pi)
        return grounded(replace(base, lean=-4.0 * (1 - k), head=0.0, near_arm=(8.0 - 8.0 * k, 50.0), far_arm=(-4.0 + 4.0 * k, 40.0)))
    if animation == "hurt":
        k = 1.0 - u
        return grounded(replace(base, lean=-14.0 * k, head=-16.0 * k, near_arm=(-30.0 * k, 50.0), far_arm=(-30.0 * k, 50.0), expression="pain",
                         lens=1.0, x=188.0 - 4 * k, tail_spread=0.6 * k))
    if animation == "seated":
        p = replace(base, lean=6.0, head=10.0 + 3 * w, near_leg=(84.0, 80.0), far_leg=(74.0, 70.0), near_arm=(40.0, 70.0),
                    far_arm=(30.0, 60.0), cracked=True, expression="hoarse", lens=0.35, smoke=0.15, puff=0.0)
        return replace(p, y=FLOOR - 64.0 - 4.0, seated=True)
    return None
