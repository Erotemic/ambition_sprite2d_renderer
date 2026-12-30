"""Suitcases that are packed with squares, drawn with the cartoon pen.

The open case stands on its feet with its cover turned to the left. The tray
faces the viewer without perspective, so each square on it is a true square at
its true place: the packing is the point of the prop. The closed case is the
same box. Open and closed are separate still props.

The 17 unit-square configuration is John Bidwell's construction, with the
orientation of the user's reference drawing (y increasing down). Numerical
parameters from https://planex2d.org/docs/examples/square-packing.html
(and its cited Squares in Squares catalogue). These are floating-point
construction data, not an optimality certificate.

Göbel’s five- and ten-square cases and Walter Trump’s eleven-square case
use the same tray and shell. Proven-optimal status follows the Squares
Project case records (https://squaremath.org/cases/5.html, /10.html, /11.html).
The numerical placement formulas below are independent of the art styling.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ._district_props import Piece, targets
from ._toon_pen import box, oval, poly, toon


@dataclass(frozen=True)
class UnitSquare:
    """Unit square described by one corner and an edge direction, in y-down axes."""
    x: float
    y: float
    angle: float = 0.0  # radians, clockwise in drawing coordinates

    def point(self, u, v):
        c, s = math.cos(self.angle), math.sin(self.angle)
        return self.x + c*u - s*v, self.y + s*u + c*v

    def corners(self, inset=0.0):
        return tuple(self.point(u, v) for u, v in (
            (inset, inset), (1-inset, inset),
            (1-inset, 1-inset), (inset, 1-inset)))


@dataclass(frozen=True)
class SquarePacking:
    side: float
    squares: tuple[UnitSquare, ...]


def bidwell17() -> SquarePacking:
    """Ten axis-aligned squares, six at a common tilt, one counter-tilted."""
    side = 4.67553009360455095
    a = math.radians(39.80495897976779506)
    b = math.radians(-36.62378638344658932)
    # Unrotated edge packets in the pose of the reference diagram.
    squares = [UnitSquare(x, y) for x, y in (
        (0, 0), (1, 0), (side-2, 0), (side-1, 0),
        (0, 1), (side-1, 1), (side-1, 2.113460132512564046),
        (0, side-1), (1.847324826510285097, side-1), (side-1, side-1))]
    # Local two-column tilted block: each row has its own lateral offset,
    # and column two has a small offset along the perpendicular basis.
    origin = UnitSquare(0.640176192429266088, 2, a)
    for row, shift in enumerate((0., 0.276426766820379851, 0.404478693276882795)):
        for col in (0, 1):
            x, y = origin.point(shift + col, -row + col*0.056838696870287318)
            squares.append(UnitSquare(x, y, a))
    # The independently tilted final packet touches the lower middle square.
    last = UnitSquare(2.847324826510285097, side-1, b)
    x, y = last.point(0, -0.505927428006637436)
    squares.append(UnitSquare(x, y, b))
    return SquarePacking(side, tuple(squares))


def gobel5() -> SquarePacking:
    """Four corner squares and one centered 45-degree square."""
    side = 2 + 1 / math.sqrt(2)
    middle = UnitSquare(side / 2, side / 2 - 1 / math.sqrt(2), math.pi / 4)
    return SquarePacking(side, tuple(UnitSquare(x, y)
        for y in (0., side - 1) for x in (0., side - 1)) + (middle,))


def gobel10() -> SquarePacking:
    """Göbel's two-square diagonal strip, optimal by Stromquist (2003).

    https://squaremath.org/cases/10.html and
    https://planex2d.org/docs/examples/square-packing.html
    """
    side = 3 + 1 / math.sqrt(2)
    corner = ((0., 0.), (1., 0.), (0., 1.), (side - 1, 0.))
    squares = [UnitSquare(x, y) for x, y in corner]
    squares += [UnitSquare(side - 1 - x, side - 1 - y) for x, y in corner]
    tilted = UnitSquare(1.5, 1.5, math.pi / 4)
    for offset in (-1., 0.):
        x, y = tilted.point(0., offset)
        squares.append(UnitSquare(x, y, tilted.angle))
    return SquarePacking(side, tuple(squares))


def trump11() -> SquarePacking:
    """Walter Trump's 1979 packing; optimality result T-060 (2026).

    Floating-point evaluation of the placement formulas in Appendix A of
    https://squaremath.org/papers/n11-optimality-review.html .
    The half-angle parameter is isolated by bisection, not fitted to an image.
    """
    def polynomial(u):
        result = 0.
        for coefficient in (5, -10, -2, 14, 12, -6, 2, 2, -1):
            result = result * u + coefficient
        return result

    lo, hi = .36, .37
    for _ in range(55):
        u = (lo + hi) / 2
        if polynomial(u) < 0:
            lo = u
        else:
            hi = u
    u = (lo + hi) / 2
    angle = 2 * math.atan(u)
    c, s = math.cos(angle), math.sin(angle)
    side = (6*u + 4) / (1 + 2*u - u*u)
    rho = 1 - (side - 3)*c
    eta = ((1 + rho)*c - 1)/s
    v = c - s
    zeta = (side - 1)/s - rho - (3 + eta)*c/s
    x0 = 1 + 2/c - (side - 2)*s/c
    squares = [UnitSquare(x, y) for x, y in (
        (0., 0.), (side - 1, 0.), (x0, side - 1),
        (0., side - 1), (1., side - 1), (0., side - 2))]
    origin = UnitSquare(1., 1., angle)
    for x, y in ((0., 0.), (eta, -1.), (1., v),
                 (eta + 1, v - 1), (eta + 2, -zeta)):
        px, py = origin.point(x, y - rho)
        squares.append(UnitSquare(px, py, angle))
    return SquarePacking(side, tuple(squares))


RGB = tuple[int, int, int]

# The inks and metals of the lost baggage, which these stand with.
INK, COOL, WARM = (20, 16, 34), (34, 26, 84), (255, 246, 222)
BRASS, RUBBER = (232, 178, 74), (52, 52, 74)
LINING, CLOTH = (44, 38, 66), (226, 200, 158)
CREAM, ROSE, TEAL, SKY, SAND = (248, 236, 208), (212, 92, 108), (112, 190, 160), (112, 134, 200), (216, 158, 100)


@dataclass(frozen=True)
class CaseStyle:
    leather: RGB
    strap: RGB
    #: The colours of the squares, in turn.
    squares: tuple[RGB, ...]
    size: float = 1.0


BIDWELL_STYLE = CaseStyle((164, 44, 72), SAND, (CREAM, BRASS, TEAL, SKY, SAND))
GOBEL5_STYLE = CaseStyle((74, 128, 98), SAND, (CREAM, BRASS, SKY, SAND, ROSE), .82)
GOBEL10_STYLE = CaseStyle((184, 122, 74), (164, 44, 72), (CREAM, TEAL, ROSE, SKY, BRASS), .94)
TRUMP11_STYLE = CaseStyle((62, 78, 140), SAND, (CREAM, ROSE, BRASS, TEAL, SAND))

# One frame, one hinge and one ground line for the two forms, so that a map can
# change one for the other without a move.
FRAME = (0, 0, 128, 104)
FOOT = 100.0
HINGE = 50.0
#: The front of the box, the tray in it, and how much of its side shows.
FRONT = (50.0, 25.5, 115.0, 93.5)
TRAY = (54.5, 31.5, 110.5, 87.5)
SIDE = 8.4
LID = (11.0, 25.5, 48.6, 93.5)


def tray_place(packing: SquarePacking):
    """From the units of a packing to the units of the frame. One scale for
    both directions, so a square stays a square."""
    x0, y0, x1, _ = TRAY
    unit = (x1 - x0) / packing.side
    return lambda x, y: (x0 + unit * x, y0 + unit * y)


def tile_colour(style, i):
    return style.squares[(i * 3 + i // 5) % len(style.squares)]


def draw_case(opened: bool, packing: SquarePacking, style: CaseStyle):
    k = style.size

    def at(x, y):
        """The case gets its size about the hinge and the ground. Ink does not."""
        return HINGE + (x - HINGE) * k, FOOT + (y - FOOT) * k

    def panel(x0, y0, x1, y1, r=0.0):
        return box(*at(x0, y0), *at(x1, y1), r * k)

    def corners(p, x0, y0, x1, y1, reach=8.0):
        for sx, x in ((1, x0), (-1, x1)):
            for sy, y in ((1, y0), (-1, y1)):
                p.shape(poly([at(x, y), at(x + sx * reach, y), at(x, y + sy * reach)]), BRASS, 1.2, 0, 0)

    def catch(p, x, y):
        p.shape(panel(x - 2.6, y - 3.4, x + 2.6, y + 3.4, 1), BRASS, 1.2, 1, .7)

    def shell(p):
        x0, y0, x1, y1 = FRONT
        bottom = FOOT - .8
        for x in (x0 + 12, x1 - 6):
            left, _ = at(x - 4, 0)
            right, top = at(x + 4, y1 - 3)
            p.shape(box(left, top, right, bottom, 1.4), RUBBER, 1.6, 1.2, 0)
        # The handle is behind the front, at the middle of the depth.
        (hx0, hy), (hx1, top) = at(74.6, y0 + 1), at(98.6, 15.4)
        grip = f"M {hx0},{hy} V {top + 3} Q {hx0},{top} {hx0 + 3},{top} H {hx1 - 3} Q {hx1},{top} {hx1},{top + 3} V {hy}"
        p.line(grip, 4.8)
        p.line(grip, 2.2, style.strap)
        # The side, then the front.
        p.shape(panel(x0 + 6, y0, x1 + SIDE, y1, 5), style.leather, 1.8, (SIDE * k + 1.2, 0), 0)
        p.shape(panel(x0, y0, x1, y1, 2), style.leather, 1.8, (3, 2.6), 1.8)

    def tray(p):
        x0, y0, x1, y1 = TRAY
        p.shape(panel(x0 - .5, y0 - .5, x1 + .5, y1 + .5, .8), LINING, 1.8, 0, 0)

    def tile(p, i):
        place = tray_place(packing)
        square = packing.squares[i]
        colour = tile_colour(style, i)
        points = [at(*place(*q)) for q in square.corners(.035)]
        p.shape(poly(points), colour, 1.3, 1.5, 1)

    def open_lid(p):
        x0, y0, x1, y1 = LID
        # The outside of the cover shows at its far edge.
        p.shape(panel(x0 - 4.4, y0, x1 - 4, y1, 5), style.leather, 1.8, 0, (1.4, 0))
        p.shape(panel(x0, y0, x1, y1, 2), style.leather, 1.8, (2, 2.6), 1.4)
        p.shape(panel(x0 + 4.4, y0 + 6, x1 - 4.4, y1 - 6, 2), CLOTH, 1.5, 0, 0)
        # A pocket for papers, with a flap and one button.
        p.shape(panel(x0 + 4.4, y0 + 34, x1 - 4.4, y1 - 6, 2), style.strap, 1.5, (2, 2), 0)
        left, right, middle = x0 + 4.4, x1 - 4.4, (x0 + x1) / 2
        p.shape(poly([at(left, y0 + 34), at(right, y0 + 34), at(right, y0 + 39), at(middle, y0 + 47), at(left, y0 + 39)]), style.strap, 1.4, 0, (0, 1.2))
        p.shape(oval(*at(middle, y0 + 43), 1.9 * k), BRASS, 1.1, 0, 0)
        corners(p, x0 + .4, y0 + .4, x1 - .4, y1 - .4, 6)

    def closed_lid(p):
        x0, y0, x1, y1 = FRONT
        p.line(poly([at(x0 + 6, y0 + 6), at(x1 - 6, y0 + 6), at(x1 - 6, y1 - 6), at(x0 + 6, y1 - 6)]), 1.2)
        for y in (y0 + 20, y1 - 20):
            p.shape(panel(x0 + .4, y - 3, x1 - .4, y + 3), style.strap, 1.3, (0, 1.4), 0)
            catch(p, x1 - 9, y)
        p.shape(panel(75.5, 55.5, 89.5, 63.5, 1.6), BRASS, 1.3, 1, .7)

    def draw(p):
        if opened:
            open_lid(p)
        shell(p)
        if opened:
            tray(p)
            for i in range(len(packing.squares)):
                tile(p, i)
            for y in (FRONT[1] + 14, FRONT[3] - 14):
                p.shape(panel(HINGE - 3, y - 4, HINGE + 2.2, y + 4, 1), BRASS, 1.2, 1, .7)
        else:
            closed_lid(p)
        corners(p, FRONT[0] + .4, FRONT[1] + .4, FRONT[2] - .4, FRONT[3] - .4, 6 if opened else 9)

    return toon(draw, INK, COOL, WARM)


CASES = {
    'bidwell17': (bidwell17(), BIDWELL_STYLE),
    'gobel5': (gobel5(), GOBEL5_STYLE),
    'gobel10': (gobel10(), GOBEL10_STYLE),
    'trump11': (trump11(), TRUMP11_STYLE),
}
PIECES = {
    f'math_luggage_{name}_{state}': Piece(
        FRAME, draw_case(state == 'open', packing, style),
        traits=('cargo', 'luggage', 'math'),
        actions=(('fracture', 1, 100, draw_case(state == 'open', SquarePacking(packing.side, ()), style)),))
    for name, (packing, style) in CASES.items()
    for state in ('closed', 'open')
}
COLOURS = dict(cream=CREAM, brass=BRASS, teal=TEAL, sky=SKY, sand=SAND, rose=ROSE)


def cube(colour):
    def draw(p):
        top = tuple(round(c * .86) for c in colour)
        side = tuple(round(c * .65) for c in colour)
        p.shape(poly([(1, 3), (3, 1), (23, 1), (21, 3)]), top, 1.6, 0, 0)
        p.shape(poly([(21, 3), (23, 1), (23, 21), (21, 23)]), side, 1.6, 0, 0)
        p.shape(box(1, 3, 21, 23, .6), colour, 1.6, 1.5, 1)
    return toon(draw, INK, COOL, WARM)


CUBES = {
    f'math_packed_cube_{name}': Piece((0, 0, 24, 24), cube(colour), traits=('cargo', 'math'))
    for name, colour in COLOURS.items()
}
TARGETS = targets({**PIECES, **CUBES}, {})


def print_remains():
    names = {colour: name for name, colour in COLOURS.items()}
    print('// Run math_packing_luggage with --remains to update these rows.')
    print('(remains: {')
    for look in PIECES:
        packing, style = CASES[look.split('_')[2]]
        place = tray_place(packing)
        size = (TRAY[2] - TRAY[0]) * style.size / packing.side
        print(f'    "{look}": (')
        print(f'        frame: ({FRAME[2]:.1f}, {FRAME[3]:.1f}),')
        print('        throw: (out: 150.0, up: 190.0, blow: 0.35),')
        print('        pieces: [')
        for i, square in enumerate(packing.squares):
            name = names[tile_colour(style, i)]
            x, y = place(*square.point(.5, .5))
            x = HINGE + (x - HINGE) * style.size
            y = FOOT + (y - FOOT) * style.size
            print(f'            (look: "math_packed_cube_{name}", at: ({x:.5f}, {y:.5f}), '
                  f'size: {size:.5f}, turn: {square.angle:.5f}),')
        print('        ],')
        print('    ),')
    print('})')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remains', action='store_true', required=True)
    parser.parse_args()
    print_remains()
