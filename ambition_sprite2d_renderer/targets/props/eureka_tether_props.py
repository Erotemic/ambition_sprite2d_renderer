"""The Eureka tether (gate address SCIENCE): the space elevator's ground
station and its cars.

Use the room dimensions in `eureka/make_specs.py`.

- `eureka_tether_hall`: a hall of steel and glass round the foot of the
  tether (the sky and the town through the glazing); the roof truss and the
  bearing ring the ribbon goes up through; the shaft's guide rails; the
  ribbon, anchored in the floor; stairs and galleries on girders; the
  operator's console; the departures board; the altimeter; the banners
  of the institute.
- `eureka_tether_car`: the car, a platform look (`platform_looks.ron`): its
  floor is the platform (span x 0..128 at y 0, in the car's own units), a
  glazed capsule round the rider, the clamp that rides the ribbon over and
  under it, a beacon.

Animations: ``idle``, 1 frame each, and more for the parts that move. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._toon_pen import oval, path
from ._town_kit import Canvas, S, box, mix, scale
from .math_town_interiors import letters
from .eureka_props import BRASS, GOLD, IRON, IRON_LIGHT, NAVY, PAL, RIBBON, SANDSTONE, SANDSTONE_DARK, Batch, edge_line, panels

W, FLOOR, ROOF = 1600, 1344, 48
SHAFT = (960, 1088)
GALLERIES = ((16, 904, 1024), (1144, 1584, 1024))
STEPS = ((464, 576, 1280), (416, 528, 1216), (352, 464, 1152), (288, 400, 1088),
         (1120, 1232, 1280), (1184, 1296, 1216), (1248, 1360, 1152), (1312, 1424, 1088))
WEST_DOOR_TOP = 1248
CONSOLE_X = 720
TETHER = (1016, 1032)
STEEL = (88, 96, 110)
GLASS = (176, 210, 236)
HAZARD = (232, 186, 52)
AMBER = (255, 180, 70)
GREEN = (110, 230, 140)
SCREEN = (16, 30, 34)

#: The car, in its own units: its floor (the platform's top) at y 0 over x
#: 0..128 (`CAR_W`), drawn in the frame below. `platform_looks.ron` states
#: these in frame pixels: px 2, frame (-24, -150)..(152, 40).
CAR_FRAME = (-24, -150, 152, 40)
CAR_SPAN = (0, 128)


def hazard(c, x0, y0, x1, y1, step=12):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, HAZARD)
    stripes = ((np.floor((c.x - c.y) / step) % 2) == 0).astype(np.float32)
    c.put(m * stripes, (30, 30, 34))


def ribbon(c, x0, x1, y0, y1):
    """The tether's ribbon: dark composite, a lit edge, gauge marks."""
    c.put(c.mask(box(x0, y0, x1, y1)), (58, 62, 74))
    c.put(c.mask(box(x0, y0, x0 + 2, y1)), (160, 170, 190))
    c.put(c.mask(lambda p: [p.rect(x0 + 3, y, x1 - 3, y + 2) for y in np.arange(y0 + 20, y1, 64)]), (120, 128, 146))


# Shared detailing for the two ends of the tether. The station and orbital
# terminal use the same manufacturer's modular hardware. All measurements
# remain in room coordinates; the detail window is only a paint optimization.
INK = (27, 37, 49)
ALLOY = (193, 205, 213)
ALLOY_SHADE = (78, 99, 118)
ENAMEL = (38, 71, 100)
CYAN = (111, 208, 224)


def detail_window(c, bounds, fn, *args):
    """Paint a clipped local window, preserving the paint beneath it."""
    x0, y0, x1, y1 = bounds
    x0, y0 = max(x0, c.o[0]), max(y0, c.o[1])
    x1, y1 = min(x1, c.o[0] + c.W/c.k), min(y1, c.o[1] + c.H/c.k)
    if x1 <= x0 or y1 <= y0:
        return
    tile = Canvas(c.tag, x1-x0, y1-y0, origin=(x0,y0), ppu=c.k/S)
    ix, iy = round((x0-c.o[0])*c.k), round((y0-c.o[1])*c.k)
    sl = (slice(iy,iy+tile.H), slice(ix,ix+tile.W))
    tile.rgb[:] = c.rgb[sl]
    tile.alpha[:] = c.alpha[sl]
    fn(tile, *args)
    c.rgb[sl] = tile.rgb
    c.alpha[sl] = tile.alpha


def rect(c, x0, y0, x1, y1, color, a=1.0):
    c.put(c.mask(box(x0,y0,x1,y1)), color, a)


def poly(c, points, color, a=1.0):
    c.put(c.mask(lambda p: p.poly(points)), color, a)


def line(c, points, width, color, a=1.0):
    c.put(c.mask(lambda p: p.line(points,width)), color, a)


def ellipse(c,x,y,rx,ry,color,a=1.0):
    c.put(c.mask(lambda p:p.ellipse(x,y,rx,ry)),color,a)


def fasteners(c, points, r=1.7):
    c.put(c.mask(lambda p:[p.ellipse(x,y,r) for x,y in points]), INK)
    c.put(c.mask(lambda p:[p.ellipse(x-.25,y-.45,r*.56) for x,y in points]), ALLOY)


def instrument_panel(c,left,top,right,bottom):
    """Recessed, bevel-edged instrument with a clear text area."""
    rect(c,left,top,right,bottom,INK)
    rect(c,left+1,top+1,right-1,bottom-1,ALLOY_SHADE)
    poly(c,[(left+1,top+1),(right-1,top+1),(right-6,top+6),(left+6,top+6)],ALLOY)
    poly(c,[(left+1,bottom-1),(left+6,bottom-6),(right-6,bottom-6),(right-1,bottom-1)],INK)
    rect(c,left+6,top+6,right-6,bottom-6,SCREEN)
    rect(c,left+7,top+7,right-7,top+8,(65,99,119))
    rect(c,left+7,bottom-8,right-7,bottom-7,(9,19,26))
    fasteners(c,[(left+3,top+3),(right-3,top+3),(left+3,bottom-3),(right-3,bottom-3)],1.35)
    ellipse(c,left+11,bottom-10,1.7,1.7,GREEN)
    ellipse(c,right-11,bottom-10,1.7,1.7,AMBER)


def notice(c,left,right,top,bottom):
    detail_window(c,(left,top,right,bottom),instrument_panel,left,top,right,bottom)


def guide_rail(c, x, y0, y1):
    """A machined channel, with dark recessed track and attachment bolts."""
    rect(c,x,y0,x+10,y1,INK)
    rect(c,x+1,y0,x+9,y1,ALLOY_SHADE)
    rect(c,x+1,y0,x+3,y1,ALLOY)
    rect(c,x+4,y0,x+7,y1,(40,52,64))
    rect(c,x+7,y0,x+8,y1,(145,171,189))
    fasteners(c,[(x+5,y) for y in range(int(y0)+14,int(y1)-4,80)],1.4)


def deck_face(c,left,right,top,depth):
    """Keep the walked top exact; the equipment detail lives underneath."""
    rect(c,left,top,right,top+depth,INK)
    rect(c,left,top,right,top+2,ALLOY)
    rect(c,left,top+2,right,top+5,ALLOY_SHADE)
    rect(c,left+2,top+7,right-2,top+depth-2,ENAMEL)
    c.put(c.mask(lambda p:[p.rect(x,top+8,x+1.8,top+depth-2)
                            for x in range(int(left)+24,int(right)-4,32)]),ALLOY_SHADE)
    fasteners(c,[(x,top+depth*.60) for x in range(int(left)+11,int(right)-5,32)],1.45)


def gallery_rail(c,left,right,top,spacing=40):
    # Thin rounded cap on a double-rail balustrade, with raised sockets.
    rect(c,left,top-36,right,top-32,INK)
    rect(c,left,top-36,right,top-34,ALLOY)
    c.put(c.mask(lambda p:[p.rect(x,top-32,x+4,top) for x in range(int(left)+4,int(right)-2,spacing)]),ALLOY_SHADE)
    c.put(c.mask(lambda p:[p.rect(x,top-32,x+1,top) for x in range(int(left)+4,int(right)-2,spacing)]),ALLOY)
    rect(c,left,top-18,right,top-16,ALLOY_SHADE)


def bearing(c,s0,s1,top,bottom):
    """Flanged bearing housing around the recessed ribbon channel."""
    rect(c,s0-28,top,s1+28,bottom,INK)
    rect(c,s0-26,top+2,s1+26,bottom-2,ALLOY_SHADE)
    rect(c,s0-26,top+2,s1+26,top+9,ALLOY)
    rect(c,s0-4,top,s1+4,bottom,(36,40,50))
    for x in (s0-20,s1+8):
        rect(c,x,top+10,x+12,bottom-10,ENAMEL)
        rect(c,x+2,top+12,x+4,bottom-12,ALLOY)
    fasteners(c,[(x,y) for x in (s0-18,s1+18) for y in range(int(top)+14,int(bottom)-4,18)],2.7)
    rect(c,s0-4,bottom-5,s1+4,bottom,ALLOY_SHADE)


def shaft_support(c, left, right, top, bottom, near_rail):
    """A continuous load path from the roof to the foundation, outside the car passage."""
    rect(c,left,top,right,bottom,INK)
    rect(c,left+2,top,right-2,bottom,ALLOY_SHADE)
    rect(c,left+2,top,left+6,bottom,ALLOY)
    rect(c,right-5,top,right-2,bottom,(48,67,83))
    # Mounting shoes and gussets actually join the outer column to the track.
    for y in range(int(top)+100,int(bottom)-32,160):
        a,b=sorted((near_rail,(left+right)/2))
        rect(c,a,y-7,b,y+7,INK)
        rect(c,a,y-5,b,y-1,ALLOY)
        poly(c,[(a,y+7),(b,y+7),(b,y+26)],ALLOY_SHADE)
        fasteners(c,[(left+8,y),(right-8,y)],2.0)
    rect(c,left-4,bottom-18,right+4,bottom,INK)
    rect(c,left-3,bottom-18,right+3,bottom-14,ALLOY)


def anchor_assembly(c, g):
    """Tensioner shoes and foundation tie plates, behind the rider."""
    rect(c,980,g-22,1068,g,INK)
    rect(c,982,g-20,1066,g-3,ALLOY_SHADE)
    rect(c,982,g-20,1066,g-17,ALLOY)
    for x in (988,1040):
        poly(c,[(x,g-20),(x+24,g-20),(x+20,g-52),(x+4,g-52)],INK)
        rect(c,x+5,g-49,x+19,g-21,ENAMEL)
        rect(c,x+7,g-46,x+11,g-25,ALLOY)
        ellipse(c,x+12,g-48,4,4,INK)
        ellipse(c,x+12,g-48,2.8,2.8,ALLOY)
    rect(c,1012,g-16,1036,g,INK)
    rect(c,1016,g-16,1032,g-3,(64,70,83))
    fasteners(c,[(989,g-9),(1006,g-9),(1042,g-9),(1059,g-9)],2.4)


def truss_braces(c, left, right, top):
    # Deep connected web, not floating decoration. The walk line is unchanged.
    rect(c,left,top+10,right,top+26,INK)
    rect(c,left,top+11,right,top+14,ALLOY_SHADE)
    rect(c,left,top+23,right,top+26,ALLOY_SHADE)
    c.put(c.mask(lambda p:[p.line([(x,top+13),(min(x+16,right-1),top+23)],2.6)
                            for x in range(left,right-3,32)]),ALLOY)
    c.put(c.mask(lambda p:[p.line([(x,top+23),(min(x+16,right-1),top+13)],2.6)
                            for x in range(left+16,right-3,32)]),ALLOY_SHADE)
    fasteners(c,[(x,top+19) for x in range(left+8,right-3,32)],1.2)


def trace(pen,t):
    """The altitude of the car against time, drawn again and again."""
    cx,g=CONSOLE_X-130,FLOOR
    at=lambda i: (cx+20+i*3,g-111-36*(1-math.exp(-i/8)))
    now=min(1,t*1.25)*23
    pen.line(path([at(now*k/24) for k in range(25)]) if now else "",2,GREEN)
    x,y=at(now)
    pen.fill(oval(x,y,2.4),(214,255,226))


def cabin_panel(c):
    """A compact operator console with gauge, status indicators and protected stop."""
    cx=CONSOLE_X-130; g=FLOOR
    # Footprint and upper console slope of the original remain intact.
    poly(c,[(cx,g),(cx,g-70),(cx+20,g-96),(cx+110,g-96),(cx+110,g)],INK)
    poly(c,[(cx+2,g-2),(cx+2,g-69),(cx+21,g-94),(cx+108,g-94),(cx+108,g-2)],ENAMEL)
    poly(c,[(cx+3,g-70),(cx+21,g-94),(cx+108,g-94),(cx+108,g-70)],ALLOY_SHADE)
    rect(c,cx+3,g-70,cx+108,g-65,ALLOY)
    rect(c,cx+8,g-58,cx+102,g-6,INK)
    rect(c,cx+10,g-56,cx+100,g-8,STEEL)
    for y in range(g-48,g-12,6):
        rect(c,cx+18,y,cx+65,y+2,INK)
    rect(c,cx+78,g-49,cx+94,g-15,ALLOY_SHADE)
    fasteners(c,[(cx+x,g-y) for x in (14,96) for y in (12,52)],1.4)
    instrument_panel(c,cx+10,g-160,cx+100,g-100)
    # The guide grid. The altitude trace moves: `eureka_tether_trace`.
    for x in range(cx+22,cx+91,12):rect(c,x,g-149,x+.45,g-109,(37,75,79))
    for y in range(g-148,g-108,8):rect(c,cx+18,y,cx+92,y+.5,(37,75,79))
    for i in range(4):
        x=cx+33+i*14
        ellipse(c,x,g-82,4,4,INK)
        ellipse(c,x,g-82,2.7,2.7,GREEN if i<3 else AMBER)
    line(c,[(cx+96,g-90),(cx+116,g-128)],4,INK)
    line(c,[(cx+96,g-90),(cx+116,g-128)],2,ALLOY)
    ellipse(c,cx+117,g-130,7,7,INK)
    ellipse(c,cx+117,g-130,5.7,5.7,RIBBON)
    ellipse(c,cx+115,g-132,1.7,1.7,(255,151,107))


def hall(c, k):
    g = FLOOR
    s0, s1 = SHAFT
    # The glazing: the sky through it, tinted, its reflections.
    glass = c.mask(box(0, 120, W, 1160))
    c.put(glass, GLASS, 0.22)
    c.tint(glass, (65,113,155), .27)
    c.light(glass * np.clip((1160-c.y)/1040,0,1), (174,220,245), .20)
    c.light(c.mask(lambda p: [p.poly([(x, 1160), (x + 60, 1160), (x + 360, 120), (x + 300, 120)]) for x in range(-300, W, 520)], blur=6) * glass,
            (255, 255, 255), 0.12)
    b = Batch(c)
    for y in range(224, 1160, 104):
        b.add(STEEL, 1.0, box(0, y, W, y + 4))
        b.add(ALLOY, 1.0, box(0, y, W, y + 1.1))
        b.add(INK, 1.0, box(0, y + 3, W, y + 4))
    cols = [x for x in range(0, W + 1, 200) if not s0 - 20 < x < s1 + 20]
    for x in cols:
        b.add(IRON, 1.0, box(x - 7, 120, x + 7, g))
        b.add(IRON_LIGHT, 1.0, box(x - 7, 120, x - 4, g))
        b.add(ALLOY_SHADE, 1.0, box(x - 2, 120, x + 2, g))
        b.add(INK, 1.0, box(x + 4, 120, x + 7, g))
    b.draw()
    # The low wall: the institute's sandstone, panelled.
    panels(c, 0, 1160, W, g, SANDSTONE, 16, "station_wall")
    edge_line(c, 0, W, 1156, SANDSTONE_DARK, 6)
    hazard(c, s0 - 24, 1170, s1 + 24, 1182)
    # The roof truss, and the bearing ring the ribbon goes up through.
    chords = c.mask(lambda p: (p.rect(0, 40, W, 54), p.rect(0, 116, W, 130)))
    c.put(chords, IRON)
    c.put(c.mask(lambda p: [p.line([(x, 54), (x + 40, 116)], 4) for x in range(0, W, 80)] + [p.line([(x + 40, 116), (x + 80, 54)], 4) for x in range(0, W, 80)]), IRON)
    c.put(c.mask(box(0, 116, W, 118)), IRON_LIGHT)
    # Chord edge highlights and riveted web joints, no extra silhouette.
    c.put(c.mask(box(0,40,W,43)), ALLOY_SHADE)
    c.put(c.mask(box(0,51,W,54)), INK)
    c.put(c.mask(box(0,126,W,130)), INK)
    c.put(c.mask(lambda p:[p.rect(x-6,43,x+6,53) for x in range(40,W,80)]),STEEL)
    c.put(c.mask(lambda p:[p.rect(x-6,117,x+6,126) for x in range(40,W,80)]),STEEL)
    fasteners(c,[(x,y) for x in range(40,W,80) for y in (48,121)],2.1)
    detail_window(c,(s0-28,30,s1+28,140),bearing,s0,s1,30,140)
    # The shaft: guide rails, braced; the ribbon down the middle into its anchor.
    for rx in (s0 - 12, s1 + 2):
        detail_window(c,(rx,140,rx+10,g),guide_rail,rx,140,g)
    # External supports do not span the clear shaft (960..1088).
    for left,right,rail in ((s0-42,s0-22,s0-10),(s1+22,s1+42,s1+9)):
        detail_window(c,(min(left-5,rail),130,max(right+5,rail)+1,g),shaft_support,left,right,130,g,rail)
    ribbon(c, *TETHER, 0, g)
    detail_window(c,(978,g-54,1070,g),anchor_assembly,g)
    # The galleries: walks on girders, railed, on posts.
    for x0, x1, y in GALLERIES:
        detail_window(c,(x0,y,x1,y+10),deck_face,x0,x1,y,10)
        detail_window(c,(x0,y+10,x1,y+26),truss_braces,x0,x1,y)
        detail_window(c,(x0,y-36,x1,y),gallery_rail,x0,x1,y)
        for px_ in (x0 + 24, (x0 + x1) // 2, x1 - 34):
            detail_window(c,(px_,y+26,px_+10,g),guide_rail,px_,y+26,g)
    for left, right, top in STEPS:
        c.put(c.mask(lambda p: (
            p.rect(left + 13, top + 12, left + 19, g),
            p.rect(right - 20, top + 12, right - 14, g),
            p.line([(left + 16, top + 42), (left + 36, top + 12)], 4),
            p.line([(right - 17, top + 42), (right - 37, top + 12)], 4),
        )), IRON)
        detail_window(c,(left,top,right,top+15),deck_face,left,right,top,15)
    hazard(c, 880, 1024, 904, 1028, step=8)
    hazard(c, 1144, 1024, 1168, 1028, step=8)
    # Banners of the institute: an atom on navy, a red hem.
    for bx in (180, 1480):
        m = c.mask(lambda p: p.poly([(bx - 40, 130), (bx + 40, 130), (bx + 40, 420), (bx, 450), (bx - 40, 420)]))
        c.put(m, NAVY)
        c.tone(m * (.5+.5*np.cos((c.x-bx)*math.pi/10)), -.22)
        c.put(m * c.mask(box(bx - 40, 400, bx + 40, 460)), RIBBON)
        c.put(m*c.mask(lambda p:p.line([(bx-36,134),(bx-36,419),(bx,445),(bx+36,419),(bx+36,134)],1.1)),GOLD,.7)
        c.put(c.mask(lambda p: p.ellipse(bx, 270, 5)), GOLD)
        for a in (0, 60, 120):
            t = math.radians(a)
            pts = [(bx + 30 * math.cos(u) * math.cos(t) - 11 * math.sin(u) * math.sin(t), 270 + 30 * math.cos(u) * math.sin(t) + 11 * math.sin(u) * math.cos(t))
                   for u in np.linspace(0, 2 * math.pi, 40)]
            c.put(c.mask(lambda p: p.line(pts, 1.6)), GOLD)
    # The departure board: amber dot rows, the up arrow lit.
    notice(c, 86, 532, 802, 950)
    c.put(c.mask(box(102, 842, 516, 846)), STEEL)
    rng = c.rand("board")
    dots = [(x, y) for y in (866, 897, 928) for x in np.arange(108, 420, 7) if rng.random() < 0.55]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2) for x, y in dots]), AMBER)
    arrow = c.mask(lambda p: p.poly([(472, 861), (494, 885), (481, 885), (481, 930), (463, 930), (463, 885), (450, 885)]))
    c.put(arrow, GREEN)
    c.light(c.mask(lambda p: p.ellipse(472, 895, 30), blur=10), GREEN, 0.25)
    # The altimeter: brass ring, a needle at the station's height.
    ax, ay, ar = 1368, 812, 88
    c.put(c.mask(lambda p: p.ellipse(ax, ay, ar)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(ax, ay, ar - 3)), (166,131,71))
    c.put(c.mask(lambda p: p.ellipse(ax, ay, ar - 8)), INK)
    c.put(c.mask(lambda p: p.ellipse(ax, ay, ar - 10)), (236, 230, 210))
    c.put(c.mask(lambda p:p.line([(ax-53,ay-57),(ax-36,ay-69),(ax-15,ay-75)],2.4)),(255,255,247),.75)
    c.put(c.mask(lambda p: [p.line([(ax + (ar - 14) * math.cos(t), ay + (ar - 14) * math.sin(t)), (ax + (ar - 26 if i % 5 else ar - 34) * math.cos(t), ay + (ar - 26 if i % 5 else ar - 34) * math.sin(t))], 1.6)
                            for i, t in enumerate(np.linspace(math.radians(135), math.radians(405), 41))]), (40, 40, 44))
    # Numbered scale, with an explicit altitude unit rather than a generic clock.
    def dial_labels(tile):
        for label, angle in zip(('0','10','20','30'),(135,210,285,360)):
            q=math.radians(angle)
            letters(tile,label,ax+42*math.cos(q),ay+42*math.sin(q)-4,8,INK,.8,centre=True)
        letters(tile,'KM X 1000',ax,ay+13,6,INK,.7,centre=True)
    detail_window(c,(ax-62,ay-62,ax+62,ay+62),dial_labels)
    t = math.radians(380)
    c.put(c.mask(lambda p: p.line([(ax, ay), (ax + (ar - 22) * math.cos(t), ay + (ar - 22) * math.sin(t))], 3)), RIBBON)
    c.put(c.mask(lambda p: p.ellipse(ax, ay, 6)), IRON)
    notice(c, 1186, 1550, 919, 983)
    notice(c, 703, 951, 1170, 1213)
    detail_window(c,(CONSOLE_X-132,g-163,CONSOLE_X-5,g),cabin_panel)
    # The way west: a steel frame round the opening.
    c.put(c.mask(lambda p: (p.rect(16, WEST_DOOR_TOP - 20, 70, WEST_DOOR_TOP), p.rect(54, WEST_DOOR_TOP, 70, g))), STEEL)
    c.put(c.mask(box(16, WEST_DOOR_TOP - 20, 70, WEST_DOOR_TOP - 18)), IRON_LIGHT)


def car(c, k):
    x0, x1 = CAR_SPAN
    mid = (x0+x1)/2
    # Pressurized-looking but open-front cabin: glazing and wall fittings
    # remain on the back layer, so actors riding the platform stay readable.
    back = c.mask(lambda p:(p.rect(-6,-124,134,0),p.ellipse(mid,-124,70,14)))
    c.put(back,(63,111,143),.48)
    c.light(back*np.clip((-c.y-12)/126,0,1),(169,220,240),.28)
    for x in (5,46,87):
        # Glazing inset as three broad panes, with narrow mullions.
        pane=c.mask(lambda p:p.rect(x,-117,x+36,-16))*back
        c.tint(pane,(55,102,133),.22)
        c.put(pane*c.mask(lambda p:p.poly([(x+3,-117),(x+10,-117),(x+34,-16),(x+27,-16)])),(205,235,249),.13)
    # Lower pressure bulkhead and passenger grab rail, behind actor.
    rect(c,0,-17,128,0,INK)
    rect(c,2,-16,126,-2,ENAMEL)
    rect(c,3,-16,125,-13,ALLOY)
    for x in (8,39,89):
        rect(c,x,-10,x+26,-4,ALLOY_SHADE)
        rect(c,x+1,-9,x+25,-5,(40,67,91))
    rect(c,47,-34,81,-16,INK)
    rect(c,49,-32,79,-18,ALLOY_SHADE)
    rect(c,51,-30,77,-20,SCREEN)
    for i in range(4):
        rect(c,53+i*6,-28,56+i*6,-23,CYAN if i<3 else AMBER)
    line(c,[(13,-42),(32,-42)],2.5,ALLOY_SHADE)
    line(c,[(96,-42),(115,-42)],2.5,ALLOY_SHADE)
    for x in (13,32,96,115):ellipse(c,x,-42,1.6,1.6,ALLOY)
    for x in (42,84):
        rect(c,x,-124,x+2,-17,ALLOY_SHADE)
        rect(c,x,-124,x+.65,-17,ALLOY)
    # A shaped roof cap: broad stamped metal and a continuous enamel fascia.
    roof=c.mask(lambda p:(p.rect(-10,-136,138,-124),p.ellipse(mid,-136,68,8)))
    c.put(roof,ALLOY)
    c.tone(roof*np.clip((c.y+144)/20,0,1),-.21)
    c.put(roof*c.mask(box(-10,-134,138,-124)),INK)
    c.put(roof*c.mask(box(-10,-132,138,-126)),ENAMEL)
    c.put(roof*c.mask(box(-10,-132,138,-130)),(92,144,168))
    letters(c,'EUREKA',mid,-130,3.7,ALLOY,.8,centre=True)
    # Wide corner joints visually tie roof to deck. Exact outer x bounds
    # remain -12..140; do not fill the opening in front of the rider.
    for x in (-12,130):
        rect(c,x,-130,x+10,0,INK)
        rect(c,x+1,-130,x+9,0,ALLOY_SHADE)
        rect(c,x+1,-118,x+3,-12,ALLOY)
        rect(c,x+5,-118,x+8,-12,(39,58,76))
        for y in (-130,-9):
            rect(c,x,y,x+10,y+9,ALLOY_SHADE)
            rect(c,x,y,x+10,y+2,ALLOY)
            fasteners(c,[(x+5,y+5)],1.6)
        for y in (-100,-66,-32):
            rect(c,x+1,y,x+9,y+4,ENAMEL)
    # Dual upper traction roller assembly. Preserve its top at -150.
    rect(c,mid-18,-150,mid+18,-136,INK)
    rect(c,mid-17,-149,mid+17,-137,ALLOY_SHADE)
    rect(c,mid-4,-150,mid+4,-137,INK)
    for dx in (-11,11):
        ellipse(c,mid+dx,-143,6,6,INK)
        ellipse(c,mid+dx,-143,4.8,4.8,ALLOY)
        ellipse(c,mid+dx,-143,3.2,3.2,(78,99,118))
        ellipse(c,mid+dx,-143,1.6,1.6,ALLOY)
    ellipse(c,122,-142,4,4,(143,81,33))
    ellipse(c,122,-142,3.2,3.2,AMBER)
    ellipse(c,121,-143,1.4,1.4,(255,231,158))
    c.light(c.mask(lambda p:p.ellipse(122,-142,12),blur=4),AMBER,.30)
    # Walking deck retains y=0 and the original collision span 0..128.
    deck_face(c,-12,140,0,14)
    hazard(c,0,0,128,4,step=8)
    rect(c,19,6,109,12,INK)
    for x in range(21,106,6):rect(c,x,7,x+2,10,ALLOY_SHADE)
    for x,col in ((-4,GREEN),(132,AMBER)):
        ellipse(c,x,8,3.2,3.2,INK)
        ellipse(c,x,8,2,2,col)
    # Tapered motor housing with accessible bearing endcaps, gear slots and
    # ribbon channel. Same lower extremity as the original car.
    housing=c.mask(lambda p:p.poly([(mid-30,14),(mid+30,14),(mid+16,34),(mid-16,34)]))
    c.put(housing,INK)
    c.put(housing*c.mask(box(mid-29,15,mid+29,31)),ALLOY_SHADE)
    c.put(housing*c.mask(box(mid-30,15,mid+30,18)),ALLOY)
    rect(c,mid-4,18,mid+4,32,INK)
    for dx in (-13,13):
        ellipse(c,mid+dx,26,6,6,INK)
        ellipse(c,mid+dx,26,4.9,4.9,ALLOY)
        ellipse(c,mid+dx,26,3.2,3.2,ENAMEL)
        ellipse(c,mid+dx,26,1.6,1.6,ALLOY)
        for dy in (-3,3):rect(c,mid+dx-1,26+dy,mid+dx+1,27+dy,INK)


PIECES: Dict[str, Piece] = {
    "eureka_tether_hall": Piece((0, 0, W, FLOOR), hall),
    "eureka_tether_trace": TL.body((CONSOLE_X-112, FLOOR-152, CONSOLE_X-36, FLOOR-106), TL.loop(trace), px=4, frames=16, frame_ms=140),
    "eureka_tether_car": Piece(CAR_FRAME, car),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["CAR_FRAME", "CAR_SPAN", "PIECES", "TARGETS"]
