"""Shared natural landscape geometry for many dimensions.

The primitives work in normalized square panel coordinates. Material and
plant palettes are separate from shape, arrangement and apparent scale.
These are opaque painted surfaces with transparent silhouettes, not terrain
collision, water simulation or a geological reconstruction.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

from ._scenery_canvas import SceneryCanvas
from .artkit import RGB, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, _leaf_mass, _limb
from .forest_grove import _ground, _layer, _leaf, _profile


@dataclass(frozen=True)
class RockStyle:
    body: RGB
    light: RGB
    shadow: RGB
    strata: tuple[RGB, ...]
    surface: RGB


@dataclass(frozen=True)
class WetlandStyle:
    water: RGB
    water_light: RGB
    bank: RGB
    soil: RGB
    bark: RGB
    foliage: RGB


def atmosphere(art, stops, cloud, *, stretch=3.0, density=.35):
    """Landmark-free haze; match the horizon at both horizontal edges."""
    layer = art.opaque(art.ramp(stops))
    envelope = np.sin(math.pi * art.u)**2
    n = art.noise('drifting cloud', cells=5., octaves=4, stretch=stretch)
    band = np.exp(-((art.v-.39)/.19)**2)
    art.tint(layer, smoothstep(.40, .77, n)*band*envelope, cloud, density)
    n = art.noise('horizon haze', cells=3., octaves=3, stretch=4.)
    art.tint(layer, smoothstep(.30,.72,n)*np.exp(-((art.v-.59)/.095)**2)*envelope,
             cloud, density*.54)
    return layer


def _under(c, edge, color):
    c.poly([*edge, (1.,1.), (0.,1.)], color)


def _sample(edge, x):
    return float(np.interp(x, [p[0] for p in edge], [p[1] for p in edge]))


def _surface(base, amp, phase):
    xs = np.linspace(0., 1., 321)
    return list(zip(xs, _profile(xs, base, amp, phase)))


def stratified_face(c, rng, profile, style, *, levels, erosion=.75):
    """An exposed cliff with continuous beds and short irregular fractures.

    `profile` must span the panel with matching edge heights. `levels` are
    absolute elevations, not thicknesses following the skyline: strata stay
    nearly horizontal and are truncated by the eroded rock silhouette.
    """
    xs = np.linspace(0.,1.,481)
    ys = np.interp(xs, [x for x,_ in profile], [y for _,y in profile])
    edge = list(zip(xs, ys))
    _under(c, edge, style.body)
    for i, level in enumerate(levels):
        # Slightly tilted and faulted beds, with a constant boundary height.
        offset = erosion*np.sin(math.pi*xs)**2*(.008*np.sin(xs*math.tau*2.0+i*.23)
                                               +.003*np.sin(xs*math.tau*7+i*.4))
        bed = np.maximum(ys, level + offset)
        _under(c, list(zip(xs,bed)), style.strata[i % len(style.strata)])
        # Only mark the exposed portion of each bed, not the skyline.
        start = 0
        good = bed > ys + .006
        for j in range(1,len(xs)+1):
            if j==len(xs) or good[j]!=good[start]:
                if good[start] and j-start>1:
                    c.line(list(zip(xs[start:j],bed[start:j]+.002)), mix(style.shadow,style.body,.55), .0018)
                start=j
    # Broad eroded faces shade every exposed bed continuously. This keeps
    # material bands attached to rock rather than looking like stacked blocks.
    mask=Image.new('L',c.image.size);pen=ImageDraw.Draw(mask)
    for x in np.linspace(.10,.90,12):
        y=_sample(profile,x);w=rng.uniform(.013,.040);d=rng.uniform(.08,.19)
        foot=min(.86,y+d);p=[(x,y),(x+w*.46,y+.014),(x+w*.80,foot-.023),
                            (x+w*.20,foot),(x-w*.18,y+d*.60)]
        pen.polygon([c.pt(a,b) for a,b in p],fill=rng.randint(85,190))
    c.image.paste(ImageEnhance.Brightness(c.image).enhance(.77),(0,0),mask)
    # Secondary thin laminations, truncated at the eroded surface.
    for i,level in enumerate(levels):
        for delta in (.010,.018):
            ys2=level+delta+erosion*.006*np.sin(math.pi*xs)**2*np.sin(xs*math.tau*2+i*.23)
            good=ys2>ys+.009
            start=0
            for j in range(1,len(xs)+1):
                if j==len(xs) or good[j]!=good[start]:
                    if good[start] and j-start>1:
                        c.line(list(zip(xs[start:j],ys2[start:j])),mix(style.strata[i%len(style.strata)],style.light,.19),.0014)
                    start=j
    # Broken faces terminate on the next bedding plane. Keep decorative
    # variation away from seams and preserve the continuous underlying beds.
    for _ in range(42):
        x = rng.uniform(.04,.96)
        y = max(_sample(profile,x)+.016,rng.uniform(.43,.72))
        if y>.78:
            continue
        h=rng.uniform(.018,.070)*erosion
        w=rng.uniform(.005,.026)*erosion
        p=[(x,y),(x+w*.24,y+h*.28),(x-w*.35,y+h*.67),(x+w*.45,y+h)]
        c.line(p,mix(style.body,style.shadow,.55),.0013)
        c.line([(a-.0018,b+.001) for a,b in p],mix(style.body,style.light,.40),.0010)
    # A broken rim, following the eroded profile instead of a separate plane.
    lip = [(x,y+.005) for x,y in edge]
    c.line(lip,mix(style.body,style.light,.45),.003)


def shield_slopes(c, rng, style, peaks, *, floor=.64):
    """Broad volcanic shields and attached flow scars, no unique landmark.

    Each peak is (centre, summit, halfwidth), measured on one common floor.
    """
    xs=np.linspace(0.,1.,481)
    shapes=[]
    for center, summit, width in peaks:
        q=np.clip(np.abs(xs-center)/width,0,1)
        # Flatten the summit and flare out the apron of the shield.
        f=.5-.5*np.cos(math.pi*q)
        # A broad summit depression; no tall, sharp cone.
        y=summit+(floor-summit)*f+.009*np.exp(-((q/.16)**2))
        shapes.append(y)
    ys=np.minimum.reduce(shapes)
    # Profiles meet the shared floor at both ends. Broad erosion channels
    # share the slope's silhouette and are clipped to the same land mass.
    ys+=np.sin(math.pi*xs)**2*(.007*np.sin(xs*math.tau*11)+.004*np.cos(xs*math.tau*23))
    edge=list(zip(xs,ys))
    _under(c,edge,style.body)
    _under(c,[(x,y+.045+.009*math.sin(math.tau*x*3)) for x,y in edge],mix(style.body,style.shadow,.24))
    for center,summit,width in peaks:
        for side in (-1,1):
            for k in range(4):
                x=center+side*width*(.14+.11*k)
                end=center+side*width*(.56+.12*k)
                if min(x,end)<.035 or max(x,end)>.965:
                    continue
                y=_sample(edge,x)+.005
                bottom=_sample(edge,end)+.028+rng.uniform(.02,.06)
                mid=(x+end)*.5
                shape=[(x,y),(mid-side*.014,(y+bottom)*.5),
                       (end-side*.010,bottom),(end+side*.018,bottom+.009),
                       (mid+side*.016,(y+bottom)*.5+.016)]
                c.poly(shape,mix(style.body,style.shadow,.28+.12*k))
                c.line(shape[:3],mix(style.body,style.light,.34),.002)
    for level in (.025,.072):
        c.line([(x,y+level) for x,y in edge],mix(style.body,style.light,.27),.0015)


def basalt_column(c, rng, x, foot, h, w, style, *, joints=4):
    """Jointed polygonal basalt with three faces and broken cooling joints.

    A column has its own top cap and attached faces; the slight cap lip is
    material geometry, not a forced-perspective extrusion of a flat shape.
    """
    top=foot-h
    half=w*.5
    lip=min(.012,w*.20,h*.11)
    skew=rng.uniform(-.13,.13)*w
    rough=rng.uniform(-.18,.18)*lip
    cap=[(x-half,top+lip*.44),(x-w*.25,top-lip*.38+rough),
         (x+w*.24,top-lip*.42-rough),(x+half,top+lip*.38),
         (x+w*.24,top+lip),(x-w*.24,top+lip*.92)]
    c.poly([(x-half,top+lip*.44),(x-half+skew,foot),
            (x+half+skew,foot),(x+half,top+lip*.38)],style.shadow)
    c.poly([cap[0],cap[-1],(x-w*.24+skew,foot),(x-half+skew,foot)],mix(style.body,style.light,.44))
    c.poly([cap[-1],cap[-2],(x+w*.24+skew,foot),(x-w*.24+skew,foot)],style.body)
    c.poly(cap,mix(style.light,style.body,.18))
    # Fracture facets within the column faces; a chipped plane is still
    # attached to the same jointed rock and changes across heights.
    for _ in range(3):
        y=top+lip+h*rng.uniform(.10,.69)
        xx=x+skew*(y-top)/h+rng.uniform(-.14,.06)*w
        length=min(foot-y,h*rng.uniform(.11,.24))
        c.poly([(xx,y),(xx+w*.20,y+.004),(xx+w*.12,y+length),
                (xx-w*.04,y+length*.82)],mix(style.body,style.shadow,rng.uniform(.17,.43)))
    c.line([cap[0],cap[-1],cap[-2],cap[3]],mix(style.light,style.body,.45),.0016)
    for k in range(1,joints):
        t=(k+rng.uniform(-.17,.17))/joints
        y=top+lip+(foot-top-lip)*t
        cx=x+skew*t
        path=[(cx-half,y),(cx-w*.23,y+.003),(cx+w*.23,y+.002),(cx+half,y-.002)]
        c.line(path,mix(style.body,style.shadow,.63),.002)
        c.line([(u,v+.0024) for u,v in path],mix(style.body,style.light,.35),.001)
    # Thin erosion marks run vertically within each jointed face.
    for _ in range(3):
        tx=x+rng.uniform(-.18,.19)*w;ty=top+h*rng.uniform(.23,.68)
        c.line([(tx,ty),(tx+skew*.08,ty+h*.12)],mix(style.body,style.shadow,.24),.001)


def basalt_bank(art, style, *, groups, width, floor=.69, talus=False):
    """Variable-height clusters on a common bank, with open space between."""
    c=SceneryCanvas(art);rng=art.rand('jointed rock')
    edge=_surface(floor,.015,1.2)
    _under(c,edge,style.surface)
    _under(c,[(x,y+.032) for x,y in edge],mix(style.surface,style.shadow,.46))
    for center, count, height in groups:
        # Rear columns establish the principal broken cliff profile.
        for j in range(count):
            x=center+(j-(count-1)*.5)*width*.93
            q=(j-(count-1)*.5)/max(count*.5,1)
            h=height*(.80+.20*math.cos(q*math.pi*.65))*rng.uniform(.67,1.18)
            col=mix(style.body,style.light,rng.uniform(.02,.20))
            material=RockStyle(col,mix(style.light,col,.22),style.shadow,style.strata,style.surface)
            basalt_column(c,rng,x,_sample(edge,x)+.015,h,width*rng.uniform(.92,1.12),material,joints=max(2,round(h/.058)))
        # Foreground fragments overlap the rear row, rather than making a
        # perfectly regular organ-pipe facade.
        for j in range(max(2,count//2)):
            x=center+(j-(max(2,count//2)-1)*.5)*width*1.58
            h=height*rng.uniform(.17,.44)
            basalt_column(c,rng,x,_sample(edge,x)+.03,h,width*1.15,style,joints=max(2,round(h/.046)))
    if talus:
        for _ in range(40):
            x=rng.uniform(.047,.953);y=_sample(edge,x)+rng.uniform(.002,.058)
            w=rng.uniform(.012,.035);h=rng.uniform(.009,.026)
            pts=[(x-w,y),(x-w*.66,y-h*.64),(x+.1*w,y-h),(x+w*.84,y-h*.35),(x+w,y)]
            c.poly(pts,style.shadow)
            c.poly([*pts[:3],(x+w*.24,y)],mix(style.body,style.light,rng.uniform(.12,.38)))
    return c.layer()


def flooded_lowlands(art, style, *, base=.57, pools=3):
    """Distant water and low reed banks. Water is part of this card only."""
    c=SceneryCanvas(art);rng=art.rand('flooded country')
    edge=_surface(base,.024,2.9)
    _under(c,edge,mix(style.bank,style.foliage,.48))
    for center in (.20,.52,.78):
        for i in range(16):
            x=center+rng.uniform(-.09,.09);y=_sample(edge,x)+.005
            w=rng.uniform(.006,.014);h=rng.uniform(.009,.024)
            color=mix(style.bank,style.foliage,rng.uniform(.30,.70))
            c.poly([(x-w,y),(x-w*.8,y-h*.38),(x-w*.36,y-h*.83),
                    (x+w*.15,y-h),(x+w*.68,y-h*.68),(x+w,y)],color)
            for side in (-1,1):
                c.line([(x,y),(x+side*w*.24,y-h*.84),(x+side*w*.65,y-h*1.34)],color,.0017)
    c.rect(0.,base+.075,1.,1.,style.water)
    c.rect(0.,base+.075,1.,base+.079,style.water_light)
    for i in range(pools):
        x=(i+.5)/pools;rx=min(.14,.35/pools);y=base+.09+rng.uniform(.0,.048)
        c.oval(x,y,rx,.012,style.bank)
        c.oval(x,y-.004,rx*.92,.007,mix(style.bank,style.foliage,.52))
    for _ in range(54):
        x=rng.uniform(.05,.95);y=rng.uniform(base+.09,.94);w=rng.uniform(.009,.046)
        c.line([(x-w,y),(x+w,y)],mix(style.water,style.water_light,rng.uniform(.20,.58)),.0015)
    return c.layer()


def horsetail(brush, rng, x, foot, h, width, style, *, whorls=7):
    """Jointed tapered stem, whorled branchlets, optional fertile tip."""
    lean=rng.uniform(-.06,.06)*h
    def at(t):
        return x+lean*t*t,foot-h*t
    nodes=[(*at(t),width*(1-.60*t)) for t in np.linspace(0.,1.,13)]
    _limb(brush,nodes,style.bark,scale(style.bark,1.2),scale(style.bark,.78))
    for j in range(1,whorls+1):
        t=j/(whorls+1);cx,cy=at(t);r=width*(1-.6*t)
        brush.line([(cx-r,cy),(cx+r,cy)],.0017,scale(style.bark,.70))
        reach=h*(.23-.13*t)*rng.uniform(.85,1.14)
        for side in (-1,1):
            for offset in (-.20,.03,.27):
                a=math.atan2(-(.25+offset),side)
                tip=(cx+math.cos(a)*reach,cy+math.sin(a)*reach)
                mid=(cx+(tip[0]-cx)*.53,cy+(tip[1]-cy)*.25)
                brush.line([(cx,cy),mid,tip],max(.0008,width*.38),scale(style.foliage,rng.uniform(.82,1.15)))
                for f in (.50,.78):
                    px=mid[0]+(tip[0]-mid[0])*f;py=mid[1]+(tip[1]-mid[1])*f
                    _leaf(brush,px,py,a-.31*side,reach*.21,reach*.024,style.foliage)
    cx,cy=at(1.)
    if rng.random()<.58:
        brush.ellipse(cx,cy-h*.023,width*1.08,h*.034,mix(style.bark,style.foliage,.33))
        for j in range(4):
            y=cy-h*.046+j*h*.014
            brush.line([(cx-width*.75,y),(cx+width*.75,y)],.001,scale(style.bark,.71))


def scale_tree(brush,rng,x,foot,h,width,style,*,forks=3):
    """Lycopsid-inspired scarred trunk and bifurcating leafy branches."""
    lean=rng.uniform(-.08,.08)*h
    top=foot-h*.77
    nodes=[(x,foot,width*1.28),(x+lean*.15,foot-h*.20,width*.84),
           (x+lean*.50,foot-h*.49,width*.67),(x+lean,top,width*.39)]
    _limb(brush,nodes,style.bark,scale(style.bark,1.23),scale(style.bark,.72))
    for side in (-1,1):
        brush.polygon([(x+side*width*.4,foot-h*.10),(x+side*width*2.4,foot+.009),
                       (x+side*width*.12,foot+.009)],scale(style.bark,.84 if side>0 else 1.12))
    # Diamond-shaped leaf bases, confined to the trunk face.
    for j in range(max(7,round(h/.015))):
        t=(j+.5)/max(7,round(h/.015));cy=foot-h*.70*t
        cx=x+lean*t*.9;w=width*(1-.53*t)
        for k in (-1,0,1):
            xx=cx+(k+.12*(j%2))*w*.49
            s=w*.20
            brush.polygon([(xx,cy-s*1.7),(xx+s,cy),(xx,cy+s*1.7),(xx-s,cy)],scale(style.bark,.76))
            brush.line([(xx-s,cy),(xx,cy-s*1.7),(xx+s,cy)],.001,scale(style.bark,1.15))
    def branch(start, angle, length, r, depth):
        dx,dy=math.cos(angle),math.sin(angle)
        end=(start[0]+dx*length,start[1]+dy*length)
        mid=(start[0]+dx*length*.48,start[1]+dy*length*.34)
        _limb(brush,[(*start,r),(*mid,r*.63),(*end,r*.28)],style.bark,scale(style.bark,1.13),scale(style.bark,.74))
        if depth:
            for side in (-1,1):
                branch(end,angle+side*rng.uniform(.34,.56),length*.61,r*.43,depth-1)
        else:
            # Narrow, radially attached leaf tufts, not broadleaf crowns.
            for i in range(16):
                a=angle+(i-7.5)*.20
                L=h*rng.uniform(.045,.081)
                _leaf(brush,*end,a,L,L*.105,scale(style.foliage,rng.uniform(.85,1.22)))
            _leaf_mass(brush,rng,end[0],end[1],h*.047,h*.033,style.foliage,scale(style.foliage,1.15),scale(style.foliage,.83),0)
    for i in range(forks):
        a=-math.pi*.87+i*(math.pi*.74)/max(1,forks-1)
        branch((x+lean,top),a,h*.16,width*.36,2)


def fern_understory(brush,rng,x,foot,radius,style):
    """Low pinnate fronds, distinct from the existing tree-fern crowns."""
    for a in (-2.94,-2.32,-1.70,-1.11,-.35):
        length=radius*rng.uniform(.78,1.10)
        dx,dy=math.cos(a),math.sin(a)
        def at(t):
            return x+dx*length*t,foot+length*(dy*t+.29*t*t)
        brush.line([at(t) for t in np.linspace(0,1,13)],.0012,scale(style.foliage,.82))
        for k in range(1,9):
            t=k/9;px,py=at(t)
            L=length*.27*math.sin(math.pi*t)**.68
            angle=math.atan2(dy+.58*t,dx)
            for side in (-1,1):
                _leaf(brush,px,py,angle+side*.92,L,L*.12,scale(style.foliage,rng.uniform(.91,1.18)))


def marsh(art, style, *, clusters, trees=False):
    """Shallow water with rooting hummocks, attached vegetation and ripples.

    Cluster triples are centre, width and plant height. No external card
    needs to align with the plant roots or water's edge.
    """
    b=LandscapeBrush(art);rng=art.rand('marsh assemblage')
    b.polygon([(0,.633),(1,.633),(1,1),(0,1)],style.water)
    b.line([(0,.634),(1,.634)],.002,style.water_light)
    for x,w,h in clusters:
        y=.631+rng.uniform(-.014,.012)
        b.polygon([(x-w,y+.023),(x-w*.76,y-.009),(x-w*.28,y-.022),(x+w*.21,y-.016),
                   (x+w*.68,y-.004),(x+w,y+.021),(x+w*.65,y+.037),(x-w*.63,y+.036)],style.soil)
        b.polygon([(x-w,y+.019),(x-w*.76,y-.009),(x-w*.28,y-.022),(x+w*.21,y-.016),
                   (x+w*.68,y-.004),(x+w,y+.021),(x+w*.34,y+.013),(x-w*.53,y+.021)],style.bank)
        if trees:
            scale_tree(b,rng,x,y+.006,h,h*.045,style)
            for dx in (-.62,.55):
                fern_understory(b,rng,x+w*dx,y+.015,h*.15,style)
        else:
            for j in range(5):
                px=x+w*(j-2)*.32
                height=h*rng.uniform(.58,1.05)
                horsetail(b,rng,px,y+.008,height,height*.018,style,whorls=6+j%3)
            fern_understory(b,rng,x-w*.33,y+.018,h*.22,style)
        for _ in range(4):
            px=x+w*rng.uniform(-.65,.65);py=y+rng.uniform(.038,.071)
            half=w*rng.uniform(.15,.33)
            b.line([(px-half,py),(px+half,py)],.0015,mix(style.water,style.water_light,.48))
    for _ in range(24):
        x=rng.uniform(.05,.95);y=rng.uniform(.68,.93);half=rng.uniform(.012,.041)
        b.line([(x-half,y),(x+half,y)],.0013,mix(style.water,style.water_light,rng.uniform(.25,.58)))
    return _layer(b)


def mineral_terraces(art, style, water, *, count=4):
    """An accreted mineral bank with irregular, attached shallow pools.

    Each pool belongs to a broad stepped bank. Rounded rims trap water;
    thin sinter veneers follow the bank surface rather than making pots.
    """
    c=SceneryCanvas(art);rng=art.rand('mineral pool contours')
    xs=np.linspace(0.,1.,401)
    ys=np.array([v for _,v in _surface(.65,.012,2.2)])
    ys=np.interp(xs,np.linspace(0.,1.,len(ys)),ys)
    pools=[]
    for i in range(count):
        x=(i+.5)/count;w=.39/count*rng.uniform(.84,1.10)
        rise=rng.uniform(.074,.155)
        q=np.clip(np.abs(xs-x)/(w*1.24),0.,1.)
        crest=.5+.5*np.cos(math.pi*q)
        ys=np.minimum(ys,.65-rise*crest)
        y=.65-rise
        pools.append((x,y,w))
    edge=list(zip(xs,ys))
    _under(c,edge,style.body)
    # Water-bearing travertine benches continue around the whole bank.
    for d,col in ((.035,mix(style.body,style.light,.32)),(.061,mix(style.body,style.shadow,.24)),
                  (.095,mix(style.body,style.light,.15)),(.14,mix(style.body,style.shadow,.28))):
        bed=[(x,y+d+.006*math.sin(math.tau*x*4)*math.sin(math.pi*x)**2) for x,y in edge]
        _under(c,bed,col)
        c.line(bed,mix(style.light,col,.52),.002)
    for x,y,w in pools:
        # Flatten part of the summit and add a lower adjoining ledge. The
        # second pool is offset and shallower, not a matching stacked tub.
        side=rng.choice((-1,1))
        for j,(cx,cy,rx) in enumerate(((x,y+.012,w*.76),
                                      (x+side*w*.24,y+.075,w*.93))):
            rim=[]
            for k in range(48):
                a=k*math.tau/48
                r=1+.071*math.sin(a*5+x*13+j)+.038*math.cos(a*9+j)
                rim.append((cx+math.cos(a)*rx*r,cy+math.sin(a)*(.014+.004*j)*r))
            front=rim[:25]
            foot=[(u,v+.035+.009*math.cos((u-cx)/rx*5+j)) for u,v in front]
            # Sinter deposits join the underlying slope; avoid floating rims.
            c.poly([*rim, *[(cx+rx,cy+.045),(cx-rx,cy+.045)]],style.body)
            c.poly(front+foot[::-1],mix(style.body,style.shadow,.17+.09*j))
            for k in range(2,23,2):
                u,v=front[k];h=rng.uniform(.012,.030)
                c.line([(u,v+.006),(u+.0025*math.sin(k),v+h*.54),(u-.001,v+h)],mix(style.body,style.light,.42),.0018)
            c.poly(rim,style.light)
            inside=[(cx+(u-cx)*.88,cy+(v-cy)*.70-.0015) for u,v in rim]
            c.poly(inside,mix(water,style.body,.08*j))
            c.line([(cx-rx*.48,cy-.005),(cx-rx*.07,cy-.008),(cx+rx*.37,cy-.006)],mix(water,style.light,.47),.0014)
            c.line(front,mix(style.light,style.body,.17),.002)
            if j==0:
                q=cx+side*rx*.37;v=cy+.012
                c.poly([(q-.008,v),(q+.008,v),(q+.014,v+.043),(q-.003,v+.050)],mix(style.light,water,.35))
                c.line([(q,v+.003),(q+.004,v+.025),(q+.005,v+.044)],mix(water,style.light,.53),.0024)
    return c.layer()

def sediment_shelves(art, style, *, phase=1.7):
    """Lower eroded ledges and loose stones, for a near-background slot."""
    b=LandscapeBrush(art);rng=art.rand('loose sediment')
    surface=_ground(b,.61,.041,phase,[style.surface,style.light,style.body,style.shadow])
    for _ in range(48):
        x=rng.uniform(.052,.948);y=surface(x)+rng.uniform(.009,.079)
        w=rng.uniform(.016,.068);h=rng.uniform(.009,.040)
        b.polygon([(x-w*.5,y),(x-w*.42,y-h*.64),(x-w*.14,y-h),(x+w*.4,y-h*.53),(x+w*.5,y)],style.shadow)
        b.polygon([(x-w*.5,y),(x-w*.42,y-h*.64),(x-w*.14,y-h),(x+w*.15,y-h*.34),(x+w*.14,y)],mix(style.body,style.light,rng.uniform(.27,.62)))
        b.line([(x-w*.32,y-h*.42),(x+w*.28,y-h*.22)],.0015,mix(style.body,style.shadow,.46))
    for x in (.12,.28,.42,.65,.79,.89):
        y=surface(x)+.006
        for i in range(5):
            a=-math.pi+rng.uniform(.24,2.84);L=rng.uniform(.019,.041)
            _leaf(b,x,y,a,L,L*.075,style.surface,scale(style.surface,1.13))
    return _layer(b)
