"""Restaurant furniture and servingware, authored as independent static props.

The furniture uses a consistent oblique projection, with visible depth,
attached supports and material-specific trim. Servingware is drawn using
projected rims and recessed interiors. No ground shadows or gameplay rules.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, curve, clipped

INK = '#443630'
WOOD = ('#65412e', '#96613d', '#c28a52', '#efc48a')
DARKWOOD = ('#3e2b26', '#684230', '#996748', '#cb976b')
MAPLE = ('#987047', '#c29a68', '#e2bd85', '#f9dfaa')
RED = ('#713030', '#a7433c', '#d66b56', '#f79e78')
TEAL = ('#325557', '#518380', '#87b5a6', '#d0e3ca')
CREAM = ('#a69b86', '#d3c7ae', '#eee4ca', '#fff9e7')
STEEL = ('#43535c', '#819399', '#c2d2d0', '#f5f8ed')
IRON = ('#30373c', '#515e63', '#829296', '#c5ceca')
BASKET = ('#805331', '#af7947', '#d3a36b', '#f3d19c')
PAPER = ('#a28a66', '#c9ae80', '#e9d5ac', '#fff1d5')
GREEN = ('#39573b', '#648747', '#a3bd69', '#d8e7a1')
GLASS = ('#466c73', '#80aaa9', '#bfdfd7', '#f4fff0')
GOLD = ('#80602f', '#b78b4b', '#e3bd75', '#fff0b4')


def arc(x,y,rx,ry,a=0,b=2*pi,n=48):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def paint(c,pts,pal,seed=0,edge=INK,width=1.,kind='shell'):
    mask=surface(c,pts,pal,kind=kind,seed=seed)
    if edge: c.line(pts,edge,width,closed=True)
    return mask


def oval(c,x,y,rx,ry,pal,seed=0,edge=INK,width=1.,kind='shell'):
    return paint(c,arc(x,y,rx,ry),pal,seed,edge,width,kind)


def rounded(c,x,y,rx,ry,pal,r=4,seed=0,edge=INK,kind='shell'):
    pts=[]
    for px,py,a in ((x+rx-r,y+ry-r,0),(x-rx+r,y+ry-r,pi/2),
                    (x-rx+r,y-ry+r,pi),(x+rx-r,y-ry+r,1.5*pi)):
        pts.extend(arc(px,py,r,r,a,a+pi/2,8))
    return paint(c,pts,pal,seed,edge,1.,kind)


def stroke(c,pts,pal,w=6):
    c.line(pts,pal[0],w+1.7)
    c.line(pts,pal[1],w)
    c.line([(x-.65,y-.6) for x,y in pts],pal[3],max(.75,w*.19))


# Oblique furniture projection: x is lateral, d is depth, h is elevation.
def p(x,d,h): return (103+x+.46*d,153-h-.42*d)


def solid(c,x0,x1,d0,d1,h0,h1,pal=WOOD,*,grain=False,seed=0):
    a,b,e,f=p(x0,d0,h0),p(x1,d0,h0),p(x0,d0,h1),p(x1,d0,h1)
    g,j=p(x0,d1,h1),p(x1,d1,h1)
    c.poly([b,p(x1,d1,h0),j,f],pal[0],INK,1.)
    c.poly([a,b,f,e],pal[1],INK,1.)
    c.poly([e,f,j,g],pal[2],INK,1.)
    c.line([e,g,j],pal[3],.9)
    c.line([e,f],pal[3],.85)
    if grain:
        rng=Random(seed)
        if h1-h0>6:
            for _ in range(max(2,int((h1-h0)/7))):
                hh=rng.uniform(h0+2,h1-2)
                xx=rng.uniform(x0+2,x0+(x1-x0)*.35)
                end=rng.uniform(x0+(x1-x0)*.63,x1-2)
                c.line(curve([p(xx,d0,hh),p((xx+end)/2,d0,hh+.55),p(end,d0,hh-.4)]),pal[0],.55)
        if d1-d0>7:
            for dd in range(int(d0)+5,int(d1)-2,7):
                c.line([p(x0+2,dd,h1),p(x1-2,dd,h1)],pal[1],.6)


def leg(c,x,d,h,*,pal=WOOD,w=7):
    solid(c,x-w/2,x+w/2,d,d+w,0,h,pal)


def table(c,large=False,cloth=False):
    hw,depth,height=(70,44,77) if large else (43,34,68)
    for x in (-hw+9,hw-9): leg(c,x,depth-8,height-4,pal=DARKWOOD)
    solid(c,-hw+7,hw-7,4,depth-5,height-17,height-7,DARKWOOD)
    for x in (-hw+9,hw-9): leg(c,x,5,height-3,w=8)
    solid(c,-hw,hw,0,depth,height-6,height,MAPLE,grain=True,seed=7)
    if cloth:
        # A runner wraps over the front and has a woven edge.
        c.poly([p(-14,-.4,height+.1),p(14,-.4,height+.1),p(14,depth,height+.1),p(-14,depth,height+.1)],TEAL[2],TEAL[0],.6)
        c.poly([p(-14,-.4,height),p(14,-.4,height),p(14,-.4,height-21),p(-14,-.4,height-21)],TEAL[1],TEAL[0],.8)
        for x in (-11,11): c.line([p(x,-.5,height-1),p(x,-.5,height-18)],CREAM[3],.9)
        for x in range(-12,14,3): c.line([p(x,-.6,height-21),p(x,-.6,height-24)],TEAL[2],.8)


def round_table(c):
    x,y=p(0,15,68)
    for xx,dd in ((-22,0),(22,0),(-19,28),(19,28)):
        stroke(c,[p(0,15,17),p(xx,dd,4)],DARKWOOD,7)
    stroke(c,[p(0,15,6),p(0,15,65)],WOOD,14)
    oval(c,x,y+5,45,17,DARKWOOD,4)
    oval(c,x,y,45,17,MAPLE,5)
    c.line(arc(x,y,42,14,pi+.2,2*pi-.2),MAPLE[3],1.2)
    for off in (-6,4): c.line(curve([(x-30,y+off),(x-4,y+off+1),(x+24,y+off)]),MAPLE[0],.6)


def stool(c,counter=False):
    height=69 if counter else 37
    x,y=p(0,10,height)
    if counter:
        oval(c,*p(0,10,3),18,5,STEEL,4,kind='metal')
        stroke(c,[p(0,10,6),p(0,10,height-3)],STEEL,6)
        oval(c,*p(0,10,26),13,5,IRON,5,kind='metal')
        c.line(arc(*p(0,10,27),11,4,0,pi),STEEL[3],1.1)
    else:
        for xx,dd in ((-12,23),(12,23),(-13,1),(13,1)):
            stroke(c,[p(xx*.8,dd,height-4),p(xx,dd,1)],WOOD,5)
        for xx in (-12,12): c.line([p(xx,2,14),p(xx,23,14)],WOOD[0],3)
        c.line([p(-12,2,12),p(12,2,12)],WOOD[1],3)
    pal=RED if counter else MAPLE
    oval(c,x,y+3,22,9,(pal[0],pal[1],pal[2],pal[2]),8)
    oval(c,x,y,22,8,pal,9)
    c.line(arc(x,y,19,6,pi+.2,2*pi-.2),pal[3],.95)


def chair(c):
    for xx in (-16,16):
        leg(c,xx,25,75,pal=DARKWOOD,w=5)
        leg(c,xx,0,38,w=5)
    solid(c,-20,20,0,31,32,39,WOOD,grain=True)
    solid(c,-19,19,25,30,58,76,MAPLE,grain=True)
    for xx in (-10,0,10): solid(c,xx-1.8,xx+1.8,25,29,43,59,WOOD)
    solid(c,-20,20,0,30,39,43,TEAL)


def bench(c,booth=False):
    hw=51 if booth else 56
    for x in (-hw+8,hw-8): leg(c,x,26,35,pal=DARKWOOD,w=8)
    for x in (-hw+8,hw-8): leg(c,x,0,35,w=8)
    if booth:
        solid(c,-hw,hw,0,33,2,35,CREAM)
        solid(c,-hw,hw,25,35,27,83,RED)
        # Upholstery on the front-facing back and seat.
        for i in range(5):
            x0=-hw+4+i*(2*hw-8)/5; x1=x0+(2*hw-8)/5
            pts=[p(x0,23,38),p(x1,23,38),p(x1,23,77),p(x0,23,77)]
            paint(c,curve(pts,closed=True),RED,i,width=.7)
        solid(c,-hw-1,hw+1,-1,27,33,44,RED)
        c.line([p(-hw,-1.2,40),p(hw,-1.2,40)],RED[3],1.3)
        solid(c,-hw,hw,-.5,1.5,5,11,STEEL)
        c.poly([p(hw,0,5),p(hw,33,5),p(hw,33,11),p(hw,0,11)],STEEL[0],INK,.75)
    else:
        solid(c,-hw,hw,0,33,31,39,MAPLE,grain=True)
        solid(c,-hw+5,hw-5,4,28,19,28,DARKWOOD)


def counter(c,prep=False):
    hw=68
    if prep:
        for x in (-hw+7,hw-7):
            for d in (0,33): leg(c,x,d,73,pal=STEEL,w=6)
        solid(c,-hw+4,hw-4,2,36,17,22,STEEL)
        solid(c,-hw,hw,-2,43,70,77,STEEL)
        for xx in (-hw+12,hw-12): c.line([p(xx,0,15),p(xx,0,4)],STEEL[3],1)
    else:
        solid(c,-hw,hw,0,38,3,68,TEAL)
        solid(c,-hw+4,hw-4,-1,3,3,9,DARKWOOD)
        for i in range(3):
            x0=-hw+5+i*42; x1=x0+38
            c.poly([p(x0,-.5,15),p(x1,-.5,15),p(x1,-.5,61),p(x0,-.5,61)],TEAL[0],INK,.75)
            c.poly([p(x0+3,-1,18),p(x1-3,-1,18),p(x1-3,-1,58),p(x0+3,-1,58)],TEAL[1],TEAL[2],.7)
        solid(c,-hw-4,hw+4,-3,42,66,75,MAPLE,grain=True)
        c.line([p(-hw-2,-3.2,71),p(hw+2,-3.2,71)],MAPLE[3],1.2)


def crate(c,filled=False):
    hw=42; depth=30
    solid(c,-hw,hw,0,depth,3,37,BASKET,grain=True)
    if filled:
        solid(c,-hw+4,hw-4,3,depth-4,30,38,DARKWOOD)
        for i,(xx,dd) in enumerate(((-27,18),(-9,21),(10,21),(28,19),(-19,7),(0,8),(19,8))):
            x,y=p(xx,dd,42); pal=RED if i%3 else GREEN
            oval(c,x,y,11,10,pal,i)
            c.line([(x,y-7),(x+1,y-13)],GREEN[0],1.4)
            c.poly([(x,y-8),(x-6,y-11),(x-1,y-13),(x+4,y-9)],GREEN[2],GREEN[0],.6)
        solid(c,-hw,hw,-.5,3,30,43,BASKET,grain=True)
        solid(c,hw-3,hw,3,depth,29,43,BASKET,grain=True)
    else:
        c.poly([p(-hw+4,4,37),p(hw-4,4,37),p(hw-4,depth-4,37),p(-hw+4,depth-4,37)],DARKWOOD[0],INK,.8)
        c.line([p(-hw+4,4,37),p(-hw+4,depth-4,37),p(hw-4,depth-4,37)],WOOD[3],1.)
    for hh in (13,25): c.line([p(-hw,0,hh),p(hw,0,hh)],WOOD[0],.9)
    for xx in (-hw+2,hw-9):
        solid(c,xx,xx+7,-1,2,3,43 if filled else 37,WOOD)
        for hh in (8,29): c.disk(p(xx+3,-1.5,hh),1.15,IRON[0],None)


def basket(c,filled=False):
    x,y=103,117; rx=40; ry=14
    # Woven rim behind the contents and the basket's tapered woven wall.
    oval(c,x,y-18,rx,ry,BASKET,2)
    oval(c,x,y-18,rx-4,ry-4,DARKWOOD,3)
    if filled:
        for i,(xx,yy) in enumerate(((-24,-22),(-7,-25),(11,-23),(25,-19),(-18,-10),(0,-13),(19,-10))):
            pal=(RED,GREEN,GOLD)[i%3]; oval(c,x+xx,y+yy,12,11,pal,i)
            c.line([(x+xx,y+yy-7),(x+xx+2,y+yy-12)],GREEN[0],1.1)
    pts=arc(x,y-18,rx,ry,0,pi)+arc(x,y+18,29,9,pi,0)
    mask=paint(c,pts,BASKET,6)
    d=Canvas(c.size,super_scale=c.s)
    for j in range(7):
        yy=y-10+j*5
        for i in range(11):
            xx=x-49+i*9+(j%2)*4
            d.line([(xx,yy),(xx+5,yy+1.2)],BASKET[3],1.6)
            d.line([(xx+6,yy+1.2),(xx+8,yy)],BASKET[0],1.2)
    for i in range(-6,7):
        d.line([(x+i*6,y-15),(x+i*4.8,y+26)],BASKET[0],.7)
    clipped(c,d,mask)
    c.line(arc(x,y-18,rx,ry,0,pi),BASKET[0],5.3)
    c.line(arc(x,y-18,rx,ry,0,pi),BASKET[2],3.5)
    c.line(arc(x,y-19,rx,ry,0,pi),BASKET[3],.85)


def tiny_jar(c,x,y,r=6,pal=TEAL):
    rounded(c,x,y-r*1.1,r,r*1.2,pal,r=2,seed=2)
    oval(c,x,y-2.2*r,r,2,CREAM,3)
    c.box((x,y-2.2*r-1),r+1,2,STEEL[1],INK,.6,r=1)
    c.line([(x-r+2,y-1.8*r),(x-r+2,y-.4*r)],pal[3],.8)


def shelf(c,stocked=False):
    hw=50; depth=23
    solid(c,-hw,hw,depth-3,depth,1,127,DARKWOOD)
    for h in (13,49,85,121):
        solid(c,-hw,hw,0,depth,h-4,h,MAPLE,grain=True)
        if stocked and h<121:
            if h==13:
                for xx in (-31,2,33):
                    x,y=p(xx,8,h); c.box((x,y-9),12,9,BASKET[2],INK,.8,r=1)
                    for off in (-4,3): c.line([(x-11,y+off),(x+11,y+off)],BASKET[0],.8)
            elif h==49:
                for xx,pal in ((-36,RED),(-12,TEAL),(12,CREAM),(35,GOLD)):
                    x,y=p(xx,5,h); tiny_jar(c,x,y,8,pal)
            else:
                for xx in (-28,8,33):
                    x,y=p(xx,5,h)
                    for j in range(3): oval(c,x,y-3-j*3,12,3,CREAM,j, width=.65)
    for xx in (-hw,hw-5): solid(c,xx,xx+5,-1,depth,0,126,WOOD,grain=True)


def cooler(c,vending=False):
    hw=43; depth=28; h=130
    solid(c,-hw,hw,0,depth,5,h,TEAL if vending else STEEL)
    if vending:
        # Glass display, with rows of colored cans; keypad and dispensing slot.
        solid(c,-hw+6,14,-1,1,45,h-9,IRON)
        for hh in (57,80,103):
            for j,xx in enumerate((-31,-17,-3,8)):
                x,y=p(xx,-2,hh); pal=(RED,TEAL,GOLD,CREAM)[(j+hh//20)%4]
                rounded(c,x,y-6,5,8,pal,r=2,seed=j)
                c.line([(x-3,y-10),(x+3,y-10)],STEEL[3],.7)
            c.line([p(-36,-2,hh-2),p(13,-2,hh-2)],STEEL[1],1.)
        glint=Canvas(c.size,super_scale=c.s)
        glint.poly([p(-35,-3,117),p(-27,-3,117),p(3,-3,49),p(-2,-3,49)],(220,250,245,60),None)
        c.image.alpha_composite(glint.image)
        solid(c,20,37,-1,1,86,108,IRON)
        for hh in (90,96,102):
            for xx in (24,30,35): c.disk(p(xx,-2,hh),1.5,CREAM[2],None)
        solid(c,-28,29,-1,1,12,30,IRON)
        c.line([p(-24,-2,25),p(25,-2,25)],STEEL[2],1.2)
    else:
        for lo,hi in ((10,88),(92,124)):
            solid(c,-hw+4,hw-4,-2,1,lo,hi,STEEL)
            c.line([p(28,-3,lo+10),p(28,-3,min(hi-5,lo+38))],IRON[0],4.5)
            c.line([p(27,-4,lo+10),p(27,-4,min(hi-5,lo+38))],STEEL[3],1.4)
        for hh in (92,): c.line([p(-hw+4,-2,hh),p(hw-4,-2,hh)],IRON[0],1.)
    for xx in (-29,29): solid(c,xx-4,xx+4,1,8,0,7,IRON)


def display_case(c,filled=False):
    hw=63; depth=35
    solid(c,-hw,hw,0,depth,4,33,DARKWOOD,grain=True)
    solid(c,-hw,hw,0,depth,33,40,MAPLE)
    # Shelves and optional pastries sit behind the translucent glass pane.
    for hh in (42,65):
        solid(c,-hw+4,hw-4,3,depth-3,hh-2,hh,STEEL)
        if filled:
            for i,xx in enumerate((-42,-20,3,28,48)):
                x,y=p(xx,11,hh)
                oval(c,x,y-4,9,5,MAPLE,i,width=.7)
                if i%2: c.line([(x-5,y-4),(x+5,y-3)],RED[2],2.)
    q=[p(-hw,0,40),p(hw,0,40),p(hw,0,80),p(-hw,0,80)]
    pane=Canvas(c.size,super_scale=c.s)
    pane.poly(q,(139,191,186,43),GLASS[1],1.)
    pane.poly([p(hw,0,40),p(hw,depth,40),p(hw,depth,94),p(hw,0,80)],(139,191,186,70),GLASS[1],1.)
    pane.poly([p(-hw,0,80),p(hw,0,80),p(hw,depth,94),p(-hw,depth,94)],(177,224,214,100),GLASS[2],1.)
    c.image.alpha_composite(pane.image)
    for xx in (-hw,0,hw): stroke(c,[p(xx,0,40),p(xx,0,80)],STEEL,2.5)
    c.line([p(-hw,0,80),p(hw,0,80),p(hw,depth,94),p(-hw,depth,94),p(-hw,0,80)],STEEL[3],1.7)
    glint=Canvas(c.size,super_scale=c.s)
    glint.poly([p(-53,0,79),p(-42,0,79),p(-20,0,41),p(-27,0,41)],(235,255,250,90),None)
    c.image.alpha_composite(glint.image)


def menu(c,standing=False):
    if standing:
        for xx in (-26,26): stroke(c,[p(xx,22,1),p(xx,8,94)],DARKWOOD,5)
        stroke(c,[p(-30,0,2),p(-25,5,94)],WOOD,5); stroke(c,[p(30,0,2),p(25,5,94)],WOOD,5)
    x,y=103,86 if standing else 108
    rounded(c,x,y,44,37,DARKWOOD,r=3,seed=1)
    rounded(c,x,y,39,32,('#263e37','#39534a','#547363','#8d9b7d'),r=2,seed=2)
    # Pictograms, not illegible pseudo-text: bowl, cup, noodles and price marks.
    for i in range(3):
        yy=y-19+i*17; xx=x-23
        c.line(arc(xx,yy,8,5,0,pi),CREAM[3],1.3)
        c.line([(xx-8,yy),(xx+8,yy)],CREAM[3],1.2)
        for j in range(2): c.line(curve([(xx-3+j*6,yy-2),(xx-4+j*6,yy-6),(xx-2+j*6,yy-9)]),GOLD[3],.75)
        c.line([(x-9,yy-3),(x+10,yy-3)],CREAM[2],1.3)
        c.line([(x-9,yy+2),(x+3,yy+2)],CREAM[2],.8)
        c.disk((x+25,yy),2.5,GOLD[2],None)


def stall(c):
    hw=64
    for xx in (-hw+4,hw-4): leg(c,xx,20,119,pal=DARKWOOD,w=6)
    solid(c,-hw,hw,0,32,1,54,WOOD,grain=True)
    solid(c,-hw-3,hw+3,-2,35,52,59,MAPLE)
    for j,xx in enumerate(range(-54,55,18)):
        color=RED if j%2==0 else CREAM
        c.poly([p(xx-9,0,103),p(xx+9,0,103),p(xx+9,33,120),p(xx-9,33,120)],color[2],color[0],.7)
        c.poly([p(xx-9,0,103),p(xx+9,0,103),p(xx+9,0,96),p(xx,0,92),p(xx-9,0,96)],color[1],color[0],.7)
    for xx in (-43,-14,16,44):
        x,y=p(xx,7,59); tiny_jar(c,x,y,9,(RED,TEAL,GOLD,GREEN)[(xx+43)//29%4])


# --- tableware ----------------------------------------------------------
def plate(c,x,y,rx=37,ry=15,pal=CREAM):
    oval(c,x,y+3,rx,ry,pal,1)
    oval(c,x,y,rx,ry,pal,2)
    oval(c,x,y-1,rx*.76,ry*.70,(pal[0],pal[1],pal[2],pal[3]),3,edge=pal[0],width=.75)
    c.line(arc(x,y-1,rx*.91,ry*.84,pi+.2,2*pi-.2),pal[3],1.1)
    c.line(arc(x,y,rx*.86,ry*.8,.12,pi-.12),pal[0],.65)


def platter(c,tray=False):
    x,y=103,125
    if tray:
        for s in (-1,1): stroke(c,curve([(x+s*42,y-5),(x+s*57,y-5),(x+s*57,y+6),(x+s*42,y+6)]),STEEL,4)
        rounded(c,x,y,46,20,STEEL,r=7,seed=2,kind='metal')
        rounded(c,x,y-1,39,14,IRON,r=5,seed=3,kind='metal')
        c.line([(x-36,y-13),(x+36,y-13)],STEEL[3],1.2)
    else: plate(c,x,y,48,19,CREAM)


def bowl(c,x,y,rx=29,ry=12,depth=22,pal=TEAL):
    oval(c,x,y+depth,rx*.46,4,pal,1)
    pts=curve([(x-rx,y),(x-rx*.84,y+depth*.54),(x-rx*.46,y+depth),
               (x+rx*.46,y+depth),(x+rx*.84,y+depth*.54),(x+rx,y)],closed=True)
    paint(c,pts,pal,2)
    oval(c,x,y,rx,ry,pal,3)
    oval(c,x,y,rx-3,ry-2,(pal[0],pal[0],pal[1],pal[2]),4,width=.8)
    c.line(arc(x,y,rx-1,ry-1,0,pi),pal[3],1.35)
    c.line(arc(x,y+5,rx*.84,ry*.65,.1,pi-.1),pal[2],.9)


def stack(c,bowls=False):
    if bowls:
        for j in range(4): bowl(c,103,117-j*9,29,11,20,TEAL if j%2 else CREAM)
    else:
        for j in range(6): plate(c,103,137-j*4,33,11,CREAM)


def handle(c,points,pal,w=6): stroke(c,curve(points),pal,w)


def teapot(c):
    x,y=96,115
    handle(c,[(x+23,y-20),(x+48,y-28),(x+50,y+2),(x+24,y+12)],TEAL,7)
    spout=curve([(x-23,y+3),(x-44,y-5),(x-53,y-25),(x-48,y-32),(x-39,y-26),(x-35,y-8),(x-21,y-11)],closed=True)
    paint(c,spout,TEAL,8); oval(c,x-47,y-29,5,2.5,TEAL,9)
    oval(c,x,y,31,27,TEAL,10)
    oval(c,x,y-23,20,6,TEAL,11)
    oval(c,x,y-29,6,5,GOLD,12)
    c.line(arc(x,y+1,25,21,0,pi),CREAM[3],1.4)
    c.line(arc(x,y+5,24,18,0,pi),GOLD[2],.8)


def cup(c,kind):
    x,y=98,119
    pal=CREAM if kind=='teacup' else RED
    if kind=='teacup': plate(c,x+3,144,36,11,CREAM)
    handle(c,[(x+19,y-9),(x+34,y-15),(x+38,y-2),(x+29,y+10),(x+18,y+9)],pal,5.5)
    if kind=='teacup': bowl(c,x,y-12,25,10,29,pal)
    else:
        paint(c,curve([(x-22,y-30),(x+22,y-30),(x+21,y+17),(x+12,y+22),(x-12,y+22),(x-21,y+17)],closed=True),pal,3)
        oval(c,x,y-30,22,8,pal,4); oval(c,x,y-30,18,6,(pal[0],pal[0],pal[1],pal[1]),5)
        c.line([(x-15,y-17),(x-15,y+13)],pal[3],1.6)


def pitcher(c):
    x,y=103,104
    handle(c,[(x+22,y-25),(x+43,y-27),(x+47,y+8),(x+23,y+24)],GLASS,6)
    pts=curve([(x-23,y-37),(x+22,y-36),(x+20,y-18),(x+29,y+27),(x+18,y+42),(x-20,y+42),(x-29,y+25),(x-20,y-18)],closed=True)
    c.poly(pts,(145,197,193,90),GLASS[0],1.2)
    water=curve([(x-21,y-3),(x+22,y-3),(x+25,y+25),(x+17,y+38),(x-18,y+38),(x-25,y+25)],closed=True)
    c.poly(water,(112,180,199,170),GLASS[1],.8)
    c.oval((x,y-2),21,7,(186,229,233,155),GLASS[2],.75)
    c.oval((x,y-36),22,8,(95,145,150,80),GLASS[2],2.)
    c.line(curve([(x-20,y-36),(x-31,y-39),(x-35,y-34),(x-21,y-29)]),GLASS[2],2)
    c.line([(x-17,y-24),(x-19,y+29)],GLASS[3],2.2)
    c.line([(x+22,y+8),(x+24,y+25)],GLASS[3],1.)


def takeout(c,kind):
    x,y=103,118
    if kind=='box':
        pts=[(x-36,y-24),(x+34,y-24),(x+26,y+26),(x-26,y+26)]
        paint(c,pts,PAPER,1,kind='paper')
        c.poly([(x+34,y-24),(x+44,y-36),(x+34,y+14),(x+26,y+26)],PAPER[0],INK,.8)
        c.poly([(x-36,y-24),(x-20,y-45),(x+18,y-45),(x+44,y-36),(x+34,y-24)],PAPER[2],INK,.9)
        c.line([(x-20,y-45),(x,y-30),(x+18,y-45)],PAPER[0],1.)
        c.line([(x,y-21),(x,y+23)],PAPER[1],.8)
        c.oval((x,y),13,12,RED[1],RED[0],.8)
        c.line(arc(x,y,8,4,0,pi),CREAM[3],1.3); c.line([(x-8,y),(x+8,y)],CREAM[3],1.3)
    else:
        bowl(c,x,y-3,34,12,25,PAPER)
        oval(c,x,y-7,36,13,CREAM,5); oval(c,x,y-7,30,10,CREAM,6,width=.7)
        c.line(arc(x,y-7,32,11,pi+.1,2*pi-.1),CREAM[3],1.2)
        c.box((x+29,y-4),5,3,CREAM[2],INK,.6,r=2)


def sauce_dish(c): bowl(c,103,127,25,10,12,CREAM)


def crock_tools(c,chopsticks=False):
    x,y=103,120
    if chopsticks:
        for i in range(8):
            xx=x-16+i*4; stroke(c,[(xx,y+5),(xx+(i-3.5)*2,y-61+i%3*5)],WOOD,2.5)
    else:
        for i,(dx,dy) in enumerate(((-18,-51),(-8,-64),(6,-55),(17,-47))):
            stroke(c,[(x+dx*.3,y+4),(x+dx,y+dy)],STEEL,2.8)
            if i%2: oval(c,x+dx,y+dy-5,6,9,STEEL,i,kind='metal')
            else: rounded(c,x+dx,y+dy-5,6,10,STEEL,2,i,kind='metal')
    paint(c,curve([(x-23,y-7),(x+23,y-7),(x+20,y+27),(x-20,y+27)],closed=True),TEAL,1)
    c.line(arc(x,y-6,23,5,0,pi),TEAL[3],2.)
    for yy in (y+7,y+21): c.line([(x-18,yy),(x+18,yy)],CREAM[2],.9)


def caddy(c):
    x,y=103,132
    rounded(c,x,y,39,14,STEEL,4,1,kind='metal')
    for xx,pal in ((x-25,RED),(x-7,GOLD),(x+14,CREAM),(x+28,TEAL)):
        rounded(c,xx,y-23,7,19,pal,3,2)
        if pal in (RED,GOLD): c.poly([(xx-4,y-39),(xx+4,y-39),(xx+1,y-48),(xx-1,y-48)],pal[2],INK,.7)
        else: oval(c,xx,y-41,7,3,STEEL,3)
        c.line([(xx-4,y-32),(xx-4,y-12)],pal[3],.9)
    handle(c,[(x-33,y-1),(x-33,y-50),(x+33,y-50),(x+33,y-1)],STEEL,3)
    c.line([(x-37,y+4),(x+37,y+4)],STEEL[3],1.7)


def napkin(c):
    x,y=103,122
    rounded(c,x,y,23,25,STEEL,5,1,kind='metal')
    rounded(c,x,y,18,18,IRON,3,2)
    c.poly([(x-13,y+13),(x+13,y+13),(x+13,y-3),(x+6,y-13),(x-4,y-12),(x-13,y-2)],CREAM[3],CREAM[0],.7)
    c.line([(x-11,y+8),(x+11,y+8)],CREAM[1],.8)
    c.line([(x-18,y-18),(x+18,y-18)],STEEL[3],1.1)


def ticket_spike(c):
    x,y=103,145
    oval(c,x,y,18,5,STEEL,1,kind='metal')
    stroke(c,[(x,y-2),(x,y-65)],STEEL,2.5)
    for i in range(4):
        yy=y-13-i*4
        c.poly([(x-23,yy-11),(x+14,yy-13),(x+22,yy+2),(x-17,yy+5)],PAPER[2],PAPER[0],.7)
        for j in range(3): c.line([(x-12,yy-7+j*3),(x+7+j*2,yy-8+j*3)],PAPER[0],.6)
    c.line([(x,y-36),(x,y-65)],STEEL[3],1.1)


def bus_tub(c,rice=False):
    x,y=103,119
    pal=TEAL if rice else IRON
    pts=[(x-42,y-25),(x+42,y-25),(x+34,y+27),(x-34,y+27)]
    paint(c,pts,pal,1)
    oval(c,x,y-25,43,13,pal,2)
    oval(c,x,y-25,37,9,(pal[0],pal[0],pal[1],pal[2]),3)
    if rice:
        oval(c,x,y-25,35,8,CREAM,4)
        rng=Random(83)
        for _ in range(85):
            a=rng.uniform(0,2*pi); r=rng.random()**.5
            c.oval((x+32*r*cos(a),y-25+7*r*sin(a)),1.9,.65,CREAM[3],CREAM[0],.35,angle=rng.uniform(-1.5,1.5))
    else:
        for xx in (-36,36): c.box((x+xx,y-17),5,3,IRON[0],STEEL[1],.7,r=2)
    c.line(arc(x,y-25,42,12,0,pi),pal[3],1.4)
    if rice: c.box((x,y+5),13,8,PAPER[2],PAPER[0],.7,r=2)


def dish_rack(c):
    for x in (-42,42): leg(c,x,0,8,pal=IRON,w=4)
    solid(c,-46,46,0,31,4,8,STEEL)
    for i in range(6):
        x,y=p(-32+i*13,13,29)
        c.oval((x,y),9,25,CREAM[2],INK,.8,angle=-.20)
        c.oval((x-1,y-1),6,21,CREAM[3],CREAM[0],.65,angle=-.20)
    for xx in range(-43,44,13):
        stroke(c,[p(xx,0,7),p(xx,0,27),p(xx,31,27),p(xx,31,7)],STEEL,1.7)
    stroke(c,[p(-46,0,15),p(46,0,15)],STEEL,2.3)


def make_prop(size,draw,material,mirror=False):
    def layers():
        c=Canvas((220,180),super_scale=3); draw(c); im=c.finish(); bbox=im.getbbox()
        if bbox is None or bbox[0]<=0 or bbox[1]<=0 or bbox[2]>=220 or bbox[3]>=180:
            raise ValueError(f'Empty or clipped restaurant art: {draw}: {bbox}')
        im=im.crop(bbox)
        if mirror: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        w,h=size; factor=min((w-8)/im.width,(h-8)/im.height,1.)
        if factor<1:
            im=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
            im=im.crop(im.getbbox())
        result=Image.new('RGBA',size); result.alpha_composite(im,((w-im.width)//2,h-4-im.height))
        return (result,)
    return PropArt(size,layers,material)


# New IDs deliberately avoid the legacy generic vessels, crates, tables,
# existing noodle market fixtures, and all previously published food props.
ROSTER=(
    ('table_small',(120,100),'wood',table,False),
    ('table_large',(184,112),'wood',partial(table,large=True),False),
    ('table_runner',(120,100),'wood',partial(table,cloth=True),False),
    ('round_table',(112,96),'wood',round_table,False),
    ('wood_stool',(64,64),'wood',stool,False),
    ('counter_stool',(64,92),'metal',partial(stool,counter=True),False),
    ('dining_chair',(64,112),'wood',chair,False),
    ('bench',(144,70),'wood',bench,False),
    ('booth_left',(136,112),'wood',partial(bench,booth=True),False),
    ('booth_right',(136,112),'wood',partial(bench,booth=True),True),
    ('service_counter',(180,112),'wood',counter,False),
    ('prep_counter',(180,112),'metal',partial(counter,prep=True),False),
    ('open_shelf',(136,156),'wood',shelf,False),
    ('stocked_pantry_shelf',(136,156),'wood',partial(shelf,stocked=True),False),
    ('produce_crate_empty',(112,80),'wood',crate,False),
    ('produce_crate_full',(112,88),'wood',partial(crate,filled=True),False),
    ('woven_basket_empty',(100,80),'wood',basket,False),
    ('woven_basket_full',(100,88),'wood',partial(basket,filled=True),False),
    ('refrigerator',(120,156),'metal',cooler,False),
    ('drink_vending_machine',(120,156),'metal',partial(cooler,vending=True),False),
    ('display_case_empty',(164,120),'glass',display_case,False),
    ('display_case_pastry',(164,120),'glass',partial(display_case,filled=True),False),
    ('menu_board',(104,96),'wood',menu,False),
    ('menu_a_frame',(104,124),'wood',partial(menu,standing=True),False),
    ('market_stall',(184,160),'wood',stall,False),
    ('serving_tray',(120,60),'metal',partial(platter,tray=True),False),
    ('serving_platter',(112,60),'ceramic',platter,False),
    ('plate_stack',(88,64),'ceramic',stack,False),
    ('ramen_bowl_stack',(88,92),'ceramic',partial(stack,bowls=True),False),
    ('teapot',(120,84),'ceramic',teapot,False),
    ('empty_teacup',(88,64),'ceramic',partial(cup,kind='teacup'),False),
    ('empty_diner_mug',(80,76),'ceramic',partial(cup,kind='mug'),False),
    ('water_pitcher_glass',(100,108),'glass',pitcher,False),
    ('takeout_carton',(100,96),'paper',partial(takeout,kind='box'),False),
    ('takeout_bowl_lidded',(96,72),'paper',partial(takeout,kind='bowl'),False),
    ('empty_sauce_dish',(64,48),'ceramic',sauce_dish,False),
    ('chopstick_holder',(72,104),'ceramic',partial(crock_tools,chopsticks=True),False),
    ('utensil_crock',(80,108),'ceramic',crock_tools,False),
    ('condiment_caddy',(96,88),'metal',caddy,False),
    ('napkin_dispenser',(64,72),'metal',napkin,False),
    ('order_ticket_spike',(64,88),'metal',ticket_spike,False),
    ('bussing_tub',(104,76),'plastic',bus_tub,False),
    ('rice_bin_open',(104,76),'plastic',partial(bus_tub,rice=True),False),
    ('dish_rack',(120,92),'metal',dish_rack,False),
)
ART={f'noodle_restaurant_{name}':make_prop(size,draw,material,mirror) for name,size,material,draw,mirror in ROSTER}
TARGETS=targets(ART)
