"""A London motor cab of the 1910s: the Unic landaulette, cab number 1729.

Hardy went to Putney in such a cab to visit Ramanujan. The make of that cab is
not on record; the Unic was the commonest cab in London then. The passengers
sit behind the glass, under a leather hood that folds. The driver sits in the
open, below a canopy, so a rider at the wheel is in full view.

The left rows (``~mirrored``) are the same cab with the number painted again,
because a number that is only flipped reads backwards.
"""
from functools import lru_cache
import math
from pathlib import Path

from PIL import Image, ImageDraw

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import rotate_point
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "london_taxicab"
USES_DROP_SHADOW = False
USES_PROPS = False
FRAME_SIZE = (300, 212)
GROUND = 204
BASE_ROWS = [(name, 8, 54) for name in ("idle", "run", "fly", "jump", "fall")]
MIRROR_OF = {name + "~mirrored": name for name, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(name + "~mirrored", n, ms) for name, n, ms in BASE_ROWS]
#: The solid of the cab: the wheels, the chassis and the panels up to the
#: bonnet. The cabin and the canopy stand above it.
BODY_BOX = {"x": 18, "y": 98, "w": 262, "h": 106}
WHEELS = ((70, 170), (232, 170))
RIM = 33

ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "London Taxicab"},
    "body": {"body_plan": "Amorphous", "body_kind": "Entity", "mass_class": "Heavy",
             "traits": ["vehicle"], "locomotion_hint": "Float"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["mount"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}

INK = "#1c1016"
MAROON, MAROON_LIGHT, MAROON_DARK = "#8e1c2b", "#b93a43", "#5e101f"
LEATHER, LEATHER_LIGHT, LEATHER_DARK = "#343843", "#565c6b", "#20232c"
BRASS, BRASS_LIGHT, BRASS_DARK = "#d9a441", "#ffe39a", "#8d6424"
WOOD, GLASS, GLASS_LIGHT = "#a5672f", "#40606b", "#a9cfd2"
SEAT, SEAT_LIGHT = "#28405f", "#456791"
TYRE, SPOKE, IRON = "#23232b", "#a52a36", "#2a2a33"

#: The painter's scale: each part is painted large and reduced once.
Z = 4


class Pen:
    """Shapes in frame pixels on a part painted ``Z`` times larger."""

    def __init__(self, size):
        self.size = size
        self.image = Image.new("RGBA", (size[0] * Z, size[1] * Z))
        self.d = ImageDraw.Draw(self.image)

    @staticmethod
    def _at(points):
        return [(x * Z, y * Z) for x, y in points]

    def poly(self, points, fill, edge=INK, width=2.4):
        self.d.polygon(self._at(points), fill)
        if edge:
            self.line([*points, points[0]], edge, width)

    def line(self, points, fill, width=2.4):
        pts, r = self._at(points), width * Z / 2
        self.d.line(pts, fill, max(1, round(width * Z)), joint="curve")
        for x, y in pts:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill)

    def dot(self, x, y, r, fill, edge=None, width=2.0):
        if edge:
            self.d.ellipse([v * Z for v in (x - r - width, y - r - width, x + r + width, y + r + width)], edge)
        self.d.ellipse([v * Z for v in (x - r, y - r, x + r, y + r)], fill)

    def box(self, x0, y0, x1, y1, fill, edge=INK, width=2.0, radius=2.0):
        if edge:
            self.d.rounded_rectangle([v * Z for v in (x0 - width, y0 - width, x1 + width, y1 + width)], (radius + width) * Z, edge)
        self.d.rounded_rectangle([v * Z for v in (x0, y0, x1, y1)], radius * Z, fill)

    def arc(self, x, y, r, a0, a1, fill, width):
        steps = max(4, int(abs(a1 - a0) / 6))
        self.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps)),
                    y + r * math.sin(math.radians(a0 + (a1 - a0) * k / steps))) for k in range(steps + 1)], fill, width)

    def done(self):
        return self.image.resize(self.size, Image.LANCZOS)


def _scroll(p, x, y, side):
    """The curl at an end of the roof rack."""
    p.arc(x, y, 4.5, 90, 90 + side * 250, IRON, 2.0)


@lru_cache(maxsize=None)
def _far():
    """What is behind the driver: the canopy's inside and the far lamp."""
    p = Pen(FRAME_SIZE)
    p.line([(208, 100), (211, 70), (218, 50), (226, 44)], IRON, 2.4)
    p.box(222, 92, 230, 106, BRASS_DARK, radius=1.5)
    return p.done()


@lru_cache(maxsize=None)
def _coach():
    p = Pen(FRAME_SIZE)
    # The chassis and its springs.
    p.box(44, 156, 268, 163, IRON, radius=2)
    for x, _y in WHEELS:
        p.arc(x, 128, 38, 48, 132, INK, 3.4)
    # The leather hood, folded over its bows.
    p.poly([(30, 104), (25, 50), (31, 40), (74, 34), (74, 104)], LEATHER)
    p.poly([(31, 60), (30, 50), (35, 44), (71, 39), (71, 46)], LEATHER_LIGHT, None)
    for top, foot in ((45, 40), (58, 55)):
        p.line([(top, 43), (foot, 101)], LEATHER_DARK, 2.0)
    # The landau iron.
    p.line([(35, 92), (47, 82), (53, 66), (66, 50)], INK, 4.4)
    p.line([(35, 92), (47, 82), (53, 66), (66, 50)], BRASS, 2.0)
    p.dot(53, 66, 2.6, BRASS_LIGHT, INK, 1.2)
    # The cabin: its panels curve in under the passengers.
    p.poly([(29, 104), (142, 104), (142, 157), (60, 157), (42, 148), (32, 128)], MAROON)
    p.poly([(33, 107), (139, 107), (139, 113), (34, 113)], MAROON_LIGHT, None)
    p.poly([(62, 154), (45, 146), (38, 134), (139, 144), (139, 154)], MAROON_DARK, None)
    p.line([(30, 104), (142, 104)], BRASS, 1.8)
    # The cabin above its waist, and the door's window.
    p.poly([(74, 34), (142, 34), (142, 104), (74, 104)], MAROON_DARK)
    p.box(84, 48, 129, 92, WOOD, radius=3)
    p.box(89, 53, 124, 87, GLASS, INK, 1.4, 1.5)
    p.poly([(93, 84), (106, 55), (114, 55), (101, 84)], GLASS_LIGHT, None)
    # The door.
    p.line([(79, 106), (79, 154)], INK, 1.8)
    p.line([(134, 38), (134, 154)], INK, 1.8)
    p.line([(124, 99), (131, 99)], BRASS_LIGHT, 3.0)
    # The driver's place: a floor, a low side, a buttoned seat.
    p.poly([(142, 134), (206, 134), (206, 157), (142, 157)], MAROON)
    p.poly([(145, 137), (203, 137), (203, 142), (145, 142)], MAROON_LIGHT, None)
    p.box(143, 88, 151, 122, SEAT, radius=4)
    p.box(143, 118, 180, 132, SEAT, radius=5)
    p.line([(148, 122), (175, 122)], SEAT_LIGHT, 2.4)
    # The dash and the bonnet.
    p.poly([(202, 157), (198, 104), (207, 100), (216, 106), (216, 157)], MAROON_DARK)
    p.poly([(212, 106), (262, 112), (262, 157), (212, 157)], MAROON)
    p.poly([(215, 109), (259, 114), (259, 120), (215, 116)], MAROON_LIGHT, None)
    for x in range(224, 252, 7):
        p.line([(x, 127), (x, 143)], MAROON_DARK, 2.4)
    p.line([(213, 122), (260, 125)], BRASS, 1.6)
    # The brass radiator.
    p.poly([(261, 157), (261, 110), (266, 105), (272, 110), (273, 157)], BRASS)
    p.line([(265, 112), (265, 153)], BRASS_LIGHT, 2.2)
    p.box(264, 100, 269, 104, BRASS_LIGHT, INK, 1.4, 1)
    # The wings and the running board.
    for x, y in WHEELS:
        p.arc(x, y, RIM + 8, 194, 350 if x < 150 else 330, INK, 8.0)
        p.arc(x, y, RIM + 8, 200, 318, LEATHER_LIGHT, 2.0)
    p.line([(109, 163), (124, 180), (178, 180), (193, 163)], INK, 7.0)
    p.line([(126, 179), (176, 179)], "#b9b4a8", 2.4)
    # The spare wheel leans on the running board.
    p.dot(128, 151, 23, TYRE, INK, 1.6)
    p.arc(128, 151, 19, 190, 300, "#565865", 2.0)
    p.dot(128, 151, 14.5, MAROON, INK, 1.6)
    p.dot(128, 151, 14.5, MAROON_DARK)
    p.line([(128, 128), (128, 137)], BRASS, 3.0)
    # The roof, the canopy over the driver, and the rack with its scrolls.
    p.poly([(68, 33), (72, 28), (146, 25), (226, 34), (228, 39), (146, 35)], LEATHER)
    p.line([(76, 30), (146, 28), (222, 36)], LEATHER_LIGHT, 1.8)
    p.line([(76, 16), (196, 19)], IRON, 2.2)
    for x in (80, 104, 128, 152, 176, 194):
        p.line([(x, 17), (x, 28)], IRON, 1.8)
    _scroll(p, 73, 20, 1)
    _scroll(p, 200, 23, -1)
    # The side lamp and the headlamp.
    p.line([(203, 112), (203, 104)], BRASS_DARK, 3.0)
    p.box(197, 86, 209, 103, BRASS, radius=2)
    p.box(200, 90, 206, 99, "#fff3bd", None, radius=1)
    p.poly([(198, 84), (208, 84), (205, 79), (201, 79)], BRASS_LIGHT, INK, 1.4)
    p.line([(270, 142), (276, 134)], BRASS_DARK, 3.4)
    p.poly([(268, 119), (277, 116), (282, 115), (282, 137), (277, 136), (268, 132)], BRASS)
    p.line([(271, 122), (279, 119)], BRASS_LIGHT, 2.2)
    p.poly([(281, 115), (285, 119), (285, 133), (281, 137)], "#fff3bd", INK, 1.6)
    # The wheel, on its raked column.
    p.line([(204, 126), (189, 102)], IRON, 3.4)
    p.line([(181, 108), (197, 95)], INK, 5.0)
    p.line([(181, 108), (197, 95)], WOOD, 2.4)
    # The bulb horn beside the driver.
    p.line([(196, 118), (208, 116)], BRASS, 3.2)
    p.poly([(207, 113), (217, 109), (217, 122), (207, 119)], BRASS_LIGHT, INK, 1.4)
    p.dot(193, 119, 4.5, IRON, INK, 1.2)
    return p.done()


@lru_cache(maxsize=None)
def _wheel():
    """Wooden artillery spokes on a rubber tyre."""
    size, c = 2 * RIM + 6, RIM + 3
    p = Pen((size, size))
    p.dot(c, c, RIM, TYRE, INK, 1.6)
    p.dot(c, c, RIM - 7, SPOKE, INK, 1.2)
    p.dot(c, c, RIM - 11, "#2d1a22")
    for k in range(10):
        a = math.radians(36 * k)
        p.line([(c, c), (c + (RIM - 10) * math.cos(a), c + (RIM - 10) * math.sin(a))], SPOKE, 4.2)
    p.dot(c, c, 7, MAROON_LIGHT, INK, 1.4)
    p.dot(c, c, 3.4, BRASS_LIGHT)
    return p.done()


@lru_cache(maxsize=None)
def _meter():
    """The taximeter's box. Its flag is a part of its own."""
    p = Pen((26, 24))
    p.box(4, 4, 21, 19, "#e8dfc6", radius=2)
    p.box(7, 8, 18, 13, INK, None, radius=1)
    p.line([(8, 10.5), (17, 10.5)], "#ffd76a", 1.8)
    return p.done()


@lru_cache(maxsize=None)
def _flag():
    p = Pen((24, 24))
    p.line([(12, 12), (12, 3)], IRON, 2.2)
    p.box(5, 2, 18, 8, "#d9363c", INK, 1.4, 1)
    return p.done()


#: The digits of the cab's number as strokes in a box 6 wide and 10 high.
STROKES = {
    "1": [[(1, 2), (3.4, 0), (3.4, 10)]],
    "7": [[(0, 0), (6, 0), (2.2, 10)]],
    "2": [[(0, 2.2), (1.4, 0.2), (4.6, 0.2), (6, 2.4), (5.4, 4.8), (0, 10), (6, 10)]],
    "9": [[(6, 4), (4.6, 5.8), (1.4, 5.8), (0, 4), (0, 2), (1.4, 0), (4.6, 0), (6, 2), (6, 6.6), (4.4, 10), (1.2, 10)]],
}


@lru_cache(maxsize=None)
def _plate():
    p = Pen((48, 24))
    p.box(3, 3, 44, 20, "#17171d", "#f3efe2", 1.4, 2)
    for k, digit in enumerate("1729"):
        for stroke in STROKES[digit]:
            p.line([(7.5 + 9.0 * k + x, 6.6 + y) for x, y in stroke], "#fffbef", 2.3)
    return p.done()


#: Where the plate is on the cab: the door, below its waist.
PLATE_AT = (105, 122)


@lru_cache(maxsize=None)
def _turned_over(art):
    return art().transpose(Image.FLIP_LEFT_RIGHT)


def _frame(row, i, count):
    left, row = row in MIRROR_OF, MIRROR_OF.get(row, row)
    canvas = Image.new("RGBA", FRAME_SIZE)
    # The engine shakes her when she stands; the road rocks her when she runs.
    if row == "idle":
        y, tilt = (i % 2), 0.0
    elif row == "run":
        y, tilt = (0, 1, 2, 1, 0, 1, 2, 1)[i], 0.7 * math.sin(math.tau * i / count)
    else:
        y, tilt = 0, {"jump": -3.0, "fall": 3.0}.get(row, 0.0)
    middle = (FRAME_SIZE[0] // 2, 150)

    def ride(point):
        dx, dy = rotate_point((point[0] - middle[0], point[1] - middle[1]), tilt) if tilt else (point[0] - middle[0], point[1] - middle[1])
        return (middle[0] + dx, middle[1] + dy + y)

    def put(art, pivot, at, degrees, name, lettered=False):
        """One part of her. From her left it is the part turned over, except
        that lettering is painted as it reads."""
        sprite = art()
        if left:
            if not lettered:
                sprite = _turned_over(art)
            pivot = (sprite.width - pivot[0], pivot[1])
            at, degrees = (FRAME_SIZE[0] - at[0], at[1]), -degrees
        rigdoc.blit_rotated(canvas, sprite, pivot, at, degrees, part_name=name)

    put(_far, middle, ride(middle), tilt, "far_side")
    put(_coach, middle, ride(middle), tilt, "coach")
    put(_meter, (13, 12), ride((214, 66)), tilt, "taximeter")
    # The flag is up while the cab is for hire, and down while it has a fare.
    put(_flag, (12, 12), ride((222, 60)), tilt + (0.0 if row == "idle" else 100.0), "flag")
    c = RIM + 3
    turn = 0.0 if row == "idle" else 36.0 / count * i * 3
    for k, wheel in enumerate(WHEELS):
        put(_wheel, (c, c), wheel, turn, f"wheel_{k}")
    put(_plate, (24, 12), ride(PLATE_AT), tilt, "plate", lettered=True)
    return canvas


def render(out_dir, **opts):
    out_dir, transform = Path(out_dir), {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, parts=True, mirror_of=MIRROR_OF, pose_bodies="authored",
        body_metrics_fn=lambda w, h: {
            "body_pixel_bbox": dict(BODY_BOX),
            "feet_pixel": {"x": FRAME_SIZE[0] / 2, "y": float(GROUND)},
            "feet_anchor_norm": {"x": 0., "y": 0.5 - GROUND / h}},
        frame_transform_out=transform,
        actor_metadata=ACTOR_METADATA, animation_key_map={name: name for name, _, _ in BASE_ROWS})
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, _frame, outputs, transform, out_dir)
    return [Path(path) for path in outputs.values() if isinstance(path, (str, Path))] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
