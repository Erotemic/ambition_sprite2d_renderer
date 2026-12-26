"""Noodly Temple damage-volume looks, drawn in their authored boxes.

The belfry meatball moves on the existing kinematic path; the sauce tray is a
shallow, hot basin. These are one-frame prop sheets, not actors or new damage
rules. Keep their canvas aspect ratios matched to the authored hazard boxes.
"""
from __future__ import annotations

from math import cos, sin, pi

import numpy as np

import math

from ._district_props import Piece, targets
from ._scenery_surface_art import curve

INK = (60, 30, 26)
BRONZE_DARK = (88, 49, 32)
BRONZE = (161, 101, 53)
GOLD = (234, 178, 95)
CREAM = (255, 223, 153)
SAUCE_DARK = (107, 24, 20)
SAUCE = (195, 45, 23)
HOT = (245, 103, 35)


def meatball(c, _kit):
    """A large roasted meatball with a glossy marinara cap, not a spike ball."""
    cx = cy = 22.0
    # Round but not machined: irregularities stay close to the collision box.
    angles = [2*pi*i/96 for i in range(96)]
    def radius(a):
        return 20.9 + .48*cos(5*a+.4) + .38*sin(9*a-1.1) + .22*cos(17*a)
    contour = [(cx+radius(a)*cos(a), cy+radius(a)*sin(a)) for a in angles]
    body = c.mask(lambda p: p.poly(contour))
    inner = c.mask(lambda p: p.poly([(cx+(x-cx)*.946, cy+(y-cy)*.946) for x,y in contour]))
    c.put(body, INK)
    # Spherical form shading with roasted, uneven ground-meat texture.
    x, y = (c.x-cx)/21, (c.y-cy)/21
    z = np.sqrt(np.maximum(0, 1-x*x-y*y))
    light = np.clip(.52*z-.39*x-.52*y+.25, 0, 1)
    grain = c.noise('roast', 10, 10, 3)
    relief = c.noise('crust', 23, 23, 2)
    shade = np.clip(.16 + .69*light + .30*(grain-.5) + .15*(relief-.5), 0, 1)
    low, high = np.array((79, 35, 25)), np.array((202, 126, 65))
    c.paint(inner, low + shade[:,:,None]*(high-low))
    # Tiny toasted crumbs and pale flecks, clipped to the shell.
    rng = c.rand('crumbs')
    crumbs = [(rng.uniform(3,41), rng.uniform(3,41), rng.uniform(.32,1.05)) for _ in range(92)]
    dark = c.mask(lambda p: [p.ellipse(x,y,r,r*.72) for x,y,r in crumbs[::2]])
    pale = c.mask(lambda p: [p.ellipse(x,y,r,r*.66) for x,y,r in crumbs[1::2]])
    c.put(inner*dark, (76,35,22), .50)
    c.put(inner*pale*(.3+.7*light), (227,164,91), .64)
    # The sauce wraps over the crown, with an uneven liquid edge and two drips.
    sauce_edge = [(3,15),(5,10),(10,5),(17,2),(24,1),(32,4),(38,9),(41,15),
                  (36,15),(32,18),(31,23),(29,24),(27,22),(27,16),
                  (23,14),(19,16),(17,21),(15,23),(12,21),(12,16),(9,14),(6,17)]
    glaze = c.mask(lambda p:p.poly(curve(sauce_edge, closed=True)))*body
    c.put(glaze, SAUCE_DARK)
    gloss = c.mask(lambda p:p.poly(curve([(5,14),(8,9),(14,5),(23,3),(31,5),(37,10),
                                    (39,13),(35,13),(30,16),(29,20),(28,14),(23,12),
                                    (18,14),(15,19),(14,14),(10,12)], closed=True)))*glaze
    c.put(gloss, SAUCE)
    c.put(glaze*np.clip((light-.32)*1.7,0,1), HOT, .44)
    c.put(glaze*c.mask(lambda p:p.line(curve([(9,10),(14,7),(20,6),(25,7)]),1.45)), (255,166,85), .85)
    c.put(glaze*c.mask(lambda p:p.line(curve([(29,8),(33,9),(35,11)]),.8)), (255,206,125), .78)
    # A few bright, cooked tomato flecks, not detached particles.
    c.put(glaze*c.mask(lambda p:[p.ellipse(x,y,r,r*.7) for x,y,r in [(11,12,.8),(22,10,.65),(33,13,.55),(16,8,.45)]]), (255,187,97), .8)


def sauce_tray(c, _kit, t):
    """A shallow bronze braising trough filled to the rim with hot sauce."""
    # Use the full 96x16 footprint: hot liquid at the top, metal wall below.
    shell = [(0,5),(3,2),(93,2),(96,5),(95,11),(91,15.5),(5,15.5),(1,11)]
    c.put(c.mask(lambda p:p.poly(shell)), INK)
    vessel = [(1.3,5),(4,3.1),(92,3.1),(94.7,5),(93.7,11),(90,14.2),(6,14.2),(2.3,11)]
    wall = c.mask(lambda p:p.poly(vessel))
    c.paint(wall,c.ramp([(3,GOLD),(7,BRONZE),(9,(192,128,66)),(14,BRONZE_DARK)]))
    # Recess and red-orange surface; broad, low bubble domes reach the top.
    # Each bubble swells and goes down again.
    surface = c.mask(lambda p:p.poly([(3,5.1),(5,3.0),(91,3.0),(93,5.1),(89,8.4),(7,8.4)]))
    c.put(surface, SAUCE_DARK)
    bubbles = [(7.5,4.4,3.0),(17,3.8,3.2),(30,4.2,2.2),(40,3.4,3.3),
               (52,4.6,2.4),(62.5,3.5,3.2),(74,4.7,2.4),(86,3.3,3.1)]
    bubbles = [(x,y+r*.3*(1-s),r*s) for n,(x,y,r) in enumerate(bubbles) for s in (.42+.58*math.sin(math.pi*((t+n*.37)%1)),)]
    liquid = c.mask(lambda p:(p.poly([(4,4),(7,3),(89,3),(92,4),(89,7.6),(7,7.6)]),
                              [p.ellipse(x,y,r,r*.95) for x,y,r in bubbles]))
    c.put(liquid, SAUCE_DARK)
    c.put(liquid*c.mask(lambda p:(p.poly([(5,4.3),(8,3.8),(88,3.8),(91,4.4),(88,6.7),(8,6.7)]),
                                 [p.ellipse(x,y+.12,r*.78,r*.72) for x,y,r in bubbles])), SAUCE)
    c.put(liquid*np.clip((c.noise('tomato',24,4,2)-.28)*1.6,0,1), HOT, .54)
    for x,y,r in bubbles:
        c.put(liquid*c.mask(lambda p:p.line([(x-r*.58,y-.25),(x-r*.28,y-r*.52),(x+r*.12,y-r*.58),(x+r*.48,y-r*.32)],.64)), (255,188,85), .92)
        c.put(liquid*c.mask(lambda p:p.ellipse(x+r*.14,y+r*.18,r*.32,r*.24)), SAUCE_DARK, .62)
    # Front rim occludes the sauce, then warm metal catches the light.
    c.put(c.mask(lambda p:p.poly([(1,7.1),(5,8.7),(91,8.7),(95,7.1),(94,10.4),(2,10.4)])), BRONZE_DARK)
    c.put(c.mask(lambda p:p.line([(3,8.2),(6,9.1),(90,9.1),(93,8.2)],.95)), GOLD)
    c.put(c.mask(lambda p:p.line([(7,12.9),(89,12.9)],.68)), (116,63,37))
    for x in (8,28,48,68,88):
        c.put(c.mask(lambda p:p.ellipse(x,11.4,1.04,.93)), INK)
        c.put(c.mask(lambda p:p.ellipse(x-.2,11.15,.67,.56)), CREAM, .85)


PIECES = {
    'noodly_hazard_meatball': Piece((0,0,44,44), meatball, px=3, traits=('hazard','noodle')),
    'noodly_hazard_sauce_tray': Piece((0,0,96,16), sauce_tray, px=3, frames=12, frame_ms=110, traits=('hazard','noodle'), body=(0, 0, 96, 15.667)),
}
TARGETS = targets(PIECES, {'accent': CREAM})
