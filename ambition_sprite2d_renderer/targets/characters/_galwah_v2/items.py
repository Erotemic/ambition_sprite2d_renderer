"""What Galwah carries, and the effects that belong to his body: the pistol, its holster, his watch, the smoke, the speed strokes and the chalk.

The pistol is drawn as he aims it: the middle of his fist is (0, 0), the barrel goes along +x and the butt goes down and back.
In the holster it is the same drawing, turned to point down. All effects are flat shapes with a hard edge.
"""
from __future__ import annotations

import math

from .._cast.palette import register
from .._alice_v3.head import C, SHADE
from .._cast.drawing import INK, c, rounded, smooth
from . import drawing as G

register(g_wood='#6b3a24', g_wood_sh=None, g_brass='#e6b12f', g_brass_sh=None, g_leather='#8a5430', g_leather_sh=None, g_steel='#b9c0cb', g_cream='#fff3d2', g_fire='#ffb02e', g_smoke='#efe8da', g_smoke_sh=None)
SHADE.update({k: 1.0 for k in C if k.startswith('g_')})

BARREL = 142               # from the middle of his fist to the muzzle
BORE = -25                 # the height of the barrel over the fist
MUZZLE = (BARREL, BORE)
SWING = 32                 # how far it comes down from there when the coat is open
SHEATH = 96                # how far down the holster goes
#: The holster on his right hip: where his fist is when it takes the pistol. It is under the near side of the coat.
HOLSTER = dict(front=(-32, 228), quarter=(-28, 230), side=(4, 228), back=(34, 228))
HANG = 128                 # the way of the barrel in the holster: down and back, so the butt is up under the coat


def pistol(p, down=False):
    """A flintlock with one shot: a dark wooden stock, a brass barrel, a brass cap on the butt. ``down``: the cock is not drawn back."""
    y = BORE
    p.shape([c(-24, y - 6), (10, y - 9), c(98, y + 1), c(98, y + 15), (40, y + 19), (14, y + 26), (4, 22), (-4, 42), c(-10, 54), (-28, 54), c(-38, 42), (-30, 18), (-26, -6)], 'g_wood', ([c(-50, 60), c(-34, 18), (-18, 0), (20, y + 13), c(100, y + 10), c(100, 70)], 'g_wood_sh'))
    p.shape([c(-8, 38), c(-6, 58), (-24, 66), c(-44, 52), c(-37, 32)], 'g_brass', ([c(-50, 52), c(0, 52), c(0, 70), c(-50, 70)], 'g_brass_sh'))
    p.shape([c(-4, y - 13), c(BARREL - 14, y - 11), c(BARREL - 12, y - 15), c(BARREL, y - 15), c(BARREL, y + 11), c(BARREL - 12, y + 11), c(BARREL - 14, y + 7), c(-4, y + 7)], 'g_brass', ([c(-10, y + 0), c(BARREL + 9, y + 0), c(BARREL + 9, y + 20), c(-10, y + 20)], 'g_brass_sh'))
    p.shape([c(2, y - 9), c(4, y - 17), (16, y - 18), c(30, y - 9)] if down else [c(-6, y - 6), c(-20, y - 32), (-10, y - 37), c(-1, y - 28), c(8, y - 8)], 'g_steel')          # the cock with its flint
    p.mark([(18, y + 25), (22, y + 40), (8, y + 42)], INK, 5)                                                                # the guard of the trigger


def stowed(p):
    """The pistol in the holster, a little smaller, so the coat covers the butt."""
    p.out.append('<g transform="scale(.64)">'); pistol(p, True); p.out.append('</g>')


def hanger(p):
    """The leather loop goes over the belt and behind the pistol."""
    p.shape(G.S((-9, -30), (9, -30), (15, 23), (-12, 23)), "g_leather")
    p.disc(0, -21, 3, 3, "g_brass", G.FINE)


def holster(p):
    """Brown leather round the barrel, with a stitched edge and a strap up to the belt. Frame: the pistol points along +x."""
    y = BORE + 2
    p.shape([c(-6, y - 11), c(24, y - 12), (SHEATH * .7, y - 11), (SHEATH, y - 12), (SHEATH + 8, y), (SHEATH, y + 14), (SHEATH * .6, y + 24), (30, y + 38), c(22, y + 34)], 'g_leather', ([c(20, y + 12), c(SHEATH + 20, y + 2), c(SHEATH + 20, y + 60), c(20, y + 60)], 'g_leather_sh'))
    p.mark([(34, y + 25), (SHEATH * .6, y + 13), (SHEATH - 8, y + 5)], 'g_brass_sh', G.FINE)
    p.mark([(27, y - 10), (30, y + 33)], width=G.FINE)
    p.disc(20, y + 3, 3, 3, "g_brass", G.FINE)


def watch(p):
    """His pocket watch, open in his hand."""
    p.disc(0, 0, 27, 27, 'g_brass', G.SMALL); p.disc(0, 0, 19, 19, 'g_white', G.FINE); p.mark([(0, -12), (0, 0), (8, 5)], INK, G.FINE * 1.3); p.disc(0, -33, 7, 7, 'g_brass', G.SMALL)

# ---- effects ----------------------------------------------------------------------------------------------------------------------


def flash(p):
    """The fire at the muzzle: a star with a hard edge that points along +x."""
    star = lambda k: [c(k * x, k * y) for x, y in ((-8, -12), (18, -52), (34, -20), (84, -44), (66, -12), (150, 0), (66, 12), (84, 44), (34, 20), (18, 52), (-8, 12))]
    p.shape(star(1), 'g_fire', line=False); p.mark([*star(1), star(1)[0]], INK, G.SMALL); p.shape([(x + 8, y) + tuple(e) for x, y, *e in star(.56)], 'g_cream', line=False)


#: The balls of the smoke: (x, y, radius).
PUFF = ((74, -48, 36), (26, 4, 40), (74, 16, 52), (132, -10, 42), (174, 14, 26))


def burst(p):
    """The fifth beat: a star with five points and a hard edge."""
    star = lambda k: [c(k * r * math.cos(a), k * r * math.sin(a)) for j in range(10) for r, a in [((118, 46)[j % 2], math.radians(36 * j))]]
    p.shape(star(1), 'g_fire', line=False); p.mark([*star(1), star(1)[0]], INK, G.SMALL * 1.3); p.shape(star(.64), 'g_cream', line=False)


def puff(p, age):
    """Smoke that grows and comes apart, ``age`` 0 to 1."""
    grow, apart = min(1.0, .5 + age * 2.4), max(0.0, age - .4); balls = []
    for x, y, r in PUFF:
        r *= grow * (1 - max(0, age - .55) * 1.7)
        if r > 5: balls.append((x * (.75 + apart * 1.1), y * (.75 + apart * 1.6) - age * 50, r))
    for x, y, r in balls: p.disc(x, y, r + G.SMALL * 1.4, r + G.SMALL * 1.4, INK)
    for x, y, r in balls:
        if r > 5: p.disc(x, y, r, r, 'g_smoke_sh'); p.disc(x - r * .1, y - r * .16, r * .84, r * .8, 'g_smoke')


STROKE = dict(wide=15, edge=4.4)
#: The strokes behind a strike: (how far beside the path, where on the path it starts, where it ends, how wide). 0 is the oldest point.
STROKES = ((-30, .30, .90, .7), (-2, .0, .97, 1.0), (27, .42, .86, .6))


#: The same round his own axis.
ROUND = ((0, .0, 1.0, .9),)
#: The same beside a leg that thrusts.
BESIDE_LEG = ((-52, .2, .96, .8), (50, .0, .90, .9), (70, .45, 1.0, .5))
#: Beside an arm that thrusts.
BESIDE = ((-40, .15, 1.0, .7), (38, .0, .92, .9), (58, .45, 1.0, .5))


def rounded_path(path, times=2):
    """The path with its corners cut, so a stroke has no elbow."""
    for _ in range(times):
        path = [path[0]] + [(a[0] * (1 - k) + b[0] * k, a[1] * (1 - k) + b[1] * k) for a, b in zip(path, path[1:]) for k in (.25, .75)] + [path[-1]]
    return path


def trail(p, path, strokes=STROKES):
    """Three thin strokes along ``path``, from the oldest point to the newest one. They get wider to the strike and stop before it."""
    far = [0.0]
    for a, b in zip(path, path[1:]): far.append(far[-1] + math.dist(a, b))
    if far[-1] < 110: return
    def at(u):
        d = u * far[-1]; i = next(k for k in range(1, len(far)) if far[k] >= d - 1e-6 and far[k] > far[k - 1]); a, b = path[i - 1], path[i]; k = (d - far[i - 1]) / (far[i] - far[i - 1])
        a2, b2 = path[max(0, i - 2)], path[min(len(path) - 1, i + 1)]; n = math.dist(a2, b2) or 1; return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, -(b2[1] - a2[1]) / n, (b2[0] - a2[0]) / n
    for beside, start, end, size in strokes:
        one, two = [], []
        for j in range(9):
            u = j / 8; x, y, nx, ny = at(start + (end - start) * u); w = STROKE['wide'] * size * .5 * math.sin(math.pi * min(1, u * .72 + .02)) ** .8 if u < 1 else 0
            one.append((x + nx * (beside + w), y + ny * (beside + w))); two.append((x + nx * (beside - w), y + ny * (beside - w)))
        q = [c(*one[0]), *one[1:-1], c(*one[-1]), *two[-2:0:-1]]; p.shape(q, 'g_cream', line=False); p.out.insert(-1, f'<path d="{smooth(q)}" fill="{INK}" stroke="{INK}" stroke-width="{STROKE["edge"] * 2}"/>')

# ---- chalk ------------------------------------------------------------------------------------------------------------------------

#: The signs that he writes, each as strokes in a box of 1 by 1.
SIGNS = {'x': (((0, .3), (.8, 1)), ((.8, .3), (0, 1))), '5': (((.7, 0), (.1, 0), (.1, .4), (.6, .45), (.65, .85), (.1, 1)),), '-': (((0, .6), (.8, .6)),), '1': (((.2, .2), (.45, 0), (.45, 1)),), '=': (((0, .45), (.8, .45)), ((0, .75), (.8, .75))),
         '0': (((.4, 0), (.05, .5), (.4, 1), (.75, .5), (.4, 0)),), 'S': (((.75, .1), (.3, 0), (.1, .25), (.65, .65), (.55, .95), (.05, .95)),), 'A': (((0, 1), (.4, 0), (.8, 1)), ((.2, .65), (.65, .65))), '>': (((.05, .3), (.65, .3), (.8, .55), (.65, .8), (.05, .8)),),
         'r': (((0, .6), (.2, .55), (.35, 1), (.6, 0), (1.6, 0)),)}
PROOF = ("x5-x=1", "S5>A5", "x=r5")
SIGN, ROW, STEP = 32, 92, 40         # the size of a sign, from line to line, from sign to sign
CHALK = dict(edge=13, line=6.4)
AT = (112, -196)                      # where the first line starts


def _proof():
    """All strokes in the order that he writes them: (line, points)."""
    out = []
    for j, text in enumerate(PROOF):
        for i, sign in enumerate(text):
            small = sign == '5' and j < 2; k = .62 if small else 1.0; up = 0 if not small else -14 if j == 0 else 22
            for stroke in SIGNS[sign]: out.append((j, [(AT[0] + i * STEP + x * SIGN * k, AT[1] + j * ROW + y * SIGN * 1.25 * k + up) for x, y in stroke]))
    return out


WRITTEN = _proof()
CROSS = [(AT[0] - 14, AT[1] + 2 * ROW + 36), (AT[0] + 200, AT[1] + 2 * ROW - 2)], [(AT[0] - 8, AT[1] + 2 * ROW), (AT[0] + 196, AT[1] + 2 * ROW + 44)]


def _part(strokes, much):
    """The first ``much`` (0 to 1) of ``strokes``, and where the chalk is."""
    left = much * len(strokes); done, pen = [], strokes[0][0]
    for pts in strokes:
        if left <= 0: break
        n = max(0.0, min(1.0, left)) * (len(pts) - 1); i = int(n); q = list(pts[:i + 1])
        if i < len(pts) - 1 and n > i: a, b = pts[i], pts[i + 1]; q.append((a[0] + (b[0] - a[0]) * (n - i), a[1] + (b[1] - a[1]) * (n - i)))
        pen = q[-1]; left -= 1
        if len(q) > 1: done.append(q)
    return done, pen


def pen_at(chalk, crossed):
    """Where the tip of his finger is."""
    return _part(list(CROSS), crossed)[1] if crossed > 0 else _part([q for _, q in WRITTEN], chalk)[1]


def proof(p, chalk, crossed):
    """The proof in the air: pale chalk with an ink edge, so it reads on a light and on a dark room."""
    done = _part([q for _, q in WRITTEN], chalk)[0]; cross = _part(list(CROSS), crossed)[0] if crossed > 0 else []
    line = lambda q: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in q)
    for wide, colour in ((CHALK['edge'], INK), (CHALK['line'], C['g_cream'])):
        for q in done: p.out.append(f'<path d="{line(q)}" fill="none" stroke="{colour}" stroke-width="{wide}"/>')
    for wide, colour in ((CHALK['edge'] + 4, INK), (CHALK['line'] + 3, '#e2543a')):
        for q in cross: p.out.append(f'<path d="{line(q)}" fill="none" stroke="{colour}" stroke-width="{wide}"/>')
