"""Local-space VFX primitives for sampled flipbooks.

Clouds use a shared scalar density field, not overlapping outlined discs.
Velocity streaks, ribbons and waves use the same sampled path for all of their
color bands. Particle parameters stay constant throughout a clip. The caller
specifies the motion, material, palette, origin and lifetime of each effect.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random

import numpy as np
from PIL import Image

from .array_curves import smoothstep_between as array_smooth
from .overlay_paint import OverlayPainter
from .rig import clamp, ease_out_cubic, lerp, smoothstep, tube_outline
from ..core.draw import resize_transparent_sprite

Point = tuple[float, float]
RGB = tuple[int, int, int]
WHITE = (255, 253, 235)
CREAM = (255, 226, 155)
GOLD = (255, 180, 55)
ORANGE = (240, 91, 37)
RED = (173, 41, 37)
CYAN = (106, 238, 255)
BLUE = (58, 117, 213)
VIOLET = (135, 85, 216)
PINK = (255, 139, 218)

# Dark to light, for shading within each density field.
DUST = ((67, 54, 66), (120, 104, 111), (182, 163, 154), (243, 224, 199))
SMOKE = ((34, 29, 42), (69, 62, 79), (119, 112, 130), (183, 177, 184))
STEAM = ((80, 104, 129), (138, 176, 192), (207, 230, 229), (250, 255, 247))
POISON = ((31, 63, 49), (61, 117, 53), (136, 192, 55), (223, 244, 115))
MAGIC = ((46, 36, 94), (95, 69, 168), (160, 121, 222), (226, 198, 253))
SAND = ((103, 65, 44), (168, 117, 66), (220, 177, 101), (254, 232, 171))
ASH = ((36, 27, 36), (79, 53, 61), (130, 91, 83), (190, 144, 112))
FIRE = ((105, 27, 39), (208, 48, 29), (255, 112, 29), (255, 204, 59), (255, 247, 176), WHITE)


def fade(t: float, start: float = .48, end: float = 1.) -> float:
    return 1. - smoothstep((t - start) / (end - start))


def polar(origin: Point, angle: float, radius: float, aspect: float = 1.) -> Point:
    return origin[0] + radius * math.cos(angle), origin[1] + radius * math.sin(angle) * aspect


def rgba(color: RGB, opacity: float = 1.) -> tuple[int, int, int, int]:
    return (*color, round(255 * clamp(opacity)))


@dataclass(frozen=True)
class Billow:
    center: Point
    rx: float
    ry: float
    weight: float = 1.


@lru_cache(maxsize=8)
def _grid(size: tuple[int, int], scale: int):
    # The grid has the same pixel-center convention for every frame.
    y, x = np.mgrid[:size[1] * scale, :size[0] * scale].astype(np.float32)
    return (x + .5) / scale, (y + .5) / scale


def density(size: tuple[int, int], scale: int, billows: list[Billow], phase: float, detail: float):
    """Sample connected billows with coherent, periodic coordinate distortion.

    The phase is in radians. The fixed spatial frequencies produce rolling
    folds at the silhouette. No new noise is sampled between frames.
    """
    x, y = _grid(size, scale)
    xx = x + detail * (np.sin(.21 * y + phase) + .42 * np.sin(.37 * x - .26 * y - 2 * phase))
    yy = y + detail * (np.sin(.19 * x - phase + .6) + .43 * np.sin(.41 * y + .23 * x + 2 * phase))
    mass = np.zeros_like(x)
    peak = np.zeros_like(x)
    for b in billows:
        r2 = ((xx - b.center[0]) / max(.5, b.rx)) ** 2 + ((yy - b.center[1]) / max(.5, b.ry)) ** 2
        lobe = b.weight * np.exp(-2.4 * r2)
        mass += lobe
        peak += lobe**4
    # A smooth maximum joins the billows without hard seams at overlaps.
    return .87 * peak**.25 + .13 * mass


@lru_cache(maxsize=1)
def _noise_tile(cells: int = 32):
    """One fixed lattice of random heights that repeats at its edges."""
    return np.random.default_rng(7919).random((cells, cells), dtype=np.float32)


def _value_noise(u, v):
    tile = _noise_tile()
    n = tile.shape[0]
    iu, iv = np.floor(u).astype(np.intp), np.floor(v).astype(np.intp)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    at = lambda a, b: tile[b % n, a % n]
    top = at(iu, iv) * (1 - fu) + at(iu + 1, iv) * fu
    low = at(iu, iv + 1) * (1 - fu) + at(iu + 1, iv + 1) * fu
    return top * (1 - fv) + low * fv


def folds(x, y, cell: float, phase: float, octaves: int = 3):
    """Rounded billows with creases between them, in ``0..1``.

    The field is fixed and only rolls around a small circle with ``phase``
    (radians), so a clip shows one volume turning over and a loop closes.
    ``cell`` is the size of the largest fold.
    """
    total = np.zeros_like(x)
    weight = 0.
    for octave, share in enumerate((.50, .30, .20)[:octaves]):
        step = 2.05**octave / max(.8, cell)
        reach = .26 + .10 * octave
        n = _value_noise(x * step + 5.3 * octave + reach * math.cos(phase + octave),
                         y * step + 2.7 * octave + reach * math.sin(phase + octave))
        total += share * (1 - np.abs(2 * n - 1))
        weight += share
    return total / weight


def _palette(values, colors: tuple[RGB, ...]):
    """Paint broad material bands with a narrow transition between bands."""
    bands = np.clip(values, 0, 1) * (len(colors) - 1)
    index = np.minimum(bands.astype(np.intp), len(colors) - 2)
    frac = array_smooth(.03, .97, bands - index)[..., None]
    palette = np.asarray(colors, dtype=np.float32)
    return palette[index] * (1 - frac) + palette[index + 1] * frac


class Effect:
    """Composite field and vector layers with the shared overlay painter."""

    def __init__(self, size: tuple[int, int], scale: int = 2):
        self.size = size
        self.scale = scale
        self.image = Image.new('RGBA', (size[0] * scale, size[1] * scale))
        self.paint = OverlayPainter(scale)

    def poly(self, points, color: RGB, alpha=1.):
        if alpha > .003 and len(points) >= 3:
            self.paint.polygon(self.image, points, fill=rgba(color, alpha))

    def line(self, points, color: RGB, width=1., alpha=1.):
        if alpha > .003 and len(points) >= 2:
            self.paint.line(self.image, points, fill=rgba(color, alpha), width=width)

    def ellipse(self, center: Point, rx, ry, color: RGB, alpha=1.):
        if alpha > .003 and min(rx, ry) > 0:
            x, y = center
            self.paint.ellipse(self.image, (x-rx, y-ry, x+rx, y+ry), fill=rgba(color, alpha))

    def field(self, rgb, alpha):
        pixels = np.empty((*alpha.shape, 4), np.uint8)
        pixels[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        pixels[..., 3] = np.round(255 * np.clip(alpha, 0, 1)).astype(np.uint8)
        self.image.alpha_composite(Image.fromarray(pixels))

    def cloud(self, billows: list[Billow], palette=SMOKE, *, phase=0., detail=1.8,
              opacity=1., threshold=.15, softness=.10, ground=None, heat=None, texture=1.):
        """Shade the front surface of a density field.

        `heat` selects an emissive palette instead of incident light. `ground`
        constrains actual dust or liquid to the surface. No contact shadow is
        generated. `texture` is how much the billows break up the surface: 0 is
        a smooth liquid. Return the density so a caller can inspect the same
        field.
        """
        if not billows or opacity <= .003:
            return None
        m = density(self.size, self.scale, billows, phase, detail)
        x, y = _grid(self.size, self.scale)
        smooth_mass = lit = m
        if texture > 0:
            size = sum(min(b.rx, b.ry) for b in billows) / len(billows)
            curl = folds(x, y, 1.15 * size, phase)
            # Light the large billows only: the fine folds tear the rim, and
            # shaded they turn smoke into rock.
            lit = m * (1 + .55 * texture * (folds(x, y, 1.5 * size, phase, 1) - .5))
            # The thin rim breaks up most; a dense middle only creases.
            thin = 1 - array_smooth(threshold, threshold + .55, m)
            m = m * (1 + texture * (.85 + .75 * thin) * (curl - .56))
            if heat is None:
                # Smoke thins into the air: it tears open along its creases as
                # it fades, and its rim lets the background through.
                torn = texture * (1 - clamp(opacity))
                threshold += .34 * torn
                softness += .26 * texture
                opacity = opacity ** (1 - .45 * texture)
            else:
                softness += .04 * texture
        alpha = array_smooth(threshold, threshold + softness, m) * opacity
        if ground is not None:
            alpha *= 1 - array_smooth(ground - 1.2, ground + .2, y)
        # The gradient approximates the normal of the visible density surface.
        dy, dx = np.gradient(lit)
        normal = np.sqrt(dx * dx + dy * dy + (.0010 + .0030 * texture) / self.scale**2)
        light = np.clip(.55 + .43 * (dx * .48 + dy * .88) / normal, 0, 1)
        if heat is None:
            value = .43 * light + .57 * np.clip((.7 * lit + .3 * m) * 1.05, 0, 1)
            # Darker material at the thin boundary, not a separate outline.
            value *= .76 + .24 * array_smooth(threshold, threshold + .14, m)
        else:
            waves = .10 * np.sin(x * .22 + y * .18 + phase) + .055 * np.sin(y * .37 - x * .30 - phase)
            value = np.clip((m - threshold) * 1.24 + heat + waves + .12 * light, 0, 1)
        self.field(_palette(value, palette), alpha)
        return smooth_mass

    def glow(self, center: Point, radius, color: RGB, alpha=.3, aspect=1.):
        if alpha <= .003 or radius <= 0:
            return
        x, y = _grid(self.size, self.scale)
        d2 = ((x-center[0])/radius)**2 + ((y-center[1])/(radius*aspect))**2
        a = np.maximum(0, np.exp(-4.5*d2)-math.exp(-4.5)) * alpha
        self.field(color, a)

    def starburst(self, origin: Point, radius: float, colors: tuple[RGB, ...], *, seed=0,
                  rays=9, opened=0., alpha=1., axis: float | None = None, reach=.6):
        """A flash of uneven rays, hot in the middle and coloured at the tips.

        `opened` (0..1) empties it from the middle outward, so it goes out as
        thinning streaks and never as a dimmed copy of itself. `axis` makes the
        rays along one line longer by `reach`. `colors` run from tip to core.
        """
        if alpha <= .003 or radius <= .5 or opened >= 1:
            return
        x, y = _grid(self.size, self.scale)
        xx, yy = x - origin[0], y - origin[1]
        d = np.hypot(xx, yy)
        a = np.arctan2(yy, xx)
        length = np.zeros_like(x)
        for i, ray in enumerate(particles(seed, rays)):
            off = np.abs((a - ray.angle + math.pi) % math.tau - math.pi)
            tall = (.45 + .55 * ray.tone) * (1. if i % 2 else .72)
            if axis is not None:
                tall *= 1 - reach + reach * abs(math.cos(ray.angle - axis)) ** 1.5 * 1.35
            half = .20 + .11 * ray.size
            # A curved flank, wide at the root and drawn out to a point.
            length = np.maximum(length, tall * np.maximum(0, 1 - off / half) ** 1.7)
        edge = radius * (.20 + .80 * length)
        u = d / np.maximum(edge, .1)
        body = 1 - array_smooth(.72, 1., u)
        if opened > 0:
            # By distance, not by ray: only the tips of the long rays are left.
            hole = radius * opened * .92
            body = body * array_smooth(hole - radius * .30, hole + radius * .04, d)
        heat = np.clip(1.12 - .95 * u - .55 * opened, 0, 1)
        self.field(_palette(heat, colors), body * alpha)

    def pressure_wave(self, origin: Point, radius: float, thickness: float,
                      color: RGB, alpha: float, *, aspect=1., phase=0.):
        """Draw a continuous moving wave front with a soft trailing side."""
        if alpha <= .003 or thickness <= 0:
            return
        x, y = _grid(self.size, self.scale)
        xx, yy = x-origin[0], (y-origin[1])/aspect
        a = np.arctan2(yy, xx)
        # Small coherent variations in the front, not separate rigid arcs.
        d = np.hypot(xx, yy) - radius - .8*np.sin(7*a+phase) - .45*np.sin(13*a-phase)
        envelope = array_smooth(-thickness*2.7, -thickness*.30, d) * (1-array_smooth(0., thickness, d))
        hot = array_smooth(-thickness*.95, -.08*thickness, d)
        rgb = _palette(hot, (color, CREAM, WHITE))
        self.field(rgb, envelope*alpha)

    def ribbon(self, points, widths, color: RGB, alpha=1., *, core=None, core_ratio=.36):
        """Draw a tapered, curved ribbon with a matching hot or lit spine."""
        if len(points) < 2 or alpha <= .003:
            return
        widths = list(widths)
        self.poly(tube_outline(points, widths), color, alpha)
        if core is not None:
            self.poly(tube_outline(points, [w * core_ratio for w in widths]), core, alpha)

    def arc(self, origin, radius, angle, span, width, color, alpha=1., *, aspect=1., core=None, ripple=0.):
        n = max(12, int(abs(span) * 13))
        angles = [angle + span*i/n for i in range(n+1)]
        points = [polar(origin, a, radius + ripple * math.sin(5*a), aspect) for a in angles]
        # The ends taper instead of terminating in a square cap.
        widths = [width * (.07 + .93 * max(0., math.sin(math.pi * i/n))**.7) for i in range(n+1)]
        self.ribbon(points, widths, color, alpha, core=core)

    def ring(self, origin, radius, width, color, alpha=1., *, aspect=1., phase=0., count=3, core=None, ripple=0.):
        for i in range(count):
            self.arc(origin, radius, phase + math.tau*i/count, math.tau/count*.87,
                     width, color, alpha, aspect=aspect, core=core, ripple=ripple)

    def bolt(self, points, width, color, alpha=1., core=WHITE):
        n = len(points)-1
        widths = [width * (.08 + .92 * (1-i/max(n, 1))**.65) for i in range(n+1)]
        self.ribbon(points, widths, color, alpha, core=core, core_ratio=.40)

    def glint(self, center, radius, color=WHITE, alpha=1., *, angle=0., aspect=1.0, arms=4):
        """Curved light blades. The center and tips do not form a polygon star."""
        if radius < .35 or alpha <= .003:
            return
        x, y = center
        for i in range(arms):
            a = angle + math.tau*i/arms
            length = radius * (1. if i % 2 == 0 else aspect)
            pts = [center, polar(center, a, .22*length), polar(center, a, .55*length), polar(center, a, length)]
            self.ribbon(pts, [radius*.17, radius*.12, radius*.035, .04], color, alpha, core=WHITE, core_ratio=.42)
        self.ellipse((x, y), radius*.14, radius*.14, WHITE, alpha)

    def finish(self):
        return resize_transparent_sprite(self.image, self.size)


@dataclass(frozen=True)
class Particle:
    angle: float
    speed: float
    size: float
    spin: float
    delay: float
    tone: float


@lru_cache(maxsize=128)
def particles(seed: int, count: int, angle: float = 0., spread: float = math.tau):
    """Create a fixed particle population; only evaluate trajectories at draw time."""
    rng = random.Random(seed)
    return tuple(Particle(angle + spread*((i+rng.uniform(.12,.88))/count-.5),
                          rng.uniform(.55,1.), rng.uniform(.60,1.40), rng.uniform(-4.,4.),
                          rng.uniform(0,.14), rng.random()) for i in range(count))


def trajectory(origin: Point, p: Particle, t: float, speed: float, gravity: float = 0., drag: float = 1.7):
    age = max(0., t-p.delay)
    distance = speed * p.speed * (1-math.exp(-drag*age)) / drag
    x, y = polar(origin, p.angle, distance)
    return x, y + gravity*age*age


def sparks(c: Effect, origin: Point, t: float, *, seed=0, count=12, speed=90., angle=0., spread=math.tau,
           gravity=12., colors=(GOLD, ORANGE, WHITE), alpha=1., length=12., size=1.6):
    """Short velocity trails detach from the center and follow particle paths."""
    for p in particles(seed, count, angle, spread):
        if t < p.delay:
            continue
        local = t-p.delay
        a = alpha * fade(local, .32, .88) * smoothstep((local+.05)/.12)
        head = trajectory(origin, p, t, speed, gravity)
        back = trajectory(origin, p, max(p.delay, t-length/speed), speed, gravity)
        middle = (lerp(back[0],head[0],.62), lerp(back[1],head[1],.62)-.8)
        col = colors[min(len(colors)-1, int(p.tone*len(colors)))]
        r = max(.45, size*p.size*(1-.43*local))
        c.ribbon([back,middle,head], [.05,r*.55,r], col, a, core=WHITE, core_ratio=.42)
        c.ellipse(head,r*.82,r*.82,col,a)


def cloud_burst(c: Effect, origin: Point, t: float, radius: float, *, palette=SMOKE,
                seed=0, rise=0., aspect=1., opacity=.9, heat=None, count=13,
                angle=0., spread=math.tau, ground=None, detail=1.6,
                core_life=.65, lift_bias=0., texture=1.):
    """Expand one connected volume, then separate its billows as it cools."""
    q = 1 - (1-clamp(t))**1.8
    lobes = []
    for i,p in enumerate(particles(seed,count,angle,spread)):
        local = clamp((t+.10-p.delay)/.9)
        r = radius*(.075+.56*q)*p.speed
        # Curl around the expansion direction with different angular rates.
        a = p.angle + .16*math.sin(p.angle*3 + t*3)*q
        x,y = polar(origin, a, r, aspect)
        y -= rise*q*(.65+.35*p.tone) + lift_bias*local**2
        s = radius*(.14+.22*ease_out_cubic(local))*p.size
        # The individual billows thin at different rates after expansion.
        weight = (.85+.15*p.tone)*(1-.25*local)*(.98-.36*smoothstep((t-.46-.13*p.tone)/.54))
        lobes.append(Billow((x,y),s,s*(.78+.22*p.tone),weight))
    # A hot or dusty interior persists during expansion, then hollows out.
    lobes.append(Billow((origin[0],origin[1]-rise*q),radius*(.24+.15*q),radius*(.22+.14*q)*aspect,fade(t,.16,core_life)))
    c.cloud(lobes,palette,phase=t*2.4,detail=detail*(.45+.55*q),opacity=opacity,
            threshold=.15+.035*q,ground=ground,heat=heat,texture=texture)
