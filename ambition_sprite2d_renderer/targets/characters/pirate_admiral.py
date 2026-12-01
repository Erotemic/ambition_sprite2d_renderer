from __future__ import annotations

from pathlib import Path

from PIL import Image

from ._pirate_common import (
    BASE_FRAME, Look, Palette, draw_rig_frame, render_pirate_portraits, render_target,
    render_target_canonical, rows_of,
)

ACTOR_METADATA = {
    "actor": {"character_id": "npc_pirate_admiral", "art_label": None},
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Heavy",
        "traits": [
            "story",
            "humanoid",
            "enemy",
            "combatant",
            "ranged",
            "pirate",
            "admiral",
            "leader",
        ],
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
    "brain": "skirmisher_ranger",
    "actions": {"default_preset": "ranger_arrow"},
    "visual": {"default_pose": "idle"},
    "tags": [
        "story",
        "humanoid",
        "enemy",
        "combatant",
        "ranged",
        "pirate",
        "admiral",
        "leader",
    ],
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
        "muzzle": {
            "source": "explicit.profile.ranged_humanoid",
            "point": {"x": 96.0, "y": 58.0},
        },
        "projectile_origin": {
            "source": "explicit.profile.ranged_humanoid",
            "point": {"x": 96.0, "y": 58.0},
        },
    },
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "traversal.jump": {"animation": "jump", "events": []},
        "traversal.fall": {"animation": "fall", "events": []},
        "action.defense.block": {"animation": "block", "events": []},
        "action.defense.roll": {"animation": "roll", "events": []},
        "reaction.hit": {"animation": "hit", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
        "interaction.use": {"animation": "interact", "events": []},
        "action.melee.primary": {
            "animation": "slash",
            "events": [
                {
                    "t": 0.34,
                    "event": "hitbox_active_start",
                    "source": "explicit.profile.combat_humanoid",
                },
                {
                    "t": 0.58,
                    "event": "hitbox_active_end",
                    "source": "explicit.profile.combat_humanoid",
                },
            ],
        },
        "action.ranged.primary": {
            "animation": "slash",
            "events": [
                {
                    "t": 0.5,
                    "event": "projectile_release",
                    "source": "explicit.profile.ranged_humanoid",
                }
            ],
        },
    },
}


TARGET_NAME = "pirate_admiral"
SHEET_FILES = [f"{TARGET_NAME}_spritesheet.png", f"{TARGET_NAME}_spritesheet.yaml"]
_REVIEW_LOOKS = {
    "human": (
        Palette(
            outline=(26, 28, 35, 255), skin=(168, 124, 88, 255),
            skin_shadow=(112, 76, 48, 255), hat=(28, 31, 41, 255),
            coat=(88, 108, 138, 255), coat2=(146, 165, 191, 255),
            sash=(113, 40, 40, 255), shirt=(214, 205, 182, 255),
            pants=(212, 196, 160, 255), boots=(69, 50, 35, 255),
            metal=(210, 216, 228, 255), gold=(206, 171, 74, 255), accent=(222, 72, 55, 255),
        ),
        Look(build=1.05, headwear="bicorne", band="gold", hair=(40, 32, 34, 255),
             beard="mustache", eyepatch=True, epaulettes=True, skull=True, coat="long"),
    ),
}
CANONICAL_LOOKS = tuple(_REVIEW_LOOKS)


def render(out_dir: str | Path, **opts):
    out_dir = Path(out_dir)
    frame_size = opts.get("frame_size")
    outputs = render_target(TARGET_NAME, out_dir, frame_size=frame_size or (128, 128))
    return [outputs["spritesheet"], outputs["yaml"]]


def render_portraits(out_dir: str | Path, **opts):
    """Painted at portrait resolution -- see `_pirate_common`.

    Without this the registry crops the CANONICAL raster and upscales it, which
    is why every pirate published a soft face.
    """
    return render_pirate_portraits("pirate_admiral", out_dir, quality_scale=opts.get("quality_scale"), kind="pirate_admiral")


def _appearance(look: str | None) -> tuple[Palette, Look] | None:
    if look is not None and look not in _REVIEW_LOOKS:
        raise ValueError(f"{TARGET_NAME}: unknown canonical look {look!r}")
    return _REVIEW_LOOKS.get(look)


def render_frame(animation: str, index: int, *, look: str | None = None,
                 frame_size: tuple[int, int] = BASE_FRAME) -> Image.Image:
    """Draw one pose of the selected look at the published frame size."""
    counts = {row: count for row, count, _ in rows_of(TARGET_NAME)}
    if animation not in counts:
        raise ValueError(f"{TARGET_NAME}: unknown row {animation!r}")
    count = counts[animation]
    if not 0 <= index < count:
        raise ValueError(f"{animation}: frame index must be from 0 through {count - 1}")
    return draw_rig_frame(TARGET_NAME, animation, index, count, frame_size, appearance=_appearance(look))


def render_canonical(out_dir: str | Path, **opts) -> Path:
    look = opts.get("look")
    return render_target_canonical(TARGET_NAME, Path(out_dir), opts.get("frame_size") or BASE_FRAME,
                                   appearance=_appearance(look),
                                   output_name=f"{TARGET_NAME}.{look}" if look is not None else TARGET_NAME)
