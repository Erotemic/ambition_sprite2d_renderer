"""Repeating Science scenery, without the landmark elevator or reactor.

The Eureka campus uses its established sandstone, brick and glazed steel
palette. Instrument rooms use the laboratory's cool steel palette. Apparatus
is decorative scenery; active experiments and named structures stay props.
All horizontal infrastructure and its supports share a single depth card.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .artkit import mix
from .eureka import PAL
from .interiors import LAB, ALARM

STEEL = (48, 86, 101)
EDGE = (91, 137, 148)
SHADOW = (24, 46, 61)
GLASS = (74, 120, 132)
AMBER = (191, 151, 92)
TEAL = (104, 184, 174)


def _finish(art, canvas, tag, grain=.7):
    layer = canvas.layer()
    art.grain(layer, tag, grain)
    return layer


def _curve(fn, n=160):
    # Flat edge shoulders make both direct and mirrored repeat geometry match.
    def sample(x):
        t = min(1., max(0., (min(x, 1-x)-.025)/.045))
        return fn(0) + (fn(x)-fn(0))*t*t*(3-2*t)
    return [(i/n, sample(i/n)) for i in range(n+1)]


def _ground(c, fn, color):
    c.poly(_curve(fn) + [(1, 1), (0, 1)], color)


def _rim(c, x, y, w, h, body, light=EDGE, dark=SHADOW):
    c.rect(x, y, x+w, y+h, dark)
    c.rect(x+.002, y+.002, x+w-.002, y+h-.002, body)
    c.line([(x+.003,y+h-.004),(x+.003,y+.003),(x+w-.004,y+.003)],light,.0015)


def _pipe(c, points, width=.009, color=STEEL):
    c.line(points, SHADOW, width+.004)
    c.line(points, color, width)
    c.line([(x-.001,y-.002) for x,y in points], EDGE, width*.18)


def _bolts(c, x, y, w, h, color=EDGE):
    for xx in (x+.004,x+w-.004):
        for yy in (y+.004,y+h-.004):
            c.oval(xx,yy,.0013,.0013,color)


def eureka_open_day(art):
    # A landmark-free, continuous sky. Periodic cloud banks, not a sun disc.
    layer = art.opaque(art.ramp([(0,PAL['top']),(.35,PAL['mid']),(.55,PAL['low']),(1,(181,204,204))]))
    from .parts import cumulus
    clouds = cumulus(art, 'eureka fair banks', .36,.085,5.0,.45,(242,248,251),(173,195,222))
    # Keep the published wrap free of a clipped individual cloud.
    art.fade(clouds, art.u*(1-art.u)*4)
    layer = art.over(layer,clouds)
    art.grain(layer,'eureka day',.65)
    return layer


def _campus_foot(x):
    return .596 + .014*math.cos(math.tau*x) + .008*math.sin(2*math.tau*x)


def _institute(c, x, foot, w, h, brick):
    y=foot-h
    body=(162,112,100) if brick else (190,182,157)
    dark=(123,90,84) if brick else (150,151,140)
    trim=(195,163,139) if brick else (215,205,181)
    c.rect(x,y,x+w,foot+.009,body)
    c.rect(x,y,x+w,y+.008,trim)
    c.rect(x-.004,y-.008,x+w+.004,y, (102,119,133))
    if w > .17:
        # Central pediment and projecting cornice, read from the same elevation.
        c.poly([(x+w*.23,y-.009),(x+w*.50,y-.038),(x+w*.77,y-.009)],(131,146,151))
        c.line([(x+w*.20,y-.008),(x+w*.50,y-.041),(x+w*.80,y-.008)],(97,116,131),.005)
        c.rect(x+w*.23,y-.010,x+w*.77,y+.003,trim)
    elif brick:
        c.poly([(x,y-.008),(x+w*.20,y-.028),(x+w*.78,y-.028),(x+w,y-.008)],(109,123,136))
        c.line([(x+w*.20,y-.028),(x+w*.78,y-.028)],(142,154,159),.003)
    c.rect(x+.008,foot-.008,x+w-.008,foot+.009,dark)
    floors = 3 if h>.10 else 2
    cols=max(3,round(w/.026))
    for j in range(floors):
        yy=y+.015+j*(h-.030)/floors
        for i in range(cols):
            xx=x+.012+i*(w-.024)/cols
            ww=(w-.024)/cols*.57
            hh=(h-.030)/floors*.68
            c.rect(xx-.002,yy-.002,xx+ww+.002,yy+hh+.002,trim)
            c.rect(xx,yy,xx+ww,yy+hh,(101,135,151))
            c.line([(xx+ww*.52,yy),(xx+ww*.52,yy+hh)],(171,186,180),.001)
        c.line([(x,yy-.006),(x+w,yy-.006)],dark,.001)
    for i in range(5):
        xx=x+.01+i*(w-.02)/4
        c.line([(xx,y+.009),(xx,foot-.01)],trim,.0013)
    if brick:
        for j in range(1,int(h/.009)):
            yy=y+j*.009
            c.line([(x+.002,yy),(x+w-.002,yy)],mix(body,dark,.35),.0008)


def _campus_tree(c,rng,x,y,h):
    c.line([(x,y),(x-.003,y-h*.72)],(97,111,87),.004)
    for i in range(13):
        dx=rng.uniform(-.25,.25)*h
        dy=rng.uniform(.52,.86)*h
        r=rng.uniform(.14,.24)*h
        c.oval(x+dx,y-dy,r,r*.86,(106+rng.randrange(17),145+rng.randrange(18),105))
    c.oval(x-h*.11,y-h*.84,h*.17,h*.13,(144,174,115))


def eureka_institute_district(art):
    c=SceneryCanvas(art);rng=art.rand('institute district')
    _ground(c,lambda x:.515+.022*math.cos(math.tau*x)+.014*math.sin(math.tau*x*3),(147,178,153))
    _ground(c,_campus_foot,(116,156,112))
    for x,w,h,brick in ((.035,.15,.080,True),(.22,.105,.116,False),(.39,.20,.095,False),(.68,.105,.078,True),(.82,.14,.119,True)):
        _institute(c,x,_campus_foot(x+w/2),w,h,brick)
    for x in (.068,.205,.354,.615,.65,.80,.939):
        _campus_tree(c,rng,x,_campus_foot(x)+.01,rng.uniform(.045,.077))
    return _finish(art,c,'campus stone')


def _dish(c, x, y, s, direction):
    # Open parabolic antenna on a bolted azimuth mount; no beam/effects.
    c.rect(x-s*.15,y-s*.72,x+s*.15,y,(95,119,132))
    c.poly([(x-s*.39,y),(x+s*.39,y),(x+s*.23,y-s*.13),(x-s*.23,y-s*.13)],(91,111,124))
    cx=x;cy=y-s*.78
    a=direction*.48
    def pos(u,v):
        return cx+s*(u*math.cos(a)-v*math.sin(a)),cy+s*(u*math.sin(a)+v*math.cos(a))
    rim=[pos(t, .32*t*t-.19) for t in [i/20 for i in range(-20,21)]]
    pivot=pos(0,.025)
    c.line([(x,y-s*.69),pivot,pos(0,-.19)],(95,119,132),s*.17)
    c.oval(*pivot,s*.11,s*.11,(113,144,151))
    c.line(rim,(91,116,131),s*.13)
    c.line(rim,(179,199,198),s*.065)
    focus=pos(0,-.55)
    for t in (-.8,.8):
        c.line([pos(t,.32*t*t-.19),focus],(113,144,151),s*.027)
    c.oval(*focus,s*.06,s*.06,(190,159,103))


def eureka_instrument_yards(art):
    c=SceneryCanvas(art)
    foot=lambda x:.642+.009*math.cos(math.tau*x)
    _ground(c,foot,(91,138,97))
    for x,s,d in ((.13,.068,-1),(.36,.055,1),(.73,.091,-1),(.92,.044,1)):
        _dish(c,x,foot(x),s,d)
    for x,w in ((.235,.067),(.52,.10),(.81,.041)):
        y=foot(x);_rim(c,x,y-.047,w,.047,(132,154,157),(190,202,190),(76,109,118))
        c.rect(x+.006,y-.034,x+w-.006,y-.025,(87,129,145))
        c.line([(x+w*.65,y-.047),(x+w*.65,y-.073)],(83,107,121),.003)
        c.oval(x+w*.65,y-.074,.006,.0024,(160,180,184))
    c.rail(.665,.018,(136,152,131),(166,179,151),(99,125,107))
    return _finish(art,c,'yard')


def eureka_glass_laboratories(art):
    c=SceneryCanvas(art);rng=art.rand('glass laboratories')
    _ground(c,lambda x:.680+.008*math.cos(math.tau*x),(93,139,98))
    for x,w,h in ((.035,.246,.135),(.338,.16,.107),(.58,.19,.15),(.817,.14,.082)):
        foot=.690;y=foot-h
        c.rect(x,y,x+w,foot,(112,158,170))
        teeth=max(2,round(w/.048))
        for i in range(teeth):
            a=x+i*w/teeth;b=x+(i+1)*w/teeth
            c.poly([(a,y),(b,y-.025),(b,y)],(159,196,202))
            c.line([(a,y),(b,y-.025),(b,y)],(95,127,140),.0035)
        count=max(4,round(w/.023))
        for i in range(count):
            xx=x+i*w/count
            c.rect(xx+.004,y+.007,xx+w/count-.004,foot-.018,(rng.randrange(120,148),rng.randrange(166,182),188))
            c.line([(xx+.006,y+.010),(xx+w/count-.006,foot-.032)],(169,200,205),.002)
            c.line([(xx,y),(xx,foot)],(88,123,138),.004)
        for yy in (y,y+h*.44,foot-.019,foot):
            c.line([(x,yy),(x+w,yy)],(90,124,137),.004)
        c.rect(x+w*.45,foot-.054,x+w*.56,foot,(74,105,116))
    return _finish(art,c,'glass annex')


def _lab_wall(art, alarm):
    p=ALARM if alarm else LAB
    c=SceneryCanvas(art)
    # Solid wall, differently sized access panels, illuminated ceiling strips.
    colors = ((39,45,66),(51,58,78),(27,32,49)) if alarm else ((47,83,96),(58,98,108),(28,53,66))
    wall,light,dark=colors
    c.rect(0,0,1,1,wall)
    c.rect(0,.29,1,.70,mix(wall,light,.45))
    for y,h in ((.20,.019),(.31,.012),(.70,.024),(.81,.014)):
        c.rail(y,h,dark,light,dark)
    for x,w in ((.037,.17),(.249,.095),(.386,.23),(.664,.13),(.825,.135)):
        for y,h in ((.058,.13),(.344,.30),(.735,.067)):
            _rim(c,x,y,w,h,wall,light,dark);_bolts(c,x,y,w,h,light)
        c.rect(x+.013,.37,x+w-.013,.424,dark)
        for i in range(5):
            yy=.376+i*.008
            c.line([(x+.018,yy),(x+w-.018,yy)],light,.002)
    for x,w in ((.045,.11),(.32,.19),(.63,.125),(.86,.095)):
        c.rect(x,.245,x+w,.26,dark)
        c.rect(x+.004,.248,x+w-.004,.257,(164,82,78) if alarm else (149,189,183))
    if alarm:
        for x in (.10,.405,.69,.905):
            c.rect(x-.012,.318,x+.012,.331,dark)
            c.rect(x-.008,.320,x+.008,.327,(190,91,85))
    layer=_finish(art,c,'lab shell')
    for x in (.10,.405,.69,.905):
        art.light(layer,art.spot(x,.33 if alarm else .26,.11,2.4),p['glow'],.24 if alarm else .11)
    return layer


def science_lab_wall(art):
    return _lab_wall(art,False)


def science_alarm_wall(art):
    return _lab_wall(art,True)


def _vessel(c,x,y,w,h):
    foot=y+h
    c.rect(x+w*.17,y+w*.15,x+w*.83,foot-.012,SHADOW)
    c.oval(x+w/2,y+w*.23,w*.40,w*.23,SHADOW)
    c.rect(x+w*.10,y+w*.23,x+w*.90,foot-.025,STEEL)
    c.oval(x+w/2,y+w*.23,w*.40,w*.23,EDGE)
    c.oval(x+w/2,y+w*.23,w*.34,w*.17,STEEL)
    c.rect(x+w*.25,y+w*.30,x+w*.35,foot-.035,(74,115,126))
    for yy in (y+w*.32,foot-.042):
        c.rect(x+w*.08,yy,x+w*.92,yy+.006,EDGE)
    for xx in (x+w*.19,x+w*.73):
        c.rect(xx,foot-.026,xx+.006,foot,SHADOW)
    _pipe(c,[(x+w*.5,y+w*.05),(x+w*.5,y-.022)],.007)
    _rim(c,x+w*.59,y+h*.40,w*.23,.024,SHADOW)
    c.rect(x+w*.63,y+h*.40+.005,x+w*.77,y+h*.40+.010,TEAL)


def science_cooling_banks(art):
    c=SceneryCanvas(art)
    for y in (.322,.347):
        c.rail(y,.012,STEEL,EDGE,SHADOW)
    for x,w,h in ((.035,.09,.214),(.151,.061,.155),(.29,.103,.195),(.44,.075,.12),(.575,.12,.225),(.75,.075,.18),(.866,.10,.136)):
        y=.685-h
        _pipe(c,[(x+w*.5,.355),(x+w*.5,y-.022)],.008)
        if w < .085 and h < .18:
            _pipe(c,[(x+w*.5,y-.025),(x+w*.5,y+.002)],.008)
            _rim(c,x+.006,y,w-.012,h-.012,STEEL)
            for k in range(6):
                yy=y+.025+k*(h-.06)/6
                c.rect(x+.013,yy,x+w-.013,yy+.005,SHADOW)
                c.line([(x+.014,yy),(x+w-.014,yy)],EDGE,.001)
            for xx in (x+w*.22,x+w*.68):
                c.rect(xx,.674,xx+.006,.685,SHADOW)
            c.oval(x+w*.5,y+.014,.006,.006,EDGE)
            c.line([(x+w*.5,y+.014),(x+w*.5+.003,y+.012)],SHADOW,.001)
        else:
            _vessel(c,x,y,w,h)
    c.rail(.687,.012,STEEL,EDGE,SHADOW)
    return _finish(art,c,'cooling tanks')


def _bench(c,x,w,y=.591):
    c.rect(x,y,x+w,y+.012,SHADOW)
    c.rect(x,y,x+w,y+.004,EDGE)
    for xx in (x+.012,x+w-.019):
        c.rect(xx,y+.012,xx+.007,.705,STEEL)
    c.rect(x+.014,y+.054,x+w-.014,y+.063,STEEL)


def _screen(c,x,y,w,h,signal):
    _rim(c,x,y,w,h,(38,68,82));c.rect(x+.006,y+.006,x+w-.006,y+h-.006,(25,49,61))
    points=[(x+.009+(w-.018)*i/24,y+h*.52+h*.22*math.sin(i*signal)*math.sin(i*math.pi/24)) for i in range(25)]
    c.line(points,TEAL,.0015)
    c.rect(x+w*.44,y+h,x+w*.57,y+h+.015,STEEL)


def science_instrument_benches(art):
    c=SceneryCanvas(art);rng=art.rand('instrument benches')
    for x,w in ((.045,.17),(.275,.22),(.58,.14),(.77,.185)):
        y=.59;_bench(c,x,w,y)
        _screen(c,x+.014,y-.073,.063,.053,rng.uniform(.4,.9))
        # Retort stand and glass flasks with a visible liquid meniscus.
        cx=x+w*.65;c.line([(cx,y-.095),(cx,y)],EDGE,.003)
        c.line([(cx-.028,y-.070),(cx+.021,y-.070)],EDGE,.003)
        c.rect(cx-.021,y-.069,cx-.016,y-.032,(104,155,157))
        c.poly([(cx-.022,y-.036),(cx-.008,y-.036),(cx+.005,y-.006),(cx-.039,y-.006)],(91,144,148))
        c.poly([(cx-.03,y-.018),(cx-.001,y-.018),(cx+.004,y-.008),(cx-.038,y-.008)],(113,163,151))
        for j in range(3):
            xx=x+w*.84+j*.007
            c.rect(xx,y-.025,xx+.004,y-.003,(126,174,174))
        c.rect(x+.014,y+.017,x+.065,y+.046,STEEL)
        c.line([(x+.026,y+.026),(x+.054,y+.026)],EDGE,.002)
    return _finish(art,c,'analytical benches')


def science_optical_bays(art):
    c=SceneryCanvas(art)
    for x,w,angle in ((.041,.26,0),(.375,.25,1),(.72,.235,2)):
        y=.61;_bench(c,x,w,y)
        c.rect(x+.009,y-.015,x+w-.009,y,(69,96,110))
        for i in range(10):
            c.oval(x+.018+i*(w-.036)/9,y-.007,.0015,.0015,SHADOW)
        # Source, two independently mounted optics, receiver and display.
        _rim(c,x+.019,y-.065,.042,.045,STEEL);c.oval(x+.061,y-.043,.009,.013,EDGE)
        for j in range(2):
            xx=x+.082+j*w*.17
            c.rect(xx-.002,y-.060,xx+.002,y-.014,EDGE)
            c.oval(xx,y-.057,.007,.020,(111,171,176))
            c.oval(xx,y-.057,.004,.015,(158,198,198))
            c.rect(xx-.011,y-.018,xx+.011,y-.014,STEEL)
        xx=x+w*.65
        c.poly([(xx-.013,y-.02),(xx-.013,y-.096),(xx+.016,y-.096),(xx+.016,y-.02)],SHADOW)
        c.rect(xx-.009,y-.090,xx+.010,y-.045,(101,153,159))
        _screen(c,x+w-.062,y-.142,.052,.042,.6+angle*.12)
        c.line([(xx+.01,y-.035),(xx+.025,y-.035),(x+w-.036,y-.082)],STEEL,.002)
    return _finish(art,c,'optics')


def science_element_chambers(art):
    c=SceneryCanvas(art)
    # Different specimen configurations, colored lamps, no hazardous labels.
    for x,w,h,colors in ((.04,.22,.215,((144,119,175),(88,161,170))),(.32,.15,.168,((169,137,91),)),(.53,.225,.235,((98,160,143),(164,139,175),(103,145,191))),(.815,.14,.179,((170,150,102),))):
        y=.687-h;_rim(c,x,y,w,h,STEEL);_bolts(c,x,y,w,h)
        c.rect(x+.01,y+.022,x+w-.01,y+h-.052,SHADOW)
        for j,col in enumerate(colors):
            xx=x+.025+(j+.5)*(w-.05)/len(colors)
            r=min(.026,(w-.05)/len(colors)*.32);top=y+.049;bottom=y+h-.063
            c.rect(xx-r,top,xx+r,bottom,(61,99,116))
            c.oval(xx,top,r,r*.36,(95,139,151))
            c.rect(xx-r*.46,top+.004,xx+r*.46,bottom-.004,col)
            c.rect(xx-r*.17,top+.008,xx+r*.04,bottom-.008,mix(col,(210,223,224),.32))
            c.rect(xx-r*1.12,top-.007,xx+r*1.12,top+.005,EDGE)
            c.rect(xx-r*1.12,bottom-.005,xx+r*1.12,bottom+.007,EDGE)
        c.rect(x+.014,y+h-.036,x+w*.52,y+h-.018,SHADOW)
        for j in range(3):
            c.oval(x+w*.64+j*.011,y+h-.025,.0025,.0025,AMBER if j==1 else TEAL)
    return _finish(art,c,'specimen chambers')


def science_overhead_services(art):
    c=SceneryCanvas(art)
    # Only the extreme upper band enters a landscape viewport.
    c.rail(.365,.013,SHADOW,STEEL,(16,33,45))
    c.rail(.385,.006,STEEL,EDGE,SHADOW)
    for x in (.10,.33,.68,.91):
        c.rect(x-.009,0,x+.009,.381,SHADOW)
        c.rect(x-.005,.350,x+.005,.392,STEEL)
    for x,w in ((.15,.14),(.44,.18),(.74,.11)):
        c.line([(x,.391),(x+.012,.400),(x+w-.012,.400),(x+w,.391)],STEEL,.004)
    return _finish(art,c,'overhead services')


def science_mineral_wall(art):
    c=SceneryCanvas(art)
    c.rect(0,0,1,1,(40,57,67))
    for i in range(14):
        y=.035+i*.075
        points=_curve(lambda x:y+.018*math.sin(math.tau*x*2+i*.25)+.007*math.cos(math.tau*x*5-i*.22),80)
        points = [(-.025, points[0][1])] + points + [(1.025, points[-1][1])]
        c.line(points,(54+i%3*5,69+i%3*4,76+i%2*6),.022)
        c.line(points,(33,47,58),.004)
    for x,y,w,h in ((.15,.38,.19,.39),(.48,.31,.24,.43),(.78,.45,.19,.30)):
        outline=[(x-w*.53,y+h),(x-w*.43,y+h*.56),(x-w*.34,y+.06),(x+.02,y),(x+w*.33,y+.06),(x+w*.46,y+h*.45),(x+w*.50,y+h)]
        c.poly(outline,(35,49,62))
        c.poly([outline[0],outline[1],outline[2],outline[3],(x-w*.08,y+h*.25),(x-w*.12,y+h*.71),(x-w*.20,y+h)],(56,73,84))
        c.poly([outline[3],outline[4],outline[5],outline[6],(x+w*.16,y+h),(x+w*.10,y+h*.56)],(43,62,74))
        c.line(outline[1:6],(69,88,98),.003)
        c.line([(x-w*.08,y+h*.25),(x+w*.10,y+h*.56),(x+w*.05,y+h)],(29,44,56),.004)
    return _finish(art,c,'mineral wall',1.05)


def science_crystal_outcrops(art):
    c=SceneryCanvas(art);rng=art.rand('crystal outcrops')
    def foot(x):return .662+.022*math.cos(math.tau*x)+.012*math.sin(math.tau*x*3)
    _ground(c,foot,(31,48,61))
    for x,w in ((.12,.15),(.39,.19),(.67,.12),(.86,.18)):
        y=foot(x)+.009
        c.poly([(x-w*.48,y+.025),(x-w*.4,y-.031),(x-w*.12,y-.049),(x+w*.30,y-.037),(x+w*.48,y+.025)],(52,74,85))
        for j in range(7):
            xx=x+rng.uniform(-.38,.38)*w;h=rng.uniform(.042,.145);r=rng.uniform(.006,.016);tilt=rng.uniform(-.026,.026)
            col=rng.choice([(78,144,151),(110,118,163),(104,155,143)])
            top=xx+tilt
            c.poly([(xx-r,y),(top-r,y-h*.78),(top,y-h),(top+r,y-h*.75),(xx+r,y)],col)
            c.poly([(xx,y),(top,y-h),(top+r,y-h*.75),(xx+r,y)],mix(col,(32,57,73),.43))
            c.line([(xx-r,y),(top-r,y-h*.78),(top,y-h)],mix(col,(177,211,203),.43),.002)
    return _finish(art,c,'crystal outcrops')
