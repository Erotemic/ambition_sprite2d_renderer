"""Frontal elevations for the Fantasy uplands and open meadows.

Each card has its own silhouette. Use placement depth for parallax and
occlusion. No card contains a projected ground plane or cast shadow.
"""
from functools import partial
from math import sin, pi, cos
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art, ground_art, soft_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, contour_mask, clipped, tint


def _points(c, pts):
    w, h = c.size
    return [(10 + x*(w-20), 10 + y*(h-20)) for x,y in pts]


def _outline(c, knots, smooth=False):
    p = _points(c, knots)
    if smooth:
        p = curve(p)
    w,h = c.size
    return [(max(9,min(w-9,x)),max(9,min(h-9,y))) for x,y in p]


def _fill(c, crest, color):
    shape = crest + [(crest[-1][0],c.size[1]-9),(crest[0][0],c.size[1]-9)]
    c.poly(shape,color,None)
    return shape


# Separate silhouette profiles for broad ranges, steep summits and worn ridges.
PEAKS = {
    'spires': [(0,.76),(.06,.65),(.10,.63),(.15,.43),(.19,.38),(.22,.48),(.28,.28),(.30,.12),(.325,.07),(.35,.23),(.39,.37),(.44,.43),(.48,.56),(.52,.41),(.57,.18),(.61,.12),(.64,.23),(.68,.20),(.71,.38),(.77,.54),(.81,.39),(.86,.28),(.90,.43),(.95,.48),(1,.69)],
    'massif': [(0,.72),(.09,.65),(.13,.50),(.18,.42),(.22,.37),(.25,.20),(.30,.16),(.35,.18),(.40,.10),(.46,.055),(.51,.085),(.54,.17),(.59,.16),(.64,.30),(.68,.34),(.71,.50),(.76,.45),(.81,.31),(.84,.32),(.90,.41),(.93,.57),(1,.65)],
    'heath': [(0,.76),(.08,.60),(.15,.59),(.22,.39),(.28,.36),(.37,.17),(.44,.13),(.49,.19),(.57,.31),(.61,.40),(.67,.35),(.74,.27),(.82,.32),(.90,.49),(1,.64)],
    'horn': [(0,.74),(.12,.68),(.19,.55),(.26,.49),(.31,.29),(.35,.27),(.40,.13),(.45,.04),(.47,.09),(.51,.25),(.55,.30),(.61,.49),(.65,.48),(.72,.62),(.78,.55),(.84,.68),(1,.78)],
    'saddle': [(0,.61),(.10,.39),(.16,.26),(.24,.19),(.29,.23),(.35,.38),(.40,.49),(.47,.54),(.52,.51),(.59,.32),(.65,.25),(.70,.29),(.78,.37),(.87,.50),(1,.63)],
    'escarpment': [(0,.70),(.09,.54),(.14,.50),(.15,.34),(.23,.30),(.25,.21),(.38,.19),(.43,.13),(.55,.18),(.59,.34),(.68,.32),(.74,.47),(.82,.49),(.87,.60),(1,.66)],
}


def _even_foot(d, color, seed):
    """Settle a slope into one tone at its foot, under a loose drawn edge. The
    game stretches the last row down as the ground under the card (its
    `skirt`), and each change of tone in that row would be a vertical stripe."""
    w, h = d.size
    n = 40
    edge = [(w*i/n, h*(.88 + .028*sin(i*.83 + seed) + .016*sin(i*2.1 + seed*1.7))) for i in range(n + 1)]
    d.poly(edge + [(w, h), (0, h)], color, None)


def _height_at(crest, x):
    # The crest is ordered by X. Return its elevation in image coordinates.
    for (a,b),(u,v) in zip(crest,crest[1:]):
        if x <= u:
            return b+(v-b)*max(0,min(1,(x-a)/max(.001,u-a)))
    return crest[-1][1]


def ridge(c, kind, snow=True):
    """Paint rock spurs, connected gullies and irregular snow tongues."""
    w,h=c.size; rng=Random(800+list(PEAKS).index(kind)*17)
    pts=_points(c,PEAKS[kind]); crest=[pts[0]]
    for (x,y),(u,v) in zip(pts,pts[1:]):
        for f in (.16,.34,.57,.78,.91):
            crest.append((x+(u-x)*f,y+(v-y)*f+rng.uniform(-.013,.013)*h))
        crest.append((u,v))
    pal=('#495b66','#637681','#7c8b90','#a4aca6') if snow else ('#46584d','#65725c','#849076','#a2a68a')
    shape=_fill(c,crest,pal[1]); d=Canvas(c.size,super_scale=c.s)
    # Ribs follow the fall line: flanks spread outward from the high points,
    # while gullies below saddles converge. Neighboring faces share vertices.
    ribs=[]
    for i,(x,y) in enumerate(pts):
        slope=(pts[min(i+1,len(pts)-1)][1]-pts[max(0,i-1)][1])/h
        dx=w*(.13*slope+rng.uniform(-.035,.035))
        ribs.append([(x,y),(x+dx*.30,y+(h-y)*.22),
                     (x+dx*.67+w*rng.uniform(-.012,.012),y+(h-y)*.52),
                     (x+dx+w*rng.uniform(-.015,.015),h-8)])
    for i,(left,right) in enumerate(zip(ribs,ribs[1:])):
        rising=right[0][1]<left[0][1]
        color=pal[2 if rising else 0]
        d.poly(left+right[::-1],color,None)
        # One broader face and a smaller flank facet.
        mid=[]
        for j,(a,b) in enumerate(zip(left,right)):
            f=.45+rng.uniform(-.14,.14)
            mid.append((a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f))
        d.poly(mid+right[::-1],tint(color,pal[3 if rising else 1],.42),None)
        for j in range(1,4):
            a,b=left[j-1],left[j]; u,v=right[j-1],right[j]
            f=rng.uniform(.35,.84)
            q=(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
            r=(u[0]+(v[0]-u[0])*f,u[1]+(v[1]-u[1])*f)
            d.poly([q,((q[0]+r[0])*.5,(q[1]+r[1])*.5-h*.025),r,
                    (r[0]-w*.007,r[1]+h*.025),((q[0]+r[0])*.5,(q[1]+r[1])*.5+h*.018)],
                   tint(color,pal[0],.4),None)
        if snow and min(left[0][1],right[0][1])<h*.36:
            # A snow cap is broken into broad fields on the separate faces.
            # Taper across the fall line, with exposed rock ribs at its edges.
            x0,x1=left[0][0],right[0][0]
            upper=[(x,_height_at(crest,x)) for x in [x0+(x1-x0)*j/12 for j in range(13)]]
            depth=rng.uniform(.10,.24)
            snowline=[]
            for j,(x,y) in enumerate(upper):
                t=j/12
                ext=max(.015,min(.30,depth+(.30-y/h)*.20+.025*sin(t*pi*3+i)))
                if j in (0,12):ext*=.68
                if j==5 and i%3==0:ext*=.45
                if y>h*.42:ext*=.30
                drift=((1-t)*(left[2][0]-left[0][0])+t*(right[2][0]-right[0][0]))
                snowline.append((x+drift*ext/.52,y+h*ext))
            d.poly(upper+snowline[::-1], '#dce6e1' if rising else '#a1b9c4',None)
            if i%3==1:
                x,y=upper[4];u,v=snowline[5]
                d.poly([(x,y+h*.025),(x+w*.006,y+h*.02),(u+w*.005,v),(u,v+h*.017)],color,None)
    # Talus is concentrated below the ribs, not uniformly across the skyline.
    for _ in range(int(w*.95)):
        x=rng.uniform(14,w-14); top=_height_at(crest,x)
        y=top+(h-12-top)*rng.betavariate(2.3,1.4)
        length=rng.uniform(2,12);dx=rng.uniform(-5,5)
        color=rng.choice(pal)
        if snow and y<h*.38: continue
        d.poly([(x,y),(x+dx,y+length),(x+dx+rng.uniform(1,4),y+length*.73)],color,None)
    _even_foot(d,pal[1],11+list(PEAKS).index(kind))
    clipped(c,d,contour_mask(c,shape))


HILLS={
    'rolling': [(0,.72),(.09,.56),(.19,.42),(.34,.26),(.47,.28),(.62,.52),(.78,.64),(.90,.55),(1,.67)],
    'shoulder': [(0,.61),(.09,.37),(.19,.21),(.29,.19),(.43,.33),(.56,.55),(.66,.63),(.83,.70),(1,.82)],
    'hollow': [(0,.49),(.12,.47),(.27,.62),(.40,.77),(.51,.73),(.64,.53),(.75,.38),(.85,.37),(.96,.49),(1,.61)],
    'long': [(0,.72),(.15,.59),(.34,.36),(.48,.34),(.68,.40),(.82,.57),(1,.72)],
    'swale': [(0,.45),(.11,.48),(.24,.66),(.39,.81),(.55,.78),(.70,.64),(.83,.59),(.93,.61),(1,.67)],
    'knoll': [(0,.77),(.15,.74),(.26,.58),(.36,.31),(.44,.20),(.53,.29),(.66,.53),(.80,.70),(1,.80)],
    'alpine': [(0,.69),(.06,.59),(.17,.36),(.25,.27),(.31,.17),(.42,.24),(.50,.37),(.60,.42),(.72,.53),(.84,.49),(1,.76)],
}


def meadow(c,kind):
    """Asymmetric grass slopes with broken, tapered patches of color."""
    w,h=c.size;rng=Random(310+list(HILLS).index(kind)*13)
    alpine=kind=='alpine'
    # Taper each end into the foot of the slope, so an exposed card edge
    # reads as a hill profile rather than a vertical green sheet.
    knots=[(0,.95)]+[(.07+.86*x,y) for x,y in HILLS[kind]]+[(1,.95)]
    crest=_outline(c,knots,True)
    crest=[(x,y+.48*sin(i*2.1)+.8*sin(i*.51)) for i,(x,y) in enumerate(crest)]
    base='#78865a' if alpine else '#819b58'
    shape=_fill(c,crest,base);d=Canvas(c.size,super_scale=c.s)
    # Broad contours soften the slope. Tapered patches avoid parallel stripes.
    colors=('#939d6c','#6d8254','#5b7350','#a5a17b') if alpine else ('#96ae65','#6e914e','#a9b974','#587e4a')
    for i in range(19):
        center=rng.uniform(-.05,1.05)*w; span=rng.uniform(.12,.48)*w
        t=rng.uniform(.02,.83); thickness=rng.uniform(.09,.31)
        xx=[center+span*(j/20-.5) for j in range(21)]
        top=[];bottom=[]
        for j,x in enumerate(xx):
            y=_height_at(crest,x); room=max(3,h-9-y)
            f=t+sin(x*.016+i)*.035
            top.append((x,y+room*f))
            bottom.append((x,y+room*(f+thickness*sin(pi*j/20)**.72)))
        d.poly(top+bottom[::-1],rng.choice(colors),None)
    # Local fine grass clusters. Vary spacing and leave quieter areas.
    for _ in range(int(w*1.5)):
        x=rng.uniform(13,w-14); y=_height_at(crest,x)+rng.uniform(2,h-12-_height_at(crest,x))
        if sin(x*.034+y*.043)+sin(x*.017-y*.081)<-.38: continue
        length=rng.uniform(2,7)*(1 if alpine else .8)
        col=rng.choice(colors)
        d.line([(x,y),(x+length*.45,y-length*.48),(x+length,y-length*.38)],col,rng.uniform(.6,1.4))
    if alpine:
        for i in range(14):
            x=rng.uniform(40,w-40); y=_height_at(crest,x)+rng.uniform(8, max(9,(h-_height_at(crest,x))*.65))
            span=rng.uniform(12,50); depth=rng.uniform(6,22)
            d.poly([(x-span,y),(x-span*.45,y-depth*.6),(x,y-depth),(x+span*.37,y-depth*.68),(x+span,y+depth*.2),(x+span*.16,y+depth*.52)],'#6a7568',None)
            d.line([(x-span*.45,y-depth*.6),(x,y-depth),(x+span*.37,y-depth*.68)],'#a3a18a',1.2)
    _even_foot(d,base,list(HILLS).index(kind))
    clipped(c,d,contour_mask(c,shape))


def crag(c,kind):
    """Fractured slate face with a thin, discontinuous turf crown."""
    w,h=c.size; rng=Random(76 if kind=='buttress' else 92)
    profiles={
        'buttress':[(.02,.97),(.03,.59),(.11,.51),(.10,.37),(.23,.36),(.28,.17),(.40,.16),(.44,.07),(.61,.10),(.65,.28),(.79,.30),(.77,.47),(.91,.49),(.90,.65),(.98,.73),(.96,.97)],
        'meadow_bank':[(.02,.97),(.02,.26),(.10,.20),(.20,.18),(.31,.16),(.43,.17),(.55,.21),(.67,.26),(.80,.29),(.89,.28),(.98,.31),(.98,.97)],
        'bank':[(.02,.97),(.02,.22),(.10,.20),(.15,.14),(.28,.16),(.35,.11),(.48,.13),(.57,.18),(.69,.14),(.78,.20),(.88,.16),(.98,.24),(.98,.97)],
        'meadow_walk':[(0,.97),(0,.09),(.16,.09),(.31,.09),(.47,.09),(.65,.09),(.83,.09),(1,.09),(1,.97)],
        'walk':[(0,.97),(0,.09),(.16,.09),(.31,.09),(.47,.09),(.65,.09),(.83,.09),(1,.09),(1,.97)],
    }
    shape=_points(c,profiles[kind]); soil=kind in ('meadow_walk','meadow_bank')
    c.poly(shape,'#897d59' if soil else '#5e665b',None);d=Canvas(c.size,super_scale=c.s)
    if soil:
        # Irregular soil horizons, pebbles and fine roots below the turf.
        for j,col in enumerate(('#746748','#98865d','#ab966c','#897650')):
            top=[(x,h*(.13+j*.18)+sin(x*.017+j)*h*.035+sin(x*.051+j*.4)*h*.009)
                 for x in range(9,w-8,5)]
            _fill(d,top,col)
        for j in range(210):
            x=rng.uniform(12,w-12);y=rng.uniform(h*.16,h*.96)
            rw=rng.uniform(1.6,6.5);rh=rw*rng.uniform(.45,.85)
            d.poly([(x-rw,y),(x-rw*.54,y-rh),(x+rw*.47,y-rh*.78),(x+rw,y),(x+rw*.54,y+rh*.55),(x-rw*.62,y+rh*.42)],rng.choice(('#b19d74','#756849','#99835e','#c0a983')),None)
        for j in range(34):
            x=rng.uniform(12,w-12);y=h*.10;length=rng.uniform(h*.07,h*.28);dx=rng.uniform(-9,9)
            d.line([(x,y),(x+dx*.2,y+length*.38),(x+dx,y+length)],'#635a3d',rng.uniform(.7,1.4))
    else:
        # Broken beds and faults. Vary the thickness and color of each bed.
        for j in range(11):
            y=h*(.12+j*.077);xs=[10+i*(w-20)/24 for i in range(25)]
            line=[(x,y-(x-w*.5)*.105+sin(x*.032+j*.46)*h*.019+rng.uniform(-2,2)) for x in xs]
            d.line(line,rng.choice(('#798277','#a09c84','#434e48','#6e7669')),rng.uniform(3,12))
            d.line([(x,py-2) for x,py in line], '#a8ac96',rng.uniform(.7,1.8))
        for j in range(18):
            x=rng.uniform(14,w-14);y=rng.uniform(h*.15,h*.75);dx=rng.uniform(-25,25);length=rng.uniform(12,75)
            d.line([(x,y),(x+dx*.3,y+length*.35),(x+dx,y+length*.61),(x+dx*.7,y+length)],'#394b46',rng.uniform(1,2.4))
        for _ in range(170):
            x=rng.uniform(12,w-12);y=rng.uniform(12,h-12)
            d.disk((x,y),rng.uniform(.65,2.1),rng.choice(('#8b907c','#596e59','#697969')),None)
    # Local material breaks interrupt the long horizontal beds.
    for j in range(26 if soil else 38):
        x=rng.uniform(18,w-18);y=rng.uniform(h*.20,h*.90)
        span=rng.uniform(4,18);depth=rng.uniform(2,7)
        col=rng.choice(('#82704b','#b4a37b','#71654b') if soil else ('#454f49','#858b79','#9ca08a'))
        d.poly([(x-span,y),(x-span*.3,y-depth),(x+span*.62,y-depth*.6),(x+span,y+depth*.4),(x,y+depth)],col,None)
    clipped(c,d,contour_mask(c,shape))
    crown=shape[1:-1]
    # The walk card has a level crown; the decorative crags are irregular.
    if kind=='buttress': crown=shape[2:13]
    elif kind in ('bank','meadow_bank'): crown=shape[1:-2]
    turf=Canvas(c.size,super_scale=c.s)
    turf.line(crown,'#476743',10 if kind in ('walk','meadow_walk') else 7)
    turf.line([(x,y-2) for x,y in crown],'#93b263',4)
    clipped(c,turf,contour_mask(c,shape))
    for i in range(1,len(crown)-1):
        x,y=crown[i]
        if kind in ('walk','meadow_walk'): continue
        for k in range(4):
            dx=rng.uniform(-4,4); length=rng.uniform(3,8)
            c.line([(x+dx,y+1),(x+dx+1,y-length)],'#738e4e',1)


def pine(c,x,y,height,width,rng,colors):
    dark,mid,light=colors
    c.poly([(x-width*.045,y),(x-width*.022,y-height*.82),(x+width*.026,y-height*.82),(x+width*.06,y)],'#655e49',None)
    # Overlap individual bough silhouettes. Short irregular twigs break the edges.
    for i in reversed(range(9)):
        t=(i+1)/10; yy=y-height*(1-t); span=width*(.12+.88*t)*rng.uniform(.84,1.12)
        top=yy-height*.16
        left=[(x,top),(x-span*.26,yy-height*.04),(x-span*.43,yy-height*.023),(x-span*.39,yy-height*.006),(x-span*.75,yy+height*.018),(x-span*.66,yy+height*.03),(x-span,yy+height*.047),(x-span*.44,yy+height*.055),(x-span*.2,yy+height*.03),(x,yy+height*.045)]
        right=[(2*x-a,b+rng.uniform(-1,2)) for a,b in left[::-1]]
        c.poly(left+right,dark,None);c.poly(left,mid,None)
        c.line([(x-span*.55,yy+height*.025),(x-span*.25,yy),(x,top+height*.043)],light,max(.6,height*.0045))


def firs(c,kind):
    w,h=c.size;rng=Random(511 if kind=='grove' else 512)
    if kind=='grove':
        layout=[(.16,.70,.13),(.40,.82,.17),(.65,.82,.15),(.83,.58,.12)]
    else: layout=[(.49,.83,.32)]
    for i,(u,length,span) in enumerate(layout):
        pine(c,w*u,h-11,h*length,w*span,rng,('#294d46','#426a52','#6a9165'))


def verge(c,kind):
    """Irregular rooted plants, with gaps and mixed plant heights."""
    w,h=c.size;rng=Random({'flowers':121,'tall':122,'mixed':123,'alpine':124,'seedheads':125}[kind]);floor=h-10
    clusters=[(rng.uniform(.12,.88)*w,rng.uniform(.045,.15)*w) for _ in range(4 if kind!='alpine' else 3)]
    def sample():
        center,width=rng.choice(clusters)
        return min(w-18,max(18,rng.gauss(center,width)))
    n=int(w*(.93 if kind=='tall' else .52 if kind=='alpine' else .74))
    for i in range(n):
        x=sample();base=floor-rng.uniform(0,4);length=rng.uniform(h*.09,h*.53)
        if kind in ('tall','seedheads'): length*=1.38
        if kind=='alpine': length*=.63
        lean=length*rng.uniform(-.35,.50);span=rng.uniform(.7,2.5)
        tip=(max(10,min(w-10,x+lean)),max(10,base-length))
        c.poly([(x-span,base),(x+lean*.22-span*.4,base-length*.48),tip,
                (x+lean*.55+span*.5,base-length*.39),(x+span,base)],
               rng.choice(('#49683d','#648948','#81a359','#a8b873','#55774b')),None)
    if kind in ('flowers','mixed','alpine'):
        count={'flowers':27,'mixed':13,'alpine':7}[kind]
        for i in range(count):
            x=max(22,min(w-22,sample()));height=rng.uniform(h*.19,h*.62);y=floor-height;dx=rng.uniform(-4,5)
            c.line([(x,floor),(x+dx*.35,floor-height*.52),(x+dx,y)],'#527a45',1.15)
            for side in (-1,1):
                ly=floor-height*.37; c.poly([(x,ly),(x+side*4,ly-5),(x+side*7,ly-6),(x+side*4,ly-1)],'#789b53',None)
            petal=rng.choice(('#f2e4bd','#e5cb66','#b3a0ce','#f4efd7'));r=rng.uniform(1.1,2.6)
            for j in range(5):
                a=j*2*pi/5;c.disk((x+dx+sin(a)*r*1.4,y+cos(a)*r*1.4),r,petal,None)
            c.disk((x+dx,y),r*.7,'#c49242',None)
    if kind in ('mixed','seedheads','tall'):
        for _ in range(14):
            x=max(25,min(w-25,sample()));y=max(16,floor-rng.uniform(h*.32,h*.74));dx=rng.uniform(-6,6)
            c.line([(x,floor),(x+dx*.4,(floor+y)*.5),(x+dx,y)],'#788649',1.15)
            for j in range(4):
                c.oval((x+dx+(-1)**j*1.8,y+j*2.7),1.5,3,'#c0ad70',None,angle=(-1)**j*30)


def scrub(c,kind):
    w,h=c.size;rng=Random(560 if kind=='heather' else 561)
    centers=[(.22,.41),(.39,.58),(.61,.73),(.80,.35)] if kind=='heather' else [(.23,.59),(.42,.76),(.69,.53)]
    for u,l in centers:
        x=w*u; y=h-12; height=h*l
        for i in range(14):
            dx=rng.uniform(-.115,.115)*w; dy=rng.uniform(.35,.9)*height
            tip=(x+dx,y-dy)
            c.line([(x,y),(x+dx*.5,y-dy*.55),tip],'#655e46',1.3)
            for t in (.48,.70,.90):
                a=x+dx*t;b=y-dy*t
                r=rng.uniform(3,8)
                c.oval((a,b),r*1.35,r*.63,rng.choice(('#55764b','#708a53','#889b62','#496c49')),None,angle=rng.uniform(-40,40))
                if kind=='heather' and t>.65:
                    c.disk((a,b-r*.5),rng.uniform(1.1,2.1),'#bc99b1',None)


def rubble(c,kind):
    """Broken rock silhouettes for talus, shelf fragments and foreground."""
    w,h=c.size;rng=Random({'scree':671,'slabs':672,'spire':673}[kind]);floor=h-10
    if kind=='spire':
        profile=[(.03,.97),(.06,.62),(.14,.51),(.19,.29),(.27,.25),(.35,.08),(.42,.045),(.47,.18),(.61,.20),(.66,.34),(.78,.44),(.79,.60),(.94,.69),(.97,.97)]
        shape=_points(c,profile);c.poly(shape,'#505b54',None);d=Canvas(c.size,super_scale=c.s)
        for i in range(5):
            x=w*(.13+i*.15);y=h*(.12+i*.13)
            d.poly([(x-w*.08,y),(x+w*.07,y+h*.02),(x+w*.11,h*.96),(x-w*.035,h*.96)],rng.choice(('#66736a','#7f8778','#424f4b')),None)
        for i in range(8):
            y=h*(.15+i*.105);d.line([(10,y+h*.10),(w*.35,y),(w*.65,y-h*.04),(w-10,y-h*.11)],'#9a9d89',rng.uniform(1.2,3.4))
        clipped(c,d,contour_mask(c,shape));return
    # Natural accumulations: smaller stones at the foot of a broken shelf.
    for _ in range(100 if kind=='scree' else 35):
        x=rng.uniform(25,w-25); u=x/w
        profile=(sin(pi*u)**.65)*(.56+.28*sin(u*8+1)**2)
        y=floor-rng.uniform(2,h*profile*.65)
        span=rng.uniform(2.8,13 if kind=='scree' else 26);span=min(span,x-11,w-x-11)
        height=min(span*rng.uniform(.38,.83),y-11)
        pts=[(x-span,y),(x-span*.74,y-height*.65),(x-span*.16,y-height),(x+span*.52,y-height*.85),(x+span,y-height*.22),(x+span*.46,y+2),(x-span*.44,y+1)]
        c.poly(pts,rng.choice(('#647069','#747d71','#8d9381','#535f58')),None)
        c.poly(pts[:4]+[(x-span*.1,y-height*.35)],'#9ba08e',None)
        c.line([pts[2],(x-span*.1,y-height*.35),pts[5]],'#4e5d56',.8)


def cloud(c,kind):
    """A detached cloud silhouette in the far atmosphere."""
    w,h=c.size
    knots={
        'long':[(0,.77),(.055,.61),(.13,.62),(.19,.38),(.26,.35),(.30,.20),(.39,.14),(.47,.32),(.56,.28),(.64,.45),(.73,.34),(.81,.49),(.91,.53),(1,.77),(.95,.86),(.72,.91),(.43,.88),(.21,.90),(.04,.86)],
        'small':[(0,.75),(.10,.61),(.17,.62),(.23,.41),(.36,.32),(.43,.13),(.56,.15),(.67,.38),(.78,.42),(.84,.59),(.94,.62),(1,.77),(.89,.87),(.55,.90),(.19,.87)],
    }[kind]
    shape=curve(_points(c,knots),closed=True)
    shape=[(max(9,min(w-9,x)),max(9,min(h-9,y))) for x,y in shape]
    c.poly(shape,'#dce7e6',None);d=Canvas(c.size,super_scale=c.s)
    d.poly(curve(_points(c,knots[:knots.index((1,.77))+1]))+_points(c,[(.98,.69),(.72,.70),(.54,.66),(.29,.73),(.01,.72)]),'#f4f4ef',None)
    clipped(c,d,contour_mask(c,shape))


# A valley side is a landform in its own right, not a small mountain pasted
# behind a meadow. All profiles are upright elevations with a tapered toe.
# The rock exposures follow the folds of the same silhouette.
VALLEY_PROFILES = {
    'wall': [(0,.95),(.035,.70),(.09,.50),(.14,.41),(.19,.24),(.25,.16),(.31,.22),(.37,.19),(.43,.32),(.51,.43),(.57,.40),(.63,.53),(.71,.59),(.78,.72),(.87,.78),(.94,.90),(1,.97)],
    'shoulder': [(0,.95),(.05,.78),(.12,.57),(.18,.49),(.24,.29),(.31,.24),(.36,.31),(.43,.36),(.50,.49),(.58,.55),(.64,.50),(.72,.65),(.82,.72),(.90,.85),(1,.97)],
    'bench': [(0,.95),(.04,.77),(.10,.62),(.15,.39),(.23,.35),(.28,.29),(.34,.31),(.40,.39),(.47,.42),(.54,.48),(.61,.46),(.69,.60),(.78,.62),(.83,.78),(.93,.86),(1,.97)],
    'spur': [(0,.97),(.055,.70),(.10,.60),(.14,.38),(.20,.36),(.24,.20),(.31,.18),(.38,.085),(.43,.13),(.46,.29),(.52,.32),(.56,.49),(.64,.51),(.67,.67),(.78,.69),(.89,.87),(1,.97)],
    'floor': [(0,.94),(.045,.71),(.13,.52),(.23,.40),(.35,.48),(.44,.55),(.53,.57),(.65,.54),(.76,.46),(.85,.55),(.94,.70),(1,.94)],
}


def valley_landform(c, kind):
    """Shared descending shoulders, geological ribs and quiet meadow toes."""
    w,h=c.size
    rng=Random(920+list(VALLEY_PROFILES).index(kind)*47)
    rockiness={'wall':.26,'shoulder':.13,'bench':.48,'spur':.83,'floor':.0}[kind]
    smooth=kind in ('shoulder','floor')
    crest=_outline(c,VALLEY_PROFILES[kind],smooth)
    crest=[(x,y+(.8 if smooth else 1.4)*sin(i*1.67)) for i,(x,y) in enumerate(crest)]
    greens=('#58754e','#718a58','#859a61','#9ca873')
    rocks=('#4d5a53','#69776c','#8d9582','#acaa91')
    base=tint(greens[1],rocks[1],rockiness)
    shape=_fill(c,crest,base)
    d=Canvas(c.size,super_scale=c.s)
    # Elongated, overlapping patches form broad slopes rather than parallel
    # contour stripes. Each patch tapers out at both ends.
    for i in range(25):
        x0=rng.uniform(-.07,.90)*w
        span=rng.uniform(.16,.55)*w
        t=rng.uniform(.04,.86)
        depth=rng.uniform(.12,.33)
        xx=[x0+span*j/23 for j in range(24)]
        top=[];bottom=[]
        for j,x in enumerate(xx):
            y=_height_at(crest,x);room=max(1,h-9-y)
            f=t+.055*sin(j*.18+i)+.02*sin(j*.56+i*.7)
            top.append((x,y+f*room))
            bottom.append((x,y+(f+depth*sin(pi*j/23)**.8)*room))
        a=rng.randrange(4);b=min(3,max(0,a+rng.choice((-1,0,1))))
        d.poly(top+bottom[::-1],tint(greens[a],rocks[b],rockiness*.9),None)
    # Exposed rock runs diagonally along local beds and terminates in tapered
    # scars. Short interrupted seams make it related to the slate bank kit.
    for i in range(round(rockiness*35)):
        x=rng.uniform(.08,.88)*w
        span=rng.uniform(.05,.22)*w
        start=max(9,x-span*.5); end=min(w-9,x+span*.5)
        xx=[start+(end-start)*j/13 for j in range(14)]
        t=rng.uniform(.06,.79);thick=rng.uniform(.08,.28)
        top=[];bottom=[]
        for j,u in enumerate(xx):
            y=_height_at(crest,u);room=max(2,h-9-y)
            f=t+.06*sin(j*.39+i)+.065*j/13
            top.append((u,y+room*f))
            bottom.append((u,y+room*(f+thick*max(0,sin(pi*j/13))**.6)))
        col=rocks[rng.randrange(1,4)]
        d.poly(top+bottom[::-1],col,None)
        d.line(top[1:-1],tint(col,rocks[0],.48),max(.9,h*.004))
        for f in (.42,.75):
            line=[(a+(u-a)*f,b+(v-b)*f) for (a,b),(u,v) in zip(top,bottom)]
            d.line(line[2:-2],tint(col,rocks[3],.48),max(.65,h*.0025))
        # Split the larger exposed faces into local fault-bounded blocks.
        for j in (4,9):
            a,b=top[j];u,v=bottom[min(j+1,12)]
            d.line([(a,b),((a+u)*.5+2,(b+v)*.5),(u,v)],rocks[0],.9)
    # Paint fine grass, gravel and broken heather-sized marks in clusters.
    for _ in range(int(w*1.8)):
        x=rng.uniform(15,w-15);y0=_height_at(crest,x)
        y=rng.uniform(y0+1,max(y0+1,h-11))
        if sin(x*.028+y*.044)+sin(x*.013-y*.061)<-.25:continue
        length=rng.uniform(2,7)
        col=tint(rng.choice(greens),rng.choice(rocks),rockiness)
        if rng.random()<rockiness:
            d.poly([(x,y),(x+length*.45,y-length*.45),(x+length,y+.4),(x+length*.3,y+length*.2)],col,None)
        else:
            d.line([(x,y),(x+length*.46,y-length*.45),(x+length,y-length*.23)],col,.8)
    _even_foot(d,base,5+list(VALLEY_PROFILES).index(kind))
    clipped(c,d,contour_mask(c,shape))


def broadleaf(c, kind):
    """Detached valley deciduous tree or a small copse; no painted ground."""
    w,h=c.size;rng=Random(142 if kind=='tree' else 143)
    layout=[(.5,.88,.29)] if kind=='tree' else [(.20,.65,.18),(.41,.88,.22),(.66,.78,.21),(.82,.56,.15)]
    for u,rel_h,rel_w in layout:
        x=w*u;floor=h-12;th=h*rel_h;tw=w*rel_w
        # Exposed trunk and forks, partly hidden by the individual crowns.
        trunk=[(x-tw*.075,floor),(x-tw*.034,floor-th*.50),(x+tw*.013,floor-th*.76),
               (x+tw*.05,floor-th*.50),(x+tw*.08,floor)]
        c.poly(trunk,'#6c654a',None)
        c.line([(x,floor-th*.22),(x+tw*.04,floor-th*.42),(x-tw*.37,floor-th*.66)],'#665c45',max(1,tw*.045))
        c.line([(x,floor-th*.29),(x+tw*.23,floor-th*.45),(x+tw*.54,floor-th*.61)],'#73664c',max(1,tw*.04))
        lobes=[(-.48,.54,.43,.24),(.44,.54,.40,.26),(-.23,.72,.53,.24),(.29,.72,.48,.27),(-.03,.85,.49,.21),(-.03,.48,.52,.22)]
        for j,(dx,dy,rx,ry) in enumerate(lobes):
            cx=x+dx*tw;cy=floor-th*dy
            # Small scallops along a larger crown, not repeated circle stamps.
            pts=[]
            for k in range(40):
                a=2*pi*k/40;f=1+rng.uniform(-.08,.08)+.04*sin(a*9+j)
                pts.append((cx+cos(a)*tw*rx*f,cy+sin(a)*th*ry*f))
            pts=[(min(w-10,max(10,a)),min(h-10,max(10,b))) for a,b in pts]
            col=('#456a43','#527849','#65874e','#779650','#86a65b','#577c48')[j]
            c.poly(pts,col,None)
            for k in range(7):
                px=cx+rng.uniform(-.65,.65)*tw*rx;py=cy+rng.uniform(-.58,.32)*th*ry
                if not 15<px<w-15 or not 15<py<h-15:continue
                r=max(2,tw*rng.uniform(.045,.085))
                c.oval((px,py),r,r*.62,tint(col,'#b3bd78',.22),None,angle=rng.uniform(-35,35))


def wet_verge(c):
    """Fertile valley-floor rushes and mixed fine grasses, in uneven stands."""
    w,h=c.size;rng=Random(1148);floor=h-11
    for center,spread,count in ((.20,.08,38),(.50,.12,49),(.80,.07,27)):
        for i in range(count):
            x=max(17,min(w-17,rng.gauss(center,spread)*w));height=rng.uniform(h*.12,h*.72)
            lean=rng.uniform(-.35,.42)*height; y=floor-rng.uniform(0,3)
            col=rng.choice(('#547443','#688b4c','#85a55a','#a8b86e','#496947'))
            tip=(max(11,min(w-11,x+lean)),max(11,y-height))
            c.poly([(x-1.6,y),(x+lean*.21-.8,y-height*.51),tip,
                    (x+lean*.58+.5,y-height*.4),(x+1.4,y)],col,None)
    for i in range(21):
        x=rng.uniform(25,w-25);y=max(16,floor-rng.uniform(h*.31,h*.75));dx=rng.uniform(-5,5)
        c.line([(x,floor),(x+dx*.36,(floor+y)*.5),(x+dx,y)],'#76894b',1.1)
        c.oval((x+dx,y+2),1.4,4.3,'#a48e59',None,angle=-10)


def turf_fringe(c):
    """A thin discontinuous fringe for an existing level walk crown."""
    w,h=c.size;rng=Random(1447);floor=h-11
    for i in range(int(w*.72)):
        x=rng.uniform(16,w-16)
        if sin(x*.037)+.65*sin(x*.113)<-.65:continue
        length=rng.uniform(3,h*.65);lean=rng.uniform(-.35,.35)*length
        c.poly([(x-1.4,floor),(x+lean*.27-.65,floor-length*.45),
                (max(10,min(w-10,x+lean)),max(10,floor-length)),
                (x+lean*.52+1,floor-length*.35),(x+1.6,floor)],
               rng.choice(('#4e713f','#668f4b','#7c9e56','#a1b96c')),None)


GROUPS=(
    ('cloud_long',(460,145),partial(cloud,kind='long'),'air','backdrop'),
    ('cloud_small',(280,140),partial(cloud,kind='small'),'air','backdrop'),
    ('snow_spires',(920,430),partial(ridge,kind='spires'),'stone','backdrop'),
    ('snow_massif',(920,430),partial(ridge,kind='massif'),'stone','backdrop'),
    ('rocky_ridge',(840,340),partial(ridge,kind='heath',snow=False),'stone','backdrop'),
    ('meadow_rolling',(760,240),partial(meadow,kind='rolling'),'plant','backdrop'),
    ('meadow_shoulder',(760,260),partial(meadow,kind='shoulder'),'plant','backdrop'),
    ('meadow_hollow',(760,240),partial(meadow,kind='hollow'),'plant','backdrop'),
    ('slate_buttress',(360,320),partial(crag,kind='buttress'),'stone','backdrop'),
    ('slate_bank',(550,170),partial(crag,kind='bank'),'stone','backdrop'),
    ('walk_face',(1000,205),partial(crag,kind='walk'),'stone','terrain'),
    ('meadow_bank',(550,170),partial(crag,kind='meadow_bank'),'soil','foreground'),
    ('meadow_walk',(1000,205),partial(crag,kind='meadow_walk'),'soil','terrain'),
    ('fir_grove',(270,230),partial(firs,kind='grove'),'wood','backdrop'),
    ('fir_tree',(145,252),partial(firs,kind='tree'),'wood','foreground'),
    ('wildflower_verge',(240,75),partial(verge,kind='flowers'),'plant','foreground'),
    ('tall_grass',(220,84),partial(verge,kind='tall'),'plant','foreground'),
    ('snow_horn',(780,470),partial(ridge,kind='horn'),'stone','backdrop'),
    ('snow_saddle',(950,390),partial(ridge,kind='saddle'),'stone','backdrop'),
    ('rock_escarpment',(850,420),partial(ridge,kind='escarpment',snow=False),'stone','backdrop'),
    ('meadow_long',(960,210),partial(meadow,kind='long'),'plant','backdrop'),
    ('meadow_swale',(890,220),partial(meadow,kind='swale'),'plant','backdrop'),
    ('meadow_knoll',(620,260),partial(meadow,kind='knoll'),'plant','backdrop'),
    ('alpine_shoulder',(780,320),partial(meadow,kind='alpine'),'plant','backdrop'),
    ('mixed_verge',(245,80),partial(verge,kind='mixed'),'plant','foreground'),
    ('alpine_verge',(170,64),partial(verge,kind='alpine'),'plant','foreground'),
    ('seedhead_verge',(215,88),partial(verge,kind='seedheads'),'plant','foreground'),
    ('heather_scrub',(190,72),partial(scrub,kind='heather'),'plant','foreground'),
    ('low_scrub',(230,94),partial(scrub,kind='bush'),'plant','foreground'),
    ('scree_bank',(420,115),partial(rubble,kind='scree'),'stone','backdrop'),
    ('broken_slabs',(260,120),partial(rubble,kind='slabs'),'stone','foreground'),
    ('framing_crag',(330,440),partial(rubble,kind='spire'),'stone','foreground'),
    ('valley_wall',(1080,520),partial(valley_landform,kind='wall'),'stone','backdrop'),
    ('valley_shoulder',(960,400),partial(valley_landform,kind='shoulder'),'plant','backdrop'),
    ('valley_bench',(900,350),partial(valley_landform,kind='bench'),'stone','backdrop'),
    ('weathered_spur',(660,460),partial(valley_landform,kind='spur'),'stone','backdrop'),
    ('valley_floor',(1160,180),partial(valley_landform,kind='floor'),'plant','backdrop'),
    ('valley_tree',(230,270),partial(broadleaf,kind='tree'),'wood','foreground'),
    ('valley_copse',(520,260),partial(broadleaf,kind='copse'),'wood','backdrop'),
    ('wet_verge',(270,91),wet_verge,'plant','foreground'),
    ('turf_fringe',(400,39),turf_fringe,'plant','foreground'),
)
ART={'fantasy_upland_'+name:(ground_art if getattr(paint,'func',None) in (ridge,meadow,valley_landform) else flat_art)(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'fantasy_upland_'+name:role for name,size,paint,material,role in GROUPS}
for name, radius in (("snow_massif", 23), ("snow_saddle", 21), ("snow_horn", 12), ("snow_spires", 12)):
    ART[f"fantasy_upland_{name}_soft"] = soft_art(ART["fantasy_upland_" + name], radius)
    ROLES[f"fantasy_upland_{name}_soft"] = "backdrop"
TARGETS=targets(ART, near=[name for name, role in ROLES.items() if role == 'foreground'])
