"""Bob as named parts: each is one picture, a pivot, a place and an angle. The game draws him from these pictures.

The order is ONE rule for all poses: his far arm is behind all of him and his near arm is in front of all of him, with the
tool between them. ``far_grip`` closes round the wrench past the front of his vest. The scarf lies on the near shoulder.
"""
from __future__ import annotations

import math
from dataclasses import replace

from .._alice_v3 import hands
from .._alice_v3.parts import Part, _step, drawn, picture
from . import drawing as B, items
from .drawing import FINE, INK, LINE, c, smooth
from .rig import Placed, Pose

ANKLE_STEP, SCARF_STEP = 3, 6                       # degrees: what bends inside a part moves in small steps
REACH = dict(limb=(-90, -90, 330, 180), hang=(-90, -90, 180, 300), boot=(-190, -40, 400, 380), trunk=(-190, -330, 400, 460), head=(-190, -260, 320, 330), tail=(-290, -290, 580, 580))
DRAPE = dict(quarter=-74, side=-20)                 # the scarf lies over the near sleeve behind this x
#: The handle of the multi-tool in its loop on the belt: its top, and which way it hangs.
BELT = dict(front=(58, 214, 88), quarter=(46, 214, 87), side=(-62, 214, 96), back=(-56, 214, 92))
__all__ = ["figure", "picture"]


def _turned(d):
    return (d + 180) % 360 - 180


def figure(a, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or Pose(); v = Placed(a, view, q); s, out, two = v.s, [], v.both
    if q.two is not None and not two: q = replace(q, hands=(q.hands[0], 'loose'))
    side, back = view == 'side', view == 'back'; names = ('near', 'far')

    def add(track, draw, point, angle=0.0, reach=REACH['limb'], pivot=(0, 0)):
        svg = drawn(a, draw, pivot)
        if svg: out.append(Part(track, svg, point, angle, reach))

    ink = lambda pts: lambda p: p.out.append(f'<path d="{smooth(pts)}" fill="{INK}" stroke="{INK}" stroke-width="{LINE * 2}"/>')

    def cloth(pts, *folds):
        def draw(p):
            p.shape(pts, 'b_cloth', line=False)
            for f in folds: p.shape(f, 'b_cloth_sh', line=False)
        return draw

    def leg(i):
        J, R, n = v.legs[i], v.rest_legs[i], names[i]; H, K, A = R['hip'], R['knee'], R['ankle']; l1, l2 = math.dist(H, K), math.dist(K, A) * .6
        first, second = B.leg_widths(s, getattr(v, 'hips', 1.0), H[0] < 0); g1, g2 = B.way(J['hip'], J['knee']), B.way(J['knee'], J['ankle']); o = 1 if H[0] < 0 and not side else -1
        thigh, shin = B.segment(l1, first, 44, 30), B.segment(l2, second, 30)
        add(f'{n}_thigh_ink', ink(thigh), J['hip'], g1); add(f'{n}_shin_ink', ink(shin), J['knee'], g2)
        add(f'{n}_thigh', cloth(thigh), J['hip'], g1); add(f'{n}_shin', cloth(shin, B.fold(0, o, -10, 1.0), B.fold(l2 * .93, o, -38, 1.15)), J['knee'], g2)
        bend = g2 - B.way(K, A); pitch = _step(_turned(J['pitch'] - bend), ANKLE_STEP); add(f'{n}_boot', lambda p: B.draw_boot(p, v, i, pitch), J['knee'], bend, REACH['boot'], K)

    def hand(i, track=None):
        J = v.arms[i]; g = B.way(J['elbow'], J['wrist']); shape = q.hands[i]
        if shape == 'rest':
            d = _turned(g - 90); d = math.copysign(min(abs(d), 25) * .35 + max(0, abs(d) - 25), d); add(track or f'{names[i]}_hand', lambda p: B.draw_glove(p, v.thumbs[i], s.hand), J['wrist'], d, REACH['hang']); return
        roll = _step(q.rolls[i] if q.rolls[i] is not None else v.rolls[i], 15)
        add(track or f'{names[i]}_hand', lambda p: hands.draw(p, (0, 0), 0, roll, v.sides[i], shape, s.hand, 'b_glove'), J['wrist'], g)

    def sleeve(i):
        J = v.arms[i]; add(f'{names[i]}_sleeve', lambda p: B.draw_sleeve(p, s, math.dist(v.rest_arms[i]['shoulder'], v.rest_arms[i]['elbow'])), J['shoulder'], B.way(J['shoulder'], J['elbow']) - 90, REACH['hang'])

    def forearm(i):
        J, R, n = v.arms[i], v.rest_arms[i], names[i]; add(f'{n}_forearm', lambda p: B.draw_forearm(p, s, math.dist(R['elbow'], R['wrist'])), J['elbow'], B.way(J['elbow'], J['wrist']) - 90, REACH['hang'])
        add(f'{n}_roll', lambda p: B.draw_roll(p, s, math.dist(R['shoulder'], R['elbow'])), J['shoulder'], B.way(J['shoulder'], J['elbow']) - 90, REACH['hang'])

    middle = v.move(v.middle)
    def trunk(track, draw): add(track, draw, middle, q.lean, REACH['trunk'], v.middle)
    n0 = (v.belt[0] * 0 + dict(front=-3, quarter=-14, side=-8, back=0)[view], -6)
    def head(track, draw): add(track, draw, v.move(n0), q.lean * .35 + q.head, REACH['head'], n0)

    def tail():
        top = B.tail_top(v)
        if top: bend = _step(q.scarf * .6, SCARF_STEP); add('scarf_tail', lambda p: B.draw_scarf_tail(p, v, bend), v.move(top), q.scarf * .55, REACH['tail'], top)

    def tool():
        if not v.held: return
        at, g = v.held; n = q.tool; t = _step(q.tail, 4); k = _step(q.kick * 34, 6)
        long = items.LONG.get(n); draw = (lambda p: long(p, t)) if long else (lambda p: items.rivet_gun(p, k)) if n == 'rivet_gun' else items.DRAW[n]
        if n == 'drill' and q.kick: draw = lambda p: items.drill(p, t, round(q.kick * 3) / 3 % 1)
        grip, kw = ((6 - t,), {}) if long else items.HANDLE.get(n, ((), {}))
        add(n, (lambda p: items.forming(p, draw, *grip, **kw)) if q.forming else draw, at, g, items.REACH['long' if long else n])

    def far_arm():
        if q.other:
            J = v.arms[1]; add(q.other, items.DRAW[q.other], v.fist(1), _step(B.way(J['elbow'], J['wrist']) * .25, 5), items.REACH[q.other])
        hand(1); sleeve(1); forearm(1)

    def stowed():
        """The handle of the multi-tool, in a loop on his belt."""
        x, y, g = BELT[view]
        def draw(p): items.handle(p, 12); p.shape(items.rounded([(28, -25), (52, -25), (52, 25), (28, 25)], 4), 'b_belt', ([c(20, 6), c(60, 6), c(60, 40), c(20, 40)], 'b_belt_sh'))
        add('multi_tool', draw, v.move((x, y)), g + q.lean * .4, items.REACH['belt'])

    standing = all(abs(_turned(B.way(J['hip'], J['knee']) - B.way(R['hip'], R['knee']))) < 9 for J, R in zip(v.legs, v.rest_legs)) and abs(q.lean) < 9
    if not back: tail()
    far_arm()
    if back: hand(0); sleeve(0); forearm(0)
    trunk('pelvis_ink', lambda p: B.draw_pelvis(p, v, ink=True, standing=standing)); leg(1); leg(0); trunk('pelvis', lambda p: B.draw_pelvis(p, v, standing=standing))
    trunk('trunk', lambda p: B.draw_torso(p, v))
    trunk('vest', lambda p: B.draw_vest(p, v))
    trunk('neck', lambda p: B.draw_neck(p, v))
    trunk('belt', lambda p: B.draw_belt(p, v))
    trunk('strap', lambda p: B.draw_strap(p, v))
    trunk('satchel', lambda p: B.draw_bag(p, v))
    if q.stowed: stowed()
    if back: tail()
    if side: head('hair', lambda p: B.draw_hair(p, v))
    if two: tool(); hand(1, 'far_grip')
    trunk('scarf', lambda p: B.draw_scarf(p, v)); head('head', lambda p: B.draw_head(p, v))
    if not two: tool()
    if not back:
        sleeve(0)
        if view in DRAPE:
            def drape(p):
                p.out.append(f'<clipPath id="drape"><path d="M-400 -60H{DRAPE[view]}V400H-400Z"/></clipPath><g clip-path="url(#drape)">'); B.draw_scarf(p, v); p.out.append('</g>')
            trunk('scarf_on_shoulder', drape)
        hand(0); forearm(0)
    return out, v
