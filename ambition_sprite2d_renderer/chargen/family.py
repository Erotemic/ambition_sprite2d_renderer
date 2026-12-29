"""Families: a look the generator draws a spec in.

A family is a proportion profile (``Proportions``, read by ``body.py``,
``species.py``, ``draw.py`` and ``wear.py``), a face profile (``FaceStyle``,
read by ``species.py`` and ``headdraw.py``) and a drawing style
(``svgout.Style``: ink, line weights, shading). A spec names its family
(``CharacterSpec.family``); the base and the seed still give the body numbers,
and the family changes how those numbers become a drawing. Every family draws
the same parts, in 3D, in all five views, with the same rig and motion.

``standard`` is the house look. Its default human face uses the smooth
construction. Other families retain their own face defaults. ``crew`` is
the look of the cryptography crew (``targets/characters/crypto_crew.py`` on
``_person_rig``), measured from their published sheets (2026-10-24): a
shorter leg, a longer neck, a wide round head with a large nose, a narrow
body, thick limbs with little taper, large fists, heavy shoes, a heavy
outline in a violet ink, and a cool violet shade with a light rim. They are
grown people, not mascots: the head is not larger than a standard head, and
the eyes are only a little larger.

To add a family, add one row to ``FAMILIES``: its proportions, face and
style. Do not fork a drawing module for it.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, Optional, Tuple

from .svgout import STANDARD, Style


@dataclass(frozen=True)
class Proportions:
    """The body numbers of a family. A fraction of the height is ``H``; of
    the head's height, ``hh``. A multiplier of 1 keeps the standard size."""

    #: How much larger the differences between two builds are drawn: a broad
    #: body becomes this many times as far from the average. 1 is as written.
    exaggerate: float = 1.0

    #: The hip joint's height, as a part of ``H``.
    hip: float = 0.45
    #: Where clothes are worn at the waist (a waistband, a belt, a tucked
    #: hem), as a part of the trunk from the shoulder line down to the hip
    #: joint. The body's narrowest line is at 0.62 of it.
    belt: float = 0.78
    #: The base of the neck and the shoulder line under the chin, as parts
    #: of ``hh``.
    neck_base: float = 0.17
    shoulder_drop: float = 0.4
    #: Multipliers: the head's height; its width and its depth (every
    #: species' head).
    head: float = 1.0
    head_width: float = 1.0
    head_depth: float = 1.0
    #: Multipliers: the neck's radius; the shoulders' half-width; the width
    #: of the chest, the waist and the hips.
    neck_r: float = 1.0
    shoulders: float = 1.0
    torso: float = 1.0
    #: Sagittal trunk thickness and stance width, independently of torso width.
    torso_depth: float = 1.0
    hip_spread: float = 1.0
    #: Multipliers: the arm's radii (shoulder, elbow, wrist) and its length.
    arm_r: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    arms: float = 1.0
    #: The least ``limbs`` that its arms and its lower legs are drawn with. An
    #: exaggerated slim build has twigs without it, under a heavy line.
    least_limbs: Tuple[float, float] = (0.0, 0.0)
    #: How far a hanging arm goes out from the body, in degrees.
    arm_splay: float = 10.0
    #: Strength of the anatomical limb contours.
    limb_form: float = 1.0
    #: Multipliers: the leg's radii (thigh, knee, calf, ankle).
    leg_r: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    #: Multipliers: the fist's size; a foot or a shoe's length, width and
    #: height.
    hand: float = 1.0
    #: Longitudinal hand scale (also moves the grip attachment).
    hand_length: float = 1.0
    foot: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    #: Distance a planted foot moves back, in leg lengths.
    walk_stride: float = 0.68
    walk_bob: float = 0.012
    walk_arm_swing: float = 0.28


@dataclass(frozen=True)
class FaceStyle:
    """How a family draws a face. Multipliers of the standard sizes."""

    #: The eye's width, and its height as a part of its width.
    eye: float = 1.0
    eye_open: float = 1.0
    #: ``iris``: a coloured iris with a pupil, cut by the lids. ``dot``: a
    #: small dark pupil with a catch-light on the white (``iris`` is then the
    #: pupil's size).
    pupil: str = "iris"
    iris: float = 1.0
    #: The brows' weight; the nose's length and width (human).
    brow: float = 1.0
    nose: float = 1.0
    nose_width: float = 1.0
    #: The mouth's width, and the weight of its line.
    mouth: float = 1.0
    lip: float = 1.0
    #: A woman's upper lash line and its outer flick: a multiplier of their
    #: weight and length.
    lash: float = 1.0
    #: The colour of the mouth line (human), with a light line on the lower
    #: lip under it. ``None``: the standard lines.
    lip_color: Optional[str] = None
    #: ``outlined``: the eye has one thin line all round it, no outer flick,
    #: and a tall pupil in the iris. ``standard``: a lash line on top.
    eye_style: str = "standard"
    #: ``line``: the nose is one line down its shadow side and a short foot.
    nose_style: str = "standard"
    #: Draw the ``smooth`` face as a hand-inked cartoon: flat colours, one
    #: ink line round the eye, one highlight, and no modelled skin planes on
    #: the lids and the nose.
    cartoon: bool = False
    #: Pointed outer ear, independently of size and angle.
    ear_point: float = 0.0
    #: Use the actual hair material for thick pale brows when desired.
    brow_color: str = "dark"
    #: The ink of the head and the face (the skin's outline, the eye lines).
    #: ``None``: the style's ink.
    ink: Optional[str] = None


@dataclass(frozen=True)
class Family:
    key: str
    description: str
    body: Proportions = field(default_factory=Proportions)
    face: FaceStyle = field(default_factory=FaceStyle)
    style: Style = STANDARD
    #: The package that draws it: ``""`` is ``draw``, ``toon`` is ``toon``.
    drawing: str = ""
    #: How far a wrist bends to point a held item (degrees). The item turns in
    #: the fist for the rest. ``None``: the hand turns the whole way with it.
    wrist: Optional[float] = None
    #: How far in front of the chest, in arm lengths, a guard is held lower
    #: than ``motion`` authors it. Those guards are at the cheek of a small
    #: head, which is the mouth of a large one.
    low_guard: float = 0.0


#: The ink of the crew (``_ai_era_kit.OUTLINE``, (34, 22, 48)).
CREW_INK = "#221630"

FAMILIES: Dict[str, Family] = {
    "standard": Family("standard", "The house look: about 6.5 heads, a thin outline, a warm shade."),
    "crew": Family(
        "crew",
        "The look of the cryptography crew: a shorter leg and a longer neck, a wide round head with a large nose, a narrow "
        "body, thick limbs, large fists and heavy shoes; a heavy violet outline, a cool shade and a light rim.",
        body=Proportions(
            # 168 cm is 108 px: the hips 48 px up, the neck 24 px under the crown.
            hip=0.448,
            neck_base=0.3,
            shoulder_drop=0.52,
            head=1.12,
            # A crew head is about as wide as it is high (front: 20 px of 121).
            head_width=1.22,
            head_depth=1.08,
            neck_r=0.95,
            # Front: 25 px across the arms of 121.
            shoulders=0.84,
            torso=0.9,
            # Sleeve 6.8 / 5.8 / 5.0 px; arm 37 px of 108.
            arm_r=(1.12, 1.25, 1.45),
            arms=1.05,
            arm_splay=5.0,
            limb_form=0.45,
            # Trouser leg 7.4 / 6.2 / 5.4 px: a tube, no calf.
            leg_r=(0.8, 1.02, 0.95, 1.3),
            hand=1.28,
            foot=(0.98, 1.35, 1.3),
        ),
        # Large features, so that a face reads at game size (168 cm is 108 px).
        face=FaceStyle(eye=1.75, eye_open=1.6, pupil="dot", iris=0.72, brow=2.4, nose=2.2, nose_width=1.4, mouth=1.25, lip=1.3,
                       cartoon=True),
        style=Style(key="crew", ink=CREW_INK, outline=1.9, fine=2.5, shade_tint="#281446", shade_mix=1.16, shade_band=1.7, rim=0.12,
                    rim_mix=0.3),
    ),
    # Alice v2 (``targets/characters/alice_v2.py``) stands beside Bob, who is
    # drawn by hand (``data/characters/bob/bob.svg``): his warm near-black
    # ink at about his line weight, and a face as large as the first Alice's
    # at game size.
    "cast": Family(
        "cast",
        "The look of the hand-drawn cast beside Bob: a larger head with large features that read on a phone (an adult's, not a "
        "mascot's), a heavy warm near-black outline.",
        body=Proportions(head=1.22, head_width=0.95),
        face=FaceStyle(eye=1.7, eye_open=1.0, pupil="iris", iris=1.2, brow=0.95, nose=0.85, nose_width=0.8, mouth=1.1, lip=1.8, lash=1.25,
                       lip_color="#9e535a", eye_style="outlined", nose_style="line", ink="#5a3d44"),
        style=Style(key="cast", ink="#14110f", outline=1.1, fine=1.45),
    ),
}

# Upright, heavily rounded pinnipeds retain the common articulation and
# garment surfaces, but have a long barrel trunk and short paddle limbs.
FAMILIES["pinniped"] = Family(
    "pinniped", "Broad rounded body, nearly buried neck and short paddle limbs.",
    body=Proportions(hip=.112, belt=.34, neck_base=-.29, shoulder_drop=-.22,
                     head=1.55, head_width=1.24, head_depth=1.17,
                     neck_r=1.34, shoulders=2.12, torso=2.27,
                     torso_depth=2.13, hip_spread=1.53,
                     arm_r=(1.47,1.38,1.75), arms=.55, arm_splay=17.,
                     leg_r=(1.05,.96,.90,1.10), hand_length=.86,
                     foot=(.88,1.95,.85), walk_stride=.105,
                     walk_bob=.008, walk_arm_swing=.14),
    face=FaceStyle(brow=1.0),
    style=Style(key="pinniped", ink="#20243f", outline=1.28, fine=1.35,
                shade_tint="#25366b", shade_band=1.05, rim=.14, rim_mix=.30),
)

# A tailored sibling of crew: keep its violet ink and face vocabulary, but
# leave room for elegant limbs and fitted clothing rather than heavy fists.
FAMILIES["crew_tailored"] = replace(
    FAMILIES["crew"], key="crew_tailored",
    description="Crew ink with a shorter neck, tapered limbs and lighter hands and boots.",
    body=replace(FAMILIES["crew"].body, neck_base=.19, shoulder_drop=.43,
                 shoulders=.91, arm_r=(1.02,1.06,1.12), limb_form=.80,
                 hand=.98, hand_length=1.04, foot=(.86,.92,.90), leg_r=(.80,.98,.92,.98)),
)

# A mountain of a person in the crew's ink: short legs set wide, forearms and
# fists as thick as another person's calf.
FAMILIES["crew_giant"] = replace(
    FAMILIES["crew"], key="crew_giant",
    description="Crew ink on a barrel of a body: a thick neck, very heavy forearms and fists, short legs set wide.",
    body=replace(FAMILIES["crew"].body, hip=.41, belt=.76, neck_base=.12, shoulder_drop=.36, neck_r=1.55, shoulders=1.12,
                 torso=1.12, torso_depth=1.15, hip_spread=1.55, arm_r=(1.25, 1.62, 1.62), arms=1.0, arm_splay=13.0, limb_form=.9,
                 hand=1.46, foot=(1.12, 1.55, 1.3)),
)

# The cartoon look, drawn by its own package (``toon``), with builds that differ
# at a glance. ``head`` gives an adult the ratio of Alice and of Bob, who stand
# in the same rooms (Jon, 2026-12-28; it was 1.44). A record of a small person
# (a child, a dwarf, a gnome) states a larger ``body.head``.
FAMILIES["toon"] = Family(
    "toon",
    "A cartoon in the pen of the scenery: a bold contour, flat colour, a hard shade, and strong builds and faces.",
    drawing="toon",
    body=Proportions(exaggerate=2.0, hip=.43, belt=.80, neck_base=.05, shoulder_drop=.19, head=1.16, neck_r=1.0, shoulders=1.16, torso=1.18, torso_depth=1.18,
                     arm_r=(1.03, 1.18, 1.30), least_limbs=(.92, .80), arms=.98, arm_splay=12.0, leg_r=(1.06, 1.16, 1.14, 1.28), hand=1.28, foot=(1.12, 1.2, 1.2),
                     # A natural step. With a short one the legs whirl at the pace of a street.
                     walk_stride=1.10, walk_arm_swing=.42),
    face=FaceStyle(cartoon=True),
    style=Style(key="toon", ink="#2a1428", outline=1.5),
    wrist=32.0,
    low_guard=.36,
)

# The void (Fia's embraced form, `targets/characters/fia.py`): black and white,
# never colour. The cast's body and face, so a cast character and its void
# form share one rig and one set of poses; inked in white on black, its shade
# toward black and a white rim on the lit edge.
FAMILIES["void"] = Family(
    "void",
    "The look of the void: the cast's body and face, inked in white on near-black, with a white rim on the lit edge.",
    body=FAMILIES["cast"].body,
    face=replace(FAMILIES["cast"].face, lip_color="#e9e9e9", ink="#f4f4f4"),
    style=Style(key="void", ink="#f4f4f4", outline=1.25, fine=1.3, shade_tint="#000000", shade_mix=1.6, rim=0.11, rim_mix=0.9),
)

# Compact adult fey. Keep the standard joint and garment construction.
FAMILIES["gnome"] = Family(
    "gnome",
    "A short, stocky adult with a large head, short legs, broad hands and boots.",
    body=Proportions(
        hip=0.245, belt=0.76, neck_base=0.035, shoulder_drop=0.12,
        head=1.90, head_width=1.24, head_depth=1.01,
        neck_r=1.16, shoulders=1.53, torso=1.49,
        arm_r=(1.27, 1.30, 1.38), arms=0.80, arm_splay=17.0,
        leg_r=(1.08, 1.11, 1.16, 1.26), hand=1.42, hand_length=1.30,
        foot=(1.33, 1.42, 1.03),
    ),
    face=FaceStyle(eye=1.30, eye_open=1.13, nose=1.62, nose_width=1.33,
                   brow=1.30, mouth=1.05, lash=0.8, ear_point=0.83,
                   nose_style="bulb", brow_color="hair"),
    style=Style(key="gnome", ink="#30251f", outline=0.95, fine=1.02,
                shade_tint="#493329", shade_mix=1.0),
)

# Dwarves are compact adults, rather than scaled-down humans or enlarged gnomes.
# Body and face knobs in the normal spec still vary each individual.
FAMILIES["dwarf"] = Family(
    "dwarf",
    "A broad, deep-chested adult with short sturdy legs, large hands and work boots.",
    body=Proportions(
        hip=0.31, belt=0.79, neck_base=0.06, shoulder_drop=0.19,
        head=1.36, head_width=1.27, head_depth=1.08,
        neck_r=1.25, shoulders=1.54, torso=1.48, torso_depth=1.40,
        hip_spread=1.43, arm_r=(1.30, 1.37, 1.41), arms=0.91,
        arm_splay=15.0, limb_form=1.10,
        leg_r=(1.27, 1.26, 1.28, 1.30), hand=1.42, hand_length=1.16,
        foot=(1.25, 1.33, 1.05),
        walk_stride=.30, walk_bob=.008, walk_arm_swing=.20,
    ),
    face=FaceStyle(eye=1.24, eye_open=1.03, brow=1.44, nose=1.44,
                   nose_width=1.34, mouth=1.10, brow_color="hair"),
    style=Style(key="dwarf", ink="#28211d", outline=0.92, fine=1.05,
                shade_tint="#49352b", shade_mix=1.0),
)

DEFAULT = "standard"


def family_of(spec) -> Family:
    """The family of ``spec``."""
    return FAMILIES[getattr(spec, "family", DEFAULT) or DEFAULT]


def family_named(key: Optional[str]) -> Family:
    if key is None:
        return FAMILIES[DEFAULT]
    if key not in FAMILIES:
        raise ValueError(f"unknown family {key!r}; one of {sorted(FAMILIES)}")
    return FAMILIES[key]


__all__ = ["CREW_INK", "DEFAULT", "FAMILIES", "FaceStyle", "Family", "Proportions", "family_named", "family_of"]


def face_construction(spec) -> str:
    """Resolve the default face construction for a family and species."""
    mode = spec.face.construction
    if mode != "auto":
        return mode
    return "smooth" if spec.family in ("standard", "dwarf") and spec.head.species == "human" else "classic"
