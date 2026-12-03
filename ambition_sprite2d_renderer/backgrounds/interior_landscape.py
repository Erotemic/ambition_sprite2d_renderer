"""Reusable orthographic interior elevations for single-depth backdrop cards.

Wall, material, window, overhead structure and furniture geometry are independent.
Window cutouts are real alpha; all frames, muntins and sills share one plane.
Furnishings are distant decoration, not gameplay props or collision geometry.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .architectural_landscape import Masonry, arch_curve, column, finish, masonry, opening, voussoirs
from .artkit import Art, RGB, mix

Wall = Literal['plaster', 'wainscot', 'ashlar', 'enamel']
Window = Literal['sash', 'lancet']
Furniture = Literal['books', 'reading', 'residential', 'workshop', 'cabinets', 'waiting']


@dataclass(frozen=True)
class InteriorStyle:
    stone: Masonry
    plaster: RGB
    wood: RGB
    wood_light: RGB
    wood_dark: RGB
    metal: RGB
    metal_light: RGB
    textile: RGB
    paper: RGB
    accent: RGB
    books: tuple[RGB, ...]


def framed_panel(c, l, t, r, b, p: InteriorStyle, *, metal=False, inset=.006):
    """Recessed rectangular panel; face and bevels remain inside its outline."""
    body, light, dark = (p.metal, p.metal_light, p.stone.shade) if metal else (p.wood, p.wood_light, p.wood_dark)
    d=min(inset,(r-l)*.18,(b-t)*.18)
    c.rect(l,t,r,b,dark)
    c.rect(l+d*.35,t+d*.35,r-d*.35,b-d*.35,body)
    c.poly([(l+d,t+d),(r-d,t+d),(r-d*1.6,t+d*1.7),(l+d*1.7,t+d*1.7)],dark)
    c.poly([(l+d,b-d),(l+d,t+d),(l+d*1.7,t+d*1.7),(l+d*1.7,b-d*1.7)],dark)
    c.poly([(l+d,b-d),(r-d,b-d),(r-d,t+d),(r-d*1.7,t+d*1.7),(r-d*1.7,b-d*1.7),(l+d*1.7,b-d*1.7)],light)


def wall_surface(c, rng, p: InteriorStyle, *, kind: Wall, bays=6):
    """Continuous wall with matched tile shoulders and an unobtrusive dado."""
    if kind=='ashlar':
        masonry(c,rng,0,0,1,1,p.stone,course=.047,block=.103,irregular=True)
        c.rail(.265,.014,p.stone.body,p.stone.light,p.stone.shade)
        c.rail(.681,.025,p.stone.shade,p.stone.body,p.stone.mortar)
    elif kind=='enamel':
        c.rect(0,0,1,1,p.plaster)
        for i in range(bays):
            l=i/bays; r=(i+1)/bays
            # Panel seams lie within the bay, so there is no exposed edge joint.
            c.rect(l+.009,.285,r-.009,.655,p.stone.shade)
            c.rect(l+.012,.289,r-.012,.651,p.metal)
            c.line([(l+.014,.649),(l+.014,.291),(r-.014,.291)],p.metal_light,.002)
            for x in (l+.019,r-.019):
                for y in (.301,.639):
                    c.oval(x,y,.0021,.0021,p.stone.shade)
                    c.line([(x-.001,y),(x+.001,y)],p.metal_light,.001)
        c.rail(.25,.023,p.metal,p.metal_light,p.stone.shade)
        c.rail(.673,.018,p.stone.shade,p.metal_light,p.stone.mortar)
        c.rect(0,.691,1,1,p.stone.shade)
    else:
        c.rect(0,0,1,1,p.plaster)
        c.rail(.267,.012,mix(p.plaster,p.stone.shade,.25),p.stone.light,p.stone.shade)
        if kind=='wainscot':
            c.rect(0,.505,1,1,p.wood)
            c.rail(.492,.016,p.wood,p.wood_light,p.wood_dark)
            for i in range(bays):
                l=i/bays; r=(i+1)/bays
                framed_panel(c,l+.012,.52,r-.012,.665,p)
            c.rail(.673,.019,p.wood_dark,p.wood_light,p.wood_dark)
        else:
            c.rect(0,.660,1,1,mix(p.plaster,p.stone.shade,.26))
            c.rail(.650,.012,p.wood,p.wood_light,p.wood_dark)
            # Restrained plaster discoloration, deliberately not a repeating emblem.
            for i in range(9):
                x=rng.uniform(.045,.955); y=rng.uniform(.30,.61)
                c.line([(x-.012,y+.003),(x,y),(x+.017,y+.005)],mix(p.plaster,p.stone.shade,.14),.0012)


def wall(art: Art,p: InteriorStyle,*,kind: Wall,bays=6)->np.ndarray:
    c=SceneryCanvas(art)
    wall_surface(c,art.rand('wall finish'),p,kind=kind,bays=bays)
    layer=c.layer()
    # Vertical ambient lighting; horizontal edge is continuous. Texture is
    # attenuated at shoulders, rather than cutting through masonry courses.
    light=0.10*np.exp(-((art.v-.43)/.25)**2)
    art.tint(layer,light,p.stone.light)
    edge=4*art.u*(1-art.u)
    art.shade(layer,edge*art.noise('plaster texture',cells=8.,octaves=3),.055)
    art.grain(layer,'interior wall grain',.8)
    return layer


def sash_window(c,x,top,w,h,p: InteriorStyle,*,panes=3,rows=2):
    l,r=x-w/2,x+w/2; b=top+h
    c.rect(l-.009,top-.009,r+.009,b+.009,p.wood_dark)
    c.rect(l-.004,top-.004,r+.004,b+.004,p.wood_light)
    c.rect(l,top,r,b,(0,0,0,0))
    for j in range(1,panes):
        u=l+w*j/panes
        c.rect(u-.002,top,u+.002,b,p.wood_dark)
        c.line([(u-.001,top),(u-.001,b)],p.wood_light,.001)
    for j in range(1,rows):
        y=top+h*j/rows
        c.rect(l,y-.0025,r,y+.0025,p.wood_dark)
        c.line([(l,y-.001),(r,y-.001)],p.wood_light,.0013)
    c.rect(l-.013,b,r+.013,b+.010,p.wood)
    c.line([(l-.013,b+.001),(r+.013,b+.001)],p.wood_light,.003)


def lancet_window(c,x,spring,half,foot,p: InteriorStyle):
    # The same arch curve and voussoir painter used in the outdoor architecture.
    opening(c,x,spring,half+.009,foot+.004,style='pointed',fill=p.stone.shade)
    opening(c,x,spring,half,foot,style='pointed')
    voussoirs(c,x,spring,half,.010,p.stone,style='pointed')
    c.rect(x-half-.010,spring,x-half,foot,p.stone.light)
    c.rect(x+half,spring,x+half+.010,foot,p.stone.shade)
    crown=arch_curve(x,spring,half,style='pointed')[16][1]
    # Tracery is confined to the aperture; it is not a glowing portal rim.
    c.line([(x,crown+.003),(x,foot)],p.stone.shade,.004)
    c.line([(x-.001,crown+.007),(x-.001,foot)],p.stone.light,.0012)
    y=spring-.012
    c.line([(x-half*.65,y),(x,y-half*.35),(x+half*.65,y)],p.stone.shade,.003)
    c.rect(x-half-.013,foot,x+half+.013,foot+.008,p.stone.body)
    c.line([(x-half-.013,foot),(x+half+.013,foot)],p.stone.light,.0025)


def window_wall(art:Art,p:InteriorStyle,*,style:Window,bays=5)->np.ndarray:
    """Wall and opening are one card: no registered seam between depth slots."""
    c=SceneryCanvas(art); rng=art.rand('window wall')
    wall_surface(c,rng,p,kind='ashlar' if style=='lancet' else 'plaster',bays=bays)
    for i in range(bays):
        x=(i+.5)/bays
        if style=='sash':
            sash_window(c,x,.31,.68/bays,.29,p,panes=3,rows=3)
        else:
            lancet_window(c,x,.448,.32/bays,.624,p)
    return finish(art,c,'window frame grain')


def ceiling(art:Art,p:InteriorStyle,*,vaulted=False,bays=4)->np.ndarray:
    """Overhead framework with open space below, not a complete room wall."""
    c=SceneryCanvas(art);rng=art.rand('ceiling joints')
    span=1/bays
    if vaulted:
        # Each curved rib is a masonry cross section in elevation. Adjacent
        # vaults share piers; their interiors remain genuinely open.
        top=.25; spring=.435; half=span*.43
        masonry(c,rng,0,0,1,spring+.012,p.stone,course=.025,block=.065)
        for i in range(bays):
            x=(i+.5)*span
            opening(c,x,spring,half,1.01,style='round')
            voussoirs(c,x,spring,half,.017,p.stone,style='round')
        for i in range(1,bays):
            x=i*span
            column(c,x,spring,.680,.022,p.stone)
        for x in (0,1):
            c.rect(max(0,x-.013),spring,min(1,x+.013),.68,p.stone.body)
        c.rail(top-.007,.009,p.stone.body,p.stone.light,p.stone.shade)
    else:
        # Timber lintels, brackets and shallow braces on one plane.
        c.rect(0,0,1,.305,p.wood_dark)
        for j in range(4):
            y=.12+j*.033
            c.rail(y,.018,p.wood,p.wood_light,p.wood_dark)
        c.rail(.304,.031,p.wood,p.wood_light,p.wood_dark)
        for i in range(bays):
            x=(i+.5)*span
            c.rect(x-.014,.275,x+.014,.478,p.wood_dark)
            c.rect(x-.010,.28,x+.010,.478,p.wood)
            c.line([(x-.010,.28),(x-.010,.478)],p.wood_light,.0025)
            for sign in (-1,1):
                a=(x+sign*.012,.425); b=(x+sign*span*.38,.333)
                c.line([a,b],p.wood_dark,.019)
                c.line([a,b],p.wood,.013)
                c.line([(a[0],a[1]-.005),(b[0],b[1]-.005)],p.wood_light,.002)
                c.oval(a[0],a[1],.003,.003,p.wood_dark)
            for y in (.341,.447):
                c.oval(x,y,.003,.003,p.wood_dark)
                c.oval(x-.001,y-.001,.0012,.0012,p.wood_light)
    return finish(art,c,'ceiling grain')


def bookcase(c,rng,x,foot,w,h,p:InteriorStyle,*,shelves=4):
    l=x-w/2;r=x+w/2;t=foot-h
    c.rect(l,t,r,foot,p.wood_dark)
    c.rect(l+.008,t+.014,r-.008,foot-.018,mix(p.wood_dark,p.stone.aperture,.30))
    pitch=(h-.04)/shelves
    for row in range(shelves):
        bottom=t+.016+(row+1)*pitch
        u=l+.013
        while u<r-.025:
            bw=min(rng.uniform(.005,.015),r-.013-u)
            bh=pitch*rng.uniform(.51,.88); col=rng.choice(p.books)
            c.rect(u,bottom-bh,u+bw,bottom,col)
            c.line([(u+.001,bottom-bh+.002),(u+.001,bottom-.002)],mix(col,p.paper,.26),.001)
            for f in (.12,.80):
                c.rect(u+.001,bottom-bh*f,u+bw-.001,bottom-bh*f+.0014,p.accent)
            if bw>.010:c.rect(u+.002,bottom-bh*.60,u+bw-.002,bottom-bh*.47,mix(col,p.paper,.35))
            u+=bw+.002
        c.rect(l+.006,bottom,r-.006,bottom+.006,p.wood)
        c.line([(l+.006,bottom),(r-.006,bottom)],p.wood_light,.0018)
    for u in (l,r-.008):c.rect(u,t,u+.008,foot,p.wood)
    c.rect(l-.006,t-.006,r+.006,t+.010,p.wood)
    c.line([(l-.006,t-.006),(r+.006,t-.006)],p.wood_light,.002)
    c.rect(l-.004,foot-.015,r+.004,foot,p.wood_dark)
    c.line([(l-.004,foot-.014),(r+.004,foot-.014)],p.wood_light,.002)


def table(c,x,foot,w,h,p:InteriorStyle,*,drawers=False):
    """Side-on apron and legs with open space beneath the work surface."""
    l=x-w/2;r=x+w/2;t=foot-h
    for u in (l+.011,r-.020):
        c.poly([(u,t+.008),(u+.010,t+.008),(u+.008,foot),(u+.001,foot)],p.wood_dark)
        c.line([(u+.002,t+.013),(u+.002,foot-.003)],p.wood_light,.0018)
    c.rect(l+.006,t+.010,r-.006,t+.033,p.wood)
    if drawers:
        for i in range(2):
            a=l+.012+(w-.024)*i/2;b=a+(w-.024)/2-.003
            framed_panel(c,a,t+.014,b,t+.031,p,inset=.003)
            c.oval((a+b)/2,t+.0225,.003,.0018,p.accent)
    c.rect(l-.004,t,r+.004,t+.011,p.wood_dark)
    c.rect(l-.004,t,r+.004,t+.004,p.wood_light)
    return t


def book_stack(c,rng,x,y,w,p:InteriorStyle,*,count=3):
    for i in range(count):
        h=rng.uniform(.007,.012); shift=rng.uniform(-w*.09,w*.09)
        l=x-w/2+shift;r=l+w
        col=rng.choice(p.books);c.rect(l,y-h,r,y,col)
        c.rect(l+.004,y-h+.002,r-.002,y-.002,p.paper)
        c.line([(l+.006,y-h*.5),(r-.004,y-h*.5)],mix(p.paper,p.wood_dark,.24),.001)
        c.rect(l,y-h,l+.005,y,col);y-=h


def cabinet(c,x,foot,w,h,p:InteriorStyle,*,metal=False,drawers=3):
    l=x-w/2;r=x+w/2;t=foot-h
    body, light, dark=(p.metal,p.metal_light,p.stone.shade) if metal else (p.wood,p.wood_light,p.wood_dark)
    c.rect(l,t,r,foot-.008,dark)
    c.rect(l+.003,t+.004,r-.003,foot-.011,body)
    c.line([(l+.003,foot-.013),(l+.003,t+.006),(r-.003,t+.006)],light,.002)
    c.line([(r-.004,t+.008),(r-.004,foot-.013)],dark,.003)
    pitch=(h-.023)/drawers
    for i in range(drawers):
        a=t+.008+i*pitch;b=a+pitch-.003
        framed_panel(c,l+.006,a,r-.006,b,p,metal=metal,inset=.004)
        cy=(a+b)/2
        if metal:
            c.rect(x-.013,cy-.010,x+.013,cy-.002,dark)
            c.rect(x-.010,cy-.008,x+.010,cy-.004,p.paper)
        c.line([(x-.010,cy+.004),(x-.008,cy+.008),(x+.008,cy+.008),(x+.010,cy+.004)],dark,.004)
        c.line([(x-.008,cy+.006),(x+.008,cy+.006)],light,.0016)
    c.rect(l-.003,t-.004,r+.003,t+.003,light)
    for u in (l+.006,r-.014):c.rect(u,foot-.014,u+.008,foot,dark)


def bench(c,x,foot,w,p:InteriorStyle,*,upholstered=False):
    l=x-w/2;r=x+w/2;seat=foot-.046;top=foot-.103
    for u in (l+.014,r-.022):
        c.rect(u,top+.006,u+.007,foot,p.wood_dark)
        c.line([(u+.001,top+.012),(u+.001,foot)],p.wood_light,.0013)
    if upholstered:
        c.rect(l+.005,top,r-.005,seat-.009,p.wood_dark)
        c.rect(l+.008,top+.005,r-.008,seat-.014,p.textile)
        for j in range(1,4):
            u=l+w*j/4
            c.line([(u,top+.006),(u,seat-.015)],mix(p.textile,p.wood_dark,.35),.0014)
            c.line([(u+.002,top+.009),(u+.002,seat-.017)],mix(p.textile,p.paper,.12),.001)
        c.line([(l+.009,top+.006),(r-.009,top+.006)],mix(p.textile,p.paper,.25),.002)
        c.rect(l,seat-.012,r,seat+.002,p.textile)
        c.line([(l+.003,seat-.011),(r-.003,seat-.011)],mix(p.textile,p.paper,.28),.002)
    else:
        for y in (top,top+.020,top+.040):
            c.rect(l,y,r,y+.013,p.wood)
            c.line([(l,y),(r,y)],p.wood_light,.002)
    c.rect(l,seat,r,seat+.011,p.wood_dark)
    c.line([(l,seat),(r,seat)],p.wood_light,.002)
    for u,sign in ((l+.008,1),(r-.008,-1)):
        c.line([(u,seat+.002),(u,seat-.025),(u+sign*.020,seat-.025)],p.wood_dark,.006)
        c.line([(u,seat-.026),(u+sign*.020,seat-.026)],p.wood_light,.002)


def lamp(c,x,y,p:InteriorStyle):
    c.oval(x,y-.004,.012,.003,p.wood_dark)
    c.line([(x,y-.005),(x,y-.050)],p.metal,.003)
    c.poly([(x-.010,y-.060),(x+.010,y-.060),(x+.018,y-.040),(x-.018,y-.040)],p.textile)
    c.line([(x-.016,y-.041),(x+.016,y-.041)],p.paper,.002)


def framed_picture(c,x,y,w,h,p:InteriorStyle,*,variant=0):
    """A small decorative painting with an independently changeable subject."""
    l,r=x-w/2,x+w/2;t,b=y-h/2,y+h/2
    c.rect(l,t,r,b,p.wood_dark)
    c.rect(l+.004,t+.004,r-.004,b-.004,p.wood_light)
    c.rect(l+.009,t+.009,r-.009,b-.009,mix(p.paper,p.plaster,.35))
    if variant%2==0:
        c.poly([(l+.011,b-.011),(x-w*.22,y-h*.04),(x-w*.02,y+h*.18),(x+w*.19,y-h*.23),(r-.011,b-.011)],mix(p.textile,p.stone.shade,.38))
        c.oval(x+w*.18,y-h*.26,.0055,.0055,p.accent)
    else:
        c.rect(l+.011,y+h*.20,r-.011,b-.011,mix(p.wood_light,p.stone.shade,.35))
        c.poly([(x-w*.15,y+h*.20),(x-w*.24,y),(x-w*.16,y-h*.12),(x+w*.16,y-h*.12),(x+w*.24,y),(x+w*.15,y+h*.20)],p.textile)
        for f in (-.14,0,.14):
            c.line([(x,y-h*.10),(x+w*f,y-h*.29)],p.wood_dark,.0016)
            c.oval(x+w*f,y-h*.29,.006,.005,p.accent)


def open_book(c,x,y,w,p:InteriorStyle):
    """Open pages in a shallow side elevation, not a perspective billboard."""
    c.poly([(x-w*.5,y),(x-w*.47,y-.011),(x,y-.006),(x+w*.47,y-.011),(x+w*.5,y)],p.wood_dark)
    c.poly([(x-w*.45,y-.002),(x-w*.43,y-.013),(x,y-.008),(x+w*.43,y-.013),(x+w*.45,y-.002),(x,y-.003)],p.paper)
    c.line([(x,y-.008),(x,y-.002)],p.wood_dark,.0013)
    for f in (.18,.29,.40):
        c.line([(x-w*f,y-.006),(x-w*(f-.08),y-.005)],p.wood_light,.001)
        c.line([(x+w*f,y-.006),(x+w*(f-.08),y-.005)],p.wood_light,.001)


def tool_board(c,x,top,w,p:InteriorStyle,*,variant=0):
    l=x-w*.44;r=x+w*.44;b=top+.092
    c.rect(l,top,r,b,p.wood_dark)
    c.rect(l+.004,top+.004,r-.004,b-.004,p.wood)
    c.line([(l+.004,b-.004),(l+.004,top+.004),(r-.004,top+.004)],p.wood_light,.002)
    for j in range(1,7):
        u=l+(r-l)*j/7
        for k in range(1,5):c.oval(u,top+.010+k*.014,.0012,.0012,p.wood_dark)
    if variant%2==0:
        u=x-w*.26
        c.line([(u,top+.021),(u,top+.071)],p.wood_light,.007)
        c.rect(u-.017,top+.014,u+.013,top+.026,p.metal)
        c.line([(u-.016,top+.014),(u+.013,top+.014)],p.metal_light,.002)
        u=x+w*.17
        c.line([(u,top+.018),(u,top+.069)],p.metal,.005)
        c.oval(u,top+.018,.008,.008,p.metal)
        c.oval(u,top+.018,.004,.004,p.wood)
        for v in (x-w*.06,x+w*.04):
            c.line([(v,top+.034),(v,top+.073)],p.metal_light,.0025)
            c.rect(v-.003,top+.022,v+.003,top+.038,p.wood_light)
    else:
        # Different silhouette: hand saw and pliers rather than another hammer.
        u=x-w*.18; y=top+.032
        c.poly([(u-.022,y-.006),(u+.025,y-.011),(u+.036,y+.029),(u-.020,y+.007)],p.metal_light)
        teeth=[(u-.019+j*.009,y+.007+j*.0035+(j%2)*.003) for j in range(7)]
        c.line(teeth,p.metal,.002)
        c.oval(u-.025,y,.012,.012,p.wood_dark)
        c.oval(u-.026,y,.006,.006,p.wood)
        u=x+w*.28
        c.line([(u-.006,top+.019),(u,top+.038),(u+.010,top+.068)],p.metal,.004)
        c.line([(u+.006,top+.019),(u,top+.038),(u-.010,top+.068)],p.metal_light,.004)
        c.oval(u,top+.038,.003,.003,p.wood_dark)


def furnishings(art:Art,p:InteriorStyle,*,kind:Furniture,count=4)->np.ndarray:
    """Independent furniture ensembles with open gaps and a shared footline.

    Geometry is confined to tile interiors. Counts change placement, not
    material or the implementation of individual pieces.
    """
    c=SceneryCanvas(art); rng=art.rand(('furnishing arrangement',kind));foot=.675
    span=1/count
    for i in range(count):
        x=(i+.5)*span; w=min(span*.78,.235)
        if kind=='books':
            h=.25+rng.uniform(-.023,.023)
            bookcase(c,rng,x,foot,w,h,p,shelves=4+(i%2))
        elif kind=='reading':
            t=table(c,x,foot,w,.113,p,drawers=i%2==0)
            if i%2==0:
                book_stack(c,rng,x-w*.22,t,w*.32,p,count=2+i%3)
                lamp(c,x+w*.27,t,p)
            else:
                open_book(c,x+w*.14,t,w*.51,p)
                lamp(c,x-w*.27,t,p)
        elif kind=='residential':
            if i%2==0:
                h=.118 if i%4==0 else .157
                cabinet(c,x,foot,w*.85,h,p,drawers=2 if i%4==0 else 3)
                framed_picture(c,x,.452,.092 if i%4==0 else .078,.077,p,variant=i//2)
                if i%4==0:
                    lamp(c,x+w*.24,foot-h-.004,p)
                    book_stack(c,rng,x-w*.20,foot-h-.004,w*.36,p,count=2)
            else:
                bench(c,x,foot,w,p,upholstered=True)
        elif kind=='workshop':
            t=table(c,x,foot,w,.132,p,drawers=True)
            # Tools remain attached to their shadowboard; the board and the
            # bench share the same card so the workstation cannot drift apart.
            tool_board(c,x,t-.127,w,p,variant=i)
            if i%2==0:
                c.poly([(x-.017,t-.004),(x-.010,t-.025),(x+.010,t-.025),(x+.017,t-.004)],p.metal)
                c.rect(x-.018,t-.030,x+.018,t-.023,p.metal_light)
                c.line([(x+.016,t-.015),(x+.033,t-.015)],p.metal,.003)
                c.line([(x+.031,t-.024),(x+.031,t-.006)],p.metal_light,.003)
            else:
                # Materials tray and a few small components.
                c.rect(x-w*.24,t-.013,x+w*.22,t,p.wood_dark)
                c.rect(x-w*.22,t-.011,x+w*.20,t-.007,p.wood_light)
                for f in (-.17,-.06,.07):
                    c.oval(x+w*f,t-.015,.008,.006,p.metal)
                    c.oval(x+w*f,t-.015,.003,.002,p.wood_dark)
        elif kind=='cabinets':
            cabinet(c,x,foot,w*.82,.22+(.024 if i%2 else 0),p,metal=True,drawers=4)
        elif kind=='waiting':
            bench(c,x,foot,w,p,upholstered=True)
        else:
            raise ValueError(kind)
    return finish(art,c,('furniture grain',kind))
