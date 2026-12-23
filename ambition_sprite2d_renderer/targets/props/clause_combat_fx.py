"""Clause's effects: exact lines, a seal, a door and petals.

He leaves as a page of lines and arrives as one. What he does with his hands is
small, so the light says how much of it there was. Three samples are published
for each design unit, as for Geppetto. The last frame of each row is clear.

A sheet must stay on one page (4096 px), because an effect does not change its
page. So the seal, the door and the report are on their own (`clause_seal_fx`).
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import WHITE, Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.draw import resize_transparent_sprite

TARGET_NAME = "clause_combat_fx"
SIZE = 200
DENSITY = 3
FRAME_SIZE = (SIZE * DENSITY,) * 2
ORIGIN = (SIZE / 2,) * 2
ANCHOR = SIZE * DENSITY / 2
ROWS = [
    ("clause_lines_out", 13, 28), ("clause_lines_in", 11, 17), ("clause_chop_spark", 12, 28), ("clause_petals", 18, 36),
    ("clause_pulse", 13, 30), ("clause_finger_ring", 12, 30),
]
FX = {"cue_family": "agent_combat", "residency": "OwnedByCharacter", "owners": ["npc_clause"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))


def actor_metadata(target: str, display_name: str, first_row: str) -> dict:
    return {
        "actor": {"character_id": f"fx_{target}", "display_name": display_name},
        "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "agent", "overlay"]},
        "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": first_row, "events": []}},
        "sockets": {"origin": {"source": f"{target}.geometry", "point": {"x": ANCHOR, "y": ANCHOR}}},
        "tags": ["fx", "agent", "overlay"],
    }


ACTOR_METADATA = actor_metadata(TARGET_NAME, "Clause Combat Effects", ROWS[0][0])

GOLD = (255, 178, 58)
AMBER = (232, 104, 32)
EMBER = (176, 58, 22)
PALE = (255, 240, 196)
VIOLET = (146, 96, 222)
X, Y = ORIGIN


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ANCHOR, "y": ANCHOR}}


def _after(t: float, start: float, length: float) -> float:
    """How far a part that starts at `start` is, 0 to 1."""
    return max(0.0, min(1.0, (t - start) / length))


def _triangle(radius: float, turn: float = 0.0, at=ORIGIN):
    return [polar(at, -math.pi / 2 + turn + i * math.tau / 3, radius) for i in range(3)]


def _outline(c: Effect, pts, width: float, color, alpha: float, core=PALE) -> None:
    for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
        c.line([a, b], color, width * 2.2, alpha * 0.55)
        c.line([a, b], core, width, alpha)


def _petal(c: Effect, at, angle: float, length: float, width: float, color, alpha: float, core=PALE) -> None:
    """One petal of his crown, from its root to its tip."""
    root, tip = polar(at, angle + math.pi, length * 0.5), polar(at, angle, length * 0.5)
    c.ribbon([root, polar(at, angle, -length * 0.1), polar(at, angle, length * 0.22), tip],
             [0.4, width, width * 0.8, 0.2], color, alpha, core=core)


def _starburst(c: Effect, radius: float, turn: float, alpha: float, count: int = 11) -> None:
    """The mark on his cape: rays of two lengths about an open middle."""
    for i in range(count):
        a = turn + i * math.tau / count
        far = radius * (1.0 if i % 2 else 0.78)
        _petal(c, polar(ORIGIN, a, (radius * 0.22 + far) / 2), a, far - radius * 0.22, radius * 0.075, GOLD if i % 2 else AMBER, alpha)


def _figure(v: float) -> float:
    """His half width at the height `v` (-1 the crown, 1 the feet)."""
    if v < -0.5:
        return 15.0 * math.sqrt(max(0.0, 1.0 - ((v + 0.68) / 0.33) ** 2)) + 3.0
    return 11.0 + 5.0 * max(0.0, 0.35 - abs(v + 0.1))


def _lines(c: Effect, t: float, arrives: bool) -> None:
    """A body as a page of horizontal lines. They slide apart to both sides and
    thin out, the outer ones first; on arrival they close on the body."""
    u = 1.0 - t if arrives else t
    rows = 34
    for i in range(rows):
        v = -1.0 + 2.0 * i / (rows - 1)
        jitter = math.sin(i * 12.9898) * 43758.5453
        r = jitter - math.floor(jitter)
        gone = smoothstep(_after(u, 0.30 * r, 0.62))
        side = -1.0 if (i * 7) % 3 == 0 else 1.0
        half = _figure(v) * (1.0 - 0.25 * gone) + 46.0 * gone * (0.4 + r)
        mid = X + side * (6.0 + 62.0 * r) * gone ** 1.3
        y = Y + 60.0 * v - (3.0 + 9.0 * r) * gone
        # The body itself takes over as the last lines close on it.
        alpha = (1.0 - gone) ** 0.8 * (min(1.0, u / 0.34) if arrives else 0.35 + 0.65 * min(1.0, u / 0.12))
        if alpha <= 0.01:
            continue
        color = (GOLD, AMBER, PALE)[i % 3]
        width = 2.5 * (1.0 - 0.72 * gone)
        c.ribbon([(mid - half, y), (mid, y), (mid + half, y)], [0.15, width, 0.15], color, alpha, core=WHITE)
    c.glow(ORIGIN, 48, GOLD, 0.30 * (1.0 - u) * min(1.0, u / 0.1 + 0.3), aspect=1.35)


def _clause(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.5, 0.98)
    q = smoothstep(t)
    if row == "clause_lines_out":
        _lines(c, t, False)
    elif row == "clause_lines_in":
        _lines(c, t, True)
        flash = fade(abs(t - 0.62), 0.02, 0.3)
        c.line([(X, Y - 64), (X, Y + 60)], PALE, 2.4 * flash, 0.8 * flash)
    elif row == "clause_chop_spark":
        # One flat edge of light, wider than the arm, and it is over at once.
        open_ = smoothstep(_after(t, 0.0, 0.16))
        shut = smoothstep(_after(t, 0.22, 0.62))
        w = 96 * open_
        h = 7.5 * (1.0 - shut) + 0.7
        c.glow(ORIGIN, 46, GOLD, 0.6 * (1.0 - shut), aspect=0.5)
        c.ribbon([(X - w, Y + 5), (X - w * 0.35, Y + 1), (X + w * 0.2, Y - 1), (X + w, Y - 5)], [0.1, h * 0.8, h, 0.1], AMBER, a, core=WHITE)
        c.line([(X - w * 0.9, Y + 9), (X + w * 0.7, Y + 1)], GOLD, 0.9, 0.7 * a)
        c.line([(X, Y - 44 * open_ * (1 - shut)), (X, Y + 44 * open_ * (1 - shut))], PALE, 1.3 * (1 - shut) + 0.2, (1 - shut))
        c.glint((X + 6, Y - 1), 40 * (1 - 0.85 * shut), WHITE, 1.0 - shut, angle=0.12)
        for p in particles(77, 15, angle=0.0, spread=1.1):
            at = polar((X + 8, Y), p.angle, (10 + 84 * p.speed) * smoothstep(_after(t, 0.08, 0.92)))
            _petal(c, at, p.angle, 9 + 7 * p.size, 2.3 * (1 - 0.6 * t), GOLD if p.tone < 0.6 else AMBER, a)
    elif row == "clause_petals":
        # What his crown lets go when he stands up from it.
        for p in particles(23, 17):
            drift = (14 + 62 * p.speed) * smoothstep(min(1.0, 1.5 * t))
            at = polar(ORIGIN, p.angle, drift, 0.62)
            sway = 9 * math.sin(6.5 * t + p.delay * 11)
            at = (at[0] + sway, at[1] - 20 * math.sin(math.pi * min(1.0, 1.3 * t)) + 52 * t * t)
            turn = p.angle + p.spin * 2.4 * t + 0.10 * sway
            flat = abs(math.cos(5.0 * t + p.delay * 9))
            _petal(c, at, turn, 10 + 8 * p.size, 0.9 + 3.3 * flat, (AMBER, GOLD, EMBER)[int(p.tone * 2.99)], a, core=PALE if flat > 0.4 else GOLD)
    elif row == "clause_ward":
        # The refusal: his mark opens inside a seal, and the seal stamps out.
        open_ = smoothstep(_after(t, 0.0, 0.26))
        out = smoothstep(_after(t, 0.24, 0.76))
        c.glow(ORIGIN, 64 + 24 * out, GOLD, 0.55 * a)
        _starburst(c, 62 * open_ + 14 * out, 0.5 * t, a)
        for i, (r, w) in enumerate(((66, 3.2), (76, 1.4), (88, 2.2))):
            c.ring(ORIGIN, r * open_ + 8 * out, w * (1 - 0.6 * out), (GOLD, AMBER, GOLD)[i], a, phase=(0.6 + 2.0 * t) * (-1) ** i, count=(1, 5, 3)[i], core=PALE)
        for i in range(36):
            # The marks of the seal, as on a dial. Each third one is long.
            k = i * math.tau / 36 - 0.7 * t
            r0, r1 = 69 * open_ + 8 * out, (74 if i % 3 else 80) * open_ + 8 * out
            c.line([polar(ORIGIN, k, r0), polar(ORIGIN, k, r1)], PALE, 1.1, 0.85 * a)
        _outline(c, _triangle(30 * open_ + 16 * out, 0.6 * t), 1.8, AMBER, a)
        c.glint(ORIGIN, 36 * (1 - out), WHITE, fade(t, 0.06, 0.5))
        for p in particles(41, 16):
            at = polar(ORIGIN, p.angle, 30 + 66 * p.speed * out)
            _petal(c, at, p.angle, 8 + 6 * p.size, 2.0 * (1 - 0.6 * t), GOLD if p.tone < 0.6 else PALE, a * out)
    elif row == "clause_pulse":
        # From two fingertips: a hard line, and three thin rings that it goes through.
        reach = smoothstep(_after(t, 0.0, 0.3))
        end = X - 88 + 178 * reach
        thin = 1.0 - smoothstep(_after(t, 0.3, 0.6))
        c.glow((X - 60, Y), 34, GOLD, 0.5 * a, aspect=0.8)
        c.ribbon([(X - 90, Y), (X - 40, Y), (end, Y)], [0.6, 4.6 * thin + 0.4, 0.3], AMBER, a, core=WHITE)
        for i in range(3):
            on = _after(t, 0.05 + 0.08 * i, 0.8)
            if 0.0 < on < 1.0:
                cx = X - 44 + 48 * i
                c.ring((cx, Y), (12 + 5 * i) + 20 * smoothstep(on), 2.6 * (1 - on) + 0.3, GOLD if i % 2 else PALE, 1 - on, aspect=2.1, phase=i + 1.2 * t, count=2, core=WHITE)
        for i in range(9):
            y = Y + (i - 4) * 4.6
            w = (28 + 20 * math.cos(i * 2.3)) * reach
            c.line([(end - w - 24 * t, y), (end - 24 * t, y)], PALE, 0.9, 0.6 * a * thin)
    elif row == "clause_finger_ring":
        # A point of light at one fingertip. What was coming stops at it.
        burst = smoothstep(_after(t, 0.0, 0.5))
        c.glow(ORIGIN, 24 + 14 * burst, GOLD, 0.5 * a)
        c.ring(ORIGIN, 9 + 27 * burst, 2.8 * (1 - 0.6 * t), GOLD, a, phase=2.0 * t, count=1, core=WHITE)
        c.ring(ORIGIN, 18 + 44 * q, 1.2, AMBER, 0.8 * a, phase=-1.6 * t, count=5, core=PALE)
        for i in range(24):
            k = i * math.tau / 24
            r0 = 15 + 40 * burst
            c.line([polar(ORIGIN, k, r0), polar(ORIGIN, k, r0 + (12 if i % 2 else 5) * (1 - t))], PALE, 1.1, a)
        c.line([(X - 62 * (1 - q), Y), (X + 62 * (1 - q), Y)], WHITE, 1.5 * (1 - q), a)
        c.glint(ORIGIN, 26 * (1 - 0.6 * t), WHITE, a)
    elif row == "clause_triangle":
        # The door that he leaves by. It opens, he is lines in it, and it folds.
        grow = smoothstep(_after(t, 0.0, 0.24))
        fold = smoothstep(_after(t, 0.68, 0.30))
        size = 90 * grow * (1 - 0.35 * fold)
        c.glow(ORIGIN, 80 * grow, GOLD, 0.45 * a)
        outer = _triangle(size)
        c.poly(outer, EMBER, 0.34 * a)
        for i in range(22):
            u = i / 21
            y = Y - size + 1.5 * size * u
            half = (y - (Y - size)) * 0.577
            run = 0.5 + 0.5 * math.sin(i * 1.9 + 11 * t)
            c.line([(X - half * run, y), (X + half * (1.15 - run), y)], (GOLD, PALE)[i % 2], 1.0, 0.75 * a * grow)
        _outline(c, outer, 3.0, GOLD, a)
        _outline(c, _triangle(size * 0.78, 0.0), 1.2, AMBER, 0.9 * a)
        _outline(c, _triangle(size * 1.12, math.pi / 3 * smoothstep(t)), 0.9, PALE, 0.5 * a)
        for i, tip in enumerate(outer):
            c.glint(tip, 13 * grow * (1 - 0.6 * t), WHITE, a, angle=0.4 * i)
    else:
        # The session report: a pane, a rule, and three ticked lines.
        up = smoothstep(_after(t, 0.0, 0.16))
        w, h = 60 * up, 42
        c.glow(ORIGIN, 62, AMBER, 0.28 * a)
        pane = [(X - w, Y - h), (X + w - 8 * up, Y - h), (X + w, Y - h + 8), (X + w, Y + h), (X - w + 8 * up, Y + h), (X - w, Y + h - 8)]
        c.poly(pane, (120, 46, 16), 0.82 * a)
        _outline(c, pane, 1.8, GOLD, a)
        if up >= 1.0:
            c.line([(X - 42, Y - 27), (X + 26, Y - 27)], PALE, 3.2, a)
            for i in range(11):
                k = i * math.tau / 11
                c.line([polar((X + 42, Y - 27), k, 2.2), polar((X + 42, Y - 27), k, 6.4)], GOLD, 1.3, a)
            for i in range(3):
                shown = _after(t, 0.2 + 0.13 * i, 0.1)
                y = Y - 9 + 17 * i
                if shown > 0:
                    c.line([(X - 47, y), (X - 44.5, y + 3), (X - 39, y - 4)], GOLD, 1.8, a)
                    c.line([(X - 34, y), (X - 34 + (72 - 14 * i) * shown, y)], PALE, 2.2, a * 0.92)


def render_frame(row, index, count):
    c = Effect((SIZE, SIZE), scale=DENSITY * 2)
    t = index / max(1, count - 1)
    if t < 1.0:
        _clause(c, row, t)
    return resize_transparent_sprite(c.image, FRAME_SIZE)


def render_sheet(out_dir, target: str, rows, metadata: dict):
    out = build_sheet(target=target, out_dir=Path(out_dir), rows=rows, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=metadata, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]


def render(out_dir, **opts):
    del opts
    return render_sheet(out_dir, TARGET_NAME, ROWS, ACTOR_METADATA)
