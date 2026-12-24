"""Draw Fia's overlays: ``data/overlays/fia.overlay.svg`` (her own look),
``fia_touched.overlay.svg`` (the void's first traces) and
``fia_void.overlay.svg`` (embraced by the void), hand-placed art over the
generated parts of ``data/characters/fia/*.chargen.yaml`` (``chargen.overlay``;
the target is ``targets/characters/fia.py``).

The SVG files are generated: edit the shapes here and run it again::

    python scripts/draw_fia_overlays.py            # every look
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
from ambition_sprite2d_renderer.chargen.overlay import MEASURES, OVERLAYS, parse_d  # noqa: E402
from ambition_sprite2d_renderer.chargen.rig import CELL_H, CELL_W, GROUND, UNIT, draw_views, mirrored_views  # noqa: E402
from ambition_sprite2d_renderer.chargen.spec import complete  # noqa: E402
from ambition_sprite2d_renderer.chargen.svgout import Canvas  # noqa: E402
from ambition_sprite2d_renderer.targets.characters._fia_head import left_side  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "ambition_sprite2d_renderer" / "data" / "characters" / "fia"

LOOKS = {
    "fia": dict(
        ink="#14110f", hair="#3b2418", hair_dark="#25150d", hair_light="#6b4932", streak="#efe8dc", streak_shade="#c4b9a6",
        band="#a8322d", band_dark="#741d1a", band_light="#cf5b50", freckle="#a35d3d",
        cuff="#8c6c44", cuff_dark="#5e4428", leather="#4a3123", leather_dark="#2e1d14", leather_light="#6e4c35", brass="#c99a45",
        steel="#9aa0a6", steel_dark="#5d6268", steel_light="#d6dade", lining="#8e2a28",
        outer="#bb8c4f", outer_dark="#94693a", outer_light="#d3a768", seam="#6d4b28", coat_lining="#5d4028",
        skin="#d9a17b", shirt="#ecdcb6", shirt_dark="#cbb78c", shirt_light="#f8efd6",
        boot="#64412e", boot_dark="#472c1f", boot_light="#825941", sole="#2b1b14",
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

# ---- the body: belt over the coat, pouch, rolled sleeves, wrist cuffs -------------------------------

#: The collar stands in front of the neck and under the head and hair; its far
#: side is behind the neck.
COLLAR_Z = 34.6
COLLAR_BACK_Z = 25.9


def turned(points, degrees):
    """``points`` turned about the anchor, so a cuff sits square on its limb."""
    k, n = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(p[0] * k - p[1] * n, p[0] * n + p[1] * k, *p[2:]) for p in points]


def _ginked(d, fill, c, w=W):
    return inked(d, fill, outline_ink(c), w)


def line(points, color, width=FINE, opacity=1.0):
    return el(path(points, closed=False), "none", color, width, opacity)


#: The belt across the coat, per view: left end, right end, and the buckle (None: not seen).
BELT = {"front": (-39, 39, 0), "front_3q": (-37, 37, 22), "side": (-31, 30, None), "back_3q": (-37, 37, None), "back": (-39, 39, None)}
POUCH_X = {"front": -30, "front_3q": -24, "side": -8, "back_3q": 26, "back": 30}


def belt(c, view):
    x0, x1, buckle = BELT[view]
    sag = {"front": 2.0, "front_3q": 2.5, "side": 1.0, "back_3q": -1.5, "back": -1.5}[view]
    mid = (x0 + x1) / 2
    top, bottom = [(x0, 15), (mid, 15 + sag), (x1, 15)], [(x1, 27), (mid, 27 + sag), (x0, 27)]
    def corners(run):
        return [(*run[0], "c"), run[1], (*run[2], "c")]
    out = _ginked(path(corners(top) + corners(bottom)), c["leather"], c)
    out.append(line([(x0 + 2, 17.6), (mid, 17.6 + sag), (x1 - 2, 17.6)], c["leather_light"], 1.8))
    if buckle is not None:
        y = 21.2 + sag * (1 - ((buckle - mid) / (x1 - mid)) ** 2)
        wide = 8.5 if view == "front" else 7.5
        out += _ginked(rect(buckle, y, wide * 2, 15), c["brass"], c, 2.2)
        out += _ginked(rect(buckle, y, wide * 2 - 7, 7.5), c["leather_dark"], c, 1.2)
        out.append(line([(buckle - 1, y), (buckle + wide - 2, y)], c["brass"], 2.0))
    return out


def pouch(c, view):
    """The tool pouch on the belt at her near hip."""
    x, half = POUCH_X[view], 9.5
    body = path([(x - half, 19, "c"), (x + half, 19, "c"), (x + half + .5, 38), (x + half - 3, 42), (x - half + 3, 42), (x - half - .5, 38)])
    flap = path([(x - half - 1, 17, "c"), (x + half + 1, 17, "c"), (x + half, 28), (x, 31), (x - half, 28)])
    out = _ginked(body, c["leather"], c, 2.4) + _ginked(flap, c["leather_light"], c, 2.0)
    out.append(el(ellipse(x, 27, 1.7, 1.7), c["brass"]))
    return out


#: The coat above the belt, per view, in waist units. ``panels``: the cloth, as
#: closed contours, far to near. ``shade`` / ``light``: cel planes inside it.
#: ``lapels``: turned facings with their notch. ``seams``: sewn lines.
COAT = {
    "front": dict(
        panels=[[(-17, -92, "c"), (-31, -84), (-43, -70), (-44, -54), (-40, -28), (-37, 0), (-39, 25, "c"), (-13, 26, "c"), (-12, -10), (-11, -50), (-10, -80)],
                [(17, -92, "c"), (31, -84), (43, -70), (44, -54), (40, -28), (37, 0), (39, 25, "c"), (13, 26, "c"), (12, -10), (11, -50), (10, -80)]],
        shade=[[(-44, -56), (-34, -40), (-30, -12), (-31, 25, "c"), (-39, 25, "c"), (-37, 0)],
               [(-13, 2), (-23, 6), (-30, 14), (-20, 11), (-13, 12)],
               [(44, -56), (31, -44), (25, -20), (25, 25, "c"), (39, 25, "c"), (37, 0)],
               [(-13, -32), (-22, -30), (-31, -37), (-23, -23), (-13, -23)], [(13, -32), (22, -30), (31, -37), (23, -23), (13, -23)]],
        light=[],
        lapels=[[(-13, -91, "c"), (-28, -73, "c"), (-22, -69, "c"), (-29, -62, "c"), (-12, -28, "c"), (-9, -60)],
                [(13, -91, "c"), (28, -73, "c"), (22, -69, "c"), (29, -62, "c"), (12, -28, "c"), (9, -60)]],
        seams=[]),
    "front_3q": dict(
        panels=[[(15, -89, "c"), (28, -82), (37, -70), (38, -56), (42, -38), (40, -18), (36, 4), (37, 25, "c"), (31, 26, "c"), (31, 0), (34, -30), (27, -62)],
                [(-20, -92, "c"), (-30, -82), (-38, -68), (-40, -52), (-37, -24), (-35, 0), (-38, 25, "c"), (13, 27, "c"), (13, 0), (16, -30), (9, -60), (-1, -86)]],
        shade=[[(-40, -54), (-29, -42), (-22, -14), (-24, 25, "c"), (-38, 25, "c"), (-35, 0)],
               [(15, -27), (2, -21), (-12, -29), (-1, -11), (14, -12)],
               [(13, 6), (0, 9), (-10, 17), (2, 14), (13, 14)]],
        light=[],
        lapels=[[(17, -88, "c"), (31, -70, "c"), (28, -66, "c"), (35, -60, "c"), (35, -30, "c"), (28, -62)],
                [(-3, -89, "c"), (-15, -69, "c"), (-8, -65, "c"), (-13, -57, "c"), (15, -24, "c"), (9, -60)]],
        seams=[]),
    "side": dict(
        panels=[[(-22, -92, "c"), (-28, -72), (-30, -46), (-29, -18), (-29, 6), (-31, 25, "c"), (30, 26, "c"), (30, 4), (35, -20), (37, -40), (30, -62), (17, -84), (6, -92, "c")]],
        shade=[[(-30, -48), (-18, -38), (-12, -10), (-15, 25, "c"), (-31, 25, "c"), (-29, 4)],
               [(35, -24), (22, -18), (10, -24), (20, -6), (31, -2)]],
        light=[],
        lapels=[[(13, -87, "c"), (9, -70, "c"), (16, -68, "c"), (15, -59, "c"), (36, -31, "c"), (30, -62), (20, -81)]],
        seams=[[(28, -10), (25, 24)]]),
    "back_3q": dict(
        panels=[[(-20, -92, "c"), (-33, -82), (-40, -66), (-39, -48), (-37, -20), (-35, 4), (-38, 25, "c"), (38, 25, "c"), (36, 4), (39, -18), (41, -42), (38, -66), (27, -84), (16, -92, "c")]],
        shade=[[(-40, -58), (-28, -44), (-24, -12), (-27, 25, "c"), (-38, 25, "c"), (-35, 4)],
               [(-6, 8), (6, 4), (18, 8), (8, 14), (-4, 25), (-10, 25)]],
        light=[],
        lapels=[],
        seams=[[(-39, -59), (0, -53), (39, -58)], [(1, -53), (3, -20), (1, 15)]]),
    "back": dict(
        panels=[[(-18, -92, "c"), (-33, -84), (-43, -70), (-44, -54), (-41, -26), (-37, 2), (-39, 25, "c"), (39, 25, "c"), (37, 2), (41, -26), (44, -54), (43, -70), (33, -84), (18, -92, "c")]],
        shade=[[(-44, -56), (-32, -42), (-27, -12), (-29, 25, "c"), (-39, 25, "c"), (-37, 2)],
               [(-14, 7), (0, 3), (14, 7), (6, 14), (0, 25), (-6, 14)]],
        light=[],
        lapels=[],
        seams=[[(-43, -59), (0, -53), (43, -59)], [(0, -53), (0, 15)]]),
}


def coat_body(c, view):
    art = COAT[view]
    out = []
    for contour in art["panels"]:
        out += _ginked(path(contour), c["outer"], c)
    out += [el(path(p), c["outer_dark"]) for p in art["shade"]]
    # The coat's own outline again, over the shade that meets it.
    out += [el(path(p), "none", outline_ink(c), W * .55) for p in art["panels"]]
    out += [line(p, c["seam"], 1.8) for p in art["seams"]]
    for lapel in art["lapels"]:
        out += _ginked(path(lapel, tension=.35), c["outer_light"], c, 2.4)
    return out


#: The stand collar: the wings in front of the neck, and the band behind it.
COLLAR = {
    "front": ([[(-17, -106, "c"), (-27, -91, "c"), (-23, -78, "c"), (-9, -86, "c"), (-13, -96)],
               [(17, -106, "c"), (27, -91, "c"), (23, -78, "c"), (9, -86, "c"), (13, -96)]],
              [(-17, -106, "c"), (0, -109), (17, -106, "c"), (20, -86, "c"), (-20, -86, "c")]),
    "front_3q": ([[(14, -105, "c"), (24, -89, "c"), (29, -75, "c"), (17, -84, "c"), (12, -95)],
                  [(-24, -108, "c"), (-29, -90, "c"), (-14, -75, "c"), (-1, -85, "c"), (-9, -95)]],
                 [(-24, -108, "c"), (-6, -109), (14, -105, "c"), (18, -86, "c"), (-24, -88, "c")]),
    "side": ([[(-21, -104, "c"), (-25, -97), (-27, -89, "c"), (-8, -85), (8, -75, "c"), (17, -85, "c"), (12, -97, "c"), (-4, -100)]],
             [(-21, -104, "c"), (-8, -107), (12, -98, "c"), (10, -88, "c"), (-22, -88, "c")]),
    "back_3q": ([[(-18, -99, "c"), (-25, -93), (-33, -85, "c"), (-20, -84), (-3, -87), (14, -83), (27, -83, "c"), (21, -93), (14, -101, "c"), (-3, -97)]],
                [(-18, -99, "c"), (-3, -104), (14, -101, "c"), (13, -90, "c"), (-17, -90, "c")]),
    "back": ([[(-16, -100, "c"), (-23, -94), (-32, -86, "c"), (-18, -84), (0, -87.5), (18, -84), (32, -86, "c"), (23, -94), (16, -100, "c"), (0, -96.5)]],
             [(-16, -100, "c"), (0, -104), (16, -100, "c"), (15, -90, "c"), (-15, -90, "c")]),
}

#: Her shirt at the throat, open one button: the bare V, and the two points of
#: the shirt collar.
THROAT = {
    "front": ([(-10, -92, "c"), (0, -96), (10, -92, "c"), (0, -70, "c")],
              [[(-11, -96, "c"), (-13, -84, "c"), (-7, -74, "c"), (0, -70, "c"), (-5, -84)],
               [(11, -96, "c"), (13, -84, "c"), (7, -74, "c"), (0, -70, "c"), (5, -84)]]),
    "front_3q": ([(-6, -92, "c"), (4, -96), (15, -92, "c"), (12, -70, "c")],
                 [[(16, -95, "c"), (21, -84, "c"), (18, -75, "c"), (12, -70, "c"), (12, -84)],
                  [(-7, -95, "c"), (-4, -82, "c"), (3, -73, "c"), (12, -70, "c"), (3, -84)]]),
}


def collar_front(c, view):
    out = []
    if view in THROAT:
        bare, points = THROAT[view]
        out.append(el(path(bare), c["skin"]))
        for point in points:
            out += _ginked(path(point, tension=.35), c["shirt_light"], c, 1.8)
    for i, wing in enumerate(COLLAR[view][0]):
        far = view == "front_3q" and i == 0
        out += _ginked(path(wing, tension=.35), c["outer"] if far else c["outer_light"], c, 2.6)
    return out


def collar_back(c, view):
    return _ginked(path(COLLAR[view][1], tension=.35), c["coat_lining"], c, 2.6)


# Her joints are round shapes that overlap, so they hold at any bend: each limb
# piece ends in the same circle about the joint, and a cap at the joint paints
# over both pieces. Points are along the limb: x across it, y from its root.

SLEEVE = 15.6  # half the sleeve's width at the shoulder
KNEE = 18.6    # half the trouser leg's width at the knee


def along(points, degrees):
    return [tuple(q) for q in turned(points, degrees)]


def tapered_edge(points, w=W * 1.85, ends=(.10, .10)):
    """The ink along an edge, thin where the edge runs into a joint. It goes
    under the fill, which covers its inner half."""
    pts = [q[:2] for q in smooth_points(points)]
    n = len(pts) - 1
    return el(path(band(pts, [w * min(1.0, i / n / ends[0], (n - i) / n / ends[1]) + .1 for i in range(n + 1)])), "INK")


def smooth_points(points, steps=6):
    """Points along the open Catmull-Rom curve through ``points``."""
    out = []
    n = len(points)
    for i in range(n - 1):
        p0, p1, p2, p3 = (points[max(0, min(n - 1, i + k))] for k in (-1, 0, 1, 2))
        for j in range(steps):
            t = j / steps
            out.append(tuple(.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                                   + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return out + [tuple(points[-1][:2])]


def limb_piece(c, degrees, sides, contour, fill, *, whole=False, ends=(.10, .10)):
    """A limb piece: its ink under its fill. ``whole`` inks all of it, for a
    limb with no backing behind the trunk."""
    ink = outline_ink(c)
    if whole:
        return inked(path(along(contour, degrees)), fill, ink, W)
    return [tapered_edge(along(side, degrees), ends=ends).replace("INK", ink) for side in sides] + [el(path(along(contour, degrees)), fill)]


def sleeve(c, degrees, length, *, whole):
    """The coat sleeve from a round shoulder to the elbow."""
    r, L = SLEEVE, length
    left = [(-r, 0), (-r - .4, .25 * L), (-r + 1.0, .6 * L), (-14.5, L)]
    right = [(-x, y) for x, y in left]
    cap = [(r * .72, -r * .72), (0, -r), (-r * .72, -r * .72)]
    contour = left + [(0, L + 8)] + right[::-1] + cap
    out = limb_piece(c, degrees, ([(-r, 6), *left[1:]], [(r, 10), *right[1:]]), contour, c["outer"], whole=whole, ends=(.34, .02))
    out.append(el(path(along([(-r + .6, 2), (-r + .2, .3 * L), (-14, L), (-7, L), (-9.5, .5 * L), (-12, .15 * L)], degrees)), c["outer_dark"]))
    # The armhole seam, and the pull of the cloth toward it.
    out.append(line(along([(-r + 3, -4), (-7, -r + 3.6), (7, -r + 3.6), (r - 3, -4)], degrees), c["seam"], 1.2, .55))
    out.append(line(along([(r - 4, .30 * L), (3, .38 * L), (-3, .36 * L)], degrees), c["seam"], 1.2, .6))
    return out


def sleeve_backing(c, degrees, length):
    """The sleeve's whole outline, behind the trunk: seen where it is clear."""
    r, L = SLEEVE, length
    contour = [(-r, 0), (-r - .4, .25 * L), (-r + 1, .6 * L), (-14.5, L), (0, L + 8), (14.5, L), (r - 1, .6 * L), (r + .4, .25 * L), (r, 0),
               (r * .72, -r * .72), (0, -r), (-r * .72, -r * .72)]
    return inked(path(along(contour, degrees)), c["outer"], outline_ink(c), W)


def sleeve_bunch(c, degrees):
    """The coat sleeve pushed up above the elbow. It has no line across its top,
    where it is one cloth with the sleeve; its end is round, so the shirt roll
    turns out from under it."""
    edge = [(-14.9, -22), (-15.6, -12), (-16.4, -4), (-12, 2.6), (0, 4.8), (12, 2.6), (16.4, -4), (15.6, -12), (14.9, -22)]
    out = [tapered_edge(along(edge, degrees), 5.4, ends=(.16, .16)).replace("INK", outline_ink(c)),
           el(path(along(edge + [(0, -22)], degrees)), c["outer"])]
    out.append(el(path(along([(-15.6, -4.4), (-8, -.6), (8, -.6), (15.6, -4.4), (11.6, 2), (0, 4.2), (-11.6, 2)], degrees)), c["outer_dark"]))
    # Creases that wrap the arm, deeper on the inside of the bend.
    for fold in ([(-15.4, -14), (-5, -10.6), (4, -12)], [(15.4, -9), (6, -6.4), (-2, -7.6)]):
        out.append(el(path(band(along(fold, degrees), [.4, 2.0, .4])), c["outer_dark"]))
    return out


def shirt_roll(c, degrees):
    """The shirt sleeve rolled at the elbow. It is on the forearm, which comes
    out of it, and it covers the forearm's round end."""
    out = _ginked(path(along([(-14, -11), (0, -15), (14, -11), (17, -2), (17.2, 6), (15.4, 12.5), (0, 15), (-15.4, 12.5), (-17.2, 6), (-17, -2)], degrees)), c["shirt"], c, 2.6)
    out.append(el(path(along([(-16.4, 6), (-5, 9.4), (15.8, 7.6), (14.6, 11.8), (0, 14.3), (-14.6, 11.8)], degrees)), c["shirt_dark"]))
    out.append(line(along([(-11, 4), (-3, 7), (6, 6)], degrees), c["seam"], 1.1))
    return out


def arm_shadow(c, degrees):
    """The shadow that the roll casts on her forearm."""
    return el(path(along([(-11.5, 8), (11.5, 8), (11, 16.5), (0, 19.5), (-11, 16.5)], degrees)), "#000000", opacity=.20)


def thigh(c, cloth, degrees, length):
    """A trouser leg from the hip to a round knee."""
    L, k = length, KNEE
    left = [(-18, -16), (-21.5, 4), (-23, .28 * L), (-21, .66 * L), (-k, L), (-k * .80, L + k * .60)]
    right = [(-x, y) for x, y in left]
    contour = [(-15, -20)] + left + [(0, L + k)] + right[::-1] + [(15, -20)]
    out = limb_piece(c, degrees, (left, right), contour, cloth[0])
    out.append(el(path(along([(-20.6, 2), (-22, .3 * L), (-k + .6, L), (-9, L + 6), (-10, .6 * L), (-15, .2 * L)], degrees)), cloth[1]))
    # Folds that pull to the knee.
    for fold in ([(k - 2, L - 10), (6, L - 5), (-3, L - 7)], [(k - 1, L + 1), (7, L + 5), (-1, L + 4)]):
        out.append(el(path(band(along(fold, degrees), [0.4, 1.9, 0.4])), cloth[1]))
    return out


def shin(c, cloth, degrees):
    """The trouser leg from the round knee into the boot, full above its cuff."""
    k = KNEE
    left = [(-k, 0), (-k - .8, 9), (-k + .8, 18), (-14, 28), (-12, 44)]
    right = [(-x, y) for x, y in left]
    contour = [(-k * .72, -k * .72)] + left + right[::-1] + [(k * .72, -k * .72), (0, -k)]
    out = limb_piece(c, degrees, ([(-k * .8, -k * .6), *left], [(k * .8, -k * .6), *right]), contour, cloth[0])
    out.append(el(path(along([(-k + .4, -2), (-k - .4, 9), (-k + 1.4, 18), (-13, 28), (-8, 34), (-10, 12)], degrees)), cloth[1]))
    for fold in ([(k, 14), (8, 18), (0, 15)], [(-k + 2, 19), (-8, 22), (-2, 20)]):
        out.append(el(path(band(along(fold, degrees), [0.4, 2.0, 0.4])), cloth[1]))
    return out


def hip_edge(c, dv, waist):
    """The outline of her far hip, where it is in front of the far arm: the
    generated one is behind that arm."""
    part = next(p for p in dv.parts if p.name == "pelvis__legwear")
    rows = {}
    for e in part.els:
        if e.fill == "none":
            continue
        for _, pts in parse_d(e.d):
            for x, y in pts:
                key = round((y - waist[1]) / 7)
                rows[key] = max(rows.get(key, -1e9), x - waist[0])
    edge = [(rows[k], 7.0 * k) for k in sorted(rows) if 17 <= 7 * k <= 60]
    return [tapered_edge(edge, ends=(.05, .5)).replace("INK", outline_ink(c))]


def knee_backing(c, cloth):
    """The knee's round outline, behind both pieces of the leg."""
    return inked(ellipse(0, 0, KNEE, KNEE), cloth[0], outline_ink(c), W)


def glove_cuff(c, degrees):
    """The flared top of her glove at the wrist."""
    out = _ginked(path(turned([(-12, -15, "c"), (0, -13), (12, -15, "c"), (9, 0), (0, 2), (-9, 0)], degrees)), c["leather"], c, 2.6)
    out.append(line(turned([(-10, -11), (0, -9), (10, -11)], degrees), c["leather_light"], 1.5))
    return out


#: Each boot's shaft around the ankle: the left and right edges by height.
SHAFT = {"front": (0, 0), "front_3q": (-1, 1), "side": (-2, 1), "back_3q": (0, 1), "back": (0, 0)}


def sole_line(dv, side):
    """The lowest line of the generated shoe in this view: the drawn sole
    stands on it, so the planted-foot poses keep their contact."""
    part = next(p for p in dv.parts if p.name == f"{side}_foot__footwear")
    ys = [y for e in part.els if e.d for _, pts in parse_d(e.d) for _, y in pts]
    return max(ys)


def boot_shaft(c, view):
    lean, _ = SHAFT[view]
    shaft = [(-16 + lean, -52, "c"), (16 + lean, -52, "c"), (15, -24), (13, -4), (14, 6), (0, 11), (-14, 6), (-13, -4), (-15 + lean, -24)]
    out = _ginked(path(shaft), c["boot"], c)
    out.append(el(path([(-14.5 + lean, -46), (-6, -44), (-6, -18), (-3, 2), (-12, 6), (-12, -4), (-14, -24)]), c["boot_dark"]))
    # Two creases where the ankle bends.
    out.append(line([(-3, -5), (5, -2), (12, -5)], c["boot_dark"], 1.8))
    out.append(line([(0, 2), (7, 4), (13, 1)], c["boot_dark"], 1.8))
    cuff = [(-20 + lean, -66, "c"), (0, -64), (20 + lean, -66, "c"), (19 + lean, -45, "c"), (0, -42), (-19 + lean, -45, "c")]
    out += _ginked(path(cuff), c["boot_light"], c)
    out.append(el(path([(-18.6 + lean, -64), (-9, -63), (-9, -43.4), (-17.8 + lean, -45)]), c["boot"]))
    return out


def boot_foot(c, view, ground):
    """The foot of the boot; ``ground``: the sole's height below the ankle."""
    g = ground
    if view in ("front", "back"):
        toe = 0 if view == "back" else 1
        upper = [(-12, -3), (0, -6), (12, -3), (14, g - 9), (14, g - 4, "c"), (-14, g - 4, "c"), (-14, g - 9)]
        sole = [(-14.5, g - 6, "c"), (14.5, g - 6, "c"), (15, g, "c"), (-15, g, "c")]
        out = _ginked(path(upper), c["boot"], c) + _ginked(path(sole), c["sole"], c, 2.0)
        if toe:
            out.append(line([(-13, g - 10), (0, g - 17), (13, g - 10)], c["boot_dark"], 2.0))
            out.append(el(path([(-5, g - 11), (1, g - 13.5), (7, g - 11), (1, g - 9.5)]), c["boot_light"]))
        else:
            out.append(line([(0, -2), (0, g - 8)], c["boot_dark"], 1.8))
        return out
    # Side-on the foot is at its longest; a quarter view foreshortens it.
    tip = 50 if view == "side" else 40
    heel = -15
    upper = [(heel + 1, 2), (-12, -5), (2, -7), (13, -3), (24, 5), (tip - 9, 9), (tip - 1, g - 9), (tip, g - 4, "c"), (heel, g - 4, "c"), (heel - 1, g - 12)]
    out = _ginked(path(upper), c["boot"], c)
    out.append(el(path([(heel + 1, 4), (-6, 6), (2, g - 10), (18, g - 5, "c"), (heel, g - 5, "c")]), c["boot_dark"]))
    # The toe cap, and light on top of it.
    out.append(line([(tip - 20, 6), (tip - 17, g - 11), (tip - 20, g - 5)], c["boot_dark"], 1.8))
    out.append(el(path([(tip - 14, 11), (tip - 8, 11.5), (tip - 4, g - 11), (tip - 11, g - 12.5)]), c["boot_light"]))
    # A heel block, a notch at the arch, and the forefoot.
    sole = [(heel - 1, g - 6, "c"), (tip + 1, g - 6, "c"), (tip, g, "c"), (9, g, "c"), (6, g - 2.4, "c"), (0, g - 2.4, "c"), (-1, g, "c"), (heel - 1, g, "c")]
    out += _ginked(path(sole), c["sole"], c, 2.0)
    return out


#: The skirt of the duster below the belt: per view and side, its left and
#: right edges at a few heights. An A-line that swings back behind her.
SKIRT = {
    ("front", "near"): [(18, -38, -11), (50, -46, -12), (90, -53, -14), (131, -60, -13)],
    ("front", "far"): [(18, 11, 38), (50, 12, 46), (90, 14, 53), (131, 13, 60)],
    ("front_3q", "near"): [(18, -37, 14), (50, -45, 13), (90, -56, 10), (131, -68, 5)],
    ("front_3q", "far"): [(18, -20, 36), (50, -20, 42), (90, -20, 49), (133, -20, 57)],
    ("side", "near"): [(18, -31, 29), (50, -40, 31), (90, -51, 32), (131, -63, 31)],
    ("side", "far"): [(18, -24, 30), (50, -30, 34), (90, -36, 38), (129, -42, 41)],
    ("back_3q", "near"): [(18, -10, 37), (50, -11, 45), (90, -13, 53), (131, -14, 61)],
    ("back_3q", "far"): [(18, -37, 2), (50, -43, 0), (90, -49, -4), (129, -56, -6)],
    ("back", "near"): [(18, -2, 38), (50, -1, 46), (90, 0, 53), (131, 2, 60)],
    ("back", "far"): [(18, -38, 2), (50, -46, 1), (90, -53, 0), (131, -60, -2)],
}


#: Descent's wind on each piece: how far the hem is carried, in overlay units.
#: It blows from her front, so the cloth trails behind her as her hair does.
WIND = {
    ("front", "near"): -46, ("front", "far"): 22, ("front_3q", "near"): -66, ("front_3q", "far"): -6,
    ("side", "near"): -72, ("side", "far"): -44, ("back_3q", "near"): -24, ("back_3q", "far"): -66,
    ("back", "near"): 22, ("back", "far"): -46,
}

#: The hem in the void: across the panel, how far it hangs past the cloth's
#: hem, and its drift.
VOID_HEM = [(0, 6, -4, "c"), (.09, 4, -2), (.24, 34, -10, "c"), (.36, 8, -2), (.50, 2, 0), (.62, 12, 2),
            (.76, 26, 6, "c"), (.86, 6, 2), (1, 12, 4, "c")]


def duster_panel(c, view, side, lower):
    """One piece of the skirt: the upper hangs from the belt, the lower from the
    upper, and the lower's top is under it so the two bend as one cloth."""
    rows = SKIRT[view, side]
    top, hem = rows[0][0], rows[-1][0]
    ink = outline_ink(c)
    void = c.get("void", False)

    def p(u, x):
        y = top + (hem - top) * u
        for (y0, a0, b0), (y1, a1, b1) in zip(rows, rows[1:]):
            if y <= y1 or y1 == hem:
                t = (y - y0) / (y1 - y0)
                a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
                spread = 1 + c.get("stream", 0) * u * u
                blown = WIND[view, side] * c.get("stream", 0) / .42 * u ** 2.1
                return ((a + (b - a) * x) * spread + blown, y - .10 * abs(blown))

    start, end = (.43, 1.0) if lower else (0.0, .65)
    steps = [start + (end - start) * i / 5 for i in range(6)]
    # The far side of the open coat shows its lining behind her legs, and only
    # its front edge from outside.
    inside = side == "far" and view in ("front_3q", "side")
    left, right = [p(u, 0) for u in steps], [p(u, 1) for u in steps]
    if not lower:
        # The end of the upper piece draws in, so it stays inside the lower
        # piece when that swings on its hinge.
        left = [p(u, .16 * max(0.0, (u - .50) / .15) ** 1.5) for u in steps]
        right = [p(u, 1 - .16 * max(0.0, (u - .50) / .15) ** 1.5) for u in steps]
    bow = 5 if lower else 0
    bottom = [(*left[-1], "c")] + [(p(end, x)[0], p(end, x)[1] + bow * math.sin(math.pi * x)) for x in (.25, .5, .75)] + [(*right[-1], "c")]
    if void and lower:
        # The void takes the hem apart in curved tongues of unequal length.
        # Each one runs on in the direction of the cloth above it.
        def tongue(x, extra, drift):
            (x0, y0), (x1, y1) = p(end - .06, x), p(end, x)
            lean = max(-1.1, min(1.1, (x1 - x0) / (y1 - y0))) if c.get("stream") else 0.0
            extra *= 1 + c.get("stream", 0)
            return x1 + drift + lean * extra, y1 + extra
        bottom = [(*tongue(x, extra, drift), *corner) for x, extra, drift, *corner in VOID_HEM]
    # The hidden top of the lower piece is narrower, so it stays under the
    # upper piece when the hem swings.
    tuck = [(p(start, .02), p(start, .98)) if lower else (left[0], right[0])][0]
    contour = [(*tuck[0], "c")] + left[1:-1] + bottom + right[1:-1][::-1] + [(*tuck[1], "c")]
    out = [el(path(contour), c["coat_lining"] if inside else c["outer"])]

    def strip(points):
        """Paint inside this piece only: a shape by (u, x), cut at its ends."""
        return path([p(max(start, min(end, u)), x) for u, x in points])

    if inside:
        edge = .80 if view == "front_3q" else .86
        flap = [p(u, edge) for u in steps] + [(p(end, .9)[0], p(end, .9)[1] + 1.5)] * lower + right[::-1]
        out.append(el(path(flap), c["outer"]))
        out.append(line([p(u, edge) for u in steps], ink, 2.2))
    else:
        # Two folds that open toward the hem, and the turned front edge.
        away = 1 if view.startswith("back") and side == "near" else 0
        for base, wide in ((.16, .15), (.52, .11)):
            x = 1 - base if away else base
            fold = [(u, x - wide * max(0, u - .12)) for u in steps] + [(u, x + wide * .55 * max(0, u - .12)) for u in reversed(steps)]
            if void:
                # A ribbon of white light runs down the cloth and out into a
                # tongue of the hem; the lower piece carries it to its point.
                swell = wide * (1 + 1.2 * c.get("stream", 0))
                tip, first = (1.04, .22) if base < .3 else (.98, .34)
                def ribbon(u, sign, x=x, swell=swell, tip=tip, first=first):
                    t = max(0.0, min(1.0, (u - first) / (tip - first)))
                    return p(u, x + .10 * (u - .5) + sign * swell * .62 * math.sin(math.pi * t ** 1.35))
                down = [start + ((tip if lower else end + .015) - start) * i / 12 for i in range(13)]
                down = [u for u in down if u >= first]
                if len(down) > 2:
                    # Square where the other piece carries it on.
                    edges = [[(*ribbon(u, sign), *("c" if u in (down[0], down[-1]) else "")) for u in down] for sign in (-1, 1)]
                    out.append(el(path(edges[0] + edges[1][::-1]), "#f4f4f4"))
                continue
            out.append(el(strip(fold), c["outer_dark"]))
        front = {("front", "near"): .93, ("front", "far"): .07, ("front_3q", "near"): .95, ("side", "near"): .95}.get((view, side))
        if front is not None:
            out.append(line([p(u, front) for u in steps], c["outer_light"], 2.2))
    if lower:
        hem_line = [(p(.94, x)[0], p(.94, x)[1] + bow * .8 * math.sin(math.pi * x)) for x in (.05, .3, .55, .95)]
        if not inside and not void:
            out.append(line(hem_line, c["seam"], 1.3, .75))
        out.append(el(path([p(start + .03, .01)] + left[1:-1] + bottom + right[1:-1][::-1] + [p(start + .03, .99)], closed=False), "none", ink, W))
        return out
    out += [line(edge[:5], ink, W) for edge in (left, right)]
    if not inside and not view.startswith("back"):
        x, y = p(.36, {"front": .47, "front_3q": .40, "side": .62}[view])
        w, h = (9.5 if view == "front" else 12.0), 12.5
        out += inked(path([(x - w, y - h, "c"), (x + w, y - h, "c"), (x + w, y + h - 2), (x + w - 3, y + h), (x - w + 3, y + h), (x - w, y + h - 2)]), c["outer"], c["seam"], 3.0)
        out += inked(path([(x - w - 1.5, y - h - 2, "c"), (x + w + 1.5, y - h - 2, "c"), (x + w + 1, y - 3), (x, y), (x - w - 1, y - 3)]), c["outer_light"], c["seam"], 3.0)
    return out


# ---- the void: Fia embraced ---------------------------------------------------------------------------

#: Touched by the void: its first traces. A white forelock, her left hand gone
#: black and the black cracking up that forearm.
LOOKS["fia_touched"] = dict(LOOKS["fia"], streaked=True, touched=True, creep="#0e0f13", creep_edge="#f4f4f4", white="#f6f6f6")

LOOKS["fia_void"] = dict(
    LOOKS["fia"], void=True, streaked=True, ink="#050505", hair="#f2f2f2", hair_dark="#9a9a9a", hair_light="#ffffff", streak="#ffffff",
    streak_shade="#a0a0a0", cuff="#0b0b0b", cuff_dark="#3a3a3a", leather="#0b0b0b", leather_dark="#000000", leather_light="#262626",
    brass="#f4f4f4", steel="#e6e6e6", steel_dark="#8a8a8a", steel_light="#ffffff", band="#0b0b0b",
    band_dark="#000000", band_light="#8e8e8e", white="#f6f6f6",
    outer="#0d0d0d", outer_dark="#050505", outer_light="#2b2b2b", seam="#6a6a6a", coat_lining="#050505",
    skin="#0b0b0b", shirt="#f1f1f1", shirt_dark="#a9a9a9", shirt_light="#ffffff",
    boot="#0d0d0d", boot_dark="#050505", boot_light="#2b2b2b", sole="#050505",
)
#: Descent: the coat streams wider and the light in it takes over.
LOOKS["fia_descent_void"] = dict(LOOKS["fia_void"], stream=.42)
#: The void's outline on its black pieces: white, as the family's ink.


def _vinked(d, fill, c, w):
    """A black void piece: a white outline outside it."""
    return inked(d, fill, VOID_INK if c.get("void") else c["ink"], w)


def crack(points, width, color, degrees):
    """A crack: a line that thins to nothing at both ends."""
    run = smooth_points(along(points, degrees))
    n = len(run) - 1
    return el(path(band(run, [.3 + width * math.sin(math.pi * (i / n) ** .7) for i in range(n + 1)])), color)


def creep(c, degrees, length):
    """The void on her left forearm, from the wrist to a little way up it. It
    is one shape with the hand: its end is the round of the wrist, and only its
    sides have the white rim. Its top breaks into curling tongues."""
    L, r = length, WRIST
    left = [(-r, 0), (-r - .6, -.12 * L), (-r - 2.2, -.30 * L)]
    top = [(-r - 1.9, -.44 * L), (-r + 2.6, -.60 * L, "c"), (-r + 1.9, -.47 * L), (-r + 3.4, -.38 * L), (-4.0, -.42 * L), (-2.6, -.57 * L),
           (3.8, -.76 * L, "c"), (2.0, -.60 * L), (2.6, -.45 * L), (5.0, -.37 * L), (7.0, -.42 * L), (r + 1.4, -.56 * L, "c"), (r + 1.2, -.42 * L)]
    right = [(r + 1.6, -.24 * L), (r + .5, -.10 * L), (r, 0)]
    edge = left + top + right
    end = [(r * .7, r * .7), (0, r), (-r * .7, r * .7)]
    out = [el(path(along(edge, degrees), closed=False), "none", VOID_INK, 3.8), el(path(along(edge + end, degrees)), c["creep"])]
    # Flecks of it that have left the arm.
    for x, t, size in ((-3.4, .72, 1.7), (7.6, .69, 1.3)):
        y = -t * L
        out += inked(path(along([(x, y - size * 1.7, "c"), (x + size, y, "c"), (x, y + size * 1.3, "c"), (x - size, y, "c")], degrees)), c["creep"], VOID_INK, 1.1)
    # The void shows as fine cracks of light that run out of the hand.
    out.append(crack([(-1, 9), (-3.0, -.04 * L), (1.0, -.15 * L), (-1.4, -.27 * L), (.4, -.40 * L)], 1.7, c["creep_edge"], degrees))
    out.append(crack([(.8, -.14 * L), (4.8, -.20 * L), (5.4, -.30 * L)], 1.3, c["creep_edge"], degrees))
    out.append(crack([(-1.8, -.06 * L), (-6, -.13 * L), (-6.4, -.24 * L)], 1.2, c["creep_edge"], degrees))
    return out


# ---- the hands ------------------------------------------------------------------------------------------

#: Half the width of the wrist. The hand and the arm both end in its circle.
WRIST = 9.4


def digit(spine, widths, point=0.0):
    """A finger along ``spine``: a round tip, or a tapered one with ``point``."""
    run = smooth_points(spine, 4)
    n = len(run) - 1
    ws = []
    for i in range(n + 1):
        u = i / n * (len(widths) - 1)
        j = min(len(widths) - 2, int(u))
        ws.append(widths[j] + (widths[j + 1] - widths[j]) * (u - j))
    sides = band(run, ws)
    left, right = sides[:n + 1], sides[n + 1:]
    (x0, y0), (x1, y1) = run[-2], run[-1]
    m = math.hypot(x1 - x0, y1 - y0) or 1.0
    ux, uy, r = (x1 - x0) / m, (y1 - y0) / m, ws[-1] / 2
    # The tip is a half circle, drawn out along the finger by ``point``.
    tip = [(x1 + ux * r * math.sin(t) * (1 + point) + uy * r * math.cos(t), y1 + uy * r * math.sin(t) * (1 + point) - ux * r * math.cos(t))
           for t in (math.pi * k / 6 for k in range(1, 6))]
    if math.dist(tip[0], left[-1]) > math.dist(tip[-1], left[-1]):
        tip.reverse()
    return left + tip + right


def fist_shapes(side):
    """A closed hand that hangs from the wrist, y toward the knuckles, x toward
    the thumb. ``side``: what of it is seen, its "back" or its "palm"."""
    if side == "back":
        fingers = [digit([(x * .8, 13), (x * 1.04, 21), (x * .97, y)], (7.2, 7.6, 6.4))
                   for x, y in ((-8.9, 26.0), (-3.1, 28.6), (2.9, 28.4), (8.6, 25.8))]
        palm = [(-WRIST, 0), (-11.2, 7), (-12.8, 15), (-12.4, 20.5), (-8.9, 22.6), (-6, 21.4), (-3.1, 24.2), (-.1, 22.6), (2.9, 24), (5.8, 21.6),
                (8.6, 22.2), (12.2, 19), (12.2, 11), (WRIST, 0), (0, -WRIST)]
        thumb = digit([(4.6, 4), (14.2, 10.5), (13.6, 17.5), (10.0, 22.5)], (7.4, 7.6, 6.6, 5.6))
        sheath = digit([(4.6, 3.4), (13.0, 9), (14.2, 13.6)], (8.2, 9.0, 8.4), -.3)
        lines = [[(-6, 14.5), (-6.1, 21)], [(-.1, 15), (-.1, 22.4)], [(5.8, 14.5), (5.9, 21)]]
    else:
        fingers = [digit([(x * .7, 9), (x * 1.05, 20), (x, y)], (6.6, 7.4, 6.6))
                   for x, y in ((-8.7, 25.6), (-3.0, 28.2), (2.9, 28.0), (8.5, 25.4))]
        palm = [(-WRIST, 0), (-11.8, 7), (-12.2, 12.5), (-6, 13.6), (0, 14.2), (7, 13), (12.2, 11), (WRIST, 0), (0, -WRIST)]
        thumb = digit([(5.0, 4), (13.0, 11), (7.6, 17.4), (-.8, 18.6)], (7.4, 8.0, 7.2, 5.8))
        sheath = digit([(5.0, 3.4), (12.8, 8.4), (11.4, 14.0)], (8.2, 9.2, 8.6), -.3)
        lines = []
    return fingers, palm, thumb, sheath, lines


def open_shapes(side):
    """An open hand, its fingers a little spread and curved."""
    fingers = [digit([(x0 * .8, 13), (x1, 26), (x2, y)], (7.2, 6.6, 4.6), .15)
               for x0, x1, x2, y in ((-8.2, -11.4, -12.0, 34.5), (-2.9, -4.0, -3.4, 40.5), (2.7, 3.6, 5.2, 41.0), (7.9, 10.6, 13.6, 36.5))]
    palm = [(-WRIST, 0), (-11.0, 8), (-12.4, 16), (-12.6, 21.4), (-7.4, 21.6), (-6.2, 19.4), (-5.2, 24.2), (-.6, 24.4), (0, 21), (1.0, 24.4), (6.0, 23.6),
            (6.6, 20), (8.4, 22.4), (13.2, 20.4), (12.4, 12), (WRIST, 0), (0, -WRIST)]
    thumb = digit([(4.4, 3), (15.6, 11), (20.6, 19), (22.0, 25)], (8.4, 7.8, 6.4, 4.8), .1)
    sheath = digit([(4.4, 2.6), (14.6, 9.6), (17.8, 14.2)], (9.4, 9.2, 8.2), -.3)
    lines = [[(-7, 12), (-1, 15), (6, 11)]] if side == "palm" else [[(-5.6, 11), (-6.0, 17)], [(-.2, 11.5), (-.2, 18)], [(5.2, 11), (5.6, 16.6)]]
    return fingers, palm, thumb, sheath, lines


def hand(c, degrees, side, *, spread=False, flip=1, narrow=1.0, thumb_first=False, bare=False):
    """Her hand in its fingerless glove; ``bare``: the hand that the void has.
    All of it has one outline, and thin lines part the fingers."""
    fingers, palm, thumb, sheath, lines = (open_shapes if spread else fist_shapes)(side)

    def at(points):
        return along([(q[0] * flip * narrow, *q[1:]) for q in points], degrees)

    void = bare or c.get("void")
    glove, dark, light = ("#402a20", c["leather_dark"], "#6d4a35")
    skin = "#0e0f13" if void else c["skin"]
    rim, part = (VOID_INK, "#5b5c66") if void else (c["ink"], c["ink"])
    order = [("thumb", thumb)] * thumb_first + [("finger", q) for q in fingers] + [("palm", palm)] + [("thumb", thumb)] * (not thumb_first)
    outline = path(at(palm)), *(path(at(q)) for q in (*fingers, thumb))
    out = [el(d, rim, rim, 4.2 if void else 5.4) for d in outline]
    for name, shape in order:
        d = path(at(shape))
        if name == "palm" and void:
            # No glove: the back of the hand flows into the fingers.
            out.append(el(d, skin))
            continue
        out.append(el(d, glove if name == "palm" else skin, part, 1.0 if void else 1.5))
        if name == "finger" and not void:
            # The side of each finger turns from the light.
            run = [((a[0] + b[0]) / 2 - 1.7, (a[1] + b[1]) / 2) for a, b in zip(shape[:len(shape) // 2], shape[::-1])]
            out.append(el(path(at(band(run, [2.6] * len(run)))), "#b97f5b"))
        if name == "thumb" and not void:
            out.append(el(path(at(sheath)), glove, part, 1.5))
    if void:
        # Light along the fingers, and the knuckles by three short glints.
        for run in lines:
            out.append(crack([(x * flip * narrow, y) for x, y in run], 1.3, "#b9bac2", degrees))
    else:
        out.append(el(path(at([(-10.6, 4), (-11.8, 13), (-11.2, 19), (-7.4, 19.6), (-7.6, 9)] if side == "back" else [(-10.6, 3), (-11, 11), (-6, 11.8), (-7, 4)])), dark))
        for run in lines:
            out.append(line(at(run), light, 1.7))
    return out


def hands(c, dv, side, degrees, *, bare):
    """The fist and the open hand of one side, as this view sees them."""
    key, near = dv.view.key, side == "near"
    look = dict(front=dict(side="back", narrow=.86, flip=1 if near else -1), back=dict(side="back", narrow=.86, flip=-1 if near else 1, thumb_first=True),
                front_3q=dict(side="back" if near else "palm"), side=dict(side="back" if near else "palm"),
                back_3q=dict(side="back" if near else "palm", thumb_first=near))[key]
    return hand(c, degrees, bare=bare, **look), hand(c, degrees, spread=True, bare=bare, **look)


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
        _, root, hem = coat_sections(fig, view, dv.joints['waist'], side)
        name = f'{side}_skirt__outer'
        bone = f'{side}_coat'
        if c.get('void') or c.get('touched'):
            shared=shared_coat_pivots()
            root=shared[view.key,view.mirrored,bone]
            hem=shared[view.key,view.mirrored,f'{bone}_hem']
        z = 32.5 if side == 'near' else (5.4 if abs(view.s) > .5 and view.c >= 0 else 32.0)
        groups += [
            group(name,'replace','waist','trunk trunk',J['waist'],
                  duster_panel(c, view.key, side, False), bone=bone, parent='torso',pivot=root,z=z),
            group(name,'over','waist','trunk trunk',J['waist'],
                  duster_panel(c, view.key, side, True), bone=f'{bone}_hem',parent=bone,pivot=hem,z=z-.05),
        ]
    for part in dv.parts:
        if part.name.endswith('__outer_drape') or ('_skirt_lower__outer' in part.name):
            groups.append(group(part.name,'replace','waist','trunk trunk',J['waist'],[]))
    return groups


# ---- the document -------------------------------------------------------------------------------------

def group(part, mode, anchor, scale, at, els, gear=False, *, bone=None, pivot=None, z=None, parent=None, depth=None):
    g = f'  <g data-overlay-part="{part}" data-overlay-mode="{mode}" data-overlay-anchor="{anchor}" data-overlay-scale="{scale}"'
    if gear:
        g += ' data-overlay-gear="true"'
    if bone is not None:
        g += f' data-overlay-bone="{bone}" data-overlay-pivot="{pivot[0]:.4f} {pivot[1]:.4f}"'
    if parent is not None:
        g += f' data-overlay-parent="{parent}"'
    if z is not None:
        g += f' data-overlay-z="{z:g}"'
    if depth is not None:
        g += f' data-overlay-depth="{depth}"'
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
        W0 = J["waist"]
        gs += [
            group("torso__outer", "replace", "waist", "trunk trunk", W0, coat_body(c, key)),
            group("torso__outer", "over", "waist", "trunk trunk", W0, collar_front(c, key), z=COLLAR_Z),
            group("torso__top", "over", "waist", "trunk trunk", W0, collar_back(c, key), z=COLLAR_BACK_Z),
            group("torso__belt", "replace", "waist", "trunk trunk", W0, belt(c, key) + pouch(c, key)),
        ]
        gs += coat_groups(c, fig, dv, J)
        drawn_z = {p.name: p.z for p in dv.parts}
        if key == "front_3q":
            gs.append(group("pelvis__legwear", "over", "waist", "trunk trunk", W0, hip_edge(c, dv, W0), z=drawn_z["pelvis__legwear"] - .05))
        for side in ("near", "far"):
            S, E, R, H, K, A = (J[f"{side}_{j}"] for j in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle"))
            def lean(a, b):
                return math.degrees(math.atan2(a[0] - b[0], b[1] - a[1]))
            upper, fore = lean(S, E), lean(E, R)
            # The void has her left hand; the other keeps its glove.
            taken = c.get("touched") and side == left_side(dv.view)
            wrist = creep(c, fore, math.dist(E, R)) if taken else glove_cuff(c, fore)
            fist, spread = hands(c, dv, side, fore, bare=taken)
            legwear = next(p for p in dv.parts if p.name == f"{side}_leg_u__legwear")
            fills = [e.fill for e in legwear.els if e.fill != "none"]
            cloth = (fills[0], c["outer_dark"] if c.get("void") else fills[-1])
            arm_z, backed = drawn_z[f"{side}_arm_l"], f"{side}_arm_u__outer_backing" in drawn_z
            if backed:
                gs.append(group(f"{side}_arm_u__outer_backing", "replace", f"{side}_shoulder", "trunk trunk", S, sleeve_backing(c, upper, math.dist(S, E))))
            gs += [
                group(f"{side}_arm_l", "over", f"{side}_wrist", "trunk trunk", R, wrist, z=arm_z + .94, depth="joint_end"),
                group(f"{side}_hand", "replace", f"{side}_wrist", "trunk trunk", R, fist),
                group(f"{side}_hand_open", "replace", f"{side}_wrist", "trunk trunk", R, spread),
                group(f"{side}_arm_l__top", "replace", f"{side}_elbow", "trunk trunk", E, [arm_shadow(c, fore)]),
                group(f"{side}_arm_l__outer", "replace", f"{side}_elbow", "trunk trunk", E, shirt_roll(c, fore), z=arm_z + .90, depth="joint"),
                group(f"{side}_arm_u", "replace", f"{side}_shoulder", "trunk trunk", S, []),
                group(f"{side}_arm_u__top", "replace", f"{side}_shoulder", "trunk trunk", S, []),
                group(f"{side}_arm_u__outer", "replace", f"{side}_shoulder", "trunk trunk", S, sleeve(c, upper, math.dist(S, E), whole=not backed)),
                group(f"{side}_arm_u__outer", "over", f"{side}_elbow", "trunk trunk", E, sleeve_bunch(c, upper), z=arm_z + .92, depth="joint_end"),
                group(f"{side}_leg_u__legwear", "replace", f"{side}_hip", "leg leg", H, thigh(c, cloth, lean(H, K), math.dist(H, K))),
                group(f"{side}_leg_l__legwear", "replace", f"{side}_knee", "leg leg", K, shin(c, cloth, lean(K, A))),
                group(f"{side}_leg_l__legwear_joint_backing", "replace", f"{side}_knee", "leg leg", K, knee_backing(c, cloth)),
                group(f"{side}_leg_l__footwear", "replace", f"{side}_ankle", "leg leg", A, boot_shaft(c, key)),
                group(f"{side}_foot", "replace", f"{side}_ankle", "leg leg", A, []),
                group(f"{side}_foot__footwear", "replace", f"{side}_ankle", "leg leg", A,
                      boot_foot(c, key, sole_line(dv, side) - A[1]), depth="joint"),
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
