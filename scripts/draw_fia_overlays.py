"""Draw Fia's overlays: ``data/overlays/fia.overlay.svg`` (her own look),
``fia_touched.overlay.svg`` (the void's first traces) and
``fia_void.overlay.svg`` (embraced by the void), hand-placed art over the
generated parts of ``data/characters/fia/*.chargen.yaml`` (``chargen.overlay``;
the target is ``targets/characters/fia.py``).

The SVG files are generated: edit the shapes here and run it again::

    python scripts/draw_fia_overlays.py            # all three looks
    python scripts/draw_fia_overlays.py fia_void   # one

Every shape is in a group's own units: its anchor joint (the neck for the head,
the waist for the belt, an elbow or a wrist) at (0, 0), +x toward the way the
view faces, +y down; a head is about 82 units tall. A shape is a smooth path
through control points (Catmull-Rom); a point ``(x, y, "c")`` is a corner,
for the tips of locks and tatters.
"""
from __future__ import annotations

import math
from dataclasses import replace
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import List, Sequence, Tuple, Union

import yaml


# ---- shapes -------------------------------------------------------------------------------------------
P = Union[Tuple[float, float], Tuple[float, float, str]]


def _xy(p):
    return float(p[0]), float(p[1])


def _corner(p) -> bool:
    return len(p) > 2 and p[2] == "c"


def path(points: Sequence[P], closed: bool = True, tension: float = 0.5) -> str:
    """A cubic path through ``points`` (Catmull-Rom); a point (x, y, "c") is a corner."""
    pts = list(points)
    n = len(pts)
    out = [f"M{_xy(pts[0])[0]:.2f},{_xy(pts[0])[1]:.2f}"]
    segs = n if closed else n - 1
    k = tension / 3.0
    for i in range(segs):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[(i + 1) % n]
        x0, y0 = _xy(p0); x1, y1 = _xy(p1); x2, y2 = _xy(p2); x3, y3 = _xy(p3)
        if _corner(p1):
            c1 = (x1, y1)
        else:
            c1 = (x1 + (x2 - x0) * k, y1 + (y2 - y0) * k)
        if _corner(p2):
            c2 = (x2, y2)
        else:
            c2 = (x2 - (x3 - x1) * k, y2 - (y3 - y1) * k)
        out.append(f"C{c1[0]:.2f},{c1[1]:.2f} {c2[0]:.2f},{c2[1]:.2f} {x2:.2f},{y2:.2f}")
    if closed:
        out.append("Z")
    return " ".join(out)


def ellipse(cx: float, cy: float, rx: float, ry: float, rot: float = 0.0, n: int = 10) -> str:
    pts = []
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return path(pts, True)


def rect(cx: float, cy: float, w: float, h: float, rot: float = 0.0, r: float = 0.0) -> str:
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + x * c - y * s, cy + x * s + y * c, "c"))
    return path(pts, True)


def poly(points) -> str:
    return path([(p[0], p[1], "c") for p in points], True)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def band(spine: Sequence[Tuple[float, float]], width: Union[float, Sequence[float]]) -> List[Tuple[float, float, str]]:
    """A strip of ``width`` along ``spine``: its outline points (smooth)."""
    n = len(spine)
    ws = [width] * n if isinstance(width, (int, float)) else list(width)
    left, right = [], []
    for i, (x, y) in enumerate(spine):
        a = spine[max(0, i - 1)]; b = spine[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        left.append((x + nx * ws[i] / 2, y + ny * ws[i] / 2))
        right.append((x - nx * ws[i] / 2, y - ny * ws[i] / 2))
    return left + right[::-1]


def el(d: str, fill: str = "none", stroke: str = "none", width: float = 0.0, opacity: float = 1.0, cap: str = "round") -> str:
    attrs = f'd="{d}" fill="{fill}"'
    if stroke != "none":
        attrs += f' stroke="{stroke}" stroke-width="{width:g}" stroke-linejoin="round" stroke-linecap="{cap}"'
    if opacity != 1.0:
        attrs += f' opacity="{opacity:g}"'
    return f"<path {attrs}/>"


def inked(d: str, fill: str, ink: str, w: float) -> List[str]:
    """A shape with an outline outside it: the outline drawn under the fill."""
    return [el(d, fill, ink, w), el(d, fill)]

from ambition_sprite2d_renderer.chargen.body import Figure  # noqa: E402
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx  # noqa: E402
from ambition_sprite2d_renderer.chargen.garment import outer_shell  # noqa: E402
from ambition_sprite2d_renderer.chargen.wear import skirt_loft  # noqa: E402
from ambition_sprite2d_renderer.chargen.geometry import VIEWS as CAMERAS, View, _front_arc, hull, lerp as scalar_lerp  # noqa: E402
from ambition_sprite2d_renderer.chargen.overlay import MEASURES, OVERLAYS  # noqa: E402
from ambition_sprite2d_renderer.chargen.rig import CELL_H, CELL_W, GROUND, UNIT, draw_views, mirrored_views  # noqa: E402
from ambition_sprite2d_renderer.chargen.spec import complete  # noqa: E402
from ambition_sprite2d_renderer.chargen.svgout import Canvas  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "data" / "characters" / "fia"

LOOKS = {
    "fia": dict(
        ink="#14110f", hair="#3b2418", hair_dark="#25150d", hair_light="#6b4932", streak="#efe8dc", streak_shade="#c4b9a6",
        band="#a8322d", band_dark="#741d1a", band_light="#cf5b50", freckle="#a35d3d",
        cuff="#8c6c44", cuff_dark="#5e4428", leather="#4a3123", leather_dark="#2e1d14", leather_light="#6e4c35", brass="#c99a45",
        steel="#9aa0a6", steel_dark="#5d6268", steel_light="#d6dade", wrap="#a8322d", glow="#f2b44a", lining="#8e2a28",
        outer="#ac8e62", outer_dark="#8b7148", outer_light="#c1a372", seam="#715a37",
        shirt="#d7d1b8", shirt_dark="#bcb49e", shirt_light="#f2ecdb",
        # Her own hair has no white in it: the streak is the void's first mark.
        streaked=False,
    ),
}
W = 3.0     # the outline, in overlay units
FINE = 1.3  # an inner line
#: The void's ink and rim: white against black. Shared by void pieces and
#: the void-touched edging.
VOID_INK = "#f4f4f4"


def outline_ink(c) -> str:
    return VOID_INK if c.get("void") else c["ink"]


# ---- the head: hair, ponytail, face marks ------------------------------------------------

# ---- the body: belt over the coat, pouch and wrench, rolled sleeves, wrist cuffs ---------------------

#: Per view: the belt's span across the coat (x0, x1, rel. the waist) and where its
#: buckle is (None: not seen), and the side of the hip the pouch hangs on.
BELT = {"front": (-45, 45, 0), "front_3q": (-33, 47, 18), "side": (-31, 29, 25), "back_3q": (-33, 47, None), "back": (-45, 45, None)}
POUCH_X = {"front": -12, "front_3q": -6, "side": 2, "back_3q": 2, "back": 10}


def belt(c, view):
    x0, x1, buckle = BELT[view]
    sag = 2.5 if view in ("front", "front_3q") else (-1.5 if view.startswith("back") else 0.0)
    mid = buckle if buckle is not None else (x0 + x1) / 2
    spine = [(x0, 21), (mid, 22 + sag), (x1, 21)]
    out = inked(path(band(spine, 7.5), closed=True), c["leather"], c["ink"], W * 0.7)
    out.append(el(path([(x0 + 2, 18.6), (mid, 19.6 + sag), (x1 - 2, 18.6)], closed=False), "none", c["leather_light"], 1.0))
    for k in range(5):
        x = x0 + (x1 - x0) * (k + 0.5) / 5
        if buckle is None or abs(x - buckle) > 8:
            out.append(el(ellipse(x, 21.5 + sag * (1 - abs(x - mid) / max(1, (x1 - x0) / 2)), 0.9, 0.9), c["brass"]))
    if buckle is not None:
        out += inked(rect(buckle, 22 + sag, 9, 9.5), c["brass"], c["ink"], 1.4)
        out.append(el(rect(buckle, 22 + sag, 4.6, 5.2), c["leather_dark"]))
        out.append(el(path([(buckle - 1.5, 19.5 + sag), (buckle - 1.5, 24.5 + sag)], closed=False), "none", c["steel_light"], 1.0))
    return out


def pouch(c, view, at=(0.0, 0.0)):
    """Her tool pouch on the belt at the near hip, tools showing, the wrench beside it;
    ``at`` is the near hip from the group's anchor."""
    x = POUCH_X[view] + at[0]
    top = -24 + at[1]
    out = []
    # the wrench, behind the pouch: steel, the grip wrapped red, a slot that glows
    if not view.startswith("back"):
        wx = x + 11
        jaw = path([(wx - 4, top - 13), (wx - 5.5, top - 20, "c"), (wx - 1.5, top - 17), (wx + 1.5, top - 17), (wx + 5.5, top - 20, "c"),
                    (wx + 4, top - 13), (wx + 2, top - 10), (wx - 2, top - 10)])
        shaft = rect(wx, top + 3, 4.2, 26)
        out += inked(shaft, c["steel"], c["ink"], 1.6) + inked(jaw, c["steel"], c["ink"], 1.6)
        out.append(el(rect(wx, top - 3, 1.4, 7), c["glow"]))
        out += inked(rect(wx, top + 12, 5.0, 9), c["wrap"], c["ink"], 1.2)
        out.append(el(path([(wx - 2.2, top + 9), (wx + 2.2, top + 11), (wx - 2.2, top + 13), (wx + 2.2, top + 15)], closed=False), "none", c["band_dark"], 0.9))
    # tools out of the top: a screwdriver and a pencil
    out += inked(rect(x - 3, top - 4, 2.6, 9, -8), c["band"], c["ink"], 1.1)
    out += inked(rect(x + 3, top - 3, 2.2, 8, 6), c["brass"], c["ink"], 1.1)
    body = path([(x - 8, top, "c"), (x + 8, top, "c"), (x + 8.5, top + 17), (x + 6, top + 20, "c"), (x - 6, top + 20, "c"), (x - 8.5, top + 17)])
    out += inked(body, c["leather_light"], c["ink"], W * 0.6)
    flap = path([(x - 8.6, top - 1, "c"), (x + 8.6, top - 1, "c"), (x + 8, top + 8), (x, top + 10), (x - 8, top + 8)])
    out += inked(flap, c["leather"], c["ink"], 1.3)
    out.append(el(ellipse(x, top + 7.5, 1.3, 1.3), c["brass"]))
    out.append(el(path([(x - 6, top + 16), (x + 6, top + 16)], closed=False), "none", c["leather"], 0.9))
    return out




def _ginked(d, fill, c, w):
    return inked(d, fill, outline_ink(c), w)


def _coat_lapels_front(c):
    left = path([(-11, -75, "c"), (-1, -63), (-7, -36), (-17, -46)])
    right = path([(11, -75, "c"), (1, -63), (7, -36), (17, -46)])
    out = _ginked(left, c["outer_light"], c, W * 0.5) + _ginked(right, c["outer_light"], c, W * 0.5)
    out += _ginked(poly([(-8, -76), (-1, -69), (-7, -58), (-14, -65)]), c["shirt"], c, 1.0)
    out += _ginked(poly([(8, -76), (1, -69), (7, -58), (14, -65)]), c["shirt"], c, 1.0)
    return out


def workwear_front(c):
    body = path([(-40, 22), (-40, -54), (-34, -71), (-18, -77), (18, -77), (34, -71), (40, -54), (40, 22), (22, 25), (-22, 25)])
    out = _ginked(body, c["outer"], c, W)
    out += _coat_lapels_front(c)
    out.append(el(path([(-28, -73), (-24, -38), (-24, 18)], closed=False), "none", c["outer_light"], 1.2))
    out.append(el(path([(28, -73), (24, -38), (24, 18)], closed=False), "none", c["outer_light"], 1.2))
    out.append(el(path([(-10, -73), (-8, -48), (-8, 19)], closed=False), "none", c["seam"], 1.7))
    out.append(el(path([(10, -73), (8, -48), (8, 19)], closed=False), "none", c["seam"], 1.7))
    out.append(el(path([(-15, -15), (-22, -15), (-24, -4), (-14, -4)], closed=False), "none", c["outer_dark"], 1.0))
    out.append(el(path([(15, -15), (22, -15), (24, -4), (14, -4)], closed=False), "none", c["outer_dark"], 1.0))
    return out


def workwear_front_3q(c):
    body = path([(-34, 22), (-34, -57), (-28, -73), (-11, -79), (16, -78), (30, -72), (38, -60), (40, -40), (39, -12), (38, 21), (20, 25), (-18, 24)])
    out = _ginked(body, c["outer"], c, W)
    near_lapel = path([(10, -76, "c"), (22, -65), (18, -34), (9, -41)])
    far_lapel = path([(-2, -78, "c"), (7, -66), (4, -39), (-4, -46)])
    out += _ginked(far_lapel, c["outer_light"], c, W * 0.45)
    out += _ginked(near_lapel, c["outer_light"], c, W * 0.45)
    out += _ginked(poly([(8, -77), (14, -70), (9, -60), (2, -67)]), c["shirt"], c, 1.0)
    out.append(el(path([(-24, -74), (-22, -38), (-21, 17)], closed=False), "none", c["outer_light"], 1.2))
    out.append(el(path([(9, -74), (16, -52), (17, 19)], closed=False), "none", c["seam"], 1.7))
    out.append(el(path([(24, -72), (28, -42), (28, 18)], closed=False), "none", c["outer_dark"], 1.0))
    out.append(el(path([(-7, -10), (-13, -10), (-14, 1), (-5, 1), (-5, -10)], closed=False), "none", c["outer_dark"], 1.0))
    return out


def workwear_side(c):
    body = path([(-32, 22), (-33, -56), (-30, -73), (-8, -76), (8, -74), (14, -61), (17, -42), (17, -18), (16, 4), (17, 22)])
    out = _ginked(body, c["outer"], c, W)
    collar = path([(6, -75, "c"), (15, -68), (13, -57), (4, -63)])
    out += _ginked(collar, c["outer_light"], c, W * 0.45)
    out += _ginked(poly([(4, -74), (10, -68), (7, -60), (1, -66)]), c["shirt"], c, 0.9)
    out.append(el(path([(-24, -72), (-22, -28), (-22, 18)], closed=False), "none", c["outer_light"], 1.1))
    out.append(el(path([(8, -72), (11, -55), (11, 18)], closed=False), "none", c["seam"], 1.6))
    out.append(el(path([(12, -54), (16, -46), (15, -34)], closed=False), "none", c["outer_dark"], 1.0))
    return out


def workwear_back_3q(c):
    body = path([(-34, 22), (-35, -56), (-28, -73), (-12, -78), (17, -77), (30, -70), (37, -59), (39, -40), (39, 22), (20, 25), (-19, 25)])
    out = _ginked(body, c["outer"], c, W)
    out.append(el(path([(-19, -55), (4, -60), (29, -54)], closed=False), "none", c["outer_dark"], 1.5))
    out.append(el(path([(-21, -73), (-23, -40), (-22, 18)], closed=False), "none", c["outer_light"], 1.1))
    out.append(el(path([(27, -71), (24, -38), (24, 18)], closed=False), "none", c["outer_light"], 1.1))
    return out


def workwear_back(c):
    body = path([(-40, 22), (-40, -54), (-33, -71), (-16, -77), (16, -77), (33, -71), (40, -54), (40, 22), (22, 25), (-22, 25)])
    out = _ginked(body, c["outer"], c, W)
    out.append(el(path([(-24, -56), (0, -61), (24, -56)], closed=False), "none", c["outer_dark"], 1.5))
    out.append(el(path([(-26, -73), (-24, -39), (-24, 18)], closed=False), "none", c["outer_light"], 1.1))
    out.append(el(path([(26, -73), (24, -39), (24, 18)], closed=False), "none", c["outer_light"], 1.1))
    return out


def workwear_torso(c, view):
    return {
        "front": workwear_front,
        "front_3q": workwear_front_3q,
        "side": workwear_side,
        "back_3q": workwear_back_3q,
        "back": workwear_back,
    }[view](c)


def coat_cuff(c, view):
    """The coat's sleeve rolled up to the elbow (anchored at the elbow)."""
    out = inked(path(band([(-12, -3), (0, -2), (12, -3)], [9, 10, 9])), c["cuff"], c["ink"], W * 0.7)
    out.append(el(path([(-10, -5), (0, -4.5), (10, -5)], closed=False), "none", c["cuff_dark"], 1.1))
    return out


def wrist_cuff(c, view):
    """A leather cuff at the wrist (anchored at the wrist)."""
    out = inked(path(band([(-8, -4), (0, -3.5), (8, -4)], 6.5)), c["leather"], c["ink"], 1.6)
    out.append(el(ellipse(0, -3.8, 1.0, 1.0), c["brass"]))
    return out


# ---- the void: Fia embraced ---------------------------------------------------------------------------

#: Touched by the void: its first traces. A white streak in her hair, her
#: hands gone black and the black creeping up her forearms from the wrists.
LOOKS["fia_touched"] = dict(LOOKS["fia"], streaked=True, touched=True, creep="#16171b", creep_edge="#f4f4f4", white="#f6f6f6")

LOOKS["fia_void"] = dict(
    LOOKS["fia"], void=True, streaked=True, ink="#050505", hair="#f2f2f2", hair_dark="#9a9a9a", hair_light="#ffffff", streak="#ffffff",
    streak_shade="#a0a0a0", cuff="#0b0b0b", cuff_dark="#3a3a3a", leather="#0b0b0b", leather_dark="#000000", leather_light="#262626",
    brass="#f4f4f4", steel="#e6e6e6", steel_dark="#8a8a8a", steel_light="#ffffff", wrap="#0b0b0b", glow="#ffffff", band="#0b0b0b",
    band_dark="#000000", band_light="#8e8e8e", white="#f6f6f6",
)
#: The void's outline on its black pieces: white, as the family's ink.


def _vinked(d, fill, c, w):
    """A black void piece: a white outline outside it."""
    return inked(d, fill, VOID_INK if c.get("void") else c["ink"], w)


def creep(c, elbow, arm_r):
    """The void creeping up a forearm from the wrist (anchored at the wrist;
    ``elbow`` is the elbow from it, ``arm_r`` the arm's radii in cm): black
    to a little past halfway, its top edge in flames, a vein or two above. In
    the touched stage the void manifestation gets the family's white edging so
    the transformation reads more clearly at game size."""
    ex, ey = elbow
    L = math.hypot(ex, ey) or 1.0
    ux, uy = ex / L, ey / L
    nx, ny = -uy, ux
    _rs, re, rw = (r * UNIT for r in arm_r)

    def at(t, k):
        r = (rw + (re - rw) * t) * k + 0.4
        return (ux * L * t + nx * r, uy * L * t + ny * r)

    pts = [at(-0.04, -1.0), at(-0.04, 1.0)]
    for t, k in ((0.38, 1.0), (0.5, 0.75), (0.44, 0.45), (0.6, 0.15), (0.47, -0.15), (0.54, -0.5), (0.4, -0.8), (0.36, -1.0)):
        pts.append(at(t, k) + (("c",) if abs(k) < 0.9 and t > 0.45 else ()))
    outline = VOID_INK if c.get("touched") or c.get("void") else c["ink"]
    out = [el(path(pts), c["creep"], outline, 1.6)]
    for t0, t1, k in ((0.5, 0.68, 0.3), (0.52, 0.64, -0.55)):
        out.append(el(path([at(t0, k), at((t0 + t1) / 2, k + 0.12), at(t1, k - 0.05)], closed=False), "none", c["creep_edge"], 1.2))
    return out



# ---- Fia's hair and facial identity --------------------------------------------------
# Large, tapered locks, not a row of equally spaced teeth. The tied hair
# and the loosed Void hair share the sweep; the latter opens into flames.
# These are local artist-authored shapes, not a squashed profile drawing.
CROWNS = {
    'front': [(-32,-29,'c'),(-34,-46),(-36,-61),(-27,-76),(-13,-84),(4,-86),(22,-82),(33,-71),(37,-58),(33,-43),(29,-29,'c'),(24,-43),(19,-49),(8,-55),(11,-46,'c'),(-3,-51),(-11,-44,'c'),(-10,-56),(-21,-48),(-25,-34),(-30,-39)],
    'front_3q': [(-30,-28,'c'),(-33,-44),(-36,-58),(-27,-75),(-10,-85),(9,-86),(29,-80),(42,-67),(46,-55),(43,-47,'c'),(33,-54),(25,-46,'c'),(24,-57),(12,-51),(5,-45,'c'),(8,-55),(-4,-49),(-10,-32,'c'),(-16,-43),(-26,-40)],
    'side': [(47,-51,'c'),(37,-54),(42,-46,'c'),(30,-52),(22,-34,'c'),(21,-46),(9,-43),(-3,-39),(-12,-22,'c'),(-16,-32),(-26,-18,'c'),(-34,-37),(-37,-56),(-28,-73),(-13,-84),(6,-86),(25,-80),(39,-68),(47,-57)],
    'back_3q': [(-33,-46),(-37,-59),(-30,-75),(-12,-85),(7,-86),(25,-82),(37,-70),(40,-55),(35,-40),(30,-26,'c'),(23,-34),(16,-22),(6,-12,'c'),(3,-23),(-8,-19),(-15,-14,'c'),(-18,-29),(-28,-25,'c')],
    'back': [(-34,-46),(-37,-59),(-30,-75),(-13,-85),(3,-86),(23,-82),(35,-70),(37,-56),(34,-42),(30,-26,'c'),(21,-34),(14,-20),(5,-12,'c'),(0,-23),(-9,-20),(-16,-14,'c'),(-20,-28),(-30,-26,'c')],
}
CROWN_FLOW = {
    'front': [((-23,-73),(-18,-79),(3,-83),(23,-75)),((-29,-58),(-25,-70),(-13,-76)),((3,-79),(17,-73),(28,-57))],
    'front_3q': [((-22,-73),(-5,-82),(13,-81),(33,-71)),((-29,-57),(-24,-68),(-10,-77)),((13,-79),(28,-71),(37,-57))],
    'side': [((-24,-70),(-10,-80),(12,-81),(33,-72)),((-29,-53),(-22,-65),(-10,-75)),((16,-78),(31,-69),(42,-57))],
    'back_3q': [((-23,-73),(-10,-82),(12,-80),(27,-71)),((-27,-51),(-20,-64),(-10,-75))],
    'back': [((-22,-73),(-9,-81),(12,-81),(26,-71)),((-27,-50),(-20,-65),(-10,-75)),((20,-71),(27,-55),(25,-39))],
}
# Ponytail contours, followed by the boundaries of its swept-over locks.
# Rear hair is deliberately kept high, leaving the band knot unobstructed.
TAILS = {
    'side': ([(-19,-76),(-26,-94),(-44,-109),(-64,-111),(-83,-104),(-98,-86,'c'),(-80,-91),(-70,-85),(-81,-72),(-103,-61,'c'),(-81,-64),(-63,-70),(-70,-55),(-86,-44,'c'),(-66,-45),(-50,-54),(-42,-67),(-23,-64)],
             [((-23,-82),(-44,-101),(-66,-104),(-88,-92)),((-28,-77),(-45,-85),(-64,-87),(-83,-78)),((-31,-71),(-48,-70),(-65,-59),(-77,-51))]),
    'front_3q': ([(-18,-75),(-25,-94),(-40,-108),(-59,-110),(-76,-101),(-87,-85,'c'),(-70,-89),(-60,-85),(-69,-72),(-87,-60,'c'),(-67,-65),(-52,-71),(-56,-54),(-68,-45,'c'),(-47,-47),(-33,-60),(-20,-65)],
                 [((-22,-83),(-41,-100),(-60,-103),(-77,-93)),((-26,-77),(-42,-86),(-60,-82),(-72,-72)),((-29,-69),(-42,-65),(-58,-54))]),
    'front': ([(-16,-76),(-18,-93),(-7,-108),(11,-112),(31,-105),(44,-89,'c'),(29,-94),(20,-87),(32,-75),(47,-64,'c'),(32,-65),(19,-71),(25,-55),(20,-43,'c'),(13,-57),(4,-68),(-9,-66)],
              [((-12,-92),(-1,-104),(17,-104),(33,-95)),((0,-88),(18,-85),(34,-73)),((5,-79),(17,-66),(19,-55))]),
    'back_3q': ([(-10,-69),(-24,-83),(-26,-100),(-14,-111),(6,-111),(23,-100),(33,-85,'c'),(17,-90),(12,-84),(23,-72),(22,-59,'c'),(9,-67),(7,-54),(0,-51,'c'),(-7,-62),(-17,-58,'c'),(-23,-70),(-30,-75,'c'),(-25,-87)],
                [((-12,-85),(-14,-100),(6,-105),(23,-95)),((-1,-88),(12,-78),(16,-65)),((-10,-81),(-16,-70),(-17,-63))]),
    'back': ([(-11,-69),(-24,-84),(-23,-102),(-11,-111),(10,-111),(27,-101),(35,-85,'c'),(18,-90),(13,-84),(23,-72),(23,-59,'c'),(10,-67),(7,-55),(1,-51,'c'),(-6,-62),(-16,-58,'c'),(-22,-70),(-29,-75,'c'),(-24,-86)],
             [((-11,-85),(-11,-102),(8,-105),(24,-95)),((0,-88),(12,-78),(15,-66)),((-10,-82),(-16,-70),(-16,-63))]),
}
# Preserve the large white Void silhouette, but draw curved flames with
# distinct roots and a directional sweep, rather than triangular spokes.
FLAMES = {
    'side': ([(-22,-64),(-39,-78),(-50,-103),(-58,-122,'c'),(-59,-99),(-75,-105),(-95,-109,'c'),(-85,-93),(-67,-83),(-87,-86),(-111,-79,'c'),(-92,-69),(-70,-64),(-87,-53),(-102,-37,'c'),(-76,-42),(-57,-52),(-65,-30,'c'),(-47,-40),(-33,-52),(-22,-57)],
              [((-27,-73),(-48,-92),(-58,-107)),((-34,-70),(-62,-80),(-90,-77)),((-31,-64),(-55,-58),(-81,-45))]),
    'front_3q': ([(-18,-67),(-34,-83),(-42,-106),(-50,-121,'c'),(-52,-99),(-66,-105),(-87,-108,'c'),(-77,-93),(-62,-83),(-81,-84),(-98,-75,'c'),(-80,-66),(-61,-63),(-75,-50),(-87,-37,'c'),(-64,-41),(-48,-53),(-52,-30,'c'),(-34,-41),(-20,-54)],
                 [((-23,-74),(-39,-94),(-49,-108)),((-29,-70),(-56,-80),(-80,-76)),((-24,-63),(-47,-56),(-68,-45))]),
    'front': ([(-23,-70),(-34,-86),(-36,-107,'c'),(-22,-96),(-12,-90),(-9,-112),(1,-123,'c'),(2,-105),(13,-92),(24,-109),(35,-116,'c'),(30,-94),(42,-87),(52,-96,'c'),(48,-79),(33,-69),(20,-65),(-7,-64)],
              [((-12,-71),(-18,-85),(-27,-97)),((2,-72),(4,-88),(2,-111)),((18,-72),(30,-87),(33,-103))]),
    'back_3q': ([(-14,-67),(-29,-84),(-39,-108,'c'),(-23,-100),(-14,-88),(-10,-109),(1,-124,'c'),(3,-105),(13,-91),(25,-111),(34,-116,'c'),(29,-94),(40,-86),(47,-96,'c'),(43,-80),(27,-70),(12,-65),(-5,-64)],
                [((-10,-70),(-21,-91),(-29,-99)),((2,-71),(4,-90),(2,-111)),((14,-70),(28,-89),(30,-103))]),
    'back': ([(-21,-68),(-32,-83),(-37,-107,'c'),(-24,-96),(-12,-87),(-10,-108),(1,-124,'c'),(3,-105),(13,-91),(25,-109),(35,-115,'c'),(29,-94),(41,-87),(50,-96,'c'),(46,-80),(30,-70),(15,-65),(-5,-64)],
             [((-12,-71),(-22,-89),(-27,-97)),((2,-70),(4,-88),(2,-111)),((16,-71),(29,-88),(31,-103))]),
}


def hair_mass(c, contour, flows, *, crown=False):
    """A single local silhouette with shaded, tapered sweeps inside it."""
    out = inked(path(contour), c['hair'], c['ink'], W)
    for i, flow in enumerate(flows):
        widths = [0.4] + [3.8 if crown else 5.4] * (len(flow)-2) + [0.5]
        if not c.get('void'):
            out.append(el(path(band(flow, widths)), c['hair_light'], opacity=.64 if i == 0 else .42))
        else:
            out.append(el(path(band(flow, widths)), '#dedede', opacity=.9))
        out.append(el(path(flow, closed=False), 'none', c['hair_dark'], 1.3 if crown else 1.55))
    return out


def projected_lock(c, fig, view, neck):
    """One anatomical right-front lock. Same 3D root, sweep and tip in all
    looks. Its broad surface is white once touched; the Void keeps white
    fill but gains a dark strand boundary. The cloth occludes the middle.
    """
    # (azimuth, height down skull, clearance, vertical lift in cm, half width degrees)
    keys = [(-42,.008,.07,-3.0,1.0),(-48,.052,.075,-2.4,14),
            (-47,.115,.083,-1.7,15),(-38,.19,.081,-1.0,13),
            (-30,.265,.075,-.5,10),(-36,.35,.065,-.2,8),
            (-46,.405,.055,0,0.0)]
    # Sample all rows in the same head coordinates. Clip angular extents to
    # the visible hemisphere before projecting; no far-side patch on the face.
    lo, hi = -view.yaw-89.0, -view.yaw+89.0
    left, right, mid = [], [], []
    for k, (a,b) in enumerate(zip(keys,keys[1:])):
        for j in range(5 + (k == len(keys)-2)):
            t=j/5
            ang,f,clear,lift,w = (scalar_lerp(x,y,t) for x,y in zip(a,b))
            ang *= view.lateral
            aa,bb=max(lo,ang-w),min(hi,ang+w)
            if aa > bb:
                continue
            def local(angle):
                x,y,z=fig.skull.point(angle,fig.fy(f),fig.hh*clear)
                x,y=view.project((x,y+lift*fig.hh/32.4032,z))
                return ((x-neck[0])*UNIT,(y-neck[1])*UNIT)
            left.append(local(aa)); right.append(local(bb)); mid.append(local((aa+bb)/2))
    if len(mid)<2:
        return []
    fill = c['streak'] if c.get('streaked') else c['hair']
    edge = c['ink'] if c.get('streaked') else c['hair_dark']
    shade = c['streak_shade'] if c.get('streaked') else c['hair_light']
    out = inked(path(left+right[::-1], tension=.15), fill, edge, 1.6 if c.get('void') else 1.2)
    out.append(el(path(mid,closed=False,tension=.25), 'none', shade, 1.0))
    return out


def projected_face_marks(c, fig, view, neck):
    """Freckles on the face surface; no bandage or decorative Void mark."""
    if c.get('void'):
        return []
    out=[]
    for a,f,r in ((-28,.60,.95),(-38,.61,.8),(-48,.59,.7),(-16,.62,.65),(-22,.585,.7),(23,.60,.9),(34,.615,.7),(43,.59,.7),(12,.63,.65)):
        a *= view.lateral
        facing=view.facing(a)
        if facing>.18:
            x,y=view.project(fig.head.point(a,fig.fy(f),.18))
            x,y=(x-neck[0])*UNIT,(y-neck[1])*UNIT
            out.append(el(ellipse(x,y,r*max(.5,facing),r*.74),c['freckle']))
    return out


# A work headband, wrapped around the upper forehead and tied LOW at the
# back under the high ponytail. Height is a function of *anatomical* azimuth,
# never of camera yaw. The front is higher than the back. The same cloth
# surface, stitching and knot are projected into every view and every look.
HEADWRAP_FRONT = 0.10  # fraction down the skull
HEADWRAP_BACK = 0.38
HEADWRAP_WIDTH = 0.155
HEADWRAP_CLEARANCE = 0.080


def headwrap_surface(fig: Figure, alpha: float, across: float):
    """3D point at azimuth and fractional width (0 upper edge, 1 lower)."""
    angle = math.radians(alpha)
    frontness = (1 + math.cos(angle)) / 2
    center = HEADWRAP_BACK + (HEADWRAP_FRONT - HEADWRAP_BACK) * frontness
    # The cloth narrows a little as the two ends gather toward the tie.
    width = HEADWRAP_WIDTH * (0.83 + 0.17 * frontness)
    f = center + (across - 0.5) * width
    # The hand-painted cap is fuller than the skull, especially near the
    # crown. The band compresses the hair slightly at its lower edge.
    clearance = fig.hh * (HEADWRAP_CLEARANCE + 0.018 * (1 - across))
    return fig.skull.point(alpha, fig.fy(f), clearance)


def projected_headwrap(c, fig: Figure, view: View, neck):
    """The visible surface of one sloped, finite-width textile loop."""
    def local(p):
        x, y = view.project(p)
        return ((x-neck[0])*UNIT, (y-neck[1])*UNIT)

    # The shared visible-arc calculation also works on non-horizontal
    # rings. Use the middle of the cloth to find the two silhouette ends;
    # the edges and sewn details use the same angular interval.
    ring = [(a, headwrap_surface(fig, a, 0.5)) for a in range(0, 360, 5)]
    angles = [a for a, _ in _front_arc(view, ring)]
    def edge(across):
        ring = [(a, headwrap_surface(fig, a, across)) for a in range(0, 360, 5)]
        return [((x-neck[0])*UNIT, (y-neck[1])*UNIT)
                for _, (x,y) in _front_arc(view, ring)]
    def ribbon(a, b):
        return path(edge(a) + edge(b)[::-1], tension=0.0)

    # The broad folded cloth, a recessed lower fold, and a narrow turned hem.
    ink = outline_ink(c)
    base = ribbon(0, 1)
    out = inked(base, c['band'], ink, 2.8)
    out.append(el(ribbon(0.73, 1.0), c['band_dark']))
    out.append(el(ribbon(0.08, 0.24), c['band_light'], opacity=.75))
    out.append(el(path(edge(.68), closed=False, tension=0.0), 'none', c['band_dark'], 1.0))
    # Short individual stitches in the same cloth coordinates; no arbitrary
    # screen-space lines that jump position when she turns.
    stitch = '#f4f4f4' if c.get('void') else '#db9b80'
    for across in (.29, .84):
        visible = set(angles[1:-1])
        for a in range(0, 360, 10):
            if a not in visible or (a+5)%360 not in visible:
                continue
            pts = [local(headwrap_surface(fig, a+5*t, across)) for t in (.12,.78)]
            if math.dist(*pts) > .7:
                out.append(el(path(pts, closed=False, tension=0.0), 'none', stitch, .75))
    return out


def projected_headwrap_tie(c, fig: Figure, view: View, neck):
    """A compact 3D knot and two tapered cloth ends at the back of the loop.

    The ends hang under gravity and separate laterally. Their depth offsets
    give them a folded profile from the side instead of an edge-on line.
    The caller paints this behind the head in forward views.
    """
    root = headwrap_surface(fig, 180, .52)
    u = fig.hh / 32.4
    def pt(x,y,z):
        p = (root[0]+x*u*view.lateral, root[1]+y*u, root[2]+z*u)
        a,b = view.project(p)
        return ((a-neck[0])*UNIT, (b-neck[1])*UNIT)

    # The ends emerge from the knot, bend away from the head and hang down.
    # Slightly unequal lengths and a folded edge make these read as cloth.
    tails = [
        ([(-.8,.25,-.9),(-2.7,1.8,-1.4),(-4.0,6.8,-2.1),(-2.6,6.1,-2.9),(-1.6,7.3,-3.1),(-.7,3.3,-1.6),(.4,1,-1.0)],
         [(-1.0,1.2,-1.25),(-2.15,3.4,-2.1),(-2.45,5.9,-2.7)]),
        ([(.2,.3,-1.5),(2.3,1.7,-2.0),(3.0,5.7,-3.9),(1.65,5.0,-4.15),(.7,5.9,-3.8),(-.15,3.1,-2.6),(-.7,1.3,-1.6)],
         [(.7,1.3,-1.8),(1.4,3.1,-3.1),(1.5,4.8,-3.9)]),
    ]
    def depth(tail):
        pts = tail[0]
        return sum(view.depth((x*view.lateral,y,z)) for x,y,z in pts)/len(pts)
    out = []
    for contour, fold in sorted(tails, key=depth):
        q = [pt(*v) for v in contour]
        # Notches at the tips, rather than perfect triangular ribbons.
        q[2] += ('c',); q[3] += ('c',); q[4] += ('c',)
        out += inked(path(q), c['band'], outline_ink(c), 2.2)
        out.append(el(path([pt(*v) for v in fold], closed=False), 'none', c['band_dark'], 1.25))
    # A rounded cloth knot with real thickness (ellipsoid, projected hull).
    samples = [pt(2.0*math.sin(t)*math.cos(a),
                  .5+1.65*math.cos(t),
                  -1.15+1.5*math.sin(t)*math.sin(a))
               for t in (0,math.pi/6,math.pi/3,math.pi/2,2*math.pi/3,5*math.pi/6,math.pi)
               for a in (j*math.tau/16 for j in range(16))]
    out += inked(path(hull(samples), tension=0.0), c['band_dark'], outline_ink(c), 2.4)
    out.append(el(path([pt(-.75,-.45,-2.35),pt(-.4,.3,-2.65),pt(.4,1.45,-2.3)],closed=False),
                  'none',c['band_light'],1.6))
    return out


def fia_hair(c, fig, view, neck):
    """Crown and tail, with the accepted headwrap composited above them."""
    key=view.key
    rear=key.startswith('back')
    # Frontal/rear authored silhouettes keep their asymmetrical sweep when
    # the runtime flips the mirrored figure. The other views keep the same
    # directional silhouettes; the single projected lock supplies handedness.
    def orient(points):
        if view.mirrored and key in ('front','back'):
            return [(-p[0],p[1],*p[2:]) for p in points]
        return points
    crown=hair_mass(c,orient(CROWNS[key]),[orient(p) for p in CROWN_FLOW[key]],crown=True)
    outline,flows=(FLAMES if c.get('void') else TAILS)[key]
    tail=hair_mass(c,orient(outline),[orient(p) for p in flows])
    wrap=projected_headwrap(c,fig,view,neck)
    tie=projected_headwrap_tie(c,fig,view,neck)
    crown += projected_lock(c,fig,view,neck)
    crown += wrap
    return crown, tail, tie


def ponytail_pivot(fig, view, neck):
    """High rear hair attachment, shared by the ponytail and the Void flame.

    The tie of the *headband* is lower and deliberately not on this bone.
    """
    p = fig.skull.point(180, fig.fy(.08), fig.hh * .06)
    x, y = view.project(p)
    return ((x-neck[0])*UNIT, (y-neck[1])*UNIT)



def mechanic_coat(c, view):
    """Lapel, reinforced seams and pockets on the torso part, in waist units."""
    seam, light, dark = '#67523d', '#c6aa7d', '#786044'
    out = []
    if view in ('front','front_3q'):
        # A folded facing and a small breast tool pocket. Coordinates are
        # independently selected in each view, never scaled from a full sprite.
        if view == 'front':
            panels = [(-1,0),(1,0)]
        else:
            panels = [(-1,3)]
        for s,dx in panels:
            q = [(dx+s*x,y) for x,y in [(13,-83),(25,-72),(21,-57),(13,-60),(19,-49),(9,-30),(10,-56)]]
            out += inked(path(q),dark,seam,1.6)
            out.append(el(path([(dx+s*14,-81),(dx+s*22,-72),(dx+s*18,-59)],closed=False),'none',light,1.3))
        x = -25 if view == 'front' else -18
        out += inked(path([(x-7,-37),(x+7,-37),(x+6,-21),(x,-18),(x-6,-21)]),dark,seam,1.3)
        out += inked(path([(x-8,-38),(x+8,-38),(x+6,-32),(x,-31),(x-6,-32)]),light,seam,1.2)
        out.append(el(ellipse(x,-33,1.2,1.2),c['brass']))
        out.append(el(path([(x+3,-38),(x+5,-49)],closed=False),'none',c['steel'],2.3))
    elif view.startswith('back'):
        left,right = (-31,31) if view=='back' else (-27,31)
        out.append(el(path([(left,-64),(left*.6,-53),(0,-50),(right*.6,-53),(right,-64)],closed=False),'none',seam,2.1))
        out.append(el(path([(left,-60),(left*.6,-49),(0,-46),(right*.6,-49),(right,-60)],closed=False),'none',light,1.0))
        out.append(el(path([(0,-49),(-1,-19),(1,15)],closed=False),'none',seam,1.5))
        # A sewn-on rectangular repair patch, kept in subdued canvas tones.
        out += inked(path([(-16,-30),(-3,-32),(-2,-17),(-14,-15)]),dark,seam,1.1)
        for y in (-28,-24,-20):
            out.append(el(path([(-15,y),(-13,y+1)],closed=False),'none',light,1.0))
    return out


def mechanic_gear(c, view, at):
    # Reuse the same belt and pouch construction. A larger open-ended wrench
    # is visible above the pouch even at gameplay scale.
    out = belt(c, view) + pouch(c, view, at)
    if not view.startswith('back'):
        x = POUCH_X[view] + at[0] + 11
        y = -24 + at[1] - 16
        jaw = path([(x-5,y+4),(x-7,y-6,'c'),(x-2,y-4),(x-1.8,y+0.5),
                    (x+1.8,y+0.5),(x+2,y-4),(x+7,y-6,'c'),(x+5,y+4),(x+2.6,y+7),(x-2.6,y+7)])
        out += inked(jaw,c['steel'],c['ink'],1.6)
        out.append(el(path([(x-5.4,y-4),(x-3.5,y+2)],closed=False),'none',c['steel_light'],1.4))
    return out


def coat_sections(fig, view, waist, side):
    """Project the same split canvas duster in every view.

    The top follows the existing coat shell. The hem has a wider front
    opening and a narrow rear vent. Two overlapping articulated sections
    share this rest geometry; neither is bound to the thigh.
    """
    ctx = make_ctx(fig, view, Canvas(UNIT, (0, 0)))
    top = fig.y_belt - 0.7 * fig.k
    bottom = ctx.plan['outer_hem'] - 1.4 * fig.k
    shell = outer_shell(ctx)
    loft = skirt_loft(fig, top, bottom, .55 * fig.k, 1.30, base=shell)
    sign = -1 if side == 'near' else 1

    def row(u):
        y = scalar_lerp(top, bottom, u)
        # Closed at the belt; the opening fans out towards the hem.
        front = scalar_lerp(12, 39, u)
        rear = 180 - 8 * max(0, (u - .45) / .55)
        ring = [view.project(loft.point(sign * scalar_lerp(front, rear, i / 32), y)) for i in range(33)]
        a, b = min(ring), max(ring)
        return tuple(((q[0] - waist[0]) * UNIT, (q[1] - waist[1]) * UNIT) for q in (a, b))

    def at(u, x):
        a, b = row(u)
        return lerp(a, b, x)

    # The rear quarter hangs behind the leg, rather than drawing a front
    # skirt on top of both legs. In head-on views both outer faces are visible.
    root = at(.0, .5)
    knee = at(.54, .5)
    return at, root, knee


def coat_panel_art(c, at, view, side, lower):
    """Draw one piece of cloth with continuous vertical folds and a soft hem.

    The lower piece underlaps the upper by ~16% of the length. There is no
    outlined horizontal hinge; the separate pieces read as one cloth panel.
    """
    void = c.get('void', False)
    ink = outline_ink(c)
    base = ('#101010' if side == 'near' else '#090909') if void else ('#ae9064' if side == 'near' else '#9b7d55')
    shadow = '#292929' if void else ('#866b49' if side == 'near' else '#755c40')
    light = '#555555' if void else '#d0b386'
    seam = '#777777' if void else '#69523a'
    start, end = (.43, 1.0) if lower else (0.0, .65)
    steps = [scalar_lerp(start, end, i / 5) for i in range(6)]
    # Taper the concealed overlap: the edge does not jut out when bending.
    def p(u, x):
        inset = .06 * max(0, 1 - (u - start) / .17) if lower else 0
        q=at(u, scalar_lerp(inset, 1-inset, x))
        if void:
            # Retain the belt and articulated hem pivot. Broaden the lower
            # skirt around the original loft so both sides read as a duster
            # caught in a rising field, rather than trousers with thin tabs.
            center=at(u,.5)
            widen=1+.28*u*u
            q=(center[0]+(q[0]-center[0])*widen,q[1])
        return q
    left = [p(u, 0) for u in steps]
    right = [p(u, 1) for u in steps]
    if lower and void:
        # Curved tongues with varied lengths and directions, instead of
        # attaching a second strip of regular triangles to a finished hem.
        hem = []
        for frac, extra, drift in ((0,0,0),(.07,13,-4),(.16,43,-12),(.28,14,-5),(.36,5,0),(.46,25,-4),(.54,49,-7),(.65,14,1),(.74,5,0),(.86,36,10),(.94,10,3),(1,0,0)):
            x, y = p(end, frac)
            hem.append((x+drift,y+extra) + (('c',) if frac in (.16,.53,.84) else ()))
    elif lower:
        hem = [p(end,0), tuple(v+d for v,d in zip(p(end,.26),(0,2))),
               tuple(v+d for v,d in zip(p(end,.70),(0,3))),p(end,1)]
    else:
        hem = [p(end,0),p(end,.5),p(end,1)]
    contour = left[:-1] + hem + list(reversed(right[:-1]))
    out = [el(path(contour), base)]
    # Long soft folds share their positions at the hinge in both pieces.
    out.append(el(path([p(u,.08) for u in steps] + [p(u,.28) for u in reversed(steps)]), shadow))
    out.append(el(path([p(u,.67) for u in steps] + [p(u,.78) for u in reversed(steps)]), light, opacity=.40))
    if void:
        # A bright tapered flow line follows each actual coat panel; it is
        # not a frame-space sticker. The upper and lower sections overlap.
        if lower:
            for u,x,wide in ((.49,.18,.14),(.53,.60,.11)):
                q = p(1.,x+.10)
                ribbon = [p(u,x),p(.73,x-.07),p(.88,x-.02),
                          (q[0]-3,q[1]+17,'c'),p(.90,x+.10),p(.74,x+wide),p(u,x+wide)]
                out.append(el(path(ribbon), '#f1f1f1'))
        else:
            out.append(el(path([p(.08,.16),p(.27,.12),p(.46,.23),p(.63,.25),
                                p(.48,.32),p(.24,.22)], tension=.32),'#bcbcbc'))
    # Draw exterior edge lines but not the top/bottom articulation seam.
    if lower:
        out.append(el(path(left[:-1]+hem+list(reversed(right[:-1])), closed=False), 'none', ink, W))
        if not void:
            out.append(el(path([p(.955, .08),p(.97,.50),p(.955,.92)], closed=False), 'none', seam, 1.1))
            out.append(el(path([p(.935,.08),p(.95,.50),p(.935,.92)], closed=False), 'none', light, 1.1))
    else:
        out += [el(path(edge, closed=False), 'none', ink, W) for edge in (left,right)]
        # A canvas patch pocket has a folded flap and two reinforced corners.
        # Its entire drawing lives on the upper panel, not on the hem.
        pocket = not view.startswith('back') and (side == 'near' or view == 'front')
        if pocket:
            x,y = p(.37,.50)
            a,b = p(.37,0),p(.37,1)
            w = min(12.0, max(6.0, (b[0]-a[0])*.31))
            h = 12.0
            pocket_fill = '#171717' if void else '#987b54'
            pocket_ink = ink if void else seam
            out += inked(path([(x-w,y-h),(x+w,y-h),(x+w,y+6),(x+w*.65,y+h),(x-w*.65,y+h),(x-w,y+6)]),pocket_fill,pocket_ink,1.5)
            out += inked(path([(x-w-1,y-h-1),(x+w+1,y-h-1),(x+w,y-h+6),(x,y-h+9),(x-w,y-h+6)]),base,pocket_ink,1.4)
            out.append(el(ellipse(x,y-h+4,1.3,1.3),c['brass']))
            out.append(el(path([(x-w+3,y-h+10),(x-w+3,y+5),(x-w*.55,y+h-3)],closed=False),'none',light,1.0))
    out.append(el(path([p(u,.91) for u in steps], closed=False), 'none', light, 1.4))
    return out


@lru_cache(maxsize=1)
def shared_coat_pivots():
    """The normal Fia overlay is the shared garment-rig reference.

    Different outer finishes or flare values can change a computed loft
    by a fraction of a centimeter. A hybrid transformation, however,
    requires the same coat attachment joints in every look. Keep the
    authored reference pivots even when the Void silhouette changes.
    """
    ref=ET.parse(OVERLAYS / 'fia.overlay.svg').getroot()
    return {(cell.get('data-view'), cell.get('data-figure')=='mirrored',
             group.get('data-overlay-bone')):
            tuple(map(float, group.get('data-overlay-pivot').split()))
            for cell in ref for group in cell
            if (group.get('data-overlay-bone') or '').endswith(('coat','coat_hem'))}


def coat_groups(c, fig, dv, J):
    view = dv.view
    groups = []
    # Always replace the generated halves and the opaque thigh backings.
    # Keep part names stable for the three-form transformation contract.
    for side in ('far','near'):
        at, root, hem = coat_sections(fig, view, dv.joints['waist'], side)
        name = f'{side}_skirt__outer'
        bone = f'{side}_coat'
        if c.get('void') or c.get('touched'):
            shared=shared_coat_pivots()
            root=shared[view.key,view.mirrored,bone]
            hem=shared[view.key,view.mirrored,f'{bone}_hem']
        z = 32.5 if side == 'near' else (5.4 if abs(view.s) > .5 and view.c >= 0 else 32.0)
        groups += [
            group(name,'replace','waist','trunk trunk',J['waist'],
                  coat_panel_art(c, at, view.key, side, False), bone=bone, parent='torso',pivot=root,z=z),
            group(name,'over','waist','trunk trunk',J['waist'],
                  coat_panel_art(c, at, view.key, side, True), bone=f'{bone}_hem',parent=bone,pivot=hem,z=z-.05),
        ]
    for part in dv.parts:
        if part.name.endswith('__outer_drape') or ('_skirt_lower__outer' in part.name):
            groups.append(group(part.name,'replace','waist','trunk trunk',J['waist'],[]))
    return groups


# ---- the document -------------------------------------------------------------------------------------

def group(part, mode, anchor, scale, at, els, gear=False, *, bone=None, pivot=None, z=None, parent=None):
    g = f'  <g data-overlay-part="{part}" data-overlay-mode="{mode}" data-overlay-anchor="{anchor}" data-overlay-scale="{scale}"'
    if gear:
        g += ' data-overlay-gear="true"'
    if bone is not None:
        g += f' data-overlay-bone="{bone}" data-overlay-pivot="{pivot[0]:.4f} {pivot[1]:.4f}"'
    if parent is not None:
        g += f' data-overlay-parent="{parent}"'
    if z is not None:
        g += f' data-overlay-z="{z:g}"'
    g += f' transform="translate({at[0]:.2f},{at[1]:.2f})">'
    return "\n".join([g] + ["    " + e for e in els] + ["  </g>"])


def write(look: str) -> Path:
    c = LOOKS[look]
    data = yaml.safe_load((DATA / f"{look}.chargen.yaml").read_text())
    data.pop("overlay", None)
    spec = complete(data)
    fig, drawn = draw_views(spec, (*CAMERAS, *mirrored_views()))
    ref = " ".join(f"{k}:{MEASURES[k](fig):g}" for k in ("height", "head", "trunk", "leg"))
    cells = []
    for i, dv in enumerate(drawn):
        key = dv.view.key
        cv = Canvas(UNIT, (i * CELL_W + CELL_W / 2.0, GROUND))
        J = {k: cv.xy(p) for k, p in dv.joints.items()}
        crown, tail, tie = fia_hair(c, fig, dv.view, dv.joints['neck'])
        rear = key.startswith('back')
        # The rear tail overlaps the crown; the lower cloth tie stays fixed.
        # Forward views keep both behind the head as before.
        tail_z = 52.005 if rear else next(p.z for p in dv.parts if p.name == 'hair_back')
        tie_z = 52.01 if rear else tail_z + .01
        pivot = ponytail_pivot(fig, dv.view, dv.joints['neck'])
        gs = [
            group("hair", "replace", "neck", "head head", J["neck"], crown),
            group("hair_back", "replace", "neck", "head head", J["neck"], tail,
                  bone="ponytail", pivot=pivot, z=tail_z),
            group("hair", "over", "neck", "head head", J["neck"], tie, z=tie_z),
        ]
        marks = projected_face_marks(c, fig, dv.view, dv.joints["neck"])
        if marks:
            gs.append(group("head", "over", "neck", "head head", J["neck"], marks))
        # The pouch hangs from the belt, so it is drawn with it, over the coat.
        hip_at = tuple(J["near_hip"][k] - J["waist"][k] for k in range(2))
        if c.get("void"):
            coat_detail = belt(c, key) + pouch(c, key, hip_at)
        else:
            coat_detail = mechanic_coat(c, key) + mechanic_gear(c, key, hip_at)
        gs.append(group("torso__outer", "over", "waist", "trunk trunk", J["waist"], coat_detail))
        gs += coat_groups(c, fig, dv, J)
        if c.get("touched"):
            for side in ("near", "far"):
                e = (J[f"{side}_elbow"][0] - J[f"{side}_wrist"][0], J[f"{side}_elbow"][1] - J[f"{side}_wrist"][1])
                gs.append(group(f"{side}_arm_l", "over", f"{side}_wrist", "trunk trunk", J[f"{side}_wrist"], creep(c, e, fig.arm_r)))
        for side in ("near", "far"):
            gs += [
                group(f"{side}_arm_l__outer", "replace", f"{side}_elbow", "trunk trunk", J[f"{side}_elbow"], []),
                group(f"{side}_arm_u__outer", "over", f"{side}_elbow", "trunk trunk", J[f"{side}_elbow"], coat_cuff(c, key)),
            ]
        figure = ' data-figure="mirrored"' if dv.view.mirrored else ""
        cells.append(f'<g data-view="{key}"{figure}>\n' + "\n".join(gs) + "\n</g>")
    w = CELL_W * len(drawn)
    svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{CELL_H:g}mm" '
           f'viewBox="0 0 {w:g} {CELL_H:g}" data-overlay-ref="{ref}">\n'
           f"<!-- GENERATED by scripts/draw_fia_overlays.py ({look}): edit the script and run it again, not this file.\n"
           "     Overlay art for Fia (chargen/overlay.py). Each group draws one rig part of one view, in SVG units\n"
           "     with its anchor joint at (0, 0); its transform only places it over the chargen SVG for an editor. -->\n"
           + "\n".join(cells) + "\n</svg>\n")
    out = OVERLAYS / f"{look}.overlay.svg"
    out.write_text(svg)
    return out


if __name__ == "__main__":
    for look in sys.argv[1:] or list(LOOKS):
        print(write(look))
