"""Draw the hotel exterior, galleries and room scenery."""

import math

from ._scenery_canvas import SceneryCanvas
from .math_cards import _arch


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
