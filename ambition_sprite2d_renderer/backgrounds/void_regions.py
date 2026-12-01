"""Eight places within the monochrome Void.

These are background-only silhouettes; their ledges and ruins have no bearing
on collision. The room's terrain skin stays `void`. Distinct compositions share
stone, fracture and atmosphere painters, and all use the existing parallax
contract (no foreground obscuring the play).
"""
from __future__ import annotations

import math

import numpy as np

from ..core.curves import bezier
from .artkit import Art, Pen, polar, smoothstep
from .parts import fog, motes, stars, vignette
from .outdoors import _lancet, _ruin_fragment, _fold_trace


def grey(n):
    return (n, n, n)


# Silhouette, cutout and surface masks share panel coordinates. A cutout
# removes material, not just paint. Soft rims distinguish depth from play art.
class Stone:
    def __init__(self, art: Art):
        self.art = art
        self.body, self.b = art.drawing()
        self.holes, self.h = art.drawing()
        self.joints, self.j = art.drawing()
        self.faces, self.f = art.drawing()

    def finish(self, near: bool):
        art = self.art
        body = art.mask_of(self.body) * (1 - art.mask_of(self.holes))
        layer = art.blank()
        edge = 125 if near else 93
        tone = 5 if near else 13
        art.put(layer, np.clip(art.blur(body, 1.35 if near else 1.8) * 2.6, 0, 1), grey(edge))
        art.put(layer, body, art.ramp([(0, grey(tone)), (.47, grey(tone + 6)), (1, grey(tone - 5))]))
        art.put(layer, art.mask_of(self.faces) * body, grey(tone + 21), .85)
        rim = np.maximum(art.rim(body, .0018, .0022, .6), art.rim(body, -.0015, -.0014, .5))
        art.put(layer, rim * body, grey(edge), .54)
        art.put(layer, art.mask_of(self.joints) * body, grey(edge // 2), .77)
        return layer

    def ruin(self, kind, x, y, size, turn=0):
        _ruin_fragment(self.b, self.h, self.j, kind, x, y, size, turn)

    def terrace(self, x0, x1, y, depth, seed=0, arches=False):
        """A broken span with an exposed section, irregular underside and
        optional open masonry bays; no perspective/extruded top plane."""
        rng = self.art.rand(("terrace", seed, x0, x1))
        w = x1 - x0
        points = [(x0 + w*i/9, y + depth*rng.uniform(.48, 1.0)) for i in range(10)]
        self.b.poly([(x0,y), (x1,y-.008), (x1,y+depth*.38), *reversed(points), (x0,y+depth*.34)])
        self.f.poly([(x0,y), (x1,y-.008), (x1,y+.014), (x0,y+.024)])
        self.j.line([(x0,y+.027), (x1,y+.018)], .0017)
        for i in range(1, max(2, int(w/.065))):
            x = x0 + i*w/max(2,int(w/.065))
            self.j.line([(x,y+.027),(x+rng.uniform(-.025,.025),y+depth*.50),(x-.018,y+depth*.74)], .0015)
        for j in range(2):
            yy=y+depth*(.29+j*.17)
            bed=[(x0+w*i/8,yy+rng.uniform(-.012,.012)) for i in range(9)]
            self.j.line(bed,.0015)
        if arches:
            n = max(1, int(w/.105))
            for i in range(n):
                cx=x0+w*(i+.5)/n
                self.h.poly(_lancet(cx,y+.038,y+depth*1.25,w/n*.29))
                self.j.line(_lancet(cx,y+.030,y+depth*1.25,w/n*.35), .0016)

    def colonnade(self, x0, x1, y, height, bays, curve=0.0, broken=()):
        """A ring or suspended arcade in elevation. Curvature affects each
        masonry course, arch and pier consistently."""
        step=(x1-x0)/bays
        def row(x):
            t=(x-x0)/(x1-x0)
            return y+curve*4*t*(1-t)
        for i in range(bays):
            a=x0+i*step; z=a+step; c=(a+z)/2
            if i in broken:
                self.b.poly([(a,row(a)+height*.60),(a+step*.18,row(a)+height*.75),
                             (z-step*.14,row(z)+height*.30),(z,row(z)+height*.36),
                             (z,row(z)+height),(a,row(a)+height)])
                continue
            ya,yc,yz=row(a),row(c),row(z)
            self.b.poly([(a,ya),(c,yc),(z,yz),(z,yz+height),(c,yc+height),(a,ya+height)])
            self.f.poly([(a,ya),(c,yc),(z,yz),(z,yz+.014),(c,yc+.014),(a,ya+.014)])
            self.h.poly(_lancet(c,yc+height*.18,yc+height*1.03,step*.32))
            self.j.line(_lancet(c,yc+height*.12,yc+height*1.03,step*.39),.0016)
            self.j.line([(a,ya+height*.12),(a,ya+height)],.0016)
            self.j.line([(a,ya+.022),(c,yc+.022),(z,yz+.022)],.0015)

    def fracture_wall(self, x, y, w, h, side):
        # A continuous fault face with branching cracks and surviving lancets.
        edge=[(x,y),(x+side*w*.27,y+h*.14),(x-side*w*.15,y+h*.27),
              (x+side*w*.34,y+h*.42),(x+side*w*.07,y+h*.56),
              (x-side*w*.21,y+h*.70),(x+side*w*.18,y+h*.85),(x,y+h)]
        self.b.poly([*edge,(x+side*w,y+h),(x+side*w,y)])
        self.f.poly([*edge,*[(u+side*w*.095,v) for u,v in reversed(edge)]])
        for i in (1,3,5):
            a,b=edge[i]
            self.j.line([(a,b),(a+side*w*.32,b+h*.07),(a+side*w*.66,b+h*.04)],.0023)
        for k in range(3):
            yy=y+h*(.13+k*.23)
            self.h.poly(_lancet(x+side*w*.67,yy,yy+h*.15,w*.13))
        for i in range(1,9):
            yy=y+h*i/9
            self.j.line([(x-side*w*.25,yy),(x+side*w,yy)],.0014)

    def seed(self, x, y, size, phase):
        """An incipient geometric body: three joined curved facets and a
        hollow central slit. Not a literal plant or a foreground creature."""
        def p(u,v): return (x+size*u,y+size*v)
        for sign in (-1,1):
            a=bezier(p(0,.43),p(sign*.62,.28),p(sign*.74,-.18),p(sign*.42,-.45),n=20)
            b=bezier(p(sign*.42,-.45),p(sign*.21,-.34),p(sign*.12,.11),p(0,.43),n=20)
            self.b.poly(a+b[1:])
            self.f.poly([p(0,.43),p(sign*.42,-.45),p(sign*.23,.07)])
        a=bezier(p(0,.35),p(-.32,.01),p(-.25,-.42),p(.04,-.77+phase),n=24)
        b=bezier(p(.04,-.77+phase),p(.29,-.38),p(.31,.05),p(0,.35),n=24)
        self.b.poly(a+b[1:])
        self.h.poly([p(0,-.48),p(-.085,-.17),p(0,.12),p(.10,-.16)])
        self.j.line([p(.04,-.77+phase),p(0,-.48)],.0015)


def _sky(art: Art, kind: str):
    # All skies stay substantially below the bright outlines of actors and
    # terrain. Layout-dependent haze, not a common radial portal everywhere.
    horizon = {"falls":.69,"wastes":.65,"ledges":.61,"nursery":.53}.get(kind,.48)
    layer=art.opaque(art.ramp([(0,grey(5)),(.27,grey(21)),(horizon,grey(39)),(.82,grey(17)),(1,grey(5))]))
    density=art.noise("air",cells=4.0,octaves=4,stretch=2.4)
    art.light(layer,smoothstep(.24,.80,density)*art.band(horizon,.43,1.4),grey(47),.52)
    haze,pen=art.drawing()
    if kind in ("rift","heart"):
        for i,r in enumerate((.22,.34,.49,.65)):
            _fold_trace(pen,.55,.49,r,r*.76,.7+i*.6,30+i*14,290-i*7,.010+i*.006,100+i*17)
    elif kind=="falls":
        for i,x in enumerate((.15,.27,.43,.56,.76,.86)):
            pen.line(bezier((x,-.05),(x-.025,.24),(x+.04,.64),(x-.015,1.05),n=40),.028+(i%3)*.025,130)
    elif kind in ("wastes","ledges"):
        for i,y in enumerate((.57,.65,.77)):
            pen.line(bezier((-.05,y),(.30,y-.09),(.70,y+.07),(1.05,y-.035),n=36),.034+i*.014,120)
    else:
        for i in range(3):
            pen.line(bezier((-.05,.28+i*.19),(.26,.40+i*.18),(.72,.20+i*.16),(1.05,.34+i*.18),n=40),.019+i*.011,120)
    art.light(layer,art.mask_of(haze,blur=16),grey(53),.65)
    stars(art,layer,65 if kind=="wastes" else 92,grey(80),v_max=1.0,tag="void distant specks")
    if kind=="heart":
        art.shade(layer,art.spot(.53,.47,.34,1.4,squash=1.4),.85)
    vignette(art,layer,grey(3),.28)
    return layer


def _rift(s, near):
    if near:
        s.fracture_wall(.13,.10,.36,.80,-1)
        s.fracture_wall(.88,.07,.31,.83,1)
        s.ruin("arcade",.20,.88,.27,-12)
    else:
        # Across the fault, separate slabs recede toward the empty centre.
        s.fracture_wall(.28,-.13,.30,.92,-1)
        s.fracture_wall(.69,.21,.26,.78,1)
        s.ruin("tower",.38,.60,.19,-26)
        s.ruin("arcade",.65,.33,.18,19)


def _gallery(s, near):
    if near:
        s.colonnade(-.17,.31,.17,.30,4,curve=.012,broken=(3,))
        s.terrace(.68,1.10,.63,.26,arches=True,seed=7)
        s.ruin("column",.21,.83,.28,-11)
    else:
        s.colonnade(.08,.70,.31,.21,6,curve=.035,broken=(1,5))
        s.colonnade(.48,1.10,.13,.21,6,curve=.045,broken=(2,))
        s.ruin("keep",.62,.67,.20,9)
        s.terrace(.17,.42,.72,.14,arches=True)


def _falls(s, near):
    if near:
        s.terrace(-.20,.22,.25,.31,arches=True)
        s.terrace(.79,1.14,.57,.30,arches=True,seed=4)
        s.ruin("tower",.10,.79,.29,-7)
    else:
        s.terrace(-.09,.35,.42,.23,arches=True,seed=1)
        s.terrace(.66,1.10,.20,.33,arches=True,seed=2)
        s.terrace(.50,.75,.73,.19,arches=True,seed=3)
        s.ruin("column",.43,.29,.19,8)


def _heart(s, near):
    if near:
        s.terrace(-.13,.23,.73,.22,arches=True)
        s.terrace(.80,1.15,.73,.20,arches=True,seed=8)
        s.ruin("column",.08,.21,.31,152)
        s.ruin("column",.95,.19,.30,193)
    else:
        # The first star that went out: its five broken arms have distinct
        # lengths, with faults running from the outer silhouette into its core.
        x,y=.53,.47
        angles=[-91,-52,-19,21,56,91,127,164,199,235]
        radii=[.232,.089,.210,.093,.224,.082,.218,.100,.229,.095]
        pts=[polar(x,y,r,a) for r,a in zip(radii,angles)]
        s.b.poly(pts)
        for i in range(0,10,2):
            tip=pts[i]; prev=pts[(i-1)%10]; after=pts[(i+1)%10]
            mid=polar(x,y,.045,angles[i]+16)
            s.f.poly([tip,after,mid,(x,y)])
            kink=polar(x,y,.115,angles[i]+9)
            s.h.line([tip,kink,mid,(x,y)],.005)
            s.j.line([prev,polar(x,y,.115,angles[i]-16),tip],.0016)
        s.h.poly([polar(x,y,.027,a) for a in range(0,360,72)])
        s.ruin("arcade",.18,.39,.22,-30)
        s.ruin("arcade",.86,.62,.21,24)


def _nursery(s, near):
    for i,(x,y,size) in enumerate(((.15,.70,.15),(.82,.76,.16)) if near else ((.27,.37,.085),(.55,.61,.19),(.79,.33,.10),(.10,.51,.065))):
        s.terrace(x-size*.85,x+size*.85,y+size*.43,size*.65,seed=i,arches=True)
        s.seed(x,y,size,.06*(i%3))


def _ledges(s, near):
    for i,(a,b,y,d) in enumerate(((-.23,.30,.63,.30),(.69,1.20,.77,.28),(.82,1.12,.20,.25)) if near else ((-.12,.26,.38,.19),(.27,.56,.58,.15),(.67,1.12,.45,.25),(.43,.60,.26,.10))):
        s.terrace(a,b,y,d,seed=i+10,arches=False)
        # fractured vertical faces rather than repeated brick arches
        if i==0: s.ruin("column",a+(b-a)*.60,y-.045,.13,-6)


def _coliseum(s, near):
    if near:
        s.colonnade(-.38,1.36,.64,.36,12,curve=.105,broken=(3,8,9))
        s.ruin("column",.06,.35,.29,-12)
        s.ruin("column",.95,.30,.25,17)
    else:
        s.colonnade(-.13,1.13,.39,.25,12,curve=.09,broken=(2,7,10))
        s.colonnade(-.10,1.10,.18,.205,11,curve=.08,broken=(1,4,5,9))


def _wastes(s, near):
    if near:
        s.terrace(-.19,.27,.79,.24,seed=9)
        s.terrace(.86,1.14,.84,.21,seed=3)
        s.ruin("column",.11,.76,.18,-18)
    else:
        s.ruin("keep",.77,.63,.18,3)
        s.ruin("tower",.19,.65,.10,-4)
        s.ruin("column",.33,.69,.09,12)
        s.terrace(.63,.95,.70,.085,seed=4)
        s.terrace(.10,.28,.70,.055,seed=3)


COMPOSITIONS={"rift":_rift,"gallery":_gallery,"falls":_falls,"heart":_heart,
              "nursery":_nursery,"ledges":_ledges,"coliseum":_coliseum,"wastes":_wastes}


def _streams(art,layer,near):
    """Long hanging curtains of fractured space. Narrow strands and varying
    widths, all faded along their length to avoid reading as solid terrain."""
    rng=art.rand("streams")
    cloth,p=art.drawing(); seams,q=art.drawing()
    xs=(.37,.58,.67) if near else (.18,.29,.46,.53,.77,.87)
    for i,x in enumerate(xs):
        width=rng.uniform(.016,.045)*(1.35 if near else 1)
        end=rng.uniform(.65,1.1); start=rng.uniform(-.14,.18)
        drift=rng.uniform(-.038,.038)
        a=bezier((x-width,start),(x-width*.5,start+.30),(x+drift-width*.8,end-.20),(x+drift,end),n=32)
        b=bezier((x+drift,end),(x+drift+width*.65,end-.18),(x+width*.8,start+.25),(x+width,start),n=32)
        p.poly(a+b[1:],180 if near else 130)
        for j in range(3):
            xx=x-width*.6+j*width*.55
            q.line(bezier((xx,start),(xx+.015,start+.25),(xx+drift,end-.20),(xx+drift,end),n=32),.0015,140)
    fade=np.clip((1.06-art.v)*2.5,0,1)*np.clip((art.v+.15)*3,0,1)
    art.put(layer,art.mask_of(cloth,blur=7)*fade,grey(98 if near else 75),.63)
    art.put(layer,art.mask_of(seams,blur=1.5)*fade,grey(115 if near else 84),.55)


def paint(kind: str, layer_key: str, art: Art) -> np.ndarray:
    if layer_key=="sky": return _sky(art,kind)
    if layer_key in ("far_backplate","near_background"):
        near=layer_key=="near_background"
        stone=Stone(art)
        COMPOSITIONS[kind](stone,near)
        layer=stone.finish(near)
        if kind=="falls":
            _streams(art,layer,near)
        # Detached shards are deliberately sparse and smaller in the far layer.
        debris,p=art.drawing(); rng=art.rand("debris")
        for i in range(4 if kind=="wastes" else 8):
            x=rng.uniform(.05,.95); y=rng.uniform(.20,.80)
            a=rng.uniform(0,360); r=rng.uniform(.005,.018)*(1.3 if near else .8)
            p.poly([polar(x,y,r,a),polar(x,y,r*.43,a+85),polar(x,y,r*.7,a+178),polar(x,y,r*.44,a+260)])
        art.put(layer,art.mask_of(debris),grey(46 if near else 34),.64)
        return layer
    layer=art.blank()
    v=.67 if kind in ("falls","wastes","ledges") else .80
    art.put(layer,fog(art,"low haze",v,.21,cells=3.2),grey(39),.22 if kind=="wastes" else .15)
    art.put(layer,fog(art,"high haze",.15,.16,cells=3.8),grey(35),.12)
    art.put(layer,motes(art,"specks",9 if kind=="wastes" else 16,.17,.84,.0006,.0013),grey(98),.27)
    return layer


# Named callables allow publication provenance to name the authored composition.
def void_rift(key, art): return paint("rift",key,art)
def void_gallery(key, art): return paint("gallery",key,art)
def void_falls(key, art): return paint("falls",key,art)
def void_heart(key, art): return paint("heart",key,art)
def void_nursery(key, art): return paint("nursery",key,art)
def void_ledges(key, art): return paint("ledges",key,art)
def void_coliseum(key, art): return paint("coliseum",key,art)
def void_wastes(key, art): return paint("wastes",key,art)
