"""The ink square that leaves the Truth Elemental's parentheses."""

from pathlib import Path

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "halmos_square"
FRAME_SIZE = (48, 48)
ROWS = [("travel", 1, 100)]
ACTOR_METADATA = {
    "actor": {"character_id": "prop_halmos_square", "display_name": "Halmos Square"},
    "tags": ["projectile", "truth"],
}

INK_DARK = "#15131e"
PAPER = "#eadcc0"


def paint_square(canvas, point, center, side):
    x, y = center
    radius = side / 2
    corners = [
        point(x - radius, y - radius),
        point(x + radius, y - radius),
        point(x + radius, y + radius),
        point(x - radius, y + radius),
    ]
    canvas.poly(corners, INK_DARK, PAPER, side * 0.085)


def render(out_dir, **_options):
    def frame(_animation, _index, _count):
        canvas = Canvas(FRAME_SIZE)
        paint_square(canvas, lambda x, y: (x, y), (24, 24), 40)
        return canvas.finish()

    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=frame,
        out_dir=Path(out_dir),
        frame_size=FRAME_SIZE,
        auto_crop=False,
        trim=False,
        actor_metadata=ACTOR_METADATA,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[key]) for key in keys if outputs.get(key)]


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
