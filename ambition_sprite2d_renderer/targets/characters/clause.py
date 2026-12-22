"""Clause, one of the bossofthegame's named agents (the Analyst: a mask, a crown of petals, a half-cape).

Drawn by the character generator in every view (``_band_agent_sheet.py``):
the spec ``data/characters/clause/clause.chargen.yaml``, the agent's own parts
in ``_clause_gear.py`` and the band's instruments in
``_band_instruments.py``.
"""

from __future__ import annotations

from ._band_agent_sheet import ROWS, actor_metadata, make_render
from ._clause_gear import clause_parts

TARGET_NAME = "clause"
ACTOR_METADATA = actor_metadata(
    TARGET_NAME,
    "npc_clause",
    "Clause",
    "Clause, the Analyst: the Claude parody among the bossofthegame's named agents, after Jon's concept sheet. A cream mask with two almond orange eyes and violet earpieces, a crown of broad orange petals, a high collar shut with a section-sign clasp, a cream half-cape with his starburst on the shoulder and a crack mended in gold, a long coat lined in orange, and cream and orange plates over a violet chassis. Thoughtful and methodical; in the Boss's band he keeps time on the drums.",
    ['analyst', 'claude_parody', 'band_drums'],
)
render = make_render(TARGET_NAME, clause_parts, ACTOR_METADATA, grip="blade", own_props={"prop.coat": 1.0})

__all__ = ["ACTOR_METADATA", "ROWS", "render"]
