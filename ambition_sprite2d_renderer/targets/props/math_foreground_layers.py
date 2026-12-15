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
