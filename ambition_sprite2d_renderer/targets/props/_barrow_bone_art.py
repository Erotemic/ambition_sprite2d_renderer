"""Reusable aged bone artwork for loose remains and ossuary arrangements.

The live skeleton's skull and shaft painters supply the same anatomy used by
skeleton actors. Loose bones add a frontal cranium, isolated curved ribs, and
vertebrae. Nothing here owns an animation, a debris budget or a game rule.
"""
from dataclasses import dataclass

from ...authoring.common_draw import Canvas
from ...authoring.rig import rotate_point
from ...core.curves import bezier
from ..characters import _humanoid_bone_art as bones

DRY = bones.BonePalette('#51483c', '#cebea0', '#e9d9b9', '#95846a', '#40372f')
DARK = bones.BonePalette('#484035', '#b4a184', '#c9b799', '#857359', '#392e27')


@dataclass(frozen=True)
class BonePiece:
    kind: str
    at: tuple[float, float]
    angle: float = 0.
    scale: float = 1.
    aged: bool = False


def paint_front_skull(c, p, q, s):
    """The frontal projection complements the existing three-quarter skull."""
    def poly(points, color, edge=None, width=1.1):
        c.poly([q(*a) for a in points], color, edge, width*s)
    def line(points, color, width=1.):
        c.line([q(*a) for a in points], color, width*s)
    poly([(-10,4),(-10,11),(-6,15),(0,17),(6,15),(10,11),(10,4),
          (6,6),(5,11),(0,12),(-5,11),(-6,6)], p.shade, p.ink)
    poly([(-14,-10),(-11,-15),(-6,-18),(2,-19),(9,-16),(13,-11),
          (15,-4),(14,2),(11,5),(9,5),(8,10),(4,12),(-4,12),
          (-8,10),(-9,5),(-12,5),(-15,1),(-15,-5)], p.bone, p.ink, 1.25)
    poly([(-14,-10),(-11,-15),(-6,-18),(2,-19),(9,-16),(5,-16),
          (-4,-15),(-10,-11),(-12,-5),(-14,-3)], p.light)
    poly([(11,-10),(15,-4),(14,2),(11,5),(9,5),(8,10),(4,12),
          (4,9),(7,6),(8,1),(11,-2)], p.shade)
    for side in (-1,1):
        poly([(side*x,y) for x,y in [(3,-6),(7,-8),(11,-6),(12,-2),
              (9,2),(5,2),(3,-1)]],p.cavity)
        line([(side*4,-6),(side*7,-8),(side*11,-6)],p.light,.9)
        line([(side*5,3),(side*9,4),(side*11,2)],p.shade,.95)
    poly([(0,-1),(-2.5,3),(-2,5),(0,4),(2,5),(2.5,3)],p.cavity)
    line([(-8,7),(-4,8),(4,8),(8,7)],p.shade,.85)
    for x in (-6,-3,0,3,6):
        line([(x,8),(x,11)],p.cavity,.65)
        line([(x,13),(x,15)],p.ink,.6)
    # A short healed-looking suture, not a break-state overlay.
    line([(-3,-16),(-1,-13),(-2,-11),(1,-9)],p.shade,.7)


def draw_piece(size, part: BonePiece):
    c = Canvas(size)
    p = DARK if part.aged else DRY
    s = part.scale
    x, y = part.at
    def q(a,b):
        u,v = rotate_point((a*s,b*s), part.angle)
        return x+u,y+v
    if part.kind == 'skull':
        bones.skull(c, part.at, tilt=part.angle, scale=s, jaw=1., palette=p)
    elif part.kind == 'front_skull':
        paint_front_skull(c,p,q,s)
    elif part.kind == 'femur':
        bones.long_bone(c,q(-18,0),q(18,0),4.8*s,p)
    elif part.kind == 'small_bone':
        bones.long_bone(c,q(-12,0),q(12,0),2.8*s,p)
    elif part.kind == 'rib':
        points = bezier(q(-13,-8),q(10,-14),q(17,-2),q(7,9),n=19)
        c.line(points,p.ink,4.7*s)
        c.line(points,p.bone,3.15*s)
        c.line([q(-13,-8),*points[1:11]],p.light,1.0*s)
        c.line(points[11:],p.shade,.95*s)
    elif part.kind == 'vertebra':
        contour = [(-5,-4),(-2,-5),(-1,-8),(1,-8),(3,-5),(6,-4),
                   (7,-1),(4,1),(4,5),(1,6),(-4,5),(-5,2),(-7,0)]
        c.poly([q(*pt) for pt in contour],p.bone,p.ink,1.0*s)
        c.poly([q(*pt) for pt in [(-4,0),(-2,-2),(1,-2),(3,0),(2,2),(-2,2)]],p.cavity,None)
        c.line([q(-5,-3),q(-2,-4),q(0,-6)],p.light,.9*s)
        c.line([q(4,3),q(1,5),q(-3,4)],p.shade,1.1*s)
    else:
        raise ValueError(f'unknown loose bone {part.kind!r}')
    return c.finish()
