"""Wren with their hood up, as they travel (``wren.py``)."""

from __future__ import annotations

from ._band_agent_sheet import ROWS, actor_metadata, make_render
from ._wren_gear import wren_parts

TARGET_NAME = "wren_hooded"
ACTOR_METADATA = actor_metadata(
    "wren",
    "npc_hobford_wren",
    "Wren",
    "Wren, the Generalist, on an evening off: their violet hood up over the visor, its edge gold. The rest of their look is that of the `wren` sheet.",
    ["generalist", "qwen_parody", "band_triangle", "hooded"],
)
ACTOR_METADATA["actor"]["actor_id"] = TARGET_NAME
render = make_render("wren", wren_parts, ACTOR_METADATA, grip="tool", own_props={"prop.wrench": 1.0}, target=TARGET_NAME, wear={"hood": "up"})

__all__ = ["ACTOR_METADATA", "ROWS", "render"]
