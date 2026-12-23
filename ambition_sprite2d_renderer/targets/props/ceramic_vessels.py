"""Small ceramic props with material-matched fracture pieces.

The intact frame and debris frames share one logical canvas. The game
controls the movement, collision, dust and sound of the debris. The level
specifies the size of the prop. The recommended sizes are half the frame.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from functools import partial
from random import Random

from ...core.draw import rgba
from ...core.curves import bezier_path, catmull_rom
from ..characters import _art_cast_kit as K
from ...authoring.fracture_art import partitioned_recipe
from . import history_southeast_asia_props as history

INK = rgba('#432f2a')


@dataclass(frozen=True)
class Vessel:
    size: tuple[int, int]
    # (height down the body, radius / half of the maximum body width).
    profile: tuple[tuple[float, float], ...]
    colors: tuple[str, str, str]
    motif: str = 'rings'
    handle: str = 'none'
    glaze: str | None = None
    accent: str = '#88563f'
    lid: bool = False

    @property
    def edge(self):
        return self.colors[1]


def _radius(profile, t):
    for i, ((a, r), (b, q)) in enumerate(zip(profile, profile[1:])):
        if t <= b:
            u = max(0., (t-a)/(b-a))
            value = catmull_rom(profile[max(0,i-1)][1], r, q,
                                profile[min(len(profile)-1,i+2)][1], u)
            return max(min(r,q), min(max(r,q),value))
    return profile[-1][1]


def draw_vessel(spec: Vessel):
    """Draw a symmetrical body, ceramic rim, optional handles and decoration."""
    w, h = spec.size
    f = K.Frame(spec.size)
    cx = w / 2
    top, foot = (11. if spec.lid or spec.profile[0][1] > .8 else 8.), h - 4.
    H = foot - top
    R = (w - (24 if spec.handle != 'none' else 10)) / 2
    base, light, shade = map(rgba, spec.colors)
    accent = rgba(spec.accent)
    def xy(t, u):
        return cx + R * _radius(spec.profile, t) * u, top + H*t
    def region(t0, t1, lo, hi, color):
        # Sample the same profile for paint and outline.
        ts = sorted({t0, t1, *(t for t, _ in spec.profile if t0 < t < t1),
                     *(t0+(t1-t0)*i/24 for i in range(1,24))})
        f.poly([xy(t, lo(t) if callable(lo) else lo) for t in ts] +
               [xy(t, hi(t) if callable(hi) else hi) for t in reversed(ts)],
               color, body=False)
    def band(t, color, width=1.):
        # Shallow arc follows the visible face of the vessel.
        f.ink([(xy(t, u)[0], xy(t, u)[1] + (1-u*u)*H*.016)
               for u in (-.96,-.72,-.4,0,.4,.72,.96)], width, color)
    if spec.handle != 'none':
        sides = (-1,1) if spec.handle == 'double' else (1,)
        for side in sides:
            a, b = (.12, .39) if spec.handle == 'double' else (.15,.62)
            # Round ceramic loops leave actual transparent holes.
            outer = cx+side*(R+4)
            pts = bezier_path([xy(a,side*.88),
                (cx+side*R*.84,top+H*(a-.03)), (outer,top+H*(a-.025)),
                (outer,top+H*((a+b)*.5)),
                (outer,top+H*(b-.035)),
                (cx+side*R*.85,top+H*(b+.035)), xy(b,side*.87)], samples=12)
            f.limb(pts, max(5., R*.18), shade)
            f.ink([(x-side*1.1,y-.8) for x,y in pts], 1.4, light)
    ts = sorted({*(t for t,_ in spec.profile), *(i/80 for i in range(81))})
    side = [xy(t,1) for t in ts]
    f.poly(side + [xy(t,-1) for t in reversed(ts)],base)
    if spec.glaze:
        glazed = rgba(spec.glaze)
        region(0.,.79,-1.,1.,glazed)
        for u, length in ((-.66,.055),(-.22,.085),(.38,.04),(.74,.07)):
            f.poly([xy(.77,u-.065),xy(.77,u+.065),xy(.79+length,u+.025),
                    xy(.79+length,u-.035)],glazed,body=False)
        shade = K.shade(glazed,.70)
        light = K.shade(glazed,1.27)
    # Broad coherent cel shading. Do not paint a ground shadow.
    region(.045,.98,lambda t:.43+.09*math.sin(math.pi*t),.99,shade)
    region(.18,.69,-.77,lambda t:-.53+.06*math.sin(math.pi*t),light)
    # The lower foot remains raw clay on a partly glazed vessel.
    if spec.glaze:
        region(.87,.98,.55,.99,rgba(spec.colors[2]))
    if spec.motif == 'rings':
        for t in (.19,.23,.78,.92):
            band(t,accent,1.05)
    elif spec.motif == 'key':
        for t in (.39,.56,.81): band(t,accent,1.5)
        for j in range(7):
            u=-.87+j*.25
            pts=[xy(.42,u),xy(.51,u),xy(.51,u+.16),xy(.45,u+.16)]
            f.ink(pts,1.25,accent)
    elif spec.motif == 'waves':
        for t in (.27,.34,.75): band(t,accent,1.25)
        for j in range(6):
            u=-.76+j*.3
            pts=[xy(.49+.075*math.sin(k*math.pi/6),u-.12+.24*k/6) for k in range(7)]
            f.ink(pts,1.3,accent)
            px,py=xy(.61,u); f.dot(px,py,1.2,accent)
    elif spec.motif == 'floral':
        for t in (.16,.22,.82,.9): band(t,accent,1.1)
        for j,u in enumerate((-.57,0.,.57)):
            x,y=xy(.51+(.04 if j!=1 else 0),u)
            r=min(5.,R*.17)
            f.ink([(x-r,y+14),(x,y+5),(x,y)],1.2,accent)
            for k in range(5):
                a=k*math.tau/5
                f.ellipse(x+math.cos(a)*r*.8,y+math.sin(a)*r*.8,r*.48,r*.38,accent,body=False)
            f.dot(x,y,1.4,base)
            f.ink([(x,y+7),(x+r,y+4)],1.3,accent)
    elif spec.motif == 'incised':
        for t in (.37,.44,.68): band(t,accent,.95)
        for j in range(9):
            u=-.87+j*.21
            f.ink([xy(.39,u),xy(.43,u+.10)],1.1,accent)
    elif spec.motif == 'glaze':
        band(.12,K.shade(light,.83),1.2)
        band(.89,rgba(spec.colors[2]),1.1)
    # Sparse clay speckling is confined to the visible body.
    if spec.motif in ('rings','incised','key'):
        rng=Random(w*100+h)
        for _ in range(max(8,int(w*h/290))):
            t=rng.uniform(.27,.78);u=rng.uniform(-.87,.87)
            x,y=xy(t,u)
            f.dot(x,y,rng.uniform(.45,.8),K.alpha(shade,.60))
    # The foot is part of the vessel, not a contact shadow.
    r=R*spec.profile[-1][1]
    f.ink([(cx-r*.84,foot-2),(cx+r*.84,foot-2)],1.0,rgba(spec.colors[2]))
    rim=R*spec.profile[0][1]
    rim_fill=rgba(spec.glaze) if spec.glaze else base
    ry=max(2.,min(4.5,rim*.19))
    if spec.handle == 'single':
        # Extend the lip opposite the handle to form a pouring spout.
        f.poly([(cx-rim-8,top-2),(cx-rim+1,top-3),
                (cx-rim+3,top+5),(cx-rim-3,top+4)],rim_fill)
    f.ellipse(cx,top,rim+1.,ry+1.,rim_fill)
    f.ellipse(cx,top-.2,max(1.,rim-2.1),max(1.,ry-1.25),K.shade(rim_fill,.43),body=False)
    if spec.handle == 'single':
        f.poly([(cx-rim-5,top-1.1),(cx-rim+3,top-1.5),
                (cx-rim+3,top+1.3)],K.shade(rim_fill,.43),body=False)
    f.ink([(cx-rim*.85,top-.7),(cx-rim*.48,top-ry*.82),(cx,top-ry*.96)],1.25,light)
    if spec.lid:
        f.ellipse(cx,top-1,rim+2.,ry+1.1,rim_fill)
        f.ink([(cx-rim,top+1.3),(cx,top+ry),(cx+rim,top+1.3)],1.2,shade)
        f.ellipse(cx,top-4,4,2.5,light)
    return f.finish(outline=INK,width=1.25)


# Body profiles are deliberately different; use the same painter for the
# rim, handles, bands, glaze, and shading.
VESSELS = {
    'ceramic_terracotta_pot': Vessel((64,68),((0,.55),(.08,.53),(.15,.45),(.26,.63),(.40,.89),(.57,1.),(.73,.94),(.88,.73),(1,.48)),
        ('#ba734a','#db9b6b','#86503b'), 'rings', accent='#925639'),
    'ceramic_storage_urn': Vessel((91,116),((0,.45),(.05,.47),(.12,.38),(.22,.57),(.33,.87),(.47,1.),(.62,.97),(.8,.78),(.95,.57),(1,.56)),
        ('#a77f5e','#d5ac7e','#75533d'), 'incised', accent='#77533d'),
    'ceramic_footed_amphora': Vessel((79,113),((0,.38),(.06,.39),(.10,.28),(.24,.29),(.35,.72),(.48,1.),(.63,.89),(.8,.55),(.91,.31),(.96,.31),(1,.42)),
        ('#c48050','#e9ae73','#955336'), 'key', 'double', accent='#543d31'),
    'ceramic_water_pitcher': Vessel((84,86),((0,.59),(.06,.60),(.16,.43),(.26,.48),(.40,.78),(.56,1.),(.73,.94),(.89,.68),(1,.56)),
        ('#ccb28d','#ecce9e','#8a7057'), 'waves', 'single', accent='#637c79'),
    'ceramic_wide_bowl': Vessel((94,54),((0,1.),(.08,.98),(.18,.91),(.39,.81),(.64,.62),(.82,.42),(.92,.43),(1,.48)),
        ('#b5724a','#e7ab74','#8f573c'), 'rings', accent='#784d3d'),
    'ceramic_sake_flask': Vessel((54,78),((0,.34),(.07,.36),(.13,.28),(.30,.27),(.43,.51),(.57,.83),(.69,1.),(.85,.87),(1,.55)),
        ('#c7ae82','#e8dbc0','#85735b'), 'glaze', glaze='#506f75', accent='#465a60'),
    'ceramic_porcelain_vase': Vessel((68,98),((0,.45),(.055,.46),(.12,.35),(.26,.29),(.35,.48),(.49,.84),(.62,1.),(.74,.91),(.87,.62),(1,.43)),
        ('#e9e3d2','#fff6e6','#b4bbc1'), 'floral', accent='#385b91'),
    'ceramic_lidded_crock': Vessel((86,84),((0,.72),(.07,.74),(.15,.69),(.25,.86),(.43,1.),(.69,.97),(.86,.83),(1,.69)),
        ('#b49b79','#dfbb8a','#79634d'), 'glaze', glaze='#806749', lid=True),
}


def red_slip():
    # Reuse the single-vessel painter from the Austronesian pot group.
    size=(65,69)
    f=K.Frame(size)
    history._pot(f,size[0]/2,size[1]-3.,29.,12.,True)
    return f.finish(outline=INK,width=1.25)


def stoneware():
    # Reuse the storage jar in the Srivijaya trade-goods composition.
    size=(78,93)
    f=K.Frame(size)
    history._jar(f,size[0]/2,size[1]-3.,32.,81.)
    return f.finish(outline=INK,width=1.25)


SOURCES={name:(spec.size,partial(draw_vessel,spec),spec.edge)
         for name,spec in VESSELS.items()}
SOURCES.update({
    'ceramic_red_slip_pot': ((65,69),red_slip,'#dc9b73'),
    'ceramic_green_stoneware_jar': ((78,93),stoneware,'#d4bfa0'),
})
# Fragment counts follow vessel size and shape, not a runtime budget.
FRAGMENT_COUNTS = {
    'ceramic_terracotta_pot': 8, 'ceramic_storage_urn': 12,
    'ceramic_footed_amphora': 12, 'ceramic_water_pitcher': 10,
    'ceramic_wide_bowl': 8, 'ceramic_sake_flask': 8,
    'ceramic_porcelain_vase': 10, 'ceramic_lidded_crock': 10,
    'ceramic_red_slip_pot': 8, 'ceramic_green_stoneware_jar': 10,
}
#: Rooms place these pots at about half their frame size. The publisher must
#: know this, so that a reduced tier keeps the samples of the camera.
SAMPLES = 2.0
TARGETS={name:{**partitioned_recipe(name,size,paint,edge,seed=701+i,
                                    count=FRAGMENT_COUNTS[name]), 'texels_per_unit': SAMPLES}
         for i,(name,(size,paint,edge)) in enumerate(SOURCES.items())}


# Preview intact existing gameplay props, using the same fracture source art.
SCENE_ASSETS = {name: {'size': size} for name, (size, _, _) in SOURCES.items()}


def source_frame(target, row, index, density=1):
    from PIL import Image
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Ceramic preview supports the intact idle frame')
    size, paint, _ = SOURCES[target]
    image = paint()
    if density != 1:
        image = image.resize(tuple(n*density for n in size), Image.Resampling.LANCZOS)
    return image, size
