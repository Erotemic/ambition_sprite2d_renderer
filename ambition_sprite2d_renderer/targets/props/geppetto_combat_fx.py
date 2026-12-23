"""Geppetto's thread, pedal and notes change shape on each frame."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import WHITE, Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.draw import resize_transparent_sprite

TARGET_NAME = "geppetto_combat_fx"
# The pedal and the thread cover much of the stage. Keep the logical
# coordinates and publish three samples per unit before quality conversion.
SIZE = 200
DENSITY = 3
FRAME_SIZE = (SIZE * DENSITY,) * 2
ORIGIN = (SIZE / 2,) * 2
ANCHOR = SIZE * DENSITY / 2
ROWS = [
    ("geppetto_thread", 10, 32),
    ("geppetto_snap", 9, 30),
    ("geppetto_downbeat_ring", 11, 32),
    ("geppetto_lift_thread", 12, 34),
    ("geppetto_note_0", 5, 24),
    ("geppetto_note_1", 5, 24),
    ("geppetto_note_2", 5, 24),
    ("geppetto_music_box", 16, 80),
    ("geppetto_crown", 10, 31),
    ("geppetto_orbit", 12, 29),
    ("geppetto_curtain", 9, 32),
]
FX = {
    "cue_family": "agent_combat",
    "residency": "OwnedByCharacter",
    "owners": ["npc_geppetto"],
    "fade": "InItsFrames",
}
SHEET_FILES = tuple(
    f"{TARGET_NAME}{s}"
    for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron")
)
ACTOR_METADATA = {
    "actor": {
        "character_id": "fx_geppetto_combat_fx",
        "display_name": "Geppetto Combat Effects",
    },
    "body": {
        "body_plan": "Effect",
        "body_kind": "Burst",
        "mass_class": "Light",
        "locomotion_hint": "Stationary",
        "traits": ["fx", "agent", "overlay"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {
        "origin": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": ANCHOR, "y": ANCHOR},
        }
    },
    "tags": ["fx", "agent", "overlay"],
}

GOLD = (255, 178, 58)
CYAN = (64, 236, 255)
PINK = (250, 72, 158)


def _frame_meta(row, index, count):
    return {"origin": {"x": ANCHOR, "y": ANCHOR}}


def _geppetto(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.4, 0.97)
    q = smoothstep(t)
    x, y = ORIGIN
    if row.startswith("geppetto_note_"):
        # The three voices have different flags as well as different colours.
        index = int(row[-1])
        color = (CYAN, PINK, GOLD)[index]
        ink = (34, 16, 63)
        top = y - 12 - 4 * index
        c.glow(ORIGIN, 17, color, 0.34 * a)
        for shade, width in ((ink, 4.4), (WHITE, 2.1)):
            c.line([(x + 4, y + 1), (x + 4, top)], shade, width, a)
        for i in range(index + 1):
            v = top + i * 4.6
            path = [(x + 4, v), (x + 7, v + 1.6), (x + 10, v + 3), (x + 11, v + 5.5)]
            c.ribbon(path, [2.1, 2.4, 1.8, 0.55], ink, a)
            c.ribbon(path, [1.4, 1.6, 1, 0.2], color, a)
        c.ellipse((x - 1, y + 1), 7.6, 5.7, ink, a)
        c.ellipse((x - 1, y + 1), 6.3, 4.3, color, a)
        c.ellipse((x - 3, y), 2.5, 1.1, WHITE, a)
    elif row == "geppetto_thread":
        # A shuttle goes out on a straight thread. The free ends whip back.
        tip = 92 - 135 * smoothstep(max(0.0, (t - 0.42) / 0.58))
        for j, color in enumerate((PINK, CYAN, GOLD)):
            pts = []
            for i in range(81):
                u = i / 80
                slack = (3 + 21 * q) * math.sin(math.pi * u)
                pts.append(
                    (
                        x - 94 + (tip + 94) * u,
                        y + slack * math.sin(math.tau * (u * 1.4 + j / 3 - t)),
                    )
                )
            c.ribbon(pts, [3.1] * len(pts), (42, 17, 65), 0.68 * a)
            c.ribbon(pts, [2.25] * len(pts), color, a, core=WHITE)
        c.glint((x + tip, y), 8, CYAN, a, angle=2 * t)
        c.ring((x + tip - 6, y), 10, 2.5, GOLD, a, aspect=0.68, core=WHITE)
    elif row == "geppetto_music_box":
        # A brass pedal pulses twice. It is level with the contact surface.
        beat = abs(math.sin(t * math.tau))
        alpha = fade(t, 0.87, 1)
        c.glow(ORIGIN, 32, CYAN, 0.24 * alpha)
        # A dark rim separates the brass from the floor and the lit keys.
        c.poly(
            [
                (x - 26, y - 1),
                (x + 26, y - 1),
                (x + 26, y + 4),
                (x + 18, y + 9),
                (x - 18, y + 9),
                (x - 26, y + 4),
            ],
            (42, 17, 65),
            alpha,
        )
        c.line(
            [(x - 25, y + 2), (x - 17, y + 7), (x + 17, y + 7), (x + 25, y + 2)],
            GOLD,
            2,
            alpha,
        )
        for i in range(-2, 3):
            h = 3 + (10 - abs(i) * 3) * beat
            u = x + 7 * i
            c.line([(u, y), (u, y - h)], (42, 17, 65), 5, alpha)
            c.line([(u, y), (u, y - h)], PINK if i % 2 else CYAN, 3, alpha)
            c.line([(u - 1.5, y - h), (u + 1.5, y - h)], WHITE, 0.95, alpha)
        c.line([(x - 25, y), (x + 25, y)], CYAN, 3, alpha)
        c.line([(x - 24, y - 1), (x + 24, y - 1)], WHITE, 0.8, alpha)
        for side in (-1, 1):
            c.ellipse((x + side * 17, y + 4), 1, 1, WHITE, alpha)
        c.glint((x, y - 9 - 11 * beat), 6, GOLD, alpha)
    elif row == "geppetto_crown":
        # The tips of five strings open into a fan above the baton.
        for i in range(-2, 3):
            angle = -math.pi / 2 + 0.27 * i * (0.25 + q)
            dst = polar((x, y + 59), angle, 125 - abs(i) * 14)
            color = PINK if i % 2 else CYAN
            c.ribbon(
                [(x, y + 59), (x + 14 * i, y + 16), dst],
                [1, 5, 2],
                color,
                a,
                core=WHITE,
            )
            c.glint(dst, 12 + 5 * q, GOLD, a, angle=q)
        c.ring((x, y + 42), 20 + 38 * q, 3, CYAN, a, aspect=0.24, core=WHITE)
    elif row == "geppetto_orbit":
        for i, color in enumerate((PINK, CYAN, GOLD)):
            angle = math.tau * (t + i / 3)
            pts = [
                polar(ORIGIN, angle - 0.085 * j, 65 + 10 * q, 0.82) for j in range(20)
            ]
            c.ribbon(pts, [5 * (1 - j / 20) for j in range(20)], color, a, core=WHITE)
            c.glint(pts[0], 15, color, a, angle=angle)
        c.ring(ORIGIN, 56 + 28 * q, 1.5, CYAN, a, aspect=0.82)
    elif row == "geppetto_curtain":
        for i in range(-3, 4):
            u = x + i * 12
            end = y + 67 - abs(i) * 11
            c.ribbon(
                [(u, y - 75), (u, y - 4), (u, end)],
                [1, 3, 1],
                CYAN if i % 2 else PINK,
                a,
                core=WHITE,
            )
            c.glint((u, end), 8, GOLD, a)
        c.ring((x, y + 44), 22 + 55 * q, 3, PINK, a, aspect=0.24, core=WHITE)
    elif row == "geppetto_snap":
        c.glow(ORIGIN, 34, CYAN, 0.45 * a)
        for i in range(7):
            angle = i * math.tau / 7 + 0.3
            pts = [
                polar(
                    ORIGIN,
                    angle + 0.35 * math.sin(u * 1.3 + 5 * t),
                    (12 + 50 * q) * u / 6,
                )
                for u in range(7)
            ]
            c.ribbon(
                pts,
                [0.4, 1.8, 2.0, 1.8, 1.4, 0.9, 0.2],
                PINK if i % 2 else CYAN,
                a,
                core=WHITE,
            )
        c.glint(ORIGIN, 24 * (1 - 0.7 * t), WHITE, a)
    elif row == "geppetto_downbeat_ring":
        # A bar line of sound: flat rings with note heads on them.
        c.glow(ORIGIN, 62, PINK, 0.4 * a)
        for i in range(3):
            c.ring(
                ORIGIN,
                18 + 20 * i + 24 * q,
                3.0 - 0.6 * i,
                PINK if i % 2 else CYAN,
                a,
                phase=0.6 * i + t,
                count=2,
                core=WHITE,
            )
        for p in particles(23, 8):
            at = polar(ORIGIN, p.angle, (26 + 60 * p.speed) * q)
            c.ellipse(at, 4.2, 3.0, CYAN if p.tone < 0.5 else PINK, a)
            c.line([(at[0] + 3.6, at[1]), (at[0] + 3.6, at[1] - 14)], WHITE, 1.4, a)
        c.glint(ORIGIN, 30 * (1 - 0.8 * t), WHITE, fade(t, 0.1, 0.6))
    else:
        # The thread that lifts him: straight up, out of the frame.
        for off, color in ((-9, PINK), (0, CYAN), (9, PINK)):
            pts = [
                (
                    x + off * (1 - u / 12) + 3 * math.sin(u * 0.9 + 9 * t),
                    y + 60 - 156 * u / 12,
                )
                for u in range(13)
            ]
            c.ribbon(pts, [max(0.4, 2.8 * (1 - 0.6 * t))] * 13, color, a, core=WHITE)
        c.ring(
            (x, y + 58),
            14 + 30 * q,
            2.6,
            CYAN,
            a,
            aspect=0.32,
            phase=2 * t,
            count=2,
            core=WHITE,
        )


def render_frame(row, index, count):
    c = Effect((SIZE, SIZE), scale=DENSITY * 2)
    t = index / max(1, count - 1)
    if t < 1.0:
        _geppetto(c, row, t)
    return resize_transparent_sprite(c.image, FRAME_SIZE)


def render(out_dir, **opts):
    del opts
    out = build_sheet(
        target=TARGET_NAME,
        out_dir=Path(out_dir),
        rows=ROWS,
        render_fn=render_frame,
        frame_size=FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        fx=FX,
    )
    return [
        out[k]
        for k in (
            "canonical",
            "canonical_transparent",
            "spritesheet",
            "yaml",
            "ron",
            "actor",
            "preview",
        )
    ]
