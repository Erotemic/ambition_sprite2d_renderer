"""Finite mathematical landforms, frontal elevations with exact polygon outlines."""
from functools import partial
from random import Random
from .math_mountain_layers import flat_art, targets, PAD, SCALE, cantor_intervals

# Local XY, y up. Flat top is the walkable surface; tapered rock below.
SHAPES = {
 'island_a': ((0,0),(256,0),(240,-64),(176,-144),(112,-192),(48,-112)),
 'island_b': ((0,0),(192,0),(224,-48),(160,-128),(64,-160),(16,-64)),
 'island_c': ((0,0),(320,0),(288,-96),(208,-160),(80,-128),(32,-64)),
 'affine_a': ((0,0),(320,0),(256,-96),(224,-256),(-96,-256),(-64,-96)),
 'affine_b': ((0,0),(256,0),(320,-96),(352,-224),(96,-224),(64,-96)),
 'cave_wall': ((0,0),(384,0),(384,-160),(0,-160)),
}

def bounds(p):
    return min(x for x,y in p),max(x for x,y in p),max(y for x,y in p),min(y for x,y in p)

def draw(c, shape, variant):
    from .math_mountain_layers import Canvas, clipped, contour_mask
    a,b,t,d=bounds(shape)
    def p(x,y): return PAD+(x-a)/SCALE,PAD+(t-y)/SCALE
    colors=(('#596e83','#738c99','#8da8a8','#c5d6bd'),('#786989','#9485a2','#b2a1b5','#e1d1cb'),('#587c79','#71958d','#9eb4a2','#d0d9b6'))[variant]
    outline=[p(x,y) for x,y in shape];c.poly(outline,colors[0],None)
    layer=Canvas(c.size,super_scale=c.s);rng=Random(83+variant)
    for y in range(d-48,t+48,48):
        for x in range(a-64,b+64,64):
            q=[p(x,y),p(x+64,y),p(x+88,y+48),p(x+24,y+48)]
            layer.poly(q[:3],rng.choice(colors[:3]),None);layer.poly([q[0],q[2],q[3]],rng.choice(colors[:3]),None)
    for y in range(d+24,t,48):
        layer.line([p(a,y),p((a+b)/2,y+12),p(b,y-8)],colors[2],2)
    clipped(c,layer,contour_mask(c,outline))
    c.line([p(*shape[0]),p(*shape[1])],colors[3],4)
    if variant==1:
        for depth in (1,2,3):
            for lo,hi in cantor_intervals(depth):
                c.line([p(shape[0][0]+24+lo*(shape[1][0]-48),-12-depth*9),p(24+hi*(shape[1][0]-48),-12-depth*9)],colors[3],1)

ART={}
for i,(name,shape) in enumerate(SHAPES.items()):
    a,b,t,d=bounds(shape)
    ART['math_highland_'+name]=flat_art(((b-a)//2+2*PAD,(t-d)//2+2*PAD),partial(draw,shape=shape,variant=i%3))
ROLES={k:'backdrop' for k in ART}
TARGETS=targets(ART)

# Irregular cavern elevations. The same polygons define proposed solids.
CAVERN = {
 'vault_a': ((0,0),(80,16),(160,0),(240,0),(320,16),(448,0),(448,-112),(384,-144),(320,-96),(240,-64),(160,-96),(80,-144),(0,-112)),
 'vault_b': ((0,0),(96,0),(192,16),(288,0),(384,0),(448,0),(448,-144),(352,-96),(256,-48),(160,-80),(64,-128),(0,-160)),
 'pillar': ((0,0),(96,0),(80,-80),(64,-144),(96,-224),(0,-224),(24,-144),(16,-80)),
 'stalactite': ((0,0),(112,0),(88,-48),(64,-144),(40,-80),(16,-48)),
}
for i,(name,shape) in enumerate(CAVERN.items()):
    a,b,t,d=bounds(shape)
    ART['math_highland_'+name]=flat_art(((b-a)//2+2*PAD,(t-d)//2+2*PAD),partial(draw,shape=shape,variant=(i+1)%3))
ROLES={k:'backdrop' for k in ART}
TARGETS=targets(ART)

# Asymmetric chamber boundaries; top and bottom profiles share collision data.
CHAMBERS = {
 'basin': ((0,0),(96,-32),(240,-32),(352,0),(512,0),(640,64),(768,64),(768,-240),(0,-240)),
 'arch_roof': ((0,0),(768,0),(768,-240),(672,-208),(560,-96),(400,-48),(240,-80),(96,-176),(0,-240)),
 'ramp': ((0,0),(128,0),(256,64),(384,128),(512,128),(512,-128),(0,-128)),
 'spur': ((0,0),(224,0),(192,-64),(96,-128),(0,-96)),
 'wall': ((0,0),(192,0),(160,-160),(192,-320),(128,-480),(0,-480)),
}
for i,(name,shape) in enumerate(CHAMBERS.items()):
    a,b,t,d=bounds(shape)
    ART['math_highland_'+name]=flat_art(((b-a)//2+2*PAD,(t-d)//2+2*PAD),partial(draw,shape=shape,variant=i%3))
ROLES={k:'backdrop' for k in ART}
TARGETS=targets(ART)

# V17: broad continuous strata, and mineral growth on explicit support points.
from math import sin, pi

def cavern_back(c):
    w,h=c.size
    c.poly([(16,16),(w-16,16),(w-16,h-16),(16,h-16)],'#263547',None)
    for j in range(12):
        y=20+j*(h-40)/12
        xs=list(range(18,w-17,24))+[w-18]
        q=[(x,y+10*sin(x/85+j*.6)+5*sin(x/29+j)) for x in xs]
        q=[(x,max(18,min(h-18,v))) for x,v in q]
        c.poly(q+[(w-18,min(h-18,y+34)),(18,min(h-18,y+34))],('#344355','#303e50','#3b465b')[j%3],None)
        c.line(q,'#4b5265',1.5)
    rng=Random(170)
    for i in range(100):
        x=rng.randrange(24,w-24);y=rng.randrange(24,h-24)
        c.line([(x,y),(x+6,y-3),(x+11,y)],'#465369',1)

def crystal(c,variant):
    colors=('#6ba9b0','#b3e0d9','#427783') if variant==0 else ('#a58fc9','#e0c9ed','#72648f')
    for x,h,w in ((38,38,17),(66,72,23),(97,49,19)):
        y=105; t=y-h
        if variant==0:
            pts=[(x-w,y),(x-w,t+10),(x,t),(x+w,t+10),(x+w,y)]
        else:
            pts=[(x-w,y-12),(x,t),(x+w,y-12),(x,y)]
        c.poly(pts,colors[0],colors[1],1.2)
        c.poly([(x,t),(x+w,t+10 if variant==0 else y-12),(x+w if variant==0 else x,y),(x,y)],colors[2],None)
        c.line([(x,t),(x,y)],colors[1],1)

ART['math_highland_cavern_back']=flat_art((1056,800),cavern_back)
for i,k in enumerate(('cubic','octahedral')):
    ART['math_highland_'+k]=flat_art((144,122),partial(crystal,variant=i))
ROLES={k:'backdrop' for k in ART}
TARGETS=targets(ART)

# V18: opaque frontal silhouettes, intentionally without walkable rim highlights.
def near_rock(c, variant):
    w,h=c.size
    profiles=[[(0,0),(w*.72,0),(w*.82,h*.16),(w*.58,h*.35),(w*.9,h*.55),(w*.68,h*.76),(w,h),(0,h)],[(0,h),(0,h*.72),(w*.18,h*.48),(w*.34,h*.65),(w*.58,h*.12),(w*.72,h*.42),(w*.86,h*.28),(w,h*.66),(w,h)],[(0,0),(w,0),(w,h*.32),(w*.74,h*.48),(w*.53,h*.24),(w*.28,h*.64),(0,h*.45)]]
    outline=[(16+x*(w-32)/w,16+y*(h-32)/h) for x,y in profiles[variant]]; c.poly(outline,'#202c3b',None)
    from .math_mountain_layers import Canvas, clipped, contour_mask
    layer=Canvas(c.size,super_scale=c.s); rng=Random(180+variant)
    for y in range(-80,h+80,65):
        for x in range(-100,w+100,85):
            layer.poly([(x,y),(x+85,y-15),(x+110,y+55),(x+20,y+65)],rng.choice(('#263545','#29394a','#314052','#222f40')),None)
    clipped(c,layer,contour_mask(c,outline))
    c.line(outline[1:-1],'#39495b',2)
for i,k in enumerate(('near_pillar','near_crystals','near_vault')):
    ART['math_highland_'+k]=flat_art((260,480) if i==0 else (420,260),partial(near_rock,variant=i))
ROLES={k:'backdrop' for k in ART}
TARGETS=targets(ART)
