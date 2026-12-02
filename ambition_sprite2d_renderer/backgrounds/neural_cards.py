"""Reusable Cortex and Weights scenery; leave the original Neural scenes intact.

Biological tissue is curved and irregular; artificial architecture is stepped
and rectilinear. A memory frame or display is scenery, not an interactive prop.
"""
from __future__ import annotations

import math

from ._scenery_canvas import SceneryCanvas
from .artkit import mix, smoothstep
from .neural import CIRCUIT, CORTEX, _layer_net, _neuron

P = CORTEX
Q = CIRCUIT
FLESH = (134, 66, 118)
RIM = (196, 112, 157)
DEEP = (65, 36, 83)
FLUID = (74, 162, 168)
METAL = (48, 53, 90)
EDGE = (83, 97, 144)
DARK = (18, 24, 48)
TRACE = (63, 155, 199)
LAMP = (132, 220, 217)


def _finish(art, canvas, tag):
    layer = canvas.layer()
    art.grain(layer, tag, 1.15)
    return layer


def _spline(points, steps=12):
    """Sample a Catmull-Rom curve, preserving its two endpoints."""
    pp = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(pp, pp[1:], pp[2:], pp[3:]):
        for j in range(steps):
            t = j / steps
            out.append(tuple(.5 * (2*b[k] + (-a[k]+c[k])*t +
                (2*a[k]-5*b[k]+4*c[k]-d[k])*t*t +
                (-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in (0, 1)))
    return out + [points[-1]]


def _fiber(c, points, width, color, highlight, taper=.35):
    """One tapered continuous tissue strand, with a narrow offset highlight."""
    path = _spline(points)
    left, right, lit = [], [], []
    for i, (x, y) in enumerate(path):
        a = path[max(0,i-1)]; b = path[min(len(path)-1,i+1)]
        dx,dy = b[0]-a[0],b[1]-a[1]
        norm = math.hypot(dx,dy) or 1
        nx,ny = -dy/norm,dx/norm
        r = width/2 * (1-(1-taper)*i/(len(path)-1))
        left.append((x+nx*r,y+ny*r)); right.append((x-nx*r,y-ny*r))
        lit.append((x+nx*r*.55,y+ny*r*.55))
    c.poly(left+right[::-1],color)
    c.line(lit,highlight,max(.001,width*.12))


def _bulb(c, x, y, r):
    c.oval(x,y,r*1.28,r*.88,DEEP)
    c.oval(x,y-.002,r,r*.72,(164,79,141))
    c.oval(x-r*.22,y-r*.19,r*.56,r*.32,(229,151,193))
    c.oval(x-r*.31,y-r*.27,r*.21,r*.13,(255,215,207))


def cortex_indigo_sky(art):
    """Open tissue atmosphere, without a baked cathedral or memory ring."""
    layer = art.opaque(art.ramp([(0,P['top']),(.28,P['high']),(.52,(78,48,122)),(.72,(111,63,139)),(1,P['top'])]))
    edge = smoothstep(0,.12,art.u)*smoothstep(1,.88,art.u)
    haze = art.noise('neural haze',cells=3,octaves=3,stretch=1.7)*edge
    art.tint(layer,haze,P['haze'],.16)
    art.light(layer,art.spot(.5,.59,.32,1.5)*edge,P['membrane'],.14)
    art.grain(layer,'indigo',1.0)
    return layer


def cortex_axon_web(art):
    c = SceneryCanvas(art); rng = art.rand('axon web')
    # Sparse, irregular cell clusters and long axons; not a fully connected graph.
    cells = [(.16,.39,.014),(.27,.52,.020),(.38,.34,.012),(.49,.49,.023),(.62,.38,.018),(.75,.55,.016),(.85,.42,.012),(.37,.64,.010),(.65,.63,.012)]
    for a,b in [(0,1),(1,2),(1,3),(2,4),(3,4),(3,7),(4,5),(5,6),(5,8),(7,8)]:
        x,y,_=cells[a];xx,yy,_=cells[b]; bend=rng.uniform(-.04,.04)
        path=_spline([(x,y),(x*.65+xx*.35,(y+yy)/2+bend),(xx,yy)])
        c.line(path,(108,68,133),.0034)
        c.line(path,(153,94,166),.0011)
        sx,sy=path[rng.randrange(5,len(path)-4)]
        c.oval(sx,sy,.0036,.0036,(229,181,187))
    # Reuse the original branched neuron silhouette for fine arborization.
    mask,pen=art.drawing()
    for x,y,r in cells:
        _neuron(pen,rng,x,y,r*.8,5)
    layer=c.layer(); art.put(layer,art.mask_of(mask),(129,78,151))
    bodies=SceneryCanvas(art)
    for x,y,r in cells:
        bodies.oval(x,y,r,r*.83,(140,83,158))
        bodies.oval(x-.002,y-.002,r*.63,r*.52,(181,113,181))
        bodies.oval(x-.002,y-.002,r*.30,r*.29,(101,62,134))
        bodies.oval(x-r*.38,y-r*.28,r*.16,r*.12,(217,156,199))
    b=bodies.layer();art.put(layer,b[:,:,3],b[:,:,:3]);art.grain(layer,'axons',1.1)
    return layer


def _memory(c,x,y,w,h,variant,dim=False):
    frame=(132,88,150) if dim else (174,108,158)
    c.rect(x-w/2-.004,y-h/2-.004,x+w/2+.004,y+h/2+.004,DEEP)
    c.rect(x-w/2,y-h/2,x+w/2,y+h/2,frame)
    l,r,t,b=x-w*.41,x+w*.41,y-h*.38,y+h*.38
    sky=[(103,104,155),(148,109,143),(87,139,155),(117,107,170)][variant%4]
    c.rect(l,t,r,b,sky)
    if variant%4==0:
        c.poly([(l,b),(l,y),(x-w*.18,y-h*.24),(x+w*.04,y+.002),(x+w*.19,y-h*.13),(r,y+h*.1),(r,b)],(87,80,128))
        c.poly([(l,b),(l,y+h*.15),(x+w*.15,y+h*.04),(r,y+h*.22),(r,b)],(69,100,115))
    elif variant%4==1:
        c.oval(x+w*.20,y-h*.17,w*.09,w*.09,(225,166,174))
        c.rect(l,y+h*.08,r,b,(92,77,122))
        for k in range(3):
            xx=l+w*(.1+.24*k);c.rect(xx,y-h*(.05+.05*k),xx+w*.15,b,(113,82,131))
    elif variant%4==2:
        c.rect(l,y,r,b,(72,112,145));c.poly([(x-w*.2,y+h*.15),(x+w*.22,y+h*.15),(x+w*.12,y+h*.27),(x-w*.12,y+h*.27)],(65,66,103))
        c.poly([(x,y-h*.28),(x,y+h*.12),(x+w*.22,y+h*.12)],(209,178,189))
    else:
        c.poly([(l,b),(l,y+h*.03),(x,y-h*.15),(r,y+h*.09),(r,b)],(74,105,120))
        for xx in (x-w*.24,x+w*.19):
            c.line([(xx,b),(xx,y-h*.09)],(64,60,102),w*.05)
            c.oval(xx,y-h*.13,w*.10,h*.16,(104,132,145))
    c.line([(l,t),(r,t)],(210,158,194),.001)


def cortex_cathedral_landmark(art):
    """A separate interpretation of the original brain-tree and memory ring."""
    c=SceneryCanvas(art); rng=art.rand('cathedral folds'); x=.53;y=.45
    _fiber(c,[(x-.013,.76),(x+.012,.65),(x-.008,.55),(x,y)],.049,(110,61,128),(155,95,162),.63)
    for dx in (-.11,-.06,.06,.12):
        _fiber(c,[(x,.70),(x+dx*.5,.66),(x+dx,.75)],.021,(111,64,128),(157,93,158),.3)
    # Original silhouette: a lobed brain canopy on a stem.
    for k in range(14):
        a=math.pi+math.pi*k/13;u=x+math.cos(a)*.102;v=y+.025+math.sin(a)*.086
        c.oval(u,v,.041,.035,(145,83,158))
    c.oval(x,y,.121,.079,(151,89,164))
    for k in range(18):
        u=x+rng.uniform(-.081,.081);v=y+rng.uniform(-.041,.043)
        pts=[(u-.020,v),(u-.011,v-.014),(u+.003,v-.010),(u+.013,v+.003),(u+.022,v-.006)]
        c.line(_spline(pts),(113,66,139),.0034)
        c.line(_spline([(a,b-.004) for a,b in pts]),(187,113,179),.0015)
    c.line(_spline([(x,y-.059),(x-.008,y-.023),(x+.008,y+.016),(x,y+.057)]),(108,62,132),.003)
    # The separated memories orbit the tree; each contains a small scene.
    for k in range(12):
        a=math.tau*k/12+.22;u=x+math.cos(a)*.205;v=y+.04+math.sin(a)*.060
        if math.sin(a)<-.25 and abs(u-x)<.12: continue
        w=.033*(.85+.15*math.sin(a));_memory(c,u,v,w,w*.73,k,True)
    return _finish(art,c,'cathedral')


def cortex_membrane_arches(art):
    c=SceneryCanvas(art);rng=art.rand('membrane pores')
    # Thick membrane arches form a continuous shelf; the openings are real alpha.
    c.rect(-.02,.745,1.02,1,DEEP)
    for x,w,h in [(.15,.24,.34),(.39,.22,.26),(.61,.22,.38),(.84,.21,.29)]:
        foot=.77; top=foot-h
        outline=_spline([(x-w*.55,foot),(x-w*.46,top+h*.25),(x-w*.27,top+.015),(x,top),(x+w*.31,top+h*.12),(x+w*.46,top+h*.48),(x+w*.56,foot)])
        c.poly(outline+[(x+w*.56,.83),(x-w*.55,.83)],FLESH)
        c.line(outline,RIM,.009)
        # Secondary fold follows the rim without making another opaque arch.
        fold=[(x+(a-x)*.90,b+.017) for a,b in outline]
        c.line(fold,(156,77,135),.004)
        c.line([(a,b+.003) for a,b in fold],(180,100,153),.0015)
        # A large irregular arch opening and smaller perforations above it.
        hole=_spline([(x-w*.31,.78),(x-w*.29,top+h*.45),(x-w*.12,top+h*.28),(x+w*.09,top+h*.31),(x+w*.28,top+h*.50),(x+w*.32,.78)])
        c.poly(hole+[(x+w*.32,.84),(x-w*.31,.84)],DEEP)
        inner=_spline([(a,b+.012) for a,b in hole]);c.poly(inner+[(x+w*.32,.84),(x-w*.31,.84)],(0,0,0,0))
        for dx,dy,rr in [(-.26,.25,.12),(.01,.11,.09),(.26,.29,.10)]:
            px=x+w*dx;py=top+h*dy;r=w*rr
            c.oval(px,py,r,r*.65,(99,47,106));c.oval(px,py+.003,r*.78,r*.46,(0,0,0,0))
        for side in (-1,1):
            xx=x+side*w*.42
            _fiber(c,[(xx,.77),(xx-side*.009,.66),(xx+side*.006,top+h*.31)],.006,(171,81,143),(208,123,170))
        for idx in (20,30,38):
            xx,yy=inner[idx];length=rng.uniform(.010,.023)
            # Neck starts at the actual upper edge of the opening.
            c.line([(xx,yy-.003),(xx,yy+length*.62)],(185,99,152),.0032)
            c.oval(xx,yy+length*.69,.0038,length*.35,(201,122,167))
            c.oval(xx-.001,yy+length*.64,.0012,.002,(231,158,190))
    c.rail(.87,.13,DEEP,(112,56,108),(50,31,70))
    layer=c.layer()
    # Fine variations in the tissue stay within opaque geometry. Fade away
    # from the tile borders so the continuous shelf does not develop a seam.
    edge=smoothstep(0,.10,art.u)*smoothstep(1,.90,art.u)
    tissue=art.noise('tissue texture',cells=13,octaves=3,stretch=1.4)*edge*layer[:,:,3]
    art.tint(layer,tissue,(181,99,157),.20)
    art.grain(layer,'membrane',1.15)
    return layer


def cortex_dendrite_grove(art):
    c=SceneryCanvas(art);rng=art.rand('dendrite grove')
    c.poly([(-.02,.78),(.08,.78),(.19,.75),(.32,.78),(.47,.74),(.61,.76),(.72,.74),(.87,.78),(1.02,.78),(1.02,1),(-.02,1)],DEEP)
    for x,h,s in [(.13,.34,1),(.28,.22,-1),(.44,.39,-1),(.61,.27,1),(.77,.34,-1),(.87,.20,1)]:
        base=.80;tip=(x+s*.045,base-h)
        trunk=[(x,base),(x-s*.02,base-h*.34),(x+s*.018,base-h*.70),tip]
        _fiber(c,trunk,.030 if h>.3 else .021,(113,51,109),(173,90,145),.20)
        _bulb(c,*tip,.010)
        for j,side in [(1,-s),(2,s),(2,-s)]:
            a,b=trunk[j];dx=side*rng.uniform(.033,.051);dy=rng.uniform(.052,.078)
            end=(a+dx,b-dy)
            _fiber(c,[(a,b),(a+dx*.75,b-dy*.38),end],.012,(132,63,124),(193,108,156),.20)
            _bulb(c,*end,.008)
            # A finer dendritic fork branches from the terminal stem.
            mid=(a+dx*.75,b-dy*.38); twig=(mid[0]+side*.023,mid[1]-.019)
            _fiber(c,[mid,(mid[0]+side*.010,mid[1]-.013),twig],.005,(126,60,120),(180,100,149),.30)
            _bulb(c,*twig,.0045)
    for x,y in [(.17,.798),(.52,.779),(.81,.805)]:
        c.oval(x,y,.068,.011,(48,86,110));c.line([(x-.039,y),(x+.041,y)],FLUID,.002)
    return _finish(art,c,'dendrites')


def cortex_memory_gallery(art):
    c=SceneryCanvas(art)
    # Membrane fibres carry the gallery, with framed memories hung on stalks.
    for x,w,h in [(.16,.090,.16),(.32,.065,.23),(.48,.11,.20),(.66,.08,.25),(.83,.10,.17)]:
        y=.69-h*.53
        _fiber(c,[(x,.83),(x-.012,.72),(x,y+h/2)],.019,FLESH,RIM,.45)
        _memory(c,x,y,w,h*.59,round(x*13))
        _bulb(c,x,y+h*.33,.009)
    c.rail(.83,.17,DEEP,(118,66,118),(48,28,70))
    return _finish(art,c,'memory gallery')


def weights_circuit_sky(art):
    layer=art.opaque(art.ramp([(0,Q['top']),(.35,Q['mid']),(.66,Q['low']),(1,Q['top'])]))
    rng=art.rand('buried traces'); traces,t=art.drawing(); pads,p=art.drawing()
    # Traces run on orthogonal routes; no individual route is clipped at a seam.
    for i in range(29):
        x=rng.uniform(.12,.88);y=rng.uniform(.12,.84);dx=rng.uniform(.028,.085)*rng.choice((-1,1));dy=rng.uniform(.025,.09)*rng.choice((-1,1))
        points=[(x,y),(x+dx,y),(x+dx,y+dy),(x+dx*.3,y+dy)]
        t.line(points,.0015);p.ellipse(x,y,.0032);p.ellipse(*points[-1],.0024)
    art.put(layer,art.mask_of(traces),mix(Q['trace_dim'],Q['mid'],.22),.66)
    art.light(layer,art.mask_of(pads),Q['trace'],.35)
    art.grain(layer,'substrate',1.0)
    return layer


def weights_layered_networks(art):
    c=SceneryCanvas(art)
    # Separate banks show two genuinely layered, fully connected networks.
    for x0,x1,ys,counts in [(.11,.44,(.36,.64),(3,5,4,2)),(.56,.89,(.33,.61),(4,6,3,3))]:
        for j,n in enumerate(counts):
            x=x0+(x1-x0)*j/(len(counts)-1)
            c.rect(x-.010,ys[0]-.018,x+.010,ys[1]+.018,(31,40,78))
            c.line([(x-.010,ys[0]-.018),(x-.010,ys[1]+.018)],(66,91,148),.0018)
    layer=c.layer(); links,lp=art.drawing(); nodes,np=art.drawing()
    _layer_net(lp,np,.11,.44,.36,.64,(3,5,4,2));_layer_net(lp,np,.56,.89,.33,.61,(4,6,3,3))
    art.put(layer,art.mask_of(links),(62,110,161))
    art.put(layer,art.mask_of(nodes),(147,206,218))
    art.grain(layer,'layered network',1.0)
    return layer


def _rack(c,rng,x,w,top,foot,kind):
    c.rect(x-.004,top-.004,x+w+.004,foot,DARK)
    c.rect(x,top,x+w,foot,METAL)
    c.rect(x,top,x+w,top+.009,EDGE)
    c.rect(x+w*.86,top,x+w,foot,(34,39,70))
    if kind=='memory':
        y=top+.018
        while y+.015<foot-.014:
            c.rect(x+.009,y,x+w*.81,y+.014,(27,34,61))
            c.line([(x+.011,y+.002),(x+w*.79,y+.002)],(78,88,125),.0014)
            for i in range(3):
                xx=x+w*(.55+.09*i);c.oval(xx,y+.007,.002,.002,rng.choice((LAMP,(75,103,130),(187,126,97))))
            y+=.022
    else:
        for j in range(3):
            yy=top+.024+j*(foot-top-.049)/3
            c.rect(x+.012,yy,x+w*.76,yy+.035,(24,31,61))
            c.rect(x+.017,yy+.006,x+w*.70,yy+.024,(58,78,123))
            for k in range(4):
                c.line([(x+.020,yy+.008+k*.004),(x+w*.66,yy+.008+k*.004)],(99,132,168),.001)
    c.rect(x-.005,foot-.013,x+w+.005,foot,(45,52,88))


def weights_memory_racks(art):
    c=SceneryCanvas(art);rng=art.rand('memory racks');c.rail(.74,.26,(35,42,76),(76,86,135),(22,28,58))
    for x,w,h,kind in [(.045,.10,.27,'memory'),(.16,.075,.31,'memory'),(.25,.12,.22,'compute'),(.405,.13,.32,'memory'),(.55,.075,.30,'memory'),(.665,.10,.25,'compute'),(.78,.085,.34,'memory'),(.879,.075,.26,'memory')]:
        _rack(c,rng,x,w,.74-h,.74,kind)
    return _finish(art,c,'racks')


def weights_processor_bays(art):
    c=SceneryCanvas(art);rng=art.rand('processor bays')
    for x,w,h in [(.16,.18,.21),(.41,.20,.29),(.69,.18,.24),(.88,.10,.16)]:
        y=.74-h;left=x-w*.5;right=x+w*.5
        c.rect(left,y,right,.74,DARK);c.rect(left+.007,y+.006,right-.007,.73,METAL)
        c.rect(left+.012,y+.016,right-.012,y+h*.65,(31,41,76))
        chip=min(w*.38,h*.28);cy=y+h*.32
        c.rect(x-chip*.62,cy-chip*.62,x+chip*.62,cy+chip*.62,(105,115,157));c.rect(x-chip*.48,cy-chip*.48,x+chip*.48,cy+chip*.48,(53,80,122))
        for side in (-1,1):
            for k in range(5):
                yy=cy+chip*(k-2)*.20;xx=x+side*chip*.62
                c.line([(xx,yy),(xx+side*.014,yy),(xx+side*.014,yy-.014),(xx+side*.032,yy-.014)],TRACE,.0022)
        for j in range(4):
            yy=y+h*.72+j*.009;c.line([(left+.016,yy),(right-.016,yy)],(80,91,137),.0016)
        c.rect(left-.004,.735,right+.004,.748,(73,81,128))
        for j in range(3):c.oval(left+.017+j*.010,y+.009,.0025,.0025,rng.choice((LAMP,(199,126,93))))
    return _finish(art,c,'processors')


def weights_conduit_bridges(art):
    c=SceneryCanvas(art)
    # Continuous cable trays with level edges and supported descents.
    for j in range(3):
        y=.385+j*.016
        c.line([(-.02,y),(1.02,y)],DARK,.012)
        c.line([(-.02,y-.002),(1.02,y-.002)],(79,94,146),.006)
        c.line([(-.02,y-.004),(1.02,y-.004)],(96,136,178),.0018)
    for x,foot,side in [(.13,.69,1),(.38,.62,-1),(.68,.75,1),(.87,.66,-1)]:
        for k in range(2):
            xx=x+k*.013; pts=[(xx,.424),(xx,.47),(xx+side*.047,.51),(xx+side*.047,foot)]
            c.line(pts,DARK,.012);c.line(pts,(67,81,127),.007);c.line(pts,TRACE,.0016)
        xx=x+side*.047;c.rect(xx-.020,foot-.037,xx+.034,foot+.010,DARK)
        c.rect(xx-.014,foot-.032,xx+.028,foot+.005,METAL)
        for j in range(3):c.oval(xx-.006+j*.010,foot-.022,.0027,.0027,LAMP)
        c.line([(x-.015,.373),(x-.015,.432)],EDGE,.005)
    return _finish(art,c,'conduits')


def weights_echo_screens(art):
    c=SceneryCanvas(art);rng=art.rand('echo screens')
    # Repeated visual signals, not text or interactive classifier results.
    for x,w,h,y in [(.13,.13,.092,.46),(.29,.095,.115,.52),(.44,.15,.10,.43),(.63,.15,.13,.51),(.81,.11,.09,.44),(.88,.11,.074,.62)]:
        c.line([(x,y+h*.5),(x,.75)],(53,62,106),.012)
        c.rect(x-w/2-.005,y-h/2-.005,x+w/2+.005,y+h/2+.005,DARK)
        c.rect(x-w/2,y-h/2,x+w/2,y+h/2,EDGE)
        l,r,t,b=x-w*.44,x+w*.44,y-h*.42,y+h*.42
        c.rect(l,t,r,b,(26,48,78))
        for k in range(1,5):c.line([(l,t+(b-t)*k/5),(r,t+(b-t)*k/5)],(37,64,94),.001)
        pts=[(l+(r-l)*i/32,y+math.sin(i*math.pi/8)*h*.19*(.65+.35*math.cos(i*math.pi/16))) for i in range(33)]
        c.line(pts,(79,173,191),.0022)
        c.oval(x+w*.39,y+h*.46,.0022,.0022,rng.choice((LAMP,(180,125,101))))
    c.rail(.75,.018,(51,60,100),(83,103,151),DARK)
    return _finish(art,c,'echo')
