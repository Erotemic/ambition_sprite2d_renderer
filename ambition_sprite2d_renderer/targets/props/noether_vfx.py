"""Detached mathematical VFX authored for Emmy Ethereal.

The visual rule is structural: symmetry, conservation, generators, equivalence,
and invariant objects must be visible in the geometry itself.  These sprites are
not decorative equations or generic magic particles; each one communicates a
relationship that survives the animation.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from pathlib import Path

from ...authoring.rig import smoothstep
from ._character_vfx_common import (
    Canvas,
    fade,
    make_spec,
    publish_canonical,
    publish_catalog,
    mix,
    sheet_files,
)

TARGET_NAME = "noether_vfx"
# An effect sheet (`SheetRecord::fx`): its sounds are `vfx.noether.<row>`; it is
# decoded when a character whose moveset names one of its rows is realized; the game fades each effect over its clip.
FX = {"cue_family": "noether", "residency": "OwnedByCharacter", "fade": "OverItsLife"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)

ROWS = [
    ("symmetry_axis_snap", 9, 50),
    ("invariant_core", 12, 70),
    ("conserved_pair_exchange", 12, 66),
    ("group_orbit", 12, 68),
    ("generator_steps", 10, 54),
    ("broken_symmetry_shards", 10, 50),
    ("ether_cancel", 9, 54),
    ("equivalence_bridge", 10, 58),
    ("conservation_transfer", 12, 64),
    ("proof_complete", 11, 58),
    ("paired_trajectory", 12, 62),
    ("conserved_current", 12, 66),
]

# The common material is an ethereal crystal: a saturated, translucent body,
# a dark prismatic edge and a narrow pale edge. Gold denotes the quantity or
# point which is held fixed. Every visible motion comes from the construction
# itself, rather than an unrelated cloud of sparkles.
OUTLINE = (25, 27, 38, 255)
ETHER = (106, 214, 241, 255)
ETHER_LIGHT = (226, 252, 255, 255)
VIOLET = (164, 126, 235, 255)
VIOLET_DARK = (80, 67, 126, 255)
GOLD = (249, 200, 100, 255)
GOLD_LIGHT = (255, 244, 196, 255)
CENTER = (72.0, 72.0)
TAU = math.tau
Point = tuple[float, float]
Color = tuple[int, int, int, int]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _unit(t: float) -> float:
    return max(0., min(1., t))


def _step(p: float, start: float, end: float) -> float:
    return smoothstep(_unit((p - start) / (end - start)))


def _envelope(p: float) -> float:
    # Fast appearance, hold through the construction, then dissolve. Runtime
    # finite-clip attenuation is retained (the loop rows are also used there).
    return _step(p, -0.055, 0.18) * (1. - _step(p, 0.72, 1.0))


def _point(origin: Point, radius: float, angle: float, sy: float = 1.) -> Point:
    return origin[0] + radius * math.cos(angle), origin[1] + sy * radius * math.sin(angle)


def _between(a: Point, b: Point, t: float) -> Point:
    return _lerp(a[0], b[0], t), _lerp(a[1], b[1], t)


def _regular(origin: Point, radius: float, n: int, rotation: float) -> list[Point]:
    return [_point(origin, radius, rotation + TAU * i / n) for i in range(n)]


def _rotate(point: Point, origin: Point, angle: float) -> Point:
    x, y = point[0] - origin[0], point[1] - origin[1]
    ca, sa = math.cos(angle), math.sin(angle)
    return origin[0] + ca*x - sa*y, origin[1] + sa*x + ca*y


def _tint(color: Color, light: float) -> Color:
    return mix(color, ETHER_LIGHT if light >= 0 else OUTLINE, abs(light))


def _stroke(c: Canvas, pts: list[Point], color: Color, width: float, opacity: float = 1.) -> None:
    """A hard luminous center and a restrained colored penumbra."""
    if opacity < .012 or len(pts) < 2:
        return
    c.line(pts, fade(color, 0.13 * opacity), width + 4.0)
    c.line(pts, fade(_tint(color, -.4), .74 * opacity), width + 1.8)
    c.line(pts, fade(color, .95 * opacity), width)
    if width > 2.0:
        c.line(pts, fade(_tint(color, .77), .8 * opacity), max(.7, width * .25))


def _arc_points(center: Point, rx: float, ry: float, a: float, b: float) -> list[Point]:
    n = max(3, math.ceil(abs(b - a) * 15))
    return [(center[0] + rx*math.cos(_lerp(a,b,i/n)), center[1] + ry*math.sin(_lerp(a,b,i/n)))
            for i in range(n+1)]


def _ribbon(c: Canvas, pts: list[Point], color: Color, width: float, opacity: float = 1., *,
            taper: bool = True) -> None:
    """Swept cross-section, not a polyline. Thickness and the bright edge
    follow the tangent of the actual trajectory. Zero-width ends are tapered.
    """
    if opacity < .012 or len(pts) < 2 or width <= .1:
        return
    # A straight tapered stroke still needs interior cross-sections; with only
    # its two endpoints the taper would degenerate into a hairline.
    if len(pts) == 2 and taper:
        pts = [_between(pts[0], pts[1], i / 16) for i in range(17)]
    edges: list[list[Point]] = [[], [], [], []]
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i-1)]
        b = pts[min(i+1, len(pts)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = max(.0001, math.hypot(dx,dy))
        u = i / (len(pts)-1)
        half = width*.5*(.10 + .90*math.sin(math.pi*u)**.55 if taper else 1.)
        nx, ny = -dy/length*half, dx/length*half
        for edge, s in zip(edges, (-1., -.55, .10, 1.)):
            edge.append((x+nx*s, y+ny*s))
    c.polygon(edges[0]+edges[3][::-1], fade(_tint(color,-.35), .82*opacity),
              fade(_tint(color,-.52), .82*opacity), .8)
    c.polygon(edges[0]+edges[1][::-1], fade(_tint(color,.68), .83*opacity))
    c.polygon(edges[1]+edges[2][::-1], fade(color, .95*opacity))
    c.polygon(edges[2]+edges[3][::-1], fade(_tint(color,-.14), .82*opacity))
    c.line(edges[0], fade(_tint(color,.92), .92*opacity), .9)


def _facet(c: Canvas, outline: list[Point], color: Color, opacity: float = 1., *,
           ridge: Point | None = None) -> None:
    """One closed crystalline plate. Triangulation is attached to the plate
    and transforms with it; it is not a screen-space highlight sprite."""
    if opacity < .012:
        return
    n = len(outline)
    if ridge is None:
        ridge = (sum(pt[0] for pt in outline)/n, sum(pt[1] for pt in outline)/n)
    c.polygon(outline, fade(_tint(color,-.48), .9*opacity), fade(OUTLINE,.83*opacity), 1.7)
    for i,a in enumerate(outline):
        b = outline[(i+1)%n]
        # Shade by the radial direction of the facet, not by its index. This
        # keeps mirror pairs and repeated rotational copies consistent.
        d = (a[1]+b[1])*.5-ridge[1]
        scale = max(1.,math.hypot((a[0]+b[0])*.5-ridge[0],d))
        value = -.10-.38*d/scale
        c.polygon([a,b,ridge],fade(_tint(color,value), .77*opacity))
    c.line(outline+[outline[0]],fade(_tint(color,.78),.93*opacity),1.1)
    # Draw the actual raised ridges, subdued so the volume stays readable.
    for pt in outline:
        c.line([ridge,pt],fade(_tint(color,.50),.48*opacity),.75)


def _crystal(c: Canvas, center: Point, radius: float, color: Color, opacity: float = 1., angle: float = 0.) -> None:
    if opacity < .012:
        return
    x,y = center
    outline = [_rotate((x+dx*radius,y+dy*radius),center,angle)
               for dx,dy in [(0,-1),(.76,-.38),(.76,.38),(0,1),(-.76,.38),(-.76,-.38)]]
    _facet(c,outline,color,opacity,ridge=_rotate((x-.15*radius,y-.15*radius),center,angle))


def _invariant(c: Canvas, opacity: float = 1., radius: float = 7.) -> None:
    if opacity < .012:
        return
    # The same physical point and same orientation across all transformations.
    c.ellipse(CENTER,radius+3,outline=fade(GOLD,.48*opacity),width=1.4)
    _crystal(c,CENTER,radius,GOLD,opacity)
    c.ellipse(CENTER,radius*.23,fill=fade(GOLD_LIGHT,.94*opacity))


def _axis(c: Canvas, opacity: float, extent: float = 54.) -> None:
    if opacity < .012:
        return
    x,y=CENTER
    c.polygon([(x,y-extent),(x+3.4,y),(x,y+extent),(x-3.4,y)],fade(GOLD,.66*opacity))
    c.line([(x,y-extent),(x,y+extent)],fade(GOLD_LIGHT,.92*opacity),1.4)
    for sign in (-1,1):
        c.polygon([(x,y+sign*extent),(x-4,y+sign*(extent-8)),(x+4,y+sign*(extent-8))],fade(GOLD,.85*opacity))


def _wing(side: int) -> list[list[Point]]:
    """A fan tessellated into five contiguous plates; reflection is exact."""
    root=(9.,0.)
    vertices=[(18.,-40.),(41.,-48.),(54.,-22.),(51.,17.),(30.,43.),(19.,35.)]
    return [[(72+side*x,72+y) for x,y in [root,*vertices[i:i+2]]]
            for i in range(len(vertices)-1)]


def _symmetry_axis_snap(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    snap=_step(p,.05,.53)
    _axis(c,q,56)
    for side,color in ((-1,ETHER),(1,VIOLET)):
        for i,plate in enumerate(_wing(side)):
            # The left construction stays fixed. The right is translated and
            # rotated into the exact reflected construction, in order.
            k=_step(p,.05+i*.035,.39+i*.035)
            if side>0:
                plate=[_rotate(pt,(81,72),.34*(1-k)) for pt in plate]
                plate=[(x-10*(1-k),y+8*(1-k)) for x,y in plate]
            _facet(c,plate,_tint(color,.13 if i%2 else -.08),q*.84)
        for dy in (-31,0,31):
            x=72+side*(14+26*snap)
            _stroke(c,[(72,72+dy),(x,72+dy)],GOLD,1.9,q*snap*.85)
    # Once alignment is achieved, the reflected plates lock onto the axis.
    _invariant(c,q,6.5)


def _invariant_core(c: Canvas,p: float) -> None:
    a=TAU*(p%1.)
    # A rigid fixed-point transformation: two square frames exchange their
    # orientations, each with four identical corners and constant center.
    for r,angle,color in [(43.,a/4,ETHER),(31.,math.pi/4-a/4,VIOLET)]:
        vertices=_regular(CENTER,r,4,angle)
        inner=_regular(CENTER,r-8,4,angle)
        for i in range(4):
            j=(i+1)%4
            c.polygon([vertices[i],vertices[j],inner[j],inner[i]],fade(color,.44),fade(_tint(color,.48),.83),1.)
            _ribbon(c,[vertices[i],vertices[j]],color,3.5,.87,taper=False)
        for pt in vertices:
            # Orientation relative to the radius repeats under square symmetry.
            theta=math.atan2(pt[1]-72,pt[0]-72)
            _crystal(c,pt,5.0,color,.94,theta+math.pi/2)
    # Four gold connector bars show the same invariant under both actions.
    for theta in (0,math.pi/2,math.pi,3*math.pi/2):
        _stroke(c,[_point(CENTER,11,theta),_point(CENTER,19,theta)],GOLD,2.6,.82)
    _invariant(c,1.,9.)


def _pair_positions(p: float) -> tuple[Point,Point]:
    a=TAU*(p%1.)-math.pi/8
    u=(46*math.cos(a),31*math.sin(a))
    return (72+u[0],72+u[1]),(72-u[0],72-u[1])


def _conserved_pair_exchange(c: Canvas,p: float) -> None:
    a=TAU*(p%1.)-math.pi/8
    positions=_pair_positions(p)
    for i,color in enumerate((ETHER,VIOLET)):
        theta=a+i*math.pi
        _ribbon(c,_arc_points(CENTER,46,31,theta-1.6,theta-.13),color,9.,.88)
    _stroke(c,[positions[0],positions[1]],GOLD,2.7,.67)
    # Exactly equal prisms remain antipodal; the two arc lengths are equal.
    for i,(pt,color) in enumerate(zip(positions,(ETHER,VIOLET))):
        _crystal(c,pt,10.,color,1.,a+i*math.pi+math.pi/2)
    _invariant(c,1.,7.)


def _group_orbit(c: Canvas,p: float) -> None:
    # One sixth-turn permutes six identical copies. Each kite is constructed
    # symmetrically about its radial axis; the same six shapes survive.
    a=(p%1.)*TAU/6
    for i in range(6):
        theta=a+i*TAU/6
        tip=_point(CENTER,54,theta)
        left=_point(CENTER,36,theta-.24)
        right=_point(CENTER,36,theta+.24)
        root=_point(CENTER,16,theta)
        seam=_point(CENTER,36,theta)
        color=ETHER
        c.polygon([root,left,tip,right],fade(VIOLET_DARK,.77),fade(_tint(ETHER,.55),.95),1.5)
        c.polygon([root,left,tip,seam],fade(color,.63))
        c.polygon([root,right,tip,seam],fade(color,.63))
        c.line([root,seam,tip],fade(ETHER_LIGHT,.88),1.5)
        _stroke(c,[_point(CENTER,55,theta),_point(CENTER,61,theta)],GOLD,2.2,.87)
        # Six equal connecting chords, not unrelated orbit particles.
        _ribbon(c,_arc_points(CENTER,50,50,theta+.11,theta+TAU/6-.11),VIOLET,4.,.65)
    _invariant(c,1.,8.)


def _generator_steps(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    steps=8
    vertices=_regular(CENTER,48,steps,-math.pi/2)
    progress=steps*_step(p,0.,.73)
    for i,a in enumerate(vertices):
        b=vertices[(i+1)%steps]
        k=_unit(progress-i)
        # The construction really is repeated application of the same rotation.
        if k>0:
            end=_between(a,b,k)
            _ribbon(c,[a,end],ETHER,7.,q,taper=False)
            if k<1.:
                _crystal(c,end,6.,GOLD,q,0.)
        _crystal(c,a,5.6,ETHER if progress>=i else VIOLET,q*(.92 if progress>=i else .18),i*TAU/steps)
    if progress>steps-.1:
        _stroke(c,vertices+[vertices[0]],GOLD,2.6,q*.8)
    _invariant(c,q,7.+2.*_step(p,.67,.76))


def _broken_symmetry_shards(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    _axis(c,q*(1-.75*_step(p,.22,.58)),54)
    for side,color in ((-1,ETHER),(1,VIOLET)):
        for i,plate in enumerate(_wing(side)):
            # First a symmetric fan. Then fracture at different times with
            # different angular impulses. The central gem never participates.
            delay=.18+i*.045+(0.08 if side<0 else 0.)
            t=_step(p,delay,.84)
            centroid=(sum(x for x,y in plate)/3,sum(y for x,y in plate)/3)
            angle=side*(.25+.2*i)*t*(-1 if i%2 else 1)
            dx=side*(6+2.2*i)*t
            dy=(i-2)*3.8*t + (3.0 if side<0 else -3.0)*t
            scale=1-.43*t
            moved=[]
            for pt in plate:
                x,y=_rotate(_between(centroid,pt,scale),centroid,angle)
                moved.append((x+dx,y+dy))
            _facet(c,moved,color,q*(1-.42*t))
            if t>.1:
                # A short trajectory from the broken tip, not a generic burst.
                tip=moved[1]
                _ribbon(c,[_between(plate[1],tip,.42),tip],color,3.8,q*(1-t)*.8)
    _invariant(c,q,7.5)


def _ether_cancel(c: Canvas, p: float) -> None:
    q = _envelope(p)
    if q < .012:
        return
    progress = _step(p, .04, .69)
    # Two reflected wave packets close their separation. Their signed
    # transverse displacements and their extent approach zero together.
    gap = 19 * (1 - progress)
    reach = 38 * (1 - progress)
    for side, color in ((-1, ETHER), (1, VIOLET)):
        pts = []
        for i in range(49):
            u = i / 48
            x = 72 + side * (gap + reach * (1 - u))
            y = 72 + side * 23 * (1 - progress) * math.sin(TAU * u - TAU * p) * math.sin(math.pi * u)
            pts.append((x, y))
        _ribbon(c, pts, color, 14 * (1 - progress) + .5, q * (1 - progress))
        if progress < .9:
            _crystal(c, pts[0], 5 * (1 - progress) + 1, color, q * (1 - progress), side * math.pi / 2)
            # A shorter, fainter packet shares the same reflected motion.
            accent = [(x, 72 + (y - 72) * .52 + side * 10 * (1 - progress)) for x, y in pts[6:]]
            _ribbon(c, accent, color, 4.5 * (1 - progress), q * (1 - progress) * .52)
    # Brief vertical discharge at the meeting point, followed by silence.
    flash = math.sin(math.pi * _step(p, .43, .91))
    if flash > .012:
        for side in (-1, 1):
            _ribbon(c, [(72, 72), (72, 72 + side * (12 + 37 * flash))], GOLD, 11 * flash, q * flash)
        _invariant(c, q * flash, 5 + 3 * flash)


def _equivalence_bridge(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    k=_step(p,.04,.57)
    for side,n,color in ((-1,3,ETHER),(1,4,VIOLET)):
        center=(72+side*_lerp(39,33,k),72)
        outline=_regular(center,29 if n==3 else 27,n,-math.pi/2 if n==3 else math.pi/4)
        # Each distinct exterior carries the same diamond-shaped witness.
        inner=_regular(center,17,n,-math.pi/2 if n==3 else math.pi/4)
        for i,a in enumerate(outline):
            j=(i+1)%n
            _facet(c,[a,outline[j],inner[j],inner[i]],color,.83*q)
        _crystal(c,center,6.5,GOLD,q)
        start=(center[0]-side*18,72)
        end=_between(start,CENTER,k)
        _ribbon(c,[start,end],GOLD,6.,q*k,taper=False)
    _invariant(c,q*k,8.)


def _transfer_amount(p: float) -> float:
    return _step(p,.08,.81)


def _conservation_transfer(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    amount=_transfer_amount(p)
    # Reservoirs have equal cross-section. Exactly 300 degrees of filled arc
    # are distributed between them at every instant; thickness does not change.
    for center,color,fraction in [((39.,72.),ETHER,1-amount),((105.,72.),VIOLET,amount)]:
        _stroke(c,_arc_points(center,24,24,-math.pi/2,3*math.pi/2),_tint(color,-.34),2.4,q*.62)
        if fraction>.002:
            _ribbon(c,_arc_points(center,24,24,-math.pi/2,-math.pi/2+5*math.pi/3*fraction),color,9.,q,taper=False)
        _crystal(c,center,6,GOLD,q*.65)
    _stroke(c,[(64,72),(80,72)],GOLD,2.1,q*.8)
    if 0<amount<1:
        _crystal(c,(64+16*((amount*3)%1),72),4.8,GOLD,q,math.pi/2)
    _invariant(c,q,4.8)


def _proof_complete(c: Canvas,p: float) -> None:
    q=_envelope(p)
    if q < .012:
        return
    vertices=_regular(CENTER,48,6,-math.pi/2)
    for i,pt in enumerate(vertices):
        # Construct a triangulated hexagon out of six explicitly related
        # triangles. Opposite triangles are added as a pair.
        j=(i+1)%6
        u=_step(p,.06+.11*(i%3),.32+.11*(i%3))
        v=_step(p,.27+.10*(i%3),.51+.10*(i%3))
        if v>.012:
            _facet(c,[CENTER,_between(CENTER,pt,v),_between(CENTER,vertices[j],v)],
                   ETHER if i%2==0 else VIOLET,q*.67)
        if u>.012:
            _ribbon(c,[pt,_between(pt,vertices[j],u)],ETHER,5.,q,taper=False)
        _crystal(c,pt,5.,GOLD,q*(.2+.8*u),i*TAU/6)
    completion=_step(p,.70,.78)
    if completion>.01:
        # A brief, expanding hexagonal outline marks closure of the proof.
        hull=_regular(CENTER,48+13*completion,6,-math.pi/2)
        _stroke(c,hull+[hull[0]],GOLD,3.,q*(1-.65*completion))
    _invariant(c,q,7.)


def _trajectory_point(side: int,u: float) -> Point:
    # Two exactly mirrored parabolas sharing a single parameter.
    return 72 + side * (13 + 44 * u**2), 118 - 82 * u


def _trajectory_parameter(p: float) -> float:
    return .5-.5*math.cos(TAU*(p%1.))


def _paired_trajectory(c: Canvas,p: float) -> None:
    a=TAU*(p%1.)
    u=_trajectory_parameter(p)
    _axis(c,.55,51)
    for side,color in ((-1,ETHER),(1,VIOLET)):
        guide=[_trajectory_point(side,i/32) for i in range(33)]
        _stroke(c,guide,color,1.7,.43)
        # The moving ribbon samples the *same* periodic parameter at earlier
        # times, so its wake reverses smoothly at both ends of the parabola.
        path=[_trajectory_point(side,_trajectory_parameter(p-.24*(1-i/24))) for i in range(25)]
        _ribbon(c,path,color,8.,.92)
        pt=_trajectory_point(side,u)
        _crystal(c,pt,7.,color,1.,side*.55*math.sin(a))
    _invariant(c,1.,6.)


# A periodic arclength lookup for the elliptical current. Equal increments
# in angle are not equal distances on an ellipse. The dense chord table
# gives a deterministic numerical arclength parameterization, allowing the
# six equal packets to flow at a uniform speed without bunching at the ends.
_CURRENT_PATH = tuple(_point(CENTER, 49, TAU * i / 720, 33 / 49) for i in range(721))


def _cumulative_lengths(points: tuple[Point, ...]) -> tuple[float, ...]:
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    return tuple(lengths)


_CURRENT_LENGTHS = _cumulative_lengths(_CURRENT_PATH)


def _current_point(u: float) -> Point:
    distance = (u % 1.0) * _CURRENT_LENGTHS[-1]
    i = min(len(_CURRENT_PATH) - 2, bisect_right(_CURRENT_LENGTHS, distance) - 1)
    local = (distance - _CURRENT_LENGTHS[i]) / (_CURRENT_LENGTHS[i + 1] - _CURRENT_LENGTHS[i])
    return _between(_CURRENT_PATH[i], _CURRENT_PATH[i + 1], local)


def _current_packets(p: float) -> list[tuple[float, Color]]:
    # One cycle advances two of the six packet spacings; the alternating
    # colors are permuted onto themselves and the wrap is continuous.
    return [(p / 3 + i / 6, ETHER if i % 2 == 0 else VIOLET) for i in range(6)]


def _conserved_current(c: Canvas, p: float) -> None:
    _stroke(c, _arc_points(CENTER, 49, 33, 0, TAU), VIOLET_DARK, 5.0, .72)
    for u, color in _current_packets(p % 1.0):
        # Same arc length and width for each packet, no source or sink.
        path = [_current_point(u - .13 + .116 * j / 16) for j in range(17)]
        _ribbon(c, path, color, 10.0, .95)
        pos = _current_point(u)
        a, b = _current_point(u - .001), _current_point(u + .001)
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        arrow = [_rotate((pos[0] + x, pos[1] + y), pos, angle)
                 for x, y in [(6, 0), (-3, -4), (-1, 0), (-3, 4)]]
        c.polygon(arrow, fade(_tint(color, .66), .98), fade(_tint(color, -.4), .94), 1.0)
    _invariant(c, 1.0, 7.5)


DRAWERS = {
    "symmetry_axis_snap": _symmetry_axis_snap,
    "invariant_core": _invariant_core,
    "conserved_pair_exchange": _conserved_pair_exchange,
    "group_orbit": _group_orbit,
    "generator_steps": _generator_steps,
    "broken_symmetry_shards": _broken_symmetry_shards,
    "ether_cancel": _ether_cancel,
    "equivalence_bridge": _equivalence_bridge,
    "conservation_transfer": _conservation_transfer,
    "proof_complete": _proof_complete,
    "paired_trajectory": _paired_trajectory,
    "conserved_current": _conserved_current,
}

SPECS = {
    "symmetry_axis_snap": make_spec("symmetry", "Independent geometry snaps into exact bilateral symmetry around a persistent axis.", placement="target", relationship="active", extra_anchor="target", size=118),
    "invariant_core": make_spec("invariant", "Nested square frames transform periodically about an unmoving gold center.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=112),
    "conserved_pair_exchange": make_spec("conservation", "Equal-sized antipodal prisms exchange positions with equal-length orbital wakes.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=118),
    "group_orbit": make_spec("transformation_group", "A finite orbit of repeated rotations/reflections around one invariant center.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=116),
    "generator_steps": make_spec("generator", "One elementary transformation is repeatedly composed around a closed cycle.", placement="world", relationship="startup", size=112),
    "broken_symmetry_shards": make_spec("symmetry_break", "Paired exterior geometry fractures asymmetrically while the invariant center survives.", placement="target", relationship="impact", extra_anchor="target", size=126),
    "ether_cancel": make_spec("cancellation", "Opposed field-like constructions approach pairwise and cancel at the invariant center.", placement="target", relationship="release", extra_anchor="target", size=122),
    "equivalence_bridge": make_spec("equivalence", "A triangular and quadrilateral construction carry the same gold witness and meet at the common intermediate.", placement="world", relationship="active", size=124),
    "conservation_transfer": make_spec("conservation", "Complementary arc measures transfer from one reservoir to another with fixed total quantity.", placement="world", relationship="active", size=112),
    "proof_complete": make_spec("proof", "Opposite pairs of triangles assemble into a coherent triangulated hexagon.", placement="world", relationship="aftermath", size=126),
    "paired_trajectory": make_spec("symmetry", "Two parabolic trajectories are exact mirror images, including their shared periodic parameter and wakes.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=124),
    "conserved_current": make_spec("conservation", "A periodic directed current circulates around a fixed invariant core.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=118),
}

ORIGINS = {name: (72.0, 72.0) for name, _, _ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Emmy Ethereal Detached VFX",
        character_context_id="npc_emmy_noether",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        crop_margin=FRAME_SIZE[0] // 2,  # Preserve the centered logical square; retain atlas trimming.
    )


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(
        target_name=TARGET_NAME,
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        crop_margin=FRAME_SIZE[0] // 2,
    )
