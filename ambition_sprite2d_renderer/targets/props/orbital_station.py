"""The orbital station of the Science dimension: its ships, its freight, and
the fittings of its decks.

Jon, 2026-10-24: a small inhabited orbital station on the gate network, "a
docking bay where conventional spacecraft visibly berth", habitation and
service, and "something tangible joining gate logistics to conventional
space travel". Freight comes through the ring, waits at customs, and goes
onto a hauler; no spaceflight engine.

Each piece is an LDtk `Prop` (decoration; a top a body stands on is a still
one-way platform the room places), except the two gates, which are the
`look` of a `LockWall` and fill its box:

- ships: ``orbital_hauler`` (the berthed freighter *Remainder*, with the
  arms of its berth) and ``orbital_shuttle`` (a small crew shuttle);
- freight: ``orbital_freight_stack`` (containers from the ring),
  ``orbital_conveyor`` (the track from the ring to the bay),
  ``orbital_consignment`` (one crate, sealed), ``orbital_customs_desk``,
  ``orbital_manifest_board``, and the gate of the quarantine pen
  ``orbital_quarantine_gate``;
- decks: ``orbital_bunks``, ``orbital_galley``, ``orbital_hydroponics``,
  ``orbital_machinery``, ``orbital_bench``, the hatch of the damaged spur
  ``orbital_spur_hatch``, and the spoke's tram car ``orbital_tram`` (the
  sheet of a moving platform: its floor is the platform's top).

Drawn in world units at `PX` pixels to the unit; the light of the decks is
from above and a little left. No drop shadows, and no portal or ring is
painted (the gate network draws its own).

Animations:

- ``idle``: 1 frame.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet
from ._town_kit import Canvas, box, mix, scale
from .math_town_interiors import letters

#: Pixels of the frame to one world unit.
PX = 2

HULL = (176, 182, 188)
HULL_DARK = (104, 112, 124)
HULL_LIGHT = (226, 230, 234)
STEEL = (78, 92, 112)
STEEL_DARK = (36, 44, 58)
STEEL_LIGHT = (150, 170, 190)
AMBER = (246, 176, 76)
CYAN = (110, 220, 240)
RED = (214, 72, 60)
GREEN = (96, 200, 120)
NAVY = (34, 52, 96)
CREATE_A = (196, 120, 60)
CREATE_B = (70, 120, 150)
CREATE_C = (150, 160, 80)
INK = (24, 30, 40)
SCREEN = (16, 28, 40)
LEAF = (82, 156, 88)
LEAF_DARK = (44, 96, 56)
CLOTH = (120, 130, 150)
WARM = (255, 214, 150)


# ---- Shared pieces ------------------------------------------------------------------


def plate(c: Canvas, x0, y0, x1, y1, colour, tag, seams=24.0, rivets=True) -> np.ndarray:
    """A box of painted plate: seams, rivets along them, a light top edge and
    a darker foot (form, not a shadow)."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    c.tone(m * (c.noise((tag, "paint"), 6, 4, 3) - 0.5), 0.10)
    if seams:
        sm = c.mask(lambda p: [p.rect(x, y0, x + 0.6, y1) for x in np.arange(x0 + seams, x1 - 1, seams)])
        c.put(sm * m, scale(colour, 0.7), 0.8)
        if rivets:
            rv = c.mask(lambda p: [p.ellipse(x + 2.0, y, 0.7) for x in np.arange(x0 + seams, x1 - 1, seams) for y in np.arange(y0 + 4, y1 - 2, 8)])
            c.put(rv * m, mix(colour, (255, 255, 255), 0.35), 0.8)
    c.put(m * c.mask(box(x0, y0, x1, y0 + 1.4)), mix(colour, (255, 255, 255), 0.35))
    c.put(m * c.mask(box(x0, y1 - 1.6, x1, y1)), scale(colour, 0.6))
    c.tone(m * np.clip((c.y - y0) / max(1.0, y1 - y0), 0, 1), -0.12)
    return m


def outline(c: Canvas, pts, width=0.9, ink=INK, a=0.9):
    c.put(c.mask(lambda p: p.line(list(pts) + [pts[0]], width)), ink, a)


def lamp(c: Canvas, x, y, colour, r=1.6, glow=6.0, k=0.6):
    c.light(c.mask(lambda p: p.ellipse(x, y, glow), blur=glow * 0.5), colour, k)
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), mix(colour, (255, 255, 255), 0.4))


def hazard(c: Canvas, x0, y0, x1, y1, step=8.0, tag="hazard"):
    """Yellow and black stripes in a band."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, AMBER)
    stripes = ((c.x + c.y) % step) < step / 2
    c.put(m * stripes, INK, 0.9)
    return m


def screen(c: Canvas, x0, y0, x1, y1, tint=CYAN, rows=4, tag="screen"):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, SCREEN)
    rng = c.rand(tag, "rows")
    h = (y1 - y0 - 4) / rows
    for i in range(rows):
        w = rng.uniform(0.4, 0.9) * (x1 - x0 - 4)
        c.put(c.mask(box(x0 + 2, y0 + 2 + i * h, x0 + 2 + w, y0 + 2 + i * h + h * 0.45)), tint, 0.75)
    c.light(m, tint, 0.12)
    outline(c, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.8, STEEL_DARK)


# ---- Habitation and service fittings --------------------------------------------------


def _rect(c, x0, y0, x1, y1, colour):
    c.put(c.mask(box(x0, y0, x1, y1)), colour)


def _line(c, pts, width, colour):
    c.put(c.mask(lambda p: p.line(pts, width)), colour)


def _poly(c, pts, colour):
    c.put(c.mask(lambda p: p.poly(pts)), colour)


def _ellipse(c, x, y, rx, ry, colour):
    c.put(c.mask(lambda p: p.ellipse(x, y, rx, ry)), colour)


def _rounded(c, x0, y0, x1, y1, radius, colour):
    r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
    def mask(p):
        p.rect(x0 + r, y0, x1 - r, y1)
        p.rect(x0, y0 + r, x1, y1 - r)
        for x in (x0 + r, x1 - r):
            for y in (y0 + r, y1 - r):
                p.ellipse(x, y, r)
    c.put(c.mask(mask), colour)


def _screws(c, x0, y0, x1, y1):
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.0) for x in (x0, x1) for y in (y0, y1)]), INK)
    c.put(c.mask(lambda p: [p.line([(x - .5, y + .25), (x + .5, y - .25)], .45)
                            for x in (x0, x1) for y in (y0, y1)]), HULL_LIGHT)


def _handle(c, x, y, w=10):
    _rounded(c, x, y, x + w, y + 5, 2, INK)
    _line(c, [(x + 2, y + 1.7), (x + w - 2, y + 1.7)], 1.4, HULL_LIGHT)


def _panel(c, x0, y0, x1, y1, colour):
    _rounded(c, x0, y0, x1, y1, 2, INK)
    _rounded(c, x0 + 1, y0 + 1, x1 - 1, y1 - 1, 1.5, colour)
    _line(c, [(x0 + 3, y0 + 1.8), (x1 - 3, y0 + 1.8)], .7, mix(colour, HULL_LIGHT, .38))


def _vent(c, x, y, width, n=5):
    c.put(c.mask(lambda p: [p.line([(x, y + 2.5*i), (x + width, y + 2.5*i)], 1.2)
                            for i in range(n)]), INK)


def _dial(c, x, y, r, reading):
    _ellipse(c, x, y, r + 1.5, r + 1.5, INK)
    _ellipse(c, x, y, r, r, HULL_LIGHT)
    angles = np.linspace(-.75*np.pi, .75*np.pi, 9)
    c.put(c.mask(lambda p: [p.line([(x + (r-1)*np.sin(a), y - (r-1)*np.cos(a)),
                                  (x + (r-2.7)*np.sin(a), y - (r-2.7)*np.cos(a))], .65)
                            for a in angles]), INK)
    a = (-.75 + 1.5*reading)*np.pi
    _line(c, [(x, y), (x + (r-3)*np.sin(a), y - (r-3)*np.cos(a))], .9, RED)
    _ellipse(c, x, y, 1.1, 1.1, INK)


# ---- Ships ----------------------------------------------------------------------------


def hauler(c: Canvas, w, h):
    """The freighter *Remainder* in its berth: the drive at the left, a long
    spine of freight bays, the crew section and its windows at the right,
    held by two berth arms from the deck above. Nose to the right."""
    spine_top, spine_bot = h * 0.34, h * 0.78
    # Berth arms from the ceiling to the hull: the bay holds it, it does not float.
    for ax in (w * 0.30, w * 0.66):
        plate(c, ax - 12, 0, ax + 12, spine_top + 6, STEEL, ("arm", ax), seams=0)
        hazard(c, ax - 12, spine_top - 8, ax + 12, spine_top - 2)
        c.put(c.mask(box(ax - 20, spine_top - 2, ax + 20, spine_top + 8)), STEEL_DARK)
    # The drive: bells and the housing.
    for i, (by, r) in enumerate(((h * 0.46, 26), (h * 0.66, 26))):
        bell = [(54, by - r * 0.6), (4, by - r), (4, by + r), (54, by + r * 0.6)]
        c.put(c.mask(lambda p: p.poly(bell)), STEEL_DARK)
        c.put(c.mask(lambda p: p.poly([(10, by - r * 0.8), (6, by - r * 0.9), (6, by + r * 0.9), (10, by + r * 0.8)])), (60, 70, 90))
        outline(c, bell, 1.0)
    plate(c, 50, spine_top - 18, 150, spine_bot + 18, HULL_DARK, "drive", seams=20)
    c.put(c.mask(box(60, spine_top - 6, 140, spine_top)), AMBER, 0.8)
    # The radiators sit along the spine, above the gangway.
    plate(c, 150, spine_top, w * 0.80, spine_bot, HULL, "spine", seams=0)
    bay_w = (w * 0.80 - 160) / 4
    for i in range(4):
        x0 = 160 + i * bay_w
        top = spine_top + 18
        left, right = x0 + 7, x0 + bay_w - 7
        c.put(c.mask(box(left, top, right, top + 29)), HULL_DARK)
        c.put(c.mask(lambda p: [
            p.rect(left + 3, y, right - 3, y + 1.8)
            for y in range(int(top) + 4, int(top) + 26, 4)
        ]), HULL_LIGHT)
    # A stripe and the ship's name.
    c.put(c.mask(box(150, spine_bot - 8, w * 0.80, spine_bot - 3)), NAVY)
    c.put(c.mask(box(150, spine_bot + 2, w * 0.80, spine_bot + 26)), HULL)
    c.put(c.mask(box(150, spine_bot + 24, w * 0.80, spine_bot + 26)), HULL_DARK)
    letters(c, "REMAINDER", w * 0.47, spine_bot + 7, 14, NAVY, width=1.1, centre=True)
    # The crew section: a rounded nose with its windows.
    nx0 = w * 0.80
    nose = [(nx0, spine_top - 24), (w - 60, spine_top - 24), (w - 4, h * 0.56), (w - 60, spine_bot + 26), (nx0, spine_bot + 26)]
    c.put(c.mask(lambda p: p.poly(nose)), HULL_LIGHT)
    c.tone(c.mask(lambda p: p.poly(nose)) * np.clip((c.y - spine_top) / (spine_bot - spine_top + 50), 0, 1), -0.18)
    outline(c, nose, 1.2)
    win = [(w - 120, spine_top - 8), (w - 62, spine_top - 8), (w - 30, h * 0.50), (w - 120, h * 0.50)]
    c.put(c.mask(lambda p: p.poly(win)), (40, 70, 100))
    c.light(c.mask(lambda p: p.poly(win)) * np.clip((h * 0.50 - c.y) / 40, 0, 1), WARM, 0.35)
    outline(c, win, 1.0)
    for k in range(4):
        c.put(c.mask(lambda p: p.ellipse(nx0 + 20 + k * 22, h * 0.62, 5)), (40, 70, 100))
        lamp(c, nx0 + 20 + k * 22, h * 0.62, WARM, r=2.0, glow=5, k=0.3)
    outline(c, [(150, spine_top), (nx0, spine_top), (nx0, spine_bot), (150, spine_bot)], 1.2)
    # Running lights: red to port, green at the nose.
    lamp(c, 70, spine_top - 18, RED, k=0.8)
    lamp(c, w - 8, h * 0.56, GREEN, k=0.8)
    lamp(c, nx0 + 10, spine_top - 24, AMBER, k=0.6)


def shuttle(c: Canvas, w, h):
    """A small crew shuttle on a cradle: a wedge with a canopy and a ramp."""
    body = [(10, h * 0.45), (w * 0.25, h * 0.20), (w * 0.80, h * 0.18), (w - 4, h * 0.42), (w - 10, h * 0.62), (14, h * 0.66)]
    m = c.mask(lambda p: p.poly(body))
    c.put(m, HULL_LIGHT)
    c.tone(m * np.clip((c.y - h * 0.2) / (h * 0.5), 0, 1), -0.25)
    c.put(m * c.mask(box(0, h * 0.50, w, h * 0.54)), NAVY)
    canopy = [(w * 0.62, h * 0.22), (w * 0.80, h * 0.20), (w * 0.94, h * 0.40), (w * 0.66, h * 0.40)]
    c.put(c.mask(lambda p: p.poly(canopy)), (40, 70, 100))
    c.light(c.mask(lambda p: p.poly(canopy)) * (c.y < h * 0.3), (200, 230, 255), 0.25)
    outline(c, canopy, 0.9)
    outline(c, body, 1.1)
    letters(c, "SC-3", w * 0.38, h * 0.30, 9, NAVY, centre=True)
    # The cradle under it, and the ramp down.
    plate(c, w * 0.15, h * 0.66, w * 0.85, h * 0.80, STEEL, "cradle", seams=16)
    for x in (w * 0.2, w * 0.78):
        c.put(c.mask(box(x - 4, h * 0.80, x + 4, h)), STEEL_DARK)
    hazard(c, w * 0.15, h * 0.80, w * 0.85, h * 0.84)
    lamp(c, w - 6, h * 0.42, GREEN, k=0.7)
    lamp(c, 12, h * 0.46, RED, k=0.7)


# ---- Freight -------------------------------------------------------------------------


def container(c: Canvas, x0, y0, x1, y1, colour, label, tag):
    """Pressure-rated freight case, seen square-on from the door side.

    Corner castings and the load-bearing frame surround two corrugated doors;
    locking rods are carried by guide brackets on the doors, not the frame.
    """
    w, h = x1-x0, y1-y0
    mid = (x0+x1)/2
    plate(c, x0, y0, x1, y1, colour, tag, seams=0)
    frame = scale(colour, .61)
    dark = scale(colour, .54)
    light = mix(colour, HULL_LIGHT, .36)
    _rect(c, x0+3, y0+4, x1-3, y1-4, frame)
    for left,right in ((x0+4,mid-.65),(mid+.65,x1-4)):
        _rounded(c, left, y0+5, right, y1-5, 1.5, colour)
        ribs = np.arange(left+3,right-1,5.5)
        c.put(c.mask(lambda p: [p.rect(x,y0+8,x+2.0,y1-8) for x in ribs]),dark)
        c.put(c.mask(lambda p: [p.rect(x+.4,y0+8,x+.95,y1-8) for x in ribs]),light)
        _line(c,[(left+1,y0+6),(right-1,y0+6)],.8,light)
    # Extruded rails have a simple frontal highlight, without a false side plane.
    for y in (y0+2,y1-5):
        _rect(c,x0+2,y,x1-2,y+3,frame)
        _line(c,[(x0+4,y+.5),(x1-4,y+.5)],.7,light)
    for x in (x0,x1-7):
        for y in (y0,y1-7):
            _rounded(c,x,y,x+7,y+7,1.0,INK)
            _rounded(c,x+.7,y+.7,x+6.3,y+6.3,.7,STEEL_LIGHT)
            _rounded(c,x+2.1,y+1.9,x+4.9,y+5.1,.7,STEEL_DARK)
    # Hinges at the outside jambs and vertically mounted locking rods.
    for x in (x0+3.7,x1-3.7):
        for y in (y0+h*.29,y0+h*.72):
            _rounded(c,x-2.1,y-3,x+2.1,y+3,1,STEEL_DARK)
            _line(c,[(x-.7,y-2),(x-.7,y+2)],1,STEEL_LIGHT)
    for x,sign in ((x0+w*.40,-1),(x0+w*.60,1)):
        _line(c,[(x,y0+6),(x,y1-6)],2.7,INK)
        _line(c,[(x-.45,y0+7),(x-.45,y1-7)],1.1,HULL_LIGHT)
        for y in (y0+10,y1-10):
            _rounded(c,x-2.5,y-1.6,x+2.5,y+1.6,.7,STEEL)
            _line(c,[(x-1.7,y-1),(x+1.7,y-1)],.6,HULL_LIGHT)
        y=y0+h*.68
        _ellipse(c,x,y,2.6,2.6,INK)
        _line(c,[(x,y),(x+sign*9,y-2)],3,INK)
        _line(c,[(x,y-.4),(x+sign*9,y-2.4)],1.3,STEEL_LIGHT)
        _rounded(c,x+sign*9-2,y-4,x+sign*9+2,y-.5,.8,STEEL_DARK)
    # ID plate, deliberately clear of the locking rods and raised ribs.
    label_h=min(6, (w*.40-11)/(.9*len(label)))
    label_w=label_h*.9*len(label)+3
    lx=x0+6
    _rounded(c,lx,y0+10,lx+label_w,y0+21,1,INK)
    _rect(c,lx+1,y0+11,lx+label_w-1,y0+20,HULL_LIGHT)
    letters(c,label,lx+1.8,y0+15-label_h/2,label_h,INK,width=.9)
    # Small serial marks on the right door.
    for j in range(4):
        _line(c,[(x1-19,y1-14+j*1.3),(x1-9,y1-14+j*1.3)],.55,HULL_LIGHT)
    outline(c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],1.0)


def freight_stack(c: Canvas, w, h):
    """Containers that came through the ring, stacked for the hauler."""
    container(c, 0, h * 0.5, w * 0.55, h, CREATE_A, "TNG-41", "a")
    container(c, w * 0.55, h * 0.5, w, h, CREATE_B, "GNS-07", "b")
    container(c, w * 0.12, 0, w * 0.70, h * 0.5, CREATE_C, "LGL-12", "c")


def consignment(c: Canvas, w, h):
    """A sealed case with a tamper-evident cable and quarantine docket."""
    container(c,0,0,w,h,CREATE_B,"0447","consignment")
    # A numbered security seal loops through the two inner door handles.
    y=h*.68
    _line(c,[(w*.40,y),(w*.44,y+5),(w*.56,y+5),(w*.60,y)],2.0,INK)
    _line(c,[(w*.40,y),(w*.44,y+5),(w*.56,y+5),(w*.60,y)],.85,AMBER)
    _rounded(c,w*.47,y+3,w*.55,y+9,1.2,INK)
    _rect(c,w*.47+1,y+4,w*.55-1,y+8,RED)
    # The docket is attached by an eyelet; the text is on a clean paper field.
    x0,x1=w*.64,w*.93
    y0,y1=15.,h*.65
    _line(c,[(w*.60,12),(x0+2,y0+2)],.85,STEEL_DARK)
    _poly(c,[(x0,y0+2),(x0+3,y0),(x1,y0),(x1,y1),(x0,y1)],INK)
    _poly(c,[(x0+.6,y0+2.3),(x0+3,y0+.6),(x1-.7,y0+.6),(x1-.7,y1-.7),(x0+.6,y1-.7)],(241,231,204))
    _rect(c,x0+1,y0+1,x1-1,y0+7,RED)
    letters(c,"HOLD",(x0+x1)/2,y0+2,4.5,HULL_LIGHT,width=.85,centre=True)
    _ellipse(c,x0+2.8,y0+1.8,.7,.7,INK)
    letters(c,"0447",(x0+x1)/2,y0+9,4.6,INK,width=.85,centre=True)
    for j in range(9):
        _rect(c,x0+2+j*1.6,y0+15,x0+2+j*1.6+(.6 if j%3 else 1.1),y1-2,INK)


def conveyor(c: Canvas, w, h):
    """Side elevation of the roller conveyor; preserve the existing belt top."""
    top=h*.25
    # Legs and gussets terminate exactly at the existing ground line.
    for x in np.arange(10,w-6,48):
        _poly(c,[(x,top+12),(x+8,top+12),(x+7,h-2),(x+1,h-2)],STEEL_DARK)
        _line(c,[(x+2,top+18),(x+2,h-3)],1.3,STEEL_LIGHT)
        _poly(c,[(x+8,top+15),(x+21,top+15),(x+8,top+24)],STEEL)
        _rect(c,x,h-2,x+8,h,STEEL_DARK)
        _ellipse(c,x+4,top+21,1.1,1.1,INK)
    # Box-section frame with removable covers and visible axle bearings.
    plate(c,0,top,w,top+14,STEEL,"track",seams=0)
    _rect(c,0,top+2,w,top+12,STEEL_DARK)
    for x in np.arange(3,w-2,7.5):
        _ellipse(c,x,top+6.8,2.5,2.5,STEEL_LIGHT)
        _ellipse(c,x,top+6.8,1.45,1.45,STEEL)
        _ellipse(c,x,top+6.8,.6,.6,INK)
    # The short vertical face of each roller meets the same support surface.
    _rect(c,0,top-4,w,top,INK)
    for x in np.arange(0,w,7.5):
        _rect(c,x+.5,top-3.7,min(w,x+6.5),top-.5,STEEL_LIGHT)
        _rect(c,x+.5,top-1.9,min(w,x+6.5),top-.5,STEEL)
    _rect(c,0,top,w,top+1,HULL_LIGHT)
    _rect(c,0,top+11,w,top+14,STEEL)
    hazard(c,0,top+14,w,top+18)
    # Drive modules occupy the frame, not the cargo path above it.
    for x in np.arange(30,w-40,96):
        _panel(c,x,top+1,x+37,top+13,(55,71,89))
        _poly(c,[(x+4,top+4),(x+9,top+4),(x+9,top+2.8),(x+15,top+7),(x+9,top+11),(x+9,top+9.7),(x+4,top+9.7)],AMBER)
        for j in range(3):
            _line(c,[(x+20,top+4+j*2.5),(x+29,top+4+j*2.5)],.9,INK)
        _ellipse(c,x+33,top+7,1.4,1.4,GREEN)
    # Motor/gearbox supported by a bracket, with a short cable to the frame.
    for x in (72,w-90):
        _rect(c,x,top+18,x+30,top+20,STEEL_DARK)
        _rounded(c,x+3,top+20,x+20,h-1,3,INK)
        _rounded(c,x+4,top+21,x+19,h-2,2.5,STEEL_LIGHT)
        for j in range(5):
            _rect(c,x+5+j*2.7,top+21,x+6+j*2.7,h-2,STEEL)
        _rounded(c,x+19,top+21,x+29,h-1,1.5,STEEL_DARK)
        _ellipse(c,x+24,top+26,3,3,STEEL_LIGHT)
        _ellipse(c,x+24,top+26,1.2,1.2,INK)
        _line(c,[(x+2,top+24),(x-3,top+24),(x-3,top+18)],1.5,INK)


def customs_desk(c: Canvas, w, h):
    """A freight inspection station with a scanner arch and an operator terminal."""
    top = h * .45
    plate(c, 0, top, w, h, (60, 78, 102), "desk", seams=0)
    # The existing counter spans the same coordinates; the front is assembled
    # from serviceable cabinet doors, rather than a single printed label.
    _rect(c, -4, top-4, w+4, top+2, STEEL_LIGHT)
    _rect(c, -4, top-4, w+4, top-2.5, HULL_LIGHT)
    _rect(c, -4, top+.5, w+4, top+2, INK)
    for x in (5, w-43):
        _panel(c, x, top+7, x+38, h-11, (75, 94, 115))
        _handle(c, x+12, top+13, 14)
        _vent(c, x+7, h-27, 24, 4)
        _screws(c, x+3, top+10, x+35, h-14)
    _panel(c, 49, top+9, w-49, h-12, (34, 49, 70))
    letters(c, "CUSTOMS", w*.5, top+15, 9, HULL_LIGHT, centre=True)
    letters(c, "QUARANTINE", w*.5, top+29, 7, AMBER, centre=True)
    hazard(c, 0, h-6, w, h)
    # Scanner: solid mounting feet, tapered housing and sensor arrays.
    # Keep the established tall arch and its open inspection aperture.
    _rect(c, 8, top-56, 52, top-48, STEEL)
    _poly(c, [(8,top-48),(15,top-48),(15,top-11),(20,top-4),(8,top-4)], STEEL_DARK)
    _poly(c, [(45,top-48),(52,top-48),(52,top-4),(40,top-4),(45,top-11)], STEEL_DARK)
    _rect(c, 10, top-55, 50, top-52, STEEL_LIGHT)
    _rect(c, 17, top-51, 43, top-48, INK)
    _rect(c, 20, top-50, 40, top-48.5, CYAN)
    for x in (10, 48):
        _rect(c, x, top-44, x+2, top-17, STEEL_LIGHT)
        _rect(c, x-1, top-7, x+4, top-4, HULL_DARK)
    for y in (top-39, top-24):
        _rect(c, 13, y, 15, y+3, CYAN)
        _rect(c, 45, y, 47, y+3, CYAN)
    lamp(c, 30, top-53, CYAN, r=1, glow=3, k=.5)
    # Hinged terminal, keyboard, paper consignment tag and stamp.
    _line(c, [(w*.70,top-4),(w*.70,top-16),(w*.66,top-30)], 4, INK)
    _line(c, [(w*.70,top-4),(w*.70,top-16),(w*.66,top-30)], 1.5, STEEL_LIGHT)
    _panel(c, w*.56, top-54, w*.88, top-26, STEEL)
    _rounded(c, w*.56+3, top-51, w*.88-3, top-29, 2, SCREEN)
    letters(c, "SCAN", w*.72, top-48, 5.5, CYAN, centre=True)
    for j, val in enumerate((20, 13, 23)):
        _rect(c, w*.56+7, top-39+j*2.4, w*.56+7+val, top-38+j*2.4, (91, 169, 181))
    lamp(c, w*.88-6, top-34, GREEN, r=1.0, glow=2.5, k=.4)
    _rounded(c, w*.61, top-8, w*.86, top-4, 1.5, INK)
    for j in range(9):
        _rect(c, w*.62+j*4.6, top-7, w*.62+j*4.6+3, top-5, STEEL_LIGHT)
    _rect(c, w*.38, top-6, w*.47, top-4, (224,217,191))
    _line(c, [(w*.39,top-5.5),(w*.45,top-5.5)], .5, INK)
    _rounded(c, w*.40, top-11, w*.46, top-6, 1.5, RED)
    _rounded(c, w*.417, top-19, w*.443, top-10, 1.8, INK)

def manifest_board(c: Canvas, w, h):
    """Framed freight display, retaining the original shipment ledger."""
    plate(c,0,0,w,h,STEEL_DARK,"board",seams=0,rivets=False)
    _rounded(c,3,3,w-3,h-3,4,STEEL_LIGHT)
    _rounded(c,5,5,w-5,h-5,3,INK)
    _rounded(c,8,7,w-8,h-8,2,SCREEN)
    _screws(c,4,4,w-4,h-4)
    letters(c,"MANIFEST",15,12,12,AMBER,width=1.0)
    letters(c,"RING TO BAY",w-88,14,6,CYAN,width=.9)
    _line(c,[(13,28),(w-13,28)],.7,STEEL)
    for x,text in ((15,"REF"),(77,"CARGO"),(198,"STATUS")):
        letters(c,text,x,32,5.8,STEEL_LIGHT,width=.85)
    rows=[
        ("TNG-41","LENSES","LOADED",GREEN),
        ("GNS-07","SEED STOCK","LOADED",GREEN),
        ("LGL-12","MAIL","ON DECK",CYAN),
        ("0447","SURVEY OPTICS","AT CUSTOMS",RED),
        ("CTD-02","PARTS","BACKLOG",AMBER),
    ]
    rh=(h-57)/len(rows)
    for i,(code,what,status,colour) in enumerate(rows):
        y=42+i*rh
        _rect(c,12,y,w-12,y+rh-1,(24,39,52) if i%2 else (30,45,58))
        _rect(c,12,y,14,y+rh-1,colour)
        for x in (70,190):
            _line(c,[(x,y+1),(x,y+rh-2)],.6,STEEL)
        letters(c,code,18,y+5,7,HULL_LIGHT,width=.85)
        letters(c,what,77,y+5,7,HULL_LIGHT,width=.85)
        letters(c,status,198,y+5,6.7,colour,width=.9)
        _ellipse(c,w-17,y+rh/2-1,2.3,2.3,INK)
        _ellipse(c,w-17,y+rh/2-1,1.35,1.35,colour)
    letters(c,"5 RECORDS",15,h-13,5,STEEL_LIGHT,width=.85)
    letters(c,"LINK OK",w-54,h-13,5,GREEN,width=.85)
    outline(c,[(0,0),(w,0),(w,h),(0,h)],1.2)


def quarantine_gate(c: Canvas, w, h):
    """Welded mesh safety gate; the LockWall still owns collision."""
    # The mesh is genuinely open rather than painted onto an opaque slab.
    inner=(6,14,w-6,h-6)
    m=c.mask(box(*inner))
    wire=(np.abs(((c.x+c.y)%8)-4)<.55)|(np.abs(((c.x-c.y)%8)-4)<.55)
    c.put(m*wire,STEEL_DARK)
    highlight=(np.abs(((c.x+c.y+.4)%8)-4)<.18)|(np.abs(((c.x-c.y-.4)%8)-4)<.18)
    c.put(m*wire*highlight,STEEL_LIGHT)
    # Perimeter tubing plus a reinforced cross rail behind the notice.
    for x0,y0,x1,y1 in ((0,0,w,14),(0,14,6,h),(w-6,14,w,h),(6,h-6,w-6,h),(6,h*.48,w-6,h*.48+5)):
        _rect(c,x0,y0,x1,y1,STEEL_DARK)
        _rect(c,x0+.8,y0+.8,x1-.8,y1-.8,STEEL)
        _line(c,[(x0+1,y0+1),(x1-1,y0+1)],.7,STEEL_LIGHT)
    hazard(c,1,1,w-1,11,step=10)
    for y in (25,h-30):
        _rounded(c,1,y-4,9,y+4,1.5,INK)
        _rect(c,2,y-2.7,8,y+2.7,STEEL_LIGHT)
        _line(c,[(4,y-2.7),(4,y+2.7)],1,STEEL_DARK)
    # Inspection sign and numbered sliding-bolt interlock.
    _panel(c,17,h*.37,w-17,h*.57,(231,226,206))
    _rect(c,19,h*.37+2,w-19,h*.37+9,RED)
    letters(c,"HOLD",w*.5,h*.37+12,10,RED,width=1,centre=True)
    letters(c,"Q-01",w*.5,h*.37+3,5,HULL_LIGHT,width=.8,centre=True)
    ly=h*.66
    _panel(c,w-24,ly,w-2,ly+23,STEEL)
    _rect(c,w-18,ly+8,w,ly+12,INK)
    _rect(c,w-16,ly+9,w-1,ly+11,STEEL_LIGHT)
    _ellipse(c,w-18,ly+10,2.5,2.5,INK)
    _ellipse(c,w-18,ly+10,1.4,1.4,AMBER)
    _ellipse(c,w-12,ly+17,2,2,INK)
    _ellipse(c,w-12,ly+17,1.1,1.1,RED)
    # Keep the original full frame footprint and red indicator at the top.
    _rounded(c,w-14,2,w-2,10,1.5,INK)
    lamp(c,w-8,6,RED,r=1.6,glow=5,k=.6)


def spur_hatch(c: Canvas, w, h):
    """Pressure hatch with a recessed seal and geared manual handwheel."""
    plate(c,0,0,w,h,(90,70,64),"hatch",seams=0)
    _rounded(c,3,9,w-3,h-9,5,STEEL_DARK)
    _rounded(c,5,12,w-5,h-12,4,(137,125,116))
    _rounded(c,8,15,w-8,h-15,3,INK)
    _rounded(c,10,17,w-10,h-17,2,(104,110,119))
    for y in (27,h-31):
        _rect(c,10,y,w-10,y+3,STEEL_DARK)
        _line(c,[(11,y+.7),(w-11,y+.7)],.8,STEEL_LIGHT)
    # Perimeter dogging points visibly bridge the hatch and frame.
    for y in (34,h*.51,h-35):
        for x in (7,w-13):
            _rounded(c,x,y-3,x+6,y+3,1,STEEL_DARK)
            _line(c,[(x+1,y-2),(x+5,y-2)],1,STEEL_LIGHT)
    cx,cy=w/2,h*.45
    r=w*.28
    _ellipse(c,cx,cy,r+2,r+2,STEEL_DARK)
    _ellipse(c,cx,cy,r-.8,r-.8,(81,92,102))
    # Broad rim and independently readable spokes over the recessed plate.
    c.put(c.mask(lambda p:p.ring(cx,cy,r,3.4)),INK)
    c.put(c.mask(lambda p:p.ring(cx,cy,r,2.1)),STEEL_LIGHT)
    for a in np.arange(0,np.pi*2,np.pi/3):
        end=(cx+(r-2)*np.cos(a),cy+(r-2)*np.sin(a))
        _line(c,[(cx,cy),end],3,INK)
        _line(c,[(cx,cy),end],1.5,STEEL_LIGHT)
    _ellipse(c,cx,cy,5,5,INK)
    _ellipse(c,cx,cy,3.5,3.5,STEEL_LIGHT)
    _ellipse(c,cx,cy,1.8,1.8,STEEL_DARK)
    # Door signage and a separate small status indicator.
    _panel(c,12,h*.69,w-12,h*.81,(229,220,200))
    letters(c,"SPUR",cx,h*.71,8,RED,width=1,centre=True)
    _rounded(c,cx-10,12,cx+10,21,2,INK)
    lamp(c,cx,16,RED,r=2,glow=5,k=.8)
    hazard(c,0,0,w,10)
    hazard(c,0,h-10,w,h)


# ---- Decks ----------------------------------------------------------------------------


def bunks(c: Canvas, w, h):
    """Two compact sleeping pods with mattresses, reading lights and lockers."""
    pod_w = w*.72
    for tier, y0 in enumerate((0, h*.5)):
        bottom = y0+h*.46
        plate(c, 0, y0, pod_w, bottom, (65, 81, 102), ("bunk", tier), seams=0)
        _rounded(c, 4, y0+5, pod_w-4, bottom-5, 6, INK)
        _rounded(c, 7, y0+8, pod_w-7, bottom-8, 4, (35,45,58))
        # Padded rear wall, reading lamp and small personal storage recess.
        _rounded(c, 10, y0+13, 55, bottom-23, 5, (58,70,83))
        _line(c, [(13,y0+19),(13,bottom-27)], .9, (85,99,110))
        _rounded(c, 14, y0+14, 32, y0+18, 2, STEEL_LIGHT)
        _rect(c, 17, y0+16, 29, y0+18, WARM)
        c.light(c.mask(lambda p: p.ellipse(23,y0+22,15,12), blur=3), WARM, .25)
        _rounded(c, 11, bottom-24, 38, bottom-14, 4, (218,218,206))
        _line(c, [(16,bottom-16),(31,bottom-16)], .9, (169,178,180))
        _line(c, [(14,bottom-20),(17,bottom-23),(31,bottom-23)], .8, (241,239,220))
        _rounded(c, 8, bottom-17, pod_w-8, bottom-8, 3, (162,179,190))
        _rect(c, 13, bottom-11, pod_w-13, bottom-9, (104,128,143))
        _rounded(c, 43, bottom-20, pod_w-11, bottom-10, 3, (65,132,142))
        _line(c, [(47,bottom-18),(pod_w-15,bottom-18)], 1.1, (134,183,183))
        # Draw the curtains as hanging folds, with an actual tied/open edge.
        _line(c, [(9,y0+10),(pod_w-8,y0+10)], 2, STEEL_LIGHT)
        curtain_start = pod_w*(.66 if tier==0 else .47)
        folds = np.linspace(curtain_start, pod_w-8, 8 if tier==0 else 11)
        for j,(x0,x1) in enumerate(zip(folds,folds[1:])):
            sway = (2 if tier==0 else -2)*(1-j/len(folds))
            colour = mix((67,105,127),(140,166,177),.3 if j%2 else .75)
            _poly(c, [(x0,y0+12),((x0+x1)/2,y0+13),(x1,y0+12),
                      (x1+sway,bottom-11),((x0+x1)/2+sway,bottom-8.5),
                      (x0+sway,bottom-10)], colour)
            _line(c, [(x0+.8,y0+14),(x0+sway+.8,bottom-13)], .7, mix(colour,HULL_LIGHT,.35))
        _line(c, [(curtain_start+1,y0+12),(curtain_start+3,bottom-10)], 1.4, (57,78,100))
        _rect(c, 0, bottom-3, pod_w, bottom, STEEL_DARK)
        _screws(c, 2.5, y0+2.5, pod_w-2.5, bottom-2.5)
        # Handhold / step integrated into the outer frame, not a new platform.
        _rounded(c, pod_w-11, bottom-14, pod_w-2, bottom-5, 2, INK)
        _line(c, [(pod_w-8,bottom-12),(pod_w-8,bottom-7)], 1.6, HULL_LIGHT)
        letters(c, f"0{tier+1}", 42, y0+15, 4.5, (164,187,196))
    plate(c, w*.74, 0, w, h, STEEL, "lockers", seams=0)
    for tier,y0 in enumerate((0,h*.5)):
        x0=w*.74+3; x1=w-3; y1=y0+h*.5-3
        _panel(c,x0,y0+3,x1,y1,(104,120,138))
        _rect(c,x0+4,y0+8,x0+20,y0+15,INK)
        letters(c,f"0{tier+1}",x0+7,y0+9,4.5,HULL_LIGHT)
        _vent(c,x0+9,y0+21,x1-x0-18,5)
        _handle(c,x0+6,y0+43,12)
        _line(c,[(x1-3,y0+10),(x1-3,y1-7)],1.2,STEEL_DARK)
        _screws(c,x0+3,y0+5,x1-3,y1-3)

def galley(c: Canvas, w, h):
    """A compact station kitchen with an induction hob and utensil storage."""
    top = h*.55
    plate(c,0,top,w,h,(129,142,151),"counter",seams=0)
    _rect(c,0,h-7,w,h,STEEL_DARK)
    for x0,x1 in ((3,54),(57,108),(111,169),(172,225),(228,w-3)):
        _panel(c,x0,top+6,x1,h-9,(157,168,172))
        _handle(c,(x0+x1)/2-7,top+11,14)
    # Oven door is integrated into the counter, with a gasket and controls.
    _panel(c,115,top+7,165,h-9,(57,70,84))
    _rounded(c,120,top+18,160,h-15,4,INK)
    _rounded(c,123,top+21,157,h-18,2,(50,72,82))
    _line(c,[(123,top+22),(154,top+22)],1.2,(114,153,160))
    for x in (124,139,154):
        _ellipse(c,x,top+12,2.8,2.8,HULL_LIGHT)
        _line(c,[(x,top+12),(x+1.4,top+10.6)],.6,INK)
    _rect(c,-2,top-3,w+2,top+1,HULL_LIGHT)
    _rect(c,-2,top-.5,w+2,top+1,STEEL)
    # Overhead doors, edge trim, pull handles and an under-cabinet rack.
    plate(c,4,0,w-4,h*.28,(117,133,145),"cupboards",seams=0)
    for x in (8,58,108,158,208):
        _panel(c,x,3,min(x+46,w-8),h*.28-3,(153,168,177))
        _handle(c,x+15,h*.28-11,15)
    _line(c,[(9,h*.28-1),(w-9,h*.28-1)],1.2,STEEL_DARK)
    # Small menu display, using meaningful short station-menu labels.
    _panel(c,12,top-25,104,top-6,STEEL_DARK)
    letters(c,"GALLEY",18,top-22,5,AMBER)
    letters(c,"SOUP  TEA",18,top-13,5,HULL_LIGHT)
    # Induction plate: the pan has a rim, a bowl and a connected handle.
    _rounded(c,135,top-10,202,top-3,2,INK)
    _ellipse(c,148,top-7,8,2.2,(111,128,136))
    _ellipse(c,181,top-7,8,2.2,(111,128,136))
    _poly(c,[(153,top-18),(185,top-18),(181,top-11),(158,top-11)],(77,88,94))
    _ellipse(c,169,top-18,16,3.4,INK)
    _ellipse(c,169,top-18,13.5,2.2,(177,124,70))
    _line(c,[(184,top-16),(197,top-20),(206,top-20)],3,INK)
    _line(c,[(185,top-17),(197,top-21),(205,top-21)],.9,STEEL_LIGHT)
    for x in (166,174):
        c.light(c.mask(lambda p: p.line([(x,top-22),(x-2,top-26),(x+1,top-30)],1.3),blur=1.3),HULL_LIGHT,.32)
    # Sink, gooseneck tap and cups; all remain inside the counter span.
    _rounded(c,218,top-7,251,top-3,2,STEEL_DARK)
    _ellipse(c,234,top-6,13,2,STEEL_LIGHT)
    _line(c,[(247,top-6),(247,top-19),(243,top-22),(238,top-22),(235,top-18)],3,STEEL_DARK)
    _line(c,[(247,top-7),(247,top-19),(243,top-22),(238,top-22)],1.2,HULL_LIGHT)
    for x,colour in ((112,(209,176,107)),(122,(108,160,160))):
        _poly(c,[(x-4,top-13),(x+4,top-13),(x+3,top-4),(x-3,top-4)],colour)
        _ellipse(c,x,top-13,4,1.4,INK)
        _ellipse(c,x,top-13,2.6,.6,colour)

def hydroponics(c: Canvas, w, h):
    """Two tiers of illuminated nutrient channels with distinct crops."""
    # Continuous irrigation pipes and structural posts.  The outer posts
    # and each tray keep their existing support heights and width.
    for x in (2,w-6):
        _rect(c,x,0,x+4,h,STEEL)
        _rect(c,x,0,x+1,h,STEEL_LIGHT)
    for i, y0 in enumerate((h*.08,h*.55)):
        tray_y=y0+h*.36
        _rect(c,0,y0,w,y0+4,(102,77,123))
        _rect(c,2,y0+.8,w-2,y0+2,(198,170,219))
        # Actual light bars rather than one floating translucent stripe.
        for x in range(8,int(w)-10,34):
            _rounded(c,x,y0+1,min(x+28,w-1),y0+4,1,(236,177,238))
        c.light(c.mask(box(0,y0+4,w,tray_y),blur=3),(218,138,245),.14)
        _line(c,[(w-10,y0+8),(w-10,tray_y+6),(8,tray_y+6)],2.4,(49,107,123))
        # Rounded channels with visible cups and drain fittings.
        plate(c,0,tray_y,w,tray_y+8,(190,201,204),("tray",i),seams=0)
        _rect(c,0,tray_y,w,tray_y+2,STEEL_DARK)
        _rect(c,0,tray_y+2,w,tray_y+3.3,HULL_LIGHT)
        _rect(c,0,tray_y+6.5,w,tray_y+8,STEEL)
        rng = c.rand("crops", i)
        # Each tier has short runs of different crops; the head sizes and
        # leaf attitudes vary between cups, while the channels stay aligned.
        for j, x0 in enumerate(range(13, int(w)-12, 16)):
            x = x0 + rng.uniform(-1.1, 1.1)
            kind = ((j//4) + i) % 3
            high = rng.uniform(11, 22)
            colour = ((91, 153, 75), (123, 170, 79), (49, 125, 93))[kind]
            _ellipse(c, x, tray_y+.65, 5.6, 1.6, INK)
            _line(c, [(x,tray_y), (x,tray_y-high*.48)], 1.1, LEAF_DARK)
            if kind == 0:  # Lettuce: overlapping, scalloped leaves in a rosette.
                for side in (-1, 1):
                    _poly(c, [(x,tray_y-2), (x+side*6,tray_y-3), (x+side*8,tray_y-7),
                              (x+side*7,tray_y-11), (x+side*4,tray_y-13),
                              (x+side*2,tray_y-10), (x,tray_y-6)], LEAF_DARK)
                    _ellipse(c,x+side*4,tray_y-8,4,3.8,colour)
                    _ellipse(c,x+side*3.5,tray_y-10,3.2,3.7,mix(colour,HULL_LIGHT,.14))
                _ellipse(c,x,tray_y-10.5,3.8,5.0,mix(colour,HULL_LIGHT,.25))
                _line(c,[(x,tray_y-5),(x,tray_y-14)],.6,LEAF_DARK)
            else:
                # A leaf is a tapered lens with its own curved midrib.
                # Construct both sides from a sampled sinusoidal width along
                # the leaf axis. The blade stays attached at its petiole.
                def blade(base, tip, radius, fill, vein):
                    v = np.asarray(tip)-base
                    norm = float(np.linalg.norm(v))
                    if norm == 0: return
                    n = np.array([-v[1],v[0]])/norm
                    ts = np.linspace(0,1,11)
                    def flank(sign):
                        return [tuple(np.asarray(base)+t*v+sign*radius*np.sin(np.pi*t)**.8*n) for t in ts]
                    _poly(c, flank(1)+flank(-1)[::-1], fill)
                    _line(c, [base, tuple(np.asarray(base)+v*.82)], .6, vein)
                root = (x, tray_y-1)
                for k, side in enumerate((-1,1,-1,1)):
                    stem_y = tray_y-4-k*high*.14
                    tip = (x+side*rng.uniform(4,8), stem_y-high*rng.uniform(.32,.58))
                    base = (x+side*1.4,stem_y-1)
                    _line(c, [(x,stem_y+1),base], 1.1, (160,99,79) if kind==1 else LEAF_DARK)
                    blade(base, tip, rng.uniform(2.4,3.7), mix(colour,HULL_LIGHT,.13*(k%2)), LEAF_DARK)
                blade((x,tray_y-6),(x+rng.uniform(-2,2),tray_y-high),3.3,mix(colour,HULL_LIGHT,.16),LEAF_DARK)
        for x in (4,w-8):
            _rect(c,x-2,tray_y+2,x+4,tray_y+7,STEEL_DARK)
            _ellipse(c,x+1,tray_y+4.5,.8,.8,HULL_LIGHT)
    # Post joints and top/bottom limits remain as authored.
    for x in (2,w-6):
        for y in (0,h*.46,h-6):
            _rect(c,x,y,x+4,y+4,STEEL_LIGHT)

def machinery(c: Canvas, w, h):
    """A recirculation plant: reservoir, pump, piping and breaker cabinet."""
    x0,x1=w*.05,w*.42
    # Preserve the reservoir footprint and existing riser connection.
    plate(c,x0,h*.25,x1,h,STEEL,"tank",seams=0)
    _ellipse(c,w*.235,h*.25,w*.185,10,STEEL_LIGHT)
    _ellipse(c,w*.235,h*.25,w*.17,7.6,(119,142,157))
    _line(c,[(x0+8,h*.25-2),(x1-8,h*.25-2)],1.1,HULL_LIGHT)
    _rect(c,x0+5,h*.28,x0+16,h-7,(96,119,137))
    _rect(c,x1-16,h*.28,x1-4,h-7,(52,69,86))
    for y in (h*.45,h*.70):
        _rect(c,x0,y,x1,y+5,STEEL_DARK)
        _rect(c,x0,y,x1,y+1.2,STEEL_LIGHT)
        for x in (x0+9,x1-10):
            _ellipse(c,x,y+2.8,1.5,1.5,HULL_LIGHT)
    # Bolted inspection hatch, readable level sight glass and pressure gauge.
    cx=(x0+x1)/2
    _ellipse(c,cx,h*.57,23,24,INK)
    _ellipse(c,cx,h*.57,20,21,STEEL_LIGHT)
    _ellipse(c,cx,h*.57,16,17,(65,88,108))
    for a in np.linspace(0,2*np.pi,8,endpoint=False):
        _ellipse(c,cx+18*np.cos(a),h*.57+19*np.sin(a),1.5,1.5,INK)
    _handle(c,cx-6,h*.57-2,12)
    _rounded(c,x0+8,h*.30,x0+19,h*.66,3,INK)
    _rounded(c,x0+11,h*.32,x0+16,h*.64,2,(36,65,78))
    _rect(c,x0+12,h*.46,x0+15,h*.63,CYAN)
    for y in np.arange(h*.33,h*.63,7):
        _line(c,[(x0+16,y),(x0+18,y)],.6,HULL_LIGHT)
    _dial(c,x1-15,h*.35,8,.64)
    # Pipe geometry stays inside the existing routing and attachment points.
    high=[(x1,h*.40),(w*.60,h*.40),(w*.60,h*.10),(w,h*.10)]
    low=[(x1,h*.80),(w*.95,h*.80)]
    for pts,width in ((high,6),(low,5)):
        _line(c,pts,width,(70,62,52))
        _line(c,[(x,y-1) for x,y in pts],width-2,(170,147,111))
        _line(c,[(x,y-2) for x,y in pts],.8,(218,200,165))
    for x,y in ((x1+4,h*.40),(w*.56,h*.40),(w*.70,h*.10),(w*.86,h*.10),(x1+4,h*.80),(w*.90,h*.80)):
        half = 3 if y == h*.10 else 5
        _rect(c,x-2,y-half,x+2,y+half,STEEL_DARK)
        _rect(c,x-1,y-half+1,x+1,y+half-1,STEEL_LIGHT)
    # Isolation valve: open spokes, wheel and stem connected to the pipe.
    vx,vy=w*.76,h*.10+15
    _rect(c,vx-2,h*.10,vx+2,vy,STEEL_DARK)
    c.put(c.mask(lambda p:p.ring(vx,vy,9,2.5)),RED)
    for a in np.linspace(0,2*np.pi,3,endpoint=False):
        _line(c,[(vx,vy),(vx+7.8*np.cos(a),vy+7.8*np.sin(a))],1.5,RED)
    _ellipse(c,vx,vy,2.7,2.7,STEEL_LIGHT)
    # The pump is in-line with the lower return pipe, supported on a mount.
    px,py=w*.55,h*.80
    _rounded(c,px-17,py-8,px+29,py+12,4,STEEL_DARK)
    _rounded(c,px+5,py-8,px+30,py+9,3,(88,117,134))
    for x in np.arange(px+9,px+28,4):
        _rect(c,x,py-7,x+1.5,py+8,STEEL_DARK)
    _ellipse(c,px,py,14,14,INK)
    _ellipse(c,px,py,11.5,11.5,STEEL_LIGHT)
    _ellipse(c,px,py,7,7,(65,99,121))
    _ellipse(c,px,py,2.5,2.5,INK)
    for x in (px-12,px+19):
        _poly(c,[(x,py+10),(x+5,py+10),(x+8,h-3),(x-3,h-3)],STEEL_DARK)
        _rect(c,x-3,h-3,x+8,h,STEEL_LIGHT)
    # Cabinet face, latches, breaker toggles and individual indicator lights.
    a,b=w*.66,w*.96; y0,y1=h*.30,h*.72
    _panel(c,a,y0,b,y1,(82,100,118))
    _panel(c,a+5,y0+5,b-5,y1-5,STEEL_DARK)
    letters(c,"POWER",(a+b)/2,y0+7,5.5,HULL_LIGHT,centre=True)
    for i in range(4):
        for j in range(2):
            x,y=w*.70+i*w*.065,h*.39+j*h*.15
            _rounded(c,x,y,x+w*.04,y+h*.10,1.6,INK)
            _rect(c,x+2,y+8,x+w*.04-2,y+15,(110,125,136))
            _line(c,[(x+3,y+10),(x+w*.04-3,y+10)],1.2,HULL_LIGHT)
            lamp(c,x+w*.02,y+3,GREEN if (i+j)%3 else AMBER,r=1.2,glow=3,k=.45)
    _screws(c,a+3,y0+3,b-3,y1-3)
    hazard(c,x0,h-6,x1,h)

#: The tram car's floor, in world units of its piece: the platform's top
#: (`TRAM_FLOOR_Y`) and the part of the car's width it covers.
TRAM_FLOOR_Y = 88
TRAM_FLOOR_SPAN = (16, 208)


def tram(c: Canvas, w, h):
    """Orthographic pressure cabin on the existing 192-unit moving deck.

    All furnishings belong to the back wall. The rider's floor and platform
    contract stay at TRAM_FLOOR_Y, including the full span of the step.
    """
    x0, x1 = TRAM_FLOOR_SPAN
    floor = TRAM_FLOOR_Y
    teal = (53, 98, 114)
    seal = (30, 43, 56)
    # A shaped cabin with a continuous lower sill, curved roof and integral
    # end pillars. The inset windows are glazing on the back wall, not new
    # collision surfaces.
    _rounded(c, x0 + 4, 13, x1 - 4, floor, 11, seal)
    _rounded(c, x0 + 6, 15, x1 - 6, floor, 9, (111, 129, 144))
    _rect(c, x0 + 8, 66, x1 - 8, floor, teal)
    _line(c, [(x0+10, 67), (x1-10, 67)], 1.2, (128, 168, 175))
    for i in range(3):
        wx = x0 + 16 + i * 56
        _rounded(c, wx, 28, wx + 48, 64, 6, seal)
        _rounded(c, wx+1.5, 29.5, wx+46.5, 62.5, 4.5, HULL_LIGHT)
        _rounded(c, wx+3, 31, wx+45, 61, 3.5, STEEL_DARK)
        glass = c.mask(lambda p: p.rect(wx+5, 34, wx+43, 58))
        c.put(glass, (24, 39, 65))
        c.light(glass * np.clip((c.y-44)/14, 0, 1), (112, 170, 210), .28)
        # Flat glazing highlights, clipped to the window; no fake extruded
        # side faces or cast shadows.
        c.put(glass*c.mask(lambda p:p.poly([(wx+8,34),(wx+14,34),(wx+28,58),(wx+23,58)])), (145,191,218), .13)
        _line(c, [(wx+7, 61.7),(wx+41, 61.7)], .75, STEEL_LIGHT)
        # Inset seat-back / service panel on the lower cabin wall.
        _rounded(c, wx+2, 73, wx+46, 84, 3, seal)
        _rounded(c, wx+3.3, 74.2, wx+44.7, 82.6, 2.3, (122,145,157))
        _line(c, [(wx+7,75),(wx+41,75)], .8, HULL_LIGHT)
    # Narrow ceiling handrail, attached at the mullions rather than hanging
    # a series of unsupported objects in the passenger opening.
    for x in (x0+12,x0+70,x0+126,x1-12):
        _rect(c,x-2,21,x+2,26,seal)
        _ellipse(c,x,25,1.5,1.5,HULL_LIGHT)
    _line(c, [(x0+12,25.5),(x1-12,25.5)], 2.2, seal)
    _line(c, [(x0+12,25),(x1-12,25)], .9, HULL_LIGHT)
    # Original roof envelope, with a curved central painted shell and
    # recessed destination plaque. Retains its exact top/side envelope.
    roof = c.mask(lambda p: [p.rect(x0 + 8, 8, x1 - 8, 22), p.ellipse(x0 + 8, 15, 8, 7), p.ellipse(x1 - 8, 15, 8, 7)])
    c.put(roof, seal)
    c.put(roof*c.mask(lambda p:[p.rect(x0+8,9,x1-8,20.8),p.ellipse(x0+8,15,6.5,6),p.ellipse(x1-8,15,6.5,6)]), HULL_LIGHT)
    c.tone(roof*np.clip((c.y-8)/14,0,1),-.16)
    _rounded(c,76,10,148,20.5,2,seal)
    letters(c,"SPOKE 01",112,12,6.2,(226,231,219),.85,centre=True)
    # Curved integral pillars: lights, metal retainers and door guides.
    for px, colour in ((x0,RED),(x1-8,GREEN)):
        _poly(c,[(px,15),(px+8,18),(px+8,83),(px+5,88),(px,88)],seal)
        _rect(c,px+1.3,20,px+4.8,83,STEEL_LIGHT)
        _rect(c,px+5,24,px+7,85,STEEL)
        _rounded(c,px+1,27,px+7,34,2,seal)
        _ellipse(c,px+4,30,2,2,colour)
        _ellipse(c,px+3.6,29.4,.7,.7,HULL_LIGHT)
    # Unchanged platform top and span; continuous metal sill below it.
    plate(c,x0,floor,x1,floor+10,STEEL_DARK,"tram floor",seams=0)
    hazard(c,x0,floor,x1,floor+3)
    _line(c,[(x0+2,floor+5),(x1-2,floor+5)],1.3,STEEL_LIGHT)
    for x in (x0+6,x1-6):
        _ellipse(c,x,floor+7,1.3,1.3,HULL_LIGHT)
    # Guide trucks and bearing caps, with the original track contact
    # envelope. All of this travels with the car, beneath the walking deck.
    for gx in (x0+30,x1-54):
        _poly(c,[(gx,floor+10),(gx+24,floor+10),(gx+24,h-2),(gx,h-2)],seal)
        _poly(c,[(gx+2,floor+10),(gx+22,floor+10),(gx+19,h-3),(gx+5,h-3)],STEEL)
        _line(c,[(gx+3,floor+11),(gx+21,floor+11)],1.1,STEEL_LIGHT)
        _ellipse(c,gx+12,h-6,5,5,STEEL_LIGHT)
        _ellipse(c,gx+12,h-6,3.7,3.7,seal)
        _ellipse(c,gx+12,h-6,2.0,2.0,HULL_LIGHT)
        _ellipse(c,gx+5,floor+13,1.1,1.1,HULL_LIGHT)
        _ellipse(c,gx+19,floor+13,1.1,1.1,HULL_LIGHT)


def bench(c: Canvas, w, h):
    """A low observation bench: separate upholstered pads on a cast base."""
    y=h*.30
    # Preserve the old seat and floor heights, but shape the supporting
    # frame, upholstery seams and brackets as distinct materials.
    _rounded(c,0,h*.35,w-.5,h*.60,3,(53,67,88))
    _rect(c,0,h*.47,w,h*.55,STEEL_DARK)
    _line(c,[(3,h*.38),(w-3,h*.38)],.8,STEEL_LIGHT)
    for i in range(3):
        x0=2+i*(w-4)/3; x1=2+(i+1)*(w-4)/3-1
        _rounded(c,x0,y,x1,h*.44,2.7,(105,60,65))
        _rounded(c,x0+1,y+.3,x1-1,h*.40,2,(150,84,82))
        _line(c,[(x0+3,y+1),(x1-3,y+1)],.65,(195,124,111))
        _line(c,[(x0+3,h*.42),(x1-3,h*.42)],.65,(76,44,54))
    for x in (8,w-16):
        _poly(c,[(x-2,h*.56),(x+10,h*.56),(x+6,h-2),(x+1,h-2)],STEEL_DARK)
        _poly(c,[(x,h*.60),(x+3,h*.60),(x+3,h-3),(x+1,h-2)],STEEL_LIGHT)
        _rounded(c,x-3,h-3,x+11,h-.5,1.3,STEEL_DARK)
        _ellipse(c,x+4,h*.62,1.2,1.2,HULL_LIGHT)

#: Each piece: (width, height) in world units, and how it is drawn.
PIECES: Dict[str, Tuple[float, float, Callable]] = {
    "orbital_hauler": (900, 300, hauler),
    "orbital_shuttle": (300, 140, shuttle),
    "orbital_freight_stack": (180, 120, freight_stack),
    "orbital_consignment": (72, 52, consignment),
    "orbital_conveyor": (480, 48, conveyor),
    "orbital_customs_desk": (200, 110, customs_desk),
    "orbital_manifest_board": (300, 150, manifest_board),
    "orbital_quarantine_gate": (96, 144, quarantine_gate),
    "orbital_spur_hatch": (64, 128, spur_hatch),
    "orbital_bunks": (220, 160, bunks),
    "orbital_galley": (260, 120, galley),
    "orbital_hydroponics": (240, 140, hydroponics),
    "orbital_machinery": (300, 200, machinery),
    "orbital_bench": (160, 40, bench),
    "orbital_tram": (224, 112, tram),
}


#: Room round each piece in the frame, so a stroke on its edge is not cut.
MARGIN = 6


def _frame_size(name: str) -> Tuple[int, int]:
    w, h, _ = PIECES[name]
    return (int((w + 2 * MARGIN) * PX), int((h + 2 * MARGIN) * PX))


def _draw(name: str) -> Image.Image:
    w, h, draw = PIECES[name]
    c = Canvas(name, w + 2 * MARGIN, h + 2 * MARGIN, origin=(-MARGIN, -MARGIN), ppu=PX)
    draw(c, w, h)
    return c.image()


def _renderer(name: str):
    def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
        del frame_idx, nframes
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return _draw(name)

    def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
        del anim, frame_idx, nframes
        fw, fh = _frame_size(name)
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh - MARGIN * PX)}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", 1, 400)],
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=_frame_size(name),
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


def _actor(name: str) -> dict:
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": ["prop", "scenery"]},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": ["prop", "scenery", "orbital"],
    }


TARGETS = {name: {"render": _renderer(name), "actor_metadata": _actor(name)} for name in PIECES}

__all__ = ["MARGIN", "PIECES", "PX", "TARGETS"]
