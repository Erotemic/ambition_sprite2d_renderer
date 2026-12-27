"""Alice's eyes, brows and mouth, and what they can express.

An eye goes from its OUTER corner to its INNER corner. The upper lid is a tapered stroke over that line, with a
wing at the outer corner. The white is the space between the lids. Shapes were measured on the reference sheet.
Units: head units (alice_head). ``u`` runs 0 at the outer corner to 1 at the inner corner.
"""
import math
from dataclasses import dataclass, replace
from alice_head import C, INK, Pen, c, smooth

@dataclass(frozen=True)
class Face:
    # eyes
    eye_open: float = 1.0     # 0 is closed (the upper lid comes down), 1.25 is wide
    squint: float = 0.0       # the lower lid comes up: .3 is a smile in the eyes, 1 is closed and happy
    lid_tilt: float = 0.0     # + lowers the inner end of the upper lid (angry), - lowers the outer end (sad)
    look: float = 0.0         # -1 toward her back, +1 toward her front
    look_y: float = 0.0       # + is down
    iris: float = 4.7
    lid: float = 2.6          # thickness of the upper lid at its middle
    wing: float = 1.0         # length of the wing
    eye_y: float = -41.1
    # brows
    brow_lift: float = 0.0
    brow_angle: float = 0.0   # + lowers the inner end (angry), - lifts it (worried)
    brow_skew: float = 0.0    # + lifts the near brow and lowers the far brow (a doubt)
    brow_thick: float = 1.0
    # mouth
    mouth_y: float = -15.5
    mouth_width: float = 16
    smile: float = 2.6        # - is a frown
    smirk: float = 1.6        # + lifts the front corner only
    mouth_open: float = 0.0   # height of the opening
    teeth: float = 0.0        # 0..1: a band of upper teeth, 1 is clenched
    lips: float = .55
    # the head
    jaw: float = 0
    cheek: float = 0
    nose_y: float = -27
    nose_length: float = 12
    nose_out: float = 5
    back: float = -16
    front: float = 41.2
    chin_x: float = 18
    chin_width: float = 13

#: What each expression changes.
EXPRESSIONS = {
    'calm': dict(),
    'amused': dict(smirk=3.4, smile=2.8, squint=.12, brow_skew=1.4, eye_open=.95),
    'happy': dict(squint=.97, smile=4, smirk=0, mouth_open=8.5, mouth_width=17, teeth=.45, brow_lift=2),
    'determined': dict(brow_angle=3.2, brow_lift=-1.2, lid_tilt=1.5, eye_open=.9, squint=.1, smile=-.8, smirk=0, mouth_width=12),
    'angry': dict(brow_angle=4.6, brow_lift=-1.4, lid_tilt=2.6, eye_open=.86, squint=.18, smile=-2.2, smirk=0, mouth_open=5.5, mouth_width=15, teeth=1),
    'surprised': dict(eye_open=1.3, brow_lift=4.2, iris=4.2, smile=0, smirk=0, mouth_open=7.5, mouth_width=8),
    'worried': dict(brow_angle=-3.4, brow_lift=1.2, lid_tilt=-1.4, smile=-1.8, smirk=0, mouth_width=11, look=-.3),
    'pained': dict(eye_open=.3, squint=.42, brow_angle=3.8, brow_lift=-1.6, smile=-2.4, smirk=0, mouth_open=5, mouth_width=14, teeth=1),
    'thinking': dict(look=.75, look_y=-.7, brow_skew=2.6, smile=-.4, smirk=-1.2, mouth_width=11),
    'asleep': dict(eye_open=0, brow_lift=.6, smile=1.4, smirk=0, mouth_width=10),
}

# ---- tapered strokes --------------------------------------------------------

def curve(pts, steps=7):
    """Places along the smooth line through ``pts``."""
    import re
    d = smooth(pts, False); out = [tuple(pts[0][:2])]; now = pts[0][:2]
    for m in re.findall(r'C(\S+) (\S+) (\S+) (\S+) (\S+) (\S+)', d):
        a, b, e = [(float(m[i]), float(m[i + 1])) for i in (0, 2, 4)]
        for k in range(1, steps + 1):
            t = k / steps; w = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3; out.append(tuple(w[0] * now[q] + w[1] * a[q] + w[2] * b[q] + w[3] * e[q] for q in (0, 1)))
        now = e
    return out

def stroke(pts, half, steps=7, caps=(True, True)):
    """The outline of a line through ``pts`` that is ``half[i]`` wide on each side at point i, with round ends."""
    line = curve(pts, steps); n = len(pts) - 1; w = []
    for i in range(len(line)):
        k = min(int(i / steps), n - 1); t = i / steps - k; a, b = half[k], half[k + 1]; g = lambda q: 0 if q in (0, n) else (half[q + 1] - half[q - 1]) / 2      # no steps in the width
        ga, gb = (g(k) if k else b - a), (g(k + 1) if k + 1 < n else b - a); w.append((2 * t ** 3 - 3 * t * t + 1) * a + (t ** 3 - 2 * t * t + t) * ga + (3 * t * t - 2 * t ** 3) * b + (t ** 3 - t * t) * gb)
    norm = []
    for i in range(len(line)):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; h = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; norm.append((-(b[1] - a[1]) / h, (b[0] - a[0]) / h))
    left = [(x + n_[0] * r, y + n_[1] * r) for (x, y), n_, r in zip(line, norm, w)]; right = [(x - n_[0] * r, y - n_[1] * r) for (x, y), n_, r in zip(line, norm, w)]
    def cap(i, sign):
        (x, y), (nx, ny), r = line[i], norm[i], w[i]; tx, ty = ny * sign, -nx * sign
        return [(x + r * (nx * math.cos(g) * sign + tx * math.sin(g)), y + r * (ny * math.cos(g) * sign + ty * math.sin(g))) for g in (math.pi * k / 8 for k in range(1, 8))]
    return left + (cap(-1, 1) if caps[1] else []) + right[::-1] + (cap(0, -1) if caps[0] else [])

def poly(p, pts, fill, extra=''):
    p.out.append('<path d="M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in pts) + f' Z" fill="{C.get(fill, fill)}" {extra}/>')

# ---- eyes -------------------------------------------------------------------

UP = ((0, .2), (.14, .62), (.32, .92), (.5, 1), (.68, .9), (.85, .52), (1, 0))      # the arch of the upper lid, 1 at its top
LOW = ((0, 0), (.17, .62), (.38, .95), (.6, .96), (.84, .56), (1, .05))                # and of the lower lid
THICK = (.74, .8, .96, 1, 1, .84, .62)

def draw_eye(p, f, outer, inner, wing=1.0, iris_x=1.0, bias=.06, cut=None):
    """``outer`` and ``inner`` are the corners. ``iris_x`` makes the iris narrower on a turned eye. ``bias`` is where the iris rests, toward the inner corner."""
    s = 1 if inner[0] > outer[0] else -1; W = abs(inner[0] - outer[0]); span = 8.5; up, low = -4.1 + span * f.eye_open, 4.1 - span * f.squint
    base = lambda t: (outer[0] + (inner[0] - outer[0]) * t, outer[1] + (inner[1] - outer[1]) * t)
    tilt = lambda t: f.lid_tilt * (t - .45) * 1.6 * (1 if f.eye_open > .2 else 0); shut = up + low < 1.6
    if shut: up = low = (up - low) / 2; low = -up
    hi = [(base(t)[0], base(t)[1] - a * up + tilt(t) * min(1, 4 * t * (1 - t) + .25)) for t, a in UP]; lo = [(base(t)[0], base(t)[1] + a * low) for t, a in LOW]
    if not shut:
        white = curve(hi) + curve(lo)[::-1]; Pen.count += 1; k = f'k{Pen.count}'; d = 'M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in white) + ' Z'
        p.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath>'); poly(p, white, 'white'); m = base(.5); x, y = m[0] + s * W * bias + f.look * W * .17, m[1] - .6 + f.look_y * 1.6; r = f.iris
        p.out.append(f'<g clip-path="url(#{k})">'); p.disc(x, y, r * iris_x, r, INK); p.disc(x, y, (r - .85) * iris_x, r - .85, 'iris'); p.disc(x, y + .1, r * .4 * iris_x, r * .4, INK)
        p.out.append('</g>'); p.disc(x + 1.25 * iris_x, y - r * .42, 1.2 * iris_x, 1.2, '#ffffff')
    lid(p, f, hi, [t * (.72 if shut else 1) for t in THICK], s, wing)

def lid(p, f, hi, thick, s, wing):
    """The upper lid and its wing as one shape. ``hi`` is its lower edge from the outer corner, ``s`` is the way inward."""
    top = [(x, y - f.lid * t) for (x, y), t in zip(hi, thick)]; end, h = hi[-1], f.lid * thick[-1] * .5; ox, oy = hi[0]
    cap = [(end[0] + s * h * math.sin(g), end[1] - h + h * -math.cos(g)) for g in (math.pi * k / 6 for k in range(1, 6))]
    if not wing: poly(p, curve(top) + cap + curve(hi)[::-1], INK, f'stroke="{INK}" stroke-width=".5" stroke-linejoin="round"'); return
    q = f.wing * wing; tip = (ox - s * 4.0 * q, oy - 2.0 * q)
    upper = curve([tip, (ox - s * 1.9 * q, oy - 2.3 * q), (ox + s * 1.0, oy - f.lid * thick[0] - .5)] + top[1:])
    poly(p, upper + cap + curve(hi)[::-1] + [(ox - s * .15, oy + 1.5), (ox - s * .9, oy + 1.5)], INK, f'stroke="{INK}" stroke-width=".9" stroke-linejoin="round"')

def draw_side_eye(p, f, x=20.0):
    """From the side: a wedge that opens to the front. The iris is a tall oval at the open end."""
    y = f.eye_y - .5; up, low = -4.6 + 9.1 * f.eye_open, 7.2 - 11.5 * f.squint; shut = up + low * .6 < 1.6 or f.squint > .75; w = 15.0
    if shut: up = 1.5 if f.squint > .6 else -2.2
    t = f.lid_tilt; hi = [(x, y - .2 * max(up, 0)), (x + w * .2, y - up * .32), (x + w * .45, y - up * .42 + t * .2), (x + w * .74, y - up * .33 + t * .5), (x + w, y + .1 + t * .8)]
    if not shut:
        foot = (x + w * .76, y + low); white = curve(hi) + curve([(x + w * .89, y + 1), (x + w * .87, y + low * .55), foot]) + curve([foot, (x + w * .42, y + low * .72), (x + w * .14, y + low * .2), (x, y)]); Pen.count += 1; k = f'k{Pen.count}'; d = 'M' + ' L'.join(f'{a:.2f} {b:.2f}' for a, b in white) + ' Z'
        p.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath>'); poly(p, white, 'white'); ix, iy = x + w * .755 + f.look * 1.6, y + 2.6 + f.look_y * 1.4; r = f.iris
        p.out.append(f'<g clip-path="url(#{k})">'); p.disc(ix, iy, r * .66, r * 1.05, INK); p.disc(ix, iy, r * .66 - .75, r * 1.05 - .85, 'iris'); p.disc(ix + 1.7, iy, r * .3, r * .5, INK); p.out.append('</g>'); p.disc(ix + .1, iy - r * .5, .75, 1.1, '#ffffff')
    lid(p, f, hi, [k * (.75 if shut else 1) for k in (.8, .96, 1.04, 1, .72)], 1, 1.2)

def draw_brow(p, f, tail, head, near=True):
    """A tapered stroke from its thin tail (outer) to its round head (inner)."""
    k = f.brow_skew * (1 if near else -.8); X = lambda t: tail[0] + (head[0] - tail[0]) * t; Y = lambda t, a: tail[1] + (head[1] - tail[1]) * t - a - f.brow_lift - k + f.brow_angle * (t - .35) * 1.25
    poly(p, stroke([(X(0), Y(0, 0)), (X(.2), Y(.2, 1.55)), (X(.46), Y(.46, 2.3)), (X(.75), Y(.75, 1.5)), (X(1), Y(1, 0))], [q * f.brow_thick for q in (.55, 1.25, 1.8, 1.85, 1.65)]), 'hair_sh')

# ---- mouth ------------------------------------------------------------------

def draw_mouth(p, f, x, turn=1.0):
    """Closed: one line. Open: a dark shape with teeth above and a tongue below. ``turn`` is its width on a turned face."""
    y, h = f.mouth_y, f.mouth_width / 2 * turn; back, front = (x - h, y - f.smile * .5), (x + h, y - f.smile * .5 - f.smirk); low = y + f.smile * .55; line = p.line * .82
    top = [back, (x - h * .4, low - f.smile * .1), (x + h * .35, low - f.smile * .1 - f.smirk * .35), front]
    if f.mouth_open > .5:
        o = f.mouth_open; under = [front, (x + h * .62, y + o * .62 - f.smirk * .3), (x + h * .05, y + o), (x - h * .6, y + o * .62), back]; pts = curve(top) + curve(under)[1:]; Pen.count += 1; k = f'k{Pen.count}'
        d = 'M' + ' L'.join(f'{a:.2f} {b:.2f}' for a, b in pts) + ' Z'; p.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath><path d="{d}" fill="#5c1a2b"/><g clip-path="url(#{k})">')
        if f.teeth: t = o * (.34 if f.teeth < .9 else 1.1); poly(p, curve(top) + [(front[0], front[1] + t), (x, low + t), (back[0], back[1] + t)], 'white')
        if f.teeth < .9: p.disc(x + h * .05, y + o * 1.02, h * .6, o * .38, '#d8707a')
        p.out.append('</g>')
        if f.teeth >= .9: p.mark([(x - h * .7, y + o * .38), (x, y + o * .48), (x + h * .75, y + o * .34 - f.smirk * .4)], width=line * .5)
        p.out.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{line}"/>'); return
    if f.smile > .5: poly(p, curve([(back[0] + h * .45, back[1] + f.smile * .55), (x - h * .1, y - 1.7), (x + h * .2, y - 1.5), (front[0] - h * .3, front[1] + 1.1)]) + curve(top)[::-1][3:-5], 'lip', f'opacity="{f.lips}"')
    poly(p, stroke(top, [line * .42, line * .55, line * .55, line * .42]), INK)
    p.mark([(x - 1.6, y + 5.6), (x + .8, y + 6.1), (x + 3, y + 5.5)], 'skin_sh', p.line * .5)

def draw_side_mouth(p, f, x=31.5, edge=41.6):
    y, q = f.mouth_y, f.smile * .45 + f.smirk * .3; line = p.line * .82
    if f.mouth_open > .5:
        o = f.mouth_open; pts = curve([(x + 1, y - q), (x + 5, y - .4), (edge, y - .6)]) + curve([(edge - 1.2, y + o * .75), (x + 5, y + o * .72), (x + 1, y - q)]); poly(p, pts, '#5c1a2b')
        if f.teeth: poly(p, curve([(x + 2, y - q * .7), (x + 5, y - .4), (edge, y - .6)]) + [(edge - .3, y + o * .28), (x + 4, y + o * .28)], 'white')
        p.mark([(edge - 1.4, y + o * .75), (x + 5, y + o * .72), (x + 1, y - q), (x + 5, y - .4), (edge - .2, y - .6)], width=line); return
    poly(p, stroke([(x, y - q), (x + 4, y + f.smile * .22), (edge - 1.2, y + f.smile * .12)], [line * .42, line * .55, line * .5]), INK)
