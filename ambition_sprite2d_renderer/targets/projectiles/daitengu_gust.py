"""A curved front with two streams behind it."""

from ...authoring.common_draw import Canvas, ContourPen
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "daitengu_gust"
FRAME_SIZE = (64, 64)
ROWS = [("travel", 1, 100)]


def render_frame(anim, i, n):
    canvas = Canvas(FRAME_SIZE)
    pen = ContourPen(canvas.image, canvas.s)
    pen.shape(
        [(24, 10), (40, 14), (48, 22), (49, 31), (45, 42), (34, 50),
         (19, 53), (33, 44), (39, 34), (39, 26), (34, 18)],
        "#b6dbad", "#345b55", 2,
    )
    pen.curve([(28, 13), (39, 19), (45, 28), (44, 36), (37, 45)], "#f2f8d5", 2.5)
    pen.curve([(13, 22), (23, 23), (33, 26), (37, 30)], "#6f9f85", 3)
    pen.curve([(11, 37), (23, 39), (34, 36)], "#a2c4a3", 2)
    return canvas.finish()


def render(out_dir, **opts):
    result = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, trim=False,
    )
    return [result[key] for key in ("spritesheet", "yaml", "ron", "preview", "canonical")
            if result.get(key)]


TARGETS = {TARGET_NAME: {"render": render}}
