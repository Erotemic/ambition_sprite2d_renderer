"""Flat ceremonial pasta elevations for the Noodly Temple nave.

All reliefs use frontal profiles. Scene placement supplies depth. The shrine
image is a decorative depiction, not a new actor or a boss design.
"""
from math import cos, sin, pi
from random import Random
from PIL import ImageChops

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import targets
from ._noodle_flat_art import arc, rect, line2, clip, flat_art, emblem
from ._scenery_surface_art import curve

DOUGH = ('#8e6d40','#c4a064','#e4c98f','#f8e7b6')
DARK = ('#463d36','#71614b','#a69770','#d4c49d')
GILT = ('#816039','#b38b46','#e1ba69','#ffe6a0')
TEAL = ('#273e40','#426365','#74908a','#a5b8a1')
CREAM = ('#ab9164','#d1bb8b','#ebdab0','#fff0cc')


def rounded(c,x,y,w,h,fill,edge=None,sw=1):
    r=min(w,h)*.16
    p=curve([(x+r,y),(x+w-r,y),(x+w,y),(x+w,y+r),(x+w,y+h-r),(x+w,y+h),(x+w-r,y+h),(x+r,y+h),(x,y+h),(x,y+h-r),(x,y+r),(x,y)],closed=True)
    c.poly(p,fill,edge,sw)


def tile(c,x,y,w,h,pal=DOUGH):
    # Crimped pasta margin around the raised filling, in elevation.
    p=[]
    for i in range(64):
        t=2*pi*i/64;d=max(abs(cos(t)),abs(sin(t)))
        r=1+.035*cos(24*t)
        p.append((x+w*.5*r*cos(t)/d,y+h*.5*r*sin(t)/d))
    c.poly(p,pal[1],pal[0],1)
    rounded(c,x-w*.34,y-h*.31,w*.68,h*.62,pal[2],pal[0],.8)
    c.line([(x-w*.25,y-h*.23),(x+w*.22,y-h*.23)],pal[3],1.3)


def stripe(c, x0, x1, y, h, pal=DOUGH):
    rect(c,x0,y,x1,y+h,pal[1],pal[0],1)
    c.line([(x0+2,y+2),(x1-2,y+2)],pal[3],1.5)
    c.line([(x0+2,y+h-2),(x1-2,y+h-2)],pal[0],1.3)


def portal(c):
    """A single frontal arch frame with clear opening and integrated piers."""
    w,h=c.size;cx=w/2;cy=282;rx=w/2-24;ry=cy-21;th=61
    outer=arc(cx,cy,rx,ry,pi,2*pi,100)
    inner=arc(cx,cy,rx-th,ry-th,pi,2*pi,100)
    base=h-16
    shape=[(cx-rx,base)]+outer+[(cx+rx,base),(cx+rx-th,base)]+inner[::-1]+[(cx-rx+th,base)]
    c.poly(shape,DOUGH[1],DARK[0],2)
    # Individual pasta voussoirs follow the plane of the arch.
    for j in range(19):
        t0=pi+j*pi/19+.009;t1=pi+(j+1)*pi/19-.009
        p=arc(cx,cy,rx-7,ry-7,t0,t1,12)+arc(cx,cy,rx-th+8,ry-th+8,t1,t0,12)
        c.poly(p,DOUGH[2] if j%3 else CREAM[2],DOUGH[0],1)
        for k in range(3):
            f=(k+1)/4;t=t0+(t1-t0)*f
            c.line([(cx+(rx-th+14)*cos(t),cy+(ry-th+14)*sin(t)),(cx+(rx-15)*cos(t),cy+(ry-15)*sin(t))],DOUGH[1],1.5)
    for radii,ww in (((rx-1,ry-1),5),((rx-10,ry-10),3),((rx-th+3,ry-th+3),6)):
        line2(c,arc(cx,cy,*radii,pi,2*pi,96),ww,GILT)
    for sign in (-1,1):
        x=cx+sign*(rx-th/2);l=x-th/2;r=x+th/2
        for y in range(cy+15,base-34,36):
            tile(c,x,y,th-16,27)
        for dx in (-th*.43,th*.43):line2(c,[(x+dx,cy),(x+dx,base-14)],3.5,GILT)
        stripe(c,l-3,r+3,cy-3,14,GILT)
        stripe(c,l-5,r+5,base-24,12,GILT)
        stripe(c,l-7,r+7,base-12,11,DOUGH)
    # The top emblem is mounted to the face, not an extruded keystone.
    emblem(c,cx,44,17,GILT)
    # Pressed farfalle in selected voussoirs establish the pasta motif.
    for j in (2,5,13,16):
        t=pi+(j+.5)*pi/19
        x=cx+(rx-th*.49)*cos(t);y=cy+(ry-th*.49)*sin(t)
        # Rotate only within the flat drawing plane.
        a=t+pi/2
        def p(u,v):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
        shape=[p(-15,-9),p(-8,-6),p(0,-2),p(8,-6),p(15,-9),p(15,9),p(8,6),p(0,2),p(-8,6),p(-15,9)]
        c.poly(shape,CREAM[2],DOUGH[0],.85)
        for sign in (-1,1):
            for i in (-1,0,1):c.line([p(sign*3,i*.8),p(sign*11,i*5)],DOUGH[1],1)
        c.poly([p(-2,-4),p(2,-4),p(2,4),p(-2,4)],GILT[1],GILT[0],.7)


def column(c):
    """Dry rigatoni shaft with stepped frontal capital and pedestal."""
    w,h=c.size;x=w/2;l=23;r=w-23
    rect(c,l,46,r,h-51,DOUGH[2],DOUGH[0],1.8)
    for k in range(8):
        xx=l+5+(r-l-10)*k/7
        c.line([(xx,49),(xx,h-54)],DOUGH[1],3.4)
        c.line([(xx+2,49),(xx+2,h-54)],DOUGH[3],1.4)
    # Broad seams distinguish finite pasta segments.
    for yy in (h*.38,h*.67):
        stripe(c,l-3,r+3,yy,8,GILT)
    for a,b,y,hh in ((12,w-12,15,14),(17,w-17,30,13),(l-4,r+4,43,10),
                     (l-5,r+5,h-57,12),(15,w-15,h-44,15),(10,w-10,h-28,14),(8,w-8,h-14,7)):
        stripe(c,a,b,y,hh,GILT if hh<13 else DOUGH)
    tile(c,x,36,25,19,CREAM)
    tile(c,x,h-35,34,19,CREAM)



def balustrade(c):
    """Two breadsticks between frontal pasta-masonry posts."""
    w,h=c.size
    left,right=22,w-22
    # The rail and the two post bases are in the same elevation plane.
    for y in (38,58):
        c.line([(left,y),(right,y)],DOUGH[0],12)
        line2(c,[(left,y),(right,y)],9,DOUGH)
        for x in range(left+11,right-4,13):
            c.line([(x-2,y+3),(x+2,y-3)],DOUGH[0],.8)
            c.line([(x-.6,y+3),(x+3.4,y-3)],DOUGH[3],.6)
    for x in (left,right):
        rect(c,x-10,24,x+10,h-18,TEAL[1],DARK[0],1.2)
        for y in (34,46,58,70):
            c.line([(x-9,y),(x+9,y)],TEAL[0],.8)
            c.line([(x-9,y+1),(x+9,y+1)],TEAL[2],.7)
        for dx in (-6,6):
            c.line([(x+dx,31),(x+dx,h-20)],TEAL[2],1.5)
        stripe(c,x-16,x+16,15,8,GILT)
        stripe(c,x-13,x+13,23,6,TEAL)
        stripe(c,x-13,x+13,h-22,7,TEAL)
        stripe(c,x-16,x+16,h-15,7,GILT)
        tile(c,x,35,12,11,CREAM)

def rose_window(c, x, y):
    """Set the Flying Spaghetti Monster in a ring of cut glass."""
    lead = '#473552'
    glass = ('#5ed7d4', '#438ac1', '#8275bf', '#e67c71')
    c.disk((x,y), 143, GILT[2], lead, 4)
    def point(r, a):
        return x + r*cos(a), y + r*sin(a)
    for i in range(24):
        a = i*pi/12
        b = (i+1)*pi/12
        mid = (a+b)/2
        c.poly([point(65,a), point(133,a), point(138,mid), point(133,b),
                point(65,b)], glass[i%4], lead, 3)
        c.poly([point(82,mid), point(110,a), point(129,mid), point(110,b)],
               '#ffda80' if i%2 else '#ffefb9', lead, 2)
        c.disk(point(110,mid), 4, '#ce6054', lead, 1)
    c.disk((x,y), 94, '#2f617e', lead, 4)
    c.disk((x,y), 88, '#4895a7', '#ffdf86', 3)
    for side in (-1,1):
        def strand(points):
            path = curve([(x+side*dx,y+dy) for dx,dy in points])
            c.line(path, lead, 13)
            c.line(path, '#ffdd75', 7)
        strand([(16,-8),(36,-30),(29,-53)])
        c.disk((x+side*29,y-53), 14, '#fff9d5', lead, 4)
        c.disk((x+side*26,y-51), 6, lead, None)
        for dx, dy in ((0,0),(26,-14),(52,-34)):
            strand([(5,0),(dx+8,28+dy),(dx-2,51+dy),(dx+16,64+dy)])
        strand([(0,0),(32,-24),(52,-18),(73,0)])
        c.disk((x+side*23,y-5), 22, '#d45935', lead, 4)
        c.disk((x+side*23-6,y-12), 6, '#ffad62', None)
        strand([(0,9),(22,19),(46,10),(67,-14)])
    c.disk((x,y+9), 7, '#ffdd75', None)


def arch_panel(c):
    """Pasta mosaic wall panel for the rear of a chapel or alcove."""
    w,h=c.size;x=w/2;cy=120;rx=x-14;ry=cy-12;b=h-12
    outline=[(x-rx,b)]+arc(x,cy,rx,ry,pi,2*pi,64)+[(x+rx,b)]
    c.poly(outline,TEAL[0],DARK[0],2)
    inside=[(x-rx+12,b-12)]+arc(x,cy,rx-12,ry-12,pi,2*pi,64)+[(x+rx-12,b-12)]
    d=Canvas(c.size,super_scale=c.s);rng=Random(35)
    for y in range(18,h-8,20):
        for xx in range(-8,w,22):
            q=xx+(11 if y//20%2 else 0);pal=TEAL if rng.random()<.83 else DARK
            rounded(d,q,y,20,18,pal[1] if rng.random()<.65 else pal[0],pal[0],.7)
            d.line([(q+3,y+2),(q+16,y+2)],pal[2],.7)
    clip(c,d,inside)
    rose_window(c,x,193)
    line2(c,outline,4.5,GILT)
    line2(c,inside,3.2,DOUGH)
    stripe(c,x-rx+4,x+rx-4,b-20,14,GILT)


def colander_window(c):
    """Perforated ceremonial colander screen; holes are transparent."""
    w,h=c.size;x,y=w/2,h/2;r=min(w,h)/2-16
    c.disk((x,y),r,TEAL[1],GILT[0],2)
    c.line(arc(x,y,r-4,r-4,0,2*pi,160),GILT[2],7)
    c.line(arc(x,y,r-11,r-11,0,2*pi,160),GILT[0],2)
    mask=Canvas(c.size,super_scale=c.s)
    for rr,n,sz in ((r*.27,6,7),(r*.49,10,8),(r*.72,14,8)):
        for i in range(n):
            t=2*pi*(i+.5*(n%3))/n;a=x+rr*cos(t);b=y+rr*sin(t)
            c.disk((a,b),sz+2,GILT[2],GILT[0],1)
            mask.disk((a,b),sz,'#ffffff',None)
    c.disk((x,y),12,GILT[2],GILT[0],1.5)
    mask.disk((x,y),8,'#ffffff',None)
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),mask.image.getchannel('A')))


def shrine_relief(c):
    """A frontal bas-relief, carved from one continuous slab of stone."""
    from ._noodle_fsm_relief import paint_fsm_relief
    paint_fsm_relief(c)


def altar(c):
    """Frontal ceremonial table with a pasta-sheet lip and stamped panels."""
    w,h=c.size;x=w/2;b=h-10
    rect(c,24,24,w-24,b-13,TEAL[0],DARK[0],1.6)
    for i in range(5):
        xx=47+i*(w-94)/4;tile(c,xx,h*.53,43,43,CREAM)
        emblem(c,xx,h*.53,9,GILT)
    for yy,hh in ((16,9),(25,7),(b-17,7),(b-9,8)):
        stripe(c,12,w-12,yy,hh,DOUGH)
    for xx in (29,w-29):
        stripe(c,xx-7,xx+7,34,b-54,GILT)


def banner(c):
    """A flat hanging textile with embroidered pasta motifs."""
    w,h=c.size;x=w/2
    p=[(18,26),(w-18,26),(w-18,h-40),(x,h-12),(18,h-40)]
    c.poly(p,TEAL[0],GILT[0],1.5)
    for dx in (23,w-23):c.line([(dx,29),(dx,h-41)],GILT[2],2.2)
    c.line([(24,h-44),(x,h-20),(w-24,h-44)],GILT[2],2)
    for j in range(4):
        line2(c,curve([(x-23,77+j*8),(x-7,68+j*8),(x+8,81+j*8),(x+23,73+j*8)]),3.7,DOUGH)
    c.line(arc(x,116,27,15,0,pi,48),GILT[2],3)
    c.line([(x-27,116),(x+27,116)],GILT[2],2)
    for j in (-1,1):c.disk((x+j*15,53),5,GILT[2],GILT[0],1)
    stripe(c,10,w-10,15,9,GILT)
    for xx in (12,w-12):c.disk((xx,19),5,GILT[2],GILT[0],1)


def votive(c):
    """Small row of dry-pasta offering bowls and golden wax lights."""
    w,h=c.size;b=h-10
    for i,(x,r,ht) in enumerate(((26,16,20),(w*.5,19,22),(w-26,16,24))):
        # Front silhouette, straight rim; no ellipse suggesting a top face.
        c.poly([(x-r,b-15),(x+r,b-15),(x+r*.62,b-2),(x-r*.62,b-2)],DOUGH[1],DOUGH[0],1)
        stripe(c,x-r-1,x+r+1,b-18,5,CREAM)
        rect(c,x-5,b-19-ht,x+5,b-19,CREAM[2],DOUGH[0],.7)
        c.line([(x,b-19-ht),(x,b-23-ht)],DARK[0],1)
        c.poly(curve([(x,b-23-ht),(x-4,b-29-ht),(x,b-39-ht),(x+4,b-29-ht)],closed=True),'#f4bb57',GILT[0],.7)
        c.disk((x,b-27-ht),2.1,'#fff1b0',None)


def base(c):
    """Long continuous pasta-brick wall for the sanctuary walking edge."""
    w,h=c.size;left=12;right=w-12;bottom=h-10
    rect(c,left,12,right,bottom,DOUGH[1],DARK[0],1.8)
    # Flat horizontal courses of baked pasta, not a receding floor.
    for row,y in enumerate(range(37,h-21,30)):
        for x in range(left+23,right-19,46):
            xx=x+(23 if row%2 else 0)
            if xx+20>=right:continue
            tile(c,xx,y,39,24,CREAM if row%2 else DOUGH)
    stripe(c,left-2,right+2,12,10,GILT)
    stripe(c,left-2,right+2,22,5,CREAM)
    # A narrow pressed rotelle course below the walk edge.
    for x in range(left+21,right-15,46):
        y=37;r=8
        c.line(arc(x,y,r,r,0,2*pi,36),GILT[0],1.8)
        for i in range(6):
            t=2*pi*i/6
            c.line([(x,y),(x+(r-1)*cos(t),y+(r-1)*sin(t))],GILT[0],1.2)
        c.disk((x,y),2,GILT[2],None)
    stripe(c,left-2,right+2,bottom-9,9,DOUGH)


GROUPS=(
 ('noodle_sanctuary_monumental_arch',(720,520),portal,'middle'),
 ('noodle_sanctuary_rigatoni_column',(124,410),column,'middle'),
 ('noodle_sanctuary_breadstick_balustrade',(208,94),balustrade,'middle'),
 ('noodle_sanctuary_mosaic_panel',(370,400),arch_panel,'backdrop'),
 ('noodle_sanctuary_colander_window',(208,208),colander_window,'middle'),
 ('noodle_sanctuary_deity_relief',(344,306),shrine_relief,'middle'),
 ('noodle_sanctuary_altar',(340,120),altar,'middle'),
 ('noodle_sanctuary_banner',(108,210),banner,'middle'),
 ('noodle_sanctuary_votives',(136,84),votive,'middle'),
 ('noodle_sanctuary_pasta_foundation',(720,180),base,'middle'),
)
ART={name:flat_art(size,draw,'food') for name,size,draw,role in GROUPS}
ROLES={name:role for name,size,draw,role in GROUPS}
TARGETS=targets(ART)
