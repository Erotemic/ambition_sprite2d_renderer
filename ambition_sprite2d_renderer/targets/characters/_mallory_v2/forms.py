"""Mallory's two powered looks, as outfits on the same body: ``chaos`` (crimson and black) and ``gold`` (Heart of Gold).

Units and views are those of ``drawing``. Each lock of her hair is a ribbon with its own root, so that it can stream on its own.
"""
import math

from .._alice_v3.face import stroke
from .._cast.drawing import INK, c, rounded
from .._cast.marks import Seat, outline
from .drawing import C, FINE, HEAD, SHADE, edge_bands, gold, limb, mirror

C.update(mf_red='#9c1730', mf_red_sh='#6d1026', mf_black='#33252d', mf_black_sh='#1f161c', mf_gold='#f5b526', mf_gold_sh='#c07f14', mf_gold_lt='#ffe98a', mf_hair='#dd2742', mf_hair_sh='#8e1430', mf_mass='#5a0c22', mf_skin='#fbcca4', mf_skin_sh='#e59a78', mf_glow='#fffbe8', mf_lens='#fffdf6', mf_rim='#c3142c', mf_warm='#7c4a1a', mf_lining='#a5152f')
SHADE.update({k: 1.0 for k in C if k.startswith('mf_')})
S = lambda *q: [c(*k[:2]) for k in q]                # a shape with a corner at every point
MIDDLE = 3                                           # the middle of the sheets, in the front view
flip = lambda pts: mirror(pts, MIDDLE)[::-1]
moved = lambda pts, dx: [(q[0] + dx,) + tuple(q[1:]) for q in pts]
SHIFT = dict(front=0, quarter=-12, side=-12, back=0)  # her head and chest are this much further back on her base body

# ---- hair -------------------------------------------------------------------------------------------------------------------------
#: The dark hair behind everything.
MASS = dict(front=[(-50, -122), (-80, -92), (-90, -50), (-100, 0), (-108, 44), (-92, 84), (-58, 104), (-24, 70), (0, 40), (28, 68), (62, 96), (84, 60), (92, 8), (80, -48), (62, -96), (20, -138)],
            quarter=[(-36, -132), (-86, -108), (-104, -60), (-112, 0), (-122, 50), (-98, 98), (-62, 106), (-36, 60), (4, 40), (26, 22), (26, -20), (18, -120)],
            side=[(-20, -132), (-86, -106), (-98, -50), (-122, 6), (-126, 70), (-104, 122), (-56, 130), (-34, 66), (-28, 0), (-30, -60)],
            back=[(-20, -148), (-56, -118), (-70, -70), (-84, -10), (-96, 40), (-80, 84), (-34, 104), (6, 126), (40, 104), (78, 84), (96, 40), (88, -10), (74, -70), (56, -118), (18, -148)])
#: The locks, from the back: (x, y, half width) from the root to the tip.
LOCKS = dict(
    front=[[(-34, -124, 5), (-62, -127, 9), (-86, -110, 8), (-88, -88, 8), (-66, -78, 2)], [(48, -112, 7), (62, -84, 10), (86, -66, 11), (90, -44, 9), (68, -34, 2)], [(56, -20, 7), (88, -12, 8), (110, -18, 6), (104, -32, 1)], [(-84, 40, 9), (-98, 88, 11), (-116, 112, 9), (-104, 134, 5), (-86, 130, 1)],
           [(64, 20, 10), (72, 68, 12), (88, 98, 9), (110, 92, 6), (108, 72, 1)], [(-62, -14, 9), (-98, 12, 14), (-110, 44, 12), (-98, 76, 13), (-114, 98, 10), (-140, 92, 7), (-138, 64, 1)], [(44, -46, 8), (62, -14, 13), (92, 4, 14), (114, 24, 11), (106, 50, 7), (84, 60, 1)],
           [(-50, -40, 9), (-96, -14, 14), (-136, 0, 13), (-152, 26, 10), (-138, 48, 6), (-114, 52, 1)], [(-26, -84, 8), (-76, -69, 13), (-114, -56, 12), (-126, -34, 8), (-104, -22, 1)]],
    quarter=[[(-38, -126, 5), (-74, -129, 9), (-104, -114, 8), (-112, -92, 8), (-94, -80, 2)], [(30, -112, 6), (43, -94, 7), (40, -76, 3)], [(22, -18, 5), (40, 0, 9), (38, 22, 8), (20, 34, 1)], [(-92, 50, 10), (-108, 98, 12), (-130, 126, 9), (-150, 114, 2)],
             [(-72, -10, 10), (-114, 20, 14), (-134, 50, 12), (-120, 82, 13), (-138, 104, 10), (-164, 96, 7), (-172, 74, 1)], [(-62, -38, 9), (-108, -13, 14), (-150, 2, 13), (-174, 26, 10), (-160, 48, 6), (-138, 54, 1)], [(-30, -84, 8), (-82, -69, 13), (-128, -58, 12), (-152, -36, 8), (-134, -22, 1)]],
    side=[[(-52, -128, 5), (-88, -130, 9), (-116, -112, 8), (-124, -90, 7), (-104, -78, 2)], [(-66, 34, 9), (-98, 66, 13), (-100, 100, 12), (-78, 128, 9), (-94, 148, 2)], [(-62, 4, 10), (-102, 24, 14), (-134, 52, 13), (-132, 84, 12), (-152, 104, 9), (-170, 88, 1)],
          [(-52, -38, 9), (-102, -14, 14), (-150, 4, 13), (-178, 30, 10), (-168, 60, 6), (-146, 68, 1)], [(-36, -82, 8), (-94, -71, 13), (-138, -60, 12), (-155, -38, 8), (-138, -24, 1)]],
    back=[[(28, -110, 8), (62, -124, 10), (80, -104, 8), (66, -84, 2)], [(-46, -112, 9), (-68, -98, 9), (-60, -78, 3)], [(-48, -72, 9), (-82, -58, 12), (-96, -34, 8), (-74, -22, 1)], [(52, -80, 10), (88, -68, 12), (114, -48, 9), (100, -28, 1)], [(-56, -14, 9), (-100, 2, 11), (-126, 0, 8), (-124, -20, 1)],
          [(80, -14, 9), (122, 4, 11), (136, 34, 8), (108, 52, 1)], [(-60, 62, 10), (-76, 94, 10), (-100, 98, 7), (-100, 80, 1)], [(54, 66, 11), (82, 102, 10), (110, 102, 7), (116, 80, 1)], [(-20, -132, 13), (-46, -88, 15), (-34, -40, 14), (-60, 2, 15), (-88, 42, 13), (-112, 72, 6), (-120, 58, 1)],
          [(44, -40, 11), (72, 0, 14), (76, 42, 12), (52, 62, 7), (42, 46, 1)], [(4, -132, 14), (34, -76, 16), (36, -18, 16), (4, 34, 17), (-22, 70, 14), (6, 108, 11), (20, 136, 1)]])
#: The locks that rise from her parting and fly out over the rest. They are in front of her head.
CROWN = dict(front=[[(34, -138, 7), (60, -112, 9), (68, -78, 8), (72, -38, 10), (94, -10, 11), (116, 12, 8), (112, 38, 1)],
                    [(-4, -146, 5), (-40, -128, 9), (-66, -100, 10), (-96, -82, 9), (-122, -86, 5), (-126, -102, 1)], [(28, -144, 5), (8, -128, 9), (-22, -109, 11), (-52, -88, 11), (-76, -58, 10), (-100, -34, 9), (-124, -36, 6), (-128, -52, 1)]],
             quarter=[[(-10, -146, 5), (-50, -128, 9), (-80, -102, 10), (-114, -88, 9), (-142, -92, 5), (-146, -108, 1)], [(24, -142, 5), (8, -122, 10), (-22, -102, 12), (-52, -76, 11), (-74, -44, 10), (-106, -28, 9), (-136, -32, 6), (-144, -48, 1)]],
             side=[[(-22, -146, 5), (-62, -128, 9), (-92, -102, 10), (-126, -88, 9), (-152, -92, 5), (-156, -108, 1)], [(14, -142, 5), (-4, -122, 10), (-36, -102, 12), (-68, -76, 11), (-88, -42, 10), (-118, -24, 9), (-148, -28, 6), (-156, -44, 1)]], back=[])
#: Heart of Gold: these locks have a stream of gold in them.
STREAKS = dict(front=(5, 6, 8), quarter=(4, 5, 6), side=(1, 3, 4), back=(3, 8, 10))


def ribbon(spine, k=1.0):
    pts = [q[:2] for q in spine]; return stroke(pts, [q[2] * k for q in spine])


def draw_mass(p, v): p.shape(moved(MASS[v.name], SHIFT[v.name]), 'mf_mass')


def draw_lock(p, v, j, streak, locks=LOCKS):
    wide = 1.5 if v.name == 'back' else 1.12; q = [(x, y, w * wide) for x, y, w in moved(locks[v.name][j], SHIFT[v.name])]; d = 'M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in ribbon(q)) + ' Z'; p.out.append(f'<path d="{d}" fill="{C["mf_hair"]}" stroke="{INK}" stroke-width="{HEAD * 2}" paint-order="stroke"/>')
    low = [(x + w * .32, y + w * .42, w * .5) for x, y, w in q]; draw = lambda s, k: p.out.append('<path d="M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in ribbon(s)) + f' Z" fill="{C[k]}"/>')
    draw(low, 'mf_hair_sh')
    if streak: draw([(x - w * .12, y - w * .16, w * .52) for x, y, w in q], 'mf_gold'); draw([(x - w * .2, y - w * .3, w * .2) for x, y, w in q[:-1]], 'mf_gold_lt')

# ---- top --------------------------------------------------------------------------------------------------------------------------

_half = [(-26, 14), (-62, 32), (-72, 46), (-70, 70), (-56, 92), (-44, 126), (-37, 150), (-43, 172), c(-62, 213), c(-25, 236)]
TOP = dict(front=_half + [c(MIDDLE, 202)] + flip(_half),
           quarter=[(-42, 10), (-74, 30), (-84, 52), (-74, 74), (-54, 92), (-41, 122), (-31, 150), (-36, 172), c(-60, 212), c(-44, 201), c(0, 236), c(24, 203), c(44, 232), c(50, 208), (45, 172), (45, 134), (54, 102), (56, 84), (48, 60), (42, 44), (26, 32), (4, 14)],
           side=[(-34, 8), (-46, 46), (-46, 92), (-36, 130), (-36, 160), c(-44, 206), c(-6, 199), c(42, 234), (43, 200), (42, 150), (47, 120), (58, 92), (56, 74), (36, 52), (14, 36), (8, 12)],
           back=[(-28, 12), (-66, 34), (-75, 52), (-70, 74), (-54, 100), (-38, 150), (-43, 172), c(-64, 210), c(-30, 235), c(0, 207), c(30, 235), c(64, 210), (43, 172), (38, 150), (54, 100), (70, 74), (75, 52), (66, 34), (28, 12)])
_line = [(-13, 47), c(-50, 62), (-18, 86), (-9, 106), (-14, 122), (-12, 160), c(-34, 226)]
LINES = dict(front=(_line, flip(_line)[::-1]), quarter=([(6, 49), c(-28, 61), (-4, 77), (15, 92), (23, 108), (21, 125), (13, 160), c(-9, 224)], [(30, 49), c(52, 74), (49, 94), (45, 112), (42, 130), (37, 160), c(44, 224)]), side=([(10, 48), (44, 76), (49, 96), (39, 120), (37, 160), c(39, 228)],),
             back=([(-14, 146), (-12, 164), c(-29, 226)], [(14, 146), (12, 164), c(29, 226)]))
#: From the side, the gold of the dark top goes round the heart.
GOLD_SIDE = [(30, 47), (14, 51), c(7, 63), (24, 74), (42, 88), (47, 102), (40, 122), (37, 160)]
#: The dark sides of the crimson top.
PANEL = dict(front=[c(-90, 40), c(-58, 62), (-50, 66), (-18, 86), (-9, 106), (-14, 122), (-12, 160), c(-34, 226), c(-90, 240)], quarter=[c(-90, 70), (-40, 80), (-4, 96), (-6, 120), c(-8, 166), c(-90, 166)], side=[c(-60, 80), (6, 84), (24, 98), c(20, 166), c(-60, 166)], back=[c(-90, 60), (-40, 70), (-20, 110), (-12, 164), c(-29, 226), c(-90, 240)])
#: The part of the dark top that the gold form has no peplum under: it ends at her waist.
WAIST = 176


def draw_top(p, v, form):
    n, dx = v.name, SHIFT[v.name]; q = moved(TOP[n], dx); red = form == 'chaos'; shades = []
    if red: shades = [(moved(PANEL[n], dx), 'mf_black')] + ([(moved(flip(PANEL[n]) if n == 'front' else mirror(PANEL[n])[::-1], dx), 'mf_black')] if n in ('front', 'back') else [])
    shades.append((moved([c(-90, 88), (-30, 104), (30, 104), c(90, 88), c(90, 100), (30, 118), (-30, 118), c(-90, 100)], dx), 'mf_red_sh' if red else 'mf_black_sh'))
    if red: hem = [k for k in q if k[1] > 198]; shades += [(s, 'mf_gold') for s in edge_bands(hem[::-1], 7)]
    if not red and n in CHEST: shades += heart(n)
    p.shape(q, 'mf_red' if red else 'mf_black', *shades)
    for line in (GOLD_SIDE,) if n == 'side' and not red else LINES[n]:
        line = moved(line if red else [k for k in line if k[1] < WAIST], dx)
        if len(line) > 1: p.mark(line, 'mf_gold', 6.4)
    if n == 'front': p.shape(S((-6, 48), (MIDDLE, 78), (12, 48)), 'mf_skin' if red else 'mf_black', line=False)
    if n == 'quarter' and red: p.shape(moved(S((13, 47), (36, 77), (27, 49)), dx), 'mf_skin', line=False)


COLLAR = dict(front=([c(-24, 8), c(-9, 14), c(-1, 42), (-14, 40), c(-27, 32)],), quarter=([c(-44, 2), (-26, 6), c(-13, 14), c(0, 44), (-24, 38), c(-46, 30)], [c(2, 14), c(6, 20), c(8, 42), c(1, 36)]), side=([c(-37, 3), (-10, 6), c(4, 14), c(9, 36), (-10, 36), c(-40, 32)],), back=([c(-27, 6), (0, 10), c(27, 6), c(30, 32), (0, 36), c(-30, 32)],))


def draw_collar(p, v, form):
    dx = SHIFT[v.name]; tone = 'mf_red' if form == 'chaos' else 'mf_black'
    for q in COLLAR[v.name] + ((flip(COLLAR['front'][0]),) if v.name == 'front' else ()):
        p.shape(moved(q, dx), tone); e = q[:3] if v.name != 'back' else q[:3]
        if v.name == 'front' and q[0][0] > 0: e = [q[-1], q[-2], q[-3]]
        p.mark(moved(e, dx), 'mf_gold', 5)


def draw_shoulder(p, v, i, form):
    """A short gold line on each shoulder."""
    L = dict(front=([(-72, 36), (-62, 37), (-42, 35)], [(78, 36), (68, 37), (48, 35)]), quarter=([(-88, 36), (-74, 30), (-54, 40), (-46, 54)], [(34, 38), (45, 42), (50, 51)]), side=([(-42, 44), (-30, 30), (-8, 32), (4, 50)], None), back=([(72, 36), (60, 35), (42, 32)], [(-72, 36), (-60, 35), (-42, 32)]))[v.name][i]
    k = 1.0 if form == 'chaos' else 1.6                  # an epaulette for Heart of Gold
    if L: p.mark(moved(L, SHIFT[v.name]), INK, 11 * k); p.mark(moved(L, SHIFT[v.name]), 'mf_gold', 5.6 * k + (k - 1) * 3)


def diamond(p, seat, w, h):
    """A cut stone in gold. The half that is turned from the light is darker."""
    kite = lambda k: [(0, -h * k), (w * k, 0), (0, h * k), (-w * k, 0)]; at = lambda q, wall=0.0: S(*seat.put(q, w, wall))
    for wall in (1, 0): outline(p, at(kite(1), wall), 7)
    if any(seat.edge): p.shape(at(kite(1), 1), 'mf_gold_sh', line=False)
    p.shape(at(kite(1)), 'mf_gold', (at([(0, -h), (w * 1.5, 0), (0, h)]), 'mf_gold_sh'), line=False); p.shape(at(kite(.46)), 'mf_gold_lt', line=False)


#: A heart that is 2 wide, from its middle: the notch, the right side, the tip, the left side.
HEART = [c(0, -.42), (.30, -.76), (.74, -.80), (1.0, -.28), (.62, .42), c(0, 1.12), (-.62, .42), (-1.0, -.28), (-.74, -.80), (-.30, -.76)]
#: How each jewel lies on her chest.
THROAT = dict(front=Seat(MIDDLE, 44, edge=(0, 2)), quarter=Seat(3, 41, across=(.95, -.30), down=(.44, .90), edge=(-2, 1.6)), side=Seat(9, 39, across=(.55, -.62), down=(.72, .58)))
CHEST = dict(front=Seat(MIDDLE, 72), quarter=Seat(14, 73, across=(.86, .07), down=(.26, .96), wrap=.20), side=Seat(33, 64, across=(.62, -.04), down=(.34, .94), wrap=.30))


def draw_clasp(p, v, form):
    if form == 'chaos' and v.name in THROAT: diamond(p, THROAT[v.name], 9, 15)


def heart(view):
    """The heart of light, as shades of her top: it is in the cloth and ends where her chest turns away. Its light falls on the cloth round it."""
    seat = CHEST[view]; at = lambda r: seat.put([(x * r, y * r, *k) for x, y, *k in HEART], r); return [(at(27), 'mf_warm'), (at(22.5), 'mf_gold'), (at(18), 'mf_glow')]

# ---- arms and legs ----------------------------------------------------------------------------------------------------------------


def draw_elbow_cuff(p, s, form):
    """The turned sleeve at her elbow. Frame: the elbow is (0, 0) and +y goes to the wrist."""
    w = 21.5; p.shape(S((-w, -10), (w, -10), (w * .96, 27), (-w * .96, 27)), 'mf_black', (S((-40, -10), (40, -10), (40, -1.5), (-40, -1.5)), 'mf_gold'), *([(S((-40, -10), (-w + 9, -10), (-w + 9, 40), (-40, 40)), 'mf_gold')] if form == 'gold' else []))


def draw_bracelet(p, s, n): w = s.cuff * .78; p.shape(rounded([(-w, n - 13), (w, n - 13), (w, n + 1), (-w, n + 1)], 4), 'mf_gold', (S((-40, n - 5), (40, n - 5), (40, n + 5), (-40, n + 5)), 'mf_gold_sh'))


def bare_arm(s, n): return limb(n, ((0, s.sleeve * .86), (.35, s.sleeve * .84), (1, s.sleeve * .66)), 14)


def draw_boot_gold(p, s, n, turned):
    """The gold on the boot: its top edge, the line down its front and the strap at the ankle."""
    x = 5 if turned else 0; k = s.boot; p.mark([(-k * 1.05, 40), (-k * .4 + x * .5, 50), c(x, 68), (k * .5 + x * .5, 50), (k * 1.05, 40)], 'mf_gold', 5.4); p.mark([(x, 68), (x, n - 14)], 'mf_gold', 5)
    p.mark([(-s.ankle, n - 9), (0, n - 6), (s.ankle, n - 9)], 'mf_gold', 7); p.disc(x, n - 7, 7, 7, 'mf_gold', FINE)

# ---- the skirt of Heart of Gold ---------------------------------------------------------------------------------------------------
# Each panel: its outline from the inner edge at the belt, down to its tip and up the outer side. ``n`` points are the gold inner edge.

_p = [c(-8, 178), (-22, 240), (-46, 330), (-78, 430), (-100, 520), c(-114, 588), (-152, 556), c(-176, 494), (-156, 410), (-118, 330), (-72, 260), (-46, 206), c(-34, 178)]
PANELS = dict(front=(_p, mirror(_p, MIDDLE)),
              quarter=([c(20, 178), (4, 240), (-24, 330), (-66, 430), (-98, 520), c(-118, 594), (-156, 556), c(-178, 492), (-156, 400), (-112, 318), (-62, 240), (-38, 200), c(-32, 178)], [c(36, 178), (44, 240), (52, 330), (68, 430), (84, 520), c(96, 592), (110, 550), c(120, 498), (104, 410), (76, 320), (56, 230), c(46, 178)]),
              side=([c(36, 178), (26, 240), (2, 330), (-44, 430), (-92, 526), c(-126, 596), (-160, 556), c(-172, 500), (-146, 410), (-104, 326), (-70, 250), (-44, 204), c(-36, 178)], [c(20, 178), (20, 240), (16, 330), (14, 430), (20, 520), c(30, 596), (46, 550), c(55, 500), (51, 410), (47, 330), (44, 260), (42, 206), c(40, 178)]),
              back=(mirror(_p)[::1], _p))
BACK_PANEL = [c(-3, 184), (-10, 300), (-18, 420), c(-26, 544), (-62, 512), c(-106, 486), (-84, 380), (-54, 270), c(-20, 184)]
GOLD_LINING = dict(front=[c(-34, 178), c(40, 178), (70, 300), (100, 430), c(96, 516), c(62, 540), c(40, 510), c(4, 520), c(-34, 510), c(-56, 540), c(-92, 516), (-96, 430), (-64, 300)], quarter=[c(-30, 178), c(44, 178), (60, 300), (84, 430), c(80, 516), c(44, 540), c(12, 512), c(-34, 524), c(-70, 540), c(-110, 520), (-92, 400), (-56, 280)],
                   side=[c(-34, 178), c(40, 178), (46, 320), (50, 440), c(52, 556), c(20, 520), c(-20, 500), c(-60, 524), c(-96, 500), (-90, 400), (-58, 280)], back=[c(-34, 178), c(34, 178), (70, 300), c(90, 500), c(0, 520), c(-90, 500), (-70, 300)])


def _dense(pts):
    from .drawing import dense
    return dense(pts, 60)


def draw_gold_lining(p, v): q = moved(GOLD_LINING[v.name], SHIFT[v.name] * .8); x = [k[0] for k in q]; m = (min(x) + max(x)) / 2; p.shape(_dense(q), 'mf_lining', ([c(m - 26, 170), (m - 44, 380), c(m - 60, 560), c(m + 10, 560), (m + 6, 380), c(m + 4, 170)], 'mf_red_sh'))


def draw_panel(p, v, i):
    q = PANELS[v.name][i]
    if not q: return
    q = moved(q, SHIFT[v.name] * .8); edge, outer = q[:6], q[5:]; mid = (sum(k[0] for k in q) / len(q), 380); narrow = i and v.name == 'quarter'
    red = [((a[0] * .46 + b[0] * .54), a[1] * .46 + b[1] * .54) for a, b in zip(edge[1:], [q[-3], q[-4], q[-5], q[-6], q[-7]])]
    p.shape(_dense(q), 'mf_black', ([*red, c(outer[1][0], 640), c(mid[0] + (-160 if outer[2][0] < edge[4][0] else 160), 600), c(mid[0] + (-160 if outer[2][0] < edge[4][0] else 160), 250)], 'mf_lining'), *gold(outer[:3], mid, 9, 'mf_gold'), *gold(edge, mid, 10 if narrow else 17, 'mf_gold'))


def draw_back_panels(p, v):
    for q in (BACK_PANEL, mirror(BACK_PANEL)): mid = (sum(k[0] for k in q) / len(q), 380); p.shape(_dense(q), 'mf_black', *gold(q[3:6], mid, 13, 'mf_gold'), *gold(q[:4], mid, 9, 'mf_gold'), *gold(q[5:], mid, 7, 'mf_gold'))


def draw_sash(p, v):
    """The crossed belt with its points and its stone."""
    dx = SHIFT[v.name] * .8; m = dict(front=MIDDLE, quarter=22, side=36, back=0)[v.name] + dx
    left, right = dict(front=(-44, 50), quarter=(-40, 50), side=(-42, 44), back=(-46, 46))[v.name]; left += dx; right += dx; P = lambda *q: S(*q); mid = lambda q: (sum(k[0] for k in q) / len(q), sum(k[1] for k in q) / len(q))
    fall = lambda s, e: P((m, 170), (e, 158), (e + s * 12, 196), (e + s * 3 + (m - e) * .12, 219), (m + s * 16, 184))
    parts = [P((m - 20, 192), (m, 182), (m + 18, 192), (m, 236))] if v.name != 'back' else []
    if right - m > 14: parts.append(fall(1, right))
    if m - left > 14: parts.append(fall(-1, left))
    for q in parts: p.shape(q, 'mf_black', *gold(q[2:] if len(q) == 4 else q[2:5], mid(q), 7, 'mf_gold'), *gold(q[1:3] + [q[3]] if len(q) == 4 else q[:2], mid(q), 7, 'mf_gold'))
    diamond(p, Seat(m, 175, across=dict(quarter=(.85, 0), side=(.6, 0)).get(v.name, (1, 0))), 11, 18)

# ---- glasses ----------------------------------------------------------------------------------------------------------------------


def draw_glasses(p, v, form, frames, arms):
    """White light behind the lenses: her eyes cannot be seen."""
    rim = 'mf_rim' if form == 'chaos' else 'mf_gold_sh'
    for q in arms: p.mark(q, INK, 9); p.mark(q, rim, 4.6)
    grow = lambda q: [(mx + (x[0] - mx) * 1.12, my + (x[1] - my) * 1.3) for mx, my in [(sum(k[0] for k in q) / len(q), sum(k[1] for k in q) / len(q))] for x in q]
    for q in map(grow, frames): p.shape(S(*q), 'mf_lens', line=False); p.mark([*S(*q), c(*q[0][:2])], INK, 7.5); p.mark([*S(*q), c(*q[0][:2])], rim, 4.2)
