"""Reusable engineering clothing and instruments for Authority personnel."""
from __future__ import annotations
import math
from dataclasses import replace

from ...chargen.drawkit import Part, shaded_region, surface_polyline
from ...chargen.garment import outer_shell
from ...chargen.geometry import wrap180
from ...chargen.headdraw import hair_thickness
from ...chargen import hairdesign
from ...chargen.draw import grip_point
from ...chargen.svgout import FINE, shade, light
from ...chargen.wear import _webbing
from .._authority_insignia import polygons
from .. import _gate_analyzer_art as analyzer

GOLD='#d9b266'
LEATHER='#87613e'


def engineering_goggles(ctx,zmap):
    """Brass lens housings and an elastic strap, fitted over the actual hair.

    The lenses are two raised surfaces, not eyes painted onto the forehead.
    Keep them above the brow; the gathered puff may cover the rear strap.
    """
    fig=ctx.fig;hh=fig.hh;cut=fig.spec.hair.style
    hair=hairdesign.surface(fig,cut,hair_thickness(fig,cut),1.) if hairdesign.supported(fig,cut) else fig.skull
    shell=hair.shell(.020*hh)
    def strap_y(a):return fig.fy(.155+.13*abs(wrap180(a))/180.)
    pt=ctx.new()
    shaded_region(ctx,pt,shell,fig.fy(.105),fig.fy(.335),'#554231',
                  lambda a,y:.038*hh-abs(y-strap_y(a)),lit=True)
    angles=list(range(-180,181,4))
    surface_polyline(ctx,pt,shell,[(a,strap_y(a)-.023*hh) for a in angles], '#b38b4d',FINE*1.1)
    # Brass bridge and two curved lens barrels. Shape with a surface margin,
    # so a far lens disappears naturally around the head in profile.
    for sign in (-1.,1.):
        center=sign*31.;cy=fig.fy(.175)
        def rim(scale):
            return lambda a,y: 1.-((wrap180(a-center)/(28.*scale))**2+((y-cy)/(.116*hh*scale))**2)
        lens=shell.shell(.045*hh)
        shaded_region(ctx,pt,lens,cy-.125*hh,cy+.125*hh,'#514034',rim(1.06),lit=True)
        shaded_region(ctx,pt,lens.shell(.010*hh),cy-.12*hh,cy+.12*hh,GOLD,rim(.97),lit=True)
        glass=lens.shell(.022*hh)
        shaded_region(ctx,pt,glass,cy-.09*hh,cy+.09*hh,'#31566c',rim(.70),lit=True)
        shaded_region(ctx,pt,glass,cy-.09*hh,cy+.09*hh,'#94b9bd',
                      lambda a,y:min(rim(.63)(a,y),(.013*hh-abs(y-(cy-.034*hh+.0007*hh*wrap180(a-center))))/hh),ink=False)
    return [Part('engineering_goggles','head',52.7,pt.els,'Raised brass diagnostic goggles')]


def engineering_harness(ctx,zmap):
    """Reuse the fitted webbing rig in leather, with a department badge."""
    parts=[replace(p,name='engineering_harness',feature=None,label='Leather tool harness')
           for p in _webbing(ctx,zmap,color=LEATHER,strap_scale=1.8,pouch_scale=1.35)]
    fig=ctx.fig;T=fig.T;k=fig.k;shell=outer_shell(ctx).shell(.88*k)
    pt=ctx.new()
    for a in (0.,180.):
        if ctx.view.facing(a)<.35:continue
        y=fig.y_sh+.20*T
        shaded_region(ctx,pt,shell,y-.078*T,y+.072*T,'#29364b',
                      lambda alpha,yy:min(20.-abs(wrap180(alpha-a)),(.078*T-abs(yy-y))*3),lit=True)
        def project(x,dy):return ctx.p(shell.point(a+16*x,y+.057*T*dy,.36*k))
        pt.flat(polygons(project),GOLD)
    # Short, sturdy leather reinforcement over the upper vest seams.
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(sign*48,fig.y_sh+.055*T),(sign*57,fig.y_sh+.135*T),(sign*64,fig.y_sh+.19*T)],light(LEATHER,.23),FINE*1.7)
    parts.append(Part('engineering_badge','torso',33.5,pt.els,'Gate engineering department seal'))
    return parts


def gate_analyzer(ctx,zmap):
    """Optional held instrument: same drawing as the pickup, on the grip bone."""
    k=ctx.fig.k;g=ctx.p(grip_point(ctx.fig,'right'))
    # A natural diagonal carry, facing up and forward in the rest pose.
    a=math.radians(-60.);ux,uy=math.cos(a),math.sin(a);nx,ny=-uy,ux
    width=0.68+0.32*abs(ctx.view.c)
    def at(x,y):return (g[0]+k*(ux*x+nx*y*width),g[1]+k*(uy*x+ny*y*width))
    pt=ctx.new()
    def poly(points,color,outline=None):
        if outline:pt.region([[at(*p) for p in points]],color,outline=FINE*.85)
        else:pt.flat([[at(*p) for p in points]],color)
    def stroke(points,color,width):pt.line([at(*p) for p in points],color,width*k,fixed=True,smooth=False)
    analyzer.draw(poly,stroke,rear=ctx.view.c<-.25)
    return [Part('authority_gate_analyzer','near_grip',zmap['near_arm_hand']-.2,pt.els,
                 'Portable gate analyzer',opacity='near_hand_vis',opacity_default=1)]


GEAR={'authority_engineering_goggles':engineering_goggles,
      'authority_engineering_harness':engineering_harness,
      'authority_gate_analyzer':gate_analyzer}
