"""Single-slot Capital scenery, separate from the landmark-bearing legacy scenes.

All geometry is orthographic. Neither text nor playable ladders, doors, or
machines are baked into these decorative cards. Horizontal boundary geometry
is either empty or continuous, including on cards used with mirrored tiles.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .artkit import Art, mix, smoothstep
from .parts import cumulus
from .business import BUSINESS, OFFICE, paint_corporate_ladder

STONE = (190, 172, 169)
LIGHT = (231, 214, 198)
SHADOW = (120, 100, 113)
TRIM = (153, 128, 126)
GLASS = (116, 128, 169)
DARK = (65, 58, 78)
GOLD = (205, 166, 93)


def _finish(art, canvas, tag):
    layer = canvas.layer()
    art.grain(layer, tag, 1.1)
    return layer


def _arch(c, x, top, w, foot, color):
    """An arched opening with a semicircular head in square panel space."""
    r = w / 2
    c.oval(x, top + r, r, r, color)
    c.rect(x - r, top + r, x + r, foot, color)


def _window(c, x, y, w, h, lit=False, frame=SHADOW):
    c.rect(x, y, x+w, y+h, frame)
    c.rect(x+.002, y+.002, x+w-.002, y+h-.003,
           (230, 193, 139) if lit else GLASS)
    c.line([(x+w*.5, y+.002), (x+w*.5, y+h-.003)], frame, .0016)
    c.line([(x+.002, y+h*.55), (x+w-.002, y+h*.55)], frame, .0014)
    c.rect(x-.001, y+h-.001, x+w+.001, y+h+.003, LIGHT)


def capital_sunset(art, *, include_ladder=False):
    """Golden-hour sky, with an optional distant Corporate Ladder."""
    p = BUSINESS
    layer = art.opaque(art.ramp([(0, p['top']), (.30, p['high']),
                                 (.49, p['mid']), (.62, p['low']),
                                 (.79, p['haze']), (1, p['haze'])]))
    # Reuse the soft shaded clouds of the original Capital skyline. Fade
    # their coverage at the repeat boundaries, leaving a continuous sky ramp.
    edge = smoothstep(0.0, .08, art.u) * smoothstep(1.0, .92, art.u)
    for tag, y, half, cells, cover in (('high clouds', .33, .105, 8., .46),
                                        ('lower clouds', .44, .049, 7., .40)):
        clouds = cumulus(art, tag, y, half, cells=cells, cover=cover,
                         light=p['cloud'], shadow=p['cloud_shade'])
        clouds[:, :, 3] *= edge * .86
        layer = art.over(layer, clouds)
    if include_ladder:
        paint_corporate_ladder(art, layer)
    art.grain(layer, 'capital sunset', 1.1)
    return layer


def capital_ladder_sky(art):
    """Same sunset/cloud seed, with the Ladder behind both city depth slots."""
    return capital_sunset(Art(art.size, 'capital_sunset', 'sky'), include_ladder=True)


def capital_corporate_ladder(art):
    """Transparent landmark for the far slot, without a baked sky or skyline."""
    layer = art.blank()
    paint_corporate_ladder(art, layer)
    return layer


def _tower(c, rng, x, foot, w, h, kind, color):
    y = foot-h
    dark = mix(color, BUSINESS['tower_dark'], .53)
    light = mix(color, BUSINESS['tower_light'], .54)
    c.rect(x,y,x+w,foot,dark)
    c.rect(x+.003,y,x+w-.004,foot,color)
    c.rect(x+.003,y,x+w*.13,foot,light)
    c.rect(x+w*.86,y,x+w-.004,foot,dark)
    if kind == 'stepped':
        for i in range(3):
            c.rect(x+w*(.12+i*.11),y-.018*(i+1),x+w*(.88-i*.11),y-.018*i,color)
            c.line([(x+w*(.12+i*.11),y-.018*(i+1)),(x+w*(.88-i*.11),y-.018*(i+1))],light,.002)
        c.line([(x+w*.5,y-.054),(x+w*.5,y-.084)],dark,.002)
    elif kind == 'crown':
        c.poly([(x,y),(x+w*.13,y-.021),(x+w*.87,y-.021),(x+w,y)],light)
        c.rect(x+w*.37,y-.034,x+w*.63,y-.021,dark)
    elif kind == 'glass':
        c.poly([(x,y),(x+w*.11,y-.03),(x+w,y-.009),(x+w,y)],light)
    else:
        c.rect(x-.001,y-.006,x+w+.001,y,light)
    n = max(2, round(w/.014))
    step = w*.84/n
    rows = max(3, round(h/.024))
    for j in range(rows):
        yy = y+.014+j*(h-.018)/rows
        for k in range(n):
            xx = x+w*.08+k*step
            ww = step*.63
            color_w = rng.choice([(104,104,151),(164,160,192),(192,181,197),(222,195,155)])
            c.rect(xx,yy,xx+ww,yy+.009,color_w)
        if j%4==3:
            c.line([(x+.003,yy+.013),(x+w-.004,yy+.013)],dark,.0016)
    for f in (.14,.86):
        c.rect(x+w*f-.001,y,x+w*f+.001,foot,light)


def capital_financial_towers(art):
    c = SceneryCanvas(art); rng = art.rand('finance towers')
    # A continuous low plinth below clusters of towers and deliberate gaps.
    c.rail(.735,.075,(135,120,158),(176,153,177),(99,89,131))
    for x,w,h in ((.036,.071,.15),(.12,.07,.18),(.23,.075,.19),(.34,.055,.13),
                  (.43,.075,.21),(.55,.087,.18),(.69,.065,.14),(.80,.078,.20),(.90,.065,.12)):
        _tower(c,rng,x,.75,w,h,'flat',(164,151,183))
    for x,w,h,kind,col in ((.077,.068,.265,'stepped',(132,121,169)),
                           (.188,.087,.31,'glass',(130,141,181)),
                           (.32,.078,.24,'crown',(151,133,170)),
                           (.466,.085,.36,'stepped',(114,105,153)),
                           (.61,.077,.21,'glass',(149,151,187)),
                           (.735,.071,.295,'crown',(127,118,168)),
                           (.85,.09,.23,'stepped',(146,133,177))):
        _tower(c,rng,x,.785,w,h,kind,col)
    return _finish(art,c,'capital finance')


def capital_commercial_roofs(art):
    """Lower exchange buildings, warehouses and ordinary commercial blocks."""
    c = SceneryCanvas(art); rng = art.rand('commercial roofs')
    c.rail(.735,.11,(146,126,147),(177,154,164),(104,94,127))
    for x,w,h,roof in ((.045,.13,.19,'mansard'),(.20,.104,.15,'flat'),
                       (.33,.17,.235,'dome'),(.54,.12,.16,'mansard'),
                       (.70,.12,.195,'flat'),(.85,.105,.125,'mansard')):
        y=.77-h
        c.rect(x,y,x+w,.77,(157,140,161));c.rect(x+.006,y,x+w*.88,.77,(188,169,181))
        c.rect(x-.004,y-.006,x+w+.004,y+.008,(207,190,194))
        if roof=='mansard':
            c.poly([(x,y-.006),(x+w*.15,y-.042),(x+w*.85,y-.042),(x+w,y-.006)],(111,102,146))
            for q in (.28,.58):
                c.rect(x+w*q,y-.032,x+w*q+.016,y-.009,(159,142,167))
        elif roof=='dome':
            cx=x+w*.5;r=w*.32
            c.oval(cx,y-.012,r,r*.75,(192,151,97))
            # Mask the bottom half of the dome with its masonry drum.
            c.rect(cx-r-.003,y-.012,cx+r+.003,y+.012,(157,125,114))
            c.rect(cx-r-.005,y-.016,cx+r+.005,y-.009,(218,183,134))
            c.rect(cx-r-.005,y+.009,cx+r+.005,y+.014,(208,183,160))
            c.rect(cx-r-.003,y+.014,cx+r+.003,y+.032,(188,169,181))
            for u in (-.65,-.25,.25,.65):
                c.rect(cx+r*u-.003,y-.007,cx+r*u+.003,y+.008,(217,187,149))
            for i in (-.55,-.22,.22,.55):
                c.line([(cx,y-.012-r*.75),(cx+r*i,y-.012-r*.40),(cx+r*i*1.4,y-.016)],(235,199,137),.002)
            c.rect(cx-.005,y-.012-r*.75-.017,cx+.005,y-.012-r*.75,(170,133,93))
        for j in range(max(2,int(h/.039))):
            for k in range(max(2,int(w/.025))):
                xx=x+.012+k*.025; yy=y+.025+j*.035
                if xx+.011<x+w-.006 and yy+.018<.765:
                    _window(c,xx,yy,.012,.017,rng.random()<.35,frame=(134,116,144))
        for yy in (y+.012,.708):
            c.line([(x,yy),(x+w,yy)],(219,197,189),.002)
    return _finish(art,c,'capital commercial')


def _column(c,x,y,foot,w):
    c.rect(x-w*.5,y,x+w*.5,foot,STONE)
    c.rect(x-w*.48,y,x-w*.20,foot,LIGHT)
    c.rect(x+w*.25,y,x+w*.5,foot,SHADOW)
    for f in (-.18,.10):
        c.line([(x+w*f,y+.01),(x+w*f,foot-.01)],TRIM,.0013)
    for yy in (y,foot-.012):
        c.rect(x-w*.78,yy,x+w*.78,yy+.009,SHADOW)
        c.rect(x-w*.78,yy,x+w*.78,yy+.003,LIGHT)


def _tie_banner(c,x,y,w,h):
    c.rect(x-w*.62,y-.005,x+w*.62,y,(108,86,85))
    c.poly([(x-w*.5,y),(x+w*.5,y),(x+w*.5,y+h),(x,y+h-.011),(x-w*.5,y+h)],BUSINESS['banner'])
    c.rect(x-w*.46,y+.003,x-w*.34,y+h-.008,(169,66,80))
    cy=y+h*.33
    c.poly([(x-w*.11,cy),(x+w*.11,cy),(x+w*.07,cy+.012),(x+w*.18,cy+.038),
            (x,cy+.047),(x-w*.18,cy+.038),(x-w*.07,cy+.012)],(232,196,125))


def capital_plaza_arcades(art):
    c=SceneryCanvas(art)
    # Connected stone gallery. All holes are genuinely transparent.
    top=.385; foot=.74
    c.rect(0,top,1,foot,STONE)
    for x in (.10,.30,.50,.70,.90):
        _arch(c,x,.455,.156,foot+.025,(0,0,0,0))
        # The voussoirs are confined to masonry around the openings.
        r=.078;cy=.455+r
        for i in range(11):
            t0=math.pi*i/11;t1=math.pi*(i+1)/11
            pts=[(x+rr*math.cos(t),cy-rr*math.sin(t)) for rr,t in ((r,t0),(r+.010,t0),(r+.010,t1),(r,t1))]
            c.poly(pts,LIGHT if i%2 else (205,186,177))
        c.rect(x-r-.010,cy,x-r,foot,LIGHT)
        c.rect(x+r,cy,x+r+.010,foot,SHADOW)
    for x in (.20,.40,.60,.80):
        _column(c,x,.432,foot,.019)
    # Keep the repeat boundary a plain matching pier.
    c.rail(top,.028,TRIM,LIGHT,SHADOW);c.rail(top+.030,.010,STONE,LIGHT,SHADOW)
    for x in (.20,.60):
        _tie_banner(c,x,top+.040,.030,.088)
    return _finish(art,c,'capital arcade')


def _cypress(c,x,foot,h,w):
    c.rect(x-.003,foot-h*.22,x+.003,foot,(98,77,76))
    c.poly([(x-w*.53,foot-h*.12),(x-w*.57,foot-h*.40),(x-w*.36,foot-h*.77),
            (x,foot-h),(x+w*.34,foot-h*.80),(x+w*.55,foot-h*.39),(x+w*.48,foot-h*.12)],(63,93,81))
    c.poly([(x,foot-h),(x-w*.31,foot-h*.76),(x-w*.46,foot-h*.34),(x-w*.29,foot-h*.15),(x-.002,foot-h*.16)],(96,127,93))


def capital_college_fronts(art):
    c=SceneryCanvas(art);rng=art.rand('college windows')
    c.rail(.729,.025,TRIM,LIGHT,SHADOW)
    for x,w,h,portico in ((.035,.23,.25,False),(.33,.29,.31,True),(.70,.25,.21,False)):
        foot=.73;y=foot-h
        c.rect(x,y,x+w,foot,STONE);c.rect(x+w*.90,y,x+w,foot,SHADOW)
        c.rect(x-.004,y-.012,x+w+.004,y+.007,TRIM)
        c.line([(x-.004,y-.012),(x+w+.004,y-.012)],LIGHT,.004)
        if portico:
            c.poly([(x-.006,y-.012),(x+w*.5,y-.082),(x+w+.006,y-.012)],TRIM)
            c.poly([(x+.012,y-.016),(x+w*.5,y-.066),(x+w-.012,y-.016)],LIGHT)
            c.oval(x+w*.5,y-.036,.011,.011,GOLD)
            for k in range(5):
                _column(c,x+.029+k*(w-.058)/4,y+.014,foot-.021,.022)
            _arch(c,x+w*.5,y+.095,.055,foot-.024,DARK)
        else:
            for k in range(4):
                for j in range(3):
                    xx=x+.020+k*(w-.046)/4;yy=y+.026+j*(h-.054)/3
                    _window(c,xx,yy,.027,.039,rng.random()<.27)
            c.line([(x+.003,y+h*.5),(x+w-.003,y+h*.5)],LIGHT,.003)
        c.rect(x-.007,foot-.015,x+w+.007,foot,SHADOW)
        c.rect(x-.007,foot-.018,x+w+.007,foot-.013,LIGHT)
    for x,h in ((.09,.112),(.29,.16),(.66,.15),(.89,.10)):
        _cypress(c,x,.744,h,.034)
    return _finish(art,c,'capital college')


def capital_airport_terminals(art):
    c=SceneryCanvas(art)
    # Long terminal concourses, no aircraft or moving walkway baked in.
    c.rail(.735,.03,(125,118,136),(177,162,169),(92,83,112))
    for x,w,h in ((.035,.29,.17),(.39,.24,.21),(.70,.25,.15)):
        foot=.735;y=foot-h
        c.rect(x,y,x+w,foot,(104,112,146))
        c.rect(x,y,x+w,y+.019,LIGHT);c.rect(x,y+.019,x+w,y+.026,SHADOW)
        for k in range(round(w/.025)):
            xx=x+.006+k*.025
            if xx+.018>=x+w:continue
            c.rect(xx,y+.031,xx+.018,foot-.032,(154,175,197))
            c.poly([(xx,y+.032),(xx+.018,y+.032),(xx+.005,foot-.032),(xx,foot-.032)],(187,199,209))
            c.rect(xx,foot-.027,xx+.018,foot-.013,(78,80,110))
        c.poly([(x-.009,y),(x+w*.15,y-.020),(x+w*.85,y-.020),(x+w+.009,y)],(183,175,186))
        c.line([(x-.009,y),(x+w+.009,y)],LIGHT,.004)
        for xx in (x+.035,x+w-.038):
            c.rect(xx-.004,y+.02,xx+.004,foot,SHADOW)
    # Control structures in gaps, with footings, not an iconic one-off tower.
    for x,h in ((.66,.27),):
        foot=.735;y=foot-h
        c.rect(x-.011,y,x+.011,foot,SHADOW);c.rect(x-.009,y,x-.003,foot,LIGHT)
        c.poly([(x-.026,y-.025),(x+.026,y-.025),(x+.019,y+.004),(x-.019,y+.004)],(86,108,142))
        c.rect(x-.027,y-.029,x+.027,y-.025,LIGHT)
        for dx in (-.015,0,.015):c.line([(x+dx,y-.024),(x+dx*.8,y+.001)],DARK,.002)
        c.line([(x,y-.029),(x,y-.06)],SHADOW,.002)
    # The second gap holds a low maintenance mast rather than another tower.
    x=.354; foot=.735
    c.rect(x-.013,.628,x+.013,foot,SHADOW)
    c.rect(x-.011,.631,x+.011,.651,(167,162,172))
    c.line([(x,.629),(x,.549)],(87,85,115),.003)
    c.line([(x-.018,.572),(x+.018,.572)],(87,85,115),.002)
    c.line([(x-.012,.557),(x+.012,.557)],(87,85,115),.002)
    c.oval(x,.549,.004,.004,(231,153,117))
    return _finish(art,c,'capital terminal')


def records_panel_wall(art):
    p=OFFICE
    layer=art.opaque(art.ramp([(0,p['wall_dark']),(.29,p['wall_light']),(.60,p['wall']),(.83,(85,67,76)),(1,p['wall_dark'])]))
    c=SceneryCanvas(art)
    for y in (.24,.30,.70,.79):
        c.rail(y,.009,(94,77,82),(137,113,108),(48,38,49))
    for x in (.10,.30,.50,.70,.90):
        c.rect(x-.086,.318,x+.086,.690,(94,77,88))
        c.rect(x-.080,.326,x+.080,.680,(112,91,100))
        c.line([(x-.08,.680),(x-.08,.326),(x+.080,.326)],(151,123,124),.003)
        c.line([(x+.08,.326),(x+.08,.680),(x-.08,.680)],(65,50,66),.003)
        c.rect(x-.058,.352,x+.058,.360,(147,112,84))
    layer=art.over(layer,c.layer());art.grain(layer,'records wall',1.15)
    return layer


def _binder_bank(c,rng,x,w,y,foot):
    c.rect(x,y,x+w,foot,(62,43,48));c.rect(x+.006,y+.007,x+w-.006,foot-.009,(44,34,45))
    c.rect(x-.003,y-.006,x+w+.003,y+.005,(153,114,79))
    rows=5
    for j in range(rows):
        top=y+.016+j*(foot-y-.025)/rows;bottom=y+.016+(j+1)*(foot-y-.025)/rows-.007
        u=x+.011
        while u<x+w-.019:
            ww=min(rng.uniform(.009,.016),x+w-.009-u)
            if ww<.006:break
            col=rng.choice(OFFICE['spines']);col=mix(col,(53,40,50),.25)
            c.rect(u,top+rng.uniform(.002,.009),u+ww,bottom,col)
            c.rect(u+.002,top+.013,u+ww-.002,top+.023,(213,196,163))
            c.oval(u+ww*.5,bottom-.008,.002,.002,(48,36,43))
            u+=ww+.002
        c.rect(x+.004,bottom,x+w-.004,bottom+.007,(127,88,63))
        c.line([(x+.004,bottom),(x+w-.004,bottom)],(185,141,96),.0015)
    for u in (x,x+w-.006):
        c.rect(u,y,u+.006,foot,(107,74,57))
        c.line([(u+.001,y),(u+.001,foot)],(159,110,76),.0018)


def records_archive_banks(art):
    c=SceneryCanvas(art);rng=art.rand('archive banks')
    for x,w,y in ((.038,.18,.315),(.252,.145,.38),(.437,.22,.29),(.70,.11,.40),(.84,.12,.34)):
        foot=.73
        _binder_bank(c,rng,x,w,y,foot)
        # Brass index plaques intentionally left blank.
        c.rect(x+w*.30,y-.021,x+w*.70,y-.006,(154,114,67))
        c.rect(x+w*.32,y-.018,x+w*.68,y-.009,(209,174,111))
    c.rail(.731,.020,(102,71,60),(161,111,79),(53,39,45))
    return _finish(art,c,'archive banks')


def records_window_gallery(art):
    c=SceneryCanvas(art);rng=art.rand('office window district')
    for x,w in ((.035,.27),(.355,.28),(.685,.28)):
        top=.31;foot=.64
        c.rect(x,top,x+w,foot,(62,52,70))
        c.rect(x+.007,top+.009,x+w-.007,foot-.009,(225,180,179))
        # Miniature distant skyline seen through the windows; clipped by design.
        for j in range(6):
            xx=x+.012+j*(w-.024)/6;bw=(w-.028)/6*.85;hh=rng.uniform(.045,.125)
            c.rect(xx,foot-.009-hh,xx+bw,foot-.010,(155,136,168))
            for k in range(3):
                yy=foot-.02-k*.022
                if yy>foot-.009-hh:c.rect(xx+.007,yy,xx+.014,yy+.008,(238,203,164))
        for k in range(1,4):
            xx=x+w*k/4;c.rect(xx-.003,top,xx+.003,foot,(94,81,95))
        c.rect(x,top+.087,x+w,top+.095,(93,77,87))
        c.rect(x-.006,foot-.003,x+w+.006,foot+.009,(151,121,106))
        c.line([(x-.006,foot-.003),(x+w+.006,foot-.003)],(204,173,143),.002)
        for j in range(5):
            yy=top+.013+j*.012;c.line([(x+.008,yy),(x+w-.008,yy)],(242,204,184),.002)
    return _finish(art,c,'office gallery windows')


def _desk(c,x,y,w,foot):
    c.rect(x,y,x+w,y+.013,(158,112,78));c.rect(x,y,x+w,y+.004,(213,164,111))
    c.rect(x+.006,y+.013,x+.019,foot,(85,75,84));c.rect(x+w-.019,y+.013,x+w-.006,foot,(85,75,84))
    c.rect(x+w*.68,y+.013,x+w-.014,foot-.011,(119,94,86))
    for j in range(3):
        yy=y+.022+j*(foot-y-.03)/3
        c.line([(x+w*.7,yy),(x+w-.016,yy)],(69,56,64),.0017)
        c.line([(x+w*.80,yy+.011),(x+w*.88,yy+.011)],(205,172,121),.002)


def _terminal(c,x,y,w,h):
    c.rect(x-w*.5,y,x+w*.5,y+h,(66,66,82));c.rect(x-w*.43,y+.004,x+w*.43,y+h-.006,(118,163,166))
    c.line([(x-w*.34,y+.012),(x+w*.25,y+.012)],(201,221,207),.002)
    for i in range(3):c.line([(x-w*.34,y+.021+i*.006),(x+w*(.1-.09*i),y+.021+i*.006)],(65,112,125),.0015)
    c.rect(x-.004,y+h,x+.004,y+h+.014,(68,60,74));c.rect(x-.015,y+h+.012,x+.015,y+h+.016,(88,79,89))


def records_open_plan(art):
    c=SceneryCanvas(art)
    for x,w,y in ((.044,.19,.535),(.29,.22,.50),(.58,.145,.55),(.78,.18,.515)):
        foot=.688
        c.rect(x,y-.057,x+w,y+.045,(123,118,139));c.rect(x+.004,y-.053,x+w-.004,y+.037,(155,148,162))
        c.rect(x-.002,y-.059,x+w+.002,y-.054,(192,182,188))
        _desk(c,x+.005,y+.045,w-.01,foot)
        _terminal(c,x+w*.32,y-.018,.049,.046)
        # Paper trays, a desk lamp, and a supported chair.
        for i in range(3):c.rect(x+w*.73,y+.025-i*.005,x+w*.91,y+.030-i*.005,(212,195,166))
        cx=x+w*.44;cy=foot-.036
        c.rect(cx-.016,cy-.027,cx+.016,cy+.004,(72,69,84));c.rect(cx-.02,cy+.004,cx+.02,cy+.014,(102,90,107))
        c.line([(cx,cy+.014),(cx,foot)],DARK,.005);c.line([(cx-.019,foot),(cx+.019,foot)],DARK,.004)
    return _finish(art,c,'open plan desks')


def records_executive_suites(art):
    c=SceneryCanvas(art)
    for x,w in ((.06,.25),(.40,.19),(.70,.23)):
        foot=.697;y=.574
        # Tall leather chair behind the desk, and polished paneled furniture.
        cx=x+w*.48
        c.oval(cx,y-.052,.036,.037,(72,43,52))
        c.rect(cx-.036,y-.052,cx+.036,y+.025,(72,43,52))
        c.rect(cx-.029,y-.066,cx+.029,y+.014,(122,63,69))
        for i in (-.018,0,.018):c.line([(cx+i,y-.065),(cx+i,y+.012)],(88,45,57),.002)
        c.rect(x,y,x+w,foot,(91,57,52));c.rect(x+.008,y+.016,x+w-.008,foot-.010,(138,88,63))
        c.rect(x-.005,y-.008,x+w+.005,y+.010,(196,142,90));c.rect(x-.005,y-.008,x+w+.005,y-.004,(236,182,117))
        for i in range(3):
            xx=x+.013+i*(w-.026)/3;ww=(w-.032)/3
            c.rect(xx,y+.024,xx+ww,foot-.016,(103,64,53));c.rect(xx+.005,y+.029,xx+ww-.005,foot-.021,(151,98,72))
        # Brass lamp and stacked folios on the desktop.
        lu=x+.027;c.rect(lu-.009,y-.014,lu+.010,y-.008,GOLD);c.line([(lu,y-.014),(lu,y-.065)],GOLD,.003)
        c.poly([(lu-.016,y-.066),(lu+.016,y-.066),(lu+.009,y-.081),(lu-.009,y-.081)],(165,126,62))
        c.line([(lu-.015,y-.066),(lu+.015,y-.066)],(251,212,129),.003)
        for i in range(3):c.rect(x+w*.72,y-.014-i*.007,x+w*.89,y-.008-i*.007,OFFICE['spines'][i])
    return _finish(art,c,'executive furniture')


def records_pneumatic_network(art):
    c=SceneryCanvas(art)
    # Pipes, branch connections and supports share a single card.
    for y in (.38,.422):
        c.rail(y,.019,(137,110,73),(228,186,106),(73,60,68))
        c.rect(0,y+.006,1,y+.013,(159,186,196))
    for x,depth in ((.14,.63),(.39,.68),(.65,.60),(.86,.66)):
        top=.393 if x<.5 else .435
        c.rect(x-.013,top,x+.013,depth,(128,104,75));c.rect(x-.006,top,x+.006,depth,(160,184,187))
        c.rect(x-.018,top-.007,x+.018,top+.010,GOLD)
        for y in (top+.048,depth-.035):
            c.rect(x-.017,y,x+.017,y+.011,(207,165,90));c.rect(x-.015,y+.009,x+.015,y+.013,(85,68,66))
        c.rect(x-.025,depth-.012,x+.025,depth+.037,(90,82,96))
        c.rect(x-.020,depth-.007,x+.020,depth+.029,(143,131,138))
        c.rect(x-.012,depth+.001,x+.012,depth+.019,(48,42,58));c.oval(x,depth+.008,.006,.006,(235,191,116))
        c.rect(x-.029,depth+.036,x+.029,depth+.045,(96,75,73))
        # Wall mounting plate behind the receiver.
        c.rect(x-.009,depth+.045,x+.009,depth+.063,(98,85,96))
    for x in (.055,.245,.52,.75,.95):
        c.rect(x-.004,.26,x+.004,.378,(102,88,99))
        c.rect(x-.015,.372,x+.015,.386,(113,98,108))
    return _finish(art,c,'pneumatic tubes')
