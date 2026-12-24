"""Fia's unarmed strikes, painted in the runtime's swing coordinates.

Her power is rotation, so each blow is one: bands of light wind about the line
of the blow and turn as it goes. The half of a band behind the line is thin
and dark, the half in front is wide and hot, so the winding has a round body.

- ``poke`` is a drill about a fist, with a blunt front.
- ``up`` opens as it goes: an open palm. ``down`` is short and wide: a sole.
- ``side``, ``rise`` and ``fall`` are one wide turn: a head of light runs
  round a tilted ring and a second ring turns against it.

The Void has the same windings in black with a white edge. Pieces come off
them, lose their width and end flat on the line of the blow: a projection into
a null space.

+X is ALWAYS out along the resolved volume. The runtime turns and stretches the
whole tile, so nothing here is up or down on the screen. ``fall`` is the exact
transverse mirror of ``rise``, for the existing facing convention. The first
frame shows the blow landed; the last is clear.
"""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from ...authoring.fx_motion import Effect, fade, particles
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.array_curves import smoothstep_between
from ._strike_fx_common import (FRAME_SIZE, ROWS, REACH, AXIS_Y,
    sheet_files, actor_metadata, _frame_meta)
from ._void_combat_art import BLACK, WHITE, GRAY, blade

TARGET_NAME='fia_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
ACTOR_METADATA=actor_metadata(TARGET_NAME,'Fia Void Strike')
RED = (190, 62, 53)
HOT_RED = (255, 176, 141)
DEEP_RED = (112, 20, 28)
BLOOD_RED = (226, 44, 40)
WHITE_HOT = (255, 238, 220)

#: Of a drill: where its tail and its front start, how far they go, its radius
#: at the tail and at its widest, its turns, and its bands.
DRILLS = {
    'poke': dict(tail=60, front=136, run=(34, 30), radius=(8, 24), turns=1.15, bands=3),
    'up': dict(tail=34, front=126, run=(44, 38), radius=(4, 37), turns=.80, bands=3),
    'down': dict(tail=52, front=122, run=(40, 34), radius=(17, 40), turns=.62, bands=3),
}


def pressure_ring(c, center, radius, phase, alpha, *, aspect):
    """Draw a red ring with two open sections."""
    c.ring(center, radius, 3.1, RED, alpha, aspect=aspect, phase=phase,
           count=2, core=HOT_RED)


def _runs(points):
    """The runs of (x, y, depth, width) points on one side of the line, far
    runs first. Neighbours share a point, so a band has no gap at its edge."""
    runs = []
    for j, point in enumerate(points):
        near = point[2] >= 0
        if not runs or runs[-1][0] != near:
            runs.append((near, [points[j - 1]] if runs else []))
        runs[-1][1].append(point)
    return sorted((run for run in runs if len(run[1]) > 1), key=lambda run: run[0])


def _winding(c, points, width, alpha, red):
    """Draw one band that goes round the line of the blow."""
    for near, run in _runs(points):
        path = [(x, y) for x, y, _, _ in run]
        # A band turned edge-on is thin.
        widths = [max(.12, width * w * (.42 + .58 * max(0., z) if near else .30)) for _, _, z, w in run]
        if red:
            if near:
                c.ribbon(path, [w * 1.35 for w in widths], DEEP_RED, alpha * .8)
                c.ribbon(path, widths, BLOOD_RED, alpha, core=WHITE_HOT, core_ratio=.40)
            else:
                c.ribbon(path, widths, DEEP_RED, alpha * .85)
        elif near:
            blade(c, path, widths, alpha)
        else:
            c.ribbon(path, [w * .8 for w in widths], GRAY, alpha * .7)


def orbit(c, center, radii, tilt, head, span, width, alpha, red=True):
    """A band that runs round a tilted ring, thick at its head."""
    points = []
    for j in range(49):
        u = j / 48
        angle = head - span * (1 - u)
        x, y = radii[0] * math.cos(angle), radii[1] * math.sin(angle)
        points.append((center[0] + x * math.cos(tilt) - y * math.sin(tilt),
                       center[1] + x * math.sin(tilt) + y * math.cos(tilt),
                       math.sin(angle), min(1., u * 1.2) ** 1.2 * min(1., (1 - u) / .07 + .15)))
    _winding(c, points, width, alpha, red)


def _drill(c, row, p, red):
    """Bands wound about the line of the blow, with a blunt front."""
    shape = DRILLS[row]
    q = smoothstep(p); a = fade(p, .30, 1.)
    tail = shape['tail'] + shape['run'][0] * q
    front = shape['front'] + shape['run'][1] * q
    small, wide = shape['radius']
    grown = .80 + .30 * q
    hot = 1 - smoothstep(min(1., p / .6))

    def radius(u):
        # Wider to the front, then closed over it: a fist, not a spear.
        cap = math.sqrt(max(0., 1 - max(0., (u - .74) / .26) ** 2))
        return (small + (wide - small) * u ** .8) * (.25 + .75 * cap) * grown

    c.glow((front - 24, AXIS_Y), wide * 1.5, BLOOD_RED if red else WHITE, (.42 if red else .30) * a, aspect=.85)
    bands = shape['bands']
    for b in range(bands):
        points = []
        for j in range(41):
            u = j / 40
            angle = math.tau * (b / bands + shape['turns'] * u - 1.35 * p) + .6
            r = radius(u)
            points.append((tail + (front - tail) * u + 2.5 * math.cos(angle), AXIS_Y + r * math.sin(angle),
                           math.cos(angle), math.sin(math.pi * min(1., u * .94 + .03)) ** .7))
        _winding(c, points, 8.2 * (1 - .62 * p), a, red)
    # The hot place where it lands.
    if red:
        c.ellipse((front - 13, AXIS_Y), 13 * hot + 1, 15 * hot + 1, HOT_RED, .55 * hot)
        c.ellipse((front - 12, AXIS_Y), 7.5 * hot + .5, 9 * hot + .5, WHITE_HOT, hot)
    else:
        c.ellipse((front - 13, AXIS_Y), 10 * hot + 1, 13 * hot + 1, BLACK, .95 * hot)
        c.ellipse((front - 12, AXIS_Y), 5.5 * hot + .5, 7.5 * hot + .5, WHITE, hot)
    return tail, front, wide * grown


def _turn(c, p, red):
    """One wide turn: a head of light goes round a tilted ring."""
    q = smoothstep(p); a = fade(p, .34, 1.)
    center = (90 + 14 * q, AXIS_Y + 2)
    c.glow((center[0] + 18, AXIS_Y), 48, BLOOD_RED if red else WHITE, (.34 if red else .24) * a, aspect=.62)
    for ring, (rx, ry, tilt, start, way, width) in enumerate((
            (76, 33, -.10, -2.65, 1, 12.5), (56, 25, .30, .55, -1, 8.6))):
        rx *= .90 + .14 * q; ry *= .88 + .20 * q
        head = start + way * (2.75 + 2.3 * q)
        span = 3.7 - .9 * p
        points = []
        for j in range(49):
            u = j / 48
            angle = head - way * span * (1 - u)
            x, y = rx * math.cos(angle), ry * math.sin(angle)
            points.append((center[0] + x * math.cos(tilt) - y * math.sin(tilt),
                           center[1] + x * math.sin(tilt) + y * math.cos(tilt),
                           # The lower half of a tilted ring is the near one.
                           -math.sin(angle) * (1 if ring == 0 else -1) + .18,
                           min(1., u * 1.25) ** 1.3 * min(1., (1 - u) / .07 + .15)))
        _winding(c, points, width * (1 - .48 * p), a, red)
        if red and p < .7:
            x, y, _, _ = points[-3]
            c.glow((x, y), 9, HOT_RED, .6 * a * (1 - p))
    return 24., center[0] + 74, 34.


def _sparks(c, p, tail, front, span):
    """Bits thrown off along the turn, each bent by it."""
    for part in particles(415, 10):
        age = p - .02 - part.delay * .30
        if age <= 0: continue
        side = 1 if part.tone > .5 else -1
        x = tail + (front - tail) * (.25 + .75 * ((part.spin * 7.3) % 1)) + age * 34 * part.speed
        y = AXIS_Y + side * span * (.55 + .5 * abs(part.spin) % .5) + side * age * 26 * part.speed
        length = 11 * (1 - .6 * p) * (.5 + part.size)
        alpha = fade(p, .4, 1.) * min(1., age * 10)
        c.ribbon([(x - length, y - side * length * .55), (x - length * .4, y - side * length * .12), (x, y)],
                 [.1, 1.7, .1], BLOOD_RED, alpha, core=WHITE_HOT)


def projected(c, p, tail, front, span, *, line=AXIS_Y):
    """Blocks come off the winding, lose their width, and end as lines on the
    line of the blow."""
    for j, part in enumerate(particles(612, 13)):
        age = p - .02 - part.delay * .34
        if age <= 0: continue
        fall = smoothstep(min(1., max(0., (age - .06) / .42)))
        along = (j * .618) % 1
        x = tail + (front - tail) * (.06 + 1.02 * along) + age * 18 * part.speed
        side = 1 if j % 2 else -1
        # Close to the line at the tail, where her own body is.
        y = line + side * span * (.50 + .75 * part.tone) * (.30 + .70 * along) * (1 - fall)
        size = (.55 + .9 * part.size ** 2) * (.55 + .45 * along)
        w = 3.1 * size * (1 + 1.1 * fall)
        h = 3.6 * size * (1 - .88 * fall)
        lean = side * h * .7
        alpha = fade(p, .5, 1.) * min(1., age * 14)
        block = [(x - w + lean, y - h), (x + w + lean, y - h * .7), (x + w - lean, y + h), (x - w - lean, y + h * .7)]
        # Bigger about its own middle: a white edge of one width.
        grow = 1 + 1.1 / max(w, h, 1.)
        c.poly([(x + (px - x) * grow, y + (py - y) * grow) for px, py in block], WHITE, alpha)
        if fall < .8: c.poly(block, BLACK, alpha)


def render_frame(row,i,n,*,red=False):
    p=i/max(1,n-1);c=Effect(FRAME_SIZE,scale=3)
    if p>=1.:return c.finish()
    if row in DRILLS:
        reach=_drill(c,row,p,red)
    elif row in ('rise','fall','side'):
        reach=_turn(c,p,red)
    else:raise ValueError(row)
    (_sparks if red else projected)(c,p,*reach)
    # Fixed-grid atlas: preserve the pivot and clear margins.
    arr=np.array(c.image)
    yy,xx=np.mgrid[:arr.shape[0],:arr.shape[1]]/c.scale
    margin=np.minimum(np.minimum(xx,REACH-xx),np.minimum(yy,FRAME_SIZE[1]-yy))
    arr[...,3]=np.round(arr[...,3]*smoothstep_between(1.,4.,margin)).astype(np.uint8)
    c.image=Image.fromarray(arr)
    im=c.finish()
    return ImageOps.flip(im) if row=='fall' else im


def render_sheet(out_dir, target, metadata, frame):
    out=build_sheet(target=target,rows=ROWS,render_fn=frame,
                    out_dir=Path(out_dir),frame_size=FRAME_SIZE,
                    frame_meta_fn=_frame_meta,auto_crop=False,trim=False,
                    actor_metadata=metadata)
    return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]


def render(out_dir, **opts):
    return render_sheet(out_dir,TARGET_NAME,ACTOR_METADATA,render_frame)
