"""Bob's multi-tool, and what else he carries. Each item is one layer over the base drawing, in his units.

The multi-tool is a red handle that he wears on his belt. When he takes it, a tool forms on it out of light: the wrench, the
rivet gun, the bulkhead or the analyzer. Each tool has the same handle, and ``forming`` draws it as light round a solid handle.

An item that he holds is drawn along +x with the middle of his near fist at (0, 0), so a pose gives only an angle and how
far up the handle he holds it. ``HULL`` is the part of an item that hits.
"""
import math
import re

from .drawing import C, FINE, INK, SHADE, c, rounded

C.update(b_steel='#c9d2de', b_steel_sh='#93a0b2', b_steel_lt='#eef3f8', b_grip='#c8452f', b_grip_sh='#97301f', b_iron='#59657a', b_iron_sh='#414b5e', b_screen='#5fe0c8',
         b_screen_sh='#2fa893', b_paper='#f7ecd2', b_paper_sh='#dcc99e')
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
REACH = dict(wrench=(-170, -90, 640, 180), belt=(-30, -60, 230, 120), rivet_gun=(-70, -100, 330, 220), bulkhead=(-90, -150, 390, 300), analyzer=(-60, -190, 130, 270), packet=(-70, -50, 140, 100))
#: The outline that hits.
HULL = dict(wrench=((40, -20), (40, 20), (HEAD_AT, -56), (HEAD_AT, 50), (WRENCH, -44), (WRENCH, 44)), rivet_gun=((60, -70), (60, 0), (236, -62), (236, -12)),
            bulkhead=((56, -118), (262, -118), (262, 118), (56, 118)))
#: Where the solid handle of a forming tool is.
HANDLE = dict(rivet_gun=((-88,), dict(upright=True)), bulkhead=((-66,), {}))
DRAW = dict(rivet_gun=rivet_gun, bulkhead=bulkhead, analyzer=analyzer, packet=packet)
