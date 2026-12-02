"""A natural calcite cavern with layered rock, pools and mineral deposits.

Coordinates are in the same square panel space as the other parallax scenes.
The distant cavern, intermediate formations and near ledges have independent
silhouettes; none depends on an edge lining up with another moving panel.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .artkit import Art, mix, scale, smoothstep
from .parts import fog, vignette


# Deliberately distinct silhouettes, not repeated arches or uniform teeth.
FAR_ROOF = [(-.05,.30),(.06,.36),(.13,.42),(.20,.365),(.25,.29),
            (.32,.245),(.41,.275),(.48,.26),(.55,.19),(.63,.21),
            (.72,.31),(.79,.37),(.86,.32),(.95,.27),(1.05,.30)]
FAR_FLOOR = [(-.05,.64),(.08,.61),(.14,.66),(.20,.69),(.27,.665),
             (.35,.70),(.45,.745),(.51,.73),(.58,.68),(.64,.63),
             (.70,.65),(.77,.71),(.85,.69),(.93,.65),(1.05,.67)]
NEAR_ROOF = [(-.05,.40),(.09,.36),(.16,.32),(.22,.35),(.27,.29),
             (.34,.23),(.44,.25),(.55,.245),(.65,.275),(.70,.34),
             (.77,.39),(.86,.345),(.94,.30),(1.05,.35)]
NEAR_FLOOR = [(-.05,.62),(.10,.60),(.18,.635),(.23,.67),(.31,.71),
              (.37,.74),(.48,.75),(.55,.705),(.62,.69),(.68,.71),
              (.74,.665),(.81,.60),(.90,.61),(1.05,.62)]


def _curve(points, samples=9):
    """Sample a Catmull-Rom spline through hand-authored control points."""
    result = []
    pts = [points[0], *points, points[-1]]
    for a,b,c,d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for j in range(samples):
            t = j/samples
            result.append(tuple(.5*((2*bb)+(-aa+cc)*t
                +(2*aa-5*bb+4*cc-dd)*t*t+(-aa+3*bb-3*cc+dd)*t*t*t)
                for aa,bb,cc,dd in zip(a,b,c,d)))
    return [*result, points[-1]]


class Painter:
    """Flat painted shapes, with a common panel coordinate system."""

    def __init__(self, art):
        self.art = art
        self.image = Image.new('RGBA',(art.n,art.n))
        self.pen = ImageDraw.Draw(self.image)

    def xy(self, points):
        return [(round(x*self.art.n),round(y*self.art.n)) for x,y in points]

    def poly(self, points, colour):
        self.pen.polygon(self.xy(points),fill=tuple(colour)+(255,))

    def line(self, points, colour, width=.0015):
        self.pen.line(self.xy(points),fill=tuple(colour)+(255,),
                      width=max(1,round(width*self.art.n)),joint='curve')

    def fill_layer(self, layer):
        rgba = np.asarray(self.image,dtype=np.float32)
        self.art.put(layer, rgba[:,:,3]/255., rgba[:,:,:3])


def _sample(points,x):
    return float(np.interp(x,[p[0] for p in points],[p[1] for p in points]))


def _offset(points, y):
    return [(x,v+y) for x,v in points]


def _dripstone(rng, x, root, height, width, sign):
    """Shared geometry for irregular tapered flowstone and foreground tips."""
    levels = (0.,.12,.27,.45,.64,.81,.93,1.)
    radii = (1.,.84,.72,.61,.43,.28,.13,.014)
    lean = rng.uniform(-.22,.22)*height
    left,mid,right = [],[],[]
    for t,r in zip(levels,radii):
        cy = root+sign*height*t
        cx = x+lean*t+width*.15*math.sin(t*math.pi*1.5)
        w = width*r
        left.append((cx-w*rng.uniform(.86,1.15),cy))
        mid.append((cx-w*.23,cy))
        right.append((cx+w*rng.uniform(.86,1.14),cy))
    return left,mid,right


def _flowstone(p, left, mid, right, base, bright, shadow, rng):
    """Long fluted mineral ribs sharing a continuous tapered silhouette."""
    l,m,r = (_curve(q,5) for q in (left,mid,right))
    p.poly(l+r[::-1],shadow)
    p.poly(l+m[::-1],base)
    # Bands bend around the formation instead of traversing empty air.
    def rib(f):
        return [(a[0]+(b[0]-a[0])*f,a[1]) for a,b in zip(l,r)]
    for a,b,col in ((.08,.19,mix(base,bright,.48)),(.24,.33,mix(base,bright,.24)),
                    (.45,.57,mix(base,shadow,.34)),(.66,.75,mix(base,shadow,.15)),
                    (.83,.92,mix(shadow,bright,.16))):
        # Mineral ribs merge and spread as a deposit grows. The varying
        # width avoids the uniform fluting of a turned wooden spindle.
        ra,rb=rib(a),rib(b)
        bend=rng.uniform(.02,.065); phase=rng.uniform(0.,math.tau)
        def wander(path,sign):
            return [(x+(r[i][0]-l[i][0])*bend*sign*math.sin(i/len(path)*8+phase),y)
                    for i,(x,y) in enumerate(path)]
        p.poly(wander(ra,1)+wander(rb,-1)[::-1],col)
    # Calcite accumulates in irregular tongues; these tapered patches
    # make the large forms read as wet stone rather than wood grain.
    for start,end,f,w in ((.12,.44,.20,.08),(.50,.83,.30,.12),
                          (.18,.66,.70,.065)):
        lo=round(start*(len(l)-1)); hi=round(end*(len(l)-1))
        if hi-lo<3: continue
        a=[];b=[]
        for i in range(lo,hi+1):
            t=(i-lo)/(hi-lo); width=w*math.sin(math.pi*t)**.65
            x,y=l[i]; span=r[i][0]-x
            u=x+span*(f+.035*math.sin(t*7))
            a.append((u-span*width,y));b.append((u+span*width,y))
        p.poly(a+b[::-1],mix(base,bright,.26 if f<.5 else .08))
    p.line(l[2:-3],mix(base,bright,.68),.0014)
    p.line(r[3:-3],mix(base,shadow,.55),.0014)
    for i in (2,4,5):
        if i>=len(left)-1: continue
        a,b=left[i],right[i]
        f=rng.uniform(.15,.42)
        lip=_curve([a,(a[0]+(b[0]-a[0])*f,a[1]+.004),b])
        p.line(lip,mix(base,shadow,.40),.0016)
        p.line(_offset(lip,.0018),mix(base,bright,.29),.0009)


def _column(p,rng,x,top,bottom,w,base,bright,shadow,lean):
    """A joined column with irregular scallops and a flared mineral skirt."""
    left,mid,right=[],[],[]
    widths=(1.9,1.3,1.04,.75,.56,.64,.52,.77,1.06,1.5,2.05)
    for i,r in enumerate(widths):
        t=i/(len(widths)-1)
        cx=x+lean*math.sin(math.pi*t)+w*.23*math.sin(8*t)
        y=top+(bottom-top)*t
        left.append((cx-w*r*rng.uniform(.86,1.14),y))
        mid.append((cx-w*r*.25,y))
        right.append((cx+w*r*rng.uniform(.88,1.13),y))
    _flowstone(p,left,mid,right,base,bright,shadow,rng)


def _ledge(p, points, sign, base, bright, shadow, rng):
    """Flowstone terrace: curved limestone lip, eroded face, dark recess."""
    edge=_curve(points)
    outer=0. if sign==1 else 1.
    p.poly(edge+[(edge[-1][0],outer),(edge[0][0],outer)],mix(base,shadow,.43))
    # Several unequal ledges recede into the mass. These contours share
    # the same geological profile but vary in thickness and roughness.
    for depth,thick,col in ((.120,.065,mix(base,shadow,.32)),
                            (.078,.050,mix(base,shadow,.23)),
                            (.039,.047,mix(base,shadow,.09)),(.0,.048,mix(base,bright,.12))):
        upper=[]; lower=[]
        for i,(x,y) in enumerate(edge):
            wave=.006*math.sin(x*29+depth*28)+.003*math.sin(x*81+depth*20)
            a=max(0.,depth+wave) if depth else 0.
            b=a+thick*(.75+.25*math.sin(x*39+depth*30))
            upper.append((x,y-sign*a));lower.append((x,y-sign*b))
        p.poly(upper+lower[::-1],col)
        p.line(lower,mix(col,shadow,.34),.0014)
        p.line(upper,mix(col,bright,.18),.0011)
    # Broad, angular fracture surfaces interrupt the curved terraces.
    for _ in range(25):
        x=rng.uniform(.015,.985);w=rng.uniform(.020,.066)
        y=_sample(edge,x); depth=rng.uniform(.038,.11)
        a=(x-w*.3,_sample(edge,x-w*.3)-sign*.018)
        b=(x+w*.5,_sample(edge,x+w*.5)-sign*.022)
        c=(x+w*.62,y-sign*depth*.66)
        d=(x+w*.19,y-sign*depth)
        e=(x-w*.46,y-sign*depth*.62)
        p.poly([a,b,c,d,e],mix(base,shadow,rng.uniform(.20,.49)))
        p.poly([a,b,c,(x+w*.09,y-sign*depth*.61)],mix(base,bright,rng.uniform(.03,.14)))
        p.line([b,c,d],mix(base,shadow,.45),.0012)
    # Short fractures and flakes concentrate at shelf corners. Rather than
    # texture the whole scene with confetti, follow the actual ledge.
    for _ in range(42):
        x=rng.uniform(.025,.975); y=_sample(edge,x)
        d=rng.uniform(.012,.050); w=rng.uniform(.006,.022)
        pts=[(x,y-sign*.004),(x-w*.1,y-sign*d*.32),
             (x+w*.62,y-sign*d*.64),(x+w*.45,y-sign*d)]
        p.line(pts,mix(base,shadow,.64),.0016)
        p.line([(a+.0017,b) for a,b in pts[1:]],mix(base,bright,.37),.0009)
    # Veins trace selected portions of an exposed limestone shelf.
    # A dark fissure with a pale calcite lip follows the actual profile.
    for x0,x1 in ((.10,.22),(.31,.38),(.63,.74),(.84,.92)):
        points=[(x,y-sign*(.018+.004*math.sin(x*83))) for x,y in edge
                if x0<x<x1]
        if len(points)>2:
            p.line(points,mix(base,shadow,.42),.0026)
            p.line(_offset(points,sign*.0017),mix(base,bright,.53),.0012)
    return edge


def _cluster(p,rng,x,y,height,colour,rock,*,ceiling=False,wide=1.):
    """Quartz growing from a host-rock seam, varied prisms and tiny chips."""
    sign=1 if ceiling else -1
    def pt(dx,dy):return x+dx*height*wide,y+sign*dy*height
    root=[pt(-.58,-.10),pt(-.49,.04),pt(-.32,.13),pt(-.04,.18),
          pt(.25,.11),pt(.45,.04),pt(.61,-.10),pt(.46,-.22),pt(-.43,-.23)]
    p.poly(root,scale(rock,.75))
    p.poly(root[:7]+[pt(.25,-.06),pt(-.2,-.055)],mix(rock,colour,.23))
    # Larger crystals behind, smaller shards in front, not one identical fan.
    specs=[(-.31,.47,-.68),(.32,.62,.57),(-.07,1.,-.14),(.17,.76,.25),
           (-.22,.67,-.40),(.40,.31,.77),(-.42,.28,-.9),(.08,.35,.13)]
    for off,h,angle in specs:
        bx,by=pt(off,rng.uniform(.01,.1)); h*=height*rng.uniform(.87,1.08)
        ux,uy=math.sin(angle),sign*math.cos(angle)
        nx,ny=abs(uy),-ux*sign
        w=h*rng.uniform(.09,.16)
        def q(t,d):return bx+ux*h*t+nx*w*d,by+uy*h*t+ny*w*d
        a,b,c=q(0,-1),q(0,-.20),q(0,1)
        d,e,f=q(.79,-1),q(.88,-.20),q(.76,1)
        tip=q(1,0.)
        base=scale(colour,rng.uniform(.72,1.04))
        p.poly([a,d,tip,f,c],scale(base,.44))
        p.poly([a,d,e,b],mix(base,(218,244,230),.14))
        p.poly([b,e,f,c],scale(base,.58))
        p.poly([d,tip,e],mix(base,(232,255,247),.48))
        p.poly([e,tip,f],scale(base,.87))
        p.line([a,d,tip],mix(base,(219,255,244),.47),.0012)
        if h>.027:
            p.line([q(.16,-.7),q(.58,-.7)],mix(base,(227,255,241),.40),.0008)
    for _ in range(15):
        u,v=pt(rng.uniform(-.52,.52),rng.uniform(-.08,.045));w=height*rng.uniform(.018,.065)
        p.poly([(u-w,v),(u-w*.26,v+sign*w*.82),(u+w*.66,v+sign*w*.46),
                (u+w,v-sign*w*.32)],mix(rock,colour,rng.uniform(.13,.56)))


def _pool(p, shore, colour, rng):
    """The reflection is on a distant floor, not an in-game water surface."""
    rim=_curve(shore)
    p.poly(rim+[(rim[-1][0],1.1),(rim[0][0],1.1)],scale(colour,.47))
    for depth,tone in ((.0,.88),(.012,.72),(.034,.60),(.063,.51)):
        p.poly(_offset(rim,depth)+_offset(rim,depth+.012)[::-1],scale(colour,tone))
    p.line(rim,mix(colour,(142,191,184),.27),.0018)
    for _ in range(75):
        x=rng.uniform(.08,.92);y=_sample(rim,x)+rng.uniform(.005,.085)
        w=rng.uniform(.004,.044)*(1+(y-.60)*4)
        p.line([(x-w,y),(x+w,y)],scale(colour,rng.uniform(.64,1.13)),rng.uniform(.00065,.0016))


def _distant(art):
    # Warm mineral light below, cold shadows overhead, and one broad
    # open chamber rather than two evenly spaced arch-shaped holes.
    layer=art.opaque(art.ramp([(0.,(12,19,32)),(.28,(23,36,49)),
        (.51,(48,70,81)),(.67,(50,85,87)),(.82,(21,45,52)),(1.,(12,22,32))]))
    art.light(layer,art.spot(.49,.60,.39,1.6),(55,125,121),.42)
    art.light(layer,art.spot(.18,.46,.27,2),(90,109,150),.22)
    p=Painter(art); rng=art.rand('deep cavern')
    # The diffuse light reveals a remote wall, with huge scalloped calcite
    # banks interrupted by deep joints. The distant relief is intentionally
    # low contrast so players remain readable against the middle of the cave.
    distant_banks = (
        ([(-.05,.31),(.08,.32),(.16,.38),(.195,.44),(.19,.48),(.25,.52),
          (.27,.57),(.32,.61),(.27,.68),(-.05,.70)],(37,58,69)),
        ([(.23,.66),(.28,.60),(.30,.56),(.35,.555),(.36,.49),(.40,.478),
          (.43,.50),(.44,.55),(.49,.58),(.48,.61),(.54,.65),(.61,.68)],(42,65,74)),
        ([(.55,.68),(.61,.62),(.59,.58),(.64,.535),(.67,.49),(.67,.435),
          (.72,.395),(.79,.38),(.82,.33),(.92,.34),(1.05,.29),(1.05,.71)],(35,53,65)),
    )
    for pts,col in distant_banks:
        # A collection of broad faceted relief planes, rather than isolated
        # mountain silhouettes. The small edges turn inward on the wall.
        p.poly(pts,col)
        for i in range(1,len(pts)-3):
            a,b,c=pts[i-1:i+2]
            if math.dist(a,b)>.15 or math.dist(b,c)>.15:
                continue
            mid=((a[0]+c[0])*.5,(a[1]+c[1])*.5)
            d=(mid[0]+.028,mid[1]+.055)
            p.poly([a,b,c,d],mix(col,(75,105,111),rng.uniform(.12,.35)))
            if i%3==0:
                p.line([b,d],mix(col,(24,43,57),.50),.0012)
        p.line(pts[1:-2],mix(col,(73,107,110),.19),.0013)
    # Low terraces follow the floor in the deep chamber. Several broken
    # edges and crevices catch the light that scatters from the pool.
    for base_y,offset,col in ((.535,0.,(43,67,76)),(.575,.13,(43,71,79)),
                               (.606,.3,(49,79,84))):
        points=[(x,base_y+.012*math.sin(13*x+offset)+.007*math.sin(36*x+offset*8))
                for x in np.linspace(-.03,1.03,32)]
        p.poly(points+_offset(points,.038)[::-1],col)
        p.line(points,mix(col,(91,139,136),.29),.0015)
    # Tiny silhouettes at the far bank establish scale without placing
    # another massive pillar in the center of the screen.
    for x,h,w in ((.40,.084,.012),(.435,.045,.014),(.49,.11,.017),
                  (.54,.039,.013),(.57,.066,.012)):
        l,m,r=_dripstone(rng,x,.645,h,w,-1)
        _flowstone(p,l,m,r,(48,76,82),(67,104,105),(35,59,68),rng)
    # Folded rock curtains in the distance are sculpted downward from the
    # roof. The dark areas between them remain the deepest part of the cave.
    roof=[(-.06,.32),(.08,.41),(.17,.36),(.28,.32),(.36,.26),(.44,.31),
          (.53,.22),(.60,.26),(.67,.30),(.74,.33),(.86,.39),(.94,.31),(1.05,.32)]
    _ledge(p,roof,1,(42,59,70),(86,113,115),(25,40,53),rng)
    for x,h,w in ((.09,.12,.037),(.14,.16,.025),(.31,.11,.022),(.36,.14,.039),
                  (.65,.15,.031),(.68,.20,.029),(.74,.13,.025),(.87,.12,.038)):
        l,m,r=_dripstone(rng,x,_sample(roof,x)-.032,h+.032,w,1)
        _flowstone(p,l,m,r,(46,69,78),(86,120,121),(30,48,64),rng)
    # The pool is a distant small-scale cue. Columns descend behind its rim.
    shore=[(-.03,.64),(.10,.625),(.21,.65),(.31,.635),(.41,.625),
           (.50,.637),(.61,.626),(.70,.643),(.82,.63),(1.03,.65)]
    for x,w,lean in ((.20,.023,.026),(.68,.016,-.021),(.91,.038,-.032)):
        _column(p,rng,x,_sample(roof,x)-.04,_sample(shore,x)+.012,w,
                (41,63,75),(74,101,108),(26,46,60),lean)
    _pool(p,shore,(65,115,118),rng)
    p.fill_layer(layer)
    # Scattered light varies across the chamber instead of applying a
    # uniform atmospheric wash that flattens the silhouettes.
    art.light(layer,art.spot(.46,.63,.27,2.2),(80,166,155),.20)
    art.shade(layer,art.noise('wall texture',cells=9,octaves=5),.10)
    art.grain(layer,'deep stone',1.7)
    return layer


def _formations(art,near):
    layer=art.blank(); p=Painter(art); rng=art.rand('flowstone')
    if near:
        roof,floor=NEAR_ROOF,NEAR_FLOOR
        base=(72,65,77); bright=(143,126,112); shadow=(28,29,44)
        # Keep the middle of the scene open. The broadest rock mass is at
        # the right, the left is a hanging curtain, not a duplicate column.
        columns=((.83,.040,-.036),)
        hang=((.13,.12,.039),(.19,.18,.032),(.235,.115,.023),
              (.715,.145,.036),(.765,.17,.023),(.91,.10,.031))
        rise=((.09,.13,.051),(.23,.09,.034),(.31,.055,.028),
              (.60,.07,.032),(.76,.10,.035),(.93,.12,.049))
        crystals=((.23,.094,(106,195,189)),(.34,.050,(116,175,177)),
                  (.72,.106,(170,126,198)),(.89,.068,(126,183,208)))
    else:
        roof,floor=FAR_ROOF,FAR_FLOOR
        base=(61,78,88); bright=(117,145,141); shadow=(30,48,62)
        columns=((.30,.029,.045),(.70,.022,-.047))
        hang=((.10,.12,.027),(.17,.08,.025),(.37,.115,.024),
              (.45,.10,.019),(.64,.12,.035),(.86,.16,.032),(.91,.10,.021))
        rise=((.16,.085,.037),(.29,.105,.029),(.45,.056,.029),
              (.53,.07,.032),(.67,.10,.037),(.89,.077,.027))
        crystals=((.13,.053,(99,170,179)),(.39,.073,(94,164,172)),
                  (.58,.050,(117,181,178)),(.80,.064,(147,135,176)))
    # Connected flowstone ledges have a dark body and multiple carved lips.
    re=_ledge(p,roof,1,base,bright,shadow,rng)
    fe=_ledge(p,floor,-1,base,bright,shadow,rng)
    for x,w,lean in columns:
        _column(p,rng,x,_sample(re,x)-.04,_sample(fe,x)+.045,w,
                base,bright,shadow,lean)
    for sign,edge,sites in ((1,re,hang),(-1,fe,rise)):
        for x,h,w in sites:
            root=_sample(edge,x)-sign*.025
            l,m,r=_dripstone(rng,x,root,h+.025,w,sign)
            _flowstone(p,l,m,r,base,bright,shadow,rng)
    # Small fragments and boulders at the foot of the calcite curtains.
    for x in (.10,.22,.32,.46,.62,.74,.87,.95):
        y=_sample(fe,x)+.009;w=rng.uniform(.017,.045);h=rng.uniform(.013,.027)
        q=[(x-w,y),(x-w*.68,y-h*.64),(x-w*.15,y-h),
           (x+w*.64,y-h*.82),(x+w,y),(x+w*.77,y+h*.31),(x-w*.57,y+h*.28)]
        p.poly(q,shadow);p.poly(q[:5]+[(x,y+h*.06)],base)
        p.poly(q[1:4]+[(x-w*.12,y-h*.37)],mix(base,bright,.33))
    for x,h,col in crystals:
        y=_sample(fe,x)+.008
        _cluster(p,rng,x,y,h,col,base,wide=.96 if near else 1.1)
    if near:
        # A small ceiling seam of pendant crystals, less saturated than
        # the floor clusters, and an isolated second deposit on the left.
        for x,h,col in ((.18,.044,(115,181,188)),(.74,.043,(150,149,197))):
            _cluster(p,rng,x,_sample(re,x)-.006,h,col,base,ceiling=True)
    p.fill_layer(layer)
    mask=layer[:,:,3].copy()
    # Low-frequency variations stay inside the rock. Sharp stone contours
    # and subdued ambient light are retained at reduced background tiers.
    noise=art.noise('mineral grain',cells=12,octaves=4)
    art.shade(layer,mask*(1-noise),.13)
    for x,h,col in crystals:
        y=_sample(fe,x)+.008
        art.light(layer,mask*art.spot(x,y-h*.20,h*2.3,2.2),col,.24)
        art.glow(layer,art.spot(x,y-h*.35,h*1.24,2.1),col,.075)
    # Cool light reflected upward from the chamber behind the rock.
    art.light(layer,mask*art.spot(.5,.57,.52,2),(82,135,134),.15)
    art.shade(layer,mask*smoothstep(.55,.08,art.v),.13)
    art.grain(layer,'stone finish',1.5)
    return layer


def cave(layer_key: str, art: Art, p: dict) -> np.ndarray:
    if layer_key=='sky':
        return _distant(art)
    if layer_key in ('far_backplate','near_background'):
        return _formations(art,layer_key=='near_background')
    layer=art.blank()
    # The atmosphere is subtle and confined toward the pool; do not fog
    # over the entire scene or make the foreground and distant layers merge.
    art.put(layer,fog(art,'pool mist',.68,.12,cells=3.),(76,120,124),.09)
    vignette(art,layer,p['black'],.13)
    return layer
