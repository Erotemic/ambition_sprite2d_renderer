"""Draw the doors, welcome alcove, and upper landing of the Narthex."""

from ._noodly_detail import arch_courses, lantern_body, noodle_band
from ._district_props import Piece, targets
from ._town_kit import box

STONE = (109, 80, 81)
SHADOW = (60, 43, 54)
GROUT = (86, 64, 73)
BRONZE = (167, 112, 73)
GOLD = (219, 170, 101)
CREAM = (248, 220, 165)
VIOLET = (187, 163, 218)
PESTO = (157, 192, 117)
FLOOR = 480


def door_frame(c, x, color):
    """Dress the existing door surround and retain its route emblem plate."""
    c.put(c.mask(lambda p: p.arch(x - 39, 347, x + 39, FLOOR)), STONE)
    c.put(c.mask(lambda p: p.arch(x - 32, 357, x + 32, FLOOR)), SHADOW)
    arch_courses(c, x-39, 347, x+39, FLOOR, 9, STONE, GROUT, BRONZE)
    c.put(c.mask(lambda p: (p.rect(x-39,383,x-29,388),p.rect(x+29,383,x+39,388),p.rect(x-39,470,x-29,476),p.rect(x+29,470,x+39,476))), BRONZE)
    c.put(c.mask(box(x - 39, 476, x + 39, FLOOR)), BRONZE)
    c.put(c.mask(box(x - 20, 326, x + 20, 353)), BRONZE)
    c.put(c.mask(box(x - 17, 330, x + 17, 351)), SHADOW)
    c.put(c.mask(box(x - 21, 326, x + 21, 329)), color)
    c.put(c.mask(lambda p: [p.ellipse(x+d,350,1.2) for d in (-16,16)]), GOLD)


def doors(c):
    door_frame(c, 56, VIOLET)
    c.put(c.mask(lambda p: p.ring(56, 340, 7, 2)), VIOLET)
    c.put(c.mask(lambda p: (p.ellipse(46, 340, 1.4), p.ellipse(66, 340, 1.4))), VIOLET)
    door_frame(c, 224, GOLD)
    c.put(c.mask(lambda p: p.line([(213, 346), (219, 346), (219, 342), (225, 342),
                                  (225, 337), (231, 337), (231, 333), (235, 333)], 2)), GOLD)


def welcome(c):
    """Draw the welcome alcove and its lamp."""
    c.put(c.mask(lambda p: p.arch(414, 312, 592, FLOOR)), STONE)
    inside = c.mask(lambda p: p.arch(426, 325, 580, FLOOR))
    c.paint(inside, c.ramp([(325, (124, 85, 75)), (392, (91, 66, 71)), (FLOOR, SHADOW)]))
    c.put(c.mask(box(414, 473, 592, FLOOR)), GROUT)
    c.put(c.mask(box(501, 318, 505, 340)), BRONZE)
    c.put(c.mask(box(493, 338, 513, 352)), BRONZE)
    c.put(c.mask(box(497, 340, 509, 349)), CREAM)
    arch_courses(c,414,312,592,FLOOR,12,STONE,GROUT,BRONZE)
    # A carved border and shallow wall panel behind the lamp; no new platforms.
    c.put(inside * c.mask(lambda p: [p.rect(429,y,577,y+1.5) for y in (378,405,432,460)]), GROUT,.65)
    c.put(inside * c.mask(lambda p: [p.rect(x,y,x+1.5,y+27) for j,y in enumerate((378,405,432)) for x in range(445+(j%2)*18,578,36)]), GROUT,.58)
    c.put(c.mask(lambda p: (p.rect(426,456,580,459),p.rect(426,465,580,468))), BRONZE)
    noodle_band(c,432,574,462,2,24,GOLD,1.5)
    lantern_body(c,503,336,24,22,SHADOW,BRONZE,CREAM)


def ledge(c, left, right, top):
    """Draw the lip at the top of a one-way ledge."""
    for x in (left + 14, right - 14):
        c.put(c.mask(lambda p: p.line([(x - 8, top + 9), (x, top + 23),
                                      (x + 8, top + 9)], 3)), GROUT)
    c.put(c.mask(box(left, top, right, top + 4)), GOLD)
    c.put(c.mask(box(left, top + 4, right, top + 12)), STONE)
    c.put(c.mask(lambda p: [p.ellipse(x, top + 8, 1.4)
                            for x in range(left + 9, right - 7, 19)]), GOLD)
    c.put(c.mask(box(left,top+10,right,top+12)), GROUT)
    c.put(c.mask(lambda p: [p.poly([(x-8,top+12),(x+8,top+12),(x+3,top+22),(x-3,top+22)]) for x in (left+14,right-14)]), BRONZE)
    c.put(c.mask(lambda p: [p.ellipse(x,top+15,1.5) for x in (left+14,right-14)]), GOLD)


def alms(c):
    """Draw a room behind the Pesto seal."""
    c.put(c.mask(box(592, 44, 944, 240)), STONE)
    c.put(c.mask(box(603, 55, 944, 240)), SHADOW)
    c.put(c.mask(box(602, 225, 944, 240)), GROUT)
    for x in (626, 914):
        c.put(c.mask(box(x - 3, 55, x + 3, 169)), GROUT)
        c.put(c.mask(box(x - 11, 151, x + 11, 173)), BRONZE)
        c.put(c.mask(box(x - 7, 154, x + 7, 169)), PESTO)
    c.put(c.mask(box(708, 104, 768, 107)), BRONZE)
    c.put(c.mask(lambda p: p.ring(738, 126, 12, 3)), PESTO)
    # Recessed decorative panels preserve the label and heart pickup areas.
    c.put(c.mask(lambda p: [p.rect(605,y,942,y+2) for y in (91,137,183,223)]), GROUT)
    c.put(c.mask(lambda p: [p.rect(x,y,x+2,y+43) for j,y in enumerate((92,139,184)) for x in range(606+(j%2)*25,941,50)]), GROUT,.68)
    c.put(c.mask(lambda p: [p.arch(x-28,98,x+28,183) for x in (626,914)]), STONE)
    c.put(c.mask(lambda p: [p.arch(x-22,104,x+22,181) for x in (626,914)]), SHADOW)
    for x in (626,914):
        c.put(c.mask(box(x-2,105,x+2,152)), BRONZE)
        lantern_body(c,x,151,24,26,SHADOW,BRONZE,PESTO)
    c.put(c.mask(lambda p: (p.rect(699,97,777,153),p.rect(703,101,773,149,0))), BRONZE)
    c.put(c.mask(lambda p:p.ring(738,126,20,2)), GOLD)
    # Basil-leaf relief, centred in the alms emblem rather than replacing it.
    c.put(c.mask(lambda p:p.poly([(727,132),(729,120),(737,115),(750,117),(747,128),(739,136)])), PESTO)
    c.put(c.mask(lambda p:p.line([(727,135),(743,120)],1.5)), SHADOW)
    c.put(c.mask(lambda p:[p.rect(x,228,x+9,235) for x in range(610,934,22)]), BRONZE,.65)


def narthex(c, kit):
    doors(c)
    welcome(c)
    alms(c)
    ledge(c, 272, 368, 416)
    ledge(c, 320, 400, 352)
    ledge(c, 368, 528, 304)


PIECES = {"noodly_narthex_fixtures": Piece.foreground((16, 44, 944, FLOOR), narthex)}
TARGETS = targets(PIECES, {"accent": GOLD})
