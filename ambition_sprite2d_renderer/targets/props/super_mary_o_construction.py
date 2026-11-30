"""Composable construction sprites for the Super Mary-O demo.

These are deliberately separate from ``super_mary_o_pipe``.  The older target
is a complete decorative prop; this module publishes fixed-canvas pieces that
level/render code can compose without stretching artwork:

* ``super_mary_o_pipe_body`` repeats vertically;
* ``super_mary_o_pipe_top`` caps the repeated body;
* ``super_mary_o_flag_pole_body`` repeats vertically;
* ``super_mary_o_flag_pole_top`` caps the pole with its finial;
* ``super_mary_o_flag`` is a separate four-frame waving banner.
* ``super_mary_o_lava_top`` is the top of a pit of lava: four frames of a wave
  that go round, with the light of the lava in the air over it. It repeats
  along a pit;
* ``super_mary_o_switch`` is the switch at the end of the castle: a large button
  on a block of stone, up (``idle``) and down (``pressed``);
* ``super_mary_o_lava_body`` is the lava under the top. It repeats along a pit,
  and the game makes it as deep as the pit is.
* ``super_mary_o_gate`` is the gate past the switch: a portcullis of three
  tiles. Each row is one position of it, from down (``idle``) to up in the
  wall (``open``). The game shows the rows in sequence when the gate opens.

The seams and attachment anchors are part of the generated frame metadata.
Frames are never cropped or trim-packed because their transparent margins and
edge coordinates are construction geometry, not disposable whitespace.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ..super_mary_o_common import (
    OUTLINE,
    PIPE_COPPER,
    PIPE_COPPER_SHADOW,
    PIPE_COPPER_SHEEN,
    PIPE_COPPER_DARK,
    PIPE_COPPER_LIGHT,
    SKY_BLUE,
    TRANSPARENT,
    PixelCanvas,
    rasterize_logical,
)

RGBA = Tuple[int, int, int, int]
FrameMetaFn = Callable[[str, int, int], dict]
FrameFn = Callable[[str, int, int], Image.Image]

SCALE = 4
PIPE_LOGICAL = (16, 8)
POLE_LOGICAL = (8, 8)
FLAG_LOGICAL = (16, 12)

PIPE_FRAME = (PIPE_LOGICAL[0] * SCALE, PIPE_LOGICAL[1] * SCALE)
POLE_FRAME = (POLE_LOGICAL[0] * SCALE, POLE_LOGICAL[1] * SCALE)
FLAG_FRAME = (FLAG_LOGICAL[0] * SCALE, FLAG_LOGICAL[1] * SCALE)

POLE_LIGHT: RGBA = (244, 241, 222, 255)
POLE_MID: RGBA = (196, 201, 190, 255)
POLE_DARK: RGBA = (105, 113, 109, 255)
POLE_GLEAM: RGBA = (255, 255, 246, 255)
FLAG_RED: RGBA = (194, 48, 40, 255)
FLAG_RED_DARK: RGBA = (128, 30, 29, 255)
FLAG_RED_LIGHT: RGBA = (232, 76, 57, 255)
FLAG_GOLD: RGBA = (248, 201, 70, 255)
FLAG_CREAM: RGBA = (255, 244, 205, 255)


@dataclass(frozen=True)
class ConstructionSpec:
    target_name: str
    display_name: str
    frame_size: tuple[int, int]
    rows: List[Tuple[str, int, int]]
    renderer: FrameFn
    frame_meta: FrameMetaFn
    traits: Tuple[str, ...]


def _pipe_body_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation, frame_idx, nframes

    def painter(px: PixelCanvas) -> None:
        # No horizontal outline: the first and last rows are intentionally the
        # same, so any number of body segments can meet without a dark seam.
        #
        # The shaft fills most of the frame (13 of 16 logical units). It used to
        # be 8 — half the frame — against a 14-unit lip, so the pipe read as a
        # thin tube wearing a hat three times too wide for it, and a body sliding
        # down it was wider than the tube it was supposedly inside.
        px.rect(1.5, 0.0, 14.5, 8.0, fill=PIPE_COPPER)
        px.rect(1.5, 0.0, 2.0, 8.0, fill=OUTLINE)
        px.rect(14.0, 0.0, 14.5, 8.0, fill=OUTLINE)
        px.rect(2.0, 0.0, 4.0, 8.0, fill=PIPE_COPPER_LIGHT)
        px.rect(4.0, 0.0, 5.5, 8.0, fill=PIPE_COPPER_SHEEN)
        px.rect(12.0, 0.0, 14.0, 8.0, fill=PIPE_COPPER_DARK)

    return rasterize_logical(PIPE_LOGICAL, SCALE, painter)


def _pipe_top_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation, frame_idx, nframes

    def painter(px: PixelCanvas) -> None:
        # The lower neck is byte-for-byte the same vertical cross-section as
        # the body target.  The lip overhangs without changing the seam.
        px.rect(1.5, 3.5, 14.5, 8.0, fill=PIPE_COPPER)
        px.rect(1.5, 3.5, 2.0, 8.0, fill=OUTLINE)
        px.rect(14.0, 3.5, 14.5, 8.0, fill=OUTLINE)
        px.rect(2.0, 3.5, 4.0, 8.0, fill=PIPE_COPPER_LIGHT)
        px.rect(4.0, 3.5, 5.5, 8.0, fill=PIPE_COPPER_SHEEN)
        px.rect(12.0, 3.5, 14.0, 8.0, fill=PIPE_COPPER_DARK)

        # The lip overhangs the neck by ONE logical unit each side. It used to
        # overhang by three, which is what made the rim read as far too wide for
        # its own pipe.
        px.rect(0.5, 0.5, 15.5, 4.5, fill=OUTLINE)
        px.rect(1.0, 1.0, 15.0, 4.0, fill=PIPE_COPPER)
        px.rect(1.0, 1.0, 3.5, 4.0, fill=PIPE_COPPER_LIGHT)
        px.rect(3.5, 1.0, 5.0, 4.0, fill=PIPE_COPPER_SHEEN)
        px.rect(12.5, 1.0, 15.0, 4.0, fill=PIPE_COPPER_DARK)
        px.rect(1.5, 3.5, 14.5, 4.0, fill=PIPE_COPPER_SHADOW)

    return rasterize_logical(PIPE_LOGICAL, SCALE, painter)


def _paint_pole_shaft(px: PixelCanvas, top: float) -> None:
    """One cylindrical cross-section for both the repeated shaft and cap."""
    px.rect(2.75, top, 5.25, 8.0, fill=OUTLINE)
    px.rect(3.0, top, 5.0, 8.0, fill=POLE_DARK)
    px.rect(3.0, top, 4.5, 8.0, fill=POLE_MID)
    px.rect(3.25, top, 3.75, 8.0, fill=POLE_LIGHT)
    px.rect(3.25, top, 3.25, 8.0, fill=POLE_GLEAM)
    px.rect(4.75, top, 4.75, 8.0, fill=(137, 148, 145, 255))


def _pole_body_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation, frame_idx, nframes
    return rasterize_logical(POLE_LOGICAL, SCALE, lambda px: _paint_pole_shaft(px, 0.0))


def _pole_top_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation, frame_idx, nframes

    def painter(px: PixelCanvas) -> None:
        _paint_pole_shaft(px, 3.0)
        # A short brass ferrule below the finial, clear of the stack seam.
        px.rounded_rect(2.5, 3.75, 5.5, 5.5, radius=.35, fill=(145, 91, 36, 255),
                        outline=OUTLINE, width=.25)
        px.rect(2.75, 4.1, 5.25, 4.85, fill=FLAG_GOLD)
        px.rect(3.0, 4.15, 3.5, 4.85, fill=FLAG_CREAM)
        px.ellipse(1.5, 0.0, 6.5, 4.5, fill=(155, 94, 35, 255),
                   outline=OUTLINE, width=.4)
        px.ellipse(2.0, .5, 6.0, 3.8, fill=(235, 165, 55, 255))
        px.ellipse(2.25, .65, 5.5, 3.0, fill=FLAG_GOLD)
        px.ellipse(2.55, .8, 4.0, 1.95, fill=FLAG_CREAM)
        px.rect(2.75, 1.0, 3.0, 1.25, fill=POLE_GLEAM)
        px.line([(4.75, 3.75), (5.5, 3.35), (5.85, 2.7)],
                fill=(183, 118, 41, 255), width=.25)

    return rasterize_logical(POLE_LOGICAL, SCALE, painter)


def _flag_cloth_point(x: float, y: float, phase: float) -> tuple[float, float]:
    """Project a material point on the flag, with a fixed hoist.

    The field is shared by the silhouette, trim, folds and insignia. The
    first strip is pinned to the pole; motion grows toward the fly edge.
    """
    u = max(0.0, min(1.0, (x - 2.5) / 12.5))
    bend = math.tau * (1.10 * u - phase)
    shift = .88 * u * math.sin(bend) - .12 * u
    compression = .65 * u * (.5 + .5 * math.cos(bend))
    height = 1.0 - .055 * u * (1.0 + math.sin(bend + .7))
    return x - compression, 6.0 + (y - 6.0) * height + shift


def _flag_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    phase = (frame_idx % nframes) / nframes

    def painter(px: PixelCanvas) -> None:
        def cloth(points, color, outline=None, width=.25):
            # Sample long edges so the warp bends the entire hem, not just
            # the vertices of a polygon. All positions use flag-local UVs.
            warped = []
            for a, b in zip(points, points[1:] + points[:1]):
                steps = max(1, math.ceil(math.dist(a, b) * 2.0))
                for i in range(steps):
                    t = i / steps
                    warped.append(_flag_cloth_point(a[0] + (b[0] - a[0]) * t,
                                                    a[1] + (b[1] - a[1]) * t, phase))
            px.polygon(warped, fill=color, outline=outline, width=width)

        # Fixed brass ties and a reinforced cloth hoist. The two ties retain
        # exactly the published mount coordinates throughout the loop.
        for y in (2.0, 8.5):
            px.rounded_rect(.5, y, 2.9, y + 1.5, radius=.35, fill=(153, 98, 34, 255),
                            outline=OUTLINE, width=.25)
            px.rect(.75, y + .25, 2.5, y + .65, fill=FLAG_GOLD)
            px.rect(.75, y + .25, 1.25, y + .5, fill=FLAG_CREAM)

        # A broad, forked red flag. The hem and the emblem live in the same
        # material space as the cloth; nothing floats over the waving shape.
        outer = [(2., 1.5), (12.8, 1.5), (15., 1.9), (13.3, 6.),
                 (15., 10.1), (12.8, 10.5), (2., 10.5)]
        inner = [(2.5, 2.), (12.7, 2.), (14.3, 2.3), (12.65, 6.),
                 (14.3, 9.7), (12.7, 10.), (2.5, 10.)]
        cloth(outer, OUTLINE, OUTLINE, .5)
        cloth(inner, FLAG_RED)

        # Lit and shaded folds travel across the material. Stay away from
        # the cutout at the fly edge so no shading can bridge the fork.
        for i in range(19):
            x = 2.75 + i * .5
            mid = x + .25
            u = (mid - 2.5) / 12.5
            light = math.cos(math.tau * (1.10 * u - phase) + .7)
            if light > .42:
                col = FLAG_RED_LIGHT if light > .82 else (215, 58, 43, 255)
            elif light < -.42:
                col = FLAG_RED_DARK if light < -.82 else (161, 35, 34, 255)
            else:
                continue
            cloth([(x, 2.65), (x + .5, 2.65), (x + .5, 9.35), (x, 9.35)], col)

        # Gold woven hems, with a thin highlight and a deeper lower edge.
        cloth([(2.5, 2.), (12.7, 2.), (14.3, 2.3), (14.0, 2.9),
               (12.6, 2.65), (2.5, 2.65)], FLAG_GOLD)
        cloth([(2.5, 9.35), (12.6, 9.35), (14.0, 9.1), (14.3, 9.7),
               (12.7, 10.), (2.5, 10.)], (218, 146, 44, 255))
        cloth([(2.5, 2.), (3.2, 2.), (3.2, 10.), (2.5, 10.)], (150, 37, 35, 255))
        # A beveled coin diamond, retaining the original flag's insignia.
        cloth([(5.65, 5.9), (8.1, 3.05), (10.55, 5.9), (8.1, 8.75)],
              (124, 43, 31, 255))
        cloth([(5.9, 5.75), (8.1, 3.35), (10.3, 5.75), (8.1, 8.15)], FLAG_GOLD)
        cloth([(6.45, 5.75), (8.1, 3.95), (9.75, 5.75), (8.1, 7.55)], FLAG_CREAM)
        cloth([(7.72, 4.75), (8.48, 4.75), (8.48, 6.75), (7.72, 6.75)],
              (184, 112, 30, 255))

    return rasterize_logical(FLAG_LOGICAL, SCALE, painter)


def _pipe_body_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "stack_top": {"x": PIPE_FRAME[0] / 2, "y": 0.0},
            "stack_bottom": {"x": PIPE_FRAME[0] / 2, "y": float(PIPE_FRAME[1])},
        },
        "construction": {"kind": "pipe_body", "repeat_axis": "y"},
    }


def _pipe_top_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "body_seam": {"x": PIPE_FRAME[0] / 2, "y": float(PIPE_FRAME[1])},
            "mouth_center": {"x": PIPE_FRAME[0] / 2, "y": 4.0},
        },
        "construction": {"kind": "pipe_top"},
    }


def _pole_body_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "stack_top": {"x": POLE_FRAME[0] / 2, "y": 0.0},
            "stack_bottom": {"x": POLE_FRAME[0] / 2, "y": float(POLE_FRAME[1])},
        },
        "construction": {"kind": "flag_pole_body", "repeat_axis": "y"},
    }


def _pole_top_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "body_seam": {"x": POLE_FRAME[0] / 2, "y": float(POLE_FRAME[1])},
            "flag_mount": {"x": POLE_FRAME[0] / 2 + 2.0, "y": 12.0},
        },
        "construction": {"kind": "flag_pole_top"},
    }


def _flag_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "tie_upper": {"x": 4.0, "y": 10.0},
            "tie_lower": {"x": 4.0, "y": 36.0},
            "pole_mount": {"x": 4.0, "y": 23.0},
        },
        "construction": {"kind": "flag", "attach_to": "flag_pole_top.flag_mount"},
    }


# ── lava ──────────────────────────────────────────────────────────────────
LAVA_LOGICAL = (16, 16)
LAVA_FRAME = (LAVA_LOGICAL[0] * SCALE, LAVA_LOGICAL[1] * SCALE)
LAVA_FRAMES = 4
#: The logical row of the top of the lava in its top frame, in the mean. The
#: rows over it are air with the light of the lava in it.
LAVA_SURFACE = 8
LAVA_SURFACE_PX = float(LAVA_SURFACE * SCALE)

LAVA_WHITE: RGBA = (255, 244, 190, 255)
LAVA_YELLOW: RGBA = (255, 206, 84, 255)
LAVA_ORANGE: RGBA = (255, 132, 36, 255)
LAVA_RED: RGBA = (232, 54, 30, 255)
LAVA_DEEP: RGBA = (160, 22, 30, 255)
LAVA_DARK: RGBA = (92, 10, 28, 255)
#: The light of the lava in the air over it, at the lava and at its top.
LAVA_GLOW: RGBA = (255, 110, 40, 96)


def _lava_grid() -> list:
    return [[TRANSPARENT for _ in range(LAVA_LOGICAL[0])] for _ in range(LAVA_LOGICAL[1])]


def _lava_image(grid: list) -> Image.Image:
    image = Image.new("RGBA", LAVA_LOGICAL, TRANSPARENT)
    image.putdata([colour for row in grid for colour in row])
    return image.resize(LAVA_FRAME, Image.NEAREST)


def _lava_wave(x: int, frame_idx: int, nframes: int) -> int:
    """The row of the top of the lava at column `x`: one wave to the frame
    width, which goes one part of the width along in each frame."""
    phase = (x / LAVA_LOGICAL[0] - frame_idx / float(max(nframes, 1))) * 2.0 * math.pi
    return LAVA_SURFACE + int(round(1.2 * math.sin(phase)))


def _lava_top_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    width, height = LAVA_LOGICAL
    grid = _lava_grid()
    for x in range(width):
        top = _lava_wave(x, frame_idx, nframes)
        # A skin of light on the wave, then the hot lava, then the red of the body.
        bands = ((LAVA_WHITE, 1), (LAVA_YELLOW, 1), (LAVA_ORANGE, 2 + (x + frame_idx) % 2))
        y = top
        for colour, rows in bands:
            for _ in range(rows):
                if y < height:
                    grid[y][x] = colour
                y += 1
        while y < height:
            grid[y][x] = LAVA_RED
            y += 1
    # A bubble that comes up, grows and breaks, one time in the four frames.
    bx = 11
    by = _lava_wave(bx, frame_idx, nframes)
    if frame_idx % 4 == 1:
        grid[by - 1][bx] = LAVA_YELLOW
    elif frame_idx % 4 == 2:
        for dx, dy in ((0, -2), (-1, -1), (1, -1)):
            grid[by + dy][bx + dx] = LAVA_YELLOW
        grid[by - 1][bx] = LAVA_WHITE
    elif frame_idx % 4 == 3:
        for dx, dy in ((-2, -2), (2, -2), (0, -3)):
            grid[by + dy][(bx + dx) % width] = LAVA_ORANGE
    image = _lava_image(grid)
    # The light in the air: none at the top of the frame, most at the lava.
    # It is a smooth ramp, not pixels: it is light, and it is not a thing.
    glow = Image.new("RGBA", LAVA_FRAME, TRANSPARENT)
    pixels = glow.load()
    for y in range(LAVA_FRAME[1]):
        alpha = int(LAVA_GLOW[3] * min(1.0, y / (LAVA_SURFACE_PX + SCALE)) ** 1.6)
        for x in range(LAVA_FRAME[0]):
            pixels[x, y] = (*LAVA_GLOW[:3], alpha)
    glow.alpha_composite(image)
    return glow


def _lava_body_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    width, height = LAVA_LOGICAL
    grid = _lava_grid()
    for y in range(height):
        for x in range(width):
            # Three bands, each with a toothed edge, from the red of the top
            # to the dark of the deep.
            tooth = (x + y) % 2
            if y < 5 + tooth:
                colour = LAVA_RED
            elif y < 11 + tooth:
                colour = LAVA_DEEP
            else:
                colour = LAVA_DARK
            grid[y][x] = colour
    # Lumps of hot lava that go slowly along under the top.
    shift = frame_idx * width // max(nframes, 1)
    for x0, y0, long in ((1, 2, 4), (9, 4, 3), (5, 8, 3), (13, 10, 2)):
        for dx in range(long):
            grid[y0][(x0 + dx + shift) % width] = LAVA_ORANGE if y0 < 6 else LAVA_RED
    return _lava_image(grid)


def _lava_top_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "surface": {"x": LAVA_FRAME[0] / 2, "y": LAVA_SURFACE_PX},
            "body_seam": {"x": LAVA_FRAME[0] / 2, "y": float(LAVA_FRAME[1])},
        },
        "construction": {"kind": "lava_top", "repeat_axis": "x"},
    }


def _lava_body_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {"stack_top": {"x": LAVA_FRAME[0] / 2, "y": 0.0}},
        "construction": {"kind": "lava_body", "repeat_axis": "x"},
    }


# ── the switch of the castle ────────────────────────
SWITCH_LOGICAL = (16, 16)
SWITCH_FRAME = (SWITCH_LOGICAL[0] * SCALE, SWITCH_LOGICAL[1] * SCALE)
SWITCH_STONE: RGBA = (112, 104, 128, 255)
SWITCH_STONE_LIGHT: RGBA = (164, 156, 180, 255)
SWITCH_STONE_DARK: RGBA = (62, 54, 78, 255)
SWITCH_BRASS: RGBA = (248, 201, 70, 255)
SWITCH_BRASS_DARK: RGBA = (170, 118, 36, 255)
SWITCH_RED: RGBA = (232, 54, 30, 255)
SWITCH_RED_LIGHT: RGBA = (255, 132, 96, 255)
SWITCH_RED_DARK: RGBA = (150, 22, 30, 255)
SWITCH_SPENT: RGBA = (110, 40, 48, 255)
SWITCH_SPENT_DARK: RGBA = (70, 24, 36, 255)


# The castle sequence lowers the player's support by 15 world px. The
# switch is drawn in a 48-world-px square, so 5 of our 16 logical units
# must separate the highest points of the raised and recessed cap.
SWITCH_CAP_TRAVEL = 5.0


def _switch_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A mechanical castle switch with a recessed, rigid moving cap.

    Keep the fixed-canvas flipbook: the game selects one of two states,
    with only a tiny status-light pulse in the raised state. No extra
    runtime part draws or changes to the castle sequence are necessary.
    """
    del nframes
    down = animation == "pressed"
    drop = SWITCH_CAP_TRAVEL if down else 0.0
    stone_mid = (135, 126, 149, 255)
    stone_shadow = (82, 75, 99, 255)
    brass_high = (255, 226, 143, 255)
    brass_shadow = (110, 74, 34, 255)
    red_mid = (204, 42, 35, 255)
    red_high = (255, 179, 133, 255)
    metal = (169, 167, 181, 255)
    metal_dark = (76, 73, 91, 255)
    status = (105, 222, 151, 255) if down else (
        (255, 226, 124, 255) if frame_idx % 2 else (223, 160, 57, 255)
    )

    def painter(px: PixelCanvas) -> None:
        # Solid chamfered stone plinth, with its full bottom on the floor.
        px.polygon([(2., 9.), (14., 9.), (15., 10.25), (15., 16.),
                    (1., 16.), (1., 10.25)], fill=OUTLINE)
        px.polygon([(2.25, 9.5), (13.75, 9.5), (14.5, 10.5),
                    (14.5, 15.5), (1.5, 15.5), (1.5, 10.5)], fill=stone_shadow)
        px.polygon([(2.25, 9.5), (13.75, 9.5), (14.5, 10.5),
                    (1.5, 10.5)], fill=SWITCH_STONE_LIGHT)
        px.polygon([(2., 10.75), (14., 10.75), (14., 14.75),
                    (13.5, 15.25), (2.5, 15.25), (2., 14.75)], fill=SWITCH_STONE)
        px.line([(2.25, 14.75), (2.25, 11.), (13.5, 11.)], fill=stone_mid, width=.25)
        px.line([(2.75, 15.25), (13.5, 15.25), (14., 14.75)], fill=SWITCH_STONE_DARK, width=.25)

        # Inset status panel: keep the plinth face simple, and let it light up
        # only after the switch is pressed.
        panel_fill = SWITCH_STONE_DARK if not down else status
        panel_inner = stone_shadow if not down else (204, 255, 217, 255)
        px.rounded_rect(5., 11.5, 11., 14.75, radius=.5, fill=panel_fill,
                        outline=OUTLINE, width=.25)
        px.rounded_rect(5.5, 12.0, 10.5, 14.25, radius=.35, fill=panel_inner)
        if down:
            px.line([(6.0, 12.45), (7.1, 12.2), (8.5, 12.15)], fill=(244, 255, 248, 255), width=.35)
            px.line([(5.9, 13.75), (10.1, 13.75)], fill=(102, 172, 126, 255), width=.25)
        else:
            px.line([(6.0, 12.4), (10.0, 12.4)], fill=stone_mid, width=.25)
            px.line([(6.0, 13.9), (10.0, 13.9)], fill=SWITCH_STONE_DARK, width=.25)

        # Two inset indicators, not floating highlights.
        for x in (3.25, 12.75):
            px.ellipse(x-.75, 12.1, x+.75, 13.6, fill=OUTLINE)
            px.ellipse(x-.45, 12.4, x+.45, 13.3, fill=status)
            px.rect(x-.2, 12.5, x+.05, 12.75, fill=brass_high if not down else (204, 255, 217, 255))

        # Socket rear rim and dark bore. The front lip is drawn last so the
        # plunger is physically occluded by the same fixed housing.
        px.ellipse(2., 7., 14., 10.25, fill=brass_shadow, outline=OUTLINE, width=.5)
        px.ellipse(2.5, 7.5, 13.5, 9.75, fill=SWITCH_BRASS_DARK)
        px.ellipse(3.25, 7.5, 12.75, 9.5, fill=OUTLINE)
        px.line([(3., 8.), (4.25, 7.5), (11.75, 7.5), (13., 8.)], fill=brass_high, width=.25)

        # Cylindrical steel stem, behind the cap and collar.
        if not down:
            px.rounded_rect(5., 4.5, 11., 8.5, radius=.5, fill=metal_dark, outline=OUTLINE, width=.5)
            px.rect(5.75, 5., 7., 8.25, fill=metal)
            px.rect(7., 5., 9.75, 8.25, fill=(113, 111, 129, 255))
            px.rect(5.5, 6.75, 10.5, 7., fill=OUTLINE)

        # One cap geometry in both states. It translates, rather than
        # shrinking or changing into an unrelated rectangle when pressed.
        def cap_poly(points, **kwargs):
            px.polygon([(x, y + drop) for x, y in points], **kwargs)

        cap_poly([(3., 2.75), (13., 2.75), (13., 4.25), (12.5, 5.),
                  (10.75, 5.5), (5.25, 5.5), (3.5, 5.), (3., 4.25)],
                 fill=SWITCH_RED_DARK, outline=OUTLINE, width=.5)
        cap_poly([(3.5, 3.5), (5.5, 4.25), (10.5, 4.25), (12.5, 3.5),
                  (12.5, 4.25), (10.5, 4.9), (5.5, 4.9), (3.5, 4.25)], fill=red_mid)
        px.ellipse(3., 1.5+drop, 13., 4.25+drop, fill=SWITCH_RED,
                   outline=OUTLINE, width=.5)
        px.ellipse(3.75, 2.+drop, 12.25, 3.75+drop, fill=SWITCH_RED_LIGHT)
        px.ellipse(4.25, 2.25+drop, 11.75, 3.75+drop, fill=SWITCH_RED)
        px.line([(4.25, 2.65+drop), (5.25, 2.25+drop), (7.25, 2.1+drop)],
                fill=red_high, width=.4)

        # Fixed front wall of the socket hides the cap's lower edge when down.
        px.polygon([(2., 8.5), (3.5, 9.), (5., 9.25), (11., 9.25), (12.5, 9.),
                    (14., 8.5), (14., 10.), (12.5, 10.5), (3.5, 10.5), (2., 10.)],
                   fill=SWITCH_BRASS_DARK, outline=OUTLINE, width=.5)
        px.line([(2.5, 9.), (4., 9.5), (12., 9.5), (13.5, 9.)], fill=brass_high, width=.5)
        px.line([(3., 10.), (13., 10.)], fill=brass_shadow, width=.25)

    return rasterize_logical(SWITCH_LOGICAL, SCALE, painter)


def _switch_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {"construction": {"kind": "switch"}}


# ── the gate past the switch ────────────────────────
GATE_LOGICAL = (16, 48)
GATE_FRAME = (GATE_LOGICAL[0] * SCALE, GATE_LOGICAL[1] * SCALE)
# The part of the gate that stays in the doorway when it is open: its points.
GATE_POINTS = 6.0
# One row for each position of the gate. The game names them in this sequence.
# The gate that is down is `idle`: a prop with no `idle` row is not drawn.
GATE_ROWS = ("idle", "rise_1", "rise_2", "rise_3", "rise_4", "open")


def _gate_lift(animation: str) -> float:
    """How far the gate is up, in logical units."""
    travel = GATE_LOGICAL[1] - GATE_POINTS
    return travel * GATE_ROWS.index(animation) / (len(GATE_ROWS) - 1)


def _gate_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A portcullis: three bars of iron with points, and three bands across
    them. A row draws it `_gate_lift` up: the top of the frame cuts it, as the
    wall over a doorway does."""
    del frame_idx, nframes
    up = _gate_lift(animation)

    def painter(px: PixelCanvas) -> None:
        tall = float(GATE_LOGICAL[1])
        # The bars, each with a point at its end.
        for x in (1.5, 6.5, 11.5):
            px.rect(x, -up, x + 3.0, tall - 4.0 - up, fill=SWITCH_STONE_DARK, outline=OUTLINE, width=0.5)
            px.rect(x + 0.5, -up, x + 2.5, tall - 4.0 - up, fill=SWITCH_STONE)
            px.rect(x + 0.5, -up, x + 1.25, tall - 4.0 - up, fill=SWITCH_STONE_LIGHT)
            px.polygon(
                [(x, tall - 4.0 - up), (x + 3.0, tall - 4.0 - up), (x + 1.5, tall - up)],
                fill=SWITCH_STONE,
                outline=OUTLINE,
                width=0.5,
            )
        # The bands, with a rivet where a band goes across a bar.
        for y in (5.0, 20.0, 35.0):
            px.rect(0.0, y - up, 16.0, y + 3.5 - up, fill=SWITCH_STONE_DARK, outline=OUTLINE, width=0.5)
            px.rect(0.5, y + 0.5 - up, 15.5, y + 1.25 - up, fill=SWITCH_STONE_LIGHT)
            for x in (2.5, 7.5, 12.5):
                px.rect(x, y + 1.25 - up, x + 1.0, y + 2.25 - up, fill=SWITCH_BRASS)

    return rasterize_logical(GATE_LOGICAL, SCALE, painter)


def _gate_meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del frame_idx, nframes
    return {"construction": {"kind": "gate", "lift": _gate_lift(animation)}}


SPECS: Dict[str, ConstructionSpec] = {
    "super_mary_o_pipe_body": ConstructionSpec(
        target_name="super_mary_o_pipe_body",
        display_name="Mary-O Pipe Body",
        frame_size=PIPE_FRAME,
        rows=[("idle", 1, 150)],
        renderer=_pipe_body_frame,
        frame_meta=_pipe_body_meta,
        traits=("scenery", "pipe", "construction", "stackable"),
    ),
    "super_mary_o_pipe_top": ConstructionSpec(
        target_name="super_mary_o_pipe_top",
        display_name="Mary-O Pipe Top",
        frame_size=PIPE_FRAME,
        rows=[("idle", 1, 150)],
        renderer=_pipe_top_frame,
        frame_meta=_pipe_top_meta,
        traits=("scenery", "pipe", "construction", "cap"),
    ),
    "super_mary_o_flag_pole_body": ConstructionSpec(
        target_name="super_mary_o_flag_pole_body",
        display_name="Mary-O Flag Pole Body",
        frame_size=POLE_FRAME,
        rows=[("idle", 1, 150)],
        renderer=_pole_body_frame,
        frame_meta=_pole_body_meta,
        traits=("scenery", "flagpole", "construction", "stackable"),
    ),
    "super_mary_o_flag_pole_top": ConstructionSpec(
        target_name="super_mary_o_flag_pole_top",
        display_name="Mary-O Flag Pole Top",
        frame_size=POLE_FRAME,
        rows=[("idle", 1, 150)],
        renderer=_pole_top_frame,
        frame_meta=_pole_top_meta,
        traits=("scenery", "flagpole", "construction", "cap"),
    ),
    "super_mary_o_flag": ConstructionSpec(
        target_name="super_mary_o_flag",
        display_name="Mary-O Goal Flag",
        frame_size=FLAG_FRAME,
        rows=[("idle", 4, 120)],
        renderer=_flag_frame,
        frame_meta=_flag_meta,
        traits=("scenery", "flag", "goal", "animated"),
    ),
    "super_mary_o_lava_top": ConstructionSpec(
        target_name="super_mary_o_lava_top",
        display_name="Mary-O Lava Top",
        frame_size=LAVA_FRAME,
        rows=[("idle", LAVA_FRAMES, 170)],
        renderer=_lava_top_frame,
        frame_meta=_lava_top_meta,
        traits=("scenery", "lava", "construction", "animated"),
    ),
    "super_mary_o_lava_body": ConstructionSpec(
        target_name="super_mary_o_lava_body",
        display_name="Mary-O Lava Body",
        frame_size=LAVA_FRAME,
        rows=[("idle", LAVA_FRAMES, 260)],
        renderer=_lava_body_frame,
        frame_meta=_lava_body_meta,
        traits=("scenery", "lava", "construction", "animated"),
    ),
    "super_mary_o_switch": ConstructionSpec(
        target_name="super_mary_o_switch",
        display_name="Mary-O Castle Switch",
        frame_size=SWITCH_FRAME,
        rows=[("idle", 2, 420), ("pressed", 1, 150)],
        renderer=_switch_frame,
        frame_meta=_switch_meta,
        traits=("scenery", "switch", "goal", "animated"),
    ),
    "super_mary_o_gate": ConstructionSpec(
        target_name="super_mary_o_gate",
        display_name="Mary-O Castle Gate",
        frame_size=GATE_FRAME,
        rows=[(row, 1, 150) for row in GATE_ROWS],
        renderer=_gate_frame,
        frame_meta=_gate_meta,
        traits=("scenery", "gate", "goal", "construction"),
    ),
}


def _actor_metadata(spec: ConstructionSpec) -> dict:
    return {
        "actor": {
            "character_id": f"prop_{spec.target_name}",
            "display_name": spec.display_name,
        },
        "body": {
            "body_plan": "StaticProp",
            "body_kind": "Scenery",
            "mass_class": "Static",
            "locomotion_hint": "None",
            "traits": list(spec.traits),
        },
        "tags": list(spec.traits),
    }


def _render_spec(spec: ConstructionSpec, out_dir: str | Path) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=spec.target_name,
        rows=spec.rows,
        render_fn=spec.renderer,
        out_dir=out_dir,
        frame_size=spec.frame_size,
        frame_meta_fn=spec.frame_meta,
        label_width=160,
        auto_crop=False,
        actor_metadata=_actor_metadata(spec),
    )
    return [
        outputs[key]
        for key in (
            "canonical",
            "canonical_transparent",
            "spritesheet",
            "yaml",
            "ron",
            "actor",
            "preview",
        )
    ]


def render_construction_preview(out_path: str | Path) -> Path:
    """Render one code-generated composition showing how the pieces stack."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (384, 288), SKY_BLUE)

    # Ground strip.
    for y in range(240, 288):
        for x in range(384):
            canvas.putpixel((x, y), (176, 118, 64, 255))

    pipe_x = 48
    pipe_bottom = 240
    body = _pipe_body_frame("idle", 0, 1)
    top = _pipe_top_frame("idle", 0, 1)
    for i in range(4):
        canvas.alpha_composite(body, (pipe_x, pipe_bottom - (i + 1) * body.height))
    canvas.alpha_composite(top, (pipe_x, pipe_bottom - 5 * body.height))

    pole_x = 248
    pole_bottom = 240
    pole_body = _pole_body_frame("idle", 0, 1)
    pole_top = _pole_top_frame("idle", 0, 1)
    for i in range(6):
        canvas.alpha_composite(
            pole_body,
            (pole_x, pole_bottom - (i + 1) * pole_body.height),
        )
    pole_top_y = pole_bottom - 7 * pole_body.height
    canvas.alpha_composite(pole_top, (pole_x, pole_top_y))
    flag = _flag_frame("idle", 2, 4)
    canvas.alpha_composite(flag, (pole_x + 14, pole_top_y + 4))

    canvas.save(out_path)
    return out_path


TARGETS = {
    name: {
        "render": (lambda out_dir, _spec=spec, **opts: _render_spec(_spec, out_dir)),
        "actor_metadata": _actor_metadata(spec),
    }
    for name, spec in SPECS.items()
}

__all__ = ["SPECS", "TARGETS", "render_construction_preview"]
