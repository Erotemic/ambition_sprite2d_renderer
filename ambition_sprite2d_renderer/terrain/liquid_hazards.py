"""Material art for liquid_motion's existing guarded, periodic atlas.

The same painter feeds water fixtures and authored pool props. Physics, hazard
state, atlas layout, and the waterline remain owned by their existing systems.
"""
from __future__ import annotations

from functools import partial
import math

import numpy as np
from PIL import Image

from . import liquid_motion as lm
from .skins import PX_PER_UNIT

# Lava and acid follow the existing entities.py palette; tar follows fixtures.py.
# Clear broth paddies are harmless. Fizzuvius soda is murky and stings.
LOOKS = {
    'lava': lm.LiquidLook((127, 27, 12), 1., (253, 138, 31), (48, 9, 11), (255, 224, 113), 1.2, .32),
    'acid': lm.LiquidLook((48, 103, 17), 1., (150, 232, 49), (17, 48, 12), (225, 255, 132), 1.15, .32),
    'broth': lm.LiquidLook((190, 115, 40), .47, (255, 217, 122), (105, 55, 23), (255, 238, 170), 1.1, .21),
    'soda': lm.LiquidLook((102, 49, 23), .92, (221, 150, 70), (45, 20, 16), (255, 220, 159), 1.35, .20),
    'tar': lm.LiquidLook((23, 19, 16), 1., (83, 64, 49), (12, 10, 9), (161, 135, 105), .4, .13),
    'ink': lm.LiquidLook((25, 20, 38), 1., (86, 66, 128), (11, 9, 22), (182, 155, 225), .85, .18),
    'marinara': lm.LiquidLook((134, 37, 23), 1., (220, 91, 39), (71, 17, 19), (255, 177, 83), .95, .26),
}


def _phase(frame):
    return math.tau * (frame % lm.FRAMES) / lm.FRAMES


def _wrap_delta(value, center, period):
    return (value - center + period / 2) % period - period / 2


def _over(im, rgb, alpha):
    im.alpha_composite(lm._rgba(rgb, np.clip(alpha, 0, 1)))


def _bubbles(im, x, y, phase, material, *, surface=False):
    """Closed, periodic bubble tracks; toroidal in x and in body y.

    Surface bubbles are bounded below the waterline and fade at the bottom;
    no airborne particle is included in the damaging box.
    """
    if material not in {'soda', 'acid', 'broth', 'marinara', 'tar', 'ink', 'lava'}:
        return
    look = LOOKS[material]
    count = {'soda': 29, 'acid': 15, 'broth': 11, 'marinara': 12,
             'tar': 5, 'ink': 5, 'lava': 7}[material]
    if surface:
        count = max(4, count // 2)
    # Golden-ratio spacing avoids a marching grid. Individual phase offsets
    # keep a pool alive without randomly reseeding every frame.
    for i in range(count):
        seed = (i * .61803398875 + .13) % 1.
        t = (phase / math.tau + (i * .41421356237 + .27) % 1.) % 1.
        r = (1.15 + 1.65 * ((i * .371 + .17) % 1.))
        if material in {'tar', 'ink', 'lava', 'marinara'}:
            r *= 1.45
        xc = lm.PERIOD * seed + .9 * math.sin(phase + i * 2.1)
        if surface:
            yc = lm.SURFACE_LINE + 4.7 - 3.6 * t
            life = math.sin(math.pi * t)**1.2
            dy = y - yc
            squash = .58
        else:
            yc = lm.BODY_HEIGHT * (1 - t)
            life = math.sin(math.pi * t)**.55
            dy = _wrap_delta(y, yc, lm.BODY_HEIGHT)
            squash = .93 if material in {'soda', 'acid', 'broth'} else .66
        dx = _wrap_delta(x, xc, lm.PERIOD)
        dist = np.sqrt(dx*dx + (dy / squash)**2)
        rim = np.exp(-((dist-r)/.36)**2)
        dome = np.clip(1 - dist/r, 0, 1)
        glint = np.exp(-((dx + .36*r)/.65)**2 - ((dy + .36*r*squash)/.45)**2)
        # Fade surface detail before atlas guard, preserve existing body alpha.
        fade = (np.clip((lm.SURFACE_HEIGHT - 1 - y)/3, 0, 1) if surface
                else np.sin(math.pi * y/lm.BODY_HEIGHT)**2)
        _over(im, look.shade, .45 * dome * life * fade)
        _over(im, look.light, (.54 if material != 'tar' else .36) * rim * life * fade)
        _over(im, look.crest, .80 * glint * life * fade)


def body(material, frame):
    look = LOOKS[material]
    im = lm.body(look, frame)
    x, y = lm._coords(lm.BODY_HEIGHT)
    u, v = math.tau*x/lm.PERIOD, math.tau*y/lm.BODY_HEIGHT
    p = _phase(frame)
    fade = np.sin(v/2)**2
    if material == 'lava':
        # Distorted cellular crust over glowing magma. Integer frequencies
        # make the drifting ridges continuous across tile and loop boundaries.
        # Nearest-two distances to drifting irregular crust islands.
        xx = x + 2.5*np.sin(2*v+p) + 1.5*np.sin(3*u-v-p)
        yy = y + 1.8*np.sin(3*u+p) + 1.1*np.sin(u+2*v-p)
        first = np.full_like(x, 1e6)
        second = first.copy()
        for i in range(23):
            cx = lm.PERIOD*((i*.61803398875+.12)%1) + 1.5*math.sin(p+i*1.4)
            cy = lm.BODY_HEIGHT*((i*.41421356237+.29)%1) + 1.4*math.cos(p+i*2.1)
            dist = np.hypot(_wrap_delta(xx,cx,lm.PERIOD), _wrap_delta(yy,cy,lm.BODY_HEIGHT))
            second = np.minimum(second, np.maximum(first,dist))
            first = np.minimum(first,dist)
        ridge = second-first
        heat = .70+.30*np.sin(3*u+2*v-p)**2
        _over(im, (60, 13, 13), .80 * fade * np.clip(ridge/4.0, 0, 1))
        _over(im, (238, 71, 15), .92*fade*np.exp(-(ridge/3.1)**2))
        _over(im, (255, 188, 54), .90*fade*heat*np.exp(-(ridge/1.0)**2))
    elif material in {'acid', 'broth', 'soda', 'marinara'}:
        current = np.sin(3*u + 2*v + .9*np.sin(2*u-v+p) - p)
        pool = (.5+.5*np.sin(2*u-3*v+p))**2
        _over(im, look.light, .20*fade*np.maximum(current,0)**2*pool)
        _over(im, look.shade, .26*fade*np.maximum(-current,0)**2)
        if material == 'marinara':
            # Small darker cooked tomato flecks, carried with the current.
            fleck = np.maximum(0, np.sin(11*u+4*v+p)*np.sin(7*u-5*v-p))**12
            _over(im, (79, 25, 13), .64*fade*fleck)
    else:
        # Viscous liquids carry long, low-frequency oily reflections.
        a = np.sin(2*v + .70*np.sin(2*u+p) + .32*np.sin(5*u-p))
        b = np.maximum(0, np.sin(3*u-v+p))**4
        _over(im, look.light, .55*fade*np.exp(-(a/.17)**2)*b)
        _over(im, look.shade, .33*fade*np.maximum(-a,0)**3)
    _bubbles(im, x, y, p, material)
    return im


def surface(material, frame):
    look = LOOKS[material]
    im = lm.surface(look, frame)
    x,y = lm._coords(lm.SURFACE_HEIGHT)
    _bubbles(im, x, y, _phase(frame), material, surface=True)
    return im


def _atlas(material, is_surface):
    painter = surface if is_surface else body
    # lm.atlas owns guard pixels and layout; only the material is different.
    return lm.atlas(LOOKS[material], lambda _look, frame: painter(material,frame), repeat_y=not is_surface)


def _pair(material, kind):
    surface_key = 'water_surface_motion' if kind == 'clear' else 'water_murky_surface_motion'
    return {f'water_{kind}_motion': partial(_atlas, material, False),
            surface_key: partial(_atlas, material, True)}


# Dedicated atlas units are regenerated independently of the terrain skins.
THEMED_PAINTERS = {
    'liquid_noodly': {**_pair('broth','clear'), **_pair('soda','murky')},
    'liquid_primeval': {'water_clear_motion': lm.water_clear_motion,
                        'water_surface_motion': lm.water_surface_motion,
                        **_pair('tar','murky')},
}


def pool(material, frame, depth):
    """128-unit-wide rectangular prop, with the surface inside its box.

    Unlike water fixtures, a hazard prop has no extra surface quad above the
    physical waterline. A filled background reaches the top edge; the moving
    meniscus and highlights are composited *inside* that rectangle.
    """
    px = PX_PER_UNIT
    width, height = lm.PERIOD*px, depth*px
    # Standalone DamageVolume art should have a clearly filled danger box.
    im = Image.new('RGBA', (width,height), LOOKS[material].base + (255,))
    tile = body(material,frame)
    for yy in range(0,height,tile.height):
        im.alpha_composite(tile.crop((0,0,width,min(tile.height,height-yy))), (0,yy))
    rim = surface(material,frame)
    # Place the crest within the physical rectangle, with no outside splash.
    im.alpha_composite(rim.crop((0,0,width,min(rim.height,height))))
    return im
