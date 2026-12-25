"""Sprite generator for Morinu: the kunoichi who hunts the spirits of the regime.

The look (2026-10-21; Jon: "I also want a ninja to come to your aid in the
fight, appear on screen and do a few hits on the boss and then fly off the
screen (using flyline maybe). It should not be the Shadow Oni Leader, a
different ninja"): a slight woman of 165 cm, seen three quarters from the
front, facing right. She comes out of nowhere, cuts three times and is gone up
her line.

She is black from her head to her feet, as the ninjas of the game are, but
she is not one of the dojo: her hood leaves a band of her skin and two
ordinary, level green eyes, where theirs are red lights in a dark slit (Jon,
2026-12-25: "She should just look mostly like a ninja with maybe a hint of
druid. Regular eyes, you can probably see a bit of her skin"). She has the
WHITE of a spirit hunter: a long scarf, and the paper talismans (ofuda) that
hang from her belt, each with a red seal. Her hair comes out of the back of
her hood in a long tail tied with red cord. On her far hand she has iron
claws; at her far hip, the coil of her line and its hook: the line she leaves
on. The hint of the wood: an oak leaf in the cord of her hair, a belt of
twisted straw, moss green under her skirts, an acorn for a toggle, and oak
leaves in her smoke. There is no bear in how she looks: the moon bear is a
spirit, and it stands up behind her only in her great seal. Her
blade is short and straight. There is no drop shadow.

The rows are the ones her visit plays: ``idle``, ``jump``, ``fall``,
``dash`` (she goes at it), three cuts that are one string (``slash``
forward, ``slash_up`` up through it, ``cleave`` down on it), ``hang`` (she
holds her line over her head; the engine draws the line), ``hit``,
``death``, the two poses of a blink: ``blink_out`` and ``blink_in``
(she comes in low, in her smoke), and ``cast`` (2026-10-24, Jon: "The ninja
uses a spell to dispel the blue flames protecting the boss"): she makes the
seal with her far hand, her talismans fan out of it, and she throws them.
The warp of a blink is the engine's.

She is a person of ``_person_rig``. Her trunk is a woman's
(``make_figure``); the head, the clothes, the blade and how she stands are
hers.
"""

from __future__ import annotations

import math
from typing import List

from ...authoring.rig import lerp as lerp_, smoothstep
from ._ai_era_kit import OUTLINE, WHITE, RGBA, Point, pin
from . import _person_rig as R
from ._person_rig import Build, Person, Stamp, loop, shot
from ._round_looks import round_preview

TARGET_NAME = "ninja_morinu"
TARGET_BASENAME = TARGET_NAME
DISPLAY_NAME = "Morinu"

ACTOR_METADATA = {
    "actor": {"character_id": "npc_ninja_morinu", "display_name": "Morinu"},
    "lineage": {
        "family": "npc_ninja_morinu",
        "variant": "spirit_hunter",
        "parents": [],
        "creator": {
            "kind": "model",
            "model": "Claude Opus 5.5",
        },
        "method": "person_rig",
        "revision": "first_draft",
    },
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Floating",
        "mass_class": "Light",
        "traits": ["story", "humanoid", "ally", "combatant", "ninja", "masked"],
        "locomotion_hint": "Fly",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": True,
            "climb": None,
            "fly": True,
            "swim": None,
            "crawl": None,
            "use_lifts": None,
            "door_access": [],
        },
        "interactions": {
            "talk": True,
            "trade": None,
            "carry": None,
            "open_doors": [],
        },
    },
    "brain": {"default_preset": "none"},
    "actions": {"default_preset": "none"},
    "visual": {"default_pose": "idle"},
    "tags": ["story", "humanoid", "ally", "combatant", "ninja", "masked"],
    "sockets": {
        "head": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 24.0},
        },
        "chest": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 54.0},
        },
        "speech_bubble": {
            "source": "explicit.profile.humanoid",
            "point": {"x": 64.0, "y": 8.0},
        },
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "action.melee.primary": {"animation": "slash", "events": []},
    },
}


#: The black of the ninjas: a little blue in it, so its folds and its edges
#: can be seen.
GI: RGBA = (30, 32, 46, 255)
GI_DARK: RGBA = (16, 17, 27, 255)
GI_LIGHT: RGBA = (62, 68, 96, 255)
HOOD: RGBA = (26, 28, 41, 255)
HOOD_DARK: RGBA = (13, 14, 23, 255)
SLEEVE: RGBA = (36, 39, 56, 255)
SLEEVE_DARK: RGBA = (21, 23, 35, 255)
GLOVE: RGBA = (42, 44, 60, 255)
GLOVE_DARK: RGBA = (19, 20, 31, 255)
WRAP: RGBA = (50, 53, 72, 255)
WRAP_DARK: RGBA = (29, 31, 45, 255)
HAIR: RGBA = (20, 18, 26, 255)
HAIR_LIGHT: RGBA = (58, 56, 80, 255)
#: What her hood leaves open: a band of skin, and her eyes, a soft green.
SKIN: RGBA = (226, 178, 142, 255)
SKIN_SHADE: RGBA = (190, 138, 110, 255)
SKIN_DEEP: RGBA = (142, 94, 80, 255)
INK: RGBA = (30, 22, 30, 255)
EYE: RGBA = (74, 124, 82, 255)
EYE_HOT: RGBA = (255, 255, 250, 255)
EYE_WHITE: RGBA = (248, 244, 236, 255)
#: The druid in her: oak leaves, moss under her skirts, a rope of straw.
LEAF: RGBA = (104, 150, 74, 255)
LEAF_LIGHT: RGBA = (164, 200, 112, 255)
LEAF_DARK: RGBA = (58, 92, 52, 255)
MOSS: RGBA = (62, 92, 62, 255)
STRAW: RGBA = (214, 184, 122, 255)
STRAW_DARK: RGBA = (146, 112, 66, 255)
CHERRY: RGBA = (150, 88, 58, 255)
CHERRY_DARK: RGBA = (84, 46, 34, 255)
#: The white of a spirit hunter: her scarf and her talismans.
PAPER: RGBA = (240, 236, 226, 255)
PAPER_DARK: RGBA = (184, 178, 170, 255)
SCARF: RGBA = (232, 232, 238, 255)
SCARF_DARK: RGBA = (164, 166, 184, 255)
SEAL: RGBA = (196, 36, 42, 255)
CORD: RGBA = (176, 40, 46, 255)
CORD_DARK: RGBA = (110, 24, 32, 255)
ROPE: RGBA = (150, 126, 92, 255)
ROPE_DARK: RGBA = (94, 76, 54, 255)
IRON: RGBA = (110, 116, 132, 255)
IRON_LIGHT: RGBA = (176, 184, 200, 255)
STEEL: RGBA = (226, 232, 240, 255)
STEEL_DARK: RGBA = (150, 160, 180, 255)
STEEL_LIGHT: RGBA = (255, 255, 255, 255)
CUT: RGBA = (236, 242, 250, 255)
SMOKE: RGBA = (196, 198, 214, 255)
SMOKE_DARK: RGBA = (120, 122, 146, 255)

#: 165 cm, and slight.
BUILD = Build(hip_up=47.0, thigh=22.9, shin=21.3, neck=(0.6, -35.0), upper=18.4, fore=17.4, near_shoulder=(-4.4, -30.6), far_shoulder=(5.0, -30.2),
              near_hip=(-3.8, 0.0), far_hip=(3.8, 0.0), head_up=(1.0, -12.2), height=106.0, half_width=(11.5, 13.0))

X = Person(TARGET_NAME, BUILD, frame=(240, 192), ground=180.0, cx=112.0)
K = X.K
P = X.P
U = X.U
FRAME_SIZE = X.frame
#: Her blade is short and straight: the guard is ``GUARD_AT`` in front of her
#: near hand, and the end of the grip is ``BUTT`` behind it.
BLADE = 34.0
GUARD_AT = 3.0
BUTT = 8.0
TOP = -36.6


def _front(d, hb: float, hf: float) -> None:
    """The cross of her jacket, her rope of straw, and her skirts: split at
    the front, with moss green under them."""
    K.poly(d, [K.at(-2.2, TOP), K.at(0.2, TOP - 0.6), K.at(7.0, -18.6), K.at(5.0, -18.0)], GI_LIGHT)
    # The split of her skirts, and the green that shows in it.
    K.poly(d, [K.at(2.2, -8.0), K.at(4.0, -8.0), K.at(7.4 + hf, 16.0), K.at(0.6, 16.0)], MOSS)
    K.line(d, [K.at(2.2, -8.0), K.at(0.6, 16.0)], GI_LIGHT, 0.8)
    K.line(d, [K.at(4.0, -8.0), K.at(7.4 + hf, 16.0)], HOOD_DARK, 0.7)
    K.line(d, [K.at(-4.0, -7.0), K.at(-6.0 - hb * 0.5, 12.0)], GI_DARK, 0.7)
    # The rope: thick, twisted, close at her waist.
    K.poly(d, [K.at(-30.0, -15.6), K.at(30.0, -14.6), K.at(30.0, -9.8), K.at(-30.0, -10.8)], STRAW)
    for k in range(-6, 7):
        K.line(d, [K.at(k * 2.6 - 1.4, -9.8), K.at(k * 2.6 + 1.2, -15.6)], STRAW_DARK, 0.8)
    K.line(d, [K.at(-30.0, -10.6), K.at(30.0, -9.6)], OUTLINE, 0.7)
    K.line(d, [K.at(-30.0, -15.8), K.at(30.0, -14.8)], OUTLINE, 0.7)


X.torso = R.make_figure(K, ("morinu",), GI, GI_DARK, back=(6.6, 7.0, 5.4, 8.2, 11.6), front=(5.8, 8.2, 5.6, 8.4, 11.4), hem_y=11.5, top=TOP,
                        shoulders=((-4.4, -30.0), (4.6, -29.8)), shoulder_r=(4.2, 3.6), shade_from=6.2, detail=_front)

NEAR_EYE = (2.0, -1.6)
FAR_EYE = (7.0, -1.8)


def _hood_shape(d) -> None:
    # The hood is close on her head; the tail of her hair comes out at the
    # back of it.
    K.oval(d, K.at(-0.4, -2.6), 8.6, 9.3, WHITE)
    K.oval(d, K.at(2.2, 3.8), 5.6, 7.0, WHITE)
    K.oval(d, K.at(-7.6, -4.6), 3.0, 2.6, WHITE)


def _hood(d) -> None:
    # Her hair comes from under the hood over her brow.
    K.poly(d, [K.at(-3.4, -9.0), K.at(30.0, -9.0), K.at(30.0, -5.6), K.at(8.0, -5.4), K.at(6.0, -4.4), K.at(4.4, -5.6), K.at(1.4, -4.6), K.at(-0.6, -2.4),
               K.at(-1.6, 1.0), K.at(-3.4, 1.0)], HAIR)
    K.poly(d, [K.at(-30.0, -30.0), K.at(30.0, -30.0), K.at(30.0, -6.4), K.at(9.0, -6.4), K.at(3.0, -6.6), K.at(-1.4, -5.0), K.at(-2.6, -1.6), K.at(-1.6, 1.8),
               K.at(3.6, 2.6), K.at(10.0, 1.8), K.at(30.0, 1.8), K.at(30.0, 30.0), K.at(-30.0, 30.0)], HOOD)
    # The hood is one long cloth, wound: its folds go round from the slit.
    K.line(d, [K.at(9.0, -6.4), K.at(3.0, -6.6), K.at(-1.4, -5.0), K.at(-2.6, -1.6), K.at(-1.6, 1.8)], GI_LIGHT, 0.7)
    K.line(d, [K.at(-1.6, 1.8), K.at(3.6, 2.6), K.at(10.0, 1.8)], GI_LIGHT, 0.7)
    K.line(d, [K.at(8.0, -9.0), K.at(1.0, -9.4), K.at(-5.0, -6.0)], HOOD_DARK, 0.7)
    K.line(d, [K.at(-3.0, -0.4), K.at(-7.4, 0.8)], HOOD_DARK, 0.7)
    K.line(d, [K.at(-2.6, 1.4), K.at(-5.6, 5.0)], HOOD_DARK, 0.7)
    K.line(d, [K.at(0.2, 5.4), K.at(3.6, 7.0), K.at(7.4, 6.0)], HOOD_DARK, 0.6)
    # The red cord where her hair is tied, at the back of the hood.
    K.oval(d, K.at(-7.8, -4.6), 2.6, 2.2, HAIR)
    K.line(d, [K.at(-8.4, -6.8), K.at(-7.0, -2.6)], CORD, 1.3)


_head = R.make_head(K, ("morinu",), SKIN, SKIN_SHADE, HOOD_DARK, skull=(0.0, -2.4, 7.4, 8.4), jaw=(2.2, 3.6, 5.0, 6.6),
                    nose=((6.4, -0.8), (8.6, 2.6), (8.0, 3.8), (6.4, 4.2)), ear=None, shape=_hood_shape, under=_hood)


def _eyes(mode: str):
    """Her eyes: level and calm, white with a soft green iris under a dark
    upper lid, and a straight brow. Shut, each is a soft downward curve;
    struck, wide."""

    def paint(d) -> None:
        for (ex, ey), k in ((NEAR_EYE, 1.0), (FAR_EYE, 0.72)):
            up = 0.6 if mode == "wide" else 0.0
            K.line(d, [K.at(ex - 2.0 * k, ey - 2.7 - up), K.at(ex + 0.4 * k, ey - 3.2 - up), K.at(ex + 2.2 * k, ey - 2.6 - up)], INK, 0.7)
            if mode in ("closed", "wince", "happy"):
                K.line(d, [K.at(ex - 2.1 * k, ey - 0.2), K.at(ex, ey + 0.8), K.at(ex + 2.1 * k, ey - 0.1)], INK, 0.9)
                continue
            tall = 1.9 if mode == "wide" else 1.5
            K.oval(d, K.at(ex, ey), 2.1 * k, tall, EYE_WHITE)
            K.oval(d, K.at(ex + 0.4 * k, ey), 1.25 * k, tall * 0.92, EYE)
            K.oval(d, K.at(ex + 0.5 * k, ey), 0.65 * k, tall * 0.5, INK)
            K.oval(d, K.at(ex + 0.1 * k, ey - 0.5), 0.35 * k, 0.35, EYE_HOT)
            K.line(d, [K.at(ex - 2.5 * k, ey + 0.1), K.at(ex - 1.2 * k, ey - tall * 0.85), K.at(ex + 0.8 * k, ey - tall), K.at(ex + 2.2 * k, ey - tall * 0.4)], INK, 0.9)

    return K.piece(("morinu_eyes", mode), paint)


X.head_layers = lambda pose: [(_head(), "head"), (_eyes(str(pose["eyes"])), "eyes")]
X.neck = R.make_neck(K, HOOD_DARK, 5.2)
X.upper_arm = lambda near: [(0.0, 1.0, 8.2, 8.0, SLEEVE if near else SLEEVE_DARK)]
# Her sleeve is loose to the elbow; a guard of iron over a wrap is on her
# forearm.
X.forearm = lambda near: [(0.0, 0.42, 8.2, 7.2, SLEEVE if near else SLEEVE_DARK), (0.36, 1.0, 6.4, 5.2, IRON if near else WRAP)]
# Full in the thigh, gathered under the knee, and bound in pale cloth to the
# ankle.
X.thigh = lambda near: [(0.0, 1.0, 10.4, 10.6, GI if near else GI_DARK)]
X.shin = lambda near: [(0.32, 1.0, 7.0, 5.0, SCARF_DARK if near else SMOKE_DARK), (0.0, 0.36, 10.6, 9.2, GI if near else GI_DARK)]
X.hand = R.make_hand(K, GLOVE, GLOVE_DARK, GLOVE_DARK, size=0.92)
X.shoe = R.make_shoe(K, HOOD, HOOD_DARK, BUILD.ankle_up, long=0.92, sole=HOOD_DARK)


def _scarf_wrap():
    """The white scarf, wound twice and loose about her neck."""

    def shape(d) -> None:
        K.poly(d, [K.at(-6.4, -4.0), K.at(0.0, -5.4), K.at(6.6, -4.2), K.at(8.6, -0.6), K.at(7.2, 3.6), K.at(2.4, 6.4), K.at(-3.6, 5.4), K.at(-8.4, 2.4), K.at(-8.8, -1.6)], WHITE)

    def detail(d) -> None:
        K.line(d, [K.at(-7.6, -1.8), K.at(-1.0, 1.0), K.at(7.8, -1.8)], SCARF_DARK, 0.8)
        K.line(d, [K.at(-7.0, 1.6), K.at(0.0, 4.0), K.at(6.8, 1.2)], SCARF_DARK, 0.7)

    return K.solid(("morinu_scarf",), shape, SCARF, detail, outline=1.1, rim=0.25, shade=0.3, shade_colour=SCARF_DARK)


X.collar = _scarf_wrap

#: Where each row sends the ends of her scarf and the tail of her hair, and
#: how much they wave: 90 hangs, 180 is out behind her, 270 is up.
FLOW = {"cast": (150.0, 7.0), "dash": (188.0, 6.0), "jump": (128.0, 6.0), "fall": (236.0, 8.0), "slash": (166.0, 8.0), "slash_up": (120.0, 9.0), "cleave": (210.0, 9.0),
        "hang": (112.0, 10.0), "hit": (30.0, 6.0), "blink_in": (204.0, 8.0), "blink_out": (136.0, 6.0)}


def _flow(ctx):
    heading, wave = FLOW.get(ctx.anim, (132.0, 4.0))
    if ctx.anim == "death":
        heading, wave = (lerp_(132.0, 176.0, ctx.u), 2.0)
    return heading, wave


def _tails(ctx) -> List[Stamp]:
    """The two ends of her scarf, from the back of her neck: long, and out
    behind her when she goes."""
    a = math.radians(ctx.lean)
    root = (ctx.neck[0] - 6.0 * math.cos(a) + 1.4 * math.sin(a), ctx.neck[1] - 6.0 * math.sin(a) - 1.4 * math.cos(a))
    at = pin(root)
    heading, wave = _flow(ctx)
    phase = ctx.phase if ctx.anim in ("idle", "fall", "dash", "hang") else math.tau * ctx.u
    chains = [R.chain((root[0] - at[0], root[1] - at[1] + dy), 9 - 3 * k, 5.0, heading + spread, wave=wave * 2.4, curl=-3.0, phase=phase, lead=lead)
              for k, (dy, spread, lead) in enumerate(((0.0, 0.0, 0.0), (1.4, 20.0, 1.8)))]
    return [(R.ribbon(K, ("morinu_tails",), chains, 5.6, SCARF, SCARF_DARK, taper=0.6), at, "scarf_tails", 0.0)]


def _hair(ctx) -> List[Stamp]:
    """The tail of her hair, from the back of her hood: it hangs in the world."""
    a = math.radians(ctx.turn)
    root = (ctx.head[0] - 7.6 * math.cos(a) + 4.6 * math.sin(a), ctx.head[1] - 7.6 * math.sin(a) - 4.6 * math.cos(a))
    at = pin(root)
    heading, wave = _flow(ctx)
    heading = lerp_(heading, 100.0, 0.25)
    chains = [R.chain((root[0] - at[0], root[1] - at[1]), 8, 4.4, heading, wave=wave * 0.8, curl=-3.0, phase=ctx.phase + 0.6)]
    return [(R.ribbon(K, ("morinu_hair",), chains, 6.0, HAIR, HAIR_LIGHT, taper=0.2), at, "hair", 0.0)]


#: An oak leaf along +x, 1 long: how wide it is on the way (its lobes).
LOBES = ((0.0, 0.05), (0.14, 0.12), (0.26, 0.3), (0.38, 0.18), (0.52, 0.38), (0.64, 0.22), (0.78, 0.3), (0.9, 0.16), (1.0, 0.0))


def _leaf(long: float, alpha: int = 255, flat: float = 1.0):
    """One oak leaf along +x from its stalk. ``flat``: how much of its width
    shows, as it turns over in the air."""
    pts = [(u * long, w * long * flat) for u, w in LOBES] + [(u * long, -w * long * flat) for u, w in LOBES[::-1]]

    def paint(d) -> None:
        K.line(d, [K.at(-long * 0.22, 0.0), K.at(0.0, 0.0)], LEAF_DARK[:3] + (alpha,), 0.8)
        K.poly(d, [K.at(*q) for q in pts], LEAF[:3] + (alpha,), OUTLINE[:3] + (alpha,), 0.7)
        K.line(d, [K.at(0.0, 0.0), K.at(long * 0.86, 0.0)], LEAF_LIGHT[:3] + (alpha,), 0.7)

    return K.piece(("morinu_leaf", long, alpha, flat), paint)


def _hair_leaf(ctx) -> List[Stamp]:
    """One oak leaf, tucked in the cord where her hair is tied."""
    a = math.radians(ctx.turn)
    at = (ctx.head[0] - 8.0 * math.cos(a) + 5.0 * math.sin(a), ctx.head[1] - 8.0 * math.sin(a) - 5.0 * math.cos(a))
    return [(_leaf(9.0), at, "leaf", ctx.turn - 152.0)]


X.layers["back"].append(_tails)
X.layers["back"].append(_hair)
X.layers["front"].append(_hair_leaf)

# ---- What she carries ------------------------------------------------------


def _ofuda(spread: int):
    """Two paper talismans from one knot: long white slips, each with a red
    seal, fanned by ``spread`` degrees. They are one piece: drawn apart, the
    small slips over each other did not replay."""
    slips = [(-3.0, spread, 10.0), (2.6, -spread * 0.6, 14.0)]

    def slip(dx: float, a: float):
        r = math.radians(a)
        c, s_ = math.cos(r), math.sin(r)
        return lambda x, y: K.at(dx + x * c - y * s_, x * s_ + y * c)

    def shape(d) -> None:
        for dx, a, long in slips:
            at = slip(dx, a)
            K.poly(d, [at(-2.0, 0.0), at(2.0, 0.0), at(2.0, long), at(-2.0, long)], WHITE)

    def detail(d) -> None:
        for dx, a, long in slips:
            at = slip(dx, a)
            K.line(d, [at(-2.0, 0.0), at(-2.0, long)], PAPER_DARK, 0.5)
            K.line(d, [at(0.0, 2.4), at(0.0, long - 5.4)], SEAL, 0.9)
            K.oval(d, at(0.0, long - 2.8), 1.2, 1.2, SEAL)

    return K.solid(("morinu_ofuda", spread), shape, PAPER, detail, outline=0.8, rim=0.0, shade=0.0, shade_colour=PAPER_DARK)


def _toggle_part():
    """The toggle of her talismans: an acorn of cherry wood."""

    def shape(d) -> None:
        K.oval(d, K.at(0.0, 0.8), 2.0, 2.6, WHITE)
        K.oval(d, K.at(0.0, -1.0), 2.5, 1.5, WHITE)

    def detail(d) -> None:
        K.oval(d, K.at(0.0, -1.0), 2.5, 1.4, CHERRY_DARK)

    return K.solid(("morinu_toggle",), shape, CHERRY, detail, outline=0.7, rim=0.2, shade=0.2, shade_colour=CHERRY_DARK)


def _talismans(ctx) -> List[Stamp]:
    """The talismans from her sash at her near hip: they swing out behind
    her as her scarf does, and fan as they swing."""
    heading, _wave = _flow(ctx)
    swing = max(-50.0, min(50.0, (heading - 100.0) * 0.45))
    spread = int(round(6.0 + abs(swing) * 0.2))
    return [(_ofuda(spread), ctx.trunk(-4.6, -10.6), "ofuda", ctx.lean + swing + 3.0 * math.sin(ctx.phase)),
            (_toggle_part(), ctx.trunk(-4.6, -10.6), "toggle", ctx.lean)]


def _coil_part():
    """The coil of her line, with its iron hook, along +x from where it hangs."""

    def shape(d) -> None:
        K.oval(d, K.at(4.6, 0.0), 5.4, 4.2, WHITE)
        K.poly(d, [K.at(9.0, -1.4), K.at(13.6, -3.0), K.at(15.0, 0.6), K.at(11.0, 2.0)], WHITE)

    def detail(d) -> None:
        for r in (4.6, 3.4, 2.2):
            K.oval(d, K.at(4.6, 0.0), r + 0.6, r, None, ROPE_DARK, 0.6)  # type: ignore[arg-type]
        K.line(d, [K.at(9.6, -0.4), K.at(13.6, -2.2)], IRON, 1.2)
        K.line(d, [K.at(13.6, -2.2), K.at(14.4, 0.2), K.at(12.8, 1.2)], IRON_LIGHT, 0.8)

    return K.solid(("morinu_coil",), shape, ROPE, detail, outline=1.0, rim=0.0, shade=0.2, shade_colour=ROPE_DARK)


def _coil(ctx) -> List[Stamp]:
    # At her far hip. While she hangs, her line is out and the coil is gone.
    if ctx.anim == "hang":
        return []
    return [(_coil_part(), ctx.trunk(5.0, -8.6), "coil", 70.0 + ctx.lean)]


def _claws_part():
    """The iron claws on the back of her far hand (tekko-kagi), along +x from
    her wrist: a band, and three hooks past her fingers."""
    hooks = ((-3.2, -5.6, -2.4), (-0.6, -1.6, 1.4), (2.0, 2.4, 5.2))

    def paint(d) -> None:
        for width, colour in ((3.0, OUTLINE), (1.7, IRON_LIGHT)):
            for y0, y1, y2 in hooks:
                K.stroke(d, [K.at(1.0, y0), K.at(9.0, y1)], colour, width)
                K.stroke(d, [K.at(9.0, y1), K.at(14.6, y2)], colour, width * 0.8)

    return K.piece(("morinu_claws",), paint)


def _claws(ctx) -> List[Stamp]:
    return [(_claws_part(), ctx.far_grip.at, "claws", ctx.far_grip.degrees)]


X.layers["back"].append(_claws)
X.layers["back"].append(_coil)
X.layers["over_torso"].append(_talismans)


def _blade(long: float = BLADE):
    """Her blade along +x from her near hand: a short straight edge, a square
    guard, a grip in red cord. ``long``: the blade as long as a view of the
    round makes it."""
    g = GUARD_AT
    BLADE = long

    def shape(d) -> None:
        K.rrect(d, K.home[0] - BUTT, K.home[1] - 1.4, K.home[0] + g, K.home[1] + 1.4, 0.8, WHITE)
        K.rrect(d, K.home[0] + g - 1.2, K.home[1] - 3.0, K.home[0] + g + 1.0, K.home[1] + 3.0, 0.4, WHITE)
        K.poly(d, [K.at(g, -1.4), K.at(g + BLADE - 4.0, -1.4), K.at(g + BLADE, 0.2), K.at(g + BLADE - 4.0, 1.6), K.at(g, 1.6)], WHITE)

    def detail(d) -> None:
        K.rrect(d, K.home[0] - BUTT, K.home[1] - 2.0, K.home[0] + g, K.home[1] + 2.0, 0.0, CORD_DARK)
        for k in range(4):
            x = -BUTT + 1.2 + k * 2.2
            K.line(d, [K.at(x, -1.8), K.at(x + 1.4, 1.8)], CORD, 0.6)
        K.rrect(d, K.home[0] + g - 1.2, K.home[1] - 3.0, K.home[0] + g + 1.0, K.home[1] + 3.0, 0.0, IRON)
        K.poly(d, [K.at(g + 1.0, -1.4), K.at(g + BLADE - 4.0, -1.4), K.at(g + BLADE, 0.2), K.at(g + BLADE - 4.0, 1.6), K.at(g + 1.0, 1.6)], STEEL)
        K.line(d, [K.at(g + 1.4, 0.9), K.at(g + BLADE - 3.0, 0.9)], STEEL_LIGHT, 0.6)
        K.line(d, [K.at(g + 1.4, -0.9), K.at(g + BLADE - 4.0, -0.9)], STEEL_DARK, 0.5)

    return K.solid(("morinu_blade",) + (() if long == globals()["BLADE"] else (round(long, 1),)), shape, STEEL, detail, outline=1.0, rim=0.0, shade=0.0,
                   shade_colour=STEEL_DARK)


def _held(ctx) -> List[Stamp]:
    """The blade in her near hand, at the turn the pose says (``blade``: 0 is
    forward, -90 is up). It is in front of her arm, and her hand is round it.
    When she is down it lies by her."""
    hand, elbow = ctx.hand, ctx.elbow
    if float(ctx.pose["held"]) < 0.5:
        lie = (X.cx + 46.0, ctx.ground - 2.4)
        t = min(1.0, max(0.0, (ctx.u - 0.12) / 0.3)) if ctx.anim == "death" else 1.0
        up = 16.0 * math.sin(math.pi * t)
        at = (lerp_(hand[0], lie[0], t), lerp_(hand[1], lie[1], t) - up)
        return [(_blade(), at, "blade", lerp_(float(ctx.pose["blade"]) - 360.0, 4.0, t) if t < 1.0 else 4.0)]
    return [(_blade(), hand, "blade", float(ctx.pose["blade"])),
            (X.hand(str(ctx.pose["nh"]), True), hand, "near_hand_on_blade", math.degrees(math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])))]


X.layers["front"].append(_held)

# ---- How she holds herself -------------------------------------------------

#: Her guard: the blade in her near hand, low in front of her, its point
#: forward; her far hand open in front of her chest.
HAND = (13.0, 13.0)
POINT = -16.0
X.set_rest(lean=6.0, hip=(0.0, 2.0), na=HAND, nh="fist", fa=(9.0, 4.0), fh="flat", nf=(-9.0, 0.0, 0.0), ff=(9.0, 0.0, 0.0), brows=-1.0, blade=POINT,
           held=1.0)


@X.row
def idle(i: int, n: int):
    _, s, c = loop(i, n)
    return P(na=(HAND[0], HAND[1] + 0.5 * s), blade=POINT + 1.5 * s, hip=(0.0, 2.0 + 0.4 * s), head=(0.0, 0.2 * s, 0.6 * c),
             eyes="closed" if i == n - 2 else "open")


@X.row
def jump(i: int, n: int):
    wind = P(hip=(-1.0, 10.0), lean=14.0, na=(-10.0, 14.0), fa=(-6.0, 15.0), nf=(-7.0, 0.0, 0.0), ff=(8.0, 0.0, 0.0), blade=150.0)
    rise = P(hip=(0.0, -2.0), lean=6.0, head=(0.0, 0.0, -8.0), na=(-12.0, 12.0), fa=(10.0, 4.0), nf=(-6.0, -1.0, 34.0), ff=(6.0, -10.0, 12.0), blade=140.0,
             hem=(1.0, 1.0))
    apex = P(hip=(0.0, -2.0), lean=2.0, head=(0.0, 0.0, -3.0), na=(-9.0, 4.0), fa=(13.0, 2.0), nf=(-5.0, -9.0, 22.0), ff=(8.0, -13.0, 4.0), blade=200.0,
             hem=(3.0, 3.0))
    return X.keys(shot(i, n), [(0.0, wind), (0.3, rise), (0.6, rise), (1.0, apex)])


@X.row
def fall(i: int, n: int):
    _, s, c = loop(i, n)
    return P(hip=(0.0, -3.0), lean=-4.0, head=(0.0, 0.0, 6.0), na=(-6.0 + 1.0 * s, -4.0 - 1.0 * c), fa=(13.0 - 1.5 * s, 2.0 + 1.5 * c),
             nf=(-8.0, -3.0 + 1.5 * s, 28.0), ff=(7.0, -9.0 - 1.5 * s, 8.0), blade=226.0 + 3.0 * s, hem=(5.0, 5.0))


@X.row
def dash(i: int, n: int):
    # She goes at it flat out, the blade back along her near arm, her knees up.
    _, s, _c = loop(i, n)
    return P(hip=(4.0, -2.0 + 0.6 * s), lean=34.0, head=(1.0, 0.0, -24.0), na=(-14.0, 10.0), fa=(-10.0, 12.0), fh="flat", nf=(-18.0, -6.0 - s, 40.0),
             ff=(8.0, -14.0, 30.0), blade=176.0, hem=(7.0, 0.0))


#: The cut is wound: the blade back over her far shoulder.
WOUND = P(hip=(-2.0, 1.0), lean=-8.0, head=(0.0, 0.0, -4.0), na=(-2.0, -8.0), nab=-1.0, fa=(13.0, 6.0), fh="flat", nf=(-9.0, -2.0, 10.0), ff=(8.0, -6.0, 0.0),
          blade=-150.0, eyes="wide")
#: The cut is through: her near arm out in front, the point forward and down.
THROUGH = P(hip=(4.0, 3.0), lean=22.0, head=(1.0, 0.4, -10.0), na=(24.0, 8.0), fa=(-8.0, 10.0), fh="flat", nf=(-14.0, -3.0, 18.0), ff=(12.0, -4.0, 0.0),
            blade=22.0, hem=(5.0, 1.0))
#: Low behind her, for a cut that goes up.
LOW_BACK = P(hip=(-1.0, 5.0), lean=16.0, head=(0.0, 0.0, -8.0), na=(-12.0, 20.0), fa=(10.0, 8.0), fh="flat", nf=(-10.0, -2.0, 16.0), ff=(9.0, -4.0, 0.0),
             blade=150.0)
#: Up through it: the arm high in front, the point up.
HIGH = P(hip=(1.0, -5.0), lean=-10.0, head=(0.0, 0.0, -16.0), na=(14.0, -22.0), fa=(-6.0, 12.0), fh="flat", nf=(-6.0, -6.0, 30.0), ff=(6.0, -14.0, 10.0),
         blade=-70.0, eyes="wide", hem=(2.0, 4.0))
#: Two hands over her head, for the cut that comes down.
OVER = P(hip=(-1.0, -4.0), lean=-14.0, head=(0.0, 0.0, -10.0), na=(-1.0, -24.0), fa=(-4.0, -22.0), fh="fist", nf=(-8.0, -8.0, 24.0), ff=(7.0, -16.0, 8.0),
         blade=-120.0, eyes="wide", hem=(3.0, 5.0))
#: Down on it: the blade out and down, all of her behind it.
DOWN = P(hip=(5.0, 4.0), lean=34.0, head=(1.0, 0.6, -6.0), na=(20.0, 18.0), fa=(14.0, 16.0), fh="fist", nf=(-16.0, -4.0, 26.0), ff=(12.0, -2.0, 0.0),
         blade=58.0, hem=(6.0, 1.0))


@X.row
def slash(i: int, n: int):
    # The first cut: over her far shoulder and through, forward.
    return X.keys(shot(i, n), [(0.0, X.full(P())), (0.25, WOUND), (0.35, WOUND), (0.5, THROUGH), (0.85, THROUGH), (1.0, THROUGH)])


@X.row
def slash_up(i: int, n: int):
    # The second: from low behind her up through it.
    return X.keys(shot(i, n), [(0.0, THROUGH), (0.25, LOW_BACK), (0.35, LOW_BACK), (0.5, HIGH), (1.0, HIGH)])


@X.row
def cleave(i: int, n: int):
    # The last: both hands, from over her head down on it, and it stays.
    return X.keys(shot(i, n), [(0.0, HIGH), (0.3, OVER), (0.42, OVER), (0.56, DOWN), (1.0, DOWN)])


@X.row
def hang(i: int, n: int):
    # She holds her line over her head in her far hand and goes up it, the
    # blade back in her near hand and her knees up.
    _, s, c = loop(i, n)
    return P(hip=(0.0, -6.0), lean=-4.0 + 2.0 * s, head=(0.0, 0.0, -18.0), fa=(1.0, -27.0), fh="fist", na=(6.0, 8.0 + s), blade=118.0 + 4.0 * c,
             nf=(-6.0, -10.0 + 1.5 * s, 34.0), ff=(6.0, -15.0 - 1.5 * s, 14.0), hem=(2.0, 5.0))


@X.row
def hit(i: int, n: int):
    struck = dict(X.full(R.STRUCK), lean=-18.0, hip=(-4.0, 3.0), na=(12.0, 8.0), fa=(15.0, -2.0), nh="fist", fh="open", blade=-60.0, held=1.0, eyes="wince")
    return X.keys(shot(i, n), [(0.0, P(lean=-3.0, eyes="wide")), (0.3, struck), (0.65, struck), (1.0, X.full(P()))])


@X.row
def death(i: int, n: int):
    back = dict(X.full(R.STRUCK), lean=-18.0, na=(12.0, 8.0), nh="open", blade=-50.0, held=1.0, eyes="wince")
    sat = dict(X.full(R.SAT), held=0.0, eyes="closed")
    down = dict(X.full(R.SUPINE), held=0.0, eyes="closed")
    return X.keys(shot(i, n), [(0.0, back), (0.2, dict(back, lean=-26.0, held=0.0)), (0.5, sat), (0.75, down), (1.0, down)])


#: The sign: her far hand in front of her chest with two fingers up.
SIGN = P(hip=(0.0, 4.0), lean=3.0, head=(0.0, 0.4, 4.0), na=(-3.0, 21.0), fa=(6.0, 2.0), fh="point", nf=(-8.0, 0.0, 0.0), ff=(8.0, 0.0, 0.0), blade=150.0,
         eyes="closed")
#: She comes in low, a knee up, the blade behind her.
LOW = P(hip=(0.0, 14.0), lean=26.0, head=(1.0, 0.6, -14.0), na=(-12.0, 13.0), fa=(12.0, 18.0), fh="flat", nf=(-9.0, 0.0, 14.0), ff=(10.0, 0.0, 0.0),
        blade=172.0, hem=(3.0, 2.0))


#: Her spell: the seal at her face, eyes shut, the blade down at her side;
#: then her far arm flung out at it, and the talismans go.
SEAL_UP = P(hip=(0.0, 3.0), lean=-2.0, head=(0.0, 0.2, 6.0), na=(4.0, 18.0), fa=(7.0, -6.0), fh="point", nf=(-9.0, 0.0, 0.0), ff=(9.0, 0.0, 0.0),
            blade=100.0, eyes="closed")
THROW = P(hip=(3.0, 3.0), lean=16.0, head=(1.0, 0.2, -6.0), na=(-6.0, 16.0), fa=(25.0, -3.0), fh="flat", nf=(-12.0, 0.0, 0.0), ff=(10.0, 0.0, 0.0),
          blade=150.0, eyes="wide", hem=(3.0, 1.0))


@X.row
def cast(i: int, n: int):
    _, s, _c = loop(i, n)
    pose = X.keys(shot(i, n), [(0.0, X.full(P())), (0.2, SEAL_UP), (0.42, dict(SEAL_UP, head=(0.0, 0.4, 8.0))), (0.5, THROW), (0.8, THROW),
                               (1.0, dict(THROW, lean=8.0, fa=(18.0, 2.0), eyes="open"))])
    return dict(pose, hip=(pose["hip"][0], pose["hip"][1] + 0.4 * s))


#: Her great seal (Jon, 2026-11-11: she "should come and cast a bigger
#: talisman spell" on the Inugami at its last stand): the blade held up
#: before her face and the sign at it, her eyes shut; her seal opens round
#: her with its talismans; her arms go up; and she throws them all.
GREAT_GATHER = P(hip=(0.0, 4.0), lean=0.0, head=(0.0, 0.4, 6.0), na=(8.0, 10.0), nh="fist", fa=(6.0, -4.0), fh="point", nf=(-11.0, 0.0, 0.0),
                 ff=(10.0, 0.0, 0.0), blade=-90.0, eyes="closed", hem=(1.0, 1.0))
GREAT_RAISE = P(hip=(0.0, 1.0), lean=-8.0, head=(0.0, 0.0, -14.0), na=(10.0, -8.0), nh="fist", fa=(4.0, -27.0), fh="flat", nf=(-11.0, 0.0, 0.0),
                ff=(10.0, 0.0, 0.0), blade=-100.0, eyes="wide", hem=(2.0, 3.0))
GREAT_THRUST = P(hip=(4.0, 4.0), lean=18.0, head=(1.0, 0.2, -6.0), na=(-6.0, 14.0), nh="fist", fa=(26.0, -6.0), fh="flat", nf=(-14.0, 0.0, 0.0),
                 ff=(12.0, 0.0, 0.0), blade=160.0, eyes="wide", hem=(4.0, 1.0))


@X.row
def great_seal(i: int, n: int):
    _, s, _c = loop(i, n)
    pose = X.keys(shot(i, n), [(0.0, X.full(P())), (0.16, GREAT_GATHER), (0.42, dict(GREAT_GATHER, head=(0.0, 0.6, 9.0))), (0.54, GREAT_RAISE),
                               (0.64, dict(GREAT_RAISE, lean=-10.0)), (0.72, GREAT_THRUST), (0.88, GREAT_THRUST),
                               (1.0, dict(GREAT_THRUST, lean=10.0, fa=(20.0, 0.0), eyes="open"))])
    return dict(pose, hip=(pose["hip"][0], pose["hip"][1] + 0.4 * s))


@X.row
def blink_out(i: int, n: int):
    ready = X.full(P())
    return X.keys(shot(i, n), [(0.0, ready), (0.4, SIGN), (0.75, dict(SIGN, eyes="open")), (1.0, dict(SIGN, hip=(0.0, 7.0), lean=8.0, eyes="open"))])


@X.row
def blink_in(i: int, n: int):
    return X.keys(shot(i, n), [(0.0, LOW), (0.35, LOW), (1.0, X.full(P()))])


X.rows = [("idle", 8, 120), ("jump", 6, 95), ("fall", 6, 95), ("dash", 4, 60), ("slash", 8, 40), ("slash_up", 8, 40), ("cleave", 9, 46), ("hang", 8, 90),
          ("hit", 5, 90), ("death", 8, 110), ("blink_out", 6, 62), ("blink_in", 6, 62), ("cast", 16, 75), ("great_seal", 16, 80)]

# ---- What the blade does, and her smoke --------------------------------------

#: How many oak leaves are in her smoke.
LEAVES = 9

#: The rows that cut.
CUTS = ("slash", "slash_up", "cleave")


def _trail(ctx):
    """The line of the cut: where the blade went from the last frame to this
    one, thin where it started and bright at the blade. It is light and not a
    thing: it has no outline. Nothing is in front of the blade, and a blade
    that does not move leaves nothing."""
    before = X.full(X.poses[ctx.anim](ctx.i - 1, ctx.n))
    now = ctx.pose
    a0, a1 = float(before["blade"]), float(now["blade"])
    if abs(a1 - a0) < 20.0:
        return None
    a0 = max(a0, a1 - 90.0) if a1 > a0 else min(a0, a1 + 90.0)
    dx = (float(before["na"][0]) - float(now["na"][0])) * U * 0.6
    dy = (float(before["na"][1]) - float(now["na"][1])) * U * 0.6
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

    return K.aligned(("morinu_cut", pts), paint)


def _smoke(radius: float, alpha: int):
    def paint(d) -> None:
        K.oval(d, K.at(0.0, 0.0), radius, radius * 0.8, SMOKE_DARK[:3] + (int(alpha * 0.7),))
        K.oval(d, K.at(-radius * 0.2, -radius * 0.2), radius * 0.7, radius * 0.56, SMOKE[:3] + (alpha,))

    return K.piece(("morinu_smoke", round(radius, 1), alpha), paint)


def _slip(glow: int):
    """One talisman: a white slip with its red seal; charged (``glow`` over
    128), its edge is red. Along +y."""

    def shape(d) -> None:
        edge = SEAL if glow > 128 else OUTLINE
        K.poly(d, [K.at(-1.8, 0.0), K.at(1.8, 0.0), K.at(1.8, 9.0), K.at(-1.8, 9.0)], PAPER, edge, 0.6)
        K.line(d, [K.at(0.0, 1.4), K.at(0.0, 4.4)], SEAL, 0.8)
        K.oval(d, K.at(0.0, 6.2), 0.9, 0.9, SEAL)

    return K.piece(("morinu_slip", glow), shape)


def _great_slip(glow: int):
    """One talisman of her great seal: as ``_slip``, larger, in its white
    light. Along +y."""

    def shape(d) -> None:
        edge = SEAL if glow > 128 else OUTLINE
        K.oval(d, K.at(0.0, 6.5), 5.0, 9.0, PAPER[:3] + (glow // 4,))
        K.poly(d, [K.at(-2.6, 0.0), K.at(2.6, 0.0), K.at(2.6, 13.0), K.at(-2.6, 13.0)], PAPER, edge, 0.7)
        K.poly(d, [K.at(-2.0, 0.6), K.at(2.0, 0.6), K.at(2.0, 2.6), K.at(-2.0, 2.6)], SEAL)
        K.line(d, [K.at(0.0, 3.8), K.at(0.0, 8.4)], OUTLINE, 0.8)
        K.line(d, [K.at(-1.2, 5.2), K.at(1.2, 5.0)], OUTLINE, 0.6)
        K.oval(d, K.at(0.0, 10.4), 1.2, 1.2, SEAL)

    return K.piece(("morinu_great_slip", glow), shape)


#: Her talismans in the seal: a fan over her far hand. Five of them.
SPELL_SLIPS = 5


def _spell(ctx) -> List[Stamp]:
    """Her talismans: they fan out of her far hand in the seal and glow, and
    at the throw they fly out ahead of her (the game carries them on to the
    head)."""
    u, hand = ctx.u, ctx.far_hand
    out: List[Stamp] = []
    if 0.12 <= u < 0.5:
        f = min(1.0, (u - 0.12) / 0.2)
        glow = int(255 * min(1.0, max(0.0, (u - 0.25) / 0.2)))
        for k in range(SPELL_SLIPS):
            a = -90.0 + (k - (SPELL_SLIPS - 1) / 2.0) * 26.0 * f
            r = 5.0 + 9.0 * f
            at = (hand[0] + r * math.cos(math.radians(a)), hand[1] + r * math.sin(math.radians(a)))
            out.append((_slip(glow), pin(at), f"spell_{k}", a - 90.0))
    elif 0.5 <= u < 0.7:
        t = (u - 0.5) / 0.2
        for k in range(SPELL_SLIPS):
            spread = (k - (SPELL_SLIPS - 1) / 2.0) * 7.0 * (1.0 - 0.5 * t)
            at = (hand[0] + 8.0 + 34.0 * t + 3.0 * k * t, hand[1] + spread - 4.0 * math.sin(math.pi * t))
            out.append((_slip(220), pin(at), f"spell_{k}", -90.0 + spread * 2.0))
    return out


#: Her great seal: how many talismans it holds, and how far round her its
#: ring is at its full size (frame pixels).
GREAT_SLIPS = 10
GREAT_RING = 50.0


def _great_ring(radius: float, spin: float, alpha: int):
    """Her seal, about ``home``: a ring of vermilion with a ring in it, the
    brushed strokes of the seal between them, and the white light of it."""
    radius, spin, alpha = round(radius / 2.0) * 2.0, round(spin / 6.0) * 6.0, int(round(alpha / 16.0) * 16)

    def ring(d, r: float, colour: RGBA, width: float) -> None:
        pts = [K.at(r * math.cos(math.tau * k / 48), r * math.sin(math.tau * k / 48)) for k in range(49)]
        K.line(d, pts, colour, width)

    def paint(d) -> None:
        for k, grow in enumerate((1.14, 1.06, 1.0)):
            K.oval(d, K.at(0.0, 0.0), radius * grow, radius * grow, (255, 250, 236) + (alpha // (8 - 2 * k),))
        ring(d, radius, SEAL[:3] + (alpha,), 2.4)
        ring(d, radius * 0.8, CORD_DARK[:3] + (alpha,), 1.0)
        for k in range(12):
            a = math.radians(spin) + math.tau * k / 12
            r0, r1 = radius * 0.84, radius * 0.96
            K.line(d, [K.at(r0 * math.cos(a), r0 * math.sin(a)), K.at(r1 * math.cos(a + 0.1), r1 * math.sin(a + 0.1))], OUTLINE[:3] + (alpha,), 1.1)
        # The seal's mark in the middle of it: a square turned on its corner
        # in a circle.
        q = radius * 0.34
        a = math.radians(-spin * 0.5)
        K.line(d, [K.at(q * math.cos(a + math.tau * k / 4), q * math.sin(a + math.tau * k / 4)) for k in range(5)], SEAL[:3] + (alpha // 2,), 1.0)
        ring(d, q * 0.7, SEAL[:3] + (alpha // 2,), 0.8)

    return K.piece(("morinu_great_ring", radius, spin, alpha), paint)


def _great_centre(ctx) -> Point:
    return ctx.trunk(0.0, -20.0)


def _great_back(ctx) -> List[Stamp]:
    """Behind her, while she casts her great seal: the seal opens round her
    and its talismans catch on it one by one and go round with it, until she
    throws them."""
    if ctx.anim != "great_seal":
        return []
    u = ctx.u
    grow = smoothstep((u - 0.06) / 0.3)
    gone = smoothstep((u - 0.7) / 0.16)
    if grow <= 0.0 or gone >= 1.0:
        return []
    centre = _great_centre(ctx)
    spin = 400.0 * u
    radius = GREAT_RING * grow * (1.0 + 0.12 * smoothstep((u - 0.5) / 0.14))
    out: List[Stamp] = [(_great_ring(radius, spin, int(255 * (1.0 - gone))), centre, "great_ring", 0.0)]
    if u < 0.66:
        for k in range(GREAT_SLIPS):
            if u < 0.1 + 0.025 * k:
                continue
            a = math.radians(spin * 0.6) + math.tau * k / GREAT_SLIPS
            r = radius + 6.0
            at = (centre[0] + r * math.cos(a), centre[1] + r * math.sin(a))
            # Each points out from her, its seal end out; charged, red-edged.
            out.append((_great_slip(220 if u > 0.4 else 100), pin(at), f"great_slip_{k}", math.degrees(a) - 90.0))
    return out


def _great_throw(ctx) -> List[Stamp]:
    """Her talismans go: from the ring, all of them, out ahead of her (the
    game carries them on to the head)."""
    u = ctx.u
    if not 0.66 <= u < 0.9:
        return []
    t = (u - 0.66) / 0.24
    centre = _great_centre(ctx)
    out: List[Stamp] = []
    if t < 0.3:
        out.append((R.burst(K, 30.0 + 40.0 * t, PAPER, SEAL, 12), centre, "great_flash", 0.0))
    for k in range(GREAT_SLIPS):
        a = math.tau * k / GREAT_SLIPS
        start = (centre[0] + (GREAT_RING + 9.0) * math.cos(a), centre[1] + (GREAT_RING + 9.0) * math.sin(a))
        lag = 0.05 * (k % 4)
        f = smoothstep((t - lag) / (1.0 - lag))
        end = (X.frame[0] + 30.0, centre[1] - 6.0 + 4.0 * (k - GREAT_SLIPS / 2.0))
        at = (lerp_(start[0], end[0], f), lerp_(start[1], end[1], f) - 18.0 * math.sin(math.pi * f) * math.sin(a))
        if at[0] > X.frame[0] - 4.0:
            continue
        out.append((_great_slip(220), pin(at), f"great_throw_{k}", lerp_(math.degrees(a) - 90.0, -90.0, f)))
    return out


#: The light the spirit of the bear is made of.
SPIRIT: RGBA = (206, 236, 214, 255)
SPIRIT_DEEP: RGBA = (74, 128, 104, 255)
SPIRIT_HOT: RGBA = (252, 255, 246, 255)


def _bear_spirit(reach: float, roar: float, alpha: int):
    """The moon bear, reared up behind her, from the middle of its chest: all
    light. ``reach`` 0 to 1: its paws from its sides to over its head.
    ``roar`` 0 to 1: its jaws. The crescent on it is the brightest thing."""
    reach, roar, alpha = round(reach * 6) / 6.0, round(roar * 3) / 3.0, int(round(alpha / 24.0) * 24)

    def tone(c: RGBA, part: float) -> RGBA:
        return c[:3] + (max(0, min(255, int(alpha * part))),)

    def paint(d) -> None:
        for grow, colour in ((2.6, tone(SPIRIT, 1.0)), (0.0, tone(SPIRIT_DEEP, 1.0))):
            # Its body and its head, then its arms.
            K.oval(d, K.at(0.0, 26.0), 36.0 + grow, 46.0 + grow, colour)
            K.oval(d, K.at(0.0, -2.0), 33.0 + grow, 22.0 + grow, colour)
            for sx in (-1.0, 1.0):
                K.oval(d, K.at(15.5 * sx, -48.0), 7.5 + grow, 7.5 + grow, colour)
            K.oval(d, K.at(0.0, -33.0), 21.0 + grow, 19.0 + grow, colour)
            for sx in (-1.0, 1.0):
                elbow = (lerp_(42.0, 50.0, reach) * sx, lerp_(16.0, -16.0, reach))
                paw = (lerp_(40.0, 44.0, reach) * sx, lerp_(36.0, -46.0, reach))
                K.stroke(d, [K.at(27.0 * sx, -4.0), K.at(*elbow)], colour, 24.0 + 2.0 * grow)
                K.stroke(d, [K.at(*elbow), K.at(*paw)], colour, 20.0 + 2.0 * grow)
                K.oval(d, K.at(*paw), 12.0 + grow, 11.0 + grow, colour)
        up = -1.0 if reach > 0.5 else 1.0
        for sx in (-1.0, 1.0):
            paw = (lerp_(40.0, 44.0, reach) * sx, lerp_(36.0, -46.0, reach))
            for k in (-1.5, -0.5, 0.5, 1.5):
                x = paw[0] + k * 5.6
                K.poly(d, [K.at(x - 1.8, paw[1] + 8.0 * up), K.at(x + 1.8, paw[1] + 8.0 * up), K.at(x - 1.6 * sx, paw[1] + 19.0 * up)], tone(SPIRIT_HOT, 1.0))
            K.oval(d, K.at(15.5 * sx, -47.5), 3.8, 3.8, tone(SPIRIT, 0.6))
            K.poly(d, [K.at(12.0 * sx, -40.0), K.at(4.6 * sx, -36.4), K.at(11.0 * sx, -34.6)], tone(SPIRIT_HOT, 1.0))
        # Its muzzle and its jaws.
        K.oval(d, K.at(0.0, -26.0), 10.0, 8.0, tone(SPIRIT, 0.75))
        K.oval(d, K.at(0.0, -30.4), 3.8, 2.6, tone(INK, 1.0))
        if roar > 0.0:
            K.oval(d, K.at(0.0, -20.6 + 1.5 * roar), 7.4, 2.0 + 6.0 * roar, tone(INK, 1.0))
            for sx in (-1.0, 1.0):
                K.poly(d, [K.at(5.6 * sx, -23.4), K.at(2.6 * sx, -23.8), K.at(4.0 * sx, -17.6)], tone(SPIRIT_HOT, 1.0))
        # The crescent.
        K.poly(d, [K.at(-28.0, -12.0), K.at(-16.0, -1.0), K.at(0.0, 4.0), K.at(16.0, -1.0), K.at(28.0, -12.0), K.at(20.0, 7.0), K.at(0.0, 16.0), K.at(-20.0, 7.0)],
               tone(SPIRIT_HOT, 1.0))

    return K.piece(("morinu_bear_spirit", reach, roar, alpha), paint)


def _great_bear(ctx) -> List[Stamp]:
    """The bear stands up in her seal as she gathers it, roars as her arms go
    up, and is gone with her talismans."""
    if ctx.anim != "great_seal":
        return []
    u = ctx.u
    alpha = 210.0 * smoothstep((u - 0.24) / 0.2) * (1.0 - smoothstep((u - 0.76) / 0.16))
    if alpha < 12.0:
        return []
    reach = smoothstep((u - 0.42) / 0.14) * (1.0 - smoothstep((u - 0.68) / 0.08))
    roar = smoothstep((u - 0.46) / 0.08)
    centre = _great_centre(ctx)
    return [(_bear_spirit(reach, roar, int(alpha)), (centre[0], centre[1] - 36.0 - 8.0 * smoothstep((u - 0.24) / 0.3)), "great_bear", 0.0)]


# The seal is the furthest back of all, and the bear stands in it.
X.layers["back"].insert(0, _great_back)
X.layers["back"].insert(1, _great_bear)


def _effects(ctx) -> List[Stamp]:
    out: List[Stamp] = []
    if ctx.anim == "cast":
        out += _spell(ctx)
    if ctx.anim == "great_seal":
        out += _great_throw(ctx)
    if ctx.anim in CUTS and ctx.i > 0:
        trail = _trail(ctx)
        if trail is not None:
            out.append((trail, pin(ctx.hand), "cut", 0.0))
    if ctx.anim in ("blink_in", "blink_out"):
        # Her smoke: thick at the blink, and gone as she stands (in) or is
        # gone (out).
        u = ctx.u if ctx.anim == "blink_in" else 1.0 - ctx.u
        alpha = int(220 * max(0.0, 1.0 - u * 1.3))
        if alpha > 8:
            for k, (dx, dy, r) in enumerate(((-16.0, -10.0, 12.0), (14.0, -22.0, 10.0), (-4.0, -40.0, 13.0), (10.0, -4.0, 9.0), (-14.0, -32.0, 8.0))):
                grow = 1.0 + 0.5 * u
                out.append((_smoke(r * grow, alpha), (ctx.hip[0] + dx * grow, ctx.hip[1] + dy), f"smoke_{k}", 0.0))
        # Oak leaves go round where she stood, and blow out from it.
        for k in range(LEAVES):
            a = math.tau * k / LEAVES + 2.4 * u
            r = 12.0 + 30.0 * u + 5.0 * (k % 3)
            fade = int(round(255 * max(0.0, 1.0 - u * 0.95) / 32.0) * 32) - 1
            if fade < 40:
                continue
            flat = (1.0, 0.55, 0.8)[(k + ctx.i) % 3]
            out.append((_leaf(8.0 + (k % 3), fade, flat), (ctx.hip[0] + r * math.cos(a), ctx.hip[1] - 14.0 + r * 1.05 * math.sin(a)), f"leaf_{k}", math.degrees(a) + 70.0))
    return out


X.effects = _effects

ROWS = X.rows
_render_frame = X.render_frame
render, main, render_canonical = R.entry_points(X, ACTOR_METADATA, DISPLAY_NAME)


def render_portraits(out_dir, **opts):
    """Her portraits are frames of this sheet."""
    del opts
    return X.portraits(out_dir, {"default": ("idle", (1,), 0, False), "talking": ("idle", (0, 1, 2, 3, 4, 5, 6, 7), 120, True)}, view_width=30.0)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}


__getattr__ = round_preview(__package__, "ninja_morinu")


if __name__ == "__main__":
    raise SystemExit(main())
