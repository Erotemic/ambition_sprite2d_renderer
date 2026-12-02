"""Reusable PVN scenery: sea, harbor and mountain village.

The original port, headland and village painters remain intact. Landmark
cards are for non-repeating rooms; the other cards can be tiled. Buildings,
ships and their attached details share a depth plane. Scenery is not collision
geometry, interactive architecture or a source of moving ships.
"""
from __future__ import annotations

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .forest_grove import _profile
from .ninja_village import VILLAGE, _pagoda, _minka
from .fantasy_landscape import LandscapeBrush, fir, oak
from .pirate_port import PORT, _ship, _house
from .parts import HORIZON, cumulus, cloud_mask, pine

P = PORT
V = VILLAGE


def _finish(art, canvas, tag):
    layer = canvas.layer()
    art.grain(layer, tag, 1.15)
    return layer


def _surface(base, amp, phase):
    # Identical height and slope at both wrap boundaries.
    def f(x):
        return _profile(np.clip((x-.035)/.93, 0., 1.), base, amp, phase)
    return f


def _ground(c, surface, colors):
    xs = np.linspace(0, 1, 257)
    for d, color in zip((0., .018, .065, .13), colors):
        c.poly(list(zip(xs, surface(xs)+d))+[(1,1),(0,1)], color)


def pirate_evening_sea(art):
    """Sea and heap clouds, without a baked lighthouse or ship."""
    layer = art.opaque(art.ramp([(0,P['top']),(.29,P['mid']),
        (.53,mix(P['mid'],P['warm'],.60)),(.599,P['warm']),
        (.600,mix(P['sea'],P['warm'],.32)),(.73,P['sea']),(1,P['deep'])]))
    edge = smoothstep(.025,.13,art.u)*smoothstep(.975,.87,art.u)
    clouds = cumulus(art,'harbor clouds',.36,.115,3.6,.43,P['cloud'],P['cloud_shade'])
    clouds[:,:,3] *= edge*(art.v < HORIZON-.035)*.90
    layer = art.over(layer, clouds)
    below = smoothstep(.60,.604,art.v)
    depth = np.clip((art.v-.60)/.40,0,1)
    ripple = art.noise('harbor ripples',cells=68,octaves=2,stretch=8)
    art.light(layer,below*edge*smoothstep(.58,.82,ripple)*(1-depth)*.65,P['glint'],.38)
    # Small broken wave crests, on the same plane as the distant sea.
    rng=art.rand('wave crests'); waves,pen=art.drawing()
    for _ in range(125):
        y=rng.uniform(.606,.86);x=rng.uniform(.055,.945)
        w=rng.uniform(.006,.036)*(.45+(y-.6)*2.5)
        pen.line([(x-w/2,y),(x+w/2,y)],.0009+(y-.6)*.002)
    art.light(layer,art.mask_of(waves)*edge,P['glint'],.28)
    art.grain(layer,'coastal air',1.1)
    return layer


def _rock_island(c,rng,x,w,y,h,colors):
    l=x-w/2;r=x+w/2
    pts=[(l,y),(l+w*.08,y-h*.25),(l+w*.20,y-h*.55),
         (l+w*.35,y-h*.69),(l+w*.46,y-h),
         (l+w*.67,y-h*.83),(l+w*.76,y-h*.41),
         (r-w*.05,y-h*.26),(r,y)]
    c.poly(pts,colors[0]);c.poly([(l,y),(l+w*.18,y-h*.27),
        (l+w*.38,y-h*.57),(l+w*.46,y-h),(l+w*.59,y-h*.65),
        (l+w*.50,y-h*.28),(r-w*.08,y-h*.12),(r,y)],colors[1])
    c.poly([(l+w*.35,y-h*.69),(l+w*.46,y-h),(l+w*.67,y-h*.83),
            (l+w*.76,y-h*.41),(l+w*.63,y-h*.49)],colors[2])
    for k in range(5):
        xx=l+w*(.20+.12*k); yy=y-h*rng.uniform(.08,.27)
        c.line([(xx-.02*w,yy),(xx+w*.10,yy-h*.06),(xx+w*.19,yy-h*.08)],colors[1],.0015)
    for j in range(3):
        q=w*(.75-.17*j); yy=y+.006+j*.007
        c.line([(x-q/2,yy),(x+q/2,yy)],mix(P['sea'],P['glint'],.35-.06*j),.0016)


def pirate_coastal_islands(art):
    c=SceneryCanvas(art);rng=art.rand('coast islands')
    for x,w,y,h in [(.12,.17,.59,.073),(.30,.23,.604,.12),(.60,.16,.61,.046),(.80,.27,.60,.105)]:
        _rock_island(c,rng,x,w,y,h,((114,146,145),(88,122,127),(156,161,143)))
    return _finish(art,c,'headlands')


def pirate_lighthouse_landmark(art):
    """A single Lighthouse Point silhouette, with its rock and waterline."""
    c=SceneryCanvas(art);rng=art.rand('lighthouse point')
    x=.50;foot=.505;y=.607
    _rock_island(c,rng,x,.54,y,.103,((107,137,133),(73,107,112),(146,151,129)))
    # Broad masonry foot, tapered striped shaft, gallery and glazing.
    c.rect(x-.029,foot-.007,x+.029,foot+.012,(111,114,108))
    top=foot-.125
    shaft=[(x-.024,foot),(x+.024,foot),(x+.014,top),(x-.014,top)]
    c.poly(shaft,(222,203,166))
    for a,b in ((.19,.36),(.56,.73)):
        yl=foot-.125*a;yt=foot-.125*b
        wl=.024-.010*a;wt=.024-.010*b
        c.poly([(x-wl,yl),(x+wl,yl),(x+wt,yt),(x-wt,yt)],(167,85,67))
    c.poly([(x+.011,top),(x+.014,top),(x+.024,foot),(x+.015,foot)],(142,131,119))
    c.rect(x-.024,top-.010,x+.024,top,(82,83,81))
    c.rect(x-.018,top-.035,x+.018,top-.010,(238,206,132))
    for xx in (x-.018,x,x+.018):
        c.line([(xx,top-.035),(xx,top-.009)],(92,77,66),.003)
    c.poly([(x-.026,top-.035),(x,top-.058),(x+.026,top-.035)],(123,72,62))
    c.line([(x,top-.058),(x,top-.065)],(89,82,78),.002)
    c.rect(x-.006,foot-.025,x+.006,foot,(90,82,73))
    return _finish(art,c,'lighthouse point')


def _port_houses(art,surface):
    rng=art.rand('port roofs');layer=art.blank()
    # Use the original timber/plaster house geometry with separate rows and
    # per-material masks. The terrain and the buildings remain on one card.
    c=SceneryCanvas(art)
    _ground(c,surface,[(137,148,109),(117,131,105),(100,117,109),(83,104,104)])
    layer=c.layer()
    for offset,scale in ((-.042,.86),(0,1.0)):
        masks=[art.drawing() for _ in range(5)]
        walls,roofs,timber,windows,ochre=masks
        x=.045
        while x<.91:
            w=rng.uniform(.052,.087)*scale
            if x+w>.955:break
            foot=surface(x+w/2)+offset+.012
            _house(rng.choice([walls,ochre])[1],roofs[1],timber[1],windows[1],rng,x,foot,w,rng.uniform(.067,.13)*scale)
            x+=w+rng.uniform(.004,.019)
        for (mask,_),color in zip((walls,ochre,roofs,timber,windows),((216,198,165),(198,159,106),(166,102,79),(109,90,76),(245,207,147))):
            art.put(layer,art.mask_of(mask),color)
    art.grain(layer,'terraced houses',1.2)
    return layer


def pirate_hillside_town(art):
    return _port_houses(art,_surface(.635,.043,1.8))


def pirate_quay_warehouses(art):
    c=SceneryCanvas(art);rng=art.rand('quay warehouse')
    masonry=(131,122,112); mortar=(101,101,98); timber=(103,75,57)
    c.rect(0,.652,1,1,masonry)
    for yy in np.arange(.66,.94,.033):
        c.line([(0,yy),(1,yy)],mortar,.0018)
        for xx in np.arange(.03+(.026 if round(yy*1000)%2 else 0),.98,.056):
            c.line([(xx,yy),(xx,yy+.031)],mortar,.0014)
    c.rail(.641,.015,(159,145,124),(195,175,145),(94,93,87))
    for x,w,h in [(.14,.19,.145),(.39,.22,.18),(.68,.19,.112),(.88,.115,.151)]:
        l=x-w/2;r=x+w/2;top=.642-h
        wall=rng.choice([(199,173,139),(220,199,166),(185,155,121)])
        c.rect(l,top,r,.641,timber);c.rect(l+.004,top,r-.004,.641,wall)
        roof=rng.choice([(143,83,66),(169,104,67),(128,91,74)])
        c.poly([(l-.012,top+.006),(x,top-w*.29),(r+.012,top+.006)],roof)
        for k in range(1,4):
            q=k/4; yy=top-w*.29*q
            c.line([(l+w*q*.5,yy),(r-w*q*.5,yy)],mix(roof,P['warm'],.32),.002)
        for xx in (l+.007,x,r-.007): c.rect(xx-.003,top,xx+.003,.641,timber)
        c.rect(l,top+h*.48,r,top+h*.51,timber)
        for xx in (x-w*.25,x+w*.25):
            c.rect(xx-.014,top+h*.16,xx+.014,top+h*.36,timber)
            c.rect(xx-.010,top+h*.19,xx+.010,top+h*.33,(103,128,131))
        c.rect(x-w*.19,.641-h*.39,x+w*.19,.641,timber)
        for k in range(5):
            xx=x-w*.17+k*w*.085;c.line([(xx,.641-h*.36),(xx,.641)],(151,111,77),.002)
        for xx in (x-w*.25,x+w*.25):
            c.line([(xx,top+h*.19),(xx,top+h*.33)],timber,.002)
            c.line([(xx-.010,top+h*.26),(xx+.010,top+h*.26)],timber,.002)
        c.line([(l+.005,.638),(r-.005,.638)],(124,110,96),.005)
    # A small timber cargo hoist in the gap between the warehouse bays.
    x=.535;foot=.641;top=.468
    c.rect(x-.006,top,x+.006,foot,timber)
    c.line([(x,top+.012),(x+.080,top-.034)],timber,.008)
    c.line([(x,top+.065),(x+.073,top-.030)],timber,.003)
    c.line([(x+.078,top-.033),(x+.078,top+.081)],(89,77,65),.0018)
    c.rect(x+.062,top+.081,x+.093,top+.107,(146,108,73))
    c.line([(x+.064,top+.083),(x+.091,top+.105)],timber,.002)
    return _finish(art,c,'quay and warehouses')


def pirate_moored_ships(art):
    """Two anchored vessels using the legacy hull, yard and rigging shapes."""
    c=SceneryCanvas(art);rng=art.rand('moored reflections')
    # Reflections stay attached to the same depth plane as hulls.
    for x,w,y in ((.32,.18,.635),(.68,.22,.648)):
        for k in range(14):
            yy=y+.006+k*.004;dx=w*(1-k*.038)*rng.uniform(.52,.93)
            c.line([(x-dx/2,yy),(x+dx/2,yy)],mix(P['sea'],P['hull'],.50-k*.02),.0022)
    layer=c.layer(); hull,hp=art.drawing();rig,rp=art.drawing();sails,sp=art.drawing()
    for x,w,y,face in ((.32,.18,.635,1),(.68,.22,.648,-1)):
        _ship(hp,rp,x,y,w,face,furled=True,sails=sp)
    mask=art.mask_of(hull);art.put(layer,mask,(95,72,56))
    art.put(layer,art.mask_of(rig), (93,84,74))
    art.light(layer,art.rim(mask,-.0018,.002,.3)*mask,(225,177,120),.38)
    for x,w,y in ((.32,.18,.635),(.68,.22,.648)):
        m,pen=art.drawing();pen.line([(x-w*.36,y-w*.066),(x+w*.36,y-w*.066)],w*.012)
        art.put(layer,art.mask_of(m)*mask,(169,123,78))
        # Gunwale and row of inset gunports; clipped to the actual hull.
        ports,pp=art.drawing()
        for j in range(5):
            xx=x+w*(-.28+j*.14);yy=y-w*.055
            pp.rect(xx-w*.016,yy-w*.012,xx+w*.016,yy+w*.012)
        art.put(layer,art.mask_of(ports)*mask,(57,48,45))
        trim,pp=art.drawing()
        pp.line([(x-w*.36,y-w*.10),(x+w*.36,y-w*.10)],w*.010)
        art.put(layer,art.mask_of(trim)*mask,(197,152,96))
    art.grain(layer,'moored ships',1.1);return layer


def ninja_mountain_dusk(art):
    layer=art.opaque(art.ramp([(0,V['top']),(.28,V['mid']),(.50,V['low']),(.75,mix(V['low'],V['range_near'],.65)),(1,V['range_near'])]))
    edge=smoothstep(.025,.12,art.u)*smoothstep(.975,.88,art.u)
    cloud=cloud_mask(art,'dusk streaks',.36,.08,cells=3.,cover=.41,soft=.21,stretch=6.)*edge
    art.tint(layer,cloud,mix(V['mid'],V['low'],.44),.55)
    for base,amp,phase,col in ((.555,.085,1.2,(165,146,162)),(.595,.073,3.9,(125,128,148)),(.63,.045,5.2,(90,110,126))):
        line=_surface(base,amp,phase)(art.u)
        mask=np.clip((art.v-line)*art.n+.5,0.,1.)
        art.put(layer,mask,col)
        art.tint(layer,mask*np.exp(-((art.v-base-.065)/.047)**2),V['mist'],.24)
    art.grain(layer,'village dusk',1.1);return layer


def ninja_cedar_ridges(art):
    c=SceneryCanvas(art);rng=art.rand('cedar ridge');surface=_surface(.64,.045,2.8)
    _ground(c,surface,[(79,109,112),(73,99,103),(65,89,95)])
    layer=c.layer()
    brush=LandscapeBrush(art)
    for off,scale,col in ((-.008,.80,(91,119,115)),(.018,1.,(65,90,91))):
        for x in np.arange(.065,.94,.046):
            xx=x+rng.uniform(-.012,.012);h=rng.uniform(.057,.14)*scale
            fir(brush,rng,xx,surface(xx)+off,h,col,detail=True)
    brush.composite(layer)
    art.grain(layer,'cedar ridge',1.15);return layer


def ninja_minka_roofs(art):
    c=SceneryCanvas(art);rng=art.rand('village houses');surface=_surface(.645,.022,2.3)
    _ground(c,surface,[(102,116,104),(82,99,93),(73,88,85)])
    layer=c.layer()
    for offset,scale in ((-.032,.75),(.004,1.)):
        masks=[art.drawing() for _ in range(4)]
        x=.065
        while x<.90:
            w=rng.uniform(.075,.12)*scale
            if x+w>.94: break
            _minka(*(p for _,p in masks),rng,x,surface(x+w/2)+offset,w,w*rng.uniform(.48,.66))
            x+=w+rng.uniform(.02,.04)
        for (m,_),col in zip(masks,((190,180,167),(82,87,108),(90,72,67),(246,185,110))):
            art.put(layer,art.mask_of(m),col)
    art.grain(layer,'minka roofs',1.1);return layer


def ninja_pagoda_landmark(art):
    c=SceneryCanvas(art);rng=art.rand('pagoda hill')
    # Contained rock hill so this landmark can be removed entirely.
    c.poly([(.11,.66),(.18,.61),(.29,.585),(.38,.545),(.52,.53),(.67,.565),(.79,.605),(.89,.66),(.89,.78),(.11,.78)],(86,111,106))
    c.poly([(.11,.66),(.36,.60),(.52,.55),(.71,.61),(.89,.66),(.89,.78),(.11,.78)],(69,91,92))
    layer=c.layer();trees,tp=art.drawing()
    for x,foot in ((.20,.64),(.29,.60),(.37,.57),(.63,.57),(.72,.61),(.80,.64)):
        h=rng.uniform(.08,.14);pine(tp,x,foot,h,h*.40,tiers=5)
    art.put(layer,art.mask_of(trees),(54,83,84))
    pag,pp=art.drawing();lights=_pagoda(pp,.51,.551,.087,5)
    mask=art.mask_of(pag);art.put(layer,mask,(86,67,74))
    # Delineate individual plaster storeys and overhanging roof edges.
    floors,fp=art.drawing();eaves,ep=art.drawing()
    v=.551;w=.087
    for k in range(5):
        half=w*(1-k*.12)*.5;storey=w*.30
        fp.rect(.51-half*.54,v-storey+.004,.51+half*.54,v-.002)
        ep.line([(.51-half*1.06,v-storey-w*.012),(.51,v-storey+w*.017),(.51+half*1.06,v-storey-w*.012)],.0028)
        v-=storey+w*.12
    art.put(layer,art.mask_of(floors)*mask,(139,113,102))
    art.put(layer,art.mask_of(eaves)*mask,(125,128,142))
    art.light(layer,art.rim(mask,-.002,.003,.4)*mask,V['glow'],.27)
    m,pen=art.drawing()
    for x,y,r in lights:pen.rect(x-r*1.2,y-r*1.5,x+r*1.2,y+r*1.5)
    art.put(layer,art.mask_of(m)*mask,(237,177,99))
    art.grain(layer,'pagoda hill',1.1);return layer


def _tiled_roof(c,l,r,y,h,body):
    """Hip roof with a lifted eave, tile courses and ridge caps."""
    w=r-l; top=y-h
    pts=[(l-w*.07,y-.012),(l+w*.12,y),(r-w*.12,y),(r+w*.07,y-.012),
         (r-w*.18,top),(l+w*.18,top)]
    c.poly(pts,(50,55,68));c.poly([(l-w*.025,y-.010),(l+w*.16,y-.005),(r-w*.16,y-.005),(r+w*.025,y-.010),(r-w*.185,top+.004),(l+w*.185,top+.004)],body)
    for q in (.24,.45,.66,.85):
        yy=top+h*q;left=l+w*.18*(1-q);right=r-w*.18*(1-q)
        c.line([(left,yy),(right,yy)],mix(body,(172,163,156),.38),.002)
        for xx in np.arange(left+.013,right-.008,.026):
            c.line([(xx,yy-.010),(xx-.004,yy)],mix(body,(42,45,58),.34),.0015)
    c.line([(l+w*.17,top),(r-w*.17,top)],(50,55,68),.008)
    c.line([(l-w*.07,y-.012),(l+w*.12,y),(r-w*.12,y),(r+w*.07,y-.012)],(50,55,68),.006)


def ninja_compound_halls(art):
    c=SceneryCanvas(art);base=.668
    # Independent halls and a low wall, not baked traversal features.
    c.rect(0,base,1,1,(87,96,88));c.rail(.646,.022,(143,132,116),(182,162,137),(86,80,75))
    for x,w,h in ((.19,.24,.208),(.54,.29,.168),(.85,.17,.22)):
        l=x-w/2;r=x+w/2;top=.646-h
        c.rect(l,top,r,.646,(74,56,57));c.rect(l+.006,top,r-.006,.646,(181,171,151))
        # Recessed shoji with actual frame divisions.
        for i in range(3):
            xx=l+(i+.5)*w/3;hw=w*.125
            c.rect(xx-hw,top+.030,xx+hw,.628,(77,64,64))
            c.rect(xx-hw+.004,top+.035,xx+hw-.004,.624,(211,177,127))
            for j in (-1,0,1):
                u=xx+j*hw*.52;c.line([(u,top+.035),(u,.624)],(119,93,76),.002)
            for yy in np.linspace(top+.053,.609,5):c.line([(xx-hw+.004,yy),(xx+hw-.004,yy)],(119,93,76),.002)
        for xx in (l,x,r):c.rect(xx-.004,top,xx+.004,.646,(74,56,57))
        _tiled_roof(c,l,r,top+.006,w*.31,(91,95,115))
        for xx in (l+.015,r-.015):
            yy=top+.027;c.line([(xx,top+.007),(xx,yy)],(73,59,54),.002)
            c.oval(xx,yy+.016,.009,.016,(238,166,94));c.line([(xx-.008,yy+.007),(xx+.008,yy+.007)],(158,99,62),.0014)
            c.rect(xx-.005,yy+.031,xx+.005,yy+.035,(79,58,51))
    return _finish(art,c,'compound halls')


def ninja_maple_walk(art):
    c=SceneryCanvas(art);rng=art.rand('maple walk');surface=_surface(.67,.014,1.0)
    _ground(c,surface,[(88,100,87),(73,89,80),(64,78,73)])
    # Bamboo fencing, with finite runs and bindings, not climbable ladders.
    for l,r in ((.07,.36),(.49,.68),(.77,.94)):
        for x in np.arange(l,r+.001,.018):
            y=surface(x);c.rect(x-.003,y-.051,x+.003,y,(126,112,75))
            c.line([(x-.001,y-.050),(x-.001,y)],(167,145,94),.0015)
        for k in (.018,.039):
            c.line([(x,surface(x)-k) for x in np.linspace(l,r,50)],(113,94,65),.005)
    layer=c.layer()
    brush=LandscapeBrush(art)
    # Share the tapered broadleaf branch and irregular crown geometry with
    # the woodland family, but use smaller red and orange maple crowns.
    for x,h,leaves in ((.20,.255,(173,77,54)),(.46,.19,(195,100,59)),(.77,.28,(163,66,53))):
        oak(brush,rng,x,surface(x),h,h*.036,(92,65,57),leaves,detail=1)
    brush.composite(layer)
    art.grain(layer,'maple walk',1.1);return layer
