"""High ceremonial Gate Authority regalia, fitted to chargen surfaces.

The elephant's head is independent of these clothes. The cap fits the skull
loft; the mantle, clasp, and braid follow the existing torso/arm tracks.
"""
from __future__ import annotations

import math

from ...chargen.drawkit import Part, SIDES, shaded_region, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import Loft, RingKey, loft_region, smoothstep, wrap180
from ...chargen.svgout import FINE, light, shade
from ...chargen.wear import outer_sleeve_profile
from .._authority_insignia import polygons


def state_cap(ctx,zmap):
    """A compact peaked ceremonial bicorne fitted above the ear hinges."""
    f=ctx.fig; h=f.hh; o=f.spec.outfit; gold=o.accent_color
    navy=o.outer_color; red=o.trim_color or '#783e4c'
    y=f.fy(.205); sk=f.skull.section(y)
    # Compact, angular crown with an upright central apex and a rolled rim.
    cap=Loft([
        RingKey(f.fy(-.285),0.,0.,0.,sk.cl,sk.cz,2.),
        RingKey(f.fy(-.175),sk.rx*.50,sk.rzf*.72,sk.rzb*.67,sk.cl,sk.cz,2.2),
        RingKey(f.fy(-.045),sk.rx*1.16,sk.rzf*1.12,sk.rzb*1.03,sk.cl,sk.cz,2.4),
        RingKey(f.fy(.09),sk.rx*1.18,sk.rzf*1.15,sk.rzb*1.10,sk.cl,sk.cz,2.2),
        RingKey(y,sk.rx*1.055,sk.rzf*1.065,sk.rzb*1.065,sk.cl,sk.cz,2.1),
    ],shape_preserving=True)
    pt=ctx.new()
    shaded_region(ctx,pt,cap,cap.top,cap.bottom,navy,lit=True,shade_frac=.17,shade_cap=.08*h)
    pt.flat(loft_region(ctx.view,cap.shell(.035*f.k),f.fy(.135),y),red)
    surface_polyline(ctx,pt,cap,[(a,f.fy(.141)) for a in range(-180,181,4)],gold,FINE*1.9)
    surface_polyline(ctx,pt,cap,[(a,f.fy(.194)) for a in range(-180,181,4)],shade(gold,.16),FINE*1.0)
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,cap,[(sign*a,f.fy(-.19+.30*a/73.)) for a in range(0,74,3)],gold,FINE*1.5)
    # Angular crest on the actual front of the cap, not a decal facing camera.
    if ctx.view.facing(0.)>.20:
        def P(x,y): return ctx.p(cap.point(25.*x,f.fy(.035+.088*y),.12*f.k))
        pt.flat(polygons(P),gold)
        for sign in (-1,1):
            for i in range(3):
                a=sign*(35.+8*i); cy=f.fy(.09-.026*i)
                pts=[(a,cy),(a+sign*6,cy-.027*h),(a+sign*8,cy+.004*h)]
                surface_polyline(ctx,pt,cap,pts,gold,FINE*.95)
    return [Part('authority_state_cap','head',57.6,pt.els,'High ceremonial cap')]


def state_regalia(ctx,zmap, *, shoulder_caps=True, stand_collar=True):
    """Two-color ceremonial mantle with a gold collar and dress cuffs.

    The lower continuation is the coat's mantled_delta finish. Arms own
    their shoulder caps and cuff braid so they remain articulated.
    """
    f=ctx.fig;o=f.spec.outfit;T=f.T;k=f.k;h=f.hh
    if o.outer!='coat':return []
    gold=o.accent_color;navy=o.outer_color;red=o.trim_color or '#783e4c'
    shell=outer_shell(ctx).shell(.33*k)
    top=shell.top; bottom=f.y_belt
    def front_edge(y):
        # Sweeping burgundy facings open toward the chest, then wrap the back.
        return 42.+30.*smoothstep(f.y_sh,bottom,y)
    def mantle(a,y):return min(y-top,bottom-y,(abs(wrap180(a))-front_edge(y))*.20)
    pt=ctx.new()
    shaded_region(ctx,pt,shell,top,bottom,red,mantle,lit=True,shade_frac=.12)
    for sign in (-1,1):
        line=[(sign*front_edge(y),y) for y in (top+(bottom-top)*i/32 for i in range(1,33))]
        surface_polyline(ctx,pt,shell,line,gold,FINE*2.1)
        surface_polyline(ctx,pt,shell,[(a+sign*5,y) for a,y in line],shade(gold,.18),FINE*.70)
    # Symmetric gold office clasps and short hanging cords sit below the
    # trunk's normal resting end, rather than sharing the face's layer.
    cy=f.y_sh+.34*T
    for sign in (-1.,1.):
        a=sign*36.
        if ctx.view.facing(a)>.20:
            def P(x,y):return ctx.p(shell.point(a+10.*x,cy+.054*T*y,.23*k))
            pt.region([[P(-1.,-.7),P(1.,-.7),P(.9,.35),P(0.,1.),P(-.9,.35)]],shade(navy,.18),outline=FINE*.85)
            pt.flat(polygons(lambda x,y:P(x*.74,y*.76)),gold)
            surface_polyline(ctx,pt,shell,[(a,cy+.05*T),(a+sign*10,cy+.12*T),(a+sign*19,cy+.10*T)],gold,FINE*2.0)
    # A small frontal seal and a large back emblem identify the office.
    for a,cy,w,size in ((0.,f.y_sh+.57*T,14.,.064*T),(180.,f.y_sh+.30*T,25.,.12*T)):
        if ctx.view.facing(a)>.32:
            pt.flat(polygons(lambda x,y:ctx.p(shell.point(a+w*x,cy+size*y,.18*k))),gold)
    parts=[Part('state_mantle','torso',33.45,pt.els,'High ceremonial mantle')]
    # The neck collar stops below the head socket, keeping tusk and trunk
    # clearance and letting the head turn without dragging the costume.
    neck=f.neck.shell(.85*k)
    y0=max(neck.top,f.chin+.015*h);y1=min(neck.bottom,f.y_nb+.3*k)
    if y1>y0 and stand_collar:
        pt=ctx.new()
        shaded_region(ctx,pt,neck,y0,y1,navy,lit=True)
        surface_polyline(ctx,pt,neck,[(a,y0+.06*(y1-y0)) for a in range(-180,181,4)],gold,FINE*1.65)
        parts.append(Part('state_collar','torso',33.56,pt.els,'Gold-lined stand collar'))
    for depth,side,_ in SIDES:
        for upper in (True,False):
            if upper and not shoulder_caps:
                continue
            sleeve=outer_sleeve_profile(ctx,side,upper)
            if sleeve is None:continue
            pt=ctx.new()
            if upper:
                shoulder=sleeve.shell(.85*k,.30*k)
                tube3(ctx,pt,shoulder.a,shoulder.b,shoulder.r0,shoulder.r1,red,
                      profile=shoulder,span=(0.,.25),round_a=True,round_b=False)
                for t,w in ((.18,2.0),(.245,2.6)):
                    pt.line(shoulder.outline(ctx.view,0.,t,round_b=False).end_cap,gold,FINE*w,smooth=False)
            else:
                cuff=sleeve.shell(.20*k,.30*k)
                band=cuff.outline(ctx.view,.78,.94,round_a=False,round_b=False)
                pt.region([band.polygon],red,outline=FINE*.7)
                for t in (.79,.92):
                    pt.line(cuff.outline(ctx.view,.76,t,round_a=False,round_b=False).end_cap,gold,FINE*1.5,smooth=False)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_state_regalia',bone,zmap[bone]+.76,pt.els,'Ceremonial shoulder or cuff'))
    return parts


def council_regalia(ctx, zmap):
    """State dress with a woven mantle border and articulated wide cuffs.

    Optional council variation, leaving the Chancellor's regalia unchanged.
    All ornament follows the existing garment surfaces and bone bindings.
    """
    parts = state_regalia(ctx,zmap)
    f, o = ctx.fig, ctx.fig.spec.outfit
    if not parts:
        return parts
    T, k = f.T, f.k
    gold, navy = o.accent_color, o.outer_color
    cloth = o.trim_color
    plum = '#68536f'
    shell = outer_shell(ctx).shell(.42*k)
    top, bottom = shell.top, f.y_belt
    pt = ctx.new()
    def edge(y):
        return 42.+30.*smoothstep(f.y_sh,bottom,y)
    def facing(a,y):
        return min(y-top,bottom-y,(abs(wrap180(a))-edge(y)-3.)*.20,
                   (edge(y)+17.-abs(wrap180(a)))*.20)
    pt.flat(loft_region(ctx.view,shell,top,bottom,facing),plum)
    for sign in (-1,1):
        for offset in (3.,17.):
            surface_polyline(ctx,pt,shell,[(sign*(edge(y)+offset),y) for y in
                (top+(bottom-top)*i/32 for i in range(1,33))],gold,FINE*1.4)
        for fraction in (.20,.37,.54,.71,.88):
            cy=top+(bottom-top)*fraction
            a=sign*(edge(cy)+10.)
            points=[(a-sign*4.,cy+.025*T),(a,cy-.025*T),(a+sign*4.,cy+.025*T)]
            if all(ctx.view.facing(alpha)>.18 for alpha,y in points):
                pt.flat([[ctx.p(shell.point(alpha,y,.10*k)) for alpha,y in points]],gold)
    # A pointed rear yoke border surrounds the existing Authority seal.
    for sign in (-1,1):
        surface_polyline(ctx,pt,shell,[(180.+sign*55.,f.y_sh+.10*T),
             (180.+sign*34.,f.y_sh+.38*T),(180.,f.y_sh+.53*T)],gold,FINE*2.1)
        surface_polyline(ctx,pt,shell,[(180.+sign*58.,f.y_sh+.14*T),
             (180.+sign*39.,f.y_sh+.42*T),(180.,f.y_sh+.58*T)],plum,FINE*1.45)
    # Narrow waist band, with a central geometric clasp.
    y0=bottom-.075*T
    shaded_region(ctx,pt,shell,y0,bottom,navy,lit=True,shade_frac=.14)
    for y in (y0+.012*T,bottom-.012*T):
        surface_polyline(ctx,pt,shell,[(a,y) for a in range(-180,181,4)],gold,FINE*1.15)
    if ctx.view.facing(0.)>.28:
        def P(x,y):return ctx.p(shell.point(13.*x,y0+.037*T+.038*T*y,.30*k))
        pt.region([[P(-1.,-.65),P(0.,-1.),P(1.,-.65),P(.8,.7),P(0.,1.),P(-.8,.7)]],plum,outline=FINE)
        pt.flat(polygons(lambda x,y:P(x*.66,y*.66)),gold)
    parts.append(Part('council_mantle_border','torso',33.49,pt.els,'Woven council mantle border'))
    for depth, side, _ in SIDES:
        for upper in (True,False):
            profile=outer_sleeve_profile(ctx,side,upper)
            if profile is None:continue
            pt=ctx.new()
            sleeve=profile.shell((.90 if upper else .25)*k,.35*k)
            lo,hi=(.12,.23) if upper else (.65,.91)
            band=sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False)
            pt.region([band.polygon],plum if upper else cloth,outline=FINE*.75)
            for t in (lo+.017,hi-.014):
                pt.line(sleeve.outline(ctx.view,lo,t,round_a=False,round_b=False).end_cap,gold,FINE*1.6,smooth=False)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_council_braid',bone,zmap[bone]+.79,pt.els,'Council sleeve braid'))
    return parts


def elder_regalia(ctx,zmap):
    """A soft civilian mantle, wide woven sleeves and a single office seal.

    The carapace remains exposed and the longer neck is not hidden by a
    military standing collar. The yoke and braid follow the standard rig.
    """
    parts=state_regalia(ctx,zmap,shoulder_caps=False,stand_collar=False)
    f,o=ctx.fig,ctx.fig.spec.outfit
    if not parts:return parts
    T,k=f.T,f.k
    gold,navy=o.accent_color,o.outer_color
    ivory='#d4c5a4'
    shell=outer_shell(ctx).shell(.46*k)
    top,bottom=shell.top,f.y_belt
    pt=ctx.new()
    def edge(y):return 42.+30.*smoothstep(f.y_sh,bottom,y)
    def facing(a,y):
        u=abs(wrap180(a))
        return min(y-top,bottom-y,(u-edge(y))*.20,(edge(y)+13.-u)*.20)
    pt.flat(loft_region(ctx.view,shell,top,bottom,facing),ivory)
    for sign in (-1.,1.):
        for d in (1.,13.):
            surface_polyline(ctx,pt,shell,[(sign*(edge(y)+d),y) for y in
                (top+(bottom-top)*i/32 for i in range(1,33))],gold,FINE*1.4)
    # Central pendant with a double border on the curved cloth surface.
    if ctx.view.facing(0.)>.23:
        cy=f.y_sh+.29*T
        def P(x,y):return ctx.p(shell.point(13.*x,cy+.075*T*y,.20*k))
        poly=[(-.85,-.55),(0.,-1.),(.85,-.55),(.85,.45),(0.,1.),(-.85,.45)]
        pt.region([[P(x,y) for x,y in poly]],gold,outline=FINE*.9)
        pt.flat([[P(x*.75,y*.75) for x,y in poly]],shade(navy,.15))
        pt.flat(polygons(lambda x,y:P(.55*x,.60*y)),gold)
        for sign in (-1.,1.):
            surface_polyline(ctx,pt,shell,[(sign*30.,f.y_sh+.06*T),(sign*23.,f.y_sh+.18*T),
                (sign*8.,cy-.065*T)],gold,FINE*1.5)
    parts.append(Part('elder_woven_facing','torso',33.50,pt.els,'Elder civilian facings and office seal'))
    for depth,side,_ in SIDES:
        for upper in (True,False):
            profile=outer_sleeve_profile(ctx,side,upper)
            if profile is None:continue
            pt=ctx.new()
            sleeve=profile.shell(.20*k,.30*k)
            lo,hi=(.20,.29) if upper else (.64,.92)
            band=sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False)
            pt.region([band.polygon],ivory if not upper else o.trim_color,outline=FINE*.7)
            for t in (lo+.016,hi-.015):
                pt.line(sleeve.outline(ctx.view,lo,t,round_a=False,round_b=False).end_cap,gold,FINE*1.25,smooth=False)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(bone+'_elder_braid',bone,zmap[bone]+.80,pt.els,'Elder woven sleeve band'))
    return parts


GEAR={'authority_state_cap':state_cap,'authority_state_regalia':state_regalia,'authority_council_regalia':council_regalia,'authority_elder_regalia':elder_regalia}
