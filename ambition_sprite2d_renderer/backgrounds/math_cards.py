"""Reusable Math Town, undercroft and Hilbert Hotel scenery.

White limestone, lapis-blue roofs and amber brass tie the cards to Math Town.
Decorative mathematical patterns use Euclidean geometry. No numbered hotel
rooms, named landmarks, furniture interactions or traversal are baked in.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .artkit import mix
from .math_town import MATH, UNDERCROFT
from .parts import cloud_mask

STONE = (193, 185, 166)
TRIM = (221, 213, 193)
SHADOW = (132, 145, 158)
LAPIS = (88, 124, 174)
TILE = (172, 109, 89)
GLASS = (83, 118, 154)
GOLD = (185, 151, 99)


def _finish(art, c, tag):
    layer = c.layer()
    art.grain(layer, tag, .65)
    return layer


def _ground(c, f, color):
    # Continuous edge shoulders keep all the terrain at the same wrap height.
    y0 = f(0)
    points = []
    for i in range(161):
        x = i / 160
        t = min(1, max(0, (min(x, 1-x)-.025)/.05))
        points.append((x, y0 + (f(x)-y0)*t*t*(3-2*t)))
    c.poly(points + [(1, 1), (0, 1)], color)


def math_clear_sky(art):
    p = MATH
    layer = art.opaque(art.ramp([(0, p['top']), (.34, p['mid']),
                                (.58, p['low']), (1, p['haze'])]))
    cloud = cloud_mask(art, 'fair cloud banks', .31, .078, cells=4,
                       cover=.39, soft=.32, stretch=4)
    # Keep cloud modulation periodic at the seam.
    art.light(layer, cloud * (4*art.u*(1-art.u)), (250, 250, 247), .46)
    art.grain(layer, 'clear air', .6)
    return layer


def _faceted_peak(c, x, foot, w, h, slope, palette):
    """A triangular mountain cross-section split into coherent flat facets."""
    a = (x, foot)
    b = (x+w*.18, foot-h*.36)
    p = (x+w*slope, foot-h)
    q = (x+w*.82, foot-h*.32)
    r = (x+w, foot)
    m = (x+w*.52, foot-h*.37)
    n = (x+w*.38, foot)
    for pts, color in zip(((a,b,m,n),(b,p,m),(p,q,m),(q,r,m),(n,m,r)), palette):
        c.poly(pts, color)


def math_polyhedral_ridges(art):
    c = SceneryCanvas(art)
    # Facets are contiguous, not disconnected pyramids floating above ground.
    distant = ((169, 188, 211), (193, 207, 223), (164, 184, 208),
               (150, 172, 200), (178, 193, 212))
    near = ((147, 169, 194), (176, 193, 210), (142, 164, 190),
            (128, 153, 183), (155, 177, 199))
    _ground(c, lambda x:.59-.012*math.cos(math.tau*x), (172,193,211))
    for x,w,h,s in ((.035,.19,.20,.46),(.17,.27,.25,.56),(.38,.20,.16,.41),
                    (.56,.23,.23,.38),(.76,.21,.17,.58)):
        _faceted_peak(c,x,.585,w,h,s,distant)
    _ground(c,lambda x:.62+.010*math.cos(math.tau*x), (153,177,197))
    for x,w,h,s in ((.04,.21,.10,.55),(.25,.21,.16,.39),(.48,.24,.12,.65),(.73,.24,.16,.49)):
        _faceted_peak(c,x,.632,w,h,s,near)
    return _finish(art,c,'polyhedral limestone')


def _arch(c, x, top, w, foot, color):
    """Closed semicircular arch with a straight-sided opening."""
    r = w/2
    spring = top+r
    pts = [(x-r,foot),(x-r,spring)]
    pts.extend((x+r*math.cos(math.pi-k*math.pi/24),
                spring-r*math.sin(math.pi-k*math.pi/24)) for k in range(25))
    pts.extend([(x+r,foot)])
    c.poly(pts,color)


def _arch_window(c,x,top,w,h,stone=TRIM,glass=GLASS):
    _arch(c,x,top,w,top+h,stone)
    _arch(c,x,top+.004,w*.74,top+h-.003,glass)
    c.line([(x,top+.010),(x,top+h-.004)],mix(stone,glass,.52),.0016)
    c.rect(x-w*.58,top+h-.001,x+w*.58,top+h+.003,stone)


def _dome(c,x,base,r,h,body):
    # Half ellipse, evenly spaced ribs following its meridians.
    c.poly([(x+r*math.cos(k*math.pi/32),base-h*math.sin(k*math.pi/32))
            for k in range(33)],body)
    for f in (-.66,-.32,.32,.66):
        c.line([(x+r*f*math.cos(a),base-h*math.sin(a))
                for a in [j*math.pi/48 for j in range(25)]],mix(body,TRIM,.28),.0015)
    c.rect(x-r-.003,base-.002,x+r+.003,base+.005,SHADOW)
    c.oval(x,base-h,.004,.004,GOLD)


def _house(c,x,foot,w,h,kind,body):
    y=foot-h
    c.rect(x,y,x+w,foot,body)
    c.rect(x+w*.87,y,x+w,foot,mix(body,SHADOW,.46))
    c.rect(x-.003,y,x+w+.003,y+.006,TRIM)
    if kind == 'dome':
        _dome(c,x+w/2,y,w*.39,w*.34,LAPIS)
    elif kind == 'gable':
        c.poly([(x-.004,y),(x+w/2,y-w*.31),(x+w+.004,y)],TILE)
        c.line([(x-.004,y),(x+w/2,y-w*.31),(x+w+.004,y)],mix(TILE,TRIM,.3),.003)
    elif kind == 'hip':
        c.poly([(x-.004,y),(x+w*.21,y-w*.20),(x+w*.79,y-w*.20),(x+w+.004,y)],TILE)
    else:
        c.rect(x-.003,y-.004,x+w+.003,y+.002,mix(body,SHADOW,.22))
        for i in range(4):
            xx=x+w*(.08+i*.24)
            c.rect(xx,y-.008,xx+w*.10,y,TRIM)
    rows=max(1,round(h/.047))
    cols=max(2,round(w/.028))
    for j in range(rows):
        yy=y+.015+j*(h-.018)/rows
        for i in range(cols):
            xx=x+w*(i+.5)/cols
            _arch_window(c,xx,yy,min(.015,w/cols*.62),min(.024,(h-.018)/rows*.65))
    c.rect(x,foot-.005,x+w,foot, mix(body,SHADOW,.35))
    for row in range(1,rows):
        yy=y+.011+row*(h-.018)/rows
        c.line([(x,yy),(x+w,yy)],mix(body,SHADOW,.26),.0012)


def math_terraced_quarters(art):
    c=SceneryCanvas(art)
    c.rect(0,.638,1,1,(174,181,181))
    # Terraces have staggered extents but one continuous lower stone base.
    for x,w,y in ((.028,.25,.598),(.285,.30,.553),(.595,.20,.604),(.805,.162,.578)):
        c.rect(x,y,x+w,.64,(184,186,177))
        c.rect(x-.002,y,x+w+.002,y+.007,(214,213,197))
        for j in range(1,8):
            yy=y+j*.012
            if yy<.638:
                c.line([(x,yy),(x+w,yy)],(164,172,172),.0012)
                for k in range(int(w/.038)):
                    xx=x+.012+k*.038+(j%2)*.016
                    if xx<x+w-.006:
                        c.line([(xx,yy-.010),(xx,yy)],(164,172,172),.0008)
        for k in range(3):
            xx=x+.009+k*(w-.016)/3
            ww=(w-.021)/3*.94
            h=(.061,.094,.074)[(k+round(x*10))%3]
            _house(c,xx,y,ww,h,('dome','gable','flat','hip')[(k+round(x*10))%4],
                   ((207,207,194),(201,198,179),(216,213,199))[k])
    return _finish(art,c,'terraces')


def _column(c,x,top,foot,w,body=STONE):
    c.rect(x-w/2,top,x+w/2,foot,body)
    c.rect(x-w/2,top,x-w*.27,foot,TRIM)
    c.rect(x+w*.25,top,x+w*.5,foot,SHADOW)
    c.rect(x-w*.75,top-.007,x+w*.75,top+.007,TRIM)
    c.rect(x-w*.72,foot-.007,x+w*.72,foot,TRIM)


def _rosette(c,x,y,r,base,accent):
    # Sixfold geometry of overlapping circles, a restrained decorative motif.
    c.oval(x,y,r,r,base)
    for k in range(6):
        a=k*math.tau/6
        c.oval(x+.52*r*math.cos(a),y+.52*r*math.sin(a),r*.35,r*.35,accent)
    c.oval(x,y,r*.22,r*.22,base)


def _academy(c,x,foot,w,h):
    y=foot-h
    c.rect(x,y,x+w,foot,STONE)
    c.rect(x,y,x+w,y+.011,TRIM)
    c.rect(x-.005,y-.007,x+w+.005,y+.002,SHADOW)
    for k in range(4):
        cx=x+w*(k+.5)/4
        _arch_window(c,cx,y+.026,w*.12,h*.36)
        _arch_window(c,cx,y+h*.58,w*.13,h*.29)
    c.rect(x+w*.25,y-.006,x+w*.75,foot,mix(STONE,TRIM,.32))
    cap=y-.013
    c.poly([(x+w*.17,cap),(x+w*.5,cap-w*.17),(x+w*.83,cap)],LAPIS)
    c.line([(x+w*.17,cap),(x+w*.5,cap-w*.17),(x+w*.83,cap)],TRIM,.004)
    c.rect(x+w*.17,cap,x+w*.83,cap+.009,TRIM)
    _rosette(c,x+w*.50,cap-w*.048,w*.044,SHADOW,TRIM)
    for k in (0,1,2,3):
        _column(c,x+w*(.29+k*.14),y+.007,foot,.011)
    _arch_window(c,x+w*.5,y+h*.39,w*.16,h*.60,TRIM,mix(GLASS,SHADOW,.4))
    c.rect(x-.007,foot,x+w+.007,foot+.008,SHADOW)


def math_academic_courts(art):
    c=SceneryCanvas(art)
    c.rect(0,.678,1,1,(161,177,163))
    _academy(c,.055,.674,.265,.186)
    _house(c,.37,.674,.115,.135,'dome', (210,201,181))
    _academy(c,.55,.674,.26,.155)
    _house(c,.85,.674,.106,.108,'hip',(213,205,189))
    # Courtyard cypresses, modest gaps between buildings.
    for x,h in ((.035,.105),(.34,.087),(.508,.111),(.83,.096)):
        c.line([(x,.674),(x,.674-h*.56)],(126,136,109),.004)
        c.poly([(x,.674-h),(x+.012,.674-h*.45),(x+.009,.665),(x-.009,.665),(x-.012,.674-h*.45)],(109,142,126))
        c.line([(x-.003,.666),(x-.002,.674-h*.88)],(147,166,139),.002)
    c.rail(.687,.012,(177,184,171),TRIM,(146,159,157))
    return _finish(art,c,'academy limestone')


def math_viaduct(art):
    c=SceneryCanvas(art)
    deck=.431
    spring=.571
    c.rect(0,deck,1,1,STONE)
    # Five complete arches, with uninterrupted half-piers at the wrap.
    for i in range(5):
        x=(i+.5)/5
        _arch(c,x,spring-.071,.142,1,(0,0,0,0))
        # Edge moulding follows the arch; the opening itself remains alpha zero.
        for j in range(13):
            a=math.pi-j*math.pi/12
            p=(x+.076*math.cos(a),spring-.076*math.sin(a))
            q=(x+.085*math.cos(a),spring-.085*math.sin(a))
            c.line([p,q],SHADOW,.002)
        c.line([(x-.079,spring),(x-.079,1)],SHADOW,.003)
        c.line([(x+.079,spring),(x+.079,1)],TRIM,.003)
    c.rail(deck-.013,.016,SHADOW,TRIM,SHADOW)
    c.rail(deck+.010,.010,TRIM,(236,227,206),SHADOW)
    for i in range(5):
        x=(i+.5)/5
        _rosette(c,x,deck+.036,.010,LAPIS,TRIM)
    # Masonry joints only on the piers, not across the holes.
    for i in range(6):
        x=i/5
        for j in range(15):
            y=.589+j*.027
            c.line([(x-.025,y),(x+.025,y)],mix(STONE,SHADOW,.5),.001)
    return _finish(art,c,'viaduct')


def _hex(c,x,y,r,color):
    c.poly([(x+r*math.cos(k*math.tau/6),y+r*math.sin(k*math.tau/6))
            for k in range(6)],color)


def math_mosaic_gardens(art):
    c=SceneryCanvas(art)
    _ground(c,lambda x:.65+.012*math.cos(math.tau*x),(147,170,139))
    # Geometric low garden walls: sixfold tiles and alternating stone caps.
    for x,w,h in ((.065,.22,.061),(.373,.24,.082),(.719,.216,.058)):
        y=.66-h
        c.rect(x,y,x+w,.672,STONE)
        c.rect(x-.004,y-.006,x+w+.004,y+.002,TRIM)
        r=.010
        c.rect(x+.009,y+.008,x+w-.009,y+.052,SHADOW)
        c.rect(x+.010,y+.009,x+w-.010,y+.051,mix(STONE,SHADOW,.38))
        for i in range(int((w-.042)/(1.5*r))):
            xx=x+.021+i*1.5*r
            for j in range(2):
                yy=y+.020+j*math.sqrt(3)*r+(i%2)*math.sqrt(3)*r/2
                _hex(c,xx,yy,r*.94,LAPIS if (i+j)%3 else GOLD)
                _hex(c,xx,yy,r*.37,TRIM)
        c.rect(x,.665,x+w,.672,SHADOW)
    for x in (.037,.31,.65,.964):
        c.line([(x,.659),(x,.59)],(122,133,99),.004)
        for j in range(3):
            c.oval(x,.584-j*.018,.019-j*.003,.016,(105,145+j*6,116))
    return _finish(art,c,'garden mosaic')


HOTEL = {
    'wall': (177,161,137), 'shadow': (110,104,106), 'panel': (195,181,153),
    'wood': (130,101,86), 'trim': (205,188,152), 'brass': (185,151,92),
    'glass': (99,123,149), 'deep': (79,79,90),
}
SPECTRAL = {
    'wall': (74,85,104), 'shadow': (42,49,65), 'panel': (94,107,126),
    'wood': (63,75,91), 'trim': (130,144,157), 'brass': (137,164,158),
    'glass': (66,125,139), 'deep': (31,41,58),
}


def _hotel_wall(art,p):
    layer=art.opaque(art.ramp([(0,p['shadow']),(.26,p['wall']),(.49,p['panel']),(.76,p['wall']),(1,p['shadow'])]))
    # Narrow, equally spaced panel seams; no implied room floor or ceiling.
    c=SceneryCanvas(art)
    for i in range(8):
        x=(i+.5)/8
        c.line([(x,0),(x,1)],mix(p['wall'],p['shadow'],.42),.0018)
    for y in (.286,.309,.676,.692):
        c.rail(y,.006,p['wall'],p['trim'],p['shadow'])
    layer=art.over(layer,c.layer())
    art.grain(layer,'hotel plaster',.8)
    return layer


def math_hotel_wall(art):
    return _hotel_wall(art,HOTEL)


def math_spectral_wall(art):
    return _hotel_wall(art,SPECTRAL)


def _door(c,x,top,w,foot,p,variant):
    _arch(c,x,top,w,foot,p['shadow'])
    _arch(c,x,top+.006,w-.014,foot,p['trim'])
    _arch(c,x,top+.013,w-.025,foot-.004,p['wood'])
    # Fanlight with radial muntins. Blank plaque: room numbers are props.
    r=(w-.032)/2; cy=top+.013+r
    c.poly([(x+r*math.cos(k*math.pi/24),cy-r*math.sin(k*math.pi/24))
            for k in range(25)],p['glass'])
    for j in range(1,6):
        a=j*math.pi/6
        c.line([(x,cy),(x+r*math.cos(a),cy-r*math.sin(a))],p['trim'],.0018)
    c.rect(x-r,cy,x+r,cy+.004,p['shadow'])
    y=cy+.011
    for k in range(2):
        yy=y+k*(foot-y-.015)/2
        hh=(foot-y-.015)/2-.009
        c.rect(x-r+.008,yy,x+r-.008,yy+hh,p['shadow'])
        c.rect(x-r+.011,yy+.003,x+r-.011,yy+hh-.003,mix(p['wood'],p['trim'],.15))
    c.oval(x+r-.007,cy+(foot-cy)*.46,.003,.003,p['brass'])
    c.rect(x-.012,top-.013,x+.012,top-.005,p['brass'])
    if variant:
        # An attached kick plate on some doors, not a different room ID.
        c.rect(x-r+.002,foot-.021,x+r-.002,foot-.010,p['brass'])


def _hotel_doors(art,p):
    c=SceneryCanvas(art)
    c.rail(.676,.012,p['shadow'],p['trim'],p['deep'])
    for i,(x,w,h) in enumerate(((.125,.113,.249),(.35,.125,.265),(.615,.120,.253),(.865,.121,.261))):
        _door(c,x,.672-h,w,.676,p,i%2)
        if i<3:
            xx=x+.123
            c.rect(xx-.009,.456,xx+.009,.481,p['shadow'])
            c.oval(xx,.469,.006,.009,p['brass'])
            c.rect(xx-.012,.478,xx+.012,.483,p['trim'])
    return _finish(art,c,'hotel doors')


def math_hotel_doors(art):
    return _hotel_doors(art,HOTEL)


def math_spectral_doors(art):
    return _hotel_doors(art,SPECTRAL)


def _hotel_galleries(art,p):
    c=SceneryCanvas(art)
    # Entire gallery with true alpha openings, columns and rails on one card.
    c.rect(0,.302,1,.370,p['shadow'])
    c.rail(.348,.016,p['wall'],p['trim'],p['shadow'])
    c.rect(0,.37,1,.657,p['wall'])
    for i in range(4):
        x=(i+.5)/4
        _arch(c,x,.393,.188,.657,(0,0,0,0))
        for j in range(19):
            a=j*math.pi/18
            c.line([(x+.099*math.cos(a),.487-.099*math.sin(a)),
                    (x+.111*math.cos(a),.487-.111*math.sin(a))],p['shadow'],.0016)
        c.line([(x-.10,.487),(x-.10,.657)],p['shadow'],.003)
        c.line([(x+.10,.487),(x+.10,.657)],p['trim'],.003)
    c.rail(.644,.016,p['wall'],p['trim'],p['shadow'])
    for i in range(24):
        x=(i+.5)/24
        c.line([(x,.605),(x,.644)],p['shadow'],.004)
        c.oval(x,.624,.004,.008,p['brass'])
    c.rail(.597,.008,p['brass'],p['trim'],p['shadow'])
    return _finish(art,c,'hotel gallery')


def math_hotel_galleries(art):
    return _hotel_galleries(art,HOTEL)


def math_spectral_galleries(art):
    return _hotel_galleries(art,SPECTRAL)


def math_undercroft_mosaics(art):
    c=SceneryCanvas(art)
    p=UNDERCROFT
    body=mix(p['stone'],p['stone_dark'],.32)
    c.rect(0,.265,1,.416,body)
    c.rail(.281,.010,p['stone'],p['lit'],p['stone_dark'])
    c.rail(.351,.010,p['stone'],p['lit'],p['stone_dark'])
    # Two staggered rows of regular hex tiles, terminating before wrap edges.
    r=.0115
    for i in range(54):
        x=.040+i*1.5*r
        for j in range(2):
            yy=.304+(j+.5*(i%2))*math.sqrt(3)*r
            _hex(c,x,yy,r*.94,p['tile_gold'] if (i+2*j)%5==0 else p['tile'])
    for i in range(5):
        x=(i+.5)/5
        c.rect(x-.014,.416,x+.014,1,body)
        c.rect(x-.022,.395,x+.022,.425,p['stone'])
        c.rect(x-.018,.628,x+.018,.649,p['stone'])
        c.line([(x-.008,.427),(x-.008,1)],mix(body,p['lit'],.42),.003)
    return _finish(art,c,'undercroft tessellation')
