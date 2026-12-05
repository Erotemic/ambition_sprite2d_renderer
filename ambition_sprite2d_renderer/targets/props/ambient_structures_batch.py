"""Ambient structures batch: cobwebs, icicles, fences, and gates.

A compact, reusable prop batch intended to broaden environmental dressing.
Cobwebs are light scenic overlays; icicles are brittle severable clusters;
wood/iron fences and paired gates are cuttable structural props.
"""

from __future__ import annotations

import math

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


def _icicle_poly(x, top, width, length, lean=0.0):
    return [
        (x - width, top),
        (x + width, top),
        (x + width * 0.55 + lean, top + length * 0.34),
        (x + lean, top + length),
        (x - width * 0.55 + lean, top + length * 0.34),
    ]


def icicle(c, x, top, *, width=3.0, length=18.0, lean=0.0):
    pts = _icicle_poly(x, top, width, length, lean)
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, ICE)
    inner = c.mask(lambda p: p.poly(_icicle_poly(x - 0.2, top + 0.7, width * 0.76, length - 1.2, lean * 0.84))) * m
    c.put(inner, ICE_LIGHT)
    c.put(m * c.mask(lambda p, x=x, top=top, length=length, lean=lean: p.line([(x - 0.4, top + 1.1), (x + lean * 0.35, top + length - 1.0)], 0.5)), FROST, 0.85)
    c.put(m * c.mask(lambda p, x=x, top=top, width=width, length=length, lean=lean: p.line([(x + width * 0.45, top + 1.0), (x + lean + width * 0.2, top + length * 0.72)], 0.55)), ICE_SHADOW, 0.55)


def frost_cap(c, left, right, y, *, depth=2.5):
    pts = [(left, y + 0.8), (left + 4.0, y), (left + 10.0, y + 0.6), (left + 17.0, y - 0.2), (right - 8.0, y + 0.4), (right, y + 0.8), (right - 1.0, y + depth), (left + 1.0, y + depth)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, FROST)
    c.put(m * c.mask(lambda p: p.line([(left + 1.0, y + 0.9), (right - 1.0, y + 0.9)], 0.45)), ICE_LIGHT, 0.8)
    c.put(m * c.mask(lambda p: p.line([(left + 1.0, y + depth - 0.4), (right - 1.0, y + depth - 0.4)], 0.55)), ICE_SHADOW, 0.35)


def web_thread(c, pts, *, alpha=0.95, blur=0.0, width=0.38, colour=WEB):
    m = c.mask(lambda p, pts=pts, width=width: p.line(pts, width), blur=blur)
    c.put(m, colour, alpha)


def web_anchor_fuzz(c, x, y, r=0.75):
    c.put(c.mask(lambda p, x=x, y=y, r=r: p.ellipse(x, y, r, r), blur=0.18), WEB_SHADOW, 0.25)
    c.put(c.mask(lambda p, x=x, y=y, r=r * 0.7: p.ellipse(x, y, r, r), blur=0.12), WEB, 0.55)


# ---------------------------------------------------------------------------
# Cobweb props
# ---------------------------------------------------------------------------


def cobweb_corner_large(c, _k):
    anchors = [(8.0, 10.0), (42.0, 8.0), (8.0, 42.0)]
    hub = (18.0, 20.0)
    for a in anchors:
        web_thread(c, [a, hub], alpha=0.7, blur=0.06)
        web_anchor_fuzz(c, *a, r=0.9)
    # radial fan
    ring = [(13.0, 15.0), (17.5, 12.8), (23.0, 12.1), (28.2, 13.6), (31.8, 17.0), (33.4, 22.0), (31.7, 28.0), (27.2, 33.2), (21.3, 36.8), (15.8, 38.4), (11.4, 38.6)]
    for p in ring:
        web_thread(c, [hub, p], alpha=0.55, blur=0.04, width=0.34)
    for i in range(len(ring) - 1):
        web_thread(c, [ring[i], ring[i + 1]], alpha=0.48, blur=0.04, width=0.3)
    # dangling and messy edge threads
    for pts in [
        [(18.0, 20.0), (20.0, 26.0), (19.0, 31.0)],
        [(24.0, 14.0), (30.0, 10.0), (38.0, 9.0)],
        [(11.0, 36.0), (7.2, 38.0), (5.5, 42.5)],
        [(28.5, 32.2), (35.0, 36.0), (41.0, 41.0)],
    ]:
        web_thread(c, pts, alpha=0.38, blur=0.05, width=0.28)
    web_anchor_fuzz(c, *hub, r=1.1)


def cobweb_beam_span(c, _k):
    lefts = [(8.0, 14.0), (18.0, 11.0), (32.0, 10.0)]
    rights = [(62.0, 12.0), (76.0, 13.0), (88.0, 16.0)]
    low = [(18.0, 34.0), (32.0, 38.0), (50.0, 40.0), (68.0, 36.0), (80.0, 30.0)]
    for a in lefts + rights + low:
        web_anchor_fuzz(c, *a, r=0.8)
    # Long support threads.
    for p in [(14.0, 13.0), (26.0, 11.2), (40.0, 10.8), (54.0, 10.6), (68.0, 11.6), (82.0, 14.0)]:
        web_thread(c, [p, (50.0, 24.0)], alpha=0.56, blur=0.05, width=0.32)
    for i in range(len(low) - 1):
        web_thread(c, [low[i], low[i + 1]], alpha=0.45, blur=0.05, width=0.28)
    # sagging horizontal threads
    for yoff in (0.0, 3.6, 7.0):
        pts = [(10.0, 16.0 + yoff), (26.0, 18.0 + yoff), (43.0, 19.3 + yoff), (58.0, 18.5 + yoff), (73.0, 17.8 + yoff), (88.0, 18.2 + yoff)]
        web_thread(c, pts, alpha=0.38 if yoff else 0.52, blur=0.06, width=0.26)
    # wispy tails
    for pts in [[(22.0, 36.0), (19.0, 42.0)], [(49.0, 40.0), (50.0, 46.0)], [(76.0, 28.0), (82.0, 36.0)]]:
        web_thread(c, pts, alpha=0.28, blur=0.06, width=0.22)


# ---------------------------------------------------------------------------
# Icicle layers
# ---------------------------------------------------------------------------


def icicle_cluster_layers(_c):
    def cap(c):
        frost_cap(c, 8.0, 68.0, 9.0, depth=4.2)
    def i1(c):
        icicle(c, 19.0, 12.0, width=3.4, length=28.0, lean=-0.8)
        icicle(c, 28.0, 12.0, width=2.2, length=18.0, lean=0.2)
    def i2(c):
        icicle(c, 35.0, 12.0, width=4.0, length=35.0, lean=0.6)
    def i3(c):
        icicle(c, 49.0, 12.0, width=2.9, length=23.0, lean=-0.5)
        icicle(c, 58.0, 12.0, width=3.2, length=30.0, lean=0.9)
    return (
        ArtLayer('cap', cap, (('root', (38.0, 12.0)),)),
        ArtLayer('left_cluster', i1, (('root', (22.0, 35.0)),)),
        ArtLayer('center_spike', i2, (('root', (35.0, 47.0)),)),
        ArtLayer('right_cluster', i3, (('root', (56.0, 42.0)),)),
    )


def icicle_fringe_layers(_c):
    def cap(c):
        frost_cap(c, 6.0, 84.0, 8.0, depth=3.6)
    def left(c):
        for x, w, l, lean in [(16.0, 2.4, 16.0, -0.2), (24.0, 2.9, 21.0, 0.3), (33.0, 2.2, 14.0, -0.4)]:
            icicle(c, x, 11.0, width=w, length=l, lean=lean)
    def mid(c):
        for x, w, l, lean in [(43.0, 3.0, 20.0, 0.2), (52.0, 2.2, 13.0, -0.3), (59.0, 3.4, 26.0, 0.6)]:
            icicle(c, x, 11.0, width=w, length=l, lean=lean)
    def right(c):
        for x, w, l, lean in [(69.0, 2.5, 15.0, -0.25), (77.0, 3.1, 22.0, 0.35)]:
            icicle(c, x, 11.0, width=w, length=l, lean=0.35)
    return (
        ArtLayer('cap', cap, (('root', (44.0, 10.0)),)),
        ArtLayer('left', left, (('root', (24.0, 28.0)),)),
        ArtLayer('middle', mid, (('root', (52.0, 32.0)),)),
        ArtLayer('right', right, (('root', (75.0, 30.0)),)),
    )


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
    'incidental_icicle_cluster_large': Piece((0, 0, 76, 52), draw=lambda c, k, part=None: draw_from(icicle_cluster_layers, c, k, part), px=2.0, traits=('scenery', 'ice'), sever_parts=4, sever_anchors=layer_anchors(icicle_cluster_layers)),
    'incidental_icicle_fringe': Piece((0, 0, 92, 44), draw=lambda c, k, part=None: draw_from(icicle_fringe_layers, c, k, part), px=2.0, traits=('scenery', 'ice'), sever_parts=4, sever_anchors=layer_anchors(icicle_fringe_layers)),
    'fence_wood_picket_section': Piece((0, 0, 100, 80), draw=lambda c, k, part=None: draw_from(wood_fence_layers, c, k, part), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(wood_fence_layers)),
    'fence_iron_section': Piece((0, 0, 100, 82), draw=lambda c, k, part=None: draw_from(iron_fence_layers, c, k, part), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(iron_fence_layers)),
    'gate_wood_picket': Piece((0, 0, 96, 84), draw=lambda c, k, part=None: draw_from(wood_gate_layers, c, k, part), px=2.0, traits=('scenery', 'gate'), sever_parts=4, sever_anchors=layer_anchors(wood_gate_layers)),
    'gate_wrought_iron': Piece((0, 0, 96, 84), draw=lambda c, k, part=None: draw_from(wrought_gate_layers, c, k, part), px=2.0, traits=('scenery', 'gate'), sever_parts=4, sever_anchors=layer_anchors(wrought_gate_layers)),
}

TARGETS = targets(PIECES, {})
