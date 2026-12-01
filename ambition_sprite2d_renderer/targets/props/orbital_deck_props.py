"""The orbital station's observation deck (`orbital_station_observation_deck`,
the Science dimension): the window the deck is for.

Drawn in room coordinates (`_district_props`) on the level's own numbers
(edited in place: `tools/ambition_ldtk_tools/specs/scenery_overlay.py`): the
floor (y 704), the ceiling (to y 48), the doors (x 48 and 1488), the benches
(x 360..520 and 960..1120), which this piece is drawn over and keeps clear of.

- `obs_deck_window`: a panoramic window on the planet: a hull frame round
  it, its mullions, the faintest glass with a reflection across it (the view
  behind is the room's), and two coin-op viewers on posts between the
  benches and the doors, which show the planet a little closer for a coin.

- `svc_clutter` (the service deck, its free wall x 1290..2100): lockers
  (one open on a spacesuit), a vending machine, the robots' charging dock,
  DAYS WITHOUT INCIDENT at zero, a mop and the wet floor's sign.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

from ...core.curves import bezier_path

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_tether_props import detail_window, rect, poly, line, ellipse, fasteners
from .math_town_interiors import letters
from .orbital_station import (AMBER, CYAN, GREEN, HULL, HULL_DARK, HULL_LIGHT,
                              INK, STEEL, STEEL_DARK, STEEL_LIGHT)

FLOOR, CEILING = 704, 48
WIN = (60, 96, 1540, 590)
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
GLASS = (170, 210, 240)
ALLOY = (192, 205, 212)
ALLOY_DARK = (65, 82, 97)
RUBBER = (32, 40, 50)
ENAMEL = (91, 125, 143)
SUIT = (223, 223, 210)
SUIT_SHADE = (143, 157, 163)


def curved(c, knots, color, edge=INK, width=1.0):
    """A closed contour specified by consecutive cubic control points."""
    path = bezier_path(knots, samples=10)
    poly(c, path, color)
    if edge is not None:
        line(c, path, width, edge)


def panel(c, x0, y0, x1, y1, color):
    """Flush framed equipment panel: no extruded side plane."""
    rect(c, x0, y0, x1, y1, INK)
    rect(c, x0+1, y0+1, x1-1, y1-1, color)
    line(c, [(x0+2,y1-2),(x0+2,y0+2),(x1-2,y0+2)], 1.2,
         mix(color,HULL_LIGHT,.55))
    line(c, [(x1-2,y0+2),(x1-2,y1-2),(x0+2,y1-2)], 1.2,
         scale(color,.62))


def viewer(c, x, direction):
    """A coin binocular viewer on a load-bearing swivelling pedestal."""
    g = FLOOR
    # Keep the original ground pad and pedestal's top at the swivel.
    rect(c,x-16,g-4,x+16,g,INK)
    rect(c,x-14,g-3,x+14,g-1,ALLOY)
    poly(c,[(x-10,g-4),(x-5,g-13),(x-5,g-67),
            (x+5,g-67),(x+5,g-13),(x+10,g-4)],STEEL_DARK)
    rect(c,x-3,g-62,x+1,g-12,STEEL_LIGHT)
    for y in (g-66,g-18):
        rect(c,x-7,y,x+7,y+4,INK)
        rect(c,x-6,y+1,x+6,y+2,ALLOY)
    ellipse(c,x,g-73,10,5,INK)
    ellipse(c,x,g-74,8,3,ALLOY_DARK)
    # The two viewers face inward; mirror the fittings, not the whole room.
    def p(u,v): return (x+direction*u,g+v)
    def shape(points,color,edge=INK,w=1.1):
        curved(c,[p(u,v) for u,v in points],color,edge,w)
    shape([(-16,-86),(-16,-94),(-7,-96),(3,-95),
           (14,-94),(17,-89),(17,-83),(17,-75),(10,-69),
           (1,-69),(-10,-69),(-17,-75),(-16,-86)],STEEL)
    shape([(-13,-87),(-13,-92),(-5,-93),(4,-92),
           (11,-91),(12,-88),(12,-85),(4,-83),(-8,-83),
           (-13,-87)],STEEL_LIGHT,None)
    # Eye cups with a narrow visible lens and a connected optical barrel.
    for yy in (-89,-78):
        xx,cy=p(12,yy)
        ellipse(c,xx,cy,5.4,4.7,RUBBER)
        ellipse(c,xx+direction*2,cy,3.2,3.0,ALLOY_DARK)
        ellipse(c,xx+direction*2.8,cy-.8,1.35,1.0,CYAN)
    xx,yy=p(-12,-81)
    ellipse(c,xx,yy,4,4,INK)
    ellipse(c,xx,yy,2.6,2.6,GLASS)
    rect(c,x-5,g-77,x+4,g-72,INK)
    rect(c,x-4,g-76,x+3,g-75,AMBER)
    ellipse(c,x-1,g-71,1,1,ALLOY)



def window(c, k):
    x0, y0, x1, y1 = WIN
    # The frame: hull plate round the window, the glass left clear.
    frame = c.mask(box(16, CEILING, 1584, y1 + 24)) * (1 - c.mask(lambda p: p.rect(x0, y0, x1, y1)))
    c.put(frame, HULL_DARK)
    c.put(frame * c.mask(lambda p: [p.rect(x, CEILING, x + 0.8, y1 + 24) for x in range(16, 1584, 40)]), scale(HULL_DARK, 0.8))
    c.put(c.mask(box(x0 - 6, y0 - 6, x1 + 6, y0)), STEEL_LIGHT)
    c.put(c.mask(box(x0 - 6, y1, x1 + 6, y1 + 8)), STEEL_LIGHT)
    # Mullions, and the faintest glass with a reflection across it.
    c.put(c.mask(lambda p: [p.rect(x - 4, y0, x + 4, y1) for x in range(x0 + 185, x1, 185)]), STEEL)
    glass = c.mask(box(x0, y0, x1, y1))
    c.put(glass, GLASS, 0.06)
    c.light(c.mask(lambda p: [p.poly([(x, y1), (x + 50, y1), (x + 260, y0), (x + 210, y0)]) for x in range(x0 - 200, x1, 560)], blur=6) * glass,
            (255, 255, 255), 0.08)
    # Sealed sill and header: keep the viewport clear.  Paint only narrow
    # local bands, rather than allocate a room-sized mask for every screw.
    def horizontal(c, top, bottom, header):
        rect(c,16,top,1584,bottom,HULL_DARK)
        rect(c,16,top,1584,top+3,ALLOY_DARK)
        rect(c,16,bottom-3,1584,bottom,STEEL_DARK)
        for x in range(24,1580,80):
            line(c,[(x,top+4),(x,bottom-4)],.85,ALLOY_DARK)
        fasteners(c,[(x,top+8) for x in range(36,1576,40)],1.4)
        if header:
            rect(c,x0-6,bottom-6,x1+6,bottom,ALLOY)
            rect(c,x0-6,bottom-2,x1+6,bottom,INK)
            for x in range(92,1530,185):
                rect(c,x-20,top+14,x+20,bottom-13,STEEL_DARK)
                rect(c,x-17,top+16,x+17,bottom-15,STEEL)
                for j in range(5):
                    rect(c,x-13+j*6,top+18,x-11+j*6,bottom-17,INK)
        else:
            rect(c,x0-6,top,x1+6,top+7,ALLOY)
            rect(c,x0-6,top+7,x1+6,top+9,ALLOY_DARK)
            for x in range(x0+40,x1,120):
                rect(c,x-7,top+11,x+7,top+21,INK)
                rect(c,x-5,top+13,x+5,top+19,AMBER)
                rect(c,x-4,top+13,x+4,top+14,HULL_LIGHT)
    detail_window(c,(16,CEILING,1584,y0),horizontal,CEILING,y0,True)
    detail_window(c,(16,y1,1584,y1+24),horizontal,y1,y1+24,False)

    def mullion(c,x):
        rect(c,x-4,y0,x+4,y1,STEEL_DARK)
        rect(c,x-3,y0,x+3,y1,STEEL)
        rect(c,x-3,y0,x-1.5,y1,STEEL_LIGHT)
        for y in range(y0+10,y1,72):
            rect(c,x-.7,y,x+1.4,y+3,ALLOY_DARK)
    for x in range(x0+185,x1,185):
        detail_window(c,(x-4,y0,x+4,y1),mullion,x)
    def jamb(c,left,right,inner):
        # A recessed seal and small mounting brackets on the frame face.
        rect(c,left,y0,right,y1,HULL_DARK)
        rect(c,inner-3 if inner==right else inner,y0,
             inner if inner==right else inner+3,y1,INK)
        xx=inner-6 if inner==right else inner+6
        rect(c,xx-1,y0,xx+1,y1,ALLOY)
        for y in range(y0+26,y1-12,80):
            rect(c,left+10,y-5,right-10,y+5,ALLOY_DARK)
            fasteners(c,[((left+right)/2,y)],1.9)
    detail_window(c,(16,y0,x0,y1),jamb,16,x0,x0)
    detail_window(c,(x1,y0,1584,y1),jamb,x1,1584,x1)
    for x,d in ((240,1),(1320,-1)):
        detail_window(c,(x-22,FLOOR-98,x+22,FLOOR),viewer,x,d)


#: The service deck's floor; its free wall between the cargo lift's door
#: (to x 1248) and the habitation door (from x 2128).
SVC_FLOOR = 832


def locker(c, x, index):
    g = SVC_FLOOR
    panel(c,x,g-150,x+38,g,(82,103,123))
    panel(c,x+3,g-146,x+35,g-5,(104,127,145))
    rect(c,x+7,g-139,x+31,g-117,ALLOY_DARK)
    for y in range(g-136,g-119,5):
        rect(c,x+10,y,x+28,y+2,INK)
        rect(c,x+10,y+2,x+28,y+3,STEEL_LIGHT)
    for y in (g-141,g-21):
        rect(c,x+2,y,x+6,y+12,INK)
        rect(c,x+3,y+1,x+5,y+11,ALLOY)
    rect(c,x+26,g-84,x+33,g-65,STEEL_DARK)
    rect(c,x+28,g-82,x+31,g-69,ALLOY)
    ellipse(c,x+29.5,g-67,1.3,1.3,AMBER)
    rect(c,x+10,g-111,x+28,g-99,INK)
    rect(c,x+11,g-110,x+27,g-100,ALLOY)
    letters(c,f'0{index+1}',x+19,g-108,6,INK,.8,centre=True)


def pressure_suit(c,x):
    """Empty EVA suit in front elevation, suspended inside its locker."""
    g=SVC_FLOOR
    panel(c,x,g-150,x+38,g,STEEL_DARK)
    rect(c,x+3,g-147,x+35,g-2,(22,31,40))
    rect(c,x+3,g-146,x+35,g-142,ALLOY_DARK)
    ellipse(c,x+19,g-141,4,2,ALLOY)
    # Backpack behind the torso; arms hang to the sides, not a rigid box.
    rect(c,x+6,g-112,x+32,g-62,SUIT_SHADE)
    def q(points): return [(x+u,g+v) for u,v in points]
    def shape(points,fill,edge=INK): curved(c,q(points),fill,edge,.75)
    for side in (1,-1):
        def mirror(points): return q([(19+side*(u-19),v) for u,v in points])
        curved(c,mirror([(25,-111),(31,-110),(33,-103),(33,-94),
                         (33,-81),(35,-78),(34,-72),(34,-68),(30,-68),(28,-71),
                         (27,-80),(25,-91),(24,-97),(22,-104),(22,-109),(25,-111)]),SUIT_SHADE,INK,.7)
        curved(c,mirror([(20,-62),(23,-64),(28,-62),(28,-56),
                         (28,-45),(29,-31),(28,-22),(28,-15),(31,-13),(31,-7),
                         (29,-4),(22,-4),(20,-8),(19,-22),(20,-39),(20,-62)]),SUIT,INK,.8)
        line(c,mirror([(21,-39),(25,-38),(28,-39)]),1.5,SUIT_SHADE)
        line(c,mirror([(21,-13),(27,-13),(29,-10)]),2.0,ALLOY_DARK)
        line(c,mirror([(28,-79),(33,-79)]),1.5,ALLOY_DARK)
        curved(c,mirror([(29,-77),(32,-78),(34,-75),(34,-72),
                         (34,-69),(32,-67),(30,-68),(28,-70),(28,-75),(29,-77)]),
               SUIT,INK,.6)
        line(c,mirror([(30,-73),(33,-72)]),.7,SUIT_SHADE)
    shape([(11,-110),(15,-115),(23,-115),(27,-110),
           (30,-99),(26,-89),(27,-79),(29,-71),(27,-62),(22,-59),
           (16,-59),(10,-64),(11,-72),(12,-85),(8,-99),(11,-110)],SUIT)
    shape([(12,-108),(14,-110),(23,-110),(25,-106),(26,-100),(24,-94),(19,-95),
           (15,-96),(12,-101),(12,-108)],SUIT_SHADE,None)
    rect(c,x+12,g-102,x+26,g-89,INK)
    rect(c,x+13,g-101,x+25,g-90,ALLOY)
    rect(c,x+15,g-99,x+23,g-95,ALLOY_DARK)
    for u,col in ((16,GREEN),(19,AMBER),(22,CYAN)):
        ellipse(c,x+u,g-92.5,1,1,col)
    line(c,[(x+12,g-79),(x+26,g-79)],2.0,ALLOY_DARK)
    rect(c,x+16,g-81,x+22,g-77,ALLOY)
    # Reinforced shoulder patches and waist webbing sit on the fabric.
    for u in (10,28):
        ellipse(c,x+u,g-106,2.8,4.5,ALLOY_DARK)
        ellipse(c,x+u,g-106,1.9,3.4,(202,150,79))
    line(c,[(x+13,g-78),(x+12,g-71),(x+15,g-66)],1,SUIT_SHADE)
    line(c,[(x+25,g-78),(x+26,g-71),(x+23,g-66)],1,SUIT_SHADE)
    # Helmet shell, collar ring, gold-tinted visor and glass highlight.
    ellipse(c,x+19,g-113,11,3.2,INK)
    ellipse(c,x+19,g-114,10,2,ALLOY)
    ellipse(c,x+19,g-126,12,13,INK)
    ellipse(c,x+19,g-126,11.2,12.2,SUIT)
    ellipse(c,x+19,g-127,9.0,8.4,ALLOY_DARK)
    ellipse(c,x+19,g-127,8.0,7.3,(125,145,146))
    shape([(12,-129),(13,-134),(22,-135),(25,-131),
           (21,-131),(16,-130),(14,-127),(13,-127),(12,-128),(12,-129)],(223,231,213),None)
    ellipse(c,x+7,g-124,2.1,3.8,ALLOY_DARK)
    ellipse(c,x+31,g-124,2.1,3.8,ALLOY_DARK)
    # Preserve the existing open door footprint.  The inside face is planar.
    poly(c,[(x+38,g-150),(x+62,g-160),(x+62,g+4),(x+38,g)],INK)
    poly(c,[(x+39,g-149),(x+61,g-158),(x+61,g+2),(x+39,g-1)],(103,128,146))
    poly(c,[(x+42,g-144),(x+57,g-150),(x+57,g-8),(x+42,g-10)],ALLOY_DARK)
    poly(c,[(x+43,g-142),(x+56,g-147),(x+56,g-10),(x+43,g-12)],STEEL)
    for y in range(g-138,g-116,5):
        line(c,[(x+46,y),(x+54,y-2.5)],1.5,INK)
    line(c,[(x+59,g-84),(x+59,g-68)],2.3,ALLOY)
    for y in (g-142,g-16): rect(c,x+36,y,x+42,y+5,INK)


def vending(c,v):
    g=SVC_FLOOR
    red=(145,48,51)
    panel(c,v,g-180,v+84,g,red)
    rect(c,v+3,g-176,v+81,g-153,(179,58,55))
    rect(c,v+4,g-175,v+80,g-173,(239,130,110))
    letters(c,'ORBITAL',v+42,g-171,7,HULL_LIGHT,.85,centre=True)
    letters(c,'REFRESHMENTS',v+42,g-161,5.4,(245,212,158),.8,centre=True)
    panel(c,v+6,g-151,v+59,g-59,STEEL_DARK)
    rect(c,v+9,g-148,v+56,g-62,(29,42,56))
    # Shelved drink cans with metal lids, bottle necks and wrapped labels.
    colors=((234,174,70),(103,171,148),(203,96,80),(145,168,207))
    for row in range(4):
        y=g-146+row*21
        rect(c,v+10,y+17,v+55,y+19,ALLOY_DARK)
        for j in range(4):
            x=v+15+j*11; co=colors[(row+j)%4]
            if (row+j)%3==0:
                poly(c,[(x-3.4,y+15),(x-3.4,y+6),(x-1.8,y+3),(x-1.8,y+1),
                        (x+1.8,y+1),(x+1.8,y+3),(x+3.4,y+6),(x+3.4,y+15)],co)
                rect(c,x-2,y,x+2,y+2,ALLOY)
            else:
                rect(c,x-3.6,y+2,x+3.6,y+15,co)
                ellipse(c,x,y+2,3.6,1.2,ALLOY)
                rect(c,x-3.4,y+14,x+3.4,y+15,ALLOY_DARK)
            rect(c,x-3,y+7,x+3,y+11,mix(co,HULL_LIGHT,.6))
            rect(c,x-2.6,y+4,x-1.5,y+13,mix(co,HULL_LIGHT,.35))
    # A narrow glass glint stays within the display.
    line(c,[(v+11,g-146),(v+11,g-63)],1.1,(118,155,178),.7)
    panel(c,v+62,g-145,v+78,g-100,STEEL_DARK)
    rect(c,v+65,g-141,v+75,g-132,(29,62,57))
    letters(c,'2',v+70,g-139,5,GREEN,.85,centre=True)
    for r in range(3):
        for j in range(2): rect(c,v+65+j*5,g-127+r*6,v+68+j*5,g-124+r*6,ALLOY)
    rect(c,v+65,g-108,v+75,g-105,INK)
    rect(c,v+66,g-108,v+74,g-107,ALLOY)
    panel(c,v+12,g-46,v+56,g-29,ALLOY_DARK)
    rect(c,v+15,g-43,v+53,g-32,INK)
    poly(c,[(v+16,g-42),(v+52,g-42),(v+49,g-35),(v+19,g-35)],STEEL)
    line(c,[(v+19,g-35),(v+49,g-35)],1.1,STEEL_LIGHT)
    rect(c,v+6,g-18,v+78,g-5,(91,42,44))
    for x in range(v+10,v+77,5): rect(c,x,g-15,x+2,g-8,INK)


def charger(c,x):
    g=SVC_FLOOR
    # Same unobstructed pad; the control column remains at its right edge.
    panel(c,x,g-8,x+90,g,STEEL)
    rect(c,x+10,g-5,x+70,g-2,GREEN)
    for xx in (x+5,x+74): rect(c,xx,g-6,xx+3,g-3,AMBER)
    panel(c,x+80,g-120,x+92,g-8,ALLOY_DARK)
    rect(c,x+82,g-116,x+90,g-80,INK)
    for y in (g-110,g-103,g-96,g-89): rect(c,x+84,y,x+88,y+5,GREEN)
    for y in range(g-75,g-48,5): rect(c,x+83,y,x+89,y+1.5,INK)
    ellipse(c,x+86,g-35,3.0,3.0,INK)
    ellipse(c,x+86,g-35,1.4,1.4,AMBER)
    # Coiled cable with a real end connector on a storage cradle.
    cable=bezier_path([(x+80,g-100),(x+68,g-100),(x+61,g-91),(x+59,g-82),
                       (x+49,g-52),(x+73,g-44),(x+62,g-65)],samples=14)
    line(c,cable,3.4,INK)
    line(c,cable,1.3,ALLOY_DARK)
    rect(c,x+54,g-69,x+67,g-64,STEEL_DARK)
    panel(c,x+54,g-68,x+65,g-56,ALLOY)
    rect(c,x+56,g-57,x+63,g-53,INK)
    for xx in (x+57,x+61): rect(c,xx,g-55,xx+1.5,g-51,AMBER)


def incident_board(c,x,y):
    panel(c,x,y,x+150,y+90,STEEL_DARK)
    rect(c,x+1,y+1,x+149,y+14,(222,185,71))
    letters(c,'DAYS WITHOUT INCIDENT',x+75,y+4,6.1,INK,.9,centre=True)
    panel(c,x+26,y+22,x+124,y+79,(18,28,36))
    # A seven-segment display at zero; the middle segment is unlit.
    cx=x+75; cy=y+50
    segs=[[(cx-9,cy-20),(cx+9,cy-20)],[(cx+12,cy-16),(cx+12,cy-3)],
          [(cx+12,cy+3),(cx+12,cy+16)],[(cx-9,cy+20),(cx+9,cy+20)],
          [(cx-12,cy+3),(cx-12,cy+16)],[(cx-12,cy-16),(cx-12,cy-3)],
          [(cx-9,cy),(cx+9,cy)]]
    for j,seg in enumerate(segs): line(c,seg,4.1,AMBER if j<6 else (50,48,39))
    c.light(c.mask(lambda p:p.ellipse(cx,cy,23,27),blur=5),AMBER,.11)
    fasteners(c,[(x+7,y+21),(x+143,y+21),(x+7,y+83),(x+143,y+83)],2)


def cleaning(c):
    g=SVC_FLOOR; gold=(216,168,57)
    # Mop handle, rag head and wringer are real attached shapes.
    line(c,[(2008,g-27),(2020,g-110)],3,ALLOY_DARK)
    line(c,[(2008,g-27),(2020,g-110)],1.2,ALLOY)
    rect(c,2017.5,g-110,2021.5,g-98,RUBBER)
    curved(c,[(1986,g-30),(1996,g-30),(2022,g-30),(2030,g-30),
              (2028,g-19),(2028,g-7),(2026,g),(2017,g),(1998,g),(1990,g),
              (1989,g-10),(1987,g-21),(1986,g-30)],gold,INK,.8)
    rect(c,1986,g-30,2030,g-26,ALLOY_DARK)
    rect(c,1987,g-30,2029,g-28,ALLOY)
    for xx in (2014,2019,2024): rect(c,xx,g-24,xx+2,g-15,ALLOY_DARK)
    line(c,bezier_path([(1992,g-25),(1992,g-5),(2024,g-5),(2024,g-25)]),1.8,INK)
    # The sign is a front elevation, not an arbitrary extruded side plane.
    poly(c,[(2050,g),(2062,g-50),(2074,g)],INK)
    poly(c,[(2051,g),(2062,g-48),(2073,g)],(241,202,72))
    line(c,[(2053,g-5),(2062,g-44),(2071,g-5)],.75,(148,111,42))
    ellipse(c,2062,g-35,1.6,1.6,INK)
    line(c,[(2062,g-33),(2060,g-29),(2065,g-27)],1.3,INK)
    line(c,[(2060,g-29),(2058,g-25)],1.2,INK)
    line(c,[(2060,g-29),(2063,g-24)],1.2,INK)
    letters(c,'WET',2062,g-20,4,INK,.8,centre=True)
    letters(c,'FLOOR',2062,g-12,3.6,INK,.8,centre=True)


def service_clutter(c, k):
    g=SVC_FLOOR
    for i,x in enumerate(range(1300,1420,40)):
        detail_window(c,(x,g-150,x+38,g),locker,x,i)
    detail_window(c,(1420,g-160,1483,g),pressure_suit,1420)
    detail_window(c,(1520,g-180,1604,g),vending,1520)
    detail_window(c,(1660,g-120,1752,g),charger,1660)
    detail_window(c,(1810,g-250,1960,g-160),incident_board,1810,g-250)
    detail_window(c,(1984,g-112,2074.5,g),cleaning)


PIECES: Dict[str, Piece] = {
    "svc_clutter": Piece((1290, 560, 2100, SVC_FLOOR), service_clutter),
    "obs_deck_window": Piece((16, CEILING, 1584, FLOOR), window),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
