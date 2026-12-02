"""Fitted fantasy equipment for generated humanoids, not species-locked art.

The armour sits on the same three-dimensional clothing shell as the garment
and shares its torso bone. It can be chosen by any compatible resident recipe.
"""
from __future__ import annotations

import math

from ...chargen.drawkit import Ctx, Part, shaded_region, surface_line
from ...chargen.garment import outer_shell
from ...chargen.geometry import lerp, smoothstep, wrap180
from ...chargen.svgout import FINE, light, shade


def forged_cuirass(ctx: Ctx, _zmap: dict[str, float]) -> list[Part]:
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
    return [Part('forged_cuirass', 'torso', 33.3, pt.els, 'Forged breast- and backplate')]


GEAR = {'forged_cuirass': forged_cuirass}
