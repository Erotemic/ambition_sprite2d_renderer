"""Static frontal elevations for the near planes of the Math Dimension."""
from functools import partial

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask
from ._math_fracture_surface import chipped_contour, fracture_face, mix

# The dark surfaces do not have the light edges of walkable rock.
PALETTES = (
    ('#1c2b39', '#283e4a', '#324957', '#3c5961', '#4a626c'),
    ('#242a42', '#33364e', '#45435c', '#535069', '#666078'),
    ('#293540', '#394a51', '#4a595c', '#57686a', '#6b7778'),
)
PROFILES = {
    'fault_screen': ((0,0),(.67,0),(.79,.10),(.69,.25),(.90,.39),(.77,.52),
                     (.97,.67),(.81,.83),(1,1),(.05,1),(.10,.85),(0,.62),(.12,.41),(.03,.24)),
    'tunnel_screen': ((.05,0),(.83,0),(.91,.12),(.74,.28),(.96,.42),(.83,.56),
                      (1,.76),(.78,.89),(.89,1),(.06,1),(.13,.83),(0,.64),
                      (.09,.44),(.02,.18)),
    'crown': ((0,0),(1,0),(1,.24),(.91,.40),(.81,.32),(.74,.72),
              (.64,.46),(.55,.38),(.46,.60),(.39,.34),(.25,.91),
              (.16,.59),(.08,.68),(0,.42)),
    'mineral_bank': ((0,.87),(0,.68),(.13,.59),(.21,.66),(.34,.53),(.48,.63),
                     (.61,.50),(.73,.63),(.88,.56),(1,.76),(.94,.92),
                     (.75,.96),(.58,1),(.41,.91),(.24,.98),(.10,.93)),
    'affine_screen': ((0,.25),(.40,0),(.78,.08),(1,.51),(.69,1),(.28,.86)),
}


def rock_face(c, outline, variant, seed, amplitude=11):
    """Use a weathered silhouette with a solid opaque center."""
    colors = PALETTES[variant]
    contour = chipped_contour(outline,seed,amplitude=amplitude)
    fracture_face(c,contour,colors,seed,step=38)
    return contour

def prism(c, x, base, height, width, shear, palette):
    """Draw a mineral with a visible base and a frontal facet pattern."""
    tip = (x+shear,base-height)
    left = (x-width,base-height*.72)
    right = (x+width+shear*.72,base-height*.70)
    bottom_left = (x-width*.72,base)
    bottom_right = (x+width*.75,base)
    mid = (x+shear*.32,base-height*.64)
    c.poly([bottom_left,left,tip,right,bottom_right],palette[0],palette[3],1.6)
    c.poly([left,tip,mid,(x,base),bottom_left],palette[1],None)
    c.poly([tip,right,bottom_right,(x,base),mid],palette[2],None)
    c.line([tip,mid,(x,base)],palette[3],1.3)
    c.line([left,mid,right],palette[3],.85)


def formation(c, name, variant):
    w,h = c.size
    def p(u,v):
        return (16+u*(w-32),16+v*(h-32))
    if name == 'mineral_bank':
        # The crystal roots are inside the same rock face, not in the air.
        blue = ('#38515a','#4b7278','#293e53','#749499')
        purple = ('#494359','#6e567b','#35364e','#94799d')
        for i,(u,v,hh,ww,sh) in enumerate(((.15,.76,.33,.048,-.03),(.25,.73,.58,.068,-.025),
                (.38,.72,.40,.055,.02),(.56,.70,.61,.072,.06),(.68,.71,.40,.052,.05),
                (.79,.76,.50,.056,.08),(.90,.81,.28,.043,.025))):
            x,y=p(u,v)
            prism(c,x,y,hh*(h-32),ww*(w-32),sh*(w-32),blue if i%3 else purple)
    outline=[p(u,v) for u,v in PROFILES[name]]
    outline=rock_face(c,outline,variant,1919+variant)
    if name == 'affine_screen':
        # The interior lines follow the edge directions of one affine map.
        layer=Canvas(c.size,super_scale=c.s)
        for k in range(-5,10):
            x=k*w/6
            layer.line([(x,h*.98),(x+w*.47,h*.02)],mix(PALETTES[variant][1],PALETTES[variant][3],.52),1.1)
        for k in range(-3,9):
            y=k*h/6
            layer.line([(16,y),(w-16,y+h*.23)],mix(PALETTES[variant][0],PALETTES[variant][1],.38),1.1)
        clipped(c,layer,contour_mask(c,outline))


def cantor_screen(c):
    """Draw three generations of separated plates in a static affine pattern."""
    w,h=c.size
    def plate(x,y,width,height,skew,i):
        pts=[(x,y),(x+width,y+height*.14),(x+width+skew,y+height),
             (x+skew,y+height*.86)]
        rock_face(c,pts,1,i,amplitude=min(9,width*.12))
    # The large plate is opaque. The small plates preserve gaps in the view.
    plate(18,35,w*.46,h*.74,w*.08,220)
    for i in range(2):
        x=w*.56+i*w*.17
        plate(x,18+i*h*.22,w*.115,h*.48,w*.05,230+i)
    for i in range(4):
        plate(w*(.56+.102*i),h*.73,w*.061,h*.14,w*.025,250+i)


ART = {}
for name,size,variant in (
        ('fault_screen',(288,500),0),('tunnel_screen',(244,650),1),
        ('crown',(500,260),1),
        ('mineral_bank',(460,250),0),('affine_screen',(320,360),2)):
    ART['math_foreground_'+name] = flat_art(size,partial(formation,name=name,variant=variant))
ART['math_foreground_cantor_screen'] = flat_art((440,330),cantor_screen)
ROLES = {key:'backdrop' for key in ART}
TARGETS = targets(ART)

# These profiles have several large changes in width. Small edge fractures
# do not change the main profile. Each card is a frontal elevation.
MASS_PROFILES = {
    'pendant_root': ((.08,.03),(.36,.01),(.48,.07),(.72,.01),(.93,.08),
                     (.87,.22),(.98,.35),(.76,.42),(.72,.60),(.57,.66),
                     (.45,.94),(.37,.98),(.32,.75),(.19,.84),(.21,.58),
                     (.05,.45),(.13,.29),(.02,.19)),
    'folded_buttress': ((.04,.97),(.09,.76),(.21,.60),(.17,.45),(.33,.32),
                        (.36,.14),(.50,.04),(.60,.19),(.72,.11),(.82,.31),
                        (.70,.47),(.88,.53),(.79,.68),(.96,.80),(.92,.97),
                        (.70,.92),(.56,1),(.37,.94),(.21,.99)),
    'split_overhang': ((.01,.12),(.13,.02),(.37,.06),(.53,.01),(.74,.08),
                       (.98,.04),(.94,.35),(.77,.45),(.86,.64),(.69,.74),
                       (.65,.54),(.48,.63),(.38,.94),(.29,.82),(.32,.59),
                       (.12,.51),(.18,.35),(.03,.24)),
    # One solid arch silhouette with an open passage below the center.
    'fault_arch': ((.00,.99),(.01,.47),(.08,.22),(.24,.09),(.42,.03),
                   (.61,.07),(.78,.01),(.96,.15),(1,.39),(.96,.65),
                   (.99,.98),(.85,.94),(.79,.69),(.81,.50),(.72,.35),
                   (.59,.29),(.49,.36),(.36,.31),(.26,.43),(.24,.61),
                   (.15,.77),(.18,1)),
    'cantor_buttress': ((.02,.98),(.09,.72),(.21,.70),(.22,.53),(.31,.50),
                         (.34,.29),(.43,.29),(.46,.10),(.55,.02),(.65,.10),
                         (.64,.29),(.75,.30),(.77,.49),(.87,.51),(.90,.74),
                         (.99,.79),(.95,.98),(.73,.95),(.49,1),(.25,.96)),
}

MASS_COLORS = (
    ('#344b56','#56747d','#8ba1a3','#b4bda9'),
    ('#283947','#435765','#6b7f8c','#9ba5ab'),
    ('#202b37','#304450','#4b626a','#71868a'),
    ('#242b3c','#3b435a','#5c687d','#8b94a6'),
    ('#3b384a','#61546a','#8b7994','#bbabb6'),
    ('#42394e','#796781','#9d8ca3','#c1afbd'),
    ('#334e48','#577a70','#8ba896','#bec3a0'),
)


def large_mass(c, name, variant):
    w,h=c.size
    def p(u,v):
        return (24+u*(w-48),24+v*(h-48))
    colors=MASS_COLORS[variant]
    outline=chipped_contour([p(u,v) for u,v in MASS_PROFILES[name]],
                            2100+variant,amplitude=14)
    fracture_face(c,outline,colors,2100+variant,step=47)
    # Thick strata follow a common folded curve. The rock edge clips each
    # band. This makes a large scale feature in addition to the small facets.
    layer=Canvas(c.size,super_scale=c.s)
    for i,v in enumerate((.18,.40,.66,.88)):
        knots=[(-.12,v+.09),(.09,v-.03),(.29,v-.08),(.46,v+.04),
               (.66,v+.10),(.81,v-.02),(1.12,v-.13)]
        points=[p(u,y) for u,y in knots]
        width=(.026+.013*(i%2))*(h-48)
        layer.poly(points+[(x,y+width*(.78+.11*(j%3)))
                         for j,(x,y) in reversed(list(enumerate(points)))],
                   mix(colors[0],colors[1],.71),None)
        layer.line(points,mix(colors[1],colors[2],.36),2.1)
        for j in (1,3,5):
            layer.line(points[j:j+2],mix(colors[2],colors[3],.12),1.25)
    # Faults cross the folded bands in two different directions.
    for k,points in enumerate((((.12,-.10),(.39,.23),(.32,.47),(.64,.81),(.66,1.13)),
                                ((.79,-.08),(.63,.27),(.75,.54),(.48,.78),(.36,1.1)))):
        pts=[p(u,v) for u,v in points]
        layer.line(pts,mix(colors[0],colors[1],.20),3.2)
        layer.line([(x+3,y) for x,y in pts],mix(colors[1],colors[2],.54),1.25)
    clipped(c,layer,contour_mask(c,outline))


for name,size,variant in (
        ('pendant_root',(340,400),0),
        ('folded_buttress',(460,660),1),
        ('split_overhang',(580,500),2),
        ('fault_arch',(900,680),3),
        ('cantor_buttress',(360,620),4)):
    ART['math_foreground_'+name]=flat_art(size,partial(large_mass,name=name,variant=variant))
for name,variant in (('pendant_root_mauve',5),('pendant_root_jade',6)):
    ART['math_foreground_'+name]=flat_art((340,400),partial(large_mass,name='pendant_root',variant=variant))
ROLES={key:'backdrop' for key in ART}
TARGETS=targets(ART)
