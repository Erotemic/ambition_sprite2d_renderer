"""A second view of Hobford's country: open pastures above the valley.

The gate is a playable landmark, not an illustration on the horizon. This
view is composed independently of the lowland village, but uses the same
morning light and stone, grass and woodland materials.
"""
from __future__ import annotations

import numpy as np

from .artkit import Art, mix, scale
from .fantasy_landscape import LandscapeBrush, oak
from .parts import HORIZON, haze, solid


def _height_at(line, x):
    return float(line[min(len(line) - 1, max(0, int(x * len(line))))])


def _stone_wall(brush, rng, line, start, end, height, colour):
    """Dry stone wall following the pasture contour, with staggered courses."""
    def surface(x):
        return _height_at(line, x)

    dark = scale(colour, .73)
    light = mix(colour, (224, 214, 181), .31)
    xs = np.linspace(start, end, 45)
    brush.polygon([(x, surface(x) - height) for x in xs]
                  + [(x, surface(x) + height * .05) for x in xs[::-1]], dark)
    for row in range(3):
        x = start
        while x < end - .0001:
            width = min(end - x, height * rng.uniform(.38, .84))
            gap = min(width * .08, height * .04)
            left, right = x + gap, x + width - gap
            y0 = surface(left) - height * row / 3
            y1 = surface(right) - height * row / 3
            h = height / 3
            c = mix(colour, light, rng.uniform(.05, .78))
            brush.polygon([(left, y0 - h * .10), (left + width * .09, y0 - h * .92),
                           (right - width * .08, y1 - h), (right, y1 - h * .78),
                           (right, y1 - h * .10), (left + width * .10, y0)], c)
            brush.line([(left + width * .09, y0 - h * .92), (right - width * .08, y1 - h)],
                       height * .035, light)
            x += width


def far_pastures(art: Art, palette):
    """Open, sloping grazing land and a receding wooded valley."""
    air = palette['low']
    rng = art.rand('upland pastures')
    land, line = art.ridge('broad shoulder', HORIZON - .012, .065,
                           cells=1.9, octaves=3, sharp=.12)
    lower, low_line = art.ridge('rolling pasture', HORIZON + .066, .035,
                                cells=2.8, octaves=3, sharp=.15)
    layer = solid(art, land, mix((130, 162, 113), air, .38),
                  mix((106, 141, 93), air, .28), .51, .81, 'distant turf', .035)
    foreground = solid(art, lower, mix((159, 169, 104), air, .28),
                       mix((116, 137, 80), air, .20), .62, .88, 'pasture turf', .045)
    # Bands of heather and grass follow the slope, without subdividing the
    # entire horizon into the lowland's cultivated strip fields.
    brush = LandscapeBrush(art)
    for i in range(8):
        start = rng.uniform(-.06, .88)
        end = min(1.04, start + rng.uniform(.12, .34))
        depth = rng.uniform(.008, .080)
        xs = np.linspace(start, end, 20)
        crest = [(x, _height_at(low_line, x) + depth) for x in xs]
        edge = [(x, y + .008 + .012 * np.sin(np.pi * j / (len(xs)-1)))
                for j, (x, y) in enumerate(crest)]
        brush.polygon(crest + edge[::-1], mix((151, 140, 117), air, .35))
    # Exposed sedimentary ledges belong to the far hill, including their
    # darker fracture faces. Their horizontal bedding is broken by turf.
    crag = LandscapeBrush(art)
    for x, w, h in ((.22, .09, .038), (.30, .11, .055), (.40, .075, .030)):
        base = _height_at(line, x) + .061
        top = [(x-w,base-h*.40),(x-w*.60,base-h*.78),
               (x-w*.12,base-h*.97),(x+w*.40,base-h*.82),(x+w,base-h*.56)]
        toe = [(x+w,base-h*.12),(x+w*.38,base+h*.05),(x-w*.40,base),
               (x-w,base-h*.10)]
        stone = mix((126,132,120),air,.22)
        crag.polygon(top+toe, stone)
        crag.polygon(top+[(u+.003,v+h*.22) for u,v in top[::-1]],mix(stone,(194,194,167),.43))
        for frac in (.38,.69):
            points=[(u, v+(base-v)*frac) for u,v in top]
            crag.line(points,.0018,mix(stone,(88,112,104),.38))
        for u,v in top[1:4]:
            crag.line([(u,v+h*.19),(u-.005,base-h*.12)],.0014,mix(stone,(91,111,101),.43))
    crag.composite(layer,land,.98)
    # Some enclosed pasture lies on the visible face of the far hill. It
    # belongs to the same parallax plane as the crags and woodland.
    wall = LandscapeBrush(art)
    _stone_wall(wall, rng, line + .080, .05, .66, .012, mix((133,134,117),air,.24))
    wall.composite(layer,land,.91)
    # A line of low woodland on the far slope, not another village or gate.
    trees = LandscapeBrush(art)
    for i in range(9):
        x = .69 + i * .035 + rng.uniform(-.015, .015)
        y = _height_at(line, x) + .008
        h = rng.uniform(.040, .070)
        oak(trees, rng, x, y, h, h * .055,
            mix((116, 116, 96), air, .34), mix((95, 132, 81), air, .37), detail=0)
    trees.composite(layer)
    brush.composite(foreground, lower, .68)
    # A distant wall on the nearer slope remains part of that slope's plane.
    wall = LandscapeBrush(art)
    _stone_wall(wall, rng, low_line + .041, -.02, .69, .010, mix((139, 140, 119), air, .35))
    wall.composite(foreground, lower, .95)
    layer = art.over(layer, foreground)
    haze(art, layer, palette['mist'], .13)
    art.tint(layer, art.band(.70, .18, 1.4), palette['mist'], .19)
    return layer


def near_pasture(art: Art, palette):
    """A low bank, drystone field boundary and wind-bent thorn tree."""
    rng = art.rand('upland boundary')
    ground, line = art.ridge('grazed bank', .685, .026, cells=2.7, octaves=3)
    layer = solid(art, ground, (114, 130, 80), (67, 90, 57), .63, .88,
                  'upland grass', .05)
    brush = LandscapeBrush(art)
    for _ in range(32):
        x = rng.uniform(0., 1.)
        y = _height_at(line, x) + rng.uniform(.008, .055)
        w, h = rng.uniform(.006, .020), rng.uniform(.005, .016)
        c = mix((112, 115, 96), (163, 161, 130), rng.uniform(.1, .7))
        brush.polygon([(x-w, y), (x-w*.8, y-h*.7), (x+w*.1, y-h),
                       (x+w*.8, y-h*.6), (x+w, y), (x+w*.2, y+h*.12)], c)
        brush.polygon([(x-w*.8, y-h*.7), (x+w*.1, y-h), (x+w*.8, y-h*.6),
                       (x, y-h*.45)], mix(c, (195, 183, 147), .25))
    oak(brush, rng, .80, _height_at(line, .80)+.010, .24, .015,
        (105, 92, 70), (87, 116, 65))
    _stone_wall(brush, rng, line + .012, -.04, .66, .044, (131, 131, 107))
    for _ in range(70):
        x = rng.random()
        y = _height_at(line, x) + rng.uniform(.005, .045)
        h = rng.uniform(.005, .016)
        c = mix((73, 101, 60), (152, 153, 85), rng.uniform(.1, .62))
        brush.line([(x, y), (x-h*.22, y-h*.62), (x-h*.33, y-h)], .0013, c)
        brush.line([(x, y), (x+h*.24, y-h*.68)], .0012, c)
    brush.composite(layer)
    haze(art, layer, palette['low'], .09)
    art.tint(layer, art.band(.75, .13, 1.5), palette['low'], .16)
    return layer
