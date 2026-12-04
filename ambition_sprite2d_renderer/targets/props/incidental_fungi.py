"""Small fungal scenery: anatomy and constituent pieces share one painter."""
from dataclasses import dataclass
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ...core.curves import bezier_path, catmull_rom_path
from ._incidental_prop_art import PropArt, targets


@dataclass(frozen=True)
class Mushroom:
    x: float
    ground: float
    height: float
    radius: float
    lean: float = 0.
    dim: bool = False


@dataclass(frozen=True)
class Palette:
    cap: str
    cap_light: str
    cap_dark: str
    flesh: str
    flesh_light: str
    gills: str
    ink: str
    style: str


RED = Palette('#ad4936','#e47c4c','#74362f','#d3b99a','#f1dbad','#947c67','#483833','wart')
PALE = Palette('#b9b5a9','#e5dbbe','#88877d','#c7bb9e','#e8dcc0','#918878','#514d46','bell')
INKCAP = Palette('#96938d','#d9cfc1','#48404a','#b9b0a2','#e5d9c4','#403a43','#454049','inkcap')
GLOW = Palette('#7763ad','#ae8be0','#473d80','#65a9a6','#b3e5d4','#428985','#354a61','glow')


def mushroom_layers(size, m, p, seed):
    """Paint cap and stem as complete layers with shared attachment point."""
    r=m.radius; x=m.x; y=m.ground-m.height; cx=x+m.lean
    rng=Random(seed)
    # Broad, subtly curved fleshy stalk, with a continuous tapered contour.
    c=Canvas(size)
    foot=r*(.29 if p.style=='wart' else .17)
    neck=r*(.25 if p.style=='wart' else .135)
    stem=bezier_path([(x-foot,m.ground),(x-foot*1.1,m.ground-m.height*.26),
                      (cx-neck*1.3,y+m.height*.34),(cx-neck,y+1),
                      (cx-neck*.75,y-2),(cx+neck*.75,y-2),(cx+neck,y+1),
                      (cx+neck*1.4,y+m.height*.28),(x+foot*.80,m.ground-m.height*.22),
                      (x+foot,m.ground),
                      (x+foot*.6,m.ground+1.1),(x-foot*.6,m.ground+1.1),(x-foot,m.ground)],samples=10)
    c.poly(stem,p.flesh,p.ink,1.2)
    c.line(bezier_path([(cx-neck*.45,y+4),(cx-neck*.52,y+m.height*.38),
                        (x-foot*.46,m.ground-m.height*.21),(x-foot*.44,m.ground-2)],samples=14),p.flesh_light,max(.8,r*.10))
    c.line(bezier_path([(cx+neck*.67,y+4),(cx+neck*.62,y+m.height*.30),
                        (x+foot*.70,m.ground-m.height*.24),(x+foot*.59,m.ground-2)],samples=14),p.gills,.8)
    if p.style=='wart':
        ay=y+m.height*.30; ar=r*.31
        c.poly(catmull_rom_path([(cx-ar*.72,ay-3),(cx+ar*.72,ay-3),(cx+ar,ay+4),
                                (cx+ar*.32,ay+5),(cx-ar*.2,ay+4),(cx-ar*.7,ay+6),(cx-ar,ay+4)],steps=5),p.flesh_light,p.ink,.85)
    stem_layer=c.finish()
    c=Canvas(size)
    depth=r*({'wart':.66,'bell':1.03,'inkcap':1.18,'glow':.52}[p.style])
    ry=r*.28
    # Gills and their fan of radial ridges; the cap itself covers the rear.
    c.oval((cx,y+.25),r,ry,p.gills,p.ink,1.1)
    for i in range(12):
        t=pi*i/11
        gx=cx+r*.91*cos(t);gy=y+ry*.90*sin(t)
        c.line([(cx+(gx-cx)*.16,y+1.2),(cx+(gx-cx)*.63,y+(gy-y)*.76),(gx,gy)],p.flesh,.62)
    # Bell-shaped contour is wider at its rim; inkcaps have a serrated hem.
    if p.style in ('bell','inkcap'):
        upper=[(-1,0),(-.91,-.20),(-.61,-.55),(-.35,-.90),(-.10,-1),(.17,-.96),(.43,-.74),(.66,-.42),(1,0)]
    elif p.style=='glow':
        upper=[(-1,0),(-.87,-.44),(-.47,-.78),(-.18,-1),(.13,-.92),(.39,-.65),(.74,-.65),(.94,-.29),(1,0)]
    else:
        upper=[(-1,0),(-.93,-.40),(-.61,-.82),(-.16,-1),(.28,-.95),(.68,-.69),(.94,-.28),(1,0)]
    if p.style=='inkcap':
        hem=[(1,0),(.83,.12),(.69,.04),(.57,.19),(.41,.07),(.23,.17),(.05,.09),(-.11,.22),(-.3,.07),(-.47,.17),(-.67,.05),(-.83,.13),(-1,0)]
    else:
        hem=[(1,0),(.65,.08),(0,.13),(-.65,.08),(-1,0)]
    def q(u,v):return (cx+u*r,y+v*depth)
    top=catmull_rom_path([q(*a) for a in upper],closed=False,steps=7)
    bottom=catmull_rom_path([q(*a) for a in hem],closed=False,steps=4)
    c.poly(top+bottom[1:],p.cap,p.ink,1.25)
    # A broad cel-highlight follows the top curvature instead of a pasted ellipse.
    highlight=catmull_rom_path([q(-.82,-.24),q(-.58,-.69),q(-.19,-.90),q(.18,-.84),q(.46,-.57),q(.18,-.60),q(-.22,-.64),q(-.57,-.37)],steps=6)
    c.poly(highlight,p.cap_light,None)
    c.line(bottom,p.cap_dark,max(.7,r*.075))
    if p.style=='wart':
        for u,v,k in ((-.53,-.39,.11),(-.30,-.66,.10),(.04,-.80,.12),(.44,-.55,.09),(.69,-.23,.10),(.06,-.34,.14),(-.25,-.14,.09)):
            shape=[]
            for i in range(7):
                a=2*pi*i/7;rr=k*r*rng.uniform(.78,1.15)
                shape.append((cx+u*r+rr*cos(a),y+v*depth+rr*.58*sin(a)))
            c.poly(shape,p.flesh_light,p.cap_dark,.50)
    elif p.style=='inkcap':
        # Overlapping scales, with a dark deliquescent lower rim.
        for row in range(3):
            vv=-.78+row*.23
            for j in range(3+row*2):
                u=(j-(2+row*2)/2)*(.22 if row==2 else .23)
                c.poly([q(u-.09,vv),q(u+.07,vv-.08),q(u+.13,vv+.06),q(u+.025,vv+.20),q(u-.07,vv+.11)],p.cap_light,None)
        c.poly([q(-.91,-.04),q(-.54,-.11),q(-.15,-.05),q(.23,-.09),q(.89,-.01),*reversed(bottom)],p.cap_dark,None)
        for u,drop in ((-.52,.18),(.12,.23),(.65,.15)):
            c.line([q(u,.03),q(u,.03+drop)],p.cap_dark,1.6)
    elif p.style=='bell':
        for u in (-.70,-.42,-.18,.18,.42,.70):
            c.line([q(u*.30,-.83),q(u*.70,-.40),q(u,-.06)],p.cap_light,.72)
    else:
        for u,v,k in ((-.62,-.32,.08),(-.32,-.57,.07),(.09,-.72,.10),(.45,-.38,.08),(.72,-.25,.05)):
            c.oval(q(u,v),max(.9,k*r),max(.6,k*r*.55),p.flesh_light,None)
    # Finish with a fine, light rim. No ambient glow or loose spore particles
    # are baked in: those belong to lighting and destruction presentation.
    if p.style!='inkcap':
        c.line([q(-.82,.035),q(-.40,.09),q(.16,.10),q(.68,.045)],p.cap_light,.75)
    return stem_layer,c.finish()


def cluster(size, mushrooms, palette, seed):
    return tuple(layer for i,m in enumerate(mushrooms)
                 for layer in mushroom_layers(size,m,palette,seed+i))


def puffballs(size, balls, seed):
    layers=[];rng=Random(seed)
    for x,y,r in balls:
        c=Canvas(size)
        outline=[(x+r*cos(a)*rng.uniform(.93,1.03),y+r*sin(a)*rng.uniform(.93,1.02))
                 for a in [i*pi/8 for i in range(16)]]
        c.poly(catmull_rom_path(outline,steps=5),'#c4af8b','#5f5143',1.15)
        c.oval((x-r*.20,y-r*.21),r*.68,r*.65,'#e4d1ae',None)
        c.line([(x+r*.52,y+r*.60),(x+r*.16,y+r*.82),(x-r*.38,y+r*.70)],'#9b8464',1.2)
        for i in range(max(8,int(r*1.5))):
            a=rng.uniform(0,2*pi);d=rng.uniform(.14,.78)*r
            px=x+cos(a)*d;py=y+sin(a)*d
            k=rng.uniform(.65,1.45)
            c.poly([(px-k,py),(px-.3*k,py-k),(px+k,py-.3*k),(px+.6*k,py+k)],rng.choice(('#eadbbb','#b49a79','#d9c5a3')),None)
        if r>14:
            c.poly([(x-3,y-r*.77),(x-1,y-r*.91),(x+2,y-r*.84),(x+4,y-r*.74),(x+1,y-r*.67),(x-1,y-r*.70)],'#88735a','#5f5143',.55)
        layers.append(c.finish())
    return tuple(layers)


def bracket_log(size):
    w,h=size;c=Canvas(size)
    c.poly([(15,h-5),(9,h-12),(22,19),(27,10),(33,14),(38,7),(43,16),(53,12),(49,30),(46,h-5)],'#78604b','#43372f',1.4)
    c.poly([(20,h-7),(27,19),(35,17),(31,h-7)],'#a17a52',None)
    for x in (25,34,43):
        c.line([(x-6,h-9),(x-4,h*.76),(x-2,h*.56),(x-4,h*.41),(x,h*.27)],'#534237',1.3)
        c.line([(x-4,h-10),(x-2,h*.74),(x,h*.56),(x-2,h*.42)],'#bb956c',.9)
    layers=[c.finish()]
    for x,y,r in ((38,25,20),(29,41,24),(49,52,21),(31,63,17)):
        c=Canvas(size)
        # Individual fan-shaped fruiting bodies grow laterally from the wood.
        def contour(scale,dy):
            pts=[(-.82,-.25),(-.52,-.45),(.06,-.48),(.60,-.24),(.94,.04),(1,.28),(.70,.49),(.43,.46),(.18,.61),(-.14,.52),(-.38,.58),(-.72,.40),(-.82,.30)]
            return catmull_rom_path([(x+u*r*scale,y+v*r*.53*scale+dy) for u,v in pts],steps=6)
        c.poly(contour(1.05,2),'#c2a37d','#554434',1.05)
        for sc,col in ((1.,'#e1c391'),(.88,'#ae7046'),(.69,'#8b573c'),(.57,'#c28a58'),(.39,'#976240'),(.23,'#80634a')):
            c.poly(contour(sc,0),col,None)
        c.line([(x-r*.58,y+r*.14),(x-r*.05,y+r*.25),(x+r*.59,y+r*.17)],'#ecd7ab',.9)
        layers.append(c.finish())
    return tuple(layers)


M=Mushroom
SPECS={
 'incidental_fly_agaric': ((100,87),(M(49,80,47,24,4),M(31,81,29,15,-10),M(69,82,22,13,7)),RED),
 'incidental_cave_mushrooms': ((100,84),(M(37,79,38,15,-11),M(53,79,52,17,3),M(65,80,29,13,11),M(49,81,20,10,-3)),PALE),
 'incidental_inkcaps': ((101,99),(M(37,92,44,14,-13),M(51,92,58,20,2),M(66,94,36,14,11),M(47,94,24,10,-6)),INKCAP),
 'incidental_luminous_fungi': ((110,93),(M(54,85,53,29,2),M(36,87,31,17,-13),M(72,88,26,15,10),M(51,89,17,11,1)),GLOW),
}
ART={name:PropArt(size,partial(cluster,size,mushrooms,palette,520+i),'vegetation',True)
     for i,(name,(size,mushrooms,palette)) in enumerate(SPECS.items())}
ART.update({
 'incidental_puffballs': PropArt((94,66),partial(puffballs,(94,66),((45,30,23),(23,46,14),(72,44,16),(48,52,10)),542),'vegetation',True),
 'incidental_bracket_fungi': PropArt((90,80),partial(bracket_log,(90,80)),'wood',True),
})
TARGETS=targets(ART)
