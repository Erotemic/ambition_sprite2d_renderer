"""Dimension-neutral architectural elevation painters for parallax cards.

Coordinates and dimensions are fractions of the panel, not world units. A
material palette is independent of roof profile, arch profile, or building
layout. Structural assemblies share a depth plane; openings have real alpha
cutouts. No gates, ladders, signs, occupants, or interactive geometry.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import Art, RGB, mix, scale

Roof = Literal['gable', 'hip', 'flat', 'dome']
Arch = Literal['round', 'pointed']


@dataclass(frozen=True)
class Masonry:
    body: RGB
    light: RGB
    shade: RGB
    mortar: RGB
    aperture: RGB
    roof: RGB
    timber: RGB
    accent: RGB


def finish(art: Art, c: SceneryCanvas, tag: str) -> np.ndarray:
    layer = c.layer()
    art.grain(layer, tag, .65)
    return layer


def masonry(c: SceneryCanvas, rng, left: float, top: float, right: float,
            foot: float, p: Masonry, *, course: float = .019,
            block: float = .043, irregular: bool = False) -> None:
    """Staggered blocks; all joints and facets are contained in the wall."""
    c.rect(left, top, right, foot, p.body)
    rows = max(1, round((foot-top)/course))
    h = (foot-top)/rows
    for row in range(rows):
        y = top+row*h
        x = left - (block*.5 if row % 2 else 0)
        while x < right:
            width = block * (rng.uniform(.72, 1.30) if irregular else 1.)
            a, b = max(left, x), min(right, x+width)
            if b > a + .001:
                col = mix(p.body, rng.choice((p.light, p.shade)), rng.uniform(.04,.22))
                c.rect(a, y+.001, b, min(foot,y+h-.001), col)
                if a > left+.002 and b < right-.002:
                    c.line([(a+.001,y+.002),(b-.002,y+.002)],mix(col,p.light,.45),.0011)
                    c.line([(b-.001,y+.003),(b-.001,min(foot,y+h-.002))],p.mortar,.0011)
            x += width
        if left == 0 and right == 1:
            # The end blocks are two halves of a single stone across the
            # wrap boundary. Keep their face color and course joints equal.
            shoulder = .018 if row % 2 else .026
            col = mix(p.body, p.light, .10 + .03 * (row % 3))
            for a, b in ((0., shoulder), (1.-shoulder, 1.)):
                c.rect(a, y, b, min(foot, y+h), col)
                c.line([(a, y+.002), (b, y+.002)], mix(col,p.light,.45), .0011)
            c.line([(shoulder,y),(shoulder,y+h)],p.mortar,.0011)
            c.line([(1.-shoulder,y),(1.-shoulder,y+h)],p.mortar,.0011)
        if row:
            c.line([(left,y),(right,y)],p.mortar,.0011)


def roof(c: SceneryCanvas, left: float, eave: float, w: float, rise: float,
         p: Masonry, *, form: Roof) -> None:
    """Orthographic roof profile, with surface courses following the form."""
    over = .005
    l,r=left-over,left+w+over
    center=left+w/2
    if form == 'flat':
        c.rect(l,eave-.009,r,eave+.004,p.shade)
        c.rect(l,eave-.009,r,eave-.005,p.light)
    elif form == 'dome':
        points=[(center+w*.49*math.cos(t*math.pi/36),eave-rise*math.sin(t*math.pi/36)) for t in range(37)]
        c.poly(points,p.roof)
        for f in (-.7,-.35,0,.35,.7):
            c.line([(center+w*.47*f*math.cos(t*math.pi/36),eave-rise*math.sin(t*math.pi/36)) for t in range(19)],mix(p.roof,p.light,.32),.0014)
        c.rect(l,eave-.002,r,eave+.004,p.shade)
    else:
        peak=w*.5 if form=='gable' else w*.22
        ridge_l=left+peak; ridge_r=left+w-peak
        c.poly([(l,eave),(ridge_l,eave-rise),(ridge_r,eave-rise),(r,eave)],p.roof)
        for t in (.23,.46,.69,.89):
            y=eave-rise*t
            a=l+(ridge_l-l)*t; b=r+(ridge_r-r)*t
            c.line([(a+.002,y),(b-.002,y)],mix(p.roof,p.shade,.32),.0013)
            for j in range(1,max(1,round((b-a)/.016))):
                x=a+j*.016+(int(t*10)%2)*.006
                if x<b-.003:c.line([(x,y),(x+.001,min(eave,y+.006))],mix(p.roof,p.shade,.25),.001)
        c.line([(l,eave),(ridge_l,eave-rise),(ridge_r,eave-rise),(r,eave)],mix(p.roof,p.light,.38),.0025)
        c.rect(l,eave-.001,r,eave+.004,p.shade)


def arch_curve(x: float, spring: float, half: float, *, style: Arch) -> list[tuple[float,float]]:
    """An arch intrados sampled from left spring to right spring."""
    if style == 'round':
        return [(x+half*math.cos(math.pi-i*math.pi/32),spring-half*math.sin(math.pi-i*math.pi/32)) for i in range(33)]
    # Equilateral pointed arch: intersecting circles centered at the springings.
    left=[(x+half+2*half*math.cos(math.pi-i*math.pi/48),spring-2*half*math.sin(math.pi-i*math.pi/48)) for i in range(17)]
    return left+[(2*x-a,b) for a,b in reversed(left[:-1])]


def opening(c: SceneryCanvas, x: float, spring: float, half: float, foot: float,
            *, style: Arch, fill=(0,0,0,0)) -> None:
    c.poly([(x-half,foot),*arch_curve(x,spring,half,style=style),(x+half,foot)],fill)


def voussoirs(c: SceneryCanvas, x: float, spring: float, half: float,
              thick: float, p: Masonry, *, style: Arch) -> None:
    """A ring of wedge-shaped stones. Decorative joints stay on the ring."""
    inner=arch_curve(x,spring,half,style=style)
    outer=arch_curve(x,spring,half+thick,style=style)
    for i in range(0,len(inner)-1,4):
        j=min(i+4,len(inner)-1)
        c.poly([*inner[i:j+1],*reversed(outer[i:j+1])],mix(p.body,p.light,.24+(i%3)*.07))
        c.line([inner[i],outer[i]],p.mortar,.0013)
    c.line(outer,p.light,.002)


def column(c: SceneryCanvas, x: float, top: float, foot: float,
           w: float, p: Masonry) -> None:
    """Fluted shaft with abacus, capital, plinth and tapered silhouette."""
    c.poly([(x-w*.45,top),(x+w*.45,top),(x+w*.56,foot),(x-w*.56,foot)],p.body)
    for f in (-.30,-.12,.08,.27):
        c.line([(x+f*w,top+.006),(x+f*w*1.15,foot-.007)],mix(p.body,p.shade,.44),.0013)
    c.line([(x-w*.43,top+.006),(x-w*.53,foot-.006)],p.light,.002)
    for y,a,b in ((top-.006,.83,.012),(top+.006,.65,.005),(foot-.010,.69,.005),(foot-.005,.82,.010)):
        c.rect(x-w*a,y,x+w*a,y+b,p.light)
        c.rect(x-w*a,y+b-.002,x+w*a,y+b,p.shade)


def arcade(art: Art, p: Masonry, *, style: Arch = 'round', bays: int = 5,
           aqueduct: bool = False) -> np.ndarray:
    """Continuous arched masonry: cut through every opening after painting."""
    c=SceneryCanvas(art); rng=art.rand('arch courses')
    span=1/bays; half=span*(.34 if aqueduct else .35)
    top=.355 if style=='pointed' else (.458 if aqueduct else .375)
    spring=.52 if style=='pointed' else (.552 if aqueduct else .485)
    foot=.79
    masonry(c,rng,0,top,1,foot,p,course=.018,block=.047)
    for i in range(bays):
        x=(i+.5)*span
        opening(c,x,spring,half,foot+.005,style=style)
        voussoirs(c,x,spring,half,.014,p,style=style)
        # Attached jamb blocks and imposts; do not span the cutout.
        for side in (-1,1):
            edge=x+side*half
            c.rect(min(edge,edge+side*.012),spring,max(edge,edge+side*.012),foot,p.light)
            c.rect(min(edge,edge+side*.019),spring-.005,max(edge,edge+side*.019),spring+.004,p.shade)
    c.rail(top-.014,.013,p.body,p.light,p.shade)
    c.rail(top+.002,.009,p.light,p.light,p.shade)
    if aqueduct:
        c.rail(top-.032,.015,p.shade,p.light,p.mortar)
        # A second low arcade band is deliberately not painted: the open
        # main arches are enough to read the silhouette at game scale.
    else:
        for i in range(1,bays):
            x=i*span
            column(c,x,top+.024,foot,.019,p)
    c.rect(0,foot,1,1,p.shade)
    # Repeat shoulders are deliberately structural piers. The grain changes
    # the material but not its opacity.
    return finish(art,c,'arch masonry')


def colonnade(art: Art, p: Masonry, *, bays: int = 6) -> np.ndarray:
    c=SceneryCanvas(art)
    top,foot=.39,.73
    c.rail(top-.035,.026,p.body,p.light,p.shade)
    c.rail(top-.009,.020,p.light,p.light,p.shade)
    for i in range(1,bays):
        x=i/bays
        column(c,x,top+.009,foot,.031,p)
        c.oval(x,top-.022,.005,.005,p.accent)
        c.oval(x,top-.022,.002,.002,p.light)
    for i in range(bays):
        x=(i+.5)/bays
        c.line([(x-.033,top-.022),(x-.012,top-.022),(x,top-.028),(x+.012,top-.022),(x+.033,top-.022)],p.shade,.0017)
    # Boundary half-columns line up with the neighboring tile.
    for x in (0.,1.):
        c.rect(max(0,x-.022),top+.009,min(1,x+.022),foot,p.body)
    c.rail(foot,.014,p.body,p.light,p.shade)
    c.rail(foot+.014,.017,p.shade,p.light,p.shade)
    c.rect(0,foot+.031,1,1,p.body)
    return finish(art,c,'colonnade')


def house(c: SceneryCanvas, rng, x: float, foot: float, w: float, h: float,
          p: Masonry, *, form: Roof, timber_frame: bool = False) -> None:
    top=foot-h
    if timber_frame:
        c.rect(x,top,x+w,foot,p.body)
        c.rect(x,top,x+w,top+.006,p.timber)
        c.rect(x,foot-.005,x+w,foot,p.timber)
        for u in (0,.33,.67,1):c.line([(x+w*u,top),(x+w*u,foot)],p.timber,.004)
        for u in (0,.33,.67):
            c.line([(x+w*u,top+.004),(x+w*(u+.33),foot-.005)],p.timber,.0025)
    else:
        masonry(c,rng,x,top,x+w,foot,p,course=.011,block=.025)
    c.rect(x+w*.88,top,x+w,foot,mix(p.body,p.shade,.48))
    roof(c,x,top,w,min(.060,w*(.42 if form=='gable' else .28)),p,form=form)
    floors=max(1,int(h/.045)); cols=max(2,int(w/.032))
    for row in range(floors):
        for j in range(cols):
            cx=x+w*(j+.5)/cols; y=top+h*(row+.22)/floors
            ww=min(.013,w/cols*.47);hh=min(.019,h/floors*.43)
            c.rect(cx-ww/2-.002,y-.002,cx+ww/2+.002,y+hh+.002,p.light)
            c.rect(cx-ww/2,y,cx+ww/2,y+hh,p.aperture)
            c.line([(cx,y),(cx,y+hh)],p.timber,.0012)
    dw=min(.017,w*.25)
    c.rect(x+w*.49-dw/2,foot-.026,x+w*.49+dw/2,foot,p.aperture)
    c.line([(x+w*.49,foot-.025),(x+w*.49,foot)],p.timber,.0014)


def rooftop_district(art: Art, p: Masonry, *, forms: tuple[Roof,...],
                     timber_frame: bool = False) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('roof groups')
    masonry(c,rng,0,.637,1,.735,p,course=.018,block=.058)
    c.rail(.637,.008,p.body,p.light,p.shade)
    c.rect(0,.735,1,1,p.shade)
    # Unequal blocks and gaps; occasional raised courtyard instead of a
    # uniformly spaced silhouette. No single skyline landmark.
    for group,(l,r,y) in enumerate(((.035,.27,.62),(.31,.58,.594),(.63,.78,.625),(.82,.966,.603))):
        masonry(c,rng,l,y,r,.645,p,course=.013,block=.027)
        x=l+.007; i=0
        while x<r-.040:
            w=min(r-x-.007,rng.uniform(.049,.095));h=rng.uniform(.042,.103)
            house(c,rng,x,y,w,h,p,form=forms[(i+group)%len(forms)],timber_frame=timber_frame)
            x+=w+rng.uniform(.006,.018);i+=1
        c.rect(l,y-.002,r,y+.003,p.light)
        # Ground the terrace at its edge with a repeating stone coping.
        c.rect(l,y+.003,r,y+.008,mix(p.body,p.shade,.23))
    return finish(art,c,'rooftop groups')


def fortifications(art: Art, p: Masonry, *, rubble: bool = False,
                   timber: bool = False) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('curtain wall')
    if timber:
        c.rect(0,.63,1,1,p.shade)
        for i in range(2,39):
            x=i*.025; y=.48+rng.uniform(-.012,.012)
            c.poly([(x-.011,.642),(x-.011,y+.014),(x,y),(x+.011,y+.014),(x+.011,.642)],p.timber)
            c.line([(x-.007,y+.014),(x-.007,.641)],p.light,.0018)
        c.rail(.53,.012,p.shade,p.light,p.mortar)
        c.rail(.606,.012,p.shade,p.light,p.mortar)
    else:
        masonry(c,rng,0,.505,1,.73,p,course=.019,block=.042,irregular=rubble)
        c.rail(.499,.011,p.body,p.light,p.shade)
        for i in range(1,24):
            x=i/24
            c.rect(x-.013,.475,x+.013,.504,p.body)
            c.rect(x-.014,.475,x+.014,.479,p.light)
        for x,w,top in ((.22,.095,.37),(.64,.125,.40),(.85,.077,.43)):
            masonry(c,rng,x-w/2,top,x+w/2,.73,p,course=.018,block=.032,irregular=rubble)
            c.rect(x-w/2-.005,top-.007,x+w/2+.005,top+.003,p.light)
            c.rect(x+w*.38,top+.004,x+w*.50,.73,mix(p.body,p.shade,.38))
            c.rect(x-w/2,top+.006,x-w*.40,.73,mix(p.body,p.light,.20))
            c.rect(x-w/2-.004,top+.039,x+w/2+.004,top+.044,p.shade)
            c.rect(x-w/2-.004,top+.038,x+w/2+.004,top+.040,p.light)
            for j in range(4):
                xx=x+w*(j/3-.5)
                c.rect(xx-.009,top-.028,xx+.009,top-.006,p.body)
                c.rect(xx-.009,top-.028,xx+.009,top-.024,p.light)
            for y in (top+.057,top+.124):
                c.rect(x-.003,y,x+.003,y+.024,p.aperture)
        c.rect(0,.73,1,1,p.shade)
    return finish(art,c,'fortification materials')


def market_street(art: Art, p: Masonry, *, timber_frame: bool,
                  roofs: tuple[Roof,...]) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('market blocks')
    c.rect(0,.703,1,1,p.shade)
    for i,(x,w,h) in enumerate(((.045,.141,.175),(.21,.118,.134),(.368,.20,.164),(.61,.139,.19),(.788,.169,.146))):
        house(c,rng,x,.704,w,h,p,form=roofs[i%len(roofs)],timber_frame=timber_frame)
        # Separate awning, brackets and poles all attached to the same shop.
        if i==1:continue
        a=x+.006;b=x+w-.006;y=.574+rng.uniform(-.012,.012);drop=.025
        c.line([(a,y+.004),(a-.004,.705)],p.timber,.003)
        c.line([(b,y+.004),(b+.004,.705)],p.timber,.003)
        for j in range(7):
            lo=a+(b-a)*j/7;hi=a+(b-a)*(j+1)/7
            color=p.accent if j%2 else p.light
            c.poly([(lo,y),(hi,y),(hi+.002,y+drop),(lo-.002,y+drop)],color)
            c.rect(lo,y+drop-.002,hi,y+drop+.006,mix(color,p.shade,.22))
        # Visible shop openings below each cloth canopy. The counter sits
        # in the opening, with the pole in front rather than disconnected.
        c.rect(a+.006,y+drop+.008,b-.006,.676,p.aperture)
        for j in range(1,4):
            xx=a+(b-a)*j/4
            c.line([(xx,y+drop+.008),(xx,.675)],p.timber,.002)
        c.rect(a+.005,.663,b-.005,.675,p.timber)
        c.rect(a+.005,.663,b-.005,.666,p.light)
        # Repaint the attached front supports across the counter.
        c.line([(a,y+drop),(a-.004,.705)],p.timber,.003)
        c.line([(b,y+drop),(b+.004,.705)],p.timber,.003)
    return finish(art,c,'market elevations')
