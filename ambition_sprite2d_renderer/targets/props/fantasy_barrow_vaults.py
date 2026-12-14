"""Flat architectural elevations for the Barrows' layered burial interiors.

Open arches have transparent apertures. Blind loculi and carved monuments
are flat reliefs. Nothing depicts a receding surface, side face, projected
shadow, or vanishing point; physical depth belongs to the placement.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from .fantasy_barrow_atmosphere import flame, painted_frame, animated_target
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint
from .fantasy_barrow_layers import PALE, DARK, block, rect, arch_shape


WARM = ('#827664','#92816a','#776b5b','#a19076','#6b6256','#8e7d69')
COOL = ('#686c66','#77796e','#62665f','#858477','#74786e','#62635c')


def arc(cx, spring, rx, rise, t, pointed):
    if not pointed:
        a=pi+t*pi
        return cx+rx*cos(a),spring+rise*sin(a)
    # Two curved half-arches meeting at a shallow cusp. This is an XY outline.
    u=2*t if t<=.5 else 2*(1-t)
    side=-1 if t<=.5 else 1
    return cx+side*rx*(1-u*u),spring-rise*(2*u-u*u*.65)/1.35


def arcade(c, kind):
    """Self-supporting front elevation with an actual open alpha aperture."""
    w,h=c.size; rng=Random({'round':940,'broad':941,'royal':942}[kind])
    cx=w/2; bottom=h-14; pointed=kind=='royal'
    spring=h*({'round':.47,'broad':.43,'royal':.51}[kind])
    rx=w*.34; rise=spring-46; thickness=28 if kind!='royal' else 34
    palette=WARM if pointed else COOL if kind=='broad' else PALE
    inner=lambda t:arc(cx,spring,rx,rise,t,pointed)
    outer=lambda t:arc(cx,spring,rx+thickness,rise+thickness,t,pointed)
    outer_pts=[outer(i/80) for i in range(81)]
    inner_pts=[inner(i/80) for i in range(81)]
    # Frontal masonry spandrels connect the arch to the lintel. The lower
    # aperture remains completely transparent; no dark painted tunnel.
    left=cx-rx-thickness;right=cx+rx+thickness
    spandrel=[(left,11),(right,11),(right,spring)]+inner_pts[::-1]+[(left,spring)]
    c.poly(spandrel,'#49463e',None)
    d=Canvas(c.size,super_scale=c.s)
    for row,y in enumerate(range(11,round(spring)+24,29)):
        x=left-32 if row%2 else left
        while x<right:
            bw=rng.randint(48,86)
            block(d,x+1,y+1,bw-2,27,rng,tuple(tint(col,'#383b37',.23) for col in palette));x+=bw
    clipped(c,d,contour_mask(c,spandrel))
    c.poly(outer_pts+inner_pts[::-1],'#3e3933',None)
    n=19 if pointed else 15 if kind=='broad' else 13
    for i in range(n):
        a=i/n+.0028;b=(i+1)/n-.0028
        col=rng.choice(palette)
        pts=[outer(a),outer((a+b)/2),outer(b),inner(b),inner((a+b)/2),inner(a)]
        c.poly(pts,col,None)
        c.line(pts[:3],tint(col,'#d8cbb0',.28),1.6)
        c.line(pts[3:],tint(col,'#2c2a26',.40),1.4)
        if i%3==1:
            x,y=pts[1];u,v=pts[4]
            c.line([(x*.62+u*.38,y*.62+v*.38),(x*.30+u*.70+2,y*.30+v*.70)],tint(col,'#2d2d29',.29),.9)
    # Each jamb meets the spring of the arch and the floor plinth.
    for side in (-1,1):
        x=cx-rx-thickness if side<0 else cx+rx
        rect(c,x,spring-1,thickness,bottom-spring+1,'#3e3933')
        y=spring
        while y<bottom-14:
            ht=min(rng.randint(29,45),bottom-14-y)
            if ht<5: break
            block(c,x+1,y+1,thickness-2,ht-2,rng,palette)
            y+=ht
        for yy,hh in ((spring-6,12),(bottom-25,11),(bottom-14,14)):
            block(c,x-5,yy,thickness+10,hh,rng,palette)
        if pointed:
            c.line([(x+thickness*.32,spring+10),(x+thickness*.32,bottom-28)],'#b3a58a',1.5)
            c.line([(x+thickness*.66,spring+10),(x+thickness*.66,bottom-28)],'#51483c',1.5)
    if pointed:
        # Flat sculpted moulding, following the face of the arch.
        c.line([arc(cx,spring,rx+thickness*.73,rise+thickness*.73,i/80,True) for i in range(81)],'#b3a184',2)
        x,y=outer(.5)
        c.poly([(x-8,y+11),(x,y+3),(x+8,y+11),(x,y+20)],'#bba98a',None)


def engraved_panel(c,kind):
    """Solid wall monument, never a transparent door or a loose coffin."""
    w,h=c.size;rng=Random({'sealed':951,'effigy':952,'ancestral':953}[kind]); cx=w/2
    if kind=='sealed':
        # Three courses of loculi with engraved cover stones and stone plugs.
        left=14;top=16;right=w-14;bottom=h-14
        rect(c,left,top,right-left,bottom-top,'#474640')
        for row in range(3):
            y=top+row*(h-32)/3;hh=(h-32)/3
            for col in range(2):
                x=left+col*(w-28)/2;ww=(w-28)/2
                block(c,x+2,y+2,ww-4,hh-4,rng,COOL)
                rect(c,x+9,y+9,ww-18,hh-18,'#4b4a42')
                block(c,x+12,y+12,ww-24,hh-24,rng,DARK)
                u=x+ww/2;v=y+hh/2
                c.poly([(u,v-6),(u+7,v),(u,v+6),(u-7,v)],'#8e8673',None)
                c.line([(u-17,v+12),(u+17,v+12)],'#9a907c',.9)
        return
    spring=h*.39;rx=w*.34;rise=h*.27;bottom=h-25
    c.poly(arch_shape(cx,spring,rx+14,rise+13,bottom+6),'#625b4f',None)
    c.poly(arch_shape(cx,spring,rx,rise,bottom),'#413e36',None)
    c.poly(arch_shape(cx,spring+4,rx-5,rise-3,bottom-3),'#716858',None)
    # Shallow engraved human-shaped memorial on the stone face.
    cy=spring+19; col='#9a8d76' if kind=='effigy' else '#a99b80'
    c.oval((cx,cy),w*.093,h*.063,col,None)
    if kind=='ancestral':
        c.poly([(cx-12,cy-7),(cx-12,cy-16),(cx-5,cy-10),(cx,cy-18),(cx+5,cy-10),(cx+12,cy-16),(cx+12,cy-7)],'#b5a487',None)
    y=cy+h*.065; foot=bottom-13
    c.poly([(cx-10,y),(cx-24,y+12),(cx-27,foot-4),(cx,foot),(cx+27,foot-4),(cx+24,y+12),(cx+10,y)],col,None)
    c.line([(cx-16,y+14),(cx-9,y+35),(cx+9,y+42),(cx+15,y+23)],'#6a6051',2)
    c.line([(cx+16,y+14),(cx+9,y+35),(cx-9,y+42),(cx-15,y+23)],'#786b59',2)
    c.line([(cx, y+45),(cx-8,foot-7)],'#716655',1.5)
    c.line([(cx+5,y+47),(cx+14,foot-8)],'#b3a58c',1.3)
    # Incised face and garment lines: a weathered stone carving rather than
    # a person standing in the recess.
    c.line([(cx-7,cy-2),(cx-3,cy-3)],'#716759',.9)
    c.line([(cx+3,cy-3),(cx+7,cy-2)],'#716759',.9)
    c.line([(cx,cy-1),(cx-1,cy+4),(cx+2,cy+4)],'#746959',.8)
    c.line([(cx-4,cy+8),(cx+4,cy+8)],'#776a5b',.8)
    for dx in (-15,-4,7,17):
        c.line([(cx+dx*.65,y+44),(cx+dx,foot-6)],'#887b66',.9)
    c.line([(cx-20,foot-3),(cx+20,foot-3)],'#b4a58a',1.4)
    for i in range(5):
        a=pi+i*pi/5+.025;b=pi+(i+1)*pi/5-.025
        pts=[(cx+(rx+14)*cos(a),spring+(rise+13)*sin(a)),(cx+(rx+14)*cos(b),spring+(rise+13)*sin(b)),(cx+rx*cos(b),spring+rise*sin(b)),(cx+rx*cos(a),spring+rise*sin(a))]
        c.poly(pts,rng.choice(WARM),None)
    for side in (-1,1):
        x=cx+side*rx-(14 if side<0 else 0)
        for y in range(round(spring),round(bottom-5),25):
            block(c,x+1,y,12,min(23,bottom-y),rng,WARM)
    block(c,cx-rx-18,bottom-3,2*rx+36,13,rng,PALE)


def votive(c, phase=0):
    """Small wall-mounted candle recess; light itself is a scene property."""
    w,h=c.size;cx=w/2;rng=Random(961)
    spring=45;rx=30;rise=27;bottom=h-17
    c.poly(arch_shape(cx,spring,rx+9,rise+9,bottom+3),'#8a7c66',None)
    c.poly(arch_shape(cx,spring,rx,rise,bottom),'#3b3831',None)
    for i in range(7):
        a=pi+i*pi/7+.03;b=pi+(i+1)*pi/7-.03
        pts=[(cx+(rx+9)*cos(a),spring+(rise+9)*sin(a)),(cx+(rx+9)*cos(b),spring+(rise+9)*sin(b)),(cx+rx*cos(b),spring+rise*sin(b)),(cx+rx*cos(a),spring+rise*sin(a))]
        c.poly(pts,rng.choice(PALE),None)
    block(c,cx-rx-9,bottom-2,2*rx+18,10,rng,PALE)
    for dx,ht in [(-14,13),(0,23),(14,17)]:
        x=cx+dx;y=bottom-3-ht
        rect(c,x-3,y,6,ht,'#c6b285');rect(c,x-3,y,2,ht,'#e3d1a6')
        c.line([(x,y),(x,y-3)],'#58412d',.8)
        flame(c,x,y-3,phase,height=11,width=3,offset=dx*.16)


def pier_sconce(c, phase=0):
    """Narrow frontal iron bracket and a single candle for a stone jamb."""
    w,h=c.size;cx=w/2
    c.poly([(cx-9,32),(cx,25),(cx+9,32),(cx+9,62),(cx,73),(cx-9,62)],'#393731',None)
    c.line([(cx-6,35),(cx-6,59)],'#817866',1.2)
    c.disk((cx,33),2,'#a09881',None)
    c.disk((cx,63),2,'#948873',None)
    c.poly([(cx-12,49),(cx+12,49),(cx+8,55),(cx-8,55)],'#655844',None)
    c.line([(cx-11,49),(cx+11,49)],'#b79a68',1.3)
    rect(c,cx-4,29,8,20,'#c9b78e');rect(c,cx-4,29,2,20,'#ebd9b2')
    c.line([(cx,29),(cx,25)],'#59432d',.9)
    flame(c,cx,25,phase,height=13,width=3.8)


def frieze(c,kind):
    w,h=c.size;rng=Random(970 if kind=='family' else 971)
    rect(c,12,13,w-24,h-26,'#62594c')
    for y in (13,h-24):
        for x in range(12,w-12,76):block(c,x+1,y,min(74,w-13-x),11,rng,PALE)
    step=50 if kind=='family' else 68
    for x in range(35,w-30,step):
        y=h/2
        if kind=='family':
            c.poly([(x-13,y),(x,y-10),(x+13,y),(x,y+10)],'#94856d',None)
            c.poly([(x-7,y),(x,y-5),(x+7,y),(x,y+5)],'#50483d',None)
        else:
            c.poly([(x-18,y-11),(x+18,y-11),(x+14,y+4),(x,y+13),(x-14,y+4)],'#a29479',None)
            c.poly([(x-11,y-6),(x+11,y-6),(x+8,y+3),(x,y+8),(x-8,y+3)],'#655b4b',None)


def masonry_edge(c,kind):
    """Frontal broken masonry silhouette for actual near-layer framing."""
    w,h=c.size;rng=Random(982 if kind=='foot' else 983)
    xs=[14+(w-28)*i/80 for i in range(81)]
    if kind=='foot':
        ys=[h*.39+12*sin(x*.024)+5*sin(x*.071)+rng.uniform(-3,3) for x in xs];end=h-14
        ys=[v+(end-v)*abs(2*(x-14)/(w-28)-1)**9 for x,v in zip(xs,ys)]
        shape=list(zip(xs,ys))+[(w-14,h-12),(14,h-12)]
    else:
        ys=[h*.65+14*sin(x*.021)+8*sin(x*.053)+rng.uniform(-4,4) for x in xs];end=14
        ys=[v+(end-v)*abs(2*(x-14)/(w-28)-1)**9 for x,v in zip(xs,ys)]
        shape=list(zip(xs,ys))+[(w-14,12),(14,12)]
    c.poly(shape,'#3d3b35',None)
    d=Canvas(c.size,super_scale=c.s)
    for row,y in enumerate(range(8,h,27)):
        x=-24 if row%2 else 0
        while x<w:
            a=rng.randint(38,83);block(d,x+1,y+1,a-2,25,rng,COOL if kind=='foot' else DARK);x+=a
    clipped(c,d,contour_mask(c,shape))
    c.line(list(zip(xs,ys)),'#6b695a' if kind=='foot' else '#716552',3)
    if kind=='roof':
        for i in (14,39,64):
            x,y=xs[i],ys[i]-1;length=rng.uniform(9,24)
            pts=[(x,y),(x-3,y+length*.35),(x+4,y+length*.7),(x+1,y+length)]
            c.line(pts,'#66543e',2.1);c.line([pts[1],(x-8,y+length*.8)],'#66543e',.9)


GROUPS=(
 ('round_arcade',(340,330),partial(arcade,kind='round'),'backdrop'),
 ('broad_arcade',(430,316),partial(arcade,kind='broad'),'backdrop'),
 ('royal_arcade',(540,384),partial(arcade,kind='royal'),'backdrop'),
 ('sealed_loculi',(284,224),partial(engraved_panel,kind='sealed'),'backdrop'),
 ('effigy_relief',(144,224),partial(engraved_panel,kind='effigy'),'backdrop'),
 ('ancestral_relief',(164,250),partial(engraved_panel,kind='ancestral'),'backdrop'),
 ('votive_recess',(100,128),votive,'backdrop'),
 ('pier_sconce',(44,84),pier_sconce,'backdrop'),
 ('family_frieze',(508,64),partial(frieze,kind='family'),'backdrop'),
 ('royal_frieze',(508,72),partial(frieze,kind='royal'),'backdrop'),
 ('masonry_foot',(640,142),partial(masonry_edge,kind='foot'),'foreground'),
 ('masonry_soffit',(640,120),partial(masonry_edge,kind='roof'),'foreground'),
)
ART={'fantasy_barrow_'+name:flat_art(size,painter,'stone') for name,size,painter,role in GROUPS}
ROLES={'fantasy_barrow_'+name:role for name,size,painter,role in GROUPS}
TARGETS=targets(ART)


# The static architecture keeps its original target. Only the flame animates.
ANIMATED={'fantasy_barrow_votive_recess':votive,
          'fantasy_barrow_pier_sconce':pier_sconce}
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}
for name,painter in ANIMATED.items():
    size=ART[name].size
    SCENE_ASSETS[name].update(idle_frames=12,frame_ms=110)
    TARGETS[name]=animated_target(name,size,painter,12,110)


def source_frame(target,row,index,density=1):
    if row!='idle': raise ValueError('Expected an idle frame')
    art=ART[target]
    if target in ANIMATED:
        return painted_frame(art.size,ANIMATED[target],index,12,density),art.size
    if index!=0: raise ValueError('Static architecture has one frame')
    return art.preview_frame(density),art.size
