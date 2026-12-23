"""The two IntroLabTiles cells in intro_wake_room at 8e0efb6e09."""

from PIL import Image, ImageDraw

from . import skins
from ..targets.tiles import intro_lab_tileset as lab


def _cell(key: str) -> Image.Image:
    # The old atlas wrote RGBA directly and kept the 32 px design grid.
    tile = next(tile for tile in lab.TILES if tile.key == key)
    canvas = Image.new("RGBA", (lab.CANVAS_TILE, lab.CANVAS_TILE))
    tile.draw(ImageDraw.Draw(canvas, "RGBA"))
    return canvas.resize((lab.DESIGN_TILE, lab.DESIGN_TILE), Image.Resampling.LANCZOS)


def _repeat(cell: Image.Image, size: tuple[int, int]) -> Image.Image:
    panel = Image.new("RGBA", size)
    for y in range(0, panel.height, cell.height):
        for x in range(0, panel.width, cell.width):
            panel.paste(cell, (x, y))
    return panel.resize((panel.width * skins.PX_PER_UNIT, panel.height * skins.PX_PER_UNIT),
                        Image.Resampling.NEAREST)


def fill() -> Image.Image:
    return _repeat(_cell("wall_plain"), skins.FILL)


def oneway() -> Image.Image:
    # Align the top of the plate with the 16 px collision surface.
    return _repeat(_cell("platform_single").crop((0, 10, 32, 26)), skins.ONEWAY)
