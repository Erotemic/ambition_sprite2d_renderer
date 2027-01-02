"""Sybil's own clothes: a violet top with a high collar, one gold stripe down
its front, wide gold cuffs and a gold line at the waist.

The native closed jacket gives the shell and the sleeves. This module paints
what is hers on those surfaces, so it turns and moves with them.
"""
from __future__ import annotations

import math
from dataclasses import replace

from ...chargen.drawkit import FINE, Part, shaded_region, surface_polyline, visible
from ...chargen.garment import outer_shell
from ...chargen.limbs import calf_profile, thigh_profile
from ...chargen.geometry import lerp, loft_region, wrap180
from ...chargen.svgout import light, shade
from ...chargen.wear import outer_sleeve_profile


def strip(ctx, pt, profile, a, b, u0, u1, colour, outline=0.):
    """A stripe along a limb from ``a`` to ``b``, between two places across it
    (0 and 1 are its two edges)."""
    ends = [profile.outline(ctx.view, lerp(a, b, i / 9), lerp(a, b, i / 9) + .012, round_a=False, round_b=False).start_cap for i in range(10)]
    across = lambda cap, u: (lerp(cap[0][0], cap[-1][0], u), lerp(cap[0][1], cap[-1][1], u))
    points = [across(cap, u0) for cap in ends] + [across(cap, u1) for cap in reversed(ends)]
    if outline:
        pt.region([points], colour, outline=outline)
    else:
        pt.flat([points], colour)


def tailor(ctx, parts):
    fig, o = ctx.fig, ctx.fig.spec.outfit
    k, T = fig.k, fig.T
    shell = outer_shell(ctx)
    coat, gold = o.outer_color, o.accent_color
    top, hem = fig.torso.top, fig.y_belt + .02 * T
    neck = fig.y_nb
    y_at = lambda t: lerp(neck, hem, t)

    def half(y):
        """Half of the stripe, in degrees."""
        return 15. + 6. * math.sin(math.pi * max(0., min(1., (y - neck) / (hem - neck))))

    def stripe(at):
        return lambda a, y: (at(y) - abs(wrap180(a))) * .2
    out = []
    for p in parts:
        if p.name == "torso__outer":
            pt = ctx.new()
            shaded_region(ctx, pt, shell, top, hem, coat, None, lit=True)
            on = shell.shell(.08 * k)
            pt.region(loft_region(ctx.view, on, neck + .01 * T, hem, stripe(half), step=.25 * k), gold, outline=FINE * 1.1)
            pt.flat(loft_region(ctx.view, on, neck + .01 * T, hem, lambda a, y: min(half(y) - abs(wrap180(a)), -wrap180(a) - 6.) * .2, step=.25 * k), shade(gold, .16))
            if visible(ctx, 180., .2):
                surface_polyline(ctx, pt, shell, [(180., y_at(.12)), (180., hem)], shade(coat, .32), FINE)
            for s in (-1., 1.):
                # Folds from under the arm.
                for a, t0, t1 in ((64., .44, .56), (60., .82, .72)):
                    surface_polyline(ctx, pt, shell, [(s * a, y_at(t0)), (s * (a - 22.), y_at(t1))], shade(coat, .30), FINE * .9)
            pt.region(loft_region(ctx.view, on, hem - .045 * T, hem), gold, outline=FINE * 1.1)
            out.append(replace(p, els=pt.els))
            # The collar stands round her neck: violet, and gold in front.
            col, round_ = ctx.new(), fig.neck.shell(1.2 * k)
            y0, y1 = fig.y_nb - .10 * T, fig.y_nb + .05 * T
            col.region(loft_region(ctx.view, round_, y0, y1), shade(coat, .10))
            col.region(loft_region(ctx.view, round_, y0, y1, stripe(lambda y: 40.), step=.2 * k), gold, outline=FINE)
            surface_polyline(ctx, col, round_, [(a, y0 + .018 * T) for a in range(-180, 181, 15)], light(gold, .30), FINE * 1.5)
            out.append(Part("collar__outer", "torso", 34.4, col.els, "Collar", feature=p.feature))
        elif p.name in ("near_arm_l__outer", "far_arm_l__outer"):
            pt = ctx.new()
            pt.els = list(p.els)
            cuff = outer_sleeve_profile(ctx, "right" if p.name.startswith("near") else "left", False).shell(.55 * k, .95 * k).outline(ctx.view, .73, 1., round_a=False, round_b=False)
            pt.region([cuff.polygon], gold)
            pt.line(cuff.start_cap, shade(gold, .34), FINE * 1.4, smooth=False)
            out.append(replace(p, els=pt.els))
        elif p.name in ("near_leg_u__legwear", "far_leg_u__legwear", "near_leg_l__legwear", "far_leg_l__legwear"):
            # The pressed crease of good trousers.
            side, upper = "right" if p.name.startswith("near") else "left", "_leg_u" in p.name
            profile = thigh_profile(fig, side) if upper else calf_profile(fig, side)
            pt = ctx.new()
            pt.els = list(p.els)
            if profile is not None and ctx.view.c > -.2:
                strip(ctx, pt, profile, .12 if upper else .0, 1. if upper else .94, .56, .60, shade(o.bottom_color, .34))
                strip(ctx, pt, profile, .12 if upper else .0, 1. if upper else .94, .60, .72, light(o.bottom_color, .12))
            out.append(replace(p, els=pt.els))
        else:
            out.append(p)
    return out
