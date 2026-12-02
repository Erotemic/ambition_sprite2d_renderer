"""Repeating sky islands and a suspension viaduct.

Keep the cables, their towers, and the deck on the same depth card. Keep
vegetation and rock on the same island card. The sky contains all soft cloud
shading. Solid surfaces on the other cards have opaque interiors.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import Art, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush


STONE = (88, 115, 155)
STONE_LIGHT = (165, 188, 213)
STONE_DARK = (56, 78, 113)
METAL = (68, 96, 131)
METAL_LIGHT = (140, 169, 195)


def _layer(brush):
    pixels = np.asarray(brush.image, dtype=np.float32)
    pixels[:, :, 3] /= 255.
    return pixels


def _rect(b, x0, y0, x1, y1, color):
    b.polygon([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color)


def _sky(art):
    layer = art.opaque(art.ramp([
        (0.,(53,113,185)),(.27,(95,163,218)),(.43,(150,198,234)),
        (.60,(226,229,217)),(.76,(191,212,235)),(1.,(160,193,223)),
    ]))
    x = art.u[:1]
    envelope = np.sin(math.pi*x)**2
    # Soft light instead of a sun disc. The horizontal variations return to
    # the same color and slope at both edges of the panel.
    art.light(layer, np.exp(-((art.v-.47)/.24)**2)*(.10+.09*np.cos(math.tau*x)),
              (255,239,206), .8)
    for tag, center, half, cells, stretch, strength in (
            ('cirrus',.33,.075,9.,5.,.64), ('distant cloud',.51,.097,8.,3.2,.75),
            ('cloud sea',.65,.21,10.,2.8,.93)):
        noise = art.noise(tag,cells=cells,octaves=4,stretch=stretch)
        band = np.exp(-((art.v-center)/half)**2)
        cloud = smoothstep(.37,.68,noise)*band*envelope
        art.tint(layer,cloud,(247,250,251),strength)
    # Layered cloud tops at the lower edge of the visible sky. Their upper
    # curves share a periodic profile; cloud shadow is painted into the sky.
    for base, amp, color, shadow, phase in (
            (.601,.044,(230,242,250),(177,201,225),.4),
            (.704,.052,(244,248,252),(198,219,238),1.9),
            (.827,.060,(250,252,253),(209,225,241),2.7)):
        profile = base + amp*(.50*np.cos(math.tau*3*x+phase)
                               +.24*np.cos(math.tau*7*x-phase)
                               +.14*np.cos(math.tau*11*x+2*phase))
        depth=art.v-profile
        mask=smoothstep(-.008,.014,depth)
        art.tint(layer,mask,shadow,.83)
        art.tint(layer,mask*np.exp(-((depth-.026)/.065)**2),color,.96)
    art.grain(layer,'sky grain',.65)
    return layer


def _tree(b,rng,x,y,h,color,light):
    """Small wind-shaped trees rooted on a rock surface."""
    lean=rng.uniform(-.16,.26)*h
    top=(x+lean,y-h)
    b.line([(x,y),(x+lean*.3,y-h*.55),top],max(.00065,h*.075),scale(color,.76))
    for direction in (-1,1):
        b.line([(x+lean*.3,y-h*.55),(x+lean*.63+direction*h*.22,y-h*.76)],
               max(.00065,h*.04),scale(color,.80))
    for dx,dy,rx,ry in ((-.19,.11,.25,.20),(.20,.03,.31,.22),
                        (.0,-.13,.30,.23),(-.12,-.01,.24,.18)):
        cx,cy=top[0]+dx*h,top[1]+dy*h
        outline=[]
        for j in range(22):
            a=math.tau*j/22
            r=1+rng.uniform(-.13,.12)
            outline.append((cx+rx*h*r*math.cos(a),cy+ry*h*r*math.sin(a)))
        b.polygon(outline,mix(color,light,rng.uniform(.18,.62)))


def _island(b,rng,x,y,w,h,style,rock,grass,*,trees=0,fall=False):
    """A fragment of floating sedimentary rock with an uneven underside."""
    # A broad shelf, a broken escarpment, and a split crag have different
    # profiles. The top and bottom are sampled at the same horizontal knots
    # so the rock faces and bedding always stay inside the island silhouette.
    profiles={
        'shelf': ((0,.10,.22,.34,.47,.56,.71,.85,1),
                  (.04,-.08,-.11,-.07,-.13,-.09,-.03,-.05,.06),
                  (.04,.40,.49,.86,.78,.59,.47,.22,.06)),
        'crag': ((0,.10,.19,.32,.42,.52,.66,.80,.92,1),
                 (.12,.06,-.16,-.21,-.08,-.15,-.11,-.03,.06,.12),
                 (.12,.30,.57,.78,1.,.81,.94,.53,.31,.12)),
        'split': ((0,.08,.19,.30,.42,.50,.62,.73,.86,1),
                  (.06,-.02,-.09,-.15,-.11,-.02,-.09,-.13,-.02,.07),
                  (.06,.25,.64,.82,.43,.31,.78,.93,.55,.07)),
    }
    xs, tops, bottoms=profiles[style]
    top=[]; bottom=[]
    for i,(t,hi,lo) in enumerate(zip(xs,tops,bottoms)):
        delta=0. if i in (0,len(xs)-1) else rng.uniform(-.055,.055)
        top.append((x+w*t,y+h*(hi+delta)))
        bottom.append((x+w*t,y+h*(lo+delta)))
    # Subdivide the contour between its large ledges. Retain the major
    # breaks, with smaller chipped edges between them.
    def subdivide(points):
        result=[]
        for i,(a,z) in enumerate(zip(points,points[1:])):
            result.append(a)
            for t in (.25,.56,.78):
                jitter=rng.uniform(-.022,.022)*h
                result.append((a[0]+(z[0]-a[0])*t,a[1]+(z[1]-a[1])*t+jitter))
        result.append(points[-1])
        return result
    major_top,major_bottom=top,bottom
    top,bottom=subdivide(top),subdivide(bottom)
    bottom=[(u,max(v,top[i][1])) for i,(u,v) in enumerate(bottom)]
    b.polygon(top+bottom[::-1],scale(rock,.80))

    def edge(t):
        return [(u,v+(z[1]-v)*t) for (u,v),z in zip(top,bottom)]

    # Broad layers follow the irregular contour. Short, interrupted seams
    # and larger fracture faces prevent a grid of equally sized facets.
    for j,(a,z) in enumerate(zip((0,.16,.36,.63),(.16,.36,.63,1.))):
        hi,lo=edge(a),edge(z)
        color=scale(rock,(1.10,1.,.94,.86)[j])
        b.polygon(hi+lo[::-1],color)
        for i in range(1,len(top)-2,5):
            if rng.random()<.75:
                end=min(i+rng.randrange(2,6),len(top)-1)
                b.line(hi[i:end+1],max(.00065,w*.005),scale(color,.84))
    for i in range(1,len(major_top)-2,2):
        # A broad, broken rock face crosses several sedimentary beds.
        a=major_top[i];z=major_bottom[i]
        end=major_top[i+1]
        q=major_bottom[i+1]
        mid=(a[0]+(end[0]-a[0])*.26,a[1]+(z[1]-a[1])*.58)
        tip=(z[0],z[1]-.007*h)
        b.polygon([a,end,(end[0],end[1]+(q[1]-end[1])*.68),mid],
                  scale(rock,rng.uniform(.87,1.05)))
        b.line([a,mid,tip],max(.00075,w*.006),scale(rock,.76))
    # The grass cap follows the surface, including exposed ledges.
    cap=[(u,v+min(h*.09,max(0.,q[1]-v))) for (u,v),q in zip(top,bottom)]
    b.polygon(top+cap[::-1],grass)
    b.line(top[1:-1],max(.0008,w*.009),mix(grass,(206,216,162),.36))
    for i in range(trees):
        u=x+w*rng.uniform(.17,.83)
        v=float(np.interp(u,[a[0] for a in top],[a[1] for a in top]))
        _tree(b,rng,u,v+.001,rng.uniform(.10,.22)*h,scale(grass,.76),grass)
    if fall:
        # Water spills over a ledge and narrows into spray. It belongs to the
        # same card as the island, so the lip never moves away from the rock.
        u=x+w*.73
        v=float(np.interp(u,[a[0] for a in top],[a[1] for a in top]))+h*.028
        length=h*rng.uniform(.78,1.17)
        half=w*.018
        color=mix(rock,(221,242,247),.77)
        b.polygon([(u-half,v),(u+half,v),(u+half*.6,v+length*.42),
                   (u-half*.8,v+length*.81),(u-half*1.8,v+length),
                   (u-half*1.3,v+length*.62),(u-half*.7,v+length*.27)],color)
        b.line([(u,v),(u+half*.13,v+length*.30),(u-half*.45,v+length*.72)],
               max(.00065,half*.32),mix(color,(251,254,251),.52))


def _far(art):
    b=LandscapeBrush(art)
    rng=art.rand('floating terrain')
    # Different elevations, silhouettes, and groups. No tower or other
    # distinctive landmark must recur once per panel.
    for x,y,w,h,style in ((.048,.415,.155,.070,'split'),(.27,.47,.091,.061,'shelf'),
                            (.48,.365,.151,.076,'crag'),(.79,.465,.15,.063,'shelf')):
        _island(b,rng,x,y,w,h,style,(133,170,199),(130,179,171),trees=2)
    for x,y,w,h,style,trees,fall in (
            (.026,.535,.196,.092,'shelf',4,True),(.268,.605,.067,.056,'split',1,False),
            (.359,.450,.201,.116,'crag',4,False),(.608,.565,.113,.063,'shelf',3,False),
            (.779,.487,.187,.142,'split',5,True)):
        _island(b,rng,x,y,w,h,style,(105,139,177),(103,161,142),trees=trees,fall=fall)
    return _layer(b)


DECK=.635
# Outer towers have the same height and distance from the tile edge. The
# middle of the span crosses the seam horizontally.
TOWERS=((.105,.355,.016),(.366,.303,.021),(.663,.337,.017),(.895,.355,.016))


def _cap(b,x,y,w,variant):
    _rect(b,x-w*1.3,y-.004,x+w*1.3,y+.008,STONE_DARK)
    _rect(b,x-w*1.23,y-.006,x+w*1.23,y,STONE_LIGHT)
    if variant%2:
        b.polygon([(x-w*1.23,y-.006),(x-w*.65,y-.023),
                   (x+w*.65,y-.023),(x+w*1.23,y-.006)],STONE)
        b.line([(x-w*1.17,y-.007),(x-w*.62,y-.024),(x+w*.62,y-.024)],.002,STONE_LIGHT)
    else:
        for k in (-1,0,1):
            u=x+k*w*.74
            _rect(b,u-w*.25,y-.018,u+w*.25,y-.006,STONE)
            _rect(b,u-w*.25,y-.018,u+w*.25,y-.015,STONE_LIGHT)


def _tower(b,rng,x,head,w,variant):
    """Twin stone jambs and an open arch above and below the bridge deck."""
    spring=head+.089
    opening=w*.42
    arc=[(x+opening*math.cos(a),spring-opening*1.65*math.sin(a))
         for a in np.linspace(math.pi,0,25)]
    # Use real gaps, not dark rectangles painted over the sky.
    for side in (-1,1):
        inner=x+side*opening
        outer=x+side*w
        outer_bottom=x+side*w*1.42
        b.polygon([(inner,spring),(outer,head+.005),(outer_bottom,1.),(inner,1.)],STONE)
        b.line([(outer,head+.009),(outer_bottom,1.)],.003,STONE_LIGHT if side<0 else STONE_DARK)
    b.polygon([(x-w,head),(x+w,head),(x+w,spring),*arc[::-1],(x-w,spring)],STONE)
    for k in range(12):
        a0,a1=math.pi*k/12,math.pi*(k+1)/12
        def p(a,r):return (x+opening*r*math.cos(a),spring-opening*1.65*r*math.sin(a))
        b.polygon([p(a0,1.04),p(a1,1.04),p(a1,1.63),p(a0,1.63)],
                  mix(STONE,STONE_LIGHT,rng.uniform(.16,.60)))
        b.line([p(a1,1.04),p(a1,1.63)],.00075,STONE_DARK)
    # Inset panel and dressed-stone coping on the solid lintel.
    face_top=head+.014
    face_bottom=spring-opening*1.65-.012
    if face_bottom>face_top+.012:
        _rect(b,x-w*.67,face_top,x+w*.67,face_bottom,scale(STONE,.88))
        _rect(b,x-w*.61,face_top+.002,x+w*.61,face_bottom-.002,mix(STONE,STONE_LIGHT,.20))
        for k in range(1,4):
            y=face_top+(face_bottom-face_top)*k/4
            b.line([(x-w*.60,y),(x+w*.60,y)],.00085,scale(STONE,.81))
    # Masonry courses stay on the actual jambs. No line crosses an opening.
    for k in range(1,33):
        y=head+.017*k
        if y>=1:break
        if y<spring+.008:continue
        outer=w*(1+.42*(y-head)/(1-head))
        for side in (-1,1):
            a,z=sorted((x+side*opening,x+side*outer*.97))
            b.line([(a,y),(z,y)],.0008,mix(STONE,STONE_DARK,.38))
            mid=a+(z-a)*(.40 if k%2 else .66)
            b.line([(mid,y),(mid,y+.016)],.00065,mix(STONE,STONE_DARK,.30))
    # Horizontal bands divide the long masonry shafts.
    for y in (spring+.017, DECK+.031, .816):
        outer=w*(1+.42*(y-head)/(1-head))
        for side in (-1,1):
            a,z=sorted((x+side*opening,x+side*outer*1.12))
            _rect(b,a,y,z,y+.004,STONE_DARK)
            _rect(b,a,y-.002,z,y,STONE_LIGHT)
    _cap(b,x,head,w,variant)


def _span(b,a,ha,z,hz):
    # A smooth sag, shallow near the midpoint of each span. At the seam the
    # outer span is level for a narrow margin, including its painted edges.
    length=z-a
    sag=.085+length*.10
    def y(t):
        q=4*t*(1-t)
        if a<0 or z>1:
            q=min(1.,q/ .985)
        return ha+(hz-ha)*t+sag*q
    # The tile seam lies in the middle of a complete span. Draw its two
    # halves from the same mathematical curve, with equal endpoint heights.
    points=[(a+length*i/160,y(i/160)) for i in range(161)]
    b.line(points,.0048,METAL)
    b.line([(x,v-.0013) for x,v in points],.0014,METAL_LIGHT)
    count=max(5,round(length/.025))
    for j in range(1,count):
        t=j/count
        x=a+length*t
        if x<.018 or x>.982:continue
        v=y(t)
        b.line([(x,v),(x,DECK)],.00165,METAL)
        b.line([(x-.00065,v+.004),(x-.00065,DECK-.004)],.00065,METAL_LIGHT)
        b.ellipse(x,v,.0026,.0024,STONE_DARK)


def _near(art):
    b=LandscapeBrush(art)
    rng=art.rand('viaduct stonework')
    # The spans and rails cross the wrap seam at an identical height. Towers
    # differ in height, width and cap style between spans.
    sequence=[(TOWERS[-1][0]-1,TOWERS[-1][1],TOWERS[-1][2]),*TOWERS,
              (TOWERS[0][0]+1,TOWERS[0][1],TOWERS[0][2])]
    for (a,ha,_),(z,hz,_) in zip(sequence,sequence[1:]):
        _span(b,a,ha+.008,z,hz+.008)
    # Continuous side-elevation girder, rail and lower chord.
    _rect(b,-.01,DECK,1.01,DECK+.024,STONE_DARK)
    _rect(b,-.01,DECK+.002,1.01,DECK+.008,STONE_LIGHT)
    _rect(b,-.01,DECK+.010,1.01,DECK+.021,STONE)
    _rect(b,-.01,DECK+.024,1.01,DECK+.029,STONE_DARK)
    _rect(b,-.01,DECK-.017,1.01,DECK-.014,METAL)
    _rect(b,-.01,DECK-.019,1.01,DECK-.017,METAL_LIGHT)
    for j in range(1,67):
        x=j/67
        if x<.018 or x>.982:continue
        _rect(b,x-.001,DECK-.015,x+.001,DECK,METAL)
        if j%2:
            b.line([(x-.001,DECK+.012),(x-.001,DECK+.019)],.00085,STONE_DARK)
    # An open triangular girder beneath the deck. The top and bottom
    # chords continue across the tile boundary; the diagonal members
    # meet them within each bay rather than ending in midair.
    upper,lower=DECK+.028,DECK+.053
    for j in range(25):
        x0=j/25; x1=(j+1)/25; mid=(x0+x1)/2
        if x0<.018 or x1>.982:continue
        for pts in ([(x0,upper),(mid,lower)],[(mid,lower),(x1,upper)]):
            b.line(pts,.0040,STONE_DARK)
            b.line([(x-.0007,v-.0005) for x,v in pts],.0010,STONE_LIGHT)
        b.ellipse(mid,lower,.0028,.0025,STONE)
    _rect(b,-.01,lower-.002,1.01,lower+.0035,STONE_DARK)
    _rect(b,-.01,lower-.003,1.01,lower-.001,STONE)
    for j,(x,y,w) in enumerate(TOWERS):
        _tower(b,rng,x,y,w,j)
    # The deck crosses the tower jambs, with a continuous coping in front.
    _rect(b,-.01,DECK,1.01,DECK+.004,STONE_LIGHT)
    _rect(b,-.01,DECK+.027,1.01,DECK+.030,STONE_DARK)
    return _layer(b)


def foreground(art):
    b=LandscapeBrush(art)
    # Sparse pennants hang from a cable well above the central play area.
    # Both tile edges have the same cable height and no partial pennants.
    def y(x):
        return .358+.019*(.5-.5*math.cos(math.tau*3*x))
    points=[(i/240,y(i/240)) for i in range(241)]
    b.line(points,.0024,(54,77,104))
    b.line([(x,v-.0008) for x,v in points],.0007,(139,161,181))
    rng=art.rand('cloth pennants')
    colors=((133,91,91),(79,132,139),(174,143,91),(98,123,163))
    for x in (.065,.121,.188,.284,.354,.427,.542,.613,.695,.79,.852,.936):
        v=y(x)
        w=rng.uniform(.0065,.011)
        h=rng.uniform(.017,.030)
        lean=rng.uniform(-.004,.004)
        color=colors[rng.randrange(len(colors))]
        b.polygon([(x-w,v),(x+w,v),(x+w*.20+lean,v+h*.72),
                   (x+lean,v+h),(x-w*.18,v+h*.57)],color)
        b.polygon([(x-w,v),(x-w*.2,v+.002),(x+lean,v+h),
                   (x-w*.18,v+h*.57)],scale(color,.77))
        b.line([(x-w,v+.001),(x+w,v+.001)],.001,scale(color,.68))
    return _layer(b)


def skybridge(layer_key: str, art: Art) -> np.ndarray:
    if layer_key=='sky':
        return _sky(art)
    if layer_key=='far_backplate':
        return _far(art)
    if layer_key=='near_background':
        return _near(art)
    return art.blank()
