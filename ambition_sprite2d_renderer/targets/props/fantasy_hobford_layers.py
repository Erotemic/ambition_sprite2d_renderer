"""Independent ground and near-camera vegetation for Hobford's valley town.

The lane has a level crown. The planted cards are scenery at their own
physical depths, not barriers on the walking plane. They never contain
loose item-like decorations. Their roots and soil share a single profile.
"""
from functools import partial
from math import sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ...backgrounds.fantasy_landscape import _leaf_mass
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import contour_mask, clipped
from .fantasy_forest_layers import _TreeBrush, _leaf


def lane(c):
    """The walk surface is exactly the horizontal crown at logical y=16."""
    w,h=c.size; rng=Random(3101)
    outline=[(12,16),(w-12,16),(w-12,h-12),(12,h-12)]
    c.poly(outline,'#827252',None)
    d=Canvas(c.size,super_scale=c.s)
    xs=list(range(10,w-9,6))+[w-10]
    for i,color in enumerate(('#776246','#927b57','#a08a64','#8a7350')):
        y=18+i*32
        line=[(x,y+5*sin(x*.019+i)+3*sin(x*.047+i*2)) for x in xs]
        d.poly(line+[(w-10,h-10),(10,h-10)],color,None)
    for _ in range(950):
        x=rng.uniform(14,w-14); y=rng.uniform(27,h-14)
        a=rng.uniform(1,5); b=a*rng.uniform(.3,.7)
        d.poly([(x-a,y),(x-a*.4,y-b),(x+a*.6,y-b*.7),(x+a,y),(x+a*.4,y+b*.5),(x-a*.4,y+b*.4)],rng.choice(('#6f6047','#b3a17a','#897657','#93876a')),None)
    # A compact tread, not a thick grassy lip in the village itself.
    d.line([(12,19),(w-12,19)],'#8b8561',7)
    d.line([(12,17),(w-12,17)],'#b6aa7e',2)
    for i in range(200):
        x=rng.uniform(18,w-18); y=rng.uniform(19,27)
        d.line([(x,y),(x+rng.uniform(1,5),y+.4)],rng.choice(('#71684c','#9e906c','#b8a780')),.8)
    clipped(c,d,contour_mask(c,outline))


def planted_border(c, kind):
    """A rooted near bank. Trimmed hedges grade into meadow vegetation."""
    w,h=c.size; rng=Random(3121 if kind=='hedge' else 3122)
    brush=_TreeBrush(c)
    dark,mid,light,shade=('#3b5838','#65864a','#91a85d','#2e4832') if kind=='hedge' else ('#546e40','#81994e','#b0b56b','#405a35')
    def crown(x):
        u=x/w
        return h*(.60+.04*sin(2*pi*u)+.02*sin(7*pi*u+.3))
    xs=[14+(w-28)*i/120 for i in range(121)]
    crest=[(x,crown(x)) for x in xs]
    shape=crest+[(w-14,h-12),(14,h-12)]
    c.poly(shape,'#73684a',None)
    d=Canvas(c.size,super_scale=c.s)
    d.line(crest,dark,19)
    for i in range(350):
        x=rng.uniform(17,w-17); y=crown(x)+rng.uniform(3,h*.38)
        d.line([(x,y),(x+rng.uniform(2,11),y+rng.uniform(-2,4))],rng.choice((dark,mid,'#8d8058','#5e6242')),rng.uniform(1,4))
    clipped(c,d,contour_mask(c,shape))
    if kind=='hedge':
        # Individual bushes with interlocking crowns and visible small stems.
        for i in range(19):
            x=88+(w-176)*i/18
            base=crown(x)+7; height=rng.uniform(42,67)
            for j in range(3):
                dx=rng.uniform(-18,18)
                c.line([(x,base),(x+dx*.4,base-height*.47),(x+dx,base-height*.7)],'#65583d',2)
            _leaf_mass(brush,rng,x/h,(base-height*.62)/h,rng.uniform(33,44)/h,height*.55/h,(70,105,54),(130,155,78),(45,72,44),2)
    # Grass and small flowers belong to the bank, not the walk surface.
    for i in range(140):
        x=30+(w-60)*(i+rng.uniform(.12,.88))/140; y=crown(x)+rng.uniform(2,9)
        size=rng.uniform(10,31) if kind=='meadow' else rng.uniform(7,21)
        for j in range(rng.randint(3,5)):
            _leaf(c,(x+rng.uniform(-3,3),y),(x+rng.uniform(-.65,.65)*size,y-size*rng.uniform(.45,1.15)),rng.uniform(.8,2),rng.choice((dark,mid)),rng.choice((mid,light)))
        if kind=='meadow' and i%9==0:
            tip=(x+rng.uniform(-5,5),y-size-6)
            c.line([(x,y),tip],mid,1.1)
            c.disk(tip,2.3,rng.choice(('#e3cc82','#d7d6ad','#c6a6b0')),None)
    # The low foliage drapes over the soil edge and hides the cutaway.
    for i in range(120):
        x=rng.uniform(33,w-33);y=crown(x)+rng.uniform(3,32)
        _leaf(c,(x,y),(x+rng.uniform(-18,18),y+rng.uniform(7,22)),rng.uniform(2,5),dark,mid)


GROUPS=(
    ('lane_ground',(2440,320),lane,'soil','terrain'),
    ('hedgerow',(1000,220),partial(planted_border,kind='hedge'),'plant','foreground'),
    ('rural_verge',(1000,220),partial(planted_border,kind='meadow'),'plant','foreground'),
)
ART={'fantasy_hobford_'+name:flat_art(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'fantasy_hobford_'+name:role for name,size,paint,material,role in GROUPS}
TARGETS=targets(ART)
