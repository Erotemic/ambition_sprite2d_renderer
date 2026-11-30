"""World-object sheets for the Super Mary-O push.

These targets intentionally stay lightweight and data-driven so the repo can
swap in SMB1-like pickups / scenery without touching runtime code first.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ..super_mary_o_common import (
    BRICK,
    GAS_RED,
    GAS_RED_DARK,
    MILK_BLUE,
    MILK_WHITE,
    OUTLINE,
    PIPE_COPPER,
    PIPE_COPPER_DARK,
    PIPE_COPPER_LIGHT,
    STEEL,
    STEEL_DARK,
    WHITE,
    COIN_GOLD,
    COIN_GOLD_LIGHT,
    bottom_center_canvas,
    rasterize_logical,
)

FRAME = (96, 96)
LOGICAL = (28, 28)
SCALE = 3
LABEL_WIDTH = 120

WAND_PINK = (224, 72, 148, 255)
WAND_PINK_DARK = (139, 42, 96, 255)
WAND_VIOLET = (119, 83, 196, 255)
BRASS = (187, 119, 47, 255)
BRASS_LIGHT = (242, 190, 83, 255)
BRASS_DARK = (102, 62, 34, 255)
EMBER_ORANGE = (239, 91, 38, 255)
EMBER_YELLOW = (255, 218, 92, 255)
LANTERN_GLASS = (255, 174, 61, 145)
QUASAR_VIOLET = (109, 70, 203, 255)
QUASAR_INDIGO = (57, 44, 124, 255)
QUASAR_PINK = (236, 103, 182, 255)
QUASAR_CYAN = (117, 232, 249, 255)
QUASAR_CORE = (255, 240, 183, 255)


@dataclass(frozen=True)
class PropSpec:
    target_name: str
    display_name: str
    rows: List[Tuple[str, int, int]]
    renderer: Callable[[str, int, int], Image.Image]
    traits: Tuple[str, ...]



def _outlined_rect(px, x1, y1, x2, y2, *, fill, inset: float = 0.4) -> None:
    px.rect(x1, y1, x2, y2, fill=OUTLINE)
    ix1, iy1 = x1 + inset, y1 + inset
    ix2, iy2 = x2 - inset, y2 - inset
    if ix2 <= ix1 or iy2 <= iy1:
        px.rect(x1, y1, x2, y2, fill=fill)
        return
    px.rect(ix1, iy1, ix2, iy2, fill=fill)


def _star_points(
    cx: float,
    cy: float,
    outer_radius: float,
    inner_radius: float,
    *,
    rotation: float = -pi / 2.0,
) -> List[Tuple[float, float]]:
    points: List[Tuple[float, float]] = []
    for index in range(10):
        radius = outer_radius if index % 2 == 0 else inner_radius
        angle = rotation + index * pi / 5.0
        points.append((cx + cos(angle) * radius, cy + sin(angle) * radius))
    return points



def _pipe_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    bob = [0.0, -0.2, 0.0, 0.2][frame_idx % 4] if nframes > 1 else 0.0

    def painter(px) -> None:
        _outlined_rect(px, 7, 20 + bob, 21, 27 + bob, fill=PIPE_COPPER)
        _outlined_rect(px, 5, 11 + bob, 23, 17 + bob, fill=PIPE_COPPER)
        px.rect(5.8, 12.0 + bob, 9.0, 16.2 + bob, fill=PIPE_COPPER_LIGHT)
        px.rect(10.0, 12.0 + bob, 13.8, 16.2 + bob, fill=PIPE_COPPER)
        px.rect(14.5, 12.0 + bob, 22.0, 16.2 + bob, fill=PIPE_COPPER_DARK)
        px.rect(19.2, 11.6 + bob, 22.0, 27.0 + bob, fill=PIPE_COPPER_DARK)
        px.rect(6.0, 18.0 + bob, 20.0, 19.0 + bob, fill=PIPE_COPPER_LIGHT)
        px.rect(8.2, 13.8 + bob, 20.0, 15.0 + bob, fill=(0, 0, 0, 110))

    sprite = rasterize_logical(LOGICAL, SCALE, painter)
    frame = bottom_center_canvas(sprite, FRAME)
    return frame



def _milk_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A folded gable-top milk carton with a printed blue dairy label."""
    del animation, nframes
    bob = [0.0, -.4, -1., -.7][frame_idx % 4]
    paper = (255, 250, 231, 255)
    shade = (185, 207, 225, 255)
    blue = (48, 106, 184, 255)
    deep = (35, 66, 121, 255)

    def painter(px) -> None:
        def poly(points, fill, outline=None, width=.45):
            px.polygon([(x, y+bob) for x,y in points], fill=fill, outline=outline, width=width)
        def line(points, fill, width=.4):
            px.line([(x,y+bob) for x,y in points], fill=fill, width=width)
        # The front and side share one silhouette. Top folds meet a crimp,
        # rather than drawing the carton as a separate triangle on a box.
        poly([(8.5,9.7),(10.9,6.7),(10.9,5.8),(17.1,5.8),
              (17.1,6.7),(20,9.2),(20,21.9),(17.8,23.2),(8.5,22.3)], paper, OUTLINE, .65)
        poly([(17.5,10.5),(20,9.2),(20,21.9),(17.8,23.2)], shade, OUTLINE)
        poly([(8.5,9.7),(10.9,6.7),(16.1,6.7),(17.5,10.5)], paper, OUTLINE)
        poly([(16.1,6.7),(17.1,6.7),(20,9.2),(17.5,10.5)], shade, OUTLINE)
        poly([(10.9,5.8),(17.1,5.8),(17.1,6.7),(10.9,6.7)], MILK_BLUE, OUTLINE, .35)
        line([(11.3,6.05),(16.7,6.05)], WHITE, .3)
        # Printed wrap continues around the visible side of the carton.
        poly([(9,13),(17.4,13.6),(17.4,20.1),(9,19.4)], blue)
        poly([(17.9,13.5),(19.6,12.6),(19.6,19.1),(17.9,20.1)], deep)
        line([(9.4,13.4),(17,14)], (120,177,232,255), .4)
        # A droplet emblem, not tiny unreadable letters.
        poly([(13.1,14.35),(14.8,16.4),(14.8,17.3),(14,18.1),
              (12.3,18.0),(11.6,17.15),(11.8,16.25)], WHITE)
        line([(12.35,16.7),(12.55,17.2),(13.1,17.45)], shade, .3)
        line([(9.3,11),(9.3,12.4)], WHITE, .55)
        line([(9.3,20.5),(9.3,21.75),(16.9,22.4)], shade, .4)

    return bottom_center_canvas(rasterize_logical(LOGICAL, SCALE, painter), FRAME)


def _gas_tank_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A red jerrycan: open handle, sealed cap, pressed metal stiffeners."""
    del animation, nframes
    bob = [0.0, -.4, -.9, -.7][frame_idx % 4]
    bright = (251, 133, 102, 255)
    red = (215, 64, 52, 255)
    dark = (124, 37, 38, 255)
    steel_hi = (222, 228, 226, 255)

    def painter(px) -> None:
        def poly(points, fill, outline=None, width=.5):
            px.polygon([(x,y+bob) for x,y in points], fill=fill, outline=outline, width=width)
        def line(points, fill, width=.4):
            px.line([(x,y+bob) for x,y in points], fill=fill, width=width)
        # Handle has actual transparent clearance. Draw its three connected
        # rails before the tank, so the body occludes the roots.
        line([(10.0,11.3),(10.0,8.65),(10.8,7.7),(15.3,7.7),(16.1,8.6),(16.1,11.0)], OUTLINE, 2.0)
        line([(10.0,11.3),(10.0,8.65),(10.8,7.7),(15.3,7.7),(16.1,8.6),(16.1,11.0)], dark, 1.25)
        line([(10.2,8.65),(10.9,7.9),(15.25,7.9)], bright, .45)
        # Short angled filling neck and capped closure.
        poly([(17.1,10.8),(17.5,8.7),(19.2,8.15),(20.2,9.6),(19.0,11.6)], dark, OUTLINE)
        poly([(16.9,8.4),(19.35,7.35),(20.15,7.7),(20.7,9.0),(18.0,10.05)], STEEL, OUTLINE, .55)
        line([(17.75,8.55),(19.65,7.8)], steel_hi, .45)
        line([(18.7,8.4),(19.25,9.25)], STEEL_DARK, .35)
        # Chamfered can with a raised rolled seam and a darker side panel.
        poly([(8.0,11.9),(9.4,10.4),(17.0,10.4),(20.0,11.7),(20.0,21.7),
              (18.7,23.1),(9.2,23.1),(8.0,21.8)], red, OUTLINE, .7)
        poly([(17.45,11.15),(19.5,12.0),(19.5,21.5),(18.35,22.6),(17.45,22.6)], dark)
        line([(8.9,12.3),(9.85,11.3),(16.8,11.3)], bright, .55)
        line([(8.9,12.6),(8.9,21.25),(9.6,22.1)], (242,104,83,255), .45)
        line([(9.8,22.1),(17.0,22.1)], GAS_RED_DARK, .5)
        # Pressed X-shaped reinforcement, lit on the upper edge and shaded
        # on the lower edge. No translucent highlight across the whole can.
        line([(10.2,13.5),(16.4,20.7)], dark, 1.4)
        line([(10.2,20.7),(16.4,13.5)], dark, 1.4)
        line([(10.45,13.4),(16.4,20.3)], bright, .4)
        line([(10.3,20.25),(16.25,13.35)], bright, .4)
        poly([(13.3,15.65),(14.6,16.9),(13.3,18.2),(12.0,16.9)], red, dark, .35)

    return bottom_center_canvas(rasterize_logical(LOGICAL, SCALE, painter), FRAME)


def _spark_blossom_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A fire-flower with glowing, flame-shaped petals and a living ember."""
    del animation, nframes
    phase = frame_idx % 4 * pi/2
    bob = -.45 + .45*cos(phase)
    pulse = .5 - .5*cos(phase)
    cx, cy = 14., 12.0+bob
    petal_edge = (114,41,41,255)
    orange = (247,111,37,255)
    yellow = (255,205,69,255)
    cream = (255,247,185,255)
    leaf_dark = (35,75,48,255)
    leaf = (66,151,71,255)
    leaf_hi = (147,218,93,255)

    def painter(px) -> None:
        # Roots stay on the old ground line; the stem bends into the bloom.
        stem = [(14.1,22.5),(13.8,19.0),(14.2,15.1+bob)]
        px.line(stem, fill=OUTLINE, width=2.1)
        px.line(stem, fill=leaf, width=1.25)
        px.line([(13.65,21.7),(13.45,19.0),(13.85,16+bob)], fill=leaf_hi, width=.35)
        for sign,y in ((-1,18.8),(1,20.2)):
            def point(x,dy): return (14+sign*x,y+dy)
            px.polygon([point(0,0),point(2,-2),point(4.6,-2.3),point(6,-3),
                        point(5.5,-.5),point(3.4,1),point(1.3,1)], fill=leaf, outline=leaf_dark, width=.55)
            px.line([point(.7,0),point(3,-.5),point(5.1,-2.15)], fill=leaf_hi, width=.45)
        # Five tapered petals with a small repeating flex. The roots overlap
        # beneath the core, so no seams open up when the bloom pulses.
        for i in range(5):
            a = -pi/2+i*2*pi/5
            stretch = 1+.07*cos(phase+i*2*pi/5)
            def point(x,y):
                return cx+cos(a)*y*stretch-sin(a)*x, cy+sin(a)*y*stretch+cos(a)*x
            def petal(points,color,outline=None,width=.45):
                px.polygon([point(x,y) for x,y in points],fill=color,outline=outline,width=width)
            petal([(-2.0,1.25),(-2.65,3.25),(-1.85,5.0),(-.5,5.8),(.1,6.5),
                   (1.9,4.95),(2.7,3.15),(1.65,1.1)], orange,petal_edge,.6)
            petal([(-1.45,2),(-1.95,3.45),(-.85,4.7),(.1,5.65),(1.5,4.25),(1.7,2.8),(.95,1.8)], yellow)
            petal([(-.8,2.25),(-.9,3.7),(.05,4.8),(.55,3.6),(.65,2.0)], cream)
        px.ellipse(cx-3.15,cy-3.15,cx+3.15,cy+3.15,fill=petal_edge,outline=OUTLINE,width=.45)
        px.ellipse(cx-2.7,cy-2.7,cx+2.7,cy+2.7,fill=orange)
        r=1.6+.35*pulse
        px.ellipse(cx-r,cy-r,cx+r,cy+r,fill=yellow)
        px.polygon([(cx+.25,cy-1.75),(cx+1.05,cy-.1),(cx+.65,cy+.95),
                    (cx-.6,cy+1.05),(cx-1.1,cy+.1),(cx-.7,cy-.55)],fill=cream)
        # Two sparks brighten in place, without a hard circular halo.
        for x,y,b in ((6.6,7.5,pulse),(21.6,8.7,1-pulse)):
            if b>.2:
                r=.45+.35*b
                px.line([(x-r,y),(x+r,y)],fill=yellow,width=.35)
                px.line([(x,y-r),(x,y+r)],fill=cream,width=.35)

    return bottom_center_canvas(rasterize_logical(LOGICAL, SCALE, painter), FRAME)


def _star_wand_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """Starlight wand: an enamel grip, gilded crown, and inset pink jewel."""
    del animation, nframes
    phase = 2*pi*(frame_idx % 6)/6
    bob = -.45+.45*cos(phase)
    pulse = .5-.5*cos(phase)
    gold_dark=(142,78,37,255)
    gold=(247,190,65,255)
    gold_hi=(255,244,154,255)
    violet=(100,65,158,255)
    violet_dark=(55,35,101,255)
    pink_hi=(255,182,225,255)
    cx,cy=17.15,8.1+bob
    # All grip geometry is defined along the same rigid diagonal shaft.
    def point(x,y):
        return (cx+.85*x-.53*y,cy+.53*x+.85*y)

    def painter(px) -> None:
        def poly(points,color,outline=None,width=.45):
            px.polygon([point(x,y) for x,y in points],fill=color,outline=outline,width=width)
        def line(points,color,width):
            px.line([point(x,y) for x,y in points],fill=color,width=width)
        # Tapered handle, contrasting edges, two metal bands and end cap.
        poly([(-1.05,3.6),(1.05,3.6),(1.35,16.7),(.8,18.2),(-.8,18.2),(-1.35,16.7)], violet_dark,OUTLINE,.6)
        poly([(-.82,4.2),(.67,4.2),(.88,16.7),(-.95,16.7)], WAND_PINK)
        line([(-.52,4.8),(-.62,16.4)],pink_hi,.5)
        for y in (6.5,15.7):
            poly([(-1.45,y),(1.45,y),(1.45,y+.85),(-1.45,y+.85)],gold, gold_dark,.3)
            line([(-1.2,y+.15),(.9,y+.15)],gold_hi,.3)
        poly([(-1.25,17), (1.25,17), (1.7,17.9),(0,19),(-1.7,17.9)],gold,OUTLINE,.45)
        poly([(-.75,17.55),(0,17.15),(.75,17.55),(0,18.4)],violet)
        # Ornate symmetrical ribbon shoulders stay attached to the crown.
        for s in (-1,1):
            poly([(s*.4,4.15),(s*2.3,3.9),(s*4.1,3.1),(s*3.65,5.0),
                  (s*2.05,6.2),(s*.55,5.3)],WAND_PINK_DARK,OUTLINE,.45)
            poly([(s*.9,4.5),(s*3.35,3.9),(s*2.4,5.25),(s*1.55,5.2)],WAND_PINK)
            line([(s*1.3,4.55),(s*2.9,4.15)],pink_hi,.32)
        # A bevel follows the star itself; highlight planes are fixed to it.
        star=_star_points(cx,cy,5.6,2.7)
        px.polygon(star,fill=gold_dark,outline=OUTLINE,width=.55)
        px.polygon(_star_points(cx,cy,4.8,2.35),fill=gold)
        for i in range(5):
            tip=star[2*i]
            inner=star[(2*i-1)%10]
            px.polygon([(cx,cy),((tip[0]+cx)*.5,(tip[1]+cy)*.5),
                        ((inner[0]+cx)*.5,(inner[1]+cy)*.5)],fill=gold_hi if i in (0,3,4) else (224,142,51,255))
        # Faceted rose jewel, not a flat circular spot.
        px.polygon([(cx,cy-1.85),(cx+1.7,cy-.45),(cx+1.0,cy+1.45),
                    (cx-1.0,cy+1.45),(cx-1.7,cy-.45)],fill=WAND_PINK_DARK,outline=gold_dark,width=.4)
        gem=(247, int(100+80*pulse),int(180+40*pulse),255)
        px.polygon([(cx,cy-1.45),(cx+1.3,cy-.35),(cx,cy+.3),(cx-1.3,cy-.35)],fill=gem)
        px.polygon([(cx-.65,cy-.8),(cx,cy-1.4),(cx+.4,cy-.65),(cx,cy-.25)],fill=WHITE)
        for x,y,p in ((23.5,4.3,.5+.5*sin(phase)),(11.0,5.9,.5-.5*sin(phase))):
            r=.45+.65*p
            px.line([(x-r,y+bob),(x+r,y+bob)],fill=gold_hi,width=.35)
            px.line([(x,y+bob-r),(x,y+bob+r)],fill=WHITE,width=.35)

    return bottom_center_canvas(rasterize_logical(LOGICAL, SCALE, painter), FRAME)


def _cinder_beacon_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """Brass lantern with a live flame enclosed by a rigid glass cage."""
    del animation, nframes
    phase = (frame_idx % 4)*pi/2
    bob = -.4+.4*cos(phase)
    flicker = .5-.5*cos(phase)
    brass_mid=(190,122,47,255)
    brass_hi=(255,214,124,255)
    brass_shadow=(96,56,39,255)
    glass_dark=(103,46,35,255)
    glass_lit=(189,93,39,255)

    def painter(px) -> None:
        def poly(points,fill,outline=None,width=.5):
            px.polygon([(x,y+bob) for x,y in points],fill=fill,outline=outline,width=width)
        def line(points,fill,width=.4):
            px.line([(x,y+bob) for x,y in points],fill=fill,width=width)
        # Open forged carrying loop with a highlight on the outer edge.
        handle=[(10.35,10.0),(10.35,7.1),(11.55,5.45),(14,4.5),(16.45,5.45),(17.65,7.1),(17.65,10)]
        line(handle,OUTLINE,2.0)
        line(handle,brass_mid,1.3)
        line([(10.55,7.2),(11.75,5.6),(14,4.75),(16.2,5.6)],brass_hi,.45)
        # Enclosed chamber, opaque lit glass rather than alpha haze.
        poly([(10.25,10.8),(17.75,10.8),(19.0,20.3),(9,20.3)],glass_dark,OUTLINE,.7)
        poly([(11.1,11.6),(16.85,11.6),(17.9,19.5),(10.15,19.5)],glass_lit)
        poly([(11.5,12.1),(13.5,12.1),(13.15,19.5),(10.5,19.5)],(226,139,57,255))
        poly([(15.2,12.0),(16.8,12.0),(17.65,19.5),(15.1,19.5)],(150,65,32,255))
        # Wick and asymmetric moving flame behind the glass ribs.
        line([(13,19.0),(15,19.0)],brass_shadow,.85)
        flame=[(14+sin(phase)*.65,12.9-.85*flicker),(14.9,15.35),(16.0,16.65),
               (15.8,18.0),(14.7,19.0),(13,19.0),(12,18.05),(12.05,16.4),(13.25,15.15)]
        poly(flame,EMBER_ORANGE)
        poly([(14.0,14.55-.4*flicker),(14.55,16.2),(15.05,17.0),(14.8,18.0),
              (13.3,18.0),(12.95,17.0)],EMBER_YELLOW)
        poly([(13.8,16.0),(14.45,17.25),(14.15,18.05),(13.45,17.7)],(255,249,200,255))
        # Metal ribs occlude flame; diagonal glass reflection confined to pane.
        for points in ([(10.5,11.1),(9.5,20.1)],[(17.55,11.1),(18.55,20.1)]):
            line(points,OUTLINE,1.5)
            line(points,brass_mid,.95)
        line([(10.35,11.4),(9.65,19.9)],brass_hi,.35)
        line([(17.45,11.4),(18.15,19.9)],brass_hi,.35)
        line([(11.65,12.3),(11.35,14.1)],(255,214,126,255),.45)
        # Recessed chimney cap and broad stepped base, drawn last to hide seams.
        poly([(8.6,10.25),(10.4,8.65),(12.2,8.15),(15.8,8.15),(17.6,8.65),(19.4,10.25),
              (18.5,11.65),(9.5,11.65)],brass_mid,OUTLINE,.65)
        poly([(9.3,10.2),(11.1,9.0),(16.9,9.0),(18.7,10.2)],brass_hi)
        line([(10,11.15),(18,11.15)],brass_shadow,.5)
        poly([(9.05,19.9),(18.95,19.9),(19.7,21.4),(18.4,23),(9.6,23),(8.3,21.4)],brass_mid,OUTLINE,.65)
        poly([(9.35,20.4),(18.65,20.4),(19,21.1),(9,21.1)],brass_hi)
        line([(9.6,22.35),(18.4,22.35)],brass_shadow,.6)
        for x in (10.4,17.6):
            px.ellipse(x-.35,21.15+bob,x+.35,21.85+bob,fill=brass_shadow)

    return bottom_center_canvas(rasterize_logical(LOGICAL, SCALE, painter), FRAME)


def _cosmic_quasar_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A pocket-sized active galactic nucleus: hot disk, core and twin jets.

    Retain the small pickup's six-frame flipbook: the plasma streams and
    moving highlights are deforming emissive art, not rigid sprite parts.
    All motion shares one center and axis; no orbiting mote teleports at
    the loop seam. The game owns the pickup's movement and invincibility.
    """
    del animation
    phase = 2.0 * pi * (frame_idx % max(1, nframes)) / max(1, nframes)
    cx, cy = 14.0, 12.8 - 0.35 * sin(phase)
    tilt = -pi / 11.0
    ct, st = cos(tilt), sin(tilt)
    midnight = (36, 26, 86, 255)
    blue = (70, 104, 215, 255)
    ice = (201, 251, 255, 255)
    gold = (255, 183, 91, 255)
    hot = (255, 249, 217, 255)

    def project(x: float, y: float) -> Tuple[float, float]:
        return cx + ct*x - st*y, cy + st*x + ct*y

    def painter(px) -> None:
        def poly(points, color, outline=None, width=0.4):
            px.polygon([project(x, y) for x, y in points],
                       fill=color, outline=outline, width=width)

        def ellipse_points(rx, ry, start=0.0, sweep=2*pi, count=48):
            return [project(rx*cos(start+sweep*i/count),
                            ry*sin(start+sweep*i/count)) for i in range(count+1)]

        def disk(rx, ry, color, outline=None):
            px.polygon(ellipse_points(rx, ry), fill=color, outline=outline, width=.45)

        def arc(rx, ry, start, sweep, color, width):
            px.line(ellipse_points(rx, ry, start, sweep, 24), fill=color, width=width)

        def dot(x, y, r, color):
            u, v = project(x, y)
            px.ellipse(u-r, v-r, u+r, v+r, fill=color)

        # Bipolar jets share the disk normal. Their outer silhouette stays
        # nearly fixed while luminous knots travel outward along both beams.
        def jet(sign):
            length = 8.6 + .35*cos(phase + (0 if sign < 0 else pi))
            def shape(points, color):
                poly([(x, sign*y) for x, y in points], color)
            shape([(-1.6, .3), (-1.05, 3.0), (-1.6, 5.9), (-.8, length-.9),
                   (0, length), (.8, length-.9), (1.55, 5.9),
                   (1.05, 3.0), (1.6, .3)], midnight)
            shape([(-1.1, .3), (-.65, 3.0), (-1.0, 5.8), (0, length-.35),
                   (1.0, 5.8), (.65, 3.0), (1.1, .3)], QUASAR_VIOLET)
            shape([(-.8, .4), (-.35, 3.3), (-.65, 5.9), (0, length-.85),
                   (.65, 5.9), (.35, 3.3), (.8, .4)], QUASAR_CYAN)
            shape([(-.4, .45), (0, 7.15), (.4, .45)], ice)
            for j in range(2):
                t = ((phase / (2*pi) + .5*j) % 1.0)
                y = 2.0 + 5.8*t
                r = .46 * sin(pi*t)
                if r > .12:
                    dot(0, sign*y, r, WHITE)

        jet(-1)
        jet(1)
        # A real projected disk, rather than a horizontal bar crossing a star.
        # The dark rim defines the silhouette on both bright and dark rooms.
        disk(8.65, 3.35, midnight, OUTLINE)
        disk(8.05, 2.91, QUASAR_INDIGO)
        disk(7.1, 2.55, QUASAR_VIOLET)
        disk(5.4, 1.95, QUASAR_PINK)
        disk(3.4, 1.35, gold)
        # Rotating accretion streams: short nested arcs are phase-offset
        # across hot/cool bands, but remain in the disk's local plane.
        for j in range(3):
            a = phase + j*2*pi/3
            arc(7.45, 2.69, a, .76, blue, .65)
            arc(6.45, 2.28, a+.47, .94, QUASAR_CYAN, .43)
            arc(4.85, 1.71, a+.9, .88, QUASAR_CORE, .51)
        # A permanent luminous near edge and a hot central point. Draw the
        # back half of the disk before the core and the near rim after it.
        arc(8.02, 2.96, .22, pi-.44, QUASAR_PINK, .5)
        arc(6.94, 2.48, .34, pi-.68, (247, 174, 230, 255), .35)
        r = 1.95 + .14*cos(phase)
        dot(0, 0, r+.64, QUASAR_PINK)
        dot(0, 0, r+.23, gold)
        dot(0, 0, r, QUASAR_CORE)
        dot(-.12, -.12, r*.7, hot)
        # Small four-point diffraction glint, not a second opaque star shell.
        poly([(0, -3.7), (.48, -.75), (2.8, 0), (.48, .68), (0, 3.4),
              (-.48, .68), (-2.8, 0), (-.48, -.75)], hot)
        dot(0, 0, .74, WHITE)
        # Near-side highlights below the nucleus give the disk visible depth.
        arc(4.6, 1.78, .48, pi-.96, gold, .45)
        arc(7.7, 2.8, phase, .43, ice, .44)

        # Two restrained diffraction flecks. Their brightness breathes in
        # place, rather than jumping among disconnected orbital positions.
        for x, y, p in ((-8.1, -5.9, phase), (8.0, 6.1, phase+pi)):
            size = .65 + .25*cos(p)
            color = ice if cos(p) > 0 else QUASAR_CYAN
            poly([(x, y-size), (x+.22, y-.22), (x+size, y),
                  (x+.22, y+.22), (x, y+size), (x-.22, y+.22),
                  (x-size, y), (x-.22, y-.22)], color)

    sprite = rasterize_logical(LOGICAL, SCALE, painter)
    return bottom_center_canvas(sprite, FRAME)


def _coin_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    """A double-sided gold coin with projected relief and a solid milled rim."""
    # Both faces carry the same upright denomination. A half-turn repeats the
    # artwork, so six equally spaced frames give a true edge-on sample.
    yaw = 0.0 if animation == "idle" else pi*(frame_idx % 6)/6
    face = abs(cos(yaw))
    depth = sin(yaw)
    cx,cy=14.,14.5
    rx=4.7*face
    ry=6.05
    thick=1.0*depth
    gold_dark=(139,78,26,255)
    gold_side=(197,130,31,255)
    gold_mid=(245,181,43,255)
    gold_hi=(255,233,117,255)
    gold_shadow=(221,142,33,255)

    def painter(px) -> None:
        def oval(x,r1,r2,fill,outline=None,width=.5):
            px.ellipse(x-r1,cy-r2,x+r1,cy+r2,fill=fill,outline=outline,width=width)
        # The face center shifts by half the projected thickness. At the
        # edge-on sample the coin is only its solid rim; no floating numeral.
        if face < .01:
            px.rounded_rect(cx-thick,cy-ry,cx+thick,cy+ry,radius=.55,
                            fill=gold_side,outline=OUTLINE,width=.6)
            px.line([(cx-.35,cy-ry+.8),(cx-.35,cy+ry-.8)],fill=gold_hi,width=.45)
            for y in range(-4,5,2):
                px.line([(cx-.05,cy+y),(cx+.55,cy+y)],fill=gold_dark,width=.4)
            return
        front=cx-(.5*thick if cos(yaw)>=0 else -.5*thick)
        back=2*cx-front
        # Extruded rim behind the facing side. The mills remain on the rim.
        if thick>.1:
            oval(back,rx,ry,gold_side,OUTLINE,.65)
            px.rect(min(front,back),cy-ry+.35,max(front,back),cy+ry-.35,fill=gold_side)
        oval(front,rx,ry,gold_mid,OUTLINE,.65)
        if face>.22:
            oval(front,max(.25,rx-.55*face),ry-.65,gold_hi)
            oval(front,max(.25,rx-1.05*face),ry-1.3,gold_shadow)
            oval(front,max(.25,rx-1.55*face),ry-1.85,gold_mid)
            # Recessed denomination with one bright edge, foreshortened with
            # the face rather than drawn at a fixed screen-space width.
            def p(x,y): return (front+x*face,cy+y)
            px.polygon([p(-1.7,-1.9),p(-.25,-3.1),p(.8,-3.1),p(.8,2.15),
                        p(1.85,2.15),p(1.85,3.05),p(-1.3,3.05),p(-1.3,2.15),
                        p(-.55,2.15),p(-.55,-1.55),p(-1.45,-1.05)],fill=gold_dark)
            px.line([p(-1.45,-1.9),p(-.25,-2.85),p(.55,-2.85)],fill=gold_hi,width=.35)
            # A short curved bevel highlight, confined to the gold face.
            pts=[(front+rx*.85*cos(a*pi/180),cy+(ry-.8)*sin(a*pi/180)) for a in range(205,285,10)]
            px.line(pts,fill=(255,249,190,255),width=.45)
        if thick>.2:
            side=1 if back>front else -1
            for y in (-4,-2,0,2,4):
                x=front+side*rx*(max(0.,1-(y/ry)**2)**.5)
                px.line([(x+side*.15,cy+y),(x+side*.65*thick,cy+y-.25)],fill=gold_dark,width=.3)

    sprite=rasterize_logical(LOGICAL,SCALE,painter)
    return bottom_center_canvas(sprite,FRAME,offset_y=-4)


SPECS: Dict[str, PropSpec] = {
    "super_mary_o_pipe": PropSpec(
        target_name="super_mary_o_pipe",
        display_name="Mary Pipe",
        rows=[("idle", 1, 150)],
        renderer=_pipe_frame,
        traits=("scenery", "pipe", "retro"),
    ),
    "super_mary_o_milk_carton": PropSpec(
        target_name="super_mary_o_milk_carton",
        display_name="Milk Carton Power-Up",
        rows=[("idle", 4, 125)],
        renderer=_milk_frame,
        traits=("pickup", "milk", "powerup", "retro"),
    ),
    "super_mary_o_spark_blossom": PropSpec(
        target_name="super_mary_o_spark_blossom",
        display_name="Spark Blossom Power-Up",
        rows=[("idle", 4, 125)],
        renderer=_spark_blossom_frame,
        traits=("pickup", "spark", "powerup", "retro"),
    ),
    "super_mary_o_star_wand": PropSpec(
        target_name="super_mary_o_star_wand",
        display_name="Starlight Wand Power-Up",
        rows=[("idle", 6, 90)],
        renderer=_star_wand_frame,
        traits=("pickup", "wand", "star", "invincibility", "magic", "retro"),
    ),
    "super_mary_o_cinder_beacon": PropSpec(
        target_name="super_mary_o_cinder_beacon",
        display_name="Cinder Beacon",
        rows=[("idle", 4, 115)],
        renderer=_cinder_beacon_frame,
        traits=("pickup", "lantern", "fire", "magic", "retro"),
    ),
    "super_mary_o_cosmic_quasar": PropSpec(
        target_name="super_mary_o_cosmic_quasar",
        display_name="Cosmic Quasar",
        rows=[("idle", 6, 90)],
        renderer=_cosmic_quasar_frame,
        traits=("pickup", "quasar", "cosmic", "invincibility", "magic", "retro"),
    ),
    "super_mary_o_gasoline_tank": PropSpec(
        target_name="super_mary_o_gasoline_tank",
        display_name="Gasoline Tank Power-Up",
        rows=[("idle", 4, 125)],
        renderer=_gas_tank_frame,
        traits=("pickup", "gasoline", "powerup", "retro"),
    ),
    "super_mary_o_coin": PropSpec(
        target_name="super_mary_o_coin",
        display_name="Mary Coin",
        rows=[("idle", 1, 120), ("spin", 6, 85)],
        renderer=_coin_frame,
        traits=("pickup", "coin", "currency", "retro"),
    ),
}



def _actor_metadata(spec: PropSpec) -> dict:
    return {
        "actor": {"character_id": f"prop_{spec.target_name}", "display_name": spec.display_name},
        "body": {
            "body_plan": "StaticProp",
            "body_kind": "Pickup",
            "mass_class": "Light",
            "locomotion_hint": "None",
            "traits": list(spec.traits),
        },
        "tags": list(spec.traits),
    }



def _render_spec(spec: PropSpec, out_dir: str | Path) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs = build_sheet(
        target=spec.target_name,
        rows=spec.rows,
        render_fn=spec.renderer,
        out_dir=out_dir,
        frame_size=FRAME,
        label_width=LABEL_WIDTH,
        auto_crop=False,
        actor_metadata=_actor_metadata(spec),
    )
    return [
        outputs[k]
        for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")
    ]



def render(out_dir: str | Path, **opts) -> List[Path]:
    rendered: List[Path] = []
    for spec in SPECS.values():
        rendered.extend(_render_spec(spec, out_dir))
    return rendered


TARGETS = {
    name: {"render": (lambda out_dir, _spec=spec, **opts: _render_spec(_spec, out_dir)), "actor_metadata": _actor_metadata(spec)}
    for name, spec in SPECS.items()
}
