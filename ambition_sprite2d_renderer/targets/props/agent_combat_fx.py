"""The combat effects for Clause and Wren. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import WHITE, Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "agent_combat_fx"
FRAME_SIZE = (200, 200)
ORIGIN = (100.0, 100.0)
ROWS = [
    ("clause_ward", 12, 32), ("clause_finger_ring", 9, 30), ("clause_chop_spark", 9, 28), ("clause_triangle", 14, 40), ("clause_report_panel", 16, 60),
    ("wren_bolts", 11, 32), ("wren_wrench_ring", 10, 28), ("wren_floor_crack", 11, 34), ("wren_feathers", 14, 36),
]
FX = {"cue_family": "agent_combat", "residency": "Core", "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_agent_combat_fx", "display_name": "Agent Combat Effects"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "agent", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "agent", "overlay"],
}

GOLD = (255, 178, 58)
AMBER = (232, 104, 32)
PALE = (255, 240, 196)
VIOLET = (146, 96, 222)
STEEL = (214, 218, 236)


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def _triangle(radius: float, turn: float = 0.0):
    return [polar(ORIGIN, -math.pi / 2 + turn + i * math.tau / 3, radius) for i in range(3)]


def _outline(c: Effect, pts, width: float, color, alpha: float, core=PALE) -> None:
    for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
        c.line([a, b], color, width * 2.2, alpha * 0.55)
        c.line([a, b], core, width, alpha)


def _squares(c: Effect, seed: int, t: float, reach: float, color, alpha: float) -> None:
    """Small square chips that leave the centre: Clause's bits."""
    for p in particles(seed, 14):
        d = (0.35 + 0.65 * p.speed) * reach * smoothstep(t)
        x, y = polar(ORIGIN, p.angle, d)
        s = (1.8 + 3.0 * p.size) * (1.0 - 0.7 * t)
        c.poly([(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], color if p.tone < 0.6 else PALE, alpha)


def _rays(c: Effect, t: float, count: int, inner: float, outer: float, color, alpha: float, turn: float = 0.0, width: float = 2.4) -> None:
    for i in range(count):
        a = turn + i * math.tau / count
        r0 = inner + (outer - inner) * smoothstep(t) * 0.8
        r1 = inner + (outer - inner) * min(1.0, 0.35 + smoothstep(t))
        c.ribbon([polar(ORIGIN, a, r0), polar(ORIGIN, a, (r0 + r1) / 2), polar(ORIGIN, a, r1)], [0.4, width * (1 - 0.6 * t), 0.2], color, alpha, core=WHITE)


def _clause(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.45, 0.97)
    q = smoothstep(t)
    if row == "clause_ward":
        # The great refusal: three rings and a turning star.
        c.glow(ORIGIN, 58 + 30 * q, GOLD, 0.5 * a)
        for i, r in enumerate((26, 46, 66)):
            c.ring(ORIGIN, r + 20 * q, 3.4 - 0.7 * i, GOLD, a, phase=(1 if i % 2 else -1) * (0.4 + 1.5 * t), count=4 - i, core=PALE)
        _rays(c, t, 8, 20, 90, GOLD, a * 0.9, turn=0.4 * t)
        _outline(c, _triangle(30 + 26 * q, 0.5 * t), 1.6, AMBER, a)
        c.glint(ORIGIN, 30 * (1 - 0.7 * t), PALE, fade(t, 0.1, 0.6))
        _squares(c, 41, t, 92, GOLD, a)
    elif row == "clause_finger_ring":
        # One fingertip, one point of light, and the blow stops at it.
        c.glow(ORIGIN, 26 + 16 * q, GOLD, 0.45 * a)
        c.ring(ORIGIN, 14 + 26 * q, 2.6, GOLD, a, phase=2.0 * t, count=2, core=PALE)
        c.ring(ORIGIN, 28 + 34 * q, 1.7, AMBER, a * 0.8, phase=-1.6 * t, count=3, core=PALE)
        _rays(c, t, 12, 10, 66, GOLD, a * 0.8, width=1.8)
        c.glint(ORIGIN, 20 * (1 - 0.6 * t), WHITE, a)
    elif row == "clause_chop_spark":
        # A small exact cut: one flat flash.
        c.glow(ORIGIN, 30, GOLD, 0.5 * a)
        x, y = ORIGIN
        w = 70 * (0.6 + 0.4 * q)
        c.ribbon([(x - w, y - 6 * q), (x, y), (x + w, y + 6 * q)], [0.2, 9 * (1 - q) + 1, 0.2], GOLD, a, core=WHITE)
        c.glint(ORIGIN, 34 * (1 - 0.8 * t), PALE, a, angle=0.2)
        _squares(c, 77, t, 58, AMBER, a)
    elif row == "clause_triangle":
        # The door he leaves by.
        grow = min(1.0, t / 0.3)
        c.glow(ORIGIN, 78 * grow, GOLD, 0.45 * a)
        outer = _triangle(88 * smoothstep(grow))
        c.poly(outer, GOLD, 0.30 * a)
        _outline(c, outer, 3.0, GOLD, a)
        _outline(c, _triangle(66 * smoothstep(grow)), 1.6, AMBER, a * 0.9)
        for i in range(4):
            u = (t * 1.6 + i / 4) % 1.0
            y = ORIGIN[1] + 44 - 118 * u
            half = max(0.0, (y - (ORIGIN[1] - 88)) * 0.577)
            c.line([(ORIGIN[0] - half * 0.8, y), (ORIGIN[0] + half * 0.8, y)], PALE, 1.4, a * (1 - u) * 0.8)
        _squares(c, 13, t, 96, GOLD, a)
    else:
        # The session report: a pane, a rule, and three ticked lines.
        up = min(1.0, t / 0.16)
        x, y = ORIGIN
        w, h = 58 * smoothstep(up), 40
        c.glow(ORIGIN, 60, AMBER, 0.28 * a)
        pane = [(x - w, y - h), (x + w - 8 * up, y - h), (x + w, y - h + 8), (x + w, y + h), (x - w + 8 * up, y + h), (x - w, y + h - 8)]
        c.poly(pane, (150, 62, 18), 0.78 * a)
        _outline(c, pane, 1.8, GOLD, a)
        if up >= 1.0:
            c.line([(x - 40, y - 26), (x + 30, y - 26)], PALE, 3.2, a)
            for i in range(3):
                shown = max(0.0, min(1.0, (t - 0.2 - 0.12 * i) / 0.1))
                ly = y - 10 + 17 * i
                if shown > 0:
                    c.poly([(x - 46, ly - 3), (x - 40, ly - 3), (x - 40, ly + 3), (x - 46, ly + 3)], GOLD, a)
                    c.line([(x - 34, ly), (x - 34 + (70 - 12 * i) * shown, ly)], PALE, 2.2, a * 0.92)


def _wren(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.45, 0.97)
    q = smoothstep(t)
    x, y = ORIGIN
    if row == "wren_bolts":
        c.glow(ORIGIN, 40, GOLD, 0.4 * a)
        c.glint(ORIGIN, 34 * (1 - 0.8 * t), WHITE, fade(t, 0.15, 0.7))
        for p in particles(57, 9):
            at = polar(ORIGIN, p.angle, (18 + 66 * p.speed) * q)
            r = 3.4 + 3.4 * p.size
            turn = p.spin * 4 * t
            c.poly([polar(at, turn + i * math.tau / 6, r) for i in range(6)], GOLD if p.tone < 0.6 else STEEL, a)
            c.ellipse(at, r * 0.42, r * 0.42, (74, 50, 120), a)
    elif row == "wren_wrench_ring":
        c.arc(ORIGIN, 58 + 14 * q, -1.2 + 5.2 * t, 3.6 * (1 - 0.4 * t), 11 * (1 - 0.7 * t), GOLD, a, core=WHITE)
        c.arc(ORIGIN, 44 + 10 * q, 1.9 + 5.2 * t, 2.8 * (1 - 0.4 * t), 7 * (1 - 0.7 * t), VIOLET, a * 0.9, core=PALE)
    elif row == "wren_floor_crack":
        c.glow((x, y + 20), 60, GOLD, 0.38 * a, aspect=0.35)
        c.ring((x, y + 20), 26 + 58 * q, 4.0 * (1 - 0.5 * t), GOLD, a, aspect=0.28, phase=t, count=3, core=WHITE)
        for i in range(7):
            side = (i - 3) / 3
            tip = (x + side * 86 * min(1.0, 0.4 + q), y + 22 + 8 * abs(side))
            mid = (x + side * 42 + 5 * (-1) ** i, y + 18 - 5 * (-1) ** i)
            c.ribbon([(x + side * 8, y + 20), mid, tip], [3.6 * (1 - 0.6 * t), 2.4 * (1 - 0.6 * t), 0.2], VIOLET, a, core=PALE)
        for p in particles(91, 9, angle=-math.pi / 2, spread=2.2):
            at = polar((x, y + 18), p.angle, (16 + 64 * p.speed) * q)
            s = 2.0 + 3.4 * p.size
            c.poly([polar(at, p.angle + k * math.tau / 3 + 3 * t, s) for k in range(3)], STEEL, a)
    else:
        for p in particles(8, 13):
            at = polar(ORIGIN, p.angle, (14 + 74 * p.speed) * q)
            at = (at[0] + 6 * math.sin(7 * t + p.delay * 9), at[1] + 26 * t * t)
            turn = p.angle + p.spin * 1.6 * t
            tip, root = polar(at, turn, 11 + 7 * p.size), polar(at, turn + math.pi, 9)
            c.ribbon([root, at, tip], [0.4, 4.6 * (1 - 0.35 * t), 0.2], VIOLET if p.tone < 0.6 else GOLD, a, core=PALE)
        c.ring((x, y + 30), 16 + 40 * q, 2.4, VIOLET, a, aspect=0.32, phase=2 * t, count=3, core=PALE)


def render_frame(row, index, count):
    c = Effect(FRAME_SIZE, scale=3)
    t = index / max(1, count - 1)
    if t < 1.0:
        {"clause": _clause, "wren": _wren}[row.split("_", 1)[0]](c, row, t)
    return c.finish()


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
