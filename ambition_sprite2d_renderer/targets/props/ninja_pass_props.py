"""The Bamboo Pass (`ninja_bamboo_pass`, PvN dimension): out of the Ninja
Village, east of the cedar forest: the Shadow Clan's sparring ground, where
everyone who passes is an opponent.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/ninja_pass/make_specs.py`: the ground (y
832), the gorge (x 900..1400, its stream from y 912, its bed at 944), the
rope bridge (y 832), the ford stones, and the bamboo lookout's platforms
(x 1540..1700, y 704 and 576).

- `pass_bamboo`: a grove of bamboo, culms in three greens, leaves in
  sprays.
- `pass_bridge`: the gorge's rock walls, the stream at its foot, the rope
  bridge of planks across it.
- `pass_lookout`: a lookout of lashed bamboo, two platforms (the room's
  ladder beside them is the engine's Climbable), a conch on a hook.
- `pass_falls`: a small fall over mossed rock into a pool at the east wall,
  and by the path a row of stone jizo with red bibs.
- `pass_scoreboard`: the referee's tally board by the way in: the day's
  bouts counted in 正, the visitors' column a nought.

Everyday mountain things, drawn with care: no costume and no joke at the
culture's cost. Animations: ``idle``; the falls loop, other props are still. No drop shadows.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict

import numpy as np

from ...authoring.sheet_build import build_sheet
from ._district_props import Piece, draw, frame_size, targets
from ._toon_pen import path, poly, toon
from ._town_kit import Canvas, box, mix, scale
from .eureka_props import Batch, edge_line
from .ninja_village_props import MOSS, PAL, STONE, TIMBER, VERMILION

W, FLOOR = 2400, 832
GORGE = (900, 1400)
STREAM, BED = 912, 944
WATER_START = 960
STEP = (1340, 1390, 880)
FORD = ((960, 1056, 896), (1104, 1200, 912), (1248, 1328, 896))
LOOKOUT = (1540, 1700, (704, 576))
BAMBOO = ((96, 140, 70), (122, 160, 84), (78, 116, 60))
LEAF = (90, 138, 72)
ROCK = (104, 104, 98)
ROCK_DARK = (66, 66, 62)
WATER = (120, 170, 190)
ROPE = (190, 160, 110)
PLANK = (150, 112, 74)


def culm(b, x, top, w, colour):
    b.add(colour, 1.0, box(x - w / 2, top, x + w / 2, FLOOR))
    b.add(scale(colour, 0.7), 1.0, lambda p, x=x, w=w, top=top: [p.rect(x - w / 2 - 0.5, y, x + w / 2 + 0.5, y + 1.6) for y in np.arange(top + 30, FLOOR, 42)])
    b.add(mix(colour, (255, 255, 230), 0.3), 1.0, box(x - w / 2, top, x - w / 2 + 1.2, FLOOR))


def bamboo(c, k):
    rng = c.rand("bamboo")
    b = Batch(c)
    xs = sorted(rng.uniform(20, 860) for _ in range(70))
    for x in xs:
        culm(b, x, rng.uniform(310, 470), rng.uniform(7, 13), BAMBOO[int(rng.uniform(0, 3))])
    b.draw()
    sprays = []
    for x in xs:
        for _ in range(6):
            sx, sy = x + rng.uniform(-12, 12), rng.uniform(310, 700)
            sprays += [[(sx, sy), (sx + d * rng.uniform(14, 26), sy + rng.uniform(4, 14))] for d in (-1, 1)]
    c.put(c.mask(lambda p: [p.line(s, 3.4) for s in sprays]), LEAF)
    c.put(c.mask(lambda p: [p.line(s, 1.2) for s in sprays[::3]]), mix(LEAF, (255, 255, 220), 0.3))


def ford_stone(c, left, right, top):
    """Draw each top at its landing height."""
    c.put(c.mask(lambda p: p.poly([(left, top), (right, top), (right - 4, top + 10),
                                  (right - 12, BED), (left + 11, BED), (left + 4, top + 13)])), ROCK_DARK)
    c.put(c.mask(lambda p: p.poly([(left, top), (right, top), (right - 4, top + 10),
                                  (left + 15, top + 19), (left + 4, top + 10)])), ROCK)
    c.put(c.mask(box(left, top, right, top + 3)), MOSS)
    c.put(c.mask(box(left + 5, top, right - 5, top + 1)), (196, 200, 170))


def bridge(c, k):
    g0, g1 = GORGE
    # The gorge's walls of rock, the stream at its foot.
    for x0, x1 in ((g0 - 20, g0 + 16), (g1 - 16, g1 + 20)):
        wall = c.mask(lambda p: p.poly([(x0, FLOOR), (x1, FLOOR), (x1 + (8 if x0 < g0 else -8), BED + 16), (x0, BED + 16)]))
        c.put(wall, ROCK)
        c.tone(wall * (c.noise(("gorge", x0), 4, 10, 3) - 0.5), 0.35)
    c.put(c.mask(box(g0 + 10, FLOOR, g1 - 10, STREAM)), (40, 46, 42), 0.6)
    c.put(c.mask(lambda p: p.poly([(912, BED), (912, BED - 10), (936, BED - 7),
                                  (960, BED - 3), (960, BED)])), ROCK_DARK)
    water = c.mask(box(WATER_START, STREAM, g1 - 10, BED))
    c.put(water, WATER, 0.85)
    c.tone(water * np.clip((c.y - STREAM) / 60, 0, 1), -0.35)
    c.put(c.mask(lambda p: [p.ellipse(x, STREAM + 1, 16, 1.2) for x in range(WATER_START + 24, g1 - 30, 70)]), (230, 240, 245), 0.7)
    for left, right, top in (*FORD, STEP):
        ford_stone(c, left, right, top)
    # The rope bridge: planks hung from two ropes, posts at each end.
    planks = c.mask(lambda p: [p.rect(x, FLOOR - 1, x + 14, FLOOR + 5) for x in range(g0 - 10, g1 + 10, 18)])
    c.put(planks, PLANK)
    for x in (g0 - 24, g1 + 18):
        c.put(c.mask(box(x, FLOOR - 52, x + 7, FLOOR)), TIMBER)
    for h in (46, 26):
        pts = [(g0 - 20 + t * (g1 - g0 + 40), FLOOR - h + 10 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 30)]
        c.put(c.mask(lambda p: p.line(pts, 2.0)), ROPE)
    c.put(c.mask(lambda p: [p.line([(x, FLOOR - 26 + 10 * math.sin((x - g0 + 20) / (g1 - g0 + 40) * math.pi)), (x, FLOOR)], 1.0) for x in range(g0, g1, 36)]), ROPE)
    c.put(c.mask(box(914, 792, 919, 824)), TIMBER)
    c.put(c.mask(box(986, 792, 991, 824)), TIMBER)
    c.put(c.mask(box(906, 773, 1002, 801)), TIMBER)
    c.put(c.mask(box(910, 774, 998, 776)), PLANK)
    c.put(c.mask(lambda p: p.poly([(920, 781), (934, 781), (927, 791)])), ROPE)


def signal_conch(pen):
    """The watch's conch, which hangs on its cord from a peg in the post."""
    x, y = LOOKOUT[0] + 16, LOOKOUT[2][1] - 46
    shell = (236, 214, 190)
    for d in (f"M {x},{y} L {x + 9},{y + 21}", f"M {x},{y} L {x + 25},{y + 19}"):
        pen.line(d, 2.6)
        pen.line(d, 1.2, (176, 58, 48))
    pen.shape(f"M {x - 10},{y - 1.6} h 15 v 3.4 h -15 Z", (120, 84, 54), ink=1.2, shade=0, lit=0)
    # The whorls run to a point at the left, with the brass mouthpiece on it.
    body = path([(x - 1, y + 27), (x + 8, y + 19), (x + 20, y + 15), (x + 31, y + 18), (x + 34, y + 27), (x + 27, y + 36), (x + 15, y + 36), (x + 6, y + 31)], close=True)

    def whorls():
        for q in (7, 14):
            pen.line(path([(x + q + 2, y + 17), (x + q - 2, y + 26), (x + q + 3, y + 36)]), 1.2, (168, 124, 104))

    pen.shape(body, shell, ink=1.8, shade=(2.5, 3), lit=1.2, marks=whorls)
    pen.shape(path([(x + 31, y + 21), (x + 28, y + 30), (x + 18, y + 33), (x + 23, y + 25)], close=True), (214, 138, 122), ink=1.2, shade=0, lit=0)
    pen.shape(poly([(x - 6, y + 25), (x + 1, y + 24.6), (x + 2, y + 29.4), (x - 6, y + 29)]), (214, 168, 74), ink=1.2, shade=0, lit=0)


def lookout(c, k):
    x0, x1, (low, high) = LOOKOUT
    b = Batch(c)
    for x in (x0 + 6, x1 - 10):
        culm(b, x, high - 60, 8, BAMBOO[0])
    b.draw()
    for y in (low, high):
        c.put(c.mask(box(x0, y, x1, y + 8)), BAMBOO[1])
        c.put(c.mask(lambda p: [p.rect(x, y, x + 1, y + 8) for x in range(x0, x1, 9)]), scale(BAMBOO[1], 0.7))
        edge_line(c, x0, x1, y, BAMBOO[1], 3)
        c.put(c.mask(lambda p: [p.line([(x, y + 8), (x + 6, y + 14)], 1.4) for x in (x0 + 6, x1 - 12)]), ROPE)
    c.put(c.mask(lambda p: (p.line([(x0 + 10, FLOOR), (x1 - 14, low + 8)], 2.4), p.line([(x1 - 14, FLOOR), (x0 + 10, low + 8)], 2.4))), BAMBOO[2])
    toon(signal_conch, (38, 26, 34), (70, 54, 96), (255, 250, 236))(c, k)


FALLS_ROWS = [("idle", 12, 90)]
FALLS_MOTION_FRAME = (2144, 410, 2378, FLOOR)
# The water rolls over a lip, narrows in free fall, then spreads on impact.
FALLS_CURVE = (
    (0.0, 2242, 2286), (0.05, 2234, 2291),
    (0.17, 2230, 2289), (0.40, 2233, 2286),
    (0.65, 2229, 2289), (0.86, 2225, 2294),
    (1.0, 2216, 2304),
)
FALLS_TOP, FALLS_BOTTOM = 433, FLOOR - 27
FALLS_POOL = (2260, FLOOR - 16, 108, 16)


def _fall_point(t, across):
    """Sample a longitudinal streamline in room coordinates."""
    u = float(np.clip(t, 0.0, 1.0))
    knots = [a[0] for a in FALLS_CURVE]
    left = np.interp(u, knots, [a[1] for a in FALLS_CURVE])
    right = np.interp(u, knots, [a[2] for a in FALLS_CURVE])
    return (float(left + (right - left) * across),
            FALLS_TOP + (FALLS_BOTTOM - FALLS_TOP) * u)


def _fall_mask(c):
    return c.mask(lambda p: p.poly(
        [_fall_point(t, 0.0) for t in np.linspace(0, 1, 50)] +
        [_fall_point(t, 1.0) for t in np.linspace(1, 0, 50)]))


def _falls_statues(c):
    """Small weathered stone figures with folded hands and cloth bibs."""
    ink = (67, 70, 65)
    for i, x in enumerate((1900, 1940, 1980)):
        h = 46 - (i % 2) * 6
        y = FLOOR - h
        # A modest plinth, rounded shoulders and a separate head.
        c.put(c.mask(lambda p: p.poly([(x-13,FLOOR-5),(x+13,FLOOR-5),
                                       (x+12,FLOOR),(x-12,FLOOR)])), ink)
        c.put(c.mask(box(x-11.5, FLOOR-4, x+11.5, FLOOR-1)), (126, 128, 117))
        body = c.mask(lambda p: p.poly([(x-9,y+16),(x+9,y+16),
            (x+12,y+24),(x+13,FLOOR-6),(x-13,FLOOR-6),(x-12,y+24)]))
        c.put(body, ink)
        c.put(body * c.mask(lambda p: p.poly([(x-8,y+18),(x+8,y+18),
            (x+10,y+26),(x+10,FLOOR-7),(x-10,FLOOR-7),(x-10,y+26)])), STONE)
        c.put(c.mask(lambda p: p.ellipse(x, y+10, 10.6, 11.4)), ink)
        c.put(c.mask(lambda p: p.ellipse(x, y+9.5, 9.3, 10)), (170,169,154))
        c.put(c.mask(lambda p: p.line([(x-6,y+8),(x-4,y+9.5),(x-2,y+8.5)],0.9)), ink)
        c.put(c.mask(lambda p: p.line([(x+2,y+8.5),(x+4,y+9.5),(x+6,y+8)],0.9)), ink)
        c.put(c.mask(lambda p: p.line([(x,y+10),(x-0.8,y+12)],0.8)), (119,121,110))
        c.put(c.mask(lambda p: p.line([(x-2,y+14),(x,y+14.7),(x+2,y+14)],0.8)), ink)
        # Folded cloth, not painted stone. Rounded bib hem and a neck tie.
        bib = [(x-10,y+19),(x-6,y+18),(x,y+20),(x+6,y+18),(x+10,y+19),
               (x+8,y+28),(x+4,y+34),(x,y+35),(x-4,y+34),(x-8,y+28)]
        c.put(c.mask(lambda p: p.poly(bib)), (130,49,37))
        c.put(c.mask(lambda p: p.poly([(x-9,y+20),(x,y+22),(x+9,y+20),
                                       (x+6,y+28),(x,y+33),(x-6,y+28)])), VERMILION)
        c.put(c.mask(lambda p: p.line([(x-8,y+21),(x,y+23),(x+8,y+21)],0.8)), (231,125,88))
        c.put(c.mask(lambda p: p.line([(x-8,y+29),(x-6,FLOOR-8)],0.9)), (102,103,96))
        c.put(c.mask(lambda p: p.line([(x+8,y+29),(x+6,FLOOR-8)],0.9)), (102,103,96))
        c.put(c.mask(lambda p: p.ellipse(x-2,FLOOR-12,2.4,3.6)), (183,181,166))
        c.put(c.mask(lambda p: p.ellipse(x+2,FLOOR-12,2.4,3.6)), (183,181,166))
    # Smooth pebbles set at the feet of the figures.
    stones = [(1917,3,3.8,2.8),(1925,2.8,3,2.5),(1962,3,4,2.8), (1997,2.5,2.9,2.3)]
    c.put(c.mask(lambda p: [p.ellipse(x,FLOOR-y,rx,ry) for x,y,rx,ry in stones]), (102,106,99))
    c.put(c.mask(lambda p: [p.ellipse(x-0.5,FLOOR-y-0.6,rx*0.65,ry*0.55) for x,y,rx,ry in stones]), (171,173,157))


def _falls_static(c, k):
    """Rock strata, moss, statues and the fixed body of the water."""
    # Keep the mass at the east edge of the room. Broken, sloping ledges
    # give the cliff a readable natural silhouette, not a projected side face.
    outline = [(2136,FLOOR),(2145,742),(2157,672),(2152,624),(2168,594),
               (2163,545),(2188,515),(2183,490),(2210,466),(2221,448),
               (2242,426),(2287,418),(2308,420),(2334,408),(2360,404),
               (2384,400),(2384,FLOOR)]
    rock = c.mask(lambda p: p.poly(outline))
    c.put(rock, (79,83,78))
    # Broad exposed strata are separated by irregular fissures. The faces
    # are kept flat and close in value, with sparse chipped highlights.
    seams = [
        [(2157,552),(2195,536),(2220,542),(2256,524),(2310,533),(2354,516),(2385,520)],
        [(2152,621),(2190,605),(2220,614),(2268,597),(2304,605),(2346,588),(2385,597)],
        [(2146,700),(2185,684),(2215,691),(2254,674),(2300,682),(2352,664),(2385,674)],
        [(2139,771),(2185,753),(2222,762),(2268,745),(2312,751),(2355,738),(2385,747)],
    ]
    tops = [[(2163,482),(2204,458),(2242,426),(2290,418),(2330,410),(2385,399)]] + seams
    for i,(a,b) in enumerate(zip(tops, seams + [[(2130,FLOOR),(2386,FLOOR)]])):
        band = rock * c.mask(lambda p: p.poly(a + b[::-1]))
        c.put(band, [(120,122,109),(107,113,104),(119,121,111),(99,106,100),(112,116,105)][i])
    c.tone(rock * (c.noise("falls_rock", 13, 22, 2) - 0.5), 0.13)
    c.put(rock * c.mask(lambda p: [p.line(s,2.5) for s in seams]), (68,76,70), 0.92)
    c.put(rock * c.mask(lambda p: [p.line([(x,y+3) for x,y in s],1.2) for s in seams]), (157,159,137),0.65)
    cracks = [[(2197,538),(2202,563),(2190,583),(2195,605)],
              [(2331,418),(2321,452),(2338,479),(2327,524)],
              [(2350,591),(2336,620),(2344,643),(2337,669)],
              [(2187,687),(2182,715),(2198,737),(2190,752)],
              [(2312,752),(2320,776),(2308,798),(2312,830)]]
    c.put(rock*c.mask(lambda p: [p.line(s,1.8) for s in cracks]), (70,78,72),0.9)
    # Moss follows the rock's seams and lip. Uneven tufts break the long
    # straight lines while the rest of the stone remains legible.
    rng = c.rand("falls_moss_ledge")
    ledges = [([(2174,536),(2205,531),(2224,540)], 5),
              ([(2161,613),(2191,599),(2218,610)], 6),
              ([(2150,692),(2186,679),(2220,688)], 5),
              ([(2143,766),(2184,750),(2210,758)], 6),
              ([(2300,418),(2340,405),(2378,402)], 5),
              ([(2306,532),(2353,514),(2381,518)], 6),
              ([(2310,604),(2346,586),(2381,595)], 5),
              ([(2307,681),(2351,661),(2381,672)], 7),
              ([(2312,750),(2355,735),(2381,744)], 6)]
    moss = []
    for pts, radius in ledges:
        for (ax,ay),(bx,by) in zip(pts,pts[1:]):
            for t in np.linspace(0,1,max(2,int(math.hypot(bx-ax,by-ay)/5))):
                if rng.random() < 0.16:
                    continue
                moss.append((ax+(bx-ax)*t,ay+(by-ay)*t+rng.uniform(-2.0,3),
                             rng.uniform(3,8),rng.uniform(2,radius)))
    c.put(rock*c.mask(lambda p: [p.ellipse(x,y,rx,ry) for x,y,rx,ry in moss]), (59,91,65))
    c.put(rock*c.mask(lambda p: [p.ellipse(x-0.6,y-1.4,rx*0.8,ry*0.65) for x,y,rx,ry in moss]), MOSS)
    c.put(rock*c.mask(lambda p: [p.ellipse(x-1,y-2,rx*0.42,ry*0.34) for x,y,rx,ry in moss[::3]]), (131,155,87))
    # Isolated damp patches and a few fern-like sprays near the bank.
    for x, y in ((2201,477),(2179,562),(2344,467),(2361,636),(2182,719),(2316,781)):
        blobs = [(x+rng.uniform(-8,8), y+rng.uniform(-4,5), rng.uniform(3,8),rng.uniform(2,5)) for _ in range(8)]
        c.put(rock*c.mask(lambda p: [p.ellipse(a,b,r,h) for a,b,r,h in blobs]), (66,99,72),0.9)
        c.put(rock*c.mask(lambda p: [p.ellipse(a-1,b-1,r*0.55,h*0.55) for a,b,r,h in blobs[::2]]), MOSS)
    for x,y in ((2165,614),(2178,752),(2341,587),(2359,735)):
        stems = [[(x,y),(x+dx*0.55,y-6),(x+dx,y-13+abs(dx)*0.45)] for dx in (-9,-5,0,5,9)]
        c.put(rock*c.mask(lambda p: [p.line(stem,1.4) for stem in stems]), (56,90,62))
        c.put(rock*c.mask(lambda p: [p.line(stem[1:],0.8) for stem in stems]), (151,173,102))
    # The wet channel darkens the stone around the falling water.
    c.put(rock*c.mask(lambda p: p.poly([(2227,432),(2298,424),(2305,593),
        (2300,721),(2320,FLOOR),(2201,FLOOR),(2218,690),(2219,560)])), (60,90,91),0.7)
    # Fixed pale-blue water body; broken, narrow lanes are a colour cue,
    # not the animation itself. They follow the stream's changing width.
    fall = _fall_mask(c)
    c.paint(fall,c.ramp([(FALLS_TOP,(166,216,226)),(500,(92,168,190)),
                         (690,(110,188,204)),(FALLS_BOTTOM,(177,225,232))]))
    for a,b,col in [(0.03,0.13,(194,231,236)),(0.22,0.34,(146,208,219)),
                    (0.53,0.66,(185,225,230)),(0.82,0.92,(83,151,178))]:
        def lane(t, u):
            return _fall_point(t,u+0.022*math.sin(math.tau*(2*t+a)))
        path = [lane(t,a) for t in np.linspace(0,1,35)] + [lane(t,b) for t in np.linspace(1,0,35)]
        c.put(fall*c.mask(lambda p: p.poly(path)),col,0.8)
    c.put(c.mask(lambda p: p.line([(2240,434),(2254,430),(2270,429),(2287,432)],3.0)), (216,244,246))
    # The pool touches the original floor, with a rocky rim and a lighter
    # central patch where the water arrives.
    px,py,rx,ry = FALLS_POOL
    c.put(c.mask(lambda p: p.ellipse(px,py,rx+4,ry)), (64,84,82))
    pool = c.mask(lambda p: p.ellipse(px,py,rx,ry))
    c.paint(pool,c.ramp([(py-ry,(85,142,163)),(py,(123,189,202)),(py+ry,(74,132,155))]))
    c.put(pool*c.mask(lambda p: p.ellipse(px,py-7,43,8)), (164,218,225),0.85)
    # Pebbles are fixed; the spreading ripples pass behind the banks.
    for side in (-1,1):
        for j in range(5):
            x = px + side*(73 + j*6)
            y = FLOOR-5-(j%3)*3
            r = 4+(j%2)*2
            c.put(c.mask(lambda p: p.ellipse(x,y,r,3.7)), (76,89,80))
            c.put(c.mask(lambda p: p.ellipse(x-0.8,y-1,r*0.8,2.2)), (133,143,121))
    _falls_statues(c)


def _draw_falls_motion(c, phase):
    """Periodic flow: downward acceleration, impact foam and outward ripples."""
    phase %= 1.0
    fall = _fall_mask(c)
    # Longer streaks near the bottom suggest acceleration. Every particle
    # completes an integer number of cycles and fades at each wrap.
    rng = np.random.default_rng(2819)
    streaks = [[[] for _ in range(4)] for _ in range(3)]
    for j in range(44):
        across = rng.uniform(0.05,0.95)
        offset = rng.random()
        base_length = rng.uniform(0.028,0.075)
        u = (phase*(1+(j%4==0)) + offset) % 1.0
        t = 0.15*u + 0.85*u*u
        length = base_length + 0.065*t
        a = across
        pts = [_fall_point(t+length*i/8,a+0.012*math.sin(math.tau*(u+i/24+j*0.09))) for i in range(9)]
        # Ease in and out before a streak wraps back to the lip.
        opacity = min(1.0,u*12,(1-u)*10)
        level = min(3,int(opacity*4))
        if t < 0.985 and opacity > 0.07:
            streaks[j%3][level].append(pts)
    for i, (col,width,opacity) in enumerate([((231,251,251),1.5,0.9),((206,238,243),2.2,0.76),((72,145,177),1.3,0.67)]):
        for level, paths in enumerate(streaks[i]):
            if paths:
                c.put(fall*c.mask(lambda p: [p.line(s,width) for s in paths]),col,opacity*(level+1)/4)
    # Unsteady white threads at the edge of the continuous fall.
    for i,a in enumerate((0.035,0.94)):
        pts = [_fall_point(t, a+0.019*math.sin(math.tau*(3*t-phase+i*0.4))) for t in np.linspace(0,1,64)]
        c.put(fall*c.mask(lambda p: p.line(pts,1.4)),(222,248,248),0.82)
    px,py,rx,ry = FALLS_POOL
    pool = c.mask(lambda p: p.ellipse(px,py,rx,ry))
    for j in range(3):
        t=(phase+j/3)%1.0
        a=17+75*t
        b=1.6+9*t
        rim=[(px+a*math.cos(s),py-2+b*math.sin(s)) for s in np.linspace(0.13,math.pi-0.13,44)]
        c.put(pool*c.mask(lambda p: p.line(rim,1.5)),(213,246,248),0.83*(1-t))
    # The plunge generates a persistent irregular crown of foam, plus
    # short ballistic spray droplets. Only the water changes each frame.
    foam=[]
    for j in range(13):
        x=px-39+j*6.5
        y=FALLS_BOTTOM+4+2.4*math.sin(math.tau*(phase+j*0.23))
        foam.append((x,y,5.2+2.5*math.sin(math.tau*(phase+j*0.37)),3.2))
    c.put(c.mask(lambda p: [p.ellipse(x,y,rx,ry) for x,y,rx,ry in foam]),(201,239,244),0.84)
    c.put(c.mask(lambda p: [p.ellipse(x,y-1,rx*0.65,ry*0.56) for x,y,rx,ry in foam]),(244,255,254),0.85)
    for j in range(18):
        t=(phase*(1+(j%4==0))+j*0.61803398875)%1.0
        side=-1 if j%2 else 1
        x=px+side*(10+(j%7)*4+(12+j%5*4)*t)
        y=FALLS_BOTTOM+4-(17+(j%5)*5)*4*t*(1-t)
        opacity=0.85*math.sin(math.pi*t)
        c.put(c.mask(lambda p: p.ellipse(x,y,0.8+j%3*0.4,1.2+j%3*0.55)),(230,250,251),opacity)


def falls(c, k):
    """Complete waterfall at phase zero for static room previews."""
    _falls_static(c,k)
    _draw_falls_motion(c,0.0)


def _falls_motion(phase, px):
    x0,y0,x1,y1 = FALLS_MOTION_FRAME
    c = Canvas("pass_falls_motion",x1-x0,y1-y0,origin=(x0,y0),ppu=px)
    _draw_falls_motion(c,phase)
    return c.image()


def _publish_falls(out_dir, **opts):
    """Bake the existing prop's idle loop without redrawing its static cliff."""
    del opts
    name = "pass_falls"
    piece = PIECES[name]
    fw,fh = frame_size(piece)
    x0,y0,_,_ = piece.frame
    mx,my,_,_ = FALLS_MOTION_FRAME
    offset = (round((mx-x0)*piece.px),round((my-y0)*piece.px))
    static = draw(name,Piece(piece.frame,_falls_static,px=piece.px),PAL)

    def render_frame(anim,i,n):
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        image = static.copy()
        image.alpha_composite(_falls_motion(i/n,piece.px),offset)
        return image

    def frame_meta(anim,i,n):
        return {"anchors":{"foot":{"x":fw/2,"y":float(fh)}},
                "forward":{"x":0.0,"y":-1.0},"angle_deg":0.0}

    outputs = build_sheet(target=name,rows=FALLS_ROWS,render_fn=render_frame,
                          out_dir=Path(out_dir),frame_size=(fw,fh),
                          frame_meta_fn=frame_meta,auto_crop=False,
                          actor_metadata=TARGETS[name]["actor_metadata"])
    return [outputs[key] for key in ("canonical","canonical_transparent","spritesheet",
                                     "yaml","ron","actor","preview")]


def scoreboard(c, k):
    """The referee's tally board by the way in: a board of bamboo slats on
    two posts, the day's bouts counted in 正, the visitors' column
    a nought."""
    x0, x1, top = 214, 286, FLOOR - 96
    c.put(c.mask(lambda p: [p.rect(x, top - 6, x + 5, FLOOR) for x in (x0 + 4, x1 - 9)]), TIMBER)
    board = c.mask(box(x0, top, x1, top + 54))
    c.put(board, (200, 180, 130))
    c.put(board * c.mask(lambda p: [p.rect(x, top, x + 1, top + 54) for x in range(x0 + 6, x1, 6)]), (170, 150, 104))
    c.put(c.mask(lambda p: p.rect(x0 + 44, top + 4, x0 + 45.2, top + 50)), TIMBER)
    # The day's bouts counted in 正, five strokes to the character.
    marks = []
    for g in range(3):
        cx, cy = x0 + 10 + g * 11, top + 8
        marks += [[(cx - 4, cy), (cx + 4, cy)], [(cx, cy), (cx, cy + 12)], [(cx, cy + 6), (cx + 3.5, cy + 6)],
                  [(cx - 3, cy + 5), (cx - 3, cy + 12)], [(cx - 5, cy + 12), (cx + 5, cy + 12)]]
    c.put(c.mask(lambda p: [p.line(m, 1.0) for m in marks]), (30, 26, 24))
    c.put(c.mask(lambda p: p.rect(x0 + 8, top + 34, x0 + 30, top + 36)), VERMILION)
    c.put(c.mask(lambda p: p.ring(x0 + 59, top + 30, 6, 1.4)), (30, 26, 24))


PIECES: Dict[str, Piece] = {
    "pass_scoreboard": Piece((200, FLOOR - 110, 300, FLOOR), scoreboard),
    "pass_bamboo": Piece((0, 300, 880, FLOOR), bamboo),
    "pass_bridge": Piece((870, 770, 1430, 960), bridge),
    "pass_lookout": Piece((1530, 500, 1740, FLOOR), lookout),
    "pass_falls": Piece((1880, 390, W, FLOOR), falls),
}

TARGETS = targets(PIECES, PAL)
TARGETS["pass_falls"].update(render=_publish_falls, rows=FALLS_ROWS)

__all__ = ["PIECES", "TARGETS"]
