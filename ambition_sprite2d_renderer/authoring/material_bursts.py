"""Reusable material-specific flipbook painters.

All motion is evaluated from stable particle identities and normalized clip
age. The projection of a bending vane or page determines its actual shape and
visible face. Liquid surfaces use joined masks and coherent surface lighting;
soap bubbles use a transparent thin-film shell, not solid blue discs.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .array_curves import smoothstep_between as array_smooth
from .fx_motion import Effect, Particle, Point, RGB, fade, particles, polar, rgba, trajectory
from .rig import clamp, smoothstep, tube_outline


def mix(a: RGB, b: RGB, amount: float) -> RGB:
    t = clamp(amount)
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _rot(center: Point, angle: float, x: float, y: float) -> Point:
    co, si = math.cos(angle), math.sin(angle)
    return center[0] + x * co - y * si, center[1] + x * si + y * co


@dataclass(frozen=True)
class Flutter:
    center: Point
    angle: float
    facing: float
    bend: float
    opacity: float


def flutter(origin: Point, part: Particle, p: float, *, speed: float, gravity: float,
            airy: float) -> Flutter | None:
    """A fast launch gives way to slower fall and independent lateral flutter."""
    time = .14 + .96 * p
    age = time - part.delay * .65
    if age <= 0:
        return None
    # A wide speed distribution fills the burst volume. Shorter downward
    # launches leave space for the later fall, without a collision at the frame.
    launch = speed * (.29 + .71 * part.tone**.65) * (1 - .43 * max(0., math.sin(part.angle)))
    x, y = trajectory(origin, part, age + part.delay, launch, gravity, drag=4.9)
    sway = (1 - math.exp(-5 * age)) * math.sin(age * (10 + part.size * 2) + part.tone * math.tau)
    x += airy * sway
    y -= 8 * (1 - math.exp(-5 * age))
    y += airy * .25 * math.cos(age * 9 + part.angle) * smoothstep(age / .20)
    # Independent end-over-end and axial rotation. The signed width of the
    # projected surface distinguishes front, edge-on and reverse views.
    angle = part.angle + part.spin * 1.45 * age + .45 * math.sin(age * 9 + part.tone * 9)
    facing = math.cos(part.tone * math.tau + age * (4.0 + abs(part.spin) * 1.05))
    bend = math.sin(age * 11 + part.angle * 2)
    opacity = smoothstep(age / .07) * fade(p, .60 + .16 * part.tone, .93 + .07 * part.tone)
    return Flutter((x, y), angle, facing, bend, opacity)


# Light/dark pairs, from white down to pale fawn. A single burst can be
# recolored at author time without replacing its geometry or trajectories.
FEATHER_COLORS: tuple[RGB, ...] = ((255, 247, 226), (230, 231, 224), (252, 233, 193), (244, 240, 238))


def paint_feather(c: Effect, center: Point, length: float, width: float,
                  angle: float, facing: float, bend: float, color: RGB,
                  opacity: float, *, asymmetry: float = .24, downy: bool = False) -> None:
    """One curved rachis, asymmetric vanes, slanted barbs and a bare quill.

    Width is the total unprojected vane width; axial rotation changes that
    width and the lighting, but never changes the feather's root or tip.
    """
    if opacity <= .003:
        return
    projected = math.copysign(max(.12, abs(facing)**.72), facing)
    edge = mix(color, (64, 45, 51), .65)
    base = mix(color, (117, 92, 81), .34 if facing >= 0 else .55)
    lit = mix(color, (255, 255, 246), .48)
    dark = mix(base, (89, 72, 79), .25)
    def shaft(u: float) -> float:
        return width * (.14 * math.sin(math.pi * u) + .32 * bend * u * u)
    def at(u: float, v: float = 0.) -> Point:
        return _rot(center, angle, length * (u - .53), (shaft(u) + v) * projected)
    def half(u: float, side: int) -> float:
        t = clamp((u - .15) / .85)
        profile = math.sin(math.pi * t)**(.72 if downy else .57)
        return width * .5 * profile * (1 + side * asymmetry) * (1 - .16 * t)
    def rim(side: int):
        points = []
        for j in range(49):
            u = .15 + .85 * j / 48
            # A few separations in the vane, not a serrated sawblade. The
            # notch is largest toward the loose barbs near the quill.
            notch = .18 if (j in (9, 19, 29) or downy and j % 5 == 2) else 0.
            points.append(at(u, side * half(u, side) * (1 - notch)))
        return points
    upper, lower = rim(-1), rim(1)
    outline = upper + lower[::-1]
    c.paint.polygon(c.image, outline, fill=rgba(dark, opacity),
                    outline=rgba(edge, opacity), width=.70)
    spine = [at(.15 + .85 * j / 24) for j in range(25)]
    # Shade each connected vane separately; the near vane is brighter and
    # the reverse face exchanges their roles.
    c.poly(upper + spine[::-1], lit if facing >= 0 else base, opacity)
    c.poly(lower + spine[::-1], base if facing >= 0 else lit, opacity)
    if abs(facing) > .25:
        for side in (-1, 1):
            for j in range(8 if downy else 11):
                u = .19 + j * (.078 if downy else .057)
                v = min(.98, u + .14)
                a, b = at(u), at(v, side * half(v, side) * .94)
                mid = at(u + .065, side * half(u+.065, side) * .42)
                c.line([a, mid, b], mix(base, edge, .30), .42, opacity * (.45 if side == -1 else .64))
    # The thin tapered quill projects out of the vane's root; the rachis
    # persists even in the almost edge-on frames.
    c.ribbon([at(0), at(.16), at(.46), at(.78), at(.97)],
             [.52, .55, .38, .23, .03], edge, opacity, core=lit, core_ratio=.47)
    if downy and abs(facing) > .35:
        for side in (-1, 1):
            for j in range(3):
                u = .12 + j * .056
                c.line([at(u), at(u+.11, side * width * (.28+.07*j))], base, .45, opacity*.84)


def paint_feather_burst(c: Effect, p: float, origin: Point, *, seed: int = 601,
                        palette: tuple[RGB, ...] = FEATHER_COLORS) -> None:
    # Only the physical feathers: no magic aura, rays or attached shadow.
    for i, part in enumerate(particles(seed, 23, -.7)):
        pose = flutter(origin, part, p, speed=295., gravity=22., airy=5.6)
        if pose is None:
            continue
        downy = i % 4 == 0
        length = (12.5 if downy else 21.0) * part.size
        width = length * (.70 if downy else .45 + .07 * part.tone)
        paint_feather(c, pose.center, length, width, pose.angle, pose.facing,
                      pose.bend, palette[i % len(palette)], pose.opacity,
                      asymmetry=.15 if downy else .25, downy=downy)


PAPER_COLORS: tuple[RGB, ...] = ((251, 238, 207), (253, 249, 232), (232, 218, 185), (243, 234, 215))


def paint_page(c: Effect, pose: Flutter, length: float, width: float, color: RGB,
               *, torn: bool, printed: bool, index: int) -> None:
    """A flexible page, bent along its length and twisted across its width."""
    if pose.opacity <= .003:
        return
    def at(u: float, v: float) -> Point:
        # Vary projected width along the page: the paper can fold through
        # itself in projection, with adjacent strips exposing the back face.
        normal = pose.facing + .55 * pose.bend * u
        facing = math.copysign(max(.055, abs(normal)), normal)
        ripple = width * .19 * pose.bend * (u*u-.35)
        return _rot(pose.center, pose.angle, u * length*.5, v * width*.5*facing + ripple)
    def edge_v(u: float, side: int) -> float:
        if not torn:
            return float(side)
        return side * (1 - .18*(.5+.5*math.sin(u*13+index+side)))
    steps = [(-1 + 2*j/14) for j in range(15)]
    dark = mix(color, (62, 49, 55), .67)
    for j, (u, v) in enumerate(zip(steps, steps[1:])):
        normal = pose.facing + .55*pose.bend*(u+v)/2
        face = mix(color, (117, 99, 88), .30 if normal < 0 else .09)
        face = mix(face, (255, 255, 249), .20 + .16*math.cos((u+v)*1.8 + pose.bend))
        corners = [at(u, edge_v(u,-1)), at(v, edge_v(v,-1)), at(v,edge_v(v,1)), at(u,edge_v(u,1))]
        c.poly(corners, face, pose.opacity)
    for side in (-1, 1):
        c.line([at(u, edge_v(u,side)) for u in steps], dark, .55, pose.opacity)
    for u in (-1., 1.):
        c.line([at(u,edge_v(u,-1)),at(u,edge_v(u,1))], dark, .55, pose.opacity)
    if abs(pose.facing) > .27:
        if printed:
            # A title and three interrupted ruled lines. These are marks on
            # the paper, not floating glyphs that survive edge-on rotation.
            for k, u in enumerate((-.67,-.28,.06,.40,.68)):
                if pose.facing + .55*pose.bend*u < .12:
                    continue
                end = (.35,.70,.52,.68,.05)[k]
                c.line([at(u,-.68), at(u,end)], dark, .62 if k==0 else .43, pose.opacity*.78)
        if not torn:
            corner = [at(.64,.99),at(1.,.55),at(1.,1.)]
            c.poly(corner, mix(color,(157,129,99),.30), pose.opacity)
            c.line(corner[:2], dark, .50, pose.opacity*.76)


def paint_paper_burst(c: Effect, p: float, origin: Point, *, seed: int = 606) -> None:
    for i, part in enumerate(particles(seed, 18, -.5)):
        pose = flutter(origin, part, p, speed=286., gravity=26., airy=4.7)
        if pose is None:
            continue
        torn = i % 3 == 0
        length = (9.5 if torn else 18.) * part.size
        width = length * (.58 if torn else .72)
        paint_page(c, pose, length, width, PAPER_COLORS[i % len(PAPER_COLORS)],
                   torn=torn, printed=not torn, index=i)


# Analytic thin-film material. Local raster patches avoid touching the entire
# effect canvas for every bubble. A weak interior transmission tint leaves the
# background readable, while the rim changes hue with viewing angle.
FILM = ((126, 221, 237), (192, 151, 242), (248, 169, 202), (155, 242, 210))


def paint_bubble(c: Effect, center: Point, radius: float, opacity: float,
                 *, phase: float, stretch: float = 1.) -> None:
    if opacity <= .003 or radius < .45:
        return
    s = c.scale
    x0 = max(0, math.floor((center[0] - radius - 1)*s))
    y0 = max(0, math.floor((center[1] - radius*stretch - 1)*s))
    x1 = min(c.image.width, math.ceil((center[0]+radius+1)*s))
    y1 = min(c.image.height, math.ceil((center[1]+radius*stretch+1)*s))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1,x0:x1].astype(np.float32)
    x = ((xx+.5)/s-center[0])/radius
    y = ((yy+.5)/s-center[1])/(radius*stretch)
    d = np.hypot(x,y)
    a = np.arctan2(y,x)
    inside = 1-array_smooth(1-.32/radius, 1+.32/radius, d)
    rim = array_smooth(.68, .96, d)
    # Angle-dependent interference colors and two reflected light sources.
    wave = (a + phase*.28 + .8*np.sin(3*a+phase*.3)) * 1.15
    rgb = np.stack((184+56*np.sin(wave+1.6), 204+45*np.sin(wave-.6), 225+27*np.sin(wave+2.8)), axis=-1)
    sheen = np.exp(-((x+.39)**2/.055+(y+.49)**2/.017))*.87
    glint = np.exp(-((x+.57)**2/.010+(y+.32)**2/.012))*.72
    lower = np.exp(-((x-.31)**2/.085+(y-.67)**2/.009))*.43
    highlight = np.clip(sheen+glint+lower,0,1)
    rgb = rgb*(1-highlight[...,None])+255*highlight[...,None]
    rim_light = .53+.34*(.5+.5*np.cos(a+2.2))
    alpha = inside * opacity * np.clip(.025 + rim*rim_light + highlight*.91, 0, 1)
    out = np.empty((*d.shape,4), np.uint8)
    out[...,:3] = np.clip(rgb,0,255).astype(np.uint8)
    out[...,3] = np.round(255*alpha).astype(np.uint8)
    c.image.alpha_composite(Image.fromarray(out), (x0,y0))


def paint_bubble_burst(c: Effect, p: float, origin: Point, *, seed: int = 602) -> None:
    for i, part in enumerate(particles(seed, 21, -.6)):
        age = .17 + .93*p - part.delay*.75
        if age <= 0:
            continue
        speed = 222*(.28+.72*part.tone**.65)*(1-.28*max(0.,math.sin(part.angle)))
        x,y = trajectory(origin,part,age+part.delay,speed,gravity=-6.,drag=4.3)
        y -= 5*(1-math.exp(-3*age))
        x += 3.4*math.sin(age*7+part.tone*math.tau)*smoothstep(age/.2)
        radius = (3.5 + (7.0 if i%4==0 else 3.5)*part.size)*(.65+.35*smoothstep(age/.17))
        pop_at = .32 + .54*(.5+.5*math.sin(i*2.17+1.2))
        if p < pop_at:
            paint_bubble(c,(x,y),radius,.90*smoothstep(age/.09),phase=part.tone*math.tau+p*2,
                         stretch=1+.075*math.sin(age*7+part.angle))
        elif p < pop_at+.14:
            q=clamp((p-pop_at)/.14)
            opacity=fade(q,.04)
            # The membrane recoils into short curling arcs, then breaks into
            # tiny droplets. Different bubbles pop at different times.
            for j in range(3):
                a = part.angle+j*math.tau/3+q*.8
                c.arc((x,y),radius*(1+.36*q),a,.78*(1-q)+.1,
                      max(.45,.95*(1-q)),FILM[(i+j)%len(FILM)],opacity*.86)
                pt=polar((x,y),a,radius*(.85+.75*q))
                c.ellipse(pt,.9*(1-.5*q),.72*(1-.5*q),(220,252,255),opacity*.78)


@dataclass(frozen=True)
class LiquidMaterial:
    dark: RGB
    middle: RGB
    light: RGB
    shine: RGB


INK = LiquidMaterial((6, 8, 14), (27, 32, 43), (78, 92, 110), (206, 225, 241))
PIGMENTS = (
    LiquidMaterial((111, 15, 44), (220, 34, 83), (255, 111, 145), (255, 223, 223)),
    LiquidMaterial((138, 66, 12), (246, 154, 24), (255, 221, 93), (255, 250, 201)),
    LiquidMaterial((12, 68, 115), (21, 155, 209), (108, 225, 246), (220, 255, 255)),
    LiquidMaterial((77, 25, 115), (151, 63, 210), (218, 160, 249), (250, 222, 255)),
)


class LiquidSurface:
    """Render connected liquid geometry with a rounded edge and curved folds."""

    def __init__(self, effect: Effect):
        self.effect = effect
        self.mask = Image.new('L', effect.image.size)
        self.draw = ImageDraw.Draw(self.mask)
        self.ridges = Image.new('L', effect.image.size)
        self.ridge_draw = ImageDraw.Draw(self.ridges)

    def _pixels(self, points):
        s = self.effect.scale
        return [(round(x*s), round(y*s)) for x, y in points]

    def poly(self, points, value=255):
        self.draw.polygon(self._pixels(points), fill=value)

    def drop(self, center: Point, rx: float, ry: float, angle: float = 0., *, taper=0.):
        if min(rx, ry) <= .05:
            return
        # The front is round. The tail narrows along the velocity axis.
        self.poly([_rot(center, angle, rx*math.cos(a),
                        ry*math.sin(a)*(1-taper*max(0., -math.cos(a))))
                   for a in (i*math.tau/40 for i in range(40))])

    def ribbon(self, points, radii):
        self.poly(tube_outline(points, radii))
        self.drop(points[-1], radii[-1], radii[-1])

    def fold(self, points, width: float, strength: float):
        """Mark a raised fold on the same surface, not a separate white line."""
        self.ridge_draw.line(self._pixels(points), fill=round(255*strength),
                             width=max(1, round(width*self.effect.scale)), joint='curve')

    def finish(self, material: LiquidMaterial, opacity: float, *, depth=1.):
        if opacity <= .003 or not self.mask.getbbox():
            return
        s = self.effect.scale
        a = np.asarray(self.mask.filter(ImageFilter.GaussianBlur(.38*s)), dtype=np.float32)/255
        broad = np.asarray(self.mask.filter(ImageFilter.GaussianBlur(2.1*s)), dtype=np.float32)/255
        folds = np.asarray(self.ridges.filter(ImageFilter.GaussianBlur(1.5*s)), dtype=np.float32)/255
        # Coherent elevation from the actual mask and fold paths. The
        # large-scale slope lights the surface, the sharper slope lights
        # the meniscus. Transparent tears stay transparent.
        height = broad*.81 + folds*.75
        dy, dx = np.gradient(height)
        n = np.hypot(dx, dy)+.008/s
        lambert = np.clip(.52+.48*(.56*dx+.83*dy)/n, 0, 1)
        volume = np.clip(.20+.49*lambert+.20*broad+.18*folds,0,1)
        volume *= .63+.37*array_smooth(.28,.85,a)
        low, mid, high = map(np.asarray, (material.dark, material.middle, material.light))
        k = np.clip(volume*2,0,1)[...,None]
        rgb = low*(1-k)+mid*k
        k = np.clip(volume*2-1,0,1)[...,None]
        rgb = rgb*(1-k)+high*k
        # Small directional wet glints along the rounded lip and fold crests.
        lip = array_smooth(.78,.985,lambert)*array_smooth(.35,.67,broad)*(1-array_smooth(.76,.95,broad))
        ridge = array_smooth(.58,.91,lambert)*array_smooth(.13,.57,folds)*.83
        # Finer curvature resolves small wet beads that are too narrow to
        # produce a broad surface normal at the scale of a sheet.
        fine = np.asarray(self.mask.filter(ImageFilter.GaussianBlur(.88*s)), dtype=np.float32)/255
        fy, fx = np.gradient(fine)
        fn = np.hypot(fx, fy)+.012/s
        reflected = np.clip(.5+.5*(.56*fx+.83*fy)/fn, 0, 1)
        bead = array_smooth(.84,.98,reflected)*array_smooth(.42,.65,fine)*(1-array_smooth(.76,.93,fine))
        bead *= (1-array_smooth(.50,.82,broad))
        spec = np.maximum(np.maximum(lip*.85,ridge), bead*.79)[...,None]
        rgb = (rgb*(1-spec)+np.asarray(material.shine)*spec)*depth
        self.effect.field(rgb, array_smooth(.26,.74,a)*opacity)


def _curve(points: tuple[Point, ...], subdivisions=5) -> list[Point]:
    """Cubic Catmull-Rom interpolation of an open rim or fold."""
    out = []
    for i in range(len(points)-1):
        a, b, c, d = (points[max(0,i-1)],points[i],points[i+1],points[min(len(points)-1,i+2)])
        for j in range(subdivisions):
            t = j/subdivisions
            out.append(tuple(.5*((2*y)+(-x+z)*t+(2*x-5*y+4*z-w)*t*t+
                                      (-x+3*y-3*z+w)*t*t*t) for x,y,z,w in zip(a,b,c,d)))
    return out+[points[-1]]


@dataclass(frozen=True)
class CrownSheet:
    # The open crest is described in local coordinates at maximum extension.
    # The base is a narrow curved strip at the contact plane.
    rim: tuple[Point, ...]
    root: tuple[float, float]
    delay: float = 0.
    height: float = 1.
    curl: float = 0.
    depth: float = 1.

    def envelope(self, p: float, viscous: bool) -> tuple[float, float]:
        t = max(0., p+.055-self.delay)
        spread = .28+.72*(1-math.exp(-10*t))
        peak = .25 if viscous else .19
        # Rapid ascent followed by collapse. Paint retains a lifted sheet
        # longer than ink, which tears into free droplets sooner.
        up = smoothstep(t/peak)
        down = fade(t, peak+.035, .65 if viscous else .53)
        return spread, (.12+.88*up)*down*self.height

    def point(self, origin: Point, rim: Point, u: float, v: float, p: float,
              viscous: bool) -> Point:
        sx, sy = self.envelope(p, viscous)
        root_x = self.root[0]+(self.root[1]-self.root[0])*u
        x, y = rim
        t=max(0., p+.055-self.delay)
        bend = self.curl*math.sin(math.pi*v)*sy*(.55+.45*math.sin(math.pi*u))
        # A travelling fold crosses the unsupported lip. Root motion stays
        # fixed to the contact surface. The phase lag across the sheet makes
        # different parts of the crest retract at different times.
        ripple=math.sin(12*u-16*t+self.curl*.17)
        swing=sy*v*v*(.065*abs(y)*ripple + .045*y*math.sin(7*t+self.curl))
        stretch=1+.085*v*v*math.sin(11*u-12*t+self.curl*.1)
        return (origin[0]+sx*(root_x+(x-root_x)*v+bend)+swing,
                origin[1]+sy*y*v*stretch + 1.7*(1-v)*math.sin(math.pi*u))

    def crest(self, origin: Point, p: float, viscous: bool) -> list[Point]:
        rim = _curve(self.rim)
        return [self.point(origin, pt, i/(len(rim)-1), 1., p, viscous) for i,pt in enumerate(rim)]


# Each sheet has a different raised, scalloped lip and a different curvature.
# Rear and front surfaces overlap at the impact point, not as a row of blobs.
INK_CROWN = (
    CrownSheet(((-51,-12),(-41,-19),(-46,-40),(-35,-31),(-29,-40),
                (-23,-65),(-17,-52),(-18,-38),(-8,-42),(-2,-28),(8,-12)),
               (-26,5), .0, 1., -5., .76),
    CrownSheet(((-19,-15),(-14,-30),(-8,-38),(-3,-69),(5,-59),(6,-37),
                (14,-43),(22,-56),(26,-43),(27,-27),(43,-40),(49,-30),(51,-13)),
               (-12,26), .025, 1., 6., 1.),
    CrownSheet(((-49,-5),(-38,-14),(-29,-9),(-21,-27),(-14,-16),(-4,-12),
                (5,-23),(13,-13),(24,-18),(34,-10),(49,-6)),
               (-36,36), .055, .83, -4., .92),
)

PAINT_CROWN = (
    CrownSheet(((-50,-10),(-43,-25),(-46,-42),(-35,-34),(-28,-48),(-20,-61),
                (-14,-54),(-17,-33),(-5,-23),(9,-12)),(-31,8),0.,1.,-7.,.91),
    CrownSheet(((-25,-13),(-20,-34),(-12,-38),(-12,-60),(-4,-71),(5,-57),
                (1,-43),(12,-39),(17,-49),(24,-36),(22,-15)),(-18,15),.018,1.,5.,1.),
    CrownSheet(((-6,-10),(-1,-26),(10,-34),(17,-53),(23,-60),(29,-48),
                (21,-30),(36,-35),(46,-45),(51,-31),(44,-19),(51,-10)),(-7,32),.038,1.,9.,1.),
    CrownSheet(((-49,-5),(-36,-12),(-26,-22),(-18,-18),(-9,-30),(-2,-24),
                (0,-12),(12,-17),(19,-25),(25,-18),(38,-9),(47,-6)),(-32,34),.062,.9,-5.,1.),
)


def _pool(surface: LiquidSurface, origin: Point, p: float, center: float, width: float,
          *, phase: float):
    # Thin paint spreads along the contact plane. A changing irregular
    # perimeter and several small spill tongues avoid a perfect ellipse.
    spread=.40+.60*(1-math.exp(-8*(p+.06)))
    h=2.4+2.0*fade(p,.21,.67)
    pts=[]
    for i in range(80):
        a=i*math.tau/80
        irregular=1+.15*math.sin(5*a+phase)+.075*math.sin(9*a-phase)
        pts.append((origin[0]+(center+width*math.cos(a)*irregular)*spread,
                    origin[1]+h*math.sin(a)*irregular+1.4))
    surface.poly(pts)
    surface.fold([(origin[0]+spread*(center+width*x),origin[1]-.8+.55*math.sin(x*8+phase))
                  for x in (-.68,-.44,-.19,.10,.32,.56)],.9,.50)


def _draw_crown(surface: LiquidSurface, sheet: CrownSheet, origin: Point, p: float,
                viscous: bool, index: int):
    sx,sy=sheet.envelope(p,viscous)
    if sy<.035:
        return
    rim = _curve(sheet.rim)
    samples = [(pt,i/(len(rim)-1)) for i,pt in enumerate(rim)]
    def at(pt,u,v):
        return sheet.point(origin,pt,u,v,p,viscous)
    crest=[at(pt,u,1.) for pt,u in samples]
    base=[at(pt,u,0.) for pt,u in samples]
    # Short curved edges join the lip to the base, while the lip itself
    # provides the long fingers and deep valleys of the moving liquid sheet.
    side1=[at(*samples[-1],v/12) for v in range(11,-1,-1)]
    side0=[at(*samples[0],v/12) for v in range(1,12)]
    surface.poly(crest+side1+base[::-1]+side0)
    # Open holes in the thinning sheet. They grow before the lip tears.
    tear=smoothstep((p-.15-sheet.delay)/.18)*fade(p,.40,.58)
    for k,(u,v) in enumerate(((.23,.79),(.58,.77),(.80,.84))):
        if (k+index)%3==2 or tear<.07:
            continue
        pts=[]
        rx=(.027+.021*k)*tear
        ry=(.035+.045*k)*tear
        for j in range(32):
            a=j*math.tau/32
            uu=min(.98,max(.02,u+rx*math.cos(a)))
            ii=round(uu*(len(rim)-1))
            vv=v+ry*math.sin(a)*(1+.19*math.cos(3*a+index))
            pts.append(at(rim[ii],uu,vv))
        surface.poly(pts,0)
    # Shaded fluid folds emerge from the same projected coordinates as
    # the sheet. The outer fold follows a portion of the irregular lip.
    for k in range(3):
        start=.08+k*.28
        end=min(.96,start+.19)
        section=[at(pt,u,.66+.09*math.sin(u*11+index)) for pt,u in samples if start<=u<=end]
        if len(section)>1:
            surface.fold(section,1.3+1.4*sy,.69+.10*(k%2))
    for u in (.19,.45,.72):
        j=round(u*(len(rim)-1)); pt=rim[j]
        path=[at(pt,u,v) for v in (.12,.27,.43,.58,.72)]
        surface.fold(path,1.0+1.9*sy,.45)


def _drop_at(surface: LiquidSurface, center: Point, velocity: Point, radius: float,
             origin: Point, *, taper: float):
    # A descending drop merges into the thin contact pool rather than
    # abruptly vanishing at the ground. The launch geometry constrains the
    # horizontal reach; do not silently discard particles at frame edges.
    radius *= fade(center[1]-origin[1], -1.0, 4.5) if velocity[1]>0 else 1.
    if radius <= .05:
        return
    speed=math.hypot(*velocity)
    elongation=1+.85*min(1.,speed/170)
    surface.drop(center,radius*elongation,radius,math.atan2(velocity[1],velocity[0]),taper=taper)


def _spray(surface: LiquidSurface, p: float, origin: Point, index: int, paint: bool):
    # Ballistic droplets from the initial impact. Depth and speed vary
    # throughout the volume rather than forming one circular particle ring.
    seed=910+index if paint else 944
    for i, part in enumerate(particles(seed, 10 if paint else 32, -math.pi/2, 2.98)):
        age=p+.085-part.delay*.52
        if age<=0:
            continue
        power=(.33+.67*part.tone**.65)*part.speed
        vx=math.cos(part.angle)*145*power
        vy=math.sin(part.angle)*315*power
        drag=2.7
        gravity=109 if paint else 121
        travel=(1-math.exp(-drag*age))/drag
        x=origin[0]+vx*travel
        y=origin[1]+vy*travel+gravity*age*age
        vel=(vx*math.exp(-drag*age),vy*math.exp(-drag*age)+2*gravity*age)
        r=(.9+(2.1 if paint else 1.55)*part.size)*(1-.20*p)
        _drop_at(surface,(x,y),vel,r,origin,taper=.37)


def _shed(surface: LiquidSurface, sheet: CrownSheet, p: float, origin: Point, index: int, paint: bool):
    # Detach beads from actual points on the rising crest. Their paths
    # begin at the sheet at their release time, not at a new arbitrary origin.
    for i, u in enumerate((.11,.29,.43,.57,.74,.89)):
        t0=.16+sheet.delay+.032*((i+2*index)%5)
        age=p-t0
        if age<0:
            continue
        rim=sheet.crest(origin,t0,paint)
        pos=rim[round(u*(len(rim)-1))]
        later=sheet.crest(origin,t0+.002,paint)[round(u*(len(rim)-1))]
        vx=(later[0]-pos[0])/.002 + (pos[0]-origin[0])*.67
        vy=min(-5., (later[1]-pos[1])/.002*.42) - (8+6*(i%3))
        # Avoid excessively fast secondary jets during the initial rise.
        vx=max(-45.,min(45.,vx)); vy=max(-63.,vy)
        vx*=max(.20,1-abs(pos[0]-origin[0])/58.)
        drag=3.2
        t=(1-math.exp(-drag*age))/drag
        g=95.
        center=(pos[0]+vx*t,pos[1]+vy*t+g*age*age)
        velocity=(vx*math.exp(-drag*age),vy*math.exp(-drag*age)+2*g*age)
        r=(1.1+.37*((i+index)%4))*(1-.30*age)
        _drop_at(surface,center,velocity,r,origin,taper=.42)


def paint_liquid_splash(c: Effect, p: float, origin: Point, *, paint: bool = False,
                        pigments: tuple[LiquidMaterial, ...] = PIGMENTS) -> None:
    """An impact unfolds into curved liquid sheets, torn rims and free spray.

    The same construction handles ink and paint. Paint uses a longer sheet
    lifetime and different pigments; ink has a darker, faster wet material.
    Pass one pigment to make a monochrome paint splash without new geometry.
    """
    if paint and not pigments:
        raise ValueError('paint requires at least one pigment')
    # Composite the entire material event before fading it. Overlapping
    # sheets should remain opaque relative to one another as they disappear.
    work=Effect(c.size,c.scale)
    sheets=PAINT_CROWN if paint else INK_CROWN
    materials=tuple(pigments[i%len(pigments)] for i in range(len(sheets))) if paint else (INK,)*len(sheets)
    for i, (sheet, material) in enumerate(zip(sheets, materials)):
        surface=LiquidSurface(work)
        if paint:
            _pool(surface,origin,p,(-25.,-7.,20.,7.)[i],(22.,20.,25.,32.)[i],phase=i*1.5)
        elif i==0:
            _pool(surface,origin,p,0.,44.,phase=.5)
        _draw_crown(surface,sheet,origin,p,paint,i)
        _shed(surface,sheet,p,origin,i,paint)
        if paint or i==1:
            _spray(surface,p,origin,i,paint)
        surface.finish(material,1.,depth=sheet.depth)
    opacity=fade(p,.57,.98)
    work.image.putalpha(work.image.getchannel('A').point(lambda a: round(a*opacity)))
    c.image.alpha_composite(work.image)


# Musical notation is drawn from geometry, including genuinely separate
# noteheads and stems, rather than a crossed pair of circles and lines.
MUSIC_COLORS = ((255, 204, 91), (111, 232, 246), (231, 142, 244), (255, 151, 142))


def paint_note(c: Effect, center: Point, size: float, angle: float, color: RGB,
               opacity: float, kind: int) -> None:
    if opacity <= .003:
        return
    def at(x,y): return _rot(center, angle,x*size,y*size)
    edge=mix(color,(43,29,66),.68); light=mix(color,(255,255,238),.56)
    def head(x,y):
        pts=[at(x+3.4*math.cos(a)+.65*math.sin(a),y+2.45*math.sin(a)-.65*math.cos(a)) for a in [i*math.tau/30 for i in range(30)]]
        c.paint.polygon(c.image,pts,fill=rgba(color,opacity),outline=rgba(edge,opacity),width=.65)
        c.line([at(x-1.65,y-.5),at(x+.85,y-1.15)],light,.70*size,opacity*.9)
    def stem(x,y,top):
        c.line([at(x+2.6,y),at(x+2.6,top)],edge,2.15*size,opacity)
        c.line([at(x+2.6,y),at(x+2.6,top)],color,1.20*size,opacity)
    if kind==2:
        # Beamed eighth-note pair, stems attach to each head's right side.
        head(-4,5); head(4,3); stem(-4,5,-7); stem(4,3,-9)
        c.poly([at(-1.4,-7.4),at(6.6,-9.4),at(6.6,-6.8),at(-1.4,-4.8)],edge,opacity)
        c.line([at(-1.1,-6.7),at(6.1,-8.4)],color,1.35*size,opacity)
    else:
        head(-1.5,5); stem(-1.5,5,-8)
        if kind==1:
            path=[at(1.1,-8),at(3.1,-5.4),at(6,-3.7),at(5.4,-.4),at(3.6,1.1)]
            c.ribbon(path,[1.1*size,1.3*size,1.0*size,.65*size,.04],color,opacity,core=light,core_ratio=.28)


def paint_music_burst(c: Effect, p: float, origin: Point, *, seed: int = 607) -> None:
    # Three successive compression fronts travel at different offsets. They
    # taper and fade before the notes finish drifting, preserving a musical
    # rather than explosive timing.
    for j in range(3):
        age=p+.09-j*.13
        if not 0<age<.7:
            continue
        r=7+59*age
        for i in range(3):
            c.arc(origin,r,-2.9+i*2.09+.27*j,1.48,2.1*(1-age/.7),
                  MUSIC_COLORS[(i+j)%4],.65*fade(age,.15,.7),aspect=.86,core=(255,243,203),ripple=.65)
    for i, part in enumerate(particles(seed,10,-.5)):
        age=p+.16-part.delay*.75
        if age<=0:
            continue
        speed=241*(.32+.68*part.tone**.65)
        x,y=trajectory(origin,part,age+part.delay,speed,gravity=-7,drag=4.7)
        y-=5*(1-math.exp(-4*age))
        x+=2.6*math.sin(age*7+part.tone*math.tau)*smoothstep(age/.16)
        opacity=smoothstep(age/.08)*fade(p,.58+.12*part.tone)
        angle=.32*math.cos(part.angle)+.34*math.sin(age*7+part.angle)
        size=(.72+.50*part.size)*(1-.14*p)
        paint_note(c,(x,y),size,angle,MUSIC_COLORS[i%4],opacity,i%3)
