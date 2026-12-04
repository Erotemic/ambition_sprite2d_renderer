"""Floor-scale mineral specimens with different crystal habits."""
from functools import partial
from dataclasses import dataclass
from random import Random

from ...authoring.common_draw import Canvas, mix_color
from ...authoring.rig import rotate_point
from ...core.draw import rgba
from ..characters.mother_lode import crystal as blade_crystal
from ._incidental_prop_art import PropArt, targets


@dataclass(frozen=True)
class Grain:
    x: float
    y: float
    w: float
    h: float
    angle: float = 0
    shade: float = 0


def mix(a,b,t):
    return mix_color(rgba(a) if isinstance(a,str) else a,
                     rgba(b) if isinstance(b,str) else b,t)


def prism(c, g, hue, seed, *, habit='point', bands=False):
    """A prismatic grain with planar facets and a mineral-specific termination."""
    w,h=g.w,g.h
    def q(x,y):
        u,v=rotate_point((x*w,y*h),g.angle)
        return (g.x+u,g.y+v)
    ink=mix(hue,'#252b3b',.77)
    main=mix(hue,'#22243b',.12+g.shade)
    light=mix(hue,'#fdf4e4',.56)
    dark=mix(hue,'#232943',.42+g.shade*.5)
    if habit=='point':
        # Hexagonal prism: long faces, asymmetric pyramidal termination.
        silhouette=[(-.49,0),(-.52,-.76),(-.08,-1),(.43,-.82),(.5,-.10),(.27,0)]
        facets=[([(-.49,0),(-.52,-.76),(-.17,-.81),(-.13,0)],light),
                ([(-.13,0),(-.17,-.81),(.17,-.87),(.27,0)],main),
                ([(.27,0),(.17,-.87),(.43,-.82),(.5,-.10)],dark),
                ([(-.52,-.76),(-.08,-1),(-.17,-.81)],mix(light,'#ffffff',.46)),
                ([(-.17,-.81),(-.08,-1),(.17,-.87)],light),
                ([(.17,-.87),(-.08,-1),(.43,-.82)],mix(main,'#f3e8ff',.25))]
        seams=[(-.17,-.81),(-.13,-.04)]
        c.poly([q(*p) for p in silhouette],main,ink,1.3)
        for pts,color in facets:c.poly([q(*p) for p in pts],color,None)
        c.line([q(-.50,-.76),q(-.08,-.98),q(.16,-.87)],light,.9)
        c.line([q(*p) for p in seams],mix(light,'#ffffff',.3),.8)
        c.line([q(*p) for p in silhouette],ink,.86,closed=True)
        # Growth striations in the interior of a long face, no noise on the edge.
        rng=Random(seed)
        for _ in range(4):
            x=rng.uniform(-.10,.12);y=rng.uniform(-.69,-.20)
            c.line([q(x,y),q(x+.018,y+.14)],mix(main,light,.53),.55)
        c.line([q(-.12,-.25),q(.12,-.39),q(.23,-.33)],mix(main,light,.36),.65)
    else:
        # Fluorite cubes and calcite rhombohedra use flat cleaved faces.
        if habit=='cube':
            a,b,d,e,f,k=(-.50,-.72),(.08,-1),(.53,-.72),(.53,-.07),(-.50,-.07),(.10,-.49)
        else:
            a,b,d,e,f,k=(-.48,-.67),(.26,-1),(.52,-.73),(.31,-.04),(-.64,-.04),(-.07,-.46)
        c.poly([q(*p) for p in (a,b,d,e,(k[0],0),f)],main,ink,1.4)
        c.poly([q(*p) for p in (a,b,d,k)],light,None)
        c.poly([q(*p) for p in (a,k,(k[0],0),f)],main,None)
        c.poly([q(*p) for p in (k,d,e,(k[0],0))],dark,None)
        def lerp(a,b,t):return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
        if bands:
            for t0,t1,col in ((.27,.48,'#8c79b5'),(.56,.66,'#d2ead4'),(.72,.86,'#6d9daf')):
                l0,l1=lerp(a,f,t0),lerp(a,f,t1)
                m0,m1=lerp(k,(k[0],0),t0),lerp(k,(k[0],0),t1)
                r0,r1=lerp(d,e,t0),lerp(d,e,t1)
                c.poly([q(*p) for p in (l0,m0,m1,l1)],mix(main,col,.65),None)
                c.poly([q(*p) for p in (m0,r0,r1,m1)],mix(dark,col,.48),None)
        else:
            for t in (.35,.65):
                c.line([q(*lerp(a,f,t)),q(*lerp(k,(k[0],0),t)),q(*lerp(d,e,t))],mix(main,light,.34),.8)
        c.line([q(*p) for p in (a,b,d,k,a)],mix(light,'#ffffff',.32),.9)
        c.line([q(*k),q(k[0],-.025)],mix(main,light,.38),.85)


def matrix(size, tone, seed):
    c=Canvas(size);w,h=size; y=h-5
    rng=Random(seed)
    # The matrix is a single physical lump, not a ground shadow.
    knots=[(w*.12,y),(w*.10,y-6),(w*.23,y-12),(w*.39,y-10),
           (w*.50,y-16),(w*.65,y-10),(w*.82,y-12),(w*.91,y-5),(w*.87,y)]
    c.poly(knots,tone,'#3c3940',1.2)
    for i in range(1,7):
        a,b=knots[i],knots[i+1]
        c.poly([a,b,(a[0]+(b[0]-a[0])*.6,y-2)],mix(tone,'#e6cfb3',rng.uniform(.07,.30)),None)
    c.line([(w*.15,y-3),(w*.34,y-1),(w*.52,y-3),(w*.69,y-1),(w*.83,y-3)],mix(tone,'#302b38',.35),1)
    for j in range(10):
        x=rng.uniform(w*.22,w*.78);yy=rng.uniform(y-5,y-2)
        c.line([(x,yy),(x+rng.uniform(1.5,4.0),yy-.6)],mix(tone,'#ded2c2',.32),.65)
    return c.finish()


def cluster(size, grains, hue, rock, habit, seed):
    layers=[matrix(size,rock,seed)]
    for i,g in enumerate(grains):
        c=Canvas(size)
        if habit=='blade':
            # Use the existing Mother Lode crystal seam painter for the
            # fantasy mineral, rather than duplicating its faceted blades.
            dx,dy=rotate_point((0,-g.h),g.angle)
            color=tuple(mix(hue,'#bdc9fa',g.shade)[:3])
            blade_crystal(c,(g.x,g.y),(g.x+dx,g.y+dy),g.w/2,color,light=.7)
        else:
            prism(c,g,hue,seed+i,habit=habit,bands=habit=='cube')
        layers.append(c.finish())
    w,h=size
    for i,(x,r) in enumerate(((w*.19,7),(w*.41,9),(w*.77,7))):
        c=Canvas(size);y=h-5
        pts=[(x-r,y-1),(x-r*.76,y-r*.71),(x-r*.12,y-r*.89),
             (x+r*.75,y-r*.53),(x+r,y-1),(x+r*.55,y+.6)]
        c.poly(pts,rock,'#3e3b42',.95)
        c.poly([pts[1],pts[2],pts[3],(x+.2*r,y-r*.3)],mix(rock,'#e1ccb0',.27),None)
        c.poly([pts[3],pts[4],pts[5],(x+.2*r,y-r*.3)],mix(rock,'#262b38',.27),None)
        layers.append(c.finish())
    return tuple(layers)


G=Grain
SPECS={
 'incidental_quartz_cluster': ((106,96), (G(35,84,21,55,-29,.10),G(56,85,27,76,10),G(75,86,22,48,31,.14),G(23,87,15,31,-24,.10),G(57,89,15,35,-9)), '#d5ddd7','#79695c','point'),
 'incidental_amethyst_cluster': ((112,89), (G(36,77,24,53,-26,.13),G(54,78,26,67,8),G(77,78,24,54,28,.02),G(22,80,18,29,-24,.13),G(57,84,22,43,-18),G(83,83,18,34,22)), '#a379ce','#584c63','point'),
 'incidental_fluorite_cluster': ((103,80), (G(36,59,33,38,-19,.13),G(57,62,42,53,5),G(76,70,33,35,15,.10),G(26,74,28,30,-9),G(54,74,25,27,-22)), '#6bbba9','#5c6970','cube'),
 'incidental_calcite_cluster': ((99,76), (G(49,65,33,53,8),G(30,69,27,38,-20,.13),G(69,70,32,40,25,.06),G(46,71,22,27,-6)), '#d8ac65','#8b7660','rhomb'),
 'incidental_cave_crystals': ((115,123), (G(34,110,19,73,-20,.12),G(57,113,28,104,12),G(76,111,24,69,30,.13),G(24,116,15,36,-19),G(57,115,19,48,-26,.20),G(88,114,14,38,25)), '#639de4','#424d66','blade'),
}
ART={name:PropArt(size,partial(cluster,size,grains,hue,rock,habit,310+i),'crystal',True)
     for i,(name,(size,grains,hue,rock,habit)) in enumerate(SPECS.items())}
TARGETS=targets(ART)
