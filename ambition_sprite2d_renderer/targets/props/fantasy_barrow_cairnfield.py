"""Flat elevations for the burial road and Cairnfield.

The scenic banks have their own turf contours. Ground profiles are reference
art for the existing two-dimensional collision surfaces, not new collision.
"""
from functools import lru_cache, partial
from math import sin, cos
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, contour_mask
from .fantasy_barrow_approach import STONE, rock, tuft
from .fantasy_barrow_layers import block


def turf_face(c, crest, bottom, seed, *, cutaway=False):
    """Paint a continuous frontal land elevation within its contour."""
    w, h = c.size
    rng = Random(seed)
    left, right = crest[0][0], crest[-1][0]
    shape = crest + [(right, bottom), (left, bottom)]
    c.poly(shape, '#71644e' if cutaway else '#656b49', None)
    d = Canvas(c.size, super_scale=c.s)
    colors = ('#827459', '#6d614e', '#776951', '#625b48') if cutaway else (
        '#798056', '#68744b', '#71794e', '#5c6945')
    for i, col in enumerate(colors):
        top = [(x, y + 8 + i*h*.19 + 5*sin(x*.021+i) + 3*sin(x*.059)) for x,y in crest]
        d.poly(top + [(right,bottom),(left,bottom)], col, None)
    for _ in range(int(w*h/420)):
        x = rng.uniform(left,right); y = rng.uniform(0,bottom)
        a = rng.uniform(2,9); b = a*rng.uniform(.25,.55)
        col = rng.choice(('#91876a','#5d5948','#79725b') if cutaway else ('#8b9062','#596a46','#778654','#9a9e6e'))
        d.poly([(x-a,y),(x-a*.3,y-b),(x+a*.6,y-b*.6),(x+a,y),(x,y+b*.5)],col,None)
    d.line(crest,'#526044',5 if cutaway else 6)
    d.line([(x,y+2) for x,y in crest],'#89945d',2)
    clipped(c,d,contour_mask(c,shape))


def mound(c, kind):
    """One turf-covered shoulder behind the doorway and walking slope."""
    w,h=c.size; seed=4110 if kind=='votive' else 4111; rng=Random(seed)
    # Smooth rising shoulder, not a separate dome over the doorway.
    knots = [(0,.89),(.08,.76),(.16,.48),(.26,.27),(.40,.13),(.56,.105),(.72,.18),(.86,.43),(.94,.72),(1,.89)]
    if kind=='watch':
        knots=[(0,.89),(.08,.73),(.18,.43),(.30,.19),(.43,.11),(.59,.09),(.73,.16),(.84,.35),(.94,.70),(1,.89)]
    from ._scenery_surface_art import curve
    crest=curve([(16+x*(w-32),y*(h-16)) for x,y in knots])
    crest=[(max(16,min(w-16,x)),max(22,min(h-21,y))) for x,y in crest]
    turf_face(c,crest,h-14,seed)
    # Exposed pieces of the old retaining courses are embedded in the turf.
    # They are weathered faces on this elevation, not a separate hill or ledge.
    for start, heights in ((.44,(1,2,2,1)),(.69,(1,2,1))):
        x0=w*start; pitch=33; y0=h*(.61 if start<.6 else .53)
        if kind=='watch': y0+=5
        for j,n in enumerate(heights):
            x=x0+j*pitch
            for i in range(n):
                block(c,x+1,y0-(i+1)*17,pitch-2,16,rng,STONE)
            if j%2==0:
                tuft(c,x+pitch*.5,y0-n*17+2,rng,'heath',.48)
    # Vegetation belongs to the mound surface. Keep the door face unobstructed.
    for j,(x,y) in enumerate(crest[4:-4:4]):
        if rng.random()<.65:
            tuft(c,x,y+4,rng,'heath' if j%3 else 'grass',rng.uniform(.42,.72))


def enclosure(c, kind):
    """A broken low enclosure elevation, including its stone footing."""
    w,h=c.size; rng=Random(4201 if kind=='votive' else 4202)
    foot=h-17; n=11; pitch=(w-34)/n; rh=18
    heights=([1,2,3,3,2,1,0,1,2,2,1] if kind=='votive' else [2,3,4,3,2,1,1,2,3,2,1])
    for j,rows in enumerate(heights):
        x=17+j*pitch
        for row in range(rows):
            # Courses retain the same datum across all remaining segments.
            y=foot-(row+1)*rh
            block(c,x+1,y+1,pitch-2,rh-2,rng,STONE)
        if rows:
            y=foot-rows*rh
            if j%3==0: rock(c,x+pitch*.5,y+3,pitch*.76,13,rng)
            if j%2==0: tuft(c,x+pitch*.50,y+3,rng,'heath',.5)
    for x in (w*.23,w*.60,w*.78): tuft(c,x,foot,rng,'grass',.55)


def monuments(c, kind):
    """Weathered ritual stonework. The front elevation contains open gaps."""
    w,h=c.size; rng=Random(4300 if kind=='trilithon' else 4301); foot=h-18
    if kind=='trilithon':
        rock(c,w*.27,foot,w*.20,h*.67,rng)
        rock(c,w*.68,foot,w*.19,h*.63,rng)
        # The lintel meets both uprights; no painted side or top plane.
        y=foot-h*.64
        p=[(w*.15,y+6),(w*.14,y-15),(w*.28,y-22),(w*.72,y-20),(w*.82,y-8),(w*.80,y+9),(w*.58,y+13),(w*.34,y+9)]
        c.poly(p,'#878875',None); c.line(p[1:5],'#a9a58e',2)
        c.line([(w*.44,y-18),(w*.47,y-4),(w*.43,y+9)],'#565e50',1.8)
        rock(c,w*.83,foot,w*.23,h*.23,rng)
    else:
        # Different heights and lean, with incised memorial marks rather than props on the walk plane.
        for x,ww,hh in ((.16,.19,.41),(.36,.22,.73),(.63,.23,.58),(.84,.19,.34)):
            rock(c,w*x,foot,w*ww,h*hh,rng)
            y=foot-h*hh*.55
            c.line([(w*x,y-9),(w*x-7,y),(w*x,y+9),(w*x+7,y),(w*x,y-9)],'#555d50',1.4)
    for x in (w*.13,w*.47,w*.77,w*.87):tuft(c,x,foot,rng,'heath',.64)


def near_bank(c, kind):
    """Broad foreground terrain with attached shale, heath and bracken."""
    w,h=c.size; seed=4401 if kind=='heath' else 4402; rng=Random(seed)
    crest=[(18+(w-36)*i/100,h*(.32+.075*sin(i*.17+seed)+.04*sin(i*.43)+.23*abs(2*i/100-1)**6)) for i in range(101)]
    turf_face(c,crest,h-15,seed)
    # Tall growth is restricted to the crest. This gives the near bank a
    # substantial silhouette without isolated object-like floor decorations.
    for j,(x,y) in enumerate(crest[3:-3:3]):
        if j%7==2: rock(c,x,y+8,36+rng.uniform(-5,15),24+rng.uniform(0,19),rng)
        tuft(c,x,y+5,rng,'heath' if kind=='heath' or j%3 else 'grass',rng.uniform(.72,1.06))
        if j%5==0:
            for a in (-.9,-.42,.20,.68):
                ht=rng.uniform(21,33);dx=ht*sin(a);dy=-ht*cos(a)
                c.line([(x,y+4),(x+dx*.5,y+dy*.54),(x+dx,y+dy)],'#8d8953',1.3)
                for t in (.32,.49,.66,.82):
                    px=x+dx*t;py=y+dy*t;span=(1-t)*10
                    for side in (-1,1):
                        c.poly([(px,py),(px+side*span,py-4),(px+side*span*.46,py-6),(px,py-2)],rng.choice(('#777f48','#97965a','#a49a62')),None)


# The continuous room profile is a reference for the existing collision.
# No exported scenery placement should use this room-specific drawing.
@lru_cache(maxsize=3)
def road_frame(density):
    w,h=2640,208
    c=Canvas((w,h),super_scale=2*density)
    def rise(x):
        return max(64*max(0,min(1,(x-768)/192,(1408-x)/192)),
                   80*max(0,min(1,(x-1904)/208,(2544-x)/208)))
    crest=[(x,80-rise(x)) for x in range(0,w+1,4)]
    turf_face(c,crest,h,4501,cutaway=True)
    return c.image.resize((w*density,h*density),Image.Resampling.LANCZOS)


@lru_cache(maxsize=3)
def summit_frame(density):
    """A dry-stacked cairn fits the existing 64 by 48 solid footprint."""
    w,h=64,48; c=Canvas((w,h),super_scale=3*density); rng=Random(4601)
    # Keep the walkable crown flat, without the old repeated cobble texture.
    c.poly([(0,h),(1,12),(5,2),(59,2),(63,12),(64,h)],'#4f574c',None)
    for y, widths, left in ((33,(20,24,20),0),(18,(29,35),0),(3,(19,27,18),0)):
        x=left
        for width in widths:
            block(c,x+1,y,width-2,14,rng,STONE); x+=width
    c.line([(6,2),(58,2)],'#a7a58a',2)
    c.line([(3,44),(21,44)],'#727b4d',3)
    return c.image.resize((w*density,h*density),Image.Resampling.LANCZOS)


GROUPS=(
    ('votive_shoulder',(930,270),partial(mound,kind='votive'),'soil','backdrop'),
    ('watch_shoulder',(930,290),partial(mound,kind='watch'),'soil','backdrop'),
    ('broken_enclosure',(440,120),partial(enclosure,kind='votive'),'stone','backdrop'),
    ('high_enclosure',(440,138),partial(enclosure,kind='watch'),'stone','backdrop'),
    ('ruined_trilithon',(230,164),partial(monuments,kind='trilithon'),'stone','backdrop'),
    ('memorial_row',(310,164),partial(monuments,kind='row'),'stone','backdrop'),
    ('heath_forebank',(740,182),partial(near_bank,kind='heath'),'soil','foreground'),
    ('bracken_forebank',(740,182),partial(near_bank,kind='bracken'),'soil','foreground'),
)
PREFIX='fantasy_barrow_cairnfield_'
ART={PREFIX+n:flat_art(size,painter,material) for n,size,painter,material,role in GROUPS}
ROLES={PREFIX+n:role for n,size,painter,material,role in GROUPS}
ART[PREFIX+'road_profile']=PropArt((2640,208),lambda:(road_frame(1),),'soil')
ART[PREFIX+'summit_cairn']=PropArt((64,48),lambda:(summit_frame(1),),'stone')
ROLES.update({PREFIX+'road_profile':'middle',PREFIX+'summit_cairn':'middle'})
TARGETS=targets(ART)
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3):
        raise ValueError('Cairnfield scenery has one static idle frame')
    spec=ART[target]
    if target==PREFIX+'road_profile':
        return road_frame(density),spec.size
    if target==PREFIX+'summit_cairn':
        return summit_frame(density),spec.size
    return spec.preview_frame(density),spec.size
