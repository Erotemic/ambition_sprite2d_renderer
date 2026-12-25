"""Draw the broth paddies, the wheat and the grain lift of the Durum Terraces:
the upper fields' ledges are the room's walks, with Structure posts."""

from ._botanical_art import wheat_parts
from ._severable_art import draw_layers, layer_anchors
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

STONE = (111, 77, 70)
SHADE = (70, 49, 56)
WOOD = (131, 81, 49)
COPPER = (174, 111, 58)
GOLD = (227, 175, 88)
CREAM = (246, 213, 135)
STEM = (128, 108, 56)


def wheat(c, _, part=None):
    """Paint the shared botanical components or one complete component."""
    draw_layers(c, wheat_parts, part)


def paddy_post(c, _k):
    """A dressed stone at the edge of a paddy, with the broth's tide line."""
    c.put(c.mask(box(0, 0, 17, 57)), SHADE)
    c.put(c.mask(box(1, 4, 16, 57)), STONE)
    c.put(c.mask(box(1, 4, 4, 57)), mix(STONE, CREAM, .25))
    c.put(c.mask(lambda p: [p.rect(1, y, 16, y + 1.6) for y in (15, 28, 42)]), SHADE)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.4, y + h) for x, y, h in ((10, 16, 12), (6, 29, 13), (11, 43, 14))]), SHADE)
    c.put(c.mask(box(1, 10, 16, 12)), GOLD, .55)
    c.put(c.mask(box(0, 0, 17, 4)), GOLD)
    c.put(c.mask(box(0, 0, 17, 1.4)), CREAM)


def gantry(c, _k):
    """The rails of the grain lift, between the dry field and the upper landing."""
    # Cross braces on the far side, behind the car.
    c.put(c.mask(lambda p: [p.line([(858, y), (966, y + 88)], 3) for y in (690, 866)]), SHADE, .75)
    c.put(c.mask(lambda p: [p.line([(966, y), (858, y + 88)], 3) for y in (690, 866)]), SHADE, .75)
    for x in (855, 969):
        c.put(c.mask(box(x - 5, 557, x + 5, 1088)), SHADE)
        c.put(c.mask(box(x - 3, 560, x + 3, 1084)), WOOD)
        c.put(c.mask(box(x - 3, 560, x - 1.4, 1084)), mix(WOOD, CREAM, .35))
        c.put(c.mask(lambda p: [p.rect(x - .4, y, x + .4, y + 34) for y in range(580, 1060, 61)]), SHADE, .6)
        c.put(c.mask(box(x - 9, 1076, x + 9, 1088)), SHADE)
        c.put(c.mask(box(x - 8, 1077, x + 8, 1087)), STONE)
        c.put(c.mask(lambda p: [p.rect(x - 8, y, x + 8, y + 6) for y in (648, 690, 778, 866, 954)]), SHADE)
        c.put(c.mask(lambda p: [p.rect(x - 7, y + 1, x + 7, y + 5) for y in (648, 690, 778, 866, 954)]), COPPER)
    c.put(c.mask(box(845, 549, 979, 565)), SHADE)
    c.put(c.mask(box(847, 555, 977, 562)), WOOD)
    c.put(c.mask(box(849, 551, 975, 555)), GOLD)
    # The sheave, its hanger, and the rope down to the car.
    c.put(c.mask(box(909, 576, 915, 1068)), WOOD, 0.52)
    c.put(c.mask(lambda p: [p.line([(909.5, y + 7), (914.5, y)], 1.2) for y in range(590, 1056, 10)]), CREAM, .3)
    c.put(c.mask(box(908, 560, 916, 574)), SHADE)
    c.put(c.mask(lambda p: p.ellipse(912, 572, 12)), SHADE)
    c.put(c.mask(lambda p: p.ring(912, 572, 10.5, 3)), COPPER)
    c.put(c.mask(lambda p: p.ellipse(912, 572, 2.5)), GOLD)


def lift_sign(c, _k):
    """The board on the lift's rail: up."""
    c.put(c.mask(box(835, 1006, 874, 1042)), SHADE)
    c.put(c.mask(box(837, 1008, 872, 1040)), mix(WOOD, SHADE, .35))
    c.put(c.mask(box(837, 1008, 872, 1010)), GOLD)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.2) for x in (840, 869) for y in (1013, 1037)]), GOLD)
    c.put(c.mask(lambda p: (p.line([(854.5, 1034), (854.5, 1016)], 3), p.line([(854.5, 1016), (847.5, 1023)], 3),
                            p.line([(854.5, 1016), (861.5, 1023)], 3))), CREAM)


def threshing_shed(c, _k):
    """The open shed of the threshing floor: a straw roof on a post."""
    THATCH, DEEP = (190, 139, 72), (126, 84, 50)
    c.put(c.mask(box(1737, 176, 1904, 256)), SHADE)
    wall = c.mask(box(1749, 182, 1904, 256))
    c.put(wall, (92, 60, 53))
    c.put(wall * c.mask(lambda p: [p.rect(x, 182, x + 1.6, 256) for x in range(1764, 1904, 15)]), SHADE)
    c.put(wall * c.mask(lambda p: [p.rect(x + 3, 182, x + 4, 256) for x in range(1764, 1904, 15)]), (112, 74, 60), .7)
    c.put(wall * c.mask(box(1749, 182, 1904, 194)), (40, 28, 36), .55)
    # A shelf with sheaves of the crop, and a sieve on its peg.
    c.put(c.mask(box(1814, 214, 1886, 218)), WOOD)
    c.put(c.mask(lambda p: [p.poly([(x, 214), (x - 5, 200), (x + 13, 200), (x + 8, 214)]) for x in (1822, 1842, 1862)]), GOLD)
    c.put(c.mask(lambda p: [p.line([(x + 4 + d * .3, 213), (x + 4 + d, 200)], .9) for x in (1822, 1842, 1862)
                            for d in (-6, -2, 2, 6)]), DEEP)
    c.put(c.mask(lambda p: [p.rect(x - .5, 207, x + 8.5, 209) for x in (1822, 1842, 1862)]), COPPER)
    c.put(c.mask(lambda p: p.ellipse(1850, 236, 13)), WOOD)
    c.put(c.mask(lambda p: p.ellipse(1850, 236, 10.5)), (60, 42, 44))
    c.put(c.mask(lambda p: p.ellipse(1850, 236, 10.5)) * c.mask(lambda p: (
        [p.rect(x, 224, x + .8, 248) for x in range(1841, 1862, 4)],
        [p.rect(1838, y, 1862, y + .8) for y in range(227, 248, 4)])), CREAM, .5)
    for x in (1743,):
        c.put(c.mask(box(x - 4, 178, x + 4, 256)), SHADE)
        c.put(c.mask(box(x - 2.8, 180, x + 2.8, 255)), WOOD)
        c.put(c.mask(box(x - 2.8, 180, x - 1.2, 255)), mix(WOOD, CREAM, .35))
    c.put(c.mask(lambda p: p.line([(1745, 200), (1764, 183)], 3.5)), WOOD)
    # The straw roof, in three courses, each with a ragged lower edge.
    outline = [(1718, 184), (1762, 138), (1904, 138), (1904, 184)]
    roof = c.mask(lambda p: p.poly(outline))
    c.put(roof, DEEP)
    rng = c.rand("thatch")
    for n, y in enumerate((184, 168, 153)):
        left = 1718 + (184 - y) * 44 / 46
        teeth = [(left, y - 20)] + [(x, y - rng.uniform(1, 5)) for x in range(int(left), 1906, 4)] + [(1906, y - 20)]
        course = roof * c.mask(lambda p: p.poly(teeth))
        c.put(course, mix(THATCH, GOLD, n * .3))
        straws = [(x + rng.uniform(-1, 1), rng.uniform(5, 13)) for x in range(int(left) + 2, 1904, 5)]
        c.put(course * c.mask(lambda p: [p.line([(x, y - 3), (x + 1.5, y - 3 - h)], .9) for x, h in straws]), DEEP, .6)
        c.put(course * c.mask(lambda p: [p.line([(x + 2.4, y - 5), (x + 3.6, y - 5 - h * .7)], .8) for x, h in straws[::2]]), CREAM, .55)
    c.put(c.mask(lambda p: p.poly([(1757, 142), (1762, 134), (1904, 134), (1904, 142)])), DEEP)
    c.put(c.mask(box(1764, 135, 1904, 138)), THATCH)
    c.put(c.mask(lambda p: [p.line([(x, 141), (x + 4, 135)], 1.4) for x in range(1768, 1900, 14)]), COPPER)


def semolina_jar(c, _k):
    """A copper jar of semolina under a tied cloth."""
    c.put(c.mask(lambda p: p.ellipse(12, 19, 11.5, 14)), SHADE)
    body = c.mask(lambda p: p.ellipse(12, 19, 10, 12.6))
    c.put(body, COPPER)
    c.put(body * c.mask(lambda p: p.ellipse(17.5, 21, 7, 13)), scale(COPPER, .74))
    c.put(body * c.mask(lambda p: p.ellipse(7.5, 17, 2, 6.5)), CREAM, .55)
    c.put(body * c.mask(box(0, 20, 24, 22)), scale(COPPER, .6))
    c.put(c.mask(lambda p: p.poly([(5, 9), (3.5, 5), (8, 1.5), (16, 1.5), (20.5, 5), (19, 9)])), SHADE)
    c.put(c.mask(lambda p: p.poly([(6.2, 8), (5, 5.2), (8.5, 2.7), (15.5, 2.7), (19, 5.2), (17.8, 8)])), CREAM)
    c.put(c.mask(box(5, 7.2, 19, 9)), GOLD)
    c.put(c.mask(box(4, 31, 20, 33)), SHADE)


def grain_car(c, kit):
    c.put(c.mask(box(8, 12, 104, 16)), GOLD)
    c.put(c.mask(box(8, 16, 104, 26)), WOOD)
    c.put(c.mask(box(14, 26, 98, 34)), SHADE)
    for x in (17, 95):
        c.put(c.mask(box(x - 3, 10, x + 3, 31)), COPPER)
        c.put(c.mask(lambda p: p.ellipse(x, 20, 1.4)), CREAM)


PIECES = {
    "noodle_paddy_post": Piece((0, 0, 17, 57), paddy_post, px=2.0),
    "noodle_grain_lift_gantry": Piece.foreground((840, 544, 984, 1092), gantry),
    "noodle_grain_lift_sign": Piece((832, 1003, 880, 1045), lift_sign, px=2.5),
    "noodle_threshing_shed": Piece.foreground((1712, 130, 1904, 256), threshing_shed),
    "noodle_semolina_jar": Piece((0, 0, 24, 34), semolina_jar, px=2.5),
    "noodle_durum_wheat_patch": Piece((0, 0, 48, 46), wheat, px=2.0, sever_parts=4, sever_anchors=layer_anchors(wheat_parts)),
    "noodle_terraces_grain_car": Piece((0, 0, 112, 44), grain_car, px=2.0),
}
TARGETS = targets(PIECES, {"accent": GOLD})
