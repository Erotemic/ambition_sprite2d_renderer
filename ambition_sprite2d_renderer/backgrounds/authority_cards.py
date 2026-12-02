"""Composable capital scenery for the Gate Authority.

Keep the plaza and hall gate-free: gates are placed game objects.
All cards are repeatable scenery, not traversal geometry or machinery.
"""
from __future__ import annotations

import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .authority import HALL, PLAZA, _triangle
from .parts import cumulus

P = PLAZA
H = HALL
STONE = (198, 193, 213)
LIGHT = (235, 230, 237)
SHADE = (139, 144, 178)
STEEL = H['steel']
GOLD = P['gold']
NAVY = P['navy']
EMPTY = (0, 0, 0, 0)


def _finish(art, canvas, tag):
    layer = canvas.layer()
    art.grain(layer, tag, 1.1)
    return layer


def _apex(c, x, y, r, color=GOLD):
    points = _triangle(x, y, r)
    c.line(points + [points[0]], color, r * .21)


def _flag(c, x, top, height, width):
    c.rect(x-width*.65, top-.004, x+width*.65, top+.002, GOLD)
    c.poly([(x-width/2,top),(x+width/2,top),(x+width/2,top+height),
            (x,top+height-width*.45),(x-width/2,top+height)], NAVY)
    c.line([(x-width*.38,top+.005),(x-width*.38,top+height-.013)],
           (82,96,149), .0018)
    _apex(c, x, top+height*.42, width*.30)


def _daylight(art):
    layer = art.opaque(art.ramp([(0,P['top']),(.27,P['high']),
        (.52,P['mid']),(.70,P['low']),(1,P['haze'])]))
    edge = smoothstep(.025,.13,art.u)*smoothstep(.975,.87,art.u)
    clouds = cumulus(art,'capital clouds',.38,.10,3.2,.38,
                     P['cloud'],P['cloud_shade'])
    clouds[:,:,3] *= edge*.87
    layer = art.over(layer, clouds)
    art.grain(layer,'daylight',1.1)
    return layer


def authority_clear_day(art):
    return _daylight(art)


def _tower(c, x, foot, w, h, style, color=STONE, far=False):
    l,r=x-w/2,x+w/2
    top=foot-h
    shadow=mix(color,SHADE,.60); light=mix(color,LIGHT,.70)
    c.rect(l,top,r,foot,shadow)
    c.rect(l+.002,top,r-w*.21,foot,color)
    c.rect(l+.003,top+.008,l+w*.16,foot,light)
    # Distinct crown families, not just repeated rectangular towers.
    if style==0:
        c.poly([(l-.005,top),(x,top-w*.85),(r+.005,top)],shadow)
        c.poly([(l-.005,top),(x,top-w*.85),(x,top)],light)
        c.oval(x,top-w*.85,.003,.004,GOLD)
    elif style==1:
        # Semicircular domes meet the roofline rather than bulging below it.
        angles=np.linspace(math.pi,math.tau,35)
        c.poly([(x+w*.51*math.cos(a),top+w*.55*math.sin(a)) for a in angles],shadow)
        c.poly([(x-w*.075+w*.38*math.cos(a),top+w*.47*math.sin(a)) for a in angles],light)
        c.rect(l,top,r,top+.008,color)
        c.rect(x-.0015,top-w*.68,x+.0015,top-w*.47,GOLD)
    else:
        c.rect(l+w*.13,top-w*.30,r-w*.13,top,light)
        c.rect(l+w*.27,top-w*.49,r-w*.27,top-w*.30,shadow)
        c.rect(l+w*.23,top-w*.32,r-w*.23,top-w*.27,GOLD)
    c.rect(l-.002,top+.008,r+.002,top+.012,light)
    c.rect(l-.003,foot-.010,r+.003,foot,shadow)
    for y in np.arange(top+.024,foot-.018,.031 if far else .044):
        for xx in (x-w*.21,x+w*.12):
            c.rect(xx-w*.08,y,xx+w*.08,y+.016, (126,143,176))
            c.rect(xx-w*.06,y+.002,xx+w*.025,y+.013, P['slit'])
        c.line([(l+.002,y+.022),(r-.003,y+.022)],shadow,.001)


def authority_ivory_towers(art):
    c=SceneryCanvas(art)
    # Broad continuous platform ensures the city has a common foundation.
    c.rect(-.02,.649,1.02,1,(169,175,202))
    for x,w,h,style in ((.09,.076,.163,1),(.183,.071,.223,0),
        (.285,.105,.125,2),(.423,.083,.278,0),(.54,.09,.186,1),
        (.65,.060,.245,2),(.74,.076,.139,1),(.85,.097,.214,0),(.934,.037,.143,2)):
        _tower(c,x,.657,w,h,style,(188,194,220),True)
    # Alternating blind arches and terraces along the common podium.
    for x in (.14,.24,.37,.48,.58,.70,.81,.90):
        c.oval(x,.654,.018,.014,(137,151,184))
        c.rect(x-.018,.654,x+.018,.683,(137,151,184))
        c.rect(x-.012,.654,x+.012,.677,(164,177,205))
    c.rail(.682,.010,(181,185,209),LIGHT,SHADE)
    return _finish(art,c,'ivory city')


def authority_city_window_view(art):
    """City scenery behind the window card without occupying another slot."""
    city=authority_ivory_towers(art)
    # Cool and lighten the vista, preserving its silhouette and transparency.
    art.tint(city, city[:,:,3], P['haze'], .28)
    return art.over(_daylight(art), city)


def authority_floating_islands(art):
    c=SceneryCanvas(art)
    for x,y,w,h,styles in ((.18,.414,.22,.10,(0,1)),
                            (.47,.560,.28,.145,(2,0,1)),
                            (.79,.393,.24,.127,(1,2))):
        l,r=x-w/2,x+w/2
        points=[(l,y),(l+w*.12,y-h*.09),(r-w*.1,y-h*.07),(r,y),
                (x+w*.30,y+h*.36),(x+w*.08,y+h*.91),(x-w*.08,y+h),
                (x-w*.29,y+h*.51)]
        c.poly(points,(139,133,164))
        c.poly([(l,y),(x-w*.13,y),(x+w*.08,y+h*.91),
                (x-w*.08,y+h),(x-w*.29,y+h*.51)],(178,169,190))
        c.poly([(x-w*.13,y),(r,y),(x+w*.30,y+h*.36),
                (x+w*.08,y+h*.91),(x+w*.08,y+h*.32)],(111,117,153))
        c.poly([(l,y),(l+w*.12,y-h*.09),(r-w*.1,y-h*.07),(r,y),
                (x+w*.22,y+.012),(x-w*.28,y+.012)],(139,170,137))
        for k,style in enumerate(styles):
            u=x+w*(.24*(k-(len(styles)-1)/2))
            _tower(c,u,y,w*.16,w*(.24+.09*(k%2)),style,(206,209,225),True)
        # Water starts at a stone spillway and falls in tapered ribbons.
        u=x+w*.34; f=w*.60
        c.rect(u-.013,y-.004,u+.014,y+.007,(190,200,220))
        c.poly([(u-.009,y+.004),(u+.010,y+.004),(u+.006,y+f*.78),
                (u-.005,y+f)],(188,221,245))
        c.line([(u-.004,y+.007),(u-.001,y+f*.70)],(233,246,252),.003)
        for k in range(3):
            c.oval(u+.003*(k-1),y+f*(.82+.085*k),.0025,.007,(206,230,246))
    return _finish(art,c,'island masonry')


def _bridge(c, deck, foot, span_count, transit=False):
    body=(178,180,202) if transit else STONE
    for k in range(span_count):
        l=k/span_count;r=(k+1)/span_count;x=(l+r)/2
        c.rect(l,deck,r,foot,body)
        # The opening is carved out of a single continuous deck and piers.
        half=(r-l)*.37; spring=deck+half+.045
        c.oval(x,spring,half+.009,half+.018,SHADE)
        c.rect(x-half-.009,spring,x+half+.009,foot,SHADE)
        c.oval(x,spring,half,half+.008,EMPTY)
        c.rect(x-half,spring,x+half,foot+.005,EMPTY)
        for f in (.20,.43,.66):
            yy=spring+(foot-spring)*f
            for a,b in ((l+.003,x-half-.010),(x+half+.010,r-.003)):
                if a<b:c.line([(a,yy),(b,yy)],SHADE,.0015)
        # Raised voussoirs follow the arch; no details drawn over the opening.
        for ang in np.linspace(math.pi,2*math.pi,11)[1:-1]:
            p0=(x+(half+.002)*math.cos(ang),spring+(half+.010)*math.sin(ang))
            p1=(x+(half+.009)*math.cos(ang),spring+(half+.018)*math.sin(ang))
            c.line([p0,p1],LIGHT,.0015)
        if k and not transit:
            _flag(c,l,deck+.040,.095,.025)
    c.rail(deck,.025,body,LIGHT,SHADE)
    c.rail(deck-.012,.005,STEEL,GOLD,SHADE)
    for k in range(1,span_count*5):
        x=k/(span_count*5)
        c.rect(x-.002,deck-.012,x+.002,deck,STEEL)


def authority_civic_bridges(art):
    c=SceneryCanvas(art)
    _bridge(c,.505,.790,5)
    return _finish(art,c,'civic bridge')


def authority_transit_viaduct(art):
    """A continuous guideway without a permanently painted moving train."""
    c=SceneryCanvas(art)
    _bridge(c,.56,.82,4,True)
    c.rail(.542,.012,(109,124,163),(197,206,230),(74,88,126))
    c.rail(.534,.005,(179,190,216),LIGHT,STEEL)
    for x in (.17,.51,.82):
        c.rect(x-.003,.439,x+.003,.533,STEEL)
        c.rect(x-.009,.439,x+.009,.457,NAVY)
        c.oval(x,.448,.005,.005,(116,211,222))
        c.rect(x-.012,.531,x+.012,.54,GOLD)
    return _finish(art,c,'rail viaduct')


def authority_plaza_gardens(art):
    c=SceneryCanvas(art);rng=art.rand('plaza plantings')
    for x,w,h in ((.19,.25,.14),(.52,.14,.10),(.81,.22,.16)):
        y=.665;l=x-w/2;r=x+w/2
        c.poly([(l,y-.036),(r,y-.036),(r-.010,y+.004),(l+.010,y+.004)],STONE)
        c.rect(l-.003,y-.038,r+.003,y-.027,LIGHT)
        c.rect(l+.013,y-.022,r-.013,y-.016,SHADE)
        # Interlocking clusters rather than a row of isolated ellipses.
        for k in range(12):
            u=l+.019+(w-.038)*k/11
            v=y-.052-rng.uniform(0,.008)
            c.oval(u,v,w*.10,.025,(101,141,123))
        for k in range(28):
            u=rng.uniform(l+.023,r-.023)
            v=y-.058-rng.uniform(0,.021)
            color=rng.choice([(113,151,122),(128,164,130),(151,179,144)])
            c.oval(u,v,rng.uniform(.008,.018),rng.uniform(.008,.014),color)
            c.line([(u-.006,v),(u,v-.003),(u+.005,v)],(168,191,155),.0014)
        # Small blooming ornamental trees planted in the raised beds.
        if w>.18:
            top=y-h
            c.line([(x,y-.048),(x-.006,top+.021),(x+.013,top-.006)],(116,100,118),.008)
            for k in range(11):
                a=rng.uniform(0,math.tau);rr=rng.uniform(.014,.053)
                u=x+rr*math.cos(a);v=top+rr*.55*math.sin(a)
                c.line([(x-.006,top+.021),(u,v)],(124,109,130),.0035)
                c.oval(u,v,.024,.019,rng.choice([(214,159,183),(232,184,202),(247,206,219)]))
                for _ in range(3):
                    c.oval(u+rng.uniform(-.014,.014),v+rng.uniform(-.011,.011),.004,.003,(249,224,230))
    for x in (.365,.648):
        y=.665;top=.436
        c.rect(x-.004,top,x+.004,y,STEEL)
        c.rect(x-.008,y-.018,x+.008,y,GOLD)
        c.line([(x,top+.018),(x+.034,top+.009),(x+.045,top+.018)],STEEL,.005)
        c.oval(x+.045,top+.024,.010,.013,GOLD)
        c.oval(x+.045,top+.024,.006,.010,P['lamp'])
        _flag(c,x-.019,top+.043,.104,.028)
        c.rect(x-.041,top+.040,x+.004,top+.044,STEEL)
    return _finish(art,c,'plaza beds')


def _wall(art):
    c=SceneryCanvas(art)
    c.rect(0,0,1,1,H['wall'])
    c.rail(.32,.021,H['wall_light'],(249,239,220),H['wall_dark'])
    c.rail(.71,.038,(169,171,187),H['wall_light'],(121,124,152))
    for k in range(9):
        y=.35+k*.041
        c.line([(0,y),(1,y)],(200,187,172),.0015)
        for j in range(1,9):
            x=(j+(k%2)*.5)/9
            c.line([(x,y),(x,y+.040)],(205,192,177),.0012)
    return c


def authority_cream_wall(art):
    return _finish(art,_wall(art),'hall stone')


def authority_window_gallery(art):
    c=_wall(art)
    for x in (.165,.50,.835):
        half=.119;top=.412;foot=.695
        c.oval(x,top,half+.012,half*.94+.013,H['wall_dark'])
        c.rect(x-half-.012,top,x+half+.012,foot,H['wall_dark'])
        c.oval(x,top,half,half*.94,EMPTY)
        c.rect(x-half,top,x+half,foot-.009,EMPTY)
        c.rect(x-.003,top-half*.94,x+.003,foot-.009,STEEL)
        for y in (.49,.59):c.rect(x-half,y,x+half,y+.004,STEEL)
        c.rect(x-half-.014,foot-.008,x+half+.014,foot+.007,LIGHT)
        # Fanlight tracery stays within the aperture.
        for u in (-.07,.07):
            c.line([(x,top),(x+u,top-.088)],STEEL,.0028)
    for x in (.333,.667):
        _flag(c,x,.383,.16,.043)
    return _finish(art,c,'windowed stone')


def authority_concourse_columns(art):
    c=SceneryCanvas(art)
    c.rail(.300,.027,STEEL,(157,170,198),NAVY)
    for x in (.09,.42,.75,.92):
        c.rect(x-.014,.31,x+.014,.78,STEEL)
        c.rect(x-.011,.31,x-.004,.78,(133,149,184))
        for y in (.347,.712):
            c.rect(x-.019,y,x+.019,y+.013,GOLD)
            c.rect(x-.016,y+.002,x+.016,y+.004,(255,221,147))
        c.rect(x-.024,.757,x+.024,.78,NAVY)
        c.rect(x-.023,.757,x+.023,.762,LIGHT)
    for x in (.25,.59,.84):
        c.rect(x-.0018,.327,x+.0018,.412,STEEL)
        c.oval(x,.420,.019,.014,STEEL)
        c.oval(x,.422,.015,.011,H['lamp'])
        c.rect(x-.012,.408,x+.012,.414,GOLD)
    return _finish(art,c,'concourse columns')


def _crate(c,x,y,w,h,base):
    c.rect(x,y,x+w,y+h,(97,101,126))
    c.rect(x+.002,y+.002,x+w-.004,y+h-.003,base)
    c.rect(x+w*.13,y+.002,x+w*.20,y+h-.002,GOLD)
    c.rect(x+w*.80,y+.002,x+w*.87,y+h-.002,GOLD)
    c.rect(x+w*.31,y+h*.17,x+w*.70,y+h*.40,(230,219,187))
    c.line([(x+w*.35,y),(x+w*.35,y-.007),(x+w*.65,y-.007),(x+w*.65,y)],(92,94,115),.003)
    c.line([(x+w*.36,y+h*.26),(x+w*.63,y+h*.26)],SHADE,.0015)


def authority_baggage_conveyor(art):
    c=SceneryCanvas(art)
    # Carrying belt, enclosed return and supported legs share one card.
    c.rail(.61,.023,(87,100,131),(156,169,191),NAVY)
    c.rail(.636,.019,(126,142,171),LIGHT,STEEL)
    for x in (.12,.36,.62,.89):
        c.rect(x-.006,.655,x+.006,.79,STEEL)
        c.line([(x,.733),(x+.046,.653)],STEEL,.004)
        c.rect(x-.019,.777,x+.019,.79,GOLD)
    for x in np.arange(.028,.986,.032):
        c.oval(float(x),.645,.006,.006,(182,193,212))
        c.oval(float(x),.645,.002,.002,NAVY)
    for x,w,h,color in ((.10,.064,.048,(152,104,81)),(.19,.043,.071,(110,134,163)),
                         (.39,.081,.044,(186,145,97)),(.55,.056,.052,(108,149,143)),
                         (.75,.070,.067,(146,116,155)),(.86,.044,.039,(157,119,82))):
        _crate(c,x,.609-h,w,h,color)
    # Overhead service rail and suspended baggage gripper, parked.
    c.rail(.365,.019,STEEL,LIGHT,NAVY)
    x=.55
    c.rect(x-.027,.384,x+.027,.405,(149,165,195))
    c.rect(x-.003,.405,x+.003,.479,STEEL)
    c.oval(x,.480,.012,.009,GOLD)
    c.line([(x-.008,.481),(x-.023,.500),(x-.014,.516)],STEEL,.006)
    c.line([(x+.008,.481),(x+.023,.500),(x+.014,.516)],STEEL,.006)
    return _finish(art,c,'baggage hall')


def authority_manifest_counters(art):
    c=SceneryCanvas(art)
    for x,w,h in ((.21,.26,.132),(.56,.24,.12),(.85,.18,.14)):
        l,r=x-w/2,x+w/2;y=.68;top=y-h
        c.rect(l,top,r,y,(130,143,173))
        c.rect(l+.009,top+.019,r-.009,y-.012,(189,190,205))
        for k in range(2):
            a=l+.022+k*(w-.044)/2;b=a+(w-.044)/2-.011
            c.rect(a,top+.035,b,y-.022,SHADE)
            c.rect(a+.003,top+.038,b-.003,y-.025,(220,215,219))
        c.rect(l-.007,top-.010,r+.007,top+.007,NAVY)
        c.rect(l-.007,top-.010,r+.007,top-.006,GOLD)
        # Open trays, paper stacks, desk lamps; no mirrored writing.
        c.rect(x-.067,top-.025,x-.019,top-.010,STEEL)
        c.rect(x-.062,top-.023,x-.024,top-.013,(237,229,207))
        c.rect(x+.035,top-.020,x+.067,top-.010,(115,130,164))
        c.line([(x+.052,top-.020),(x+.052,top-.067),(x+.029,top-.067)],STEEL,.004)
        c.poly([(x+.014,top-.067),(x+.041,top-.067),(x+.048,top-.054),(x+.007,top-.054)],GOLD)
        c.rect(x+.012,top-.054,x+.042,top-.051,H['lamp'])
        _apex(c,x,top+.075,.013)
    return _finish(art,c,'manifest furniture')


def authority_address_archives(art):
    c=SceneryCanvas(art);rng=art.rand('address cabinets')
    for x,w,h,style in ((.145,.17,.24,0),(.35,.15,.20,1),(.56,.22,.26,0),(.84,.20,.22,1)):
        l,r=x-w/2,x+w/2;foot=.697;top=foot-h
        c.rect(l,top,r,foot,STEEL)
        c.rect(l+.003,top+.004,r-.003,foot-.007,(151,164,191))
        c.rect(l-.004,top-.009,r+.004,top+.003,NAVY)
        c.rect(l-.004,top-.009,r+.004,top-.005,GOLD)
        if style==0:
            for row in range(5):
                y=top+.012+row*(h-.024)/5
                for col in range(2):
                    a=l+.008+col*(w-.016)/2;b=a+(w-.016)/2-.004
                    c.rect(a,y,b,y+(h-.024)/5-.004,(190,196,211))
                    c.rect((a+b)/2-.012,y+.008,(a+b)/2+.012,y+.017,(230,218,181))
                    c.rect((a+b)/2-.011,y+.020,(a+b)/2+.011,y+.024,STEEL)
        else:
            for row in range(4):
                y=top+.014+row*(h-.023)/4;dy=(h-.023)/4
                c.rect(l+.007,y,r-.007,y+dy-.006,NAVY)
                u=l+.010
                while u<r-.019:
                    bw=min(r-.009-u,rng.uniform(.009,.018))
                    c.rect(u,y+.005,u+bw-.002,y+dy-.009,rng.choice([(206,188,145),(117,138,178),(173,127,139)]))
                    c.rect(u+.002,y+.009,u+bw-.004,y+.013,GOLD)
                    u+=bw
        c.rect(l-.004,foot-.009,r+.004,foot,STEEL)
    return _finish(art,c,'address archive')
