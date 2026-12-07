"""Civilian Gate Authority dress, independent of the military rank system."""
from __future__ import annotations

from ...chargen.drawkit import Part, SIDES, shaded_region, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import wrap180
from ...chargen.headdraw import _smooth_human_ear
from ...chargen.svgout import FINE, shade, light
from ...chargen.wear import outer_sleeve_profile
from .._authority_insignia import polygons
from . import _gatewright_gear


def commissioner_mantle(ctx, zmap):
    """Tailored shoulder yoke, angular gold piping and a single office seal.

    The yoke is fitted to the coat shell. Its short sleeve continuations
    follow the actual arm bones rather than bridging moving joints.
    """
    fig = ctx.fig
    o = fig.spec.outfit
    T, k = fig.T, fig.k
    gold = o.accent_color
    cloth = light(o.outer_color, .105)
    shell = outer_shell(ctx).shell(.32*k)
    top = fig.torso.top
    def hem(a):
        # A pointed, shallow ceremonial mantle over the upper coat.
        aa = abs(wrap180(a))
        return fig.y_sh + T*(.17 + .13*abs(aa-90.)/90.)
    bottom = fig.y_sh + .31*T
    def margin(a,y):
        return min(y-top, hem(a)-y)
    pt = ctx.new()
    shaded_region(ctx,pt,shell,top,bottom,cloth,margin,lit=True)
    angles = list(range(-180,181,4))
    surface_polyline(ctx,pt,shell,[(a,hem(a)-.024*T) for a in angles],gold,FINE*2.3)
    surface_polyline(ctx,pt,shell,[(a,hem(a)-.050*T) for a in angles],shade(gold,.17),FINE*.70)
    # One clasp, not a military ribbon rack. Centered for symmetry and
    # independently readable from the front and both oblique views.
    cy = fig.y_sh + .128*T
    if ctx.view.facing(0.) > .35:
        def project(x,y):
            return ctx.p(shell.point(21.*x,cy+.070*T*y,.32*k))
        pt.flat(polygons(project),gold)
    # A second seal on the back of the yoke identifies the institution.
    if ctx.view.facing(180.) > .35:
        def project_back(x,y):
            return ctx.p(shell.point(180.+21.*x,cy+.070*T*y,.32*k))
        pt.flat(polygons(project_back),gold)
    parts=[Part('commissioner_mantle','torso',33.45,pt.els,'Civilian dress mantle')]
    # A stand collar, fitted to the neck instead of painted over the head.
    # Keep the front just below the chin, and the rear a little higher.
    neck=fig.neck.shell(.64*k)
    collar_top=max(neck.top,fig.chin+.07*fig.hh)
    collar_bottom=min(neck.bottom,fig.y_nb+.7*k)
    if collar_bottom>collar_top:
        pt=ctx.new()
        shaded_region(ctx,pt,neck,collar_top,collar_bottom,o.outer_color,lit=True)
        surface_polyline(ctx,pt,neck,[(a,collar_top+.025*fig.hh) for a in angles],gold,FINE*2.0)
        # Narrow ivory facing; visual distinction from the uniformed officer.
        for sign in (-1.,1.):
            surface_polyline(ctx,pt,neck,[(sign*14.,collar_top+.035*fig.hh),(sign*9.,collar_bottom-.025*fig.hh)],o.top_color,FINE*2.3)
        parts.append(Part('commissioner_stand_collar','torso',33.55,pt.els,'Stand collar'))
    for depth,side,_ in SIDES:
        for upper,spans in ((True,((.015,.20),)),(False,((.78,.82),(.87,.91)))):
            arm=outer_sleeve_profile(ctx,side,upper)
            if arm is None: continue
            sleeve=arm.shell(.18*k,.18*k)
            pt=ctx.new()
            if upper:
                tube3(ctx,pt,sleeve.a,sleeve.b,sleeve.r0,sleeve.r1,cloth,
                      profile=sleeve,span=spans[0],round_a=True,round_b=False)
                cap=sleeve.outline(ctx.view,*spans[0],round_a=True,round_b=False)
                pt.line(cap.end_cap,gold,FINE*2.0,smooth=False)
            else:
                for span in spans:
                    edge=sleeve.outline(ctx.view,*span,round_a=False,round_b=False)
                    pt.flat([edge.polygon],gold)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_civilian_dress_trim',bone,zmap[bone]+.74,pt.els,'Civilian sleeve trim'))
    return parts


def delta_earrings(ctx,zmap):
    """Small bilateral gold pendants fitted to the lower pinna.

    The projected triangle follows the ear plane and the head track.
    """
    if ctx.fig.species != 'human': return []
    fig=ctx.fig
    parts=[]
    gold=fig.spec.outfit.accent_color
    hh=fig.hh
    for sign in (-1.,1.):
        # Outer ear angles near +/-96 degrees; only its near face is exposed.
        if max(ctx.view.facing(sign*70.),ctx.view.facing(sign*110.)) < .30: continue
        ear=_smooth_human_ear(fig,sign)['outer']
        x,y,z=max(ear,key=lambda q:q[1])
        # The bail is attached to the lobe, not to an approximate screen point.
        center=(x+sign*.014*hh,y,z)
        pts=[ctx.p((center[0]+sign*.65*u*hh,center[1]+v*hh,center[2]-.76*u*hh))
             for u,v in ((0.,.02),(-.063,.15),(.063,.15),(0.,.02))]
        pt=ctx.new()
        pt.line(pts,gold,FINE*1.9,smooth=False)
        parts.append(Part('delta_earring_right' if sign<0 else 'delta_earring_left',
                          'head',51.8,pt.els,'Gold delta pendant'))
    return parts


GEAR={'authority_commissioner_mantle':commissioner_mantle,
      'authority_delta_earrings':delta_earrings,
      **_gatewright_gear.GEAR}
