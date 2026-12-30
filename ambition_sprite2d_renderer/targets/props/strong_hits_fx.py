"""What flies off a heavy hit, for each fighter of the Smash game.

One row for each fighter: a hard flash, thick rays, and small things of the fighter's own that fly out.
The heavy line belongs to the game, and `smash_rules.ron` (`strong_hits`) says which row a fighter has.
A new fighter is one line in :data:`HITS`; a new thing that flies is one outline in :data:`SHAPES`.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "strong_hits_fx"
FRAME_SIZE = (192, 192)
MIDDLE = 96.0
FRAME_MS, COUNT = 34, 11
INK, WHITE = (30, 20, 38), (255, 252, 240)


def _ring(points: int, inner: float, turn: float = 0.0):
    """A star of `points` arms, or a plain shape when `inner` is 1."""
    steps = points * (1 if inner == 1 else 2)
    return [((1.0 if inner == 1 or k % 2 == 0 else inner) * math.cos(turn + math.tau * k / steps),
             (1.0 if inner == 1 or k % 2 == 0 else inner) * math.sin(turn + math.tau * k / steps)) for k in range(steps)]


#: Outlines about (0, 0), about one unit in size. `+x` is the way they fly.
SHAPES = {
    "square": [(-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)],
    "triangle": _ring(3, 1),
    "bolt": _ring(6, 1),
    "coin": _ring(14, 1),
    "star": _ring(5, 0.45),
    "glint": _ring(4, 0.28),
    "cog": [(r * math.cos(a), r * math.sin(a)) for k in range(8) for r, a in ((0.72, math.tau * (k - 0.28) / 8), (1.0, math.tau * (k - 0.16) / 8), (1.0, math.tau * (k + 0.16) / 8), (0.72, math.tau * (k + 0.28) / 8))],
    "shard": [(1.3, 0.0), (-0.3, -0.5), (-0.9, 0.1), (-0.2, 0.45)],
    "claw": [(1.5, 0.1), (0.3, -0.42), (-1.2, -0.5), (-0.2, 0.0), (-1.0, 0.3), (0.4, 0.28)],
    "drop": [(-1.2, 0.0), (0.0, -0.55), (0.55, -0.62), (0.95, -0.3), (1.0, 0.1), (0.8, 0.5), (0.4, 0.65), (0.0, 0.5)],
    "flame": [(1.4, 0.0), (0.4, -0.35), (0.1, -0.75), (-0.5, -0.55), (-0.9, 0.0), (-0.5, 0.6), (0.2, 0.55), (0.3, 0.2)],
    "feather": [(1.3, 0.0), (0.7, -0.38), (-0.4, -0.42), (-0.7, -0.12), (-1.3, 0.0), (-0.7, 0.12), (-0.4, 0.42), (0.7, 0.38)],
    "leaf": [(1.2, 0.0), (0.3, -0.6), (-0.8, -0.4), (-1.2, 0.0), (-0.8, 0.4), (0.3, 0.6)],
    "heart": [(-1.0, 0.0), (0.1, -0.9), (0.75, -0.85), (0.95, -0.4), (0.6, 0.0), (0.95, 0.4), (0.75, 0.85), (0.1, 0.9)],
    "cross": [(-0.3, -1), (0.3, -1), (0.3, -0.3), (1, -0.3), (1, 0.3), (0.3, 0.3), (0.3, 1), (-0.3, 1), (-0.3, 0.3), (-1, 0.3), (-1, -0.3), (-0.3, -0.3)],
    "tick": [(-1.2, -0.24), (1.2, -0.24), (1.2, 0.24), (-1.2, 0.24)],
    "card": [(-0.62, -0.9), (0.62, -0.9), (0.62, 0.9), (-0.62, 0.9)],
    "crescent": [(0.9 * math.cos(a), 0.95 * math.sin(a)) for a in (-1.7, -1.1, -0.5, 0.0, 0.5, 1.1, 1.7)] + [(0.45 * math.cos(a), 0.78 * math.sin(a)) for a in (1.3, 0.6, 0.0, -0.6, -1.3)],
}

#: For each fighter: what flies, how many, the two colours of the things, and the two of the rays.
HITS = {
    "scout": ("tick", 8, (70, 224, 238), (240, 252, 255), (30, 150, 200), (150, 244, 255)),
    "george": ("square", 8, (60, 190, 110), (236, 240, 236), (24, 120, 80), (150, 240, 170)),
    "mary_o": ("star", 8, (250, 206, 50), (232, 60, 56), (214, 44, 44), (255, 230, 120)),
    "avec": ("triangle", 9, (240, 110, 60), (252, 214, 90), (170, 50, 90), (255, 170, 90)),
    "admiral": ("coin", 8, (244, 190, 60), (214, 140, 36), (120, 40, 36), (255, 214, 110)),
    "oni": ("flame", 9, (232, 40, 24), (255, 150, 40), (60, 8, 12), (240, 60, 30)),
    "alice": ("card", 8, (250, 250, 255), (70, 170, 220), (30, 100, 170), (150, 224, 255)),
    "bob": ("cog", 7, (190, 200, 214), (240, 150, 50), (160, 80, 30), (255, 190, 90)),
    "oiler": ("drop", 9, (44, 40, 62), (110, 90, 170), (36, 30, 60), (226, 180, 70)),
    "fia": ("flame", 8, (250, 70, 60), (255, 230, 200), (150, 14, 30), (255, 110, 90)),
    "galwah": ("shard", 9, (36, 62, 140), (236, 236, 250), (24, 36, 96), (120, 160, 240)),
    "mallory": ("crescent", 9, (214, 24, 50), (250, 196, 70), (60, 6, 20), (236, 50, 70)),
    "eve": ("shard", 10, (176, 110, 250), (150, 240, 250), (96, 40, 170), (220, 190, 255)),
    "pca": ("square", 10, (120, 236, 90), (40, 60, 50), (24, 110, 60), (190, 255, 140)),
    "goblin": ("claw", 7, (120, 200, 70), (236, 240, 190), (50, 100, 40), (200, 240, 110)),
    "emmy": ("crescent", 8, (240, 120, 170), (120, 170, 250), (150, 50, 120), (255, 190, 220)),
    "carl": ("star", 9, (255, 226, 130), (130, 150, 250), (50, 40, 130), (190, 200, 255)),
    "clerk": ("tick", 12, (246, 226, 180), (90, 70, 60), (120, 80, 50), (255, 226, 150)),
    "gnu_ton": ("leaf", 8, (110, 190, 70), (226, 56, 50), (110, 60, 30), (240, 190, 90)),
    "ramen": ("coin", 9, (255, 226, 150), (240, 110, 60), (190, 70, 30), (255, 220, 130)),
    "clause": ("glint", 8, (255, 240, 190), (220, 60, 60), (150, 30, 40), (255, 226, 150)),
    "geppetto": ("cross", 7, (224, 170, 100), (140, 80, 50), (110, 60, 36), (250, 210, 140)),
    "wren": ("bolt", 8, (200, 212, 226), (250, 160, 60), (60, 90, 120), (180, 226, 250)),
    "sybil": ("leaf", 9, (246, 190, 62), (255, 240, 184), (150, 80, 24), (255, 214, 100)),
    "pointed": ("triangle", 8, (250, 90, 110), (255, 230, 236), (150, 24, 60), (255, 160, 170)),
    "projectile": ("bolt", 8, (80, 170, 250), (230, 244, 255), (24, 80, 170), (150, 214, 255)),
    "pugnacious": ("square", 8, (250, 160, 50), (255, 240, 200), (170, 70, 20), (255, 206, 110)),
    "director": ("card", 8, (244, 240, 230), (60, 58, 70), (50, 48, 60), (240, 236, 220)),
    "performer": ("star", 9, (250, 110, 200), (255, 226, 120), (130, 30, 120), (255, 180, 230)),
    "officer": ("glint", 8, (90, 140, 250), (250, 80, 80), (30, 50, 130), (170, 200, 255)),
    "medic": ("cross", 8, (236, 50, 60), (255, 250, 250), (150, 20, 36), (255, 190, 190)),
}
ROWS = [(f"strong_hit_{who}", COUNT, FRAME_MS) for who in HITS]
#: The sheet is in memory only while one of these is in the room.
OWNERS = ["player_robot_v3", "smash_george_booul", "mary_o_tall", "avecicicic_runner", "npc_pirate_admiral", "npc_ninja_shadow_oni_leader", "npc_alice", "npc_bob",
          "npc_oiler", "npc_fia", "npc_galwah", "npc_mallory", "npc_eve", "perfect_cellular_automaton", "goblin", "npc_emmy_noether", "npc_carl_stargan",
          "special_patent_clerk", "npc_gnu_ton", "npc_ramen_nujan", "npc_clause", "npc_geppetto", "npc_wren", "npc_sybil", "pointed_polygon", "projectile_polygon",
          "pugnacious_polygon", "director", "performer", "officer", "medic"]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": OWNERS, "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_strong_hits_fx", "display_name": "Heavy Hits"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "overlay"],
}


def _place(outline, x, y, size, turn):
    c, s = math.cos(turn), math.sin(turn)
    return [(x + size * (u * c - v * s), y + size * (u * s + v * c)) for u, v in outline]


def _spike(angle, near, far, half):
    """A ray that is wide in its middle and sharp at both ends."""
    c, s = math.cos(angle), math.sin(angle)
    at = lambda along, side: (MIDDLE + along * c - side * s, MIDDLE + along * s + side * c)
    belly = near + 0.35 * (far - near)
    return [at(near, 0), at(belly, -half), at(far, 0), at(belly, half)]


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    what, many, first, second, dark, bright = HITS[row.removeprefix("strong_hit_")]
    seed = list(HITS).index(row.removeprefix("strong_hit_"))
    t = index / (count - 2)
    # The flash: two frames, and it is as hard as the hit.
    if index < 3:
        size = (30, 38, 24)[index]
        turn = 0.3 * seed + 0.35 * index
        for grow, color in ((1.24, INK), (1.06, bright), (0.7, WHITE)):
            c.poly(_place(_ring(8, 0.5), MIDDLE, MIDDLE, size * grow, turn), color, 1.0)
    # Thick rays, long and short by turns.
    gone = 1 - (1 - t) ** 2.2
    if index < count - 3:
        for k in range(10):
            angle = 0.4 * seed + math.tau * k / 10
            reach = (82 if k % 2 == 0 else 58) * (0.55 + 0.45 * min(1.0, (index + 1) / 3))
            near = 14 + (reach - 16) * gone
            half = (6.4 if k % 2 == 0 else 4.4) * (1 - t) ** 1.2
            if half > 0.7:
                c.poly(_spike(angle, near - 3, reach + 4, half + 2.0), dark, 1.0)
                c.poly(_spike(angle, near, reach, half), bright, 1.0)
    # The fighter's own things fly out, turn, and get small at the end.
    outline = SHAPES[what]
    for k in range(many):
        angle = 0.9 * seed + math.tau * (k + 0.5) / many + 0.24 * math.sin(k * 2.3 + seed)
        far = (30 + 46 * (0.7 + 0.3 * math.sin(k * 1.9 + seed) ** 2) * (1 - (1 - t) ** 2.4))
        x, y = MIDDLE + far * math.cos(angle), MIDDLE + far * math.sin(angle) + 10 * t * t
        size = (8.4 + 1.8 * (k % 3)) * min(1.0, 0.6 + index * 0.25) * min(1.0, (1 - t) * 2.6)
        if size < 1.2:
            continue
        turn = angle + (0.0 if what in ("claw", "flame", "drop", "tick") else 3.2 * t * (1 if k % 2 else -1))
        shape = _place(outline, x, y, size, turn)
        c.poly(_place(outline, x, y, size + 2.6, turn), INK, 1.0)
        c.poly(shape, (first, second)[k % 2], 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
