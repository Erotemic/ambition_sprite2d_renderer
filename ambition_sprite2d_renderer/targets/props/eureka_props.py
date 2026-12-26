"""Scenery of Eureka (gate address SCIENCE): the buildings of the Patent Clerk
and of Carl Stargan, outside on the quad and inside.

The rooms are `eureka_quad`, `eureka_patent_office` and `eureka_observatory`
(`tools/ambition_ldtk_tools/specs/eureka/make_specs.py`). Each piece is drawn
in its room's coordinates (`_district_props`): where the room places a walk
line (a counter, the cabinets, the archive gallery, a stair, the telescope's
platform), the piece draws the light top edge of the thing walked on there.

- The quad: the Patent Office (Third Class), an old federal office of
  sandstone with an arcade on the street, shuttered windows with geraniums,
  a copper mansard and a clock gable; over its door, the office's seal with
  a light bulb. Up on the lecture hall's terrace (y 576), the observatory: a
  white drum with a band of gold constellations, a copper dome with its slit
  open and the refractor looking out of it.
- The patent office inside: panelling under sage plaster, a wall of
  pigeonholes stuffed with applications over the counter (y 536), a card
  cabinet (y 480), the archive gallery (y 400) with its shelf of patent
  models (a wheel that would turn for ever, a flying machine, a bulb), and
  the clerk's chalkboard of trains, lightning and light cones.
- The observatory inside: the dome's vault at night, ribbed and painted with
  a star map, the slit open on the stars and on the station's pale dot. The
  stair of treads up the wall (y 880..400, red observing lamps), the
  platform (y 320) and the great refractor on its mount, a golden record and
  a pale blue dot framed on the wall, an orrery, a bookcase.

Animations: ``idle``, 1 frame each. No drop shadows: form shade on a thing's
own faces only.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (196, 178, 140), "stone_light": (240, 228, 200), "trim": (238, 230, 210), "dark": (40, 44, 52),
    "glass_top": (150, 200, 226), "glass_low": (60, 92, 118), "lamp": (255, 222, 150), "wood": (110, 74, 48),
    "leaf": (70, 122, 64), "iron": (44, 46, 52), "brass": (206, 160, 76), "glaze": (210, 170, 80),
}
SANDSTONE = (226, 204, 160)
SANDSTONE_DARK = (184, 158, 118)
SHUTTER = (92, 126, 104)
GERANIUM = (214, 58, 52)
COPPER = (112, 168, 146)
COPPER_DARK = (70, 118, 104)
OAK = (132, 90, 56)
OAK_DARK = (86, 58, 38)
OAK_LIGHT = (184, 138, 92)
SAGE = (186, 196, 168)
PAPER = (236, 228, 204)
PAPER_OLD = (214, 198, 160)
RIBBON = (168, 52, 48)
CHALK = (232, 236, 228)
BOARD = (44, 62, 54)
DOME_WHITE = (236, 236, 228)
NAVY = (26, 36, 70)
NIGHT = (14, 20, 44)
NIGHT_RIB = (34, 46, 86)
GOLD = (232, 192, 96)
RED_LAMP = (230, 60, 48)
BRASS = PAL["brass"]


class Batch:
    """Shapes gathered by colour and drawn with one mask each: a canvas mask
    is the size of the whole frame, so many small things are drawn at once."""

    def __init__(self, c):
        self.c, self.by = c, {}

    def add(self, colour, a, f):
        self.by.setdefault((tuple(int(v) for v in colour), a), []).append(f)

    def draw(self):
        for (colour, a), fs in self.by.items():
            self.c.put(self.c.mask(lambda p: [f(p) for f in fs]), colour, a)
        self.by = {}


def ashlar(c, x0, y0, x1, y1, colour, course=12.0, block=24.0, tag="ashlar", vary=0.08):
    """A wall of dressed stone blocks in courses, each block its own tone,
    the joints darker and each block's top edge lit."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    row = np.floor((c.y - y0) / course)
    u = (c.x - x0) / block + (row % 2) * 0.5
    col = np.floor(u)
    h = (np.sin(row * 12.9898 + col * 78.233) * 43758.5453) % 1.0
    c.tone(m * (h - 0.5) * 2, vary)
    fy = (c.y - y0) / course - row
    fx = u - col
    joint = ((fy < 0.07) | (fx < 0.03)).astype(np.float32)
    c.put(m * joint, scale(colour, 0.72), 0.55)
    lit = ((fy >= 0.07) & (fy < 0.15)).astype(np.float32)
    c.put(m * lit * (1 - joint), PAL["stone_light"], 0.22)
    c.tone(m * (c.noise((tag, "stone"), 16, 10, 3) - 0.5), 0.10)
    c.tone(m * np.clip((c.y - y0) / max(1.0, y1 - y0), 0, 1), -0.10)
    return m


def edge_line(c, x0, x1, y, colour, h=5.0):
    """The walked edge at `y`: a board whose top is the one light line."""
    c.put(c.mask(box(x0, y, x1, y + h)), colour)
    c.put(c.mask(box(x0, y, x1, y + 1.2)), mix(colour, (255, 240, 210), 0.5))
    c.put(c.mask(box(x0, y + h - 1, x1, y + h)), scale(colour, 0.55))


def panels(c, x0, y0, x1, y1, colour, n, tag):
    """A face of raised wooden panels."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    c.tone(m * (c.noise((tag, "grain"), 6, 30, 2) - 0.5), 0.22)
    w = (x1 - x0) / n
    xs = [(x0 + i * w + 4, x0 + (i + 1) * w - 4) for i in range(n)]
    py0, py1 = y0 + 5, y1 - 5
    c.put(c.mask(lambda p: [p.rect(a, py0, b, py1) for a, b in xs]), mix(colour, (255, 236, 200), 0.10))
    c.put(c.mask(lambda p: [p.rect(a, py0, b, py0 + 1.2) for a, b in xs]), scale(colour, 0.62))
    c.put(c.mask(lambda p: [p.rect(a, py0, a + 1.2, py1) for a, b in xs]), scale(colour, 0.7))
    c.put(c.mask(lambda p: [p.rect(a, py1 - 1.0, b, py1) for a, b in xs]), mix(colour, (255, 236, 200), 0.35))
    return m


BINDINGS = ((116, 44, 40), (52, 72, 110), (60, 96, 70), (150, 120, 70), (90, 60, 110), PAPER_OLD)


def books(b, rng, x0, x1, shelf, h0, h1, w0, w1):
    """A shelf's row of books, into batch `b`: spines with gilt bands."""
    x = x0
    while x < x1:
        w, h = rng.uniform(w0, w1), rng.uniform(h0, h1)
        b.add(rng.choice(BINDINGS), 1.0, box(x, shelf - h, x + w - 0.8, shelf))
        b.add(GOLD, 0.7, lambda p, x=x, w=w, h=h: (p.rect(x + 1, shelf - h + 4, x + w - 2, shelf - h + 5.2), p.rect(x + 1, shelf - 7, x + w - 2, shelf - 5.8)))
        x += w + (rng.uniform(4, 10) if rng.random() < 0.12 else 0)


def bulb(c, cx, cy, r, colour=BRASS, w=1.2):
    """A light bulb in outline: the emblem of an invention."""
    c.put(c.mask(lambda p: (p.ring(cx, cy, r, w), p.rect(cx - r * 0.42, cy + r * 0.8, cx + r * 0.42, cy + r * 1.5))), colour)
    c.put(c.mask(lambda p: [p.rect(cx - r * 0.42, y, cx + r * 0.42, y + w * 0.6) for y in (cy + r * 1.05, cy + r * 1.3)]), scale(colour, 0.6))
    c.put(c.mask(lambda p: p.line([(cx - r * 0.3, cy + r * 0.5), (cx - r * 0.15, cy - r * 0.2), (cx, cy + r * 0.2), (cx + r * 0.15, cy - r * 0.2), (cx + r * 0.3, cy + r * 0.5)], w * 0.7)), colour)


def pendant(c, x, y_ceiling, drop, lit=0.8, glass=(255, 236, 190)):
    """A lamp on a rod from the ceiling: a glass globe."""
    y = y_ceiling + drop
    c.put(c.mask(box(x - 0.6, y_ceiling, x + 0.6, y - 6)), PAL["iron"])
    c.put(c.mask(lambda p: p.poly([(x - 4, y - 6), (x + 4, y - 6), (x + 2.6, y - 3), (x - 2.6, y - 3)])), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x, y + 4, 7.5)), mix(glass, (255, 255, 255), 0.4))
    c.light(c.mask(lambda p: p.ellipse(x, y + 4, 10), blur=6), PAL["lamp"], lit)
    c.light(c.mask(lambda p: p.ellipse(x, y + 20, 70, 50), blur=30), PAL["lamp"], lit * 0.18)


def stars(c, x0, y0, x1, y1, n, tag, colour=(255, 255, 240), clip=None):
    rng = c.rand(tag, "stars")
    pts = [(rng.uniform(x0, x1), rng.uniform(y0, y1), rng.random()) for _ in range(n)]
    m = c.mask(lambda p: [p.ellipse(x, y, 0.5 + b * 0.9) for x, y, b in pts])
    glow = c.mask(lambda p: [p.ellipse(x, y, 2.5) for x, y, b in pts if b > 0.85], blur=1.2)
    if clip is not None:
        m, glow = m * clip, glow * clip
    c.put(m, colour)
    c.light(glow, colour, 0.5)


#: Constellation figures as points in a unit box (drawn as gold lines and dots).
FIGURES = (
    ((0.0, 0.6), (0.2, 0.2), (0.45, 0.35), (0.6, 0.1), (0.85, 0.3), (1.0, 0.0)),  # the dipper's sweep
    ((0.1, 0.0), (0.0, 1.0), (0.5, 0.5), (1.0, 1.0), (0.9, 0.0)),  # a W
    ((0.5, 0.0), (0.3, 0.45), (0.5, 0.5), (0.7, 0.45), (0.5, 0.0), (0.5, 1.0), (0.2, 0.8), (0.8, 0.8)),  # a hunter
    ((0.0, 0.5), (0.3, 0.3), (0.6, 0.4), (1.0, 0.1)),
)


def constellation(c, fig, x, y, w, h, colour=GOLD, width=0.6, dot=1.2):
    pts = [(x + px * w, y + py * h) for px, py in FIGURES[fig % len(FIGURES)]]
    c.put(c.mask(lambda p: p.line(pts, width)), colour, 0.7)
    c.put(c.mask(lambda p: [p.ellipse(px, py, dot) for px, py in pts]), mix(colour, (255, 255, 240), 0.5))


# ---------------------------------------------------------------------------
# The quad: the Patent Office (Third Class)
# ---------------------------------------------------------------------------

STREET, TERRACE = 768, 576
#: The patent office's door zone (x 760..808) and the house's sides.
PATENT_DOOR = 784
PO_X0, PO_X1 = 676, 984
PO_ARCADE = 618
PO_FIRST, PO_SECOND, PO_CORNICE = 498, 378, 372


def patent_front(c, k):
    """The Patent Office (Third Class) on the quad: three storeys of
    sandstone over an arcade of four arches (the door's is the second), a
    copper mansard with dormers, and a clock gable over the door."""
    k.ground = STREET
    x0, x1 = PO_X0, PO_X1
    arches = (712, PATENT_DOOR, 856, 928)
    # The mansard and its dormers, behind the gable.
    roof = c.mask(lambda p: p.poly([(x0 - 6, PO_CORNICE), (x1 + 6, PO_CORNICE), (x1 - 14, PO_CORNICE - 52), (x0 + 14, PO_CORNICE - 52)]))
    c.put(roof, COPPER)
    # Standing-seam copper panels follow the roof's original outline.
    seam = (c.x - x0 + 4) % 12.0
    c.tone(roof * np.clip((seam - 6) / 6, -1, 1), -.09)
    c.put(roof * (seam < .9), COPPER_DARK, .85)
    c.put(roof * ((seam >= .9) & (seam < 1.7)), (166, 196, 160), .85)
    c.tone(roof * np.clip((PO_CORNICE - c.y) / 52, 0, 1), 0.12)
    c.put(c.mask(box(x0 + 14, PO_CORNICE - 55, x1 - 14, PO_CORNICE - 51)), COPPER_DARK)
    for dx in (712, 856, 928):
        c.put(c.mask(lambda p: p.poly([(dx - 15, PO_CORNICE - 6), (dx + 15, PO_CORNICE - 6), (dx + 15, PO_CORNICE - 34), (dx, PO_CORNICE - 46), (dx - 15, PO_CORNICE - 34)])), SANDSTONE)
        k.window(dx, PO_CORNICE - 34, 16, 24, "arch", lit=0.0, frame=PAL["trim"], sill=False, tag=("po_dormer", dx))
    # The walls: rusticated base, smooth ashlar over it.
    ashlar(c, x0, PO_CORNICE, x1, PO_ARCADE, SANDSTONE, 12, 26, "po_upper")
    ashlar(c, x0, PO_ARCADE, x1, STREET, SANDSTONE_DARK, 15, 34, "po_base", 0.12)
    c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 0.9) for y in np.arange(PO_ARCADE + 15, STREET, 15)]), scale(SANDSTONE_DARK, 0.7), 0.7)
    # Pilasters at the corners and between the bays.
    for px in (x0, x1 - 10):
        c.put(c.mask(box(px, PO_CORNICE, px + 10, PO_ARCADE)), mix(SANDSTONE, (255, 255, 255), 0.18))
        c.put(c.mask(box(px + 8.5, PO_CORNICE, px + 10, PO_ARCADE)), scale(SANDSTONE, 0.8))
    # String courses and the cornice.
    for y, h in ((PO_ARCADE - 6, 6), (PO_FIRST - 4, 4)):
        c.put(c.mask(box(x0 - 3, y, x1 + 3, y + h)), PAL["trim"])
        c.put(c.mask(box(x0 - 3, y + h - 1.2, x1 + 3, y + h)), scale(PAL["trim"], 0.7))
    c.put(c.mask(box(x0 - 8, PO_CORNICE - 2, x1 + 8, PO_CORNICE + 8)), PAL["trim"])
    c.put(c.mask(lambda p: [p.rect(x, PO_CORNICE + 8, x + 3, PO_CORNICE + 12) for x in np.arange(x0 - 4, x1 + 4, 7)]), scale(PAL["trim"], 0.82))
    c.put(c.mask(box(x0 - 8, PO_CORNICE - 2, x1 + 8, PO_CORNICE - 0.8)), (255, 255, 250), 0.6)
    k.eave_shade(x0, x1, PO_CORNICE + 12, 8, 0.25)
    # The windows: shuttered, with geraniums on the first floor.
    for cx in arches:
        k.window(cx, PO_FIRST + 22, 26, 58, "rect", shutters=SHUTTER, flowers=GERANIUM, tag=("po_w1", cx))
        k.window(cx, PO_SECOND + 26, 26, 54, "rect", shutters=SHUTTER, tag=("po_w2", cx))
    # The arcade: four round arches on piers; the door's is open, the others glazed.
    for cx in arches:
        ax0, ax1 = cx - 26, cx + 26
        c.put(c.mask(lambda p: p.arch(ax0 - 4, PO_ARCADE + 10, ax1 + 4, STREET)), PAL["trim"])
        inner = c.mask(lambda p: p.arch(ax0, PO_ARCADE + 14, ax1, STREET))
        c.put(inner, scale(SANDSTONE_DARK, 0.42))
        c.tone(inner * np.clip(1 - (c.y - PO_ARCADE - 14) / 60, 0, 1), -0.25)
        c.put(c.mask(lambda p: p.poly([(cx - 4, PO_ARCADE + 8), (cx + 4, PO_ARCADE + 8), (cx + 3, PO_ARCADE + 20), (cx - 3, PO_ARCADE + 20)])), PAL["stone_light"])
        if cx != PATENT_DOOR:
            k.window(cx, PO_ARCADE + 46, 34, 72, "arch", lit=0.35, tag=("po_arcade", cx))
            c.put(c.mask(box(cx - 22, STREET - 30, cx + 22, STREET - 27)), PAL["trim"])
    # A lantern under the door's arch, and the seal over it.
    c.put(c.mask(box(PATENT_DOOR - 0.5, PO_ARCADE + 14, PATENT_DOOR + 0.5, PO_ARCADE + 22)), PAL["iron"])
    c.put(c.mask(lambda p: p.poly([(PATENT_DOOR - 3, PO_ARCADE + 22), (PATENT_DOOR + 3, PO_ARCADE + 22), (PATENT_DOOR + 2, PO_ARCADE + 30), (PATENT_DOOR - 2, PO_ARCADE + 30)])), mix(PAL["lamp"], (255, 255, 230), 0.4))
    c.light(c.mask(lambda p: p.ellipse(PATENT_DOOR, PO_ARCADE + 27, 10), blur=5), PAL["lamp"], 0.5)
    sx, sy = PATENT_DOOR, PO_FIRST - 14
    # The gable over the door bay, with the clock in it.
    gx0, gx1 = PATENT_DOOR - 34, PATENT_DOOR + 34
    c.put(c.mask(lambda p: p.poly([(gx0, PO_CORNICE - 2), (gx1, PO_CORNICE - 2), (gx1, PO_CORNICE - 44), (PATENT_DOOR, PO_CORNICE - 76), (gx0, PO_CORNICE - 44)])), SANDSTONE)
    c.put(c.mask(lambda p: p.line([(gx0 - 3, PO_CORNICE - 43), (PATENT_DOOR, PO_CORNICE - 79), (gx1 + 3, PO_CORNICE - 43)], 3.2)), PAL["trim"])
    c.put(c.mask(lambda p: p.line([(PATENT_DOOR, PO_CORNICE - 79), (PATENT_DOOR, PO_CORNICE - 92)], 1.0)), PAL["iron"])
    c.put(c.mask(lambda p: p.ellipse(PATENT_DOOR, PO_CORNICE - 93, 2.2)), BRASS)
    clock_y = PO_CORNICE - 36
    c.put(c.mask(lambda p: p.ellipse(PATENT_DOOR, clock_y, 20)), PAL["trim"])
    c.put(c.mask(lambda p: p.ellipse(PATENT_DOOR, clock_y, 17)), (246, 242, 230))
    c.put(c.mask(lambda p: [p.rect(PATENT_DOOR + 14 * math.cos(a) - 0.8, clock_y + 14 * math.sin(a) - 0.8, PATENT_DOOR + 14 * math.cos(a) + 0.8, clock_y + 14 * math.sin(a) + 0.8) for a in np.linspace(0, math.tau, 13)[:-1]]), NAVY)
    # Its hands: ten past ten, and a second hand that is behind the others' time.
    c.put(c.mask(lambda p: (p.line([(PATENT_DOOR, clock_y), (PATENT_DOOR - 8, clock_y - 5)], 1.6), p.line([(PATENT_DOOR, clock_y), (PATENT_DOOR + 9, clock_y - 9)], 1.1))), NAVY)
    c.put(c.mask(lambda p: p.line([(PATENT_DOOR, clock_y), (PATENT_DOOR + 2, clock_y + 13)], 0.5)), GERANIUM)
    c.put(c.mask(lambda p: p.ellipse(PATENT_DOOR, clock_y, 1.4)), BRASS)
    # The seal: a brass medallion with the bulb, between laurel sprays.
    c.put(c.mask(lambda p: p.ellipse(sx, sy, 13)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(sx, sy, 10.5)), scale(BRASS, 0.75))
    bulb(c, sx, sy - 2, 5.0, (255, 236, 170), 1.0)
    for side in (-1, 1):
        c.put(c.mask(lambda p: [p.ellipse(sx + side * (16 + i * 4), sy + 4 - i * 3.4, 3.2, 1.6) for i in range(5)]), PAL["leaf"])
    # Bollards and a bicycle stand on the street, by the arcade.
    for bx in (692, 968):
        c.put(c.mask(lambda p: (p.rect(bx - 3, STREET - 20, bx + 3, STREET), p.ellipse(bx, STREET - 20, 3))), PAL["iron"])

    obs_paint(c, (PO_X0 - 14, PO_CORNICE - 100, PO_X1 + 14, STREET),
              patent_facade_detail, preserve_alpha=True)


# ---------------------------------------------------------------------------
# The quad: the observatory on the lecture hall's terrace
# ---------------------------------------------------------------------------

DOME_DOOR = 2204
OB_X0, OB_X1 = 2088, 2320
OB_DRUM = 380
OB_DOME_R = 112


# Observatory instrument and structural detailing. These small local paint
# windows use the common vector canvas, rather than one room-sized mask for
# every fastener. The existing district canvas still owns the frame.
OBS_INK = (29, 33, 49)
OBS_IRON = (65, 78, 100)
OBS_STEEL = (126, 141, 164)
OBS_STEEL_L = (186, 196, 207)
OBS_BRASS = (185, 137, 65)
OBS_GOLD = (237, 205, 128)
OBS_BRASS_D = (111, 78, 46)
OBS_GLASS = (94, 168, 194)
OBS_PORCELAIN = (228, 229, 216)


def obs_paint(c, bounds, draw, *, preserve_alpha=False):
    """Composite a local orthographic drawing at the district sample scale."""
    from ...authoring.common_draw import Canvas as Paint
    x0,y0,x1,y1 = map(int,bounds)
    assert x0 >= c.o[0] and y0 >= c.o[1]
    assert x1 <= c.o[0]+c.W/c.k and y1 <= c.o[1]+c.H/c.k
    p = Paint((x1-x0,y1-y0), super_scale=int(c.k),
              transform=lambda q:(q[0]-x0,q[1]-y0))
    draw(p)
    ix,iy=round((x0-c.o[0])*c.k),round((y0-c.o[1])*c.k)
    sl=(slice(iy,iy+p.image.height),slice(ix,ix+p.image.width))
    pixels=np.asarray(p.image)
    cover=pixels[:,:,3].astype(np.float32)/255
    if preserve_alpha:
        c.rgb[sl]=c.rgb[sl]*(1-cover[:,:,None])+pixels[:,:,:3]*cover[:,:,None]
    else:
        old=c.alpha[sl]
        out=cover+old*(1-cover)
        blend=cover/np.maximum(out,1e-6)
        c.rgb[sl]=c.rgb[sl]*(1-blend[:,:,None])+pixels[:,:,:3]*blend[:,:,None]
        c.alpha[sl]=out


def obs_rect(p,x0,y0,x1,y1,col,edge=None,w=1):
    p.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],col,edge,w)


def obs_text(p,text,x,y,h,col,*,center=False):
    from .math_town_interiors import LETTERS
    s=h/6
    if center:
        x-=(5.4*len(text)-1.4)*s/2
    for ch in text:
        for path in LETTERS.get(ch,()):
            p.line([(x+u*s,y+v*s) for u,v in path],col,max(.55,s*.8))
        x+=5.4*s


def obs_plate(p,x,y,text,width=76):
    p.box((x,y),width/2,7,(46,53,70),OBS_INK,1,r=2)
    p.line([(x-width/2+4,y-5),(x+width/2-4,y-5)],OBS_BRASS,1)
    obs_text(p,text,x,y-3,6,OBS_GOLD,center=True)
    for xx in (x-width/2+3,x+width/2-3):
        p.disk((xx,y),1.1,OBS_BRASS,None)


def obs_ring(p,center,r,width,metal=OBS_BRASS):
    p.line([(center[0]+r*math.cos(a),center[1]+r*math.sin(a))
            for a in np.linspace(0,math.tau,80,endpoint=False)],metal,width,closed=True)


def observatory_dome_seams(p,cx):
    # Standing seams and folded copper joints on the original dome, without
    # modifying the silhouette or exaggerating its perspective.
    for f in (-.8,-.55,-.28,.28,.55,.8):
        pts=[(cx+f*(OB_DOME_R+4)*math.cos(t),OB_DRUM-OB_DOME_R*math.sin(t))
             for t in np.linspace(0,math.pi/2,42)]
        p.line(pts,(52,103,95),1.7)
        p.line([(x-1.2,y) for x,y in pts],(158,195,166),.7)
    for h in (.23,.51,.76):
        yy=OB_DRUM-OB_DOME_R*h
        rr=(OB_DOME_R+4)*math.sqrt(1-h*h)
        for l,r in ((cx-rr+2,cx+7),(cx+43,cx+rr-2)):
            if r>l:
                p.line([(l,yy),(r,yy)],(75,132,116),.85)
                p.line([(l,yy+1.3),(r,yy+1.3)],(151,186,154),.65)


def observatory_shutter_tracks(p,cx):
    # Raised shutter tracks and their visible latch blocks. Leave the opening
    # itself dark and unfilled, including the actual optical line.
    for a,b in (((cx+5,OB_DRUM-5),(cx+3,OB_DRUM-OB_DOME_R+4)),
                ((cx+43,OB_DRUM-5),(cx+35,OB_DRUM-OB_DOME_R+5))):
        p.line([a,b],(49,91,85),4.2)
        p.line([(a[0]-1,a[1]),(b[0]-1,b[1])],(173,207,181),1.4)
        for t in (.15,.40,.65,.87):
            x=a[0]+(b[0]-a[0])*t; y=a[1]+(b[1]-a[1])*t
            p.box((x,y),3.1,2,(92,137,122),(47,82,78),.7,r=.5)
            p.disk((x,y),.75,(198,213,185),None)


def observatory_front_detail(p,cx):
    # Decorate the existing barrel in its original footprint.
    a=(cx+24,OB_DRUM-40); b=(cx+66,OB_DRUM-OB_DOME_R-46)
    dx,dy=b[0]-a[0],b[1]-a[1]; ll=math.hypot(dx,dy); n=(-dy/ll,dx/ll)
    def q(t,v=0): return (a[0]+dx*t+n[0]*v,a[1]+dy*t+n[1]*v)
    p.line([q(.02,-3.5),q(.96,-3.5)],(249,247,226),1.2)
    p.line([q(.02,3),q(.96,3)],(128,145,146),1.7)
    for t in (.08,.30,.55,.82,.96):
        p.line([q(t,-5),q(t,5)],OBS_BRASS_D,3)
        p.line([q(t-.004,-5),q(t-.004,5)],OBS_GOLD,1.1)
    p.line([q(.99,-5),q(.99,5)],OBS_INK,1.5)
    # Entablature, mouldings and inset pilasters; all remain inside existing
    # facade/ground coverage.
    for y,col,w in ((OB_DRUM+2,(250,242,219),1.3),(OB_DRUM+5,(151,153,142),1.1),
                    (OB_DRUM+8,(72,84,103),1.2),(OB_DRUM+39,(134,133,112),1.4)):
        p.line([(OB_X0+2,y),(OB_X1-2,y)],col,w)
    for x in (OB_X0+12,OB_X1-12):
        obs_rect(p,x-4,OB_DRUM+42,x+4,TERRACE-12,(209,207,190),(156,159,148),.8)
        p.line([(x-3,OB_DRUM+44),(x-3,TERRACE-16)],(246,240,218),1.3)
        obs_rect(p,x-7,OB_DRUM+42,x+7,OB_DRUM+47,(235,226,203),(151,151,136),.8)
        obs_rect(p,x-7,TERRACE-19,x+7,TERRACE-12,(235,226,203),(151,151,136),.8)
    # Stone voussoirs on the arch, not a second door or collision surface.
    yy=TERRACE-124+32
    for a in np.linspace(math.pi,math.tau,11):
        p.line([(DOME_DOOR+27*math.cos(a),yy+27*math.sin(a)),
                (DOME_DOOR+32*math.cos(a),yy+32*math.sin(a))],(159,156,139),.8)
    for x in (DOME_DOOR-31,DOME_DOOR+31):
        p.line([(x,yy),(x,TERRACE-11)],(183,177,154),.9)
        for y in range(int(yy+12),TERRACE-10,14):
            p.line([(x-1.7,y),(x+1.7,y)],(158,158,141),.8)
    for x in (OB_X0+36,OB_X1-36):
        for y in (OB_DRUM+50,):
            obs_ring(p,(x,y+13),13.6,1.6,OBS_BRASS_D)
    p.line([(OB_X0+3,TERRACE-10),(OB_X1-3,TERRACE-10)],(239,229,204),1.2)
    p.line([(OB_X0+3,TERRACE-3),(OB_X1-3,TERRACE-3)],(161,145,118),1.2)
    # Sundial's original post and plate.
    x=OB_X0-22
    p.line([(x-2,TERRACE-31),(x-2,TERRACE-2)],(241,229,195),1.2)
    p.line([(x-8,TERRACE-36),(x+8,TERRACE-36)],OBS_GOLD,.85)


def observatory_mount(p):
    """Side elevation of a classical refractor on an equatorial mount."""
    base=(583,PLATFORM); lo=(490,282); hi=(653,64)
    dx,dy=hi[0]-lo[0],hi[1]-lo[1]; length=math.hypot(dx,dy)
    u=(dx/length,dy/length); n=(-u[1],u[0])
    def q(t,v=0): return (lo[0]+u[0]*t+n[0]*v,lo[1]+u[1]*t+n[1]*v)
    def collar(t,w,r,col=OBS_BRASS):
        p.poly([q(t-w/2,-r),q(t+w/2,-r),q(t+w/2,r),q(t-w/2,r)],col,OBS_INK,1.3)
        p.line([q(t-w/2+1,-r+1),q(t+w/2-1,-r+1)],OBS_GOLD,1.5)
        p.line([q(t+w/2-1,-r+1),q(t+w/2-1,r-1)],OBS_BRASS_D,1.5)
    # A flared cast-iron pier and the angled polar axis, bolted to the deck.
    p.box((base[0],315),37,5,OBS_IRON,OBS_INK,1.4,r=2)
    p.poly([(552,311),(614,311),(603,259),(593,231),(568,231),(559,260)],
           (114,126,144),OBS_INK,2)
    p.poly([(558,307),(572,307),(578,247),(568,247)],OBS_STEEL_L,None)
    p.poly([(603,261),(611,307),(597,307),(589,247)],OBS_IRON,None)
    p.box((583,275),9,20,(77,91,112),OBS_INK,1.2,r=3)
    for y in range(263,291,7): p.line([(578,y),(588,y)],OBS_STEEL,1)
    for x in (553,613): p.bolt((x,314),2.4,OBS_STEEL_L)
    pivot=q(length*.48)
    # Right-ascension housing connects the pier to the telescope saddle;
    # declination axis and counterweight are perpendicular to the tube.
    p.tube((582,236),pivot,16,OBS_IRON,OBS_STEEL,OBS_INK,OBS_INK)
    p.disk((582,236),17,OBS_STEEL,OBS_INK,2)
    p.disk((582,236),12,OBS_BRASS,OBS_INK,1)
    obs_ring(p,(582,236),9,1,OBS_GOLD)
    for a in np.linspace(0,math.tau,16,endpoint=False):
        p.line([(582+9*math.cos(a),236+9*math.sin(a)),(582+11*math.cos(a),236+11*math.sin(a))],OBS_INK,.8)
    p.disk((582,236),3.2,OBS_BRASS_D,OBS_INK,.8)
    counter=(pivot[0]+n[0]*90,pivot[1]+n[1]*90)
    p.tube(pivot,counter,4,OBS_STEEL_L, (228,235,229),OBS_IRON,OBS_INK)
    for d in (57,75):
        x,y=pivot[0]+n[0]*d,pivot[1]+n[1]*d
        # Weights are cylinders shown from the side, their shaft passes through.
        p.box((x,y),9,15,OBS_IRON,OBS_INK,1.4,r=3,angle=math.degrees(math.atan2(n[1],n[0])))
        p.line([(x-5,y-5),(x+5,y-5)],OBS_STEEL,1.5)
    p.disk(counter,4.5,OBS_STEEL,OBS_INK,1)
    p.disk(pivot,23,OBS_BRASS_D,OBS_INK,2)
    p.disk(pivot,18,OBS_BRASS,OBS_INK,1.2)
    obs_ring(p,pivot,15,1.2,OBS_GOLD)
    # Worm drive/slow-motion controls visibly link to the saddle.
    p.box((pivot[0]+23,pivot[1]+7),11,8,OBS_IRON,OBS_INK,1.5,r=3)
    p.line([(pivot[0]+27,pivot[1]+11),(pivot[0]+42,pivot[1]+22)],OBS_STEEL_L,2.8)
    p.disk((pivot[0]+45,pivot[1]+24),5,OBS_BRASS,OBS_INK,1.1)
    # Main long barrel, dew shield and focusing drawtube: all share one
    # optical axis; no displaced pseudo-perspective side faces.
    p.tube(q(17),q(length-23),18,OBS_PORCELAIN,(249,246,225),(142,157,166),OBS_INK)
    for t,w,r in ((25,8,19),(length*.48,15,21),(length*.48+32,8,19),(length-27,8,20)):
        collar(t,w,r)
    p.tube(q(length-34),q(length-2),22,(202,213,213),(246,241,219),(126,144,156),OBS_INK)
    collar(length-31,5,23)
    collar(length-3,7,24,OBS_BRASS_D)
    p.line([q(length-1,-20),q(length-1,20)],OBS_INK,4)
    p.line([q(length-1,-16),q(length-1,16)],OBS_GLASS,1.5)
    p.tube(q(-1),q(26),11,OBS_IRON,OBS_STEEL,OBS_INK,OBS_INK)
    collar(23,5,13)
    p.tube(q(-17),q(4),6,OBS_STEEL,OBS_STEEL_L,OBS_IRON,OBS_INK)
    collar(-5,5,9,OBS_BRASS_D)
    # Focuser knobs and a diagonal eyepiece at reachable height.
    p.disk(q(11,14),6,OBS_BRASS,OBS_INK,1.3)
    obs_ring(p,q(11,14),4.1,.7,OBS_GOLD)
    p.tube(q(-16),q(-20,-9),5,OBS_IRON,OBS_STEEL,OBS_INK,OBS_INK)
    p.line([q(-24,-8),q(-16,-13)],OBS_INK,4.5)
    # Finder telescope, parallel to the main optical tube, with its rings
    # and rigid brackets rather than a detached rod.
    for t in (101,164):
        p.tube(q(t,-14),q(t,-32),2.4,OBS_BRASS,OBS_GOLD,OBS_BRASS_D,OBS_INK)
        p.disk(q(t,-34),7,OBS_BRASS,OBS_INK,1)
    p.tube(q(90,-34),q(177,-34),4.8,OBS_IRON,OBS_STEEL,OBS_INK,OBS_INK)
    p.tube(q(169,-34),q(180,-34),6,OBS_BRASS,OBS_GOLD,OBS_BRASS_D,OBS_INK)
    p.line([q(180,-39),q(180,-29)],OBS_INK,1.8)
    p.tube(q(82,-34),q(93,-34),3.2,OBS_STEEL,OBS_STEEL_L,OBS_IRON,OBS_INK)
    # Serial plate and a little micrometer scale.
    p.line([q(59,9),q(90,9)],OBS_BRASS_D,4)
    p.line([q(60,8),q(89,8)],OBS_GOLD,1)
    for t in range(63,90,5): p.line([q(t,8),q(t,10)],OBS_INK,.7)


def observatory_orrery(p,ox,oy,g):
    # A geared tabletop model in side elevation. The planet arms are the
    # existing flattened orbital presentation, with distinct articulated stems.
    p.box((ox,oy+28),42,5,OBS_BRASS_D,OBS_INK,1.2,r=2)
    obs_rect(p,ox-40,oy+24,ox+40,oy+29,OBS_GOLD,OBS_INK,1)
    p.poly([(ox-28,g),(ox+28,g),(ox+21,oy+33),(ox-21,oy+33)],(103,76,58),OBS_INK,1.5)
    p.box((ox,(oy+34+g)/2),14,(g-oy-37)/2,(139,102,72),OBS_INK,1,r=2)
    p.line([(ox-11,oy+36),(ox-11,g-4)],(191,147,94),1.2)
    p.box((ox,g-3),29,3,OBS_BRASS_D,OBS_INK,1,r=1)
    p.box((ox,oy+15),22,9,OBS_BRASS,OBS_INK,1.3,r=4)
    p.oval((ox,oy+8),20,5,OBS_GOLD,OBS_BRASS_D,1)
    p.gear((ox+9,oy+17),7,12,10,OBS_BRASS_D,OBS_GOLD,OBS_INK)
    p.gear((ox-9,oy+17),8,13,1,OBS_BRASS,OBS_GOLD,OBS_INK)
    for r,a,pr,col in ((17,3.25,2.7,(164,161,153)),(27,5.8,4,(227,188,120)),
                      (40,2.85,4.6,(77,151,206)),(50,5.25,3.8,(209,114,76)),
                      (62,3.7,7,(217,171,122)),(69,.24,6.0,(226,196,140))):
        px=ox+r*math.cos(a); py=oy+1+r*math.sin(a)*.17
        p.line([(ox,oy+5),(px,py+4),(px,py-7)],OBS_INK,2)
        p.line([(ox,oy+4),(px,py+3),(px,py-7)],OBS_GOLD,1)
        p.disk((px,py-7-pr),pr,col,OBS_INK,.8)
        p.disk((px-1.1,py-8-pr),max(.6,pr*.27),mix(col,(255,247,204),.5),None)
        if r==40:
            p.line([(px-3,py-8-pr),(px,py-10-pr),(px+2,py-8-pr)],(106,170,109),1.5)
        if r==62:
            p.line([(px-5,py-7-pr),(px+5,py-7-pr)],(164,109,79),1.4)
        if r==69:
            p.line([(px-10,py-5-pr),(px+10,py-10-pr)],OBS_GOLD,1.6)
    p.tube((ox,oy+8),(ox,oy-13),2.1,OBS_BRASS,OBS_GOLD,OBS_BRASS_D,OBS_INK)
    p.disk((ox,oy-18),10,(241,191,68),OBS_BRASS_D,1.2)
    p.disk((ox-2.5,oy-20.5),5.2,(255,224,139),None)
    obs_plate(p,ox,oy+47,'ORRERY',38)


def observatory_platform_detail(p,left,right,top,depth,rail=False):
    # Keep the original solid top exactly at `top`.
    obs_rect(p,left,top,right,top+depth,OBS_IRON,OBS_INK,.8)
    obs_rect(p,left,top,right,top+1.7,OBS_STEEL_L)
    obs_rect(p,left,top+depth-2,right,top+depth,(39,48,68))
    for x in range(int(left)+9,int(right)-4,24):
        p.line([(x,top+3),(x,top+depth-2)],OBS_STEEL,.8)
        p.disk((x+5,top+depth/2),1.2,OBS_BRASS,None)
    if rail:
        p.line([(left+5,top-34),(right-5,top-34)],OBS_BRASS_D,3)
        p.line([(left+5,top-34.5),(right-5,top-34.5)],OBS_GOLD,1)
        for x in range(int(left)+8,int(right)-5,24):
            p.line([(x,top-33),(x,top-2)],OBS_BRASS,1.6)
            p.disk((x,top-3),1.6,OBS_BRASS_D,None)


def observatory_brackets(p,left,right,top,depth=9):
    for x,s in ((left+17,1),(right-17,-1)):
        yy=top+depth
        # The triangulated bracket has an actual open centre.
        p.line([(x,yy),(x+s*30,yy),(x+s*30,yy+32),(x,yy)],OBS_INK,5,closed=True)
        p.line([(x,yy+1),(x+s*29,yy+30),(x+s*29,yy+1)],OBS_STEEL,2.4)
        for a,b in ((x,yy+1),(x+s*30,yy+3),(x+s*30,yy+31)):
            p.disk((a,b),1.5,OBS_BRASS,None)


def observatory_record_detail(p):
    gx,gy=1198,590
    p.box((gx,gy),45,45,(100,74,54),OBS_INK,1.6,r=2)
    p.box((gx,gy),40,40,(31,35,47),OBS_BRASS,1.1,r=1)
    p.disk((gx,gy),34,(207,161,75),OBS_BRASS_D,1.2)
    for r in np.arange(11,33.5,1.9): obs_ring(p,(gx,gy),r,.55,(167,123,55))
    obs_ring(p,(gx,gy),32.7,.8,OBS_GOLD)
    p.disk((gx,gy),9.2,OBS_GOLD,OBS_BRASS_D,.8)
    p.disk((gx,gy),1.8,OBS_BRASS_D,None)
    # Pulsar-map style radial engraving and a hydrogen transition diagram.
    for a in (0.13,0.81,1.68,2.41,3.22,4.07,4.82,5.56):
        r=7.5 if a<4 else 6.5
        p.line([(gx,gy),(gx+r*math.cos(a),gy+r*math.sin(a))],OBS_BRASS_D,.55)
    p.disk((gx-17,gy-19),2.8,OBS_GOLD,OBS_BRASS_D,.5)
    p.disk((gx-9,gy-19),2.8,OBS_GOLD,OBS_BRASS_D,.5)
    p.line([(gx-14,gy-19),(gx-12,gy-19)],OBS_BRASS_D,.8)
    obs_plate(p,gx,gy-56,'GOLDEN RECORD',88)


def observatory_dot_detail(p):
    x,y=1158,420
    p.line([(x-35,y-49),(x+35,y-49),(x+35,y+49),(x-35,y+49),(x-35,y-49)],OBS_BRASS_D,3)
    p.line([(x-34,y+47),(x-34,y-47),(x+34,y-47)],OBS_GOLD,.9)
    obs_plate(p,x,y+59,'PALE BLUE DOT',84)


def observatory_planisphere_detail(p):
    x,y=120,620
    obs_ring(p,(x,y),55,2.6,OBS_BRASS_D)
    obs_ring(p,(x,y),53,1.1,OBS_GOLD)
    for a in np.linspace(0,math.tau,24,endpoint=False):
        r0=48 if abs((a/(math.tau/24))%6)<.001 else 50
        p.line([(x+r0*math.cos(a),y+r0*math.sin(a)),(x+53*math.cos(a),y+53*math.sin(a))],OBS_GOLD,.9)
    p.disk((x,y),2.2,OBS_BRASS,OBS_INK,.6)
    obs_plate(p,x,y+66,'PLANISPHERE',82)


def observatory_front(c, k):
    """Carl Stargan's observatory on the terrace (y 576): a white drum with a
    band of gold constellations on navy, round windows, and a copper dome
    whose slit is open with the refractor's tube out of it."""
    k.ground = TERRACE
    cx = (OB_X0 + OB_X1) / 2
    # The dome: a copper hemisphere with its ribs, sunlit from the left.
    dome = c.mask(lambda p: p.ellipse(cx, OB_DRUM, OB_DOME_R + 4, OB_DOME_R)) * (c.y <= OB_DRUM)
    c.put(dome, COPPER)
    d = np.clip(((c.x - cx) ** 2 / (OB_DOME_R + 4) ** 2 + (c.y - OB_DRUM) ** 2 / OB_DOME_R**2), 0, 1)
    c.tone(dome * np.clip((c.x - cx) / OB_DOME_R, -1, 1), -0.22)
    c.tone(dome * (1 - d), 0.10)
    for f in (-0.8, -0.55, -0.28, 0.28, 0.55, 0.8):
        pts = [(cx + f * (OB_DOME_R + 4) * math.cos(t), OB_DRUM - OB_DOME_R * math.sin(t)) for t in np.linspace(0, math.pi / 2, 30)]
        c.put(c.mask(lambda p: p.line(pts, 1.0)) * dome, COPPER_DARK, 0.8)
    # Verdigris streaks.
    c.tone(dome * (c.noise("ob_verdigris", 30, 8, 2) - 0.5), 0.09)
    obs_paint(c, (OB_X0-36,OB_DRUM-OB_DOME_R-60,OB_X1+10,TERRACE),
              lambda p: observatory_dome_seams(p,cx), preserve_alpha=True)
    # The slit, open: its shutters drawn back and the dark inside.
    sx0, sx1 = cx + 10, cx + 40
    slit = c.mask(lambda p: p.poly([(sx0, OB_DRUM - 4), (sx1, OB_DRUM - 4), (sx1 - 8, OB_DRUM - OB_DOME_R + 4), (sx0 - 4, OB_DRUM - OB_DOME_R + 2)])) * dome
    c.put(slit, NIGHT)
    for ex in (sx0 - 5, sx1 + 1):
        c.put(c.mask(lambda p: p.poly([(ex, OB_DRUM - 4), (ex + 4, OB_DRUM - 4), (ex + (0 if ex < cx + 20 else -6), OB_DRUM - OB_DOME_R + 4), (ex - 4 + (0 if ex < cx + 20 else -6), OB_DRUM - OB_DOME_R + 4)])) * dome, mix(COPPER, (255, 255, 240), 0.25))
    obs_paint(c, (OB_X0-36,OB_DRUM-OB_DOME_R-60,OB_X1+10,TERRACE),
              lambda p: observatory_shutter_tracks(p,cx), preserve_alpha=True)
    # The refractor's tube out of the slit, to the up-right.
    t0, t1 = (cx + 24, OB_DRUM - 40), (cx + 66, OB_DRUM - OB_DOME_R - 46)
    c.put(c.mask(lambda p: p.line([t0, t1], 9)), DOME_WHITE)
    c.put(c.mask(lambda p: p.line([(t0[0] + 2, t0[1] + 2), (t1[0] + 2, t1[1] + 2)], 2)), scale(DOME_WHITE, 0.78))
    c.put(c.mask(lambda p: p.line([(t1[0] - 3.5, t1[1] + 3.5), (t1[0] + 3.5, t1[1] - 3.5)], 4)), BRASS)
    mid = (t0[0] + (t1[0] - t0[0]) * 0.55, t0[1] + (t1[1] - t0[1]) * 0.55)
    c.put(c.mask(lambda p: p.line([(mid[0] - 2, mid[1] + 5), (mid[0] + 2, mid[1] - 5)], 11)), BRASS)
    # The finial: a little brass comet.
    c.put(c.mask(lambda p: p.line([(cx, OB_DRUM - OB_DOME_R), (cx, OB_DRUM - OB_DOME_R - 16)], 1.2)), PAL["iron"])
    c.put(c.mask(lambda p: p.ellipse(cx, OB_DRUM - OB_DOME_R - 19, 3.2)), GOLD)
    c.put(c.mask(lambda p: p.poly([(cx + 2, OB_DRUM - OB_DOME_R - 21.5), (cx + 2, OB_DRUM - OB_DOME_R - 16.5), (cx + 16, OB_DRUM - OB_DOME_R - 23)])), GOLD, 0.8)
    # The drum: white stucco, a cornice, the constellation band.
    ashlar(c, OB_X0, OB_DRUM, OB_X1, TERRACE, DOME_WHITE, 12, 30, "ob_drum", 0.05)
    c.tone(c.mask(box(OB_X0, OB_DRUM, OB_X1, TERRACE)) * np.clip((c.x - cx) / ((OB_X1 - OB_X0) / 2), -1, 1) ** 3, -0.22)
    c.put(c.mask(box(OB_X0 - 6, OB_DRUM - 2, OB_X1 + 6, OB_DRUM + 6)), PAL["trim"])
    c.put(c.mask(box(OB_X0 - 6, OB_DRUM + 5, OB_X1 + 6, OB_DRUM + 6)), scale(PAL["trim"], 0.7))
    band0, band1 = OB_DRUM + 10, OB_DRUM + 38
    c.put(c.mask(box(OB_X0, band0, OB_X1, band1)), NAVY)
    stars(c, OB_X0, band0, OB_X1, band1, 60, "ob_band")
    for i, x in enumerate(np.arange(OB_X0 + 10, OB_X1 - 30, 46)):
        constellation(c, i, x, band0 + 5, 30, 18)
    c.put(c.mask(lambda p: (p.rect(OB_X0, band0, OB_X1, band0 + 1.2), p.rect(OB_X0, band1 - 1.2, OB_X1, band1))), GOLD)
    k.eave_shade(OB_X0, OB_X1, OB_DRUM + 6, 6, 0.22)
    # Round windows either side of the door, and a plinth course.
    for wx in (OB_X0 + 36, OB_X1 - 36):
        k.window(wx, band1 + 12, 26, 26, "round", lit=0.25, tag=("ob_port", wx))
    for wx in (OB_X0 + 36, OB_X1 - 36):
        k.window(wx, 488, 18, 44, "arch", lit=0.25, tag=("ob_slim", wx))
    c.put(c.mask(box(OB_X0 - 2, TERRACE - 12, OB_X1 + 2, TERRACE)), PAL["stone"])
    c.put(c.mask(box(OB_X0 - 2, TERRACE - 12, OB_X1 + 2, TERRACE - 11)), PAL["stone_light"])
    # The door's surround: an arch with a ringed planet in its keystone.
    c.put(c.mask(lambda p: p.arch(DOME_DOOR - 32, TERRACE - 124, DOME_DOOR + 32, TERRACE - 10)), PAL["trim"])
    recess = c.mask(lambda p: p.arch(DOME_DOOR - 27, TERRACE - 119, DOME_DOOR + 27, TERRACE - 10))
    c.put(recess, NAVY)
    c.tone(recess * np.clip(1 - (c.y - TERRACE + 119) / 50, 0, 1), -0.3)
    stars(c, DOME_DOOR - 27, TERRACE - 119, DOME_DOOR + 27, TERRACE - 10, 14, "ob_recess", clip=recess)
    py = TERRACE - 118
    c.put(c.mask(lambda p: p.ellipse(DOME_DOOR, py, 7)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(DOME_DOOR, py, 13, 3.4)) * (1 - c.mask(lambda p: p.ellipse(DOME_DOOR, py, 10.5, 2.0))) * (1 - c.mask(lambda p: p.rect(DOME_DOOR - 7, py - 7, DOME_DOOR + 7, py)) * c.mask(lambda p: p.ellipse(DOME_DOOR, py, 7))), mix(GOLD, (255, 255, 240), 0.3))
    # A brass sundial on a post by the door: an observatory keeps the time.
    dx = OB_X0 - 22
    c.put(c.mask(box(dx - 4, TERRACE - 34, dx + 4, TERRACE)), PAL["stone"])
    c.put(c.mask(lambda p: p.ellipse(dx, TERRACE - 36, 10, 2.6)), BRASS)
    c.put(c.mask(lambda p: p.poly([(dx - 1, TERRACE - 37), (dx + 1, TERRACE - 37), (dx + 6, TERRACE - 46)])), scale(BRASS, 0.8))

    obs_paint(c, (OB_X0-36,OB_DRUM-OB_DOME_R-60,OB_X1+10,TERRACE),
              lambda p: observatory_front_detail(p,cx), preserve_alpha=True)


# ---------------------------------------------------------------------------
# The patent office inside
# ---------------------------------------------------------------------------

PO_FLOOR, PO_CEILING = 576, 32
COUNTER_X0, COUNTER_X1, COUNTER_TOP = 480, 720, 528
CABINET_X0, CABINET_X1, CABINET_TOP = 816, 992, 480
GALLERY_X0, GALLERY = 768, 400
WAINSCOT = 446


# Patent office finish: an orthographic, timber-and-brass visual vocabulary.
# All model and cabinet coordinates live in the room rather than the atlas.
PO_INK = (55, 43, 35)
PO_WALNUT = (93, 62, 43)
PO_OAK = (143, 99, 63)
PO_HONEY = (198, 153, 101)
PO_GILT = (222, 185, 109)
PO_BRONZE = (145, 104, 52)
PO_IVORY = (244, 232, 199)
PO_RECESS = (57, 47, 39)
PO_GREEN = (46, 76, 65)


def patent_facade_detail(p):
    """Moulded masonry, leaded windows, and the clerk's official seal."""
    x0,x1=PO_X0,PO_X1
    stone_hi=(248,232,196); stone_mid=(219,195,153); stone_sh=(151,128,98)
    dark=(79,75,62)
    # A real entablature: separate fascia, dentils and shadowed bed moulding.
    for y,h,clr in ((PO_CORNICE-1,2,stone_hi),(PO_CORNICE+2,3,stone_mid),
                    (PO_CORNICE+6,2,stone_sh),(PO_ARCADE-6,2,stone_hi),
                    (PO_ARCADE-3,2,stone_sh),(PO_FIRST-4,1.5,stone_hi),
                    (PO_FIRST-1.4,1.2,stone_sh)):
        obs_rect(p,x0-3,y,x1+3,y+h,clr)
    for x in (x0+5,x1-5):
        obs_rect(p,x-3,PO_CORNICE+15,x+3,PO_ARCADE-12,stone_mid)
        p.line([(x-2,PO_CORNICE+16),(x-2,PO_ARCADE-14)],stone_hi,1.3)
        for y in (PO_CORNICE+15,PO_FIRST+2,PO_ARCADE-12):
            obs_rect(p,x-5,y,x+5,y+4,stone_hi,stone_sh,.6)
    for x in (712,856,928):
        yy=PO_CORNICE-46
        p.line([(x-14,yy+14),(x,yy),(x+14,yy+14)],stone_sh,2.2)
        p.line([(x-14,yy+12),(x,yy-1),(x+14,yy+12)],stone_hi,1.5)
        obs_rect(p,x-12,PO_CORNICE-9,x+12,PO_CORNICE-6,stone_hi,stone_sh,.7)
    # Inset shutters, hinge plates, additional lower sash divisions and lintels.
    for cx in (712,PATENT_DOOR,856,928):
        for yy,h in ((PO_FIRST+22,58),(PO_SECOND+26,54)):
            obs_rect(p,cx-17,yy-6,cx+17,yy-3,stone_mid,stone_sh,.65)
            p.line([(cx-16,yy-6),(cx+16,yy-6)],stone_hi,1.4)
            p.line([(cx-12,yy+h*.70),(cx+12,yy+h*.70)],(216,218,200),.9)
            for sx in (cx-21,cx+21):
                p.line([(sx-5,yy+2),(sx-5,yy+h-2)],(153,169,129),.85)
                p.line([(sx+5,yy+2),(sx+5,yy+h-2)],(52,91,80),.9)
                for y in (yy+7,yy+h-8):
                    obs_rect(p,sx-3,y,sx+3,y+1.7,(72,77,62))
                    p.disk((sx,y+.8),.55,PO_GILT,None)
        # Stone arch voussoirs, piers and impost blocks. Retain the open door.
        cy=PO_ARCADE+40
        for a in np.linspace(math.pi,math.tau,13):
            p.line([(cx+26*math.cos(a),cy+26*math.sin(a)),
                    (cx+30*math.cos(a),cy+30*math.sin(a))],stone_sh,.8)
        for side in (-1,1):
            xx=cx+side*28
            p.line([(xx,cy),(xx,STREET-3)],stone_sh,1)
            obs_rect(p,xx-3,cy-1,xx+3,cy+4,stone_hi,stone_sh,.6)
            for y in range(cy+10,STREET-5,16):
                p.line([(xx-1.8,y),(xx+1.8,y)],stone_sh,.7)
        if cx!=PATENT_DOOR:
            # Glazing is divided into smaller leaded panes, not flat blue slabs.
            for y in (PO_ARCADE+85,PO_ARCADE+105):
                p.line([(cx-16,y),(cx+16,y)],(205,211,194),1)
            p.line([(cx-8,PO_ARCADE+50),(cx-8,PO_ARCADE+117)],(199,207,190),.65)
            p.line([(cx+8,PO_ARCADE+50),(cx+8,PO_ARCADE+117)],(199,207,190),.65)
    # Gable clock: a cast brass bezel, minute ticks and a clear pair of hands.
    cx,cy=PATENT_DOOR,PO_CORNICE-36
    p.disk((cx,cy),20,(163,129,76),stone_sh,1)
    p.disk((cx,cy),17.6,PO_IVORY,(92,77,56),.8)
    for i in range(60):
        a=math.tau*i/60
        r=13 if i%5==0 else 15.4
        p.line([(cx+r*math.cos(a),cy+r*math.sin(a)),(cx+16.3*math.cos(a),cy+16.3*math.sin(a))],dark,.85 if i%5==0 else .42)
    p.line([(cx,cy),(cx-8,cy-5)],dark,1.7)
    p.line([(cx,cy),(cx+9,cy-9)],dark,1.1)
    p.line([(cx,cy),(cx+2,cy+13)],GERANIUM,.6)
    p.disk((cx,cy),1.5,PO_BRONZE,None)
    # Carved official plaque in the blank band over the first-storey windows.
    sy=PO_FIRST-14
    p.disk((cx,sy),13,PO_BRONZE,stone_sh,1)
    obs_ring(p,(cx,sy),11.3,1.1,PO_GILT)
    p.disk((cx,sy-2),4.6,(104,75,43),PO_IVORY,.9)
    p.line([(cx-2.1,sy+1),(cx-1,sy-3),(cx+1,sy-3),(cx+2.1,sy+1)],PO_IVORY,.7)
    for y in (sy+3,sy+5,sy+6.5):
        p.line([(cx-2,y),(cx+2,y)],PO_GILT,1)
    for side in (-1,1):
        p.line([(cx+side*14,sy+5),(cx+side*34,sy-10)],(75,104,75),.8)
        for i in range(5):
            x=cx+side*(16+4*i); y=sy+3-3.2*i
            p.oval((x,y),3.3,1.4,(86,117,73),None,angle=-side*30)
    # Two restrained enamel signs; the entrance remains an unobstructed arch.
    p.box((cx,PO_ARCADE-18),33,8,(60,83,72),stone_sh,.75,r=1.5)
    obs_text(p,"PATENT OFFICE",cx,PO_ARCADE-24,4.8,PO_IVORY,center=True)
    obs_text(p,"THIRD CLASS",cx,PO_ARCADE-18,3.5,PO_IVORY,center=True)
    for x in (692,968):
        p.line([(x-1,STREET-19),(x-1,STREET-3)],(120,125,122),1.2)
        p.line([(x-2,STREET-7),(x+2,STREET-7)],PO_GILT,1)
    # Lantern's frame around the original warm globe.
    yy=PO_ARCADE+27
    p.line([(cx-4,yy-5),(cx-3,yy+4),(cx+3,yy+4),(cx+4,yy-5)],dark,.85)
    p.line([(cx,yy-5),(cx,yy+4)],dark,.55)


def patent_wood_frame(p,x0,y0,x1,y1,*,fill=PO_OAK, border=3):
    """Flat joinery with a recessed centre and moulded, lit edges."""
    obs_rect(p,x0,y0,x1,y1,PO_WALNUT,PO_INK,.8)
    obs_rect(p,x0+border,y0+border,x1-border,y1-border,fill,PO_INK,.7)
    p.line([(x0+1,y1-1),(x0+1,y0+1),(x1-1,y0+1)],PO_HONEY,.9)
    p.line([(x0+border,y1-border),(x1-border,y1-border),(x1-border,y0+border)],PO_HONEY,.65)


def patent_folder(p,x,y,w,h,col,tab=0):
    # Folded file jacket with a visible lip and a little index tab.
    p.poly([(x,y+h),(x,y+1.5),(x+w*.28,y+1.5),(x+w*.38,y),
            (x+w*.7,y),(x+w*.7,y+1.5),(x+w,y+1.5),(x+w,y+h)],col,PO_INK,.48)
    p.line([(x+1,y+h-1),(x+w-1,y+h-1)],PO_IVORY,.5)
    if tab:
        obs_rect(p,x+w*.40,y+2,x+w*.65,y+3.4,PO_IVORY)


def patent_paper_stack(p,x,y,w,heights,colour=PO_IVORY,ribbon=False):
    # y is the shelf/contact line; irregular sheets retain straight paper edges.
    for i,hh in enumerate(heights):
        x1=x+(.7 if i%2 else 0)
        y-=hh
        obs_rect(p,x1,y,x1+w-(i%3)*.7,y+hh,colour,(141,124,96),.42)
        p.line([(x1+1,y+1),(x1+w-2,y+1)],(250,241,218),.45)
    if ribbon:
        obs_rect(p,x+w*.54,y,x+w*.64,y+sum(heights),RIBBON)


def patent_drawer(p,x,y,w,h,label=True):
    patent_wood_frame(p,x,y,x+w,y+h,fill=(153,108,72),border=1.25)
    # Recessed card holder above an open bail pull.
    if label:
        p.box((x+w/2,y+h*.32),w*.27,1.75,PO_BRONZE,PO_INK,.5,r=.5)
        obs_rect(p,x+w*.30,y+h*.32-1,x+w*.70,y+h*.32+1,PO_IVORY)
        p.line([(x+w*.40,y+h*.32),(x+w*.60,y+h*.32)],(124,108,81),.4)
    xx=x+w/2; yy=y+h*.70
    p.line([(xx-3.3,yy-1),(xx-3,yy+1.3),(xx,yy+2.3),(xx+3,yy+1.3),(xx+3.3,yy-1)],PO_INK,1.5)
    p.line([(xx-3.3,yy-1),(xx-3,yy+.8),(xx,yy+1.8),(xx+3,yy+.8),(xx+3.3,yy-1)],PO_GILT,.85)
    for dx in (-3.3,3.3): p.disk((xx+dx,yy-1),.85,PO_BRONZE,None)


def patent_pigeonholes(p,rng):
    # The complete rack is framed and rests on visible wall brackets.
    x0,y0,x1,y1=474,88,746,408
    patent_wood_frame(p,x0,y0,x1,y1,fill=PO_RECESS,border=5)
    obs_rect(p,x0-3,y0,x1+3,y0+6,PO_HONEY,PO_INK,.75)
    obs_rect(p,x0-2,y1-7,x1+2,y1,PO_WALNUT,PO_INK,.7)
    cols,rows=9,10
    l,t=x0+8,y0+12; cw=(x1-x0-16)/cols; ch=(y1-y0-24)/rows
    for j in range(rows):
        yy=t+j*ch
        for i in range(cols):
            xx=l+i*cw
            obs_rect(p,xx,yy,xx+cw-1.7,yy+ch-2.1,PO_RECESS)
            obs_rect(p,xx+1,yy+1,xx+cw-2.5,yy+ch-2.8,(68,51,39))
            p.line([(xx+1,yy+1),(xx+cw-2,yy+1)],(40,34,30),.85)
            bottom=yy+ch-3
            kind=rng.random()
            if kind<.38:
                n=rng.choice((2,3,4,5)); hs=[rng.uniform(1.6,2.6) for _ in range(n)]
                patent_paper_stack(p,xx+3,bottom,cw-6,hs,rng.choice((PO_IVORY,PAPER_OLD,(214,222,206))),rng.random()<.45)
            elif kind<.68:
                # Rolled applications facing the clerk, with a curled paper end.
                for q in range(rng.choice((1,2,3))):
                    y=bottom-3.2-q*5.1; x=xx+5+(q%2)*2
                    p.box((x+6,y),8,2.3,PO_IVORY,PO_INK,.5,r=1.8)
                    p.oval((x-1,y),2.1,2.25,PAPER_OLD,(129,107,75),.5)
                    p.oval((x-1,y),.65,1.05,(103,90,67),None)
                    obs_rect(p,x+7,y-2.2,x+9,y+2.2,RIBBON)
            elif kind<.86:
                for q in range(rng.choice((2,3,4))):
                    h=rng.uniform(12,20); x=xx+3+q*5
                    patent_folder(p,x,bottom-h,4.5,h,rng.choice((PAPER_OLD,(187,176,130),(159,182,166))),1)
            # Each cubby has a wooden shelf with a thin brass index label.
            obs_rect(p,xx,yy+ch-2.2,xx+cw,yy+ch,PO_OAK)
            p.line([(xx,yy+ch-2.2),(xx+cw,yy+ch-2.2)],PO_HONEY,.65)
            obs_rect(p,xx+cw*.39,yy+ch-2.2,xx+cw*.61,yy+ch-.4,PO_GILT)
            obs_rect(p,xx+cw-1.7,yy,xx+cw,yy+ch,PO_OAK)
    for x in (492,724):
        p.poly([(x-8,y1),(x+10,y1),(x-8,y1+17)],PO_WALNUT,PO_INK,.8)
        p.line([(x-6,y1+2),(x+5,y1+2),(x-6,y1+12)],PO_HONEY,.8)


def patent_archive_case(p, rng):
    x0,x1=808,1008
    # Built-in archive case, ending behind the gallery, clear of ladder.
    patent_wood_frame(p,x0,80,x1-2,393,fill=PO_RECESS,border=5)
    for y in (135,193,251,291):
        x=x0+9
        while x<x1-12:
            w=min(rng.uniform(6,13),x1-10-x)
            if w<2: break
            h=min(y-84,rng.uniform(24,41))
            col=rng.choice(BINDINGS)
            obs_rect(p,x,y-h,x+w-.65,y,col,PO_INK,.5)
            p.line([(x+1,y-h+1),(x+1,y-1)],mix(col,(255,245,215),.35),.7)
            for dy in (4,h-5):
                p.line([(x+1,y-h+dy),(x+w-1,y-h+dy)],PO_GILT,.75)
            if w>9:
                obs_rect(p,x+2,y-h+9,x+w-2,y-h+14,PAPER_OLD)
                p.line([(x+3,y-h+11),(x+w-3,y-h+11)],PO_BRONZE,.45)
            x+=w+rng.uniform(.4,1.4)
        obs_rect(p,x0+4,y,x1-6,y+4,PO_OAK,PO_INK,.6)
        p.line([(x0+5,y+.5),(x1-7,y+.5)],PO_HONEY,.8)
    for x in (x0+4,x1-7):
        obs_rect(p,x,85,x+4,391,PO_WALNUT)
        p.line([(x+1,85),(x+1,391)],PO_HONEY,.9)


def patent_showcase(p):
    # The invention models in three recessed display bays; no glass glare.
    patent_wood_frame(p,778,284,998,372,fill=(48,73,64),border=4)
    for x in (849,925):
        obs_rect(p,x,288,x+3,368,PO_WALNUT,PO_INK,.6)


def patent_model_label(p, x, text):
    p.box((x, 363), 31, 5, (108, 86, 53), PO_INK, .7, r=.8)
    obs_text(p, text, x, 360.5, 3.6, PO_IVORY, center=True)


def patent_wheel(p):
    my = GALLERY - 46
    # Perpetual motion: an overbalanced wheel with pivoted, hanging weights.
    wx,wy=817,325
    p.poly([(wx-3,wy),(wx+3,wy),(wx+9,my),(wx-9,my)],PO_BRONZE,PO_INK,.8)
    obs_rect(p,wx-17,my-2,wx+17,my+2,PO_WALNUT,PO_INK,.7)
    obs_ring(p,(wx,wy),18.5,3.0,PO_INK)
    obs_ring(p,(wx,wy),18.5,1.9,PO_GILT)
    for a in np.linspace(0,math.tau,8,endpoint=False):
        q=(wx+17.4*math.cos(a),wy+17.4*math.sin(a)); b=(q[0]+5*math.cos(a+.7),q[1]+5*math.sin(a+.7))
        p.line([(wx,wy),q],PO_BRONZE,1.35)
        p.line([q,b],PO_GILT,1.2)
        p.disk(q,1.6,PO_GILT,PO_INK,.55)
        p.disk(b,2.35,(103,119,117),PO_INK,.75)
    p.disk((wx,wy),4.6,PO_BRONZE,PO_INK,.8)
    p.disk((wx,wy),1.7,PO_GILT,None)
    patent_model_label(p, wx, "PERPETUAL MOTION")


def patent_plane(p):
    my = GALLERY - 46
    # A little early biplane model: wing ribs, braced struts, tailplane, engine.
    fx,fy=887,320
    p.poly([(fx-26,fy-7),(fx+24,fy-7),(fx+25,fy-4),(fx-23,fy-3)],PO_IVORY,PO_INK,.75)
    p.poly([(fx-22,fy+7),(fx+21,fy+7),(fx+22,fy+10),(fx-21,fy+10)],PAPER_OLD,PO_INK,.75)
    for x in (fx-18,fx-6,fx+9,fx+19):
        p.line([(x,fy-3),(x,fy+7)],PO_BRONZE,1.2)
        p.line([(x,fy-3),(x+6,fy+7)],(193,179,144),.55)
    p.poly([(fx-31,fy+4),(fx-21,fy),(fx+12,fy),(fx+23,fy+4),(fx+12,fy+8),(fx-19,fy+7)],(169,117,67),PO_INK,.9)
    p.oval((fx+8,fy+2),6,2.5,PO_RECESS,None)
    p.poly([(fx-26,fy+4),(fx-29,fy-5),(fx-24,fy-5),(fx-20,fy+4)],PAPER_OLD,PO_INK,.65)
    p.line([(fx+23,fy+4),(fx+28,fy+4)],PO_BRONZE,1.6)
    p.oval((fx+28,fy+4),1.4,9,PO_GILT,PO_INK,.65,angle=15)
    p.line([(fx-7,fy+8),(fx-13,fy+17),(fx+6,fy+17),(fx+2,fy+8)],PO_BRONZE,.9)
    for x in (fx-12,fx+5): p.disk((x,fy+17),3.3,PO_RECESS,PO_INK,.8)
    p.line([(fx,my-2),(fx,fy+19)],PO_BRONZE,1.1)
    obs_rect(p,fx-16,my-2,fx+16,my+2,PO_WALNUT,PO_INK,.7)
    patent_model_label(p, fx, "FLYING MACHINE")


def patent_bulb(p):
    my = GALLERY - 46
    # Incandescent lamp in a brass socket, a pear-shaped glass envelope and
    # actual filament/support wires rather than a simple outline circle.
    bx=960
    glass=[(bx-5,342),(bx-5,338),(bx-10,329),(bx-12,319),(bx-9,312),(bx,308),(bx+9,312),(bx+12,319),(bx+10,329),(bx+5,338),(bx+5,342)]
    from ...core.curves import catmull_rom_path
    p.poly(catmull_rom_path(glass,steps=6), (133,152,126), PO_GILT,1.1)
    p.line([(bx-7,325),(bx-9,319),(bx-6,314)],(253,244,199),1.1)
    p.line([(bx-3,341),(bx-3,324),(bx-1,320),(bx+1,324),(bx+3,320),(bx+3,341)],(252,226,148),1.0)
    p.box((bx,345),6,4,PO_BRONZE,PO_INK,.7,r=1)
    for y in (343,345,347):p.line([(bx-5,y),(bx+5,y)],PO_GILT,.8)
    obs_rect(p,bx-13,my-4,bx+13,my+2,PO_WALNUT,PO_INK,.7)
    patent_model_label(p, bx, "LIGHT BULB")


def patent_gallery(p):
    x1 = 1008
    # Joinery at the exact walk surface; decorative rail behind the player.
    for x in (828,907,987):
        p.poly([(x-7,GALLERY+7),(x+12,GALLERY+7),(x-7,GALLERY+30)],PO_WALNUT,PO_INK,.9)
        p.line([(x-5,GALLERY+9),(x+6,GALLERY+9),(x-5,GALLERY+24)],PO_HONEY,.8)
    obs_rect(p,GALLERY_X0,GALLERY,x1,GALLERY+8,PO_WALNUT,PO_INK,.7)
    obs_rect(p,GALLERY_X0,GALLERY,x1,GALLERY+2,PO_HONEY)
    for x in range(812,1004,15):
        p.line([(x,GALLERY-28),(x,GALLERY)],PO_BRONZE,1.4)
        p.disk((x,GALLERY-14),1.7,PO_GILT,None)
    p.line([(808,GALLERY-29),(1005,GALLERY-29)],PO_INK,3.8)
    p.line([(808,GALLERY-30),(1005,GALLERY-30)],PO_GILT,2)


def patent_counter(p):
    # The counter top aligns with the walk surface.
    x0,x1,top,g=COUNTER_X0,COUNTER_X1,COUNTER_TOP,PO_FLOOR
    obs_rect(p,x0,top,x1,g,PO_WALNUT,PO_INK,.9)
    for x in range(x0+8,x1-8,57):
        patent_wood_frame(p,x,top+8,min(x+52,x1-7),g-7,fill=PO_OAK,border=3)
    obs_rect(p,x0,top,x1,top+6,PO_OAK,PO_INK,.6)
    obs_rect(p,x0,top,x1,top+1.5,PO_HONEY)
    obs_rect(p,x0+2,g-5,x1-2,g,PO_INK)


def patent_lamp(p):
    top = COUNTER_TOP
    # Brass and green glass banker's lamp, stem and pull chain.
    lx=520
    p.box((lx,top-2.5),12,2.5,PO_BRONZE,PO_INK,.7,r=1.3)
    p.line([(lx,top-4),(lx,top-28)],PO_GILT,2.4)
    p.line([(lx-1,top-5),(lx-1,top-27)],PO_IVORY,.65)
    p.poly([(lx-17,top-24),(lx-15,top-33),(lx-10,top-36),(lx+11,top-36),(lx+16,top-33),(lx+18,top-24)],(38,102,73),PO_INK,1)
    p.line([(lx-13,top-32),(lx-10,top-34),(lx+10,top-34)],(129,182,134),1)
    p.line([(lx-16,top-24),(lx+17,top-24)],PO_IVORY,1.2)
    p.line([(lx+14,top-24),(lx+14,top-12)],PO_GILT,.65)
    p.disk((lx+14,top-11),1.2,PO_GILT,None)


def patent_desktop(p):
    top = COUNTER_TOP
    # IN/OUT trays, a visible stamped approval, a blotter, rack and call bell.
    for tx,n,label in ((570,5,"IN"),(602,3,"OUT")):
        p.box((tx,top-3),14,3,PO_WALNUT,PO_INK,.8,r=1)
        patent_paper_stack(p,tx-11,top-5,22,[2.0]*n,PO_IVORY)
        p.line([(tx-12,top-5),(tx+12,top-5)],PO_GILT,.7)
        obs_text(p,label,tx,top-4.7,3.2,PO_GILT,center=True)
    obs_rect(p,621,top-3,645,top,PO_GREEN,PO_INK,.5)
    p.poly([(625,top-4),(625,top-10),(642,top-11),(642,top-4)],PO_IVORY,PO_INK,.5)
    p.disk((637,top-8),1.6,RIBBON,None)
    p.box((665,top-2),14,2,PO_WALNUT,PO_INK,.65,r=.6)
    for sx,col in ((656,RIBBON),(665,(48,73,122)),(674,(63,91,62))):
        p.box((sx,top-6),3.3,1.8,PO_WALNUT,PO_INK,.6,r=.7)
        p.line([(sx,top-8),(sx,top-15)],PO_BRONZE,2)
        p.oval((sx,top-16),3,2.3,col,PO_INK,.6)
    p.box((702,top-1.5),8,1.5,PO_BRONZE,PO_INK,.65,r=.7)
    p.poly([(695,top-3),(696,top-7),(698,top-10),(706,top-10),(708,top-7),(709,top-3)],PO_GILT,PO_INK,.65)
    p.line([(702,top-10),(702,top-13)],PO_BRONZE,1.1)
    p.disk((702,top-13),1.5,PO_GILT,PO_INK,.5)


def patent_cabinets(p):
    g = PO_FLOOR
    # Filing cabinet has real drawer fronts, brass pulls and label cards.
    x0,x1,top=CABINET_X0,CABINET_X1,CABINET_TOP
    obs_rect(p,x0,top,x1,g,PO_WALNUT,PO_INK,.9)
    for j in range(4):
        for i in range(8):
            patent_drawer(p,x0+5+i*21,top+8+j*19,19.4,17.5)
    obs_rect(p,x0,top,x1,top+5,PO_OAK,PO_INK,.6)
    obs_rect(p,x0,top,x1,top+1.5,PO_HONEY)
    obs_rect(p,x0+2,g-6,x1-2,g,PO_INK)


def patent_clock(p, t):
    """The long clock of the office. Its pendulum swings."""
    cx,cy=316,118
    swing=4.2*math.sin(math.tau*t); drop=69-.4*math.sin(math.tau*t)**2
    p.box((cx,cy+42),14,44,PO_WALNUT,PO_INK,.8,r=2.0)
    p.box((cx,cy+53),10,31,(65,77,71),PO_HONEY,.9,r=1.2)
    p.line([(cx-7,cy+26),(cx-7,cy+78)],(134,159,148),.8)
    p.line([(cx,cy+25),(cx+swing,cy+drop)],PO_GILT,1.4)
    p.disk((cx+swing,cy+drop),5,PO_BRONZE,PO_INK,.8)
    p.disk((cx+swing-1,cy+drop-1),3.3,PO_GILT,None)
    p.disk((cx,cy),18.4,PO_WALNUT,PO_INK,.8)
    p.disk((cx,cy),15.3,PO_IVORY,PO_BRONZE,.9)
    for a in np.linspace(0,math.tau,12,endpoint=False):
        p.line([(cx+11.5*math.cos(a),cy+11.5*math.sin(a)),(cx+13.5*math.cos(a),cy+13.5*math.sin(a))],PO_INK,.8)
    p.line([(cx,cy),(cx+7,cy-4)],PO_INK,1.4)
    p.line([(cx,cy),(cx-2,cy-11)],PO_INK,1)
    p.disk((cx,cy),1.2,PO_BRONZE,None)
def patent_board_trim(p):
    bx0,by0,bx1,by1=340,210,470,320
    p.line([(bx0-4,by1+5),(bx0-4,by0-4),(bx1+4,by0-4)],PO_HONEY,1.8)
    p.line([(bx1+4,by0-4),(bx1+4,by1+5),(bx0-4,by1+5)],PO_WALNUT,1.8)
    obs_rect(p,bx0-3,by1,bx1+3,by1+4,PO_HONEY,PO_INK,.65)
    p.box((bx0+34,by1-1),7,1.4,(146,111,79),PO_INK,.55,r=.3)


def patent_diagram_prints(p):
    # Patent diagram print in the formerly empty west wall, subdued colour.
    for x,y,title in ((83,186,"FIGURE 1"),(83,274,"REVISED")):
        patent_wood_frame(p,x-43,y-32,x+43,y+32,fill=(212,216,189),border=3)
        obs_text(p,title,x,y-24,4.8,(65,87,75),center=True)
        p.line([(x-29,y-16),(x+29,y-16)],(130,145,123),.55)
        if y==186:
            # An absurdly overengineered lever linkage on graph paper.
            p.line([(x-26,y+20),(x+26,y+20)],(89,115,98),.9)
            for i in range(4):
                xx=x-23+15*i
                obs_ring(p,(xx,y+5),6,.7,(89,115,98))
                p.line([(xx,y+5),(xx+4,y-6),(xx+11,y+4)],(89,115,98),.8)
            p.line([(x-22,y+5),(x+22,y+5)],(89,115,98),.7)
        else:
            # Figure 2: a deliberately more complicated version of figure 1.
            for i in range(3):
                xx=x-19+i*19
                obs_ring(p,(xx,y+6),7,.8,(89,115,98))
                obs_ring(p,(xx,y+6),3,.65,(89,115,98))
            p.line([(x-26,y+6),(x-15,y-8),(x+12,y-8),(x+26,y+6)],(89,115,98),.8)
        for yy in (y+24,y+27):
            p.line([(x-29,yy),(x+16,yy)],(146,152,128),.55)


def patent_coat_stand(p):
    g = PO_FLOOR
    # Coat stand and a draped coat, with proper support legs and bowler brim.
    hx=128
    p.line([(hx,g-121),(hx,g-11)],PO_INK,4.1)
    p.line([(hx-1,g-121),(hx-1,g-11)],PO_OAK,1.5)
    for dx in (-14,14):
        p.line([(hx,g-12),(hx+dx,g-1)],PO_WALNUT,2.8)
        p.line([(hx,g-116),(hx+dx*.65,g-124)],PO_WALNUT,2.2)
        p.disk((hx+dx*.65,g-124),1.7,PO_GILT,None)
    p.oval((hx+8,g-124),10,8,(56,54,56),PO_INK,.8)
    p.oval((hx+8,g-119),14,2.8,(46,44,48),PO_INK,.8)
    p.line([(hx+1,g-122),(hx+15,g-122)],(97,86,74),1.4)
    p.poly([(hx-5,g-104),(hx+5,g-110),(hx+11,g-101),(hx+17,g-89),(hx+11,g-85),(hx+9,g-58),(hx-6,g-57),(hx-5,g-84),(hx-13,g-87)],(79,75,68),PO_INK,.9)
    p.line([(hx+3,g-105),(hx+1,g-63)],(114,107,92),.8)


def patent_step(p):
    top = PO_FLOOR - 48
    patent_wood_frame(p, 736, top, 800, PO_FLOOR, fill=PO_OAK, border=4)
    obs_rect(p, 736, top, 800, top + 2, PO_HONEY)


def patent_piece(bounds, painter, *, seed=None):
    def draw(canvas, _):
        if seed is None:
            obs_paint(canvas, bounds, painter)
        else:
            obs_paint(canvas, bounds, lambda paint: painter(paint, canvas.rand(seed)))

    return Piece(bounds, draw)


def patent_chalkboard(c, _k):
    bx0,by0,bx1,by1=340,210,470,320
    c.put(c.mask(box(bx0-4,by0-4,bx1+4,by1+6)),OAK)
    board=c.mask(box(bx0,by0,bx1,by1)); c.put(board,BOARD)
    c.tone(board*(c.noise('po_chalk_smudge',8,6,3)-.5),.20)
    ty=by0+42
    c.put(c.mask(lambda p:(p.line([(bx0+10,ty),(bx0+70,ty),(bx0+70,ty-12),(bx0+10,ty-12),(bx0+10,ty)],.8),
                [p.ring(x,ty+3,3,.7) for x in (bx0+20,bx0+34,bx0+46,bx0+60)],
                p.line([(bx0+4,ty+6),(bx0+78,ty+6)],.6),
                p.line([(bx0+6,by0+6),(bx0+12,by0+18),(bx0+8,by0+18),(bx0+13,ty-13)],.8),
                p.line([(bx0+74,by0+6),(bx0+68,by0+18),(bx0+72,by0+18),(bx0+67,ty-13)],.8))),CHALK,.85)
    lx,ly=bx0+104,by0+50
    c.put(c.mask(lambda p:(p.line([(lx-18,ly-26),(lx+18,ly+26)],.7),p.line([(lx+18,ly-26),(lx-18,ly+26)],.7),p.line([(lx,ly-34),(lx,ly+34)],.5))),CHALK,.85)
    for yy in (ly-26,ly+26):
        c.put(c.mask(lambda p:p.ellipse(lx,yy,18,3.6))*(1-c.mask(lambda p:p.ellipse(lx,yy,17.2,2.8))),CHALK,.85)
    c.put(c.mask(lambda p:(p.ring(bx0+30,by1-22,12,.7),p.line([(bx0+30,by1-22),(bx0+30,by1-31)],.7),p.line([(bx0+30,by1-22),(bx0+37,by1-20)],.7),p.line([(bx0+48,by1-22),(bx0+62,by1-22)],.7),p.line([(bx0+58,by1-25),(bx0+62,by1-22),(bx0+58,by1-19)],.7),p.ring(bx0+82,by1-22,14,.7),p.line([(bx0+82,by1-22),(bx0+82,by1-32)],.7))),CHALK,.85)
    obs_paint(c, (334, 204, 476, 328), patent_board_trim)


def patent_room(c,k):
    """Clerk's office, filing system and gallery in their original placement."""
    x0,x1,g=16,1008,PO_FLOOR
    k.ground=g
    wall=c.mask(box(x0,PO_CEILING,x1,WAINSCOT)); c.put(wall,SAGE)
    # A subdued plaster finish instead of repeated conspicuous brown blotches.
    c.tone(wall*(c.noise('po_in_plaster',10,7,3)-.5),.075)
    c.tone(wall*np.clip((c.y-PO_CEILING)/(WAINSCOT-PO_CEILING),0,1),-.055)
    panels(c,x0,WAINSCOT,x1,g,OAK,12,'po_wainscot')
    # The arched window is part of the wall.
    k.window(220,120,64,190,'arch',lit=0.0,frame=PAL['trim'],tag='po_in_window')
    def furniture(p):
        # Architectural mouldings and individually inset wainscot panels.
        obs_rect(p,x0,PO_CEILING,x1,PO_CEILING+14,PO_WALNUT)
        for x in range(x0+60,x1,160):
            obs_rect(p,x,PO_CEILING,x+12,PO_CEILING+22,PO_WALNUT,PO_INK,.6)
            p.line([(x+1,PO_CEILING+3),(x+1,PO_CEILING+21)],PO_HONEY,.9)
        for y,h,col in ((PO_CEILING+40,4,PO_OAK),(WAINSCOT-5,6,PO_WALNUT),(WAINSCOT+1,2,PO_HONEY),(g-7,7,PO_WALNUT)):
            obs_rect(p,x0,y,x1,y+h,col)
            p.line([(x0,y+.5),(x1,y+.5)],PO_HONEY,.65)
        for x in range(x0+7,x1-7,82):
            if x+69>x1: break
            patent_wood_frame(p,x,WAINSCOT+8,x+69,g-12,fill=(151,106,73),border=3)
        # Door opening remains dark and unobstructed, including its transom.
        obs_rect(p,32,g-112,96,g,PO_WALNUT,PO_INK,.9)
        obs_rect(p,38,g-98,90,g,(63,49,39),PO_INK,.7)
        for x in (34,92):p.line([(x,g-110),(x,g)],PO_HONEY,1.2)
        obs_rect(p,36,g-110,92,g-98,PO_HONEY,PO_INK,.6)
        obs_rect(p,39,g-108,89,g-100,(107,155,172),PO_INK,.7)
        p.line([(64,g-108),(64,g-100)],PO_IVORY,.8)
        p.line([(40,g-107),(88,g-107)],(195,221,217),.7)
        # Window moulding and wooden mullions stay on the existing window.
        cy=152
        p.line([(186,310),(186,cy)]+[(220+34*math.cos(a),cy+34*math.sin(a)) for a in np.linspace(math.pi,math.tau,35)]+[(254,310)],PO_HONEY,2.2)
        for y in (200,255):p.line([(189,y),(251,y)],(212,213,189),1.2)
        obs_rect(p,182,311,258,315,PO_HONEY,PO_INK,.7)
        patent_gallery(p)
    obs_paint(c,(x0,PO_CEILING,x1,g),furniture,preserve_alpha=True)
    # The original pendant locations stay fixed; add warm pools above the desk.
    for lx in (430,620,900):
        pendant(c,lx,PO_CEILING+14,50 if lx!=900 else 30)


# ---------------------------------------------------------------------------
# The observatory inside
# ---------------------------------------------------------------------------

OBS_W, OBS_FLOOR = 1280, 960
PLATFORM_X0, PLATFORM_X1, PLATFORM = 320, 800, 320
#: The stair up the wall: each tread's left x and its top (the room's ledges).
TREADS = tuple((x, OBS_FLOOR - 80 * (i + 1)) for i, x in enumerate((240, 480, 720, 960, 720, 480, 240)))
TREAD_W = 160
VIEWING_STAIR = ((1120, 1264, 640), (1008, 1152, 560), (928, 1072, 480), (848, 992, 400))
SLIT_X0, SLIT_X1 = 600, 690


def observatory_record(c, _k):
    gx, gy = 1198, 590
    c.put(c.mask(box(gx - 46, gy - 46, gx + 46, gy + 46)), OAK_DARK)
    c.put(c.mask(box(gx - 42, gy - 42, gx + 42, gy + 42)), (20, 22, 30))
    c.put(c.mask(lambda p: p.ellipse(gx, gy, 34)), GOLD)
    c.put(c.mask(lambda p: [p.ring(gx, gy, r, 0.5) for r in np.arange(12, 34, 2.6)]), scale(GOLD, 0.8), 0.8)
    c.put(c.mask(lambda p: p.ellipse(gx, gy, 9)), mix(GOLD, (255, 255, 230), 0.4))
    c.put(c.mask(lambda p: (p.ring(gx, gy, 4.5, 0.6), [p.line([(gx, gy), (gx + 7 * math.cos(a), gy + 7 * math.sin(a))], 0.4) for a in np.linspace(0, math.tau, 8)[:-1]])), scale(GOLD, 0.6))
    c.put(c.mask(lambda p: p.poly([(gx - 30, gy - 30), (gx - 10, gy - 34), (gx - 34, gy - 10)])), (255, 255, 255), 0.25)
    obs_paint(c, (1150, 523, 1246, 639), observatory_record_detail)


def observatory_dot(c, _k):
    dx, dy = 1158, 420
    c.put(c.mask(box(dx - 36, dy - 50, dx + 36, dy + 50)), OAK_DARK)
    c.put(c.mask(box(dx - 32, dy - 46, dx + 32, dy + 46)), (12, 12, 18))
    beams = c.mask(lambda p: [p.poly([(dx - 32 + o, dy - 46), (dx - 22 + o, dy - 46), (dx + 10 + o, dy + 46), (dx + o, dy + 46)]) for o in (-8, 12, 30)])
    c.paint(beams * c.mask(box(dx - 32, dy - 46, dx + 32, dy + 46)), c.ramp([(dy - 46, (230, 170, 120)), (dy + 46, (150, 100, 110))]), 0.3)
    c.put(c.mask(lambda p: p.ellipse(dx + 4, dy + 6, 1.4)), (150, 200, 255))
    c.light(c.mask(lambda p: p.ellipse(dx + 4, dy + 6, 4), blur=2), (150, 200, 255), 0.4)
    obs_paint(c, (1112, 366, 1205, 491), observatory_dot_detail)


def observatory_planisphere(c, _k):
    sx, sy = 120, 620
    c.put(c.mask(lambda p: p.ellipse(sx, sy, 56)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(sx, sy, 52)), NAVY)
    stars(c, sx - 50, sy - 50, sx + 50, sy + 50, 70, "planisphere", clip=c.mask(lambda p: p.ellipse(sx, sy, 50)))
    for i, (ox, oy) in enumerate(((-30, -26), (6, -34), (-12, 6), (14, 14))):
        constellation(c, i, sx + ox, sy + oy, 26, 18, GOLD, 0.5, 1.0)
    c.put(c.mask(lambda p: (p.ring(sx, sy, 40, 0.6), p.line([(sx - 52, sy), (sx + 52, sy)], 0.5))), mix(GOLD, NAVY, 0.4))
    obs_paint(c, (62, 562, 178, 698), observatory_planisphere_detail)


def observatory_bookcase(c, _k):
    g = OBS_FLOOR
    bx0, bx1, by0 = 110, 224, 760
    c.put(c.mask(box(bx0, by0, bx1, g)), OAK_DARK)
    b = Batch(c)
    for i, sy_ in enumerate(np.arange(by0 + 44, g - 4, 40)):
        b.add(scale(OAK_DARK, 0.5), 1.0, box(bx0 + 4, sy_ - 38, bx1 - 4, sy_))
        b.draw()
        books(b, c.rand("obs_books", i), bx0 + 6, bx1 - 12, sy_, 24, 36, 5, 10)
        b.add(OAK, 1.0, box(bx0, sy_, bx1, sy_ + 4))
    b.draw()
    def shelf_detail(p):
        for x in (bx0+2,bx1-2):
            p.line([(x,by0+3),(x,g-2)],(165,116,78),2.2)
        obs_rect(p,bx0-3,by0,bx1+3,by0+5,(149,106,70),OBS_INK,.8)
        for y in range(by0+44,g-4,40):
            obs_rect(p,bx0,y,bx1,y+4,(121,85,60))
            p.line([(bx0+1,y+.5),(bx1-1,y+.5)],(181,132,86),.8)
        obs_rect(p,bx0,g-7,bx1,g,(76,53,42))
    obs_paint(c,(bx0-5,by0-2,bx1+5,g),shelf_detail)


def observatory_floor_orrery(c, _k):
    g = OBS_FLOOR
    obs_paint(c, (1038, g - 116, 1202, g), lambda p: observatory_orrery(p, 1120, g - 64, g))


def observatory_room(c, k):
    """The observatory inside, at night: the dome's vault painted with a star
    map and open at the slit; the stair of treads with red observing lamps,
    the platform and the refractor; a golden record and a pale blue dot on
    the wall, an orrery, a bookcase."""
    x0, x1 = 16, OBS_W - 16
    g = OBS_FLOOR
    k.ground = g
    full = c.mask(box(0, 0, OBS_W, g))
    c.paint(full, c.ramp([(0, NIGHT), (600, (24, 30, 58)), (g, (40, 40, 60))]))
    # The vault: ribs from the slit down to the drum's ring at y 560.
    cx = (SLIT_X0 + SLIT_X1) / 2
    ring_y = 560
    # Each rib a meridian of the dome seen from under it: it leaves the slit
    # level, bulges out and comes down steep to the ring.
    ribs = []
    for a in (-1.0, -0.72, -0.45, -0.2, 0.2, 0.45, 0.72, 1.0):
        top_x = cx + math.copysign(60, a)
        bot_x = cx + a * 700
        ribs.append([(top_x + (bot_x - top_x) * math.sin(t), ring_y * (1 - math.cos(t)) ** 0.8) for t in np.linspace(0, math.pi / 2, 48)])
    c.put(c.mask(lambda p: [p.line(pts, 7) for pts in ribs]), NIGHT_RIB)
    c.put(c.mask(lambda p: [p.line([(x + 3, y) for x, y in pts], 1.2) for pts in ribs]), mix(NIGHT_RIB, (120, 140, 200), 0.25))
    # Low-contrast celestial coordinate grid and secondary rib flanges.
    # The star map remains the main decorative motif of the vault.
    rings = []
    for yy in (116,236,366,482):
        rings.append([(x, yy + 18*((x-cx)/cx)**2) for x in np.linspace(0,OBS_W,80)])
    c.put(c.mask(lambda p: [p.line(pts, .75) for pts in rings]),(55,65,99),.7)
    c.put(c.mask(lambda p: [p.line([(x-3,y) for x,y in pts],1.2) for pts in ribs]),(22,29,53),.9)
    # The star map painted on the vault: gold figures, faint.
    rng = c.rand("vault_map")
    for i in range(16):
        fx, fy = rng.uniform(60, OBS_W - 140), rng.uniform(60, ring_y - 80)
        if SLIT_X0 - 60 < fx < SLIT_X1 + 10:
            continue
        constellation(c, i, fx, fy, rng.uniform(50, 80), rng.uniform(30, 50), mix(GOLD, NIGHT, 0.35), 0.9, 1.8)
    stars(c, 20, 20, OBS_W - 20, ring_y, 220, "vault_dots", colour=mix(GOLD, (255, 255, 255), 0.4))
    # The drum's wall below the ring: boards of deep blue, the ring a brass track.
    ashlar(c, x0, ring_y, x1, g, (46, 52, 84), 14, 40, "obs_drum", 0.06)
    c.put(c.mask(box(0, ring_y - 6, OBS_W, ring_y + 6)), scale(BRASS, 0.8))
    c.put(c.mask(lambda p: [p.ellipse(x, ring_y, 3.2) for x in np.arange(20, OBS_W, 40)]), BRASS)
    c.put(c.mask(box(0, ring_y - 6, OBS_W, ring_y - 4.8)), mix(BRASS, (255, 255, 230), 0.4))
    # The ring also carries the shutter-drive rail; the lower masonry is
    # interrupted by shallow structural pilasters, not new walk lines.
    def drum_detail(p):
        obs_rect(p,0,ring_y-9,OBS_W,ring_y-6,OBS_BRASS_D)
        obs_rect(p,0,ring_y+6,OBS_W,ring_y+12,(24,31,50))
        for x in range(6,OBS_W-6,13):
            obs_rect(p,x,ring_y+8,x+7,ring_y+12,(101,89,65))
        for x in (16,224,432,640,848,1056,1264):
            l=max(16,x-5); r=min(1264,x+5)
            if r<=l: continue
            obs_rect(p,l,ring_y+13,r,g,(51,59,84))
            p.line([(l+1,ring_y+15),(l+1,g-2)],(92,98,122),1.3)
            p.line([(r-1,ring_y+15),(r-1,g-2)],(29,36,59),1)
            for y in (ring_y+25,ring_y+145,g-14):
                p.disk(((l+r)/2,y),1.4,(124,125,124),None)
        obs_rect(p,16,g-12,1264,g,(36,43,64))
        obs_rect(p,16,g-12,1264,g-10,(84,92,116))
    obs_paint(c,(0,ring_y-10,OBS_W,g),drum_detail)
    # The slit, open on the night sky, the stars and the station's pale dot.
    slit = c.mask(box(SLIT_X0, 0, SLIT_X1, 300))
    c.paint(slit, c.ramp([(0, (4, 6, 20)), (300, (20, 30, 70))]))
    stars(c, SLIT_X0, 0, SLIT_X1, 300, 70, "slit_stars", clip=slit)
    c.put(c.mask(box(cx + 14, 0, cx + 15, 300)) * slit, (220, 232, 255), 0.35)  # the tether
    c.put(c.mask(lambda p: p.ellipse(cx + 14.5, 40, 2.4)), (230, 240, 255))
    c.light(c.mask(lambda p: p.ellipse(cx + 14.5, 40, 9), blur=4), (190, 210, 255), 0.6)
    for ex, sgn in ((SLIT_X0, -1), (SLIT_X1, 1)):
        c.put(c.mask(box(ex - (14 if sgn < 0 else 0), 0, ex + (0 if sgn < 0 else 14), 306)), (64, 72, 104))
        c.put(c.mask(box(ex - (14 if sgn < 0 else 0), 0, ex - (12 if sgn < 0 else -2), 306)), (100, 110, 150))
    # Shutter racks and captive guide wheels at each edge of the slit.
    def shutter_detail(p):
        for x in (SLIT_X0-9,SLIT_X1+9):
            obs_rect(p,x-4,0,x+4,306,OBS_IRON)
            p.line([(x-2,0),(x-2,306)],OBS_STEEL,1.6)
            for y in range(6,300,13):
                obs_rect(p,x+1,y,x+4,y+6,OBS_INK)
            for y in (42,142,248):
                p.box((x,y),7,11,OBS_STEEL,OBS_INK,1,r=2)
                p.disk((x,y),3.8,OBS_BRASS,OBS_INK,.8)
                p.disk((x,y),1.5,OBS_INK,None)
        p.box((SLIT_X1+17,278),14,10,OBS_IRON,OBS_INK,1.2,r=3)
        p.disk((SLIT_X1+17,278),6,OBS_BRASS,OBS_INK,1)
        p.disk((SLIT_X1+17,278),2,OBS_INK,None)
    obs_paint(c,(SLIT_X0-18,0,SLIT_X1+36,308),shutter_detail)
    # Iron columns, connecting members and upper deck. The deck's top and
    # span are exactly the authored platform; do not shift the ledge.
    def gallery_structure(p):
        l,r=PLATFORM_X0+24,PLATFORM_X1-24
        for y in (PLATFORM+60,PLATFORM+258,PLATFORM+456):
            p.line([(l,y),(r,y+128)],(36,44,66),4)
            p.line([(r,y),(l,y+128)],(36,44,66),4)
            p.line([(l,y-1),(r,y+127)],(75,83,110),1)
            p.line([(r,y-1),(l,y+127)],(75,83,110),1)
            p.disk(((l+r)/2,y+64),3.8,OBS_IRON,OBS_INK,1)
        for x in (l,r):
            obs_rect(p,x-8,PLATFORM+10,x+8,g,OBS_IRON,OBS_INK,1)
            obs_rect(p,x-7,PLATFORM+12,x-4,g,OBS_STEEL)
            obs_rect(p,x+4,PLATFORM+12,x+7,g,(39,49,70))
            for y in range(PLATFORM+20,g-6,92):
                obs_rect(p,x-9,y,x+9,y+8,(79,89,113),OBS_INK,.7)
                p.disk((x-4,y+4),1.4,OBS_STEEL_L,None)
                p.disk((x+4,y+4),1.4,OBS_STEEL_L,None)
            obs_rect(p,x-15,g-8,x+15,g,(70,78,97),OBS_INK,1)
        observatory_platform_detail(p,PLATFORM_X0,PLATFORM_X1,PLATFORM,12,True)
    obs_paint(c,(PLATFORM_X0-3,PLATFORM-38,PLATFORM_X1+3,g),gallery_structure)
    obs_paint(c,(445,34,710,PLATFORM+1),observatory_mount)
    # The seven spiral treads and east viewing balcony. Keep every top
    # at the existing walk line; bracket and fascia detail stays below it.
    def stairs(p):
        for i,(tx,ty) in enumerate(TREADS):
            observatory_brackets(p,tx,tx+TREAD_W,ty,7)
            observatory_platform_detail(p,tx,tx+TREAD_W,ty,7)
            # A warm oak tread strip distinguishes the older spiral from
            # the metal viewing stair. The exact top line is still legible.
            obs_rect(p,tx+1,ty+1.7,tx+TREAD_W-1,ty+4.5,(139,101,68))
            if i%2==0:
                lx=tx+TREAD_W/2
                p.box((lx,ty+11),7,4,OBS_INK,None,r=2)
                p.oval((lx,ty+14),4,2.5,(211,72,56),OBS_INK,.6)
                p.line([(lx-2,ty+13),(lx+2,ty+13)],(255,156,103),.9)
        for left,right,top in VIEWING_STAIR:
            observatory_brackets(p,left,right,top,10)
            observatory_platform_detail(p,left,right,top,10)
            end=min(right-12,1224)
            p.line([(left+12,top-24),(end,top-24)],OBS_BRASS_D,2.8)
            p.line([(left+12,top-24.5),(end,top-24.5)],OBS_GOLD,.9)
            for x in range(left+12,end,24):
                p.line([(x,top-23),(x,top-2)],OBS_BRASS,1.6)
            p.box((left+12,top+14),5,3,OBS_INK,None,r=1)
            p.oval((left+12,top+14),2.5,1.6,RED_LAMP,None)
    obs_paint(c,(224,368,1270,924),stairs)
    for i,(tx,ty) in enumerate(TREADS):
        if i%2==0:
            lx=tx+TREAD_W/2
            c.light(c.mask(lambda p: p.ellipse(lx,ty+25,36,19),blur=12),RED_LAMP,.15)
    # The door out (its zone x 40..88): a frame of brass rivets.
    c.put(c.mask(box(32, g - 110, 96, g)), (64, 70, 96))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.6) for x in (36, 92) for y in np.arange(g - 104, g, 12)]), BRASS)


# ---------------------------------------------------------------------------
# Tezla Laboratories inside
# ---------------------------------------------------------------------------

LAB_W, LAB_FLOOR, LAB_CEILING = 1280, 512, 32
LAB_CRATE = (192, 304, 432)
LAB_GANTRY_WEST = (320, 560, 352)
LAB_GANTRY_EAST = (720, 960, 288)
LAB_SERVICE_DECKS = ((576, 704, 320), (976, 1056, 352), (1088, 1168, 416))
LAB_BENCH = (992, 1168, 464)
COIL_WEST_X, COIL_EAST_X, TOROID_Y = 440, 840, 150
BRICK = (150, 82, 62)
IRON = (58, 62, 72)
IRON_DARK = (37, 40, 49)
IRON_LIGHT = (120, 128, 142)
COPPER_WIRE = (196, 118, 64)
ARC = (196, 220, 255)
ARC_CORE = (250, 252, 255)


def bolt_points(rng, a, b, n=14, jag=14.0):
    """A jagged path from `a` to `b`: lightning, frozen."""
    pts = [a]
    for i in range(1, n):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        off = rng.uniform(-jag, jag) * math.sin(math.pi * t)
        pts.append((x + nx * off, y + ny * off))
    pts.append(b)
    return pts


def arc(c, pts, width=2.2, glow=1.0):
    """Lightning along `pts`: a white core, a blue sheath, a glow."""
    c.light(c.mask(lambda p: p.line(pts, width * 7), blur=6), ARC, 0.45 * glow)
    c.put(c.mask(lambda p: p.line(pts, width * 2.2)), ARC, 0.9)
    c.put(c.mask(lambda p: p.line(pts, width)), ARC_CORE)


def tesla_coil(c, x, base_y, top_y, r_toroid=46.0, tag="coil"):
    """A cylindrical secondary winding, ceramic insulators and a spun-metal
    toroidal terminal. The terminal uses an oblique top view and a dark bore;
    the column and base terminate exactly at their existing mounting points.
    """
    def rect(a, b, d, e, col):
        c.put(c.mask(box(a,b,d,e)),col)

    def ell(cx,cy,rx,ry,col):
        c.put(c.mask(lambda p:p.ellipse(cx,cy,rx,ry)),col)

    short = base_y-top_y < 180
    hbase = 24 if short else 44
    half = 35 if short else 40
    width = 10.5 if short else 19.5
    ink = (34,39,47)
    metal = (142,155,165)
    bright = (221,229,232)
    bronze = (209,135,71)
    # Cast base: bevel, recessed transformer cabinet and bolted flanges.
    rect(x-half,base_y-8,x+half,base_y,ink)
    rect(x-half,base_y-10,x+half,base_y-7,metal)
    rect(x-half+3,base_y-hbase+8,x+half-3,base_y-10,(64,79,91))
    rect(x-half+4,base_y-hbase+8,x+half-4,base_y-hbase+10,metal)
    rect(x-half+8,base_y-hbase+12,x+half-8,base_y-13,ink)
    rect(x-half+10,base_y-hbase+14,x+half-10,base_y-15,(49,65,77))
    if not short:
        c.put(c.mask(lambda p:[p.rect(x+dx,base_y-29,x+dx+2,base_y-19) for dx in range(-22,24,5)]),(123,139,150))
        ell(x+28,base_y-18,2.2,2.2,(236,189,92))
    c.put(c.mask(lambda p:[p.ellipse(x+dx,base_y-4,1.5) for dx in (-half+6,half-6)]),bright)
    ell(x,base_y-hbase+8,width+9,5,ink)
    ell(x,base_y-hbase+5,width+9,4,metal)
    col0, col1 = top_y+12, base_y-hbase+2
    # Porcelain end collars with overlapping skirts. Keep the winding below
    # the top terminal and make the full copper cylinder visibly round.
    rect(x-width,col0,x+width,col1,(91,51,34))
    coil=c.mask(box(x-width,col0+9,x+width,col1-9))
    c.put(coil,(139,79,43))
    turns=c.mask(lambda p:[p.rect(x-width,y,x+width,y+1.25) for y in np.arange(col0+10,col1-9,2.4)])
    c.put(turns*coil,bronze)
    u=np.clip((c.x-x)/width,-1,1)
    c.tone(coil, -.25)
    c.light(coil*np.exp(-((u+.40)/.48)**2),(255,197,119),.32)
    c.tone(coil*np.clip(u,0,1),-.40)
    for y in (col0+1,col0+7,col1-8,col1-2):
        ell(x,y,width+3.2,3.5,ink)
        ell(x,y-1,width+2.5,2.8,(213,208,190))
        ell(x,y-1.6,width+1.5,1.1,(245,237,214))
    rect(x-4,top_y+3,x+4,col0+2,metal)
    # The near side of a toroid hides the lower portion of its inner bore.
    # Smooth cylinder-like shading plus separate rear / front lip highlights.
    r=r_toroid; ry=r*.32
    outer=c.mask(lambda p:p.ellipse(x,top_y,r,ry))
    c.put(outer,(115,130,147))
    v=np.clip((c.y-top_y)/ry,-1,1)
    c.light(outer*np.exp(-((v+.48)/.28)**2),(255,255,255),.69)
    c.tone(outer*np.exp(-((v-.50)/.30)**2),-.32)
    c.light(outer*np.exp(-((v-.05)/.19)**2),(189,218,242),.27)
    ell(x,top_y-3.0,r*.58,ry*.36,(62,75,91))
    ell(x,top_y-4.0,r*.51,ry*.25,(111,130,151))
    # Small connecting post inside the terminal; no unsupported floating ring.
    ell(x,top_y-2.7,5.5,2.1,(180,191,203))
    c.light(outer*c.mask(lambda p:p.ellipse(x-r*.40,top_y-ry*.58,r*.19,ry*.13),blur=1.0),bright,.8)

    # The existing winding and polished terminal establish the outer bounds.
    # Draw the primary circuit in a local raster: no full-room masks per turn.
    def finish(p):
        lo = col1 - (16 if short else 44)
        hi = col1 - 4
        rr = min(half-4, width + (6 if short else 12))
        copper_dark = (99, 54, 33)
        copper_mid = (179, 94, 47)
        copper_light = (243, 170, 95)
        porcelain = (226, 218, 190)
        # Ceramic supports hold a separate primary winding around the foot
        # of the long secondary. Front-facing views, not a projected block.
        for side in (-1, 1):
            sx = x + side * (rr-4)
            obs_rect(p,sx-3.2,lo+2,sx+3.2,col1+7,porcelain,ink,.8)
            for yy in np.arange(lo+5,col1+4,5):
                p.oval((sx,yy),4.2,1.9,(199,193,176),ink,.65)
                p.line([(sx-2.5,yy-.8),(sx+1.5,yy-.8)],(245,239,216),.7)
        # Draw the wire with a visible pitch and elliptical front turn.
        # Small gaps expose the insulated coil form rather than a solid band.
        n = 3 if short else 7
        for j in range(n):
            y = lo + (hi-lo)*j/max(1,n-1)
            rad = rr*(.93+.07*j/max(1,n-1))
            pts = [(x+rad*math.cos(a),y+2.6*math.sin(a)) for a in np.linspace(0,math.pi,32)]
            p.line(pts,copper_dark,4.2 if not short else 3.0)
            p.line([(u,v-.75) for u,v in pts],copper_mid,2.7 if not short else 1.8)
            p.line([(u,v-1.25) for u,v in pts],copper_light,.8)
        # Bus bar to a ceramic feed-through on the transformer cabinet.
        p.line([(x+rr-1,hi+1),(x+rr-1,base_y-hbase+12),
                (x+half-9,base_y-hbase+15)],copper_dark,3.6)
        p.line([(x+rr-1,hi+1),(x+rr-1,base_y-hbase+12),
                (x+half-9,base_y-hbase+15)],copper_light,1.35)
        if not short:
            # Recessed analog instrument, with separate ON and fault lamps.
            p.box((x-21,base_y-23),8,10,(48,62,75),ink,1,r=1.7)
            p.oval((x-21,base_y-25),5.8,5.3,(233,225,193),ink,.8)
            for a in np.linspace(math.pi*1.08,math.pi*1.92,5):
                p.line([(x-21+3.5*math.cos(a),base_y-25+3.5*math.sin(a)),
                        (x-21+4.4*math.cos(a),base_y-25+4.4*math.sin(a))],ink,.6)
            p.line([(x-21,base_y-24),(x-18,base_y-28)],(166,57,43),.85)
            p.disk((x-21,base_y-24),.8,ink,None)
            p.disk((x+27,base_y-27),2.0,(220,89,62),ink,.65)
            p.disk((x+27,base_y-19),2.0,(122,206,143),ink,.65)
            obs_text(p,'HV',x,base_y-39,5,(220,225,215),center=True)
        # Rolled seams and small specular strips follow the terminal's own form.
        p.line([(x+r*.87*math.cos(a),top_y+ry*.72*math.sin(a))
                for a in np.linspace(.15,math.pi-.15,48)],(70,86,102),1.05)
        p.line([(x+r*.90*math.cos(a),top_y+ry*.77*math.sin(a))
                for a in np.linspace(math.pi*1.12,math.pi*1.88,48)],(240,246,247),.85)
        # A smooth metallic stem at the top, anchored on the porcelain collar.
        p.line([(x-2,top_y+ry*.70),(x-2,col0+1)],(215,220,224),1.3)
    obs_paint(c, (max(int(c.o[0]),int(x-max(half,r)-2)),
                  max(int(c.o[1]),int(top_y-ry-1)),
                  min(int(c.o[0]+c.W/c.k),int(x+max(half,r)+3)),
                  min(int(c.o[1]+c.H/c.k),int(base_y))), finish)


def lab_room(c, k):
    """Tezla Laboratories' structural shell and fixed gravity conduit."""
    x0, x1 = 16, LAB_W - 16
    g = LAB_FLOOR
    k.ground = g
    ashlar(c, x0, LAB_CEILING, x1, g, BRICK, 6, 14, "lab_brick", 0.12)
    c.tone(c.mask(box(x0, LAB_CEILING, x1, g)), -0.25)
    # Tall windows, night outside, between iron pilasters.
    # Between the pilasters (every 170 from x 126).
    for wx in (381, 721):
        k.window(wx, 70, 70, 190, "arch", lit=0.0, frame=IRON_LIGHT, tag=("lab_window", wx))
    b = Batch(c)
    for px in np.arange(x0 + 110, x1, 170):
        b.add(IRON, 1.0, box(px - 6, LAB_CEILING, px + 6, g))
        b.add(IRON_LIGHT, 1.0, box(px - 6, LAB_CEILING, px - 4, g))
    # Roof trusses.
    b.add(IRON, 1.0, box(x0, LAB_CEILING, x1, LAB_CEILING + 10))
    for tx in np.arange(x0, x1, 85):
        b.add(IRON, 1.0, lambda p, tx=tx: p.line([(tx, LAB_CEILING + 10), (tx + 42, LAB_CEILING + 38), (tx + 85, LAB_CEILING + 10)], 2.2))
    b.add(IRON, 1.0, box(x0, LAB_CEILING + 36, x1, LAB_CEILING + 40))
    b.draw()
    # Floor plates.
    c.put(c.mask(box(x0, g - 6, x1, g)), (70, 72, 80))
    # Fixed architectural shell. Machinery, access gantries and furnishings
    # are authored and placed independently in eureka_lab_equipment.py.
    c.put(c.mask(lambda p:[p.rect(x,g-6,x+1,g) for x in range(x0+32,x1,64)]),IRON_DARK)
    c.put(c.mask(box(x0,g-6,x1,g-5)),IRON_LIGHT,.55)
    # More substantial pilaster flanges and riveted truss joints.
    b=Batch(c)
    for px in np.arange(x0+110,x1,170):
        b.add(IRON_DARK,1.,box(px+4,LAB_CEILING,px+7,g))
        b.add(IRON_LIGHT,.7,box(px-6,LAB_CEILING,px-4,g))
        for yy in range(92,g-12,48):
            b.add(IRON_DARK,1.,lambda p,px=px,yy=yy:p.ellipse(px,yy,2.3))
            b.add(IRON_LIGHT,1.,lambda p,px=px,yy=yy:p.ellipse(px-.5,yy-.5,1.15))
    b.draw()
    c.put(c.mask(lambda p:[p.rect(x-4,LAB_CEILING+35,x+4,LAB_CEILING+43) for x in range(x0+42,x1,85)]),IRON_LIGHT)
    # Paint the door surround at the actual exit position; the door's runtime
    # loading-zone entity remains separate.
    c.put(c.mask(box(29,g-106,100,g)),IRON_DARK)
    c.put(c.mask(box(34,g-101,95,g)),IRON_LIGHT)
    c.put(c.mask(box(40,g-96,89,g)),(47,58,69))
    c.put(c.mask(lambda p:[p.rect(40,y,89,y+2) for y in range(g-80,g,20)]),(67,77,86))
    # The conduit links the switches. Each arrow points across the room.
    c.put(c.mask(box(1227, LAB_CEILING + 12, 1239, g - 12)), IRON)
    c.put(c.mask(box(1229, LAB_CEILING + 12, 1232, g - 12)), BRASS)
    c.put(c.mask(lambda p: [p.rect(1224, y, 1242, y + 5) for y in range(94, g - 48, 52)]), IRON_LIGHT)
    for base, direction in ((g, -1), (LAB_CEILING, 1)):
        lo, hi = sorted((base, base + direction * 74))
        c.put(c.mask(box(1182, lo, 1248, hi)), IRON)
        c.put(c.mask(box(1187, lo + 4, 1243, hi - 4)), IRON_DARK)
        c.put(c.mask(lambda p: (
            p.rect(1201, min(base + direction * 43, base + direction * 59),
                   1207, max(base + direction * 43, base + direction * 59)),
            p.poly([(1194, base + direction * 54), (1214, base + direction * 54),
                    (1204, base + direction * 65)]),
        )), GOLD)

    obs_paint(c,(x0,LAB_CEILING,x1,g),lab_architecture_finish,preserve_alpha=True)


def lab_architecture_finish(p):
    """Fixed wall fixtures only; all thirteen equipment props remain separate."""
    ink=(39,45,53); iron=(65,77,87); alloy=(145,157,165)
    # Each existing truss joint has a gusset plate and fasteners. The roof
    # beam stays at its original height; no new collision implied.
    for x in range(58,LAB_W-20,85):
        y=LAB_CEILING+37
        p.poly([(x-8,y-6),(x+8,y-6),(x+5,y+4),(x-5,y+4)],iron,ink,.8)
        for xx in (x-4,x+4): p.disk((xx,y-1),1.2,alloy,ink,.55)
    # Pendant cage lights between the window bays. Dark cords and conical
    # shades are kept high on the background, clear of the gantries.
    for x in (220,558,947):
        y=LAB_CEILING+71
        p.line([(x,LAB_CEILING+40),(x,y-14)],ink,2.8)
        p.box((x,y-14),5,3,iron,ink,.7,r=1)
        p.poly([(x-6,y-12),(x+6,y-12),(x+15,y),(x-15,y)],iron,ink,1)
        p.line([(x-12,y-1),(x+12,y-1)],alloy,1.4)
        p.oval((x,y+2),10,4.5,(220,207,153),ink,.8)
        for dx in (-7,0,7): p.line([(x+dx,y),(x+dx*.7,y+6)],iron,.8)
    # Recessed arch surrounds and narrow metal mullions, with a sill that
    # reads as trim rather than a walkable ledge.
    for x in (381,721):
        cx=x; top=70; w=70; h=190
        a=[(cx-35*math.cos(t),top+35-35*math.sin(t)) for t in np.linspace(0,math.pi,50)]
        p.line([(cx-37,top+h),*[(cx+(u-cx)*1.06,v-1) for u,v in a],(cx+37,top+h)],(74,56,53),3)
        p.line([(cx-35,top+h),*a,(cx+35,top+h)],(156,164,166),1.3)
        for yy in (top+75,top+128):
            p.line([(cx-33,yy),(cx+33,yy)],(64,85,101),1.7)
            p.line([(cx-33,yy-1),(cx+33,yy-1)],(158,187,196),.6)
        p.line([(cx,top+2),(cx,top+h-2)],(71,91,105),1.9)
        p.line([(cx-38,top+h),(cx+38,top+h)],alloy,2.4)
    # Fixed three-phase service feed and breaker face, behind the transfer
    # gantry. It belongs to the building, unlike the test-bench instruments.
    # Conduit is drawn against the brick, with no cast shadows.
    for dx in (-9,0,9):
        x=614+dx
        p.line([(x,LAB_CEILING+42),(x,230)],(77,72,65),2.4)
        p.line([(x-.6,LAB_CEILING+42),(x-.6,230)],(155,139,107),.65)
        for y in (92,190,212):
            p.box((x,y),2.8,1.4,iron,ink,.5,r=.35)
    p.box((614,268),28,37,(63,74,77),ink,1.5,r=2)
    p.box((614,267),24,32,(81,94,96),ink,.8,r=1)
    obs_text(p,'AC MAINS',614,239,5.5,(211,211,188),center=True)
    for x in (600,614,628):
        p.box((x,256),4.8,8,(44,53,57),ink,.7,r=.6)
        p.box((x,254),2.8,3.2,(172,161,125),ink,.6,r=.7)
        p.disk((x,270),1.7,(107,165,126),ink,.5)
    for y in (282,285,288):
        p.line([(598,y),(630,y)],(46,56,59),1.15)
    for x in (590,638):
        for y in (235,301): p.disk((x,y),1.25,alloy,ink,.5)
    # Slender wall-mounted supports behind existing engine-rendered ledges.
    # Their upper ends match the exact map surfaces; the treads are not baked.
    for a,b,y in (LAB_GANTRY_WEST,LAB_GANTRY_EAST,*LAB_SERVICE_DECKS):
        for x in (a+12,b-15):
            obs_rect(p,x-3,y+1,x+3,y+34,iron,ink,.8)
            p.poly([(x,y+2),(x+17,y+2),(x,y+24)],iron,ink,.85)
            p.line([(x+3,y+4),(x+12,y+4)],alloy,1)
            p.disk((x,y+30),1.2,alloy,ink,.5)
    # Narrow floor flashing, bolted to the brick, and instrument conduit.
    obs_rect(p,18,LAB_FLOOR-12,LAB_W-18,LAB_FLOOR-6,(60,65,69),ink,.6)
    for x in range(27,LAB_W-18,32): p.disk((x,LAB_FLOOR-9),1.1,alloy,None)
    # Frame the anti-gravity switch boxes without changing the arrows.
    for yy in (LAB_CEILING+4,LAB_FLOOR-70):
        for xx in (1187,1243):
            p.disk((xx,yy+3),2,alloy,ink,.7)
            p.disk((xx,yy+61),2,alloy,ink,.7)


# ---------------------------------------------------------------------------
# The Test Range, out of town west of the gate court
# ---------------------------------------------------------------------------

RANGE_W, RANGE_FLOOR = 2816, 704
GANTRY = ((680, 820, 624), (760, 900, 544), (680, 820, 464), (760, 900, 384))
ROCKET_X = 960
BUNKER = (1696, 1968, 576)
BUNKER_STEPS = ((1568, 1680), (1984, 2096))
TOWER = ((2280, 2400, 560), (2320, 2440, 416))
#: The hoop of the windsock on the roof of the cab: its top.
SOCK = (TOWER[1][1] - 20, TOWER[1][2] - 130)
CONCRETE = (176, 172, 160)
HAZARD = (236, 190, 40)
WHITE = (240, 240, 236)
RED = (200, 50, 40)


def hazard_band(c, x0, y0, x1, y1):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, HAZARD)
    stripes = (((c.x + c.y) // 8) % 2).astype(np.float32)
    c.put(m * stripes, (30, 30, 30))


# Test-range materials. Keep the artwork orthographic and reserve bright
# colours for hardware that moves, hazard markings, and access platforms.
RANGE_INK = (38, 44, 49)
RANGE_STEEL = (82, 98, 108)
RANGE_ALLOY = (164, 180, 187)
RANGE_ENAMEL = (182, 61, 47)
RANGE_RUST = (115, 55, 47)
RANGE_TEAL = (49, 104, 111)
RANGE_CREAM = (237, 233, 215)
RANGE_GLASS = (72, 118, 145)


def range_rect(c, x0, y0, x1, y1, col):
    c.put(c.mask(box(x0, y0, x1, y1)), col)


def range_shape(c, pts, col):
    c.put(c.mask(lambda p: p.poly(pts)), col)


def range_stroke(c, pts, width, col):
    c.put(c.mask(lambda p: p.line(pts, width)), col)


def range_rivets(c, pts, radius=1.7):
    c.put(c.mask(lambda p: [p.ellipse(x,y,radius) for x,y in pts]), RANGE_INK)
    c.put(c.mask(lambda p: [p.ellipse(x-.35,y-.35,radius*.53) for x,y in pts]), RANGE_ALLOY)


def range_deck(c, left, right, y, depth=8, *, rail=True):
    """Back rail and structural slab; the tread starts at the LDtk walk y."""
    if rail:
        c.put(c.mask(lambda p: (p.line([(left+4,y-28),(right-4,y-28)],2.6),
                                p.line([(left+4,y-15),(right-4,y-15)],1.5),
                                [p.line([(x,y-28),(x,y)],2.6) for x in np.linspace(left+4,right-4,max(3,int((right-left)/32)+1))])), RANGE_STEEL)
        range_stroke(c, [(left+4,y-29),(right-4,y-29)], 1, RANGE_ALLOY)
    range_rect(c,left,y,right,y+depth,RANGE_INK)
    range_rect(c,left,y,right,y+2,RANGE_ALLOY)
    range_rect(c,left+1,y+3,right-1,y+depth-1,RANGE_STEEL)
    range_rivets(c,[(x,y+depth*.64) for x in range(left+7,right-3,16)],1.0)
    for x in (left,right-13):
        hazard_band(c,x,y+3,x+13,y+depth-1)


def range_rocket(c, k):
    """Probably Fine III, its service umbilical and the original four ledges."""
    from ...core.curves import bezier
    from .math_town_interiors import letters

    g, rx = RANGE_FLOOR, ROCKET_X
    # Reinforced concrete foundation and a recessed flame trench.
    range_rect(c,860,g-24,1080,g,CONCRETE)
    range_rect(c,860,g-24,1080,g-20,RANGE_ALLOY)
    hazard_band(c,860,g-24,1080,g-20)
    range_rect(c,860,g-3,1080,g,(121,119,109))
    range_rect(c,925,g-19,995,g-3,RANGE_INK)
    c.put(c.mask(lambda p: [p.rect(x,g-19,x+4,g-3) for x in range(930,994,9)]),(112,111,101))
    c.put(c.mask(lambda p: [p.line([(x,g-18),(x,g-4)],1.0) for x in (876,906,1014,1044,1064)]),(123,122,115))
    # Open lattice. The railings are behind the walked-on steel deck, not
    # solid geometry. Gussets are located at each truss intersection.
    gx0,gx1=687,893
    ys=[300,352,404,456,508,560,612,664,g-4]
    c.put(c.mask(lambda p: [p.line([(gx0,y),(gx1,yy)],5.5) for y,yy in zip(ys,ys[1:])]+[p.line([(gx1,y),(gx0,yy)],5.5) for y,yy in zip(ys,ys[1:])]),RANGE_RUST)
    c.put(c.mask(lambda p: [p.line([(gx0,y-1),(gx1,yy-1)],2.1) for y,yy in zip(ys,ys[1:])]+[p.line([(gx1,y-1),(gx0,yy-1)],2.1) for y,yy in zip(ys,ys[1:])]),RANGE_ENAMEL)
    for x in (gx0,gx1):
        range_rect(c,x-4,300,x+4,g,RANGE_INK)
        range_rect(c,x-3,300,x+3,g,RANGE_ENAMEL)
        range_rect(c,x-3,300,x-1,g,(220,115,86))
    c.put(c.mask(lambda p: [p.rect(gx0-2,y-3,gx1+2,y+3) for y in ys]),RANGE_RUST)
    c.put(c.mask(lambda p: [p.rect(gx0,y-3,gx1,y-1) for y in ys]),(214,105,83))
    range_rivets(c,[(x,y) for x in (gx0,gx1) for y in ys],2.2)
    # Ladder with a safety cage indicated by narrow hoop sides; keep it in
    # the background and the alternating platforms exactly as authored.
    for x in (788,805):
        range_rect(c,x,305,x+2,g,RANGE_STEEL)
    c.put(c.mask(lambda p:[p.rect(788,y,807,y+2) for y in range(312,g-4,13)]),RANGE_ALLOY)
    for x0,x1,y in GANTRY:
        range_stroke(c,[(x0+10,y+7),(x0+30,y+29),(x0+30,y+7)],3,RANGE_STEEL)
        range_stroke(c,[(x1-10,y+7),(x1-30,y+29),(x1-30,y+7)],3,RANGE_STEEL)
        range_deck(c,x0,x1,y)
    # Retractable service arm, hinge and a corrugated hose to the fuselage.
    range_rect(c,900,380,934,386,RANGE_STEEL)
    range_rect(c,900,380,934,382,RANGE_ALLOY)
    range_stroke(c,[(890,399),(916,386)],4,RANGE_STEEL)
    range_stroke(c,bezier((896,300),(910,300),(908,314),(932,314),n=22),4,RANGE_INK)
    range_stroke(c,bezier((896,300),(910,300),(908,314),(932,314),n=22),1.2,RANGE_ALLOY)
    # Smooth ogive, tapered tail, and curved fin silhouettes. Each is a
    # planar side-view shape rather than an extra pseudo-3D side plane.
    nose_l=bezier((rx,150),(rx-6,177),(rx-32,202),(rx-34,242),n=30)
    nose_r=[(2*rx-x,y) for x,y in reversed(nose_l)]
    left=rx-34; right=rx+34
    shell=nose_l+[(left,580)]+bezier((left,580),(left,615),(rx-24,642),(rx-21,655),n=18)[1:]+[(rx+21,655)]+bezier((rx+21,655),(rx+24,642),(right,615),(right,580),n=18)[1:]+[(right,242)]+nose_r[1:]
    for sign in (-1,1):
        fin=[(rx+sign*29,531)]+bezier((rx+sign*29,531),(rx+sign*36,568),(rx+sign*47,622),(rx+sign*56,664),n=24)[1:]+[(rx+sign*34,650),(rx+sign*19,621)]
        range_shape(c,fin,RANGE_INK)
        c.put(c.mask(lambda p: p.poly(fin))* (np.abs(c.x-rx)<54) * (c.y<662),RANGE_ENAMEL)
        range_stroke(c,[(rx+sign*32,568),(rx+sign*47,638)],2,(218,111,80))
    # Engine bell: a narrowed throat, a flared skirt and a heat-stained rim.
    range_shape(c,[(rx-18,651),(rx+18,651),(rx+23,666),(rx+26,682),(rx-26,682),(rx-23,666)],RANGE_INK)
    range_shape(c,[(rx-16,653),(rx+16,653),(rx+21,675),(rx-21,675)],RANGE_STEEL)
    for dx in (-12,-4,4,12):
        range_stroke(c,[(rx+dx,656),(rx+dx*1.43,676)],2,RANGE_ALLOY)
    range_rect(c,rx-25,676,rx+25,682,(76,63,60))
    # Red nose cone and ivory body. Light falloff is on the curved material.
    m=c.mask(lambda p:p.poly(shell))
    c.put(m,RANGE_INK)
    inset=m*c.mask(lambda p:p.poly([(x*.975+rx*.025,y*.995+2.5) for x,y in shell]))
    c.put(inset,RANGE_CREAM)
    c.tone(inset*np.clip((c.x-rx)/34,-1,1),-.19)
    c.put(inset*(c.y<242),RANGE_ENAMEL)
    c.light(inset*(c.y<240)*np.exp(-((c.x-(rx-13))/13)**2),(255,186,148),.24)
    # Painted trim and circumferential seams with small fasteners.
    c.put(inset*c.mask(lambda p: [p.rect(left,y,right,y+4) for y in (242,331,465,565,644)]),RANGE_STEEL)
    c.put(inset*c.mask(lambda p: [p.rect(left,y,right,y+1) for y in (246,335,469,569)]),RANGE_ALLOY)
    c.put(inset*c.mask(box(left,475,right,493)),RANGE_TEAL)
    c.put(inset*c.mask(box(left,490,right,492)),(215,193,135))
    # Recessed observation port and its bolted flange.
    c.put(c.mask(lambda p:p.ellipse(rx,274,15)),RANGE_INK)
    c.put(c.mask(lambda p:p.ellipse(rx,274,12.5)),RANGE_ALLOY)
    c.put(c.mask(lambda p:p.ellipse(rx,274,10)),(35,63,82))
    c.put(c.mask(lambda p:p.ellipse(rx-3,271,5,3)),(116,175,196))
    range_rivets(c,[(rx+13.2*math.cos(a),274+13.2*math.sin(a)) for a in np.linspace(0,math.tau,8,endpoint=False)],1.0)
    # Small vertical identity plate, no duplicate of the level's full sign.
    letters(c,"PF",rx,365,17,RANGE_TEAL,width=1.25,centre=True)
    letters(c,"III",rx,390,15,RANGE_TEAL,width=1.1,centre=True)
    range_rect(c,rx-23,425,rx+23,452,RANGE_INK)
    range_rect(c,rx-21,427,rx+21,450,(205,213,204))
    letters(c,"ACCESS",rx,433,6,RANGE_INK,width=.9,centre=True)
    range_rivets(c,[(rx+dx,y) for dx in (-21,21) for y in (427,450)],1.25)
    # Fuel coupling at the end of the service arm.
    range_rect(c,left-3,307,left+4,321,RANGE_STEEL)
    range_rect(c,left-4,310,left+2,318,RANGE_ALLOY)
    # Side seams and recessed inspection plugs, attached to the shell.
    range_stroke(c,[(left+7,345),(left+7,415)],.8,(166,165,151))
    range_stroke(c,[(right-8,500),(right-8,553)],.8,(139,149,149))
    range_rivets(c,[(rx+dx,y) for dx in (-25,25) for y in (245,333,467,567,642)],1.0)


def range_bunker(c,k):
    """Walk-through shelter; its roof and both step surfaces are unchanged."""
    from .math_town_interiors import letters
    g=RANGE_FLOOR; x0,x1,top=BUNKER; soffit=top+32
    # Dark recessed back wall (not a physical obstruction) and cast-in piers.
    range_rect(c,x0,soffit,x1,g,(65,73,73))
    range_rect(c,x0,soffit,x1,soffit+10,(43,49,51))
    range_rect(c,x0,g-9,x1,g,(108,109,99))
    c.put(c.mask(lambda p:[p.rect(x,soffit+12,x+1,g-9) for x in range(x0+30,x1,43)]),(78,85,82))
    for x in (x0+20,x1-20):
        range_rect(c,x-8,soffit,x+8,g,(104,109,106))
        range_rect(c,x-8,soffit,x-5,g,(155,157,147))
        range_rect(c,x+5,soffit,x+8,g,(51,57,59))
        range_rect(c,x-9,soffit+12,x+9,soffit+24,RANGE_INK)
        range_rect(c,x-6,soffit+14,x+6,soffit+21,(247,221,165))
        c.light(c.mask(lambda p:p.ellipse(x,soffit+22,28,25),blur=9)*c.mask(box(x0,soffit,x1,g)),(242,205,126),.22)
    # Rear-wall vent grilles and conduit, kept clear of the passage.
    range_stroke(c,[(x0+34,soffit+13),(x1-34,soffit+13)],3,RANGE_STEEL)
    for cx in (x0+65,x1-65):
        range_rect(c,cx-20,soffit+26,cx+20,soffit+45,RANGE_INK)
        range_rect(c,cx-18,soffit+28,cx+18,soffit+43,RANGE_STEEL)
        c.put(c.mask(lambda p:[p.rect(cx-16,y,cx+16,y+1.5) for y in range(soffit+30,soffit+43,4)]),RANGE_INK)
        range_rivets(c,[(cx-17,soffit+29),(cx+17,soffit+42)],.8)
    cx=(x0+x1)//2
    range_rect(c,cx-32,g-46,cx+32,g-22,(47,55,55))
    range_rect(c,cx-30,g-44,cx+30,g-24,(178,181,156))
    letters(c,"SHELTER",cx,g-42,7,RANGE_INK,centre=True)
    range_stroke(c,[(cx-22,g-29),(cx+22,g-29)],1.6,RANGE_INK)
    for s in (-1,1):
        range_stroke(c,[(cx+s*15,g-34),(cx+s*22,g-29),(cx+s*15,g-25)],1.6,RANGE_INK)
    # Reinforced slab, with the upper horizontal face at the solid walk line.
    m=c.mask(box(x0,top,x1,soffit)); c.put(m,CONCRETE)
    c.tone(m*(c.noise('shelter_cast_concrete',12,3,2)-.5),.15)
    range_rect(c,x0,top,x1,top+4,(224,219,200))
    range_rect(c,x0+2,top+7,x1-2,top+9,(126,125,115))
    range_rect(c,x0+5,top+11,x1-5,soffit-9,(107,111,105))
    range_rivets(c,[(x,top+17) for x in range(x0+15,x1-10,24)],1.8)
    hazard_band(c,x0,soffit-8,x1,soffit)
    for left,right in BUNKER_STEPS:
        for x in (left+12,right-22):
            range_rect(c,x,g-54,x+10,g,RANGE_INK)
            range_rect(c,x+1,g-53,x+4,g,RANGE_ALLOY)
            range_rect(c,x-3,g-3,x+13,g,RANGE_STEEL)
        range_stroke(c,[(left+17,g-53),(right-17,g-7)],3,RANGE_STEEL)
        range_stroke(c,[(right-17,g-53),(left+17,g-7)],3,RANGE_STEEL)
        range_deck(c,left,right,g-64,12,rail=False)
        hazard_band(c,left,g-57,right,g-52)


def range_warning_post(c,x):
    g=RANGE_FLOOR
    range_rect(c,x-2,g-50,x+2,g,RANGE_INK)
    range_rect(c,x-1.5,g-49,x-.4,g-1,RANGE_ALLOY)
    # Keep the original triangular sign outline, with a proper inset face.
    pts=[(x-14,g-64),(x+14,g-64),(x,g-40)]
    range_shape(c,pts,RANGE_INK)
    range_shape(c,[(x-11.5,g-62),(x+11.5,g-62),(x,g-43)],HAZARD)
    range_rect(c,x-1.1,g-59,x+1.1,g-51,RANGE_INK)
    c.put(c.mask(lambda p:p.ellipse(x,g-47,1.3)),RANGE_INK)
    range_rivets(c,[(x,g-62.4)],.65)


def range_crater(c,x,r):
    """Shattered raised rim, with its hollow at the existing ground line.

    Only the exposed earth above the floor is drawn, not a shadow or a
    subterranean hole that would imply collision geometry we do not have.
    """
    g=RANGE_FLOOR
    # Retain the old physical footprint; the outline now has broken lips
    # and a low centre instead of a uniformly convex mound.
    envelope=c.mask(lambda p:p.ellipse(x,g,r,10))*(c.y<g)
    outline=[(x-r,g),(x-r*.92,g-2),(x-r*.8,g-4),
             (x-r*.67,g-7),(x-r*.51,g-9),(x-r*.42,g-10),
             (x-r*.33,g-5),(x-r*.17,g-2),(x+r*.07,g-2),
             (x+r*.22,g-4),(x+r*.39,g-8),(x+r*.51,g-9),
             (x+r*.60,g-6),(x+r*.72,g-5),(x+r*.90,g-2),(x+r,g)]
    rim=envelope*np.maximum(c.mask(lambda p:p.poly(outline)), (c.y>=g-1.0))
    c.put(rim,(100,80,63))
    hollow=[(x-r*.48,g-4),(x-r*.30,g-2),(x+r*.20,g-2),(x+r*.43,g-4),
            (x+r*.52,g),(x-r*.57,g)]
    c.put(rim*c.mask(lambda p:p.poly(hollow)),(58,51,46))
    rng=c.rand('impact_lip',x)
    c.put(rim*c.mask(lambda p:[p.poly([(px,g-2),(px+3,g-rng.uniform(4,10)),(px+7,g-2)])
                                for px in np.linspace(x-r+4,x+r-10,13)]),(149,120,89))
    c.put(rim*c.mask(lambda p:[p.line([(px,g-2),(px+2,g-5),(px+6,g-1)],.8)
                                for px in np.linspace(x-r*.72,x+r*.72,8)]),(48,45,42))

def range_field(c,k):
    for x in (300,1300): range_warning_post(c,x)
    for x,r in ((520,60),(1460,80)): range_crater(c,x,r)


def range_windsock(pen,t):
    """The sock on the mast of the observation tower."""
    x,y=SOCK
    cloth=TL.Cloth(t,x+1,y,42,10,wave=2.6,waves=.9,droop=6,taper=.4)
    stripes=lambda f: [pen.fill(f.area([(a,0),(a+.17,0),(a+.17,1),(a,1)]),RANGE_CREAM) for a in (.26,.6)]
    cloth.draw(pen,[(0,0),(1,0),(1,1),(0,1)],(226,112,46),ink=1.6,marks=stripes)


def range_tower(c,k):
    """Steel observation tower: rear wall and windows, cab and the mast of the wind sock."""
    g=RANGE_FLOOR; (a0,a1,ay),(b0,b1,by)=TOWER
    # Ladder and steel bracing: both cross-braces meet the upright joints.
    ys=[by,by+57,by+114,by+171,by+228,g-4]
    for x in (2290,2430):
        range_rect(c,x-4,by,x+4,g,RANGE_INK)
        range_rect(c,x-3,by,x+3,g,RANGE_STEEL)
        range_rect(c,x-3,by,x-1,g,RANGE_ALLOY)
    c.put(c.mask(lambda p:[p.line([(2290,y),(2430,z)],3.4) for y,z in zip(ys,ys[1:])]+[p.line([(2430,y),(2290,z)],3.4) for y,z in zip(ys,ys[1:])]),RANGE_STEEL)
    c.put(c.mask(lambda p:[p.line([(2290,y-1),(2430,z-1)],.9) for y,z in zip(ys,ys[1:])]+[p.line([(2430,y-1),(2290,z-1)],.9) for y,z in zip(ys,ys[1:])]),RANGE_ALLOY)
    range_rivets(c,[(x,y) for x in (2290,2430) for y in ys],2.0)
    for x in (2356,2375): range_rect(c,x,by+6,x+2,g,RANGE_STEEL)
    c.put(c.mask(lambda p:[p.rect(2356,y,2377,y+2) for y in range(by+12,g,14)]),RANGE_ALLOY)
    # The cab's load is carried by a cap beam and triangular seat braces.
    # Its deck is still the same one-way platform.
    range_rect(c,2286,by,2440,by+7,RANGE_INK)
    range_rect(c,2286,by,2440,by+2,RANGE_ALLOY)
    range_stroke(c,[(2290,by+37),(2322,by+7),(2350,by+7)],4,RANGE_STEEL)
    range_stroke(c,[(2430,by+36),(2404,by+7)],4,RANGE_STEEL)
    for x in (2290,2430):
        range_rect(c,x-9,g-7,x+9,g,RANGE_INK)
        range_rect(c,x-8,g-6,x+8,g-4,RANGE_ALLOY)
    for l,r,y in TOWER: range_deck(c,l,r,y,8,rail=(y==ay))
    # Enclosed cab, seen in elevation. The broad windows remain readable
    # behind a character; no invented second perspective plane.
    range_rect(c,b0+6,by-70,b1-6,by,RANGE_INK)
    range_rect(c,b0+8,by-68,b1-8,by-2,(126,144,151))
    range_rect(c,b0+8,by-25,b1-8,by-2,RANGE_TEAL)
    range_rect(c,b0+8,by-25,b1-8,by-23,RANGE_ALLOY)
    for x in (b0+13,b0+60):
        range_rect(c,x,by-61,x+42,by-30,RANGE_INK)
        range_rect(c,x+2,by-59,x+40,by-32,RANGE_GLASS)
        # Console and instrument faces behind the window, reflections subtle.
        range_rect(c,x+2,by-42,x+40,by-32,(56,80,91))
        c.put(c.mask(lambda p:[p.rect(xx,by-40,xx+8,by-36) for xx in (x+5,x+17,x+29)]),(117,171,160))
        c.put(c.mask(lambda p:p.poly([(x+3,by-58),(x+10,by-58),(x+28,by-33),(x+22,by-33)])),(183,213,223),.29)
        range_rect(c,x+2,by-59,x+40,by-57,(135,177,195))
    range_rivets(c,[(x,by-9) for x in range(b0+15,b1-10,15)],1.1)
    # Junction box and routed power cable, physically anchored to the post.
    range_stroke(c,[(2425,by+8),(2425,by+105),(2417,by+105),(2417,by+132)],2,RANGE_INK)
    range_rect(c,2406,by+130,2430,by+158,RANGE_INK)
    range_rect(c,2408,by+132,2428,by+156,(128,139,139))
    range_rect(c,2409,by+133,2427,by+136,RANGE_ALLOY)
    c.put(c.mask(lambda p:p.ellipse(2423,by+150,2)),(243,185,65))
    range_rivets(c,[(2410,by+135),(2426,by+154)],1)
    roof=[(b0,by-70),(b1,by-70),(b1-20,by-84),(b0+20,by-84)]
    range_shape(c,roof,RANGE_INK)
    range_shape(c,[(b0+4,by-72),(b1-4,by-72),(b1-21,by-82),(b0+21,by-82)],RANGE_STEEL)
    range_rect(c,b0,by-72,b1,by-69,RANGE_ALLOY)
    # The mast and the hoop of the windsock. The sock is `eureka_range_windsock`.
    mx,yy=SOCK
    range_stroke(c,[(mx,by-84),(mx,yy)],1.6,RANGE_INK)
    range_stroke(c,[(mx+.5,by-85),(mx+.5,yy)],.6,RANGE_ALLOY)
    range_stroke(c,[(mx,yy),(mx,yy+10)],1.5,RANGE_STEEL)
    for x in (2000,2600):range_warning_post(c,x)
    range_crater(c,2150,50)

PIECES: Dict[str, Piece] = {
    # The quad.
    "eureka_patent_front": Piece((PO_X0 - 14, PO_CORNICE - 100, PO_X1 + 14, STREET), patent_front),
    "eureka_observatory_front": Piece((OB_X0 - 36, OB_DRUM - OB_DOME_R - 60, OB_X1 + 10, TERRACE), observatory_front),
    # Inside.
    "eureka_patent_clock": Piece((295, 97, 338, 201), lambda c, _k, t: obs_paint(c, (295, 97, 338, 201), lambda p: patent_clock(p, t)),
                                 frames=16, frame_ms=110, body=(297, 99.25, 335, 201)),
    "eureka_patent_chalkboard": Piece((334, 204, 476, 328), patent_chalkboard),
    "eureka_patent_diagram_prints": patent_piece((38, 152, 128, 308), patent_diagram_prints),
    "eureka_patent_room": Piece((16, PO_CEILING, 1008, PO_FLOOR), patent_room),
    "eureka_patent_archive_case": patent_piece((807, 79, 1008, 394), patent_archive_case, seed="po_archive"),
    "eureka_patent_pigeonholes": patent_piece((468, 85, 752, 430), patent_pigeonholes, seed="po_rack"),
    "eureka_patent_showcase": patent_piece((777, 283, 999, 373), patent_showcase),
    "eureka_patent_model_wheel": patent_piece((793, 301, 841, 370), patent_wheel),
    "eureka_patent_model_plane": patent_piece((854, 307, 918, 370), patent_plane),
    "eureka_patent_model_bulb": patent_piece((943, 306, 977, 370), patent_bulb),
    "eureka_patent_counter": patent_piece((479, COUNTER_TOP - 1, 721, PO_FLOOR + 1), patent_counter),
    "eureka_patent_lamp": patent_piece((501, COUNTER_TOP - 38, 540, COUNTER_TOP + 1), patent_lamp),
    "eureka_patent_desktop": patent_piece((554, COUNTER_TOP - 19, 712, COUNTER_TOP + 1), patent_desktop),
    "eureka_patent_cabinets": patent_piece((815, CABINET_TOP - 1, 993, PO_FLOOR + 1), patent_cabinets),
    "eureka_patent_coat_stand": patent_piece((111, PO_FLOOR - 135, 153, PO_FLOOR + 1), patent_coat_stand),
    "eureka_patent_step": patent_piece((735, PO_FLOOR - 49, 801, PO_FLOOR + 1), patent_step),
    "eureka_observatory_record": Piece((1150, 523, 1246, 639), observatory_record),
    "eureka_observatory_dot": Piece((1112, 366, 1205, 491), observatory_dot),
    "eureka_observatory_planisphere": Piece((62, 562, 178, 698), observatory_planisphere),
    "eureka_observatory_bookcase": Piece((105, 758, 229, OBS_FLOOR), observatory_bookcase),
    "eureka_observatory_orrery": Piece((1038, OBS_FLOOR - 116, 1202, OBS_FLOOR), observatory_floor_orrery),
    "eureka_observatory_room": Piece((0, 0, OBS_W, OBS_FLOOR), observatory_room),
    "eureka_lab_room": Piece((16, LAB_CEILING, LAB_W - 16, LAB_FLOOR), lab_room),
    # Out of town: the Test Range.
    "eureka_range_rocket": Piece((660, 140, 1100, RANGE_FLOOR), range_rocket),
    "eureka_range_bunker": Piece((1552, 560, 2112, RANGE_FLOOR), range_bunker),
    # Two separate windows of the range, keeping their established frames.
    "eureka_range_tower": Piece((1960, 270, 2700, RANGE_FLOOR), range_tower, body=(1986, 286, 2614.5, 704)),
    "eureka_range_windsock": TL.body((2416, 276, 2470, 316), TL.loop(range_windsock), px=4, frames=14, frame_ms=85),
    "eureka_range_field": Piece((200, 560, 1660, RANGE_FLOOR), range_field),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
