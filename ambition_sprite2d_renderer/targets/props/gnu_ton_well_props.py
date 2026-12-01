"""GNU-ton's vector well (the Science dimension): every wall is a floor, so
each wall is furnished as one.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/gnu_ton_gravity/make_specs.py`
(`vector_well`: 1280 by 1600; the floor y 1536, the vault's underside y 48;
the east wall's face x 1264 under the field that pulls right, y 1024..1536;
the west rock's face x 320 under the band that pulls left, y 560..1024; the
vault over the field that pulls up, x 320..640):

- `well_east_study`: a study standing on the east wall: a bookcase, a fern
  in its pot, a reading lamp, all of them upright for a body the field holds
  to that wall.
- `well_west_parlour`: an armchair and a standard lamp standing on the west
  rock, for the band that pulls left.
- `well_vault_table`: a little table standing on the vault, upside down to
  the rest of us: an apple on it, and a cup that does not spill.
- `well_mistakes`: on the well's floor, where every mistake ends: apples, a
  top hat, a book open on its face, a slipper, a quill.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

from ...core.curves import bezier, bezier_path
from ._district_props import Piece, targets
from ._town_kit import scale
from .orbital_station import AMBER, HULL, HULL_LIGHT, INK, STEEL_DARK

FLOOR, VAULT = 1536, 48
EAST_FACE, WEST_FACE = 1264, 320
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}

WOOD = (122, 80, 50)
WOOD_DARK = (84, 54, 34)
WOOD_LIGHT = (160, 112, 74)
PAPER = (240, 230, 204)
VELVET = (120, 40, 60)
VELVET_LIGHT = (160, 70, 90)
LEAF = (70, 130, 70)
LEAF_LIGHT = (110, 170, 100)
POT = (190, 100, 70)
APPLE = (200, 40, 40)
APPLE_LIGHT = (240, 110, 100)
SHADE = (236, 214, 160)
GLOW = (255, 220, 150)
BOOKS = ((110, 40, 40), (40, 70, 110), (60, 100, 60), (150, 120, 50), (90, 60, 110))
HAT = (34, 30, 36)
BRASS = (175, 133, 64)
BRASS_LIGHT = (239, 205, 132)
WOOD_EDGE = (57, 36, 28)
VELVET_DARK = (76, 28, 43)
PORCELAIN = (250, 242, 220)
PORCELAIN_SHADE = (185, 184, 170)
APPLE_DARK = (143, 37, 33)


class Floor:
    """A floor for the things standing on it, in its own coordinates: `u`
    along it, `v` up from it (away from whatever pulls). `origin` is the room
    point of (0, 0); `along` and `up` are the room directions of u and v."""

    def __init__(self, origin, along, up):
        self.o, self.a, self.n = origin, along, up

    def at(self, u, v):
        return (self.o[0] + u * self.a[0] + v * self.n[0], self.o[1] + u * self.a[1] + v * self.n[1])

    def box(self, u0, v0, u1, v1):
        return lambda p: p.poly([self.at(u0, v0), self.at(u1, v0), self.at(u1, v1), self.at(u0, v1)])

    def poly(self, pts):
        return lambda p: p.poly([self.at(u, v) for u, v in pts])

    def oval(self, u, v, ru, rv):
        x, y = self.at(u, v)
        rx, ry = (ru, rv) if self.a[0] else (rv, ru)
        return lambda p: p.ellipse(x, y, rx, ry)

    def line(self, pts, w):
        return lambda p: p.line([self.at(u, v) for u, v in pts], w)


def paint(c, shape, colour):
    c.put(c.mask(shape), colour)


def curved(c, f, controls, colour):
    """A closed authored contour, in the furniture's own floor coordinates."""
    paint(c, f.poly(bezier_path(controls, samples=12)), colour)


def bookcase(c, f, u):
    # Recessed shelves inside a framed, moulded timber cabinet. Its floor
    # contact and outer dimensions remain the same in the sideways room.
    B = lambda a, b, d, e, colour: paint(c, f.box(u+a,b,u+d,e),colour)
    B(0, 0, 90, 150, WOOD_EDGE)
    B(2, 3, 88, 148, WOOD)
    B(7, 13, 83, 141, WOOD_DARK)
    for v in (6, 52, 98):
        B(5, v, 85, v+4, WOOD_LIGHT)
        B(5, v, 85, v+1, WOOD_EDGE)
    # Seven different book bindings, with actual gaps, spine bands, and
    # varied widths/heights rather than repeated rectangles.
    widths = (8, 12, 6, 10, 13, 8, 9)
    for row, v in enumerate((10, 56, 102)):
        x = 9
        for j, width in enumerate(widths):
            h = 27 + (j*7 + row*9) % 13
            colour = BOOKS[(j+row*2)%len(BOOKS)]
            B(x,v,x+width,v+h,WOOD_EDGE)
            B(x+1,v+1,x+width-0.6,v+h-0.8,colour)
            B(x+1.1,v+1,x+2,v+h-1,scale(colour,1.45))
            for y in (v+4,v+h-5):
                B(x+1,y,x+width-1,y+0.9,BRASS)
            if width>=10:
                B(x+3,v+h*0.56,x+width-2,v+h*0.56+3.5,scale(PAPER,0.83))
            x+=width+0.75
    # Pilasters, foot moulding and shallow crown (orthographic elevation).
    for x in (3,83):
        B(x,7,x+4,142,WOOD_LIGHT)
        B(x+1,17,x+2,135,WOOD_DARK)
        B(x-1,9,x+5,13,WOOD_DARK)
        B(x-1,137,x+5,143,WOOD_DARK)
    B(0,0,90,5,WOOD_DARK)
    B(0,4,90,7,WOOD_LIGHT)
    B(0,143,90,150,WOOD_DARK)
    B(0,147,90,149,WOOD_LIGHT)
    B(3,143,87,145,WOOD_LIGHT)
    for x in (5,85):
        paint(c,f.oval(u+x,145,1.5,1.5),BRASS)


def fern(c, f, u):
    # Terracotta pot with a rolled lip and a visible soil surface; pinnae
    # follow curved frond midribs, not disconnected ovals.
    def P(points,col): paint(c,f.poly([(u+x,y) for x,y in points]),col)
    def C(points,col): curved(c,f,[(u+x,y) for x,y in points],col)
    C([(0,0),(10,0),(29,0),(40,0),(44,9),(45,22),(46,34),
       (29,36),(10,36),(-6,34),(-5,21),(-3,8),(0,0)],scale(POT,0.65))
    C([(2,2),(13,2),(27,2),(37,2),(39,10),(41,25),(43,31),
       (29,34),(11,34),(-3,31),(-3,20),(-1,8),(2,2)],POT)
    P([(1,6),(7,6),(4,28),(-1,30)],scale(POT,1.21))
    paint(c,f.box(u-8,30,u+48,38),scale(POT,0.8))
    paint(c,f.box(u-7,35,u+47,38),scale(POT,1.25))
    paint(c,f.box(u-4,35,u+44,37),WOOD_EDGE)
    # Fan of five bent fronds. Small lanceolate leaves share a curved
    # centreline, progressively decreasing in length toward each tip.
    for j,(end,ctrl1,ctrl2) in enumerate((
        ((-8,89),(13,66),(-10,86)), ((4,117),(9,73),(-9,105)),
        ((20,142),(18,84),(25,122)), ((40,123),(29,78),(42,110)),
        ((50,88),(37,67),(49,80)), ((29,101),(31,61),(41,86)))):
        path=bezier((20,37),ctrl1,ctrl2,end,n=18)
        paint(c,f.line([(u+x,y) for x,y in path],1.5),LEAF)
        for k in range(3,18,2):
            x,y=path[k]; x0,y0=path[k-1]; x1,y1=path[k+1]
            dx,dy=x1-x0,y1-y0; length=(dx*dx+dy*dy)**0.5
            tx,ty=dx/length,dy/length
            leaf_len=9*(1-k/20)+3
            for side in (-1,1):
                nx,ny=-ty*side,tx*side
                tip=(x+nx*leaf_len+tx*4,y+ny*leaf_len+ty*4)
                C([(x,y),(x+nx*4-tx*2,y+ny*4-ty*2),
                   (tip[0]-tx*2,tip[1]-ty*2),tip,
                   (tip[0]+tx*2,tip[1]+ty*2),(x+tx*6,y+ty*6),(x,y)],
                  LEAF_LIGHT if (j+k+side)%3 else LEAF)


def standard_lamp(c, f, u, tall=150):
    # Turned brass standard, scalloped fabric shade and small pull chain.
    def B(a,b,d,e,col): paint(c,f.box(u+a,b,u+d,e),col)
    B(-14,0,14,3,INK)
    B(-12,3,12,6,BRASS)
    B(-6,6,6,9,BRASS_LIGHT)
    B(-2,9,2,tall,BRASS)
    B(-1.5,10,-0.4,tall,BRASS_LIGHT)
    for v in (12,20,tall-19,tall-13):
        paint(c,f.oval(u,v,3.6,2.5),BRASS)
        paint(c,f.oval(u-0.9,v+0.5,1.7,1),BRASS_LIGHT)
    # Shape is narrower at the crown and gently flares at the hem.
    curved(c,f,[(u-22,tall-6),(u-21,tall+5),(u-16,tall+18),(u-14,tall+26),
                (u-5,tall+26),(u+5,tall+26),(u+14,tall+26),
                (u+16,tall+18),(u+21,tall+5),(u+22,tall-6),
                (u+9,tall-6),(u-9,tall-6),(u-22,tall-6)],WOOD_EDGE)
    paint(c,f.poly([(u-20,tall-5),(u-13,tall+25),(u+13,tall+25),(u+20,tall-5)]),SHADE)
    for k in (-2,-1,0,1,2):
        paint(c,f.poly([(u+k*5-0.8,tall+24),(u+k*8-1,tall-4),
                       (u+k*8+2,tall-4),(u+k*5+0.5,tall+24)]),scale(SHADE,0.89))
    B(-14,tall+24,14,tall+26,BRASS)
    B(-22,tall-6,22,tall-4,BRASS)
    paint(c,f.line([(u+11,tall-6),(u+11,tall-20)],0.7),BRASS)
    paint(c,f.oval(u+11,tall-21,1.3,2),BRASS_LIGHT)
    c.light(c.mask(f.oval(u,tall+5,22,15),blur=4),GLOW,0.32)


def armchair(c, f, u):
    # Side elevation of a rolled-arm wingback. A shaped back and seat,
    # separate upholstery seams and turned wooden feet define the silhouette.
    def C(points,col): curved(c,f,[(u+x,y) for x,y in points],col)
    def P(points,col): paint(c,f.poly([(u+x,y) for x,y in points]),col)
    for x in (0,82):
        P([(x,0),(x+8,0),(x+7,4),(x+5,6),(x+8,13),(x+1,15),(x,9)],WOOD_EDGE)
        paint(c,f.line([(u+x+2,2),(u+x+3,10)],1.1),WOOD_LIGHT)
    C([(0,14),(14,12),(77,13),(90,14),(90,34),(92,49),(88,57),
       (88,81),(91,105),(89,116),(88,124),(66,124),(60,116),
       (55,96),(57,65),(49,55),(26,57),(8,54),(0,44),
       (0,35),(0,22),(0,14)],VELVET_DARK)
    C([(3,16),(22,15),(75,15),(88,16),(86,22),(86,34),(86,43),
       (58,47),(29,45),(3,43),(2,33),(2,22),(3,16)],VELVET)
    # Thick padded back, curved at the top and pulled tight around the wing.
    C([(61,43),(55,64),(56,98),(61,114),(65,121),(83,123),(87,115),
       (91,97),(86,66),(85,48),(78,44),(70,42),(61,43)],VELVET)
    C([(62,49),(58,67),(61,96),(64,111),(68,116),(79,118),(82,112),
       (85,95),(79,66),(80,51),(74,48),(68,47),(62,49)],VELVET_LIGHT)
    C([(5,42),(14,39),(44,41),(60,44),(63,48),(62,54),(57,56),
       (42,58),(19,55),(6,55),(2,52),(2,47),(5,42)],VELVET_LIGHT)
    # Scrolled front arm, then the side skirt; seams stay in the upholstery.
    C([(-4,49),(-4,62),(0,66),(6,66),(15,66),(18,58),(14,51),
       (14,44),(17,34),(16,27),(8,26),(1,29),(0,34),
       (0,41),(-4,45),(-4,49)],VELVET_DARK)
    C([(-2,50),(-2,59),(2,64),(7,64),(13,64),(16,59),(12,53),
       (9,48),(3,48),(-2,50)],VELVET_LIGHT)
    paint(c,f.line([(u+18,40),(u+37,39),(u+58,40)],1.2),VELVET_DARK)
    paint(c,f.line([(u+3,18),(u+30,18),(u+64,18),(u+85,18)],1.2),WOOD_EDGE)
    for x in range(8,83,6):
        paint(c,f.oval(u+x,21,0.9,0.9),BRASS)
    paint(c,f.line([(u+66,58),(u+65,81),(u+67,104)],1.0),scale(VELVET_LIGHT,0.82))


def apple(c,f,u,v,r=11):
    # Two shoulders, a stem dimple and a small asymmetric highlight.
    points=[(-1,.84),(-.48,1.02),(-.9,1.0),(-1,.55),(-1.16,.16),
            (-.82,-.95),(-.26,-1),(.04,-.92),(.3,-1),(.56,-.83),
            (.95,-.6),(1.12,.47),(.85,.78),(.5,1.04),(.17,.91),(-1,.84)]
    # Explicit cubic control points, including the shared closing point.
    curved(c,f,[(u+x*r,v+y*r) for x,y in points],APPLE_DARK)
    paint(c,f.oval(u-1,v+1,r*.87,r*.88),APPLE)
    paint(c,f.oval(u-r*.34,v+r*.35,r*.26,r*.28),APPLE_LIGHT)
    paint(c,f.line([(u,v+r*.73),(u+2,v+r+7)],2.0),WOOD_DARK)
    paint(c,f.poly([(u+1,v+r+1),(u+7,v+r+5),(u+10,v+r+3),(u+5,v+r)]),LEAF)


def little_table(c, f, u):
    def B(a,b,d,e,col): paint(c,f.box(u+a,b,u+d,e),col)
    for x in (4,70):
        curved(c,f,[(u+x,0),(u+x+1,9),(u+x+1,20),(u+x+2,30),
                    (u+x+3,42),(u+x-1,51),(u+x-1,60),
                    (u+x+3,60),(u+x+6,60),(u+x+7,60),
                    (u+x+6,48),(u+x+4,40),(u+x+4,30),
                    (u+x+5,18),(u+x+6,7),(u+x+6,0),
                    (u+x+4,0),(u+x+2,0),(u+x,0)],WOOD_DARK)
        paint(c,f.line([(u+x+2,4),(u+x+3,25),(u+x+2,49)],1.1),WOOD_LIGHT)
    B(5,50,76,61,WOOD_DARK)
    B(7,52,74,57,WOOD)
    B(-6,60,86,68,WOOD_EDGE)
    B(-5,64,85,68,WOOD_LIGHT)
    B(-4,61,84,63,WOOD)
    apple(c,f,u+26,80,11)
    # Porcelain teacup with a handle whose centre is genuinely transparent.
    paint(c,f.oval(u+57,69,12,1.4),PORCELAIN_SHADE)
    paint(c,f.line(bezier((u+63,82),(u+75,87),(u+76,72),(u+63,74),n=16),2.4),PORCELAIN_SHADE)
    paint(c,f.line(bezier((u+63,82),(u+74,86),(u+75,73),(u+63,74),n=16),1.1),PORCELAIN)
    curved(c,f,[(u+50,84),(u+50,79),(u+50,73),(u+54,71),
                (u+57,70),(u+62,70),(u+64,72),
                (u+65,76),(u+65,81),(u+65,84),
                (u+60,84),(u+54,84),(u+50,84)],PORCELAIN_SHADE)
    paint(c,f.poly([(u+51,83),(u+64,83),(u+62,73),(u+55,72),(u+53,75)]),PORCELAIN)
    paint(c,f.line([(u+51,80),(u+64,80)],0.9),BRASS)
    paint(c,f.line([(u+50,84),(u+65,84)],1.0),WOOD_DARK)


def east_study(c, k):
    # The east wall is the floor: up is west, along is down the wall.
    f = Floor((EAST_FACE, 1060), (0, 1), (-1, 0))
    bookcase(c, f, 40)
    fern(c, f, 190)
    standard_lamp(c, f, 330, 140)


def west_parlour(c, k):
    # The west rock's face is the floor: up is east, along is up the rock.
    f = Floor((WEST_FACE, 1000), (0, -1), (1, 0))
    armchair(c, f, 60)
    standard_lamp(c, f, 220, 130)


def vault_table(c, k):
    # The vault is the floor: up is down.
    f = Floor((380, VAULT), (1, 0), (0, 1))
    little_table(c, f, 0)


def mistakes(c, k):
    f = Floor((300, FLOOR), (1, 0), (0, -1))
    for u,v,r in ((20,12,12),(44,11,11),(32,22,12),(300,12,12),(420,11,11)):
        apple(c,f,u+0.5,v,r)
    # Fallen top hat: rounded crown, band and the brim seen edge-on.
    curved(c,f,[(110,2),(126,1),(147,1),(157,3),(161,8),(161,36),(157,41),
                (146,44),(124,44),(110,43),(110,30),(110,16),(110,2)],HAT)
    paint(c,f.box(110,5,117,43),VELVET_DARK)
    paint(c,f.box(112,7,114,42),VELVET_LIGHT)
    paint(c,f.line([(121,41),(147,41),(156,39)],1.6),(73,66,78))
    paint(c,f.oval(107,28,3,28),HAT)
    paint(c,f.line([(107,4),(107,52)],0.8),(83,76,85))
    # Fallen book: bowed boards, fanned paper edges and a central spine.
    paint(c,f.poly([(190,0),(250,0),(240,14),(220,8),(200,14)]),BOOKS[1])
    paint(c,f.poly([(193,2),(219,2),(219,6),(200,12),(196,6)]),PAPER)
    paint(c,f.poly([(221,2),(247,2),(244,6),(240,12),(221,6)]),PAPER)
    for y in (2.4,3.6,4.8):
        paint(c,f.line([(196,y),(216,y),(220,y+2),(224,y),(244,y)], 0.45), scale(PAPER,0.68))
    paint(c,f.line([(220,2),(220,8)], 1.1), WOOD_EDGE)
    # Slipper has an open collar, stitched vamp and a thin sole.
    curved(c,f,[(340,0),(351,0),(373,0),(380,0),(384,1),(384,6),(383,8),
                (380,12),(371,14),(366,14),(358,14),(350,12),(346,12),
                (342,9),(339,4),(340,0)],VELVET_DARK)
    paint(c,f.poly([(342,2),(380,2),(382,7),(370,12),(347,10)]),VELVET)
    paint(c,f.oval(366,10,10,3),VELVET_LIGHT)
    paint(c,f.oval(367,10,6.5,1.8),VELVET_DARK)
    paint(c,f.line([(344,3),(355,3),(366,3),(379,3)], 0.9), BRASS)
    # The quill retains its narrow diagonal footprint, with a curved feather
    # and separated barbs around the rachis.
    curved(c,f,[(258,4),(264,15),(277,27),(290,32),(294,34),(298,33),(296,30),
                (288,19),(272,9),(258,4)],PAPER)
    paint(c,f.line([(258,2),(274,15),(291,29)], 1.2), WOOD_DARK)
    for x,y in ((267,10),(272,15),(277,19),(282,24),(287,27)):
        paint(c,f.line([(x-3,y+3),(x,y),(x+5,y-1)], 0.6), scale(PAPER,0.65))


PIECES: Dict[str, Piece] = {
    "well_east_study": Piece((EAST_FACE - 190, 1080, EAST_FACE, 1420), east_study),
    "well_west_parlour": Piece((WEST_FACE, 600, WEST_FACE + 190, 1000), west_parlour),
    "well_vault_table": Piece((360, VAULT, 480, VAULT + 110), vault_table),
    "well_mistakes": Piece((270, FLOOR - 70, 760, FLOOR), mistakes),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
