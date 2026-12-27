"""Sprite generator for the Inugami: Wolfenstein's head, risen as a spirit.

Jon (2026-10-20): "an additional phase to Wolfenstein where the head
resurrects as an inugami and you fight the floating spectral head as an
additional boss".

The story: the regime sewed a wolf's head onto a soldier's body and gave it
orders. When the body dies, the wolf is free at last: the stitches round the
neck pop, the head tears itself off the body, and the ghost fire of an
inugami (the dog spirit of the old stories, made from a dog's severed head)
catches in it. It is a hunting dog of the regime, set free (Jon, 2026-10-22:
"it just doesn't have a strong boss identity"): it stalks you, it lunges, it
pounces, it calls his lightning down on the floor, and the leash they kept
it on is a ghost chain it cracks along the floor.

The look. It is HIS head: the same skull, jaw, ears, eyes and brain in a jar
(``wolfenstein.WolfHead``), drawn in the ink of a spirit (``SPIRIT``): a red
spectral glow (Jon, 2026-10-20), rose fur, a maroon outline, eyes that burn
pale gold with black points in them, a mouth lit from inside. The torn stitches hang from under its ruff, and ghost
fire streams from where the neck was. It is a little transparent. When it
dies the fire goes out of it, the spirit leaves as a wisp, and what is left
on the floor is his head again, in its own colours.

It faces right. There is no drop shadow. The glow round it is part of the
spirit, not a shadow on a floor.

Its ward (Jon, 2026-10-24: "default inugami should not have ghost fire around
its head, we should add them only during the chase where the wolf is
effectively invincible"): the four blue hitodama circle it only in the
``ward_`` rows, which the fight draws while the ward is lit (the chase). The
ward kindles in ``ward_kindle``, Morinu's spell holds it in ``ward_bound``, and
it breaks in ``dispel``. Her talismans are not in its rows: they are the game's
worn gear ``morinu_ofuda`` (Jon, 2026-10-29), which it wears from when they
strike it until it dies, over whatever row it is drawn in. His lightning is still in it: ``storm_tell``.

Rows: the rise (the head comes off the body; it is his own head until the
fire catches), the float, the drift and the hunt, its crash out of the arena,
and a tell and a strike row for each move of its fight
(``ambition_content_modules::inugami`` draws them by name). The chain's tip
and the lightning's bolts are the game's (sparks and rays); a row draws the
chain from the neck to the bottom of its frame.
"""

from __future__ import annotations

import functools
import math
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image

from ...authoring import rigdoc
from ...authoring.texel_density import published_frame
from ._ai_era_kit import OUTLINE, WHITE, RGBA, Kit, Point, Pose, keys, lerp, mix, turned
from . import _person_rig as R
from . import wolfenstein as W
from ...authoring.rig import smoothstep

TARGET_NAME = "wolfenstein_inugami"
DISPLAY_NAME = "Inugami Wolfenstein"

#: The frame, in its own pixels. The head is drawn ``ZOOM`` frame pixels to a
#: pixel of his head (his head kit draws it 1.2 to one of his 320 px frame).
FRAME_SIZE = (256, 256)
ZOOM = 2.0
#: The body the game moves, in the head's own pixels from its middle: the
#: skull, the muzzle, the ruff and the jar (not the ears or the fire).
BODY_HEAD_PX = (-20.0, -38.0, 26.0, 17.0)
#: Where the middle of the head is at rest: the body box is then in the
#: middle of the frame.
REST_AT: Point = (FRAME_SIZE[0] / 2.0 - (BODY_HEAD_PX[0] + BODY_HEAD_PX[2]) / 2.0 * ZOOM,
                  FRAME_SIZE[1] / 2.0 - (BODY_HEAD_PX[1] + BODY_HEAD_PX[3]) / 2.0 * ZOOM)
#: Its body box stands this many world units tall in the fight
#: (``boss_profiles.ron``, ``wolfenstein_inugami``): a giant head (Jon,
#: 2026-10-20: "so it's a giant head"), half as tall again as he stood. At the
#: game's texel density its frames would be some 1700 px. It is published at
#: ``DENSITY``, the median character's: its frame (830 px) with its art's
#: margin then fits the largest impostor cell (1152 px), which its hit flash
#: and its fades are drawn in.
WORLD_HEIGHT = 212.0
DENSITY = 1.68
OUT = published_frame(FRAME_SIZE, (BODY_HEAD_PX[3] - BODY_HEAD_PX[1]) * ZOOM, WORLD_HEIGHT, DENSITY)
SUPERSAMPLE = 2

# ---- The ink of a spirit -------------------------------------------------------

INK: RGBA = (58, 8, 22, 255)
#: Its fire is the ghost fire that came out of his neck.
FIRE_OUT, FIRE_MID, FIRE_CORE = W.GHOST_OUT, W.GHOST_MID, W.GHOST_CORE
GLOW: RGBA = (255, 70, 80, 255)
#: The onibi round it are blue (Jon, 2026-10-20: "the spirits around the
#: head should be blue"): cold fire about the red head.
ONIBI_OUT: RGBA = (70, 120, 255, 210)
ONIBI_MID: RGBA = (130, 210, 255, 235)
ONIBI_CORE: RGBA = (236, 250, 255, 255)
#: The leash: a ghost chain, fire in the shape of links.
CHAIN_OUT: RGBA = (230, 40, 64, 255)
CHAIN_CORE: RGBA = (255, 226, 196, 255)
RING: RGBA = (255, 214, 206, 255)
RING_DARK: RGBA = (176, 24, 48, 255)
THREAD: RGBA = (120, 22, 40, 255)

#: His head as a spirit: the same pieces as his own head, in a red spectral
#: ink (Jon, 2026-10-20: "a red spectral glow").
SPIRIT = W.HeadInk(
    "spirit",
    FUR=(236, 128, 132, 255), FUR_DARK=(196, 70, 88, 255), FUR_DEEP=(122, 24, 50, 255), FUR_LIGHT=(255, 214, 206, 255),
    EAR_INNER=(255, 160, 150, 255), NOSE=(70, 10, 26, 255), NOSE_LIGHT=(210, 110, 120, 255),
    GUM=(255, 150, 90, 255), MOUTH=(60, 6, 20, 255), TONGUE=(255, 196, 120, 255), TONGUE_LINE=(220, 100, 70, 255), TOOTH=(255, 240, 232, 255),
    EYE_WHITE=(255, 246, 200, 255), VEIN=(255, 120, 60, 255), IRIS=(40, 0, 8, 255), GLAZE=(220, 160, 160, 255), GLAZE_PUPIL=(140, 60, 70, 255),
    ARC_GLOW=W.ARC_GLOW, ARC_CORE=W.ARC_CORE, SERUM=W.SERUM, SERUM_CORE=W.SERUM_CORE, STITCH=THREAD, OUTLINE=INK,
    BRAIN=(255, 176, 186, 255), BRAIN_SHADE=(214, 110, 130, 255), BRAIN_LIGHT=(255, 226, 230, 255), BRAIN_FISSURE=(176, 70, 96, 255),
    JAR_FLUID=(255, 110, 110, 120), JAR_FLUID_TOP=(255, 190, 180, 150), JAR_GLASS_EDGE=(255, 190, 190, 255), GLASS=(255, 222, 222, 255),
    BUBBLE=(255, 236, 230, 200), GLINT=W.GLINT, GLINT_FAINT=W.GLINT_FAINT, BOLT=(220, 150, 160, 255), BOLT_DARK=(140, 60, 80, 255),
    COLLAR_LIGHT=(255, 210, 210, 255),
)
#: How much its bloodshot eyes show in its own frames: none (the game shows
#: them as much as it is hurt). A preview may set it to see them.
WOUNDED_PREVIEW = 0.0
#: As a spirit it is a little transparent: the whole head fades as one
#: picture, so its pieces do not show through each other.
SPIRIT_OPACITY = 0.9

#: The frame's kit, and a kit for each ink of the head (a kit's outline is
#: its ink).
K = Kit(FRAME_SIZE, SUPERSAMPLE, out=OUT)
LIVING_HEAD = W.WolfHead(Kit(FRAME_SIZE, SUPERSAMPLE, out=OUT, zoom=ZOOM), W.LIVING)
SPIRIT_HEAD = W.WolfHead(Kit(FRAME_SIZE, SUPERSAMPLE, out=OUT, zoom=ZOOM, ink=INK), SPIRIT)

#: Where the neck was, in head pixels: the fire comes out of it.
NECK: Point = (-1.0, 15.0)
#: The tip of its nose, in head pixels.
NOSE_TIP: Point = (25.0, -1.0)


def _r(v: float, step: float = 1.0) -> float:
    """``v`` on a grid: a piece painted for one frame is the piece of every
    frame that rounds the same."""
    return round(v / step) * step


def _head_point(pose: Pose, p: Point) -> Point:
    """A point of the head (head pixels from its middle) in the frame."""
    at = pose["at"]
    q = turned((p[0] * ZOOM, p[1] * ZOOM * float(pose["sq"])), float(pose["rot"]))  # type: ignore[arg-type]
    return (REST_AT[0] + at[0] + q[0], REST_AT[1] + at[1] + q[1])  # type: ignore[index]


# ---- Pieces --------------------------------------------------------------------


def _tongue_of_fire(length: float, width: float, bend: float):
    """A tongue of ghost fire from ``home`` along +x: ``length`` long,
    ``width`` wide at its root, bent ``bend`` (frame pixels) to one side at
    its tip. Three layers: the red outside, the bright middle, the white core."""
    length, width, bend = _r(length, 2.0), _r(width, 1.0), _r(bend, 2.0)

    def side(scale: float, sign: float) -> List[Point]:
        out = []
        for k in range(9):
            t = k / 8.0
            w = width * scale * (1.0 - t) ** 0.7 * (0.75 + 0.5 * math.sin(math.pi * min(1.0, t * 1.6)))
            out.append(K.at(t * length * (0.6 + 0.4 * scale), bend * t * t + sign * w * 0.5))
        return out

    def paint(d) -> None:
        for scale, colour in ((1.0, FIRE_OUT), (0.62, FIRE_MID), (0.3, FIRE_CORE)):
            K.poly(d, side(scale, 1.0) + side(scale, -1.0)[::-1], colour)

    return K.piece(("fire", length, width, bend), paint)


def _flame(img: Image.Image, length: float, width: float, bend: float, at: Point, name: str, degrees: float,
           shape: Tuple[float, float] = (128.0, 36.0)) -> None:
    """Draw a tongue of ghost fire at ``at``: one shape in a few bends,
    stretched to its size, so its flicker costs no pictures. ``shape`` is the
    painted length and width, near the largest it is drawn."""
    painted = _tongue_of_fire(*shape, _r(bend / max(width, 1.0) * shape[1], shape[1] / 9.0))
    K.place(img, painted, at, name, degrees, round(width / shape[1], 3), scale_x=round(length / shape[0], 3))


def _wisp(size: float, flick: int = 0):
    """A ball of blue ghost fire (an onibi): a round white heart, and its flame
    licking up from it in three tongues. ``flick`` (0-2) bends the tongues."""
    size = _r(size, 1.0)
    flick = flick % 3

    def paint(d) -> None:
        lean = (-0.35, 0.0, 0.35)[flick]
        for scale, colour in ((1.0, ONIBI_OUT), (0.72, ONIBI_MID), (0.42, ONIBI_CORE)):
            r = size * scale
            for dx, tall in ((-0.55, 1.5), (0.5, 1.7), (0.0, 2.6)):
                base = r * dx
                K.poly(d, [K.at(base - r * 0.55, -r * 0.2), K.at(base + r * lean, -size * tall * scale), K.at(base + r * 0.55, -r * 0.2)], colour)
            K.oval(d, K.at(0.0, 0.0), r, r, colour)

    return K.piece(("wisp", size, flick), paint)


def _hitodama(size: float):
    """A small blue spirit (a hitodama): a round head of cold fire and its tail
    behind it, along -x (placed turned to the way it goes)."""
    size = _r(size, 1.0)

    def tail(scale: float) -> List[Point]:
        # A tail that waves as it thins, from the top of the head round the back.
        r = size * scale
        up = [K.at(-size * 4.6 * t * scale, -r * (1.0 - t) ** 0.8 + size * 0.5 * math.sin(t * 5.0) * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        down = [K.at(-size * 4.0 * t * scale, r * (1.0 - t) ** 1.2 + size * 0.5 * math.sin(t * 5.0) * t) for t in (1.0, 0.75, 0.5, 0.25, 0.0)]
        return up + down

    def paint(d) -> None:
        # Its cold light round it, then its fire, in three layers.
        for k, alpha in enumerate((14, 26)):
            K.oval(d, K.at(0.0, 0.0), size * (2.2 - 0.5 * k), size * (2.2 - 0.5 * k), ONIBI_MID[:3] + (alpha,))
        for scale, colour in ((1.0, ONIBI_OUT), (0.68, ONIBI_MID), (0.38, ONIBI_CORE)):
            K.poly(d, tail(scale), colour)
            K.oval(d, K.at(0.0, 0.0), size * scale, size * scale, colour)

    return K.piece(("hitodama", size), paint)


def _arc(p0: Point, p1: Point, seed: int):
    """His lightning from ``p0`` to ``p1`` (frame points): a jagged line,
    blue-white, in a glow, about ``home`` at ``p0``: place it at ``p0``."""
    p0 = (_r(p0[0], 2.0), _r(p0[1], 2.0))
    p1 = (_r(p1[0], 2.0), _r(p1[1], 2.0))
    seed = seed % 12

    def paint(d) -> None:
        pts = []
        steps = 7
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        for k in range(steps + 1):
            t = k / steps
            off = 0.0 if k in (0, steps) else 7.0 * math.sin(seed * 1.7 + k * 2.9)
            pts.append((dx * t + nx * off, dy * t + ny * off))
        K.line(d, [K.at(*q) for q in pts], W.ARC_GLOW[:3] + (150,), 5.0)
        K.line(d, [K.at(*q) for q in pts], W.ARC_CORE, 1.8)

    return K.piece(("arc", p0, p1, seed), paint)


def _glow(radius: float):
    """The cold light round the spirit: rings that fade outward."""
    radius = _r(radius, 2.0)

    def paint(d) -> None:
        for k, alpha in enumerate((14, 18, 24, 30)):
            r = radius * (1.0 - 0.14 * k)
            K.oval(d, K.at(0.0, 0.0), r, r * 0.92, GLOW[:3] + (alpha,))

    return K.piece(("glow", radius), paint)


def _chain(drop: float, reach: float, links: float = 1.0):
    """The broken leash: links of ghost fire from ``home`` ``drop`` frame
    pixels down to the floor, then along it to ``reach`` (behind the head
    when it is less than 0). The chain is always ``CHAIN_LONG``: what the
    reach does not take lies in waves. Only the first ``links`` of it (0-1)
    is drawn: the chain unrolls."""
    drop, reach, links = _r(drop, 2.0), _r(reach, 6.0), _r(links, 0.1)
    step = 12.0
    side = -1.0 if reach < 0.0 else 1.0
    # The slack in it: 0 pulled straight, 1 all in a heap.
    loose = 1.0 - min(1.0, (drop + abs(reach)) / CHAIN_LONG)

    def path(t: float) -> Point:
        """The point ``t`` (0-1) along the chain: down, round the bend, out."""
        turn = 0.35
        if t < turn:
            u = t / turn
            return (reach * 0.12 * u * u, drop * math.sin(u * math.pi / 2.0))
        u = (t - turn) / (1.0 - turn)
        wave = math.sin(u * math.pi * 3.0)
        # It lies on the floor: a wave of it only ever rises.
        return (reach * (0.12 + 0.88 * u) + side * 6.0 * loose * wave, drop - 9.0 * loose * abs(wave))

    def ring(d, c: Point, angle: float, rx: float, ry: float, colour: RGBA, width: float) -> None:
        ca, sa = math.cos(angle), math.sin(angle)
        pts = []
        for k in range(12):
            a = math.tau * k / 12.0
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append(K.at(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca))
        K.line(d, pts + [pts[0]], colour, width)

    def paint(d) -> None:
        whole = int(CHAIN_LONG / step)
        for k in range(max(1, int(whole * links))):
            t = (k + 0.5) / whole
            c, before, after = path(t), path(t - 0.03), path(t + 0.03)
            angle = math.atan2(after[1] - before[1], after[0] - before[0])
            # The links turn a quarter turn each: one seen flat, one edge on.
            ry = 4.8 if k % 2 == 0 else 1.8
            K.oval(d, K.at(*c), 10.0, 10.0, GLOW[:3] + (60,))
            ring(d, c, angle, 8.0, ry, CHAIN_OUT, 3.6)
            ring(d, c, angle, 8.0, ry, CHAIN_CORE, 1.4)

    return K.piece(("chain", drop, reach, links), paint)


def _torn_threads(swing: float):
    """The stitches it tore out of the neck: loose ends hanging from the
    seam under its ruff, swung ``swing`` degrees by its motion."""
    swing = _r(swing, 6.0)
    k = SPIRIT_HEAD.k
    roots = [(-8.0, 15.2), (-4.0, 16.4), (0.0, 16.4), (3.6, 15.6), (6.4, 14.4)]
    lengths = [5.0, 7.0, 4.0, 6.5, 3.6]

    def paint(d) -> None:
        for (x, y), n in zip(roots, lengths):
            a = math.radians(90.0 + swing)
            mid = (x + math.cos(a) * n * 0.5 + 0.8, y + math.sin(a) * n * 0.5)
            end = (x + math.cos(a) * n, y + math.sin(a) * n)
            k.line(d, [k.at(x, y), k.at(*mid), k.at(*end)], THREAD, 0.7)

    return k.piece(("torn", swing), paint)


# ---- Poses ---------------------------------------------------------------------
#
# ``at``: the middle of the head from where it rests (frame pixels).
# ``rot``: its turn, clockwise (nose down is positive). ``sq``: its squash.
# ``mouth``, ``eyes``, ``ears``, ``look``, ``brows``: as his own head.
# ``spirit``: 1 drawn as the spirit, 0 as his own head.
# ``flame``: how much fire there is (1 is its float). ``trail``: the way the
# fire streams, in the frame (90 down, 180 back, 270 up).
# ``fade``: the opacity of the whole frame.


def P(**kw) -> Pose:
    pose: Pose = dict(at=(0.0, 0.0), rot=0.0, sq=1.0, mouth="grit", eyes="pin", ears=-10.0, look=(0.0, 0.0), brows=-1.0, spirit=1.0,
                      flame=1.0, trail=120.0, fade=1.0)
    pose.update(kw)
    return pose


FLOAT = P()
#: Its jaws open on the float.
FLOAT_OPEN = P(at=(0.0, -3.0), mouth="open", ears=-4.0, look=(0.6, 0.2))
#: Dead on the floor as it fell off the body: his own head, eyes out, tongue
#: out.
OFF = P(at=(0.0, 0.0), rot=6.0, mouth="loll", eyes="dead", ears=-36.0, brows=1.0, spirit=0.0, flame=0.0, trail=270.0)
#: The fire catches: it shakes.
CATCH = P(rot=-4.0, mouth="big", eyes="roll", ears=-20.0, brows=1.0, flame=0.5, trail=100.0)
#: It throws its head back and howls.
HOWL = P(at=(-4.0, 4.0), rot=-40.0, sq=1.04, mouth="gape", eyes="pin", ears=-30.0, brows=1.0, flame=1.5, trail=110.0)
HOWL_DRAW = P(at=(4.0, -2.0), rot=10.0, sq=0.96, mouth="grit", eyes="squint", ears=-24.0, flame=1.1, trail=120.0)
#: Flying: nose a little down, the fire long behind it.
DRIFT = P(rot=8.0, mouth="grit", ears=-26.0, look=(1.0, 0.4), flame=1.3, trail=172.0)
#: Drawn back, jaws wide: the bite is coming.
GAPE = P(at=(-12.0, -4.0), rot=-14.0, sq=1.05, mouth="gape", eyes="pin", ears=-34.0, look=(1.0, 0.0), flame=1.4, trail=150.0)
SNAP = P(at=(10.0, 2.0), rot=6.0, sq=0.95, mouth="grit", eyes="pin", ears=-36.0, look=(1.0, 0.0), flame=1.6, trail=180.0)
BITE_OPEN = dict(SNAP, mouth="big", sq=1.0)
#: Past you: it tumbles on and shakes itself.
TUMBLE = P(at=(6.0, 4.0), rot=40.0, mouth="open", eyes="wince", ears=-8.0, brows=1.0, flame=0.8, trail=200.0)
DAZED = P(rot=-6.0, mouth="open", eyes="wince", ears=-14.0, brows=1.0, flame=0.8, trail=110.0)
#: High up, nose down at you.
AIM_DOWN = P(at=(0.0, -6.0), rot=70.0, mouth="gape", ears=-34.0, look=(0.6, 0.6), flame=1.4, trail=260.0)
DIVE = P(at=(0.0, 4.0), rot=86.0, sq=1.06, mouth="gape", ears=-40.0, look=(0.8, 0.6), flame=1.7, trail=270.0)
#: Its teeth in the floor: it wrenches at them.
STUCK = P(at=(0.0, 10.0), rot=82.0, sq=0.94, mouth="grit", eyes="squint", ears=0.0, brows=1.0, flame=0.6, trail=250.0)
FREED = P(at=(0.0, -2.0), rot=-10.0, mouth="big", eyes="pin", ears=-20.0, flame=1.2, trail=120.0)
#: The fire in it calls its fire out round it.
KINDLE = P(at=(-2.0, -2.0), rot=-8.0, mouth="open", eyes="pin", ears=-16.0, flame=1.3, trail=110.0)
FLING = P(at=(6.0, 0.0), rot=10.0, mouth="grit", eyes="pin", ears=-34.0, flame=1.5, trail=170.0)
#: Its fire is spent: on the floor, chin down, dim.
#: Spent, not dead (Jon, 2026-10-21: "It looks like he is dead, but he is
#: not"): heavy lids over eyes that still watch you, not the X of "closed",
#: which is the dead head's.
SPENT = P(at=(0.0, 10.0), rot=16.0, sq=0.95, mouth="loll", eyes="heavy", ears=-36.0, brows=1.0, flame=0.15, trail=270.0, fade=0.75)
#: THE HUNT: low and long, ears flat, jaws open, the fire long behind it.
HUNT = P(at=(4.0, 6.0), rot=12.0, sq=0.97, mouth="open", eyes="pin", ears=-42.0, look=(1.0, 0.2), flame=1.6, trail=178.0)
#: Its crash out of the arena: jaws first at the wall, everything flat back.
CRASH = P(at=(12.0, 0.0), rot=4.0, sq=0.92, mouth="big", eyes="pin", ears=-46.0, brows=1.0, look=(1.0, 0.0), flame=1.9, trail=180.0)
#: THE LEASH: it rears and strains at its neck, the stitches burning.
STRAIN = P(at=(-8.0, -4.0), rot=-22.0, sq=1.03, mouth="grit", eyes="pin", ears=-20.0, brows=1.0, look=(1.0, -0.2), flame=1.4, trail=100.0)
#: It throws its head round and the chain with it.
WHIP_BACK = P(at=(-10.0, -2.0), rot=-30.0, sq=1.04, mouth="gape", eyes="pin", ears=-28.0, look=(-0.4, 0.2), flame=1.5, trail=110.0)
WHIP_THROUGH = P(at=(12.0, 4.0), rot=28.0, sq=0.95, mouth="big", eyes="pin", ears=-40.0, look=(1.0, 0.4), flame=1.7, trail=190.0)
#: The chain fallen slack, it pants: chin low, tongue out.
SLACK = P(at=(0.0, 8.0), rot=10.0, sq=0.97, mouth="loll", eyes="heavy", ears=-10.0, brows=1.0, look=(0.6, 0.4), flame=0.7, trail=230.0)
#: THE STORM: head back to the vault, jaws open, eyes rolled up; his
#: lightning crawls over it.
STORM_UP = P(at=(-4.0, -2.0), rot=-34.0, sq=1.04, mouth="big", eyes="roll", ears=-26.0, brows=1.0, look=(0.4, -1.0), flame=1.3, trail=110.0)
#: Held by her spell: it strains against it, its fire beaten low.
BOUND = P(at=(-2.0, 2.0), rot=-8.0, sq=0.97, mouth="grit", eyes="wince", ears=-40.0, brows=1.0, look=(0.0, 0.0), flame=0.8, trail=150.0)
#: Struck.
STRUCK = P(at=(-6.0, -2.0), rot=-14.0, mouth="big", eyes="wince", ears=-20.0, brows=1.0, flame=1.2, trail=140.0)


def _flicker(i: int, k: int = 0) -> float:
    """A frame's flicker of the fire, -1 to 1."""
    return math.sin(i * 2.3 + k * 1.7) * 0.6 + math.sin(i * 5.1 + k * 0.9) * 0.4


def _jitter(i: int, amp: float, seed: float = 0.0) -> float:
    return amp * math.sin(i * 7.3 + seed * 3.1)


#: The rows the fight draws while its ward is lit: each is its plain row
#: with the hitodama round it.
#: It turns round (Jon, 2026-10-25: it flipped): its head whips over, its
#: ears flat, and the fire streaming from its neck swings from the way it
#: was going, up over it, to behind it. The fight draws the row facing the
#: new way.
TURN_FROM = P(at=(-6.0, 0.0), rot=-4.0, sq=0.97, mouth="grit", eyes="squint", ears=-34.0, flame=1.3, trail=350.0)
TURN_OVER = P(at=(-3.0, -3.0), rot=-12.0, sq=1.03, mouth="grit", eyes="pin", ears=-30.0, flame=1.4, trail=265.0)


def _pose(anim: str, i: int, n: int) -> Pose:
    u = R.shot(i, n)
    _ph, s, c = R.loop(i, n)
    if anim in RING_ROWS or anim in SSJ_ROWS:
        # The layer rows draw only what is round the head, about it at rest.
        return FLOAT
    if anim == "hellfire_death":
        return _hellfire_pose(u, i)
    if anim == "turn":
        return keys(u, [(0.0, TURN_FROM), (0.45, TURN_OVER, "out"), (1.0, FLOAT, "io")])
    if anim == "storm_tell":
        pose = keys(u, [(0.0, FLOAT), (0.4, HOWL_DRAW, "out"), (0.6, STORM_UP, "snap"), (1.0, STORM_UP, "hold")])
        return dict(pose, rot=float(pose["rot"]) + (_jitter(i, 2.5) if u > 0.6 else 0.0))  # type: ignore[arg-type]
    if anim == "ward_kindle":
        # It howls as the blue fire catches round it.
        pose = keys(u, [(0.0, FLOAT), (0.2, HOWL_DRAW, "out"), (0.35, HOWL, "snap"), (0.85, HOWL, "hold"), (1.0, dict(HOWL, rot=-30.0))])
        return dict(pose, rot=float(pose["rot"]) + (_jitter(i, 2.0) if 0.35 <= u < 0.85 else 0.0))  # type: ignore[arg-type]
    if anim == "ward_bound":
        # It strains against her spell: a shake, side to side.
        return dict(BOUND, rot=-8.0 + 6.0 * s, at=(2.0 * c, 2.0 + 1.5 * abs(s)), mouth="grit" if i % 4 < 2 else "big")
    if anim == "dispel":
        # The ward breaks: it is thrown back, then shakes itself and faces you.
        pose = keys(u, [(0.0, BOUND), (0.15, dict(STRUCK, rot=-24.0, at=(-10.0, -4.0)), "snap"), (0.45, STRUCK, "back"), (0.7, DAZED, "io"),
                        (1.0, FLOAT, "out")])
        return dict(pose, rot=float(pose["rot"]) + (8.0 * math.sin(i * 2.6) if 0.5 <= u < 0.8 else 0.0))  # type: ignore[arg-type]
    if anim == "idle":
        pose = keys(R.cycle(i, n), [(0.0, FLOAT), (0.5, FLOAT_OPEN), (1.0, FLOAT)])
        return dict(pose, at=(pose["at"][0], pose["at"][1] + 3.0 * s), rot=2.0 * c, ears=float(pose["ears"]) + 4.0 * c)  # type: ignore[index]
    if anim == "drift":
        return dict(DRIFT, at=(0.0, 2.0 * s), rot=8.0 + 3.0 * c, mouth="grit" if i % 4 < 2 else "flat")
    if anim == "rise":
        # His head comes off his body, and the fire catches in it. Then it
        # throws its head back and howls.
        pose = keys(u, [(0.0, OFF), (0.2, dict(OFF, rot=0.0, mouth="open")), (0.28, CATCH, "snap"), (0.5, CATCH), (0.62, FLOAT, "out"),
                        (0.72, HOWL_DRAW, "io"), (0.82, HOWL, "snap"), (1.0, HOWL, "hold")])
        if u < 0.25:
            pose = dict(pose, spirit=0.0, rot=float(pose["rot"]) + _jitter(i, 4.0), flame=0.4 * u / 0.25, trail=270.0)  # type: ignore[arg-type]
        elif u < 0.5:
            pose = dict(pose, rot=float(pose["rot"]) + _jitter(i, 6.0), at=(_jitter(i, 2.0, 1.0), 0.0))  # type: ignore[arg-type]
        return pose
    if anim == "bite_tell":
        pose = keys(u, [(0.0, FLOAT), (0.6, GAPE, "out"), (1.0, GAPE, "hold")])
        return dict(pose, rot=float(pose["rot"]) + (_jitter(i, 1.5) if u > 0.6 else 0.0))  # type: ignore[arg-type]
    if anim == "bite":
        # Two snaps as it goes.
        return keys(u, [(0.0, GAPE), (0.25, SNAP, "snap"), (0.5, BITE_OPEN, "out"), (0.75, SNAP, "snap"), (1.0, SNAP, "hold")])
    if anim == "bite_miss":
        pose = keys(u, [(0.0, SNAP), (0.3, TUMBLE, "out"), (0.55, DAZED, "back"), (1.0, FLOAT)])
        if 0.55 <= u < 0.85:
            # It shakes its head clear.
            pose = dict(pose, rot=float(pose["rot"]) + 10.0 * math.sin(i * 2.6))  # type: ignore[arg-type]
        return pose
    if anim == "dive_tell":
        pose = keys(u, [(0.0, FLOAT), (0.5, AIM_DOWN, "out"), (1.0, AIM_DOWN, "hold")])
        return dict(pose, at=(pose["at"][0] + (_jitter(i, 1.2) if u > 0.5 else 0.0), pose["at"][1]))  # type: ignore[index]
    if anim == "dive":
        return dict(DIVE, rot=86.0 + _jitter(i, 2.0))
    if anim == "buried":
        # It wrenches at its teeth, from side to side.
        return dict(STUCK, rot=82.0 + 9.0 * s, at=(3.0 * s, 10.0 + 1.5 * abs(c)), ears=-30.0 + 30.0 * abs(s), flame=0.6 + 0.2 * _flicker(i))
    if anim == "pull_free":
        return keys(u, [(0.0, STUCK), (0.3, dict(STUCK, rot=60.0, mouth="open"), "snap"), (1.0, FREED, "out")])
    if anim == "hunt":
        # At a run: its head pumps, its jaws work.
        pose = dict(HUNT, at=(HUNT["at"][0] + 2.0 * c, HUNT["at"][1] + 4.0 * s), rot=12.0 + 5.0 * c)  # type: ignore[index]
        return dict(pose, mouth="open" if i % 4 < 2 else "big", ears=-42.0 + 4.0 * abs(s))
    if anim == "crash":
        return dict(CRASH, rot=4.0 + _jitter(i, 2.0), at=(12.0 + _jitter(i, 1.5, 1.0), 0.0))
    if anim == "leash_tell":
        # It rears and strains: the stitches burn, the chain unrolls.
        pose = keys(u, [(0.0, FLOAT), (0.4, STRAIN, "out"), (0.8, dict(STRAIN, rot=-26.0)), (1.0, WHIP_BACK, "in")])
        return dict(pose, rot=float(pose["rot"]) + (_jitter(i, 2.0) if 0.4 <= u < 0.8 else 0.0))  # type: ignore[arg-type]
    if anim == "leash_whip":
        # It throws the chain round: back, through, and it hangs on.
        return keys(u, [(0.0, WHIP_BACK), (0.45, WHIP_THROUGH, "snap"), (0.8, dict(WHIP_THROUGH, rot=22.0, mouth="grit"), "out"),
                        (1.0, dict(SLACK, at=(4.0, 4.0)), "io")])
    if anim == "leash_slack":
        # It pants, the chain hanging: its sides heave, its tongue lolls.
        return dict(SLACK, mouth="loll" if i % 4 < 2 else "open", sq=0.97 + 0.03 * s, at=(0.0, 8.0 + 2.0 * s), flame=0.7 + 0.1 * _flicker(i))
    if anim == "howl_tell":
        return keys(u, [(0.0, FLOAT), (1.0, HOWL_DRAW, "in")])
    if anim == "howl":
        pose = keys(u, [(0.0, HOWL_DRAW), (0.2, HOWL, "snap"), (0.85, HOWL, "hold"), (1.0, dict(HOWL, rot=-30.0, mouth="big"))])
        return dict(pose, rot=float(pose["rot"]) + (_jitter(i, 2.0) if 0.2 <= u < 0.85 else 0.0))  # type: ignore[arg-type]
    if anim == "gutter":
        # The fire goes out of it and it drops (the fight carries it down).
        pose = keys(u, [(0.0, FLOAT), (0.35, dict(FLOAT, mouth="open", eyes="wince", flame=0.6, rot=-6.0), "out"),
                        (0.75, dict(SPENT, at=(0.0, 4.0)), "in"), (0.85, dict(SPENT, at=(0.0, 13.0), sq=0.9), "snap"), (1.0, SPENT)])
        return pose
    if anim == "guttered":
        # Out, on the floor: a flicker of fire, its sides going.
        return dict(SPENT, mouth="loll" if i % 4 < 2 else "open", sq=0.95 + 0.02 * s, flame=0.15 + 0.1 * max(0.0, _flicker(i)))
    if anim == "rekindle":
        return keys(u, [(0.0, SPENT), (0.2, dict(CATCH, at=(0.0, 8.0), flame=1.6), "snap"), (1.0, FLOAT, "out")])
    if anim == "hit":
        return keys(u, [(0.0, FLOAT), (0.25, STRUCK, "snap"), (0.6, STRUCK, "hold"), (1.0, FLOAT, "out")])
    if anim == "death":
        # The fire goes out of it: it shakes, howls once, and the spirit
        # leaves. His own head drops to the floor.
        pose = keys(u, [(0.0, STRUCK), (0.15, dict(CATCH, flame=1.2)), (0.32, dict(HOWL, flame=0.8), "snap"), (0.42, dict(HOWL, flame=0.4), "hold"),
                        (0.44, dict(OFF, rot=-20.0, mouth="gape", at=(0.0, -4.0))), (0.6, dict(OFF, rot=30.0, at=(0.0, 6.0)), "in"),
                        (0.66, dict(OFF, rot=-4.0, at=(0.0, 10.0)), "snap"), (0.72, dict(OFF, rot=4.0, at=(0.0, 8.0)), "back"), (1.0, dict(OFF, at=(0.0, 10.0)))])
        if u < 0.42:
            pose = dict(pose, rot=float(pose["rot"]) + _jitter(i, 4.0))  # type: ignore[arg-type]
        return pose
    raise KeyError(anim)


#: Rows: name, frames, milliseconds a frame. The fight draws them by name.
ROWS: List[Tuple[str, int, int]] = [
    # Each row as long as it was, in more frames (Jon, 2026-10-24:
    # "Animations are not smooth enough"): the fight times its moves by them.
    ("idle", 24, 47), ("drift", 12, 53), ("rise", 30, 59), ("hit", 9, 40), ("death", 34, 69),
    ("bite_tell", 12, 47), ("bite", 12, 33), ("bite_miss", 18, 47),
    ("dive_tell", 12, 53), ("dive", 8, 25), ("buried", 16, 52), ("pull_free", 10, 42),
    ("howl_tell", 10, 48), ("howl", 20, 44), ("storm_tell", 14, 57),
    ("hunt", 16, 35), ("crash", 8, 25),
    ("leash_tell", 14, 57), ("leash_whip", 14, 43), ("leash_slack", 14, 71),
    ("gutter", 14, 57), ("guttered", 12, 80), ("rekindle", 9, 40), ("turn", 8, 30),
    # The ward: it kindles, her spell holds it, and it breaks.
    ("ward_kindle", 12, 75), ("ward_bound", 10, 60), ("dispel", 12, 75),
    # The ward's hitodama, a layer over whatever row the head is drawn in, on
    # the ward's own clock (Jon, 2026-10-25: the ring jumped where one warded
    # row handed over to the next): they catch, they circle, and they are
    # blown out. Each is `SPIRIT_TURN_S` a turn from its first frame, so the
    # ring circles on through the hand-over from one to the next.
    ("ward_ring_kindle", 26, 35), ("ward_ring", 32, 35), ("ward_ring_dispel", 26, 35),
    # Nothing: it is still his head on his body (before it tears off).
    ("unseen", 1, 100),
    # Its last stand (Jon, 2026-11-11): its lightning, a layer over whatever
    # row it is drawn in, on a loop (blue and green when it bursts unhurtable
    # at its last hit point; green in the chase); and its end in hell's fire.
    ("ssj2_full", 12, 40), ("ssj2_green", 12, 40),
    ("hellfire_death", 28, 70),
]

# ---- The frame -----------------------------------------------------------------

#: The blue spirits of its ward (Jon, 2026-10-20: "the Japanese ghost
#: spirits around him to be blue"): how many, their ring (frame pixels, a
#: tilted ellipse about the head at rest: the far half of it is behind the
#: head), its middle back toward his neck and down, so that the near half of it
#: goes under his jaw and leaves his eyes clear. They turn at `SPIRIT_TURN_S` a turn from the first frame of each
#: ring row, which the fight starts on the ward's clock; `ward_ring` is one
#: whole turn, so it loops without a jump.
SPIRITS = 4
SPIRIT_RING = (60.0, 30.0)
SPIRIT_CENTRE: Point = (-12.0, 6.0)
SPIRIT_TILT = -12.0
#: How long the ward's spirits take to go round once, s.
SPIRIT_TURN_S = 1.12
#: The ward's rows: its spirits only, drawn over the head's row.
RING_ROWS = ("ward_ring_kindle", "ward_ring", "ward_ring_dispel")
#: Each row's frames and milliseconds, by name.
ROW_MS = {name: (frames, ms) for name, frames, ms in ROWS}
#: The leash in its rows, frame pixels: how long the chain from its neck is
#: (the world's chain is longer, and its tip is the game's sparks), and the
#: floor under the head's rest. The fight flies it a hand's breadth over your
#: feet, so a chain that hung straight down would go through the floor. The
#: floor is nearer when the head swells (69 at its own size, 60 at its most).
CHAIN_LONG = 132.0
CHAIN_FLOOR = 64.0


def _leash(anim: str, u: float) -> Optional[Tuple[float, float]]:
    """The chain of a row at ``u``: (how much of it is out, how far along the
    floor its end is, -1 behind the head to 1 in front of it), or None."""
    if anim == "leash_tell":
        # It pays out behind the head: where the strike starts.
        out = min(1.0, max(0.0, (u - 0.3) / 0.6))
        return (out, -0.3 - 0.7 * out)
    if anim == "leash_whip":
        # Round under it with the tip that hurts (the game's sweep).
        return (1.0, 2.0 * u * u * (3.0 - 2.0 * u) - 1.0)
    if anim == "leash_slack":
        # It lies where the strike left it, a little drawn in.
        return (1.0, 0.88)
    return None


def _fire(img: Image.Image, pose: Pose, i: int) -> None:
    """The ghost fire that streams out of its neck, behind it."""
    flame = float(pose["flame"])  # type: ignore[arg-type]
    if flame <= 0.02:
        return
    root = _head_point(pose, NECK)
    trail = float(pose["trail"])  # type: ignore[arg-type]
    for k, (spread, size) in enumerate(((-24.0, 0.7), (22.0, 0.65), (-10.0, 0.9), (10.0, 0.85), (0.0, 1.0))):
        f = _flicker(i, k)
        length = (66.0 + 12.0 * f) * size * flame
        width = (34.0 + 4.0 * f) * size * min(1.0, 0.4 + flame * 0.6)
        _flame(img, length, width, 8.0 * f, root, f"fire_{k}", trail + spread + 6.0 * f)


def _licks(img: Image.Image, pose: Pose, i: int) -> None:
    """Small flames that lick up round its ruff, in front."""
    flame = float(pose["flame"])  # type: ignore[arg-type]
    if flame <= 0.3:
        return
    for k, p in enumerate(((-12.0, 10.0), (4.0, 15.0))):
        f = _flicker(i, k + 5)
        _flame(img, (16.0 + 4.0 * f) * flame, 9.0, 4.0 * f, _head_point(pose, p), f"lick_{k}",
               float(pose["trail"]) + 30.0 * (1 if k else -1) + 8.0 * f, (32.0, 9.0))  # type: ignore[arg-type]


def _spirits(img: Image.Image, anim: str, i: int, behind: bool) -> None:
    """The blue spirits of its ward circling the head at rest: the half of the
    ring behind the head (``behind``, on tracks named so, which the game draws
    under the head) or in front of it. In ``ward_ring_kindle`` they catch one
    by one, and in ``ward_ring_dispel`` they are blown out of the ring and go
    out."""
    if anim not in RING_ROWS:
        return
    frames, ms = ROW_MS[anim]
    seconds = i * ms / 1000.0
    u = seconds / (frames * ms / 1000.0)
    centre = _head_point(FLOAT, SPIRIT_CENTRE)
    rx, ry = SPIRIT_RING
    turn = math.tau * seconds / SPIRIT_TURN_S
    tilt = math.radians(SPIRIT_TILT)
    for k in range(SPIRITS):
        a = turn + math.tau * k / SPIRITS
        if (math.sin(a) < 0.0) != behind:
            continue
        grow, out = 1.0, 1.0
        if anim == "ward_ring_kindle":
            grow = min(1.0, max(0.0, (u - 0.2 - 0.12 * k) / 0.2))
            if grow <= 0.0:
                continue
        if anim == "ward_ring_dispel":
            # Blown out of the ring, no further than the frame's margin (its
            # hit flash is drawn in an impostor cell of its frame and margin).
            out = 1.0 + 0.3 * u
            grow = max(0.0, 1.0 - u * 1.6)
            if grow <= 0.05:
                continue
        x, y = rx * out * math.cos(a), ry * out * math.sin(a)
        at = (centre[0] + x * math.cos(tilt) - y * math.sin(tilt), centre[1] + x * math.sin(tilt) + y * math.cos(tilt))
        dx, dy = -rx * math.sin(a), ry * math.cos(a)
        heading = math.degrees(math.atan2(dx * math.sin(tilt) + dy * math.cos(tilt), dx * math.cos(tilt) - dy * math.sin(tilt)))
        size = (6.0 + 1.0 * math.sin(a) + 0.5 * _flicker(i, k)) * (0.35 + 0.65 * grow)
        K.place(img, _hitodama(size), at, f"spirit_{k}_behind" if behind else f"spirit_{k}", heading)


def _effects_over(img: Image.Image, anim: str, pose: Pose, i: int, n: int) -> None:
    """What the moves throw: his lightning over it, the howl's rings, the stitches burning, the fire catching."""
    u = R.shot(i, n)
    centre = _head_point(pose, (2.0, -6.0))
    if anim == "storm_tell" and u >= 0.3:
        # His lightning crawls over it: from ear to ear, and down to its
        # stitches.
        for k, (p0, p1) in enumerate((((-12.0, -34.0), (12.0, -32.0)), ((-8.0, -30.0), (-4.0, 14.0)), ((8.0, -30.0), (6.0, 13.0)))):
            if (i + k) % 3 != 2:
                a0 = _head_point(pose, p0)
                K.place(img, _arc(a0, _head_point(pose, p1), i * 7 + k), a0, f"arc_{k}")
    if anim == "dispel" and u < 0.3:
        K.place(img, R.burst(K, 44.0, ONIBI_CORE, ONIBI_OUT, 12), centre, "ward_breaks")
    if anim == "ward_kindle" and 0.2 <= u < 0.4:
        K.place(img, R.burst(K, 36.0, ONIBI_CORE, ONIBI_OUT, 10), centre, "ward_catches")
    if anim == "leash_tell" and 0.3 <= u:
        # The stitches burn as the chain comes out of them.
        for k, p in enumerate(((-8.0, 15.2), (-1.0, 16.4), (6.4, 14.4))):
            if (i + k) % 2 == 0:
                K.place(img, _tongue_of_fire(14.0, 8.0, 2.0 * _flicker(i, k)), _head_point(pose, p), f"stitch_{k}", 260.0 + 10.0 * k)
    if anim == "howl" and 0.2 <= u < 0.85:
        mouth = _head_point(pose, (18.0, 6.0))
        turn = int(float(pose["rot"]))  # type: ignore[arg-type]
        for k in range(1 + i % 3):
            r = 16.0 + 16.0 * k
            K.place(img, R.swoosh(K, r, turn - 40, turn + 40, 3.6, RING, RING_DARK), mouth, f"howl_{k}")
    if anim == "rise" and 0.22 <= u < 0.34:
        K.place(img, R.burst(K, 30.0, FIRE_CORE, FIRE_OUT, 10), _head_point(pose, NECK), "catch")
    if anim == "death" and 0.42 <= u < 0.48:
        K.place(img, R.burst(K, 34.0, FIRE_CORE, FIRE_OUT, 10), centre, "out")
    if anim == "death" and u >= 0.44:
        # The spirit leaves it: a wisp goes up out of the frame.
        t = (u - 0.44) / 0.56
        K.place(img, _wisp(9.0 * (1.0 - 0.6 * t), i), (centre[0] - 6.0 * math.sin(t * 9.0), centre[1] - 30.0 - 150.0 * t), "leaving")
    if anim == "rekindle" and u < 0.4:
        K.place(img, R.burst(K, 26.0, FIRE_CORE, FIRE_OUT, 10), _head_point(pose, NECK), "kindle")


# ---- Its last stand (Jon, 2026-11-11) -------------------------------------------
#
# Brought to its last hit point, it bursts into its unhurtable state again:
# "full blue AND green SSJ2 lightning" (a flame-shaped aura round it, and
# jagged bolts that crackle over it and round it, new each frame). In the
# chase it has "SSJ2 style green lightning around him again". Each is a layer
# on its own clock, as the ward's spirits are: drawn about the head at rest
# and carried with the skull. Its parts on tracks named ``behind`` go under
# the head, the rest over it.
#
# Then Morinu's great seal holds it, the next blow strikes it, and it burns:
# ``hellfire_death``. Hell's fire takes it from below, the head chars and
# burns away from its chin up, and what is left goes up as embers and wisps.
# The last frame is empty.

#: The layers of its lightning, and the colours of each: the aura's (outside,
#: middle, inside) and its bolts' (glow, core), by name.
SSJ_ROWS = ("ssj2_full", "ssj2_green")
AURA_BLUE = ((70, 140, 255), (150, 210, 255), (232, 246, 255))
AURA_GREEN = ((50, 200, 70), (150, 250, 130), (228, 255, 214))
BOLT_COLOURS = {"blue": ((110, 170, 255), (240, 248, 255)), "green": ((80, 235, 80), (232, 255, 210))}
#: Where its lightning is about: the middle of the head at rest, and the
#: ellipse of the aura (frame pixels).
SSJ_RING = (60.0, 70.0)
#: The middle of its flame, in head pixels; the directions its edge is
#: measured in; and how many tongues stand on it.
AURA_AT: Point = (2.0, -10.0)
EDGE_STEPS = 96
AURA_TONGUES = 30
#: How loosely the flame goes round the head: 0 follows every dip of the edge
#: (a shield wrapped on it), 1 goes straight across them (power coming off
#: it). And how far off the edge it stands, frame pixels.
AURA_LOOSE = 0.85
AURA_OFF = 9.0
#: The aura flickers through this many shapes, over and over: each is a
#: large part, so every layer row shares the same few (its bolts are new
#: each frame).
AURA_SHAPES = 6


def _hash(*v: float) -> float:
    """A number in [0, 1) that the same arguments always give."""
    x = math.sin(sum(a * b for a, b in zip(v, (12.9898, 78.233, 37.719, 4.1414))) ) * 43758.5453
    return x - math.floor(x)


@functools.lru_cache(maxsize=1)
def _head_edge() -> Tuple[float, ...]:
    """How far the drawn head reaches from the middle of its flame, frame
    pixels, in each of `EDGE_STEPS` directions: its jaws shut and open, so the
    flame is clear of both."""
    centre = _head_point(FLOAT, AURA_AT)
    reach = [0.0] * EDGE_STEPS
    for pose in (FLOAT, FLOAT_OPEN):
        img = K.new_frame()
        for part, name in SPIRIT_HEAD.layers(pose):
            K.place(img, part, _head_point(pose, (0.0, 0.0)), name, 0.0, float(pose["sq"]))  # type: ignore[arg-type]
        alpha = K.downsample(img).getchannel("A")
        to_frame = FRAME_SIZE[0] / alpha.width
        for k in range(EDGE_STEPS):
            a = math.tau * k / EDGE_STEPS
            far = 0
            for step in range(1, 160):
                at = (int((centre[0] + step * math.cos(a)) / to_frame), int((centre[1] + step * math.sin(a)) / to_frame))
                if 0 <= at[0] < alpha.width and 0 <= at[1] < alpha.height and alpha.getpixel(at) > 128:
                    far = step
            reach[k] = max(reach[k], float(far))
    if min(reach) <= 0.0:
        raise RuntimeError("the head was not painted: measure its edge before the sheet is recorded")
    # Eased along the edge, so no tongue stands on a single hair of fur.
    n = EDGE_STEPS
    return tuple(sum(reach[(k + d) % n] * w for d, w in ((-2, 0.1), (-1, 0.2), (0, 0.4), (1, 0.2), (2, 0.1))) for k in range(n))


def _hull_reach(ring: List[Point]) -> List[float]:
    """How far the convex hull of ``ring`` reaches in each of its directions
    from the middle."""
    def cross(o: Point, a: Point, b: Point) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    hull: List[Point] = []
    for half in (sorted(ring), sorted(ring, reverse=True)):
        chain: List[Point] = []
        for p in half:
            while len(chain) > 1 and cross(chain[-2], chain[-1], p) <= 0.0:
                chain.pop()
            chain.append(p)
        hull += chain[:-1]
    out = []
    for k in range(len(ring)):
        dx, dy = math.cos(math.tau * k / len(ring)), math.sin(math.tau * k / len(ring))
        far = 0.0
        for a, b in zip(hull, hull[1:] + hull[:1]):
            sx, sy = b[0] - a[0], b[1] - a[1]
            across = dx * sy - dy * sx
            if abs(across) > 1e-9 and -1e-6 <= (a[0] * dy - a[1] * dx) / across <= 1.0 + 1e-6:
                far = max(far, (a[0] * sy - a[1] * sx) / across)
        out.append(far)
    return out


@functools.lru_cache(maxsize=8)
def _aura_roots(loose: float, off: float) -> Tuple[Tuple[Point, Point], ...]:
    """Where the tongues stand round the head, evenly along the line they
    stand on, and the way it faces there. ``loose``, ``off``: as
    `AURA_LOOSE` and `AURA_OFF`."""
    way = [(math.cos(math.tau * k / EDGE_STEPS), math.sin(math.tau * k / EDGE_STEPS)) for k in range(EDGE_STEPS)]
    edge = _head_edge()
    across = _hull_reach([(r * x, r * y) for r, (x, y) in zip(edge, way)])
    ring = [((r + (h - r) * loose + off) * x, (r + (h - r) * loose + off) * y) for r, h, (x, y) in zip(edge, across, way)]
    along = [0.0]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        along.append(along[-1] + math.dist(a, b))

    def at(distance: float) -> Point:
        distance %= along[-1]
        k = next(k for k in range(EDGE_STEPS) if along[k + 1] >= distance)
        t = (distance - along[k]) / max(1e-6, along[k + 1] - along[k])
        a, b = ring[k], ring[(k + 1) % EDGE_STEPS]
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    roots = []
    for k in range(AURA_TONGUES):
        distance = along[-1] * k / AURA_TONGUES
        before, after = at(distance - 7.0), at(distance + 7.0)
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = max(1e-6, math.hypot(dx, dy))
        # The edge goes clockwise (+y down), so out is to its left.
        roots.append((at(distance), (dy / length, -dx / length)))
    return tuple(roots)


def _aura(i: int, n: int, colours: Tuple[Tuple[int, int, int], ...], size: float = 1.0):
    """The flame round it, about ``home``: it rises off the edge of the drawn
    head, tallest where the edge faces up, ``size`` its height. On a loop of
    ``n`` frames: the tongues grow and shrink and are where they were at frame
    0 at frame n."""
    phase = math.tau * (i % n) / n

    def outline(depth: float) -> List[Point]:
        pts: List[Point] = []
        # Its heart is nearer the head than its edge.
        roots = _aura_roots(AURA_LOOSE * (0.45 + 0.55 * depth), AURA_OFF * depth)
        for k, (root, face) in enumerate(roots):
            up = max(0.0, -face[1])
            flick = 0.78 + 0.26 * math.sin(2.0 * phase + k * 1.9) + 0.14 * math.sin(3.0 * phase - k * 2.3)
            tall = (15.0 + 27.0 * up) * size * depth * flick * (1.3, 0.8, 1.0)[k % 3]
            sway = (3.0 + 0.16 * tall) * math.sin(phase + k * 1.3)
            half = 6.5
            # Along the edge, clockwise.
            along = (-face[1], face[0])

            def off(side: float, rise: float, lean: float) -> Point:
                lift = 5.0 * depth * (1.0 - abs(side))
                return (root[0] + face[0] * (lift + 0.35 * rise) + along[0] * side * half + lean,
                        root[1] + face[1] * (lift + 0.35 * rise) + along[1] * side * half - 0.75 * rise)

            # Up one side, over the tip and down the other: full at the root,
            # thin and swaying at the top.
            pts += [off(-1.0, 0.0, 0.0), off(-0.72, 0.36 * tall, 0.1 * sway), off(-0.26, 0.7 * tall, 0.5 * sway),
                    off(0.0, tall, sway), off(0.12, 0.62 * tall, 0.42 * sway), off(0.62, 0.3 * tall, 0.1 * sway)]
        return pts

    def paint(d) -> None:
        outside, middle, inside = colours
        for depth, colour, alpha in ((1.0, outside, 130), (0.68, middle, 140), (0.4, inside, 165)):
            K.poly(d, [K.at(x, y) for x, y in outline(depth)], colour + (alpha,))

    return K.piece(("aura", colours, i % n, n, size), paint)


def _ssj_bolt(length: float, seed: int, colour: str):
    """A crackling bolt of his lightning from ``home`` along +x, ``length``
    long: a zigzag with a fork, in a glow."""
    length, seed = _r(length, 4.0), seed % 24
    glow, core = BOLT_COLOURS[colour]

    def path() -> Tuple[List[Point], List[Point]]:
        steps = 6
        main = [(0.0, 0.0)]
        for k in range(1, steps):
            main.append((length * k / steps, (2.0 * _hash(seed, k) - 1.0) * length * 0.22))
        main.append((length, (2.0 * _hash(seed, 9) - 1.0) * length * 0.08))
        at = main[2 + seed % 3]
        side = 1.0 if _hash(seed, 11) > 0.5 else -1.0
        fork = [at, (at[0] + length * 0.2, at[1] + side * length * 0.18), (at[0] + length * 0.34, at[1] + side * length * 0.3)]
        return main, fork

    def paint(d) -> None:
        main, fork = path()
        for pts, scale in ((main, 1.0), (fork, 0.7)):
            q = [K.at(*p) for p in pts]
            K.line(d, q, glow + (90,), 7.0 * scale)
            K.line(d, q, glow + (255,), 3.0 * scale)
            K.line(d, q, core + (255,), 1.3 * scale)

    return K.piece(("ssj_bolt", length, seed, colour), paint)


def _spark(size: float, colour: str):
    glow, core = BOLT_COLOURS[colour]
    size = _r(size, 1.0)

    def paint(d) -> None:
        K.oval(d, K.at(0.0, 0.0), size * 1.6, size * 1.6, glow + (90,))
        K.star4(d, K.at(0.0, 0.0), size, core + (255,), None)

    return K.piece(("ssj_spark", size, colour), paint)


def _ssj(img: Image.Image, anim: str, i: int, n: int) -> None:
    """Its lightning about the head at rest, frame ``i`` of ``n``."""
    full = anim == "ssj2_full"
    centre = _head_point(FLOAT, AURA_AT)
    K.place(img, _aura(i, AURA_SHAPES, AURA_BLUE if full else AURA_GREEN), centre, "ssj_aura_behind")
    if full:
        # The blue aura, and the green in it: two flames.
        K.place(img, _aura(i + AURA_SHAPES // 2, AURA_SHAPES, AURA_GREEN, 0.55), centre, "ssj_aura_inner_behind")
    bolts = 7 if full else 5
    rx, ry = SSJ_RING
    for k in range(bolts):
        colour = ("blue" if k % 2 == 0 else "green") if full else "green"
        front = k % 3 != 0
        a = math.tau * _hash(i, k, 1.0)
        r = (0.62 + 0.3 * _hash(i, k, 2.0)) if front else (0.9 + 0.2 * _hash(i, k, 2.0))
        at = (centre[0] + rx * r * math.cos(a), centre[1] + ry * r * math.sin(a))
        # Round the head, more or less: along the ring, give or take.
        heading = math.degrees(a) + 90.0 + (70.0 * _hash(i, k, 3.0) - 35.0) + (180.0 if _hash(i, k, 4.0) > 0.5 else 0.0)
        length = 26.0 + 30.0 * _hash(i, k, 5.0)
        K.place(img, _ssj_bolt(length, int(_hash(i, k, 6.0) * 24), colour), at, f"ssj_bolt_{k}" if front else f"ssj_bolt_{k}_behind", heading)
    for k in range(3):
        a = math.tau * _hash(i, k, 7.0)
        at = (centre[0] + rx * 1.05 * math.cos(a), centre[1] + ry * 1.05 * math.sin(a) - 10.0 * _hash(i, k, 8.0))
        K.place(img, _spark(3.0 + 2.0 * _hash(i, k, 9.0), "green" if (not full or k == 1) else "blue"), at, f"ssj_spark_{k}")


#: Hell's fire: black-red outside, red, orange, a yellow-white core.
HELL = ((40, 4, 10, 235), (176, 22, 18, 245), (255, 112, 28, 250), (255, 226, 150, 255))
#: The edge of what burns: white-hot at the line, orange behind it, and the
#: char above it.
EMBER_HOT = (255, 236, 176)
EMBER = (255, 122, 30)
CHAR = (46, 8, 12)
#: The spirit as it goes up: pale smoke-pink wisps.
ETHER_OUT: RGBA = (255, 180, 186, 150)
ETHER_CORE: RGBA = (255, 240, 240, 210)


def _hell_tongue(length: float, width: float, bend: float):
    """A tongue of hell's fire from ``home`` along +x: as ``_tongue_of_fire``,
    in four layers of its own colours."""
    length, width, bend = _r(length, 4.0), _r(width, 2.0), _r(bend, 4.0)

    def side(scale: float, sign: float) -> List[Point]:
        out = []
        for k in range(9):
            t = k / 8.0
            w = width * scale * (1.0 - t) ** 0.8 * (0.8 + 0.5 * math.sin(math.pi * min(1.0, t * 1.5)))
            out.append(K.at(t * length * (0.55 + 0.45 * scale), bend * t * t + sign * w * 0.5))
        return out

    def paint(d) -> None:
        for scale, colour in zip((1.0, 0.74, 0.48, 0.24), HELL):
            K.poly(d, side(scale, 1.0) + side(scale, -1.0)[::-1], colour)

    return K.piece(("hell", length, width, bend), paint)


def _ember(size: float, heat: int):
    """A spark of what burned: a hot dot in its glow. ``heat`` 0-2."""
    size = _r(size, 0.5)
    core = (EMBER_HOT, (255, 190, 90), EMBER)[heat % 3]

    def paint(d) -> None:
        K.oval(d, K.at(0.0, 0.0), size * 2.2, size * 2.2, EMBER + (70,))
        K.oval(d, K.at(0.0, 0.0), size, size, core + (255,))

    return K.piece(("ember", size, heat % 3), paint)


def _ether(size: float, flick: int):
    """A wisp of the spirit going up: a pale flame with no edge, that waves
    as it thins (along -y from ``home``, its root)."""
    size = _r(size, 2.0)
    flick = flick % 4

    def paint(d) -> None:
        wave = (0.0, 0.8, 0.0, -0.8)[flick]
        for scale, colour in ((1.0, ETHER_OUT), (0.5, ETHER_CORE)):
            left, right = [], []
            for k in range(9):
                t = k / 8.0
                x = size * 0.7 * math.sin(t * 4.0 + wave) * t
                w = size * scale * (1.0 - t) ** 0.9 * (0.6 + 0.6 * math.sin(math.pi * min(1.0, t * 2.0)))
                y = -size * 4.0 * t * (0.6 + 0.4 * scale)
                left.append(K.at(x - w * 0.5, y))
                right.append(K.at(x + w * 0.5, y))
            K.poly(d, left + right[::-1], colour)

    return K.piece(("ether", size, flick), paint)


def _hellfire_pose(u: float, i: int) -> Pose:
    """Struck, then it howls in the fire, its head thrown back further as it
    burns, its own fire guttering."""
    agony = dict(HOWL, eyes="roll", flame=1.2)
    pose = keys(u, [(0.0, STRUCK), (0.06, dict(STRUCK, rot=-26.0, at=(-12.0, -6.0)), "snap"), (0.2, agony, "out"),
                    (0.7, dict(agony, rot=-44.0, at=(-4.0, -4.0), flame=0.5), "io"), (1.0, dict(agony, rot=-48.0, at=(-4.0, -6.0), flame=0.2))])
    if 0.06 <= u < 0.85:
        pose = dict(pose, rot=float(pose["rot"]) + _jitter(i, 3.0), at=(pose["at"][0] + _jitter(i, 1.5, 1.0), pose["at"][1]))  # type: ignore[arg-type,index]
    return pose


#: How far the burn has gone up the head (0-1) through the row.
def _burnt(u: float) -> float:
    return smoothstep((u - 0.18) / 0.56)


def _ragged(xs, i: int):
    """The burn line's raggedness at frame columns ``xs`` (frame pixels)."""
    import numpy as np

    return 6.0 * (0.6 * np.sin(xs / 16.0 + i * 0.9) + 0.4 * np.sin(xs / 6.0 - i * 1.7))


def _burn_away(head: Image.Image, line: float, i: int, heat: float) -> Image.Image:
    """``head`` (a canvas) burnt from its bottom up to ``line`` (frame
    pixels, ragged): below it, it is gone; on it, it glows white-hot, then
    orange; above it, the char climbs into it. All of it reddens by
    ``heat`` (0-1)."""
    import numpy as np

    a = np.asarray(head, dtype=np.float32) / 255.0
    alpha = a[..., 3]
    s = K.scale
    h, w = alpha.shape
    xs = np.arange(w, dtype=np.float32) / s
    edge = (line + _ragged(xs, i)) * s
    ys = np.arange(h, dtype=np.float32)[:, None]
    above = edge[None, :] - ys
    hot_band, char_band = 2.5 * s, 22.0 * s
    rgb = a[..., :3]
    rgb = (rgb * (1.0 - 0.5 * heat) + rgb * np.array([1.0, 0.3, 0.25], np.float32) * 0.5 * heat) * (1.0 - 0.4 * heat)
    char = np.clip(1.0 - (above - hot_band) / (char_band - hot_band), 0.0, 1.0)[..., None] ** 1.5
    rgb = rgb * (1.0 - 0.9 * char) + np.array(CHAR, np.float32) / 255.0 * 0.9 * char
    hot = np.clip(1.0 - above / (hot_band * 1.8), 0.0, 1.0)[..., None]
    glow = np.array(EMBER, np.float32) / 255.0 * (1.0 - hot) + np.array(EMBER_HOT, np.float32) / 255.0 * hot
    in_band = ((above >= 0.0) & (above < hot_band * 1.8))[..., None]
    rgb = np.where(in_band, glow, rgb)
    alpha = np.where(above < 0.0, 0.0, alpha)
    out = np.dstack([rgb, alpha])
    return Image.fromarray(np.clip(out * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def _extent(head: Image.Image, y0: float, y1: float) -> Optional[Tuple[float, float]]:
    """The leftmost and rightmost x (frame pixels) of ``head`` between rows
    ``y0`` and ``y1`` (frame pixels), or None where nothing is."""
    s = K.scale
    band = head.getchannel("A").crop((0, max(0, int(y0 * s)), head.width, max(1, min(head.height, int(y1 * s)))))
    box = band.getbbox()
    return None if box is None else (box[0] / s, box[2] / s)


def _hellfire(frame_idx: int, nframes: int) -> Image.Image:
    """A frame of ``hellfire_death``: struck, hell's fire comes up from below
    it, takes it from its chin up, and it goes up in embers and wisps."""
    u = R.shot(frame_idx, nframes)
    img = K.new_frame()
    if frame_idx == nframes - 1:
        # Gone into the ether: nothing is left.
        return K.downsample(img)
    i = frame_idx
    pose = _hellfire_pose(u, i)
    burnt = _burnt(u)
    centre = _head_point(pose, (2.0, -10.0))
    ignite = smoothstep((u - 0.06) / 0.16)
    # The head and its own fire, painted apart, to be burnt from below.
    # The burn reads its pixels, so a recording paints it.
    head = rigdoc.raster_input_canvas(K.new_frame().size) if burnt > 0.0 else K.new_frame()
    _fire(head, pose, i)
    turn, sq = float(pose["rot"]), float(pose["sq"])  # type: ignore[arg-type]
    at = _head_point(pose, (0.0, 0.0))
    for part, name in SPIRIT_HEAD.layers(pose):
        K.place(head, part, at, name, turn, sq)
    K.place(head, _torn_threads(-float(pose["trail"]) + 180.0 - turn), at, "torn", turn, sq)  # type: ignore[arg-type]
    # Where the burn is: from under its chin (not its own fire) to over its
    # ears. Its own fire burns first.
    top, bottom = centre[1] - 70.0, centre[1] + 46.0
    line = bottom + 6.0 - burnt * (bottom - top + 16.0)
    span = _extent(head, line - 26.0, line + 4.0) if burnt > 0.0 else None
    left, right = span if span is not None else (centre[0] - 52.0, centre[0] + 52.0)
    left, right = min(left, centre[0] - 18.0), max(right, centre[0] + 18.0)
    mid, half = (left + right) / 2.0, (right - left) / 2.0
    # Its red glow, going out as it burns.
    if burnt < 0.8:
        K.place(img, _glow(66.0 * (1.0 - 0.6 * burnt)), centre, "glow")
    # The fire dies as there is less of it to burn.
    flames = ignite * (1.0 - smoothstep((u - 0.56) / 0.16))
    # Tall fire behind it.
    if flames > 0.0:
        for k in range(5):
            x = mid + half * 0.9 * (k / 2.0 - 1.0)
            f = _flicker(i, k + 11)
            length = (52.0 + 30.0 * (1.0 - abs(k / 2.0 - 1.0)) + 12.0 * f) * flames * (1.0 - 0.45 * burnt)
            if length < 8.0:
                continue
            K.place(img, _hell_tongue(length, 34.0 + 4.0 * f, 12.0 * f), (x, line + 8.0), f"hellfire_behind_{k}", 270.0 + 14.0 * (k / 2.0 - 1.0) + 6.0 * f)
    if burnt <= 0.0:
        rigdoc.composite_canvas(img, head)
    else:
        rigdoc.composite_layer(img, _burn_away(head, line, i, burnt), (0, 0), name="burning_head")
    # Over its front: a bed of fire along the burn and its tongues licking
    # up out of it.
    if flames > 0.0:
        n = 8
        for k in range(n):
            t = k / (n - 1.0) * 2.0 - 1.0
            x = mid + half * t * (0.95 + 0.08 * math.sin(i * 1.3 + k))
            f = _flicker(i, k + 3)
            length = (10.0 + 14.0 * (1.0 - abs(t)) + 8.0 * f + 14.0 * _hash(i, k)) * flames
            if length < 6.0:
                continue
            K.place(img, _hell_tongue(length, 16.0 + 8.0 * _hash(i, k, 2.0) + 3.0 * f, 10.0 * f), (x, line + 10.0 + 6.0 * abs(t) + 4.0 * _hash(i, k, 3.0)),
                    f"hellfire_{k}", 270.0 + 22.0 * t + 12.0 * f)
    # What burns goes up: embers, and the spirit itself in pale wisps.
    for k in range(18):
        born = 0.16 + 0.72 * _hash(k, 1.0)
        age = u - born
        if age <= 0.0 or age > 0.36:
            continue
        b_line = max(top, bottom + 6.0 - _burnt(born) * (bottom - top + 16.0))
        x0 = centre[0] + 56.0 * (2.0 * _hash(k, 2.0) - 1.0)
        at_ = (x0 + 12.0 * math.sin(age * 9.0 + k), b_line - 10.0 - 220.0 * age)
        if at_[1] < 16.0:
            continue
        size = (1.5 + 1.8 * _hash(k, 3.0)) * (1.0 - age / 0.36 * 0.6)
        K.place(img, _ember(size, k), at_, f"ember_{k}", opacity=1.0 - smoothstep(age / 0.36))
    # The spirit goes up out of the fire: pale wisps, and its last and
    # biggest as the fire goes out.
    for k in range(5):
        born = 0.34 + 0.1 * k
        age = u - born
        if age <= 0.0 or age > 0.42:
            continue
        b_line = max(top, bottom + 6.0 - _burnt(born) * (bottom - top + 16.0))
        x0 = centre[0] + 34.0 * math.sin(k * 2.4)
        size = 22.0 * (1.0 - age)
        # It rises, and fades where the frame ends.
        at_ = (x0 + 6.0 * math.sin(age * 7.0 + k), max(b_line - 4.0 - 100.0 * age, 18.0 + 3.6 * size))
        K.place(img, _ether(size, i + k), at_, f"ether_{k}", opacity=1.0 - smoothstep(age / 0.42))
    if u < 0.12:
        # The blow that ends it.
        K.place(img, R.burst(K, 50.0 + 80.0 * u, (255, 240, 220, 255), (255, 90, 40, 255), 12), centre, "struck")
    fade = 1.0 - smoothstep((u - 0.88) / 0.1)
    img = rigdoc.faded_canvas(img, max(0.0, fade) * SPIRIT_OPACITY)
    return K.downsample(img)


def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    if anim == "unseen":
        return K.downsample(K.new_frame())
    if anim == "hellfire_death":
        return _hellfire(frame_idx, nframes)
    if anim in SSJ_ROWS:
        img = K.new_frame()
        _ssj(img, anim, frame_idx, nframes)
        return K.downsample(img)
    if anim in RING_ROWS:
        img = K.new_frame()
        _spirits(img, anim, frame_idx, behind=True)
        _spirits(img, anim, frame_idx, behind=False)
        return K.downsample(rigdoc.faded_canvas(img, SPIRIT_OPACITY))
    pose = _pose(anim, frame_idx, nframes)
    spirit = float(pose["spirit"]) >= 0.5  # type: ignore[arg-type]
    head = SPIRIT_HEAD if spirit else LIVING_HEAD
    img = K.new_frame()
    centre = _head_point(pose, (2.0, -10.0))
    if spirit:
        K.place(img, _glow(64.0 + 6.0 * float(pose["flame"])), centre, "glow")  # type: ignore[arg-type]
    _fire(img, pose, frame_idx)
    leash = _leash(anim, R.shot(frame_idx, nframes))
    if leash is not None:
        links, reach = leash
        if links > 0.0:
            neck = _head_point(pose, NECK)
            drop = max(8.0, REST_AT[1] + CHAIN_FLOOR - neck[1])
            K.place(img, _chain(drop, reach * (CHAIN_LONG - drop), links), neck, "leash")
    turn, sq = float(pose["rot"]), float(pose["sq"])  # type: ignore[arg-type]
    at = _head_point(pose, (0.0, 0.0))
    for part, name in head.layers(pose):
        K.place(img, part, at, name, turn, sq)
        if name == "eyes" and spirit:
            # The same eyes gone bloodshot, over them, at no opacity: the game
            # shows them as much as it is hurt (a `wounded` track; Jon,
            # 2026-10-29: "eyes should get redder and more bloodshot as damage
            # against them increases"). A baked frame is the head unhurt.
            K.place(img, head.eyes(str(pose["eyes"]), pose["look"], bloodshot=True), at, "eyes_wounded", turn, sq,  # type: ignore[arg-type]
                    opacity=WOUNDED_PREVIEW)
    if spirit:
        K.place(img, _torn_threads(-float(pose["trail"]) + 180.0 - turn), at, "torn", turn, sq)  # type: ignore[arg-type]
        _licks(img, pose, frame_idx)
    _effects_over(img, anim, pose, frame_idx, nframes)
    fade = float(pose["fade"]) * (SPIRIT_OPACITY if spirit else 1.0)  # type: ignore[arg-type]
    if fade < 0.999:
        img = rigdoc.faded_canvas(img, max(0.0, fade))
    return K.downsample(img)


# ---- Publishing ----------------------------------------------------------------


def _body_box() -> Tuple[float, float, float, float]:
    x0, y0, x1, y1 = BODY_HEAD_PX
    return (REST_AT[0] + x0 * ZOOM, REST_AT[1] + y0 * ZOOM, REST_AT[0] + x1 * ZOOM, REST_AT[1] + y1 * ZOOM)


def _socket(p: Point) -> dict:
    x, y = _head_point(FLOAT, p)
    s = OUT[0] / FRAME_SIZE[0]
    return {"source": f"{TARGET_NAME}.geometry", "point": {"x": round(x * s, 1), "y": round(y * s, 1)}}


TRAITS = ["boss", "monster", "wolf", "spirit", "flying", "evil"]

ACTOR_METADATA = {
    "actor": {"character_id": "npc_wolfenstein_inugami", "display_name": DISPLAY_NAME},
    "body": {"body_plan": "Floating", "body_kind": "Standard", "mass_class": "Light", "traits": TRAITS, "locomotion_hint": "Fly"},
    "capabilities": {
        "traversal": {"walk": None, "jump": None, "climb": None, "fly": True, "swim": None},
        "interactions": {"talk": None, "trade": None, "carry": None},
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "aggressive"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": TRAITS,
    "sockets": {"mouth": _socket((18.0, 6.0)), "neck": _socket(NECK), "nose": _socket(NOSE_TIP)},
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.fly": {"animation": "drift", "events": []},
        "combat.hurt": {"animation": "hit", "events": []},
        "combat.death": {"animation": "death", "events": []},
    },
    "authoring_description": (
        "The Inugami: Wolfenstein's wolf head, torn off his dead body and risen as a dog spirit. "
        "His own head (the Insanity Wolf eyes, the snarl, the brain in a jar) in the red glow of a "
        "ghost, the torn stitches hanging from its ruff, ghost fire streaming from its neck."
    ),
    "gameplay_description": (
        "A floating boss that hunts: it stalks you at your height, lunges, pounces with a shock "
        "both ways along the floor, calls lightning down on marks on the floor, howls a ring "
        "that pushes, and cracks its broken leash along the floor. Its fire gutters out once in "
        "a long cycle. In the chase a ward of blue hitodama makes it unhurtable, until Morinu's "
        "spell breaks it."
    ),
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    # Measured from painted pixels, so before the build, which records its
    # frames without painting them.
    _head_edge()
    return K.render(TARGET_NAME, ROWS, render_frame, out_dir, ACTOR_METADATA, _body_box())


def main(argv: Optional[list] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=f"Render the {DISPLAY_NAME} spritesheet.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[2] / "generated" / TARGET_NAME)
    args = parser.parse_args(argv)
    for path in render(args.out_dir):
        print(path)
    return 0


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}

if __name__ == "__main__":
    raise SystemExit(main())
