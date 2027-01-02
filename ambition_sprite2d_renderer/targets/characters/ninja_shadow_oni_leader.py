"""Sprite generator for the Shadow Oni Leader: the master of the Shadow Dojo.

The look (2026-10-13, a redraw: Jon, "the ninja oni leader also needs redone
artwork"; the picture the ninjas of the game come from has him in it): a tall
man of 183 cm in the armour of a warlord, seen three quarters from the front,
facing right. His ninjas are grey and bare of ornament. He is black and blue,
and all of him is plate and cord:

- a helmet with two great horns that go up and out, dark outside and red
  inside, and a guard for his neck behind;
- a mask the colour of bone, with the brow and the teeth of a skull, and two
  red lights where its eyes are (the eyes of his ninjas are his);
- a cuirass and a long skirt of small plates in rows, laced in dark blue, and
  a guard like them on each shoulder;
- sleeves of dark teal under plates on his forearms; plates on his shins;
- a great sword, longer than the sword of his duelist.

He shows no skin. He is a man in armour and not a demon: the oni is his mask.
There is no drop shadow.

He is Zorlack 65536, the last leader of the Shadow Clan: the clan's
ancestral wall has 65536 places for Zorlacks, and his is the last
(the story repo's `story_and_world_directions_2026-11-18.md`). His name was
first a secret, kept off his nameplate under the title "Shadow Oni Leader"
(Jon, 2026-10-13); on 2026-11-24 Jon had him renamed, so the nameplate and
the catalog row say his name. No art of this file writes it.

A pose that is held keeps the sword off his face. At rest he does not hold a
guard: the point of his sword is on the ground in front of him and his two
hands are on the end of its grip. He waits.

The rows are the ones a striker of the game plays, the eleven the old sheet
had: ``idle``, ``walk`` (the sword low at his side), ``run`` and ``dash`` (the
sword behind him), ``jump``, ``fall``, ``slash`` (one cut with two hands, from
over his far shoulder to the ground), ``hit``, ``death``, and the two poses of
a blink: ``blink_out`` (his open hand out: the order) and ``blink_in`` (he
comes back low). The warp of a blink is the engine's. ``front`` is the row he
turns through: he faces you, the sword planted in front of him. After his
Smash moves come his reactions (hits, launches, on the floor and up again,
the teeter, the run's stop and ``turnaround``), the sword always in his hand.

He is a person of ``_person_rig``: the bones, the poses and the frame are
shared; the head, the armour, the sword and how he stands are his.
"""

from __future__ import annotations

import contextlib
import math
from typing import List

from PIL import Image

from ambition_sprite2d_renderer.authoring.rig import lerp as lerp_
from ...authoring import rigdoc
from ..projectiles import windmill_shuriken

from ._ai_era_kit import WHITE, RGBA, Point, bezier, pin
from . import _person_rig as R
from ._person_rig import Build, Person, Stamp, loop, shot
from ._round_looks import round_preview

TARGET_NAME = "ninja_shadow_oni_leader"
TARGET_BASENAME = TARGET_NAME
DISPLAY_NAME = "Zorlack 65536"

ACTOR_METADATA = {
    "actor": {"character_id": "npc_ninja_shadow_oni_leader", "display_name": "Zorlack 65536"},
    "lineage": {
        "family": "npc_ninja_shadow_oni_leader",
        "variant": "the_warlord",
        "parents": ["npc_ninja_shadow_oni_leader/moon_steel"],
        "creator": {
            "kind": "model",
            "model": "Claude Opus 5.5",
        },
        "method": "person_rig",
        "revision": "first_draft",
    },
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Medium",
        "traits": ["story", "humanoid", "enemy", "combatant", "ninja", "leader", "oni", "oni_mask", "horned_silhouette"],
        "locomotion_hint": "Walk",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": None,
            "climb": None,
            "fly": None,
            "swim": None,
            "crawl": None,
            "use_lifts": True,
            "door_access": ["public"],
        },
        "interactions": {
            "talk": True,
            "trade": None,
            "carry": None,
            "open_doors": ["public"],
        },
    },
    "brain": {"default_preset": "melee_brute_striker"},
    "actions": {"default_preset": "striker_swipe"},
    "visual": {"default_pose": "idle"},
    "tags": ["story", "humanoid", "enemy", "combatant", "ninja", "leader", "oni", "oni_mask", "horned_silhouette"],
    "sockets": {
        "head": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 24.0},
        },
        "chest": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 54.0},
        },
        "hand_l": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 48.0, "y": 64.0},
        },
        "hand_r": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 80.0, "y": 64.0},
        },
        "speech_bubble": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 8.0},
        },
        "weapon_grip": {
            "source": "explicit.profile.combat_humanoid",
            "point": {"x": 80.0, "y": 64.0},
        },
        "weapon_tip": {
            "source": "explicit.profile.combat_humanoid",
            "point": {"x": 104.0, "y": 60.0},
        },
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "action.melee.primary": {
            "animation": "cleaver",
            "events": [
                {
                    "t": 0.36,
                    "event": "hitbox_active_start",
                    "source": "explicit.profile.combat_humanoid",
                },
                {
                    "t": 0.48,
                    "event": "hitbox_active_end",
                    "source": "explicit.profile.combat_humanoid",
                },
            ],
        },
    },
}


#: The ink of the cartoon cast.
OUTLINE: RGBA = (21, 19, 26, 255)
#: The black and blue of his armour: its plates are near black, and the rows
#: of its lacing are a dark blue that can be seen on them.
PLATE: RGBA = (34, 38, 64, 255)
#: The front of his cuirass, a step up from the rest of him: it stands out of a
#: dark room.
CHEST: RGBA = (62, 74, 124, 255)
PLATE_DARK: RGBA = (24, 28, 54, 255)
PLATE_LIGHT: RGBA = (96, 114, 172, 255)
LACE: RGBA = (88, 110, 180, 255)
HELM: RGBA = (31, 33, 56, 255)
HELM_DARK: RGBA = (22, 24, 44, 255)
HELM_LIGHT: RGBA = (96, 114, 172, 255)
#: His horns: dark outside, red inside.
HORN: RGBA = (82, 68, 74, 255)
HORN_DARK: RGBA = (46, 36, 44, 255)
RED: RGBA = (210, 50, 48, 255)
RED_DARK: RGBA = (146, 32, 40, 255)
RED_LIGHT: RGBA = (226, 92, 76, 255)
#: His mask is the colour of bone.
BONE: RGBA = (234, 228, 208, 255)
BONE_SHADE: RGBA = (180, 174, 162, 255)
BONE_DEEP: RGBA = (84, 76, 82, 255)
SOCKET: RGBA = (16, 14, 22, 255)
EYE: RGBA = (240, 36, 40, 255)
EYE_HOT: RGBA = (255, 150, 118, 255)
#: His sleeves: a dark teal.
TEAL: RGBA = (38, 106, 112, 255)
TEAL_DARK: RGBA = (38, 106, 112, 255)
IRON: RGBA = (84, 93, 122, 255)
IRON_DARK: RGBA = (84, 93, 122, 255)
GLOVE: RGBA = (54, 54, 72, 255)
GLOVE_DARK: RGBA = (54, 54, 72, 255)
BRASS: RGBA = (222, 176, 84, 255)
BRASS_DARK: RGBA = (150, 104, 44, 255)
STEEL: RGBA = (226, 232, 240, 255)
STEEL_DARK: RGBA = (150, 160, 180, 255)
STEEL_LIGHT: RGBA = (255, 255, 255, 255)
CUT: RGBA = (236, 242, 250, 255)

#: 183 cm (168 cm is 108 pixels), and wide at the shoulder.
BUILD = Build(hip_up=52.6, thigh=25.6, shin=24.6, neck=(1.0, -39.4), upper=20.6, fore=19.4, near_shoulder=(-8.6, -35.0), far_shoulder=(10.0, -34.6),
              near_hip=(-4.4, 0.0), far_hip=(4.4, 0.0), head_up=(1.4, -12.2), height=117.6, half_width=(16.0, 18.0))

X = Person(TARGET_NAME, BUILD, frame=(288, 224), ground=210.0, cx=132.0)
K = X.K
# The flat cartoon look (Jon, 2026-12-27): thick ink, one tone, and a far limb
# the colour of the near one.
K.ink, K.weight, K.flat = OUTLINE, 1.4, True
P = X.P
U = X.U
FRAME_SIZE = X.frame
TOP = BUILD.neck[1] - 2.0
#: How far under his hips the skirt of his armour goes.
SKIRT = 25.0
#: The sword: its blade past the guard, the guard in front of his near hand,
#: and the end of the grip behind it (his far hand is there).
BLADE = 60.0
GUARD_AT = 3.6
BUTT = 10.0


def _curve(start: Point, *segments) -> List[Point]:
    """A line of cubic bends from ``start``: each ``(control, control, end)``."""
    out = [start]
    for a, b, end in segments:
        out += bezier(out[-1], a, b, end, 10)[1:]
    return out


def _lame(d, x0: float, x1: float, y: float, sag: float = 1.6, colour: RGBA = LACE, width: float = 1.5) -> None:
    """The lacing under one broad row of plates. Few and thick: at the size of
    the game a line for each small plate was mud."""
    K.line(d, [K.at(x, yy) for x, yy in _curve((x0, y), ((x0 * 0.6 + x1 * 0.4, y + sag), (x0 * 0.4 + x1 * 0.6, y + sag), (x1, y)))], colour, width)


#: The skirt: where its hanging plates part, at the waist and at the hem.
TASSETS = ((-3.6, -5.0), (4.4, 6.4))


def _trunk_shape(hb: float, hf: float, hem: float) -> List[Point]:
    """The cuirass, in at the sash, and the skirt out under it, its hem round
    under each hanging plate."""
    low_b, low_f = -14.4 - hb * 1.5, 15.4 + hf * 1.5
    a, b = TASSETS[0][1] - hb * 0.6 + hf * 0.3, TASSETS[1][1] - hb * 0.3 + hf * 0.7
    def under(x0: float, x1: float):
        return ((x0 + (x1 - x0) * 0.2, hem + 2.6), (x0 + (x1 - x0) * 0.8, hem + 2.6), (x1, hem - 0.4))
    return _curve((-5.0, TOP), ((-9.0, TOP), (-14.0, TOP + 2.0), (-14.2, -31.0)), ((-14.4, -24.0), (-11.4, -16.0), (-10.8, -9.0)), ((-11.6, 2.0), (low_b + 1.0, 12.0), (low_b, hem - 0.4)),
                  under(low_b, a), under(a, b), under(b, low_f), ((low_f - 0.6, 12.0), (12.4, 2.0), (11.6, -9.0)), ((12.4, -16.0), (14.0, -22.0), (13.2, -30.0)),
                  ((13.0, TOP + 2.0), (9.0, TOP), (5.0, TOP)))


def _knot(d, x: float) -> None:
    """The red cord at his chest: a knot and its two ends."""
    K.poly(d, [K.at(x - 0.6, -26.0), K.at(x - 4.2, -18.4), K.at(x - 1.4, -17.8), K.at(x + 0.4, -23.0)], RED_DARK, OUTLINE, 1.0)
    K.poly(d, [K.at(x + 0.4, -26.0), K.at(x + 3.8, -17.8), K.at(x + 1.0, -16.8), K.at(x - 0.6, -23.0)], RED, OUTLINE, 1.0)
    K.oval(d, K.at(x, -26.6), 2.6, 2.2, RED, OUTLINE, 1.0)


#: The middle of his chest in the three-quarter view: under his chin.
MIDDLE = 6.4


def _front(d, hb: float, hf: float, middle: float = MIDDLE, tie: bool = False) -> None:
    """The cuirass and the skirt: broad rows of plates, the cord at his chest,
    and his sash."""
    K.poly(d, [K.at(-40.0, -44.0), K.at(40.0, -44.0), K.at(40.0, -12.0), K.at(-40.0, -12.0)], CHEST)
    for y in (-28.0, -21.6, -15.4):
        _lame(d, -18.0, 18.0, y, colour=PLATE)
    K.poly(d, [K.at(x, y) for x, y in _curve((-15.0, TOP - 2.0), ((-6.0, TOP + 5.4), (8.0, TOP + 5.4), (16.0, TOP - 2.0)))], PLATE_LIGHT, OUTLINE, 1.2)
    if not tie:
        _knot(d, middle)
    # The skirt: three hanging plates, two rows of lacing, a bright hem.
    for y in (3.0, 12.0):
        _lame(d, -34.0, 34.0, y, 1.0)
    low = SKIRT - 4.4
    K.poly(d, [K.at(-44.0, low), K.at(44.0, low), K.at(44.0, SKIRT + 8.0), K.at(-44.0, SKIRT + 8.0)], PLATE_LIGHT)
    for top, bottom in TASSETS:
        K.line(d, [K.at(top, -8.0), K.at(bottom - hb * 0.5 + hf * 0.5, SKIRT + 1.0)], OUTLINE, 1.7)
    # His sash: red, with a brass clasp.
    K.poly(d, [K.at(-40.0, -13.4), K.at(40.0, -13.0), K.at(40.0, -5.6), K.at(-40.0, -6.0)], RED, OUTLINE, 1.6)
    K.rrect(d, K.home[0] + middle - 3.6, K.home[1] - 14.0, K.home[0] + middle + 3.6, K.home[1] - 5.0, 1.0, BRASS, OUTLINE, 1.4)


_plain_torso = R.make_torso(K, ("oni_leader",), PLATE, PLATE, back=(11.8, 12.2, 10.2, 12.8), front=(10.4, 12.4, 11.2, 13.4), hem_y=SKIRT, top=TOP,
                            shoulders=((-8.2, -34.2), (8.6, -33.8)), shoulder_r=(6.8, 6.0), neck=(-4.4, 4.4), shade_from=9.4)


def _torso(hem_back: int, hem_front: int, drop=None):
    hb, hf = float(hem_back), float(hem_front)
    hem = SKIRT if drop is None else min(SKIRT, float(drop))
    return K.solid(("oni_leader_trunk", hem_back, hem_front, hem), lambda d: K.poly(d, [K.at(x, y) for x, y in _trunk_shape(hb, hf, hem)], WHITE), PLATE,
                   lambda d: _front(d, hb, hf), outline=1.3)


_torso.__dict__.update(_plain_torso.__dict__)
X.torso = _torso

NEAR_EYE = (1.4, 0.2)
FAR_EYE = (9.4, 0.1)


#: The guard of his neck, out behind him, and the jaw of his mask.
NECK_GUARD = _curve((-6.0, -7.0), ((-12.0, -5.0), (-16.6, 0.0), (-18.4, 8.4)), ((-14.0, 12.6), (-8.0, 12.4), (-3.0, 10.0)), ((-2.0, 4.0), (-3.0, -4.0), (-6.0, -7.0)))
MASK = _curve((-3.0, -5.0), ((-4.0, 2.0), (-3.6, 7.0), (-1.4, 10.4)), ((0.6, 14.0), (6.4, 14.6), (9.0, 11.6)), ((11.4, 8.0), (12.0, 1.0), (11.4, -5.0)))
BOWL = _curve((-12.6, -3.4), ((-13.4, -12.0), (-7.0, -17.0), (0.6, -17.0)), ((8.0, -17.0), (12.4, -11.6), (12.8, -6.4)))


def _helmet_shape(d) -> None:
    for part in (NECK_GUARD, MASK, BOWL):
        K.poly(d, [K.at(x, y) for x, y in part], WHITE)
    K.poly(d, [K.at(-12.6, -7.2), K.at(12.0, -8.4), K.at(16.0, -4.6), K.at(14.0, -2.6), K.at(-12.8, -2.4)], WHITE)


def _helmet(d) -> None:
    # The guard of his neck: three broad rows.
    K.poly(d, [K.at(x, y) for x, y in NECK_GUARD], HELM, OUTLINE, 1.4)
    for x0, x1, y in ((-15.2, -4.6, 0.8), (-17.4, -4.0, 5.6)):
        K.line(d, [K.at(x0, y), K.at(x1, y + 1.8)], LACE, 1.5)
    K.poly(d, [K.at(x, y) for x, y in MASK], BONE, OUTLINE, 1.6)


def _mask(d) -> None:
    # The sockets of a skull, low at the nose; the hole of its nose; its teeth.
    K.poly(d, [K.at(x, y) for x, y in _curve((-2.0, -4.6), ((0.6, -3.6), (3.4, -2.4), (5.0, -0.4)), ((4.8, 2.4), (2.8, 3.4), (0.8, 3.0)), ((-1.4, 2.4), (-2.6, -1.0), (-2.0, -4.6)))], SOCKET)
    K.poly(d, [K.at(x, y) for x, y in _curve((11.2, -4.6), ((9.6, -3.4), (8.0, -2.2), (7.2, -0.4)), ((7.4, 2.2), (8.8, 3.0), (9.8, 2.6)), ((11.2, 1.8), (11.8, -1.6), (11.2, -4.6)))], SOCKET)
    K.poly(d, [K.at(6.4, 2.6), K.at(8.0, 5.6), K.at(5.0, 5.6)], SOCKET)
    K.line(d, [K.at(x, y) for x, y in ((-1.0, 9.0), (10.2, 8.8))], SOCKET, 1.2)
    for x, y in ((1.6, 8.9), (4.4, 8.9), (7.2, 8.8)):
        K.line(d, [K.at(x, y - 1.8), K.at(x, y + 1.9)], SOCKET, 1.0)
    # The bowl over the brow of the mask, its band and peak, and a brass disc.
    K.poly(d, [K.at(x, y) for x, y in BOWL + [(12.8, -4.0), (-12.6, -3.4)]], HELM)
    K.line(d, [K.at(x, y) for x, y in _curve((-5.6, -8.0), ((-5.8, -12.0), (-4.6, -15.0), (-2.6, -17.0)))], HELM_LIGHT, 1.3)
    K.poly(d, [K.at(-13.6, -7.0), K.at(12.0, -8.2), K.at(16.2, -4.4), K.at(14.0, -2.6), K.at(-13.8, -2.6)], HELM_LIGHT, OUTLINE, 1.5)
    K.oval(d, K.at(5.0, -9.4), 3.2, 3.2, BRASS, OUTLINE, 1.3)


_head = R.make_head(K, ("oni_leader",), BONE, BONE, BONE, skull=(0.2, -2.4, 8.4, 9.0), jaw=(3.0, 4.6, 6.0, 7.4),
                    nose=None, ear=None, shape=_helmet_shape, under=_helmet, over=_mask, far_shade=False)


def _eyes(mode: str):
    """The two red lights in the sockets of his mask. Shut, each is a red
    line; struck, they are wide."""

    def paint(d) -> None:
        for (ex, ey), k in ((NEAR_EYE, 1.0), (FAR_EYE, -0.8)):
            if mode in ("closed", "wince", "happy"):
                K.line(d, [K.at(ex - 2.4 * k, ey - 0.6), K.at(ex + 2.2 * k, ey + 1.0)], EYE, 1.2)
                continue
            tall = 2.6 if mode == "wide" else 1.9
            K.poly(d, [K.at(ex - 2.6 * k, ey - tall), K.at(ex + 2.6 * k, ey + 0.3), K.at(ex + 1.6 * k, ey + tall * 0.9), K.at(ex - 1.6 * k, ey + tall * 0.8)], EYE)
            K.oval(d, K.at(ex + 0.1 * k, ey + 0.3), 1.0, 0.9, EYE_HOT)

    return K.piece(("oni_leader_eyes", mode), paint)


#: A horn from its root, which goes out to -x: its outside edge from the root
#: to the point, its inside edge back, the red of its inside, and the rings of
#: its outside.
HORN_OUTSIDE = tuple(_curve((-4.2, 1.6), ((-13.0, -4.0), (-14.0, -18.0), (-5.4, -27.0))))
HORN_INSIDE = tuple(_curve((-5.4, -27.0), ((-8.6, -17.0), (-6.0, -7.0), (4.6, -2.0))) + [(4.2, 2.0)])
HORN_RED = tuple(_curve((-5.4, -27.0), ((-11.4, -17.0), (-9.6, -5.6), (1.6, -0.2))) + list(HORN_INSIDE[-2::-1]))
HORN_RINGS = (((-10.8, -7.0), (-7.4, -8.0)), ((-11.6, -14.0), (-8.8, -14.0)))


def _horn_shape(d, root, out: float, s: float) -> None:
    K.poly(d, [K.at(root[0] - out * x * s, root[1] + y * s) for x, y in HORN_OUTSIDE + HORN_INSIDE], WHITE)


def _horn_detail(d, root, out: float, s: float) -> None:
    K.poly(d, [K.at(root[0] - out * x * s, root[1] + y * s) for x, y in HORN_RED], RED)
    for a, b in HORN_RINGS:
        K.line(d, [K.at(root[0] - out * a[0] * s, root[1] + a[1] * s), K.at(root[0] - out * b[0] * s, root[1] + b[1] * s)], OUTLINE, 1.2)


def _horn(near: bool):
    """A horn from its root at ``home``, on a side of the helmet: it goes out
    from the helmet and then up, and its point comes in again. The near horn
    goes out behind him and the far horn in front of him; the side of each
    that is toward the other is red."""
    out = -1.0 if near else 1.0
    s = 1.0 if near else 0.88
    return K.solid(("oni_leader_horn", near), lambda d: _horn_shape(d, (0.0, 0.0), out, s), HORN, lambda d: _horn_detail(d, (0.0, 0.0), out, s), outline=1.2,
                   rim=0.3, shade=0.3, shade_colour=HORN_DARK)


def _horn_at(ctx, x: float, y: float):
    a = math.radians(ctx.turn)
    return (ctx.head[0] + x * math.cos(a) - y * math.sin(a), ctx.head[1] + x * math.sin(a) + y * math.cos(a))


def _horns_back(ctx) -> List[Stamp]:
    """The far horn is behind his helmet."""
    return [(_horn(False), _horn_at(ctx, 7.6, -8.6), "far_horn", ctx.turn)]


X.layers["back"].append(_horns_back)
X.head_layers = lambda pose: [(_head(), "head"), (_eyes(str(pose["eyes"])), "eyes")]


def _horn_front(ctx) -> List[Stamp]:
    """The near horn, on the near side of his helmet, over all of his head."""
    return [(_horn(True), _horn_at(ctx, -6.6, -8.0), "near_horn", ctx.turn)]


X.neck = R.make_neck(K, HELM_DARK, 9.0)
# Dark sleeves, plates on his forearms, dark gloves; dark trousers under the
# skirt and guards on his shins. The far limbs are the colour of the near ones.
X.upper_arm = lambda near: [(0.0, 1.0, 14.0, 11.6, HELM)]
X.forearm = lambda near: [(0.0, 1.0, 11.4, 9.0, HELM), (0.24, 0.96, 13.0, 10.4, IRON)]
X.thigh = lambda near: [(0.0, 1.0, 14.6, 12.4, HELM)]
X.shin = lambda near: [(0.0, 0.3, 12.4, 11.6, HELM), (0.18, 1.0, 13.0, 9.6, IRON)]
_other_hands = R.make_hand(K, GLOVE, GLOVE, OUTLINE, size=1.16)


#: How big his fists are.
FIST = 0.86


def _hand(mode: str, near: bool):
    """A fist: an iron plate on its back, and the lines of its fingers."""
    if mode != "fist":
        return _other_hands(mode, near)

    def at(points):
        return [K.at(x * FIST, y * FIST) for x, y in points]

    def shape(d) -> None:
        K.poly(d, at(_curve((-2.6, -4.6), ((2.0, -6.4), (8.6, -5.8), (9.6, -1.6)), ((10.4, 2.6), (7.6, 6.0), (3.0, 6.0)), ((0.0, 6.0), (-2.6, 5.0), (-2.6, 4.6)))), WHITE)

    def detail(d) -> None:
        for y in (-1.8, 1.2, 3.8):
            K.line(d, at([(6.0, y), (9.8, y - 0.3)]), OUTLINE, 1.0)
        K.poly(d, at([(-3.4, -7.4), (3.4, -7.4), (5.0, -3.0), (4.4, 3.0), (-3.4, 3.4)]), IRON, OUTLINE, 1.1)

    return K.solid(("oni_leader_fist",), shape, GLOVE, detail, outline=1.1)


_hand.spec = _other_hands.spec
X.hand = _hand


def _shin_guard(length: float, near: bool, edge: bool):
    """His calf from the knee along +x (its front is -y): an iron guard tied
    on with two red cords, and a cap on the knee."""
    del near
    end = length - 1.0
    calf = [(0.0, -6.2), (length, -4.6), (length, 4.8), (length * 0.4, 6.8), (0.0, 6.2)]
    guard = [(1.0, -7.6), (end, -6.0), (end, 1.8), (1.0, 3.0)]

    def at(points):
        return [K.at(x, y) for x, y in points]

    def shape(d) -> None:
        K.poly(d, at(calf), WHITE)
        K.poly(d, at(guard), WHITE)
        K.oval(d, K.at(0.0, 0.0), 6.2, 6.2, WHITE)
        K.oval(d, K.at(0.6, -2.4), 5.4, 5.6, WHITE)

    def detail(d) -> None:
        K.poly(d, at(guard), IRON, OUTLINE, 1.3)
        K.line(d, at([(4.0, -2.6), (end, -2.2)]), OUTLINE, 1.1)
        for x in (length * 0.42, length * 0.74):
            K.line(d, at([(x, -7.4), (x, 7.0)]), RED, 2.2)
        K.oval(d, K.at(0.6, -2.4), 5.4, 5.6, PLATE_LIGHT, OUTLINE, 1.3)

    return K.solid(("oni_leader_shin_guard", round(length, 2), edge), shape, HELM, detail, outline=1.3 if edge else 0.0)


X.shin_piece = _shin_guard

#: His feet: black tabi, split at the big toe, in straw sandals tied with red cord.
STRAW: RGBA = (208, 170, 106, 255)
_SOLE = BUILD.ankle_up


def _tabi(near: bool):
    del near
    foot = _curve((-5.0, _SOLE - 1.0), ((-5.4, -1.0), (-4.8, -3.0), (-3.8, -4.6)), ((-1.0, -5.0), (1.6, -5.0), (3.8, -4.4)), ((6.0, -2.4), (9.0, -2.4), (11.6, -1.4)),
                  ((13.8, -0.4), (13.8, _SOLE - 1.6), (12.8, _SOLE - 1.0)))
    sandal = [(-5.8, _SOLE - 2.2), (13.6, _SOLE - 2.2), (14.0, _SOLE + 0.4), (-5.6, _SOLE + 0.4)]

    def shape(d) -> None:
        K.poly(d, [K.at(x, y) for x, y in foot], WHITE)
        K.poly(d, [K.at(x, y) for x, y in sandal], WHITE)

    def detail(d) -> None:
        # Between his big toe and the rest.
        K.line(d, [K.at(x, y) for x, y in _curve((8.4, -2.6), ((8.2, -1.0), (8.6, 0.0), (9.6, _SOLE - 1.6)))], OUTLINE, 1.4)
        K.line(d, [K.at(-5.4, -2.6), K.at(4.6, -3.2)], RED, 2.0)
        K.line(d, [K.at(3.4, -3.4), K.at(7.8, _SOLE - 2.0)], RED, 1.7)
        K.line(d, [K.at(1.0, _SOLE - 2.0), K.at(6.0, -2.4)], RED, 1.7)
        K.poly(d, [K.at(x, y) for x, y in sandal], STRAW, OUTLINE, 1.1)

    return K.solid(("oni_leader_tabi",), shape, GLOVE, detail, outline=1.2)


_tabi.spec = R.make_shoe(K, GLOVE, GLOVE, BUILD.ankle_up, long=1.2, sole=STRAW).spec
X.shoe = _tabi


#: How big the guards of his shoulders are.
SODE = 0.84


def _sode_part(near: bool):
    """The guard of a shoulder: four rows of plates, wider at the bottom, a
    brass edge at the top."""

    def at(points):
        return [K.at(x * SODE, y * SODE) for x, y in points]

    def shape(d) -> None:
        K.poly(d, at(_curve((-9.0, -4.6), ((-6.0, -8.6), (6.0, -8.6), (9.0, -4.6)), ((10.4, 1.0), (12.0, 7.0), (12.6, 13.0)), ((6.0, 16.4), (-6.0, 16.4), (-12.6, 13.0)),
                            ((-12.0, 7.0), (-10.4, 1.0), (-9.0, -4.6)))), WHITE)

    def detail(d) -> None:
        for y in (2.6, 7.4):
            _lame(d, -14.0 * SODE, 14.0 * SODE, y * SODE, 1.8 * SODE)
        K.poly(d, at(_curve((-16.0, 10.4), ((-6.0, 13.6), (6.0, 13.6), (16.0, 10.4))) + [(16.0, 20.0), (-16.0, 20.0)]), RED, OUTLINE, 1.2)
        K.poly(d, at([(-14.0, -12.0), (14.0, -12.0)] + list(_curve((14.0, -3.4), ((6.0, -1.6), (-6.0, -1.6), (-14.0, -3.4))))), BRASS, OUTLINE, 1.2)

    return K.solid(("oni_leader_sode",), shape, PLATE, detail, outline=1.2)


def _sode(near: bool):
    def stamps(ctx) -> List[Stamp]:
        sh, el = (ctx.shoulder, ctx.elbow) if near else (ctx.far_shoulder, ctx.far_elbow)
        # It hangs from the shoulder and it goes half of the way with the arm.
        hang = (math.degrees(math.atan2(el[1] - sh[1], el[0] - sh[0])) - 90.0 - ctx.rot + 180.0) % 360.0 - 180.0
        # Under a raised arm it stops against his neck: it never covers his mask.
        turn = max(-22.0, min(64.0, hang * 0.5)) + ctx.rot
        return [(_sode_part(near), (sh[0], sh[1] - 1.0), "near_sode" if near else "far_sode", turn)]

    return stamps


X.layers["under_torso"].append(_sode(False))
X.layers["front"].append(_sode(True))
X.layers["front"].append(_horn_front)

# ---- The great sword -------------------------------------------------------------


def _sword(long: float = BLADE):
    """The sword along +x from his near hand: a long grip in red cord with a
    brass end, a square guard of brass, and a long blade with a little curve,
    its back up. ``long``: the blade as long as a view of the round makes it."""
    g = GUARD_AT
    BLADE = long

    def blade(up: float, down: float):
        top = [(g + t * BLADE, -up - 3.0 * t * t) for t in (0.0, 0.25, 0.5, 0.75, 0.94)]
        bottom = [(g + t * BLADE, down - 3.0 * t * t) for t in (0.88, 0.7, 0.5, 0.25, 0.0)]
        return [K.at(x, y) for x, y in top] + [K.at(g + BLADE, -3.2)] + [K.at(x, y) for x, y in bottom]

    def shape(d) -> None:
        K.rrect(d, K.home[0] - BUTT, K.home[1] - 1.8, K.home[0] + g, K.home[1] + 1.8, 1.0, WHITE)
        K.rrect(d, K.home[0] + g - 1.4, K.home[1] - 5.6, K.home[0] + g + 1.4, K.home[1] + 5.6, 0.8, WHITE)
        K.poly(d, blade(2.4, 2.8), WHITE)

    def detail(d) -> None:
        K.rrect(d, K.home[0] - BUTT, K.home[1] - 2.8, K.home[0] + g, K.home[1] + 2.8, 0.0, RED_DARK)
        for k in range(6):
            x = -BUTT + 1.2 + k * 2.3
            K.line(d, [K.at(x, -2.2), K.at(x + 1.7, 2.2)], RED, 1.2)
        K.rrect(d, K.home[0] - BUTT - 0.8, K.home[1] - 2.8, K.home[0] - BUTT + 1.6, K.home[1] + 2.8, 0.0, BRASS_DARK)
        K.rrect(d, K.home[0] + g - 1.4, K.home[1] - 5.6, K.home[0] + g + 1.4, K.home[1] + 5.6, 0.0, BRASS)
        K.poly(d, blade(2.4, 2.8), STEEL)
        K.line(d, [K.at(g + t * BLADE, 1.2 - 3.0 * t * t) for t in (0.04, 0.3, 0.55, 0.82)], STEEL_DARK, 1.4)
        K.line(d, [K.at(g + t * BLADE, -0.9 - 3.0 * t * t) for t in (0.04, 0.3, 0.55, 0.8)], STEEL_LIGHT, 1.0)

    return K.solid(("oni_leader_sword",) + (() if long == globals()["BLADE"] else (round(long, 1),)), shape, STEEL, detail, outline=1.1, rim=0.0, shade=0.0,
                   shade_colour=STEEL_DARK)


def _held(ctx) -> List[Stamp]:
    """The sword in his near hand, at the turn the pose says (``blade``: 0 is
    forward, -90 is up, 90 is down). When he is down it lies by him.

    It is in front of his arm, and his hand is round it: the sword is painted
    over all of him, and then his near hand again, over the sword."""
    hand, elbow = ctx.hand, ctx.elbow
    if float(ctx.pose["slung"]) >= 0.5:
        return []
    if float(ctx.pose["held"]) < 0.5:
        lie = (X.cx + 62.0, ctx.ground - 3.2)
        t = min(1.0, max(0.0, (ctx.u - 0.12) / 0.3)) if ctx.anim == "death" else 1.0
        up = 20.0 * math.sin(math.pi * t)
        at = (lerp_(hand[0], lie[0], t), lerp_(hand[1], lie[1], t) - up)
        return [(_sword(), at, "sword", lerp_(float(ctx.pose["blade"]) - 360.0, 5.0, t) if t < 1.0 else 5.0)]
    return [(_sword(), hand, "sword", float(ctx.pose["blade"])),
            (X.hand(str(ctx.pose["nh"]), True), hand, "near_hand_on_sword", math.degrees(math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])))]


X.layers["front"].append(_held)


def _sheathed(empty: bool = False):
    """The sword in its scabbard, on the same points as ``_sword``: red
    lacquer, a brass mouth and a brass tip, and the cord that ties it to him.
    ``empty``: the scabbard, while the sword is in his hand."""
    g, end = GUARD_AT, GUARD_AT + BLADE + 2.0

    def case() -> List[Point]:
        return _curve((g + 1.0, -4.0), ((g + 20.0, -4.2), (g + 42.0, -5.2), (end, -7.4)), ((end + 3.0, -4.4), (end + 2.6, -1.0), (end - 0.6, 0.6)), ((g + 42.0, 2.8), (g + 20.0, 4.0), (g + 1.0, 4.0)))

    def shape(d) -> None:
        if not empty:
            K.rrect(d, K.home[0] - BUTT, K.home[1] - 2.4, K.home[0] + g, K.home[1] + 2.4, 1.0, WHITE)
            K.rrect(d, K.home[0] + g - 1.4, K.home[1] - 5.8, K.home[0] + g + 1.4, K.home[1] + 5.8, 0.8, WHITE)
        K.poly(d, [K.at(x, y) for x, y in case()], WHITE)

    def detail(d) -> None:
        K.poly(d, [K.at(x, y) for x, y in case()], RED_DARK)
        for x0, x1 in ((g - 1.0, g + 5.0), (end - 7.0, end + 6.0)):
            K.poly(d, [K.at(x0, -10.0), K.at(x1, -10.0), K.at(x1, 8.0), K.at(x0, 8.0)], BRASS, OUTLINE, 1.1)
        for x in (g + 15.0, g + 19.0):
            K.line(d, [K.at(x, -6.0), K.at(x, 6.0)], LACE, 2.0)
        if empty:
            return
        K.rrect(d, K.home[0] - BUTT, K.home[1] - 3.4, K.home[0] + g, K.home[1] + 3.4, 0.0, RED)
        for k in range(4):
            x = -BUTT + 2.4 + k * 3.0
            K.line(d, [K.at(x, -2.8), K.at(x + 2.0, 2.8)], OUTLINE, 1.2)
        K.rrect(d, K.home[0] - BUTT - 1.0, K.home[1] - 3.4, K.home[0] - BUTT + 1.8, K.home[1] + 3.4, 0.0, BRASS)
        K.rrect(d, K.home[0] + g - 1.4, K.home[1] - 5.8, K.home[0] + g + 1.4, K.home[1] + 5.8, 0.0, BRASS)

    return K.solid(("oni_leader_sheathed", empty), shape, RED_DARK, detail, outline=1.2)


#: Where he wears it (Jon, 2026-12-27): through his sash at his left hip, the
#: grip forward and the scabbard out behind him. That hip is his far one.
SLUNG_AT = (24.0, -13.4)
SLUNG_TURN = 157.0


#: Whether the scabbard is on him while the sword is in his hand (the office).
X.wears_scabbard = False


def _slung(ctx) -> List[Stamp]:
    """The sword in its scabbard at his hip (``slung``): where it goes when he
    needs his two hands. It is between his body and his far arm."""
    sheathed = float(ctx.pose["slung"]) >= 0.5
    if not sheathed and not X.wears_scabbard:
        return []
    return [(_sheathed(empty=not sheathed), ctx.trunk(*SLUNG_AT), "slung_sword" if sheathed else "scabbard", SLUNG_TURN + float(ctx.lean) + float(ctx.rot))]


X.layers["under_torso"].append(_slung)


def two(na, blade: float):
    """Where his far hand is (``fa``) when it is on the end of the grip: the
    near hand is at ``na`` and the sword is at the turn ``blade``."""
    a = math.radians(blade)
    dx = (BUILD.far_shoulder[0] - BUILD.near_shoulder[0]) / U
    dy = (BUILD.far_shoulder[1] - BUILD.near_shoulder[1]) / U
    back = (BUTT - 3.0) / U
    return (na[0] - dx - back * math.cos(a), na[1] - dy - back * math.sin(a))


# ---- How he holds himself ----------------------------------------------------

#: He waits: the point of the sword on the ground in front of him, his two
#: hands on the end of its grip, in front of his belly.
HANDS = (15.0, 11.4)
PLANTED = 86.0
X.set_rest(lean=0.0, hip=(0.0, 0.0), na=HANDS, nh="fist", fa=two(HANDS, PLANTED), fh="fist", nf=(-10.0, 0.0, 0.0), ff=(10.0, 0.0, 0.0), brows=-1.0,
           blade=PLANTED, held=1.0, slung=0.0)


def hold(na, blade: float, **kw):
    """A pose with two hands on the sword."""
    return P(na=na, fa=two(na, blade), blade=blade, **kw)


#: How far in front of him his hands are when the sword goes up past his mask.
PAST_MASK = 25.0
_between = X.keys


def _clear_of_mask(at: float, keys):
    """The pose at ``at``. Between two keys the sword can cross his mask, its
    point up and his hands at his chest: his hands go out in front there."""
    pose = _between(at, keys)
    if any(abs(at - key[0]) < 1e-6 for key in keys) or float(pose["held"]) < 0.5 or float(pose["slung"]) >= 0.5:
        return pose
    x, y = pose["na"]
    turn = (float(pose["blade"]) + 180.0) % 360.0 - 180.0
    if not (-125.0 < turn < 8.0 and -22.0 < y < 14.0 and x < PAST_MASK):
        return pose
    out = PAST_MASK - x
    fa = pose["fa"]
    return dict(pose, na=(PAST_MASK, y), nab=1.0, fab=1.0, fa=(fa[0] + out, fa[1]) if pose["fh"] == "fist" else fa)


X.keys = _clear_of_mask


@X.row
def idle(i: int, n: int):
    # He does not move. His chest does.
    _, s, c = loop(i, n)
    return hold(HANDS, PLANTED, hip=(0.0, 0.5 + 0.5 * s), head=(0.0, 0.4 * s, 1.4 * c), shrug=(0.0, -0.5 * c), hem=(1.0 + c, 1.0 - c), eyes="closed" if i == n - 2 else "open")


#: The sword low at his near side, its point behind him.
AT_SIDE = 156.0


@X.row
def walk(i: int, n: int):
    # He does not hurry: long slow steps, the sword low at his side.
    ph, s, c = loop(i, n)
    nf, ff = R.stride(ph, 8.0, 3.6)
    return P(hip=(0.5, 1.0 * abs(math.cos(ph))), lean=2.0, head=(0.0, 0.0, 0.8 * s), na=(-1.0 - 1.5 * c, 24.0), nh="fist", fa=(3.0 + 5.0 * c, 24.0), fh="fist",
             nf=nf, ff=ff, blade=AT_SIDE + 2.0 * c, hem=(1.0 + 1.5 * abs(c), 0.5 + 1.5 * abs(c)))


#: He runs with the sword out behind him.
BEHIND = 170.0


@X.row
def run(i: int, n: int):
    ph, s, c = loop(i, n)
    nf, ff = R.stride(ph, 12.0, 8.0, 0.0)
    return P(hip=(2.0, 2.6 + 1.6 * math.cos(2.0 * ph)), lean=15.0, head=(0.6, 0.0, -9.0), na=(-13.0 - 1.5 * c, 13.0 + 1.0 * s), fa=(-8.0 + 3.0 * c, 14.0),
             nh="fist", fh="fist", nf=nf, ff=ff, blade=BEHIND + 3.0 * s, hem=(6.0, 1.0))


@X.row
def dash(i: int, n: int):
    _, s, _c = loop(i, n)
    return P(hip=(4.0, 5.0 + 0.6 * s), lean=24.0, head=(1.0, 0.0, -16.0), na=(-15.0, 10.0), fa=(-10.0, 12.0), nh="fist", fh="fist",
             nf=(-20.0 - s, -2.0 - s, 30.0), ff=(15.0, 0.0, 0.0), blade=BEHIND + 6.0, hem=(8.0, 0.0))


@X.row
def jump(i: int, n: int):
    wind = P(hip=(-1.0, 10.0), lean=12.0, na=(-10.0, 15.0), fa=(-6.0, 16.0), nf=(-7.0, 0.0, 0.0), ff=(8.0, 0.0, 0.0), blade=150.0)
    rise = P(hip=(0.0, -2.0), lean=5.0, head=(0.0, 0.0, -7.0), na=(-12.0, 13.0), fa=(10.0, 5.0), nf=(-6.0, -1.0, 34.0), ff=(6.0, -10.0, 12.0), blade=142.0,
             hem=(2.0, 2.0))
    apex = P(hip=(0.0, -2.0), lean=2.0, head=(0.0, 0.0, -3.0), na=(-9.0, 4.0), fa=(13.0, 3.0), nf=(-5.0, -9.0, 22.0), ff=(8.0, -13.0, 4.0), blade=212.0,
             hem=(4.0, 4.0))
    return X.keys(shot(i, n), [(0.0, wind), (0.3, rise), (0.6, rise), (1.0, apex)])


@X.row
def fall(i: int, n: int):
    # He comes down with the sword up behind him, for the cut when he lands.
    _, s, c = loop(i, n)
    return P(hip=(0.0, -3.0), lean=-4.0, head=(0.0, 0.0, 6.0), na=(-15.0 + 1.0 * s, 4.0 - 1.0 * c), fa=(15.0 - 1.5 * s, 6.0 + 1.5 * c),
             nf=(-8.0, -3.0 + 1.5 * s, 28.0), ff=(7.0, -9.0 - 1.5 * s, 8.0), blade=205.0 + 3.0 * s, hem=(6.0, 6.0))


#: The sword over his far shoulder, his hands behind the line of his face.
WOUND = hold((-13.0, -12.0), -142.0, hip=(-3.0, 3.0), lean=-8.0, head=(0.0, 0.0, -3.0), nab=-1.0, fab=-1.0, nf=(-10.0, 0.0, 0.0), ff=(8.0, 0.0, 0.0), eyes="wide")
#: The cut is done: his hands low in front of him, the point at the ground.
DONE = hold((20.0, 17.0), 30.0, hip=(6.0, 7.0), lean=20.0, head=(1.0, 0.6, -8.0), nf=(-13.0, 0.0, 12.0), ff=(14.0, 0.0, 0.0), hem=(6.0, 1.0))


@X.row
def slash(i: int, n: int):
    # He takes the sword off the ground, up over his far shoulder, and down
    # through you; and it stays there for a moment.
    ready = X.full(P())
    lift = hold((12.0, 6.0), 20.0, hip=(-1.0, 1.0), lean=-3.0)
    mid = hold((21.0, 2.0), -12.0, hip=(3.0, 5.0), lean=12.0, nf=(-12.0, 0.0, 8.0), ff=(12.0, 0.0, 0.0), eyes="wide", hem=(4.0, 1.0))
    return X.keys(shot(i, n), [(0.0, ready), (0.1, lift), (0.22, WOUND), (0.3, WOUND), (0.4, mid), (0.5, DONE), (0.8, DONE), (1.0, ready)])


@X.row
def hit(i: int, n: int):
    struck = dict(X.full(R.STRUCK), lean=-16.0, hip=(-4.0, 3.0), na=(12.0, 12.0), fa=(17.0, -2.0), nh="fist", fh="open", blade=70.0, held=1.0, eyes="wince")
    back = hold((14.0, 12.0), 80.0, hip=(-2.0, 2.0), lean=-4.0, eyes="wince")
    return X.keys(shot(i, n), [(0.0, P(lean=-3.0, eyes="wide")), (0.3, struck), (0.65, struck), (1.0, back)])


@X.row
def death(i: int, n: int):
    back = dict(X.full(R.STRUCK), lean=-18.0, na=(13.0, 8.0), nh="open", blade=60.0, held=1.0, eyes="wince")
    sat = dict(X.full(R.SAT), held=0.0, eyes="closed")
    down = dict(X.full(FLAT), held=0.0, eyes="closed")
    return X.keys(shot(i, n), [(0.0, back), (0.2, dict(back, lean=-26.0, held=0.0)), (0.5, sat), (0.75, down), (1.0, down)])


#: The order: his far hand out in front of him and open; the sword stays where it is.
ORDER = P(hip=(0.0, 1.0), lean=-2.0, head=(0.0, 0.0, -3.0), na=HANDS, nh="fist", fa=(22.0, 2.0), fh="open", blade=PLANTED, eyes="wide")
#: He comes back low: a knee near the ground, the sword behind him.
LOW = P(hip=(0.0, 17.0), lean=22.0, head=(1.0, 0.6, -12.0), na=(-12.0, 14.0), nh="fist", fa=(13.0, 20.0), fh="flat", nf=(-9.0, 0.0, 14.0), ff=(10.0, 0.0, 0.0),
        blade=172.0, hem=(4.0, 3.0))


@X.row
def blink_out(i: int, n: int):
    ready = X.full(P())
    return X.keys(shot(i, n), [(0.0, ready), (0.4, ORDER), (0.8, ORDER), (1.0, dict(ORDER, fa=(20.0, 6.0), eyes="closed"))])


@X.row
def blink_in(i: int, n: int):
    ready = X.full(P())
    rise = P(hip=(0.0, 6.0), lean=8.0, na=(4.0, 18.0), fa=(8.0, 18.0), blade=120.0)
    return X.keys(shot(i, n), [(0.0, LOW), (0.35, LOW), (0.7, rise), (1.0, ready)])


# ---- How he fights (the rows of his Smash moves) ---------------------------------
#
# Each move of his table (``data/movesets/ninja_shadow_oni_leader.ron``) plays
# a row of its own, slaved to the move: frame = progress x frames. So each row
# is keyed in the SECONDS of its move, and the blade is on the line of the
# move's hit volume through its live window. Before these every move fell back
# to ``slash``, whose cut comes at the middle of the row: the sword was still
# over his shoulder while the hit was live.

#: His fighting guard: the sword in two hands at his belly, the point up and
#: to the front at the eyes of whoever is there; the feet apart.
F_GUARD = hold((14.0, 8.0), -42.0, hip=(0.0, 3.0), lean=4.0, nf=(-10.0, 0.0, 0.0), ff=(12.0, 0.0, 0.0), brows=-1.0)
#: The point straight to the front at his chest, a step in.
F_THRUST = hold((27.0, 4.0), 0.0, hip=(5.0, 5.0), lean=14.0, nf=(-15.0, 0.0, 10.0), ff=(17.0, 0.0, 0.0), eyes="wide", hem=(4.0, 1.0))
#: The cut through the front, level, and gone on and down.
F_CUT = hold((24.0, 6.0), 8.0, hip=(4.0, 5.0), lean=14.0, nf=(-14.0, 0.0, 10.0), ff=(16.0, 0.0, 0.0), eyes="wide", hem=(5.0, 1.0))
F_CUT_ON = hold((22.0, 14.0), 36.0, hip=(5.0, 6.0), lean=18.0, nf=(-14.0, 0.0, 10.0), ff=(16.0, 0.0, 0.0), hem=(5.0, 1.0))
#: The arms up, the blade straight up; and gone over to the back.
F_UP = hold((3.0, -27.0), -88.0, hip=(0.0, -1.0), lean=-4.0, head=(0.0, 0.0, -10.0), nab=-1.0, fab=-1.0, arm="under", eyes="wide")
F_UP_FRONT = hold((26.0, -3.0), -58.0, hip=(1.0, 0.0), lean=4.0, head=(0.0, 0.0, -8.0), eyes="wide")
F_UP_OVER = hold((-6.0, -26.0), -134.0, hip=(-1.0, 0.0), lean=-8.0, head=(0.0, 0.0, -10.0), nab=-1.0, fab=-1.0, arm="under")
#: Low: a knee bent near the deck, the blade along it to the front.
F_LOW = hold((22.0, 24.0), 14.0, hip=(3.0, 13.0), lean=26.0, head=(1.0, 0.6, -10.0), nf=(-16.0, 0.0, 14.0), ff=(16.0, 0.0, 0.0), hem=(5.0, 2.0),
           eyes="wide")
#: Low, and round to the back: one hand on the sword, its point behind him.
F_LOW_BEHIND = P(na=(-18.0, 22.0), nab=-1.0, blade=172.0, fa=(14.0, 18.0), fh="open", hip=(-2.0, 13.0), lean=14.0, head=(0.0, 0.6, -6.0),
               nf=(-16.0, 0.0, 14.0), ff=(16.0, 0.0, 0.0), hem=(3.0, 4.0))
#: Behind him at the chest, the point back; his head turned to it.
F_BACK = P(na=(-24.0, 4.0), nab=-1.0, blade=182.0, fa=(16.0, 10.0), fh="open", lean=-8.0, head=(0.0, 0.0, 10.0), eyes="wide")
#: The point straight down, under his feet.
F_DOWN = hold((10.0, 18.0), 90.0, lean=4.0, eyes="wide")
#: His knees drawn up, as a body in the air holds them.
F_TUCK = dict(nf=(-8.0, -16.0, 24.0), ff=(9.0, -20.0, 12.0), hem=(5.0, 6.0))


def _air(pose):
    return dict(pose, **F_TUCK)


def _timed(duration: float, keys):
    """A row keyed in the seconds of its move, each frame drawn at the middle
    of the part of the move it is shown over."""
    frames = [(t / duration,) + tuple(k[1:]) for t, *rest in keys for k in [(t, *rest)]]

    def pose(i: int, n: int):
        return X.keys((i + 0.5) / max(1, n), frames)

    return pose


def _strike(duration, live, windup, hit, follow, hit_end=None, start=None):
    """From the guard to the windup, to the hit a little before the live
    window opens (the frame that shows its start shows the hit), held through
    it, the follow-through, and back to the guard."""
    a, b = live
    lead = min(a * 0.5, 0.025)
    start = start if start is not None else F_GUARD
    keys = [(0.0, start)]
    if a - lead > 0.02:
        keys.append(((a - lead) * 0.55, windup))
    keys += [(max(0.0, a - lead), hit), (b, hit_end or hit), (b + (duration - b) * 0.4, follow), (duration, start)]
    return _timed(duration, keys)


#: (row, frames, the pose function). Frames: about one for each 50 ms of the move.
FIGHT = [
    ("jab", 6, _strike(0.27, (0.03, 0.07), hold((10.0, 10.0), -20.0), F_THRUST, dict(F_THRUST, na=(22.0, 6.0), fa=two((22.0, 6.0), 4.0)))),
    ("attack_side", 6, _strike(0.30, (0.04, 0.08), WOUND, F_CUT, F_CUT_ON, hit_end=hold((25.0, 9.0), 20.0, hip=(4.0, 5.0), lean=15.0, nf=(-14.0, 0.0, 10.0),
                                                                                      ff=(16.0, 0.0, 0.0), eyes="wide", hem=(5.0, 1.0)))),
    ("attack_up", 7, _strike(0.33, (0.05, 0.09), hold((16.0, 18.0), 30.0, hip=(0.0, 8.0), lean=10.0), F_UP_FRONT, F_UP_OVER, hit_end=F_UP)),
    ("attack_down", 6, _strike(0.31, (0.05, 0.09), hold((10.0, 14.0), 120.0, hip=(0.0, 8.0), lean=16.0), F_LOW, dict(F_LOW, blade=34.0),
                               hit_end=dict(F_LOW, blade=22.0))),
    ("smash_forward", 13, _strike(0.69, (0.20, 0.25), dict(WOUND, blade=-150.0, lean=-10.0, hip=(-4.0, 4.0)),
                                  dict(F_CUT, hip=(9.0, 7.0), lean=20.0, nf=(-20.0, 0.0, 14.0), ff=(22.0, 0.0, 0.0)), F_CUT_ON,
                                  hit_end=dict(F_CUT, blade=18.0, hip=(9.0, 7.0), lean=22.0, nf=(-20.0, 0.0, 14.0), ff=(22.0, 0.0, 0.0)))),
    ("smash_up", 12, _strike(0.65, (0.18, 0.23), dict(F_LOW_BEHIND, hip=(-2.0, 14.0)), dict(F_UP, hip=(0.0, -4.0), blade=-86.0), F_UP_OVER,
                             hit_end=dict(F_UP, hip=(0.0, -4.0), blade=-100.0))),
    ("smash_down", 12, _timed(0.68, [(0.0, F_GUARD), (0.09, F_UP_OVER), (0.135, F_LOW), (0.155, dict(F_LOW, blade=20.0)), (0.19, F_LOW_BEHIND),
                                     (0.23, F_LOW_BEHIND), (0.38, dict(F_LOW_BEHIND, blade=160.0)), (0.68, F_GUARD)])),
    ("smash_charge", 4, _timed(0.32, [(0.0, dict(WOUND, blade=-150.0, lean=-10.0)), (0.1, dict(WOUND, blade=-156.0, lean=-11.0, shrug=(0.0, -0.6))),
                                      (0.2, dict(WOUND, blade=-147.0, lean=-9.0, shrug=(0.0, 0.4))), (0.32, dict(WOUND, blade=-150.0, lean=-10.0))])),
    ("air_neutral", 7, _timed(0.32, [(0.0, _air(F_GUARD)), (0.035, _air(F_CUT)), (0.06, _air(F_UP_OVER)), (0.08, _air(F_BACK)),
                                     (0.10, _air(dict(F_DOWN, blade=110.0))), (0.16, _air(F_CUT_ON)), (0.32, _air(F_GUARD))])),
    ("air_forward", 7, _strike(0.35, (0.06, 0.11), _air(WOUND), _air(F_CUT), _air(F_CUT_ON), hit_end=_air(dict(F_CUT, blade=22.0)), start=_air(F_GUARD))),
    ("air_back", 8, _strike(0.39, (0.07, 0.11), _air(dict(F_GUARD, blade=-80.0)), _air(F_BACK), _air(F_LOW_BEHIND), hit_end=_air(dict(F_BACK, blade=196.0)),
                            start=_air(F_GUARD))),
    ("air_up", 6, _strike(0.31, (0.04, 0.09), _air(hold((18.0, 4.0), -10.0)), _air(F_UP_FRONT), _air(F_UP_OVER), hit_end=_air(F_UP), start=_air(F_GUARD))),
    ("air_down", 9, _strike(0.43, (0.08, 0.13), _air(F_UP), _air(F_DOWN), _air(dict(F_DOWN, blade=86.0)), start=_air(F_GUARD))),
    ("dash_attack", 8, _strike(0.44, (0.05, 0.14), dict(F_THRUST, lean=24.0, na=(18.0, 8.0), fa=two((18.0, 8.0), 0.0)),
                               dict(F_THRUST, hip=(8.0, 6.0), lean=26.0, nf=(-22.0, -4.0, 30.0), ff=(20.0, 0.0, 0.0)), F_CUT_ON)),
    # The neutral special: he answers a blow with one cut of his own.
    ("shadow_answer", 10, _strike(0.62, (0.06, 0.10), F_GUARD, dict(F_CUT, hip=(6.0, 5.0)), F_CUT_ON)),
    # The forward special: the draw, a cut far out to the front.
    ("iaijutsu", 9, _strike(0.58, (0.05, 0.10), dict(F_LOW_BEHIND, hip=(0.0, 8.0)),
                            dict(F_CUT, hip=(10.0, 7.0), lean=22.0, nf=(-24.0, 0.0, 16.0), ff=(22.0, 0.0, 0.0)), F_CUT_ON)),
    # The up special: up in a fold of smoke, the blade up over him.
    ("smoke_fold", 9, _strike(0.52, (0.05, 0.10), dict(F_GUARD, hip=(0.0, 8.0)), _air(F_UP), _air(F_UP_OVER), hit_end=_air(dict(F_UP, blade=-104.0)))),
    # The air down special: the point down as he drops on the seal.
    ("falling_seal", 7, _strike(0.38, (0.05, 0.10), _air(F_UP), _air(F_DOWN), _air(dict(F_DOWN, blade=86.0)), start=_air(F_GUARD))),
    # The down special: he sets a seal: the point to the deck at his feet.
    ("special_down", 12, _strike(0.70, (0.06, 0.16), F_UP, dict(hold((14.0, 26.0), 84.0), hip=(2.0, 12.0), lean=22.0, nf=(-14.0, 0.0, 12.0),
                                                                ff=(14.0, 0.0, 0.0)), dict(hold((14.0, 24.0), 86.0), hip=(2.0, 10.0), lean=18.0))),
    # The grab: his far hand out to the front, the sword back in the near.
    ("grab", 6, _strike(0.35, (0.05, 0.09), dict(F_GUARD, fa=(8.0, 6.0), fh="open"),
                        P(na=(-12.0, 18.0), blade=150.0, fa=(28.0, 4.0), fh="open", hip=(4.0, 4.0), lean=12.0, nf=(-14.0, 0.0, 10.0), ff=(16.0, 0.0, 0.0)),
                        P(na=(-10.0, 18.0), blade=150.0, fa=(22.0, 8.0), fh="fist", lean=6.0))),
    ("grab_dash", 12, _strike(
        0.583, (0.083, 0.123),
        P(na=(-17.0, 13.0), blade=164.0, fa=(10.0, 3.0), fh="open",
          hip=(-3.0, 5.0), lean=14.0, nf=(-11.0, 0.0, 8.0), ff=(8.0, -5.0, -14.0)),
        P(na=(-18.0, 17.0), blade=160.0, fa=(32.0, 2.0), fh="open",
          hip=(8.0, 8.0), lean=24.0, nf=(-19.0, 0.0, 24.0), ff=(23.0, 0.0, -4.0)),
        P(na=(-12.0, 15.0), blade=125.0, fa=(20.0, 10.0), fh="fist",
          hip=(5.0, 9.0), lean=16.0, nf=(-10.0, -3.0, 14.0), ff=(18.0, 0.0, 0.0)),
        hit_end=P(na=(-16.0, 18.0), blade=166.0, fa=(32.0, 5.0), fh="open",
                  hip=(9.0, 10.0), lean=26.0, nf=(-17.0, 0.0, 30.0), ff=(23.0, 0.0, 0.0)))),
    ("pummel", 3, _timed(0.15, [(0.0, P(na=(-10.0, 18.0), blade=150.0, fa=(22.0, 8.0), fh="fist")),
                                (0.07, P(na=(20.0, 6.0), blade=200.0, fa=(22.0, 8.0), fh="fist", lean=8.0)),
                                (0.15, P(na=(-10.0, 18.0), blade=150.0, fa=(22.0, 8.0), fh="fist"))])),
]
_HOLDING = P(na=(-10.0, 18.0), blade=150.0, fa=(22.0, 8.0), fh="fist", lean=4.0)
FIGHT += [
    ("throw_forward", 5, _timed(0.25, [(0.0, _HOLDING), (0.06, dict(_HOLDING, fa=(6.0, 10.0), lean=-4.0)),
                                       (0.12, dict(F_CUT, hip=(5.0, 5.0))), (0.25, F_GUARD)])),
    ("throw_back", 5, _timed(0.27, [(0.0, _HOLDING), (0.07, dict(_HOLDING, lean=10.0)), (0.14, dict(F_BACK, fa=(-20.0, 0.0), fh="open")), (0.27, F_GUARD)])),
    ("throw_up", 5, _timed(0.26, [(0.0, _HOLDING), (0.06, dict(_HOLDING, hip=(0.0, 10.0), lean=12.0)),
                                  (0.13, dict(F_UP, fa=two((3.0, -27.0), -88.0))), (0.26, F_GUARD)])),
    ("throw_down", 5, _timed(0.28, [(0.0, _HOLDING), (0.07, dict(_HOLDING, fa=(16.0, -16.0), fh="open")),
                                    (0.14, dict(F_DOWN, hip=(2.0, 10.0), lean=20.0)), (0.28, F_GUARD)])),
]
for _name, _frames, _fn in FIGHT:
    X.poses[_name] = _fn


# He has a drawing of his own for each of the reactions that the rig gives.
X.reactions = frozenset()
X.rows = [("idle", 8, 120), ("walk", 8, 95), ("run", 8, 75), ("jump", 6, 95), ("fall", 6, 95), ("slash", 8, 68), ("hit", 5, 90), ("death", 8, 110),
          ("blink_out", 6, 62), ("blink_in", 6, 62), ("dash", 6, 58)]

CLEAVER_CONTACT = (6, 7)
DRAW_CONTACT = (5, 6)
ROOM_STRIKES = (("cleaver", 19, 60, CLEAVER_CONTACT), ("draw_cut", 19, 50, DRAW_CONTACT))


@X.row
def cleaver(i: int, n: int):
    ready = X.full(P())
    overhead = hold((2.0, -26.0), -84.0, hip=(-3.0, 6.0), lean=-5.0, nab=-1.0, fab=-1.0, arm="under",
                    nf=(-13.0, 0.0, 0.0), ff=(12.0, 0.0, 0.0), eyes="wide")
    cut = hold((21.0, 16.0), 10.0, hip=(3.0, 8.0), lean=17.0,
               nf=(-14.0, 0.0, 12.0), ff=(17.0, 0.0, 0.0), hem=(6.0, 1.0))
    bury = hold((20.0, 20.0), 32.0, hip=(5.0, 9.0), lean=20.0,
                nf=(-14.0, 0.0, 12.0), ff=(17.0, 0.0, 0.0), hem=(6.0, 1.0))
    return X.keys(i, [(0, ready), (2, WOUND), (4, WOUND), (5, overhead),
                      (6, cut), (7, bury), (13, bury), (n-1, ready)])


@X.row
def draw_cut(i: int, n: int):
    ready = X.full(P())
    chamber = hold((4.0, 27.0), 149.0, hip=(-1.0, 8.0), lean=14.0,
                   nf=(-12.0, 0.0, 8.0), ff=(12.0, 0.0, 0.0), hem=(5.0, 1.0))
    turn = hold((11.0, 26.0), 32.0, hip=(2.0, 10.0), lean=18.0,
                nf=(-13.0, 0.0, 8.0), ff=(14.0, 0.0, 0.0), hem=(6.0, 1.0))
    cut = hold((22.0, 24.0), 16.0, hip=(6.0, 10.0), lean=21.0,
               nf=(-16.0, 0.0, 12.0), ff=(18.0, 0.0, 0.0), hem=(7.0, 1.0))
    rise = hold((24.0, 16.0), 1.0, hip=(6.0, 8.0), lean=18.0,
                nf=(-16.0, 0.0, 10.0), ff=(18.0, 0.0, 0.0), hem=(7.0, 2.0))
    return X.keys(i, [(0, run(0, 8)), (2, chamber), (3, chamber), (4, turn),
                      (5, cut), (6, rise), (8, F_UP_FRONT), (11, F_UP_FRONT), (n-1, ready)])


X.rows += [(row, frames, frame_ms) for row, frames, frame_ms, _ in ROOM_STRIKES]

# ---- The windmill star -------------------------------------------------------
#
# A star as wide as his arm, from behind his back. He spins it over his head,
# throws it flat, stands with his hand out while it flies, and takes it out of
# the air when it comes home. The game flies it (`windmill_shuriken`): it is in
# his hand up to the release and again from the catch.

WINDMILL_FRAMES, WINDMILL_FRAME_MS = 40, 60
#: The frame the star leaves his hand on, and the frame it is in it again.
WINDMILL_RELEASE, WINDMILL_CATCH = 11, 34
#: The star's radius in his hand, in the units of this figure.
WINDMILL_RADIUS = 32.0
#: The quick throw of a match, and the frame the star leaves his hand on.
QUICK_FRAMES, QUICK_FRAME_MS, QUICK_RELEASE = 18, 36, 7


@X.row
def windmill_throw(i: int, n: int):
    away = dict(na=(-14.0, 14.0), nab=1.0, nh="fist", blade=164.0)
    ready = X.full(P())
    behind = P(hip=(-1.0, 3.0), lean=4.0, fa=(-16.0, 2.0), fab=-1.0, fh="fist", nf=(-11.0, 0.0, 0.0), ff=(9.0, 0.0, 0.0), **away)
    over = P(hip=(-3.0, 4.0), lean=-7.0, head=(0.0, 0.0, 4.0), fa=(4.0, -30.0), fab=-1.0, fh="fist", nf=(-13.0, 0.0, 0.0), ff=(11.0, 0.0, 0.0), eyes="wide", **away)
    coil = dict(over, hip=(-6.0, 7.0), lean=-14.0, fa=(-3.0, -29.0), nf=(-15.0, 0.0, 0.0), ff=(13.0, 0.0, 0.0))
    loose = P(hip=(9.0, 15.0), lean=22.0, head=(1.0, 0.0, -12.0), fa=(26.0, 13.0), fh="flat", nf=(-19.0, 0.0, 14.0), ff=(19.0, 0.0, 0.0), eyes="wide",
              hem=(6.0, 1.0), **away)
    # His hand stays out for it: the star comes back to where it left.
    wait = P(hip=(8.0, 13.0), lean=17.0, head=(0.8, 0.0, -9.0), fa=(27.0, 13.5), fh="open", nf=(-17.0, 0.0, 8.0), ff=(17.0, 0.0, 0.0), hem=(2.0, 2.0), **away)
    settle = dict(wait, hip=(7.4, 13.8), lean=16.0)
    taken = P(hip=(-5.0, 9.0), lean=-9.0, head=(0.0, 0.0, 4.0), fa=(15.0, 7.0), fh="fist", nf=(-17.0, 0.0, 0.0), ff=(15.0, 2.0, 0.0), eyes="wide",
              hem=(1.0, 4.0), **away)
    if n == QUICK_FRAMES:
        a = QUICK_RELEASE
        return X.keys(i, [(0, ready), (1, behind), (3, over), (a - 1, coil), (a, loose), (a + 4, loose), (a + 7, wait), (n - 1, ready)])
    a, b = WINDMILL_RELEASE, WINDMILL_CATCH
    return X.keys(i, [(0, ready), (2, behind), (3, behind), (5, over), (8, over), (a - 1, coil), (a, loose), (a + 3, loose), (a + 7, wait), (a + 13, settle),
                      (b - 3, wait), (b, wait), (b + 1, taken), (b + 2, taken), (b + 4, behind), (n - 1, ready)])


@X.row
def windmill_quick(i: int, n: int):
    """The same throw in one motion, for a match: he does not stand and wait for the star."""
    return windmill_throw(i, n)


def _windmill_in_hand(ctx) -> List[Stamp]:
    """The star behind him, and his hand closed on its ring."""
    if ctx.anim == "windmill_quick" and 1 <= ctx.i < QUICK_RELEASE:
        turn, wide = round((0.35 + 0.9 * ctx.i) % (math.tau / 4), 2), 0.5 if ctx.i == 1 else 1.0
        return [(K.piece(("oni_leader_windmill", turn, wide, ctx.i > 2), lambda d: windmill_shuriken.paint(
            d, (K.home[0] * K.scale, K.home[1] * K.scale), turn, WINDMILL_RADIUS / windmill_shuriken.TIP * K.scale, streak=ctx.i > 2, wide=wide)), ctx.far_hand, "windmill", 0.0)]
    if ctx.anim != "windmill_throw":
        return []
    out_at, home_at = 3, WINDMILL_CATCH + 4
    if not (out_at <= ctx.i < WINDMILL_RELEASE or WINDMILL_CATCH <= ctx.i <= home_at):
        return []
    # It comes from behind his back, and goes there again, edge first.
    wide = 0.3 if ctx.i in (out_at, home_at) else 0.75 if ctx.i in (out_at + 1, home_at - 1) else 1.0
    turn = 0.35 + (0.62 * (ctx.i - out_at) if ctx.i < WINDMILL_RELEASE else 0.5 * max(0, 2 - (ctx.i - WINDMILL_CATCH)))
    spun = 5 <= ctx.i < WINDMILL_RELEASE
    turn = round(turn % (math.tau / 4), 2)
    scale = WINDMILL_RADIUS / windmill_shuriken.TIP

    def paint(d) -> None:
        windmill_shuriken.paint(d, (K.home[0] * K.scale, K.home[1] * K.scale), turn, scale * K.scale, streak=spun, wide=wide)

    return [(K.piece(("oni_leader_windmill", turn, wide, spun), paint), ctx.far_hand, "windmill", 0.0)]


X.layers["back"].append(_windmill_in_hand)
X.rows.append(("windmill_throw", WINDMILL_FRAMES, WINDMILL_FRAME_MS))
X.rows.append(("windmill_quick", QUICK_FRAMES, QUICK_FRAME_MS))


def _blade_hitbox(row, count, active):
    """Map the blade from the sword grip to each contact frame."""
    frames = [{"poly": []} for _ in range(count)]
    sx, sy = (out / source for out, source in zip(K.out, K.frame))
    blade = [(GUARD_AT+2.0, -3.0), (GUARD_AT+.9*BLADE, -5.3),
             (GUARD_AT+BLADE+1.0, -3.2), (GUARD_AT+.87*BLADE, .9), (GUARD_AT+2.0, 3.2)]
    for i in active:
        ctx = X.frame_context(row, i, count)
        angle = float(ctx.pose["blade"])
        hand_x, hand_y = ctx.hand
        frames[i]["poly"] = [((hand_x + x)*sx, (hand_y + y)*sy)
                             for x, y in (R.turned(point, angle) for point in blade)]
    xs, ys = zip(*(point for frame in frames for point in frame["poly"]))
    return {"frames": frames, "poly": [(min(xs), min(ys)), (max(xs), min(ys)),
                                      (max(xs), max(ys)), (min(xs), max(ys))]}


X.attack_hitboxes = {row: _blade_hitbox(row, count, active)
                     for row, count, _, active in ROOM_STRIKES}

# ---- What the sword does ----------------------------------------------------------


def _trail(ctx):
    """The line of the cut: where the blade went from the last frame to this
    one, thin and clear where it started, wide and bright at the blade. It
    is light and not a thing: it has no outline. Nothing is in front of the
    blade, and a blade that does not move leaves nothing."""
    before = X.frame_context(ctx.anim, ctx.i - 1, ctx.n)
    a0, a1 = float(before.pose["blade"]), float(ctx.pose["blade"])
    delta = a1 - a0
    trail_angle = 12.0 if ctx.anim == "draw_cut" else 20.0
    if abs(delta) < trail_angle:
        return None
    a0 = a1 - math.copysign(min(abs(delta), 80.0), delta)
    dx = (before.hand[0] - ctx.hand[0]) * 0.6
    dy = (before.hand[1] - ctx.hand[1]) * 0.6
    reach = GUARD_AT + BLADE
    steps = 10
    outer, inner = [], []
    for k in range(steps + 1):
        t = k / steps
        a = math.radians(lerp_(a0, a1, t))
        ox, oy = dx * (1.0 - t), dy * (1.0 - t)
        outer.append((round(ox + reach * math.cos(a), 1), round(oy + reach * math.sin(a), 1)))
        r = reach * lerp_(0.98, 0.66, t * t)
        inner.append((round(ox + r * math.cos(a), 1), round(oy + r * math.sin(a), 1)))
    pts = (tuple(outer), tuple(inner))

    def paint(d) -> None:
        for k in range(steps):
            t = (k + 1) / steps
            K.poly(d, [K.at(*outer[k]), K.at(*outer[k + 1]), K.at(*inner[k + 1]), K.at(*inner[k])], CUT[:3] + (int(210 * t * t),))
        for k in range(steps):
            t = (k + 1) / steps
            K.line(d, [K.at(*outer[k]), K.at(*outer[k + 1])], STEEL_LIGHT[:3] + (int(255 * t),), 0.8)

    return K.aligned(("oni_leader_cut", pts), paint)


def _effects(ctx) -> List[Stamp]:
    out: List[Stamp] = []
    if ((ctx.anim == "slash" and ctx.i > 0 and 0.35 <= ctx.u <= 0.62)
            or (ctx.anim == "cleaver" and ctx.i in CLEAVER_CONTACT)
            or (ctx.anim == "draw_cut" and ctx.i in DRAW_CONTACT)):
        trail = _trail(ctx)
        if trail is not None:
            out.append((trail, pin(ctx.hand), "cut", 0.0))
    return out


X.effects = _effects

# ---- From the front ------------------------------------------------------------
#
# The row he turns through (Jon, 2026-10-13: "We need front facing views for
# the ninjas too"). He faces you as he waits: the sword planted in front of
# him, his two hands on the end of its grip, a horn at each side of his helmet.

X.front_span = (11.0, 5.4)


FRONT_TRUNK = _curve((-5.0, TOP), ((-9.0, TOP), (-14.0, TOP + 2.0), (-14.0, -31.0)), ((-14.0, -24.0), (-11.6, -16.0), (-11.4, -9.0)), ((-12.0, 2.0), (-15.4, 12.0), (-16.4, SKIRT - 0.4)),
                     ((-14.0, SKIRT + 2.6), (-8.0, SKIRT + 2.6), (-5.6, SKIRT - 0.4)), ((-3.0, SKIRT + 2.6), (3.0, SKIRT + 2.6), (5.6, SKIRT - 0.4)),
                     ((8.0, SKIRT + 2.6), (14.0, SKIRT + 2.6), (16.4, SKIRT - 0.4)), ((15.4, 12.0), (12.0, 2.0), (11.4, -9.0)), ((11.6, -16.0), (14.0, -24.0), (14.0, -31.0)),
                     ((14.0, TOP + 2.0), (9.0, TOP), (5.0, TOP)))


def _front_torso():
    return K.solid(("oni_leader_front_trunk",), lambda d: K.poly(d, [K.at(x, y) for x, y in FRONT_TRUNK], WHITE), PLATE,
                   lambda d: _front(d, 0.0, 0.0, middle=0.0), outline=1.3)


_front_torso.__dict__.update(R.make_front_torso(K, ("oni_leader",), PLATE, PLATE, [(TOP - 0.4, 4.6), (TOP + 4.0, 11.6), (-30.0, 12.8), (-16.0, 10.8), (-9.0, 11.0),
                                                                                    (0.0, 12.6), (SKIRT, 15.6)], shoulder=(10.4, -35.0, 5.6, 5.4)).__dict__)
X.front_torso = _front_torso

#: Where each horn is on the helmet, from the middle of his head.
FRONT_HORN = (7.6, -8.4)


FRONT_MASK = _curve((-8.0, -5.0), ((-8.6, 2.0), (-8.2, 7.0), (-6.0, 10.4)), ((-3.6, 14.4), (3.6, 14.4), (6.0, 10.4)), ((8.2, 7.0), (8.6, 2.0), (8.0, -5.0)))
FRONT_BOWL = _curve((-12.6, -4.0), ((-12.8, -12.0), (-7.0, -17.0), (0.0, -17.0)), ((7.0, -17.0), (12.8, -12.0), (12.6, -4.0)))


def _front_guard(sx: float) -> List[Point]:
    return _curve((8.0 * sx, -6.0), ((13.0 * sx, -4.0), (17.0 * sx, 1.0), (18.4 * sx, 8.4)), ((15.0 * sx, 12.0), (10.0 * sx, 12.6), (6.0 * sx, 10.4)))


def _front_helmet_shape(d) -> None:
    for sx in (-1.0, 1.0):
        K.poly(d, [K.at(x, y) for x, y in _front_guard(sx)], WHITE)
        _horn_shape(d, (FRONT_HORN[0] * sx, FRONT_HORN[1]), sx, 1.0)
    for part in (FRONT_MASK, FRONT_BOWL):
        K.poly(d, [K.at(x, y) for x, y in part], WHITE)
    K.poly(d, [K.at(-14.0, -7.4), K.at(14.0, -7.4), K.at(14.4, -2.6), K.at(-14.4, -2.6)], WHITE)


def _front_helmet(d) -> None:
    for sx in (-1.0, 1.0):
        root = (FRONT_HORN[0] * sx, FRONT_HORN[1])
        K.poly(d, [K.at(root[0] - sx * x, root[1] + y) for x, y in HORN_OUTSIDE + HORN_INSIDE], HORN, OUTLINE, 1.2)
        _horn_detail(d, root, sx, 1.0)
        K.poly(d, [K.at(x, y) for x, y in _front_guard(sx)], HELM, OUTLINE, 1.4)
        for x0, x1, y in ((8.0, 15.6, 1.4), (7.6, 17.4, 6.0)):
            K.line(d, [K.at(x0 * sx, y + 1.0), K.at(x1 * sx, y)], LACE, 1.5)
    K.poly(d, [K.at(x, y) for x, y in FRONT_MASK], BONE, OUTLINE, 1.6)


def _front_mask(d) -> None:
    for sx in (-1.0, 1.0):
        K.poly(d, [K.at(x * sx, y) for x, y in _curve((6.8, -4.6), ((4.6, -3.6), (2.4, -2.4), (1.0, -0.4)), ((1.2, 2.4), (3.0, 3.4), (4.8, 3.0)), ((6.6, 2.4), (7.4, -1.0), (6.8, -4.6)))], SOCKET)
    K.poly(d, [K.at(0.0, 2.6), K.at(1.6, 5.6), K.at(-1.6, 5.6)], SOCKET)
    K.line(d, [K.at(x, y) for x, y in ((-5.6, 8.6), (5.6, 8.6))], SOCKET, 1.2)
    for x in (-2.8, 0.0, 2.8):
        K.line(d, [K.at(x, 6.8), K.at(x, 10.4)], SOCKET, 1.0)
    K.poly(d, [K.at(x, y) for x, y in FRONT_BOWL], HELM)
    for x in (-5.4, 5.4):
        K.line(d, [K.at(x, -8.0), K.at(x * 0.6, -16.4)], HELM_LIGHT, 1.3)
    K.poly(d, [K.at(-14.2, -7.2), K.at(14.2, -7.2), K.at(14.4, -2.8), K.at(-14.4, -2.8)], HELM_LIGHT, OUTLINE, 1.5)
    K.oval(d, K.at(0.0, -9.4), 3.4, 3.4, BRASS, OUTLINE, 1.3)


_front_head = R.make_front_head(K, ("oni_leader",), BONE, BONE, wide=8.0, jaw=7.2, chin=4.6, shape=_front_helmet_shape, hair=_front_helmet, face=_front_mask)


def _front_eyes(mode: str):
    def paint(d) -> None:
        for sx in (-1.0, 1.0):
            ex, ey = 4.0 * sx, 0.2
            if mode in ("closed", "wince", "happy"):
                K.line(d, [K.at(ex + 2.4 * sx, ey - 0.6), K.at(ex - 2.2 * sx, ey + 1.0)], EYE, 1.2)
                continue
            tall = 2.6 if mode == "wide" else 1.9
            K.poly(d, [K.at(ex + 2.3 * sx, ey - tall), K.at(ex - 2.1 * sx, ey - 0.1), K.at(ex - 1.5 * sx, ey + tall * 0.9), K.at(ex + 1.8 * sx, ey + tall * 0.5)], EYE)
            K.oval(d, K.at(ex - 0.2 * sx, ey + 0.1), 0.9, 0.7, EYE_HOT)

    return K.piece(("oni_leader_front_eyes", mode), paint)


X.front_head_layers = lambda pose: [(_front_head(), "head"), (_front_eyes(str(pose["eyes"])), "eyes")]


def _front_tabi():
    def shape(d) -> None:
        K.oval(d, K.at(0.0, -1.6), 6.0, 4.2, WHITE)
        K.rrect(d, K.home[0] - 6.0, K.home[1], K.home[0] + 6.0, K.home[1] + _SOLE - 1.0, 0.6, WHITE)
        K.rrect(d, K.home[0] - 6.6, K.home[1] + _SOLE - 1.6, K.home[0] + 6.6, K.home[1] + _SOLE + 0.4, 0.4, WHITE)

    def detail(d) -> None:
        K.line(d, [K.at(0.0, 0.4), K.at(-5.4, _SOLE - 2.0)], RED, 1.7)
        K.line(d, [K.at(0.0, 0.4), K.at(5.4, _SOLE - 2.0)], RED, 1.7)
        K.line(d, [K.at(0.0, 0.2), K.at(0.0, _SOLE - 1.4)], OUTLINE, 1.4)
        K.line(d, [K.at(-6.0, -2.6), K.at(6.0, -2.6)], RED, 2.0)
        K.poly(d, [K.at(-7.0, _SOLE - 2.2), K.at(7.0, _SOLE - 2.2), K.at(7.0, _SOLE + 0.4), K.at(-7.0, _SOLE + 0.4)], STRAW, OUTLINE, 1.1)

    return K.solid(("oni_leader_front_tabi",), shape, GLOVE, detail, outline=1.2)


X.front_shoe = _front_tabi


def _front_effects(ctx) -> List[Stamp]:
    out: List[Stamp] = []
    # The guard of each shoulder, over the top of the arm.
    for sx in (-1.0, 1.0):
        out.append((_sode_part(True), (ctx.hip[0] + sx * (X.front_span[0] + 6.0), ctx.hip[1] + BUILD.neck[1] + 3.6), f"front_sode_{'l' if sx < 0 else 'r'}", -7.0 * sx))
    # The sword, its point on the ground; and his two hands on its grip.
    lh, rh = ctx.left_hand, ctx.right_hand
    grip = ((lh[0] + rh[0]) / 2.0, (lh[1] + rh[1]) / 2.0)
    out.append((_sword(), grip, "front_sword", 90.0))
    out.append((X.hand("fist", True), (lh[0] - 1.0, lh[1]), "front_left_hand_on_sword", 24.0))
    out.append((X.hand("fist", True), (rh[0] + 1.0, rh[1] - 3.0), "front_right_hand_on_sword", 156.0))
    return out


X.front_effects = _front_effects


@X.front_row
def front(i: int, n: int):
    _, s, _c = loop(i, n)
    reach = -(X.front_span[0] - 5.4)
    return R.FP(hip=(0.0, 0.3 + 0.3 * s), head=(0.0, 0.2 * s, 0.0), la=(reach, 16.0), ra=(reach, 16.0), lz=0.35, rz=0.35, lh="fist", rh="fist",
                eyes="closed" if i == n - 2 else "open")


X.rows = list(X.rows) + [("front", 8, 145)] + [(name, frames, 50) for name, frames, _fn in FIGHT]


# ---- The telegraph ----------------------------------------------------------------
#
# The game holds ``notice`` while he first looks at his foe and ``windup`` over
# his cut's startup. Both loop on its clock, so every frame is the whole pose
# with a shiver.


@X.row
def notice(i: int, n: int):
    # He has seen you: the sword comes up off the ground in his near hand, its
    # point on you, and his far hand points you out; his head is up, his eyes
    # flare.
    s = (0.0, 1.0, -1.0)[i % 3]
    return P(hip=(-1.0, 0.0), lean=-3.0, head=(0.0, -0.3, -7.0 + s), na=(14.0, 10.0), nh="fist", fa=(22.0, -6.0 + 0.5 * s), fh="point", fht=40.0,
             nf=(-9.0, 0.0, 0.0), ff=(9.0, 0.0, 0.0), blade=-14.0 + 2.0 * s, eyes="wide", brows=-1.0, hem=(1.0, 1.0))


# Each attack clip includes its own startup pose.
X.rows = list(X.rows) + [("notice", 3, 110)]


# ---- His reactions (docs/planning/demos/smash-expressive-fighter-poses.md) -----
#
# Where a blow lands, which way it throws him, which way up he lands, and how
# he gets up. A blow comes from in front of him, so he goes back and what is
# loose on him lags the other way. He never lets go of the sword: in his near
# hand it trails as an arm would (``blade`` is in the world, not turned with
# him). A recoil ENDS on its settled pose: the game holds a row's last frame
# for the hitstun.


@X.row
def hit_high(i: int, n: int):
    # In the mask: his head snaps back, his chest after it, the sword flung up
    # behind him in his near hand, his far hand up; his weight on his back foot.
    snap = P(hip=(-5.0, 2.0), lean=-18.0, head=(-3.0, -1.0, -28.0), na=(19.0, -7.0), blade=-38.0, fa=(-9.0, -12.0), fab=-1.0, fh="open",
             nf=(-10.0, 0.0, 0.0), ff=(9.0, -4.0, -24.0), arm="under", eyes="wince", off=(-3.0, 0.0), hem=(0.0, 5.0))
    settled = dict(snap, hip=(-4.0, 1.5), lean=-12.0, head=(-2.0, -0.5, -18.0), na=(18.0, 0.0), blade=-26.0, fa=(-8.0, -2.0),
                   ff=(9.0, -2.0, -14.0), hem=(0.0, 3.0))
    return X.keys(shot(i, n), [(0.0, F_GUARD), (0.25, snap, "snap"), (1.0, settled)])


@X.row
def hit_mid(i: int, n: int):
    # In the cuirass: he doubles over it, his hips pushed back and his knees
    # giving, his far fist at his belly, the sword drawn in and back.
    fold = P(hip=(-7.0, 8.0), lean=34.0, head=(1.0, 2.0, 20.0), na=(8.0, 12.0), blade=152.0, fa=(10.0, 9.0), fh="fist", nf=(-10.0, 0.0, 0.0),
             ff=(9.0, 0.0, 0.0), eyes="wince", off=(-3.0, 0.0), hem=(6.0, 1.0))
    settled = dict(fold, hip=(-6.0, 6.0), lean=25.0, head=(1.0, 1.0, 13.0), na=(9.0, 14.0), blade=146.0, fa=(11.0, 11.0), hem=(4.0, 1.0))
    return X.keys(shot(i, n), [(0.0, F_GUARD), (0.25, fold, "snap"), (1.0, settled)])


@X.row
def hit_low(i: int, n: int):
    # At his shins: his near foot is swept back off the floor and he pitches
    # forward over the other, the sword thrown back for balance.
    swept = P(hip=(1.0, 5.0), lean=30.0, head=(1.0, 0.0, -8.0), na=(-16.0, -12.0), nab=-1.0, blade=-150.0, fa=(21.0, -8.0), fab=-1.0, fh="open",
              nf=(-21.0, -12.0, -64.0), ff=(4.0, 0.0, 0.0), leg="over", eyes="wide", hem=(6.0, 0.0))
    settled = dict(swept, hip=(1.0, 4.0), lean=24.0, head=(1.0, 0.0, -4.0), na=(-14.0, -7.0), blade=-160.0, fa=(19.0, -3.0), nf=(-18.0, -9.0, -52.0))
    return X.keys(shot(i, n), [(0.0, F_GUARD), (0.25, swept, "snap"), (1.0, settled)])


#: In the air, the knees up (the hips are in the air: nothing is planted).
_AIR = dict(hip=(0.0, -3.0), nf=(-4.0, -8.0, 20.0), ff=(6.0, -12.0, 8.0))


@X.row
def hit_air(i: int, n: int):
    # In the air: his knees come up and he folds round the blow, the sword
    # hugged in; then he opens back, the sword trailing down behind him and
    # his far hand flung up.
    ball = P(rot=-18.0, lean=30.0, head=(1.0, 1.0, 16.0), na=(10.0, 8.0), blade=160.0, fa=(12.0, 6.0), fh="fist", hip=(0.0, -3.0),
             nf=(5.0, -19.0, 12.0), ff=(10.0, -21.0, 8.0), eyes="wince", hem=(3.0, 6.0))
    opened = dict(ball, rot=-26.0, lean=14.0, head=(-1.0, 0.0, -6.0), na=(-12.0, 18.0), blade=128.0, fa=(-6.0, -22.0), fab=-1.0, fh="open",
                  nf=(1.0, -12.0, 18.0), ff=(7.0, -15.0, 12.0))
    return X.keys(shot(i, n), [(0.0, _air(F_GUARD)), (0.25, ball, "snap"), (1.0, opened)])


#: The blow lands and folds him, before it throws him.
N_FOLD = P(hip=(-3.0, 1.0), lean=18.0, head=(0.0, 1.0, 12.0), na=(10.0, 10.0), blade=150.0, fa=(12.0, 8.0), fh="open", nf=(-7.0, -3.0, 16.0),
           ff=(7.0, -4.0, 8.0), eyes="wince", hem=(3.0, 3.0))


@X.row
def launch_up(i: int, n: int):
    # Thrown up: arched back hard, his mask thrown back, his arms and legs
    # hanging long below him and the sword trailing down behind.
    fly = P(hip=(0.0, -12.0), rot=-22.0, lean=-24.0, head=(-2.0, -1.0, -30.0), na=(-14.0, 22.0), blade=146.0, fa=(-7.0, 24.0), fh="open",
            nf=(-8.0, 1.0, 50.0), ff=(3.0, -4.0, 40.0), eyes="wince", hem=(1.0, 1.0))
    return X.keys(shot(i, n), [(0.0, N_FOLD), (0.3, fly, "snap"), (1.0, dict(fly, rot=-26.0, lean=-26.0, head=(-2.0, -1.0, -34.0)))])


@X.row
def launch_horizontal(i: int, n: int):
    # Thrown back: his hips lead and he folds round them, his arms, his legs
    # and the sword flung forward toward the blow.
    fly = P(hip=(-2.0, -4.0), rot=-74.0, lean=50.0, head=(2.0, 1.0, 16.0), na=(17.0, 21.0), blade=8.0, fa=(23.0, 23.0), fh="open",
            nf=(13.0, -6.0, -30.0), ff=(19.0, -10.0, -40.0), eyes="wince", hem=(7.0, 0.0), off=(-6.0, -4.0))
    return X.keys(shot(i, n), [(0.0, N_FOLD), (0.3, fly, "snap"), (1.0, dict(fly, rot=-78.0, lean=54.0, blade=-16.0))])


@X.row
def launch_down(i: int, n: int):
    # Spiked: he dives head first at the floor, his arms, his legs and the
    # sword trailing up behind him.
    dive = P(rot=132.0, lean=8.0, head=(1.0, 0.0, -14.0), na=(-24.0, 9.0), blade=242.0, fa=(-20.0, 3.0), fh="open", nf=(-6.0, -6.0, 20.0),
             ff=(4.0, -12.0, 10.0), eyes="wince", hem=(2.0, 3.0), pivot=(0.0, -14.0), off=(-8.0, -18.0))
    return X.keys(shot(i, n), [(0.0, N_FOLD), (0.3, dive, "snap"), (1.0, dict(dive, rot=136.0, blade=246.0))])


@X.row
def launch(i: int, n: int):
    # Thrown up and back: spread wide like a star, the sword out behind.
    star = P(hip=(0.0, -6.0), rot=-30.0, lean=-8.0, head=(-1.0, 0.0, -22.0), na=(-15.0, -21.0), nab=-1.0, blade=220.0, fa=(22.0, -15.0), fab=-1.0,
             fh="open", nf=(-14.0, -3.0, 34.0), ff=(13.0, -9.0, -8.0), eyes="wince", hem=(5.0, 5.0), pivot=(0.0, -14.0))
    return X.keys(shot(i, n), [(0.0, N_FOLD), (0.3, star, "snap"), (1.0, dict(star, rot=-38.0, blade=214.0))])


@X.row
def meteor(i: int, n: int):
    # Struck down from above: crushed into a fold, head first, his mask on
    # his chest and his hands and the sword flung up over him.
    crushed = P(hip=(0.0, -4.0), rot=64.0, lean=48.0, head=(1.0, 2.0, 22.0), na=(-20.0, -16.0), nab=-1.0, blade=264.0, fa=(-14.0, -22.0), fab=-1.0,
                fh="open", nf=(6.0, -14.0, 20.0), ff=(12.0, -18.0, 12.0), eyes="wince", hem=(4.0, 6.0), pivot=(0.0, -14.0), off=(0.0, -10.0))
    return X.keys(shot(i, n), [(0.0, N_FOLD), (0.3, crushed, "snap"), (1.0, dict(crushed, rot=72.0, blade=268.0))])


@X.row
def tumble(i: int, n: int):
    # Sent flying: over backwards about his middle, the sword going round
    # with him.
    rot = -360.0 * i / n
    return P(hip=(0.0, -4.0), lean=-12.0, head=(-1.0, 0.0, -12.0), na=(-18.0, -14.0), nab=-1.0, blade=205.0 + 0.3 * rot, fa=(20.0, -12.0), fab=-1.0,
             fh="open", nf=(-8.0, -6.0, 30.0), ff=(8.0, -12.0, 0.0), eyes="wince", hem=(4.0, 4.0), pivot=(0.0, -14.0), off=(0.0, -16.0), rot=rot)


#: On his back, his legs out, his near arm down his side and the sword on the
#: floor along him.
FLAT = P(rot=-90.0, hip=(-2.0, 25.5), off=(13.0, -5.6), head=(0.0, 0.0, 0.0), na=(-3.0, 25.0), blade=2.0, fa=(2.0, 11.0), fh="flat",
         nf=(-4.5, 25.0, 0.0), ff=(4.5, 25.0, -10.0), eyes="closed")
#: On his back, a knee up, his far arm flung out over his head.
FACE_UP = dict(FLAT, head=(0.0, 0.0, 8.0), fa=(-1.0, -27.0), fab=-1.0, fh="open", ff=(9.0, 14.0, -40.0), eyes="wince")
#: On his front, his near arm out past his head and the sword out ahead of
#: it on the floor; his heels up.
FACE_DOWN = P(rot=90.0, hip=(2.0, 25.5), off=(-13.0, -3.5), head=(0.0, 0.0, -10.0), na=(2.0, -27.0), blade=-2.0, fa=(0.0, 23.0), fh="flat",
              nf=(-2.0, 24.0, 40.0), ff=(6.0, 22.0, 30.0), eyes="closed")


@X.row
def knockdown(i: int, n: int):
    # He lands on his back, bounces once, and lies flat.
    _, s, _c = loop(i, n)
    landing = dict(X.full(R.STRUCK), rot=-40.0, off=(0.0, -4.0), na=(12.0, 12.0), blade=60.0, fa=(17.0, -2.0), fh="open", eyes="wince")
    down = dict(FLAT, off=(13.0, -5.6 - 0.3 * s))
    return X.keys(shot(i, n), [(0.0, landing), (0.25, dict(FLAT, off=(13.0, -9.0), blade=-8.0)), (0.45, down), (1.0, down)])


@X.row
def prone_face_up(i: int, n: int):
    _, s, _c = loop(i, n)
    return dict(FACE_UP, lean=1.0 * s, head=(0.0, 0.0, 8.0 + 2.0 * s), eyes="wince" if i in (3, 4) else "closed")


@X.row
def prone_face_down(i: int, n: int):
    _, s, _c = loop(i, n)
    return dict(FACE_DOWN, lean=-1.0 * s, head=(0.0, 0.0, -10.0 - 2.0 * s))


#: Half up off his back, on his far elbow, the sword still in his near hand
#: on the floor beside him; his mask lolling.
PROPPED = P(hip=(-9.0, 19.5), lean=-56.0, head=(0.0, 0.0, 26.0), na=(4.0, 22.0), blade=4.0, fa=(-6.0, 16.0), fh="flat", nf=(20.0, 0.0, -62.0),
            ff=(24.0, -6.0, -40.0), eyes="wince", hem=(0.0, 2.0))


@X.row
def prone(i: int, n: int):
    _, s, _c = loop(i, n)
    return dict(PROPPED, head=(0.0, 0.0, 26.0 + 5.0 * s), eyes="closed" if i % 4 == 3 else "wince")


#: Down on one knee, leaning on the sword planted in front of him.
KNEEL = hold((15.0, 6.0), PLANTED, hip=(1.0, 16.0), lean=18.0, head=(1.0, 0.0, -10.0), nf=(-9.0, 0.0, 30.0), ff=(10.0, 0.0, 0.0), hem=(3.0, 3.0))


@X.row
def getup(i: int, n: int):
    # He sits up, plants the sword and rises on it to his waiting stance.
    sat = dict(X.full(R.SAT), na=(10.0, 13.0), blade=4.0, eyes="wince")
    return X.keys(shot(i, n), [(0.0, FLAT), (0.3, sat), (0.6, KNEEL), (0.8, hold((15.0, 4.0), PLANTED, hip=(0.5, 7.0), lean=8.0, nf=(-8.0, 0.0, 10.0), ff=(9.0, 0.0, 0.0))),
                               (1.0, X.full(P()))])


def _ball(rot: float, blade=None):
    """Tucked into a ball turned ``rot`` about its middle, the sword along
    his back (or at ``blade``)."""
    return dict(X.full(R.TUCK), rot=rot, blade=205.0 + rot if blade is None else blade, fh="fist")


@X.row
def getup_roll(i: int, n: int):
    # Off his back and over backward into a crouch, and up in his guard.
    crouch = dict(X.full(R.CROUCH), na=(10.0, 14.0), blade=-30.0, fa=two((10.0, 14.0), -30.0), fh="fist", brows=-1.0)
    return X.keys(shot(i, n), [(0.0, FACE_UP), (0.2, _ball(-90.0, 178.0)), (0.45, _ball(-200.0)), (0.65, _ball(-330.0)), (0.82, crouch), (1.0, F_GUARD)])


@X.row
def getup_attack(i: int, n: int):
    # Up off his back on one knee with a cut that sweeps the floor round
    # him, and on his feet in his guard.
    sat = dict(X.full(R.SAT), na=(-8.0, 14.0), blade=-172.0, fa=(-8.0, 22.0), fh="flat", eyes="wince")
    sweep = dict(F_LOW, hip=(2.0, 15.0), nf=(-12.0, 0.0, 30.0), ff=(14.0, 0.0, 0.0), blade=6.0)
    return X.keys(shot(i, n), [(0.0, FACE_UP), (0.25, sat), (0.45, dict(sweep, blade=60.0, na=(18.0, 26.0), fa=two((18.0, 26.0), 60.0))),
                               (0.62, sweep, "snap"), (0.82, dict(sweep, blade=-10.0)), (1.0, F_GUARD)])


#: The tech: low and wide, his far hand slapped flat on the floor, the sword
#: back in his near hand, his mask up.
BRACE = P(hip=(1.0, 19.0), lean=44.0, head=(2.0, 1.0, -26.0), na=(-14.0, 6.0), blade=176.0, fa=(20.0, 32.0), fh="flat", nf=(-13.0, 0.0, 10.0),
          ff=(13.0, 0.0, 0.0), eyes="wide", brows=-1.0, hem=(5.0, 6.0))


@X.row
def tech(i: int, n: int):
    landing = _air(dict(F_GUARD, lean=8.0))
    return X.keys(shot(i, n), [(0.0, landing), (0.25, BRACE, "snap"), (0.55, dict(BRACE, hip=(1.0, 17.0), lean=38.0)),
                               (0.8, dict(F_GUARD, hip=(0.0, 8.0), lean=10.0)), (1.0, F_GUARD)])


@X.row
def tech_roll(i: int, n: int):
    # Caught on the floor and away at once: the slap, a roll forward over
    # his shoulder, and up in his guard.
    crouch = dict(X.full(R.CROUCH), na=(10.0, 14.0), blade=-30.0, fa=two((10.0, 14.0), -30.0), fh="fist", brows=-1.0)
    return X.keys(shot(i, n), [(0.0, BRACE), (0.2, _ball(40.0)), (0.45, _ball(170.0)), (0.68, _ball(320.0)), (0.84, dict(crouch, blade=330.0)),
                               (1.0, dict(F_GUARD, blade=318.0))])


@X.row
def teeter(i: int, n: int):
    # At an edge: bent out over it from his hips, the toe of his front foot up
    # over the drop, his far arm wheeling and the sword held out behind him
    # against the fall.
    ph, s, c = loop(i, n)
    return P(hip=(-3.0, 2.0), lean=22.0 + 5.0 * s, head=(1.0, 0.0, 16.0 + 4.0 * s), na=(-18.0 + 3.0 * c, 2.0 + 4.0 * s), nab=-1.0,
             blade=-172.0 + 10.0 * s, fa=(20.0 * math.cos(ph + 1.0) + 4.0, -20.0 * math.sin(ph + 1.0) - 2.0), fab=-1.0, fh="open",
             nf=(-9.0, 0.0, 0.0), ff=(9.0, -1.5, -26.0), eyes="wide", hem=(4.0, 2.0))


@X.row
def run_stop(i: int, n: int):
    # A hard stop out of his run: his front heel planted far ahead, his hips
    # low and back, his trunk thrown back and the sword swung on ahead of him.
    brake = P(hip=(-5.0, 11.0), lean=-22.0, head=(-1.0, 0.0, -12.0), na=(15.0, 6.0), blade=24.0, fa=(20.0, -2.0), fh="open",
              nf=(-12.0, -2.0, 30.0), ff=(15.0, 0.0, -34.0), eyes="wide", hem=(0.0, 8.0))
    return X.keys(shot(i, n), [(0.0, X.full(run(2, 8))), (0.25, brake, "snap"), (0.6, dict(brake, hip=(-4.0, 10.0), lean=-18.0, blade=40.0)),
                               (0.85, hold((15.0, 13.0), 70.0, hip=(0.0, 4.0), lean=2.0)), (1.0, X.full(P()))])


#: The frames of ``turnaround`` drawn facing the way he was facing (the row is
#: drawn in the new facing, so these are mirrored), and those drawn from the
#: front, between them and the rest: he turns on the sword planted in front
#: of him.
TURN_BACK = (0,)
TURN_FRONT = (1, 2)


@X.row
def turnaround(i: int, n: int):
    # The side frames: the weight comes onto his near foot as he turns away;
    # and after the front frames, he settles into his waiting stance.
    away = hold(HANDS, PLANTED, hip=(1.0, 2.0), lean=-3.0, head=(0.0, 0.0, 5.0), nf=(-4.0, 0.0, 0.0), ff=(5.0, -2.0, -14.0))
    poses = [away, away, away, hold(HANDS, PLANTED, hip=(0.5, 2.0), lean=3.0, nf=(-7.0, 0.0, 0.0), ff=(6.0, 0.0, 0.0), hem=(0.0, 2.0)),
             hold(HANDS, PLANTED, hip=(0.0, 0.8), nf=(-8.0, 0.0, 0.0), ff=(7.5, 0.0, 0.0)), X.full(P())]
    return poses[min(len(poses) - 1, round(i * (len(poses) - 1) / max(1, n - 1)))]


def _turn_front(i: int, n: int):
    # From the front, his weight going over to the way he turns to.
    reach = -(X.front_span[0] - 5.4)
    return R.FP(hip=(-1.5 + 3.0 * i / max(1, n - 1), 1.0), lean=-3.0 + 6.0 * i / max(1, n - 1), head=(0.0, 0.0, -2.0 + 4.0 * i / max(1, n - 1)),
                la=(reach, 16.0), ra=(reach, 16.0), lz=0.35, rz=0.35, lh="fist", rh="fist")


X.front_poses["turnaround_front"] = _turn_front

# ---- The ledge, the dodges, the guard, and in another's hands ---------------------

#: He hangs by his two hands, the sword at his hip.
HANG = dict(X.full(R.HANG), slung=1.0, brows=-1.0, eyes="wide")
#: Up on the deck on his two hands, low, the sword still at his hip.
PERCH = dict(X.full(R.PERCH), slung=1.0, nh="flat", fh="flat")


@X.row
def ledge_grab(i: int, n: int):
    _, s, _c = loop(i, n)
    return dict(HANG, lean=2.0 + 2.0 * s, nf=(-3.0 - 2.0 * s, -1.0, 34.0), ff=(4.0 - 2.0 * s, -3.0, 28.0), hem=(1.0 + s, 1.0 - s))


@X.row
def ledge_getup(i: int, n: int):
    # Up off his hands; his near hand goes back for the grip and brings the
    # sword over his shoulder into his guard.
    reach = dict(PERCH, hip=(0.0, 8.0), lean=12.0, na=(-7.0, -14.0), nab=-1.0, nh="fist", fa=(16.0, 8.0), fh="open")
    return X.keys(shot(i, n), [(0.0, PERCH), (0.45, reach), (0.5, dict(F_UP_OVER, hip=(0.0, 7.0)), "snap"), (1.0, F_GUARD)])


@X.row
def ledge_climb(i: int, n: int):
    pull = P(hip=(1.0, -3.0), lean=13.0, head=(1.0, 0.0, -11.0), na=(15.0, 4.0), fa=(17.0, 1.0), nh="fist", fh="fist", nf=(-4.0, -3.0, 30.0),
             ff=(10.0, -17.0, -8.0), hem=(1.0, 3.0), slung=1.0)
    return X.keys(shot(i, n), [(0.0, HANG), (0.5, pull), (1.0, PERCH)])


@X.row
def ledge_roll(i: int, n: int):
    crouch = dict(X.full(R.CROUCH), na=(10.0, 14.0), blade=330.0, fa=two((10.0, 14.0), -30.0), fh="fist", brows=-1.0)
    return X.keys(shot(i, n), [(0.0, dict(PERCH, slung=0.0, blade=205.0)), (0.2, _ball(30.0)), (0.5, _ball(180.0)), (0.75, _ball(330.0)),
                               (0.88, crouch), (1.0, dict(F_GUARD, blade=318.0))])


@X.row
def ledge_getup_attack(i: int, n: int):
    # Up on one knee, and the cut along the deck in front of him.
    wind = dict(F_LOW_BEHIND, hip=(0.0, 14.0))
    return X.keys(shot(i, n), [(0.0, dict(PERCH, slung=0.0, blade=172.0, nh="fist")), (0.3, wind), (0.5, dict(F_LOW, blade=6.0), "snap"),
                               (0.75, dict(F_LOW, blade=-8.0)), (1.0, F_GUARD)])


@X.row
def roll(i: int, n: int):
    # The dodge: down and over his shoulder, and up in his guard.
    crouch = dict(X.full(R.CROUCH), na=(10.0, 14.0), blade=330.0, fa=two((10.0, 14.0), -30.0), fh="fist", brows=-1.0)
    return X.keys(shot(i, n), [(0.0, dict(F_LOW, blade=205.0)), (0.15, _ball(30.0)), (0.45, _ball(180.0)), (0.72, _ball(335.0)), (0.86, crouch),
                               (1.0, dict(F_GUARD, blade=318.0))])


@X.row
def roll_back(i: int, n: int):
    crouch = dict(X.full(R.CROUCH), na=(10.0, 14.0), blade=-30.0, fa=two((10.0, 14.0), -30.0), fh="fist", brows=-1.0)
    return X.keys(shot(i, n), [(0.0, crouch), (0.15, _ball(-20.0)), (0.45, _ball(-180.0)), (0.72, _ball(-335.0)), (0.86, dict(crouch, blade=-155.0 - 235.0)),
                               (1.0, dict(F_GUARD, blade=-402.0))])


@X.row
def spot_dodge(i: int, n: int):
    # He does not leave his place: his trunk goes back out of the way and
    # down, the sword turned along him.
    aside = P(hip=(-7.0, 9.0), lean=-30.0, head=(-1.0, 0.0, 16.0), na=(-10.0, 12.0), blade=128.0, fa=(14.0, -2.0), fh="open",
              nf=(-12.0, 0.0, 0.0), ff=(12.0, 0.0, -10.0), brows=-1.0, hem=(1.0, 6.0))
    return X.keys(shot(i, n), [(0.0, F_GUARD), (0.25, aside, "snap"), (0.65, dict(aside, lean=-33.0, hip=(-7.0, 10.0))), (1.0, F_GUARD)])


@X.row
def air_dodge(i: int, n: int):
    # In the air: knees in and turned side on, the sword hugged along him.
    slip = P(rot=-16.0, hip=(-1.0, -3.0), lean=20.0, head=(0.0, 0.0, 6.0), na=(5.0, 9.0), blade=112.0, fa=(10.0, 3.0), fh="fist",
             nf=(1.0, -17.0, 26.0), ff=(9.0, -21.0, 14.0), eyes="closed", brows=-1.0, hem=(4.0, 5.0))
    return X.keys(shot(i, n), [(0.0, _air(F_GUARD)), (0.25, slip, "snap"), (0.7, dict(slip, rot=-24.0)), (1.0, _air(F_GUARD))])


#: The guard: the flat of the sword upright in front of him, his far hand on it.
WARD = P(hip=(-3.0, 6.0), lean=-3.0, head=(0.0, 0.6, -4.0), na=(24.0, 13.0), blade=-82.0, fa=(17.0, -1.0), fh="flat", nf=(-12.0, 0.0, 6.0),
         ff=(10.0, 0.0, 0.0), brows=-1.0, hem=(2.0, 3.0))


@X.row
def block(i: int, n: int):
    _, s, _c = loop(i, n)
    return dict(WARD, hip=(-3.0, 6.0 + 0.5 * s))


@X.row
def shield_hit(i: int, n: int):
    # The blow drives him back behind the sword; he does not give.
    jolt = dict(WARD, hip=(-8.0, 9.0), lean=-12.0, na=(20.0, 13.0), blade=-92.0, fa=(13.0, -2.0), eyes="wince")
    return X.keys(shot(i, n), [(0.0, WARD), (0.25, jolt, "snap"), (1.0, WARD)])


@X.row
def parry(i: int, n: int):
    # The sword knocks the blow up and away.
    beat = dict(F_UP_FRONT, hip=(4.0, 4.0), lean=8.0, nf=(-13.0, 0.0, 8.0), ff=(14.0, 0.0, 0.0), brows=-1.0)
    return X.keys(shot(i, n), [(0.0, WARD), (0.3, beat, "snap"), (0.65, beat), (1.0, F_GUARD)])


@X.row
def grabbed(i: int, n: int):
    # Held up by the front of his armour, his mask back, his feet off the
    # deck and kicking, the sword hanging from his hand.
    _, s, c = loop(i, n)
    return P(hip=(0.0, -6.0), lean=-12.0 + 2.0 * s, head=(-1.0, 0.0, -14.0 + 4.0 * c), na=(-10.0, 20.0 + s), blade=104.0 + 6.0 * s, fa=(19.0, -3.0 + 2.0 * c),
             fh="fist", nf=(-7.0 + 3.0 * s, -5.0, 34.0), ff=(6.0 - 3.0 * s, -8.0, 24.0), eyes="wince", hem=(2.0, 2.0))


@X.row
def dizzy(i: int, n: int):
    # His guard is broken: he sways over his feet, the point of the sword
    # trailing on the deck.
    _, s, c = loop(i, n)
    return P(hip=(3.0 * s, 6.0), lean=10.0 + 8.0 * s, head=(1.0, 1.0, 14.0 + 8.0 * c), na=(-8.0 + 2.0 * s, 20.0), blade=146.0, fa=(8.0 + 3.0 * s, 20.0),
             fh="open", nf=(-10.0, 0.0, 0.0), ff=(10.0, 0.0, 0.0), eyes="closed" if i % 4 == 0 else "wince", hem=(3.0, 3.0))


X.rows = list(X.rows) + [
    ("hit_high", 5, 48), ("hit_mid", 5, 48), ("hit_low", 5, 48), ("hit_air", 5, 48),
    ("launch_up", 7, 64), ("launch_horizontal", 7, 64), ("launch_down", 7, 64), ("launch", 7, 64), ("meteor", 7, 64), ("tumble", 8, 70),
    ("knockdown", 7, 74), ("prone_face_up", 8, 104), ("prone_face_down", 8, 104), ("prone", 8, 104),
    ("getup", 8, 70), ("getup_roll", 7, 52), ("getup_attack", 7, 52), ("tech", 6, 52), ("tech_roll", 7, 52),
    ("teeter", 8, 92), ("run_stop", 6, 60), ("turnaround", 6, 37),
    ("ledge_grab", 6, 110), ("ledge_climb", 6, 90), ("ledge_getup", 7, 42), ("ledge_roll", 8, 40), ("ledge_getup_attack", 8, 40),
    ("roll", 8, 52), ("roll_back", 8, 52), ("spot_dodge", 6, 55), ("air_dodge", 6, 58),
    ("block", 6, 90), ("shield_hit", 5, 48), ("parry", 5, 50), ("grabbed", 8, 88), ("dizzy", 8, 110),
]


def _render_frame(anim: str, i: int, n: int, *, native: bool = False):
    """A frame of his sheet: ``turnaround`` draws its first frames mirrored
    (the way he was facing) and its middle ones from the front."""
    if anim == "turnaround" and i in TURN_FRONT:
        return X.render_front("turnaround_front", TURN_FRONT.index(i), len(TURN_FRONT), native=native)
    img = R.Person.render_frame(X, anim, i, n, native=native)
    if anim == "turnaround" and i in TURN_BACK:
        # Through rigdoc's seams, so a part flipbook records mirrored parts.
        back = Image.new("RGBA", img.size, (0, 0, 0, 0))
        rigdoc.composite_canvas(back, rigdoc.mirrored_canvas(img), (int(round(2.0 * X.cx * img.size[0] / X.frame[0])) - img.size[0], 0))
        return back
    return img


X.render_frame = _render_frame

# ---- What he wears to the office -------------------------------------------------
#
# Jon, 2026-12-27: he needs business attire in the business dimension, and he
# keeps his ceremonial garb there: "It's a tie on top of it." So the office
# changes two things: a tie where the cord at his chest is, and his shoes.

BUSINESS_NAME = "ninja_shadow_oni_leader_business"
TIE: RGBA = (232, 58, 52, 255)
TIE_STRIPE: RGBA = (246, 226, 180, 255)


def _tie(d, m: float) -> None:
    """A long striped tie over the cuirass, its point over his sash. ``m``: the middle of his chest."""
    K.poly(d, [K.at(m - 2.0, -31.0), K.at(m + 2.0, -31.0), K.at(m + 4.2, -10.4), K.at(m + 0.2, -4.0), K.at(m - 3.8, -10.4)], TIE, OUTLINE, 1.4)
    for y in (-24.6, -17.4):
        w = 2.0 + (y + 31.0) * 0.09
        K.line(d, [K.at(m - w + 0.4, y + 1.8), K.at(m + w - 0.4, y - 1.2)], TIE_STRIPE, 1.5)
    K.poly(d, [K.at(m - 3.4, -36.4), K.at(m + 3.4, -36.4), K.at(m + 2.0, -30.6), K.at(m - 2.0, -30.6)], TIE, OUTLINE, 1.4)


STRAP: RGBA = (248, 200, 72, 255)


def _lanyard(d, m: float) -> None:
    """A conference badge on a yellow strap, over the tie."""
    for sx in (-1.0, 1.0):
        K.line(d, [K.at(m + 6.4 * sx, TOP - 1.0), K.at(m + 0.6 * sx, -15.0)], OUTLINE, 4.0)
        K.line(d, [K.at(m + 6.4 * sx, TOP - 1.0), K.at(m + 0.6 * sx, -15.0)], STRAP, 2.2)
    x, y = K.home
    K.rrect(d, x + m - 5.4, y - 15.4, x + m + 5.4, y + 0.6, 1.0, BONE, OUTLINE, 1.4)
    K.rrect(d, x + m - 4.6, y - 14.6, x + m + 4.6, y - 3.9, 0.0, LACE)
    # His picture: two horns, a helmet and a mask. Then his name.
    for sx in (-1.0, 1.0):
        K.line(d, [K.at(m + 3.0 * sx, -10.0), K.at(m + 2.0 * sx, -7.4)], RED, 1.5)
    K.oval(d, K.at(m, -7.0), 2.8, 2.4, HELM)
    K.oval(d, K.at(m, -5.8), 1.7, 1.7, BONE)
    K.line(d, [K.at(m - 3.2, -2.0), K.at(m + 3.2, -2.0)], OUTLINE, 1.4)


def _office_torsos(badge: bool):
    """His torso from the side and from the front, with the tie, and with the
    conference badge if ``badge``."""
    name = "oni_leader_trunk_tie" + ("_badge" if badge else "")

    def worn(d, m: float) -> None:
        _tie(d, m)
        if badge:
            _lanyard(d, m)

    def torso(hem_back: int, hem_front: int, drop=None):
        hb, hf = float(hem_back), float(hem_front)
        hem = SKIRT if drop is None else min(SKIRT, float(drop))
        return K.solid((name, hem_back, hem_front, hem), lambda d: K.poly(d, [K.at(x, y) for x, y in _trunk_shape(hb, hf, hem)], WHITE), PLATE,
                       lambda d: (_front(d, hb, hf, tie=True), worn(d, MIDDLE)), outline=1.3)

    def front_torso():
        return K.solid((name, "front"), lambda d: K.poly(d, [K.at(x, y) for x, y in FRONT_TRUNK], WHITE), PLATE,
                       lambda d: (_front(d, 0.0, 0.0, middle=0.0, tie=True), worn(d, 0.0)), outline=1.3)

    torso.__dict__.update(_torso.__dict__)
    front_torso.__dict__.update(_front_torso.__dict__)
    return dict(torso=torso, front_torso=front_torso)


# His sandals are not ceremonial (Jon, 2026-12-27): he comes to work in a pair
# of polished brown shoes, with a cap on the toe, laces and a heel.
LEATHER: RGBA = (134, 78, 48, 255)
LEATHER_LIGHT: RGBA = (204, 142, 96, 255)


def _dress_shoe(near: bool):
    del near
    foot = _curve((-5.0, _SOLE), ((-5.4, -1.0), (-5.0, -3.0), (-4.2, -4.4)), ((-1.0, -3.4), (2.0, -3.6), (4.0, -4.2)), ((6.0, -2.0), (9.0, -1.8), (11.8, -0.8)),
                  ((14.6, 0.4), (14.8, _SOLE - 1.4), (14.2, _SOLE)))

    def shape(d) -> None:
        K.poly(d, [K.at(x, y) for x, y in foot], WHITE)

    def detail(d) -> None:
        K.line(d, [K.at(x, y) for x, y in _curve((9.0, -2.2), ((8.0, -0.6), (8.0, 0.6), (8.6, _SOLE)))], OUTLINE, 1.2)
        for x in (3.8, 5.8):
            K.line(d, [K.at(x - 1.4, -1.0), K.at(x + 0.6, -3.0)], BONE, 1.1)
        K.line(d, [K.at(10.4, 0.2), K.at(12.4, 0.7)], LEATHER_LIGHT, 1.2)
        K.poly(d, [K.at(-6.0, _SOLE - 1.1), K.at(15.0, _SOLE - 1.1), K.at(15.0, _SOLE + 1.0), K.at(-6.0, _SOLE + 1.0)], OUTLINE)

    return K.solid(("oni_leader_dress_shoe",), shape, LEATHER, detail, outline=1.2)


_dress_shoe.spec = R.make_shoe(K, LEATHER, LEATHER, BUILD.ankle_up, long=1.2, sole=OUTLINE).spec


def _front_dress_shoe():
    def shape(d) -> None:
        K.oval(d, K.at(0.0, -1.6), 5.4, 4.2, WHITE)
        K.rrect(d, K.home[0] - 5.4, K.home[1], K.home[0] + 5.4, K.home[1] + _SOLE, 0.8, WHITE)

    def detail(d) -> None:
        K.line(d, [K.at(x, y) for x, y in _curve((-5.4, 0.8), ((-2.0, -0.8), (2.0, -0.8), (5.4, 0.8)))], OUTLINE, 1.2)
        K.line(d, [K.at(-1.8, -2.4), K.at(1.8, -2.4)], BONE, 1.1)
        K.line(d, [K.at(-2.6, 1.4), K.at(-0.6, 1.0)], LEATHER_LIGHT, 1.2)
        K.poly(d, [K.at(-7.0, _SOLE - 1.1), K.at(7.0, _SOLE - 1.1), K.at(7.0, _SOLE + 1.0), K.at(-7.0, _SOLE + 1.0)], OUTLINE)

    return K.solid(("oni_leader_front_dress_shoe",), shape, LEATHER, detail, outline=1.2)


def _office_idle(i: int, n: int):
    """At his post: a hand on the mouth of the scabbard at his hip, his tie straight."""
    _, s, c = loop(i, n)
    return P(hip=(0.0, 0.5 + 0.5 * s), head=(0.0, 0.4 * s, 1.4 * c), shrug=(0.0, -0.5 * c), na=(-0.5, 25.0 + 0.4 * s), nh="fist", fa=(5.0, 21.0 + 0.4 * s), fh="fist",
             slung=1.0, eyes="closed" if i == n - 2 else "open")


def _office_walk(i: int, n: int):
    """Brisk: he has a nine o'clock."""
    _, _s, c = loop(i, n)
    return dict(walk(i, n), na=(1.0 - 3.0 * c, 24.0), fa=(5.0, 21.0), slung=1.0)


#: The grip at his hip from his near shoulder, when he stands straight.
GRIP_FROM_SHOULDER = (34.5, 20.0)
#: The rows that move him with the sword in its scabbard.
SHEATHED_ROWS = ("run", "dash", "jump", "fall", "run_stop", "turnaround", "teeter", "notice")
#: The rows where he is ready to draw.
READY_ROWS = ("fight_idle", "fight_walk")
#: The rows that start with the draw and end with the sword put away.
DRAWN_ROWS = ("slash", "jab", "attack_side", "attack_up", "attack_down", "smash_forward", "smash_up", "smash_down", "air_neutral", "air_forward", "air_back", "air_up",
              "air_down", "dash_attack", "cleaver", "iaijutsu", "parry")


def _sheathed_row(pose_of):
    def posed(i: int, n: int):
        return dict(pose_of(i, n), slung=1.0)

    return posed


def _hand_on_grip(pose):
    pose = X.full(pose)
    a = math.radians(float(pose["lean"]))
    x, y = GRIP_FROM_SHOULDER
    on_grip = ((x * math.cos(a) - y * math.sin(a)) / U, (x * math.sin(a) + y * math.cos(a)) / U)
    return dict(pose, slung=1.0, na=on_grip, nab=1.0, nh="fist", fa=(5.0, 21.0), fab=1.0, fh="fist", arm=X.rest.get("arm", "over"))


def _ready_row(pose_of):
    def posed(i: int, n: int):
        return _hand_on_grip(pose_of(i, n))

    return posed


def _drawn_row(pose_of):
    """The first frame has his hand on the grip and the last frame too: the
    sword does not come from nowhere. No strike is open in either."""

    def posed(i: int, n: int):
        pose = pose_of(i, n)
        if 0 < i < n - 1:
            return pose
        return _hand_on_grip(pose)

    return posed


#: What of him the office changes.
BUSINESS = dict(
    poses=dict(X.poses, idle=_office_idle, walk=_office_walk, **{row: _sheathed_row(X.poses[row]) for row in SHEATHED_ROWS},
               **{row: _ready_row(X.poses[row]) for row in READY_ROWS},
               **{row: _drawn_row(X.poses[row]) for row in DRAWN_ROWS}),
    wears_scabbard=True,
    target=BUSINESS_NAME, **_office_torsos(False), shoe=_dress_shoe, front_shoe=_front_dress_shoe,
)


#: Out at a conference: the same, with a badge on a lanyard. In his own office
#: he does not wear it (Jon, 2026-12-27).
CONFERENCE_NAME = "ninja_shadow_oni_leader_conference"
CONFERENCE = dict(BUSINESS, target=CONFERENCE_NAME, **_office_torsos(True))


@contextlib.contextmanager
def dressed_for_business(look=None):
    """He wears his tie inside this block, or what ``look`` says."""
    look = look or BUSINESS
    armour = {name: getattr(X, name) for name in BUSINESS}
    X.__dict__.update(look)
    try:
        yield X
    finally:
        X.__dict__.update(armour)


ROWS = X.rows
render, main, render_canonical = R.entry_points(X, ACTOR_METADATA, DISPLAY_NAME)


def render_portraits(out_dir, **opts):
    """His portraits are frames of this sheet."""
    del opts
    return X.portraits(out_dir, {"default": ("idle", (1,), 0, False), "talking": ("idle", (0, 1, 2, 3, 4, 5, 6, 7), 120, True)}, view_width=36.0)


BUSINESS_METADATA = dict(ACTOR_METADATA, actor={"character_id": "npc_ninja_shadow_oni_leader_business", "display_name": DISPLAY_NAME},
                         lineage=dict(ACTOR_METADATA["lineage"], variant="the_office", parents=[TARGET_NAME]))


def render_business(out_dir, **opts):
    del opts
    with dressed_for_business():
        return X.render(out_dir, BUSINESS_METADATA)


def render_business_portraits(out_dir, **opts):
    with dressed_for_business():
        return render_portraits(out_dir, **opts)


CONFERENCE_METADATA = dict(BUSINESS_METADATA, actor={"character_id": "npc_ninja_shadow_oni_leader_conference", "display_name": DISPLAY_NAME},
                           lineage=dict(BUSINESS_METADATA["lineage"], variant="the_conference", parents=[BUSINESS_NAME]))


def render_conference(out_dir, **opts):
    del opts
    with dressed_for_business(CONFERENCE):
        return X.render(out_dir, CONFERENCE_METADATA)


def render_conference_portraits(out_dir, **opts):
    with dressed_for_business(CONFERENCE):
        return render_portraits(out_dir, **opts)


TARGETS = {
    TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA, "render_portraits": render_portraits},
    BUSINESS_NAME: {"render": render_business, "actor_metadata": BUSINESS_METADATA, "render_portraits": render_business_portraits},
    CONFERENCE_NAME: {"render": render_conference, "actor_metadata": CONFERENCE_METADATA, "render_portraits": render_conference_portraits},
}


__getattr__ = round_preview(__package__, "ninja_shadow_oni_leader")


if __name__ == "__main__":
    raise SystemExit(main())
