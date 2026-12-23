"""Flat woodland scenery with independent placements and shared tree art."""
from functools import partial
from math import cos, sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ...backgrounds.fantasy_landscape import oak, _leaf_mass, _limb
from ._flat_scenery_art import flat_art, soft_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import contour_mask, clipped


class _TreeBrush:
    """Adapt the landscape brush operations to a logical prop canvas."""
    def __init__(self, canvas):
        self.c = canvas
        self.unit = canvas.size[1]

    def polygon(self, points, colour):
        self.c.poly([(x*self.unit,y*self.unit) for x,y in points],colour,None)

    def line(self, points, width, colour):
        self.c.line([(x*self.unit,y*self.unit) for x,y in points],colour,width*self.unit)

    def ellipse(self,x,y,rx,ry,colour):
        self.c.oval((x*self.unit,y*self.unit),rx*self.unit,ry*self.unit,colour,None)


# Heights and positions use the same units on both axes.
TREES = {
    'oak': (191, .79, .047, (100,83,59), (77,116,67)),
    'ash': (253, .82, .031, (116,105,82), (94,132,76)),
    'old_oak': (331, .78, .070, (86,73,54), (62,100,57)),
    'young': (418, .68, .027, (116,98,69), (103,141,79)),
}


def tree(c, kind):
    w,h=c.size
    seed,height,width,bark,leaves=TREES[kind]
    oak(_TreeBrush(c),Random(seed),w/(2*h),(h-20)/h,height,width,bark,leaves,detail=2,
        crown_spread={'oak':1.55,'ash':1.30,'old_oak':1.65,'young':1.35}[kind])


class _GrowthBrush(_TreeBrush):
    """A frontal growth transform about the root, not a scene transform.

    Wider crowns and leaning stems retain the same attachment points for
    bark, roots, branches and foliage. Existing tree art is unchanged.
    """
    def __init__(self, canvas, x, foot, spread, lean):
        super().__init__(canvas)
        self.x, self.foot, self.spread, self.lean = x, foot, spread, lean

    def _point(self, x, y):
        return self.x + (x-self.x)*self.spread + (self.foot-y)*self.lean, y

    def polygon(self, points, colour):
        super().polygon([self._point(x,y) for x,y in points],colour)

    def line(self, points, width, colour):
        super().line([self._point(x,y) for x,y in points],width,colour)

    def ellipse(self,x,y,rx,ry,colour):
        x,y=self._point(x,y)
        super().ellipse(x,y,rx*self.spread,ry,colour)


def varied_tree(c, kind):
    w,h=c.size; x=w/(2*h); foot=(h-20)/h
    seed,height,width,bark,leaves,crown,spread,lean={
        'spreading': (1337,.66,.067,(97,80,54),(83,119,63),1.80,1.26,.04),
        'leaning': (1879,.78,.048,(92,78,58),(68,108,59),1.48,1.02,.32),
        'beech': (2141,.83,.036,(133,125,101),(96,132,77),1.38,.90,-.07),
    }[kind]
    oak(_GrowthBrush(c,x,foot,spread,lean),Random(seed),x,foot,height,width,bark,leaves,
        detail=2,crown_spread=crown)


def irregular_stand(c):
    """A mixed-age stand with intentional gaps and uneven crown heights."""
    w,h=c.size; brush=_TreeBrush(c);foot=(h-20)/h
    for seed,u,height,width,bark,leaves,crown in (
        (3001,.12,.64,.029,(104,94,76),(81,115,67),1.39),
        (3002,.26,.83,.039,(114,103,81),(92,126,77),1.31),
        (3003,.47,.50,.020,(107,93,68),(104,137,79),1.34),
        (3004,.69,.79,.038,(92,82,63),(68,106,61),1.43),
        (3005,.85,.68,.028,(119,107,84),(88,123,72),1.38),
    ):
        oak(brush,Random(seed),w*u/h,foot,height,width,bark,leaves,
            detail=0,crown_spread=crown)


def stand(c, kind):
    w,h=c.size; brush=_TreeBrush(c)
    rng=Random(522 if kind=='edge' else 679)
    layout = ([(.18,.65,.028),(.47,.80,.035),(.77,.71,.028)] if kind=='edge' else
              [(.13,.57,.022),(.29,.74,.030),(.46,.66,.027),(.63,.80,.032),(.81,.68,.024)])
    # Separate silhouettes within a distant stand. Each individual tree has a
    # connected crown, and each stand is placed at one depth by the author.
    for i,(x,height,width) in enumerate(layout):
        oak(brush,rng,w*x/h,(h-20)/h,height,width,(105,96,74),
            ((77,112,67),(94,128,72),(65,104,65))[i%3],detail=0,crown_spread=1.33)


def branch(c, kind):
    w,h=c.size; brush=_TreeBrush(c);rng=Random(921 if kind=='bough' else 922)
    # The thick end attaches to a tree or extends beyond the camera frame.
    # All branch nodes and leaves are in a single frontal plane.
    path = [(w*.09/h,.64,.046),(w*.26/h,.56,.035),(w*.45/h,.46,.023),
            (w*.64/h,.40,.014),(w*.80/h,.34,.005)]
    bark=(86,70,49)
    _limb(brush,path,bark,(116,95,67),(57,51,40))
    for i,(x,y,r) in enumerate(path[1:]):
        if i==3: break
        reach=(.10+.02*i)*(1 if i%2 else -1)
        ex=x+w*.095/h;ey=y+reach
        _limb(brush,[(x,y,r*.68),(x+w*.06/h,y+reach*.5,r*.36),(ex,ey,r*.08)],bark,(116,95,67),(57,51,40))
        _leaf_mass(brush,rng,ex,ey,w*.083/h,.085,(61,96,53),(104,140,72),(42,72,44),2)
    for i,(x,y,_) in enumerate(path[1:]):
        _leaf_mass(brush,rng,x,y-.04,w*.085/h,.105 if kind=='bough' else .135,
                   (63,103,56),(117,151,82),(39,72,45),2)
    if kind=='hanging':
        for i in range(9):
            x=w*(.21+i*.065)/h; y=.39+rng.uniform(-.04,.06)
            _leaf_mass(brush,rng,x,y+.12,w*.053/h,.12,(57,96,54),(101,134,69),(39,70,43),1)


def shrub(c, kind):
    w,h=c.size;rng=Random(1231 if kind=='hazel' else 1232);brush=_TreeBrush(c)
    floor=(h-13)/h
    layout=[(.23,.53,.12),(.42,.66,.15),(.63,.58,.14),(.77,.39,.10)]
    if kind=='bramble':layout=[(.20,.30,.12),(.37,.49,.16),(.58,.42,.15),(.79,.35,.12)]
    for i,(x,rel,rx) in enumerate(layout):
        px=w*x/h;cy=floor-rel*.70
        for j in range(3):
            tx=px+rng.uniform(-.05,.05)*w/h
            brush.line([(px,floor),(px+(tx-px)*.4,cy+.1),(tx,cy)],.009,(91,84,53))
        _leaf_mass(brush,rng,px,cy,rx*w/h,rel*.37,(74,112,58),(135,155,78),(47,83,48),2)
        if kind=='bramble':
            for j in range(6):
                cx=w*x+rng.uniform(-.06,.06)*w;yy=cy*h+rng.uniform(-.09,.08)*h
                c.disk((cx,yy),1.8,rng.choice(('#9b5260','#d5c7aa','#754d61')),None)


def _leaf(c, a, b, half_width, color, highlight):
    x,y=a;u,v=b;dx=u-x;dy=v-y;length=max(.001,(dx*dx+dy*dy)**.5)
    nx,ny=-dy/length*half_width,dx/length*half_width
    p=(x+.45*dx,y+.45*dy)
    c.poly([a,(p[0]+nx,p[1]+ny),b,(p[0]-nx,p[1]-ny)],color,None)
    c.poly([a,(p[0]+nx,p[1]+ny),b,p],highlight,None)


def ferns(c, kind):
    w,h=c.size;rng=Random(1511 if kind=='ferns' else 1512);floor=h-13
    layout = [(.22,.53),(.40,.74),(.60,.48),(.77,.56)] if kind=='ferns' else [(.24,.46),(.56,.67),(.76,.45)]
    for u,sz in layout:
        x=w*u;length=h*sz
        for side in (-1,1):
            for j in range(3):
                reach=side*length*(.31+.24*j);rise=length*(.84-.21*j)
                coords=[]
                for k in range(17):
                    t=k/16
                    coords.append((x+reach*t**1.38,floor-rise*t-length*.14*sin(pi*t)))
                c.line(coords,'#547748',1.1)
                for k in range(2,15,2):
                    a=coords[k];u1,v1=coords[k+1];dx=u1-a[0];dy=v1-a[1];norm=max(.01,(dx*dx+dy*dy)**.5)
                    width=length*.11*sin(pi*k/17)**.6
                    for s in (-1,1):
                        b=(a[0]+dx*.65+s*dy/norm*width,a[1]+dy*.65-s*dx/norm*width)
                        _leaf(c,a,b,width*.20,'#547b49','#91af68')
        if kind=='mixed':
            for j in range(9):
                dx=rng.uniform(-.33,.33)*length;dy=rng.uniform(.25,.65)*length
                b=(x+dx,floor-dy)
                _leaf(c,(x,floor),b,length*.065,'#5b8a4f','#a0b975')


def woodland_flowers(c):
    w,h=c.size;rng=Random(1611);floor=h-13
    for i in range(23):
        x=rng.choice([w*.23,w*.65,w*.82])+rng.uniform(-.075,.075)*w
        tall=rng.uniform(.16,.56)*h;dx=rng.uniform(-5,5);y=floor-tall
        c.line([(x,floor),(x+dx*.4,floor-tall*.5),(x+dx,y)],'#5e7949',1.15)
        for side in (-1,1):
            _leaf(c,(x,floor-tall*.20),(x+side*5,floor-tall*.38),2.7,'#557c49','#84a565')
        r=rng.uniform(1.5,2.8);col=rng.choice(('#e8e3c1','#b0b5da','#cfb8dd','#e0cf86'))
        for j in range(5):
            a=j*2*pi/5;c.disk((x+dx+cos(a)*r,y+sin(a)*r),r*.83,col,None)
        c.disk((x+dx,y),r*.55,'#bb9d57',None)


def deadwood(c, kind):
    w,h=c.size;rng=Random({'log':1711,'stump':1712,'roots':1713}[kind]);floor=h-15
    if kind=='stump':
        x=w*.50;top=h*.25;span=w*.25
        p=[(x-span*1.5,floor),(x-span*.85,floor-9),(x-span,top+9),
           (x-span*.4,top),(x+span*.57,top+5),(x+span,top-3),
           (x+span*.80,floor-9),(x+span*1.45,floor)]
        c.poly(p,'#725b40',None)
        c.poly([(x-span,top+9),(x-span*.4,top),(x+span*.57,top+5),(x+span,top-3),(x+span*.7,top+15),(x-span*.6,top+16)],'#ac9061',None)
        for i in range(10):
            xx=x+rng.uniform(-.8,.8)*span
            c.line([(xx,top+19),(xx+rng.uniform(-3,3),floor-6)],rng.choice(('#4e4735','#9c8055','#826b46')),rng.uniform(.8,2.0))
        for i in range(15):
            xx=x+rng.uniform(-1.2,1.2)*span;yy=floor-rng.uniform(1,10)
            c.oval((xx,yy),rng.uniform(2,5),3,rng.choice(('#66864c','#7e9955','#4d7044')),None)
        return
    if kind=='roots':
        for i in range(4):
            x=w*(.13+i*.22);length=w*rng.uniform(.12,.20);height=h*rng.uniform(.18,.44)
            pts=[(x-length*.5,floor),(x-length*.3,floor-height*.75),(x,floor-height),
                 (x+length*.3,floor-height*.5),(x+length*.5,floor)]
            c.line(pts,'#524633',h*.12);c.line([(u,v-2) for u,v in pts],'#856f4c',h*.045)
        return
    # Weathered horizontal deadwood: no painted receding ground plane.
    left=w*.13;right=w*.88;y=floor-h*.29
    outline=[(left-8,y-15),(left+8,y-27),(w*.42,y-23),(w*.66,y-30),(right,y-15),
             (right+7,y+9),(right-13,y+20),(w*.49,y+21),(left+7,y+17),(left-11,y+8)]
    c.poly(outline,'#765e41',None);d=Canvas(c.size,super_scale=c.s)
    for i in range(10):
        yy=y-25+i*5
        pts=[(left+(right-left)*j/22,yy+sin(j*.48+i)*4+rng.uniform(-1.4,1.4)) for j in range(23)]
        d.line(pts,rng.choice(('#594831','#9d8055','#b09565','#66563a')),rng.uniform(1.2,3.0))
    for i in range(36):
        x=rng.uniform(left,right);yy=y-rng.uniform(15,26)
        d.oval((x,yy),rng.uniform(3,12),rng.uniform(2,5),rng.choice(('#63834c','#7d9855','#4d7547')),None)
    clipped(c,d,contour_mask(c,outline))
    c.line([(w*.42,y-18),(w*.47,y-35),(w*.50,y-39)],'#675237',7)


def fungi(c):
    w,h=c.size;rng=Random(1811);floor=h-13
    for x,height in [(w*.23,h*.36),(w*.34,h*.48),(w*.56,h*.27),(w*.72,h*.40),(w*.82,h*.30)]:
        y=floor-height;span=height*rng.uniform(.30,.48)
        c.poly([(x-2,floor),(x-2,y+2),(x+3,y+2),(x+3,floor)],'#d0b997',None)
        pts=[(x-span,y+4),(x-span*.78,y-span*.47),(x-span*.35,y-span*.76),
             (x+span*.21,y-span*.83),(x+span*.77,y-span*.46),(x+span,y+4),
             (x+span*.48,y+8),(x-span*.53,y+8)]
        c.poly(pts,rng.choice(('#a5744f','#ae8657','#91654e')),None)
        c.line([(x-span*.6,y-2),(x-span*.25,y-span*.5),(x+span*.3,y-span*.5)],'#ccb080',1.3)
        c.line([(x-span*.65,y+5),(x+span*.65,y+5)],'#e0c6a1',1.7)


def floor_face(c,kind):
    w,h=c.size;rng=Random(1901 if kind=='walk' else 1902)
    # Match the upland walk crown. The taller bank has a separate silhouette.
    xs=[10+(w-20)*i/100 for i in range(101)]
    if kind=='walk': crest=[(x,10+.09*(h-20)) for x in xs]
    else: crest=[(x,10+(h-20)*(.19+.085*sin(i*.066+1)+.027*sin(i*.18))) for i,x in enumerate(xs)]
    shape=crest+[(w-10,h-10),(10,h-10)]
    c.poly(shape,'#776449',None);d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#65543a','#806b4c','#927a54','#9e8962')):
        top=[(x,10+h*(.09+i*.21)+h*.035*sin(x*.018+i)+h*.014*sin(x*.041-i)) for x in xs]
        if i==0:top=crest
        d.poly(top+[(w-10,h-9),(10,h-9)],col,None)
    for i in range(310):
        x=rng.uniform(16,w-16);y=rng.uniform(h*.15,h*.94);a=rng.uniform(1.1,5.5);b=a*rng.uniform(.3,.8)
        col=rng.choice(('#584b38','#ab956d','#8f7956','#6d6749','#c0a475'))
        d.poly([(x-a,y),(x-a*.4,y-b),(x+a*.58,y-b*.6),(x+a,y),(x+a*.4,y+b*.52),(x-a*.55,y+b*.35)],col,None)
    for i in range(53):
        idx=rng.randrange(2,99);x,y=crest[idx];length=rng.uniform(6,h*.38);dx=rng.uniform(-12,13)
        d.line([(x,y),(x+dx*.3,y+length*.34),(x+dx*.8,y+length*.7),(x+dx,y+length)],'#584934',rng.uniform(.7,1.6))
    d.line(crest,'#435c36',8);d.line([(x,y+3) for x,y in crest],'#698449',3)
    for i in range(180):
        x,y=rng.choice(crest);dx=rng.uniform(-4,4);dy=rng.uniform(2,8)
        d.line([(x,y+1),(x+dx,y+dy)],rng.choice(('#8d9e62','#7d6b41','#536838')),rng.uniform(.6,1.2))
    clipped(c,d,contour_mask(c,shape))



def woodland_floor(c):
    """A low wooded landform behind the walking plane."""
    w,h=c.size;rng=Random(2011)
    xs=[10+(w-20)*i/160 for i in range(161)]
    crest=[(x,18+h*(.035*sin(i*.057)+.015*sin(i*.16))) for i,x in enumerate(xs)]
    shape=crest+[(w-10,h-10),(10,h-10)]
    c.poly(shape,'#79915e',None);d=Canvas(c.size,super_scale=c.s)
    for j in range(22):
        start=rng.uniform(-.1,.95)*w;span=rng.uniform(.15,.42)*w
        y=rng.uniform(.08,.82)*h;thick=rng.uniform(.035,.16)*h
        top=[(start+span*i/24,y+h*.025*sin(i*.18+j)) for i in range(25)]
        bottom=[(x,v+thick*sin(pi*i/24)**.75) for i,(x,v) in enumerate(top)]
        d.poly(top+bottom[::-1],rng.choice(('#6c8556','#82975f','#91a271','#638052')),None)
    for i in range(360):
        x=rng.uniform(15,w-15);y=rng.uniform(15,h-15);length=rng.uniform(2,6)
        d.line([(x,y),(x+length*.45,y-length*.35),(x+length,y)],rng.choice(('#6d8957','#9da574','#7e925e')),.85)
    clipped(c,d,contour_mask(c,shape))



def planted_verge(c, kind):
    """A frontal bank with foliage rooted in its own continuous ground crown."""
    w,h=c.size
    rng=Random({'meadow':4021,'woodland':4022,'bracken':4023}[kind])
    palettes={
        'meadow': ('#667e45','#788d4a','#8da158','#a6b36a','#536c40','#586748'),
        'woodland': ('#3b5940','#4d7145','#66864c','#829659','#314c37','#504f39'),
        'bracken': ('#304e38','#456a40','#5e8249','#7c9859','#263f30','#434939'),
    }
    base,mid,leaf,light,shade,earth=palettes[kind]
    def crown(x):
        u=x/w
        return h*(.57+.065*sin(2*pi*u+.4)+.035*sin(5*pi*u+1.7)+.015*sin(13*pi*u))
    xs=[14+(w-28)*i/180 for i in range(181)]
    crest=[(x,crown(x)) for x in xs]
    shape=crest+[(w-14,h-12),(14,h-12)]
    c.poly(shape,earth,None)
    d=Canvas(c.size,super_scale=c.s)
    # Broad patches of moss and leaf litter run down the bank face.
    for j in range(38):
        x0=rng.uniform(-30,w-10); span=rng.uniform(38,170)
        top=[(x0+span*i/16,crown(x0+span*i/16)+rng.uniform(-3,3)) for i in range(17)]
        bottom=[(x,y+rng.uniform(8,26)+h*rng.uniform(.12,.32)*sin(pi*i/16)**.65) for i,(x,y) in enumerate(top)]
        d.poly(top+bottom[::-1],rng.choice((base,mid,shade,base,mid)),None)
    d.line(crest,base,12)
    for i in range(640):
        x=rng.uniform(17,w-17); y=crown(x)+rng.uniform(0,h*.40)
        length=rng.uniform(2.5,10); dy=rng.uniform(-3,4)
        d.poly([(x,y),(x+length*.5,y-2),(x+length,y+dy),(x+length*.4,y+2)],rng.choice((base,mid,leaf,shade,earth)),None)
    clipped(c,d,contour_mask(c,shape))
    # Every tuft starts below the very same crown used to paint the soil.
    for i in range(150):
        x=32+(w-64)*(i+rng.uniform(.12,.88))/150
        y=crown(x)+rng.uniform(2,7)
        height=rng.uniform(9,33)*(1.0 if kind=='meadow' else 1.16)
        for k in range(rng.randint(3,6)):
            dx=rng.uniform(-.55,.55)*height
            ht=height*rng.uniform(.50,1.25)
            end=(x+dx,y-ht)
            _leaf(c,(x+rng.uniform(-4,4),y),end,rng.uniform(1.1,2.4),rng.choice((base,mid,leaf)),rng.choice((mid,leaf,light)))
    # Distinct rooted clumps, with quieter foliage through the middle.
    clumps=13 if kind=='meadow' else 17
    for i in range(clumps):
        margin=120 if kind=='bracken' else 86
        x=margin+(w-2*margin)*(i+rng.uniform(.05,.95))/clumps
        y=crown(x)+rng.uniform(3,9)
        u=x/w
        size=h*rng.uniform(.18,.33)*(.76+.35*abs(2*u-1))
        if kind=='meadow':size*=.74
        if kind=='bracken':size*=1.24
        if kind=='meadow' or i%3==1:
            # Broad leaves and sedges in the transition; no detached flowers.
            for j in range(11):
                dx=rng.uniform(-.72,.72)*size
                dy=rng.uniform(.26,.90)*size
                _leaf(c,(x+rng.uniform(-4,4),y),(x+dx,y-dy),size*rng.uniform(.055,.12),rng.choice((base,mid,leaf)),rng.choice((mid,leaf,light)))
        else:
            # Bracken fronds grow from one crown and carry paired leaflets.
            for side in (-1,1):
                for j in range(4):
                    reach=side*size*(.23+.24*j); rise=size*(.95-.15*j)
                    pts=[(x+reach*(k/14)**1.38,y-rise*k/14-size*.18*sin(pi*k/14)) for k in range(15)]
                    c.line(pts,shade,2.0)
                    for k in range(2,14):
                        a=pts[k]; b=pts[k+1]; dx=b[0]-a[0];dy=b[1]-a[1];norm=max(.01,(dx*dx+dy*dy)**.5)
                        span=size*.17*sin(pi*k/15)**.7
                        for s in (-1,1):
                            tip=(a[0]+dx*.8+s*dy/norm*span,a[1]+dy*.8-s*dx/norm*span)
                            _leaf(c,a,tip,span*.23,mid if j%2 else base,leaf if j%2 else mid)
    # Low leaves drape over the edge. Their stems start inside the turf.
    for i in range(60):
        x=rng.uniform(32,w-32);y=crown(x)+rng.uniform(5,30)
        _leaf(c,(x,y),(x+rng.uniform(-16,16),y+rng.uniform(7,22)),rng.uniform(3,7),base,mid)


GROUPS=(
    ('oak',(560,500),partial(tree,kind='oak'),'wood','backdrop'),
    ('ash',(540,520),partial(tree,kind='ash'),'wood','backdrop'),
    ('old_oak',(650,540),partial(tree,kind='old_oak'),'wood','foreground'),
    ('young_tree',(380,390),partial(tree,kind='young'),'wood','backdrop'),
    ('spreading_oak',(850,550),partial(varied_tree,kind='spreading'),'wood','foreground'),
    ('leaning_oak',(850,560),partial(varied_tree,kind='leaning'),'wood','backdrop'),
    ('beech',(610,560),partial(varied_tree,kind='beech'),'wood','backdrop'),
    ('irregular_stand',(1440,480),irregular_stand,'wood','backdrop'),
    ('edge_stand',(1050,480),partial(stand,kind='edge'),'wood','backdrop'),
    ('deep_stand',(1260,470),partial(stand,kind='deep'),'wood','backdrop'),
    ('bough',(570,260),partial(branch,kind='bough'),'wood','foreground'),
    ('hanging_bough',(570,310),partial(branch,kind='hanging'),'wood','foreground'),
    ('hazel',(300,136),partial(shrub,kind='hazel'),'plant','foreground'),
    ('bramble',(310,115),partial(shrub,kind='bramble'),'plant','foreground'),
    ('ferns',(280,110),partial(ferns,kind='ferns'),'plant','foreground'),
    ('mixed_understory',(270,104),partial(ferns,kind='mixed'),'plant','foreground'),
    ('woodland_flowers',(240,82),woodland_flowers,'plant','foreground'),
    ('fallen_log',(350,126),partial(deadwood,kind='log'),'wood','foreground'),
    ('stump',(138,126),partial(deadwood,kind='stump'),'wood','foreground'),
    ('root_web',(325,85),partial(deadwood,kind='roots'),'wood','foreground'),
    ('fungi',(180,74),fungi,'plant','foreground'),
    ('woodland_floor',(1400,230),woodland_floor,'plant','backdrop'),
    ('walk_face',(1000,205),partial(floor_face,kind='walk'),'soil','terrain'),
    ('rooted_bank',(550,170),partial(floor_face,kind='bank'),'soil','foreground'),
    ('meadow_verge',(1120,260),partial(planted_verge,kind='meadow'),'plant','foreground'),
    ('woodland_verge',(1120,260),partial(planted_verge,kind='woodland'),'plant','foreground'),
    ('bracken_verge',(880,280),partial(planted_verge,kind='bracken'),'plant','foreground'),
)
ART={'fantasy_forest_'+name:flat_art(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'fantasy_forest_'+name:role for name,size,paint,material,role in GROUPS}
for name, radius in (("irregular_stand_distant", 19), ("irregular_stand_soft", 10), ("deep_stand_soft", 10)):
    source = name.rsplit("_", 1)[0]
    ART["fantasy_forest_" + name] = soft_art(ART["fantasy_forest_" + source], radius)
    ROLES["fantasy_forest_" + name] = "backdrop"
#: Single trees and undergrowth stand by the walk. Stands and floors are far.
NEAR = [name for name, role in ROLES.items() if role == 'foreground'] + [
    'fantasy_forest_' + name for name in ('oak', 'young_tree', 'leaning_oak', 'beech')]
TARGETS=targets(ART, near=NEAR)
