"""Sprite generator for Girdle: the logician who found the room no proof can
enter.

A severe parody of Kurt Godel (the name is the sound of his, bent into an
ordinary object).

The look (2026-10-13): a thin, upright man seen three quarters from the front,
facing right. Dark hair combed straight back from a high forehead, round black
glasses, a narrow face, a small mouth that does not smile much. A cream linen
suit of three pieces, buttoned, a dark tie, brown shoes: the suit he walked in
with his one friend. He stands very straight with his hands behind his back,
and now and then he puts his glasses right with one finger.

He is drawn from the man and not from a type (Jon, 2026-10-13, of another
person of this cast: "needs to read like paul erdos not bearnie sanders"). He
is a grown man, not a mascot. He holds nothing; there is no drop shadow.

His logic is written in pale green: the turnstile, the sentence G that says
of itself that it can not be proved, and the arrow that goes round and comes
back to where it began.

He is a person of ``_person_rig``: the bones, the poses and the frame are
shared; the head, the suit, how he stands and what he writes are his.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from ._ai_era_kit import OUTLINE, WHITE, RGBA, keys, lerp, mix, pin
from . import _person_rig as R
from ._person_rig import Build, Person, Stamp, loop, shot
from ._round_looks import round_preview

TARGET_NAME = "girdle"

ACTOR_METADATA = {
    "actor": {"character_id": "npc_girdle", "display_name": "Girdle"},
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Light",
        "traits": ["story", "humanoid", "logician", "playable_candidate"],
        "locomotion_hint": "Walk",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": True,
            "climb": True,
            "fly": None,
            "swim": True,
            "crawl": True,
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
    "brain": {"default_preset": "patrol_peaceful"},
    "actions": {"default_preset": "peaceful"},
    "visual": {"default_pose": "idle"},
    "tags": ["story", "humanoid", "logician", "playable_candidate"],
    "sockets": {
        "head": {"source": "explicit.profile.humanoid", "point": {"x": 65.0, "y": 28.0}},
        "chest": {"source": "explicit.profile.humanoid", "point": {"x": 65.0, "y": 65.0}},
        "hand_l": {"source": "explicit.profile.humanoid", "point": {"x": 48.0, "y": 87.0}},
        "hand_r": {"source": "explicit.profile.humanoid", "point": {"x": 84.0, "y": 86.0}},
        "speech_bubble": {"source": "explicit.profile.humanoid", "point": {"x": 65.0, "y": 5.0}},
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "traversal.jump": {"animation": "jump", "events": []},
        "traversal.fall": {"animation": "fall", "events": []},
        "action.melee.primary": {"animation": "slash", "events": []},
        "action.defense.block": {"animation": "block", "events": []},
        "action.defense.roll": {"animation": "roll", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
        "interaction.use": {"animation": "interact", "events": []},
    },
}


ACTOR_METADATA.update(
    {
        "authoring_description": (
            "Girdle is a severe parody of Kurt Godel, named by bending the sound of Godel into an "
            "ordinary object. He personifies incompleteness, self-reference, consistency anxiety, and "
            "the unnerving discovery that sufficiently strong formal systems contain truths they "
            "cannot prove from within."
        ),
        "gameplay_description": (
            "Use as a logician, unsettling advisor, precision fighter, or rule-breaking boss. His "
            "gameplay should expose statements outside a system, weaponize self-reference, and make "
            "apparently complete structures reveal inaccessible rooms."
        ),
    }
)
ACTOR_METADATA.setdefault("dialogue_hints", {}).setdefault(
    "barks",
    [
        'Every consistent structure has one room it cannot enter.',
        'Do not tell me the structure is sound.',
        'The proof cannot live entirely inside the thing it judges.',
    ],
)


SUIT: RGBA = (236, 226, 200, 255)
SUIT_DARK: RGBA = (186, 172, 146, 255)
SUIT_LIGHT: RGBA = (250, 244, 226, 255)
VEST: RGBA = (214, 202, 174, 255)
SHIRT: RGBA = (250, 250, 246, 255)
TIE: RGBA = (62, 52, 72, 255)
SHOE: RGBA = (112, 72, 50, 255)
SHOE_DARK: RGBA = (70, 44, 36, 255)
SKIN: RGBA = (234, 204, 178, 255)
SKIN_SHADE: RGBA = (204, 166, 144, 255)
SKIN_DEEP: RGBA = (160, 112, 98, 255)
HAIR: RGBA = (52, 42, 44, 255)
HAIR_LIGHT: RGBA = (104, 90, 96, 255)
FRAME: RGBA = (22, 20, 28, 255)
LENS: RGBA = (237, 240, 236, 104)
INK: RGBA = (28, 24, 32, 255)
LOGIC: RGBA = (196, 250, 214, 255)
LOGIC_DARK: RGBA = (70, 150, 120, 255)
LOGIC_GOLD: RGBA = (252, 226, 140, 255)

#: Thin and straight: narrow shoulders, long legs, his head over his heels.
BUILD = Build(hip_up=50.0, thigh=24.1, shin=23.2, neck=(0.4, -35.0), upper=19.0, fore=18.0, near_shoulder=(-5.4, -31.4), far_shoulder=(6.6, -31.0),
              near_hip=(-3.2, 0.0), far_hip=(3.2, 0.0), head_up=(0.8, -12.4), height=109.0, half_width=(12.0, 13.0))

G = Person(TARGET_NAME, BUILD)
K = G.K

#: Both hands behind his back.
BEHIND_NEAR = (-3.8, 23.7)
BEHIND_FAR = (-6.0, 23.7)
G.set_rest(na=BEHIND_NEAR, fa=BEHIND_FAR, mouth="flat", nf=(-3.6, 0.0, 0.0), ff=(4.6, 0.0, 0.0))

R.STROKES["G"] = (((0.95, 0.2), (0.6, 0.0), (0.2, 0.15), (0.05, 0.5), (0.2, 0.85), (0.6, 1.0), (0.95, 0.8), (0.95, 0.52), (0.55, 0.52)),)
R.STROKES["not"] = (((0.05, 0.4), (0.95, 0.4), (0.95, 0.78)),)


# ---- The pieces --------------------------------------------------------------


def _torso(hem_back: int, hem_front: int):
    """His jacket from his hips, his spine up: buttoned, narrow, its hem a
    little below his hips."""
    hb, hf = float(hem_back), float(hem_front)
    back_hem, front_hem = K.at(-9.4 - hb, 9.0 - hb * 0.25), K.at(10.2 + hf, 8.4)

    def shape(d) -> None:
        # Slightly fitted waist and a jacket that hangs from the shoulders,
        # rather than a single tube. The hem flares independently in motion.
        K.poly(d, [K.at(x, y) for x, y in [(-4.0, -38.0), (-7.8, -36.1), (-9.2, -33.5),
                   (-9.4, -26.0), (-8.6, -19.0), (-7.6, -11.0), (-8.0, -4.0)]] +
               [back_hem, K.at(-1.0, 9.6), K.at(2.6, 8.6), front_hem] +
               [K.at(x, y) for x, y in [(10.0, -1.0), (8.9, -12.0), (9.4, -23.0),
                   (10.0, -29.0), (8.2, -35.0), (4.0, -38.4)]], WHITE)
        K.oval(d, K.at(-5.4, -31.0), 4.6, 4.9, WHITE)
        K.oval(d, K.at(6.0, -30.8), 4.4, 4.8, WHITE)

    def detail(d) -> None:
        # Subtle cel-shaded planes follow the cut of the cloth.
        K.poly(d, [K.at(x, y) for x, y in [(7.7,-38.0),(15.0,-37.0),(14.0+hf,12.0),
                   (8.2+hf*.6,10.0),(7.2,-5.0),(7.4,-14.0),(8.7,-27.0)]], SUIT_DARK)
        K.poly(d, [K.at(x,y) for x,y in [(-9,-34),(-7,-28),(-6,-14),(-7,-5),
                   (-8.2-hb,8.7),(-10-hb,10),(-13,-30)]], mix(SUIT,SUIT_DARK,.42))
        # A proper waistcoat, visible between the two notched lapels.
        K.poly(d, [K.at(x,y) for x,y in [(-1.9,-38.3),(8.3,-38.3),(6.9,-11.0),(4.6,-6.2),(1.7,-9.0)]], VEST)
        K.poly(d, [K.at(1.2,-38.6),K.at(8.0,-38.6),K.at(5.6,-23.0)], SHIRT)
        # Folded shirt collar at the neck opening. Drawing it in the torso
        # keeps the face above it while preserving the familiar bow-like read.
        left_leaf = [(-2.3,-39.0),(1.7,-39.3),(2.4,-36.3),(-0.3,-34.7),(-2.6,-36.1)]
        right_leaf = [(1.7,-39.3),(5.3,-38.9),(5.7,-35.9),(3.5,-34.6),(2.4,-36.3)]
        for pts in (left_leaf, right_leaf):
            K.poly(d,[K.at(x,y) for x,y in pts],SHIRT)
            K.line(d,[K.at(x,y) for x,y in pts[:-1]],SUIT_DARK,.5)
        K.poly(d,[K.at(1.9,-38.0),K.at(4.4,-38.0),K.at(4.9,-35.6),K.at(3.2,-34.2),K.at(1.7,-35.6)],TIE)
        K.poly(d, [K.at(x,y) for x,y in [(3.8,-34.9),(5.3,-34.9),(5.7,-33.7),(5.3,-32.7),
                   (6.0,-25.2),(5.0,-22.9),(3.9,-25.2),(4.5,-32.8),(3.5,-33.9)]], TIE)
        K.poly(d, [K.at(x,y) for x,y in [(-2.4,-38.6),(.7,-38.6),(2.8,-29.8),(1.7,-28.5),
                   (4.2,-26.4),(5.6,-17.0),(-.8,-27.0),(-3.7,-30.2)]], SUIT_LIGHT)
        K.line(d, [K.at(x,y) for x,y in [(-3.7,-30.2),(-.8,-27.0),(5.6,-17.0),(6.0,-6.0),
                   (7.0+hf*.6,7.0)]], SUIT_DARK,.65)
        K.poly(d, [K.at(x,y) for x,y in [(8.0,-36.5),(9.8,-31.0),(8.0,-29.4),(9.0,-27.3),(5.6,-17.0)]], mix(SUIT,SUIT_LIGHT,.52))
        for y in (-13.0, -7.5, -2.0):
            K.oval(d, K.at(5.0, y), .77, .77, mix(SUIT_DARK,INK,.25))
            K.oval(d, K.at(4.8, y-.2), .26, .26, SUIT_LIGHT)
        # Breast welt, pocket square and a slanted hip pocket.
        K.poly(d, [K.at(-5.9,-25.0),K.at(-2.8,-24.6),K.at(-3.4,-26.3),K.at(-4.6,-25.8)], SHIRT)
        K.line(d,[K.at(-6.1,-24.4),K.at(-2.4,-24.0)],SUIT_DARK,.7)
        K.line(d,[K.at(-6.7,-3.0),K.at(-1.4,-2.0)],SUIT_DARK,.75)
        K.line(d,[K.at(-6.5,-2.0),K.at(-1.7,-1.1)],SUIT_LIGHT,.55)
        K.line(d,[K.at(-3.0,-10.0),K.at(-3.5,-5.4)],mix(SUIT,SUIT_DARK,.6),.55)
        K.line(d,[K.at(2.6,8.6),K.at(4.1,3.0)],SUIT_DARK,.7)

    return K.solid(("jacket", hem_back, hem_front), shape, SUIT, detail, outline=1.3, rim=0.3, shade=0.4, shade_colour=SUIT_DARK)


def _collar(front: bool = False):
    """The stiff white shirt collar and dark tie knot, at the neck mount.

    Keep the original three-quarter silhouette; the front projection exposes
    both folded collar leaves symmetrically instead of foreshortening one.
    """
    if front:
        leaves = [
            [(-4.6, -1.2), (-1.0, -1.5), (-.7, .7), (-2.1, 3.0), (-4.3, 1.8)],
            [(4.6, -1.2), (1.0, -1.5), (.7, .7), (2.1, 3.0), (4.3, 1.8)],
        ]
        knot = [(-1.3, .35), (1.3, .35), (.9, 3.4), (-.9, 3.4)]
    else:
        leaves = [
            [(-2.6, -1.0), (2.0, -1.6), (2.4, 2.6), (-2.0, 1.8)],
            [(2.0, -1.6), (5.4, -1.2), (5.8, 1.8), (3.6, 2.8)],
        ]
        knot = [(1.6, .4), (3.8, .4), (3.4, 3.4), (2.0, 3.4)]

    def shape(d) -> None:
        for leaf in leaves:
            K.poly(d, [K.at(x, y) for x, y in leaf], WHITE)

    def detail(d) -> None:
        K.poly(d, [K.at(x, y) for x, y in knot], TIE)

    # Preserve the original raster key for the three-quarter view.
    key = ("front_collar",) if front else ("collar",)
    return K.solid(key, shape, SHIRT, detail, outline=1.0, rim=0.0, shade=0.25, shade_colour=(196, 196, 204, 255))


NEAR_EYE = (1.4, -0.2)
FAR_EYE = (7.0, -0.4)
#: Each lens is round.
NEAR_LENS, FAR_LENS = 3.0, 2.25


def _head(kit=K):
    """His head, from its middle: narrow, a high forehead, dark hair combed
    straight back and flat, a thin jaw."""

    def shape(d) -> None:
        kit.oval(d, kit.at(0.0, -2.6), 7.8, 9.0, WHITE)
        kit.oval(d, kit.at(2.4, 4.0), 5.4, 7.4, WHITE)
        kit.oval(d, kit.at(-1.6, -5.0), 8.0, 7.6, WHITE)
        # His nose: thin and straight.
        kit.poly(d, [kit.at(7.2, -0.8), kit.at(9.6, 2.9), kit.at(9.7, 3.8), kit.at(8.6, 4.5), kit.at(7.0, 4.6)], WHITE)

    def detail(d) -> None:
        # A quiet cheek plane, not a hollow or a pronounced cheekbone.
        kit.poly(d, [kit.at(-2.6,2.5),kit.at(-.7,4.6),kit.at(1.6,8.5),kit.at(4.0,11.4),
                   kit.at(-1.5,11.8),kit.at(-4.0,6.0)], mix(SKIN,SKIN_SHADE,.48))
        kit.line(d,[kit.at(-.5,6.2),kit.at(1.1,6.7)],mix(SKIN,SKIN_SHADE,.6),.5)
        # His hair: back from a high line that comes to a point over his
        # nose, flat to his head, short at his neck.
        kit.poly(d, [kit.at(20.0, -10.2), kit.at(7.6, -10.2), kit.at(5.4, -8.6), kit.at(3.4, -9.8), kit.at(0.4, -8.4), kit.at(-2.4, -6.6), kit.at(-3.4, -3.4),
                   kit.at(-3.6, -1.6), kit.at(-6.0, -1.8), kit.at(-6.6, 3.0), kit.at(-5.0, 4.4), kit.at(-4.6, 6.4), kit.at(-20.0, 6.4), kit.at(-20.0, -26.0),
                   kit.at(20.0, -26.0)], HAIR)
        for strand in ([(5.0, -10.6), (0.6, -11.6), (-4.4, -9.8)], [(1.4, -9.2), (-2.6, -9.4), (-6.2, -6.6)], [(-3.6, -5.4), (-6.6, -3.8)]):
            kit.line(d, [kit.at(x, y) for x, y in strand], HAIR_LIGHT, 0.6)
        # His ear, over his hair.
        kit.oval(d, kit.at(-4.8, 1.0), 2.1, 3.2, SKIN, OUTLINE, 0.6)
        kit.line(d, [kit.at(-5.2, -0.4), kit.at(-4.2, 1.0), kit.at(-5.0, 2.4)], SKIN_DEEP, 0.45)
        for (cx, cy), r in ((NEAR_EYE, NEAR_LENS), (FAR_EYE, FAR_LENS)):
            kit.oval(d, kit.at(cx, cy), r if r == NEAR_LENS else r * 0.86, r, LENS)
        kit.line(d, [kit.at(8.9, 4.6), kit.at(7.2, 4.8), kit.at(6.6, 4.2)], SKIN_DEEP, 0.55)
        kit.line(d, [kit.at(-0.8, 8.2), kit.at(1.4, 10.8), kit.at(4.0, 11.4)], mix(SKIN, SKIN_DEEP, 0.55), 0.6)

    return kit.solid(("head",), shape, SKIN, detail, outline=1.3, rim=0.3, shade=0.35, shade_colour=SKIN_DEEP)


def _glasses(kit=K):
    """Round, black and heavy."""

    def paint(d) -> None:
        kit.oval(d, kit.at(*NEAR_EYE), NEAR_LENS, NEAR_LENS, None, FRAME, 0.78)  # type: ignore[arg-type]
        kit.oval(d, kit.at(*FAR_EYE), FAR_LENS * 0.86, FAR_LENS, None, FRAME, 0.78)  # type: ignore[arg-type]
        kit.line(d, [kit.at(NEAR_EYE[0] + NEAR_LENS, -0.8), kit.at(FAR_EYE[0] - FAR_LENS * 0.86, -0.9)], FRAME, 0.72)
        kit.line(d, [kit.at(NEAR_EYE[0] - NEAR_LENS, -0.8), kit.at(-4.6, -0.4)], FRAME, 0.72)

    return kit.piece(("glasses",), paint)


def face_painters(kit=K):
    """Legacy three-quarter facial marks on a compatible painter."""
    eyes = R.make_eyes(kit, (NEAR_EYE[0] + 0.3, NEAR_EYE[1] + 0.2), (FAR_EYE[0] + 0.2, FAR_EYE[1] + 0.2), ink=INK, white=None, lid=SKIN_DEEP, size=0.80)
    brows = R.make_brows(kit, [(-1.4, -4.4), (1.4, -5.0), (4.2, -4.4)], [(5.8, -4.6), (7.2, -5.0), (8.6, -4.4)], HAIR, 1.0)
    mouth = R.make_mouth(kit, (5.2, 8.0), (112, 54, 58, 255), wide=0.8)
    return eyes, brows, mouth


_eyes, _brows, _mouth = face_painters()

G.torso = _torso
G.collar = None
G.neck = R.make_neck(K, SKIN_SHADE, 4.6)
G.head_layers = lambda pose: [
    (_head(), "head"), (_eyes(str(pose["eyes"])), "eyes"), (_glasses(), "glasses"),
    (_brows(1 if float(pose["brows"]) > 0.5 else -1 if float(pose["brows"]) < -0.5 else 0), "brows"), (_mouth(str(pose["mouth"])), "mouth"),
]
G.upper_arm = lambda near: [(0.0, 0.45, 6.6, 6.0, SUIT if near else SUIT_DARK), (0.45, 1.0, 6.0, 5.35, SUIT if near else SUIT_DARK)]
G.forearm = lambda near: [(0.0, 1.0, 5.35, 4.6, SUIT if near else SUIT_DARK)]
G.thigh = lambda near: [(0.0, 1.0, 7.6, 6.3, SUIT if near else SUIT_DARK)]
G.shin = lambda near: [(0.0, 0.65, 6.3, 5.6, SUIT if near else SUIT_DARK), (0.65, 1.0, 5.6, 5.4, SUIT if near else SUIT_DARK)]
G.hand = R.make_hand(K, SKIN, SKIN_SHADE, SKIN_DEEP, SHIRT, (206, 206, 212, 255), size=.87)
G.shoe = R.make_shoe(K, SHOE, SHOE_DARK, BUILD.ankle_up)


# ---- How he holds himself ----------------------------------------------------

P = G.P
#: One finger at the bridge of his glasses.
AT_GLASSES = (12.3, -5.8)
GLASSES_TURN = -32.0


@G.row
def idle(i: int, n: int):
    # A restrained breath, lift, adjust the rim, and lower the hand.
    # The motion returns to the same rest pose on the loop seam.
    _, s, _c = loop(i, n)
    u = (i / max(1, n)) % 1.0
    rest = P()
    raised = P(na=(3.6, 8.0), nh="point", nht=-12.0)
    touch = P(na=AT_GLASSES, nh="point", nht=GLASSES_TURN,
              head=(0.0, 0.0, 1.0), eyes="closed")
    p = G.keys(u, [(0.0,rest),(.25,rest),(.375,raised),(.5,touch),
                   (.625,touch),(.75,raised),(.875,rest),(1.0,rest)])
    p["hip"] = (0.0, .3+.3*s)
    return p


@G.row
def walk(i: int, n: int):
    # He walks as he stands: his hands stay behind him.
    ph, s, c = loop(i, n)
    nf, ff = R.stride(ph, 8.0, 4.5)
    return P(hip=(0.5, 0.8 * math.cos(2.0 * ph)), lean=1.0, head=(0.0, 0.0, 1.0 * s), na=(BEHIND_NEAR[0], BEHIND_NEAR[1] + 0.5 * c),
             fa=(BEHIND_FAR[0], BEHIND_FAR[1] - 0.5 * c), nf=nf, ff=ff, hem=(1.0 + abs(c), abs(c)))


@G.row
def talk(i: int, n: int):
    # Keep the other hand behind his back. The speaking wrist follows one
    # deliberate gesture rather than a repeating sequence of pointing snaps.
    _, s, c = loop(i, n)
    u = (i / max(1,n)) % 1.0
    rest = P()
    gesture = P(na=(13.0, 3.0), nh="point", nht=-10.0, brows=1.0)
    settle = P(na=(9.0, 8.5), nh="flat", nht=-15.0)
    p = G.keys(u, [(0.,rest),(.25,gesture),(.5,settle),(.75,rest),(1.,rest)])
    p.update(hip=(0.0,.3*s), head=(.15*s,0.,1.4*s),
             mouth=("flat","open","o","flat")[(i*8//n)%4])
    return p


@G.row
def interact(i: int, n: int):
    reach = P(hip=(1.5, 1.0), lean=6.0, na=(26.0, -1.0), nh="point", mouth="o", brows=1.0)
    return G.keys(shot(i, n), [(0.0, P()), (0.35, reach), (0.7, dict(reach, na=(26.0, 3.0))), (1.0, P())])


@G.row
def land_recovery(i: int, n: int):
    return G.keys(shot(i, n), [(0.0, R.HALF_UP), (1.0, P())])


@G.row
def ledge_getup(i: int, n: int):
    return G.keys(shot(i, n), [(0.0, R.PERCH), (0.6, R.HALF_UP), (1.0, P())])


#: Two fingers, held close: he fights as he argues.
GUARD = P(hip=(-1.0, 2.0), lean=1.0, na=(10.0, 7.0), fa=BEHIND_FAR, nh="point", nf=(-6.0, 0.0, 0.0), ff=(7.0, 0.0, 0.0), brows=-1.0)


@G.row
def jab(i: int, n: int):
    poke = dict(GUARD, hip=(3.0, 3.0), lean=10.0, na=(27.0, 0.0), ff=(10.0, 0.0, 0.0))
    return G.keys(shot(i, n), [(0.0, GUARD), (0.3, poke), (0.6, poke), (1.0, GUARD)])


@G.row
def block(i: int, n: int):
    # His arms crossed in front of him.
    _, s, _c = loop(i, n)
    return P(hip=(-2.0, 4.0 + 0.4 * s), lean=-4.0, head=(-1.0, 0.0, 6.0), na=(13.0, 1.0), fa=(8.0, 4.0), nh="fist", fh="fist", nf=(-7.0, 0.0, 0.0),
             ff=(7.0, 0.0, 0.0), brows=-1.0)


@G.row
def charge(i: int, n: int):
    # He builds the sentence: his eyes shut, a finger at his temple.
    _, s, _c = loop(i, n)
    return P(hip=(0.0, 1.0 + 0.4 * s), lean=2.0, head=(0.0, 0.0, 6.0 + s), na=(9.0, -9.0), nh="point", eyes="closed", brows=-1.0)


@G.row
def cast(i: int, n: int):
    out = P(hip=(3.0, 3.0), lean=10.0, head=(1.0, 0.0, -4.0), na=(26.0, -3.0), nh="point", nf=(-9.0, 0.0, 10.0), ff=(10.0, 0.0, 0.0), eyes="wide",
            mouth="open", brows=1.0, hem=(5.0, 1.0))
    return G.keys(shot(i, n), [(0.0, charge(0, 8)), (0.3, out), (1.0, dict(out, hip=(2.0, 3.0), lean=7.0))])


@G.row
def celebrate(i: int, n: int):
    # As pleased as he gets: one small nod, and a finger up.
    _, s, _c = loop(i, n)
    return P(hip=(0.0, 0.6 + 0.6 * s), head=(0.0, 0.0, 5.0 * max(0.0, s)), na=(11.0, -4.0 - 2.0 * max(0.0, s)), nh="point", eyes="happy" if s > 0.3 else "open",
             mouth="smile", brows=1.0)


@G.row
def taunt(i: int, n: int):
    # He looks at you over his glasses, and puts them back.
    down = P(lean=6.0, head=(1.0, 0.5, 12.0), na=(10.0, -7.0), nh="point", brows=1.0, eyes="up")
    return G.keys(shot(i, n), [(0.0, P()), (0.3, down), (0.7, down), (1.0, P(na=AT_GLASSES, nh="point", nht=GLASSES_TURN))])


# ---- His logic ---------------------------------------------------------------


def _sym(symbols, size: float, fill: RGBA = LOGIC):
    return R.glyph(K, symbols, size, fill, LOGIC_DARK)


def _loop_arrow(radius: float, turn: int):
    """The arrow that goes round and comes back: all but a gap of a circle,
    with a head, turned by ``turn`` degrees."""

    def shape(d) -> None:
        pts = [K.at(radius * math.cos(math.radians(a + turn)), radius * math.sin(math.radians(a + turn))) for a in range(20, 321, 12)]
        K.stroke(d, pts, WHITE, 1.6)
        a = math.radians(320 + turn)
        tip = K.at(radius * math.cos(a), radius * math.sin(a))
        for da, k in ((-0.55, 0.62), (0.75, 1.3)):
            K.stroke(d, [tip, (tip[0] - 4.2 * math.cos(a + math.pi / 2.0 + da) * 1.0, tip[1] - 4.2 * math.sin(a + math.pi / 2.0 + da) * 1.0)], WHITE, 1.5)
            del k

    return R.chalk(K, ("loop_arrow", radius, turn), shape, LOGIC, LOGIC_DARK)


def _effects(ctx) -> List[Stamp]:
    out: List[Stamp] = []
    anim, i, n, hand, head, hip, shoulder = ctx.anim, ctx.i, ctx.n, ctx.hand, ctx.head, ctx.hip, ctx.shoulder

    def stamp(part, p, name: str, degrees: float = 0.0) -> None:
        out.append((part, p, name, degrees))

    def sentence(centre, size: float, turn: int) -> None:
        """G, and the arrow round it."""
        stamp(_loop_arrow(size, turn), centre, "loop")
        stamp(_sym("G", size * 0.9, LOGIC_GOLD), centre, "g")

    if anim == "jab" and 1 <= i <= 3:
        stamp(_sym(["turnstile"], 7.0), (hand[0] + 18.0, hand[1] - 1.0), "turnstile")
    elif anim == "punch" and 3 <= i <= 5:
        centre = (hand[0] + 15.0, hand[1])
        stamp(R.burst(K, 8.0 + (i - 3), LOGIC, LOGIC_DARK), centre, "burst")
        stamp(_sym(["not"], 6.0, LOGIC_GOLD), centre, "not")
    elif anim in ("slash", "ledge_getup_attack"):
        lo, hi = (2, 5) if anim == "slash" else (4, 6)
        if lo <= i <= hi:
            a = math.degrees(math.atan2(hand[1] - shoulder[1], hand[0] - shoulder[0]))
            lead = int(round(a / 5.0)) * 5
            stamp(R.swoosh(K, 48.0, lead - (100 if anim == "slash" else 60), lead + 6, 7.0, LOGIC, LOGIC_DARK), shoulder, "swoosh")
            tip = math.radians(lead + 13.0)
            stamp(_sym(["turnstile"], 8.0, LOGIC_GOLD), (shoulder[0] + 53.0 * math.cos(tip), shoulder[1] + 53.0 * math.sin(tip)), "turnstile")
    elif anim == "attack_side" and 3 <= i <= 6:
        sentence((hand[0] + 19.0 + 2.0 * (i - 3), hand[1]), 8.0 + (i - 3), 45 * (i - 3))
    elif anim in ("attack_up", "air_up") and 3 <= i <= 6:
        y = hand[1] - 16.0 - 4.0 * (i - 3)
        if y > 16.0:
            sentence((hand[0] + 2.0, y), 8.0, 45 * (i - 3))
    elif anim == "attack_down" and i >= 4:
        centre = (hand[0] + 8.0, ctx.ground - 13.0)
        stamp(R.burst(K, 11.0 + min(3, i - 4), LOGIC, LOGIC_DARK, 10), centre, "burst")
        stamp(_sym("?", 9.0, LOGIC_GOLD), centre, "question")
    elif anim == "air_down" and 2 <= i <= 5:
        stamp(_sym(["not"], 7.0), (hip[0] + 1.0, ctx.ground - 8.0), "not")
    elif anim == "air_neutral":
        for k, sym in enumerate((["turnstile"], "G", ["not"])):
            a = ctx.phase + k * math.tau / 3.0
            stamp(_sym(sym, 8.0, (LOGIC, LOGIC_GOLD, LOGIC)[k]), (hip[0] + 34.0 * math.cos(a), hip[1] - 18.0 + 11.0 * math.sin(a)), f"sym_{k}")
    elif anim == "air_forward" and 2 <= i <= 4:
        stamp(R.swoosh(K, 13.0, -70, 70, 5.0, LOGIC, LOGIC_DARK), (ctx.foot[0] + 2.0, ctx.foot[1]), "swoosh")
    elif anim == "air_back" and 2 <= i <= 4:
        stamp(R.burst(K, 8.0, LOGIC, LOGIC_DARK), (ctx.foot[0] - 11.0, ctx.foot[1]), "burst")
    elif anim == "interact" and 3 <= i <= 5:
        stamp(R.tick(K, 4.0, LOGIC_GOLD, LOGIC_DARK), (hand[0] + 16.0, hand[1] - 5.0), "tick")
    elif anim == "charge":
        sentence((head[0] - 2.0, head[1] - 31.0), 6.0 + min(4, i) * 0.75, 45 * i)
    elif anim == "cast":
        if i < 2:
            sentence((head[0] - 2.0 + 12.0 * i, head[1] - 31.0 + 10.0 * i), 9.0, 45 * i)
        else:
            go = (i - 2) / max(1, n - 3)
            sentence((hand[0] + 20.0 + 8.0 * go, hand[1] - 2.0), 9.0 + round(4.0 * go), 45 * i)
    elif anim == "celebrate" and i >= 2:
        stamp(_sym(["turnstile"], 7.0, LOGIC_GOLD), (head[0] + 15.0, head[1] - 21.0), "turnstile")
    elif anim == "taunt" and 0.3 <= ctx.u <= 0.7:
        stamp(_sym("?", 7.0), (head[0] + 17.0, head[1] - 17.0), "question")
    elif anim == "death" and i >= n - 2:
        stamp(_sym(["not"], 6.0), (head[0] + 3.0, head[1] - 17.0 - 3.0 * (i - (n - 2))), "not")
    return out


G.effects = _effects

# ---- From the front ------------------------------------------------------------

FRONT_TOP = BUILD.neck[1] - 2.0


def _front_suit(d) -> None:
    """His suit from the front: the waistcoat and the shirt where the jacket
    is open, his tie, and a lapel each side.

    The folded white collar is drawn as part of the torso so the face can sit
    cleanly above it in z-order.
    """
    K.poly(d, [K.at(x,y) for x,y in [(-4.9,FRONT_TOP),(4.9,FRONT_TOP),(5.4,-8.0),
               (2.0,-4.5),(0,-6.0),(-2.0,-4.5),(-5.4,-8.0)]], VEST)
    K.poly(d,[K.at(-3.0,FRONT_TOP-1.0),K.at(3.0,FRONT_TOP-1.0),K.at(0.,-27.0)],SHIRT)
    # A visible folded collar and dark knot tucked under the chin. Keep the
    # face above it in z-order, but make the shape read clearly from the front.
    for sx in (-1.0, 1.0):
        pts = [(0.8,FRONT_TOP-1.9),(5.9,FRONT_TOP-1.1),(5.1,FRONT_TOP+2.9),
               (2.6,FRONT_TOP+4.25),(-0.1,FRONT_TOP+1.2)]
        K.poly(d,[K.at(x*sx,y) for x,y in pts],SHIRT)
        K.line(d,[K.at(x*sx,y) for x,y in pts[:-1]],SUIT_DARK,.65)
    # A small bow-like knot under the collar makes the front read like the
    # three-quarter silhouette instead of vanishing into the shirt.
    for sx in (-1.0, 1.0):
        K.poly(d,[K.at(x*sx,y) for x,y in [(0.6,FRONT_TOP+0.9),(2.2,FRONT_TOP+0.45),
                   (2.9,FRONT_TOP+1.85),(1.2,FRONT_TOP+2.65)]],TIE)
    K.poly(d,[K.at(-1.45,FRONT_TOP+0.55),K.at(1.45,FRONT_TOP+0.55),
              K.at(0.95,FRONT_TOP+3.15),K.at(-0.95,FRONT_TOP+3.15)],TIE)
    K.poly(d,[K.at(x,y) for x,y in [(-1.0,FRONT_TOP+2.55),(1.0,FRONT_TOP+2.55),
                (.82,FRONT_TOP+4.0),(1.1,-24.0),(0,-22.6),(-1.1,-24.0),(-.82,FRONT_TOP+4.0)]],TIE)
    for y in (-18.0,-12.0,-6.5):
        K.oval(d,K.at(0,y),.75,.75,mix(SUIT_DARK,INK,.18))
    for sx in (-1.,1.):
        K.poly(d,[K.at(x*sx,y) for x,y in [(4.5,FRONT_TOP),(7.2,FRONT_TOP+1),
                   (8.7,-30.2),(6.5,-28.3),(7.4,-26.8),(4.8,-18.)]],SUIT_LIGHT)
        K.line(d,[K.at(x*sx,y) for x,y in [(7.4,-26.8),(4.8,-18.0),(4.5,-9.0),(4.9,9.0)]],SUIT_DARK,.65)
        K.line(d,[K.at(8.9*sx,-2.8),K.at(5.9*sx,-2.0)],SUIT_DARK,.75)
        K.line(d,[K.at(8.7*sx,-1.9),K.at(6.0*sx,-1.1)],SUIT_LIGHT,.5)
    K.line(d,[K.at(-8.2,-24.6),K.at(-5.9,-24.2)],SUIT_DARK,.65)
    K.poly(d,[K.at(-8.0,-24.7),K.at(-7.4,-26.0),K.at(-6.2,-24.5)],SHIRT)


def _front_hair_shape(d, kit=K) -> None:
    kit.oval(d, kit.at(0.0, -6.0), 9.2, 7.0, WHITE)


def _front_hair(d, kit=K) -> None:
    # Flat to his head, parted at one side, off a high forehead.
    kit.poly(d, [kit.at(-20.0, -26.0), kit.at(20.0, -26.0), kit.at(20.0, -2.0), kit.at(7.8, -2.0), kit.at(7.2, -6.6), kit.at(4.0, -9.0), kit.at(-2.0, -9.6), kit.at(-5.6, -8.0),
               kit.at(-7.6, -5.0), kit.at(-7.8, -2.0), kit.at(-20.0, -2.0)], HAIR)
    kit.line(d, [kit.at(-4.0, -12.6), kit.at(-3.0, -9.4)], SKIN_SHADE, 0.5)
    for strand in ([(-2.0, -12.0), (2.0, -12.4), (6.0, -10.0)], [(-7.0, -8.0), (-6.4, -4.0)]):
        kit.line(d, [kit.at(x, y) for x, y in strand], HAIR_LIGHT, 0.6)


def _front_glasses(d, kit=K, *, frames=True, lenses=True, nose=True) -> None:
    # Round, black and heavy; and a thin nose under them.
    for sx in (-1.0, 1.0):
        kit.oval(d, kit.at(3.4 * sx, -0.6), 2.9, 2.9, LENS if lenses else None, FRAME if frames else None, .78)
        if frames:
            kit.line(d, [kit.at(6.4 * sx, -0.8), kit.at(8.4 * sx, -1.4)], FRAME, 0.72)
    if frames:
        kit.line(d, [kit.at(-0.5, -0.8), kit.at(0.5, -0.8)], FRAME, 0.72)
    if nose:
        kit.line(d, [kit.at(-0.3, 0.6), kit.at(-1.2, 4.0), kit.at(0.0, 4.8), kit.at(1.2, 4.0)], SKIN_DEEP, 0.6)


def front_frames(kit=K):
    """The same spectacle rims, for a separate vector/rig layer."""
    return kit.piece(("front_glasses_frames",), lambda d: _front_glasses(d, kit, lenses=False, nose=False))


G.front_torso = R.make_front_torso(K, ("girdle",), SUIT, SUIT_DARK, [(FRONT_TOP, 4.2), (FRONT_TOP + 3.6, 9.2), (-24.0, 9.8), (-13.0, 8.5), (-6.0, 9.0), (9.0, 10.2)],
                                   shoulder=(7.4, -31.4, 4.0, 4.4), detail=_front_suit)
def front_painters(kit=K, *, split_frames=False):
    """Original front artwork, with a replaceable drawing backend."""
    return (R.make_front_head(kit, ("girdle",), SKIN, SKIN_DEEP, wide=7.8, jaw=6.0, chin=4.4, ears=SKIN,
                                         shape=lambda d: _front_hair_shape(d, kit), hair=lambda d: _front_hair(d, kit),
                                         face=lambda d: _front_glasses(d, kit, frames=not split_frames)),
                        R.make_front_eyes(kit, ("girdle",), white=None, ink=INK, spread=3.4, y=-0.6, size=0.8),
                        R.make_front_brows(kit, ("girdle",), HAIR, spread=3.4, y=-4.6, width=1.0),
                        R.make_front_mouth(kit, ("girdle",), y=8.8, colour=(112, 54, 58, 255), wide=0.7))


G.front_head_layers = R.front_face(*front_painters())
G.front_shoe = R.make_front_shoe(K, SHOE, SHOE_DARK, BUILD.ankle_up)
G.front_span = (8.2, 4.6)
R.add_front_rows(G, hands="sides")
# Keep the shared frontal posing and its animation contract, but preserve
# Girdle's restrained expression rather than the generic friendly laugh.
_front_idle_pose = G.front_poses["front"]
_front_talk_pose = G.front_poses["front_talk"]
G.front_poses["front"] = lambda i,n: dict(_front_idle_pose(i,n),mouth="flat")
G.front_poses["front_talk"] = lambda i,n: dict(_front_talk_pose(i,n),
    mouth=("open","flat","o","flat")[i%4], eyes="closed" if i==n-2 else "open",
    head=(0.0,0.0,1.7*math.sin(math.tau*i/max(1,n))))

# The original clips retain their duration; the two small gestures benefit
# from authored in-betweens at the native sprite resolution.
G.rows = [(name, count * 2, ms // 2) if name in ("idle", "talk") else (name, count, ms)
          for name, count, ms in G.rows]
ROWS = G.rows


def _render_frame(anim: str, frame_idx: int, nframes: int):
    return G.render_frame(anim, frame_idx, nframes)


# The production sheet is drawn by his CharGen study
# (`experiments/girdle_chargen`, 2026-12-17). The drawing above stays for the
# legacy round previews. The sheet keeps the rows the game has read.
SHEET_ROWS = tuple(name for name, _frames, _ms in ROWS)


def _study_write(out_dir, clips):
    from ...experiments.girdle_chargen import __main__ as study
    return study.write(out_dir, clips=tuple(clips))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    from ...experiments.girdle_chargen import __main__ as study
    from . import _chargen_study
    return _chargen_study.publish(_study_write, study.character_spec(), target=TARGET_NAME,
                                  metadata=_chargen_study.metadata(ACTOR_METADATA), rows=SHEET_ROWS, out_dir=Path(out_dir))


def render_canonical(out_dir, **opts):
    del opts
    from . import _chargen_study
    return _chargen_study.canonical(_study_write, target=TARGET_NAME, out_dir=out_dir)


def main(argv: list[str] | None = None) -> int:
    from . import _chargen_study
    return _chargen_study.cli(render, TARGET_NAME, "Girdle")(argv)


def render_portraits(out_dir, **opts):
    """Head-and-shoulders portraits from his sheet rows: a still, an idle
    loop, and a speaking loop for his lines."""
    del opts
    from . import _chargen_study
    return _chargen_study.portraits(_study_write, target=TARGET_NAME, out_dir=out_dir, clips={
        "default": ("idle", 8, True),
        "portrait": ("idle", 1, False),
        "speaking": ("talk", 8, True),
    }, still="portrait")


__getattr__ = round_preview(__package__, "girdle")


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}


if __name__ == "__main__":
    raise SystemExit(main())
