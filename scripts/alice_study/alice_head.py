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
    eye_gap: float = 25.5    # from the near eye to the far eye
    eye_width: float = 19
    eye_open: float = 9.5
    eye_tilt: float = 1.5  # + lifts the outer corner
    eye_far: float = .54   # width of the far eye, as part of the near eye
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
    smirk: float = 1.6       # + lifts the front corner only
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
        # The tangent at b leans toward its SHORT side: for points on a circle, however uneven, it is exactly the circle's.
        l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6, math.hypot(d[0] - b[0], d[1] - b[1]) or 1e-6; x, y = (b[0] - a[0]) / l1 * l2 + (d[0] - b[0]) / l2 * l1, (b[1] - a[1]) / l1 * l2 + (d[1] - b[1]) / l2 * l1
        m = l2 * .352 / (math.hypot(x, y) or 1); return b[0] + x * m, b[1] + y * m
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
    p.shape([c(2, -84), c(2, -100.4), (10, -100), (26, -95.5), (h.front - 12, -80), (h.front - 2, -54), (h.front, -34), (h.front - 4, -14), (h.front - 9, h.length - 5), c(h.front - 12.5, h.length - 10),
             (h.front - 15, h.length - 5.5), c(f.front - 5, -16), (f.front, -32), c(f.front - 2, -56)], 'hair',
            ([c(f.front - 4, -60), (f.front + 6, -34), (f.front + 4, -8), c(f.front - 9, -8), c(f.front - 9, -60)], 'hair_sh'))

def draw_face(p, f, h):
    b, r, jaw = f.back, f.front, f.jaw
    outline = [c(h.part_x, h.part_y - 4), (b + 3, -58), (b, -38), (b + 3, -19 + jaw), (b + 14, -6 + jaw), (f.chin_x - f.chin_width * .5, -1),
               (f.chin_x + 2, 0), (f.chin_x + f.chin_width * .7, -3), (r - 7, -13), (r - 1 + f.cheek, -25), (r + f.cheek, -32), (r - 3, -42), c(r - 1, -56), c(r - 6, -70)]
    p.shape(outline, 'skin',
            ([c(b, -75), c(b + 3, -50), (h.part_x + 4, h.part_y + 7), (20, h.fringe_low - 3), c(r + 6, h.fringe_low + 4), c(r + 6, -75)], 'skin_sh'),   # under the fringe
            ([c(r + 4, -36), (r - 4, -20), (r - 14, -7), c(f.chin_x + 4, -1), c(f.chin_x + 8, 6), c(r + 8, 4)], 'skin_sh'))                           # the cheek that turns away

def draw_eye(p, f, x, width, outer_left, size=1, look=None):
    """One eye. The white fills all the space under the lid: the two use the same curve.
    ``outer_left`` is true when the outer corner is on the left. ``size`` makes the iris and lash smaller for a far eye."""
    half, y, o, tilt = width / 2, f.eye_y, f.eye_open, f.eye_tilt; s = 1 if outer_left else -1      # from the outer to the inner corner
    outer, inner = (x - s * half, y - tilt), (x + s * half, y + 2)
    lid = [outer, (x - s * half * .3, y - o * .6), (x + s * half * .45, y - o * .5), inner]
    low = [inner, (x + s * half * .3, y + o * .56), (x - s * half * .45, y + o * .42), outer]
    d = smooth(lid, False) + ' L' + smooth(low, False)[1:]; Pen.count += 1; k = f'k{Pen.count}'; ix = x + (f.look if look is None else look) * half; r = f.iris * (.84 if size < 1 else 1)
    p.out.append(f'<path d="{d}" fill="{C["white"]}" stroke="{C["white"]}" stroke-width=".6"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">')
    p.disc(ix, y, r, f.iris, 'iris', 1.1); p.disc(ix, y + f.iris * .5, r * .55, f.iris * .34, 'iris_lt'); p.disc(ix, y, r * .45, f.iris * .5, INK); p.out.append('</g>')
    p.disc(ix + 1, y - f.iris * .45, 1.3, 1.3, '#fff')
    p.mark(lid, width=p.line * .95); lash = f.lash * size
    p.mark([outer, (outer[0] - s * lash, outer[1] - lash * .55)], width=p.line * .85)

def draw_brow(p, f, x, width, near):
    y, s, t = f.brow_y - f.brow_lift, (1 if near else -1), f.brow_thick
    out, inn = x - s * width / 2, x + s * width / 2
    p.shape([c(out, y + 1.5 - f.brow_angle * .4), (x - s * width * .12, y - t * .55), c(inn - s * 1, y - t * .1 + f.brow_angle), c(inn, y + t * .8 + f.brow_angle), (x, y + t * .55)], 'hair_sh', line=False)

def draw_nose(p, f):
    top, base, bridge = f.nose_y - f.nose_length, f.nose_y, 24.5
    tip = bridge + f.nose_out
    p.shape([c(bridge, top), (bridge + 1.5, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), c(tip - 7.5, base + .6), (tip - 5, base - 3), (bridge - 1.2, top + f.nose_length * .55)], 'skin_sh', line=False)
    p.mark([(bridge, top), (bridge + 1.6, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), (tip - 6.5, base + .6)], width=p.line * .68)

def draw_mouth(p, f):
    x, y, half = f.mouth_x, f.mouth_y, f.mouth_width / 2
    back, front = (x - half, y - f.smile * .5), (x + half, y - f.smile * .5 - f.smirk)
    low = (x - half * .15 + f.smirk * .1, y + f.smile * .5)
    if f.lips and f.smile > 0: p.shape([c(back[0] + 2.5, back[1] + 1), (x, y - 1.6), c(front[0] - 2, front[1] + 1), (x + half * .45, y + f.smile * .25 - f.smirk * .3), low], 'lip', line=False)
    p.mark([back, low, (x + half * .55, y + f.smile * .22 - f.smirk * .3), front], width=p.line * .78)
    p.mark([(x - 1.5, y + 5.5), (x + 1, y + 6), (x + 3.5, y + 5.4)], 'skin_sh', p.line * .5)

def draw_near_hair(p, f, h):
    b, e, n = h.back, h.length, h.points
    p.shape([c(h.part_x, h.part_y), (f.back - .5, -48), (f.back - .5, -28), c(-6, e - 6), (-14, e - 5), c(-20, e - 5.5), (-27.5, e + 1), c(-37, e - 6), (-45, e - .5),
             (b + 4, -14), (b, -32), (b + 5, -58), (-37, -83), (-18, -96.5), (-6, -99.8), c(4, -100.4), c(4, -86)], 'hair',
            ([c(b - 4, -10), (-46, -13), (-37, -19), c(-33, -26), (-28, -18), c(-19, -14), (-19, -30), c(-14, -38), c(4, 4), c(b, 8)], 'hair_sh'),
            ([(-48, -42), (-46, -58), c(-35, -77), (-41, -60), (-43, -42), (-46, -39)], 'hair_lt'))

def draw_fringe(p, f, h):
    x, y, low = h.part_x, h.part_y, h.fringe_low
    p.shape([c(x - 8, y - 18), (x - 6, y - 8), c(x, y), (12, y + 9), c(f.front - 5, low - 1.5), c(f.front - 6, low - 5), c(f.front + 5, low + 1.5), (f.front + 8, low - 14),
             (f.front + 1, -80), (25, -91), (6, -92.5)], 'hair',
            ([c(x - 2, y - 5), (14, y + 4), (32, y + 5), c(50, y + 3), c(52, low + 6), c(20, low + 6), c(x - 4, y + 4)], 'hair_sh'),
            ([c(8, -78), (20, -80), (34, -76), c(39, -70), (28, -73), c(14, -73)], 'hair_lt'))

def draw_band(p, f, h):
    jx, jy, t = -25, -82, h.band
    p.shape([c(jx + 4, jy - 5), (-9, -95.5), (6, -100), (24, -96), c(f.front + 1, -81.5), (26, -89.5), (7, -100 + t), (-8, -96 + t), c(jx + 8, jy)], 'gold')
    p.shape([c(jx - 5, jy + 6), c(jx - 8, jy + 27), c(jx - 4, jy + 24.5), c(jx - .7, jy + 28), c(jx + 2.2, jy + 6)], 'gold')
    p.disc(jx, jy, h.jewel, h.jewel, 'gold', p.line); p.disc(jx, jy, h.jewel * .52, h.jewel * .52, 'gem', p.line * .7)

def draw_head(a):
    f, h, u = a.face, a.hair, 100 / a.body.head        # u: head units in a rig unit
    p = Pen(a.line * u * .8, a.fine * u)
    draw_far_hair(p, f, h); draw_face(p, f, h)
    for near in (True, False):
        x, w = (f.eye_x, 1) if near else (f.eye_x + f.eye_gap, f.eye_far)
        draw_brow(p, f, x + (0 if near else 1), f.brow_width * (1 if near else .55), near); draw_eye(p, f, x, f.eye_width * w, near, 1 if near else .4)
    draw_nose(p, f); draw_mouth(p, f); draw_near_hair(p, f, h); draw_fringe(p, f, h); draw_band(p, f, h)
    return p.out


# ---- the front and the side of the same head ---------------------------------
# The two use the measures of ``Face`` and ``Hair``. Only the places that a turn changes are given here.

def draw_head_front(a):
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .8, a.fine * u); w, e, n = 30, h.length, h.points; W = -h.back
    for s in (-1, 1):                                          # the bob, on each side of the face
        p.shape([c(0, -80), c(0, -100.4), (s * 9, -99.8), (s * 25, -94.5), (s * 41, -80), (s * (W - 5), -56), (s * W, -32), (s * (W - 4), -13), (s * (W - 11), e - 1), c(s * (W - 19), e - n), (s * (W - 27), e + 2), (s * (W - 31), e - n + 2), c(s * 16, e - n), c(s * 16, -60)], 'hair',
                ([c(s * 70, -11), (s * 48, -13), (s * 41, -23), (s * 34, -15), c(s * 24, -14), c(s * 14, -40), c(s * 10, 8), c(s * 70, 8)], 'hair_sh'))
    p.shape([(-46, -44), (-44, -60), c(-35, -76), (-40, -58), (-42, -42), (-45, -41)], 'hair_lt', line=False)
    p.shape([c(-18, -70), (-w + 3, -56), (-w, -38), (-w + 4.5, -19 + f.jaw), (-15, -5.5 + f.jaw), (0, 0), (15, -5.5 + f.jaw), (w - 4.5, -19 + f.jaw), (w, -38), (w - 1, -54), c(26, -70)], 'skin',
            ([c(-w, -78), c(-w + 1, -54), (-16, h.part_y + 6), (8, h.fringe_low - 4), c(w + 4, h.fringe_low + 5), c(w + 4, -78)], 'skin_sh'), ([c(w + 3, -40), (w - 4, -20), (12, -4), c(8, 6), c(w + 8, 6)], 'skin_sh'))
    for s in (-1, 1):
        x = s * f.eye_gap * .52; draw_brow(p, f, x * 1.08, f.brow_width, s < 0); draw_eye(p, f, x, f.eye_width * .94, s < 0, .8, .02)
    y = f.nose_y; p.shape([c(3.4, y - f.nose_length * .62), (6, y - 3.4), (4.4, y), c(-1.5, y + .6), (2.4, y - 3)], 'skin_sh', line=False); p.mark([(4, y - f.nose_length * .6), (6.4, y - 3.2), (4.6, y + .3), (1.6, y + .3)], width=p.line * .7); p.mark([(-3.4, y - .8), (-2, y + .2)], width=p.line * .6)
    draw_mouth(p, replace(f, mouth_x=.5)); x, y, low = -18, h.part_y, h.fringe_low
    p.shape([c(x - 6, y - 16), (x - 5, y - 6), c(x, y), (-2, y + 10), c(20, low - 2), c(19.5, low - 6), c(w + 3, low + 1), (w + 4, low - 14), (w - 1, -80), (12, -91), (-6, -92)], 'hair',
            ([c(x - 2, y - 4), (0, y + 4), (18, y + 5), c(40, y + 3), c(42, low + 6), c(10, low + 6), c(x - 4, y + 4)], 'hair_sh'), ([c(-4, -78), (8, -80), (22, -76), c(28, -70), (16, -73), c(1, -73)], 'hair_lt'))
    draw_band_at(p, h, (-32, -82), [c(-28, -87), (-15, -96), (0, -100), (18, -97), c(35, -86.5), (20, -90.5), (1, -100 + h.band), (-13, -96 + h.band), c(-24, -82)], []); return p.out

def draw_head_side(a):
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .8, a.fine * u); e, n = h.length, h.points; front = 39; base = f.nose_y + 1; tip = front + 1 + f.nose_out
    p.shape([c(17, -70), (8, -48), (6, -32), c(14, -5), c(15, -1 + f.jaw * .5), (24, 1), (31, 1), (36, -4), (39, -13), c(front + 1.4, base + 2), (tip - 1, base), (tip, base - 3.6), (front + 2, base - 9), (front, -44), c(front, -60)], 'skin',
            ([c(14, -76), c(12, -56), (20, h.part_y + 7), c(front + 3, h.fringe_low + 4), c(front + 3, -76)], 'skin_sh'), ([c(9, -12), (18, -4), (32, -3), c(32, 6), c(8, 6)], 'skin_sh'))
    draw_brow(p, f, 26, f.brow_width * .95, True); draw_side_eye(p, f, 27)
    m = f.mouth_y; q = f.smile * .4 + f.smirk * .3; p.mark([(30, m - q), (34, m + f.smile * .3), (39, m + f.smile * .1)], width=p.line * .78)
    p.shape([c(17, -68), (8, -50), (6, -32), c(14, e - 5), (4, e - 2), c(-7, e - 4), (-24, e + 5), c(-34.5, e - 2.5), (-42, e + 1.5), (h.back + 2, -16), (h.back - 2, -36), (-50, -66), (-31, -90), (-6, -99), c(8, -99), c(16, -84)], 'hair',
            ([c(-64, -12), (-46, -8), c(-35, -16), (-22, -8), c(-8.5, -21), (0, -14), c(9, -12), c(16, 8), c(-60, 10)], 'hair_sh'), ([(-46, -52), (-44, -64), (-28, -81), c(-26, -76), (-36, -56), (-42, -50)], 'hair_lt'))
    x, y, low = 17.5, h.part_y, h.fringe_low
    p.shape([c(7, -89), (9, -78), c(x, y), (28, y + 8), c(front - .5, low - 1.5), c(front + .5, low + 6), (45, low - 6), (47, -66), (41, -82), (23, -92.5)], 'hair', ([c(x - 3, y - 6), (30, y + 1), c(50, y + 4), c(48, low + 10), c(x, y + 4)], 'hair_sh'), ([c(20, -86), (30, -82), c(40, -68), (36, -68), c(22, -81)], 'hair_lt'))
    draw_band_at(p, h, (-7, -82), [c(-5, -89), (1, -96), (9, -100), c(24, -93)], [(12, -92), c(2, -84)]); return p.out

def draw_band_at(p, h, jewel, over, under):
    """The band between its upper edge ``over`` and its lower edge ``under``, with the jewel and ribbon."""
    x, y = jewel; p.shape(over + under, 'gold'); p.shape([c(x - 5, y + 6), c(x - 8, y + 27), c(x - 4, y + 24.5), c(x - .7, y + 28), c(x + 2.2, y + 6)], 'gold')
    p.disc(x, y, h.jewel * .88, h.jewel * .88, 'gold', p.line); p.disc(x, y, h.jewel * .45, h.jewel * .45, 'gem', p.line * .7)

def draw_side_eye(p, f, x):
    """The eye from the side: the lid comes to the front, and the iris is a narrow oval at its front edge."""
    y, o, w = f.eye_y, f.eye_open, f.eye_width * .39; back, top, front = (x - w, y - f.eye_tilt), (x + w * .15, y - o * .56), (x + w * .95, y - o * .2); low = (x + w * .7, y + o * .58)
    d = smooth([back, top, front], False) + f' L{low[0]:.2f} {low[1]:.2f} Q{x - w * .2:.2f} {y + o * .5:.2f} {back[0]:.2f} {back[1]:.2f} Z'; Pen.count += 1; k = f'k{Pen.count}'; ix = x + w * .55
    p.out.append(f'<path d="{d}" fill="{C["white"]}" stroke="{C["white"]}" stroke-width=".6"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">')
    p.disc(ix, y, f.iris * .56, f.iris * 1.05, 'iris', 1.1); p.disc(ix + .5, y, f.iris * .26, f.iris * .5, INK); p.out.append('</g>'); p.disc(ix + .2, y - f.iris * .45, .9, 1.2, '#fff')
    p.mark([back, top, front], width=p.line * .95); p.mark([back, (back[0] - f.lash, back[1] - f.lash * .55)], width=p.line * .85)

def draw_head_back(a):
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .8, a.fine * u); W, e, n = -h.back, h.length, h.points
    half = [(20, -96.5), (41, -80), (W - 5, -56), (W, -32), (W - 4, -13), (W - 10, e - 1), c(W - 18, e - n), (W - 26, e + 1.5), c(W - 34, e - n + .5), (W - 43, e + 2.5), c(5, e - n + 1)]
    p.shape([(0, -100.5)] + half + [(0, e + 3)] + [((c(-q[0], q[1])) if len(q) > 2 else (-q[0], q[1])) for q in half[::-1]], 'hair', ([c(-60, -13)] + [q for x in range(-44, 45, 22) for q in ((x, -11), c(x + 11, -20))][:-1] + [c(60, -13), c(60, 10), c(-60, 10)], 'hair_sh'))
    p.shape([(-36, -49), (-33, -60), (-10, -66), (14, -66), (28, -69), (30, -64), (12, -55), (-14, -54), (-30, -47)], 'hair_lt', line=False)
    t = h.band; p.shape([c(-37, -80), (-22, -94), (0, -100), (22, -94), c(37, -80), c(34, -76), (20, -88), (0, -100 + t), (-20, -88), c(-34, -76)], 'gold'); p.disc(39, -78, 4.4, 6.5, 'gold', p.line); return p.out
