"""The Gram Reaper's breakable basis crystal (`_basis_crystal.py`)."""
from __future__ import annotations

from ._basis_crystal import Gem, target

TARGET_NAME = "gram_reaper_basis_node"
GEM = Gem(TARGET_NAME, "Basis Node", (), ((52, 88, 158), (84, 146, 216), (138, 204, 246), (208, 240, 255)))
TARGETS = {TARGET_NAME: target(GEM)}
