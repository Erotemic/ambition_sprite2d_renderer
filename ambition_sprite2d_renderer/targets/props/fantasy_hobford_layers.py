"""Independent ground and near-camera vegetation for Hobford's valley town.

The lane has a level crown. The planted cards are scenery at their own
physical depths, not barriers on the walking plane. They never contain
loose item-like decorations. Their roots and soil share a single profile.
"""
from functools import partial
from math import sin, pi
from random import Random

from PIL import Image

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


def foreground_shelf(c, kind):
    """A low scenic embankment, with vegetation rooted on the actual crown.

    The turf and retaining wall are elevations, not painted perspective.
    Place these on independent foreground depths, below the play plane.
    """
    w,h=c.size; rng=Random({'rural':3211,'retained':3212,'slope':3213}[kind])
    brush=_TreeBrush(c)
    stone=kind=='retained'
    def crown(x):
        u=(x-16)/(w-32)
        end=abs(2*u-1)**8
        if stone:
            return 64+5*sin(2*pi*u)+2.5*sin(5*pi*u)+27*end
        if kind=='slope':
            y=77+26*sin(2*pi*u+.65)+12*sin(4*pi*u+.4)
        else:
            y=72+9*sin(2*pi*u+.8)+6*sin(5*pi*u)
        # Both ends run down into the ground. A straight side would show as
        # a cut block of soil.
        t=max(0,min(1,(abs(2*u-1)-.66)/.34))
        return y+(h-22-y)*t*t*(3-2*t)
    xs=[16+(w-32)*i/180 for i in range(181)]
    crest=[(x,crown(x)) for x in xs]
    outline=crest+[(w-16,h-12),(16,h-12)]
    c.poly(outline,'#655b45' if stone else '#756344',None)
    face=Canvas(c.size,super_scale=c.s)
    if stone:
        # Locally coursed rubble, with a distinct broad coping beneath turf.
        palette=('#8c8873','#a09a82','#b2ab91','#96947e','#797c6d','#a7a08a')
        for row,y in enumerate(range(77,h+32,29)):
            x=12-(17 if row%2 else 0)
            while x<w-10:
                step=rng.uniform(33,66); top=y+rng.uniform(-2.2,2.2); bottom=y+27+rng.uniform(-1,1)
                a,b=x+1.3,x+step-1.5
                q=[(a,top+3),(a+4,top),(b-4,top+.4),(b,top+4),(b-1,bottom-3),(b-5,bottom),(a+3,bottom-.5),(a,bottom-3)]
                face.poly(q,rng.choice(palette),None)
                face.line(q[:4],'#c0b89d',1.7)
                face.line(q[3:7],'#686657',1.6)
                x+=step
        # The coping follows the crown, so turf never floats above masonry.
        coping=[(x,y+5) for x,y in crest]
        face.line(coping,'#b5ae92',15)
        face.line([(x,y+11) for x,y in crest],'#777664',2)
        for _ in range(47):
            x=rng.uniform(25,w-25); y=crown(x)+rng.uniform(8,49)
            face.oval((x,y),rng.uniform(3,13),rng.uniform(1.5,5),'#68794d',None)
    else:
        for i,col in enumerate(('#69573b','#8c7550','#9d865d','#82704b')):
            band=[(x,y+8+i*36+5*sin(x*.018+i)+3*sin(x*.036-i)) for x,y in crest]
            face.poly(band+[(w-16,h-12),(16,h-12)],col,None)
        for i in range(80):
            x=rng.uniform(25,w-25); y=crown(x)+rng.uniform(22,143)
            a=rng.uniform(3,13); b=a*rng.uniform(.24,.60)
            face.poly([(x-a,y),(x-a*.45,y-b),(x+a*.48,y-b*.55),(x+a,y),(x+a*.35,y+b*.65),(x-a*.55,y+b*.35)],rng.choice(('#6c6046','#aa9871','#8c7c58')),None)
        # Sparse root fans and angular inclusions break up the broad soil face.
        for i in range(17):
            x=rng.uniform(32,w-32); y=crown(x)+6; dx=rng.uniform(-15,15); n=rng.uniform(15,60)
            face.line([(x,y),(x+dx*.3,y+n*.34),(x+dx*.8,y+n*.74),(x+dx,y+n)],'#625239',rng.uniform(1,2.8))
    clipped(c,face,contour_mask(c,outline))
    # A thick, irregular turf lip has both a lit surface and a dark underside.
    turf=Canvas(c.size,super_scale=c.s)
    turf.poly(crest+[(x,y+12+3*sin(x*.11)) for x,y in crest[::-1]],'#435f37',None)
    turf.line([(x,y+1) for x,y in crest],'#82974f',4.5)
    turf.line([(x,y+12+3*sin(x*.11)) for x,y in crest],'#5c693a',2)
    clipped(c,turf,contour_mask(c,outline))
    # Clustered crowns, not regularly spaced decorative objects.
    for i in range(112 if stone else 160):
        x=36+(w-72)*(i+rng.uniform(.1,.9))/(112 if stone else 160)
        u=x/w
        if rng.random() < .22+.17*sin(u*19): continue
        y=crown(x)+rng.uniform(3,8); size=rng.uniform(7,22 if stone else 33)
        for j in range(rng.randint(3,5)):
            _leaf(c,(x+rng.uniform(-3,3),y),(x+rng.uniform(-.6,.6)*size,y-size*rng.uniform(.45,1)),rng.uniform(.8,2.1),rng.choice(('#4f703b','#698648','#7e974e')),rng.choice(('#8c9e58','#a2ad68')))
    # Small creeping plants spill over the lip but remain attached to it.
    for i in range(42):
        x=rng.uniform(42,w-42); y=crown(x)+8
        for j in range(3):
            _leaf(c,(x,y),(x+rng.uniform(-14,14),y+rng.uniform(9,25)),rng.uniform(1.5,3.7),'#506f3d','#7a9050')
    # Heavier shrubs on the sloping near card frame the view.
    if kind=='slope':
        for u in (.13,.20,.72,.82,.91):
            x=w*u; y=crown(x)+9; hh=rng.uniform(27,44)
            c.line([(x,y),(x-6,y-hh*.65)],'#5d543b',2.5)
            _leaf_mass(brush,rng,x/h,(y-hh*.61)/h,rng.uniform(25,37)/h,hh*.5/h,(78,108,56),(116,146,72),(66,94,50),2)
    # The bank frames the view from in front of the walk. It is darker than
    # the lit ground, so the eye goes to the street behind it.
    r,g,b,alpha=c.image.split()
    shade=lambda band,k: band.point([round(v*k) for v in range(256)])
    c.image=Image.merge('RGBA',(shade(r,.60),shade(g,.68),shade(b,.70),alpha))


def settlement_hillside(c):
    """Broad hillside rising behind the real upper street; scenery only.

    This low-frequency rear elevation is a support for separately placed
    orchard trees. It deliberately does not replicate the room's platforms.
    """
    w,h=c.size; rng=Random(3221)
    def crown(x):
        u=x/w
        t=max(0,min(1,(u-.35)/.36)); rise=t*t*(3-2*t)
        return 249-169*rise+6*sin(u*12)+4*sin(u*27+.6)
    xs=[14+(w-28)*i/240 for i in range(241)]
    crest=[(x,crown(x)) for x in xs]
    outline=crest+[(w-14,h-12),(14,h-12)]
    c.poly(outline,'#81965c',None)
    d=Canvas(c.size,super_scale=c.s)
    # Long contour bands suggest cultivated slopes with gentle changes in grade.
    for i,col in enumerate(('#91a36a','#718a51','#899e62','#788d55','#8b9d5d')):
        line=[(x,y+9+i*34+7*sin(x*.008+i)+3*sin(x*.023+i)) for x,y in crest]
        d.poly(line+[(w-14,h-12),(14,h-12)],col,None)
    for i in range(16):
        x0=rng.uniform(30,w-180); span=rng.uniform(90,330); offset=rng.uniform(12,90)
        x1=min(w-20,x0+span)
        q=[(x0+(x1-x0)*j/36,crown(x0+(x1-x0)*j/36)+offset+3*sin(j*.15+i)) for j in range(37)]
        d.poly(q+[(x,y+5+9*sin(pi*j/36)) for j,(x,y) in reversed(list(enumerate(q)))],rng.choice(('#778c50','#8fa269','#84965b')),None)
    for i in range(360):
        x=rng.uniform(20,w-20); y=crown(x)+rng.uniform(8,100)
        d.line([(x,y),(x+rng.uniform(2,7),y-rng.uniform(0,3))],rng.choice(('#82965c','#99aa70','#748a50')),.9)
    clipped(c,d,contour_mask(c,outline))


GROUPS=(
    ('lane_ground',(2440,320),lane,'soil','terrain'),
    ('hedgerow',(1000,220),partial(planted_border,kind='hedge'),'plant','foreground'),
    ('rural_verge',(1000,220),partial(planted_border,kind='meadow'),'plant','foreground'),
    ('rural_shelf',(880,245),partial(foreground_shelf,kind='rural'),'soil','foreground'),
    ('retained_shelf',(880,245),partial(foreground_shelf,kind='retained'),'stone','foreground'),
    ('foreground_slope',(1000,280),partial(foreground_shelf,kind='slope'),'soil','foreground'),
    ('settlement_hillside',(1800,430),settlement_hillside,'soil','backdrop'),
)
ART={'fantasy_hobford_'+name:flat_art(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'fantasy_hobford_'+name:role for name,size,paint,material,role in GROUPS}
TARGETS=targets(ART, near=[name for name, role in ROLES.items() if role == 'foreground'])
