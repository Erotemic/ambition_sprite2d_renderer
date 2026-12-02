"""Repeatable outdoor scenery for the Fantasy dimension.

Use the existing Fantasy tree, masonry and mountain painters. Keep the
village roofs, vegetation, rock and the ground that supports them on the same
card. The gate, mill and other landmarks are separate placed props.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, _leaf_mass, fir, oak
from .fantasy_uplands import _stone_wall
from .forest_grove import _layer, _leaf, _profile
from .mountain_pass import _massif
from .parts import cumulus

AIR = (220, 230, 219)


def _rolling(x,base,amp,phase):
    envelope=np.sin(math.pi*x)**2
    return base+amp*envelope*(.66*np.cos(math.tau*1.45*x+phase)
                              +.25*np.sin(math.tau*3*x-phase)
                              +.09*np.cos(math.tau*5*x+phase))


def _ground(brush, base, amp, phase, colours, *, rolling=False):
    """Keep a flat shoulder on both ends of the periodic ground contour."""
    def surface(x):
        profile = _rolling if rolling else _profile
        return profile(np.clip((x-.025)/.95,0.,1.),base,amp,phase)
    xs=np.linspace(0.,1.,401)
    top=list(zip(xs,surface(xs)))
    brush.polygon(top+[(1.,1.),(0.,1.)],colours[0])
    for depth,col in zip((.014,.041,.10),colours[1:]):
        brush.polygon([(x,y+depth) for x,y in top]+[(1.,1.),(0.,1.)],col)
    return surface


def hobford_fair_sky(art):
    """Fair-weather sky with low ridges and no repeated celestial disc."""
    layer = art.opaque(art.ramp([(0., (103, 159, 210)), (.35, (148, 191, 223)),
                                 (.59, (220, 231, 224)), (1., (150, 183, 166))]))
    x = art.u[:1]
    envelope = np.sin(math.pi*x)**2
    cloud = art.noise('high cloud banks', cells=5., octaves=4, stretch=2.8)
    mask = smoothstep(.49, .68, cloud)*envelope*np.exp(-((art.v-.34)/.14)**2)
    art.tint(layer, mask, (248, 247, 234), .84)
    clouds=cumulus(art,"fair weather clouds",.35,.068,5.,.32,(245,246,236),(190,209,221))
    clouds[:,:,3]*=smoothstep(.025,.10,art.u)*smoothstep(.975,.90,art.u)
    layer=art.over(layer,clouds)
    for base, amp, phase, color in ((.557,.060,1.1,(173,194,182)),
                                    (.617,.049,3.6,(141,174,155)),
                                    (.690,.043,5.1,(122,159,133))):
        d = art.v-_rolling(x,base,amp,phase)
        art.tint(layer,smoothstep(-.002,.003,d),color,1.)
    return layer


def _meadow(art, *, settlement):
    b = LandscapeBrush(art)
    rng = art.rand('folded fields')
    surface = _ground(b,.598,.052,1.4,[(132,166,109),(128,161,104),
                                      (122,154,97),(116,148,91)],rolling=True)
    # The long field edges follow the slopes. Leave gaps between the bands.
    for start,end,depth in ((.04,.30,.011),(.12,.46,.064),(.36,.62,.027),
                            (.56,.80,.079),(.71,.96,.017),(.03,.25,.132),
                            (.28,.57,.125),(.62,.94,.148)):
        xs=np.linspace(start,end,29)
        # The boundary changes elevation across a field, instead of copying
        # every hill contour into a parallel ribbon.
        slope=rng.uniform(-.025,.025)
        crest=[(x,surface(x)+depth+slope*i/28+.004*math.sin(math.pi*i/28)) for i,x in enumerate(xs)]
        width=rng.uniform(.028,.060)
        edge=[(x,y+width*(.67+.33*math.sin(math.pi*i/28))+.004*i/28)
              for i,(x,y) in enumerate(crest)]
        c=rng.choice([(154,175,114),(159,174,111),(143,167,106),(170,177,117)])
        b.polygon(crest+edge[::-1],c)
        b.line(crest,.0016,mix(c,(91,128,77),.44))
        if depth>.04:
            for j in range(1,4):
                t=j/4
                b.line([(x,y+(ey-y)*t) for (x,y),(_,ey) in zip(crest,edge)],.0009,scale(c,.92))
    # Small trees group along boundaries, not along the entire horizon.
    for start,end,count in ((.08,.20,5),(.39,.50,4),(.72,.89,8)):
        for i in range(count):
            x=start+(end-start)*(i+.5+rng.uniform(-.28,.28))/count
            h=rng.uniform(.029,.070)
            oak(b,rng,x,surface(x)+rng.uniform(.009,.025),h,h*.047,
                (129,138,108),(105,144,93),detail=0)
    if settlement:
        # Several clusters of ordinary houses, with different roof profiles.
        # Each foundation and roof stays on the pasture card.
        for start,count in ((.12,3),(.42,5),(.76,3)):
            x=start
            for i in range(count):
                w=rng.uniform(.018,.033)
                y=surface(x)+rng.uniform(.048,.073)
                h=w*rng.uniform(.56,.83)
                _house(b,rng,x,y,w,h)
                x+=w+rng.uniform(.005,.013)
    return _layer(b)


def _house(b,rng,x,y,w,h):
    """Small orthographic timber or stone cottage with pitched roof."""
    wall=rng.choice([(198,194,160),(209,199,166),(182,180,150)])
    roof=rng.choice([(147,114,81),(148,94,77),(136,105,83)])
    eave=y-h
    b.polygon([(x,y),(x,eave),(x+w,eave),(x+w,y)],wall)
    b.polygon([(x-.003,eave),(x+w*.51,eave-w*.48),(x+w+.003,eave)],roof)
    b.line([(x-.003,eave),(x+w+.003,eave)],.0017,scale(roof,.73))
    b.line([(x-.002,eave),(x+w*.51,eave-w*.48)],.0013,mix(roof,AIR,.30))
    for t in (.19,.76):
        wx=x+w*t
        b.polygon([(wx-w*.07,eave+h*.24),(wx+w*.07,eave+h*.24),
                   (wx+w*.07,eave+h*.48),(wx-w*.07,eave+h*.48)],(119,133,116))
    if rng.random()<.65:
        b.line([(x+w*.12,y),(x+w*.12,eave),(x+w*.88,eave),(x+w*.88,y)],.0014,(137,126,100))
        b.line([(x+w*.14,y-h*.30),(x+w*.86,eave)],.0012,(150,135,108))
    b.polygon([(x+w*.39,y),(x+w*.39,y-h*.44),(x+w*.59,y-h*.44),(x+w*.59,y)],(134,128,102))


def hobford_rolling_meadows(art):
    return _meadow(art,settlement=False)


def hobford_hamlet_roofs(art):
    return _meadow(art,settlement=True)


def _bank(art, *, woods):
    b=LandscapeBrush(art)
    rng=art.rand('hedge and woodland edge')
    surface=_ground(b,.655,.026,2.4,[(105,139,77),(98,132,72),
                                    (87,120,66),(78,111,62)],rolling=True)
    if woods:
        for x,h in ((.14,.27),(.29,.41),(.49,.23),(.70,.44),(.86,.30)):
            oak(b,rng,x,surface(x)+.012,h,h*.055,(107,92,70),
                rng.choice([(75,116,62),(86,125,68),(92,129,71)]))
        # Low shrubs partly obscure the roots. Do not make a solid canopy.
        groups=((.05,.23),(.39,.49),(.66,.81),(.85,.94))
    else:
        # Two short drystone boundaries, with irregular openings.
        line=np.array([surface(x)+.006 for x in np.linspace(0.,1.,art.n)])
        for lo,hi in ((.055,.34),(.53,.74),(.82,.94)):
            _stone_wall(b,rng,line,lo,hi,rng.uniform(.027,.039),(143,145,119))
        for x,h in ((.20,.19),(.80,.23)):
            oak(b,rng,x,surface(x)+.01,h,h*.052,(111,96,71),(89,121,61))
        groups=((.05,.15),(.33,.51),(.69,.81),(.89,.95))
    for lo,hi in groups:
        count=max(2,round((hi-lo)*44))
        for j in range(count):
            x=lo+(hi-lo)*(j+.5)/count
            h=rng.uniform(.014,.030)
            _leaf_mass(b,rng,x,surface(x)-h*.12,h*.72,h*.44,
                       (81,117,60),(118,148,77),(63,100,57),0)
    for _ in range(76):
        x=rng.uniform(.035,.965); y=surface(x)+rng.uniform(.008,.059)
        h=rng.uniform(.006,.019)
        _leaf(b,x,y,-1.83,h,h*.12,rng.choice([(119,147,81),(80,112,60),(140,155,87)]))
    return _layer(b)


def hobford_hedgerows(art):
    return _bank(art,woods=False)


def hobford_oak_edge(art):
    return _bank(art,woods=True)


def hobford_wildflower_edge(art):
    """Sparse grass, flower heads and leaves on the near foreground card."""
    b=LandscapeBrush(art);rng=art.rand('wildflower clusters')
    for cx,y,count in ((.10,.639,11),(.31,.654,7),(.62,.644,12),(.89,.651,9)):
        for j in range(count):
            x=cx+rng.uniform(-.028,.028);h=rng.uniform(.019,.047)
            root=y+rng.uniform(.014,.033);tip=root-h
            lean=rng.uniform(-.010,.010)
            green=rng.choice([(47,79,41),(63,94,45),(76,103,48)])
            b.line([(x,1.02),(x,root),(x+lean*.4,root-h*.52),(x+lean,tip)],.00135,green)
            for side in (-1,1):
                _leaf(b,x+lean*.2,root-h*.29,-1.57+side*.90,h*.46,h*.075,green,scale(green,1.16))
            if j%3==0:
                col=rng.choice([(207,191,112),(212,205,177),(176,154,185)])
                for k in range(5):
                    a=k*math.tau/5
                    b.ellipse(x+lean+math.cos(a)*.0029,tip+math.sin(a)*.0025,.0022,.0019,col)
                b.ellipse(x+lean,tip,.0016,.0015,(156,126,65))
    return _layer(b)


def mountain_pass_snow_ridges(art):
    """A continuous range of eroded mountains with snow in upper gullies."""
    b=LandscapeBrush(art);rng=art.rand('high folded peaks')
    _ground(b,.570,.058,3.0,[(160,181,191),(152,174,184),
                              (146,168,180),(143,164,176)])
    # Massifs are interior to the repeating boundary. Low shoulders remain
    # continuous at each seam; only the peaks vary.
    _massif(b,rng,[(.035,.60),(.09,.49),(.15,.437),(.20,.386),(.23,.39),
                    (.27,.35),(.32,.40),(.36,.44),(.42,.57)],.08,
            (131,159,177),(216,228,231))
    _massif(b,rng,[(.28,.62),(.36,.50),(.40,.45),(.45,.39),(.49,.34),
                    (.52,.365),(.57,.302),(.605,.34),(.65,.405),(.71,.57)],.26,
            (113,145,166),(218,231,234))
    _massif(b,rng,[(.63,.63),(.69,.48),(.75,.43),(.81,.375),(.85,.42),
                    (.90,.45),(.958,.59)],.46,(137,162,178),None)
    return _layer(b)


def _alpine(art, *, wooded):
    b=LandscapeBrush(art);rng=art.rand('alpine shoulders')
    surface=_ground(b,.674 if wooded else .650,.073,4.1,
                    [(115,145,137),(103,133,124),(91,119,111),(78,106,99)])
    for x,w,h in ((.13,.070,.071),(.36,.092,.105),(.61,.104,.082),(.84,.063,.065)):
        y=surface(x)+.032
        # Jointed rock ledges with irregular, inclined beds.
        crest=[(x-w,y-.015),(x-w*.67,y-h*.56),(x-w*.24,y-h),
               (x+w*.20,y-h*.89),(x+w*.54,y-h*.69),(x+w,y-.01)]
        toe=[(x+w*.88,y+h*.35),(x+w*.22,y+h*.47),(x-w*.6,y+h*.31),(x-w,y)]
        c=(125,145,142)
        b.polygon(crest+toe,c)
        b.polygon([crest[2],crest[3],crest[4],toe[0],toe[1]],(104,126,128))
        for t in (.18,.40,.67):
            pts=[(u,v+(y+h*.15-v)*t+.003*math.sin(i*2.1)) for i,(u,v) in enumerate(crest)]
            b.line(pts,.0024,(97,121,121))
            b.line([(u,v-.002) for u,v in pts],.0012,(151,168,157))
        for i in (1,3,4):
            u,v=crest[i];b.line([(u,v),(u-.007,v+h*.25),(u+.008,y+h*.17)],.0017,(89,115,117))
    if wooded:
        for lo,hi,count in ((.045,.25,13),(.34,.47,8),(.56,.74,14),(.80,.95,8)):
            for i in range(count):
                x=lo+(hi-lo)*(i+.5+rng.uniform(-.32,.32))/count
                h=rng.uniform(.055,.19)
                fir(b,rng,x,surface(x)+rng.uniform(.016,.044),h,
                    rng.choice([(75,113,109),(83,122,112),(98,135,120)]))
    else:
        # Low heather beds and grass between the exposed rock ribs.
        for lo,hi in ((.04,.19),(.23,.34),(.46,.63),(.75,.95)):
            for i in range(8):
                x=rng.uniform(lo,hi);h=rng.uniform(.008,.021)
                y=surface(x)+rng.uniform(.006,.056)
                _leaf_mass(b,rng,x,y,h*.88,h*.44,(103,130,96),(153,152,121),(82,112,92),0)
    return _layer(b)


def mountain_pass_fir_shoulders(art):
    return _alpine(art,wooded=True)


def mountain_pass_rocky_heath(art):
    return _alpine(art,wooded=False)
