"""Registry of the procedural character generators.

Each entry names a generator class in ``targets/characters/``.
Load the class when a job selects it.
"""

from __future__ import annotations

from functools import cache
from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..authoring.generator import CharacterGenerator

_GENERATORS = {
    "alice_cryptographer": ("alice_cryptographer", "AliceCryptographerGenerator", {}),
    "boss": ("boss_side", "AISlopZetaGenerator", {}),
    "goblin": ("goblin_side", "SideGoblinGenerator", {}),
    "goblin_enemy": ("goblin_side", "GoblinEnemyGenerator", {}),
    "goblin_spear_enemy": ("goblin_side", "GoblinEnemyGenerator", {"spear": True}),
    "goblin_heavy_enemy": ("goblin_side", "GoblinEnemyGenerator", {"heavy": True}),
    "goblin_bruiser_enemy": ("goblin_side", "GoblinEnemyGenerator", {"heavy": True, "variant": "bruiser"}),
    "goblin_fretjaw_enemy": ("goblin_side", "GoblinEnemyGenerator", {"variant": "fretjaw"}),
    "robot": ("robot_side", "SideRobotGenerator", {}),
    "sandbag": ("sandbag", "SandbagGenerator", {}),
    "toon": ("toon_side", "ToonSideGenerator", {}),
}


def generator_names() -> tuple[str, ...]:
    return tuple(sorted(_GENERATORS))


@cache
def get_generator(target: str) -> CharacterGenerator:
    try:
        module, name, options = _GENERATORS[target]
    except KeyError as ex:
        raise KeyError(
            f"unknown target {target!r}; available={list(generator_names())}"
        ) from ex
    owner = import_module(f"..targets.characters.{module}", __package__)
    return getattr(owner, name)(**options)
