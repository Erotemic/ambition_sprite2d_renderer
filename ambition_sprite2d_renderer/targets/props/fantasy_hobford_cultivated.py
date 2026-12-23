"""Hobford's cultivated valley: independent frontal fields and farm scenery.

All vegetation and walls are static scenic elevations. Row depth is authored
by the scene, not painted into an image or inferred from the asset's role.
"""
from functools import partial
from math import pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ...backgrounds.fantasy_landscape import _leaf_mass, _limb
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import contour_mask, clipped
from .fantasy_forest_layers import _TreeBrush, _leaf


def farm_bank(c, kind):
    """Low, broad cultivated elevation with a relatively level field crown."""
    w,h=c.size; rng=Random(4131 if kind=='pasture' else 4132)
    def crown(x):
        u=(x-14)/(w-28)
        return 35+7*sin(u*2*pi+.8)+4*sin(u*5*pi)+(h-76)*abs(2*u-1)**8
    xs=[14+(w-28)*i/180 for i in range(181)]
    crest=[(x,crown(x)) for x in xs]
    outline=crest+[(w-14,h-14),(14,h-14)]
    c.poly(outline,'#83975b' if kind=='pasture' else '#8b955c',None)
    d=Canvas(c.size,super_scale=c.s)
    palette=('#94a468','#7b9054','#8c9d62','#788b52') if kind=='pasture' else ('#a49866','#8d9159','#94a168','#81945a')
    for i,col in enumerate(palette):
        line=[(x,y+11+i*30+5*sin(x*.010+i)+3*sin(x*.028+i)) for x,y in crest]
        d.poly(line+[(w-14,h-14),(14,h-14)],col,None)
    for i in range(420):
        x=rng.uniform(23,w-23); y=rng.uniform(min(crown(x)+6,h-22),h-22)
        dx=rng.uniform(2,8)
        d.line([(x,y),(x+dx,y-rng.uniform(0,2.4))],rng.choice(palette),rng.uniform(.7,1.5))
    d.line(crest,'#667f46',7)
    d.line([(x,y+2) for x,y in crest],'#a0ab6b',2.0)
    clipped(c,d,contour_mask(c,outline))


def crop_strip(c, kind):
    """A short crop bed with a continuous root/soil band, never pickup props."""
    w,h=c.size;rng=Random({'barley':4141,'vegetables':4142,'fallow':4143}[kind]);base=h-14
    xs=[16+(w-32)*i/70 for i in range(71)]
    crest=[(x,base-13+2*sin(x*.05)+2*sin(x*.11)) for x in xs]
    c.poly(crest+[(w-16,base),(16,base)],'#776044',None)
    c.line([(x,y+2) for x,y in crest],'#a18a5e',2.5)
    def root(x): return base-10+2*sin(x*.05)+2*sin(x*.11)
    if kind=='barley':
        for i in range(88):
            x=26+(w-52)*(i+rng.uniform(.12,.88))/88;y=root(x)
            height=rng.uniform(24,54)*(1-.18*sin(x*.037))
            lean=rng.uniform(-6,7)
            col=rng.choice(('#b8a45e','#d4bc72','#9e984f','#c3ad61'))
            c.line([(x,y),(x+lean*.55,y-height*.6),(x+lean,y-height)],'#8b914f',1.4)
            for side in (-1,1):
                _leaf(c,(x,y-height*.3),(x+side*rng.uniform(5,12),y-height*.65),1.6,'#87934e','#a5a65a')
            # The ears are little paired awns, integrated with each stem.
            for j in range(4):
                yy=y-height+j*3;xx=x+lean*(1-j*.08)
                c.oval((xx+(-1)**j*1.5,yy),2.0,3.0,col,None,angle=20*(-1)**j)
    elif kind=='vegetables':
        for i in range(13):
            x=28+(w-56)*i/12+rng.uniform(-4,4);y=root(x)
            size=rng.uniform(11,19)
            for j in range(8):
                a=2*pi*j/8+rng.uniform(-.3,.3)
                _leaf(c,(x,y),(x+sin(a)*size,y-abs(sin(a+1.1))*size*.8-4),size*.21,rng.choice(('#4e7540','#5e8746','#779851')),rng.choice(('#9bab65','#8aa260')))
            c.oval((x,y-8),size*.44,size*.36,'#78964f',None)
    else:
        for i in range(53):
            x=rng.uniform(23,w-23);y=root(x)
            c.line([(x,y),(x+rng.uniform(-3,3),y-rng.uniform(3,10))],rng.choice(('#a79b61','#84904e','#b2a56e')),1.25)


def fruit_tree(c, kind):
    """Low, pruned orchard silhouette with branching roots and small fruit."""
    w,h=c.size;rng=Random(4151 if kind=='apple' else 4152);brush=_TreeBrush(c)
    foot=h-18;x=w*.5;stem=h*.55
    bark=(111,87,57);light=(149,119,80);dark=(76,66,46)
    def limb(p): _limb(brush,[(a/h,b/h,r/h) for a,b,r in p],bark,light,dark)
    limb([(x,foot,9),(x-3,foot-stem*.4,6),(x+3,foot-stem*.82,4),(x+6,foot-stem,1)])
    for side in (-1,1):
        c.poly([(x+side*4,foot-15),(x+side*11,foot-4),(x+side*23,foot),(x,foot+2)],bark,None)
    crowns=[]
    for side in (-1,1):
        for j in range(2):
            yy=foot-stem*(.43+j*.28);xx=x+side*(42+j*4);ey=yy-32+j*7
            limb([(x,yy,4),(x+side*22,yy-14,2.7),(xx,ey,1)])
            crowns.append((xx,ey,39-j*6,31-j*4))
    crowns.append((x+5,foot-stem-8,45,35))
    for xx,yy,rx,ry in sorted(crowns,key=lambda p:-p[1]):
        _leaf_mass(brush,rng,xx/h,yy/h,rx/h,ry/h,(83,119,62),(139,158,82),(56,84,46),2)
        if kind=='apple':
            for _ in range(6):
                a=rng.uniform(-.7,.7);b=rng.uniform(-.2,.55)
                if a*a+b*b>.65: continue
                px=xx+a*rx;py=yy+b*ry
                c.disk((px,py),2.6,rng.choice(('#b36f48','#c58a52','#a65e43')),None)
                c.disk((px-.7,py-.8),.8,'#dfb16e',None)


def field_wall(c):
    """A low dry-stone field boundary; no traversable roof or doorway."""
    w,h=c.size;rng=Random(4161);base=h-15
    xs=[14+(w-28)*i/70 for i in range(71)]
    crest=[(x,base-40+4*sin(x*.047)+2*sin(x*.093)) for x in xs]
    outline=crest+[(w-14,base),(14,base)]
    c.poly(outline,'#746f58',None);d=Canvas(c.size,super_scale=c.s)
    for row in range(3):
        y=base-42+row*15;x=8-row*7
        while x<w-7:
            step=rng.uniform(18,35);top=y+rng.uniform(-2,2);bot=y+13
            d.poly([(x+2,top+2),(x+5,top),(x+step-4,top+1),(x+step-1,top+5),(x+step-3,bot),(x+4,bot),(x+1,bot-3)],rng.choice(('#9d9880','#b1aa91','#8d8e77','#a19f88','#858471')),None)
            d.line([(x+5,top+1),(x+step-4,top+2)],'#c1b69b',1)
            x+=step
    clipped(c,d,contour_mask(c,outline))
    c.line(crest,'#a7a38a',2)


def farm_building(c, kind):
    """Distant vernacular roof and wall silhouettes, not room entrances."""
    w,h=c.size;rng=Random(4171 if kind=='cottage' else 4172)
    x0,x1=22,w-22;foot=h-16;eave=h*.48
    col='#b6aa88' if kind=='cottage' else '#968065'
    c.poly([(x0+15,eave),(x1-15,eave),(x1-15,foot),(x0+15,foot)],col,None)
    d=Canvas(c.size,super_scale=c.s)
    wall=[(x0+15,eave),(x1-15,eave),(x1-15,foot),(x0+15,foot)]
    if kind=='cottage':
        for row,y in enumerate(range(int(eave),foot,12)):
            x=x0+10-(row%2)*10
            while x<x1:
                a=rng.uniform(21,39)
                d.poly([(x+1,y+1),(x+a-1,y+1),(x+a-1,y+11),(x+1,y+11)],rng.choice(('#c1b69b','#a9a085','#bdb199','#b0a68a')),None);x+=a
        for xx in (w*.29,w*.70):
            d.poly([(xx-10,eave+20),(xx+10,eave+20),(xx+10,eave+43),(xx-10,eave+43)],'#5c777a',None)
            d.line([(xx,eave+20),(xx,eave+43)],'#d6d1b5',2)
            d.line([(xx-10,eave+31),(xx+10,eave+31)],'#d6d1b5',2)
    else:
        for x in range(x0+20,x1-14,9):
            d.line([(x,eave),(x,foot)],rng.choice(('#746247','#a78d6a','#856d50')),1.5)
        for x in (x0+20,w/2,x1-20):d.line([(x,eave),(x,foot)],'#675541',5)
        d.line([(x0+20,foot-6),(w/2,eave+7),(x1-20,foot-6)],'#756047',4)
    clipped(c,d,contour_mask(c,wall))
    roof=[(x0,eave+3),(x0+40,29),(x1-48,25),(x1,eave+3)]
    c.poly(roof,'#ac9259' if kind=='cottage' else '#65706a',None);d=Canvas(c.size,super_scale=c.s)
    if kind=='cottage':
        # Combed thatch in quiet courses. A grid of large tiles is louder than
        # the real roofs in front of it.
        for row in range(5):
            y=27+row*(eave-24)/5; step=(eave-24)/5
            fringe=[(x,y+step+rng.uniform(-1.6,1.6)) for x in range(x0-4,x1+9,7)]
            d.poly([(x0-4,y),(x1+4,y)]+fringe[::-1],('#b09965','#a99260')[row%2],None)
            d.line(fringe,'#94804f',1.3)
        for _ in range(230):
            x=rng.uniform(x0,x1); y=rng.uniform(27,eave)
            d.line([(x,y),(x+rng.uniform(-1.5,1.5),y+rng.uniform(5,11))],rng.choice(('#9d8856','#bca671','#b59e69')),.8)
    else:
        for row,y in enumerate(range(27,int(eave)+5,6)):
            d.line([(x0,y),(x1,y)],'#5b665f',.9)
            for x in range(x0-3+(row%2)*5,x1+4,10):
                d.poly([(x+.5,y+.7),(x+9.5,y+.7),(x+9.3,y+5.6),(x+.7,y+5.6)],rng.choice(('#68736c','#6d7871','#727d75')),None)
    clipped(c,d,contour_mask(c,roof));c.line([(x0,eave+3),(x1,eave+3)],'#695942',4)
    if kind=='cottage':
        xx=w*.73;c.poly([(xx-7,18),(xx+7,18),(xx+7,eave-12),(xx-7,eave-12)],'#a39a80',None)
        c.line([(xx-8,18),(xx+8,18)],'#c2b9a0',3)


GROUPS=(
    ('pasture_bank',(1160,290),partial(farm_bank,kind='pasture'),'soil'),
    ('field_bank',(1020,260),partial(farm_bank,kind='field'),'soil'),
    ('barley_strip',(350,100),partial(crop_strip,kind='barley'),'plant'),
    ('vegetable_strip',(310,66),partial(crop_strip,kind='vegetables'),'plant'),
    ('fallow_strip',(310,48),partial(crop_strip,kind='fallow'),'plant'),
    ('apple_tree',(230,220),partial(fruit_tree,kind='apple'),'plant'),
    ('orchard_tree',(230,220),partial(fruit_tree,kind='plain'),'plant'),
    ('field_wall',(390,83),field_wall,'stone'),
    ('farm_cottage',(210,152),partial(farm_building,kind='cottage'),'wood'),
    ('farm_barn',(250,160),partial(farm_building,kind='barn'),'wood'),
)
ART={'fantasy_hobford_'+name:flat_art(size,paint,material) for name,size,paint,material in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART, near=['fantasy_hobford_' + name for name in ('apple_tree', 'orchard_tree', 'vegetable_strip')])
