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


INK = LiquidMaterial((9, 10, 20), (32, 27, 48), (96, 83, 124), (209, 196, 235))
PIGMENTS = (
    LiquidMaterial((105, 17, 42), (232, 50, 90), (255, 111, 136), (255, 217, 203)),
    LiquidMaterial((133, 63, 17), (251, 166, 35), (255, 217, 92), (255, 249, 190)),
    LiquidMaterial((19, 73, 112), (33, 154, 216), (97, 218, 248), (220, 253, 255)),
    LiquidMaterial((70, 27, 118), (153, 76, 220), (204, 151, 255), (246, 222, 255)),
)


class LiquidSurface:
    """Join all liquid components into one mask before lighting the material.

    The broad gradient represents the rounded surface; a smaller, sharper
    specular band is aligned with the gradient normal. No per-lobe outlines.
    """
    def __init__(self, effect: Effect):
        self.effect = effect
        self.mask = Image.new('L', effect.image.size)
        self.draw = ImageDraw.Draw(self.mask)

    def poly(self, points):
        s = self.effect.scale
        self.draw.polygon([(round(x*s),round(y*s)) for x,y in points],fill=255)

    def drop(self, center: Point, rx: float, ry: float, angle: float = 0.):
        if min(rx,ry) <= .05:
            return
        self.poly([_rot(center,angle,rx*math.cos(i*math.tau/32),ry*math.sin(i*math.tau/32)) for i in range(32)])

    def ribbon(self, points, radii):
        self.poly(tube_outline(points, radii))
        self.drop(points[-1], radii[-1], radii[-1])

    def finish(self, material: LiquidMaterial, opacity: float):
        if opacity <= .003 or not self.mask.getbbox():
            return
        s = self.effect.scale
        mask = self.mask.filter(ImageFilter.GaussianBlur(.62*s))
        a = np.asarray(mask,dtype=np.float32)/255
        broad = np.asarray(self.mask.filter(ImageFilter.GaussianBlur(2.4*s)),dtype=np.float32)/255
        dy,dx = np.gradient(broad)
        n = np.hypot(dx,dy)+.006/s
        lambert = np.clip(.53+.47*(.52*dx+.85*dy)/n,0,1)
        body = np.clip(.30+.45*lambert+.22*broad,0,1)
        body *= .53+.47*array_smooth(.24,.82,a)
        low = np.asarray(material.dark); mid=np.asarray(material.middle); high=np.asarray(material.light)
        k = np.clip(body*2,0,1)[...,None]
        rgb = low*(1-k)+mid*k
        k = np.clip(body*2-1,0,1)[...,None]
        rgb = rgb*(1-k)+high*k
        # Narrow bright glints along rounded, lit liquid edges.
        spec = array_smooth(.72,.97,lambert)*array_smooth(.39,.72,broad)*(1-array_smooth(.76,.95,broad))
        spec = spec[...,None]*.82
        rgb=rgb*(1-spec)+np.asarray(material.shine)*spec
        self.effect.field(rgb, array_smooth(.30,.70,a)*opacity)


def _finger(surface: LiquidSurface, origin: Point, angle: float, reach: float,
            width: float, curve: float, stretch: float):
    path=[]; radii=[]
    for j in range(25):
        u=j/24
        x,y=polar(origin,angle+curve*u*u,reach*u,stretch)
        path.append((x,y))
        neck = (1-u)**1.02
        bulb = .30*math.exp(-((u-.91)/.15)**2)
        radii.append(max(.36,width*(neck + bulb)))
    surface.ribbon(path,radii)


def paint_liquid_splash(c: Effect, p: float, origin: Point, *, paint: bool = False) -> None:
    """Grounded crown, stretched ligaments, detached drops and a settling pool.

    A single material is ink. Paint has several overlapping pigment sheets,
    each with its own connected silhouette and corresponding droplets.
    """
    materials = PIGMENTS if paint else (INK,)
    # First frame already has a contact sheet, maximum splash at ~.2, then
    # the ligaments retract. A shallow pool stays near the original contact.
    spread=1-math.exp(-9*(p+.05))
    lift=math.sin(math.pi*clamp((p+.11)/.57))**.85
    pool_fade=fade(p,.58)
    for k, material in enumerate(materials):
        surface=LiquidSurface(c)
        if paint:
            # Four lobes overlap near their common source, but each has
            # different primary fingers and does not form a rainbow arc.
            a0=-math.pi+.42+k*(math.pi-.84)/3
            off=math.cos(a0)*24*spread
            surface.drop((origin[0]+off,origin[1]-2.4),8+8*spread,3.3+3*lift,0.)
            angles=[a0-.22,a0+.14,a0+.29]
        else:
            surface.drop((origin[0],origin[1]-2),9+27*spread,3.2+5.5*lift)
            angles=[-2.91,-2.50,-2.17,-1.81,-1.30,-1.04,-.52,-.24]
        for i, angle in enumerate(angles):
            # Stagger ligament contraction to create holes between lobes.
            local=lift*(.72+.28*math.sin(i*2.1+k+1))
            if local < .03:
                continue
            reach=(10+38*local)*(.55+.45*math.sin(i*3.7+k+1)**2)
            base=(origin[0]+math.cos(angle)*(7 if not paint else 12)*spread,origin[1]-2)
            _finger(surface,base,angle,reach,3.8+3.6*local,
                    .20*math.sin(i*2.7+k),.90)
        # Detached drops share a ballistic arc and elongate along velocity;
        # their speed varies across the splash volume, not just its perimeter.
        count=19 if paint else 29
        for i, part in enumerate(particles(701+k if paint else 710,count,-math.pi/2,2.96)):
            if paint and i%4 != k:
                continue
            age=p+.13-part.delay*.72
            if age<=0 or p>.96:
                continue
            speed=252*(.32+.68*part.tone**.58)
            x,y=trajectory(origin,part,age+part.delay,speed,gravity=47.,drag=3.0)
            if y>origin[1]+5:
                continue
            # A ballistic derivative gives the major axis. No arbitrary
            # horizontal smear. The drop becomes round near its apex.
            vx=math.cos(part.angle)*speed*part.speed*math.exp(-3.0*age)
            vy=math.sin(part.angle)*speed*part.speed*math.exp(-3.0*age)+94*age
            r=(1.25+2.05*part.size)*(1-.25*p)
            stretch=1+.68*min(1.,math.hypot(vx,vy)/80)
            surface.drop((x,y),r*stretch,r,math.atan2(vy,vx))
        surface.finish(material,pool_fade)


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
