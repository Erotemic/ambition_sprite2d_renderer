"""Moonlit coastal scenery, not a particular harbor or shipwreck.

Island groups and rock shelves have independent silhouettes on their depth
cards. Water shading and foam at a rock's base stay with that rock. No
landmark, full-screen haze, or translucent solid material is repeated.
The quiet outer margins support both direct and alternating mirrored tiles.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import Art, mix, scale
from .fantasy_landscape import LandscapeBrush
from .parts import HORIZON


SKY = (18, 39, 68)
HORIZON_LIGHT = (92, 145, 157)
WATER = (20, 56, 77)
ROCK = (25, 47, 58)
ROCK_TOP = (81, 106, 107)
LEAF = (26, 58, 59)
LEAF_LIGHT = (66, 104, 94)


def _layer(brush):
    pixels = np.asarray(brush.image, dtype=np.float32)
    pixels[:, :, 3] /= 255.
    return pixels


def moonlit_sea(art):
    a = art.opaque(art.ramp([
        (0., (7, 18, 39)), (.28, SKY), (.46, (38, 73, 104)),
        (HORIZON-.004, HORIZON_LIGHT), (HORIZON, WATER),
        (.73, (15, 43, 65)), (1., (9, 27, 43)),
    ]))
    # Diffuse moonlight. A moon disc repeated every panel is a landmark;
    # an actual celestial object can be placed separately by the room.
    x = art.u[:1]
    v = art.v
    envelope = np.sin(math.pi*x)**2
    cloud = art.noise('high cloud', cells=5., octaves=3, stretch=5.)
    band = np.exp(-((v-(.38+.025*np.cos(math.tau*x)))/.051)**2)
    art.tint(a, band*envelope*np.clip((cloud-.40)*2.8,0,1), (111, 151, 167), .66)
    cloud = art.noise('low cloud', cells=8., octaves=3, stretch=9.)
    art.tint(a, np.exp(-((v-(.49+.015*np.sin(math.tau*2*x)))/.032)**2)*envelope*np.clip((cloud-.34)*2.2,0,1),
             (111, 154, 164), .62)
    art.light(a, np.exp(-((v-.43)/.19)**2)*(.08+.05*np.cos(math.tau*2*x)),
              (124, 172, 189), .65)
    b = LandscapeBrush(art)
    rng = art.rand('stars')
    for _ in range(320):
        u, y = rng.uniform(.018,.982), rng.uniform(.045,.51)
        r = rng.uniform(.00036,.00115)
        col = mix((73, 104, 130), (202, 220, 220), rng.uniform(.12,.78)*(1-y/.66))
        b.ellipse(u,y,r,r,col)
    # Short, irregularly spaced silver wave crests on the same plane as the
    # ocean. Avoid a single centered reflection track or repeated bright mark.
    rng = art.rand('open water')
    for _ in range(420):
        y = rng.uniform(HORIZON+.003,.88)
        t = (y-HORIZON)/.28
        half = rng.uniform(.006,.034)*(.45+t)
        u = rng.uniform(.017+half,.983-half)
        base = mix(WATER,(10,31,49),min(1,t*.9))
        col = mix(base,(100,152,163),rng.uniform(.20,.64)*(1-t*.45))
        b.line([(u-half,y+.001),(u-half*.22,y), (u+half*.38,y+.0005),
                (u+half,y+.0014)], rng.uniform(.0005,.0014)*(.5+t), col)
    b.composite(a)
    art.grain(a,'night grain',.65)
    return a


def _profile(rng, x, width, top, height, base, style):
    """Uneven coastal headland or low rocky island with rounded breaks."""
    if style == 'mesa':
        shape = [(0,1),(.07,.88),(.13,.64),(.19,.58),(.22,.27),(.29,.13),
                 (.37,.04),(.46,.08),(.54,.17),(.61,.10),(.70,.23),(.76,.45),
                 (.82,.48),(.88,.75),(.95,.85),(1,1)]
    elif style == 'stack':
        shape = [(0,1),(.12,.85),(.21,.59),(.26,.41),(.31,.18),(.40,.06),
                 (.49,.01),(.58,.15),(.66,.13),(.73,.34),(.78,.58),(.87,.76),(1,1)]
    else:
        shape = [(0,1),(.06,.91),(.14,.72),(.20,.69),(.29,.42),(.36,.19),
                 (.44,.03),(.52,.13),(.60,.22),(.66,.18),(.73,.44),(.81,.53),
                 (.88,.72),(.94,.82),(1,1)]
    points = [(x+width*t, min(base,top+height*(z+rng.uniform(-.06,.06))))
              for t,z in shape[1:-1]]
    return [(x,base),*points,(x+width,base)]


def _headland(brush, rng, x, width, height, base, color, style):
    pts = _profile(rng,x,width,base-height,height,base,style)
    brush.polygon(pts,color)
    # Broad weathered faces, each restricted to the silhouette under its rim.
    for i in range(1,len(pts)-2):
        p,q = pts[i],pts[i+1]
        if rng.random()<.42:
            j = rng.uniform(.15,.85)
            brush.polygon([p,q,(q[0],base),(p[0]+(q[0]-p[0])*j,base)],
                          scale(color,rng.uniform(.84,1.13)))
    brush.line(pts[1:-1],.0012,mix(color,HORIZON_LIGHT,.27))
    # Tiny broken whitecaps sit on the same island/water card.
    brush.line([(x+.004,base+.001),(x+width*.26,base+.002),
                (x+width*.42,base+.001)],.0014,mix(color,HORIZON_LIGHT,.42))
    brush.line([(x+width*.58,base+.003),(x+width-.003,base+.003)],.001,
               mix(color,HORIZON_LIGHT,.30))


def islands(art):
    b=LandscapeBrush(art)
    rng=art.rand('archipelago')
    # Varied islands, channels, and a long low peninsula, with no signature
    # ship, tower or beacon. Groups overlap within a single depth card.
    for x,w,h,style in ((.022,.16,.046,'hill'),(.13,.23,.068,'hill'),
                         (.42,.10,.048,'stack'),(.60,.19,.061,'mesa'),
                         (.77,.198,.041,'hill')):
        _headland(b,rng,x,w,h,HORIZON-.016,(73,113,132),style)
    for x,w,h,style in ((.035,.115,.043,'mesa'),(.19,.177,.091,'mesa'),
                         (.384,.037,.055,'stack'),(.473,.133,.030,'hill'),
                         (.677,.25,.076,'hill')):
        _headland(b,rng,x,w,h,HORIZON+.002,(53,88,107),style)
    return _layer(b)


def _palm(brush, rng, x, y, height, lean, color, highlight):
    """Bent tapered trunk and individually shaped feather fronds."""
    def trunk(t):
        return x+lean*t*t, y-height*t
    left=[]; right=[]
    for i in range(11):
        t=i/10; u,v=trunk(t)
        r=height*(.043-.027*t)
        left.append((u-r,v)); right.append((u+r,v))
    wood=scale(color,.78)
    brush.polygon(left+right[::-1],wood)
    brush.line(left,.001,mix(wood,highlight,.40))
    for i in range(2,10):
        t=i/11; u,v=trunk(t); r=height*(.043-.027*t)
        brush.line([(u-r*.80,v-.0009),(u+r*.72,v+.0008)],.00075,scale(wood,.73))
    u,v=trunk(1.)
    for direction in (-1,1):
        for i in range(5):
            length=height*rng.uniform(.77,1.13)*(1-i*.18)
            rise=height*rng.uniform(.07,.13)*(1+i*.30)
            drop=height*(.48-i*.19+rng.uniform(-.08,.08))
            def pos(t):
                return (u+direction*length*t, v-4*rise*t*(1-t)+drop*t*t)
            nodes=[pos(i/16) for i in range(17)]
            brush.line(nodes,.0013,highlight)
            for j in range(2,16):
                t=j/16; a,b=pos(t)
                extent=height*rng.uniform(.075,.115)*math.sin(math.pi*t)**.55
                end=(a+direction*extent*.34,b+extent)
                c= mix(color,highlight,rng.uniform(.05,.45))
                brush.polygon([(a,b),(a+direction*extent*.21,b-.0012),end,
                               (a+direction*extent*.04,b+extent*.40)],c)
                brush.polygon([(a,b),(a+direction*extent*.24,b-.0014),
                               (a+direction*extent*.58,b-extent*.48)],c)
    brush.ellipse(u,v+.002,height*.036,height*.027,color)


def _shelf(b, rng, x,w,top,base,style, *, palms=()):
    height=base-top
    pts=_profile(rng,x,w,top,height,base,style)
    # Palms stand at the actual upper edge of this shelf, rooted behind the
    # rock silhouette, not on an independently scrolling layer.
    for at,h,lean in palms:
        px=x+w*at
        py=float(np.interp(px,[q[0] for q in pts],[q[1] for q in pts]))+.006
        _palm(b,rng,px,py,h,lean,LEAF,LEAF_LIGHT)
    b.polygon(pts,ROCK)
    # Sedimentary seams follow the cliff silhouette, not a single band of
    # uniform vertical stripes. Each layer is broken at different places.
    rim = pts
    for j in range(6):
        t = j/6
        z = (j+1)/6
        topedge=[(u, v+(base-v)*t) for u,v in rim]
        lowedge=[(u, v+(base-v)*z) for u,v in rim]
        color=mix(ROCK,ROCK_TOP, max(.08,.49-t*.36+rng.uniform(-.09,.09)))
        b.polygon(topedge+lowedge[::-1],color)
        if j:
            b.line(topedge[1:-1],.0011,scale(color,.72))
    # Different fracture heights and widths produce larger broken faces.
    for i in range(1,len(pts)-2,2):
        p,q=pts[i],pts[i+1]
        t=rng.uniform(.37,.84)
        a=(p[0],p[1]+(base-p[1])*t)
        z=(q[0],q[1]+(base-q[1])*t)
        color=mix(ROCK,ROCK_TOP,rng.uniform(.24,.48))
        b.polygon([p,q,z,(a[0]+(q[0]-p[0])*.27,a[1])],color)
        b.line([p,(p[0]+(q[0]-p[0])*.13,(p[1]+a[1])*.5),a],.001,scale(color,.7))
    b.line(pts[1:-1],.0013,mix(ROCK,ROCK_TOP,.76))
    # Irregular salt-tolerant scrub, with its roots on the upper surface.
    for at in (0.25,.37,.49,.65,.74):
        if rng.random()<.57 and w>.095:
            u=x+w*at
            y=float(np.interp(u,[q[0] for q in pts],[q[1] for q in pts]))
            r=rng.uniform(.004,.009)
            for k in range(3):
                b.ellipse(u+r*(k-1)*.72,y-r*.20-rng.uniform(0,r*.38),r*.65,r*.57,
                          mix(LEAF,LEAF_LIGHT,rng.uniform(.04,.32)))
    # Waterline: dark wet stone and restrained, broken foam at the foot.
    b.line([(x+w*.05,base-.003),(x+w*.27,base-.005),(x+w*.65,base-.003),
            (x+w*.95,base-.002)],.003,scale(ROCK,.7))
    for lo,hi in ((.04,.22),(.28,.42),(.53,.67),(.72,.94)):
        u=x+w*lo; v=x+w*hi
        b.line([(u,base+.002),(u+(v-u)*.35,base+.0035),(v,base+.0025)],
               .0015,mix(ROCK_TOP,HORIZON_LIGHT,.28))
        if rng.random()<.6:
            b.line([(u+.002,base+.006),(v-.002,base+.007)],.001, (44,81,92))


def rocky_shelves(art):
    b=LandscapeBrush(art)
    rng=art.rand('tidal shelves')
    # Open channels deliberately separate a tall rock stack, low palm islets
    # and broad bluff. The margins are open water in both tile orientations.
    for x,w,top,base,style,palms in (
        (.041,.145,.555,.679,'mesa',((.42,.061,-.005),(.69,.072,.012))),
        (.147,.055,.621,.686,'hill',()),
        (.246,.079,.515,.672,'stack',()),
        (.300,.092,.631,.682,'mesa',()),
        (.453,.217,.602,.676,'mesa',((.19,.079,-.016),(.34,.103,.018),
                                       (.57,.068,-.010),(.81,.057,.011))),
        (.716,.048,.640,.683,'hill',()),
        (.780,.167,.544,.680,'hill',((.39,.076,-.014),(.58,.058,.003))),
    ):
        _shelf(b,rng,x,w,top,base,style,palms=palms)
    return _layer(b)


def foreground(art):
    b=LandscapeBrush(art)
    rng=art.rand('coastal foreground')
    # Sparse windblown foliage from below the screen, no floating veil or
    # suspended cutout. Keep the central play area clear at all camera heights.
    for centre,width in ((.118,.045),(.392,.062),(.783,.041),(.91,.026)):
        for _ in range(rng.randint(5,11)):
            x=centre+rng.uniform(-width,width)*.5
            h=rng.uniform(.045,.095)
            root=.697; tip=root-h
            bend=rng.uniform(-.027,.027)
            nodes=[(x+bend*t*t,root-h*t) for t in (0,.25,.5,.75,1)]
            col=mix((12,30,41),(34,57,62),rng.uniform(.1,.7))
            b.polygon([(x-.002,1.),(x+.002,1.),(x+.002,root),
                       *[(u+.0017*(1-i/4),v) for i,(u,v) in enumerate(nodes)],
                       *[(u-.0017*(1-i/4),v) for i,(u,v) in reversed(list(enumerate(nodes)))],
                       (x-.002,root)],col)
    return _layer(b)


def _mangrove(b, rng, x, y, h, lean):
    """A low spreading tree with exposed prop roots and irregular crowns."""
    from .fantasy_landscape import _leaf_mass, _limb

    bark = (43, 53, 53)
    lit = (71, 83, 76)
    shade = (24, 40, 45)
    root_y = y + h * .17
    trunk = [(x, y-h*.08, h*.034), (x+lean*.28, y-h*.36, h*.043),
             (x+lean*.63, y-h*.65, h*.024), (x+lean, y-h*.87, h*.011)]
    # The roots spread into the same card's wet shoreline.
    for i in range(7):
        side = -1 if i % 2 else 1
        spread = h * rng.uniform(.22, .63) * side
        nodes = [(x+lean*.25, y-h*rng.uniform(.18,.34), h*.018),
                 (x+spread*.5, y-h*.06, h*.013),
                 (x+spread*.86, root_y-h*.09, h*.007),
                 (x+spread, root_y, h*.003)]
        _limb(b, nodes, bark, lit, shade)
    _limb(b, trunk, bark, lit, shade)
    crowns = []
    for side in (-1, 1):
        for i in range(3):
            dx = side*h*rng.uniform(.22,.72)
            cy = y-h*rng.uniform(.69,.96)
            cx = x+lean+dx
            _limb(b, [(x+lean*.36,y-h*.44,h*.022),
                      (x+lean*.7+dx*.6,cy+h*.16,h*.013),
                      (cx,cy,h*.004)], bark, lit, shade)
            crowns.append((cx, cy, h*rng.uniform(.22,.35), h*rng.uniform(.12,.21)))
    for cx,cy,w,d in sorted(crowns,key=lambda p:-p[1]):
        _leaf_mass(b,rng,cx,cy,w,d,(39,76,65),(79,111,88),(25,51,49),detail=1)


def mangrove_shore(art):
    """Sheltered tidal wetlands with roots, shallow mud and open channels."""
    b = LandscapeBrush(art)
    rng = art.rand('mangrove shore')
    for x,w,base in ((.045,.25,.675),(.375,.16,.683),(.625,.30,.674)):
        top = base-rng.uniform(.025,.042)
        pts = _profile(rng,x,w,top,base-top,base,'hill')
        b.polygon(pts,(37,63,63))
        b.line(pts[1:-1],.002,(62,83,76))
        for i in range(3 if w < .2 else 6):
            t = .14 + .72*i/max(1,(2 if w < .2 else 5))
            u = x+w*t
            h = min(rng.uniform(.068,.112), (min(u,1-u)-.025)/1.4)
            # Keep the whole spreading tree away from either tile boundary.
            v = float(np.interp(u,[q[0] for q in pts],[q[1] for q in pts]))+.012
            _mangrove(b,rng,u,v,h,rng.uniform(-.16,.16)*h)
        # Dark mud and horizontal water crests, no detached reflection veil.
        b.line([(x+w*.05,base+.012),(x+w*.39,base+.013),
                (x+w*.72,base+.012),(x+w*.96,base+.013)],.002,(40,72,82))
        for i in range(8):
            u=x+w*rng.uniform(.08,.89)
            length=w*rng.uniform(.04,.12)
            v=base+rng.uniform(.017,.037)
            b.line([(u-length*.5,v),(u+length*.5,v+.0008)],.001,(56,92,101))
    return _layer(b)
