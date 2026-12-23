"""Geppetto carries a thread spool and plays rhythm guitar."""

from __future__ import annotations

from ._band_agent_sheet import ROWS, actor_metadata, make_render
from ._geppetto_gear import geppetto_parts, head_parts

TARGET_NAME = "geppetto"
ACTOR_METADATA = actor_metadata(
    TARGET_NAME,
    "npc_geppetto",
    "Geppetto",
    "Geppetto wears an ivory mask with cyan eyes. A loop of thread surrounds his top hat. "
    "His plum tailcoat has pink piping and a spool clasp. He conducts with a baton and plays rhythm guitar.",
    ["orchestrator", "gpt_parody", "band_guitar"],
)
render = make_render(
    TARGET_NAME,
    geppetto_parts,
    ACTOR_METADATA,
    head=head_parts,
    # The hat and baton pass below the ground line in a roll.
    frame_bottom_padding=24,
    grip="blade",
    own_props={"prop.baton": 1.0},
)

__all__ = ["ACTOR_METADATA", "ROWS", "render"]
