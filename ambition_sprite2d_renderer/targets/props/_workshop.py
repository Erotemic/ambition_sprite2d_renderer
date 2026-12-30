"""The charging station, Garrett's desk and Scout's assembly drawing."""

import math

from ._district_props import Piece
from ._town_kit import box

INK = (46, 33, 32)
WOOD = (133, 73, 43)
EDGE = (214, 144, 78)
BRASS = (210, 145, 68)
LIGHT = (255, 219, 133)
PAPER = (239, 218, 170)
IRON = (48, 53, 62)
ENAMEL = (58, 89, 86)
GLOW = (123, 246, 210)


class Paint:
    def __init__(self, canvas):
        self.c = canvas

    def rect(self, x, y, right, bottom, colour):
        self.c.put(self.c.mask(box(x, y, right, bottom)), colour)

    def line(self, points, width, colour):
        self.c.put(self.c.mask(lambda pen: pen.line(points, width)), colour)

    def oval(self, x, y, rx, ry, colour):
        self.c.put(self.c.mask(lambda pen: pen.ellipse(x, y, rx, ry)), colour)

    def shape(self, points, colour):
        self.c.put(self.c.mask(lambda pen: pen.poly(points)), colour)

    def stud(self, x, y):
        self.oval(x, y, 1.6, 1.6, INK)
        self.oval(x, y - .35, 1, 1, BRASS)
        self.oval(x - .3, y - .7, .5, .5, LIGHT)


def station(c, _k):
    """Leave the left coil and the right handle to the active devices."""
    p = Paint(c)
    # Insulated lead from the charge cradle to the field coil.
    cable = [(23, 65), (26, 79), (32, 86), (50, 89), (62, 85), (70, 75)]
    p.line(cable, 5, INK)
    p.line([(x, y - .8) for x, y in cable], 1, WOOD)
    for x in (54, 98, 136, 158):
        p.rect(x, 83, x + 9, 96, INK)
        p.rect(x, 86, x + 8, 92, IRON)
    p.rect(47, 16, 172, 87, INK)
    p.rect(49, 18, 170, 84, ENAMEL)
    p.rect(49, 18, 170, 20, (122, 153, 130))
    p.rect(48, 80, 171, 85, IRON)
    p.rect(50, 80, 169, 81, BRASS)
    p.rect(109, 26, 166, 78, IRON)
    p.rect(111, 28, 164, 76, (123, 104, 82))
    for x in (53, 103, 166):
        for y in (23, 76):
            p.stud(x, y)
    # The charge meter and brass terminals.
    p.oval(78, 41, 22, 21, IRON)
    p.oval(78, 40, 20, 19, BRASS)
    p.oval(78, 40, 17, 16, PAPER)
    for i in range(9):
        a = math.pi * (.94 + i * .14)
        p.line([(78 + math.cos(a) * r, 41 + math.sin(a) * r) for r in (11, 14)],
               1.4, INK if i < 7 else (178, 49, 29))
    p.line([(78, 45), (88, 34)], 2, (166, 54, 36))
    p.oval(78, 45, 3, 3, IRON)
    for x in (62, 78, 94):
        p.oval(x, 68, 6, 6, IRON)
        p.oval(x, 68, 4, 4, BRASS)
        p.oval(x, 67, 3, 3, LIGHT if x == 62 else GLOW)
    for x in (118, 124, 130, 136, 142, 148, 154):
        p.rect(x, 11, x + 4, 17, IRON)
        p.rect(x, 12, x + 1, 16, EDGE)
    # The two posts on the left surround the live shrine.
    for x in (4, 41):
        p.rect(x, 32, x + 5, 94, IRON)
        for y in range(40, 78, 4):
            p.rect(x - 1, y, x + 6, y + 3, WOOD)
            p.rect(x, y, x + 6, y + 1, EDGE)
        p.rect(x - 2, 88, x + 7, 96, INK)
    p.line([(6, 34), (6, 20), (14, 13), (36, 13), (44, 20), (44, 34)], 6, IRON)
    p.line([(6, 31), (6, 20), (14, 13), (36, 13), (44, 20), (44, 31)], 2, BRASS)
    p.line([(25, 12), (25, 5), (78, 5), (78, 17)], 3, IRON)


def dock(c, kit, mode, t=0):
    station(c, kit)
    p = Paint(c)
    p.rect(115, 29, 161, 75, IRON)
    p.oval(138, 52, 20, 20, INK)
    p.oval(138, 52, 18, 18, BRASS)
    p.oval(138, 52, 16, 16, (26, 40, 53))
    if mode == "night":
        p.oval(137, 52, 12, 12, LIGHT)
        p.oval(142, 48, 10, 10, (26, 40, 53))
        p.oval(145, 52, 1.7, 1.7, PAPER)
        p.oval(140, 47, 1, 1, PAPER)
        return
    level = (1 - t) ** 2 if mode == "charge" else float(mode == "ready")
    def lamp(lit):
        return tuple(round(a + level * (b - a)) for a, b in zip(ENAMEL, lit))
    p.oval(138, 52, 13, 13, lamp((47, 204, 126)))
    p.shape([(141, 41), (130, 54), (137, 54), (135, 63), (146, 50), (139, 50)], lamp(PAPER))
    if mode == "charge":
        for x in (6, 43):
            for i in range(5):
                y = 36 + 10 * ((i - t*10) % 5)
                p.rect(x-2, y, x+3, y+2.5, lamp(GLOW))


def desk(c, _k):
    """A kneehole desk with turned legs, manuscript and green reading lamp."""
    p = Paint(c)
    for x in (6, 55):
        p.rect(x, 44, x + 7, 73, INK)
        p.rect(x + 1, 44, x + 4, 72, WOOD)
        p.rect(x + 1, 47, x + 2, 71, EDGE)
        for y in (53, 68):
            p.oval(x + 3.5, y, 5, 3, INK)
            p.oval(x + 3, y - .5, 4, 1.6, WOOD)
        p.rect(x - 1, 71, x + 8, 74, INK)
    p.rect(3, 41, 65, 52, INK)
    for x in (5, 35):
        p.rect(x, 43, x + 28, 50, WOOD)
        p.rect(x, 43, x + 28, 44, EDGE)
        p.stud(x + 14, 47)
    p.rect(0, 38, 68, 44, INK)
    p.rect(1, 38, 67, 40, EDGE)
    p.rect(1, 40, 67, 42, WOOD)
    # A pair of bound volumes below loose pages.
    for x, y, tint in ((6, 33, (124, 46, 39)), (9, 28, ENAMEL)):
        p.rect(x, y, x + 23, y + 5, INK)
        p.rect(x + 1, y + 1, x + 22, y + 4, tint)
        p.rect(x + 4, y + 1, x + 6, y + 4, BRASS)
    p.shape([(5, 28), (9, 25), (18, 26), (22, 24), (33, 26), (29, 29), (18, 28)], PAPER)
    p.oval(38, 35, 4, 3, IRON)
    p.line([(38, 34), (32, 16)], 1.3, INK)
    p.shape([(35, 26), (30, 21), (29, 14), (34, 18)], PAPER)
    p.oval(54, 36, 9, 2, INK)
    p.oval(54, 35, 7, 1.2, BRASS)
    p.line([(54, 35), (54, 12), (47, 12)], 4, INK)
    p.line([(53, 34), (53, 11), (47, 11)], 1.8, BRASS)
    p.oval(47, 16, 13, 6, IRON)
    p.oval(47, 16, 11, 5, (41, 123, 92))
    p.oval(43, 14, 5, 1, (136, 189, 141))
    p.oval(47, 20, 12, 2, LIGHT)
    p.oval(47, 21, 6, 1, (255, 247, 210))
    p.line([(60, 16), (60, 25)], .8, BRASS)
    p.oval(60, 26, 1.4, 1.4, BRASS)


def plan(c, _k):
    """A pinned construction drawing above the charging cart."""
    p = Paint(c)
    p.rect(0, 3, 140, 88, INK)
    p.rect(2, 4, 138, 86, WOOD)
    p.rect(3, 4, 137, 5, EDGE)
    p.rect(6, 9, 134, 81, (44, 75, 91))
    for x in range(10, 132, 8):
        p.rect(x, 10, x + .55, 80, (60, 92, 109))
    for y in range(13, 81, 8):
        p.rect(7, y, 133, y + .55, (60, 92, 109))
    chalk = (183, 219, 213)
    for x in (4, 136):
        for y in (7, 84):
            p.stud(x, y)
    for x, s in ((43, 1), (99, .68)):
        def stroke(*points):
            p.line([(x + dx * s, 46 + dy * s) for dx, dy in points], 1.4, chalk)
        stroke((-18,-13), (-16,-18), (-8,-20), (12,-19), (18,-15), (18,-4),
               (13,0), (-13,0), (-18,-4), (-18,-13))
        stroke((-16,-17), (-20,-26))
        p.oval(x - 20*s, 46-27*s, 2, 2, chalk)
        stroke((-9,1), (-7,13), (7,13), (9,1))
        for side in (-1, 1):
            stroke((side*11,4), (side*17,13), (side*17,16))
            stroke((side*5,15), (side*6,23), (side*12,23))
            p.oval(x + s*side*6, 46 - 9*s, 1.7, 3, GLOW)
        stroke((-21,27), (21,27))
    p.line([(65, 25), (77, 18), (114, 18)], .9, chalk)
    p.line([(71, 34), (71, 70)], .9, chalk)
    for y in (34, 70):
        p.line([(68, y), (74, y)], .9, chalk)
    p.rect(115, 69, 133, 80, PAPER)
    for y in (72, 75, 78):
        p.rect(117, y, 129, y + 1, WOOD)


def barn(c, _k):
    """Fix the joinery, the shelves and the windows to the rear wall."""
    from PIL import Image
    import numpy as np
    from ...core.draw import blending_draw
    from ._town_kit import Pen, scale

    panel = Image.new("RGBA", (c.W, c.H), (66, 44, 35, 255))
    p = Pen(blending_draw(panel), c.k, o=c.o)
    rng = c.rand("joinery")
    dark = (55, 39, 34)
    oak = (99, 62, 43)
    trim = (165, 110, 68)

    def beam(x, y, w, h):
        p.rect(x, y, x+w, y+h, dark)
        p.rect(x+1, y+1, x+w-1, y+h-3, oak)
        p.rect(x+2, y+1, x+w-2, y+2, trim)
        if w > h:
            p.line([(x+6, y+5), (x+w*.4, y+4), (x+w-9, y+6)], .7, (130, 81, 48))

    for x in range(0, 1344, 24):
        tone = scale((141, 96, 65), rng.uniform(.86, 1.08))
        p.rect(x+1, 0, x+24, 356, tone)
        p.rect(x+1, 0, x+2, 356, scale(tone, 1.18))
        for _ in range(9):
            a, b = x+rng.uniform(4, 19), rng.uniform(0, 316)
            p.line([(a, b), (a+1, b+22), (a-.7, b+50), (a, b+69)], .65, scale(tone, .87))
        if rng.random() < .65:
            y = rng.randint(54, 309)
            p.ring(x+11, y, 4, .8, scale(tone, .75))
            p.ellipse(x+11, y, 1.6, 4, scale(tone, .7))

    for x in (94, 469, 945):
        y, w, h = 96, 152, 110
        p.rect(x-7, y-7, x+w+7, y+h+7, dark)
        # The valley shows through the glass. The frame and braces stay on the wall.
        panel.paste((185, 224, 228, 35), tuple(round(v) for v in
                    (p._x(x), p._y(y), p._x(x+w), p._y(y+h))))
        for a in (x+12, x+88):
            p.poly([(a, y), (a+9,y), (a-9,y+45)], (246,248,229,52))
        p.rect(x,y,x+w,y+4,(45,32,23,86))
        p.rect(x,y+h-2,x+w,y+h,(251,217,162,150))
        for a in (x+38, x+76, x+114):
            p.rect(a-2,y,a+2,y+h,oak)
        p.rect(x,y+52,x+w,y+57,oak)
        beam(x-12, y+h, w+24, 10)
    for x in (31, 407, 668, 915, 1256, 1320):
        beam(x, 0, 22, 356)
        for dx in (-1, 1):
            for width, tone in ((16,dark), (12,oak), (2,trim)):
                p.line([(x+11,128),(x+11+dx*74,52)],width,tone)
        for y in (120, 290, 324):
            p.ellipse(x+11,y,3,3,dark)
            p.ellipse(x+11,y-1,2,2,(143,130,101))
    beam(0,35,1344,22)
    beam(0,330,1344,26)
    # Spare coils and bins above the loft. The cart has a clear silhouette.
    for x,y,w in ((265,144,136), (265,205,136), (1116,170,137), (1116,231,137)):
        beam(x, y, w, 9)
        for i in range(3):
            a = x+5+i*43
            b = y-rng.randint(23, 39)
            p.rect(a,b,a+39,y,dark)
            p.rect(a+1,b+1,a+38,y-2,(122,82,55))
            p.rect(a,b,a+39,b+4,trim)
            p.rect(a+13,b+10,a+26,b+16,(209,184,134))
            p.line([(a+16,b+13),(a+23,b+13)],1,oak)
    for x, y, r in ((321,89,18), (1173,108,30), (1226,116,17)):
        p.line([(x,y-r-7),(x,y)],4,dark)
        for i in range(4):
            p.ring(x,y,r-i*3,2,(186,121,65))
        p.ellipse(x,y-r-3,3,3,IRON)
    c.rgb[:] = np.asarray(panel)[:,:,:3]
    # The opening starts under the near jamb. Leave the yard visible through it.
    c.alpha[:] = np.asarray(panel)[:, :, 3] / 255.0
    c.alpha[(c.x >= 1306) & (c.y >= 236)] = 0
    # Shade the eaves and the lower wall behind the actors.
    c.tone(np.clip((c.y-197)/141, 0, 1), -.32)
    c.tone(np.clip((82-c.y)/42, 0, 1), -.36)


def press(c, _k, t=None):
    """The clamp holds the ribbon above the tub while the crank turns."""
    p = Paint(c)
    phase = 0 if t is None else t * math.tau
    dx = 1.6 * math.sin(phase * 3)
    p.rect(8, 60, 64, 67, INK)
    for x in (9, 56):
        p.rect(x, 65, x + 6, 72, IRON)
        p.rect(x, 67, x + 5, 69, EDGE)
    p.rect(5, 54, 67, 63, INK)
    p.rect(6, 55, 66, 60, WOOD)
    p.rect(6, 55, 66, 57, EDGE)
    p.rect(12, 18, 18, 55, IRON)
    p.rect(13, 19, 15, 55, BRASS)
    p.rect(10, 17, 40, 22, IRON)
    p.rect(11, 18, 39, 19, LIGHT)
    p.rect(33, 20, 38, 29, INK)
    p.stud(15, 20)
    for i, colour in enumerate(((236, 84, 106), (249, 186, 63), GLOW, (90, 159, 242), (182, 107, 215))):
        x = 10 + i * 7
        p.rect(x, 10, x + 6, 17, INK)
        p.rect(x+1, 12, x + 5, 16, colour)
        p.rect(x+1, 8, x + 5, 11, WOOD)
        p.rect(x+1, 8, x + 5, 9, LIGHT)
        p.rect(x+1, 12, x + 2, 14, PAPER)
    x = 35 + dx
    p.rect(x-17, 39, x+17, 55, INK)
    p.rect(x-15, 42, x+15, 53, WOOD)
    p.rect(x-11, 42, x+6, 53, (189, 91, 52))
    p.rect(x-9, 42, x-6, 52, EDGE)
    p.rect(x-18, 48, x+18, 51, IRON)
    p.rect(x-17, 48, x+17, 49, BRASS)
    for u in (-12, 0, 12):
        p.stud(x+u, 50)
    for rx, ry, colour in ((20, 6, INK), (18.6, 5, EDGE), (16, 4, WOOD), (15, 3, (125, 78, 154))):
        p.oval(x, 39, rx, ry, colour)
    p.oval(55, 42, 6, 6, IRON)
    p.oval(55, 42, 4, 4, BRASS)
    end = (55 + 10 * math.cos(phase-.9), 42 + 10 * math.sin(phase-.9))
    p.line([(55, 42), end], 4, INK)
    p.line([(55, 42), end], 2, EDGE)
    p.oval(*end, 4, 3, INK)
    p.oval(*end, 3, 2, WOOD)
    p.stud(55, 42)
    for side in (-1, 1):
        for w, h, col in ((10, 6, INK), (8.5, 4, (226, 69, 98))):
            p.shape([(35, 28), (35+w*side, 28-h), (35+w*side, 28+h)], col)
    p.oval(35, 28, 3, 3, INK)
    p.oval(35, 28, 2, 2, LIGHT)
    if t is not None:
        for i, col in enumerate(((165, 103, 217), (232, 146, 187), (253, 212, 197))):
            r = (1-t) * 6 + .4
            u = 48 + 6*t + i*3 + math.sin(phase + i)*3
            v = 35 - t*27 + i*2
            p.oval(u, v, r, r, col)
            p.oval(u-1, v-r*.55, r*.5, r*.25, PAPER)


PIECES = {
    "workshop_dye_press": Piece((0, 0, 72, 72), press, px=4, actions=(("work", 8, 80, press),)),
    "workshop_rear_wall": Piece((0, 0, 1344, 356), barn),
    "workshop_charge_station": Piece((0, 0, 180, 96), lambda c, k: dock(c, k, "dim"), px=3, actions=(
        ("night", 1, 400, lambda c, k: dock(c, k, "night")),
        ("ready", 1, 400, lambda c, k: dock(c, k, "ready")),
        ("charge", 12, 90, lambda c, k, t: dock(c, k, "charge", t)),
    )),
    "workshop_manuscript_desk": Piece((0, 0, 68, 74), desk),
    "workshop_assembly_plan": Piece((0, 0, 140, 88), plan),
}
