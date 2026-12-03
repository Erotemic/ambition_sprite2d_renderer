#!/usr/bin/env python3
"""Draw the Imperfect Cellular Automaton's two SVGs (see README.md).

    python imperfect_cellular_automaton_art.py            # writes both SVGs
    python imperfect_cellular_automaton_art.py OUT_DIR    # writes them there

THE DESIGN ELEMENTS (a rework must keep these, or say why not):

* She is a parody of Imperfect Cell: hunched, a crown of two prongs open in a
  V, a tail in segments with a sting carried over the head, claws, and feet
  with two toes and a spur. The reference is overt and it is not a copy: she
  has no beak, no beetle wings and no ribbed cheeks.
* She is two halves. One half keeps the rule: green, a clean lattice of lime
  cells. The other half is a fault that grows: purple, pink cells that are
  out of line, a prong whose tip is out of place. The halves are her left
  and her right, so the two views differ. ``CLEAN_NEAR`` is the view with
  the green half toward the camera, and ``FAULT_NEAR`` is the other side.
* Her chest is a cream plate with the grid of an automaton on it. The grid
  runs: the game shows a new state each frame (the ``grid_<n>`` parts), and
  the rule fails on the fault side.
* Her face is a black visor with two eyes that do not match (a lime bar on
  the clean side, pink and violet cells on the fault side) and a grin with
  teeth of cells. The visor expressions and hand variants are selected by
  the existing PCA move channels.
* Her wings are two panes of the grid. A glider is in the clean pane. The
  fault pane has cells missing.
* Flat cel-colored shell plates, with curved silhouettes and a single ink
  line. The grid and fault fragments retain their geometric edges.

Both SVGs are drawn facing right, as every rig is. The game draws the
``FAULT_NEAR`` view as its mirror image, when she faces left.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import svgkit as K

Point = Tuple[float, float]

OUT = Path(__file__).resolve().parents[2] / "ambition_sprite2d_renderer" / "data" / "characters" / "imperfect_cellular_automaton"
#: The design is drawn about its own origin and moved by this onto the page.
OFFSET = (40.0, 70.0)
SIZE = (600, 690)
#: Where she stands on the page: the rig's root (``build_imperfect_cellular_automaton_rig.py``).
#: It is ahead of her hips, because she leans.
CENTER_X, GROUND_Y = 266.0 + OFFSET[0], 520.0 + OFFSET[1]

INK = "#0b1517"
GREEN, GREEN_D, LIME = "#299b70", "#175343", "#c1f35b"
GREEN_L = "#65c590"
PURPLE, PURPLE_D, PINK, VIOLET = "#8854bd", "#482c69", "#fa71bf", "#b478f0"
PURPLE_L = "#b78be1"
CREAM, TAN, BLACK, CYAN = "#efe8cf", "#c9c1a6", "#17262a", "#4fd0e6"

CLEAN = dict(main=GREEN, deep=GREEN_D, light=GREEN_L, cell=LIME, fault=False)
FAULT = dict(main=PURPLE, deep=PURPLE_D, light=PURPLE_L, cell=PINK, fault=True)

#: The two views: ``(near half, far half)``.
CLEAN_NEAR = ("clean", CLEAN, FAULT)
FAULT_NEAR = ("fault", FAULT, CLEAN)

LEAN = 14.0
HEAD_TILT = 6.0
HEAD_SCALE = 1.49
PELVIS: Point = (238.0, 352.0)
CHEST: Point = (263.6, 249.1)
HEAD_CENTRE: Point = (323.0, 158.0)
TAIL: List[Point] = [(206, 346), (158, 366), (104, 340), (72, 278), (74, 206), (102, 144), (150, 100), (206, 84)]
TAIL_W = [25, 23, 20, 17, 14, 12, 10, 8]
WING_ANGLE = {"near": 182.0, "far": 222.0}
GRID_COLS, GRID_ROWS, GRID_STATES = 5, 7, 8


def rot(p: Point, deg: float) -> Point:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def place(pts: Sequence[Point], at: Point, deg: float = 0.0, scale: float = 1.0) -> List[Point]:
    return [(at[0] + rot((x * scale, y * scale), deg)[0], at[1] + rot((x * scale, y * scale), deg)[1]) for x, y in pts]


def body(p: Point) -> Point:
    """A point of the torso, given in the frame of the chest."""
    return place([p], CHEST, LEAN)[0]


def head(pts: Sequence[Point]) -> List[Point]:
    return place(pts, HEAD_CENTRE, HEAD_TILT, HEAD_SCALE)


def angle(a: Point, b: Point) -> float:
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def poly(pts: Sequence[Point], fill: str, sw: float = 2.2) -> str:
    d = " ".join(K.pt(K.P(x, y)) for x, y in pts)
    stroke = f' stroke="{INK}" stroke-width="{K.f(sw)}" stroke-linejoin="round"' if sw else ""
    return f'<polygon points="{d}" fill="{fill}"{stroke} />'


def cell(at: Point, size: float, deg: float, fill: str, sw: float = 0.9) -> str:
    h = size / 2
    return poly(place([(-h, -h), (h, -h), (h, h), (-h, h)], at, deg), fill, sw)


def curved(pts, fill: str, sw: float = 2.2) -> str:
    """Organic contours within the shared flat SVG authoring vocabulary."""
    return K.path(K.smooth(pts, tension=.75), fill, INK if sw else None, sw)


def limb(a: Point, b: Point, wa: float, wb: float, fill: str, cap: float = 0.45) -> str:
    """Tapered, overlapping shell plate around an existing rig bone."""
    deg = angle(a, b)
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return curved(place([(0, wa*.82), (d*.30, wa), (d*.72, wb*1.12),
                         (d, wb*.83), (d+wb*cap, 0), (d, -wb*.83),
                         (d*.48, -max(wa*.88, wb)), (0, -wa*.82), (-wa*cap, 0)], a, deg), fill)


def shell(a, b, wa, wb, side, *, cap=.48):
    """A continuous cel-colored plate, with a narrow edge and a colored return.

    The dark flexible inner cuff remains covered by the plate at rest, but
    shows through at the joint on large bends. The pigment shapes stay on
    the plate; no lighting or view-dependent bevels are simulated.
    """
    d = math.dist(a, b)
    deg = angle(a, b)
    return [limb(a,b,wa,wb,side['main'],cap),
            curved(place([(d*.07,wa*.48),(d*.30,wa*.84),
                          (d*.72,wb*.91),(d*.94,wb*.59),
                          (d*.83,wb*.22),(d*.42,wa*.39)],a,deg),side['deep'],0),
            curved(place([(d*.06,-wa*.40),(d*.24,-wa*.72),
                          (d*.63,-wb*.80),(d*.83,-wb*.51),
                          (d*.48,-wb*.43),(d*.19,-wa*.32)],a,deg),side['light'],0)]


def joint_cap(at: Point, deg: float, radius: float, side: dict) -> List[str]:
    """Recessed mechanical joint, with a square cellular inset."""
    x,y=at
    return [K.ellipse(x,y,radius,radius*.88,BLACK,INK,1.8,rot=deg),
            K.ellipse(x,y,radius*.72,radius*.62,side['deep'],INK,1.2,rot=deg),
            cell(at,radius*.83,deg+(12 if side['fault'] else 0),side['cell'],1.0)]


def cells(a: Point, b: Point, layout: Sequence[Tuple[float, float]], size: float, side: dict, on: str) -> List[str]:
    """Cells along the bone a->b, ``(part of the way, across)`` each. On the
    clean half they are in line; on the fault half each is a little turned and
    one in three is the fault's pink."""
    deg = angle(a, b)
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    out = []
    for i, (t, across) in enumerate(layout):
        turn = (11.0 * math.sin(2.1 * i + 1.3)) if side["fault"] else 0.0
        fill = side[on]
        if side["fault"] and i % 3 == 1:
            fill = PINK if fill != PINK else VIOLET
        out.append(cell(place([(d * t, across)], a, deg)[0], size, deg + turn, fill))
    return out


# ---- the parts ----------------------------------------------------------------------


def draw_tail() -> None:
    """Overlapping tapered scutes, not a necklace of isolated capsules."""
    for i, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
        side = CLEAN if i < 3 else FAULT
        wa, wb = TAIL_W[i], TAIL_W[i+1]
        deg = angle(a,b)
        d = math.dist(a,b)
        # The underlay is part of this bone and bridges the next pivot.
        items = [limb(a,b,wa*.91,wb*.94,BLACK,cap=.76)]
        outline=[(-wa*.48,0),(-wa*.20,-wa*.83),(d*.18,-wa),
                 (d*.68,-wb*1.11),(d*.99,-wb*.79),(d+wb*.23,0),
                 (d*.96,wb*.75),(d*.62,wb),(d*.16,wa*.84),(-wa*.22,wa*.69)]
        items.append(curved(place(outline,a,deg),side['main']))
        items.append(curved(place([(d*.06,-wa*.70),(d*.32,-wa*.81),
                                    (d*.76,-wb*.88),(d*.89,-wb*.58),
                                    (d*.44,-wa*.39),(d*.12,-wa*.37)],a,deg),side['light'],0))
        items.append(curved(place([(d*.13,wa*.51),(d*.44,wa*.65),(d*.82,wb*.80),
                                    (d*.96,wb*.49),(d*.84,0),(d*.57,wb*.27)],a,deg),side['deep'],0))
        # Group the cellular inlays into a short broken lattice instead of
        # sprinkling the same dots on every piece of armor.
        marks=[(.37,-wa*.18),(.53,-wa*.18),(.53,wa*.17)]
        items += cells(a,b,marks,min(6.5,wa*.33),side,'deep')
        if i>=3:
            items += cells(a,b,[(.70,-wa*.10)],min(5.0,wa*.38),side,'cell')
        if i==len(TAIL)-2:
            items.append(curved(place([(-9,-9),(6,-12),(22,-9),(30,0),(20,8),(-9,8)],b,deg),PURPLE_D))
            # A sharper hooked sting with a dark base and a luminous tip.
            items.append(curved(place([(15,-8),(35,-12),(62,-8),(82,7),
                                       (57,3),(39,9),(23,11),(14,4)],b,deg),PINK))
            items.append(curved(place([(22,-6),(40,-8),(64,-2),(46,-1),(28,3)],b,deg),"#ffc2e8",0))
            items.append(poly(place([(17,5),(37,7),(49,2),(30,3)],b,deg),PURPLE,0))
        n = i+1
        K.part(f'tail-{n}', f'Tail {n}', f'tail_{n}',f'tail_{n}',2+.1*n,items)


def wing_root() -> Point:
    return body((-40, -34))


def draw_wing(which: str, side: dict) -> None:
    """A cellular fin: the lattice is the material, with a stepped outline.

    The clean glider is intact; only the faulty fin has missing and displaced
    cells. Both are attached to the original wing bone.
    """
    deg = WING_ANGLE[which]
    cs = 19.
    rows = [(-1,0,1),(-2,-1,0,1,2),(-2,-1,0,1,2),(-2,-1,0,1),(-1,0,1),(-1,0), (0,)]
    live = {(2,-2),(3,-1),(1,0),(2,0),(3,0)}
    gone = {(3,-2),(5,-1),(2,2),(4,1)} if side['fault'] else set()
    if side['fault']:
        live = {(1,-1),(2,0),(3,1),(5,0),(6,0)}
    root=wing_root()
    items=[limb(root,place([(37,0)],root,deg)[0],12,15,side['main'])]
    for col, offsets in enumerate(rows):
        for row in offsets:
            if (col,row) in gone: continue
            at=place([(23+col*cs,row*cs)],root,deg)[0]
            jit=(4.0*math.sin(col*2.3+row)) if side['fault'] else 0.
            at=(at[0]+jit*.6,at[1]+jit*.5)
            fill=side['cell'] if (col,row) in live else side['main'] if row==min(offsets) else side['deep']
            items.append(cell(at,cs-1.,deg+jit*1.9,fill,1.6))
            if (col,row) in live:
                items.append(cell(at,cs*.48,deg+jit*1.9,side['light'] if side['fault'] else CYAN,0))
            elif row==min(offsets):
                # A slim lighter edge on the exposed outer row of the pane.
                items.append(poly(place([(-cs*.37,-cs*.36),(cs*.37,-cs*.36),
                                         (cs*.37,-cs*.20),(-cs*.37,-cs*.20)],
                                        at,deg+jit*1.9),side['light'],0))
    K.part(f'wing-{which}', f'Wing - {which}', f'wing_{which}',f'wing_{which}',4 if which=='far' else 5,items)


LEGS: Dict[str, Tuple[Point, Point, Point, Point]] = {
    "near": ((226, 358), (270, 430), (232, 500), (294, 520)),
    "far": ((254, 356), (312, 420), (288, 500), (346, 516)),
}
ARMS: Dict[str, Tuple[Point, Point, Point]] = {
    "near": ((224, 202), (204, 290), (236, 356)),
    "far": ((317, 225), (332, 306), (372, 362)),
}
HAND_LENGTH = 52.0


def draw_leg(which: str, side: dict, z: float) -> None:
    hip, knee, ankle, toe = LEGS[which]
    upper = shell(hip,knee,32,22,side) + cells(hip,knee,[(.36,-5),(.49,-5),(.49,5),(.68,3)],8.,side,'deep')
    K.part(f'{which}-leg-u', f'Thigh - {which}', f'{which}_leg_u', f'{which}_leg_u', z, upper)
    d = math.dist(knee,ankle)
    deg = angle(knee,ankle)
    lower = [limb(knee,ankle,20,15,BLACK,cap=.60)] + shell(knee,ankle,24,17,side)
    lower += [curved(place([(d*.14,-17),(d*.38,-20),(d*.90,-12),(d*.99,0),(d*.7,3),(d*.24,4)],knee,deg),side['deep'],0)]
    lower += cells(knee,ankle,[(.35,-7),(.62,-5),(.78,6)],7,side,'cell')
    lower += joint_cap(knee,deg,15,side)
    K.part(f'{which}-leg-l', f'Shin - {which}', f'{which}_leg_l', f'{which}_leg_l',z+1,lower)
    fdeg=angle(ankle,toe); fl=math.dist(ankle,toe)
    # Retain the existing sole and toe reach; add a broader ankle guard and
    # curved paired claws within that envelope.
    foot=[curved(place([(-13,-16),(fl*.34,-17),(fl*.62,-9),(fl*.64,2),(fl*.4,12),(-12,11),(-30,15),(-15,0)],ankle,fdeg),BLACK),
          curved(place([(-9,-12),(fl*.30,-12),(fl*.49,-4),(fl*.3,4),(-8,5)],ankle,fdeg),side['main']),
          curved(place([(fl*.32,-13),(fl*.69,-11),(fl*1.08,-2),(fl*.71,3),(fl*.49,0)],ankle,fdeg),CREAM),
          curved(place([(fl*.26,1),(fl*.59,2),(fl*1.0,13),(fl*.53,13),(fl*.36,11)],ankle,fdeg),CREAM)]
    K.part(f'{which}-leg-foot',f'Foot - {which}',f'{which}_leg_foot',f'{which}_leg_foot',z+2,foot)


def draw_arm(which: str, side: dict, z: float) -> None:
    sh,el,wr=ARMS[which]
    upper=shell(sh,el,23,18,side)+cells(sh,el,[(.38,-6),(.62,6),(.79,-4)],7.,side,'deep')
    # The shoulder is an elongated carapace that blends into the upper arm,
    # with a slight flare on its upper rim instead of a round bolted-on disc.
    shoulder=(sh[0]+2,sh[1]-6)
    outline=place([(-29,-8),(-19,-23),(3,-31),(22,-25),(32,-8),
                   (29,9),(16,26),(-4,30),(-21,16)],shoulder,LEAN)
    upper.append(curved(outline,side['main']))
    upper.append(curved(place([(-22,-10),(-14,-20),(4,-26),(22,-19),
                               (12,-15),(-7,-13)],shoulder,LEAN),side['light'],0))
    upper.append(curved(place([(-19,12),(-5,23),(12,22),(23,9),
                               (16,10),(3,13)],shoulder,LEAN),side['deep'],0))
    for i,(x,y) in enumerate([(-10,-5),(1,-5),(1,6),(12,6)]):
        turn=13.*math.sin(2.4*i+.6) if side['fault'] else 0.
        upper.append(cell(place([(x,y)],shoulder,LEAN)[0],8.5,LEAN+turn,side['cell'] if i==1 else side['deep']))
    K.part(f'{which}-arm-u',f'Upper arm - {which}',f'{which}_arm_u',f'{which}_arm_u',z,upper)
    lower=shell(el,wr,23,15,side)+cells(el,wr,[(.28,7),(.48,-6),(.65,5),(.85,-4)],7.,side,'deep')
    lower += joint_cap(el,angle(el,wr),13,side)
    K.part(f'{which}-arm-l',f'Forearm - {which}',f'{which}_arm_l',f'{which}_arm_l',z+1,lower)
    for variant in ('open','claw','palm','fist'):
        draw_hand(which,side,z+2,variant)


def editor_visibility(default: bool) -> str:
    if default:
        return ''
    else:
        return ' data-rig-editor-visibility="editor-only" style="display:none"'


def draw_hand(which,side,z,variant):
    # The PCA move table already supplies these four hand states. All
    # variants share the existing wrist bone and grip origin.
    sh,el,wr=ARMS[which]; deg=angle(el,wr)
    def shape(points, color, sw=2.2):
        return curved(place(points,wr,deg),color,sw)
    items=[shape([(-8,-15),(10,-15),(10,15),(-8,15)],BLACK),
           shape([(4,-13),(21,-15),(29,-7),(29,9),(19,15),(4,12)],CREAM)]
    if variant=='fist':
        items += [shape([(15,-16),(32,-17),(42,-8),(44,5),(37,16),(20,17),(13,8)],CREAM),
                  shape([(13,10),(22,3),(34,4),(35,11),(24,16)],TAN)]
        for off in (-9,0,8):
            items.append(K.line(place([(32,off),(41,off+1)],wr,deg),INK,1.8))
    else:
        specs={'open':[(-12,-16,24),(0,0,28),(12,17,24)],
               'claw':[(-12,-31,26),(0,-4,30),(12,26,26)],
               'palm':[(-10,-4,25),(0,0,28),(10,4,25)]}[variant]
        for off,turn,ln in specs:
            base=place([(23,off)],wr,deg)[0]
            bend=8 if variant=='claw' else 3
            items.append(curved(place([(0,-5),(ln*.53,-5),(ln*.84,-3),(ln,bend),(ln*.53,6),(0,5)],base,deg+turn),CREAM))
            items.append(poly(place([(ln*.64,-2),(ln,bend),(ln*.64,4)],base,deg+turn),side['cell'],.9))
        items.append(shape([(6,10),(12,22),(22,25),(24,19),(15,11)],CREAM))
    items.append(cell(place([(16,-2)],wr,deg)[0],8,deg,side['cell'],1.))
    name=f'{which}_arm_hand' if variant=='open' else f'{which}_hand_{variant}'
    K.part(f'{which}-hand-{variant}',f'Hand - {which} - {variant}',name,f'{which}_arm_hand',z,items,
           extra=f' data-rig-opacity="{which}_hand.{variant}"'+editor_visibility(variant=='open'))


def grid_at(cx: int, cy: int, fault: bool) -> Tuple[Point, float]:
    """Where a cell of the chest grid is, and how it is turned. A cell of the
    fault half is out of line."""
    jit = (2.7 * math.sin(cx * 1.9 + cy * 2.7)) if fault else 0.0
    return body((-14 + cx * 10.5 + jit * 0.45, -26 + cy * 11.5 + jit * 0.55)), LEAN + jit * 3


def fault_column(cx: int, near: dict) -> bool:
    """The fault half of the grid is the two columns on the fault's side."""
    return cx <= 1 if near["fault"] else cx >= 3


def draw_torso(near: dict, far: dict) -> None:
    K.part('pelvis','Pelvis','pelvis','pelvis',20,[
        curved(place([(-36,-17),(31,-18),(41,1),(31,22),(9,30),(-23,27),(-41,8)],PELVIS,LEAN*.4),BLACK),
        curved(place([(-30,-13),(-8,-14),(0,8),(-20,22),(-36,8)],PELVIS,LEAN*.4),near['deep']),
        curved(place([(0,-14),(30,-15),(35,5),(19,20),(5,14)],PELVIS,LEAN*.4),far['deep'])])
    def plate(pts,fill,sw=2.2):
        return curved([body(p) for p in pts],fill,sw)
    items=[plate([(-39,-5),(34,-12),(40,29),(33,69),(24,101),(-23,102),(-37,70),(-43,29)],BLACK),
           plate([(-68,-35),(-44,-59),(-12,-66),(16,-59),(17,-20),(9,16),(-26,27),(-53,16),(-70,-5)],near['main']),
           plate([(13,-61),(45,-58),(65,-37),(64,-4),(47,19),(20,25),(11,10)],far['main']),
           plate([(-60,-36),(-42,-53),(-18,-56),(-3,-49),(-29,-42),(-53,-26)],near['light'],0),
           plate([(28,-53),(48,-47),(56,-32),(42,-38),(26,-39)],far['light'],0)]
    for i,(x,y) in enumerate([(-51,-28),(-32,-41),(-42,-9),(-56,0),(-36,10)]):
        items.append(cell(body((x,y)),9,LEAN+(12*math.sin(i*1.7) if near['fault'] else 0),near['deep'] if i%3!=2 else near['cell']))
    # The neck is an overlapping armored collar, not a disconnected rod.
    items.append(limb(body((14,-48)),(HEAD_CENTRE[0]-14,HEAD_CENTRE[1]+14),20,19,BLACK,cap=.55))
    items.append(plate([(-22,-43),(38,-43),(47,-20),(44,19),(34,61),(26,92),(4,98),(-18,92),(-30,62),(-32,1)],CREAM))
    items.append(plate([(-23,-35),(37,-35),(41,-15),(34,46),(26,66),(-18,66),(-25,39),(-27,-11)],TAN))
    items.append(plate([(-20,-33),(38,-33),(41,-9),(34,58),(-19,58),(-25,30),(-25,-11)],BLACK))
    for cy in range(GRID_ROWS):
        for cx in range(GRID_COLS):
            at,deg=grid_at(cx,cy,fault_column(cx,near))
            items.append(cell(at,9.5,deg,near['deep'] if cx<2 else far['deep'],.5))
    # Layered ventral plates flow into the narrow waist; the line work is
    # an actual shell feature rather than a series of disconnected rectangles.
    items.append(plate([(-19,62),(31,59),(27,80),(18,94),(1,98),(-16,90),(-22,75)],CREAM,0))
    items.append(plate([(-20,63),(-11,66),(-9,86),(0,96),(-15,90),(-22,75)],TAN,0))
    for y, w in ((67,20),(78,16),(88,12)):
        items.append(K.line([body((-w*.66,y)),body((4,y+4)),body((w+3,y-1))],TAN,2.4))
    items.append(K.line([body((-21,-32)),body((-7,-36)),body((28,-36))],"#fff7df",2.1))

    K.part('torso','Torso','torso','torso',22,items)


def grid_states() -> List[List[List[int]]]:
    """The states the chest grid shows, in turn: Conway's rule on a board
    that wraps, and at each step one cell that does not obey it."""
    board = [[0] * GRID_COLS for _ in range(GRID_ROWS)]
    for cx, cy in [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2), (3, 4), (4, 4), (3, 5), (0, 5), (4, 6)]:
        board[cy][cx] = 1
    states = []
    for step in range(GRID_STATES):
        states.append([row[:] for row in board])
        nxt = [[0] * GRID_COLS for _ in range(GRID_ROWS)]
        for cy in range(GRID_ROWS):
            for cx in range(GRID_COLS):
                n = sum(board[(cy + dy) % GRID_ROWS][(cx + dx) % GRID_COLS]
                        for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx, dy) != (0, 0))
                nxt[cy][cx] = 1 if n == 3 or (board[cy][cx] and n == 2) else 0
        # the fault: one cell of the fault half is flipped
        fx, fy = 3 + step % 2, (step * 3 + 1) % GRID_ROWS
        nxt[fy][fx] ^= 1
        if sum(map(sum, nxt)) < 6:  # the board must not die: seed it again
            for cx, cy in [(1, 1), (2, 2), (0, 3), (1, 3), (2, 3)]:
                nxt[cy][cx] = 1
        board = nxt
    return states


def draw_grid(near: dict) -> None:
    """The live cells of each state, as its own part: the rig shows one."""
    for n, board in enumerate(grid_states()):
        items = []
        for cy in range(GRID_ROWS):
            for cx in range(GRID_COLS):
                # the board is the board of the clean view; the fault view sees it from the other side
                bx = cx if not near["fault"] else GRID_COLS - 1 - cx
                if not board[cy][bx]:
                    continue
                fault = fault_column(cx, near)
                at, deg = grid_at(cx, cy, fault)
                if fault:
                    fill = PINK if (bx + cy) % 2 else PURPLE
                else:
                    fill = CYAN if (bx + 2 * cy) % 5 == 0 else LIME
                items.append(cell(at, 10.0 if fault else 8.5, deg, fill, sw=0.8))
        K.part(f"grid-{n}", f"Grid state {n}", f"grid_{n}", "torso", 23 + 0.01 * n, items,
               extra=f' data-rig-opacity="grid_{n}"'+editor_visibility(n==0))


#: A prong of the crown at the back of the skull and at the front of it:
#: ``(the straight prong, the fault's shaft, the fault's tip, cells that drift off it)``.
PRONGS = {
    'back': ([(-40,-18),(-15,-36),(-26,-63),(-60,-108),(-56,-78),(-48,-49)],
             [(-40,-18),(-15,-36),(-27,-64),(-45,-77),(-57,-68)],
             [(-48,-83),(-39,-89),(-61,-110),(-57,-96)], [(-70,-115,5.),(-60,-85,3.5)]),
    'front': ([(7,-34),(28,-21),(48,-49),(68,-100),(48,-86),(29,-64)],
              [(7,-34),(28,-21),(49,-56),(51,-72),(35,-66)],
              [(44,-78),(55,-74),(68,-100),(51,-94)], [(73,-107,5.),(66,-77,3.5)]),
}


def prong(where,side):
    straight,shaft,tip,drift=PRONGS[where]
    shape=shaft if side['fault'] else straight
    items=[poly(head(shape),side['main'])]
    if where=='back':
        edge=[(-40,-18),(-22,-30),(-35,-52),(-49,-74),(-48,-49),(-44,-29)]
    else:
        edge=[(7,-34),(19,-30),(35,-53),(43,-72),(30,-61),(15,-45)]
    items.append(poly(head(edge),side['deep'],0))
    if where=='back':
        stripe=[(-49,-74),(-53,-90),(-57,-96),(-55,-76),(-40,-50)]
        marks=[(-38,-49),(-47,-64)]
    else:
        stripe=[(25,-40),(46,-71),(58,-87),(51,-65),(38,-48)]
        marks=[(32,-47),(42,-62)]
    # The faulty shaft ends sooner; do not paint the stripe across the gap.
    if not side['fault']:
        items.append(poly(head(stripe),side['light'],0))
    for i,(x,y) in enumerate(marks):
        items.append(cell(head([(x,y)])[0],7.2,HEAD_TILT+(18*i if side['fault'] else 0),side['cell'] if i else side['deep']))
    if side['fault']:
        items.append(poly(head(tip),PINK,1.8))
        items += [cell(head([(x,y)])[0],size,14.,VIOLET if i else PINK) for i,(x,y,size) in enumerate(drift)]
    return items


def draw_head(near,far):
    def face(points, color, sw=2.2):
        return curved(head(points),color,sw)
    items=prong('front',far)
    # A broad skull flowing into the crown, followed by a taper into the
    # cheek and chin. The plates on the two halves meet behind the face.
    items += [face([(-43,1),(-43,-23),(-28,-41),(-8,-47),(18,-45),
                    (38,-32),(44,-10),(40,15),(24,33),(3,31),(-25,20)],near['deep']),
              face([(-40,-4),(-38,-24),(-24,-39),(-5,-40),(2,-15),
                    (-4,7),(-20,20),(-35,12)],near['main']),
              face([(0,-42),(20,-40),(35,-29),(42,-8),(33,14),
                    (13,21),(2,7)],far['main']),
              face([(-37,-23),(-26,-35),(-12,-39),(-6,-34),(-24,-28),(-34,-16)],near['light'],0)]
    items += prong('back',near)
    for i,(x,y) in enumerate([(-32,-15),(-22,-15),(-22,-5),(-12,-5)]):
        items.append(cell(head([(x,y)])[0],7.2,HEAD_TILT+(13.*math.sin(i*1.7) if near['fault'] else 0),near['cell'] if i==1 else near['deep']))
    # Ivory faceplate: strong brow, slim bridge, angular cheek and pointed
    # jaw. Keep the digital eyes and teeth rather than introducing a human face.
    items += [face([(-14,-22),(-2,-29),(22,-28),(36,-23),(44,-10),
                    (44,6),(35,21),(23,34),(12,36),(-1,27),(-13,10)],CREAM),
              face([(-14,-4),(-8,4),(-2,17),(8,30),(12,36),(0,28),(-10,15)],TAN,0),
              face([(-10,-19),(2,-23),(22,-23),(35,-18),(40,-10),
                    (39,-1),(28,5),(12,5),(-2,4),(-11,-4)],BLACK),
              face([(5,29),(17,33),(28,27),(23,34),(12,36)],TAN,0),
              K.line(head([(-9,-24),(5,-27),(24,-25),(35,-20)]),"#fff7df",2.0)]
    # Cheek inlays are part of the skull; the mouth expression below is
    # selected with the visor so they never get out of sync.
    items += [face([(-34,0),(-26,5),(-24,12),(-32,9)],near['deep'],0),
              face([(-15,7),(-10,9),(-5,19),(-9,17)],"#fff7df",0)]
    K.part('head','Head','head','head',30,items)
    for expression in ('open','fierce','smug','wide','laugh'):
        draw_eyes(near,far,expression)


def mouth_art(near,far,expression):
    """The mouth remains a black digital grin with square teeth.

    Use the existing eyes.* selector for the entire expression, so the
    inherited PCA clip can change the grin without adding any rig channels.
    """
    if expression == 'laugh':
        contour=[(-5,10),(7,12),(24,9),(39,5),(37,17),(29,27),
                 (16,31),(4,26),(-5,19)]
        upper=[(1,15,6.4),(9,17,7.1),(17,16,7.1),(25,13,7.),(33,9,6.4)]
        lower=[(10,25,5.6),(18,26,6.),(26,22,5.8)]
    elif expression == 'fierce':
        contour=[(-5,13),(6,12),(23,10),(38,6),(37,14),(29,22),
                 (16,26),(4,23),(-5,18)]
        upper=[(1,16,6.0),(8,17,6.5),(16,16,6.5),(24,13,6.5),(32,10,6.2)]
        lower=[(10,21,4.5),(17,22,4.5),(25,18,4.5)]
    elif expression == 'smug':
        contour=[(-4,15),(7,17),(23,14),(38,6),(37,13),(29,22),
                 (16,26),(4,24),(-4,20)]
        upper=[(2,19,5.6),(10,20,6.),(18,18,6.),(26,15,6.5),(33,10,6.)]
        lower=[(12,23,3.8),(20,22,4.2),(27,19,4.0)]
    elif expression == 'wide':
        contour=[(-3,11),(9,13),(24,11),(37,7),(37,17),(29,26),
                 (17,30),(6,26),(-3,19)]
        upper=[(3,16,6.4),(11,17,7.),(19,16,7.),(27,13,7.),(33,10,6.)]
        lower=[(11,24,5.5),(19,25,5.8),(26,22,5.5)]
    else:
        contour=[(-4,12),(8,14),(24,12),(38,6),(37,15),(30,24),
                 (18,29),(5,25),(-4,18)]
        upper=[(2,17,6.4),(10,19,7.1),(18,18,7.1),(26,15,7.),(33,11,6.4)]
        lower=[(11,24,5.2),(19,24,5.2),(26,21,5.0)]
    items=[curved(head(contour),BLACK,1.3)]
    for i,(x,y,sz) in enumerate(upper+lower):
        side=near if x<19 else far
        turn=(-10 if x>19 else 0) + (8*math.sin(x*.9) if side['fault'] else 0)
        dy=.6*math.sin(x*1.7) if side['fault'] else 0
        items.append(cell(head([(x,y+dy)])[0],sz,HEAD_TILT+turn,side['cell'] if i in (2,6) else CREAM,.45))
    return items


def draw_eyes(near,far,expression):
    items=mouth_art(near,far,expression)
    for idx,side in enumerate((near,far)):
        x=-1 if idx==0 else 21
        w=16 if idx==0 else 12
        if expression=='fierce':
            y=-13; h=7; slope=4 if idx==0 else -3
        elif expression=='smug':
            y=-11; h=5; slope=-2 if idx==0 else 1
        elif expression=='wide':
            y=-17; h=12; slope=0
        elif expression=='laugh':
            y=-9; h=3; slope=0
        else:
            y=-15; h=9; slope=2 if idx==0 else -1
        if side['fault']:
            items.append(poly(head([(x,y),(x+w*.65,y+slope*.5),(x+w*.64,y+h*.58),(x,y+h*.62)]),PINK,0))
            items.append(poly(head([(x+w*.45,y+h*.4),(x+w,y+h*.32+slope),(x+w,y+h+slope),(x+w*.45,y+h)]),VIOLET,0))
        else:
            items.append(poly(head([(x,y),(x+w,y+slope),(x+w,y+h+slope),(x,y+h)]),LIME,0))
            if h>6:
                items.append(poly(head([(x+2,y+1),(x+w*.42,y+1),(x+w*.42,y+3),(x+2,y+3)]),CREAM,0))
    K.part(f'eyes-{expression}',f'Eyes - {expression}',f'eyes_{expression}','head',31,items,
           extra=f' data-rig-opacity="eyes.{expression}"'+editor_visibility(expression=='open'))


def joints() -> Dict[str, Point]:
    J: Dict[str, Point] = {
        "pelvis": PELVIS,
        "torso": (242.0, 330.0),
        "head": (HEAD_CENTRE[0] - 17, HEAD_CENTRE[1] + 18),
        "wing_root": wing_root(),
    }
    for which, (sh, el, wr) in ARMS.items():
        tip = place([(HAND_LENGTH, 0)], wr, angle(el, wr))[0]
        J.update({f"{which}_shoulder": sh, f"{which}_elbow": el, f"{which}_wrist": wr, f"{which}_hand_tip": tip})
    for which, (hip, knee, ankle, toe) in LEGS.items():
        J.update({f"{which}_hip": hip, f"{which}_knee": knee, f"{which}_ankle": ankle, f"{which}_toe": toe})
    for i, p in enumerate(TAIL):
        J[f"tail_{i}"] = p
    for which, deg in WING_ANGLE.items():
        J[f"wing_{which}_tip"] = place([(150, 0)], wing_root(), deg)[0]
    return J


def draw(view) -> str:
    name, near, far = view
    K.configure(dx=OFFSET[0], dy=OFFSET[1], ink=INK, ow=1.1, colors={})
    draw_tail()
    draw_wing("far", far)
    draw_wing("near", near)
    draw_leg("far", far, 6)
    draw_arm("far", far, 9)
    draw_torso(near, far)
    draw_grid(near)
    draw_head(near, far)
    draw_leg("near", near, 40)
    draw_arm("near", near, 60)
    half = "green (clean)" if name == "clean" else "purple (fault)"
    comment = [
        f"  <!-- The Imperfect Cellular Automaton, her {half} half toward the camera, facing right.",
        "       The design elements are listed in scripts/svg_art/imperfect_cellular_automaton_art.py.",
        "       Each part is a layer with a data-rig-part name; the rigs in",
        "       targets/characters/rigged/imperfect_cellular_automaton/ turn the parts about their joints.",
        "       The grid_<n> layers lie on each other: the rig shows one of them in each frame.",
        "       The hidden Rig Joints layer marks every joint the skeleton is built on. -->",
    ]
    label = "ICA - Clean Side" if name == "clean" else "ICA - Fault Side"
    return K.document(size=SIZE, design=f"imperfect-cellular-automaton-{name}-side-v3", layer_id=f"ica-{name}-side",
                      label=label, comment=comment, joints=K.joints_layer(joints()))


FILES = {
    "imperfect_cellular_automaton.svg": CLEAN_NEAR,
    "imperfect_cellular_automaton_fault_side.svg": FAULT_NEAR,
}


def main(argv: List[str]) -> None:
    out = Path(argv[1]) if len(argv) > 1 else OUT
    out.mkdir(parents=True, exist_ok=True)
    for file, view in FILES.items():
        text = draw(view)
        tmp = out / (file + ".tmp")
        tmp.write_text(text)
        tmp.replace(out / file)
        print(out / file)


if __name__ == "__main__":
    main(sys.argv)
