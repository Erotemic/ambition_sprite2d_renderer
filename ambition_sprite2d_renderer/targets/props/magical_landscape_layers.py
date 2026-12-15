"""Starlight countryside and town: reusable frontal elevation cards.

Pastel ceramic roofs, star orchards and mint grass use the existing Magic
Dimension palette. Each card is an independent XY elevation; no floor tops,
cast shadows or precomputed perspective. Placement supplies all depth.
"""
from functools import partial
from math import cos, sin, pi, sqrt
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve, tint

INK = '#725b8b'
CREAM = '#fff2d8'
GOLD = '#f8ce77'


def star(c, x, y, r, color=GOLD, edge=None):
    pts = [(x+cos(-pi/2+i*pi/5)*r*(1 if i%2==0 else .46),
            y+sin(-pi/2+i*pi/5)*r*(1 if i%2==0 else .46)) for i in range(10)]
    c.poly(pts, color, edge, 1.2)


def crescent(c):
    # A single celestial silhouette with a genuine open crescent, not a disk
    # with the sky painted on top of it.
    cx,cy,r=150,150,119
    # Explicit outer/inner arc endpoints; both meet at the horns.
    outer=[(cx+r*cos(t),cy+r*sin(t)) for t in [1.02+i*(2*pi-2.04)/100 for i in range(101)]]
    top,bottom=outer[-1],outer[0]
    inner=curve([top,(158,58),(137,101),(135,151),(152,201),(184,237),bottom])
    c.poly(outer+inner, '#ffedb7', '#e8cc9f', 2)
    for x,y,rx,ry in [(68,145,13,10),(90,205,9,7),(104,82,6,5)]:
        c.oval((x,y),rx,ry,'#ebd6b0',None)
    c.line([(96,53),(70,76),(53,109)],'#fff5d5',3)


def clouds(c, variant):
    w,h=c.size
    # Soft elongated cloud silhouette with rounded ends, as a single card.
    profiles=[[(.03,.68),(.07,.48),(.19,.43),(.26,.25),(.37,.18),(.46,.32),(.55,.35),(.62,.23),(.75,.35),(.84,.36),(.96,.54),(.97,.69),(.89,.77),(.72,.83),(.56,.77),(.42,.85),(.24,.80),(.12,.84)],
              [(.03,.63),(.09,.45),(.21,.46),(.31,.28),(.42,.33),(.56,.18),(.68,.23),(.76,.44),(.90,.44),(.96,.59),(.95,.72),(.83,.80),(.67,.77),(.50,.84),(.32,.75),(.16,.82),(.06,.74)]]
    pts=curve([(x*w,y*h) for x,y in profiles[variant]]+[(profiles[variant][0][0]*w,profiles[variant][0][1]*h)])
    c.poly(pts,'#ead8ee',None)
    upper=curve([(x*w,y*h) for x,y in profiles[variant][:11]])
    # Highlights are narrow and fade into the lower edge by construction.
    c.poly(upper+curve([(w*.86,h*.66),(w*.72,h*.60),(w*.51,h*.68),(w*.34,h*.57),(w*.15,h*.67),(w*.03,h*.68)]), '#f7e8ef',None)


def rainbow(c):
    w,h=c.size; cx=w/2;cy=h-15
    # Only the arch. Transparent sky and open space below it.
    colors=('#e9aacd','#f1beae','#f6d6a8','#c9e0c0','#b9d3e6','#c2b4db')
    for i,col in enumerate(colors):
        rx=w*.46-i*16;ry=h*.86-i*13
        outer=[(cx+rx*cos(a),cy-ry*sin(a)) for a in [j*pi/96 for j in range(97)]]
        inner=[(cx+(rx-16)*cos(a),cy-(ry-13)*sin(a)) for a in [j*pi/96 for j in range(97)]]
        c.poly(outer+inner[::-1],col,None)


def sky_sparks(c):
    w,h=c.size;rng=Random(42)
    for i in range(24):
        x=rng.uniform(28,w-28);y=rng.uniform(25,h-25);r=rng.uniform(1.6,5.8)
        c.disk((x,y),r*.4,'#ffeed7',None)
        if i%4==0:
            c.poly([(x,y-r*1.5),(x+r*.28,y-r*.28),(x+r,y),(x+r*.28,y+r*.28),(x,y+r*1.5),(x-r*.28,y+r*.28),(x-r,y),(x-r*.28,y-r*.28)],'#fff2dc',None)


def hill(c, variant):
    w,h=c.size; rng=Random(310+variant)
    profiles=[[(0,.96),(.10,.74),(.25,.38),(.42,.22),(.55,.31),(.75,.68),(.9,.81),(1,.96)],
              [(0,.96),(.14,.58),(.31,.45),(.49,.67),(.63,.49),(.80,.21),(.92,.52),(1,.96)],
              [(0,.96),(.14,.68),(.26,.25),(.37,.14),(.51,.25),(.65,.50),(.83,.64),(1,.96)]]
    pal=[('#9bbfb4','#b9d7c4','#88afa8','#d3e3c5'),('#b2a6ce','#c9b8db','#9e9bc1','#ded0df'),('#81b7a6','#a4d3b8','#6f9e9e','#c9dfc2')][variant]
    knots=[(12+x*(w-24),12+y*(h-38)) for x,y in profiles[variant]]
    crest=curve(knots); crest=[(max(12,min(w-12,x)),max(12,min(h-22,y))) for x,y in crest]
    base=h-9
    shape=crest+[(w-12,base),(12,base)]
    c.poly(shape,pal[0],None)
    # Long, tapering contour bands, not raised surfaces.
    for frac,color in ((.12,pal[1]),(.47,pal[2]),(.68,pal[0])):
        line=[(x,y+(base-y)*(frac+.035*sin(x*.018+variant))) for x,y in crest]
        c.poly(line+[(w-12,base),(12,base)],color,None)
    c.line(crest,pal[1],3)
    for i in range(90):
        x=rng.uniform(24,w-24);p=min(crest,key=lambda p:abs(p[0]-x));y=p[1]+rng.uniform(.1,.65)*(base-p[1]);
        if y>base-8:continue
        length=rng.uniform(4,13); c.line([(x,y),(x+length*.45,y-2),(x+length,y)],pal[3],rng.uniform(.7,1.5))


def window(c,x,y,w,h):
    # A small arched upper-story window; deliberately no doors in skyline art.
    r=w/2
    pts=[(x-r,y+h),(x-r,y+r)]+[(x+r*cos(a),y+r+r*sin(a)) for a in [pi+i*pi/14 for i in range(15)]]+[(x+r,y+h)]
    c.poly(pts,'#7f8fad', '#9589b3',1.6)
    c.line([(x,y+3),(x,y+h)],CREAM,1.5)
    c.line([(x-r+2,y+h*.56),(x+r-2,y+h*.56)],CREAM,1.5)
    c.line([(x-r-2,y+h+2),(x+r+2,y+h+2)],'#e5c8d8',3)


def roof(c,x0,x1,top,spring,col,variant):
    cx=(x0+x1)/2;r=(x1-x0)/2
    if variant==0:
        pts=curve([(x0,spring),(cx-r*.66,spring-9),(cx-r*.3,top+20),(cx,top),(cx+r*.30,top+19),(cx+r*.68,spring-8),(x1,spring)])
    else:
        pts=[(cx+r*cos(a),spring-(spring-top)*sin(a)) for a in [pi-i*pi/48 for i in range(49)]]
    c.poly(pts+[(x1,spring+8),(x0,spring+8)],col,INK,1.6)
    # Ceramic courses follow the roof outline; scallops are subdued.
    for row,y in enumerate(range(int(top)+14,int(spring),16)):
        xs=[p[0] for p in pts if p[1]<=y-4]
        if not xs:continue
        for x in range(int(min(xs))+12+(row%2)*7,int(max(xs))-12,20):
            c.line([(x-7,y),(x,y+3),(x+7,y)],tint(col,'#f9dfe1',.44),.9)
    c.line([(x0+1,spring+6),(x1-1,spring+6)],CREAM,3)


def town(c,variant):
    w,h=c.size; floor=h-10
    # Independent groups of houses and towers at a plausible town scale.
    # Their bottom walls disappear behind nearer landscape cards.
    plans=[[(23,135,178,0),(145,160,256,1),(294,112,202,0),(391,166,310,1),(555,142,210,0),(686,116,246,1)],
           [(20,155,222,1),(165,112,184,0),(266,148,300,0),(401,119,212,1),(510,164,252,1),(670,132,187,0)],
           [(28,168,243,0),(181,130,190,1),(298,154,320,1),(443,115,214,0),(547,150,274,0),(680,114,198,1)]]
    walls=['#cda6c5','#b6d3c8','#c0b3de','#e3c2bd','#c5b9da','#c0d8ca']
    roofs=['#a690bc','#90b2ad','#a68bc4','#c493ae','#8fa2bc','#b28eb3']
    for j,(x,bw,bh,kind) in enumerate(plans[variant]):
        top=floor-bh; eave=top+bh*.28; color=walls[(j+variant)%len(walls)];tile=roofs[(j+2*variant)%len(roofs)]
        c.poly([(x+9,eave),(x+bw-9,eave),(x+bw-9,floor),(x+9,floor)],color,INK,1.4)
        c.line([(x+12,eave+22),(x+12,floor-2)],tint(color,CREAM,.42),3)
        roof(c,x,x+bw,top,eave,tile,kind)
        for yy in (eave+33,eave+99):
            if yy+35>floor-16:continue
            for xx in (x+bw*.30,x+bw*.70):window(c,xx,yy,21,34)
        c.line([(x+10,eave+84),(x+bw-10,eave+84)],tint(color,INK,.21),2.4)
        if j in (1,3) or (variant==2 and j==2):
            c.line([(x+bw*.5,top),(x+bw*.5,top-11)],INK,1.6)
            star(c,x+bw*.5,top-15,7,'#e4ce9c')
    c.line([(28,floor-1),(w-10,floor-1)],'#b9a5c8',2)


def orchard(c,variant):
    w,h=c.size; rng=Random(424+variant); floor=h-10
    sizes=[(.20,.76,.84),(.49,.93,1.0),(.79,.70,.82)] if variant==0 else [(.24,.90,.97),(.58,.64,.77),(.80,.81,.85)]
    for j,(u,height,width) in enumerate(sizes):
        x=u*w; th=h*height; tw=w*.25*width; root=floor-2
        c.poly([(x-tw*.08,root),(x-tw*.035,root-th*.55),(x+tw*.025,root-th*.69),(x+tw*.09,root)],'#a588a0','#897889',1.5)
        c.line([(x,root-th*.25),(x-tw*.31,root-th*.61)],'#a588a0',4)
        c.line([(x,root-th*.35),(x+tw*.31,root-th*.61)],'#a588a0',4)
        for k,(dx,dy,rx,ry) in enumerate([(-.32,.55,.38,.25),(.34,.54,.37,.26),(-.24,.76,.42,.22),(.23,.76,.44,.22),(0,.65,.48,.30)]):
            cx=x+tw*dx;cy=root-th*dy
            pts=[(cx+cos(a)*tw*rx*(1+.045*sin(a*8+j)),cy+sin(a)*th*ry*(1+.04*cos(a*6+k))) for a in [i*2*pi/48 for i in range(48)]]
            col=('#6f9f9d','#86b5ae','#aad2b9','#b5d7c3','#93c4b3')[k]
            c.poly(pts,col,None)
            if k in (2,3,4):
                for q in range(4):
                    u=cx+rng.uniform(-.56,.56)*tw*rx; v=cy+rng.uniform(-.45,.24)*th*ry
                    c.oval((u,v),tw*.055,th*.025,tint(col,'#e1eacb',.30),None,angle=rng.uniform(-35,35))
        for i in range(6):
            xx=x+rng.uniform(-.36,.36)*tw;yy=root-th*rng.uniform(.46,.82)
            star(c,xx,yy,rng.uniform(4,8),'#f7d78d')


def verge(c,variant):
    w,h=c.size; rng=Random(730+variant);floor=h-9
    for i in range(92):
        x=rng.uniform(32,w-32);t=rng.uniform(12,h*.79)*(0.7 if variant==0 else 1)
        lean=rng.uniform(-.28,.28)*t
        c.poly([(x-2,floor),(x+lean*.3-1,floor-t*.42),(x+lean,floor-t),(x+lean*.6+2,floor-t*.40),(x+3,floor)],rng.choice(('#609b8f','#79b29b','#a6cbb0','#85bea5')),None)
    for i in range(18):
        x=rng.uniform(20,w-20);t=rng.uniform(h*.25,h*.64);y=floor-t
        c.line([(x,floor),(x+3,y)],'#60978e',1.5)
        star(c,x+3,y,rng.uniform(3.5,6.5),rng.choice((CREAM,GOLD,'#e9a6cf','#c4b7e9')))


def hedge(c):
    w,h=c.size; rng=Random(404);floor=h-10
    for j in range(14):
        x=26+(w-52)*j/13; r=rng.uniform(15,22); y=floor-r*.66
        c.oval((x,y),r,r*.85,'#77ad9f',None)
        c.oval((x-2,y-4),r*.86,r*.66,'#9acbb2',None)
    c.line([(20,floor-2),(w-20,floor-2)],'#64968e',3)
    for j in range(14):
        x=25+(w-50)*j/13; y=floor-rng.uniform(11,29)
        star(c,x,y,3.6,rng.choice(('#fff0cd','#edd1eb','#f7cb91')))


def ground(size):
    """Full-bleed vertical earth section. Tile in X, never a floor top."""
    c=Canvas(size,super_scale=2);w,h=size;rng=Random(71)
    c.poly([(0,0),(w,0),(w,h),(0,h)],'#b9a1bd',None)
    for j,color in enumerate(('#c7afc9','#ad95b6','#b59fbc')):
        y=28+j*27; top=[(x,y+3*sin(x*2*pi/w+j)) for x in range(0,w+1,8)]
        c.poly(top+[(w,h),(0,h)],color,None)
    c.poly([(0,0),(w,0),(w,11)]+[(x,13+2*sin(x*2*pi/w*5)) for x in range(w,-1,-8)],'#7cb8a0',None)
    c.line([(0,1),(w,1)],'#bfe2c1',2)
    for i in range(40):
        x=rng.uniform(8,w-8);y=rng.uniform(22,h-5);r=rng.uniform(1.4,4.2)
        c.oval((x,y),r,r*.58,rng.choice(('#9e8ab0','#d1b8cb','#b39ab6')),None)
    return (c.finish(),)


def mushroom_grove(c,variant):
    w,h=c.size; floor=h-9; rng=Random(162+variant)
    plans=[(.19,.70,.35),(.48,.92,.44),(.77,.61,.32)] if variant==0 else [(.22,.87,.39),(.49,.60,.30),(.79,.79,.36)]
    for i,(u,t,b) in enumerate(plans):
        x=w*u; ht=h*t; cap=w*b; stem=cap*.14; rim=floor-ht*.61
        c.poly([(x-stem,floor),(x-stem*.70,rim),(x+stem*.6,rim),(x+stem,floor)],'#d2bfc6','#a894b3',1.5)
        c.line([(x-stem*.5,floor-10),(x-stem*.35,rim+15)],'#eddbc9',2.4)
        c.oval((x,rim),cap*.5,ht*.07,'#b7a5bc',None)
        roofline=[(x+cap*.5*cos(a),rim-ht*.35*sin(a)) for a in [pi-j*pi/44 for j in range(45)]]
        base=['#b597c7','#dba5bc','#9ea4c8'][(i+variant)%3]
        c.poly(roofline+[(x+cap*.49,rim+2),(x-cap*.49,rim+2)],base,'#a48aa9',1.2)
        for j in range(5):
            u=rng.uniform(-.38,.38); xx=x+u*cap; yy=rim-ht*rng.uniform(.10,.22)*sqrt(max(0,1-(2*u)**2))
            r=rng.uniform(cap*.024,cap*.052); c.oval((xx,yy),r,r*.64,'#f0dcd4',None)


def reed_bank(c):
    w,h=c.size; rng=Random(617);floor=h-9
    for j in range(58):
        x=rng.uniform(35,w-35); t=rng.uniform(h*.22,h*.78); dx=rng.uniform(-.36,.36)*t
        c.poly([(x-2,floor),(x+dx*.3-2,floor-t*.38),(x+dx,floor-t),(x+dx*.6+2,floor-t*.48),(x+3,floor)],rng.choice(('#579992','#79b4aa','#8cc5ae','#5c979c')),None)
    for j in range(14):
        x=rng.uniform(35,w-35); y=floor-rng.uniform(h*.45,h*.78)
        c.line([(x,floor),(x+3,y)],'#6c9d8e',2.4)
        c.oval((x+3,y-3),3.4,8,'#b99398',None)


def pond_face(size):
    c=Canvas(size,super_scale=2);w,h=size
    c.poly([(0,0),(w,0),(w,h),(0,h)],'#8eb9c5',None)
    for y,col in ((h*.32,'#81b2c0'),(h*.68,'#7ba7b9')):
        pts=[(x,y+2*sin(x*pi/72)) for x in range(0,w+1,8)]
        c.poly(pts+[(w,h),(0,h)],col,None)
    c.line([(0,2),(w,2)],'#d6ece0',2.2)
    return (c.finish(),)


GROUPS=(
    ('crescent',(300,300),crescent,'air','backdrop'),
    ('rainbow',(900,430),rainbow,'air','backdrop'),
    ('sky_sparks',(940,390),sky_sparks,'air','backdrop'),
    ('cloud_ribbon_a',(720,160),partial(clouds,variant=0),'air','backdrop'),
    ('cloud_ribbon_b',(540,150),partial(clouds,variant=1),'air','backdrop'),
    *((f'hill_{i}',(1000,330),partial(hill,variant=i),'plant','backdrop') for i in range(3)),
    *((f'town_roofs_{i}',(830,410),partial(town,variant=i),'stone','backdrop') for i in range(3)),
    *((f'orchard_{i}',(480,300),partial(orchard,variant=i),'wood','backdrop') for i in range(2)),
    ('flower_verge',(340,82),partial(verge,variant=0),'plant','foreground'),
    ('tall_verge',(320,112),partial(verge,variant=1),'plant','foreground'),
    ('flower_hedge',(420,76),hedge,'plant','backdrop'),
    ('mushroom_grove_0',(560,310),partial(mushroom_grove,variant=0),'plant','backdrop'),
    ('mushroom_grove_1',(560,340),partial(mushroom_grove,variant=1),'plant','backdrop'),
    ('reed_bank',(420,120),reed_bank,'plant','foreground'),
)
ART={'magical_layer_'+n:flat_art(size,fn,mat) for n,size,fn,mat,role in GROUPS}
ROLES={'magical_layer_'+n:role for n,size,fn,mat,role in GROUPS}
ART['magical_layer_ground_face']=PropArt((512,320),partial(ground,(512,320)),'soil')
ROLES['magical_layer_ground_face']='terrain'
ART['magical_layer_pond_face']=PropArt((384,72),partial(pond_face,(384,72)),'water')
ROLES['magical_layer_pond_face']='terrain'
TARGETS=targets(ART)
