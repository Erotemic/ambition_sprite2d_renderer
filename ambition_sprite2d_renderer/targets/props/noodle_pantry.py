"""Pantry staples, preserves, spices, and diverse kitchen containers.

All artwork is procedural. Vessel shape, contents, closures, and decoration
are authored separately so related containers can share a material without
sharing a silhouette. No collision, liquid simulation, or baked floor shadows.
"""
from functools import partial
from math import atan2, cos, pi, sin
from random import Random

from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, curve, cubic, clipped, contour_mask

INK = '#38302e'
GLASS = ('#4c7776', '#90bbb4', '#c8e4d8', '#f4f9e9')
STEEL = ('#424b52', '#87969b', '#cbd3d0', '#f9f7e8')
BRASS = ('#72512e', '#b68742', '#dfb86d', '#fff0ba')
CORK = ('#775239', '#a67950', '#d6ab75', '#f2d6a0')
PAPER = ('#a48a60', '#d0ba8c', '#ecdfbb', '#fff5d9')
WOOD = ('#52372b', '#825337', '#b57c4b', '#e5bc83')
CREAM = ('#aaa08b', '#d0c6af', '#f0ead6', '#fff9e8')
TEAL = ('#2f5959', '#538f87', '#83b8a6', '#c4dfc9')
BLUE = ('#364c6c', '#587b9f', '#8bb1c7', '#d1e7e4')
TERRA = ('#773e2c', '#ae6345', '#d48c62', '#efbb88')
PLUM = ('#583746', '#92576b', '#bb8591', '#e5b7ba')
OLIVE = ('#4e5a2c', '#828c36', '#bdbe54', '#e6d98a')
OIL = ('#77752a', '#b6a536', '#e0c35c', '#fae6a0')
SOY = ('#281d20', '#523125', '#835332', '#be8655')
VINEGAR = ('#a58a57', '#d2bc82', '#ebd9ac', '#fff3d2')
CHILI_OIL = ('#8a3521', '#b94f20', '#e7852f', '#ffcf70')
FISH = ('#644229', '#a6773e', '#cba056', '#e7c78a')
SESAME_OIL = ('#744821', '#ad7834', '#d7a34e', '#f3d082')
KETCHUP = ('#7e2627', '#b43d30', '#dd6247', '#fa9a73')
MUSTARD = ('#82601e', '#b58a25', '#e4bc3d', '#f8e481')
PAPRIKA = ('#783526', '#b7552c', '#dc7840', '#f7b56c')
TURMERIC = ('#946019', '#c88b21', '#efb531', '#ffe083')
CUMIN = ('#776039', '#aa8954', '#cfb17a', '#ead6a1')
SESAME = ('#ad9870', '#d6c6a0', '#eee2c3', '#fff6d9')
PEPPER = ('#302b29', '#56433a', '#80634b', '#b29a74')
FLAKES = ('#632c26', '#963c2a', '#d16337', '#edb564')
GINGER = ('#9a6357', '#cd8c79', '#edb3a0', '#ffdec7')
HONEY = ('#8b4c1e', '#c47a24', '#eaaa42', '#ffe39a')
JAM = ('#532539', '#8c3551', '#c4526b', '#f3a1a2')
MISO = ('#79523b', '#a77750', '#c79b6d', '#eac596')
RICE = ('#b6ae90', '#d8d0b4', '#eee8d4', '#fff9e9')
BAY = ('#465538', '#74824c', '#a4ab68', '#d4d4a1')
CINNAMON = ('#643c2b', '#9c5935', '#cc8751', '#f0bd80')


def arc(x,y,rx,ry,a=0,b=2*pi,n=48):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def paint(c, pts, pal, seed=0, edge=INK, width=1.1, kind='shell'):
    m=surface(c,pts,pal,kind=kind,seed=seed)
    if edge: c.line(pts,edge,width,closed=True)
    return m


def smooth(c, pts, pal, seed=0, edge=INK, width=1.1, kind='shell'):
    return paint(c,curve(pts,closed=True),pal,seed,edge,width,kind)


def oval(c,x,y,rx,ry,pal,seed=0,edge=INK,width=1.0,kind='shell'):
    return paint(c,arc(x,y,rx,ry),pal,seed,edge,width,kind)


def box(c,x0,y0,x1,y1,pal,seed=0,r=3,edge=INK,kind='shell'):
    pts=[]
    for x,y,a in ((x1-r,y1-r,0),(x0+r,y1-r,pi/2),(x0+r,y0+r,pi),(x1-r,y0+r,1.5*pi)):
        pts.extend(arc(x,y,r,r,a,a+pi/2,8))
    return paint(c,pts,pal,seed,edge,1.,kind)


def profile(x, top, bottom, widths):
    """Contour of a vessel: height fraction, half-width. Curves share symmetry."""
    side=[(x+r,top+t*(bottom-top)) for t,r in widths]
    return curve(side+[(2*x-a,b) for a,b in side[::-1]],closed=True)


def detail_layer(c):
    return Canvas(c.size,super_scale=c.s)


def dots(c,mask,bounds,pal,seed,count,radii=(.45,1.1)):
    d=detail_layer(c); rng=Random(seed); x0,y0,x1,y1=bounds
    for _ in range(count):
        x,y=rng.uniform(x0,x1),rng.uniform(y0,y1); r=rng.uniform(*radii)
        d.oval((x,y),r,r*rng.uniform(.45,1),rng.choice(pal),None,angle=rng.uniform(-pi,pi))
    clipped(c,d,mask)


def lid(c,x,y,r,h,pal=STEEL,style='screw'):
    box(c,x-r,y,x+r,y+h,pal,31,2,kind='metal' if pal in (STEEL,BRASS) else 'shell')
    oval(c,x,y+1,r,3.2,pal,32,width=.8,kind='metal' if pal in (STEEL,BRASS) else 'shell')
    c.line(arc(x,y+1,r-2,2.1,pi+.15,2*pi-.15),pal[3],.75)
    if style=='screw':
        for i in range(-int(r)+3,int(r)-2,4):
            c.line([(x+i,y+4),(x+i,y+h-2)],pal[0],.75)
            c.line([(x+i+1,y+4),(x+i+1,y+h-2)],pal[2],.55)
    elif style=='cork':
        for i in range(16):
            xx=x-r+3+(i*7)%(2*int(r)-5); yy=y+4+(i*3)%max(2,int(h)-5)
            c.disk((xx,yy),.5,pal[0],None)
    elif style=='shaker':
        for dx in (-6,0,6): c.oval((x+dx,y),1.25,.8,pal[0],None)


def label(c,x,y,w,h,pal=PAPER,icon='leaf'):
    # Small painted/printed insignia, not tiny illegible lettering.
    box(c,x-w/2,y-h/2,x+w/2,y+h/2,pal,5,3,edge='#756049',kind='paper')
    c.line([(x-w/2+3,y-h/2+3),(x+w/2-3,y-h/2+3)],pal[3],.75)
    dark='#6c583e'
    if icon in ('leaf','olive','herb'):
        c.line([(x-5,y+6),(x+6,y-6)],'#4e7147',1.3)
        for dx,dy,a in ((-3,-1,-.5),(3,1,-.5),(1,-5,.5)):
            c.oval((x+dx,y+dy),4.6,2.1,'#719254','#4e7147',.6,angle=a)
        if icon=='olive': c.oval((x-4,y+4),3.8,3,'#9a9c4a','#535c32',.6)
    elif icon=='chili':
        c.poly(curve([(x-7,y+5),(x-4,y-3),(x+4,y-5),(x+6,y),(x-1,y+5)],closed=True),'#ba4b35','#813b2b',.7)
        c.line([(x+4,y-4),(x+6,y-8)],'#517344',1.4)
    elif icon=='fish':
        c.oval((x-2,y),6,3.7,'#7f999f','#556c77',.7)
        c.poly([(x+3,y),(x+8,y-4),(x+8,y+4)],'#7f999f','#556c77',.7)
        c.disk((x-5,y-.5),.7,dark,None)
    elif icon=='berry':
        for dx,dy in ((-3,-1),(3,-1),(0,4)):
            c.disk((x+dx,y+dy),3.3,'#b34e60','#793647',.5)
        c.line([(x,y-3),(x+3,y-8)],'#62804c',1.2)
    elif icon=='honey':
        for dx,dy in ((-4,0),(4,0),(0,-5),(0,5)):
            c.poly(arc(x+dx,y+dy,3.7,3.7,0,2*pi,6),'#c88c35','#986524',.6)
    elif icon=='tomato':
        c.oval((x,y+1),7,6,'#cf5742','#8e3c32',.7)
        c.poly([(x-5,y-4),(x,y-2),(x+5,y-5),(x+2,y-6),(x,y-8),(x-2,y-5)],'#5b8348',None)
    elif icon=='mustard':
        for dx,dy in ((-3,2),(3,3),(0,-3)):
            c.disk((x+dx,y+dy),2.6,'#c39734','#8c6c27',.5)
    elif icon=='maple':
        c.poly([(x,y-8),(x+3,y-3),(x+7,y-5),(x+5,y),(x+9,y+2),(x+2,y+5),(x,y+9),(x-2,y+5),(x-9,y+2),(x-5,y),(x-7,y-5),(x-3,y-3)],'#ad6034','#7a442c',.65)
    else:
        for dx,dy in ((-4,2),(3,4),(0,-4)):
            c.oval((x+dx,y+dy),2.2,3.4,dark,None,angle=.6)


# Profiles are authored in relative vertical coordinates, with absolute width.
SHAPES={
    'round': ((0,17),(.10,20),(.25,30),(.52,32),(.80,29),(.94,23),(1,20)),
    'square': ((0,21),(.10,25),(.21,29),(.85,29),(.97,25),(1,22)),
    'hex': ((0,20),(.09,23),(.23,31),(.77,31),(.95,23),(1,21)),
    'spice': ((0,21),(.08,23),(.15,25),(.85,25),(.97,22),(1,20)),
    'wide': ((0,30),(.12,33),(.20,35),(.78,35),(.95,31),(1,28)),
    'long': ((0,9),(.13,10),(.23,11),(.35,22),(.48,25),(.91,25),(.98,20),(1,19)),
    'flask': ((0,9),(.18,10),(.29,12),(.45,24),(.66,31),(.88,29),(.96,22),(1,20)),
    'slender': ((0,8),(.18,9),(.32,10),(.46,17),(.56,19),(.95,18),(1,15)),
    'apothecary': ((0,12),(.15,12),(.27,14),(.37,25),(.50,29),(.88,28),(.98,22),(1,20)),
}


def glass_vessel(c,shape,pal,*,top=32,bottom=133,fill=.23,cap='screw',cap_pal=STEEL,texture='liquid',icon=None,seed=0):
    x=76; widths=SHAPES[shape]; maxr=max(r for _,r in widths); contour=profile(x,top,bottom,widths)
    # Tinted glass transmits the background through the unfilled portion.
    shell=detail_layer(c); m=paint(shell,contour,GLASS,seed,edge=None)
    shell.image.putalpha(shell.image.getchannel('A').point(lambda a:round(a*.35)))
    c.image.alpha_composite(shell.image)
    if fill is not None:
        liquid=detail_layer(c); paint(liquid,contour,pal,seed,edge=None,kind='shell')
        level=top+(bottom-top)*fill
        cutoff=detail_layer(c); cutoff.poly([(0,level),(152,level),(152,152),(0,152)],'#ffffff',None)
        clipped(c,liquid,ImageChops.multiply(m,cutoff.image.getchannel('A')))
        # Meniscus and granular/preserved contents are clipped to the actual volume.
        filled=ImageChops.multiply(m,cutoff.image.getchannel('A'))
        d=detail_layer(c); rng=Random(seed)
        rr=next((a[1]+(b[1]-a[1])*(fill-a[0])/(b[0]-a[0]) for a,b in zip(widths,widths[1:]) if a[0]<=fill<=b[0]),maxr)
        d.oval((x,level+.5),rr-1.5,3.4,pal[2],pal[1],.75)
        d.line(arc(x,level+.2,rr-2,2.9,pi+.3,2*pi-.3),pal[3],.8)
        if texture in ('powder','seeds','pepper','flakes','rice'):
            for i in range({'powder':145,'seeds':95,'pepper':65,'flakes':78,'rice':115}[texture]):
                px=rng.uniform(x-maxr,x+maxr); py=rng.uniform(level+3,bottom-3)
                if texture=='pepper':
                    r=rng.uniform(2.4,3.6); d.disk((px,py),r,pal[1],pal[0],.7); d.disk((px-r*.3,py-r*.3),r*.33,pal[2],None)
                elif texture in ('seeds','rice'):
                    r=rng.uniform(1.3,2.7); d.oval((px,py),r,r*.37,rng.choice((pal[1],pal[2],pal[3])),pal[0],.4,angle=rng.uniform(-pi,pi))
                elif texture=='flakes':
                    r=rng.uniform(1.,3.); d.poly([(px-r,py),(px+r,py-r*.7),(px+r*.7,py+r*.8)],rng.choice(pal[1:]),pal[0],.4)
                else: d.disk((px,py),rng.uniform(.45,1.1),rng.choice((pal[0],pal[2],pal[3])),None)
        elif texture=='olives':
            for i in range(19):
                px=rng.uniform(x-maxr+4,x+maxr-4); py=rng.uniform(level+8,bottom-4)
                d.oval((px,py),7,5.5,OLIVE[2],OLIVE[0],.75,angle=rng.uniform(-1,1)); d.oval((px-2,py-2),2.3,1.5,OLIVE[3],None)
                if i%3==0: d.disk((px+3,py),1.8,'#b45c42',OLIVE[0],.5)
        elif texture=='pickles':
            for i in range(12):
                px=rng.uniform(x-maxr+5,x+maxr-5); py=rng.uniform(level+8,bottom-7)
                d.oval((px,py),5.7,13,'#8ba859','#455c36',.8,angle=rng.uniform(-.7,.7))
                for k in range(5): d.disk((px+rng.uniform(-3,3),py+rng.uniform(-8,8)),.7,'#e0dda0',None)
        elif texture=='ginger':
            for i in range(20):
                px=rng.uniform(x-maxr+3,x+maxr-3); py=rng.uniform(level+5,bottom-4)
                d.oval((px,py),rng.uniform(4,10),3.5,GINGER[2],GINGER[0],.65,angle=rng.uniform(-1,1))
        elif texture in ('chili_oil','jam','marinara','paste'):
            for i in range(47):
                px=rng.uniform(x-maxr,x+maxr); py=rng.uniform(level+5,bottom-4)
                d.oval((px,py),rng.uniform(.7,2.5),rng.uniform(.5,1.5),rng.choice((pal[0],pal[2],pal[3])),None,angle=rng.uniform(-pi,pi))
        else:
            for i in range(7):
                px=rng.uniform(x-maxr,x+maxr); py=rng.uniform(level+5,bottom-5)
                d.oval((px,py),1.2,.7,pal[3],None)
        clipped(c,d,filled)
    # Glass facet highlights: opacity is deliberately below 255.
    d=detail_layer(c)
    for a,b,col,w in ((-.77,-.65,(228,250,236,175),2.8),(.72,.84,(190,232,225,125),1.8)):
        pts=[(x+(a+(b-a)*i/(len(widths)-1))*r,top+t*(bottom-top)) for i,(t,r) in enumerate(widths)]
        d.line(curve(pts),col,w)
    d.line(arc(x,bottom-4,widths[-1][1]-1,3.4,.15,pi-.15),(223,246,229,180),1.5)
    clipped(c,d,m)
    c.line(contour,'#416362',1.25,closed=True)
    c.line(arc(x,top+1,widths[0][1]-1,2.4,pi+.2,2*pi-.2),'#d5e8df',1.2)
    if shape in ('hex','square'):
        c.line([(x-maxr*.62,top+(bottom-top)*.24),(x-maxr*.67,bottom-7)],(229,246,231,120),1.)
    if icon: label(c,x,top+(bottom-top)*.68, min(35,maxr*1.55),23,icon=icon)
    r=widths[0][1]+2
    if cap is None:
        # Leave the transparent neck visible through the opening.
        c.line(arc(x,top,r,4.3),'#416362',1.5,closed=True)
        c.line(arc(x,top,r-1.2,3.7),(215,240,226,205),1.3,closed=True)
        c.line(arc(x,top,r-1,3.8,.1,pi-.1),'#d5e8df',1.15)
    else:
        lid(c,x,top-10,r,12,cap_pal,cap)


def squeeze(c,kind):
    pal=KETCHUP if kind=='ketchup' else MUSTARD
    x=76
    pts=curve([(64,25),(88,25),(91,42),(103,55),(104,112),(99,131),(53,131),(48,112),(49,55),(61,42)],closed=True)
    m=paint(c,pts,pal,3,kind='shell')
    c.line(cubic((57,57),(53,75),(54,96),(57,112)),pal[3],2.1)
    c.line(cubic((96,58),(102,82),(98,109),(96,121)),pal[0],1.2)
    box(c,62,22,90,35,CREAM,6,2)
    c.poly([(69,23),(71,10),(81,10),(84,23)],pal[2],INK,.9)
    c.line([(73,12),(78,12)],pal[3],.8)
    label(c,x,88,37,36,icon='tomato' if kind=='ketchup' else 'mustard')


def crock(c,pal=TEAL,*,shape='round',opened=False,contents=None,style='band',seed=0,top=None):
    x=76; top=top if top is not None else (39 if not opened else 46); bottom=134
    widths=SHAPES[shape]; pts=profile(x,top,bottom,widths)
    m=paint(c,pts,pal,seed)
    d=detail_layer(c); maxr=max(r for _,r in widths)
    if style=='band':
        for y in (top+29,bottom-18):
            d.line(arc(x,y,maxr,5,.0,pi),pal[0],3.5)
            d.line(arc(x,y-1,maxr,5,.0,pi),pal[3],1.3)
        for i in range(-2,3):
            px=x+i*10
            d.poly([(px,bottom-42),(px+4,bottom-36),(px,bottom-30),(px-4,bottom-36)],pal[3],None)
    elif style=='floral':
        for i in range(-2,3):
            px=x+i*11; py=86+3*abs(i)
            d.line([(px,py+9),(px,py-9)],pal[0],.8)
            for s in (-1,1): d.oval((px+s*3,py+2),4,1.8,pal[0],None,angle=s*.65)
            for j in range(5): d.disk((px+3*cos(j*2*pi/5),py-8+3*sin(j*2*pi/5)),1.7,pal[0],None)
            d.disk((px,py-8),1.2,BRASS[2],None)
    else:
        for y in range(top+12,bottom-8,7): d.line(arc(x,y,maxr,3,.15,pi-.15),pal[1],.75)
    clipped(c,d,m)
    c.line(cubic((x-maxr*.72,top+14),(x-maxr*.86,top+36),(x-maxr*.8,bottom-22),(x-maxr*.6,bottom-10)),pal[3],1.8)
    r=widths[0][1]+3
    oval(c,x,top,r,7,pal,seed+1)
    if opened:
        oval(c,x,top,r-3,4.7,contents or SOY,seed+2,edge=pal[0])
        if contents==MISO:
            for k in range(7): c.line(arc(x+(k%3-1)*7,top+(k//3-1)*2,4,1.3,.3,pi-.3),MISO[0],.7)
        c.line(arc(x,top,r-1,6,.1,pi-.1),pal[3],1.2)
    else:
        oval(c,x,top-5,r+2,7,pal,seed+3)
        oval(c,x,top-10,r-5,7,pal,seed+4)
        oval(c,x,top-18,6.8,4.8,pal,seed+5)


def miso_tub(c,opened=False):
    x=76; top=62
    pts=curve([(43,62),(109,62),(102,113),(96,126),(56,126),(50,113)],closed=True)
    m=paint(c,pts,CORK,22)
    d=detail_layer(c)
    for k in range(-4,5): d.line([(x+k*7,62),(x+k*5.5,126)],WOOD[1],1.0)
    for y in (76,112):
        d.line(arc(x,y,34,5,0,pi),WOOD[0],4.8)
        d.line(arc(x,y-1,33,5,0,pi),CORK[3],1.0)
    clipped(c,d,m)
    oval(c,x,top,35,10,CORK,23)
    oval(c,x,top,30,7,MISO if opened else WOOD,24)
    if opened:
        for dx,dy in ((-14,-2),(-4,1),(7,-2),(17,1)):
            c.line(arc(x+dx,top+dy,6,2.3,.25,pi-.25),MISO[0],1.0)
        c.line(arc(x,top,33,8,.1,pi-.1),CORK[3],1.1)
    else:
        oval(c,x,top-3,36,9,CORK,25)
        box(c,64,48,88,57,WOOD,26,3)
    label(c,x,94,29,22,icon='seed')


def maple_jug(c):
    x=73
    c.line(curve([(97,48),(119,43),(126,53),(124,79),(111,88),(100,83)]),INK,12)
    c.line(curve([(97,48),(119,43),(126,53),(124,79),(111,88),(100,83)]),CREAM[1],9)
    c.line(curve([(105,47),(120,48),(122,59),(119,77)]),CREAM[3],2)
    pts=curve([(60,30),(86,30),(87,42),(99,53),(106,76),(105,115),(98,130),(50,130),(42,115),(41,76),(48,53),(60,42)],closed=True)
    paint(c,pts,CREAM,19)
    c.line(cubic((50,60),(43,86),(49,113),(53,122)),CREAM[3],2.2)
    lid(c,x,20,15,13,CORK,'cork'); label(c,x,89,44,39,icon='maple')


def mill(c):
    x=76; pts=profile(x,38,136,((0,17),(.12,25),(.28,17),(.45,13),(.63,16),(.84,26),(.96,28),(1,25)))
    m=paint(c,pts,WOOD,2)
    d=detail_layer(c)
    for i in range(9):
        dx=(i-4)*5
        d.line(cubic((x+dx,40),(x+dx*.5-4,74),(x+dx*.5+3,102),(x+dx,132)),WOOD[1] if i%2 else WOOD[2],.8)
    clipped(c,d,m)
    oval(c,x,38,25,15,WOOD,3)
    oval(c,x,28,23,12,WOOD,4)
    lid(c,x,13,4,5,BRASS,'plain')
    for y,r in ((54,17),(119,25),(131,27)):
        c.line(arc(x,y,r,4,.05,pi-.05),WOOD[0],2.4)
        c.line(arc(x,y-1,r,4,.05,pi-.05),WOOD[3],.85)


def tin(c,pal=TEAL,*,tall=False,icon='herb'):
    x=76; top=28 if tall else 57; bottom=134; r=27 if tall else 34
    pts=profile(x,top,bottom,((0,r-1),(.07,r),(.88,r),(.98,r-3),(1,r-4)))
    m=paint(c,pts,pal,15,kind='metal')
    for y in (top+9,bottom-9):
        c.line(arc(x,y,r-1,5,.08,pi-.08),BRASS[1],2.7)
        c.line(arc(x,y-1,r-1,5,.08,pi-.08),BRASS[3],.9)
    oval(c,x,top,r+1,7,BRASS,16,kind='metal')
    oval(c,x,top-1,r-4,4,pal,17,kind='metal')
    label(c,x,(top+bottom)/2,39,30,icon=icon)


def loose_grains(c,kind):
    pal,shape,count={'peppercorns':(PEPPER,'round',31),'sesame_seeds':(SESAME,'seed',145),'cumin_seeds':(CUMIN,'long',105),'white_rice':(RICE,'long',170),'chili_flakes':(FLAKES,'flake',83)}[kind]
    rng=Random(57+count)
    points=[]
    for i in range(count):
        a=rng.uniform(0,2*pi); r=rng.random()**.78
        points.append((76+49*r*cos(a),101+23*r*sin(a)))
    for x,y in sorted(points,key=lambda xy:xy[1]):
        if shape=='round':
            r=rng.uniform(4.3,6.8); c.disk((x,y),r,pal[1],pal[0],.85)
            c.oval((x-r*.28,y-r*.32),r*.45,r*.28,pal[2],None,angle=-.5)
            c.line(arc(x,y,r*.67,r*.60,.45,1.8,8),pal[0],.65)
            c.disk((x+r*.23,y+r*.13),.75,pal[0],None)
        elif shape=='flake':
            r=rng.uniform(3.5,6.2); a=rng.uniform(0,2*pi)
            pts=[(x+r*cos(a+k*2*pi/4)*rng.uniform(.6,1.2),y+r*sin(a+k*2*pi/4)*.6) for k in range(4)]
            c.poly(pts,rng.choice(pal[1:3]),pal[0],.6)
            if rng.random()<.38: c.oval((x,y),1.5,1.,pal[3],None)
        else:
            r=rng.uniform(3.,5.2) if shape=='long' else rng.uniform(2.5,3.8); a=rng.uniform(-pi,pi)
            c.oval((x,y),r,r*(.34 if shape=='long' else .49),rng.choice(pal[1:]),pal[0],.55,angle=a)
            c.line([(x-r*.55*cos(a),y-r*.55*sin(a)),(x+r*.45*cos(a),y+r*.45*sin(a))],pal[3],.65)


def powder(c,pal,seed):
    pts=curve([(21,119),(27,109),(40,100),(49,89),(65,72),(77,64),(90,73),(104,92),(116,105),(130,117),(117,126),(76,132),(42,128)],closed=True)
    m=paint(c,pts,pal,seed,edge=pal[0])
    dots(c,m,(22,64,130,132),(pal[0],pal[2],pal[3]),seed,230,(.45,1.35))
    for i in range(18):
        rng=Random(i+seed); x=rng.uniform(18,134); y=rng.uniform(119,136)
        c.disk((x,y),rng.uniform(.8,1.7),pal[1],None)
    c.line(cubic((49,98),(59,86),(65,78),(76,70)),pal[3],1.1)


def star_anise(c):
    for x,y,rot,scale in ((53,85,.1,1.),(94,112,.35,.86),(99,60,.18,.72)):
        for k in range(8):
            a=rot+k*pi/4; ux,uy=cos(a),sin(a); vx,vy=-uy,ux
            def q(r,t): return x+scale*(r*ux+t*vx),y+scale*(r*uy+t*vy)
            pts=curve([q(4,-2),q(13,-6),q(27,0),q(13,6),q(4,2)],closed=True)
            paint(c,pts,CINNAMON,k,edge=CINNAMON[0],width=.8)
            c.oval(q(14,0),6*scale,2.6*scale,PEPPER[0],CINNAMON[0],.5,angle=a)
            c.oval(q(15,-.5),3.4*scale,1.7*scale,CINNAMON[3],None,angle=a)
        c.disk((x,y),4*scale,CINNAMON[1],CINNAMON[0],.8)


def cinnamon(c):
    for x,y,dx,dy,r in ((33,104,68,-42,8),(43,125,79,-35,8.5),(27,82,65,-32,7)):
        a=(x,y); b=(x+dx,y+dy); length=(dx*dx+dy*dy)**.5; ux,uy=dx/length,dy/length; vx,vy=-uy,ux
        def q(t,s): return x+ux*t+vx*s,y+uy*t+vy*s
        pts=[q(0,-r),q(length,-r),q(length,r),q(0,r)]
        paint(c,pts,CINNAMON,21,edge=CINNAMON[0])
        for j in (-.6,-.15,.4): c.line([q(4,r*j),q(length-2,r*j)],CINNAMON[3] if j<0 else CINNAMON[0],.9)
        c.oval(a,r*.61,r,CINNAMON[1],CINNAMON[0],.9,angle=atan2(dy,dx))
        c.oval(a,r*.42,r*.67,CINNAMON[0],None,angle=atan2(dy,dx))
        c.line([q(-1,-r*.36),q(2,0),q(-1,r*.37)],CINNAMON[3],1.)


def bay_leaves(c):
    for i,(a,b,w) in enumerate((((45,127),(24,48),14),((72,132),(87,29),20),((85,132),(130,64),15))):
        dx,dy=b[0]-a[0],b[1]-a[1]; length=(dx*dx+dy*dy)**.5; ux,uy=dx/length,dy/length
        def q(t,s): return a[0]+dx*t-uy*s,a[1]+dy*t+ux*s
        pts=[q(t/25,w*sin(pi*t/25)**.8) for t in range(26)]+[q(t/25,-w*sin(pi*t/25)**.8) for t in range(25,-1,-1)]
        paint(c,pts,BAY,14+i,edge=BAY[0]); c.line([a,b],BAY[3],1.2)
        for t in (.18,.35,.52,.69,.83):
            for s in (-1,1): c.line([q(t,0),q(min(.97,t+.13),s*w*sin(pi*t)*.76)],BAY[1],.8)


def dried_chilies(c):
    for i,(pts,stem) in enumerate((([(30,57),(45,49),(65,59),(65,82),(45,110),(19,123),(32,105),(39,81)],[(44,53),(40,39),(49,32)]), ([(83,52),(104,47),(119,57),(121,86),(109,112),(86,132),(94,106),(95,78)],[(101,51),(107,38),(103,30)]))):
        c.line(stem,BAY[0],4)
        m=smooth(c,pts,FLAKES,11+i)
        d=detail_layer(c)
        for j in range(6):
            xx=(42 if i==0 else 103)+j*3-7
            d.line(cubic((xx,59),(xx+7,76),(xx-10,99),(xx-17,118)),FLAKES[3] if j%2 else FLAKES[0],1.1)
        clipped(c,d,m)


def miso_paste(c):
    pts=curve([(22,118),(30,108),(45,103),(45,92),(59,84),(64,73),(82,73),(94,87),(111,93),(111,107),(129,117),(116,129),(64,132),(34,129)],closed=True)
    m=paint(c,pts,MISO,81); dots(c,m,(22,73,130,132),(MISO[0],MISO[2]),81,85,(.55,1.6))
    for x,y in ((68,87),(84,91),(49,106),(95,110)):
        c.line(cubic((x-13,y+4),(x-8,y-4),(x+3,y-6),(x+10,y-1)),MISO[3],1.4)
        c.line(cubic((x-10,y+6),(x-3,y+1),(x+4,y+2),(x+10,y+6)),MISO[0],.9)


def sack(c,kind):
    pts=curve([(53,30),(99,30),(94,49),(107,65),(113,111),(106,130),(47,131),(40,111),(44,71),(57,49)],closed=True)
    m=paint(c,pts,CORK,39,kind='cloth'); dots(c,m,(41,33,113,132),(CORK[0],CORK[2],CORK[3]),42,210,(.35,.8))
    oval(c,76,31,25,8,WOOD,40)
    oval(c,76,30,21,5,RICE if kind=='rice' else CREAM,41)
    for k in range(16):
        x=57+(k*11)%38; y=28+(k*3)%5
        c.oval((x,y),1.9,.65,RICE[3],RICE[0],.4,angle=(k%4)*.7)
    c.line(curve([(54,44),(75,48),(98,44)]),WOOD[1],4.5)
    c.line(curve([(54,43),(75,47),(98,43)]),CORK[3],1.0)
    c.line(cubic((53,64),(42,88),(52,112),(58,124)),CORK[0],1.2)
    c.line(cubic((95,65),(107,91),(99,117),(95,124)),CORK[0],1.2)
    label(c,76,92,39,34,icon='seed' if kind=='rice' else 'honey')


def cruet(c):
    # Rounded oil/vinegar service cruet, with separate attached glass handle.
    c.line(curve([(98,69),(120,64),(128,75),(124,95),(105,101),(98,95)]),'#547e7a',8)
    c.line(curve([(98,69),(120,64),(128,75),(124,95),(105,101),(98,95)]),(191,226,217,185),5.8)
    c.line(curve([(107,68),(120,70),(123,79),(118,93)]),(243,255,239,210),1.5)
    glass_vessel(c,'flask',VINEGAR,top=42,bottom=134,fill=.46,cap='cork',cap_pal=CORK,icon=None,seed=82)


def clasp_jar(c):
    glass_vessel(c,'square',OLIVE,top=48,fill=.22,cap_pal=STEEL,cap='plain',texture='pickles',seed=85)
    # Over-center wire bail: dark steel outlines and narrow metal reflections.
    oval(c,76,39,24,6,CREAM,85,edge=INK)
    c.line(curve([(51,43),(45,51),(47,60),(52,64)]),STEEL[0],3.7)
    c.line(curve([(101,43),(107,51),(105,60),(100,64)]),STEEL[0],3.7)
    for pts in ([(51,43),(45,51),(47,60),(52,64)],[(101,43),(107,51),(105,60),(100,64)]):
        c.line(curve(pts),STEEL[2],1.5)
    c.line(curve([(52,47),(61,50),(76,53),(91,50),(100,47)]),STEEL[0],2.6)
    c.line(curve([(52,46),(61,49),(76,52),(91,49),(100,46)]),STEEL[3],1.1)
    c.box((76,53),4.6,6.5,STEEL[1],STEEL[0],.9,r=2)
    c.line([(74,49),(74,56)],STEEL[3],.9)


def cloth_jar(c):
    glass_vessel(c,'round',JAM,top=57,fill=.15,cap_pal=CORK,cap='plain',texture='jam',icon='berry',seed=86)
    # Pleated cloth bonnet gathered around the lip.
    pts=curve([(46,56),(51,42),(59,38),(76,36),(94,38),(103,44),(108,58),(102,64),(94,61),(86,64),(76,61),(67,65),(57,61),(47,64)],closed=True)
    m=paint(c,pts,('#813f43','#b95d59','#e29c8f','#f5d5b4'),86,kind='cloth')
    d=detail_layer(c)
    for i in range(7):
        xx=52+i*8
        d.line(curve([(xx,39),(xx-2,48),(xx+2,59),(xx,65)]),'#f3c2ab',2.8)
    for y in (44,52,60):
        d.line(curve([(44,y),(76,y+1),(109,y)]),'#e6b5a2',2.4)
    clipped(c,d,m)
    c.line(curve([(49,55),(76,58),(103,55)]),WOOD[0],2.9)
    c.line(curve([(49,54),(76,57),(103,54)]),CORK[3],1.1)
    for pts in ([(101,55),(114,49),(118,53),(113,60),(101,55)],[(101,55),(115,62),(118,68),(110,69),(101,55)]):
        c.line(curve(pts),WOOD[0],2.2); c.line(curve(pts),CORK[3],.95)


def handled_earthenware(c):
    # A two-handled storage jar, with each handle attached at shoulder and hip.
    for s in (-1,1):
        pts=curve([(76+s*24,63),(76+s*44,56),(76+s*53,69),(76+s*49,95),(76+s*30,106)])
        c.line(pts,TERRA[0],10); c.line(pts,TERRA[1],7.4)
        c.line([(x-1,y-1) for x,y in pts],TERRA[3],1.6)
    crock(c,TERRA,shape='round',opened=False,style='band',seed=87,top=37)


def make_prop(size,draw,material):
    def layers():
        c=Canvas((152,152),super_scale=3); draw(c); im=c.finish(); bounds=im.getbbox()
        if bounds is None or bounds[0]<=0 or bounds[1]<=0 or bounds[2]>=152 or bounds[3]>=152:
            raise ValueError(f'Empty or clipped pantry art: {draw}: {bounds}')
        im=im.crop(bounds); w,h=size
        factor=min((w-8)/im.width,(h-9)/im.height,1.)
        if factor<1:
            im=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
            im=im.crop(im.getbbox())
        result=Image.new('RGBA',size); result.alpha_composite(im,((w-im.width)//2,h-4-im.height)); return (result,)
    return PropArt(size,layers,material)


def bottle(shape,pal,**kwargs): return partial(glass_vessel,shape=shape,pal=pal,**kwargs)


# Independent scenery targets. Existing curry-house jars, oil/sauce effects,
# generic ceramic vessels, and other food batches retain their original IDs.
ROSTER=(
    ('olive_oil_bottle',(96,144),'glass',bottle('long',OIL,top=23,fill=.34,cap='cork',cap_pal=CORK,icon='olive',seed=1)),
    ('soy_sauce_bottle',(88,144),'glass',bottle('slender',SOY,top=21,fill=.22,cap_pal=KETCHUP,icon='seed',seed=2)),
    ('rice_vinegar_bottle',(96,144),'glass',bottle('apothecary',VINEGAR,top=25,fill=.30,cap_pal=BRASS,icon='seed',seed=3)),
    ('chili_oil_bottle',(100,136),'glass',bottle('flask',CHILI_OIL,top=34,fill=.40,cap='cork',cap_pal=CORK,texture='chili_oil',icon='chili',seed=4)),
    ('fish_sauce_bottle',(88,144),'glass',bottle('slender',FISH,top=21,fill=.25,cap_pal=BRASS,icon='fish',seed=5)),
    ('sesame_oil_bottle',(96,140),'glass',bottle('apothecary',SESAME_OIL,top=30,fill=.31,cap_pal=STEEL,icon='seed',seed=6)),
    ('ketchup_bottle',(96,144),'plastic',partial(squeeze,kind='ketchup')),
    ('mustard_bottle',(96,144),'plastic',partial(squeeze,kind='mustard')),
    ('paprika_jar',(88,112),'glass',bottle('spice',PAPRIKA,top=50,fill=.22,texture='powder',cap_pal=STEEL,seed=7)),
    ('turmeric_jar',(96,120),'glass',bottle('round',TURMERIC,top=45,fill=.21,texture='powder',cap_pal=BRASS,seed=8)),
    ('cumin_jar',(88,124),'glass',bottle('spice',CUMIN,top=38,fill=.22,texture='seeds',cap_pal=CORK,cap='cork',seed=9)),
    ('sesame_jar',(96,112),'glass',bottle('hex',SESAME,top=52,fill=.20,texture='seeds',cap_pal=STEEL,seed=10)),
    ('peppercorn_jar',(96,122),'glass',bottle('square',PEPPER,top=42,fill=.18,texture='pepper',cap_pal=STEEL,seed=11)),
    ('chili_flake_jar',(88,124),'glass',bottle('spice',FLAKES,top=40,fill=.20,texture='flakes',cap_pal=KETCHUP,seed=12)),
    ('pickle_jar',(108,128),'glass',bottle('wide',OLIVE,top=39,fill=.17,texture='pickles',cap_pal=TEAL,seed=13)),
    ('pickled_ginger_jar',(104,108),'glass',bottle('wide',GINGER,top=60,fill=.18,texture='ginger',cap_pal=BRASS,seed=14)),
    ('preserved_olive_jar',(100,128),'glass',bottle('round',VINEGAR,top=39,fill=.18,texture='olives',cap_pal=BRASS,seed=15)),
    ('honey_jar',(104,112),'glass',bottle('hex',HONEY,top=55,fill=.13,cap_pal=BRASS,icon='honey',seed=16)),
    ('berry_jam_jar',(104,108),'glass',bottle('wide',JAM,top=60,fill=.14,cap_pal=KETCHUP,texture='jam',icon='berry',seed=17)),
    ('mayonnaise_jar',(104,116),'glass',bottle('round',CREAM,top=48,fill=.11,cap_pal=BLUE,icon='seed',seed=18)),
    ('miso_tub_closed',(112,108),'wood',miso_tub),
    ('miso_tub_open',(112,108),'wood',partial(miso_tub,opened=True)),
    ('maple_syrup_jug',(112,144),'ceramic',maple_jug),
    ('salt_shaker',(80,108),'glass',bottle('spice',CREAM,top=58,fill=.16,texture='powder',cap='shaker',cap_pal=STEEL,seed=19)),
    ('pepper_mill',(88,144),'wood',mill),
    ('sugar_canister',(108,120),'ceramic',partial(crock,pal=CREAM,shape='wide',style='floral',seed=20)),
    ('spice_tin',(104,100),'metal',partial(tin,pal=PLUM,icon='chili')),
    ('peppercorn_pile',(128,84),'food',partial(loose_grains,kind='peppercorns')),
    ('sesame_seed_pile',(128,84),'food',partial(loose_grains,kind='sesame_seeds')),
    ('cumin_seed_pile',(128,84),'food',partial(loose_grains,kind='cumin_seeds')),
    ('turmeric_powder',(128,100),'food',partial(powder,pal=TURMERIC,seed=24)),
    ('paprika_powder',(128,100),'food',partial(powder,pal=PAPRIKA,seed=25)),
    ('chili_flake_pile',(128,84),'food',partial(loose_grains,kind='chili_flakes')),
    ('star_anise',(128,112),'food',star_anise),
    ('cinnamon_sticks',(128,112),'food',cinnamon),
    ('dried_bay_leaves',(128,128),'food',bay_leaves),
    ('dried_chilies',(128,128),'food',dried_chilies),
    ('miso_paste',(128,96),'food',miso_paste),
    ('white_rice_pile',(128,84),'food',partial(loose_grains,kind='white_rice')),
    ('rice_sack',(108,136),'cloth',partial(sack,kind='rice')),
    ('sugar_sack',(108,136),'cloth',partial(sack,kind='sugar')),
    ('tea_tin',(100,128),'metal',partial(tin,pal=TEAL,tall=True)),
    ('ceramic_crock_terracotta',(112,128),'ceramic',partial(crock,pal=TERRA,shape='wide',style='band',seed=28,top=67)),
    ('ceramic_jar_blue',(100,136),'ceramic',partial(crock,pal=BLUE,shape='apothecary',style='floral',seed=29)),
    ('marinara_jar',(104,124),'glass',bottle('wide',KETCHUP,top=43,fill=.13,cap_pal=TEAL,texture='marinara',icon='tomato',seed=30)),
    ('chili_paste_jar',(104,108),'glass',bottle('hex',FLAKES,top=62,fill=.12,cap_pal=BRASS,texture='paste',icon='chili',seed=31)),
    ('hot_sauce_bottle',(88,144),'glass',bottle('slender',CHILI_OIL,top=22,fill=.24,cap_pal=KETCHUP,icon='chili',seed=32)),
    ('vinegar_cruet',(120,120),'glass',cruet),
    ('empty_glass_jar',(96,120),'glass',bottle('square',CREAM,top=43,fill=None,cap_pal=STEEL,seed=83)),
    ('empty_open_jar',(96,120),'glass',bottle('square',CREAM,top=43,fill=None,cap=None,seed=83)),
    ('clasp_preserve_jar',(112,128),'glass',clasp_jar),
    ('cloth_cover_jam_jar',(112,112),'glass',cloth_jar),
    ('open_ceramic_crock',(112,104),'ceramic',partial(crock,pal=TEAL,shape='wide',opened=True,style='band',seed=88,top=65)),
    ('handled_earthenware_jar',(136,144),'ceramic',handled_earthenware),
)
ART={f'noodle_pantry_{name}':make_prop(size,draw,material) for name,size,material,draw in ROSTER}
TARGETS=targets(ART)
