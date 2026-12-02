"""Repeatable landscape alternatives for the early History atlas.

The existing region-specific painters and their cultural scenes stay intact.
Reuse their palettes and established flora, not their individual animals,
camps, monuments, or painted rock art. Land and objects rooted on it share
one depth plane. These are illustrative environment cards, not reconstructions
of specific archaeological sites.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import mix, scale, smoothstep
from .botanical_cards import _tree_fern
from .fantasy_landscape import LandscapeBrush, _leaf_mass, _limb
from .forest_grove import _layer, _leaf, _profile
from .history_origins import SAVANNA, GREEN_SAHARA, ICE_AGE, SAHUL, HIGHLANDS
from .parts import cumulus


def _sky(art, p, floor, *, cloud=True, aurora=False):
    layer = art.opaque(art.ramp([(0., scale(p['top'], .86)), (.28, p['top']),
        (.47, p['mid']), (.61, p['low']), (.78, mix(p['low'], floor, .63)),
        (1., floor)]))
    edge = smoothstep(.03, .14, art.u) * smoothstep(.97, .86, art.u)
    if cloud:
        light = p.get('cloud', mix(p['low'], (250, 243, 227), .45))
        dark = p.get('cloud_shadow', mix(p['mid'], p['low'], .26))
        clouds = cumulus(art, 'history cloud banks', .40, .13, 4.8, .46, light, dark)
        clouds[:, :, 3] *= edge * .87
        layer = art.over(layer, clouds)
    else:
        dust = art.noise('horizon haze', cells=7., octaves=3, stretch=6.)
        art.tint(layer, edge * smoothstep(.45, .78, dust) *
                 np.exp(-((art.v-.48)/.12)**2), p['low'], .28)
    if aurora:
        # Soft curtains rather than a repeated sun or a painted particle field.
        for phase, y, col in ((.2, .34, p['aurora']), (2.0, .31, p['aurora_violet'])):
            centre = y + .043*np.sin(math.tau*1.4*art.u+phase)
            band = np.exp(-((art.v-centre)/.020)**2)
            drapes = .38 + .62*smoothstep(.25, .82, art.noise(
                ('aurora', phase), cells=21., octaves=2, stretch=.12))
            art.light(layer, band*edge*drapes, col, .46)
    art.grain(layer, 'textbook atmosphere', .75)
    return layer


def history_rift_dawn(art):
    return _sky(art, SAVANNA, SAVANNA['earth'], cloud=False)


def history_sahara_morning(art):
    return _sky(art, GREEN_SAHARA, GREEN_SAHARA['grass'])


def history_glacial_twilight(art):
    return _sky(art, ICE_AGE, ICE_AGE['snow_shadow'], cloud=False, aurora=True)


def history_sahul_twilight(art):
    return _sky(art, SAHUL, SAHUL['earth_dark'], cloud=False)


def history_highlands_clouds(art):
    return _sky(art, HIGHLANDS, HIGHLANDS['forest'])


def _ground(b, base, amp, phase, colors):
    # Flat shoulders prevent asymmetric antialiasing at both edges, even
    # when publishing a smaller quality variant.
    def surface(x):
        return _profile(np.clip((x-.035)/.93, 0., 1.), base, amp, phase)
    xs = np.linspace(0., 1., 321)
    for d, col in zip((0., .022, .065, .13), colors):
        b.polygon(list(zip(xs, surface(xs)+d))+[(1., 1.), (0., 1.)], col)
    return surface


def _finish(art, b, tag):
    layer = _layer(b)
    edge = np.sin(math.pi*art.u)**2
    noise = art.noise((tag, 'surface'), cells=13., octaves=3, stretch=1.8)
    art.shade(layer, layer[:, :, 3]*edge*(1-noise), .055)
    art.grain(layer, tag, .8)
    return layer


def _grasses(b, rng, x, y, h, color, count=8):
    for i in range(count):
        u = x + rng.uniform(-.014, .014)
        length = h*rng.uniform(.35, 1.)
        lean = rng.uniform(-.55, .65)*length
        c = scale(color, rng.uniform(.83, 1.18))
        b.polygon([(u-.0012, y), (u+lean*.28, y-length*.55),
                   (u+lean, y-length), (u+lean*.43+.001, y-length*.44),
                   (u+.0012, y)], c)
        if i % 3 == 0:
            b.ellipse(u+lean, y-length+.001, .0015, length*.085, scale(c, 1.14))


def _rock(b, rng, x, y, w, h, color):
    outline = [(x-w*.55,y), (x-w*.48,y-h*.43), (x-w*.27,y-h*.85),
               (x+w*.06,y-h), (x+w*.39,y-h*.72), (x+w*.53,y-h*.20),
               (x+w*.34,y+.003)]
    b.polygon(outline, scale(color,.74))
    b.polygon(outline[1:5]+[(x+w*.07,y-h*.38),(x-w*.28,y-h*.19)],color)
    b.polygon([outline[3],outline[4],outline[5],(x+w*.07,y-h*.38)],scale(color,.86))
    b.line(outline[2:4], .0014, scale(color,1.18))
    for i in range(2):
        u=x+rng.uniform(-.20,.18)*w; v=y-h*rng.uniform(.42,.70)
        b.line([(u-w*.10,v),(u,v-h*.08),(u+w*.14,v-h*.02)],.001,scale(color,.83))


def _pool(b, rng, x, y, w, h, water, bank):
    # Water, bank and its horizontal ripples are fixed to the same card.
    points=[]
    for i in range(56):
        a=i*math.tau/56
        r=1+.07*math.sin(3*a+1.1)+.042*math.cos(7*a)
        points.append((x+w*.5*r*math.cos(a), y+h*.5*r*math.sin(a)))
    b.polygon([(x+(u-x)*1.055,y+(v-y)*1.19) for u,v in points],bank)
    b.polygon(points,water)
    for i in range(26):
        dy=rng.uniform(-.33,.33)*h
        dx=rng.uniform(-.28,.28)*w
        width=w*rng.uniform(.025,.10)
        b.line([(x+dx-width,y+dy),(x+dx+width,y+dy)], .0012,
               mix(water,(220,220,194),rng.uniform(.18,.48)))


def _scarp(b, rng, x, y, w, h, color, *, tableland=False):
    # Broken flat-topped outcrop, broad talus apron. Every bedding line is
    # clipped by construction to the appropriate face.
    profile=[(-.5,0),(-.45,.20),(-.37,.41),(-.31,.48),(-.26,.84),
             (-.12,.96),(.03,.92),(.14,1),(.22,.91),(.30,.70),
             (.34,.50),(.42,.23),(.5,0)]
    if tableland:
        profile=[(-.5,0),(-.44,.12),(-.36,.38),(-.31,.57),(-.29,.89),
                 (-.22,.97),(-.08,1),(.06,.97),(.23,.98),(.31,.91),
                 (.34,.62),(.39,.38),(.46,.17),(.5,0)]
    # A distinct fracture profile at each site. Keep the ends at ground.
    cap=[(x+w*u,y-h*max(0,min(1.04,v+rng.uniform(-.07,.07)*math.sin(math.pi*(u+.5)))))
         for u,v in profile]
    b.polygon(cap+[(x+w*.5,y+.018),(x-w*.5,y+.018)], scale(color,.76))
    for j,(a,z) in enumerate(zip(cap,cap[1:])):
        a2=(x+(a[0]-x)*.84,y+.005); z2=(x+(z[0]-x)*.84,y+.005)
        face=scale(color,rng.uniform(.84,1.08)*(1.04 if j<6 else .92))
        b.polygon([a,z,z2,a2],face)
        for t in (.13,.29,.44,.67,.81):
            p=(a[0]+(a2[0]-a[0])*t,a[1]+(a2[1]-a[1])*t)
            q=(z[0]+(z2[0]-z[0])*t,z[1]+(z2[1]-z[1])*t)
            width=.0018 if tableland else .0011
            b.line([p,((p[0]+q[0])*.5,(p[1]+q[1])*.5+rng.uniform(-.002,.002)),q],
                   width,scale(face,1.16 if t==.13 else .83))
        # Slanted fracture patches and rubble at the foot, rather than an
        # uninterrupted straight base under every outcrop.
        if j%3==1:
            xx=(a2[0]+z2[0])*.5; ww=abs(z2[0]-a2[0])
            b.polygon([(xx-ww*.7,y+.012),(xx-ww*.2,y-h*.18),
                       (xx+ww*.48,y-h*.065),(xx+ww*.9,y+.015)],scale(face,.86))
    b.line(cap[3:10],.0018,scale(color,1.17))


def _thorn(b, rng, x, y, h, bark, leaf):
    """Umbrella thorn: wide, layered crown on an asymmetrically forked trunk."""
    lean=h*rng.uniform(-.14,.14); w=h*.035
    fork=(x+lean*.35,y-h*.45)
    lit=scale(bark,1.25); dark=scale(bark,.73)
    _limb(b,[(x,y+.006,w*1.5),(x+lean*.12,y-h*.19,w),(*fork,w*.75)],bark,lit,dark)
    for j in range(5):
        t=(j-2)/2
        tip=(x+lean+t*h*.34,y-h*(.80+.13*(1-abs(t)))+rng.uniform(-.014,.014))
        bend=(fork[0]+(tip[0]-fork[0])*.55,fork[1]+(tip[1]-fork[1])*.34)
        _limb(b,[(*fork,w*.58),(*bend,w*.36),(*tip,w*.075)],bark,lit,dark)
        cc=scale(leaf,rng.uniform(.89,1.12))
        _leaf_mass(b,rng,*tip,h*rng.uniform(.13,.19),h*rng.uniform(.045,.072),
                   cc,scale(cc,1.20),scale(cc,.74),1)
    for t in (-.23,.08,.24):
        cx=x+lean+t*h; cy=y-h*.91
        _leaf_mass(b,rng,cx,cy,h*.13,h*.047,leaf,scale(leaf,1.18),scale(leaf,.83),1)


def history_rift_escarpments(art):
    b=LandscapeBrush(art); rng=art.rand('rift escarpments')
    _ground(b,.576,.026,2.1,[(147,130,127),(175,144,119),(190,151,111)])
    g=_ground(b,.614,.019,.8,[(193,155,97),(200,165,108),(181,143,92)])
    for x,w,h in ((.28,.43,.185),(.67,.22,.073),(.86,.15,.105)):
        _scarp(b,rng,x,g(x)+.013,w,h,(165,111,87))
    for x in (.17,.44,.74,.87):
        _thorn(b,rng,x,g(x)+.035,rng.uniform(.025,.051),(121,88,69),(126,116,76))
    _pool(b,rng,.58,.661,.23,.034,(116,150,156),(169,146,101))
    return _finish(art,b,'rift rock')


def history_rift_thorn_groves(art):
    b=LandscapeBrush(art); rng=art.rand('umbrella thorn grove')
    g=_ground(b,.665,.027,3.7,[(166,130,73),(185,148,86),(159,113,68),(132,90,57)])
    for x,h in ((.205,.275),(.37,.15),(.60,.33),(.82,.21)):
        _thorn(b,rng,x,g(x)+.013,h,(109,79,55),(100,109,58))
    for x in (.073,.24,.40,.49,.74,.89):
        y=g(x)+.032
        _grasses(b,rng,x,y,rng.uniform(.034,.063),(199,161,85),11)
        if x in (.24,.74):
            _rock(b,rng,x,y+.009,.035,.027,(145,105,72))
    return _finish(art,b,'thorn country')


def history_sahara_lake_country(art):
    b=LandscapeBrush(art);rng=art.rand('green sahara lakes')
    _ground(b,.575,.038,.9,[(144,166,146),(150,178,134),(157,176,106)])
    g=_ground(b,.617,.023,3.3,[(145,170,98),(157,179,105),(135,158,89)])
    for x,w,h in ((.14,.20,.082),(.83,.26,.13)):
        _scarp(b,rng,x,g(x)+.014,w,h,(192,123,83))
    for x,y,w,h in ((.35,.652,.24,.034),(.66,.667,.31,.048)):
        _pool(b,rng,x,y,w,h,(75,140,151),(174,177,108))
        for u in (x-w*.39,x+w*.36):
            _grasses(b,rng,u,y+h*.25,.021,(103,129,62),8)
    return _finish(art,b,'green sahara lake banks')


def _papyrus(b,rng,x,y,h,color):
    for j in range(7):
        root=x+rng.uniform(-.012,.012); lean=rng.uniform(-.025,.025)
        tip=(root+lean,y-h*rng.uniform(.62,1.))
        b.line([(root,y),(root+lean*.36,y-h*.36),tip],.0017,scale(color,.82))
        for k in range(11):
            a=-math.pi+k*math.pi/10
            r=h*rng.uniform(.13,.20)
            end=(tip[0]+r*math.cos(a),tip[1]+r*math.sin(a))
            b.line([tip,end],.00085,scale(color,rng.uniform(.93,1.20)))
            b.ellipse(*end,.0014,.0016,scale(color,1.16))


def history_sahara_reed_shore(art):
    b=LandscapeBrush(art);rng=art.rand('lake margins')
    g=_ground(b,.66,.022,.6,[(120,148,78),(151,169,88),(128,148,74),(107,125,61)])
    for x,y,w,h in ((.23,.674,.29,.054),(.69,.669,.37,.045)):
        _pool(b,rng,x,y,w,h,(64,129,138),(167,159,95))
        for u in (x-w*.43,x-w*.30,x+w*.29,x+w*.45):
            _papyrus(b,rng,u,y+h*.32,rng.uniform(.07,.14),(98,128,55))
    for x in (.10,.40,.49,.91):
        _grasses(b,rng,x,g(x)+.020,.055,(159,161,74),12)
    for x,w,h in ((.14,.08,.038),(.51,.11,.055),(.88,.065,.026)):
        _rock(b,rng,x,g(x)+.037,w,h,(171,129,91))
    return _finish(art,b,'reed shore')


def history_glacial_ridges(art):
    b=LandscapeBrush(art);rng=art.rand('ice field ridges')
    _ground(b,.557,.088,3.2,[(141,157,192),(168,182,206),(190,204,221)])
    _ground(b,.610,.050,.8,[(178,195,221),(198,213,232),(178,199,224)])
    # One glacial tongue runs down from the valley. Its fractured snout
    # changes height gradually, with transverse cracks and exposed blue ice.
    g=_ground(b,.654,.011,2.9,[(202,218,235),(185,205,225),(198,217,233)])
    xs=np.linspace(.045,.955,55)
    crest=[]
    for x in xs:
        t=(x-.045)/.91
        envelope=math.sin(math.pi*t)**.7
        h=envelope*(.125+.048*math.sin(math.tau*1.28*t+.2)+.024*math.sin(math.tau*2.6*t))
        y=g(x)+.011-h+rng.uniform(-.012,.012)*envelope
        crest.append((x,y))
    base=[(x,g(x)+.016) for x in xs]
    b.polygon(crest+base[::-1],(140,182,213))
    # Cracks and snow bridges vary continuously along the ice; no isolated
    # polygon towers or horizontal gaps between the connected sections.
    for j in range(len(xs)-1):
        a,z=crest[j:j+2];f,q=base[j:j+2]
        c=scale((152,190,216),rng.uniform(.87,1.10))
        b.polygon([a,z,q,f],c)
        d=rng.uniform(.11,.34)
        b.polygon([a,z,(z[0],z[1]+(q[1]-z[1])*d),
                   (a[0],a[1]+(f[1]-a[1])*(d*.74))],(221,233,241))
        if j%2==0:
            x,y=a; h=f[1]-y
            crack=[a,(x+.004,y+h*.21),(x-.002,y+h*.46),
                   (x+.005,y+h*.68),(x+.003,y+h*.92)]
            b.line(crack,.0012,scale(c,.72))
            b.line([(u+.002,v) for u,v in crack[1:]],.0008,scale(c,1.14))
        if j%3==0:
            v=a[1]+(f[1]-a[1])*.54;vz=z[1]+(q[1]-z[1])*.60
            b.line([(a[0],v),(z[0],vz)],.0012,scale(c,.82))
    for j in range(22):
        x=rng.uniform(.08,.92);y=g(x)+rng.uniform(.019,.039)
        b.line([(x-.014,y),(x+.005,y-.002),(x+.018,y)],.0013,(158,187,212))
    return _finish(art,b,'glacial seracs')


def history_glacial_moraine(art):
    b=LandscapeBrush(art);rng=art.rand('tundra moraine')
    g=_ground(b,.658,.027,1.7,[(191,207,227),(216,226,236),(192,208,225),(169,192,217)])
    for x,w,h in ((.13,.12,.065),(.30,.075,.037),(.58,.13,.092),(.82,.17,.069)):
        y=g(x)+.013
        _rock(b,rng,x,y,w,h,(121,134,158))
        b.polygon([(x-w*.40,y-h*.47),(x-w*.26,y-h*.85),(x+w*.06,y-h),
                   (x+w*.39,y-h*.72),(x+w*.15,y-h*.63),(x-w*.04,y-h*.68),
                   (x-w*.17,y-h*.46)],(222,231,240))
        b.line([(x-w*.26,y-h*.83),(x+w*.06,y-h)],.0015,(241,242,245))
    for x in (.10,.23,.39,.45,.70,.90):
        y=g(x)+.037
        _grasses(b,rng,x,y,.027,(141,128,111),7)
        for j in range(4):
            u=x+rng.uniform(-.018,.018)
            b.line([(u-.015,y+.012),(u+.005,y+.010),(u+.020,y+.011)],.0012,(168,188,213))
    return _finish(art,b,'snow and moraine')


def history_sahul_red_escarpments(art):
    b=LandscapeBrush(art);rng=art.rand('sahul rock country')
    _ground(b,.574,.037,2.5,[(135,99,119),(145,97,110),(155,96,99)])
    g=_ground(b,.619,.024,.8,[(165,83,66),(182,95,64),(153,69,56)])
    for x,w,h in ((.19,.29,.088),(.52,.41,.145),(.86,.16,.082)):
        _scarp(b,rng,x,g(x)+.016,w,h,(181,95,69),tableland=True)
        # Rubble runs into the red earth at the base of the weathered rock.
        for _ in range(9):
            u=x+rng.uniform(-.43,.43)*w;v=g(u)+rng.uniform(.032,.050)
            _rock(b,rng,u,v,rng.uniform(.008,.020),rng.uniform(.006,.014),(176,91,63))
    for x in (.13,.27,.68,.87):
        _rock(b,rng,x,g(x)+.044,.046,.020,(167,90,65))
    return _finish(art,b,'red sandstone')


def _gum(b,rng,x,y,h):
    bark=(192,180,158); dark=(127,111,103); lit=(221,207,184)
    w=h*.032; lean=h*rng.uniform(-.17,.17)
    nodes=[(x,y,w*1.5),(x-lean*.12,y-h*.22,w),
           (x+lean*.38,y-h*.48,w*.57),(x+lean,y-h*.70,w*.20)]
    _limb(b,nodes,bark,lit,dark)
    for j in range(5):
        side=(-1,1)[j%2]; origin=nodes[2 if j<3 else 3]
        tip=(origin[0]+side*h*rng.uniform(.07,.24),y-h*rng.uniform(.77,.98))
        mid=(origin[0]+(tip[0]-origin[0])*.63,origin[1]-h*.10)
        _limb(b,[(*origin[:2],w*.39),(*mid,w*.24),(*tip,w*.06)],bark,lit,dark)
        col=scale((104,124,98),rng.uniform(.90,1.12))
        _leaf_mass(b,rng,*tip,h*.105,h*.064,col,scale(col,1.20),scale(col,.74),1)
        for k in range(7):
            u=tip[0]+rng.uniform(-.08,.08)*h; v=tip[1]+rng.uniform(0,.04)*h
            _leaf(b,u,v,math.pi*.50+rng.uniform(-.40,.40),h*.043,h*.007,col)
    for j in range(7):
        t=rng.uniform(.05,.39); v=y-h*t; u=x+lean*.45*t
        b.line([(u-w*.65,v),(u-w*.17,v-h*.04),(u+w*.20,v-h*.072)],.0014,dark)


def _boab(b,rng,x,y,h):
    w=h*.20;bark=(153,110,85);lit=(182,136,107);dark=(115,76,64)
    nodes=[(x,y,w*.75),(x-.016,y-h*.24,w),(x+.006,y-h*.49,w*.82),
           (x+.012,y-h*.68,w*.38)]
    _limb(b,nodes,bark,lit,dark)
    for j in range(5):
        t=(j-2)/2; tip=(x+t*h*.32,y-h*rng.uniform(.85,1.))
        mid=(x+t*h*.22,y-h*.78)
        _limb(b,[(x+t*w*.26,y-h*.60,w*.24),(*mid,w*.12),(*tip,w*.025)],bark,lit,dark)
        cc=scale((107,123,89),rng.uniform(.83,1.15))
        _leaf_mass(b,rng,*tip,h*.070,h*.041,cc,scale(cc,1.18),scale(cc,.78),1)
    for k in range(9):
        u=x+w*rng.uniform(-.64,.68)
        b.line([(u,y-h*.13),(u-.003,y-h*.29),(u+.005,y-h*.44)],.0017,scale(bark,.85))


def history_sahul_gum_woodland(art):
    b=LandscapeBrush(art);rng=art.rand('gum and boab woodland')
    g=_ground(b,.663,.023,3.1,[(165,82,53),(181,94,59),(151,68,49),(124,56,45)])
    for x,h in ((.22,.30),(.43,.26),(.63,.32),(.82,.19)):
        if x==.43:
            _boab(b,rng,x,g(x)+.013,h)
        else:
            _gum(b,rng,x,g(x)+.012,h)
    for x in (.09,.25,.36,.53,.73,.90):
        y=g(x)+.034
        _grasses(b,rng,x,y,.039,(163,140,85),10)
        if x in (.25,.73):
            _rock(b,rng,x,y+.008,.046,.031,(176,100,68))
    return _finish(art,b,'sahul woodland')


def history_highlands_forest_ridges(art):
    b=LandscapeBrush(art);rng=art.rand('highlands cloud forest')
    _ground(b,.539,.119,2.2,[(132,161,151),(141,167,154),(140,166,148)])
    _ground(b,.588,.084,3.9,[(99,145,123),(108,153,130),(113,155,131)])
    g=_ground(b,.638,.060,.4,[(72,126,95),(87,137,104),(81,129,93)])
    for start,end,n in ((.07,.29,10),(.35,.54,8),(.65,.92,13)):
        for j in range(n):
            x=start+(end-start)*(j+.5)/n; h=rng.uniform(.019,.049)
            y=g(x)+rng.uniform(.012,.027)
            _leaf_mass(b,rng,x,y-h*.47,h*.65,h*.63,(76,125,92),(112,153,117),(66,111,87),0)
    # Low, diffuse cloud banks painted into distant ridge colors; no veil
    # over the near vegetation or the player.
    layer=_finish(art,b,'highland slopes')
    edge=np.sin(math.pi*art.u)**2
    mist=np.exp(-((art.v-.565-.024*np.sin(math.tau*art.u))/.033)**2)
    art.tint(layer,layer[:,:,3]*mist*edge,(191,207,196),.27)
    return layer


def _banana(b,rng,x,y,h):
    w=h*.026; top=(x+h*.018,y-h*.56)
    _limb(b,[(x,y,w*1.3),(x+.003,y-h*.29,w),(*top,w*.70)],
          (115,137,75),(157,165,97),(78,105,58))
    for j in range(7):
        ang=-math.pi+.24+j*(math.pi-.48)/6+rng.uniform(-.13,.13)
        length=h*rng.uniform(.35,.56); wid=length*.12
        # Curved leaf blade follows a drooping rib, with short split edges.
        dx,dy=math.cos(ang),math.sin(ang)
        def at(t):
            return (top[0]+dx*length*t,top[1]+length*(dy*t+.43*t*t))
        c=scale((86,144,70),rng.uniform(.84,1.14))
        left=[];right=[]
        for k in range(17):
            t=k/16; px,py=at(t)
            span=wid*math.sin(math.pi*t)**.72*(.60 if k%4==3 else 1.)
            left.append((px-dy*span,py+dx*span))
            right.append((px+dy*span,py-dx*span))
        b.polygon(left+right[::-1],c)
        b.polygon(left+[at(k/16) for k in range(16,-1,-1)],scale(c,1.18))
        b.line([at(k/16) for k in range(17)],.0013,scale(c,.75))
        for k in range(3,15,3):
            b.line([at(k/16),right[k]],.0008,scale(c,.85))


def history_highlands_fern_gardens(art):
    b=LandscapeBrush(art);rng=art.rand('highland fern gardens')
    g=_ground(b,.664,.026,1.6,[(77,120,75),(91,133,80),(70,111,68),(54,93,62)])
    for x,h in ((.15,.25),(.32,.20),(.55,.29),(.84,.25)):
        _tree_fern(b,rng,x,g(x)+.018,h,h*.30,(106,91,65),(89,145,73))
    for x,h in ((.22,.16),(.42,.23),(.71,.23),(.91,.14)):
        _banana(b,rng,x,g(x)+.025,h)
    for x in (.08,.31,.48,.63,.79,.91):
        y=g(x)+.042
        for angle in (-2.65,-1.85,-.87,-.32):
            _leaf(b,x,y,angle,rng.uniform(.020,.046),.005,(92,137,68),(120,157,82))
    return _finish(art,b,'fern and banana garden')
