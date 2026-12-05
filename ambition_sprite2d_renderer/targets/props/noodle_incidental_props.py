"""Small movable objects for Brothlehem, the temple, and Mount Fizzuvius.

No room fixtures or runtime registration. Each solid component has its own
source-local canvas so it can be used in authored break presentations.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ...authoring.rig import rotate_point
from ...authoring.fracture_art import partitioned_recipe
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, cubic, curve, surface, tint
from .incidental_crystals import Grain, matrix, prism
from .glassware_props import GlassSpec, draw_glass

INK = '#40332e'
BRONZE = ('#635044', '#a97d47', '#dcb66c', '#fae2a2')
WOOD = ('#654333', '#98643f', '#c3945e', '#e0b47a')
PASTA = ('#c48b43', '#e3b35d', '#f5d382', '#ffe7a2')
STONE = ('#776b5f', '#b6a287', '#dbcaab', '#eee0c3')


def pipe(c, pts, width, palette=BRONZE):
    """A round cast-metal section with a narrow reflection."""
    _, mid, light, _ = palette
    c.line(pts, INK, width + 1.5)
    c.line(pts, mid, width)
    c.line([(x-.5, y-.8) for x, y in pts], light, max(.8, width*.28))


def plank(c, x, y, w, h, seed):
    c.box((x, y), w/2, h/2, WOOD[1], INK, 1.1, r=.7)
    c.line([(x-w/2+2, y-h/2+1.4), (x+w/2-2, y-h/2+1.4)], WOOD[2], .9)
    rng = Random(seed)
    for _ in range(3):
        a = rng.uniform(-.37, .13)*w
        b = min(w*.42, a+rng.uniform(.14,.52)*w)
        yy = y+rng.uniform(-.24,.24)*h
        c.line(curve([(x+a,yy),(x+(a+b)/2,yy+.35),(x+b,yy)]), WOOD[0], .55)


def extruder(size):
    # A bench-mounted screw press with a feed hopper, flanged die, and hand crank.
    c = Canvas(size)
    for x in (30, 88):
        c.poly([(x-5,76),(x+5,76),(x+7,105),(x-7,105)], WOOD[1], INK, 1.2)
        c.line([(x-3,80),(x-4,102)], WOOD[2], 1.2)
    plank(c,59,78,86,8,1)
    plank(c,59,96,54,5,2)
    base = c.finish()
    c = Canvas(size)
    # Main barrel has a visible cast flange and a round end plate.
    body = [(35,47),(81,47),(88,52),(88,66),(81,72),(35,72),(30,68),(30,51)]
    surface(c,body,BRONZE,kind='metal',seed=22)
    c.line(body,INK,1.3,closed=True)
    for x in (39,75):
        c.box((x,59.5),3.2,13.5,BRONZE[0],INK,.85,r=1.8)
        c.line([(x-1.5,48),(x-1.5,69)],BRONZE[2],1.2)
    c.oval((89,59.5),7.5,13.8,BRONZE[1],INK,1.4)
    c.oval((90,59.5),5.0,10.0,'#6b5140',BRONZE[2],1.2)
    for dx,dy in ((0,-6),(0,0),(0,6),(2.8,-3),(2.8,3),(-2.8,-3),(-2.8,3)):
        c.disk((90+dx,59.5+dy),.95,'#493930',None)
    for y in (50,69):
        c.disk((80,y),1.5,BRONZE[3],INK,.65)
    c.poly([(45,69),(52,69),(55,74),(42,74)],BRONZE[0],INK,.9)
    barrel = c.finish()
    c = Canvas(size)
    hopper = curve([(43,22),(42,29),(49,39),(52,48),(64,48),(67,39),(74,29),(74,22)],closed=True)
    surface(c,hopper,BRONZE,kind='metal',seed=24)
    c.line(hopper,INK,1.2,closed=True)
    c.oval((58,22),16.4,4.8,BRONZE[1],INK,1.2)
    c.oval((58,22),13.8,3.1,'#6f5136',BRONZE[3],.8)
    c.oval((57,22.7),11.3,2.0,'#ead6a5',None)
    c.line([(47,28),(53,41)],BRONZE[3],1.1)
    c.box((58,47),8,2.5,BRONZE[1],INK,.9,r=1)
    feed = c.finish()
    c = Canvas(size)
    pipe(c,[(31,59),(23,59),(17,45),(12,45)],4.5)
    c.disk((31,59),4.0,BRONZE[1],INK,1)
    c.box((11,40.5),3.8,8.5,WOOD[1],INK,1.1,r=2.8)
    c.line([(9.4,34),(9.4,46)],WOOD[3],.8)
    crank = c.finish()
    return base, barrel, feed, crank


def pasta_bin(size, x, y, kind, seed):
    c = Canvas(size)
    c.oval((x,y),17,6.6,'#624331',INK,1)
    rng = Random(seed)
    if kind == 'nests':
        for cx,cy in ((x-7,y-3),(x+7,y-2),(x,y-6)):
            for i in range(4):
                pts = [(cx+(6.5-i*.85)*cos(a),cy+(3.5-i*.45)*sin(a))
                       for a in [j*pi/12 for j in range(25)]]
                c.line(pts,PASTA[(i+1)%4],1.4)
            c.line(curve([(cx-4,cy-1),(cx,cy-3),(cx+5,cy)]),PASTA[3],.7)
    elif kind == 'bowties':
        for i in range(14):
            cx=x+rng.uniform(-12,12);cy=y+rng.uniform(-6,1)
            c.poly([(cx-4,cy-2.5),(cx,cy-1),(cx+4,cy-2.5),(cx+3.5,cy+2.5),
                    (cx,cy+1),(cx-3.5,cy+2.5)],rng.choice(PASTA[1:]),PASTA[0],.6)
            c.line([(cx,cy-1),(cx,cy+1)],PASTA[0],.65)
    else:
        for i in range(13):
            xx=x-10+i*1.45
            c.line([(xx-3,y+2),(xx+3,y-15+rng.uniform(-2,2))],PASTA[i%4],1.3)
        c.line([(x-10,y-5),(x+9,y-3)],'#986047',2)
        c.line([(x-10,y-5.4),(x+9,y-3.4)],'#d89161',.7)
    # A shallow wooden tray wraps over the lower edges of its contents.
    c.poly([(x-17,y),(x-13,y+9),(x+13,y+9),(x+17,y)],WOOD[1],INK,1)
    c.line([(x-16,y+1),(x+16,y+1)],WOOD[3],1.1)
    c.line([(x-12,y+6),(x+12,y+6)],WOOD[0],.75)
    return c.finish()


def market_display(size):
    c=Canvas(size)
    for x in (25,119):
        c.poly([(x-5,48),(x+5,48),(x+7,99),(x-7,99)],WOOD[1],INK,1.2)
        c.line([(x-2,52),(x-4,96)],WOOD[2],1)
    plank(c,72,84,94,7,10)
    c.tube((29,91),(112,56),2.5,WOOD[0],WOOD[2],edge=INK)
    plank(c,72,49,129,10,11)
    plank(c,72,58,115,8,12)
    # A small painted shop mark on the apron, not text baked into the object.
    c.box((72,61),17,8,'#386e63',INK,1,r=2)
    for dx in (-9,-3,3,9):
        c.line(curve([(72+dx-2,57),(72+dx+2,60),(72+dx-1,65)]),'#edce8e',1.3)
    return (c.finish(),*(pasta_bin(size,x,39,k,31+i)
                for i,(x,k) in enumerate(((29,'nests'),(72,'bowties'),(115,'spaghetti')))))


def pedestal(c, cx, y):
    c.poly([(cx-24,y-4),(cx+24,y-4),(cx+20,y-11),(cx-20,y-11)],STONE[1],INK,1)
    c.box((cx,y-17),17,7,STONE[1],INK,1,r=1)
    c.box((cx,y-25),22,2.5,STONE[2],INK,.8,r=1)
    c.line([(cx-20,y-24),(cx+20,y-24)],STONE[3],.8)
    c.line([(cx-15,y-12),(cx+15,y-12)],STONE[0],1)


def votive(size, gilded):
    # The cult image is a mass of noodles, with two meatballs and eye stalks.
    c=Canvas(size);cx=size[0]/2;foot=size[1]-4
    pedestal(c,cx,foot)
    base=c.finish()
    c=Canvas(size)
    palette=BRONZE if gilded else STONE
    def strand(points, width):
        pts=curve(points)
        c.line(pts,INK,width+1.2)
        c.line(pts,palette[1],width)
        c.line([(x-.65,y-.65) for x,y in pts],palette[2],max(.7,width*.28))
    # A cast or carved object, not a miniature live enemy.
    for pts in (
        [(cx-7,50),(cx-26,45),(cx-29,32),(cx-21,30),(cx-14,35)],
        [(cx+9,48),(cx+26,50),(cx+30,36),(cx+24,32),(cx+17,37)],
        [(cx-12,52),(cx-28,59),(cx-26,67),(cx-14,64),(cx-10,58)],
        [(cx+11,52),(cx+27,60),(cx+25,67),(cx+15,65),(cx+8,59)],
        [(cx-12,41),(cx-17,21),(cx-9,16)],
        [(cx+12,40),(cx+17,21),(cx+10,14)],
    ): strand(pts,4.9)
    c.oval((cx,51),19,15,palette[1],INK,1.2)
    for i in range(7):
        a=i*2*pi/7
        strand([(cx+16*cos(a),51+12*sin(a)),(cx+9*cos(a+.6),51+9*sin(a+.6)),
                (cx+7*cos(a+1.6),51+7*sin(a+1.6)),(cx+13*cos(a+2.0),51+10*sin(a+2.0))],3.6)
    for x,y,r in ((cx-8,48,7),(cx+10,53,7.8)):
        c.disk((x,y),r,palette[0],INK,1)
        c.oval((x-1.6,y-1.5),r*.65,r*.62,palette[1],None)
        for dx,dy in ((-2,-2),(2,1),(-1,3)):
            c.disk((x+dx,y+dy),.8,palette[2],None)
    for x,y in ((cx-9,16),(cx+10,14)):
        c.disk((x,y),5.2,palette[2],INK,1)
        c.disk((x+.7,y+.4),2.2,palette[0],None)
        c.disk((x-.5,y-1.4),.9,palette[3],None)
    c.line([(cx-11,65),(cx-11,foot-27),(cx+11,foot-27),(cx+11,64)],palette[0],3)
    return base,c.finish()


def colander(size):
    c=Canvas(size);cx=size[0]/2
    pedestal(c,cx,size[1]-4)
    # The upper collar holds the bowl above the masonry pedestal.
    c.oval((cx,58),15,5,BRONZE[1],INK,1)
    c.box((cx,63),6,7,BRONZE[1],INK,1,r=2)
    base=c.finish()
    handles=[]
    for side in (-1,1):
        c=Canvas(size)
        p=cubic((cx+side*28,25),(cx+side*55,13),(cx+side*55,42),(cx+side*28,39))
        pipe(c,p,5)
        handles.append(c.finish())
    c=Canvas(size)
    c.oval((cx,29),30,9,BRONZE[1],INK,1.2)
    c.oval((cx,29),27,6.2,'#6b5238',BRONZE[2],.8)
    body=curve([(cx-30,29),(cx-27,42),(cx-16,55),(cx,59),(cx+16,55),(cx+27,42),(cx+30,29),(cx,36)],closed=True)
    mask=surface(c,body,BRONZE,kind='metal',seed=47)
    c.line(body,INK,1.15,closed=True)
    details=Canvas(size)
    # The dark inner wall is visible through the staggered perforations.
    for y,n,span in ((40,9,24),(46,7,20),(52,5,14)):
        for i in range(n):
            x=cx+span*(2*i/(n-1)-1)
            yy=y+2*(1-((x-cx)/span)**2)
            details.oval((x,yy+.7),1.65,1.35,BRONZE[3],None)
            details.oval((x,yy),1.25,1.15,'#513d30',None)
    clipped(c,details,mask)
    c.line([(cx+30*cos(a),29+9*sin(a)) for a in [i*pi/40 for i in range(41)]],INK,3.8)
    c.line([(cx+30*cos(a),28.6+9*sin(a)) for a in [i*pi/40 for i in range(41)]],BRONZE[2],2.2)
    c.line(curve([(cx-13,56),(cx,58),(cx+13,56)]),BRONZE[3],.9)
    return base,*handles,c.finish()


def codd_bottle(size, hue, shade, highlight):
    # The marble chamber and narrow pinch are in the glass body profile.
    spec=GlassSpec(size,((0,.29),(.08,.30),(.14,.21),(.23,.37),(.34,.36),
                        (.40,.24),(.49,.58),(.56,.81),(.92,.81),(1,.70)),
                   hue,shade,highlight,bubbles=True)
    im=draw_glass(spec)
    c=Canvas(size);cx=size[0]/2;h=size[1];top=12;H=h-17
    # Embossed ring and the marble visible inside the neck.
    y=top+H*.25
    c.disk((cx,y),5.0,shade,INK,.8)
    c.disk((cx-.8,y-.9),3.5,hue,None)
    c.disk((cx-1.7,y-2),1.6,highlight,None)
    for side in (-1,1):
        c.line(curve([(cx+side*7,y-7),(cx+side*8,y),(cx+side*5,y+9)]),highlight,.85)
        c.oval((cx+side*5.2,y+9),2.3,3.1,shade,highlight,.7)
    # The paper label uses the volcano and bubbles as its maker's mark.
    y=top+H*.70
    c.box((cx,y),12,10,'#ecdcad','#735b47',.9,r=2)
    c.poly([(cx-9,y+3),(cx-3,y-5),(cx+1,y-2),(cx+4,y-4),(cx+9,y+3)],'#ad6d48',None)
    c.line([(cx-3,y-4),(cx,y-2),(cx+2,y-3)],'#f7e1a9',.8)
    for dx,dy in ((0,-7),(4,-6),(-5,-7)):
        c.disk((cx+dx,y+dy),1.1,'#54847a',None)
    c.line([(cx-8,y+6),(cx+8,y+6)],'#986b4f',.8)
    im.alpha_composite(c.finish())
    return im


def siphon(size):
    # A heavy ribbed glass bottle with a removable metal valve head.
    spec=GlassSpec(size,((0,.23),(.09,.23),(.16,.36),(.28,.72),(.40,.86),(.92,.82),(1,.70)),
                   '#69b5b2','#3d7778','#d8fcf0',bubbles=True)
    im=draw_glass(spec)
    c=Canvas(size);cx=size[0]/2
    for i in range(5):
        x=cx-14+i*7
        c.line(curve([(cx+(x-cx)*.7,39),(x,59),(x,83),(cx+(x-cx)*.85,97)]),'#579995',1.4)
        c.line(curve([(cx+(x-cx)*.7-1,40),(x-1,59),(x-1,83),(cx+(x-cx)*.85-1,96)]),'#ccf4df',.85)
    im.alpha_composite(c.finish())
    c=Canvas(size)
    pipe(c,cubic((cx+4,15),(cx+22,15),(cx+27,18),(cx+24,27)),5.5)
    c.box((cx,17),9,5.2,BRONZE[1],INK,1,r=1.8)
    c.box((cx,10),8.2,5,BRONZE[1],INK,1,r=2)
    c.line([(cx-6,7),(cx+5,7)],BRONZE[3],1)
    pipe(c,[(cx+3,7),(cx+18,5)],3.1)
    c.disk((cx+17,5),2.1,BRONZE[2],INK,.6)
    for x in range(int(cx)-6,int(cx)+7,3):
        c.line([(x,15),(x,20)],BRONZE[0],.85)
    return im,c.finish()


def candy_cluster(size, hue, rock, seed, tall):
    # Uneven sugar crystals grow in rhombohedral masses on a sugary crust.
    w,h=size; rng=Random(seed);layers=[matrix(size,rock,seed)]
    grains = [(w*.27,h-12,21,h*.44,-34), (w*.50,h-11,34,h*(.76 if tall else .60),4),
              (w*.68,h-11,25,h*.50,24),(w*.18,h-8,15,h*.28,-25),
              (w*.57,h-8,19,h*.39,-13),(w*.82,h-8,13,h*.24,20),
              (w*.34,h-8,14,h*.20,14),(w*.68,h-8,10,h*.18,-32)]
    for i,(x,y,gw,gh,angle) in enumerate(grains):
        c=Canvas(size)
        prism(c,Grain(x,y,gw,gh,angle,rng.uniform(.02,.14)),hue,seed+i,habit='rhomb')
        # Sugar has irregular cleavage and small specular inclusions.
        # Keep these marks on a single facet and transform with the grain.
        def q(u,v):
            dx,dy=rotate_point((u*gw,v*gh),angle)
            return x+dx,y+dy
        c.poly([q(-.43,-.62),q(-.18,-.55),q(-.08,-.45),q(-.44,-.48)],
               tint(hue,'#fff4d6',.40),None)
        c.line([q(-.41,-.60),q(-.16,-.54),q(-.09,-.46)],tint(hue,'#fff9e8',.69),.65)
        for u,v in ((-.29,-.30),(-.15,-.37),(.14,-.19)):
            px,py=q(u,v)
            c.disk((px,py),.62,tint(hue,'#fff9e8',.62),None)
        layers.append(c.finish())
    # The small sugar grains form a separate brittle crust layer.
    c=Canvas(size)
    for i in range(27):
        x=rng.uniform(w*.17,w*.84);y=rng.uniform(h-13,h-5);r=rng.uniform(1.2,3.4)
        pts=[(x-r,y),(x-r*.65,y-r),(x+r*.3,y-r*1.4),(x+r,y-r*.2),(x+r*.5,y+r*.4)]
        c.poly(pts,tint(hue,'#fff0d0',rng.uniform(.18,.65)),tint(hue,'#654c43',.4),.65)
        c.poly([pts[0],pts[1],pts[2],(x,y-.4)],tint(hue,'#fff9e8',.72),None)
    layers.append(c.finish())
    return tuple(layers)


ART = {
    'noodle_pasta_extruder': PropArt((120,110),partial(extruder,(120,110)),'metal',True),
    'noodle_pasta_merchant_display': PropArt((144,104),partial(market_display,(144,104)),'wood',True),
    'noodly_votive_stone': PropArt((80,96),partial(votive,(80,96),False),'stone',True),
    'noodly_votive_bronze': PropArt((80,96),partial(votive,(80,96),True),'metal',True),
    'noodly_ceremonial_colander': PropArt((112,94),partial(colander,(112,94)),'metal',True),
    'noodle_soda_siphon': PropArt((84,110),partial(siphon,(84,110)),'glass',True),
    'noodle_rock_candy_amber': PropArt((108,88),partial(candy_cluster,(108,88),'#d99c48','#ac8058',55,False),'crystal',True),
    'noodle_rock_candy_cherry': PropArt((112,108),partial(candy_cluster,(112,108),'#d66381','#a05c63',56,True),'crystal',True),
}
BOTTLES = {
    'noodle_codd_bottle_aqua': ((56,102),'#71bcae','#397e79','#d6f8e9'),
    'noodle_codd_bottle_amber': ((56,102),'#cf9c54','#99602f','#ffe9ac'),
}
TARGETS = targets(ART)
for i,(name,(size,hue,shade,highlight)) in enumerate(BOTTLES.items()):
    TARGETS[name] = partitioned_recipe(name,size,partial(codd_bottle,size,hue,shade,highlight),
                                       highlight,seed=820+i,count=7)
