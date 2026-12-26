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
        rgb = colorsys.hls_to_rgb(base[0], max(0., min(1., base[1] * (l / (.68 if whole else .33)) ** 1.15)), base[2])
        return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)
    return [replace(el, fill=dye(el.fill), stroke=dye(el.stroke)) if hasattr(el, "fill") else el for el in els]


def suit_up(ctx, parts):
    fig, o = ctx.fig, ctx.fig.spec.outfit
    k, T = fig.k, fig.T
    suit, violet, gold = o.top_color, o.outer_color, o.accent_color
    shell = fitted_top(ctx)[1]
    out = []
    for p in parts:
        side = "right" if p.name.startswith("near") else "left"
        if p.bone == "head" or p.name == "neck" or "hand" in p.name or p.name.endswith("_foot"):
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
        elif p.feature and p.feature.startswith("top:"):
            continue  # no loose sleeves
        else:
            pt = ctx.new()
            pt.els = _dyed(p.els, suit, whole=p.name.startswith("pelvis"))

            def band(profile, a, b, colour):
                if profile is not None:
                    pt.region([profile.shell(.30 * k, .30 * k).outline(ctx.view, a, b, round_a=False, round_b=False).polygon], colour, outline=FINE * 1.1)
            if p.name.endswith("_arm_u"):
                band(arm_profile(fig, side, True), .30, .62, violet)
            elif p.name.endswith("_arm_l"):
                band(arm_profile(fig, side, False), .84, 1., gold)
            elif p.name.endswith("_leg_u"):
                band(thigh_profile(fig, side), .50, .60, violet)
            elif p.name.endswith("_leg_l"):
                band(calf_profile(fig, side), .12, .30, violet)
                band(calf_profile(fig, side), .90, 1., gold)
            out.append(replace(p, els=pt.els))
    return out
