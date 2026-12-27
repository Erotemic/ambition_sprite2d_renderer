"""Fred and Theo's home: a cottage enclosed beneath an actual wooden stool.

Frontal XY elevations only. The seat is its vertical edge, not a painted
ellipse or a visible top/underside. The two rear legs are hidden by the house
in this elevation. Separate garden furnishings may be placed at independent Z.
At nominal scale 1/3 world units / logical pixel, the door is ~84 world
units tall; the ground datum is y=746. No collision or room links are implied.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._district_props import DoorLeaf, Piece, split_door, targets as piece_targets
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, curve

INK = '#43352f'
STONE = ('#928778', '#a69b86', '#b7aa91', '#c3b49c', '#80776b')
PLASTER = ('#e7d1aa', '#dec39a', '#f0dfbb', '#d8bb91')
LEAVES = ('#537846', '#72924f', '#8eaa5d', '#a8bb71', '#416341')
SIZE = (1040, 760)
GROUND = 746


def rect(c, x0, y0, x1, y1, color, edge=None, w=2):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,edge,w)


def arch(x, base, half, top, spring):
    return [(x-half,base),(x-half,spring)] + [(x-half*cos(a*pi/40),spring-(spring-top)*sin(a*pi/40)) for a in range(41)] + [(x+half,base)]


def texture(c, shape, fill, *, seed, direction='vertical', count=35, edge=INK, width=3.0):
    """Grain is clipped to one frontal wooden face, never an extruded side."""
    c.poly(shape, fill, edge, width)
    d=Canvas(c.size,super_scale=c.s)
    rng=Random(seed)
    x0=min(x for x,y in shape); x1=max(x for x,y in shape)
    y0=min(y for x,y in shape); y1=max(y for x,y in shape)
    for _ in range(count):
        x=rng.uniform(x0+3,x1-3); y=rng.uniform(y0+3,y1-3)
        length=rng.uniform(14, max(16,(y1-y0 if direction=='vertical' else x1-x0)*.52))
        phase=rng.uniform(0,2*pi); sway=rng.uniform(.6,3.6)
        pts=[]
        for j in range(17):
            t=j/16
            a=sway*sin(phase+t*6.2)+sway*.45*sin(phase+t*13.3)
            pts.append((x+a,y+length*t) if direction=='vertical' else (x+length*t,y+a))
        d.line(pts,rng.choice(('#925c38','#d29c60','#70472e','#c28b55')),rng.uniform(.6,1.9))
    # small natural knots, not perspective ovals
    for i in range(max(1,count//16)):
        x=rng.uniform(x0+9,x1-9);y=rng.uniform(y0+9,y1-9)
        rx,ry=(rng.uniform(3,6),rng.uniform(7,16)) if direction=='vertical' else (rng.uniform(7,16),rng.uniform(3,6))
        d.oval((x,y),rx,ry,'#a76d41','#795033',1.5)
        d.oval((x,y),rx*.36,ry*.37,'#755039',None)
    clipped(c,d,contour_mask(c,shape))
    c.line(shape,edge,width,closed=True)


def stonework(c, shape, seed, *, cell=(65,28)):
    c.poly(shape,'#756b5f',INK,3)
    d=Canvas(c.size,super_scale=c.s); rng=Random(seed)
    x0=min(x for x,y in shape);x1=max(x for x,y in shape);y0=min(y for x,y in shape);y1=max(y for x,y in shape)
    cw,ch=cell
    for i,y in enumerate(range(int(y0)-ch,int(y1)+ch,ch)):
        x=x0-cw-(i%2)*cw*.5
        while x<x1+cw:
            step=rng.uniform(cw*.76,cw*1.25)
            pts=[(x+2,y+4),(x+8,y+2),(x+step-7,y+2+rng.uniform(-1,2)),(x+step-2,y+7),(x+step-3,y+ch-4),(x+step-9,y+ch-2),(x+5,y+ch-2),(x+2,y+ch-6)]
            d.poly(pts,rng.choice(STONE),None)
            d.line(pts[1:3],'#d0c1a8',1.5)
            d.line(pts[4:7],'#6d665c',1.3)
            x+=step
    clipped(c,d,contour_mask(c,shape));c.line(shape,INK,3,closed=True)


def beam(c,a,b,width,seed):
    dx=b[0]-a[0];dy=b[1]-a[1];n=(dx*dx+dy*dy)**.5; nx=-dy/n*width/2;ny=dx/n*width/2
    pts=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)]
    texture(c,pts,'#99633e',seed=seed,direction='horizontal' if abs(dx)>abs(dy) else 'vertical',count=10,width=2.6)


def window(c,x,y,r):
    c.disk((x,y),r+8,'#795037',INK,3.5)
    c.disk((x,y),r+2,'#b38250','#573d30',2)
    c.disk((x,y),r-4,'#f0c172','#6d4d35',2)
    # Flat stained panes, a slight warm glass color variation.
    for a,b,col in ((0,90,'#f5d08b'),(90,180,'#e9ad5a'),(180,270,'#ffe3a2'),(270,360,'#f4c478')):
        pts=[(x,y)]+[(x+(r-6)*cos(i*pi/180),y+(r-6)*sin(i*pi/180)) for i in range(a,b+1,3)]
        c.poly(pts,col,None)
    c.line([(x-r+2,y),(x+r-2,y)],'#75503b',7)
    c.line([(x,y-r+2),(x,y+r-2)],'#75503b',7)
    c.line([(x-1,y-r+3),(x-1,y+r-3)],'#b58755',1.5)
    c.line([(x-r+4,y-1),(x+r-4,y-1)],'#b58755',1.5)
    c.line([(x-r-4,y+r+7),(x+r+4,y+r+7)],'#604631',6)


def leaf(c,x,y,dx,dy,r,fill):
    n=max(.01,(dx*dx+dy*dy)**.5); nx=-dy/n*r;ny=dx/n*r
    p=[(x,y),(x+dx*.38+nx,y+dy*.38+ny),(x+dx,y+dy),(x+dx*.42-nx,y+dy*.42-ny)]
    c.poly(curve(p,closed=True),fill,None)
    c.line([(x,y),(x+dx*.82,y+dy*.82)],'#557244',.8)


def flower(c,x,y,r,color):
    for k in range(5):
        a=k*2*pi/5
        c.oval((x+cos(a)*r*.69,y+sin(a)*r*.69),r*.64,r*.64,color,None)
    c.disk((x,y),r*.42,'#eacb72',None)


def hanging_basket(c):
    x=727;y=190
    # Wires from the underside of the stool's front edge, a single flat basket.
    for xx in (x-31,x,x+31): c.line([(x,174),(xx,y+78)],'#62513e',1.8)
    pts=[(x-37,y+65),(x+37,y+65),(x+26,y+102),(x+10,y+111),(x-10,y+111),(x-26,y+102)]
    c.poly(pts,'#ad7b45',INK,2.5)
    for j in range(5): c.line([(x-31+j*3,y+72+j*6),(x+31-j*3,y+72+j*6)],'#775532',1.5)
    rng=Random(41)
    for i in range(25):
        xx=x+rng.uniform(-33,33);yy=y+65+rng.uniform(-7,9)
        leaf(c,xx,yy,rng.uniform(-21,21),rng.uniform(-28,-9),rng.uniform(3,7),rng.choice(LEAVES))
    for i in range(7):
        xx=x+rng.uniform(-29,29);yy=y+rng.uniform(42,63)
        flower(c,xx,yy,5,rng.choice(('#d9a7c7','#f2d9bc','#b8a4d7')))
    for side in (-1,1):
        pts=[(x+side*31,y+63),(x+side*48,y+100),(x+side*40,y+130),(x+side*48,y+159)]
        c.line(curve(pts),'#517746',2.2)
        for i in range(8):
            xx=x+side*(37+4*sin(i));yy=y+83+i*10
            leaf(c,xx,yy,(-1)**i*12,8,4,rng.choice(LEAVES))


def door_leaf(c,inner):
    """The planks, the fanlight and the furniture of the arched leaf."""
    d=Canvas(c.size,super_scale=c.s)
    for i in range(8):
        xx=435+i*23
        rect(d,xx,485,xx+21,GROUND-5,('#405d6b','#385361','#47636c','#3d5663')[i%4])
        d.line([(xx+1,485),(xx+1,GROUND-5)],'#283e4b',2)
        d.line([(xx+4,485),(xx+4,GROUND-5)],'#607a7c',1)
    clipped(c,d,contour_mask(c,inner));c.line(inner,'#42372f',3,closed=True)
    # Small glazed fanlight and door furniture.
    c.box((520,560),32,35,'#93633e',INK,2.7,r=12)
    c.box((520,560),26,29,'#ebba6e','#503e32',2,r=8)
    c.line([(520,534),(520,587)],'#76513b',5);c.line([(496,558),(544,558)],'#76513b',5)
    c.box((577,657),9,18,'#917044','#42382f',2,r=4)
    c.disk((577,650),7,'#d0ad68','#5d4632',1.5)
    c.disk((575,648),2,'#f3d99b',None)
    for yy in (608,706):
        c.box((442,yy),10,4,'#413b36',None,r=1);c.disk((443,yy),1.4,'#c5a46d',None)


def house(c,leaf_shut=False):
    # The enclosed cottage is inset beneath the seat. All shapes are elevations.
    wall=[(198,171),(842,171),(842,GROUND),(198,GROUND)]
    c.poly(wall,'#e2cba6',INK,4)
    d=Canvas(c.size,super_scale=c.s);rng=Random(102)
    for _ in range(560):
        x=rng.uniform(202,838);y=rng.uniform(176,GROUND-4)
        d.line([(x,y),(x+rng.uniform(1,4),y+rng.uniform(-.5,.5))],rng.choice(PLASTER),rng.uniform(.55,1.6))
    # Worn plaster patches, limited contrast.
    for x,y in ((270,243),(780,368),(220,518),(640,608),(343,335),(806,643)):
        d.poly(curve([(x-15,y),(x-7,y-10),(x+8,y-9),(x+15,y+1),(x+6,y+10),(x-8,y+7)],closed=True),'#d9bd96',None)
    clipped(c,d,contour_mask(c,wall))
    stonework(c,[(196,646),(844,646),(844,GROUND),(196,GROUND)],108)
    # Timber rails, studs and braces form a readable one-plane cottage front.
    beam(c,(200,338),(840,338),34,15)
    beam(c,(205,177),(205,646),24,16);beam(c,(835,177),(835,646),24,17)
    beam(c,(339,184),(339,328),20,18);beam(c,(701,184),(701,328),20,19)
    beam(c,(341,326),(460,181),17,20);beam(c,(699,326),(580,181),17,21)
    beam(c,(365,354),(365,647),24,22);beam(c,(675,354),(675,647),24,23)
    beam(c,(209,414),(270,354),19,24);beam(c,(831,414),(770,354),19,25)
    window(c,520,254,53);window(c,285,492,47);window(c,755,492,47)
    # A genuinely usable ground-level door; doorway fits the cast.
    outer=arch(520,GROUND-5,106,466,563)
    texture(c,outer,'#96613d',seed=26,count=38,width=4)
    inner=arch(520,GROUND-7,86,486,566)
    c.poly(inner,'#344e5c' if leaf_shut else '#0d090c','#413b36',4)
    if leaf_shut: door_leaf(c,inner)
    # Exterior threshold is a horizontal frontal edge, not a painted floor plane.
    stonework(c,[(401,GROUND-7),(639,GROUND-7),(646,GROUND),(394,GROUND)],55,cell=(57,18))
    # Lantern hangs under the main beam, clear of the door arch.
    c.line([(520,358),(520,385)],'#45382e',3)
    c.poly([(501,387),(520,378),(539,387),(535,395),(505,395)],'#6c563b',INK,2)
    c.poly([(504,395),(536,395),(531,428),(509,428)],'#f5c877',INK,2.8)
    c.line([(520,396),(520,427)],'#856441',2.8)
    c.line([(508,429),(532,429)],'#564332',4)
    # The stool's front legs. The splay is in XY, not a perspective projection.
    for side in (-1,1):
        def xx(u): return 520+side*u
        pts=[(xx(305),164),(xx(386),164),(xx(410),314),(xx(433),533),(xx(454),GROUND),(xx(370),GROUND),(xx(352),532),(xx(329),314)]
        texture(c,pts,'#b8814c',seed=61+side,count=70,width=4.5)
        c.line([(xx(313),183),(xx(340),330),(xx(360),534),(xx(380),GROUND-8)],'#d5a166',3.4)
        c.line([(xx(380),185),(xx(402),320),(xx(426),535),(xx(447),GROUND-8)],'#8e5a38',3.0)
    # Chimney rises from behind the seat; no visible top face or side return.
    stonework(c,[(788,43),(852,43),(852,127),(788,127)],43,cell=(36,22))
    stonework(c,[(779,32),(861,32),(861,51),(779,51)],44,cell=(42,23))
    # Flat elevation of the seat's edge: a slightly worn, thick rounded plank.
    # There is deliberately no ellipse, projected side or underside face.
    seat=[(87,108),(125,99),(293,97),(507,99),(723,96),(916,100),(950,110),(958,124),(958,162),(949,177),(916,184),(728,185),(515,182),(292,185),(122,184),(86,175),(78,162),(78,126)]
    texture(c,seat,'#b9814d',seed=75,direction='horizontal',count=93,width=4.5)
    c.line([(95,113),(129,106),(295,104),(507,106),(723,103),(916,107),(941,116)],'#dcb37b',3.3)
    c.line([(96,170),(130,176),(292,177),(515,175),(727,177),(915,176),(942,169)],'#8a5838',3.4)
    # A few checks in the edge and old pegged joints.
    for x,y in ((179,153),(399,120),(688,167),(843,131)):
        c.line([(x,y),(x+13,y-2),(x+27,y+1),(x+38,y-2)],'#785031',1.8)
    hanging_basket(c)


def logpile(c):
    # Individual frontal log ends, stacked beside the dwelling, no angled faces.
    rng=Random(77);base=155
    rect(c,14,base-8,184,base,'#71563c',INK,2)
    for row,n in enumerate((5,4,3)):
        for j in range(n):
            x=31+row*16+j*31;y=base-23-row*26
            r=16+rng.uniform(-1,1)
            c.disk((x,y),r,'#805534',INK,2)
            c.disk((x,y),r-3,'#c29761','#8a6039',1.3)
            c.oval((x-1,y+1),r*.5,r*.53,'#b88a54','#986b42',.9)
            c.line([(x,y),(x+r*.63,y-r*.35)],'#845a38',1.1)


def mailbox(c):
    # An upright post with a front-facing red letter box and separate flag.
    texture(c,[(48,61),(65,61),(65,171),(48,171)],'#9b6d43',seed=90,count=8,width=2)
    c.box((57,45),42,25,'#b34f45',INK,2.7,r=11)
    c.line([(20,42),(94,42)],'#6e3b38',2)
    c.line([(24,28),(88,28)],'#dc8170',2)
    c.box((57,51),10,3,'#e0b879','#633c34',1.2,r=2)
    c.line([(85,49),(85,9)],'#775343',3.5)
    rect(c,86,9,108,25,'#cf594b',INK,1.7)


def planter(c):
    rng=Random(78);base=119
    pts=[(12,70),(205,70),(194,base),(23,base)]
    texture(c,pts,'#a67849',seed=91,direction='horizontal',count=21,width=2.5)
    c.line([(18,88),(199,88)],'#795635',2.3)
    c.line([(20,105),(197,105)],'#795635',2.3)
    c.line([(12,70),(205,70)],'#d0a26a',5)
    for i in range(22):
        x=36+i*7;y=69;dy=rng.uniform(15,46);dx=rng.uniform(-14,14)
        c.line([(x,y),(x+dx*.4,y-dy*.6),(x+dx,y-dy)],'#4f7445',1.5)
        for side in (-1,1): leaf(c,x+dx*.3,y-dy*.48,side*rng.uniform(8,18),-rng.uniform(3,16),rng.uniform(3,6),rng.choice(LEAVES))
        if i%4==0: flower(c,x+dx,y-dy,5.5,rng.choice(('#d4a2ce','#e6c6a0','#d4b1e0')))


def flower_bank(c):
    rng=Random(80);base=126
    for i in range(30):
        x=40+i*8.1;y=base-rng.uniform(0,5);h=rng.uniform(14,51);dx=rng.uniform(-8,8)
        c.line([(x,y),(x+dx,y-h)],'#587b48',1.4)
        for side in (-1,1): leaf(c,x+dx*.5,y-h*.4,side*rng.uniform(5,15),-rng.uniform(5,16),rng.uniform(2,4),rng.choice(LEAVES))
        if i%3==0: flower(c,x+dx,y-h,rng.uniform(3.5,5.5),rng.choice(('#f2ddbd','#ba9fd0','#edb8ba')))
    c.poly([(12,base),(32,base-7),(83,base-5),(141,base-9),(216,base-5),(284,base-8),(301,base),(290,base+6),(14,base+6)],'#65844b',None)


ART={
    'magical_pond_cottage': flat_art(SIZE,house,'wood'),
    'magical_pond_cottage_logpile': flat_art((200,170),logpile,'wood'),
    'magical_pond_cottage_mailbox': flat_art((120,184),mailbox,'wood'),
    'magical_pond_cottage_planter': flat_art((220,136),planter,'wood'),
    'magical_pond_cottage_flowers': flat_art((320,144),flower_bank,'plant'),
}
ROLES={name:'backdrop' for name in ART}
#: Logical pixels per world unit.
PER_UNIT=3.0
#: The door is a prop of its own: the front leaves its arch dark. The room
#: places it at `DOOR_FRAME`, in world units from the front's top left.
_FRONT={'magical_pond_cottage': Piece((0,0,SIZE[0]/PER_UNIT,SIZE[1]/PER_UNIT),None,px=PER_UNIT,picture=lambda: flat_art(SIZE,partial(house,leaf_shut=True),'wood').assemble())}
split_door(_FRONT,'magical_pond_cottage','magical_pond_cottage_door',(DoorLeaf(tuple(v/PER_UNIT for v in (436,488,604,GROUND-7)),round_top=80/PER_UNIT),),margin=4.0)
DOOR_FRAME=_FRONT['magical_pond_cottage_door'].frame
ROLES['magical_pond_cottage_door']='backdrop'
TARGETS={**targets(ART),**piece_targets({'magical_pond_cottage_door':_FRONT['magical_pond_cottage_door']},{})}
