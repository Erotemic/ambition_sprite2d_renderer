"""Draw the offering stalls and the vault of the Noodly Reliquary."""

from __future__ import annotations

from ._noodly_detail import arch_courses, lantern_body, noodle_band
from ._district_props import Piece, targets
from ._town_kit import box, mix

TIMBER = (68, 45, 51)
WOOD = (115, 65, 53)
BRONZE = (169, 114, 67)
GOLD = (235, 177, 96)
IRON = (79, 76, 91)
CREAM = (248, 220, 172)
FLOOR = 608



def lantern(c, x, top):
    """An enclosed bronze shrine lantern on its original hook."""
    c.put(c.mask(box(x-1.5,top-11,x+1.5,top)),IRON)
    c.put(c.mask(lambda p:p.ring(x,top-2,3,1.5)),BRONZE)
    lantern_body(c,x,top,13,17,TIMBER,BRONZE,CREAM)
    c.light(c.mask(lambda p:p.ellipse(x,top+8,26,21),blur=11),GOLD,.42)


def reliquary(c, k):
    # The stalls, their hangers, beam and posts are the room's walks and
    # Structure cells; the lamps hang where they did.
    for x, y in ((407, 350), (968, 350), (680, 368)):
        lantern(c, x, y)

    for x in (321, 379):
        c.put(c.mask(box(x - 8, 567, x + 8, FLOOR)), WOOD)
        c.put(c.mask(box(x - 11, 566, x + 11, 571)), BRONZE)
        lantern(c, x, 549)
    c.put(c.mask(box(321, FLOOR - 3, 379, FLOOR)), BRONZE)

    arch = c.mask(box(1100, 426, 1236, FLOOR))
    c.put(arch * c.mask(lambda p: p.arch(1100, 426, 1236, FLOOR)), TIMBER)
    c.put(arch * c.mask(lambda p: p.arch(1110, 439, 1226, FLOOR)), (83, 74, 89))
    c.put(c.mask(lambda p: p.ellipse(1168, 503, 32)), mix(IRON, GOLD, 0.34))
    for dx, dy in ((0, -9), (-9, -2), (9, -2), (-5, 8), (5, 8)):
        c.put(c.mask(lambda p: p.ellipse(1168 + dx, 503 + dy, 2)), CREAM)
    c.put(c.mask(box(1148, 568, 1188, FLOOR)), WOOD)
    c.put(c.mask(box(1142, 566, 1194, 573)), BRONZE)
    for x in (1114, 1222):
        lantern(c, x, 531)
    # Vault surround, colander bas-relief and carved pedestal. The independent
    # key appears in front of the same clear recess below the relief.
    arch_courses(c,1100,426,1236,FLOOR,10,(118,92,78),TIMBER,BRONZE)
    c.put(c.mask(lambda p:p.ellipse(1168,503,31)),TIMBER)
    c.put(c.mask(lambda p:p.ellipse(1168,503,27)),mix(IRON,GOLD,.25))
    c.put(c.mask(lambda p:p.ring(1168,503,25,2.5)),GOLD)
    c.put(c.mask(lambda p:p.poly([(1149,496),(1187,496),(1181,510),(1175,514),(1161,514),(1155,510)])),IRON)
    c.put(c.mask(lambda p:p.poly([(1151,497),(1185,497),(1179,509),(1174,512),(1162,512),(1157,509)])), (171,169,157))
    c.put(c.mask(box(1145,494,1191,498)),CREAM)
    c.put(c.mask(lambda p:[p.ellipse(1168+dx,503+dy,1.5) for dx,dy in ((-10,-2),(0,-2),(10,-2),(-5,4),(5,4))]),TIMBER)
    c.put(c.mask(box(1160,512,1176,516)),BRONZE)
    c.put(c.mask(box(1150,575,1186,604)),TIMBER)
    c.put(c.mask(box(1155,578,1181,602)),WOOD)
    c.put(c.mask(box(1142,566,1194,571)),GOLD)
    c.put(c.mask(box(1148,604,1188,FLOOR)),BRONZE)
    noodle_band(c,1157,1179,590,2,12,BRONZE,1.6)
    # Trim the two existing side posts and give the offerings a plaque.
    c.put(c.mask(lambda p:[p.rect(x-5,573,x-2,604) for x in (321,379)]),BRONZE)
    c.put(c.mask(lambda p:[p.rect(x-10,604,x+10,608) for x in (321,379)]),BRONZE)
    c.put(c.mask(lambda p:[p.ellipse(x,569,1.5) for x in (321,379)]),GOLD)


PIECES = {"noodly_reliquary_fixtures": Piece.foreground((304, 280, 1240, FLOOR), reliquary)}
TARGETS = targets(PIECES, {"accent": CREAM})
