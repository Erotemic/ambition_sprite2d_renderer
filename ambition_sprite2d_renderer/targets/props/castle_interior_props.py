"""The walls inside Castle Godwin: bays that a room lays side by side behind
its play (the gatehouse, the barracks, the great hall and the lab tower).

A bay is `BAY_W` wide and reaches from the vault to under the floor, and it
joins the next with no gap: each has half a pilaster at each end. The floor of
its room is `BELOW` over its foot.

- `castle_bay_plain`, `_b`, `_c`: blocks over an iron dado. Posters hang here,
  and only here.
- `castle_bay_window`: a tall barred window, open: the room's parallax shows
  through it.
- `castle_bay_pier`: a square pier with the regime's banner.
- `castle_bay_barracks`: plaster, a duty board, hooks with coats and helmets.
- `castle_hall_bay_*`: the bays of the great hall, which is higher.
- `castle_ledge_corbel`, `castle_ledge_bracket`: what holds a ledge at each end,
  of the wall's stone, or of the lab's iron.
- `castle_lab_bay`, `castle_lab_bay_window`: a storey of the lab tower: tile,
  pipes and a gauge. They repeat up the tower.

The walls are quiet (the palette of `castle_throne_backdrop`), with no black
outline. Nothing here has a lit level top: that is the sign of a thing to
stand on.
"""

from __future__ import annotations

import math

import numpy as np

from ...evil_faction_mark import mark_points
from ._district_props import Piece, scene_assets as _scene_assets, scene_frame as _scene_frame, targets
from ._town_kit import box, mix
from .castle_throne_backdrop import (CLOTH, CLOTH_SHADE, DISC, IRON, IRON_LIT, MARK, STONE, STONE_LIT, STONE_SHADE,
                                     _courses, _edge, _noise, _pointed)

BAY_W, BAY_H, HALL_H = 320, 720, 848
LAB_W, LAB_H = 512, 448
#: The room's floor over the bay's foot.
BELOW = 16
#: The top of the iron dado (hand height) over the floor.
DADO = 56
#: Half a pilaster, at each end of a bay.
PILASTER = 15
PX = 2.0

PLASTER, PLASTER_LOW = (84, 88, 92), (70, 74, 80)
TILE, TILE_JOINT = (92, 104, 114), (72, 83, 95)
PAPER, PAPER_LINE = (132, 130, 122), (88, 86, 84)
COAT, COAT_FOLD = (52, 57, 62), (40, 44, 51)
LEATHER, WOOD = (62, 50, 48), (70, 58, 54)
PIPE, PIPE_LIT, PIPE_SHADE = (78, 90, 100), (104, 117, 126), (52, 61, 74)
BRASS = (112, 96, 72)


def _inside(c, w: float, reach: float = 40.0) -> np.ndarray:
    """1 in the middle of the bay, 0 at its ends: what differs from bay to bay
    fades out where they join."""
    return np.clip(np.minimum(c.x, w - c.x) / reach, 0, 1).astype(np.float32)


def _shaded(c, h: float) -> None:
    """The dark under the vault, down to a third of the wall."""
    full = np.ones((c.H, c.W), np.float32)
    c.tone(full * np.clip(1.0 - c.y / (h * 0.34), 0, 1), -0.32)


def _blocks(c, w: float, stone, tag) -> None:
    c.put(stone, STONE)
    c.tone(stone * (_noise(c, "damp", 3, 4) - 0.5) * _inside(c, w), 0.12)
    _courses(c, stone * _inside(c, w, 6.0), 44, 80, tag, STONE_SHADE, 0.0)
    rows = np.floor(c.y / 44)
    along = (c.x / 80 + 0.5 * (rows % 2)) % 1.0 * 80
    joint = np.maximum((c.y % 44) < 1.8, along < 1.8).astype(np.float32)
    c.put(stone * joint, STONE_SHADE, 0.55)
    under = np.maximum(((c.y % 44) >= 1.8) & ((c.y % 44) < 3.4), (along >= 1.8) & (along < 3.2)).astype(np.float32)
    c.put(stone * under, STONE_LIT, 0.22)


def _dado(c, w: float, floor: float) -> None:
    """Iron plates to hand height, a round rail over them, a skirting."""
    top = floor - DADO
    plate = c.mask(box(-4, top, w + 4, floor + BELOW))
    c.put(plate, mix(IRON, STONE, 0.25))
    c.put(c.mask(lambda p: [p.rect(x - 1, top + 9, x + 1, floor - 10) for x in range(80, int(w), 80)]), STONE_SHADE, 0.8)
    rivets = c.mask(lambda p: [p.ellipse(x + side * 7, y, 2.1) for x in range(80, int(w), 80) for side in (-1, 1) for y in (top + 17, floor - 19)])
    c.put(rivets, IRON_LIT, 0.8)
    c.put(c.mask(box(-4, top - 4, w + 4, top + 5)), IRON)
    c.put(c.mask(box(-4, top + 5, w + 4, top + 8)), STONE_SHADE, 0.75)
    c.put(c.mask(box(-4, floor - 11, w + 4, floor + BELOW)), STONE_SHADE, 0.75)


def _frieze(c, w: float) -> None:
    """A band of small blind arches under the vault."""
    c.put(c.mask(box(-4, 96, w + 4, 140)), mix(STONE, STONE_SHADE, 0.35))
    c.put(c.mask(lambda p: [p.poly(_pointed(20 + 40 * k, 12, 118, 104, 136, 6)) for k in range(int(w) // 40)]), STONE_SHADE, 0.8)
    c.put(c.mask(lambda p: [p.rect(-4, 93, w + 4, 97), p.rect(-4, 139, w + 4, 143)]), STONE_SHADE, 0.7)


def _pilasters(c, w: float, floor: float) -> None:
    """Half a pilaster at each end: two bays make a whole one."""
    for sign, edge in ((1, 0.0), (-1, w)):
        def span(a, b, y0, y1):
            x0, x1 = sorted((edge + sign * a, edge + sign * b))
            return box(x0, y0, x1, y1)
        shaft = c.mask(span(-4, PILASTER, 0, floor + BELOW))
        c.put(shaft, mix(STONE, STONE_LIT, 0.18))
        # The light comes from the left, over the whole pilaster.
        if sign < 0:
            c.put(c.mask(span(PILASTER - 3, PILASTER, 0, floor + BELOW)), STONE_LIT, 0.7)
        else:
            c.put(c.mask(span(PILASTER - 5, PILASTER, 0, floor + BELOW)), STONE_SHADE, 0.7)
            c.put(c.mask(span(PILASTER, PILASTER + 5, 143, floor)), STONE_SHADE, 0.45)
        for y0, y1, out in ((146, 158, 7), (158, 166, 3), (floor - 26, floor + BELOW, 6), (floor - 34, floor - 26, 3)):
            c.put(c.mask(span(-4, PILASTER + out, y0, y1)), mix(STONE, STONE_LIT, 0.28))
            c.put(c.mask(span(-4, PILASTER + out, y1 - 2.2, y1)), STONE_SHADE, 0.7)


def _shell(c, w: float, h: float, tag, stone=None) -> None:
    floor = h - BELOW
    full = np.ones((c.H, c.W), np.float32)
    _blocks(c, w, full if stone is None else stone, tag)


def _finish(c, w: float, h: float) -> None:
    _frieze(c, w)
    _dado(c, w, h - BELOW)
    _pilasters(c, w, h - BELOW)
    _shaded(c, h)


def _plain(h: float, variant: str):
    def draw(c, _kit) -> None:
        _shell(c, BAY_W, h, f"plain{variant}")
        floor = h - BELOW
        if variant == "b":
            # A crack from under the frieze, clear of where a poster hangs.
            crack = [(62, 170), (70, 204), (58, 236), (76, 268), (68, 296), (84, 330)]
            c.put(c.mask(lambda p: [p.line(crack, 3.0), p.line([(58, 236), (42, 258), (46, 276)], 2.0), p.line([(76, 268), (96, 284)], 1.8)]), STONE_SHADE, 0.95)
            c.put(c.mask(lambda p: p.line([(x + 2.2, y) for x, y in crack], 1.2)), STONE_LIT, 0.4)
        if variant == "c":
            # A hole made good with brick, high on the right, and a stain.
            patch = c.mask(lambda p: p.poly([(196, 236), (262, 230), (278, 262), (270, 300), (212, 306), (188, 274)]))
            c.put(patch, mix(STONE, LEATHER, 0.55))
            joint = np.maximum((c.y % 14) < 1.6, ((c.x / 26 + 0.5 * (np.floor(c.y / 14) % 2)) % 1.0 * 26) < 1.6)
            c.put(patch * joint, STONE_SHADE, 0.8)
            _edge(c, patch, 0.0, 2.0, STONE_SHADE, 0.7)
            stain = c.mask(lambda p: [p.poly([(66, 143), (90, 143), (86, 300), (80, 340), (74, 296)]), p.poly([(98, 143), (108, 143), (104, 232)])], blur=2.0)
            c.put(stain, STONE_SHADE, 0.4)
        _finish(c, BAY_W, h)
    return draw


def _window(h: float):
    def draw(c, _kit) -> None:
        cx, foot, top = BAY_W / 2, h - BELOW - DADO - 74, 176
        spring = top + 118
        hole = c.mask(lambda p: p.poly(_pointed(cx, 78, spring, top, foot)))
        frame = c.mask(lambda p: p.poly(_pointed(cx, 98, spring + 2, top - 24, foot + 12)))
        full = np.ones((c.H, c.W), np.float32)
        _shell(c, BAY_W, h, "window", full - hole)
        surround = frame * (1.0 - hole)
        c.put(surround, mix(STONE, STONE_LIT, 0.45))
        _edge(c, frame, 2.0, 2.0, STONE_LIT, 0.5)
        c.put(np.clip(np.roll(frame, (int(3 * c.k), int(3 * c.k)), axis=(0, 1)) - frame, 0, 1), STONE_SHADE, 0.7)
        # The sill slopes away: no level top.
        c.put(c.mask(lambda p: p.poly([(cx - 104, foot + 26), (cx - 96, foot), (cx + 96, foot), (cx + 104, foot + 26)])), mix(STONE, STONE_SHADE, 0.35))
        # Two lights and a round over them, then the bars.
        def tracery(p):
            p.rect(cx - 5, spring - 8, cx + 5, foot + 2)
            p.rect(cx - 4, top - 2, cx + 4, spring - 62)
            p.rect(cx - 80, spring - 38, cx - 28, spring - 31)
            p.rect(cx + 28, spring - 38, cx + 80, spring - 31)
            p.ring(cx, spring - 34, 31, 8)
            for side in (-1, 1):
                p.line(_pointed(cx + side * 40, 36, spring + 74, spring + 8, spring + 84)[1:-1], 8)
        c.put(c.mask(tracery) * hole, STONE_SHADE)
        c.put(c.mask(lambda p: [[p.rect(cx - 80, y, cx + 80, y + 4.5) for y in range(int(spring) + 96, int(foot) - 12, 62)],
                                [p.rect(cx + dx - 1.8, spring + 60, cx + dx + 1.8, foot + 2) for dx in (-59, -40, -21, 21, 40, 59)]]) * hole, IRON)
        _finish(c, BAY_W, h)
    return draw


def _pier(h: float):
    def draw(c, _kit) -> None:
        _shell(c, BAY_W, h, "pier")
        cx, floor = BAY_W / 2, h - BELOW
        _frieze(c, BAY_W)
        _dado(c, BAY_W, floor)
        # The pier stands out from the wall: its shade on the wall is the
        # wall's own corner, not a cast shadow.
        shaft = c.mask(box(cx - 70, 0, cx + 70, floor + BELOW))
        c.put(shaft, mix(STONE, STONE_LIT, 0.14))
        rows = np.floor(c.y / 60)
        joint = np.maximum((c.y % 60) < 2.0, np.abs(c.x - cx - np.where(rows % 2 == 0, -24, 24)) < 1.0).astype(np.float32)
        c.put(shaft * joint, STONE_SHADE, 0.5)
        c.put(c.mask(box(cx - 70, 0, cx - 65, floor + BELOW)), STONE_LIT, 0.65)
        c.put(c.mask(box(cx + 62, 0, cx + 70, floor + BELOW)), STONE_SHADE, 0.8)
        for y0, y1, out in ((146, 162, 12), (162, 172, 5), (floor - 40, floor + BELOW, 10), (floor - 50, floor - 40, 5)):
            c.put(c.mask(box(cx - 70 - out, y0, cx + 70 + out, y1)), mix(STONE, STONE_LIT, 0.28))
            c.put(c.mask(box(cx - 70 - out, y1 - 2.6, cx + 70 + out, y1)), STONE_SHADE, 0.75)
        # The banner hangs on the pier from an iron rod between two brackets.
        top, wide, long = 214, 100, h - 214 - BELOW - 150
        cloth = c.mask(lambda p: p.poly([(cx - wide / 2, top), (cx + wide / 2, top), (cx + wide / 2, top + long), (cx, top + long - 36), (cx - wide / 2, top + long)]))
        c.paint(cloth, c.ramp([(top, CLOTH), (top + long, CLOTH_SHADE)]))
        for k, fold in enumerate((-34, -12, 14, 36)):
            c.put(cloth * c.mask(lambda p: p.poly([(cx + fold - 3, top), (cx + fold + 3, top), (cx + fold + 7, top + long), (cx + fold - 5, top + long)])), CLOTH_SHADE, 0.5)
        border = c.mask(lambda p: [p.rect(cx - wide / 2 + 5, top, cx - wide / 2 + 8, top + long - 6), p.rect(cx + wide / 2 - 8, top, cx + wide / 2 - 5, top + long - 6)])
        c.put(border * cloth, CLOTH_SHADE, 0.9)
        cy, r = top + 104, 36
        c.put(c.mask(lambda p: p.ellipse(cx, cy, r)), DISC)
        c.put(c.mask(lambda p: p.poly(mark_points((cx, cy), r * 0.82))), MARK)
        rod = c.mask(lambda p: [p.rect(cx - 62, top - 7, cx + 62, top + 1), p.ellipse(cx - 62, top - 3, 5.5), p.ellipse(cx + 62, top - 3, 5.5)])
        c.put(rod, IRON)
        loops = c.mask(lambda p: [p.rect(cx + dx - 6, top - 10, cx + dx + 6, top + 6) for dx in (-40, -20, 0, 20, 40)])
        c.put(loops, CLOTH)
        _edge(c, loops, -1.4, 0.0, CLOTH_SHADE, 0.9)
        _pilasters(c, BAY_W, floor)
        _shaded(c, h)
    return draw


def barracks(c, _kit) -> None:
    h, floor = BAY_H, BAY_H - BELOW
    _shell(c, BAY_W, h, "barracks")
    # Painted plaster over the blocks, worn off at its upper corners.
    top = 196
    plaster = c.mask(lambda p: p.poly([(-4, top + 26), (40, top + 20), (58, top), (150, top + 4), (214, top - 4), (262, top + 6), (276, top + 30), (324, top + 26), (324, floor), (-4, floor)]))
    c.put(plaster, PLASTER)
    c.put(plaster * (c.y > floor - 214).astype(np.float32), PLASTER_LOW)
    c.put(c.mask(box(-4, floor - 219, BAY_W + 4, floor - 212)), CLOTH_SHADE, 0.75)
    _edge(c, plaster, 0.0, 2.2, STONE_LIT, 0.45)
    # The duty board: papers in rows on a cork board.
    bx0, bx1, by0, by1 = 40, 160, floor - 372, floor - 262
    c.put(c.mask(box(bx0 - 6, by0 - 6, bx1 + 6, by1 + 6)), WOOD)
    c.put(c.mask(box(bx0, by0, bx1, by1)), mix(WOOD, PLASTER, 0.4))
    sheets = [(46, 0.10, 30, 40), (84, 0.05, 32, 30), (124, 0.12, 30, 44), (48, 0.55, 28, 36), (86, 0.42, 30, 50), (126, 0.62, 28, 30)]
    for x, v, w, tall in sheets:
        y = by0 + v * (by1 - by0)
        c.put(c.mask(box(x, y, x + w, y + tall)), PAPER)
        c.put(c.mask(lambda p: [p.rect(x + 4, yy, x + w - 4 - (4 if k % 2 else 0), yy + 1.6) for k, yy in enumerate(np.arange(y + 8, y + tall - 4, 6))]), PAPER_LINE, 0.8)
        c.put(c.mask(lambda p: p.ellipse(x + w / 2, y + 3, 2.0)), CLOTH)
    # A rail of hooks: a coat, a helmet, a coat, a helmet.
    rail = floor - 176
    c.put(c.mask(box(30, rail - 7, 290, rail + 7)), WOOD)
    c.put(c.mask(box(30, rail + 5, 290, rail + 8)), STONE_SHADE, 0.6)
    for k, x in enumerate((66, 122, 178, 234, 270)):
        if k in (0, 2):
            body = [(x - 9, rail + 4), (x + 9, rail + 4), (x + 21, rail + 18), (x + 26, rail + 74), (x + 19, rail + 78), (x + 17, rail + 106), (x - 17, rail + 106), (x - 19, rail + 78), (x - 26, rail + 74), (x - 21, rail + 18)]
            coat = c.mask(lambda p: p.poly(body))
            c.put(coat, COAT)
            c.put(c.mask(lambda p: [p.line([(x, rail + 14), (x + 1, rail + 105)], 2.2), p.line([(x - 15, rail + 32), (x - 17, rail + 78)], 2.0), p.line([(x + 15, rail + 32), (x + 17, rail + 78)], 2.0)]) * coat, COAT_FOLD)
            c.put(c.mask(lambda p: p.poly([(x - 9, rail + 4), (x, rail + 20), (x + 9, rail + 4)])), COAT_FOLD)
            c.put(c.mask(lambda p: p.rect(x - 19, rail + 60, x + 19, rail + 66)) * coat, LEATHER)
            _edge(c, coat, 1.6, 0.0, mix(COAT, STONE_LIT, 0.5), 0.8)
        elif k in (1, 3):
            shell = c.mask(lambda p: [p.poly([(x - 17, rail + 26), (x - 14, rail + 12), (x - 5, rail + 5), (x + 5, rail + 5), (x + 14, rail + 12), (x + 17, rail + 26)]), p.poly([(x - 22, rail + 30), (x - 17, rail + 23), (x + 17, rail + 23), (x + 22, rail + 30)])])
            c.put(shell, IRON)
            _edge(c, shell, 1.6, 1.0, IRON_LIT, 0.8)
            c.put(c.mask(lambda p: p.line([(x - 13, rail + 30), (x - 6, rail + 48), (x + 6, rail + 48), (x + 13, rail + 30)], 2.2)), LEATHER)
        c.put(c.mask(lambda p: p.line([(x, rail - 3), (x, rail + 6), (x + 4, rail + 8)], 2.6)), IRON_LIT)
    _finish(c, BAY_W, h)


def _lab(window: bool):
    def draw(c, _kit) -> None:
        w, h = LAB_W, LAB_H
        full = np.ones((c.H, c.W), np.float32)
        cx, half = 176, 92
        hole = c.mask(box(cx - half, 96, cx + half, 324)) if window else full * 0.0
        wall = full - hole
        c.put(wall, TILE)
        # Tiles of 32 (they meet at each joint of the storeys and the bays),
        # with a few that are darker.
        r = c.rand("lab", window)
        picks = [(r.randrange(1, 15), r.randrange(1, 13)) for _ in range(16)]
        c.put(c.mask(lambda p: [p.rect(32 * a, 32 * b, 32 * a + 32, 32 * b + 32) for a, b in picks]) * wall, TILE_JOINT, 0.35)
        joint = np.maximum((c.x % 32) < 1.4, (c.y % 32) < 1.4).astype(np.float32)
        c.put(wall * joint, TILE_JOINT, 0.9)
        # A steel rib at each end, from storey to storey.
        for x0, x1, lit in ((-4, 12, False), (w - 12, w + 4, True)):
            c.put(c.mask(box(x0, -4, x1, h + 4)), PIPE_SHADE)
            if lit:
                c.put(c.mask(box(x0, -4, x0 + 2.4, h + 4)), PIPE_LIT, 0.7)
        c.put(c.mask(lambda p: [p.ellipse(x, y, 2.4) for x in (6, w - 6) for y in range(28, h, 56)]), PIPE)
        if window:
            frame = c.mask(box(cx - half - 12, 84, cx + half + 12, 336)) * wall
            c.put(frame, PIPE_SHADE)
            _edge(c, frame, 1.8, 1.8, PIPE, 0.9)
            c.put(c.mask(lambda p: [[p.rect(cx + dx - 3, 96, cx + dx + 3, 324) for dx in (-31, 31)], [p.rect(cx - half, y - 3, cx + half, y + 3) for y in (172, 248)]]) * hole, PIPE_SHADE)
        # Two pipes up the wall, from storey to storey, on clamps.
        def pipe(x, r0):
            c.put(c.mask(box(x - r0, -4, x + r0, h + 4)), PIPE)
            c.put(c.mask(box(x - r0 * 0.6, -4, x - r0 * 0.15, h + 4)), PIPE_LIT, 0.8)
            c.put(c.mask(box(x + r0 * 0.45, -4, x + r0, h + 4)), PIPE_SHADE, 0.85)
            for y in (66, 210, 382):
                c.put(c.mask(lambda p: p.rect(x - r0 - 5, y - 6, x + r0 + 5, y + 6)), PIPE_SHADE)
                c.put(c.mask(lambda p: [p.ellipse(x + s * (r0 + 2), y, 1.7) for s in (-1, 1)]), PIPE_LIT)
        pipe(404, 11)
        pipe(446, 7)
        # The gauge on the thick pipe.
        gx, gy = 404, 296
        c.put(c.mask(lambda p: p.ellipse(gx, gy, 27)), BRASS)
        c.put(c.mask(lambda p: p.ellipse(gx, gy, 21)), PAPER)
        c.put(c.mask(lambda p: [p.line([(gx + 15 * math.cos(a), gy + 15 * math.sin(a)), (gx + 19 * math.cos(a), gy + 19 * math.sin(a))], 2.0) for a in (math.pi * (0.8 + 0.2 * k) for k in range(8))]), PAPER_LINE)
        c.put(c.mask(lambda p: p.line([(gx, gy), (gx + 12, gy - 11)], 3.0)), CLOTH)
        c.put(c.mask(lambda p: p.ellipse(gx, gy, 3.2)), PIPE_SHADE)
        if not window:
            # A chart of the works, pinned on the tile.
            sheet = c.mask(box(84, 122, 268, 262))
            c.put(sheet, mix(PIPE_SHADE, (60, 92, 116), 0.6))
            # A coil, in section, with its cable and its notes.
            lines = c.mask(lambda p: [p.ring(140, 152, 17, 2.2), p.line([(108, 246), (172, 246), (172, 232), (108, 232), (108, 246)], 2.2),
                                      p.line([(131, 232), (131, 168)], 2.2), p.line([(149, 232), (149, 168)], 2.2),
                                      *[p.line([(127, y), (153, y - 5)], 2.2) for y in range(182, 232, 8)],
                                      p.line([(157, 152), (182, 138), (182, 239), (172, 239)], 2.2),
                                      *[p.line([(200, y), (256 - (14 if k % 2 else 0), y)], 2.2) for k, y in enumerate(range(142, 244, 14))]])
            c.put(lines * sheet, TILE, 0.9)
            c.put(c.mask(lambda p: [p.ellipse(x, y, 2.6) for x in (90, 262) for y in (128, 256)]), CLOTH)
    return draw


CORBEL_W, CORBEL_H = 34, 50


def _corbel(c, _kit) -> None:
    """Three stones that step back to the wall. Its top goes behind the ledge."""
    w = CORBEL_W
    for y0, y1, half in ((0, 18, 17), (18, 34, 12.5), (34, 50, 7.5)):
        stone = c.mask(lambda p: p.poly([(w / 2 - half, y0), (w / 2 + half, y0), (w / 2 + half, y1 - 6), (w / 2 + half - 5, y1), (w / 2 - half + 5, y1), (w / 2 - half, y1 - 6)]))
        c.put(stone, mix(STONE, STONE_LIT, 0.2))
        c.put(stone * c.mask(box(w / 2 + half - 5, y0, w / 2 + half, y1)), STONE_SHADE, 0.6)
        c.put(stone * c.mask(box(w / 2 - half, y0, w / 2 - half + 2.2, y1)), STONE_LIT, 0.5)
        c.put(stone * c.mask(box(0, y1 - 3, w, y1)), STONE_SHADE, 0.7)
    full = np.ones((c.H, c.W), np.float32)
    c.tone(full * np.clip(1.0 - c.y / 22, 0, 1), -0.3)


def _bracket(c, _kit) -> None:
    """An iron plate on the tile, and a knee from it to the ledge."""
    w = CORBEL_W
    c.put(c.mask(box(w / 2 - 6, 0, w / 2 + 6, 50)), PIPE_SHADE)
    c.put(c.mask(lambda p: [p.line([(w / 2, 42), (3, 6)], 4.4), p.line([(w / 2, 42), (w - 3, 6)], 4.4)]), PIPE)
    c.put(c.mask(box(0, 4, w, 12)), PIPE_SHADE)
    c.put(c.mask(lambda p: [p.ellipse(w / 2, y, 2.2) for y in (20, 33, 45)]), PIPE_LIT, 0.8)


def _bay(h: float, draw, *traits: str) -> Piece:
    return Piece((0, 0, BAY_W, h), draw, px=PX, traits=("castle", "wall", "background", *traits), body=(0, 0, BAY_W, h))


PIECES = {
    "castle_bay_plain": _bay(BAY_H, _plain(BAY_H, "a")),
    "castle_bay_plain_b": _bay(BAY_H, _plain(BAY_H, "b")),
    "castle_bay_plain_c": _bay(BAY_H, _plain(BAY_H, "c")),
    "castle_bay_window": _bay(BAY_H, _window(BAY_H), "window"),
    "castle_bay_pier": _bay(BAY_H, _pier(BAY_H)),
    "castle_bay_barracks": _bay(BAY_H, barracks),
    "castle_hall_bay_plain": _bay(HALL_H, _plain(HALL_H, "a")),
    "castle_hall_bay_plain_b": _bay(HALL_H, _plain(HALL_H, "b")),
    "castle_hall_bay_window": _bay(HALL_H, _window(HALL_H), "window"),
    "castle_hall_bay_pier": _bay(HALL_H, _pier(HALL_H)),
    "castle_ledge_corbel": Piece((0, 0, CORBEL_W, CORBEL_H), _corbel, px=PX, traits=("castle", "wall"), body=(0, 0, CORBEL_W, CORBEL_H)),
    "castle_ledge_bracket": Piece((0, 0, CORBEL_W, CORBEL_H), _bracket, px=PX, traits=("castle", "wall"), body=(0, 0, CORBEL_W, CORBEL_H)),
    "castle_lab_bay": Piece((0, 0, LAB_W, LAB_H), _lab(False), px=PX, traits=("castle", "wall", "background"), body=(0, 0, LAB_W, LAB_H)),
    "castle_lab_bay_window": Piece((0, 0, LAB_W, LAB_H), _lab(True), px=PX, traits=("castle", "wall", "background", "window"), body=(0, 0, LAB_W, LAB_H)),
}
TARGETS = targets(PIECES, {})
SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, {}, target, row, index, density)


__all__ = ["BAY_H", "BAY_W", "PIECES", "SCENE_ASSETS", "TARGETS", "source_frame"]
