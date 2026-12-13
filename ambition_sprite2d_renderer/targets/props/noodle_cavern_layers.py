"""Flat elevations for the Noodle cavern's large environmental layer kit.

Rims, silhouettes, mineral beds and noodle folds occupy independent XY cards.
No drawn receding surfaces, projected geometry, or detached ground shadows.
The negative space of a rim is transparent; another placement supplies the
view through it. All dimensions and palette choices are authored material.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import targets
from ._noodle_flat_art import clip, flat_art, line2, tapered_noodle
from ._scenery_surface_art import curve

# Quiet mineralized pasta colors. The scene controls illumination and fog.
FOLD = ('#334c44', '#516a55', '#768568', '#a8a582')
DRIP = ('#3b554a', '#607962', '#899778', '#b4b69a')


def _scaled(size, points):
    w, h = size
    return [(w*x,h*y) for x,y in points]


def _rims(c, kind):
    """A single cut-out plane, open below an irregular cave crown."""
    w,h=c.size
    profiles={
        'mantle':[(.982,.96),(.90,.96),(.875,.78),(.82,.67),(.81,.52),(.74,.42),(.63,.30),(.52,.29),(.44,.36),(.36,.34),(.25,.45),(.19,.60),(.14,.57),(.105,.80),(.075,.96),(.018,.96)],
        'ragged':[(.982,.72),(.92,.67),(.88,.80),(.81,.62),(.76,.59),(.70,.37),(.63,.47),(.55,.25),(.49,.34),(.43,.28),(.35,.41),(.30,.64),(.24,.52),(.17,.75),(.10,.63),(.018,.77)],
        'canopy':[(.982,.35),(.91,.48),(.87,.82),(.81,.66),(.77,.87),(.70,.50),(.64,.36),(.55,.24),(.46,.34),(.40,.25),(.32,.46),(.27,.72),(.20,.89),(.16,.68),(.10,.80),(.06,.50),(.018,.36)],
    }
    palette={
        'mantle':('#2a433f','#39564a','#486454','#617561'),
        'ragged':('#324b42','#455d49','#59735a','#829074'),
        'canopy':('#263c35','#354c3d','#506047','#687758'),
    }[kind]
    edge=curve(_scaled(c.size,profiles[kind]))
    # Curve interpolation at the end of a shelf must not leave its frame.
    edge=[(max(9,min(w-9,x)),max(9,min(h-9,y))) for x,y in edge]
    # Follow the irregular rim, then close along the upper boundary. No side
    # wall, interior rim, perspective face, or fake extrusion is drawn.
    shape=[(9,9),(w-9,9)]+edge
    c.poly(shape,palette[0],None)
    d=Canvas(c.size,super_scale=c.s);rng=Random({'mantle':41,'ragged':74,'canopy':103}[kind])
    # A few discontinuous sediment ribbons track the exposed silhouette, not
    # a vanishing point. Their widths are chosen in the frontal plane.
    for i,(offset,width) in enumerate(((7,3.6),(18,1.8),(34,5.2),(56,1.5),(87,4.0),(121,1.5))):
        pts=[(x,y-offset+3*sin(x*.035+i*.8)) for x,y in edge]
        d.line(pts,palette[1 if i%2==0 else 2],width)
        # Intermittent scalloped edges hint at mineralized pasta sheets.
        for j in range(5):
            a=rng.randrange(2,len(pts)-10);b=min(len(pts),a+rng.randrange(5,17))
            d.line([(x,y-1.3+.8*sin(x*.23)) for x,y in pts[a:b]],palette[3],.9)
    for j in range(8):
        x=rng.uniform(16,w-22);y=rng.uniform(20,h*.32); length=rng.uniform(10,35)
        d.line(curve([(x,y),(x+length*.32,y+2),(x+length*.65,y-2),(x+length,y+1)]),palette[2],1.0)
    for _ in range(w*h//1400):
        x=rng.uniform(12,w-12);y=rng.uniform(12,h-12)
        d.disk((x,y),rng.uniform(.5,1.5),palette[1],None)
    clip(c,d,shape)
    c.line(edge,palette[2],1.4)


def hollow(c):
    """A quiet solid dark silhouette behind (not painted into) a rim."""
    w,h=c.size
    shape=curve(_scaled(c.size,[(.045,.97),(.035,.67),(.10,.38),(.22,.18),(.40,.075),(.57,.05),(.77,.16),(.88,.33),(.95,.55),(.965,.97)]))
    shape=[(max(9,min(w-9,x)),max(9,min(h-9,y))) for x,y in shape]
    c.poly(shape,'#14292b',None)
    # Broad low-contrast contours are material mottling; no concentric tunnel
    # rings. Most of the opening remains deliberately quiet.
    d=Canvas(c.size,super_scale=c.s);rng=Random(107)
    for _ in range(16):
        x=rng.uniform(w*.07,w*.75);y=rng.uniform(h*.12,h*.90)
        pts=curve([(x,y),(x+w*.055,y-5),(x+w*.13,y+3),(min(w-9,x+w*.20),y-2)])
        d.line(pts,'#1b3030',rng.uniform(1.2,4.0))
    clip(c,d,shape)


def shelf(c, variant='low'):
    """Flat mineral bank silhouette, with no top plane."""
    w,h=c.size
    profiles={
        'low':[(.02,.92),(.02,.58),(.095,.49),(.15,.54),(.22,.35),(.31,.33),(.39,.51),(.47,.56),(.55,.42),(.65,.45),(.73,.23),(.81,.27),(.89,.52),(.98,.55),(.98,.92)],
        'high':[(.02,.92),(.02,.43),(.09,.35),(.15,.23),(.21,.32),(.30,.52),(.39,.47),(.44,.31),(.51,.27),(.57,.42),(.66,.54),(.75,.49),(.81,.56),(.91,.37),(.98,.43),(.98,.92)],
    }
    # Rounded chipped crown. Keep the bottom and lateral cut lines simple so
    # adjacent placements can be overlapped offscreen or behind terrain.
    pts=_scaled(c.size,profiles[variant]);top=curve(pts[1:-1]);top=[(max(9,min(w-9,x)),max(9,min(h-9,y))) for x,y in top]
    shape=[pts[0]]+top+[pts[-1]]
    c.poly(shape,'#304d47' if variant=='low' else '#3e5a4f',None)
    d=Canvas(c.size,super_scale=c.s);rng=Random(614 if variant=='low' else 615)
    for j in range(6):
        for offset,color,width in ((11+j*13,'#476758',3.0),(15+j*13,'#69816b',.85)):
            d.line([(x,y+offset+1.5*sin(x*.07+j)) for x,y in top],color,width)
    for _ in range(34):
        x=rng.uniform(13,w-23);y=rng.uniform(h*.38,h*.87)
        d.line([(x,y),(x+6,y-2),(x+13,y+1)],'#567464',.9)
    clip(c,d,shape);c.line(top,'#738975',1.6)


def needles(c, hanging=False):
    """An attached bank of tapered mineral/pasta formations, in elevation."""
    w,h=c.size;rng=Random(221 if hanging else 222)
    def point(x,y): return (x,h-y if hanging else y)
    # Base joins every stalk and can tuck behind another layer, never floats.
    b=h-10
    base=curve([(12,b-14),(w*.14,b-22),(w*.29,b-15),(w*.44,b-27),(w*.59,b-13),(w*.77,b-20),(w-12,b-9)])
    c.poly([point(x,y) for x,y in base]+[point(w-12,b),point(12,b)],DRIP[0],None)
    stalks=[(.12,.33,.09),(.23,.53,.105),(.36,.79,.12),(.49,.41,.09),(.58,.61,.105),(.72,.88,.12),(.84,.47,.085),(.91,.29,.07)]
    for j,(u,length,spread) in enumerate(stalks):
        x=w*u;y=b-8;dx=rng.uniform(-w*.05,w*.05);top=y-h*length;rw=w*spread*.5
        profile=curve([(x-rw,y),(x-rw*.8,y-h*length*.32),(x+dx-rw*.38,top+h*length*.23),(x+dx,top),(x+dx+rw*.5,top+h*length*.27),(x+rw*.83,y-h*length*.34),(x+rw,y)])
        profile=[(max(9,min(w-9,a)),max(9,min(h-9,b_))) for a,b_ in profile]
        s=[point(a,b_) for a,b_ in profile];c.poly(s,DRIP[1 if j%3 else 0],DRIP[0],1.0)
        d=Canvas(c.size,super_scale=c.s)
        for k in range(3):
            off=(k-1)*rw*.38
            d.line([point(a,b_) for a,b_ in curve([(x+off,y-3),(x+off+dx*.3,y-h*length*.34),(x+dx+off*.4,top+h*length*.17)])],DRIP[2 if k==1 else 1],1.2 if k==1 else .85)
        clip(c,d,s)
    c.line([point(x,y) for x,y in base],DRIP[2],1.3)


def drapery(c, variant='broad'):
    """Wide irregular ribbons, tied into a single hanging pasta canopy."""
    w,h=c.size;rng=Random(362 if variant=='broad' else 363)
    # A real common upper attachment silhouette; individual ribbons terminate
    # on it and never rely on a painted shadow for grounding.
    n=9 if variant=='broad' else 12
    knots=[(w*.06,13),(w*.22,9),(w*.41,15),(w*.59,10),(w*.76,17),(w*.94,14)]
    root=curve(knots);c.line(root,FOLD[0],8)
    # Draw long/wide sheets first, short strands in front. Everything is a
    # 2D overlapping profile, not an edge-on view of a solid sheet.
    for i in range(n):
        u=(i+.5)/n;x=w*(.085+.83*u);span=w*rng.uniform(.026,.056)
        length=h*rng.uniform(.27,.82)*(1 if variant=='broad' else .86)
        if variant=='broad' and i in (1,5):length=h*.89
        dx=rng.uniform(-w*.095,w*.095); end=max(17,min(w-17,x+dx))
        pts=curve([(x,16),(x+dx*.27+3*sin(i),16+length*.28),(end-dx*.22,16+length*.64),(end,16+length)])
        left=[];right=[]
        for k,(a,b) in enumerate(pts):
            t=k/(len(pts)-1);rw=span*(.72+.22*sin(pi*t)+.13*sin(t*13+i))*(1-.62*t**3)
            left.append((max(9,a-rw/2),b));right.append((min(w-9,a+rw/2),b))
        shape=left+right[::-1];c.poly(shape,FOLD[1 if i%3 else 0],FOLD[0],1)
        # Soft ruffle along one edge, same frontal profile from every camera.
        d=Canvas(c.size,super_scale=c.s);d.line([(a+(b[0]-a)*.40,y) for (a,y),b in zip(left,right)],FOLD[2],max(.9,span*.20))
        d.line([(a+1.0,y+.7*sin(k*.8)) for k,(a,y) in enumerate(left)],FOLD[3],.8)
        clip(c,d,shape)
        if i%3==1:
            x2=max(15,min(w-15,end+12));tapered_noodle(c,[(x+5,17),(x+9,16+length*.3),(x2-5,16+length*.65),(x2,min(h-12,16+length*1.05))],2.8,1.1,FOLD)


GROUPS=(
    ('vault_mantle',(768,420),partial(_rims,kind='mantle'),'stone','backdrop'),
    ('vault_ragged',(704,320),partial(_rims,kind='ragged'),'stone','backdrop'),
    ('canopy_rim',(704,240),partial(_rims,kind='canopy'),'stone','foreground'),
    ('recess_hollow',(560,390),hollow,'stone','backdrop'),
    ('mineral_shelf_low',(520,188),partial(shelf,variant='low'),'stone','backdrop'),
    ('mineral_shelf_high',(520,188),partial(shelf,variant='high'),'stone','backdrop'),
    ('stalagmite_bank',(272,194),needles,'stone','backdrop'),
    ('stalactite_bank',(272,194),partial(needles,hanging=True),'stone','backdrop'),
    ('pasta_drapery',(272,240),drapery,'food','foreground'),
    ('pasta_drapery_fine',(272,240),partial(drapery,variant='fine'),'food','foreground'),
)
ART={'noodle_cavern_'+name:flat_art(size,draw,material) for name,size,draw,material,role in GROUPS}
ROLES={'noodle_cavern_'+name:role for name,size,draw,material,role in GROUPS}
TARGETS=targets(ART)
