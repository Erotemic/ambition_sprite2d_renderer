"""The things that a new game has before it draws its own: a coin, a heart, a chest, a switch, a door and a platform that moves.

They have the ink and the colours of the ground of the theme ``starter`` (``terrain/starter_skin.py``). Each is one still picture, cut to what is
drawn: the game stretches it over the body of the thing.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Tuple

from PIL import Image

from ...authoring.toon_pen import Toon, blend, box, oval, path, poly
from ...image_io import settle_edge_colours
from ...terrain import doors
from ...terrain.starter_skin import BRASS, COOL, INK, STONE, WARM, WOOD, WOOD_DARK

TARGET_NAME = "starter_entities"
INSTALL_SUBDIR = "starter"
#: Pixels in one unit of a drawing.
PX = 4
GOLD_DARK = (222, 150, 52)
RED, GREEN, GREY, IRON = (240, 92, 88), (112, 206, 104), (150, 154, 172), (92, 96, 116)
INK_WIDTH = 2.4


def _heart(x: float, y: float, s: float) -> str:
    return (f"M {x},{y + s} C {x - s * .5},{y + s * .62} {x - s * 1.12},{y + s * .2} {x - s * 1.08},{y - s * .34} C {x - s * 1.04},{y - s * .92} {x - s * .28},{y - s * 1.04} {x},{y - s * .42} "
            f"C {x + s * .28},{y - s * 1.04} {x + s * 1.04},{y - s * .92} {x + s * 1.08},{y - s * .34} C {x + s * 1.12},{y + s * .2} {x + s * .5},{y + s * .62} {x},{y + s} Z")


def coin(pen: Toon) -> None:
    pen.shape(oval(16, 16, 13), BRASS, INK_WIDTH, 3.0, 1.8, dark=GOLD_DARK)
    pen.line(oval(16, 16, 8.6), 1.5, GOLD_DARK)
    pen.fill(box(14.2, 11, 17.8, 21, 1.6), GOLD_DARK)


def heart(pen: Toon) -> None:
    pen.shape(_heart(16, 16.4, 12), RED, INK_WIDTH, 3.0, 0)
    pen.fill(oval(10.4, 11, 2.8, 2.2), (255, 220, 210))


def _chest_body(pen: Toon) -> None:
    pen.shape(box(3, 22, 53, 42, 2), WOOD, INK_WIDTH, 3.4, 0, lambda: pen.line("M 0,32 H 60", 1.5, WOOD_DARK))
    for x in (9, 41):
        pen.shape(box(x, 21, x + 6, 43, 1), IRON, 1.7, 1.4, 1)


def chest_closed(pen: Toon) -> None:
    _chest_body(pen)
    pen.shape("M 3,22 L 3,14 C 3,6 9,3 16,3 L 40,3 C 47,3 53,6 53,14 L 53,22 Z", WOOD, INK_WIDTH, 0, 2.2, lambda: pen.line("M 0,13 H 60", 1.5, WOOD_DARK))
    for x in (9, 41):
        pen.shape(f"M {x},22 L {x},{5 if x > 20 else 5} L {x + 6},{4} L {x + 6},22 Z", IRON, 1.7, 1.4, 1)
    pen.shape(box(1.6, 19.4, 54.4, 24.2, 1.4), IRON, 1.9, 1.2, 1)
    pen.shape(box(22.6, 17, 33.4, 29.6, 2.2), BRASS, 2.0, 1.8, 1.2, dark=GOLD_DARK)
    pen.fill(oval(28, 21.8, 1.8) + " " + poly([(27.2, 22), (28.8, 22), (29.4, 26.6), (26.6, 26.6)]), INK, turn=' fill-rule="nonzero"')


def chest_open(pen: Toon) -> None:
    """The lid is up and the chest is empty: what was in it is a thing of the game."""
    pen.shape("M 5,20 L 3,8 C 3,2 8,1 14,1 L 42,1 C 48,1 53,2 53,8 L 51,20 Z", WOOD_DARK, INK_WIDTH, 0, 1.8)
    pen.fill("M 9,20 L 7.6,9.6 C 7.6,6 11,5 15,5 L 41,5 C 45,5 48.4,6 48.4,9.6 L 47,20 Z", blend(WOOD_DARK, INK, .45))
    pen.shape(poly([(3, 23), (6.4, 17), (49.6, 17), (53, 23)]), blend(WOOD_DARK, INK, .72), INK_WIDTH, 0, 0)
    _chest_body(pen)
    pen.shape(box(1.6, 20.6, 54.4, 25.2, 1.4), IRON, 1.9, 1.2, 1)


def _switch(pen: Toon, on: bool) -> None:
    """A lever on a foot of stone. It leans to the lamp that it lights: green is on."""
    end = 34.0 if on else 10.0
    pen.line(f"M 22,29 L {end},9", 6.4); pen.line(f"M 22,29 L {end},9", 2.6, GREY)
    pen.shape(oval(end, 8, 5.4), GREEN if on else RED, INK_WIDTH, 2, 1.4)
    pen.shape("M 6,38 L 8.6,31 C 9.4,28.6 11.4,27.6 14,27.6 L 30,27.6 C 32.6,27.6 34.6,28.6 35.4,31 L 38,38 Z", STONE, INK_WIDTH, 2.6, 1.6)
    pen.shape(box(16.6, 30.6, 27.4, 35, 2), GREEN if on else blend(GREY, INK, .4), 1.5, 0, 0)


def platform(pen: Toon) -> None:
    pen.shape(box(2, 5.6, 94, 15, 2), WOOD_DARK, INK_WIDTH, 2.4, 0)
    pen.shape(box(2, 2, 94, 9.4, 2), WOOD, INK_WIDTH, 0, 1.6, lambda: [pen.line(f"M {x},0 V 12", 1.4, INK) for x in (25, 48, 71)])
    for x in (2, 82):
        pen.shape(box(x, 1.6, x + 12, 15.6, 1.6), IRON, 2.0, 1.6, 1.2)
        pen.fill(oval(x + 6, 8.4, 1.6), INK)


Draw = Callable[[Toon], None]
#: name: (the drawing, its size in units)
THINGS: Dict[str, Tuple[Draw, Tuple[int, int]]] = {
    "coin": (coin, (32, 32)), "heart": (heart, (32, 32)), "chest_closed": (chest_closed, (56, 45)), "chest_open": (chest_open, (56, 45)),
    "switch_on": (lambda pen: _switch(pen, True), (44, 40)), "switch_off": (lambda pen: _switch(pen, False), (44, 40)), "platform": (platform, (96, 18)),
}
SHEET_FILES = tuple(f"{name}.png" for name in (*THINGS, "door"))


def picture(name: str) -> Image.Image:
    if name == "door":
        return settle_edge_colours(doors.door("starter"))
    draw, (w, h) = THINGS[name]
    pen = Toon(INK, COOL, WARM)
    draw(pen)
    image = pen.image(0, 0, w, h, (w * PX, h * PX))
    return settle_edge_colours(image.crop(image.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()))


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for name in (*THINGS, "door"):
        out.append(out_dir / f"{name}.png")
        picture(name).save(out[-1])
    return out


__all__ = ["INSTALL_SUBDIR", "SHEET_FILES", "TARGET_NAME", "picture", "render"]
