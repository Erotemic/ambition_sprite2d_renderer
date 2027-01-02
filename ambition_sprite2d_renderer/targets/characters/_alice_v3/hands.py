"""Alice's hands. ``handgen`` places the joints (a posed 3D skeleton seen by a camera). This file draws them, in her style.

``HANDS`` names the shapes she uses. ``draw(p, wrist, angle, roll, side, shape, skin)``: ``angle`` is the way the
hand points on the screen (90 is down), ``roll`` turns it about its length (0 shows the palm, 180 the back).
``tips``: the colour of the fingers past the glove, for a glove without fingers.
"""
import math
from dataclasses import replace
from functools import lru_cache
from ....handgen import model as M
from .head import C, INK, smooth
from .face import stroke

SPEC = M.HandSpec().scaled(.98, 1.08)
HANDS = {
    'relaxed': M.HandPose((.13, .15, .17, .19), .2, spread=-.8),
    'loose': M.HandPose((.55, .62, .68, .72), .5, spread=-.8),      # a hand that swings in a walk
    'fist': M.HandPose((1, 1, 1, 1), .95, spread=-.4, thumb_cross=1),
    'grasp': M.HandPose((.8, .85, .85, .9), .82, spread=-.4, thumb_cross=.72),
    'open': M.HandPose((.04, .06, .08, .1), .05, spread=.45),
    'pinch': M.HandPose((.62, .72, .82, .9), .5, spread=-.3),
}

def capsule(a, b, ra, rb):
    dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy)
    if n < .3: return [(a[0] + ra * math.cos(k), a[1] + ra * math.sin(k)) for k in (i * math.pi / 4 for i in range(8))]
    t = math.atan2(dy, dx); at = lambda q, r, g: (q[0] + r * math.cos(t + math.radians(g)), q[1] + r * math.sin(t + math.radians(g)))
    return [at(a, ra, g) for g in (90, 135, 180, 225, 270)] + [at(b, rb, g) for g in (-90, -45, 0, 45, 90)]

def draw(p, wrist, angle, roll, side='right', shape='relaxed', size=.78, skin='skin', tips=None):
    p.out.extend(_drawn(p.line, p.fine, tuple(wrist), angle, roll, side, shape, size, C[skin], tips and C[tips]))

@lru_cache(maxsize=1024)
def _drawn(line, fine, wrist, angle, roll, side, shape, size, skin, tips):
    """The strokes of a hand, as SVG. A character has few hands, and it shows them in each frame."""
    strokes = []
    spec = SPEC if side == 'right' else SPEC.mirrored(); pose = HANDS[shape]; cam = M.Camera(wrist, angle, roll, size, pitch=0); D = M.digits(spec, pose)
    pts = {n: [cam.project(j) for j in d.joints] for n, d in D.items()}; wide = {n: [w * size * .52 for w in d.widths] for n, d in D.items()}; deep = {n: sum(cam.depth(j) for j in d.joints[1:]) / 3 for n, d in D.items()}
    chain = lambda n: 'M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in stroke(pts[n], [wide[n][0], wide[n][0] * .97, wide[n][1] * .97, wide[n][2] * .92])) + ' Z'
    # the palm: the hull of its two faces, so it has its thickness from the side
    q = sorted({(round(x, 3), round(y, 3)) for f in (True, False) for x, y in (cam.project(v) for v in M.palm_face(spec, f))}); half = lambda s: [s.pop() or 1 for _ in ()]
    def hull(ps):
        out = []
        for x in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (x[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (x[0] - out[-2][0]) <= 0: out.pop()
            out.append(x)
        return out[:-1]
    palm = hull(q) + hull(q[::-1]); keep = [palm[0]]
    for e in palm[1:]:                                    # few points far apart make a round palm
        if math.hypot(e[0] - keep[-1][0], e[1] - keep[-1][1]) > 4.2 * size: keep.append(e)
    palm = keep; path = smooth
    ink = lambda d, w: strokes.append(f'<path d="{d}" fill="{INK}" stroke="{INK}" stroke-width="{w}"/>'); fill = lambda d, colour=skin: strokes.append(f'<path d="{d}" fill="{colour}"/>')
    order = sorted(D, key=lambda n: deep[n]); front = [n for n in order if deep[n] > 0.5]; back = [n for n in order if n not in front]
    for n in D: ink(chain(n), line * 2)
    ink(path(palm), line * 2)
    def digit(n):
        ink(chain(n), fine * .95); fill(chain(n), tips or skin)
        if tips and n not in back: hem(n)
    def hem(n):                                           # the glove ends on the first bone of the finger, with a line
        a, b = pts[n][0], pts[n][1]; b = (a[0] * .7 + b[0] * .3, a[1] * .7 + b[1] * .3); w = wide[n][0]; ink(smooth(capsule(a, b, w * .9, w * .9)), fine * .5); fill(smooth(capsule(a, b, w, w * .97)))
    for n in back: digit(n)
    if tips: [hem(n) for n in back]
    fill(path(palm))
    for n in front: digit(n)
    # a finger grows out of the palm: no line across its root
    for n in () if tips else D:
        a, b = pts[n][0], pts[n][1]; m = (a[0] * .62 + b[0] * .38, a[1] * .62 + b[1] * .38)
        if n in front or n != 'thumb': fill(smooth(capsule((a[0] * 1.25 - b[0] * .25, a[1] * 1.25 - b[1] * .25), m, wide[n][0] * .98, wide[n][0] * .9)))
    return tuple(strokes)
