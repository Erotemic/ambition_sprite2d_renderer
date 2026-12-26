"""Modular front-elevation capital infrastructure.

All dimensions are logical world units. Deck and guardrail are separate
cards; rails and details are visual-only. Stairs and ladders publish their
actual traversable edge/endpoints, not a second independently tuned geometry.
"""
from functools import partial
from math import ceil, sin, pi
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_layers import INK, IRON, GOLD, CREAM

METAL='#495556'; HI='#85958e'; DARK='#303c3e'; TIMBER='#9d7751'; STONE='#c6a47c'
# Fixed-span modules, selectable in the authoring scene. No anisotropic scale.
SPANS=(100,120,140,160,180,200,220,240,260,280,300,310,320,330,340,350,360,370,380,390,400,420,440,460,480,500,520,540,560,580,600,620,640,660,680,700,720,740,760,780,800,820,840,860,880,900,920,940,960,980,1000,1040,1080,1120,1160,1200)
STAIR_SPANS=(180,200,220,240,260,280,300,320,340,360,380,400,420,440)
RISES=(232,)
LADDER_HEIGHTS=(232,282,300,514,746,978)
MARGIN=12
RAIL_HEIGHT=84


def rail(c,length):
    x0=MARGIN;x1=x0+length;y=100
    # Separate transparent railing. Open gaps between balusters.
    for yy in (y-RAIL_HEIGHT,y-38):
        c.line([(x0,yy),(x1,yy)],DARK,5)
        c.line([(x0,yy-1),(x1,yy-1)],HI,1.4)
    n=max(1,round(length/66))
    for i in range(n+1):
        x=x0+length*i/n
        c.line([(x,y-RAIL_HEIGHT),(x,y-1)],DARK,6)
        c.line([(x-1.3,y-RAIL_HEIGHT+4),(x-1.3,y-1)],HI,1.5)
        c.disk((x,y-RAIL_HEIGHT),4.1,'#a78a5c',DARK,.8)
        rect(c,x-6,y-5,x+6,y+2,METAL,DARK,.8)
    for i in range(n):
        a=x0+length*i/n;b=x0+length*(i+1)/n
        for t in (1/3,2/3):
            x=a+(b-a)*t;c.line([(x,y-RAIL_HEIGHT+4),(x,y-5)],METAL,2.1)


def deck(c,length):
    x0=MARGIN;x1=x0+length;y=18
    rect(c,x0,y,x1,y+17,TIMBER,DARK,1.5)
    rect(c,x0,y,x1,y+4,STONE,INK,.7)
    c.line([(x0+1,y+1),(x1-1,y+1)],CREAM,1.2)
    rect(c,x0,y+17,x1,y+24,METAL,DARK,1.1)
    for xx in range(x0+15,x1-7,34):
        c.line([(xx,y+5),(xx,y+16)],'#6e523c',.85)
        c.disk((xx-6,y+20),1.5,'#c5b49a',DARK,.5)
    n=max(1,ceil(length/138))
    for i in range(n):
        a=x0+length*i/n+8;b=x0+length*(i+1)/n-8
        p=(a,y+28);q=(b,y+28);r=((a+b)/2,y+91)
        for x in (p,q):
            c.line([x,r],DARK,7);c.line([(x[0],x[1]-1),(r[0],r[1]-1)],HI,1.6)
        rect(c,r[0]-8,r[1]-6,r[0]+8,r[1]+6,METAL,DARK,1)
        c.disk(r,2.4,'#beaa8f',DARK,.6)


def stairs(c,length,rise,up):
    # The endpoints are x=12 and x=12+length, with y=100 or 100+rise.
    # Treads are frontal bands, not exposed 3D stair tops.
    x0=MARGIN;n=12
    def point(i):
        return x0+length*i/n,100+rise*(1-i/n if up else i/n)
    for i in range(n):
        a,ya=point(i);b,yb=point(i+1);y=min(ya,yb)
        rect(c,a,y,b,y+12,TIMBER,DARK,1)
        c.line([(a+1,y+1),(b-1,y+1)],CREAM,1)
        x=a if up else b
        c.line([(x,y+12),(x,y+abs(yb-ya)+9)],DARK,3)
    for i in (0,3,6,9,12):
        x,y=point(i)
        c.line([(x,y-RAIL_HEIGHT),(x,y+7)],DARK,5)
        c.line([(x-1,y-RAIL_HEIGHT+3),(x-1,y+6)],HI,1.4)
        c.disk((x,y-RAIL_HEIGHT),3.5,GOLD,DARK,.8)
        if 0<i<n:
            s=-1 if up else 1
            c.line([(x,y+8),(x,y+61),(x+36*s,y+33)],DARK,5)
            rect(c,x-6,y+56,x+6,y+66,METAL,DARK,.9)
    for off in (RAIL_HEIGHT,42):
        pts=[(x,y-off) for x,y in map(point,range(n+1))]
        c.line(pts,DARK,4);c.line([(x,y-1) for x,y in pts],HI,1.3)
    # Diagonal stringer under the treads.
    c.line([(x,y+16) for x,y in map(point,range(n+1))],DARK,5)


def ladder(c,height):
    x0,x1=13,51;y0=12;y1=12+height
    for x in (x0,x1):
        c.line([(x,y0),(x,y1)],DARK,6)
        c.line([(x-1,y0),(x-1,y1)],HI,1.5)
    n=ceil(height/27)
    for i in range(n+1):
        yy=y0+height*i/n;c.line([(x0,yy),(x1,yy)],DARK,5)
        c.line([(x0+2,yy-1),(x1-2,yy-1)],HI,1.2)
    for i in range(0,n+1,4):
        yy=y0+height*i/n
        for x in (x0,x1):rect(c,x-4,yy-4,x+4,yy+4,METAL,DARK,.6)


def edge(c,length):
    x0=MARGIN;x1=x0+length;y=10
    rect(c,x0,y,x1,y+13,'#c6a47c','#705943',1.1)
    c.line([(x0+1,y+1),(x1-1,y+1)],CREAM,1.3)
    rect(c,x0,y+13,x1,y+30,'#a17c5a','#705943',1)
    for x in range(x0+24,x1-4,48):c.line([(x,y+14),(x,y+30)],'#765c44',1)


def roof_vents(c):
    # Frontal utility silhouettes; no door-shaped openings.
    rect(c,14,39,92,81,'#6b7771',DARK,1.2)
    rect(c,9,33,97,41,'#acb3a2',DARK,1.2)
    for yy in range(47,76,6):c.line([(24,yy),(82,yy)],DARK,2)
    rect(c,113,19,133,81,'#6c665b',DARK,1.3)
    rect(c,108,14,138,23,'#a39880',DARK,1.2)
    c.line([(119,25),(119,78)],'#b7a994',1.5)


def laundry(c,length):
    pts=[(12+length*i/40,15+18*sin(pi*i/40)) for i in range(41)]
    c.line(pts,'#665c49',2)
    for i in range(1,7):
        t=i/8;x=12+length*t;y=15+18*sin(pi*t)
        ww=min(32,length/12);hh=25+(i%3)*9
        col=('#bf8c68','#bdb69a','#75948a','#e1c798')[i%4]
        c.poly([(x-ww/2,y),(x+ww/2,y+2),(x+ww/2-2,y+hh),(x-ww/2+2,y+hh-2)],col,'#8c7760',.7)
        c.line([(x,y+5),(x+2,y+hh-4)],'#b59c7b',.8)

ART={}
SPAN_TARGETS={
    'rail': (100,120,140,180,200,220,300,360,380,460,540,840,880),
    'deck': (240,360,540,840,880,1200),
    'edge': (600,660,760,1040),
}
for kind,height,draw in (('rail',112,rail),('deck',126,deck),('edge',52,edge)):
    for span in SPAN_TARGETS[kind]:
        ART[f'frontier_urban_{kind}_{span}']=flat_art((span+24,height),partial(draw,length=span),'metal' if kind!='edge' else 'stone')
for span in (240,380):
    ART[f'frontier_urban_laundry_{span}']=flat_art((span+24,90),partial(laundry,length=span),'cloth')
for span in (360,380):
    for up in (True,False):
        ART[f'frontier_urban_stair_{span}_232_{"up" if up else "down"}']=flat_art((span+24,418),partial(stairs,length=span,rise=232,up=up),'metal')
for height in (282,514,746,978):
    ART[f'frontier_urban_ladder_{height}']=flat_art((64,height+24),partial(ladder,height=height),'metal')
ART['frontier_urban_roof_vents']=flat_art((150,94),roof_vents,'metal')
ROLES={name:'middle' for name in ART}
TARGETS=targets(ART)
