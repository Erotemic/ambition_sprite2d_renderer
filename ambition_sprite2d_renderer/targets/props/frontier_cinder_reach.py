"""Draw Cinder Reach: the rock behind the hill's hollows, the timber walks in
the crater, and what the fire left of the road's trestle.

Each piece is in its own coordinates, its top left at (0, 0). The sizes and the
walk lines are those of `generators/frontier/cinder_reach.py`.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .frontier_slice_props import PAL, RAIL_EDGE, RAIL_INK, RAIL_IRON

#: The hollow's far wall, darker than the clinker rock in front of it.
CLINKER = (58, 50, 53)
CLINKER_DARK = (30, 25, 29)
CLINKER_LIGHT = (92, 80, 80)
EMBER = (255, 140, 62)
EMBER_CORE = (255, 214, 140)
TIMBER = (112, 82, 58)
TIMBER_DARK = (62, 45, 36)
TIMBER_LIGHT = (164, 126, 88)
CHAR = (38, 32, 33)
CHAR_DARK = (20, 17, 19)
CHAR_EDGE = (88, 74, 70)
PIER = (126, 93, 74)
#: Where a walk's deck is in its frame.
DECK = 4


def _seam(c, tag, points, width, heat):
    """A crack with fire in it."""
    line = lambda w: c.mask(lambda p: p.line(points, w), blur=.3)
    c.light(c.soften(line(width * 3), width * 3.2), EMBER, .55 * heat)
    c.put(line(width), scale(EMBER, .55 + .45 * heat))
    if heat > .55:
        c.put(line(width * .4), EMBER_CORE, heat)


def _crack(c, tag, x0, y0, length, slope):
    rng = c.rand(tag)
    points, x, y = [(x0, y0)], x0, y0
    while abs(x - x0) + abs(y - y0) < length:
        x += rng.uniform(8, 20) * slope[0]
        y += rng.uniform(6, 18) * slope[1] + rng.uniform(-7, 7)
        points.append((x, y))
    return points


def rock_back(w, h, tag, fire=0.0, light_from_top=0.0):
    """A hollow's far wall: clinker in lobes, darker away from its mouth."""

    def draw(c, _kit):
        wall = c.mask(box(0, 0, w, h))
        c.put(wall, CLINKER)
        coarse, fine = c.noise((tag, "lobes"), w / 90, h / 60, 3), c.noise((tag, "grain"), w / 14, h / 12, 2)
        c.tone(wall * (coarse - .5), .62)
        c.tone(wall * (fine - .5), .16)
        rng = c.rand(tag, "lobes")
        for _ in range(int(w * h / 5200)):
            x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(16, 46)
            turn = rng.uniform(0, math.tau)
            rim = [(x + r * rng.uniform(.75, 1.1) * math.cos(turn + t), y + .62 * r * rng.uniform(.75, 1.1) * math.sin(turn + t))
                   for t in np.linspace(0, math.tau, 9)[:-1]]
            c.tone(c.mask(lambda p: p.poly(rim), blur=1.2), rng.uniform(-.2, .02))
            c.put(c.mask(lambda p: p.line([*rim, rim[0]], 1.6), blur=.4), CLINKER_DARK, .5)
            top = sorted(rim, key=lambda point: point[1])[:3]
            c.put(c.mask(lambda p: p.line(sorted(top), 1.8), blur=.3), CLINKER_LIGHT, .4)
        # Daylight from the crater's mouth, and the dark under it.
        depth = np.clip(c.y / h, 0, 1)
        c.tone(wall * depth, -.42)
        if light_from_top:
            c.light(wall * np.clip(1 - c.y / (h * .5), 0, 1), (190, 168, 150), light_from_top)
        # The hollow's edges are in shadow.
        edge = np.minimum(np.minimum(c.x, w - c.x) / 60, 1)
        c.tone(wall * (1 - edge), -.4)
        if fire:
            for n in range(max(2, int(w / 130))):
                x = (n + rng.uniform(.1, .9)) * 130
                y = h - rng.uniform(6, min(h * .55, 260))
                _seam(c, (tag, n), _crack(c, (tag, n), min(x, w - 30), y, rng.uniform(40, 150),
                                          (rng.choice((-1, 1)), rng.uniform(.1, .9))), rng.uniform(1.6, 3.2), fire * rng.uniform(.6, 1))
            c.light(wall * np.clip((c.y - h + 150) / 150, 0, 1) ** 2, EMBER, .34 * fire)

    return draw


def _brace(c, x, h):
    """A mine set: two posts and a cap."""
    for px in (x, x + 92):
        c.put(c.mask(box(px, 12, px + 13, h)), TIMBER_DARK)
        c.put(c.mask(box(px + 2, 12, px + 8, h)), TIMBER)
        c.put(c.mask(box(px + 2, 12, px + 4, h)), TIMBER_LIGHT, .7)
    c.put(c.mask(box(x - 10, 0, x + 115, 16)), TIMBER_DARK)
    c.put(c.mask(box(x - 8, 2, x + 113, 12)), TIMBER)
    c.put(c.mask(box(x - 8, 2, x + 113, 4.5)), TIMBER_LIGHT)
    for foot, knee in ((x + 11, x + 32), (x + 93, x + 72)):
        c.put(c.mask(lambda p: p.line([(foot, 42), (knee, 14)], 8)), TIMBER_DARK)
        c.put(c.mask(lambda p: p.line([(foot, 41), (knee, 13)], 4)), TIMBER)


def road_tunnel(w, tag):
    """The road's tunnel: a rock wall, and a mine set at each pace."""

    def draw(c, kit):
        rock_back(w, 160, tag)(c, kit)
        for x in range(56, w - 110, 212):
            _brace(c, x, 160)
        # Lagging boards behind the sets hold the roof.
        rng = c.rand(tag, "lagging")
        for x in range(0, w, 46):
            y = rng.uniform(0, 4)
            c.put(c.mask(box(x + 1, y, x + 44, y + 7)), TIMBER_DARK, .85)
            c.put(c.mask(box(x + 1, y, x + 44, y + 1.6)), TIMBER, .8)

    return draw


def walk(w):
    """A timber walk on two brackets."""

    def draw(c, _kit):
        c.put(c.mask(box(0, DECK, w, DECK + 13)), TIMBER_DARK)
        rng = c.rand("walk", w)
        for x in range(0, w, 16):
            color = scale(TIMBER, rng.uniform(.88, 1.12))
            c.put(c.mask(box(x + .6, DECK, min(w, x + 15.4), DECK + 9)), color)
            c.put(c.mask(box(x + .6, DECK, min(w, x + 15.4), DECK + 2)), TIMBER_LIGHT)
            c.put(c.mask(lambda p: p.ellipse(x + 8, DECK + 5.5, 1.1)), RAIL_INK)
        for x, lean in ((w * .16, 1), (w * .84, -1)):
            c.put(c.mask(lambda p: p.line([(x, DECK + 12), (x, 51)], 7)), TIMBER_DARK)
            c.put(c.mask(lambda p: p.line([(x - 1, DECK + 12), (x - 1, 51)], 3)), TIMBER)
            c.put(c.mask(lambda p: p.line([(x, 46), (x + lean * w * .2, DECK + 13)], 5)), TIMBER_DARK)
            c.put(c.mask(lambda p: p.line([(x, 45), (x + lean * w * .2, DECK + 12)], 2)), TIMBER)

    return draw


def frame(w, h):
    """The posts and braces that a stack of walks stands on. It is behind them."""

    def draw(c, _kit):
        posts = (6, w - 6) if w < 150 else (6, w / 2, w - 6)
        bays = max(1, round(h / 128))
        for n in range(bays):
            y0, y1 = h * n / bays, h * (n + 1) / bays
            for a, b in zip(posts, posts[1:]):
                for ends in (((a, y0), (b, y1)), ((b, y0), (a, y1))):
                    c.put(c.mask(lambda p: p.line(ends, 5)), scale(TIMBER_DARK, .8))
                    c.put(c.mask(lambda p: p.line(ends, 2)), scale(TIMBER, .8))
            c.put(c.mask(box(0, y0, w, y0 + 7)), TIMBER_DARK)
            c.put(c.mask(box(0, y0, w, y0 + 2.4)), TIMBER)
        for x in posts:
            c.put(c.mask(box(x - 6, 0, x + 6, h)), TIMBER_DARK)
            c.put(c.mask(box(x - 4, 0, x + 1, h)), scale(TIMBER, .92))
            c.put(c.mask(box(x - 4, 0, x - 2.6, h)), TIMBER_LIGHT, .7)

    return draw


def crater_bridge(c, _kit):
    """The road's plank bridge over the crater, with a rope rail. The deck is
    32 down."""
    w, deck = 640, 32
    for x in range(8, w, 78):
        c.put(c.mask(box(x, 0, x + 6, deck + 8)), TIMBER_DARK)
        c.put(c.mask(box(x + 1, 0, x + 3.5, deck + 8)), TIMBER_LIGHT, .8)
    for y in (4, 17):
        rope = [(x, y + 4 * math.sin(math.pi * ((x - 11) % 78) / 78)) for x in range(8, w, 6)]
        c.put(c.mask(lambda p: p.line(rope, 2.6)), (150, 118, 80))
    c.put(c.mask(box(0, deck, w, deck + 16)), TIMBER_DARK)
    rng = c.rand("crater bridge")
    for x in range(0, w, 20):
        c.put(c.mask(box(x + .7, deck, x + 19.3, deck + 9)), scale(TIMBER, rng.uniform(.86, 1.12)))
        c.put(c.mask(box(x + .7, deck, x + 19.3, deck + 2.2)), TIMBER_LIGHT)
    # Two raking struts from each wall carry it.
    for wall, lean in ((0, 1), (w, -1)):
        for reach in (150, 92):
            c.put(c.mask(lambda p: p.line([(wall, 86), (wall + lean * reach, deck + 15)], 10)), TIMBER_DARK)
            c.put(c.mask(lambda p: p.line([(wall, 84), (wall + lean * reach, deck + 13)], 5)), TIMBER)


def _char(c, polygon, tag, glow=.0):
    """A charred member: black, checked like burnt wood, gray at its edge."""
    member = c.mask(lambda p: p.poly(polygon))
    c.put(member, CHAR)
    c.tone(member * (c.noise((tag, "check"), 60, 60, 2) - .5), .7)
    xs, ys = [x for x, _ in polygon], [y for _, y in polygon]
    rng = c.rand(tag, "checks")
    for _ in range(int((max(xs) - min(xs)) * (max(ys) - min(ys)) / 260) + 1):
        x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
        c.put(member * c.mask(lambda p: p.line([(x, y), (x + rng.uniform(-6, 6), y + rng.uniform(3, 9))], 1)), CHAR_DARK)
        if glow and rng.random() < glow * .4:
            spot = member * c.mask(lambda p: p.ellipse(x, y, rng.uniform(.7, 1.7)), blur=.5)
            c.put(spot, EMBER)
    return member


def _deck(c, x0, x1, y, tag, torn_west=False, torn_east=False):
    """The bridge's deck: scorched planks on two stringers. A torn end is
    burned back unevenly."""
    _char(c, [(x0, y + 8), (x1, y + 8), (x1, y + 24), (x0, y + 24)], (tag, "stringer"), .3)
    c.put(c.mask(box(x0, y + 8, x1, y + 10)), CHAR_EDGE, .7)
    rng = c.rand(tag, "planks")
    xs = np.arange(x0, x1, 14)
    for x in xs:
        end = min(x1, x + 13)
        near = min(((x - x0) / 90) if torn_west else 1, ((x1 - x) / 90) if torn_east else 1, 1)
        color = mix(CHAR, TIMBER, .15 + .55 * near)
        drop = rng.uniform(0, 5) * (1 - near)
        c.put(c.mask(box(x, y, end, y + 10 - drop)), scale(color, rng.uniform(.88, 1.1)))
        c.put(c.mask(box(x, y, end, y + 1.8)), mix(CHAR_EDGE, TIMBER_LIGHT, .7 * near))
    for torn, x, lean in ((torn_west, x0, -1), (torn_east, x1, 1)):
        if torn:
            _char(c, [(x, y + 9), (x + lean * 1, y + 23), (x - lean * 26, y + 24), (x - lean * 20, y + 10)], (tag, "end", lean), .9)


def _bent(c, x, top, bottom, tag, broken=None):
    """A trestle bent: two raking legs, a cap and cross braces. With `broken`
    it stops at that height above its foot, burned off."""
    spread = (bottom - top) * .07
    head = top if broken is None else bottom - broken
    lerp = lambda y, side: x + side * (15 + spread * (y - top) / (bottom - top))
    for y in range(int(top) + 110, int(bottom), 124):
        if y < head + 20:
            continue
        _char(c, [(lerp(y, -1), y), (lerp(y, 1), y), (lerp(y, 1), y + 8), (lerp(y, -1), y + 8)], (tag, "girt", y))
        if y + 118 < bottom:
            for side in (-1, 1):
                a, b = (lerp(y, side), y + 4), (lerp(y + 124, -side), y + 126)
                c.put(c.mask(lambda p: p.line([a, b], 6)), CHAR_DARK)
                c.put(c.mask(lambda p: p.line([a, b], 2)), CHAR_EDGE, .4)
    for side in (-1, 1):
        ragged = head if broken is None else head + (10 if side < 0 else -8)
        _char(c, [(lerp(ragged, side) - 7, ragged), (lerp(ragged, side) + 7, ragged + (0 if broken is None else 9)),
                  (lerp(bottom, side) + 7, bottom), (lerp(bottom, side) - 7, bottom)], (tag, "leg", side), .12 if broken is None else .5)
        c.put(c.mask(lambda p: p.line([(lerp(ragged, side) - 6, ragged + 4), (lerp(bottom, side) - 6, bottom)], 1.6)), CHAR_EDGE, .7)
    if broken is None:
        _char(c, [(x - 34, top - 12), (x + 34, top - 12), (x + 34, top + 2), (x - 34, top + 2)], (tag, "cap"))


def trestle_west(c, _kit):
    for x, foot in ((70, 648), (214, 648)):
        _bent(c, x, 44, foot, ("west", x))
    _deck(c, 0, 320, 8, "west", torn_east=True)


def trestle_bent(c, _kit):
    _bent(c, 72, 44, 648, "middle")
    _deck(c, 0, 144, 8, "middle", torn_west=True, torn_east=True)


def trestle_fallen(c, _kit):
    """A span that came down across a broken bent and stopped there."""
    _bent(c, 64, -40, 592, "fallen", broken=564)
    _deck(c, 0, 128, 8, "fallen", torn_west=True, torn_east=True)
    # Its stringers hang from the ends.
    _char(c, [(4, 26), (16, 26), (30, 118), (20, 122)], "hanging west", .5)
    _char(c, [(112, 26), (124, 26), (110, 92), (101, 88)], "hanging east", .5)


def trestle_east(c, _kit):
    _bent(c, 130, 44, 648, "east")
    _deck(c, 0, 208, 8, "east", torn_west=True)


def line_pier(h):
    """The part of a viaduct pier below the road: the span's own stone."""

    def draw(c, _kit):
        c.put(c.mask(box(6, 0, 36, h)), PIER)
        for n, y in enumerate(range(0, h, 13)):
            c.put(c.mask(box(6, y, 36, y + 1.2)), scale(PIER, .7))
            x = 16 if n % 2 else 26
            c.put(c.mask(box(x, y, x + 1, y + 13)), scale(PIER, .7))
        c.put(c.mask(box(3, 0, 14, h)), scale(PIER, 1.22))
        for y in range(0, h, 13):
            c.put(c.mask(box(3, y, 14, y + 1.2)), scale(PIER, .92))
        c.put(c.mask(box(0, 0, 42, 9)), scale(PIER, .66))
        c.put(c.mask(box(0, 0, 42, 2)), RAIL_EDGE, .5)
        c.put(c.mask(box(34, 9, 36, h)), scale(PIER, .6))

    return draw


PIECES = {
    "frontier_cinder_crater": Piece((0, 0, 640, 1328), rock_back(640, 1328, "crater", fire=1.0, light_from_top=.62)),
    "frontier_cinder_tube": Piece((0, 0, 640, 160), rock_back(640, 160, "tube", fire=1.0)),
    "frontier_cinder_store": Piece((0, 0, 400, 112), rock_back(400, 112, "store")),
    "frontier_cinder_tunnel_west": Piece((0, 0, 928, 160), road_tunnel(928, "tunnel west")),
    "frontier_cinder_tunnel_east": Piece((0, 0, 640, 160), road_tunnel(640, "tunnel east")),
    "frontier_cinder_bridge": Piece((0, 0, 640, 88), crater_bridge),
    **{f"frontier_cinder_walk_{w}": Piece((0, 0, w, 52), walk(w)) for w in (80, 96, 112, 192)},
    "frontier_timber_frame_112": Piece((0, 0, 112, 576), frame(112, 576)),
    "frontier_timber_frame_160": Piece((0, 0, 160, 192), frame(160, 192)),
    "frontier_timber_frame_192": Piece((0, 0, 192, 496), frame(192, 496)),
    "frontier_burnt_trestle_west": Piece((0, 0, 320, 648), trestle_west),
    "frontier_burnt_trestle_bent": Piece((0, 0, 144, 648), trestle_bent),
    "frontier_burnt_trestle_fallen": Piece((0, 0, 128, 592), trestle_fallen),
    "frontier_burnt_trestle_east": Piece((0, 0, 208, 648), trestle_east),
    "frontier_line_pier": Piece((0, 0, 44, 648), line_pier(648)),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    return _draw_piece(target, replace(piece, px=density), PAL), _piece_size(piece)
