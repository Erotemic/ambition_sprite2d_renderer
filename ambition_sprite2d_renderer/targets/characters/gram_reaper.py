"""The Gram Reaper: the boss of the haunted floors of Hylbert's Hotel (the
Math dimension). Jon, 2026-10-31, with a concept sheet: a hooded spectral
executioner that severs connections in an inner-product space, a grim
reaper for graphs. A tattered, asymmetrical violet cloak, eyes glowing in
the dark of its hood, a great scythe inscribed with geometry, and a
CONSTELLATION of luminous graph nodes and edges floating round it.

A DEFORMING PAPER DOLL: every part is its own drawing, posed from one joint table
(``Pose``) per frame. Back to front: the CONSTELLATION's far edges, the
CLOAK RIBBONS, the FAR ARM, the ROBE (with its spectral skeleton and Gram
seal), the upper arm material, the SHOULDER FLAPS covering the sockets,
the HOOD with its EYES, the SCYTHE (shaft, orb, blade), the gripping HAND
on the shaft, the constellation's nodes, then the
effects: the GRAPH-CUT SLASH (a swept surface derived from the blade trajectory), the ORTHOGONAL DOUBLE-SLASH (a sweep, then
a cut square to it, a right-angle mark where they cross), and the
telegraphs (the eyes flare, a dashed projection to its target).

Rows (Hollow Knight rhythm: telegraph, commit, punishable recovery):
``idle`` 8 (it hovers, the graph turns); ``walk`` 8 (a stalking glide);
``attack_side`` 16, the graph-cut slash (telegraph 0-5: the scythe raised
back, eyes and nodes flare; commit 6-9: the sweep, edges severed; recovery
10-15: the blade down, the reaper open); ``ortho_slash`` 16, the
Gram-Schmidt double-slash (telegraph 0-5: a dashed projection drawn to its
mark; commit 6-10: the sweep, then the cut square to it; recovery 11-15);
``vanish`` 8 (it dissolves into its constellation and reforms); ``hurt`` 3;
``death`` 12 (the constellation breaks apart, the reaper fades into it);
``enrage`` 10 (the phase change: it rears, arms flung wide, wings blazing,
blazing); ``turn`` 8 (round from facing right through facing us to facing
left: hood, face, arms and cloak each have a front viewpoint between);
``edge_volley`` 12 (three descending casting pulses); ``null_space`` 12
(the constellation splits into components); ``exposed`` 16 (common
punishable collapse, then guard reconstitution); ``phase_shift`` 12 (the
phase I to II lock: it recoils, its graph collapses, then flares out and
links again larger, the scythe swings up and settles); ``ascend`` 12 (the
phase II to enrage lock: the hood rears, the eyes blaze, the graph tears
and links again while the scythe spins overhead). Both transition rows end
on the pose of ``idle`` frame 0. ``exposed_beat`` 10, looped (the held
``exposed`` pose while his guard is down: the gold core beats like a heart,
a strong swell, a weaker one, then rest, about 75 a minute).

FACES: its eyes scowl under a carved brow (menace), blaze wide with slit
pupils (fury), squeeze shut (pain), or soften (calm) as
its pattern turns from threat to commit to punishable recovery.

Facing right; it floats, the hem of its robe near the canvas foot. No drop
shadow.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from ...authoring.rig import add, rotate_point, lerp_point as _mix, smoothstep
from ...authoring.sheet_build import build_sheet
from ambition_sprite2d_renderer.core.draw import blending_draw, paint_blurred_overlay, resize_transparent_sprite
from ambition_sprite2d_renderer.authoring.common_draw import scale_alpha_down as _a
from ambition_sprite2d_renderer.core.slash_envelope import convex_hull

RGBA = Tuple[int, int, int, int]
Point = Tuple[float, float]

TARGET_NAME = "gram_reaper"
FRAME_SIZE = (352, 352)
SUPER = 3
_glow = partial(paint_blurred_overlay, scale=SUPER, premultiplied=True)
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120),
    ("walk", 8, 110),
    ("attack_side", 16, 60),
    ("ortho_slash", 16, 60),
    ("vanish", 8, 80),
    ("enrage", 10, 90),
    ("turn", 8, 70),
    ("edge_volley", 12, 70),
    ("hurt", 3, 90),
    ("death", 12, 110),
    ("null_space", 12, 90),
    ("exposed", 16, 70),
    ("phase_shift", 12, 90),
    ("ascend", 12, 90),
    ("exposed_beat", 10, 80),
]

OUTLINE: RGBA = (12, 8, 28, 255)
VOID: RGBA = (6, 2, 14, 255)
# His cloth, from the deep of a fold to the edge that takes the light. No gold
# is in it: gold is the sign of his open core.
DEEP: RGBA = (22, 13, 44, 255)
FOLD: RGBA = (43, 27, 82, 255)
CLOAK_DARK: RGBA = (58, 38, 108, 255)
CLOAK: RGBA = (87, 60, 150, 255)
CLOAK_LIGHT: RGBA = (128, 97, 200, 255)
RIM: RGBA = (178, 150, 240, 255)
TRIM: RGBA = (214, 206, 244, 255)
GLOW: RGBA = (151, 113, 255, 255)
NODE: RGBA = (225, 228, 255, 255)
EYE: RGBA = (203, 226, 255, 255)
BONE: RGBA = (222, 216, 236, 255)
METAL: RGBA = (120, 108, 150, 255)
METAL_DARK: RGBA = (66, 56, 92, 255)
WHITE_HOT: RGBA = (255, 246, 255, 255)
VOID_CRYSTAL_EDGE: RGBA = (201, 219, 236, 255)
VOID_CRYSTAL_LIGHT: RGBA = (167, 163, 222, 255)
VOID_CRYSTAL_MID: RGBA = (99, 83, 156, 255)
VOID_CRYSTAL_DARK: RGBA = (27, 18, 53, 255)
VOID_AURA: RGBA = (115, 106, 162, 255)

#: The constellation: its nodes (offsets from the body, frame pixels) and
#: its edges.
#: Two WINGS mirrored about its spine (a self-adjoint symmetry), joined by
#: an apex node over its hood.
_WING: List[Point] = [(31, -110), (65, -101), (91, -76), (103, -41), (82, -8), (65, -55)]
_WING_EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (1, 5), (2, 5), (3, 5), (4, 5)]
NODES: List[Point] = [(0, -121)] + _WING + [(-x, y) for x, y in _WING]
EDGES: List[Tuple[int, int]] = (
    [(0, 1), (0, 7)] + [(a + 1, b + 1) for a, b in _WING_EDGES] + [(a + 7, b + 7) for a, b in _WING_EDGES]
)


def _s(p: Point) -> Tuple[float, float]:
    return (p[0] * SUPER, p[1] * SUPER)


def _along(p: Point, deg: float, length: float) -> Point:
    """``length`` from ``p`` at ``deg`` degrees from straight DOWN, positive
    toward its facing."""
    a = math.radians(deg)
    return (p[0] + math.sin(a) * length, p[1] + math.cos(a) * length)


_GRID = {}


def _grid(size: Tuple[int, int]):
    if size not in _GRID:
        ys, xs = np.mgrid[0 : size[1], 0 : size[0]].astype(np.float32)
        _GRID[size] = (xs / SUPER, ys / SUPER)
    return _GRID[size]


def _mask(size: Tuple[int, int], pts: List[Point]) -> np.ndarray:
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon([_s(p) for p in pts], fill=255)  # raw-draw-ok: an L mask has no alpha to composite
    return np.asarray(m, np.float32) / 255.0


def _fill_gradient(layer: Image.Image, pts: List[Point], c0: RGBA, c1: RGBA, p0: Point, p1: Point, alpha: float = 1.0) -> None:
    """Composite a masked linear gradient over its clipped bounding box."""
    if not pts:
        return
    x0=max(0,math.floor(min(x for x,y in pts)*SUPER)-1)
    y0=max(0,math.floor(min(y for x,y in pts)*SUPER)-1)
    x1=min(layer.width,math.ceil(max(x for x,y in pts)*SUPER)+2)
    y1=min(layer.height,math.ceil(max(y for x,y in pts)*SUPER)+2)
    if x1<=x0 or y1<=y0:
        return
    mask=Image.new("L",(x1-x0,y1-y0))
    ImageDraw.Draw(mask).polygon([(x*SUPER-x0,y*SUPER-y0) for x,y in pts],fill=255)  # raw-draw-ok: an L mask has no alpha to composite
    yy,xx=np.ogrid[y0:y1,x0:x1]
    dx,dy=p1[0]-p0[0],p1[1]-p0[1]
    t=np.clip(((xx/SUPER-p0[0])*dx+(yy/SUPER-p0[1])*dy)/max(1e-6,dx*dx+dy*dy),0,1)[...,None]
    rgb=np.asarray(c0[:3])*(1-t)+np.asarray(c1[:3])*t
    a=np.asarray(mask)*alpha
    layer.alpha_composite(Image.fromarray(np.dstack([rgb,a]).astype(np.uint8),"RGBA"),(x0,y0))

def _scaled_alpha(layer: Image.Image, scale_of) -> None:
    """Scale the alpha of what is painted. ``scale_of(xs, ys)`` gives the
    factor at each point, in frame pixels."""
    box = layer.getbbox()
    if box is None:
        return
    part = layer.crop(box)
    ys, xs = np.ogrid[box[1]:box[3], box[0]:box[2]]
    k = np.clip(scale_of(xs / SUPER, ys / SUPER), 0.0, 1.0)
    part.putalpha(Image.fromarray((np.asarray(part.getchannel("A"), np.float32) * k).astype(np.uint8)))
    layer.paste(part, box[:2])


def _light_pass(img: Image.Image, lights: List[Tuple[Point, float, RGBA, float]]) -> None:
    """POINT LIGHTS on what is drawn: each (position, radius, colour,
    strength) brightens and tints the pixels near it (the orb lights the
    blade and the cowl, the eyes the hood's dark). Alpha is kept."""
    for (lx, ly), r, colour, k in lights:
        # Past this distance the light is less than one step of a channel.
        reach = r * 2.4
        x0, y0 = max(0, int((lx - reach) * SUPER)), max(0, int((ly - reach) * SUPER))
        x1, y1 = min(img.width, int((lx + reach) * SUPER)), min(img.height, int((ly + reach) * SUPER))
        if x1 <= x0 or y1 <= y0:
            continue
        ys, xs = np.ogrid[y0:y1, x0:x1]
        light = np.exp(-((xs / SUPER - lx) ** 2 + (ys / SUPER - ly) ** 2) / (r * r)) * k
        px = np.asarray(img.crop((x0, y0, x1, y1)), np.float32).copy()
        px[..., :3] = np.clip(px[..., :3] + light[..., None] * np.asarray(colour[:3], np.float32) * (px[..., 3:] / 255.0), 0, 255)
        img.paste(Image.fromarray(px.astype(np.uint8), "RGBA"), (x0, y0))


@dataclass(frozen=True)
class Pose:
    """One frame's joint table (frame pixels; arm angles in degrees from
    straight down, positive forward; the scythe's from straight UP)."""

    centre: Point = (176.0, 200.0)
    lean: float = 8.0
    hood_tilt: float = 0.0
    near_arm: Tuple[float, float] = (27.0, 63.0)
    far_arm: Tuple[float, float] = (-30.0, -5.0)
    scythe: float = 10.0
    cloak_phase: float = 0.0
    cloak_back: float = 0.0
    eye_glow: float = 0.7
    graph_rot: float = 0.0
    graph_spread: float = 1.0
    graph_cut: float = 0.0
    cut_slash: float = -1.0
    ortho_sweep: float = -1.0
    ortho_cut: float = -1.0
    projection: float = 0.0
    fade: float = 1.0
    #: Its face: "calm", "menace", "fury" or "pain" (eyes and brow; no mouth).
    expression: str = "menace"
    #: The far arm raised (enrage) and the edge volley's flight (0..1).
    volley: float = -1.0
    #: Its VIEWPOINT: 1 three-quarter facing right (its usual), 0 facing us.
    #: (Facing left is the mirror of facing right: a turn passes through 0.)
    view: float = 1.0
    # Local visual states, not gameplay hitboxes or guard logic.
    exposed: float = 0.0
    #: The exposed core's heartbeat, 0 at rest to 1 at the height of a beat.
    beat: float = 0.0
    focus: float = 0.0
    null_split: float = 0.0
    null_fire: float = 0.0
    charge: float = 0.0
    # The body is an apparition, so its folds stretch and recoil with the pose.
    stretch: float = 0.0
    flare: float = 0.0
    dissolve: float = 0.0
    formation: str = "halo"
    # Phase transitions: the visible graph (0..1), its edges withdrawn into
    # their nodes (0..1), and its nodes torn off their places (0..1).
    reform: float = 0.0
    relink: float = 0.0
    tear: float = 0.0
    # Previous scythe pose for a geometry-derived sweep trail.
    blade_history: tuple = ()


def _shoulder(pose: Pose) -> Point:
    return add(pose.centre, rotate_point((0.0, -40.0 - 6*pose.stretch + 11*pose.exposed), pose.lean))


# --- parts ------------------------------------------------------------------------


def _curve(points: List[Point], steps: int = 7) -> List[Point]:
    """Sample a Catmull-Rom cloth contour; endpoints are kept fixed."""
    if len(points) < 2:
        return points
    out = []
    for i, (b, c) in enumerate(zip(points, points[1:])):
        a = points[max(0, i - 1)]
        d = points[min(len(points) - 1, i + 2)]
        for j in range(steps):
            t = j / steps
            out.append(tuple(0.5 * ((2 * b[k]) + (-a[k] + c[k]) * t +
                             (2*a[k] - 5*b[k] + 4*c[k] - d[k]) * t*t +
                             (-a[k] + 3*b[k] - 3*c[k] + d[k]) * t*t*t)
                             for k in (0, 1)))
    return out + [points[-1]]


def _window(points, margin: float, size) -> tuple[int, int, int, int] | None:
    """The raster box that holds these points and a margin round them."""
    x0 = max(0, math.floor((min(x for x, _ in points) - margin) * SUPER))
    y0 = max(0, math.floor((min(y for _, y in points) - margin) * SUPER))
    x1 = min(size[0], math.ceil((max(x for x, _ in points) + margin) * SUPER) + 1)
    y1 = min(size[1], math.ceil((max(y for _, y in points) + margin) * SUPER) + 1)
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def _contour(layer, pts, color, width=1.4):
    wide = max(1, int(width * SUPER))
    if color[3] == 255:
        blending_draw(layer).line([_s(p) for p in pts], fill=color, width=wide, joint="curve")
        return
    box = _window(pts, width, layer.size)
    if box is None or color[3] == 0:
        return
    # A translucent line blends from a layer of its own size.
    part = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    blending_draw(part).line([(x * SUPER - box[0], y * SUPER - box[1]) for x, y in pts], fill=(*color[:3], 255), width=wide, joint="curve")
    part.putalpha(part.getchannel("A").point(lambda a: a * color[3] // 255))
    layer.alpha_composite(part, box[:2])


def _cloth(layer, pts, color, marks=(), alpha=1.0, edge=OUTLINE, width=1.9):
    """A piece of cloth: its colour, the marks that stay inside its outline,
    then the ink of its edge. A mark is (points, colour, line width), or a
    width of 0 for an area."""
    box = _window(pts, width + 1, layer.size)
    if box is None or alpha <= 0:
        return
    def local(points):
        return [(x * SUPER - box[0], y * SUPER - box[1]) for x, y in points]
    part = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    d = blending_draw(part)
    d.polygon(local(pts), fill=color)
    inside = part.getchannel("A")
    for points, ink, line in marks:
        if line:
            d.line(local(points), fill=ink, width=max(1, int(line * SUPER)), joint="curve")
        else:
            d.polygon(local(points), fill=ink)
    part.putalpha(ImageChops.multiply(part.getchannel("A"), inside))
    if edge:
        d.line(local([*pts, pts[0], pts[1]]), fill=edge, width=max(1, int(width * SUPER)), joint="curve")
    if alpha < 1:
        part.putalpha(part.getchannel("A").point(lambda a: int(a * alpha)))
    layer.alpha_composite(part, box[:2])


def _emblem(layer, at, size: float, alpha: float) -> None:
    """The mark on his cloth: three nodes, each linked to the others."""
    nodes = [at(0, -size), at(size * .9, size * .6), at(-size * .9, size * .6)]
    _contour(layer, nodes + nodes[:1], _a(TRIM, alpha), .9)
    d = blending_draw(layer)
    for x, y in nodes:
        d.ellipse((*_s((x - 1.35, y - 1.35)), *_s((x + 1.35, y + 1.35))), fill=_a(TRIM, alpha))


def _graph_points(pose: Pose) -> List[Point]:
    """Topology stays fixed while each combat state reshapes the embedding."""
    pts=[]
    for k,(x,y) in enumerate(NODES):
        side=1 if x>0 else -1 if x<0 else 0
        dx=x*pose.graph_spread+side*23*pose.null_split
        dy=y*pose.graph_spread
        dx*=1+.08*pose.exposed
        dy+=(20+12*abs(x)/103)*pose.exposed
        if pose.formation=="projection":
            # Converge on an aligned mathematical construction, not a generic glow.
            tx=side*(24+14*((k-1)%6)) if k else 0
            ty=-87+(0 if (k-1)%6<3 else 25) if k else -110
            dx=dx+(tx-dx)*pose.focus*.82
            dy=dy+(ty-dy)*pose.focus*.82
        elif pose.formation=="volley":
            # Three prominent node pairs pull toward a row of downward-pointing tips.
            if side>0:
                tx=43+20*((k-1)%3)
                ty=-68+18*((k-1)//3)
                dx=dx+(tx-dx)*pose.focus*.9
                dy=dy+(ty-dy)*pose.focus*.9
        elif pose.formation=="sweep":
            dx*=1-.15*pose.charge
            dy-=12*pose.charge*(abs(x)/103)
        if pose.null_split>0 and side:
            # Two detached components curl away from the central gap.
            dx+=side*(8*math.sin((k-1)%6*math.pi/5))*pose.null_fire
            dy+=10*pose.null_fire*abs(x)/103
        if pose.tear>0:
            # A deterministic scatter: each node is torn off its own way.
            dx+=pose.tear*(side or 1)*(6+9*math.sin(k*2.3+1))
            dy+=pose.tear*11*math.cos(k*1.7+.4)
        dx*=1+.06*pose.flare
        pts.append(add(pose.centre,rotate_point((dx,dy),pose.graph_rot)))
    return pts


def draw_constellation(layer: Image.Image, pose: Pose, edges_only: bool) -> None:
    """Luminous points, broken links, and moving pulses on the actual graph."""
    pts=_graph_points(pose)
    intensity=(1-.48*pose.exposed)*pose.fade
    tint=(186, 202, 232, 255) if pose.formation=="projection" else (154, 134, 214, 255)
    def cut_for(k,i,j):
        return max(pose.graph_cut if k%3==1 else 0.,pose.exposed*(.85 if k%3 else .35),pose.null_split if i==0 or j==0 else 0.)
    if edges_only:
        def paths(g,glow=False):
            for k,(i,j) in enumerate(EDGES):
                a,b=pts[i],pts[j]; cut=cut_for(k,i,j)
                # Relink grows each edge again from its two nodes.
                reach=min(.5-.31*cut,.5*(1-pose.relink))
                if reach<.02: continue
                for begin,end in ((_mix(a,b,0),_mix(a,b,reach)),(_mix(a,b,1),_mix(a,b,1-reach))):
                    g.line([_s(begin),_s(end)],fill=_a(tint,intensity*(.36 if glow else .69+.2*pose.charge)),width=max(1,int((4.2 if glow else 1.35+.45*pose.charge)*SUPER)))
        _glow(layer,lambda g:paths(g,True),2.2)
        paths(blending_draw(layer))
        if pose.exposed<.5:
            d=blending_draw(layer)
            for k,(i,j) in enumerate(EDGES):
                if cut_for(k,i,j)>.15 or pose.relink>.15:continue
                t=(pose.cloak_phase/math.tau+k*.173)%1
                a,b=pts[i],pts[j]
                d.line([_s(_mix(a,b,max(0,t-.08))),_s(_mix(a,b,min(1,t+.08)))],fill=_a(NODE,intensity*(.48+.4*pose.charge)),width=max(1,int(2.1*SUPER)))
        return
    # Batch the glow: one composite, not thirteen full-canvas blurs.
    radii=[(3.8 if k==0 or k in (2,4,8,10) else 2.35)*(1+.25*pose.charge) for k in range(len(pts))]
    def glows(g):
        for k,(p,r) in enumerate(zip(pts,radii)):
            rr=r*1.9
            g.ellipse((*_s(add(p,(-rr,-rr))),*_s(add(p,(rr,rr)))),fill=_a(tint,intensity*.75))
    _glow(layer,glows,2.2)
    d=blending_draw(layer)
    for k,(p,r) in enumerate(zip(pts,radii)):
        major=k==0 or k in (2,4,8,10)
        if major:
            diamond=[add(p,(0,-r)),add(p,(r,0)),add(p,(0,r)),add(p,(-r,0))]
            d.polygon([_s(v) for v in diamond],fill=_a(VOID_CRYSTAL_MID,intensity),outline=_a(VOID_CRYSTAL_EDGE,intensity))
            facet=[add(p,(0,-r*.70)), add(p,(r*.58,0)), add(p,(0,r*.20)), add(p,(-r*.38,0))]
            d.polygon([_s(v) for v in facet], fill=_a(VOID_CRYSTAL_LIGHT, .96*intensity))
            d.ellipse((*_s(add(p,(-r*.18,-r*.18))),*_s(add(p,(r*.18,r*.18)))),fill=_a(WHITE_HOT,.75*intensity))
        else:
            d.ellipse((*_s(add(p,(-r,-r))),*_s(add(p,(r,r)))),fill=_a(VOID_CRYSTAL_LIGHT,.85*intensity), outline=_a(VOID_CRYSTAL_EDGE,.85*intensity))
        if major and pose.charge>.55:
            rr=r+3+2*pose.charge
            _contour(layer,[add(p,(0,-rr)),add(p,(rr,0)),add(p,(0,rr)),add(p,(-rr,0)),add(p,(0,-rr))],_a(tint,.5*intensity*pose.charge),1.)


def _panel(layer, pts, bright, dark, start, end, alpha=1.0, edge=None, width=1.4):
    _fill_gradient(layer, pts, bright, dark, start, end, alpha)
    if edge is not None:
        _contour(layer, pts+[pts[0]], _a(edge,alpha),width)


def _body_space(pose, x, y):
    """The torso follows its lean, while the free cloth lags behind."""
    a=math.radians(pose.lean)
    sh=_shoulder(pose)
    # Keep the attachment rigid near the shoulder, increasingly free below it.
    lag=max(0.0,min(1.0,(y-8)/115))
    tilt=a*(1-.82*lag)
    px=x*math.cos(tilt)-y*math.sin(tilt)
    py=x*math.sin(tilt)+y*math.cos(tilt)
    px-=lag*lag*(18*pose.cloak_back+9*math.sin(pose.cloak_phase+.6))
    py+=lag*(9*pose.stretch-6*pose.exposed)
    return (sh[0]+px,sh[1]+py)


#: The trains of the cloak, back to front: root in the body's frame, length,
#: width, how steeply it hangs, and its colours (cloth, fold, light).
_TRAINS = (
    (-20, 60, 92, 24, .98, (FOLD, DEEP, CLOAK_DARK)),
    (-24, 4, 104, 26, .40, (FOLD, DEEP, CLOAK_DARK)),
    (-27, 44, 96, 27, .74, (CLOAK_DARK, FOLD, CLOAK)),
    (-24, 14, 98, 30, .56, (CLOAK, CLOAK_DARK, CLOAK_LIGHT)),
)


def draw_cloak_ribbons(layer: Image.Image, pose: Pose) -> None:
    """The torn trains of the cloak. Each waves along its length, its lower
    edge is ragged, and it thins out into nothing."""
    for k,(rx,ry,length,wide,hang,(cloth,fold,light)) in enumerate(_TRAINS):
        start=_body_space(pose,rx,ry)
        flow=(.72+.30*pose.cloak_back+.16*pose.flare)*(.45+.55*pose.view)
        dx=-length*flow; dy=length*(hang-.27*pose.cloak_back)
        reach=math.hypot(dx,dy) or 1.
        nx,ny=-dy/reach,dx/reach  # to the upper side of the train
        n=13
        spine=[]
        for j in range(n):
            t=j/(n-1)
            sway=(5.+9.*t)*t*math.sin(pose.cloak_phase-3.4*t+k*1.5)+15.*math.sin(math.pi*t)*(.5 if k%2 else -.4)
            spine.append((start[0]+dx*t+nx*sway,start[1]+dy*t+ny*sway))
        def width(t): return wide*.5*(1-t)**.72*(1+.35*math.sin(math.pi*min(1,t*1.5)))
        upper,lower=[],[]
        for j,(x,y) in enumerate(spine):
            t=j/(n-1); w=width(t)
            upper.append((x+nx*w,y+ny*w))
            # Long rags with a nick between them.
            rag=(1.0,1.5,.62)[(j+k)%3] if 1<j<n-1 else 1.0
            back=6*(1-t) if rag>1 else 0
            lower.append((x-nx*w*rag+dx/reach*back,y-ny*w*rag+dy/reach*back))
        top=_curve(upper,steps=3)
        ragged=[p for a,b in zip(lower,lower[1:]) for p in (a,_mix(a,b,.55))]+[lower[-1]]
        mid=[_mix(a,b,.42) for a,b in zip(upper,lower)]
        low=[_mix(a,b,.72) for a,b in zip(upper,lower)]
        ribbon=Image.new("RGBA",layer.size)
        _cloth(ribbon,top+ragged[::-1],cloth,[
            (_curve(mid,steps=3)+ragged[::-1],fold,0),
            (_curve([_mix(a,b,.10) for a,b in zip(upper,mid)],steps=3)+_curve(mid,steps=3)[::-1],light,0),
            (_curve(low[:-2],steps=3),_a(OUTLINE,.55),1.2),
            (top,RIM,1.5)],width=1.6)
        far=spine[-1]
        _scaled_alpha(ribbon,lambda xs,ys:pose.fade*((far[0]-xs)*dx+(far[1]-ys)*dy)/(reach*reach)*3.2)
        layer.alpha_composite(ribbon)


def draw_robe(layer: Image.Image, pose: Pose) -> None:
    """Long angular cloth planes framing an articulated spectral rib cage."""
    sh=_shoulder(pose)
    def q(x,y): return _body_space(pose,x,y)
    phase=pose.cloak_phase; fl=pose.flare; e=pose.exposed
    drift=9*pose.cloak_back+3*math.sin(phase)
    # Broad shoulders and a long flare. The hem is rags of many lengths.
    left=_curve([q(-28,1),q(-35,23),q(-41,61),q(-56-drift,112)],steps=4)
    right=_curve([q(28,1),q(35,26),q(40,62),q(49+5*fl,108)],steps=4)
    hem=[]
    for k in range(17):
        u=k/16
        x=49+5*fl-(105+5*fl+drift)*u
        deep=(150,121,138,114,146,125,156,118,141)[k%9]
        hem.append(q(x+(2.5 if k%2 else -2.5),deep+4*math.sin(phase+k*1.3) if k not in (0,16) else 118))
    robe=Image.new("RGBA",layer.size)
    folds=[]
    for side,x0,x1 in ((-1,25,46),(-1,33,57),(1,26,37),(1,34,49)):
        slip=-drift if side<0 else 5*fl
        folds.append((_curve([q(side*x0,8),q(side*(x0+4),50),q(side*(x1-2)+slip*.6,100),q(side*x1+slip,146)],steps=4),_a(DEEP,.9),2.6))
    _cloth(robe,left+hem[::-1]+right[::-1],CLOAK_DARK,[
        (_curve([q(-20,0),q(-31,30),q(-34,66),q(-45-drift*.7,150)],steps=4)+[q(-24,150),q(-18,70),q(-16,0)],CLOAK,0),
        (_curve([q(20,0),q(31,30),q(33,66),q(42+4*fl,150)],steps=4)+[q(24,150),q(18,70),q(16,0)],CLOAK,0),
        *folds,
        (_curve([q(-27,4),q(-33,34),q(-37,70),q(-50-drift*.9,140)],steps=4),RIM,1.2),
        (_curve([q(29,4),q(35,34),q(38,70),q(47+4*fl,140)],steps=4),CLOAK_LIGHT,1.5),
        (left,RIM,1.6)],width=2.1)
    # The aperture is wide over the thorax, converges at the waist, then parts again.
    lip_l=_curve([q(-14,2),q(-23,25),q(-24,47),q(-17,74),q(-25-drift*.32,111),q(-35-drift*.4,140)],steps=4)
    lip_r=_curve([q(14,2),q(24,25),q(25,47),q(17,74),q(26,110),q(27+fl*4,140)],steps=4)
    inner=lip_l+[q(-20,122),q(-9,146+3*math.sin(phase)),q(-1,126),q(10,150+3*math.sin(phase+2)),q(17,124)]+lip_r[::-1]
    _panel(robe,inner,(30,17,58,255),(7,4,20,255),q(0,4),q(0,139))
    for lip,out in ((lip_l,-1),(lip_r,1)):
        _contour(robe,lip,OUTLINE,5.2)
        _contour(robe,lip,CLOAK_LIGHT,3.2)
        _contour(robe,lip,TRIM,1.2)
    # The bones sit behind the lapels, in the same leaning body frame.
    # Vertebral column, paired rib arches, and a shorter sternum in front.
    def bone_path(points,width=3.5,far=False,shadow=False):
        points=[q(*v) for v in points]
        _contour(robe,points,(12,7,29,240),width+2.2)
        _contour(robe,points,(77,65,119,255) if shadow else (155,144,194,255) if far else (211,204,238,255),width)
        if not shadow:
            _contour(robe,[(x-.55,y-.45) for x,y in points],(239,227,255,160),max(.8,width*.3))
    # Spine continues below the ribcage into the spectral waist.
    bone_path([(0,10),(0,40),(0,72),(1,94)],4.0,True)
    d=blending_draw(robe)
    for yy in range(15,94,7):
        x,y=q(0 if yy<73 else .5,yy)
        fade=max(.25,1-max(0,yy-72)/31)
        d.ellipse((*_s((x-3.4,y-2.0)),*_s((x+3.4,y+2.0))),fill=_a((171,158,215,255),fade),outline=_a(OUTLINE,fade),width=max(1,int(.7*SUPER)))
    # Clavicles spread into the shoulders. Ribs have a distinct lateral arch,
    # descend towards the sternum, and leave dark intercostal spaces.
    for side in (-1,1):
        bone_path([(0,12),(side*8,9),(side*16,12),(side*20,16)],3.7,side<0)
        for j,r in enumerate((12.0,17.0,19.0,18.5,14.5)):
            y=19+j*9.0
            # Posterior attachment and side wall are dimmer; anterior arch is
            # a single curved bone, with lower floating ribs not reaching sternum.
            back=[(side*1.7,y-1),(side*r*.65,y-3),(side*r,y+1)]
            bone_path(_curve(back,steps=5),1.6,True,shadow=True)
            end=2.0 if j<3 else (4.6 if j==3 else 8.0)
            front=[(side*r,y+1),(side*r*.96,y+3.9),(side*r*.64,y+6.2),(side*end,y+8.0)]
            bone_path(_curve(front,steps=5),3.9 if j<4 else 3.0,side<0)
    # Strong, uninterrupted sternum makes the anatomical reading immediate.
    bone_path([(0,15),(0,24),(0,36),(0,48),(0,53)],3.8)
    # Wisps of spine below the rib cage, not a decorative heart-shaped pelvis.
    # The Reaper has no legs, so let the lower bones disappear into the shroud.
    for side in (-1,1):
        bone_path(_curve([(side*2,65),(side*8,66),(side*12,70),(side*8,75)],steps=4),2.1,True)
    draw_core(robe, pose)
    # Fade the tatters into the apparition, not a baked floor shadow.
    foot=sh[1]+154+9*pose.stretch
    _scaled_alpha(robe,lambda xs,ys:(foot-ys)/40)
    if pose.fade<1: robe.putalpha(robe.getchannel("A").point(lambda a:int(a*pose.fade)))
    layer.alpha_composite(robe)


def _core_vertices(pose: Pose) -> List[Point]:
    """The same chest anchor and shape drive the crystal and clearance tests."""
    e = pose.exposed
    # Keep it modest while guarded; on collapse it fills the rib-cage opening.
    # Use the torso frame so it leans with the skeleton, not the screen.
    swell = 1.0 + 0.24*pose.beat
    w, h = (7.0 + 6.5*e)*swell, (10.0 + 7.5*e)*swell
    return [_body_space(pose, x, y+38) for x,y in
            ((0,-h),(w*.83,-h*.40),(w,h*.20),(0,h),(-w,h*.20),(-w*.83,-h*.40))]


def draw_core(layer: Image.Image, pose: Pose) -> None:
    """A violet crystal with an unmistakable gold-only vulnerability state."""
    e = pose.exposed
    core = _body_space(pose, 0, 38)
    crystal = _core_vertices(pose)
    top, ur, lr, bottom, ll, ul = crystal
    if e > 0:
        # Broad warm halo; never bleach the surrounding cloak or the scythe.
        # Keep the centre fully luminous even when the conductor holds a frame.
        pulse = .5 + .5*math.sin(pose.cloak_phase*2)
        # A beat throws the warm light wider and brighter, then lets it go.
        rx, ry = 22*(1+.4*pose.beat), 24*(1+.4*pose.beat)
        _glow(layer, lambda g: g.ellipse((*_s(add(core,(-rx,-ry))), *_s(add(core,(rx,ry)))),
              fill=(255,174,39,min(255,round(78+25*pulse+70*pose.beat)))), 7.5)
        rim, light, mid, dark = (255,236,155,255), (255,219,83,255), (234,151,28,255), (122,64,13,255)
        highlight=(255,255,222,255)
    else:
        _glow(layer, lambda g: g.ellipse((*_s(add(core,(-12,-14))), *_s(add(core,(12,14)))),
              fill=_a(VOID_AURA,.16)), 5.5)
        rim, light, mid, dark = VOID_CRYSTAL_EDGE, VOID_CRYSTAL_LIGHT, VOID_CRYSTAL_MID, VOID_CRYSTAL_DARK
        highlight=(214,215,242,255)
    # Dark outer silhouette separates the facets from the bones behind it.
    _contour(layer, crystal+[top], (30,16,30,255), 3.5 if e else 2.4)
    d=blending_draw(layer)
    for points,color in (([top,ur,core,ul],light),([ur,lr,bottom,core],mid),
                         ([ul,core,bottom,ll],dark),([top,core,ul],highlight)):
        d.polygon([_s(v) for v in points],fill=color)
    _contour(layer, crystal+[top], rim, 1.65 if e else 1.0)
    if e:
        # Bright inner face and a crisp fracture of white light.  The gold
        # shape, not a tiny sparkle or a colour-only change, is the weak cue.
        inner=[_mix(core,top,.60),_mix(core,ur,.44),_mix(core,bottom,.40),_mix(core,ul,.44)]
        d.polygon([_s(v) for v in inner], fill=(255,247,180,255))
        _contour(layer,[top,_mix(core,top,.12),_mix(core,ll,.55)],highlight,1.7)


def draw_shoulder_flaps(layer: Image.Image, pose: Pose) -> None:
    """A stiff pointed flap over each shoulder socket, with a band of trim and
    his mark, and a high collar."""
    sh=_shoulder(pose)
    for side in (-1,1):
        near=side==1
        root,elbow,_,_=_arm_joints(pose,near)
        def q(x,y): return add(sh,rotate_point((side*x,y),pose.lean))
        # Follow the upper arm just enough that it emerges from beneath the cloth.
        tip=_mix(q(47,13),_mix(root,elbow,.62),.30)
        low=_mix(q(27,24),_mix(root,elbow,.5),.18)
        outline=_curve([q(4,-9),q(17,-13),q(31,-7),tip],steps=5)+_curve([tip,_mix(tip,low,.5),low],steps=4)[1:]+[q(19,16),q(12,20),q(5,7)]
        def shrink(points,k):
            m=q(20,3)
            return [_mix(v,m,k) for v in points]
        cloth,light,fold=(CLOAK,CLOAK_LIGHT,CLOAK_DARK) if near else (CLOAK_DARK,CLOAK,FOLD)
        _cloth(layer,outline,cloth,[
            ([low,tip,q(30,8),q(6,8),q(5,20)],fold,0),
            (_curve([q(4,-9),q(17,-13),q(31,-7),tip],steps=5)+[q(28,1),q(8,-2)],light,0),
            (shrink(outline+outline[:1],.17),OUTLINE,2.6),
            (shrink(outline+outline[:1],.17),TRIM if near else RIM,1.2)],pose.fade,width=2.1)
        _emblem(layer,lambda x,y:add(q(20,2),rotate_point((x,y),pose.lean)),4.6,pose.fade*(1. if near else .6))
        collar=[q(2,3),q(5,-19),q(12,-15),q(19,-21),q(20,-7),q(13,5)]
        _cloth(layer,collar,CLOAK_DARK,[([q(2,3),q(5,-19),q(12,-15),q(10,3)],CLOAK,0),(collar[1:4],RIM,1.4)],pose.fade,width=1.7)


def draw_hood(layer: Image.Image, pose: Pose) -> None:
    """A compact, sharply swept cowl with a cavernous, faceless opening."""
    sh=_shoulder(pose)
    tilt=pose.lean+pose.hood_tilt
    v=pose.view
    h=add(sh,rotate_point((5*v,-20),tilt))
    def q(x,y): return add(h,rotate_point((x*.79,y*.80),tilt))
    # The peak of the hood trails behind his head and lags as he moves.
    lag=5*pose.cloak_back+2.5*math.sin(pose.cloak_phase+1.1)
    peak=q(-33*v-13-lag,-57+3*math.sin(pose.cloak_phase))
    outer=_curve([q(-31,27),q(-40,6),q(-38,-20),q(-34-4*v,-40),peak],steps=4)+_curve([peak,q(-8-6*v,-46),q(12,-41),q(30,-23),q(35,-3),q(30,17),q(19,30)],steps=5)[1:]
    base=[outer[-1],q(11,31),q(8,38),q(0,33),q(-7,40),q(-15,32),q(-24,37),outer[0]]
    cowl=outer+base[1:-1]
    hood=Image.new("RGBA",layer.size)
    # A crown seam, and the shaded side of the turned head.
    crown=_curve([peak,q(-16-8*v,-30),q(-24,-8),q(-26,12),q(-16,33)],steps=5)
    _cloth(hood,cowl,CLOAK,[
        (crown+[q(-24,40),q(-45,24),q(-46,-20),peak],CLOAK_DARK,0),
        (_curve([q(-38,16),q(-36,-6),q(-33,-28),peak],steps=4)+[q(-50,-30),q(-50,20)],FOLD,0),
        (_curve([peak,q(-6-6*v,-41),q(12,-36),q(26,-19),q(31,-2)],steps=5)+_curve([q(24,-10),q(10,-29),q(-8,-33),peak],steps=5),CLOAK_LIGHT,0),
        (crown,OUTLINE,2.4),([(x+.8,y) for x,y in crown],RIM,1.1),
        (_curve([q(-31,22),q(-31,2),q(-29,-16)],steps=4),_a(DEEP,.8),1.8),
        (outer,RIM,1.8)],width=2.3)
    # Recessed face with a pointed, uneven lower rim, keeping it faceless.
    shift=5*v
    opening=_curve([q(-20+shift,19),q(-25+shift,-4),q(-19+shift,-22),q(-4+shift,-30),
                    q(14+shift,-23),q(24+shift,-6),q(23+shift,14),q(12+shift,26)])
    lip=opening+_curve([opening[-1],q(0+shift,30),opening[0]])[1:]
    _panel(hood,lip,(25,14,48,255),(3,3,13,255),q(12,-23),q(-7,20),edge=(24,12,47,255),width=3.4)
    rim=opening+_curve([opening[-1],q(0+shift,30),opening[0]])[1:]
    _contour(hood,rim,OUTLINE,5.4)
    _contour(hood,rim,CLOAK_LIGHT,3.5)
    _contour(hood,opening,TRIM,1.3)
    _emblem(hood,lambda x,y:q(8*v+x*1.25,-35+y*1.25),4.0,.95)
    # A small overlapping inner fold makes the cavity read as recessed, not a mask.
    _contour(hood,_curve([q(-15+shift,15),q(-20+shift,-3),q(-14+shift,-18)]),(58,38,108,200),1.6)
    if pose.fade<1: hood.putalpha(hood.getchannel("A").point(lambda a:int(a*pose.fade)))
    layer.alpha_composite(hood)
    draw_face(layer,pose,h,tilt)


#: The eyes' size against the hood (they carry its whole expression).
EYE_SCALE = 1.85

#: Each expression: how open its eyes are, how hard the brow bears down
#: (anger), and whether the pupils show.
EXPRESSIONS = {
    "calm": (0.55, 0.3, False),
    "menace": (0.38, 1.0, False),
    "fury": (1.0, 1.25, True),
    "pain": (0.16, -0.4, False),
}


def draw_face(layer: Image.Image, pose: Pose, h: Point, tilt: float) -> None:
    """The FACE in the void of the hood: two EYE-SHARDS whose inner corners
    dip toward each other under a carved BROW (a scowl), narrowed to slits
    in menace, blazing wide with slit PUPILS in fury, squeezed in pain (one
    flickering). It has no mouth (Jon): the eyes and the brow carry it all."""
    openness, anger, pupils = EXPRESSIONS.get(pose.expression, EXPRESSIONS["menace"])
    glow = pose.eye_glow * pose.fade
    shift = -5.0 * (1.0 - pose.view)  # the face centres as it turns to us
    for side, ex in ((-1.0, -3.0 + shift), (1.0, 10.0 + shift)):
        e = add(h, rotate_point((ex, -2), tilt))
        flicker = 0.35 if (pose.expression == "pain" and side < 0) else 1.0
        inner, outer = -side, side
        eye = [
            add(e, rotate_point((inner * 3.2, 1.0 * anger), tilt)),
            add(e, rotate_point((0.4 * outer, -1.2 - 1.4 * openness), tilt)),
            add(e, rotate_point((outer * 3.4, -1.6 * anger - 0.4), tilt)),
            add(e, rotate_point((0.6 * outer, 0.6 + 1.2 * openness), tilt)),
        ]
        # Big enough to read as a glare at gameplay scale.
        eye = [(e[0] + (p[0] - e[0]) * EYE_SCALE, e[1] + (p[1] - e[1]) * EYE_SCALE) for p in eye]
        _glow(layer, lambda g, eye=eye: g.polygon([_s(p) for p in eye], fill=_a(GLOW, glow * flicker)), 1.6 + 2.4 * pose.eye_glow)
        d = blending_draw(layer)
        d.polygon([_s(p) for p in eye], fill=_a(EYE, pose.fade * flicker))
        # A thin upper highlight reads more cleanly than a second filled polygon and avoids line artifacts.
        d.line([_s(_mix(eye[1], eye[0], .12)), _s(eye[1]), _s(eye[2]), _s(_mix(eye[2], eye[3], .18))],
               fill=_a(WHITE_HOT, 0.72 * pose.fade * flicker), width=max(1, int(0.65 * SUPER)))
        if pupils:
            d.line([_s(add(e, rotate_point((0.15 * outer, -1.35), tilt))), _s(add(e, rotate_point((0.15 * outer, 1.15), tilt)))], fill=_a(VOID, pose.fade), width=max(1, int(0.75 * SUPER)))
        # A flare streaking off the outer corner.
        _glow(layer, lambda g, o=eye[2]: g.line([_s(o), _s(add(o, rotate_point((outer * 5.2 * pose.eye_glow, -1.2 * pose.eye_glow), tilt)))],
                                               fill=_a(EYE, 0.72 * glow * flicker), width=max(1, int(0.85 * SUPER))), 0.5)
    # The brow: the hood's dark carved down in a V over both eyes.
    if anger > 0:
        brow = [add(h, rotate_point((x + shift, y), tilt)) for x, y in ((-4, -6.5), (14, -6.5), (14, -4.4 - 0.6 * anger), (5, -1.6 + 0.4 * anger), (-4, -4.4 - 0.6 * anger))]
        blending_draw(layer).polygon([_s(p) for p in brow], fill=_a(VOID, pose.fade))



def _arm_joints(pose: Pose, near: bool):
    sh=_shoulder(pose)
    root=add(sh,rotate_point(((21 if near else -21)+(2 if near else -2)*(1-pose.view),6),pose.lean))
    angles=pose.near_arm if near else pose.far_arm
    elbow=_along(root,angles[0],25.)
    wrist=_along(elbow,angles[0]+angles[1],25.)
    return root,elbow,wrist,angles


def _hand(pose: Pose, near: bool) -> Point:
    return _arm_joints(pose,near)[2]


def draw_arm(layer: Image.Image, pose: Pose, near: bool, part: str = "all") -> None:
    """Tapered upper sleeve and exposed paired bones; separate hand paint pass."""
    root,elbow,wrist,angles=_arm_joints(pose,near)
    alpha=pose.fade
    a,b=angles[0],sum(angles)
    def at(point, angle, x,y): return _along(_along(point,angle,y),angle+90,x)
    bone=(221,216,239,255) if near else (173,165,205,255)
    if part in ("all","limb"):
        # Two visible long bones with joint caps. Keep a gap between radius and ulna.
        for side in (-1,1):
            x0=at(elbow,b,side*2.6,-1)
            x1=at(_mix(elbow,wrist,.62),b,side*2.2,0)
            x2=at(wrist,b,side*1.4,0)
            _contour(layer,[x0,x1,x2],_a(OUTLINE,alpha),4.2)
            _contour(layer,[x0,x1,x2],_a(bone if side==1 else (162,151,198,255),alpha),2.35)
        d=blending_draw(layer)
        for point,angle in ((elbow,b),(wrist,b)):
            for side in (-1,1):
                x,y=at(point,angle,side*2.0,0)
                d.ellipse((*_s((x-2,y-2)),*_s((x+2,y+2))),fill=_a(bone,alpha),outline=_a(OUTLINE,alpha),width=max(1,int(.75*SUPER)))
        # A wide sleeve, torn at its end, past the elbow.
        cuff=_mix(elbow,wrist,.34)
        left=_curve([at(root,a,-8,-3),at(_mix(root,elbow,.48),a,-10,0),at(elbow,(a+b)/2,-10,0),at(cuff,b,-11,1)],steps=4)
        right=_curve([at(root,a,8,-3),at(_mix(root,elbow,.48),a,10,0),at(elbow,(a+b)/2,12,0),at(cuff,b,11,0)],steps=4)
        end=[at(cuff,b,-9,8),at(cuff,b,-5,2),at(cuff,b,-2,10),at(cuff,b,2,3),at(cuff,b,6,9),at(cuff,b,8,2)]
        cloth,light,fold=(CLOAK,CLOAK_LIGHT,CLOAK_DARK) if near else (CLOAK_DARK,CLOAK,FOLD)
        _cloth(layer,left+end+right[::-1],cloth,[
            ([at(root,a,3,-4),at(elbow,(a+b)/2,3,0),at(cuff,b,2,12),at(cuff,b,16,12),at(elbow,(a+b)/2,18,0),at(root,a,14,-4)],fold,0),
            (_curve([at(root,a,-4,0),at(elbow,(a+b)/2,-5,0),at(cuff,b,-6,9)],steps=4),light,3.2),
            (_curve([at(root,a,1,2),at(elbow,(a+b)/2,2,-2),at(cuff,b,1,6)],steps=4),_a(DEEP,.9),1.6),
            (left,RIM,1.6),([left[-1]]+end+[right[-1]],TRIM if near else RIM,1.7)],alpha,width=1.9)
    if part == "limb":
        return
    # A palm with knuckles; grip the actual scythe shaft.
    d=blending_draw(layer)
    if near:
        ang=math.radians(pose.scythe)
        up=(math.sin(ang),-math.cos(ang)); across=(math.cos(ang),math.sin(ang))
        def h(x,y):return add(wrist,(across[0]*x+up[0]*y,across[1]*x+up[1]*y))
        palm=_curve([h(-5,-5),h(-6,2),h(-2,6),h(4,5),h(6,0),h(4,-5),h(-5,-5)])
        _panel(layer,palm,bone,(116,105,158,255),h(-3,4),h(5,-5),alpha,OUTLINE,1.5)
        for k in range(3):
            yy=(k-1)*3
            line=_curve([h(-1,yy),h(3,yy+1),h(5,yy),h(3,yy-1)],steps=4)
            _contour(layer,line,_a(OUTLINE,alpha),2.9)
            _contour(layer,line,_a(bone,alpha),1.8)
        _contour(layer,[h(-5,-2),h(-1,1),h(1,3)],_a(bone,alpha),2.4)
    else:
        def h(x,y): return at(wrist,b,x,y)
        palm=_curve([h(-4,-4),h(-5,2),h(-3,6),h(4,5),h(5,0),h(3,-4),h(-4,-4)])
        _panel(layer,palm,bone,(105,96,145,255),h(-4,1),h(5,3),alpha,OUTLINE,1.5)
        for k,(dx,l) in enumerate(((-3.5,12),(-1,16),(2,15),(4.5,11))):
            start=h(dx,4)
            spread=(-21+14*k)*(.55+.45*pose.charge)
            mid=_along(start,b+spread,l*.58)
            tip=_along(mid,b+spread+10+42*pose.exposed,l*.42)
            claw=_mix(mid,tip,.72)
            _contour(layer,[start,mid,claw],_a(OUTLINE,alpha),3.4)
            _contour(layer,[claw,tip],_a(OUTLINE,alpha),2.0)
            _contour(layer,[start,mid,claw],_a(bone,alpha),2.0)
            _contour(layer,[claw,tip],_a(WHITE_HOT,alpha),.8)
        _contour(layer,[h(-4,0),h(-8,4),h(-7,8)],_a(OUTLINE,alpha),3.4)
        _contour(layer,[h(-4,0),h(-8,4),h(-7,8)],_a(bone,alpha),1.9)


def _scythe_top(pose: Pose) -> Point:
    hand = _hand(pose, near=True)
    a = math.radians(pose.scythe)
    return (hand[0] + math.sin(a) * 65, hand[1] - math.cos(a) * 65)


def draw_scythe(layer: Image.Image, pose: Pose) -> None:
    """The executioner's scythe: an imposing hooked spectral blade."""
    hand=_hand(pose,True)
    a=math.radians(pose.scythe)
    up=(math.sin(a),-math.cos(a)); fwd=(math.cos(a),math.sin(a))
    top=_scythe_top(pose); alpha=pose.fade
    def q(x,y): return add(top,(.93*(fwd[0]*x-up[0]*y),.93*(fwd[1]*x-up[1]*y)))
    butt=add(hand,(-up[0]*59,-up[1]*59))
    def along(t,x): return add(_mix(butt,top,t),(fwd[0]*x,fwd[1]*x))
    # A shaft of old wood, a little crooked, bound with bands.
    crook=[along(t,1.3*math.sin(t*7.5)*math.sin(math.pi*t)) for t in np.linspace(0,1,15)]
    _contour(layer,crook,_a(OUTLINE,alpha),8.2)
    _contour(layer,crook,_a((72,50,108,255),alpha),5.4)
    _contour(layer,[add(p,(-fwd[0]*1.3,-fwd[1]*1.3)) for p in crook],_a((138,112,184,255),alpha),1.5)
    for t in (.06,.10,.36,.40,.78,.82,.86):
        _contour(layer,[along(t,-3.4),along(t+.012,3.4)],_a(OUTLINE,alpha),3.6)
        _contour(layer,[along(t,-3.2),along(t+.012,3.2)],_a(TRIM if t in (.10,.36,.82) else METAL,alpha),1.9)
    def foot(x,y): return add(butt,(fwd[0]*x-up[0]*y,fwd[1]*x-up[1]*y))
    _cloth(layer,[foot(-4.6,-2),foot(4.6,-2),foot(5.4,4),foot(0,15),foot(-5.4,4)],METAL,[
        ([foot(0,-3),foot(6,-3),foot(6,5),foot(0,15)],METAL_DARK,0),([foot(-3,-1),foot(-3.4,4),foot(-.6,11)],TRIM,1.1)],alpha,width=1.7)
    # The blade is a crystal: night at its back, light at its cutting edge.
    # Its outline is his hit shape (`_attack_hitboxes`).
    outer=_blade_outer(pose)
    inner=_blade_edge(pose)
    blade=outer+inner[1:]
    _glow(layer,lambda g:g.line([_s(v) for v in inner],fill=_a((164,128,255,255),.95*alpha),width=int(8*SUPER),joint="curve"),3.6)
    _glow(layer,lambda g:g.line([_s(v) for v in outer],fill=_a(GLOW,.5*alpha),width=int(4*SUPER),joint="curve"),2.4)
    ridge=_curve([q(-2,3),q(15,2),q(35,4),q(56,17),q(70,40),outer[-1]],steps=8)
    bevel=_curve([q(-1,9),q(15,9),q(34,12),q(54,24),q(68,44),outer[-1]],steps=8)
    nodes=[q(9,-3),q(24,-5),q(33,3),q(47,3),q(56,14),q(68,22),q(72,38)]
    links=((0,1),(1,2),(1,3),(2,3),(3,4),(3,5),(4,5),(4,6),(5,6))
    _cloth(layer,blade,(74,48,150,255),[
        (outer+ridge[::-1],(52,32,112,255),0),
        (ridge+bevel[::-1],(118,86,214,255),0),
        (bevel+inner[1:],(206,190,255,255),0),
        (ridge,(166,138,244,255),1.2),
        *[([nodes[i],nodes[j]],(156,146,240,220),1.0) for i,j in links],
        (outer,(150,124,226,255),2.2)],alpha,width=2.1)
    d=blending_draw(layer)
    for k,(x,y) in enumerate(nodes):
        r=1.9 if k in (1,3,5) else 1.35
        d.ellipse((*_s((x-r,y-r)),*_s((x+r,y+r))),fill=_a((236,240,255,255),alpha))
    _contour(layer,inner,_a((250,248,255,255),alpha),2.2+pose.charge*.8)
    # The head: a hook at the back, a ring, and the star that it holds.
    spur=_curve([q(-5,-6),q(-15,-9),q(-22,-2),q(-24,8)],steps=4)+_curve([q(-24,8),q(-17,2),q(-10,2),q(-6,6)],steps=4)[1:]
    _cloth(layer,spur,(98,72,176,255),[(spur[:len(spur)//2],(190,170,250,255),2.0)],alpha,width=1.8)
    ring=[q(9.5*math.sin(k*math.tau/10),9.5*math.cos(k*math.tau/10)) for k in range(10)]
    _cloth(layer,ring,METAL,[([q(-10,0),q(10,0),q(10,12),q(-10,12)],METAL_DARK,0),(ring+ring[:1],TRIM,1.8)],alpha,width=1.8)
    _glow(layer,lambda g:g.ellipse((*_s(add(top,(-9,-9))),*_s(add(top,(9,9)))),fill=_a((176,146,255,255),.9*alpha)),3.4)
    d=blending_draw(layer)
    d.ellipse((*_s(add(top,(-5.6,-5.6))),*_s(add(top,(5.6,5.6)))),fill=_a((40,22,88,255),alpha))
    d.polygon([_s(q(x,y)) for x,y in ((0,-6.4),(1.7,-1.7),(6.4,0),(1.7,1.7),(0,6.4),(-1.7,1.7),(-6.4,0),(-1.7,-1.7))],fill=_a(WHITE_HOT,alpha))


def _blade_point(pose: Pose, x: float, y: float) -> Point:
    top=_scythe_top(pose)
    a=math.radians(pose.scythe)
    up=(math.sin(a),-math.cos(a)); fwd=(math.cos(a),math.sin(a))
    return add(top,(.93*(fwd[0]*x-up[0]*y),.93*(fwd[1]*x-up[1]*y)))


def _blade_outer(pose: Pose) -> List[Point]:
    return _curve([_blade_point(pose, x, y) for x, y in
                   ((-6,-4),(12,-13),(35,-10),(56,1),(72,21),(79,44),(72,65))], steps=8)


def _blade_edge(pose: Pose) -> List[Point]:
    return _curve([_blade_point(pose, x, y) for x, y in
                   ((72,65),(66,44),(51,26),(33,17),(14,15),(0,13),(-6,-4))], steps=8)


def draw_graph_cut_slash(layer: Image.Image, pose: Pose) -> None:
    """The crescent that the blade leaves behind it: its own reach, turned
    back about the grip as far as it has swept. It is behind the weapon, and
    the hit shape is the blade's alone."""
    if not pose.blade_history: return
    hand=_hand(pose,True)
    outer=_blade_outer(pose)
    far=max(outer,key=lambda v:math.dist(v,hand))
    near=_mix(_scythe_top(pose),hand,.12)
    begun=pose.blade_history[0].scythe
    swept=max(28.,min(92.,(pose.scythe-begun)*1.7))
    n=22
    def back(point,t):
        """``point`` where it was, ``t`` of the way back along the sweep."""
        return add(hand,rotate_point((point[0]-hand[0],point[1]-hand[1]),-swept*t))
    rim=[back(far,k/n) for k in range(n+1)]
    # The crescent closes on its outer edge toward its tail.
    root=[_mix(back(near,k/n),rim[k],(k/n)**.8) for k in range(n+1)]
    _glow(layer,lambda g:g.line([_s(v) for v in rim[:n*3//4]],fill=_a(GLOW,.95),width=int(7*SUPER),joint="curve"),3.)
    for k in range(n):
        power=(1-k/n)**1.2
        body=[_mix(a,b,.42) for a,b in ((rim[k],root[k]),(rim[k+1],root[k+1]))]
        _panel(layer,[rim[k],rim[k+1],root[k+1],root[k]],(118,76,232,255),(118,76,232,255),rim[k],root[k],.62*power)
        _panel(layer,[rim[k],rim[k+1],body[1],body[0]],(206,184,255,255),(150,112,250,255),rim[k],body[0],.80*power)
    for a,b,wide in ((0,8,2.8),(8,14,1.8),(14,20,.9)):
        _contour(layer,rim[a:b+1],_a(WHITE_HOT,.95-.03*a),wide)
    # What it cut: short links of the graph, thrown off outside the crescent.
    for k in range(3,n-2,3):
        way=rim[k]; far_=math.dist(way,hand)
        grow=1+(5+(k%2)*4)/far_
        a,b=(add(hand,((v[0]-hand[0])*grow,(v[1]-hand[1])*grow)) for v in (way,_mix(way,rim[k+1],.62)))
        if all(5<v<FRAME_SIZE[0]-5 for v in (*a,*b)):
            _contour(layer,[a,b],_a(NODE,.9*(1-k/n)+.1),2.)


def draw_orthogonal_slash(layer: Image.Image, pose: Pose) -> None:
    """The ORTHOGONAL DOUBLE-SLASH: a level sweep, then a cut square to it
    (Gram-Schmidt: project, then the orthogonal part), and a right-angle
    mark where they cross."""
    cross = add(pose.centre, (72, -10))
    for u, horizontal in ((pose.ortho_sweep, True), (pose.ortho_cut, False)):
        if u < 0:
            continue
        fade = 1.0 - max(0.0, (u - 0.7) / 0.3)
        span = 90.0 * min(1.0, u * 1.6)
        def lens(half):
            """A stroke that is thin at both ends and bends a little."""
            pts = []
            for way in (1, -1):
                for k in range(13)[::way]:
                    t = k / 12
                    along = -70 + (span + 8) * t
                    across = 5.0 * math.sin(math.pi * t) - 2.5 + way * half * math.sin(math.pi * t ** .7)
                    pts.append(add(cross, (along, across) if horizontal else (-across, along + 10)))
            return pts
        _glow(layer, lambda g: g.polygon([_s(p) for p in lens(8.0)], fill=_a(GLOW, fade)), 3.0)
        _cloth(layer, lens(5.6), (150, 112, 255, 255), [(lens(3.4), (214, 196, 255, 255), 0), (lens(1.5), WHITE_HOT, 0)], fade, edge=None)
    if pose.ortho_cut > 0.3:
        m = 7.0
        blending_draw(layer).line([_s((cross[0] + m, cross[1])), _s((cross[0] + m, cross[1] - m)), _s((cross[0], cross[1] - m))],
                                  fill=_a(NODE, 0.9), width=int(1.2 * SUPER))


def draw_edge_volley(layer: Image.Image, pose: Pose) -> None:
    """Three descending pulses, matching the three lane attack rhythm.

    These are local casting effects. World-space lanes are conductor-owned.
    """
    if pose.volley < 0 and pose.focus <= 0:
        return
    # The charge glyph is specific to the volley; projection has its own tell.
    if pose.projection > 0 or pose.ortho_sweep >= 0:
        return
    pts = _graph_points(pose)
    for k, node in enumerate((2,4,6)):
        p=pts[node]
        u=max(0.0,min(1.0,pose.volley*1.65-k*.27)) if pose.volley>=0 else 0.0
        # Keep the casting marks inside the local sprite; lane effects are not baked.
        q=add(p,(10+12*u, 10+24*u))
        alpha=.48+.45*max(u,pose.focus)
        diamond=[add(q,(-4,0)),add(q,(0,-6)),add(q,(4,0)),add(q,(0,6))]
        _contour(layer,diamond+[diamond[0]],_a(NODE,alpha),1.6)
        _contour(layer,[p,q],_a(GLOW,alpha),1.3)
        if pose.volley>=0 and u>0:
            _glow(layer,lambda g,q=q:g.ellipse((*_s(add(q,(-5,-5))),*_s(add(q,(5,5)))),fill=_a(GLOW,alpha)),2.1)


def draw_null_space(layer: Image.Image, pose: Pose) -> None:
    """Split apex links and light the two detached components, not the gap."""
    if pose.null_split <= 0:
        return
    pts=_graph_points(pose)
    for ids in ((1,2,3,4,5),(7,8,9,10,11)):
        outline=[pts[i] for i in ids]
        opacity=pose.null_split*(.5+.5*pose.null_fire)
        _contour(layer,outline,_a(NODE,opacity),1.5+pose.null_fire*1.8)
        if pose.null_fire:
            _glow(layer,lambda g,outline=outline:g.line([_s(p) for p in outline],fill=_a(GLOW,opacity),width=int(5*SUPER),joint="curve"),2.8)


def draw_projection(layer: Image.Image, pose: Pose) -> None:
    if pose.projection<=0:return
    k=pose.projection
    a=add(_hand(pose,False),(5,0))
    b=add(pose.centre,(95,-18))
    v=add(b,(-15,-53))
    color=(176,224,255,255)
    for start,end in ((a,b),(a,v),(v,b)):
        end=_mix(start,end,k)
        for i in range(12):
            _contour(layer,[_mix(start,end,i/12),_mix(start,end,(i+.60)/12)],_a(color,.8*k),1.45)
    if k>.65:
        size=8*k
        _contour(layer,[add(b,(-size,0)),add(b,(-size,-size)),add(b,(0,-size))],_a(color,k),1.6)
        _contour(layer,[add(v,(0,-4)),add(v,(4,0)),add(v,(0,4)),add(v,(-4,0)),add(v,(0,-4))],_a(NODE,k),1.4)


# --- assembly ---------------------------------------------------------------------


def _spectral_dissolve(img: Image.Image, pose: Pose) -> Image.Image:
    """Coherent band erosion and shards traveling from the apparition to its graph."""
    k=pose.dissolve
    if k<=0:return img
    a=np.asarray(img.getchannel("A"),np.float32)
    xs,ys=_grid(img.size)
    cx,cy=pose.centre
    # Ribbons break along warped diagonal wavefronts, with highlighted broken edges.
    field=.5+.19*np.sin((xs-cx)*.17+(ys-cy)*.10)+.12*np.sin((ys-cy)*.31+np.sin(xs*.12)*1.8)+.12*np.sin(xs*.07-ys*.16)
    field=np.clip(field,0,1)
    survive=np.clip((field-k+.10)/.10,0,1)
    glow=np.clip((field-k+.08)/.08,0,1)*np.clip((k+.11-field)/.11,0,1)
    px=np.asarray(img).copy()
    px[:,:,:3]=np.clip(px[:,:,:3].astype(np.float32)+glow[...,None]*np.array([100,80,150]),0,255).astype(np.uint8)
    px[:,:,3]=(a*survive).astype(np.uint8)
    out=Image.fromarray(px,"RGBA")
    rng=np.random.default_rng(32)
    d=blending_draw(out)
    pts=_graph_points(pose)
    # Seed once for reproducible pixels and motion. Only sample solid source artwork.
    for j in range(150):
        x=cx+rng.uniform(-82,85); y=cy+rng.uniform(-118,114)
        xx,yy=int(x*SUPER),int(y*SUPER)
        if not(0<=xx<img.width and 0<=yy<img.height) or a[yy,xx]<140:continue
        target=pts[j%len(pts)]
        f=k*(.35+.65*rng.random())
        q=_mix((x,y),target,f)
        q=add(q,(math.sin(j*3.4)*15*k,math.cos(j*2.1)*12*k))
        r=(.9+1.7*rng.random())*(.65+.6*k)
        d.polygon([_s(add(q,(0,-r*1.6))),_s(add(q,(r,0))),_s(add(q,(0,r*1.6))),_s(add(q,(-r,0)))],fill=_a(NODE,min(1,k*2)*(.50+.45*rng.random())))
    return out


def has_cast_graph(pose: Pose) -> bool:
    """Draw the fragments during dissolution, the two groups during Null
    Space, or the graph a phase transition draws again."""
    return pose.exposed == 0 and (pose.dissolve > 0 or pose.null_split > 0 or pose.reform > 0)


def draw_reaper(pose: Pose) -> Image.Image:
    img=Image.new("RGBA",(FRAME_SIZE[0]*SUPER,FRAME_SIZE[1]*SUPER))
    c=pose.centre
    graph=replace(pose,fade=pose.reform if pose.reform>0 else max(pose.fade,.85*pose.dissolve))
    _glow(img,lambda g:g.ellipse((*_s(add(c,(-65,-92))),*_s(add(c,(60,82)))),fill=_a(GLOW,.075*(1-.75*pose.exposed)*max(pose.fade,.5*pose.dissolve))),13.)
    if has_cast_graph(pose):
        draw_constellation(img,graph,edges_only=True)
    # Draw the trail behind the actor and weapon. It originates in the real blade path.
    draw_graph_cut_slash(img,pose)
    if pose.fade>.02 or pose.dissolve>0:
        body=Image.new("RGBA",img.size)
        # Fragmentation owns the material's alpha, rather than fading all parts twice.
        material=replace(pose,fade=1.0) if pose.dissolve>0 else pose
        draw_cloak_ribbons(body,material)
        far_forward=material.far_arm[0]>45
        if not far_forward:
            draw_arm(body,material,near=False)
        draw_robe(body,material)
        if far_forward:
            draw_arm(body,material,near=False,part="limb")
        draw_arm(body,material,near=True,part="limb")
        draw_shoulder_flaps(body,material)
        draw_hood(body,material)
        if far_forward:
            draw_arm(body,material,near=False,part="hand")
        draw_scythe(body,material)
        draw_arm(body,material,near=True,part="hand")
        h=add(_shoulder(material),rotate_point((5*material.view,-20),material.lean+material.hood_tilt))
        _light_pass(body,[(_scythe_top(material),32.,GLOW,.30*material.fade),(h,15.,EYE,.18*material.eye_glow*material.fade)])
        body=_spectral_dissolve(body,pose)
        img.alpha_composite(body)
    # Luminous motes travel up from the trailing hem. No ground shadow.
    rng=np.random.default_rng(5); d=blending_draw(img)
    for j in range(30):
        u=rng.random(); v=rng.random(); phase=rng.random()
        x=c[0]-62+124*u-8*pose.cloak_back
        y=c[1]+45+64*v-((pose.cloak_phase/math.tau+phase)%1)*47
        x+=math.sin(y*.07+phase*math.tau)*7
        r=.65+1.05*rng.random()
        d.ellipse((*_s(add((x,y),(-r,-r))),*_s(add((x,y),(r,r)))),fill=_a(NODE,(.25+.3*v)*max(.3,pose.fade)))
    if has_cast_graph(pose):
        draw_constellation(img,graph,edges_only=False)
    draw_projection(img,pose)
    draw_null_space(img,pose)
    draw_edge_volley(img,pose)
    draw_orthogonal_slash(img,pose)
    return img


def _keyed(i: int, keys) -> object:
    """Ease between authored ``(frame, value)`` keys. A value is a number or
    a tuple of numbers."""
    if i <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if i <= f1:
            k = smoothstep((i - f0) / (f1 - f0))
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return keys[-1][1]


#: PHASE SHIFT (phase I to II, 12 frames): it recoils and its graph
#: collapses (0-2), it flares out and draws the graph again larger while the
#: scythe swings up (3-6), then it settles into a ready hold (7-11). Each transition row ends on
#: the pose of ``idle`` frame 0, so the return to idle does not pop.
_PHASE_SHIFT = dict(
    lean=[(0, 8.0), (2, -14.0), (4, -8.0), (6, 16.0), (8, 11.0), (11, 8.0)],
    hood_tilt=[(0, 0.0), (2, -16.0), (4, -10.0), (6, 8.0), (8, 2.0), (11, 0.0)],
    x=[(0, 176.0), (2, 166.0), (5, 171.0), (7, 180.0), (11, 176.0)],
    y=[(0, 200.0), (2, 203.0), (5, 196.0), (8, 199.0), (11, 200.0)],
    near_arm=[(0, (27.0, 63.0)), (2, (12.0, 92.0)), (5, (148.0, 22.0)), (7, (72.0, 40.0)), (9, (34.0, 60.0)), (11, (27.0, 63.0))],
    scythe=[(0, 10.0), (2, 42.0), (5, -38.0), (7, 22.0), (9, 6.0), (11, 10.0)],
    far_arm=[(0, (-30.0, -5.0)), (2, (-12.0, 40.0)), (5, (-118.0, 12.0)), (8, (-45.0, 0.0)), (11, (-30.0, -5.0))],
    cloak_back=[(0, 0.0), (2, -0.5), (5, 0.9), (8, 0.3), (11, 0.0)],
    flare=[(0, 0.12), (2, 0.3), (5, 1.0), (8, 0.45), (11, 0.12)],
    stretch=[(0, 0.0), (2, -0.5), (5, 0.9), (8, 0.2), (11, 0.0)],
    eye_glow=[(0, 0.6), (1, 1.0), (5, 1.3), (9, 0.8), (11, 0.6)],
    graph_rot=[(0, 0.0), (5, -10.0), (9, 4.0), (11, 0.0)],
    reform=[(0, 0.0), (1, 0.7), (3, 1.0), (8, 1.0), (11, 0.0)],
    graph_spread=[(0, 0.95), (2, 0.7), (5, 1.33), (8, 1.28), (11, 1.2)],
    relink=[(0, 0.3), (2, 1.0), (3, 0.9), (7, 0.0)],
    charge=[(0, 0.0), (5, 1.0), (8, 0.3), (11, 0.0)],
)

#: ASCEND (phase II to enrage, 12 frames): the hood rears back and the eyes
#: blaze (0-2), the graph tears apart while the scythe spins once overhead
#: (2-7), the graph links again, then it lands in its stance (8-11).
_ASCEND = dict(
    lean=[(0, 8.0), (1, -20.0), (3, -17.0), (5, -6.0), (7, 14.0), (9, 10.0), (11, 8.0)],
    hood_tilt=[(0, -6.0), (1, -26.0), (3, -22.0), (6, -10.0), (9, -2.0), (11, 0.0)],
    x=[(0, 176.0), (11, 176.0)],
    y=[(0, 200.0), (2, 194.0), (6, 195.0), (9, 200.0), (11, 200.0)],
    near_arm=[(0, (27.0, 63.0)), (2, (158.0, 16.0)), (6, (158.0, 16.0)), (8, (62.0, 45.0)), (11, (27.0, 63.0))],
    # One full turn overhead: a quarter turn a frame while the arm is up.
    scythe=[(0, 10.0), (2, -30.0), (3, 60.0), (4, 150.0), (5, 240.0), (6, 330.0), (7, 390.0), (9, 375.0), (11, 370.0)],
    far_arm=[(0, (-30.0, -5.0)), (1, (-100.0, 20.0)), (3, (-140.0, 10.0)), (6, (-130.0, 10.0)), (9, (-50.0, 0.0)), (11, (-30.0, -5.0))],
    cloak_back=[(0, 0.0), (1, -0.6), (3, -0.4), (5, 0.9), (8, 0.4), (11, 0.0)],
    flare=[(0, 0.3), (2, 1.0), (7, 1.0), (11, 0.12)],
    stretch=[(0, 0.0), (1, 0.9), (4, 0.8), (8, 0.2), (11, 0.0)],
    eye_glow=[(0, 1.0), (1, 1.7), (4, 1.6), (8, 1.0), (11, 0.6)],
    graph_rot=[(0, 0.0), (2, 8.0), (4, -8.0), (6, 6.0), (8, -3.0), (11, 0.0)],
    reform=[(0, 0.35), (1, 1.0), (8, 1.0), (10, 0.4), (11, 0.0)],
    graph_spread=[(0, 1.1), (2, 1.35), (5, 1.25), (8, 1.32), (11, 1.3)],
    tear=[(0, 0.0), (2, 1.0), (4, 1.0), (7, 0.0)],
    relink=[(0, 0.0), (1, 1.0), (4, 1.0), (7, 0.0)],
    charge=[(0, 0.3), (2, 1.0), (7, 1.0), (10, 0.0)],
)

_TRANSITIONS = {"phase_shift": _PHASE_SHIFT, "ascend": _ASCEND}

#: The frames whose blade trail is sampled from the authored trajectory.
_SWEEP_FRAMES = {"attack_side": range(6, 10), "ascend": range(3, 8)}


def _transition_pose(animation: str, i: int, base: Pose) -> Pose:
    keys = _TRANSITIONS[animation]
    values = {name: _keyed(i, track) for name, track in keys.items()}
    x, y = values.pop("x"), values.pop("y")
    if animation == "ascend":
        # It shakes with the fury, still at the stance.
        x += 2.5 * math.sin(i * 2.7) * math.sin(min(1.0, i / 9) * math.pi)
        expression = "fury" if i <= 8 else "menace"
    else:
        expression = "pain" if i <= 2 else "fury" if i <= 8 else "menace"
    return replace(base, centre=(x, y), expression=expression, **values)


def _base_pose(animation: str, i: int, n: int) -> Pose:
    t = i / max(1, n)
    u = i / max(1, n - 1)
    w = math.sin(t * math.tau)
    base = Pose(centre=(176.0, 200.0 + 3.0 * w), cloak_phase=t * math.tau, graph_rot=6.0 * w, eye_glow=0.6 + 0.2 * w)
    if animation in _TRANSITIONS:
        return _transition_pose(animation, i, base)
    if animation == "idle":
        return replace(base, near_arm=(27.0 + 3 * w, 63.0), hood_tilt=-2*w, cloak_back=.15*w)
    if animation == "walk":
        return replace(base, lean=22.0 + 3*w, cloak_back=0.95 + .15*w, centre=(176.0 + 3 * w, 198.0), scythe=30.0, near_arm=(55.0, 50.0), graph_rot=10 * w)
    if animation == "attack_side":
        if i <= 5:  # telegraph: the scythe raised back, eyes and nodes flare
            k = i / 5.0
            # It draws itself up and back, the hood lifting, eyes widening.
            return replace(base, lean=8.0 - 18.0 * k, hood_tilt=-10.0 * k, scythe=10.0 - 80.0 * k, near_arm=(40.0 + 105.0 * k, 60.0 - 40.0 * k),
                           far_arm=(-10.0 - 50.0 * k, 30.0 + 30.0 * k), eye_glow=0.7 + 0.3 * k, graph_spread=1.0 + 0.12 * k, charge=k,
                           expression="fury" if k > 0.5 else "menace", cloak_back=-0.3 * k)
        if i <= 9:  # commit: the sweep through, edges severed
            k = (i - 5) / 4.0
            # It throws its whole body into the sweep, hood down.
            return replace(base, lean=-10.0 + 40.0 * k, hood_tilt=-10.0 + 22.0 * k, scythe=-70.0 + 210.0 * k, near_arm=(145.0 - 122.0 * k, 20.0 + 6.0 * k),
                           far_arm=(-60.0 + 40.0 * k, 60.0), centre=(176.0 + 10.0 * k, 200.0), cloak_back=1.0, eye_glow=1.0,
                           cut_slash=0.2 + 0.8 * k, graph_cut=k, expression="fury")
        k = (i - 10) / 5.0  # recovery: the blade low, open
        # Overextended, sagging, the light low: the window to punish it.
        return replace(base, lean=30.0 - 22.0 * k, hood_tilt=14.0 - 14.0 * k, scythe=140.0 - 130.0 * k, near_arm=(23.0 + 17.0 * k, 26.0 + 34.0 * k),
                       centre=(186.0 - 10.0 * k, 206.0 - 6.0 * k), eye_glow=0.35 + 0.35 * k, graph_cut=1.0 - k,
                       cut_slash=1.0 if i == 10 else -1.0, expression="calm", graph_spread=0.92 + 0.08 * k)
    if animation == "ortho_slash":
        if i <= 5:  # telegraph: it picks its axis, projects to its mark
            k = i / 5.0
            # It levels its gaze down the projection, choosing its axis.
            return replace(base, scythe=10.0 + 70.0 * k, near_arm=(40.0 + 50.0 * k, 50.0), far_arm=(-10.0 + 90.0 * k, 10.0),
                           projection=k, focus=k, charge=k, eye_glow=0.7 + 0.3 * k, hood_tilt=6.0 * k, expression="menace")
        if i <= 10:  # commit: the level sweep, then the cut square to it
            k = (i - 6) / 4.0
            sweep = min(1.0, k * 2.0)
            cut = max(0.0, k * 2.0 - 1.0)
            return replace(base, lean=12.0 + 10 * cut, scythe=80.0 + 100.0 * cut, near_arm=(90.0 + 30.0 * cut, 30.0), eye_glow=1.0,
                           ortho_sweep=sweep, ortho_cut=cut if k > 0.5 else -1.0, focus=1.0, charge=1.0, cloak_back=0.8, expression="fury")
        k = (i - 11) / 4.0
        return replace(base, lean=22.0 - 14 * k, hood_tilt=10.0 * (1 - k), scythe=170.0 - 160.0 * k, near_arm=(60.0 - 20 * k, 50.0), eye_glow=0.4 + 0.3 * k,
                       ortho_sweep=1.0 if i == 11 else -1.0, ortho_cut=1.0 if i == 11 else -1.0, expression="calm")
    if animation == "vanish":
        k = math.sin(u * math.pi)  # out to its constellation and back
        return replace(base, fade=1.0 - k, graph_spread=1.0 + 0.6 * k, eye_glow=1.0)
    if animation == "hurt":
        k = 1.0 - u
        return replace(base, lean=-16.0 * k + 8, hood_tilt=-18.0 * k, centre=(170.0 - 6 * k, 200.0), eye_glow=1.0, graph_cut=0.5 * k,
                       expression="pain", far_arm=(-40.0 * k, 50.0))
    if animation == "death":
        k = u
        return replace(base, fade=1.0 - min(1.0, k * 1.4), graph_spread=1.0 + 0.6 * k, graph_cut=min(1.0, k * 2.0),
                       eye_glow=1.0 - k, lean=8.0 + 20 * k, hood_tilt=-20.0 * min(1.0, k * 3), centre=(176.0, 200.0 + 10 * k),
                       expression="pain" if k < 0.3 else "calm", far_arm=(-60.0, 40.0))
    if animation == "turn":
        # From facing right, round through facing us, to facing left (the
        # last half drawn facing right and mirrored by _render_frame).
        v = math.cos(u * math.pi)
        return replace(base, view=abs(v), lean=8.0 * abs(v), scythe=10.0 * abs(v), near_arm=(27.0 * abs(v) + 10.0 * (1 - abs(v)), 63.0),
                       cloak_back=0.3 * (1 - abs(v)))
    if animation == "enrage":
        # The phase change: it rears, both arms flung wide, its wings blazing
        # open, its eyes blazing.
        k = math.sin(min(1.0, u * 1.6) * math.pi * 0.5)
        shake = 2.0 * math.sin(i * 2.7) * k
        return replace(base, lean=8.0 - 22.0 * k, hood_tilt=-16.0 * k, centre=(176.0 + shake, 200.0 - 8.0 * k),
                       near_arm=(40.0 + 110.0 * k, 60.0 - 50.0 * k), far_arm=(-10.0 - 130.0 * k, 30.0 - 20.0 * k), scythe=10.0 - 20.0 * k,
                       graph_spread=1.0 + 0.3 * k, eye_glow=1.0, expression="fury", cloak_back=-0.4 * k)
    if animation == "null_space":
        # 0-5: spread the graph into two components. 6-9: separate them.
        # 10-11: release; the conductor then uses the common exposed row.
        if i <= 5:
            k = i / 5
            return replace(base, lean=8-14*k, hood_tilt=-8*k,
                           near_arm=(40+80*k,60-45*k), far_arm=(-10-100*k,30-20*k),
                           scythe=10-30*k, null_split=k, charge=k,
                           graph_spread=1.0+.08*k, eye_glow=.7+.3*k,
                           cloak_back=-.25*k, expression="menace")
        if i <= 9:
            k=(i-6)/3
            return replace(base, lean=-6-8*k, hood_tilt=-12, near_arm=(120+15*k,15),
                           far_arm=(-110-15*k,10), scythe=-20+8*k,
                           null_split=1.0, null_fire=.3+.7*k, charge=1.0,
                           graph_spread=1.08, eye_glow=1.0, expression="fury")
        return replace(base, lean=22, hood_tilt=12, scythe=108, near_arm=(55,32),
                       far_arm=(-20,20), null_split=.7, graph_cut=.65,
                       eye_glow=.56, exposed=0.0, expression="menace")
    if animation == "exposed":
        # Frames 0-12: only when the actual defensive basis is incomplete.
        # Frames 13-15: only after all three bodies are confirmed alive.
        k = min(1.0, max(0.0, (i-12)/3))
        e = 1.0-k
        slump = (20 + 2*math.sin(i*.6))*e
        return replace(base, lean=8+slump, hood_tilt=14*e, scythe=10+55*e,
                       near_arm=(40+18*e,60-25*e), far_arm=(-10-22*e,30-6*e),
                       centre=(176.0,200.0+5*e), exposed=1.0 if i<=12 else 0.0, graph_cut=.85 if i<=12 else 0.0,
                       graph_spread=1-.08*e, eye_glow=.7-.37*e,
                       cloak_back=.4*e, expression="pain" if e>.6 else "calm")
    if animation == "edge_volley":
        # It points at you and its wing fires: telegraph (0-4), the volley
        # (5-8), recovery (9-11).
        if i <= 4:
            k = i / 4.0
            return replace(base, far_arm=(-10.0 + 110.0 * k, 10.0 - 10.0 * k), lean=8.0 - 6.0 * k, eye_glow=0.7 + 0.3 * k,
                           graph_spread=1.0 + 0.08 * k, focus=k, charge=k, expression="menace")
        if i <= 8:
            k = (i - 5) / 3.0
            return replace(base, far_arm=(100.0, 0.0), lean=4.0, eye_glow=1.0, volley=0.25 + 0.75 * k, focus=1.0, charge=1.0, expression="fury")
        k = (i - 9) / 2.0
        return replace(base, far_arm=(100.0 - 110.0 * k, 30.0 * k), lean=4.0 + 4.0 * k, eye_glow=0.5 + 0.2 * k, expression="calm")
    raise ValueError(f"{TARGET_NAME}: no row {animation!r}")


def _choreography(animation: str, i: int, n: int) -> Pose:
    p=_base_pose(animation,i,n)
    if animation in ("attack_side", "ortho_slash", "edge_volley"):
        edge=min(1.,i/2,(n-1-i)/2)
        p=replace(p,near_arm=_mix(Pose().near_arm,p.near_arm,edge),far_arm=_mix(Pose().far_arm,p.far_arm,edge))
    u=i/max(1,n-1)
    if animation=="idle":
        w=math.sin(i/max(1,n)*math.tau)
        return replace(p,stretch=.23*w,flare=.12+.12*w,graph_rot=5*w,hood_tilt=-2.5*w)
    if animation=="walk":
        w=math.sin(i/max(1,n)*math.tau)
        return replace(p,stretch=.35+.18*w,flare=.38,near_arm=(48+4*w,52),scythe=25.)
    if animation=="attack_side":
        if i<=5:
            k=smoothstep(i/5)
            return replace(p,formation="sweep",stretch=.65*k,flare=.2*k,centre=(176-8*k,p.centre[1]+4*k),graph_rot=-9*k,cloak_back=-.45*k)
        if i<=9:
            k=(i-5)/4
            return replace(p,formation="sweep",stretch=.7-1.2*k,flare=.9,centre=(168+19*k,196+7*k),graph_rot=-9+19*k,cloak_back=1.15)
        return replace(p,stretch=-.5*(1-(i-10)/5),flare=.55*(1-(i-10)/5),cloak_back=.7*(1-(i-10)/5))
    if animation=="ortho_slash":
        f=max(p.focus, max(0.,1-(i-10)/5) if i>10 else 0.)
        p=replace(p,far_arm=_mix(Pose().far_arm,(-92.,-15.),f))
        return replace(p,formation="projection",stretch=.35*p.focus-.45*max(0,p.ortho_cut),flare=.38*p.focus,graph_rot=0,cloak_back=.45*p.focus)
    if animation=="edge_volley":
        f=p.focus if i<=8 else max(0.,1-(i-8)/3)
        p=replace(p,far_arm=_mix(Pose().far_arm,(-70.,-24.),f))
        pulse=0. if p.volley<0 else math.sin(p.volley*math.pi*3)**2
        return replace(p,formation="volley",stretch=.3*p.focus+.35*pulse,flare=.3*p.focus+.3*pulse,cloak_back=.25+.2*pulse)
    if animation=="null_space":
        return replace(p,stretch=.85*p.null_split-.6*p.exposed,flare=.65*p.null_split,cloak_back=-.3*p.null_split,graph_rot=0)
    if animation=="exposed":
        slump=max(0,1-max(0,(i-12)/3))
        return replace(p,stretch=-.9*slump,flare=.2*slump,hood_tilt=18*slump,cloak_back=.32*slump,centre=(176-4*slump,200+4*slump),near_arm=_mix(Pose().near_arm,(30.,35.),slump))
    if animation=="vanish":
        # Frames 3 and 4 are completely disembodied, allowing a relocation at their seam.
        k=smoothstep(min(1.,min(i,n-1-i)/3))
        return replace(p,fade=1-k,dissolve=k,graph_spread=1+.28*k,flare=k,stretch=.75*k)
    if animation=="death":
        return replace(p,dissolve=smoothstep(min(1,u*1.28)),flare=.75*u,stretch=-.8*u,graph_spread=1+.3*u)
    if animation=="enrage":
        k=smoothstep(min(1,u*1.6))
        return replace(p,flare=k,stretch=.9*k,graph_spread=1+.18*k,cloak_back=-.2*k,graph_rot=8*math.sin(u*math.tau)*k)
    return p


def _heartbeat(t: float) -> float:
    """A heart's swell over one beat, ``t`` in [0, 1): lub, then a weaker
    dub, then rest."""
    lub = math.exp(-((t - .10) / .055) ** 2)
    dub = .72 * math.exp(-((t - .30) / .06) ** 2)
    return min(1.0, lub + dub)


def _pose_for(animation: str, i: int, n: int) -> Pose:
    if animation == "exposed_beat":
        # The held exposed pose (its frame 12), the heart beating in it.
        return replace(_pose_for("exposed", 12, 16), beat=_heartbeat(i / n))
    p=_choreography(animation,i,n)
    if i in _SWEEP_FRAMES.get(animation, ()):
        # Subframe samples of the authored trajectory. Interpolate joints and
        # weapon angle together, rather than connecting unrelated blade sprites.
        prev=_choreography(animation,max(0,i-1),n)
        def sample(t):
            return replace(p,centre=_mix(prev.centre,p.centre,t),lean=prev.lean+(p.lean-prev.lean)*t,
                           near_arm=_mix(prev.near_arm,p.near_arm,t),scythe=prev.scythe+(p.scythe-prev.scythe)*t,
                           stretch=prev.stretch+(p.stretch-prev.stretch)*t,exposed=prev.exposed+(p.exposed-prev.exposed)*t)
        p=replace(p,blade_history=tuple(sample(t) for t in (0.,.25,.50,.75)))
    return p


def _render_frame(animation: str, frame_index: int, nframes: int) -> Image.Image:
    img = draw_reaper(_pose_for(animation, frame_index, nframes))
    if animation == "turn" and frame_index / max(1, nframes - 1) > 0.5:
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if animation == "death":
        fade = 1.0 - max(0.0, (frame_index / max(1, nframes - 1) - 0.7) / 0.3)
        img.putalpha(img.getchannel("A").point(lambda v: int(v * fade)))
    return resize_transparent_sprite(img, FRAME_SIZE)


ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Gram Reaper"},
    "body": {
        "body_plan": "Humanoid",
        "body_kind": "Entity",
        "mass_class": "Heavy",
        "traits": ["spectral", "boss", "reaper", "math", "floating"],
        "locomotion_hint": "Float",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "boss", "hylberts_hotel"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}


def _attack_hitboxes():
    frames = []
    for i in range(16):
        p = _pose_for("attack_side", i, 16)
        if not p.blade_history:
            frames.append({})
            continue
        leading_paint = [*_blade_outer(p)[::4], *_blade_edge(p)[::4]]
        leading_trail = _blade_edge(p.blade_history[-1])[::8]
        frames.append({"poly": convex_hull(leading_paint + leading_trail)})
    return {"attack_side": {"frames": frames}}


def core_point(animation: str, i: int, n: int) -> Point:
    """Where frame ``i`` of ``animation`` draws the gold core's centre, in
    frame pixels: the point ``draw_core`` paints about, through the same
    flip ``_render_frame`` applies."""
    x, y = _body_space(_pose_for(animation, i, n), 0, 38)
    if animation == "turn" and i / max(1, n - 1) > 0.5:
        x = FRAME_SIZE[0] - x
    return (round(x, 3), round(y, 3))


def _body_points():
    """The core of every frame of every row. The fight measures his basis
    from it, and draws his heart there."""
    return {name: {"core": [core_point(name, i, n) for i in range(n)]} for name, n, _duration in ROWS}


def render(out_dir: str | Path, **opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_render_frame,
        out_dir=out_dir,
        frame_size=opts.get("frame_size", FRAME_SIZE),
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        animation_key_map={name: name for name, _frames, _duration in ROWS},
        attack_hitboxes=_attack_hitboxes(),
        body_points=_body_points(),
    )
    return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")]


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
