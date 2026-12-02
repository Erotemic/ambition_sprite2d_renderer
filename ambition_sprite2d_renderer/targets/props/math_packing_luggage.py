"""Math Town's travelling geometric specimen case.

The open case is standing on its feet, not lying on the conveyor. A vertical
hinge turns the cover to one side; a deep leather shell and fitted upright tray hold the
rounded square travel pouches. A single object-space projection draws the shell, cover,
packing and fittings. Closed and open are separate static scenery products
from the same geometry (no runtime state transition is implied).

The 17 unit-square configuration is John Bidwell's construction, with the
orientation of the user's reference drawing (y increasing down). Numerical
parameters from https://planex2d.org/docs/examples/square-packing.html
(and its cited Squares in Squares catalogue). These are floating-point
construction data, not an optimality certificate.

Göbel’s five- and ten-square cases and Walter Trump’s eleven-square case
use the same tray and hinged shell. Proven-optimal status follows the Squares
Project case records (https://squaremath.org/cases/5.html, /10.html, /11.html).
The numerical placement formulas below are independent of the art styling.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from ._district_props import Piece, targets
from ._town_kit import Pen, mix, scale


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


PACKING = bidwell17()

# Math Town's warm leather and brass, rather than Authority navy.
INK = (50, 28, 32)
LEATHER = (122, 45, 54)
LEATHER_HI = (166, 72, 75)
LEATHER_LOW = (81, 34, 44)
LINING = (81, 73, 65)
LINING_DARK = (50, 45, 42)
BRASS = (200, 152, 78)
BRASS_HI = (247, 218, 151)
BRASS_LOW = (105, 67, 43)
CREAM = (230, 205, 157)

@dataclass(frozen=True)
class CaseStyle:
    leather: tuple[int, int, int] = LEATHER
    leather_hi: tuple[int, int, int] = LEATHER_HI
    leather_low: tuple[int, int, int] = LEATHER_LOW
    lining: tuple[int, int, int] = LINING
    lining_dark: tuple[int, int, int] = LINING_DARK
    pouch_colors: tuple[tuple[int, int, int], ...] = (
        (209,175,122), (169,124,91), (143,150,113),
        (184,155,117), (148,100,92), (210,186,143))
    side_thread: tuple[int, int, int] = (175,111,79)
    top_thread: tuple[int, int, int] = (202,136,96)
    lid_thread: tuple[int, int, int] = (212,153,104)
    outer_thread: tuple[int, int, int] = (171,108,81)
    pocket_thread: tuple[int, int, int] = (205,144,96)
    size: float = 1.


BIDWELL_STYLE = CaseStyle()
GOBEL5_STYLE = CaseStyle(
    leather=(46, 96, 80), leather_hi=(78, 141, 112), leather_low=(33, 64, 56),
    lining=(85, 79, 59), lining_dark=(49, 52, 39),
    pouch_colors=((219,187,130), (158,102,68), (191,158,109),
                  (163,169,122), (225,201,155), (177,128,90)),
    side_thread=(121,151,111), top_thread=(166,178,123),
    lid_thread=(180,183,135), outer_thread=(120,151,109),
    pocket_thread=(168,175,125), size=.82)
GOBEL10_STYLE = CaseStyle(
    leather=(147, 98, 54), leather_hi=(198, 143, 82), leather_low=(96, 59, 35),
    lining=(78, 73, 64), lining_dark=(49, 45, 38),
    pouch_colors=((122,146,165), (209,188,146), (139,155,155),
                  (171,112,76), (193,172,133), (106,126,145)),
    side_thread=(192,144,87), top_thread=(223,172,103),
    lid_thread=(231,184,120), outer_thread=(185,137,82),
    pocket_thread=(224,176,113), size=.94)
TRUMP11_STYLE = CaseStyle(
    leather=(48, 76, 119), leather_hi=(82, 116, 159), leather_low=(33, 47, 81),
    lining=(69, 75, 86), lining_dark=(38, 45, 57),
    pouch_colors=((212,188,151), (178,124,96), (147,156,175),
                  (216,177,119), (155,110,103), (191,201,183)),
    side_thread=(114,139,165), top_thread=(146,165,184),
    lid_thread=(166,184,191), outer_thread=(110,137,162),
    pocket_thread=(152,174,190))

# Shared frame and ground anchor for the two appearances, so swapping the
# artwork later need not translate the case's body or hinge.
FRAME = (0, 0, 128, 104)
FOOT = 100.0
SIDE = 68.0
DEPTH = 29.0
LID_DEPTH = 7.0
HINGE_OPEN = math.radians(102.0)
YAW = math.radians(24.0)
ELEV = math.radians(10.0)
BASE_X = 50.0
# Preserve the existing map placement contract (hinge x=50, foot y=100).
# The nearest right-hand foot has its lower edge on that ground line.
BASE_Y = FOOT - .5 - (74*math.cos(ELEV) + math.sin(ELEV)*(
    63*math.sin(YAW) - 2*math.cos(YAW)))


def project(x, y, z):
    """Fixed orthographic view, very slightly elevated, like nearby luggage."""
    depth = math.sin(YAW)*x + math.cos(YAW)*z
    return (BASE_X + math.cos(YAW)*x - math.sin(YAW)*z,
            BASE_Y + math.cos(ELEV)*y + math.sin(ELEV)*depth)


def rect(x0, y0, x1, y1):
    return ((x0,y0), (x1,y0), (x1,y1), (x0,y1))


def rounded_rect(x0, y0, x1, y1, r, steps=6):
    """A clockwise rounded rectangle in the plane of a physical panel."""
    r = min(r, (x1-x0)/2, (y1-y0)/2)
    return tuple((cx+r*math.cos(a), cy+r*math.sin(a))
                 for cx, cy, start in ((x1-r,y0+r,-90), (x1-r,y1-r,0),
                                       (x0+r,y1-r,90), (x0+r,y0+r,180))
                 for a in (math.radians(start+90*i/steps)
                           for i in range(steps+1)))


def face(p, pts, color, edge=INK, weight=.85):
    pts = list(pts)
    p.poly(pts, color)
    if weight:
        p.line(pts + [pts[0]], weight, edge)


def panel(p, transform, pts, color, edge=INK, weight=.85):
    face(p, (transform(x,y) for x,y in pts), color, edge, weight)


def line(p, transform, pts, width, color):
    p.line([transform(x,y) for x,y in pts], width, color)


def stitch(p, transform, a, b, color):
    length = math.hypot(b[0]-a[0], b[1]-a[1])
    n = max(1, int(length/3.8))
    for i in range(n):
        ts = (i/n, (i+.55)/n)
        line(p, transform, [(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])) for t in ts], .55, color)


def stitched_outline(p, transform, outline, color):
    """Evenly spaced stitches around straight and curved panel edges."""
    for a,b in zip(outline, outline[1:]+outline[:1]):
        if math.dist(a,b) > .25:
            stitch(p,transform,a,b,color)


def extruded_panel(p, front, back, outline, color, *, weight=.75, side_gain=.72):
    """Draw the visible walls of a parallel-faced rounded solid.

    Select side faces using their projected orientation instead of treating
    every short segment of a rounded corner as a separate black-edged plate.
    """
    f = [front(*q) for q in outline]
    b = [back(*q) for q in outline]
    face(p,b,scale(color,side_gain),INK,weight)
    signed_area = sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(f,f[1:]+f[:1]))
    for i,(u,v) in enumerate(zip(f,f[1:]+f[:1])):
        j=(i+1)%len(f)
        dx,dy=v[0]-u[0],v[1]-u[1]
        cross=dx*(u[1]-b[i][1])-dy*(u[0]-b[i][0])
        # Both the closed shell and the outward-facing lid may be mirrored.
        if cross*signed_area > 0:
            # Light from the upper left, with soft changes around the corner.
            top = max(0.,dx*math.copysign(1.,signed_area)/max(.001,math.hypot(dx,dy)))
            col = scale(color,side_gain+.33*top)
            face(p,[b[i],b[j],v,u],col,weight=0)
    face(p,f,color,INK,weight)


def padded_panel(p, view, bounds, color, radius, *, weight=.65):
    """A softly raised leather or canvas panel, with rolled edge shading."""
    x0,y0,x1,y1=bounds
    shape=rounded_rect(*bounds,radius)
    panel(p,view,shape,scale(color,.68),INK,weight)
    # Offset nested shapes create a continuous-looking cushion, with a little
    # extra material at the shadowed bottom/right and no faceted bevels.
    for inset in np.linspace(.35,min(3.,(x1-x0)/5,(y1-y0)/5),8):
        t=min(1.,inset/2.6)
        inset=float(inset)
        col=mix(scale(color,.70),color,t)
        panel(p,view,rounded_rect(x0+inset*.8,y0+inset*.65,
                                   x1-inset*1.2,y1-inset*1.35,
                                   max(.6,radius-inset*.6)),col,weight=0)
    line(p,view,[(x0+radius,y0+.7),(x1-radius,y0+.7)],.6,mix(color,CREAM,.38))


def packing_tray(p, transform, packing=PACKING, *, style=BIDWELL_STYLE, bounds=(5,5,63,63)):
    """The exact square recesses carry individually sewn travel pouches.

    Each square's local coordinates stay in its mathematical packing. Its visible
    top has a small clearance and rounded corners; the lower edge and soft
    shading imply a stuffed cloth object rather than a solid square tile.
    """
    x0,y0,x1,y1=bounds
    unit=min(x1-x0,y1-y0)/packing.side
    left=(x0+x1-packing.side*unit)/2
    top=(y0+y1-packing.side*unit)/2
    colors=style.pouch_colors
    def local_view(sq,z):
        def local(u,v):
            x,y=sq.point(u,v)
            return transform(left+unit*x,top+unit*y,z)
        return local
    # Every slot is authored and projected before the raised packet faces.
    for sq in packing.squares:
        view=local_view(sq,-9.5)
        panel(p,view,rect(.014,.014,.986,.986),style.lining_dark,(113,97,77),.30)
    # Back to front for the slight occlusion between neighbouring pouches.
    for i,sq in sorted(enumerate(packing.squares), key=lambda q:q[1].point(.5,.5)[0]):
        lower=local_view(sq,-9.)
        upper=local_view(sq,-4.0)
        color=colors[(i*5+i//3)%len(colors)]
        outline=rounded_rect(.056,.056,.944,.944,.14,steps=5)
        extruded_panel(p,upper,lower,outline,color,weight=.42,side_gain=.68)
        # Inset soft face: smooth color falloff and a sewn rim. The unit-square
        # pocket stays exact even though the actual cloth corner is rounded.
        for k in range(1,7):
            inset=.061+k*.017
            col=mix(scale(color,.78),mix(color,CREAM,.23),k/6)
            panel(p,upper,rounded_rect(inset,inset,.99-inset*1.12,.99-inset*1.15,
                                        max(.065,.17-inset*.55),steps=5),col,weight=0)
        seam=rounded_rect(.15,.15,.85,.85,.09,steps=4)
        panel(p,upper,seam,mix(color,CREAM,.14),scale(color,.73),.30)
        # Small individual closures distinguish fabric pouches, banded
        # folded garments, and a few thicker leather specimen sleeves.
        if i%4 in (0,1):
            line(p,upper,[(.22,.28),(.76,.28)],.47,scale(color,.56))
            line(p,upper,[(.24,.24),(.74,.24)],.28,mix(color,CREAM,.42))
            panel(p,upper,rounded_rect(.62,.25,.76,.38,.025),BRASS,BRASS_LOW,.28)
        elif i%4 == 2:
            panel(p,upper,rect(.12,.44,.88,.57),mix(color,style.lining_dark,.28),weight=0)
            line(p,upper,[(.17,.45),(.83,.45)],.28,mix(color,CREAM,.40))
            panel(p,upper,rounded_rect(.42,.40,.59,.61,.03),CREAM,scale(color,.63),.26)
        else:
            line(p,upper,[(.22,.66),(.29,.72),(.71,.72),(.77,.66)],.35,scale(color,.68))
            panel(p,upper,rounded_rect(.40,.55,.60,.67,.03),BRASS,BRASS_LOW,.30)
        # A small sewn retention tab at opposing corners grips each pouch;
        # dark lining remains visible in the mathematically necessary gaps.
        for corner in (0,1):
            def clip(u,v):
                return upper(u,v) if corner==0 else upper(1-u,1-v)
            panel(p,clip,((.08,.08),(.25,.08),(.08,.25)),(111,79,59),weight=0)


def brass_corner(p, view, x, y, sx, sy):
    # Curved corner cap and small rivet, with its highlight on the same face.
    def local(u,v):
        return view(x+sx*u,y+sy*v)
    panel(p,local,((1,7),(1,4),(2,2),(4,1),(8,1),(8,3.5),
                   (5,3.5),(3.5,5),(3.5,8),(1,8)),BRASS,BRASS_LOW,.6)
    line(p,local,[(2,6),(2,4),(4,2),(7,2)],.65,BRASS_HI)
    panel(p,local,rounded_rect(3,3,4.7,4.7,.85),BRASS_LOW,weight=0)
    panel(p,local,rounded_rect(3.15,3.1,4.35,4.3,.6),BRASS_HI,weight=0)


def shell(p, packing, layer, style=BIDWELL_STYLE):
    front=lambda x,y:project(x,y,0.)
    back=lambda x,y:project(x,y,-DEPTH)
    rim=rounded_rect(0,0,SIDE,SIDE,5.4)
    # Feet occupy the near and far edges of the real shell. Draw them before
    # the shell so they are visibly screwed into, rather than stuck onto, it.
    for z in (-DEPTH+3,-2.):
        for x in (5,54):
            f=lambda u,v:project(u,v,z)
            b=lambda u,v:project(u,v,z-5)
            extruded_panel(p,f,b,rounded_rect(x,65,x+9,74,2),
                           (77,58,49),weight=.65,side_gain=.68)
            panel(p,f,rounded_rect(x+1,69,x+8,72,1),BRASS_LOW,weight=0)
    extruded_panel(p,front,back,rim,style.leather,side_gain=.69)
    # Broad visible right wall, with a curved seam running around the depth.
    side=lambda z,y:project(SIDE,y,z)
    panel(p,side,rounded_rect(-DEPTH+3,6,-3,62,3),
          style.leather_low,scale(style.leather_low,.62),.6)
    panel(p,side,rounded_rect(-DEPTH+5,8,-5,60,3),
          mix(style.leather,style.leather_low,.55),weight=0)
    for z in (-DEPTH+4,-4):
        line(p,side,[(z,9),(z,58)],.7,style.leather_hi)
        stitch(p,side,(z+1.25,10),(z+1.25,57),style.side_thread)
    # The top wall has a softly rounded ridge and mount plates.
    top=lambda x,z:project(x,0,z)
    panel(p,top,rounded_rect(7,-DEPTH+3,61,-4,3),
          mix(style.leather,style.leather_hi,.45),style.leather_low,.55)
    stitch(p,top,(9,-DEPTH+5),(59,-DEPTH+5),style.top_thread)
    # A wide, padded frame and a deep recessed liner. Pocket plane is below
    # the outer rim, not simply painted on the front of the case.
    padded_panel(p,front,(1,1,67,67),style.leather_hi,5)
    panel(p,front,rounded_rect(3.5,3.5,64.5,64.5,3),style.leather_low,INK,.65)
    inside=lambda x,y:project(x,y,-9.5)
    inner=rounded_rect(4.5,4.5,63.5,63.5,2.5)
    panel(p,front,inner,style.lining_dark,INK,.7)
    # Draw the recessed interior on a local layer, and clip it to the front
    # aperture. A deeper back plane otherwise projects outside the rim.
    contents=Image.new('RGBA',layer.size)
    draw_contents = ImageDraw.Draw(contents)  # raw-draw-ok: Paint the opaque recess before clipping.
    interior=Pen(draw_contents,p.k,o=(p.ox,p.oy))
    panel(interior,inside,inner,style.lining,style.lining_dark,.55)
    # Recess walls, including the shaded right edge and the visible lower lip.
    for a,b in zip(inner,inner[1:]+inner[:1]):
        A,B=front(*a),front(*b)
        C,D=inside(*a),inside(*b)
        dx,dy=B[0]-A[0],B[1]-A[1]
        if dx*(C[1]-A[1])-dy*(C[0]-A[0]) > 0:
            col=mix(style.lining_dark,(138,110,81),max(0.,-dx/max(.01,math.hypot(dx,dy)))*.7)
            face(interior,[A,B,D,C],col,weight=0)
    # The recess is clipped by the rounded rim; packet bounds deliberately
    # leave a margin so the physical lip does not conceal an edge square.
    packing_tray(interior,project,packing,style=style,bounds=(6,6,62,62))
    aperture=Image.new('L',layer.size)
    draw_mask = ImageDraw.Draw(aperture)  # raw-draw-ok: Write the aperture in an L mask.
    mask_pen=Pen(draw_mask,p.k,o=(p.ox,p.oy))
    mask_pen.poly([front(*q) for q in inner],255)
    contents.putalpha(ImageChops.multiply(contents.getchannel('A'),aperture))
    layer.alpha_composite(contents)
    # Reassert the soft front piping over the recessed tray edges.
    line(p,front,[(7,64.5),(61,64.5)],.9,style.leather_hi)
    # A rounded grip, mounted on the top of the thicker shell. Its opening
    # remains transparent, and both mount points are on the same top wall.
    handle=lambda x,y:project(x,y,-DEPTH*.55)
    for x in (23,45):
        panel(p,handle,rounded_rect(x-3,-1.5,x+3,3,1.6),BRASS,BRASS_LOW,.75)
    path=[(23,.4),(23,-3.8),(24,-6.4),(26.2,-8.0),(29,-8.7),
          (39,-8.7),(41.8,-8.0),(44,-6.4),(45,-3.8),(45,.4)]
    line(p,handle,path,4.5,INK)
    line(p,handle,path,3.3,style.leather)
    line(p,handle,[(24,-4.6),(26.4,-7.3),(29,-7.8),(39,-7.8),(42,-7.1),(44,-4.5)],1.05,style.leather_hi)
    stitch(p,handle,(29,-8.8),(39,-8.8),CREAM)
    # Catch mounts on the fixed box's right edge.
    for y in (17,51):
        panel(p,front,rounded_rect(63,y-3,68,y+3,1.2),BRASS,BRASS_LOW,.7)
        line(p,front,[(64.5,y-1.9),(67,y-1.9)],.7,BRASS_HI)


def lid(p, angle, style=BIDWELL_STYLE):
    """A rounded, rigid cover of constant thickness around a vertical hinge."""
    ca,sa=math.cos(angle),math.sin(angle)
    def view(z):
        return lambda x,y:project(ca*x-sa*z,y,sa*x+ca*z)
    inner,outer=view(0.),view(LID_DEPTH)
    outline=rounded_rect(0,0,SIDE,SIDE,5.2)
    near,far=(inner,outer) if angle else (outer,inner)
    extruded_panel(p,near,far,outline,style.leather,side_gain=.69)
    # Padded leather around the opening; use thread instead of an ornamental
    # stack of brass rectangle outlines.
    padded_panel(p,near,(1.5,1.5,66.5,66.5),style.leather_hi,5.2)
    panel(p,near,rounded_rect(4.3,4.3,63.7,63.7,3.6),style.leather_low,BRASS_LOW,.65)
    stitched_outline(p,near,rounded_rect(3.4,3.4,64.6,64.6,3.1),style.lid_thread)
    if angle:
        # Recessed fabric liner and loose travel papers, all tucked into the
        # soft rounded pocket. No logo or backwards typography.
        lining=(176,145,108)
        padded_panel(p,near,(6,6,62,62),lining,3.5)
        for yy in (12,20,28):
            line(p,near,[(9,yy),(59,yy)],.34,mix(lining,style.lining_dark,.14))
        panel(p,near,((14,38),(17,16),(37,19),(34,43)),CREAM,BRASS_LOW,.65)
        panel(p,near,((33,43),(30,24),(48,20),(53,40)),(227,197,147),BRASS_LOW,.6)
        panel(p,near,((31,25),(36,22),(36.7,28)),(195,163,117),weight=0)
        for a,b in (((20,22),(32,24)),((19,26),(30,28)),((19,30),(28,31)),
                    ((35,31),(46,28)),((36,35),(48,32))):
            line(p,near,[a,b],.48,(153,121,88))
        pocket=((10,38),(14,36),(28,38),(40,37),(54,36),(58,38),
                (58,51),(56,56),(51,58),(17,58),(12,56),(10,51))
        panel(p,near,pocket,style.leather,INK,.8)
        panel(p,near,rounded_rect(12,40,56,56,4),mix(style.leather,style.leather_hi,.27),weight=0)
        line(p,near,[(11,38),(14,37),(28,39),(40,38),(54,37),(57,38)],1.15,style.leather_hi)
        stitched_outline(p,near,rounded_rect(12.5,40,55.5,55.5,3),style.pocket_thread)
        # Blank snap and folded strap hold the contents; not a monogram.
        panel(p,near,rounded_rect(30,36,38,47,2),style.leather_low,INK,.55)
        panel(p,near,rounded_rect(32,42,36,46,2),BRASS,BRASS_LOW,.45)
        panel(p,near,rounded_rect(32.7,42.6,34.5,44.4,.9),BRASS_HI,weight=0)
    else:
        # Opaque, softly padded leather with a restrained maker's plate.
        padded_panel(p,near,(6,6,62,62),style.leather,5.2)
        stitched_outline(p,near,rounded_rect(8.2,8.2,59.8,59.8,4),style.outer_thread)
        panel(p,near,rounded_rect(23,13,45,21,2),BRASS,BRASS_LOW,.7)
        line(p,near,[(25,14),(43,14)],.65,BRASS_HI)
        for x in (25,43):
            panel(p,near,rounded_rect(x-.7,16.4,x+.7,17.8,.7),BRASS_LOW,weight=0)
    for x,sx in ((1,1),(67,-1)):
        for y,sy in ((1,1),(67,-1)):
            brass_corner(p,near,x,y,sx,sy)
    # Functional catches and the vertical hinge are common hardware.
    for y in (17,51):
        panel(p,near,rounded_rect(61,y-3,67,y+3,1.2),BRASS,BRASS_LOW,.7)
        line(p,near,[(62,y-2),(65,y-2)],.65,BRASS_HI)
        panel(p,near,rounded_rect(63,y-.8,65,y+1,.65),BRASS_LOW,weight=0)
    for y in (12,55):
        a,b=project(0,y-3,0),project(0,y+3,0)
        p.line([a,b],3.,BRASS_LOW)
        p.line([a,b],1.6,BRASS)
        p.line([project(-.5,y-2.5,0),project(-.5,y+2.5,0)],.65,BRASS_HI)


def draw_case(opened, packing=PACKING, style=BIDWELL_STYLE):
    def draw(c,k):
        del k
        # Static props use a single opaque layer on the town-kit canvas.
        # The shared alpha-correct downsample is unchanged.
        layer = Image.new('RGBA',(c.W,c.H))
        # Uniformly resize the object about the common hinge/ground reference,
        # leaving the frame and map placement anchors unchanged.
        k = style.size
        origin = (BASE_X + (c.o[0]-BASE_X)/k, FOOT + (c.o[1]-FOOT)/k)
        p = Pen(ImageDraw.Draw(layer),c.k*k,o=origin)  # raw-draw-ok: opaque local layer
        shell(p, packing, layer, style)
        lid(p, HINGE_OPEN if opened else 0., style)
        a=np.asarray(layer)
        c.paint(a[:,:,3].astype(np.float32)/255.,a[:,:,:3])
    return draw


# Each variant is static scenery, with distinct open and opaque closed forms.
# All share the existing frame, projection and authored ground reference.
CASES = {
    'bidwell17': (PACKING, BIDWELL_STYLE),
    'gobel5': (gobel5(), GOBEL5_STYLE),
    'gobel10': (gobel10(), GOBEL10_STYLE),
    'trump11': (trump11(), TRUMP11_STYLE),
}
PIECES = {
    f'math_luggage_{name}_{state}': Piece(
        FRAME, draw_case(state == 'open', packing, style),
        traits=('cargo', 'luggage', 'math'))
    for name, (packing, style) in CASES.items()
    for state in ('closed', 'open')
}
TARGETS = targets(PIECES, {})
