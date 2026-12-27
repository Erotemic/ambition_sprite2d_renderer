"""Sybil, and the associates she staffs her firm with: each of them is her.

The sheets are drawn by her CharGen study (``experiments/sybil_chargen``): her
own drawn face and hair on the shared rig. ``LOOKS`` there has the clothes and
the head of each body; this module publishes one target for each.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from ...experiments.sybil_chargen import __main__ as study
from . import _chargen_study

#: The rows that the game reads.
ROWS = ("idle", "walk", "talk", "interact", "hit", "death", "attack_side", "fight_idle", "fight_walk", "front", "front_talk")
#: The two who live over the lecture hall go to bed there.
BED_ROWS = {target: ("sleep_start", "sleep", "wake") for target in ("sybil_reception", "sybil_client")}
WORK = {
    "sybil": "Sybil owns a discreet-services firm in Capital and staffs all of it herself: one woman in many bodies. The name comes from the Sybil attack, "
             "in which one actor presents many identities to a system that counts heads.",
    "sybil_reception": "Keeps the front desk of Sybil & Associates.",
    "sybil_client": "A satisfied client of Sybil & Associates, until half past five.",
    "sybil_guard": "Stands at the foot of the stair of Sybil & Associates.",
    "sybil_director": "Directs a paid audience for Sybil & Associates.",
    "sybil_mother": "Is somebody's mother on Sundays, from seven until ten.",
    "sybil_brother": "Is somebody's brother for the evening, with a moustache.",
    "sybil_blue": "Makes up a crowd or a queue for Sybil & Associates, in blue.",
    "sybil_red": "Makes up a crowd or a queue for Sybil & Associates, in red.",
    "sybil_green": "Makes up a crowd or a queue for Sybil & Associates, in green.",
    "sybil_tank": "Floats asleep in the tank of the private room, in a wetsuit. She is the main one: the others bring their days back to her.",
    "sybil_rose": "Makes up a crowd or a queue for Sybil & Associates, in rose.",
}


def _metadata(target: str) -> dict:
    traits = ["hub", "peaceful", "cryptography_crew", "many_identities"]
    return {
        "actor": {"character_id": f"npc_{target}", "display_name": "Sybil"},
        "visual": {"default_pose": "idle"},
        "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Medium", "traits": traits, "locomotion_hint": "Walk"},
        "capabilities": {
            "traversal": {"walk": True, "jump": None, "climb": None, "fly": None, "swim": None, "crawl": None, "use_lifts": True, "door_access": ["public"]},
            "interactions": {"talk": True, "trade": None, "carry": None, "open_doors": ["public"]},
        },
        "brain": {"default_preset": "patrol_peaceful"},
        "actions": {"default_preset": "peaceful"},
        "tags": traits,
        "animation_bindings": {
            "default": {"animation": "idle", "events": []},
            "locomotion.walk": {"animation": "walk", "events": []},
            "interaction.talk": {"animation": "talk", "events": []},
            "interaction.use": {"animation": "interact", "events": []},
        },
        "authoring_description": WORK[target],
        "gameplay_description": "Shares one mind and one budget of attention with every other Sybil.",
        "dialogue_hints": {"barks": []},
    }


def _entry(target: str) -> dict:
    metadata = _metadata(target)

    def write(out_dir, clips):
        return study.write(out_dir, look=target, clips=tuple(clips))

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        return _chargen_study.publish(write, study.character_spec(target), target=target, metadata=metadata, rows=ROWS + BED_ROWS.get(target, ()), out_dir=Path(out_dir))

    def render_canonical(out_dir, **opts) -> Path:
        del opts
        return _chargen_study.canonical(write, target=target, out_dir=out_dir)

    def render_portraits(out_dir, **opts) -> List[Path]:
        del opts
        return _chargen_study.portraits(write, target=target, out_dir=out_dir, still="portrait", clips={
            "default": ("idle", 8, True), "portrait": ("idle", 1, False), "speaking": ("talk", 8, True)})

    return {"render": render, "render_canonical": render_canonical, "render_portraits": render_portraits, "actor_metadata": metadata}


TARGETS = {target: _entry(target) for target in study.LOOKS}
