"""Place ``toon_solid`` art on the tracks of a ``PartScene``.

A character that turns uses one signed yaw for its whole scene: 0 faces the
viewer, and a positive yaw faces right.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from PIL import Image

from .rig import add, direction_degrees
from .toon_solid import Field, Ink, Tones, paint


@dataclass(frozen=True)
class View:
    """The camera of one frame, and the ink that belongs to it."""

    yaw: float
    ink: Ink
    # The yaw of the ordinary rows.
    home: float = 62.
    tilt: float = 9.

    @property
    def turn(self) -> float:
        """The share of the side view: 1 at the home yaw, -1 opposite."""
        return math.sin(math.radians(self.yaw))/math.sin(math.radians(self.home))

    def project(self, x, y, z):
        """Lateral, down, forward to screen right and down."""
        a, e = math.radians(self.yaw), math.radians(self.tilt)
        near = z*math.cos(a)-x*math.sin(a)
        return x*math.cos(a)+z*math.sin(a), y*math.cos(e)+near*math.sin(e)

    def near(self, x, z):
        """Greater is closer to the viewer. Use it for the paint order."""
        a = math.radians(self.yaw)
        return z*math.cos(a)-x*math.sin(a)

    def lit(self) -> Ink:
        # The key light turns with the view, so the two ends of a turn are
        # true opposites and meet the engine's flip.
        x, y, z = self.ink.light
        return replace(self.ink, light=(x*self.turn, y, z))


def cast(c, view: View, name: str, field: Field, box, at, degrees=0., *, tones: Tones, key: tuple,
         parent=None, decal=None, behind=None, root=0., scale_y=1., scale=3):
    """Paint one solid as a track. The solid's origin is the track's pivot."""
    with c.part(name, at=at, degrees=degrees, parent=parent, scale_y=scale_y, key=(*key, round(view.yaw, 2))):
        if c.cached:
            return
        image = paint(field, box, yaw=view.yaw, tilt=view.tilt, tones=tones, ink=view.lit(),
                      decal=decal, behind=behind, root=root, scale=scale)
        if scale != c.s:
            size = round(image.width*c.s/scale), round(image.height*c.s/scale)
            image = image.resize(size, Image.Resampling.BICUBIC)
        c.local.image.alpha_composite(
            image, (round((c.center[0]+box[0])*c.s), round((c.center[1]+box[1])*c.s)))


def hang(a, b) -> float:
    """The rotation of a part that is painted downward from a, to point at b."""
    return direction_degrees(a, b)-90


def turn_yaw(home: float, i: int, n: int) -> float:
    """A turn starts as the mirrored view and ends as the ordinary one."""
    return home*(2*i/max(1, n-1)-1)


def puffs(c, at, k: float, spread: float, ground: float, *, color=(168, 170, 172), count=8):
    """Settling dust on both sides of a contact. k falls from 1 to 0."""
    if k <= .03:
        return
    out = 1-k
    for i in range(count):
        side = 1 if i % 2 else -1
        p = (at[0]+side*(spread+i*4+34*out),
             ground-5-(6+i % 3*6)*math.sin(math.pi*min(1., out*1.3+.12)))
        r = (4.5+i % 3*2)*(.5+.5*k)
        with c.part(f'dust_{i}', at=p, key=('dust', color, i % 3, round(k*10))):
            c.oval((0, 0), r*1.6, r, (*color, round(150*k)), None)
