"""Shared pixel artwork for the live and spent Mary-O bonus block.

Author on a 32-pixel grid, independent of the standalone entity and tile-atlas
publication pipelines. The editor takes a nearest-neighbor 16-pixel rendition.
The full square remains opaque; the spent block changes material, not shape.
"""
from PIL import Image, ImageDraw

from ..core.draw import blending_draw

# The exclamation stem starts well above the curved question-mark crown.
# Runs are half-open; keep the dot separate at both supported resolutions.
GLYPH = (57, 34, 20, 255)
HOOK_RUNS = (
    (10, 11, 22), (11, 9, 24), (12, 8, 25),
    (13, 8, 12), (14, 8, 11),
    (13, 22, 26), (14, 22, 26), (15, 21, 25),
    (16, 20, 24), (17, 18, 23), (18, 15, 21), (19, 15, 20),
)


def paint_bonus_block(d: ImageDraw.ImageDraw, s: float, *, spent: bool) -> None:
    """Paint the 32x32 block at the entity renderer's supersampling scale."""
    def rect(x0, y0, x1, y1, color):
        d.rectangle((round(x0*s), round(y0*s), round(x1*s)-1,
                     round(y1*s)-1), fill=color)

    if spent:
        outline = '#443b38'
        frame = '#817369'
        hi = '#b9ab95'
        lo = '#63554f'
        seam = '#52463e'
        face = '#968672'
        face_hi = '#a79782'
        face_lo = '#847362'
        pin_hi, pin_lo = '#c0ac91', '#625249'
    else:
        outline = '#633317'
        frame = '#d99030'
        hi = '#fff0a5'
        lo = '#ad5a1a'
        seam = '#a9631e'
        face = '#f5bd46'
        face_hi = '#ffd66e'
        face_lo = '#e6a232'
        pin_hi, pin_lo = '#ffeb9c', '#98501d'

    # Solid outline, broad raised rim, and a recessed golden face. All
    # coordinate ranges are aligned to the logical grid for crisp tiling.
    rect(0, 0, 32, 32, outline)
    rect(2, 2, 30, 30, frame)
    rect(2, 2, 30, 4, hi)
    rect(2, 4, 4, 30, hi)
    rect(4, 28, 30, 30, lo)
    rect(28, 4, 30, 28, lo)
    rect(4, 4, 28, 28, seam)
    rect(5, 5, 27, 27, face)
    # Broad material bands, rather than a shaded copy of the glyph.
    rect(5, 5, 27, 7, face_hi)
    rect(5, 25, 27, 27, face_lo)
    # Small inset corner pins, visually separated from the surrounding rim.
    for x, y in ((5, 5), (24, 5), (5, 24), (24, 24)):
        rect(x, y, x+3, y+3, pin_lo)
        rect(x, y, x+2, y+2, pin_hi)

    if not spent:
        # One connected, high-contrast mark: neither a shadow nor a font.
        for y, x0, x1 in HOOK_RUNS:
            rect(x0, y, x1, y+1, GLYPH)
        rect(14, 6, 18, 14, GLYPH)
        rect(14, 14, 17, 20, GLYPH)
        rect(15, 20, 17, 21, GLYPH)
        rect(14, 23, 18, 26, GLYPH)


def bonus_block_image(size: int, *, spent: bool) -> Image.Image:
    """Raster version for the 16px tile atlas, with no font dependency."""
    image = Image.new('RGBA', (32, 32))
    paint_bonus_block(blending_draw(image), 1, spent=spent)
    return image if size == 32 else image.resize((size, size), Image.Resampling.NEAREST)
