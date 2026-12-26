"""The wetsuit of the Sybil who floats in the tank: dark neoprene with violet
shoulders and knees, gold at the wrists and the ankles, a gold zip and the
firm's stone on her chest. It lies on her as a skin, so each limb is her own
limb in the colour of the suit.
"""
from __future__ import annotations

import colorsys
from dataclasses import replace

from ...chargen.drawkit import FINE, Part, surface_polyline, visible
from ...chargen.garment import fitted_top
from ...chargen.geometry import lerp, loft_region, wrap180
from ...chargen.limbs import arm_profile, calf_profile, thigh_profile
from ...chargen.svgout import INK, light, shade


def _dyed(els, suit, whole=False):
    """The drawing ``els`` of bare skin, in the colour of the suit. ``whole``:
    of cloth of any colour."""
    base = colorsys.rgb_to_hls(*(int(suit[i:i + 2], 16) / 255 for i in (1, 3, 5)))

    def dye(c):
        if not isinstance(c, str) or not c.startswith("#") or len(c) != 7:
            return c
        h, l, s = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        if l < .17 or not (whole or h <= .14):
            return c  # ink
        rgb = colorsys.hls_to_rgb(base[0], max(0., min(1., base[1] * (l / (.80 if whole else .37)) ** 1.15)), base[2])
        return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)
    return [replace(el, fill=dye(el.fill), stroke=dye(el.stroke)) if hasattr(el, "fill") else el for el in els]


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


def _pointed_foot(ctx, side, suit, violet, gold):
    """A foot that hangs in water, from the front or the back: the instep and
    the toes point down. The generator's foot stands on a floor, and from the
    front that is a stub."""
    k, pt = ctx.fig.k, ctx.new()
    x, y = ctx.p(ctx.fig.joints[f"{side}_ankle"])
    out = 1. if x > 0 else -1.
    # The canvas of a view ends 8 cm under the floor, so the foot is as long as fits.
    at = lambda u, v: (x + out * u * .88 * k, y + v * .70 * k)
    sole = [at(*q) for q in ((-3.7, .8), (3.7, .8), (4.5, 2.6), (5.0, 6.5), (4.7, 11.), (3.3, 15.5), (1.2, 17.6), (-1.2, 16.6), (-3.2, 12.), (-4.1, 6.5), (-4.0, 2.))]
    pt.region([sole], suit)
    pt.flat([[at(*q) for q in ((-4.0, 2.), (-1.8, 2.), (-1.6, 9.), (-.6, 16.2), (-1.2, 16.6), (-3.2, 12.), (-4.1, 6.5))]], shade(suit, .22))
    pt.flat([[at(*q) for q in ((-3.1, 11.4), (.4, 9.6), (4.7, 11.), (3.3, 15.5), (1.2, 17.6), (-1.2, 16.6))]], violet)
    pt.line([at(-3.2, 11.4), at(.4, 9.5), at(4.7, 11.)], gold, FINE * 1.5, smooth=False)
    pt.flat([[at(*q) for q in ((2.6, .5), (3.7, 2.), (4.1, 6.), (3.3, 6.2))]], light(suit, .22))
    return pt.els


def suit_up(ctx, parts):
    fig, o = ctx.fig, ctx.fig.spec.outfit
    k, T = fig.k, fig.T
    suit, violet, gold = o.top_color, o.outer_color, o.accent_color
    shell = fitted_top(ctx)[1]
    out = []
    for p in parts:
        side = "right" if p.name.startswith("near") else "left"
        if p.bone == "head" or p.name == "neck" or "hand" in p.name:
            out.append(p)
        elif p.name == "torso__top":
            pt = ctx.new()
            pt.els = list(p.els)
            yoke = lerp(fig.y_sh, fig.y_chest, .62)
            on = shell.shell(.10 * k)
            # The violet yoke comes to a point at the chest.
            edge = lambda a: yoke + .10 * T * max(0., 1. - abs(wrap180(a)) / 42.) - .02 * T
            pt.region(loft_region(ctx.view, on, fig.y_nb, yoke + .12 * T, lambda a, y: edge(a) - y, step=.3 * k), violet, outline=FINE)
            surface_polyline(ctx, pt, on, [(a, edge(a) + .022 * T) for a in range(-180, 181, 6)], gold, FINE * 1.2)
            if visible(ctx, 0., .1):
                surface_polyline(ctx, pt, on, [(0., fig.y_nb), (0., fig.y_belt + .10 * T)], INK, FINE * 2.2)
                surface_polyline(ctx, pt, on, [(0., fig.y_nb), (0., fig.y_belt + .10 * T)], gold, FINE * 1.1)
                x, y = ctx.p(on.point(0., yoke - .015 * T, .4 * k))
                w, h = 2.5 * k * max(.6, ctx.view.facing(0.)), 3.6 * k
                pt.region([[(x, y - h), (x + w, y), (x, y + h), (x - w, y)]], gold, outline=FINE * 1.2)
                pt.flat([[(x, y - h), (x + w, y), (x, y)]], light(gold, .45))
                pt.flat([[(x - w, y), (x, y), (x, y + h)]], shade(gold, .30))
            for s in (-1., 1.):
                # A seam down each side.
                surface_polyline(ctx, pt, on, [(s * 78., yoke + .05 * T), (s * 60., fig.y_under), (s * 66., fig.y_belt + .08 * T)], violet, FINE * 1.8)
            out.append(replace(p, els=pt.els))
            col, ring = ctx.new(), fig.neck.shell(.9 * k)
            y0, y1 = fig.y_nb - .085 * T, fig.y_nb + .04 * T
            col.region(loft_region(ctx.view, ring, y0, y1), suit)
            surface_polyline(ctx, col, ring, [(a, y0 + .018 * T) for a in range(-180, 181, 15)], gold, FINE * 1.8)
            out.append(Part("wetsuit_collar", "torso", 34.4, col.els, "Collar"))
        elif p.name in ("near_foot", "far_foot") and ctx.view.key in ("front", "back"):
            out.append(replace(p, els=_pointed_foot(ctx, side, suit, violet, gold)))
        else:
            pt = ctx.new()
            pt.els = _dyed(p.els, suit, whole=p.name.startswith("pelvis"))
            arm, leg = "_arm_" in p.name, "_leg_" in p.name
            if (arm and not p.name.endswith("__top")) or not (arm or leg):
                out.append(replace(p, els=pt.els))
                continue
            upper = "_u" in p.name
            profile = arm_profile(fig, side, upper) if arm else thigh_profile(fig, side) if upper else calf_profile(fig, side)
            if profile is not None and "backing" not in p.name:
                # One long stripe down the outside of each limb, with a gold edge.
                out_at = 1. if (side == "right") != (ctx.view.c >= 0.) else 0.
                u = (lambda v: 1. - v) if out_at else (lambda v: v)
                a, b = (.16, 1.) if arm and upper else (-.05, .84) if arm else (.10, 1.) if upper else (-.05, .90)
                strip(ctx, pt, profile, a, b, u(.13), u(.40), violet)
                strip(ctx, pt, profile, a, b, u(.40), u(.46), gold)
                if not upper:
                    band = profile.shell(.45 * k, .45 * k).outline(ctx.view, .86 if arm else .90, 1., round_a=False, round_b=False)
                    pt.region([band.polygon], gold, outline=FINE * 1.1)
            out.append(replace(p, els=pt.els))
    return out
