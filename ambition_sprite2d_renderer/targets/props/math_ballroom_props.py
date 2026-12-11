"""Hylbert's Hotel's ballroom (`math_hotel_ballroom`, the Math dimension):
tonight, a game show of three doors, and the closets behind them.

Drawn on the numbers of `tools/ambition_ldtk_tools/specs/math_town/make_specs.py`
(`hotel_ballroom`, `hotel_closet`): the ballroom's floor (y 512), ceiling (to
y 32), its door back to the lobby (x 40), the stage's three doors (x 360, 616
and 872, each 48 wide); a closet's floor (y 256).

- `math_ballroom_room`: a ballroom made a game-show stage: red curtains
  drawn back, a proscenium of gold, footlights, a number lit over each door,
  the audience's empty chairs at the front, a scoreboard of probabilities.
- `math_goat`: a goat, standing, unimpressed (the actor `math_show_goat` at rest).
- `math_car`: a red convertible with a bow on it (the actor `math_show_car` at rest).
- `math_closet_curtain`: the velvet curtain of a closet, floor to ceiling
  (x 160 to its east wall). It is the look of a `LockWall` that the host
  opens; the goat and the car are the looks of the walls behind it.
- `math_prize_case`: the glass case of tonight's prize, east of the stage
  (x 1000, 96 wide, 88 tall): the look of a `LockWall` that opens for a
  winner. The prize chest (the game's) stands in it.

- `math_show_stage`: the ballroom as one game-show stage, 1440 by 800
  (`hotel_ballroom`): three alcoves in the back wall, each lit from above,
  side curtains, footlights and the odds board over the prize case at the
  west. The fight with A NEW CAR is on this stage.
- `math_show_panel_1` .. `_3`: the numbered door panel of an alcove (300 by
  210). It is drawn over what waits in the alcove and under the cast, and it
  rolls up behind the header (`set_piece.slide`) to show what is behind it.
- `math_show_header_1` .. `_3`: the alcove's header, drawn in front of the
  panel, with the number. The raised panel is behind it.
- `math_show_lights`: the lit bulbs round an alcove, which flash for a win
  (`set_piece.blink`).
- `math_show_wing_west`, `math_show_wing_east`: the wings past the stage's
  walls (`make_specs.py` `STAGE_WING`): the valance goes on, and a velvet
  leg hangs to the floor. A wall portal's window is seen over them, so the
  wall is not the room's edge.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._hotel_surfaces import glazed_opening, wash
from ._town_kit import Pen, box, mix, scale
from PIL import Image, ImageDraw
from .eureka_props import Batch, edge_line, panels
from .math_hotel_props import BRASS, CLARET, CREAM, GOLD, WOOD, WOOD_DARK, infinity
from .math_town_terraces import PAL

W, FLOOR, CEILING = 1280, 512, 32
STAGE_DOORS = (360, 616, 872)
DOOR_W = 48
CURTAIN = (150, 26, 40)
CURTAIN_DARK = (96, 16, 28)
LAMP = (255, 226, 150)
#: The prize case (x0, y0, x1, y1) and a closet's curtain (x0 to its east
#: wall, its ceiling to its floor): the walls of `make_specs.py`.
PRIZE_CASE = (1000, FLOOR - 88, 1096, FLOOR)
CLOSET_W, CLOSET_FLOOR = 480, 256
CLOSET_CURTAIN = (160, CEILING, CLOSET_W - 16, CLOSET_FLOOR)


def digit(c, n, cx, cy, s, colour):
    """A seven-segment digit 1, 2 or 3, `s` its height."""
    w, h = s * 0.5, s / 2
    seg = {
        "a": [(cx - w / 2, cy - h), (cx + w / 2, cy - h)], "b": [(cx + w / 2, cy - h), (cx + w / 2, cy)],
        "c": [(cx + w / 2, cy), (cx + w / 2, cy + h)], "d": [(cx - w / 2, cy + h), (cx + w / 2, cy + h)],
        "e": [(cx - w / 2, cy), (cx - w / 2, cy + h)], "g": [(cx - w / 2, cy), (cx + w / 2, cy)],
    }
    on = {1: "bc", 2: "abged", 3: "abgcd"}[n]
    c.put(c.mask(lambda p: [p.line(seg[k], s * 0.12) for k in on]), colour)


# Warm theatre wood, velvet, aged brass, and blue-green enamel. Keep the
# entire stage's original room-space frame and the three door openings.
SHOW_INK = (43, 23, 36)
SHOW_GOLD = (190, 132, 62)
SHOW_HI = (245, 211, 139)
SHOW_DARK = (105, 65, 44)
SHOW_TEAL = (49, 92, 98)
SHOW_RED = (152, 33, 55)


def _paint_opaque(c, draw):
    """One opaque, ordered local layer; Canvas performs alpha-safe sampling."""
    layer = Image.new("RGBA", (c.W, c.H))
    draw(Pen(ImageDraw.Draw(layer), c.k, o=c.o))  # raw-draw-ok: opaque shapes
    pixels = np.asarray(layer)
    c.paint(pixels[:, :, 3].astype(np.float32) / 255, pixels[:, :, :3])


def _outline(p, points, colour, edge=SHOW_INK, width=1.5):
    p.poly(points, colour)
    p.line(points + [points[0]], width, edge)


def _metal_strip(p, x0, y0, x1, y1, vertical=False):
    """A bevel with a narrow highlight and a warm reflected edge."""
    p.rect(x0, y0, x1, y1, SHOW_DARK)
    p.rect(x0+1, y0+1, x1-1, y1-1, SHOW_GOLD)
    if vertical:
        p.rect(x0+1.5, y0+1, x0+3, y1-1, SHOW_HI)
        p.rect(x1-2.4, y0+1, x1-1, y1-1, (146, 91, 46))
    else:
        p.rect(x0+1, y0+1.5, x1-1, y0+3, SHOW_HI)
        p.rect(x0+1, y1-2.4, x1-1, y1-1, (146, 91, 46))


def _velvet(p, bounds, color, tie=None, folds=11):
    """Tapered, curved cloth ribs clipped by the curtain's own silhouette.

    bounds is a sequence of (height, left, right). Ribs follow the gathered
    fabric instead of being flat vertical stripes.
    """
    for i in range(folds):
        for j in range(8):
            t0 = (i + j/8) / folds
            t1 = (i + (j+1)/8) / folds
            shade = .70 + .37 * (0.5 + .5 * math.sin((j+.5)/8*math.tau - .9))
            points = [(a+(b-a)*t0, y) for y,a,b in bounds]
            points += [(a+(b-a)*t1, y) for y,a,b in reversed(bounds)]
            p.poly(points, scale(color, shade))
    for t in (0., 1.):
        p.line([(a+(b-a)*t,y) for y,a,b in bounds], 1.8, (83,24,39))
    if tie is not None:
        y, a, b, handedness = tie
        p.line([(a+4,y-4), ((a+b)/2,y+3),(b-3,y-2)], 6, SHOW_DARK)
        p.line([(a+4,y-5), ((a+b)/2,y+1),(b-3,y-3)], 3.6, SHOW_HI)
        for xx in ((b-8,b-17) if handedness>0 else (a+8,a+17)):
            tip=xx+5*handedness
            p.line([(xx,y),(tip,y+23)],1.5,SHOW_GOLD)
            p.ellipse(tip,y+24,3,5,SHOW_GOLD)
            p.poly([(tip-3,y+25),(tip+3,y+25),(tip+5,y+38),(tip-5,y+38)],SHOW_HI)


def _bulb(p,x,y,r=3.3):
    p.ellipse(x,y,r+1,r+1,SHOW_DARK)
    p.ellipse(x,y,r,r,(239,183,86))
    p.ellipse(x-.45,y-.65,r*.67,r*.67,(255,237,178))
    p.ellipse(x-.65,y-.85,r*.29,r*.29,(255,252,225))


def _number(p,n,x,y,s,col):
    # Geometric studio lettering, not a mirrored font glyph.
    strokes={1:[[(x-s*.15,y-s*.33),(x+s*.04,y-s*.5),(x+s*.04,y+s*.5)],
                [(x-s*.20,y+s*.5),(x+s*.23,y+s*.5)]],
             2:[[(x-s*.23,y-s*.35),(x-s*.12,y-s*.5),(x+s*.16,y-s*.5),(x+s*.26,y-s*.32),
                 (x+s*.20,y-s*.13),(x-s*.24,y+s*.4),(x-s*.24,y+s*.5),(x+s*.27,y+s*.5)]],
             3:[[(x-s*.23,y-s*.42),(x+s*.13,y-s*.5),(x+s*.26,y-s*.32),(x+s*.12,y-s*.07),(x-s*.04,y),
                 (x+s*.15,y+.06*s),(x+s*.27,y+s*.27),(x+s*.12,y+s*.5),(x-s*.23,y+s*.43)]]}
    for stroke in strokes[n]:
        p.line(stroke,max(1.2,s*.105),col)


def ballroom(c, k):
    """A hotel theatre dressed for a mid-century probability game show."""
    del k
    g=FLOOR
    wall=c.mask(box(16,CEILING,W-16,g))
    c.paint(wall,c.ramp([(CEILING,(32,27,42)),(210,(62,43,53)),(g,(48,31,40))]))
    def draw(p):
        # Shallow wall panels and a stepped brass proscenium. Doorway centers
        # and floor contacts are authored by the level and are not shifted.
        for x in (322,578,834,1090):
            p.rect(x-7,92,x+7,g-10,(52,31,41))
            p.rect(x-5,96,x-3,g-12,(119,80,54))
        for x in (336,592,848):
            p.rect(x,101,x+224,g-13,(65,41,54))
            p.rect(x+4,105,x+220,g-16,(52,36,49))
            # Art deco fan inlay, deliberately quiet behind the foreground.
            cx=x+112; top=199
            for angle in np.linspace(-math.pi*.92,-math.pi*.08,11):
                px=cx+98*math.cos(angle); py=top+78*math.sin(angle)
                p.line([(cx,top),(px,py)],.8,(94,64,67))
            p.ellipse(cx,top,7,5,(116,79,65))
        # Grand side curtains: folds gather at cords, then flare to hem.
        left=[(CEILING,16,305),(98,16,268),(158,16,222),(218,16,157),
              (252,16,143),(282,16,154),(360,16,176),(g-1,16,218)]
        right=[(y,W-b,W-a) for y,a,b in left]
        _velvet(p,left,SHOW_RED,tie=(252,16,143,1))
        _velvet(p,right,SHOW_RED,tie=(252,W-143,W-16,-1))
        # Pilasters and stepped crown, wood core with brass molding.
        for x in (26,W-46):
            p.rect(x,62,x+20,g,(88,42,40))
            _metal_strip(p,x+3,65,x+9,g-15,True)
            _metal_strip(p,x+12,65,x+17,g-15,True)
            _metal_strip(p,x-4,g-25,x+24,g)
        p.rect(16,CEILING,W-16,CEILING+55,SHOW_INK)
        _metal_strip(p,16,CEILING+2,W-16,CEILING+11)
        p.rect(16,CEILING+12,W-16,CEILING+44,(112,23,39))
        for x in range(44,W-20,56):
            p.ellipse(x,CEILING+43,30,15,(97,20,37))
            p.ellipse(x,CEILING+39,27,13,(159,39,57))
            p.line([(x-24,CEILING+46),(x,CEILING+51),(x+24,CEILING+46)],1.2,SHOW_GOLD)
        _metal_strip(p,16,CEILING+11,W-16,CEILING+16)
        for x in range(47,W-30,34):
            _bulb(p,x,CEILING+7,2.)
        # Center crest: a theatrical infinity medallion instead of a large
        # modern sign. Reuse the room's mathematical visual motif.
        p.ellipse(W/2,CEILING+30,52,25,SHOW_DARK)
        p.ellipse(W/2,CEILING+30,48,22,SHOW_HI)
        p.ellipse(W/2,CEILING+30,44,18,(47,64,73))
        pts=[(W/2+24*math.sin(t),CEILING+30+10*math.sin(t)*math.cos(t)*2) for t in np.linspace(0,math.tau,65)]
        p.line(pts,2.7,SHOW_HI)
        # The three distinct but equal-size prize doorways, with real trim
        # around the original x..x+48 portal openings. No changed door bounds.
        for n,x in enumerate(STAGE_DOORS,1):
            cx=x+DOOR_W/2
            accent=((58,102,119),(113,48,65),(94,103,70))[n-1]
            p.rect(x-25,g-150,x+DOOR_W+25,g,SHOW_INK)
            p.rect(x-21,g-146,x+DOOR_W+21,g,accent)
            # Recessed opening with an illuminated jamb, not a fake solid door.
            p.rect(x,g-132,x+DOOR_W,g,(24,20,29))
            p.poly([(x,g-132),(x+7,g-125),(x+7,g),(x,g)],(49,35,42))
            p.poly([(x+DOOR_W,g-132),(x+DOOR_W-5,g-125),(x+DOOR_W-5,g),(x+DOOR_W,g)],(39,29,36))
            for xx in (x-16,x+DOOR_W+5):
                _metal_strip(p,xx,g-143,xx+11,g,True)
                for yy in range(g-125,g-5,15): _bulb(p,xx+5.5,yy,2.7)
            _metal_strip(p,x-16,g-147,x+DOOR_W+16,g-132)
            for xx in np.linspace(x-10,x+DOOR_W+10,7): _bulb(p,xx,g-139,2.7)
            # Equal frame, separate colored badge. Three prize choices should
            # not visually suggest different probabilities before a reveal.
            p.poly([(cx-46,g-158),(cx-46,g-210),(cx-29,g-229),(cx+29,g-229),(cx+46,g-210),(cx+46,g-158)],SHOW_DARK)
            p.poly([(cx-42,g-161),(cx-42,g-208),(cx-27,g-225),(cx+27,g-225),(cx+42,g-208),(cx+42,g-161)],SHOW_HI)
            p.poly([(cx-38,g-164),(cx-38,g-206),(cx-25,g-221),(cx+25,g-221),(cx+38,g-206),(cx+38,g-164)],accent)
            p.ellipse(cx,g-193,25,25,SHOW_INK)
            p.ring(cx,g-193,24,1.2,SHOW_GOLD)
            _number(p,n,cx,g-193,28,(255,237,178))
            for xx in (cx-33,cx+33): _bulb(p,xx,g-190,2.4)
        # Probability board, exact 1:2 filled lengths and three tick columns.
        sx,sy=1010,150
        p.rect(sx-5,sy-5,sx+185,sy+115,SHOW_INK)
        _metal_strip(p,sx-3,sy-3,sx+183,sy+5)
        _metal_strip(p,sx-3,sy+105,sx+183,sy+113)
        _metal_strip(p,sx-3,sy+4,sx+5,sy+106,True)
        _metal_strip(p,sx+175,sy+4,sx+183,sy+106,True)
        p.rect(sx+6,sy+6,sx+174,sy+104,(27,40,48))
        for row,(fraction,col,num) in enumerate(((1/3,(96,179,205),1),(2/3,(231,181,82),2))):
            yy=sy+30+42*row
            p.rect(sx+14,yy-8,sx+146,yy+8,(47,58,65))
            p.rect(sx+14,yy-8,sx+14+132*fraction,yy+8,col)
            p.rect(sx+14,yy-8,sx+14+132*fraction,yy-6,mix(col,(255,255,220),.45))
            for xx in (sx+58,sx+102,sx+146): p.line([(xx,yy-10),(xx,yy+10)],.9,(105,117,118))
            _number(p,num,sx+157,yy-6,9,SHOW_HI)
            p.line([(sx+152,yy),(sx+162,yy)],.8,SHOW_HI)
            _number(p,3,sx+157,yy+6,9,SHOW_HI)
        # Existing chairs remain subdued scenic silhouettes at the sides of
        # this wall illustration; actual interactive seats are separate work.
        p.rect(16,g-10,W-16,g,(84,41,33))
        p.rect(16,g-10,W-16,g-8,(154,97,62))
        for x in list(range(110,300,50))+list(range(PRIZE_CASE[2]+24,1240,50)):
            p.poly([(x+2,g-26),(x+5,g-3),(x+9,g-3),(x+9,g-26)],(55,31,38))
            p.poly([(x+23,g-27),(x+24,g-2),(x+28,g-2),(x+28,g-27)],(63,34,37))
            p.ellipse(x+13,g-29,16,5,(97,35,47))
            p.rect(x+1,g-30,x+26,g-24,(115,46,56))
            p.poly([(x+20,g-28),(x+20,g-54),(x+24,g-57),(x+29,g-54),(x+27,g-28)],(112,44,54))
            p.line([(x+22,g-52),(x+22,g-32)],1,(154,78,79))
        for x in range(330,960,40):
            p.ellipse(x,g-5,7,4,(63,37,33))
            p.ellipse(x,g-7,5.2,2.7,SHOW_GOLD)
            p.ellipse(x,g-7.8,3.2,1.6,LAMP)
    _paint_opaque(c,draw)


def goat(c, k):
    # The actor at rest (`targets/characters/math_show_prizes.py`).
    from ..characters.math_show_prizes import goat_at_rest

    # Lifted by the ink's width, so the outline stays in the frame.
    goat_at_rest(c, 79.2)


def car(c, k):
    from ..characters.math_show_car import car_at_rest

    car_at_rest(c, 89.2, gift=True)


def car_plain(c, k):
    from ..characters.math_show_car import car_at_rest

    car_at_rest(c, 89.2, gift=False)


def closet_curtain(c, k):
    """Full lock-wall velvet, with a physical track and floor-length hem."""
    del k
    x0,y0,x1,y1=CLOSET_CURTAIN
    mid=(x0+x1)/2
    c.put(c.mask(box(x0,y0,x1,y1)),(94,24,39))
    def draw(p):
        for a,b in ((x0,mid),(mid,x1)):
            _velvet(p,[(y0,a,b),(y0+55,a,b),(y1,a,b)],SHOW_RED,folds=8)
            p.line([(a+1,y1-10),(b-1,y1-10)],2.0,SHOW_GOLD)
        p.rect(mid-1,y0+32,mid+1,y1,(58,18,29))
        p.rect(x0,y0,x1,y0+22,(91,22,36))
        for x in np.arange(x0+16,x1,32):
            p.ellipse(x,y0+23,18,11,(112,25,40))
            p.ellipse(x,y0+20,15,9,(163,41,57))
            p.line([(x-13,y0+28),(x,y0+32),(x+13,y0+28)],1.1,SHOW_GOLD)
        _metal_strip(p,x0,y0,x1,y0+8)
        for y in (y1-9,y1-7): p.rect(x0,y,x1,y+1,SHOW_HI)
        for x in np.arange(x0+2,x1-1,3.3):
            p.line([(x,y1-6),(x+.9,y1-1)],1.1,SHOW_GOLD)
        # Two pulls have actual hanging cords with simple knotted tassels.
        for x,dx in ((mid-7,-1),(mid+7,1)):
            ty=y1-70
            p.line([(mid+dx*2,y0+30),(x,ty-8)],1.6,SHOW_DARK)
            p.line([(mid+dx*2-0.6,y0+30),(x-.6,ty-8)],.8,SHOW_HI)
            p.ellipse(x,ty-4,3.7,5,SHOW_GOLD)
            p.poly([(x-3,ty),(x+3,ty),(x+5,ty+18),(x-5,ty+18)],SHOW_GOLD)
            for xx in (x-2,x,x+2): p.line([(xx,ty+2),(xx*1.02-x*.02,ty+17)],.7,SHOW_HI)
    _paint_opaque(c,draw)


def prize_case(c, k):
    """Glazed display cabinet, keeping the original 96 by 88 lock-wall frame.

    Translucent glass is a separate pass; the prize remains visible through it.
    """
    del k
    x0,y0,x1,y1=PRIZE_CASE
    # Faint blue-green glass, faceted side pane and reflected light, no halo.
    glass=c.mask(box(x0+4,y0+10,x1-4,y1-12))
    c.put(glass,(157,205,211),.13)
    c.put(c.mask(lambda p:p.poly([(x1-15,y0+13),(x1-4,y0+9),(x1-4,y1-13),(x1-15,y1-16)])),(104,171,180),.20)
    for sx,w in ((x0+16,3),(x0+23,2),(x1-25,3)):
        c.put(c.mask(lambda p:p.poly([(sx,y0+11),(sx+w,y0+11),(sx+w-10,y1-16),(sx-10,y1-16)]))*glass,(236,250,248),.22)
    def draw(p):
        p.rect(x0,y1-12,x1,y1,SHOW_INK)
        p.rect(x0+2,y1-10,x1-2,y1-1,(116,62,40))
        p.rect(x0+4,y1-9,x1-4,y1-3,(143,85,51))
        _metal_strip(p,x0,y1-14,x1,y1-10)
        p.rect(x0+31,y1-8,x1-31,y1-3,SHOW_GOLD)
        p.rect(x0+33,y1-7,x1-33,y1-4,SHOW_HI)
        for xx in (x0+34,x1-34): p.ellipse(xx,y1-5.5,.7,.7,SHOW_DARK)
        for xx in (x0+1,x1-5): _metal_strip(p,xx,y0+7,xx+4,y1-13,True)
        # Slender back mullion reads as depth, not an opaque wall over the chest.
        p.line([(x1-15,y0+14),(x1-15,y1-16)],.8,(147,186,184))
        _outline(p,[(x0,y0+8),(x0+8,y0),(x1-8,y0),(x1,y0+8),(x1,y0+12),(x0,y0+12)],SHOW_GOLD,width=1.)
        p.poly([(x0+8,y0+1),(x1-8,y0+1),(x1-3,y0+7),(x0+3,y0+7)],SHOW_HI)
        p.rect(x0+4,y0+8,x1-4,y0+10,(121,78,42))
        for xx in (x0+5,x1-5): p.ellipse(xx,y0+10,1.2,1.2,SHOW_DARK)
    _paint_opaque(c,draw)


# ---- The stage (`make_specs.py` `hotel_ballroom`) --------------------------
#: The stage room: its width, floor and ceiling; the alcoves' centres, their
#: half width, and their top. A panel fills an opening; a header hangs over
#: it from HEADER_TOP and hides the raised panel.
STAGE_W, STAGE_FLOOR = 1440, 736
ALCOVES = (540, 880, 1220)
ALCOVE_HALF, ALCOVE_TOP = 150, 526
HEADER_TOP, HEADER_HALF = 288, 160
HEADER_BOTTOM = 540
LIGHTS_HALF = 166
#: The prize case's west edge and width: the odds board hangs over it.
STAGE_CASE_X, STAGE_CASE_W = 150, 96
ACCENTS = ((58, 102, 119), (113, 48, 65), (94, 103, 70))


def stage(c, k):
    """The ballroom as one game-show stage: a back wall with three alcoves."""
    del k
    g = STAGE_FLOOR
    wash(c, (16, CEILING, STAGE_W - 16, g), (57, 38, 49), cloth=(52, 64, (102, 72, 81)))
    for x in ALCOVES:
        glazed_opening(c, (x - 112, 171, x + 112, 287), frame=(159, 103, 69), tint=(121, 90, 102))

    def draw(p):
        # Brass glazing bars above the three stage doors.
        for cx in ALCOVES:
            y = 264
            for angle in np.linspace(math.pi * 1.06, math.pi * 1.94, 11):
                tip = (cx + 108 * math.cos(angle), y + 91 * math.sin(angle))
                p.line([(cx, y), tip], 1.6, (126, 86, 66))
            p.ellipse(cx, y, 14, 8, (155, 102, 68))
        for x in (ALCOVES[0] - 170, ALCOVES[0] + 170, ALCOVES[1] + 170):
            p.rect(x - 11, 150, x + 11, g - 10, (85, 49, 49))
            p.rect(x - 6, 166, x - 3, g - 21, (133, 84, 58))
            p.rect(x + 5, 166, x + 8, g - 21, (53, 31, 41))
            _metal_strip(p, x - 14, 150, x + 14, 162)
        # The side curtains, drawn back and tied: narrow, so the stage is
        # the doors.
        left = [(CEILING, 16, 210), (100, 16, 180), (180, 16, 140), (270, 16, 104),
                (310, 16, 98), (350, 16, 106), (460, 16, 124), (g - 1, 16, 158)]
        right = [(y, STAGE_W - b, STAGE_W - a) for y, a, b in left]
        _velvet(p, left, SHOW_RED, tie=(310, 16, 98, 1), folds=9)
        _velvet(p, right, SHOW_RED, tie=(310, STAGE_W - 98, STAGE_W - 16, -1), folds=9)
        for x in (26, STAGE_W - 46):
            p.rect(x, 80, x + 20, g, (88, 42, 40))
            _metal_strip(p, x + 3, 83, x + 9, g - 15, True)
            _metal_strip(p, x + 12, 83, x + 17, g - 15, True)
        # The proscenium's valance and its bulbs.
        p.rect(16, CEILING, STAGE_W - 16, CEILING + 70, SHOW_INK)
        _metal_strip(p, 16, CEILING + 2, STAGE_W - 16, CEILING + 11)
        p.rect(16, CEILING + 12, STAGE_W - 16, CEILING + 58, (112, 23, 39))
        for x in range(44, STAGE_W - 20, 64):
            p.ellipse(x, CEILING + 57, 34, 17, (97, 20, 37))
            p.ellipse(x, CEILING + 52, 31, 15, (159, 39, 57))
            p.line([(x - 28, CEILING + 60), (x, CEILING + 66), (x + 28, CEILING + 60)], 1.3, SHOW_GOLD)
        _metal_strip(p, 16, CEILING + 11, STAGE_W - 16, CEILING + 16)
        for x in range(47, STAGE_W - 30, 34):
            _bulb(p, x, CEILING + 7, 2.2)
        # The infinity crest.
        cx0, cy0 = STAGE_W / 2, CEILING + 120
        p.ellipse(cx0, cy0, 78, 36, SHOW_DARK)
        p.ellipse(cx0, cy0, 73, 32, SHOW_HI)
        p.ellipse(cx0, cy0, 67, 27, (47, 64, 73))
        pts = [(cx0 + 36 * math.sin(t), cy0 + 15 * math.sin(t) * math.cos(t) * 2) for t in np.linspace(0, math.tau, 81)]
        p.line(pts, 3.4, SHOW_HI)
        # Each alcove: a deep recess, a showroom floor, and a spotlight from
        # above. What stands in it stands on the stage floor.
        for n, cx in enumerate(ALCOVES, 1):
            x0, x1 = cx - ALCOVE_HALF, cx + ALCOVE_HALF
            p.rect(x0 - 12, ALCOVE_TOP - 4, x1 + 12, g, SHOW_INK)
            p.rect(x0, ALCOVE_TOP, x1, g, (21, 18, 27))
            p.poly([(x0, ALCOVE_TOP), (x0 + 22, ALCOVE_TOP + 18), (x0 + 22, g - 20), (x0, g)], (40, 31, 38))
            p.poly([(x1, ALCOVE_TOP), (x1 - 22, ALCOVE_TOP + 18), (x1 - 22, g - 20), (x1, g)], (34, 27, 34))
            p.rect(x0 + 22, ALCOVE_TOP + 18, x1 - 22, g - 20, (28, 24, 34))
            p.poly([(x0, g), (x0 + 22, g - 20), (x1 - 22, g - 20), (x1, g)], (58, 44, 42))
            for xx in np.linspace(x0 + 30, x1 - 30, 9):
                p.line([(xx, g - 19), (cx + (xx - cx) * 1.12, g - 1)], .7, (76, 58, 52))
            p.poly([(cx - 30, ALCOVE_TOP + 18), (cx + 30, ALCOVE_TOP + 18), (cx + 120, g - 20), (cx - 120, g - 20)],
                   mix((28, 24, 34), (255, 236, 190), .10))
            p.ellipse(cx, g - 22, 112, 8, mix((58, 44, 42), (255, 236, 190), .14))
            p.ellipse(cx, ALCOVE_TOP + 22, 14, 5, (255, 226, 150))
            # The jambs, wood with a brass bead.
            for xx in (x0 - 12, x1):
                p.rect(xx, ALCOVE_TOP - 4, xx + 12, g, (88, 42, 40))
                _metal_strip(p, xx + 4, ALCOVE_TOP, xx + 8, g - 4, True)
        # The odds board, over the prize case.
        sx, sy = STAGE_CASE_X + STAGE_CASE_W // 2 - 90, 372
        p.rect(sx - 5, sy - 5, sx + 185, sy + 115, SHOW_INK)
        _metal_strip(p, sx - 3, sy - 3, sx + 183, sy + 5)
        _metal_strip(p, sx - 3, sy + 105, sx + 183, sy + 113)
        p.rect(sx + 6, sy + 6, sx + 174, sy + 104, (27, 40, 48))
        for row, (fraction, col, num) in enumerate(((1 / 3, (96, 179, 205), 1), (2 / 3, (231, 181, 82), 2))):
            yy = sy + 30 + 42 * row
            p.rect(sx + 14, yy - 8, sx + 146, yy + 8, (47, 58, 65))
            p.rect(sx + 14, yy - 8, sx + 14 + 132 * fraction, yy + 8, col)
            _number(p, num, sx + 157, yy - 6, 9, SHOW_HI)
            p.line([(sx + 152, yy), (sx + 162, yy)], .8, SHOW_HI)
            _number(p, 3, sx + 157, yy + 6, 9, SHOW_HI)
        # The stage's lip and its footlights.
        p.rect(16, g - 10, STAGE_W - 16, g, (84, 41, 33))
        p.rect(16, g - 10, STAGE_W - 16, g - 8, (154, 97, 62))
        for x in range(ALCOVES[0] - 170, ALCOVES[-1] + 190, 44):
            p.ellipse(x, g - 5, 7, 4, (63, 37, 33))
            p.ellipse(x, g - 7, 5.2, 2.7, SHOW_GOLD)
            p.ellipse(x, g - 7.8, 3.2, 1.6, LAMP)
    _paint_opaque(c, draw)


#: The width of a wing past a stage wall (`make_specs.py` `STAGE_WING`).
WING_W = 160


def wing(east):
    """A wing: backstage dark, the valance carried on from the stage, and a
    velvet leg hung from a rail to the floor, gathered toward the stage."""

    def draw_wing(c, k):
        del k
        g = STAGE_FLOOR
        c.paint(c.mask(box(0, CEILING, WING_W, g)),
                c.ramp([(CEILING, (24, 20, 32)), (360, (40, 29, 38)), (g, (30, 21, 29))]))

        def x(v):
            return WING_W - v if east else v

        def draw(p):
            # The leg: wide at the rail, drawn in a little toward the stage
            # at the floor, so it hangs and does not read as a wall.
            leg = [(CEILING + 58, x(4), x(WING_W)), (260, x(10), x(WING_W)), (520, x(16), x(WING_W)),
                   (g - 1, x(12), x(WING_W))]
            leg = [(y, min(a, b), max(a, b)) for y, a, b in leg]
            _velvet(p, leg, SHOW_RED, folds=5)
            p.line([(leg[-1][1] + 2, g - 12), (leg[-1][2] - 2, g - 12)], 2.0, SHOW_GOLD)
            # The valance and its bulbs, as the stage's.
            p.rect(0, CEILING, WING_W, CEILING + 70, SHOW_INK)
            _metal_strip(p, 0, CEILING + 2, WING_W, CEILING + 11)
            p.rect(0, CEILING + 12, WING_W, CEILING + 58, (112, 23, 39))
            for cx in (x(40), x(104)):
                p.ellipse(cx, CEILING + 57, 34, 17, (97, 20, 37))
                p.ellipse(cx, CEILING + 52, 31, 15, (159, 39, 57))
                p.line([(cx - 28, CEILING + 60), (cx, CEILING + 66), (cx + 28, CEILING + 60)], 1.3, SHOW_GOLD)
            _metal_strip(p, 0, CEILING + 11, WING_W, CEILING + 16)
            for bx in range(15, WING_W, 34):
                _bulb(p, x(bx), CEILING + 7, 2.2)

        _paint_opaque(c, draw)

    return draw_wing


def panel(n):
    """Door panel n: a lacquered roller door with the number in a lit disc."""
    def make(c, k):
        del k
        cx = ALCOVES[n - 1]
        x0, x1, y0, y1 = cx - ALCOVE_HALF, cx + ALCOVE_HALF, ALCOVE_TOP, STAGE_FLOOR
        accent = ACCENTS[n - 1]
        c.put(c.mask(box(x0, y0, x1, y1)), accent)

        def draw(p):
            p.rect(x0, y0, x1, y1, SHOW_INK)
            p.rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, accent)
            # Roller slats: each a lit top edge and a dark seam.
            for y in np.arange(y0 + 14, y1 - 6, 14):
                p.rect(x0 + 3, y - 1, x1 - 3, y + 1, scale(accent, .62))
                p.rect(x0 + 3, y + 1, x1 - 3, y + 2, scale(accent, 1.25))
            # A gold inset frame and the number disc.
            p.line([(x0 + 18, y0 + 18), (x1 - 18, y0 + 18), (x1 - 18, y1 - 18), (x0 + 18, y1 - 18), (x0 + 18, y0 + 18)], 2.0, SHOW_GOLD)
            cy = (y0 + y1) / 2 - 6
            p.ellipse(cx, cy, 58, 58, SHOW_DARK)
            p.ellipse(cx, cy, 54, 54, SHOW_HI)
            p.ellipse(cx, cy, 48, 48, SHOW_INK)
            p.ring(cx, cy, 46, 1.4, SHOW_GOLD)
            _number(p, n, cx, cy, 62, (255, 237, 178))
            for xx in (cx - 84, cx + 84):
                _bulb(p, xx, cy, 4.0)
            # The handle bar at the foot.
            _metal_strip(p, x0 + 30, y1 - 16, x1 - 30, y1 - 9)
        _paint_opaque(c, draw)
    return make


def header(n):
    """The header over alcove n: a gold-trimmed lintel, its badge, and the
    box the raised panel rolls into."""
    def make(c, k):
        del k
        cx = ALCOVES[n - 1]
        x0, x1, y0, y1 = cx - HEADER_HALF, cx + HEADER_HALF, HEADER_TOP, HEADER_BOTTOM
        accent = ACCENTS[n - 1]
        c.put(c.mask(box(x0, y0, x1, y1)), (64, 36, 44))

        def draw(p):
            p.rect(x0, y0, x1, y1, SHOW_INK)
            p.rect(x0 + 4, y0 + 4, x1 - 4, y1 - 4, (88, 42, 40))
            for y in np.arange(y0 + 30, y1 - 40, 24):
                p.rect(x0 + 10, y, x1 - 10, y + 2, (70, 33, 36))
            _metal_strip(p, x0, y1 - 18, x1, y1 - 6)
            _metal_strip(p, x0, y0, x1, y0 + 8)
            # The badge.
            by = y0 + 108
            p.poly([(cx - 70, by + 60), (cx - 70, by - 40), (cx - 46, by - 70), (cx + 46, by - 70), (cx + 70, by - 40), (cx + 70, by + 60)], SHOW_DARK)
            p.poly([(cx - 64, by + 55), (cx - 64, by - 37), (cx - 43, by - 64), (cx + 43, by - 64), (cx + 64, by - 37), (cx + 64, by + 55)], SHOW_HI)
            p.poly([(cx - 58, by + 50), (cx - 58, by - 34), (cx - 40, by - 58), (cx + 40, by - 58), (cx + 58, by - 34), (cx + 58, by + 50)], accent)
            p.ellipse(cx, by, 38, 38, SHOW_INK)
            p.ring(cx, by, 36, 1.6, SHOW_GOLD)
            _number(p, n, cx, by, 44, (255, 237, 178))
            for xx in np.linspace(x0 + 16, x1 - 16, 11):
                _bulb(p, xx, y1 - 12, 3.0)
        _paint_opaque(c, draw)
    return make


def lights(c, k):
    """The lit bulbs of an alcove's frame: a row under its header and a
    column down each jamb, with their glow. Drawn over the dark bulbs; a win
    flashes them."""
    del k
    cx = ALCOVES[0]
    x0, x1 = cx - LIGHTS_HALF, cx + LIGHTS_HALF
    glow = c.mask(lambda p: [p.ellipse(x, y, 9, 9) for x, y in _light_points(cx)])
    c.put(glow, (255, 214, 120), .35)

    def draw(p):
        for x, y in _light_points(cx):
            p.ellipse(x, y, 4.4, 4.4, (255, 205, 96))
            p.ellipse(x - .6, y - .8, 3.0, 3.0, (255, 246, 200))
    _paint_opaque(c, draw)


def _light_points(cx):
    pts = [(x, HEADER_BOTTOM - 12) for x in np.linspace(cx - HEADER_HALF + 16, cx + HEADER_HALF - 16, 11)]
    for y in np.arange(ALCOVE_TOP + 14, STAGE_FLOOR - 6, 22):
        pts += [(cx - ALCOVE_HALF - 6, y), (cx + ALCOVE_HALF + 6, y)]
    return pts


PIECES: Dict[str, Piece] = {
    "math_ballroom_room": Piece((16, CEILING, W - 16, FLOOR), ballroom),
    "math_goat": Piece((0, 0, 100, 80), goat),
    "math_car": Piece((0, 0, 210, 90), car),
    "math_car_plain": Piece((0, 0, 210, 90), car_plain),
    "math_closet_curtain": Piece(CLOSET_CURTAIN, closet_curtain),
    "math_prize_case": Piece(PRIZE_CASE, prize_case),
    # The stage at one unit a pixel: it is large, and seen from far.
    "math_show_stage": Piece((16, CEILING, STAGE_W - 16, STAGE_FLOOR), stage, px=1.0),
    **{f"math_show_panel_{n}": Piece((ALCOVES[n - 1] - ALCOVE_HALF, ALCOVE_TOP, ALCOVES[n - 1] + ALCOVE_HALF, STAGE_FLOOR), panel(n)) for n in (1, 2, 3)},
    **{f"math_show_header_{n}": Piece((ALCOVES[n - 1] - HEADER_HALF, HEADER_TOP, ALCOVES[n - 1] + HEADER_HALF, HEADER_BOTTOM), header(n)) for n in (1, 2, 3)},
    "math_show_wing_west": Piece((0, CEILING, WING_W, STAGE_FLOOR), wing(False)),
    "math_show_wing_east": Piece((0, CEILING, WING_W, STAGE_FLOOR), wing(True)),
    "math_show_lights": Piece((ALCOVES[0] - LIGHTS_HALF - 10, HEADER_BOTTOM - 24, ALCOVES[0] + LIGHTS_HALF + 10, STAGE_FLOOR), lights),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
