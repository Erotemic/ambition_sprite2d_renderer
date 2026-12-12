"""Static kitchen props: projected solid geometry, material lighting, and detail.

The source frame sizes and target IDs are retained. Each item is painted in a
common local coordinate system, then fitted to its own frame and ground anchor.
No detached ground shadows or gameplay hazard behavior are baked into the art.
"""
from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
from random import Random

from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, cubic, curve, surface
from .noodle_utensils import draw_colander as held_colander, draw_tongs as held_tongs, TONG_OPEN

INK = '#29313a'
STEEL = ('#46525e', '#889ca6', '#c9d6d7', '#f9f8e9')
DARK_STEEL = ('#293640', '#485b65', '#83959b', '#d1dcd7')
CAST = ('#252d34', '#414e53', '#647579', '#a5b1ac')
INTERIOR = ('#26343e', '#445863', '#879b9e', '#c3d0c9')
BRASS = ('#75502f', '#ad7d43', '#d8b36e', '#fff1ba')
COPPER = ('#663d30', '#a75d3c', '#d89160', '#ffc79b')
WOOD = ('#563b2c', '#97643f', '#c99865', '#f0c990')
CUTTING = ('#795033', '#b58150', '#dfb77c', '#f9dbac')
BAMBOO = ('#785031', '#b08349', '#e0b46f', '#f7dda2')
CERAMIC = ('#38606a', '#66969e', '#b1cfcb', '#f0f3db')
CREAM = ('#9b9b8c', '#c9c8b6', '#eee9d6', '#fff9e9')
RED = ('#713a3a', '#ae544c', '#dc8170', '#f8c7a2')
GLASS = ('#273c47', '#426574', '#74a5b0', '#d3e6df')
STONE = ('#475450', '#77827b', '#acb5a5', '#d6dbcc')
ONION = ('#946d48', '#d5b47e', '#f1dfb1', '#fff6d7')
GOLD = ('#9c5826', '#d3a045', '#f0c971', '#fff0aa')
RICE = ('#d0bb97', '#e9ddc4', '#fff4df', '#fffdf1')
SALMON = ('#a74f3e', '#d87756', '#f4a07b', '#ffcfab')
NORI = ('#20332b', '#3f5846', '#6f8759', '#a9b98c')
GREEN = ('#435e37', '#6b904e', '#a5bb70', '#e4e5a9')


def arc(x,y,rx,ry,a=0,b=2*pi,n=60):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def paint(c,pts,pal,kind='metal',edge=INK,width=1.2,seed=0):
    mask=surface(c,pts,pal,kind=kind,seed=seed)
    if edge:
        c.line(pts,edge,width,closed=True)
    return mask


def oval(c,x,y,rx,ry,pal,kind='shell',edge=INK,width=1.2,seed=0):
    return paint(c,arc(x,y,rx,ry),pal,kind,edge,width,seed)


def rounded(x,y,w,h,r):
    pts=[]
    for cx,cy,a in ((x+w-r,y+r,-pi/2),(x+w-r,y+h-r,0),
                    (x+r,y+h-r,pi/2),(x+r,y+r,pi)):
        pts.extend(arc(cx,cy,r,r,a,a+pi/2,10))
    return pts


def box(c,x,y,w,h,pal,r=3,kind='metal',edge=INK,width=1.2):
    return paint(c,rounded(x,y,w,h,r),pal,kind,edge,width)


def path(c,pts,pal,w,shine=True):
    """Rounded metal/wood rod, using a continuous outline and specular stripe."""
    c.line(pts,INK,w+2)
    c.line(pts,pal[1],w)
    c.line([(x,y-.20*w) for x,y in pts],pal[2],max(.8,w*.36))
    if shine:
        c.line([(x,y-.29*w) for x,y in pts],pal[3],max(.55,w*.12))


def rod(c,a,b,r,pal):
    ax,ay=a; bx,by=b
    dx,dy=bx-ax,by-ay
    angle=atan2(dy,dx)
    pts=arc(bx,by,r,r,angle-pi/2,angle+pi/2,18)+arc(ax,ay,r,r,angle+pi/2,angle+3*pi/2,18)
    paint(c,pts,pal,'metal' if pal in (STEEL,DARK_STEEL,BRASS,CAST) else 'shell')
    n=(-sin(angle),cos(angle))
    c.line([(ax+n[0]*r*-.42,ay+n[1]*r*-.42),(bx+n[0]*r*-.42,by+n[1]*r*-.42)],pal[3],max(.7,r*.28))


def rivet(c,x,y,r=2):
    c.disk((x,y),r,STEEL[0],INK,.65)
    c.disk((x-.25,y-.35),r*.72,STEEL[2],None)
    c.disk((x-.65,y-.75),r*.29,STEEL[3],None)


def erase(c,pts):
    mask=Canvas(c.size,super_scale=c.s)
    mask.poly(pts,'white',None)
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),mask.image.getchannel('A')))


def fit_frame(im,size):
    """Preserve aspect ratio and the existing foot-anchor convention."""
    if not im.getbbox():
        raise ValueError('Empty kitchen sprite')
    im=im.crop(im.getbbox())
    w,h=size
    factor=min((w-8)/im.width,(h-9)/im.height,1.0)
    im=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
    im=im.crop(im.getbbox())  # Resampling can remove a faint edge pixel.
    out=Image.new('RGBA',size)
    out.alpha_composite(im,((w-im.width)//2,h-4-im.height))
    return out


def prop(size,material,draw_fn):
    def layers():
        c=Canvas((128,104),super_scale=4)
        draw_fn(c,128,104)
        return (fit_frame(c.finish(),size),)
    return PropArt(size,layers,material)


def reused(size,material,draw_fn):
    return PropArt(size,lambda:(fit_frame(draw_fn(),size),),material)


# Vessels: the body has a real front contour and separately projected mouth.

def handle_loop(c,x,y,side,pal=STEEL):
    pts=cubic((x,y-5),(x+side*18,y-17),(x+side*18,y+18),(x,y+12))
    path(c,pts,pal,5.4)


def bowl_body(c,x,y,rx,ry,depth,bottom_ratio,pal,inside=INTERIOR):
    bottom_y=y+depth
    br=rx*bottom_ratio
    # Visible shell joins the two rim endpoints around the lower profile.
    pts=[(x-rx,y),(x-rx*.98,y+depth*.25)]
    pts+=cubic((x-rx*.98,y+depth*.25),(x-rx*.92,y+depth*.72),(x-br*1.25,bottom_y),(x-br,bottom_y))[1:]
    pts+=arc(x,bottom_y,br,max(3,ry*.36),pi,0,26)
    pts+=cubic((x+br,bottom_y),(x+br*1.25,bottom_y),(x+rx*.92,y+depth*.72),(x+rx*.98,y+depth*.25))[1:]
    pts.append((x+rx,y))
    paint(c,pts,pal,'shell' if pal==CERAMIC else 'metal')
    # A recessed mouth, surrounded by a rolled rim.
    oval(c,x,y,rx,ry,pal,'metal')
    oval(c,x,y+.2,rx-3,ry-2.2,inside,'shell',edge=inside[0],width=1.0)
    c.line(arc(x,y,rx-1.3,ry-1,pi+.13,2*pi-.12),pal[3],1.5)
    c.line(arc(x,y,rx-1.0,ry-1,.08,pi-.08),pal[2],2.0)
    c.line(arc(x,y+.6,rx-1.6,ry-1.4,.14,pi-.14),pal[3],.75)
    c.line(arc(x,bottom_y,br*.96,max(2,ry*.30),.2,pi-.2),pal[0],1.0)


def stockpot(c,w,h):
    x,y=64,26
    handle_loop(c,23,38,-1); handle_loop(c,105,38,1)
    bowl_body(c,x,y,41,15,63,.94,STEEL)
    # Thick rolled base band, not a detached ellipse.
    c.line(arc(x,86,38,7,.06,pi-.06),STEEL[0],4.1)
    c.line(arc(x,85,38,6.2,.12,pi-.12),STEEL[2],1.5)
    for xx in (28,100):
        rivet(c,xx,42,2.0); rivet(c,xx,52,2.0)
    c.line(cubic((35,47),(33,59),(34,70),(37,80)),STEEL[3],1.45)
    c.line(cubic((88,48),(91,59),(90,71),(88,79)),STEEL[1],1.1)


def lid(c,w,h):
    oval(c,64,59,49,18,STEEL,'metal')
    pts=arc(64,57,47,15,0,pi)+cubic((17,57),(20,37),(107,37),(111,57))
    paint(c,pts,STEEL,'metal')
    c.line(arc(64,58,46,15,.12,pi-.12),STEEL[3],1.7)
    oval(c,64,46,12,4,STEEL,'metal')
    box(c,55,30,18,16,CAST,r=6)
    c.line([(59,33),(69,33)],CAST[3],1.0)
    rivet(c,88,49,1.6)


def pan(c,w,h,kind='fry',oil=False):
    x,y=43,40
    if kind=='wok':
        x,y=49,36; rx,ry,depth,ratio=34,17,43,.33
        path(c,cubic((17,38),(7,31),(7,53),(17,48)),STEEL,4.7)
        pal=CAST; inside=INTERIOR
    elif kind=='sauce':
        rx,ry,depth,ratio=33,14,46,.92
        pal=COPPER; inside=INTERIOR
    else:
        rx,ry,depth,ratio=36,18,15,.82
        pal=CAST; inside=CAST
    # Tang attached to outer wall and a shaped, riveted grip.
    rod(c,(x+rx-4,y+7),(92,y-2),4,STEEL)
    rod(c,(92,y-2),(117,y-12),5.4,WOOD if kind=='wok' else CAST)
    oval(c,117,y-12,2.8,1.4,CAST,edge=INK)
    bowl_body(c,x,y,rx,ry,depth,ratio,pal,inside)
    for dy in (7,13):
        rivet(c,x+rx-5,y+dy,1.6)
    if kind=='sauce':
        c.line(arc(x,y+depth-2,rx*.9,5,.12,pi-.12),COPPER[3],1.4)
    if oil:
        oval(c,x,y,rx-6,ry-5,GOLD,'shell',edge=GOLD[0],width=.7)
        rng=Random(20)
        for i in range(15):
            a=rng.random()*2*pi; r=rng.random()**.5
            bx=x+(rx-9)*r*cos(a); by=y+(ry-7)*r*sin(a)
            c.oval((bx,by),1.8,.9,GOLD[3],GOLD[1],.4)
        for i,xx in enumerate((24,43,61)):
            steam(c,xx,y-6,21+i%2*7,3.0)


def saucepan(c,w,h): pan(c,w,h,'sauce')
def frying(c,w,h): pan(c,w,h)
def wok(c,w,h): pan(c,w,h,'wok')
def sizzling(c,w,h): pan(c,w,h,oil=True)


def kettle(c,w,h):
    x,y=59,62
    # Arched, continuous handle with visibly attached brackets.
    pts=cubic((23,45),(18,-3),(98,-3),(94,46))
    path(c,pts,CAST,7)
    # Spout narrows from the body to a rolled open lip.
    spout=curve([(83,69),(99,57),(111,34),(122,31),(119,24),(105,26),(94,42),(83,45)],closed=True)
    paint(c,spout,COPPER)
    oval(c,115,28,7.5,3.5,STEEL,'metal')
    oval(c,115,28,5,1.7,CAST,edge=INK,width=.65)
    oval(c,x,61,40,32,COPPER,'metal')
    c.line(arc(x,62,37,28,.18,pi-.18),COPPER[0],1.8)
    c.line(cubic((27,51),(23,64),(32,80),(44,85)),COPPER[3],1.6)
    oval(c,x,32,25,8,STEEL,'metal')
    box(c,x-7,19,14,12,CAST,r=5)
    for xx in (24,93):
        oval(c,xx,46,5,7,STEEL,'metal'); rivet(c,xx,45,2)


def mixing_bowl(c,w,h):
    bowl_body(c,64,36,48,21,52,.36,CERAMIC,CREAM)
    c.line(arc(64,52,42,15,.12,pi-.12),'#315a68',2.0)
    c.line(arc(64,55,40,15,.15,pi-.15),'#d7e9d6',1.1)
    c.line(arc(64,75,25,9,.2,pi-.2),CERAMIC[0],1.4)


# Tools: continuous silhouettes, material bevels, and plausible joints.

def wooden_handle(c,a,b,r=6):
    rod(c,a,b,r,WOOD)
    ax,ay=a; bx,by=b
    for t in (.25,.70):
        rivet(c,ax+(bx-ax)*t,ay+(by-ay)*t,1.65)


def knife(c,w,h):
    wooden_handle(c,(13,64),(41,58),7.2)
    # Curved cutting edge, thin spine and pointed tip, with a forged bolster.
    pts=[(42,43),(110,29),(120,30)]
    pts+=cubic((120,30),(110,43),(96,55),(80,61))[1:]
    pts+=[(44,70),(43,60)]
    paint(c,pts,STEEL)
    bevel=[(44,66),(80,57),(105,44),(120,30),(110,44),(80,63),(44,70)]
    paint(c,bevel,STEEL,'shell',edge=None)
    c.line([(48,45),(104,34),(115,32)],STEEL[3],1.3)
    c.line([(44,70),(80,61),(104,49)],'#f9f8ed',1.1)
    paint(c,[(39,44),(47,43),(49,68),(42,70),(38,63)],DARK_STEEL)


def cleaver(c,w,h):
    wooden_handle(c,(14,64),(46,62),7)
    pts=[(45,24),(115,24),(119,30),(117,76),(46,78),(43,72)]
    paint(c,pts,STEEL)
    paint(c,[(46,67),(117,65),(117,76),(46,78)],(STEEL[1],STEEL[2],STEEL[3]),'shell',edge=None)
    c.line([(48,27),(112,27)],STEEL[3],1.35)
    c.line([(48,77),(115,75)],STEEL[3],1.2)
    c.oval((105,35),4,4,STEEL[0],INK,.9)
    erase(c,arc(105,35,2.6,2.6))
    c.line(arc(105,35,4,4,0,pi),STEEL[3],.75)


def spatula(c,w,h):
    wooden_handle(c,(12,68),(42,61),6)
    rod(c,(40,60),(70,52),3.3,STEEL)
    pts=[(66,42),(106,22),(118,26),(123,64),(82,80),(72,71)]
    paint(c,pts,STEEL)
    # The three slots are actual apertures with a raised lip.
    for a,b in (((80,46),(91,66)),((90,40),(101,60)),((100,34),(111,54))):
        c.line([a,b],STEEL[0],5.0)
        c.line([(a[0]-1,a[1]+1),(b[0]-1,b[1]+1)],STEEL[3],1.0)
        ax,ay=a; bx,by=b
        angle=atan2(by-ay,bx-ax)
        erase(c,arc(bx,by,1.6,1.6,angle-pi/2,angle+pi/2,14)+arc(ax,ay,1.6,1.6,angle+pi/2,angle+3*pi/2,14))
    c.line([(82,78),(120,63)],STEEL[3],1.5)


def ladle(c,w,h):
    # Long curved handle, then dished spoon shell.
    path(c,cubic((12,33),(40,25),(68,39),(92,57)),STEEL,5.1)
    oval(c,12,33,4,5,STEEL,'metal'); erase(c,arc(12,33,1.9,2.6))
    bowl_body(c,99,61,23,12,19,.52,STEEL,INTERIOR)
    c.line(arc(99,62,18,8,pi+.3,2*pi-.4),STEEL[2],1.2)


def whisk(c,w,h):
    wooden_handle(c,(12,57),(41,57),7.5)
    box(c,37,48,16,18,STEEL,r=5)
    # Rounded balloon wires, not straight spokes.
    for extent in (23,15,7):
        pts=cubic((52,57),(73,57-extent*1.35),(115,57-extent),(120,57))
        pts+=cubic((120,57),(115,57+extent),(73,57+extent*1.35),(52,57))[1:]
        path(c,pts,STEEL,1.8)
    c.line([(52,55),(113,55)],STEEL[2],1.1)
    c.line([(42,51),(49,51)],STEEL[3],1.15)


def chopsticks(c,w,h):
    for ox,oy in ((0,0),(2,18)):
        a=(12+ox,63+oy); b=(117+ox,25+oy)
        dx,dy=b[0]-a[0],b[1]-a[1]; ll=hypot(dx,dy); nx,ny=-dy/ll,dx/ll
        pts=[(a[0]+nx*4,a[1]+ny*4),(b[0]+nx*1.15,b[1]+ny*1.15),
             (b[0]-nx*1.15,b[1]-ny*1.15),(a[0]-nx*4,a[1]-ny*4)]
        paint(c,pts,WOOD,'shell')
        for t in (.07,.115,.16):
            x,y=a[0]+dx*t,a[1]+dy*t
            c.line([(x+nx*3.4,y+ny*3.4),(x-nx*3.4,y-ny*3.4)],RED[2],2.0)
        c.line([(a[0]-nx*2,a[1]-ny*2),(b[0]-nx,b[1]-ny)],WOOD[3],.8)


def rolling_pin(c,w,h):
    # Side-on wooden cylinder: endcaps in a slanted projection.
    path(c,[(10,62),(32,55)],WOOD,8)
    path(c,[(91,39),(118,31)],WOOD,8)
    # The long barrel is a continuous cylinder, with no handle seams inside it.
    rod(c,(33,55),(93,39),15.0,CUTTING)
    c.oval((93,39),6,15,CUTTING[1],INK,1.0,angle=-.25)
    c.oval((93,39),3,10,CUTTING[2],None,angle=-.25)
    for offset in (-6,3,9):
        c.line(cubic((33,55+offset),(50,52+offset),(72,43+offset),(87,41+offset)),CUTTING[1],.75)
    c.line([(32,46),(84,33)],CUTTING[3],1.6)
    rivet(c,94,39,2.6)


def scraper(c,w,h):
    pts=[(18,44),(108,44),(101,84),(24,84)]
    paint(c,pts,STEEL)
    paint(c,[(24,76),(102,76),(101,84),(24,84)],(STEEL[1],STEEL[3]),'shell',edge=None)
    box(c,14,25,98,22,WOOD,r=8,kind='shell')
    c.line([(21,29),(104,29)],WOOD[3],1.1)
    for x in (30,94): rivet(c,x,38,2.3)
    c.line([(26,83),(100,83)],STEEL[3],1.3)


def board(c,w,h):
    # Broad working surface with thickness, chamfer and actual hanging hole.
    p=[(10,49),(36,21),(118,21),(121,28),(96,65),(10,65)]
    paint(c,[(10,65),(96,65),(121,28),(121,40),(97,77),(10,77)],CUTTING,'shell')
    paint(c,p,CUTTING,'shell')
    c.line([(12,52),(36,24),(114,24)],CUTTING[3],1.8)
    c.line([(13,63),(95,63),(118,30)],CUTTING[1],1.1)
    for i in range(5):
        y=30+i*6
        c.line(cubic((36-(y-30)*.76,y),(51,y-1),(82,y+1),(108-(y-30)*.58,y)),CUTTING[1],.65)
    oval(c,105,31,5,3.1,CUTTING,'shell')
    erase(c,arc(105,31,3.5,1.8))
    c.line([(12,69),(95,69)],CUTTING[3],.9)
    c.line([(15,74),(94,74)],CUTTING[0],.8)


def sushi_mat(c,w,h):
    # Separate bamboo slats stitched together, each with a cylindrical cross-section.
    for i in range(13):
        x=12+i*6.7
        rod(c,(x,72),(x+27,28),3.35,BAMBOO)
    for t in (.10,.47,.85):
        pts=[(12+i*6.7+27*t,72-44*t+sin(i*pi)*.4) for i in range(13)]
        path(c,pts,WOOD,1.25,False)
        for x,y in pts:
            c.line([(x-1.3,y+1.0),(x+1.3,y-1.0)],CREAM[2],.8)


# Machinery: actual intake/output, handles, supports, and visible working faces.

def block(c,x,y,w,h,dx,dy,pal,top=STEEL):
    """A rectangular solid with a visible top and right-hand return."""
    paint(c,[(x+w,y),(x+w+dx,y-dy),(x+w+dx,y+h-dy),(x+w,y+h)],pal,'shell')
    paint(c,[(x,y),(x+dx,y-dy),(x+w+dx,y-dy),(x+w,y)],top,'shell')
    box(c,x,y,w,h,pal,r=1.3)
    c.line([(x+1.5,y+1.5),(x+w-1.5,y+1.5)],pal[3],.9)


def dial(c,x,y,r=5,pal=CAST):
    oval(c,x,y,r,r,pal,'metal')
    c.line([(x,y),(x+r*.48,y-r*.52)],pal[3],1.4)


def tabletop_griddle(c,w,h):
    # Broad steel cooking plate, splash guard, two feet and front controls.
    for x in (23,96): rod(c,(x,80),(x,91),5,CAST)
    block(c,10,50,94,30,13,17,DARK_STEEL,STEEL)
    pts=[(13,47),(28,25),(116,25),(101,47)]
    paint(c,pts,CAST,'metal')
    c.line([(17,45),(100,45),(113,27)],STEEL[2],1.2)
    paint(c,[(28,25),(28,16),(116,16),(116,25)],STEEL)
    for x in (33,56,79): dial(c,x,66,5)
    c.disk((96,65),2.0,'#f4a85d',INK,.7)
    c.line([(13,76),(101,76)],STEEL[2],1.0)


def pasta_machine(c,w,h):
    block(c,18,29,78,46,12,12,STEEL)
    block(c,12,75,90,10,12,6,DARK_STEEL)
    # Feed rollers sit inside a visible opening, with an output sheet below.
    box(c,25,35,62,25,CAST,r=4)
    rod(c,(31,42),(80,42),5,STEEL)
    rod(c,(31,53),(80,53),5,STEEL)
    paint(c,[(33,57),(79,57),(75,72),(86,93),(38,93),(29,73)],ONION,'shell')
    c.line([(34,61),(78,61)],ONION[3],1.1)
    for x in (42,53,64,75):
        c.line([(x,66),(x-1,76),(x+6,91)],ONION[1],.65)
    # Crank with knurled wooden grip.
    oval(c,101,43,7,10,DARK_STEEL,'metal')
    path(c,[(102,43),(117,36),(119,53)],STEEL,3.6)
    rod(c,(119,53),(116,66),5,WOOD)
    for x,y in ((22,32),(92,33),(22,70),(91,70)): rivet(c,x,y,1.5)


def grinder(c,w,h):
    # Clamped base and feed hopper, barrel, screw plate and hand crank.
    path(c,[(38,66),(37,91),(63,91),(63,81)],CAST,7)
    path(c,[(53,96),(79,96)],STEEL,3.0)
    rod(c,(64,96),(64,83),2.8,STEEL)
    box(c,50,79,22,5,DARK_STEEL,r=2)
    paint(c,[(24,15),(72,15),(63,29),(55,34),(55,43),(40,43),(40,34),(30,28)],STEEL)
    oval(c,48,15,25,8,STEEL,'metal')
    oval(c,48,15,20,5,INTERIOR,'shell')
    # Rear crank passes behind the barrel.
    path(c,[(30,52),(13,57),(9,80)],STEEL,4)
    rod(c,(11,79),(22,82),5.0,WOOD)
    box(c,24,36,71,36,DARK_STEEL,r=13)
    oval(c,92,54,15,20,STEEL,'metal')
    oval(c,94,54,11,16,STEEL,'metal')
    for dy in (-9,-3,3,9):
        for dx in (-5,0,5):
            if (dx/9)**2+(dy/13)**2<1:
                c.disk((94+dx,54+dy),1.65,CAST[0],INK,.35)
    oval(c,94,54,2.2,3.0,BRASS,'metal')
    c.line([(32,42),(77,42)],STEEL[3],1.1)


def mortar(c,w,h):
    bowl_body(c,54,49,39,17,36,.64,STONE,CAST)
    # Pestle leans into the bowl, base visible inside the opening.
    rod(c,(55,52),(104,15),10,STONE)
    oval(c,105,15,8,7,STONE,'shell')
    c.line(cubic((65,44),(78,35),(90,25),(101,20)),STONE[3],1.2)
    c.line(arc(54,49,37,16,.1,pi-.1),STONE[2],2.0)
    rng=Random(122)
    for _ in range(45):
        x=rng.uniform(27,81); y=rng.uniform(65,80)
        if ((x-54)/34)**2+((y-65)/24)**2<.85:
            c.disk((x,y),rng.uniform(.35,.8),STONE[rng.choice((0,2))],None)


def steamer(c,w,h):
    x=64; rx=43; ry=13
    for top in (59,34):
        bowl_body(c,x,top,rx,ry,22,.99,BAMBOO,ONION)
        # Bent bamboo rings and cross-hatched side grain.
        for a in (0,1):
            c.line(arc(x,top+6+a*12,rx-1,ry*.8,.1,pi-.1),BAMBOO[0],2.1)
            c.line(arc(x,top+7+a*12,rx-2,ry*.8,.15,pi-.15),BAMBOO[3],.75)
        for dx in (-32,-24,-16,-8,0,8,16,24,32):
            yy=top+ry*(1-(dx/rx)**2)**.5
            c.line([(x+dx,yy+2),(x+dx,yy+13)],BAMBOO[1],.65)
    oval(c,x,29,44,15,BAMBOO,'shell')
    # Woven lid, clipped to its domed oval.
    mask=Canvas(c.size,super_scale=c.s); mask.oval((x,29),41,12,'white',None)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(-60,61,5):
        d.line([(x+i-22,8),(x+i+22,49)],BAMBOO[1],1.0)
        d.line([(x+i+22,8),(x+i-22,49)],BAMBOO[3],.9)
    clipped(c,d,mask.image.getchannel('A'))
    path(c,cubic((55,25),(51,8),(77,8),(73,25)),BAMBOO,4.7)
    c.line(arc(x,29,42,14,.08,pi-.08),BAMBOO[3],1.5)


def rice_cooker(c,w,h):
    for xx in (37,91): box(c,xx-6,85,12,9,CAST,r=3)
    box(c,21,29,86,62,CREAM,r=23,kind='shell')
    oval(c,64,30,42,17,CERAMIC,'shell')
    c.line(arc(64,30,40,15,.15,pi-.15),CERAMIC[3],1.4)
    box(c,48,12,32,12,CAST,r=5)
    box(c,43,56,42,23,DARK_STEEL,r=6)
    box(c,48,61,26,10,GLASS,r=2)
    for xx in (51,58,65): c.line([(xx,64),(xx+3,64)],'#dbedaa',1.5)
    c.disk((79,65),2.4,'#faab55',INK,.6)
    c.line([(54,75),(75,75)],STEEL[3],1.1)
    c.line(cubic((29,42),(26,52),(28,70),(34,76)),CREAM[3],1.8)


def conveyor(c,w,h):
    # Two end rollers and visible return run, supported by bolted legs.
    for xx in (24,99):
        path(c,[(xx,62),(xx,88)],DARK_STEEL,7)
        box(c,xx-8,85,16,5,CAST,r=2)
    path(c,[(28,76),(94,76)],STEEL,4)
    block(c,8,43,101,26,12,16,DARK_STEEL)
    paint(c,[(10,42),(22,25),(121,25),(109,42)],CAST)
    for x in range(22,111,13):
        c.line([(x,27),(x-11,40)],STEEL[2],1.0)
    for xx in (20,101):
        oval(c,xx,55,9,9,CAST,'metal'); rivet(c,xx,55,3)
    box(c,45,49,36,11,CAST,r=3)
    c.poly([(51,54),(63,54),(63,51),(73,55),(63,59),(63,56),(51,56)],CREAM[3],None)
    c.line([(10,65),(108,65)],STEEL[2],1.1)


def sushi_plate(c,w,h):
    oval(c,64,69,49,17,RED,'shell')
    oval(c,64,64,49,20,RED,'shell')
    oval(c,64,63,42,15,CREAM,'shell',edge=RED[0],width=.8)
    rng=Random(17)
    for x,y in ((42,49),(74,51)):
        oval(c,x,y+7,17,11,RICE,'shell')
        mask=Canvas(c.size,super_scale=c.s);mask.oval((x,y+7),16,10,'white',None)
        d=Canvas(c.size,super_scale=c.s)
        for _ in range(30):
            d.oval((x+rng.uniform(-17,17),y+7+rng.uniform(-10,10)),1.6,.85,RICE[3],RICE[0],.35,angle=rng.random())
        clipped(c,d,mask.image.getchannel('A'))
        pts=curve([(x-17,y),(x-11,y-8),(x+6,y-10),(x+17,y-3),(x+15,y+8),(x-10,y+6)],closed=True)
        paint(c,pts,SALMON,'shell')
        for dx in (-8,0,8):
            c.line([(x+dx-3,y-6),(x+dx+3,y),(x+dx,y+5)],SALMON[3],1.25)
    x,y=94,64
    bowl_body(c,x,y,11,6,10,.9,NORI,RICE)
    c.oval((x,y),4.1,2.5,GREEN[2],NORI[0],.65)
    c.line(arc(64,64,47,18,.12,pi-.12),RED[3],1.4)


# Heat states. Static frames, but each hot state is immediately distinguishable.

def flame(c,x,y,rx,ht,blue=False):
    p=curve([(x-rx,y),(x-rx*.9,y-ht*.40),(x-rx*.32,y-ht*.70),
             (x-rx*.21,y-ht*.43),(x+rx*.24,y-ht),
             (x+rx*.52,y-ht*.55),(x+rx*.85,y-ht*.30),(x+rx,y)],closed=True)
    outer=('#2e5b9c','#529fda','#8ed6fc','#e4f5ff') if blue else ('#a32f20','#e76522','#ffa82e','#ffe078')
    paint(c,p,outer,'shell',edge=outer[0],width=.75)
    inner=curve([(x-rx*.45,y),(x-rx*.28,y-ht*.28),(x+rx*.1,y-ht*.65),(x+rx*.42,y-ht*.22),(x+rx*.51,y)],closed=True)
    paint(c,inner,(outer[2],outer[3],'#fff6ce'),'shell',edge=None)


def steam(c,x,y,height,width=4):
    # Smooth tapered vapor; a pale fill and cool border read on light/dark maps.
    p=cubic((x,y),(x-width*3,y-height*.28),(x+width*4,y-height*.60),(x+width,y-height))
    q=cubic((x+width,y-height),(x+width*6,y-height*.60),(x-width*.7,y-height*.25),(x+width*.75,y))
    c.poly(p+q,(192,218,219,215),'#9ab8bf',.6)
    c.line(p[4:-2],(249,252,244,220),.9)


def burner(c,w,h,lit=False):
    block(c,10,50,98,31,12,22,DARK_STEEL)
    oval(c,65,42,33,15,CAST,'metal')
    oval(c,65,41,24,11,STEEL,'metal')
    oval(c,65,41,17,7,CAST,'shell')
    for i in range(12):
        a=i*pi/6
        x=65+20*cos(a); y=41+9*sin(a)
        c.disk((x,y),1.3,CAST[0],None)
    # Pot supports are four raised cast iron arms, not lines on a plate.
    for a in (pi*.25,pi*.75,pi*1.25,pi*1.75):
        p=(65+36*cos(a),41+16*sin(a)); q=(65+15*cos(a),41+7*sin(a)-3)
        path(c,[p,q],CAST,5.1)
    dial(c,90,64,7)
    c.line([(16,77),(105,77)],STEEL[2],1.1)
    if lit:
        for i in range(8):
            a=pi+i*pi/7
            flame(c,65+19*cos(a),42+7*sin(a),3.3,14+(i%3)*2,True)
        for i in range(7):
            a=i*pi/6
            flame(c,65+21*cos(a),43+8*sin(a),3.8,20+(i%3)*3,True)


def lit_burner(c,w,h): burner(c,w,h,True)


def grill(c,w,h):
    # Open grid: no solid grey rectangle behind the gaps.
    for i in range(6):
        y=25+i*9
        path(c,[(28-(y-25)*.44,y),(119-(y-25)*.44,y)],CAST,3.7)
    for i in range(10):
        x=28+i*10
        path(c,[(x,25),(x-20,70)],STEEL,3.2)
    path(c,[(28,25),(119,25),(99,70),(8,70),(28,25)],DARK_STEEL,5)
    c.line([(11,67),(98,67),(116,26)],STEEL[3],1.0)


def oven(c,w,h):
    for xx in (24,101):box(c,xx-5,88,10,6,CAST,r=2)
    block(c,14,19,93,70,10,8,STEEL)
    box(c,20,26,81,18,DARK_STEEL,r=3)
    for xx in (31,48,65,82):dial(c,xx,35,5)
    c.disk((94,35),2.2,'#f1ad59',INK,.6)
    box(c,20,48,81,36,CAST,r=4)
    box(c,27,55,67,24,GLASS,r=3)
    # Warm interior, rack, and reflected diagonal light on glass.
    box(c,30,59,61,17,('#584239','#8e6144','#b58058','#d8ac71'),r=2,kind='shell',edge=None)
    for yy in (66,72): c.line([(33,yy),(88,yy)],STEEL[1],1.0)
    c.poly([(32,57),(46,57),(34,76),(29,76)],(218,235,229,95),None)
    path(c,[(29,50),(92,50)],STEEL,5)
    c.line([(18,86),(102,86)],STEEL[3],1.0)


def onion_volcano(c,w,h):
    # Stacked concentric onion rings have walls, open centers and browned edges.
    for i,(rx,ry,y) in enumerate(((37,13,82),(31,11,70),(24,9,59),(17,7,49),(11,5,41))):
        oval(c,64,y+3,rx,ry,ONION,'shell',edge=ONION[0])
        oval(c,64,y,rx,ry,ONION,'shell',edge=ONION[0])
        oval(c,64,y,rx*.66,ry*.64,('#795239','#ae8455','#d9bc86'),'shell',edge=ONION[0],width=.9)
        c.line(arc(64,y,rx-1,ry-1,.16,pi-.16),ONION[3],1.1)
        c.line(arc(64,y+1,rx*.83,ry*.8,.17,pi-.17),ONION[1],.8)
        if i==4:
            erase(c,arc(64,y,rx*.39,ry*.40))
    flame(c,64,43,13,35)
    flame(c,75,39,6,20)
    for x,y in ((43,19),(86,12),(66,5)):
        c.disk((x,y),1.3,'#ffc456',None)


def steam_vent(c,w,h):
    block(c,17,69,84,21,11,13,DARK_STEEL)
    paint(c,[(20,67),(30,57),(108,57),(99,67)],CAST)
    for x in range(28,99,12):
        path(c,[(x+8,57),(x,68)],STEEL,2.0)
    for x in (23,95):rivet(c,x,79,2)
    for x,ht in ((43,45),(63,54),(83,39)):
        steam(c,x,60,ht,4.8)


def boiling(c,w,h):
    # Separate boiling surface and rim insert; attached steam and bubbles.
    oval(c,64,74,49,18,STEEL,'metal')
    oval(c,64,70,46,20,STEEL,'metal')
    oval(c,64,70,42,16,('#417b94','#6ca7b8','#a7d5d9','#e3f8e9'),'shell',edge=GLASS[0])
    rng=Random(221)
    for i in range(15):
        a=rng.random()*2*pi;r=rng.random()**.5
        x=64+35*r*cos(a);y=70+11*r*sin(a)
        rr=rng.uniform(1.5,4.2)
        c.oval((x,y),rr,rr*.52,'#6eacba','#d1f1ed',.75)
        c.line(arc(x,y,rr*.76,rr*.43,pi+.2,2*pi-.2),CREAM[3],.65)
    for x,y,rr in ((40,45,4),(64,35,3.5),(85,46,5)):
        c.oval((x,y),rr,rr,'#b7e1e3','#5e9ba9',.85)
        c.disk((x-rr*.3,y-rr*.3),rr*.25,'#f7ffef',None)
    for x,ht in ((42,35),(64,48),(84,30)):steam(c,x,59,ht,3.4)
    c.line(arc(64,70,45,19,.1,pi-.1),STEEL[3],1.5)


ART = {
    'noodle_kitchen_stockpot': prop((112,96),'metal',stockpot),
    'noodle_kitchen_stockpot_lid': prop((112,72),'metal',lid),
    'noodle_kitchen_saucepan': prop((124,88),'metal',saucepan),
    'noodle_kitchen_frying_pan': prop((124,88),'metal',frying),
    'noodle_kitchen_wok': prop((124,88),'metal',wok),
    'noodle_kitchen_tabletop_griddle': prop((120,96),'metal',tabletop_griddle),
    'noodle_kitchen_kettle': prop((112,96),'metal',kettle),
    'noodle_kitchen_mixing_bowl': prop((112,88),'ceramic',mixing_bowl),
    'noodle_kitchen_colander': reused((112,92),'metal',held_colander),
    'noodle_tool_chef_knife': prop((124,88),'metal',knife),
    'noodle_tool_cleaver': prop((112,88),'metal',cleaver),
    'noodle_tool_spatula': prop((112,88),'metal',spatula),
    'noodle_tool_ladle': prop((118,88),'metal',ladle),
    'noodle_tool_whisk': prop((118,92),'metal',whisk),
    'noodle_tool_tongs': reused((118,92),'metal',lambda:held_tongs(TONG_OPEN)),
    'noodle_tool_chopsticks_bundle': prop((120,84),'wood',chopsticks),
    'noodle_tool_rolling_pin': prop((120,88),'wood',rolling_pin),
    'noodle_tool_dough_scraper': prop((112,88),'metal',scraper),
    'noodle_tool_cutting_board': prop((120,84),'wood',board),
    'noodle_tool_sushi_mat': prop((120,84),'wood',sushi_mat),
    'noodle_kitchen_pasta_machine': prop((120,104),'metal',pasta_machine),
    'noodle_kitchen_meat_grinder': prop((120,104),'metal',grinder),
    'noodle_kitchen_mortar_pestle': prop((112,92),'stone',mortar),
    'noodle_kitchen_bamboo_steamer': prop((112,104),'wood',steamer),
    'noodle_kitchen_rice_cooker': prop((112,96),'metal',rice_cooker),
    'noodle_kitchen_conveyor_sushi_belt': prop((120,96),'metal',conveyor),
    'noodle_kitchen_conveyor_sushi_plate': prop((112,88),'ceramic',sushi_plate),
    'noodle_kitchen_burner': prop((120,88),'metal',burner),
    'noodle_kitchen_burner_lit': prop((120,88),'metal',lit_burner),
    'noodle_kitchen_grill_grate': prop((120,84),'metal',grill),
    'noodle_kitchen_oven_front': prop((120,96),'metal',oven),
    'noodle_kitchen_onion_volcano': prop((112,96),'food',onion_volcano),
    'noodle_kitchen_steam_vent': prop((120,96),'metal',steam_vent),
    'noodle_kitchen_boiling_pot_surface': prop((112,96),'food',boiling),
    'noodle_kitchen_sizzling_oil_pan': prop((124,88),'food',sizzling),
}

TARGETS = targets(ART)
