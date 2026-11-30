"""Procedural upright piano prop for the cut-rope boss arena.

The piano is an alternate visible heavy object for the LDtk-authored
``cut_rope_anvil`` trap slot. Runtime code keeps the authored collision / fall
path stable and swaps only the displayed prop kind according to the replay
cycle.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageColor, ImageDraw

from ...authoring.sheet_build import build_sheet, write_canonical
from ambition_sprite2d_renderer.core.draw import blending_draw

RGBA = Tuple[int, int, int, int]

TARGET_NAME = "cut_rope_piano"
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
]

ACTOR_METADATA = {
    "actor": {
        "character_id": "prop_cut_rope_piano",
        "display_name": "Cut-Rope Piano",
    },
    "body": {
        "body_plan": "Prop",
        "body_kind": "Piano",
        "mass_class": "Heavy",
        "locomotion_hint": "FallingTrap",
        "traits": ["prop", "trap", "piano"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
    },
    "sockets": {
        "hang": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 64.0, "y": 8.0}},
        "impact": {
            "source": f"{TARGET_NAME}.geometry",
            "point": {"x": 64.0, "y": 90.0},
        },
    },
    "tags": ["prop", "trap", "piano", "boss-arena"],
}

ROWS: List[Tuple[str, int, int]] = [
    ("idle", 1, 1000),
]

FRAME_SIZE = (128, 96)
SUPER = 4
W, H = FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER

OUTLINE = ImageColor.getrgb("#171016") + (255,)
WOOD_DARK = ImageColor.getrgb("#332018") + (255,)
WOOD_MID = ImageColor.getrgb("#5A3524") + (255,)
WOOD_LIGHT = ImageColor.getrgb("#9A6040") + (255,)
BRASS = ImageColor.getrgb("#D6A64B") + (255,)
KEY_WHITE = ImageColor.getrgb("#F4EBD9") + (255,)
KEY_BLACK = ImageColor.getrgb("#171820") + (255,)
HIGHLIGHT = ImageColor.getrgb("#F0B56A") + (255,)


def _s(v: float) -> int:
    return int(round(v * SUPER))


def _box(x1: float, y1: float, x2: float, y2: float) -> Tuple[int, int, int, int]:
    return (_s(x1), _s(y1), _s(x2), _s(y2))


def _poly(points: List[Tuple[float, float]]) -> List[Tuple[int, int]]:
    return [(_s(x), _s(y)) for x, y in points]


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = blending_draw(img)
    del frame_idx, nframes

    # The ring uses the same centered socket as the anvil. Its stem reaches
    # the cabinet's top rail; nothing floats above the piano.
    draw.rounded_rectangle(_box(58, 13, 70, 27), radius=_s(2),
                           fill=BRASS, outline=OUTLINE, width=_s(1.4))
    draw.ellipse(_box(56, 1, 72, 17), fill=BRASS, outline=OUTLINE, width=_s(1.5))
    draw.ellipse(_box(60, 5, 68, 13), fill=(0, 0, 0, 0),
                 outline=OUTLINE, width=_s(1))
    draw.arc(_box(57.8, 2.8, 70.2, 15.2), 200, 305, fill=KEY_WHITE, width=_s(0.8))

    # Straight-on traditional upright. Decorative molding and inset panels
    # articulate the woodwork without introducing a side or top plane.
    draw.rounded_rectangle(_box(24, 25, 104, 86), radius=_s(2.5),
                           fill=WOOD_DARK, outline=OUTLINE, width=_s(1.6))
    draw.rounded_rectangle(_box(21, 22, 107, 28), radius=_s(1.5),
                           fill=WOOD_MID, outline=OUTLINE, width=_s(1.4))
    draw.line(_poly([(24, 24), (104, 24)]), fill=WOOD_LIGHT, width=_s(0.9))
    for x1, x2 in ((26, 32), (96, 102)):
        draw.rounded_rectangle(_box(x1, 29, x2, 84), radius=_s(1.2),
                               fill=WOOD_MID, outline=OUTLINE, width=_s(0.7))
        draw.line(_poly([(x1 + 1.4, 32), (x1 + 1.4, 82)]), fill=WOOD_LIGHT, width=_s(0.7))

    # Upper soundboard: a central raised panel and two narrow pilasters.
    draw.rounded_rectangle(_box(34, 31, 94, 49), radius=_s(2),
                           fill=WOOD_MID, outline=OUTLINE, width=_s(1))
    draw.rounded_rectangle(_box(39, 34, 89, 46), radius=_s(1.5),
                           fill=WOOD_DARK, outline=WOOD_LIGHT, width=_s(0.8))
    draw.arc(_box(45, 35, 83, 49), 192, 348, fill=BRASS, width=_s(0.8))
    draw.polygon(_poly([(64, 36), (67, 39), (64, 42), (61, 39)]), fill=BRASS)
    for x in (42, 86):
        draw.ellipse(_box(x - 0.9, 39, x + 0.9, 40.8), fill=BRASS)
    draw.line(_poly([(35, 48), (93, 48)]), fill=WOOD_LIGHT, width=_s(0.7))

    # Open keyboard, drawn front-on. Fourteen white keys span two octaves;
    # the black keys follow the actual repeating groups of two and three.
    draw.rounded_rectangle(_box(22, 50, 106, 68), radius=_s(1.5),
                           fill=WOOD_MID, outline=OUTLINE, width=_s(1.3))
    draw.rectangle(_box(28, 53, 100, 65), fill=KEY_WHITE, outline=OUTLINE, width=_s(0.8))
    left, key_width = 29.0, 5.0
    for i in range(1, 14):
        x = left + i * key_width
        draw.line(_poly([(x, 54), (x, 64.5)]), fill=WOOD_LIGHT, width=_s(0.6))
    for i in (1, 2, 4, 5, 6, 8, 9, 11, 12, 13):
        x = left + i * key_width
        draw.rounded_rectangle(_box(x - 1.55, 53.4, x + 1.55, 60.7), radius=_s(0.5), fill=KEY_BLACK)
    draw.line(_poly([(24, 66.5), (104, 66.5)]), fill=WOOD_LIGHT, width=_s(0.8))

    # Lower kickboard and period brass foot pedals.
    draw.rounded_rectangle(_box(34, 70, 94, 82), radius=_s(1.5),
                           fill=WOOD_MID, outline=OUTLINE, width=_s(0.9))
    draw.rounded_rectangle(_box(39, 73, 89, 79), radius=_s(1),
                           fill=WOOD_DARK, outline=WOOD_LIGHT, width=_s(0.7))
    draw.rectangle(_box(24, 83, 104, 86), fill=WOOD_MID, outline=OUTLINE, width=_s(0.8))
    for x in (60, 64, 68):
        draw.line(_poly([(x, 84), (x, 89)]), fill=OUTLINE, width=_s(2.2))
        draw.rounded_rectangle(_box(x - 1, 86.5, x + 1.4, 90), radius=_s(0.6), fill=BRASS)
    for x in (33, 95):
        draw.polygon(_poly([(x - 5, 85), (x + 5, 85), (x + 3, 92), (x - 3, 92)]),
                     fill=WOOD_MID, outline=OUTLINE)
        draw.line(_poly([(x - 2, 87), (x - 1.5, 91)]), fill=WOOD_LIGHT, width=_s(0.8))
        draw.ellipse(_box(x - 3, 90, x + 3, 95), fill=BRASS, outline=OUTLINE, width=_s(1))
        draw.line(_poly([(x - 1.5, 92), (x + 1.5, 92)]), fill=KEY_WHITE, width=_s(0.6))
    return img.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del frame_idx, nframes
    return {
        "anchors": {
            "hang": {"x": 64.0, "y": 8.0},
            "impact": {"x": 64.0, "y": 90.0},
        },
        "prop": {"kind": TARGET_NAME, "animation": anim},
    }


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        label_width=124,
        frame_meta_fn=_frame_meta,
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
    )
    return [
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        outputs["preview"],
        outputs["canonical"],
        outputs["canonical_transparent"],
    ]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        _draw_frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
    )
