"""Publish Charlie Beagle and his red booties on the same CharacterGen rig."""

from functools import partial
from pathlib import Path

from ...chargen import extras, rig
from ...chargen.body import build
from ...chargen.motion import Clip, Kit, build_library
from ...chargen.spec import Body, CharacterSpec, Outfit, Palette, check
from . import _beagle, _chargen_study

TARGET_NAME = "charley_beagle_svg"
ACTOR_METADATA = {
    "actor": {
        "character_id": "npc_charley_beagle_svg",
        "display_name": "Charlie Beagle",
    },
    "authoring_description": {
        "visual_inspirations": [
            "Charlie wears a mustard field shirt with two rows of dark chevrons.",
            "A white blaze joins the muzzle. White brows and cheek fur frame the face.",
        ],
    },
    "dialogue_hints": {
        "suggested_barks": [
            "I have made a note of that.",
            "Curious. Very curious.",
            "Adapt, please adapt!",
            "That seems evolutionarily unsound.",
            "Oh, good grief... fascinating.",
            "Natural selection at work.",
        ],
        "fallback_dialogue": [
            "I do not enjoy conflict, but I do find it highly instructive.",
            "One notices more by watching quietly than by boasting loudly.",
            "Nature is patient. I am trying to be.",
            "I had hoped for a peaceful walk, yet here we are collecting data.",
        ],
    },
    "body": {
        "body_plan": "AnthroCanidBiped",
        "body_kind": "Standard",
        "mass_class": "Light",
        "traits": [
            "story",
            "combatant",
            "scientist_parody",
            "animal_person",
            "dog",
            "beagle",
            "naturalist",
            "chargen",
        ],
        "locomotion_hint": "Walk",
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": True,
            "climb": None,
            "crawl": None,
            "fly": None,
            "swim": None,
            "use_lifts": True,
            "door_access": ["public"],
        },
        "interactions": {
            "talk": True,
            "trade": None,
            "carry": True,
            "open_doors": ["public"],
        },
    },
    "brain": {"default_preset": "patrol_peaceful"},
    "actions": {"default_preset": "peaceful"},
    "visual": {
        "default_pose": "idle",
        "portrait_style": "dialog_closeup",
        "portrait_source": TARGET_NAME,
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
        "interaction.use": {"animation": "interact", "events": []},
        "action.ability.primary": {
            "animation": "observe",
            "events": [
                {
                    "t": 0.34,
                    "event": "study_start",
                    "source": "charley_beagle_svg.observe",
                },
                {
                    "t": 0.68,
                    "event": "study_complete",
                    "source": "charley_beagle_svg.observe",
                },
            ],
        },
        "action.ability.secondary": {
            "animation": "adapt",
            "events": [
                {
                    "t": 0.50,
                    "event": "adaptation_trigger",
                    "source": "charley_beagle_svg.adapt",
                },
            ],
        },
        "action.melee.primary": {
            "animation": "pounce",
            "events": [
                {
                    "t": 0.42,
                    "event": "hitbox_active_start",
                    "source": "charley_beagle_svg.pounce",
                },
                {
                    "t": 0.76,
                    "event": "hitbox_active_end",
                    "source": "charley_beagle_svg.pounce",
                },
            ],
        },
        "damage.hit": {"animation": "hurt", "events": []},
        "lifecycle.death": {"animation": "death", "events": []},
    },
    "tags": [
        "story",
        "combatant",
        "scientist_parody",
        "animal_person",
        "dog",
        "beagle",
        "naturalist",
        "chargen",
        "charles_darwin_parody",
        "charlie_brown_reference",
        "snoopy_reference",
    ],
}


ROWS = (
    "idle",
    "walk",
    "talk",
    "interact",
    "observe",
    "adapt",
    "pounce",
    "hurt",
    "death",
    "turnaround",
)


def spec(booties=False):
    return check(
        CharacterSpec(
            name="Charlie Beagle",
            base="heavy_male",
            body=Body(
                height_cm=163,
                head=0.176,
                shoulders=1.06,
                chest=1.13,
                waist=1.18,
                hips=1.08,
                belly=0.49,
                limbs=1.12,
                age=0.56,
                rest_hand_style="graceful",
                open_hand_roll="natural",
            ),
            palette=Palette(skin=_beagle.TAN),
            outfit=Outfit(
                top="tshirt",
                sleeves="short",
                neckline="crew",
                top_color="#efb72d",
                bottom="trousers",
                bottom_color="#8a6846",
                shoes="boots",
                shoe_style="chunky",
                shoe_color="#c63a29" if booties else "#57372a",
            ),
        )
    )


def write(out_dir, rows, *, character):
    fig = build(character)
    library = build_library(fig)
    k = Kit(fig)
    rest = k.pose()
    watch = k.pose(
        lean=13, head=(6, 0), face="look_down", rh=k.hand("right", 0.45, 0.25, 0.68)
    )
    call = k.pose(
        lean=-6,
        head=(-10, 0),
        face="happy",
        vis="a",
        rh=k.hand("right", 0.5, -0.41, 0.65),
        open_right=1.0,
    )
    reach = k.pose(
        root=(0.08, 0.07, 0),
        rf=k.bfoot("right", 0.22, 0.78),
        lf=k.bfoot("left", -0.48, 0.74),
        lean=22,
        face="surprised",
        rh=k.hand("right", 0.9, 0.04, 0.2),
        lh=k.hand("left", 0.9, 0.08, 0.2),
    )
    for name, keys in (
        ("observe", [(0, rest), (0.32, watch), (0.73, watch), (1, rest)]),
        ("adapt", [(0, rest), (0.25, watch), (0.48, call), (0.8, call), (1, rest)]),
        (
            "pounce",
            [
                (0, rest),
                (0.23, k.crouch(0.09)),
                (0.45, reach),
                (0.66, reach),
                (0.84, k.crouch(0.06)),
                (1, rest),
            ],
        ),
    ):
        library[name] = Clip(
            name, 10, 75, False, keys, "side" if name == "pounce" else "front_3q"
        )
    with extras.using(_beagle.band, head=_beagle.head_parts):
        return rig.write_character(character, Path(out_dir), rows=rows, library=library)


def render(out_dir, *, booties=False, **opts):
    character = spec(booties)
    return _chargen_study.publish(
        partial(write, character=character),
        character,
        target=TARGET_NAME + ("_booties" if booties else ""),
        metadata=BOOT_METADATA if booties else ACTOR_METADATA,
        rows=ROWS,
        out_dir=out_dir,
    )


def render_portraits(out_dir, **opts):
    return _chargen_study.portraits(
        partial(write, character=spec()),
        target=TARGET_NAME,
        out_dir=out_dir,
        still="portrait",
        clips={
            "default": ("idle", 8, True),
            "portrait": ("idle", 1, False),
            "talking": ("talk", 6, True),
            "observing": ("observe", 6, True),
            "adapted": ("adapt", 6, False),
        },
    )


BOOT_METADATA = {
    **ACTOR_METADATA,
    "actor": {
        "character_id": "npc_" + TARGET_NAME + "_booties",
        "display_name": "Charlie Beagle (booties)",
    },
}
