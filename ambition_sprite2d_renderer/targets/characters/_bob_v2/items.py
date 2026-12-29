"""Bob's multi-tool, and what else he carries. Each item is one layer over the base drawing, in his units.

The multi-tool is a red handle that he wears on his belt. When he takes it, a tool forms on it out of light: the wrench, the
rivet gun, the bulkhead or the analyzer. Each tool has the same handle, and ``forming`` draws it as light round a solid handle.

An item that he holds is drawn along +x with the middle of his near fist at (0, 0), so a pose gives only an angle and how
far up the handle he holds it. ``HULL`` is the part of an item that hits.
"""
import math
import re

from .._cast.palette import register
from .drawing import C, FINE, INK, SHADE, c, rounded

register(b_steel='#c9d2de', b_steel_sh=None, b_steel_lt='#eef3f8', b_grip='#c8452f', b_grip_sh=None, b_iron='#59657a', b_iron_sh=None, b_screen='#5fe0c8',
         b_screen_sh=None, b_paper='#f7ecd2', b_paper_sh=None)
for k in ('b_steel_sh', 'b_steel_lt', 'b_grip_sh', 'b_iron_sh', 'b_screen_sh', 'b_paper_sh'): SHADE[k] = 1.0

WRENCH = 372            # from the end of the handle to the tips of the jaws
HEAD_AT = 262           # where the head starts
TAIL = 66               # the handle that is always left behind his near fist


def handle(p, x=0, upright=False):
    """The handle of the multi-tool from ``x`` along +x: a red grip with a steel collar, where the tools form."""
    if upright: p.out.append('<g transform="rotate(-90)">')
    X = lambda u, y: (x + u, y); K = lambda u, y: c(x + u, y)
    p.shape([K(0, -17), X(74, -19), K(134, -18), K(134, 18), X(74, 19), K(0, 17), X(-7, 9), X(-7, -9)], 'b_grip', ([K(-15, 5), K(150, 6), K(150, 40), K(-15, 40)], 'b_grip_sh'))
    p.shape([K(130, -21), K(148, -21), K(148, 21), K(130, 21)], 'b_steel', ([K(120, 6), K(160, 6), K(160, 40), K(120, 40)], 'b_steel_sh'))
    p.disc(x + 9, 0, 5, 5, INK, 0)
    if upright: p.out.append('</g>')


def forming(p, draw, *grip, **kw):
    """The tool of ``draw`` as light, with its solid handle."""
    q = type(p)(p.line, p.fine); draw(q); light = re.sub(r'fill="#[0-9a-fA-F]{6}"', f'fill="{C["b_lens"]}"', "".join(q.out))
    light = re.sub(r'stroke="#[0-9a-fA-F]{6}"', f'stroke="{C["b_lens_lt"]}"', light); p.out.append(f'<g opacity=".8">{light}</g>'); handle(p, *grip, **kw)


def wrench(p, tail):
    """A big adjustable wrench: a red grip, a steel handle and a jaw that opens to the front."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y)
    shank = [K(150, -15), X(200, -15), K(HEAD_AT, -21), K(HEAD_AT, 21), X(200, 15), K(150, 15)]
    p.shape(shank, 'b_steel', ([K(140, 4), K(HEAD_AT + 9, 5), K(HEAD_AT + 9, 40), K(140, 40)], 'b_steel_sh'))
    p.mark([X(178, -3), X(236, -4)], 'b_steel_sh', FINE)
    lower = [K(300, 14), K(364, 17), X(371, 27), X(362, 44), K(318, 52), X(292, 50), K(282, 40)]
    p.shape(lower, 'b_steel', ([K(280, 34), K(376, 30), K(376, 70), K(280, 70)], 'b_steel_sh'))
    upper = [K(HEAD_AT - 6, -20), X(272, -40), X(292, -56), K(326, -60), X(360, -47), X(371, -30), K(366, -17), K(312, -14), K(306, 15), K(296, 36), X(276, 38), K(HEAD_AT - 6, 20)]
    p.shape(upper, 'b_steel', ([K(HEAD_AT - 9, 9), X(290, 14), K(320, 14), K(320, 60), K(HEAD_AT - 9, 60)], 'b_steel_sh'), ([X(284, -44), X(302, -52), X(332, -50), X(302, -42)], 'b_steel_lt'))
    p.disc(286 - tail, 17, 11, 11, 'b_gold', FINE); p.mark([X(282, 11), X(282, 23)], width=FINE * .8); p.mark([X(290, 11), X(290, 23)], width=FINE * .8)
    handle(p, 6 - tail)


def shaft(p, tail, end, half=13):
    """The steel shaft of a long tool, from the handle to ``end``."""
    K = lambda x, y: c(x - tail, y); p.shape([K(140, -half), K(end, -half), K(end, half), K(140, half)], 'b_steel', ([K(130, 3), K(end + 9, 3), K(end + 9, 40), K(130, 40)], 'b_steel_sh'))


def hammer(p, tail):
    """A sledgehammer."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 312)
    p.shape(rounded([X(294, -84), X(372, -84), X(372, 84), X(294, 84)], 12), 'b_iron', ([K(280, 30), K(390, 24), K(390, 100), K(280, 100)], 'b_iron_sh'))
    for y in (-58, 58): p.shape([K(290, y - 9), K(376, y - 9), K(376, y + 9), K(290, y + 9)], 'b_vest')
    handle(p, 6 - tail)


def hook(p, tail):
    """The hook of a crane, on a block."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 240)
    p.shape([X(262, -14), X(300, -52), X(346, -46), X(372, -8), X(362, 38), X(326, 58), X(290, 46), K(280, 22), X(306, 28), X(332, 20), X(340, -6), X(326, -24), X(304, -20), X(286, 8), K(262, 14)], 'b_steel',
            ([K(250, 6), X(300, 30), K(390, 10), K(390, 80), K(250, 80)], 'b_steel_sh'))
    p.shape(rounded([X(216, -36), X(272, -36), X(272, 36), X(216, 36)], 9), 'b_vest', ([K(200, 12), K(290, 10), K(290, 60), K(200, 60)], 'b_vest_sh')); p.disc(244 - tail, 0, 12, 12, 'b_iron', FINE); handle(p, 6 - tail)


def pile_driver(p, tail):
    """A road breaker: a fat air cylinder with a chisel."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y)
    p.shape([K(262, -14), K(352, -14), K(374, 0), K(352, 14), K(262, 14)], 'b_steel', ([K(250, 3), K(380, 3), K(380, 30), K(250, 30)], 'b_steel_sh'))
    p.shape(rounded([X(146, -40), X(252, -40), X(274, -26), X(274, 26), X(252, 40), X(146, 40)], 12), 'b_vest', ([K(130, 13), K(290, 10), K(290, 60), K(130, 60)], 'b_vest_sh'))
    for x in (176, 212): p.shape([K(x, -42), K(x + 15, -42), K(x + 15, 42), K(x, 42)], 'b_iron')
    handle(p, 6 - tail)


def drill(p, tail, turn=0):
    """A drill with a cone. ``turn`` from 0 to 1 moves its thread."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); half = lambda x: 46 * (376 - x) / 146
    p.shape([K(230, -46), K(376, 0), K(230, 46)], 'b_steel', ([K(220, 10), K(376, 2), K(376, 60), K(220, 60)], 'b_steel_sh'))
    for k in range(4):
        x = 238 + 34 * (k + turn)
        if x < 346: p.mark([X(x, -half(x)), X(x + 9, 0), X(x + 22, half(x + 22))], width=p.line * .8)
    p.shape(rounded([X(146, -38), X(236, -50), X(236, 50), X(146, 38)], 9), 'b_vest', ([K(130, 14), K(250, 14), K(250, 60), K(130, 60)], 'b_vest_sh')); p.shape([K(204, -48), K(220, -50), K(220, 50), K(204, 48)], 'b_iron'); handle(p, 6 - tail)


def cog(p, tail):
    """A big loose gear."""
    X = lambda x, y: (x - tail, y); shaft(p, tail, 262); m = (302, 0); pts = []
    for k in range(9):
        for g, r in ((-13, 56), (-9, 74), (9, 74), (13, 56)): a = math.radians(40 * k + g); pts.append(c(*X(m[0] + r * math.cos(a), r * math.sin(a))))
    low = [c(*X(m[0] + 90, 18)), c(*X(m[0] + 90, 90)), c(*X(m[0] - 90, 90)), c(*X(m[0] - 90, 30))]
    p.shape(pts, 'b_gold', (low, 'b_vest_sh')); p.disc(m[0] - tail, 0, 26, 26, 'b_iron', p.line); p.disc(m[0] - tail, 0, 9, 9, 'b_steel', FINE); handle(p, 6 - tail)


def weight(p, tail):
    """A counterweight: a block of iron with a ring."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 262)
    p.shape(rounded([X(262, -46), X(372, -70), X(372, 70), X(262, 46)], 13), 'b_iron', ([K(250, 20), K(390, 24), K(390, 90), K(250, 90)], 'b_iron_sh'))
    p.shape([K(300, -58), K(316, -61), K(316, 61), K(300, 58)], 'b_vest'); p.shape(rounded([X(246, -26), X(268, -26), X(268, 26), X(246, 26)], 6), 'b_steel'); handle(p, 6 - tail)


def jack(p, tail):
    """A jack stand: a post with teeth and a cradle on the end."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 340, 17)
    for x in range(178, 330, 22): p.mark([X(x, -17), X(x + 9, -5)], width=FINE)
    p.shape([K(330, -66), K(374, -78), K(374, -50), K(354, -40), K(354, 40), K(374, 50), K(374, 78), K(330, 66)], 'b_grip', ([K(320, 24), K(390, 24), K(390, 90), K(320, 90)], 'b_grip_sh')); handle(p, 6 - tail)


def pry_bar(p, tail):
    """A flat bar with a split wedge: the shim."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 280, 15)
    p.shape([K(262, -22), X(300, -30), K(374, 8), K(374, 20), K(262, 24)], 'b_steel', ([K(250, 8), K(380, 14), K(380, 40), K(250, 40)], 'b_steel_sh')); p.mark([X(326, 14), X(372, 15)], width=FINE); handle(p, 6 - tail)


def valve(p, tail):
    """A pipe with a wheel valve and a nozzle: it lets the pressure out."""
    X = lambda x, y: (x - tail, y); K = lambda x, y: c(x - tail, y); shaft(p, tail, 320, 20)
    p.shape([K(312, -24), K(372, -40), K(372, 40), K(312, 24)], 'b_gold', ([K(300, 10), K(390, 12), K(390, 60), K(300, 60)], 'b_vest_sh')); p.shape([K(228, -56), K(242, -56), K(242, -18), K(228, -18)], 'b_iron')
    p.shape(rounded([X(196, -72), X(274, -72), X(274, -54), X(196, -54)], 8), 'b_grip'); handle(p, 6 - tail)


def antenna(p, tail):
    """The antenna: a mast with cross bars."""
    X = lambda x, y: (x - tail, y); shaft(p, tail, 366, 8)
    for x, h in ((214, 64), (262, 52), (308, 40), (350, 28)):
        p.mark([X(x, -h), X(x, h)], width=p.line * 2.3); p.mark([X(x, -h + 3), X(x, h - 3)], 'b_steel', p.line * .9)
    p.disc(368 - tail, 0, 11, 11, 'b_grip', p.line); handle(p, 6 - tail)


def spoon(p, tail):
    """A very small spoon."""
    X = lambda x, y: (x - tail, y); shaft(p, tail, 176, 5); p.shape([X(172, -7), X(190, -15), X(212, -10), X(219, 0), X(212, 10), X(190, 15), X(172, 7)], 'b_steel', ([c(*X(170, 4)), c(*X(222, 3)), c(*X(222, 20)), c(*X(170, 20))], 'b_steel_sh')); handle(p, 6 - tail)


def rivet_gun(p, kick=0):
    """A fat air gun. The barrel is over his fist, and ``kick`` pulls the ram back into it."""
    k = -kick; handle(p, -88, upright=True)
    p.shape([c(176 + k, -50), c(214 + k, -50), c(214 + k, -26), c(176 + k, -26)], 'b_steel', ([c(170, -36), c(230, -36), c(230, 0), c(170, 0)], 'b_steel_sh'))
    p.shape(rounded([(205 + k, -58), (225 + k, -58), (225 + k, -18), (205 + k, -18)], 5), 'b_steel')
    p.shape(rounded([(-44, -76), (150, -76), (180, -62), (180, -14), (150, 0), (-44, 0)], 16), 'b_vest', ([c(-60, -22), c(200, -26), c(200, 20), c(-60, 20)], 'b_vest_sh'))
    p.shape([c(96, -76), c(120, -76), c(120, 0), c(96, 0)], 'b_iron')
    p.disc(-6, -38, 20, 20, 'b_steel', FINE); p.mark([(-6, -38), (6, -48)], 'b_grip', FINE * 1.4)
    p.mark([(28, 2), (46, 6), (48, 26), (24, 34)], width=FINE * 1.5)


def bulkhead(p):
    """A hatch from a ship on the end of the handle: a thick round-cornered plate with a wheel."""
    handle(p, -66); p.out.append('<g transform="translate(76 0)">')
    p.shape(rounded([(-20, -118), (186, -118), (186, 118), (-20, 118)], 44), 'b_iron', ([c(-40, 80), c(220, 70), c(220, 140), c(-40, 140)], 'b_iron_sh'))
    p.shape(rounded([(6, -90), (160, -90), (160, 90), (6, 90)], 28), 'b_steel', ([c(-10, 52), c(180, 40), c(180, 120), c(-10, 120)], 'b_steel_sh'))
    p.disc(83, 0, 44, 44, 'none', p.line * 2.5)
    p.out.append(f'<circle cx="83" cy="0" r="44" fill="none" stroke="{C["b_grip"]}" stroke-width="{p.line * 1.2:.1f}"/>')
    for g in (30, 150, 270): p.mark([(83, 0), (83 + 40 * math.cos(math.radians(g)), 40 * math.sin(math.radians(g)))], 'b_grip', p.line * 1.1)
    p.disc(83, 0, 11, 11, 'b_gold', FINE)
    for x, y in ((8, -100), (158, -100), (8, 100), (158, 100)): p.disc(x, y, 5, 5, 'b_steel_lt', FINE)
    p.out.append('</g>')


def analyzer(p):
    """A box with a screen and an aerial on top of the handle."""
    p.shape(rounded([(-17, -30), (17, -30), (15, 62), (-15, 62)], 7), 'b_grip', ([c(4, -40), c(40, -40), c(40, 80), c(4, 80)], 'b_grip_sh')); p.out.append('<g transform="translate(0 -72)">')
    p.mark([(24, -44), (34, -88)], width=p.line * 1.1); p.disc(35, -90, 7, 7, 'b_grip', FINE)
    p.shape(rounded([(-36, -50), (40, -50), (40, 46), (-36, 46)], 12), 'b_iron', ([c(-50, 22), c(60, 16), c(60, 60), c(-50, 60)], 'b_iron_sh'))
    p.shape(rounded([(-24, -38), (28, -38), (28, 8), (-24, 8)], 8), 'b_screen', ([c(-40, -8), c(40, -12), c(40, 20), c(-40, 20)], 'b_screen_sh'))
    p.disc(-14, 26, 6, 6, 'b_gold', FINE); p.disc(14, 26, 6, 6, 'b_grip', FINE)
    p.out.append('</g>')


def packet(p):
    """A sealed letter from Alice."""
    p.shape(rounded([(-46, -30), (46, -30), (46, 32), (-46, 32)], 5), 'b_paper', ([c(-60, 14), c(60, 10), c(60, 50), c(-60, 50)], 'b_paper_sh'))
    p.mark([(-44, -28), (0, 8), (44, -28)], width=FINE); p.disc(0, 6, 11, 11, 'b_grip', FINE)


#: What an item covers from the fist, for the size of its picture: (x, y, width, height).
REACH = dict(long=(-170, -110, 640, 220), belt=(-30, -60, 230, 120), rivet_gun=(-70, -100, 330, 220), bulkhead=(-90, -150, 390, 300), analyzer=(-60, -190, 130, 270), packet=(-70, -50, 140, 100))
#: The outline that hits.
HULL = dict(long=((40, -20), (40, 20), (HEAD_AT, -56), (HEAD_AT, 50), (WRENCH, -44), (WRENCH, 44)), rivet_gun=((60, -70), (60, 0), (236, -62), (236, -12)),
            bulkhead=((56, -118), (262, -118), (262, 118), (56, 118)))
#: Where the solid handle of a forming tool is.
HANDLE = dict(rivet_gun=((-88,), dict(upright=True)), bulkhead=((-66,), {}))
#: The tools with a long handle: he holds them as the wrench, and the drawing knows how much is behind his fist.
LONG = dict(wrench=wrench, hammer=hammer, hook=hook, pile_driver=pile_driver, drill=drill, cog=cog, weight=weight, jack=jack, pry_bar=pry_bar, valve=valve, antenna=antenna, spoon=spoon)
DRAW = dict(rivet_gun=rivet_gun, bulkhead=bulkhead, analyzer=analyzer, packet=packet)
