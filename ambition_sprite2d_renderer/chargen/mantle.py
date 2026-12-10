"""Short shoulder garments, authored from the body's resolved dimensions.

The capelet is not part of the hood or shirt. The mantle itself hangs from
its collar; at the sides a short flap follows each upper-arm bone, covering
its sleeve without pinning the elbow. This keeps the neckline stationary as
hands gesture and preserves the normal articulated sleeve/hand depth groups.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .drawkit import Part, SIDES
from .geometry import lerp
from .svgout import INK, shade, light


@dataclass(frozen=True)
class Mantle:
    color: str = '#87418e'
    lining: str = '#43274f'
    trim: str = '#c082b8'
    clasp: str = '#efb551'
    # The outer shoulder clearance is expressed in sleeve radii. The
    # garment's drop is expressed relative to shoulder-to-elbow reach.
    clearance: float = 1.32
    drop: float = .34
    folds: int = 2

    def __post_init__(self):
        if self.clearance < 1.0 or not 0.15 <= self.drop <= .55 or not 0 <= self.folds <= 4:
            raise ValueError('invalid short mantle fit')


def drape_point(a, t, *, neck_y, hem_y, collar_x, collar_z,
                shoulder_x, shoulder_z, back_drop, z0=0.0):
    """One gathered surface in body coordinates, angle in radians.

    A slightly longer nape and rounded shoulder hem form the cape, with
    fabric gathered toward the central clasp instead of a horizontal stack.
    """
    c, s = math.cos(a), math.sin(a)
    # Gather the front at the clasp. At the outer shoulder allow the hem
    # to fall naturally below the sleeve crown.
    w = math.sin(t*math.pi/2) ** .90
    gather = max(0., c)**9
    rx = lerp(collar_x, shoulder_x, w)
    rz = lerp(collar_z, shoulder_z, w)
    y = lerp(neck_y, hem_y + back_drop*(1-c)/2, t)
    y -= (hem_y-neck_y)*.18*gather*t
    return (rx*s, y, z0+rz*c)


def fit(ctx, style):
    f = ctx.fig
    shoulder = f.joints['right_shoulder']
    elbow = f.joints['right_elbow']
    upper = math.dist(shoulder, elbow)
    sleeve_r = (f.arm_r[0]+1.4*f.k) * style.clearance
    neck = f.neck.section(f.y_nb)
    chest = f.torso.section(f.y_sh+.15*f.T)
    return dict(neck_y=f.y_nb-.055*f.T,
                hem_y=shoulder[1]+style.drop*upper,
                collar_x=neck.rx+1.4*f.k,
                collar_z=max(neck.rzf,neck.rzb)+1.4*f.k,
                shoulder_x=abs(shoulder[0])+sleeve_r,
                shoulder_z=max(chest.rzf,chest.rzb)+2.8*f.k,
                back_drop=.10*f.T,z0=0.)


def parts(ctx, zmap, style=Mantle()):
    """Torso drape plus articulated shoulder flaps and clasp.

    The view determines which half of the same shell is visible. The upper
    arm flaps use the same body-space surface; they are not enlarged arms or
    a complete second cloak. No forearm or grip attachment is changed.
    """
    p = fit(ctx,style)
    v = ctx.view
    # An open capelet seen on the half turned toward the camera. Subdivide
    # by physical left/right so a near shoulder can ride its own upper arm.
    angles = [math.radians(i) for i in range(-180,181,5)]
    def q(a,t): return ctx.p(drape_point(a,t,**p))
    def region(pt, aa, lo, hi, color, ink=True):
        if len(aa)<2:return
        poly=[q(a,lo) for a in aa]+[q(a,hi) for a in reversed(aa)]
        if ink: pt.region([poly],color)
        else: pt.flat([poly],color)
    def runs(pred):
        run=[]
        for a in angles:
            if pred(a):run.append(a)
            elif run:
                if len(run)>1:yield run
                run=[]
        if len(run)>1:yield run
    def visible(a):return v.facing(math.degrees(a))>=-.001
    def paint(pt, aa, lo=0., hi=1., *, flap=False):
        # The flap overlaps the fixed cloth at its root. Ink only the
        # exposed hem there; outlining the entire patch creates a heavy
        # artificial vertical seam at the shoulder.
        region(pt,aa,lo,hi,style.color,not flap)
        # Wide crescent folds, tapering together at the clasp. The bands
        # are on the cloth, not line segments floating outside its hem.
        for i in range(style.folds):
            t = (i+1)/(style.folds+1)
            a0=max(lo,t-.037); a1=min(hi,t+.045)
            if a1>a0:
                region(pt,aa,a0,a1,shade(style.color,.30),False)
                region(pt,aa,a0,min(a1,a0+.017),light(style.color,.20),False)
        region(pt,aa,max(lo,hi-.08),hi,style.lining,False)
        region(pt,aa,max(lo,hi-.08),max(lo,hi-.046),style.trim,False)
        if flap:
            pt.line([q(a,hi) for a in aa],INK,width=1.05,smooth=False)
    out=[]
    # Paint the visible shell continuously on torso so no gap opens if a
    # shoulder flap is lifted with its arm. Keep its z below movable arms.
    pt=ctx.new()
    for aa in runs(visible):paint(pt,aa)
    out.append(Part('mantle_body','torso',34.0,pt.els,'Gathered shoulder mantle',
                    feature='mantle:short',depth_layer='fixed'))
    # A modest outer fold over each visible sleeve. Its collar end overlaps
    # the fixed shell, and its hem stops well before the elbow.
    for depth,side,sign in SIDES:
        pt=ctx.new()
        for aa in runs(lambda a:visible(a) and sign*math.sin(a)>=.57):
            # Shorter overlap at the top so the flap doesn't carry the neck.
            paint(pt,aa,.37,1.,flap=True)
        if pt.els:
            bone=f'{depth}_arm_u'
            out.append(Part(f'{depth}_mantle_flap',bone,zmap[bone]+.8,pt.els,
                            f'{side.title()} shoulder flap',feature='mantle:short'))
    # Clasp on the front drape, not a screen-facing circular sticker.
    if v.c>.14:
        a=0.; center=drape_point(a,.73,**p)
        x,y,z=center
        r=2.2*ctx.fig.k
        pt=ctx.new()
        poly=[ctx.p((x+r*math.cos(t),y+r*math.sin(t),z+.5*ctx.fig.k))
              for t in [i*math.tau/24 for i in range(24)]]
        pt.region([poly],style.clasp,outline=.5)
        pt.dot(ctx.p((x-.42*r,y-.46*r,z+.5*ctx.fig.k)),.34*r,'#ffe2a3')
        out.append(Part('mantle_clasp','torso',35.0,pt.els,'Mantle clasp',feature='mantle:short'))
    return out
