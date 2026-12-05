"""A ground rupture whose crest travels to +X while the slabs lift and settle.

The floor contact stays at the original frame's foot. Each slab is rigid:
its exposed height changes because it rises from the fissure, not because it
stretches. Small fragments follow the same travelling phase. The projectile
renderer mirrors this local +X motion for a left-moving shot.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from PIL import Image

from ...authoring.common_draw import ContourPen
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.draw import resize_transparent_sprite

TARGET_NAME = 'mine_fault_wave'
FRAME_SIZE = (128, 64)
ROWS = [('idle', 12, 45)]
# Retain the district-piece metadata and idle name for other existing users.
ACTOR_METADATA = {
    'actor': {'character_id': 'prop_mine_fault_wave', 'display_name': 'Mine Fault Wave'},
    'body': {'body_plan': 'Prop', 'body_kind': 'Scenery', 'mass_class': 'Heavy',
             'locomotion_hint': 'Static', 'traits': ['prop', 'scenery', 'scenery']},
    'brain': {'default_preset': 'stand_still'},
    'actions': {'default_preset': 'peaceful'},
    'animation_bindings': {'default': {'animation': 'idle', 'events': []}},
    'tags': ['prop', 'scenery', 'scenery'],
}

SS = 4
FLOOR = 60.0
WAVELENGTH = 76.0
INK = '#17262e'
DEEP = '#2e3d43'
STONE = '#52666b'
SEAM = '#39b6a1'
CORE = '#bafbe0'


@dataclass(frozen=True)
class Slab:
    x: float
    width: float
    height: float
    rake: float
    # Height and material variation are tied to the authored fragment.
    light: str
    mid: str
    dark: str


SLABS = (
    Slab(10, 15, 21, -.22, '#849995', '#576b6c', '#34494b'),
    Slab(25, 18, 32, -.26, '#9eaea2', '#647978', '#394e53'),
    Slab(43, 23, 40, -.16, '#96adaa', '#59777b', '#304b55'),
    Slab(64, 24, 43, -.28, '#acb9ad', '#6d8180', '#42545b'),
    Slab(85, 24, 47, -.18, '#a6c3b8', '#607e7c', '#344e57'),
    Slab(105, 21, 38, -.24, '#95b3af', '#53777a', '#2e4953'),
    Slab(116, 12, 23, -.14, '#7a9691', '#506b6c', '#33474b'),
)


def crest(x: float, phase: float) -> float:
    """Periodic travelling pulse; crest position increases with time."""
    return (.5 + .5 * math.cos(math.tau * (phase - x / WAVELENGTH))) ** 1.5


def _slab(pen: ContourPen, slab: Slab, phase: float, *, back: bool = False):
    wave = crest(slab.x, phase)
    # Rise the fixed geometry through the ground plane, rather than rescale
    # the vertices. A small forward tilt follows the derivative of the crest.
    floor = FLOOR + (slab.height - 8) * (1 - .90 * wave)
    tilt = .14 * math.sin(math.tau * (phase - slab.x / WAVELENGTH))
    if back:
        floor += 4
    w, h = slab.width, slab.height
    # Local fragment coords: centre bottom, angular broken top, tapered root.
    def at(point):
        x, y = point
        return (slab.x + x * math.cos(tilt) - y * math.sin(tilt),
                floor + x * math.sin(tilt) + y * math.cos(tilt))
    p = pen.transformed(at)
    # The serrations are part of one rock fragment. Its broad near face and
    # smaller lit fracture face meet along a central ridge.
    a = (-.48*w, -4)
    b = (-.45*w, -.53*h)
    c = (slab.rake*w, -.91*h)
    d = (.13*w, -h)
    e = (.33*w, -.83*h)
    f = (.30*w, -.66*h)
    g = (.51*w, -.45*h)
    heel = (.40*w, 9)
    ridge = (.06*w, -.72*h)
    lower = (-.02*w, 7)
    # A chipped, broad broken crown (not a regular crystal point) and a
    # step on its right edge. Bedding lines follow the stone's own face.
    p.poly([a,b,c,d,e,f,g,heel,(-.38*w,9)], slab.mid, INK, 1.8)
    p.poly([b,c,d,ridge,(-.30*w,-.43*h)], slab.light, None)
    p.poly([d,e,f,g,heel,lower,ridge], slab.dark, None)
    p.poly([a,(-.30*w,-.43*h),ridge,lower,(-.38*w,9)], slab.mid, None)
    p.line([b,c,d,e], '#b9cbc0' if wave > .55 else slab.light, .9)
    p.line([(-.36*w,-.48*h),(-.18*w,-.53*h),(-.02*w,-.58*h)], slab.dark, 1.0)
    p.line([(-.30*w,-.26*h),(-.06*w,-.31*h),(.03*w,-.29*h)], '#91aaa7', .9)
    # The crack is cut into the lit face. Its glow is confined to that seam.
    if not back:
        seam = [(-.18*w, -.06*h),(-.04*w,-.30*h),(-.12*w,-.42*h),(.06*w,-.59*h),(.04*w,-.82*h)]
        p.line(seam, '#233d40', 2.7)
        p.line(seam, SEAM, 1.5)
        p.line(seam[1:-1], CORE, .65)
        p.line([seam[2],(-.28*w,-.53*h)], '#468b7f', .8)
    # Mineral cleavage marks on the dark rock face, not another glow halo.
    p.line([(.22*w,-.41*h),(.36*w,-.31*h),(.31*w,-.15*h)], '#253a44', .95)
    p.line([(.15*w,-.29*h),(.28*w,-.17*h)], slab.mid, .7)


def render_phase(phase: float) -> Image.Image:
    w, h = FRAME_SIZE
    im = Image.new('RGBA', (w * SS, h * SS))
    pen = ContourPen(im, SS)
    # A narrow exposed rock lip, not a shadow. The moving crest rises from
    # the open fissure running through it.
    base = [(3,57),(11,54),(20,56),(29,53),(39,55),(49,53),(60,56),(70,53),
            (80,55),(91,52),(102,54),(114,53),(125,57),(122,60),(5,60)]
    pen.poly(base, DEEP, INK, 1.4)
    pen.line([(5,58),(19,57),(28,56),(43,58),(56,55),(67,57),(78,56),(91,54),(103,56),(122,58)], STONE, 1.7)
    # Render fragments behind the main ridge first, with fixed smaller rocks.
    for slab in SLABS[1:-1:2]:
        _slab(pen, Slab(slab.x-8, slab.width*.66, slab.height*.76,
                         slab.rake, '#698d8b', '#486b71', '#263d49'), phase+.12, back=True)
    for slab in SLABS:
        _slab(pen, slab, phase)
    # Clip the rock to the contact plane: the lower unexposed portions are
    # underground, not an extra floating shape below the projectile.
    im.paste((0,0,0,0), (0, round(FLOOR*SS), im.width, im.height))
    # The continuous bright fracture at the floor, with a travelling brighter
    # section so the motion is still readable at the 44-world-unit draw size.
    seam = [(4,58.2),(14,56.4),(23,58.2),(35,55.2),(47,57.1),(57,54.4),
            (69,57.2),(80,55.2),(91,57),(104,54.7),(115,56.8),(124,57.9)]
    pen.line(seam, '#193d43', 3.5)
    pen.line(seam, '#3bb8a0', 2.1)
    for a,b in zip(seam,seam[1:]):
        q = crest((a[0]+b[0])/2, phase)
        pen.line([a,b], (183,255,223,round(80+175*q)), .8+q*.65)
    # Rock chips launch at the crest and fall back; one cycle per slab. The
    # fragments fade at the ends of their parabolic path, so reset is hidden.
    for k, slab in enumerate(SLABS[1:-1]):
        age = (phase-slab.x/WAVELENGTH+.20) % 1
        if age >= .52:
            continue
        u = age/.52
        fly = 4*u*(1-u)
        x = slab.x + (3+2*(k%2))*u
        y = FLOOR - slab.height*.8 - 10*fly
        r = 1.4 + .5*(k%3)
        alpha = round(240 * min(1., 4*u, 4*(1-u)))
        if y < 3:
            continue
        a = math.tau*(u+.14*k)
        def at(dx,dy):
            return (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
        pen.poly([at(-r,-.6*r),at(.3*r,-r),at(r,.2*r),at(-.3*r,r)], (109,155,145,alpha), (31,59,62,alpha), .7)
        pen.line([at(-r,-.6*r),at(.3*r,-r)], (197,239,217,alpha), .7)
    return resize_transparent_sprite(im, FRAME_SIZE, resample=Image.Resampling.BOX)


def _render_frame(animation, i, n):
    if animation != 'idle':
        raise ValueError(animation)
    return render_phase(frame_phase(i, n, True))


def _frame_meta(animation, i, n):
    del animation, i, n
    return {'anchors': {'foot': {'x': 64.0, 'y': 64.0}},
            'forward': {'x': 0.0, 'y': -1.0}, 'angle_deg': 0.0}


def render(out_dir, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame,
                          out_dir=out_dir, frame_size=FRAME_SIZE, frame_meta_fn=_frame_meta,
                          auto_crop=False, trim=False, actor_metadata=ACTOR_METADATA)
    return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent') if outputs.get(k)]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
