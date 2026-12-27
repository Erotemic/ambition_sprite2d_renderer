"""Alice, drawn from named measures.

To change her, change a measure. ``Face`` is her face, ``Hair`` her hair,
``Body`` her body, ``Coat`` and ``Boots`` her clothes. Each ``draw_*``
function makes one thing from those measures and says what its points are.
Nothing here is a traced outline.

Head measures: the head is 100 high. The chin is (0, 0) and the crown is
y = -100. +x is the way she faces.
Body measures: rig units (she is about 104 from sole to crown). A part is in
the space of its bone: a limb runs along +x from its joint, and the trunk has
its waist at (0, 0).
"""
from __future__ import annotations
import io, math
from dataclasses import dataclass, field, replace
from PIL import Image

# ---- measures ---------------------------------------------------------------

@dataclass(frozen=True)
class Face:
    back: float = -15      # x of the near side of the face, at the temple
    front: float = 40      # x of the far cheek
    chin_x: float = 18     # where the chin points
    chin_width: float = 13
    jaw: float = 0         # + is a heavier jaw
    cheek: float = 0       # + is a fuller far cheek
    eye_y: float = -41
    eye_x: float = 6       # centre of the near eye
    eye_gap: float = 26    # from the near eye to the far eye
    eye_width: float = 19
    eye_open: float = 9.5
    eye_tilt: float = 1.5  # + lifts the outer corner
    eye_far: float = .58   # width of the far eye, as part of the near eye
    look: float = 0.12     # -1 back .. +1 front: where the iris is
    iris: float = 4.6
    lash: float = 4        # length of the outer lash
    brow_y: float = -53
    brow_width: float = 21
    brow_thick: float = 3
    brow_angle: float = 0  # + is angry: the inner end goes down
    brow_lift: float = 0
    nose_y: float = -27    # the base of the nose
    nose_length: float = 12
    nose_out: float = 5    # how far the tip is in front of the bridge
    mouth_y: float = -15.5
    mouth_x: float = 20
    mouth_width: float = 16
    smile: float = 2.6     # - is a frown
    smirk: float = 0       # + lifts the front corner only
    lips: float = .6       # strength of the lip colour

@dataclass(frozen=True)
class Hair:
    back: float = -56      # how far the bob goes behind the face
    front: float = 54
    length: float = -1     # y of the ends (0 is the chin)
    points: float = 5      # depth of the notches between the ends
    part_x: float = -3     # where the fringe leaves the side hair
    part_y: float = -67
    fringe_low: float = -50  # y of the lowest end of the fringe, over the far eye
    band: float = 8.5
    jewel: float = 9.5

@dataclass(frozen=True)
class Body:
    head: float = 19.8     # head height in rig units
    neck: float = 2.7      # half width
    shoulder: float = 7.8
    bust: float = 2.6      # how far the chest is in front of the ribs
    bust_y: float = -12.5
    waist: float = 5.0
    hip: float = 7.0
    thigh: float = 4.6
    knee: float = 3.4
    calf: float = 3.6
    upper_arm: float = 3.1
    forearm: float = 2.6
    hand: float = 3.0

@dataclass(frozen=True)
class Coat:
    length: float = 25     # below the waist
    flare: float = 7.0     # the hem past the hip
    lapel: float = 4.2
    close_y: float = -3.5  # where it closes: the top button
    cuff: float = 3.9
    cuff_length: float = 5.4
    follow: float = .45    # how much a skirt panel follows its leg

@dataclass(frozen=True)
class Boots:
    top: float = 7.5       # along the shin, from the knee
    fold: float = 5.4
    fold_width: float = 4.9
    shaft: float = 3.7
    toe: float = 9.0
    heel: float = 3.6
    sole: float = 1.3

@dataclass(frozen=True)
class Alice:
    face: Face = field(default_factory=Face)
    hair: Hair = field(default_factory=Hair)
    body: Body = field(default_factory=Body)
    coat: Coat = field(default_factory=Coat)
    boots: Boots = field(default_factory=Boots)
    line: float = .78      # contour, in rig units
    fine: float = .5       # marks inside a shape

FACES = {   # what each expression changes
    'calm': {},
    'amused': dict(smile=2.4, smirk=2.6, brow_lift=1.5, eye_open=9),
    'determined': dict(brow_angle=3.2, brow_lift=-2.5, smile=-.6, mouth_width=13, eye_open=8.4),
    'surprised': dict(eye_open=13, brow_lift=5, smile=-1.5, mouth_width=9),
}
INK = '#14152b'
C = dict(skin='#f4bf94', skin_sh='#dd9c78', hair='#242565', hair_sh='#191a48', hair_lt='#4150b8', gold='#f2b23a', gold_sh='#c98422',
         gem='#92e6f2', knit='#99253c', knit_sh='#75182f', coat='#1f7a86', coat_sh='#125e6a', lining='#0e4650', lapel='#7acfc2', lapel_sh='#54aaa2',
         cuff='#6d5590', cuff_sh='#523f70', trousers='#36334a', trousers_sh='#272539', boot='#932b45', boot_sh='#701c34', sole='#2c2a3b',
         leather='#a5582f', leather_sh='#7d3f20', iris='#60402a', iris_lt='#8a6040', white='#fdf8f2', lip='#c8706a', paper='#f7efd9', red='#c8343f')

# ---- pen --------------------------------------------------------------------

def c(x, y): return (x, y, True)          # a corner; a plain (x, y) is on a smooth curve
def smooth(pts, closed=True):
    """A path through ``pts``."""
    n = len(pts); out = [f'M{pts[0][0]:.2f} {pts[0][1]:.2f}']
    def handle(i, j, k):                    # from point j toward k, i is on the other side of j
        a, b, d = pts[i % n], pts[j % n], pts[k % n]
        if len(b) > 2 or (not closed and j in (0, n - 1)): return b[0] + (d[0] - b[0]) / 3, b[1] + (d[1] - b[1]) / 3
        return b[0] + (d[0] - a[0]) / 6, b[1] + (d[1] - a[1]) / 6
    for i in range(n if closed else n - 1):
        p, q = handle(i - 1, i, i + 1), handle(i + 2, i + 1, i); e = pts[(i + 1) % n]
        out.append(f'C{p[0]:.2f} {p[1]:.2f} {q[0]:.2f} {q[1]:.2f} {e[0]:.2f} {e[1]:.2f}')
    return ' '.join(out) + (' Z' if closed else '')

class Pen:
    """Makes SVG. ``line`` and ``fine`` are widths in the units of the part."""
    count = 0
    def __init__(self, line, fine): self.line, self.fine, self.out = line, fine, []
    def shape(self, pts, fill, *shades, line=True):
        """A closed shape. A shade is ``(points, colour)`` and stays inside."""
        d = smooth(pts); Pen.count += 1; k = f'k{Pen.count}'
        self.out.append(f'<path d="{d}" fill="{C.get(fill, fill)}"/>')
        if shades:
            self.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">' + ''.join(f'<path d="{smooth(p)}" fill="{C.get(f, f)}"/>' for p, f in shades) + '</g>')
        if line: self.out.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{self.line}"/>')
    def mark(self, pts, colour=INK, width=None):
        self.out.append(f'<path d="{smooth(pts, False)}" fill="none" stroke="{C.get(colour, colour)}" stroke-width="{width or self.fine}"/>')
    def disc(self, x, y, rx, ry, fill, line=0):
        self.out.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{C.get(fill, fill)}"' + (f' stroke="{INK}" stroke-width="{line}"' if line else '') + '/>')

# ---- head -------------------------------------------------------------------

def draw_far_hair(p, f, h):
    p.shape([c(f.front - 4, -86), (h.front - 6, -72), (h.front, -40), (h.front - 3, -18), c(h.front - 10, h.length - 7), c(h.front - 12, h.length - 11),
             c(h.front - 15, h.length - 7), c(f.front - 5, -16), (f.front, -32), c(f.front - 2, -56)], 'hair',
            ([c(f.front - 4, -60), (f.front + 6, -34), (f.front + 4, -8), c(f.front - 9, -8), c(f.front - 9, -60)], 'hair_sh'))

def draw_face(p, f, h):
    b, r, jaw = f.back, f.front, f.jaw
    outline = [c(h.part_x, h.part_y - 4), (b + 3, -58), (b, -38), (b + 3, -19 + jaw), (b + 14, -6 + jaw), (f.chin_x - f.chin_width * .5, -1),
               (f.chin_x + 2, 0), (f.chin_x + f.chin_width * .7, -3), (r - 7, -13), (r - 1 + f.cheek, -25), (r + f.cheek, -32), (r - 3, -42), c(r - 1, -56), c(r - 6, -70)]
    p.shape(outline, 'skin',
            ([c(b, -75), c(b + 3, -50), (h.part_x + 4, h.part_y + 7), (20, h.fringe_low - 3), c(r + 6, h.fringe_low + 4), c(r + 6, -75)], 'skin_sh'),   # under the fringe
            ([c(r + 4, -36), (r - 4, -20), (r - 14, -7), c(f.chin_x + 4, -1), c(f.chin_x + 8, 6), c(r + 8, 4)], 'skin_sh'))                           # the cheek that turns away

def draw_eye(p, f, x, width, near):
    """White, iris and lid of one eye. The outer corner is at the back for the near eye."""
    half, y, o, tilt = width / 2, f.eye_y, f.eye_open, f.eye_tilt
    outer, inner = (x - half, y - tilt), (x + half, y + 2)
    if not near: outer, inner = (x + half, y - tilt * .6), (x - half, y + 2)
    s = 1 if near else -1                    # from the outer corner to the inner corner
    lid = [outer, (x - s * half * .25, y - o * .58), (x + s * half * .5, y - o * .42), inner]
    white = [c(*outer), lid[1], lid[2], c(*inner), (x + s * half * .2, y + o * .5), (x - s * half * .5, y + o * .32)]
    d = smooth(white); Pen.count += 1; k = f'k{Pen.count}'; ix = x + f.look * half + (.6 if near else 0); r = f.iris * (1 if near else .84)
    p.out.append(f'<path d="{d}" fill="{C["white"]}"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">')
    p.disc(ix, y, r, f.iris, 'iris', 1.1); p.disc(ix, y + f.iris * .5, r * .55, f.iris * .34, 'iris_lt'); p.disc(ix, y, r * .45, f.iris * .5, INK)
    p.out.append(f'<path d="{smooth(lid, False)}" fill="none" stroke="{INK}" stroke-opacity=".22" stroke-width="4"/></g>')
    p.disc(ix + 1, y - f.iris * .5, 1.3, 1.3, '#fff')
    p.mark(lid, width=p.line * 1.05)
    lash = f.lash if near else f.lash * .35
    p.mark([outer, (outer[0] - s * lash, outer[1] - lash * .55)], width=p.line * .9)

def draw_brow(p, f, x, width, near):
    y, s, t = f.brow_y - f.brow_lift, (1 if near else -1), f.brow_thick
    out, inn = x - s * width / 2, x + s * width / 2
    p.shape([c(out, y + 1.5 - f.brow_angle * .4), (x - s * width * .1, y - t * .7), (inn, y + f.brow_angle), (inn, y + t + f.brow_angle), (x, y + t * .5), ], 'hair_sh', line=False)

def draw_nose(p, f):
    top, base, bridge = f.nose_y - f.nose_length, f.nose_y, 24.5
    tip = bridge + f.nose_out
    p.shape([c(bridge, top), (bridge + 1.5, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), c(tip - 7.5, base + .6), (tip - 5, base - 3), (bridge - 1.2, top + f.nose_length * .55)], 'skin_sh', line=False)
    p.mark([(bridge, top), (bridge + 1.6, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), (tip - 6.5, base + .6)], width=p.line * .85)

def draw_mouth(p, f):
    x, y, half = f.mouth_x, f.mouth_y, f.mouth_width / 2
    back, front = (x - half, y - f.smile * .5), (x + half, y - f.smile * .5 - f.smirk)
    low = (x - half * .15 + f.smirk * .1, y + f.smile * .5)
    if f.lips and f.smile > 0: p.shape([c(back[0] + 2.5, back[1] + 1), (x, y - 1.6), c(front[0] - 2, front[1] + 1), (x + half * .45, y + f.smile * .25 - f.smirk * .3), low], 'lip', line=False)
    p.mark([back, low, (x + half * .55, y + f.smile * .22 - f.smirk * .3), front], width=p.line * .78)
    p.mark([(x - 1.5, y + 5.5), (x + 1, y + 6), (x + 3.5, y + 5.4)], 'skin_sh', p.line * .5)

def draw_near_hair(p, f, h):
    b, e, n = h.back, h.length, h.points
    p.shape([c(h.part_x, h.part_y), (f.back - .5, -48), (f.back - .5, -28), c(-6, e - 6), (-14, e - 5), c(-21, e - 5), (-26, e + .5), c(-37, e - 6), (-46, e - 1),
             (b + 5, -14), (b, -32), (b + 8, -66), (-36, -86), (-14, -98), c(4, -100), c(4, -86)], 'hair',
            ([c(b - 4, -10), (-46, -13), (-37, -19), c(-33, -26), (-28, -18), c(-19, -14), (-19, -30), c(-14, -38), c(4, 4), c(b, 8)], 'hair_sh'),
            ([(-48, -42), (-46, -58), c(-35, -77), (-41, -60), (-43, -42), (-46, -39)], 'hair_lt'))

def draw_fringe(p, f, h):
    x, y, low = h.part_x, h.part_y, h.fringe_low
    p.shape([c(x - 8, y - 18), (x - 6, y - 8), c(x, y), (12, y + 9), c(f.front - 5, low - 1.5), c(f.front - 6, low - 5), c(f.front + 5, low + 1.5), (f.front + 8, low - 14),
             (f.front + 1, -80), (24, -92), (6, -92)], 'hair',
            ([c(x - 2, y - 5), (14, y + 4), (32, y + 5), c(50, y + 3), c(52, low + 6), c(20, low + 6), c(x - 4, y + 4)], 'hair_sh'),
            ([c(8, -78), (20, -80), (34, -76), c(39, -70), (28, -73), c(14, -73)], 'hair_lt'))

def draw_band(p, f, h):
    jx, jy, t = -25, -82, h.band
    p.shape([c(jx + 4, jy - 5), (-10, -95), (6, -100), (24, -95), c(f.front, -77), (24, -90), (6, -100 + t), (-8, -95 + t), c(jx + 8, jy)], 'gold')
    p.shape([c(jx - 5, jy + 6), c(jx - 8, jy + 27), c(jx - 4, jy + 24.5), c(jx - .7, jy + 28), c(jx + 2.2, jy + 6)], 'gold')
    p.disc(jx, jy, h.jewel, h.jewel, 'gold', p.line); p.disc(jx, jy, h.jewel * .52, h.jewel * .52, 'gem', p.line * .7)

def draw_head(a):
    f, h, u = a.face, a.hair, 100 / a.body.head        # u: head units in a rig unit
    p = Pen(a.line * u * .8, a.fine * u)
    draw_far_hair(p, f, h); draw_face(p, f, h)
    for near in (True, False):
        x, w = (f.eye_x, 1) if near else (f.eye_x + f.eye_gap, f.eye_far)
        draw_brow(p, f, x + (0 if near else 1), f.brow_width * (1 if near else .55), near); draw_eye(p, f, x, f.eye_width * w, near)
    draw_nose(p, f); draw_mouth(p, f); draw_near_hair(p, f, h); draw_fringe(p, f, h); draw_band(p, f, h)
    return p.out

# ---- limbs: drawn along +x from the joint -----------------------------------

def tube(length, root, middle, end, over=1.2):
    """A limb segment: half widths at its root, middle and end. It goes ``over`` past each joint, and the two segments cover the join."""
    return [(-over * 1.3, 0), (0, -root), (length * .5, -middle), (length, -end), (length + over * 1.3, 0), (length, end), (length * .5, middle), (0, root)]

def draw_upper_leg(p, a, L, far): b = a.body; p.shape(tube(L, b.thigh, (b.thigh + b.knee) * .52, b.knee, b.knee * .7), 'trousers_sh' if far else 'trousers', line=False)
def draw_lower_leg(p, a, L, far): b = a.body; p.shape(tube(L, b.knee, b.calf, b.calf * .8, b.knee * .7), 'trousers_sh' if far else 'trousers', line=False)
def draw_boot_shaft(p, a, L, far):
    o = a.boots; main, dark = ('boot_sh', 'boot_sh') if far else ('boot', 'boot_sh')
    p.shape([c(o.top + 2, -o.shaft), (L * .8, -o.shaft * .84), c(L + 2, -o.shaft * .8), c(L + 2, o.shaft * .85), (L * .8, o.shaft * .9), c(o.top + 2, o.shaft)], main, ([c(o.top, 1.2), c(L + 3, .8), c(L + 3, 6), c(o.top, 6)], dark))
    p.shape([c(o.top, -o.fold_width), (o.top + o.fold * .5, -o.fold_width * 1.04), c(o.top + o.fold, -o.fold_width * .94), (o.top + o.fold + .6, 0), c(o.top + o.fold, o.fold_width * .94), (o.top + o.fold * .5, o.fold_width * 1.04), c(o.top, o.fold_width), (o.top - .8, 0)], main,
            ([c(o.top - 2, 1.6), c(o.top + o.fold + 2, 1.6), c(o.top + o.fold + 2, 8), c(o.top - 2, 8)], dark))
    x = o.top + o.fold + 2.6
    p.shape([c(x, -1.9), c(x + 2.8, -1.9), c(x + 2.8, .9), c(x, .9)], 'gold')
def draw_foot(p, a, far, ground):
    """Upright, from the ankle. The sole is flat on the ground."""
    o = a.boots; g = ground
    p.shape([c(-o.heel + .4, -2.6), (-o.heel - .2, g * .4), c(-o.heel, g - .4), c(o.toe, g - .4), (o.toe + .2, g - 2.6), (o.toe * .62, g - 4.6), c(o.shaft - .5, -2.6)], 'boot_sh' if far else 'boot',
            ([c(-6, g - 2.4), (2, g - 2.2), c(10, g - 1.6), c(10, g + 2), c(-6, g + 2)], 'boot_sh'))
    p.shape([c(-o.heel - .1, g - o.sole), c(o.toe + .3, g - o.sole), (o.toe + .4, g - .3), c(o.toe - .4, g), c(-o.heel + .1, g)], 'sole')

def draw_upper_arm(p, a, L, far): b = a.body; p.shape(tube(L, b.upper_arm * 1.22, b.upper_arm, b.forearm, b.upper_arm), 'coat_sh' if far else 'coat', line=False)
def draw_forearm(p, a, L, far): b = a.body; p.shape(tube(L - 3, b.forearm, b.forearm * 1.06, b.forearm * 1.06, b.forearm * .8), 'coat_sh' if far else 'coat', line=False)
def draw_cuff(p, a, L, far):
    k = a.coat; s, e = L - k.cuff_length, L + .6
    p.shape([c(s, -k.cuff * .9), c(e, -k.cuff), (e + .6, 0), c(e, k.cuff), c(s, k.cuff * .9), (s - .5, 0)], 'cuff_sh' if far else 'cuff', ([c(s - 2, 1.2), c(e + 2, 1.4), c(e + 2, 6), c(s - 2, 6)], 'cuff_sh'))
def draw_fist(p, a, far):
    """A closed hand round something that runs along x."""
    r = a.body.hand
    p.shape([(-r, -r * .7), (0, -r * 1.05), (r, -r * .75), (r * 1.1, r * .3), (r * .6, r), (-r * .7, r), (-r * 1.1, r * .2)], 'skin_sh' if far else 'skin')
    for x in (-r * .45, r * .05, r * .55): p.mark([(x, -r * .1), (x + .1, r * .8)], width=a.fine * .8)

# ---- trunk ------------------------------------------------------------------

def draw_neck(p, a):
    n = a.body.neck
    p.shape([c(-n, -7), c(-n, 2), c(n, 2), c(n, -7)], 'skin', ([c(-n - 1, -6), (0, -2.4), c(n + 1, -1.6), c(n + 1, -9), c(-n - 1, -9)], 'skin_sh'))
def draw_trunk(p, a, top):
    """Coat body over the knit. ``top`` is the y of the neck from the waist."""
    b, k = a.body, a.coat; sh, by, chest = top + 5, b.bust_y, b.waist + 1.6 + b.bust
    p.shape([c(-2.6, top + .5), (-b.shoulder * .72, sh - 1.4), (-b.shoulder, sh + 2.6), (-b.shoulder + 1.4, by + 1), (-b.waist, -2), c(-b.waist - .6, 2), c(b.waist + .4, 2), (b.waist, -2),
             (chest - .6, by + 4.5), (chest, by), (b.shoulder - .8, sh + 1.5), (b.shoulder * .66, sh - 2), c(3.6, top + .8)], 'coat',
            ([c(chest + 3, by - 4), (chest - 2.4, by + 2.2), (b.waist - 3.4, by + 6), (b.waist - 3, 0), c(b.waist - 3, 4), c(chest + 5, 4)], 'coat_sh'),
            ([(-b.shoulder + 3.4, by + 2), (-3.6, by + 5.4), (-1.2, by + 6), (-3.8, by + 6.6), (-b.shoulder + 3, by + 4)], 'coat_sh'))
    neck_l, neck_r, close = (-3.4, top + .6), (4.2, top + .8), (3.2, k.close_y)
    p.shape([c(*neck_l), (0, top + 1.9), c(*neck_r), (4.6, by - 2), c(*close), (-.4, by + 1)], 'knit', ([c(2.2, top - 2), c(8, top), c(8, 0), c(2.4, 0), (3.4, by)], 'knit_sh'))
    p.shape([c(-3.5, top - 1), (0, top + .3), c(3.9, top - .8), c(4.2, top + 3.4), (.4, top + 4.8), c(-3.6, top + 3)], 'knit', ([c(1.8, top - 3), c(6, top - 3), c(6, top + 6), c(2.2, top + 6)], 'knit_sh'))   # rolled collar
    w = k.lapel
    p.shape([c(-3.2, top - .6), c(-3.4 - w * .55, top + 2.4), c(-4.2 - w * .8, top + 7.4), c(-2.4 - w * .5, top + 8), c(-3 - w * .6, top + 9.6), c(*close), (-.2, by - 1.5)], 'lapel',
            ([c(-2.6, top - 1), c(*close), c(1, k.close_y - 1), (-1.8, by - 2), c(-4, top + 2)], 'lapel_sh'))
    p.shape([c(4, top - .2), c(4.4 + w * .4, top + 2.2), c(5 + w * .55, top + 6.6), c(4 + w * .35, top + 7.4), c(4.6 + w * .42, top + 9), c(*close), (4.4, by - 1)], 'lapel')
def draw_skirt(p, a, near):
    """One front panel of the coat, from the waist. It hangs and flares."""
    b, k = a.body, a.coat; hem = k.length
    if near: p.shape([c(-b.waist - .7, .4), (-b.hip - 1, 8), c(-b.hip - k.flare, hem - 2.4), (-b.hip + 2, hem - .4), c(-.4, hem + .8), (1.8, 10), c(3.4, .4)], 'coat',
                     ([c(-1, 0), (-2.4, 12), c(-4.4, hem + 2), c(4, hem + 2), c(6, 0)], 'coat_sh'))
    else: p.shape([c(2.4, .4), (3.4, 10), c(4.6, hem + .2), c(b.hip + k.flare * .8, hem - 2.4), (b.hip + .6, 8), c(b.waist + .4, .4)], 'coat', ([c(b.waist, 0), (b.hip - 1, 10), c(b.hip + 1, hem + 2), c(20, hem), c(12, 0)], 'coat_sh'))
def draw_lining(p, a):
    b, k = a.body, a.coat
    p.shape([c(-b.waist, 1), c(-b.hip - k.flare * .8, k.length - 3), (0, k.length - 5), c(b.hip + k.flare * .6, k.length - 3), c(b.waist, 1)], 'lining')
def draw_waist(p, a):
    """Covers the seam between the coat body and its skirt."""
    w = a.body.waist - .3
    p.shape([c(-w, -2.4), c(-w - .5, 2.6), c(1.5, 2.6), c(1.5, -2.4)], 'coat', line=False); p.shape([c(1.2, -2.4), c(1.2, 2.2), c(w, 2.2), c(w - .2, -2.4)], 'coat_sh', line=False)
def draw_buttons(p, a):
    for y in (a.coat.close_y + 1.6, a.coat.close_y + 5.6): p.disc(3.1, y, 1.05, 1.25, 'gold', a.fine)
def draw_strap(p, a, top): p.shape([c(4.4, top + 3.6), c(6.2, top + 4.6), (0, -6), c(-6.2, 5.4), c(-7.8, 4.6), (-1.6, -7)], 'leather', ([c(8, top + 4), (1, -5.4), c(-6, 7), c(0, 7), c(12, top)], 'leather_sh'))
def draw_satchel(p, a):
    """Hangs from the low end of the strap, which is (0, 0)."""
    p.shape([c(-5.6, 0), c(4.2, -.6), (4.8, 5), c(4, 10.6), (-.8, 11.2), c(-5.8, 10.4), (-6.2, 5.2)], 'leather', ([c(-8, 8.2), c(6, 8.2), c(6, 14), c(-8, 14)], 'leather_sh'))
    p.shape([c(-5.8, -.4), c(4.4, -1), (4.6, 3.2), (2.6, 5.6), (-1, 6), (-5, 5.8), (-6, 3.6)], 'leather'); p.shape([c(-2, 4.6), c(.5, 4.5), c(.6, 7.2), c(-1.9, 7.3)], 'gold')

def draw_pole(p, a, back, front):
    r = 1.15; n = max(3, round((back + front) / 6.2)); w = (back + front) / n
    p.shape([c(-back, -r), c(front, -r), c(front, r), c(-back, r)], 'paper', *[([c(-back + i * w, -3), c(-back + (i + 1) * w, -3), c(-back + (i + 1) * w, 3), c(-back + i * w, 3)], 'red') for i in range(0, n, 2)])
    p.disc(front + 1.6, 0, 2.7, 2.7, 'gold', a.line); p.disc(front + 1.6, 0, 1.4, 1.4, 'gem', a.fine)
def draw_letter(p, a): p.shape([c(-1, -7), c(8, -7), c(8, -.6), c(-1, -.6)], 'paper'); p.mark([c(-1, -7), c(3.5, -3.4), c(8, -7)]); p.disc(3.5, -3.2, 1.1, 1.1, 'red')

POLE = 75               # its whole length; ``grip`` is how much is behind the fist

# ---- the figure on the rig --------------------------------------------------

def figure(a, bones, lengths, ground=4.63, foot_rest=35.4, letter=True, grip=21):
    """SVG of ``a`` in one pose. ``bones``: name -> (x, y, degrees) from the rig."""
    out = []
    def put(name, draw, *args, angle=None, at=None):
        x, y, t = bones[name]; p = Pen(a.line, a.fine); draw(p, a, *args); x, y = at or (x, y)
        out.append(f'<g id="{name}.{draw.__name__[5:]}" transform="translate({x:.3f} {y:.3f}) rotate({t if angle is None else angle:.3f})">{"".join(p.out)}</g>')
    def limb(parts):
        """Ink first, then colour, so that no line crosses the joint."""
        for name, draw, args in parts:
            x, y, t = bones[name]; p = Pen(0, 0); draw(p, a, *args)
            ink = ''.join(q.replace('/>', f' stroke="{INK}" stroke-width="{a.line * 2}"/>') for q in p.out if q.startswith('<path')); out.append(f'<g transform="translate({x:.3f} {y:.3f}) rotate({t:.3f})">{ink}</g>')
        for name, draw, args in parts: put(name, draw, *args)
    def leg(s):
        far = s == 'far'; u, l = f'{s}_leg_u', f'{s}_leg_l'
        limb([(u, draw_upper_leg, (lengths[u], far)), (l, draw_lower_leg, (lengths[l], far))])
        put(f'{s}_leg_foot', draw_foot, far, ground, angle=bones[f'{s}_leg_foot'][2] - foot_rest); put(l, draw_boot_shaft, lengths[l], far)
    def arm(s):
        far = s == 'far'; u, l = f'{s}_arm_u', f'{s}_arm_l'
        limb([(u, draw_upper_arm, (lengths[u], far)), (l, draw_forearm, (lengths[l], far))]); put(l, draw_cuff, lengths[l], far)
    waist = bones['torso'][:2]; tilt = bones['torso'][2]; hx, hy, ht = bones['head']; c_, s_ = math.cos(math.radians(-tilt)), math.sin(math.radians(-tilt))
    top = (hx - waist[0]) * s_ + (hy - waist[1]) * c_ + 1.2
    swing = lambda s: tilt * .4 + (bones[f'{s}_leg_u'][2] - 87) * a.coat.follow
    put('torso', draw_lining, angle=tilt * .4); leg('far'); leg('near'); arm('far')
    if letter: put('far_grip', draw_letter, angle=-8)
    put('far_grip', draw_fist, True, angle=bones['far_grip'][2])
    put('torso', draw_skirt, False, angle=swing('far')); put('torso', draw_skirt, True, angle=swing('near'))
    put('head', draw_neck, angle=tilt); put('torso', draw_trunk, top); put('torso', draw_waist); put('torso', draw_buttons); put('torso', draw_strap, top); put('torso', draw_satchel, angle=tilt * .2, at=(waist[0] - 6.8 * c_ + 4.4 * s_, waist[1] + 6.8 * s_ + 4.4 * c_))
    k = a.body.head / 100; out.append(f'<g id="head" transform="translate({hx:.3f} {hy:.3f}) rotate({ht:.3f}) translate(-1.6 -.9) scale({k})">{"".join(draw_head(a))}</g>')
    arm('near'); put('near_grip', draw_pole, grip, POLE - grip); put('near_grip', draw_fist, False)
    return ''.join(out)

def picture(body, box, scale=8, bg='#707a92'):
    import resvg_py
    x, y, w, h = box
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w*scale:g}" height="{h*scale:g}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/><g stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s, width=int(w * scale))))).convert('RGB')
