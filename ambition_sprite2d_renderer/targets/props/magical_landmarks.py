"""Magic Dimension landmarks, as independent frontal XY elevations.

The large shapes are scenery at authored depths, not new room geometry.
Architectural pieces have no doors; the garden trellises remain open lattice.
Plants and rock forms are static, with no implied animated inhabitants.
"""
from functools import partial
from math import sin, cos, pi
from random import Random

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star
from .magical_near_landscape import blade, blossom

INK='#604368'; GOLD='#f9cb76'; LIGHT='#fff1d8'


def rail(c, v):
    w,h=c.size; b=h-15
    for x in (25,w-25):
        c.poly([(x-11,b),(x-11,33),(x-7,25),(x+7,25),(x+11,33),(x+11,b)],'#ad84af',INK,1.5)
        c.line([(x-6,35),(x-6,b-4)],'#ebcbd8',2)
        star(c,x,19,9,GOLD,INK)
    for y in (47,b-12):
        c.line([(28,y),(w-28,y)],INK,7);c.line([(28,y-1),(w-28,y-1)],'#d7abd0',4)
    for x in range(51,w-45,39):
        c.line([(x,49),(x,b-13)],'#b38bb7',3)
        q=curve([(x,55),(x+12,67),(x,82),(x-12,67),(x,55)])
        c.line(q,'#d3a0bf',2); c.disk((x,67),2.8,GOLD,None)
    for x in range(70,w-45,78):
        c.poly([(x-10,38),(x+10,38),(x,50)],('#5caaa5','#dc7aaf')[v],INK,.9)


def trellis(c,v):
    w,h=c.size;b=h-18; left=49;right=w-49; mid=w/2
    # Two slender uprights support an open, curved garden arbor.
    for x in (left,right):
        c.poly([(x-18,b),(x-13,b-17),(x-9,115),(x+9,115),(x+13,b-17),(x+18,b)],'#9b72a4',INK,1.8)
        c.line([(x-4,b-20),(x-4,122)],'#e8c9df',2)
        for y in (130,b-25):c.line([(x-13,y),(x+13,y)],GOLD,4)
    for delta in (0,23):
        pts=curve([(left,124+delta),(left+27,83+delta),(mid-65,52+delta),(mid,31+delta),(mid+65,52+delta),(right-27,83+delta),(right,124+delta)])
        c.line(pts,INK,9);c.line(pts,'#ca9bc8',5)
    for i in range(9):
        x=left+10+(right-left-20)*i/8; y=39+74*(abs(x-mid)/(mid-left))**1.6
        c.line([(x,y),(x,y+25)],'#b582b5',3)
    star(c,mid,25,14,GOLD,INK)
    rng=Random(818+v)
    for side,x in ((1,left),(-1,right)):
        q=curve([(x,b-12),(x+side*18,b*.73),(x-side*13,b*.52),(x+side*16,118),(mid-side*30,56)])
        c.line(q,'#377d7b',4)
        for j in range(0,len(q),max(1,len(q)//22)):
            a,y=q[j]; s=(-1)**j
            blade(c,(a,y),(a+s*rng.uniform(15,27),y-rng.uniform(7,21)),5,'#69b6a3',s*3)
        for i in (0.22,.39,.56,.75,.94):
            a,y=q[int(i*(len(q)-1))]; blossom(c,a,y,11,('#ec88b9','#f5cb78')[v],int(i*10)%3)


def cascade_tree(c,v):
    w,h=c.size;b=h-15;x=w*.48;rng=Random(820+v)
    trunk=curve([(x-31,b),(x-16,b-90),(x-20,b-220),(x+2,105),(x+18,89),(x+25,154),(x+16,b-140),(x+26,b-63),(x+39,b)])
    c.poly(trunk,'#825a84',INK,2)
    c.line(curve([(x-7,b-8),(x-3,b-134),(x+3,b-235),(x+13,128)]),'#c18dab',3)
    # Fan-shaped, flowering branches; the fine pendants are attached leaves.
    for k,(dx,dy) in enumerate(((-170,-270),(-135,-353),(-49,-416),(62,-387),(140,-327),(178,-257))):
        ex=x+dx;ey=b+dy
        q=curve([(x,b-190-k*7),(x+dx*.44,b-260-k*4),(ex,ey)])
        c.line(q,'#80577e',14-k);c.line(q,'#c99ab7',2)
        for j in range(7):
            a,y=q[int((.38+.60*j/6)*(len(q)-1))];length=rng.uniform(42,103)
            s=(-1)**j; end=(a+s*11,y+length)
            c.line(curve([(a,y),(a+s*9,y+length*.46),end]),'#438b8b',2)
            for t in (.25,.49,.73):
                xx=a+s*10*t; yy=y+length*t
                blade(c,(xx,yy),(xx+s*17,yy+12),5,('#5fa9a1','#96c9a7','#b6d7a4')[j%3],s*4)
                if j%2==0: blossom(c,xx-s*6,yy+4,9,('#e88aba','#b49bdf')[v],1)
            blossom(c,*end,11,('#f8c56d','#e8a6d0')[v],j%3)
        for j in range(5):
            a=ex+rng.uniform(-24,24); y=ey+rng.uniform(-19,15)
            blossom(c,a,y,rng.uniform(10,17),('#f5b8c9','#f5d485','#ad9bdf')[(j+v)%3],j%3)


def water_bloom(c,v):
    w,h=c.size;b=h-17;rng=Random(831+v)
    for j in range(12):
        x=42+j*(w-84)/11;dx=rng.uniform(-20,20); ht=rng.uniform(h*.25,h*.72)
        blade(c,(x,b),(x+dx,b-ht),rng.uniform(7,13),('#3a8b86','#62ad9d','#9ec8a4')[j%3],dx*.35)
    for j,(u,height,r) in enumerate(((.18,.52,22),(.37,.66,27),(.61,.56,25),(.83,.68,22))):
        x=w*u; y=b-h*height; dx=(-1)**j*12
        c.line(curve([(x,b),(x+dx,b-h*height*.5),(x+dx,y)]),'#377d82',4)
        # Large open water-irises with distinct drooping outer petals.
        for k in range(3):
            a=k*2*pi/3-pi/2
            blade(c,(x+dx,y),(x+dx+r*cos(a),y+r*sin(a)),r*.39,('#9e88d3','#dd8dbd')[v],4)
            a+=pi/3
            blade(c,(x+dx,y),(x+dx+r*.82*cos(a),y+r*.82*sin(a)+9),r*.29,'#eed1e5',-4)
        c.disk((x+dx,y),5,GOLD,INK,1)


def sandstone(c,v):
    w,h=c.size;b=h-14
    # Connected natural arch with a genuine transparent opening.
    # Eroded shoulders and non-horizontal crown, no implied walkable face.
    left=curve([(20,b),(44,b-83),(82,b-126),(98,b-212),(145,b-285),(218,b-340),(294,b-367),(365,b-340),(429,b-300),(477,b-217),(497,b-142),(540,b-60),(w-20,b)])
    opening=curve([(w-105,b),(w-153,b-67),(w-170,b-160),(w-213,b-225),(w-270,b-245),(w-337,b-230),(w-386,b-175),(w-400,b-94),(w-445,b)])
    outline=left+opening
    c.poly(outline,'#b981aa' if v else '#d394a8','#a66c94',2)
    # Strata follow the rock shape along the upper span and down each leg.
    for j,col in enumerate(('#efbca9','#b976a0','#f2ccaa','#cd8eab')):
        y=b-314+j*15
        c.line(curve([(147+j*8,y+32),(217,y-1),(290,y-18),(365,y-3),(426-j*6,y+31)]),col,6)
    for side,arr in ((-1,[(55,b-24),(80,b-51),(116,b-68)]),(1,[(w-100,b-30),(w-83,b-13),(w-58,b-7)])):
        for j,col in enumerate(('#efbca9','#b976a0','#f2ccaa')):
            dx=side*j*4; dy=-j*23
            pts=[(x+dx,y+dy) for x,y in arr]
            c.line(pts,col,6)
    rng=Random(840+v)
    for j in range(18):
        x=rng.uniform(200,390); y=b-302+rng.uniform(-12,20)
        c.line([(x,y),(x+5,y+1)],'#f3cbb6',1.1)


def desert_bluff(c,v):
    w,h=c.size;b=h-15
    profile=curve([(18,b-18),(48,b-93),(87,b-106),(112,b-188),(160,b-242),(190,b-234),(228,b-181),(280,b-190),(310,b-124),(w-18,b-20)])
    c.poly(profile+[(w-18,b),(18,b)],'#ba799c',INK,1.6)
    for j,col in enumerate(('#dc9fa8','#f0c4a6','#c58aa5','#e5b1a9','#a66e98')):
        pts=[(x,y+(b-y)*(.13+j*.16+.035*sin(x*.033+j+v))) for x,y in profile]
        c.poly(pts+[(w-18,b),(18,b)],col,None)
        c.line(pts,tint(col,LIGHT,.32),1.4)
    for x in (90,218,286):
        y=min(profile,key=lambda p:abs(p[0]-x))[1];ht=18+(x%17)
        for k in range(5):blade(c,(x,y+7),(x+(k-2)*8,y-ht+4*abs(k-2)),4,('#418e90','#7db5a6')[v],0)


def cloud_tower(c,v):
    w,h=c.size;b=h-18
    # Billowing vertical cloud architecture, with tapering top and soft bands.
    for i,(u,y,rx,ry) in enumerate(((.50,.82,.37,.13),(.28,.69,.22,.16),(.69,.68,.25,.15),(.48,.52,.30,.19),(.30,.36,.17,.14),(.61,.31,.21,.16),(.47,.16,.18,.12))):
        x=u*w; yy=y*h; a=rx*w; r=ry*h
        c.oval((x+4,yy+10),a,r,'#bba3d6',None)
        c.oval((x,yy),a,r,('#dbc4ee','#e6cdef')[v],None)
        c.oval((x-a*.12,yy-r*.23),a*.78,r*.67,'#f2dfed',None)
        pts=curve([(x-a*.65,yy+3),(x-a*.25,yy-r*.30),(x+a*.08,yy-r*.17),(x+a*.37,yy+2),(x+a*.18,yy+r*.20)])
        c.line(pts,'#cbb0e2',2)
    star(c,w*.48,h*.17,15,'#fce4aa')


def geode(c,v):
    w,h=c.size;cx=w*.50;cy=h*.51;rng=Random(860+v)
    def ring(rx,ry,k):
        return [(cx+rx*cos(a)*(1+.07*sin(a*5+v)+.04*cos(a*9+k)),cy+ry*sin(a)*(1+.06*cos(a*4+v)+.05*sin(a*7))) for a in [j*2*pi/96 for j in range(96)]]
    for i,(u,col) in enumerate(((1,'#4a365e'),(.92,'#70518a'),(.84,'#a17ab3'),(.75,'#765a9b'),(.66,'#bd90bc'),(.56,'#503c70'))):
        c.poly(ring(w*.44*u,h*.42*u,i),col,None)
    for j in range(20):
        a=j*2*pi/20; ux=cos(a);uy=sin(a); x=cx+w*.24*ux; y=cy+h*.23*uy
        dx=-ux*rng.uniform(13,31);dy=-uy*rng.uniform(13,31);nx=-uy*7;ny=ux*7
        pts=[(x+nx,y+ny),(x+dx*.58+nx*.70,y+dy*.58+ny*.70),(x+dx,y+dy),(x+dx*.58-nx*.70,y+dy*.58-ny*.70),(x-nx,y-ny)]
        col=('#9a89cb','#d9a8c9','#83b4ce','#e3b9a5')[(j+v)%4]
        c.poly(pts,col,'#85669c',1)
        c.line([pts[0],pts[2]],tint(col,LIGHT,.5),1)
    # Fused star-shaped minerals: solid deposit, not an opening or pickup.
    for u,y,r in ((.41,.45,13),(.58,.49,19),(.47,.61,10)):
        star(c,w*u,h*y,r,('#d6bbdf','#c1badf')[v],'#9176b3')


def cave_column(c,v):
    w,h=c.size;b=h-36;x=w*.50
    outline=curve([(29,40),(w-29,40),(w*.71,h*.19),(w*.61,h*.34),(w*.66,h*.52),(w*.79,h*.71),(w-25,b),(25,b),(w*.20,h*.76),(w*.33,h*.60),(w*.38,h*.42),(w*.28,h*.25)],closed=True)
    c.poly(outline,'#65477f','#503765',2)
    for i,col in enumerate(('#8a619c','#b184b2','#79558f','#9d71aa')):
        dx=(i-1.5)*17;pts=curve([(x+dx*2,48),(x+dx,h*.22),(x+dx*.74,h*.43),(x+dx*1.08,h*.63),(x+dx*2.3,b-8)])
        c.line(pts,col,4 if i==1 else 2)
    for y,r in ((h*.21,10),(h*.47,8),(h*.76,12)):
        c.disk((x,y),r*1.2,'#51376c','#a57bb2',1.8);star(c,x,y,r*.65,('#d7a8ca','#b7bfdc')[v])


GROUPS=(('rail',(360,130),rail,'stone'),('trellis',(380,340),trellis,'plant'),
        ('cascade_tree',(480,520),cascade_tree,'plant'),('water_bloom',(320,210),water_bloom,'plant'),
        ('sandstone_arch',(620,440),sandstone,'stone'),('desert_bluff',(360,300),desert_bluff,'stone'),
        ('cloud_tower',(460,470),cloud_tower,'air'),('geode',(420,290),geode,'stone'),
        ('cave_column',(260,560),cave_column,'stone'))
ART={f'magical_landmark_{name}_{v}':flat_art(size,partial(painter,v=v),material)
     for name,size,painter,material in GROUPS for v in range(2)}
TARGETS=targets(ART)
