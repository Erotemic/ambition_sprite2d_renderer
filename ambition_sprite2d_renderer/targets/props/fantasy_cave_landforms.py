"""Large flat cave elevations and separate animated water curtains."""
from functools import partial
from math import pi, sin, cos, tau
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint, curve
from .fantasy_cave_layers import PALETTES, rock, soften, moss_texture
from .fantasy_barrow_atmosphere import animated_target, painted_frame


def points(c, coords):
    w, h = c.size
    return [(x*w, y*h) for x, y in coords]


def flaked_surface(c, contour, material, seed, *, crown=(), underside=()):
    """Paint local fracture faces and worn edges in a flat elevation."""
    rock(c, contour, material, seed)
    w, h = c.size
    rng = Random(seed + 371)
    p = PALETTES[material]
    mask = contour_mask(c, contour)
    d = Canvas(c.size, super_scale=c.s)
    # Large, irregular cleavage surfaces share the general direction of the rock.
    # Use local shading within the silhouette; do not paint projected side faces.
    if material in ('granite','deep'):
        for _ in range(max(5,int(w*h/18500))):
            x,y=rng.uniform(-.12,.92)*w,rng.uniform(-.10,.94)*h
            length=rng.uniform(90,min(360,w*.55))
            rise=length*rng.uniform(-.85,.85)
            thick=rng.uniform(24,105)
            a=[(x,y),(x+length*.21,y+rise*.28-thick*.19),
               (x+length*.49,y+rise*.46+thick*.12),
               (x+length*.76,y+rise*.78-thick*.16),(x+length,y+rise)]
            b=[(u,v+thick*sin(pi*i/(len(a)-1))**.75) for i,(u,v) in enumerate(a)]
            dark=tint(p[0],p[4],.60); light=tint(p[2],p[-1],.54)
            plane=tint(p[0],p[2],.74) if rng.random()<.47 else dark
            d.poly(a+b[::-1],(*plane[:3],rng.randrange(115,190)),None)
            d.line(a[1:-1],(*light[:3],200),rng.uniform(1.2,2.8))
            d.line(b[1:-1],(*dark[:3],175),rng.uniform(.8,2.2))
            if rng.random()<.58:
                u,v=a[2]
                d.line([(u,v),(u-12,v+21),(u-8,v+35),(u-28,v+65)],
                       (*dark[:3],160),1.3)
    elif material in ('slate','wet'):
        # Thin ledges and chipped laminae, not isolated diamond plates.
        for _ in range(max(7,int(w*h/12000))):
            x,y=rng.uniform(-.15,.95)*w,rng.uniform(-.05,.95)*h
            length=rng.uniform(50,min(280,w*.44));rise=length*rng.uniform(-.32,.19)
            a=[(x,y),(x+length*.19,y+rise*.24),(x+length*.53,y+rise*.55+2),
               (x+length*.80,y+rise*.81-1),(x+length,y+rise)]
            col=tint(p[0],p[4],.68);hi=tint(p[1],p[-1],.49)
            d.line(a,(*col[:3],173),rng.uniform(1.0,3.5))
            d.line([(u,v-2.2) for u,v in a[1:-1]],(*hi[:3],150),.85)
    # Small mineral accents are already present in rock(). Leave the large faces
    # readable, especially when seen at a small game scale.
    # The short edge bands describe weathered stone, not top or side faces.
    for edge, color, shift in ((crown,tint(p[2],p[-1],.65),3),
                               (underside,tint(p[0],p[4],.75),-4)):
        for a,b in zip(edge,edge[1:]):
            if rng.random()<.12:
                continue
            u,v=a; x,y=b
            d.line([(u,v+shift),(x,y+shift)],color,rng.uniform(1.1,2.6))
            if shift>0 and rng.random()<.70:
                d.line([(u+(x-u)*.12,v+(y-v)*.12+shift+5),
                        (u+(x-u)*.68,v+(y-v)*.68+shift+5)],
                       tint(p[0],p[4],.48),1.6)
    clipped(c,d,mask)


def open_vault(c, material, seed, low=False):
    """A connected rock crown with an open lower edge and two rock legs."""
    outer=[(.025,.974),(.032,.62),(.018,.31),(.075,.12),(.24,.05),
           (.47,.026),(.68,.044),(.86,.063),(.965,.17),(.98,.47),(.972,.974)]
    if low:
        inner=[(.83,.974),(.83,.80),(.75,.68),(.68,.52),(.56,.46),(.41,.47),
               (.29,.53),(.19,.69),(.15,.85),(.20,.974)]
    else:
        inner=[(.73,.974),(.76,.80),(.70,.64),(.76,.47),(.69,.30),(.57,.19),
               (.44,.21),(.33,.26),(.23,.39),(.19,.59),(.22,.78),(.27,.974)]
    outline=soften(points(c,outer+inner),True)
    flaked_surface(c,outline,material,seed,underside=points(c,inner))
    # Short highlight strokes along the fractured opening leave gaps.
    d=Canvas(c.size,super_scale=c.s);p=PALETTES[material]
    for a,b in zip(points(c,inner)[1:-1],points(c,inner)[2:]):
        if abs(a[1]-b[1])>c.size[1]*.20: continue
        d.line([a,b],tint(p[0],p[-1],.36),1.3)
    clipped(c,d,contour_mask(c,outline))


PROFILES={
    'talus': [(.025,.76),(.10,.52),(.19,.54),(.24,.37),(.34,.30),(.43,.46),
              (.49,.35),(.61,.24),(.73,.30),(.77,.56),(.86,.52),(.975,.77)],
    'bench': [(.025,.69),(.10,.55),(.19,.54),(.27,.35),(.36,.33),(.52,.34),
              (.58,.29),(.68,.32),(.71,.50),(.87,.53),(.975,.72)],
    'slate': [(.025,.70),(.15,.56),(.23,.57),(.37,.40),(.45,.43),(.62,.28),
              (.74,.23),(.81,.28),(.87,.46),(.94,.55),(.975,.69)],
    'slate_broken': [(.025,.70),(.11,.45),(.24,.27),(.36,.24),(.47,.30),(.52,.47),
                     (.62,.45),(.73,.54),(.81,.43),(.91,.54),(.975,.67)],
    'shelter': [(.025,.60),(.10,.42),(.20,.44),(.29,.25),(.40,.20),(.51,.25),
                (.60,.36),(.69,.34),(.82,.46),(.89,.41),(.975,.62)],
    'rimstone': [(.025,.74),(.12,.55),(.24,.48),(.31,.28),(.42,.26),(.54,.28),
                 (.60,.45),(.72,.48),(.78,.56),(.92,.59),(.975,.73)],
}


def ledge(c, material, seed, shape, roof=False, moss=False):
    """An irregular shelf with a continuous crown and broken lower edge."""
    top=PROFILES[shape]
    if roof:
        # The long projecting roof lip is a different contour from a floor.
        coords=[(x,1-y) for x,y in top]
        outline=soften(points(c,[(.025,.022),(.975,.022)]+coords[::-1]),True)
        flaked_surface(c,outline,material,seed,underside=points(c,coords))
        return
    bottom=[(.975,.91),(.88,.955),(.75,.944),(.61,.970),(.43,.958),
            (.31,.978),(.18,.947),(.025,.925)]
    outline=soften(points(c,top+bottom),True)
    flaked_surface(c,outline,material,seed,crown=points(c,top))
    if moss:
        moss_on_crown(c,seed+218)
    if shape=='rimstone':
        mineral_runnels(c,outline,seed)


def moss_on_crown(c, seed):
    """Grow moss directly on the existing stone contour."""
    moss_texture(c,seed,extent=28)


def mineral_runnels(c, contour, seed):
    """Calcite grows down the stone face in irregular, attached runnels."""
    rng=Random(seed+993);w,h=c.size;mask=contour_mask(c,contour)
    d=Canvas(c.size,super_scale=c.s)
    for center in (.26,.37,.49,.67,.82):
        x=w*(center+rng.uniform(-.02,.02)); px=round(x*c.s)
        bounds=mask.crop((px,0,px+1,mask.height)).getbbox()
        if not bounds:continue
        y=bounds[1]/c.s+2; le=min(h-y-5,rng.uniform(h*.20,h*.46))
        if le<8:continue
        width=rng.uniform(8,24); dx=rng.uniform(-7,7)
        outline=curve([(x-width,y),(x-width*.45,y+le*.40),(x+dx-width*.17,y+le*.83),
                       (x+dx,y+le),(x+dx+width*.20,y+le*.78),(x+width*.65,y+le*.42),
                       (x+width,y)],closed=True)
        d.poly(outline,rng.choice(((171,176,150,170),(151,161,138,158),(193,190,157,168),(108,140,124,138))),None)
        d.line(curve([(x-width*.3,y+5),(x-width*.2,y+le*.34),(x+dx,y+le*.82)]), (224,223,191,170),1.2)
    clipped(c,d,mask)


def flowstone_mass(c, seed):
    """A stepped calcite crown continuous with a broad supporting base."""
    w,h=c.size
    top=[(.025,.73),(.09,.64),(.13,.55),(.17,.54),(.20,.43),
         (.26,.40),(.29,.30),(.34,.29),(.38,.16),(.43,.13),
         (.49,.14),(.53,.23),(.59,.25),(.63,.36),(.72,.38),
         (.77,.50),(.85,.51),(.90,.63),(.975,.73)]
    outline=soften(points(c,top+[(.975,.96),(.83,.97),(.54,.98),
                                  (.21,.967),(.025,.95)]),True)
    flaked_surface(c,outline,'limestone',seed,crown=points(c,top))
    mask=contour_mask(c,outline)
    mineral_runnels(c,outline,seed)
    d=Canvas(c.size,super_scale=c.s);rng=Random(seed+602)
    # Mineral lobes follow the actual rock crown down its frontal face.
    for i in range(34):
        x=w*(.09+i*.024)+rng.uniform(-6,6);px=round(x*c.s)
        bounds=mask.crop((px,0,px+1,mask.height)).getbbox()
        if bounds is None:continue
        y=bounds[1]/c.s+3
        length=min(h-y-15,rng.uniform(h*.20,h*.70))
        if length<10:continue
        width=rng.uniform(5,21);drift=rng.uniform(-12,12)
        pts=curve([(x-width,y),(x-width*.8,y+length*.34),
                   (x+drift-width*.45,y+length*.77),(x+drift,y+length),
                   (x+drift+width*.46,y+length*.79),
                   (x+width*.72,y+length*.39),(x+width,y)],closed=True)
        d.poly(pts,rng.choice(((166,179,148,140),(190,194,165,148),
                              (89,119,111,122),(202,201,166,136))),None)
        d.line(curve([(x-width*.35,y+3),(x-width*.23,y+length*.31),
                      (x+drift-width*.19,y+length*.72)]),
               (230,230,199,160),rng.uniform(.8,2.6))
    clipped(c,d,mask)


def eroded_niche(c,seed):
    """Clustered erosion pits in a rounded granite overhang."""
    ledge(c,'granite',seed,'shelter',roof=True)
    w,h=c.size;rng=Random(seed+21);d=Canvas(c.size,super_scale=c.s)
    mask=c.image.getchannel('A')
    for center in ((.28,.22),(.69,.31),(.80,.16)):
        for i in range(13):
            x=w*center[0]+rng.gauss(0,32);y=h*center[1]+rng.gauss(0,14)
            a=rng.uniform(5,18);b=a*rng.uniform(.44,.75)
            angle=rng.uniform(-30,30)
            d.oval((x,y),a,b,(140,129,108,95),None,angle=angle)
            d.oval((x-.9,y-1.2),a*.85,b*.77,(52,49,43,155),None,angle=angle)
            d.oval((x+1,y+1),a*.58,b*.43,(104,97,81,100),None,angle=angle)
    clipped(c,d,mask)


def cavern_spires(c,seed,material):
    """A grounded group of narrow and broad distant rock stacks."""
    rng=Random(seed);w,h=c.size
    top=[(.025,.89),(.11,.77),(.16,.56),(.21,.63),(.25,.28),(.28,.20),
         (.34,.44),(.40,.60),(.44,.55),(.49,.12),(.52,.075),(.57,.40),
         (.61,.69),(.68,.56),(.74,.35),(.79,.41),(.83,.67),(.91,.72),(.975,.89)]
    top=[(x,max(.045,min(.92,y+rng.uniform(-.025,.025)))) for x,y in top]
    contour=soften(points(c,top+[(.975,.975),(.025,.975)]),True)
    flaked_surface(c,contour,material,seed,crown=points(c,top))


def cascade(c,phase,wide=True,k=1):
    """A flat falling sheet. Fixed endpoints, moving water filaments. `k`
    sizes the filaments and the spray: a tall fall is drawn, not enlarged."""
    w,h=c.size;cx=w*.5;edge=w*(.31 if wide else .22)
    top=5;bottom=h-15
    ys=list(range(top,bottom+1,5))
    def center(y):return cx+sin(y*.025)*w*.025+(y/h)**3*w*.025
    def half(y):return edge*(.80+.24*(y/h)**2+.04*sin(y*.13+phase))
    left=[(center(y)-half(y),y) for y in ys]
    right=[(center(y)+half(y),y) for y in ys]
    c.poly(left+right[::-1],(37,113,120,152),None)
    for j,(frac,col) in enumerate(((-.77,(95,165,165,158)),(-.46,(164,216,207,183)),
                                 (-.09,(128,198,188,170)),(.27,(195,234,219,208)),
                                 (.63,(108,182,179,155)))):
        line=[(center(y)+half(y)*frac+sin(y*.044+j*2+phase)*1.2,y) for y in ys]
        c.line(line,col,max(1.1,edge*.22))
    # Bright, irregular filaments descend through the transparent sheet.
    rng=Random(881)
    for j in range(round(22*(1+k)/2) if wide else 11):
        frac=rng.uniform(-.89,.89);le=rng.uniform(h*.06,h*.27)
        t=(phase/tau+j*.381)%1;y=top+(bottom-top)*t
        end=min(bottom,y+le)
        if end-y<2:continue
        c.line([(center(y)+half(y)*frac,y),(center(end)+half(end)*frac+.7,end)],
               (211,239,226,round(95+110*sin(pi*t))),k*rng.uniform(.75,2.1))
    # A little spray and spreading foam at the existing receiving surface.
    for i in range(15 if wide else 7):
        t=(phase/tau+i*.618)%1
        x=cx+(-1 if i%2 else 1)*edge*(.32+.98*t)
        y=h-8-k*(5+5*(i%3))*sin(pi*t)
        c.oval((x,y),k*(1.4+2.5*t),k*(.6+1.2*(1-t)),(192,231,220,round(175*sin(pi*t))),None)
    c.line([(cx-edge*.90,h-8),(cx,h-7),(cx+edge*.91,h-8)],(181,228,216,175),1.6*k)


def spillway(c):
    """Seat the upper stream and the lower branch on separate rock shelves."""
    def shelf(x, y, width, height):
        def face(points, color):
            c.poly([(x+u*width, y+v*height) for u,v in points], color, None)

        face([(0,.08),(.14,0),(.52,.03),(.87,0),(1,.14),(.87,.64),
              (.59,.77),(.39,1),(.11,.72)], (52,77,72))
        face([(0,.08),(.27,.1),(.19,.55),(.11,.72)], (91,112,94))
        face([(.27,.1),(.35,.12),(.28,.67),(.21,.74)], (76,104,92))
        face([(.81,.15),(1,.14),(.87,.64),(.72,.65)], (65,96,85))
        face([(0,.08),(.14,0),(.52,.03),(.87,0),(1,.14),(.48,.17)],
             (123,148,111))
        for u,v,w in ((.02,.06,.18),(.11,.01,.14),(.78,.01,.11),(.87,.06,.09)):
            face([(u,v+.03),(u+w*.4,v-.05),(u+w,v),(u+w*.8,v+.08)],
                 (150,169,93))
    shelf(52, 19, 104, 93)
    shelf(21, 79, 69, 63)


def mountain_falls(c, phase):
    """Turn a stream over a rock lip and spread the falling sheets into foam."""
    clock = phase / tau
    rng = Random(357)
    c.poly([(112,9),(127,9),(119,14),(136,23),(78,23),(99,16)],
           (88,173,181), None)
    for i in range(5):
        t = (clock*2+i/5) % 1
        c.line([(115-18*t,10+11*t),(124-11*t,10+11*t)],
               (211,246,234,round(180*sin(pi*t))), 1)

    def sheet(x, y, end, drift, width, offset):
        def point(t, side):
            # A short arc at the lip leads into an accelerating fall.
            a = phase + offset - 10*t
            center = x + drift*(1-(1-t)**5) + t*sin(a)
            radius = width*(.57-.18*sin(pi*t)+.22*t**4)
            return (center+side*radius*(1+.07*sin(a*2+side)), y+(end-y)*(.16*t+.84*t*t))

        for left,right,tone in ((-1,1,(57,155,173,211)),(-.87,.68,(102,202,211,235)),
                                (-.74,-.35,(180,233,230,242)),(.14,.42,(143,224,226,238))):
            c.poly([point(i/32, left) for i in range(33)] +
                   [point(i/32, right) for i in reversed(range(33))], tone, None)
        for _ in range(round(width*1.5)):
            t = (clock*2+rng.random()) % 1
            side = rng.uniform(-1.06,1.06)
            length = rng.uniform(.045,.24)
            c.line([point(min(1,t+length*i/6),side) for i in range(7)],
                   (round(135+100*sin(pi*t)),239,238,235),rng.uniform(.6,2.1))
        for i in range(12):
            t = i/11
            c.oval((x+width*(t-.5),y+sin(phase+t*8)),width*.1,
                   1.7+.7*cos(phase+3*i),(216,249,239,235),None)

    def splash(x, y, width, *, pool=True):
        for i in range(3 if pool else 0):
            t = (clock+i/3) % 1
            r = width*(.52+.72*t)
            c.line([(x+r*cos(a*.14),y+1+r*.14*sin(a*.14)) for a in range(1,22)],
                   (182,239,236,round(200*sin(pi*t))),1.4)
        for i in range(34):
            t = (clock*3+rng.random()) % 1
            side = rng.uniform(-.65,.65)
            px = x+width*side*(.62+.85*t)
            py = y-rng.uniform(3,min(17,width*.32))*sin(pi*t)
            r = rng.uniform(.5,2.6)
            c.oval((px,py),r,r*.8,(218,252,246,round(193*sin(pi*t))),None)
        for i in range(21):
            t = i/20
            c.oval((x+(t-.5)*width,y-1.8+1.4*sin(phase*2+i*5)),width*.09,
                   2.3+1.3*cos(phase*2+i),(211,247,243,222),None)

    sheet(85,23,82,-15,15,2)
    sheet(127,23,171,12,6,4)
    sheet(106,22,173,4,32,0)
    sheet(64,83,171,-11,15,3)
    splash(67,82,27,pool=False)
    splash(53,171,34)
    splash(113,174,63)


GROUPS=(
    ('spillway',(208,200),spillway,'backdrop'),
    ('granite_open_vault',(980,650),partial(open_vault,material='granite',seed=8101),'backdrop'),
    ('granite_low_vault',(980,560),partial(open_vault,material='granite',seed=8102,low=True),'backdrop'),
    ('slate_open_vault',(980,650),partial(open_vault,material='slate',seed=8103),'backdrop'),
    ('granite_talus',(820,300),partial(ledge,material='granite',seed=8111,shape='talus',moss=True),'foreground'),
    ('granite_bench',(820,300),partial(ledge,material='granite',seed=8112,shape='bench',moss=True),'foreground'),
    ('slate_bench',(860,285),partial(ledge,material='slate',seed=8113,shape='slate',moss=True),'foreground'),
    ('slate_fractured_bench',(860,285),partial(ledge,material='slate',seed=8114,shape='slate_broken'),'foreground'),
    ('slate_projecting_roof',(860,320),partial(ledge,material='slate',seed=8121,shape='slate_broken',roof=True),'foreground'),
    ('granite_eroded_roof',(840,315),partial(eroded_niche,seed=8122),'foreground'),
    ('rimstone_terrace',(580,260),partial(ledge,material='limestone',seed=8131,shape='rimstone'),'backdrop'),
    ('rimstone_mass',(580,460),partial(flowstone_mass,seed=8137),'backdrop'),
    ('wet_rock_bank',(820,300),partial(ledge,material='wet',seed=8132,shape='talus',moss=True),'foreground'),
    ('distant_rock_spires',(720,470),partial(cavern_spires,seed=8141,material='deep'),'backdrop'),
)
PREFIX='fantasy_cave_'
ART={PREFIX+n:flat_art(size,painter,'stone') for n,size,painter,role in GROUPS}
ROLES={PREFIX+n:role for n,size,painter,role in GROUPS}
EFFECTS={
    PREFIX+'mountain_falls': ((208,200),mountain_falls,24,60),
    PREFIX+'water_cascade': ((96,240),partial(cascade,wide=True),12,90),
    PREFIX+'water_great_cascade': ((300,760),partial(cascade,wide=True,k=2.5),12,90),
    PREFIX+'water_ribbon': ((44,160),partial(cascade,wide=False),12,90),
}
TARGETS=targets(ART, near=[PREFIX+'rimstone_terrace'])
#: Samples per unit of the frame. Rooms draw the narrow falls up to 2.5 times
#: their frame, close to the walk. The great fall keeps its full size at Medium.
WATER_DENSITY={PREFIX+'water_ribbon': 3, PREFIX+'water_cascade': 2}
TARGETS.update({name:animated_target(name,size,painter,count,ms,top=True,trim=False,
                                     density=WATER_DENSITY.get(name,1),
                                     texels=1.75 if name.startswith(PREFIX+'water_') else None)
                for name,(size,painter,count,ms) in EFFECTS.items()})
ROLES.update({name:'backdrop' for name in EFFECTS})
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}
SCENE_ASSETS.update({name:{'size':size,'idle_frames':count,'frame_ms':ms}
                     for name,(size,painter,count,ms) in EFFECTS.items()})


def source_frame(target,row,index,density=1):
    if row!='idle': raise ValueError('Cave landforms have only an idle row')
    if target in EFFECTS:
        size,painter,count,_=EFFECTS[target]
        return painted_frame(size,painter,index,count,density),size
    if index!=0:raise ValueError('Static cave landforms have one frame')
    spec=ART[target]
    return spec.preview_frame(density),spec.size
