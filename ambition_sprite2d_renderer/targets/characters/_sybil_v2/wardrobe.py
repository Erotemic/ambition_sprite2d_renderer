"""The clothes of Sybil's disguises: cuts of a top, and what she has on her head.

An ``Outfit`` changes the drawing of ``drawing.py``. Its colours are a palette (``_cast/palette.py``), as for a look that is only other
colours. Units and views are those of ``drawing.py``.
"""
from __future__ import annotations

from .._alice_v3.head import C, INK, c
from . import drawing as M
from .drawing import BEHIND, FINE, S, both, mirror

#: How far down the skirt of a coat goes.
LONG = dict(frock=392, long=488)
#: The middle of a hat.
HAT_AT = dict(front=0, quarter=-16, side=-16, back=0, rear=-9)
#: Under a hat there are only the curls below this height.
BRIM = -98


def open_front(a): return a.outfit.cut in ("jacket", "frock", "long")

# ---- an open jacket or coat ------------------------------------------------------------------------------------------------------


INSIDE = dict(front=both([c(-17, 27), (-22, 60), (-18, 110), c(-15, 153)]), quarter=[c(-15, 27), (-3, 50), (4, 70), (4, 90), (3, 120), c(4, 153), c(33, 153), (33, 130), (36, 113), (41, 96), (45, 79), (40, 62), (27, 45), c(10, 28)],
              side=[c(-16, 31), (0, 53), (11, 70), (13, 85), (7, 106), (4, 128), c(4, 156), c(30, 156), c(40, 80), c(5, 32)])
#: The shirt in the V of the vest.
SHIRT_V = dict(front=[c(-24, 24), c(24, 24), c(1, 92)], quarter=[c(-20, 24), c(16, 24), c(40, 60), c(24, 96), c(6, 70)], side=[c(-20, 28), c(8, 30), c(36, 74), c(20, 92)])
LAPELS = dict(front=[[c(-19, 26), c(-41, 42), c(-33, 54), c(-41, 60), c(-14, 128), c(-21, 82)]], quarter=[[c(-17, 26), c(-41, 42), c(-31, 54), c(-38, 61), c(5, 130), c(4, 84), (-1, 54)], [c(11, 27), c(26, 40), c(32, 53), c(44, 60), c(35, 126), c(43, 82), (31, 48)]],
              side=[[c(-17, 31), c(-36, 46), c(-25, 57), c(-30, 65), c(4, 130), c(12, 86), (2, 54)]])
LAPELS["front"].append(mirror(LAPELS["front"][0]))
BUTTONS = dict(front=[(0, 118), (0, 140)], quarter=[(19, 118), (18, 140)], side=[(22, 118), (19, 140)])
TIE = dict(front=(0, 37), quarter=(0, 37), side=(0, 42))


def draw_chest(p, v):
    n, a = v.name, v.a
    if a.outfit.cut == "suit": draw_suit(p, v); return
    if n in BEHIND: p.shape(M.CHEST[n], 'sy_tunic'); p.mark(M.SPINE[n], 'sy_tunic_sh', FINE); return
    p.shape(M.CHEST[n], 'sy_tunic', (M.UNDER[n], 'sy_tunic_sh'), (INSIDE[n], 'sy_vest'), (SHIRT_V[n], 'sy_shirt'))
    for x, y in BUTTONS[n]: p.disc(x, y, 2.6, 2.6, 'sy_button')
    for q in LAPELS[n]: p.shape(q, 'sy_lapel')
    for x, y in {"frock": {"front": [(-34, 108), (34, 108), (-31, 130), (31, 130)], "quarter": [(-15, 108), (-13, 130)], "side": [(-12, 110), (-10, 132)]}}.get(a.outfit.cut, {}).get(n, ()): p.disc(x, y, 4, 4, 'sy_button', FINE)


def draw_waist(p, v):
    """The cloth goes on over the waist, without a belt."""
    n = v.name; x0, x1, y = dict(front=(-36, 36, 0), quarter=(-37, 38, 0), side=(-58, 15, 4), back=(-35, 35, 0), rear=(-32, 27, 0))[n]
    p.shape(S((x0, 146 + y), (x1, 146 + y), (x1, 166 + y), (x0, 166 + y)), 'sy_tunic', *([(S(*((x, yy + y) for x, yy in dict(front=((-15, 140), (15, 140), (9, 170), (-9, 170)), quarter=((4, 140), (33, 140), (29, 170), (9, 170)), side=((4, 140), (32, 140), (32, 170), (6, 170)))[n])), 'sy_vest')] if n not in BEHIND else []), line=False)
    for x in (x0, x1): p.mark([(x, 145 + y), (x, 167 + y)], INK, p.line)


def draw_collar(p, v):
    """The collar of a shirt, and what is round it."""
    n, o = v.name, v.a.outfit
    if o.cut == "suit": p.shape(M.COLLAR[n], 'sy_tunic', (M.BAND[n], 'sy_gold')); return
    if o.scarf: draw_scarf(p, v); return
    p.shape(M.COLLAR[n], 'sy_shirt' if n not in BEHIND else 'sy_lapel')
    if n in BEHIND: return
    x, y = TIE[n]
    if o.tie == "bow":
        k = .8 if n == "quarter" else .55 if n == "side" else 1
        for s in (-1, 1): p.shape([c(x, y - 2), (x + s * 12 * k, y - 9), (x + s * 17 * k, y - 6), (x + s * 17 * k, y + 6), (x + s * 12 * k, y + 9), c(x, y + 2)], 'sy_tie')
        p.disc(x, y, 4 * k + .5, 5, 'sy_tie', FINE)
    elif o.tie == "cravat":
        p.shape([c(x - 13, y - 8), (x, y - 11), c(x + 13, y - 8), (x + 15, y + 12), c(x + 9, y + 36), (x, y + 30), c(x - 9, y + 38), (x - 15, y + 12)], 'sy_shirt'); p.mark([(x - 5, y), (x - 4, y + 24)], 'sy_shirt_sh', FINE); p.mark([(x + 6, y), (x + 4, y + 20)], 'sy_shirt_sh', FINE)
    elif n != "side":
        for s in (-1, 1): p.shape([c(x, y - 9), c(x + s * 20, y - 15), c(x + s * 21, y + 4), c(x + s * 7, y + 9)], 'sy_shirt')
    else: p.shape([c(x + 2, y - 10), c(x - 24, y - 16), c(x - 22, y + 2), c(x - 3, y + 8)], 'sy_shirt')


SCARF = dict(front=both([c(0, 4), (-26, 1), (-37, 14), (-37, 30), (-20, 43), c(0, 45)]), quarter=[(-50, 0), (-20, 5), (8, 4), (17, 17), (17, 34), (-2, 45), (-30, 43), (-54, 30), (-58, 14)], side=[(-60, 4), (-34, 7), (-10, 12), (0, 26), (-3, 42), (-30, 46), (-60, 38), (-68, 20)],
             back=both([c(0, 2), (-26, 0), (-36, 13), (-35, 30), (-18, 41), c(0, 42)]), rear=[(-28, 1), (0, 4), (25, 6), (34, 18), (33, 32), (0, 42), (-30, 38), (-38, 18)])
TAILS = dict(front=[c(6, 38), c(30, 36), (33, 80), c(31, 128), c(9, 130), (8, 84)], quarter=[c(-2, 40), c(18, 38), (29, 78), c(25, 128), c(4, 130), (6, 84)], side=[c(-16, 42), c(0, 38), (17, 80), c(14, 130), c(-5, 130), (-2, 86)])


def draw_scarf(p, v):
    n = v.name
    if n in TAILS:
        q = TAILS[n]; p.shape(q, 'sy_scarf', (S((-60, 118), (60, 118), (60, 123), (-60, 123)), 'sy_scarf_sh'))
    x0, x1 = min(q[0] for q in SCARF[n]), max(q[0] for q in SCARF[n])
    p.shape(SCARF[n], 'sy_scarf', (S((x0, 31), (x1, 34), (x1, 50), (x0, 50)), 'sy_scarf_sh')); p.mark([(x0 + 14, 15), ((x0 + x1) / 2, 23), (x1 - 12, 16)], 'sy_scarf_sh', FINE)


def draw_cuff(p, v, n):
    """Shirt at the end of a jacket's sleeve, or the gold band of the suit."""
    w = v.s.cuff * (.4 + .6 * v.wide[0]) * .92; suit = v.a.outfit.cut == "suit"
    p.shape(S((-w, n - 11), (w, n - 11), (w * .96, n + 2), (-w * .96, n + 2)), 'sy_gold' if suit else 'sy_shirt')
    if not suit: p.disc(w * .5, n - 20, 2.4, 2.4, 'sy_button')


#: The short skirt of a jacket, open in front over the trousers.
SKIRT_GAP = dict(front=[c(-9, 150), c(9, 150), c(21, 250), c(-21, 250)], quarter=[c(9, 150), c(29, 150), c(38, 250), c(2, 250)], side=[c(6, 150), c(40, 150), c(40, 260), c(8, 260)])


def draw_short_skirt(p, v):
    n = v.name; p.shape(M.PEPLUM[n], 'sy_tunic', *([(SKIRT_GAP[n], 'sy_cloth')] if n in SKIRT_GAP else []))
    if n in BEHIND: p.mark(M.SEAM[n], 'sy_tunic_sh', FINE); return
    a, b, d, e = SKIRT_GAP[n]; p.mark([a[:2], e[:2]], INK, FINE * 1.3)
    if n != "side": p.mark([b[:2], d[:2]], INK, FINE * 1.3)


def coat_back(n, low):
    """The whole skirt of a coat: its inside from the front, its outside from behind."""
    return dict(front=both([c(-35, 156), (-60, 206), (-73, 300), c(-82, low), (-40, low + 5), (0, low + 6)]), quarter=[c(-37, 156), (-65, 206), (-83, 300), c(-94, low), (-16, low + 8), c(64, low - 4), (58, 290), (52, 206), c(37, 156)],
                side=[c(-57, 158), (-74, 206), (-89, 300), c(-99, low), (-40, low + 8), c(24, low), (24, 290), (20, 206), c(14, 160)], back=both([c(-34, 156), (-58, 206), (-73, 300), c(-83, low), (-40, low + 7), (0, low + 8)]),
                rear=[c(-31, 156), (-54, 206), (-70, 300), c(-80, low), (-8, low + 8), c(66, low - 2), (57, 300), (45, 206), c(26, 157)])[n]


def coat_panel(n, i, low):
    """One front of the coat: ``i`` 0 is the near one."""
    if n == "front": q = [c(-35, 156), (-61, 206), (-75, 300), c(-85, low), (-54, low + 6), c(-25, low + 4), (-18, 300), (-10, 220), c(-5, 156)]; return q if i == 0 else mirror(q)
    if i == 1: return None
    return dict(quarter=[c(-37, 156), (-67, 206), (-85, 300), c(-97, low), (-58, low + 8), c(-16, low + 5), (-7, 300), (4, 220), c(12, 156)], side=[c(-57, 158), (-76, 206), (-91, 300), c(-101, low), (-56, low + 8), c(-4, low + 4), (0, 300), (4, 220), c(10, 160)]).get(n)


def draw_coat_back(p, v):
    n = v.name; low = LONG[v.a.outfit.cut]; p.shape(coat_back(n, low), 'sy_tunic' if n in BEHIND else 'sy_lining')
    if n in BEHIND: x = 0 if n == "back" else -14; p.mark([(x, 190), (x - 1, 300), (x - 2, low)], 'sy_tunic_sh', FINE * 1.4)


def draw_coat_panel(p, v, i):
    low = LONG[v.a.outfit.cut]; q = coat_panel(v.name, i, low); x0, x1 = min(a[0] for a in q), max(a[0] for a in q); o = -1 if i else 1
    p.shape(q, 'sy_tunic', ([c(x0 - 5, low - 34), (0, low - 24), c(x1 + 5, low - 34), c(x1 + 5, low + 20), c(x0 - 5, low + 20)], 'sy_tunic_sh'))
    y = 214; x = dict(front=-43 * o, quarter=-34, side=-34)[v.name]; p.mark([(x - 15, y), (x + 15, y + 3)], 'sy_tunic_sh', FINE * 1.5)

# ---- the suit of the one in the tank ----------------------------------------------------------------------------------------------


#: The light panel over her shoulders, down to her bust.
YOKE = dict(front=[c(-80, 20), c(80, 20), c(80, 62), (40, 78), c(0, 92), (-40, 78), c(-80, 62)], quarter=[c(-95, 20), c(70, 20), c(70, 62), (48, 78), c(22, 92), (-30, 80), c(-95, 62)], side=[c(-80, 20), c(50, 20), c(50, 76), c(20, 90), (-24, 76), c(-80, 62)],
            back=[c(-80, 20), c(80, 20), c(80, 58), c(0, 78), c(-80, 58)], rear=[c(-80, 20), c(80, 20), c(80, 58), c(-16, 78), c(-80, 58)])
MIDDLE = dict(front=(0, 92, 0), quarter=(22, 92, 16))


def draw_suit(p, v):
    n = v.name; p.shape(M.SHIRT[n], 'sy_tunic', (YOKE[n], 'sy_lapel')); 
    # The gold line stays inside her outline.
    q = dict(front=[(-52, 73), (-40, 78), (0, 92), (40, 78), (52, 73)], quarter=[(-72, 70), (-30, 80), (22, 92), (46, 79)], side=[(-64, 66), (-24, 76), (16, 89)], back=[(-50, 62), (0, 78), (50, 62)], rear=[(-52, 68), (-16, 78), (38, 65)])[n]
    if n in MIDDLE:
        x, y, low = MIDDLE[n]; p.mark([(x, y), (low + 2, 150), (low, 216)], 'sy_gold', FINE * 1.3); w = .7 if n == "side" else 1
        p.shape([c(x, y - 17), c(x + 9 * w, y - 3), c(x, y + 13), c(x - 9 * w, y - 3)], 'sy_gold')
    p.mark(q, 'sy_gold', FINE)


def draw_foot(p, v, i, pitch=0):
    """A bare foot."""
    J = v.rest_legs[i]; x, y = J['ankle']; x0, x1 = J['toe']; f = v.s.floor
    if J['foot'] == 'side':
        w = (x1 - x0) / 115; p.shape([c(x - 17, y - 8), (x - 18, y + 14), (x0 + 8 * w, f - 12), (x0 + 12 * w, f), c(x1 - 12 * w, f), (x1 - 2, f - 6), (x1 - 8 * w, f - 16), (x1 - 40 * w, f - 27), c(x + 17, y - 8)], 'sy_skin')
        for k in (1, 2): p.mark([(x1 - (6 + 9 * k) * w, f - 12), (x1 - (7 + 9 * k) * w, f - 3)], 'sy_nose', FINE * .8)
        return
    m = (x0 + x1) / 2; p.shape([c(x - 15, y - 8), (x - 16, y + 12), (m - 25, f - 14), (m - 22, f - 1), (m, f), (m + 22, f - 1), (m + 25, f - 14), (x + 16, y + 12), c(x + 15, y - 8)], 'sy_skin')
    if J['foot'] == 'front':
        for k in (-12, -4, 4, 12): p.mark([(m + k, f - 11), (m + k, f - 3)], 'sy_nose', FINE * .8)


def draw_stripe(p, n, o):
    """The light stripe down the outside of a leg or an arm of the suit."""
    p.mark([(o * 7, 6), (o * 6, n * .5), (o * 5, n - 4)], 'sy_lapel', 7)

# ---- on her head ------------------------------------------------------------------------------------------------------------------


def draw_hat(p, v):
    n, o = v.name, v.a.outfit; x = HAT_AT[n]
    if o.hat == "fedora":
        p.shape([c(x - 94, -112), (x - 58, -98), (x, -88), (x + 58, -98), c(x + 94, -112), (x + 52, -122), (x, -126), (x - 52, -122)], 'sy_hat', ([c(x - 100, -104), (x, -96), c(x + 100, -104), c(x + 100, -80), c(x - 100, -80)], 'sy_hat_sh'))
        p.shape([c(x - 55, -113), (x - 55, -148), (x - 44, -180), (x - 18, -186), (x + 1, -177), (x + 20, -186), (x + 46, -179), (x + 55, -148), c(x + 55, -113), (x, -101)], 'sy_hat', ([c(x - 60, -134), (x, -122), c(x + 60, -134), c(x + 60, -90), c(x - 60, -90)], 'sy_band')); p.mark([(x + 1, -176), (x + 2, -160), (x - 1, -146)], 'sy_hat_sh', FINE * 1.4); return
    # The cap of a guard.
    p.shape([c(x - 57, -110), (x - 76, -134), (x - 60, -156), (x, -168), (x + 62, -156), (x + 78, -134), c(x + 57, -110), (x, -100)], 'sy_hat', ([c(x - 90, -130), (x, -118), c(x + 90, -130), c(x + 90, -90), c(x - 90, -90)], 'sy_hat_sh'))
    p.shape([c(x - 58, -114), (x, -103), c(x + 58, -114), c(x + 55, -96), (x, -86), c(x - 55, -96)], 'sy_band')
    if n == "front": p.shape([c(-47, -98), (0, -89), c(47, -98), (34, -82), (0, -77), (-34, -82)], 'sy_visor')
    elif n not in BEHIND: k = 0 if n == "quarter" else 8; p.shape([c(x + 2 + k, -89), (x + 30 + k, -91), c(x + 54 + k, -98), (x + 80 + k, -90), c(x + 90 + k, -78), (x + 62 + k, -78), (x + 28 + k, -80)], 'sy_visor')
    if n not in BEHIND: p.disc(x + (0 if n == "front" else 30), -136, 9, 10, 'sy_band', FINE)


GLASSES = dict(front=((-18, -58, 16, 15), (20, -58, 16, 15)), quarter=((-8, -58, 16, 15), (24, -58, 10.5, 15)), side=((15, -57, 12, 15),))
WIRES = dict(front=([(-2, -60), (1, -63), (4, -60)],), quarter=([(8, -60), (11, -63), (14, -61)], [(-24, -60), (-46, -56)]), side=([(3, -59), (-28, -54)],))


def draw_glasses(p, v):
    for width, colour in ((9.5, INK), (4.6, C['sy_frame'])):
        for x, y, rx, ry in GLASSES.get(v.name, ()): p.out.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="none" stroke="{colour}" stroke-width="{width}"/>')
        for q in WIRES.get(v.name, ()): p.mark(q, colour, width)


MOUSTACHE = dict(front=[c(-19, -27), (-10, -36), (1, -33.5), (12, -36), c(21, -27), (11, -28.5), (1, -29), (-9, -28.5)], quarter=[c(-7, -29), (2, -37), (13, -35), (22, -38), c(28, -30), (20, -30.5), (12, -30), (3, -30)], side=[c(9, -25), (17, -33), (29, -35), c(37, -32), (28, -28), (18, -25)])


def draw_moustache(p, v):
    if v.name in MOUSTACHE: p.shape(MOUSTACHE[v.name], 'sy_hair_sh', line=False)


CIRCLET = dict(front=([(-38, -90), (-20, -101), (1, -104), (22, -101), (39, -90)], (1, -103)), quarter=([(-40, -84), (-16, -101), (10, -106), (34, -96)], (12, -105)), side=([(-20, -76), (-2, -95), (16, -101), (29, -91)], (20, -99)))


def draw_circlet(p, v):
    if v.name not in CIRCLET: return
    q, (x, y) = CIRCLET[v.name]; p.mark(q, INK, 11); p.mark(q, 'sy_gold', 5.5); p.disc(x, y, 6.5, 7.5, 'sy_gem', FINE * 1.4)
