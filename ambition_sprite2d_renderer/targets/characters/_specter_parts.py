"""The parts of the Decomposing Specter, painted about their joints.

Points are in the figure units of the standing pose: 1285 units from his soles
to his cap. ``U`` turns them into frame pixels. A limb part hangs straight down
from its joint, so its draw needs one angle.

One side of him is flesh and bone and the other side is ectoplasm. A limb
painter takes the ``Skin`` of its side.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from PIL import ImageFilter

from ...authoring.common_draw import Canvas
from ...authoring.part_ink import fill, shape as inked_shape, smooth, soften, stroke

U = .14
INK = '#120c1a'
COAT, COAT_DARK, COAT_LIGHT = '#733466', '#45214f', '#94497f'
GOLD, GOLD_DARK, GOLD_LIGHT = '#dda254', '#8e5a35', '#ffdf96'
FRAY = '#dfb4a8'
TROUSER, TROUSER_DARK, TROUSER_LIGHT = '#574662', '#33263f', '#76617c'
LEATHER, LEATHER_DARK, LEATHER_LIGHT = '#5b4550', '#33252f', '#87696c'
BONE, BONE_DARK, BONE_LIGHT = '#cfccc0', '#858a9c', '#f1ecdc'
ECTO_INK, ECTO_DEEP, ECTO_DARK, ECTO, ECTO_LIGHT, ECTO_CORE = (
    '#0d3440', '#17545e', '#2b8486', '#52c0ac', '#92efd2', '#e4fff6')


@dataclass(frozen=True)
class Skin:
    name: str
    ink: str
    base: str
    dark: str
    light: str
    line: str


FLESH = Skin('flesh', INK, BONE, BONE_DARK, BONE_LIGHT, '#5d6073')
GHOST = Skin('ghost', ECTO_INK, ECTO, ECTO_DARK, ECTO_LIGHT, ECTO_DEEP)


def shape(c, outline, color, marks=(), edge=INK, w=11.):
    inked_shape(c, outline, color, marks, edge, w, unit=U)


def scaled(points):
    return [(x * U, y * U) for x, y in points]


def rag(sides, teeth):
    """A cloth outline: smooth down its sides, sharp along its torn hem."""
    return smooth(sides, closed=False) + list(teeth)


def line(c, points, color, width):
    c.line(scaled(points), color, width * U)


def disk(c, at, r, color, edge=None, w=6.):
    c.disk((at[0] * U, at[1] * U), r * U, color, edge, w * U)


# --- head ---------------------------------------------------------------------

HEAD_JOINT, JAW_JOINT, CAP_JOINT = (1010, 320), (1055, 292), (1060, 180)


def skull(c, ghost):
    """The skull. ``ghost`` paints the one that floats off when he falls apart."""
    base, dark, light, ink = (ECTO, ECTO_DARK, ECTO_LIGHT, ECTO_INK) if ghost else (BONE, BONE_DARK, BONE_LIGHT, INK)
    face = [(940, 240), (948, 180), (1030, 128), (1130, 112), (1208, 142), (1246, 185), (1263, 222), (1250, 252),
            (1254, 296), (1236, 318), (1214, 320), (1208, 348), (1142, 346), (1124, 318), (1098, 306), (1045, 304),
            (1010, 312), (972, 298), (945, 272)]
    shape(c, smooth(face), base, [
        fill([(925, 170), (985, 150), (1000, 230), (1050, 285), (1110, 300), (1100, 330), (930, 330)], dark),
        fill([(1050, 135), (1130, 116), (1205, 150), (1170, 178), (1090, 172), (1050, 200)], light),
        fill([(1205, 205), (1255, 205), (1262, 225), (1215, 218)], light),
        fill([(1120, 300), (1180, 296), (1210, 322), (1200, 350), (1130, 345)], light),
        stroke([(1150, 110), (1182, 150), (1176, 172), (1202, 196)], ECTO_DARK, 9),
        stroke([(1040, 130), (1060, 160), (1052, 190), (1075, 214)], dark, 7),
        stroke([(1085, 300), (1110, 285), (1150, 292)], dark, 8)], ink)
    # The ear hangs on by habit.
    shape(c, smooth([(984, 238), (1014, 226), (1040, 252), (1034, 296), (1012, 318), (990, 300), (980, 266)]), base,
          [fill([(1000, 250), (1022, 246), (1026, 280), (1010, 300), (998, 278)], ink)], ink, 9)
    for (x, y), rx, ry, turn in (((1141, 243), 44, 40, -8), ((1230, 250), 19, 33, 14)):
        c.oval((x * U, y * U), rx * U, ry * U, '#07131c', ink, 5 * U, turn)
        c.oval((x * U, y * U), rx * .68 * U, ry * .68 * U, ECTO_DARK, None, 0, turn)
        c.oval((x * U, y * U), rx * .5 * U, ry * .5 * U, ECTO_LIGHT, None, 0, turn)
        c.oval(((x + 2) * U, (y - 1) * U), rx * .3 * U, ry * .3 * U, '#ffffff', None, 0, turn)
    # A scowl: the brow comes down toward the nose.
    line(c, [(1092, 196), (1140, 194), (1192, 222)], ink, 13)
    line(c, [(1212, 220), (1246, 206)], ink, 11)
    shape(c, [(1192, 306), (1206, 274), (1220, 306), (1207, 298)], ink, edge=ink, w=4)
    for x in range(1148, 1208, 15):
        shape(c, [(x - 7, 338), (x + 7, 338), (x + 5, 362), (x - 4, 364)], light, edge=ink, w=4)


def jaw(c, ghost):
    base, dark, light, ink = (ECTO, ECTO_DARK, ECTO_LIGHT, ECTO_INK) if ghost else (BONE, BONE_DARK, BONE_LIGHT, INK)
    shape(c, smooth([(1062, 290), (1200, 322), (1196, 396), (1118, 400), (1070, 350)]), '#0a0713', edge=ink, w=4)
    shape(c, smooth([(1036, 288), (1066, 282), (1082, 326), (1108, 362), (1136, 388), (1192, 384), (1200, 404), (1184, 448),
                     (1150, 440), (1118, 452), (1062, 396), (1040, 346)]), base, [
        fill([(1030, 280), (1056, 290), (1064, 350), (1110, 410), (1120, 460), (1040, 400)], dark),
        fill([(1130, 396), (1190, 392), (1180, 420), (1136, 424)], light)], ink)
    for x in range(1138, 1196, 15):
        shape(c, [(x - 6, 392), (x + 5, 391), (x + 4, 372), (x - 4, 370)], light, edge=ink, w=4)


def cap(c):
    """The bellhop's cap, two gold bands on it."""
    shape(c, smooth([(898, 132), (936, 74), (1040, 28), (1124, 18), (1146, 44), (1174, 116), (1062, 164), (936, 226), (914, 184)]), COAT, [
        fill([(885, 120), (950, 60), (984, 120), (994, 210), (930, 245)], COAT_DARK),
        fill([(1070, 24), (1118, 20), (1160, 110), (1112, 134)], COAT_LIGHT),
        stroke([(896, 134), (940, 80), (1040, 36), (1126, 26)], GOLD, 15),
        stroke([(912, 190), (985, 146), (1070, 108), (1166, 82)], GOLD_DARK, 24),
        stroke([(910, 184), (985, 140), (1070, 102), (1166, 76)], GOLD, 17),
        stroke([(1030, 116), (1080, 95), (1130, 82)], GOLD_LIGHT, 8)])
    brim = smooth([(934, 230), (1010, 194), (1100, 152), (1194, 124)], closed=False)
    line(c, brim, INK, 40)
    line(c, brim, COAT_DARK, 22)
    line(c, [(x, y - 4) for x, y in brim], COAT_LIGHT, 9)


# --- trunk --------------------------------------------------------------------

WAIST = (705, 700)


def ribs(c):
    """What is left in the coat: a spine, ribs, and the light that moves them."""
    shape(c, smooth([(700, 610), (800, 580), (930, 560), (965, 610), (900, 690), (830, 760), (700, 770), (670, 690)]),
          '#0c1420', [fill([(720, 640), (850, 600), (930, 600), (840, 720), (740, 760)], ECTO_DEEP)], ECTO_INK, 7)
    for k in range(4):
        x = 748 + k * 46
        line(c, smooth([(x - 26, 640 - k * 14), (x + 30, 652 - k * 14), (x + 44, 700 - k * 20), (x + 8, 742 - k * 22)], closed=False), ECTO_INK, 22)
        line(c, smooth([(x - 26, 640 - k * 14), (x + 30, 652 - k * 14), (x + 44, 700 - k * 20), (x + 8, 742 - k * 22)], closed=False),
             ECTO_LIGHT if k % 2 else ECTO, 12)


def torso(c):
    """The neck, and the hunched coat with its gold front."""
    shape(c, smooth([(968, 292), (1040, 300), (1052, 400), (1040, 470), (960, 470), (940, 380)]), '#3b3d55', [
        stroke([(985, 300), (998, 360), (990, 430)], '#7d8299', 16), stroke([(1022, 310), (1030, 370), (1016, 440)], '#5d6079', 12)])
    shape(c, smooth([(948, 304), (900, 330), (806, 322), (724, 372), (672, 480), (642, 590), (634, 660), (664, 722), (726, 730),
                     (760, 676), (830, 640), (920, 610), (994, 562), (1030, 512), (1044, 470), (1012, 428), (976, 350)]), COAT, [
        fill([(620, 560), (680, 500), (740, 560), (790, 600), (900, 560), (990, 530), (1000, 600), (720, 760), (620, 740)], COAT_DARK),
        fill([(740, 366), (820, 324), (900, 336), (880, 390), (780, 420), (720, 450)], COAT_LIGHT),
        stroke([(650, 640), (700, 612), (730, 640)], INK, 7), stroke([(690, 560), (740, 540), (790, 566)], INK, 7),
        stroke([(724, 734), (790, 640), (876, 512), (950, 524), (1050, 476)], GOLD_DARK, 26),
        stroke([(720, 728), (786, 634), (872, 506), (950, 517), (1050, 470)], GOLD, 17),
        stroke([(800, 610), (868, 512), (900, 510)], GOLD_LIGHT, 7)])
    # The stand of the collar.
    shape(c, [(948, 300), (972, 334), (1018, 422), (986, 486), (930, 420), (896, 344)], COAT, [
        fill([(896, 340), (930, 330), (950, 440), (980, 490), (920, 430)], COAT_DARK),
        stroke([(956, 306), (1010, 420), (982, 482)], GOLD, 14)])
    for at in ((900, 548), (858, 590), (806, 636), (984, 536)):
        disk(c, at, 13, GOLD, INK)
        disk(c, (at[0] - 3, at[1] - 4), 4, GOLD_LIGHT)


def epaulette(c):
    """Rests on the shoulder seam and hides the joint of the sleeve."""
    shape(c, smooth([(738, 346), (780, 314), (850, 310), (906, 346), (932, 410), (908, 448), (850, 444), (818, 380)]), GOLD, [
        fill([(730, 350), (810, 370), (850, 450), (820, 470), (740, 400)], GOLD_DARK),
        fill([(848, 340), (884, 360), (900, 418), (868, 424), (850, 380)], COAT),
        stroke([(780, 326), (850, 322), (900, 356), (920, 410)], GOLD_LIGHT, 9)])


def tag(c):
    """The number of the room he never left: 307."""
    line(c, [(0, 0), (4, 22)], GOLD_DARK, 9)
    shape(c, [(-42, 20), (44, 20), (44, 74), (-42, 74)], GOLD, [fill([(-50, 58), (50, 54), (50, 84), (-50, 84)], GOLD_DARK)], INK, 8)
    for points in ([(-30, 32), (-12, 32), (-20, 46), (-10, 54), (-20, 64), (-31, 60)], [(-2, 34), (10, 34), (10, 62), (-2, 62), (-2, 34)],
                   [(20, 33), (36, 33), (24, 64)]):
        line(c, points, INK, 6)


def keys(c):
    c.disk((0, 26 * U), 24 * U, (0, 0, 0, 0), INK, 15 * U)
    c.disk((0, 26 * U), 24 * U, (0, 0, 0, 0), GOLD, 8 * U)
    for turn in (24, -20, 2):
        a = math.radians(turn)
        def at(x, y):
            return (x * math.cos(a) - y * math.sin(a), 46 + x * math.sin(a) + y * math.cos(a))
        for color, w in ((INK, 19), (GOLD, 10)):
            line(c, [at(0, 0), at(0, 92)], color, w)
            line(c, [at(0, 66), at(22, 66)], color, w)
            line(c, [at(0, 88), at(24, 88)], color, w)
        disk(c, at(0, 4), 10, GOLD_LIGHT, INK, 5)


def skirt(c, sway):
    """The torn skirts of his coat, from the waist; ``sway`` swings the hem."""
    def hung(points):
        return [(x + sway * (max(0., y) / 260.) ** 1.6, y) for x, y in points]
    back = rag([(-60, -60), (-84, 40), (-150, 130)], [(-236, 296), (-196, 262), (-178, 300), (-150, 210), (-104, 244), (-70, 150), (60, 160), (160, 180), (206, 236), (150, 90), (84, -20), (66, -60)])
    shape(c, hung(back), COAT_DARK, [('line', hung([(-236, 296), (-196, 262), (-178, 300), (-150, 210), (-104, 244), (-70, 150)]), FRAY, 12),
                                     ('fill', hung([(-140, 180), (-120, 60), (-90, 60), (-110, 240)]), '#5a2a58', 0)])
    teeth = [(-76, 252), (-36, 204), (-14, 268), (14, 196), (44, 130), (72, 190), (104, 268), (112, 180), (120, 120)]
    shape(c, hung(rag([(-62, -60), (-70, 60), (-84, 140)], teeth) + smooth([(120, 120), (96, 30), (72, -60)], closed=False)), COAT, [
        fill(hung([(-90, 60), (-46, 40), (-50, 260), (-100, 260)]), COAT_DARK),
        fill(hung([(0, 0), (30, 0), (34, 130), (0, 200), (-14, 120)]), COAT_LIGHT),
        stroke(hung([(-24, 0), (-30, 70), (-22, 150)]), COAT_DARK, 9), stroke(hung([(58, 0), (76, 70), (84, 160)]), COAT_DARK, 9),
        ('line', hung([(-84, 140)] + teeth), FRAY, 15)])


# --- limbs --------------------------------------------------------------------

UPPER_ARM, FOREARM, THIGH, SHIN, SOLE = 228., 222., 232., 240., 100.


def sleeve(c, skin):
    teeth = [(104, 326), (72, 262), (44, 352), (16, 258), (-18, 306), (-42, 236), (-104, 318), (-92, 190)]
    ghostly = skin is GHOST
    base, dark, light = ('#4d3a6d', '#2b2850', '#6f5a94') if ghostly else (COAT, COAT_DARK, COAT_LIGHT)
    # The lining shows behind the tears.
    shape(c, [(-86, 180), (88, 190), (84, 290), (30, 300), (-30, 286), (-80, 280)], '#1c1a33', edge=INK, w=6)
    shape(c, rag([(-92, 190), (-80, 60), (-72, -20), (-48, -72), (8, -88), (62, -62), (82, 10), (84, 130), (94, 220)], teeth), base, [
        fill([(-110, -40), (-40, -60), (-34, 60), (-40, 180), (-60, 330), (-120, 330)], dark),
        fill([(20, -80), (70, -50), (80, 60), (40, 80), (26, 10)], light),
        stroke([(-60, 100), (-10, 124), (50, 112)], dark, 10), stroke([(-50, 150), (0, 170), (60, 150)], dark, 9),
        stroke([(20, 180), (28, 230), (18, 280)], dark, 9),
        ('line', teeth, ECTO_LIGHT if ghostly else FRAY, 15)])


def forearm(c, skin):
    shape(c, smooth([(-34, -20), (-42, 40), (-28, 130), (-26, 200), (-32, 246), (30, 246), (26, 200), (26, 120), (42, 40), (30, -20)]), skin.base, [
        fill([(-60, -30), (-14, -30), (-16, 60), (-6, 150), (-10, 260), (-60, 260)], skin.dark),
        fill([(14, 20), (32, 40), (20, 120), (18, 220), (8, 130)], skin.light),
        stroke([(-4, 40), (4, 120), (0, 210)], skin.line, 6)], skin.ink)
    if skin is GHOST:
        for x, y, k in ((-34, 60, 1.), (30, 120, -.8)):
            shape(c, smooth([(x, y), (x - 26 * k, y - 34), (x - 34 * k, y - 84), (x - 8 * k, y - 50), (x + 2 * k, y - 20)]), ECTO_LIGHT, edge=ECTO_INK, w=6)


def hand(c, skin, curl, spread):
    """Four long claws and a thumb. ``curl`` closes them; ``spread`` fans them."""
    def digit(base, heading, lengths, width):
        points, at, a = [base], base, heading
        for k, length in enumerate(lengths):
            a += (curl if heading < 90 else -curl) * (.45 + .4 * k)
            r = math.radians(a)
            at = (at[0] + math.sin(r) * length, at[1] + math.cos(r) * length)
            points.append(at)
        widths = [width, width * .95, width * .8, 4.]
        left, right = [], []
        for k, p in enumerate(points):
            q0, q1 = points[max(0, k - 1)], points[min(len(points) - 1, k + 1)]
            n = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
            nx, ny = -(q1[1] - q0[1]) / n, (q1[0] - q0[0]) / n
            left.append((p[0] + nx * widths[k], p[1] + ny * widths[k]))
            right.append((p[0] - nx * widths[k], p[1] - ny * widths[k]))
        shape(c, left + right[::-1], skin.base, [
            ('fill', left + [(p[0], p[1]) for p in points[::-1]], skin.dark, 0),
            ('fill', [points[2], left[2], left[3], right[3], right[2]], skin.light, 0)], skin.ink, 10)
        disk(c, points[1], width * .55, skin.light)
    digit((-30, 40), -48 - spread * .6, (50, 42, 38), 21)
    for k, (x, y) in enumerate(((44, 84), (18, 98), (-10, 100), (-36, 88))):
        digit((x, y), 24 - 15 * k + spread * (1.5 - k), (72 - abs(k - 1.4) * 6, 58, 52), 20)
    shape(c, smooth([(-28, -14), (-44, 40), (-54, 92), (-10, 118), (50, 102), (52, 46), (28, -14)]), skin.base, [
        fill([(-70, -20), (-16, -20), (-24, 60), (-10, 130), (-70, 130)], skin.dark),
        fill([(16, 10), (44, 50), (40, 92), (14, 80)], skin.light),
        stroke([(-8, 20), (-14, 90)], skin.line, 5), stroke([(12, 20), (18, 92)], skin.line, 5)], skin.ink)


def thigh(c, skin):
    if skin is GHOST:
        shape(c, smooth([(-60, -30), (0, -56), (58, -30), (68, 60), (54, 150), (44, 236), (0, 262), (-42, 236), (-58, 130), (-68, 40)]), ECTO_DARK, [
            fill([(-80, -40), (-30, -50), (-34, 80), (-14, 180), (-24, 270), (-80, 270)], ECTO_DEEP),
            fill([(14, -30), (50, 0), (50, 90), (30, 200), (14, 190), (28, 90)], ECTO),
            stroke([(40, 10), (44, 90), (28, 190)], ECTO_LIGHT, 9)], ECTO_INK)
        return
    teeth = [(66, 300), (42, 246), (18, 316), (-8, 250), (-34, 298), (-52, 236)]
    shape(c, rag([(-60, 200), (-66, 60), (-54, -40), (0, -60), (56, -36), (68, 60), (62, 200)], teeth), TROUSER, [
        fill([(-90, -60), (-24, -60), (-28, 80), (-20, 320), (-90, 320)], TROUSER_DARK),
        fill([(24, -30), (56, 0), (56, 150), (34, 190), (32, 70)], TROUSER_LIGHT),
        stroke([(-30, 160), (10, 182), (56, 166)], TROUSER_DARK, 9), stroke([(0, 40), (24, 90), (16, 150)], TROUSER_DARK, 7),
        ('line', teeth, '#a08593', 9)])


def shin(c, skin):
    if skin is GHOST:
        shape(c, smooth([(-38, -30), (6, -48), (44, -22), (50, 34), (34, 90), (28, 170), (26, 250), (0, 272), (-26, 250), (-22, 180), (-32, 130),
                         (-62, 96), (-42, 66), (-46, 16)]), ECTO_DARK, [
            fill([(-70, -40), (-14, -40), (-18, 100), (-6, 280), (-60, 280)], ECTO_DEEP),
            fill([(10, -30), (36, 0), (24, 90), (18, 270), (0, 260), (4, 120)], ECTO),
            stroke([(28, 0), (18, 100), (12, 230)], ECTO_LIGHT, 10)], ECTO_INK)
        return
    shape(c, smooth([(-30, -22), (0, -36), (34, -20), (30, 30), (16, 90), (14, 180), (30, 240), (24, 262), (-26, 262), (-30, 236), (-14, 180), (-14, 90), (-32, 30)]), BONE, [
        fill([(-50, -40), (-10, -40), (-8, 100), (-4, 270), (-50, 270)], BONE_DARK), stroke([(12, 20), (6, 100), (8, 220)], BONE_LIGHT, 7)])
    # Rags of the trouser leg, still tied below the knee.
    teeth = [(46, 170), (30, 128), (10, 208), (-14, 140), (-50, 236), (-54, 150), (-104, 190), (-70, 96)]
    shape(c, rag([(-60, 40), (-20, 20), (40, 34), (52, 90)], teeth), TROUSER, [
        fill([(-120, 30), (-30, 20), (-34, 120), (-40, 250), (-120, 250)], TROUSER_DARK), ('line', teeth, '#a08593', 9)])


def flame_foot(c, flicker):
    """The ghost leg has no foot. It runs out along the floor."""
    f = flicker * 14
    shape(c, smooth([(-20, -46), (24, -46), (30, 10), (60, 44), (104, 58), (138, 38 - f), (150 + f, 74), (110, 98), (0, 102), (-80, 100), (-132 - f, 82),
                     (-84, 74), (-44, 50), (-66, 14 - f), (-26, 16)]), ECTO_DARK, [
        fill([(-150, 60), (-50, 50), (-14, 40), (10, 110), (-140, 110)], ECTO_DEEP),
        fill([(4, -50), (24, -40), (20, 20), (50, 60), (100, 76), (40, 90), (-10, 60)], ECTO),
        stroke([(16, -30), (12, 20), (36, 64), (90, 80)], ECTO_LIGHT, 10)], ECTO_INK)


def boot(c):
    shape(c, smooth([(-50, -56), (0, -40), (46, -58), (50, -10), (92, 20), (146, 34), (172, 66), (172, 98), (60, 100), (-58, 100), (-66, 56), (-54, 0)]), LEATHER, [
        fill([(-80, -60), (-24, -50), (-20, 40), (10, 100), (-80, 110)], LEATHER_DARK),
        fill([(70, 34), (130, 44), (150, 66), (90, 66)], LEATHER_LIGHT),
        stroke([(-30, 14), (20, 22), (62, 0)], LEATHER_LIGHT, 12), stroke([(-34, -40), (0, -26), (40, -44)], INK, 10),
        ('line', [(-80, 82), (180, 82)], INK, 7), ('line', [(-80, 93), (180, 93)], '#7b6263', 12)])


# --- ectoplasm ----------------------------------------------------------------

def ribbon(c, phase, length, lift):
    """A streamer of ectoplasm: ``phase`` runs a wave down it, ``lift`` raises its end."""
    n = 15
    spine = [(-length * k / (n - 1), -lift * (k / (n - 1)) ** 1.3 + math.sin(phase - k * .52) * (10 + 40 * k / (n - 1))) for k in range(n)]
    width = [34 * math.sin(math.pi * min(1., .22 + .80 * (k / (n - 1)))) ** .8 * (1 + .16 * math.sin(k * 2.1 + phase)) + 1.5 for k in range(n)]
    top = [(x, y - w) for (x, y), w in zip(spine, width)]
    low = [(x, y + w) for (x, y), w in zip(spine, width)]
    shape(c, smooth(top + low[::-1], steps=4), ECTO_DARK, [
        ('fill', smooth([(x, y - w) for (x, y), w in zip(spine, width)] + [(x, y + w * .1) for (x, y), w in zip(spine, width)][::-1], steps=4), ECTO, 0),
        ('line', smooth([(x, y - w * .72) for (x, y), w in zip(spine, width)][1:10], closed=False), ECTO_LIGHT, 13)], ECTO_INK, 6)
    k = 9
    x, y = spine[k]
    shape(c, smooth([(x - 60, y - 66), (x - 20, y - 84), (x + 34, y - 72), (x - 10, y - 66)]), ECTO, edge=ECTO_INK, w=5)


def shard(c, size, color=ECTO_LIGHT):
    shape(c, [(0, -size), (size * .42, 0), (0, size * 1.2), (-size * .36, size * .2)], color, edge=ECTO_INK, w=5)


def glow(c, radius, color, alpha):
    disk(c, (0, 0), radius, color + f'{alpha:02x}')
    soften(c, radius * U * .42)


def tell(c, size):
    """Three strokes over his cap: the attack is on its way."""
    for turn in (-38, 0, 38):
        a = math.radians(turn)
        ends = [(math.sin(a) * r, -math.cos(a) * r) for r in (70, 70 + 80 * size)]
        line(c, ends, ECTO_INK, 34)
        line(c, ends, ECTO_CORE, 18)


def crescent(c, start, end, fade):
    """The slash: thin where it began, full where the claws are now."""
    outer, inner, core = 840., 560., 700.
    n = 26
    def arc(radius, bite=0., a0=start, a1=end):
        out = []
        for k in range(n + 1):
            t = k / n
            a = math.radians(a0 + (a1 - a0) * t)
            r = radius + bite * (1. - math.sin(math.pi * min(1., t ** 1.5)) ** .7)
            out.append((math.cos(a) * r, math.sin(a) * r))
        return out
    def band(radius, back, color, alpha):
        return arc(radius) + arc(back, radius - back)[::-1], color + f'{int(255 * alpha * fade):02x}'
    if c.cached:
        return
    glow_layer = Canvas(c.local_size, c.s)
    for radius, back, color, alpha, blur in ((outer + 12, inner - 20, ECTO, .55, 5.), (outer, inner, ECTO, .92, 0.), (outer - 6, core - 40, ECTO_LIGHT, .95, 0.), (outer - 14, core + 60, '#ffffff', .9, 0.)):
        layer = Canvas(c.local_size, c.s) if not blur else glow_layer
        points, ink = band(radius, back, color, alpha)
        layer.poly([c._pt(p) for p in scaled(points)], ink, None)
        image = layer.image.filter(ImageFilter.GaussianBlur(blur * c.s)) if blur else layer.image
        c.local.image.alpha_composite(image)
    # Streaks that the claws leave inside the arc.
    for k, r in enumerate((500, 440, 395)):
        span = (end - start) * (.42 - .08 * k)
        points = [(math.cos(math.radians(end - 14 - span * t / 8)) * r, math.sin(math.radians(end - 14 - span * t / 8)) * r) for t in range(9)]
        layer = Canvas(c.local_size, c.s)
        layer.line([c._pt(p) for p in scaled(points)], ECTO_LIGHT + f'{int(210 * fade):02x}', (18 - 4 * k) * U)
        c.local.image.alpha_composite(layer.image)


def mode_ghost(c, stretch, phase):
    """A mode of his spectrum, let go. The low mode is round and slow; the high
    mode is drawn out thin along its way. The head leads at the origin."""
    tail = 210 * stretch
    wag = [26 * math.sin(phase + k * 1.3) for k in range(5)]
    slim = 1. / math.sqrt(stretch)
    body = [(66, -10), (40, -66), (-20, -76), (-70, -50 * slim), (-tail * .55, -44 * slim + wag[0]), (-tail, -30 * slim + wag[1]),
            (-tail * .62, -2 + wag[2]), (-tail * .92, 34 * slim + wag[3]), (-tail * .5, 40 * slim + wag[2]), (-tail * .62, 84 * slim + wag[4]),
            (-60, 58 * slim), (0, 66), (52, 40)]
    shape(c, smooth(body), ECTO, [
        fill([(-tail, 0), (-60, 10), (20, 40), (50, 50), (0, 90), (-tail, 110)], ECTO_DARK),
        fill([(50, -20), (30, -54), (-20, -64), (-60, -40), (-10, -36), (30, -8)], ECTO_LIGHT)], ECTO_INK, 8)
    for x in (8, 42):
        c.oval((x * U, -14 * U), 11 * U, 17 * U, '#07131c', None)
    c.oval((28 * U, 18 * U), 7 * U, 9 * U, '#07131c', None)


def null_eyes(c):
    """The null mode has no energy to leave with. Two eyes stay."""
    for x in (-40, 40):
        for r, color in ((38, ECTO_DARK), (31, ECTO_LIGHT), (15, '#07131c')):
            c.oval((x * U, 0), r * .82 * U, r * U, color, None)
