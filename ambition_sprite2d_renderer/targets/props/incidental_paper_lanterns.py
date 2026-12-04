"""Paper lanterns: shaped paper stretched over a coiled bamboo armature."""
from dataclasses import dataclass
from functools import partial
from math import sin, cos, pi

from ...authoring.common_draw import Canvas
from ...core.curves import catmull_rom
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, clipped, tint, cubic, curve


@dataclass(frozen=True)
class Lantern:
    size: tuple[int,int]
    # Vertical radius profile at evenly spaced height intervals.
    profile: tuple[float,...]
    palette: tuple[str,str,str,str]
    radius: float
    top: float
    bottom: float
    bands: int
    hardware: str = '#6b4635'
    ornament: str = 'none'
    tassel: bool = True


def radius_at(profile,t):
    f=min(1.,max(0.,t))*(len(profile)-1)
    i=min(len(profile)-2,int(f));a,b=profile[i:i+2]
    return max(min(a,b),min(max(a,b),catmull_rom(profile[max(0,i-1)],a,b,
                profile[min(len(profile)-1,i+2)],f-i)))


def lantern(spec,seed):
    c=Canvas(spec.size);w,h=spec.size;cx=w/2
    top,bottom=spec.top,spec.bottom;H=bottom-top;R=spec.radius
    ink,base,lit,shine=spec.palette
    hardware=spec.hardware
    rim_light=tint(hardware,'#e0bd7d',.57)
    rim_dark=tint(hardware,'#292425',.54)
    def xy(t,u): return (cx+u*R*radius_at(spec.profile,t),top+H*t)
    ts=[i/90 for i in range(91)]
    outline=[xy(t,-1) for t in ts]+[xy(t,1) for t in reversed(ts)]
    # A hanging eye and bail, not a rectangular post.
    c.line(cubic((cx-3.4,top-2),(cx-7,top-12),(cx+7,top-12),(cx+3.4,top-2)),rim_dark,2.6)
    c.line(cubic((cx-3.4,top-2),(cx-7,top-12),(cx+7,top-12),(cx+3.4,top-2)),rim_light,1.)
    c.box((cx,top-2.6),3.4,2.6,hardware,rim_dark,1.,r=1.4)
    mask=surface(c,outline,(ink,base,lit,shine),kind='paper',seed=seed)
    detail=Canvas(spec.size)
    # Circular bamboo coils. Each ring follows the projected curved face,
    # highlights crest the paper immediately above a narrow recessed line.
    def ring(t):
        return [(xy(t,u)[0],xy(t,u)[1]+(1-u*u)*min(3.6,R*.115)*(.90+.10*sin(pi*t))) for u in [i/18-1 for i in range(37)]]
    for j in range(1,spec.bands+1):
        t=j/(spec.bands+1)
        p=ring(t)
        detail.line([(x,y-.85) for x,y in p],tint(lit,shine,.45),.85)
        detail.line(p,tint(base,ink,.41),.95)
    # One longitudinal paper join, very narrow and less prominent than ribs.
    detail.line([xy(t,.72) for t in ts[3:-3]],tint(base,ink,.23),.55)
    if spec.ornament=='crest':
        # A graphic, invented floral crest instead of faux calligraphy.
        x,y=xy(.49,-.06);r=10.5
        detail.oval((x,y),r,r,'#c9c2a5','#6a7778',.9)
        for j in range(5):
            a=j*2*pi/5-pi/2
            detail.oval((x+4.0*cos(a),y+4.0*sin(a)),3.5,2.15,'#526b74',None,angle=a*180/pi)
        detail.disk((x,y),2.1,'#56636b',None)
    elif spec.ornament=='festival':
        for t in (.17,.79):
            p=ring(t)
            detail.line(p,'#9a5334',2.1)
            detail.line([(x,y-.9) for x,y in p],'#e1aa54',.68)
        x,y=xy(.48,0)
        detail.poly([(x,y-8),(x+6,y),(x,y+8),(x-6,y)],'#a05b39',None)
        detail.poly([(x,y-4.7),(x+3.4,y),(x,y+4.7),(x-3.4,y)],'#edc37b',None)
    elif spec.ornament=='petals':
        # Stylized leaf motif follows the paper rather than sticking out.
        for side in (-1,1):
            a=xy(.68,side*.10);b=xy(.39,side*.55)
            detail.poly(cubic(a,xy(.48,side*.68),xy(.40,side*.72),b)+
                        cubic(b,xy(.49,side*.28),xy(.60,side*.16),a)[1:], '#637c4d',None)
        detail.line([xy(.72,0),xy(.34,0)],'#6b824d',1.)
    elif spec.ornament=='mended':
        # A real overlap patch with curled corner and sparse stitch marks.
        patch=[xy(.31,-.44),xy(.28,.10),xy(.50,.18),xy(.57,-.34),xy(.47,-.49)]
        detail.poly(patch,'#d0ad84','#784b3d',.85)
        detail.line([patch[0],patch[1]],'#f0cfa1',.9)
        for a,b in zip(patch,patch[1:]+patch[:1]):
            for t in (.26,.7):
                x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
                detail.line([(x-1,y-.6),(x+1,y+.7)],'#785a4a',.65)
        detail.line([xy(.67,.48),xy(.73,.35),xy(.82,.53)],'#7b4439',1.)
    clipped(c,detail,mask)
    c.line(outline,ink,1.55,closed=True)
    # Rolled end collars cover the ends of the paper body. No vertical
    # ribs projecting into the opening or straight lines outside the skin.
    def collar(t):
        r=R*radius_at(spec.profile,t)+1.6;y=top+H*t
        c.box((cx,y),r,2.65,hardware,rim_dark,1.2,r=1.4)
        c.oval((cx,y-1.7),r,2.8,hardware,rim_dark,.9)
        c.oval((cx,y-1.9),r*.75,1.45,rim_dark,None)
        c.line([(cx-r*.86,y+1),(cx-r*.3,y+2.1),(cx+r*.69,y+1.3)],rim_light,.9)
    collar(0);collar(1)
    if spec.tassel:
        y=bottom+3.7;end=h-4.5
        c.line([(cx,y),(cx+.5,y+4)],rim_dark,1.8)
        c.oval((cx+.5,y+4.0),2.7,1.8,rim_light,rim_dark,.7)
        col='#b66b37' if spec.ornament=='festival' else '#b99a68'
        c.poly([(cx-1.7,y+5),(cx+2.4,y+5),(cx+4.2,end-1),
                (cx+1.3,end),(cx-.8,end-.4),(cx-3.6,end-1)],col,rim_dark,.7)
        for dx in (-1.7,0,1.9):
            c.line([(cx+dx*.45,y+6),(cx+dx,end-1)],rim_light,.65)
    return (c.finish(),)


SPECS={
 'incidental_round_paper_lantern':Lantern((64,88),(.48,.78,.97,1.,.93,.72,.46),('#6d3133','#b64236','#e87b4a','#f6bd79'),27,16,69,11),
 'incidental_gold_festival_lantern':Lantern((70,96),(.57,.92,1.,.98,.84,.59,.34),('#785039','#bf8134','#edb955','#f9e2a2'),29,17,74,10,ornament='festival'),
 'incidental_cylindrical_hall_lantern':Lantern((66,98),(.90,.97,1.,1.,1.,.98,.90),('#8e8474','#d2c4a3','#f1e8c8','#fff4dc'),19,16,86,17,hardware='#635345',ornament='crest',tassel=False),
 'incidental_teardrop_lantern':Lantern((62,98),(.38,.72,.99,1.,.84,.56,.29),('#3e5b46','#6d934e','#a6c472','#dce6a1'),26,18,76,12,ornament='petals'),
 'incidental_mended_red_lantern':Lantern((68,94),(.57,.89,1.,.96,.88,.77,.48),('#613c39','#a64a3c','#d07e57','#edb47b'),28,25,74,9,ornament='mended'),
}
ART={name:PropArt(spec.size,partial(lantern,spec,1230+i),'paper') for i,(name,spec) in enumerate(SPECS.items())}
TARGETS=targets(ART)
