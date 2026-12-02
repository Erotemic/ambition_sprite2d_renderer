"""Repeating submerged reef scenery, with independent solid depth cards.

The old drowned-temple theme survives as scattered masonry rather than a
repeated complete temple. Plants, rubble and their shading share a card.
Light in the water belongs to the opaque sky, not a veil over the actors.
"""
from __future__ import annotations

import math

import numpy as np

from .artkit import Art, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush

DEEP = (12, 35, 57)
FAR = (30, 77, 99)
FAR_LIGHT = (62, 112, 128)
STONE = (22, 52, 66)
STONE_LIGHT = (66, 106, 106)
KELP = (30, 72, 65)
KELP_LIGHT = (86, 130, 97)


def _layer(brush):
    pixels = np.asarray(brush.image, dtype=np.float32)
    pixels[:, :, 3] /= 255.
    return pixels


def lit_water(art):
    layer = art.opaque(art.ramp([
        (0., (128, 210, 208)), (.20, (55, 151, 166)),
        (.40, (26, 103, 132)), (.65, (15, 62, 93)),
        (.87, DEEP), (1., (8, 26, 47)),
    ]))
    # Broad shafts refracted by surface waves. The envelope and periodic
    # phase keep the left/right seam quiet, without repeating a light source.
    u, v = art.u, art.v
    envelope = np.sin(math.pi*u)**2
    rays = np.zeros_like(u)
    for x, width, slant, strength in ((.09,.055,.11,.22),(.23,.021,-.09,.13),
        (.37,.07,.16,.24),(.57,.029,.10,.14),(.73,.063,-.14,.20),(.91,.038,-.09,.15)):
        centre = x+slant*(v-.14)
        ray = np.exp(-((u-centre)/(width*(.65+v)))**2)
        rays += strength*ray
    falloff = smoothstep(.86,.16,v)
    art.light(layer, rays*envelope*falloff,(132,215,207),.72)
    # Caustic lines are a faint refracted pattern near the upper water,
    # irregular and broken, not opaque white cracks across the view.
    net = art.noise('refracted surface',cells=23,octaves=2,stretch=1.8)
    folds = np.exp(-((net-.51)/.037)**2)
    art.light(layer, folds*envelope*smoothstep(.46,.20,v), (136,219,218), .15)
    # Fine suspended particles with muted contrast, far behind the play.
    b = LandscapeBrush(art)
    rng=art.rand('plankton')
    for _ in range(340):
        x,y=rng.uniform(.025,.975),rng.uniform(.18,.80)
        r=rng.uniform(.00042,.00125)
        base=mix((37,103,132),(15,56,84),max(0,min(1,(y-.3)/.45)))
        b.ellipse(x,y,r,r*.7,mix(base,(128,186,179),rng.uniform(.12,.33)))
    b.composite(layer)
    return layer


def _floor(b, points, color):
    b.polygon(points+[(1.,1.),(0.,1.)],color)


def _rock(b, rng, x, y, w, h, color, light):
    """Weathered reef stone with curved crown and interrupted sediment beds."""
    count=15
    profile=[]
    phase=rng.uniform(0,math.tau)
    for i in range(count):
        t=i/(count-1)
        dome=math.sin(math.pi*t)**.72
        # Vary the outline without creating a uniform set of polygon peaks.
        dome*=.89+.095*math.sin(t*11+phase)+.055*math.cos(t*27-phase)
        dome*=1+rng.uniform(-.06,.06)
        profile.append((x+w*(t-.5)*1.1,y-h*dome))
    b.polygon(profile,scale(color,.77))
    def edge(f):
        return [(u,v+(y-v)*f) for u,v in profile]
    # Curved, layered erosion rather than a single faceted gemstone.
    for i,(a,z) in enumerate(zip((0.,.15,.35,.59,.81),(.15,.35,.59,.81,1.))):
        c=mix(color,light,(.56,.35,.27,.18,.08)[i])
        b.polygon(edge(a)+edge(z)[::-1],c)
        if i:
            for j in range(1,count-3,4):
                if rng.random()<.8:
                    b.line(edge(a)[j:j+rng.choice((2,3,4))],.0012,scale(c,.74))
    for j in (3,7,11):
        f=rng.uniform(.29,.77)
        p=profile[j]; q=edge(f)[j+1]; r=edge(.93)[max(1,j-1)]
        b.line([p,q,r],.0013,scale(color,.68))
        # Softly colored plane on one side of the fracture.
        b.polygon([p,profile[j+1],edge(f)[j+2],q],mix(color,light,.28))
    for j in range(2,count-2):
        if rng.random()<.65:
            u,v=profile[j]
            v+=h*rng.uniform(.09,.21)
            # Small encrusting mineral/algal patches, not floating dots.
            r=w*rng.uniform(.022,.051)
            b.ellipse(u,v,r,r*.37,mix(color,light,rng.uniform(.31,.55)))
    return profile


def _masonry(b,rng,x,y,w,h,rows):
    """Low, broken ruin walls with staggered blocks; no complete monument."""
    mortar=(24,62,82); stone=(48,91,107)
    for j in range(rows):
        yy=y-j*h
        count=max(1,round(w/.034)-j//2)
        start=x-w*.5+(j%2)*.011+j*.006
        for k in range(count):
            u=start+k*.034
            dx=.032 if k!=count-1 else rng.uniform(.019,.030)
            height=h*rng.uniform(.83,1.)
            color=mix(stone,FAR_LIGHT,rng.uniform(.04,.32))
            pts=[(u,yy),(u+.001,yy-height+.002),(u+dx*.8,yy-height),
                 (u+dx,yy-height+.003),(u+dx,yy)]
            b.polygon(pts,mortar)
            b.polygon([(u+.002,yy-.002),(u+.002,yy-height+.003),
                       (u+dx*.8,yy-height+.002),(u+dx-.002,yy-height+.004),
                       (u+dx-.002,yy-.002)],color)
            b.line([(u+.003,yy-height+.004),(u+dx*.78,yy-height+.003)],.001,mix(color,FAR_LIGHT,.45))


def distant_reef(art):
    b=LandscapeBrush(art); rng=art.rand('drowned shelves')
    # Overlapping low silhouettes and one broken escarpment. Continuous
    # seabed starts and ends at the same height and color.
    _floor(b,[(0,.67),(.03,.67),(.14,.60),(.24,.63),(.33,.56),(.41,.59),
              (.52,.66),(.65,.59),(.76,.56),(.86,.63),(.97,.67),(1.,.67)],(34,83,105))
    for x,w,h,y in ((.11,.12,.085,.665),(.22,.20,.13,.677),(.38,.15,.19,.65),
                     (.51,.12,.06,.695),(.67,.24,.14,.687),(.83,.14,.10,.69)):
        _rock(b,rng,x,y,w,h,FAR,FAR_LIGHT)
    # Remnants of the original drowned ruin: two broken wall runs and
    # column drums, with enough missing fabric to read as scattered ruins.
    _masonry(b,rng,.24,.665,.14,.026,4)
    _masonry(b,rng,.72,.675,.17,.023,3)
    for x,y,r,h in ((.31,.66,.013,.12),(.60,.675,.017,.06),(.83,.68,.013,.085)):
        c=(45,88,105)
        b.polygon([(x-r,y),(x-r,y-h),(x+r*.7,y-h-.006),(x+r,y)],c)
        b.ellipse(x,y-h,r,.0045,mix(c,FAR_LIGHT,.45))
        for j in range(1,4):
            u=x-r+j*r*.45
            b.line([(u,y-h+.005),(u,y-.008)],.0012,scale(c,.79))
        b.line([(x-r,y-h*.48),(x+r,y-h*.48)],.0014,scale(c,.79))
    _floor(b,[(0,.72),(.04,.72),(.14,.687),(.31,.705),(.44,.68),(.58,.72),
              (.70,.692),(.84,.705),(.96,.72),(1.,.72)],(28,67,90))
    return _layer(b)


def _blade(b, root, tip, bend, width, color, light):
    """Curved tapered leaf with a fold, not a straight stalk with ovals."""
    dx,dy=tip[0]-root[0],tip[1]-root[1]
    length=max(math.hypot(dx,dy),1e-8); nx,ny=-dy/length,dx/length
    centre=[]; left=[]; right=[]
    for i in range(15):
        t=i/14.; offset=bend*math.sin(math.pi*t)
        x=root[0]+dx*t+nx*offset; y=root[1]+dy*t+ny*offset
        w=width*(math.sin(math.pi*t)**.67)
        centre.append((x,y)); left.append((x+nx*w,y+ny*w)); right.append((x-nx*w,y-ny*w))
    b.polygon(left+right[::-1],color)
    b.polygon(left+centre[::-1],light)
    if width>.0028:
        b.line(centre,.00075,mix(color,light,.65))


def _kelp(b,rng,x,y,h,lean,foreground=False):
    """A flexible stipe with long alternating lanceolate blades."""
    dark=(10,35,43) if foreground else KELP
    light=(30,69,65) if foreground else KELP_LIGHT
    phase=rng.uniform(-1.5,1.5)
    def centre(t):
        return x+lean*t*t+h*.085*math.sin(phase+math.tau*t)*t,y-h*t
    pts=[centre(i/32) for i in range(33)]
    b.line(pts,max(.0012,h*.011),mix(dark,light,.30))
    for i in range(1,12):
        t=i/12.; u,v=centre(t)
        side=-1 if i%2 else 1
        extent=h*rng.uniform(.14,.27)*(1-.54*t)
        tip=(u+side*extent*.75+lean*.12,v-extent*rng.uniform(.48,.78))
        c=mix(dark,light,rng.uniform(.13,.36))
        _blade(b,(u,v),tip,side*extent*.21,extent*rng.uniform(.095,.17),c,mix(c,light,.32))
        if i%3==1:
            b.ellipse(u,v,.002,.0022,mix(c,light,.25))
    u,v=centre(1.)
    _blade(b,centre(.87),(u+lean*.09,v-h*.035),h*.014,h*.012,dark,mix(dark,light,.45))


def _grass(b,rng,x,y,h,n=9,foreground=False):
    low=(10,34,41) if foreground else (25,67,65)
    high=(27,61,58) if foreground else (71,112,83)
    for _ in range(n):
        u=x+rng.uniform(-.012,.012); extent=h*rng.uniform(.42,1.)
        spread=.19 if foreground else .55
        tip=(u+rng.uniform(-spread,spread)*extent,y-extent)
        c=mix(low,high,rng.uniform(.10,.55))
        bend=.08 if foreground else .23
        _blade(b,(u,y),tip,rng.uniform(-bend,bend)*extent,extent*rng.uniform(.022,.051),c,mix(c,high,.28))


def _coral(b,rng,x,y,h,kind):
    """Three distinct reef growth forms; colors muted by underwater depth."""
    if kind=='antler':
        color=(132,103,108); light=(184,145,137); dark=(85,72,86)
        def branch(a,angle,length,depth):
            tip=(a[0]+math.cos(angle)*length,a[1]-math.sin(angle)*length)
            width=max(.0017,h*(.045+.028*depth))
            mid=((a[0]+tip[0])*.5+rng.uniform(-.12,.12)*length,(a[1]+tip[1])*.5)
            b.line([a,mid,tip],width,dark)
            b.line([a,mid,tip],width*.69,color)
            b.ellipse(*tip,width*.31,width*.30,light)
            if depth:
                for d in (-1,1):
                    branch(tip,angle+d*rng.uniform(.28,.60),length*rng.uniform(.58,.78),depth-1)
        for angle in (1.1,1.72,2.20):
            branch((x,y),angle,h*.40,2)
    elif kind=='fan':
        c=(111,91,124); hi=(148,128,146)
        # A network of radial ribs and secondary bridges forms an open fan.
        ribs=[]
        for i in range(10):
            ang=.42+i*2.3/9
            end=(x+math.cos(ang)*h*.70,y-math.sin(ang)*h)
            curve=[(x+(end[0]-x)*t**1.25,y+(end[1]-y)*t) for t in np.linspace(0,1,11)]
            b.line(curve,.0019,c); ribs.append(curve)
        for j in range(3,11,2):
            b.line([r[j] for r in ribs],.0012,c)
        for i in range(9):
            b.line([ribs[i][4],ribs[i+1][6],ribs[i][8],ribs[i+1][10]],.0008,hi)
        b.line([(x,y+.005),(x,y-h*.33)],.0034,c)
    elif kind=='sponge':
        for i in range(5):
            u=x+(i-2)*h*.25+rng.uniform(-.003,.003)
            tall=h*rng.uniform(.43,1.); w=h*rng.uniform(.10,.16)
            top=y-tall; lean=rng.uniform(-.3,.3)*tall
            c=mix((97,111,86),(155,147,105),rng.uniform(.18,.68))
            b.polygon([(u-w*.65,y),(u+lean-w,top),(u+lean+w,top),
                       (u+w*.65,y)],c)
            b.polygon([(u,y),(u+lean+w*.50,top),(u+lean+w,top),(u+w*.65,y)],scale(c,.77))
            b.ellipse(u+lean,top,w,w*.34,mix(c,(185,179,136),.36))
            b.ellipse(u+lean,top,w*.70,w*.19,scale(c,.49))
            b.line([(u-w*.43,y-.005),(u+lean-w*.64,top+.006)],.001,scale(c,1.13))


def coral_garden(art):
    b=LandscapeBrush(art); rng=art.rand('reef gardens')
    # Open sand channels between gardens, with different elevations and
    # vegetation density. Keep the quiet outer strip identical at both ends.
    _floor(b,[(0,.742),(.04,.742),(.12,.708),(.22,.70),(.31,.742),(.43,.756),
              (.52,.704),(.62,.685),(.72,.738),(.82,.72),(.93,.747),(.97,.742),(1.,.742)],STONE)
    # Roots sit on their own card. Kelp behind the stones has its base
    # occluded by the reef, not by an unrelated parallax layer.
    for x,y,h,lean in ((.13,.716,.31,-.036),(.17,.71,.24,.028),(.19,.709,.35,.04),
        (.35,.747,.19,-.022),(.51,.71,.26,.039),(.54,.707,.35,-.028),
        (.58,.70,.19,-.04),(.79,.731,.32,-.034),(.85,.736,.22,.039),(.88,.74,.27,.011)):
        _kelp(b,rng,x,y,h,lean)
    profiles=[]
    for x,y,w,h in ((.11,.731,.095,.10),(.20,.727,.17,.157),(.29,.747,.10,.06),
        (.41,.76,.085,.047),(.53,.73,.14,.123),(.62,.718,.115,.185),
        (.70,.746,.12,.06),(.83,.751,.16,.106),(.91,.75,.07,.051)):
        profiles.append(_rock(b,rng,x,y,w,h,STONE,STONE_LIGHT))
    # Colonies at varied elevations, with their bases overlapping actual
    # rock faces or the sand. No evenly spaced row of identical coral trees.
    for x,y,h,kind in ((.106,.661,.068,'fan'),(.158,.642,.080,'antler'),
        (.235,.652,.052,'sponge'),(.281,.716,.048,'antler'),(.384,.744,.051,'sponge'),
        (.491,.682,.082,'fan'),(.563,.658,.074,'sponge'),(.644,.596,.076,'antler'),
        (.692,.705,.071,'fan'),(.814,.680,.078,'antler'),(.885,.707,.049,'sponge')):
        # Rest each colony on the uppermost rock surface at its root, if
        # present. A small overlap hides the attachment in the stone.
        surfaces=[float(np.interp(x,[p[0] for p in profile],[p[1] for p in profile]))
                  for profile in profiles if profile[0][0]<=x<=profile[-1][0]]
        if surfaces:
            y=min(surfaces)+.005
        _coral(b,rng,x,y,h,kind)
    for x,y,h in ((.081,.713,.049),(.24,.703,.06),(.32,.745,.046),(.42,.748,.054),
                  (.577,.712,.052),(.733,.735,.057),(.85,.743,.047),(.93,.745,.039)):
        _grass(b,rng,x,y,h)
    # Low encrusting growth around the rock crowns (small irregular colonies
    # rather than another layer of repeating silhouettes).
    for profile in profiles:
        for j in (3,6,10):
            if rng.random()<.52:
                x,y=profile[j]
                for k in range(4):
                    dx=(k-1.5)*.0025
                    r=rng.uniform(.002,.0035)
                    b.ellipse(x+dx,y+.002-r*.38,r,r*.76,
                              mix((56,91,83),(104,118,92),rng.uniform(.2,.72)))
    # Discontinuous sand ripples only on the continuous bed; edges remain flat.
    for _ in range(68):
        x=rng.uniform(.045,.955); y=rng.uniform(.768,.95); w=rng.uniform(.009,.033)
        b.line([(x-w*.5,y),(x,y-.002),(x+w*.5,y)],.0012,mix(STONE,STONE_LIGHT,.13))
    return _layer(b)


def foreground(art):
    b=LandscapeBrush(art); rng=art.rand('near seagrass')
    # The dark near blades are genuine silhouettes. Their roots are below
    # the screen and their tips are restricted to the lower margin.
    for x,h in ((.12,.39),(.16,.36),(.38,.38),(.42,.34),(.72,.36),(.88,.39)):
        _grass(b,rng,x,1.,h,6,foreground=True)
    return _layer(b)


def kelp_forest(art):
    """Dense but staggered tall kelp stands over a rocky, low-contrast bed."""
    b = LandscapeBrush(art)
    rng = art.rand('kelp forest')
    bed = [(0,.742),(.04,.742),(.12,.721),(.27,.735),(.40,.756),
           (.54,.717),(.64,.729),(.79,.751),(.90,.728),(.96,.742),(1.,.742)]
    _floor(b,bed,STONE)
    # Clumps of different size leave two substantial openings in the water.
    for centre,count,spread,height in ((.17,8,.18,.36),(.45,4,.11,.23),(.75,10,.21,.40)):
        for i in range(count):
            x=centre+spread*(i/(count-1)-.5)+rng.uniform(-.007,.007)
            y=float(np.interp(x,[p[0] for p in bed],[p[1] for p in bed]))+.007
            _kelp(b,rng,x,y,height*rng.uniform(.57,1.12),rng.uniform(-.045,.045))
    for x,y,w,h in ((.12,.748,.12,.06),(.24,.748,.15,.078),(.43,.763,.11,.042),
                     (.56,.739,.17,.084),(.72,.758,.105,.051),(.84,.747,.15,.092)):
        _rock(b,rng,x,y,w,h,STONE,STONE_LIGHT)
    for x in (.096,.29,.38,.55,.65,.87,.915):
        y=float(np.interp(x,[p[0] for p in bed],[p[1] for p in bed]))+.004
        _grass(b,rng,x,y,rng.uniform(.04,.075),n=7)
    for _ in range(64):
        x=rng.uniform(.05,.95); y=rng.uniform(.777,.94); w=rng.uniform(.008,.03)
        b.line([(x-w*.5,y),(x,y-.0017),(x+w*.5,y)],.0011,mix(STONE,STONE_LIGHT,.12))
    return _layer(b)


def sandy_bed(art):
    """Open submerged slopes, without ruins or tall plants."""
    b = LandscapeBrush(art)
    rng = art.rand('sandy bed')
    base = (41,84,100)
    rim = [(0,.715),(.04,.715),(.16,.662),(.28,.689),(.41,.649),
           (.55,.704),(.72,.660),(.86,.685),(.96,.715),(1.,.715)]
    _floor(b,rim,base)
    for i in range(5):
        f=(i+1)/6
        stripe=[(u,v+(1-v)*f*.75) for u,v in rim]
        _floor(b,stripe,mix(base,(20,55,78),f*.65))
    for x,y,w,h in ((.13,.71,.13,.045),(.35,.708,.14,.036),(.69,.705,.15,.06),(.85,.712,.09,.035)):
        _rock(b,rng,x,y,w,h,FAR,FAR_LIGHT)
    for _ in range(110):
        x=rng.uniform(.05,.95); y=rng.uniform(.735,.95); w=rng.uniform(.008,.037)
        b.line([(x-w*.5,y),(x,y-.0015),(x+w*.5,y)],.0009,mix(base,FAR_LIGHT,.19))
    return _layer(b)
