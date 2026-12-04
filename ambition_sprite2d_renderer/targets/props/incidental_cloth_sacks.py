"""Weighted cloth forms, rolled mouths, gathers and stitched seams."""
from dataclasses import dataclass
from functools import partial
from random import Random
from math import sin,pi

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, clipped, tint, curve, cubic, fold

INK='#4e3c31'


@dataclass(frozen=True)
class Sack:
    size: tuple[int,int]
    # Width and height of the filled part, excluding its neck.
    radius: float
    height: float
    palette: tuple[str,str,str,str]
    kind: str='tied'
    lean: float=0.


def sack(spec,seed):
    c=Canvas(spec.size);w,h=spec.size;R=spec.radius;H=spec.height
    foot=h-5;cx=w/2;top=foot-H;dx=spec.lean
    dark,mid,light,cream=spec.palette
    rng=Random(seed)
    def p(u,v):return (cx+R*u+dx*(1-v),top+H*v)
    # Weighted bottom; knots are contour landmarks, not evenly spaced
    # horizontal sections. Broad low shoulders on slumped sacks.
    profiles={
        'tied':[(-.22,.015),(-.55,.17),(-.83,.37),(-.98,.67),(-.99,.87),(-.82,.98),(-.42,1.),(.36,.996),(.83,.98),(.99,.90),(.95,.70),(.75,.40),(.49,.17),(.21,.018)],
        'open':[(-.80,.02),(-.82,.20),(-.92,.48),(-.98,.76),(-.89,.95),(-.58,.99),(.36,1.),(.81,.96),(.94,.85),(.99,.62),(.85,.26),(.79,.02)],
        'mended':[(-.24,.018),(-.64,.11),(-.89,.31),(-.98,.54),(-.97,.84),(-.81,.98),(-.36,1.),(.37,1.),(.90,.95),(1.,.83),(.89,.48),(.69,.30),(.50,.22),(.20,.01)],
        'striped':[(-.28,.01),(-.60,.14),(-.82,.27),(-.88,.58),(-.96,.87),(-.91,.96),(-.63,1.),(.57,.998),(.90,.96),(.96,.84),(.90,.53),(.86,.25),(.52,.13),(.23,.02)],
        'pouch':[(-.26,.015),(-.60,.17),(-.92,.43),(-1.,.69),(-.83,.91),(-.54,.98),(.10,1.),(.57,.96),(.88,.80),(.96,.60),(.74,.33),(.44,.17),(.21,.01)],
    }
    outline=curve([p(*q) for q in profiles[spec.kind]],closed=True)
    # Open mouth: rear lip and a visible granular filling. The foreground
    # roll is painted after the body so the rim is genuinely in front.
    if spec.kind=='open':
        x,y=p(0,0)
        c.oval((x,y-2),R*.81,7.2,dark,INK,1.4)
        c.oval((x,y-2),R*.69,4.5,'#5c4637',None)
        grain=curve([(x-R*.68,y),(x-R*.43,y-4.4),(x-4,y-7),(x+R*.26,y-5.2),(x+R*.67,y)],closed=True)
        c.poly(grain,'#b99b63','#72583e',.65)
        for _ in range(55):
            u=rng.uniform(-.65,.65);v=rng.uniform(-3.,1.)
            if abs(u)<.6 or v>-.7:
                c.oval((x+u*R,y+v-1.9*(1-u*u)),.9,.52,rng.choice(('#d4b77e','#e0c48d','#94764f')),None,angle=rng.uniform(-40,40))
    else:
        # gathered cloth rises above the cinch; irregular hem, visible
        # folds and a slit of dark fabric behind the opening.
        neckR=R*(.39 if spec.kind=='pouch' else .34)
        x,y=p(0,0)
        nt=max(3.,y-13.5)
        tuft=[(x-neckR*.55,y+3),(x-neckR*.66,y-3),
              (x-neckR*1.1,nt+2),(x-neckR*.62,nt+.2),
              (x-neckR*.16,nt+2.0),(x+neckR*.20,nt),
              (x+neckR*.96,nt+2.3),(x+neckR*.72,y-5),
              (x+neckR*.52,y+3)]
        c.poly(tuft,mid,INK,1.3)
        for u in (-.69,-.29,.2,.56):
            c.line([(x+neckR*u,nt+2.6),(x+neckR*u*.75,y-5),(x+neckR*u*.36,y)],dark,1.)
        c.line([(x-neckR*.78,nt+2.3),(x-neckR*.35,nt+1.4),(x+neckR*.20,nt+2.5)],cream,.8)
    mask=surface(c,outline,spec.palette,kind='cloth',seed=seed)
    d=Canvas(spec.size)
    # Large directional tapered folds; narrow gathering at the neck and
    # broader buckling folds where the bag bears against the floor.
    for u,v0,v1,a,b,ww in ((-.19,.015,.51,-.51,-.60,4.5),(.16,.02,.39,.40,.46,3.2),
                          (.40,.17,.67,.64,.47,4.),(-.58,.30,.67,-.82,-.63,3.5)):
        if spec.kind=='open' and v0<.10:continue
        fold(d,p(u,v0),p(a,v0+.16),p(b,v1-.12),p(b*.9,v1),ww,dark,light)
    fold(d,p(-.89,.79),p(-.76,.88),p(-.35,.91),p(-.12,.98),4.1,dark,light)
    fold(d,p(.95,.82),p(.78,.91),p(.50,.90),p(.27,.97),3.2,dark,mid)
    if spec.kind=='mended':
        fold(d,p(-.88,.43),p(-.63,.51),p(-.48,.64),p(-.25,.63),4.,dark,light)
        fold(d,p(.71,.41),p(.29,.49),p(.30,.56),p(-.11,.70),2.8,tint(mid,dark,.65),light)
    # Short, low-contrast warp and weft marks clipped to the body.
    for _ in range(int(R*H*.65)):
        u=rng.uniform(-1,1);v=rng.uniform(.04,.98);x,y=p(u,v)
        col=(*tint(mid,cream if rng.random()<.55 else dark,.75)[:3],rng.randint(65,105))
        if rng.random()<.65:
            d.line([(x,y),(x+rng.uniform(.8,1.7),y+rng.uniform(-.15,.2))],col,.43)
        else:d.line([(x,y),(x+.12,y+.8)],col,.43)
    # Side seam with little stitch bridges, following the fabric profile.
    side=[p(.66,.28),p(.78,.46),p(.84,.72),p(.74,.91),p(.55,.98)]
    seam=curve(side)
    d.line(seam,tint(dark,INK,.28),.85)
    for i in range(4,len(seam)-2,5):
        x,y=seam[i];d.line([(x-1.4,y-.5),(x+1.3,y+.35)],cream,.65)
    if spec.kind=='striped':
        # Two printed warp stripes follow the stretch of the filled bag.
        for u in (-.22,-.07):
            path=curve([p(u*.48,.12),p(u-.075,.37),p(u-.04,.67),p(u+.025,.91),p(u+.04,.98)])
            d.line(path,'#94594a',2.0);d.line([(x-.75,y) for x,y in path],'#b67f64',.55)
    if spec.kind=='mended':
        q=[p(-.57,.46),p(-.13,.42),p(.08,.67),p(-.41,.72)]
        d.poly(q,'#baa881','#74644d',.9)
        d.line(q[:2],'#d4c098',.7)
        for a,b in zip(q,q[1:]+q[:1]):
            for t in (.18,.41,.64,.84):
                x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
                d.line([(x-1,y-1),(x+1.1,y+1)],'#685544',.75)
    clipped(c,d,mask)
    c.line(outline,INK,1.35,closed=True)
    x,y=p(0,0)
    if spec.kind=='open':
        rim=cubic((x-R*.82,y-1),(x-R*.64,y+7),(x+R*.57,y+7),(x+R*.81,y-1))
        c.line(rim,INK,5.3);c.line(rim,mid,3.7)
        c.line([(a,b-1.05) for a,b in rim],cream,.95)
        for u in (-.67,-.36,.02,.36,.61):
            c.line([p(u,.065),p(u*.99,.14)],dark,.7)
    else:
        # Cord wraps, with a knot and two visibly free ends.
        rw=R*(.26 if spec.kind=='pouch' else .24)+1.8
        for off in (-1.3,1.0):
            path=cubic((x-rw,y+off),(x-rw*.28,y+2+off),(x+rw*.52,y+2.4+off),(x+rw,y-1+off))
            c.line(path,'#664a31',2.5);c.line([(a,b-.55) for a,b in path],'#c5a16a',.85)
        kx=x+rw*.7;ky=y+1.5
        c.oval((kx,ky),2.8,2.4,'#a4804c','#61472e',.8)
        for end in ((kx+7,ky+10),(kx+1.5,ky+13)):
            rope=cubic((kx,ky),(kx+5,ky+4),(end[0]-2,end[1]-2),end)
            c.line(rope,'#664a31',1.9);c.line([(a-.25,b-.45) for a,b in rope],'#c6a273',.65)
    return (c.finish(),)


SPECS={
 'incidental_grain_sack':Sack((78,92),32,55,('#796346','#b09569','#d0b17c','#e6cea0')),
 'incidental_open_meal_sack':Sack((78,96),30,67,('#817255','#b6a17c','#d8c29c','#ead9b3'),'open',-1),
 'incidental_mended_feed_bag':Sack((82,90),33,52,('#6e624b','#9a8b69','#bfb08a','#d7c6a0'),'mended',-7),
 'incidental_red_stripe_supply_sack':Sack((80,94),29,69,('#897351','#bfa67c','#d8c297','#eadaaf'),'striped',3),
 'incidental_small_coin_pouch':Sack((58,64),21,37,('#5b4438','#8e6e50','#ae8b60','#d5b68b'),'pouch',-1),
}
ART={name:PropArt(spec.size,partial(sack,spec,1500+i),'cloth') for i,(name,spec) in enumerate(SPECS.items())}
TARGETS=targets(ART)
