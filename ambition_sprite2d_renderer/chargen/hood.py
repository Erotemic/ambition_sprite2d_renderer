"""Folded hoods for authored hooded garments.

A lowered hood rests on the back of the neck and shoulders; it does not
ride the head bone or extend across the throat. An authoring target supplies
the matching raised hood fitted to its head art. This is a wardrobe state,
not an animation or a new runtime feature.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .drawkit import Part, shaded_region, shaded_open_loft
from .geometry import Loft, RingKey, loft_region, wrap180
from .svgout import shade, light, style as ink_style


@dataclass(frozen=True)
class Hood:
    color: str = '#87418e'
    lining: str = '#43274f'
    trim: str = '#c082b8'
    fullness: float = 1.

    def __post_init__(self):
        if not .5 <= self.fullness <= 1.5:
            raise ValueError('hood fullness must lie in [0.5, 1.5]')


def folded_surface(fig, style):
    """A cloth pouch fitted to the resolved nape and upper back, in cm."""
    neck = fig.neck.section(fig.y_nb)
    y0=fig.y_nb-.07*fig.T
    drop=.36*fig.T
    width=abs(fig.joints['right_shoulder'][0])*1.04*style.fullness
    # The frontmost points are behind the neck. The pouch thickens over
    # the upper back, then tapers into the curved folded lower hem.
    rows=[]
    for t,w,rf,rb in ((0.,.62,.10,.12),(.13,.93,.17,.24),
                      (.34,1.,.21,.32),(.57,.90,.18,.29),
                      (.82,.63,.10,.18),(1.,.18,.035,.045)):
        y=y0+t*drop
        back=fig.torso.section(max(fig.torso.top,y))
        rear=min(neck.cz-neck.rzb, back.cz-back.rzb)
        depth=width*rf
        rows.append(RingKey(y,max(.1,w*width),depth,width*rb,
                            0.,rear-depth-.5*fig.k,2.0))
    return Loft(rows, shape_preserving=True)


def folded_parts(ctx, zmap, style=Hood(), *, state=None):
    """The hood remains part of the outfit when lowered, not a hidden hat."""
    if (ctx.fig.spec.outfit.hood if state is None else state)!='down':
        return []
    loft=folded_surface(ctx.fig,style)
    pt=ctx.new()
    y0,y1=loft.top,loft.bottom
    span=y1-y0
    shaded_region(ctx,pt,loft,y0,y1,style.color,shade_frac=.23,lit=True)
    # Broad curved fabric planes, anchored to the surface rather than
    # stacked horizontal stripes. A dark interior and rounded turned lip.
    def band(level, width, color, sag):
        def margin(a,y):
            t=abs(wrap180(a-180.))/180.
            center=y0+span*(level+sag*(1.-t*t))
            half=span*width*max(.1,1.-.55*t)
            return half-abs(y-center)
        pt.flat(loft_region(ctx.view,loft.shell(.035*ctx.fig.k),y0,y1,margin),color)
    band(.105,.095,style.lining,.065)
    band(.255,.035,light(style.color,.22),.07)
    band(.43,.065,shade(style.color,.23),.13)
    band(.36,.025,light(style.color,.16),.13)
    band(.66,.046,shade(style.color,.19),.09)
    # Behind the front torso/neck; visible above the mantle on the back.
    z=18. if ctx.view.c>.35 else 36.
    return [Part('hood_folded','torso',z,pt.els,'Lowered hood',
                 depth_layer='fixed')]


def raised_nape_surface(fig):
    """Back-only cloth connecting a raised hood to the shoulder garment.

    Its upper edge is buried in the hood sculpt, and its lower edge rests
    inside the mantle. All rings stay posterior to the native neck.
    """
    y0=fig.chin-.19*fig.hh
    y1=fig.y_nb+.055*fig.T
    rows=[]
    for t,w,depth in ((0.,.30,.14),(.23,.30,.14),(.51,.29,.12),
                      (.76,.31,.11),(1.,.33,.07)):
        y=y0+t*(y1-y0)
        neck=fig.neck.section(min(fig.neck.bottom,max(fig.neck.top,y)))
        rear=neck.cz-neck.rzb
        d=fig.hh*depth
        rows.append(RingKey(y,fig.hh*w,d*.60,d*.90,0.,rear-d*.60-.2*fig.k,2.))
    return Loft(rows,shape_preserving=True)


def raised_nape_parts(ctx, zmap, style=Hood(), *, state=None):
    if (ctx.fig.spec.outfit.hood if state is None else state)!='up':
        return []
    loft=raised_nape_surface(ctx.fig)
    pt=ctx.new()
    # Both attachment edges are hidden joins, not outlined hems. The
    # independent head artwork overlaps the top as the head tilts.
    shaded_open_loft(ctx,pt,loft,loft.top,loft.bottom,style.color,
                     shade_frac=.20,shade_cap=2.)
    if ctx.view.c < .35:
        span=loft.bottom-loft.top
        for t in (.31,.61):
            points=[]
            for i in range(25):
                a=-ctx.view.yaw-68+i*136/24
                y=loft.top+span*(t+.13*math.cos(math.radians(a+ctx.view.yaw)))
                points.append(ctx.p(loft.point(a,y,.04)))
            pt.line(points,shade(style.color,.26),width=ink_style().outline*.62,
                    smooth=True,fixed=True)
    # The rear flap is behind the anterior neck, but covers its back when
    # the viewer looks over the shoulders. The head itself remains above.
    z=18. if ctx.view.c>.35 else 36.
    return [Part('hood_nape','torso',z,pt.els,'Raised hood rear drape',
                 depth_layer='fixed')]
