"""Single-depth scenery for Story Stacks, Resonant Reach, Amphitheatre and Workshop Deeps.

Use the established quarter palettes. The original landmark scenes remain
available. Every freestanding object is kept away from the tile shoulders;
continuous terrain, shelving and rails meet at matching heights.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .art_quarters import STACKS, RESONANCE, STAGE, FORGE, THREADS, _open_book, _handwriting, _note, _beamed
from .artkit import mix, smoothstep
from .parts import cloud_mask


def _mix(a, b, t):
    return tuple(round(v) for v in mix(a, b, t))


def _finish(a, c, tag):
    layer = c.layer()
    a.grain(layer, tag, 1.1)
    return layer


def _ground(c, y, color, light):
    c.rect(0, y, 1, 1, color)
    c.rail(y, .009, light, _mix(light, (255, 255, 255), .12), color)


def _sky(a, stops, clouds=None):
    layer = a.opaque(a.ramp(stops))
    if clouds:
        for tag, y, height, color, amount in clouds:
            mask = cloud_mask(a, tag, y, height, cells=4., cover=.42,
                              soft=.065, stretch=3.0)
            a.tint(layer, mask * (4*a.u*(1-a.u)), color, amount)
    a.grain(layer, 'quarter sky', 1.9)
    return layer


def stacks_paper_horizon(a):
    p = STACKS
    layer = _sky(a, [(0,p['top']),(.34,p['parchment']),(.53,p['glow']),
                     (.77,p['parchment']),(1,p['far'])],
                 [('torn paper',.34,.09,p['page'],.62),
                  ('thin cloud',.50,.055,p['page'],.24)])
    foxing = smoothstep(.65,.9,a.noise('paper age',cells=8.,octaves=3))
    a.tint(layer, foxing*(4*a.u*(1-a.u)),p['gold'],.14)
    return layer


def _bookcase(c, rng, x, w, y, h, colors, depth):
    p=STACKS; top=y-h; wood=_mix(p['leather'],p['far'],depth)
    dark=_mix(p['near'],p['far'],depth)
    trim=_mix(p['gold'],p['far'],depth)
    c.rect(x,top,x+w,y,wood)
    c.rect(x+.008,top+.018,x+w-.008,y-.012,dark)
    rows=max(3,round(h/.061)); pitch=(h-.032)/rows
    for j in range(rows):
        bottom=top+.020+(j+1)*pitch
        u=x+.013
        while u<x+w-.022:
            bw=min(rng.uniform(.006,.016),x+w-.014-u)
            bh=pitch*rng.uniform(.52,.92)
            if bw<.004: break
            shade=_mix(rng.choice(colors),p['far'],depth)
            c.rect(u,bottom-bh,u+bw,bottom,shade)
            c.line([(u+.002,bottom-bh+.003),(u+.002,bottom-.002)],_mix(shade,p['page'],.2),.0012)
            for t in (.12,.21,.83):
                c.rect(u+.001,bottom-bh*t-.001,u+bw-.001,bottom-bh*t+.0005,trim)
            if bw>.011:
                c.rect(u+.003,bottom-bh*.65,u+bw-.003,bottom-bh*.52,_mix(shade,p['parchment'],.55))
            u+=bw+.0018
        c.rect(x+.005,bottom,x+w-.005,bottom+.005,wood)
        c.line([(x+.006,bottom),(x+w-.006,bottom)],trim,.0018)
    c.rect(x-.006,top-.011,x+w+.006,top+.008,wood)
    c.rect(x-.006,top-.011,x+w+.006,top-.008,trim)
    c.rect(x-.004,y-.016,x+w+.004,y,wood)


def stacks_shelf_cliffs(a):
    p=STACKS; c=SceneryCanvas(a); rng=a.rand('shelf cliff bindings')
    colors=[p[k] for k in ('maroon','green','navy','leather','gold')]
    # Low continuous shelf-plinth rather than a single library facade.
    _ground(c,.71,_mix(p['far'],p['leather'],.25),_mix(p['parchment'],p['far'],.45))
    for x,w,h in ((.04,.115,.37),(.166,.073,.25),(.29,.13,.48),(.44,.072,.33),
                  (.61,.091,.29),(.712,.131,.43),(.868,.085,.32)):
        _bookcase(c,rng,x,w,.72,h,colors,.32)
    return _finish(a,c,'shelf grain')


def stacks_book_hills(a):
    p=STACKS; c=SceneryCanvas(a); rng=a.rand('bound hills')
    _ground(c,.675,_mix(p['far'],p['navy'],.30),p['parchment'])
    layer=c.layer()
    ribbons=SceneryCanvas(a)
    for u,w,h,color in ((.17,.13,.16,p['maroon']),(.44,.11,.22,p['green']),(.77,.17,.24,p['navy'])):
        pages, pp=a.drawing(); cover, cp=a.drawing()
        lines=_open_book(pp,cp,u,.675,w,h)
        # Use the legacy book geometry and retain page detail at the same depth.
        pm=a.mask_of(pages)
        a.put(layer,a.mask_of(cover),color)
        a.put(layer,pm,_mix(p['page'],p['far'],.22))
        a.shade(layer,a.rim(pm,.003,.004,.5)*pm,.18)
        a.tint(layer,a.band(.675-h*.24,.017)*pm,p['leather'],.22)
        im,pen=a.drawing()
        for pts in lines:
            pen.line(pts,.0014)
        a.tint(layer,a.mask_of(im)*pm,p['leather'],.44)
        im,pen=a.drawing()
        for j in range(4):
            for side in (-1,1):
                lo,hi=sorted((u+side*w*.20,u+side*w*.83))
                _handwriting(pen,lo,hi,.675-h*(.39+.11*j),.010,.0013,rng)
        a.tint(layer,a.mask_of(im)*pm,p['ink'],.40)
        ribbons.poly([(u-.004,.675-h*.23),(u+.006,.675-h*.23),(u+.012,.706),
                      (u+.004,.695),(u-.006,.706)],p['maroon'])
    layer=a.over(layer,ribbons.layer())
    a.grain(layer,'page edge grain',1.1)
    return layer


def stacks_binding_grove(a):
    p=STACKS;c=SceneryCanvas(a)
    _ground(c,.79,p['near'],p['near_light'])
    for x,w,h,lean,col in ((.06,.065,.44,.025,'maroon'),(.139,.047,.32,0,'navy'),
                           (.30,.058,.39,-.035,'green'),(.63,.08,.51,.012,'leather'),
                           (.719,.055,.37,0,'maroon'),(.86,.067,.43,-.02,'navy')):
        y=.79; top=y-h; color=p[col]
        def q(t,v): return (x+t*w+lean*v,y-h*v)
        c.poly([q(0,0),q(1,0),q(1,1),q(0,1)],color)
        c.poly([q(0,0),q(.17,0),q(.17,1),q(0,1)],_mix(color,p['page'],.17))
        c.poly([q(.85,0),q(1,0),q(1,1),q(.85,1)],_mix(color,p['ink'],.33))
        for t in (.055,.12,.78,.88,.95):
            c.poly([q(.06,t),q(.94,t),q(.94,t+.012),q(.06,t+.012)],p['gold'])
        c.poly([q(.24,.56),q(.76,.56),q(.76,.72),q(.24,.72)],_mix(color,p['parchment'],.65))
        for t in (.59,.63,.67): c.line([q(.31,t),q(.68,t)],p['ink'],.0015)
    # Giant quills physically terminate in their ink pots.
    for x,h,tilt in ((.23,.21,.028),(.52,.30,-.035),(.81,.22,.019)):
        y=.79;c.oval(x,y-.027,.024,.025,p['ink_blue']);c.rect(x-.012,y-.059,x+.012,y-.041,p['navy'])
        c.oval(x,y-.06,.013,.004,p['ink']);c.line([(x,y-.055),(x+tilt,y-h)],p['page'],.003)
        u=x+tilt;v=y-h
        c.poly([(x,y-.105),(u-.016,v+.042),(u-.013,v+.016),(u,v),
                (u+.021,v+.033),(u+.020,v+.067),(x+.008,y-.105)],p['parchment'])
        c.line([(x,y-.105),(u,v+.005)],p['near_light'],.0017)
        for i in range(7):
            t=i/8;xx=x+(u-x)*t;yy=y-.105+(v-(y-.105))*t
            c.line([(xx-.009,yy-.011),(xx,yy),(xx+.012,yy-.013)],p['near_light'],.001)
    return _finish(a,c,'binding grain')


def resonance_cloudsea(a):
    p=RESONANCE
    layer=_sky(a,[(0,p['top']),(.34,p['mid']),(.61,p['low']),(1,p['far'])],
               [('upper clouds',.42,.085,p['cloud'],.52),('sea of clouds',.67,.14,p['cloud_light'],.44)])
    # Small points of light, not a fixed moon or clef landmark.
    rng=a.rand('distant stars'); im,pen=a.drawing()
    for _ in range(82):
        x=rng.uniform(.035,.965);y=rng.uniform(.06,.42)
        pen.ellipse(x,y,rng.uniform(.0006,.0014),value=rng.randint(90,220))
    a.tint(layer,a.mask_of(im),p['ivory'],.62)
    return layer


def resonance_organ_city(a):
    p=RESONANCE;c=SceneryCanvas(a)
    _ground(c,.73,p['far'],p['cloud'])
    for x,w,hs in ((.05,.14,[.21,.31,.36,.26,.19]),(.27,.19,[.30,.39,.48,.38,.30,.23]),(.57,.13,[.20,.29,.24,.36]),(.78,.17,[.24,.33,.40,.31,.26])):
        pitch=w/len(hs);c.rect(x-.008,.68,x+w+.008,.73,p['near_light'])
        c.rect(x-.012,.665,x+w+.012,.685,_mix(p['brass'],p['far'],.57))
        for i,h in enumerate(hs):
            u=x+i*pitch+.003;bw=pitch-.006;top=.67-h
            metal=_mix(p['brass'] if i%3 else p['ivory'],p['far'],.38)
            c.rect(u,top,u+bw,.671,metal)
            c.oval(u+bw/2,top,bw/2,.005,p['near'])
            c.rect(u+.002,top+.006,u+bw*.24,.67,_mix(metal,p['ivory'],.33))
            c.rect(u+bw*.76,top+.006,u+bw,.67,_mix(metal,p['near'],.24))
            c.rect(u+bw*.20,.612,u+bw*.79,.630,p['near'])
            c.line([(u+bw*.20,.612),(u+bw*.79,.612)],p['ivory'],.0016)
            c.rect(u-.001,.651,u+bw+.001,.66,_mix(metal,p['near'],.32))
    return _finish(a,c,'organ metal')


def resonance_staff_bridges(a):
    p=RESONANCE;c=SceneryCanvas(a)
    # Two staff ribbons, horizontally continuous. Notes are decorative
    # glyphs, not an authored score or an interactive track.
    img,pen=a.drawing()
    for y,col in ((.37,_mix(p['cyan'],p['far'],.50)),(.63,_mix(p['brass'],p['far'],.40))):
        for j in range(5):
            v=y+j*.017
            c.line([(0,v),(1,v)],col,.002)
        for x,h in ((.105,1),(.27,3),(.40,2),(.60,4),(.77,0),(.91,2)):
            if h%2: _beamed(pen,x,y+.017*h,.024,.009)
            else: _note(pen,x,y+.017*h,.023,flags=1 if h else 0)
    layer=c.layer()
    a.put(layer,a.mask_of(img),p['ivory'])
    a.grain(layer,'staff ribbons',1.1)
    return layer


def resonance_keyboard_terrace(a):
    p=RESONANCE;c=SceneryCanvas(a)
    # Keyboard strata with a correct repeating two/three grouping.
    _ground(c,.695,p['near'],p['near_light'])
    count=28; pitch=1/count
    for i in range(count):
        x=i*pitch;c.rect(x,.595,x+pitch,.692,p['ivory'])
        c.rect(x,.67,x+pitch,.692,_mix(p['ivory'],p['cloud'],.34))
        if i: c.line([(x,.597),(x,.692)],p['near_light'],.0018)
        if i%7 in (0,1,3,4,5) and i<count-1:
            k=x+pitch;c.rect(k-pitch*.30,.594,k+pitch*.30,.649,p['ebony'])
            c.line([(k-pitch*.25,.598),(k-pitch*.25,.640)],p['near_light'],.002)
    # Tuning forks rise on plinths, with a continuous U-shaped neck.
    for x,h,w in ((.17,.24,.041),(.42,.18,.033),(.69,.29,.047),(.88,.21,.036)):
        y=.595;top=y-h;color=_mix(p['brass'],p['near'],.26)
        c.rect(x-.022,y-.013,x+.022,y,color)
        c.rect(x-.007,y-.09,x+.007,y-.01,color)
        pts=[(x-w/2,top),(x-w/2,y-.12),(x-w*.36,y-.095),(x,y-.086),
             (x+w*.36,y-.095),(x+w/2,y-.12),(x+w/2,top)]
        c.line(pts,color,.013);c.line([(u-.003,v) for u,v in pts],p['brass'],.003)
    return _finish(a,c,'keyboard ivory')


def stage_dusk(a):
    p=STAGE
    return _sky(a,[(0,p['top']),(.31,p['violet']),(.54,p['mid']),(.76,p['low']),(1,p['far'])],
                [('dusk cirrus',.33,.07,p['flat_blue'],.18),('sunset',.58,.11,p['glow'],.32)])


def stage_amphitheatre_tiers(a):
    p=STAGE;c=SceneryCanvas(a)
    body=_mix(p['stone'],p['far'],.40); shadow=_mix(body,p['near'],.28)
    # Long seating banks with staggered blocks and two aisles. The facade
    # rises from each end but meets the next mirrored card at the same level.
    for i in range(7):
        y=.72-i*.034
        left=.030+i*.020;right=.970-i*.020
        c.rect(left,y,right,y+.034,body)
        c.rect(left,y+.006,right,y+.013,shadow)
        c.line([(left,y),(right,y)],_mix(body,p['glow'],.28),.003)
        for j in range(1,24):
            x=left+(right-left)*(j+(i%2)*.5)/24
            if x<right-.003:c.line([(x,y+.014),(x,y+.033)],shadow,.0012)
    # Two flights of stone steps divide the seating into three sections.
    for centre in (.30,.70):
        for i in range(7):
            y=.72-i*.034; w=.016+i*.001
            c.rect(centre-w,y,centre+w,y+.034,_mix(body,p['glow'],.20))
            c.rect(centre-w,y+.017,centre+w,y+.020,shadow)
            c.line([(centre-w,y),(centre+w,y)],p['stone'],.002)
    # Retaining wall, with end gaps and lower ledge on the same card.
    _ground(c,.754,p['far'],p['stone'])
    return _finish(a,c,'stone seating')


def stage_scenery_flats(a):
    p=STAGE;c=SceneryCanvas(a); wood=_mix(p['stone'],p['near'],.65)
    # Individual scenic flats attached to their own fly ropes and braces.
    for x,w,h,kind in ((.075,.14,.27,'cloud'),(.30,.13,.31,'castle'),(.55,.18,.24,'mountain'),(.79,.14,.30,'tree')):
        y=.67;top=y-h
        c.line([(x+w*.16,0),(x+w*.16,y)],wood,.0025)
        c.line([(x+w*.84,0),(x+w*.84,y)],wood,.0025)
        c.rect(x-.008,y,x+w+.008,y+.012,wood)
        if kind=='cloud':
            for xx,yy,r in ((.18,.65,.18),(.40,.43,.25),(.63,.57,.26),(.82,.70,.18)):
                c.oval(x+w*xx,top+h*yy,w*r,h*.23,p['flat_white'])
            c.rect(x+.007,y-.05,x+w-.007,y,p['flat_blue'])
        elif kind=='castle':
            for i,hh in enumerate((.68,.47,.86,.57)):
                u=x+w*i/4;ww=w/4+.004;v=y-h*hh
                c.rect(u,v,u+ww,y,_mix(p['flat_blue'],p['far'],.36))
                c.poly([(u-.003,v),(u+ww/2,v-.034),(u+ww+.003,v)],p['violet'])
                c.rect(u+ww*.35,v+.03,u+ww*.61,v+.052,p['near'])
        elif kind=='mountain':
            c.poly([(x,y),(x+w*.26,top+.025),(x+w*.46,top+h*.32),(x+w*.69,top),(x+w,y)],p['flat_blue'])
            c.poly([(x+w*.26,top+.025),(x+w*.46,top+h*.32),(x+w*.30,top+h*.26)],p['flat_white'])
        else:
            c.rect(x+w*.44,top+.05,x+w*.56,y,wood)
            for j in range(4):
                c.poly([(x+w*.5,top+h*(.03+.15*j)),(x+w*(.11-.015*j),top+h*(.40+.16*j)),
                        (x+w*(.89+.015*j),top+h*(.40+.16*j))],_mix((92,148,133),p['far'],.34))
        # Foot and braces share the silhouette and depth of the flat.
        c.line([(x+w*.12,y),(x+w*.42,y-.07)],wood,.005)
        c.line([(x+w*.88,y),(x+w*.62,y-.07)],wood,.005)
    return _finish(a,c,'painted canvas')


def stage_proscenium(a):
    p=STAGE;c=SceneryCanvas(a); red=p['red'];shadow=_mix(red,p['black'],.62);light=_mix(red,p['glow'],.28)
    c.rail(.17,.032,p['near'],p['gold'],p['black'])
    # Overhead valance and occasional tied-back curtains, leaving large
    # sightlines. Entire curtain assembly moves as one depth card.
    pts=[(i/200,.215+.048*math.sin(math.pi*((i/200*5)%1))**2) for i in range(201)]
    c.poly([(0,.202),(1,.202),*reversed(pts)],red)
    c.line(pts,p['gold'],.003)
    for x in (.14,.49,.84):
        w=.10; edge=x+w/2
        c.poly([(x-w/2,.20),(edge,.20),(x+.022,.48),(edge+.007,.68),(x-w/2-.012,.68),(x-.018,.48)],red)
        for j in range(7):
            t=j/6;u=x-w/2+t*w;mid=x-.018+t*.04;v=x-w/2-.012+t*(w+.019)
            c.line([(u,.207),(mid,.48),(v,.676)],shadow if j%2 else light,.004)
        c.line([(x-.020,.478),(x+.024,.478)],p['gold'],.007)
        c.line([(x+.015,.481),(x+.028,.53)],p['gold'],.003)
    return _finish(a,c,'velvet folds')


def forge_blueprint_wall(a):
    p=FORGE;layer=a.opaque(a.ramp([(0,p['top']),(.32,p['mid']),(.63,p['low']),(1,p['rock'])]))
    envelope=4*a.u*(1-a.u)
    a.tint(layer,a.noise('cave relief',cells=7,octaves=4)*envelope,p['rock_light'],.24)
    c=SceneryCanvas(a);line=_mix(p['blueprint'],p['rock'],.62)
    for i,(x,y,w) in enumerate(((.10,.37,.17),(.38,.50,.20),(.68,.31,.21))):
        c.rect(x,y,x+w,y+.17,_mix(p['rock'],p['blueprint'],.10))
        for xx in range(1,9): c.line([(x+w*xx/9,y),(x+w*xx/9,y+.17)],_mix(line,p['rock'],.64),.0009)
        for yy in range(1,8): c.line([(x,y+.17*yy/8),(x+w,y+.17*yy/8)],_mix(line,p['rock'],.64),.0009)
        c.line([(x+.01,y+.15),(x+.01,y+.025),(x+w-.01,y+.025),(x+w-.01,y+.15),(x+.01,y+.15)],line,.0017)
        cx=x+w*.5;cy=y+.087
        if i==0:
            for r in (.022,.045):
                pts=[(cx+r*math.cos(j*math.tau/60),cy+r*math.sin(j*math.tau/60)) for j in range(61)]
                c.line(pts,line,.0017)
            c.line([(x+.012,cy),(x+w-.012,cy)],line,.0012)
            c.line([(cx,y+.009),(cx,y+.161)],line,.0012)
        elif i==1:
            # Section through a kiln: arch, flue, and firing chamber.
            c.line([(cx-.06,cy+.046),(cx-.06,cy-.017),(cx-.025,cy-.053),
                    (cx-.017,cy-.068),(cx+.017,cy-.068),(cx+.025,cy-.053),
                    (cx+.06,cy-.017),(cx+.06,cy+.046),(cx-.06,cy+.046)],line,.002)
            c.line([(cx-.025,cy+.046),(cx-.025,cy+.005),(cx,cy-.015),
                    (cx+.025,cy+.005),(cx+.025,cy+.046)],line,.0018)
        else:
            # A loom elevation with guide dimensions and a warp beam.
            c.line([(cx-.065,cy+.06),(cx-.065,cy-.06),(cx+.065,cy-.06),
                    (cx+.065,cy+.06)],line,.002)
            for j in range(8):
                u=cx-.045+j*.013
                c.line([(u,cy-.046),(u,cy+.03)],line,.0012)
            c.line([(cx-.05,cy-.046),(cx+.05,cy-.046)],line,.003)
            c.line([(cx-.05,cy+.03),(cx+.05,cy+.03)],line,.003)
    return a.over(layer,c.layer())


def _kiln(c,x,w,h,foot,p):
    body=_mix(p['clay'],p['rock'],.29);top=foot-h
    pts=[(x,foot),(x,foot-h*.51),(x+w*.10,foot-h*.70),(x+w*.32,top+h*.22),
         (x+w*.34,top),(x+w*.67,top),(x+w*.69,top+h*.22),(x+w*.90,foot-h*.70),(x+w,foot-h*.51),(x+w,foot)]
    c.poly(pts,body)
    for j in range(1,round(h/.018)):
        y=foot-j*.018;t=(foot-y)/h
        if t<.51: left,right=x,x+w
        elif t<.78:
            q=(t-.51)/.27;left=x+w*.32*q;right=x+w*(1-.31*q)
        else:left,right=x+w*.34,x+w*.67
        c.line([(left+.003,y),(right-.003,y)],p['rock'],.0015)
        u=left+(.012 if j%2 else .023)
        while u<right-.008:c.line([(u,y),(u,y+.016)],p['rock'],.0012);u+=.026
    c.rect(x+w*.28,top-.009,x+w*.73,top+.009,p['rock_light'])
    cx=x+w*.5;doorw=w*.28;spring=foot-h*.20
    arch=[(cx+doorw*math.cos(i*math.pi/32),spring-doorw*math.sin(i*math.pi/32)) for i in range(33)]
    c.poly([(cx-doorw,foot),(cx+doorw,foot),*arch],p['near'])
    inn=doorw*.70;arch2=[(cx+inn*math.cos(i*math.pi/32),spring-inn*math.sin(i*math.pi/32)) for i in range(33)]
    c.poly([(cx-inn,foot-.008),(cx+inn,foot-.008),*arch2],p['kiln'])
    c.rect(cx-inn,foot-.03,cx+inn,foot-.008,p['ember'])
    for k in range(5):
        xx=cx-inn+2*inn*k/5;c.poly([(xx,foot-.014),(xx+.008,foot-.046-(k%3)*.008),(xx+.013,foot-.014)],p['ember'])


def forge_kiln_banks(a):
    p=FORGE;c=SceneryCanvas(a);_ground(c,.70,p['rock'],p['rock_light'])
    for x,w,h in ((.045,.15,.31),(.234,.12,.23),(.44,.19,.38),(.72,.11,.27),(.855,.097,.21)):
        _kiln(c,x,w,h,.70,p)
    # Individual localized light stays on the same bank card.
    layer=_finish(a,c,'fired brick')
    for x,w in ((.045,.15),(.234,.12),(.44,.19),(.72,.11),(.855,.097)):
        a.light(layer,a.spot(x+w/2,.675,.095,2,squash=1.25)*layer[:,:,3],p['kiln'],.28)
    return layer


def forge_loom_halls(a):
    p=FORGE;c=SceneryCanvas(a); wood=_mix(p['rock_light'],p['copper'],.45);dark=p['near'];metal=p['brass']
    _ground(c,.79,dark,p['rock_light'])
    for x,w,h in ((.07,.21,.39),(.38,.16,.31),(.65,.25,.44)):
        y=.79;top=y-h
        # Side frames, warp beam, reed, woven cloth and take-up beam.
        for u in (x,x+w):
            c.rect(u-.008,top,u+.008,y,wood);c.rect(u-.017,y-.015,u+.017,y,wood)
            c.line([(u-.004,top+.004),(u-.004,y-.015)],p['rock_light'],.003)
        c.rect(x-.009,top,x+w+.009,top+.016,wood)
        c.rect(x+.01,top+.027,x+w-.01,top+.045,metal)
        c.rect(x+.014,top+h*.46,x+w-.014,top+h*.46+.012,wood)
        for j in range(1,32):
            xx=x+w*j/32;col=_mix(THREADS[(j//4)%len(THREADS)],p['rock'],.27)
            c.line([(xx,top+.045),(xx,top+h*.70)],col,.0016)
        c.rect(x+.012,top+h*.67,x+w-.012,top+h*.84,_mix(THREADS[0],p['rock'],.28))
        for j in range(9):
            yy=top+h*.67+j*h*.017;c.line([(x+.013,yy),(x+w-.013,yy)],_mix(THREADS[j%5],p['rock'],.27),.003)
        c.rect(x+.006,top+h*.83,x+w-.006,top+h*.86,metal)
        c.line([(x+.018,y-.015),(x+w*.45,top+h*.86)],wood,.006)
        c.line([(x+w-.018,y-.015),(x+w*.55,top+h*.86)],wood,.006)
    return _finish(a,c,'woven fibers')


def _vase(c,x,y,w,h,col,shade):
    pts=[(x-w*.24,y),(x-w*.43,y-h*.20),(x-w*.48,y-h*.43),(x-w*.32,y-h*.69),
         (x-w*.20,y-h*.87),(x-w*.25,y-h),(x+w*.25,y-h),(x+w*.20,y-h*.87),
         (x+w*.32,y-h*.69),(x+w*.48,y-h*.43),(x+w*.43,y-h*.20),(x+w*.24,y)]
    c.poly(pts,col);c.oval(x,y-h,w*.25,.003,shade)
    c.line([(x-w*.20,y-h*.85),(x-w*.31,y-h*.54),(x-w*.26,y-h*.28)],_mix(col,(255,220,180),.35),.003)
    c.line([(x-w*.38,y-h*.30),(x+w*.38,y-h*.30)],shade,.002)


def forge_making_benches(a):
    p=FORGE;c=SceneryCanvas(a);wood=_mix(p['rock_light'],p['copper'],.38)
    _ground(c,.79,p['near'],p['rock_light'])
    for x,w,kind in ((.06,.23,'pottery'),(.37,.21,'carving'),(.68,.25,'pottery')):
        y=.63 if kind=='pottery' else .65
        for u in (x+.016,x+w-.016):c.rect(u-.009,y,u+.009,.79,wood)
        c.rect(x+.012,.744,x+w-.012,.756,wood);c.rect(x-.009,y,x+w+.009,y+.019,wood)
        c.line([(x-.009,y),(x+w+.009,y)],p['rock_light'],.003)
        if kind=='pottery':
            for j in range(3):
                cx=x+w*(.19+.30*j);h=.07+(j%2)*.03
                _vase(c,cx,y,.041+.007*(j%2),h,_mix(p['clay'],p['ember'],.1+.09*j),p['rock'])
            c.rect(x+.023,.748,x+w-.023,.752,p['clay'])
            _vase(c,x+w*.67,.744,.045,.045,p['clay'],p['rock'])
        else:
            # A partly carved stone block with a faceted relief, plus a
            # mallet and chisel lying on the bench.
            cx=x+w*.40;col=(168,143,127);dark=(105,83,75)
            c.rect(cx-.045,y-.14,cx+.045,y,col);c.poly([(cx+.02,y-.14),(cx+.045,y-.14),(cx+.045,y),(cx+.02,y)],dark)
            c.poly([(cx-.025,y-.015),(cx-.037,y-.046),(cx-.018,y-.068),(cx-.025,y-.104),(cx,y-.124),
                    (cx+.025,y-.104),(cx+.017,y-.067),(cx+.034,y-.042),(cx+.024,y-.015)],(202,179,156))
            c.poly([(cx,y-.124),(cx+.025,y-.104),(cx+.017,y-.067),(cx,y-.052)],(137,114,101))
            c.line([(x+w*.70,y-.004),(x+w*.90,y-.004)],p['brass'],.005)
            c.rect(x+w*.67,y-.026,x+w*.73,y-.008,wood)
    return _finish(a,c,'workshop materials')
