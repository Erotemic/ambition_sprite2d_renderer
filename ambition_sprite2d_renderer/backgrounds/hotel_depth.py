"""Draw the hotel exterior, galleries and room scenery."""

import math

import numpy as np
from PIL import Image

from . import math_cards
from ._scenery_canvas import SceneryCanvas
from .math_cards import _arch


def square_sky(art):
    """Set the ridge behind the hotel and leave the next card for its spire."""
    return art.over(math_cards.math_clear_sky(art), math_cards.math_polyhedral_ridges(art))


def square_spire(art):
    """Stack the gallery turns and shade them for the far court."""
    from ..targets.props._district_props import draw
    from ..targets.props.math_hotel_exterior import PAL, PIECES, PITCH

    name = "math_hotel_helix"
    tile = draw(name, PIECES[name], PAL)
    cap = draw(name + "_fade", PIECES[name + "_fade"], PAL)
    step, count = PITCH * 2, 13
    stack = Image.new("RGBA", (tile.width, step * (count - 1) + tile.height))
    for i in range(count - 1, 0, -1):
        stack.alpha_composite(tile, (0, i * step))
    stack.alpha_composite(cap)
    pixels = np.array(stack, dtype=np.float32)
    rgb = pixels[:, :, :3]
    value = (rgb @ np.array([.22, .68, .10])) / 255
    masonry = np.array([52, 72, 89]) + value[:, :, None] * [132, 132, 117]
    copper = np.array([43, 70, 79]) + value[:, :, None] * [111, 123, 113]
    warm = np.array([73, 72, 70]) + value[:, :, None] * [159, 136, 99]
    wall = (rgb[:, :, 1] > rgb[:, :, 0] + 9)[:, :, None]
    lit = (rgb[:, :, 0] > rgb[:, :, 1] + 12)[:, :, None]
    pixels[:, :, :3] = np.where(wall, copper, np.where(lit, warm, masonry))
    layer = Image.fromarray(pixels.clip(0, 255).astype(np.uint8))
    rendered = np.array(layer.resize((art.n, art.n), Image.Resampling.LANCZOS), dtype=np.float32)
    rendered[:, :, 3] /= 255
    return rendered


def tower(c, x, y, w, foot, wall, trim, shadow, lit, seed):
    c.rect(x, y, x + w, foot, wall)
    c.rect(x + w * .72, y, x + w, foot, shadow)
    c.rect(x - .009, y, x + w + .009, y + .011, trim)
    c.rect(x + .016, y - .016, x + w - .016, y, wall)
    columns = max(2, round(w / .024))
    for row, yy in enumerate(frange(y + .022, foot - .016, .037)):
        c.rect(x, yy - .010, x + w, yy - .007, trim)
        for col in range(columns):
            xx = x + w * (col + .5) / columns
            glass = lit if (row * 7 + col * 13 + seed) % 11 < 5 else shadow
            _arch(c, xx, yy, .013, yy + .019, glass)
            c.rect(xx - .007, yy + .018, xx + .007, yy + .021, trim)


def frange(start, stop, step):
    return (start + i * step for i in range(max(0, math.ceil((stop - start) / step))))


def town_at_dusk(art):
    sky = art.opaque(art.ramp([(0., (19, 30, 57)), (.31, (45, 58, 90)),
                               (.56, (133, 100, 122)), (.72, (191, 132, 126)),
                               (1., (38, 44, 69))]))
    c = SceneryCanvas(art)
    c.oval(.60, .25, .073, .073, (147, 125, 135, 100))
    c.oval(.60, .25, .032, .032, (247, 224, 182))
    for i in range(28):
        x = .04 + ((i * 73) % 91) * .0101
        y = .07 + ((i * 29) % 25) * .012
        c.oval(x, y, .0008 + (i % 4) * .0004, .0014, (209, 203, 202))
    for i, y in enumerate((.53, .45, .50, .39, .52, .44, .49, .36, .50, .46)):
        tower(c, i*.1, y, .103, .81, (75, 76, 103), (103, 98, 122), (57, 62, 91),
              (179, 141, 121), seed=i*17)
    layer = art.over(sky, c.layer())
    art.grain(layer, "evening over the hotel", .55)
    return layer


def city_overlook(art, sky, wall, trim, shadow, windows, moon):
    c = SceneryCanvas(art)
    c.oval(.65, .30, .070, .070, (*moon, 58))
    c.oval(.65, .30, .025, .025, moon)
    for i, y in enumerate((.42, .53, .48, .39, .46, .51, .38, .51, .43, .50, .44)):
        tower(c, i*.095, y, .098, .84, wall, trim, shadow, windows, seed=i*11)
    layer = art.over(art.opaque(art.ramp(sky)), c.layer())
    art.grain(layer, "hotel city overlook", .55)
    return layer


def corridor_dawn(art):
    return city_overlook(art, [(0, (77, 88, 127)), (.43, (195, 132, 127)), (.75, (230, 169, 117)),
                               (1, (64, 63, 90))], (108, 75, 89), (156, 103, 99),
                         (74, 55, 79), (224, 169, 113), (251, 221, 166))


def corridor_moonlight(art):
    return city_overlook(art, [(0, (13, 28, 53)), (.48, (42, 78, 107)), (.75, (94, 132, 142)),
                               (1, (30, 47, 82))], (57, 91, 111), (104, 135, 145),
                         (36, 61, 83), (187, 184, 138), (196, 225, 223))


def hotel_arcades(art):
    c = SceneryCanvas(art)
    for i, (x, y, w) in enumerate(((.02, .37, .21), (.24, .45, .17), (.44, .28, .19),
                                    (.66, .40, .13), (.81, .33, .18))):
        tower(c, x, y, w, .89, (102, 77, 81), (132, 104, 98), (68, 57, 76),
              (225, 171, 109), seed=i * 7)
        c.rect(x - .007, y + .009, x + w + .007, y + .016, (171, 132, 104))
    # A bridge joins the wings. The holes show the far buildings.
    c.rect(.10, .665, .90, .746, (82, 60, 72))
    for x in frange(.13, .90, .057):
        _arch(c, x, .689, .042, .747, (0, 0, 0, 0))
        c.rect(x - .024, .680, x + .024, .684, (160, 115, 97))
    c.rail(.670, .012, (147, 109, 96), (198, 157, 111), (57, 45, 63))
    layer = c.layer()
    art.grain(layer, "hotel courtyard wings", .5)
    return layer


def corridor_gallery_wall(art, stone, lit, shade, opening, *, pitch, planters=False):
    """Draw the gallery across the courtyard with holes between bays."""
    c = SceneryCanvas(art)
    c.rect(0, .38, 1, .65, stone)
    for x in frange(.015, 1.05, pitch):
        _arch(c, x, .407, pitch - .017, .647, lit)
        _arch(c, x + .003, .424, pitch - .031, .648, shade)
        _arch(c, x + .004, .443, pitch - .043, .648, (0, 0, 0, 0))
        pier = x - pitch / 2
        c.rect(pier + .004, .504, pier + .009, .636, lit)
        c.oval(pier, .544, .0038, .008, opening)
        if planters:
            c.oval(x - .007, .621, .012, .027, (53, 107, 89))
            c.oval(x + .006, .624, .014, .019, (79, 126, 90))
            c.rect(x - .012, .632, x + .014, .648, (132, 93, 70))
    c.rail(.379, .023, stone, lit, shade)
    c.rail(.635, .038, stone, lit, shade)
    layer = c.layer()
    art.grain(layer, "hotel court gallery", .45)
    return layer


def corridor_gallery(art):
    return corridor_gallery_wall(art, (100, 72, 74), (177, 129, 101), (56, 43, 62),
                                 (247, 197, 126), pitch=.087)


def corridor_colonnade(art):
    return corridor_gallery_wall(art, (86, 106, 113), (153, 173, 167), (47, 66, 83),
                                 (223, 235, 176), pitch=.069)


def corridor_conservatory(art):
    return corridor_gallery_wall(art, (65, 97, 86), (109, 149, 114), (36, 62, 62),
                                 (244, 197, 129), pitch=.112, planters=True)


def corridor_rail(art, iron, shade, brass, glint, *, circles):
    """Draw the rail at the cutaway edge of the corridor."""
    c = SceneryCanvas(art)
    left, right, top, bottom = .024, .78, .19, .70
    for x in frange(left + .017, right - .017, .025):
        c.line([(x, top), (x, bottom)], shade, .0043)
        c.line([(x - .001, top), (x - .001, bottom)], iron, .0016)
        if circles:
            c.oval(x, .43, .008, .077, brass)
            c.oval(x, .43, .006, .061, (0, 0, 0, 0))
        else:
            diamond = [(x, .31), (x + .008, .43), (x, .55), (x - .008, .43), (x, .31)]
            c.line(diamond, iron, .0035)
            c.line(diamond[2:], brass, .0016)
    c.rect(left, .64, right, bottom, shade)
    c.rect(left, .64, right, .66, brass)
    c.rect(left, top, right, .243, shade)
    c.rect(left, top, right, .224, brass)
    c.rect(left, top, right, .204, glint)
    for i in range(6):
        x = left + (right - left) * i / 5
        c.rect(x - .005, .15, x + .005, .78, iron)
        c.rect(x - .005, .20, x - .002, .72, brass)
        c.rect(x - .008, .70, x + .008, .78, shade)
        c.oval(x, .145, .006, .047, brass)
        c.oval(x - .0015, .127, .0024, .016, glint)
    return c.layer()


def corridor_balustrade(art):
    return corridor_rail(art, (58, 48, 44), (24, 24, 31), (147, 99, 56), (215, 163, 96),
                         circles=False)


def corridor_verdigris(art):
    return corridor_rail(art, (40, 69, 67), (21, 33, 37), (90, 140, 119), (166, 193, 149),
                         circles=True)


def canopy(art, cloth, brass, middle, sides):
    c = SceneryCanvas(art)
    def hem(x):
        return middle + sides * (abs(2 * x - 1) ** 5) + .015 * abs(math.cos(x * math.tau))

    points = [(x / 64, hem(x / 64)) for x in range(65)]
    c.poly([(0, 0), (1, 0)] + points[::-1], cloth)
    for i, x in enumerate(frange(.007, 1., .012)):
        fold = tuple(min(255, max(0, channel + (i % 5 - 2) * 5)) for channel in cloth)
        c.line([(x, 0), (x, hem(x) - .003)], fold, .005)
    c.line([(x, y - .012) for x, y in points], tuple(channel // 2 for channel in brass), .004)
    c.line(points, brass, .004)
    for x in (.06, .94):
        y = hem(x)
        c.line([(x, y), (x, y + .058)], brass, .0024)
        c.oval(x, y + .06, .008, .014, brass)
        c.oval(x, y + .056, .004, .007, (236, 192, 142))
    return c.layer()


def reception_canopy(art):
    return canopy(art, (32, 53, 54), (171, 132, 82), .071, .18)


def theatre_loges(art):
    layer = art.opaque(art.ramp([(0, (29, 21, 40)), (.43, (98, 55, 75)), (.79, (36, 25, 40)), (1, (27, 16, 28))]))
    c = SceneryCanvas(art)
    for row in (.30, .49):
        for x in frange(.07, 1., .145):
            _arch(c, x, row, .108, row + .161, (148, 91, 67))
            _arch(c, x, row + .009, .092, row + .150, (47, 31, 49))
            for i in range(7):
                xx = x - .046 + i * .014
                c.rect(xx, row + .109, xx + .004, row + .151, (132, 91, 76))
            c.oval(x, row + .060, .017, .017, (221, 156, 106))
        c.rail(row + .156, .015, (105, 60, 60), (157, 100, 68), (56, 32, 45))
    return art.over(layer, c.layer())


def theatre_canopy(art):
    return canopy(art, (76, 26, 44), (156, 105, 69), .12, .27)


def spectral_distance(art):
    layer = art.opaque(art.ramp([(0., (14, 16, 36)), (.35, (43, 47, 75)),
                                 (.62, (68, 71, 104)), (.82, (34, 50, 70)), (1., (14, 26, 40))]))
    c = SceneryCanvas(art)
    for i in range(7):
        x = .055 + i * .137
        top = .21 + ((i * 11) % 7) * .035
        tower(c, x, top, .09, .87, (47, 55, 77), (92, 90, 112), (30, 39, 62),
              (96, 156, 154), seed=i * 12)
        if i % 2 == 0:
            c.line([(x, top + .04), (x + .044, top - .09), (x + .091, top + .04)], (99, 130, 136), .002)
            c.oval(x + .043, top - .095, .008, .008, (131, 180, 176))
    layer = art.over(layer, c.layer())
    art.grain(layer, "spectral city", .65)
    return layer


def spectral_arcade(art):
    c = SceneryCanvas(art)
    c.rect(0., .35, 1., .74, (53, 42, 69))
    for x in frange(.10, 1., .2):
        _arch(c, x, .388, .167, .725, (119, 110, 131))
        _arch(c, x, .405, .132, .725, (0, 0, 0, 0))
        c.rect(x - .097, .506, x - .088, .727, (76, 64, 92))
    c.rail(.719, .026, (55, 44, 66), (112, 88, 108), (32, 25, 46))
    return c.layer()


def spectral_canopy(art):
    return canopy(art, (30, 27, 50), (98, 126, 128), .045, .31)
