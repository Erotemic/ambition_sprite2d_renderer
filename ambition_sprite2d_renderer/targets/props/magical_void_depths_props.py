"""The Void (the Magical dimension, Mary-O's): the rooms past the Void
Lizard's bridge where the picture has lost its colour. Black and white, as
the void's own things are: a body with no light in it and a white edge.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py`:

- `magical_void_rift` (floor y 576, roof y 64): `rift_tear`, its west end,
  where the castle's coloured stone breaks into black shards with white
  edges; `rift_outlines`, the things of the town the void has half rubbed
  out, in white line: a star lamp, the star tree, a house.
- `magical_void_gallery` (floor y 576; its hole down x 1200..1264):
  `gallery_exhibits`, THINGS THE VOID HAS TAKEN: four plinths, each with the
  white outline of what was on it (a star lamp, a cart's wheel, a crescent
  from the bakery, a wand).
- `magical_void_falls` (768 by 1280, floor y 1216): `falls_cascade`, the
  void falling down the east side like water, from a crack in the roof to a
  pool at the bottom.
- `magical_void_heart` (floor y 576): `heart_black_star`, the first star
  that went out, as big as the room, asleep.
- The rift's pool and the heart's wall: `rift_pool`, the void below the
  stepping shards (x 1872..2160, below y 592);
  `rift_shard`, the look of the shards across it (each 60 by 16: they crumble
  under a body and come back); `void_crack_wall`, the look of the heart's
  west wall (32 by 96), black, cracked with white.
- `magical_void_nursery` (640 by 640, floor y 576; behind the heart's west
  wall, which breaks): `nursery_cradles`, where a star goes the first time it
  goes out: crescent cradles in white line, a little black star asleep in
  each, and a mobile of outlined stars over them.

Animations: ``idle``; moving Void matter uses part-first loops. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._void_motion import animated_target, envelope
from ._town_kit import box, mix
from .magical_void_props import STONE, STONE_DARK, STONE_LIGHT, round_corners

FLOOR, ROOF = 576, 64
FALLS_FLOOR = 1216
GALLERY_HOLE = (1200, 1264)

VOID = (0, 0, 0)
EDGE = (246, 246, 246)
GREY = (132, 132, 132)
PAL = {"stone": GREY, "stone_light": EDGE, "dark": VOID, "lamp": EDGE}


def shrink(pts, d):
    """`pts` drawn in by `d` toward their middle."""
    cx = sum(x for x, _ in pts) / len(pts)
    cy = sum(y for _, y in pts) / len(pts)
    out = []
    for x, y in pts:
        r = math.hypot(x - cx, y - cy) or 1.0
        k = max(0.0, (r - d) / r)
        out.append((cx + (x - cx) * k, cy + (y - cy) * k))
    return out


def void_poly(c, pts, edge=1.8):
    """Opaque black with a uniform white edge, including concave corners."""
    c.put(c.mask(lambda p:p.poly(pts)), VOID)
    c.put(c.mask(lambda p:p.line([*pts,pts[0]],edge)), EDGE)


def star_pts(x, y, r, k=0.45, tilt=0.0):
    return [(x + (r if i % 2 == 0 else r * k) * math.cos(-math.pi / 2 + tilt + i * math.pi / 5),
             y + (r if i % 2 == 0 else r * k) * math.sin(-math.pi / 2 + tilt + i * math.pi / 5)) for i in range(10)]


def dashed(c, pts, w=2.0, dash=14.0, gap=9.0, colour=EDGE, a=1.0):
    """A white line along `pts`, broken: the void has rubbed bits out."""
    segs = []
    carry, on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = math.hypot(x1 - x0, y1 - y0)
        t = 0.0
        while t < n:
            step = min((dash if on else gap) - carry, n - t)
            if on:
                segs.append(((x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n), (x0 + (x1 - x0) * (t + step) / n, y0 + (y1 - y0) * (t + step) / n)))
            t += step
            carry += step
            if carry >= (dash if on else gap) - 1e-6:
                carry, on = 0.0, not on
    c.put(c.mask(lambda p: [p.line([a0, a1], w) for a0, a1 in segs]), colour, a)


def circle(x, y, r, n=40):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def tear(c,k, *, moving=True):
    # A single fractured wall edge: uneven breaks through real mortar courses,
    # then a decreasing scatter of isolated black fragments.
    rng=c.rand('rupture')
    rows=[]; jag=[]; fragments=[]
    for j,y in enumerate(range(ROOF,FLOOR,42)):
        reach=104+18*math.sin(j*1.4)+rng.uniform(-17,17)
        end=min(y+42,FLOOR)
        jag.extend([(reach,y),(reach-9,y+(end-y)*.3),(reach+7,y+(end-y)*.67),(reach-4,end)])
        for x in range(-32+(j%2)*30, int(reach),60):
            rows.append((x,y,min(x+58,reach+12),end-2,j))
        for i in range(3+(j%3==0)):
            sx=reach+23+i*55+rng.uniform(-8,12); sy=y+rng.uniform(0,31)
            s=rng.uniform(14,25)*(0.74**i)
            a=rng.uniform(-.7,.7)
            pts=[(sx+math.cos(a+q*math.tau/5)*s*rng.uniform(.55,1),sy+math.sin(a+q*math.tau/5)*s*rng.uniform(.55,1)) for q in range(5)]
            if min(v for _,v in pts)>ROOF+2 and max(v for _,v in pts)<FLOOR-2:
                fragments.append(pts)
    silhouette=[(0,ROOF),*jag,(0,FLOOR)]
    wall=c.mask(lambda p:p.poly(silhouette))
    c.put(wall,STONE_DARK)
    for n,col in enumerate((STONE,mix(STONE,STONE_LIGHT,.18),mix(STONE,STONE_DARK,.24))):
        c.put(c.mask(lambda p:[p.rect(a,y,b,e) for a,y,b,e,j in rows if (j+int(a)//60)%3==n])*wall,col)
    c.put(c.mask(lambda p:[p.line([(a+2,y+2),(b-2,y+2)],1.5) for a,y,b,e,j in rows])*wall,STONE_LIGHT,.6)
    c.put(c.mask(lambda p:p.line(jag,2.5)),EDGE)
    # Fissures along the exposed stone turn white as they enter the void.
    c.put(c.mask(lambda p:[p.line([(x-22,y-12),(x-11,y-3),(x,y)],1.1) for x,y in jag[2::8]])*wall,GREY,.85)
    if moving:
        c.put(c.mask(lambda p:[p.poly(pts) for pts in fragments]),VOID)
        c.put(c.mask(lambda p:[p.line(pts+[pts[0]],1.4) for pts in fragments]),EDGE,.78)
    return fragments


def outlines(c,k):
    # Echoes of the real town: incomplete contours, not generic dashed icons.
    x=820; f=FLOOR; cy=f-149
    lamp=rounded_star(x,cy,21,.53)
    dashed(c,lamp+[lamp[0]],2.0,23,8,EDGE,.65)
    for dx in (-4,4): dashed(c,[(x+dx,f-14),(x+dx,cy+17)],1.7,28,10,EDGE,.5)
    dashed(c,[(x-16,f-1),(x-12,f-12),(x+12,f-12),(x+16,f-1)],2,20,7,EDGE,.65)
    x=1180
    trunk=[(x-19,f),(x-10,f-82),(x-21,f-152),(x-65,f-206),(x-46,f-221),(x-5,f-168),(x+7,f-238),(x+20,f-237),(x+19,f-174),(x+68,f-218),(x+78,f-203),(x+31,f-147),(x+20,f-70),(x+24,f)]
    dashed(c,trunk,2.2,43,12,EDGE,.64)
    # One broad irregular canopy, with scalloped lobes and lost star fruit.
    crown=[(x-101,f-210),(x-137,f-244),(x-126,f-281),(x-86,f-289),(x-57,f-321),(x-16,f-309),(x+16,f-346),(x+48,f-326),(x+80,f-335),(x+106,f-299),(x+135,f-277),(x+127,f-243),(x+93,f-216),(x+51,f-207),(x+17,f-219),(x-17,f-203),(x-56,f-218)]
    crown=round_corners(crown,.42)
    dashed(c,crown+[crown[0]],2.0,40,17,EDGE,.58)
    for dx,dy in ((-83,-258),(10,-294),(73,-251)):
        pts=rounded_star(x+dx,f+dy,11,.48); dashed(c,pts+[pts[0]],1.5,15,8,EDGE,.6)
    # The remembered house has a swept roof, door and sash windows.
    a,b=1460,1660; mid=(a+b)/2
    roof=[(a-15,f-160),(a+15,f-172),(mid-15,f-235),(mid,f-251),(mid+17,f-235),(b-15,f-172),(b+15,f-160)]
    dashed(c,roof,2.3,45,14,EDGE,.7)
    dashed(c,[(a,f),(a,f-160),(b,f-160),(b,f)],2.2,42,13,EDGE,.55)
    door=[(mid-20,f),(mid-20,f-52),*[(mid+20*math.cos(math.pi+t*math.pi/16),f-52+23*math.sin(math.pi+t*math.pi/16)) for t in range(17)],(mid+20,f)]
    dashed(c,door,1.9,30,9,EDGE,.62)
    for cx in (a+39,b-39):
        pts=[(cx-18,f-129),(cx+18,f-129),(cx+18,f-93),(cx-18,f-93),(cx-18,f-129)]
        dashed(c,pts,1.6,23,8,EDGE,.6)
        dashed(c,[(cx,f-129),(cx,f-93)],1.2,20,6,EDGE,.45)


def plinth(c,x,top=FLOOR-90):
    f=FLOOR
    # Stepped pedestal and empty plaque; grey, so not a false platform.
    pts=[(x-45,f),(x-45,f-9),(x-37,f-15),(x-37,top+9),(x-48,top+3),(x-48,top-10),(x+48,top-10),(x+48,top+3),(x+37,top+9),(x+37,f-15),(x+45,f-9),(x+45,f)]
    c.put(c.mask(lambda p:p.poly(pts)),VOID)
    c.put(c.mask(lambda p:p.line(pts+[pts[0]],1.7)),(155,155,155))
    c.put(c.mask(lambda p:[p.line([(x-a,y),(x+a,y)],1.4) for a,y in ((48,top),(37,top+12),(45,f-8))]),(105,105,105))
    c.put(c.mask(box(x-22,f-55,x+22,f-35)),(94,94,94))
    c.put(c.mask(box(x-20,f-53,x+20,f-37)),(17,17,17))
    c.put(c.mask(lambda p:[p.line([(x-14,y),(x+14,y)],1.0) for y in (f-48,f-43)]),(124,124,124))


def exhibits(c,k):
    f=FLOOR; top=f-100; ink=(198,198,198); fine=(125,125,125)
    def outline(pts,w=1.8,col=ink):
        c.put(c.mask(lambda p:p.line(pts,w)),col)
    # Star lamp with an actual lamp head, stem and pedestal.
    x=620; plinth(c,x)
    outline([(x-15,top),(x-11,top-8),(x-4,top-8),(x-4,top-98),(x-9,top-108),(x+9,top-108),(x+4,top-98),(x+4,top-8),(x+11,top-8),(x+15,top)],2)
    outline([(x-9,top-108),(x-12,top-113),(x-15,top-114)],1.8)
    outline([(x+9,top-108),(x+12,top-113),(x+15,top-114)],1.8)
    pts=rounded_star(x,top-132,25,.53); outline(pts+[pts[0]],2.1)
    pts=rounded_star(x,top-132,18,.53); outline(pts+[pts[0]],1.2,fine)
    # Wheel on a small museum support, double rim, hub and ten spokes.
    x=900; plinth(c,x); cy=top-48; r=40
    outline([(x-25,top),(x-13,top-14),(x+13,top-14),(x+25,top)],1.6,fine)
    c.put(c.mask(lambda p:(p.ring(x,cy,r,2.1),p.ring(x,cy,r-5,1.5),p.ring(x,cy,8,1.8))),ink)
    c.put(c.mask(lambda p:[p.line([(x+8*math.cos(a),cy+8*math.sin(a)),(x+34*math.cos(a),cy+34*math.sin(a))],1.7) for a in [math.tau*i/10+.13 for i in range(10)]]),ink)
    # A bakery crescent with a continuous, curved outline and a bite missing.
    x=1440; plinth(c,x); cy=top-44
    # Exact intersections of two circles make the crescent's curved tips meet.
    r, inner_r, offset = 38, 32, 23
    chord = (r*r-inner_r*inner_r+offset*offset)/(2*offset)
    outer_a = math.acos(chord/r)
    inner_a = math.acos((chord-offset)/inner_r)
    outer=[(x+r*math.cos(a),cy+r*math.sin(a)) for a in
           [outer_a+(math.tau-2*outer_a)*i/40 for i in range(41)]]
    inner=[(x+offset+inner_r*math.cos(a),cy+inner_r*math.sin(a)) for a in
           [-inner_a-(math.tau-2*inner_a)*i/40 for i in range(41)]]
    outline(outer+inner,2.2)
    outline([(x-16,cy+17),(x-9,cy+21),(x-4,cy+19)],1.3,fine)
    outline([(x-20,top),(x-12,top-8),(x+14,top-8),(x+22,top)],1.6,fine)
    # Bent wand with its grip, ferrule, and star finial.
    x=1640; plinth(c,x)
    outline([(x-19,top-2),(x+3,top-63),(x+24,top-83)],3.2)
    outline([(x-19,top-2),(x-11,top-27)],5.5,fine)
    outline([(x-13,top-22),(x-8,top-21)],2.1)
    pts=rounded_star(x+30,top-94,15,.5,.4); outline(pts+[pts[0]],1.8)
    outline([(x-34,top),(x-19,top-8),(x-6,top)],1.5,fine)
    # Gallery ropes and cast stanchions, divided by the actual descent.
    posts=(520,760,1040,1340,1540,1720)
    for px in posts:
        c.put(c.mask(lambda p:(p.rect(px-2.5,f-48,px+2.5,f-6),p.ellipse(px,f-5,10,4),p.ellipse(px,f-54,5.5))),fine)
        c.put(c.mask(lambda p:p.line([(px-1,f-47),(px-1,f-8)],1.1)),ink,.7)
    for a,b in ((520,760),(760,1040),(1340,1540),(1540,1720)):
        pts=[(a+(b-a)*i/24,f-48+18*math.sin(math.pi*i/24)) for i in range(25)]
        outline(pts,2.6,fine)
        outline([(x,y-0.8) for x,y in pts],.8,ink)
    left,right=GALLERY_HOLE
    for a,b in ((left-26,left),(right,right+26)):
        c.put(c.mask(box(a,f-9,b,f)),VOID)
        c.put(c.mask(lambda p:p.line([(a,f-9),(b,f-9)],2.0)),EDGE)


def cascade(c,k, *, moving=True):
    # A tall ink-black waterfall: asymmetric joined ribbons, tapering spray,
    # and a widening impact fan at the foot. All accents are achromatic.
    f=FALLS_FLOOR
    crack=[(592,ROOF),(627,ROOF+11),(646,ROOF+5),(667,ROOF+23),(697,ROOF+6),(724,ROOF)]
    c.put(c.mask(lambda p:p.poly(crack+[(724,ROOF),(592,ROOF)])),VOID)
    c.put(c.mask(lambda p:p.line(crack,2.5)),EDGE)
    ys=list(range(ROOF+12,f-32,7))+[f-32]
    def edge(y,side):
        t=(y-ROOF)/(f-ROOF); fan=26*max(0,(t-.91)/.09)**2
        wob=3.4*math.sin(y/47+side)+2.7*math.sin(y/19+side*.7)
        return 660+side*(42+fan+wob)+5*math.sin(y/89)
    left=[(edge(y,-1),y) for y in ys]; right=[(edge(y,1),y) for y in ys]
    c.put(c.mask(lambda p:p.poly(left+right[::-1])),VOID)
    c.put(c.mask(lambda p:(p.line(left,2.4),p.line(right,2.4))),EDGE)
    if moving:
        # Long interrupted liquid filaments, rather than a column of short ticks.
        rng=c.rand('ink_fall'); streams=[]
        for j in range(6):
            yy=ROOF+30+rng.uniform(0,120); xx=626+j*13
            while yy<f-60:
                length=min(rng.uniform(42,158),f-54-yy)
                streams.append([(xx+3.4*math.sin((yy+t)/37+j),yy+t) for t in range(0,max(1,int(length)),7)])
                yy+=length+rng.uniform(25,98)
        c.put(c.mask(lambda p:[p.line(pts,1.2) for pts in streams if len(pts)>1]),(122,122,122),.8)
    # Impact pool and nested white ripples, with broken arcs and small splashes.
    rim=[(546,f-14),(568,f-25),(601,f-28),(630,f-22),(660,f-28),(689,f-22),(716,f-28),(750,f-14),(750,f),(546,f)]
    c.put(c.mask(lambda p:p.poly(round_corners(rim,.16))),VOID)
    c.put(c.mask(lambda p:p.line(rim[:8],2.0)),EDGE)
    if moving:
        for r,ry,opacity in ((34,4,.9),(61,6,.66),(88,8,.42)):
            pts=[(660+r*math.cos(t*math.pi/24),f-17+ry*math.sin(t*math.pi/24)) for t in range(25)]
            c.put(c.mask(lambda p:p.line(pts,1.6)),EDGE,opacity)
        drops=[]
        for side in (-1,1):
            for i in range(7):
                dx=rng.uniform(51,91); dy=rng.uniform(30,64)
                drops.append([(660+side*dx,f-dy),(660+side*(dx+3),f-dy-7)])
        c.put(c.mask(lambda p:[p.line(pts,1.8) for pts in drops]),EDGE,.75)


def black_star(c,k, *, moving=True):
    x,y,r=700,320,236
    # Match the rounded silhouette of the living Void stars at monument scale.
    pts=rounded_star(x,y,r,.49,.06,.22)
    c.put(c.mask(lambda p:p.poly(pts)),VOID)
    c.put(c.mask(lambda p:p.line(pts+[pts[0]],3.2)),EDGE)
    # A quiet sleeping face: curved angular lids and a small relaxed mouth.
    for ex in (-58,58):
        eye=[(x+ex-26,y-5),(x+ex-13,y+5),(x+ex,y+9),(x+ex+13,y+5),(x+ex+26,y-5)]
        c.put(c.mask(lambda p:p.line(eye,4.0)),EDGE)
    c.put(c.mask(lambda p:p.line([(x-14,y+64),(x,y+67),(x+14,y+64)],2.6)),EDGE,.8)
    # A single branching fault from the upper point, inside the silhouette.
    crack=[(x+3,y-213),(x-9,y-170),(x+6,y-142),(x-6,y-115),(x+12,y-90),(x+5,y-60)]
    mask=c.mask(lambda p:p.poly(pts))
    c.put(c.mask(lambda p:p.line(crack,6.0),blur=3)*mask,EDGE,.2)
    c.put(c.mask(lambda p:p.line(crack,1.8))*mask,EDGE,.85)
    c.put(c.mask(lambda p:p.line([(x+6,y-142),(x+30,y-151),(x+42,y-174)],1.1))*mask,EDGE,.48)
    if moving:
        # Only a few very faint motes beyond the contour; avoid fake projectiles.
        rng=c.rand('heart_motes')
        for j in range(12):
            a=rng.uniform(0,math.tau); rad=rng.uniform(240,264); sx=x+math.cos(a)*rad; sy=y+math.sin(a)*rad*.84
            if 74<sy<565:
                c.put(c.mask(lambda p:p.ellipse(sx,sy,rng.uniform(0.9,1.8))),GREY,.65)


def cradles(c,k,t):
    """Three rocker cradles. The star in each breathes in its sleep."""
    f=FLOOR; mid=(117,117,117); thread=(182,182,182)
    for i,x in enumerate((140,320,500)):
        rim=f-53; h=(66,78,60)[i]
        # Proper rocker under the basket, with two connected supports.
        rocker=[(x-57+114*t/32,f-10+7*math.sin(math.pi*t/32)) for t in range(33)]
        c.put(c.mask(lambda p:p.line(rocker,4)),mid)
        c.put(c.mask(lambda p:[p.line([(x+dx,f-23),(x+dx*1.18,f-5)],3.0) for dx in (-27,27)]),mid)
        # Fabric hood with curved ribs, side drapes, and a dark interior.
        canopy=[(x+57*math.cos(math.pi*t/32),rim-h*math.sin(math.pi*t/32)) for t in range(33)]
        c.put(c.mask(lambda p:p.poly(canopy+[(x-57,rim+14),(x+57,rim+14)])),VOID)
        c.put(c.mask(lambda p:p.line(canopy,2.4)),mid)
        for side in (-1,1):
            drape=[(x,rim-h),(x+side*26,rim-h*.78),(x+side*43,rim-h*.42),(x+side*50,rim-8),(x+side*41,rim+6),(x+side*57,rim+14),(x+side*57,rim),*(canopy[1:17] if side==1 else canopy[-2:15:-1])]
            c.put(c.mask(lambda p:p.poly(round_corners(drape,.1))),(30,30,30))
            c.put(c.mask(lambda p:p.line(drape[:5],1.6)),mid)
        # A sleeping star sits above the crescent's front lip.
        breath=math.sin(math.tau*t+i*1.9)
        cy=rim-12-.8*breath; pts=rounded_star(x,cy,27+1.1*breath,.52,.14*(i-1),.19)
        c.put(c.mask(lambda p:p.poly(pts)),VOID)
        c.put(c.mask(lambda p:p.line(pts+[pts[0]],1.8)),EDGE)
        c.put(c.mask(lambda p:[p.line([(x+e-4,cy-2),(x+e,cy+1),(x+e+4,cy-2)],1.2) for e in (-7,7)]),EDGE)
        # A shaped basket with a curved rim and repeated short wicker ribs.
        arc=[(x+58*math.cos(math.pi*t/32),rim+29*math.sin(math.pi*t/32)) for t in range(33)]
        rim_pts=[(x-58+116*t/32,rim+3*math.sin(math.pi*t/32)) for t in range(33)]
        c.put(c.mask(lambda p:p.poly(arc+rim_pts)),VOID)
        c.put(c.mask(lambda p:p.line(arc,2.6)),thread)
        c.put(c.mask(lambda p:p.line(rim_pts,2.0)),thread)
        c.put(c.mask(lambda p:[p.line([(x+d,rim+5),(x+d*.77,rim+24)],1.0) for d in range(-42,43,12)]),mid,.72)
        c.put(c.mask(lambda p:p.line([(x-49,rim+9),(x,rim+13),(x+49,rim+9)],1.0)),mid)
    # Balanced mobile: curved crossbar and shorter, varied celestial shapes.
    c.put(c.mask(lambda p:p.line([(320,ROOF),(320,ROOF+72)],1.8)),mid)
    bar=[(176,ROOF+95),(240,ROOF+82),(320,ROOF+72),(400,ROOF+82),(464,ROOF+95)]
    c.put(c.mask(lambda p:p.line(bar,2.2)),thread)
    for x,y,ln,r in ((176,ROOF+95,56,11),(240,ROOF+82,83,14),(400,ROOF+82,67,13),(464,ROOF+95,54,10)):
        c.put(c.mask(lambda p:p.line([(x,y),(x,y+ln)],1.2)),mid)
        pts=rounded_star(x,y+ln+r,r,.52)
        c.put(c.mask(lambda p:p.line(pts+[pts[0]],1.6)),thread)


POOL = (1872, 2160)


def pool(c,k, *, moving=True):
    x0,x1=POOL; surface=FLOOR+16; bed=FLOOR+64
    # A black pool with an irregular surface meniscus; white banks preserve
    # the actual hazard boundary and the stepping-shard placement.
    c.put(c.mask(box(x0,surface-2,x1,bed)),VOID)
    west=[(x0+16,FLOOR),(x0+16,surface),(x0,surface),(x0,bed)]
    c.put(c.mask(lambda p:(p.line(west,2),p.line([(x1,FLOOR),(x1,bed)],2))),EDGE)
    if moving:
        for i in range(3):
            y=surface+3+i*13
            pts=[(x0+4+(x1-x0-8)*t/48,y+2.8*math.sin(t*.35+i*.8)+.8*math.sin(t*.8)) for t in range(49)]
            dashed(c,pts,1.5,33-i*5,12,EDGE,.82-i*.2)


def shard(c,k):
    pts=[(0,0),(60,0),(56,11),(49,14),(37,15),(24,11),(15,15),(5,12)]
    c.put(c.mask(lambda p:p.poly(pts)),VOID)
    c.put(c.mask(lambda p:p.line(pts[1:]+pts[:1],1.2)),GREY)
    c.put(c.mask(lambda p:p.line(pts[:2],2.0)),EDGE)
    c.put(c.mask(lambda p:p.line([(20,1),(25,6),(24,11)],1.2)),EDGE,.8)
    c.put(c.mask(lambda p:p.line([(43,1),(40,5),(43,9),(37,15)],.9)),GREY)


def crack_wall(c,k):
    c.put(c.mask(box(0,0,32,96)),VOID)
    c.put(c.mask(lambda p:p.line([(1,1),(31,1),(31,95),(1,95),(1,1)],1.4)),EDGE)
    crack=[(14,0),(17,12),(12,25),(21,38),(16,52),(9,63),(18,76),(14,96)]
    c.put(c.mask(lambda p:p.line(crack,2.1)),EDGE)
    c.put(c.mask(lambda p:(p.line([(21,38),(27,30),(31,32)],1.1),p.line([(9,63),(4,55),(0,56)],1.1),p.line([(18,76),(25,82),(31,80)],1.1))),GREY)


def rounded_star(x,y,r,k=.48,tilt=0.0,rounding=.17):
    return round_corners(star_pts(x,y,r,k,tilt),rounding)

PIECES: Dict[str, Piece] = {
    "rift_tear": Piece((0, ROOF, 360, FLOOR), tear),
    "rift_outlines": Piece((760, 220, 1700, FLOOR), outlines),
    "gallery_exhibits": Piece((500, 200, 1740, FLOOR), exhibits),
    "falls_cascade": Piece((540, ROOF, 760, FALLS_FLOOR), cascade),
    "heart_black_star": Piece((420, ROOF, 980, FLOOR), black_star),
    "nursery_cradles": Piece((60, ROOF, 580, FLOOR), cradles, px=2.0, frames=6, frame_ms=380),
    "rift_pool": Piece((POOL[0] - 4, FLOOR, POOL[1] + 4, FLOOR + 64), pool),
    "rift_shard": Piece((0, 0, 60, 16), shard),
    "void_crack_wall": Piece((0, 0, 32, 96), crack_wall),
}

TARGETS = targets(PIECES, PAL)


def _prepare_tear(m):
    fragments=[]
    def body(c,k): fragments.extend(tear(c,k,moving=False))
    base=m.tiled(m.base(body))
    parts=[m.fragment(q) for q in fragments]
    def frame(t):
        out=m.frame(); m.layers(out,base)
        for i,(img,(x,y),pivot) in enumerate(parts):
            a=math.tau*(t+i*.173)
            # The loose stone drifts in place as the edge consumes it; the
            # colored wall and its structural fracture never move.
            dx=4.2*math.sin(a); dy=3.1*math.cos(a+i*.48)
            # Keep fragments entirely within the logical room frame.
            dy=max(m.y0+img.height/m.px/2+2-y,min(dy,m.piece.frame[3]-img.height/m.px/2-2-y))
            m.place(out,img,x+dx,y+dy,name=f'fragment_{i}',pivot=pivot,
                    angle=8*math.sin(a+.4),opacity=.70+.22*math.cos(a))
        return out
    return frame


def _prepare_falls(m):
    base=m.tiled(m.base(lambda c,k:cascade(c,k,moving=False)))
    # Reusable curved filaments slide DOWN the ink body. Each fades at the
    # source and the splash fan rather than jumping across the loop seam.
    ribbons=[]
    for j,length in enumerate((68,108,84,132,95,112)):
        def filament(c,k,j=j,length=length):
            pts=[(6+2.3*math.sin(y/29+j),y+2) for y in range(0,length+1,4)]
            c.put(c.mask(lambda p:p.line(pts,1.35)),(160,160,160))
            c.put(c.mask(lambda p:p.line(pts[:max(3,len(pts)//3)],.65)),(214,214,214))
        ribbons.append(m.raster((0,0,12,length+5),filament,tag=f'ink_ribbon_{j}'))
    def splash(c,k,t):
        f=FALLS_FLOOR
        for i in range(3):
            u=(t*2+i/3)%1; r=18+72*u; ry=2.5+5*u
            pts=[(660+r*math.cos(a),f-17+ry*math.sin(a)) for a in [math.pi*j/36 for j in range(37)]]
            c.put(c.mask(lambda p:p.line(pts,1.5)),EDGE,.83*envelope(u,.18))
        for side in (-1,1):
            for j in range(5):
                u=(t*2+j*.2+(side+1)*.07)%1
                x=660+side*(46+43*u); y=f-27-(32+8*(j%3))*4*u*(1-u)
                pts=[(x-side*2,y+3),(x,y),(x+side*2,y-3+4*u)]
                c.put(c.mask(lambda p:p.line(pts,1.5)),EDGE,.78*envelope(u,.17))
    bounds=(540,FALLS_FLOOR-82,760,FALLS_FLOOR)
    def frame(t):
        out=m.frame(); m.layers(out,base)
        period=192
        for j,img in enumerate(ribbons):
            # An integer number of spatial periods per animation cycle.
            for n in range(-1,7):
                y=ROOF+36+n*period+((t*period*(2+j%2)+j*47)%period)
                h=img.height/m.px
                if y-h/2<ROOF+25 or y+h/2>FALLS_FLOOR-34: continue
                alpha=min(1.,(y-h/2-ROOF-25)/48,(FALLS_FLOOR-34-y-h/2)/48)
                x=628+j*12+2.2*math.sin(y/61+j)
                m.place(out,img,x,y,name=f'flow_{j}_{n}',opacity=.76*max(0,alpha))
        layer=m.raster(bounds,lambda c,k:splash(c,k,t))
        m.layer(out,layer,*bounds[:2],name='impact')
        return out
    return frame


def _prepare_pool(m):
    base=m.base(lambda c,k:pool(c,k,moving=False)); x0,x1=POOL
    bounds=(x0+2,FLOOR+16,x1-2,FLOOR+58)
    def frame(t):
        out=m.frame(); m.layer(out,base)
        def currents(c,k):
            # Three currents with different wavelength and direction; their
            # offsets advance by whole cycles and the ends dissolve at banks.
            for i in range(3):
                period=(52,64,43)[i]; length=(34,36,23)[i]
                shift=((t*(1 if i!=1 else -1)+i*.27)%1)*period
                for n in range(-1,8):
                    a=x0+4+n*period+shift; b=a+length
                    lo=max(a,x0+4); hi=min(b,x1-4)
                    if hi<=lo+2: continue
                    mid=(lo+hi)/2; strength=min(1.,(mid-x0)/22,(x1-mid)/22)
                    pts=[(x,FLOOR+20+i*13+2.1*math.sin((x-x0)/16-math.tau*t+i*.8))
                         for x in [lo+(hi-lo)*q/12 for q in range(13)]]
                    c.put(c.mask(lambda p:p.line(pts,1.5)),EDGE,(.84-i*.18)*strength)
        m.layer(out,m.raster(bounds,currents),*bounds[:2],name='currents')
        return out
    return frame


def _prepare_heart(m):
    base=m.base(lambda c,k:black_star(c,k,moving=False)); x,y=700,320
    # A small moving brightness in the existing fault, not a new crack.
    fault=[(703,107),(691,150),(706,178),(694,205),(712,230),(705,260)]
    bounds=(683,100,720,267)
    def glow(c,k):
        c.put(c.mask(lambda p:p.line(fault,5.0),blur=2.3),(230,230,230),.50)
        c.put(c.mask(lambda p:p.line(fault,1.65)),EDGE,.95)
    fissure=m.raster(bounds,glow)
    def dot(c,k): c.put(c.mask(lambda p:p.ellipse(3,3,1.45)),GREY)
    mote=m.raster((0,0,6,6),dot)
    def frame(t):
        out=m.frame(); a=math.tau*t
        # A slow rise and fall and a pulse in the fault evoke breathing
        # without asking the current snapped part recorder to bake a new
        # full-size raster for every squash factor.
        bob=3.8*math.sin(a)
        m.place(out,base,x,y+bob,pivot=m.pixel(x,y),name='sleeping_star')
        m.place(out,fissure,x,y+bob,pivot=((x-bounds[0])*m.px,(y-bounds[1])*m.px),
                name='breathing_fault',opacity=.2+.6*(.5+.5*math.sin(a-.6)))
        for i in range(12):
            b=i*math.tau/12+.12; rad=246+10*math.sin(a+b*2)
            xx=x+rad*math.cos(b)+3*math.sin(a+b); yy=y+rad*.84*math.sin(b)+4*math.cos(a+b)
            m.place(out,mote,xx,yy,name=f'mote_{i}',opacity=.24+.36*(.5+.5*math.sin(a+b)))
        return out
    return frame


def _prepare_fault(m, points, bounds):
    # Keep the collision read static: a light travels along the existing
    # fracture, with no fake destruction or change in the physical outline.
    base=m.base()
    def frame(t):
        out=m.frame(); m.layer(out,base)
        def highlights(c,k):
            for i,(a,b) in enumerate(zip(points,points[1:])):
                brightness=.12+.77*(.5+.5*math.cos(math.tau*(t-i/(len(points)-1))))**4
                c.put(c.mask(lambda p:p.line([a,b],2.5),blur=.8),EDGE,brightness*.52)
                c.put(c.mask(lambda p:p.line([a,b],1.15)),(255,255,255),brightness)
        m.layer(out,m.raster(bounds,highlights),*bounds[:2],name='fault_pulse')
        return out
    return frame


# Environmental matter, not gameplay-state transitions. The small shard
# and wall keep their solid silhouettes until the game actually breaks them.
animated_target(TARGETS,PIECES,PAL,'rift_tear',[('idle',16,110)],_prepare_tear)
animated_target(TARGETS,PIECES,PAL,'falls_cascade',[('idle',16,85)],_prepare_falls)
animated_target(TARGETS,PIECES,PAL,'rift_pool',[('idle',16,110)],_prepare_pool)
animated_target(TARGETS,PIECES,PAL,'heart_black_star',[('idle',20,160)],_prepare_heart)
animated_target(TARGETS,PIECES,PAL,'void_crack_wall',[('idle',12,115)],
                lambda m:_prepare_fault(m,[(14,0),(17,12),(12,25),(21,38),(16,52),(9,63),(18,76),(14,96)],(0,0,32,96)))
animated_target(TARGETS,PIECES,PAL,'rift_shard',[('idle',12,115)],
                lambda m:_prepare_fault(m,[(20,1),(25,6),(24,11)],(17,0,28,15)))

__all__ = ["PIECES", "TARGETS"]

# Static authoring view of existing room-space fixtures. Animated publication
# remains unchanged; this adapter renders the authored rest composition.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame
SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
