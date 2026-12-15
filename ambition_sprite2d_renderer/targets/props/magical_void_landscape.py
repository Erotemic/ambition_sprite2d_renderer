"""Frontal architectural elevations for Magical's occupied castle and Void.

The castle retains its former purple and gold masonry. In the Void proper
all new art is achromatic. Existing props, terrain openings and map geometry
remain owned by the room; no prospective doors or new platforms are implied.
"""
from functools import partial
from math import cos, sin, pi
from random import Random
from PIL import Image

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve, tint


def rect(c, x, y, r, b, col):
    c.poly([(x,y),(r,y),(r,b),(x,b)],col,None)


def star(c,x,y,r,fill,edge=None):
    pts=[(x+cos(-pi/2+i*pi/5)*r*(1 if i%2==0 else .43),y+sin(-pi/2+i*pi/5)*r*(1 if i%2==0 else .43)) for i in range(10)]
    c.poly(pts,fill,edge,1.3)


def arch(x, y, rx, ry, bottom):
    """Pointed lancet, top at y-ry, spring at y, sill at bottom."""
    left=curve([(x-rx,bottom),(x-rx,y),(x-rx*.76,y-ry*.47),(x-rx*.32,y-ry*.82),(x,y-ry)])
    return left+[(2*x-u,v) for u,v in left[::-1]][1:]


def wall_courses(c, pal, variant):
    w,h=c.size
    rect(c,0,0,w,h,pal[0])
    for j,y in enumerate(range(-8,h,37)):
        for k,x in enumerate(range(-74 if j%2 else -37,w,74)):
            col=pal[1+(j+k+variant)%3]
            rect(c,x+1,y+1,x+72,y+35,col)
            c.line([(x+3,y+3),(x+70,y+3)],pal[4],1)
    for y in (11,h-27,h-10):
        rect(c,0,y,w,y+5,pal[4])


CASTLE=('#302338','#4f3a60','#584168','#543c62','#725578')
CELLAR=('#201927','#352840','#3a2e48','#30283b','#4f3d56')
VOID=('#171717','#292929','#303030','#262626','#3d3d3d')
GOLD='#ba9866'


def castle_window(c,v):
    w,h=c.size;x=w*.5
    wall_courses(c,CASTLE,v)
    outer=arch(x,209,117,136,461)
    inner=arch(x,222,92,113,434)
    c.poly(outer,'#32263f','#9475a0',3)
    c.poly(arch(x,216,108,126,448),'#80658c','#a28aab',2)
    # Empty glass aperture is transparent, so the distant landscape really
    # is a separate layer. No painted oblique window return.
    c.poly(inner,(0,0,0,0),None)
    c.line(inner,'#ba9db7',2.3,closed=True)
    c.line([(x,112),(x,433)],'#69546e',8)
    c.line([(x-2,126),(x-2,432)],'#9a789b',2)
    c.line([(x-92,256),(x+92,256)],'#745b7c',7)
    for side in (-1,1):
        q=curve([(x+side*84,218),(x+side*40,181),(x+side*7,153),(x,112)])
        c.line(q,'#8d7092',3)
    for y,r in ((484,10),(527,7)):
        c.disk((x,y),r+6,'#32283b','#896d8e',1.5);star(c,x,y,r,GOLD)
    rect(c,x-126,449,x+126,465,'#81698d');rect(c,x-126,449,x+126,453,'#c2a4b9')
    # The wall's lower panelling is a single frontal elevation.
    for x0 in (34,w-82):
        rect(c,x0,474,x0+48,h-45,'#44334f')
        c.line([(x0+3,479),(x0+45,479),(x0+45,h-50),(x0+3,h-50)],'#8b6c8c',1.5,closed=True)


def castle_horizon(c,v):
    w,h=c.size;b=h-18;rng=Random(3200+v)
    # Separate distant horizon, seen through the high windows.
    for k in range(3):
        points=[(16,b-70-k*40)]
        for j in range(1,11):
            x=16+j*(w-32)/11; points.append((x,b-80-k*44-rng.uniform(0,78)))
        points.append((w-16,b-62-k*44));c.poly(curve(points)+[(w-16,b),(16,b)],('#675071','#7d6086','#9a7a96')[2-k],None)
    for i,(x,ht,bw) in enumerate(((.22,112,48),(.32,156,38),(.67,144,62),(.76,106,34))):
        x*=w;y=b-ht
        rect(c,x-bw/2,y,x+bw/2,b,'#57435f')
        c.poly([(x-bw*.65,y),(x,y-30),(x+bw*.65,y)],'#4c3955',None)
        for yy in range(int(y+21),int(b-10),30):rect(c,x-3,yy,x+3,yy+9,'#b28b9b')
    for i in range(16):
        x=rng.uniform(30,w-30);y=rng.uniform(28,h*.38);star(c,x,y,rng.uniform(2,4),'#e5c4b7')
    x=w*(.36 if v else .69);y=60
    c.disk((x,y),25,'#e5c8b0',None);c.disk((x+10,y-7),24,(0,0,0,0),None)


def pilaster(c,v):
    w,h=c.size;x=w*.5;b=h-16
    cols=('#48334f','#82658c','#bc9cae') if v==0 else ('#282828','#535353','#858585')
    # All bands are narrow vertical front faces, not projecting cuboids.
    rect(c,x-23,61,x+23,b-36,cols[0]);rect(c,x-16,63,x+16,b-39,cols[1])
    for dx in (-11,0,11):c.line([(x+dx,75),(x+dx,b-44)],cols[2],2 if dx==0 else 1.1)
    for y,rx,ht in ((24,38,17),(41,32,20),(b-39,30,14),(b-25,37,10),(b-15,40,13)):
        rect(c,x-rx,y,x+rx,y+ht,cols[1]);c.line([(x-rx+2,y+2),(x+rx-2,y+2)],cols[2],2)
    for side in (-1,1):
        c.line(curve([(x+side*8,68),(x+side*25,54),(x+side*23,35)]),cols[2],2.5)
    star(c,x,46,10,GOLD if v==0 else '#a0a0a0')


def rose(c,v):
    w,h=c.size;x=w*.5;y=h*.5;r=min(w,h)*.39
    base,mid,hi=('#46324f','#86668f','#c6a6ba') if v==0 else ('#202020','#4b4b4b','#8c8c8c')
    c.disk((x,y),r+10,base,mid,3);c.disk((x,y),r,mid,hi,2);c.disk((x,y),r-6,base,hi,1.5)
    for j in range(8):
        a=j*pi/4;xx=x+cos(a)*r*.47;yy=y+sin(a)*r*.47
        c.oval((xx,yy),r*.28,r*.15,mid,hi,1.5,angle=a*180/pi)
    c.disk((x,y),r*.22,base,hi,1.7);star(c,x,y,r*.17,GOLD if v==0 else '#b6b6b6')


def vault(c,v):
    w,h=c.size;x=w*.5;b=h-18
    # The deep opening is a recessed vault silhouette. The rib is frontal.
    q=arch(x,h*.51,w*.43,h*.40,b)
    c.poly(q,'#1b151f','#634658',3)
    for a,col,ww in ((1,'#493449',9),(.93,'#7e5464',3),(.87,'#352936',6)):
        pts=[(x+(u-x)*a,y+((1-a)*60)) for u,y in q]
        c.line(pts,col,ww,closed=True)
    for side in (-1,1):
        xx=x+side*w*.39
        for j in range(7):
            y=h*.50+j*31
            if y<b-14:c.line([(xx-13,y),(xx+13,y)],'#634858',2)
    for j in range(9):
        y=h*.2+j*27;xx=x+sin(j*.91+v)*w*.14
        c.line([(xx-14,y),(xx+7,y+2)],'#30232c',2)


def cellar_sconce(c,v):
    w,h=c.size;x=w*.5;y=h*.64
    col='#ffb06d' if v==0 else '#b4b4b4'; dark='#63434e' if v==0 else '#525252';
    c.poly([(x-15,y-5),(x,y-24),(x+15,y-5),(x+11,y+17),(x-11,y+17)],dark,'#a57b80' if v==0 else '#777777',1.4)
    c.poly(curve([(x-9,y-8),(x-12,y-21),(x-3,y-34),(x+1,y-51),(x+9,y-30),(x+12,y-18),(x+7,y-8)]),col,None)
    c.poly(curve([(x-5,y-9),(x-6,y-21),(x+1,y-36),(x+5,y-22),(x+4,y-9)]),'#ffdc9a' if v==0 else '#dddddd',None)
    c.line([(x,y+17),(x,y+30)],dark,4);c.line([(x-10,y+30),(x+10,y+30)],dark,4)


def rock_back(c,v):
    w,h=c.size;b=h-16;rng=Random(3420+v)
    pal=('#222222','#303030','#393939','#464646','#575757') if v in (0,1) else ('#352738','#463448','#614153','#795268','#947087')
    pts=[(16,b-25)]
    for j in range(1,12):
        x=16+j*(w-32)/12; y=h*(.14+.55*abs(2*x/w-1))+rng.uniform(-36,32);pts.append((x,y))
    pts.append((w-16,b-35));q=curve(pts)
    c.poly(q+[(w-16,b),(16,b)],pal[0],None)
    for j,col in enumerate(pal[1:]):
        p=[(x,y+(b-y)*(.20+j*.17+.05*sin(x*.027+v))) for x,y in q]
        c.poly(p+[(w-16,b),(16,b)],col,None)
        c.line(p,pal[max(0,j)],2)
    for j in range(40):
        x=rng.uniform(65,w-65);y0=min(q,key=lambda t:abs(t[0]-x))[1];y=rng.uniform(min(y0+20,b-25),b-19)
        c.line([(x-5,y),(x+10,y-4),(x+19,y)],pal[1+j%3],1.5)


def fracture(c,v):
    w,h=c.size;b=h-17;rng=Random(3510+v)
    # Thin etched fissure network, entirely embedded in the wall.
    for j in range(5):
        x=35+j*(w-70)/4;y=24+rng.uniform(0,35)
        q=[(x,y)]
        for k in range(6):
            x=max(18,min(w-18,x+rng.uniform(-36,36)));y+=rng.uniform(21,46);q.append((x,min(b-8,y)))
        c.line(q,'#121212',6);c.line(q,'#777777',1.5)
        for k in (2,4):
            x,y=q[k];xx=max(15,min(w-15,x+rng.uniform(-45,45)))
            c.line([(x,y),(xx,min(b-7,y+22)),(xx-4,min(b-5,y+49))],'#585858',1.2)


def fragments(c,v):
    w,h=c.size;rng=Random(3620+v)
    for j in range(18):
        x=rng.uniform(28,w-28);y=rng.uniform(28,h-28);r=rng.uniform(5,19)
        pts=[(x+cos(a)*r*rng.uniform(.55,1.0),y+sin(a)*r*rng.uniform(.55,1.0)) for a in [k*2*pi/5+.1 for k in range(5)]]
        c.poly(pts,'#0c0c0c',('#626262','#909090','#3d3d3d')[j%3],1.1)


def gallery_wall(c,v):
    w,h=c.size;x=w*.5
    wall_courses(c,VOID,v)
    # Niches are closed at their base and well above the walk line: not doors.
    outer=arch(x,226,112,131,412);inner=arch(x,235,91,112,391)
    c.poly(outer,'#3b3b3b','#686868',2.4);c.poly(inner,'#131313','#555555',2)
    for j in range(3):
        yy=411+j*12;rect(c,x-119+j*5,yy,x+119-j*5,yy+8,('#747474','#393939','#555555')[j])
    for j in range(5):
        for side in (-1,1):
            xx=x+side*(27+j*13);c.line([(xx,335),(xx+side*7,324),(xx+side*2,303)],'#282828',1.1)
    # Small fixed rosette, no extra object in the actual exhibits.
    c.disk((x,190),32,'#1d1d1d','#4e4e4e',2)
    for j in range(8):
        a=j*pi/4;c.oval((x+cos(a)*16,190+sin(a)*16),11,5,'#373737','#505050',1,angle=a*180/pi)
    c.disk((x,190),6,'#585858',None)
    for xx in (23,w-23):
        c.line([(xx,36),(xx,h-36)],'#555555',3)


def slab(c,v):
    w,h=c.size
    pal=CASTLE if v==0 else VOID
    rect(c,0,0,w,h,pal[0]);rect(c,0,0,w,5,pal[4]);rect(c,0,5,w,11,pal[2]);rect(c,0,11,w,17,pal[0])
    for j,y in enumerate(range(17,h,27)):
        for k,x in enumerate(range(-48 if j%2 else 0,w,48)):
            col=pal[1+(j+k)%3];rect(c,x+1,y+1,x+47,min(h,y+25),col)
            c.line([(x+3,y+3),(x+45,y+3)],pal[4],1)
    c.line([(0,1),(w,1)],'#b38dab' if v==0 else '#a5a5a5',1.8)


def tile(size,painter,v,flip=False):
    c=Canvas(size);painter(c,v);im=c.finish()
    if flip:im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return (im,)


def molten(c,v):
    w,h=c.size;rect(c,0,0,w,h,'#8f273b')
    for j,col in enumerate(('#ffbf72','#f98955','#df543f','#ad3540')):
        y=j*7
        q=[(x,y+2*sin(x*pi/32+j)) for x in range(0,w+1,4)]
        c.poly(q+[(w,h),(0,h)],col,None)
    for j in range(6):
        x=24+j*36;c.line([(x,17),(x+12,17),(x+19,19)],'#ffa560',1.2)


def ledge(c,v):
    w,h=c.size;b=h-8;pal=CASTLE if v==0 else VOID
    q=[(9,7),(w-9,7),(w-14,19),(w*.76,b-4),(w*.59,b-10),(w*.34,b-5),(w*.16,b-12),(13,20)]
    c.poly(q,pal[1],pal[0],1.4);c.line([(10,8),(w-10,8)],'#ba9ab5' if v==0 else '#a4a4a4',2.5)
    c.line([(13,19),(w*.34,23),(w*.62,19),(w-13,20)],pal[4],1.8)


def rubble(c,v):
    w,h=c.size;b=h-12;rng=Random(3760+v);pal=CASTLE if v==0 else VOID
    # Low foreground rock bank, no isolated object silhouettes or fake stairs.
    q=[(12,b-5),(w*.14,b-20),(w*.24,b-15),(w*.33,b-41),(w*.44,b-28),(w*.58,b-47),(w*.69,b-24),(w*.82,b-34),(w-12,b-4)]
    c.poly(q+[(w-12,b),(12,b)],pal[1],pal[0],1.5)
    c.line(q,pal[4],2.3)
    for j in range(11):
        x=rng.uniform(26,w-26);y=b-rng.uniform(8,16)
        c.line([(x-4,y),(x+5,y-3),(x+12,y)],pal[3],1)


def parapet(c,v):
    w,h=c.size; b=h-8
    pal=CASTLE if v==0 else VOID
    base,mid,hi=pal[0],pal[1],pal[4]
    q=[(12,b-9),(w*.10,b-24),(w*.19,b-18),(w*.29,b-41),(w*.41,b-29),(w*.54,b-48),(w*.67,b-34),(w*.78,b-46),(w-12,b-12)]
    c.poly(q+[(w-12,b),(12,b)],mid,base,1.6)
    cap=[(22,26),(w*.22,18),(w*.31,25),(w*.46,12),(w*.63,20),(w*.81,14),(w-20,24),(w-34,40),(26,39)]
    c.poly(cap,mid,base,1.4)
    c.line([(24,23),(w-24,23)],hi,2.1)
    for x0 in (60,w*.37,w*.68):
        rect(c,x0-26,41,x0+26,h-28,base)
        rect(c,x0-18,44,x0+18,h-30,pal[2])
        c.line([(x0-16,49),(x0+16,49)],hi,1.6)
    c.line([(w*.48,15),(w*.45,31),(w*.52,44),(w*.50,h-18)],base,4)
    c.line([(w*.48,15),(w*.45,31),(w*.52,44),(w*.50,h-18)],hi,1.1)
    if v==0:
        star(c,w*.73,58,8,GOLD)


def column_base(c,v):
    w,h=c.size
    cols=('#47334e','#82658d','#c7a8bb') if v==0 else ('#262626','#505050','#8d8d8d')
    rect(c,w*.08,h*.58,w*.92,h-12,cols[0])
    rect(c,w*.16,h*.50,w*.84,h*.63,cols[1])
    rect(c,w*.20,h*.42,w*.80,h*.53,cols[0])
    rect(c,w*.28,h*.26,w*.72,h*.44,cols[1])
    c.line([(w*.18,h*.52),(w*.82,h*.52)],cols[2],2)
    c.line([(w*.27,h*.30),(w*.73,h*.30)],cols[2],1.8)
    for x0 in (w*.34,w*.50,w*.66):
        c.line([(x0,h*.30),(x0,h*.58)],cols[2],1.3)


def banner(c,v):
    w,h=c.size;x=w*.5
    dark,mid,hi=(('#3f2d49','#684c73','#b99aab') if v==0 else ('#171717','#3a3a3a','#868686'))
    rect(c,x-24,8,x+24,28,dark)
    c.line([(x,8),(x,38)],hi,2)
    c.disk((x,31),7,hi,dark,1.2)
    body=[(x-34,42),(x+30,48),(x+24,h-84),(x+7,h-49),(x-7,h-78),(x-28,h-56)]
    c.poly(body,mid,dark,1.6)
    c.line([(x-26,54),(x+18,59)],hi,1.5)
    c.line([(x-21,83),(x+14,88)],hi,1.5)
    c.line([(x-18,112),(x+10,117)],hi,1.5)
    c.line([(x-14,141),(x+8,145)],hi,1.5)
    if v==0:
        star(c,x-2,78,10,GOLD)
    else:
        star(c,x-2,78,10,'#b8b8b8')
    for pts in ([(x-30,h-56),(x-42,h-27),(x-22,h-18)],[(x+7,h-49),(x+20,h-22),(x+2,h-8)]):
        c.line(pts,dark,2.4)


def chain(c,v):
    w,h=c.size;x=w*.5
    edge='#8f7ea1' if v==0 else '#8a8a8a'
    fill='#40304b' if v==0 else '#282828'
    rect(c,x-6,12,x+6,24,edge)
    y=30
    for j in range(7):
        yy=y+j*34
        c.oval((x,yy),12,18,(0,0,0,0),edge,3)
        c.oval((x+(10 if j%2==0 else -10),yy+18),12,18,(0,0,0,0),edge,3)
    c.disk((x+8,h-18),12,fill,edge,2)


def hanging_crystal(c,v):
    w,h=c.size;x=w*.5
    edge='#bdbdbd' if v else '#c6b6d2'
    dark='#141414' if v else '#40304b'
    rect(c,x-32,10,x+32,26,dark)
    for dx,top,bottom,width in ((-22,30,h-58,20),(0,26,h-36,26),(24,32,h-62,18),(-40,34,h-74,12),(42,38,h-80,11)):
        pts=[(x+dx-width/2,top),(x+dx+width/2,top),(x+dx+width*.22,bottom),(x+dx,bottom+14),(x+dx-width*.20,bottom)]
        c.poly(pts,dark,edge,1.5)
        c.line([(x+dx,top+4),(x+dx,bottom+8)],edge,1)


def crystal_cluster(c,v):
    w,h=c.size;b=h-12
    edge='#b8b8b8' if v else '#c9b8d4'
    dark='#111111' if v else '#41304c'
    for x,height,width in ((38,74,28),(76,108,34),(114,86,30),(150,126,44),(190,96,32),(220,70,25)):
        pts=[(x-width/2,b),(x-width*.18,b-height*.16),(x-width*.05,b-height*.58),(x,b-height),(x+width*.08,b-height*.54),(x+width*.22,b-height*.18),(x+width/2,b)]
        c.poly(pts,dark,edge,1.4)
    c.poly([(10,b),(w*.16,b-14),(w*.34,b-8),(w*.54,b-19),(w*.74,b-10),(w-10,b),(w-10,h-4),(10,h-4)],dark,None)


def rock_frame(c,v):
    w,h=c.size;b=h-10
    pal=('#171717','#262626','#313131','#4a4a4a') if v else ('#2e2137','#423048','#5b445f','#83688b')
    q=[(24,18),(w*.30,46),(w*.48,128),(w*.62,238),(w*.70,362),(w*.82,492),(w-26,b-24),(w-16,b),(22,b)]
    c.poly(q,pal[0],pal[3],1.6)
    ridge=[(42,42),(w*.27,88),(w*.40,175),(w*.52,286),(w*.62,392),(w*.74,520)]
    c.line(ridge,pal[3],2.2)
    for frac,col in ((.24,pal[1]),(.43,pal[2]),(.62,pal[1])):
        pts=[(x+(w-x)*frac,y*frac+b*(1-frac)) for x,y in q[:-2]]
        c.poly(pts+[(w-16,b),(22,b)],col,None)
    for yy in (110,180,270,350,430,510):
        c.line([(w*.18,yy),(w*.34,yy+22),(w*.26,yy+56)],pal[2],1.2)


def spine_growth(c,v):
    w,h=c.size;b=h-10
    edge='#9b9b9b' if v else '#b39dc4'
    dark='#111111' if v else '#33253d'
    pts=[(14,b),(34,b-24),(52,b-14),(70,b-54),(92,b-18),(118,b-96),(138,b-42),(168,b-124),(194,b-36),(220,b-88),(w-18,b),(w-18,h-4),(14,h-4)]
    c.poly(pts,dark,None)
    for x,height,width in ((36,44,18),(70,82,22),(118,126,28),(168,152,36),(224,108,24)):
        poly=[(x-width/2,b),(x-width*.12,b-height*.30),(x,b-height),(x+width*.12,b-height*.28),(x+width/2,b)]
        c.poly(poly,dark,edge,1.3)


def floor_edge(c,v):
    w,h=c.size
    pal=CASTLE if v==0 else VOID
    rect(c,8,h-28,w-8,h-6,pal[0])
    q=[(8,22),(w*.10,16),(w*.24,24),(w*.39,12),(w*.53,22),(w*.68,14),(w*.83,23),(w-8,18),(w-8,h-28),(8,h-28)]
    c.poly(q,pal[1],pal[0],1.2)
    c.line([(8,21),(w-8,21)],pal[4],2)
    for x in (w*.17,w*.51,w*.78):
        c.line([(x,12),(x+14,5),(x+22,12)],pal[3],1.1)


ART={}
for name,size,fn,v,mat in (
    ('castle_horizon',(920,420),castle_horizon,0,'stone'),('castle_horizon_alt',(920,420),castle_horizon,1,'stone'),
    ('castle_pilaster',(110,600),pilaster,0,'stone'),('void_pilaster',(110,600),pilaster,1,'stone'),
    ('castle_rose',(200,200),rose,0,'stone'),('void_rose',(200,200),rose,1,'stone'),
    ('bridge_vault',(520,560),vault,0,'stone'),('bridge_vault_alt',(520,560),vault,1,'stone'),
    ('bridge_sconce',(80,120),cellar_sconce,0,'stone'),('gallery_sconce',(80,120),cellar_sconce,1,'stone'),
    ('void_rock_a',(840,540),rock_back,0,'stone'),('void_rock_b',(840,540),rock_back,1,'stone'),('bridge_rock',(840,540),rock_back,2,'stone'),
    ('fracture_a',(480,360),fracture,0,'stone'),('fracture_b',(480,360),fracture,1,'stone'),
    ('fragments_a',(540,380),fragments,0,'stone'),('fragments_b',(540,380),fragments,1,'stone'),
    ('castle_ledge',(256,48),ledge,0,'stone'),('void_ledge',(256,48),ledge,1,'stone'),
    ('castle_rubble',(400,88),rubble,0,'stone'),('void_rubble',(400,88),rubble,1,'stone'),
    ('castle_parapet',(420,128),parapet,0,'stone'),('void_parapet',(420,128),parapet,1,'stone'),
    ('castle_column_base',(190,120),column_base,0,'stone'),('void_column_base',(190,120),column_base,1,'stone'),
    ('castle_banner',(120,280),banner,0,'stone'),('void_banner',(120,280),banner,1,'stone'),
    ('castle_chain',(56,280),chain,0,'stone'),('void_chain',(56,280),chain,1,'stone'),
    ('void_hanging_crystal',(140,220),hanging_crystal,1,'stone'),('castle_hanging_crystal',(140,220),hanging_crystal,0,'stone'),
    ('void_crystal_cluster',(240,150),crystal_cluster,1,'stone'),('castle_crystal_cluster',(240,150),crystal_cluster,0,'stone'),
    ('void_rock_frame',(360,620),rock_frame,1,'stone'),('castle_rock_frame',(360,620),rock_frame,0,'stone'),
    ('void_spine_growth',(250,170),spine_growth,1,'stone'),('castle_spine_growth',(250,170),spine_growth,0,'stone'),
    ('castle_floor_edge',(420,52),floor_edge,0,'stone'),('void_floor_edge',(420,52),floor_edge,1,'stone'),
):
    ART['magical_void_layer_'+name]=flat_art(size,partial(fn,v=v),mat)
for name,size,fn,v,flip in (
    ('castle_window_a',(400,600),castle_window,0,False),('castle_window_b',(400,600),castle_window,1,False),
    ('gallery_wall_a',(400,540),gallery_wall,0,False),('gallery_wall_b',(400,540),gallery_wall,1,False),
    ('castle_floor',(256,128),slab,0,False),('castle_roof',(256,64),slab,0,True),
    ('void_floor',(256,128),slab,1,False),('void_roof',(256,64),slab,1,True),
    ('lava_face',(256,48),molten,0,False),
):
    ART['magical_void_layer_'+name]=PropArt(size,partial(tile,size,fn,v,flip),'stone')
TARGETS=targets(ART)
