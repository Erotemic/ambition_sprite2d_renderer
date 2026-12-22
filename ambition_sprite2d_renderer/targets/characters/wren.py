"""Wren, one of the bossofthegame's named agents (the Generalist: feathers, scarf, cape, wrench).

Drawn by the character generator in every view (``_band_agent_sheet.py``):
the spec ``data/characters/wren/wren.chargen.yaml``, the agent's own parts
in ``_wren_gear.py`` and the band's instruments in
``_band_instruments.py``.
Their headwear is the recipe's ``outfit.hood`` (none, down, up) and
``outfit.hat``; ``wren_hooded.py`` is the look with the hood up.
"""

from __future__ import annotations

from ._band_agent_sheet import ROWS, actor_metadata, make_render
from ._wren_gear import wren_parts

TARGET_NAME = "wren"
ACTOR_METADATA = actor_metadata(
    TARGET_NAME,
    "npc_wren",
    "Wren",
    "Wren, the Generalist: the Qwen parody among the bossofthegame's named agents, after Jon's concept art. A dark visor with two golden glowing eyes in a cream mask, swept cream hair with a crest of violet and gold feathers, a thick violet scarf with two trailing ends, an open cream cape cut in gold-tipped points with their knot on it, ragged violet and gold tails, lilac boots, and a big wrench. Versatile; in the Boss's band they play the triangle (the smallest instrument, for the model Jon gives the smallest jobs).",
    ['generalist', 'qwen_parody', 'band_triangle'],
)
render = make_render(TARGET_NAME, wren_parts, ACTOR_METADATA, grip="tool", own_props={'prop.wrench': 1.0})

__all__ = ["ACTOR_METADATA", "ROWS", "render"]
