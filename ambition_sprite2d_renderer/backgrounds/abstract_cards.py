"""Dimension-neutral abstract and surreal backdrop presets.

Void presets are strictly monochrome. No gate, destination address, actor,
collectible, or gameplay geometry is depicted.
"""
from __future__ import annotations

from ._scenery_canvas import SceneryCanvas
from .abstract_landscape import (
    Material, finish, geodesic_sky, fold_sky, triangulated_ridge, gasket,
    broken_slab, arcade_fragment, folded_sheet, mobius_band, braided_ribbons,
)

STONE=Material((161,166,181),(209,212,218),(111,122,153),(109,116,145),(176,153,139))
PALE=Material((180,180,196),(225,220,224),(128,133,161),(132,133,160),(176,153,180))
TEAL=Material((111,157,169),(180,213,207),(71,104,130),(87,123,145),(155,176,179))
LILAC=Material((155,132,179),(207,184,211),(102,100,152),(119,108,153),(187,169,190))
ROSE=Material((182,128,158),(232,175,183),(122,89,144),(143,99,144),(220,166,154))
OCHRE=Material((190,157,112),(229,198,147),(131,112,122),(143,121,115),(209,178,143))
VOID_FAR=Material((29,29,29),(85,85,85),(13,13,13),(52,52,52),(42,42,42))
VOID_NEAR=Material((11,11,11),(100,100,100),(4,4,4),(57,57,57),(34,34,34))
VOID_FOLD=Material((39,39,39),(105,105,105),(12,12,12),(64,64,64),(54,54,54))


def abstract_hyperbolic_field(art):
    return geodesic_sky(art,[(0,(87,116,153)),(.32,(151,179,199)),
                             (.62,(216,220,216)),(1,(153,175,183))],
                         (123,145,173),boundary=.69,levels=4)


def abstract_chromatic_field(art):
    return fold_sky(art,[(0,(83,103,160)),(.36,(155,166,203)),
                         (.60,(231,204,209)),(1,(147,153,184))],
                     ((215,164,201),(146,206,211),(239,213,165)),folds=5)


def abstract_monochrome_field(art):
    return fold_sky(art,[(0,(7,7,7)),(.34,(22,22,22)),(.57,(42,42,42)),
                         (1,(7,7,7))],((55,55,55),(79,79,79),(29,29,29)),
                     folds=6,amplitude=.083)


def abstract_tessellated_ridges(art):
    c=SceneryCanvas(art)
    triangulated_ridge(c,art.rand('triangulated horizon'),STONE,columns=12,
                       baseline=.64,relief=.245,rows=4)
    return finish(art,c,'tessellated ridges')


def abstract_recursive_islands(art):
    c=SceneryCanvas(art)
    for x,y,size,angle,p,depth in [(.14,.46,.17,-20,PALE,2),(.34,.61,.23,19,TEAL,3),
                                   (.56,.44,.29,-7,STONE,3),(.83,.60,.19,157,LILAC,2)]:
        gasket(c,x,y,size,angle,p,depth=depth)
    return finish(art,c,'recursive islands')


def _fragments(art,p):
    c=SceneryCanvas(art);rng=art.rand('floating stone sections')
    for x,y,size,angle,depth,bays in [(.16,.45,.20,-19,.34,2),(.40,.57,.28,12,.33,3),
                                      (.68,.38,.24,161,.37,2),(.85,.63,.17,-28,.40,2)]:
        if angle>90:
            arcade_fragment(c,rng,x,y,size,angle,p,bays=bays,broken=(1,))
        else:
            broken_slab(c,rng,x,y,size,angle,p,depth=depth)
    # Small chips remain attached to the visual clusters, not a starfield.
    for x,y,size,angle in [(.28,.48,.04,27),(.47,.69,.055,-32),(.76,.32,.036,51),(.90,.73,.044,20)]:
        broken_slab(c,rng,x,y,size,angle,p,depth=.62,joints=2)
    return finish(art,c,'floating masonry')


def abstract_suspended_masonry(art):return _fragments(art,PALE)


def abstract_void_fragments(art):return _fragments(art,VOID_FAR)


def abstract_folded_land(art):
    c=SceneryCanvas(art)
    for points,width,p,phase in [([(.05,.61),(.18,.48),(.31,.57),(.43,.42),(.57,.55),(.68,.45),(.82,.52),(.95,.40)],.115,LILAC,0),
                                 ([(.06,.74),(.22,.58),(.39,.68),(.52,.56),(.67,.72),(.83,.57),(.94,.65)],.14,TEAL,1)]:
        folded_sheet(c,points,width,p,phase=phase)
    return finish(art,c,'folded land')


def abstract_mobius_bands(art):
    c=SceneryCanvas(art)
    mobius_band(c,.22,.61,.077,.025,LILAC,tilt=64,turn=-35,azimuth=15)
    mobius_band(c,.51,.49,.151,.065,TEAL,tilt=43,turn=-25,azimuth=65)
    mobius_band(c,.80,.40,.062,.023,OCHRE,tilt=54,turn=38,azimuth=32)
    return finish(art,c,'one-sided bands')


def abstract_recursive_screens(art):
    c=SceneryCanvas(art)
    for x,y,size,angle,p,depth in [(.25,.54,.29,12,TEAL,3),(.73,.51,.31,173,LILAC,3)]:
        gasket(c,x,y,size,angle,p,depth=depth)
    return finish(art,c,'open recursive screens')


def _arcades(art,p):
    c=SceneryCanvas(art);rng=art.rand('rotated arcade groups')
    for x,y,size,angle,bays,broken in [(.22,.52,.21,-33,3,(2,)),(.49,.55,.28,9,3,()),
                                      (.77,.46,.22,157,3,(0,))]:
        arcade_fragment(c,rng,x,y,size,angle,p,bays=bays,broken=broken)
    broken_slab(c,rng,.33,.37,.09,48,p,depth=.27,joints=3)
    broken_slab(c,rng,.70,.66,.08,-40,p,depth=.30,joints=3)
    return finish(art,c,'rotated masonry')


def abstract_rotated_arcades(art):return _arcades(art,STONE)


def abstract_void_arcades(art):return _arcades(art,VOID_NEAR)


def abstract_interwoven_ribbons(art):
    c=SceneryCanvas(art)
    braided_ribbons(c,(TEAL,ROSE,OCHRE),y=.52,amplitude=.115,width=.056,cycles=1.18)
    return finish(art,c,'interwoven ribbons')


def abstract_void_folds(art):
    c=SceneryCanvas(art)
    for points,w,p,phase in [([(.07,.32),(.25,.48),(.40,.37),(.58,.50),(.74,.34),(.93,.45)],.10,VOID_FOLD,0),
                             ([(.06,.72),(.24,.59),(.38,.69),(.55,.55),(.76,.72),(.94,.56)],.12,VOID_NEAR,1)]:
        folded_sheet(c,points,w,p,phase=phase)
    return finish(art,c,'monochrome folded planes')
