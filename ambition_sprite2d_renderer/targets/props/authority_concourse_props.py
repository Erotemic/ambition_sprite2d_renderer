"""Draw the information booth, freight and baggage equipment in the Concourse.

The loose things, the shelves and the machines are in `_authority_baggage_art`.
"""

import math

from . import _authority_baggage_art as art
from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GOLD, GOLD_LIGHT, NAVY, NAVY_LIGHT, PAL, PLAZA_INK, STEEL, STEEL_DARK, STEEL_LIGHT,
    STONE_LIGHT, STONE_MID, STONE_SHADE, WOOD, outline, paint_layer, rivet, triangle,
)
from ._district_props import Piece, targets
from ._town_kit import box


FLOOR = 640
HALL_FLOOR = 1024
CONVEYOR = (300, 1120, 984)
SCREEN = (30, 40, 70)
SCREEN_LIGHT = (120, 230, 255)


def info_booth(c, k):
    """Enamel-and-bronze information kiosk, open at the attendant's window."""
    # Tinted panes behind the window surround, not an opaque wall hiding the
    # attendant. Illumination belongs to the room, not a halo on the sprite.
    # The hatch between them is open: the attendant stands in it.
    c.put(c.mask(lambda p: (p.rect(650, 522, 680, 596), p.rect(840, 522, 870, 596))), (163, 196, 214), .36)

    def draw(p):
        x0, x1, cx, g = 640, 880, 760, FLOOR
        ink = PLAZA_INK
        # Rear mullions and the open service window.
        for x in (650, 870):
            p.rect(x-4, 520, x+4, 596, STEEL_DARK)
            p.rect(x-2, 523, x, 596, BRONZE)
        for x in (680, 840):
            p.line([(x,529),(x,594)],1.4,(130,156,182))
        # Reflections confined to the two side panes, outside the open hatch.
        for x in (659, 851):
            p.line([(x,533),(x+8,543)],1.4,(204,224,235))
            p.line([(x,540),(x+5,546)],.8,(204,224,235))
        # The counter base has recessed enamel panels in a stone surround.
        outline(p,[(x0,596),(x1,596),(x1,634),(x1-6,g-1),(x0+6,g-1),(x0,634)],STONE_MID,ink,1.8)
        p.rect(x0+2,601,x0+12,634,STONE_LIGHT)
        p.rect(x1-12,601,x1-2,634,STONE_SHADE)
        for a,b in ((654,718),(726,794),(802,866)):
            p.rect(a,604,b,631,STONE_SHADE)
            p.rect(a+2,606,b-2,629,NAVY)
            p.rect(a+4,608,b-4,610,NAVY_LIGHT)
            p.rect(a+4,627,b-4,629,STEEL_DARK)
            p.line([(a+3,626),(a+3,609.5),(b-3,609.5)],.8,BRONZE)
        p.ring(cx,618,9.5,1.2,GOLD)
        triangle(p,cx,618,6.4,GOLD_LIGHT)
        p.rect(x0+6,634,x1-6,g,STONE_SHADE)
        # Rounded hardwood service counter, with a brass inlay.
        outline(p,[(634,592),(886,592),(890,596),(885,603),(635,603),(630,598)],WOOD,ink,1.6)
        p.rect(635,593,885,596,(182,130,89))
        p.line([(635,599),(885,599)],1.6,BRONZE)
        # A compact built-in terminal angled toward its attendant.
        outline(p,[(808,561),(851,558),(855,585),(810,587)],STEEL_DARK,ink,1.3)
        p.poly([(813,565),(846,562),(849,580),(815,582)],SCREEN)
        for y,w in ((568,23),(572,18),(576,25)):
            p.rect(818,y,818+w,y+1.2,SCREEN_LIGHT)
        p.rect(828,586,835,592,STEEL)
        p.rect(820,590,843,593,STEEL_DARK)
        # A ribbed segmented dome, preserving the old clearance and footprint.
        def roof(u):
            return 520 - 63*math.sqrt(max(0.,1-u*u))
        def dome_pt(u):return (cx+129*u,roof(u))
        arc=[dome_pt(-1+i/64*2) for i in range(65)]
        outline(p,arc+[(889,523),(631,523)],NAVY,ink,1.8)
        # Long curved highlights following the roof rather than a triangular fill.
        p.poly([dome_pt(-1+i/64) for i in range(65)] + [(cx,467),(cx-25,468),(cx-66,480),(cx-101,497),(cx-129,520)],(57,72,125))
        p.poly([(cx,457),(cx+39,460),(cx+78,472),(cx+110,492),(cx+129,520),(cx+87,520),(cx+65,490),(cx+33,468)],(31,42,84))
        for dx in (-112,-72,-36,0,36,72,112):
            pts=[(cx+dx*math.sin(math.pi*i/2/24),457+63*(1-math.cos(math.pi*i/2/24))) for i in range(25)]
            p.line(pts,3.8,BRONZE_DARK)
            p.line([(x-.8,y-.4) for x,y in pts],1.3,GOLD)
        outline(p,[(630,514),(890,514),(894,520),(890,528),(630,528),(626,520)],BRONZE,ink,1.5)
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
        triangle(p,cx,499,8,GOLD_LIGHT)
    paint_layer(c,draw)


def _metal_panel(p, x0, y0, x1, y1, color=STEEL, edge=STEEL_DARK):
    """A shallow painted-metal face; highlights remain within its shape."""
    p.rect(x0,y0,x1,y1,edge)
    p.rect(x0+1.5,y0+1.5,x1-1.5,y1-1.5,color)
    p.line([(x0+2,y1-2),(x0+2,y0+2),(x1-2,y0+2)],1.1,STEEL_LIGHT)
    p.line([(x1-2,y0+3),(x1-2,y1-2),(x0+3,y1-2)],1.1,edge)


def _grated_deck(p,x0,x1,y,h=12):
    # Its highest opaque surface is the original one-way collision height.
    p.rect(x0,y,x1,y+h,STEEL_DARK)
    p.rect(x0,y,x1,y+2.2,STONE_LIGHT)
    for x in range(int(x0)+5,int(x1)-3,10):
        p.rect(x,y+3,x+3,y+h-2,STEEL_LIGHT)
    p.rect(x0,y+h-2,x1,y+h,STEEL)


def baggage_lift_shaft(c, _kit):
    """Shaft liner, guide rails, access panels and upper landing grate."""
    def draw(p):
        # The moving car remains its own visual; the shaft is fixed scenery.
        p.rect(1120,644,1280,1008,STEEL_DARK)
        for y in range(646,1008,58):
            _metal_panel(p,1136,y,1264,min(y+55,1008),(45,53,83))
            p.rect(1144,y+5,1148,min(y+50,1008),NAVY)
            for x in (1140,1260):rivet(p,x,y+5,1.6)
        # Slotted guide channels. Both sides have the same mounting pitch.
        for x in (1120,1272):
            p.rect(x-3,616,x+11,1008,STEEL_DARK)
            p.rect(x,616,x+8,1008,STEEL)
            p.rect(x+2,616,x+4,1008,STEEL_LIGHT)
            p.rect(x+5,616,x+7,1008,(27,32,49))
            for y in range(644,1008,64):
                _metal_panel(p,x-5,y,x+13,y+7,BRONZE,BRONZE_DARK)
                rivet(p,x-2,y+3,1.5);rivet(p,x+10,y+3,1.5)
        # Fixed rack in the rear of the shaft, behind the lift travel path.
        p.rect(1196,656,1204,1008,STEEL_DARK)
        for y in range(661,1008,9):p.rect(1198,y,1206,y+2,STEEL_LIGHT)
        _grated_deck(p,1120,1280,FLOOR,10)
        _metal_panel(p,1172,600,1228,625,NAVY,PLAZA_INK)
        p.poly([(1187,614),(1200,603),(1213,614),(1204,614),(1204,621),(1196,621),(1196,614)],GOLD_LIGHT)
        rivet(p,1177,605,1.3);rivet(p,1223,605,1.3)
    paint_layer(c,draw)


def baggage_lift(c, _kit):
    """Moving platform art: retain the existing x12..164, y20..46 envelope."""
    def draw(p):
        _grated_deck(p,12,164,20,8)
        _metal_panel(p,12,28,164,40,NAVY)
        p.rect(15,30,161,32,BRONZE)
        for x in (22,154):
            rivet(p,x,35,2)
        for x in (18,146):
            p.poly([(x,39),(x+12,39),(x+8,46),(x+4,46)],STEEL_DARK)
            p.poly([(x+2,40),(x+10,40),(x+7,44),(x+5,44)],STEEL)
        p.rect(69,33,107,38,STEEL_DARK)
        p.rect(72,34,104,37,SCREEN_LIGHT)
        for x in (81,88,95):p.rect(x,34,x+1,37,SCREEN)
    paint_layer(c,draw)


# Local freight frames. Place by the left edge of the box and its bottom;
# unlike the structural scenery these can be reused at any room coordinate.
FREIGHT_CRATE_FRAME = (0,0,68,64)
FREIGHT_SMALL_FRAME = (0,0,56,48)
FREIGHT_CASE_FRAME = (0,0,68,52)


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
        paint_layer(c,paint)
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
                for xx in (x-11,x+11):rivet(p,xx,y+4,1.6)
    paint_layer(c,draw)


# Width and height of five reusable luggage shapes. All frames have four
# units left padding, ten above (including the handle), four below.
BAGGAGE_CASES = {
    "valise": (50, 32),
    "roller": (40, 40),
    "trunk": (56, 30),
    "canvas_case": (44, 36),
    "tech_case": (60, 28),
}


PIECES: dict[str, Piece] = {
    "authority_info_booth": Piece((620, 400, 900, 640), info_booth),
    "authority_baggage_wall_west": Piece((8, 696, 1224, 1032), _baggage_wall(16, 1216)),
    "authority_baggage_wall_east": Piece((1176, 696, 2392, 1032), _baggage_wall(1184, 2384)),
    "authority_baggage_hall": Piece((360, 696, 1120, 1032), baggage_hall),
    "authority_baggage_conveyor": Piece(BAGGAGE_CONVEYOR_FRAME, art.conveyor, traits=("machinery", "conveyor")),
    "authority_baggage_claw": Piece(BAGGAGE_CLAW_FRAME, art.claw, traits=("machinery", "claw")),
    "authority_baggage_cart": Piece(BAGGAGE_CART_FRAME, art.cart, traits=("cargo", "cart")),
    "authority_baggage_ceiling_lamp": Piece(BAGGAGE_LAMP_FRAME, art.ceiling_lamp, traits=("fixture", "lamp")),
    "authority_baggage_nest": Piece(BAGGAGE_NEST_FRAME, art.nest, traits=("cargo", "nest")),
    "authority_baggage_hat": Piece((0, 0, 64, 33), art.hat),
    "authority_baggage_noodle_jar": Piece((0, 0, 36, 38), art.noodle_jar),
    "authority_baggage_umbrella": Piece((0, 0, 45, 46), art.umbrella),
    "authority_baggage_lantern": Piece((0, 0, 26, 37), art.lantern),
    "authority_baggage_scabbard": Piece((0, 0, 118, 42), art.scabbard),
    "authority_baggage_cloud": Piece((0, 0, 72, 35), art.bedroll),
    "authority_baggage_shelf": Piece(BAGGAGE_SHELF_FRAME, art.shelf, traits=("furniture", "shelf")),
    "authority_baggage_counter": Piece(BAGGAGE_COUNTER_FRAME, art.counter, traits=("furniture", "counter")),
    "authority_baggage_bell": Piece(BAGGAGE_BELL_FRAME, art.bell, traits=("fixture", "bell")),
    **{f"authority_luggage_{name}": Piece((0,0,w+8,h+14), art.luggage(name, w, h), traits=("cargo", "luggage"))
       for name, (w, h) in BAGGAGE_CASES.items()},
    "authority_baggage_lift_shaft": Piece((1100, 598, 1300, 1016), baggage_lift_shaft),
    "authority_baggage_lift": Piece((0, 0, 176, 52), baggage_lift),
    "authority_freight_crate": Piece(FREIGHT_CRATE_FRAME, art.crate(60, 56, "arrows"), traits=("cargo", "crate")),
    "authority_freight_crate_small": Piece(FREIGHT_SMALL_FRAME, art.crate(48, 40, "patch"), traits=("cargo", "crate")),
    "authority_freight_case": Piece(FREIGHT_CASE_FRAME, art.freight_case, traits=("cargo", "case")),
}

TARGETS = targets(PIECES, PAL)
