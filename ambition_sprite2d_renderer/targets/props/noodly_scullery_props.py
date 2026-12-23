"""Draw the Scullery counters, serving shelves, and pantry."""

from ._noodly_detail import arch_courses, noodle_band
from ._district_props import Piece, targets
from ._town_kit import box

STONE = (106, 77, 76)
SHADOW = (58, 42, 51)
GROUT = (89, 65, 67)
IRON = (76, 68, 73)
WOOD = (111, 65, 55)
COPPER = (180, 110, 64)
GOLD = (222, 176, 111)
CREAM = (245, 216, 157)
FLOOR = 608


def wall(c):
    # Recessed kitchen wall, tile panel and copper utensil rack.
    c.put(c.mask(box(324,176,1100,FLOOR)), STONE)
    c.paint(c.mask(box(336,188,1088,FLOOR)),c.ramp([(188,(112,80,77)),(360,(89,63,67)),(FLOOR,SHADOW)]))
    c.put(c.mask(lambda p:[p.rect(336,y,1088,y+1.5) for y in range(224,584,36)]), GROUT,.8)
    c.put(c.mask(lambda p:[p.rect(x,y,x+1.5,y+36) for y in range(224,584,36) for x in range(352+(y//36%2)*30,1088,60)]), GROUT,.7)
    c.put(c.mask(box(324,176,1100,183)), COPPER)
    c.put(c.mask(box(324,597,1100,FLOOR)), GROUT)
    # Ceramic tiles above the worktop, with a narrow pasta border.
    c.put(c.mask(box(610,270,830,357)), IRON)
    c.put(c.mask(box(614,274,826,353)), (158,115,91))
    c.put(c.mask(lambda p:[p.rect(x,y,x+1.4,y+20) for y in range(275,352,20) for x in range(614,826,22)]), WOOD,.8)
    c.put(c.mask(lambda p:[p.rect(614,y,826,y+1.4) for y in range(275,352,20)]), WOOD,.8)
    c.put(c.mask(box(614,274,826,278)), GOLD)
    noodle_band(c,616,824,348,2,22,CREAM,1.6)
    # Rack, skillet, ladle, colander and slotted turner.
    c.put(c.mask(box(618,269,818,276)), IRON)
    c.put(c.mask(box(619,269,817,271)), GOLD)
    c.put(c.mask(lambda p:[p.ellipse(x,273,3) for x in (623,813)]), COPPER)
    c.put(c.mask(lambda p:[p.line([(x,274),(x,280),(x-3,283),(x,285),(x,298)],2) for x in (642,689,737,787)]), IRON)
    c.put(c.mask(lambda p:(p.ellipse(642,314,14,17),p.ellipse(689,322,9,12),p.poly([(722,307),(752,307),(747,326),(727,326)]),p.rect(778,305,796,328))), IRON)
    c.put(c.mask(lambda p:(p.ellipse(642,314,11,14),p.ellipse(689,322,6,9),p.poly([(725,309),(749,309),(744,323),(730,323)]),p.rect(780,307,794,326))), COPPER)
    c.put(c.mask(lambda p:(p.ring(642,314,9,1.5),p.line([(684,317),(688,314)],2),p.rect(722,306,752,309))), GOLD)
    c.put(c.mask(lambda p:([p.ellipse(x,314,1.6) for x in (732,737,742)],[p.ellipse(x,320,1.5) for x in (734,740)],[p.rect(x,311,x+2,323) for x in (782,787,792)])), SHADOW)
    # Framed culinary panels at either side of the utensil rack.
    for x in (446,992):
        c.put(c.mask(lambda p:p.arch(x-51,260,x+51,347)), IRON)
        c.put(c.mask(lambda p:p.arch(x-45,266,x+45,343)), WOOD)
        c.put(c.mask(lambda p:p.arch(x-38,273,x+38,337)), (117,103,81))
        c.put(c.mask(lambda p:p.poly([(x-24,315),(x+24,315),(x+16,330),(x-16,330)])), IRON)
        c.put(c.mask(lambda p:p.poly([(x-21,316),(x+21,316),(x+14,327),(x-14,327)])), CREAM)
        c.put(c.mask(lambda p:[p.line([(x+i,314),(x+i-4,305),(x+i+2,297),(x+i-3,290)],2.5) for i in (-12,0,12)]), GOLD)


def counter(c, left, right, top, *, legs=False):
    """Mark a one-way surface with a copper edge at its top."""
    for x in (left + 14, right - 14):
        if legs:
            c.put(c.mask(box(x - 4, top + 6, x + 4, FLOOR)), WOOD)
        else:
            c.put(c.mask(lambda p: p.line([(x - 10, top + 10), (x, top + 28),
                                          (x + 10, top + 10)], 4)), IRON)
    c.put(c.mask(box(left, top, right, top + 4)), GOLD)
    c.put(c.mask(box(left, top + 4, right, top + 11)), WOOD)
    c.put(c.mask(lambda p: [p.ellipse(x, top + 7, 1.5)
                            for x in range(left + 10, right - 6, 22)]), COPPER)
    # Thick moulded edge and supported joinery at the existing walk top.
    if legs:
        c.put(c.mask(lambda p:[p.rect(x-6,top+11,x+6,FLOOR) for x in (left+14,right-14)]), IRON)
        c.put(c.mask(lambda p:[p.rect(x-3,top+11,x+1,FLOOR-2) for x in (left+14,right-14)]), WOOD)
        c.put(c.mask(box(left+14,FLOOR-14,right-14,FLOOR-9)), WOOD)
    else:
        c.put(c.mask(lambda p:[p.poly([(x-11,top+10),(x+11,top+10),(x+4,top+28),(x-4,top+28)]) for x in (left+14,right-14)]), IRON)
        c.put(c.mask(lambda p:[p.line([(x-7,top+12),(x,top+24),(x+7,top+12)],2) for x in (left+14,right-14)]), COPPER)
    c.put(c.mask(box(left,top+9,right,top+11)), IRON)
    c.put(c.mask(box(left,top,right,top+2)), CREAM)


def stores(c):
    """Draw the larder and the lit recess of the Marinara Key."""
    for top, bottom in ((208, 352), (426, FLOOR)):
        c.put(c.mask(box(1152, top, 1392, bottom)), STONE)
        c.put(c.mask(box(1156, top + 8, 1388, bottom)), SHADOW)
    for x in (1191, 1299):
        c.put(c.mask(box(x, 237, x + 58, 241)), WOOD)
        c.put(c.mask(lambda p: (p.ellipse(x + 13, 226, 7, 11),
                                p.ellipse(x + 33, 228, 6, 9))), COPPER)
    c.put(c.mask(lambda p: p.arch(1204, 467, 1336, FLOOR)), WOOD)
    c.put(c.mask(lambda p: p.arch(1214, 477, 1326, FLOOR)), STONE)
    c.put(c.mask(box(1223, 476, 1317, 482)), COPPER)
    c.put(c.mask(box(1259, 483, 1281, 489)), CREAM)
    c.put(c.mask(box(1204, 597, 1336, FLOOR)), COPPER)
    # Larder cabinet: paneled backing and copper-edged shelves. The reward
    # coordinates and passage through the pantry remain as before.
    c.put(c.mask(lambda p:[p.rect(1160,y,1384,y+1.5) for y in (252,274,296,318,340,450,472,494,516,538,560,582)]), GROUT,.75)
    c.put(c.mask(lambda p:[p.rect(x,216,x+4,348) for x in (1162,1269,1378)]), WOOD)
    for x in (1191,1299):
        c.put(c.mask(box(x,235,x+58,241)), WOOD)
        c.put(c.mask(box(x,235,x+58,237)), GOLD)
        for dx,dy,colour in ((12,14,(175,91,58)),(33,10,(122,147,89)),(47,7,(187,147,86))):
            c.put(c.mask(lambda p:p.ellipse(x+dx,235-dy/2,7,dy/2)), IRON)
            c.put(c.mask(lambda p:p.ellipse(x+dx,234-dy/2,5.5,max(3,dy/2-1))),colour)
            c.put(c.mask(box(x+dx-5,235-dy-2,x+dx+5,235-dy+1)), GOLD)
    arch_courses(c,1204,467,1336,FLOOR,10,WOOD,IRON,COPPER)
    c.put(c.mask(lambda p:(p.rect(1258,482,1282,492),p.rect(1261,484,1279,489,0))), IRON)
    c.put(c.mask(box(1261,484,1279,489)), CREAM)


def scullery(c, kit):
    wall(c)
    counter(c, 400, 480, 544, legs=True)
    counter(c, 480, 640, 480)
    counter(c, 640, 800, 368)
    counter(c, 800, 960, 480)
    counter(c, 976, 1072, 416)
    stores(c)


PIECES = {"noodly_scullery_fixtures": Piece.foreground((320, 176, 1392, FLOOR), scullery)}
TARGETS = targets(PIECES, {"accent": GOLD})
