"""The ingredients of the Kitchen Arena: food that is tossed up and cut in the air.

The Kitchen Arena (Noodle dimension, `game/ambition_content/rhai/kitchen_arena.rhai`)
throws these from the wings, and the cook cuts them. Each is a small body with
the drawing that the pantry of the dimension already has
(`targets/props/noodle_*.py`): ``idle`` tumbles, and ``death`` parts it along
the blade. The two halves keep their skin, so one cut reads at game size.

The nest of udon is a decoy: long noodles are long life, and to cut them is a
fault. It comes apart in strands. The ball of dough is not cut: it is struck,
squashes, and goes up again.
"""

from __future__ import annotations

import math
import random
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple

from PIL import Image, ImageDraw

from . import _art_cast_kit as K
from ..props._district_props import Piece, draw as draw_piece
from ..props._town_kit import box

FRAME = 112
#: The longest side of the drawing in its frame. The rest is room for the halves.
SPAN = 60
#: The modules that draw the food of the dimension.
PANTRY = ("noodle_ingredients", "noodle_produce", "noodle_staples")
SS = 2


class Food(NamedTuple):
    name: str
    art: str
    #: The flesh that a cut shows, and the drops that fly from it.
    flesh: Tuple[int, int, int]
    drop: Tuple[int, int, int]
    #: The angle of the cut, in degrees from the level.
    cut: float = -28.0
    way: str = "halves"
    span: int = SPAN


FOODS: Dict[str, Food] = {
    "arena_carrot": Food("Carrot", "noodle_ingredient_carrot", (255, 178, 84), (238, 122, 42)),
    "arena_daikon": Food("Daikon", "noodle_ingredient_daikon", (250, 252, 244), (214, 230, 206), 48.0),
    "arena_eggplant": Food("Eggplant", "noodle_ingredient_eggplant", (240, 236, 200), (122, 72, 150), 40.0),
    "arena_leek": Food("Leek", "noodle_ingredient_leek", (236, 246, 206), (120, 170, 78), 12.0),
    "arena_onion": Food("Red Onion", "noodle_ingredient_red_onion", (250, 226, 240), (178, 72, 128), 8.0),
    "arena_pepper": Food("Bell Pepper", "noodle_ingredient_bell_pepper", (252, 206, 160), (216, 66, 42), -14.0, span=50),
    "arena_cucumber": Food("Cucumber", "noodle_ingredient_cucumber", (220, 240, 184), (72, 140, 66), 50.0),
    "arena_cabbage": Food("Cabbage", "noodle_ingredient_napa_cabbage", (242, 248, 206), (150, 196, 98)),
    "arena_udon_nest": Food("Udon Nest", "noodle_ingredient_udon_noodle_nest", (250, 240, 208), (226, 206, 160), way="strands", span=54),
    "arena_dough": Food("Ball of Dough", "noodle_ingredient_dough_risen", (250, 236, 206), (250, 244, 228), way="dough", span=52),
}

ROWS: List[Tuple[str, int, int]] = [("idle", 12, 60), ("hit", 4, 50), ("death", 8, 55)]


@lru_cache(maxsize=None)
def _pantry() -> Dict[str, object]:
    shelf: Dict[str, object] = {}
    for module in PANTRY:
        art = getattr(import_module(f"ambition_sprite2d_renderer.targets.props.{module}"), "ART", None)
        shelf.update(art or {})
    return shelf


@lru_cache(maxsize=None)
def _whole(target: str) -> Image.Image:
    """The drawing in the centre of a frame at the working density."""
    food = FOODS[target]
    im = _pantry()[food.art].assemble()
    im = im.crop(im.getbbox())
    scale = food.span * SS / max(im.size)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (FRAME * SS, FRAME * SS))
    out.alpha_composite(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
    return out


def _side(normal, sign: float) -> Image.Image:
    """The half of the frame on one side of a line through its centre."""
    n = FRAME * SS
    c = n / 2
    nx, ny = normal[0] * sign, normal[1] * sign
    tx, ty = -ny, nx
    far = n * 2
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).polygon([
        (c + tx * far, c + ty * far), (c - tx * far, c - ty * far),
        (c - tx * far + nx * far, c - ty * far + ny * far), (c + tx * far + nx * far, c + ty * far + ny * far),
    ], fill=255)
    return mask


def _halves(target: str, angle: float) -> List[Tuple[Image.Image, Tuple[float, float]]]:
    food = FOODS[target]
    whole = _whole(target).rotate(angle, Image.Resampling.BICUBIC)
    a = math.radians(food.cut)
    normal = (-math.sin(a), math.cos(a))
    c = whole.width / 2
    along = (math.cos(a), math.sin(a))
    # How wide the food is on the cut: the length of the flesh.
    alpha = whole.getchannel("A")
    reach = [r for r in range(-whole.width // 2 + 1, whole.width // 2)
             if alpha.getpixel((min(whole.width - 1, int(c + along[0] * r)), min(whole.width - 1, int(c + along[1] * r)))) > 128]
    out = []
    for sign in (-1.0, 1.0):
        half = Image.new("RGBA", whole.size)
        half.paste(whole, (0, 0), _side(normal, sign))
        if reach:
            lo, hi = min(reach), max(reach)
            draw = ImageDraw.Draw(half)
            points = []
            for k in range(33):
                u = math.tau * k / 32
                r = (lo + hi) / 2 + math.cos(u) * (hi - lo) / 2
                d = math.sin(u) * min(5.0 * SS, (hi - lo) * 0.16)
                points.append((c + along[0] * r + normal[0] * d, c + along[1] * r + normal[1] * d))
            draw.polygon(points, fill=food.flesh + (255,))
            draw.line(points, fill=tuple(int(v * 0.62) for v in food.drop) + (255,), width=SS)
        out.append((half, (normal[0] * sign, normal[1] * sign)))
    return out


def _paste(frame: Image.Image, im: Image.Image, dx: float, dy: float) -> None:
    layer = Image.new("RGBA", frame.size)
    layer.paste(im, (round(dx * SS), round(dy * SS)))
    frame.alpha_composite(layer)


def _drops(frame: Image.Image, target: str, t: float) -> None:
    food = FOODS[target]
    rng = random.Random(target)
    draw = ImageDraw.Draw(frame)
    c = FRAME / 2
    for _ in range(14):
        a = rng.uniform(0, math.tau)
        speed = rng.uniform(16, 44)
        x = c + math.cos(a) * speed * t
        y = c + math.sin(a) * speed * t * 0.8 + 20 * t * t
        r = rng.uniform(1.0, 2.4) * (1.0 - 0.75 * t)
        draw.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=food.drop + (255,))


def _strands(frame: Image.Image, target: str, t: float) -> None:
    """The nest lets go: every strand is shorter than it was, and it shows."""
    food = FOODS[target]
    rng = random.Random(target)
    draw = ImageDraw.Draw(frame)
    c = FRAME / 2
    for _ in range(34):
        a, d = rng.uniform(0, math.tau), rng.uniform(2, 26)
        x = c + math.cos(a) * (d + 24 * t)
        y = c + math.sin(a) * (d * 0.6 + 14 * t) + 26 * t * t
        lean, length, bend = rng.uniform(0, math.pi) + t * rng.uniform(-3, 3), rng.uniform(12, 22), rng.uniform(-6, 6)
        points = []
        for k in range(9):
            u = k / 8 - 0.5
            px, py = u * length, bend * math.cos(u * math.pi)
            points.append(((x + px * math.cos(lean) - py * math.sin(lean)) * SS, (y + px * math.sin(lean) + py * math.cos(lean)) * SS))
        draw.line(points, fill=tuple(int(v * 0.66) for v in food.drop) + (255,), width=4 * SS, joint="curve")
        draw.line(points, fill=food.flesh + (255,), width=int(2.4 * SS), joint="curve")


def frame_of(target: str, anim: str, index: int, count: int) -> Image.Image:
    food = FOODS[target]
    frame = Image.new("RGBA", (FRAME * SS, FRAME * SS))
    t = index / max(1, count - 1)
    whole = _whole(target)
    if food.way == "dough":
        # Soft: it wobbles in the air, and a blow flattens it.
        if anim == "idle":
            u = math.tau * index / count
            sx, sy, turn = 1 + 0.05 * math.sin(u), 1 - 0.05 * math.sin(u), 8 * math.sin(u)
        elif anim == "hit":
            s = (1 - t) * math.cos(t * math.pi)
            sx, sy, turn = 1 + 0.34 * s, 1 - 0.36 * s, 0.0
        else:
            sx, sy, turn = 1 + 0.45 * t, max(0.25, 1 - 0.8 * t), 0.0
        size = (round(whole.width * sx), round(whole.height * sy))
        im = whole.rotate(turn, Image.Resampling.BICUBIC).resize(size, Image.Resampling.LANCZOS)
        drop = 18 * t if anim == "death" else 0
        _paste(frame, im, (FRAME - size[0] / SS) / 2, (FRAME - size[1] / SS) / 2 + drop)
        if anim == "hit":
            _drops(frame, target, 0.3 + 0.7 * t)
    elif anim == "idle":
        frame.alpha_composite(whole.rotate(-360.0 * index / count, Image.Resampling.BICUBIC))
    elif anim == "hit":
        frame.alpha_composite(whole.rotate(-360.0 * index / count, Image.Resampling.BICUBIC))
    elif food.way == "strands":
        _strands(frame, target, t)
    else:
        part = 1 - (1 - t) ** 2
        for k, (half, away) in enumerate(_halves(target, 0.0)):
            spin = (-1 if k else 1) * 46 * part
            _paste(frame, half.rotate(spin, Image.Resampling.BICUBIC), away[0] * (3 + 17 * part), away[1] * (3 + 13 * part) + 9 * t * t)
        _drops(frame, target, 0.15 + 0.85 * t)
    if anim == "death" and t > 0.6:
        fade = 1.0 - (t - 0.6) / 0.4
        frame.putalpha(frame.getchannel("A").point(lambda a: round(a * fade)))
    return frame.resize((FRAME, FRAME), Image.Resampling.LANCZOS)


def _metadata(target: str) -> dict:
    food = FOODS[target]
    data = K.enemy_metadata(
        target, food.name, "Blob", "Small", "Light", "Float", ["noodle", "food"],
        f"{food.name}: an ingredient of the Kitchen Arena in the Noodle dimension. It is tossed into the air"
        + {"halves": " to be cut.", "strands": ", and it must not be cut.", "dough": ", and it must not land."}[food.way],
    )
    data["tags"] = ["noodle", "food"]
    data["animation_bindings"].pop("locomotion.walk")
    return data


def _target(target: str) -> dict:
    metadata = _metadata(target)

    def render(out_dir: str | Path, **opts) -> List[Path]:
        return K.render_target(target, ROWS, lambda anim, i, n: frame_of(target, anim, i, n), (FRAME, FRAME), metadata, out_dir, **opts)

    return {"render": render, "actor_metadata": metadata}


def _bellows_art(squeeze: float):
    """The bellows of the great stove, its nose to the east. ``squeeze`` is 1
    when the boards meet."""
    def paint(c, _kit):
        walnut, wood, gold, hide, dark = (75, 50, 49), (145, 91, 59), (233, 181, 104), (150, 62, 52), (104, 36, 38)
        lift = 24 * (1 - squeeze)
        y = 48.0
        c.put(c.mask(lambda p: p.poly([(4, y), (12, y - 6 - lift), (54, y - 5 - lift * 0.35), (62, y)])), dark)
        for k in range(4):
            u = (k + 1) / 5
            c.put(c.mask(lambda p: p.line([(6 + 4 * u, y - lift * u), (60 - 4 * u, y - lift * 0.35 * u)], 2.2)), hide)
        c.put(c.mask(lambda p: p.poly([(0, y - 9 - lift), (12, y - 11 - lift), (58, y - 7 - lift * 0.3), (58, y - 2 - lift * 0.3), (12, y - 5 - lift), (0, y - 4 - lift)])), wood)
        c.put(c.mask(lambda p: p.line([(2, y - 9 - lift), (12, y - 10.4 - lift), (57, y - 6.4 - lift * 0.3)], 1.6)), gold)
        c.put(c.mask(lambda p: p.poly([(2, y), (58, y), (58, y + 6), (2, y + 6)])), wood)
        c.put(c.mask(lambda p: p.poly([(56, y - 6), (84, y - 1), (84, y + 4), (56, y + 6)])), walnut)
        c.put(c.mask(box(80, y - 3, 85, y + 6)), gold)
        for x in (12, 46):
            c.put(c.mask(box(x, y + 6, x + 6, 64)), walnut)
    return paint


def _bellows_frame(anim: str, index: int, count: int) -> Image.Image:
    t = index / max(1, count - 1)
    squeeze = {"idle": 0.05 + 0.05 * math.sin(math.tau * index / count), "hit": math.sin(math.pi * min(1.0, 0.25 + t * 0.75))}.get(anim, t)
    return draw_piece("arena_bellows", Piece((-6, 0, 90, 64), _bellows_art(squeeze), px=2.0), {"accent": (233, 181, 104)})


def _bellows() -> dict:
    metadata = K.enemy_metadata("arena_bellows", "Bellows", "Blob", "Small", "Heavy", "Static", ["noodle", "furniture"],
                                "The bellows of the great stove of the Kitchen Arena. Strike them and the fire grows.")
    metadata["tags"] = ["noodle", "furniture"]
    metadata["animation_bindings"].pop("locomotion.walk")
    rows = [("idle", 6, 160), ("hit", 6, 50), ("death", 2, 100)]

    def render(out_dir: str | Path, **opts) -> List[Path]:
        return K.render_target("arena_bellows", rows, _bellows_frame, (192, 128), metadata, out_dir, **opts)

    return {"render": render, "actor_metadata": metadata}


TARGETS = {target: _target(target) for target in FOODS}
TARGETS["arena_bellows"] = _bellows()
