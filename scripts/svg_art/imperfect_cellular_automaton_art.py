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
GREEN, GREEN_D, LIME = "#29956a", "#174b3e", "#c1f35b"
GREEN_L = "#58b681"
PURPLE, PURPLE_D, PINK, VIOLET = "#8652b8", "#462861", "#fa71bf", "#b478f0"
PURPLE_L = "#ae7bd6"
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
TAIL_W = [26, 25, 23, 21, 18, 15, 12, 9]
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
    """Flat rim of pigment, not simulated lighting; both ends retain overlap."""
    d = math.dist(a, b)
    deg = angle(a, b)
    return [limb(a,b,wa,wb,side['main'],cap),
            curved(place([(d*.08,-wa*.48),(d*.32,-wa*.73),
                          (d*.72,-wb*.82),(d*.87,-wb*.46),(d*.53,-wb*.33)],a,deg),side['light'],0)]


def hexagon(at: Point, r: float, fill: str) -> str:
    return poly([(at[0] + r * math.cos(math.radians(k * 60 + 15)), at[1] + r * math.sin(math.radians(k * 60 + 15))) for k in range(6)], fill)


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
    # Overlapping chitin plates, each with a dark joint cuff and a solid
    # cellular band. The existing tail bone lengths and pivots are preserved.
    for i, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
        side = CLEAN if i < 3 else FAULT
        wa, wb = TAIL_W[i], TAIL_W[i+1]
        deg = angle(a,b)
        d = math.dist(a,b)
        items = [limb(a,b,wa*.88,wb*.90,BLACK,cap=.65)]
        items += shell(a,b,wa,wb,side,cap=.48)
        items.append(curved(place([(d*.72,-wb*.86),(d*.83,-wb*.96),(d*.97,-wb*.65),
                                    (d*1.04,0),(d*.97,wb*.65),(d*.80,wb*.87),
                                    (d*.72,wb*.70),(d*.84,0)],a,deg),side['deep'],0))
        items += cells(a,b,[(.24,-wa*.31),(.46,wa*.28),(.64,-wa*.16)],min(7,wa*.38),side,'deep')
        if i >= 3:
            items += cells(a,b,[(.42,0)],min(6,wa*.40),side,'cell')
        if i == len(TAIL)-2:
            items.append(curved(place([(-8,-11),(10,-14),(25,-7),(29,0),(20,11),(-8,10)],b,deg),PURPLE_D))
            items.append(curved(place([(14,-7),(41,-8),(65,-3),(83,8),(51,8),(24,12)],b,deg),PINK))
            items.append(poly(place([(24,-5),(61,1),(41,3)],b,deg),VIOLET,0))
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
                items.append(cell(at,cs*.41,deg+jit*1.9,side['light'] if side['fault'] else CYAN,0))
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
    upper = shell(hip,knee,32,22,side) + cells(hip,knee,[(.24,-9),(.4,9),(.58,-12),(.72,4),(.8,-5)],7.5,side,'deep')
    K.part(f'{which}-leg-u', f'Thigh - {which}', f'{which}_leg_u', f'{which}_leg_u', z, upper)
    d = math.dist(knee,ankle)
    deg = angle(knee,ankle)
    lower = [limb(knee,ankle,20,15,BLACK,cap=.60)] + shell(knee,ankle,24,17,side)
    lower += [curved(place([(d*.14,-17),(d*.38,-20),(d*.90,-12),(d*.99,0),(d*.7,3),(d*.24,4)],knee,deg),side['deep'],0)]
    lower += cells(knee,ankle,[(.35,-7),(.62,-5),(.78,6)],7,side,'cell')
    lower += [hexagon(knee,15,side['deep']),hexagon(knee,9,side['cell'])]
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
    # More substantial shoulder carapace, visible on the far side as well.
    shoulder=(sh[0]+2,sh[1]-6)
    outline=place([(-28,-9),(-15,-26),(7,-29),(27,-16),(31,4),(19,24),(-5,24),(-26,12)],shoulder,LEAN)
    upper.append(curved(outline,side['main']))
    upper.append(curved(place([(-19,-10),(-8,-22),(10,-22),(21,-13),(4,-12),(-9,-5)],shoulder,LEAN),side['light'],0))
    for i,(x,y) in enumerate([(-12,-5),(5,-7),(-4,9),(15,7)]):
        turn=13.*math.sin(2.4*i+.6) if side['fault'] else 0.
        upper.append(cell(place([(x,y)],shoulder,LEAN)[0],9.,LEAN+turn,side['cell'] if i==1 else side['deep']))
    K.part(f'{which}-arm-u',f'Upper arm - {which}',f'{which}_arm_u',f'{which}_arm_u',z,upper)
    lower=shell(el,wr,23,15,side)+cells(el,wr,[(.28,7),(.48,-6),(.65,5),(.85,-4)],7.,side,'deep')
    lower += [hexagon(el,13,side['deep']),hexagon(el,7,side['cell'])]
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
    # Solid dark vent / abdomen motifs below the running display.
    for y in (65,77,87):
        items.append(K.line([body((-10,y)),body((8,y+2)),body((24,y-1))],TAN,2.5))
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
    items += [face([(-43,1),(-42,-21),(-27,-40),(-5,-45),(15,-45),(35,-31),(43,-10),(42,15),(27,31),(4,32),(-23,21)],near['deep']),
              face([(-39,-3),(-36,-25),(-22,-38),(-3,-38),(1,-10),(-5,13),(-25,18)],near['main']),
              face([(2,-42),(20,-40),(36,-29),(41,-7),(30,17),(9,19),(0,-5)],far['main'])]
    items += prong('back',near)
    for i,(x,y) in enumerate([(-32,-18),(-21,-31),(-30,1),(-15,-18)]):
        items.append(cell(head([(x,y)])[0],9.5,HEAD_TILT+(13.*math.sin(i*1.7) if near['fault'] else 0),near['cell'] if i in (1,3) else near['deep']))
    # Cheek and chin armor surround the face; the visor is inset rather
    # than a tiny rectangular box stuck on the skull.
    items += [face([(-14,-22),(7,-28),(34,-24),(43,-11),(45,7),(34,27),(20,36),(0,29),(-13,13)],CREAM),
              face([(-12,7),(-2,13),(4,31),(-7,23)],TAN,0),
              face([(-12,-17),(7,-21),(32,-18),(41,-8),(37,3),(20,3),(0,5),(-11,-2)],BLACK),
              face([(-3,10),(17,10),(37,6),(40,15),(31,26),(16,29),(1,24),(-5,17)],BLACK)]
    for i,(x,y) in enumerate([(3,15),(11,15),(19,14),(27,13),(34,11),(9,23),(17,23),(25,22)]):
        side=near if x<19 else far
        turn=13*math.sin(x*.9) if side['fault'] else 0
        dy=1.3*math.sin(x*1.7) if side['fault'] else 0
        items.append(cell(head([(x,y+dy)])[0],8.8,HEAD_TILT+turn,side['cell'] if i in (2,6) else CREAM,.65))
    K.part('head','Head','head','head',30,items)
    for expression in ('open','fierce','smug','wide','laugh'):
        draw_eyes(near,far,expression)


def draw_eyes(near,far,expression):
    items=[]
    for idx,side in enumerate((near,far)):
        x=0 if idx==0 else 21
        w=16 if idx==0 else 12
        if expression=='fierce':
            y=-12; h=7; slope=4 if idx==0 else -3
        elif expression=='smug':
            y=-11; h=5; slope=-2 if idx==0 else 1
        elif expression=='wide':
            y=-17; h=14; slope=0
        elif expression=='laugh':
            y=-9; h=3; slope=0
        else:
            y=-15; h=10; slope=1 if idx==0 else -1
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
    return K.document(size=SIZE, design=f"imperfect-cellular-automaton-{name}-side-v2", layer_id=f"ica-{name}-side",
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
