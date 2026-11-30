"""The fixtures of a room that the game drew as flat colour: ladders, water.

    ladder         16 by 32 units, repeats down a ladder (and along one that
                   is more than 16 wide): two rails and a rung each 8 units
    water_clear    64 by 64 units, repeats each way: the body of clear water,
                   mostly clear, with light in streaks
    water_murky    64 by 64 units, repeats each way: the body of murky water,
                   which hides what is in it
    water_surface  64 by 8 units, repeats along the top of a body of water:
                   the line of the surface, with light on it

    blink_soft     64 by 64 units, repeats each way: a wall a blink goes
                   through. A field of violet light, part clear
    blink_hard     64 by 64 units, repeats each way: a wall no blink goes
                   through. Plates of violet armour, not clear
    blink_edge     64 by 6 units, repeats along an open edge of a blink wall:
                   a line of light. Its top row is the outer side

    hazard_fill    64 by 64 units, repeats each way: the body of a surface
                   that sends a body back to its start. Dark red, part clear
    hazard_edge    64 by 12 units, repeats along an open edge of that
                   surface: a row of spikes. Its top row is the outer side

    structure_post 16 by 32 units, repeats down an upright of a built
                   structure, stretched to its width: a timber post, a steel
                   column, a stack of stone blocks, a pair of bamboo poles
    structure_beam 32 by 16 units, repeats along a beam, stretched to its
                   height: a tie beam, a lattice girder, a lintel
    structure_rail 32 by 16 units, repeats along a railing, stretched to its
                   height: a handrail on balusters. Its bottom row stands on
                   the walk under it

The theme sets the ladder material, and the build of its structures
(`structure_build`: the style of its one-way platform says what its
builders build with). It can also supply a liquid body and
surface. Blink walls and spikes use the same colors in all themes.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .skins import SKINS, Skin, Tile, _box, _dot, _line, _mix, _poly

RGB = tuple[int, int, int]

LADDER = (16, 32)
WATER = (64, 64)
SURFACE = (64, 8)
BLINK = (64, 64)
BLINK_EDGE = (64, 6)
HAZARD = (64, 64)
HAZARD_EDGE = (64, 12)
STRUCTURE_POST = (16, 32)
STRUCTURE_SPAN = (32, 16)

#: The skins whose ladder is steel. Each other one has a ladder of wood.
STEEL = {"lab", "alarm", "undertown", "hub", "basement", "boss", "boss_stage", "business_office", "neural_circuit", "authority_hall", "unfinished_void", "automaton_life", "eclipse", "hub_clean", "hub_corrupt", "castle_godwin", "castle_godwin_lab", "castle_godwin_throne", "orbital", "orbital_truss", "military_tower", "eureka_heights", "frontier_refinery", "frontier_rails", "frontier_works"}


def ladder(theme_key: str) -> Image.Image:
    skin = next(skin for skin in SKINS if skin.key == theme_key)
    tile = Tile(LADDER, True, True, theme_key, "ladder")
    if theme_key == "neural":
        # The rails and rungs are nerve fibres.
        rails = [[(x + 0.6 * math.sin(y * math.tau / 16 + phase), y)
                  for y in range(-1, 34)] for x, phase in ((2.5, 0.0), (13.5, math.pi))]
        rung_heights = (3.0, 11.0, 19.0, 27.0)
        rungs = [[(2.5, y), (8.0, y + 2.0), (13.5, y)] for y in rung_heights]
        paths = rails + rungs
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, path, 2.8) for path in paths]), skin.base)
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, path, 1.2) for path in paths]), skin.cap_colour)
        tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, 8.0, y + 2.0, 0.6)
                                              for y in rung_heights]), skin.accent)
        return tile.publish()
    if skin.material == "void":
        # Black rails and rungs, each with the white line of the void round it.
        def parts(p, dx, dy, grow: float) -> None:
            for x in (2.2, 13.8):
                _box(p, dx, dy, x - 1.0 - grow, 0.0, x + 1.0 + grow, 32.0)
            for k in range(4):
                y = 4.0 + k * 8.0
                _box(p, dx, dy, 2.2, y - 0.9 - grow, 13.8, y + 0.9 + grow)

        tile.put(tile.mask(lambda p, dx, dy: parts(p, dx, dy, 0.6)), skin.cap_colour)
        tile.put(tile.mask(lambda p, dx, dy: parts(p, dx, dy, 0.0)), skin.dark)
        return tile.publish()
    steel = theme_key in STEEL
    rail = _mix(skin.light, (150, 160, 170), 0.5) if steel else (128, 90, 56)
    rung = _mix(rail, (255, 255, 255), 0.25) if steel else (170, 126, 78)
    dark = _mix(skin.dark, (10, 10, 14), 0.4)
    for x in (2.2, 13.8):
        w = 1.1 if steel else 0.9
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x - w, 0.0, x + w, 32.0)), rail)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x - w, 0.0, x - w + 0.5, 32.0)), _mix(rail, (255, 255, 255), 0.4))
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x + w - 0.5, 0.0, x + w, 32.0)), dark, 0.6)
    for k in range(4):
        y = 4.0 + k * 8.0
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 2.2, y + 1.2, 13.8, y + 1.9)), dark, 0.45)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.6, y - 1.0, 14.4, y + 1.0)), rung)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.6, y - 1.0, 14.4, y - 0.45)), _mix(rung, (255, 255, 255), 0.4))
        if steel:
            tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, y, 0.55) for x in (2.2, 13.8)]), dark, 0.7)
        else:
            # Rope round each end of a wooden rung.
            tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x - 1.2, y - 1.4, x + 1.2, y + 1.4) for x in (2.2, 13.8)]), (206, 180, 128))
            tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x - 1.2, y - 0.5), (x + 1.2, y + 0.5)], 0.3) for x in (2.2, 13.8)]), (120, 96, 60))
    return tile.publish()


def water_clear() -> Image.Image:
    tile = Tile(WATER, True, True, "water", "clear")
    tile.put(np.ones_like(tile.alpha), (60, 178, 220), 0.30)
    # Light in streaks, faint: the picture repeats each 64 units, and a
    # strong streak shows the repeat as rows.
    streaks = tile.noise(2, 9, 3)
    tile.put(np.clip((streaks - 0.55) * 3.0, 0.0, 1.0), (190, 240, 255), 0.11)
    tile.put(np.clip((0.44 - streaks) * 3.0, 0.0, 1.0), (20, 90, 150), 0.09)
    return tile.publish()


def water_murky() -> Image.Image:
    tile = Tile(WATER, True, True, "water", "murky")
    tile.put(np.ones_like(tile.alpha), (24, 52, 46), 0.90)
    silt = tile.noise(4, 4, 4)
    # Faint, for the same reason as the streaks of the clear water.
    tile.put(np.clip((silt - 0.5) * 2.0, 0.0, 1.0), (52, 88, 66), 0.22)
    tile.put(np.clip((0.44 - silt) * 2.0, 0.0, 1.0), (8, 20, 20), 0.20)
    specks = [(tile.rng.uniform(0, 64), tile.rng.uniform(0, 64), tile.rng.uniform(0.3, 0.8)) for _ in range(26)]
    tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, y, r) for x, y, r in specks]), (120, 150, 110), 0.5)
    return tile.publish()


def water_surface() -> Image.Image:
    tile = Tile(SURFACE, True, False, "water", "surface")
    wave = 2.6 + 1.1 * np.sin(tile.x / 64.0 * math.tau * 3.0) + 0.5 * np.sin(tile.x / 64.0 * math.tau * 7.0 + 1.0)
    line = np.clip(1.0 - np.abs(tile.y - wave) / 0.9, 0.0, 1.0)
    below = np.clip((tile.y - wave) / 4.5, 0.0, 1.0)
    tile.put((tile.y > wave) * (1.0 - below), (150, 226, 246), 0.5)
    tile.put(line, (236, 252, 255), 0.95)
    glints = [(tile.rng.uniform(0, 64), tile.rng.uniform(4.0, 6.5), tile.rng.uniform(1.0, 2.6)) for _ in range(9)]
    tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x, y, x + w, y + 0.35) for x, y, w in glints]), (236, 252, 255), 0.6)
    return tile.publish()


def tar_body() -> Image.Image:
    """Draw opaque tar with faint deposits below the surface."""
    tile = Tile(WATER, True, True, "primeval", "tar_body")
    tile.put(np.ones_like(tile.alpha), (23, 19, 16))
    deposits = tile.noise(3, 7, 3)
    tile.put(np.clip((deposits - 0.48) * 3.0, 0.0, 1.0), (43, 34, 29), 0.55)
    return tile.publish()


def tar_surface() -> Image.Image:
    """Put a thin reflection at the top of the tar."""
    tile = Tile(SURFACE, True, False, "primeval", "tar_surface")
    meniscus = 2.6 + 0.22 * np.sin(tile.x / SURFACE[0] * math.tau * 2.0)
    depth = tile.y - meniscus
    tile.put(np.clip(1.0 - np.abs(depth) / 1.4, 0.0, 1.0), (12, 10, 9))
    glint = 0.5 + 0.5 * np.sin(tile.x / SURFACE[0] * math.tau)
    tile.put(np.clip(1.0 - np.abs(depth - 0.65) / 0.8, 0.0, 1.0) * glint, (161, 135, 105), 0.72)
    return tile.publish()


PAINTERS = {
    ("primeval", "water_murky"): tar_body,
    ("primeval", "water_surface"): tar_surface,
}


def blink_soft() -> Image.Image:
    tile = Tile(BLINK, True, True, "blink", "soft")
    tile.put(np.ones_like(tile.alpha), (98, 62, 212), 0.50)
    # Wisps in the field, and two bands of light that go up it at a slant.
    wisps = tile.noise(3, 3, 3)
    tile.put(np.clip((wisps - 0.54) * 5.0, 0.0, 1.0), (176, 140, 255), 0.30)
    tile.put(np.clip((0.44 - wisps) * 5.0, 0.0, 1.0), (44, 20, 128), 0.34)
    band = 0.5 + 0.5 * np.sin((tile.x + tile.y) / 64.0 * math.tau * 2.0)
    tile.put(np.clip((band - 0.72) * 3.6, 0.0, 1.0), (214, 190, 255), 0.26)
    # Thin lines across it, as of a thing that is projected.
    lines = (np.mod(tile.y, 4.0) < 0.5).astype(np.float32)
    tile.put(lines, (224, 206, 255), 0.10)
    stars = [(tile.rng.uniform(3, 61), tile.rng.uniform(3, 61), tile.rng.uniform(1.2, 2.4)) for _ in range(9)]
    tile.put(
        tile.mask(
            lambda p, dx, dy: [
                (
                    _line(p, dx, dy, [(x - r, y), (x + r, y)], 0.34),
                    _line(p, dx, dy, [(x, y - r), (x, y + r)], 0.34),
                    _dot(p, dx, dy, x, y, 0.55),
                )
                for x, y, r in stars
            ]
        ),
        (240, 228, 255),
        0.85,
    )
    return tile.publish()


def blink_hard() -> Image.Image:
    tile = Tile(BLINK, True, True, "blink", "hard")
    tile.put(np.ones_like(tile.alpha), (108, 30, 164), 1.0)
    grain = tile.noise(5, 5, 3)
    tile.put(np.clip((grain - 0.5) * 3.0, 0.0, 1.0), (140, 48, 196), 0.5)
    tile.put(np.clip((0.45 - grain) * 3.0, 0.0, 1.0), (70, 12, 116), 0.5)
    joint, light, dark, stud = (34, 0, 52), (204, 120, 255), (56, 6, 92), (255, 150, 255)
    for px in (0.0, 32.0):
        for py in (0.0, 32.0):
            # One plate: light on its upper and left edges, dark on the others.
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, px + 1.0, py + 1.0, px + 31.0, py + 2.4)), light, 0.6)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, px + 1.0, py + 1.0, px + 2.4, py + 31.0)), light, 0.45)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, px + 1.0, py + 29.6, px + 31.0, py + 31.0)), dark, 0.75)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, px + 29.6, py + 1.0, px + 31.0, py + 31.0)), dark, 0.6)
            cx, cy = px + 16.0, py + 16.0
            diamond = [(cx, cy - 6.0), (cx + 6.0, cy), (cx, cy + 6.0), (cx - 6.0, cy)]
            tile.put(tile.mask(lambda p, dx, dy: _line(p, dx, dy, diamond + diamond[:1], 2.6)), dark, 0.8)
            tile.put(tile.mask(lambda p, dx, dy: _line(p, dx, dy, diamond + diamond[:1], 1.1)), stud, 0.9)
            tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, cx, cy, 1.5)), stud, 0.95)
            for sx, sy in ((5.0, 5.0), (27.0, 5.0), (5.0, 27.0), (27.0, 27.0)):
                tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, px + sx, py + sy, 1.1)), dark, 0.85)
                tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, px + sx - 0.3, py + sy - 0.3, 0.5)), light, 0.8)
    for at in (0.0, 32.0, 64.0):
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, at - 1.0, 0.0, at + 1.0, 64.0)), joint)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, at - 1.0, 64.0, at + 1.0)), joint)
    return tile.publish()


def blink_edge() -> Image.Image:
    tile = Tile(BLINK_EDGE, True, False, "blink", "edge")
    glow = np.clip(1.0 - tile.y / 6.0, 0.0, 1.0) ** 1.6
    tile.put(glow, (170, 120, 255), 0.62)
    tile.put(np.clip(1.0 - np.abs(tile.y - 0.8) / 0.9, 0.0, 1.0), (244, 232, 255), 0.96)
    # A node on the line each 16 units.
    tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, 1.3, 1.25) for x in (8.0, 24.0, 40.0, 56.0)]), (255, 255, 255), 0.95)
    return tile.publish()


def hazard_fill() -> Image.Image:
    tile = Tile(HAZARD, True, True, "hazard", "fill")
    tile.put(np.ones_like(tile.alpha), (44, 8, 16), 0.62)
    heat = tile.noise(3, 3, 3)
    tile.put(np.clip((heat - 0.52) * 4.0, 0.0, 1.0), (150, 24, 30), 0.34)
    tile.put(np.clip((0.44 - heat) * 4.0, 0.0, 1.0), (12, 2, 6), 0.4)
    # Stripes at a slant, as on a warning sign. Two in a tile, so the tile
    # repeats.
    stripe = np.mod((tile.x + tile.y) / 64.0 * 4.0, 1.0)
    tile.put((stripe < 0.22).astype(np.float32), (232, 60, 52), 0.20)
    return tile.publish()


def hazard_edge() -> Image.Image:
    tile = Tile(HAZARD_EDGE, True, False, "hazard", "edge")
    steel, light, dark, hot = (150, 158, 172), (226, 232, 240), (64, 68, 84), (255, 74, 58)
    # A glow of the red of the tips behind the row, so it shows on dark ground.
    tile.put(np.clip(1.0 - np.abs(tile.y - 3.0) / 6.0, 0.0, 1.0), hot, 0.22)
    for k in range(8):
        x = k * 8.0
        spike = [(x + 0.6, 12.0), (x + 4.0, 0.4), (x + 7.4, 12.0)]
        tile.put(tile.mask(lambda p, dx, dy: _poly(p, dx, dy, spike)), steel)
        tile.put(tile.mask(lambda p, dx, dy: _poly(p, dx, dy, [(x + 0.6, 12.0), (x + 4.0, 0.4), (x + 3.2, 12.0)])), light, 0.8)
        tile.put(tile.mask(lambda p, dx, dy: _poly(p, dx, dy, [(x + 5.4, 12.0), (x + 4.0, 0.4), (x + 7.4, 12.0)])), dark, 0.8)
        tile.put(tile.mask(lambda p, dx, dy: _poly(p, dx, dy, [(x + 2.9, 4.2), (x + 4.0, 0.4), (x + 5.1, 4.2)])), hot, 0.95)
        tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, x + 4.0, 1.2, 0.5)), (255, 220, 200), 0.9)
    # The bar the spikes stand on.
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 10.4, 64.0, 12.0)), dark)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 10.4, 64.0, 10.9)), steel, 0.7)
    return tile.publish()


# ---------------------------------------------------------------------------
# Structures: the posts, beams and railings of a built structure, which no
# body touches. The walks of the structure are its one-way platforms.
# ---------------------------------------------------------------------------

#: One-way styles whose builders build in steel.
_STEEL_WALKS = {"grate", "catwalk", "lattice_girder", "rail_trestle", "ironwork", "wrought_balcony"}
#: One-way styles whose builders build in stone.
_STONE_WALKS = {"slab", "flagstone", "basalt_column", "stone_step", "limestone_shelf", "andesite_step",
                "sandstone_lintel", "slate_slab", "granite_step", "balustrade_walk", "terrace_step",
                "ghat_step", "hall_step", "lintel", "sarsen", "ahu", "rim", "hotel_ledge"}
#: One-way styles whose builders build in bamboo or reed.
_CANE_WALKS = {"bamboo", "split_bamboo", "bamboo_walk", "reed_mat", "papyrus_raft"}


def structure_build(skin: Skin) -> str:
    """What the structures of `skin` are built of: "steel", "stone", "cane",
    "void" or "timber"."""
    if skin.material == "void":
        return "void"
    if skin.oneway in _STEEL_WALKS or skin.key in STEEL or skin.material in ("panel", "deckplate"):
        return "steel"
    if skin.oneway in _STONE_WALKS:
        return "stone"
    if skin.oneway in _CANE_WALKS:
        return "cane"
    return "timber"


def _skin(theme_key: str) -> Skin:
    return next(skin for skin in SKINS if skin.key == theme_key)


def _structure_colours(skin: Skin) -> tuple[RGB, RGB, RGB]:
    """The body, the light and the dark of the structures of `skin`."""
    build = structure_build(skin)
    if build == "steel":
        body = _mix(skin.light, (150, 160, 170), 0.5)
    elif build == "stone":
        body = _mix(skin.cap_colour, skin.light, 0.4)
    elif build == "cane":
        body = _mix((176, 150, 84), skin.base, 0.15)
    else:
        body = _mix((128, 90, 56), skin.base, 0.2)
    return body, _mix(body, (255, 255, 255), 0.35), _mix(body, _mix(skin.dark, (10, 10, 14), 0.4), 0.6)


def structure_post(theme_key: str) -> Image.Image:
    skin = _skin(theme_key)
    build = structure_build(skin)
    body, light, dark = _structure_colours(skin)
    tile = Tile(STRUCTURE_POST, False, True, theme_key, "structure_post")
    w, h = STRUCTURE_POST
    if build == "void":
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, 0.0, 15.0, h)), skin.cap_colour)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 2.2, 0.0, 13.8, h)), skin.dark)
        return tile.publish()
    if build == "steel":
        # A column of I section: the web, two flanges, a row of rivets down each.
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 4.0, 0.0, 12.0, h)), dark)
        for x0, x1 in ((1.0, 4.5), (11.5, 15.0)):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x0, 0.0, x1, h)), body)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x0, 0.0, x0 + 0.8, h)), light)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x1 - 0.7, 0.0, x1, h)), dark, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, y, 0.6) for x in (2.8, 13.2) for y in (4.0, 12.0, 20.0, 28.0)]), light)
        # A plate across the web each 32 units.
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 4.0, 14.5, 12.0, 17.5)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 4.0, 14.5, 12.0, 15.2)), light)
        return tile.publish()
    if build == "stone":
        # Blocks laid one on the next, each with a chamfered face.
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, 0.0, 15.0, h)), body)
        grain = tile.noise(3, 6, 3)
        tile.put(np.clip((grain - 0.55) * 3.0, 0.0, 1.0) * tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, 0.0, 15.0, h)), light, 0.35)
        for y in (0.0, 16.0):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, y, 15.0, y + 1.2)), dark)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, y + 1.2, 15.0, y + 2.2)), light, 0.6)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, 0.0, 2.2, h)), light, 0.5)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 13.6, 0.0, 15.0, h)), dark, 0.8)
        return tile.publish()
    if build == "cane":
        # Two poles with a node each 16 units, lashed where they meet.
        for x0, x1, off in ((2.0, 7.5, 0.0), (8.5, 14.0, 8.0)):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x0, 0.0, x1, h)), body)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x0 + 0.8, 0.0, x0 + 1.8, h)), light, 0.7)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x1 - 1.2, 0.0, x1, h)), dark, 0.7)
            for y in (off + 4.0, off + 20.0):
                tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, x0 - 0.3, y, x1 + 0.3, y + 1.4)), dark)
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(1.6, y), (14.4, y + 2.0)], 0.9) for y in (13.0, 15.0)]), (206, 180, 128))
        return tile.publish()
    # Timber: a squared post with its grain, and an iron strap with two bolts.
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.5, 0.0, 14.5, h)), body)
    grain = tile.noise(5, 2, 3)
    tile.put(np.clip((grain - 0.5) * 2.5, 0.0, 1.0) * tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.5, 0.0, 14.5, h)), dark, 0.45)
    tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x, 0.0), (x + 0.4, h)], 0.35) for x in (4.5, 7.8, 11.2)]), dark, 0.5)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.5, 0.0, 2.6, h)), light, 0.6)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 13.2, 0.0, 14.5, h)), dark, 0.8)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 1.0, 22.0, 15.0, 25.0)), (70, 66, 64))
    tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, 23.5, 0.8) for x in (4.5, 11.5)]), (150, 146, 140))
    return tile.publish()


def structure_beam(theme_key: str) -> Image.Image:
    skin = _skin(theme_key)
    build = structure_build(skin)
    body, light, dark = _structure_colours(skin)
    tile = Tile(STRUCTURE_SPAN, True, False, theme_key, "structure_beam")
    w, h = STRUCTURE_SPAN
    if build == "void":
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 2.0, w, 14.0)), skin.cap_colour)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 3.2, w, 12.8)), skin.dark)
        return tile.publish()
    if build == "steel":
        # A girder: two chords and a lattice between them.
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x, 4.0), (x + 8.0, 12.0)], 1.4) for x in (0.0, 16.0, -16.0)]
                           + [_line(p, dx, dy, [(x + 8.0, 4.0), (x + 16.0, 12.0)], 0.0) for x in ()]), dark)
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x, 12.0), (x + 8.0, 4.0)], 1.4) for x in (8.0, 24.0, -8.0)]), dark)
        for y0, y1 in ((1.5, 4.5), (11.5, 14.5)):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y1)), body)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y0 + 0.8)), light)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y1 - 0.7, w, y1)), dark, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x, y, 0.6) for x in (0.0, 8.0, 16.0, 24.0, 32.0) for y in (3.0, 13.0)]), light)
        return tile.publish()
    if build == "stone":
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 1.0, w, 15.0)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 1.0, w, 2.4)), light, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 13.4, w, 15.0)), dark, 0.8)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 1.0, 1.2, 15.0)), dark)
        return tile.publish()
    if build == "cane":
        for y0, y1 in ((2.0, 7.0), (9.0, 14.0)):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y1)), body)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0 + 0.6, w, y0 + 1.6)), light, 0.7)
            tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x, y0 - 0.3, x + 1.4, y1 + 0.3) for x in (6.0, 22.0)]), dark)
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x, 1.5), (x + 2.0, 14.5)], 0.9) for x in (14.0, 30.0)]), (206, 180, 128))
        return tile.publish()
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 2.0, w, 14.0)), body)
    grain = tile.noise(2, 5, 3)
    tile.put(np.clip((grain - 0.5) * 2.5, 0.0, 1.0) * tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 2.0, w, 14.0)), dark, 0.45)
    tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(0.0, y), (w, y + 0.3)], 0.35) for y in (5.5, 8.6, 11.2)]), dark, 0.5)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 2.0, w, 3.1)), light, 0.6)
    tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 12.8, w, 14.0)), dark, 0.8)
    tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, 16.0, 8.0, 1.1)), (70, 66, 64))
    tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, 15.8, 7.8, 0.5)), (150, 146, 140))
    return tile.publish()


def structure_rail(theme_key: str) -> Image.Image:
    skin = _skin(theme_key)
    build = structure_build(skin)
    body, light, dark = _structure_colours(skin)
    tile = Tile(STRUCTURE_SPAN, True, False, theme_key, "structure_rail")
    w, h = STRUCTURE_SPAN
    if build == "void":
        tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, 0.0, 1.0, w, 4.0)] + [_box(p, dx, dy, x - 1.2, 1.0, x + 1.2, h) for x in (8.0, 24.0)]), skin.cap_colour)
        tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, 0.0, 2.0, w, 3.0)] + [_box(p, dx, dy, x - 0.4, 2.0, x + 0.4, h) for x in (8.0, 24.0)]), skin.dark)
        return tile.publish()
    if build == "steel":
        # Two pipe rails on a stanchion each 32 units, and a toe plate.
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 14.8, 1.0, 17.2, h)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 14.8, 1.0, 15.5, h)), light)
        for y0, y1 in ((1.0, 3.6), (7.5, 9.5)):
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y1)), body)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y0 + 0.7)), light)
            tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y1 - 0.6, w, y1)), dark, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 13.0, w, h)), dark)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 13.0, w, 13.7)), body)
        return tile.publish()
    if build == "stone":
        # A balustrade: a coping, a row of balusters, a plinth.
        def baluster(p, dx, dy, x):
            _poly(p, dx, dy, [(x - 1.6, 4.0), (x + 1.6, 4.0), (x + 1.0, 6.5), (x + 2.2, 10.0), (x + 1.4, 13.0),
                              (x - 1.4, 13.0), (x - 2.2, 10.0), (x - 1.0, 6.5)])
        tile.put(tile.mask(lambda p, dx, dy: [baluster(p, dx, dy, x) for x in (4.0, 12.0, 20.0, 28.0)]), body)
        tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x + 0.8, 4.0, x + 2.2, 13.0) for x in (4.0, 12.0, 20.0, 28.0)]), dark, 0.6)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 0.5, w, 4.0)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 0.5, w, 1.4)), light)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 13.0, w, h)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 13.0, w, 13.8)), light, 0.6)
        return tile.publish()
    if build == "cane":
        tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x - 1.0, 1.0, x + 1.0, h) for x in (4.0, 20.0)]), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 1.0, w, 3.6)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, 1.4, w, 2.2)), light, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x, 0.7, x + 1.2, 3.9) for x in (10.0, 26.0)]), dark)
        tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, [(x - 1.4, 1.0), (x + 1.4, 3.6)], 0.8) for x in (4.0, 20.0)]), (206, 180, 128))
        return tile.publish()
    # Timber: a handrail on square balusters, and a bottom rail.
    tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x - 0.9, 3.0, x + 0.9, 13.0) for x in (4.0, 12.0, 20.0, 28.0)]), body)
    tile.put(tile.mask(lambda p, dx, dy: [_box(p, dx, dy, x + 0.3, 3.0, x + 0.9, 13.0) for x in (4.0, 12.0, 20.0, 28.0)]), dark, 0.7)
    for y0, y1 in ((0.5, 3.5), (12.5, h)):
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y1)), body)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y0, w, y0 + 0.8)), light, 0.7)
        tile.put(tile.mask(lambda p, dx, dy: _box(p, dx, dy, 0.0, y1 - 0.7, w, y1)), dark, 0.7)
    return tile.publish()
