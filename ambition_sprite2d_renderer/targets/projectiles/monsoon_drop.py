"""The large drop that the Monsoon Squall fires."""

from ...authoring.common_draw import Canvas, ContourPen
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "monsoon_drop"
FRAME_SIZE = (40, 22)
ROWS = [("travel", 1, 100)]


def render_frame(anim, i, n):
    canvas = Canvas(FRAME_SIZE)
    pen = ContourPen(canvas.image, canvas.s)
    pen.shape(
        [(3, 11), (11, 7), (23, 3), (33, 5), (37, 11),
         (33, 17), (23, 19), (11, 15)],
        "#77bfe8", "#285c88", 1.5,
    )
    pen.curve([(14, 9), (23, 6), (31, 8)], "#d8f5ff", 2.2)
    return canvas.finish()


def render(out_dir, **opts):
    result = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, trim=False,
    )
    return [result[key] for key in ("spritesheet", "yaml", "ron", "preview", "canonical") if result.get(key)]


TARGETS = {TARGET_NAME: {"render": render}}
