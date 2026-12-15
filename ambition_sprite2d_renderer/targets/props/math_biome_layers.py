"""Static, frontal Math Dimension landscape modules.

Recursive constructions are bounded by the source resolution. No per-pixel
escape-time fractals, runtime meshes, animation or external dependencies.
All ground cards have a 16-unit top/foot inset for explicit placement.
"""
from functools import partial
from math import cos, sin, pi, sqrt, atan2
from random import Random

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets

GOLDEN = pi * (3-sqrt(5))


def polygon(c, pts, col):
    c.poly(pts,col,None)


def box(c,x0,y0,x1,y1,col):
    polygon(c,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],col)


def leaf(c,x,y,a,l,w,col,vein=None):
    u=(cos(a),sin(a)); v=(-u[1],u[0]); end=(x+l*u[0],y+l*u[1])
    pts=[(x,y),(x+.38*l*u[0]+w*v[0],y+.38*l*u[1]+w*v[1]),end,
         (x+.58*l*u[0]-w*v[0],y+.58*l*u[1]-w*v[1])]
    polygon(c,pts,col)
    if vein:c.line([(x,y),end],vein,.9)


def binary_tree(c,variant=0):
    w,h=c.size; rng=Random(912+variant); base=h-16
    bark=('#5b6254','#5b5146','#536c60')[variant]; light=('#89917a','#99836a','#7d9a80')[variant]
    leaves=(('#527e69','#6c987b','#83a986','#9fb68b'),('#436f61','#5c8b72','#7da384','#a4b78c'),('#608b76','#81a58b','#9bb59a','#b2c5a2'))[variant]
    tips=[]
    def branch(x,y,a,l,width,depth):
        end=(x+l*sin(a),y-l*cos(a)); c.line([(x,y),end],bark,width)
        if width>5:c.line([(x-width*.18,y),(end[0]-width*.18,end[1])],light,max(1,width*.17))
        if depth==0:
            tips.append((end,a));return
        # Self-similar ratios; small angle variation distinguishes species.
        spread=(.53,.67,.43)[variant]
        branch(*end,a-spread+rng.uniform(-.07,.07),l*.68,width*.66,depth-1)
        branch(*end,a+spread+rng.uniform(-.07,.07),l*.71,width*.66,depth-1)
    x=w/2; trunk=h*.26
    polygon(c,[(x-34,base),(x-12,base-trunk),(x+12,base-trunk),(x+36,base)],bark)
    c.line([(x-16,base-4),(x-5,base-trunk)],light,5)
    branch(x,base-trunk,0,h*.22,26,5)
    for (tx,ty),a in tips:
        for j in range(7):
            ang=a-pi/2+(j-3)*.43
            leaf(c,tx,ty,ang,rng.uniform(18,29),rng.uniform(6,11),leaves[(j+rng.randrange(4))%4],light if j==2 else None)
    # Broad foot roots on the same frontal elevation.
    for sign in (-1,1):
        polygon(c,[(x,base-28),(x+sign*58,base),(x+sign*18,base)],bark)


def pythagoras_tree(c):
    """Exact square recursion, with a right-isosceles triangle at each fork."""
    w,h=c.size; base=h-16; palette=('#596c5b','#66846a','#769773','#8eab7b','#a5bd8b','#c1cd99')
    def square(a,b,depth):
        ux,uy=b[0]-a[0],b[1]-a[1]; v=(uy,-ux)
        d=(a[0]+v[0],a[1]+v[1]); e=(b[0]+v[0],b[1]+v[1])
        c.poly([a,b,e,d],palette[min(depth,5)],'#c5d0a4',1.3)
        if depth==5:return
        apex=((d[0]+e[0]+v[0])/2,(d[1]+e[1]+v[1])/2)
        square(d,apex,depth+1);square(apex,e,depth+1)
    side=108; square((w/2-side/2,base),(w/2+side/2,base),0)


def fern(c,variant=0):
    w,h=c.size; base=h-16; rng=Random(731+variant)
    for j in range(7):
        x=w/2+rng.uniform(-18,18); y=base; a=(j-3)*.29
        l=(h-55)*(.76+.24*cos(a)); pts=[]
        for i in range(19):
            t=i/18; pts.append((x+l*(sin(a)*t+.20*sin(a)*t*t),y-l*cos(a)*t+.16*l*t*t))
        c.line(pts,'#59775e',3.5)
        for i in range(2,18):
            t=i/18; p=pts[i]; q=pts[i+1]; ang=atan2(q[1]-p[1],q[0]-p[0]); length=30*sin(pi*t)**.75+3
            for sign in (-1,1):
                tip=(p[0]+length*cos(ang+sign*.85),p[1]+length*sin(ang+sign*.85))
                c.line([p,tip],'#71966e',1.5)
                for k in range(1,5):
                    f=k/5; xx=p[0]+(tip[0]-p[0])*f; yy=p[1]+(tip[1]-p[1])*f
                    leaf(c,xx,yy,ang+sign*.85-sign*.7,7*(1-f)+3,2.6,('#65946c','#8eaf77','#aac18b')[(i+k+j+variant)%3])


def koch(a,b,n):
    if not n:return [a]
    dx=(b[0]-a[0])/3;dy=(b[1]-a[1])/3
    p=(a[0]+dx,a[1]+dy);q=(a[0]+2*dx,a[1]+2*dy)
    r=(p[0]+dx/2+dy*sqrt(3)/2,p[1]+dy/2-dx*sqrt(3)/2)
    return sum((koch(x,y,n-1) for x,y in zip((a,p,r,q),(p,r,q,b))),[])


def koch_hedge(c):
    w,h=c.size; base=h-16; a=(18,base-34); b=(w-18,base-34)
    crest=koch(a,b,3)+[b]
    polygon(c,crest+[(w-18,base),(18,base)],'#557c62')
    c.line(crest,'#9cb58b',2.8)
    for i,(x,y) in enumerate(crest[::2]):
        if y+8<base:leaf(c,x,y+7,-pi/3,9,3,('#719b71','#86a87b','#a0b78a')[i%3])


def gasket(c,variant=0):
    w,h=c.size; base=h-16; a=(16,base); b=(w-16,base); t=(w/2,16)
    palette=(('#718a87','#879e96','#a6b5a1'),('#8191b0','#a1b5ca','#c5d2da'))[variant]
    def tri(a,b,t,d):
        if not d:
            c.poly([a,b,t],palette[0],palette[2],1.3)
            m=((a[0]+t[0])/2,(a[1]+t[1])/2); n=((b[0]+t[0])/2,(b[1]+t[1])/2)
            polygon(c,[a,m,n,b],palette[1]);return
        ab=((a[0]+b[0])/2,(a[1]+b[1])/2);at=((a[0]+t[0])/2,(a[1]+t[1])/2);bt=((b[0]+t[0])/2,(b[1]+t[1])/2)
        for p in ((a,ab,at),(ab,b,bt),(at,bt,t)):tri(*p,d-1)
    tri(a,b,t,3)


def hill(c,variant=0):
    w,h=c.size; foot=h-16; rng=Random(224+variant)
    palette=(('#9eae89','#859e79','#78916d','#b4bf97'),('#b9c48d','#a8b57c','#8ea56e','#d2cf9c'))[variant]
    def y(t):return foot-(h-36)*(.18+.68*(.5+.5*cos(2*pi*t+variant*.6))*(sin(pi*t)**.5)+.10*sin(pi*t*3)**2)
    pts=[(16+(w-32)*i/100,y(i/100)) for i in range(101)]
    polygon(c,pts+[(w-16,foot),(16,foot)],palette[0]);c.line(pts,palette[3],2.4)
    for j in range(1,5):
        line=[(x,yy+(foot-yy)*j/5) for x,yy in pts]
        polygon(c,line+[(w-16,foot),(16,foot)],palette[1 if j%2 else 2]);c.line(line,palette[3],1.5)
    for _ in range(75):
        t=rng.uniform(.02,.98); x=16+(w-32)*t; yy=y(t)+rng.uniform(0,.85)*(foot-y(t)); c.line([(x,yy),(x+4,yy-1)],palette[3],1.2)


def fib_terraces(c):
    w,h=c.size; foot=h-16; ns=(1,1,2,3,5,8); unit=(w-32)/sum(ns); x=16
    for i,n in enumerate(ns):
        right=x+unit*n; top=foot-25-n*23
        polygon(c,[(x,top),(right,top),(right,foot),(x,foot)],('#a4b580','#b6c28c','#8da774')[i%3])
        box(c,x,top,right,top+5,'#d1d4a1')
        for k in range(n):
            xx=x+(k+.5)*unit;c.line([(xx,top+10),(xx,foot-4)],'#8e9d70',1.6)
        # Quarter arcs within the sequence-scaled land parcels, not a false
        # claim that this unrolled row is a standard Fibonacci tiling.
        r=min(unit*n*.86,foot-top-12); cx=right-5;cy=foot-5
        c.line([(cx-r*cos(pi*j/40),cy-r*sin(pi*j/40)) for j in range(21)],'#d8d9aa',2)
        x=right


def sunflower(c,x,base,height,r,n,phase=0):
    y=base-height; c.line([(x,base),(x-3,y+18),(x,y)],'#577b51',4)
    for i in range(3):
        yy=base-height*(.22+i*.19); leaf(c,x-1,yy,(-1 if i%2 else -2.55),r*1.8,6,'#72985c','#b3bf80')
    for i in range(13):
        a=2*pi*i/13; leaf(c,x+r*.66*cos(a),y+r*.66*sin(a),a,r*.69,r*.23,'#dfb65d' if i%2 else '#e9ca76')
    c.disk((x,y),r*.75,'#8a7148','#d7b76a',1.2)
    for i in range(n):
        a=i*GOLDEN+phase; rr=r*.66*sqrt((i+.5)/n)
        c.disk((x+rr*cos(a),y+rr*sin(a)),max(1.1,r*.075),'#d7b66c' if i%3 else '#b99b59',None)


def flower_stand(c,variant=0):
    w,h=c.size; base=h-16; rng=Random(761+variant)
    for i in range(8):
        x=51+(w-102)*i/7; ht=rng.uniform(.42,.8)*(h-32); r=rng.uniform(14,23)
        sunflower(c,x,base,ht,r,(21,34,55)[i%3],variant*.7)


def rosette(c):
    w,h=c.size; x=w/2;y=h/2; r=min(w,h)*.40
    for i in reversed(range(55)):
        a=i*GOLDEN; rr=r*.74*sqrt((i+.5)/55); length=r*(.22+.18*sqrt(i/55))
        leaf(c,x+rr*cos(a),y+rr*sin(a),a,length,r*.09,('#6d9b72','#9bbd7d','#bdd097')[i%3],'#d1d9a7')
    c.disk((x,y),4,'#d8ce91',None)


def soil(c,variant=0,cap=True):
    w,h=c.size; x0,x1=16,w-16; top=16; bot=h-16; rng=Random(981+variant)
    palette=(('#706c54','#8a7d5c','#a49b72','#6a865c'),('#87775a','#a3946b','#b8ac7c','#8da568'))[variant]
    box(c,x0,top,x1,bot,palette[0])
    if cap:
        box(c,x0,top,x1,top+12,palette[3]);box(c,x0,top,x1,top+3,'#b8c598')
    for j in range(1,5):
        yy=top+j*(bot-top)/5; pts=[(x0+(x1-x0)*i/60,yy+5*sin(i*.35+j)) for i in range(61)]
        c.line(pts,palette[1 if j%2 else 2],2.4)
    for i in range(42):
        x=rng.uniform(x0+5,x1-5);y=rng.uniform(top+17,bot-5);c.line([(x,y),(x+3,y+1)],palette[2],1.2)


def grass_bank(c,variant=0):
    """Continuous frontal grassy elevation, not a receding floor plane."""
    w,h=c.size; rng=Random(1130+variant)
    colors=(('#819a75','#9bb28b','#718d69'),('#a5b47a','#c3ca92','#92a66e'))[variant]
    box(c,16,16,w-16,h-16,colors[0])
    box(c,16,16,w-16,24,colors[1])
    for i in range(75):
        x=rng.uniform(22,w-22); y=rng.uniform(28,h-24)
        c.line([(x-3,y+2),(x,y),(x+3,y+1)],colors[2],1.2)


def root_curtain(c,variant=0):
    w,h=c.size; rng=Random(651+variant); bark=('#725d53','#92735a')[variant]; hi=('#9a8170','#c1a17a')[variant]
    def branch(x,y,a,l,width,d):
        q=(x+l*sin(a),y+l*cos(a));c.line([(x,y),q],bark,width)
        if width>5:c.line([(x-width*.19,y),(q[0]-width*.19,q[1])],hi,max(1,width*.16))
        if d:
            for sign in (-1,1):branch(*q,a+sign*(.46+rng.uniform(-.07,.07)),l*.64,width*.61,d-1)
    for i in range(3):branch(w*(.29+.20*i),22,(-.15,0,.15)[i],h*(.20+.01*i),19,5)


def cave_wall(c,variant=0):
    w,h=c.size; rng=Random(987+variant)
    palette=(('#344440','#3d504a','#495a50','#5c6b5d'),('#333e50','#3e4b5e','#48566a','#5c6a7c'))[variant]
    box(c,16,16,w-16,h-16,palette[0])
    # Broad continuous analytic strata, then sparse polygonal facets.
    for j in range(8):
        y=24+j*(h-48)/8
        pts=[(16+(w-32)*i/48,y+12*sin(i*.23+j*.63)+5*sin(i*.62+j*.2)) for i in range(49)]
        lower=[(x,min(h-16,yy+19+6*sin(i*.33+j))) for i,(x,yy) in enumerate(pts)]
        polygon(c,pts+lower[::-1],palette[1+j%2]);c.line(pts,palette[3],1.15)
    for i in range(90):
        x=rng.uniform(30,w-30);y=rng.uniform(30,h-30);r=rng.uniform(3,12)
        polygon(c,[(x-r,y),(x,y-r*.45),(x+r,y+1),(x+3,y+r*.4)],palette[1+i%2])


def crystal(c,variant=0):
    w,h=c.size; rng=Random(92+variant); palette=(('#6aa5a4','#a8d5c3','#426f77'),('#918cba','#d5c7e4','#69688e'))[variant]
    # Fan of crystals emerging from a shared rock vein, not a row of spikes.
    for i in range(9):
        x=w/2+(i-4)*13; base=h-28-rng.uniform(0,14); ht=rng.uniform(h*.27,h*.66); r=rng.uniform(8,17); a=(i-4)*.15
        dx,dy=sin(a),-cos(a); nx,ny=-dy,dx
        def p(t,u):return (x+dx*t+nx*u,base+dy*t+ny*u)
        top=p(ht,0); l=p(ht*.72,-r); q=p(ht*.72,r)
        c.poly([p(0,-r),l,top,q,p(0,r)],palette[0],palette[2],1.4)
        polygon(c,[l,top,p(0,0),p(0,-r)],palette[1]);c.line([top,p(0,0)],palette[2],1)
    pts=[(w*.19,h-23),(w*.28,h-38),(w*.43,h-28),(w*.56,h-36),(w*.75,h-28),(w*.82,h-16),(w*.18,h-16)]
    c.poly(pts,'#536765' if variant==0 else '#555b70',palette[2],1.4)


def rock_edge(c,variant=0):
    w,h=c.size; rng=Random(513+variant); foot=h-16
    pts=[(16+(w-32)*i/24,16) for i in range(25)]
    polygon(c,pts+[(w-16,foot),(16,foot)],'#4c5555' if variant==0 else '#515c6d')
    c.line(pts,'#9ba69a' if variant==0 else '#a2b0bd',3)
    for i in range(1,4):
        c.line([(x,y+i*20+5*sin(x*.04+i)) for x,y in pts],('#66716c','#77817b','#5e6966')[i-1],1.6)



def mine_rails(c):
    # The existing room's half twist: both walking surfaces share the track.
    # Drawn in room coordinates, including a 16-unit transparent margin.
    w,h=c.size; start,outer=1380,1560; low,high=568,72
    center=[(16,low)]; rails=[[(16,low+o)] for o in (-5,5)]
    ties=[(x,low,0,1) for x in range(30,start,28)]
    for i in range(81):
        t=i/80; x=start+(outer-start)*sin(pi*t);y=low+(high-low)*t*t*(3-2*t)
        dx=(outer-start)*pi*cos(pi*t);dy=(high-low)*6*t*(1-t);norm=sqrt(dx*dx+dy*dy)
        nx=-dy/norm*cos(pi*t);ny=dx/norm*cos(pi*t)
        center.append((x,y))
        for r,o in zip(rails,(-5,5)):r.append((x+nx*o,y+ny*o))
        if i%3==0:ties.append((x,y,nx,ny))
    center.append((16,high));ties.extend((x,high,0,1) for x in range(30,start,28))
    for r,o in zip(rails,(-5,5)):r.append((16,high+o))
    c.line(center,'#333b44',17)
    for x,y,nx,ny in ties:c.line([(x-11*nx,y-11*ny),(x+11*nx,y+11*ny)],'#927e66',4)
    for r in rails:c.line(r,'#c1c7c5',3)


def mine_frame(c):
    w,h=c.size; top=16;bottom=h-16
    for sign in (-1,1):
        x=w/2+sign*65
        pts=[(x-sign*6,top),(x+sign*10,top),(x+sign*20,bottom),(x+sign*4,bottom)]
        c.poly(pts,'#8b765f','#4e4947',1.5);c.line([pts[0],pts[3]],'#c0a88a',2.4)
    for y in (top,bottom-13):
        box(c,22,y,w-22,y+13,'#8b765f');c.line([(22,y),(w-22,y)],'#c0a88a',2)
    for y in (top+25,bottom-25):
        c.box((w/2,y),7,10,'#d7b578','#544d43',1.5,r=2)

GROUPS=(
 ('tree_a',(560,570),partial(binary_tree,variant=0),'plant'),
 ('tree_b',(620,590),partial(binary_tree,variant=1),'plant'),
 ('tree_c',(500,520),partial(binary_tree,variant=2),'plant'),
 ('pythagoras_tree',(560,440),pythagoras_tree,'plant'),
 ('fern_a',(290,220),partial(fern,variant=0),'plant'),
 ('fern_b',(290,220),partial(fern,variant=1),'plant'),
 ('koch_hedge',(400,200),koch_hedge,'plant'),
 ('gasket_rock',(350,300),partial(gasket,variant=0),'stone'),
 ('gasket_crystal',(350,300),partial(gasket,variant=1),'stone'),
 ('hill_a',(1000,340),partial(hill,variant=0),'soil'),
 ('hill_b',(1000,340),partial(hill,variant=1),'soil'),
 ('fib_terraces',(860,280),fib_terraces,'soil'),
 ('flowers_a',(430,260),partial(flower_stand,variant=0),'plant'),
 ('flowers_b',(430,260),partial(flower_stand,variant=1),'plant'),
 ('rosette',(260,260),rosette,'plant'),
 ('soil_woods',(640,180),partial(soil,variant=0),'soil'),
 ('soil_meadow',(640,180),partial(soil,variant=1),'soil'),
 ('cutaway_woods',(640,180),partial(soil,variant=0,cap=False),'soil'),
 ('cutaway_meadow',(640,180),partial(soil,variant=1,cap=False),'soil'),
 ('grass_woods',(640,360),partial(grass_bank,variant=0),'soil'),
 ('grass_meadow',(640,360),partial(grass_bank,variant=1),'soil'),
 ('root_a',(600,480),partial(root_curtain,variant=0),'plant'),
 ('root_b',(600,480),partial(root_curtain,variant=1),'plant'),
 ('cave_earth',(680,560),partial(cave_wall,variant=0),'stone'),
 ('cave_mine',(680,560),partial(cave_wall,variant=1),'stone'),
 ('crystal_a',(270,230),partial(crystal,variant=0),'stone'),
 ('crystal_b',(270,230),partial(crystal,variant=1),'stone'),
 ('rock_edge_a',(640,130),partial(rock_edge,variant=0),'stone'),
 ('rock_edge_b',(640,130),partial(rock_edge,variant=1),'stone'),
 ('mine_rails',(1600,640),mine_rails,'metal'),
 ('mine_frame',(220,544),mine_frame,'wood'),
)
ART={'math_biome_'+name:flat_art(size,draw,material) for name,size,draw,material in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
