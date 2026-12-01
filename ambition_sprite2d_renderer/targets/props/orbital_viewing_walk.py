"""Telescope and display on the observation deck's existing viewing walk.

The walk is a SurfaceChain; the instrument, display and bench remain
scenery, in the same three footprints and at the same support heights.
"""
from __future__ import annotations

import math

from ...authoring.rig import ellipse_points
from ._district_props import Piece, targets
from .orbital_station import (AMBER, CYAN, HULL, HULL_LIGHT, INK, STEEL,
                              STEEL_DARK, STEEL_LIGHT, _ellipse, _line,
                              _panel, _poly, _rect, _rounded, _screws)
from .math_town_interiors import letters

FLOOR = 704
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
TEAL=(52,92,110)


def scope(c):
    """An alt-azimuth viewer: connected yoke, lens tube and focus knob.

    Tube coordinates follow its optical axis, so the collars and glass
    remain perpendicular to the tube in this side view.
    """
    # Fixed base, pedestal and side-view altitude bearing.
    _rounded(c,803,579,837,584,1.4,INK)
    _rect(c,805,580,835,582,STEEL_LIGHT)
    _poly(c,[(810,579),(812,573),(814,549),(825,549),(828,573),(831,579)],STEEL_DARK)
    _poly(c,[(814,577),(816,553),(821,553),(821,577)],STEEL_LIGHT)
    _rounded(c,813,568,827,574,2,TEAL)
    _ellipse(c,820,550,7.5,7.5,INK)
    _ellipse(c,820,550,5.8,5.8,STEEL_LIGHT)
    # Unit axis and perpendicular in screen coordinates, fixed at the
    # original optical direction. Cross-sections are elliptical ends of
    # a cylinder, not added perspective sides on the surrounding furniture.
    start=(802.,560.); end=(841.,530.)
    dx,dy=end[0]-start[0],end[1]-start[1]
    length=math.hypot(dx,dy); ux,uy=dx/length,dy/length
    def at(s,n):return (start[0]+ux*s-uy*n,start[1]+uy*s+ux*n)
    def section(s,depth,r,col):
        _poly(c,[at(s+x,y) for x,y in ellipse_points((0,0),(depth,r),samples=32)],col)
    def barrel(a,b,ra,rb,col):
        _poly(c,[at(a,-ra),at(b,-rb),at(b,rb),at(a,ra)],col)
    # Focus housing, main tube, objective shield and their collars.
    barrel(0,length,5.6,7,INK)
    barrel(2,length-3,4.4,5.8,(198,211,219))
    barrel(9,length-8,3.9,5.2,(140,168,182))
    _line(c,[at(8,-3.7),at(length-8,-4.7)],.9,HULL_LIGHT)
    for a,b,r in ((4,10,6.1),(21,26,6.8),(length-10,length-2,7.6)):
        barrel(a,b,r,r,STEEL_DARK)
        barrel(a+1,b-.8,r-.8,r-.8,TEAL)
        _line(c,[at(a+1,-r+.8),at(b-.8,-r+.8)],.8,STEEL_LIGHT)
    section(0,3.2,6,STEEL_DARK)
    section(-2,2.3,4.7,INK)
    section(-3.2,1.2,3.3,(46,65,77))
    # Lens housing ends at the existing frame top; no extra protrusion.
    section(length-1,3,7.6,STEEL_DARK)
    section(length,2.6,6.5,STEEL_LIGHT)
    section(length+.9,2,5.5,INK)
    section(length+1.2,1.65,4.8,(48,114,151))
    _line(c,[at(length+2.1,-2.3),at(length+2.35,-.4)],1.0,CYAN)
    # Visible altitude knob on the side of the mount, with an attached
    # manual focus wheel at the rear of the instrument.
    _ellipse(c,820,550,4.6,4.6,STEEL_DARK)
    _ellipse(c,820,550,2.8,2.8,HULL_LIGHT)
    _ellipse(c,820,550,1.25,1.25,INK)
    fx,fy=at(9,5.1)
    _ellipse(c,fx,fy,3.3,3.3,INK)
    _ellipse(c,fx,fy,2.3,2.3,TEAL)
    _line(c,[(fx-1.2,fy-.8),(fx+1.2,fy+.8)],.75,HULL_LIGHT)


def viewing_scope(c, _):
    """An interpretive display and fixed observation bench under the scope."""
    # Preserve original bench height and leg footprint. Tapered legs,
    # bolted brackets and padded seat with rounded corners.
    for x in (778,849):
        _poly(c,[(x,665),(x+5,665),(x+5,FLOOR),(x,FLOOR)],INK)
        _rect(c,x+1,668,x+2.5,FLOOR-2,STEEL_LIGHT)
        _rect(c,x,700,x+5,FLOOR,STEEL_DARK)
    _rounded(c,768,656,864,668,2,INK)
    _rounded(c,769,656,863,662,2,(117,139,155))
    _line(c,[(772,657.2),(860,657.2)],1.1,HULL_LIGHT)
    for x in (781,816,851):
        _ellipse(c,x,664,1.4,1.4,AMBER)
    # Framed interpretive display. It shows a schematic rather than
    # inventing precise orbital or navigation data.
    _panel(c,727,597,919.5,637,STEEL)
    _rounded(c,731,601,916,633,2,(18,38,50))
    _rect(c,734,603,913,611,TEAL)
    letters(c,"OBSERVATION WALK",741,604.3,5.4,HULL_LIGHT,.7)
    # Diagram with circular body, tilted orbit and reference marker.
    _ellipse(c,756,621.5,8,8,(57,116,151))
    _ellipse(c,754,620,5.5,6,(89,149,176))
    _poly(c,[(751,616),(755,614),(758,617),(755,621),(751,620)],(101,153,130))
    _poly(c,[(758,621),(761,619),(763,622),(760,626),(757,625)],(101,153,130))
    orbit=[(756+17*math.cos(t),621.5+6*math.sin(t)-4*math.cos(t)) for t in (i*math.tau/64 for i in range(65))]
    _line(c,orbit,.75,CYAN)
    _rect(c,769,616,774,619,AMBER)
    letters(c,"ORBITAL VIEW",785,614,5.5,CYAN,.72)
    letters(c,"ALIGN  FOCUS",785,622.5,4.8,HULL_LIGHT,.68)
    for x in (908,911):
        _ellipse(c,x,625,1.05,1.05,AMBER if x==911 else CYAN)
    _screws(c,729,599,918,635)
    scope(c)


TARGETS = targets({
    "orbital_viewing_scope": Piece((722,524,926,FLOOR),viewing_scope),
},PAL)
