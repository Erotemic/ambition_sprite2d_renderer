"""QED-TV, Eureka's television station (gate address SCIENCE): its front on
the lecture hall's terrace and its rooms inside, where Will Force, the
Science Horse, reads the evening news.

The rooms are `eureka_quad` and `eureka_qed_studios`
(`game/ambition_map_assets/ambition_content/generators/eureka/make_specs.py`).
Each piece is drawn in its room's own coordinates (`_district_props`) on the
walk lines that the room places:

- `quad_qed_front` (the quad): a cream studio block of the 1970s on the
  terrace (y 576, x 1620..2030), west of the observatory. A band of studio
  windows, a lit ON AIR box over the glass doors (the door zone, x
  1660..1708), the station's sign (a horseshoe magnet with its field lines,
  and QED-TV in lit letters), a dish on the roof and a red-and-white
  transmitter mast with a beacon.
- `qed_reception`: wood panels under burgundy and gold paper, the front desk
  (y 600, x 180..330) with a Petri dish on it, the waiting couch (y 608, x
  440..560), a shelf of the anchor's three EMMC2 awards and a wall of his
  portraits.
- `qed_studio`: the set. The painted backdrop of Eureka and its tether
  behind the anchor desk (y 584, x 780..960), two pedestal cameras with
  teleprompters, the lighting grid and its lamps, the ON AIR light, and the
  demonstration area: a Van de Graaff generator, a board that says
  what one horsepower is, and the corner of the house band, Quine: a rug and a
  chalkboard with a program that prints itself.
- `qed_production`: the monitor wall and its service walk, the vision mixer
  (y 600, x 1700..1940), and the weather centre's green wall.

Animations: ``idle``, 1 frame each, and more for the parts that move. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import math

import numpy as np

from . import _toon_loops as TL
from ._district_props import DoorLeaf, Piece, split_door, targets
from ._town_kit import box
from .eureka_props import BRASS, GOLD, NAVY, OAK_DARK, OAK_LIGHT, PAL, pendant
from .math_town_interiors import letters

# ---- The numbers of the rooms (`make_specs.py`) ------------------------------------------------

TERRACE = 576
FRONT = (1620, 2030)
FRONT_TOP = 352
QED_DOOR = (1660, 1708)

FLOOR, CEILING = 640, 32
DESK = (180, 330, 600)
COUCH = (440, 560, 608)
ANCHOR_DESK = (780, 960, 584)
GRID = (600, 1580, 340)
PRODUCTION_WALK = (1616, 2000, 400)
#: The Van de Graaff generator's middle, the band's chalkboard and its rug.
GENERATOR = 1552
QUINE_BOARD = (1226, 368, 1466, 492)
BAND_RUG = (1204, 1500)
CONSOLE = (1700, 1940, 600)
PARTITION = 1600

# ---- The station's colours ----------------------------------------------------------------------

CREAM = (236, 226, 204)
CREAM_DARK = (196, 184, 160)
BURGUNDY = (122, 31, 46)
BURGUNDY_DARK = (82, 20, 32)
CHROME = (196, 204, 212)
CHROME_DARK = (110, 118, 128)
GLASS = (120, 170, 200)
GLASS_DARK = (40, 64, 86)
ON_AIR = (236, 54, 48)
WARM = (255, 214, 150)
MUSTARD = (201, 154, 60)
ORANGE = (214, 110, 48)
WALNUT = (96, 62, 40)
KEY_GREEN = (64, 176, 84)
SCREEN = (24, 30, 36)
INK = (30, 30, 36)


# The visual vocabulary is local to QED: warm enamel and walnut in public
# areas, dark graphite equipment and restrained signal colours on the set.
DARK = (29, 33, 42)
METAL = (75, 85, 96)
METAL_LT = (152, 162, 170)
PAPER = (240, 228, 200)
TEAL = (64, 137, 145)
RED = (170, 42, 51)


def rect(c, x0, y0, x1, y1, colour, a=1.0):
    c.put(c.mask(box(x0, y0, x1, y1)), colour, a)


def poly(c, pts, colour, a=1.0):
    c.put(c.mask(lambda p: p.poly(pts)), colour, a)


def oval(c, x, y, rx, ry, colour, a=1.0):
    c.put(c.mask(lambda p: p.ellipse(x, y, rx, ry)), colour, a)


def stroke(c, pts, width, colour, a=1.0):
    c.put(c.mask(lambda p: p.line(pts, width)), colour, a)


def round_mask(c, x0, y0, x1, y1, radius):
    r = min(radius, (x1-x0)/2, (y1-y0)/2)
    return c.mask(lambda p: (p.rect(x0+r, y0, x1-r, y1),
                              p.rect(x0, y0+r, x1, y1-r),
                              [p.ellipse(x, y, r) for x in (x0+r,x1-r)
                               for y in (y0+r,y1-r)]))


def rounded(c, x0, y0, x1, y1, r, colour):
    c.put(round_mask(c, x0, y0, x1, y1, r), colour)


def panel(c, x0, y0, x1, y1, colour, rim=METAL, r=3, edge=2):
    rounded(c, x0, y0, x1, y1, r, DARK)
    rounded(c, x0+0.8, y0+0.8, x1-0.8, y1-0.8, max(1,r-0.8), rim)
    rounded(c, x0+edge, y0+edge, x1-edge, y1-edge, max(0.8,r-edge), colour)


def label(c, text, cx, y, height, colour=PAPER, max_width=None, width=0.8):
    # The town lettering's advance is 0.9 * height per character.
    if max_width is not None:
        height = min(height, max_width / max(1, 0.9*len(text)-1.4/6))
    letters(c, text, cx, y, height, colour, width=width, centre=True)


#: A Python program whose output is its own two lines.
SELF_PRINTING = (r"s = 's = %r\nprint(s %% s)'", "print(s % s)")

#: The code hand's glyphs, on the lettering's 4 by 6 unit cell.
CODE_GLYPHS = {
    "s": [[(3.3, 2.3), (1.4, 2.0), (0.7, 2.9), (3.1, 4.4), (2.6, 5.8), (0.6, 5.7)]],
    "p": [[(0.8, 2.1), (0.8, 7.4)], [(0.8, 2.5), (2.4, 2.0), (3.3, 3.1), (3.2, 5.0), (2.2, 5.9), (0.8, 5.4)]],
    "r": [[(0.9, 2.1), (0.9, 6.0)], [(0.9, 3.2), (2.0, 2.1), (3.2, 2.4)]],
    "i": [[(2.0, 2.2), (2.0, 6.0)], [(2.0, 0.6), (2.0, 0.9)]],
    "n": [[(0.8, 2.1), (0.8, 6.0)], [(0.8, 3.0), (2.0, 2.1), (3.1, 2.8), (3.1, 6.0)]],
    "t": [[(1.8, 0.7), (1.8, 5.2), (2.5, 6.0), (3.3, 5.7)], [(0.7, 2.2), (3.2, 2.2)]],
    "(": [[(2.7, 0.0), (1.5, 1.6), (1.5, 4.8), (2.7, 6.6)]],
    ")": [[(1.3, 0.0), (2.5, 1.6), (2.5, 4.8), (1.3, 6.6)]],
    "%": [[(3.3, 0.3), (0.7, 6.0)], [(0.6, 0.5), (1.5, 0.5), (1.5, 1.8), (0.6, 1.8), (0.6, 0.5)],
          [(2.5, 4.5), (3.4, 4.5), (3.4, 5.8), (2.5, 5.8), (2.5, 4.5)]],
    "\\": [[(0.8, 0.0), (3.2, 6.4)]],
    "'": [[(2.0, 0.0), (2.0, 1.7)]],
    "=": [[(0.6, 2.9), (3.4, 2.9)], [(0.6, 4.6), (3.4, 4.6)]],
    " ": [],
}


def chalk_code(c, text, x, y, height, colour):
    """`text` in lower case chalk from `x`: a glyph it has no strokes for is an error."""
    unit = height / 6.0
    lines = [[(x + (i * 5.05 + px) * unit, y + py * unit) for px, py in path]
             for i, ch in enumerate(text) for path in CODE_GLYPHS[ch]]
    c.put(c.mask(lambda p: [p.line(run, unit * 0.75) for run in lines]), colour)


def screws(c, pts, r=1.4):
    c.put(c.mask(lambda p: [p.ellipse(x,y,r) for x,y in pts]), DARK)
    c.put(c.mask(lambda p: [p.line([(x-r*.55,y-r*.55),(x+r*.55,y+r*.55)],.65) for x,y in pts]), METAL_LT)


def magnet(c, cx, cy, r, w=None):
    """Station identity: enamel horseshoe, silver pole shoes and flux arcs."""
    w = w or r * .44
    arc = c.mask(lambda p: p.ring(cx, cy, r, w))
    c.put(arc * (c.y <= cy).astype(np.float32), ON_AIR)
    c.put(c.mask(lambda p: [p.rect(x-w/2,cy-1,x+w/2,cy+r*.85) for x in (cx-r+w/2,cx+r-w/2)]), ON_AIR)
    c.put(c.mask(lambda p: [p.rect(x-w/2,cy+r*.55,x+w/2,cy+r*.85) for x in (cx-r+w/2,cx+r-w/2)]), CHROME)
    for rr in (.36,.65):
        m = c.mask(lambda p: p.ring(cx,cy+r*.85,r*rr,max(.5,r*.075)))
        c.put(m*(c.y>=cy+r*.85), GOLD)


def qed_sign(c,x0,y0,x1,y1):
    h = y1-y0
    panel(c,x0,y0,x1,y1,BURGUNDY_DARK,BRASS,r=4,edge=3)
    rect(c,x0+4,y0+4,x1-4,y0+5.5,(174,77,71))
    magnet(c,x0+h*.52,y0+h*.41,h*.24)
    rect(c,x0+h*.96,y0+8,x0+h*.99,y1-8,GOLD)
    left=x0+h*1.12
    label(c,"QED-TV",(left+x1-8)/2,y0+h*.16,h*.50,PAPER,x1-left-14,width=1.05)
    label(c,"SCIENCE TELEVISION",(left+x1-8)/2,y0+h*.76,h*.12,GOLD,x1-left-14)
    screws(c,[(x0+4,y0+4),(x1-4,y0+4),(x0+4,y1-4),(x1-4,y1-4)],.9)


def on_air(c,cx,cy,w=46,h=16,lit=True):
    panel(c,cx-w/2-3,cy-h/2-3,cx+w/2+3,cy+h/2+3,(112,26,33),METAL,r=3,edge=2)
    rounded(c,cx-w/2,cy-h/2,cx+w/2,cy+h/2,2,RED if lit else BURGUNDY_DARK)
    rect(c,cx-w/2+2,cy-h/2+1,cx+w/2-2,cy-h/2+2,(255,150,115),.6)
    label(c,"ON AIR",cx,cy-h*.27,h*.54,(255,237,202),w-6,width=1.05)
    if lit:
        c.light(c.mask(lambda p: p.ellipse(cx,cy,w*.64,h*.90),blur=5),ON_AIR,.18)


def front(c,k):
    x0,x1=FRONT; top,g=FRONT_TOP,TERRACE; d0,d1=QED_DOOR
    # Tapered lattice tower, continuous red/white paint bands on the steel.
    mx,mt=1960,82
    def side(y):
        return 4+11*(y-mt)/(top-mt)
    for i,y in enumerate(range(mt,top,22)):
        yy=min(y+22,top); a,b=side(y),side(yy); col=RED if (i//2)%2==0 else CREAM
        stroke(c,[(mx-a,y),(mx-b,yy)],3.2,DARK)
        stroke(c,[(mx+a,y),(mx+b,yy)],3.2,DARK)
        c.put(c.mask(lambda p: (p.line([(mx-a,y),(mx-b,yy)],2),p.line([(mx+a,y),(mx+b,yy)],2),p.line([(mx-a,y),(mx+b,yy)],1.4),p.line([(mx+a,y),(mx-b,yy)],1.4),p.line([(mx-b,yy),(mx+b,yy)],1.5))),col)
    rect(c,mx-9,mt-5,mx+9,mt+2,METAL)
    stroke(c,[(mx,mt),(mx,38)],2.5,METAL_LT)
    oval(c,mx,38,4.5,5,RED); oval(c,mx-1,36,2,2,(255,193,138))
    stroke(c,[(mx,33),(mx,12)],1.6,METAL_LT)
    oval(c,mx,11.5,1.6,1.5,CHROME)
    # Flat elevation: framed bays and limestone panels, not an extruded box.
    rect(c,x0,top,x1,g,DARK)
    rect(c,x0+2,top+2,x1-2,g,CREAM)
    rect(c,x0+2,top+75,x1-2,top+91,CREAM_DARK)
    rect(c,x0+2,g-22,x1-2,g,(133,129,120))
    rect(c,x0+2,g-22,x1-2,g-18,METAL_LT)
    for x in (x0+8,x0+108,x0+210,x0+312,x1-10):
        rect(c,x-1,top+90,x+1,g-22,CREAM_DARK)
    rect(c,x0-6,top-10,x1+6,top+6,DARK)
    rect(c,x0-5,top-9,x1+5,top+2,CREAM_DARK)
    rect(c,x0-5,top-9,x1+5,top-6,PAPER)
    # Parabolic uplink dish: ribbed reflector, feed horn, bracket, pedestal.
    dx,dy=1700,top-10
    rect(c,dx-16,dy-6,dx+16,dy,METAL)
    rect(c,dx-4,dy-38,dx+4,dy-5,METAL_LT)
    stroke(c,[(dx-12,dy-48),(dx,dy-31),(dx+18,dy-53)],4,METAL)
    # Side-view curve with concave open side, sampled parametrically.
    curve=[(dx-33+66*t,dy-55-27*t+18*4*t*(1-t)) for t in np.linspace(0,1,29)]
    # The reflector's lower convex surface is visible in profile.
    pts=curve+[(x+1.5,y+6.5) for x,y in reversed(curve)]
    poly(c,pts,CHROME_DARK); stroke(c,curve,2.8,CHROME)
    stroke(c,[(dx-22,dy-55),(dx+7,dy-99),(dx+20,dy-60)],2,METAL)
    oval(c,dx,dy-45,3.5,3.5,METAL_LT)
    oval(c,dx+7,dy-99,4,3,GOLD)
    # Windows form a single band, interrupted by structural piers.
    rect(c,x0+132,top+101,x1-14,top+168,DARK)
    for wx in range(x0+140,x1-36,54):
        rect(c,wx,top+108,wx+42,top+160,GLASS_DARK)
        rect(c,wx+2,top+110,wx+40,top+158,(65,105,130))
        poly(c,[(wx+3,top+111),(wx+13,top+111),(wx+33,top+158),(wx+24,top+158)],(142,182,197),.26)
        rect(c,wx+19,top+109,wx+21,top+160,METAL)
        rect(c,wx+3,top+148,wx+39,top+150,METAL_LT)
    rect(c,x0+130,top+168,x1-10,top+172,CREAM_DARK)
    qed_sign(c,x0+35,top+10,x0+303,top+64)
    label(c,"QED",x1-52,top+29,18,BURGUNDY_DARK,62,width=1.2)
    label(c,"EUREKA",x1-52,top+53,7,WALNUT,65)
    # Glazed entrance with real mullions and door pulls. Door hit zone unchanged.
    rect(c,d0-18,g-112,d1+18,g,DARK)
    rect(c,d0-14,g-108,d1+14,g,CHROME_DARK)
    for a,b in ((d0-10,(d0+d1)/2-2),((d0+d1)/2+2,d1+10)):
        rect(c,a,g-104,b,g-3,(94,139,166))
        poly(c,[(a+2,g-103),(a+12,g-103),(b-2,g-65),(b-2,g-45)],(187,210,221),.24)
        rect(c,a,g-56,b,g-53,METAL_LT)
        rect(c,a,g-8,b,g-3,METAL)
    for x in ((d0+d1)/2-7,(d0+d1)/2+7):
        stroke(c,[(x,g-54),(x,g-38)],3,CHROME)
    rect(c,d0-30,g-124,d1+30,g-112,DARK)
    rect(c,d0-29,g-123,d1+29,g-114,BURGUNDY)
    rect(c,d0-29,g-123,d1+29,g-121,GOLD)
    on_air(c,(d0+d1)/2,g-138,w=53,h=15)
    for px in (d0-38,d1+40):
        poly(c,[(px-14,g-26),(px+14,g-26),(px+10,g),(px-10,g)],METAL)
        rect(c,px-15,g-27,px+15,g-23,CHROME_DARK)
        for ox,oy in ((-8,-35),(3,-44),(9,-33),(-1,-30)):
            oval(c,px+ox,g+oy,8,12,(52,104,70))
            stroke(c,[(px+ox,g+oy-7),(px,g-26)],.9,(101,150,88))


def wallpaper(c,x0,y0,x1,y1):
    rect(c,x0,y0,x1,y1,(109,49,53))
    # A low-contrast mid-century atom pattern, rather than a wall of bright rings.
    m=c.mask(lambda p:[p.ring(x,y,8,.8) for x in range(int(x0)+16,int(x1),40) for y in range(int(y0)+20,int(y1),40)])
    c.put(m,(148,83,65),.65)
    c.put(c.mask(lambda p:[p.ellipse(x+20,y+20,1.6) for x in range(int(x0)+16,int(x1)-16,40) for y in range(int(y0)+20,int(y1)-16,40)]),GOLD,.34)


def wainscot(c,x0,x1,y0):
    rect(c,x0,y0,x1,FLOOR,(91,61,46))
    for x in range(int(x0)+6,int(x1)-9,58):
        r=min(x+52,x1-3)
        rect(c,x,y0+12,r,FLOOR-7,(119,82,56))
        rect(c,x+2,y0+14,r-2,FLOOR-9,(104,69,47))
        rect(c,x+2,y0+14,r-2,y0+16,(145,105,69))
    rect(c,x0,y0,x1,y0+4,BRASS)
    rect(c,x0,FLOOR-6,x1,FLOOR,WALNUT)


def award(c,x,base):
    panel(c,x-12,base-8,x+12,base,INK,BRASS,r=1.5,edge=1.2)
    rect(c,x-6,base-6,x+6,base-3,GOLD)
    poly(c,[(x-4,base-8),(x+4,base-8),(x+2,base-25),(x-2,base-25)],BRASS)
    oval(c,x,base-29,3.6,4.2,GOLD)
    stroke(c,[(x-2,base-22),(x-9,base-31),(x-8,base-40)],2.5,GOLD)
    stroke(c,[(x+2,base-22),(x+9,base-31),(x+8,base-40)],2.5,GOLD)
    for a in (0,np.pi/3,2*np.pi/3):
        points=[(x+8*np.cos(t)*np.cos(a)-3*np.sin(t)*np.sin(a),base-43+8*np.cos(t)*np.sin(a)+3*np.sin(t)*np.cos(a)) for t in np.linspace(0,2*np.pi,40)]
        stroke(c,points,.9,GOLD)
    oval(c,x,base-43,2.2,2.2,(255,229,149))


def anchor_bust(c,x,y,w,h):
    """Graphic miniature of the current Will Force design (horse, swept mane,
    moustache, cream shirt, burgundy coat and bow tie). Local normalized art
    is shared by the framed publicity photos and the CRT feed."""
    def pp(pts,col):
        poly(c,[(x+u*w,y+v*h) for u,v in pts],col)
    def el(u,v,rx,ry,col):
        oval(c,x+u*w,y+v*h,rx*w,ry*h,col)
    skin=(179,106,60); hair=(53,36,30); nose=(118,69,46)
    pp([(0.10,1),(.13,.79),(.28,.69),(.70,.68),(.89,.81),(.94,1)],DARK)
    pp([(.12,1),(.16,.80),(.32,.70),(.69,.69),(.86,.82),(.91,1)],BURGUNDY)
    pp([(.34,.71),(.64,.71),(.59,.98),(.42,.98)],PAPER)
    pp([(.30,.71),(.39,.79),(.33,.83),(.44,1),(.29,.87),(.25,.77)],(156,51,57))
    pp([(.70,.71),(.61,.79),(.66,.83),(.56,1),(.73,.87),(.75,.77)],(156,51,57))
    pp([(.43,.78),(.49,.82),(.57,.78),(.58,.89),(.50,.86),(.42,.90)],RED)
    # Horse neck, long muzzle, ears, mane and moustache.
    pp([(.38,.71),(.39,.48),(.31,.25),(.38,.17),(.60,.14),(.68,.27),(.70,.49),(.77,.58),(.73,.66),(.58,.73)],skin)
    pp([(.37,.27),(.29,.07),(.36,.04),(.46,.24)],hair)
    pp([(.57,.24),(.60,.03),(.68,.06),(.66,.26)],skin)
    pp([(.61,.19),(.63,.08),(.65,.12),(.64,.22)],(122,68,49))
    pp([(.30,.29),(.26,.20),(.38,.11),(.49,.09),(.68,.13),(.73,.24),(.59,.19),(.47,.26),(.37,.25),(.35,.50),(.40,.67),(.31,.59)],hair)
    pp([(.43,.16),(.55,.13),(.63,.17),(.47,.20)],(93,61,43))
    pp([(.54,.28),(.61,.30),(.60,.37),(.55,.40),(.51,.36)],PAPER)
    el(.62,.36,.047,.035,PAPER); el(.642,.36,.019,.028,INK)
    pp([(.56,.31),(.66,.30),(.68,.32),(.57,.34)],hair)
    el(.72,.57,.09,.064,nose); el(.744,.553,.019,.018,INK)
    pp([(.58,.57),(.64,.54),(.69,.55),(.73,.60),(.65,.59),(.60,.62),(.56,.60)],hair)
    stroke(c,[(x+.65*w,y+.64*h),(x+.73*w,y+.62*h)],max(.6,.013*w),DARK)


def portrait(c,x,y,w=54,h=66,pose=0):
    panel(c,x-4,y-4,x+w+4,y+h+4,(75,91,105),GOLD,r=2,edge=3)
    rect(c,x,y,x+w,y+h,(70,93,109) if pose%2 else (93,102,82))
    anchor_bust(c,x+3,y+3,w-6,h-3)
    rect(c,x,y,x+w,y+2,PAPER,.25)


def reception(c,k):
    x0,x1=16,PARTITION_STUDIO
    wallpaper(c,x0,CEILING,x1,470)
    wainscot(c,x0,x1,470)
    rect(c,x0,CEILING,x1,CEILING+14,CREAM_DARK)
    rect(c,x0,CEILING+14,x1,CEILING+17,BRASS)
    for lx in (150,380):
        pendant(c,lx,CEILING+14,60)
    # The runtime supplies the door; the wall art only labels the existing
    # loading zone (40..88, 544..640), so there is no duplicate doorway.
    panel(c,40,521,88,537,TEAL,BRASS,r=2)
    label(c,"EXIT",64,525,8,PAPER,40)
    qed_sign(c,150,170,380,228)
    # Framed awards case with a brass title plate and velvet backing.
    panel(c,162,245,352,320,(73,45,43),BRASS,r=4,edge=4)
    rect(c,168,299,346,305,OAK_LIGHT)
    for ax in (210,256,302): award(c,ax,299)
    label(c,"EMMC2 AWARDS",257,309,6,GOLD,170)
    for i,(px,py) in enumerate(((410,262),(480,300),(430,360))): portrait(c,px,py,pose=i)
    panel(c,185,389,351,447,(218,204,169),OAK_DARK,r=2,edge=4)
    label(c,"GUESTS",268,396,12,BURGUNDY_DARK,145)
    label(c,"PLEASE SIGN IN",268,416,9,WALNUT,145)
    # Desk face and top meet the walkable ledge precisely at y=600.
    d0,d1,dy=DESK
    poly(c,[(d0,dy),(d1,dy),(d1+4,FLOOR),(d0-4,FLOOR)],DARK)
    poly(c,[(d0+2,dy+4),(d1-2,dy+4),(d1+1,FLOOR-2),(d0-1,FLOOR-2)],WALNUT)
    rect(c,d0-4,dy,d1+4,dy+6,INK); rect(c,d0-3,dy+1,d1+3,dy+4,OAK_LIGHT)
    for x in range(d0+8,d1-5,7): rect(c,x,dy+10,x+2,FLOOR-4,(124,86,57))
    panel(c,d0+52,dy+12,d1-52,FLOOR-5,BURGUNDY_DARK,BRASS,r=3)
    magnet(c,(d0+d1)/2,dy+22,7)
    # A Petri dish, sign-in ledger and service bell.
    oval(c,d0+24,dy-3.4,12,3.8,GLASS_DARK); oval(c,d0+24,dy-4,10.8,3,GLASS)
    oval(c,d0+24,dy-4,9,2.1,(171,199,171)); c.put(c.mask(lambda p:[p.ellipse(d0+18+i*4,dy-4+(i%2),1.2) for i in range(4)]),(86,134,65))
    rect(c,d0+52,dy-4,d0+88,dy,INK); rect(c,d0+53,dy-4,d0+87,dy-1,PAPER)
    stroke(c,[(d0+72,dy-5),(d0+83,dy-8)],1.5,INK)
    oval(c,d1-24,dy-5,6,5,BRASS); rect(c,d1-31,dy-1,d1-17,dy,INK); oval(c,d1-24,dy-10,1.4,1.4,CHROME)
    # Upholstery built from separate rounded cushion masses; seat at y=608.
    c0,c1,cy=COUCH
    rounded(c,c0+3,cy-34,c1-3,cy+12,10,DARK)
    rounded(c,c0+5,cy-32,c1-5,cy+10,8,(153,65,35))
    for x in (c0+8,c0+43,c0+78):
        rounded(c,x,cy-29,min(x+34,c1-6),cy-1,6,ORANGE)
        stroke(c,[(x+4,cy-25),(min(x+29,c1-10),cy-25)],1.1,(237,155,91))
    rounded(c,c0+6,cy,c1-6,cy+10,4,(225,121,61))
    for x in (c0+1,c1-11): rounded(c,x,cy-16,x+11,cy+14,5,(181,78,42))
    for x in (c0+10,c1-17): rect(c,x,cy+12,x+6,FLOOR,CHROME_DARK)
    rect(c,x0,FLOOR-2,x1,FLOOR,(57,41,39))


def camera(c,x,facing):
    """Orthographic broadcast camera: pedestal, pan/tilt head, lens barrel,
    deep prompter hood, viewfinder, tally lamp, and a connected rear cable."""
    g=FLOOR
    def rr(a,b,d,e,col): rect(c,x+facing*a,g+b,x+facing*d,g+e,col)
    def pp(pts,col): poly(c,[(x+facing*a,g+b) for a,b in pts],col)
    def ss(pts,w,col): stroke(c,[(x+facing*a,g+b) for a,b in pts],w,col)
    def ee(a,b,r,ry,col): oval(c,x+facing*a,g+b,r,ry,col)
    # Wheel assemblies and sliding pedestal sleeve.
    pp([(-29,-9),(-22,-17),(22,-17),(29,-9),(25,-5),(-25,-5)],DARK)
    for a in (-23,23):
        ee(a,-5,5,5,DARK); ee(a,-5,2.8,2.8,METAL_LT)
    rr(-26,-13,26,-8,METAL)
    rr(-8,-92,8,-13,DARK); rr(-6,-90,6,-16,METAL_LT)
    rr(-3,-91,3,-48,CHROME); rr(-8,-52,8,-17,METAL)
    rr(-10,-31,10,-27,CHROME_DARK)
    rr(-12,-99,12,-89,DARK); rr(-9,-96,9,-90,METAL_LT)
    ee(0,-99,9,7,METAL)
    # Chassis with camera side plates and vents.
    pp([(-30,-147),(11,-147),(19,-141),(19,-108),(10,-101),(-30,-101),(-35,-109),(-35,-139)],DARK)
    pp([(-30,-145),(11,-145),(16,-140),(16,-109),(9,-104),(-29,-104),(-32,-110),(-32,-138)],METAL)
    rr(-29,-142,11,-139,CHROME_DARK); rr(-27,-134,4,-113,(111,125,137))
    for a in range(-25,-4,4): rr(a,-131,a+1.6,-116,DARK)
    rr(7,-136,12,-128,INK); rr(8,-135,11,-130,ON_AIR)
    # Rear viewfinder and pan handle; coax stays attached to chassis.
    rr(-37,-149,-20,-144,DARK); rr(-41,-155,-30,-142,DARK); rr(-39,-153,-32,-146,GLASS)
    ss([(-4,-99),(-25,-84),(-40,-83)],3.8,DARK); ss([(-37,-83),(-45,-83)],5,METAL)
    ss([(-29,-110),(-34,-87),(-29,-65),(-15,-50),(-7,-26)],2.4,DARK)
    # Ribbed lens barrel and the outward-facing teleprompter.
    rr(16,-137,36,-114,DARK); rr(19,-134,33,-117,METAL_LT)
    for a in (20,25,30): rr(a,-135,a+2,-116,INK)
    rr(34,-139,38,-112,INK)
    pp([(35,-140),(60,-151),(60,-100),(35,-111)],DARK)
    pp([(39,-138),(56,-145),(56,-106),(39,-114)],GLASS_DARK)
    pp([(42,-135),(54,-141),(54,-112),(42,-117)],(75,118,147))
    for b in (-134,-128,-122): ss([(43,b),(53,b-4)],1.0,PAPER)
    ss([(57,-148),(57,-103)],1.1,METAL_LT)
    label(c,"QED",x-facing*11,g-110,5.2,PAPER,26)


def fresnel(c,x,y):
    # A hung, focusable lamp, yoke and barn doors. No baked light cones.
    rect(c,x-2,y,x+2,y+9,METAL_LT)
    stroke(c,[(x-10,y+24),(x-10,y+12),(x+10,y+12),(x+10,y+24)],2.4,DARK)
    rounded(c,x-9,y+15,x+9,y+33,4,DARK)
    rect(c,x-6,y+17,x+6,y+19,METAL_LT)
    oval(c,x,y+31,7,3.5,BRASS); oval(c,x,y+32,5,2.6,WARM)
    poly(c,[(x-7,y+31),(x-14,y+39),(x-14,y+30),(x-7,y+27)],DARK)
    poly(c,[(x+7,y+31),(x+14,y+39),(x+14,y+30),(x+7,y+27)],DARK)


def truss(c,left,right,top,depth=17):
    rect(c,left,top,right,top+4,DARK)
    rect(c,left,top+depth-3,right,top+depth,DARK)
    c.put(c.mask(lambda p:[p.line([(x,top+4),(x+12,top+depth-3),(min(x+24,right),top+4)],2) for x in range(int(left),int(right)-12,24)]),METAL_LT)
    rect(c,left,top,right,top+1.6,CHROME)
    rect(c,left,top+depth-2,right,top+depth-0.5,METAL)
    c.put(c.mask(lambda p:[p.ellipse(x,top+2,1) for x in range(int(left)+6,int(right),24)]),DARK)


def skyline(c,x0,y0,x1,y1):
    m=c.mask(box(x0,y0,x1,y1)); c.put(m,(32,47,78))
    c.put(m*np.clip((c.y-y0)/(y1-y0),0,1),(218,119,74),.72)
    # Printed distant ridges and recognizable Eureka domes/tether silhouette.
    poly(c,[(x0,y1-58),(x0+45,y1-100),(x0+100,y1-65),(x0+158,y1-103),(x0+220,y1-69),(x0+290,y1-112),(x1,y1-63),(x1,y1),(x0,y1)],(91,80,103))
    rng=c.rand('qed','skyline')
    for x,w,h in ((x0+8,38,42),(x0+50,40,68),(x0+94,53,47),(x0+157,36,80),(x0+204,55,60),(x0+270,33,55),(x0+320,69,72)):
        rect(c,x,y1-h,x+w,y1,(39,43,62))
        rect(c,x-2,y1-h,x+w+2,y1-h+3,(58,60,78))
        for wx in range(int(x+6),int(x+w-4),10):
            for wy in range(int(y1-h+10),int(y1-5),11):
                if rng.random()>.35: rect(c,wx,wy,wx+3,wy+4,(229,166,92),.85)
    # Observatory dome and radio telescope.
    oval(c,x0+119,y1-47,24,18,(49,54,70)); rect(c,x0+95,y1-47,x0+143,y1,(49,54,70))
    stroke(c,[(x0+119,y1-65),(x0+128,y1-53),(x0+129,y1-47)],1.5,(117,118,135))
    stroke(c,[(x1-47,y0),(x1-47,y1-70)],2.2,(202,210,222))
    stroke(c,[(x1-41,y0),(x1-47,y1-70)],1.2,(109,124,154))
    oval(c,x1-22,y0+93,12,12,(234,220,183))
    c.put(c.mask(lambda p:[p.ellipse(x,y,1) for x,y in ((x0+20,y0+20),(x0+58,y0+53),(x0+335,y0+21),(x1-13,y0+30))]),PAPER)


def generator_arc(pen,t):
    """The arc that leaves the ball of the generator. (0, 0) is where it starts."""
    TL.bolt(pen,t,(0,0),(21,-27),frames=10,jag=4.5,width=1.2,seed=17)


def van_de_graaff(c,x,g):
    panel(c,x-22,g-18,x+22,g,(92,113,121),METAL_LT,r=4,edge=2)
    rect(c,x-17,g-8,x+17,g-3,DARK); oval(c,x+13,g-12,2,2,ON_AIR)
    # Insulated column, two rollers suggested in transparent housing.
    rounded(c,x-9,g-121,x+9,g-17,3,DARK)
    rounded(c,x-7,g-119,x+7,g-19,2,(142,186,191))
    rect(c,x-2,g-116,x+2,g-21,(64,99,107))
    for yy in range(g-110,g-20,12): rect(c,x-6,yy,x+6,yy+2,(195,219,214),.85)
    oval(c,x,g-140,27,27,DARK); oval(c,x,g-140,25.5,25.5,CHROME_DARK)
    oval(c,x-2,g-142,23.5,23.5,CHROME)
    # Reflection bands belong to the metal sphere, not an external glow.
    m=c.mask(lambda p:p.ellipse(x-2,g-142,23.5,23.5))
    c.put(m*np.clip((g-135-c.y)/28,0,1),(245,246,233),.72)
    c.put(m*np.clip((c.y-(g-132))/16,0,1),(105,126,145),.68)
    oval(c,x-10,g-151,8,4,(249,251,242),.7)
    # The arc from the ball moves: `qed_van_de_graaff_arc`.


# The parts of the studio. Each is drawn at the place that it has in the room.

def studio_wall(c,k):
    """The studio's back wall: sound absorbers, conduits and the floor line."""
    x0,x1=PARTITION_STUDIO,PARTITION
    c.paint(c.mask(box(x0,CEILING,x1,FLOOR)),c.ramp([(CEILING,(34,38,49)),(GRID[2],(43,49,60)),(FLOOR,(38,42,53))]))
    rect(c,x0,CEILING,x1,CEILING+12,(67,75,87)); rect(c,x0,CEILING+10,x1,CEILING+12,DARK)
    for x in range(x0+18,x1-40,82):
        panel(c,x,55,x+64,150,(49,55,67),(65,72,83),r=3,edge=3)
        c.put(c.mask(lambda p:[p.rect(x+7+i*6,61,x+9+i*6,144) for i in range(9)]),(38,43,54))
        c.put(c.mask(lambda p:[p.rect(x+9+i*6,61,x+9.8+i*6,144) for i in range(9)]),(61,68,80))
    for x in (620,1000,1380,1580):
        rect(c,x-2,CEILING,x+2,GRID[2],(71,80,93)); rect(c,x-1,CEILING,x,GRID[2],METAL_LT,.36)
        c.put(c.mask(lambda p:[p.rect(x-4,y,x+4,y+4) for y in (166,252,322)]),(88,98,111))
    # Joints of the wall boards under the grid, and the skirting.
    c.put(c.mask(lambda p:[p.rect(x,GRID[2]+20,x+1.4,FLOOR-14) for x in range(x0+100,x1,125)]),(30,34,44))
    rect(c,x0,FLOOR-14,x1,FLOOR-2,(31,35,45)); rect(c,x0,FLOOR-14,x1,FLOOR-12.6,(67,75,87))
    rect(c,x0,FLOOR-2,x1,FLOOR,(30,33,40))


def booth_screens(c,k,t):
    """The traces that run over the screens in the control booth."""
    shows=((71,117,122),(96,104,140),(71,117,122),(136,110,78))
    for n,x in enumerate((1048,1162,1276,1390)):
        for i,dx in enumerate((16,49,81)):
            rect(c,x+dx+2,224,x+dx+18,239,shows[(n+i)%4])
            pts=[(x+dx+3+u,231.5+3.6*math.sin(math.tau*(u/14*(1+(n+i)%2)-t)+n*2+i)) for u in np.linspace(0,14,18)]
            c.put(c.mask(lambda p:p.line(pts,1)),PAPER,.75)


def control_booth(c,k):
    """The booth's window. The pictures on its screens move:
    `qed_booth_screens`."""
    panel(c,1036,177,1512,287,(24,47,64),METAL,r=3,edge=5)
    for n,x in enumerate((1048,1162,1276,1390)):
        rect(c,x,189,x+108,275,(49,78,95)); rect(c,x,189,x+108,203,(38,62,79))
        rect(c,x+5,248,x+102,272,DARK)
        c.put(c.mask(lambda p:[p.rect(x+12+i*9,254,x+16+i*9,256) for i in range(9)]),(118,150,150))
        c.put(c.mask(lambda p:[p.rect(x+12+i*9,260,x+14+i*9,266) for i in range(9)]),METAL)
        for i,dx in enumerate((16,49,81)):
            rect(c,x+dx,222,x+dx+20,246,METAL); rect(c,x+dx+2,224,x+dx+18,239,DARK)
        poly(c,[(x+3,191),(x+14,191),(x+54,272),(x+43,272)],(125,158,174),.13)
    panel(c,1207,158,1341,175,DARK,METAL,r=2)
    label(c,"CONTROL BOOTH",1274,162,8,PAPER,120)


def studio_sign(c,k):
    panel(c,669,186,976,280,(52,61,73),METAL,r=5,edge=3)
    magnet(c,713,223,19)
    label(c,"QED",837,201,38,PAPER,162,width=1.2)
    label(c,"STUDIO A",837,250,12,GOLD,162)
    screws(c,[(679,196),(966,196),(679,270),(966,270)])


def lighting_grid(c,k):
    """The walkable truss, on its hangers."""
    g0,g1,gy=GRID
    for x in (g0+36,g0+418,g1-20):
        stroke(c,[(x,CEILING),(x,gy)],2.4,DARK)
        stroke(c,[(x,CEILING),(x,gy)],.9,METAL_LT)
        rect(c,x-6,gy-7,x+6,gy,METAL); rect(c,x-6,CEILING,x+6,CEILING+5,METAL)
    truss(c,g0,g1,gy)


def on_air_sign(c,k):
    for x in (856,904): stroke(c,[(x,CEILING),(x,92)],1.4,METAL_LT)
    on_air(c,880,104,w=70,h=24)


def news_backdrop(c,k):
    s0,s1,sy0,sy1=680,1080,372,584
    panel(c,s0-5,sy0-5,s1+5,sy1+3,DARK,BRASS,r=4,edge=3)
    skyline(c,s0,sy0,s1,sy1)
    qed_sign(c,760,sy0+15,1000,sy0+67)
    rect(c,s0+7,sy0+78,s1-40,sy0+98,(34,45,72),.86)
    label(c,"THE EVENING NEWS",880,sy0+81,12,PAPER,340,width=1)
    # Its two feet: the flat stands on the floor behind the desk.
    for x in (s0+18,s1-26):
        rect(c,x,sy1+3,x+8,FLOOR,DARK); rect(c,x+1,sy1+3,x+3,FLOOR,METAL)
        poly(c,[(x-10,FLOOR),(x-6,FLOOR-5),(x+14,FLOOR-5),(x+18,FLOOR)],DARK)


def anchor_desk(c,k):
    a0,a1,ay=ANCHOR_DESK
    rect(c,a0-60,FLOOR-10,a1+60,FLOOR,BURGUNDY_DARK)
    rect(c,a0-60,FLOOR-10,a1+60,FLOOR-8,BRASS)
    poly(c,[(a0,ay),(a1,ay),(a1-10,FLOOR-10),(a0+10,FLOOR-10)],DARK)
    poly(c,[(a0+3,ay+5),(a1-3,ay+5),(a1-12,FLOOR-12),(a0+12,FLOOR-12)],WALNUT)
    c.put(c.mask(lambda p:[p.line([(x,ay+8),(x+(a0+90-x)*.09,FLOOR-13)],.8) for x in (a0+9,a0+15,a1-15,a1-9)]),(70,44,30))
    rect(c,a0-6,ay,a1+6,ay+7,DARK); rect(c,a0-5,ay+1,a1+5,ay+5,CHROME); rect(c,a0-5,ay+1,a1+5,ay+2.2,(232,238,242))
    panel(c,a0+23,ay+12,a1-23,FLOOR-15,BURGUNDY_DARK,BRASS,r=4,edge=2)
    magnet(c,840,ay+25,10); label(c,"QED-TV",900,ay+22,9,PAPER,76)
    # The script, a pencil on it, a mug and the microphone.
    rect(c,a0+34,ay-3,a0+67,ay,PAPER); stroke(c,[(a0+42,ay-5),(a0+59,ay-7)],1.3,INK)
    rect(c,a0+76,ay-11,a0+84,ay,DARK); rect(c,a0+77,ay-10,a0+83,ay-1,RED); stroke(c,[(a0+84,ay-9),(a0+88,ay-6),(a0+84,ay-3)],1.4,DARK)
    rect(c,a1-55,ay-2,a1-37,ay,DARK); stroke(c,[(a1-46,ay-2),(a1-46,ay-15),(a1-39,ay-21)],2.4,METAL_LT); oval(c,a1-38,ay-22,3.5,5,INK)


def floor_tape(c,k):
    """Hazard tape: keep this far from the generator."""
    c.put(c.mask(box(0,0,60,4)),DARK)
    c.put(c.mask(lambda p:[p.poly([(x,4),(x+6,4),(x+10,0),(x+4,0)]) for x in range(-5,60,10)]),MUSTARD)


def formula_board(c,k):
    panel(c,1478,372,1590,440,(42,65,58),OAK_LIGHT,r=2,edge=4)
    label(c,"1 HP = 746 W",1534,384,11,PAPER,96)
    label(c,"F = MA",1534,408,10,PAPER,90)
    stroke(c,[(1512,424),(1534,426),(1556,423)],1.1,GOLD)
    rect(c,1486,433,1582,436,OAK_DARK); rect(c,1500,431.6,1508,433,PAPER)


def quine_board(c,k):
    """The house band's board: a program that prints itself."""
    bx0,by0,bx1,by1=QUINE_BOARD
    panel(c,bx0,by0,bx1,by1,(42,65,58),OAK_LIGHT,r=2,edge=4)
    smears=c.rand("chalk dust")
    c.put(c.mask(lambda p:[p.ellipse(smears.uniform(bx0+30,bx1-30),smears.uniform(by0+20,by1-20),26,5) for _ in range(9)],blur=5),PAPER,.05)
    label(c,"QUINE",(bx0+bx1)/2,by0+14,38,PAPER,220,width=1.0)
    for i,line in enumerate(SELF_PRINTING):
        chalk_code(c,line,bx0+13,by0+72+20*i,9.6,GOLD if i else PAPER)
    rect(c,bx0+10,by1-7,bx1-10,by1-4,OAK_DARK)
    for x,colour in ((bx0+40,PAPER),(bx0+54,GOLD)): rect(c,x,by1-9,x+9,by1-7,colour)
    rect(c,bx1-60,by1-12,bx1-38,by1-7,WALNUT); rect(c,bx1-60,by1-8.6,bx1-38,by1-7,METAL_LT)


def band_rug(c,k):
    r0,r1=BAND_RUG
    rect(c,r0,FLOOR-5,r1,FLOOR,BURGUNDY_DARK); rect(c,r0,FLOOR-5,r1,FLOOR-3.5,BRASS)
    c.put(c.mask(lambda p:[p.poly([(x,FLOOR-1.8),(x+4,FLOOR-3.3),(x+8,FLOOR-1.8),(x+4,FLOOR-.4)]) for x in range(r0+8,r1-8,16)]),GOLD,.7)


#: What each screen of the rack in the production room shows.
FEEDS=(("anchor","logo","bars","station"),("weather","anchor","station","bars"),("logo","bars","anchor","weather"))


def monitor_rack(c,k,t):
    """The twelve screens of the rack, on the air."""
    for r,row in enumerate(FEEDS):
        for i,show in enumerate(row): monitor(c,1660+i*74,220+r*58,64,43,show,(t+r*.31+i*.17)%1)


def monitor(c,x,y,w,h,show,t=0.0):
    # Rounded CRT face, casing with speaker and tally strip below. The screen
    # artwork is bounded to its active rectangle, not the equipment casing.
    panel(c,x-4,y-4,x+w+4,y+h+5,(58,67,74),METAL_LT,r=4,edge=2)
    rounded(c,x,y,x+w,y+h-7,3,SCREEN)
    sx,sy,sw,sh=x+2,y+2,w-4,h-11
    rect(c,sx,sy,sx+sw,sy+sh,SCREEN)
    if show=='bars':
        for i,col in enumerate(((229,226,207),(225,206,70),(75,188,201),(79,177,98),(189,79,169),(196,58,65),(72,92,182))):
            rect(c,sx+i*sw/7,sy,sx+(i+1)*sw/7,sy+sh*.73,col)
        for i,col in enumerate((GLASS_DARK,PAPER,DARK,TEAL,INK)):
            rect(c,sx+i*sw/5,sy+sh*.73,sx+(i+1)*sw/5,sy+sh,col)
    elif show=='anchor':
        rect(c,sx,sy,sx+sw,sy+sh,NAVY)
        anchor_bust(c,sx+sw*.14,sy+1+.5*(1+math.sin(math.tau*2*t)),sw*.72,sh-7)
        rect(c,sx,sy+sh-7,sx+sw,sy+sh,BURGUNDY)
        for n in range(5):
            u=(n/5-t)%1; rect(c,max(sx,sx-9+u*(sw+9)),sy+sh-4.4,min(sx+sw,sx+u*(sw+9)),sy+sh-2.6,PAPER)
    elif show=='logo':
        rect(c,sx,sy,sx+sw,sy+sh,BURGUNDY_DARK)
        magnet(c,sx+sw/2,sy+sh*.31,sh*.18)
        label(c,"QED-TV",sx+sw/2,sy+sh*.72,sh*.19,PAPER,sw-4)
    elif show=='weather':
        rect(c,sx,sy,sx+sw,sy+sh,(44,86,115))
        poly(c,[(sx+1,sy+sh*.45),(sx+sw*.22,sy+sh*.13),(sx+sw*.44,sy+sh*.28),(sx+sw*.51,sy+sh*.64),(sx+sw*.73,sy+sh*.46),(sx+sw-1,sy+sh*.80),(sx+sw-1,sy+sh-1),(sx+1,sy+sh-1)],(94,140,99))
        oval(c,sx+sw*.73,sy+sh*.25,sh*.13,sh*.13,(244,204,90))
        for a,b in ((.18,.4),(.31,.46),(.43,.4)): oval(c,sx+sw*(a+.09*math.sin(math.tau*t)),sy+sh*b,sw*.115,sh*.10,(223,232,223))
        stroke(c,[(sx+sw*.12,sy+sh*.65),(sx+sw*.4,sy+sh*.58),(sx+sw*.59,sy+sh*.82)],1.1,(210,234,241))
    elif show=='station':
        rect(c,sx,sy,sx+sw,sy+sh,(18,44,65))
        cx,cy=sx+sw*.5,sy+sh*.48
        c.put(c.mask(lambda p:(p.ring(cx,cy,sh*.29,1),p.ring(cx,cy,sh*.18,.65),p.line([(cx-sh*.36,cy),(cx+sh*.36,cy)],.65),p.line([(cx,cy-sh*.36),(cx,cy+sh*.36)],.65))),TEAL)
        a=math.tau*(t-.12); stroke(c,[(cx,cy),(cx+sh*.3*math.cos(a),cy+sh*.3*math.sin(a))],1.4,PAPER)
        oval(c,cx+sh*.18,cy-sh*.12,1.5,1.5,GOLD)
    # Fine scanlines stay inside the glass. The casing has its own labels.
    c.put(c.mask(lambda p:[p.rect(sx,yy,sx+sw,yy+.35) for yy in range(int(sy)+2,int(sy+sh),3)]),INK,.16)
    rect(c,x+3,y+h-4,x+15,y+h-2,DARK)
    oval(c,x+w-6,y+h-3,1.5,1.5,ON_AIR if show=='anchor' else KEY_GREEN)


def production(c,k):
    x0,x1=PARTITION,2224
    rect(c,x0,CEILING,x1,FLOOR,(54,62,72))
    rect(c,x0,CEILING,x1,CEILING+14,METAL)
    # Wall seams and cable routing; no new collision geometry.
    for x in range(x0+35,x1-15,112): rect(c,x,CEILING+15,x+1,FLOOR,(44,51,60))
    rect(c,x0,CEILING,x0+18,420,DARK); rect(c,x0+3,CEILING,x0+15,420,CREAM_DARK)
    rect(c,x0,400,x0+60,420,METAL)
    panel(c,x0+2,120,x0+16,380,GLASS_DARK,METAL_LT,r=1.5,edge=1.2)
    panel(c,1650,88,1956,193,(39,49,61),METAL,r=4,edge=3)
    label(c,"MASTER CONTROL",1803,100,16,PAPER,270,width=1)
    # Cue sheets have clips, rules, coloured marks and a distinct clipboard.
    for x in (1680,1720,1760,1800):
        panel(c,x,133,x+28,181,(224,218,193),WALNUT,r=2,edge=2)
        rect(c,x+8,130,x+20,137,METAL_LT)
        c.put(c.mask(lambda p:[p.rect(x+5,y,x+23,y+1) for y in (144,151,158,165,172)]),METAL)
        rect(c,x+4,158,x+9,160,RED)
    on_air(c,1900,150,w=56,h=18)
    # Twelve CRTs mounted in a real rack, with top feed labels.
    panel(c,1648,203,1960,394,DARK,METAL,r=3,edge=4)
    # Their pictures move: `qed_monitor_rack`. Here they are dark.
    for r,row in enumerate(FEEDS):
        for i,show in enumerate(row):
            xx,yy=1660+i*74,220+r*58
            monitor(c,xx,yy,64,43,"off")
            label(c,{"anchor":"CAM 1", "logo":"QED", "bars":"TEST", "station":"FEED", "weather":"WX"}[show],xx+32,yy-11,5,PAPER,62)
    left,right,top=PRODUCTION_WALK
    truss(c,left,right,top,depth=12)
    for x in (left+27,left+165,1988):
        stroke(c,[(x-14,top+12),(x+6,top+43),(x+6,top+12)],3.2,METAL)
    rect(c,1944,top+1,1992,top+5,MUSTARD)
    # Ventilation/control racks beneath the catwalk, cable conduit above.
    stroke(c,[(1640,top+19),(1640,472),(1973,472),(1973,511)],3,METAL_LT)
    for x in (1740,1840,1940):
        rect(c,x,top+17,x+3,472,DARK)
    for x in (1700,1782,1864):
        panel(c,x,481,x+68,550,(47,57,65),METAL,r=3)
        for yy in (489,506,523):
            rect(c,x+4,yy,x+64,yy+13,(71,84,94)); rect(c,x+7,yy+3,x+37,yy+10,DARK)
            for dx in (45,52,59): oval(c,x+dx,yy+6,1.6,1.6,KEY_GREEN if dx!=59 else MUSTARD)
    # Vision mixer: discrete switch bank, VU meters, fader slots and cabinet.
    m0,m1,my=CONSOLE
    rect(c,m0,my,m1,FLOOR,DARK); rect(c,m0+3,my+4,m1-3,FLOOR-2,METAL)
    rect(c,m0-4,my-10,m1+4,my+2,DARK)
    for x in range(m0+6,m1-5,10):
        rect(c,x,my-7,x+7,my-2,(154,168,166) if (x//10)%4 else ON_AIR)
        rect(c,x+2,my+5,x+4,my+24,DARK)
        yy=my+8+((x//10)*7)%12
        rect(c,x,yy,x+6,yy+3,CHROME)
    for x in (m0+12,m0+85,m0+158):
        panel(c,x,my+28,x+58,FLOOR-3,(49,60,70),METAL_LT,r=2,edge=1)
    # The chairs are real profiles with cushions, gas lift and casters.
    for cx in (1760,1880):
        rounded(c,cx-13,FLOOR-42,cx+13,FLOOR-29,4,DARK)
        rounded(c,cx-11,FLOOR-40,cx+11,FLOOR-33,3,(116,65,50))
        rect(c,cx-2,FLOOR-29,cx+2,FLOOR-7,CHROME_DARK)
        stroke(c,[(cx-14,FLOOR-5),(cx+14,FLOOR-5)],3,DARK)
        for dx in (-12,12): oval(c,cx+dx,FLOOR-2.5,2.4,2.4,INK)
    # Chroma-key wall: tensioned fabric in a framed, flat elevation.
    panel(c,1996,276,2214,FLOOR,(46,143,68),METAL,r=3,edge=4)
    rect(c,2003,282,2207,634,(58,169,78))
    rect(c,2003,282,2207,287,(79,187,98))
    rect(c,2003,630,2207,634,(35,120,61))
    panel(c,2032,242,2178,265,DARK,METAL,r=3)
    label(c,"WEATHER CENTRE",2105,248,10,PAPER,130)
    # A test card is a still picture.
    monitor(c,2150,205,52,34,"bars")
    # A studio key light on a stand, with barn-door silhouette.
    rect(c,2010,FLOOR-151,2014,FLOOR-6,METAL_LT)
    stroke(c,[(1999,FLOOR-2),(2012,FLOOR-12),(2025,FLOOR-2)],3,DARK)
    rounded(c,2002,FLOOR-166,2022,FLOOR-149,3,DARK)
    rect(c,2018,FLOOR-163,2023,FLOOR-152,WARM)
    poly(c,[(2022,FLOOR-166),(2030,FLOOR-171),(2030,FLOOR-148),(2022,FLOOR-150)],DARK)
    # Coffee maker for the production crew.
    panel(c,1640,FLOOR-50,1690,FLOOR,WALNUT,OAK_LIGHT,r=2)
    rect(c,1645,FLOOR-29,1685,FLOOR-26,OAK_LIGHT)
    panel(c,1648,FLOOR-84,1682,FLOOR-50,(57,63,67),METAL_LT,r=3)
    rect(c,1653,FLOOR-72,1677,FLOOR-54,DARK)
    oval(c,1664,FLOOR-58,8,5,GLASS); rect(c,1657,FLOOR-62,1671,FLOOR-58,(109,63,41)); stroke(c,[(1671,FLOOR-62),(1676,FLOOR-61),(1674,FLOOR-56),(1671,FLOOR-55)],1.5,METAL_LT)
    oval(c,1676,FLOOR-77,1.7,1.7,ON_AIR)
    rect(c,x0,FLOOR-2,x1,FLOOR,(28,32,40))


PARTITION_STUDIO = 600

PIECES: Dict[str, Piece] = {
    "quad_qed_front": Piece((1600, 10, 2040, TERRACE), front),
    "qed_reception": Piece((16, CEILING, PARTITION_STUDIO, FLOOR), reception),
    "qed_studio_wall": Piece((PARTITION_STUDIO, CEILING, PARTITION, FLOOR), studio_wall),
    "qed_control_booth": Piece((1032, 154, 1516, 292), control_booth),
    "qed_booth_screens": Piece((1060, 220, 1496, 244), booth_screens, frames=12, frame_ms=110, body=(1060, 220, 1496, 244)),
    "qed_studio_sign": Piece((664, 182, 980, 284), studio_sign),
    "qed_lighting_grid": Piece((600, CEILING, 1600, 364), lighting_grid),
    "qed_on_air_sign": Piece((824, CEILING, 936, 140), on_air_sign),
    "qed_news_backdrop": Piece((672, 364, 1088, FLOOR), news_backdrop),
    "qed_anchor_desk": Piece((716, 552, 1024, FLOOR), anchor_desk),
    "qed_studio_light": Piece((-24, GRID[2] + 8, 24, GRID[2] + 64), lambda c, k: fresnel(c, 0, GRID[2] + 17)),
    # Two drawings, not one turned round: the station's name is on the side.
    "qed_studio_camera_east": Piece((624, 480, 736, FLOOR), lambda c, k: camera(c, 670, 1)),
    "qed_studio_camera_west": Piece((1114, 480, 1226, FLOOR), lambda c, k: camera(c, 1180, -1)),
    "qed_van_de_graaff": Piece((1512, 444, 1600, FLOOR), lambda c, k: van_de_graaff(c, GENERATOR, FLOOR), body=(1525, 452.25, 1600, FLOOR)),
    "qed_van_de_graaff_arc": TL.body((-5, -36, 32, 5), TL.loop(generator_arc), px=4, frames=10, frame_ms=70),
    "qed_floor_tape": Piece((0, 0, 60, 4), floor_tape, px=2.0),
    "qed_formula_board": Piece((1474, 368, 1594, 444), formula_board),
    "qed_quine_board": Piece((QUINE_BOARD[0] - 4, QUINE_BOARD[1] - 4, QUINE_BOARD[2] + 4, QUINE_BOARD[3] + 4), quine_board),
    "qed_band_rug": Piece((BAND_RUG[0], FLOOR - 6, BAND_RUG[1], FLOOR), band_rug),
    "qed_production": Piece((PARTITION, CEILING, 2224, FLOOR), production),
    "qed_monitor_rack": Piece((1652, 212, 1954, 390), monitor_rack, px=2.0, frames=16, frame_ms=130, body=(1652, 212, 1954, 390)),
}

split_door(PIECES, "quad_qed_front", "quad_qed_glass_doors", (DoorLeaf((QED_DOOR[0] - 10, TERRACE - 104, QED_DOOR[0] + 24, TERRACE)), DoorLeaf((QED_DOOR[1] - 24, TERRACE - 104, QED_DOOR[1] + 10, TERRACE), hinge="right")))

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
