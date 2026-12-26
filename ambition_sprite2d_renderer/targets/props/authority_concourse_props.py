"""Draw the information booth, freight and baggage equipment in the Concourse."""

import math

from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GOLD, GOLD_LIGHT, IRON, MAROON, NAVY, NAVY_LIGHT, PAL,
    PAPER, PLAZA_INK, STEEL, STEEL_DARK, STEEL_LIGHT, STONE_LIGHT,
    STONE_MID, STONE_SHADE, WOOD, WOOD_DARK, outline, paint_layer, rivet, triangle,
)
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale


FLOOR = 640
HALL_FLOOR = 1024
CONVEYOR = (300, 1120, 984)
SCREEN = (30, 40, 70)
SCREEN_LIGHT = (120, 230, 255)


def info_booth(c, k):
    """Enamel-and-bronze information kiosk, open at the attendant's window."""
    # Tinted panes behind the window surround, not an opaque wall hiding the
    # attendant. Illumination belongs to the room, not a halo on the sprite.
    c.put(c.mask(box(650, 522, 870, 596)), (163, 196, 214), .36)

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


def _freight_wood(p,w,h):
    x,y=4,4
    outline(p,[(x,y+5),(x+6,y),(x+w,y),(x+w,y+h-1),(x,y+h-1)],(160,115,76),PLAZA_INK,1.4)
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
            rivet(p,xx+3,yy+4,1.3)
    p.rect(x+9,y+8,x+20,y+16,PAPER)
    p.line([(x+11,y+11),(x+18,y+11)],1,BRONZE_DARK)


def freight_crate(c,k):
    paint_layer(c,lambda p:_freight_wood(p,60,56))


def freight_crate_small(c,k):
    paint_layer(c,lambda p:_freight_wood(p,48,40))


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
        for x in (18,50):rivet(p,x,41,2)
        triangle(p,34,40,5,GOLD_LIGHT)
    paint_layer(c,draw)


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


def baggage_ceiling_lamp(c,k):
    """Ceiling fixture only: light radius and color belong to the level."""
    def draw(p):
        _metal_panel(p,4,4,44,10,STEEL_DARK)
        outline(p,[(7,10),(41,10),(36,20),(12,20)],NAVY,PLAZA_INK,1.)
        p.poly([(13,12),(35,12),(32,19),(16,19)],BRONZE)
        p.rect(16,14,32,19,GOLD_LIGHT)
        p.rect(18,15,30,18,(255,250,218))
        for x in (10,38):rivet(p,x,8,1.2)
    paint_layer(c,draw)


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
        for x in (a+4,b-4):rivet(p,x,y+23,2)
    paint_layer(c,draw)


def baggage_claw(c,k):
    """Fixed gantry with a visibly articulated arm, wrist and opposed jaws."""
    def draw(p):
        _metal_panel(p,4,4,404,18,STEEL_DARK)
        p.rect(6,6,402,9,STEEL_LIGHT)
        p.rect(6,13,402,16,BRONZE_DARK)
        for x in range(20,400,38):rivet(p,x,11,2)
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
            outline(p,poly,BRONZE,BRONZE_DARK,1.5)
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
            outline(p,poly,STEEL_LIGHT,IRON,1.2)
            p.line([(224+sign*16,173),(224+sign*13,183)],2.,STEEL_DARK)
            rivet(p,x,162,2.)
    paint_layer(c,draw)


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
        outline(p,[(a,g-52),(b,g-52),(b-6,g-16),(a+6,g-16)],STEEL,IRON,1.5)
        p.poly([(a+5,g-49),(b-5,g-49),(b-11,g-35),(a+9,g-35)],(105,122,155))
        p.poly([(a+9,g-34),(b-10,g-34),(b-7,g-17),(a+7,g-17)],STEEL_DARK)
        p.rect(a,g-52,b,g-47,IRON)
        p.rect(a+1,g-52,b-1,g-50,STEEL_LIGHT)
        for x in (a+13,b-13):
            p.line([(x,g-46),(x,g-19)],2.5,BRONZE_DARK)
            rivet(p,x,g-24,2)
        _metal_panel(p,a+36,g-43,b-36,g-27,NAVY)
        triangle(p,(a+b)/2,g-35,6,GOLD_LIGHT)
    paint_layer(c,draw)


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
            outline(p,pts,color,dark,1.)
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
                outline(p,[(cx+w*.15,y+7),(cx+w*.32,y+9),(cx+w*.28,y+18),(cx+w*.11,y+16)],PAPER,BRONZE_DARK,.7)
        paint_layer(c,paint)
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
    paint_layer(c,draw)


def baggage_shelf(c,k):
    """A curated lost-property display. Shelved luggage is placed separately."""
    def draw(p):
        _metal_panel(p,4,4,284,194,STEEL_DARK)
        p.rect(12,10,276,188,(48,53,72))
        # Wooden shelf planks, on the same three original display lines.
        for y in (44,94,144):
            p.rect(12,y,276,y+6,WOOD_DARK)
            p.rect(12,y,276,y+2,(186,139,90))
            for x in (22,266):rivet(p,x,y+3,1.3)
        for x in (8,280):
            p.rect(x-3,4,x+3,194,BRONZE_DARK)
            p.rect(x-2,7,x-1,190,GOLD)
    paint_layer(c,draw)


def baggage_hat(c, _k):
    def draw(p):
        y = 44
        outline(p,[(23,y-1),(18,y-7),(26,y-11),(34,y-23),(48,y-29),(59,y-21),(69,y-10),(76,y-7),(72,y-1)],(37,36,44),IRON,1.2)
        p.line([(24,y-7),(44,y-4),(68,y-7)],2.,BRONZE)
        triangle(p,48,y-16,5,PAPER)

    paint_layer(c, draw)


def baggage_noodle_jar(c, _k):
    def draw(p):
        y = 44
        outline(p,[(104,y-31),(126,y-31),(130,y-25),(130,y-3),(126,y),(104,y),(100,y-3),(100,y-25)],(112,160,172),STEEL_DARK,1.)
        p.rect(103,y-34,127,y-29,BRONZE)
        p.line([(106,y-25),(106,y-6)],2.,(190,225,225))
        p.line([(112,y-7),(120,y-13),(111,y-22),(123,y-25)],3.,(240,211,120))

    paint_layer(c, draw)


def baggage_umbrella(c, _k):
    def draw(p):
        y = 44
        outline(p,[(152,y-24),(158,y-34),(172,y-42),(185,y-34),(192,y-24)],MAROON,WOOD_DARK,.9)
        p.line([(172,y-41),(164,y-24)],1.,(185,81,99))
        p.line([(172,y-24),(172,y-3),(177,y),(181,y-4)],2.,BRONZE)

    paint_layer(c, draw)


def baggage_lantern(c, _k):
    def draw(p):
        y = 94
        outline(p,[(32,y),(52,y),(49,y-24),(35,y-24)],BRONZE_DARK,IRON,1.)
        p.rect(36,y-22,48,y-6,GOLD_LIGHT)
        p.rect(39,y-20,45,y-8,(255,240,189))
        p.line([(33,y-25),(42,y-33),(51,y-25)],2.,BRONZE)
        p.line([(35,y-24),(35,y-4),(49,y-4),(49,y-24)],2.,IRON)

    paint_layer(c, draw)


def baggage_scabbard(c, _k):
    def draw(p):
        y = 94
        p.line([(82,y-5),(169,y-28)],8.,WOOD_DARK)
        p.line([(83,y-6),(168,y-29)],2.,(168,120,74))
        p.line([(165,y-35),(170,y-21)],3.,GOLD)
        p.line([(169,y-29),(190,y-35)],5.,IRON)
        p.line([(173,y-31),(188,y-36)],1.,BRONZE)

    paint_layer(c, draw)


def baggage_cloud(c, _k):
    def draw(p):
        y = 94
        for xx,yy,rx,ry in ((216,y-13,16,10),(231,y-20,19,14),(248,y-15,17,11)):
            p.ellipse(xx,yy,rx,ry,(180,192,211))
            p.ellipse(xx-1,yy-2,rx-2,ry-2,(232,237,244))
        p.line([(208,y-8),(254,y-8)],1.3,(174,190,214))

    paint_layer(c, draw)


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
        triangle(p,(a+b)/2,y+39,11,GOLD_LIGHT)
    paint_layer(c,draw)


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
    paint_layer(c,draw)


PIECES: dict[str, Piece] = {
    "authority_info_booth": Piece((620, 400, 900, 640), info_booth),
    "authority_baggage_wall_west": Piece((8, 696, 1224, 1032), _baggage_wall(16, 1216)),
    "authority_baggage_wall_east": Piece((1176, 696, 2392, 1032), _baggage_wall(1184, 2384)),
    "authority_baggage_hall": Piece((360, 696, 1120, 1032), baggage_hall),
    "authority_baggage_conveyor": Piece(BAGGAGE_CONVEYOR_FRAME, baggage_conveyor, traits=("machinery", "conveyor")),
    "authority_baggage_claw": Piece(BAGGAGE_CLAW_FRAME, baggage_claw, traits=("machinery", "claw")),
    "authority_baggage_cart": Piece(BAGGAGE_CART_FRAME, baggage_cart, traits=("cargo", "cart")),
    "authority_baggage_ceiling_lamp": Piece(BAGGAGE_LAMP_FRAME, baggage_ceiling_lamp, traits=("fixture", "lamp")),
    "authority_baggage_nest": Piece(BAGGAGE_NEST_FRAME, baggage_nest, traits=("cargo", "nest")),
    "authority_baggage_hat": Piece((15, 12, 79, 45), baggage_hat),
    "authority_baggage_noodle_jar": Piece((97, 8, 133, 46), baggage_noodle_jar),
    "authority_baggage_umbrella": Piece((149, 0, 194, 46), baggage_umbrella),
    "authority_baggage_lantern": Piece((29, 59, 55, 96), baggage_lantern),
    "authority_baggage_scabbard": Piece((77, 52, 195, 94), baggage_scabbard),
    "authority_baggage_cloud": Piece((197, 58, 269, 93), baggage_cloud),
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
}

TARGETS = targets(PIECES, PAL)
