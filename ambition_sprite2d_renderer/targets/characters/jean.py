"""Jean: Garrett's mother, an enormous sauropod in her good shawl.

She is flat cartoon art from the shared pen (``authoring.toon_pen``): one thick
even contour, flat colour, one hard shade. The maintainer's rulings
(2026-12-26): she must look like the rest of the game, so keep large calm
areas and few marks, no traced or unsteady lines, and no bow on her back. Her
far legs have the colour of her near legs. An open mouth has lips all round it:
it is never a gap with only its far side drawn. She
lost her son: her resting face is soft, not a grin, and she has a forlorn face
for when he is spoken of and a tender one for his child. Her
size in the game is open, and it is a number of the catalog.

Each ``Piece`` is drawn once, in the coordinates of the standing figure, and
turns on its pivot. There are four drawings of her: side, front, back, and the
three-quarter one of a turn.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from PIL import Image

from ...authoring.part_scene import PartScene
from ...authoring.portrait import PortraitClip, write_portrait_sheet
from ...authoring.rig import add, rotate_point, sub
from ...authoring.surface_gait import Gait
from ...authoring.toon_pen import Toon, oval, path, poly
from ._precious_metals import clock, publish, track

TARGET_NAME = 'jean'
FRAME_SIZE = (720, 640)
#: The drawings stand on y = 556. The frame has room over that for a laugh.
DROP, FLOOR = 56., 556.
BODY_BOX = (190, 84, 530, 612)
MIDDLE = (BODY_BOX[0]+BODY_BOX[2])/2
ROWS = [('idle', 32, 90), ('walk', 28, 62), ('turnaround', 9, 60), ('talk', 20, 80), ('talk_happy', 20, 80), ('notice', 12, 70),
        ('celebrate', 26, 70), ('concerned', 24, 90), ('disapprove', 24, 90), ('affection', 30, 90), ('hit', 8, 70),
        ('forlorn', 36, 100), ('talk_sad', 24, 100), ('tender', 32, 90), ('talk_tender', 20, 90),
        ('sleep_start', 14, 48), ('sleep', 32, 130), ('wake', 12, 50),
        ('front', 32, 90), ('idle_back', 32, 90), ('walk_toward', 28, 62), ('walk_away', 28, 62)]
STROLL = Gait(stride=52., stance=.66, lift=15., swing='smoothstep_sine')

INK, W = (38, 22, 36), 4.6
SKIN, SKIN_D, SKIN_L = (176, 146, 154), (142, 112, 128), (200, 174, 176)
CREAM, CREAM_D = (246, 220, 178), (220, 180, 140)
PLUM, PLUM_D, PLUM_L = (140, 38, 78), (100, 24, 58), (170, 62, 102)
LINEN, LINEN_D = (250, 236, 212), (216, 190, 170)
GOLD, GOLD_D, GOLD_L = (242, 178, 48), (196, 124, 36), (255, 228, 140)
SPOT, BLUSH, LID, BROW, MAUVE, NAIL = (136, 106, 126), (222, 136, 136), (158, 104, 132), (120, 66, 92), (166, 84, 128), (255, 240, 214)


# The hand.

def runs(*segments):
    """A closed shape of smooth runs that meet in corners."""
    return ' L'.join(path(s)[1:] if i else path(s) for i, s in enumerate(segments))+' Z'


def ring(points):
    return path(points, close=True)


def line(t, points, width=2.6, colour=INK):
    t.line(path(points), width, colour)


def leaf(t, at, degrees, length, width, colour):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    f = lambda a, b: (at[0]+a*c-b*s, at[1]+a*s+b*c)
    t.fill(runs([f(0, 0), f(length*.16, width*.36), f(length*.45, width/2), f(length, 0)], [f(length, 0), f(length*.45, -width/2), f(length*.16, -width*.36), f(0, 0)]), colour)


def spray(t, at, size, colour, lean=0.):
    """Three leaves. It is the only pattern on her clothes."""
    t.fill(oval(*at, size*.13), colour)
    for turn, k, w in ((0, 1., .40), (-54, .76, .34), (54, .76, .34)):
        leaf(t, at, turn+lean-90, size*k, size*w, colour)


def blossom(t, x, y, r):
    for k in range(5):
        leaf(t, (x, y), 72*k-90, r, r*.72, GOLD)
    t.fill(oval(x, y, r*.22), PLUM_D)


def cloth(t, d, colour=PLUM, dark=PLUM_D, *, shade=(6, 6), marks=None, ink=W, light=None, lit=0):
    t.shape(d, colour, ink=ink, shade=shade, lit=lit, marks=marks, dark=dark, light=light)


@dataclass(frozen=True)
class Piece:
    pivot: tuple[float, float]
    #: What the drawing covers: left, top, right, bottom.
    box: tuple[float, float, float, float]
    draw: Callable
    parent: str | None = None


# The side.

def leg(x, top, far=False):
    w = 54 if far else 67

    def draw(t):
        def sole():
            t.fill(poly([(x-20, 541), (x+w+24, 541), (x+w+24, 570), (x-20, 570)]), CREAM)
        t.shape(runs([(x+4, top), (x+3, 500), (x-3, 526), (x-6, 543), (x+1, 556)], [(x+1, 556), (x+w+6, 556)], [(x+w+6, 556), (x+w+13, 545), (x+w+7, 527), (x+w-2, 505), (x+w-4, top)]),
                SKIN, ink=W, shade=(-9, 0), lit=0, marks=sole, dark=SKIN_D)
        for k in (.40, .71, 1.0):
            a = x+w*k
            t.shape(f'M {a-8.6},555 L {a-8.6},548 A 8.6,8.6 0 0 1 {a+8.6},548 L {a+8.6},555 Z', NAIL, ink=2.8, shade=0, lit=0)
    return draw


def tail(t):
    def marks():
        t.fill(runs([(20, 541), (90, 521), (160, 497), (215, 463), (270, 410)], [(300, 560), (20, 560)]), CREAM)
        for x, y, r in ((204, 418, 8), (168, 446, 8), (134, 475, 7), (102, 501, 5.4)):
            t.fill(oval(x, y, r, r*.82), SPOT)
    t.shape(runs([(262, 360), (206, 394), (152, 444), (96, 493), (40, 527)], [(40, 527), (42, 539), (60, 545), (120, 543), (190, 527), (290, 480)]), SKIN, ink=W, shade=(0, 8), lit=0, marks=marks, dark=SKIN_D)


def skirt(t):
    def marks():
        t.line(path([(170, 497), (290, 497), (410, 480)]), 9, GOLD)
        for a, b, c in (((244, 390), (240, 455), (236, 512)), ((292, 390), (291, 455), (289, 512)), ((338, 390), (340, 455), (343, 508)), ((382, 390), (386, 440), (391, 500))):
            line(t, (a, b, c), 3.2, PLUM_D)
    cloth(t, runs([(216, 340), (204, 440), (190, 499)], [(190, 507), (240, 512), (320, 508), (400, 491)], [(440, 440), (470, 340)]), shade=(8, 0), marks=marks)


def far_sleeve(t):
    cloth(t, runs([(456, 340), (452, 442)], [(452, 442), (490, 450), (526, 440)], [(518, 340)]), shade=(8, 0))
    cloth(t, ring([(450, 438), (444, 455), (452, 471), (470, 474), (486, 479), (502, 474), (518, 477), (530, 468), (534, 452), (526, 437), (490, 446)]), LINEN, LINEN_D, shade=(6, 8))


def sleeve(t):
    cloth(t, runs([(384, 340), (378, 410), (384, 442)], [(384, 442), (430, 454), (476, 440)], [(484, 340)]), shade=(8, 0))
    cloth(t, ring([(382, 438), (373, 454), (380, 471), (395, 473), (409, 481), (424, 475), (440, 481), (456, 474), (472, 471), (480, 453), (472, 437), (430, 446)]), LINEN, LINEN_D, shade=(6, 8))
    for x in (404, 430, 455):
        line(t, [(x, 453), (x+1, 463)], 2.4, LINEN_D)


#: The tassels: the x of each and the height of the hem there.
TASSELS = tuple((220+i*24.4, 384+7*math.sin(math.pi*(i+.4)/10.6)) for i in range(11))


def tassel(x, y):
    def draw(t):
        t.shape(runs([(x-5, y-6), (x-8.6, y+24)], [(x-8.6, y+24), (x, y+27.5), (x+8.6, y+24)], [(x+5, y-6)]), GOLD, ink=3.2, shade=(4, 0), lit=0, dark=GOLD_D)
    return draw


def shawl(t):
    def marks():
        for x, y, size, lean in ((248, 360, 35, -13), (306, 364, 40, -4), (366, 364, 40, 4), (424, 360, 35, 12)):
            spray(t, (x, y), size, GOLD, lean)
        line(t, [(330, 296), (326, 308), (327, 319)], 3.2, PLUM_D)
        line(t, [(392, 302), (396, 313), (396, 323)], 3.2, PLUM_D)
    cloth(t, runs([(201, 386), (212, 336), (250, 296), (310, 272), (372, 264), (430, 284), (470, 318), (482, 384)], [(482, 384), (330, 398), (201, 386)]), shade=(8, 0), light=PLUM_L, lit=(5, 6), marks=marks)
    t.line(path([(206, 381.4), (330, 392.6), (478, 379.4)]), 6.6, GOLD)


def bib(t):
    cloth(t, poly([(462, 296), (470, 384), (514, 384), (522, 296)]), LINEN, LINEN_D, shade=(6, 0))


def apron(t):
    def marks():
        spray(t, (491, 468), 32, MAUVE)
        line(t, [(436, 492), (490, 496), (546, 492)], 2.6, LINEN_D)
        for a, b in (((477, 396), (474, 413)), ((503, 396), (505, 410))):
            line(t, [a, b], 2.4, LINEN_D)
    cloth(t, runs([(470, 378), (462, 440), (452, 504)], [(452, 504), (464, 512), (476, 506), (488, 513), (501, 507), (514, 512), (528, 504)], [(521, 440), (514, 378)]), LINEN, LINEN_D, shade=(7, 0), marks=marks)
    cloth(t, runs([(463, 374), (490, 378), (520, 374)], [(521, 389), (490, 394), (463, 389)]), LINEN, LINEN_D, shade=(0, 4), ink=4)


def collar(t):
    d, last = 'M 350,254 Q 346,236 364,236 C 390,262 450,288 520,286 Q 537,290 532,308 ', (532, 308)
    for x, y in ((518, 328), (494, 334), (468, 330), (442, 322), (416, 310), (392, 296), (370, 280), (350, 254)):
        dx, dy = x-last[0], y-last[1]
        n = math.hypot(dx, dy)
        d += f'Q {(last[0]+x)/2+dy/n*-11:.1f},{(last[1]+y)/2-dx/n*-11:.1f} {x},{y} '
        last = x, y
    cloth(t, d+'Z', LINEN, LINEN_D, shade=(3, 8))
    for x, y in ((390, 282), (437, 305), (486, 317)):
        line(t, [(x, y), (x+4, y-9)], 2.4, LINEN_D)


# The neck is a drawing for each bend, so that its line is always one curve.

ROOT, NAPE, BENDS = (446., 292.), (446., 152.), 4


def neck_spine(bend):
    """Nine points up the middle of the neck, with the half width and the turn of each."""
    n, out, at = 9, [], ROOT
    step = math.dist(ROOT, NAPE)/(n-1)
    for i in range(n):
        k = i/(n-1)
        turn = bend*k**1.2
        out.append((at, 62-22*k**.7, turn))
        a = math.radians(turn+bend*.5/(n-1)-90)
        at = at[0]+step*math.cos(a), at[1]+step*math.sin(a)
    return out


def neck(bend):
    spine = neck_spine(bend)
    put = lambda i, side: add(spine[i][0], rotate_point((side*spine[i][1], 0), spine[i][2]))

    def draw(t):
        def marks():
            t.fill(runs([put(i, -.38+.10*math.sin(i*1.1)) for i in range(9)], [put(8, 2), put(0, 2)]), CREAM)
            for i, side, r in ((7, -.80, 6), (5, -.68, 8), (4, -1.0, 7.5), (3, -.62, 7.5), (1, -.86, 7)):
                x, y = put(i, side)
                t.fill(oval(x, y, r, r*1.1), SPOT)
            for i, a, b in ((6, .0, .66), (4, -.05, .5), (2, .1, .74)):
                (x0, y0), (x1, y1), (mx, my) = put(i, a), put(i, b), put(i, (a+b)/2)
                line(t, [(x0, y0), add((mx, my), rotate_point((0, 4.5), spine[i][2])), (x1, y1)], 2.6, CREAM_D)
        t.shape(runs([put(i, -1) for i in range(9)], [put(i, 1) for i in range(8, -1, -1)]), SKIN, ink=W, shade=(9, 0), lit=0, marks=marks, dark=SKIN_D)
    return draw


# The head. It is drawn round its joint with the neck, and the faces share it.

@dataclass(frozen=True)
class Face:
    #: shut: closed and glad. gentle: closed and fond. soft: awake and at rest.
    #: open, worry, stern: awake. sad: the lid hangs, and she looks down.
    eye: str = 'soft'
    #: soft, smile, grin, flat, frown or sad. The jaw goes down for a word.
    mouth: str = 'soft'
    jaw: int = 0


SOFT, PROUD, GLAD, WARM, FOND = Face(), Face('shut', 'smile'), Face('shut', 'grin'), Face('open', 'smile'), Face('gentle', 'smile')
#: Grief: with her eyes open, and closed. Tender is a small smile under a sad brow.
SAD, GRIEF, TENDER = Face('sad', 'sad'), Face('gentle', 'sad'), Face('tender', 'soft')
JAW = (482., 124.)
CROWN = [(440, 30), (480, 34), (512, 49), (545, 49), (580, 54), (603, 75), (606, 100)]
CHIN = [(590, 126), (552, 138), (520, 148), (486, 164), (440, 166), (410, 140)]


def head(face):
    down = lambda p: add(JAW, rotate_point(sub(p, JAW), face.jaw))
    # The chin goes down with the jaw, and the lips stay joined at the front.
    chin = [(605, 100+face.jaw*.7), *(down(p) for p in CHIN[:3]), (486, 164+face.jaw*.35), *CHIN[4:]] if face.jaw else CHIN

    def draw(t):
        def marks():
            t.fill(runs([(400, 140), (462, 112), (480, 126), (520, 127), (570, 111), (620, 96)], [(620, 200), (400, 200)]), CREAM)
            if not face.jaw:
                t.fill(runs([(522, 152), (560, 125), (620, 96)], [(620, 200), (500, 200)]), CREAM_D)
            t.fill(oval(500, 107, 13, 8.5), (196, 142, 146) if face.mouth == 'sad' else BLUSH)
            for x, y, r in ((542, 66, 2.7), (552, 76, 2.3), (531, 74, 2.3)):
                t.fill(oval(x, y, r), SPOT)
        t.shape(ring([*CROWN, *chin]), SKIN, ink=W, shade=0, lit=(0, 8), light=SKIN_L, marks=marks)
        t.fill(ring([(568, 69), (576, 62), (587, 64), (585, 70), (576, 71)]), INK)
        eye(t, face.eye, face.mouth == 'sad')
        if face.jaw:
            if face.mouth in ('smile', 'grin'):
                open_mouth(t, face.jaw)
            else:
                low_mouth(t, face.jaw, face.mouth == 'sad')
        else:
            mouth(t, face.mouth)
        scarf(t)
    return draw


def eye(t, kind, sorry=False):
    if kind in ('shut', 'gentle'):
        if kind == 'shut':
            t.fill(runs([(493, 85), (501, 68), (516, 65), (533, 83)], [(533, 83), (513, 75), (493, 85)]), LID)
            line(t, [(493, 92), (501, 82), (514, 78), (526, 82), (533, 91)], 5)
            lash = ((494, 90), (485, 91)), ((498, 85), (489, 81))
        else:
            t.fill(runs([(493, 82), (501, 68), (516, 65), (533, 80)], [(533, 80), (524, 90), (513, 93), (501, 90), (493, 82)]), LID)
            line(t, [(493, 82), (501, 90), (513, 93.4), (525, 90), (533, 81)], 5)
            lash = ((495, 85), (486, 88)), ((501, 90), (494, 96))
        line(t, [(498, 59), (511, 53), (526, 56)] if not sorry else [(496, 64), (510, 56), (526, 50)], 3.8, BROW)
    else:
        t.shape(ring([(494, 86), (501, 75), (514, 71), (527, 76), (532, 86), (524, 94), (510, 96), (499, 93)]), (255, 250, 238), ink=2.4, shade=0, lit=0)
        x, y = {'open': (518, 84), 'soft': (518, 85), 'worry': (519, 82), 'stern': (519, 87), 'sad': (518, 89), 'tender': (518, 87)}[kind]
        t.fill(oval(x, y, 9), (214, 136, 36))
        t.fill(oval(x, y, 4.6), INK)
        t.fill(oval(x+3, y-3.6, 2.3), (255, 255, 255))
        lid = {'open': [(490, 85), (500, 74), (514, 70), (528, 75), (535, 85)], 'soft': [(490, 86), (500, 78.5), (514, 75.5), (527, 78), (535, 86)],
               'sad': [(489, 90), (499, 84), (512, 80), (526, 78), (535, 82)], 'tender': [(489, 88), (499, 80.5), (513, 76.5), (527, 76), (535, 83)], 'worry': [(490, 88), (500, 77), (514, 71), (528, 73), (535, 82)], 'stern': [(490, 79), (502, 77), (516, 79), (528, 83), (536, 89)]}[kind]
        if kind != 'open':
            t.fill(runs(lid, [(533, 68), (514, 62), (494, 68)]), SKIN if kind == 'worry' else LID)
        line(t, lid, 5)
        a, b = lid[0]
        lash = ((a+1, b), (a-8, b+1)), ((a+4, b-4), (a-4, b-9))
        line(t, {'open': [(497, 58), (511, 51), (527, 54)], 'soft': [(497, 60), (511, 54), (527, 56)], 'sad': [(495, 67), (510, 57), (526, 49)], 'tender': [(496, 64), (510, 55), (526, 50)], 'worry': [(496, 64), (511, 55), (527, 51)], 'stern': [(496, 61), (513, 65), (532, 75)]}[kind], 4.4, BROW)
    for a, b in lash:
        line(t, [a, b], 3.4)


def mouth(t, kind):
    if kind == 'soft':
        line(t, [(494, 121), (500, 125.5), (522, 130), (552, 123), (582, 111.5), (604, 103)], 4)
    elif kind == 'sad':
        line(t, [(508, 136), (517, 129), (534, 124.5), (558, 120), (584, 112.5), (604, 104)], 4)
    elif kind == 'smile':
        line(t, [(483, 113), (485, 121), (497, 131), (520, 136), (552, 128), (582, 114), (604, 104)], 4)
    elif kind == 'grin':
        t.shape(runs([(486, 118), (504, 124), (530, 124), (562, 115), (602, 99)], [(602, 107), (566, 126), (532, 138), (506, 136), (486, 118)]), (255, 249, 234), ink=4, shade=0, lit=0)
    elif kind == 'flat':
        line(t, [(500, 126), (525, 127), (556, 121), (584, 112), (604, 103)], 4)
    else:
        line(t, [(516, 139), (526, 129), (546, 122), (576, 114), (604, 104)], 4)


def open_mouth(t, jaw):
    """One closed shape inside the outline of the head."""
    k = jaw/30
    shape = runs([(488, 119), (512, 124), (540, 122), (568, 114), (592, 102)], [(592, 102), (590, 112+16*k), (570, 124+36*k), (542, 130+32*k), (512, 128+17*k), (488, 119)])

    def marks():
        t.fill(oval(544, 142+34*k, 30, 15+5*k), (226, 104, 102))
        t.shape(runs([(480, 112), (512, 120), (540, 118), (568, 110), (600, 94)], [(600, 105), (568, 121), (540, 129), (512, 130), (480, 122)]), (255, 249, 234), ink=2.4, shade=0, lit=0)
    t.shape(shape, (104, 26, 44), ink=4, shade=0, lit=0, marks=marks)
    line(t, [(482, 111), (484, 116), (489, 120)], 4)


def low_mouth(t, jaw, sad):
    """A word said quietly: a small mouth, and it is not a grin."""
    k = jaw/24
    if sad:
        shape = runs([(516, 133), (528, 125), (548, 120), (574, 115)], [(574, 115), (574, 119+10*k), (554, 127+18*k), (532, 132+13*k), (516, 133)])
        line(t, [(507, 140), (510, 136), (517, 133)], 3.6)
    else:
        shape = runs([(504, 125), (526, 127.5), (552, 121.5), (582, 111)], [(582, 111), (580, 116+10*k), (556, 128+20*k), (528, 132+15*k), (504, 125)])
        line(t, [(494, 121), (498, 124), (505, 125.4)], 3.6)
    t.shape(shape, (104, 26, 44), ink=4, shade=0, lit=0, marks=lambda: t.fill(oval(548, 138+22*k, 18, 9+4*k), (226, 104, 102)))
    line(t, [(574 if sad else 582, 115 if sad else 111), (604, 103.5)], 4)


def scarf(t):
    def marks():
        for x, y, r in ((428, 60, 17), (464, 43, 13), (446, 104, 15)):
            blossom(t, x, y, r)
        line(t, [(410, 134), (419, 143), (430, 148)], 2.8, PLUM_D)
    cloth(t, runs([(490, 34), (462, 18), (428, 22), (400, 48), (390, 86), (398, 126), (420, 156), (446, 164)], [(446, 164), (456, 128), (466, 86), (490, 34)]), shade=(-7, 7), marks=marks)
    # The rolled hem round her face.
    cloth(t, ring([(494, 25), (480, 45), (466, 88), (457, 134), (447, 160), (450, 170), (460, 162), (470, 138), (478, 98), (490, 58), (504, 38), (503, 27)]), PLUM_L, PLUM, shade=(3, 0), ink=4)


def loop(t):
    def marks():
        blossom(t, 364, 98, 15)
        for a, b in (((394, 119), (380, 111)), ((393, 127), (378, 126))):
            line(t, [a, b], 2.8, PLUM_D)
    cloth(t, runs([(406, 118), (376, 82), (330, 74)], [(330, 74), (336, 112), (360, 138), (406, 132)]), shade=(4, 7), marks=marks)


def scarf_end(t):
    def marks():
        blossom(t, 380, 172, 13)
        line(t, [(399, 140), (390, 154)], 2.8, PLUM_D)
    cloth(t, runs([(400, 122), (376, 142), (352, 197)], [(352, 197), (386, 196), (408, 176), (418, 136)]), shade=(5, 5), marks=marks)


def knot(t):
    cloth(t, ring([(394, 120), (404, 110), (418, 114), (422, 128), (412, 140), (398, 136)]), shade=(3, 4), ink=4)


def hoop(x, y, rx, ry, colour, w, ink=3.4):
    def draw(t):
        t.line(oval(x, y, rx, ry), w+2*ink, INK)
        t.line(oval(x, y, rx, ry), w, colour)
        if colour == GOLD:
            t.line(f'M {x-rx*.82:.1f},{y-ry*.57:.1f} A {rx},{ry} 0 0 1 {x-rx*.1:.1f},{y-ry}', w*.42, GOLD_L)
    return draw


SIDE = {
    'far_hind': Piece((318, 490), (270, 480, 380, 566), leg(292, 488, True)),
    'far_fore': Piece((489, 440), (430, 390, 550, 566), leg(462, 400, True)),
    'far_sleeve': Piece((488, 350), (432, 326, 546, 490), far_sleeve),
    'tail': Piece((250, 420), (20, 340, 310, 556), tail),
    'near_hind': Piece((251, 490), (196, 480, 310, 566), leg(218, 490)),
    'skirt': Piece((320, 350), (176, 326, 486, 524), skirt),
    'near_fore': Piece((421, 440), (366, 390, 480, 566), leg(388, 400)),
    'sleeve': Piece((432, 350), (360, 326, 498, 492), sleeve),
    **{f'tassel_{i}': Piece((x, y-4), (x-16, y-14, x+16, y+36), tassel(x, y), 'shawl') for i, (x, y) in enumerate(TASSELS)},
    'shawl': Piece((340, 380), (190, 250, 494, 408), shawl),
    'bib': Piece((490, 340), (450, 286, 534, 394), bib),
    'apron': Piece((492, 380), (438, 366, 540, 524), apron),
    'hoop_far': Piece((500, 146), (480, 134, 520, 186), hoop(500, 160, 10, 16, GOLD_D, 4.4, 2.6), 'head'),
    'scarf_end': Piece((408, 128), (340, 110, 430, 208), scarf_end, 'head'),
    'loop': Piece((408, 124), (318, 62, 418, 150), loop, 'head'),
    'collar': Piece((440, 286), (336, 224, 548, 352), collar),
    'knot': Piece((408, 124), (384, 100, 432, 150), knot, 'head'),
    'hoop_near': Piece((452, 164), (424, 152, 480, 218), hoop(452, 184, 15, 20, GOLD, 6.4), 'head'),
}


# The front and the back. They are true mirrors about x = 0.

def both(points):
    """A run from the middle top, down the right side, and back up the left."""
    return [*points, *((-x, y) for x, y in points[::-1])]


def end_leg(side, front):
    def draw(t):
        x = side*56

        def sole():
            t.fill(poly([(x-60, 541), (x+60, 541), (x+60, 570), (x-60, 570)]), CREAM)
        t.shape(runs([(x-32, 400), (x-33, 505), (x-39, 530), (x-41, 544), (x-35, 556)], [(x-35, 556), (x+35, 556)], [(x+35, 556), (x+41, 544), (x+39, 530), (x+33, 505), (x+32, 400)]), SKIN, ink=W, shade=(7, 0), lit=0, marks=sole, dark=SKIN_D)
        for a in (x-23, x, x+23) if front else ():
            t.shape(f'M {a-9.4},555 L {a-9.4},548 A 9.4,9.4 0 0 1 {a+9.4},548 L {a+9.4},555 Z', NAIL, ink=2.8, shade=0, lit=0)
    return draw


def end_skirt(front):
    def draw(t):
        hem = 470 if front else 505

        def marks():
            t.line(path([(-130, hem-14), (0, hem-6), (130, hem-14)]), 9, GOLD)
            for x in (-74, -28, 28, 74):
                line(t, [(x*.92, 390), (x, 440), (x*1.06, hem+6)], 3.2, PLUM_D)
        k = .84 if front else 1.
        cloth(t, runs([(-98*k, 330), (-106*k, 420), (-118*k, hem-6)], [(-118*k, hem-6), (-60, hem+4), (0, hem+7), (60, hem+4), (118*k, hem-6)], [(118*k, hem-6), (106*k, 420), (98*k, 330)]), shade=(8, 0), marks=marks)
    return draw


def cuff(side):
    def draw(t):
        k = lambda pts: [(side*x, y) for x, y in pts]
        cloth(t, runs(k([(30, 340), (22, 410), (22, 440)]), k([(22, 440), (60, 450), (104, 436)]), k([(104, 436), (110, 400), (96, 340)])), shade=(6, 0))
        cloth(t, ring(k([(20, 438), (12, 455), (18, 470), (34, 473), (48, 481), (64, 475), (80, 480), (95, 471), (109, 466), (113, 449), (104, 434), (62, 445)])), LINEN, LINEN_D, shade=(5, 8))
    return draw


END_TASSELS = tuple((x, 382+8*(1-(x/118)**2)) for x in range(-105, 106, 21))


def end_shawl(front):
    def draw(t):
        for x, y in END_TASSELS:
            if not front or abs(x) > 40:
                tassel(x, y)(t)

        def marks():
            for x, y, size, lean in ((-82, 362, 32, -12), (82, 362, 32, 12)) if front else ((-74, 362, 36, -10), (0, 368, 42, 0), (74, 362, 36, 10)):
                spray(t, (x, y), size, GOLD, lean)
        cloth(t, runs([(-120, 382), (-112, 330), (-86, 290), (-40, 266), (40, 266), (86, 290), (112, 330), (120, 382)], [(120, 382), (0, 398), (-120, 382)]), shade=(8, 0), light=PLUM_L, lit=(4, 6), marks=marks)
        t.line(path([(-116, 378), (0, 392.4), (116, 378)]), 6.6, GOLD)
    return draw


def end_apron(t):
    cloth(t, poly([(-36, 296), (-40, 384), (40, 384), (36, 296)]), LINEN, LINEN_D, shade=(6, 0))

    def marks():
        spray(t, (0, 466), 44, MAUVE)
        line(t, [(-80, 492), (0, 496), (80, 492)], 2.6, LINEN_D)
        for x in (-26, 26):
            line(t, [(x, 396), (x*1.1, 414)], 2.4, LINEN_D)
    cloth(t, runs([(-42, 378), (-52, 440), (-60, 504)], [(-60, 504), (-45, 512), (-30, 506), (-15, 513), (0, 507), (15, 513), (30, 506), (45, 512), (60, 504)], [(60, 504), (52, 440), (42, 378)]), LINEN, LINEN_D, shade=(7, 0), marks=marks)
    cloth(t, runs([(-46, 374), (0, 379), (46, 374)], [(46, 389), (0, 395), (-46, 389)]), LINEN, LINEN_D, shade=(0, 4), ink=4)


def end_neck(front):
    def draw(t):
        def marks():
            if front:
                for a, b, y in ((-24, 24, 214), (-30, 12, 244)):
                    line(t, [(a, y), ((a+b)/2, y+5), (b, y)], 2.6, CREAM_D)
            else:
                for x, y, r in ((-14, 196, 8), (16, 208, 8.5), (-18, 228, 9), (12, 240, 8), (34, 226, 6), (-38, 206, 6)):
                    t.fill(oval(x, y, r, r*1.1), SPOT)
        colour, dark = (CREAM, CREAM_D) if front else (SKIN, SKIN_D)
        foot = 298 if front else 276
        t.shape(runs([(-42, 120), (-44, 190), (-54, 246), (-58, foot)], [(58, foot), (54, 246), (44, 190), (42, 120)]), colour, ink=W, shade=(8, 0), lit=0, marks=marks, dark=dark)
    return draw


def end_collar(front):
    def draw(t):
        sag = 34 if front else -8
        n, low = 7, []
        for i in range(n+1):
            a = 1-2*i/n
            low.append((88*a, 284+sag*(1-a*a)+(0 if front else 8)))
        d, last = f'M -88,{low[-1][1]:.1f} Q -96,254 -74,254 Q 0,{254+sag*1.5:.1f} 74,254 Q 96,254 88,{low[0][1]:.1f} ', low[0]
        for x, y in low[1:]:
            d += f'Q {(x+last[0])/2:.1f},{(y+last[1])/2+13:.1f} {x:.1f},{y:.1f} '
            last = x, y
        cloth(t, d+'Z', LINEN, LINEN_D, shade=(3, 7))
    return draw


def front_head(t):
    cloth(t, ring([(0, 12), (40, 22), (62, 56), (62, 104), (44, 146), (0, 160), (-44, 146), (-62, 104), (-62, 56), (-40, 22)]), shade=(6, 6))
    for x, y, r in ((-28, 27, 12), (28, 27, 12)):
        blossom(t, x, y, r)

    def marks():
        t.fill(runs([(-60, 128), (-34, 138), (0, 141), (34, 138), (60, 128)], [(60, 190), (-60, 190)]), CREAM)
        for k in (-1, 1):
            t.fill(oval(k*36, 97, 10, 7.5), BLUSH)
            t.fill(oval(k*7, 84, 2.4), SPOT)
            t.fill(oval(k*15, 92, 2.4), SPOT)
    t.shape(ring([(0, 42), (36, 48), (49, 70), (47, 100), (42, 124), (44, 146), (26, 166), (0, 170), (-26, 166), (-44, 146), (-42, 124), (-47, 100), (-49, 70), (-36, 48)]), SKIN, ink=W, shade=0, lit=(0, 7), light=SKIN_L, marks=marks)
    for k in (-1, 1):
        q = lambda pts: [(k*x, y) for x, y in pts]
        lid = q([(11, 85), (18, 79), (27, 76.5), (36, 79), (42, 86)])
        t.shape(ring(q([(12, 86), (19, 77), (29, 76), (40, 84), (35, 92), (24, 95), (15, 92)])), (255, 250, 238), ink=2.2, shade=0, lit=0)
        t.fill(oval(k*26, 86, 7.6), (214, 136, 36))
        t.fill(oval(k*26, 86, 3.9), INK)
        t.fill(oval(k*26+2.4, 83, 1.9), (255, 255, 255))
        t.fill(runs(lid, q([(40, 72), (27, 66), (13, 74)])), LID)
        line(t, lid, 4.6)
        line(t, q([(42, 86), (48, 84)]), 3)
        line(t, q([(14, 58), (25, 54), (36, 59)]), 3.6, BROW)
        t.fill(ring(q([(9, 116), (15, 110), (22, 113), (20, 118), (14, 118)])), INK)
    line(t, [(-34, 133), (-24, 139), (0, 143), (24, 139), (34, 133)], 4)


def back_head(t):
    def marks():
        for x, y, r in ((-30, 50, 16), (30, 50, 16), (0, 24, 11)):
            blossom(t, x, y, r)
        for x in (-24, 24):
            line(t, [(x*.4, 100), (x, 84)], 2.8, PLUM_D)
    cloth(t, ring([(0, 12), (40, 22), (62, 56), (62, 104), (44, 146), (0, 160), (-44, 146), (-62, 104), (-62, 56), (-40, 22)]), shade=(6, 8), marks=marks)


def back_ends(t):
    for k in (-1, 1):
        q = lambda pts: [(k*x, y) for x, y in pts]
        cloth(t, runs(q([(2, 116), (6, 170), (18, 206)]), q([(18, 206), (34, 190), (50, 186)]), q([(50, 186), (34, 146), (12, 112)])), shade=(4, 5), marks=lambda k=k: blossom(t, k*27, 172, 12))


def back_loops(t):
    for k in (-1, 1):
        q = lambda pts: [(k*x, y) for x, y in pts]
        cloth(t, runs(q([(4, 110), (30, 92), (66, 82)]), q([(66, 82), (70, 112), (52, 136), (4, 122)])), shade=(4, 6), marks=lambda k=k: blossom(t, k*42, 109, 13))
    cloth(t, ring([(-13, 108), (0, 102), (13, 108), (14, 122), (0, 130), (-14, 122)]), shade=(3, 4), ink=4)


def back_tail(t):
    """It comes out under the shawl and lies to one side."""
    def marks():
        t.fill(runs([(-30, 470), (10, 520), (70, 536), (170, 545)], [(170, 570), (-60, 570)]), CREAM)
        for x, y, r in ((-8, 420, 8.5), (16, 448, 9), (-12, 462, 7.5), (38, 484, 8), (72, 508, 6.5)):
            t.fill(oval(x, y, r, r*.9), SPOT)
    t.shape(runs([(38, 370), (46, 430), (66, 476), (108, 512), (166, 532)], [(166, 532), (168, 543), (150, 549), (92, 552), (32, 540), (-14, 508), (-36, 450), (-38, 370)]), SKIN, ink=W, shade=(0, 8), lit=0, marks=marks, dark=SKIN_D)


def end_pieces(front):
    name = 'front' if front else 'back'
    legs = {f'{name}_leg_{s}': Piece((k*56, 440), (k*56-56, 386, k*56+56, 566), end_leg(k, front)) for s, k in (('l', -1), ('r', 1))}
    hoops = {f'{name}_hoop_{s}': Piece((k*60, 128), (k*60-24, 116, k*60+24, 178), hoop(k*60, 146, 6, 18, GOLD, 6), f'{name}_head') for s, k in (('l', -1), ('r', 1))}
    skirt_ = {f'{name}_skirt': Piece((0, 340), (-134, 316, 134, 530), end_skirt(front))}
    shawl_ = {f'{name}_shawl': Piece((0, 380), (-134, 252, 134, 424), end_shawl(front))}
    collar_ = {f'{name}_collar': Piece((0, 280), (-108, 240, 108, 348), end_collar(front))}
    neck_ = {f'{name}_neck': Piece((0, 290), (-80, 106, 80, 322), end_neck(front))}
    if front:
        cuffs = {f'front_cuff_{s}': Piece((k*60, 350), (k*60-66, 326, k*60+66, 494), cuff(k)) for s, k in (('l', -1), ('r', 1))}
        return {**skirt_, **legs, **cuffs, **shawl_, 'front_apron': Piece((0, 380), (-76, 284, 76, 526), end_apron), **neck_, **collar_, **hoops,
                'front_head': Piece((0, 150), (-76, 0, 76, 184), front_head, 'front_neck')}
    return {**legs, **skirt_, 'back_tail': Piece((0, 390), (-56, 356, 184, 566), back_tail), **shawl_, **neck_, **collar_, **hoops,
            'back_head': Piece((0, 150), (-76, 0, 76, 174), back_head, 'back_neck'),
            'back_ends': Piece((0, 116), (-64, 98, 64, 218), back_ends, 'back_head'), 'back_loops': Piece((0, 116), (-84, 70, 84, 150), back_loops, 'back_head')}


FRONT, BACK = end_pieces(True), end_pieces(False)


# The figure.

class Scene(PartScene):
    local_size = (740, 700)
    center = (370, 350)


def put(c, name, piece, at, degrees=0., *, key=None, parent=None):
    """Paint one piece with its pivot at a place in the frame."""
    with c.part(name, at=at, degrees=degrees, key=(name, key), parent=parent):
        if not c.cached:
            stamp(c.local.image, piece, c.s, c.center)


def stamp(image, piece, s, pivot):
    x0, y0, x1, y1 = (round(v) for v in piece.box)
    pen = Toon(INK, (70, 30, 80), (255, 240, 220))
    piece.draw(pen)
    image.alpha_composite(pen.image(x0, y0, x1-x0, y1-y0, ((x1-x0)*s, (y1-y0)*s)), (round((pivot[0]+x0-piece.pivot[0])*s), round((pivot[1]+y0-piece.pivot[1])*s)))


@dataclass(frozen=True)
class Pose:
    up: float = 0.
    #: The neck turns as one piece, and bends in steps for a deep bow or a laugh.
    neck: float = 0.
    bend: float = 0.
    nod: float = 0.
    #: The cloth, the scarf and the hoops follow the body late.
    swing: float = 0.
    tail: float = 0.
    face: Face = SOFT
    #: 1 when she lies down, with her feet under her.
    rest: float = 0.


def side(p, gait_t=None):
    c = Scene(sys.modules[__name__], subpixel=True)
    p = replace(p, up=p.up-46*p.rest, tail=p.tail+13*p.rest)
    home = lambda name: (SIDE[name].pivot[0], SIDE[name].pivot[1]+DROP-p.up)
    bend = BENDS*round(p.bend/BENDS)
    root = ROOT[0], ROOT[1]+DROP-p.up
    top, _, turn = neck_spine(bend)[-1]
    nape = add(root, rotate_point(sub(top, ROOT), p.neck))
    facing = p.neck+turn+p.nod
    on_head = lambda name: add(nape, rotate_point(sub(SIDE[name].pivot, NAPE), facing))
    step = lambda phase: STROLL.foot_offset(gait_t, phase) if gait_t is not None else (0., 0.)

    def walk(name, phase):
        dx, lift = step(phase)
        x, y = SIDE[name].pivot
        # The foot is flat on the floor. The body goes up and down over it.
        put(c, name, SIDE[name], (x+dx, y+DROP-lift), 5*lift/STROLL.lift if lift else 0.)
        return dx
    walk('far_hind', .5)
    dx = walk('far_fore', .75)
    reach = lambda dx: -math.degrees(math.atan2(dx*.62, 104))
    put(c, 'far_sleeve', SIDE['far_sleeve'], home('far_sleeve'), reach(dx))
    put(c, 'tail', SIDE['tail'], home('tail'), p.tail)
    walk('near_hind', 0.)
    put(c, 'skirt', SIDE['skirt'], home('skirt'), .18*p.swing)
    dx = walk('near_fore', .25)
    put(c, 'sleeve', SIDE['sleeve'], home('sleeve'), reach(dx))
    for i in range(len(TASSELS)):
        name = f'tassel_{i}'
        put(c, name, SIDE[name], home(name), p.swing*(1.5+.35*math.sin(i*1.7)), parent='shawl')
    for name, k in (('shawl', 0.), ('bib', 0.), ('apron', -.6)):
        put(c, name, SIDE[name], home(name), k*p.swing)
    # The scarf and the hoops hang, however she turns her head.
    hang = max(-20., min(46., facing))
    put(c, 'hoop_far', SIDE['hoop_far'], on_head('hoop_far'), 1.6*p.swing, parent='head')
    put(c, 'scarf_end', SIDE['scarf_end'], on_head('scarf_end'), facing-.9*hang+1.4*p.swing, parent='head')
    put(c, 'loop', SIDE['loop'], on_head('loop'), facing-.75*hang+.7*p.swing, parent='head')
    put(c, 'neck', Piece(ROOT, (330, 90, 640, 350), neck(bend)), root, p.neck, key=bend)
    put(c, 'collar', SIDE['collar'], home('collar'), .12*p.swing)
    put(c, 'head', Piece(NAPE, (380, 4, 640, 260), head(p.face)), nape, facing, key=p.face, parent='neck')
    put(c, 'knot', SIDE['knot'], on_head('knot'), facing, parent='head')
    put(c, 'hoop_near', SIDE['hoop_near'], on_head('hoop_near'), 1.8*p.swing, parent='head')
    return c


def end_view(front, t, walking):
    """She stands or walks toward you or away."""
    c = Scene(sys.modules[__name__], subpixel=True)
    pieces, name = (FRONT, 'front') if front else (BACK, 'back')
    w = math.tau*t
    up = 2.4*math.sin(2*w) if walking else 1.8*math.sin(w)
    sway = (3.4 if walking else .9)*math.sin(w-.4)
    for part, piece in pieces.items():
        short = part.removeprefix(name+'_')
        x, y, deg = MIDDLE+piece.pivot[0], piece.pivot[1]+DROP-up, 0.
        if short.startswith('leg'):
            y, lift = piece.pivot[1]+DROP, 0.
            if walking:
                lift = STROLL.foot_offset(t, 0. if short == 'leg_l' else .5)[1]
            y -= .8*lift
        elif short in ('neck', 'head', 'ends', 'loops') or short.startswith('hoop'):
            # The head goes to the side over the standing leg, and the neck leans to it.
            k = min(1., max(0., (290-piece.pivot[1])/140))
            x += sway*k
            deg = sway*.45 if short == 'neck' else -.5*sway if short == 'head' else 1.4*sway if short[0] in 'eh' else 0.
        elif short in ('skirt', 'apron'):
            deg = .35*sway
        elif short == 'tail':
            deg = .7*sway
        put(c, part, piece, (x, y), deg, parent=piece.parent)
    return c


# The three-quarter drawing, for a turn. It faces right, about x = 0.

def three_quarter_head(t):
    cloth(t, ring([(18, 10), (58, 20), (84, 54), (80, 104), (52, 148), (10, 158), (-26, 140), (-44, 100), (-42, 52), (-20, 20)]), shade=(-7, 7), marks=lambda: [blossom(t, *b) for b in ((-10, 44, 16), (-16, 96, 14), (34, 27, 12))])

    def marks():
        t.fill(runs([(10, 132), (44, 138), (84, 134), (124, 112)], [(130, 190), (0, 190)]), CREAM)
        t.fill(oval(33, 104, 11, 8), BLUSH)
        for x, y in ((76, 80), (84, 88), (68, 90)):
            t.fill(oval(x, y, 2.5), SPOT)
    t.shape(ring([(48, 40), (82, 46), (100, 66), (118, 84), (124, 108), (116, 136), (90, 158), (56, 166), (26, 158), (14, 132), (12, 96), (18, 62)]), SKIN, ink=W, shade=0, lit=(0, 7), light=SKIN_L, marks=marks)
    for x, k in ((38, 1.), (88, .74)):
        q = lambda pts: [(x+k*a, b) for a, b in pts]
        t.shape(ring(q([(-14, 86), (-7, 77), (4, 76), (15, 84), (10, 92), (-1, 95), (-10, 92)])), (255, 250, 238), ink=2.2, shade=0, lit=0)
        t.fill(oval(x+4*k, 86, 7.6*k, 7.6), (214, 136, 36))
        t.fill(oval(x+4*k, 86, 3.9*k, 3.9), INK)
        t.fill(oval(x+6*k, 83, 1.9), (255, 255, 255))
        lid = q([(-15, 86), (-8, 79), (2, 76.5), (11, 79), (17, 86)])
        t.fill(runs(lid, q([(15, 72), (2, 66), (-13, 73)])), LID)
        line(t, lid, 4.6)
        line(t, q([(-12, 58), (0, 53), (11, 57)]), 3.6, BROW)
    t.fill(ring([(94, 106), (100, 101), (107, 104), (105, 109), (98, 109)]), INK)
    t.fill(ring([(113, 98), (117, 95), (121, 99), (119, 103)]), INK)
    line(t, [(34, 129), (42, 136), (60, 140), (86, 136), (108, 125), (122, 111)], 4)


def quarter_leg(x, foot, front=True):
    def draw(t):
        def sole():
            t.fill(poly([(x-60, foot-15), (x+60, foot-15), (x+60, foot+14), (x-60, foot+14)]), CREAM)
        t.shape(runs([(x-31, 400), (x-32, foot-51), (x-37, foot-26), (x-39, foot-12), (x-33, foot)], [(x-33, foot), (x+36, foot)], [(x+36, foot), (x+42, foot-12), (x+38, foot-28), (x+31, foot-51), (x+30, 400)]), SKIN, ink=W, shade=(-8, 0), lit=0, marks=sole, dark=SKIN_D)
        for a in (x-14, x+9, x+31):
            t.shape(f'M {a-9},{foot-1} L {a-9},{foot-8} A 9,9 0 0 1 {a+9},{foot-8} L {a+9},{foot-1} Z', NAIL, ink=2.8, shade=0, lit=0)
    return draw


def quarter_tail(t):
    def marks():
        t.fill(runs([(-240, 541), (-190, 520), (-140, 480), (-100, 440)], [(-60, 560), (-240, 560)]), CREAM)
        for x, y, r in ((-146, 440, 8), (-172, 474, 7)):
            t.fill(oval(x, y, r, r*.85), SPOT)
    t.shape(runs([(-96, 380), (-142, 408), (-184, 458), (-222, 522)], [(-222, 522), (-218, 538), (-196, 543), (-150, 530), (-80, 490)]), SKIN, ink=W, shade=(0, 8), lit=0, marks=marks, dark=SKIN_D)


def quarter_skirt(t):
    def marks():
        t.line(path([(-160, 492), (-80, 497), (50, 480)]), 9, GOLD)
        for a, b, c in (((-104, 390), (-109, 450), (-112, 512)), ((-62, 390), (-63, 450), (-64, 512)), ((-22, 390), (-20, 450), (-17, 505))):
            line(t, (a, b, c), 3.2, PLUM_D)
    cloth(t, runs([(-124, 340), (-136, 430), (-148, 496)], [(-148, 503), (-100, 510), (-40, 508), (40, 488)], [(70, 440), (90, 340)]), shade=(8, 0), marks=marks)


def quarter_sleeve(x, w):
    def draw(t):
        cloth(t, runs([(x-w+6, 336), (x-w, 442)], [(x-w, 442), (x, 453), (x+w, 440)], [(x+w, 440), (x+w-6, 400), (x+w-34, 336)]), shade=(7, 0))
        cloth(t, ring([(x-w-2, 438), (x-w-9, 455), (x-w-2, 471), (x-w*.6, 473), (x-w*.3, 480), (x+w*.05, 475), (x+w*.4, 480), (x+w*.75, 473), (x+w+4, 468), (x+w+9, 452), (x+w, 436), (x, 446)]), LINEN, LINEN_D, shade=(6, 8))
    return draw


def quarter_shawl(t):
    for i in range(9):
        x = -122+i*24.6
        tassel(x, 384+7*math.sin(math.pi*(i+.4)/9))(t)

    def marks():
        for x, y, size, lean in ((-92, 360, 34, -12), (-38, 366, 39, -3), (18, 364, 36, 6)):
            spray(t, (x, y), size, GOLD, lean)
    cloth(t, runs([(-138, 384), (-128, 334), (-94, 294), (-40, 270), (20, 264), (78, 280), (112, 322), (120, 380)], [(120, 380), (-10, 398), (-138, 384)]), shade=(8, 0), light=PLUM_L, lit=(5, 6), marks=marks)
    t.line(path([(-133, 379.6), (-10, 392.4), (116, 375.6)]), 6.6, GOLD)


def quarter_apron(t):
    cloth(t, poly([(40, 296), (42, 384), (104, 382), (106, 296)]), LINEN, LINEN_D, shade=(6, 0))

    def marks():
        spray(t, (74, 467), 38, MAUVE)
        line(t, [(0, 493), (72, 497), (140, 491)], 2.6, LINEN_D)
        for x in (55, 92):
            line(t, [(x, 396), (x+(x-73)*.08, 413)], 2.4, LINEN_D)
    cloth(t, runs([(40, 378), (30, 440), (20, 505)], [(20, 505), (34, 513), (48, 507), (62, 514), (76, 508), (90, 513), (104, 506), (124, 503)], [(118, 440), (106, 377)]), LINEN, LINEN_D, shade=(7, 0), marks=marks)
    cloth(t, runs([(34, 374), (72, 379), (110, 372)], [(111, 387), (72, 395), (34, 390)]), LINEN, LINEN_D, shade=(0, 4), ink=4)


def quarter_neck(t):
    def marks():
        t.fill(runs([(-6, 100), (-14, 180), (-12, 240), (-22, 320)], [(140, 320), (140, 100)]), CREAM)
        for x, y, r in ((-22, 190, 7), (-32, 226, 8), (-24, 252, 7)):
            t.fill(oval(x, y, r, r*1.1), SPOT)
        for a, b, y in ((8, 48, 214), (2, 38, 246)):
            line(t, [(a, y), ((a+b)/2, y+5), (b, y)], 2.6, CREAM_D)
    t.shape(runs([(-14, 120), (-28, 190), (-42, 250), (-52, 298)], [(94, 298), (82, 246), (72, 190), (68, 120)]), SKIN, ink=W, shade=(9, 0), lit=0, marks=marks, dark=SKIN_D)


def quarter_collar(t):
    d, last = 'M -76,268 Q -84,248 -64,246 Q 10,288 92,268 Q 112,268 108,290 ', (108, 290)
    for x, y in ((92, 310), (68, 319), (42, 322), (14, 318), (-12, 310), (-36, 299), (-58, 285), (-76, 268)):
        dx, dy = x-last[0], y-last[1]
        n = math.hypot(dx, dy)
        d += f'Q {(last[0]+x)/2-dy/n*11:.1f},{(last[1]+y)/2+dx/n*-11*-1*-1:.1f} {x},{y} '
        last = x, y
    cloth(t, d+'Z', LINEN, LINEN_D, shade=(3, 8))


def quarter_ends(t):
    cloth(t, runs([(-30, 122), (-52, 146), (-72, 196)], [(-72, 196), (-44, 194), (-22, 176), (-14, 138)]), shade=(5, 5), marks=lambda: blossom(t, -46, 172, 12))
    cloth(t, runs([(-28, 118), (-54, 92), (-92, 88)], [(-92, 88), (-88, 118), (-66, 140), (-26, 134)]), shade=(4, 7), marks=lambda: blossom(t, -62, 112, 13))
    cloth(t, ring([(-42, 120), (-32, 112), (-20, 116), (-16, 130), (-26, 140), (-39, 136)]), shade=(3, 4), ink=4)


QUARTER = {
    'quarter_tail': Piece((-96, 420), (-236, 366, -60, 556), quarter_tail),
    'quarter_far_hind': Piece((-22, 470), (-76, 390, 40, 560), quarter_leg(-22, 548)),
    'quarter_near_hind': Piece((-94, 470), (-146, 390, -34, 564), quarter_leg(-94, 553)),
    'quarter_skirt': Piece((-30, 340), (-164, 326, 106, 524), quarter_skirt),
    'quarter_far_fore': Piece((108, 440), (56, 390, 168, 564), quarter_leg(108, 553)),
    'quarter_near_fore': Piece((22, 440), (-32, 390, 82, 568), quarter_leg(22, 556)),
    'quarter_far_sleeve': Piece((108, 350), (58, 322, 160, 494), quarter_sleeve(108, 33)),
    'quarter_near_sleeve': Piece((20, 350), (-40, 322, 78, 494), quarter_sleeve(20, 40)),
    'quarter_shawl': Piece((0, 380), (-152, 250, 134, 424), quarter_shawl),
    'quarter_apron': Piece((74, 380), (6, 282, 138, 528), quarter_apron),
    'quarter_ends': Piece((-28, 126), (-106, 74, 0, 210), quarter_ends, 'quarter_head'),
    'quarter_neck': Piece((20, 292), (-68, 106, 110, 312), quarter_neck),
    'quarter_collar': Piece((16, 280), (-98, 232, 126, 346), quarter_collar),
    'quarter_far_hoop': Piece((104, 140), (88, 130, 122, 186), hoop(104, 154, 6, 15, GOLD, 5), 'quarter_head'),
    'quarter_head': Piece((30, 150), (-60, 0, 140, 182), three_quarter_head, 'quarter_neck'),
    'quarter_hoop': Piece((2, 150), (-22, 140, 26, 206), hoop(2, 172, 11, 19, GOLD, 6.4), 'quarter_head'),
}


# A turn. The head goes first and the body follows, over the front. Each frame
# gives the drawing of the body, that of the head, the side that each faces,
# and how far the head leans into the turn.
TURN = (('side', 'side', -1, -1, 0.), ('side', 'quarter', -1, -1, 3.), ('quarter', 'quarter', -1, -1, 5.), ('quarter', 'front', -1, 1, 3.), ('front', 'front', 1, 1, 3.),
        ('front', 'quarter', 1, 1, 4.), ('quarter', 'quarter', 1, 1, 4.), ('quarter', 'side', 1, 1, 2.), ('side', 'side', 1, 1, 0.))
#: The pieces of the head in each drawing, and where the neck ends.
HEADS = {'side': (('hoop_far', 'scarf_end', 'loop', 'head', 'knot', 'hoop_near'), (446., 152.)),
         'quarter': (('quarter_ends', 'quarter_far_hoop', 'quarter_head', 'quarter_hoop'), (28., 150.)),
         'front': (('front_hoop_l', 'front_hoop_r', 'front_head'), (0., 150.))}


def drawing(which):
    """The pieces of one view, in paint order."""
    if which == 'side':
        whole = {**SIDE}
        order = [n for n in whole if n not in ('collar', 'knot', 'hoop_near', 'hoop_far', 'scarf_end', 'loop')]
        whole.update(neck=Piece(ROOT, (330, 90, 640, 350), neck(0)), head=Piece(NAPE, (380, 4, 640, 260), head(SOFT)))
        return {n: whole[n] for n in (*order, 'neck', 'collar')}, {n: whole[n] for n in HEADS['side'][0]}
    pieces = QUARTER if which == 'quarter' else FRONT
    heads = HEADS[which][0]
    return {n: p for n, p in pieces.items() if n not in heads}, {n: pieces[n] for n in heads}


@lru_cache(maxsize=None)
def picture(which, part):
    """A body or a head as one still image, with the place of its neck."""
    image = Image.new('RGBA', (FRAME_SIZE[0]*3, FRAME_SIZE[1]*3))
    shift = 0. if which == 'side' else MIDDLE
    for piece in drawing(which)[part].values():
        stamp(image, piece, 3, (piece.pivot[0]+shift, piece.pivot[1]+DROP))
    x, y = HEADS[which][1]
    return image, (x+shift, y+DROP)


def turning(i):
    body, face, way, look, lean = TURN[i]
    c = Scene(sys.modules[__name__], subpixel=True)
    nape = picture(body, 0)[1]
    for name, which, part, side_, at in (('turn_body', body, 0, way, None), ('turn_head', face, 1, look, nape)):
        image, neck_at = picture(which, part)
        if at is None:
            pivot, place = (MIDDLE, FRAME_SIZE[1]/2), (MIDDLE, FRAME_SIZE[1]/2)
        else:
            x = at[0] if way > 0 else 2*MIDDLE-at[0]
            pivot, place = neck_at, (x, at[1])
        with c.part(name, at=place, degrees=0. if at is None else lean, key=(name, which, side_)):
            if not c.cached:
                art = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if side_ < 0 else image
                px = FRAME_SIZE[0]-pivot[0] if side_ < 0 else pivot[0]
                box = art.getbbox()
                c.local.image.alpha_composite(art.crop(box), (round((c.center[0]-px)*3)+box[0], round((c.center[1]-pivot[1])*3)+box[1]))
    return c


# The acting.

def says(t, words, rest):
    """The jaw opens on each word and rests between."""
    jaw = words[int(t*len(words)) % len(words)]
    return replace(rest, jaw=jaw) if jaw else rest


def pose(row, i, n):
    t = clock(row, i, n)
    w = math.tau*t
    # She breathes from the whole body. The neck follows it, then the cloth.
    calm = Pose(up=1.8*math.sin(w), neck=1.2*math.sin(w-.5), nod=1.2*math.sin(w-1.), swing=2.2*math.sin(w-1.4), tail=1.0*math.sin(w-.6))
    if row == 'idle':
        # She is a little far away. She comes back, and it warms her face.
        look = track(t, [(0, 0), (.50, 0), (.60, 1), (.80, 1), (.92, 0), (1, 0)])
        face = FOND if .30 < t < .36 or .56 < t < .59 else WARM if .59 <= t < .82 else SOFT
        return replace(calm, neck=calm.neck+2*look, nod=calm.nod+3-1*look, face=face)
    if row == 'forlorn':
        # Her head hangs. She looks at the floor, shuts her eyes, and breathes out.
        sigh = track(t, [(0, 0), (.45, 0), (.58, 1), (.70, -.6), (.86, 0), (1, 0)])
        return Pose(up=1.1*math.sin(w)+2*sigh, neck=6+.8*math.sin(w-.5), bend=32, nod=7-3*sigh+.8*math.sin(w-1.), swing=1.4*math.sin(w-1.4), tail=.5*math.sin(w), face=GRIEF if .46 < t < .84 else SAD)
    if row in ('sleep_start', 'sleep', 'wake'):
        # Her neck goes down in one long curve, on to a heap of pillows.
        k = 1. if row == 'sleep' else track(t, [(0, 0), (.45, .75), (1, 1)]) if row == 'sleep_start' else track(t, [(0, 1), (.3, .8), (1, 0)])
        breath = 1.6*math.sin(w) if row == 'sleep' else 0.
        return Pose(up=breath, rest=k, neck=14*k, bend=88*k, nod=-88*k+.8*breath, swing=.6*breath, face=FOND if k > .35 else SOFT)
    if row == 'talk_sad':
        # Few words, and low.
        face = says(t, (8, 0, 12, 8, 0, 0, 10, 0, 0, 0, 0, 0), SAD if t < .72 else GRIEF)
        return Pose(up=1.1*math.sin(w), neck=4+math.sin(w-.4), bend=20, nod=7+1.6*math.sin(w-.8), swing=1.6*math.sin(w-1.4), tail=.5*math.sin(w), face=face)
    if row == 'tender':
        # She looks down at the small one in front of her.
        return replace(calm, neck=5+calm.neck, bend=36, nod=5+calm.nod, face=FOND if .62 < t < .74 else TENDER)
    if row == 'talk_tender':
        face = says(t, (10, 16, 8, 0, 12, 16, 0, 10, 0, 0), TENDER if t < .8 else FOND)
        return replace(calm, neck=5+calm.neck, bend=32, nod=5+2.5*math.sin(2*w), swing=2.5*math.sin(2*w-.9), face=face)
    if row == 'walk':
        return Pose(up=2.4*math.sin(2*w)-1., neck=2.2*math.sin(2*w-.9), nod=-2.4*math.sin(2*w-1.4), swing=5*math.sin(2*w-1.6), tail=1.8*math.sin(w-.8))
    if row == 'talk':
        face = says(t, (12, 22, 12, 0, 12, 22, 0, 12, 22, 12), SOFT if t < .55 else WARM)
        return replace(calm, neck=2.*math.sin(w), nod=4*math.sin(2*w), swing=4*math.sin(2*w-.9), face=face)
    if row == 'talk_happy':
        face = says(t, (22, 12, 22, 30, 12, 22, 30, 22, 12, 0), GLAD)
        return replace(calm, up=2.5*abs(math.sin(2*w)), neck=-2+3*math.sin(w), nod=-5+6*math.sin(2*w), swing=6*math.sin(2*w-.9), tail=2*math.sin(2*w), face=face)
    if row == 'notice':
        k = track(t, [(0, 0), (.30, -1), (.62, 1.1), (1, 1)])
        return Pose(up=2*k, neck=-4*k, nod=5*k, swing=8*math.sin(math.pi*t), face=SOFT if t < .22 else WARM)
    if row == 'celebrate':
        # The head goes back, and she laughs from the belly.
        k = track(t, [(0, 0), (.14, -.4), (.30, 1), (.80, 1), (1, 0)])
        ha = math.sin(math.tau*t*6)*min(1., max(0., k))
        face = WARM if t < .16 or t > .92 else GLAD if t > .82 else replace(GLAD, jaw=30 if ha > -.3 else 22)
        return Pose(up=3*ha, neck=-6*k, nod=-14*k+2.5*ha, swing=7*ha+3*k, tail=2.4*math.sin(math.tau*t*3)*k, face=face)
    if row == 'concerned':
        return replace(calm, neck=5+1.2*math.sin(w), bend=8, nod=8+3*math.sin(w-.8), face=Face('worry', 'frown'))
    if row == 'disapprove':
        # She draws back, and lets you think about it.
        return replace(calm, neck=-5+math.sin(w), nod=9+1.5*math.sin(w-.8), face=Face('stern', 'frown' if t < .7 else 'flat'))
    if row == 'affection':
        k = track(t, [(0, 0), (.30, 1), (.74, 1), (1, 0)])
        return replace(calm, neck=8*k, bend=56*k, nod=2.5*math.sin(2*w)*k, swing=5*math.sin(w), face=FOND if .10 < t < .92 else TENDER)
    if row == 'hit':
        k = math.sin(math.pi*t)
        return Pose(neck=-7*k, nod=-6*k, swing=12*k, tail=3*k, face=Face('stern', 'frown'))
    return calm


def render_frame(row, i, n):
    if row == 'turnaround':
        return turning(i).finish()
    if row in ('front', 'walk_toward', 'idle_back', 'walk_away'):
        return end_view(row in ('front', 'walk_toward'), i/n, row.startswith('walk')).finish()
    return side(pose(row, i, n), clock(row, i, n) if row == 'walk' else None).finish()


TRAITS = ['dinosaur', 'sauropod', 'story', 'family', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Jean'},
    'body': {'body_plan': 'Quadruped', 'body_kind': 'Wide', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': "Garrett's mother: an enormous sauropod with a soft, tired face, a flowered plum headscarf, gold hoops, a fringed shawl and a white apron.",
    'gameplay_description': 'She talks, grieves with her head low, laughs with it back, worries, disapproves, and bends her long neck down to someone she is fond of. She does not fight.',
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.turnaround', 'turnaround'), ('interaction.talk', 'talk'),
        ('combat.notice', 'notice'), ('combat.hurt', 'hit'))}}
PARENTS = {'head': 'neck', **{name: piece.parent for name, piece in {**SIDE, **FRONT, **BACK}.items() if piece.parent}}


def render(out_dir, **opts):
    figure = SimpleNamespace(target=TARGET_NAME, parents=PARENTS, box=BODY_BOX)
    return publish(figure, ROWS, render_frame, out_dir, ACTOR_METADATA, frame_size=FRAME_SIZE, gaits={'walk': STROLL})


#: A portrait: the row, the frame, and what part of the frame it shows.
PORTRAITS = {'default': ('idle', (0, 9, 18, 25)), 'speaking': ('talk', range(0, 20, 2)), 'glad': ('celebrate', (9, 11, 13, 15)), 'fond': ('affection', (15,)),
             'sad': ('forlorn', (2, 10, 18, 24, 28, 33)), 'sad_speaking': ('talk_sad', range(0, 24, 2)), 'tender': ('tender', (2, 10, 21, 28)), 'tender_speaking': ('talk_tender', range(0, 20, 2)),
             'worried': ('concerned', (3,)), 'stern': ('disapprove', (3,))}


def portrait(row, i):
    """Her head and the top of her neck, wherever the pose has them."""
    n = next(n for name, n, _ in ROWS if name == row)
    p = pose(row, i, n)
    top, _, _ = neck_spine(BENDS*round(p.bend/BENDS))[-1]
    x, y = add((ROOT[0], ROOT[1]+DROP-p.up), rotate_point(sub(top, ROOT), p.neck))
    half, at = 150, (x+36, y-14 if p.bend < 10 else y+14)
    frame = Image.new('RGBA', (2*half, 2*half))
    frame.alpha_composite(side(p).finish(), (0, 0), (round(at[0])-half, max(0, round(at[1])-half), min(FRAME_SIZE[0], round(at[0])+half), min(FRAME_SIZE[1], round(at[1])+half)))
    return frame


def render_portraits(out_dir, **opts):
    clips = {name: PortraitClip(tuple(portrait(row, i) for i in frames), duration_ms=130 if 'speaking' in name else 700) if len(frames) > 1 else PortraitClip.still(portrait(row, frames[0]))
             for name, (row, frames) in PORTRAITS.items()}
    clips['still'] = PortraitClip.still(portrait('idle', 0))
    return write_portrait_sheet(TARGET_NAME, clips, Path(out_dir), still_clip='still')


TARGETS = {TARGET_NAME: {'render': render, 'render_portraits': render_portraits, 'actor_metadata': ACTOR_METADATA}}
