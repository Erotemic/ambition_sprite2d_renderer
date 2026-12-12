"""The traveling echo of the Siren's song."""

from ...authoring.common_draw import Canvas, ContourPen
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "siren_echo"
FRAME_SIZE = (38, 52)
ROWS = [("travel", 1, 100)]


def render_frame(anim, i, n):
    canvas = Canvas(FRAME_SIZE)
    pen = ContourPen(canvas.image, canvas.s)
    pen.curve([(5, 12), (16, 19), (17, 26), (16, 33), (5, 40)], "#235665", 5)
    pen.curve([(5, 12), (16, 19), (17, 26), (16, 33), (5, 40)], "#70d4c5", 2.5)
    pen.shape(
        [(17, 3), (30, 11), (35, 26), (30, 41), (17, 49),
         (23, 38), (26, 26), (23, 14)],
        "#90e9d7", "#234452", 2,
    )
    pen.curve([(19, 8), (29, 17), (31, 26), (29, 35), (19, 44)], "#e9fff0", 3)
    return canvas.finish()


def render(out_dir, **opts):
    result = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, trim=False,
    )
    return [result[key] for key in ("spritesheet", "yaml", "ron", "preview", "canonical") if result.get(key)]


TARGETS = {TARGET_NAME: {"render": render}}
