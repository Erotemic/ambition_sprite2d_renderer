"""The Gram Reaper's basis crystals that never break: a blow makes each one
slide, across, upright, or both. Its arrows and its colour say which
(`_basis_crystal.py`)."""
from __future__ import annotations

from ._basis_crystal import Gem, target

TARGET_NAME = "gram_reaper_basis_anchor"
GEMS = {gem.name: gem for gem in (
    Gem(TARGET_NAME, "Basis Anchor", (0,), ((22, 34, 112), (40, 70, 178), (74, 122, 232), (156, 200, 255))),
    Gem(TARGET_NAME + "_rise", "Rising Basis", (1,), ((66, 18, 102), (116, 40, 168), (174, 82, 226), (236, 178, 255))),
    Gem(TARGET_NAME + "_free", "Free Basis", (0, 1), ((8, 66, 78), (16, 118, 122), (44, 178, 166), (160, 246, 222))),
)}
TARGETS = {name: target(gem) for name, gem in GEMS.items()}
