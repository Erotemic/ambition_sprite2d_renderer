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

from ....authoring.recolour import is_mark
from .._cast.palette import C, register

# ---- measures ---------------------------------------------------------------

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
    face: object = None      # face.Face
    hair: Hair = field(default_factory=Hair)
    body: Body = field(default_factory=Body)
    coat: Coat = field(default_factory=Coat)
    boots: Boots = field(default_factory=Boots)
    line: float = .78      # contour, in rig units
    fine: float = .5       # marks inside a shape

INK = '#14152b'
register(skin='#f4bf94', skin_sh=None, hair='#242565', hair_sh=None, hair_lt='#4150b8', gold='#f2b23a', gold_sh=None,
         gem='#92e6f2', knit='#99253c', knit_sh=None, coat='#1f7a86', coat_sh=None, lining='#0e4650', lapel='#7acfc2', lapel_sh=None,
         cuff='#6d5590', cuff_sh=None, trousers='#36334a', trousers_sh=None, trousers_far=None, boot_far=None, cuff_far=None, boot='#932b45', boot_sh=None, sole='#2c2a3b',
         leather='#a5582f', leather_sh=None, iris='#60402a', iris_lt='#8a6040', white='#fdf8f2', lip='#c8706a', paper='#f7efd9', red='#c8343f')

# ---- pen --------------------------------------------------------------------

def c(x, y): return (x, y, True)          # a corner; a plain (x, y) is on a smooth curve
def smooth(pts, closed=True):
    """A path through ``pts``."""
    n = len(pts); before, after, hypot = [], [], math.hypot         # the handles of each point: toward the last point and toward the next one
    for j, b in enumerate(pts):
        a, d, bx, by = pts[j - 1], pts[(j + 1) % n], b[0], b[1]
        if len(b) > 2 or (not closed and j in (0, n - 1)):
            before.append((bx + (a[0] - bx) / 3, by + (a[1] - by) / 3)); after.append((bx + (d[0] - bx) / 3, by + (d[1] - by) / 3)); continue
        # The tangent at b leans toward its SHORT side: for points on a circle, however uneven, it is exactly the circle's.
        ax, ay, dx, dy = bx - a[0], by - a[1], d[0] - bx, d[1] - by; l1, l2 = hypot(ax, ay) or 1e-6, hypot(dx, dy) or 1e-6
        x, y = ax / l1 * l2 + dx / l2 * l1, ay / l1 * l2 + dy / l2 * l1; h = hypot(x, y) or 1; m, k = l2 * .352 / h, l1 * .352 / h
        before.append((bx - x * k, by - y * k)); after.append((bx + x * m, by + y * m))
    out = ['M%.2f %.2f' % (pts[0][0], pts[0][1])]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; e = pts[j]; out.append('C%.2f %.2f %.2f %.2f %.2f %.2f' % (*after[i], *before[j], e[0], e[1]))
    return ' '.join(out) + (' Z' if closed else '')

#: How strong a shade is on its own colour: 0 is none, 1 is the full dark colour. The hair needs its bands.
SHADE = dict(hair_sh=.8, hair_lt=1, red=1, skin_sh=.42, coat_sh=.4, boot_sh=.35, trousers_sh=.35, cuff_sh=.4, knit_sh=.5, lapel_sh=.45, leather_sh=.6)
def mix(a, b, k):
    a, b = C.get(a, a), C.get(b, b); return '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}' for i in (1, 3, 5))

def shaded(d, fill, shade, k):
    """A path in ``mix(fill, shade, k)``. Two marks (``recolour``) have no mix: one is then drawn over the other, with ``k`` as its opacity."""
    a, b = C.get(fill, fill), C.get(shade, shade)
    if a != b and 0 < k < 1 and (is_mark(a) or is_mark(b)): return f'<path d="{d}" fill="{a}"/><path d="{d}" fill="{b}" fill-opacity="{k}"/>'
    return f'<path d="{d}" fill="{mix(fill, shade, k)}"/>'

class OnFace:
    """What is drawn inside is cut to the outline of the face, and the outline is drawn again over it. So no eye,
    brow or mouth can leave her face, whatever the expression."""
    def __init__(self, p, outline): self.p, self.d = p, smooth(outline)
    def __enter__(self): Pen.count += 1; self.p.out.append(f'<clipPath id="k{Pen.count}"><path d="{self.d}"/></clipPath><g clip-path="url(#k{Pen.count})">')
    def __exit__(self, *_): self.p.out.append(f'</g><path d="{self.d}" fill="none" stroke="{INK}" stroke-width="{self.p.line}"/>')

class Pen:
    """Makes SVG. ``line`` and ``fine`` are widths in the units of the part."""
    count = 0
    def __init__(self, line, fine): self.line, self.fine, self.out = line, fine, []
    def shape(self, pts, fill, *shades, line=True):
        """A closed shape. A shade is ``(points, colour)`` and stays inside."""
        d = smooth(pts); Pen.count += 1; k = f'k{Pen.count}'
        self.out.append(f'<path d="{d}" fill="{C.get(fill, fill)}"/>')
        if shades:
            self.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">' + ''.join(shaded(smooth(p), fill, f, SHADE.get(f, .45)) for p, f in shades) + '</g>')
        if line: self.out.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{self.line}"/>')
    def mark(self, pts, colour=INK, width=None):
        self.out.append(f'<path d="{smooth(pts, False)}" fill="none" stroke="{C.get(colour, colour)}" stroke-width="{width or self.fine}"/>')
    def disc(self, x, y, rx, ry, fill, line=0):
        self.out.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{C.get(fill, fill)}"' + (f' stroke="{INK}" stroke-width="{line}"' if line else '') + '/>')

# ---- head -------------------------------------------------------------------

def draw_far_hair(p, f, h):
    p.shape([c(2, -84), c(2, -100.4), (10, -100), (26, -95.5), (h.front - 12, -80), (h.front - 2, -54), (h.front, -34), (h.front - 4, -14), (h.front - 9, h.length - 5), c(h.front - 12.5, h.length - 10),
             (h.front - 15, h.length - 5.5), c(f.front - 9, -14), (f.front - 4, -32), c(f.front - 6, -56)], 'hair',
            ([c(f.front - 4, -60), (f.front + 6, -34), (f.front + 4, -8), c(f.front - 9, -8), c(f.front - 9, -60)], 'hair_sh'))

def draw_face(p, f, h):
    b, r, jaw = f.back, f.front, f.jaw
    outline = [c(h.part_x, h.part_y - 4), (b + 3, -58), (b, -38), (b + 3, -19 + jaw), (b + 14, -6 + jaw), (f.chin_x - f.chin_width * .5, -1),
               (f.chin_x + 2, 0), (f.chin_x + f.chin_width * .7, -3), (r - 7, -13), (r - 1 + f.cheek, -25), (r + f.cheek, -32), (r - 3, -42), c(r - 1, -56), c(r - 6, -70)]
    p.face = outline; p.shape(outline, 'skin',
            ([c(b, -75), c(b + 3, -50), (h.part_x + 4, h.part_y + 7), (20, h.fringe_low - 3), c(r + 6, h.fringe_low + 4), c(r + 6, -75)], 'skin_sh'),   # under the fringe
            ([c(r + 4, -36), (r - 4, -20), (r - 14, -7), c(f.chin_x + 4, -1), c(f.chin_x + 8, 6), c(r + 8, 4)], 'skin_sh'))                           # the cheek that turns away

def draw_nose(p, f):
    top, base, bridge = f.nose_y - f.nose_length, f.nose_y, 24.5
    tip = bridge + f.nose_out
    p.shape([c(bridge, top), (bridge + 1.5, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), c(tip - 7.5, base + .6), (tip - 5, base - 3), (bridge - 1.2, top + f.nose_length * .55)], mix('skin', 'skin_sh', .4), line=False)
    p.mark([(bridge, top), (bridge + 1.6, top + f.nose_length * .45), (tip, base - 3), (tip - 2, base + 1), (tip - 6.5, base + .6)], width=p.line * .72)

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
    from . import face as F
    f, h, u = a.face, a.hair, 100 / a.body.head        # u: head units in a rig unit
    p = Pen(a.line * u * .7, a.fine * u)
    draw_far_hair(p, f, h); draw_face(p, f, h)
    y = f.eye_y
    with OnFace(p, p.face):
        F.draw_brow(p, f, (-7.3, -51.1), (14.6, -51.9)); F.draw_brow(p, f, (37, -51.6), (26.6, -51.6), near=False)
        F.draw_eye(p, f, (-4.6, y - .4), (14.9, y + 2.3), bias=.06); F.draw_eye(p, f, (36.3, y - .5), (26.8, y + 1.9), wing=0, iris_x=.74, bias=.02)
        draw_nose(p, f); F.draw_mouth(p, f, 20)
    draw_near_hair(p, f, h); draw_fringe(p, f, h); draw_band(p, f, h)
    return p.out


# ---- the front and the side of the same head ---------------------------------
# The two use the measures of ``Face`` and ``Hair``. Only the places that a turn changes are given here.

def draw_head_front(a):
    from . import face as F
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .7, a.fine * u); w, e, n = 30.6, h.length, h.points; W = -h.back
    for s in (-1, 1):                                          # the bob, on each side of the face
        p.shape([c(0, -80), c(0, -100.4), (s * 9, -99.8), (s * 25, -94.5), (s * 41, -80), (s * (W - 5), -56), (s * W, -32), (s * (W - 4), -13), (s * (W - 11), e - 1), c(s * (W - 19), e - n), (s * (W - 27), e + 2), (s * (W - 31), e - n + 2), c(s * 16, e - n), c(s * 16, -60)], 'hair',
                ([c(s * 70, -11), (s * 48, -13), (s * 41, -23), (s * 34, -15), c(s * 24, -14), c(s * 14, -40), c(s * 10, 8), c(s * 70, 8)], 'hair_sh'))
    p.shape([(-46, -44), (-44, -60), c(-35, -76), (-40, -58), (-42, -42), (-45, -41)], 'hair_lt', line=False)
    p.face = [c(-18, -70), (-w + 3, -56), (-w, -38), (-w + 4.5, -19 + f.jaw), (-15, -5.5 + f.jaw), (0, 0), (15, -5.5 + f.jaw), (w - 4.5, -19 + f.jaw), (w, -38), (w - 1, -54), c(26, -70)]
    p.shape(p.face, 'skin',
            ([c(-w, -78), c(-w + 1, -54), (-16, h.part_y + 6), (8, h.fringe_low - 4), c(w + 4, h.fringe_low + 5), c(w + 4, -78)], 'skin_sh'), ([c(w + 3, -40), (w - 4, -20), (12, -4), c(8, 6), c(w + 8, 6)], 'skin_sh'))
    with OnFace(p, p.face):
        for s in (-1, 1):
            F.draw_brow(p, f, (s * 25.4, -51.5), (s * 6.2, -52), near=s < 0); F.draw_eye(p, replace(f, look=f.look * -s), (s * 22.4, f.eye_y - 1.5), (s * 5.7, f.eye_y + 1.5))
    y = f.nose_y; p.shape([c(3.4, y - f.nose_length * .62), (6, y - 3.4), (4.4, y), c(-1.5, y + .6), (2.4, y - 3)], mix('skin', 'skin_sh', .4), line=False); p.mark([(4, y - f.nose_length * .6), (6.4, y - 3.2), (4.6, y + .3), (1.6, y + .3)], width=p.line * .7); p.mark([(-3.4, y - .8), (-2, y + .2)], width=p.line * .6)
    F.draw_mouth(p, f, .5); x, y, low = -18, h.part_y, h.fringe_low
    p.shape([c(x - 6, y - 16), (x - 5, y - 6), c(x, y), (-2, y + 10), c(20, low - 2), c(19.5, low - 6), c(w + 3, low + 1), (w + 4, low - 14), (w - 1, -80), (12, -91), (-6, -92)], 'hair',
            ([c(x - 2, y - 4), (0, y + 4), (18, y + 5), c(40, y + 3), c(42, low + 6), c(10, low + 6), c(x - 4, y + 4)], 'hair_sh'), ([c(-4, -78), (8, -80), (22, -76), c(28, -70), (16, -73), c(1, -73)], 'hair_lt'))
    draw_band_at(p, h, (-32, -82), [c(-28, -87), (-15, -96), (0, -100), (18, -97), c(35, -86.5), (20, -90.5), (1, -100 + h.band), (-13, -96 + h.band), c(-24, -82)], []); return p.out

def draw_head_side(a):
    from . import face as F
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .7, a.fine * u); e, n = h.length, h.points; front = 39; base = f.nose_y + 1; tip = front + 1 + f.nose_out
    p.face = [c(17, -70), (8, -48), (6, -32), c(14, -5), c(15, -1 + f.jaw * .5), (24, 1), (32.4, 1.2), (38, -4), (40.8, -13), c(front + 2.2, base + 2), (tip - 1, base), (tip, base - 3.6), (front + 2, base - 9), (front, -44), c(front, -60)]
    p.shape(p.face, 'skin',
            ([c(14, -76), c(12, -56), (20, h.part_y + 7), c(front + 3, h.fringe_low + 4), c(front + 3, -76)], 'skin_sh'), ([c(9, -12), (18, -4), (32, -3), c(32, 6), c(8, 6)], 'skin_sh'))
    with OnFace(p, p.face): F.draw_brow(p, f, (15.4, -50.9), (33.9, -51.4)); F.draw_side_eye(p, f); F.draw_side_mouth(p, f)
    p.shape([c(17, -68), (8, -50), (6, -32), c(14, e - 5), (4, e - 2), c(-7, e - 4), (-24, e + 5), c(-34.5, e - 2.5), (-42, e + 1.5), (h.back + 2, -16), (h.back - 2, -36), (-50, -66), (-31, -90), (-6, -99), c(8, -99), c(16, -84)], 'hair',
            ([c(-64, -12), (-46, -8), c(-35, -16), (-22, -8), c(-8.5, -21), (0, -14), c(9, -12), c(16, 8), c(-60, 10)], 'hair_sh'), ([(-46, -52), (-44, -64), (-28, -81), c(-26, -76), (-36, -56), (-42, -50)], 'hair_lt'))
    x, y, low = 17.5, h.part_y, h.fringe_low
    p.shape([c(7, -89), (9, -78), c(x, y), (28, y + 8), c(front - .5, low - 1.5), c(front + .5, low + 6), (45, low - 6), (47, -66), (41, -82), (23, -92.5)], 'hair', ([c(x - 3, y - 6), (30, y + 1), c(50, y + 4), c(48, low + 10), c(x, y + 4)], 'hair_sh'), ([c(20, -86), (30, -82), c(40, -68), (36, -68), c(22, -81)], 'hair_lt'))
    draw_band_at(p, h, (-7, -82), [c(-5, -89), (1, -96), (9, -100), c(24, -93)], [(12, -92), c(2, -84)]); return p.out

def draw_band_at(p, h, jewel, over, under):
    """The band between its upper edge ``over`` and its lower edge ``under``, with the jewel and ribbon."""
    x, y = jewel; p.shape(over + under, 'gold'); p.shape([c(x - 5, y + 6), c(x - 8, y + 27), c(x - 4, y + 24.5), c(x - .7, y + 28), c(x + 2.2, y + 6)], 'gold')
    p.disc(x, y, h.jewel * .88, h.jewel * .88, 'gold', p.line); p.disc(x, y, h.jewel * .45, h.jewel * .45, 'gem', p.line * .7)

def draw_head_back(a):
    f, h, u = a.face, a.hair, 100 / a.body.head; p = Pen(a.line * u * .7, a.fine * u); W, e, n = -h.back, h.length, h.points
    half = [(20, -96.5), (41, -80), (W - 5, -56), (W, -32), (W - 4, -13), (W - 10, e - 1), c(W - 18, e - n), (W - 26, e + 1.5), c(W - 34, e - n + .5), (W - 43, e + 2.5), c(5, e - n + 1)]
    p.shape([(0, -100.5)] + half + [(0, e + 3)] + [((c(-q[0], q[1])) if len(q) > 2 else (-q[0], q[1])) for q in half[::-1]], 'hair', ([c(-60, -13)] + [q for x in range(-44, 45, 22) for q in ((x, -11), c(x + 11, -20))][:-1] + [c(60, -13), c(60, 10), c(-60, 10)], 'hair_sh'))
    p.shape([(-36, -49), (-33, -60), (-10, -66), (14, -66), (28, -69), (30, -64), (12, -55), (-14, -54), (-30, -47)], 'hair_lt', line=False)
    t = h.band; p.shape([c(-37, -80), (-22, -94), (0, -100), (22, -94), c(37, -80), c(34, -76), (20, -88), (0, -100 + t), (-20, -88), c(-34, -76)], 'gold'); p.disc(39, -78, 4.4, 6.5, 'gold', p.line); return p.out
