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

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import Canvas, S, box, mix, scale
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
    c.put(c.mask(lambda p: [p.rect(s0 - 30, y, s0 - 12, y + 6) for y in range(240, g, 160)] + [p.rect(s1 + 12, y, s1 + 30, y + 6) for y in range(240, g, 160)]), IRON)
    ribbon(c, *TETHER, 0, g)
    anchor = c.mask(lambda p: p.poly([(990, g), (996, g - 14), (1052, g - 14), (1058, g)]))
    c.put(anchor, IRON)
    c.put(c.mask(lambda p: [p.ellipse(x, g - 7, 2.4) for x in (1002, 1014, 1034, 1046)]), BRASS)
    c.put(anchor * c.mask(box(990,g-14,1058,g-10)), ALLOY)
    c.put(anchor * c.mask(box(990,g-4,1058,g)), INK)
    # The galleries: walks on girders, railed, on posts.
    for x0, x1, y in GALLERIES:
        detail_window(c,(x0,y,x1,y+10),deck_face,x0,x1,y,10)
        c.put(c.mask(box(x0, y + 10, x1, y + 26)), IRON)
        c.put(c.mask(lambda p: [p.line([(x, y + 10), (x + 16, y + 26)], 2) for x in range(x0, x1 - 16, 32)] + [p.line([(x + 16, y + 10), (x, y + 26)], 2) for x in range(x0, x1 - 16, 32)]), STEEL)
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
    t = math.radians(380)
    c.put(c.mask(lambda p: p.line([(ax, ay), (ax + (ar - 22) * math.cos(t), ay + (ar - 22) * math.sin(t))], 3)), RIBBON)
    c.put(c.mask(lambda p: p.ellipse(ax, ay, 6)), IRON)
    notice(c, 1186, 1550, 919, 983)
    notice(c, 703, 951, 1170, 1213)
    # The operator's console, west of where she stands.
    cx = CONSOLE_X - 130
    desk = c.mask(lambda p: p.poly([(cx, g), (cx, g - 70), (cx + 20, g - 96), (cx + 110, g - 96), (cx + 110, g)]))
    c.put(desk, INK)
    c.put(desk*c.mask(box(cx+2,g-94,cx+108,g-2)),ENAMEL)
    c.put(desk*c.mask(box(cx+2,g-94,cx+108,g-70)),ALLOY_SHADE)
    c.put(desk*c.mask(box(cx+4,g-68,cx+106,g-64)),ALLOY)
    c.put(desk*c.mask(box(cx+10,g-54,cx+100,g-10)),INK)
    c.put(desk*c.mask(box(cx+12,g-52,cx+98,g-12)),STEEL)
    fasteners(c,[(cx+x,g-y) for x in (15,95) for y in (15,49)],1.5)
    notice(c,cx+10,cx+100,g-160,g-100)
    scr = c.mask(box(cx + 16, g - 154, cx + 94, g - 106))
    c.put(scr, SCREEN)
    curve = [(cx + 20 + i * 3, g - 110 - 40 * (1 - math.exp(-i / 8))) for i in range(25)]
    c.put(c.mask(lambda p: p.line(curve, 1.6)), GREEN)
    c.light(scr, GREEN, 0.15)
    c.put(c.mask(lambda p: [p.ellipse(cx + 34 + i * 14, g - 82, 3.5) for i in range(5)]), AMBER)
    c.put(c.mask(lambda p: [p.ellipse(cx + 48 + i * 14, g - 82, 3.5) for i in range(0, 4, 2)]), GREEN)
    c.put(c.mask(lambda p: p.line([(cx + 96, g - 90), (cx + 116, g - 128)], 4)), IRON_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(cx + 117, g - 130, 7)), RIBBON)
    # The way west: a steel frame round the opening.
    c.put(c.mask(lambda p: (p.rect(16, WEST_DOOR_TOP - 20, 70, WEST_DOOR_TOP), p.rect(54, WEST_DOOR_TOP, 70, g))), STEEL)
    c.put(c.mask(box(16, WEST_DOOR_TOP - 20, 70, WEST_DOOR_TOP - 18)), IRON_LIGHT)


def car(c, k):
    x0, x1 = CAR_SPAN
    mid = (x0+x1)/2
    # The open front of the cabin is unobstructed: the windows and their
    # mullions sit at the back, behind the rider. Pale sky through the glass.
    back = c.mask(lambda p: (p.rect(x0-6,-124,x1+6,0),p.ellipse(mid,-124,70,14)))
    c.put(back,(61,106,137),.55)
    c.light(back*np.clip((-c.y-12)/126,0,1),(169,220,240),.35)
    for a in (-1,1):
        x=mid+a*55
        c.put(back*c.mask(lambda p:p.poly([(x-11,-126),(x+1,-126),(x+23,-8),(x+15,-8)])),(190,225,242),.10)
    for x in (x0+30,x1-33):
        rect(c,x,-130,x+3,0,ALLOY_SHADE)
        rect(c,x,-130,x+.8,0,ALLOY)
    # Back wall equipment is low and does not compete with the rider.
    rect(c,5,-14,123,0,(46,65,83),.85)
    rect(c,5,-14,123,-12,ALLOY_SHADE)
    rect(c,46,-33,82,-15,INK)
    rect(c,48,-31,80,-17,ENAMEL)
    rect(c,51,-28,77,-22,(39,117,131))
    for x in (54,60,66,72):
        ellipse(c,x,-25,1,1,CYAN)
    # Pressed aluminium roof. Retain the original silhouette.
    roof = c.mask(lambda p:(p.rect(x0-10,-136,x1+10,-124),p.ellipse(mid,-136,68,8)))
    c.put(roof,ALLOY)
    c.tone(roof*np.clip((c.y+144)/20,0,1),-.28)
    c.put(roof*c.mask(box(-10,-134,138,-127)),ENAMEL)
    c.put(roof*c.mask(box(-10,-134,138,-132)),ALLOY)
    c.put(roof*c.mask(box(-10,-126,138,-124)),INK)
    for px_ in (x0-12,x1+2):
        guide_rail(c,px_,-130,0)
        rect(c,px_,-130,px_+10,-119,ALLOY_SHADE)
        rect(c,px_,-130,px_+10,-128,ALLOY)
        rect(c,px_,-8,px_+10,0,ALLOY_SHADE)
        fasteners(c,[(px_+5,-124),(px_+5,-5)],1.4)
    # Upper clamp: enclosed pinch rollers guide the car along the ribbon.
    rect(c,mid-18,-150,mid+18,-136,INK)
    rect(c,mid-17,-149,mid+17,-137,ALLOY_SHADE)
    rect(c,mid-3,-150,mid+3,-137,INK)
    for dx in (-11,11):
        ellipse(c,mid+dx,-143,5,5,INK)
        ellipse(c,mid+dx,-143,4,4,ALLOY)
        ellipse(c,mid+dx,-143,1.7,1.7,ALLOY_SHADE)
    ellipse(c,x1-6,-142,4,4,(143,81,33))
    ellipse(c,x1-6,-142,3.2,3.2,AMBER)
    ellipse(c,x1-7,-143,1.4,1.4,(255,231,158))
    c.light(c.mask(lambda p:p.ellipse(x1-6,-142,12),blur=4),AMBER,.30)
    # Top surface and tread are the actual moving-platform edge, y=0.
    deck_face(c,x0-12,x1+12,0,14)
    hazard(c,x0,0,x1,4,step=8)
    rect(c,x0+22,6,x1-22,11,INK)
    rect(c,x0+24,7,x1-24,9,ALLOY_SHADE)
    rect(c,x0+8,6,x0+17,11,INK)
    ellipse(c,x0+12.5,8.5,2.4,2.4,GREEN)
    # Deep underside motor/traction housing with visible bolt and roller heads.
    housing=c.mask(lambda p:p.poly([(mid-30,14),(mid+30,14),(mid+16,34),(mid-16,34)]))
    c.put(housing,INK)
    c.put(housing*c.mask(box(mid-29,15,mid+29,31)),ALLOY_SHADE)
    c.put(housing*c.mask(box(mid-30,15,mid+30,18)),ALLOY)
    rect(c,mid-4,18,mid+4,32,INK)
    for dx in (-13,13):
        ellipse(c,mid+dx,26,6,6,INK)
        ellipse(c,mid+dx,26,4.9,4.9,ALLOY)
        ellipse(c,mid+dx,26,2.1,2.1,ALLOY_SHADE)


PIECES: Dict[str, Piece] = {
    "eureka_tether_hall": Piece((0, 0, W, FLOOR), hall),
    "eureka_tether_car": Piece(CAR_FRAME, car),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["CAR_FRAME", "CAR_SPAN", "PIECES", "TARGETS"]
