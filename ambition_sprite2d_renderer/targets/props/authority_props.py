"""Scenery of the Central Hub, the Gate Authority's capital (gate address
LICENSED, `docs/planning/game/central-hub-dimension.md`).

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/authority/make_specs.py`.
Each piece is drawn in its room's coordinates (`_district_props`): where the
room places a walk line (the catwalk, a stair, the balcony, the planter),
the piece draws the light top edge of the thing walked on at that y. The
numbers here are the generator's; change them together.

- The Concourse (floor y 640, the baggage hall's floor y 1024): the
  information booth; the catwalk (y 512) and separately placed freight; the stairwell
  (the grate at y 640, steps at 768, 832, 896, 960); the baggage hall: the
  conveyor (y 984), the claw, the carts, Lost Baggage.
- Authority Plaza (floor y 640): the clock arcade, its balcony (y 448) and
  steps (y 512, 576); the blossom tree on its planter (y 576), a bough
  (y 448); the notice board; the Manifest Office's portico. The benches
  and lamp posts are independent, locally authored props, placed with their
  collision or emitter by the room generator.
- The Manifest Office (floor y 640): the take-a-number machine, the board,
  the individual chairs (y 604), the counter; the independently placed
  filing cabinets (y 512, 384) and extended file tray (y 448).

The Authority's sign is the gate's apex: a gold triangle, point up, on navy.
Nothing here is writing: the words of the rooms are their signs.

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (214, 206, 220), "stone_light": (240, 234, 244), "trim": (226, 184, 92), "dark": (24, 26, 40),
    "glass_top": (170, 214, 250), "glass_low": (60, 80, 120), "lamp": (255, 222, 160), "wood": (120, 80, 56),
    "leaf": (90, 140, 90), "iron": (40, 46, 70), "brass": (226, 184, 92), "glaze": (230, 200, 150),
}

STONE = (214, 206, 220)
STONE_LIGHT = (240, 234, 244)
STONE_DARK = (140, 132, 160)
NAVY = (40, 50, 96)
NAVY_LIGHT = (80, 96, 160)
GOLD = (226, 184, 92)
GOLD_LIGHT = (255, 226, 150)
STEEL = (70, 84, 120)
STEEL_LIGHT = (120, 136, 176)
STEEL_DARK = (36, 44, 70)
IRON = (40, 46, 70)
GLASS = (170, 214, 250)
LAMP = (255, 222, 160)
WOOD = (130, 86, 56)
WOOD_DARK = (80, 50, 34)
CRATE = (170, 120, 70)
MAROON = (118, 40, 62)
PAPER = (240, 234, 220)
SCREEN = (30, 40, 70)
SCREEN_LIGHT = (120, 230, 255)
RED = (200, 60, 60)

#: The Concourse.
FLOOR = 640
HALL_FLOOR = 1024
CATWALK = (960, 1720, 512)
STAIR_GAP = (1800, 2140)
STEPS = ((2040, 2140, 768), (1940, 2040, 832), (1840, 1940, 896), (1740, 1840, 960))
CONVEYOR = (300, 1120, 984)
#: Authority Plaza.
BALCONY = (16, 520, 448)
PLAZA_STEPS = ((520, 600, 512), (600, 680, 576))
CLOCK_WALK = (512, 1056, 448)
PLANTER = (1040, 1360, 576)
BOUGH = (1120, 1280, 448)
GARDEN_PERCH = (1280, 1392, 512)
#: The Manifest Office.
CHAIRS = (420, 820, 604)
SORTING_COUNTER = (896, 1232, 560)
CABINETS = ((1240, 1400, 512), (1400, 1584, 384))
FILE_TRAY = (1312, 1392, 448)


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def walk_top(c, x0, x1, y, colour):
    """The light top edge of a thing walked on, at `y`."""
    c.put(c.mask(box(x0, y, x1, y + 3)), mix(colour, (255, 255, 240), 0.5))


def sign_mark(c, cx, cy, r, colour=GOLD):
    """The Authority's sign: a triangle point up, open."""
    pts = [(cx + r * math.cos(math.radians(a)), cy - r * math.sin(math.radians(a))) for a in (90.0, 210.0, 330.0)]
    c.put(c.mask(lambda p: p.line(pts + [pts[0]], max(1.5, r * 0.28))), colour)


def banner(c, x, top, bottom, w, colour=NAVY):
    c.put(c.mask(box(x - w * 0.7, top - 4, x + w * 0.7, top)), GOLD)
    c.put(c.mask(lambda p: p.poly([(x - w / 2, top), (x + w / 2, top), (x + w / 2, bottom), (x, bottom - w * 0.5), (x - w / 2, bottom)])), colour)
    c.tone(c.mask(box(x, top, x + w / 2, bottom)), -0.12)
    sign_mark(c, x, top + (bottom - top) * 0.36, w * 0.3)


def lamp_post(c, x, foot, h):
    """A black lamp post with a lantern lit warm."""
    c.put(c.mask(lambda p: (p.rect(x - 3, foot - h, x + 3, foot), p.rect(x - 7, foot - 10, x + 7, foot), p.rect(x - 5, foot - 22, x + 5, foot - 10))), IRON)
    lantern = c.mask(lambda p: p.poly([(x - 10, foot - h - 30), (x + 10, foot - h - 30), (x + 7, foot - h), (x - 7, foot - h)]))
    c.put(lantern, IRON)
    c.put(c.mask(lambda p: p.poly([(x - 7, foot - h - 26), (x + 7, foot - h - 26), (x + 5, foot - h - 4), (x - 5, foot - h - 4)])), mix(LAMP, (255, 255, 240), 0.4))
    c.put(c.mask(lambda p: p.poly([(x - 12, foot - h - 30), (x + 12, foot - h - 30), (x, foot - h - 42)])), IRON)
    c.light(c.mask(lambda p: p.ellipse(x, foot - h - 15, 40, 40), blur=16), LAMP, 0.35)


# ---------------------------------------------------------------------------
# The Concourse
# ---------------------------------------------------------------------------


def info_booth(c, k):
    """Enamel-and-bronze information kiosk, open at the attendant's window."""
    # Tinted panes behind the window surround, not an opaque wall hiding the
    # attendant. Illumination belongs to the room, not a halo on the sprite.
    c.put(c.mask(box(650, 522, 870, 576)), (163, 196, 214), .36)

    def draw(p):
        x0, x1, cx, g = 640, 880, 760, FLOOR
        ink = PLAZA_INK
        # Rear mullions and the open service window.
        for x in (650, 870):
            p.rect(x-4, 520, x+4, 576, STEEL_DARK)
            p.rect(x-2, 523, x, 576, BRONZE)
        for x in (680, 840):
            p.line([(x,529),(x,574)],1.4,(130,156,182))
        # Reflections confined to the two side panes, outside the open hatch.
        for x in (659, 851):
            p.line([(x,533),(x+8,543)],1.4,(204,224,235))
            p.line([(x,540),(x+5,546)],.8,(204,224,235))
        # The counter base has recessed enamel panels in a stone surround.
        _outline(p,[(x0,576),(x1,576),(x1,634),(x1-6,g-1),(x0+6,g-1),(x0,634)],STONE_MID,ink,1.8)
        p.rect(x0+2,581,x0+12,634,STONE_LIGHT)
        p.rect(x1-12,581,x1-2,634,STONE_SHADE)
        for a,b in ((654,718),(726,794),(802,866)):
            p.rect(a,585,b,630,STONE_SHADE)
            p.rect(a+2,587,b-2,628,NAVY)
            p.rect(a+4,589,b-4,592,NAVY_LIGHT)
            p.rect(a+4,625,b-4,628,STEEL_DARK)
            p.line([(a+3,625),(a+3,591),(b-3,591)],.8,BRONZE)
        p.ring(cx,607,13,1.4,GOLD)
        _triangle(p,cx,607,9,GOLD_LIGHT)
        p.rect(x0+6,634,x1-6,g,STONE_SHADE)
        # Rounded hardwood service counter, with a brass inlay.
        _outline(p,[(634,572),(886,572),(890,576),(885,583),(635,583),(630,578)],WOOD,ink,1.6)
        p.rect(635,573,885,576,(182,130,89))
        p.line([(635,579),(885,579)],1.6,BRONZE)
        # A compact built-in terminal angled toward its attendant.
        _outline(p,[(808,541),(851,538),(855,565),(810,567)],STEEL_DARK,ink,1.3)
        p.poly([(813,545),(846,542),(849,560),(815,562)],SCREEN)
        for y,w in ((548,23),(552,18),(556,25)):
            p.rect(818,y,818+w,y+1.2,SCREEN_LIGHT)
        p.rect(828,566,835,572,STEEL)
        p.rect(820,570,843,573,STEEL_DARK)
        # A ribbed segmented dome, preserving the old clearance and footprint.
        def roof(u):
            return 520 - 63*math.sqrt(max(0.,1-u*u))
        def dome_pt(u):return (cx+129*u,roof(u))
        arc=[dome_pt(-1+i/64*2) for i in range(65)]
        _outline(p,arc+[(889,523),(631,523)],NAVY,ink,1.8)
        # Long curved highlights following the roof rather than a triangular fill.
        p.poly([dome_pt(-1+i/64) for i in range(65)] + [(cx,467),(cx-25,468),(cx-66,480),(cx-101,497),(cx-129,520)],(57,72,125))
        p.poly([(cx,457),(cx+39,460),(cx+78,472),(cx+110,492),(cx+129,520),(cx+87,520),(cx+65,490),(cx+33,468)],(31,42,84))
        for dx in (-112,-72,-36,0,36,72,112):
            pts=[(cx+dx*math.sin(math.pi*i/2/24),457+63*(1-math.cos(math.pi*i/2/24))) for i in range(25)]
            p.line(pts,3.8,BRONZE_DARK)
            p.line([(x-.8,y-.4) for x,y in pts],1.3,GOLD)
        _outline(p,[(630,514),(890,514),(894,520),(890,528),(630,528),(626,520)],BRONZE,ink,1.5)
        p.rect(631,516,889,519,GOLD_LIGHT)
        p.rect(630,524,890,528,BRONZE_DARK)
        # Finial: a lit glass globe and its actual metal mounting.
        p.rect(cx-8,448,cx+8,458,BRONZE_DARK)
        p.rect(cx-4,434,cx+4,452,BRONZE)
        p.ellipse(cx,426,12,12,ink)
        p.ellipse(cx,426,10,10,GOLD)
        p.ellipse(cx-2,424,7.5,7.5,(255,235,182))
        p.ellipse(cx-5,420,3,3,(255,250,221))
        p.line([(cx-10,429),(cx+10,429)],1.4,BRONZE)
        # The sign belongs on the face of the dome. Words are the map label.
        p.ellipse(cx,499,14,14,BRONZE_DARK)
        p.ellipse(cx,499,12,12,STEEL_DARK)
        _triangle(p,cx,499,8,GOLD_LIGHT)
    _plaza_layer(c,draw)


def _metal_panel(p, x0, y0, x1, y1, color=STEEL, edge=STEEL_DARK):
    """A shallow painted-metal face; highlights remain within its shape."""
    p.rect(x0,y0,x1,y1,edge)
    p.rect(x0+1.5,y0+1.5,x1-1.5,y1-1.5,color)
    p.line([(x0+2,y1-2),(x0+2,y0+2),(x1-2,y0+2)],1.1,STEEL_LIGHT)
    p.line([(x1-2,y0+3),(x1-2,y1-2),(x0+3,y1-2)],1.1,edge)


def _rivet(p,x,y,r=1.8):
    p.ellipse(x,y,r,r,STEEL_DARK)
    p.ellipse(x-.4,y-.5,r*.53,r*.53,STEEL_LIGHT)


def _grated_deck(p,x0,x1,y,h=12):
    # Its highest opaque surface is the original one-way collision height.
    p.rect(x0,y,x1,y+h,STEEL_DARK)
    p.rect(x0,y,x1,y+2.2,STONE_LIGHT)
    for x in range(int(x0)+5,int(x1)-3,10):
        p.rect(x,y+3,x+3,y+h-2,STEEL_LIGHT)
    p.rect(x0,y+h-2,x1,y+h,STEEL)


def catwalk(c, k):
    """Open rail and riveted girder; freight is separately placed scenery."""
    def draw(p):
        x0,x1,top=CATWALK
        for cx in (x0+40,x1-40):
            _metal_panel(p,cx-15,top+33,cx+15,FLOOR,NAVY)
            p.rect(cx-10,top+43,cx-5,FLOOR-7,NAVY_LIGHT)
            p.rect(cx+8,top+43,cx+13,FLOOR-7,STEEL_DARK)
            for y in (top+39,FLOOR-15):
                _metal_panel(p,cx-19,y,cx+19,y+8,BRONZE,BRONZE_DARK)
                for dx in (-13,13):_rivet(p,cx+dx,y+4)
            # A built-in unlit inspection plate rather than fake light spill.
            p.rect(cx-7,top+57,cx+7,top+73,STEEL_DARK)
            p.rect(cx-4,top+60,cx+4,top+70,BRONZE)
            _triangle(p,cx,top+65,3,GOLD_LIGHT)
        p.rect(x0,top,x1,top+40,STEEL_DARK)
        for x in range(x0+4,x1-40,42):
            p.line([(x,top+9),(x+20,top+30),(x+40,top+9)],5,STEEL)
            p.line([(x,top+7.5),(x+20,top+28.5),(x+40,top+7.5)],1.2,STEEL_LIGHT)
            for xx,yy in ((x,top+9),(x+20,top+30)):_rivet(p,xx,yy)
        _metal_panel(p,x0,top+33,x1,top+40,STEEL)
        _grated_deck(p,x0,x1,top,9)
        # Railing in the rear plane. Keep the whole silhouette within y470.
        for x in range(x0+7,x1-2,46):
            p.rect(x-2.2,top-35,x+2.2,top,STEEL_DARK)
            p.rect(x-1.2,top-33,x,top-4,STEEL_LIGHT)
            p.rect(x-4,top-5,x+4,top,BRONZE)
        p.rect(x0,top-38,x1,top-32,BRONZE_DARK)
        p.rect(x0,top-38,x1,top-36,GOLD_LIGHT)
        p.line([(x0,top-16),(x1,top-16)],2.2,STEEL)
        p.rect(x0,top,x1,top+2,STONE_LIGHT)
    _plaza_layer(c,draw)


def stairwell(c, k):
    """Riveted stair treads on a braced stringer, not a solid ramp."""
    def draw(p):
        g0,g1=STAIR_GAP
        _grated_deck(p,g0,g1,FLOOR,12)
        # Each tread is still an individual one-way ledge. The stringer is
        # below the treads, leaving the jump path transparent.
        stringer=[(x1-8,top+14) for x0,x1,top in STEPS]+[(STEPS[-1][0]+8,STEPS[-1][2]+14)]
        p.line(stringer,12,STEEL_DARK)
        p.line([(x,y-3) for x,y in stringer],3,STEEL_LIGHT)
        for x0,x1,top in STEPS:
            p.rect(x0+7,top+14,x0+15,HALL_FLOOR,STEEL_DARK)
            p.rect(x0+8,top+16,x0+10,HALL_FLOOR,STEEL_LIGHT)
            p.rect(x0+4,HALL_FLOOR-8,x0+19,HALL_FLOOR,STEEL)
            _grated_deck(p,x0,x1,top,10)
            _metal_panel(p,x0,top+10,x1,top+19,NAVY)
            for x in (x0+8,x1-8):_rivet(p,x,top+14,2)
            p.rect(x1-7,top-36,x1-2,top,STEEL_DARK)
            p.rect(x1-6,top-34,x1-5,top-2,STEEL_LIGHT)
            p.rect(x1-10,top-5,x1,top,BRONZE_DARK)
        pts=[(x1-4,top-36) for x0,x1,top in STEPS]+[(STEPS[-1][0]+4,STEPS[-1][2]-36)]
        p.rect(STEPS[-1][0]+2,STEPS[-1][2]-36,STEPS[-1][0]+6,STEPS[-1][2],STEEL_DARK)
        p.line(pts,6,BRONZE_DARK)
        p.line([(x,y-1) for x,y in pts],2,GOLD_LIGHT)
    _plaza_layer(c,draw)


def baggage_lift_shaft(c, _kit):
    """Shaft liner, guide rails, access panels and upper landing grate."""
    def draw(p):
        # The moving car remains its own visual; the shaft is fixed scenery.
        p.rect(1120,644,1280,1008,STEEL_DARK)
        for y in range(646,1008,58):
            _metal_panel(p,1136,y,1264,min(y+55,1008),(45,53,83))
            p.rect(1144,y+5,1148,min(y+50,1008),NAVY)
            for x in (1140,1260):_rivet(p,x,y+5,1.6)
        # Slotted guide channels. Both sides have the same mounting pitch.
        for x in (1120,1272):
            p.rect(x-3,616,x+11,1008,STEEL_DARK)
            p.rect(x,616,x+8,1008,STEEL)
            p.rect(x+2,616,x+4,1008,STEEL_LIGHT)
            p.rect(x+5,616,x+7,1008,(27,32,49))
            for y in range(644,1008,64):
                _metal_panel(p,x-5,y,x+13,y+7,BRONZE,BRONZE_DARK)
                _rivet(p,x-2,y+3,1.5);_rivet(p,x+10,y+3,1.5)
        # Fixed rack in the rear of the shaft, behind the lift travel path.
        p.rect(1196,656,1204,1008,STEEL_DARK)
        for y in range(661,1008,9):p.rect(1198,y,1206,y+2,STEEL_LIGHT)
        _grated_deck(p,1120,1280,FLOOR,10)
        _metal_panel(p,1172,600,1228,625,NAVY,PLAZA_INK)
        p.poly([(1187,614),(1200,603),(1213,614),(1204,614),(1204,621),(1196,621),(1196,614)],GOLD_LIGHT)
        _rivet(p,1177,605,1.3);_rivet(p,1223,605,1.3)
    _plaza_layer(c,draw)


def baggage_lift(c, _kit):
    """Moving platform art: retain the existing x12..164, y20..46 envelope."""
    def draw(p):
        _grated_deck(p,12,164,20,8)
        _metal_panel(p,12,28,164,40,NAVY)
        p.rect(15,30,161,32,BRONZE)
        for x in (22,154):
            _rivet(p,x,35,2)
        for x in (18,146):
            p.poly([(x,39),(x+12,39),(x+8,46),(x+4,46)],STEEL_DARK)
            p.poly([(x+2,40),(x+10,40),(x+7,44),(x+5,44)],STEEL)
        p.rect(69,33,107,38,STEEL_DARK)
        p.rect(72,34,104,37,SCREEN_LIGHT)
        for x in (81,88,95):p.rect(x,34,x+1,37,SCREEN)
    _plaza_layer(c,draw)


# Local freight frames. Place by the left edge of the box and its bottom;
# unlike the structural scenery these can be reused at any room coordinate.
FREIGHT_CRATE_FRAME = (0,0,68,64)
FREIGHT_SMALL_FRAME = (0,0,56,48)
FREIGHT_CASE_FRAME = (0,0,68,52)


def _freight_wood(p,w,h):
    x,y=4,4
    _outline(p,[(x,y+5),(x+6,y),(x+w,y),(x+w,y+h-1),(x,y+h-1)],(160,115,76),PLAZA_INK,1.4)
    p.poly([(x,y+5),(x+6,y),(x+w,y),(x+w-5,y+5)],(201,154,105))
    p.rect(x+w-8,y+5,x+w,y+h,(121,83,61))
    p.rect(x+4,y+7,x+w-8,y+h-5,(130,88,58))
    for i in range(3):
        a=x+6+(w-17)*i/3;b=x+6+(w-17)*(i+1)/3
        p.rect(a,y+8,b-1,y+h-6,(172+i*7,123+i*4,79+i*3))
        p.line([(a+1,y+13),(a+1,y+h-10)],.8,(205,156,110))
    # Diagonal brace and metal corners.
    p.line([(x+5,y+h-5),(x+w-10,y+8)],7,WOOD_DARK)
    p.line([(x+5,y+h-6),(x+w-10,y+7)],4,(192,141,92))
    for xx in (x+1,x+w-7):
        for yy in (y+5,y+h-8):
            p.rect(xx,yy,xx+6,yy+7,STEEL_DARK)
            p.rect(xx+1,yy+1,xx+5,yy+2,STEEL_LIGHT)
            _rivet(p,xx+3,yy+4,1.3)
    p.rect(x+9,y+8,x+20,y+16,PAPER)
    p.line([(x+11,y+11),(x+18,y+11)],1,BRONZE_DARK)


def freight_crate(c,k):
    _plaza_layer(c,lambda p:_freight_wood(p,60,56))


def freight_crate_small(c,k):
    _plaza_layer(c,lambda p:_freight_wood(p,48,40))


def freight_case(c,k):
    def draw(p):
        _metal_panel(p,4,4,64,48,NAVY)
        p.rect(7,9,61,13,STEEL_DARK)
        p.rect(7,10,61,11.5,STEEL_LIGHT)
        for x in (10,54):
            p.rect(x,5,x+4,47,BRONZE_DARK)
            p.rect(x,6,x+1.2,46,GOLD)
        _metal_panel(p,19,16,49,32,SCREEN,PLAZA_INK)
        p.rect(22,19,46,29,(70,162,183))
        p.line([(24,24),(29,24),(33,20),(37,26),(43,23)],1.5,SCREEN_LIGHT)
        for x in (18,50):_rivet(p,x,41,2)
        _triangle(p,34,40,5,GOLD_LIGHT)
    _plaza_layer(c,draw)


# ---------------------------------------------------------------------------
# Lost Baggage. Structure is room-coordinate art; equipment and luggage
# use local frames. The top/foot anchors are shared with authority/props.py.
# ---------------------------------------------------------------------------

BAGGAGE_CONVEYOR_FRAME = (0, 0, 828, 48)
BAGGAGE_CONVEYOR_LEFT = 4
BAGGAGE_CONVEYOR_TOP = 4
BAGGAGE_CONVEYOR_FOOT = 44
BAGGAGE_CART_FRAME = (0, 0, 118, 82)
BAGGAGE_CART_LEFT = 4
BAGGAGE_CART_FOOT = 78
BAGGAGE_CART_LOAD = 30
BAGGAGE_CLAW_FRAME = (0, 0, 408, 192)
BAGGAGE_LAMP_FRAME = (0, 0, 48, 26)
BAGGAGE_LAMP_X = 24
BAGGAGE_LAMP_MOUNT = 4
BAGGAGE_LAMP_GLASS = 16
BAGGAGE_NEST_FRAME = (0, 0, 80, 52)
BAGGAGE_NEST_FOOT = 48
BAGGAGE_SHELF_FRAME = (0, 0, 288, 198)
BAGGAGE_COUNTER_FRAME = (0, 0, 316, 82)
BAGGAGE_COUNTER_FOOT = 78
BAGGAGE_BELL_FRAME = (0, 0, 34, 24)
BAGGAGE_BELL_FOOT = 20


def _baggage_wall(x0, x1):
    """Quiet recessed wall panels; both halves draw the same world lattice."""
    def draw(c, k):
        top, g = FLOOR + 64, HALL_FLOOR
        def paint(p):
            p.rect(x0, top, x1, g, (49, 57, 77))
            # Each arch is a shallow recess, not a hole in the room wall.
            for x in range(40, 2384, 360):
                a, b = x, x + 300
                p.arch(a, top+30, b, g-24, (70, 80, 105))
                p.arch(a+9, top+39, b-9, g-24, (38, 46, 66))
                p.arch(a+14, top+44, b-14, g-24, (43, 51, 73))
                cx=(a+b)/2
                for i in range(12):
                    q=math.pi*i/12
                    r=math.pi*(i+1)/12
                    def arc(t, rad):return (cx+rad*math.cos(t),top+180-rad*math.sin(t))
                    p.line([arc(q,142),arc(r,142)],1.5,(83,93,119))
                    p.line([arc(q,141),arc(q,149)],1.2,(33,40,57))
                for yy in (top+194,top+234,top+274):
                    p.rect(a+16,yy,b-16,yy+2,(56,65,88))
                    p.rect(a+16,yy+2,b-16,yy+3,(35,42,61))
                for xx in (a+16,b-16):
                    p.rect(xx-1,top+183,xx+1,g-25,(64,73,97))
                # Two bolted piers per bay, a repeating maintenance rail.
                px=b+25
                p.rect(px-10,top,px+10,g,(39,46,65))
                p.rect(px-7,top+18,px-3,g-12,(78,85,104))
                for yy in (top+34,top+128,top+228,g-16):
                    p.ellipse(px,yy,2.5,2.5,(96,100,112))
            p.rect(x0,top,x1,top+18,(31,38,54))
            p.rect(x0,top+18,x1,top+21,(75,83,104))
            p.rect(x0,g-23,x1,g,(34,41,57))
            p.rect(x0,g-23,x1,g-20,(83,89,105))
        # Clip global repeating lattice to the original wall extent. Both
        # frames overlap by design; no seam depends on random numbers.
        # Drawing in the larger frame otherwise lets an arch cross its edge.
        _plaza_layer(c,paint)
        c.alpha *= c.mask(box(x0,top,x1,g))
    return draw


def baggage_hall(c, k):
    """Structural columns only; the machinery no longer lives in this prop."""
    top, g = FLOOR+64, HALL_FLOOR
    def draw(p):
        for x in (380,1100):
            _metal_panel(p,x-11,top+4,x+11,g,STEEL_DARK)
            p.rect(x-7,top+7,x-3,g-10,(102,115,145))
            p.rect(x+4,top+8,x+9,g-8,(30,38,57))
            for y in (top+7,top+105,top+215,g-14):
                _metal_panel(p,x-17,y,x+17,y+8,STEEL)
                for xx in (x-11,x+11):_rivet(p,xx,y+4,1.6)
    _plaza_layer(c,draw)


def baggage_ceiling_lamp(c,k):
    """Ceiling fixture only: light radius and color belong to the level."""
    def draw(p):
        _metal_panel(p,4,4,44,10,STEEL_DARK)
        _outline(p,[(7,10),(41,10),(36,20),(12,20)],NAVY,PLAZA_INK,1.)
        p.poly([(13,12),(35,12),(32,19),(16,19)],BRONZE)
        p.rect(16,14,32,19,GOLD_LIGHT)
        p.rect(18,15,30,18,(255,250,218))
        for x in (10,38):_rivet(p,x,8,1.2)
    _plaza_layer(c,draw)


def baggage_conveyor(c,k):
    """820-unit conveyor, with an uninterrupted top at local y=4."""
    a=BAGGAGE_CONVEYOR_LEFT; b=a+(CONVEYOR[1]-CONVEYOR[0]); y=BAGGAGE_CONVEYOR_TOP; g=BAGGAGE_CONVEYOR_FOOT
    def draw(p):
        # Support frames and drive/motor enclosures under the belt.
        for x in range(a+12,b-10,80):
            p.rect(x-4,y+20,x+8,g,STEEL_DARK)
            p.rect(x-2,y+22,x+1,g-2,STEEL_LIGHT)
            p.rect(x-8,g-4,x+12,g,IRON)
        for x in (a+18,b-48):
            _metal_panel(p,x,y+19,x+30,g-2,NAVY)
            for yy in range(y+24,g-4,4):p.line([(x+5,yy),(x+23,yy)],1.,STEEL_DARK)
        p.rect(a,y+8,b,y+28,IRON)
        p.rect(a+2,y+10,b-2,y+25,STEEL)
        # Roller ends and continuous rubber band, no fake moving belt.
        for x in range(a+16,b-8,32):
            p.ellipse(x,y+19,8,8,STEEL_DARK)
            p.ellipse(x,y+19,6.3,6.3,BRONZE_DARK)
            p.ellipse(x,y+19,4.7,4.7,BRONZE)
            p.ellipse(x,y+19,2,2,IRON)
            p.line([(x-3,y+16),(x+1,y+15)],1.,GOLD_LIGHT)
        p.rect(a,y,b,y+9,(48,54,67))
        p.rect(a,y,b,y+2,(153,165,181))
        for x in range(a+4,b-3,13):p.rect(x,y+3,x+2,y+8,(81,89,105))
        p.rect(a,y+27,b,y+30,NAVY)
        p.rect(a,y+27,b,y+28.5,BRONZE)
        for x in (a+4,b-4):_rivet(p,x,y+23,2)
    _plaza_layer(c,draw)


def baggage_claw(c,k):
    """Fixed gantry with a visibly articulated arm, wrist and opposed jaws."""
    def draw(p):
        _metal_panel(p,4,4,404,18,STEEL_DARK)
        p.rect(6,6,402,9,STEEL_LIGHT)
        p.rect(6,13,402,16,BRONZE_DARK)
        for x in range(20,400,38):_rivet(p,x,11,2)
        _metal_panel(p,181,17,227,40,NAVY)
        p.rect(187,21,221,25,BRONZE)
        p.rect(201,29,207,77,STEEL_LIGHT)
        p.rect(196,40,212,72,STEEL_DARK)
        p.rect(199,42,203,70,STEEL_LIGHT)
        # Arms are mechanical beams around the two old joint centers.
        points=((204,74),(244,114),(224,154))
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);nx,ny=-dy/l,dx/l
            poly=[(a[0]+nx*7,a[1]+ny*7),(b[0]+nx*7,b[1]+ny*7),
                  (b[0]-nx*7,b[1]-ny*7),(a[0]-nx*7,a[1]-ny*7)]
            _outline(p,poly,BRONZE,BRONZE_DARK,1.5)
            p.line([(a[0]+nx*3,a[1]+ny*3),(b[0]+nx*3,b[1]+ny*3)],2.,GOLD_LIGHT)
        # Cable follows the arm and plugs into the wrist.
        p.line([(211,39),(214,65),(254,108),(252,122),(230,153)],2.8,IRON)
        for x,y in points:
            p.ellipse(x,y,10,10,IRON)
            p.ellipse(x,y,8,8,STEEL)
            p.ellipse(x-1,y-1,4.5,4.5,BRONZE)
            p.ellipse(x-1,y-1,2,2,GOLD_LIGHT)
        _metal_panel(p,213,153,235,165,NAVY)
        p.rect(220,157,228,161,SCREEN_LIGHT)
        for sign in (-1,1):
            x=224+sign*8
            poly=[(x,160),(224+sign*22,173),(224+sign*17,186),
                  (224+sign*9,186),(224+sign*13,175),(x-2*sign,166)]
            _outline(p,poly,STEEL_LIGHT,IRON,1.2)
            p.line([(224+sign*16,173),(224+sign*13,183)],2.,STEEL_DARK)
            _rivet(p,x,162,2.)
    _plaza_layer(c,draw)


def baggage_cart(c,k):
    """Empty 110-unit wheeled tub. Place cargo behind the rim separately."""
    a=BAGGAGE_CART_LEFT; b=a+110; g=BAGGAGE_CART_FOOT
    def draw(p):
        # A rear pair of wheels inset from the foreground pair.
        for x in (a+19,b-19):
            p.ellipse(x,g-9,7,8,STEEL_DARK)
        for x in (a+12,b-12):
            p.line([(x,g-24),(x,g-9)],6.,IRON)
            p.ellipse(x,g-8,8,8,IRON)
            p.ellipse(x,g-8,5,5,STEEL)
            p.ellipse(x,g-8,2.5,2.5,BRONZE)
        # Push handle above the rear left; tub front does not hide the load
        # above its rim. The load anchor is four units below the rim.
        p.line([(a+7,g-15),(a+3,g-62),(a-1,g-67),(a+15,g-67)],4,IRON)
        p.line([(a+3,g-66),(a+14,g-66)],2.,GOLD)
        _outline(p,[(a,g-52),(b,g-52),(b-6,g-16),(a+6,g-16)],STEEL,IRON,1.5)
        p.poly([(a+5,g-49),(b-5,g-49),(b-11,g-35),(a+9,g-35)],(105,122,155))
        p.poly([(a+9,g-34),(b-10,g-34),(b-7,g-17),(a+7,g-17)],STEEL_DARK)
        p.rect(a,g-52,b,g-47,IRON)
        p.rect(a+1,g-52,b-1,g-50,STEEL_LIGHT)
        for x in (a+13,b-13):
            p.line([(x,g-46),(x,g-19)],2.5,BRONZE_DARK)
            _rivet(p,x,g-24,2)
        _metal_panel(p,a+36,g-43,b-36,g-27,NAVY)
        _triangle(p,(a+b)/2,g-35,6,GOLD_LIGHT)
    _plaza_layer(c,draw)


# Width, height and material of five reusable luggage shapes. All frames
# have four units left padding, ten above (including the handle), four below.
BAGGAGE_CASES = {
    "valise": (50,32,MAROON,"leather"),
    "roller": (40,40,(65,88,145),"ribbed"),
    "trunk": (56,30,(180,134,67),"trunk"),
    "canvas_case": (44,36,(86,123,100),"canvas"),
    "tech_case": (60,28,(57,63,77),"tech"),
}


def _luggage(w,h,color,style):
    def draw(c,k):
        def paint(p):
            a,b=4,4+w;y=10;g=10+h;cx=(a+b)/2
            foot=g
            if style=="ribbed":
                g-=4
                for x in (a+7,b-7):
                    p.ellipse(x,foot-3,3,3,IRON)
                    p.ellipse(x,foot-3,1.5,1.5,STEEL_LIGHT)
            dark=scale(color,.58);hi=mix(color,PAPER,.24)
            # Handle with a real open gap, and a solid mounting bracket.
            p.line([(cx-w*.14,y+2),(cx-w*.14,y-5),(cx+w*.14,y-5),(cx+w*.14,y+2)],3.4,IRON)
            p.line([(cx-w*.12,y-6),(cx+w*.12,y-6)],1.,BRONZE)
            r=min(5.,h*.16)
            pts=[(a,y+r),(a+r,y),(b-r,y),(b,y+r),(b,g-r),(b-r,g),(a+r,g),(a,g-r)]
            _outline(p,pts,color,dark,1.)
            p.poly([(a+2,y+r),(a+r,y+2),(b-r,y+2),(b-2,y+r),(b-8,y+r+5),(a+4,y+r+5)],hi)
            p.poly([(b-8,y+r+5),(b-2,y+r),(b-2,g-r),(b-r,g-1),(b-8,g-1)],dark)
            p.line([(a+4,g-4),(b-9,g-4)],1.2,dark)
            if style in ("leather","trunk","canvas"):
                for x in (a+w*.22,b-w*.24):
                    p.rect(x-2,y+1,x+2,g-1,dark)
                    p.rect(x-1.5,y+2,x+1,g-2,BRONZE if style=="trunk" else hi)
                    p.rect(x-3,y+h*.38,x+3,y+h*.38+5,BRONZE_DARK)
                    p.rect(x-2,y+h*.38+1,x+2,y+h*.38+4,GOLD)
                p.line([(a+3,y+h*.66),(b-8,y+h*.66)],.9,dark)
                if style=="canvas":
                    # A stitched pocket distinguishes canvas from rigid luggage.
                    p.poly([(a+5,y+11),(b-10,y+11),(b-10,g-5),(a+5,g-5)],mix(color,hi,.24))
                    for xx in range(a+7,b-11,4):p.line([(xx,g-7),(xx+2,g-7)],.7,hi)
                    p.line([(a+6,y+12),(b-11,y+12)],1.1,dark)
            else:
                for yy in range(y+9,g-5,5):
                    p.line([(a+4,yy),(b-10,yy)],1.5,dark)
                    p.line([(a+4,yy-1),(b-10,yy-1)],.8,hi)
                for x in (a+5,b-10):p.rect(x-2,y+4,x+2,y+9,STEEL_LIGHT)
            if style=="tech":
                p.rect(cx-6,y+8,cx+8,y+16,IRON)
                p.rect(cx-3,y+10,cx+5,y+13,SCREEN_LIGHT)
            else:
                # Individual paper baggage tag, deliberately no baked writing.
                p.line([(cx+w*.14,y+1),(cx+w*.20,y+9)],1.,BRONZE_DARK)
                _outline(p,[(cx+w*.15,y+7),(cx+w*.32,y+9),(cx+w*.28,y+18),(cx+w*.11,y+16)],PAPER,BRONZE_DARK,.7)
        _plaza_layer(c,paint)
    return draw


def baggage_nest(c,k):
    """Primeval luggage: a woven nest with the original single speckled egg."""
    def draw(p):
        x,y=40,36
        p.ellipse(x,y,35,12,(94,69,45))
        p.ellipse(x,y-4,31,10,(148,111,67))
        p.ellipse(x,y-5,23,6,(83,64,49))
        p.ellipse(x+4,23,12,18,(159,160,132))
        p.ellipse(x+3,21,11,17,(236,233,201))
        p.ellipse(x-1,15,4,7,(255,249,220))
        for dx,dy,r in ((-4,-5,1.5),(6,3,2),(0,9,1.3),(5,-8,1.2),(-6,6,1.1)):
            p.ellipse(x+4+dx,23+dy,r,r,(121,149,104))
        # Foreground weave crosses the base of the egg.
        p.poly([(5,y),(13,y+6),(27,y+10),(40,y+12),(55,y+10),(69,y+5),(75,y),
                (64,y-1),(45,y+4),(26,y+3),(14,y-2)],(143,103,62))
        rng=c.rand('nest_weave')
        for i in range(23):
            xx=8+i*2.8; f=1-abs(xx-40)/35
            yy=y+8*f
            p.line([(xx-5,yy-4),(xx+3,yy),(xx+7,yy-5)],1.4,rng.choice([(194,145,85),(111,77,49),(158,116,72)]))
        for i in range(6):
            p.line([(10+i*3,y-3),(22+i*4,y-8)],1.5,(190,148,92))
    _plaza_layer(c,draw)


def baggage_shelf(c,k):
    """A curated lost-property display. Shelved luggage is placed separately."""
    def draw(p):
        _metal_panel(p,4,4,284,194,STEEL_DARK)
        p.rect(12,10,276,188,(48,53,72))
        # Wooden shelf planks, on the same three original display lines.
        for y in (44,94,144):
            p.rect(12,y,276,y+6,WOOD_DARK)
            p.rect(12,y,276,y+2,(186,139,90))
            for x in (22,266):_rivet(p,x,y+3,1.3)
        for x in (8,280):
            p.rect(x-3,4,x+3,194,BRONZE_DARK)
            p.rect(x-2,7,x-1,190,GOLD)
        y=44
        # Pirate hat: shaped brim, crown and small badge.
        _outline(p,[(23,y-1),(18,y-7),(26,y-11),(34,y-23),(48,y-29),(59,y-21),(69,y-10),(76,y-7),(72,y-1)],(37,36,44),IRON,1.2)
        p.line([(24,y-7),(44,y-4),(68,y-7)],2.,BRONZE)
        _triangle(p,48,y-16,5,PAPER)
        # Sealed noodle jar; the curved specimen is visible behind glass.
        _outline(p,[(104,y-31),(126,y-31),(130,y-25),(130,y-3),(126,y),(104,y),(100,y-3),(100,y-25)],(112,160,172),STEEL_DARK,1.)
        p.rect(103,y-34,127,y-29,BRONZE)
        p.line([(106,y-25),(106,y-6)],2.,(190,225,225))
        p.line([(112,y-7),(120,y-13),(111,y-22),(123,y-25)],3.,(240,211,120))
        # Umbrella, leaning against the display rather than floating.
        _outline(p,[(152,y-24),(158,y-34),(172,y-42),(185,y-34),(192,y-24)],MAROON,WOOD_DARK,.9)
        p.line([(172,y-41),(164,y-24)],1.,(185,81,99))
        p.line([(172,y-24),(172,y-3),(177,y),(181,y-4)],2.,BRONZE)
        y=94
        _outline(p,[(32,y),(52,y),(49,y-24),(35,y-24)],BRONZE_DARK,IRON,1.)
        p.rect(36,y-22,48,y-6,GOLD_LIGHT)
        p.rect(39,y-20,45,y-8,(255,240,189))
        p.line([(33,y-25),(42,y-33),(51,y-25)],2.,BRONZE)
        p.line([(35,y-24),(35,y-4),(49,y-4),(49,y-24)],2.,IRON)
        # Scabbard, grip and crossguard, all on one inclined axis.
        p.line([(82,y-5),(169,y-28)],8.,WOOD_DARK)
        p.line([(83,y-6),(168,y-29)],2.,(168,120,74))
        p.line([(165,y-35),(170,y-21)],3.,GOLD)
        p.line([(169,y-29),(190,y-35)],5.,IRON)
        p.line([(173,y-31),(188,y-36)],1.,BRONZE)
        # A cloud that is legally luggage. Soft pale forms, no explanatory text.
        for xx,yy,rx,ry in ((216,y-13,16,10),(231,y-20,19,14),(248,y-15,17,11)):
            p.ellipse(xx,yy,rx,ry,(180,192,211))
            p.ellipse(xx-1,yy-2,rx-2,ry-2,(232,237,244))
        p.line([(208,y-8),(254,y-8)],1.3,(174,190,214))
    _plaza_layer(c,draw)


def baggage_counter(c,k):
    def draw(p):
        a,b,y,g=4,312,4,78
        p.rect(a+5,y+5,b-5,g,WOOD_DARK)
        p.rect(a+9,y+8,b-9,g-7,WOOD)
        for x in (a+15,a+109,a+203):
            _metal_panel(p,x,y+12,x+90,g-10,NAVY,BRONZE_DARK)
            p.rect(x+6,y+18,x+84,g-16,(54,68,108))
            p.line([(x+8,y+20),(x+82,y+20)],1.,NAVY_LIGHT)
        p.rect(a+10,g-8,b-10,g,IRON)
        p.rect(a+10,g-8,b-10,g-6,BRONZE)
        p.rect(a,y,b,y+7,BRONZE_DARK)
        p.rect(a,y,b,y+2,(223,184,124))
        p.rect(a+1,y+2,b-1,y+5,(180,134,83))
        _triangle(p,(a+b)/2,y+39,11,GOLD_LIGHT)
    _plaza_layer(c,draw)


def baggage_bell(c,k):
    def draw(p):
        x=17;g=BAGGAGE_BELL_FOOT
        p.ellipse(x,g-2,13,2,BRONZE_DARK)
        p.ellipse(x,g-4,11,3,IRON)
        p.ellipse(x,g-8,10,7,BRONZE)
        p.ellipse(x-1,g-9,8,5,GOLD)
        p.ellipse(x-3,g-12,3,2,GOLD_LIGHT)
        p.rect(x-2,g-18,x+2,g-12,BRONZE_DARK)
        p.ellipse(x,g-18,3,1.5,GOLD_LIGHT)
    _plaza_layer(c,draw)


# ---------------------------------------------------------------------------
# Authority Plaza
# ---------------------------------------------------------------------------


def clock_arcade(c, k):
    """The plaza's great clock, stone arch, balcony, stair and bookstall."""
    b0,b1,top = BALCONY
    ax=(b0+b1)/2
    def draw(p):
        # The clock is mounted against the recessed vault. The stone ring
        # and the clock have different centres, leaving room for the lectern.
        spring=300
        rx=(b1-b0)/2
        def arch(a,r):
            return (ax+(rx-r)*math.cos(a),spring-(150-r*.76)*math.sin(a))
        inn=[arch(math.pi*i/60,45) for i in range(61)]
        p.poly(inn+[(b0+45,top),(b1-45,top)],(91,86,110))
        # Deliberately subdued panel seams behind the clock and NPC.
        for xx in range(b0+56,b1-45,52):
            p.line([(xx,305),(xx,top)],1.2,(77,73,99))
        for yy in (329,371,413):
            p.line([(b0+45,yy),(b1-45,yy)],1.4,(110,102,123))
        for x,foot in ((b0,FLOOR),(b1-50,top)):
            p.rect(x,291,x+50,foot,STONE_MID)
            p.rect(x+3,304,x+47,foot-12,STONE)
            p.rect(x+6,310,x+11,foot-20,STONE_LIGHT)
            p.rect(x+39,310,x+47,foot-20,STONE_MID)
            for dx in (17,27,37):
                p.rect(x+dx,312,x+dx+2,foot-22,STONE_SHADE)
                p.rect(x+dx+2,312,x+dx+3.2,foot-22,STONE_LIGHT)
            _moulding(p,x-2,x+52,291,15)
            _moulding(p,x-2,x+52,foot-15,15,STONE_MID)
        # Individually cut voussoirs and a gold-trimmed inner stone band.
        for i in range(19):
            a,b=math.pi*i/19,math.pi*(i+1)/19
            pts=[arch(a+(b-a)*j/5,0) for j in range(6)]
            pts += [arch(b-(b-a)*j/5,45) for j in range(6)]
            color=mix(STONE,STONE_LIGHT,.18+.14*math.sin((a+b)/2))
            _outline(p,pts,color,STONE_SHADE,1.2)
            p.line([arch(a+.007,3),arch((a+b)/2,3),arch(b-.007,3)],1.5,STONE_LIGHT)
        p.line([arch(math.pi*i/80,43) for i in range(81)],2.2,STONE_SHADE)
        p.line([arch(math.pi*i/80,39) for i in range(81)],1.7,STONE_LIGHT)
        _outline(p,[(ax-13,150),(ax+13,150),(ax+11,187),(ax-11,187)],STONE_LIGHT,STONE_SHADE,1.5)
        _triangle(p,ax,169,9,BRONZE)
        # The clock itself has a machined brass bezel, raised rim, tick ring,
        # faceted hands and central pin, rather than a flat dark disk.
        cx,cy,r=ax-30,320,90
        p.ellipse(cx+2,cy+3,r+13,r+13,PLAZA_INK)
        p.ellipse(cx,cy,r+11,r+11,BRONZE_DARK)
        p.ellipse(cx-1,cy-1,r+8,r+8,GOLD)
        p.ellipse(cx,cy,r+4,r+4,BRONZE)
        p.ellipse(cx,cy,r,r,(33,42,66))
        p.ellipse(cx,cy,r-5,r-5,NAVY)
        p.ring(cx,cy,r-8,1.8,BRONZE)
        p.ring(cx,cy,r-21,1.2,(85,94,128))
        for i in range(60):
            a=math.tau*i/60-math.pi/2
            outer=r-12; inner=r-(26 if i%5==0 else 17)
            pts=[(cx+inner*math.cos(a),cy+inner*math.sin(a)),
                 (cx+outer*math.cos(a),cy+outer*math.sin(a))]
            p.line(pts,3.2 if i%5==0 else 1.2,GOLD_LIGHT if i%5==0 else BRONZE)
        for dx,dy,w in ((52,-36,4.3),(-10,-70,3.1)):
            n=math.hypot(dx,dy);nx=-dy/n;ny=dx/n
            pts=[(cx-dx*.10+nx*w,cy-dy*.10+ny*w),
                 (cx+dx*.67+nx*w*.68,cy+dy*.67+ny*w*.68),
                 (cx+dx,cy+dy),(cx+dx*.67-nx*w*.68,cy+dy*.67-ny*w*.68),
                 (cx-dx*.10-nx*w,cy-dy*.10-ny*w)]
            _outline(p,pts,GOLD_LIGHT,BRONZE_DARK,1.1)
        p.ellipse(cx,cy,8,8,BRONZE_DARK)
        p.ellipse(cx-1,cy-1,5.5,5.5,GOLD_LIGHT)
        p.ellipse(cx-1,cy-1,2,2,BRONZE)
        # Main platform and rear balustrade. Its cap is the collision line.
        _moulding(p,b0,b1,top,22)
        _plaza_rail(p,b0,b1,top)
        # Authority lectern and its lit terminal, with no fictional text.
        _outline(p,[(370,top),(430,top),(424,top-50),(376,top-50)],WOOD_DARK,PLAZA_INK,1.5)
        p.poly([(375,top-4),(411,top-4),(408,top-48),(381,top-48)],WOOD)
        p.rect(381,top-40,418,top-10,NAVY)
        _triangle(p,400,top-26,9,GOLD_LIGHT)
        _outline(p,[(364,top-51),(436,top-51),(436,top-60),(364,top-56)],(190,143,92),WOOD_DARK,1.5)
        _outline(p,[(377,top-61),(423,top-61),(420,top-70),(380,top-70)],STEEL_DARK,PLAZA_INK,1)
        p.poly([(381,top-63),(419,top-63),(417,top-68),(383,top-68)],GLASS)
        # Floating steps are supported from the wall by iron brackets.
        for a,b,y in PLAZA_STEPS:
            p.line([(a+10,y+36),(a+38,y+16)],5,STEEL_DARK)
            _moulding(p,a,b,y,16)
        # Rails follow the two existing stair treads; short posts support
        # each handrail instead of leaving a floating metal line.
        for a,b,y in PLAZA_STEPS:
            for x in (a+9,b-9):
                p.line([(x,y-32),(x,y)],3.2,IRON)
                p.ellipse(x,y-33,3,3,BRONZE)
            p.line([(a+7,y-32),(b-7,y-32)],3.1,BRONZE)
        p.line([(b1-8,top-32),(529,480)],3.1,BRONZE)
        p.line([(591,480),(609,544)],3.1,BRONZE)
        # Bookstall under the balcony: shelves, panels, real striped cloth.
        p.rect(84,top+94,296,FLOOR,WOOD_DARK)
        p.rect(89,top+100,291,FLOOR-48,(66,46,49))
        rng=c.rand('books_v2')
        for y in (FLOOR-84,FLOOR-50):
            for x in range(96,284,9):
                h=rng.uniform(13,27)
                col=rng.choice([MAROON,NAVY,(70,110,80),(200,160,80),(150,140,130)])
                p.rect(x,y-h,x+7,y,col)
                p.rect(x+1,y-h+4,x+6,y-h+6,mix(col,GOLD_LIGHT,.45))
            p.rect(91,y,289,y+4,WOOD)
        p.rect(84,FLOOR-46,296,FLOOR,WOOD)
        for x in (93,198):
            p.rect(x,FLOOR-38,x+89,FLOOR-9,WOOD_DARK)
            p.rect(x+3,FLOOR-35,x+86,FLOOR-12,(145,100,66))
            p.line([(x+5,FLOOR-33),(x+83,FLOOR-33)],1.6,TREE_LIGHT)
        p.rect(79,FLOOR-50,301,FLOOR-43,WOOD_DARK)
        p.rect(80,FLOOR-50,300,FLOOR-47,(186,135,89))
        # Awning stripes fan slightly out from the wall, finished with a
        # scalloped cloth hem.
        ay=top+70
        _outline(p,[(84,ay),(296,ay),(306,ay+30),(74,ay+30)],MAROON,PLAZA_INK,1.3)
        for i in range(12):
            a,b=84+i*212/12,84+(i+1)*212/12
            c0,c1=74+i*232/12,74+(i+1)*232/12
            col=MAROON if i%2==0 else (239,225,208)
            p.poly([(a,ay+1),(b,ay+1),(c1,ay+29),(c0,ay+29)],col)
            p.ellipse((c0+c1)/2,ay+29,(c1-c0)/2,6.5,scale(col,.85))
        p.line([(84,ay+1),(296,ay+1)],1.7,WOOD_DARK)
        _plaza_banner(p,160,top+114,top+168,30,MAROON)
    _plaza_layer(c,draw)


def clock_walk(c, k):
    """Raised masonry arcade, with transparent arch openings and iron rail."""
    x0, x1, top = CLOCK_WALK

    def draw(p):
        cap = top+17
        for left, right in ((x0+12, 764), (764, x1-14)):
            cx = (left+right)/2
            rx = (right-left)/2-25
            ry = min(70, rx*.70)
            spring = cap+24+ry
            def arc(a, r):
                return (cx+(rx+r)*math.cos(a), spring-(ry+r)*math.sin(a))
            # The inner opening is omitted from the polygon, not painted
            # a background color. The street is still visible through it.
            inner = [arc(math.pi*i/40,0) for i in range(41)]
            pts = [(left,cap),(right,cap),(right,FLOOR),
                   (cx+rx,FLOOR)] + inner + [(cx-rx,FLOOR),(left,FLOOR)]
            _outline(p,pts,STONE_MID,STONE_SHADE,1.4)
            for i in range(13):
                a, b = math.pi*i/13, math.pi*(i+1)/13
                pts = [arc(a,0),arc(b,0),arc(b,15),arc(a,15)]
                _outline(p,pts,mix(STONE,STONE_LIGHT,.30 if i in (5,6,7) else .10),STONE_SHADE,1.)
                p.line([arc(a+.016,13),arc(b-.016,13)],1.3,STONE_LIGHT)
            # Keystone and pilasters at both spring points.
            keystone = [(cx-9,spring-ry-20),(cx+9,spring-ry-20),
                        (cx+6,spring-ry+1),(cx-6,spring-ry+1)]
            _outline(p,keystone,STONE_LIGHT,STONE_SHADE,1.3)
            for x, sign in ((cx-rx,-1),(cx+rx,1)):
                a,b=sorted((x,x+sign*14))
                p.rect(a,spring,b,FLOOR,STONE)
                p.rect(b-3,spring,b,FLOOR,STONE_SHADE)
                _moulding(p,a-3,b+3,spring-3,7)
                for y in range(round(spring+16),FLOOR-16,22):
                    p.line([(a+1,y),(b-1,y)],1.1,STONE_SHADE)
                _moulding(p,a-4,b+4,FLOOR-15,15,STONE_MID)
        # Top of the balcony stays exactly at the ledge height.
        _moulding(p,x0,x1,top,21)
        p.rect(x0+2,top+8,x1-2,top+12,STONE_MID)
        for x in range(x0+16,x1-12,56):
            p.line([(x,top+7),(x,top+14)],1.2,STONE_SHADE)
        _plaza_rail(p,x0,x1,top)
    _plaza_layer(c,draw)


# ---------------------------------------------------------------------------
# Plaza finish: carved pale stone, dark iron, bronze, flowering cherry.
# ---------------------------------------------------------------------------

PLAZA_INK = (61, 51, 69)
STONE_MID = (182, 173, 190)
STONE_SHADE = (116, 110, 136)
BRONZE = (154, 113, 63)
BRONZE_DARK = (101, 76, 54)
TREE_INK = (74, 47, 56)
TREE_SHADE = (105, 65, 67)
TREE_MID = (151, 95, 83)
TREE_LIGHT = (194, 129, 104)


def _plaza_layer(c, draw):
    """Paint opaque, ordered shapes at the town canvas's supersample.

    These props contain many small flowers and carved details. Paint the
    opaque shapes directly into one isolated layer, then composite that layer
    once through the town kit. No repeated full-room float mask per flower.
    The canvas's existing alpha-correct downsample remains authoritative.
    """
    from PIL import Image, ImageDraw
    from ._town_kit import Pen

    layer = Image.new('RGBA', (c.W, c.H))
    # Opaque source-over shapes can be replaced directly; no translucent
    # brush strokes or erasure on the shared Canvas are performed here.
    draw(Pen(ImageDraw.Draw(layer), c.k, o=c.o))  # raw-draw-ok: opaque local layer
    a = np.asarray(layer)
    c.paint(a[:, :, 3].astype(np.float32) / 255., a[:, :, :3])


def _outline(p, pts, color, edge=PLAZA_INK, width=2.):
    p.poly(pts, color)
    p.line(pts + [pts[0]], width, edge)


def _triangle(p, x, y, r, color=GOLD):
    pts = [(x + r*math.cos(math.radians(a)), y - r*math.sin(math.radians(a)))
           for a in (90, 210, 330)]
    p.line(pts + [pts[0]], max(1.5, r*.22), color)


def _moulding(p, x0, x1, y, h, base=STONE):
    # Upper edge is the actual walk line when this is a platform cap.
    p.rect(x0, y, x1, y+h, base)
    p.rect(x0, y, x1, y+2.6, STONE_LIGHT)
    p.rect(x0, y+h*.67, x1, y+h, STONE_SHADE)
    p.rect(x0+1, y+3.5, x1-1, y+h*.48, mix(base, STONE_LIGHT, .45))


def _plaza_rail(p,x0,x1,top):
    # Low, open wrought-iron balustrade. Each vertical is tied into
    # the rail and the stone cap; gold is reserved for the brightwork.
    for x in range(x0+14,x1-12,24):
        p.line([(x,top-32),(x,top)],3.2,IRON)
        p.line([(x-1,top-30),(x-1,top-2)],.9,STEEL_LIGHT)
        if (x-x0)//24%2==0:
            pts=[(x,top-26),(x+6,top-18),(x,top-10),(x-6,top-18)]
            p.line(pts+[pts[0]],1.4,BRONZE)
    p.rect(x0+4,top-35,x1-10,top-30,BRONZE_DARK)
    p.rect(x0+4,top-35,x1-10,top-33,GOLD_LIGHT)
    for x in (x0+12,(x0+x1)/2,x1-12):
        p.rect(x-4,top-40,x+4,top,IRON)
        p.rect(x-5,top-5,x+5,top,BRONZE_DARK)
        p.ellipse(x,top-43,5,5,BRONZE)
        p.ellipse(x-1.2,top-44.4,2.1,2.1,GOLD_LIGHT)


def _plaza_banner(p, x, top, bottom, w, color=MAROON):
    pts = [(x-w/2, top), (x+w/2, top), (x+w/2, bottom-6),
           (x, bottom-w*.36), (x-w/2, bottom-6)]
    _outline(p, pts, color, (72, 44, 61), 1.5)
    p.poly([(x+3, top+1), (x+w/2-1, top+1), (x+w/2-1, bottom-8),
            (x, bottom-w*.36-2), (x+5, bottom-w*.5)], scale(color, .78))
    p.line([(x-w/2+3, top+5), (x-w/2+3, bottom-12),
            (x, bottom-w*.36-4), (x+w/2-3, bottom-12),
            (x+w/2-3, top+5)], 1.4, GOLD)
    p.line([(x-w*.68, top-3), (x+w*.68, top-3)], 4., BRONZE)
    for dx in (-w*.69, w*.69):
        p.ellipse(x+dx, top-3, 2.8, 2.8, GOLD_LIGHT)
    _triangle(p, x, top+(bottom-top)*.39, w*.27)


def _plaza_lamp(p, x, foot, *, bannered=False):
    """Iron civic lantern, with optional banner bracket and banner."""
    top = foot-200
    _outline(p, [(x-10, foot), (x-10, foot-9), (x-6, foot-13),
                 (x-5, foot-42), (x-3.5, top), (x+3.5, top),
                 (x+5, foot-42), (x+6, foot-13), (x+10, foot-9),
                 (x+10, foot)], IRON, PLAZA_INK, 1.3)
    p.line([(x-2.2, top+7), (x-3.5, foot-16)], 1.7, STEEL_LIGHT)
    for y in (foot-12, foot-42, top+12):
        p.rect(x-6, y, x+6, y+3, BRONZE)
        p.line([(x-5, y), (x+4, y)], 1., GOLD_LIGHT)
    # A shaped lantern rather than a flat glowing box.
    _outline(p, [(x-13, top-34), (x+13, top-34), (x+9, top-3),
                 (x+5, top+1), (x-5, top+1), (x-9, top-3)], STEEL_DARK, PLAZA_INK, 1.7)
    p.poly([(x-9, top-30), (x-1.5, top-30), (x-1.5, top-6),
            (x-6, top-6)], (255, 235, 187))
    p.poly([(x+1.5, top-30), (x+9, top-30), (x+6, top-6),
            (x+1.5, top-6)], (238, 197, 120))
    p.line([(x-8, top-28), (x-5.8, top-11)], 1.3, (255, 251, 226))
    _outline(p, [(x-17, top-34), (x-10, top-39), (x, top-48),
                 (x+10, top-39), (x+17, top-34)], NAVY, PLAZA_INK, 1.3)
    p.line([(x-12, top-35), (x, top-45), (x+11, top-35)], 1.4, STEEL_LIGHT)
    p.ellipse(x, top-49, 3, 4, GOLD)
    if bannered:
        p.line([(x, top+9), (x+43, top+9), (x+46, top+4)], 3.5, IRON)
        p.line([(x+3, top+20), (x+14, top+11)], 2.5, BRONZE_DARK)
        _plaza_banner(p, x+30, top+13, top+111, 34)


def _bench(p, x0, x1, y, foot):
    # Seat top is the ledge. The backrest is background-facing, with open
    # space between its slats; the legs terminate on the actual floor.
    for x in (x0+10, x1-10):
        p.line([(x, y-36), (x-2, y+8), (x-7, foot-3),
                (x+5, foot-3)], 5, IRON)
        p.line([(x, y+8), (x+7, foot-3)], 4, STEEL_DARK)
        p.line([(x-3, y+14), (x+3, y+28)], 2, BRONZE)
    for yy in (y-34, y-22):
        _outline(p, [(x0+4, yy), (x1-4, yy), (x1-4, yy+8),
                     (x0+4, yy+8)], WOOD, PLAZA_INK, 1.2)
        p.line([(x0+6, yy+1.5), (x1-6, yy+1.5)], 1.2, TREE_LIGHT)
    p.rect(x0, y, x1, y+9, WOOD_DARK)
    p.rect(x0, y, x1, y+3, (189, 139, 92))
    p.rect(x0+3, y+4, x1-3, y+6.5, WOOD)
    for x in (x0+10, x1-10):
        p.ellipse(x, y+5, 1.7, 1.7, GOLD)


def _branch(p, points, widths):
    """Tapered bark ribbon; points/widths are continuous world-space joints."""
    normals = []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0, i-1)], points[min(i+1, len(points)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = math.hypot(dx, dy) or 1
        normals.append((-dy/d, dx/d))

    def strip(lo, hi):
        def side(f):
            return [(x+nx*w*f, y+ny*w*f) for (x, y), (nx, ny), w
                    in zip(points, normals, widths)]
        return side(lo) + list(reversed(side(hi)))

    _outline(p, strip(-.5, .5), TREE_MID, TREE_INK, max(1.1, min(widths)*.12))
    p.poly(strip(.08, .44), TREE_SHADE)
    p.poly(strip(-.40, -.18), TREE_LIGHT)
    if max(widths) > 13:
        p.line([(x+nx*w*.02, y+ny*w*.02) for (x,y),(nx,ny),w
                in zip(points,normals,widths)], 1.2, TREE_SHADE)


# Individual flowers have a five-petal silhouette and a warm centre. The
# cluster scale is much larger than a flower: avoid an even stipple texture.
FLOWER_SHADOW = (151, 75, 116)
FLOWER_MID = (210, 118, 155)
FLOWER_PINK = (244, 171, 196)
FLOWER_PALE = (255, 218, 228)
FLOWER_WHITE = (255, 239, 235)


def _flower(p, x, y, r, angle, petal, center):
    for i in range(5):
        a = angle + math.tau*i/5
        p.ellipse(x + math.cos(a)*r*.52, y + math.sin(a)*r*.52,
                  r*.48, r*.45, petal)
    p.ellipse(x, y, r*.24, r*.22, center)


def _blossom_cluster(p, rng, x, y, rx, ry, lit):
    """An asymmetric inflorescence: shadow mass, overlapping sprays, blooms.

    The outer scallops and individual flowers share positions. No isolated
    noise or gradient fills; light falls across each local spray.
    """
    shadow = mix(FLOWER_SHADOW, FLOWER_MID, .55*lit)
    mid = mix(FLOWER_MID, FLOWER_PINK, lit*.7)
    sprays = []
    n = 11
    for i in range(n):
        a = math.tau*i/n + rng.uniform(-.13, .13)
        d = rng.uniform(.45, .76)
        sr = rng.uniform(.24, .42)
        sprays.append((x+math.cos(a)*rx*d, y+math.sin(a)*ry*d,
                       rx*sr, ry*sr*rng.uniform(.85, 1.12)))
    sprays.extend([(x-rx*.13, y-ry*.12, rx*.48, ry*.5),
                   (x+rx*.22, y+ry*.22, rx*.39, ry*.37)])
    # Separate small scallops (buds on the silhouette) with a soft but
    # definite interior shadow, then local overlapping lighter sprays.
    p.ellipse(x, y+ry*.12, rx*.72, ry*.72, shadow)
    for sx, sy, a, b in sprays:
        p.ellipse(sx, sy, a+1.6, b+1.5, shadow)
    for sx, sy, a, b in sorted(sprays, key=lambda q: q[1], reverse=True):
        l = min(1., max(0., lit+.28*(y-sy)/ry+.12*(x-sx)/rx))
        p.ellipse(sx-.8, sy-b*.12, a*.95, b*.84,
                  mix(mid, FLOWER_PALE, .32*l))
        p.ellipse(sx-a*.13, sy-b*.30, a*.7, b*.49,
                  mix(FLOWER_PINK, FLOWER_PALE, .58*l))
        # Flowers occur in loose groups with visible gaps; retain the large
        # form even when the sprite is reduced on screen.
        for _ in range(rng.randint(3, 6)):
            theta = rng.uniform(0, math.tau)
            rad = rng.uniform(.10, .77)
            fx, fy = sx+math.cos(theta)*a*rad, sy+math.sin(theta)*b*rad-b*.13
            r = rng.uniform(3.1, 6.4)
            color = mix(FLOWER_PINK, FLOWER_WHITE, rng.uniform(.12, .9)*(.55+.45*l))
            _flower(p, fx, fy, r, rng.uniform(0, math.tau), color,
                    mix((181, 91, 125), (243, 176, 121), l*.65))
        if rng.random() < .7:
            p.ellipse(sx+a*.7, sy+b*.16, 2.2, 3.5, FLOWER_PALE)


def _garden_planter(p, rng):
    p0, p1, top = PLANTER
    # Roots and clipped shrubs sit *behind* the stone cap. Its top exactly
    # matches the solid planter, even where greenery spills over its edge.
    for x in range(p0+15, p1, 23):
        y = top-rng.uniform(8, 18)
        p.ellipse(x, y, rng.uniform(15, 23), rng.uniform(12, 19), (64, 92, 73))
        p.ellipse(x-4, y-4, 13, 9, (99, 145, 91))
        for _ in range(4):
            fx, fy = x+rng.uniform(-12, 12), y+rng.uniform(-8, 5)
            _flower(p, fx, fy, rng.uniform(2.3, 3.6), rng.uniform(0, 6.28),
                    (255, 240, 220), (220, 173, 89))
    p.rect(p0, top, p1, FLOOR, STONE_MID)
    p.rect(p0+5, top+11, p1-5, FLOOR-10, STONE)
    for x in (p0+7, p0+89, p1-89, p1-7):
        p.line([(x, top+15), (x, FLOOR-12)], 1.7, STONE_SHADE)
    # Recessed rectangular panels, not a noisy stone texture.
    for a, b in ((p0+14, p0+79), (p1-79, p1-14)):
        p.rect(a, top+20, b, FLOOR-16, STONE_SHADE)
        p.rect(a+3, top+23, b-3, FLOOR-19, STONE_MID)
        p.line([(a+4, FLOOR-20), (b-4, FLOOR-20), (b-4, top+24)], 1.4, STONE_LIGHT)
    _moulding(p, p0, p1, FLOOR-8, 8, STONE_MID)
    _moulding(p, p0, p1, top, 12)
    # Bronze civic medallion with a navy face, preserving the Authority mark.
    x, y = (p0+p1)/2, top+35
    p.ellipse(x, y, 36, 20, STONE_SHADE)
    p.ellipse(x, y, 33, 18, BRONZE_DARK)
    p.ellipse(x-1, y-1, 30.5, 15.6, GOLD)
    p.ellipse(x, y, 27, 13, NAVY)
    _triangle(p, x, y+1, 11, GOLD_LIGHT)


def blossom_tree(c, k):
    """Flowering cherry in the Authority's civic garden, with real ledges."""
    rng = c.rand('blossom_tree_v2')
    ptop = PLANTER[2]

    def draw(p):
        # Back sprays are darker and have distinct lobes, with negative
        # space between the far ends. All extend from the same branching tree.
        for x, y, rx, ry, light in [
            (1007, 308, 70, 43, .25), (1085, 246, 78, 48, .47),
            (1181, 225, 87, 47, .50), (1294, 240, 85, 52, .45),
            (1402, 301, 73, 51, .30), (1387, 371, 70, 36, .19),
            (1100, 373, 82, 36, .22), (1254, 363, 81, 39, .26),
        ]:
            _blossom_cluster(p, rng, x, y, rx, ry, light)
        # Several roots merge into a curved trunk rather than a geometric Y.
        _outline(p, [(1144, 576), (1162, 565), (1178, 543), (1184, 510),
                     (1178, 478), (1155, 443), (1167, 426), (1207, 456),
                     (1224, 429), (1245, 431), (1228, 478), (1217, 508),
                     (1223, 546), (1242, 562), (1261, 576)], TREE_MID, TREE_INK, 2.7)
        p.poly([(1201, 576), (1215, 555), (1200, 526), (1196, 495),
                (1207, 465), (1223, 440), (1240, 432), (1228, 478),
                (1217, 508), (1223, 546), (1242, 562), (1261, 576)], TREE_SHADE)
        p.poly([(1155, 575), (1175, 548), (1189, 510), (1184, 481),
                (1165, 444), (1176, 441), (1196, 477), (1201, 505),
                (1192, 538), (1181, 569)], TREE_LIGHT)
        # Main limbs remain attached and run out to the individual sprays.
        for pts, widths in [
            ([(1198, 495), (1177, 450), (1133, 413), (1080, 373), (1040, 326), (992, 306)], [43, 35, 26, 19, 10, 2.5]),
            ([(1133, 413), (1122, 362), (1092, 312), (1085, 254)], [22, 15, 9, 2]),
            ([(1201, 482), (1217, 428), (1210, 376), (1176, 313), (1179, 251), (1192, 223)], [35, 28, 20, 13, 6, 2]),
            ([(1210, 376), (1245, 340), (1272, 294), (1297, 246)], [18, 14, 9, 2]),
            ([(1211, 482), (1240, 430), (1291, 401), (1345, 359), (1398, 311), (1443, 291)], [33, 28, 23, 15, 7, 2]),
            ([(1291, 401), (1340, 401), (1380, 381), (1420, 383)], [15, 11, 7, 2]),
            ([(1080, 373), (1037, 378), (997, 365)], [12, 7, 2]),
            ([(1245, 340), (1250, 303), (1240, 269)], [8, 5, 1.5]),
        ]:
            _branch(p, pts, widths)
        # Foreground flowers occlude branch tips, leaving visible limbs in
        # the gaps below the crown. Highest cluster stays in the old frame.
        for x, y, rx, ry, light in [
            (973, 315, 54, 36, .65), (1040, 282, 62, 44, .80),
            (1111, 216, 65, 39, .98), (1218, 210, 64, 35, .98),
            (1297, 268, 68, 44, .80), (1384, 260, 66, 40, .83),
            (1460, 311, 44, 34, .60), (1390, 341, 65, 37, .64),
            (1300, 349, 55, 31, .59), (1171, 305, 68, 42, .88),
            (1082, 351, 56, 36, .65), (1011, 370, 50, 27, .55),
            (1236, 385, 49, 27, .46),
        ]:
            _blossom_cluster(p, rng, x, y, rx, ry, light)
        # Bark creases, knot, and branching grain on the unobscured trunk.
        for pts in [[(1198, 570), (1204, 551), (1198, 535), (1199, 520)],
                    [(1175, 568), (1184, 551), (1189, 538)],
                    [(1229, 563), (1217, 547), (1213, 529)],
                    [(1193, 479), (1198, 495), (1194, 510)]]:
            p.line(pts, 1.8, TREE_SHADE)
        p.ellipse(1208, 529, 6, 12, TREE_INK)
        p.ellipse(1208, 529, 4, 9, TREE_SHADE)
        p.line([(1205, 522), (1203, 532), (1208, 539)], 1.2, TREE_LIGHT)
        # Broad branch with a flattened upper surface cut into its actual
        # shape. Preserve the exact bough ledge, not a hovering plank.
        b0, b1, y = BOUGH
        _outline(p, [(1075, 478), (1101, 457), (b0, y), (b1, y),
                     (1300, 438), (1334, 414), (1340, 420), (1311, 449),
                     (1281, 465), (1247, 472), (1204, 477), (1164, 470),
                     (1124, 466), (1093, 482)], TREE_MID, TREE_INK, 2.)
        p.poly([(1102, 462), (b0, y+1), (b1, y+1), (1301, 439),
                (1325, 424), (1301, 447), (1280, 454), (1122, 454)], TREE_LIGHT)
        p.line([(1095, 474), (1127, 461), (1181, 466), (1229, 466), (1279, 457), (1301, 448)], 2.1, TREE_SHADE)
        p.rect(b0, y, b1, y+2.4, (216, 157, 120))
        # The step is a small timber maintenance perch braced to the planter.
        x0, x1, y = GARDEN_PERCH
        for pts in [[(x0+8, y+12), (x0+45, ptop)],
                    [(x1-9, y+12), (x0+58, ptop)]]:
            p.line(pts, 7.5, TREE_INK)
            p.line(pts, 4.5, WOOD)
        p.rect(x0, y, x1, y+14, WOOD_DARK)
        p.rect(x0, y, x1, y+3, (195, 142, 94))
        p.rect(x0+2, y+4, x1-2, y+9, WOOD)
        for x in (x0+8, x1-8):
            p.ellipse(x, y+7, 2.2, 2.2, GOLD)
        _garden_planter(p, rng)
        # A few curved falling petals, not a regular spray of dots. Keep
        # the walkway and plaque readable; no floor-shadow artwork.
        for _ in range(26):
            x, y = rng.uniform(935, 1480), rng.uniform(390, 566)
            if 1130 < x < 1265 and y > 447:
                continue
            a = rng.uniform(0, math.tau)
            def pt(dx, dy):
                return (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
            p.poly([pt(-3, 0), pt(-1.2, -2), pt(2.1, -1.6), pt(3.8, .4),
                    pt(.5, 2.3)], FLOWER_PINK)
            p.line([pt(-1.8, -.7), pt(1.4, -.9)], .8, FLOWER_WHITE)

    _plaza_layer(c, draw)


# Standalone street furniture. Author in reusable local coordinates rather
# than baking a copy into every garden. These are static one-frame props;
# light, collision, occupancy and animation are separate runtime concerns.
# Keep the frame-relative anchors in sync with authority/props.py. The extra
# border is transparent, not part of the floor or seat collision.
BENCH_FRAME = (0, 0, 108, 80)
BENCH_LEFT = 4
BENCH_WIDTH = 100
BENCH_SEAT_Y = 40
BENCH_FOOT_Y = 76
LAMP_FRAME = (0, 0, 44, 260)
BANNER_LAMP_FRAME = (0, 0, 84, 260)
LAMP_X = 20
LAMP_FOOT_Y = 256
LAMP_GLASS_Y = LAMP_FOOT_Y - 218


def plaza_bench(c, k):
    """A 100-unit seat, 36 units above its floor; no baked occupancy."""
    _plaza_layer(c, lambda p: _bench(p, BENCH_LEFT, BENCH_LEFT + BENCH_WIDTH,
                                    BENCH_SEAT_Y, BENCH_FOOT_Y))


def plaza_lamp(c, k):
    _plaza_layer(c, lambda p: _plaza_lamp(p, LAMP_X, LAMP_FOOT_Y))


def plaza_banner_lamp(c, k):
    _plaza_layer(c, lambda p: _plaza_lamp(p, LAMP_X, LAMP_FOOT_Y, bannered=True))


def notice_board(c, k):
    """Carved civic board, with reserved clean areas for the three signs."""
    x0, x1, y0, y1 = 1640, 2000, 460, 620
    def draw(p):
        for x in (x0+24, x1-24):
            _outline(p, [(x-7,y0), (x+7,y0), (x+7,FLOOR-8), (x+13,FLOOR-8),
                         (x+13,FLOOR), (x-13,FLOOR), (x-13,FLOOR-8), (x-7,FLOOR-8)],
                     WOOD_DARK, PLAZA_INK, 1.4)
            p.line([(x-3,y1), (x-3,FLOOR-9)], 1.8, TREE_LIGHT)
        _outline(p, [(x0,y0), (x1,y0), (x1,y1), (x0,y1)], WOOD_DARK, PLAZA_INK, 2)
        p.rect(x0+5,y0+5,x1-5,y1-5,WOOD)
        p.rect(x0+12,y0+9,x1-12,y1-10,(162,127,93))
        # The text is drawn by room signs; do not bake any imitation writing.
        # Flat parchment behind all three signs, and a lower strip of pinned
        # notices. Text safe area extends to the original sign width.
        for cy in (472,512,552):
            p.rect(x0+9,cy-3,x1-9,cy+30,(109,79,64))
            p.rect(x0+10,cy-5,x1-10,cy+26,(227,210,179))
            p.line([(x0+11,cy-4),(x1-11,cy-4)],1.2,(250,234,203))
        for x in range(x0+22,x1-29,49):
            _outline(p,[(x,589),(x+34,587),(x+37,607),(x+2,609)],PAPER,(144,113,90),.9)
            p.ellipse(x+17,590,2,2,MAROON)
            p.line([(x+7,599),(x+27,597)],1,(181,151,115))
        # Roof with a shaped cornice, seams and crest.
        _outline(p,[(x0-22,y0),(x0+5,y0-30),(x1-5,y0-30),(x1+22,y0)],MAROON,PLAZA_INK,2)
        p.poly([(x0-18,y0-2),(x0+7,y0-25),(x1-7,y0-25),(x1+18,y0-2)],(150,62,79))
        for x in range(x0+12,x1-4,27):
            p.line([(x,y0-24),(x+(x-1820)*.09,y0-2)],1.1,(110,43,63))
        p.rect(x0-21,y0-4,x1+21,y0+3,WOOD_DARK)
        p.line([(x0-19,y0-4),(x1+19,y0-4)],2,GOLD)
        for x in (x0+28,x1-28):
            p.ellipse(x,y0-10,3.5,3.5,GOLD_LIGHT)
        p.ellipse(1820,y0-14,19,12,BRONZE_DARK)
        p.ellipse(1820,y0-14,16,10,NAVY)
        _triangle(p,1820,y0-14,8,GOLD_LIGHT)
    _plaza_layer(c,draw)


def manifest_portico(c, k):
    """A formal stone entrance. Door and sign remain engine-authored."""
    x0, x1 = 2120, 2340
    def draw(p):
        # Recessed opening behind the independently placed door.
        _outline(p,[(x0+19,420),(x1-19,420),(x1-19,FLOOR),(x0+19,FLOOR)],STONE_SHADE,PLAZA_INK,1.5)
        p.arch(2165,446,2295,FLOOR,(56,56,80))
        p.arch(2171,452,2289,FLOOR,(34,39,58))
        p.line([(2168,FLOOR-4),(2168,515),(2180,474),(2205,451)],3,STONE_MID)
        # Columns with shallow flutes, restrained bronze bands, and carved
        # capitals; the side shading belongs to the column itself.
        for x in (x0,x1-40):
            _outline(p,[(x+2,437),(x+38,437),(x+35,FLOOR-22),(x+5,FLOOR-22)],STONE,STONE_SHADE,1.4)
            p.poly([(x+26,439),(x+38,437),(x+35,FLOOR-22),(x+26,FLOOR-22)],STONE_MID)
            p.rect(x+7,442,x+11,FLOOR-24,STONE_LIGHT)
            for dx in (13,20,27):
                p.rect(x+dx,444,x+dx+2,FLOOR-28,STONE_SHADE)
                p.rect(x+dx+2,444,x+dx+3.4,FLOOR-28,STONE_LIGHT)
            for yy, h, inset in ((426,9,-4),(435,9,0),(FLOOR-22,9,-1),(FLOOR-13,8,-6)):
                _moulding(p,x+inset,x+40-inset,yy,h)
            p.rect(x+3,441,x+37,444,BRONZE)
        # Navy frieze with gold trim; the triangular pediment is the same
        # civic motif used on the planter and lantern banners.
        _moulding(p,x0-10,x1+10,409,21)
        p.rect(x0-6,416,x1+6,423,NAVY)
        p.line([(x0-3,416),(x1+3,416)],1.5,GOLD)
        _outline(p,[(x0-14,409),(2230,359),(x1+14,409)],STONE_LIGHT,STONE_SHADE,2)
        _outline(p,[(x0+9,404),(2230,369),(x1-9,404)],STONE,STONE_MID,1)
        p.line([(x0-6,405),(2230,363),(x1+6,405)],1.8,(255,247,237))
        p.ellipse(2230,390,17,14,BRONZE_DARK)
        p.ellipse(2230,390,14,11,NAVY)
        _triangle(p,2230,390,9,GOLD_LIGHT)
        for x in (x0+20,x1-20):
            _plaza_banner(p,x,458,548,25,NAVY)
        # Ground-level threshold only, with no invented collision step.
        p.rect(x0-8,FLOOR-6,x1+8,FLOOR,STONE_MID)
        p.line([(x0-8,FLOOR-6),(x1+8,FLOOR-6)],1.5,STONE_LIGHT)
    _plaza_layer(c,draw)


# ---------------------------------------------------------------------------
# The Manifest Office
# ---------------------------------------------------------------------------


# The Manifest Office. Static furnishings deliberately use local frames so
# other offices can place them without copying an entire room illustration.
OFFICE_CHAIR_FRAME = (0, 0, 58, 92)
OFFICE_CHAIR_LEFT = 4
OFFICE_CHAIR_WIDTH = 50
OFFICE_CHAIR_SEAT_Y = 48
OFFICE_CHAIR_FOOT_Y = 84
OFFICE_TICKET_FRAME = (0, 0, 72, 166)
OFFICE_TICKET_X = 36
OFFICE_TICKET_FOOT_Y = 158
OFFICE_BOARD_FRAME = (0, 0, 268, 148)
OFFICE_PIGEONHOLES_FRAME = (0, 0, 296, 148)
OFFICE_STAMP_FRAME = (0, 0, 76, 88)
OFFICE_COUNTER_FRAME = (0, 0, 344, 208)
OFFICE_COUNTER_LEFT = 4
OFFICE_COUNTER_TOP = 124
OFFICE_COUNTER_FOOT = 204
OFFICE_CABINET_LOW_FRAME = (0, 0, 168, 136)
OFFICE_CABINET_TALL_FRAME = (0, 0, 192, 264)
OFFICE_CABINET_LEFT = 4
OFFICE_CABINET_TOP = 4
OFFICE_TRAY_FRAME = (0, 0, 88, 52)
OFFICE_TRAY_LEFT = 4
OFFICE_TRAY_TOP = 4


def office_chair(c, k):
    """A compact, right-facing upholstered waiting chair; seat at y=48."""
    def draw(p):
        y, foot = OFFICE_CHAIR_SEAT_Y, OFFICE_CHAIR_FOOT_Y
        # Four legs, rear pair inset to suggest depth. No floor shadow.
        for x, dx in ((13, -1), (45, 1)):
            p.line([(x+4,y+4),(x+4+dx,foot-4)],3.4,STEEL_DARK)
            p.rect(x+1+dx,foot-6,x+7+dx,foot-3,BRONZE_DARK)
        p.line([(12,y+9),(46,y+9)],3.5,IRON)
        for x, dx in ((9,-2),(47,2)):
            p.line([(x,y+7),(x+dx,foot-3)],4.2,IRON)
            p.line([(x-.8,y+9),(x+dx-.8,foot-4)],1,STEEL_LIGHT)
            p.rect(x+dx-3,foot-3,x+dx+3,foot,BRONZE_DARK)
        # Rear uprights visibly meet the seat and support a curved back.
        p.line([(11,y+8),(9,18)],4,IRON)
        p.line([(19,y+4),(17,15)],3.8,BRONZE_DARK)
        _outline(p,[(7,8),(12,5),(23,7),(25,12),(23,35),(20,41),(9,43),(6,38)],NAVY,PLAZA_INK,1.5)
        _outline(p,[(10,10),(19,10),(22,14),(20,33),(17,38),(10,39)],(69,85,137),STEEL_DARK,.8)
        p.line([(10,12),(9,26),(11,35)],1.2,NAVY_LIGHT)
        p.line([(20,12),(19,34),(16,37)],.8,BRONZE)
        p.line([(14,15),(14,34)],.8,(44,59,108))
        # Thin metal seat shell, sprung blue cushion. Top is the old ledge.
        p.rect(4,y+3,54,y+11,IRON)
        p.poly([(4,y+2),(8,y),(50,y),(54,y+2),(53,y+7),(7,y+7)],NAVY)
        p.rect(8,y,50,y+1.7,NAVY_LIGHT)
        p.line([(8,y+5),(50,y+5)],1,BRONZE)
        for x in (11,48): _rivet(p,x,y+9,1.2)
    _plaza_layer(c,draw)


def office_ticket_dispenser(c, k):
    """Maroon enamel take-a-number machine, with an accessible paper slot."""
    def draw(p):
        x, g = OFFICE_TICKET_X, OFFICE_TICKET_FOOT_Y
        _outline(p,[(x-19,g),(x-19,g-5),(x-11,g-10),(x+11,g-10),(x+19,g-5),(x+19,g)],STEEL_DARK,PLAZA_INK,1)
        p.rect(x-18,g-5,x+18,g-3,BRONZE)
        p.rect(x-6,49,x+6,g-9,IRON)
        p.rect(x-4,51,x-1,g-12,STEEL_LIGHT)
        p.rect(x-8,65,x+8,72,BRONZE_DARK)
        p.rect(x-8,g-17,x+8,g-11,BRONZE)
        _outline(p,[(8,20),(13,9),(21,5),(52,5),(64,15),(64,51),(58,63),(15,63),(8,56)],MAROON,PLAZA_INK,1.8)
        p.poly([(52,7),(62,16),(62,51),(56,61),(49,61),(51,17)],(83,30,54))
        p.poly([(12,20),(17,11),(47,9),(52,15),(51,53),(14,55)],(147,52,70))
        p.line([(15,20),(20,13),(43,13)],1.5,(193,86,96))
        p.ellipse(32,28,13,13,BRONZE_DARK)
        p.ellipse(32,28,11.5,11.5,GOLD)
        p.ellipse(32,28,8.3,8.3,NAVY)
        _triangle(p,32,28,5.5,GOLD_LIGHT)
        p.rect(16,43,49,53,IRON)
        p.rect(18,44,47,47,BRONZE)
        # A roll of numbered slips, with a visible perforation and tear edge.
        _outline(p,[(24,47),(42,47),(41,71),(37,73),(33,70),(29,73),(24,70)],PAPER,BRONZE_DARK,.7)
        p.line([(26,52),(39,52)],.8,STONE_SHADE)
        for x0 in (27,30,33,36,39): p.rect(x0,62,x0+1,63,STONE_SHADE)
        for x0 in (17,49): _rivet(p,x0,57,1.3)
    _plaza_layer(c,draw)


def office_serving_board(c, k):
    """Suspended display bezel. The number itself remains the map sign."""
    def draw(p):
        for x in (34,234):
            p.rect(x-3,4,x+3,48,IRON)
            p.rect(x-1.5,4,x,46,STEEL_LIGHT)
            p.rect(x-7,4,x+7,8,BRONZE_DARK)
            p.rect(x-5,40,x+5,49,BRONZE)
        _outline(p,[(4,51),(12,44),(256,44),(264,51),(264,137),(256,144),(12,144),(4,137)],NAVY,PLAZA_INK,1.7)
        p.rect(12,49,256,55,BRONZE)
        p.rect(12,133,256,139,BRONZE_DARK)
        p.line([(13,50),(255,50)],1.2,GOLD_LIGHT)
        p.rect(16,59,252,129,STEEL_DARK)
        p.rect(21,64,247,124,(31,37,51))
        p.line([(22,123),(22,65),(246,65)],1.4,(82,92,111))
        for y in (69,75,81,87,93,99,105,111,117):
            p.line([(24,y),(244,y)],.4,(39,45,60))
        # Leave the centre empty and dark for the existing NOW SERVING label.
        for x in (17,251):
            for y in (55,133): _rivet(p,x,y,2)
        p.ellipse(134,55,4,3.4,BRONZE_DARK)
        p.ellipse(134,54.6,2.1,1.7,(255,205,110))
    _plaza_layer(c,draw)


def office_pigeonholes(c, k):
    """Wall-mounted mail sorting grid, separate from the service desk."""
    def draw(p):
        _outline(p,[(4,8),(12,4),(284,4),(292,10),(292,140),(4,140)],WOOD_DARK,PLAZA_INK,1.5)
        p.rect(8,8,288,12,(190,137,92))
        for row in range(4):
            for col in range(8):
                x,y = 10+35*col,13+31*row
                p.rect(x,y,x+33,y+29,(64,47,48))
                p.rect(x+2,y+2,x+31,y+27,(87,59,51))
                if (row*8+col)%5!=0:
                    for j in range(2+(row+col)%3):
                        a=x+4+j*4; h=8+(row*7+col*3+j*5)%11
                        _outline(p,[(a,y+25-h),(a+13,y+23-h),(a+16,y+27),(a,y+27)],PAPER if j%2 else (205,190,170),WOOD_DARK,.6)
                        p.line([(a+2,y+28-h),(a+9,y+27-h)],.65,STONE_SHADE)
                p.rect(x,y+26,x+33,y+29,WOOD)
                p.rect(x+11,y+26,x+22,y+28,BRONZE)
        p.rect(5,136,291,142,WOOD)
        p.line([(6,137),(290,137)],1.1,(186,130,81))
    _plaza_layer(c,draw)


def office_counter(c, k):
    """Local service desk; transparent partition with a real open slot."""
    x0, x1, top, g = 4, 340, OFFICE_COUNTER_TOP, OFFICE_COUNTER_FOOT
    # Glass behind the framing. The original 60x30 slot remains transparent.
    pane = c.mask(box(8,4,328,top))-c.mask(box(148,top-30,208,top))
    c.put(np.clip(pane,0,1),(181,211,231),.17)
    def draw(p):
        # The desk's old walkable cap is exactly top=124, width=336.
        _outline(p,[(8,top+5),(328,top+5),(328,g-6),(322,g),(14,g),(8,g-6)],WOOD,PLAZA_INK,1.7)
        p.rect(10,top+12,22,g-7,(170,116,76))
        p.rect(316,top+12,326,g-7,WOOD_DARK)
        for a,b in ((30,113),(123,209),(219,306)):
            p.rect(a,top+16,b,g-13,WOOD_DARK)
            p.rect(a+2,top+18,b-2,g-15,NAVY)
            p.rect(a+5,top+21,b-5,top+24,NAVY_LIGHT)
            p.line([(a+4,g-17),(a+4,top+20),(b-4,top+20)],1.1,BRONZE)
            p.line([(b-4,top+25),(b-4,g-17),(a+4,g-17)],1,STEEL_DARK)
        p.ring(166,top+44,15,1.3,GOLD)
        _triangle(p,166,top+44,10,GOLD_LIGHT)
        p.rect(14,g-8,322,g,WOOD_DARK)
        p.rect(14,g-8,322,g-6,BRONZE)
        # Recessed wooden worktop and bronze edge.
        p.rect(x0,top,x1,top+10,WOOD_DARK)
        p.rect(x0,top,x1,top+3,(200,154,105))
        p.rect(x0+2,top+3,x1-2,top+6,WOOD)
        p.line([(x0+2,top+7),(x1-2,top+7)],1.2,GOLD)
        # Partition mullions, edge seals and the metal frame around the hatch.
        for x in (8,328):
            p.rect(x-3,4,x+3,top,STEEL_DARK)
            p.rect(x-1,5,x+1,top-1,BRONZE)
        p.rect(8,4,328,9,STEEL_DARK)
        p.rect(9,5,327,6.6,BRONZE)
        p.rect(166,9,170,top-30,STEEL_DARK)
        p.line([(167,10),(167,top-31)],.9,BRONZE)
        p.line([(148,top),(148,top-30),(208,top-30),(208,top)],2.6,BRONZE_DARK)
        p.line([(149,top-28),(207,top-28)],.9,GOLD)
        # Reflections are thin, inside the two panes, not opaque fill.
        for x,y in ((28,31),(251,24)):
            p.line([(x,y+30),(x+28,y)],1.4,(201,220,236))
            p.line([(x+8,y+31),(x+30,y+8)],.8,(165,195,218))
        # Two small stacks of paperwork belong to the desk dressing.
        for x in (48,99):
            p.poly([(x,top-2),(x+7,top-10),(x+35,top-10),(x+40,top-2)],PAPER)
            p.line([(x+6,top-3),(x+35,top-3)],.8,STONE_SHADE)
    _plaza_layer(c,draw)


def office_stamp(c, k):
    """The oversized rubber stamp, detachable from the counter."""
    def draw(p):
        x,g=38,80
        _outline(p,[(9,g-7),(13,g-18),(63,g-18),(67,g-7),(67,g),(9,g)],MAROON,PLAZA_INK,1.5)
        p.rect(11,g-5,65,g-1,(175,47,54))
        p.rect(14,g-16,62,g-13,BRONZE)
        p.poly([(21,g-18),(30,32),(30,24),(46,24),(46,32),(55,g-18)],WOOD_DARK)
        p.poly([(30,29),(34,27),(34,g-19),(25,g-19)],(165,108,66))
        _outline(p,[(20,12),(26,7),(50,7),(56,13),(56,24),(49,31),(27,31),(20,24)],MAROON,PLAZA_INK,1.4)
        p.line([(24,13),(29,10),(47,10)],1.5,(193,86,96))
        p.rect(28,29,48,33,BRONZE_DARK)
        p.rect(29,29,47,30.5,GOLD)
    _plaza_layer(c,draw)


def _file_drawer(p,x0,y0,x1,y1,*,rear=False,variant=0):
    face=(67,79,109) if rear else (94,111,147)
    edge=(44,49,71) if rear else STEEL_DARK
    hi=(110,121,150) if rear else (162,174,197)
    p.rect(x0,y0,x1,y1,edge)
    p.rect(x0+1.5,y0+1.5,x1-1.5,y1-1.5,face)
    p.line([(x0+2,y1-3),(x0+2,y0+2),(x1-2,y0+2)],1.1,hi)
    cx=(x0+x1)/2;cy=(y0+y1)/2
    p.rect(cx-7,cy-8,cx+7,cy-2,BRONZE_DARK)
    p.rect(cx-5,cy-7,cx+5,cy-3,(181,176,165) if rear else PAPER)
    p.line([(cx-3,cy-5),(cx+3-variant,cy-5)],.6,STONE_SHADE)
    p.rect(cx-9,cy+2,cx+9,cy+7,edge)
    p.line([(cx-7,cy+3),(cx+7,cy+3)],1.7,BRONZE if rear else GOLD)
    p.ellipse(x1-5,cy,1.2,1.2,edge)


def filing_cabinets(c,k):
    """Fixed background drawer wall; the two climbable cabinets are separate."""
    def draw(p):
        _outline(p,[(1236,40),(1583,40),(1583,639),(1236,639)],(42,51,79),PLAZA_INK,1.5)
        for row in range(17):
            y=44+34*row
            for col in range(9):
                x=1240+38*col
                _file_drawer(p,x,y,x+36,y+32,rear=True,variant=(row+col)%3)
        for x in (1236,1353,1467,1580):
            p.rect(x,40,x+3,639,STEEL_DARK)
            p.line([(x+1,43),(x+1,637)],1,(91,105,138))
        p.rect(1236,40,1584,44,BRONZE_DARK)
    _plaza_layer(c,draw)


def _office_cabinet(c,width,height):
    """Standalone climbable cabinet with cap at local y=4, no hidden ledges."""
    def draw(p):
        x0,x1,top,g=4,width+4,4,height+4
        p.rect(x0,top,x1,g,STEEL_DARK)
        p.rect(x0+3,top+3,x1-12,g-3,STEEL)
        p.poly([(x1-12,top+5),(x1,top+2),(x1,g),(x1-12,g-6)],(53,65,94))
        cols=3 if width==160 else 4
        rows=3 if height==128 else 7
        dx=(width-20)/cols;dy=(height-20)/rows
        for row in range(rows):
            for col in range(cols):
                a=x0+5+col*dx;b=top+9+row*dy
                _file_drawer(p,a,b,a+dx-2,b+dy-2,variant=(row+col)%3)
        p.rect(x0,g-7,x1,g,STEEL_DARK)
        p.line([(x0+3,g-6),(x1-3,g-6)],1.1,BRONZE)
        # Solid top, bright upper face equals the collision line.
        p.rect(x0,top,x1,top+7,STEEL_DARK)
        p.rect(x0,top,x1,top+2,STONE_LIGHT)
        p.rect(x0+2,top+2,x1-2,top+4,STEEL_LIGHT)
        p.rect(x0+2,top+5,x1-2,top+6,BRONZE)
    _plaza_layer(c,draw)


def office_cabinet_low(c,k):
    _office_cabinet(c,160,128)


def office_cabinet_tall(c,k):
    _office_cabinet(c,184,256)


def office_file_tray(c,k):
    """A projecting drawer on rails, the middle step in the filing route."""
    def draw(p):
        a,b,y=4,84,4
        # Metal drawer slides visibly reach the wall beneath the tray.
        for x in (a+7,b-12):
            p.line([(x,y+14),(x+8,y+36)],5,STEEL_DARK)
            p.line([(x+1,y+16),(x+8,y+34)],1.1,STEEL_LIGHT)
            p.rect(x+5,y+35,x+11,y+42,BRONZE_DARK)
        p.rect(a,y,b,y+16,STEEL_DARK)
        p.rect(a+2,y+3,b-2,y+13,STEEL)
        p.rect(a,y,b,y+2,STONE_LIGHT)
        p.rect(a+3,y+3,b-3,y+5,STEEL_LIGHT)
        p.rect(a+28,y+7,b-28,y+12,STEEL_DARK)
        p.line([(a+30,y+8),(b-30,y+8)],1.8,GOLD)
        for x in (a+5,b-5): _rivet(p,x,y+11,1.4)
    _plaza_layer(c,draw)


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # The Concourse.
    "authority_info_booth": Piece((620, 400, 900, 640), info_booth),
    "authority_catwalk": Piece((940, 470, 1740, 640), catwalk),
    "authority_stairwell": Piece((1720, 620, 2160, 1024), stairwell),
    "authority_baggage_wall_west": Piece((8, 696, 1224, 1032), _baggage_wall(16, 1216)),
    "authority_baggage_wall_east": Piece((1176, 696, 2392, 1032), _baggage_wall(1184, 2384)),
    "authority_baggage_hall": Piece((360, 696, 1120, 1032), baggage_hall),
    "authority_baggage_conveyor": Piece(BAGGAGE_CONVEYOR_FRAME, baggage_conveyor, traits=("machinery", "conveyor")),
    "authority_baggage_claw": Piece(BAGGAGE_CLAW_FRAME, baggage_claw, traits=("machinery", "claw")),
    "authority_baggage_cart": Piece(BAGGAGE_CART_FRAME, baggage_cart, traits=("cargo", "cart")),
    "authority_baggage_ceiling_lamp": Piece(BAGGAGE_LAMP_FRAME, baggage_ceiling_lamp, traits=("fixture", "lamp")),
    "authority_baggage_nest": Piece(BAGGAGE_NEST_FRAME, baggage_nest, traits=("cargo", "nest")),
    "authority_baggage_shelf": Piece(BAGGAGE_SHELF_FRAME, baggage_shelf, traits=("furniture", "shelf")),
    "authority_baggage_counter": Piece(BAGGAGE_COUNTER_FRAME, baggage_counter, traits=("furniture", "counter")),
    "authority_baggage_bell": Piece(BAGGAGE_BELL_FRAME, baggage_bell, traits=("fixture", "bell")),
    **{f"authority_luggage_{name}": Piece((0,0,w+8,h+14), _luggage(w,h,color,style), traits=("cargo", "luggage"))
       for name,(w,h,color,style) in BAGGAGE_CASES.items()},
    "authority_baggage_lift_shaft": Piece((1100, 598, 1300, 1016), baggage_lift_shaft),
    "authority_baggage_lift": Piece((0, 0, 176, 52), baggage_lift),
    "authority_freight_crate": Piece(FREIGHT_CRATE_FRAME, freight_crate, traits=("cargo", "crate")),
    "authority_freight_crate_small": Piece(FREIGHT_SMALL_FRAME, freight_crate_small, traits=("cargo", "crate")),
    "authority_freight_case": Piece(FREIGHT_CASE_FRAME, freight_case, traits=("cargo", "case")),
    # Authority Plaza.
    "authority_clock_walk": Piece((508, 394, 1064, 640), clock_walk),
    "authority_clock_arcade": Piece((0, 140, 700, 640), clock_arcade),
    "authority_blossom_tree": Piece((780, 160, 1640, 640), blossom_tree),
    "authority_bench": Piece(BENCH_FRAME, plaza_bench, traits=("furniture", "bench")),
    "authority_lamp_post": Piece(LAMP_FRAME, plaza_lamp, traits=("fixture", "lamp")),
    "authority_banner_lamp_post": Piece(BANNER_LAMP_FRAME, plaza_banner_lamp, traits=("fixture", "lamp")),
    "authority_notice_board": Piece((1610, 420, 2030, 640), notice_board),
    "authority_manifest_portico": Piece((2100, 350, 2360, 640), manifest_portico),
    # The Manifest Office.
    "authority_office_counter": Piece(OFFICE_COUNTER_FRAME, office_counter, traits=("furniture", "counter")),
    "authority_filing_cabinets": Piece((1210, 32, 1588, 644), filing_cabinets),
    "authority_office_chair": Piece(OFFICE_CHAIR_FRAME, office_chair, traits=("furniture", "chair")),
    "authority_ticket_dispenser": Piece(OFFICE_TICKET_FRAME, office_ticket_dispenser, traits=("fixture", "dispenser")),
    "authority_serving_board": Piece(OFFICE_BOARD_FRAME, office_serving_board, traits=("fixture", "display")),
    "authority_office_pigeonholes": Piece(OFFICE_PIGEONHOLES_FRAME, office_pigeonholes, traits=("furniture", "shelf")),
    "authority_office_stamp": Piece(OFFICE_STAMP_FRAME, office_stamp, traits=("office", "stamp")),
    "authority_filing_cabinet_low": Piece(OFFICE_CABINET_LOW_FRAME, office_cabinet_low, traits=("furniture", "cabinet")),
    "authority_filing_cabinet_tall": Piece(OFFICE_CABINET_TALL_FRAME, office_cabinet_tall, traits=("furniture", "cabinet")),
    "authority_file_tray": Piece(OFFICE_TRAY_FRAME, office_file_tray, traits=("furniture", "drawer")),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
