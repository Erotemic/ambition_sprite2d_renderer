"""Scenery of the Frontier (gate address LEADENSADDLE): Dry Dock, a spaceport
town in a desert pass, its refinery and Marshal Gallus's Ore Corral.

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/frontier/make_specs.py`.
Each piece is drawn in its room's coordinates (`_district_props`): where the
room places a walk line (a porch roof, the water tower's walk, a catwalk,
the freighter's cargo deck), the piece draws the light top edge of the thing
that is walked on at that y. The numbers here are the generator's; change
them together.

- Pad Three: the arrivals booth (roof y 528), the cargo containers (tops
  y 576, 512, 576) and the freighter on the next pad (cargo deck y 448).
- Main Street: the saloon, the dry goods store, the water tower (walk y 400)
  with the ordinance board, the livery barn and the assay office. The
  porch roofs are at y 496 over a boardwalk at y 608.
- The Wet Whistle: its back bar, the balcony (y 352) and the stair landing
  (y 432), the piano on the stage.
- The livery: the stalls, the hayloft (y 384), and the crate and bale steps (y 448).
- The refinery: the tank farm and its pipe rack (y 576), the cracking tower
  and its platforms (y 448, 320).
- The Ore Corral: the catwalks over the docks (y 384), the ore chutes and
  the fence along the back of the yard.
- The mesa top: the survey decks and the lookout shelter.

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .pirate_port_props import barrel, crate, deck_edge, planks, post, rope_line, sag

PAL = {
    "stone": (176, 140, 104), "stone_light": (226, 196, 150), "trim": (222, 204, 170), "dark": (36, 28, 26),
    "glass_top": (150, 176, 196), "glass_low": (64, 70, 84), "lamp": (255, 200, 120), "wood": (110, 74, 48),
    "leaf": (110, 120, 70), "iron": (44, 40, 40), "brass": (206, 160, 76), "glaze": (210, 170, 80),
}

#: The street's floor, the boardwalk's top and the porch roofs (`make_specs.py`).
STREET = 640
BOARDWALK = 608
PORCH = 496
TOWER = 400

SIDING_RED = (148, 72, 54)
SIDING_GREY = (156, 144, 126)
SIDING_BLUE = (104, 122, 130)
SIDING_OCHRE = (184, 138, 82)
ADOBE = (196, 148, 106)
TIMBER = (70, 48, 34)
PLANK = (136, 98, 64)
PLANK_DARK = (90, 62, 42)
PLANK_LIGHT = (188, 146, 98)
TIN = (128, 124, 118)
RUST = (142, 76, 42)
STEEL = (122, 128, 134)
STEEL_DARK = (60, 64, 70)
STEEL_LIGHT = (196, 202, 206)
HULL = (210, 192, 156)
HULL_ORANGE = (202, 108, 52)
HAZARD = (226, 182, 44)
NEON_PINK = (255, 96, 168)
NEON_TEAL = (90, 232, 220)
HAY = (214, 178, 96)
CLOTH_RED = (166, 52, 44)
GLOW = (255, 214, 140)


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def siding(c, x0, y0, x1, y1, colour, tag):
    """A face of weatherboards, the paint worn to grey wood in patches."""
    m = planks(c, None, x0, y0, x1, y1, colour, step=5.0, tag=tag)
    worn = c.noise((tag, "worn"), 8, 6, 3)
    c.put(m * np.clip((worn - 0.62) * 4, 0, 1), mix(colour, (150, 132, 112), 0.7), 0.7)
    c.tone(m * np.clip((c.y - y0) / max(1.0, y1 - y0), 0, 1), -0.12)
    return m


def false_front(c, k, x0, x1, top, ground, colour, tag, step=None):
    """Weatherboard facade with joinery at building scale, not image-scale noise."""
    trim = mix(colour, (234, 215, 178), 0.75)
    ink = scale(colour, 0.43)
    m = planks(c, None, x0, top, x1, ground, colour, step=9, tag=tag)
    # Staggered board ends and nail pairs; avoid large airbrushed wear patches.
    rng = c.rand(tag, "joinery")
    joints = [(x, y) for y in np.arange(top + 9, ground - 9, 9)
              for x in np.arange(x0 + rng.uniform(30, 100), x1 - 20, 130)]
    c.put(c.mask(lambda p: [p.rect(x, y, x + 0.8, y + 8) for x, y in joints]) * m, ink, 0.45)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 4, 0.65) for x, y in joints for dx in (-2.5, 3)]) * m, ink, 0.6)
    # Sturdy corner boards, bottom kick plate, and a three-course cornice.
    c.put(c.mask(lambda p: (p.rect(x0, top, x0 + 12, ground), p.rect(x1 - 12, top, x1, ground),
                            p.rect(x0, ground - 10, x1, ground))), ink)
    c.put(c.mask(lambda p: (p.rect(x0 + 2, top, x0 + 8, ground - 10), p.rect(x1 - 8, top, x1 - 2, ground - 10))), trim)
    if step:
        cx = (x0 + x1) / 2
        pts = [(cx - step - 16, top), (cx - step - 16, top - 9), (cx - step, top - 9),
               (cx - step, top - 24), (cx + step, top - 24), (cx + step, top - 9),
               (cx + step + 16, top - 9), (cx + step + 16, top)]
        c.put(c.mask(lambda p: p.poly(pts)), colour)
        c.put(c.mask(lambda p: p.line(pts[1:-1], 4)), trim)
    c.put(c.mask(box(x0 - 4, top - 6, x1 + 4, top + 9)), ink)
    c.put(c.mask(box(x0 - 4, top - 6, x1 + 4, top - 1)), trim)
    c.put(c.mask(box(x0 + 4, top + 3, x1 - 4, top + 6)), scale(trim, .82))
    c.put(c.mask(lambda p: [p.rect(x, top + 9, x + 5, top + 16) for x in np.arange(x0 + 18, x1 - 18, 18)]), ink)
    c.put(c.mask(box(x0 + 12, top + 16, x1 - 12, top + 19)), scale(trim, .8))


def tin_roof(c, x0, y0, x1, y1, tag, colour=TIN):
    """Corrugated iron: its ribs, rust running down from the nails."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    rib = (np.sin((c.x - x0) * math.tau / 3.2) * 0.5 + 0.5).astype(np.float32)
    c.tone(m * (rib - 0.5), 0.3)
    rust = c.noise((tag, "rust"), (x1 - x0) / 10, 2, 2)
    streak = np.clip((rust - 0.55) * 3, 0, 1) * np.clip((c.y - y0) / max(1.0, y1 - y0) + 0.3, 0, 1)
    c.put(m * streak, RUST, 0.7)
    return m


def plates(c, m, colour, x0, y0, x1, y1, w=34, h=22, tag="plates"):
    """Hull plating in `m`: seams in rows, a rivet at each corner, grime."""
    c.put(m, colour)
    seams = c.mask(lambda p: ([p.rect(x0, y, x1, y + 0.7) for y in np.arange(y0 + h, y1, h)],
                              [p.rect(x, y, x + 0.7, y + h) for i, y in enumerate(np.arange(y0, y1, h))
                               for x in np.arange(x0 + (w / 2 if i % 2 else 0), x1, w)]))
    c.put(seams * m, scale(colour, 0.66), 0.9)
    rivets = c.mask(lambda p: [p.ellipse(x + 2, y + 2, 0.7) for y in np.arange(y0, y1, h) for x in np.arange(x0, x1, w / 2)])
    c.put(rivets * m, scale(colour, 0.55), 0.8)
    grime = c.noise((tag, "grime"), (x1 - x0) / 40, (y1 - y0) / 40, 3)
    c.tone(m * (grime - 0.5), 0.22)


def porch(c, k, x0, x1, roof, floor, posts, tag):
    """Square-on porch with fitted timber columns; walk line remains at roof."""
    cream = (190, 161, 119) if tag not in ("saloon", "inn", "store") else (221, 203, 165)
    dark = (68, 48, 34)
    for x in posts:
        c.put(c.mask(box(x - 4.5, roof + 10, x + 4.5, floor)), dark)
        c.put(c.mask(box(x - 3, roof + 12, x + 2, floor - 9)), cream)
        c.put(c.mask(lambda p: (p.rect(x - 6, roof + 10, x + 6, roof + 15), p.rect(x - 6, floor - 9, x + 6, floor))), dark)
        c.put(c.mask(box(x - 6, roof + 10, x + 6, roof + 11.5)), cream)
    braces = [[(x, roof + 37), (x + dx, roof + 12)] for x, dx in
              [(x, 19) for x in posts[:-1]] + [(x, -19) for x in posts[1:]]]
    c.put(c.mask(lambda p: [p.line(pts, 5) for pts in braces]), dark)
    c.put(c.mask(lambda p: [p.line(pts, 2) for pts in braces]), cream)
    c.put(c.mask(box(x0, roof, x1, roof + 12)), dark)
    c.put(c.mask(box(x0, roof + 3, x1, roof + 8)), cream)
    c.put(c.mask(lambda p: [p.rect(x, roof + 8, x + 4, roof + 12) for x in np.arange(x0 + 10, x1 - 6, 16)]), scale(cream, .72))
    deck_edge(c, x0, x1, roof, PLANK_LIGHT)


def door_surround(c, x0, x1, floor, h=104):
    """The frame round a door that the game draws itself."""
    c.put(c.mask(box(x0 - 8, floor - h, x1 + 8, floor)), TIMBER)
    c.put(c.mask(box(x0 - 2, floor - h + 6, x1 + 2, floor)), (34, 24, 20))
    c.put(c.mask(box(x0 - 8, floor - h, x1 + 8, floor - h + 1.2)), mix(TIMBER, (255, 230, 190), 0.35))


def signboard(c, x0, y0, x1, y1, board, trim, tag, *, bolts=True, accent=None):
    """A painted board sign with a framed edge and scuffed face.

    The rooms carry the actual label text; this adds the carpentry and a
    readable sign field under it.
    """
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, board)
    c.tone(m * (c.noise((tag, 'grain'), max(2, (x1 - x0) / 18), 2, 3) - 0.5), 0.18)
    c.tone(m * np.clip((c.y - y0) / max(1.0, y1 - y0), 0, 1), -0.08)
    c.put(c.mask(lambda p: (p.rect(x0, y0, x1, y0 + 3), p.rect(x0, y1 - 3, x1, y1),
                            p.rect(x0, y0, x0 + 3, y1), p.rect(x1 - 3, y0, x1, y1))), trim)
    c.put(c.mask(box(x0 + 3, y0 + 3, x1 - 3, y0 + 4.4)), mix(trim, (255, 240, 210), 0.45))
    if accent is not None:
        c.put(c.mask(lambda p: (p.rect(x0 + 12, y0 + 8, x1 - 12, y0 + 11), p.rect(x0 + 12, y1 - 11, x1 - 12, y1 - 8))), accent, 0.85)
    if bolts:
        pts = [(x0 + 10, y0 + 8), (x1 - 10, y0 + 8), (x0 + 10, y1 - 8), (x1 - 10, y1 - 8)]
        c.put(c.mask(lambda p: [p.ellipse(x, y, 2.2) for x, y in pts]), (56, 52, 50), 0.9)
        c.put(c.mask(lambda p: [p.ellipse(x - 0.5, y - 0.6, 1.4) for x, y in pts]), STEEL_LIGHT, 0.85)


def hitching_rail(c, x0, x1, y, ground):
    """A simple hitching rail in front of a building."""
    for x in np.arange(x0, x1 + 1, 44):
        post(c, x, y, ground, 5, TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 4)), TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 1.3)), mix(TIMBER, (255, 232, 196), 0.25))


def shop_window(c, k, cx, y, w, h, tag, *, trim=(218, 203, 171), lit=.35, arch=False, shutters=None, display=False):
    """Substantial casings and sash joinery; display windows have dark interiors."""
    xa, xb, bottom = cx - w / 2, cx + w / 2, y + h
    dark = (53, 41, 35)
    c.put(c.mask(box(xa - 7, y - 8, xb + 7, bottom + 7)), dark)
    if display:
        c.put(c.mask(box(xa - 4, y - 4, xb + 4, bottom + 4)), trim)
        c.put(c.mask(box(xa, y, xb, bottom)), (49, 54, 58))
        c.put(c.mask(box(xa + 2, y + 3, xb - 2, y + 12)), (117, 144, 149), .65)
        c.put(c.mask(lambda p: [p.rect(x, y, x + 2, bottom) for x in (xa + w / 3, xa + 2*w/3)]), scale(trim,.78))
        c.put(c.mask(box(xa, bottom - 5, xb, bottom)), (105, 82, 58))
    else:
        k.window(cx, y, w, h, "arch" if arch else "rect", lit=lit, frame=trim, shutters=shutters, tag=tag)
        inset_y = max(y + h*.44, y + w/2) if arch else y+h*.44
        c.put(c.mask(lambda p: (p.rect(xa, inset_y, xb, inset_y+2.5), p.rect(cx-1.4,y+2,cx+1.4,bottom-1))), trim)
    c.put(c.mask(box(xa - 9, bottom + 3, xb + 9, bottom + 7)), trim)
    c.put(c.mask(box(xa - 9, y - 8, xb + 9, y - 4)), trim)
    if not display:
        c.put(c.mask(lambda p: p.poly([(xa - 7, y - 8), (cx, y - 16), (xb + 7, y - 8)])), trim)


def facade_band(c, xa, xb, y, trim, dark):
    c.put(c.mask(box(xa, y, xb, y + 12)), dark)
    c.put(c.mask(box(xa, y, xb, y + 4)), trim)
    c.put(c.mask(box(xa+3, y+8, xb-3, y+10)), scale(trim,.76))


def upper_balcony(c, xa, xb, floor, trim, dark):
    """Decorative balcony attached to the wall, not a gameplay platform."""
    c.put(c.mask(box(xa, floor, xb, floor+10)), dark)
    c.put(c.mask(box(xa, floor+2, xb, floor+5)), scale(trim,.72))
    xs = list(np.arange(xa+8, xb-5, 16))
    c.put(c.mask(lambda p: [p.line([(x, floor-37), (x, floor)], 2.6) for x in xs]), dark)
    c.put(c.mask(lambda p: [p.ellipse(x, floor-17, 2.5, 6) for x in xs]), trim)
    c.put(c.mask(box(xa, floor-39, xb, floor-35)), trim)
    c.put(c.mask(box(xa, floor-6, xb, floor-3)), trim)
    c.put(c.mask(lambda p: [p.poly([(x-5,floor+9),(x+5,floor+9),(x+3,floor+25),(x-4,floor+25)]) for x in np.arange(xa+18,xb-14,70)]), dark)


def wall_lantern(c, x, y):
    metal=(58,47,39)
    c.put(c.mask(lambda p: p.line([(x-9,y-12),(x,y-19),(x,y-10)],3)),metal)
    c.put(c.mask(lambda p: p.poly([(x-9,y-9),(x,y-15),(x+9,y-9),(x+6,y+11),(x-6,y+11)])),metal)
    c.put(c.mask(box(x-5,y-7,x+5,y+7)), (243,194,116))
    c.put(c.mask(lambda p: (p.rect(x-1,y-7,x+1,y+7),p.rect(x-7,y+8,x+7,y+11))),metal)
    c.light(c.mask(lambda p: p.ellipse(x,y,16,19), blur=7),GLOW,.18)


def neon(c, pts, colour, w=1.6):
    """A tube of gas light: the tube, and its glow on the wall behind."""
    c.light(c.mask(lambda p: p.line(pts, w * 6), blur=4), colour, 0.55)
    c.put(c.mask(lambda p: p.line(pts, w)), mix(colour, (255, 255, 255), 0.55))


def dish(c, x, y, r, tag):
    """A small antenna dish on a post, pointed up at the pads' traffic."""
    c.put(c.mask(lambda p: p.rect(x - 1, y, x + 1, y + r * 1.6)), STEEL_DARK)
    bowl = c.mask(lambda p: p.ellipse(x, y, r, r * 0.45))
    c.put(bowl, STEEL_LIGHT)
    c.tone(bowl * np.clip((c.x - x) / r, -1, 1), -0.25)
    c.put(c.mask(lambda p: p.line([(x, y), (x + r * 0.5, y - r * 0.8)], 0.8)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(x + r * 0.5, y - r * 0.8, 1.4)), (255, 80, 60))


def container(c, x0, y0, x1, y1, colour, tag, mark=True):
    """A ribbed cargo container whose top (`y0`) is walked on."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    rib = (np.sin((c.x - x0) * math.tau / 6.0) * 0.5 + 0.5).astype(np.float32)
    c.tone(m * (rib - 0.5), 0.22)
    c.put(c.mask(lambda p: (p.rect(x0, y0, x1, y0 + 3), p.rect(x0, y1 - 3, x1, y1), p.rect(x0, y0, x0 + 3, y1), p.rect(x1 - 3, y0, x1, y1))), scale(colour, 0.6))
    c.put(c.mask(box(x0, y0, x1, y0 + 1.2)), mix(colour, (255, 240, 210), 0.5))
    rust = c.noise((tag, "rust"), (x1 - x0) / 14, 3, 2)
    c.put(m * np.clip((rust - 0.6) * 3, 0, 1), RUST, 0.6)
    if mark:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        c.put(c.mask(lambda p: p.rect(cx - 12, cy - 5, cx + 12, cy + 5)), (236, 226, 200), 0.85)
        c.put(c.mask(lambda p: [p.rect(cx - 9 + i * 4.5, cy - 2.5, cx - 6.5 + i * 4.5, cy + 2.5) for i in range(4)]), (40, 40, 44), 0.85)


def grating(c, x0, x1, y, rail=True, colour=STEEL):
    """A steel catwalk whose top is at `y`, with its rail behind the play."""
    c.put(c.mask(box(x0, y, x1, y + 6)), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.2, y + 6) for x in np.arange(x0 + 2, x1, 4)]), colour, 0.8)
    c.put(c.mask(box(x0, y, x1, y + 1.4)), STEEL_LIGHT)
    c.put(c.mask(box(x0, y + 5, x1, y + 6)), (30, 32, 36))
    if rail:
        c.put(c.mask(lambda p: (p.rect(x0, y - 22, x1, y - 20.4), p.rect(x0, y - 11, x1, y - 10),
                                [p.rect(x, y - 22, x + 1.6, y) for x in np.arange(x0 + 1, x1, 24)])), HAZARD, 0.9)


def girder(c, x, y0, y1, w=6.0, colour=STEEL_DARK):
    """An I-beam leg from `y0` down to `y1`."""
    c.put(c.mask(box(x - w / 2, y0, x + w / 2, y1)), colour)
    c.put(c.mask(box(x - w / 2, y0, x - w / 2 + 1.0, y1)), mix(colour, (255, 255, 255), 0.25))
    c.put(c.mask(box(x - 0.6, y0, x + 0.6, y1)), scale(colour, 0.7))


def x_brace(c, xa, xb, y0, y1, colour=STEEL_DARK, w=1.6):
    c.put(c.mask(lambda p: (p.line([(xa, y0), (xb, y1)], w), p.line([(xb, y0), (xa, y1)], w))), colour)


def pipe(c, pts, r, colour=STEEL, tag="pipe"):
    """A pipe along `pts`, lit along its top."""
    c.put(c.mask(lambda p: p.line(pts, r * 2)), scale(colour, 0.7))
    c.put(c.mask(lambda p: p.line(pts, r * 1.2)), colour)
    c.put(c.mask(lambda p: p.line([(x, y - r * 0.5) for x, y in pts], r * 0.4)), mix(colour, (255, 255, 255), 0.4), 0.8)


def tank(c, x0, x1, top, bottom, colour, tag, *, manway_offset=22):
    """Welded pressure vessel on a flanged skirt, in orthographic profile."""
    cx=(x0+x1)/2; r=(x1-x0)/2; h=24
    def outline(inset):
        a=x0+inset; b=x1-inset
        return [(cx+(r-inset)*math.cos(t),top+h+(h-inset)*math.sin(t))
                for t in np.linspace(math.pi,2*math.pi,33)]+[(b,bottom-26),(a,bottom-26)]
    c.put(c.mask(box(x0+12,bottom-30,x1-12,bottom)),MACHINE_INK)
    c.put(c.mask(box(x0+15,bottom-29,x1-15,bottom-6)),(88,91,87))
    for x in (x0+24,x1-24):
        girder(c,x,bottom-32,bottom-6,10,(110,111,103))
    c.put(c.mask(box(x0+6,bottom-8,x1-6,bottom)),STEEL_DARK)
    c.put(c.mask(box(x0+8,bottom-8,x1-8,bottom-6)),MACHINE_EDGE)
    machine_bolts(c,[(x,bottom-4) for x in (x0+16,x0+36,x1-36,x1-16)],1.5)
    c.put(c.mask(lambda p:p.poly(outline(0))),MACHINE_INK)
    inner=c.mask(lambda p:p.poly(outline(3)))
    c.put(inner,colour)
    c.tone(inner*np.clip((c.x-cx)/r,-1,1),-.19)
    c.light(inner*np.clip(1-abs(c.x-(cx-r*.38))/(r*.34),0,1), (241,231,200),.17)
    # The lower curved cap and circumferential welds retain a single face.
    for y in [top+h, *range(top+64,bottom-40,46), bottom-36]:
        c.put(inner*c.mask(box(x0,y,x1,y+2.5)),scale(colour,.58))
        c.put(inner*c.mask(box(x0,y+2.5,x1,y+4)),mix(colour,(238,231,210),.45))
    # Top nozzle and bolted flange. The riser is continued by refinery_tanks.
    machine_panel(c,cx-12,top-12,cx+12,top+3,STEEL)
    c.put(c.mask(box(cx-17,top-12,cx+17,top-7)),STEEL_DARK)
    c.put(c.mask(box(cx-15,top-12,cx+15,top-10)),STEEL_LIGHT)
    machine_bolts(c,[(cx-11,top-8),(cx+11,top-8)],1)
    # Large manway, removable cover, hinge and peripheral bolts.
    mx,my=cx+manway_offset,bottom-91
    c.put(c.mask(lambda p:p.ellipse(mx,my,24)),MACHINE_INK)
    c.put(c.mask(lambda p:p.ellipse(mx,my,21)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(mx,my,15.5)),scale(colour,.83))
    c.put(c.mask(lambda p:p.ring(mx,my,15.5,1.6)),MACHINE_EDGE)
    machine_bolts(c,[(mx+18.5*math.cos(a),my+18.5*math.sin(a)) for a in np.linspace(0,math.tau,10,endpoint=False)],1.4)
    c.put(c.mask(box(mx-25,my-7,mx-17,my+7)),STEEL_DARK)
    c.put(c.mask(lambda p:p.line([(mx-6,my+5),(mx-6,my-5),(mx+6,my-5),(mx+6,my+5)],2.3)),MACHINE_EDGE)
    machine_panel(c,cx-26,top+34,cx+26,top+51,scale(colour,.71))
    c.put(c.mask(lambda p:[p.rect(cx-19,top+40+i*3,cx+17-i*8,top+41+i*3) for i in range(2)]), (229,224,204))
    # Liquid-level instrument with two process connections and a glass tube.
    sx=x0+17; a=top+60; b=bottom-48
    pipe(c,[(sx+8,a),(sx,a),(sx,b),(sx+8,b)],2.3,(143,110,70))
    c.put(c.mask(box(sx-4,a+9,sx+4,b-9)),MACHINE_INK)
    c.put(c.mask(box(sx-2,a+11,sx+2,b-11)),(125,167,164))
    c.put(c.mask(box(sx-2,(a+b)*.5,sx+2,b-11)),(224,156,73))
    c.put(c.mask(box(sx-2,a+11,sx-1,b-11)),(221,238,218))
    c.put(c.mask(lambda p:[p.line([(sx+5,y),(sx+10,y)],1) for y in np.arange(a+15,b-10,9)]),MACHINE_INK)


# ---------------------------------------------------------------------------
# Pad Three
# ---------------------------------------------------------------------------


# Fittings shared by the port and ore-handling machinery. All views are
# orthographic; outlines and seams describe actual construction.
MACHINE_INK = (42, 39, 38)
MACHINE_EDGE = (164, 157, 143)


def machine_bolts(c, points, r=1.6):
    points = tuple(points)
    c.put(c.mask(lambda p: [p.ellipse(x, y, r + .7) for x, y in points]), MACHINE_INK)
    c.put(c.mask(lambda p: [p.ellipse(x - .4, y - .4, r) for x, y in points]), MACHINE_EDGE)


def machine_panel(c, xa, ya, xb, yb, colour, *, bolts=True):
    c.put(c.mask(box(xa, ya, xb, yb)), MACHINE_INK)
    c.put(c.mask(box(xa + 2, ya + 2, xb - 2, yb - 2)), colour)
    c.put(c.mask(box(xa + 2, ya + 2, xb - 2, ya + 3.5)), mix(colour, MACHINE_EDGE, .45))
    if bolts:
        machine_bolts(c, [(x, y) for x in (xa + 5, xb - 5) for y in (ya + 5, yb - 5)], 1.2)



def machine_gauge(c, x, y, r=8):
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 2)), MACHINE_INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), (227, 218, 195))
    ticks = [[(x + (r - 3) * math.cos(a), y + (r - 3) * math.sin(a)),
              (x + (r - 1) * math.cos(a), y + (r - 1) * math.sin(a))]
             for a in np.linspace(math.pi * .8, math.pi * 2.2, 7)]
    c.put(c.mask(lambda p: [p.line(t, .8) for t in ticks]), MACHINE_INK)
    c.put(c.mask(lambda p: (p.line([(x, y), (x + r * .45, y - r * .55)], 1.3), p.ellipse(x, y, 1.6))), (153, 53, 36))


def machine_valve(c, x, y, r=8):
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 1)), MACHINE_INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r - 2)), STEEL_DARK)
    c.put(c.mask(lambda p: (p.ring(x, y, r, 2.4), p.line([(x-r, y), (x+r, y)], 2), p.line([(x,y-r),(x,y+r)],2))), (175, 67, 42))
    c.put(c.mask(lambda p: p.ellipse(x, y, 2)), MACHINE_EDGE)


def pad_booth(c, k):
    """Riveted arrivals office. Roof and doorway stay in their authored spans."""
    g, roof = STREET, 528
    k.ground = g
    xa, xb = 648, 840
    c.put(c.mask(box(xa, roof + 6, xb, g)), MACHINE_INK)
    c.put(c.mask(box(xa + 3, roof + 8, xb - 3, g - 5)), (188, 180, 158))
    # Separate enamel panels, a dark green lower kick plate and corner posts.
    c.put(c.mask(box(xa + 3, 602, xb - 3, g - 5)), (83, 103, 101))
    c.put(c.mask(box(xa + 3, 598, xb - 3, 602)), (118, 132, 124))
    c.put(c.mask(lambda p: [p.rect(x, roof + 9, x + 1, 598) for x in (674, 724, 759, 824)]), (113, 110, 101))
    machine_bolts(c, [(x,y) for x in (654,834) for y in (541,585,630)], 1.4)
    # Ticket hatch with an actual service counter, folded shutter and speaker.
    machine_panel(c, 662, 546, 744, 593, (68, 79, 80), bolts=False)
    c.put(c.mask(box(667, 551, 739, 575)), (36, 42, 43))
    k.glass(c.mask(box(667,551,739,575)), .35, 551,575,"booth_glass")
    c.put(c.mask(box(701, 551, 704, 575)), MACHINE_INK)
    c.put(c.mask(box(667, 576, 739, 591)), (67, 58, 47))
    c.put(c.mask(box(658, 591, 748, 596)), MACHINE_INK)
    c.put(c.mask(box(658, 591, 748, 593)), STEEL_LIGHT)
    machine_panel(c, 668, 608, 726, 623, (115, 124, 117), bolts=True)
    c.put(c.mask(box(680, 613, 714, 616)), MACHINE_INK)
    machine_panel(c, 776, 566, 812, g, (92, 111, 111), bolts=False)
    c.put(c.mask(box(782, 574, 806, 590)), (45, 61, 66))
    c.put(c.mask(box(781, 595, 807, 631)), (108, 123, 119))
    c.put(c.mask(box(802, 605, 806, 608)), PAL['brass'])
    machine_panel(c, 819, 577, 832, 596, (110, 117, 110), bolts=False)
    c.put(c.mask(lambda p: (p.ellipse(825,583,2),p.rect(822,589,828,592))), NEON_TEAL)
    # The sign's lettering is supplied by the room at y488.
    for x in (684,804):
        c.put(c.mask(box(x-2, 505, x+2, roof)), STEEL_DARK)
    signboard(c, 666, 481, 822, 510, (53, 75, 76), (196, 187, 158), "arrivals", bolts=False)
    c.put(c.mask(box(640, roof, 848, roof + 12)), MACHINE_INK)
    c.put(c.mask(box(640, roof+2, 848, roof+7)), (165,158,141))
    deck_edge(c, 640, 848, roof, STEEL_LIGHT)
    # A short rolled shutter, speaker grille, and document tray at the hatch.
    c.put(c.mask(box(665,548,741,556)),MACHINE_INK)
    c.put(c.mask(lambda p:[p.rect(668,y,738,y+1) for y in (549,552,555)]),STEEL)
    c.put(c.mask(box(667,576,738,580)),(115,126,119))
    c.put(c.mask(box(670,582,689,590)),(206,192,160))
    c.put(c.mask(lambda p:[p.rect(672,y,685,y+.6) for y in (584,586,588)]),STEEL_DARK)
    machine_panel(c,729,604,752,623,(94,110,106),bolts=False)
    c.put(c.mask(lambda p:[p.rect(733,y,748,y+1) for y in range(608,620,3)]),MACHINE_INK)
    pipe(c,[(825,596),(825,619),(834,627),(834,636)],1.7,STEEL_DARK)
    c.put(c.mask(box(774,563,814,566)),STEEL_LIGHT)
    c.put(c.mask(box(783,630,805,636)),STEEL_DARK)
    machine_bolts(c,[(x,y) for x in (777,811) for y in (572,632)],1.0)
    c.put(c.mask(box(783,554,805,559)),MACHINE_INK)
    c.put(c.mask(box(785,555,803,557)),(246,221,159))
    c.put(c.mask(box(679,613,715,616)),MACHINE_INK)
    c.put(c.mask(box(680,612,714,613)),STEEL_LIGHT)
    # Visible roof fascia joints and fasteners, while y528 stays walkable.
    machine_bolts(c,[(x,535) for x in range(650,844,20)],1.4)
    dish(c, 839, 516, 8, "booth")


def pad_cargo(c, k):
    """Three freight cases, with a supporting rack under the offset top case."""
    g = STREET
    # The existing offset stack overhangs its blue base: support it on a
    # narrow steel cradle behind the cargo, without adding any walk lines.
    for x in (1141,1193):
        girder(c,x,576,g,7)
        c.put(c.mask(box(x-7,g-5,x+7,g)),MACHINE_INK)
    x_brace(c,1141,1193,583,g-7,STEEL_DARK,4)
    c.put(c.mask(box(1136,576,1200,583)),STEEL_DARK)
    def freight_case(x0,y0,x1,y1,colour,serial):
        ink=scale(colour,.38); light=mix(colour,(231,213,175),.48)
        c.put(c.mask(box(x0,y0,x1,y1)),ink)
        face=c.mask(box(x0+4,y0+5,x1-4,y1-5))
        c.put(face,colour)
        c.tone(face*(c.noise(('freight_case',serial),6,3,2)-.5),.17)
        # Pressed corrugations terminate against a reinforced door frame.
        ribs=list(np.arange(x0+9,x1-30,11))
        c.put(c.mask(lambda p:[p.rect(x,y0+8,x+5,y1-8) for x in ribs]),scale(colour,.72))
        c.put(c.mask(lambda p:[p.rect(x+5,y0+8,x+6.3,y1-8) for x in ribs]),light,.85)
        c.put(c.mask(lambda p:(p.rect(x0,y0,x1,y0+5),p.rect(x0,y1-5,x1,y1))),ink)
        for x in (x0+2,x1-10):
            c.put(c.mask(lambda p:(p.rect(x,y0+2,x+8,y0+12),p.rect(x,y1-12,x+8,y1-2))),light)
            c.put(c.mask(lambda p:(p.rect(x+2,y0+5,x+6,y0+8),p.rect(x+2,y1-8,x+6,y1-5))),MACHINE_INK)
        machine_bolts(c,[(x,y) for x in (x0+5.5,x1-5.5) for y in (y0+10,y1-10)],1.0)
        # Small manifest plate and a mechanically connected locking rod.
        px=x0+12; py=y0+15
        c.put(c.mask(box(px,py,px+38,py+16)),ink)
        c.put(c.mask(box(px+1,py+1,px+37,py+15)),(221,211,183))
        c.put(c.mask(lambda p:[p.rect(px+4+i*5,py+3,px+5+i*5+v,py+10) for i,v in enumerate(serial)]),MACHINE_INK)
        c.put(c.mask(box(px+4,py+12,px+32,py+13)),(122,112,94))
        x=x1-16
        c.put(c.mask(box(x1-30,y0+6,x1-7,y1-6)),scale(colour,.83))
        c.put(c.mask(box(x1-30,y0+6,x1-29,y1-6)),ink)
        c.put(c.mask(box(x-2,y0+8,x+2,y1-8)),MACHINE_INK)
        c.put(c.mask(box(x-1,y0+8,x+1,y1-8)),STEEL_LIGHT)
        for y in (y0+12,y1-12):
            c.put(c.mask(box(x-4,y-2,x+4,y+2)),STEEL_DARK)
        y=(y0+y1)/2
        c.put(c.mask(box(x-11,y-2,x+3,y+3)),MACHINE_INK)
        c.put(c.mask(box(x-10,y-1,x-3,y+1)),STEEL_LIGHT)
        c.put(c.mask(lambda p:p.ellipse(x-11,y,2)),PAL['brass'])
        deck_edge(c,x0,x1,y0,light)
    freight_case(1008,576,1136,g,(65,111,131),(1,2,0,2,1))
    freight_case(1200,576,1312,g,(143,69,49),(2,0,1,1,2))
    freight_case(1072,512,1200,576,HULL_ORANGE,(0,1,2,2,0))
    crate(c,1316,g-26,1344,g,PLANK)
    barrel(c,990,g,14,20)


FREIGHTER_X0, FREIGHTER_X1 = 1300, 1980
HOLD_X0, HOLD_X1 = 1328, 1728
CARGO_DECK = 448


def pad_freighter(c, k):
    """Desert-rated orbital freighter with an open, load-bearing cargo bay.

    All its route surfaces and the room's HOLD 2 label remain at their
    authored coordinates. Engines and landing gear are shown in side view.
    """
    g = STREET
    cream, enamel = (211, 198, 169), (224, 213, 188)
    keel, inset = (79, 91, 94), (44, 53, 56)
    orange = (182, 87, 42)
    # Main gear: a telescoping oleo strut and a triangulated drag link.
    # Upper joints sit inside the belly, not on the outside of the shell.
    for x in (1380, 1620, 1880):
        joint, knee, foot = (x+17, 535), (x+1, 577), (x-17, 625)
        c.put(c.mask(lambda p:p.line([joint, foot],19)), MACHINE_INK)
        c.put(c.mask(lambda p:p.line([joint, knee],13)), keel)
        c.put(c.mask(lambda p:p.line([(joint[0]-3,joint[1]+3),(knee[0]-3,knee[1]-3)],3)), STEEL_LIGHT)
        c.put(c.mask(lambda p:p.line([knee, foot],9)), (179,188,183))
        c.put(c.mask(lambda p:p.line([(knee[0]+2,knee[1]),(foot[0]+2,foot[1]-2)],2)), STEEL_DARK)
        c.put(c.mask(lambda p:p.line([(x+30,530),(x+28,585),foot],9)), MACHINE_INK)
        c.put(c.mask(lambda p:p.line([(x+30,530),(x+28,585),foot],5)), STEEL)
        # Hydraulic return line attached to the cylinder and hull.
        pipe(c,[(x+24,548),(x+28,560),(x+14,582),(x+7,586)],2.1,(145,96,60))
        for px,py,r in [(joint[0],joint[1],8),(x+28,585,5),(foot[0],foot[1],7)]:
            c.put(c.mask(lambda p:p.ellipse(px,py,r+1)),MACHINE_INK)
            c.put(c.mask(lambda p:p.ellipse(px,py,r-1)),STEEL)
            machine_bolts(c,[(px,py)],r*.35)
        shoe=[(x-44,633),(x-34,625),(x+2,625),(x+13,633),(x+13,g),(x-44,g)]
        c.put(c.mask(lambda p:p.poly(shoe)),MACHINE_INK)
        c.put(c.mask(box(x-39,633,x+8,636)),MACHINE_EDGE)
        c.put(c.mask(lambda p:[p.rect(xx,637,xx+3,g) for xx in range(x-40,x+8,9)]),keel)
    # Taper the fore and aft ends independently; a raised cargo spine
    # and a sloped, armored chin distinguish the vessel from a road bus.
    outline=[(1322,310),(1394,304),(1440,286),(1712,286),(1740,300),
             (1826,300),(1882,314),(1929,341),(1954,374),(1980,422),
             (1965,474),(1941,519),(1910,548),(1342,548),(1300,522),(1300,334)]
    inner=[(1325,315),(1396,310),(1441,292),(1710,292),(1739,306),
           (1824,306),(1879,320),(1925,346),(1949,377),(1974,422),
           (1959,472),(1936,516),(1908,542),(1344,542),(1306,519),(1306,337)]
    c.put(c.mask(lambda p:p.poly(outline)),MACHINE_INK)
    body=c.mask(lambda p:p.poly(inner))
    c.put(body,cream)
    c.tone(body*np.clip((c.y-292)/250,0,1),-.13)
    # The spine is an actual separate enclosure, not a perspective face.
    spine=body*c.mask(lambda p:p.poly([(1390,309),(1442,290),(1711,290),(1740,308),(1740,318),(1390,318)]))
    c.put(spine,enamel)
    c.put(spine*c.mask(lambda p:p.line([(1402,308),(1445,295),(1708,295),(1732,308)],2)),STEEL_LIGHT)
    # Paired structural bands wrap only within the silhouette.
    c.put(body*c.mask(box(1300,316,1980,330)),orange)
    c.put(body*c.mask(box(1300,330,1980,333)),(238,174,97))
    c.put(body*c.mask(lambda p:p.poly([(1300,474),(1840,474),(1941,451),(1980,423),(1980,550),(1300,550)])),keel)
    c.put(body*c.mask(lambda p:p.line([(1303,474),(1840,474),(1941,451),(1974,426)],2)),(166,174,167))
    # Wide belly plates and seam joints on the visible structural skin.
    c.put(body*c.mask(lambda p:[p.line([(x,480),(x,542)],1.3) for x in (1410,1530,1650,1770,1886)]),MACHINE_INK,.65)
    c.put(body*c.mask(lambda p:[p.line([(x,299),(x,332)],1.4) for x in (1448,1580,1710,1810)]),MACHINE_INK,.7)
    # Cargo aperture, exactly at the original walking height and span.
    c.put(c.mask(box(HOLD_X0-10,333,HOLD_X1+10,CARGO_DECK+18)),MACHINE_INK)
    bay=c.mask(box(HOLD_X0,338,HOLD_X1,CARGO_DECK))
    c.put(bay,(47,57,57))
    c.put(bay*c.mask(box(HOLD_X0,366,HOLD_X1,423)),(63,74,72))
    c.put(bay*c.mask(lambda p:[p.rect(x-5,366,x+5,426) for x in (1360,1448,1536,1624,1708)]),(90,101,97))
    c.put(bay*c.mask(lambda p:[p.rect(x-5,366,x-3,426) for x in (1360,1448,1536,1624,1708)]),(126,137,126))
    # Retracted overhead shutter and clear game-supplied HOLD 2 placard.
    c.put(bay*c.mask(box(HOLD_X0,338,HOLD_X1,365)),inset)
    c.put(bay*c.mask(lambda p:[p.rect(HOLD_X0,y,HOLD_X1,y+1) for y in (340,344,361,364)]),keel)
    signboard(c,1373,339,1683,360,(42,56,57),(132,148,141),'hold_2',bolts=False)
    # Roller tracks on both jambs and strip lights under the header.
    for x in (HOLD_X0-4,HOLD_X1+4):
        c.put(c.mask(box(x-3,339,x+3,447)),STEEL_DARK)
        c.put(c.mask(box(x-1,340,x+1,447)),STEEL_LIGHT)
        machine_bolts(c,[(x,y) for y in (349,389,433)],1.5)
    for x in (1392,1518,1644):
        c.put(c.mask(box(x-21,365,x+21,371)),MACHINE_INK)
        c.put(c.mask(box(x-18,367,x+18,369)),(246,225,174))
        c.light(bay*c.mask(lambda p:p.ellipse(x,380,43,23),blur=8),GLOW,.18)
    # Wall-mounted cargo restraint rail and lashing eyes; no fake floor.
    c.put(bay*c.mask(box(HOLD_X0,410,HOLD_X1,415)),inset)
    c.put(bay*c.mask(box(HOLD_X0,410,HOLD_X1,411.5)),STEEL)
    machine_bolts(c,[(x,413) for x in range(1340,1720,22)],1.2)
    net=c.mask(lambda p:([p.line([(x,382),(x+28,426)],1.1) for x in np.arange(1630,1702,11)],
                         [p.line([(x,426),(x+28,382)],1.1) for x in np.arange(1630,1702,11)]))
    c.put(net*c.mask(box(1630,382,1720,426)),(161,145,109),.85)
    # Cargo cases with actual binding straps. Keep the middle open for play.
    for xa,xb,y,col in ((1342,1386,410,(131,94,59)),(1388,1424,418,(149,108,65)),(1667,1715,411,(106,122,115))):
        crate(c,xa,y,xb,CARGO_DECK,col)
        for x in (xa+7,xb-8):
            c.put(c.mask(box(x,y,x+3,CARGO_DECK)),(65,67,62))
            c.put(c.mask(box(x,y,x+1,CARGO_DECK)),(173,167,145))
        c.put(c.mask(box(xa+12,y+7,xb-12,y+13)),(209,197,157))
    # Existing cargo deck and threshold, kept at y448.
    c.put(c.mask(box(HOLD_X0,CARGO_DECK,HOLD_X1,CARGO_DECK+16)),keel)
    deck_edge(c,HOLD_X0,HOLD_X1,CARGO_DECK,STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.poly([(x,CARGO_DECK+5),(x+8,CARGO_DECK+5),(x+2,CARGO_DECK+12),(x-6,CARGO_DECK+12)]) for x in np.arange(HOLD_X0+8,HOLD_X1-4,18)]),HAZARD)
    machine_bolts(c,[(x,460) for x in np.arange(HOLD_X0+12,HOLD_X1-8,34)],1.3)
    # Cockpit: angular windshield follows the descending nose. Individual
    # pressure-glass panels, deep surround and a row of instrument lights.
    pane=[(1778,339),(1877,339),(1918,361),(1958,407),(1947,425),(1802,425),(1778,403)]
    c.put(c.mask(lambda p:p.poly(pane)),MACHINE_INK)
    canopy=c.mask(lambda p:p.poly([(1784,345),(1876,345),(1914,366),(1950,408),(1943,419),(1805,419),(1784,400)]))
    k.glass(canopy,.24,345,419,'pilot_canopy')
    c.put(canopy*(c.y>406),(41,70,75),.55)
    c.put(canopy*c.mask(lambda p:p.line([(1792,406),(1945,406)],2)),(137,185,181),.6)
    c.put(c.mask(lambda p:(p.line([(1835,345),(1844,419)],4),p.line([(1897,356),(1890,419)],4),p.line([(1934,385),(1918,419)],4))),MACHINE_INK)
    c.put(canopy*c.mask(lambda p:p.line([(1791,349),(1828,349),(1810,374)],2)),(214,236,223),.65)
    # Two painted identification stripes on the nose, safely outside the glazing.
    c.put(body*c.mask(lambda p:p.poly([(1959,422),(1968,418),(1960,440),(1951,445)])),orange)
    c.put(body*c.mask(lambda p:p.poly([(1946,443),(1954,440),(1947,456),(1939,460)])),(238,174,97))
    # Chin maneuvering ports and cockpit access door on service landing.
    machine_panel(c,1756,430,1817,512,(148,156,146))
    machine_panel(c,1764,437,1809,458,(62,89,95),bolts=False)
    c.put(c.mask(box(1806,472,1811,492)),MACHINE_INK)
    c.put(c.mask(box(1807,474,1809,490)),STEEL_LIGHT)
    c.put(c.mask(box(1759,507,1815,512)),STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.rect(x,441,x+3,444) for x in (1770,1776,1782)]),NEON_TEAL)
    machine_panel(c,1832,433,1918,456,(131,145,139))
    c.put(c.mask(lambda p:[p.rect(x,440,x+3,450) for x in np.arange(1840,1910,7)]),MACHINE_INK)
    machine_panel(c,1832,481,1905,525,(110,126,126))
    for x in (1852,1884):
        c.put(c.mask(lambda p:p.ellipse(x,503,13)),MACHINE_INK)
        c.put(c.mask(lambda p:p.ellipse(x,503,10)),STEEL)
        c.put(c.mask(lambda p:p.ellipse(x,503,7)),inset)
        c.put(c.mask(lambda p:p.ring(x,503,5,1.5)),(92,144,147))
    # Main exhaust bell sits below the open cargo deck. The upper
    # maneuvering thruster fits entirely aft of the cargo opening.
    for y, far, r in ((503,1370,31),(386,1324,25)):
        x0=1282
        neck=x0+(far-x0)*.23
        shoulder=x0+(far-x0)*.76
        pod=[(x0,y-r),(neck,y-r),(shoulder,y-r+4),
             (far,y-r+12),(far,y+r-12),(shoulder,y+r-4),
             (neck,y+r),(x0,y+r)]
        c.put(c.mask(lambda p:p.poly(pod)),MACHINE_INK)
        innerpod=c.mask(lambda p:p.poly([(x0+4,y-r+4),(neck,y-r+4),
             (shoulder-1,y-r+8),(far-4,y-r+14),(far-4,y+r-14),
             (shoulder-1,y+r-8),(neck,y+r-4),(x0+4,y+r-4)]))
        c.put(innerpod,(104,117,117))
        c.put(innerpod*c.mask(box(x0,y-r,x0+13,y+r)),inset)
        c.put(innerpod*c.mask(box(x0+5,y-r+8,x0+8,y+r-8)),(86,142,152))
        c.put(innerpod*c.mask(box(x0+14,y-r,x0+19,y+r)),STEEL_LIGHT)
        c.put(innerpod*c.mask(box(shoulder-5,y-r,far-7,y+r)),orange)
        c.put(innerpod*c.mask(lambda p:[p.rect(x,y-r,x+2,y+r) for x in np.arange(x0+23,shoulder-6,8)]),MACHINE_INK)
        machine_bolts(c,[(shoulder,y-r+12),(shoulder,y+r-12)],1.4)
    # Inspection panels under the bay; visible turbine grille and conduit.
    machine_panel(c,1378,490,1486,533,(120,134,130))
    machine_panel(c,1510,490,1650,533,(120,134,130))
    c.put(c.mask(box(1387,498,1477,504)),orange)
    c.put(c.mask(lambda p:[p.rect(x,502,x+3,523) for x in np.arange(1520,1640,9)]),MACHINE_INK)
    pipe(c,[(1662,511),(1678,511),(1678,525),(1736,525)],4,(148,100,67))
    machine_bolts(c,[(x,538) for x in np.arange(1360,1910,40)],1.4)
    # Navigation light housings and attachment eyes stay on the hull.
    for x,y,colour in ((1945,435,(228,106,52)),(1312,335,NEON_TEAL)):
        c.put(c.mask(box(x-6,y-5,x+6,y+5)),MACHINE_INK)
        c.put(c.mask(box(x-3,y-2,x+3,y+2)),colour)
    for x in (1455,1695):
        c.put(c.mask(lambda p:p.ring(x,304,6,2.5)),STEEL_DARK)
        c.put(c.mask(lambda p:p.line([(x-8,310),(x+8,310)],2)),STEEL_DARK)


# ---------------------------------------------------------------------------
# Main Street
# ---------------------------------------------------------------------------


def saloon_front(c, k):
    """The Wet Whistle: ornate two-storey false front, door 392..440, porch y=496."""
    x0,x1,top,g=160,640,200,BOARDWALK
    k.ground=g
    trim=(228,206,162); dark=(82,43,34)
    false_front(c,k,x0,x1,top,g,(143,62,48),"saloon")
    # A cut, curved false-front crown with an inset painted field. This is
    # joinery on the front elevation, not a perspective roof.
    crown=[(264,195),(264,182),(299,182),(314,168),(351,168),(365,156),
           (435,156),(449,168),(486,168),(501,182),(536,182),(536,195)]
    c.put(c.mask(lambda p:p.poly(crown)),dark)
    c.put(c.mask(lambda p:p.line(crown,5)),trim)
    c.put(c.mask(lambda p:p.poly([(281,190),(318,176),(356,176),(370,163),(430,163),
                                 (444,176),(482,176),(519,190)])),(116,43,39))
    brass=(199,152,75)
    # Small brass whistle motif at the crown; tube, aperture and mouthpiece.
    c.put(c.mask(lambda p:p.poly([(378,180),(391,174),(410,174),(420,181),(424,181),(424,187),(399,187),(393,182),(378,182)])),brass)
    c.put(c.mask(lambda p:p.rect(404,177,415,181)),dark)
    c.put(c.mask(lambda p:p.line([(393,176),(409,176)],1.2)),trim)
    # Painted pilasters and a frieze of inset panels at the corners.
    for x in (181,619):
        c.put(c.mask(box(x-7,221,x+7,441)),dark)
        c.put(c.mask(box(x-3,225,x+3,437)),(167,83,59))
        for y in (221,265,433):
            c.put(c.mask(box(x-10,y,x+10,y+5)),trim)
    for x in (230,330,470,570):
        c.put(c.mask(box(x-28,247,x+28,258)),dark)
        c.put(c.mask(box(x-24,249,x+24,251)),brass)
        c.put(c.mask(lambda p:p.ellipse(x,253,3,2)),trim)
    # Fan-shaped pediment detail and an upper neon cocktail emblem.
    c.put(c.mask(lambda p: p.poly([(350,top+20),(450,top+20),(435,top+42),(365,top+42)])),dark)
    c.put(c.mask(lambda p: p.line([(369,top+30),(400,top+23),(431,top+30)],2)),trim)
    for cx in (230,330,470,570):
        shop_window(c,k,cx,286,40,67,("saloon_up",cx),trim=trim,lit=.5,arch=True,shutters=(104,52,41))
    # Curtains are visibly inside the arched glass, with tied lower hems.
    for cx in (230,330,470,570):
        for side in (-1,1):
            pts=[(cx+side*5,299),(cx+side*17,299),(cx+side*17,345),(cx+side*11,336),(cx+side*14,323)]
            c.put(c.mask(lambda p:p.poly(pts)),(157,62,55))
            c.put(c.mask(lambda p:p.line([(cx+side*13,302),(cx+side*15,322),(cx+side*11,335)],1.3)),(211,122,87))
            c.put(c.mask(lambda p:p.line([(cx+side*10,335),(cx+side*17,338)],1.6)),brass)
        c.put(c.mask(box(cx-18,327,cx+18,329)),trim)
    upper_balcony(c,180,620,390,trim,dark)
    # Pier caps and brackets give the balcony a structural rhythm.
    for x in (182,282,400,518,618):
        c.put(c.mask(box(x-3,351,x+3,392)),dark)
        c.put(c.mask(box(x-5,348,x+5,354)),brass)
        c.put(c.mask(box(x-5,385,x+5,391)),trim)
    for x in (208,304,496,592):
        c.put(c.mask(lambda p:p.poly([(x-9,398),(x+9,398),(x+6,408),(x,419),(x-6,408)])),dark)
        c.put(c.mask(lambda p:p.line([(x-4,400),(x-2,410),(x,415)],1.5)),brass)
    # House name is a live room label at y=464; its board is behind that label.
    signboard(c,286,446,546,482,dark,trim,"saloon_sign",accent=None)
    gx,gy=416,415
    neon(c,[(gx-21,gy-14),(gx+21,gy-14),(gx,gy+4),(gx-21,gy-14)],NEON_PINK,2.1)
    neon(c,[(gx,gy+4),(gx,gy+15),(gx-10,gy+15),(gx+10,gy+15)],NEON_PINK,1.7)
    neon(c,[(gx+28,gy-13),(gx+34,gy-3),(gx+28,gy+3),(gx+23,gy-3),(gx+28,gy-13)],NEON_TEAL,1.5)
    for cx in (274,552):
        shop_window(c,k,cx,526,86,58,("saloon_low",cx),trim=trim,lit=.75)
    # Frosted lower glass and curtains, with the bottom rail left intact.
    for cx in (274,552):
        c.put(c.mask(box(cx-40,557,cx+40,580)),(121,72,49),.32)
        c.put(c.mask(lambda p:[p.line([(cx-38+q,559),(cx-38+q,580)],1.2) for q in range(0,78,7)]),(230,168,104),.65)
        c.put(c.mask(box(cx-40,556,cx+40,558)),trim)
    door_surround(c,392,440,g)
    porch(c,k,208,608,PORCH,g,[214,340,470,602],"saloon")
    for x in (354,478): wall_lantern(c,x,540)


def store_front(c, k):
    """Dry goods and ship parts, with tall display windows and painted joinery."""
    x0,x1,top,g=648,1120,240,BOARDWALK
    k.ground=g
    trim=(216,205,174); dark=(54,74,78)
    false_front(c,k,x0,x1,top,g,(91,126,131),"store")
    # Raised cast-metal cornice and stockroom identity above the facade.
    c.put(c.mask(lambda p:p.poly([(782,234),(782,225),(810,225),(823,216),(945,216),(958,225),(986,225),(986,234)])),dark)
    c.put(c.mask(lambda p:p.line([(782,233),(782,225),(810,225),(823,216),(945,216),(958,225),(986,225),(986,233)],3)),trim)
    # Winged gear badge (the live sign still supplies the shop name).
    gx,gy=884,236
    c.put(c.mask(lambda p:p.poly([(835,228),(867,228),(874,235),(894,235),(901,228),(933,228),(923,237),(899,242),(869,242),(845,237)])),(145,170,166))
    c.put(c.mask(lambda p:p.ellipse(gx,gy,14)),dark)
    c.put(c.mask(lambda p:p.ring(gx,gy,11,4)),PAL['brass'])
    c.put(c.mask(lambda p:p.ellipse(gx,gy,3)),trim)
    c.put(c.mask(lambda p:[p.line([(gx+9*math.cos(a),gy+9*math.sin(a)),(gx+13*math.cos(a),gy+13*math.sin(a))],3) for a in np.linspace(0,math.tau,8,endpoint=False)]),PAL['brass'])
    # Tall pilasters and a wide transom define the upper stockroom.
    # Ventilated upper stockroom frieze with a row of framed louver panels.
    for x in (730,880,1040):
        c.put(c.mask(box(x-32,267,x+32,285)),dark)
        c.put(c.mask(lambda p: [p.rect(x-27,y,x+27,y+2) for y in (271,276,281)]),trim,.68)
    for x in (814,950):
        c.put(c.mask(box(x-4,top+20,x+4,432)),dark)
        c.put(c.mask(box(x-2,top+20,x+1,432)),trim,.75)
    for cx in (730,880,1040):
        shop_window(c,k,cx,306,56,75,("store_up",cx),trim=trim,lit=.12)
    facade_band(c,x0+12,x1-12,418,trim,dark)
    signboard(c,730,446,1014,482,dark,trim,"store_sign",accent=None)
    for cx in (753,1002):
        shop_window(c,k,cx,519,130,65,("store_low",cx),trim=trim,display=True)
    # Display shelves stocked by product class: stacked dry-goods tins,
    # a sack with stitched top and actual ship-service components.
    c.put(c.mask(lambda p:[p.rect(x,546,x+124,548) for x in (691,940)]),(129,102,74))
    for i,x in enumerate((696,712,729)):
        y=552+(i%2)*5; col=((177,102,57),(183,166,117),(103,140,132))[i]
        c.put(c.mask(box(x,y,x+13,578)),scale(col,.65))
        c.put(c.mask(box(x+1,y+1,x+12,576)),col)
        c.put(c.mask(lambda p:(p.ellipse(x+6.5,y+1,6,2),p.rect(x+2,y+9,x+11,y+16))),(226,208,167))
        c.put(c.mask(lambda p:p.rect(x+4,y+11,x+9,y+12)),dark)
    for x,w,h in ((748,23,24),(772,27,31)):
        pts=[(x,578),(x+2,578-h+5),(x+6,578-h),(x+w-5,578-h),(x+w-2,578-h+7),(x+w,578)]
        c.put(c.mask(lambda p:p.poly(pts)),(92,73,49))
        c.put(c.mask(lambda p:p.poly([(x+2,577),(x+4,578-h+6),(x+7,579-h),(x+w-6,579-h),(x+w-3,578-h+7),(x+w-2,577)])),(184,158,111))
        c.put(c.mask(box(x+6,578-h+4,x+w-6,578-h+6)),PLANK_DARK)
        c.put(c.mask(lambda p:p.line([(x+4,573),(x+6,560)],1.2)),(218,193,143))
    # Two fittings with flanged ends, a fan bearing and a power pack.
    for x,r in ((952,10),(980,13)):
        yy=578-r-1
        c.put(c.mask(lambda p:p.ellipse(x,yy,r)),MACHINE_INK)
        c.put(c.mask(lambda p:p.ring(x,yy,r-1,3)),STEEL_LIGHT)
        c.put(c.mask(lambda p:p.ellipse(x,yy,3)),STEEL)
        c.put(c.mask(lambda p:[p.line([(x,yy),(x+(r-3)*math.cos(a),yy+(r-3)*math.sin(a))],1.8) for a in np.linspace(0,math.tau,5,endpoint=False)]),STEEL)
    machine_panel(c,1002,552,1035,578,HULL_ORANGE)
    c.put(c.mask(box(1010,547,1027,552)),STEEL_DARK)
    c.put(c.mask(box(1013,547,1024,549)),STEEL_LIGHT)
    c.put(c.mask(box(1008,560,1029,566)),STEEL_DARK)
    c.put(c.mask(box(1010,562,1020,564)),NEON_TEAL)
    c.put(c.mask(lambda p:[p.rect(x,570,x+1,575) for x in range(1011,1029,4)]),MACHINE_INK)
    # Upper shelf: packaged spares and sample fasteners.
    for x in (696,716,736,756,776,796):
        c.put(c.mask(box(x,532,x+12,545)),(135,109,75))
        c.put(c.mask(box(x+2,536,x+10,540)),(215,204,172))
    for x in (946,965,984,1003,1022,1041):
        c.put(c.mask(lambda p:p.ring(x+4,538,5,2)),STEEL_LIGHT)
    # A subtle glass highlight, then the window's mullions in front of stock.
    for cx in (753,1002):
        xa=cx-65
        c.put(c.mask(lambda p:p.line([(xa+4,522),(xa+22,542)],1.3)),(194,219,212),.42)
        c.put(c.mask(lambda p:[p.rect(x,519,x+1.5,584) for x in (xa+130/3,xa+260/3)]),scale(trim,.78))
    door_surround(c,860,900,g,92)
    porch(c,k,672,1072,PORCH,g,[678,820,944,1066],"store")


def water_tower(c, k):
    """Water tank, structural trestle and the Marshal's live ordinance board.

    Walk stays x1200..1440 at y400; service pipe joins the separate prop
    at (1440,419). The wanted notice is separate from the live text field.
    """
    g=STREET
    k.ground=g
    wood=(124,87,56); beam_dark=(65,48,35); beam_light=(180,133,82)
    # Paired heavy uprights, footings, cross braces and bolted gussets.
    for x in (1290,1350):
        c.put(c.mask(box(x-4,TOWER+11,x+4,g)),beam_dark)
    for x in (1214,1426):
        c.put(c.mask(box(x-9,TOWER,x+9,g-7)),beam_dark)
        c.put(c.mask(box(x-6,TOWER+3,x+5,g-9)),wood)
        c.put(c.mask(box(x-6,TOWER+3,x-4,g-9)),beam_light)
        c.put(c.mask(box(x-12,g-10,x+12,g)),STEEL_DARK)
        c.put(c.mask(box(x-10,g-10,x+10,g-8)),STEEL_LIGHT)
    for ya,yb in ((414,506),(516,626)):
        for xa,xb in ((1214,1426),(1426,1214)):
            c.put(c.mask(lambda p:p.line([(xa,ya),(xb,yb)],10)),beam_dark)
            c.put(c.mask(lambda p:p.line([(xa,ya),(xb,yb)],6)),wood)
            c.put(c.mask(lambda p:p.line([(xa,ya-1.8),(xb,yb-1.8)],1.5)),beam_light)
        c.put(c.mask(box(1205,yb-3,1435,yb+5)),beam_dark)
        c.put(c.mask(box(1207,yb-3,1433,yb-1)),beam_light)
    for x in (1214,1426):
        for y in (419,510,621):
            machine_panel(c,x-12,y-10,x+12,y+10,STEEL_DARK)
    # Timber platform with joists; top edge is the actual gameplay walk.
    c.put(c.mask(box(1200,TOWER,1440,TOWER+14)),beam_dark)
    c.put(c.mask(box(1200,TOWER+4,1440,TOWER+10)),wood)
    c.put(c.mask(lambda p:[p.rect(x,TOWER+9,x+6,TOWER+14) for x in range(1204,1439,24)]),beam_light)
    # Tank stave cladding, dark outline and metal tension hoops.
    tx0,tx1,ttop=1226,1414,268
    c.put(c.mask(box(tx0-3,ttop-1,tx1+3,TOWER)),beam_dark)
    planks(c,None,tx0,ttop,tx1,TOWER,(146,105,68),step=8,vertical=True,tag='tank')
    staves=c.mask(box(tx0,ttop,tx1,TOWER))
    c.tone(staves*np.clip((c.x-1320)/94,-1,1),-.18)
    c.put(staves*c.mask(lambda p:[p.rect(x,ttop,x+1.2,TOWER) for x in range(tx0+3,tx1-2,8)]),beam_light,.8)
    for y in (280,315,352,385):
        c.put(c.mask(box(tx0-3,y,tx1+3,y+7)),MACHINE_INK)
        c.put(c.mask(box(tx0-1,y+1,tx1+1,y+5)),STEEL_DARK)
        c.put(c.mask(box(tx0-1,y+1,tx1+1,y+2)),STEEL_LIGHT,.65)
        machine_panel(c,1355,y-2,1377,y+9,STEEL)
    # Conical sheet-metal roof with standing seams clipped to the profile.
    roof=[(1216,269),(1320,212),(1424,269)]
    c.put(c.mask(lambda p:p.poly(roof)),MACHINE_INK)
    lid=c.mask(lambda p:p.poly([(1223,266),(1320,216),(1417,266)]))
    c.put(lid,(128,128,119))
    c.put(lid*c.mask(lambda p:[p.line([(1320,216),(x,266)],2.3) for x in range(1224,1420,22)]),STEEL_DARK)
    c.put(lid*c.mask(lambda p:[p.line([(1320,217),(x+2,266)],1.1) for x in range(1224,1418,22)]),STEEL_LIGHT)
    c.put(c.mask(box(1216,265,1424,271)),MACHINE_INK)
    c.put(c.mask(box(1217,265,1423,267)),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.poly([(1311,215),(1315,207),(1325,207),(1329,215)])),STEEL_DARK)
    # A sight glass with calibrated ticks and attached feed/return fittings.
    for y in (294,370):
        pipe(c,[(1381,y),(1396,y),(1396,y+3)],2.6,STEEL_DARK)
    c.put(c.mask(box(1388,290,1404,374)),MACHINE_INK)
    c.put(c.mask(box(1391,293,1401,371)),(79,125,133))
    c.put(c.mask(box(1393,322,1399,369)),(111,202,209))
    c.put(c.mask(box(1393,295,1395,369)),(198,223,211),.75)
    c.put(c.mask(lambda p:[p.rect(1389,y,1393,y+1) for y in range(299,369,11)]),STEEL_LIGHT)
    # Ladder to tank inspection hatch, supported at the tank wall.
    for y in (299,367):
        c.put(c.mask(box(1201,y,1231,y+4)),STEEL_DARK)
    # Outlet and valve connect directly to the separate service pipe.
    pipe(c,[(1414,359),(1439,359),(1439,419),(1440,419)],5.0,STEEL_DARK)
    pipe(c,[(1414,359),(1439,359),(1439,419),(1440,419)],2.8,HULL_ORANGE)
    machine_panel(c,1427,353,1451,365,STEEL_DARK)
    machine_valve(c,1439,375,9)
    c.put(c.mask(box(1433,412,1445,419)),STEEL_DARK)
    # Low handrail behind the walking surface, not an additional ledge.
    c.put(c.mask(lambda p:[p.rect(x,TOWER-19,x+2,TOWER) for x in range(1201,1441,19)]),beam_dark)
    c.put(c.mask(box(1200,TOWER-20,1440,TOWER-17)),wood)
    deck_edge(c,1200,1440,TOWER,PLANK_LIGHT)
    # Preserve the original ordinance board extent and the four live text
    # lines. The board intentionally stands in front of the adjoining shop.
    for x in (1080,1560):
        c.put(c.mask(box(x-6,432,x+6,g)),beam_dark)
        c.put(c.mask(box(x-3,432,x+3,g)),wood)
        c.put(c.mask(box(x-3,551,x-1,g)),beam_light)
    c.put(c.mask(box(1056,432,1584,548)),beam_dark)
    board=c.mask(box(1060,435,1580,545))
    c.put(board,(82,65,49))
    c.tone(board*(c.noise('ordinance',18,4,2)-.5),.10)
    c.put(c.mask(box(1058,432,1582,434)),beam_light)
    c.put(c.mask(box(1058,546,1582,548)),wood)
    # Only framing at the edge; no decoration behind the four text lines.
    machine_bolts(c,[(1062,438),(1578,438),(1062,542),(1578,542)],1.1)
    # Wanted poster on a short adjacent post below the ordinance board,
    # outside the path of the service pipe and the neighboring livery art.
    post(c,1516,555,g,7,TIMBER)
    c.put(c.mask(box(1495,556,1537,616)),beam_dark)
    c.put(c.mask(lambda p:p.poly([(1499,560),(1533,559),(1534,610),(1500,612)])),(232,220,186))
    c.put(c.mask(lambda p:(p.ellipse(1516,577,7,9),p.poly([(1505,593),(1508,585),(1524,585),(1527,593)]))), (101,80,61))
    c.put(c.mask(lambda p:[p.rect(1505,y,1527-(y%3)*2,y+1) for y in (598,603,607)]),beam_dark)
    machine_bolts(c,[(1516,562)],1.0)


def livery_front(c, k):
    """Bell's Livery: a barn with a gambrel roof, x 1616..2140, its door at
    x 1880..1928; a lean-to over the boardwalk (y 496, x 1664..2096)."""
    x0, x1, g = 1624, 2132, BOARDWALK
    k.ground = g
    eave = 330
    barn = c.mask(lambda p: p.poly([(x0, g), (x0, eave), (x0 + 70, 230), (1878, 178), (x1 - 70, 230), (x1, eave), (x1, g)]))
    planks(c, None, x0, 178, x1, g, (156, 70, 50), step=7.0, vertical=True, tag="barn")
    c.alpha[:] = c.alpha * barn
    c.tone(barn * np.clip((c.y - 178) / (g - 178), 0, 1), -0.14)
    roof = c.mask(lambda p: p.line([(x0 - 10, eave + 6), (x0 + 70, 230), (1878, 172), (x1 - 70, 230), (x1 + 10, eave + 6)], 9))
    c.put(roof, (84, 76, 70))
    c.put(c.mask(lambda p: p.line([(x0 - 10, eave + 2), (x0 + 70, 226), (1878, 168), (x1 - 70, 226), (x1 + 10, eave + 2)], 2)), (150, 140, 128))
    cream=(219,202,173); dark=(94,45,34)
    c.put(c.mask(lambda p: p.line([(x0+4,g),(x0+4,eave),(x0+70,234),(1878,181),(x1-70,234),(x1-4,eave),(x1-4,g)],9)),dark)
    c.put(c.mask(lambda p: p.line([(x0+4,g),(x0+4,eave),(x0+70,234),(1878,181),(x1-70,234),(x1-4,eave),(x1-4,g)],4)),cream)
    facade_band(c,x0+12,x1-12,337,cream,dark)
    for x in (1750,2006):
        c.put(c.mask(box(x-5,349,x+5,442)),dark)
        c.put(c.mask(box(x-2,349,x+2,442)),cream)
    # Actual hayloft aperture: hinged side doors, framed hay stack,
    # steel hoist trolley and a cable hanging from its sheave.
    c.put(c.mask(box(1837,225,1919,308)),dark)
    c.put(c.mask(box(1844,232,1912,301)),(37,30,26))
    c.put(c.mask(lambda p:p.poly([(1845,291),(1853,279),(1878,276),(1900,282),(1911,291),(1911,301),(1845,301)])),(165,126,65))
    c.put(c.mask(lambda p:[p.line([(x,290),(x+5,300)],1.2) for x in range(1845,1907,5)]),HAY)
    for xa,xb in ((1811,1840),(1916,1945)):
        c.put(c.mask(box(xa,233,xb,306)),dark)
        c.put(c.mask(box(xa+3,236,xb-3,303)),(161,76,51))
        c.put(c.mask(lambda p:(p.rect(xa+3,238,xb-3,242),p.rect(xa+3,298,xb-3,302),p.line([(xa+4,242),(xb-4,298)],3))),cream)
        machine_bolts(c,[(xa+6,241),(xa+6,299)],1.3)
    c.put(c.mask(box(1838,225,1918,229)),cream)
    c.put(c.mask(box(1838,303,1918,307)),cream)
    # Overhead beam is carried on a bracket; cable does not float.
    c.put(c.mask(lambda p:p.poly([(1864,221),(1864,210),(1890,210),(1890,214),(1958,214),(1958,222)])),TIMBER)
    c.put(c.mask(box(1866,214,1957,217)),PLANK_LIGHT)
    c.put(c.mask(lambda p:p.line([(1888,222),(1906,222),(1888,244)],4)),TIMBER)
    machine_panel(c,1940,217,1956,229,STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(1948,233,7)),MACHINE_INK)
    c.put(c.mask(lambda p:p.ring(1948,233,5,2)),STEEL_LIGHT)
    rope_line(c,[(1948,238),(1948,330)],1.6)
    c.put(c.mask(lambda p:p.line([(1948,330),(1948,337),(1953,340),(1957,337),(1957,334)],2.5)),STEEL_DARK)
    # White trim: the barn's X-braced doors either side of the real door.
    for xa in (1770, 1960):
        c.put(c.mask(lambda p: (p.rect(xa, 520, xa + 80, 524), p.rect(xa, g - 4, xa + 80, g), p.rect(xa, 520, xa + 4, g), p.rect(xa + 76, 520, xa + 80, g),
                                p.line([(xa, 520), (xa + 80, g)], 3), p.line([(xa + 80, 520), (xa, g)], 3))), (232, 222, 200))
    # Give the closed stable doors proper hinges and latch plates.
    for xa in (1770,1960):
        for y in (534,g-14):
            c.put(c.mask(box(xa+3,y,xa+19,y+4)),STEEL_DARK)
            machine_bolts(c,[(xa+6,y+2),(xa+16,y+2)],1.1)
        c.put(c.mask(box(xa+59,g-51,xa+70,g-45)),STEEL_DARK)
        c.put(c.mask(lambda p:p.ring(xa+65,g-47,3,1.3)),STEEL_LIGHT)
    door_surround(c, 1880, 1928, g)
    for cx in (1700,2056):
        shop_window(c,k,cx,376,40,46,("barn_w",cx),trim=cream,lit=.18)
    signboard(c,1728,446,2080,482,dark,cream,"livery_sign",accent=None)
    porch(c, k, 1664, 2096, PORCH, g, [1670, 1760, 2000, 2090], "livery")
    hitching_rail(c, 1738, 1850, g - 26, g)
    # Tack rack with a recognizable saddle (horn, cantle, skirts, stirrup).
    c.put(c.mask(box(1699,g-35,1756,g-30)),TIMBER)
    for x in (1705,1750):
        c.put(c.mask(box(x-2,g-30,x+2,g)),TIMBER)
    saddle=[(1708,g-38),(1709,g-56),(1717,g-59),(1726,g-51),(1738,g-50),
            (1742,g-58),(1747,g-58),(1748,g-50),(1752,g-39),(1748,g-31),(1729,g-36),(1715,g-31)]
    c.put(c.mask(lambda p:p.poly(saddle)),(66,39,27))
    c.put(c.mask(lambda p:p.poly([(1711,g-39),(1712,g-54),(1717,g-55),(1727,g-47),(1740,g-47),(1744,g-55),(1746,g-49),(1748,g-40),(1745,g-34),(1728,g-39),(1716,g-34)])),(150,83,44))
    c.put(c.mask(lambda p:p.line([(1727,g-42),(1731,g-20)],3)),(91,55,35))
    c.put(c.mask(lambda p:p.ring(1731,g-16,4.5,1.8)),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.line([(1712,g-43),(1728,g-40),(1745,g-43)],1.2)),(208,143,80))
    # Horseshoe emblem with visible open ends and nail holes.
    shoe=c.mask(lambda p: p.ring(1904,398,22,6))*c.mask(box(1876,392,1932,426))
    c.put(shoe,STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x,y,1.4) for x,y in ((1885,400),(1889,411),(1919,411),(1923,400))]),STEEL_LIGHT)


def assay_front(c, k):
    """The assay office: adobe with a stepped parapet, x 2140..2656, a scale
    in the window, a dish on the roof; the porch roof (y 496, x 2160..2592)."""
    x0, x1, top, g = 2148, 2648, 280, BOARDWALK
    k.ground = g
    k.wall(x0, top, x1, g, ADOBE, "plaster", tag="assay")
    c.put(c.mask(box(x0, g - 18, x1, g)), mix(ADOBE, TIMBER, 0.28), 0.9)
    cx = (x0 + x1) / 2
    c.put(c.mask(lambda p: p.poly([(x0, top), (x0 + 80, top), (x0 + 80, top - 20), (cx - 60, top - 20), (cx - 60, top - 40),
                                   (cx + 60, top - 40), (cx + 60, top - 20), (x1 - 80, top - 20), (x1 - 80, top), (x1, top), (x1, top + 4), (x0, top + 4)])), ADOBE)
    c.put(c.mask(lambda p: [p.rect(x, top + 30, x + 10, top + 36) for x in np.arange(x0 + 20, x1 - 20, 40)]), TIMBER)
    k.eave_shade(x0, x1, top + 36, 6)
    rim=(235,203,152); dark=(111,78,52)
    c.put(c.mask(lambda p: p.line([(x0,top),(x0+80,top),(x0+80,top-20),(cx-60,top-20),(cx-60,top-40),(cx+60,top-40),(cx+60,top-20),(x1-80,top-20),(x1-80,top),(x1,top)],6)),rim)
    c.put(c.mask(box(x0+4,584,x1-4,g)),dark)
    c.put(c.mask(lambda p: [p.rect(x,586,x+28,g-2) for x in np.arange(x0+5,x1-25,30)]),mix(ADOBE,(151,125,92),.6))
    # Stone piers, adobe courses and a recessed decorative frieze.
    for x in (2163,2633):
        c.put(c.mask(box(x-8,top+42,x+8,g-23)),dark)
        c.put(c.mask(box(x-5,top+44,x+5,g-25)),(202,158,110))
        for y in range(top+48,g-25,28):
            c.put(c.mask(box(x-6,y,x+6,y+1.6)),dark,.75)
    c.put(c.mask(box(2176,top+52,2620,top+56)),dark)
    c.put(c.mask(box(2176,top+52,2620,top+53.5)),rim)
    for x in range(2182,2616,26):
        if abs(x-cx)>45:
            c.put(c.mask(lambda p:p.poly([(x,top+68),(x+5,top+62),(x+10,top+68),(x+5,top+74)])),(163,115,74))
    # A copper sunburst medallion under the stepped parapet.
    c.put(c.mask(lambda p: p.ellipse(cx,335,32)),dark)
    c.put(c.mask(lambda p: p.ring(cx,335,29,3)),rim)
    c.put(c.mask(lambda p: p.ellipse(cx,335,10)),(179,133,66))
    c.put(c.mask(lambda p: [p.line([(cx+14*math.cos(a),335+14*math.sin(a)),(cx+24*math.cos(a),335+24*math.sin(a))],2) for a in np.linspace(0,math.tau,12,endpoint=False)]),rim)
    signboard(c,2266,446,2486,482,dark,rim,"assay_sign",accent=None)
    for cx_ in (2240, 2560):
        shop_window(c,k,cx_,348,54,74,("assay_w",cx_),trim=rim,lit=.22,arch=True)
    shop_window(c,k,2430,520,130,64,"assay_low",trim=rim,display=True)
    # The brass assay balance has a fixed pivot, two hanging pans and
    # sample ore/weights. It sits on the shop window's display shelf.
    brass=(224,180,86); shadow=(104,74,38)
    c.put(c.mask(box(2371,577,2490,581)),PLANK_DARK)
    c.put(c.mask(lambda p:p.poly([(2414,575),(2419,570),(2425,570),(2425,541),(2419,538),(2430,532),(2441,538),(2435,541),(2435,570),(2441,570),(2446,575)])),shadow)
    c.put(c.mask(box(2428,541,2432,572)),brass)
    c.put(c.mask(box(2418,574,2442,577)),brass)
    c.put(c.mask(lambda p:p.line([(2389,543),(2430,539),(2470,535)],3.2)),brass)
    c.put(c.mask(lambda p:p.ellipse(2430,539,3)),shadow)
    c.put(c.mask(lambda p:p.ellipse(2430,539,1.5)),rim)
    for x,y in ((2389,543),(2470,535)):
        pan=y+24
        c.put(c.mask(lambda p:p.line([(x-10,pan),(x,y),(x+10,pan)],1.1)),brass)
        c.put(c.mask(lambda p:p.ellipse(x,pan,11,4)),shadow)
        c.put(c.mask(lambda p:p.ellipse(x,pan-1,10,2)),brass)
    c.put(c.mask(lambda p:p.poly([(2382,566),(2384,560),(2388,557),(2393,559),(2396,565)])),(143,157,148))
    c.put(c.mask(box(2466,553,2474,558)),STEEL_DARK)
    c.put(c.mask(box(2468,551,2472,553)),STEEL_LIGHT)
    # Small specimen vials and a lockable ingot box beneath the scale.
    for x in (2370,2378,2480):
        c.put(c.mask(box(x,569,x+5,577)),(138,177,170))
        c.put(c.mask(box(x,568,x+5,570)),shadow)
    # Frame mullions are in front of the display.
    c.put(c.mask(lambda p:[p.rect(x,520,x+1.5,584) for x in (2365+130/3,2365+260/3)]),scale(rim,.78))
    door_surround(c, 2296, 2336, g, 92)
    machine_panel(c,2310,530,2322,539,STEEL_DARK)
    c.put(c.mask(box(2312,532,2320,534)),(119,197,182))
    # Antenna's mast and cable connect to the building rather than floating.
    pipe(c,[(2580,252),(2580,281),(2607,281),(2607,314)],1.9,STEEL_DARK)
    machine_panel(c,2597,314,2617,333,(106,119,115))
    porch(c, k, 2160, 2592, PORCH, g, [2166, 2290, 2460, 2586], "assay")
    crate(c, 2180, g - 24, 2210, g, PLANK_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(2190 + i * 8, g - 30 - (i % 2) * 5, 5, 4) for i in range(3)]), (110, 120, 128), 0.85)


# ---------------------------------------------------------------------------
# The Wet Whistle and the livery
# ---------------------------------------------------------------------------


def upright_piano(c, _):
    c.put(c.mask(box(1100, 384, 1190, 464)), (48, 30, 24))
    c.put(c.mask(box(1100, 420, 1190, 428)), (236, 230, 216))
    c.put(c.mask(lambda p: [p.rect(x, 420, x + 1.6, 425) for x in np.arange(1103, 1190, 5)]), (20, 20, 20))
    c.put(c.mask(lambda p: [p.ellipse(x, 448, 3) for x in (1112, 1178)]), (200, 160, 80), 0.7)
    c.put(c.mask(lambda p: p.ellipse(1176, 400, 2.4)), (190, 150, 100))


def tavern_piano(c, k):
    # Use the same upright case with a keyboard shelf, trestle feet and bench.
    upright_piano(c, k)
    c.put(c.mask(box(1099, 384, 1193, 462)), (65, 39, 28))
    c.put(c.mask(box(1099, 384, 1184, 390)), (126, 78, 44))
    c.put(c.mask(box(1103, 390, 1185, 416)), (89, 52, 35))
    c.put(c.mask(box(1108, 394, 1180, 412)), (65, 40, 29))
    c.put(c.mask(box(1110, 395, 1178, 396)), (118, 74, 44))
    c.put(c.mask(box(1186, 387, 1193, 460)), (100, 61, 39))
    c.put(c.mask(box(1099, 415, 1195, 419)), (137, 85, 52))
    c.put(c.mask(box(1103, 419, 1200, 426)), (236, 223, 195))
    c.put(c.mask(lambda p: [p.rect(x, 419, x + 1.3, 423) for x in np.arange(1105, 1199, 4.4)]), (44, 32, 30))
    c.put(c.mask(box(1102, 426, 1201, 430)), (104, 63, 42))
    c.put(c.mask(box(1120, 436, 1177, 461)), (54, 33, 26))
    c.put(c.mask(box(1117, 434, 1178, 436)), (103, 62, 42))
    c.put(c.mask(box(1102, 458, 1112, 464)), (57, 35, 25))
    c.put(c.mask(box(1185, 458, 1194, 464)), (57, 35, 25))
    c.put(c.mask(lambda p: [p.ellipse(x, 461, 2.1, 1.4) for x in (1147, 1154, 1161)]), (194, 147, 68))
    c.put(c.mask(box(1201, 442, 1205, 464)), (52, 30, 25))
    c.put(c.mask(box(1220, 442, 1224, 464)), (52, 30, 25))
    c.put(c.mask(box(1198, 440, 1227, 446)), (113, 60, 46))
    c.put(c.mask(box(1198, 437, 1227, 441)), (155, 94, 62))
    c.put(c.mask(box(1204, 450, 1220, 453)), (52, 30, 25))


def saloon_room(c, k):
    """The saloon inside: the back bar, the balcony (y 352, x 240..688) on
    posts, the stair landing (y 432, x 672..784), the stage (x 1008..1264,
    top 464), and the chalk board (y 120)."""
    x0, x1, top, g = 16, 1264, 32, 512
    k.ground = g
    wall = c.mask(box(x0, top, x1, g))
    c.put(wall, (122, 70, 52))
    stripe = ((c.x // 12) % 2).astype(np.float32)
    c.put(wall * stripe * c.mask(box(x0, top, x1, 380)), (132, 78, 58))
    planks(c, None, x0, 380, x1, g, PLANK_DARK, step=6.0, tag="wainscot")
    c.put(c.mask(box(x0, 376, x1, 382)), TIMBER)
    c.tone(wall * np.clip(1 - (c.y - top) / 60, 0, 1), -0.25)
    # The chalk board of prices (the label is its words).
    board = c.mask(box(110, 108, 770, 152))
    c.put(board, (40, 46, 42))
    c.put(c.mask(lambda p: (p.rect(106, 104, 774, 108), p.rect(106, 152, 774, 156))), TIMBER)
    # The back bar: shelves of bottles under a mirror.
    c.put(c.mask(box(780, 300, 1000, 420)), (70, 44, 30))
    mirror = c.mask(box(800, 196, 980, 290))
    k.glass(mirror, 0.3, 196, 290, "mirror")
    c.put(c.mask(lambda p: (p.rect(794, 190, 986, 196), p.rect(794, 290, 986, 296), p.rect(794, 190, 800, 296), p.rect(980, 190, 986, 296))), (200, 160, 80))
    rng = c.rand("bottles")
    for shelf in (330, 372, 414):
        c.put(c.mask(box(784, shelf, 996, shelf + 3)), PLANK_LIGHT)
        for x in np.arange(792, 990, 11):
            col = rng.choice([(70, 120, 70), (140, 90, 40), (180, 180, 170), (110, 40, 40), (90, 230, 220)])
            h = rng.uniform(16, 26)
            c.put(c.mask(lambda p: (p.rect(x, shelf - h, x + 6, shelf), p.rect(x + 2, shelf - h - 6, x + 4, shelf - h))), col, 0.95)
    # The counter.
    counter = c.mask(box(770, 440, 1000, g))
    planks(c, None, 770, 440, 1000, g, (98, 60, 38), step=8.0, vertical=True, tag="counter")
    c.put(c.mask(box(764, 434, 1006, 442)), (150, 104, 64))
    c.put(c.mask(box(764, 434, 1006, 436)), (210, 170, 110))
    c.put(c.mask(box(770, g - 8, 1000, g - 4)) * counter, (200, 160, 80))
    # The balcony on posts, its rail; the stair landing.
    for x in (248, 460, 680):
        post(c, x, 352, g, 6)
    k.balcony(240, 688, 352, PLANK, rail=TIMBER)
    for x in (680, 776):
        post(c, x, 432, g, 5)
    deck_edge(c, 672, 784, 432, PLANK_LIGHT)
    c.put(c.mask(lambda p: [p.rect(784 - i * 16, g - 16 - i * 16, 800 - i * 16, g - 12 - i * 16) for i in range(4)]), PLANK, 0.5)
    # Put the curtains behind the stage.
    c.put(c.mask(lambda p: p.poly([(1008, 200), (1060, 200), (1040, 464), (1008, 464)])), CLOTH_RED)
    c.put(c.mask(lambda p: p.poly([(1264, 200), (1210, 200), (1232, 464), (1264, 464)])), CLOTH_RED)
    c.put(c.mask(box(1004, 190, 1264, 206)), scale(CLOTH_RED, 0.7))
    # Lamps hung from the ceiling, a slow fan.
    for x in (180, 560, 900):
        c.put(c.mask(lambda p: p.rect(x - 0.6, top, x + 0.6, 90)), PAL["iron"])
        c.put(c.mask(lambda p: p.ellipse(x, 94, 6, 4)), GLOW)
        c.light(c.mask(lambda p: p.ellipse(x, 100, 90, 70), blur=20), GLOW, 0.22)
    c.put(c.mask(lambda p: (p.rect(659, top, 661, 70), p.ellipse(660, 72, 40, 3))), (60, 50, 44))
    # A screen of departures by the door (a spaceport's saloon).
    scr = c.mask(box(120, 200, 200, 250))
    c.put(scr, (20, 30, 36))
    c.put(c.mask(lambda p: [p.rect(128, y, 128 + w, y + 2) for y, w in zip(range(208, 246, 8), (50, 40, 58, 30, 46))]), NEON_TEAL, 0.8)
    # Tables.
    for x in (330, 560):
        c.put(c.mask(lambda p: (p.ellipse(x, g - 34, 34, 5), p.rect(x - 3, g - 34, x + 3, g), p.rect(x - 16, g - 4, x + 16, g))), (88, 56, 36))


def livery_room(c, k):
    """Draw the stalls, hayloft, and hay steps in Bell's Livery."""
    x0, x1, top, g = 16, 1104, 32, 512
    k.ground = g
    planks(c, None, x0, top, x1, g, (112, 60, 44), step=7.0, vertical=True, tag="barnwall")
    c.tone(c.mask(box(x0, top, x1, g)) * np.clip(1 - (c.y - top) / 80, 0, 1), -0.3)
    # Rafters and a lamp.
    c.put(c.mask(lambda p: [p.rect(x, top, x + 10, top + 14) for x in np.arange(x0, x1, 160)]), TIMBER)
    c.put(c.mask(lambda p: p.rect(x0, top + 14, x1, top + 20)), TIMBER)
    c.light(c.mask(lambda p: p.ellipse(360, 120, 140, 90), blur=24), GLOW, 0.2)
    k.window(958, 204, 136, 92, "rect", lit=0.45, tag="loft_window")
    c.light(c.mask(lambda p: p.ellipse(948, 348, 140, 60), blur=20), GLOW, 0.16)
    # The stalls: half walls with name boards.
    for i, x in enumerate((180, 300, 420)):
        planks(c, None, x, 420, x + 100, g, PLANK, step=6.0, tag=("stall", i))
        post(c, x, 380, g, 6)
        c.put(c.mask(box(x + 30, 396, x + 70, 410)), (226, 210, 170))
    post(c, 520, 380, g, 6)
    # Harness on the wall, a saddle on the rail, hay on the floor.
    c.put(c.mask(lambda p: (p.ring(130, 300, 18, 2.4), p.line([(112, 300), (100, 360)], 2), p.line([(148, 300), (160, 360)], 2))), (90, 54, 32))
    rng = c.rand("hay")
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(40, 1090), g - rng.uniform(0, 4), rng.uniform(6, 16), 3) for _ in range(60)]), HAY, 0.8)
    # The hayloft: its floor on posts, bales on it.
    for x in (566, 760, 960, 1034):
        post(c, x, 384, g, 7)
    planks(c, None, 560, 384, 1040, 398, PLANK, step=4.0, tag="loft")
    deck_edge(c, 560, 1040, 384, PLANK_LIGHT)
    for bx in (640, 700, 900, 960):
        bale = c.mask(box(bx, 352, bx + 56, 384))
        c.put(bale, HAY)
        c.put(c.mask(lambda p: [p.rect(bx + 14, 352, bx + 16, 384), p.rect(bx + 40, 352, bx + 42, 384)]), (150, 110, 60))
        c.tone(bale * (c.noise(("bale", bx), 10, 4, 2) - 0.5), 0.25)
    for bx in (900, 960):
        c.put(c.mask(box(bx, 320, bx + 56, 352)), mix(HAY, (255, 255, 255), 0.1))
    # The west crate and east bales give access to the loft.
    crate(c, 464, 448, 512, g, PLANK)
    deck_edge(c, 464, 512, 448, PLANK_LIGHT)
    for y in (448, 480):
        bale = c.mask(box(1008, y, 1104, y + 31))
        c.put(bale, HAY)
        c.tone(bale * (c.noise(("east bale", y), 10, 4, 2) - 0.5), 0.25)
        c.put(c.mask(lambda p: [p.rect(x, y, x + 3, y + 31) for x in (1029, 1081)]), (150, 110, 60))
    deck_edge(c, 1008, 1104, 448, HAY)


# ---------------------------------------------------------------------------
# The refinery
# ---------------------------------------------------------------------------


def refinery_tanks(c, k):
    """Tank farm: pressure vessels, pump skid, service rack and uphill walk."""
    g=704
    # Load-bearing uprights follow the slope. The walkway is on the same y=576.
    supports=[(884,g),(1040,g),(1196,g),(1280,g),(1376,666),(1472,628),(1568,589)]
    for (xa,fa),(xb,fb) in zip(supports,supports[1:]):
        if min(fa,fb)>604:
            paths=[[(xa,590),(xb,fb-8)],[(xb,590),(xa,fa-8)]]
            c.put(c.mask(lambda p:[p.line(q,9) for q in paths]),MACHINE_INK)
            c.put(c.mask(lambda p:[p.line(q,5) for q in paths]),(95,109,106))
    for x,foot in supports:
        girder(c,x,580,foot,13,(77,93,91))
        c.put(c.mask(box(x-13,foot-7,x+13,foot)),MACHINE_INK)
        c.put(c.mask(box(x-12,foot-7,x+12,foot-5)),MACHINE_EDGE)
        machine_bolts(c,[(x,foot-4),(x,588)],1.3)
    tank(c,812,960,470,g,(161,179,171),"tank_a",manway_offset=-8)
    tank(c,1110,1270,440,g,(194,177,145),"tank_b")
    # Distinct painted service bands, leaving the sight glasses exposed.
    for xa,xb,y0,y1,col in ((839,957,535,554,(54,111,110)),(1137,1267,511,533,(155,65,43))):
        c.put(c.mask(box(xa,y0,xb,y1)),col)
        c.put(c.mask(box(xa,y0,xb,y0+2)),mix(col,MACHINE_EDGE,.5))
        x=(xa+xb)/2;y=(y0+y1)/2
        c.put(c.mask(lambda p:p.poly([(x,y-8),(x+8,y),(x,y+8),(x-8,y)])),(235,214,172))
        c.put(c.mask(lambda p:p.line([(x,y-4),(x,y+2)],1.6)),MACHINE_INK)
        c.put(c.mask(lambda p:p.ellipse(x,y+5,1)),MACHINE_INK)
    # Overhead balance line linking the two top nozzles.
    pipe(c,[(886,458),(886,445),(1034,445),(1034,428),(1190,428)],4.5,(120,128,124))
    for x,y in ((886,458),(1034,445),(1190,428)):
        c.put(c.mask(box(x-6,y-3,x+6,y+3)),STEEL_DARK)
        c.put(c.mask(box(x-5,y-3,x+5,y-1)),STEEL_LIGHT)
    machine_valve(c,1012,445,7)
    # A connected pump skid sits between the tanks on the lower terrace.
    c.put(c.mask(box(978,690,1101,g)),MACHINE_INK)
    c.put(c.mask(box(981,690,1098,694)),STEEL_LIGHT)
    machine_panel(c,987,655,1039,690,(73,100,100))
    c.put(c.mask(lambda p:[p.rect(x,660,x+2,685) for x in range(992,1034,6)]),MACHINE_INK)
    c.put(c.mask(box(1039,665,1060,679)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(1070,671,20)),MACHINE_INK)
    c.put(c.mask(lambda p:p.ellipse(1070,671,17)),(123,132,126))
    c.put(c.mask(lambda p:p.ring(1070,671,13,2)),STEEL_DARK)
    machine_bolts(c,[(1070+15*math.cos(a),671+15*math.sin(a)) for a in np.linspace(0,math.tau,6,endpoint=False)],1.1)
    # Separate suction, return and discharge paths, terminating at the pump or a vessel.
    pipe(c,[(812,620),(798,620),(798,590),(884,590),(884,582)],5,STEEL)
    pipe(c,[(960,628),(977,628),(977,642),(1070,642),(1070,651)],5,(163,118,67))
    pipe(c,[(1090,671),(1102,671),(1102,610),(1110,610)],5,(159,165,154))
    pipe(c,[(1270,620),(1300,620),(1300,596),(1510,596)],6,(83,116,132))
    for x,y in ((977,628),(1020,642),(1300,609)):
        machine_valve(c,x,y,8)
    pipe(c,[(1060,642),(1060,614)],2.8,STEEL)
    machine_gauge(c,1060,614,7)
    for x,y in ((966,628),(1052,642),(1104,610),(1280,620),(1380,596),(1480,596)):
        c.put(c.mask(box(x-2,y-8,x+2,y+8)),STEEL_DARK)
        c.put(c.mask(box(x-2,y-7,x-1,y+7)),STEEL_LIGHT)
    c.put(c.mask(box(880,582,1600,592)),MACHINE_INK)
    c.put(c.mask(box(882,584,1598,588)),STEEL)
    grating(c,880,1600,576)
    machine_bolts(c,[(x,587) for x in range(893,1590,34)],1.2)


def cracking_tower(c, k):
    """Fractionation column, reflux piping, supported flare and service walks."""
    g=576; cx=1870; xa,xb=1835,1905
    steel=(86,98,96); copper=(169,119,65); blue=(94,126,137)
    # Structural frame supports both original ledges, with footings and gussets.
    for a,b,top,foot in ((1700,1800,448,g),(1800,1900,448,g),(1828,1996,320,448),(1900,1996,448,g)):
        x_brace(c,a,b,top+15,foot-10,MACHINE_INK,9)
        x_brace(c,a,b,top+15,foot-10,steel,5)
    for x,top,foot in ((1700,448,g),(1800,448,g),(1900,448,g),(1828,320,448),(1996,320,g)):
        girder(c,x,top+4,foot,13,steel)
        c.put(c.mask(box(x-12,foot-7,x+12,foot)),MACHINE_INK)
        c.put(c.mask(box(x-10,foot-7,x+10,foot-5)),MACHINE_EDGE)
        machine_bolts(c,[(x,top+10),(x,foot-4)],1.4)
    # Vessel sits on a skirt rather than an unsupported floating column.
    machine_panel(c,xa+4,g-46,xb-4,g-6,steel)
    c.put(c.mask(box(xa-4,g-8,xb+4,g)),STEEL_DARK)
    machine_bolts(c,[(x,g-4) for x in (xa+4,xb-4)],1.6)
    def cap(inset):
        return [(cx+(35-inset)*math.cos(a),103+(24-inset)*math.sin(a)) for a in np.linspace(math.pi,2*math.pi,33)]+[(xb-inset,g-34),(xa+inset,g-34)]
    c.put(c.mask(lambda p:p.poly(cap(0))),MACHINE_INK)
    col=c.mask(lambda p:p.poly(cap(3)))
    c.put(col,(185,187,176))
    c.tone(col*np.clip((c.x-cx)/35,-1,1),-.18)
    c.light(col*np.clip(1-abs(c.x-(cx-12))/13,0,1),(235,232,201),.18)
    for y in (105,154,204,254,304,354,404,454,504):
        c.put(col*c.mask(box(xa,y,xb,y+3)),(96,107,104))
        c.put(col*c.mask(box(xa,y+3,xb,y+4)),(222,221,202))
    for y in (141,241,341,441):
        # Reinforced manway, flange ring and bolt pattern at each service stage.
        c.put(c.mask(lambda p:p.ellipse(cx+12,y,14)),MACHINE_INK)
        c.put(c.mask(lambda p:p.ellipse(cx+12,y,11.5)),steel)
        c.put(c.mask(lambda p:p.ellipse(cx+12,y,8)),(149,157,145))
        machine_bolts(c,[(cx+12+11.3*math.cos(a),y+11.3*math.sin(a)) for a in np.linspace(0,math.tau,6,endpoint=False)],1.0)
    # Upper outlet feeds the condenser and returns into the column.
    pipe(c,[(cx,79),(cx,66),(1917,66),(1917,174)],4,blue)
    machine_panel(c,1908,174,1926,239,(94,126,137))
    c.put(c.mask(lambda p:[p.rect(1911,y,1923,y+1.8) for y in range(179,237,6)]),STEEL_DARK)
    pipe(c,[(1917,239),(1917,286),(xb,286)],4,blue)
    # Reboiler and product outlet on the lower terrace.
    machine_panel(c,1728,534,1784,g-4,steel)
    c.put(c.mask(lambda p:[p.rect(x,540,x+3,g-11) for x in range(1734,1779,6)]),MACHINE_INK)
    pipe(c,[(xa,514),(1756,514),(1756,534)],5,copper)
    pipe(c,[(1784,551),(1820,551),(1820,481),(xa,481)],4,copper)
    pipe(c,[(xb,380),(1958,380),(1958,550),(xb,550)],5,copper)
    machine_valve(c,1768,514,9)
    machine_valve(c,1958,500,8)
    pipe(c,[(1791,514),(1791,492)],3,STEEL)
    machine_gauge(c,1791,490,8)
    # Flare stack with a feed from the reflux assembly, secured to the frame.
    pipe(c,[(1926,206),(1941,206),(1941,548)],5,steel)
    c.put(c.mask(box(1934,64,1948,g)),MACHINE_INK)
    c.put(c.mask(box(1937,64,1945,g-4)),(133,145,136))
    c.put(c.mask(box(1938,64,1940,g-4)),(193,201,184))
    for y in range(104,560,56):
        c.put(c.mask(box(1930,y,1952,y+6)),STEEL_DARK)
        c.put(c.mask(box(1931,y,1951,y+2)),MACHINE_EDGE)
    for y in (332,460):
        c.put(c.mask(box(1948,y,1996,y+6)),STEEL_DARK)
        machine_bolts(c,[(1953,y+3),(1990,y+3)],1.2)
    c.put(c.mask(lambda p:p.poly([(1928,54),(1954,54),(1948,70),(1934,70)])),MACHINE_INK)
    c.put(c.mask(box(1931,54,1951,57)),STEEL_LIGHT)
    flame=[(1941,54),(1931,44),(1930,32),(1937,38),(1934,22),(1943,8),(1941,28),(1952,19),(1949,40),(1946,54)]
    c.put(c.mask(lambda p:p.poly(flame)),(223,103,37))
    c.put(c.mask(lambda p:p.poly([(1941,53),(1936,44),(1943,26),(1947,44),(1944,53)])),(255,204,92))
    c.put(c.mask(lambda p:p.poly([(1941,52),(1940,43),(1944,39),(1945,50)])),(255,241,189))
    # The frame supports two walks.
    for a,b,y in ((1696,1904,448),(1824,2000,320)):
        c.put(c.mask(box(a,y+5,b,y+15)),MACHINE_INK)
        c.put(c.mask(box(a+2,y+7,b-2,y+10)),STEEL)
        grating(c,a,b,y)
        machine_bolts(c,[(x,y+10) for x in range(a+10,b-5,24)],1.1)
    machine_panel(c,1683,538,1711,g-4,(103,119,115))
    c.put(c.mask(lambda p:p.ellipse(1697,549,3)),NEON_TEAL)
    machine_bolts(c,[(1690,563),(1704,563)],1.2)


# ---------------------------------------------------------------------------
# The Ore Corral and the mesa top
# ---------------------------------------------------------------------------

CORRAL_FLOOR = 576
DOCK = 512
CATWALK = 384


def corral_side(c, k, x0, x1, dock_x0, dock_x1, flip):
    """Mirrored ore loading bays, with a chute mounted to the catwalk."""
    support=[x0+8,(x0+x1)/2,x1-8]
    feet=[DOCK if dock_x0<=x<=dock_x1 else CORRAL_FLOOR for x in support]
    for x,foot in zip(support,feet):
        girder(c,x,CATWALK+6,foot,13,(74,83,82))
        c.put(c.mask(box(x-13,foot-7,x+13,foot)),MACHINE_INK)
    for (xa,fa),(xb,fb) in zip(zip(support,feet),zip(support[1:],feet[1:])):
        c.put(c.mask(lambda p:(p.line([(xa,CATWALK+12),(xb,fb-8)],7),p.line([(xb,CATWALK+12),(xa,fa-8)],7))),STEEL_DARK)
    for x,foot in zip(support,feet):
        machine_panel(c,x-10,CATWALK+6,x+10,CATWALK+24,(86,92,88))
        c.put(c.mask(box(x-12,foot-7,x+12,foot-4)),MACHINE_EDGE)
        machine_bolts(c,[(x-6,foot-5),(x+6,foot-5)],1.3)
    sign=-1 if flip else 1
    cx=dock_x0+120 if not flip else dock_x1-120
    kx=cx+34*sign
    # A continuous, correctly mirrored chute from hopper to the cart.
    pts=[(cx-13,CATWALK-22),(cx+13,CATWALK-22),(cx+34*sign+10,DOCK-55),(cx+34*sign-10,DOCK-55)]
    c.put(c.mask(lambda p:p.poly(pts)),MACHINE_INK)
    c.put(c.mask(lambda p:p.poly([(cx-9,CATWALK-22),(cx+9,CATWALK-22),(kx+7,DOCK-57),(kx-7,DOCK-57)])),(134,132,121))
    # Hopper with flanged lip and panel braces.
    c.put(c.mask(lambda p:p.poly([(cx-49,CATWALK-77),(cx+49,CATWALK-77),(cx+15,CATWALK-20),(cx-15,CATWALK-20)])),MACHINE_INK)
    c.put(c.mask(lambda p:p.poly([(cx-44,CATWALK-73),(cx+44,CATWALK-73),(cx+12,CATWALK-24),(cx-12,CATWALK-24)])),(143,107,73))
    c.put(c.mask(box(cx-52,CATWALK-82,cx+52,CATWALK-74)),STEEL_DARK)
    c.put(c.mask(box(cx-51,CATWALK-81,cx+51,CATWALK-78)),MACHINE_EDGE)
    c.put(c.mask(lambda p:(p.line([(cx-34,CATWALK-72),(cx-7,CATWALK-26)],3),p.line([(cx+34,CATWALK-72),(cx+7,CATWALK-26)],3))),STEEL_DARK)
    machine_bolts(c,[(cx+x,CATWALK+y) for x,y in ((-34,-68),(34,-68),(-8,-28),(8,-28))],1.2)
    # Hopper feet support it at the catwalk instead of suspending it above it.
    for x in (cx-40,cx+40):
        girder(c,x,CATWALK-74,CATWALK,8)
    # Riveted flange, hand-operated slide gate and chute collars.
    machine_bolts(c,[(cx+dx,CATWALK-78) for dx in (-40,-20,0,20,40)],1.2)
    c.put(c.mask(lambda p:p.poly([(cx-42,CATWALK-72),(cx-34,CATWALK-72),(cx-9,CATWALK-27),(cx-15,CATWALK-25)])),(186,139,91))
    machine_panel(c,cx-17,CATWALK-29,cx+17,CATWALK-19,(97,107,102))
    c.put(c.mask(lambda p:p.line([(cx+sign*16,CATWALK-24),(cx+sign*29,CATWALK-24)],3)),MACHINE_INK)
    machine_valve(c,cx+sign*30,CATWALK-24,6)
    for t in (.28,.62,.88):
        xx=cx+(kx-cx)*t; yy=(CATWALK-22)+(DOCK-55-(CATWALK-22))*t
        c.put(c.mask(lambda p:p.line([(xx-12,yy),(xx+12,yy)],4)),STEEL_DARK)
        machine_bolts(c,[(xx-8,yy),(xx+8,yy)],1)
    # The catwalk's top remains y=384, with a deep steel fascia below it.
    c.put(c.mask(box(x0,CATWALK+5,x1,CATWALK+15)),MACHINE_INK)
    c.put(c.mask(box(x0,CATWALK+7,x1,CATWALK+10)),STEEL)
    machine_bolts(c,[(x,CATWALK+10) for x in range(x0+9,x1-4,20)],1.05)
    grating(c,x0,x1,CATWALK)
    # Rails, carriage frame and heavy cast wheels.
    rx0,rx1=dock_x0+6,dock_x1-6
    c.put(c.mask(lambda p:[p.rect(x,DOCK-5,x+9,DOCK) for x in np.arange(rx0,rx1-8,18)]),PLANK_DARK)
    c.put(c.mask(box(rx0,DOCK-4,rx1,DOCK-2)),STEEL_LIGHT)
    c.put(c.mask(box(kx-31,DOCK-19,kx+31,DOCK-10)),MACHINE_INK)
    for x in (kx-22,kx+22):
        c.put(c.mask(lambda p:p.ellipse(x,DOCK-12,10)),MACHINE_INK)
        c.put(c.mask(lambda p:p.ring(x,DOCK-12,7.5,1.8)),MACHINE_EDGE)
        c.put(c.mask(lambda p:p.ellipse(x,DOCK-12,3.5)),STEEL_DARK)
    # Angular ore, not a pile of smooth balls.
    rng=c.rand("ore",flip)
    rocks=[]
    for i,x in enumerate(np.linspace(kx-26,kx+26,8)):
        y=DOCK-44-rng.uniform(2,10); r=rng.uniform(5,9)
        poly=[(x+r*math.cos(a)*rng.uniform(.8,1.15),y+r*.72*math.sin(a)*rng.uniform(.8,1.1)) for a in np.linspace(0,math.tau,6,endpoint=False)]
        rocks.append((poly,((87,80,79),(113,104,97),(145,124,80))[i%3]))
    for poly,colour in rocks:
        c.put(c.mask(lambda p:p.poly(poly)),MACHINE_INK)
        c.put(c.mask(lambda p:p.poly([(poly[0][0],poly[0][1]),*poly[1:4]])),colour)
    c.put(c.mask(lambda p:p.poly([(kx-36,DOCK-45),(kx+36,DOCK-45),(kx+29,DOCK-17),(kx-29,DOCK-17)])),MACHINE_INK)
    c.put(c.mask(lambda p:p.poly([(kx-32,DOCK-42),(kx+32,DOCK-42),(kx+26,DOCK-20),(kx-26,DOCK-20)])),(132,77,50))
    c.put(c.mask(box(kx-37,DOCK-46,kx+37,DOCK-41)),STEEL_DARK)
    c.put(c.mask(lambda p:[p.line([(x,DOCK-41),(x,DOCK-21)],3) for x in (kx-20,kx,kx+20)]),scale(RUST,.56))
    machine_bolts(c,[(x,y) for x in (kx-23,kx+23) for y in (DOCK-38,DOCK-24)],1.3)
    # Axleboxes, fitted hopper reinforcement and a brass inventory plate.
    c.put(c.mask(lambda p:[p.rect(x-5,DOCK-16,x+5,DOCK-10) for x in (kx-22,kx+22)]),STEEL_DARK)
    machine_bolts(c,[(x,DOCK-13) for x in (kx-22,kx+22)],1.25)
    c.put(c.mask(box(kx-37,DOCK-45,kx+37,DOCK-43)),MACHINE_EDGE)
    machine_panel(c,kx+4,DOCK-39,kx+20,DOCK-28,(179,145,84),bolts=False)
    c.put(c.mask(lambda p:p.line([(kx+7,DOCK-34),(kx+17,DOCK-34)],1.1)),MACHINE_INK)
    # A connected brake lever on the exposed end.
    end=kx+sign*30
    c.put(c.mask(lambda p:p.line([(end,DOCK-20),(end+sign*7,DOCK-35)],2.5)),MACHINE_INK)
    c.put(c.mask(lambda p:p.ellipse(end+sign*7,DOCK-35,2)),PAL['brass'])


def corral_west(c, k):
    corral_side(c, k, 96, 352, 16, 240, False)


def corral_east(c, k):
    corral_side(c, k, 1248, 1504, 1360, 1584, True)


def corral_fence(c, k):
    """The Marshal's yard fence with braced posts and caged work lamps."""
    y0,g=480,CORRAL_FLOOR
    xs=list(range(300,1301,100))
    for x in xs:
        post(c,x,y0,g,13,TIMBER)
        c.put(c.mask(box(x-5,y0+2,x-2,g-4)),PLANK_LIGHT)
        c.put(c.mask(box(x-8,g-7,x+8,g)),STEEL_DARK)
        c.put(c.mask(lambda p:p.poly([(x-7,y0),(x,y0-7),(x+7,y0),(x+7,y0+3),(x-7,y0+3)])),PLANK_LIGHT)
    for y in (490,520,550):
        c.put(c.mask(box(300,y,1300,y+10)),PLANK_DARK)
        c.put(c.mask(box(300,y,1300,y+7)),PLANK)
        c.put(c.mask(box(300,y,1300,y+1.1)),PLANK_LIGHT)
    c.put(c.mask(lambda p:[p.line([(x,550),(x+100,490)],7) for x in (300,700,1100)]),PLANK_DARK)
    for y in (490,520,550):
        rng=c.rand('corral_rail',y)
        knots=[(x+float(rng.uniform(15,70)),y+float(rng.uniform(3,6))) for x in xs[:-1]]
        c.put(c.mask(lambda p:[p.ellipse(x,yy,4,1.1) for x,yy in knots]),PLANK_DARK,.7)
        c.put(c.mask(lambda p:[p.line([(x+6,yy),(x+22,yy-.5)],.8) for x,yy in knots]),PLANK_LIGHT,.7)
    machine_bolts(c,[(x,y+4) for x in xs for y in (490,520,550)],1.35)
    c.put(c.mask(box(873,481,938,546)),TIMBER)
    c.put(c.mask(box(876,484,935,543)),PLANK)
    # A weathered posted notice with a Marshal star and printed rules.
    c.put(c.mask(lambda p:p.poly([(879,487),(931,485),(932,539),(881,541)])),(230,216,182))
    star=[(906+9*(1 if i%2==0 else .48)*math.cos(a-math.pi/2),501+9*(1 if i%2==0 else .48)*math.sin(a-math.pi/2)) for i,a in enumerate(np.linspace(0,math.tau,10,endpoint=False))]
    c.put(c.mask(lambda p:p.poly(star)),(107,77,48))
    c.put(c.mask(lambda p:[p.rect(888,y,924-(y%3)*3,y+1.4) for y in (516,521,526,531)]),(93,72,51),.85)
    machine_bolts(c,[(884,490),(927,489)],1.05)
    # Twin floodlights with a supported crossarm and caged lenses.
    for x in (420,1180):
        girder(c,x,300,g,12,(76,82,80))
        c.put(c.mask(box(x-12,g-9,x+12,g)),MACHINE_INK)
        c.put(c.mask(box(x-10,g-9,x+10,g-6)),MACHINE_EDGE)
        for yy in (342,450,540):
            c.put(c.mask(box(x-8,yy,x+8,yy+5)),STEEL_DARK)
            machine_bolts(c,[(x,yy+2)],1.2)
        c.put(c.mask(box(x-32,298,x+32,306)),MACHINE_INK)
        c.put(c.mask(box(x-30,299,x+30,302)),STEEL)
        for dx in (-22,22):
            xx=x+dx
            c.put(c.mask(lambda p:p.line([(x,316),(xx,306)],4)),STEEL_DARK)
            c.put(c.mask(lambda p:p.poly([(xx-14,304),(xx+14,304),(xx+18,313),(xx+13,328),(xx-13,328),(xx-18,313)])),MACHINE_INK)
            c.put(c.mask(lambda p:p.poly([(xx-13,306),(xx+13,306),(xx+15,313),(xx+12,315),(xx-12,315),(xx-15,313)])),STEEL)
            c.put(c.mask(box(xx-11,315,xx+11,325)),(226,180,100))
            c.put(c.mask(box(xx-9,316,xx+9,318)),(255,221,147))
            c.put(c.mask(lambda p:[p.rect(xx+d,314,xx+d+1.6,327) for d in (-10,-4,3,9)]),STEEL_DARK)
            c.put(c.mask(box(xx-13,325,xx+13,328)),MACHINE_INK)
        machine_bolts(c,[(x,302),(x-7,g-5),(x+7,g-5)],1.3)


def lookout_summit(c, k):
    """The summit's bench, survey telescope and flag: the survey decks and
    the shelter are the room's walks, with Structure posts and railings."""
    g=384
    k.ground=g
    ink=(57,39,29); wood=(139,95,59); edge=(192,147,95); bronze=(173,122,57)
    # Cast-iron legs and slatted timber bench with actual seat supports.
    for x in (968,1080):
        c.put(c.mask(lambda p:p.poly([(x-5,g-54),(x+4,g-54),(x+5,g-19),(x+11,g),(x+2,g),(x-1,g-17),(x-6,g)])),ink)
        c.put(c.mask(lambda p:p.line([(x-2,g-50),(x-1,g-24),(x+6,g-2)],2.2)),STEEL)
        c.put(c.mask(lambda p:p.line([(x-2,g-27),(x+17,g-35)],3)),ink)
    for y in (g-53,g-42):
        c.put(c.mask(box(956,y,1094,y+8)),ink)
        c.put(c.mask(box(957,y+1,1093,y+7)),wood)
        c.put(c.mask(box(958,y+1,1092,y+2.5)),edge)
        c.put(c.mask(lambda p:p.line([(992,y+4),(1043,y+5)],.8)),PLANK_DARK,.7)
    c.put(c.mask(box(954,g-30,1096,g-21)),ink)
    c.put(c.mask(box(956,g-29,1094,g-24)),edge)
    c.put(c.mask(box(957,g-24,1093,g-22)),wood)
    machine_bolts(c,[(x,y) for x in (968,1080) for y in (g-49,g-38,g-26)],1.1)
    # Brass survey telescope. Its adjustable tripod mounts to the barrel
    # at its center, with a trunnion, fine-adjustment knob and lens collar.
    px,py=1196,g-52
    for x in (1175,1196,1217):
        c.put(c.mask(lambda p:p.line([(px,py+5),(x,g-3)],6)),ink)
        c.put(c.mask(lambda p:p.line([(px,py+6),(x,g-4)],3.3)),wood)
        c.put(c.mask(lambda p:p.line([(px,py+16),(x,g-5)],1)),edge)
        c.put(c.mask(box(x-4,g-3,x+4,g)),STEEL_DARK)
    c.put(c.mask(lambda p:p.line([(1184,g-26),(1208,g-26)],3)),bronze)
    c.put(c.mask(lambda p:p.ellipse(px,py+3,8)),ink)
    c.put(c.mask(lambda p:p.ellipse(px,py+3,5.5)),PAL['brass'])
    c.put(c.mask(lambda p:p.line([(px,py+4),(px+12,py+8)],2.5)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(px+13,py+8,3)),PAL['brass'])
    # Axial coordinates keep the tube sections and collars perpendicular.
    ang=-.34; u=(math.cos(ang),math.sin(ang)); v=(-u[1],u[0]); origin=(1169,g-43)
    def point(t,d): return (origin[0]+u[0]*t+v[0]*d,origin[1]+u[1]*t+v[1]*d)
    def tube(a,b,r,colour):
        c.put(c.mask(lambda p:p.poly([point(a,-r),point(b,-r),point(b,r),point(a,r)])),colour)
    for a,b,r,col in ((0,12,5,STEEL_DARK),(11,34,7,bronze),(32,62,9,PAL['brass']),(60,70,12,bronze)):
        tube(a,b,r+1,ink); tube(a+.8,b-.8,r-1,col)
        c.put(c.mask(lambda p:p.line([point(a+1,-r+2),point(b-1,-r+2)],1.3)),(244,216,149))
    for t,r in ((10,6),(33,8),(59,10),(69,12)):
        tube(t-1.8,t+1.8,r,STEEL_DARK)
        tube(t-1.8,t-.4,r,STEEL_LIGHT)
    tube(69,72,10,(54,75,86)); tube(70,71,7,(112,176,187))
    c.put(c.mask(lambda p:p.ellipse(px,py+3,3.4)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(px,py+3,1.7)),PAL['brass'])
    # Flag remains the existing red star design, with hem and simple folds.
    c.put(c.mask(box(1465,g-6,1479,g)),MACHINE_INK)
    c.put(c.mask(box(1469,200,1475,g-5)),MACHINE_INK)
    c.put(c.mask(box(1470,203,1472,g-7)),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.line([(1466,204),(1466,g-22),(1471,g-15)],1.5)),(188,160,112))
    c.put(c.mask(box(1463,g-25,1470,g-20)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(1472,200,3)),PAL['brass'])
    flag_pts=[(1474,206),(1493,208),(1515,212),(1540,214),(1534,232),(1544,250),(1518,247),(1492,245),(1474,248)]
    flag=c.mask(lambda p:p.poly(flag_pts))
    c.put(flag,CLOTH_RED)
    c.put(flag*c.mask(lambda p:p.poly([(1509,212),(1519,213),(1512,245),(1505,244)])),(185,65,49))
    c.put(flag*c.mask(lambda p:p.line(flag_pts[5:],1.2)),(112,39,33))
    c.put(flag*c.mask(lambda p:p.poly([(1474,207),(1494,210),(1487,247),(1474,248)])),(125,42,39))
    c.put(flag*c.mask(lambda p:p.line(flag_pts[:4],1.4)),(202,96,75))
    star=[(1500+10*math.cos(a-math.pi/2)*(1 if i%2==0 else .45),228+10*math.sin(a-math.pi/2)*(1 if i%2==0 else .45)) for i,a in enumerate(np.linspace(0,math.tau,10,endpoint=False))]
    c.put(c.mask(lambda p:p.poly(star)),(236,210,120))
    for y in (210,244):
        c.put(c.mask(lambda p:p.ellipse(1477,y,2.2)),PAL['brass'])
        c.put(c.mask(lambda p:p.ellipse(1477,y,1)),MACHINE_INK)


def store_door(_c, k):
    k.ground = 608
    k.door(880, 32, 86, (54, 74, 78), arch=False, step=False, tag="store_door")


def assay_door(_c, k):
    k.ground = 608
    k.door(2316, 32, 86, (96, 62, 42), arch=False, step=False, tag="assay_door")


def saloon_barrel(c, _k):
    barrel(c, 186, 608, 16, 22)


def store_crate(c, _k):
    crate(c, 1080, 582, 1110, 608, PLANK)


def store_parcel(c, _k):
    crate(c, 1084, 562, 1106, 582, PLANK_LIGHT)
    c.put(c.mask(box(1087, 569, 1103, 576)), (222, 210, 180))
    c.put(c.mask(lambda p: [p.rect(1090, y, 1100, y + 1) for y in (571, 573)]), PLANK_DARK)


def assay_antenna(c, _k):
    dish(c, 2580, 240, 16, "assay")


def refinery_step(c, _k):
    grating(c, 0, 72, 24)
    c.put(c.mask(lambda p: p.poly([(6, 30), (26, 30), (6, 46)])), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(66, 30), (46, 30), (66, 46)])), STEEL_DARK)


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # frontier_landing_pad
    "frontier_pad_booth": Piece((624, 480, 872, 640), pad_booth),
    "frontier_pad_cargo": Piece((976, 500, 1352, 640), pad_cargo),
    "frontier_pad_freighter": Piece((1280, 280, 1990, 640), pad_freighter),
    # frontier_main_street
    "frontier_store_door": Piece((858, 516, 902, 608), store_door),
    "frontier_assay_door": Piece((2294, 516, 2338, 608), assay_door),
    "frontier_saloon_barrel": Piece((166, 582, 206, 608), saloon_barrel),
    "frontier_store_crate": Piece((1078, 580, 1112, 608), store_crate),
    "frontier_store_parcel": Piece((1082, 558, 1108, 582), store_parcel),
    "frontier_assay_antenna": Piece((2556, 222, 2606, 268), assay_antenna),
    "frontier_saloon_front": Piece((150, 150, 660, 608), saloon_front),
    "frontier_store_front": Piece((640, 210, 1124, 608), store_front),
    "frontier_water_tower": Piece((1040, 200, 1640, 640), water_tower),
    "frontier_livery_front": Piece((1600, 160, 2150, 608), livery_front),
    "frontier_assay_front": Piece((2140, 200, 2660, 608), assay_front),
    # frontier_wet_whistle
    "frontier_saloon_room": Piece((16, 32, 1264, 512), saloon_room),
    "frontier_upright_piano": Piece((1098, 382, 1192, 466), upright_piano),
    "tavern_upright_piano": Piece((1098, 382, 1229, 465), tavern_piano, contacts=(
        ("approach", (1212, 464)), ("seat", (1212, 438)), ("play", (1191, 423)),
    )),
    # frontier_livery
    "frontier_livery_room": Piece((16, 32, 1104, 512), livery_room),
    # frontier_refinery
    "frontier_refinery_step": Piece((0, 0, 72, 48), refinery_step),
    "frontier_refinery_tanks": Piece((780, 420, 1600, 704), refinery_tanks),
    "frontier_cracking_tower": Piece((1660, 0, 2040, 576), cracking_tower),
    # frontier_ore_corral (and the hall's copy)
    "frontier_corral_west": Piece((16, 300, 400, 576), corral_west),
    "frontier_corral_east": Piece((1200, 300, 1584, 576), corral_east),
    "frontier_corral_fence": Piece((280, 280, 1320, 576), corral_fence),
    # frontier_saddle_lookout
    "frontier_lookout_summit": Piece((950, 194, 1552, 388), lookout_summit),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS", "signboard", "hitching_rail"]
