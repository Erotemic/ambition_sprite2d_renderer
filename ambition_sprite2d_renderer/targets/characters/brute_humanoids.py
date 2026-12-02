"""Registered individuals from the shared brute humanoid family.

The original dedicated cyclops and troll modules retain their canonical IDs.
"""
from ._brute_humanoid import BruteArt
from ._brute_presets import PRESETS, ONI

ART = {p.name: BruteArt(p) for p in PRESETS if p.name != ONI.name}
TARGETS = {name: {'render': art.render, 'actor_metadata': art.ACTOR_METADATA}
           for name, art in ART.items()}
