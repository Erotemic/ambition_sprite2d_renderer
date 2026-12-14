"""Ambient structures batch: cobwebs, icicles, fences, and gates.

A compact, reusable prop batch intended to broaden environmental dressing.
Cobwebs are light scenic overlays; icicles are brittle severable clusters;
wood/iron fences and paired gates are cuttable structural props.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._severable_art import ArtLayer, draw_layers, layer_anchors

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

INK = (46, 35, 36)
WEB = (223, 226, 233)
WEB_SHADOW = (156, 163, 172)
ICE = (193, 229, 244)
ICE_LIGHT = (236, 247, 252)
ICE_SHADOW = (118, 163, 192)
FROST = (245, 251, 255)
WOOD = (132, 92, 58)
WOOD_LIGHT = (191, 146, 98)
WOOD_DARK = (84, 57, 37)
IRON = (101, 108, 116)
IRON_LIGHT = (166, 174, 183)
IRON_DARK = (62, 67, 74)
STONE = (126, 116, 109)
STONE_LIGHT = (172, 160, 150)
STONE_DARK = (84, 76, 71)
MOSS = (95, 113, 83)
BRASS = (183, 140, 82)


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Utility drawing helpers
# ---------------------------------------------------------------------------


def _wood_grain(c, mask, left, right, top, bottom, *, vertical=True, count=8, seed='grain'):
    rng = c.rand(seed, left, right, top, bottom, vertical)
    for i in range(count):
        if vertical:
            x = rng.uniform(left + 1.0, right - 1.0)
            pts = [(x + 0.35 * math.sin(y / 7.0 + i * 0.7), y) for y in range(int(top), int(bottom) + 1, 3)]
        else:
            y = rng.uniform(top + 1.0, bottom - 1.0)
            pts = [(x, y + 0.25 * math.sin(x / 7.0 + i * 0.7)) for x in range(int(left), int(right) + 1, 3)]
        c.put(mask * c.mask(lambda p, pts=pts: p.line(pts, 0.55)), WOOD_LIGHT if i % 2 == 0 else WOOD_DARK, 0.38)


def stone_post_base(c, left, top, right, bottom):
    pts = [(left, top), (right, top), (right - 2.0, bottom), (left + 2.0, bottom)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, STONE)
    c.put(m * c.mask(lambda p: p.line([(left + 1.0, top + 1.0), (right - 1.0, top + 1.0)], 0.7)), STONE_LIGHT, 0.75)
    c.put(m * c.mask(lambda p: p.line([(left + 1.0, bottom - 1.3), (right - 1.0, bottom - 1.3)], 0.9)), STONE_DARK, 0.45)


def wood_post(c, x, top, bottom, *, width=3.8, cap=True):
    pts = [(x - width, top), (x + width, top), (x + width * 0.92, bottom), (x - width * 0.92, bottom)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, WOOD)
    inner = c.mask(lambda p: p.poly([(x - width + 0.8, top + 0.8), (x + width - 0.8, top + 0.8), (x + width - 1.0, bottom - 0.8), (x - width + 1.0, bottom - 0.8)])) * m
    c.put(inner, mix(WOOD, WOOD_LIGHT, 0.42))
    _wood_grain(c, inner, x - width, x + width, top, bottom, count=6, seed=('post', x, top))
    if cap:
        c.put(c.mask(lambda p: p.poly([(x - width - 0.8, top + 1.0), (x + width + 0.8, top + 1.0), (x + width, top - 2.4), (x - width, top - 2.4)])), WOOD_DARK)
        c.put(c.mask(lambda p: p.line([(x - width + 0.3, top - 1.2), (x + width - 0.3, top - 1.2)], 0.65)), WOOD_LIGHT, 0.75)


def wood_rail(c, left, right, y, *, thickness=2.6, slant=0.0):
    pts = [(left, y), (right, y + slant), (right - 0.6, y + thickness + slant), (left + 0.6, y + thickness)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, WOOD)
    inner = c.mask(lambda p: p.poly([(left + 0.8, y + 0.6), (right - 0.8, y + slant + 0.6), (right - 1.1, y + thickness + slant - 0.6), (left + 1.1, y + thickness - 0.6)])) * m
    c.put(inner, mix(WOOD, WOOD_LIGHT, 0.4))
    _wood_grain(c, inner, left, right, y, y + thickness + abs(slant), vertical=False, count=5, seed=('rail', left, y))


def wood_picket(c, x, top, bottom, *, width=2.2):
    pts = [(x - width, top + 2.2), (x, top - 2.0), (x + width, top + 2.2), (x + width * 0.92, bottom), (x - width * 0.92, bottom)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, WOOD)
    inner = c.mask(lambda p: p.poly([(x - width + 0.5, top + 2.5), (x, top - 1.2), (x + width - 0.5, top + 2.5), (x + width - 0.7, bottom - 0.7), (x - width + 0.7, bottom - 0.7)])) * m
    c.put(inner, mix(WOOD, WOOD_LIGHT, 0.45))
    c.put(inner * c.mask(lambda p, x=x, top=top, bottom=bottom: p.line([(x - 0.3, top + 3.0), (x - 0.1, bottom - 0.8)], 0.45)), WOOD_LIGHT, 0.45)


def hinge_plate(c, x, y, *, vertical=True, metal=IRON):
    if vertical:
        m = c.mask(lambda p: p.poly([(x - 0.9, y - 2.2), (x + 0.9, y - 2.2), (x + 0.9, y + 2.2), (x - 0.9, y + 2.2)]))
    else:
        m = c.mask(lambda p: p.poly([(x - 2.2, y - 0.9), (x + 2.2, y - 0.9), (x + 2.2, y + 0.9), (x - 2.2, y + 0.9)]))
    c.put(m, metal)
    c.put(m * c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 0.35)), IRON_LIGHT, 0.9)


def iron_post(c, x, top, bottom, *, width=2.8, cap=True):
    m = c.mask(lambda p: p.poly([(x - width, top), (x + width, top), (x + width, bottom), (x - width, bottom)]))
    c.put(m, IRON)
    c.put(m * c.mask(lambda p, x=x, top=top, bottom=bottom: p.line([(x - 0.8, top + 1.2), (x - 0.8, bottom - 1.0)], 0.55)), IRON_LIGHT, 0.7)
    c.put(m * c.mask(lambda p, x=x, top=top, bottom=bottom: p.line([(x + 0.8, top + 1.2), (x + 0.8, bottom - 1.0)], 0.55)), IRON_DARK, 0.45)
    if cap:
        c.put(c.mask(lambda p: p.poly([(x - width - 0.7, top), (x + width + 0.7, top), (x, top - 2.8)])), IRON_DARK)
        c.put(c.mask(lambda p: p.line([(x - width + 0.4, top - 0.7), (x + width - 0.4, top - 0.7)], 0.55)), IRON_LIGHT, 0.7)


def iron_bar(c, x, top, bottom, *, spear=False):
    m = c.mask(lambda p: p.poly([(x - 0.85, top), (x + 0.85, top), (x + 0.85, bottom), (x - 0.85, bottom)]))
    c.put(m, IRON)
    c.put(m * c.mask(lambda p, x=x, top=top, bottom=bottom: p.line([(x - 0.2, top + 1.0), (x - 0.2, bottom - 1.0)], 0.42)), IRON_LIGHT, 0.8)
    if spear:
        tip = c.mask(lambda p: p.poly([(x - 1.3, top + 0.8), (x, top - 2.8), (x + 1.3, top + 0.8)]))
        c.put(tip, IRON_DARK)
        c.put(tip * c.mask(lambda p, x=x, top=top: p.line([(x - 0.8, top), (x, top - 1.6)], 0.42)), IRON_LIGHT, 0.65)


def iron_rail(c, left, right, y, *, height=1.8):
    m = c.mask(lambda p: p.poly([(left, y), (right, y), (right, y + height), (left, y + height)]))
    c.put(m, IRON)
    c.put(m * c.mask(lambda p: p.line([(left + 0.8, y + 0.45), (right - 0.8, y + 0.45)], 0.42)), IRON_LIGHT, 0.85)


def gate_ring(c, x, y, r=1.2):
    c.put(c.mask(lambda p, x=x, y=y, r=r: p.ellipse(x, y, r, r)), BRASS)
    c.put(c.mask(lambda p, x=x, y=y, r=r*0.55: p.ellipse(x, y, r, r)), (0, 0, 0), 0.0)
    c.put(c.mask(lambda p, x=x, y=y, r=r*0.52: p.ellipse(x, y, r, r)), mix(BRASS, IRON_DARK, 0.45))
    c.put(c.mask(lambda p, x=x, y=y, r=r*0.3: p.ellipse(x, y, r, r)), (0, 0, 0), 0.0)


# ---------------------------------------------------------------------------
# Silk networks
# ---------------------------------------------------------------------------


def _lerp_point(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _bowed(a, b, pull, amount, steps=10):
    """A silk span with its endpoints fixed and a gently bowed middle."""
    return [
        (a[0] + (b[0] - a[0]) * t + pull[0] * amount * 4 * t * (1-t),
         a[1] + (b[1] - a[1]) * t + pull[1] * amount * 4 * t * (1-t))
        for t in (i / steps for i in range(steps + 1))
    ]


def _silk(c, pts, width=0.55, opacity=0.72):
    # A weak grey sheath and a brighter core keep the silk readable against
    # either dark masonry or lighter wall art. Both remain translucent.
    c.put(c.mask(lambda p: p.line(pts, width + .35)), (102, 111, 124), opacity * .27)
    c.put(c.mask(lambda p: p.line(pts, width)), WEB, opacity)


def _web_network(c, hub, rim, levels, *, tag, tears=(), tethers=(), sag=0.0):
    """Connected, weathered orb-web mesh. Every spiral arc meets a spoke.

    The rim can be warped to fit a corner or a wide overhead span. Missing
    arcs are intentional tears; the scaffold and all surviving threads share
    the exact same junction coordinates.
    """
    rng = c.rand('silk network', tag)
    n = len(rim)
    rows = []
    for j, fraction in enumerate(levels):
        row = []
        for i, end in enumerate(rim):
            # Preserve radial order; allow neighboring cells to differ in size.
            t = min(1., fraction + rng.uniform(-.033, .033)) if fraction < 1 else 1.
            row.append(_lerp_point(hub, end, t))
        rows.append(row)
    # Stronger, slightly irregular load-bearing radii.
    for i, end in enumerate(rim):
        pts = [hub, *(row[i] for row in rows)]
        _silk(c, pts, rng.uniform(.48, .70), rng.uniform(.68, .88))
    # The capture spiral bows into each cell instead of looking like polygon
    # outlines. Use the same nodes as the radial threads, including tears.
    for j, row in enumerate(rows):
        for i in range(n):
            if (j, i) in tears:
                continue
            a, b = row[i], row[(i+1) % n]
            mid = _lerp_point(a, b, .5)
            dx, dy = hub[0]-mid[0], hub[1]-mid[1]
            d = math.hypot(dx, dy) or 1.
            pull = (dx/d, dy/d + sag)
            amount = min(2.2, math.dist(a, b)*rng.uniform(.09, .18))
            pts = _bowed(a, b, pull, amount)
            _silk(c, pts, rng.uniform(.30, .49), rng.uniform(.48, .74))
            # Dust caught on some strands, not opaque floating anchor dots.
            if j >= 2 and rng.random() < .23:
                k = rng.randrange(2, 8)
                aa, bb = pts[k-1], pts[k+1]
                _silk(c, [aa, pts[k], bb], .80, .43)
    # Attachment filaments and trailing broken silk are rooted at real nodes.
    for i, endpoint in tethers:
        a = rim[i]
        _silk(c, _bowed(a, endpoint, (0., 1.), .7), .56, .69)
        b = _lerp_point(a, endpoint, .7)
        _silk(c, [b, (endpoint[0]+.7, endpoint[1]+.4)], .27, .45)
    for j, i in tears:
        if j == len(rows)-1:
            a, b = rows[j][i], rows[j][(i+1)%n]
            mid = _lerp_point(a,b,.24)
            _silk(c, _bowed(a, (mid[0], mid[1]+2.2), (.2,1.), .8), .33, .52)
    # A few fine repair threads close to the hub.
    for i in (1, n//3, n//2):
        a, b = rows[0][i], rows[1][(i+1)%n]
        _silk(c, [a, b], .28, .38)


def cobweb_corner_large(c, _k):
    # A corner occupies the upper and left edges, not an isolated fan floating
    # in the middle. The unsupported outer edge curves inward under tension.
    rim = [(3., 3.), (15., 3.), (28., 3.), (44., 3.), (37., 10.),
           (31., 17.), (24., 24.), (17., 30.), (10., 37.), (3., 44.),
           (3., 31.), (3., 18.)]
    _web_network(c, (12., 12.5), rim, (.18, .34, .52, .72, .88, 1.),
                 tag='corner', tears={(4, 4), (5, 5), (5, 7), (3, 8)},
                 tethers=((1, (12., 1.)), (3, (46., 1.)),
                          (9, (1., 46.)), (10, (1., 33.))))


def cobweb_beam_span(c, _k):
    # A stretched, sagging sheet attached along a beam and at its two ends.
    # The off-centre hub and larger cells on the right distinguish it from
    # the compact corner web; the low edge hangs rather than being anchored.
    rim = [(4., 5.), (16., 3.), (30., 4.), (44., 3.), (58., 5.),
           (73., 3.), (91., 5.), (91., 17.), (83., 24.), (72., 32.),
           (57., 37.), (42., 40.), (28., 36.), (16., 29.), (6., 20.)]
    _web_network(c, (36., 16.), rim, (.16, .33, .49, .65, .82, 1.),
                 tag='beam', tears={(4, 8), (5, 8), (5, 10), (4, 12), (5, 13)},
                 tethers=((0, (2., 2.)), (2, (27., 1.)), (3, (44., 1.)),
                          (5, (76., 1.)), (6, (94., 2.)), (7, (94., 11.)),
                          (14, (2., 11.))), sag=.22)
    # Two small loose, curved filaments hang from intact lower junctions.
    _silk(c, _bowed(rim[9], (75., 40.), (-.6, 1.), 1.2), .38, .49)
    _silk(c, _bowed(rim[12], (25., 44.), (.7, 1.), 1.0), .34, .45)


# ---------------------------------------------------------------------------
# Ice growth and material
# ---------------------------------------------------------------------------


def _ice_profile(t, width, length, lean, phase):
    """A tapered frozen drip, with small asymmetric growth ripples."""
    t = np.clip(t, 0., 1.)
    center = lean * t*t + .12*width*np.sin(t*3.2+phase)*np.sin(np.pi*t)
    # A rounded shoulder followed by a narrowing, slightly wavy lower shaft.
    ripple = 1 + .075*np.sin(t*length*1.5+phase) + .04*np.cos(t*length*2.9)
    radius = width * np.power(1-t, 1.02) * ripple
    radius *= .85 + .18*np.exp(-((t-.16)/.15)**2) + .12*np.exp(-t*8)
    return center, radius


def icicle(c, x, top, *, width, length, lean=0.0, phase=0.0):
    """Curved silhouette with transparent blue ice and specular growth bands."""
    ts = np.linspace(0, 1, max(30, int(length*2)))
    centers, radii = _ice_profile(ts, width, length, lean, phase)
    left = [(x+float(s-r), top+float(t)*length) for t,s,r in zip(ts,centers,radii)]
    right = [(x+float(s+r), top+float(t)*length) for t,s,r in zip(ts,centers,radii)]
    m = c.mask(lambda p: p.poly(left + right[::-1]))
    t = np.clip((c.y-top)/length, 0., 1.)
    center, radius = _ice_profile(t, width, length, lean, phase)
    u = np.clip((c.x-x-center)/np.maximum(radius, .07), -1., 1.)
    # Refraction-like cross section: dark rim, narrow bright reflections,
    # cooler translucent core, and a secondary reflected edge.
    stops = [-1., -.83, -.54, -.34, -.12, .22, .57, .84, 1.]
    colors = np.array([(62,120,159), (143,206,230), (209,240,249),
                       (153,211,235), (112,180,215), (139,200,228),
                       (91,158,194), (189,231,246), (76,133,171)])
    paint = np.stack([np.interp(u, stops, colors[:,ch]) for ch in range(3)], axis=-1)
    # Near the mount, air inclusions and frozen runoff turn the ice milky.
    band = .5+.5*np.sin((c.y-top)*2.0 + .8*u*u + phase)
    frosty = np.clip(.58*np.exp(-t*10.) + .13*band*(1-t), 0, .8)
    paint = paint*(1-frosty[...,None]) + np.array((230,244,250))*frosty[...,None]
    opacity = .79 + .17*np.abs(u) + .16*np.exp(-t*9)
    c.paint(m*np.clip(opacity, 0, 1), paint)
    # Narrow broken longitudinal highlights follow the shape rather than
    # drawing one straight white line from the root to the tip.
    def path(frac, start, end):
        ss=np.linspace(start, end, max(4,int(length*(end-start)*2)))
        cc,rr=_ice_profile(ss, width, length, lean, phase)
        return [(x+float(a+frac*b), top+float(s)*length) for s,a,b in zip(ss,cc,rr)]
    for start,end,alpha in ((.045,.28,.9),(.34,.60,.64),(.67,.84,.40)):
        c.put(m*c.mask(lambda p: p.line(path(-.55,start,end), .46)), FROST, alpha)
    # Crosswise ripples and a few cloudy bubbles are sparse and clipped.
    rng=c.rand('ice details',x,top,width,length,phase)
    for frac in (.13,.24,.36,.51):
        s,r=_ice_profile(frac,width,length,lean,phase)
        cy=top+frac*length
        c.put(m*c.mask(lambda p: p.line([(x+s-r*.72,cy-.16),
                    (x+s,cy+.32),(x+s+r*.65,cy-.05)],.38)),ICE_LIGHT,.26)
    for _ in range(5):
        frac=rng.uniform(.07,.65)
        s,r=_ice_profile(frac,width,length,lean,phase)
        bx=x+s+r*rng.uniform(-.35,.45)
        by=top+frac*length
        rr=rng.uniform(.16,.37)
        c.put(m*c.mask(lambda p: p.ellipse(bx,by,rr,rr*1.6)),FROST,.40)


def frost_cap(c, left, right, y, *, depth, roots):
    """Scalloped frozen runoff with a rough, frosted attachment edge."""
    rng=c.rand('ice mantle',left,right,y)
    xs=np.linspace(left,right,int((right-left)*1.5)+1)
    phase=rng.uniform(0,math.tau)
    t=(xs-left)/(right-left)
    edge=(np.sin(xs*.72+phase)*.48 + np.sin(xs*1.61)*.18)
    # Shallower ends, heavier accumulation at the thick icicle roots.
    root_mounds=sum(.9*np.exp(-((xs-rx)/max(2.5,w))**2) for rx,_,w,_,_,_ in roots)
    low=y+1.1+np.sin(np.pi*t)**.55*(depth+edge+root_mounds)
    high=y+.38*np.sin(xs*.67+phase)+.18*np.sin(xs*1.9)
    pts=list(zip(xs,high))+list(zip(xs[::-1],low[::-1]))
    m=c.mask(lambda p:p.poly(pts))
    c.paint(m,c.ramp([(y-1,(230,245,250)),(y+1,(210,236,246)),
                      (y+depth*.58,(156,205,228)),(y+depth+3,(85,148,188))]))
    c.tone(m*(c.noise(('mantle',phase),18,3,2)-.5),.22)
    c.put(m*c.mask(lambda p:p.line(list(zip(xs,high+.55)),.65)),FROST,.85)
    for i in range(0,len(xs)-5,5):
        xx=xs[i]; yy=high[i]+rng.uniform(.5,2.)
        c.put(m*c.mask(lambda p:p.line([(xx,yy),(xx+rng.uniform(.7,2.3),yy+.3)],.48)),FROST,.54)
    for rx,ry,w,_,_,_ in roots:
        # A short frosted streak above each active drip.
        c.put(m*c.mask(lambda p:p.line([(rx-.4*w,y+1.),(rx-.3*w,ry+1.)],.65)),ICE_LIGHT,.59)


# x, top, half-width, length, lean, phase. Individual icicles are separately
# published, with matching cap / icicle joint anchors at their attachment.
_CLUSTER = (
    (12., 10., 3.5, 15., -.8, .3),
    (20., 11., 5.4, 29., -.7, 1.2),
    (29., 10., 3.9, 20., .8, 2.4),
    (37., 10., 6.4, 38., .6, .9),
    (47., 11., 4.4, 23., -.6, 2.1),
    (56., 10., 5.0, 31., 1.1, 3.8),
    (65., 10., 3.3, 17., -.4, 4.2),
)
_FRINGE = (
    (10., 8., 2.5, 11., .3, .4),
    (16., 9., 3.6, 21., -.8, 1.1),
    (24., 9., 4.2, 27., .7, 2.3),
    (32., 8., 2.7, 14., -.3, 3.2),
    (40., 9., 4.0, 23., .8, .3),
    (48., 9., 2.7, 12., -.4, 4.0),
    (56., 9., 4.6, 30., .8, 2.8),
    (65., 9., 3.2, 17., -.4, 1.6),
    (73., 8., 3.8, 23., .6, .4),
    (81., 8., 3.1, 15., -.7, 3.6),
)


def _ice_layers(roots, *, left, right, y, depth):
    def cap(c):
        frost_cap(c,left,right,y,depth=depth,roots=roots)
    joints=tuple((f'joint:icicle_{i}',(x,top)) for i,(x,top,*_) in enumerate(roots))
    layers=[ArtLayer('cap',cap, (('root',((left+right)/2,y+1)),*joints))]
    for i,(x,top,w,length,lean,phase) in enumerate(roots):
        def draw(c,x=x,top=top,w=w,length=length,lean=lean,phase=phase):
            icicle(c,x,top,width=w,length=length,lean=lean,phase=phase)
        layers.append(ArtLayer(f'icicle_{i}',draw,
                    (('root',(x,top)),(f'joint:icicle_{i}',(x,top)))))
    return tuple(layers)


def icicle_cluster_layers(_c):
    return _ice_layers(_CLUSTER,left=6.,right=70.,y=5.,depth=6.5)


def icicle_fringe_layers(_c):
    return _ice_layers(_FRINGE,left=5.,right=87.,y=5.,depth=5.0)


# ---------------------------------------------------------------------------
# Fence and gate layers
# ---------------------------------------------------------------------------


def wood_fence_layers(_c):
    def left_post(c):
        stone_post_base(c, 4.0, 69.0, 20.0, 78.0)
        wood_post(c, 12.0, 25.0, 69.0, width=4.5)
    def panel(c):
        wood_rail(c, 16.0, 84.0, 40.0, thickness=2.8, slant=0.8)
        wood_rail(c, 16.0, 84.0, 55.0, thickness=2.8, slant=-0.6)
        for x in [22.0, 31.0, 40.0, 49.0, 58.0, 67.0, 76.0]:
            wood_picket(c, x, 24.0 + 0.15 * (x % 2), 67.0, width=2.4)
        for x, y in [(18.0, 42.0), (82.0, 57.0)]:
            hinge_plate(c, x, y, vertical=False, metal=WOOD_DARK)
    def right_post(c):
        stone_post_base(c, 80.0, 69.0, 96.0, 78.0)
        wood_post(c, 88.0, 25.0, 69.0, width=4.5)
    return (
        ArtLayer('left_post', left_post, (('root', (12.0, 78.0)),)),
        ArtLayer('panel', panel, (('root', (50.0, 67.0)),)),
        ArtLayer('right_post', right_post, (('root', (88.0, 78.0)),)),
    )


def iron_fence_layers(_c):
    def left_post(c):
        stone_post_base(c, 4.0, 70.0, 20.0, 79.0)
        iron_post(c, 12.0, 22.0, 70.0, width=3.2)
    def panel(c):
        iron_rail(c, 15.0, 85.0, 36.0, height=2.0)
        iron_rail(c, 15.0, 85.0, 55.0, height=2.0)
        for x in [22.0, 30.0, 38.0, 46.0, 54.0, 62.0, 70.0, 78.0]:
            iron_bar(c, x, 24.0, 68.0, spear=True)
    def right_post(c):
        stone_post_base(c, 80.0, 70.0, 96.0, 79.0)
        iron_post(c, 88.0, 22.0, 70.0, width=3.2)
    return (
        ArtLayer('left_post', left_post, (('root', (12.0, 79.0)),)),
        ArtLayer('panel', panel, (('root', (50.0, 68.0)),)),
        ArtLayer('right_post', right_post, (('root', (88.0, 79.0)),)),
    )


def wood_gate_layers(_c):
    def left_post(c):
        stone_post_base(c, 4.0, 72.0, 20.0, 81.0)
        wood_post(c, 12.0, 18.0, 72.0, width=4.6)
    def left_leaf(c):
        wood_rail(c, 16.0, 47.0, 34.0, thickness=2.6, slant=0.6)
        wood_rail(c, 16.0, 47.0, 58.0, thickness=2.6, slant=-0.6)
        for x in [22.0, 29.0, 36.0, 43.0]:
            wood_picket(c, x, 22.0, 70.0, width=2.2)
        hinge_plate(c, 17.5, 40.0, metal=IRON_DARK)
        hinge_plate(c, 17.5, 58.0, metal=IRON_DARK)
    def right_leaf(c):
        wood_rail(c, 49.0, 80.0, 34.0, thickness=2.6, slant=-0.6)
        wood_rail(c, 49.0, 80.0, 58.0, thickness=2.6, slant=0.6)
        for x in [54.0, 61.0, 68.0, 75.0]:
            wood_picket(c, x, 22.0, 70.0, width=2.2)
        hinge_plate(c, 78.5, 40.0, metal=IRON_DARK)
        hinge_plate(c, 78.5, 58.0, metal=IRON_DARK)
        gate_ring(c, 48.7, 48.5, r=1.1)
        gate_ring(c, 47.2, 48.5, r=0.65)
    def right_post(c):
        stone_post_base(c, 76.0, 72.0, 92.0, 81.0)
        wood_post(c, 84.0, 18.0, 72.0, width=4.6)
    return (
        ArtLayer('left_post', left_post, (('root', (12.0, 81.0)),)),
        ArtLayer('left_leaf', left_leaf, (('root', (31.0, 70.0)),)),
        ArtLayer('right_leaf', right_leaf, (('root', (65.0, 70.0)),)),
        ArtLayer('right_post', right_post, (('root', (84.0, 81.0)),)),
    )


def wrought_gate_layers(_c):
    def left_post(c):
        stone_post_base(c, 4.0, 72.0, 20.0, 81.0)
        iron_post(c, 12.0, 16.0, 72.0, width=3.6)
    def left_leaf(c):
        iron_rail(c, 16.0, 47.0, 34.0, height=2.0)
        iron_rail(c, 16.0, 47.0, 60.0, height=2.0)
        for x in [21.0, 28.0, 35.0, 42.0]:
            iron_bar(c, x, 23.0, 70.0, spear=True)
        web = c.mask(lambda p: p.poly([(18.5, 49.0), (31.5, 38.0), (44.5, 49.0), (31.5, 60.0)]))
        c.put(web, mix(IRON, IRON_LIGHT, 0.25), 0.6)
    def right_leaf(c):
        iron_rail(c, 49.0, 80.0, 34.0, height=2.0)
        iron_rail(c, 49.0, 80.0, 60.0, height=2.0)
        for x in [54.0, 61.0, 68.0, 75.0]:
            iron_bar(c, x, 23.0, 70.0, spear=True)
        web = c.mask(lambda p: p.poly([(51.5, 49.0), (64.5, 38.0), (77.5, 49.0), (64.5, 60.0)]))
        c.put(web, mix(IRON, IRON_LIGHT, 0.25), 0.6)
        gate_ring(c, 48.6, 49.0, r=1.0)
        gate_ring(c, 47.3, 49.0, r=0.56)
    def right_post(c):
        stone_post_base(c, 76.0, 72.0, 92.0, 81.0)
        iron_post(c, 84.0, 16.0, 72.0, width=3.6)
    return (
        ArtLayer('left_post', left_post, (('root', (12.0, 81.0)),)),
        ArtLayer('left_leaf', left_leaf, (('root', (31.0, 70.0)),)),
        ArtLayer('right_leaf', right_leaf, (('root', (65.0, 70.0)),)),
        ArtLayer('right_post', right_post, (('root', (84.0, 81.0)),)),
    )


# ---------------------------------------------------------------------------
# Target assembly
# ---------------------------------------------------------------------------


def draw_from(factory, c, _kit, part=None):
    draw_layers(c, factory, part)


PIECES = {
    'incidental_cobweb_corner_large': Piece((0, 0, 48, 48), cobweb_corner_large, px=2.0, traits=('scenery', 'overlay')),
    'incidental_cobweb_beam_span': Piece((0, 0, 96, 48), cobweb_beam_span, px=2.0, traits=('scenery', 'overlay')),
    'incidental_icicle_cluster_large': Piece((0, 0, 76, 52), draw=lambda c, k, part=None: draw_from(icicle_cluster_layers, c, k, part), px=2.0, traits=('scenery', 'ice'), sever_parts=1+len(_CLUSTER), sever_anchors=layer_anchors(icicle_cluster_layers)),
    'incidental_icicle_fringe': Piece((0, 0, 92, 44), draw=lambda c, k, part=None: draw_from(icicle_fringe_layers, c, k, part), px=2.0, traits=('scenery', 'ice'), sever_parts=1+len(_FRINGE), sever_anchors=layer_anchors(icicle_fringe_layers)),
    'fence_wood_picket_section': Piece((0, 0, 100, 80), draw=lambda c, k, part=None: draw_from(wood_fence_layers, c, k, part), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(wood_fence_layers)),
    'fence_iron_section': Piece((0, 0, 100, 82), draw=lambda c, k, part=None: draw_from(iron_fence_layers, c, k, part), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(iron_fence_layers)),
    'gate_wood_picket': Piece((0, 0, 96, 84), draw=lambda c, k, part=None: draw_from(wood_gate_layers, c, k, part), px=2.0, traits=('scenery', 'gate'), sever_parts=4, sever_anchors=layer_anchors(wood_gate_layers)),
    'gate_wrought_iron': Piece((0, 0, 96, 84), draw=lambda c, k, part=None: draw_from(wrought_gate_layers, c, k, part), px=2.0, traits=('scenery', 'gate'), sever_parts=4, sever_anchors=layer_anchors(wrought_gate_layers)),
}

TARGETS = targets(PIECES, {})


# Opt-in source preview adapter for scene authoring. Publication stays unchanged.
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Ambient structure has one idle frame and source density 1-3')
    piece = PIECES[target]
    return draw(target, replace(piece, px=float(density)), {}), SCENE_ASSETS[target]['size']
