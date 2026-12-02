"""Bamboo woodland at dusk, with independent, repeating depth cards.

The shrine and lanterns belong to placed scenery, not the repeat panels.
Mist is painted into the sky and the colours of distant objects. Solid leaves,
wood and stones do not use an atmosphere overlay for their shading.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import Art, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, fir, oak


FOREST = {
    "top": (27, 57, 65), "mid": (79, 130, 116),
    "glow": (230, 222, 160), "mist": (163, 190, 164),
    "far": (58, 103, 96), "near": (22, 47, 43),
    "near_light": (65, 107, 72),
}


def _profile(x, base, amp, phase):
    """Smooth, periodic terrain, with level tangents at panel edges."""
    e = np.sin(math.pi*x)**2
    return base + amp*e*(.57*np.cos(math.tau*2*x+phase)
                         +.25*np.sin(math.tau*5*x-phase)
                         +.18*np.cos(math.tau*9*x+phase))


def _sky(art):
    p = FOREST
    x = art.u[:1]
    layer = art.opaque(art.ramp([
        (0.,p['top']),(.29,(62,113,113)),(.48,(143,180,155)),
        (.61,(192,204,160)),(.76,(99,151,133)),(1.,(40,83,79)),
    ]))
    envelope = np.sin(math.pi*x)**2
    # Large openings of warm light, with soft mist between the ridges.
    art.light(layer, np.exp(-((art.v-.53)/.19)**2)*(.17+.33*envelope),
              p['glow'], .73)
    for base,amp,phase,col in ((.53,.095,.7,(151,181,155)),
                               (.59,.09,2.1,(116,158,139)),
                               (.66,.06,4.2,(92,142,127))):
        depth = art.v-_profile(x,base,amp,phase)
        m = smoothstep(-.003,.005,depth)
        art.tint(layer,m,col,.91)
        art.tint(layer,m*np.exp(-((depth-.059)/.063)**2),p['mist'],.44)
    mottles=art.noise('distant air',cells=4.,octaves=3,stretch=2.8)
    art.tint(layer, smoothstep(.43,.74,mottles)*envelope*np.exp(-((art.v-.53)/.20)**2),
             p['mist'],.13)
    art.grain(layer,'sky grain',.65)
    return layer


def _ground(brush, base, amp, phase, colours):
    xs=np.linspace(0.,1.,321)
    line=_profile(xs,base,amp,phase)
    top=list(zip(xs,line))
    brush.polygon(top+[(1.,1.),(0.,1.)],colours[0])
    # Continuous bands use the same contour at both edges.
    for depth,col in zip((.014,.041,.10),colours[1:]):
        brush.polygon([(x,y+depth) for x,y in top]+[(1.,1.),(0.,1.)],col)
    def surface(x):
        return float(_profile(x,base,amp,phase))
    return surface


def _leaf(b, x, y, angle, length, width, col, rib=None):
    """A pointed lanceolate leaf, with a curved edge and folded face."""
    ux,uy=math.cos(angle),math.sin(angle)
    nx,ny=-uy,ux
    def pt(t,s):
        return (x+ux*length*t+nx*width*s,y+uy*length*t+ny*width*s)
    a,tip=pt(0,0),pt(1,.07)
    b.polygon([a,pt(.22,-.72),pt(.52,-1.),pt(.78,-.54),tip,
               pt(.70,.49),pt(.36,.74),pt(.13,.42)],col)
    if rib is not None:
        b.polygon([a,pt(.22,-.72),pt(.52,-1.),pt(.78,-.54),tip,pt(.52,0)],rib)


def _sprig(b,rng,x,y,dx,dy,length,col,detail):
    """A curved bamboo twig with alternating tapered leaves."""
    end=(x+dx*length,y+dy*length)
    mid=(x+dx*length*.56,y+dy*length*.56-.10*length)
    b.line([(x,y),mid,end],max(.00055,length*.022),scale(col,.82))
    direction=math.atan2(dy,dx)
    for i in range(1,6):
        t=i/6
        if t<.56:
            q=t/.56
            px=x+(mid[0]-x)*q; py=y+(mid[1]-y)*q
        else:
            q=(t-.56)/.44
            px=mid[0]+(end[0]-mid[0])*q; py=mid[1]+(end[1]-mid[1])*q
        for side in (-1,1):
            a=direction+side*rng.uniform(.32,1.04)
            L=length*rng.uniform(.35,.55)*(1-.36*t)
            c=scale(col,rng.uniform(.83,1.16))
            _leaf(b,px,py,a,L,L*rng.uniform(.105,.155),c,
                  scale(c,1.13) if detail else None)
    _leaf(b,*end,direction,length*.32,length*.044,col)


def _culm(b,rng,x,foot,h,w,lean,col,leaves,detail):
    """A tapered bamboo stalk. Each branch begins at a visible node."""
    def center(t):
        return x+lean*t*t,foot-h*t
    def r(t):
        return w*(1-.62*t)*.5
    ts=np.linspace(0,1,25)
    left=[(center(t)[0]-r(t),center(t)[1]) for t in ts]
    right=[(center(t)[0]+r(t),center(t)[1]) for t in ts]
    b.polygon(left+right[::-1],col)
    if detail:
        light=[(center(t)[0]-r(t)*.26,center(t)[1]) for t in ts]
        dark=[(center(t)[0]+r(t)*.52,center(t)[1]) for t in ts]
        b.polygon(left+light[::-1],scale(col,1.18))
        b.polygon(dark+right[::-1],scale(col,.76))
    count=max(5,round(h/.065))
    for i in range(1,count):
        t=i/count
        cx,cy=center(t)
        radius=r(t)
        b.line([(cx-radius,cy),(cx,cy+.0007),(cx+radius,cy)],
               max(.00065,w*.10),scale(col,.72))
        if detail:
            b.line([(cx-radius,cy-.0015),(cx+radius,cy-.0015)],
                   max(.00055,w*.065),scale(col,1.30))
        if t>.37 and (i%2==0 or rng.random()<.30):
            side=rng.choice((-1,1))
            reach=rng.uniform(.048,.094)*(1-.26*t)
            if not detail:
                reach*=.7
            # Allow room for the leaves past the twig tip. Keep the seam
            # corridor clear for both ordinary and mirrored repetition.
            reach=min(reach,max(0.,(min(cx,1-cx)-.010)/1.60))
            dy=rng.uniform(-.50,.10)
            _sprig(b,rng,cx,cy,side,dy,reach,leaves,detail)
            if detail and rng.random()<.5:
                _sprig(b,rng,cx,cy,-side,-.40,reach*.72,scale(leaves,.89),detail)


def _fern(b,rng,x,y,h,c):
    for k in range(6):
        a=-math.pi+.24+k*(math.pi-.48)/5
        dx,dy=math.cos(a),math.sin(a)
        l=h*rng.uniform(.65,1.08)
        _sprig(b,rng,x,y,dx,dy,l,scale(c,rng.uniform(.90,1.15)),True)


def _rock(b,rng,x,y,w,h):
    # A low stone with a rounded, irregular crown and several moss planes.
    points=[(x-w*.52,y),(x-w*.46,y-h*.55),(x-w*.21,y-h*.90),
            (x+w*.14,y-h),(x+w*.40,y-h*.65),(x+w*.54,y-h*.15),(x+w*.37,y+.003)]
    b.polygon(points,(47,70,63))
    b.polygon([points[1],points[2],points[3],(x+w*.04,y-h*.51),
               (x-w*.28,y-h*.23)],(79,99,76))
    b.polygon([points[3],points[4],points[5],(x+w*.11,y-h*.26)],(57,78,67))
    moss=[(x-w*.41,y-h*.57),(x-w*.20,y-h*.89),(x+w*.14,y-h),
          (x+w*.32,y-h*.75),(x+w*.18,y-h*.59),(x+w*.03,y-h*.68),
          (x-w*.12,y-h*.47)]
    b.polygon(moss,(82,111,68))
    for _ in range(4):
        u=x+rng.uniform(-.22,.20)*w
        v=y-h*rng.uniform(.59,.76)
        b.line([(u-w*.045,v),(u,v-.0015),(u+w*.05,v)],.0012,(111,134,80))


def _layer(b):
    pixels=np.asarray(b.image,dtype=np.float32)
    pixels[:,:,3]/=255.
    return pixels


def _far(art):
    b=LandscapeBrush(art)
    rng=art.rand('cedar ridges')
    surface=_ground(b,.635,.034,1.1,[(85,132,119),(78,123,112),(66,113,104),(60,103,98)])
    # Differing density and height of distant conifers, not a uniform picket
    # fence. Each tree stays inside the horizontal seam corridor.
    for start,end,count,low,high in ((.035,.23,13,.10,.24),(.27,.43,9,.07,.16),
                                     (.49,.74,14,.15,.32),(.80,.96,10,.09,.22)):
        for i in range(count):
            x=start+(end-start)*(i+.5+rng.uniform(-.32,.32))/count
            h=min(rng.uniform(low,high),min(x,1-x)*3.0)
            fir(b,rng,x,surface(x)+.011,h,mix((76,128,116),(104,151,132),rng.random()*.56),False)
    # A second, darker row of trees is kept on the same depth card.
    for x,h in ((.09,.22),(.16,.18),(.32,.14),(.54,.24),(.62,.19),(.70,.26),(.89,.18)):
        fir(b,rng,x,surface(x)+.022,h,(64,108,99),True)
    return _layer(b)


def _near(art, *, bamboo=True, broadleaf=True):
    b=LandscapeBrush(art)
    rng=art.rand('bamboo woodland')
    surface=_ground(b,.688,.025,2.3,[(54,82,58),(43,69,50),(36,57,45),(26,47,41)])
    if bamboo:
        # Thin distant bamboo behind the larger green culms and broadleaf trees.
        for lo,hi,count in ((.055,.20,9),(.32,.47,8),(.58,.73,9),(.83,.94,5)):
            for i in range(count):
                x=lo+(hi-lo)*(i+.5+rng.uniform(-.30,.30))/count
                h=rng.uniform(.37,.60)
                _culm(b,rng,x,surface(x)+.004,h,rng.uniform(.0037,.0065),
                      rng.uniform(-.018,.018),(67,112,87),(73,118,87),False)
    if broadleaf:
        # A denser broadleaf canopy when the bamboo layer is absent.
        trees = ((.25,.42,.018),(.76,.43,.021),(.52,.26,.011)) if bamboo else (
            (.20,.43,.021),(.30,.36,.015),(.41,.44,.024),(.52,.28,.013),
            (.66,.42,.019),(.75,.33,.016),(.80,.35,.017))
        for x,h,w in trees:
            oak(b,rng,x,surface(x)+.006,h,w,(62,74,54),(50,86,58),detail=1)
    if bamboo:
        for center,width,count,low,high in ((.13,.092,6,.52,.72),(.40,.095,7,.43,.72),
                                            (.65,.10,6,.46,.76),(.88,.064,4,.35,.53)):
            for i in range(count):
                x=center+width*((i+.5)/count-.5)+rng.uniform(-.004,.004)
                foot=surface(x)+rng.uniform(.010,.028)
                h=rng.uniform(low,high)
                lean=rng.uniform(-.028,.028)
                _culm(b,rng,x,foot,h,rng.uniform(.008,.013),lean,
                      mix((56,87,49),(91,133,73),rng.random()*.67),
                      mix((37,76,48),(77,116,64),rng.random()*.70),True)
    # Clusters of low plants and stones follow the same ground profile as
    # their roots. The gaps remain quiet rather than evenly filled.
    for lo,hi,count in ((.04,.23,8),(.31,.45,5),(.54,.78,9),(.85,.95,4)):
        for i in range(count):
            x=lo+(hi-lo)*(i+.5+rng.uniform(-.2,.2))/count
            y=surface(x)+rng.uniform(.008,.028)
            if i%3==0:
                _rock(b,rng,x,y,rng.uniform(.025,.055),rng.uniform(.012,.025))
            else:
                _fern(b,rng,x,y,rng.uniform(.019,.037),(56,99,58))
    return _layer(b)


def foreground(art, *, bamboo=True):
    """A few opaque leaf tips and fern crowns at the edges of the view."""
    b=LandscapeBrush(art)
    rng=art.rand('close leaves')
    if bamboo:
        for x,y,side,reach in ((.14,.343,1,.067),(.47,.329,-1,.092),(.79,.34,1,.083)):
            root=(x-side*.035,.18)
            b.line([root,(x-side*.014,.29),(x,y)],.0045,(18,41,38))
            _sprig(b,rng,x,y,side,.35,reach,(23,51,41),True)
    for x,y,h in ((.10,.665,.046),(.29,.692,.054),(.61,.665,.051),(.86,.680,.044)):
        _fern(b,rng,x,y,h,(21,45,35))
        # Keep the stem connected to the unseen lower portion of this card.
        b.line([(x,y),(x-.009,.80),(x-.008,1.)],.003,(21,45,35))
    return _layer(b)


def forest(layer_key, art):
    if layer_key=='sky':
        return _sky(art)
    elif layer_key=='far_backplate':
        return _far(art)
    elif layer_key=='near_background':
        return _near(art)
    elif layer_key=='foreground_atmosphere':
        return art.blank()
    else:
        raise ValueError(f'Unknown forest layer: {layer_key}')


def bamboo_near(art):
    return _near(art, broadleaf=False)


def broadleaf_near(art):
    return _near(art, bamboo=False)


def fern_foreground(art):
    return foreground(art, bamboo=False)
