"""Shared waterfront, milling and industrial elevation geometry.

All assemblies use normalized panel coordinates. Material is independent of
structural form. Supports, machinery and their attached loads stay on the
same depth plane; scenery never supplies collision, ladders or gates.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .architectural_landscape import Masonry, finish, masonry, roof
from .artkit import Art, RGB, mix


@dataclass(frozen=True)
class IndustrialStyle:
    masonry: Masonry
    wood: RGB
    wood_light: RGB
    wood_dark: RGB
    steel: RGB
    steel_light: RGB
    steel_dark: RGB
    glass: RGB
    accent: RGB


def beam(c: SceneryCanvas, a, b, width: float, p: IndustrialStyle, *, timber=False):
    """A flat elevation of a girder, with an edge highlight."""
    dark, body, light = (p.wood_dark, p.wood, p.wood_light) if timber else (p.steel_dark, p.steel, p.steel_light)
    c.line([a, b], dark, width)
    c.line([a, b], body, width*.68)
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = math.hypot(dx,dy)
    if d:
        offset = (dy/d*width*.24, -dx/d*width*.24)
        c.line([(x+offset[0],y+offset[1]) for x,y in (a,b)],light,width*.15)


def truss(c, left, right, top, depth, p, *, bays=6, timber=False):
    """Open triangulated web with upper and lower chords."""
    for i in range(bays):
        a=left+(right-left)*i/bays; b=left+(right-left)*(i+1)/bays
        beam(c,(a,top),(b,top+depth),.005,p,timber=timber)
        beam(c,(a,top+depth),(a,top),.004,p,timber=timber)
        if i%2==0:
            beam(c,(a,top+depth),(b,top),.003,p,timber=timber)
    beam(c,(left,top),(right,top),.008,p,timber=timber)
    beam(c,(left,top+depth),(right,top+depth),.009,p,timber=timber)
    beam(c,(right,top),(right,top+depth),.006,p,timber=timber)
    for i in range(bays+1):
        x=left+(right-left)*i/bays
        c.oval(x,top+depth,.0023,.0023,p.steel_light if not timber else p.wood_light)


def glazing(c, x, y, w, h, p, *, mullions=2, arched=False):
    """Recessed divided-light window; y is the top of the opening."""
    stone=p.masonry
    if arched:
        c.oval(x,y+w*.5,w*.57,w*.57,stone.shade)
        c.rect(x-w*.57,y+w*.5,x+w*.57,y+h,stone.shade)
        c.oval(x,y+w*.5,w*.46,w*.46,p.glass)
    else:
        c.rect(x-w*.57,y-.003,x+w*.57,y+h,stone.shade)
    c.rect(x-w*.46,y+(w*.5 if arched else .002),x+w*.46,y+h-.004,p.glass)
    # Inset shading and a diagonal reflection strip inside the glass.
    c.rect(x-w*.46,y+h*.65,x+w*.46,y+h-.004,mix(p.glass,p.steel_dark,.20))
    c.poly([(x-w*.42,y+h*.40),(x-w*.15,y+h*.20),(x+w*.40,y+h*.45),(x+w*.40,y+h*.51),(x-w*.18,y+h*.30),(x-w*.42,y+h*.50)],mix(p.glass,p.steel_light,.35))
    for j in range(1,mullions):
        xx=x-w*.46+w*.92*j/mullions
        c.line([(xx,y+(w*.12 if arched else .003)),(xx,y+h-.004)],p.steel_dark,.0018)
    c.line([(x-w*.46,y+h*.57),(x+w*.46,y+h*.57)],p.steel_dark,.0017)
    c.rect(x-w*.63,y+h-.002,x+w*.63,y+h+.003,stone.light)


def cargo_crate(c, x, foot, w, h, p, *, slats=4):
    c.rect(x-w/2,foot-h,x+w/2,foot,p.wood_dark)
    c.rect(x-w/2+.002,foot-h+.002,x+w/2-.002,foot-.002,p.wood)
    for i in range(1,slats):
        xx=x-w/2+w*i/slats
        c.line([(xx,foot-h+.002),(xx,foot-.002)],p.wood_dark,.0015)
    c.line([(x-w/2+.002,foot-h+.004),(x+w/2-.002,foot-h+.004)],p.wood_light,.003)
    c.line([(x-w/2+.003,foot-.003),(x+w/2-.003,foot-h+.003)],p.wood_light,.004)
    c.rect(x-w/2,foot-.004,x+w/2,foot,p.wood_dark)


def warehouse(c, rng, x, foot, w, h, p, *, timber=False, detailed=True):
    """One broad warehouse elevation, with loading apertures and lofts."""
    l,r=x-w/2,x+w/2; top=foot-h; stone=p.masonry
    if timber:
        c.rect(l,top,r,foot,p.wood_dark)
        c.rect(l+.003,top,r-.003,foot,p.wood)
        for i in range(1,max(2,round(w/.012))):
            xx=l+w*i/max(2,round(w/.012))
            c.line([(xx,top),(xx,foot)],p.wood_dark,.0013)
        for xx in (l+.005,x,r-.005):
            beam(c,(xx,top),(xx,foot),.008,p,timber=True)
    else:
        masonry(c,rng,l,top,r,foot,stone,course=.011,block=.026)
        for xx in (l+.005,r-.005):
            c.rect(xx-.004,top,xx+.004,foot,stone.shade)
            c.line([(xx-.002,top),(xx-.002,foot)],stone.light,.0017)
    form='gable' if timber else rng.choice(('hip','gable'))
    rise=w*(.25 if timber else .17)
    roof(c,l,top,w,rise,stone,form=form)
    # Roof ridge cap and eave gutter stay attached to the same silhouette.
    ridge=w*.22 if form=='hip' else w*.5
    c.line([(l+ridge,top-rise),(r-ridge,top-rise)],stone.light,.003)
    c.rect(l-.004,top+.001,r+.004,top+.005,stone.shade)
    if detailed:
        for xx in (l+.010,r-.010):
            c.line([(xx,top+.006),(xx,foot-.007)],mix(p.steel_dark,stone.shade,.4),.003)
            c.line([(xx-.001,top+.009),(xx-.001,foot-.010)],p.steel_light,.001)
    if detailed:
        # Wide paired loading shutters with attached lintels, not a portal.
        for f in (.28,.72):
            cx=l+w*f; hw=w*.145; y=foot-h*.44
            c.rect(cx-hw-.003,y-.004,cx+hw+.003,foot,stone.shade)
            c.rect(cx-hw,y,cx+hw,foot-.004,p.wood_dark)
            c.rect(cx-hw+.002,y+.002,cx+hw-.002,foot-.004,p.wood)
            for j in range(1,5):
                xx=cx-hw+2*hw*j/5
                c.line([(xx,y+.003),(xx,foot-.004)],p.wood_dark,.0015)
            c.line([(cx-hw+.002,y+.003),(cx+hw-.002,foot-.006)],p.wood_light,.003)
            c.line([(cx, y),(cx,foot-.003)],p.wood_dark,.002)
            glazing(c,cx,top+h*.12,w*.18,h*.22,p,arched=not timber)
        c.rect(l,foot-.005,r,foot,stone.shade)
    else:
        for f in (.20,.50,.80):glazing(c,l+w*f,top+h*.20,w*.13,h*.32,p,arched=not timber)
        # A recessed lower door with lintel and wood grain rather than a flat hole.
        c.rect(x-w*.16,foot-h*.32,x+w*.16,foot,stone.aperture)
        c.rect(x-w*.145,foot-h*.30,x+w*.145,foot-.003,p.wood)
        c.rect(x-w*.17,foot-h*.34,x+w*.17,foot-h*.30,stone.light)
        for j in range(1,5):
            xx=x-w*.145+j*w*.29/5
            c.line([(xx,foot-h*.30),(xx,foot-.004)],p.wood_dark,.0016)


def chimney(c,x,foot,w,h,p):
    top=foot-h; stone=p.masonry
    c.poly([(x-w*.5,foot),(x+w*.5,foot),(x+w*.34,top),(x-w*.34,top)],stone.shade)
    c.poly([(x-w*.5,foot),(x-w*.07,foot),(x-w*.06,top),(x-w*.34,top)],stone.body)
    for k in range(1,9):
        y=top+h*k/9; hw=w*(.34+.16*k/9)
        c.line([(x-hw,y),(x+hw,y)],stone.mortar,.0012)
    c.rect(x-w*.44,top-.008,x+w*.44,top+.004,stone.shade)
    c.rect(x-w*.48,top-.009,x+w*.48,top-.005,stone.light)


def sawtooth(c,rng,left,right,eave,foot,p,*,bays=4,rise=.045):
    """North-light roof and repeated brick factory window bays."""
    stone=p.masonry; span=(right-left)/bays
    masonry(c,rng,left,eave,right,foot,stone,course=.012,block=.029)
    for i in range(bays):
        l=left+i*span; r=l+span; peak=r-span*.26
        c.poly([(l,eave),(peak,eave-rise),(r,eave),(r,eave+.004),(l,eave+.004)],stone.roof)
        c.poly([(peak,eave-rise),(r,eave),(peak,eave)],p.glass)
        c.line([(peak,eave-rise),(r,eave)],p.steel_dark,.0035)
        c.line([(peak,eave-rise),(l,eave)],p.steel_light,.0022)
        c.line([(peak,eave-rise),(peak,eave)],p.steel_dark,.0022)
        c.line([(peak+.005,eave-rise*.72),(peak+.005,eave)],p.steel_light,.0018)
        cx=(l+r)/2
        glazing(c,cx,eave+.027,span*.57,(foot-eave)*.57,p,mullions=3,arched=True)
        c.rect(l+.002,eave+.008,l+.010,foot,stone.shade)
        c.line([(l+.003,eave+.008),(l+.003,foot)],stone.light,.0018)
    c.rect(left,foot-.006,right,foot,stone.shade)
    c.rect(left,eave,right,eave+.007,stone.light)


def tank(c, x, foot, w, h, p, *, hopper=False):
    """Riveted cylindrical vessel in elevation; cone and struts optional."""
    l,r=x-w/2,x+w/2; top=foot-h
    bottom=foot-h*.20 if hopper else foot
    c.rect(l,top,r,bottom,p.steel)
    c.rect(l,top,l+w*.19,bottom,p.steel_light)
    c.rect(r-w*.19,top,r,bottom,p.steel_dark)
    c.poly([(l,top),(x,top-w*.24),(r,top)],p.steel_light)
    c.line([(l,top),(x,top-w*.24),(r,top)],p.steel_dark,.003)
    for f in (.08,.28,.50,.72,.92):
        y=top+(bottom-top)*f
        c.rect(l,y-.002,r,y+.002,p.steel_dark)
        c.line([(l,y-.002),(r,y-.002)],p.steel_light,.0013)
        for j in range(1,7):c.oval(l+w*j/7,y+.005,.0015,.0015,p.steel_dark)
    if hopper:
        c.poly([(l,bottom),(r,bottom),(x+w*.09,foot-h*.07),(x-w*.09,foot-h*.07)],p.steel_dark)
        c.poly([(l,bottom),(x+w*.12,bottom),(x+w*.06,foot-h*.07),(x-w*.09,foot-h*.07)],p.steel)
        for xx in (l+.009,r-.009):beam(c,(xx,bottom),(xx,foot),.009,p)
        beam(c,(l+.009,foot),(r-.009,bottom),.004,p)
        beam(c,(r-.009,foot),(l+.009,bottom),.004,p)
    c.rect(x-w*.14,top-w*.24-.008,x+w*.14,top-w*.24,p.steel_dark)


def waterwheel(c, x, y, radius, p, *, paddles=12):
    """Exposed timber rim, spokes, paddles and hub. Real alpha gaps."""
    for i in range(paddles):
        t=i*math.tau/paddles; dx,dy=math.cos(t),math.sin(t)
        beam(c,(x,y),(x+radius*.92*dx,y+radius*.92*dy),radius*.12,p,timber=True)
        a=radius*.15; b=radius*.12
        c.poly([(x+(radius-a)*dx-b*dy,y+(radius-a)*dy+b*dx),(x+(radius+a*.25)*dx-b*dy,y+(radius+a*.25)*dy+b*dx),(x+(radius+a*.25)*dx+b*dy,y+(radius+a*.25)*dy-b*dx),(x+(radius-a)*dx+b*dy,y+(radius-a)*dy-b*dx)],p.wood_light)
    for frac in (.64,.93):
        pts=[(x+radius*frac*math.cos(i*math.tau/64),y+radius*frac*math.sin(i*math.tau/64)) for i in range(65)]
        c.line(pts,p.wood_dark,radius*.15)
        c.line(pts,p.wood,radius*.085)
    c.oval(x,y,radius*.16,radius*.16,p.steel_dark)
    c.oval(x,y,radius*.10,radius*.10,p.steel_light)


def quay(art: Art,p: IndustrialStyle,*,wood=False,posts=11) -> np.ndarray:
    """Continuous quay or pile-supported timber deck, with clear water below."""
    c=SceneryCanvas(art);rng=art.rand('quay masonry')
    y=.555;foot=.742;stone=p.masonry
    if wood:
        for i in range(1,posts):
            x=i/posts
            beam(c,(x,y+.018),(x,foot+rng.uniform(-.015,.025)),.020,p,timber=True)
            if i%2==1 and i+1<posts:
                beam(c,(x,y+.048),((i+1)/posts,foot-.025),.010,p,timber=True)
                beam(c,(x,foot-.024),((i+1)/posts,y+.048),.009,p,timber=True)
        # Continuous, boundary-identical timber sill and top cap.
        c.rail(y,.030,p.wood,p.wood_light,p.wood_dark)
        c.rail(y+.024,.011,p.wood_dark,p.wood_light,p.wood_dark)
        for i in range(1,24):
            x=i/24;c.line([(x,y+.003),(x,y+.024)],p.wood_dark,.0017)
            c.oval(x+.006,y+.018,.0014,.0014,p.steel_dark)
        for x in (.12,.40,.68,.88):
            c.rect(x-.009,y-.028,x+.009,y+.056,p.wood_dark)
            c.rect(x-.006,y-.028,x+.004,y+.053,p.wood)
            c.rect(x-.010,y-.031,x+.010,y-.025,p.wood_light)
    else:
        masonry(c,rng,0,y,1,foot,stone,course=.029,block=.075,irregular=True)
        c.rail(y-.014,.015,stone.body,stone.light,stone.shade)
        c.rail(foot-.019,.019,mix(stone.body,p.glass,.37),mix(stone.light,p.glass,.52),stone.shade)
        for x in (.10,.31,.55,.78,.92):
            c.rect(x-.009,y-.025,x+.009,y+.015,p.steel_dark)
            c.oval(x,y-.025,.017,.005,p.steel_dark)
            c.oval(x,y-.027,.013,.003,p.steel_light)
            c.oval(x,y+.058,.012,.014,p.steel_dark)
            c.oval(x,y+.058,.007,.009,stone.shade)
        for x in (.17,.44,.70,.85):
            c.rect(x-.012,y+.015,x+.012,foot-.02,p.wood_dark)
            c.rect(x-.007,y+.015,x+.003,foot-.02,p.wood)
    return finish(art,c,'quay surface')


def foundation(c, foot, p, *, ground=True):
    """Shared horizontal foot and optional solid foundation below it."""
    stone=p.masonry
    if ground:
        c.rect(0,foot,1,1,mix(stone.shade,stone.body,.52))
        c.rect(0,foot+.026,1,1,mix(stone.shade,stone.body,.30))
        c.rail(foot+.044,.006,stone.shade,stone.body,stone.shade)
    c.rail(foot-.003,.012,stone.shade,stone.body,stone.shade)


def warehouse_district(art: Art,p: IndustrialStyle,*,timber=False,distant=False,ground=True) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('warehouse arrangement');stone=p.masonry
    foot=.66 if distant else .64
    if distant:
        for x,w,h in ((.15,.18,.16),(.36,.16,.12),(.59,.23,.14),(.85,.19,.19)):
            warehouse(c,rng,x,foot-.052,w,h,p,timber=timber,detailed=False)
    positions=((.15,.205,.125),(.40,.20,.17),(.66,.225,.145),(.88,.15,.11)) if distant else ((.17,.25,.20),(.48,.30,.245),(.81,.26,.18))
    for x,w,h in positions:
        warehouse(c,rng,x,foot,w,h,p,timber=timber,detailed=not distant)
    foundation(c,foot,p,ground=ground)
    if not distant:
        for x,w,h in ((.09,.035,.033),(.125,.028,.022),(.65,.044,.042),(.90,.034,.028)):
            cargo_crate(c,x,foot+.012,w,h,p)
    return finish(art,c,'warehouse district')


def mill_town(art: Art,p: IndustrialStyle) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('mill town');stone=p.masonry
    foot=.65
    for x,y,w,h in ((.17,.55,.035,.23),(.48,.59,.042,.28),(.77,.56,.029,.21)):
        chimney(c,x,y,w,h,p)
    for x,w,h in ((.13,.19,.15),(.37,.22,.18),(.63,.24,.13),(.86,.18,.17)):
        l=x-w/2;r=x+w/2;top=foot-h
        masonry(c,rng,l,top,r,foot,stone,course=.014,block=.028)
        roof(c,l,top,w,.031,stone,form='hip')
        for xx in (l+w*.20,x,r-w*.20):
            for y in (top+h*.15,top+h*.53):glazing(c,xx,y,w*.15,h*.27,p,arched=True)
        c.rect(l,foot-.006,r,foot,stone.shade)
    foundation(c,foot,p)
    return finish(art,c,'brick mill town')


def factory_row(art: Art,p: IndustrialStyle,*,distant=False) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('north light factory');stone=p.masonry
    if distant:
        for x,w,h in ((.16,.031,.20),(.55,.045,.26),(.82,.027,.16)):
            chimney(c,x,.59,w,h,p)
        sawtooth(c,rng,.045,.48,.535,.655,p,bays=5,rise=.035)
        sawtooth(c,rng,.52,.96,.505,.655,p,bays=4,rise=.047)
        foundation(c,.65,p)
    else:
        sawtooth(c,rng,.042,.958,.435,.665,p,bays=6,rise=.060)
        foundation(c,.665,p)
        for x in (.105,.42,.73,.91):
            c.rect(x-.016,.645,x+.016,.674,p.steel_dark)
            c.rect(x-.012,.648,x+.011,.667,p.steel)
    return finish(art,c,'factory facade')


def silo_yard(art: Art,p: IndustrialStyle,*,hopper=True) -> np.ndarray:
    c=SceneryCanvas(art);stone=p.masonry
    foot=.65
    # Elevated transfer gallery supported on its own columns, connected to
    # each vessel through a short chute terminating at the tank crown.
    top=.324; depth=.029
    for x in (.077,.44,.918):
        beam(c,(x,top+depth),(x,foot),.010,p)
        c.rect(x-.013,foot-.006,x+.013,foot,stone.shade)
    truss(c,.065,.935,top,depth,p,bays=10)
    for x,w,h in ((.15,.15,.24),(.33,.15,.28),(.57,.20,.25),(.81,.18,.30)):
        tank(c,x,foot,w,h,p,hopper=hopper)
        crown=foot-h-w*.24-.008
        if crown>top+depth:
            beam(c,(x,top+depth),(x,crown),.015,p)
    foundation(c,foot,p)
    return finish(art,c,'bulk materials')


def watermill_bank(art: Art,p: IndustrialStyle,*,wheels=1) -> np.ndarray:
    c=SceneryCanvas(art);rng=art.rand('watermill bank');stone=p.masonry
    foot=.612
    for i in range(wheels):
        span=1/wheels; x=(i+.5)*span; w=min(.30,span*.49); wx=x+w*.44
        bx=x-w*.25; h=.19+.025*(i%2)
        radius=min(.085,span*.185)
        cy=foot-.044
        # Local race and stone sill under the wheel. The water is deliberately
        # confined to this assembly, so the far slot can be any landscape.
        left=wx-radius-.017;right=wx+radius+.017
        c.rect(left,cy+radius-.006,right,foot+.067,mix(p.glass,p.steel_dark,.30))
        c.line([(left,cy+radius-.006),(right,cy+radius-.006)],p.steel_light,.0024)
        c.rect(left,foot+.067,right,foot+.082,stone.shade)
        c.rect(left,foot+.065,right,foot+.071,stone.light)
        # Stone abutments at the foundation, then mill and headrace.
        masonry(c,rng,bx-w*.5,foot-.015,bx+w*.50,foot+.067,stone,course=.019,block=.045)
        warehouse(c,rng,bx,foot,w,h,p,timber=False,detailed=False)
        # Axle is supported by mill wall and a separate masonry bearing.
        c.rect(wx-.008,cy,wx+.018,foot+.067,stone.shade)
        beam(c,(bx+w*.28,cy),(wx,cy),.018,p)
        waterwheel(c,wx,cy,radius,p)
        # Trough and a short falling sheet of water, attached to the mill.
        beam(c,(bx+w*.30,cy-radius-.027),(wx+radius*.39,cy-radius-.027),.017,p,timber=True)
        water=mix(p.glass,p.steel_light,.35)
        c.rect(bx+w*.30,cy-radius-.034,wx+radius*.39,cy-radius-.027,water)
        c.poly([(wx+radius*.32,cy-radius-.027),(wx+radius*.39,cy-radius-.027),(wx+radius*.32,cy-radius+.022),(wx+radius*.22,cy-radius+.034)],water)
        for j in range(3):
            xx=wx-radius*.34+j*radius*.24
            c.line([(xx-.022,cy+radius+.010+j*.008),(xx+.026,cy+radius+.010+j*.008)],water,.0022)
    return finish(art,c,'mill and wheel')


def loading_gantry(art: Art,p: IndustrialStyle,*,timber=False,bays=2,ground=True) -> np.ndarray:
    c=SceneryCanvas(art);stone=p.masonry
    for i in range(bays):
        span=1/bays; left=i*span+.039; right=(i+1)*span-.039; foot=.655; top=.352+.022*(i%2)
        truss(c,left-.018,right+.018,top,.043,p,bays=5,timber=timber)
        for x in (left,right):
            beam(c,(x,top+.034),(x,foot),.019,p,timber=timber)
            beam(c,(x,top+.14),(x+(.085 if x==left else -.085),top+.043),.009,p,timber=timber)
            c.rect(x-.022,foot-.01,x+.022,foot,stone.shade)
            c.rect(x-.019,foot-.013,x+.019,foot-.009,stone.light)
        x=left+(right-left)*(.59 if i%2==0 else .42)
        c.rect(x-.025,top+.032,x+.025,top+.066,p.steel_dark)
        c.rect(x-.020,top+.037,x+.020,top+.058,p.accent)
        for xx in (x-.014,x+.014):c.oval(xx,top+.034,.006,.006,p.steel_light)
        load_y=.558-.025*(i%2)
        for xx in (x-.006,x+.006):c.line([(xx,top+.067),(xx,load_y-.026)],p.steel_dark,.0024)
        c.line([(x-.006,load_y-.026),(x,load_y-.016),(x+.007,load_y-.023)],p.steel_dark,.004)
        c.line([(x,load_y-.016),(x-.034,load_y+.003)],p.steel_dark,.0022)
        c.line([(x,load_y-.016),(x+.034,load_y+.003)],p.steel_dark,.0022)
        cargo_crate(c,x,load_y+.046,.074,.043,p)
    foundation(c,.655,p,ground=ground)
    return finish(art,c,'cargo gantry')


def freight_shelter(art: Art,p: IndustrialStyle,*,timber=True,ground=True) -> np.ndarray:
    c=SceneryCanvas(art);stone=p.masonry
    for i,(left,right) in enumerate(((.035,.46),(.54,.965))):
        y=.415+i*.024;foot=.65;x=(left+right)/2
        c.poly([(left-.008,y+.035),(x,y-.036),(right+.008,y+.035)],stone.roof)
        c.line([(left-.008,y+.035),(x,y-.036),(right+.008,y+.035)],stone.light,.003)
        for j in range(1,5):
            q=j/5;c.line([(left+(x-left)*q,y+.035-.071*q),(right-(right-x)*q,y+.035-.071*q)],mix(stone.roof,stone.shade,.40),.0018)
        c.rect(left-.008,y+.032,right+.008,y+.038,stone.shade)
        truss(c,left,right,y+.03,.024,p,bays=5,timber=timber)
        for xx in (left+.013,x,right-.013):
            beam(c,(xx,y+.052),(xx,foot),.014,p,timber=timber)
            c.rect(xx-.013,foot-.012,xx+.013,foot,stone.shade)
        for xx,w,h in ((left+.059,.064,.051),(left+.125,.055,.062),(right-.063,.078,.055)):
            cargo_crate(c,xx,foot,w,h,p)
        cargo_crate(c,left+.125,foot-.062,.044,.041,p)
        # Open loading bays, no opaque fill between posts.
    foundation(c,.65,p,ground=ground)
    return finish(art,c,'open freight shelter')


def pump_gallery(art: Art,p: IndustrialStyle,*,count=3) -> np.ndarray:
    c=SceneryCanvas(art);stone=p.masonry
    # Common headers, couplings and branches, all attached to equipment.
    c.rail(.398,.024,p.steel,p.steel_light,p.steel_dark)
    c.rail(.628,.019,p.steel_dark,p.steel_light,p.steel_dark)
    for i in range(count):
        x=(i+.5)/count; cy=.542; rr=min(.064,.20/count)
        beam(c,(x-.048,.420),(x-.048,cy),.026,p)
        discharge=x-.021+rr*.54
        beam(c,(discharge,cy+rr*.43),(discharge,.632),.025,p)
        c.rect(x-.069,.444,x-.027,.456,p.steel_dark)
        c.rect(discharge-.020,.602,discharge+.020,.614,p.steel_dark)
        # Pump casing with central hub, flange bolts and curved discharge.
        c.oval(x-.021,cy,rr,rr,p.steel_dark)
        c.oval(x-.021,cy,rr*.90,rr*.90,p.steel)
        c.oval(x-.021,cy,rr*.76,rr*.76,mix(p.steel,p.steel_light,.23))
        c.oval(x-.021,cy,rr*.26,rr*.26,p.steel_dark)
        c.oval(x-.021,cy,rr*.17,rr*.17,p.accent)
        for j in range(10):
            t=j*math.tau/10
            c.oval(x-.021+rr*.81*math.cos(t),cy+rr*.81*math.sin(t),.003,.003,p.steel_dark)
        # Coupling on the motor side, with no fluid connection to the motor.
        beam(c,(x+.024,cy),(x+.059,cy),.019,p)
        c.rect(x+.038,cy-.021,x+.048,cy+.021,p.steel_dark)
        # Electric drive housing, cooling fins, and base plate.
        c.rect(x+.050,cy-.038,x+.115,cy+.038,p.steel_dark)
        c.rect(x+.054,cy-.033,x+.111,cy+.033,p.steel)
        for j in range(5):
            yy=cy-.024+j*.012
            c.rect(x+.056,yy,x+.110,yy+.004,p.steel_dark)
            c.line([(x+.056,yy),(x+.110,yy)],p.steel_light,.0015)
        c.oval(x+.111,cy,.012,.035,p.steel_dark)
        beam(c,(x-.021,cy+rr),(x-.021,.624),.014,p)
        for xx in (x+.063,x+.102):
            c.rect(xx-.006,cy+.038,xx+.006,.615,p.steel_dark)
        c.rect(x-.102,.617,x+.124,.629,stone.shade)
        c.rect(x-.102,.615,x+.124,.620,stone.light)
        c.oval(x-.048,.464,.017,.017,p.steel_dark)
        c.oval(x-.048,.464,.012,.012,stone.light)
        c.line([(x-.048,.464),(x-.042,.456)],p.steel_dark,.0018)
    return finish(art,c,'pump gallery')
