"""The fossil beds (`primeval_fossil_beds`, the Jungle dimension): under the
ridge road, down a sinkhole in it: the rock the trail stands on, cut open,
its layers and what is in them.

Positions match the ridge and fossil beds in `dinosaur.ldtk`.
The lower scaffold crosses the east end of the excavation. The upper
deck gives access to the skull.

- `ridge_sinkhole`: the hole in the ridge road, roots round its lip (its
  ladder is the room's `Climbable`, which the engine draws).
- `fossil_beds`: the strata, banded, dipping; in them an ammonite, a row of
  trilobites, a fern's print, a long-necked skeleton laid out along a seam,
  a great skull half out of the wall; the survey scaffold against it, its
  string grid and lamps; the geologist's table, her core samples, her
  board of the layers with the dinosaurs crossed out of the top one and
  written back in, crossed out, written back in; the shaft down, daylight
  in it (its ladder is the engine's, as the sinkhole's).

Animations: ``idle``, 1 frame, and more for the parts that move. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .pirate_port_props import post
from .primeval_props import BONE, MOSS, PAL
from .primeval_tar_props import tapered

RIDGE_ROAD = 480
SINKHOLE = (1400, 1464)
W, FLOOR, ROOF = 1600, 576, 64
SHAFT = (400, 464)
LOWER_DECK = (896, 1536, 432)
UPPER_DECK = (976, 1152, 320)
STRATA = ((160, 120, 92), (186, 150, 108), (140, 104, 82), (204, 176, 128), (120, 96, 80), (176, 140, 104), (150, 118, 96))
ROCK_DARK = (70, 56, 46)
ROOT = (96, 70, 46)
BONE_DARK = (176, 160, 124)
SHELL = (214, 186, 140)
STRING = (230, 80, 60)
LAMP = (255, 200, 120)
CHALK = (236, 236, 228)
SLATE = (46, 52, 50)
CANVAS = (214, 196, 150)
WOOD = (130, 96, 60)


def seep_pennant(pen, t):
    """The pennant at the head of the lookout's post."""
    TL.Cloth(t, 2907, 340, 25, 11, wave=2.2).draw(pen, [(0, 0), (1, .5), (0, 1)], STRING, ink=1.4)


def seep_lookout(c, _kit):
    """Support the lookout from the east bank of the seep."""
    post(c, 2904, 340, RIDGE_ROAD, 8, WOOD)
    brace = [(2864, 360), (2904, 406)]
    c.put(c.mask(lambda p: p.line(brace, 7)), scale(WOOD, 0.68))
    c.put(c.mask(lambda p: p.line([(2865, 358), (2905, 404)], 5)), WOOD)
    c.put(c.mask(lambda p: p.line([(2866, 359), (2905, 403)], 1.2)), scale(WOOD,1.32))
    c.put(c.mask(lambda p: [p.rect(2899,y,2909,y+5) for y in (359,401,460)]), (96,88,74))
    c.put(c.mask(lambda p: [p.ellipse(2904,y,1.5) for y in (361,403,462)]), (205,187,146))
    c.put(c.mask(lambda p: p.line([(2902, 372), (2902, 395), (2903, 430), (2902, 477)], .8)), scale(WOOD,0.67))
    # Its pennant moves: `ridge_seep_pennant`.


def sinkhole(c, k):
    x0, x1 = SINKHOLE
    g = RIDGE_ROAD
    hole = c.mask(box(x0, g, x1, g + 32))
    c.put(hole, ROCK_DARK)
    c.tone(hole * np.clip((c.y - g) / 32, 0, 1), -0.5)
    # Fractured stone at the lip, with roots tapering into the opening.
    c.put(c.mask(lambda p: [p.poly([(x0 + dx, g), (x0 + dx + w, g), (x0 + dx + w - 3, g + h), (x0 + dx + 3, g + h - 2)]) for dx,w,h in ((0,12,9),(13,9,6),(44,8,7),(53,11,13))]), STRATA[2])
    c.put(c.mask(lambda p: [p.line([(x0 + dx, g + 1), (x0 + dx + w - 2, g + 1)], 1.2) for dx,w in ((0,12),(13,9),(44,8),(53,11))]), STRATA[1])
    for i, (rx, ln) in enumerate(((x0 + 6, 26), (x0 + 22, 14), (x1 - 18, 22), (x1 - 6, 30))):
        bend = 3 if i % 2 else -3
        tapered(c, [(rx, g - 2), (rx + bend, g + ln * .4), (rx + bend * .5, g + ln * .75), (rx, g + ln)], 3.4, .65, ROOT)
        c.put(c.mask(lambda p: p.line([(rx + bend, g + ln * .4), (rx + bend * 2, g + ln * .62), (rx + bend * 2.5, g + ln * .72)], .8)), ROOT)
    c.put(c.mask(lambda p: [p.ellipse(x,g-3,10,5) for x in (x0-4,x1+4)]), MOSS)
    c.put(c.mask(lambda p: [p.ellipse(x+dx,g-2+dy,rx,ry) for x in (x0-4,x1+4) for dx,dy,rx,ry in ((-4,0,6,3),(2,-1,6,4),(5,0,4,2.5))]), MOSS)
    c.put(c.mask(lambda p: [p.line([(x-7,g-3),(x-3,g-6),(x+1,g-4)],1.2) for x in (x0-4,x1+4)]), scale(MOSS,1.3))


def ammonite(c, x, y, r):
    """A ribbed, planispiral ammonite preserved in its matrix."""
    c.put(c.mask(lambda p: p.ellipse(x,y,r)), BONE_DARK)
    c.put(c.mask(lambda p: p.ellipse(x-r*.035,y-r*.045,r*.91)), SHELL)
    # Successive curved ribs on the outer whorl, not straight radial spokes.
    ribs = [[(x+r*q*math.cos(a+.27*(1-q)), y+r*q*math.sin(a+.27*(1-q))) for q in np.linspace(.48,.94,8)] for a in np.linspace(0,2*math.pi,31,endpoint=False)]
    c.put(c.mask(lambda p: [p.line(pts,max(.6,r*.045)) for pts in ribs]), scale(SHELL,.62))
    c.put(c.mask(lambda p: [p.line([(xx+.65,yy-.65) for xx,yy in pts],max(.45,r*.02)) for pts in ribs]), scale(SHELL,1.15))
    spiral=[(x+r*.93*math.exp(-.22*t)*math.cos(t),y+r*.93*math.exp(-.22*t)*math.sin(t)) for t in np.linspace(0,16,125)]
    c.put(c.mask(lambda p: p.line(spiral,max(1,r*.067))), scale(SHELL,.49))
    c.put(c.mask(lambda p: p.line([(xx,yy-.6) for xx,yy in spiral],max(.5,r*.022))), scale(SHELL,1.2))
    c.put(c.mask(lambda p: p.ellipse(x,y,r*.09)), BONE_DARK)


def trilobite(c,x,y,s):
    c.put(c.mask(lambda p: p.poly([(x-s*.63,y-s*.71),(x-s*.42,y-s*.99),(x+s*.42,y-s*.99),(x+s*.63,y-s*.71),(x+s*.48,y+s*.48),(x+s*.25,y+s*.85),(x,y+s),(x-s*.25,y+s*.85),(x-s*.48,y+s*.48)])), BONE_DARK)
    c.put(c.mask(lambda p: p.ellipse(x,y-s*.71,s*.52,s*.27)), SHELL)
    segments=[(y-s*.36+i*s*.19,s*(.51-.035*i)) for i in range(7)]
    c.put(c.mask(lambda p: [p.poly([(x-w,yy),(x-w*.84,yy+s*.15),(x,yy+s*.2),(x+w*.84,yy+s*.15),(x+w,yy),(x,yy-s*.04)]) for yy,w in segments]), SHELL)
    c.put(c.mask(lambda p: p.ellipse(x,y+s*.06,s*.15,s*.76)), scale(SHELL,.82))
    c.put(c.mask(lambda p: [p.line([(x-w*.8,yy+s*.105),(x-w*.2,yy+s*.16),(x+w*.2,yy+s*.16),(x+w*.8,yy+s*.105)],.65) for yy,w in segments]),scale(SHELL,.68))
    c.put(c.mask(lambda p: [p.ellipse(x+sign*s*.29,y-s*.68,s*.085,s*.11) for sign in (-1,1)]), ROCK_DARK)
    c.put(c.mask(lambda p: p.line([(x-s*.15,y-s*.88),(x,y-s*.95),(x+s*.15,y-s*.88)],.8)), scale(SHELL,1.2))


def scaffold(c):
    """Draw the original walk surfaces and their joined timber supports."""
    lower_left, lower_right, lower_y = LOWER_DECK
    upper_left, upper_right, upper_y = UPPER_DECK
    levels=((lower_left, lower_right, lower_y, FLOOR, (900,984,1140,1328,1524)),(upper_left,upper_right,upper_y,lower_y,(984,1140)))
    for x0,x1,y,base,posts in levels:
        c.put(c.mask(lambda p: [p.rect(x,y,x+8,base) for x in posts]), scale(WOOD,.84))
        c.put(c.mask(lambda p: [p.rect(x+1,y+10,x+3,base) for x in posts]), scale(WOOD,1.25))
        braces=[[(left+7,y+12),(right+4,base-8)] for left,right in zip(posts,posts[1:])]
        c.put(c.mask(lambda p: [p.line(pts,7) for pts in braces]), scale(WOOD,.64))
        c.put(c.mask(lambda p: [p.line(pts,4) for pts in braces]), WOOD)
        c.put(c.mask(lambda p: [p.rect(x-1,base-5,x+9,base) for x in posts]), (94,86,73))
        c.put(c.mask(box(x0,y,x1,y+10)), scale(WOOD,.72))
        c.put(c.mask(box(x0,y,x1,y+7)), WOOD)
        c.put(c.mask(box(x0,y,x1,y+2)), mix(WOOD,CANVAS,.55))
        c.put(c.mask(lambda p: [p.line([(xx,y+2),(xx,y+7)],.8) for xx in range(x0+20,x1,38)]), scale(WOOD,.6))
        joints=[(x+4,yy) for x in posts for yy in (y+6,y+16,base-9)]
        c.put(c.mask(lambda p: [p.ellipse(x,yy,2.1) for x,yy in joints]), ROCK_DARK)
        c.put(c.mask(lambda p: [p.ellipse(x-.4,yy-.5,.75) for x,yy in joints]), CANVAS)


def exposed_skull(c):
    """Draw the skull in side view. Keep its lower edge above the chest."""
    crown = [
        (919, 224), (932, 213), (964, 210), (1000, 203), (1026, 187),
        (1060, 181), (1092, 186), (1124, 182), (1150, 197), (1168, 216),
        (1172, 235), (1161, 249), (1137, 254), (1109, 248), (1081, 255),
        (1048, 248), (1023, 252), (994, 248), (964, 253), (931, 249),
        (919, 240),
    ]
    jaw = [
        (930, 260), (960, 265), (1005, 268), (1046, 264), (1086, 255),
        (1127, 244), (1141, 251), (1124, 266), (1083, 274),
        (1048, 277), (1001, 276), (959, 272), (936, 268),
    ]
    matrix = [
        (910, 224), (924, 204), (990, 195), (1021, 174), (1101, 177),
        (1143, 173), (1173, 198), (1181, 237), (1157, 263), (1110, 280),
        (1022, 283), (943, 278), (921, 266), (904, 244),
    ]
    c.put(c.mask(lambda p: p.poly(matrix), blur=2), ROCK_DARK, 0.66)
    teeth = [(936, 8), (948, 10), (962, 9), (977, 7), (991, 8), (1005, 6), (1018, 6)]
    c.put(c.mask(lambda p: [
        p.poly([(x - 4, 246), (x + 5, 246), (x + 1, 252 + length)])
        for x, length in teeth
    ]), BONE_DARK)
    lower_bone = c.mask(lambda p: p.poly(jaw))
    upper_bone = c.mask(lambda p: p.poly(crown))
    c.put(lower_bone, BONE_DARK)
    c.put(upper_bone, mix(BONE, STRATA[3], 0.2))
    c.tone((lower_bone + upper_bone) * (c.noise("skull_grain", 90, 23, 3) - 0.5), 0.5)
    openings = [
        [(932, 229), (939, 222), (956, 222), (950, 230), (936, 234)],
        [(980, 222), (1007, 212), (1023, 209), (1019, 227), (998, 235), (983, 233)],
        [(1040, 201), (1059, 191), (1076, 198), (1082, 211), (1072, 226),
         (1056, 230), (1043, 221)],
        [(1096, 202), (1120, 195), (1132, 207), (1129, 222), (1112, 232),
         (1100, 225)],
    ]
    c.put(c.mask(lambda p: [p.poly(points) for points in openings]), ROCK_DARK)
    c.put(c.mask(lambda p: [
        p.line(points[-3:], 2.4) for points in openings
    ]), BONE_DARK)
    c.put(c.mask(lambda p: [
        p.line(crown[:8], 2),
        p.line([(1026, 243), (1052, 239), (1082, 240), (1101, 235), (1127, 241)], 3),
        p.line(jaw[:7], 1.6),
    ]), BONE)
    fractures = [
        [(969, 208), (972, 220), (967, 230), (976, 241), (974, 249)],
        [(1086, 186), (1090, 197), (1087, 215), (1093, 231), (1088, 245)],
        [(1146, 197), (1142, 213), (1150, 222), (1146, 236), (1154, 251)],
    ]
    c.put(c.mask(lambda p: [p.line(points, 1.3) for points in fractures]), BONE_DARK)


def beds(c, k):
    rng = c.rand("fossil_beds")
    rock = c.mask(box(16, 16, W - 16, FLOOR))
    # The strata: bands that dip to the east, each its colour and grain.
    dip = lambda: (c.x - 16) * 0.06
    bounds = [16, 70, 150, 230, 300, 390, 470, FLOOR]
    for i in range(len(bounds) - 1):
        band = rock * ((c.y - dip()) >= bounds[i] - 40) * ((c.y - dip()) < bounds[i + 1] - 40) if i else rock * ((c.y - dip()) < bounds[1] - 40)
        c.put(band, STRATA[i % len(STRATA)])
    lowest = rock * ((c.y - dip()) >= bounds[-2] - 40)
    c.put(lowest, STRATA[(len(bounds) - 2) % len(STRATA)])
    c.tone(rock * (c.noise("fossil_grain", 50, 14, 3) - 0.5), 0.18)
    for b in bounds[1:-1]:
        c.put(rock * c.mask(lambda p: p.line([(16, b - 40), (W - 16, b - 40 + (W - 32) * 0.06)], 1.4)), ROCK_DARK, 0.5)
    # Fine discontinuous sediment laminations follow the dipping strata.
    laminae=[]
    for band_y in (90,168,249,318,407,482):
        for x0 in range(25,1530,110):
            if rng.random()<.2:
                continue
            length=rng.uniform(45,104)
            laminae.append([(x0+t*length,band_y+(x0+t*length-16)*.06+1.3*math.sin(5*t)+rng.uniform(-.7,.7)) for t in np.linspace(0,1,8)])
    c.put(rock*c.mask(lambda p: [p.line(pts,1.05) for pts in laminae]), ROCK_DARK,.19)
    c.put(rock*c.mask(lambda p: [p.line([(x,y-1.4) for x,y in pts],.8) for pts in laminae]), CANVAS,.20)
    # The roof, darker; the shaft's daylight.
    c.tone(rock * np.clip((ROOF + 60 - c.y) / 60, 0, 1), -0.35)
    s0, s1 = SHAFT
    c.put(c.mask(box(s0, 16, s1, ROOF)), ROCK_DARK)
    c.light(c.mask(lambda p: p.poly([(s0, 16), (s1, 16), (s1 + 34, FLOOR), (s0 - 34, FLOOR)]), blur=12), (250, 240, 210), 0.24)
    # Fossils in the layers.
    ammonite(c, 210, 200, 34)
    ammonite(c, 1480, 150, 22)
    for i in range(5):
        trilobite(c, 600 + i * 40, 150 + i * 4, 10)
    # A pressed fern: opposed tapering pinnae attached to its rachis.
    stem = [(1300+t*90,330-t*60+12*math.sin(t*3)) for t in np.linspace(0,1,19)]
    c.put(c.mask(lambda p: p.line(stem,2)), ROCK_DARK,.85)
    fronds=[]
    for j,(x,y) in enumerate(stem[1:-1],1):
        length=15*(1-j/19)+3
        for sign in (-1,1):
            tip=(x+sign*length*.65+6,y+sign*length*.82-6)
            fronds.append([(x,y),(x+sign*length*.36+1,y+sign*length*.42),(tip[0],tip[1]),(x+sign*length*.49+5,y+sign*length*.25-5)])
    c.put(c.mask(lambda p: [p.poly(pts) for pts in fronds]), ROCK_DARK,.72)
    # Articulated fossil vertebrae and ribs along the existing seam.
    spine=[(560+i*34,262+10*math.sin(i/2.4)) for i in range(16)]
    c.put(c.mask(lambda p: p.line(spine,5)), BONE_DARK)
    ribs=[[(x,y+3),(x+8,y+11),(x+7,y+20),(x+2,y+27)] for x,y in spine[4:11]]
    c.put(c.mask(lambda p: [p.line(pts,4) for pts in ribs]), BONE_DARK)
    c.put(c.mask(lambda p: [p.line(pts,2) for pts in ribs]), BONE)
    c.put(c.mask(lambda p: [p.poly([(x-12,y-5),(x-10,y-8),(x-6,y-7),(x-4,y-4),(x+4,y-4),(x+7,y-8),(x+11,y-7),(x+12,y-4),(x+12,y+5),(x+8,y+8),(x+4,y+5),(x-4,y+5),(x-7,y+8),(x-11,y+6)]) for x,y in spine]), BONE_DARK)
    c.put(c.mask(lambda p: [p.poly([(x-10,y-4),(x-8,y-6),(x-4,y-3),(x+4,y-3),(x+8,y-6),(x+10,y-4),(x+10,y+3),(x+7,y+5),(x+4,y+3),(x-4,y+3),(x-8,y+5),(x-10,y+3)]) for x,y in spine]), BONE)
    c.put(c.mask(lambda p: [p.poly([(x-3,y-3),(x-1,y-8),(x+2,y-11),(x+4,y-9),(x+3,y-4)]) for x,y in spine[2:]]), BONE)
    c.put(c.mask(lambda p: p.poly([(518,253),(527,247),(543,248),(553,255),(552,264),(541,269),(524,267),(516,261)])), BONE_DARK)
    c.put(c.mask(lambda p: p.poly([(519,254),(527,249),(542,250),(550,256),(544,262),(520,261)])), BONE)
    c.put(c.mask(lambda p: (p.ellipse(540,254,3.7,3),p.ellipse(522,256,1.8,1.3),p.line([(520,264),(542,265),(549,260)],2))), ROCK_DARK)
    # The great skull half out of the wall over the scaffold.
    exposed_skull(c)
    # The survey scaffold (walked on), its string grid over the skull, lamps.
    scaffold(c)
    c.put(c.mask(lambda p: [p.line(pts,3) for pts in ([(920,150),(1200,150)],[(920,300),(1200,300)],[(920,150),(920,300)],[(1200,150),(1200,300)])]), scale(WOOD,.72))
    c.put(c.mask(lambda p: ([p.line([(x,150),(x,300)],.8) for x in range(940,1200,40)],[p.line([(920,y),(1200,y)],.8) for y in range(160,300,40)])), STRING)
    for lx in (930,1190):
        c.put(c.mask(lambda p: (p.rect(lx-4,121,lx+4,125),p.line([(lx,124),(lx,133)],3),p.poly([(lx-10,134),(lx+10,134),(lx+6,141),(lx-6,141)]))), ROCK_DARK)
        c.put(c.mask(lambda p: p.ellipse(lx,140,6,5)), LAMP)
        c.light(c.mask(lambda p: p.ellipse(lx,160,80,60),blur=14), LAMP,.22)
    # The geologist's table: core samples in their tray, a hammer, a lens.
    tx0, tx1 = 560, 760
    c.put(c.mask(lambda p: (p.rect(tx0, FLOOR - 50, tx1, FLOOR - 42), p.rect(tx0 + 8, FLOOR - 42, tx0 + 14, FLOOR), p.rect(tx1 - 14, FLOOR - 42, tx1 - 8, FLOOR))), WOOD)
    c.put(c.mask(box(tx0+6,FLOOR-43,tx1-6,FLOOR-38)), scale(WOOD,.68))
    c.put(c.mask(box(tx0+10,FLOOR-13,tx1-10,FLOOR-9)), scale(WOOD,.72))
    # Five separated, stratified drill cores in a divided wooden sample tray.
    cy=FLOOR-56
    c.put(c.mask(box(tx0+10,cy-9,tx0+128,cy+6)), scale(WOOD,.66))
    for j,col in enumerate(STRATA):
        c.put(c.mask(lambda p: [p.rect(tx0+14+i*22+seg*6,cy-5,tx0+20+i*22+seg*6,cy+1) for i in range(5) for seg in range(3) if (i+seg)%len(STRATA)==j]),col)
    c.put(c.mask(lambda p: [p.line([(tx0+14+i*22,cy-5),(tx0+31+i*22,cy-5)],1) for i in range(5)]), CANVAS)
    c.put(c.mask(lambda p: (p.line([(tx1-56,FLOOR-50),(tx1-55,FLOOR-62)],3),p.poly([(tx1-70,FLOOR-63),(tx1-50,FLOOR-63),(tx1-44,FLOOR-60),(tx1-51,FLOOR-56),(tx1-70,FLOOR-56)]))), (70,70,76))
    c.put(c.mask(lambda p: (p.ring(tx1-26,FLOOR-58,6,1.6),p.line([(tx1-22,FLOOR-54),(tx1-14,FLOOR-50)],2))), (150,120,70))
    # Her board of the layers: the top layer's dinosaurs crossed out and
    # written back in, crossed out, written back in.
    bx0, by0, bx1, by1 = 470, 330, 640, 450
    c.put(c.mask(box(bx0 - 6, by0 - 6, bx1 + 6, by1 + 6)), WOOD)
    c.put(c.mask(box(bx0, by0, bx1, by1)), SLATE)
    for i in range(6):
        y = by0 + 14 + i * 18
        c.put(c.mask(lambda p: p.rect(bx0 + 10, y, bx1 - 10, y + 1.2)), CHALK, 0.8)
    for i in range(4):
        y = by0 + 22 + i * 7
        c.put(c.mask(lambda p: p.line([(bx0 + 20 + i * 8, y), (bx0 + 60 + i * 8, y - 2)], 1.4)), CHALK)
        c.put(c.mask(lambda p: p.line([(bx0 + 16 + i * 8, y + 2), (bx0 + 64 + i * 8, y - 4)], 1.2)), (230, 120, 110))
    c.put(c.mask(lambda p: p.line([(bx1 - 50, by0 + 20), (bx1 - 30, by0 + 34), (bx1 - 14, by0 + 12)], 1.6)), CHALK)
    # The wheelbarrow and sieve sit on the original floor.
    c.put(c.mask(lambda p: (p.line([(1236,FLOOR-24),(1266,FLOOR-36),(1330,FLOOR-10)],4),p.line([(1280,FLOOR-17),(1275,FLOOR-2),(1292,FLOOR-2)],3))), ROCK_DARK)
    c.put(c.mask(lambda p: p.poly([(1260,FLOOR-40),(1340,FLOOR-40),(1326,FLOOR-14),(1270,FLOOR-14)])), (52,74,64))
    c.put(c.mask(lambda p: p.poly([(1264,FLOOR-37),(1336,FLOOR-37),(1324,FLOOR-18),(1272,FLOOR-18)])), (100,126,104))
    c.put(c.mask(lambda p: p.ellipse(1290,FLOOR-42,30,6)), STRATA[3])
    c.put(c.mask(lambda p: p.line([(1260,FLOOR-40),(1340,FLOOR-40)],2.5)), (142,153,126))
    c.put(c.mask(lambda p: p.ellipse(1330,FLOOR-10,9,9)), ROCK_DARK)
    c.put(c.mask(lambda p: (p.ring(1330,FLOOR-10,6,2),p.ellipse(1330,FLOOR-10,2))), (158,146,118))
    c.put(c.mask(lambda p: [p.line([(1330+6*math.cos(a),FLOOR-10+6*math.sin(a)),(1330,FLOOR-10)],1) for a in np.linspace(0,2*math.pi,6,endpoint=False)]), (158,146,118))
    mesh=c.mask(lambda p: p.ellipse(1400,FLOOR-30,19))
    c.put(mesh,(65,62,55),.65)
    c.put(mesh*c.mask(lambda p: ([p.line([(xx,FLOOR-50),(xx,FLOOR-10)],.65) for xx in range(1380,1421,4)],[p.line([(1380,yy),(1420,yy)],.65) for yy in range(FLOOR-50,FLOOR-9,4)])), (181,170,143))
    c.put(c.mask(lambda p: p.ring(1400,FLOOR-30,22,4)), scale(WOOD,.72))
    c.put(c.mask(lambda p: p.ring(1400,FLOOR-30,21,1)), CANVAS)
    # The way west, left open in the art: the cracked wall over it is a
    # breakable's look (`primeval_amber_props.py`), drawn under the scenery.
    c.alpha *= 1.0 - c.mask(box(16, FLOOR - 112, 48, FLOOR))


PIECES: Dict[str, Piece] = {
    "ridge_sinkhole": Piece((SINKHOLE[0] - 20, RIDGE_ROAD - 70, SINKHOLE[1] + 20, RIDGE_ROAD + 32), sinkhole),
    "ridge_seep_lookout": Piece((2858, 336, 2924, RIDGE_ROAD), seep_lookout, body=(2861.5, 340, 2922.25, RIDGE_ROAD)),
    "ridge_seep_pennant": TL.body((2904, 334, 2936, 358), TL.loop(seep_pennant), px=4, frames=12, frame_ms=90),
    "fossil_beds": Piece((16, 16, W - 16, FLOOR), beds),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
