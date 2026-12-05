"""Cuttable noodle-dimension signs and small structures.

This batch emphasizes recognizable pasta construction: giant penne / rigatoni
posts, breadstick fencing, bucatini stake bundles and a more ornate shrine
marker. Each target is authored as layered component art for the district
`Piece` sever/fracture publication path.
"""

from __future__ import annotations

from functools import partial
import math

from ._district_props import Piece, targets
from ._severable_art import ArtLayer, draw_layers, layer_anchors
from .castle_godwin import lettering

# Warm noodle / wood / shrine palette.
INK = (63, 43, 31)
DOUGH = (242, 209, 141)
DOUGH_LIGHT = (250, 232, 180)
DOUGH_SHADE = (201, 151, 88)
DOUGH_DARK = (149, 102, 58)
TOAST = (183, 126, 72)
TOAST_DARK = (127, 79, 45)
WOOD = (137, 87, 52)
WOOD_LIGHT = (196, 145, 96)
WOOD_DARK = (87, 56, 34)
BRONZE = (167, 116, 72)
GOLD = (222, 175, 97)
STONE = (120, 92, 89)
STONE_LIGHT = (171, 141, 133)
STONE_DARK = (82, 59, 56)
MARINARA = (153, 72, 57)
BASIL = (76, 110, 73)
CLOTH = (145, 84, 69)
CLOTH_LIGHT = (201, 134, 107)


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def _panel_lines(c, mask, left, right, top, bottom, *, vertical=False, count=8, seed='lines', light=None, dark=None, alpha=0.45):
    """Paint subtle grain / ridges inside `mask`."""
    light = DOUGH_LIGHT if light is None else light
    dark = DOUGH_DARK if dark is None else dark
    rng = c.rand(seed, left, right, top, bottom, vertical)
    for i in range(count):
        if vertical:
            x = rng.uniform(left + 1.0, right - 1.0)
            pts = [(x + 0.35 * math.sin(y / 6.0 + i * 0.75), y) for y in range(int(top), int(bottom) + 1, 3)]
        else:
            y = rng.uniform(top + 1.0, bottom - 1.0)
            pts = [(x, y + 0.35 * math.sin(x / 8.0 + i * 0.6)) for x in range(int(left), int(right) + 1, 3)]
        col = light if i % 2 == 0 else dark
        c.put(mask * c.mask(lambda p, pts=pts: p.line(pts, 0.55)), col, alpha)


def stone_plinth(c, left, top, right, bottom):
    pts = [(left, top), (right, top), (right - 4.0, bottom), (left + 4.0, bottom)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, STONE)
    c.put(m * c.mask(lambda p: p.line([(left + 2.0, top + 2.0), (right - 2.0, top + 2.0)], 0.9)), STONE_LIGHT, 0.8)
    c.put(m * c.mask(lambda p: p.line([(left + 2.0, bottom - 3.0), (right - 2.0, bottom - 3.0)], 1.2)), STONE_DARK, 0.5)


def wood_board(c, left, top, right, bottom, *, tip='none', label=None, accent=MARINARA):
    """Arrow / hanging sign board."""
    ymid = (top + bottom) / 2.0
    if tip == 'right':
        pts = [(left, top), (right - 10.0, top), (right, ymid), (right - 10.0, bottom), (left, bottom), (left + 3.0, ymid)]
    elif tip == 'left':
        pts = [(left, ymid), (left + 10.0, top), (right, top), (right - 3.0, ymid), (right, bottom), (left + 10.0, bottom)]
    else:
        pts = [(left + 4.0, top), (right - 4.0, top), (right, ymid), (right - 4.0, bottom), (left + 4.0, bottom), (left, ymid)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, WOOD)
    inset = [(x + (1.5 if x < (left + right) / 2 else -1.5), y + (1.0 if y < ymid else -1.0)) for x, y in pts]
    inner = c.mask(lambda p, pts=inset: p.poly(pts)) * m
    c.put(inner, mix(WOOD, WOOD_LIGHT, 0.55))
    c.put(inner * c.mask(lambda p: p.line([(left + 2.0, top + 2.0), (right - 2.5, top + 2.0)], 0.8)), WOOD_LIGHT, 0.7)
    _panel_lines(c, inner, left, right, top, bottom, vertical=False, count=7, seed=('wood', left, top), light=WOOD_LIGHT, dark=WOOD_DARK, alpha=0.55)
    # Decorative strap bolts.
    for nx in (left + 8.5, right - 8.5):
        c.put(inner * c.mask(lambda p, nx=nx, ymid=ymid: p.ellipse(nx, ymid, 1.0)), BRONZE)
        c.put(inner * c.mask(lambda p, nx=nx, ymid=ymid: p.ellipse(nx - 0.25, ymid - 0.25, 0.35)), DOUGH_LIGHT, 0.9)
    if label:
        lettering(c, label, (left + right) / 2.0, top + 4.0, 5.4, accent, light=DOUGH_LIGHT)


def giant_penne_post(c, x, top, bottom, *, width=6.0, cut='right', stripe_color=None):
    """A tall tube pasta standing vertically, with a diagonal cut top."""
    stripe_color = DOUGH_LIGHT if stripe_color is None else stripe_color
    slant = 4.0 if cut == 'right' else -4.0
    outer = [(x - width, top + max(slant, 0.0)), (x + width, top + max(-slant, 0.0)), (x + width * 0.92, bottom), (x - width * 0.92, bottom)]
    m = c.mask(lambda p, pts=outer: p.poly(pts))
    c.put(m, DOUGH_SHADE)
    inner = [(x - width + 1.2, top + max(slant, 0.0) + 1.0), (x + width - 1.2, top + max(-slant, 0.0) + 1.0), (x + width - 1.6, bottom - 1.0), (x - width + 1.6, bottom - 1.0)]
    fill = c.mask(lambda p, pts=inner: p.poly(pts)) * m
    c.put(fill, DOUGH)
    # Open tube at the cut end.
    cy = top + (2.3 if cut == 'right' else 3.0)
    cx = x + (0.9 if cut == 'right' else -0.9)
    c.put(fill * c.mask(lambda p, cx=cx, cy=cy, width=width: p.ellipse(cx, cy, width * 0.6, 1.8)), DOUGH_DARK)
    c.put(fill * c.mask(lambda p, cx=cx, cy=cy, width=width: p.ellipse(cx, cy, width * 0.32, 0.95)), INK)
    c.put(fill * c.mask(lambda p, cx=cx, cy=cy, width=width: p.ellipse(cx - 0.35, cy - 0.25, width * 0.52, 1.5)), DOUGH_LIGHT, 0.7)
    # Lengthwise ridges.
    for offset in (-3.8, -2.1, -0.3, 1.5, 3.2):
        c.put(fill * c.mask(lambda p, ox=offset, top=top, bottom=bottom, x=x: p.line([(x + ox, top + 4.0), (x + ox + 0.6 * math.sin(ox), bottom - 1.5)], 0.7)), DOUGH_DARK if offset in (-2.1, 1.5) else stripe_color, 0.42 if offset in (-2.1, 1.5) else 0.55)
    # Toasted freckles.
    for dx, dy, rx, ry in ((-2.4, 16.0, 0.9, 0.55), (2.3, 25.0, 0.8, 0.5), (-1.0, 37.0, 0.8, 0.45), (2.5, 49.0, 0.95, 0.55)):
        c.put(fill * c.mask(lambda p, dx=dx, dy=dy, x=x, top=top, rx=rx, ry=ry: p.ellipse(x + dx, top + dy, rx, ry)), TOAST, 0.6)


def noodle_lintel(c, left, right, y, *, height=4.0):
    outer = [(left, y), (right, y), (right - 1.0, y + height), (left + 1.0, y + height)]
    m = c.mask(lambda p, pts=outer: p.poly(pts))
    c.put(m, DOUGH_SHADE)
    inner = [(left + 1.0, y + 0.8), (right - 1.0, y + 0.8), (right - 1.8, y + height - 0.8), (left + 1.8, y + height - 0.8)]
    fill = c.mask(lambda p, pts=inner: p.poly(pts)) * m
    c.put(fill, DOUGH)
    _panel_lines(c, fill, left, right, y, y + height, vertical=False, count=6, seed=('lintel', left, right, y), alpha=0.48)


def twine_lash(c, x, y, *, width=10.0, color=CLOTH):
    pts = [(x - width / 2.0, y - 1.5), (x + width / 2.0, y - 0.6), (x + width / 2.0 - 1.6, y + 2.2), (x - width / 2.0 + 1.6, y + 1.3)]
    m = c.mask(lambda p, pts=pts: p.poly(pts))
    c.put(m, color)
    c.put(m * c.mask(lambda p, x=x, y=y, width=width: p.line([(x - width / 2.0 + 1.0, y - 0.5), (x + width / 2.0 - 1.0, y - 0.1)], 0.7)), CLOTH_LIGHT, 0.8)
    c.put(m * c.mask(lambda p, x=x, y=y: p.line([(x - 1.3, y - 1.2), (x + 0.7, y + 2.0)], 0.55)), mix(color, INK, 0.4), 0.85)


def breadstick_bundle(c, left, right, top, bottom):
    noodle_lintel(c, left + 1.5, right - 1.5, top + 6.0, height=2.8)
    noodle_lintel(c, left + 1.5, right - 1.5, bottom - 8.0, height=2.8)
    for i, x in enumerate(range(int(left) + 9, int(right) - 3, 8)):
        wob = 0.5 * math.sin(i * 0.8)
        pts = [(x - 1.8 + wob, top + 2.5), (x + 1.7 + wob, top + 1.8), (x + 2.0 + wob, bottom - 1.2), (x - 1.4 + wob, bottom - 0.5)]
        m = c.mask(lambda p, pts=pts: p.poly(pts))
        c.put(m, DOUGH_SHADE)
        fill = c.mask(lambda p: p.poly([(x - 1.2 + wob, top + 3.0), (x + 1.2 + wob, top + 2.5), (x + 1.4 + wob, bottom - 1.4), (x - 1.0 + wob, bottom - 1.0)])) * m
        c.put(fill, mix(DOUGH, TOAST, 0.18))
        c.put(fill * c.mask(lambda p, x=x, wob=wob, top=top, bottom=bottom: p.line([(x - 0.4 + wob, top + 4.0), (x - 0.1 + wob, bottom - 1.8)], 0.55)), DOUGH_LIGHT, 0.68)
        for dy in (7.0, 15.5, 24.0):
            c.put(fill * c.mask(lambda p, x=x, wob=wob, dy=dy, top=top: p.ellipse(x + 0.6 + wob, top + dy, 0.7, 0.45)), TOAST, 0.55)


def bucatini_cluster(c, left, right, top, bottom, *, tag='cluster'):
    for i, x in enumerate(range(int(left) + 4, int(right) - 1, 5)):
        wob = 0.4 * math.sin(i * 0.65)
        tip = (i % 3) * 1.5
        pts = [(x - 1.4 + wob, top + tip), (x + 1.5 + wob, top + max(0.0, tip - 0.7)), (x + 1.8 + wob, bottom), (x - 1.2 + wob, bottom)]
        m = c.mask(lambda p, pts=pts: p.poly(pts))
        c.put(m, DOUGH_SHADE)
        fill = c.mask(lambda p: p.poly([(x - 1.0 + wob, top + tip + 0.8), (x + 1.0 + wob, top + max(0.6, tip)), (x + 1.2 + wob, bottom - 0.6), (x - 0.8 + wob, bottom - 0.5)])) * m
        c.put(fill, DOUGH)
        c.put(fill * c.mask(lambda p, x=x, wob=wob, top=top, tip=tip: p.ellipse(x + 0.1 + wob, top + tip + 1.2, 0.75, 0.48)), INK)
        c.put(fill * c.mask(lambda p, x=x, wob=wob, top=top, bottom=bottom, tip=tip: p.line([(x - 0.45 + wob, top + tip + 2.0), (x - 0.15 + wob, bottom - 0.8)], 0.45)), DOUGH_LIGHT, 0.65)
    # ragged lower grass-like shadows keep the cluster from feeling too rigid.
    c.put(c.mask(lambda p: p.line([(left + 2.0, bottom - 1.5), (right - 2.0, bottom - 1.0)], 1.0)), DOUGH_DARK, 0.28)


def rigatoni_ring(c, cx, cy, rx, ry):
    c.put(c.mask(lambda p: p.ellipse(cx, cy, rx, ry)), DOUGH_SHADE)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, rx - 1.6, ry - 1.3)), DOUGH)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, rx * 0.42, ry * 0.40)), INK)
    for dx in range(int(-rx + 3), int(rx - 1), 4):
        c.put(c.mask(lambda p, dx=dx: p.line([(cx + dx, cy - ry + 1.0), (cx + dx + 0.8, cy + ry - 1.1)], 0.5)), DOUGH_DARK, 0.32)


def hanging_board(c, left, top, right, bottom, label='CURRY'):
    wood_board(c, left, top, right, bottom, tip='none', label=label, accent=BASIL)
    for x in (left + 10.0, right - 10.0):
        c.put(c.mask(lambda p, x=x, top=top: p.line([(x, top - 8.0), (x, top + 0.2)], 0.85)), CLOTH)
        c.put(c.mask(lambda p, x=x, top=top: p.ellipse(x, top + 0.3, 0.9)), BRONZE)


def shrine_finial(c, cx, cy):
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 4.5, 6.0)), BRONZE)
    c.put(c.mask(lambda p: p.ellipse(cx, cy - 1.2, 2.8, 3.6)), GOLD)
    for dx in (-3.8, -1.6, 1.0, 3.2):
        c.put(c.mask(lambda p, dx=dx, cx=cx, cy=cy: p.line([(cx + dx, cy - 3.0), (cx + dx + 1.0, cy - 7.0)], 0.8)), GOLD)


# --- Layer factories -----------------------------------------------------

def penne_arrow_parts(_c):
    def post(c):
        stone_plinth(c, 7.0, 74.0, 31.0, 83.0)
        giant_penne_post(c, 19.0, 10.0, 74.0, width=6.2, cut='right')
    def board(c):
        wood_board(c, 27.0, 20.0, 80.0, 38.0, tip='right', label='WHARF')
        twine_lash(c, 29.0, 27.0, width=10.0)
    return (
        ArtLayer('post', post, (('root', (19.0, 83.0)),)),
        ArtLayer('board', board, (('root', (54.0, 29.0)),)),
    )


def penne_crossroads_parts(_c):
    def post(c):
        stone_plinth(c, 29.0, 77.0, 51.0, 86.0)
        giant_penne_post(c, 40.0, 8.0, 77.0, width=6.3, cut='left')
    def left_board(c):
        wood_board(c, 5.0, 16.0, 40.0, 30.0, tip='left', label='TEMPLE', accent=BASIL)
        twine_lash(c, 39.0, 23.0, width=8.0)
    def right_board(c):
        wood_board(c, 41.0, 37.0, 84.0, 53.0, tip='right', label='MARKET', accent=MARINARA)
        twine_lash(c, 42.0, 45.0, width=8.0)
    return (
        ArtLayer('post', post, (('root', (40.0, 86.0)),)),
        ArtLayer('left_board', left_board, (('root', (23.0, 23.0)),)),
        ArtLayer('right_board', right_board, (('root', (63.0, 45.0)),)),
    )


def hanging_shop_parts(_c):
    def frame(c):
        stone_plinth(c, 5.0, 77.0, 28.0, 85.0)
        giant_penne_post(c, 16.0, 11.0, 77.0, width=6.0, cut='right')
        noodle_lintel(c, 15.0, 64.0, 11.0, height=4.8)
        c.put(c.mask(lambda p: p.line([(58.0, 12.0), (64.0, 22.0)], 2.0)), DOUGH_SHADE)
        c.put(c.mask(lambda p: p.line([(58.0, 12.5), (64.0, 22.0)], 1.0)), DOUGH_LIGHT, 0.9)
    def sign(c):
        hanging_board(c, 27.0, 26.0, 62.0, 44.0, label='CURRY')
    return (
        ArtLayer('frame', frame, (('root', (16.0, 85.0)),)),
        ArtLayer('sign', sign, (('root', (44.0, 35.0)),)),
    )


def breadstick_fence_parts(_c):
    def left_post(c):
        giant_penne_post(c, 14.0, 18.0, 65.0, width=5.5, cut='right')
        stone_plinth(c, 2.0, 65.0, 25.0, 74.0)
    def panel(c):
        # Extend the rails into the post faces so the fence reads as structurally joined,
        # not as a floating insert between the supports.
        breadstick_bundle(c, 18.5, 81.5, 17.0, 55.0)
        twine_lash(c, 20.0, 27.0, width=8.5, color=mix(CLOTH, BASIL, 0.25))
        twine_lash(c, 80.0, 44.0, width=8.5, color=mix(CLOTH, BASIL, 0.25))
        # Small tie-off wedges where the rails meet the penne posts.
        c.put(c.mask(lambda p: p.poly([(19.0, 24.5), (23.8, 24.8), (23.8, 28.0), (19.6, 27.3)])), TOAST_DARK)
        c.put(c.mask(lambda p: p.poly([(76.2, 41.8), (81.0, 42.3), (80.4, 45.6), (76.0, 45.0)])), TOAST_DARK)
    def right_post(c):
        giant_penne_post(c, 86.0, 18.0, 65.0, width=5.5, cut='left')
        stone_plinth(c, 74.0, 65.0, 97.0, 74.0)
    return (
        ArtLayer('left_post', left_post, (('root', (14.0, 74.0)),)),
        ArtLayer('panel', panel, (('root', (50.0, 44.0)),)),
        ArtLayer('right_post', right_post, (('root', (86.0, 74.0)),)),
    )


def bucatini_bundle_parts(_c):
    def left(c):
        bucatini_cluster(c, 7.0, 24.0, 21.0, 75.0, tag='left')
        twine_lash(c, 15.5, 45.0, width=15.0, color=mix(CLOTH, BASIL, 0.2))
    def middle(c):
        bucatini_cluster(c, 25.0, 45.0, 15.0, 78.0, tag='middle')
        twine_lash(c, 34.5, 36.0, width=16.0, color=mix(CLOTH, BASIL, 0.2))
    def right(c):
        bucatini_cluster(c, 47.0, 64.0, 23.0, 76.0, tag='right')
        twine_lash(c, 55.5, 47.0, width=15.0, color=mix(CLOTH, BASIL, 0.2))
    return (
        ArtLayer('left', left, (('root', (15.5, 75.0)),)),
        ArtLayer('middle', middle, (('root', (34.5, 78.0)),)),
        ArtLayer('right', right, (('root', (55.5, 76.0)),)),
    )


def shrine_marker_parts(_c):
    def pedestal(c):
        stone_plinth(c, 12.0, 69.0, 58.0, 82.0)
    def lower(c):
        rigatoni_ring(c, 35.0, 58.0, 10.8, 8.2)
        rigatoni_ring(c, 35.0, 48.2, 10.0, 7.5)
        c.put(c.mask(lambda p: p.line([(35.0, 65.0), (35.0, 37.5)], 2.1)), BRONZE, 0.42)
    def upper(c):
        rigatoni_ring(c, 35.0, 38.5, 8.6, 6.6)
        shrine_finial(c, 35.0, 23.5)
    return (
        ArtLayer('pedestal', pedestal, (('root', (35.0, 82.0)),)),
        ArtLayer('lower', lower, (('root', (35.0, 57.5)),)),
        ArtLayer('upper', upper, (('root', (35.0, 23.5)),)),
    )


# --- Piece adapters ------------------------------------------------------

def draw_from(factory, c, _kit, part=None):
    draw_layers(c, factory, part)


PIECES = {
    'noodle_penne_signpost_arrow': Piece((0, 0, 86, 86), partial(draw_from, penne_arrow_parts), px=2.0, traits=('scenery', 'sign'), sever_parts=2, sever_anchors=layer_anchors(penne_arrow_parts)),
    'noodle_penne_signpost_crossroads': Piece((0, 0, 88, 90), partial(draw_from, penne_crossroads_parts), px=2.0, traits=('scenery', 'sign'), sever_parts=3, sever_anchors=layer_anchors(penne_crossroads_parts)),
    'noodle_hanging_penne_shop_sign': Piece((0, 0, 72, 88), partial(draw_from, hanging_shop_parts), px=2.0, traits=('scenery', 'sign'), sever_parts=2, sever_anchors=layer_anchors(hanging_shop_parts)),
    'noodle_breadstick_fence_section': Piece((0, 0, 100, 80), partial(draw_from, breadstick_fence_parts), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(breadstick_fence_parts)),
    'noodle_bucatini_stake_bundle': Piece((0, 0, 70, 82), partial(draw_from, bucatini_bundle_parts), px=2.0, traits=('scenery', 'fence'), sever_parts=3, sever_anchors=layer_anchors(bucatini_bundle_parts)),
    'noodle_rigatoni_shrine_marker': Piece((0, 0, 70, 86), partial(draw_from, shrine_marker_parts), px=2.0, traits=('scenery', 'shrine'), sever_parts=3, sever_anchors=layer_anchors(shrine_marker_parts)),
}

TARGETS = targets(PIECES, {})
