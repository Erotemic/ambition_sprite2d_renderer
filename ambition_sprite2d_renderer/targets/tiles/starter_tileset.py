"""The tileset of a new game's first map: earth and grass, planks, a ladder,
a back wall and some decor, 16 pixels a tile.

The place of each tile is a contract with `ambition_ldtk_tools world starter`
(`ambition_ldtk_tools/starter_tiles.py`), which writes the LDtk rules for it:
an author can draw over this picture and keep the rules.

- 0 to 46: earth, by which of its eight neighbours are earth (`EARTH_MASKS`).
- 48 to 51: plank, alone, left end, middle, right end. 52, 53: ladder, top.
- 56 to 59: back wall, two plain ones, a crack, a window.
- 64 to 75: decor. The rest is empty.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import yaml
from PIL import Image

TARGET_NAME = "starter_tileset"
#: The sheet and its manifest; without them discovery expects a `_spritesheet.png`.
SHEET_FILES = (f"{TARGET_NAME}.png", f"{TARGET_NAME}.yaml")
TILE = 16
COLS = 8
ROWS = 10

N, NE, E, SE, S, SW, W, NW = (1 << bit for bit in range(8))
#: A corner counts only when both sides beside it are earth: 47 masks.
CORNERS = {NE: N | E, SE: S | E, SW: S | W, NW: N | W}
EARTH_MASKS = sorted({
    sum(bit for bit in (N, E, S, W) if mask & bit)
    | sum(corner for corner, sides in CORNERS.items() if mask & corner and mask & sides == sides)
    for mask in range(256)
})

INK = (43, 33, 52, 255)
EARTH = (150, 98, 66, 255)
EARTH_DARK = (120, 76, 56, 255)
GRASS = (104, 178, 78, 255)
GRASS_LIGHT = (154, 212, 104, 255)
WOOD = (206, 156, 92, 255)
WOOD_DARK = (166, 116, 70, 255)
WALL = (92, 90, 118, 255)
WALL_LINE = (74, 72, 100, 255)
WALL_LIGHT = (110, 108, 138, 255)
SKY = (140, 196, 214, 255)
STONE = (150, 152, 164, 255)
STONE_DARK = (116, 118, 134, 255)
RED = (222, 92, 84, 255)
YELLOW = (244, 206, 98, 255)
WHITE = (244, 240, 226, 255)

Dot = Callable[[int, int, tuple[int, int, int, int]], None]


def _box(dot: Dot, x0: int, y0: int, x1: int, y1: int, colour) -> None:
    """Fill the box; both ends are in it."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dot(x, y, colour)


def _earth(dot: Dot, mask: int) -> None:
    last = TILE - 1
    _box(dot, 0, 0, last, last, EARTH)
    if mask == 255:
        for x, y in ((3, 4), (4, 4), (11, 10), (12, 10), (12, 11)):
            dot(x, y, EARTH_DARK)
    if not mask & S:
        _box(dot, 0, last - 2, last, last - 1, EARTH_DARK)
        _box(dot, 0, last, last, last, INK)
    if not mask & W:
        _box(dot, 0, 0, 0, last, INK)
    if not mask & E:
        _box(dot, last, 0, last, last, INK)
    if not mask & N:
        _box(dot, 0, 1, last, 4, GRASS)
        _box(dot, 0, 1, last, 1, GRASS_LIGHT)
        for x in (1, 2, 6, 7, 8, 12, 13):
            dot(x, 5, GRASS)
        _box(dot, 0, 0, last, 0, INK)
        for side, x in ((W, 0), (E, last)):
            if not mask & side:
                _box(dot, x, 0, x, 5, INK)
    # An outer corner is round.
    for sides, x, y, dx, dy in ((N | W, 0, 0, 1, 1), (N | E, last, 0, -1, 1), (S | W, 0, last, 1, -1), (S | E, last, last, -1, -1)):
        if not mask & sides:
            for at in ((x, y), (x + dx, y), (x, y + dy)):
                dot(*at, (0, 0, 0, 0))
            dot(x + dx, y + dy, INK)
            dot(x + 2 * dx, y, INK)
            dot(x, y + 2 * dy, INK)
    # Where the earth turns inward, the lines of the two neighbours meet.
    for corner, x, y, dx, dy in ((NW, 0, 0, 1, 1), (NE, last, 0, -1, 1), (SW, 0, last, 1, -1), (SE, last, last, -1, -1)):
        if mask & CORNERS[corner] == CORNERS[corner] and not mask & corner:
            dot(x, y, INK)
            if corner in (NW, NE):
                for step in range(1, 5):
                    dot(x, y + step, GRASS)
                dot(x, y + 1, GRASS_LIGHT)
                dot(x + dx, y + 2 * dy, GRASS)


def _plank(dot: Dot, left_end: bool, right_end: bool) -> None:
    last = TILE - 1
    _box(dot, 0, 0, last, 6, INK)
    _box(dot, 0, 1, last, 5, WOOD)
    _box(dot, 0, 4, last, 5, WOOD_DARK)
    _box(dot, 7, 1, 7, 5, WOOD_DARK)
    for end, x in ((left_end, 0), (right_end, last)):
        if end:
            _box(dot, x, 0, x, 6, INK)


def _ladder(dot: Dot, top: bool) -> None:
    last = TILE - 1
    for y in (3, 11):
        _box(dot, 3, y - 1, last - 3, y + 2, INK)
        _box(dot, 3, y, last - 3, y + 1, WOOD)
    for x in (1, last - 3):
        _box(dot, x, 0, x + 2, last, INK)
        _box(dot, x + 1, 1 if top else 0, x + 1, last, WOOD)


def _wall(dot: Dot, kind: str) -> None:
    last = TILE - 1
    _box(dot, 0, 0, last, last, WALL)
    for y in (0, 8):
        _box(dot, 0, y, last, y, WALL_LINE)
    _box(dot, 4, 0, 4, 7, WALL_LINE)
    _box(dot, 12, 8, 12, last, WALL_LINE)
    if kind == "light":
        _box(dot, 5, 1, last, 7, WALL_LIGHT)
    if kind == "crack":
        for x, y in ((7, 2), (8, 3), (8, 4), (9, 5), (10, 6), (10, 7), (9, 9), (9, 10), (8, 11)):
            dot(x, y, INK)
    if kind == "window":
        _box(dot, 3, 2, 12, 13, INK)
        _box(dot, 4, 3, 11, 12, SKY)
        _box(dot, 7, 3, 8, 12, INK)
        _box(dot, 4, 7, 11, 8, INK)


def _rows(dot: Dot, rows: str, colours: dict[str, tuple[int, int, int, int]]) -> None:
    """Draw a small picture that stands on the bottom of the tile."""
    lines = rows.split()
    for y, line in enumerate(lines):
        for x, letter in enumerate(line):
            if letter != ".":
                dot((TILE - len(line)) // 2 + x, TILE - len(lines) + y, colours[letter])


_COLOURS = {
    "k": INK, "g": GRASS, "l": GRASS_LIGHT, "r": RED, "y": YELLOW, "w": WHITE, "s": STONE, "d": STONE_DARK,
    "b": WOOD, "n": WOOD_DARK,
}
DECOR = {
    "grass_small": ".k...k. klk.klk klgkglk kgggggk",
    "grass_tall": "..k...k.. .klk.klk. .klk.klk. kklgkglkk klggggglk kgggggggk",
    "flower_red": "..kkk.. .krrrk. krryrrk .krrrk. ..kgk.. .kkgkk. klggglk .kkgkk.",
    "flower_yellow": "..kkk.. .kyyyk. kyywyyk .kyyyk. ..kgk.. .kkgkk. klggglk .kkgkk.",
    "mushroom": "..kkkkk.. .krrwrrk. krwrrrrwk krrrrrrrk .kkwwwkk. ..kwwwk.. ..kwwwk..",
    "stone_small": "..kkkk.. .kssssk. ksssdddk kdddddddk",
    "stone_large": "...kkkkk.... ..ksssssk... .ksssssssk.. ksssssssddk. kssssssddddk kddddddddddk",
    "bush": "...kkk..kkk... ..klllkklllk.. .klggggggggk.. klgggggggglgk. kggglggggggggk kggggggglggggk .kggggggggggk.",
    "stump": ".kkkkkkkk. kwwbwwbwwk knkkkkkknk knbbnbbnbk knbbnbbnbk kkbbnbbnkk",
    "sign": "kkkkkkkkkkkk kbbbbbbbbbbk kbnnnnnnbbbk kbbbbbbbbbbk kbnnnnbbbbbk kkkkkkkkkkkk ....kbnk.... ....kbnk.... ....kbnk....",
    "fence": "..kkkk....kkkk.. ..kbnk....kbnk.. kkkbnkkkkkkbnkkk bbbbnbbbbbbbnbbb kkkbnkkkkkkbnkkk ..kbnk....kbnk.. kkkbnkkkkkkbnkkk bbbbnbbbbbbbnbbb kkkbnkkkkkkbnkkk ..kbnk....kbnk..",
    "crate": "kkkkkkkkkkkk kbbbbbbbbbbk kbnnnnnnnnbk kbnbbbbbnnbk kbnbbbbnbnbk kbnbbbnbbnbk kbnbbnbbbnbk kbnbnbbbbnbk kbnnbbbbbnbk kbnnnnnnnnbk kbbbbbbbbbbk kkkkkkkkkkkk",
}


def _tiles() -> dict[int, tuple[str, Callable[[Dot], None]]]:
    tiles = {index: (f"earth_{mask:03}", lambda dot, mask=mask: _earth(dot, mask)) for index, mask in enumerate(EARTH_MASKS)}
    for index, (name, left, right) in enumerate((("alone", 1, 1), ("left", 1, 0), ("middle", 0, 0), ("right", 0, 1))):
        tiles[48 + index] = (f"plank_{name}", lambda dot, left=left, right=right: _plank(dot, left, right))
    tiles[52] = ("ladder", lambda dot: _ladder(dot, False))
    tiles[53] = ("ladder_top", lambda dot: _ladder(dot, True))
    for index, kind in enumerate(("plain", "light", "crack", "window")):
        tiles[56 + index] = (f"wall_{kind}", lambda dot, kind=kind: _wall(dot, kind))
    for index, (name, rows) in enumerate(DECOR.items()):
        tiles[64 + index] = (name, lambda dot, rows=rows: _rows(dot, rows, _COLOURS))
    return tiles


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGBA", (COLS * TILE, ROWS * TILE), (0, 0, 0, 0))
    tiles = _tiles()
    for index, (_, draw) in tiles.items():
        x0, y0 = index % COLS * TILE, index // COLS * TILE

        def dot(x: int, y: int, colour, x0=x0, y0=y0) -> None:
            assert 0 <= x < TILE and 0 <= y < TILE, f"tile {index} draws outside itself"
            sheet.putpixel((x0 + x, y0 + y), colour)

        draw(dot)
    png = out_dir / f"{TARGET_NAME}.png"
    sheet.save(png)
    manifest = out_dir / f"{TARGET_NAME}.yaml"
    manifest.write_text(yaml.safe_dump({
        "target": TARGET_NAME, "image": png.name, "tile_width": TILE, "tile_height": TILE, "columns": COLS, "rows": ROWS,
        "tiles": [{"index": index, "key": name} for index, (name, _) in sorted(tiles.items())],
    }, sort_keys=False), encoding="utf-8")
    return [png, manifest]
