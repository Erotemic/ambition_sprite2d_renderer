"""A lump of burning coal, as Papa Bear throws it.

One transparent PNG that the game loads as the `coal_lump` projectile visual
(`projectile_visuals.ron`): a faceted black lump, lit from above, with fire
in its cracks.
"""

from __future__ import annotations

from pathlib import Path
from shutil import copy2
from typing import Iterable, List

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ambition_sprite2d_renderer.core.draw import blending_draw

TARGET_NAME = "coal_lump"
SHEET_FILES = (
    f"{TARGET_NAME}.png",
    # The packed sheet and its sidecars ship too: a published manifest naming
    # an unpublished page is a broken package contract.
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
)

WORK_SIZE = 512
FINAL_SIZE = 128
OUTPUT_NAME = f"{TARGET_NAME}.png"
ROWS = [("idle", 1, 100)]

OUTLINE = (24, 20, 24, 255)
COAL = (46, 43, 45, 255)
COAL_DARK = (28, 26, 29, 255)
COAL_LIGHT = (92, 86, 88, 255)
EMBER = (211, 94, 48, 255)
EMBER_LIGHT = (255, 190, 110, 255)

#: The corners of the lump, from its middle, as shares of its radius.
CORNERS = ((-.35, -.92), (.42, -.88), (.96, -.30), (.88, .42), (.34, .94), (-.48, .86), (-.98, .28), (-.84, -.46))
HEART = (.10, -.12)
CRACKS = (((-.86, .10), (-.42, -.02), (-.22, .24), (.12, .06), (.38, .34), (.80, .22)), ((-.22, .24), (-.30, .52), (-.12, .84)))


def _render_lump() -> Image.Image:
    img = Image.new("RGBA", (WORK_SIZE, WORK_SIZE), (0, 0, 0, 0))
    d = blending_draw(img)
    c, r = WORK_SIZE / 2, WORK_SIZE * 0.42

    def at(point) -> tuple:
        return (c + r * point[0], c + r * point[1])

    ring = list(CORNERS)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        up = (a[1] + b[1]) / 2
        d.polygon([at(a), at(b), at(HEART)], fill=COAL_LIGHT if up < -.6 else COAL if up < .3 else COAL_DARK)
    for width, color in ((40, EMBER), (15, EMBER_LIGHT)):
        for crack in CRACKS:
            d.line([at(p) for p in crack], fill=color, width=width, joint="curve")
    d.polygon([at(p) for p in ring], outline=OUTLINE, width=16)
    return img.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)


def render_sheet(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=lambda _anim, _frame_idx, _nframes: _render_lump(),
        out_dir=out_dir,
        frame_size=(FINAL_SIZE, FINAL_SIZE),
        auto_crop=True,
        crop_margin=4,
    )
    copy2(outputs["canonical_transparent"], out_dir / OUTPUT_NAME)
    return [
        out_dir / OUTPUT_NAME,
        outputs["canonical_transparent"],
        outputs["spritesheet"],
        outputs["preview"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
    ]


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=lambda _anim, _frame_idx, _nframes: _render_lump(),
        out_dir=out_dir,
        frame_size=(FINAL_SIZE, FINAL_SIZE),
        auto_crop=True,
        crop_margin=4,
    )
    return outputs["canonical_transparent"]




def render(out_dir: str | Path, **opts) -> List[Path]:
    return render_sheet(out_dir, **opts)
