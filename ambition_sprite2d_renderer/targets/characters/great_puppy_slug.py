"""Sprite generator for the Great Puppy Slug: the boss of the salt mine.

It is the Puppy Slug (``puppy_slug.py``), as big as a cart: the same dog's
head, eye stalks, wet green back with rings on it, sleeping second face and
the two eyes in its flank. The game drew the small slug's sheet at more than
four times its size, so its lines were a blur. This sheet is drawn at the size
the game shows it, with smooth edges, flat tones and one thick line of ink.

Its body follows a line along its foot. The line lies on the ground, and the
front of it can bend up: the slug rears.

The rows: ``idle``, ``walk``, ``cry`` (it throws its head back and howls: its
entrance), ``slam_tell`` and ``slam`` (it rears, and drops its front on the
ground), ``rush_tell`` and ``rush`` (it bunches up as a puppy does before it
jumps, and slides along the ground with its chin on it), ``spit_tell`` and
``spit``, ``dazed`` (the time to hit it), ``hurt`` and ``death`` (it goes flat,
and the dream goes out of it).
"""

from __future__ import annotations

import argparse
import copy
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

from . import puppy_slug as small
from ._ai_era_kit import OUTLINE, WHITE, Kit, Point, RGBA, keys, mix, turned
from .puppy_slug import (EAR, EAR_DARK, EYE_WHITE, FOOT, FOOT_DARK, FUR, FUR_DARK, FUR_LIGHT, INK, IRIS, NOSE, SADDLE, SKIN, SKIN_DARK, SKIN_LIGHT, SPOT,
                         STAR, TONGUE, TONGUE_DARK)

TARGET_NAME = "great_puppy_slug"
SHEET_FILES = [f"{TARGET_NAME}_{name}" for name in ("spritesheet.png", "spritesheet.yaml", "spritesheet.ron", "actor.ron")]

ACTOR_METADATA = copy.deepcopy(small.ACTOR_METADATA)
ACTOR_METADATA["actor"] = {"character_id": TARGET_NAME, "display_name": "Great Puppy Slug"}
ACTOR_METADATA["body"].update(mass_class="Heavy", traits=["enemy", "boss", "ai_era", "crawler", "no_hands"])
ACTOR_METADATA["tags"] = ["enemy", "boss", "ai_era", "crawler"]
ACTOR_METADATA["animation_bindings"]["action.special.cry"] = {"animation": "cry", "events": []}
ACTOR_METADATA["sockets"] = {
    "mouth": {"source": "great_puppy_slug.geometry", "point": {"x": 133.0, "y": 66.0}},
    "head": {"source": "great_puppy_slug.geometry", "point": {"x": 119.0, "y": 58.0}},
}

#: Published at 7.5 times this, which still fits the game's impostor cell (1120).
#: The middle of its body is the middle of the frame: the game puts the middle
#: of a boss's frame on the boss, and hurts it where the body is in the frame.
FRAME_SIZE = (148, 134)
BODY_TALL = 30.0
#: Its body stands 30 of the frame's lengths, and 64 units in the game. This
#: is 3.5 pixels for each unit (``authoring.texel_density`` asks 3.4), and it
#: keeps the canvas a whole multiple of the frame, as a turned part needs.
K = Kit(FRAME_SIZE, supersample=2, out=(int(FRAME_SIZE[0] * 7.5), int(FRAME_SIZE[1] * 7.5)))

GROUND = 82.0
TAIL = 21.0
LENGTH = 80.0
BODY_BOX = (17.0, GROUND - BODY_TALL, 131.0, GROUND)

ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120),
    ("sleep", 10, 170),
    ("walk", 10, 90),
    ("cry", 16, 80),
    ("slam_tell", 8, 100),
    ("slam", 7, 50),
    ("shake_tell", 10, 80),
    ("shake", 12, 50),
    ("rush_tell", 8, 100),
    ("rush", 6, 70),
    ("spit_tell", 6, 110),
    ("spit", 6, 60),
    ("dazed", 8, 110),
    ("hurt", 4, 70),
    ("death", 12, 95),
    ("lie_down", 8, 90),
    ("rest", 8, 145),
    ("petted", 6, 333),
]

MOUTH: RGBA = (92, 30, 48, 255)
SKIN_SHADE = mix(SKIN, SKIN_DARK, 0.45)
FUR_SHADE = mix(FUR, FUR_DARK, 0.42)
#: The one line of ink round each part, in the frame's lengths.
LINE = 1.15

Pose = Dict[str, object]

REST: Pose = {
    # The wave down its back: where it is (0 to 1), and how strong.
    "phase": 0.0, "amp": 0.03,
    # How high its back is, how far its tail and its front are from rest.
    "tall": 1.0, "tail": 0.0, "reach": 0.0,
    # How far its front is bent up, in degrees, and where along it that starts.
    "rear": 0.0, "bend": 0.42,
    # The head from where it sits, and its turn.
    "head": (0.0, 0.0),
    "ear": 0.0, "stalk": 0.0,
    # How far its tongue is out and how far its jaw is open, 0 to 1.
    "tongue": 0.0, "jaw": 0.0, "puff": 0.0,
    # open, closed, wince, wide, cross.
    "eyes": "open", "flank": "open", "bud": "closed",
    "dream": 1.0,
}


def P(**kw) -> Pose:
    unknown = set(kw) - set(REST)
    assert not unknown, unknown
    return dict(REST, **kw)


# ---- Lines ---------------------------------------------------------------------


def smooth(points: Sequence[Point], closed: bool = False, steps: int = 7) -> List[Point]:
    """A curve through the points (Catmull-Rom)."""
    n = len(points)
    out: List[Point] = []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(n - 1, i + 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))  # type: ignore[arg-type]
    if not closed:
        out.append(points[-1])
    return out


def home(points: Sequence[Point], scale: float = 1.0) -> List[Point]:
    return [K.at(x * scale, y * scale) for x, y in points]


def curve(d, points: Sequence[Point], colour: RGBA, width: float) -> None:
    """A stroke with round ends, about home."""
    line = home(smooth(points))
    K.line(d, line, colour, width)
    for end in (line[0], line[-1]):
        K.oval(d, end, width * 0.5, width * 0.5, colour)


# ---- The body ------------------------------------------------------------------


class Spine:
    """The line of its foot, its back over it, and points between the two."""

    COUNT = 41

    def __init__(self, pose: Pose) -> None:
        length = LENGTH + float(pose["reach"]) - float(pose["tail"])  # type: ignore[arg-type]
        x, y = TAIL + float(pose["tail"]), GROUND  # type: ignore[arg-type]
        phase, amp, tall = float(pose["phase"]), float(pose["amp"]), float(pose["tall"])  # type: ignore[arg-type]
        rear, bend = math.radians(float(pose["rear"])), float(pose["bend"])  # type: ignore[arg-type]
        step = length / (self.COUNT - 1)
        self.foot: List[Point] = []
        self.back: List[Point] = []
        self.angle: List[float] = []
        for k in range(self.COUNT):
            t = k / (self.COUNT - 1)
            u = max(0.0, min(1.0, (t - bend) / max(0.05, 0.86 - bend)))
            angle = rear * u * u * (3.0 - 2.0 * u)
            if k:
                x += step * math.cos(angle)
                y -= step * math.sin(angle)
            high = small._high(t) * 1.04 * tall * (1.0 + amp * math.sin(math.tau * (1.6 * t - phase)) * min(1.0, 4.0 * t))
            self.foot.append((x, y))
            self.angle.append(angle)
            self.back.append((x - high * math.sin(angle), y - high * math.cos(angle)))

    def on(self, t: float, down: float = 0.0) -> Point:
        """``t`` along it, and ``down`` (0 to 1) from its back to its foot."""
        at = max(0.0, min(1.0, t)) * (self.COUNT - 1)
        i = min(self.COUNT - 2, int(at))
        u = at - i
        a = [self.back[i][j] + (self.back[i + 1][j] - self.back[i][j]) * u for j in (0, 1)]
        b = [self.foot[i][j] + (self.foot[i + 1][j] - self.foot[i][j]) * u for j in (0, 1)]
        return (a[0] + (b[0] - a[0]) * down, a[1] + (b[1] - a[1]) * down)

    def neck(self, forward: float, up: float) -> Point:
        """A point from the end of its foot, in the turn of its front."""
        (x, y), a = self.foot[-1], self.angle[-1]
        return (x + forward * math.cos(a) - up * math.sin(a), y - forward * math.sin(a) - up * math.cos(a))


def _eye(d, c: Point, rx: float, ry: float, mode: str, look: Point = (0.5, 0.2), iris: RGBA = IRIS, lid: RGBA = FUR_DARK) -> None:
    if mode == "closed":
        K.line(d, [(c[0] + rx * math.cos(a), c[1] + ry * 0.45 * math.sin(a)) for a in (math.pi * k / 10 for k in range(11))], INK, 0.85)
        return
    if mode == "wince":
        K.line(d, [(c[0] - rx, c[1] - ry * 0.7), (c[0] + rx * 0.5, c[1]), (c[0] - rx, c[1] + ry * 0.7)], INK, 0.9)
        return
    big = 1.16 if mode == "wide" else 1.0
    K.oval(d, c, rx * big + 0.55, ry * big + 0.55, INK)
    K.oval(d, c, rx * big, ry * big, EYE_WHITE)
    k = 0.46 if mode == "wide" else 0.7
    at = (c[0] + look[0], c[1] + look[1])
    K.oval(d, at, rx * k, ry * k, iris)
    K.oval(d, at, rx * k * 0.56, ry * k * 0.56, INK)
    K.oval(d, (at[0] - rx * 0.26, at[1] - ry * 0.32), rx * 0.2, ry * 0.2, WHITE)
    if mode == "cross":
        # The lid comes down over it, lower toward the nose.
        K.poly(d, [(c[0] - rx - 0.9, c[1] - ry - 1.2), (c[0] + rx + 0.9, c[1] - ry - 1.2), (c[0] + rx + 0.9, c[1] - ry * 0.02), (c[0] - rx - 0.9, c[1] - ry * 0.55)], lid)
        K.line(d, [(c[0] - rx - 0.7, c[1] - ry * 0.55), (c[0] + rx + 0.7, c[1] - ry * 0.02)], INK, 1.0)


def _body(pose: Pose):
    spine = Spine(pose)
    dream, phase = float(pose["dream"]), float(pose["phase"])  # type: ignore[arg-type]
    flank, bud = str(pose["flank"]), str(pose["bud"])
    rears = float(pose["rear"]) > 1.0  # type: ignore[arg-type]
    on, neck = spine.on, spine.neck
    bump = 6.0 * dream

    def at(p: Point) -> Point:
        return K.at(p[0], p[1])

    # The front: the round of its chest, from its neck down to its foot.
    chest = [spine.back[-1], neck(8.0, 18.0), neck(13.6, 11.0), neck(14.6, 4.6), neck(12.6, 0.0)]
    tail = [spine.foot[0], (spine.foot[0][0] - 3.2, spine.foot[0][1] - 0.2), (spine.foot[0][0] - 4.2, spine.foot[0][1] - 2.4), spine.back[0]]
    outline = [at(p) for p in spine.back[:-1] + smooth(chest) + spine.foot[::-1] + smooth(tail)]
    bx, by = on(0.42)

    def shape(d) -> None:
        K.poly(d, outline, WHITE)
        if bump > 1.0:
            # The face on its back stands up out of the line of it.
            K.oval(d, K.at(bx, by - 0.6), bump + 1.0, bump, WHITE)
            K.poly(d, home([(bx - bump - 4.4, by + 2.6), (bx - bump - 1.6, by - 2.8), (bx - bump + 2.0, by - 3.0), (bx - bump + 1.4, by + 3.4)]), WHITE)

    def tufts(ts: Sequence[float], deep: float) -> List[Point]:
        """A ragged edge across it, from over its back to under its foot."""
        points = [on(ts[0], -0.4)]
        for i in range(7):
            points.append(on(ts[0] + (deep if i % 2 else 0.0), -0.12 + i * 0.2))
        points.append(on(ts[0], 1.4))
        return points

    def fill(d) -> None:
        d.rectangle([0, 0, K.canvas[0] * 2, K.canvas[1] * 2], fill=SKIN)
        # The fur of the dog starts in tufts: a mixed tone, and then the fur.
        front = [neck(24.0, -6.0), neck(24.0, 34.0)]
        K.poly(d, [at(p) for p in tufts((0.63,), 0.05) + front], mix(SKIN, FUR, 0.5))
        K.poly(d, [at(p) for p in tufts((0.7,), 0.06) + front], FUR)

    def detail(d) -> None:
        # One flat shade low on its side.
        low = [on(t, 0.68 + 0.05 * math.sin(math.tau * (2.0 * t - phase))) for t in (k / 24.0 for k in range(25))]
        K.poly(d, [at(p) for p in low[:17] + [on(k / 24.0, 1.1) for k in range(16, -1, -1)]], SKIN_SHADE)
        K.poly(d, [at(p) for p in low[16:] + [neck(16.0, 5.0), neck(16.0, -2.0)] + [on(k / 24.0, 1.1) for k in range(24, 15, -1)]], FUR_SHADE)
        # The saddle of the slug, with a round front edge.
        top = [on(t, -0.12) for t in (k / 20.0 for k in range(1, 14))]
        edge = smooth([on(t, k) for t, k in ((0.65, -0.12), (0.65, 0.2), (0.6, 0.42), (0.5, 0.5), (0.36, 0.5), (0.22, 0.46), (0.1, 0.34), (0.05, -0.1))])
        K.poly(d, [at(p) for p in top + edge], SADDLE)
        for t, k, r in ((0.15, 0.24, 1.6), (0.25, 0.32, 2.2), (0.32, 0.12, 1.3), (0.54, 0.3, 2.0), (0.61, 0.1, 1.2), (0.48, 0.42, 1.0)):
            c = at(on(t, k))
            K.oval(d, c, r * 1.25, r * 1.08, SPOT)
            K.oval(d, c, r * 0.64, r * 0.56, SKIN_DARK)
            K.oval(d, (c[0] - r * 0.28, c[1] - r * 0.28), r * 0.2, r * 0.2, WHITE)
        # It is wet: one light along its back.
        K.line(d, [at(p) for p in smooth([on(t, 0.12) for t in (0.13, 0.18, 0.24)])], SKIN_LIGHT, 1.0)
        K.line(d, [at(p) for p in smooth([on(t, 0.1) for t in (0.5, 0.53, 0.56)])], SKIN_LIGHT, 0.9)
        # A few tufts in the fur.
        for t, k in ((0.8, 0.22), (0.88, 0.4), (0.78, 0.55)):
            p, a = on(t, k), -spine.angle[int(t * (Spine.COUNT - 1))]
            for sx in (-1.5, 0.0, 1.5):
                q = turned((sx, 0.0), math.degrees(a))
                r = turned((sx - 0.5, 2.4), math.degrees(a))
                K.line(d, [K.at(p[0] + q[0], p[1] + q[1]), K.at(p[0] + r[0], p[1] + r[1])], FUR_DARK, 0.65)
        # The pale chest under its chin.
        K.poly(d, home(smooth([neck(4.0, 20.0), neck(5.0, 12.0), neck(2.0, 6.0), neck(3.0, 0.0), neck(18.0, -3.0), neck(20.0, 16.0)], closed=True)), FUR_LIGHT)
        # The foot: a pale band, with ink along the ripple of its edge.
        ripple = []
        for k in range(61):
            t = k / 60.0
            wide = 4.0 + 0.9 * math.sin(math.tau * (5.0 * t - 2.0 * phase))
            if t <= 0.88:
                i = t / 0.88
                f, a = on(i, 1.0), spine.angle[int(i * (Spine.COUNT - 1))]
                ripple.append((f[0] - wide * math.sin(a), f[1] - wide * math.cos(a)))
            else:
                ripple.append(neck((t - 0.88) / 0.12 * 17.0, wide))
        under = [neck(18.0, -4.0)] + [on(k / 20.0, 1.25) for k in range(20, -1, -1)] + [(spine.foot[0][0] - 6.0, GROUND + 2.0)]
        K.poly(d, [at(p) for p in ripple + under], FOOT)
        K.line(d, [at(p) for p in ripple], INK, 0.75)
        if rears:
            # The rings of the foot show where it is off the ground.
            for t in (0.62, 0.72, 0.82, 0.92):
                f, a = on(t, 1.0), spine.angle[int(t * (Spine.COUNT - 1))]
                if a > 0.25:
                    K.line(d, [K.at(f[0], f[1]), K.at(f[0] - 2.4 * math.sin(a), f[1] - 2.4 * math.cos(a))], FOOT_DARK, 0.7)
        if dream > 0.35:
            # The two eyes in its flank. They do not look where its head looks.
            for t, k, r, look in ((0.27, 0.62, 2.7, (-0.5, 0.3)), (0.6, 0.64, 2.4, (0.5, -0.3))):
                _eye(d, at(on(t, k)), r, r * 0.92, flank, look, (120, 70, 150, 255), SKIN_DARK)
        if bump > 2.0:
            # The face on its back: fur, an ear, a muzzle, a nose, two eyes.
            K.oval(d, K.at(bx, by + 1.0), bump + 2.7, bump + 2.1, INK)
            K.oval(d, K.at(bx, by + 1.0), bump + 2.0, bump + 1.4, FUR)
            K.oval(d, K.at(bx + 3.4, by + 1.2), 3.2, 2.5, FUR_LIGHT)
            K.oval(d, K.at(bx + 5.2, by - 0.1), 1.3, 1.0, NOSE)
            K.poly(d, home(smooth([(bx - bump + 1.8, by - 3.4), (bx - bump - 1.8, by - 2.6), (bx - bump - 3.8, by + 2.4), (bx - bump - 1.0, by + 4.4), (bx - bump + 1.8, by + 1.0)], closed=True)), EAR)
            K.line(d, home(smooth([(bx - bump + 2.0, by - 3.4), (bx - bump + 2.2, by + 0.8), (bx - bump - 0.8, by + 4.6)])), INK, 0.7)
            for ex in (-1.8, 1.6):
                _eye(d, K.at(bx + ex, by - 1.9), 1.35, 1.45, bud, (0.3, 0.1))

    key = ("body", tuple((round(x, 1), round(y, 1)) for x, y in spine.back + spine.foot[-3:]), round(dream, 2), round(phase, 3), flank, bud)
    return K.solid(key, shape, fill, detail, outline=LINE, rim=0.0, shade=0.0), spine


# ---- The head ------------------------------------------------------------------


def _head(eyes: str, jaw: float, puff: float):
    """The head of the puppy, from its middle."""
    jaw, puff = round(jaw * 6) / 6, round(puff * 4) / 4
    drop = 8.5 * jaw
    chin = smooth([(-3.0, 7.0), (0.0, 9.6 + drop * 0.55), (6.6, 10.6 + drop), (11.6, 9.8 + drop * 0.86), (13.6, 7.4 + drop * 0.55), (14.0, 5.0)])

    def shape(d) -> None:
        K.oval(d, K.at(0.0, -1.0), 11.4, 10.8, WHITE)
        K.oval(d, K.at(2.0, 4.6), 9.6 + puff, 7.0 + puff, WHITE)
        K.oval(d, K.at(10.0, 4.0), 7.6 + 0.6 * puff, 5.8 + 0.8 * puff, WHITE)
        if jaw > 0.0:
            K.poly(d, home([(-3.0, 0.0)] + chin + [(8.0, 0.0)]), WHITE)

    def detail(d) -> None:
        # The flat shade under it, and the light on its brow.
        K.poly(d, home(smooth([(-13.0, 2.0), (-7.0, 5.4), (0.0, 8.0), (7.0, 9.4), (8.0, 24.0), (-14.0, 24.0)], closed=True)), FUR_SHADE)
        K.oval(d, K.at(1.4, -3.4), 5.8, 6.2, mix(FUR, FUR_DARK, 0.72))
        curve(d, [(-5.4, -8.4), (-2.4, -10.0), (0.8, -10.0)], FUR_LIGHT, 1.1)
        if jaw > 0.0:
            # The open mouth: its lower jaw, the dark of it and its tongue.
            K.poly(d, home([(-2.0, 7.0)] + chin + [(16.0, 5.0)]), FUR_LIGHT)
            inner = smooth([(2.4, 8.0), (3.6, 9.4 + drop * 0.5), (7.2, 9.2 + drop * 0.86), (11.0, 8.4 + drop * 0.74), (12.8, 6.0), (8.0, 5.0)], closed=True)
            K.poly(d, home(inner), MOUTH)
            K.line(d, home(inner + inner[:1]), INK, 0.8)
            K.oval(d, K.at(7.4, 7.6 + drop * 0.72), 3.0, 1.5 + 1.0 * jaw, TONGUE)
        # The muzzle, over the mouth.
        K.oval(d, K.at(10.4 + 0.3 * puff, 4.4), 7.0 + 0.9 * puff, 4.9 + 1.2 * puff, FUR_LIGHT)
        if jaw > 0.0:
            curve(d, [(1.6, 7.6), (5.0, 8.8), (9.4, 9.0), (13.6, 8.0), (15.6, 5.4)], INK, 0.9)
        else:
            curve(d, [(15.8, 3.6), (15.0, 6.2), (11.8, 8.2 + 0.4 * puff), (7.6, 8.4 + 0.4 * puff), (4.8, 6.8)], INK, 0.9)
        for x, y in ((8.8, 5.0), (10.8, 6.0), (11.2, 4.0)):
            K.oval(d, K.at(x, y), 0.42, 0.42, FUR_DARK)
        K.oval(d, K.at(15.8, 1.4), 2.9, 2.3, NOSE)
        K.oval(d, K.at(15.0, 0.6), 0.9, 0.6, (150, 140, 162, 255))
        _eye(d, K.at(9.2, -4.4), 2.5, 3.0, eyes, (0.5, 0.3), lid=FUR)
        _eye(d, K.at(1.8, -3.2), 3.6, 4.0, eyes, (0.8, 0.3), lid=mix(FUR, FUR_DARK, 0.72))
        if eyes in ("open", "wide"):
            curve(d, [(-1.8, -8.2), (1.6, -9.0), (4.8, -7.8)], INK, 0.9)

    return K.solid(("head", eyes, jaw, puff), shape, FUR, detail, outline=LINE, rim=0.0, shade=0.0)


def _ear(near: bool):
    s = 1.06 if near else 0.84
    line = smooth([(1.4, -1.8), (-3.4, -0.6), (-7.4, 5.4), (-8.4, 12.4), (-6.0, 17.6), (-2.2, 17.4), (0.8, 11.0), (3.2, 3.4)], closed=True)

    def shape(d) -> None:
        K.poly(d, home(line, s), WHITE)

    def detail(d) -> None:
        K.poly(d, home(smooth([(3.4, 3.0), (0.0, 7.0), (-3.0, 12.0), (-5.0, 19.0), (6.0, 18.0)], closed=True), s), EAR_DARK if near else INK)
        if near:
            curve(d, [(-3.6 * s, 2.8 * s), (-5.4 * s, 6.4 * s), (-6.0 * s, 10.0 * s)], mix(EAR, FUR, 0.45), 1.0)

    return K.solid(("ear", near), shape, EAR if near else EAR_DARK, detail, outline=LINE, rim=0.0, shade=0.0)


def _tongue(out: float, room: float):
    """It hangs, and stops over the ground: ``room`` is how far down that is."""
    long = max(2.5, min(3.0 + 6.0 * round(out * 4) / 4, round(room)))

    def shape(d) -> None:
        K.rrect(d, K.home[0] - 2.4, K.home[1] - 0.8, K.home[0] + 2.4, K.home[1] + long, 2.2, WHITE)

    def detail(d) -> None:
        curve(d, [(0.0, 0.0), (0.1, long * 0.4), (0.0, long - 2.0)], TONGUE_DARK, 0.7)

    return K.solid(("tongue", long), shape, TONGUE, detail, outline=LINE * 0.85, rim=0.0, shade=0.0)


def _stalk(line: Tuple[Point, ...], near: bool):
    def shape(d) -> None:
        K.line(d, home(line), WHITE, 2.4)
        for p in line:
            K.oval(d, K.at(*p), 1.2, 1.2, WHITE)

    return K.solid(("stalk", line, near), shape, SKIN if near else SKIN_SHADE, None, outline=LINE * 0.85, rim=0.0, shade=0.0)


def _stalk_eye(mode: str):
    def shape(d) -> None:
        K.oval(d, K.at(0.0, 0.0), 2.9, 2.9, WHITE)

    def detail(d) -> None:
        _eye(d, K.at(0.2, 0.0), 2.1, 2.2, "open" if mode in ("wide", "cross") else mode, (0.4, 0.0), (60, 110, 110, 255))

    return K.solid(("stalk_eye", mode), shape, SKIN, detail, outline=LINE * 0.85, rim=0.0, shade=0.0)


def _carrot_dream():
    def paint(d) -> None:
        for x, y, r in ((9, 17, 1.9), (6, 13, 2.8), (0, 0, 13)):
            K.oval(d, K.at(x, y), r + 0.85, r + 0.85, INK)
            K.oval(d, K.at(x, y), r, r, (247, 248, 230, 255))
        K.poly(d, home([(2, -3), (0, -10), (4, -7), (7, -10), (6, -6), (10, -5), (4, -2)]), (49, 129, 76, 255))
        K.poly(d, home([(-8, 9), (-2, -5), (1, -6), (6, -3), (6, 0)]), INK)
        K.poly(d, home([(-6, 7), (-1, -4), (1, -5), (5, -2), (5, -0.5)]), (232, 98, 28, 255))
        K.poly(d, home([(-3, 1), (0, -4), (2, -3)]), (255, 181, 67, 255))

    return K.piece(("carrot_dream",), paint)


def _star():
    def paint(d) -> None:
        for size, colour in ((4.4, INK), (3.0, STAR)):
            K.poly(d, home([(size * (1.0 if k % 2 == 0 else 0.5) * math.sin(math.pi * k / 5), -size * (1.0 if k % 2 == 0 else 0.5) * math.cos(math.pi * k / 5))
                            for k in range(10)]), colour)

    return K.piece(("star",), paint)


# ---- The rows ------------------------------------------------------------------


def _loop(i: int, n: int) -> Tuple[float, float, float]:
    ph = i / max(1, n)
    return ph, math.sin(math.tau * ph), math.cos(math.tau * ph)


def _idle(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    return P(phase=ph, tall=1.0 + 0.035 * s, head=(-0.6 * s, 1.5 * s), ear=2.5 * c, stalk=7.0 * s, tongue=0.7 + 0.3 * abs(s),
             eyes="closed" if i == n - 2 else "open", flank="closed" if i == 2 else "open")


def _sleep(i: int, n: int) -> Pose:
    """Its chin is on the floor, its eyes are shut and its stalks hang. It
    breathes, and the face on its back opens an eye for a moment."""
    ph, s, c = _loop(i, n)
    return P(phase=ph, amp=0.02, tall=0.90 + 0.055 * s, reach=1.0 * s, head=(0.5 - 0.5 * s, 13.0), ear=-2.0 + 2.0 * c, stalk=58.0 + 5.0 * s,
             tongue=0.35, eyes="closed", puff=0.5 + 0.5 * s, flank="open" if i in (6, 7) else "closed", bud="closed")


def _walk(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    return P(phase=ph, amp=0.17, tall=1.0 - 0.04 * s, reach=3.0 * s, tail=3.0 * c, head=(-0.8 * c, 3.0 * c), ear=9.0 * c, stalk=-14.0 + 6.0 * s,
             eyes="cross", bud="open" if i in (4, 5) else "closed", flank="closed" if i == 7 else "open")


def _cry(i: int, n: int) -> Pose:
    shake = 1.6 if i % 2 else -1.6
    low = P(tall=0.9, tail=8.0, reach=-3.0, head=(3.0, 16.0), ear=-12.0, stalk=-30.0, eyes="closed", puff=1.0)
    up = P(tall=1.02, rear=34.0, bend=0.5, head=(-1.0, -34.0), ear=30.0, stalk=24.0, eyes="closed", jaw=1.0, flank="wide", bud="wide")
    howl = dict(up, head=(-1.0, -34.0 + shake), ear=32.0 + 2.0 * shake)
    down = P(eyes="cross", flank="open", bud="open", head=(0.0, 4.0), stalk=-10.0)
    if 7 <= i <= n - 4:
        return howl
    return keys(i / (n - 1), [(0.0, P()), (0.2, low), (0.3, low), (0.45, up), ((n - 4) / (n - 1), up), (1.0, down)])


def _slam_tell(i: int, n: int) -> Pose:
    shake = 1.2 if i % 2 else -1.2
    down = P(tall=0.92, tail=8.0, head=(3.0, 10.0), stalk=-20.0, eyes="cross", flank="wide")
    up = P(tall=1.0, tail=10.0, rear=66.0, bend=0.3, head=(0.0, -30.0), ear=20.0, stalk=16.0, eyes="cross", jaw=0.5, flank="wide", bud="wide")
    pose = keys(i / (n - 1), [(0.0, down), (0.16, down), (0.7, up), (1.0, up)])
    if i >= n - 3:
        pose = dict(pose, head=(0.0, -30.0 + shake))
    return pose


def _slam(i: int, n: int) -> Pose:
    fall = P(tall=1.0, tail=4.0, rear=26.0, bend=0.36, head=(0.0, -4.0), ear=66.0, stalk=60.0, eyes="cross", jaw=0.6, bud="wide")
    flat = P(tall=0.62, reach=10.0, head=(4.0, 12.0), ear=34.0, stalk=-60.0, eyes="wince", flank="wide", bud="wide")
    back = P(tall=0.92, reach=4.0, head=(1.0, 6.0), ear=8.0, stalk=-14.0, eyes="cross")
    return keys(i / (n - 1), [(0.0, fall), (0.17, flat), (0.5, flat), (1.0, back)])


def _shake_tell(i: int, n: int) -> Pose:
    # The foot stays flat as a wave goes from the tail to the head.
    u = i / (n - 1)
    brace = u * u * (3.0 - 2.0 * u)
    return P(phase=u, amp=0.04 + 0.11 * brace, tall=1.0 - 0.15 * brace,
             head=(-3.0 * brace, 9.0 * brace), puff=brace, eyes="wince",
             ear=32.0 * brace, stalk=-28.0 * brace, flank="wide")


def _shake(i: int, n: int) -> Pose:
    # The ears and stalks follow the head a quarter cycle later.
    phase = 2.0 * i / n
    swing = math.sin(math.tau * phase)
    trail = -math.cos(math.tau * phase)
    return P(phase=phase, amp=0.14, tall=0.92 + 0.09 * trail,
             head=(9.0 * swing, 3.0 + 5.0 * trail), reach=4.0 * swing,
             ear=22.0 + 42.0 * trail, stalk=44.0 * trail, tail=-6.0 * swing,
             tongue=0.45, jaw=0.5, eyes="closed", flank="closed")


def _rush_tell(i: int, n: int) -> Pose:
    # Its chin goes down, its back goes up, and its tail end wags.
    wag = 2.4 if i % 2 else -2.4
    low = P(tall=1.24, tail=20.0, reach=-2.0, head=(5.0, 6.0), ear=-10.0, stalk=-44.0, eyes="cross", flank="wide", bud="open")
    pose = keys(min(1.0, i / 4.0), [(0.0, P(eyes="cross")), (1.0, low)])
    return dict(pose, tail=float(pose["tail"]) + (wag if i >= 3 else 0.0))  # type: ignore[arg-type]


def _rush(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    return P(phase=ph, amp=0.07, tall=0.72, tail=-2.0, reach=9.0, head=(7.0 + 0.7 * s, 5.0), ear=62.0 + 9.0 * c, stalk=-78.0 + 6.0 * s, tongue=0.6 + 0.4 * abs(s),
             eyes="cross", flank="wide", bud="wide", jaw=0.34)


def _spit_tell(i: int, n: int) -> Pose:
    u = i / (n - 1)
    return keys(u, [(0.0, P(eyes="wide")), (0.4, P(tall=1.05, tail=8.0, reach=-4.0, head=(-1.0, -10.0), ear=10.0, stalk=10.0, puff=0.5, eyes="closed")),
                    (1.0, P(tall=1.1, tail=10.0, reach=-6.0, head=(-2.0, -22.0), ear=18.0, stalk=26.0, puff=1.0, eyes="closed", bud="wide"))])


def _spit(i: int, n: int) -> Pose:
    out = P(tall=0.94, reach=6.0, head=(0.0, -12.0), ear=30.0, stalk=-30.0, jaw=1.0, eyes="wince", flank="wide", bud="wide")
    return keys(i / (n - 1), [(0.0, out), (0.5, out), (1.0, P(jaw=0.0, eyes="cross", head=(0.0, 2.0)))])


def _dazed(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    return P(phase=ph, tall=0.9 + 0.03 * s, head=(4.0 + 0.8 * c, 7.0 + 5.0 * s), ear=6.0 * s, stalk=34.0 * s, tongue=1.0, eyes="wide" if i % 4 < 2 else "wince", flank="closed", bud="wide")


def _rest(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    return P(phase=ph, amp=0.02, tall=0.68 + 0.025 * s, tail=2.4 * s, reach=4.0,
             head=(4.0, 3.0 + c), ear=10.0 + 2.0 * c, stalk=22.0 + 5.0 * s,
             eyes="open" if i in (5, 6) else "closed", flank="closed", tongue=0.25)


def _lie_down(i: int, n: int) -> Pose:
    tuck = P(tall=0.83, tail=5.0, reach=-2.0, head=(0.0, -4.0), ear=-6.0,
             stalk=-20.0, eyes="closed", flank="closed")
    settle = P(tall=0.62, tail=-1.0, reach=5.0, head=(5.0, 7.0), ear=20.0,
               stalk=36.0, eyes="closed", flank="closed", tongue=0.4)
    return keys(i / max(1, n - 1), [(0.0, _dazed(7, 8)), (0.28, tuck), (0.76, settle), (1.0, _rest(0, 8))])


def _petted(i: int, n: int) -> Pose:
    ph, s, c = _loop(i, n)
    # The forehead stays under the hand as the tail and ears move.
    return P(phase=ph, amp=0.045, tall=0.74, tail=4.5 * s, reach=4.0,
             head=(0.0, -4.0), ear=9.0 * c, stalk=-10.0 + 8.0 * s,
             eyes="closed", flank="closed", tongue=0.65 + 0.25 * c)


def _hurt(i: int, n: int) -> Pose:
    struck = P(amp=0.0, tall=1.22, tail=10.0, reach=-4.0, head=(-2.0, -14.0), ear=30.0, stalk=30.0, eyes="wince", flank="wide", bud="wide")
    back = P(amp=0.0, tall=1.08, tail=3.0, reach=-1.0, head=(-0.6, -5.0), ear=8.0, stalk=10.0, eyes="wince", flank="open", bud="open")
    return keys(i / max(1, n - 1), [(0.0, P(eyes="wide", flank="wide", bud="wide", ear=14.0)), (0.34, struck), (0.67, struck), (1.0, back)])


def _death(i: int, n: int) -> Pose:
    hit = P(amp=0.0, tall=1.1, rear=30.0, bend=0.44, tail=6.0, head=(-2.0, -26.0), ear=30.0, stalk=30.0, eyes="wince", flank="wide", bud="wide", jaw=0.7)
    sag = P(amp=0.0, tall=0.74, tail=1.0, reach=4.0, head=(5.0, 10.0), ear=14.0, stalk=64.0, tongue=0.8, eyes="wince", flank="closed", bud="closed", dream=0.6)
    flat = P(amp=0.0, tall=0.46, tail=-3.0, reach=8.0, head=(9.0, 8.0), ear=24.0, stalk=96.0, tongue=1.0, eyes="closed", flank="closed", bud="closed", dream=0.0)
    return keys(i / max(1, n - 1), [(0.0, hit), (0.3, hit), (0.6, sag), (0.9, flat), (1.0, flat)])


POSES = {"rest": _rest, "lie_down": _lie_down, "petted": _petted, "idle": _idle, "sleep": _sleep, "walk": _walk, "cry": _cry, "slam_tell": _slam_tell, "slam": _slam, "shake_tell": _shake_tell, "shake": _shake, "rush_tell": _rush_tell, "rush": _rush,
         "spit_tell": _spit_tell, "spit": _spit, "dazed": _dazed, "hurt": _hurt, "death": _death}


def _render_frame(anim: str, i: int, n: int) -> Image.Image:
    pose = POSES[anim](i, n)
    img = K.new_frame()
    body, spine = _body(pose)
    lift, tilt = pose["head"]  # type: ignore[misc]
    tall = float(pose["tall"])  # type: ignore[arg-type]
    up = 18.4 * min(1.06, 0.3 + 0.7 * tall)
    x, y = spine.neck(10.0, up)
    lean = -math.degrees(spine.angle[-1]) * 0.45
    turn = float(tilt) + lean
    # Its chin stays over the ground.
    y = min(y + float(lift), GROUND - 11.4 - 6.0 * float(pose["jaw"]))  # type: ignore[arg-type]
    ear, sway, eyes = float(pose["ear"]), float(pose["stalk"]), str(pose["eyes"])  # type: ignore[arg-type]
    phase = math.tau * float(pose["phase"])  # type: ignore[arg-type]

    def on_head(px: float, py: float) -> Point:
        p = turned((px, py), turn)
        return (x + p[0], y + p[1])

    K.place(img, _ear(False), on_head(5.6, -8.4), "far_ear", turn + ear * 0.6 - 10.0)
    stalks = []
    for k, root in enumerate(((4.4, -9.6), (-2.6, -10.2))):
        line = [(0.0, 0.0)]
        a = math.radians(-90.0 + turn + 0.35 * sway + (9.0 if k == 0 else -9.0))
        for j in range(5):
            a += math.radians(sway * 0.13 + 4.0 * math.sin(phase + j * 0.8 + k))
            line.append((round(line[-1][0] + 2.5 * math.cos(a), 1), round(line[-1][1] + 2.5 * math.sin(a), 1)))
        base = on_head(*root)
        K.place(img, _stalk(tuple(line), k == 1), base, f"stalk_{k}", 0.0)
        stalks.append((base[0] + line[-1][0], base[1] + line[-1][1]))
    K.place(img, body, (0.0, 0.0), "body")
    out = float(pose["tongue"])  # type: ignore[arg-type]
    K.place(img, _head(eyes, float(pose["jaw"]), float(pose["puff"])), (x, y), "head", turn)  # type: ignore[arg-type]
    if out > 0.05:
        drop = 5.0 * float(pose["jaw"])  # type: ignore[arg-type]
        at = on_head(10.6, 8.6 + drop)
        K.place(img, _tongue(out, GROUND - at[1] - 1.0), at, "tongue", turn * 0.5 + (60.0 if anim == "rush" else 0.0))
    for k, end in enumerate(stalks):
        K.place(img, _stalk_eye(eyes), end, f"stalk_eye_{k}", 0.0)
    K.place(img, _ear(True), on_head(-5.8, -6.8), "near_ear", turn * 0.8 + ear)
    if anim == "sleep":
        K.place(img, _carrot_dream(), (83.0, 24.0 + 1.6 * math.sin(math.tau * i / n)), "carrot_dream", 0.0)
    if anim == "dazed" or (anim == "hurt" and 0 < i < n - 1):
        for k in range(3):
            a = math.tau * (k / 3.0 + i / n)
            K.place(img, _star(), (x - 1.0 + 15.0 * math.cos(a), y - 24.0 + 4.0 * math.sin(a)), f"star_{k}", 0.0)
    return K.downsample(img)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    return _render_frame(animation, frame_idx, nframes)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    # Scratch the cheek just below the muzzle. The tongue moves beside the hand.
    contacts = {row: ("head", (120.5 * K.out[0] / FRAME_SIZE[0], y * K.out[1] / FRAME_SIZE[1]))
                for row, y in (("rest", 77.5), ("petted", 73.5))}
    return K.render(TARGET_NAME, ROWS, _render_frame, out_dir, ACTOR_METADATA, BODY_BOX, pose_contacts=contacts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render the Great Puppy Slug sprite target.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[2] / "generated" / TARGET_NAME)
    for path in render(parser.parse_args(argv).out_dir):
        print(path)
    return 0


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA, "sheet_files": SHEET_FILES}}


if __name__ == "__main__":
    raise SystemExit(main())
