"""Pasta geology and temple reliefs, authored as independent frontal cards.

Material profiles and perforations live entirely in XY. All negative space
is transparent. Physical depth, lighting and movement belong to the scene.
"""
from functools import partial
from math import cos, hypot, pi, sin
from random import Random

from ._incidental_prop_art import targets
from ._noodle_flat_art import (arc, clip, flat_art, line2, rect, tapered_noodle)
from ._scenery_surface_art import curve
from ...authoring.common_draw import Canvas
from PIL import Image

GOLD = ('#8d6742', '#bd985e', '#e5c68b', '#fae6b3')
FOLD = ('#746b49', '#a89961', '#cbbb85', '#e5d6a1')
DARK = ('#554d3b', '#897752', '#b0a171', '#d6c799')
COOL = ('#526351', '#829076', '#a7ad83', '#d3d1a1')


def ribbon(c, pts, width, pal=GOLD, phase=0., taper=.15, ruffle=1.5):
    """A wide, ruffled planar noodle. Highlight follows its own silhouette."""
    path = curve(pts) if len(pts) < 64 else pts
    left, right = [], []
    distance=0.
    for i, (x,y) in enumerate(path):
        t=i/max(1,len(path)-1)
        a,b=path[max(0,i-1)],path[min(len(path)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; length=max(.001,hypot(dx,dy))
        nx,ny=-dy/length,dx/length
        if i: distance+=hypot(x-path[i-1][0],y-path[i-1][1])
        r=width/2*(1-taper*t)+ruffle*sin(distance*.32+phase)
        left.append((x+nx*r,y+ny*r));right.append((x-nx*r,y-ny*r))
    shape=left+right[::-1]
    c.poly(shape,pal[1],pal[0],.9)
    d=Canvas(c.size,super_scale=c.s)
    d.line([(a[0]*.68+b[0]*.32,a[1]*.68+b[1]*.32) for a,b in zip(left,right)],pal[2],width*.34)
    d.line([(a[0]*.86+b[0]*.14,a[1]*.86+b[1]*.14) for a,b in zip(left,right)],pal[3],max(.6,width*.07))
    clip(c,d,shape)


def _profile(c, normalized):
    w,h=c.size
    return [(w*x,h*y) for x,y in normalized]


def vault(c, near=False):
    """Broad, layered fettuccine folds draping a cavern's open ceiling."""
    w,h=c.size
    edge=_profile(c,[(.022,.79),(.09,.75),(.14,.84),(.18,.55),(.25,.48),(.29,.56),(.37,.29),(.43,.32),(.51,.18),(.58,.32),(.65,.27),(.71,.45),(.78,.42),(.83,.62),(.90,.52),(.978,.77)])
    if near:
        edge=_profile(c,[(.022,.68),(.08,.86),(.15,.87),(.20,.64),(.27,.42),(.35,.38),(.41,.24),(.48,.30),(.57,.19),(.63,.25),(.70,.27),(.77,.41),(.82,.65),(.89,.80),(.94,.58),(.978,.70)])
    edge=curve(edge)
    shape=[(12,12),(w-12,12)]+edge[::-1]
    p=DARK if near else FOLD
    c.poly(shape,p[0],None)
    d=Canvas(c.size,super_scale=c.s); rng=Random(140 if near else 141)
    # Layers of broad folded pasta, interleaved with dark compressed seams.
    for j,off in enumerate((3,26,58,83,125,154,201,244)):
        row=[(x,y-off+sin(x*.019+j*1.6)*7+sin(x*.06+j)*2.5) for x,y in edge]
        ribbon(d,row,22 if j%3 else 30,p,phase=j,taper=.04,ruffle=1.3)
    for i in range(24):
        x=rng.uniform(w*.05,w*.95); y=rng.uniform(h*.06,h*.54)
        ribbon(d,[(x,y),(x+9,y+7),(x+23,y+3),(x+36,y+7)],rng.uniform(4,10),p,phase=i,ruffle=.8)
    clip(c,d,shape)
    # Individual ribbons hang from the rim, their ends distinct from the mass.
    for i,u in enumerate((.09,.155,.23,.29,.67,.76,.87,.93)):
        x=w*u;ey=min(edge,key=lambda xy:abs(xy[0]-x))[1]
        length=min(h-17-ey,rng.uniform(h*.07,h*.20))
        if length<10:continue
        dx=rng.uniform(-20,20)
        ribbon(c,[(x,ey-18),(x+dx*.4,ey+length*.25),(x+dx,ey+length*.70),(x+dx-4,ey+length)],rng.uniform(10,18),p,phase=i,ruffle=1.1)


def shelf(c, hanging=False):
    """Irregular beds of folded pasta sheets. The exposed edge is a profile."""
    w,h=c.size;rng=Random(257 if hanging else 258)
    crown=curve(_profile(c,[(.025,.64),(.08,.53),(.17,.58),(.23,.31),(.31,.28),(.4,.46),(.49,.40),(.55,.21),(.64,.19),(.70,.39),(.78,.38),(.85,.55),(.92,.42),(.975,.51)]))
    shape=crown+[(w-12,h-12),(12,h-12)]
    # Flip the entire planar drawing, not a camera-dependent face.
    layer=Canvas(c.size,super_scale=c.s) if hanging else c
    layer.poly(shape,FOLD[0],None)
    d=Canvas(c.size,super_scale=c.s)
    for j in range(8):
        row=[(x,y+j*20+4*sin(x*.032+j)) for x,y in crown]
        ribbon(d,row,16 if j%2 else 19,FOLD,phase=j,taper=.025,ruffle=1.8)
    for i in range(16):
        x=rng.uniform(20,w-40);y=rng.uniform(h*.36,h*.87)
        d.line(curve([(x,y),(x+12,y-4),(x+25,y+1)]),FOLD[0],1.5)
    clip(layer,d,shape)
    if hanging:c.image.alpha_composite(layer.image.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def macaroni(c):
    """A forest of elbows with real open negative spaces between tubes."""
    w,h=c.size;rng=Random(46)
    b=h-30
    # Uneven attached root noodles establish the foot of the formation.
    for i in range(5):
        ribbon(c,curve([(20,b-i*4),(w*.24,b-10-i*5),(w*.53,b-2-i*4),(w*.77,b-13-i*3),(w-20,b-i*3)]),13,FOLD,phase=i,ruffle=.8)
    for i,(u,reach,height,width,direction) in enumerate(((.19,.15,.48,32,1),(.36,.14,.65,43,-1),(.53,.19,.70,50,1),(.77,.13,.64,36,-1),(.81,.09,.40,24,1))):
        x=w*u;y=b-8;top=y-h*height;dx=w*reach*direction
        path=curve([(x,y),(x+dx*.06,y-h*height*.31),(x+dx*.15,top+h*height*.15),(x+dx*.67,top),(x+dx,top+h*height*.21)])
        # Uniform frontal tube width; cut end is a simple rounded line ending.
        pal=GOLD if i%2 else FOLD
        c.line(path,pal[0],width+1.2);c.line(path,pal[1],width-1);c.line(path,pal[2],width*.61);c.line(path,pal[3],width*.12)
        # Rigatoni-like embossed longitudinal ribs, not projected end faces.
        for k in (-.28,.28):
            pts=[]
            for j,(a,b_) in enumerate(path[1:-1],1):
                e,f=path[j-1],path[j+1];dx_,dy_=f[0]-e[0],f[1]-e[1];l=max(.01,hypot(dx_,dy_))
                pts.append((a-dy_/l*width*k,b_+dx_/l*width*k))
            c.line(pts,pal[0],1.15)
        # Finite, blunt tube mouths, drawn as a seam across the path in XY.
        a,b_=path[-1]; e,f=path[-3];dx_,dy_=a-e,b_-f;l=max(.01,hypot(dx_,dy_))
        c.line([(a-dy_/l*width*.40,b_+dx_/l*width*.40),(a+dy_/l*width*.40,b_-dx_/l*width*.40)],pal[0],2.6)


def fusilli(c):
    """Corkscrew pasta elevations, drawn as alternating overlapping flutes."""
    w,h=c.size;b=h-27;rng=Random(58)
    p=('#9a7b45','#cfad6a','#ecd090','#fff0bd')
    for k,(u,ht,wd) in enumerate(((.20,.47,.108),(.42,.74,.125),(.65,.63,.12),(.82,.39,.085))):
        x=w*u;length=h*ht;rad=w*wd;pitch=rad*.88
        n=max(3,round(length/pitch));pitch=length/n;lean=rng.uniform(-rad*.60,rad*.6)
        # A narrow common core ties each flute together; the silhouette is
        # formed by its alternating diagonal flat blades.
        c.line([(x,b),(x+lean,b-length)],p[1],rad*.36)
        for j in range(n):
            t=j/n;xc=x+lean*t;y=b-j*pitch;rr=rad*(1-.12*t)
            side=1 if j%2 else -1
            shape=[(xc-side*rr*.48,y-pitch*.16),(xc-side*rr*.44,y-pitch*.63),
                   (xc+side*rr*.51,y-pitch*1.07),(xc+side*rr*.54,y-pitch*.55),
                   (xc+side*rr*.16,y-pitch*.28)]
            c.poly(curve(shape,closed=True),p[2],p[0],.9)
            c.line(curve([(xc-side*rr*.35,y-pitch*.58),(xc,y-pitch*.72),(xc+side*rr*.43,y-pitch*.98)]),p[3],max(1.1,rr*.071))
            c.line([(xc-side*rr*.31,y-pitch*.29),(xc+side*rr*.38,y-pitch*.63)],p[1],max(.85,rr*.052))
        # The flat cut top and the irregular lower ends remain distinct.
        c.line([(x+lean-rad*.16,b-length),(x+lean+rad*.16,b-length)],p[3],1.1)
    for i,(u,v) in enumerate(((.18,.94),(.40,.94),(.62,.94),(.81,.94))):
        x,y=w*u,h*v
        c.poly([(x-12,y-7),(x+10,y-9),(x+14,y-1),(x-9,y+2)],p[1],p[0],.8)


def shell(c, x, y, r, tilt=0., pal=GOLD):
    """Frontal conchiglie fan with ribs converging at its own hinge."""
    def p(a,b):return (x+a*cos(tilt)-b*sin(tilt),y+a*sin(tilt)+b*cos(tilt))
    fan=[]
    for k in range(43):
        t=-pi*.92+pi*.84*k/42
        rad=r*(1+.045*cos(k*1.8))
        fan.append(p(rad*cos(t),rad*sin(t)))
    shape=[p(-r*.18,0)]+fan+[p(r*.18,0),p(0,r*.13)]
    c.poly(shape,pal[1],pal[0],1.3)
    for k in range(9):
        t=-pi*.88+pi*.76*k/8;dx,dy=cos(t),sin(t)
        pts=curve([p(dx*r*.18,dy*r*.15),p(dx*r*.52,dy*r*.49),p(dx*r*.91,dy*r*.93)])
        c.line(pts,pal[0],2.1);c.line(pts,pal[3],.8)
    c.line(fan,pal[2],2.6)
    c.line([p(-r*.19,0),p(0,r*.075),p(r*.19,0)],pal[0],2.4)


def shellbank(c):
    w,h=c.size; b=h-30
    for u,ht,r,angle in ((.23,.30,.20,-.25),(.58,.35,.22,.11),(.79,.22,.14,.37),(.36,.12,.20,-.13),(.66,.08,.18,.13),(.17,.03,.11,-.26),(.83,.04,.10,.25)):
        shell(c,w*u,b-h*ht,min(w*r,h*.40),angle,FOLD if ht>.25 else GOLD)
    ribbon(c,[(22,b),(w*.25,b-3),(w*.52,b+1),(w*.78,b-5),(w-22,b)],14,DARK,ruffle=1)


def hanging(c, fine=False):
    """Large asymmetric ribbon curtain with clear inter-strand openings."""
    w,h=c.size;rng=Random(775 if fine else 776);p=DARK if fine else GOLD
    n=18 if fine else 11
    for i in range(n):
        x=28+(w-56)*(i+.5)/n; reach=rng.uniform(.23,.82)
        if i in (2,n-3): reach=.9
        dx=rng.uniform(-32,32);end=max(24,min(w-24,x+dx));length=(h-40)*reach
        path=[(x,22),(x+dx*.42,22+length*.25),(end-dx*.32,22+length*.66),(end,22+length)]
        if fine:tapered_noodle(c,path,rng.uniform(5,10),rng.uniform(1.6,3),p)
        else:ribbon(c,path,rng.uniform(14,27),p,phase=i,taper=.25,ruffle=1.6)
    for i in range(3):
        ribbon(c,[(19,22+i*7),(w*.19,15+i*9),(w*.40,25+i*4),(w*.62,17+i*8),(w*.81,26+i*5),(w-19,18+i*9)],12,p,phase=i,ruffle=1)


def knot(c,x,y,rx,ry,pal=GOLD):
    for i in range(3):
        pts=[(x+rx*cos(t),y+ry*sin(2*t+i*.32)) for t in (2*pi*k/72 for k in range(73))]
        line2(c,pts,3.2,pal)


def ravioli(c):
    """Temple frieze of stamped ravioli tiles and a braided pasta border."""
    w,h=c.size
    rect(c,11,15,w-11,h-15,DARK[0],GOLD[0],1)
    for i in range(7):
        cx=36+i*(w-72)/6;cy=h/2;r=18
        pts=[]
        for k in range(80):
            t=2*pi*k/80;rr=r*(1+.055*cos(20*t));m=max(abs(cos(t)),abs(sin(t)))
            pts.append((cx+rr*cos(t)/m,cy+rr*sin(t)/m))
        c.poly(pts,GOLD[1],GOLD[0],1);c.disk((cx,cy),12,GOLD[2],GOLD[3],.9)
        knot(c,cx,cy,7,4)
    for y in (21,h-21):
        for j in (0,pi):
            line2(c,[(x,y+2.8*sin(x*.20+j)) for x in range(17,w-16)],3.1,GOLD)


def medallion(c):
    """Radial rotelle pasta motif; openings are actual transparent holes."""
    w,h=c.size;x,y=w/2,h/2;r=min(w,h)*.38
    c.line(arc(x,y,r,r,0,2*pi,120),GOLD[0],12)
    c.line(arc(x,y,r,r,0,2*pi,120),GOLD[2],8)
    c.line(arc(x,y,r*.85,r*.85,0,2*pi,96),GOLD[1],3)
    for k in range(8):
        t=2*pi*k/8
        line2(c,[(x+r*.16*cos(t),y+r*.16*sin(t)),(x+r*.86*cos(t),y+r*.86*sin(t))],9,GOLD)
    c.disk((x,y),r*.24,GOLD[1],GOLD[0],1.6);c.disk((x,y),r*.16,GOLD[2],GOLD[3],1)
    for k in range(20):
        t=2*pi*k/20;c.disk((x+r*cos(t),y+r*sin(t)),1.6,GOLD[3],None)


def pilaster(c):
    """Stamped farfalle relief panel with repeated bow silhouettes."""
    w,h=c.size;x=w/2
    rect(c,15,10,w-15,h-10,DARK[0],GOLD[0],1.5)
    rect(c,20,16,w-20,h-16,FOLD[1],GOLD[1],1.2)
    for cy in (h*.23,h*.50,h*.77):
        rr=min(w*.29,21);v=rr*.72
        pts=[(x-rr,cy-v),(x-rr*.65,cy-v*.84),(x-rr*.32,cy-v*.45),(x,cy-3),(x+rr*.32,cy-v*.45),(x+rr*.65,cy-v*.84),(x+rr,cy-v),(x+rr,cy+v),(x+rr*.63,cy+v*.8),(x,cy+4),(x-rr*.63,cy+v*.8),(x-rr,cy+v)]
        c.poly(pts,GOLD[2],GOLD[0],1)
        for side in (-1,1):
            for j in (-1,0,1):c.line([(x+side*5,cy+j*1.2),(x+side*rr*.81,cy+j*v*.72)],GOLD[1],1.6)
        rect(c,x-4,cy-6,x+4,cy+6,GOLD[1],GOLD[0],.8)
    for yy in (19,h-19):line2(c,[(20,yy),(w-20,yy)],4,GOLD)


GROUPS=(
    ('noodle_karst_ribbon_vault',(820,370),vault,'backdrop'),
    ('noodle_karst_near_vault',(740,330),partial(vault,near=True),'foreground'),
    ('noodle_karst_sheet_shelf',(540,212),shelf,'backdrop'),
    ('noodle_karst_sheet_overhang',(540,212),partial(shelf,hanging=True),'foreground'),
    ('noodle_karst_macaroni_thicket',(370,280),macaroni,'backdrop'),
    ('noodle_karst_fusilli_spires',(290,260),fusilli,'middle'),
    ('noodle_karst_conch_bank',(340,190),shellbank,'middle'),
    ('noodle_karst_fettuccine_falls',(320,350),hanging,'foreground'),
    ('noodle_karst_vermicelli_falls',(320,350),partial(hanging,fine=True),'foreground'),
    ('noodle_temple_ravioli_frieze',(320,80),ravioli,'middle'),
    ('noodle_temple_rotelle_medallion',(124,124),medallion,'middle'),
    ('noodle_temple_farfalle_pilaster',(84,210),pilaster,'middle'),
)
ART={name:flat_art(size,draw,'food') for name,size,draw,role in GROUPS}
ROLES={name:role for name,size,draw,role in GROUPS}
TARGETS=targets(ART)
