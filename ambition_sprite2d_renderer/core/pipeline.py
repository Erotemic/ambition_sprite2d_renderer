"""The render spine's per-frame primitive: :func:`render_frame`.

Every drawer-style sprite is produced the same way — rasterize a ``draw(d, s)``
callable onto a supersampled canvas, downsample, then crop. That logic was
copied across ``entities.py``, ``sheet_build.py``, ``sheet.py`` and others;
this is the one canonical copy.

The ``scale`` parameter shrinks every dimension proportionally (``scale=0.25``
→ a 32×32 thumbnail of a 128×128 sprite). Because the working scale ``s`` passed
to the drawer is ``scale * supersample`` and drawers multiply their coordinates
by ``s``, geometry tracks ``scale`` automatically — which is what makes
millisecond render tests possible (GOALS.md #1/#3).

Pillow + stdlib only.
"""
from __future__ import annotations

from typing import Callable, Tuple

from PIL import Image, ImageDraw

from .draw import blending_draw, downsample
from ..profiling import profile

DrawFn = Callable[["ImageDraw.ImageDraw", float], None]
Size = Tuple[int, int]

# Crop modes. ``tight`` crops to the alpha bbox + padding (most sprites);
# ``ground`` is ``tight`` but keeps the bottom edge flush so the lowest opaque
# row is the sprite's feet (doors / standing props); ``none`` returns the full
# canvas (tiles that must repeat seamlessly).
CROP_TIGHT = "tight"
CROP_GROUND = "ground"
CROP_NONE = "none"


@profile
def render_frame(
    draw: DrawFn,
    base_size: Size = (128, 128),
    *,
    scale: float = 1.0,
    supersample: int = 4,
    crop: str = CROP_TIGHT,
    crop_padding: int = 4,
    replace_alpha: bool = False,
) -> Image.Image:
    """Rasterize ``draw`` at ``base_size * scale`` (supersampled), then crop.

    The draw object composites translucent ink. Set ``replace_alpha`` for
    a texture that stores the last drawn alpha at each pixel.
    """
    bw, bh = base_size
    ss = max(1, int(supersample))
    s = scale * ss
    work = (max(1, round(bw * s)), max(1, round(bh * s)))
    img = Image.new("RGBA", work, (0, 0, 0, 0))
    pen = ImageDraw.Draw(img) if replace_alpha else blending_draw(img)  # raw-draw-ok: Write source alpha values.
    draw(pen, float(s))
    out_size = (max(1, round(bw * scale)), max(1, round(bh * scale)))
    img = downsample(img, out_size)
    return crop_to_content(img, crop, crop_padding)


def crop_to_content(img: Image.Image, crop: str = CROP_TIGHT, crop_padding: int = 4) -> Image.Image:
    """``img`` cropped to its opaque content plus ``crop_padding`` (``render_frame``'s
    last step, for an image painted some other way)."""
    if crop == CROP_NONE:
        return img
    bbox = img.getchannel("A").getbbox()
    if bbox is None:
        return img
    pad = max(0, int(crop_padding))
    left, top, right, bottom = bbox
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(img.width, right + pad)
    # Grounded sprites keep the bottom flush (no padding) so the texture's
    # bottom row == the feet; the runtime plants that edge on the floor.
    bottom = bottom if crop == CROP_GROUND else min(img.height, bottom + pad)
    return img.crop((left, top, right, bottom))
