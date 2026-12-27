"""Gear a resident carries that the character generator has no slot for.

A resident's spec file names its gear in its ``game`` section
(``gear: [laser_sword, wizard_hat]``); each name here is a function that
draws parts from the figure, in 3D, in every view (``chargen.extras``), as
the band agents' gear is drawn. The first of them are Hobford's adventurers
(2026-11-20): fantasy kit, and the imports the gate brought them.

Units are the figure's: centimetres, ``x`` to the body's left, ``y`` down
(the ground is 0), ``z`` forward; the body's right (``x < 0``) is the near
side in a side view.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable, Dict, List, Sequence, Tuple

from ._band_instruments import WALNUT, bass_parts, guitar_parts, sticks_parts, triangle_parts
from ...chargen.draw import ITEM_REST_ANGLE, grip_point
from ...chargen.drawkit import Ctx, Part, shaded_region, surface_line, visible
from ...chargen.geometry import Loft, RingKey
from ...chargen.svgout import FINE, shade
from ...chargen.wear import outer_shell
from . import _western_gear as _western
from . import _gnome_gear as _gnome
from ambition_sprite2d_renderer.chargen.toon.details import DETAILS

from . import _fantasy_gear as _fantasy
from . import _authority_leadership as _leadership
from . import _authority_gear as _authority
from . import _hotel_gear as _hotel
from . import _quine_gear as _quine
from . import _twin_primes_gear as _twin_primes

Point = Tuple[float, float]


def _in_fist(ctx: Ctx, side: str = "right", angle: float = ITEM_REST_ANGLE) -> Callable[[float, float], Point]:
    """A point ``s`` cm along an item held in the ``side`` fist and ``w`` cm
    across it, as the band's wrench is held."""
    fig = ctx.fig
    g = ctx.p(grip_point(fig, side))
    a = math.radians(-angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    k = fig.k

    def at(s: float, w: float) -> Point:
        return (g[0] + ux * s * k + nx * w * k, g[1] + uy * s * k + ny * w * k)

    return at


def _circle(x: float, y: float, r: float, n: int = 14) -> List[Point]:
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in (i * math.tau / n for i in range(n))]


def _over(parts: List[Part], zmap: Dict[str, float], key: str, dz: float) -> List[Part]:
    """``parts`` painted just over (or under) the part ``key`` of this view."""
    return [replace(p, z=zmap[key] + dz) for p in parts]


#: The laser sword's blade: its glow and its white core.
BLADE_GLOW = "#5fe8ff"
BLADE_CORE = "#f4feff"
HILT = "#3a3d44"
GUARD = "#c9a54a"
WRAP = "#6b4a2e"


def laser_sword(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """An imported laser sword in the right fist, fitted with the valley's
    idea of a sword: a brass crossguard, a leather-wrapped grip and a round
    pommel on the steel tube, and the blade a bar of cyan light."""
    at = _in_fist(ctx)
    pt = ctx.new()
    # The blade: a soft glow, then the white core.
    pt.flat([[at(9.0, 3.6), at(78.0, 3.0), at(81.0, 0.0), at(78.0, -3.0), at(9.0, -3.6)]], BLADE_GLOW, opacity=0.45)
    pt.region([[at(9.0, 1.7), at(77.0, 1.5), at(79.5, 0.0), at(77.0, -1.5), at(9.0, -1.7)]], BLADE_GLOW, outline=FINE * 0.5)
    pt.flat([[at(9.0, 0.8), at(76.0, 0.7), at(78.0, 0.0), at(76.0, -0.7), at(9.0, -0.8)]], BLADE_CORE)
    # The tube, the wrap, the guard and the pommel.
    pt.region([[at(-7.0, 1.7), at(9.0, 1.9), at(9.0, -1.9), at(-7.0, -1.7)]], HILT, outline=FINE * 0.9)
    pt.flat([[at(-4.0, 1.9), at(5.0, 1.9), at(5.0, -1.9), at(-4.0, -1.9)]], WRAP)
    pt.region([[at(6.5, 6.5), at(9.0, 6.5), at(9.0, -6.5), at(6.5, -6.5)]], GUARD, outline=FINE * 0.9)
    c = at(-8.5, 0.0)
    pt.region([_circle(c[0], c[1], 2.4 * ctx.fig.k)], GUARD, outline=FINE * 0.8)
    return _over([Part("laser_sword", "near_grip", 48.0, pt.els, "Laser sword (in the right fist)")], zmap, "near_arm_hand", -0.2)


CALC_CASE = "#2b2d33"
CALC_SCREEN = "#a9c48a"
CALC_KEY = "#d8d4c8"


def calculator(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """An imported pocket calculator held up in the right fist like a book
    of spells: a dark case, a green screen and rows of pale keys."""
    fist = _in_fist(ctx, angle=-60.0)
    # A little larger than life, so it reads at play scale.

    def at(s: float, w: float) -> Point:
        return fist(s * 1.5, w * 1.5)

    pt = ctx.new()
    pt.region([[at(-2.0, 4.5), at(14.0, 4.5), at(14.0, -4.5), at(-2.0, -4.5)]], CALC_CASE, outline=FINE * 0.9)
    pt.flat([[at(9.0, 3.4), at(13.0, 3.4), at(13.0, -3.4), at(9.0, -3.4)]], CALC_SCREEN)
    for row in range(3):
        for col in range(3):
            s, w = 1.0 + row * 2.6, -2.8 + col * 2.8
            pt.flat([[at(s, w + 0.9), at(s + 1.6, w + 0.9), at(s + 1.6, w - 0.9), at(s, w - 0.9)]], CALC_KEY)
    return _over([Part("calculator", "near_grip", 48.0, pt.els, "Calculator (in the right fist)")], zmap, "near_arm_hand", -0.2)


def field_radio(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A two-way radio of the Gate Authority, held upright in the right fist:
    a thick grey case with an orange stripe, a speaker, a knob, a lamp and a
    long aerial. No one in this world has a smartphone (the story repository,
    ``tech.no_smartphones``), and this must not be read as one."""
    fist = _in_fist(ctx, angle=72.0)

    def at(s: float, w: float) -> Point:
        return fist(s * 1.35, w * 1.35)

    pt = ctx.new()
    pt.region([[at(13.0, 3.6), at(33.0, 3.0), at(33.6, 2.3), at(33.0, 1.6), at(13.0, 1.4)]], "#33363f", outline=FINE * 0.7)
    pt.region([[at(13.0, -1.2), at(16.0, -1.2), at(16.0, -3.6), at(13.0, -3.6)]], "#c9ccd4", outline=FINE * 0.7)
    pt.region([[at(-4.5, 4.4), at(13.6, 4.4), at(13.6, -4.4), at(-4.5, -4.4)]], "#7d8696", outline=FINE)
    pt.flat([[at(9.4, 4.0), at(11.8, 4.0), at(11.8, -4.0), at(9.4, -4.0)]], "#f08a3c")
    for row in range(3):
        pt.flat([[at(3.0 + row * 2.0, 2.9), at(4.0 + row * 2.0, 2.9), at(4.0 + row * 2.0, -2.9), at(3.0 + row * 2.0, -2.9)]], "#3a3d48")
    c = at(10.6, -2.6)
    pt.region([_circle(c[0], c[1], 1.3 * ctx.fig.k)], "#8dff9a", outline=FINE * 0.5)
    return _over([Part("field_radio", "near_grip", 48.0, pt.els, "Gate Authority radio (in the right fist)")], zmap, "near_arm_hand", -0.2)


HAT = "#3b3f8a"
HAT_BAND = "#d9b44a"


def wizard_hat(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A hedge wizard's hat: a tall cone with a bent tip, a wide floppy brim
    and a brass-coloured band. It sits on the skull above the ears."""
    fig = ctx.fig
    hh = fig.hh
    sit = fig.crown + 0.3 * hh
    base = fig.skull.section(sit)
    g = 0.03 * hh
    keys = [
        RingKey(fig.crown - 0.95 * hh, 0.02 * hh, 0.02 * hh, 0.02 * hh, 0.0, base.cz - 0.22 * hh),
        RingKey(fig.crown - 0.6 * hh, 0.12 * hh, 0.12 * hh, 0.12 * hh, 0.0, base.cz - 0.08 * hh),
        RingKey(fig.crown - 0.1 * hh, base.rx * 0.8, base.rzf * 0.8, base.rzb * 0.8, 0.0, base.cz),
        RingKey(sit - 0.04 * hh, base.rx + g, base.rzf + g, base.rzb + g, base.cl, base.cz),
        RingKey(sit, base.rx + 0.42 * hh, base.rzf + 0.42 * hh, base.rzb + 0.42 * hh, base.cl, base.cz),
        RingKey(sit + 0.04 * hh, base.rx + 0.45 * hh, base.rzf + 0.45 * hh, base.rzb + 0.45 * hh, base.cl, base.cz),
    ]
    loft = Loft(keys)
    pt = ctx.new()
    if not shaded_region(ctx, pt, loft, loft.top, loft.bottom, HAT):
        return []
    band = Loft([RingKey(sit - 0.16 * hh, base.rx * 0.93 + g, base.rzf * 0.93 + g, base.rzb * 0.93 + g, base.cl, base.cz),
                 RingKey(sit - 0.05 * hh, base.rx + g * 1.2, base.rzf + g * 1.2, base.rzb + g * 1.2, base.cl, base.cz)])
    shaded_region(ctx, pt, band, band.top, band.bottom, HAT_BAND, shade_frac=0.1)
    return [Part("wizard_hat", "head", 58.0, pt.els, "Wizard's hat")]


def gnome_cap(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    return _gnome.cap(ctx, zmap)


def apron_spoon(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A canvas patch pocket with a tasting spoon tucked inside."""
    fig = ctx.fig
    shell = outer_shell(ctx)
    pocket_top = fig.y_under + 0.085 * fig.T
    pocket_bottom = fig.y_belt - 0.025 * fig.T
    cloth = fig.spec.outfit.outer_color
    pt = ctx.new()

    if visible(ctx, 12.0, 0.22):
        # The pocket covers the spoon handle; both follow the apron.
        def at(angle: float, offset: float) -> Point:
            return ctx.p(shell.point(angle, pocket_top + offset * fig.T, 0.55))

        pt.region([[at(5.0, 0.04), at(10.0, -0.105), at(14.0, -0.105), at(9.0, 0.04)]],
                  "#a3663e", outline=FINE)
        bowl = [[at(12.0 + 8.5 * math.cos(t), -0.142 + 0.048 * math.sin(t))
                 for t in (i * math.tau / 16 for i in range(16))]]
        pt.region(bowl, "#ca8d56", outline=FINE)
        pt.line([at(8.0, -0.16), at(11.0, -0.17), at(15.0, -0.155)], "#efd09a", FINE * 0.8, smooth=True)

    pocket = shell.shell(0.42)

    def margin(angle: float, y: float) -> float:
        half_width = 24.0 - 5.0 * (y - pocket_top) / (pocket_bottom - pocket_top)
        return (half_width - abs(angle)) * 0.2

    shaded_region(ctx, pt, pocket, pocket_top, pocket_bottom, shade(cloth, 0.14), margin, lit=True)
    stitches = [(angle, pocket_top + 0.018 * fig.T) for angle in range(-18, 19, 6)]
    for run in surface_line(ctx, pocket, stitches, out=0.1, thresh=0.25):
        pt.line(run, "#c6b393", FINE * 0.65, smooth=True)
    return [Part("apron_spoon", "torso", 33.25, pt.els, "Apron pocket and tasting spoon")]




GA_SCANNER_DARK = "#2b3344"
GA_SCANNER_BODY = "#53617a"
GA_SCANNER_LIGHT = "#7f8daa"
GA_SCANNER_GOLD = "#d6b363"
GA_SCANNER_GLOW = "#f0bd62"


def authority_diagnostic_scanner(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A Gate Authority handheld scanner, held on the existing right-hand grip.

    The item is separate from the specialist's backpack: a rugged reader with a
    ring-emitter head, short aerial and compact display. Any humanoid resident
    may equip it by listing ``authority_diagnostic_scanner`` in ``game.gear``.
    """
    fist = _in_fist(ctx, angle=-53.0)

    def at(s: float, w: float) -> Point:
        return fist(s * 1.18, w * 1.18)

    pt = ctx.new()
    # Rear grip and body.
    pt.region([[at(-7.0, 2.2), at(3.0, 2.6), at(3.0, -2.6), at(-7.0, -2.2)]], GA_SCANNER_DARK, outline=FINE * 0.85)
    pt.region([[at(2.0, 4.1), at(15.5, 4.5), at(18.0, 2.0), at(18.0, -2.0), at(15.5, -4.5), at(2.0, -4.1)]], GA_SCANNER_BODY, outline=FINE * 0.85)
    pt.flat([[at(5.0, 2.6), at(11.0, 2.8), at(11.0, -2.8), at(5.0, -2.6)]], GA_SCANNER_LIGHT)
    # Display and readout bars.
    pt.flat([[at(5.8, 1.85), at(10.2, 1.95), at(10.2, -1.95), at(5.8, -1.85)]], "#1f2431")
    for off in (-1.0, 0.0, 1.0):
        pt.line([at(6.5, off), at(9.4, off)], GA_SCANNER_GLOW, FINE * 0.75, smooth=False)
    # Emitter head.
    head = at(18.8, 0.0)
    pt.region([_circle(head[0], head[1], 4.2 * ctx.fig.k)], GA_SCANNER_GOLD, outline=FINE * 0.9)
    pt.flat([_circle(head[0], head[1], 2.6 * ctx.fig.k)], GA_SCANNER_DARK)
    pt.line([at(15.5, 0.0), at(22.2, 0.0)], GA_SCANNER_GOLD, FINE * 1.15, smooth=False)
    # Small antenna and trailing grip cable motif.
    pt.line([at(12.8, 3.6), at(14.2, 8.0), at(15.8, 8.8)], GA_SCANNER_DARK, FINE * 0.95, smooth=True)
    pt.line([at(12.8, 3.6), at(14.2, 8.0), at(15.8, 8.8)], GA_SCANNER_LIGHT, FINE * 0.45, smooth=True)
    c0, c1, c2 = at(-3.8, -1.3), at(-8.2, -5.3), at(-10.7, -8.1)
    pt.line([c0, c1, c2], GA_SCANNER_GOLD, FINE * 0.7, smooth=True)
    pt.line([c0, c1, c2], GA_SCANNER_DARK, FINE * 0.28, smooth=True)
    parts = [Part("authority_diagnostic_scanner", "near_grip", 48.0, pt.els, "Authority handheld diagnostic scanner")]
    parts = [replace(p, opacity="near_hand_vis", opacity_default=1) for p in parts]
    return _over(parts, zmap, "near_arm_hand", -0.2)


HELM = "#9aa3ad"


def head_torch(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """An imported head torch strapped round a ranger's hood: an elastic
    band at the brow and a lamp over the forehead, lit."""
    fig = ctx.fig
    hh = fig.hh
    y = fig.crown + 0.32 * hh
    sk = fig.skull.section(y)
    strap = Loft([RingKey(y - 0.035 * hh, sk.rx + 0.05 * hh, sk.rzf + 0.05 * hh, sk.rzb + 0.05 * hh, sk.cl, sk.cz),
                  RingKey(y + 0.035 * hh, sk.rx + 0.05 * hh, sk.rzf + 0.05 * hh, sk.rzb + 0.05 * hh, sk.cl, sk.cz)])
    pt = ctx.new()
    shaded_region(ctx, pt, strap, strap.top, strap.bottom, "#2e3a2c", shade_frac=0.1)
    out = [Part("head_torch_strap", "head", 58.5, pt.els, "Head torch strap")]
    if ctx.view.c > -0.1:
        lamp = ctx.p((0.0, y, sk.cz + sk.rzf + 0.08 * hh))
        lp = ctx.new()
        r = 0.07 * hh * fig.k
        lp.region([_circle(lamp[0], lamp[1], r * 1.2)], "#3c3f44", outline=FINE * 0.8)
        lp.flat([_circle(lamp[0], lamp[1], r * 0.75)], "#fff6c8")
        out.append(Part("head_torch_lamp", "head", 58.6, lp.els, "Head torch lamp"))
    return out



def workshop_wrench(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """An ordinary steel combination spanner, held on the existing grip bone.

    Use the band's established spanner geometry with a smaller, practical
    workshop scale and a restrained brown handle. It is character art, not
    a separately equipped inventory item.
    """
    from ._band_agents_gear import workshop_wrench_parts

    parts = workshop_wrench_parts(ctx, metal="#b2b1ad", wrap="#655044",
                                  ring_fill="#333039", size=0.80)
    parts = [replace(p, opacity="wrench_vis", opacity_default=0) for p in parts]
    return _over(parts, zmap, "near_arm_hand", -0.2)


def mayoral_chain(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """Ceremonial chain draped across the chest, over the coat and lapels."""
    fig = ctx.fig
    shell = outer_shell(ctx)
    h = fig.T
    pt = ctx.new()
    gold, dark = '#e6b858', '#95672d'
    points = [(a, fig.y_sh + (.04+.28*math.cos(math.radians(a)))*h)
              for a in range(-84,85,6)]
    for run in surface_line(ctx,shell,points,out=.8*fig.k,thresh=.10):
        pt.line(run,dark,1.8*fig.k)
        pt.line(run,gold,1.15*fig.k)
    for a,y in points[::2]:
        if visible(ctx,a,.12):
            c=ctx.p(shell.point(a,y,.85*fig.k))
            pt.region([_circle(*c,1.6*fig.k)],gold,outline=FINE*.65)
    if ctx.view.c>.12:
        y=fig.y_sh+.39*h
        c=shell.point(0.,y,1.8*fig.k)
        r=.105*h
        def p(x,dy):
            return ctx.p((c[0]+x,c[1]+dy,c[2]))
        pt.line([ctx.p(shell.point(0.,fig.y_sh+.32*h,.8*fig.k)),p(0,-r*.65)],gold,1.4*fig.k)
        angles=[math.tau*i/32 for i in range(32)]
        pt.region([[p(r*math.cos(t),r*math.sin(t)) for t in angles]],gold,outline=FINE)
        pt.flat([[p(.77*r*math.cos(t),.77*r*math.sin(t)) for t in angles]],'#f7d582')
        pts=[(math.cos(-math.pi/2+i*math.pi/4)*r*(.64 if i%2==0 else .22),
              math.sin(-math.pi/2+i*math.pi/4)*r*(.64 if i%2==0 else .22)) for i in range(8)]
        pt.region([[p(x,dy) for x,dy in pts]],'#6b427b',outline=FINE*.5)
    return [Part('mayoral_chain','torso',35.0,pt.els,'Mayoral chain of office')] if pt.els else []


def sheriff_star(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A six-point star on the near breast of the coat, a ball on each point."""
    fig = ctx.fig
    if ctx.view.c <= 0.05:
        return []
    pt = ctx.new()
    x, y, z = outer_shell(ctx).point(26.0, fig.y_sh + 0.24 * fig.T, 1.2 * fig.k)
    r = 0.085 * fig.T

    def at(angle: float, length: float) -> Point:
        return ctx.p((x + length * math.cos(angle), y + length * math.sin(angle), z))

    turns = [-math.pi / 2 + i * math.pi / 6 for i in range(12)]
    pt.region([[at(a, r if i % 2 == 0 else 0.5 * r) for i, a in enumerate(turns)]], "#e2b64e", outline=FINE)
    for a in turns[::2]:
        pt.region([_circle(*at(a, r), 0.2 * r)], "#f2d27e", outline=FINE * 0.6)
    pt.flat([_circle(*at(0.0, 0.0), 0.3 * r)], "#a5752c")
    return [Part("sheriff_star", "torso", 35.0, pt.els, "Sheriff's star")]


def band_guitar(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    return guitar_parts(ctx)


def band_bass(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    return bass_parts(ctx, WALNUT)


#: Each name a resident's ``game.gear`` may list.
GEAR: Dict[str, Callable[[Ctx, Dict[str, float]], List[Part]]] = {
    "laser_sword": laser_sword,
    "band_bass": band_bass,
    "band_guitar": band_guitar,
    "band_sticks": sticks_parts,
    "band_triangle": triangle_parts,
    "mayoral_chain": mayoral_chain,
    "sheriff_star": sheriff_star,
    "workshop_wrench": workshop_wrench,
    "calculator": calculator,
    "field_radio": field_radio,
    "authority_diagnostic_scanner": authority_diagnostic_scanner,
    "gnome_cap": gnome_cap,
    **_gnome.GEAR,
    **_fantasy.GEAR,
    **_leadership.GEAR,
    **_authority.GEAR,
    **_quine.GEAR,
    **_twin_primes.GEAR,
    **_hotel.GEAR,
    "wizard_hat": wizard_hat,
    "apron_spoon": apron_spoon,
    "head_torch": head_torch,
    "cowboy_hat": _western.cowboy_hat,
    "muzzle_cage": _western.muzzle_cage,
    "bushy_tail": _western.bushy_tail,
    "poncho": _western.poncho,
    "gun_belt": _western.gun_belt,
}




def _cartoon_only(name: str) -> Callable[[Ctx, Dict[str, float]], List[Part]]:
    """A detail that only the cartoon look draws (``chargen.toon.details``)."""
    def draw(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
        raise ValueError(f"{ctx.fig.spec.name}: only `family: toon` draws the gear {name!r}")
    draw.__name__ = name
    return draw


GEAR.update({name: _cartoon_only(name) for name in DETAILS})

#: Each name a resident's ``game.head`` may give: a head drawn in place of
#: the generated one.
HEADS = _quine.HEADS


def gear_parts(names: Sequence[str]) -> List[Callable[[Ctx, Dict[str, float]], List[Part]]]:
    """The part functions of ``names``; an unknown name is refused."""
    unknown = [n for n in names if n not in GEAR]
    if unknown:
        raise KeyError(f"unknown gear {unknown}; one of {sorted(GEAR)}")
    return [GEAR[n] for n in names]


__all__ = ["GEAR", "gear_parts"]
