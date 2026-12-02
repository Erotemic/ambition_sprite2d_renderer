"""The catacombs under the moor (`evil_catacombs`, the Evil dimension): the
old burial tunnels between the founder's crypt (east) and the Castle
Allotments, which they come up under (Crabbe's plot, number 13).

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/evil_moor/make_specs.py` (`catacombs`): the
floor (y 512), the ceiling (to y 32), the shaft up to the allotments at the
west end (x 40..104), the way east into the crypt at the floor.

- `catacombs_west`: the way west, dark behind its cracked wall; the shaft
  up under plot 13, the roots of Crabbe's prize
  marrows hanging through the ceiling, one marrow come right through; walls
  of skulls in rows; an arch.
- `catacombs_east`: a fall of rubble where the vault came down, propped
  with beams; a forgotten shrine with a guttered candle; more skulls, a
  long arch toward the crypt.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
import random
from typing import Dict

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ._district_props import Piece, targets
from ._town_kit import Pen, box
from .evil_inn_props import PAL

W, FLOOR, CEILING = 2560, 512, 32
SHAFT = (40, 104)
STONE = (72, 66, 70)
STONE_DARK = (46, 42, 46)
BONE = (214, 204, 180)
BONE_DARK = (150, 140, 120)
ROOT = (110, 84, 58)
MARROW = (120, 150, 60)
MARROW_DARK = (80, 110, 40)
WOOD = (90, 64, 44)
CANDLE = (255, 214, 140)


def vault(c, x0, x1):
    wall = c.mask(box(x0, CEILING, x1, FLOOR))
    c.put(wall, STONE)
    c.put(wall * c.mask(lambda p: [p.rect(x0, y, x1, y + 1.4) for y in range(CEILING + 22, FLOOR, 26)]), STONE_DARK, 0.7)
    c.tone(wall * (c.noise(("catacomb", x0), 12, 5, 3) - 0.5), 0.25)
    c.tone(wall * np.clip((180 - c.y) / 150, 0, 1), -0.4)


# The old vault() is also imported by evil_ossuary_props. Leave it alone;
# the new masonry treatment belongs to these two pieces only.

def _masonry_mask(c, draw, blur=0.0):
    # Rasterize across the seam, then crop. Pillow otherwise clips sloped
    # edges at the image boundary and may round a crossing stone differently
    # on the two sides. One maximum brick width of padding is sufficient.
    margin = int(round(96 * c.k))
    im = Image.new("L", (c.W+2*margin, c.H), 0)
    draw_mask = ImageDraw.Draw(im)  # raw-draw-ok: Write the repeating pattern in an L mask.
    draw(Pen(draw_mask, c.k, o=(c.o[0]-margin/c.k,c.o[1])))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur*c.k))
    return np.asarray(im.crop((margin,0,margin+c.W,c.H)),np.float32)/255.0


def catacomb_vault(c, x0, x1):
    """One continuous wall, authored in world coordinates across the cut."""
    wall = c.mask(box(x0, CEILING, x1, FLOOR))
    c.put(wall, (37, 33, 38))
    # Use a room-wide course layout, not Canvas.rand (which is piece-local).
    # The same block can be clipped by either of the two canvases.
    colours = [(59, 54, 59), (64, 58, 62), (70, 63, 65), (54, 50, 55),
               (68, 63, 68), (61, 58, 63)]
    stones = [[] for _ in colours]
    top_edges, bottom_edges, cracks = [], [], []
    for row, y in enumerate(range(CEILING, FLOOR, 32)):
        rng = random.Random(6127 + row * 79)
        x = -48 - (row % 2) * 31
        while x < W:
            w = rng.randint(48, 88)
            chip = rng.uniform(1.3, 3.2)
            p = [(x+2, y+chip+2), (x+chip+3, y+2), (x+w-3, y+2),
                 (x+w-1, y+5), (x+w-2, y+29), (x+w-6, y+30),
                 (x+4, y+30), (x+1, y+25)]
            shade = rng.randrange(len(colours))
            if x+w >= x0 and x <= x1:
                stones[shade].append(p)
                top_edges.append([(x+5, y+3.5), (x+w-5, y+3.5)])
                bottom_edges.append([(x+6, y+28.7), (x+w-4, y+28.7)])
                if rng.random() < .18:
                    cracks.append([(x+w*.56, y+3), (x+w*.50, y+10),
                                   (x+w*.61, y+16), (x+w*.58, y+23)])
            else:
                rng.random()
            x += w
    for colour, polys in zip(colours, stones):
        c.put(wall * _masonry_mask(c, lambda p: [p.poly(q) for q in polys]), colour)
    c.put(wall * _masonry_mask(c, lambda p: [p.line(q, 1.15) for q in top_edges]), (102, 90, 90), .46)
    c.put(wall * _masonry_mask(c, lambda p: [p.line(q, 1.5) for q in bottom_edges + cracks]), (29, 26, 31), .60)
    # A continuous low-amplitude mineral variation, with deeper shade under
    # the spring of the vault. No independent noise field at the 1280 seam.
    wx = c.x[0:1, :].astype(np.float32)
    wy = c.y[:, 0:1].astype(np.float32)
    grain = (np.sin(wx*.057 + wy*.11) + np.sin(wx*.13 - wy*.047)
             + .5*np.sin(wx*.27 + wy*.19)) / 2.5
    c.tone(wall * grain, .055)
    c.tone(wall * np.clip((155-wy)/123, 0, 1), -.43)
    c.tone(wall * np.clip((wy-455)/57, 0, 1), -.24)
    # Age and water staining: narrow, muted streaks from the vault joints.
    # Each streak is generated in world coordinates and clipped to the wall.
    drips = []
    rng = random.Random(19364)
    for x in range(75,W,79):
        y = rng.randint(53,340)
        if rng.random() < .55:
            h = rng.randint(35,94)
            w = rng.uniform(2.2,5.0)
            drips.append([(x,y),(x+w,y+6),(x+w*.8,y+h*.55),(x+1,y+h),
                          (x-1,y+h*.65),(x-w*.5,y+10)])
    c.tint(wall*_masonry_mask(c, lambda p: [p.poly(q) for q in drips],blur=2.0), (39,46,43), .28)
    # Continuous springing course and low wall footing (behind the walk).
    c.put(c.mask(box(x0, 35, x1, 46)), (46, 41, 47))
    c.put(c.mask(box(x0, 46, x1, 49)), (86, 76, 78))
    c.put(c.mask(box(x0, 49, x1, 57)), (50, 45, 50))
    c.put(c.mask(box(x0, 482, x1, 488)), (72, 64, 67))
    c.put(c.mask(box(x0, 488, x1, FLOOR)), (45, 40, 44))


def _arch_shape(p, x0, x1, top, bottom):
    p.arch(x0, top, x1, bottom)


def _arches(c, bays):
    """Deep recesses with individually divided voussoirs and jambs.

    A bay is (left, right, arch top, sill). All widths are in world units.
    The arch is background masonry, not a collision surface.
    """
    c.put(c.mask(lambda p: [_arch_shape(p, a-15, b+15, t-15, z+8) for a,b,t,z in bays]), (38, 33, 38))
    c.put(c.mask(lambda p: [_arch_shape(p, a-12, b+12, t-12, z+3) for a,b,t,z in bays]), (91, 78, 76))
    c.put(c.mask(lambda p: [_arch_shape(p, a-3, b+3, t-3, z) for a,b,t,z in bays]), (56, 47, 49))
    c.put(c.mask(lambda p: [_arch_shape(p, a, b, t, z) for a,b,t,z in bays]), (23, 20, 25))
    # A bevel on the right reveals the thickness of the stone wall.
    c.put(c.mask(lambda p: [p.rect(b-8, t+(b-a)/2, b, z) for a,b,t,z in bays]), (44, 36, 39))
    c.put(c.mask(lambda p: [p.rect(a, t+(b-a)/2, a+4, z) for a,b,t,z in bays]), (32, 28, 32))
    bevels, divisions, jambs, key_stones = [], [], [], []
    for a,b,t,z in bays:
        cx, r = (a+b)/2, (b-a)/2
        cy = t+r
        for j in range(10):
            u, v = math.pi+j*math.pi/10, math.pi+(j+1)*math.pi/10
            def pt(ang, rad):
                return (cx+math.cos(ang)*rad, cy+math.sin(ang)*rad)
            if j % 2 == 0:
                bevels.append([pt(u+.017, r+4), pt(u+.017, r+10),
                               pt(v-.017, r+10), pt(v-.017, r+4)])
            divisions.append([pt(u, r+2), pt(u, r+12)])
        divisions.append([(b+2,cy), (b+12,cy)])
        for yy in range(int(cy)+22, int(z), 27):
            divisions.extend([[(a-12, yy),(a-2, yy)], [(b+2, yy),(b+12, yy)]])
        jambs.extend([[(a-10,cy), (a-10,z)], [(b+10,cy),(b+10,z)]])
        key_stones.append([(cx-7,t-15),(cx+7,t-15),(cx+5,t-1),(cx-5,t-1)])
    c.put(c.mask(lambda p: [p.poly(q) for q in bevels]), (113, 96, 91), .43)
    c.put(c.mask(lambda p: [p.line(q, 1.6) for q in divisions]), (42, 35, 39))
    c.put(c.mask(lambda p: [p.line(q, 1.1) for q in jambs]), (128, 108, 98), .45)
    c.put(c.mask(lambda p: [p.poly(q) for q in key_stones]), (110, 94, 89))


def _ossuary_bays(c, bays):
    _arches(c, bays)
    # Bones fill the recesses in staggered layers. The arrangement and
    # orientation vary, but all details are deterministic, not frame noise.
    rng = random.Random(38012 + int(bays[0][0]))
    bones, bone_tips, crania, jaws, sockets, rims, teeth, ledges = [], [], [], [], [], [], [], []
    vault_bones, vault_tips = [], []
    for a,b,t,z in bays:
        spring = t+(b-a)/2
        # Stacked long bones tucked into the curved upper part of each
        # recess. They taper in with the arch rather than forming a grid.
        cx, r = (a+b)/2, (b-a)/2
        for yy in range(int(spring)-int(r*.55), int(spring)+4, 15):
            half = math.sqrt(max(0.,r*r-(yy-spring)**2))-22
            if half < 18:
                continue
            x = cx-half
            while x < cx+half-15:
                ex = min(cx+half, x+rng.uniform(21,40))
                ey = yy+rng.uniform(-3,3)
                vault_bones.append([(x,yy),(ex,ey)])
                vault_tips.extend([(x,yy,3.2,2.8),(ex,ey,3.0,2.7)])
                x = ex+rng.uniform(6,11)
        for yy in range(int(z)-26, int(spring)+14, -38):
            ledges.append((a+6,yy+12,b-9,yy+16))
            x = a+18+rng.uniform(0,8)
            while x < b-18:
                rx = rng.uniform(8.3,11.7)
                ry = rng.uniform(10.0,13.0)
                y = yy+rng.uniform(-3,2)
                off = rng.uniform(-2.6,2.6)
                if rng.random() < .28:
                    # A long bone lying behind the skulls.
                    ex = min(b-14,x+rng.uniform(13,23))
                    ey = y+rng.uniform(-5,5)
                    bones.append([(x-7,y+5),(ex,ey)])
                    bone_tips.extend([(x-7,y+5,3.8,3.1),(ex,ey,3.4,3.2)])
                else:
                    crania.append((x,y-3,rx,ry*.76))
                    jaws.append([(x-rx*.65,y+2),(x+rx*.66,y+1),
                                 (x+rx*.48,y+ry*.83),(x-rx*.38,y+ry*.86)])
                    # Eye sockets are irregular and offset on angled skulls.
                    sockets.extend([(x-rx*.43+off,y-1,rx*.25,ry*.28),
                                    (x+rx*.43+off,y-1.5,rx*.24,ry*.27)])
                    sockets.append((x+off,y+5,1.8,2.5))
                    rims.append([(x-rx*.66,y-5),(x-rx*.33,y-8),(x+rx*.19,y-9)])
                    for dx in (-3.5,0,3.5):
                        teeth.append([(x+dx+off*.25,y+ry*.57),(x+dx+off*.25,y+ry*.81)])
                x += rng.uniform(24,32)
    c.put(c.mask(lambda p: [p.line(q,4.5) for q in vault_bones]), (89,76,66))
    c.put(c.mask(lambda p: [p.ellipse(*q) for q in vault_tips]), (110,96,81))
    c.put(c.mask(lambda p: [p.rect(*q) for q in ledges]), (59,49,48))
    c.put(c.mask(lambda p: [p.line(q,4.2) for q in bones]), (108,95,79))
    c.put(c.mask(lambda p: [p.ellipse(*q) for q in bone_tips]), (128,113,93))
    c.put(c.mask(lambda p: [p.poly(q) for q in jaws]), (111,97,82))
    c.put(c.mask(lambda p: [p.ellipse(*q) for q in crania]), (150,134,111))
    c.put(c.mask(lambda p: [p.line(q,1.5) for q in rims]), (191,171,141), .75)
    c.put(c.mask(lambda p: [p.ellipse(*q) for q in sockets]), (40,33,34))
    c.put(c.mask(lambda p: [p.line(q,.9) for q in teeth]), (56,44,40), .72)
    # Deep shade at the top of every recess, not a bright tiled wall of faces.
    for a,b,t,z in bays:
        shade = c.mask(lambda p: p.arch(a,t,b,z))
        c.tone(shade * np.clip((t+(b-a)/2+55-c.y)/85,0,1),-.32)


def _roots(c):
    # The ladder corridor stays completely open; roots come through the
    # masonry to its east. The shaft has side depth, not an opaque cap.
    s0,s1 = SHAFT
    c.put(c.mask(box(s0,0,s1,CEILING)), (25,22,25))
    c.put(c.mask(box(s0,0,s0+5,CEILING)), (56,46,43))
    c.put(c.mask(box(s1-5,0,s1,CEILING)), (45,38,38))
    rng = random.Random(130013)
    roots, fine, hi = [], [], []
    for x in range(126,445,27):
        ln = rng.uniform(48,116)
        dx = rng.uniform(-15,15)
        q = [(x,CEILING),(x+dx*.45,CEILING+ln*.29),
             (x+dx,CEILING+ln*.63),(x+dx*.65,CEILING+ln)]
        roots.append(q)
        hi.append([(a-1,b) for a,b in q[:-1]])
        for side in (-1,1):
            a,b = q[2]
            fine.append([q[1],(a+side*8,b-9),(a+side*18,b+17)])
    c.put(c.mask(lambda p: [p.line(q,1.0) for q in fine]), (89,65,49), .8)
    c.put(c.mask(lambda p: [p.line(q,3.5) for q in roots]), (103,75,52))
    c.put(c.mask(lambda p: [p.line(q,.85) for q in hi]), (146,105,68), .67)
    # The prize marrow that has grown through the ceiling.
    c.put(c.mask(lambda p: p.line([(304,CEILING),(295,61),(300,82)],5)), (91,73,43))
    gourd = c.mask(lambda p: p.poly([(299,78),(313,86),(321,103),(323,129),(317,155),
                                      (305,168),(290,163),(280,147),(277,122),(281,96),(290,83)]))
    c.put(gourd, (77,94,43))
    c.put(gourd*c.mask(lambda p: p.ellipse(296,118,15,42)), (126,142,64))
    c.put(gourd*c.mask(lambda p: [p.line([(298+dx,83),(298+dx*1.25,119),(300+dx*.65,162)],2.0)
                                 for dx in (-10,0,10)]), (166,174,83), .45)
    c.put(gourd*c.mask(lambda p: p.ellipse(315,130,8,33)), (47,62,34), .45)


def west(c, k):
    catacomb_vault(c,16,1280)
    _ossuary_bays(c, [(150,348,132,438),(372,600,112,438),
                      (850,1044,126,438),(1068,1248,140,438)])
    _arches(c, [(680,804,204,FLOOR)])
    _roots(c)
    # Faint cool light from the opening above, dying out into the tunnel.
    c.light(c.mask(lambda p: p.ellipse(81,66,95,134), blur=18), (128,143,128), .12)
    # Root strokes may extend a fraction above the ceiling. Keep that
    # reserved transparent area exactly clear outside the ladder shaft.
    c.alpha *= 1.0-c.mask(lambda p: (p.rect(16,0,SHAFT[0],CEILING),
                                    p.rect(SHAFT[1],0,1280,CEILING)))
    # Do not paint the secret doorway or hide the breakable-wall sprite.
    c.alpha *= 1.0-c.mask(box(16,FLOOR-112,48,FLOOR))


# The map's ledges are authoritative; their top edges must stay here.
SHRINE_PLATFORMS = ((1328,1488,448),(1488,1920,384),(1920,2112,448))


def _rubble(c, spans):
    """Layered angular broken masonry. Top caps match the solid ledges."""
    rng = random.Random(42102)
    piles, facets, highlights, chips = [], [], [], []
    for left,right,y in spans:
        base = min(FLOOR,y+64)
        piles.append([(left,y),(right,y),(right-5,y+10),(right-20,base-9),
                      (right-34,base),(left+23,base),(left+8,base-18)])
        for yy in range(y+5,int(base)-5,16):
            xx = left+9+rng.randrange(0,7)
            while xx < right-15:
                w = min(rng.randint(17,35),right-xx-6)
                hh = min(rng.randint(12,23),base-yy)
                q = [(xx,yy+3),(xx+5,yy),(xx+w-4,yy+1),(xx+w,yy+hh*.65),
                     (xx+w-7,yy+hh),(xx+3,yy+hh-2)]
                facets.append(q)
                highlights.append([q[0],q[1],q[2]])
                if rng.random()<.35:
                    chips.append([(xx+4,yy+8),(xx+11,yy+5),(xx+14,yy+12)])
                xx += w+2
    mask = c.mask(lambda p: [p.poly(q) for q in piles])
    c.put(mask,(43,38,41))
    for i,col in enumerate(((86,75,74),(100,87,82),(71,64,67))):
        c.put(mask*c.mask(lambda p: [p.poly(q) for q in facets[i::3]]),col)
    c.put(mask*c.mask(lambda p: [p.line(q,1.4) for q in highlights]),(139,118,108),.6)
    c.put(mask*c.mask(lambda p: [p.poly(q) for q in chips]),(49,42,43))
    c.put(c.mask(lambda p: [p.rect(a,y,b,y+3) for a,b,y in spans]),(148,125,112))


def shrine_walk(c):
    # A damaged portion of the vault, with a dark cavity behind the timber.
    c.put(c.mask(lambda p: p.poly([(1320,32),(1650,32),(1672,65),(1645,94),(1611,106),
                                   (1582,99),(1550,146),(1483,132),(1446,99),(1398,106),
                                   (1361,65)])),(30,26,30))
    c.put(c.mask(lambda p: p.line([(1320,32),(1361,65),(1398,106),(1446,99),(1483,132),
                                   (1550,146),(1582,99),(1611,106),(1645,94),(1672,65)],3.0)),
          (106,91,84),.65)
    # Uneven hanging courses along the broken edge.
    c.put(c.mask(lambda p: [p.poly(q) for q in [
        [(1330,57),(1360,61),(1381,88),(1367,96),(1345,79)],
        [(1451,101),(1483,113),(1493,146),(1472,151),(1453,132)],
        [(1594,78),(1630,70),(1641,89),(1611,109),(1593,99)]]]),(82,70,69))
    # The surviving lower arch supports the shrine platform. Its masonry
    # reaches the underside of the platform; the opening remains a backdrop.
    c.put(c.mask(box(1728,384,1920,FLOOR)), (50,43,46))
    c.put(c.mask(lambda p: [p.rect(1731,yy,1917,yy+2) for yy in range(404,512,21)]), (38,32,35))
    _arches(c,[(1750,1898,425,FLOOR),(1796,1884,249,384)])
    # The heavy props lean into the broken ceiling. Their grain and iron
    # collars follow the actual beams rather than floating on top of them.
    beams = [([(1377,FLOOR),(1449,79)],17), ([(1696,FLOOR),(1608,79)],17),
             ([(1434,77),(1632,77)],18), ([(1454,205),(1631,77)],11),
             ([(1484,391),(1732,391)],13)]
    c.put(c.mask(lambda p: [p.line(q,w+4) for q,w in beams]),(30,24,24))
    c.put(c.mask(lambda p: [p.line(q,w) for q,w in beams]),(101,69,47))
    c.put(c.mask(lambda p: [p.line([(x-3,y) for x,y in q],3) for q,w in beams]),(153,105,64),.75)
    c.put(c.mask(lambda p: [p.line([(x+4,y) for x,y in q],3) for q,w in beams]),(61,43,33))
    c.put(c.mask(lambda p: [p.rect(x-10,y-4,x+10,y+4) for x,y in [(1446,85),(1609,85),(1407,310),(1660,310)]]), (54,49,48))
    c.put(c.mask(lambda p: [p.ellipse(x,y,1.8,1.8) for x,y in [(1443,85),(1606,85),(1404,310),(1657,310)]]), (148,133,112))
    # Ground-level crawler still has a clear route beneath the raised walk.
    _rubble(c, [SHRINE_PLATFORMS[0],(1728,1920,384),SHRINE_PLATFORMS[2]])
    c.put(c.mask(box(1488,384,1728,397)),(91,58,41))
    c.put(c.mask(box(1488,384,1728,387)),(151,105,69))
    c.put(c.mask(lambda p: [p.line([(x,388),(x,396)],1.1) for x in range(1504,1728,28)]),(49,36,31))
    c.put(c.mask(lambda p: [p.ellipse(x,390,1.8,1.8) for x in range(1500,1728,28)]),(137,129,115))
    # A nameless shrine. Recessed stone tablet, wax drips and one low flame.
    c.put(c.mask(box(1808,291,1871,349)),(58,46,45))
    c.put(c.mask(box(1812,295,1867,345)),(91,73,61))
    c.put(c.mask(lambda p: [p.line([(1818,y),(1859,y)],1.6) for y in (307,316,327,335)]),(56,44,40),.65)
    c.put(c.mask(box(1792,378,1888,384)),(130,104,87))
    c.put(c.mask(lambda p: (p.ellipse(1837,378,12,3),p.ellipse(1858,379,7,2.5))),(130,99,74))
    # Light on the niche, not an extra gameplay light entity.
    c.light(c.mask(lambda p: p.ellipse(1837,362,82,69),blur=17),(247,170,86),.26)
    c.put(c.mask(lambda p: (p.rect(1832,360,1842,379),p.rect(1831,365,1834,372),
                           p.rect(1840,366,1843,375),p.rect(1855,369,1861,379))), (201,179,141))
    c.put(c.mask(box(1833,361,1836,377)),(243,220,178))
    c.put(c.mask(lambda p: p.line([(1837,360),(1837,355)],1.5)),(66,43,32))
    c.put(c.mask(lambda p: p.poly([(1837,347),(1840,353),(1839,359),(1834,359),(1833,355)])),(255,177,77))
    c.put(c.mask(lambda p: p.ellipse(1837,355,1.7,3.5)),(255,243,188))


def east(c,k):
    catacomb_vault(c,1280,W-16)
    _ossuary_bays(c,[(1952,2144,127,426),(2168,2344,144,438)])
    _arches(c,[(2400,2520,224,FLOOR)])
    shrine_walk(c)


PIECES: Dict[str, Piece] = {
    "catacombs_west": Piece((16, 0, 1280, FLOOR), west),
    "catacombs_east": Piece((1280, CEILING, W - 16, FLOOR), east),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
