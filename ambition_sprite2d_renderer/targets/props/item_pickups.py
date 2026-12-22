"""Small physical pickups, in a common 32-unit authoring frame.

The flat inventory textures, prop sheets and legacy runtime pickup textures
share these painters. No world-space lighting, particles or hover effects are
baked into the object silhouettes. Shading is confined to physical surfaces.
"""
from __future__ import annotations

from dataclasses import replace
import math
from pathlib import Path

import numpy as np

from ._district_props import Piece, draw, targets

INK = (39, 32, 35)
STEEL = ((54, 62, 72), (210, 220, 223), (116, 133, 145), (57, 68, 80))
GOLD = ((113, 64, 24), (255, 227, 139), (211, 146, 46), (139, 81, 26))
BRONZE = ((76, 46, 30), (224, 176, 109), (151, 103, 58), (89, 55, 36))
RED = ((88, 26, 32), (242, 126, 105), (188, 57, 54), (105, 30, 36))
IVORY = ((111, 113, 106), (251, 243, 213), (208, 207, 182), (123, 133, 131))
BLUE = ((24, 50, 83), (146, 222, 248), (55, 145, 202), (30, 74, 129))
GREEN = ((32, 61, 57), (137, 204, 169), (74, 135, 111), (36, 77, 70))


def poly(c, points):
    return c.mask(lambda p: p.poly(points))


def ellipse(c, x, y, rx, ry=None):
    return c.mask(lambda p: p.ellipse(x, y, rx, ry))


def rect(c, x0, y0, x1, y1):
    return c.mask(lambda p: p.rect(x0, y0, x1, y1))


def line(c, points, width):
    return c.mask(lambda p: p.line(points, width))


def rounded(c, x0, y0, x1, y1, r):
    def paint(p):
        p.rect(x0 + r, y0, x1 - r, y1)
        p.rect(x0, y0 + r, x1, y1 - r)
        for x in (x0 + r, x1 - r):
            for y in (y0 + r, y1 - r):
                p.ellipse(x, y, r)
    return c.mask(paint)


def union(*masks):
    return np.maximum.reduce(masks)


def finish(c, mask, palette, x0, x1, *, axis=None):
    """A broad reflected-light band, then a darker turned-away face."""
    u = (c.x if axis is None else axis)
    u = (u - x0) / (x1 - x0)
    stops = (0., .20, .52, 1.)
    rgb = np.stack([np.interp(u, stops, [col[i] for col in palette])
                    for i in range(3)], axis=-1).astype(np.float32)
    c.paint(mask, rgb)


def shell(c, outer, inner, palette, x0, x1, *, axis=None):
    c.put(outer, INK)
    finish(c, outer * inner, palette, x0, x1, axis=axis)


def screw(c, x, y, r=.7):
    c.put(ellipse(c, x, y, r), (48, 52, 60))
    c.put(ellipse(c, x-.10, y-.12, r*.71), (179, 194, 199))
    c.put(line(c, [(x-r*.43,y+r*.29),(x+r*.43,y-r*.29)], .24), (63, 73, 81))


def cylinder(c, cx, top, bottom, r, palette, *, lip=.9):
    """Orthographic side elevation with an elliptical end rim."""
    body = union(rect(c,cx-r,top,cx+r,bottom),
                 ellipse(c,cx,top,r,lip),ellipse(c,cx,bottom,r,lip))
    inner = union(rect(c,cx-r+.55,top,cx+r-.55,bottom),
                  ellipse(c,cx,top,r-.55,max(.3,lip-.35)),
                  ellipse(c,cx,bottom,r-.55,max(.3,lip-.35)))
    shell(c,body,inner,palette,cx-r,cx+r)
    return body


def collar(c, cx, top, bottom, r, palette=STEEL, *, knurl=False):
    body = cylinder(c,cx,top,bottom,r,palette,lip=.65)
    c.put(ellipse(c,cx,top,r-.55,.58), palette[2])
    c.put(line(c,[(cx-r+.7,top),(cx+r-.7,top)],.32),palette[1],.8)
    if knurl:
        for dx in np.linspace(-r+.85,r-.85,9):
            c.put(body*line(c,[(cx+dx,top+.65),(cx+dx,bottom-.35)],.28),palette[0],.65)
    return body


def cross(c,x,y,r,w):
    return union(rect(c,x-w/2,y-r,x+w/2,y+r),rect(c,x-r,y-w/2,x+r,y+w/2))


def drop(c,x,y,r):
    # Round lower bulb, tapered upper point, not a diamond.
    return union(ellipse(c,x,y+r*.15,r*.64,r*.71),
                 poly(c,[(x,y-r),(x+r*.60,y-r*.05),(x-r*.60,y-r*.05)]))


def _health_cell(c, _k):
    """A medical cartridge: enameled red reservoir and metal end couplers."""
    # Recessed central connector, not a pair of square battery posts.
    collar(c,16,3.9,6.8,3.3,knurl=True)
    body = cylinder(c,16,8.0,24.5,8.0,RED,lip=1.3)
    # Ivory enamel panel follows the cylinder lighting, not a glass window.
    label = body * rounded(c,9.8,11.0,22.2,21.4,1.6)
    finish(c,label,IVORY,8.0,24.0)
    c.put(label * cross(c,16,16.1,3.75,2.65), (153,36,43))
    c.put(label * cross(c,15.85,15.94,3.40,2.20), (219,66,62))
    # Narrow rolled shoulders and locking collar, with endcap inset.
    collar(c,16,6.8,9.3,8.25,knurl=True)
    collar(c,16,23.4,26.6,8.25,knurl=True)
    collar(c,16,27.0,27.8,5.8)
    c.put(body * line(c,[(9.1,10.1),(9.1,22.7)],.35),(255,179,158),.7)


def _mana_cell(c, _k):
    """A replaceable glass energy ampoule, with its crystal held in two sockets."""
    # Contact pin, dark socket and shoulder. The narrow waist distinguishes this
    # from the broad enamel medical cartridge even in monochrome.
    collar(c,16,3.1,5.6,2.6,STEEL,knurl=True)
    collar(c,16,5.0,7.6,5.4,BLUE)
    glass = cylinder(c,16,8.0,24.0,6.7,
                     ((25,59,87),(91,177,206),(38,104,158),(19,49,88)),lip=1.45)
    chamber=glass*rounded(c,10.0,8.25,22.0,23.8,1.6)
    # Thick glass has a dark outer wall, a bright off-axis transmitted band,
    # and a secondary reflection at the opposite edge. No external bloom.
    finish(c,chamber,((30,81,127),(143,219,236),(41,122,183),(24,71,117)),9.3,22.7)
    c.put(chamber*poly(c,[(12.1,9),(20.2,9),(19.6,10.9),(12.7,10.9)]),(24,64,99),.9)
    c.put(chamber*poly(c,[(12.5,23.2),(19.5,23.2),(19.1,21.0),(13,21.0)]),(19,59,97),.92)
    # Faceted energy crystal, clamped into the two end sockets.
    top=(16,9.7); left=(12.8,13.6); right=(19.4,13.6); bottom=(16,22.2)
    crystal=poly(c,[top,right,(18.7,19.1),bottom,(13.3,19.1),left])
    c.put(crystal,(21,71,133))
    c.put(poly(c,[top,left,(13.3,19.1),bottom,(15.3,18.0),(15.0,13.6)]),(126,223,250))
    c.put(poly(c,[top,(15.0,13.6),(17.2,15.0),right]),(227,250,255))
    c.put(poly(c,[right,(17.2,15.0),(15.3,18.0),bottom,(18.7,19.1)]),(55,144,221))
    c.put(line(c,[top,(15.0,13.6),(15.3,18.0),bottom],.38),(220,250,255),.87)
    # Reflections on the outer glass lie in front of the crystal.
    c.put(chamber*rounded(c,10.65,9.4,11.4,22.5,.32),(218,249,255),.72)
    c.put(chamber*line(c,[(21.2,11.1),(21.2,20.6)],.45),(171,234,250),.56)
    for x in (9.5,22.5):
        rail=rounded(c,x-.72,7.9,x+.72,24.6,.5)
        shell(c,rail,rect(c,x-.36,8.1,x+.36,24.5),STEEL,x-.72,x+.72)
    collar(c,16,6.5,9.0,7.5,STEEL)
    collar(c,16,23.2,25.1,7.5,STEEL)
    collar(c,16,25.0,27.9,6.3,BLUE,knurl=True)
    for x in (13.4,16,18.6):
        c.put(rounded(c,x-.65,25.7,x+.65,27.1,.25),(16,53,86))
        c.put(rect(c,x-.36,25.95,x+.36,26.75),(137,232,251))


def _spare_battery(c, _k):
    """Heavy workshop battery: molded case, posts and a recessed charge meter."""
    rubber=((26,32,39),(103,116,124),(65,77,88),(31,40,49))
    yellow=((131,86,28),(254,218,115),(223,163,51),(147,96,29))
    handle=rounded(c,9.1,3.2,22.9,10.9,2.2)*(1-rounded(c,11.2,5.0,20.8,10.0,1.0))
    c.put(handle,INK)
    c.put(handle*rounded(c,9.7,3.85,22.3,10.9,1.6),(81,91,101))
    c.put(handle*line(c,[(11,4.2),(21,4.2)],.45),(185,193,190))
    # Cast top plate slopes toward the front; terminals are behind its front lip.
    body=rounded(c,3.0,10.6,29.0,27.9,2.3)
    shell(c,body,rounded(c,3.7,11.3,28.3,27.2,1.65),rubber,3,29)
    top=poly(c,[(3.2,11.9),(5.3,8.1),(26.7,8.1),(28.8,11.9),(28.2,14.3),(3.8,14.3)])
    shell(c,top,poly(c,[(4.2,11.7),(5.7,8.8),(26.2,8.8),(27.9,11.7),(27.7,13.65),(4.3,13.65)]),yellow,3,29)
    c.put(top*line(c,[(4.2,11.8),(27.8,11.8)],.6),(255,230,149),.94)
    for x,pal in ((8.2,BRONZE),(23.8,STEEL)):
        collar(c,x,8.5,10.8,2.45,rubber)
        collar(c,x,5.6,8.9,1.85,pal)
        c.put(ellipse(c,x,5.6,1.28,.44),pal[1],.9)
    c.put(top*cross(c,8.2,12.9,.8,.48),(68,46,30))
    c.put(top*rect(c,22.8,12.62,24.8,13.17),(68,46,30))
    # Recessed ribs and raised perimeter frame are molded into the housing.
    for x in (5.6,7.0,25.0,26.4):
        groove=rounded(c,x-.38,15.7,x+.38,25.3,.25)
        c.put(body*groove,(23,32,40))
        c.put(body*line(c,[(x+.43,16),(x+.43,25)],.25),(144,157,164),.66)
    panel=rounded(c,9.0,15.2,23.0,25.2,1.2)
    c.put(panel,(23,31,36))
    c.put(rounded(c,9.65,15.85,22.35,24.55,.7),(63,76,82))
    # Bold lightning mark alongside a four-segment charge gauge.
    bolt=[(13.2,17.0),(10.6,20.9),(13.3,20.9),(12.6,23.4),(16.2,19.2),(13.6,19.2)]
    c.put(poly(c,bolt),(252,217,111))
    c.put(rounded(c,17.1,17.1,21.0,23.6,.6),(20,34,37))
    for y,col in ((17.65,(127,222,159)),(19.05,(102,187,136)),(20.45,(70,154,110)),(21.85,(53,112,88))):
        c.put(rounded(c,17.7,y,20.4,y+.9,.2),col)
    c.put(body*line(c,[(4.5,26.2),(27.5,26.2)],.8),(29,40,49))
    c.put(body*line(c,[(5.5,27.0),(26.5,27.0)],.35),(149,164,170),.7)


#: Lubricating oil is green here: a red can reads as gasoline.
CAN_GREEN = ((18, 54, 34), (150, 216, 140), (58, 138, 80), (26, 80, 50))


def _oil_can(c, _k):
    """Thumb-pump precision oiler with a spun steel reservoir and brass tube."""
    # The stamped loop and lever live behind the pump body. Both attachment
    # points are buried in the housing, leaving a genuinely hollow finger loop.
    handle=ellipse(c,6.9,17.0,4.1,5.8)*(1-ellipse(c,6.9,17.0,2.4,4.0))
    c.put(handle,INK)
    finish(c,handle*ellipse(c,6.9,17.0,3.6,5.3),CAN_GREEN,2.8,11)
    c.put(handle*line(c,[(4.1,13.8),(3.7,16.7),(4.4,19.2)],.36),(158,214,150),.86)
    # A tapered bent tube, with a continuous highlight following the bend.
    # Sample a smooth quadratic centerline and build the sides along its normal.
    t=np.linspace(0,1,40)
    xx=15.3+15.1*t; yy=12.1-11.6*t+5.0*t*t
    dx=np.full_like(t,15.1); dy=-11.6+10*t
    length=np.hypot(dx,dy); nx=-dy/length; ny=dx/length
    width=1.35-.87*t
    def tube(factor, shift=0):
        lo=list(zip(xx+nx*(shift-factor*width),yy+ny*(shift-factor*width)))
        hi=list(zip(xx+nx*(shift+factor*width),yy+ny*(shift+factor*width)))
        return poly(c,lo+hi[::-1])
    outer=tube(1.0)
    c.put(outer,INK)
    c.put(outer*tube(.72),(195,139,62))
    c.put(outer*tube(.22,-.36),(255,227,151))
    c.put(outer*tube(.20,.43),(119,74,31))
    # Machined hexagonal union attaches the spout to a vertical pump cylinder.
    fitting=poly(c,[(13.1,10.4),(15.0,8.9),(17.6,10.4),(18.0,12.3),(15.6,14.2),(13.2,13.0)])
    shell(c,fitting,poly(c,[(13.7,10.6),(15.1,9.6),(17.0,10.8),(17.3,12.1),(15.5,13.5),(13.8,12.6)]),GOLD,13,18)
    collar(c,12.7,9.3,15.0,2.35,BRONZE,knurl=True)
    lever=poly(c,[(13.1,10.6),(9.6,8.0),(5.7,7.2),(3.9,8.0),(4.1,9.2),(8.8,9.2),(12.4,12.1)])
    c.put(lever,INK)
    c.put(lever*line(c,[(4.8,8.2),(8.9,8.5),(12.5,10.9)],.63),(198,206,209))
    c.put(ellipse(c,12.8,10.8,.75),(43,44,48))
    c.put(ellipse(c,12.65,10.65,.36),(220,220,206))
    # Spun reservoir: domed shoulders with a flat, crimped lower seam.
    body=union(ellipse(c,13.5,21.0,9.1,8.1)*rect(c,4.4,12.9,22.6,26.2),rounded(c,4.4,21.1,22.6,27.7,1.75))
    inside=union(ellipse(c,13.5,21.0,8.45,7.45)*rect(c,5.05,13.55,21.95,26),rounded(c,5.05,21.4,21.95,27.05,1.2))
    shell(c,body,inside,CAN_GREEN,4.4,22.6)
    # Dome shading follows the curvature rather than horizontal fill strips.
    spec=np.exp(-((c.x-8.0-.15*(c.y-16))/.95)**2-((c.y-19.4)/4.7)**2)
    c.put(inside*spec,(196,240,184),.62)
    c.put(body*line(c,[(5.5,25.9),(21.5,25.9)],.7),(22,58,42))
    c.put(body*line(c,[(6.0,26.8),(21,26.8)],.45),(140,206,142),.83)
    # A painted lubricant mark on a small enamel badge.
    badge=ellipse(c,14.1,20.6,3.6,3.9)*inside
    c.put(badge,(20,62,46),.92)
    c.put(badge*ellipse(c,14.1,20.5,3.15,3.45),(222,181,120))
    c.put(badge*drop(c,14.1,20.5,2.4),(102,46,35))
    c.put(badge*line(c,[(13.5,20.3),(13.25,21.2)],.38),(253,225,167),.8)


def _service_can(c, _k):
    """Bulk machine lubricant tin with a sprung wire bail and sealed pour cap."""
    # Wire bail in its raised carrying position: drawn as a hollow arch with
    # a broad, separate grip. Its pivots attach to the lid skirt.
    pts=[(7.2,11.0),(7.6,7.4),(10.2,4.7),(13.0,3.8),(19.0,3.8),(21.8,4.7),(24.4,7.4),(24.8,11.0)]
    c.put(line(c,pts,1.3),INK)
    c.put(line(c,pts,.65),(173,190,186))
    grip=rounded(c,11.7,2.9,20.3,4.9,.9)
    shell(c,grip,rounded(c,12.1,3.3,19.9,4.5,.5),BRONZE,11.7,20.3)
    # Offset threaded cap on the lid, not a fuel-can nozzle.
    collar(c,20.2,6.2,10.3,2.7,GOLD,knurl=True)
    body=cylinder(c,16,10.7,26.9,10.2,GREEN,lip=1.8)
    # Rolled side seam and a sun-faded printed cream label, following the
    # curvature of the steel can. The broad drop is the small-size read.
    label=body*rounded(c,8.0,13.0,24.0,24.9,1.05)
    finish(c,label,((111,124,96),(250,239,188),(224,217,169),(132,156,125)),5.8,26.2)
    c.put(label*rect(c,8.1,14.0,23.9,15.4),(49,94,73))
    c.put(label*rect(c,8.1,22.9,23.9,23.8),(49,94,73))
    c.put(label*drop(c,16,19.1,3.55),(34,81,65))
    c.put(label*line(c,[(14.8,18.1),(14.25,19.6)],.45),(196,215,166))
    for x in (10.1,21.9):
        c.put(label*line(c,[(x-.75,19),(x+.75,19)],.45),(67,118,87))
    collar(c,16,9.8,11.6,10.4,STEEL)
    collar(c,16,26.1,28.0,10.4,STEEL)
    for x in (7.1,24.9):
        c.put(ellipse(c,x,11.2,1.25),INK)
        c.put(ellipse(c,x-.12,11.0,.77),(156,170,166))
        c.put(ellipse(c,x,11.15,.30),(57,77,71))
    c.put(body*line(c,[(24.8,13.3),(24.8,25.1)],.36),(37,76,61),.65)


def _currency_coin(c, _k):
    """One struck coin. A projected disk and its extruded reeded edge."""
    cx,cy,rx,ry,thick=15.0,16.0,11.1,13.0,2.05
    front=ellipse(c,cx,cy,rx,ry)
    back=ellipse(c,cx+thick,cy,rx,ry)
    # Join the top/bottom tangent points, including the physical rim thickness.
    blank=union(front,back,rect(c,cx,cy-ry,cx+thick,cy+ry))
    c.put(blank,(91,52,23))
    edge=union(ellipse(c,cx+thick-.45,cy,rx-.35,ry-.55),
               rect(c,cx,cy-ry+.55,cx+thick,cy+ry-.55))*(1-front)
    finish(c,edge,((133,78,27),(222,166,66),(171,106,32),(111,62,21)),cx+6,cx+rx+thick)
    # Reeds run along the thickness direction, at evenly spaced angles on the rim.
    for a in np.linspace(-math.pi/2,math.pi/2,23)[1:-1]:
        x=cx+rx*math.cos(a); y=cy+ry*math.sin(a)
        c.put(edge*line(c,[(x,y),(x+thick,y)],.48),(105,59,22),.9)
        c.put(edge*line(c,[(x,y-.42),(x+thick,y-.42)],.30),(255,219,125),.85)
    paint_minted_coin_face(c)


def paint_minted_coin_face(c, *, high_contrast=False):
    """The canonical upright minted face, without the extruded sidewall.

    Authored in the common 32-unit pickup frame; rotating coins project
    this very same relief rather than redrawing their denomination.
    """
    cx,cy,rx,ry=15.0,16.0,11.1,13.0
    front=ellipse(c,cx,cy,rx,ry)
    # The tiny spinning platformer coin needs stronger relief contrast than
    # the larger inventory view. Geometry, denomination and mint remain one.
    field_palette = ((150,91,26),(229,181,70),(207,143,36),(156,88,24)) if high_contrast else ((177,116,39),(246,208,116),(225,169,62),(179,111,35))
    relief_palette = ((200,136,36),(255,244,177),(255,220,116),(211,143,38)) if high_contrast else ((192,132,41),(255,232,153),(239,193,94),(195,130,37))
    c.put(front,(106,61,23))
    finish(c,ellipse(c,cx,cy,rx-.55,ry-.55),GOLD,cx-rx,cx+rx,axis=c.x+.29*(c.y-cy))
    # Outer raised rim, bevel shadow and recessed field.
    c.put(ellipse(c,cx,cy,rx-1.8,ry-1.8),(139,81,28))
    face=ellipse(c,cx,cy,rx-2.25,ry-2.25)
    finish(c,face,field_palette,cx-rx,cx+rx,axis=c.x+.35*(c.y-cy))
    # Minted ring of denticles, all inside the face, not stray sparkles.
    for a in np.linspace(0,2*math.pi,28,endpoint=False):
        x=cx+(rx-3.05)*math.cos(a); y=cy+(ry-3.05)*math.sin(a)
        c.put(ellipse(c,x+.13,y+.19,.34,.39),(144,86,28))
        c.put(ellipse(c,x-.08,y-.10,.30,.34),(255,226,144))
    # Bold engraved denomination. Offset dark/lit relief is kept entirely on disk.
    points=[(cx-3.0,cy-4.3),(cx+.0,cy-6.6),(cx+1.9,cy-6.6),
            (cx+1.9,cy+4.5),(cx+4.0,cy+4.5),(cx+4.0,cy+6.2),
            (cx-3.0,cy+6.2),(cx-3.0,cy+4.5),(cx-.8,cy+4.5),
            (cx-.8,cy-3.1),(cx-2.4,cy-2.0)]
    c.put(face*poly(c,[(x+.42,y+.50) for x,y in points]),(142,83,25))
    c.put(face*poly(c,[(x-.18,y-.30) for x,y in points]),(255,240,177))
    finish(c,face*poly(c,points),relief_palette,cx-4,cx+4)
    arc=[(cx+(rx-1.15)*math.cos(a),cy+(ry-1.15)*math.sin(a)) for a in np.linspace(3.5,5.0,25)]
    c.put(front*line(c,arc,.50),(255,244,191),.9)

def _key_frame(c):
    """Shared local drawing coordinates and lighting axis for warded keys."""
    angle=math.radians(38)
    ca,sa=math.cos(angle),math.sin(angle)
    origin=(15.5,15.4)
    def xy(u,v):
        return origin[0]+u*ca-v*sa,origin[1]+u*sa+v*ca
    def p(points):
        return poly(c,[xy(u,v) for u,v in points])
    def e(u,v,rx,ry):
        return p([(u+rx*math.cos(a),v+ry*math.sin(a)) for a in np.linspace(0,2*math.pi,64,endpoint=False)])
    def l(points,w):
        return line(c,[xy(u,v) for u,v in points],w)
    axis=-(c.x-origin[0])*sa+(c.y-origin[1])*ca
    return p,e,l,axis


def _crown_key(c, _k):
    """Royal gold key with a pierced crown bow and three teeth."""
    p,e,l,axis=_key_frame(c)
    palette=GOLD
    # Shaft and cut bit, with 3 distinct teeth on the Crown Key.
    shaft=[(-5.6,-1.9),(13.0,-1.9),(14.0,-1.1),(14.0,1.9),(-5.6,1.9)]
    bit=[(4.2,1.3),(14.0,1.3),(14.0,6.2),(11.5,6.2),(11.5,3.7),(10.2,3.7),(10.2,5.3),(7.7,5.3),(7.7,3.7),(6.5,3.7),(6.5,7.0),(4.2,7.0)]
    metal=union(p(shaft),p(bit))
    c.put(metal,INK)
    inside=union(p([(-5.2,-1.33),(12.8,-1.33),(13.45,-.85),(13.45,1.4),(-5.2,1.4)]),
                 p([(u*.97+.18,1.6+(v-1.6)*.87) for u,v in bit]))
    finish(c,metal*inside,palette,-2.0,6.7,axis=axis)
    c.put(metal*l([(-5.3,-1.2),(12.7,-1.2)],.38),palette[1],.8)
    # Shoulders join bow to shaft; the crown is a recognizable openworked bow,
    # not a solid blob with a crown stamp sitting on top of it.
    outline=[(-13.0,-6.1),(-10.2,-3.2),(-8.2,-6.8),(-6.0,-3.2),(-4.65,-5.75),(-3.45,-5.75),(-4.3,1.7),(-6.0,3.4),(-8.2,4.5),(-11.0,3.4),(-12.8,1.7)]
    # Round window in the crown body and clear notches between its points.
    hole=e(-8.4,.0,2.45,1.75)
    bow=p(outline)*(1-hole)
    inset=p([(-12.4,-4.9),(-10.2,-2.4),(-8.2,-5.6),(-6.0,-2.4),(-4.55,-4.65),(-4.9,1.3),(-6.4,2.8),(-8.2,3.9),(-10.7,2.8),(-12.25,1.3)])*(1-e(-8.4,.0,2.90,2.15))
    shell(c,bow,inset,palette,-6,4,axis=axis)
    c.put(bow*l([(-12.6,-2.4),(-4.0,-2.4)],.52),(255,235,158),.85)
    # Small red stone set into the solid lower band, not inside the aperture.
    c.put(bow*e(-8.2,3.0,.85,.68),(105,34,37))
    c.put(bow*e(-8.35,2.85,.54,.40),(243,113,99))
    # Collar over the shoulder is an integral cast ring.
    collar_mask=p([(-4.2,-2.5),(-2.6,-2.5),(-2.6,2.5),(-4.2,2.5)])
    c.put(collar_mask,INK)
    finish(c,p([(-3.85,-2.05),(-2.95,-2.05),(-2.95,2.05),(-3.85,2.05)]),palette,-2.1,2.1,axis=axis)


def _bronze_ward_key(c, _k):
    """A cast bronze ward key with a quatrefoil bow and an asymmetric stepped bit.

    Distinct from the royal gold key; the pierced bow is not a painted hole.
    """
    p,e,l,axis=_key_frame(c)
    aged=((73,49,37),(231,176,111),(159,106,61),(88,57,40))
    # Stepped bit with a real keyway notch, shaft rounded by directional light.
    blank=[(-6,-1.85),(12.8,-1.85),(14,-1.0),(14,1.4),(13.3,1.9),
           (13.3,6.4),(10.3,6.4),(10.3,4.2),(8.9,4.2),(8.9,7.0),(5.8,7.0),(5.8,1.85),(-6,1.85)]
    metal=p(blank)
    inset=p([(-5.6,-1.23),(12.55,-1.23),(13.45,-.7),(13.45,1.1),(12.72,1.6),
             (12.72,5.82),(10.88,5.82),(10.88,3.62),(8.32,3.62),(8.32,6.42),(6.38,6.42),(6.38,1.23),(-5.6,1.23)])
    shell(c,metal,inset,aged,-1.85,7,axis=axis)
    c.put(metal*l([(-5.3,-1.2),(12.45,-1.2)],.37),(251,199,129),.8)
    c.put(metal*l([(6.45,2.65),(12.8,2.65)],.45),(86,61,39),.85)
    # Four-lobed outer casting and an open ring inside, derived from one radial
    # profile so the thickness is consistent through the scallops.
    center=-9.0
    angles=np.linspace(0,2*math.pi,128,endpoint=False)
    def bow_outline(inset=0):
        return p([(center+(4.85+.50*math.cos(4*a)-inset)*math.cos(a),
                   (4.85+.50*math.cos(4*a)-inset)*math.sin(a)) for a in angles])
    hole=e(center,0,2.65,2.65)
    bow=bow_outline()*(1-hole)
    inner=bow_outline(.56)*(1-e(center,0,3.18,3.18))
    shell(c,bow,inner,aged,-5.4,5.4,axis=axis)
    # A narrow chased ridge with green-brown patina confined to its recess.
    groove=(bow_outline(.83)-bow_outline(1.20)).clip(0,1)*bow
    c.put(groove,(75,83,58),.86)
    shine=[(center+3.46*math.cos(a),3.46*math.sin(a)) for a in np.linspace(3.25,4.8,30)]
    c.put(bow*l(shine,.44),(249,194,127),.86)
    for u,v in ((center-4.0,0),(center,-4.0),(center,4.0)):
        c.put(bow*e(u,v,.48,.48),(85,63,43))
        c.put(bow*e(u-.10,v-.10,.26,.26),(204,155,94))
    # Shoulder ferrules physically join shaft to bow.
    for u in (-4.25,-2.95):
        rim=p([(u-.50,-2.48),(u+.50,-2.48),(u+.50,2.48),(u-.50,2.48)])
        c.put(rim,INK)
        finish(c,p([(u-.31,-2.05),(u+.31,-2.05),(u+.31,2.05),(u-.31,2.05)]),aged,-2.1,2.1,axis=axis)


def _ability_module(c, _k):
    """Rugged electronic program cartridge: keyed socket and visible circuitry."""
    # Gold edge connector with a physical dark insulating tongue.
    tongue=rounded(c,8.2,23.9,23.8,29.3,1.15)
    shell(c,tongue,rounded(c,8.8,24.2,23.2,28.75,.6),GREEN,8.2,23.8)
    for x in (10.3,12.6,14.9,17.2,19.5,21.8):
        contact=rounded(c,x-.69,25.5,x+.69,28.45,.24)
        finish(c,contact,GOLD,x-.69,x+.69)
        c.put(contact*rect(c,x-.51,25.8,x+.51,26.2),(255,237,157))
    # Chamfered enclosure has a thicker right-hand edge and a keyed notch.
    case=poly(c,[(4.1,7.4),(8.0,3.1),(24.1,3.1),(28.0,7.0),(28.0,22.4),(24.2,26.4),(7.8,26.4),(4.1,22.6)])
    inside=poly(c,[(4.75,7.65),(8.3,3.75),(23.85,3.75),(27.35,7.3),(27.35,22.1),(23.85,25.75),(8.15,25.75),(4.75,22.3)])
    shell(c,case,inside,STEEL,4.1,28)
    c.put(inside*poly(c,[(24.1,3.8),(27.35,7.3),(27.35,22.1),(23.85,25.75),(24.1,21.8)]),(58,73,84),.9)
    c.put(inside*line(c,[(5.25,7.7),(8.55,4.25),(23.5,4.25)],.48),(231,239,232),.92)
    well=rounded(c,7.4,6.7,24.5,23.7,1.7)
    c.put(well,(23,35,41))
    board=rounded(c,8.2,7.5,23.7,22.9,1.2)
    finish(c,board,((24,66,64),(90,154,127),(39,112,93),(20,62,66)),8.2,23.7)
    # Routed copper traces terminate at the chip contacts or at plated vias.
    traces=[[(9.5,9.4),(12.2,9.4),(12.2,11.6)],[(9.5,14.1),(10.8,14.1),(10.8,15.1),(12.5,15.1)],
            [(9.5,21.0),(11.0,21.0),(11.0,18.2),(12.5,18.2)],[(22.4,9.4),(19.8,9.4),(19.8,11.6)],
            [(22.4,14.1),(21.2,14.1),(21.2,15.1),(19.5,15.1)],[(22.4,21.0),(20.9,21.0),(20.9,18.2),(19.5,18.2)],
            [(15.2,20.2),(15.2,22.1)],[(17.2,20.2),(17.2,22.1)]]
    for pts in traces:
        c.put(board*line(c,pts,.47),(205,177,97),.95)
        x,y=pts[0]; c.put(board*ellipse(c,x,y,.48),(246,220,139))
        c.put(board*ellipse(c,x,y,.19),(37,76,65))
    # Socketed processor: dark ceramic with gold gullwing legs and an engraved
    # diamond mark. The broad central mark is legible at gameplay size.
    for y in (12.7,15.0,17.3,19.4):
        for x0,x1 in ((11.6,13.3),(18.7,20.4)):
            c.put(rounded(c,x0,y-.35,x1,y+.35,.18),(56,47,37))
            c.put(rect(c,x0+.16,y-.20,x1-.16,y+.20),(238,207,119))
    chip=rounded(c,12.7,11.1,19.3,20.8,.8)
    shell(c,chip,rounded(c,13.15,11.6,18.85,20.3,.45),((21,32,38),(89,110,112),(45,64,70),(21,35,43)),12.7,19.3)
    gem=poly(c,[(16,12.8),(18.45,15.8),(16,18.8),(13.55,15.8)])
    c.put(gem,(112,225,183))
    c.put(gem*poly(c,[(16,12.8),(16,15.8),(13.55,15.8)]),(213,255,227))
    c.put(gem*poly(c,[(16,15.8),(18.45,15.8),(16,18.8)]),(48,150,124))
    for x,y in ((6.5,7.6),(25.5,7.6),(6.5,22.1),(25.5,22.1)):
        screw(c,x,y,.69)


PIECES = {
    "pickup_health_cell": Piece((0,0,32,32),_health_cell,px=2,traits=("pickup","item")),
    "pickup_mana_cell": Piece((0,0,32,32),_mana_cell,px=2,traits=("pickup","item")),
    "pickup_spare_battery": Piece((0,0,32,32),_spare_battery,px=2,traits=("pickup","item")),
    "pickup_oil_can": Piece((0,0,32,32),_oil_can,px=2,traits=("pickup","item")),
    "pickup_service_can": Piece((0,0,32,32),_service_can,px=2,traits=("pickup","item")),
    "pickup_currency_coin": Piece((0,0,32,32),_currency_coin,px=2,traits=("pickup","item","currency")),
    "pickup_bronze_ward_key": Piece((0,0,32,32),_bronze_ward_key,px=2,traits=("pickup","key")),
    "pickup_crown_key": Piece((0,0,32,32),_crown_key,px=2,traits=("pickup","key")),
    "pickup_ability_module": Piece((0,0,32,32),_ability_module,px=2,traits=("pickup","item","ability")),
}

# Runtime fallback textures are alternate publications of these same objects.
ENTITY_PICKUPS = {
    "pickup_health": "pickup_health_cell",
    "pickup_currency": "pickup_currency_coin",
    "pickup_ability": "pickup_ability_module",
}


def render_pickup_frame(name, size=64):
    """Render the authored square at the requested integer pixel size."""
    return draw(name,replace(PIECES[name],px=size/32),{})


TARGETS = targets(PIECES,{})


def render_pickup_textures(out_dir, **opts):
    """Publish flat textures for runtime and inventory consumers."""
    del opts
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    outputs=[]
    for name in PIECES:
        path=out_dir/f"{name}.png"
        render_pickup_frame(name).save(path)
        outputs.append(path)
    return outputs


TARGETS["pickup_textures"]={
    "render":render_pickup_textures,
    "install_subdir":"props",
    "sheet_files":[f"{name}.png" for name in PIECES],
}
