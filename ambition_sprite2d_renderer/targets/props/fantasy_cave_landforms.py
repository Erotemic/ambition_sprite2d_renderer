"""Large flat cave elevations and separate animated water curtains."""
from functools import partial
from math import pi, sin, cos, tau
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint, curve
from .fantasy_cave_layers import PALETTES, rock, soften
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
    # Unequal fractures terminate in the rock. Do not divide it into cells.
    for _ in range(max(7, int(w*h/15000))):
        x, y = rng.uniform(-.05, .95)*w, rng.uniform(-.05, .95)*h
        length = rng.uniform(36, min(205, w*.38))
        dip = rng.uniform(-.32, .35) if material in ('slate', 'wet') else rng.uniform(-.9, .65)
        rise = length*dip
        thick = rng.uniform(4, 25 if material == 'granite' else 12)
        a = [(x,y), (x+length*.22,y+rise*.25-thick*.22),
             (x+length*.47,y+rise*.44+thick*.12),
             (x+length*.79,y+rise*.82-thick*.18), (x+length,y+rise)]
        b = [(u,v+thick*sin(pi*i/(len(a)-1))**.7) for i,(u,v) in enumerate(a)]
        d.poly(a+b[::-1], tint(p[0], p[4], rng.uniform(.24,.48)), None)
        d.line(a[1:-1], tint(p[2], p[-1], .29), rng.uniform(.8,1.7))
        if rng.random() < .38:
            u,v = a[2]
            d.line([(u,v),(u-9,v+14),(u-13,v+25)], tint(p[0],p[4],.68), .9)
    # Local flecks and small broken patches add mineral grain at game scale.
    for _ in range(max(12, int(w*h/4400))):
        x,y = rng.uniform(8,w-8),rng.uniform(8,h-8)
        for j in range(rng.randrange(5,16)):
            u,v=x+rng.gauss(0,15),y+rng.gauss(0,10)
            a=rng.uniform(.6,3.2); b=rng.uniform(.35,1.2)
            col=tint(p[1],rng.choice((p[4],p[-1])),rng.uniform(.35,.72))
            d.oval((u,v),a,b,col,None,angle=rng.uniform(-48,48))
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
    """Grow moss in contiguous patches on the existing opaque crown."""
    rng=Random(seed); w,h=c.size; alpha=c.image.getchannel('A')
    d=Canvas(c.size,super_scale=c.s)
    for _ in range(max(5,w//98)):
        center=rng.uniform(w*.08,w*.92); spread=rng.uniform(14,65)
        for j in range(rng.randrange(25,48)):
            x=max(w*.03,min(w*.97,center+rng.gauss(0,spread*.40)))
            px=min(alpha.width-1,max(0,round(x*c.s)))
            bounds=alpha.crop((px,0,px+1,alpha.height)).getbbox()
            if bounds is None: continue
            y=bounds[1]/c.s+rng.uniform(2,15)
            a=rng.uniform(2.8,10); b=rng.uniform(1.8,4.5)
            col=rng.choice(('#566143','#63754a','#768450','#858957','#4b5d3d','#a0a06b'))
            d.oval((x,y),a,b,col,None)
            if j%4==0:
                d.line([(x-a*.4,y-.8),(x+a*.25,y-1.2)],'#a1a473',.9)
    clipped(c,d,alpha)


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
        d.poly(outline,rng.choice(('#9b9e83','#858f79','#b2b39a','#738979')),None)
        d.line(curve([(x-width*.3,y+5),(x-width*.2,y+le*.34),(x+dx,y+le*.82)]), '#c3c4a3',1.2)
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
    for i in range(22):
        x=w*(.11+i*.035)+rng.uniform(-6,6);px=round(x*c.s)
        bounds=mask.crop((px,0,px+1,mask.height)).getbbox()
        if bounds is None:continue
        y=bounds[1]/c.s+3
        length=min(h-y-15,rng.uniform(h*.18,h*.48))
        if length<10:continue
        width=rng.uniform(5,17);drift=rng.uniform(-12,12)
        pts=curve([(x-width,y),(x-width*.8,y+length*.34),
                   (x+drift-width*.45,y+length*.77),(x+drift,y+length),
                   (x+drift+width*.46,y+length*.79),
                   (x+width*.72,y+length*.39),(x+width,y)],closed=True)
        d.poly(pts,rng.choice(((145,159,137,117),(169,179,151,132),
                              (89,119,111,145),(181,186,153,110))),None)
        d.line(curve([(x-width*.35,y+3),(x-width*.23,y+length*.31),
                      (x+drift-width*.19,y+length*.72)]),
               (204,211,175,120),rng.uniform(.8,2.1))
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
            d.oval((x,y),a,b,'#8a8171',None,angle=angle)
            d.oval((x-1.1,y-1.4),a*.84,b*.79,'#4c4c43',None,angle=angle)
            d.oval((x+1,y+1),a*.56,b*.47,'#59564b',None,angle=angle)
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


def cascade(c,phase,wide=True):
    """A flat falling sheet. Fixed endpoints, moving water filaments."""
    w,h=c.size;cx=w*.5;edge=w*(.31 if wide else .22)
    top=5;bottom=h-15
    ys=list(range(top,bottom+1,5))
    def center(y):return cx+sin(y*.025)*w*.025+(y/h)**3*w*.025
    def half(y):return edge*(.80+.24*(y/h)**2+.04*sin(y*.13+phase))
    left=[(center(y)-half(y),y) for y in ys]
    right=[(center(y)+half(y),y) for y in ys]
    c.poly(left+right[::-1],(49,129,133,162),None)
    # The dark body and brighter sheet are transparent, not a solid cyan bar.
    for j,(frac,col) in enumerate(((-.63,(126,192,183,160)),(-.30,(163,213,198,192)),
                                 (.03,(105,174,172,150)),(.43,(190,229,213,205)),(.78,(113,183,180,140)))):
        line=[(center(y)+half(y)*frac+sin(y*.051+j*2+phase)*1.4,y) for y in ys]
        c.line(line,col,max(1.1,edge*.13))
    rng=Random(881)
    for j in range(13 if wide else 7):
        frac=rng.uniform(-.87,.87);le=rng.uniform(h*.08,h*.23)
        t=(phase/tau+j*.381)%1;y=top+(bottom-top)*t
        end=min(bottom,y+le)
        if end-y<2:continue
        c.line([(center(y)+half(y)*frac,y),(center(end)+half(end)*frac+.7,end)],
               (206,239,223,round(110+86*sin(pi*t))),rng.uniform(.8,2.0))
    for i in range(9 if wide else 5):
        t=(phase/tau+i*.618)%1
        x=cx+(-1 if i%2 else 1)*edge*(.42+.91*t)
        y=h-8-7*sin(pi*t)
        c.oval((x,y),1.7+2.7*t,.6+1.2*(1-t),(184,225,211,round(155*sin(pi*t))),None)
    c.line([(cx-edge*.83,h-8),(cx,h-7),(cx+edge*.86,h-8)],(164,221,209,150),1.4)


GROUPS=(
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
    PREFIX+'water_cascade': ((96,240),partial(cascade,wide=True),12,90),
    PREFIX+'water_ribbon': ((44,160),partial(cascade,wide=False),12,90),
}
TARGETS=targets(ART)
TARGETS.update({name:animated_target(name,size,painter,count,ms,top=True,trim=False)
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
