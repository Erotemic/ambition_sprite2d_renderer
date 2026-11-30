"""Procedural anvil prop for the cut-rope boss arena.

The anvil is a visible Prop with kind ``cut_rope_anvil``. Runtime code
moves the LDtk prop down when the rope is cut; this sheet only supplies
its idle art so the entity no longer renders as a generic box.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageColor, ImageDraw

from ...authoring.sheet_build import build_sheet, write_canonical
from ambition_sprite2d_renderer.core.draw import blending_draw

RGBA = Tuple[int, int, int, int]

TARGET_NAME = "cut_rope_anvil"
SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
]

ACTOR_METADATA = {
    "actor": {
        "character_id": "prop_cut_rope_anvil",
        "display_name": "Cut-Rope Anvil",
    },
    "body": {
        "body_plan": "Prop",
        "body_kind": "Anvil",
        "mass_class": "Heavy",
        "locomotion_hint": "FallingTrap",
        "traits": ["prop", "trap", "anvil"],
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
            "point": {"x": 64.0, "y": 88.0},
        },
    },
    "tags": ["prop", "trap", "anvil", "boss-arena"],
}

ROWS: List[Tuple[str, int, int]] = [
    ("idle", 1, 1000),
]

FRAME_SIZE = (128, 96)
SUPER = 4
W, H = FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER

OUTLINE = ImageColor.getrgb("#111722") + (255,)
METAL_DARK = ImageColor.getrgb("#303A4A") + (255,)
METAL_MID = ImageColor.getrgb("#566373") + (255,)
METAL_LIGHT = ImageColor.getrgb("#9DA7B5") + (255,)
RIM = ImageColor.getrgb("#C8D0DC") + (255,)
STRAP = ImageColor.getrgb("#A66B2E") + (255,)


def _s(v: float) -> int:
    return int(round(v * SUPER))


def _box(x1: float, y1: float, x2: float, y2: float) -> Tuple[int, int, int, int]:
    return (_s(x1), _s(y1), _s(x2), _s(y2))


def _poly(points: List[Tuple[float, float]]) -> List[Tuple[int, int]]:
    return [(_s(x), _s(y)) for x, y in points]


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    del frame_idx, nframes
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = blending_draw(img)

    # A broad cartoon casting, with a nearly side-on view and just enough
    # of the striking surface visible to distinguish it from the cast iron.
    ink = OUTLINE
    cast = (83, 94, 111, 255)
    dark = (55, 65, 81, 255)
    light = (124, 138, 155, 255)
    steel = (158, 172, 183, 255)
    bevel = (106, 120, 135, 255)
    stamp = (43, 54, 67, 255)

    def plate(points, fill, width=1.5):
        draw.polygon(_poly(points), fill=fill)
        draw.line(_poly(points + [points[0]]), fill=ink,
                  width=_s(width), joint="curve")

    # The broad, low foot has a rounded chamfer and two casting steps.
    # Its lower edge stays at the original impact socket (64, 88).
    plate([(37, 73), (87, 73), (100, 78), (108, 85),
           (105, 89), (21, 89), (18, 85), (25, 79)], dark)
    plate([(25, 79), (37, 73), (87, 73), (100, 78),
           (98, 81), (28, 81)], light, 1.15)
    draw.line(_poly([(24, 85), (102, 85)]), fill=bevel, width=_s(1.15))
    plate([(37, 65), (87, 65), (87, 75), (83, 78),
           (41, 78), (37, 75)], dark)
    draw.line(_poly([(42, 75), (81, 75)]), fill=bevel, width=_s(1.0))

    # Single connected casting: squared heel at left, full cheek, broad
    # waist, and an upturned horn projecting to the right. The asymmetric
    # silhouette is intentional; avoid the hourglass of a shop anvil.
    body = [(12, 28), (86, 28), (91, 32), (101, 32),
            (111, 30), (118, 27), (122, 27), (124, 29),
            (123, 32), (119, 36), (113, 40), (105, 44),
            (97, 47), (91, 51), (87, 56), (85, 61),
            (84, 67), (81, 71), (43, 71), (39, 68),
            (36, 61), (32, 54), (27, 49), (21, 46),
            (15, 44), (12, 41)]
    plate(body, cast, 1.7)

    # A dark underside follows the actual horn and heel contours. It is a
    # cast-metal shading accent, not a separate protruding face.
    draw.polygon(_poly([(119, 35), (112, 39), (104, 43), (96, 46),
                        (89, 50), (85, 56), (83, 63), (81, 69),
                        (44, 69), (40, 64), (37, 57), (32, 50),
                        (25, 46), (18, 43), (15, 40), (23, 40),
                        (31, 45), (38, 52), (43, 61), (47, 65),
                        (77, 65), (81, 56), (85, 49), (94, 44),
                        (107, 39)]), fill=dark)

    # Replace the reference's slanted slab with a straight striking plate
    # and a shallow rounded bevel. The horn grows from the same casting.
    plate([(12, 28), (19, 23), (82, 23), (89, 28),
           (87, 34), (14, 34)], steel, 1.3)
    draw.line(_poly([(16, 29), (85, 29)]), fill=bevel, width=_s(1.1))
    draw.line(_poly([(22, 25), (79, 25)]), fill=RIM, width=_s(0.85))
    draw.line(_poly([(91, 35), (102, 35), (112, 32), (119, 29)]),
              fill=light, width=_s(1.25), joint="curve")

    # A small recessed manufacturer's cartouche with an original symbol
    # and weight mark. Keep it subordinate to the silhouette.
    draw.rounded_rectangle(_box(45, 43, 79, 60), radius=_s(3.0),
                           fill=dark, outline=stamp, width=_s(0.9))
    draw.line(_poly([(49, 44.5), (74, 44.5)]), fill=light, width=_s(0.65))
    # Cast-in "1t", using simple lettering independent of installed fonts.
    draw.line(_poly([(56, 49), (59, 46.8), (59, 56)]),
              fill=RIM, width=_s(1.5), joint="curve")
    draw.line(_poly([(56, 56), (62, 56)]), fill=RIM, width=_s(1.3))
    draw.line(_poly([(68, 47.5), (68, 54.5), (69, 56), (73, 56)]),
              fill=RIM, width=_s(1.5), joint="curve")
    draw.line(_poly([(65.5, 50), (73, 50)]), fill=RIM, width=_s(1.3))
    # Sparse surface wear rather than decorative facets.
    draw.line(_poly([(24, 37), (34, 37)]), fill=light, width=_s(0.8))
    draw.line(_poly([(85, 38), (87, 41)]), fill=light, width=_s(0.8))

    # Lifting eye with its opening centered on the existing rope socket.
    draw.rounded_rectangle(_box(58, 12, 70, 26), radius=_s(2),
                           fill=dark, outline=ink, width=_s(1.3))
    draw.line(_poly([(60.5, 16), (60.5, 23)]), fill=light, width=_s(0.9))
    draw.ellipse(_box(56.5, 1, 71.5, 15), fill=STRAP,
                 outline=ink, width=_s(1.3))
    draw.ellipse(_box(60, 4, 68, 12), fill=(0, 0, 0, 0),
                 outline=ink, width=_s(0.9))
    draw.arc(_box(58, 2, 70, 14), 205, 300, fill=RIM, width=_s(0.8))
    return img.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del frame_idx, nframes
    return {
        "anchors": {
            "hang": {"x": 64.0, "y": 8.0},
            "impact": {"x": 64.0, "y": 88.0},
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
