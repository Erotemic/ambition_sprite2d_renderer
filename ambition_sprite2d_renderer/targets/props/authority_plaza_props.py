"""Draw the clock arcade, blossom tree and civic furniture in Authority Plaza."""

import math
import numpy as np

from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GLASS, GOLD, GOLD_LIGHT, IRON, MAROON, NAVY, PAL, PAPER,
    PLAZA_INK, STEEL_DARK, STEEL_LIGHT, STONE, STONE_LIGHT, STONE_MID, STONE_SHADE,
    WOOD, WOOD_DARK, outline, paint_layer, triangle,
)
from ._district_props import Piece, targets
from ._town_kit import mix, scale


FLOOR = 640
BALCONY = (16, 520, 448)
PLAZA_STEPS = ((520, 600, 512), (600, 680, 576))
PLANTER = (1040, 1360, 576)
BOUGH = (1120, 1280, 448)
GARDEN_PERCH = (1280, 1392, 512)


def clock_arcade(c, k):
    """The plaza's great clock, stone arch, balcony, stair and bookstall."""
    b0,b1,top = BALCONY
    ax=(b0+b1)/2
    def draw(p):
        # The clock is mounted against the recessed vault. The stone ring
        # and the clock have different centres, leaving room for the lectern.
        spring=300
        rx=(b1-b0)/2
        def arch(a,r):
            return (ax+(rx-r)*math.cos(a),spring-(150-r*.76)*math.sin(a))
        inn=[arch(math.pi*i/60,45) for i in range(61)]
        p.poly(inn+[(b0+45,top),(b1-45,top)],(91,86,110))
        # Deliberately subdued panel seams behind the clock and NPC.
        for xx in range(b0+56,b1-45,52):
            p.line([(xx,305),(xx,top)],1.2,(77,73,99))
        for yy in (329,371,413):
            p.line([(b0+45,yy),(b1-45,yy)],1.4,(110,102,123))
        for x,foot in ((b0,FLOOR),(b1-50,top)):
            p.rect(x,291,x+50,foot,STONE_MID)
            p.rect(x+3,304,x+47,foot-12,STONE)
            p.rect(x+6,310,x+11,foot-20,STONE_LIGHT)
            p.rect(x+39,310,x+47,foot-20,STONE_MID)
            for dx in (17,27,37):
                p.rect(x+dx,312,x+dx+2,foot-22,STONE_SHADE)
                p.rect(x+dx+2,312,x+dx+3.2,foot-22,STONE_LIGHT)
            _moulding(p,x-2,x+52,291,15)
            _moulding(p,x-2,x+52,foot-15,15,STONE_MID)
        # Individually cut voussoirs and a gold-trimmed inner stone band.
        for i in range(19):
            a,b=math.pi*i/19,math.pi*(i+1)/19
            pts=[arch(a+(b-a)*j/5,0) for j in range(6)]
            pts += [arch(b-(b-a)*j/5,45) for j in range(6)]
            color=mix(STONE,STONE_LIGHT,.18+.14*math.sin((a+b)/2))
            outline(p,pts,color,STONE_SHADE,1.2)
            p.line([arch(a+.007,3),arch((a+b)/2,3),arch(b-.007,3)],1.5,STONE_LIGHT)
        p.line([arch(math.pi*i/80,43) for i in range(81)],2.2,STONE_SHADE)
        p.line([arch(math.pi*i/80,39) for i in range(81)],1.7,STONE_LIGHT)
        outline(p,[(ax-13,150),(ax+13,150),(ax+11,187),(ax-11,187)],STONE_LIGHT,STONE_SHADE,1.5)
        triangle(p,ax,169,9,BRONZE)
        # The clock itself has a machined brass bezel, raised rim, tick ring,
        # faceted hands and central pin, rather than a flat dark disk.
        cx,cy,r=ax-30,320,90
        p.ellipse(cx+2,cy+3,r+13,r+13,PLAZA_INK)
        p.ellipse(cx,cy,r+11,r+11,BRONZE_DARK)
        p.ellipse(cx-1,cy-1,r+8,r+8,GOLD)
        p.ellipse(cx,cy,r+4,r+4,BRONZE)
        p.ellipse(cx,cy,r,r,(33,42,66))
        p.ellipse(cx,cy,r-5,r-5,NAVY)
        p.ring(cx,cy,r-8,1.8,BRONZE)
        p.ring(cx,cy,r-21,1.2,(85,94,128))
        for i in range(60):
            a=math.tau*i/60-math.pi/2
            outer=r-12; inner=r-(26 if i%5==0 else 17)
            pts=[(cx+inner*math.cos(a),cy+inner*math.sin(a)),
                 (cx+outer*math.cos(a),cy+outer*math.sin(a))]
            p.line(pts,3.2 if i%5==0 else 1.2,GOLD_LIGHT if i%5==0 else BRONZE)
        for dx,dy,w in ((52,-36,4.3),(-10,-70,3.1)):
            n=math.hypot(dx,dy);nx=-dy/n;ny=dx/n
            pts=[(cx-dx*.10+nx*w,cy-dy*.10+ny*w),
                 (cx+dx*.67+nx*w*.68,cy+dy*.67+ny*w*.68),
                 (cx+dx,cy+dy),(cx+dx*.67-nx*w*.68,cy+dy*.67-ny*w*.68),
                 (cx-dx*.10-nx*w,cy-dy*.10-ny*w)]
            outline(p,pts,GOLD_LIGHT,BRONZE_DARK,1.1)
        p.ellipse(cx,cy,8,8,BRONZE_DARK)
        p.ellipse(cx-1,cy-1,5.5,5.5,GOLD_LIGHT)
        p.ellipse(cx-1,cy-1,2,2,BRONZE)
        # Main platform and rear balustrade. Its cap is the collision line.
        _moulding(p,b0,b1,top,22)
        _plaza_rail(p,b0,b1,top)
        # Authority lectern and its lit terminal, with no fictional text.
        outline(p,[(370,top),(430,top),(424,top-50),(376,top-50)],WOOD_DARK,PLAZA_INK,1.5)
        p.poly([(375,top-4),(411,top-4),(408,top-48),(381,top-48)],WOOD)
        p.rect(381,top-40,418,top-10,NAVY)
        triangle(p,400,top-26,9,GOLD_LIGHT)
        outline(p,[(364,top-51),(436,top-51),(436,top-60),(364,top-56)],(190,143,92),WOOD_DARK,1.5)
        outline(p,[(377,top-61),(423,top-61),(420,top-70),(380,top-70)],STEEL_DARK,PLAZA_INK,1)
        p.poly([(381,top-63),(419,top-63),(417,top-68),(383,top-68)],GLASS)
        # Floating steps are supported from the wall by iron brackets.
        for a,b,y in PLAZA_STEPS:
            p.line([(a+10,y+36),(a+38,y+16)],5,STEEL_DARK)
            _moulding(p,a,b,y,16)
        # Rails follow the two existing stair treads; short posts support
        # each handrail instead of leaving a floating metal line.
        for a,b,y in PLAZA_STEPS:
            for x in (a+9,b-9):
                p.line([(x,y-32),(x,y)],3.2,IRON)
                p.ellipse(x,y-33,3,3,BRONZE)
            p.line([(a+7,y-32),(b-7,y-32)],3.1,BRONZE)
        p.line([(b1-8,top-32),(529,480)],3.1,BRONZE)
        p.line([(591,480),(609,544)],3.1,BRONZE)
        # Bookstall under the balcony: shelves, panels, real striped cloth.
        p.rect(84,top+94,296,FLOOR,WOOD_DARK)
        p.rect(89,top+100,291,FLOOR-48,(66,46,49))
        rng=c.rand('books_v2')
        for y in (FLOOR-84,FLOOR-50):
            for x in range(96,284,9):
                h=rng.uniform(13,27)
                col=rng.choice([MAROON,NAVY,(70,110,80),(200,160,80),(150,140,130)])
                p.rect(x,y-h,x+7,y,col)
                p.rect(x+1,y-h+4,x+6,y-h+6,mix(col,GOLD_LIGHT,.45))
            p.rect(91,y,289,y+4,WOOD)
        p.rect(84,FLOOR-46,296,FLOOR,WOOD)
        for x in (93,198):
            p.rect(x,FLOOR-38,x+89,FLOOR-9,WOOD_DARK)
            p.rect(x+3,FLOOR-35,x+86,FLOOR-12,(145,100,66))
            p.line([(x+5,FLOOR-33),(x+83,FLOOR-33)],1.6,TREE_LIGHT)
        p.rect(79,FLOOR-50,301,FLOOR-43,WOOD_DARK)
        p.rect(80,FLOOR-50,300,FLOOR-47,(186,135,89))
        # Awning stripes fan slightly out from the wall, finished with a
        # scalloped cloth hem.
        ay=top+70
        outline(p,[(84,ay),(296,ay),(306,ay+30),(74,ay+30)],MAROON,PLAZA_INK,1.3)
        for i in range(12):
            a,b=84+i*212/12,84+(i+1)*212/12
            c0,c1=74+i*232/12,74+(i+1)*232/12
            col=MAROON if i%2==0 else (239,225,208)
            p.poly([(a,ay+1),(b,ay+1),(c1,ay+29),(c0,ay+29)],col)
            p.ellipse((c0+c1)/2,ay+29,(c1-c0)/2,6.5,scale(col,.85))
        p.line([(84,ay+1),(296,ay+1)],1.7,WOOD_DARK)
        _plaza_banner(p,160,top+114,top+168,30,MAROON)
    paint_layer(c,draw)


TREE_INK = (74, 47, 56)
TREE_SHADE = (105, 65, 67)
TREE_MID = (151, 95, 83)
TREE_LIGHT = (194, 129, 104)


def _moulding(p, x0, x1, y, h, base=STONE):
    # Upper edge is the actual walk line when this is a platform cap.
    p.rect(x0, y, x1, y+h, base)
    p.rect(x0, y, x1, y+2.6, STONE_LIGHT)
    p.rect(x0, y+h*.67, x1, y+h, STONE_SHADE)
    p.rect(x0+1, y+3.5, x1-1, y+h*.48, mix(base, STONE_LIGHT, .45))


def _plaza_rail(p,x0,x1,top):
    # Low, open wrought-iron balustrade. Each vertical is tied into
    # the rail and the stone cap; gold is reserved for the brightwork.
    for x in range(x0+14,x1-12,24):
        p.line([(x,top-32),(x,top)],3.2,IRON)
        p.line([(x-1,top-30),(x-1,top-2)],.9,STEEL_LIGHT)
        if (x-x0)//24%2==0:
            pts=[(x,top-26),(x+6,top-18),(x,top-10),(x-6,top-18)]
            p.line(pts+[pts[0]],1.4,BRONZE)
    p.rect(x0+4,top-35,x1-10,top-30,BRONZE_DARK)
    p.rect(x0+4,top-35,x1-10,top-33,GOLD_LIGHT)
    for x in (x0+12,(x0+x1)/2,x1-12):
        p.rect(x-4,top-40,x+4,top,IRON)
        p.rect(x-5,top-5,x+5,top,BRONZE_DARK)
        p.ellipse(x,top-43,5,5,BRONZE)
        p.ellipse(x-1.2,top-44.4,2.1,2.1,GOLD_LIGHT)


def _plaza_banner(p, x, top, bottom, w, color=MAROON):
    pts = [(x-w/2, top), (x+w/2, top), (x+w/2, bottom-6),
           (x, bottom-w*.36), (x-w/2, bottom-6)]
    outline(p, pts, color, (72, 44, 61), 1.5)
    p.poly([(x+3, top+1), (x+w/2-1, top+1), (x+w/2-1, bottom-8),
            (x, bottom-w*.36-2), (x+5, bottom-w*.5)], scale(color, .78))
    p.line([(x-w/2+3, top+5), (x-w/2+3, bottom-12),
            (x, bottom-w*.36-4), (x+w/2-3, bottom-12),
            (x+w/2-3, top+5)], 1.4, GOLD)
    p.line([(x-w*.68, top-3), (x+w*.68, top-3)], 4., BRONZE)
    for dx in (-w*.69, w*.69):
        p.ellipse(x+dx, top-3, 2.8, 2.8, GOLD_LIGHT)
    triangle(p, x, top+(bottom-top)*.39, w*.27)


def _plaza_lamp(p, x, foot, *, bannered=False):
    """Iron civic lantern, with optional banner bracket and banner."""
    top = foot-200
    outline(p, [(x-10, foot), (x-10, foot-9), (x-6, foot-13),
                 (x-5, foot-42), (x-3.5, top), (x+3.5, top),
                 (x+5, foot-42), (x+6, foot-13), (x+10, foot-9),
                 (x+10, foot)], IRON, PLAZA_INK, 1.3)
    p.line([(x-2.2, top+7), (x-3.5, foot-16)], 1.7, STEEL_LIGHT)
    for y in (foot-12, foot-42, top+12):
        p.rect(x-6, y, x+6, y+3, BRONZE)
        p.line([(x-5, y), (x+4, y)], 1., GOLD_LIGHT)
    # A shaped lantern rather than a flat glowing box.
    outline(p, [(x-13, top-34), (x+13, top-34), (x+9, top-3),
                 (x+5, top+1), (x-5, top+1), (x-9, top-3)], STEEL_DARK, PLAZA_INK, 1.7)
    p.poly([(x-9, top-30), (x-1.5, top-30), (x-1.5, top-6),
            (x-6, top-6)], (255, 235, 187))
    p.poly([(x+1.5, top-30), (x+9, top-30), (x+6, top-6),
            (x+1.5, top-6)], (238, 197, 120))
    p.line([(x-8, top-28), (x-5.8, top-11)], 1.3, (255, 251, 226))
    outline(p, [(x-17, top-34), (x-10, top-39), (x, top-48),
                 (x+10, top-39), (x+17, top-34)], NAVY, PLAZA_INK, 1.3)
    p.line([(x-12, top-35), (x, top-45), (x+11, top-35)], 1.4, STEEL_LIGHT)
    p.ellipse(x, top-49, 3, 4, GOLD)
    if bannered:
        p.line([(x, top+9), (x+43, top+9), (x+46, top+4)], 3.5, IRON)
        p.line([(x+3, top+20), (x+14, top+11)], 2.5, BRONZE_DARK)
        _plaza_banner(p, x+30, top+13, top+111, 34)


def _bench(p, x0, x1, y, foot):
    # Seat top is the ledge. The backrest is background-facing, with open
    # space between its slats; the legs terminate on the actual floor.
    for x in (x0+10, x1-10):
        p.line([(x, y-36), (x-2, y+8), (x-7, foot-3),
                (x+5, foot-3)], 5, IRON)
        p.line([(x, y+8), (x+7, foot-3)], 4, STEEL_DARK)
        p.line([(x-3, y+14), (x+3, y+28)], 2, BRONZE)
    for yy in (y-34, y-22):
        outline(p, [(x0+4, yy), (x1-4, yy), (x1-4, yy+8),
                     (x0+4, yy+8)], WOOD, PLAZA_INK, 1.2)
        p.line([(x0+6, yy+1.5), (x1-6, yy+1.5)], 1.2, TREE_LIGHT)
    p.rect(x0, y, x1, y+9, WOOD_DARK)
    p.rect(x0, y, x1, y+3, (189, 139, 92))
    p.rect(x0+3, y+4, x1-3, y+6.5, WOOD)
    for x in (x0+10, x1-10):
        p.ellipse(x, y+5, 1.7, 1.7, GOLD)


def _branch(p, points, widths):
    """Tapered bark ribbon; points/widths are continuous world-space joints."""
    normals = []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0, i-1)], points[min(i+1, len(points)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = math.hypot(dx, dy) or 1
        normals.append((-dy/d, dx/d))

    def strip(lo, hi):
        def side(f):
            return [(x+nx*w*f, y+ny*w*f) for (x, y), (nx, ny), w
                    in zip(points, normals, widths)]
        return side(lo) + list(reversed(side(hi)))

    outline(p, strip(-.5, .5), TREE_MID, TREE_INK, max(1.1, min(widths)*.12))
    p.poly(strip(.08, .44), TREE_SHADE)
    p.poly(strip(-.40, -.18), TREE_LIGHT)
    if max(widths) > 13:
        p.line([(x+nx*w*.02, y+ny*w*.02) for (x,y),(nx,ny),w
                in zip(points,normals,widths)], 1.2, TREE_SHADE)


# Individual flowers have a five-petal silhouette and a warm centre. The
# cluster scale is much larger than a flower: avoid an even stipple texture.
FLOWER_SHADOW = (151, 75, 116)
FLOWER_MID = (210, 118, 155)
FLOWER_PINK = (244, 171, 196)
FLOWER_PALE = (255, 218, 228)
FLOWER_WHITE = (255, 239, 235)


def _flower(p, x, y, r, angle, petal, center):
    for i in range(5):
        a = angle + math.tau*i/5
        p.ellipse(x + math.cos(a)*r*.52, y + math.sin(a)*r*.52,
                  r*.48, r*.45, petal)
    p.ellipse(x, y, r*.24, r*.22, center)


def _blossom_cluster(p, rng, x, y, rx, ry, lit):
    """An asymmetric inflorescence: shadow mass, overlapping sprays, blooms.

    The outer scallops and individual flowers share positions. No isolated
    noise or gradient fills; light falls across each local spray.
    """
    shadow = mix(FLOWER_SHADOW, FLOWER_MID, .55*lit)
    mid = mix(FLOWER_MID, FLOWER_PINK, lit*.7)
    sprays = []
    n = 11
    for i in range(n):
        a = math.tau*i/n + rng.uniform(-.13, .13)
        d = rng.uniform(.45, .76)
        sr = rng.uniform(.24, .42)
        sprays.append((x+math.cos(a)*rx*d, y+math.sin(a)*ry*d,
                       rx*sr, ry*sr*rng.uniform(.85, 1.12)))
    sprays.extend([(x-rx*.13, y-ry*.12, rx*.48, ry*.5),
                   (x+rx*.22, y+ry*.22, rx*.39, ry*.37)])
    # Separate small scallops (buds on the silhouette) with a soft but
    # definite interior shadow, then local overlapping lighter sprays.
    p.ellipse(x, y+ry*.12, rx*.72, ry*.72, shadow)
    for sx, sy, a, b in sprays:
        p.ellipse(sx, sy, a+1.6, b+1.5, shadow)
    for sx, sy, a, b in sorted(sprays, key=lambda q: q[1], reverse=True):
        l = min(1., max(0., lit+.28*(y-sy)/ry+.12*(x-sx)/rx))
        p.ellipse(sx-.8, sy-b*.12, a*.95, b*.84,
                  mix(mid, FLOWER_PALE, .32*l))
        p.ellipse(sx-a*.13, sy-b*.30, a*.7, b*.49,
                  mix(FLOWER_PINK, FLOWER_PALE, .58*l))
        # Flowers occur in loose groups with visible gaps; retain the large
        # form even when the sprite is reduced on screen.
        for _ in range(rng.randint(3, 6)):
            theta = rng.uniform(0, math.tau)
            rad = rng.uniform(.10, .77)
            fx, fy = sx+math.cos(theta)*a*rad, sy+math.sin(theta)*b*rad-b*.13
            r = rng.uniform(3.1, 6.4)
            color = mix(FLOWER_PINK, FLOWER_WHITE, rng.uniform(.12, .9)*(.55+.45*l))
            _flower(p, fx, fy, r, rng.uniform(0, math.tau), color,
                    mix((181, 91, 125), (243, 176, 121), l*.65))
        if rng.random() < .7:
            p.ellipse(sx+a*.7, sy+b*.16, 2.2, 3.5, FLOWER_PALE)


def _garden_planter(p, rng):
    p0, p1, top = PLANTER
    # Roots and clipped shrubs sit *behind* the stone cap. Its top exactly
    # matches the solid planter, even where greenery spills over its edge.
    for x in range(p0+15, p1, 23):
        y = top-rng.uniform(8, 18)
        p.ellipse(x, y, rng.uniform(15, 23), rng.uniform(12, 19), (64, 92, 73))
        p.ellipse(x-4, y-4, 13, 9, (99, 145, 91))
        for _ in range(4):
            fx, fy = x+rng.uniform(-12, 12), y+rng.uniform(-8, 5)
            _flower(p, fx, fy, rng.uniform(2.3, 3.6), rng.uniform(0, 6.28),
                    (255, 240, 220), (220, 173, 89))
    p.rect(p0, top, p1, FLOOR, STONE_MID)
    p.rect(p0+5, top+11, p1-5, FLOOR-10, STONE)
    for x in (p0+7, p0+89, p1-89, p1-7):
        p.line([(x, top+15), (x, FLOOR-12)], 1.7, STONE_SHADE)
    # Recessed rectangular panels, not a noisy stone texture.
    for a, b in ((p0+14, p0+79), (p1-79, p1-14)):
        p.rect(a, top+20, b, FLOOR-16, STONE_SHADE)
        p.rect(a+3, top+23, b-3, FLOOR-19, STONE_MID)
        p.line([(a+4, FLOOR-20), (b-4, FLOOR-20), (b-4, top+24)], 1.4, STONE_LIGHT)
    _moulding(p, p0, p1, FLOOR-8, 8, STONE_MID)
    _moulding(p, p0, p1, top, 12)
    # Bronze civic medallion with a navy face, preserving the Authority mark.
    x, y = (p0+p1)/2, top+35
    p.ellipse(x, y, 36, 20, STONE_SHADE)
    p.ellipse(x, y, 33, 18, BRONZE_DARK)
    p.ellipse(x-1, y-1, 30.5, 15.6, GOLD)
    p.ellipse(x, y, 27, 13, NAVY)
    triangle(p, x, y+1, 11, GOLD_LIGHT)


def blossom_tree(c, k):
    """Flowering cherry in the Authority's civic garden, with real ledges."""
    rng = c.rand('blossom_tree_v2')
    ptop = PLANTER[2]

    def draw(p):
        # Back sprays are darker and have distinct lobes, with negative
        # space between the far ends. All extend from the same branching tree.
        for x, y, rx, ry, light in [
            (1007, 308, 70, 43, .25), (1085, 246, 78, 48, .47),
            (1181, 225, 87, 47, .50), (1294, 240, 85, 52, .45),
            (1402, 301, 73, 51, .30), (1387, 371, 70, 36, .19),
            (1100, 373, 82, 36, .22), (1254, 363, 81, 39, .26),
        ]:
            _blossom_cluster(p, rng, x, y, rx, ry, light)
        # Several roots merge into a curved trunk rather than a geometric Y.
        outline(p, [(1144, 576), (1162, 565), (1178, 543), (1184, 510),
                     (1178, 478), (1155, 443), (1167, 426), (1207, 456),
                     (1224, 429), (1245, 431), (1228, 478), (1217, 508),
                     (1223, 546), (1242, 562), (1261, 576)], TREE_MID, TREE_INK, 2.7)
        p.poly([(1201, 576), (1215, 555), (1200, 526), (1196, 495),
                (1207, 465), (1223, 440), (1240, 432), (1228, 478),
                (1217, 508), (1223, 546), (1242, 562), (1261, 576)], TREE_SHADE)
        p.poly([(1155, 575), (1175, 548), (1189, 510), (1184, 481),
                (1165, 444), (1176, 441), (1196, 477), (1201, 505),
                (1192, 538), (1181, 569)], TREE_LIGHT)
        # Main limbs remain attached and run out to the individual sprays.
        for pts, widths in [
            ([(1198, 495), (1177, 450), (1133, 413), (1080, 373), (1040, 326), (992, 306)], [43, 35, 26, 19, 10, 2.5]),
            ([(1133, 413), (1122, 362), (1092, 312), (1085, 254)], [22, 15, 9, 2]),
            ([(1201, 482), (1217, 428), (1210, 376), (1176, 313), (1179, 251), (1192, 223)], [35, 28, 20, 13, 6, 2]),
            ([(1210, 376), (1245, 340), (1272, 294), (1297, 246)], [18, 14, 9, 2]),
            ([(1211, 482), (1240, 430), (1291, 401), (1345, 359), (1398, 311), (1443, 291)], [33, 28, 23, 15, 7, 2]),
            ([(1291, 401), (1340, 401), (1380, 381), (1420, 383)], [15, 11, 7, 2]),
            ([(1080, 373), (1037, 378), (997, 365)], [12, 7, 2]),
            ([(1245, 340), (1250, 303), (1240, 269)], [8, 5, 1.5]),
        ]:
            _branch(p, pts, widths)
        # Foreground flowers occlude branch tips, leaving visible limbs in
        # the gaps below the crown. Highest cluster stays in the old frame.
        for x, y, rx, ry, light in [
            (973, 315, 54, 36, .65), (1040, 282, 62, 44, .80),
            (1111, 216, 65, 39, .98), (1218, 210, 64, 35, .98),
            (1297, 268, 68, 44, .80), (1384, 260, 66, 40, .83),
            (1460, 311, 44, 34, .60), (1390, 341, 65, 37, .64),
            (1300, 349, 55, 31, .59), (1171, 305, 68, 42, .88),
            (1082, 351, 56, 36, .65), (1011, 370, 50, 27, .55),
            (1236, 385, 49, 27, .46),
        ]:
            _blossom_cluster(p, rng, x, y, rx, ry, light)
        # Bark creases, knot, and branching grain on the unobscured trunk.
        for pts in [[(1198, 570), (1204, 551), (1198, 535), (1199, 520)],
                    [(1175, 568), (1184, 551), (1189, 538)],
                    [(1229, 563), (1217, 547), (1213, 529)],
                    [(1193, 479), (1198, 495), (1194, 510)]]:
            p.line(pts, 1.8, TREE_SHADE)
        p.ellipse(1208, 529, 6, 12, TREE_INK)
        p.ellipse(1208, 529, 4, 9, TREE_SHADE)
        p.line([(1205, 522), (1203, 532), (1208, 539)], 1.2, TREE_LIGHT)
        # Broad branch with a flattened upper surface cut into its actual
        # shape. Preserve the exact bough ledge, not a hovering plank.
        b0, b1, y = BOUGH
        outline(p, [(1075, 478), (1101, 457), (b0, y), (b1, y),
                     (1300, 438), (1334, 414), (1340, 420), (1311, 449),
                     (1281, 465), (1247, 472), (1204, 477), (1164, 470),
                     (1124, 466), (1093, 482)], TREE_MID, TREE_INK, 2.)
        p.poly([(1102, 462), (b0, y+1), (b1, y+1), (1301, 439),
                (1325, 424), (1301, 447), (1280, 454), (1122, 454)], TREE_LIGHT)
        p.line([(1095, 474), (1127, 461), (1181, 466), (1229, 466), (1279, 457), (1301, 448)], 2.1, TREE_SHADE)
        p.rect(b0, y, b1, y+2.4, (216, 157, 120))
        # The step is a small timber maintenance perch braced to the planter.
        x0, x1, y = GARDEN_PERCH
        for pts in [[(x0+8, y+12), (x0+45, ptop)],
                    [(x1-9, y+12), (x0+58, ptop)]]:
            p.line(pts, 7.5, TREE_INK)
            p.line(pts, 4.5, WOOD)
        p.rect(x0, y, x1, y+14, WOOD_DARK)
        p.rect(x0, y, x1, y+3, (195, 142, 94))
        p.rect(x0+2, y+4, x1-2, y+9, WOOD)
        for x in (x0+8, x1-8):
            p.ellipse(x, y+7, 2.2, 2.2, GOLD)
        _garden_planter(p, rng)
        # A few curved falling petals, not a regular spray of dots. Keep
        # the walkway and plaque readable; no floor-shadow artwork.
        for _ in range(26):
            x, y = rng.uniform(935, 1480), rng.uniform(390, 566)
            if 1130 < x < 1265 and y > 447:
                continue
            a = rng.uniform(0, math.tau)
            def pt(dx, dy):
                return (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
            p.poly([pt(-3, 0), pt(-1.2, -2), pt(2.1, -1.6), pt(3.8, .4),
                    pt(.5, 2.3)], FLOWER_PINK)
            p.line([pt(-1.8, -.7), pt(1.4, -.9)], .8, FLOWER_WHITE)

    paint_layer(c, draw)


# Standalone street furniture. Author in reusable local coordinates rather
# than baking a copy into every garden. These are static one-frame props;
# light, collision, occupancy and animation are separate runtime concerns.
# Keep the frame-relative anchors in sync with authority/props.py. The extra
# border is transparent, not part of the floor or seat collision.
BENCH_FRAME = (0, 0, 108, 80)
BENCH_LEFT = 4
BENCH_WIDTH = 100
BENCH_SEAT_Y = 40
BENCH_FOOT_Y = 76
LAMP_FRAME = (0, 0, 44, 260)
BANNER_LAMP_FRAME = (0, 0, 84, 260)
LAMP_X = 20
LAMP_FOOT_Y = 256
LAMP_GLASS_Y = LAMP_FOOT_Y - 218


def plaza_bench(c, k):
    """A 100-unit seat, 36 units above its floor; no baked occupancy."""
    paint_layer(c, lambda p: _bench(p, BENCH_LEFT, BENCH_LEFT + BENCH_WIDTH,
                                    BENCH_SEAT_Y, BENCH_FOOT_Y))


def plaza_lamp(c, k):
    paint_layer(c, lambda p: _plaza_lamp(p, LAMP_X, LAMP_FOOT_Y))


def plaza_banner_lamp(c, k):
    paint_layer(c, lambda p: _plaza_lamp(p, LAMP_X, LAMP_FOOT_Y, bannered=True))


def notice_board(c, k):
    """Carved civic board, with reserved clean areas for the three signs."""
    x0, x1, y0, y1 = 1640, 2000, 460, 620
    def draw(p):
        for x in (x0+24, x1-24):
            outline(p, [(x-7,y0), (x+7,y0), (x+7,FLOOR-8), (x+13,FLOOR-8),
                         (x+13,FLOOR), (x-13,FLOOR), (x-13,FLOOR-8), (x-7,FLOOR-8)],
                     WOOD_DARK, PLAZA_INK, 1.4)
            p.line([(x-3,y1), (x-3,FLOOR-9)], 1.8, TREE_LIGHT)
        outline(p, [(x0,y0), (x1,y0), (x1,y1), (x0,y1)], WOOD_DARK, PLAZA_INK, 2)
        p.rect(x0+5,y0+5,x1-5,y1-5,WOOD)
        p.rect(x0+12,y0+9,x1-12,y1-10,(162,127,93))
        # The text is drawn by room signs; do not bake any imitation writing.
        # Flat parchment behind all three signs, and a lower strip of pinned
        # notices. Text safe area extends to the original sign width.
        for cy in (472,512,552):
            p.rect(x0+9,cy-3,x1-9,cy+30,(109,79,64))
            p.rect(x0+10,cy-5,x1-10,cy+26,(227,210,179))
            p.line([(x0+11,cy-4),(x1-11,cy-4)],1.2,(250,234,203))
        for x in range(x0+22,x1-29,49):
            outline(p,[(x,589),(x+34,587),(x+37,607),(x+2,609)],PAPER,(144,113,90),.9)
            p.ellipse(x+17,590,2,2,MAROON)
            p.line([(x+7,599),(x+27,597)],1,(181,151,115))
        # Roof with a shaped cornice, seams and crest.
        outline(p,[(x0-22,y0),(x0+5,y0-30),(x1-5,y0-30),(x1+22,y0)],MAROON,PLAZA_INK,2)
        p.poly([(x0-18,y0-2),(x0+7,y0-25),(x1-7,y0-25),(x1+18,y0-2)],(150,62,79))
        for x in range(x0+12,x1-4,27):
            p.line([(x,y0-24),(x+(x-1820)*.09,y0-2)],1.1,(110,43,63))
        p.rect(x0-21,y0-4,x1+21,y0+3,WOOD_DARK)
        p.line([(x0-19,y0-4),(x1+19,y0-4)],2,GOLD)
        for x in (x0+28,x1-28):
            p.ellipse(x,y0-10,3.5,3.5,GOLD_LIGHT)
        p.ellipse(1820,y0-14,19,12,BRONZE_DARK)
        p.ellipse(1820,y0-14,16,10,NAVY)
        triangle(p,1820,y0-14,8,GOLD_LIGHT)
    paint_layer(c,draw)


def manifest_portico(c, k):
    """A formal stone entrance. Door and sign remain engine-authored."""
    x0, x1 = 2120, 2340
    def draw(p):
        # Recessed opening behind the independently placed door.
        outline(p,[(x0+19,420),(x1-19,420),(x1-19,FLOOR),(x0+19,FLOOR)],STONE_SHADE,PLAZA_INK,1.5)
        p.arch(2165,446,2295,FLOOR,(56,56,80))
        p.arch(2171,452,2289,FLOOR,(34,39,58))
        p.line([(2168,FLOOR-4),(2168,515),(2180,474),(2205,451)],3,STONE_MID)
        # Columns with shallow flutes, restrained bronze bands, and carved
        # capitals; the side shading belongs to the column itself.
        for x in (x0,x1-40):
            outline(p,[(x+2,437),(x+38,437),(x+35,FLOOR-22),(x+5,FLOOR-22)],STONE,STONE_SHADE,1.4)
            p.poly([(x+26,439),(x+38,437),(x+35,FLOOR-22),(x+26,FLOOR-22)],STONE_MID)
            p.rect(x+7,442,x+11,FLOOR-24,STONE_LIGHT)
            for dx in (13,20,27):
                p.rect(x+dx,444,x+dx+2,FLOOR-28,STONE_SHADE)
                p.rect(x+dx+2,444,x+dx+3.4,FLOOR-28,STONE_LIGHT)
            for yy, h, inset in ((426,9,-4),(435,9,0),(FLOOR-22,9,-1),(FLOOR-13,8,-6)):
                _moulding(p,x+inset,x+40-inset,yy,h)
            p.rect(x+3,441,x+37,444,BRONZE)
        # Navy frieze with gold trim; the triangular pediment is the same
        # civic motif used on the planter and lantern banners.
        _moulding(p,x0-10,x1+10,409,21)
        p.rect(x0-6,416,x1+6,423,NAVY)
        p.line([(x0-3,416),(x1+3,416)],1.5,GOLD)
        outline(p,[(x0-14,409),(2230,359),(x1+14,409)],STONE_LIGHT,STONE_SHADE,2)
        outline(p,[(x0+9,404),(2230,369),(x1-9,404)],STONE,STONE_MID,1)
        p.line([(x0-6,405),(2230,363),(x1+6,405)],1.8,(255,247,237))
        p.ellipse(2230,390,17,14,BRONZE_DARK)
        p.ellipse(2230,390,14,11,NAVY)
        triangle(p,2230,390,9,GOLD_LIGHT)
        for x in (x0+20,x1-20):
            _plaza_banner(p,x,458,548,25,NAVY)
        # Ground-level threshold only, with no invented collision step.
        p.rect(x0-8,FLOOR-6,x1+8,FLOOR,STONE_MID)
        p.line([(x0-8,FLOOR-6),(x1+8,FLOOR-6)],1.5,STONE_LIGHT)
    paint_layer(c,draw)


PIECES: dict[str, Piece] = {
    "authority_clock_arcade": Piece((0, 140, 700, 640), clock_arcade),
    "authority_blossom_tree": Piece((780, 160, 1640, 640), blossom_tree),
    "authority_bench": Piece(BENCH_FRAME, plaza_bench, traits=("furniture", "bench")),
    "authority_lamp_post": Piece(LAMP_FRAME, plaza_lamp, traits=("fixture", "lamp")),
    "authority_banner_lamp_post": Piece(BANNER_LAMP_FRAME, plaza_banner_lamp, traits=("fixture", "lamp")),
    "authority_notice_board": Piece((1610, 420, 2030, 640), notice_board),
    "authority_manifest_portico": Piece((2100, 350, 2360, 640), manifest_portico),
}

TARGETS = targets(PIECES, PAL)
