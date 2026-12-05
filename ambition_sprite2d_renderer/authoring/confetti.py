"""Paper confetti for reusable effects.

Keep the particle identities and colors constant over the clip. Project the
paper from a rotating plane, and sample a twisted ribbon as connected faces.
The existing effect painter composites the faces into a transparent flipbook.
"""
from __future__ import annotations

import math

from .fx_motion import Effect, Particle, Point, RGB, fade, particles, rgba, trajectory
from .rig import smoothstep

PAPER_COLORS: tuple[RGB, ...] = (
    (255, 85, 112),   # coral
    (255, 205, 63),   # gold
    (74, 221, 170),   # mint
    (68, 179, 250),   # sky
    (174, 111, 246),  # violet
    (255, 135, 51),   # orange
)


def _mix(color: RGB, other: RGB, amount: float) -> RGB:
    return tuple(round(a + (b-a)*amount) for a, b in zip(color, other))


def _position(origin: Point, part: Particle, time: float, speed: float) -> Point:
    """Drag slows the launch. Gravity and lateral flutter act after release."""
    age = max(0., time-part.delay)
    # Downward launch directions are shorter than the upward ones. This
    # gives the paper room to fall without leaving the logical frame.
    speed *= 1.-.38*max(0., math.sin(part.angle))
    x, y = trajectory(origin, part, time, speed, gravity=30., drag=4.7)
    flutter = (1-math.exp(-5*age))*math.sin(12*age + part.tone*math.tau)
    return x + 3.3*flutter, y - 13*(1-math.exp(-5*age))


def _material(color: RGB, facing: float, light: float) -> RGB:
    """A darker reverse face and a broad highlight on the lit face."""
    if facing < 0:
        color = _mix(color, (46, 32, 69), .29)
    return _mix(color, (255, 249, 223), .03 + .19*max(0., light))


def _paper(c: Effect, center: Point, part: Particle, age: float,
           index: int, color: RGB, opacity: float) -> None:
    # The long and short axes form a rotating plane. Foreshortening makes a
    # piece turn edge-on and shows the reverse face on the next half turn.
    spin = math.tau*part.tone + (2.1 + part.spin)*age
    tilt = math.tau*part.tone + (7.4 + abs(part.spin)*1.6)*age
    facing = math.cos(tilt)
    ux, uy = math.cos(spin), math.sin(spin)
    vx, vy = -uy*facing, ux*facing
    length = (5.7 if index % 3 == 0 else 7.8)*part.size
    width = (4.7 if index % 3 == 0 else 3.1)*part.size
    # A clipped corner on some pieces and a diamond on others distinguish
    # squares from strips even at small sizes.
    if index % 6 == 0:
        shape = ((-1., 0.), (0., -1.), (1., 0.), (0., 1.))
    elif index % 5 == 0:
        shape = ((-1., -1.), (.57, -1.), (1., -.30), (1., 1.), (-1., 1.))
    else:
        shape = ((-1., -1.), (1., -1.), (1., 1.), (-1., 1.))
    x, y = center
    corners = [(x+u*length/2*ux+v*width/2*vx,
                y+u*length/2*uy+v*width/2*vy) for u,v in shape]
    face = _material(color, facing, .6-.4*math.sin(tilt))
    edge = _mix(color, (31, 24, 48), .48)
    # The edge belongs to the paper, not a separate drop shadow.
    c.paint.polygon(c.image, corners, fill=rgba(face, opacity),
                    outline=rgba(edge, opacity), width=.50)
    if abs(facing) > .38:
        c.line(corners[:2], _mix(face, (255, 255, 247), .54), .60, opacity)


def _streamer(c: Effect, origin: Point, part: Particle, time: float,
              color: RGB, opacity: float) -> None:
    age = time-part.delay
    # The strip trails the launch direction, then gradually aligns with
    # gravity. Interpolate the angle instead of normalizing near-zero
    # velocity: a strip must not flip abruptly when its head stops rising.
    head = _position(origin, part, time, 205.*(.55+.45*part.tone))
    turn = (math.pi/2-part.angle+math.pi) % math.tau-math.pi
    angle = part.angle + turn*smoothstep((age-.23)/.56)
    tx, ty = math.cos(angle), math.sin(angle)
    nx, ny = -ty, tx
    length = (16.+6*part.size)*smoothstep((age+.01)/.24)
    width = 2.8 + .7*part.size
    phase = math.tau*part.tone + age*(5.+part.spin*.42)
    sections = []
    # The projected helix has a changing normal. Draw both edges from the
    # same samples so the ribbon has no detached segments.
    for j in range(21):
        u = j/20
        a = phase + u*math.tau*1.50
        wave = (3.0+part.size)*math.sin(a)*math.sin(math.pi*u)**.65
        x = head[0]-tx*length*u+nx*wave
        y = head[1]-ty*length*u+ny*wave
        twist = math.cos(a+.4)
        half = width*.5*twist*(.72+.28*math.sin(math.pi*u))
        sections.append(((x+nx*half, y+ny*half),
                         (x-nx*half, y-ny*half), twist))
    # Draw a complete face for every interval. Near edge-on, the same
    # material becomes a thin line instead of changing into a dot.
    edge = _mix(color, (40, 30, 56), .39)
    for (a,b,n0), (d,e,n1) in zip(sections, sections[1:]):
        normal = (n0+n1)/2
        face = _material(color, normal, abs(normal))
        c.poly([a,d,e,b], face, opacity)
        c.line([a,d], edge, .43, opacity*.86)
        c.line([b,e], _mix(face, (255, 249, 225), .40), .43, opacity*.93)


def paint_confetti_burst(c: Effect, p: float, origin: Point, *, seed: int = 821,
                         palette: tuple[RGB, ...] = PAPER_COLORS) -> None:
    """A radial paper pop, followed by tumbling pieces and falling streamers.

    Use normalized clip time. The short leading flash establishes contact;
    paper pieces persist after the flash. No state from earlier frames is
    required. The palette and seed can be reused for other authored effects.
    """
    if p >= 1.:
        return
    time = .075 + .97*p
    # The first image already contains the released paper. These short
    # tapered marks disappear before the paper reaches its widest spread.
    pop = fade(p, .015, .20)
    if pop > .003:
        for i, part in enumerate(particles(seed+2, 9)):
            a = part.angle
            r = (24+13*p)*part.speed
            tip = (origin[0]+math.cos(a)*r, origin[1]+math.sin(a)*r)
            mid = (origin[0]+math.cos(a)*r*.43, origin[1]+math.sin(a)*r*.43)
            c.ribbon([origin, mid, tip], [0.5, 3.5, .12],
                     palette[i % len(palette)], pop*.86, core=(255, 250, 228), core_ratio=.40)
        c.glint(origin, 12*(1-.75*smoothstep(p/.20)), (255, 239, 181), pop*.9,
                angle=.28, aspect=.74)
    # Broadly spaced launch directions. All pieces use the same color for
    # their full lifetime; only the face orientation and opacity change.
    for i, part in enumerate(particles(seed+1, 8, angle=-.3)):
        age = time-part.delay
        if age <= 0:
            continue
        opacity = smoothstep(age/.075)*fade(p, .70-.15*part.tone, 1.)
        _streamer(c, origin, part, time, palette[(i*3+i//3) % len(palette)], opacity)
    for i, part in enumerate(particles(seed, 44)):
        age = time-part.delay
        if age <= 0:
            continue
        opacity = smoothstep(age/.055)*fade(p, .62+.17*part.tone, .93+.07*part.tone)
        # The variable speed fills the burst volume instead of forming a
        # hollow ring. A few pieces remain near the center as others fly out.
        speed = 258.*(.30+.70*part.tone)
        point = _position(origin, part, time, speed)
        _paper(c, point, part, age, i, palette[(i+int(part.tone*3)) % len(palette)], opacity)
