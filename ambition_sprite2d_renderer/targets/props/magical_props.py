"""The rest of the Magical dimension's first rooms (Mary-O's): the gate
garden, the Starless Hollow under it, the dune road out of town.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py`:

- `magical_gate_garden` (ground y 640; the star steps, one-way, at y 512 x
  960..1120 and y 416 x 1180..1308; the hatch's hole x 1376..1440):
  `garden_hill_low`, `garden_hill_high`, a round hill under each step, its
  flat top the step; `garden_hatch`, the hatch's boards over the hole and its
  lid propped open; `garden_star_tree`, a round tree whose fruit are stars;
  `garden_beds`, star flowers by the arrival; `garden_pipe`, Mary-O's
  front door: a pink pipe in the grass, her name on a plate, a mat.
- `magical_starless_hollow` (floor y 576, roof y 64; the shafts x 352..416
  and 2624..2688): where the stars go when nobody is looking, and sleep.
  `hollow_star_heap`, `hollow_star_heap_east`, stars asleep in a heap;
  `hollow_shaft_light_west`, `hollow_shaft_light_east`, the day falling down
  each shaft; `hollow_star_roots`, stars stuck in the roof like roots.
- `magical_stardune_road` (ground y 640; the dunes, one-way, at y 528 x
  1200..1392, y 448 x 1500..1692, y 512 x 2200..2456): `road_dunes`,
  `road_dune_far`, a dune under each; `road_cart`, a star cart left on the
  road, a wheel off, its stars spilled; `road_lamp`, the last star lamp,
  bent, the void's ink climbing it.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .magical_square_props import CREAM, GOLD, GOLD_DARK, INK, LILAC, LILAC_DARK, MINT, MINT_DARK, PINK, PINK_DARK, PINK_LIGHT, WOOD, star, rounded_panel, curved_path

FLOOR = 640
HOLLOW_FLOOR, HOLLOW_ROOF = 576, 64
STEP_LOW = (960, 1120, 512)
STEP_HIGH = (1180, 1308, 416)
HATCH = (1376, 1440)
TREE_X = 1720
SHAFT_WEST, SHAFT_EAST = (352, 416), (2624, 2688)
HEAP_X, HEAP_EAST_X = 1250, 2300
HOLLOW_RIB = ((1016, 512), (1088, 512), (1136, 500), (1192, 476),
              (1248, 452), (1304, 442), (1348, 442))
DUNE_A, DUNE_B, DUNE_C = (1200, 1392, 528), (1500, 1692, 448), (2200, 2456, 512)
CART_X = 520
LAMP_X = 2940
PAL = {"stone": LILAC, "stone_light": CREAM, "dark": INK, "lamp": GOLD}

WOOD_DARK = scale(WOOD, 0.75)
STAR_ASLEEP = (232, 214, 150)
STAR_ASLEEP_DARK = (176, 160, 110)
SAND = (240, 204, 170)
SAND_DARK = (214, 168, 140)
SAND_LIGHT = (252, 230, 204)
VOID = (40, 18, 60)
VOID_GLOSS = (110, 70, 150)


def slope(x_top, x_foot, top, n=14, s_curve=False):
    """The points of a side from a walk's end at `top` down to the ground at
    `x_foot`: a hill's round shoulder (a quarter ellipse), or a dune's S
    (`s_curve`: round over the top, easing out at the foot)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        if s_curve:
            u = t * t * (3 - 2 * t)
            pts.append((x_top + (x_foot - x_top) * t, top + (FLOOR - top) * u))
        else:
            a = t * math.pi / 2
            pts.append((x_top + (x_foot - x_top) * math.sin(a), top + (FLOOR - top) * (1 - math.cos(a))))
    return pts


def mound(x0, x1, top, flare, s_curve=False):
    """A flat-topped mound: its top `x0..x1` at `top`, its feet `flare` out."""
    return [*slope(x0, x0 - flare, top, s_curve=s_curve)[::-1], *slope(x1, x1 + flare, top, s_curve=s_curve)]


def hill(c, x0, x1, top, body, cap, dots):
    """A soft, grassy hill with its original flat walking surface."""
    flare = min(60, (FLOOR - top) * 0.4)
    outline = mound(x0, x1, top, flare)
    land = c.mask(lambda p: p.poly(outline))
    h = FLOOR - top
    edge = mix(body, dots, 0.74)
    # One consistent side-view contour, no extruded side strip.
    c.put(land, body)
    c.put(land * c.mask(lambda p: p.line(outline, 5.0)), edge)
    # A darker band of earth where the hill meets the ground.
    c.put(land * c.mask(box(x0-flare, FLOOR-11, x1+flare, FLOOR)), mix(body, dots, 0.40))
    # The grassy lip conforms to the actual shoulders. Its flat upper edge
    # remains at the authored platform, with a softly scalloped lower edge.
    grass = c.mask(lambda p: (p.rect(x0-flare, top, x1+flare, top+17),
                              [p.ellipse(x, top+17, 10, 6+(i%3)*2) for i,x in enumerate(range(int(x0-flare), int(x1+flare)+1, 14))]))
    c.put(land * grass, MINT_DARK)
    soft_grass = c.mask(lambda p: (p.rect(x0-flare, top, x1+flare, top+13),
                                   [p.ellipse(x, top+13, 10, 6+(i%3)*2) for i,x in enumerate(range(int(x0-flare), int(x1+flare)+1, 14))]))
    c.put(land * soft_grass, cap)
    c.put(c.mask(box(x0, top-2, x1, top+2)), mix(cap, CREAM, 0.55))
    # Clusters of short grass marks and a few light clover leaves, rather
    # than a row of identical dots. Keep these inside the grass band.
    blades = [(x0+12+i*27, top+8+(i%2)*3) for i in range(max(1,int((x1-x0-18)/27)))]
    c.put(land * c.mask(lambda p: [p.line([(x-3,y-2),(x,y+3),(x+4,y-3)], 1.5) for x,y in blades]), MINT_DARK, 0.9)
    # Small rounded stones and little carved star/flower-like flecks. Batch
    # the masks to keep large hill renders economical.
    marks = []
    for row in range(1 if h < 160 else 3):
        for j in range(3):
            x = x0 + (x1-x0)*(j+0.5)/3 + (row%2)*12-6
            y = top + 49 + row*52 + (j%2)*17
            if y < FLOOR-23:
                marks.append((x,y, 5+(j+row)%3))
    c.put(land * c.mask(lambda p: [p.ellipse(x,y,r,r*0.65) for x,y,r in marks]), mix(body, dots, 0.68))
    c.put(land * c.mask(lambda p: [p.ellipse(x-1,y-1,r*0.55,r*0.28) for x,y,r in marks]), mix(body, CREAM, 0.42))
    flowers = [(x0+21, FLOOR-24), (x1-26, FLOOR-35)]
    if h > 160:
        flowers += [(x0+30,top+103),(x1-27,top+142)]
    c.put(land * c.mask(lambda p: [p.ellipse(x+dx,y+dy,3.4) for x,y in flowers for dx,dy in ((0,-4),(-4,0),(4,0),(0,4))]), mix(body, CREAM, 0.50))
    c.put(land * c.mask(lambda p: [p.ellipse(x,y,2.4) for x,y in flowers]), dots, 0.8)


def flower(c, x, y, colour, r=7):
    c.put(c.mask(lambda p: p.line([(x, y), (x, FLOOR)], 2)), MINT_DARK)
    star(c, x, y, r, colour, 0.5)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.3)), CREAM)


def hill_low(c, k):
    x0, x1, top = STEP_LOW
    hill(c, x0, x1, top, PINK, MINT, PINK_DARK)


def hill_high(c, k):
    x0, x1, top = STEP_HIGH
    hill(c, x0, x1, top, LILAC, MINT, LILAC_DARK)
    flower(c, x1 + 40, FLOOR - 12, GOLD)


def moon_step(c, _kit):
    """Draw a floating stone. Put its walking surface at y 4."""
    stone = c.mask(lambda p: p.poly([
        (2, 4), (82, 4), (78, 15), (67, 23), (55, 27), (35, 28),
        (20, 24), (8, 15),
    ]))
    c.put(stone, LILAC_DARK)
    c.put(stone * c.mask(lambda p: p.poly([
        (4, 4), (79, 4), (65, 14), (41, 18), (20, 14),
    ])), LILAC)
    c.put(c.mask(box(2, 4, 82, 7)), CREAM)
    star(c, 42, 16, 6.5, GOLD, 0.2)
    c.put(c.mask(lambda p: [p.ellipse(x, 14, 1.8) for x in (27, 57)]), MINT)


def hatch(c, k):
    x0, x1 = HATCH
    f = FLOOR
    # The original one-way walking surface is still exactly at f. The
    # horizontal slats, stone jambs and propped lid read as one assembly.
    c.put(c.mask(box(x0-4, f, x1+4, f+10)), WOOD_DARK)
    c.put(c.mask(box(x0-2, f+1, x1+2, f+7)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, f+1, x+1.4, f+9) for x in range(x0+10,x1,12)]), WOOD_DARK)
    c.put(c.mask(box(x0-3,f,x1+3,f+1.5)), mix(WOOD, CREAM, 0.6))
    c.put(c.mask(lambda p: [p.ellipse(x,f+5,1.1) for x in (x0+3,x1-3)]), INK)
    # Carved masonry curb, visible hinge and iron fittings.
    for a,b in ((x0-22,x0-2),(x1+2,x1+22)):
        c.put(c.mask(lambda p: p.poly([(a,f),(a,f-11),(a+3,f-15),(b-3,f-15),(b,f-11),(b,f)])), LILAC_DARK)
        c.put(c.mask(box(a+2,f-11,b-2,f-2)), CREAM)
        c.put(c.mask(box(a+4,f-13,b-4,f-11)), (255,255,244))
        c.put(c.mask(lambda p: p.line([(a+5,f-5),(b-5,f-5)],1.4)), mix(CREAM,LILAC_DARK,0.5))
    # Flat face of the raised lid, seen in the plane of the room.
    lid = [(x0-23,f-14),(x0-3,f-23),(x0-41,f-88),(x0-62,f-77)]
    c.put(c.mask(lambda p: p.poly(lid)), INK)
    c.put(c.mask(lambda p: p.poly([(x0-23,f-18),(x0-7,f-24),(x0-42,f-84),(x0-58,f-76)])), WOOD)
    c.put(c.mask(lambda p: p.line([(x0-50,f-79),(x0-15,f-23)],1.5)), mix(WOOD, CREAM, 0.50))
    c.put(c.mask(lambda p: p.line([(x0-44,f-81),(x0-9,f-25)],1.2)), WOOD_DARK)
    # End bands, rivets, and a star-shaped brass escutcheon.
    bands = [[(x0-58,f-75),(x0-41,f-83)],[(x0-25,f-23),(x0-9,f-31)]]
    c.put(c.mask(lambda p: [p.line(b,4.4) for b in bands]), GOLD_DARK)
    c.put(c.mask(lambda p: [p.line(b,2.0) for b in bands]), GOLD)
    c.put(c.mask(lambda p: [p.ellipse(x,y,1.3) for x,y in ((x0-54,f-77),(x0-43,f-82),(x0-23,f-24),(x0-12,f-30))]), INK)
    star(c,x0-33,f-52,10,GOLD_DARK)
    star(c,x0-33,f-52,7.5,GOLD)
    c.put(c.mask(lambda p: p.ring(x0-42,f-68,3.5,1.8)), INK)
    c.put(c.mask(lambda p: (p.rect(x0-20,f-19,x0-8,f-14),p.ellipse(x0-14,f-17,5,3.4))), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x0-14,f-18,3,1.5)), GOLD)


def star_tree(c, k):
    x, f = TREE_X, FLOOR
    def xy(u,v):
        return x+u, f+v

    def poly(p, pts):
        p.poly([xy(u,v) for u,v in pts])

    def line(p, pts, width):
        p.line([xy(u,v) for u,v in pts],width)

    # Pink bark and visible branches, with flared roots instead of a thin
    # straight triangle. The trunk remains centred on the old floor anchor.
    bark_edge = mix(PINK_DARK, INK, 0.43)
    trunk = [(-42,0),(-24,-14),(-17,-56),(-15,-116),(-22,-167),(-49,-201),(-87,-228),(-76,-240),(-31,-215),(-7,-181),(7,-215),(29,-253),(43,-244),(25,-197),(20,-168),(53,-195),(89,-214),(98,-202),(55,-176),(22,-138),(17,-70),(22,-22),(42,0)]
    c.put(c.mask(lambda p: poly(p,trunk)), bark_edge)
    inside = [(-31,0),(-18,-14),(-11,-60),(-9,-115),(-16,-168),(-44,-206),(-78,-229),(-75,-233),(-28,-209),(-6,-171),(12,-216),(32,-244),(36,-242),(20,-197),(13,-160),(55,-190),(89,-209),(91,-204),(51,-179),(16,-140),(10,-70),(16,-20),(31,0)]
    c.put(c.mask(lambda p: poly(p,inside)), PINK_DARK)
    c.put(c.mask(lambda p: line(p,[(-14,-5),(-5,-35),(-4,-96),(-8,-139),(-19,-169)],5.5)), PINK)
    c.put(c.mask(lambda p: [line(p,pts,w) for pts,w in [([(8,-29),(3,-59),(7,-84)],2.5),([(-9,-112),(-3,-125),(-6,-143)],2.5),([(16,-158),(32,-180),(45,-188)],3),([(-24,-193),(-39,-208),(-57,-219)],3)]]), bark_edge,0.8)
    c.put(c.mask(lambda p: p.ellipse(*xy(-3,-77),6,10)), bark_edge)
    c.put(c.mask(lambda p: p.ellipse(*xy(-4,-78),2.5,5)), PINK)
    # A single connected, irregular crown. Offset leaf lobes overlap to
    # form organic foliage rather than a group of separate circular discs.
    lobes = [(0,-269,75,72),(-111,-250,57,62),(-83,-302,61,60),(-34,-337,60,53),(31,-337,69,57),(85,-300,60,61),(119,-246,49,60),(67,-214,66,58),(7,-212,64,55),(-59,-217,64,54)]
    canopy = c.mask(lambda p: [p.ellipse(*xy(u,v),rx,ry) for u,v,rx,ry in lobes])
    c.put(canopy, MINT_DARK)
    c.put(c.mask(lambda p: [p.ellipse(*xy(u,v-2),rx-4.5,ry-4.5) for u,v,rx,ry in lobes]), MINT)
    # Scalloped leaf clusters, in a subtle second foliage colour. Each is
    # drawn from a tapered leaf contour rather than a circular shine spot.
    light = mix(MINT, CREAM, 0.40)
    shade = mix(MINT,MINT_DARK,0.55)
    def leaf(p,u,v,angle,length,width):
        a=math.radians(angle)
        def local(t,b):
            return (u+t*math.cos(a)-b*math.sin(a),v+t*math.sin(a)+b*math.cos(a))
        pts=[local(-length/2,0),local(-length*.23,-width*.48),local(length*.14,-width*.52),local(length/2,0),local(length*.18,width*.47),local(-length*.2,width*.48)]
        poly(p,pts)
    clusters=[(-120,-275),(-80,-324),(-29,-354),(43,-357),(91,-310),(133,-255),(-87,-220),(-28,-237),(26,-279),(81,-227)]
    light_leaves=[(u+du,v+dv,a,l,w) for u,v in clusters for du,dv,a,l,w in ((-8,-2,-55,28,12),(6,-7,-15,26,11),(7,8,45,21,10))]
    c.put(canopy*c.mask(lambda p: [leaf(p,*args) for args in light_leaves]), light,0.85)
    shadow_leaves=[(-124,-231,25,24,10),(-45,-279,-60,28,12),(8,-321,45,24,11),(104,-268,-35,26,12),(38,-191,25,23,10),(-47,-183,48,26,11)]
    c.put(canopy*c.mask(lambda p: [leaf(p,*args) for args in shadow_leaves]),shade)
    # The stars are fruit, hanging from little stems, with a thick golden
    # contour and an inset highlight. A fallen fruit still rests by the foot.
    fruits = [(-126,-260,15),(-67,-310,14),(-9,-336,16),(61,-316,15),(120,-245,14),(-53,-230,15),(23,-248,18),(75,-195,14),(-5,-181,13)]
    c.put(canopy*c.mask(lambda p: [line(p,[(u+2,v-r-11),(u-1,v-r-4),(u,v-r+2)],2.8) for u,v,r in fruits]),MINT_DARK)
    for u,v,r in fruits + [(69,-13,12)]:
        star(c,x+u,f+v,r,GOLD_DARK,0.53)
        star(c,x+u,f+v-0.6,r*0.79,GOLD,0.53)
        c.put(c.mask(lambda p: p.ellipse(*xy(u-2.3,v-3.4),r*0.17,r*0.10)),CREAM)


def beds(c,k):
    """A little cottage garden, with flowers growing in a painted planter."""
    f=FLOOR; edge=mix(WOOD_DARK,INK,.28)
    c.put(c.mask(lambda p:p.poly([(58,f),(62,f-14),(75,f-22),(293,f-22),(306,f-14),(308,f)])),edge)
    c.put(c.mask(box(64,f-16,302,f)),WOOD)
    c.put(c.mask(box(65,f-18,301,f-12)),mix(WOOD_DARK,INK,.25))
    # A varied planting arrangement, including shorter flowers in front.
    for i,(x,h,dx,r) in enumerate([(78,35,-3,7),(102,47,1,10),(127,38,5,8),(151,48,-2,9),
                                  (177,35,0,7),(198,45,4,9),(221,32,-5,7),(245,47,1,10),(273,37,2,8),(289,30,2,6)]):
        y=f-h; tip=(x+dx,y)
        stem=curved_path([(x,f-13),(x-dx*.25,f-24),tip])
        c.put(c.mask(lambda p:p.line(stem,3)),mix(MINT_DARK,INK,.38))
        c.put(c.mask(lambda p:p.line(stem,1.5)),MINT_DARK)
        for side,yy in ((-1,f-24),(1,f-29)):
            if yy<y+5: continue
            a=(x,yy); b=(x+side*(10+i%3),yy-8)
            q=curved_path([a,(x+side*4,yy-9),b,(x+side*10,yy-1),a])
            c.put(c.mask(lambda p:p.poly(q)),mix(MINT_DARK,INK,.24))
            c.put(c.mask(lambda p:p.line([a,b],1.4)),MINT)
        col=(GOLD,PINK_LIGHT,LILAC)[i%3]
        star(c,*tip,r+1.2,mix(col,INK,.45),.52)
        star(c,*tip,r,col,.52)
        c.put(c.mask(lambda p:p.ellipse(*tip,r*.31)),mix(col,GOLD_DARK,.58))
        c.put(c.mask(lambda p:p.ellipse(tip[0]-.7,tip[1]-.8,r*.20)),CREAM)
    # Painted cottage fence: wide, gently rounded pickets and two rails.
    trim=mix(CREAM,LILAC,.25); stroke=mix(CREAM,INK,.38)
    for yy in (f-15,f-5):
        c.put(c.mask(box(61,yy,305,yy+4)),stroke)
        c.put(c.mask(box(62,yy,304,yy+2)),trim)
    for x in range(66,306,26):
        q=curved_path([(x-3,f-26),(x+1,f-30),(x+5,f-26)])+[(x+5,f),(x-3,f)]
        c.put(c.mask(lambda p:p.poly(q)),stroke)
        c.put(c.mask(box(x-1,f-25,x+3,f)),CREAM)
        for yy in (f-13,f-4): c.put(c.mask(lambda p:p.ellipse(x+1,yy,1.1)),WOOD_DARK)


def asleep(c,x,y,r,tilt=0.0,light=.25,t=0.0):
    """A sleepy, rounded star. Facial features rotate with its body. It
    breathes with the loop time `t`: only a piece with frames shows it."""
    full=r
    breath=.5+.5*math.sin(math.tau*t+x*.7)
    y-=r*.03*breath; r*=.97+.045*breath
    ct,st=math.cos(tilt),math.sin(tilt)
    def xy(u,v): return (x+r*(ct*u-st*v),y+r*(st*u+ct*v))
    # Round the ten tips/valleys by cutting back each corner, then sampling
    # a quadratic curve through the corner. This keeps the star's silhouette.
    v=[(math.cos(-math.pi/2+i*math.pi/5)*(1 if i%2==0 else .56),
        math.sin(-math.pi/2+i*math.pi/5)*(1 if i%2==0 else .50)) for i in range(10)]
    pts=[]
    for i,q in enumerate(v):
        a,b=v[i-1],v[(i+1)%len(v)]
        k=.27 if i%2==0 else .21
        l=(q[0]+k*(a[0]-q[0]),q[1]+k*(a[1]-q[1]))
        h=(q[0]+k*(b[0]-q[0]),q[1]+k*(b[1]-q[1]))
        for j in range(6):
            t=j/5
            pts.append(((1-t)**2*l[0]+2*t*(1-t)*q[0]+t*t*h[0],(1-t)**2*l[1]+2*t*(1-t)*q[1]+t*t*h[1]))
    if light>0:
        c.put(c.mask(lambda p:p.ellipse(x,y,r*1.22),blur=r*.25),GOLD,light*.66)
    c.put(c.mask(lambda p:p.poly([xy(u,v) for u,v in pts])),mix(STAR_ASLEEP_DARK,INK,.32))
    face=c.mask(lambda p:p.poly([xy(u*.93,v*.93) for u,v in pts]))
    c.paint(face,c.ramp([(y-r,mix(STAR_ASLEEP,CREAM,.46)),(y-r*.15,STAR_ASLEEP),(y+r,mix(STAR_ASLEEP,STAR_ASLEEP_DARK,.45))]))
    # Soft, broad material highlight in the upper arm and forehead.
    q=[xy(-.63,-.26),xy(-.29,-.32),xy(-.13,-.57),xy(0,-.78),xy(.10,-.55)]
    c.put(face*c.mask(lambda p:p.line(q,max(.8,r*.075))),CREAM,.67)
    c.put(face*c.mask(lambda p:p.ellipse(*xy(-.16,-.20),r*.13,r*.07)),CREAM,.32)
    for ex in (-.22,.22):
        arc=[xy(ex+u,-.015+.085*math.sin(math.pi*(u+.13)/.26)) for u in (-.13,-.09,-.045,0,.045,.09,.13)]
        c.put(c.mask(lambda p:p.line(arc,max(.9,r*.058))),INK)
        # A tiny outward lash on the larger sleeping stars.
        if full>=20:
            side=-1 if ex<0 else 1
            c.put(c.mask(lambda p:p.line([xy(ex+side*.12,.005),xy(ex+side*.16,-.04)],max(.75,r*.035))),INK)
    if tilt>.08 and full>=19:
        c.put(c.mask(lambda p:p.ellipse(*xy(0,.25),r*.065,r*.077)),INK,.85)
        c.put(c.mask(lambda p:p.ellipse(*xy(0,.28),r*.036,r*.025)),PINK_DARK,.75)
    else:
        c.put(c.mask(lambda p:p.line([xy(-.08,.23),xy(-.03,.27),xy(.03,.27),xy(.08,.23)],max(.7,r*.045))),INK,.85)
    c.put(face*c.mask(lambda p:[p.ellipse(*xy(u,.16),max(1,r*.085),max(.7,r*.055)) for u in (-.36,.36)]),PINK_DARK,.38)


def zzz(c, x, y, s, t):
    """Three letters go up one after the other and fade."""
    for i in range(3):
        u = (t + i / 3) % 1
        dx, dy, w = 20 * u + 2 * math.sin(math.tau * u), 4 - 32 * u, s * (1 - .45 * u)
        c.put(c.mask(lambda p: p.line([(x + dx, y + dy), (x + dx + w, y + dy), (x + dx, y + dy + w), (x + dx + w, y + dy + w)], 1.4)), CREAM, .75 * min(1, u * 5) * min(1, (1 - u) * 3))


def heap(c, cx, n_back, seed, t):
    """Resting stars lean into one another instead of forming a grid."""
    f=HOLLOW_FLOOR
    if n_back >= 7:
        back=[(-39,43,30,-.43),(8,65,39,.12),(49,43,30,.36)]
        front=[(-83,22,-.33),(-45,24,.13),(-2,28,-.18),(39,25,.34),(78,21,.13)]
    else:
        back=[(-25,57,37,-.18),(34,43,31,.38)]
        front=[(-72,23,.15),(-32,24,-.27),(9,27,.11),(54,24,-.12)]
    # The back row is intentionally partly hidden. The upper stars rest on
    # the lower row, rather than each maintaining a separate air gap.
    for dx,dy,r,tilt in back: asleep(c,cx+dx,f-dy,r,tilt,light=.10,t=t)
    for dx,r,tilt in front:
        extent=max(math.sin(-math.pi/2+i*math.pi/5+tilt)*(1 if i%2==0 else .56) for i in range(10))
        asleep(c,cx+dx,f-r*extent*.94,r,tilt,light=.08,t=t)
    zzz(c,cx+34+seed%3,f-111,11,t)


def star_heap(c, k, t):
    heap(c, HEAP_X, 7, 3, t)


def star_heap_east(c, k, t):
    heap(c, HEAP_EAST_X, 5, 11, t)


def hollow_rib(c, _kit):
    """Draw the stone ramp above the sleeping stars."""
    floor = HOLLOW_FLOOR
    foot = [(1026, 518), (1052, 518), (1049, 541), (1058, floor),
            (1018, floor), (1030, 549)]
    support = [(1324, 447), (1348, 442), (1345, 489), (1338, 523),
               (1345, 552), (1358, floor), (1321, floor), (1329, 551),
               (1324, 526), (1313, 497)]
    c.put(c.mask(lambda p: (p.poly(foot), p.poly(support))), scale(VOID_GLOSS, 0.65))
    underside = [(x, min(floor, y + 12 + i % 3 * 4)) for i, (x, y) in enumerate(HOLLOW_RIB)]
    c.put(c.mask(lambda p: p.poly([*HOLLOW_RIB, *reversed(underside)])), VOID_GLOSS)
    c.put(c.mask(lambda p: p.line(HOLLOW_RIB, 2.8)), LILAC)
    c.put(c.mask(lambda p: [
        p.line([(x, y + 5), (x + 6, y + 14)], 1.3) for x, y in HOLLOW_RIB[2:-1]
    ]), scale(VOID_GLOSS, 0.72))


def shaft_light(c, x0, x1):
    top, f = HOLLOW_ROOF, HOLLOW_FLOOR
    cx = (x0 + x1) / 2
    # The day comes down the shaft and spreads a little as it falls.
    c.put(c.mask(lambda p: p.poly([(x0, 0), (x1, 0), (x1 + 40, f), (x0 - 40, f)]), blur=18), PINK_LIGHT, 0.16)
    c.put(c.mask(lambda p: p.poly([(x0 + 14, 0), (x1 - 14, 0), (x1 + 10, f), (x0 - 10, f)]), blur=10), CREAM, 0.12)
    c.put(c.mask(lambda p: p.ellipse(cx, f, 90, 10), blur=6), CREAM, 0.3)
    # The shaft's stone lip, where the roof breaks.
    for a, b in ((x0 - 18, x0), (x1, x1 + 18)):
        c.put(c.mask(box(a, top - 8, b, top + 6)), LILAC_DARK)
        c.put(c.mask(box(a, top - 8, b, top - 4)), LILAC)


def shaft_light_west(c, k):
    shaft_light(c, *SHAFT_WEST)


def shaft_light_east(c, k):
    shaft_light(c, *SHAFT_EAST)


ROOTS = (700, 2420)


def star_roots(c,k):
    """Clusters of branching roots, carrying little dangling star fruit."""
    top=HOLLOW_ROOF; x0,x1=ROOTS
    rng=c.rand('roots_v2')
    thick=[]; fine=[]; shine=[]; buds=[]; fruit=[]
    # Alternate gaps and clusters. Several offshoots grow out of each main
    # root, avoiding the evenly spaced, disconnected vertical marks.
    x=x0+22; i=0
    while x<x1-28:
        length=rng.randint(36,88); dx=rng.uniform(-18,18)
        q=curved_path([(x,top),(x+dx*.12,top+length*.22),(x+dx*.8,top+length*.58),(x+dx,top+length)])
        thick.append(q); shine.append([(a-1,b) for a,b in q[:15]])
        for j,side in ((7,-1),(13,1),(18,-1)):
            if j>=len(q)-3: continue
            bx,by=q[j]; h=rng.uniform(10,21); span=side*rng.uniform(8,20)
            branch=curved_path([(bx,by),(bx+span*.35,by+h*.30),(bx+span,by+h)])
            fine.append(branch)
            if i%3==0 and j==13: buds.append(branch[-1])
        ex,ey=q[-1]
        if i%3!=1: fruit.append((ex,ey+7.5,8+i%4,.15*(i%3-1)))
        else: buds.append((ex,ey))
        x+=rng.randint(70,116); i+=1
    c.put(c.mask(lambda p:[p.line(q,6.0) for q in thick]),mix(LILAC_DARK,INK,.52))
    c.put(c.mask(lambda p:[p.line(q,3.2) for q in thick]),LILAC_DARK)
    c.put(c.mask(lambda p:[p.line(q,1.1) for q in shine]),LILAC,.8)
    c.put(c.mask(lambda p:[p.line(q,2.3) for q in fine]),mix(LILAC_DARK,INK,.22))
    c.put(c.mask(lambda p:[p.ellipse(x,y,3.3) for x,y in buds]),GOLD_DARK)
    c.put(c.mask(lambda p:[p.ellipse(x-.6,y-.8,1.7) for x,y in buds]),CREAM)
    for x,y,r,_ in fruit: star(c,x,y,r+1.4,mix(GOLD_DARK,INK,.45)); star(c,x,y,r,GOLD); star(c,x-.8,y-1,r*.5,CREAM)


def dune(c,x0,x1,top):
    """Wind-shaped sand, with no pseudo-extruded side face."""
    w=x1-x0; flare=110; h=FLOOR-top
    pts=mound(x0,x1,top,flare,True)
    land=c.mask(lambda p:p.poly(pts))
    c.paint(land,c.ramp([(top,SAND_LIGHT),(top+19,SAND),(FLOOR,mix(SAND,SAND_DARK,.50))]))
    # Broad, overlapping curving strata are tonal bands in the sand itself.
    # Their shape follows the wind, not the right edge of the collision box.
    for j,(frac,offset,amplitude) in enumerate(((.28,-9,10),(.56,7,13),(.79,-14,8))):
        y=top+h*frac
        a=x0-flare; b=x1+flare
        q=[(a+(b-a)*i/48,y+amplitude*math.sin(i*math.tau/48+offset*.06)+3*math.sin(i*math.tau/21+j)) for i in range(49)]
        band=q+[(b,FLOOR),(a,FLOOR)]
        c.put(land*c.mask(lambda p:p.poly(band)),SAND_DARK,.10 if j<2 else .13)
        c.put(land*c.mask(lambda p:p.line(q,1.8)),SAND_DARK,.65)
        c.put(land*c.mask(lambda p:p.line([(x,y-2.5) for x,y in q],1.2)),SAND_LIGHT,.65)
    c.put(land*c.mask(lambda p:p.line(pts,2.3)),mix(SAND_DARK,INK,.15),.72)
    c.put(c.mask(box(x0,top,x1,top+2.5)),CREAM,.92)
    rng=c.rand('sand_clusters',x0)
    dots=[]; crescents=[]
    for j in range(19):
        x=rng.uniform(x0-60,x1+60); y=rng.uniform(top+16,FLOOR-10)
        for i in range(4): dots.append((x+rng.uniform(-13,13),y+rng.uniform(-6,6),rng.uniform(.7,1.6)))
        if j%3==0:
            crescents.append([(x-8,y),(x-2,y+1.7),(x+5,y+1),(x+11,y-1)])
    c.put(land*c.mask(lambda p:[p.ellipse(x,y,r,r*.60) for x,y,r in dots]),SAND_DARK,.56)
    c.put(land*c.mask(lambda p:[p.line(q,1.2) for q in crescents]),SAND_LIGHT,.82)
    # Tiny golden star fragments partly embedded in the face of the dune.
    for x,y,r in ((x0+w*.72,top+43,5),(x0+w*.22,FLOOR-19,4.2)):
        star(c,x,y,r,GOLD_DARK,.48); star(c,x,y-.6,r*.72,GOLD,.48)


def dunes(c, k):
    dune(c, *DUNE_A)
    dune(c, *DUNE_B)


def spring_crates(c, _kit):
    """Draw the cargo step below the star spring."""
    bottom = FLOOR
    c.put(c.mask(box(784, 576, 872, bottom)), WOOD_DARK)
    for x0, x1 in ((784, 831), (832, 872)):
        c.put(c.mask(box(x0 + 2, 580, x1 - 2, bottom - 4)), WOOD)
        c.put(c.mask(lambda p: [
            p.line([(x0 + 4, y), (x1 - 4, y)], 1.2) for y in (589, 604, 620)
        ]), WOOD_DARK)
        c.put(c.mask(lambda p: p.line([(x0 + 5, 586), (x1 - 6, bottom - 7)], 5)), SAND_DARK)
    c.put(c.mask(box(784, 576, 872, 579)), SAND_LIGHT)
    star(c, 851, 604, 9, GOLD)


def dune_far(c, k):
    dune(c, *DUNE_C)


def cart(c,k,t):
    """A broken pink star wagon, with one attached and one detached wheel."""
    x,f=CART_X,FLOOR
    edge=mix(PINK_DARK,INK,.52)
    # The underside and the still-attached towing shaft follow the tipped bed.
    c.put(c.mask(lambda p:p.line([(x-68,f-43),(x-128,f-6)],6)),INK)
    c.put(c.mask(lambda p:p.line([(x-68,f-43),(x-128,f-6)],3.2)),WOOD)
    c.put(c.mask(lambda p:p.line([(x-62,f-26),(x+55,f-7)],6)),WOOD_DARK)
    c.put(c.mask(lambda p:p.line([(x-46,f-24),(x+32,f-11),(x+53,f-15)],4)),INK)
    c.put(c.mask(lambda p:p.line([(x+40,f-15),(x+53,f-15),(x+60,f-9)],2.6)),WOOD)
    # The load sits behind the side boards, not floating above the wagon.
    for dx,dy,r,lean in ((-42,-59,17,-.23),(-16,-67,19,.16),(8,-54,17,-.20),(35,-45,16,.30)):
        asleep(c,x+dx,f+dy,r,lean,light=.10,t=t)
    pts=[(x-74,f-53),(x+66,f-30),(x+59,f-7),(x-70,f-29)]
    bed=c.mask(lambda p:p.poly(pts)); c.put(bed,edge)
    c.put(c.mask(lambda p:p.poly([(x-70,f-49),(x+62,f-28),(x+56,f-11),(x-67,f-32)])),PINK)
    for s in (.34,.67):
        c.put(c.mask(lambda p:p.line([(x-71,f-51+22*s),(x+64,f-29+19*s)],1.8)),PINK_DARK)
        c.put(c.mask(lambda p:p.line([(x-69,f-49+22*s),(x+61,f-27+19*s)],1)),PINK_LIGHT,.9)
    # Weathered chipped planks, with a split at the damaged end.
    c.put(bed*c.mask(lambda p:p.line([(x+59,f-30),(x+50,f-23),(x+57,f-19),(x+47,f-9)],2.3)),edge)
    c.put(bed*c.mask(lambda p:p.line([(x+57,f-30),(x+48,f-23),(x+55,f-19)],1.2)),CREAM,.7)
    c.put(c.mask(lambda p:p.line([(x-74,f-53),(x+66,f-30)],4)),CREAM)
    for dx in (-65,55):
        y=f-52+(dx+74)*23/140
        c.put(c.mask(lambda p:p.line([(x+dx,y),(x+dx-2,y+21)],4.2)),WOOD_DARK)
        c.put(c.mask(lambda p:p.ellipse(x+dx,y+4,1.7)),GOLD)
    star(c,x+9,f-28,7,GOLD_DARK); star(c,x+9,f-29,5.4,GOLD)
    def wheel(wx,wy,r,broken=False):
        c.put(c.mask(lambda p:p.ring(wx,wy,r,5)),INK)
        c.put(c.mask(lambda p:p.ring(wx,wy,r-1.3,3.3)),WOOD_DARK)
        c.put(c.mask(lambda p:p.ring(wx,wy,r-2.2,1.5)),WOOD)
        c.put(c.mask(lambda p:p.ring(wx,wy,r-4.7,1.0)),GOLD_DARK,.82)
        spokes=[i*math.tau/8 for i in range(8) if not (broken and i==5)]
        c.put(c.mask(lambda p:[p.line([(wx,wy),(wx+(r-4)*math.cos(a),wy+(r-4)*math.sin(a))],2.8) for a in spokes]),WOOD_DARK)
        c.put(c.mask(lambda p:[p.line([(wx-.4,wy-.4),(wx+(r-5)*math.cos(a)-.4,wy+(r-5)*math.sin(a)-.4)],1.0) for a in spokes]),WOOD)
        c.put(c.mask(lambda p:p.ellipse(wx,wy,4.5)),INK)
        c.put(c.mask(lambda p:p.ellipse(wx,wy,2.8)),GOLD)
    wheel(x-40,f-22,20)
    # The other wheel is off the axle, resting on the road beside the spill.
    wheel(x+98,f-18,17,broken=True)
    for dx,dy,r,lean in ((78,-12,10,-.18),(124,-10,9,.18)):
        asleep(c,x+dx,f+dy,r,lean,light=.10,t=t)


def lamp(c,k):
    """A bent ornamental star lamp, losing its light to the Void."""
    x,f=LAMP_X,FLOOR
    pts=curved_path([(x,f-8),(x+1,f-82),(x+8,f-116),(x+24,f-149),(x+33,f-155)])
    c.put(c.mask(lambda p:p.line(pts,11)),INK)
    c.put(c.mask(lambda p:p.line(pts,7)),LILAC_DARK)
    c.put(c.mask(lambda p:p.line([(a-2,b) for a,b in pts],2.2)),LILAC)
    rounded_panel(c,x-17,f-13,x+17,f,LILAC_DARK,INK,4,2)
    rounded_panel(c,x-10,f-31,x+10,f-12,LILAC,INK,4,2)
    for y in (f-72,f-110):
        xx=x+1 if y>f-90 else x+6
        c.put(c.mask(lambda p:p.line([(xx-5,y-1),(xx+5,y+1)],3)),GOLD_DARK)
    # Scroll bracket supports a gold-trimmed star-shaped glass housing.
    c.put(c.mask(lambda p:p.line([(x+25,f-147),(x+36,f-147),(x+36,f-152)],3.4)),GOLD_DARK)
    cx,cy=x+35,f-166
    star(c,cx,cy,19,INK,.66); star(c,cx,cy,17,GOLD_DARK,.66)
    star(c,cx,cy,13.5,(152,139,158),.65)
    star(c,cx,cy,10.5,STAR_ASLEEP,.51)
    c.put(c.mask(lambda p:p.line([(cx+4,cy-12),(cx-2,cy-3),(cx+4,cy+3),(cx-1,cy+11)],1.8)),INK)
    # Missing glass stays inside the gold lantern frame. It reveals the
    # darkened interior rather than projecting beyond the damaged pane.
    pane_pts=[(cx+13.5*(1 if i%2==0 else .65)*math.cos(-math.pi/2+i*math.pi/5),
               cy+13.5*(1 if i%2==0 else .65)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)]
    pane=c.mask(lambda p:p.poly(pane_pts))
    c.put(pane*c.mask(lambda p:p.poly([(cx+4,cy+3),(cx+15,cy+7),(cx+8,cy+13),(cx+2,cy+10)])),(24,24,24))
    c.put(pane*c.mask(lambda p:p.line([(cx-9,cy-3),(cx-4,cy-8)],1.4)),CREAM,.7)
    # Connected, rounded ink pool; thin tendrils follow the bent metal.
    goo=curved_path([(x-32,f),(x-23,f-5),(x-13,f-7),(x-8,f-23),(x-4,f-41),(x-4,f-62),(x+2,f-78),(x+7,f-63),(x+6,f-42),(x+14,f-20),(x+15,f-10),(x+27,f-4),(x+32,f)])
    c.put(c.mask(lambda p:p.poly(goo)),(8,8,8))
    c.put(c.mask(lambda p:p.line(goo[3:-3],1.4)),(126,126,126),.86)
    q=curved_path([(x+1,f-66),(x+1,f-47),(x+6,f-27),(x+12,f-18)])
    c.put(c.mask(lambda p:p.line(q,1.6)),(216,216,216),.76)
    # Upper drops attach to the pole at their widest point.
    for xx,yy,rx,ry in ((x+16,f-135,4.5,7.5),(x+11,f-115,3,5)):
        c.put(c.mask(lambda p:p.ellipse(xx,yy,rx,ry)),(9,9,9))
        c.put(c.mask(lambda p:p.ellipse(xx-1,yy-2,rx*.3,ry*.32)),(185,185,185),.9)



PIPE_X = 1960


def pipe(c,k):
    """Mary-O's pink pipe: a glazed fitting with a name plate and mat."""
    x,f=PIPE_X,FLOOR; edge=mix(PINK_DARK,INK,.48)
    rounded_panel(c,x-31,f-79,x+31,f,PINK,edge,7,3)
    body=c.mask(box(x-27,f-74,x+27,f-7))
    c.paint(body,c.ramp([(f-74,PINK_LIGHT),(f-62,PINK),(f-7,mix(PINK,PINK_DARK,.28))]))
    c.put(body*c.mask(lambda p:p.line([(x-21,f-68),(x-21,f-16)],4.5)),CREAM,.45)
    # Rounded top rim and recessed mouth, square-on. The small dark band
    # reads as the pipe opening without drawing a long side plane.
    rounded_panel(c,x-39,f-97,x+39,f-70,PINK,edge,7,3)
    rounded_panel(c,x-34,f-94,x+34,f-86,mix(PINK_DARK,INK,.40),edge,3,1.4)
    c.put(c.mask(box(x-33,f-85,x+33,f-82)),PINK_LIGHT)
    c.put(c.mask(box(x-34,f-74,x+34,f-71)),PINK_DARK)
    rounded_panel(c,x-33,f-11,x+33,f,PINK_DARK,edge,4,2)
    c.put(c.mask(box(x-28,f-9,x+28,f-7)),PINK_LIGHT)
    rounded_panel(c,x-23,f-55,x+23,f-32,CREAM,GOLD_DARK,6,2.4)
    c.put(c.mask(lambda p:p.line([(x-13,f-38),(x-13,f-49),(x-7,f-43),(x-1,f-49),(x-1,f-38)],2.3)),INK)
    c.put(c.mask(lambda p:p.ring(x+9,f-43,5.4,2.1)),INK)
    for xx in (x-18,x+18): c.put(c.mask(lambda p:p.ellipse(xx,f-43,1.2)),GOLD_DARK)
    star(c,x,f-79,5.5,GOLD_DARK,.50); star(c,x,f-79,4.2,GOLD,.50)
    # A woven doormat with its own colored border and tassels.
    rounded_panel(c,x+34,f-8,x+69,f,LILAC_DARK,INK,3,1.3)
    c.put(c.mask(box(x+38,f-6,x+65,f-3)),LILAC)
    c.put(c.mask(lambda p:[p.line([(xx,f-6),(xx,f-1)],.85) for xx in range(x+36,x+68,4)]),CREAM,.50)



PIECES: Dict[str, Piece] = {
    "garden_hill_low": Piece((STEP_LOW[0] - 80, STEP_LOW[2] - 4, STEP_LOW[1] + 80, FLOOR), hill_low),
    "garden_moon_step": Piece((0, 0, 84, 32), moon_step),
    "garden_hill_high": Piece((STEP_HIGH[0] - 80, STEP_HIGH[2] - 4, STEP_HIGH[1] + 80, FLOOR), hill_high),
    "garden_hatch": Piece((HATCH[0] - 64, FLOOR - 92, HATCH[1] + 28, FLOOR + 12), hatch),
    "garden_star_tree": Piece((TREE_X - 190, FLOOR - 400, TREE_X + 190, FLOOR), star_tree),
    "garden_pipe": Piece((PIPE_X - 44, FLOOR - 100, PIPE_X + 72, FLOOR), pipe),
    "garden_beds": Piece((56, FLOOR - 60, 310, FLOOR), beds),
    "hollow_star_heap": Piece((HEAP_X - 150, HOLLOW_FLOOR - 140, HEAP_X + 150, HOLLOW_FLOOR), star_heap, px=3, frames=12, frame_ms=210, body=(1146.5, 438.25, 1347.25, 575.75)),
    "hollow_star_rib": Piece((1016, 434, 1366, HOLLOW_FLOOR), hollow_rib),
    "hollow_star_heap_east": Piece((HEAP_EAST_X - 150, HOLLOW_FLOOR - 140, HEAP_EAST_X + 150, HOLLOW_FLOOR), star_heap_east, px=3, frames=12, frame_ms=210, body=(2208.75, 438.25, 2374.5, 575.75)),
    "hollow_shaft_light_west": Piece((SHAFT_WEST[0] - 100, 0, SHAFT_WEST[1] + 100, HOLLOW_FLOOR + 12), shaft_light_west),
    "hollow_shaft_light_east": Piece((SHAFT_EAST[0] - 100, 0, SHAFT_EAST[1] + 100, HOLLOW_FLOOR + 12), shaft_light_east),
    "hollow_star_roots": Piece((ROOTS[0], HOLLOW_ROOF, ROOTS[1], HOLLOW_ROOF + 120), star_roots, body=(700, 64, 2366.5, 168)),
    "road_dunes": Piece((DUNE_A[0] - 120, DUNE_B[2] - 4, DUNE_B[1] + 120, FLOOR), dunes),
    "road_spring_crates": Piece((780, 572, 876, FLOOR), spring_crates),
    "road_dune_far": Piece((DUNE_C[0] - 120, DUNE_C[2] - 4, DUNE_C[1] + 120, FLOOR), dune_far),
    "road_cart": Piece((CART_X - 140, FLOOR - 90, CART_X + 140, FLOOR), cart, px=3, frames=12, frame_ms=210, body=(390.5, 555.75, 652.5, 639.25)),
    "road_lamp": Piece((LAMP_X - 40, FLOOR - 190, LAMP_X + 60, FLOOR), lamp),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]

# Reuse the existing room-space elevations in Scene Composer.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame

SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
