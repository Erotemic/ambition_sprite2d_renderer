"""Chairman Quison, the kitchen general of the Noodle Dimension.

His CharGen study (``experiments/quison_chargen``) draws him; this module
publishes it.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from ...experiments.quison_chargen import __main__ as study
from . import _chargen_study

TARGET_NAME = "quison"
_TRAITS = ["noodle", "peaceful", "chef"]
ACTOR_METADATA = {
    "actor": {"character_id": "npc_quison", "display_name": "Chairman Quison"},
    "visual": {"default_pose": "idle"},
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Heavy", "traits": _TRAITS, "locomotion_hint": "Walk"},
    "capabilities": {
        "traversal": {"walk": True, "jump": None, "climb": None, "fly": None, "swim": None, "crawl": None, "use_lifts": True, "door_access": ["public"]},
        "interactions": {"talk": True, "trade": None, "carry": None, "open_doors": ["public"]},
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "tags": _TRAITS,
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
        "interaction.use": {"animation": "interact", "events": []},
    },
    "authoring_description": "The chairman of the Kitchen Arena: a mountain of a man in a cook's apron, with a grand manner and a laugh from the belly. "
                             "His showmanship starts from the televised cooking contests; the person is the maintainer's own design.",
    "gameplay_description": "Judges the contests of the Kitchen Arena under the drying racks of Brothlehem.",
    "dialogue_hints": {"barks": []},
}


def _write(out_dir, clips):
    return study.write(out_dir, clips=tuple(clips))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    return _chargen_study.publish(_write, study.character_spec(), target=TARGET_NAME, metadata=ACTOR_METADATA, rows=study.ROWS, out_dir=Path(out_dir))


def render_canonical(out_dir, **opts) -> Path:
    del opts
    return _chargen_study.canonical(_write, target=TARGET_NAME, out_dir=out_dir)


def render_portraits(out_dir, **opts) -> List[Path]:
    del opts
    return _chargen_study.portraits(_write, target=TARGET_NAME, out_dir=out_dir, still="portrait", clips={
        "default": ("idle", 8, True), "portrait": ("idle", 1, False), "speaking": ("talk", 9, True)})


TARGETS = {TARGET_NAME: {"render": render, "render_canonical": render_canonical, "render_portraits": render_portraits, "actor_metadata": ACTOR_METADATA}}
