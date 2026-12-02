"""Independent woodland cards: temperate forest and prehistoric vegetation.

Reuse the established landscape brush, limbs, leaves and periodic terrain.
Each plant is rooted on its own card; no canopy, branch or ground reflection
is split across different scrolling planes. No fauna or shrine landmarks are
baked into these repeatable layers.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, _limb, _leaf_mass, fir
from .forest_grove import _ground, _layer, _leaf, _rock, _profile


def _air(art, stops, ranges, haze):
    """Periodic soft atmosphere, with a subdued horizon behind the trees."""
    layer = art.opaque(art.ramp(stops))
    x = art.u[:1]
    envelope = np.sin(math.pi*x)**2
    cloud = art.noise('low cloud bands', cells=4., octaves=4, stretch=3.2)
    art.tint(layer, smoothstep(.40,.76,cloud)*envelope*
             np.exp(-((art.v-.36)/.16)**2), haze, .26)
    for base, amp, phase, col in ranges:
        depth = art.v-_profile(x,base,amp,phase)
        mask = smoothstep(-.002,.004,depth)
        art.tint(layer,mask,col,1.)
        art.tint(layer,mask*np.exp(-((depth-.037)/.035)**2),haze,.20)
    return layer


def forest_overcast(art):
    return _air(art, [(0.,(42,66,77)),(.32,(111,147,151)),(.56,(187,202,183)),
                      (.77,(102,147,130)),(1.,(58,101,91))],
                [(.53,.065,.9,(145,172,159)),(.59,.045,2.1,(115,155,141)),
                 (.64,.055,4.2,(85,130,119))],(188,204,189))


def primeval_ash_sky(art):
    # Broad eroded volcanic ridges rather than a single repeating volcano.
    return _air(art, [(0.,(55,88,103)),(.28,(126,148,145)),(.49,(211,176,124)),
                      (.61,(240,204,150)),(.77,(125,147,115)),(1.,(70,109,94))],
                [(.52,.109,1.5,(149,143,122)),(.59,.063,3.6,(114,137,111)),
                 (.645,.044,5.2,(91,126,100))],(226,198,153))


def _blade(b, x, y, angle, length, width, colour):
    _leaf(b,x,y,angle,length,width,colour,scale(colour,1.14))


def _pinnate(b, rng, root, angle, length, width, colour, droop, pairs):
    """A tapered, curved rachis with individually attached leaflets.

    A tree fern has broad, divided fronds; a cycad uses the same geometry
    with narrow, rigid leaflets and less sag. Width is the leaflet length.
    """
    dx,dy=math.cos(angle),math.sin(angle)
    def at(t):
        return (root[0]+length*dx*t,root[1]+length*(dy*t+droop*t*t))
    stem=[at(i/24) for i in range(25)]
    b.line(stem,max(.00065,length*.023),scale(colour,.79))
    for i in range(1,pairs+1):
        t=(i-.35)/(pairs+.5)
        x,y=at(t)
        tangent=math.atan2(dy+2*droop*t,dx)
        spread=width*(.35+.65*math.sin(math.pi*t)**.65)*(1-.48*t)
        for side in (-1,1):
            a=tangent+side*rng.uniform(.75,1.16)
            c=scale(colour,rng.uniform(.85,1.13))
            _blade(b,x,y,a,spread*rng.uniform(.9,1.1),spread*.145,c)
    _blade(b,*at(.91),math.atan2(dy+2*droop,dx),length*.13,width*.085,colour)


def _crown(b,rng,x,y,radius,col,*,cycad=False):
    # Fan out from a common growth point. The outer fronds bend down and
    # the young central fronds are shorter and more upright.
    for i in range(9):
        angle=-math.pi+.15+i*(math.pi-.30)/8+rng.uniform(-.12,.12)
        length=radius*rng.uniform(.78,1.08)*(1-.22*math.sin(math.pi*i/8))
        _pinnate(b,rng,(x,y),angle,length,radius*(.16 if cycad else .25),
                 scale(col,rng.uniform(.86,1.13)),.13 if cycad else .44,
                 13 if cycad else 11)
    for a in (-1.91,-1.30):
        _pinnate(b,rng,(x,y),a,radius*.49,radius*.13,scale(col,1.15),.17,8)


def _tree_fern(b,rng,x,foot,h,radius,bark,green,*,cycad=False,detail=True):
    trunk=h*(.62 if cycad else .86)
    lean=rng.uniform(-.10,.10)*trunk
    w=radius*(.24 if cycad else .092)
    nodes=[(x,foot,w*1.15),(x+lean*.20,foot-trunk*.28,w),
           (x+lean*.60,foot-trunk*.72,w*.81),(x+lean,foot-trunk,w*.69)]
    _limb(b,nodes,bark,scale(bark,1.22),scale(bark,.73))
    if detail:
        # Leaf-base scars wrap the trunk in offset rows.
        for k in range(1,max(5,round(trunk/.014))):
            t=k/max(5,round(trunk/.014))
            cx=x+lean*t;cy=foot-trunk*t;r=w*(1.04-.33*t)
            b.line([(cx-r*.83,cy-r*.30),(cx-r*.22,cy+r*.11),
                    (cx+r*.36,cy-r*.12),(cx+r*.81,cy-r*.43)],
                   max(.00065,w*.16),scale(bark,.73))
    _crown(b,rng,x+lean,foot-trunk,radius,green,cycad=cycad)


def _araucaria(b,rng,x,foot,h,bark,green,detail=True):
    """Straight trunk and whorled, upturned branches with tufted tips."""
    lean=rng.uniform(-.035,.035)*h
    w=h*.023
    nodes=[(x,foot,w*1.4),(x+lean*.30,foot-h*.4,w*.8),
           (x+lean,foot-h,w*.13)]
    _limb(b,nodes,bark,scale(bark,1.17),scale(bark,.77))
    for i in range(7):
        t=.27+.102*i;y=foot-h*t;cx=x+lean*t
        for side in (-1,1):
            reach=h*(.24-.16*t)*rng.uniform(.75,1.18)
            ex=cx+side*reach;ey=y-h*rng.uniform(.035,.083)
            _limb(b,[(cx,y,w*.54),(cx+side*reach*.52,y+h*.012,w*.29),
                     (ex,ey,w*.075)],bark,scale(bark,1.15),scale(bark,.78))
            for j in range(3):
                q=(j+1)/3.;px=cx+side*reach*q;py=y+(ey-y)*q*q
                c=scale(green,rng.uniform(.82,1.17))
                _leaf_mass(b,rng,px,py-h*.012,h*.052,h*.029,c,scale(c,1.17),scale(c,.80),int(detail))
    _leaf_mass(b,rng,x+lean,foot-h,h*.056,h*.072,green,scale(green,1.17),scale(green,.8),int(detail))


def _flowering_tree(b,rng,x,foot,h,bark,pink):
    """A branching flowering tree; individual blossoms sit on crown lobes."""
    w=h*.048;lean=rng.uniform(-.12,.12)*h
    trunk=[(x,foot,w*1.25),(x+lean*.2,foot-h*.20,w*.75),
           (x+lean*.55,foot-h*.52,w*.43),(x+lean,foot-h*.85,w*.12)]
    lit=scale(bark,1.23);dark=scale(bark,.70)
    _limb(b,trunk,bark,lit,dark)
    for side in (-1,1):
        b.polygon([(x+side*w*.26,foot-h*.14),(x+side*w*2.3,foot+.002),
                   (x+side*w*.18,foot+.006)],bark if side<0 else dark)
    crowns=[]
    for i in range(5):
        side=(-1,1)[i%2];t=.36+.11*i
        bx=x+lean*t;by=foot-h*t
        reach=h*rng.uniform(.14,.25);lift=h*rng.uniform(.16,.26)
        tip=(bx+side*reach,by-lift)
        _limb(b,[(bx,by,w*.45),(bx+side*reach*.46,by-lift*.31,w*.23),
                 (*tip,w*.055)],bark,lit,dark)
        crowns.append((*tip,h*rng.uniform(.105,.15),h*rng.uniform(.068,.094)))
        fork=(tip[0]+side*h*.035,tip[1]-h*.065)
        _limb(b,[(bx+side*reach*.62,by-lift*.48,w*.16),(*fork,w*.04)],bark,lit,dark)
        crowns.append((*fork,h*.080,h*.060))
    crowns.append((x+lean,foot-h*.89,h*.13,h*.09))
    for cx,cy,rx,ry in sorted(crowns,key=lambda a:-a[1]):
        c=scale(pink,rng.uniform(.84,1.06));light=mix(c,(243,215,187),.39)
        _leaf_mass(b,rng,cx,cy,rx,ry,c,light,scale(c,.78),1)
        # Small five-petaled clusters in the upper faces, not free-floating
        # petals or a baked particle effect.
        for _ in range(12):
            a=rng.uniform(0,math.tau);r=rng.uniform(0,.67)
            px=cx+math.cos(a)*rx*r;py=cy+math.sin(a)*ry*r
            pr=h*rng.uniform(.006,.012);cc=mix(c,light,rng.uniform(.45,.9))
            for k in range(5):
                theta=k*math.tau/5
                b.ellipse(px+math.cos(theta)*pr*.72,py+math.sin(theta)*pr*.72,pr*.58,pr*.49,cc)
            b.ellipse(px,py,pr*.36,pr*.36,scale(c,.77))


def _forest_floor(b,rng,surface,colour):
    for x in (.075,.12,.24,.36,.43,.57,.68,.78,.91):
        y=surface(x)+rng.uniform(.006,.022)
        if rng.random()<.38:
            _rock(b,rng,x,y,rng.uniform(.026,.043),rng.uniform(.012,.023))
        for a in (-2.56,-1.65,-.54):
            _pinnate(b,rng,(x,y),a,rng.uniform(.016,.036),.0055,colour,.22,5)


def forest_flowering_grove(art):
    b=LandscapeBrush(art);rng=art.rand('flowering grove')
    surface=_ground(b,.667,.022,1.3,[(67,92,64),(53,78,56),(40,65,48),(30,53,46)])
    for x,h,c in ((.15,.37,(152,109,108)),(.30,.46,(184,130,127)),
                  (.46,.29,(169,126,119)),(.68,.45,(181,139,130)),(.85,.34,(164,111,111))):
        _flowering_tree(b,rng,x,surface(x)+.012,h,(85,72,59),c)
    _forest_floor(b,rng,surface,(68,104,62))
    return _layer(b)


def _cedar(b,rng,x,foot,h,bark,green):
    """Needled boughs with irregular drooping tips, rooted on a visible trunk."""
    lean=rng.uniform(-.055,.055)*h;w=h*.022
    _limb(b,[(x,foot,w*1.3),(x+lean*.45,foot-h*.48,w*.70),
             (x+lean,foot-h,w*.08)],bark,scale(bark,1.13),scale(bark,.78))
    # The shape tapers toward the top, but branches do not occupy identical
    # horizontal rows. Sub-branches form finer, ragged foliage silhouettes.
    for side in (-1,1):
        for i in range(8):
            t=.22+i*.091+rng.uniform(-.029,.029)
            y=foot-h*t;cx=x+lean*t
            reach=h*(.24*(1-t)+.020)*rng.uniform(.75,1.15)
            droop=h*rng.uniform(.028,.065)*(1-t*.48)
            def at(q):
                return (cx+side*reach*q,y+droop*q*q-h*.017*math.sin(math.pi*q))
            branch=[at(q/8) for q in range(9)]
            b.line(branch,max(.001,w*.48*(1-t*.65)),scale(bark,.84))
            for j in range(5):
                q=(j+.75)/5.4;px,py=at(q)
                L=reach*(.53-.27*q)*rng.uniform(.85,1.15)
                angle=rng.uniform(.28,.67)
                for sgn in (-1,1):
                    dx=side*math.cos(angle);dy=sgn*math.sin(angle)
                    end=(px+dx*L,py+dy*L+L*.15)
                    c=scale(green,rng.uniform(.83,1.14)*(1.03 if sgn<0 else .95))
                    # A single needled twig is a tapered group of narrow
                    # fans, with some exposed gaps between adjacent fans.
                    nx,ny=-dy,dx
                    outline=[(px,py)]
                    for z in range(1,7):
                        f=z/7;thick=L*.20*math.sin(math.pi*f)
                        outline.append((px+dx*L*f+nx*thick,py+dy*L*f+ny*thick))
                        outline.append((px+dx*L*(f+.055)+nx*thick*.45,py+dy*L*(f+.055)+ny*thick*.45))
                    outline.append(end)
                    for z in range(6,0,-1):
                        f=z/7;thick=L*.20*math.sin(math.pi*f)
                        outline.append((px+dx*L*f-nx*thick,py+dy*L*f-ny*thick))
                        outline.append((px+dx*L*(f-.055)-nx*thick*.45,py+dy*L*(f-.055)-ny*thick*.45))
                    b.polygon(outline,c)
                    b.line([(px,py),end],max(.00065,L*.055),scale(c,1.09))
            # Broader foliage immediately around the inner section of a bough.
            mid=at(.49);tip=at(.93);col=scale(green,rng.uniform(.87,1.10))
            b.polygon([(cx,y-h*.044),(mid[0],mid[1]-h*.037),tip,
                       (mid[0],mid[1]+h*.038),(cx,y+h*.025)],col)
    _blade(b,x+lean,foot-h*.91,-math.pi/2,h*.105,h*.029,green)


def forest_conifer_stands(art):
    b=LandscapeBrush(art);rng=art.rand('cedar and fir stands')
    surface=_ground(b,.676,.027,3.4,[(57,85,68),(46,72,55),(34,61,48),(27,51,42)])
    for lo,hi,count in ((.13,.28,4),(.38,.52,3),(.73,.88,4)):
        for i in range(count):
            x=lo+(hi-lo)*(i+.5+rng.uniform(-.28,.28))/count
            h=min(rng.uniform(.29,.49),min(x,1-x)*2.4)
            fir(b,rng,x,surface(x)+.005,h,(70,116,94),False)
    for x,h in ((.18,.43),(.32,.33),(.46,.49),(.71,.28),(.81,.44)):
        _cedar(b,rng,x,surface(x)+.015,h,(63,79,58),(42,78,57))
    _forest_floor(b,rng,surface,(56,91,61))
    return _layer(b)


def primeval_distant_woodland(art):
    b=LandscapeBrush(art);rng=art.rand('ancient green ridges')
    surface=_ground(b,.627,.031,3.1,[(94,131,101),(83,122,92),(70,111,85),(62,100,77)])
    for lo,hi,count in ((.09,.30,7),(.34,.57,6),(.69,.91,7)):
        for i in range(count):
            x=lo+(hi-lo)*(i+.5+rng.uniform(-.24,.24))/count
            h=rng.uniform(.105,.25)
            if i%3==0:
                _araucaria(b,rng,x,surface(x)+.006,h,(95,123,96),(88,129,99),False)
            else:
                _tree_fern(b,rng,x,surface(x)+.012,h*.66,h*.29,(93,124,96),(102,142,104),detail=False)
    return _layer(b)


def _primeval_ground(b,phase):
    return _ground(b,.686,.025,phase,[(79,101,55),(65,86,47),(48,69,40),(36,56,34)])


def primeval_tree_ferns(art):
    b=LandscapeBrush(art);rng=art.rand('giant fern glades');surface=_primeval_ground(b,1.9)
    for x,h,r in ((.13,.24,.105),(.24,.35,.132),(.39,.21,.108),(.62,.39,.139),(.78,.28,.125),(.88,.18,.087)):
        _tree_fern(b,rng,x,surface(x)+.014,h,r,(105,91,59),(66,112,59))
    for x in (.10,.18,.32,.39,.57,.70,.84,.92):
        y=surface(x)+.018
        _crown(b,rng,x,y,rng.uniform(.032,.064),(76,111,53),cycad=True)
        if x in (.18,.57,.84):
            _rock(b,rng,x+.023,y+.012,.044,.022)
    return _layer(b)


def primeval_cycad_groves(art):
    b=LandscapeBrush(art);rng=art.rand('cycad plains');surface=_primeval_ground(b,4.0)
    for x,h,r in ((.12,.075,.079),(.23,.13,.115),(.37,.085,.099),(.59,.12,.125),(.73,.055,.074),(.87,.095,.09)):
        _tree_fern(b,rng,x,surface(x)+.012,h,r,(110,87,53),(86,119,56),cycad=True)
    for x in (.083,.30,.44,.52,.79,.92):
        y=surface(x)+.018;_rock(b,rng,x,y,.053,.020)
        _crown(b,rng,x,y,.031,(80,111,55),cycad=True)
    return _layer(b)


def primeval_araucaria_woods(art):
    b=LandscapeBrush(art);rng=art.rand('whorled ancient woodland');surface=_primeval_ground(b,2.9)
    for x,h in ((.16,.44),(.31,.32),(.43,.57),(.64,.38),(.81,.47)):
        _araucaria(b,rng,x,surface(x)+.006,h,(84,79,50),(49,88,54))
    for x,h,r in ((.21,.09,.059),(.37,.07,.046),(.55,.14,.078),(.76,.08,.060),(.91,.07,.05)):
        _tree_fern(b,rng,x,surface(x)+.016,h,r,(89,77,48),(77,113,53),cycad=True)
    return _layer(b)


def _fern_edge(art,green,wide):
    b=LandscapeBrush(art);rng=art.rand('foreground fern fans')
    # Keep the central play band clear at all supported camera heights.
    for x,y,h in ((.12,.665,.043),(.35,.687,.047),(.63,.669,.048),(.88,.683,.040)):
        b.line([(x,y),(x-.007,.82),(x-.006,1.)],.003,scale(green,.84))
        for i,a in enumerate((-2.81,-2.27,-1.62,-.91,-.28)):
            _pinnate(b,rng,(x,y),a,h*rng.uniform(.8,1.05),h*wide,
                     scale(green,rng.uniform(.85,1.13)),.32,8)
    return _layer(b)


def forest_mossy_ferns(art):
    return _fern_edge(art,(30,57,41),.25)


def primeval_fern_edge(art):
    return _fern_edge(art,(37,58,29),.32)
