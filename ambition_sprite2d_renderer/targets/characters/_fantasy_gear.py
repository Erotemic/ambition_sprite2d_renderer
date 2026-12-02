"""Fitted fantasy equipment for generated humanoids, not species-locked art.

The armour sits on the same three-dimensional clothing shell as the garment
and shares its torso bone. It can be chosen by any compatible resident recipe.
"""
from __future__ import annotations

import math

from ...chargen.drawkit import Ctx, Part, SIDES, shaded_region, surface_line, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import hull, lerp, smoothstep, wrap180
from ...chargen.svgout import FINE, light, shade


def forged_cuirass(ctx: Ctx, _zmap: dict[str, float], *, engraved=False) -> list[Part]:
    """A steel breast- and backplate with rounded arm cutouts and lame seams."""
    fig = ctx.fig
    shell = outer_shell(ctx).shell(0.65 * fig.k)
    color = fig.spec.outfit.outer_color
    trim = fig.spec.outfit.accent_color
    top = fig.y_sh + .085 * fig.T
    hem = fig.y_belt - .035 * fig.T
    def margin(a, y):
        # Open the sides for the independently articulating arms. The front
        # and back panels share a lower edge and overlap the underlying vest.
        al = abs(wrap180(a))
        u = (y - top) / (hem - top)
        width = lerp(40., 73., smoothstep(.0, .55, u))
        return min((width - min(al, 180. - al)) / 90., u, 1.-u)

    pt = ctx.new()
    shaded_region(ctx, pt, shell, top, hem, color, margin, lit=True,
                  shade_frac=.22)
    for center in (0., 180.):
        for frac in (.67, .83):
            y = lerp(top, hem, frac)
            width = 60. if frac < .75 else 66.
            for run in surface_line(ctx, shell,
                    [(center+a, y+.018*fig.T*(1.-(a/width)**2))
                     for a in range(-int(width), int(width)+1, 5)],
                    out=.12, thresh=.05):
                pt.line(run, shade(color, .33), FINE*.85)
        # Two edge rivet rows, projected onto the actual metal surface.
        for a in (-1., 1.):
            for f in (.20, .41, .62, .83):
                ang = center + a * lerp(33., 60., smoothstep(0., .62, f))
                if ctx.view.facing(ang) < .30:
                    continue
                y = lerp(top, hem, f)
                poly = [ctx.p(shell.point(ang+2.4*math.cos(t),
                              y+.016*fig.T*math.sin(t), .18))
                        for t in (i*math.tau/16 for i in range(16))]
                pt.region([poly], light(trim,.24), outline=FINE*.55)
    if engraved:
        # Rolled rim and an angular engraving following the actual plate.
        for center in (0.,180.):
            surface_polyline(ctx,pt,shell,[(center+a,lerp(top,hem,.055)) for a in range(-34,35,4)],trim,FINE*1.3)
            for sign in (-1.,1.):
                surface_polyline(ctx,pt,shell,[(center+sign*lerp(36.,68.,smoothstep(0.,.55,u)),lerp(top,hem,u))
                       for u in (i/24 for i in range(1,24))],trim,FINE*1.1)
            surface_polyline(ctx,pt,shell,[(center+a,lerp(top,hem,.94)) for a in range(-65,66,5)],trim,FINE*1.1)
        for points in (
            [(-24.,.34),(0.,.18),(24.,.34),(0.,.51),(-24.,.34)],
            [(-37.,.45),(-24.,.55),(0.,.41),(24.,.55),(37.,.45)],
            [(-11.,.34),(0.,.26),(11.,.34),(0.,.42),(-11.,.34)],
        ):
            surface_polyline(ctx,pt,shell,[(a,lerp(top,hem,u)) for a,u in points],shade(color,.46),FINE*1.3)
            surface_polyline(ctx,pt,shell,[(a,lerp(top,hem,u)-.005*fig.T) for a,u in points],light(trim,.21),FINE*.72)
    return [Part('forged_cuirass', 'torso', 33.3, pt.els, 'Forged breast- and backplate')]


def engraved_cuirass(ctx: Ctx, zmap: dict[str, float]) -> list[Part]:
    parts = forged_cuirass(ctx, zmap, engraved=True)
    # Short overlapping shoulder lames use the same upper-arm track as the
    # sleeve, with the far shoulder occluded by the torso as usual.
    from ...chargen.limbs import arm_profile
    fig = ctx.fig
    color, trim = fig.spec.outfit.outer_color, fig.spec.outfit.accent_color
    for depth, side, _ in SIDES:
        arm = arm_profile(fig, side, True)
        if arm is None:
            continue
        pt = ctx.new()
        under = arm.shell(1.10*fig.k, 1.05*fig.k)
        tube3(ctx,pt,arm.a,arm.b,under.r0,under.r1,shade(color,.13),
              profile=under,span=(.13,.43),round_a=False,round_b=False)
        main = arm.shell(1.48*fig.k, 1.12*fig.k)
        tube3(ctx,pt,arm.a,arm.b,main.r0,main.r1,color,
              profile=main,span=(0.,.29),round_b=False)
        edge=main.outline(ctx.view,0.,.29,round_a=True,round_b=False)
        pt.line(edge.end_cap,trim,FINE*1.2,smooth=False)
        bone = f'{depth}_arm_u'
        parts.append(Part(f'{depth}_pauldron',bone,zmap[bone]+.55,pt.els,
                          f'{side.title()} articulated shoulder plate'))
    return parts


def miner_lamp(ctx: Ctx, _zmap: dict[str, float]) -> list[Part]:
    """A brass lamp bolted to the fitted helmet, not a screen-space disc."""
    from ...chargen import helmetdesign

    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.hat not in ('kettle_helm','hard_hat') or ctx.view.c < -1e-8:
        return []
    choices=(fig.spec.hair.style, *(item.partition(':')[2] for item in o.wardrobe if item.startswith('hair:')))
    shell=helmetdesign.crown(fig,o.hat,choices)
    hh=fig.hh
    y=fig.fy(helmetdesign.hem(fig,o.hat,0.)-.125)
    _,_,z=shell.point(0.,y)
    # The housing projects as a cylinder, with a foreshortened lens.
    def ring(depth,r):
        return [ctx.p((r*math.cos(t),y+r*math.sin(t),z+depth)) for t in (i*math.tau/32 for i in range(32))]
    pt=ctx.new()
    pt.region([hull(ring(-.015*hh,.091*hh)+ring(.105*hh,.100*hh))],'#65513a',outline=FINE)
    pt.region([hull(ring(.09*hh,.107*hh)+ring(.19*hh,.107*hh))],'#ab8244',outline=FINE)
    if ctx.view.c>.08:
        pt.region([ring(.193*hh,.087*hh)],'#403933',outline=FINE*.7)
        pt.region([ring(.196*hh,.071*hh)],'#eed38b',outline=FINE*.45)
        pt.flat([ring(.198*hh,.038*hh)],'#fff0be')
    return [Part('miner_lamp','head',58.8,pt.els,'Helmet-mounted brass lamp')]


GEAR = {'forged_cuirass': forged_cuirass, 'engraved_cuirass': engraved_cuirass,
        'miner_lamp': miner_lamp}
