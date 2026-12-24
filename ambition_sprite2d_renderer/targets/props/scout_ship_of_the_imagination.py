"""Scout's personal Ship of the Imagination, a storybook rocket made real.

Opaque shell, magical boarding threshold, articulated fins/antenna/landing
gear, and independently selectable visual modules. This is exterior authoring only; the game owns room entry, flight,
collision and summoning. Carl's and Scout's ships are independent targets.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache, partial
from copy import deepcopy
import math
from pathlib import Path

from PIL import Image

from ...authoring import rigdoc
from ...authoring.common_draw import Canvas, draw_curve, draw_star, stroke_curve
from ...authoring.part_flipbook import keep_distinct, publish_rig_flipbook
from ...authoring.portrait import PortraitClip, render_canonical_portrait, write_portrait_sheet
from ...authoring.rig import frame_phase, smoothstep_between
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.measure import body_metrics_for_box
from .carl_stargan_vfx import STAR_GOLD, STAR_WHITE, PALE_BLUE_HI

TARGET_NAME = 'scout_ship_of_the_imagination'
FRAME_SIZE = (304, 208)
ROWS = [('idle', 8, 125), ('flight', 12, 80), ('summon', 21, 65),
        ('dismiss', 21, 65), ('hatch_open', 9, 65), ('hatch_close', 9, 65)]
LOOPS = {'idle', 'flight'}
TWEEN_ROWS = ['idle', 'flight', 'hatch_open', 'hatch_close']
# The pressure hull, down to the soles of the landing gear so that it stands on
# them: no fins, antenna, or magical exhaust in the box.
BODY_BOX = (76, 64, 266, 168)
S = 3
CENTER = (169., 106.)
NOZZLE = (78., 106.)
DORSAL = (125., 72.)
VENTRAL = (123., 139.)
ANTENNA = (137., 65.)
HATCH = (172., 105.)
DOOR_PIVOT = HATCH
CHARM = (184., 141.)
FOOT_REAR = (120., 138.)
FOOT_FRONT = (209., 138.)
INK = '#292b41'
DEEP = '#252a43'
NAVY = '#465478'
BLUE = '#748eab'
RED = '#cb5260'
RED_HI = '#ed807b'
RED_D = '#8c354c'
CREAM = '#f6e5bd'
WHITE = '#fff5da'
TAN = '#c9a782'
GOLD = '#f0b94e'
GOLD_HI = '#ffe19a'
LILAC = '#b9a7ef'
VIOLET = '#7661ba'

ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': "Scout's Ship of the Imagination"},
    'body': {'body_plan': 'Prop', 'body_kind': 'Device', 'locomotion_hint': 'Static',
             'traits': ['prop', 'spacecraft', 'magic']},
    'brain': {'default_preset': 'stand_still'},
    'actions': {'default_preset': 'peaceful'},
    'animation_bindings': {'default': {'animation': 'idle', 'events': []}},
    'tags': ['prop', 'spacecraft', 'magic'],
    'authoring_description': 'A compact retro rocket with a paper-fold silhouette, star antenna, opaque pressure shell and an animated magical boarding hatch.',
}

# Broad five-point star for enamel badges. The existing draw_star helper is
# used for the thinner, four-point magical glints.
def _badge(c, p, r, angle=-90):
    x,y = p
    pts = [(x+math.cos(math.radians(angle+i*36))*r*(1 if i%2==0 else .52),
            y+math.sin(math.radians(angle+i*36))*r*(1 if i%2==0 else .52))
           for i in range(10)]
    c.poly(pts,GOLD,INK,1.6)
    c.poly([p,pts[0],pts[1],pts[2]],GOLD_HI,None)
    c.poly([p,pts[4],pts[5],pts[6]],'#d38d35',None)
    c.poly([p,pts[8],pts[9],pts[0]],'#fff0b9',None)


HULL = [(82,86),(98,72),(128,65),(161,65),
        (207,63),(241,76),(260,96),
        (266,102),(266,110),(260,116),
        (239,137),(202,147),(161,147),
        (127,147),(98,140),(82,126),
        (76,120),(76,92),(82,86)]


def _far_fin(c):
    # Far horizontal fin is visible above the tail in the slight side-on
    # projection; the main fin is a much larger folded paper shape.
    c.poly([(92,80),(75,53),(98,56),(139,80)], '#9a849e',INK,2.3)
    c.poly([(78,57),(99,60),(128,77),(96,74)],'#d8b2ad',None)


def _top_fin(c):
    c.poly([(91,78),(78,37),(91,38),(146,74)],CREAM,INK,2.5)
    c.poly([(78,37),(106,60),(146,74),(91,78)],TAN,None)
    c.poly([(81,40),(91,40),(139,71),(106,60)],WHITE,None)
    c.poly([(84,56),(99,65),(116,74),(91,78)],RED,INK,1.0)
    c.line([(82,42),(106,60),(143,73)],INK,1.1)
    c.line([(91,40),(137,69)],WHITE,1.2)


def _bottom_fin(c):
    c.poly([(90,129),(79,164),(95,163),(145,138)],CREAM,INK,2.5)
    c.poly([(79,164),(105,148),(145,138),(90,129)],TAN,None)
    c.poly([(83,160),(95,160),(138,140),(105,148)],WHITE,None)
    c.poly([(85,151),(100,146),(117,135),(90,129)],RED_D,INK,1.0)
    c.line([(82,160),(105,148),(143,139)],INK,1.1)


def _nozzle(c):
    # Ceramic collar and compact, visible rocket bell, not a turbine or sail.
    draw_curve(c,[(82,87),(74,87),(69,88),(63,91),
                  (60,99),(60,113),(63,121),
                  (69,124),(74,125),(82,125),
                  (88,119),(88,93),(82,87)],NAVY,INK,2.4)
    c.oval((65,106),7.5,17.7,DEEP,INK,1.8)
    c.oval((63,106),4.8,13.2,VIOLET,INK,1.1)
    c.oval((61.9,106),2.8,10.2,'#bfa9f1',None)
    c.oval((61.6,106),1.6,6.4,WHITE,None)
    stroke_curve(c,[(75,90),(78,99),(78,113),(75,122)],BLUE,2.2)
    c.line([(68,89),(79,90)],WHITE,1.1)


def _hull(c):
    draw_curve(c,HULL,CREAM,INK,2.7)
    # The hull is a continuous rounded capsule, with an unglazed pointed nose.
    draw_curve(c,[(82,86),(98,72),(128,65),(142,65),
                  (132,82),(130,105),(140,126),
                  (145,137),(149,144),(152,147),
                  (120,146),(98,140),(82,126),
                  (76,120),(76,92),(82,86)],NAVY,INK,1.4)
    draw_curve(c,[(88,86),(105,75),(122,71),(133,69),
                  (128,77),(126,84),(125,90),
                  (111,89),(95,92),(85,99),
                  (85,93),(86,89),(88,86)],BLUE,None)
    # A real red nose cone bounded by a curved circumferential seam.
    draw_curve(c,[(215,69),(237,76),(251,86),(260,96),
                  (266,102),(266,110),(260,116),
                  (249,127),(234,136),(215,141),
                  (223,121),(222,90),(215,69)],RED,INK,1.6)
    draw_curve(c,[(219,73),(235,79),(247,87),(255,96),
                  (246,91),(233,88),(222,87),
                  (221,82),(220,77),(219,73)],RED_HI,None)
    # A broad underside shadow follows the *body*, not the ground.
    draw_curve(c,[(79,113),(101,128),(127,131),(161,132),
                  (197,132),(233,125),(262,112),
                  (247,132),(210,146),(161,147),
                  (127,147),(98,140),(82,126),
                  (79,123),(78,118),(79,113)],'#66566c',INK,1.15)
    stroke_curve(c,[(86,84),(103,73),(131,67),(160,67),
                    (200,65),(235,75),(257,94)],WHITE,2.1)
    stroke_curve(c,[(84,126),(111,142),(138,145),(162,145),
                    (199,145),(236,135),(260,116)],'#a07868',1.1)
    # A quiet upper facet gives the ceramic pressure shell a rounded shoulder.
    draw_curve(c,[(146,73),(164,68),(193,69),(211,74),
                  (211,80),(195,79),(181,78),
                  (168,78),(156,79),(142,83),
                  (143,79),(145,75),(146,73)],WHITE,None)
    # Narrow navy belt and red trim follow the continuous belly curve.
    stroke_curve(c,[(133,133),(157,140),(191,140),(218,133)],INK,3.9)
    stroke_curve(c,[(133,133),(157,140),(191,140),(218,133)],RED,2.2)
    # Side seam and subtle service panel away from the boarding hatch.
    stroke_curve(c,[(141,67),(128,88),(130,125),(152,146)],INK,1.3)
    c.box((109,107),10,7,'#344360',INK,1.0,r=2,angle=-8)
    c.line([(102,105),(115,103)],'#8ea7b7',1.1)
    c.line([(104,110),(114,108)],'#8ea7b7',1.0)
    # Flush fasteners on the pressure shell. The nose crest is a separate part.
    for x,y in [(142,77),(207,77),(144,130),(206,130)]:
        c.disk((x,y),1.6,TAN,INK,.65)


def _wing(c):
    # The near lateral fin is a folded-paper delta, distinct from the tail.
    c.poly([(112,117),(89,140),(119,151),(150,128)],CREAM,INK,2.2)
    c.poly([(89,140),(119,151),(150,128),(121,135)],'#ba967c',None)
    c.poly([(92,139),(112,120),(146,128),(121,135)],WHITE,None)
    c.line([(91,140),(121,135),(148,128)],INK,1.2)
    c.poly([(98,140),(111,137),(121,135),(115,144)],RED,None)


def _foot(c, rear):
    x,y = FOOT_REAR if rear else FOOT_FRONT
    # Short retracting landing skid with an obvious structural attachment.
    c.tube((x,y),(x+(-5 if rear else 4),y+19),4,DEEP,BLUE,None,INK)
    d=-5 if rear else 4
    c.box((x+d,y+18),6,3.5,GOLD,INK,1.2,r=2)
    draw_curve(c,[(x+d-7,y+18),(x+d-10,y+20),(x+d-12,y+24),(x+d-12,y+28),
                  (x+d-4,y+30),(x+d+7,y+30),(x+d+12,y+27),
                  (x+d+11,y+23),(x+d+8,y+20),(x+d+5,y+18),
                  (x+d+1,y+17),(x+d-3,y+17),(x+d-7,y+18)],NAVY,INK,2)
    c.line([(x+d-8,y+25),(x+d+9,y+25)],GOLD,1.7)
    c.line([(x+d-8,y+28),(x+d+9,y+28)],DEEP,1.5)


def _rear_foot(c):
    _foot(c,True)


def _front_foot(c):
    _foot(c,False)


def _antenna(c):
    # One antenna (on the visible, character-right side), reminiscent of Scout.
    c.box(ANTENNA,7,3.5,DEEP,INK,1.1,r=2,angle=-8)
    c.tube((137,64),(128,34),2.5,DEEP,BLUE,None,INK)
    c.box((130,40),4,3,GOLD,INK,1.1,r=2,angle=-16)
    _badge(c,(127,29),11,-90)
    c.disk((127,29),2.1,WHITE,None)


def _ribbon(c):
    # A small signal pennant, not a sail. Its root stays at the antenna collar.
    draw_curve(c,[(129,42),(119,36),(113,45),(101,44),
                  (93,43),(90,47),(86,49),
                  (94,54),(100,54),(106,51),
                  (115,48),(122,52),(129,46),
                  (130,45),(130,43),(129,42)],RED,INK,1.15)
    stroke_curve(c,[(128,43),(115,39),(105,50),(94,48)],RED_HI,1.25)


def _hatch_frame(c):
    # The threshold remains visually opaque even when the door is open.
    for y in (79,131):
        c.box((130,y),23,2.0,DEEP,INK,.85,r=1.5)
        c.line([(111,y),(151,y)],BLUE,.85)
    c.box(HATCH,25,32,RED_D,INK,2.1,r=10)
    c.box(HATCH,22.3,29.4,CREAM,INK,1.4,r=8)
    c.box(HATCH,19.7,26.6,DEEP,INK,1.2,r=6)
    c.box(HATCH,17.8,24.5,'#292f51','#9b8bc7',1.0,r=5)
    c.oval((172,105),10,17,'#33355d',None)
    c.oval((172,105),7,13,'#252943',None)
    draw_star(c,(172,103),5.5,GOLD_HI,None)
    draw_star(c,(165,94),1.8,STAR_WHITE,None)
    c.disk((178,115),1.2,LILAC,None)
    c.box((172,136),20,2.4,DEEP,INK,1.2,r=1.3)
    c.line([(154,134.8),(190,134.8)],GOLD_HI,1.1)
    c.disk((198,94),2.9,DEEP,INK,.9)
    c.disk((198,94),1.6,'#a8dfc9',None)


def _door(c):
    # A single pressure leaf slides aft along its guides. The fixed frame
    # and opaque threshold remain unchanged.
    c.box(HATCH,19.0,26.4,TAN,INK,1.55,r=6.5)
    c.box((171.5,103.8),17,23.8,CREAM,INK,.85,r=5.8)
    c.line([(158,86),(158,82),(182,82)],WHITE,1.25)
    c.line([(159,124),(182,124),(185,120)],TAN,1.1)
    c.box((183,110),3.5,2.4,NAVY,INK,.85,r=1)
    c.line([(181,109),(185,109)],BLUE,1)
    for yy in (82,126):
        c.box((155.5,yy),2.3,1.5,NAVY,INK,.8,r=1.)


def _exhaust(c):
    # Bright graphic comet trail, not a smoke plume. Source raster terminates
    # at the engine aperture and is stretched independently in the flight clip.
    draw_curve(c,[(62,96),(43,91),(28,104),(12,106),
                  (28,108),(43,121),(62,116),
                  (65,111),(65,101),(62,96)],(160,130,235,165),None)
    draw_curve(c,[(62,100),(48,95),(37,104),(22,106),
                  (37,108),(48,117),(62,112),
                  (64,109),(64,103),(62,100)],'#e6cbff',None)
    draw_curve(c,[(62,102),(50,99),(45,105),(36,106),
                  (45,107),(50,113),(62,110),
                  (64,107),(64,105),(62,102)],WHITE,None)


def _mote(c):
    draw_star(c,CENTER,5.,STAR_GOLD,None)
    draw_star(c,CENTER,2.5,STAR_WHITE,None)


def _diagram(c):
    # Scout's first outline resembles a folded drawing, rather than Carl's
    # observational armillary. Lines use the same actual hull and fin geometry.
    stroke_curve(c,HULL,PALE_BLUE_HI,1.6)
    c.line([(91,78),(78,37),(146,74),(91,78)],LILAC,1.5)
    c.line([(90,129),(79,164),(145,138),(90,129)],LILAC,1.5)
    c.line([(137,65),(127,29)],LILAC,1.5)
    c.line([(82,86),(172,105),(260,96),(172,105),(82,126)],LILAC,.9)
    for p in [(78,37),(127,29),(260,106),(79,164),(172,105)]:
        draw_star(c,p,3.6,STAR_GOLD,None)


# Each kit uses the same attachment coordinates. Palette is independent of
# geometry: e.g. a void hull with magical fins and automata landing gear can
# use any of these palettes without requiring an additional drawing function.
STYLE_NAMES = ('storybook', 'magical', 'void', 'automata')


@dataclass(frozen=True)
class ShipLook:
    palette: str = 'storybook'
    hull: str = 'storybook'
    fins: str = 'storybook'
    aerial: str = 'storybook'
    hatch: str = 'storybook'
    drive: str = 'storybook'
    gear: str = 'storybook'
    crest: str = 'star'
    charm: str = 'none'
    # Optional (slot, palette) overrides, e.g. a monochrome Void drive on
    # a colorful ship. Immutable for predictable reuse of authored parts.
    slot_palettes: tuple[tuple[str, str], ...] = ()

    def palette_for(self, slot):
        return dict(self.slot_palettes).get(slot, self.palette)

    def with_modules(self, **choices):
        return replace(self, **choices)


def affinity(style, **choices):
    """An authoring shortcut, not a rule linking affinity to morality."""
    return ShipLook(palette=style, hull=style, fins=style, aerial=style,
                    hatch=style, drive=style, gear=style).with_modules(**choices)


DEFAULT_LOOK = ShipLook()

# Token substitutions are applied during vector painting, before the part is
# rasterized. The palette is never global mutable state.
PALETTES = {
    'storybook': {},
    'magical': {
        INK:'#402950', DEEP:'#3d295b', NAVY:'#704784', BLUE:'#b08acb',
        RED:'#d95c96', RED_HI:'#f4add2', RED_D:'#954578', CREAM:'#fff0e9',
        WHITE:'#fffaf3', TAN:'#dbafd0', GOLD:'#efb85b', GOLD_HI:'#ffedb4',
        LILAC:'#efa5ed', VIOLET:'#b368c2', '#66566c':'#826291',
        '#a07868':'#c294bb', '#ba967c':'#c699d2', '#9a849e':'#a489bb',
        '#d8b2ad':'#efd5ec', '#344360':'#60406f', '#8ea7b7':'#e3b6e8',
        '#bfa9f1':'#e9a7ff', '#e6cbff':'#ffd4fb', '#292f51':'#432759',
        '#33355d':'#553265', '#252943':'#382345', '#9b8bc7':'#e0a0df',
        '#a8dfc9':'#ffe3ab', '#d38d35':'#bd795c', '#fff0b9':'#fff4d8',
        (160,130,235,165):(226,129,223,165),
    },
    'void': {
        INK:'#08090c', DEEP:'#101116', NAVY:'#22242b', BLUE:'#7b7d82',
        RED:'#17191e', RED_HI:'#6b6f76', RED_D:'#0c0d11', CREAM:'#303238',
        WHITE:'#f9f9f5', TAN:'#999b9d', GOLD:'#e9e9e6', GOLD_HI:'#ffffff',
        LILAC:'#c1c2c4', VIOLET:'#4b4d52', STAR_GOLD:'#e9e9e6', STAR_WHITE:'#ffffff',
        PALE_BLUE_HI:'#e9e9e6', '#66566c':'#111216', '#a07868':'#66686a',
        '#ba967c':'#56585b', '#9a849e':'#3a3c41', '#d8b2ad':'#b0b0ae',
        '#344360':'#18191b', '#8ea7b7':'#9fa0a1', '#bfa9f1':'#d1d2d2',
        '#e6cbff':'#e1e1e1', '#292f51':'#111215', '#33355d':'#24262a',
        '#252943':'#090a0c', '#9b8bc7':'#929394', '#a8dfc9':'#eeeeec',
        '#d38d35':'#919295', '#fff0b9':'#ffffff', (160,130,235,165):(8,9,12,210),
    },
    'automata': {
        INK:'#202539', DEEP:'#222d46', NAVY:'#435675', BLUE:'#839cbe',
        RED:'#536882', RED_HI:'#a6c1db', RED_D:'#35485f', CREAM:'#aab9cc',
        WHITE:'#e6f2f5', TAN:'#687e9b', GOLD:'#82dfd6', GOLD_HI:'#c6fff0',
        LILAC:'#8ac5f2', VIOLET:'#4e86b7', STAR_GOLD:'#8ee7db', STAR_WHITE:'#eaffff',
        PALE_BLUE_HI:'#9ee9ed', '#66566c':'#354359', '#a07868':'#617f9b',
        '#ba967c':'#64788c', '#9a849e':'#415875', '#d8b2ad':'#96abc0',
        '#344360':'#233b52', '#8ea7b7':'#91dfd8', '#bfa9f1':'#7ce4e8',
        '#e6cbff':'#b4fff6', '#292f51':'#162f41', '#33355d':'#24475a',
        '#252943':'#112739', '#9b8bc7':'#73d3de', '#a8dfc9':'#a3ffd1',
        '#d38d35':'#49a29e', '#fff0b9':'#ecfffa', (160,130,235,165):(86,205,223,165),
    },
}


class _PaletteCanvas(Canvas):
    def __init__(self, palette):
        super().__init__(FRAME_SIZE, S)
        self.colors = PALETTES[palette]

    def line(self, p, c=INK, w=1.5, closed=False):
        super().line(p, self.colors.get(c, c), w, closed)

    def poly(self, p, c, edge=INK, w=1.8):
        # Canvas.poly calls self.line for the edge, which maps it once.
        super().poly(p, self.colors.get(c, c), edge, w)


# Hull modules -------------------------------------------------------------
def _magical_hull(c):
    _hull(c)
    # Curved petal-shaped panels, broad pearl facets, gold filigree along the
    # pressure shell. The sliding hatch retains its clear envelope.
    draw_curve(c,[(77,91),(104,69),(132,63),(148,68),
                  (130,80),(124,91),(124,106),
                  (104,100),(92,104),(77,111),
                  (77,103),(77,98),(77,91)],VIOLET,INK,1.5)
    stroke_curve(c,[(80,91),(99,76),(124,68),(144,68)],GOLD_HI,2.1)
    draw_curve(c,[(214,70),(233,75),(252,89),(265,105),
                  (249,98),(234,92),(221,94),
                  (222,83),(218,75),(214,70)],RED_HI,INK,1.1)
    stroke_curve(c,[(214,70),(233,76),(253,89),(263,102)],GOLD,1.8)
    stroke_curve(c,[(216,141),(232,135),(251,122),(263,109)],GOLD,1.9)
    for x,y,r in [(109,92,5),(125,79,2.5),(215,83,3.5),(221,126,3)]:
        draw_star(c,(x,y),r,GOLD_HI,None)


def _void_hull(c):
    _hull(c)
    # Broad white negative-space sweeps, not purple glow; the actual hull is
    # opaque. Preserve the shared pressure shell and the hatch track.
    draw_curve(c,[(80,98),(95,73),(122,70),(148,69),
                  (122,83),(113,87),(111,101),
                  (103,97),(91,99),(80,113),
                  (80,108),(80,102),(80,98)],WHITE,None)
    draw_curve(c,[(211,71),(237,76),(251,92),(263,105),
                  (247,94),(231,95),(217,106),
                  (227,91),(222,80),(211,71)],WHITE,None)
    draw_curve(c,[(209,141),(239,129),(250,127),(260,116),
                  (247,133),(232,139),(215,144),
                  (213,143),(211,142),(209,141)],WHITE,None)
    stroke_curve(c,[(82,124),(103,139),(128,143),(148,143)],LILAC,1.4)
    for p in ((117,104),(214,124)):
        draw_star(c,p,3.3,GOLD_HI,None)


def _automata_hull(c):
    # A chamfered pressure shell occupying the same envelope. This is a new
    # shape, not a recolor of the rounded base hull.
    outline=[(76,92),(93,74),(123,64),(209,64),(247,79),(266,99),
             (266,112),(246,132),(209,147),(122,147),(93,136),(76,120)]
    c.poly(outline,CREAM,INK,2.7)
    c.poly([(76,92),(93,74),(123,64),(139,64),(131,82),(131,125),
            (143,147),(122,147),(93,136),(76,120)],NAVY,INK,1.5)
    c.poly([(209,64),(247,79),(266,99),(266,112),(246,132),(209,147),
            (220,124),(220,87)],RED,INK,1.5)
    c.poly([(77,117),(96,130),(126,135),(208,135),(247,123),(265,111),
            (246,132),(209,147),(122,147),(93,136),(76,120)],DEEP,INK,1.1)
    c.poly([(95,77),(124,67),(207,67),(244,81),(257,94),(240,88),
            (205,74),(125,75),(100,84)],WHITE,None)
    c.line([(94,76),(94,133)],INK,1.5)
    c.line([(132,82),(132,125)],BLUE,1.8)
    for x in (103,113,123):
        c.box((x,105),3.7,9,DEEP,INK,.8,r=1)
        c.box((x,101),2.1,3.1,GOLD_HI,None,r=.5)
        c.box((x,111),2.1,2.4,VIOLET,None,r=.5)
    for x in (150,191):
        c.box((x,68),5,2,BLUE,INK,.8,r=.7)
        c.box((x,140),5,2,GOLD,None,r=.7)
    c.line([(214,141),(240,129),(260,112)],BLUE,2)


# Fin modules --------------------------------------------------------------
def _crystal_fin(c, root, tip, end, near=True):
    # Two joined crystalline blades: the large triangular facet and a shorter
    # secondary petal, with a broad leading edge and a gold mounting root.
    x,y=root; tx,ty=tip; ex,ey=end
    d=1 if ty>y else -1
    shoulder=(tx+19,ty+d*-4)
    elbow=(tx+32,ty-d*16)
    mid=(x+18,y+d*5)
    c.poly([root, (tx+9,ty-d*4), tip, shoulder, elbow, end, mid],VIOLET,INK,2.2)
    c.poly([root,tip,shoulder,mid],RED_HI,INK,1.0)
    c.poly([root,tip,(tx+14,ty-d*9)],WHITE,None)
    c.poly([tip,shoulder,elbow,mid],GOLD_HI,INK,.9)
    c.poly([shoulder,elbow,end,mid],CREAM,INK,1.)
    c.poly([elbow,(elbow[0]+12,elbow[1]-d*7),end],RED,INK,.85)
    c.line([root,tip,shoulder],WHITE,1.5)
    c.disk((x+8,y+d*1),3.8,GOLD,INK,.8)
    if near:
        draw_star(c,(shoulder[0]+2,shoulder[1]-d*3),3.2,GOLD_HI,None)


def _magic_top(c): _crystal_fin(c,(91,78),(64,30),(151,72))
def _magic_bottom(c): _crystal_fin(c,(90,129),(65,180),(148,138))
def _magic_far(c): _crystal_fin(c,(98,81),(88,45),(139,79),False)
def _magic_wing(c): _crystal_fin(c,(132,119),(91,154),(153,130))


def _void_fin(c,root,tip,end):
    # A swept crescent/ribbon with a second hook in the trailing edge. Its
    # broad dark mass and carved white contour read without a colored glow.
    x,y=root; tx,ty=tip; ex,ey=end
    d=1 if ty>y else -1
    hook=(tx+24,ty-d*17)
    draw_curve(c,[root,(x-10,y+d*15),(tx-8,ty-d*3),tip,
                  (tx+16,ty+d*4),(tx+34,ty-d*4),hook,
                  (tx+47,ty-d*6),(ex-3,ey+d*9),end,
                  (ex-17,ey-d*7),(x+12,y-d*4),root],DEEP,INK,2.2)
    draw_curve(c,[root,(x-5,y+d*15),(tx+3,ty-d*7),tip,
                  (tx+19,ty+d*2),(tx+30,ty-d*5),hook,
                  (tx+18,ty-d*8),(tx+19,ty-d*16),(tx+12,ty-d*16),
                  (x-4,y+d*7),(x+8,y+d*2),root],WHITE,None)
    stroke_curve(c,[hook,(tx+42,ty-d*7),(ex-7,ey+d*8),end],WHITE,1.5)


def _void_top(c): _void_fin(c,(91,78),(65,30),(151,73))
def _void_bottom(c): _void_fin(c,(90,129),(65,181),(148,139))
def _void_far(c): _void_fin(c,(98,80),(84,48),(139,80))
def _void_wing(c): _void_fin(c,(130,119),(89,156),(153,131))


def _machine_fin(c,root,tip,end):
    x,y=root; tx,ty=tip; ex,ey=end
    d=1 if ty>y else -1
    pts=[root,(x-12,y+d*12),(tx,ty),(tx+14,ty),
         (ex-8,ey+d*10),end,(ex-8,ey-d*2)]
    c.poly(pts,NAVY,INK,2.3)
    c.poly([(x-10,y+d*11),(tx+2,ty+d*0),(tx+13,ty+d*3),
            (ex-9,ey+d*9),(ex-16,ey+d*6)],CREAM,INK,1.1)
    c.line([(tx+4,ty+d*3),(ex-12,ey+d*10)],WHITE,1.3)
    c.line([(x-6,y+d*9),(x+12,y+d*5),(ex-8,ey+d*1)],GOLD,2)
    c.disk((x+5,y+d*4),5,DEEP,INK,1.2)
    c.disk((x+5,y+d*4),2.4,GOLD_HI,None)


def _machine_top(c): _machine_fin(c,(91,78),(69,34),(151,73))
def _machine_bottom(c): _machine_fin(c,(90,129),(69,176),(148,138))
def _machine_far(c): _machine_fin(c,(98,80),(88,47),(139,80))
def _machine_wing(c): _machine_fin(c,(130,119),(89,154),(153,131))


# Aerial modules. All pennants attach at the same collar (129,43).
def _mast(c):
    c.box(ANTENNA,7,3.5,DEEP,INK,1.1,r=2,angle=-8)
    c.tube((137,64),(128,34),2.5,DEEP,BLUE,None,INK)
    c.box((130,40),4,3,GOLD,INK,1.1,r=2,angle=-16)


def _magic_aerial(c):
    _mast(c)
    c.poly([(127,15),(137,29),(127,43),(117,29)],GOLD,INK,1.7)
    c.poly([(127,18),(134,29),(127,39),(120,29)],RED_HI,WHITE,1.)
    c.poly([(127,18),(127,29),(120,29)],WHITE,None)
    c.oval((127,29),16,5,None,GOLD_HI,1.5,angle=-22)
    draw_star(c,(142,20),3.5,GOLD_HI,None)


def _void_aerial(c):
    _mast(c)
    c.disk((127,29),12,WHITE,INK,1.7)
    c.disk((130,27),9.2,DEEP,None)
    c.oval((127,29),16,4,None,GOLD_HI,1.25,angle=-28)
    draw_star(c,(115,20),3.2,WHITE,None)


def _machine_aerial(c):
    _mast(c)
    c.box((127,27),8,10,DEEP,INK,1.5,r=2)
    c.box((127,26),5.6,6.8,BLUE,INK,.9,r=1)
    c.box((127,26),2.8,3.4,GOLD_HI,None,r=.5)
    for y in (19,24,29):
        c.line([(116,y),(121,y)],GOLD,1.2)
        c.line([(133,y),(138,y)],GOLD,1.2)
    c.line([(127,17),(127,12)],BLUE,1.5)
    c.disk((127,12),2.6,GOLD_HI,INK,.8)


def _magic_ribbon(c):
    draw_curve(c,[(129,42),(118,33),(111,45),(99,42),
                  (93,40),(88,43),(83,47),
                  (98,52),(111,51),(116,46),
                  (119,53),(126,50),(129,42)],RED,INK,1.3)
    stroke_curve(c,[(128,43),(113,39),(103,51),(90,46)],GOLD_HI,1.6)
    draw_star(c,(98,47),3.,WHITE,None)


def _void_ribbon(c):
    draw_curve(c,[(129,42),(117,32),(107,49),(90,43),
                  (100,56),(113,52),(118,45),
                  (122,43),(126,48),(129,42)],DEEP,INK,1.2)
    stroke_curve(c,[(128,43),(117,39),(105,51),(94,47)],WHITE,2)


def _machine_ribbon(c):
    c.line([(129,43),(115,43),(111,49),(94,49)],INK,4)
    c.line([(129,43),(115,43),(111,49),(94,49)],BLUE,2.3)
    for x,y in ((119,43),(107,49),(94,49)):
        c.box((x,y),2.8,2.8,GOLD,INK,1,r=.5)


# Hatch modules: every door has the same height/width, slide and threshold.
# Affinity changes the framing and hardware, never reveals the interior.
def _magic_frame(c):
    _hatch_frame(c)
    for y in (76,134):
        c.poly([(172,y-4),(179,y),(172,y+4),(165,y)],GOLD,INK,.9)
        c.disk((172,y),1.7,WHITE,None)
    c.oval((172,105),13,19,None,GOLD_HI,1.3)
    for p in ((162,91),(183,117)):
        draw_star(c,p,2.7,LILAC,None)


def _void_frame(c):
    _hatch_frame(c)
    c.box(HATCH,17.8,24.5,DEEP,WHITE,1.1,r=5)
    c.oval(HATCH,12,19,INK,WHITE,1.3)
    c.oval((174,104),9,16,DEEP,None)
    draw_star(c,(169,98),3.5,WHITE,None)
    draw_star(c,(181,113),1.8,WHITE,None)


def _machine_frame(c):
    _hatch_frame(c)
    for x in (150,194):
        for y in (81,129):
            c.box((x,y),3,3,BLUE,INK,.8,r=.5)
    c.box(HATCH,16,22,DEEP,GOLD,1.0,r=3)
    # Opaque scanning membrane, not a look into a room.
    for y in (91,98,105,112,119):
        c.line([(161,y),(183,y)],BLUE,.75)
    c.poly([(172,96),(178,105),(172,114),(166,105)],NAVY,GOLD_HI,1.2)


def _magic_door(c):
    _door(c)
    c.line([(158,94),(161,88),(172,86),(182,89),(185,94)],GOLD,1.3)
    c.line([(158,115),(161,120),(172,123),(182,120)],GOLD,1.3)


def _void_door(c):
    _door(c)
    c.box((171.5,103.8),17,23.8,DEEP,WHITE,1.0,r=5.8)
    stroke_curve(c,[(157,117),(169,117),(171,88),(185,88)],WHITE,2.3)
    c.box((183,110),3.5,2.4,NAVY,WHITE,.8,r=1)


def _machine_door(c):
    _door(c)
    c.box((171.5,103.8),17,23.8,NAVY,INK,1.0,r=2)
    c.box((171.5,103.8),14,20.8,CREAM,INK,.8,r=1)
    for y in (85,122):
        c.line([(160,y),(182,y)],BLUE,1.5)
    c.box((183,110),3.5,2.4,DEEP,INK,.8,r=1)
    c.box((183,110),1.8,1.1,GOLD_HI,None,r=.5)


# Drive modules ------------------------------------------------------------
def _magic_nozzle(c):
    _nozzle(c)
    for y in (90,122):
        c.poly([(75,y),(67,y),(62,y+(4 if y>106 else -4)),(80,y+(7 if y>106 else -7))],GOLD,INK,1.)
    c.oval((64,106),6.5,14.5,None,GOLD_HI,1.5)


def _void_nozzle(c):
    _nozzle(c)
    c.oval((65,106),7.2,17.3,DEEP,WHITE,1.9)
    c.oval((62,106),3.2,12.4,INK,None)
    c.line([(69,94),(70,104),(69,118)],WHITE,1.3)


def _machine_nozzle(c):
    c.poly([(60,90),(80,86),(88,93),(88,119),(80,126),(60,122)],NAVY,INK,2.1)
    c.box((65,106),6,17,DEEP,INK,1.3,r=3)
    c.box((63,106),2.8,12,GOLD,None,r=1)
    for y in (95,103,111,119):
        c.line([(72,y),(81,y)],BLUE,1.3)
    c.line([(78,89),(83,92),(83,120)],WHITE,1.5)


def _magic_exhaust(c):
    draw_curve(c,[(63,98),(44,91),(29,101),(9,94),
                  (27,114),(43,103),(63,114),
                  (66,110),(66,103),(63,98)],LILAC,None)
    stroke_curve(c,[(62,106),(45,121),(30,94),(13,108)],GOLD_HI,3.8)
    stroke_curve(c,[(62,106),(45,121),(30,94),(13,108)],WHITE,1.5)
    draw_star(c,(36,110),6,GOLD_HI,None)


def _void_exhaust(c):
    draw_curve(c,[(63,96),(46,91),(37,113),(12,106),
                  (33,129),(49,109),(63,116),
                  (66,112),(66,102),(63,96)],DEEP,INK,1.1)
    stroke_curve(c,[(62,100),(48,95),(39,113),(18,108)],WHITE,2.2)
    stroke_curve(c,[(62,113),(47,116),(38,106),(28,112)],WHITE,1.25)


def _machine_exhaust(c):
    c.poly([(62,98),(13,102),(13,110),(62,114)],(160,130,235,165),None)
    for x,r in ((52,13),(38,10),(24,7)):
        c.oval((x,106),3.2,r,None,VIOLET,3.8)
        c.oval((x,106),2.4,r,None,GOLD_HI,1.3)
    c.line([(62,106),(18,106)],WHITE,2)


def _void_mote(c):
    c.disk(CENTER,5,INK,WHITE,1.3)
    draw_star(c,(CENTER[0]-1.5,CENTER[1]-1.5),2.2,WHITE,None)


def _machine_mote(c):
    x,y=CENTER
    c.box(CENTER,4.2,4.2,VIOLET,GOLD_HI,1.2,r=.4)
    c.box((x-1,y-1),1.8,1.8,WHITE,None,r=.3)


def _magic_mote(c):
    _badge(c,CENTER,5.7,-90)


def _magic_diagram(c):
    stroke_curve(c,HULL,PALE_BLUE_HI,1.6)
    c.oval(CENTER,77,49,None,LILAC,1.3,angle=-12)
    for p in ((65,30),(127,18),(263,105),(65,180),HATCH):
        draw_star(c,p,4.2,STAR_GOLD,None)


def _void_diagram(c):
    stroke_curve(c,HULL,PALE_BLUE_HI,1.6)
    c.oval(CENTER,81,52,None,WHITE,1.3)
    c.oval(CENTER,68,43,None,LILAC,.8)
    for p in ((65,30),(127,29),(263,105),(65,181),HATCH):
        c.disk(p,3.4,INK,WHITE,.9)


def _machine_diagram(c):
    c.line([(76,92),(93,74),(123,64),(209,64),(247,79),(266,99),
            (266,112),(246,132),(209,147),(122,147),(93,136),(76,120),(76,92)],PALE_BLUE_HI,1.4)
    for p in ((69,34),(127,12),(266,106),(69,176),HATCH):
        c.box(p,3.2,3.2,DEEP,GOLD_HI,1.2,r=.5)
    c.line([(127,12),(127,49),(172,49),(172,105),(266,105)],LILAC,1.1)


# Gear modules -------------------------------------------------------------
def _magic_foot(c,rear):
    x,y=FOOT_REAR if rear else FOOT_FRONT
    c.tube((x,y),(x,y+19),3.7,DEEP,GOLD,None,INK)
    c.poly([(x,y+15),(x+12,y+23),(x+9,y+29),(x-9,y+29),(x-12,y+23)],VIOLET,INK,1.6)
    c.poly([(x,y+17),(x+8,y+23),(x,y+27),(x-8,y+23)],CREAM,GOLD,1.)
    c.line([(x-8,y+28),(x+8,y+28)],GOLD_HI,1.5)


def _void_foot(c,rear):
    x,y=FOOT_REAR if rear else FOOT_FRONT
    c.tube((x,y),(x,y+19),3.4,DEEP,WHITE,None,INK)
    c.poly([(x,y+16),(x+13,y+27),(x+8,y+29),(x-8,y+29),(x-13,y+27)],DEEP,INK,1.6)
    c.line([(x-12,y+27),(x,y+21),(x+12,y+27)],WHITE,2.2)


def _machine_foot(c,rear):
    x,y=FOOT_REAR if rear else FOOT_FRONT
    c.box((x,y+9),4.5,10,NAVY,INK,1.4,r=1)
    c.box((x,y+10),2,7,BLUE,None,r=.5)
    c.disk((x,y+18),5,DEEP,INK,1.2)
    c.disk((x,y+18),2.2,GOLD_HI,None)
    c.poly([(x-9,y+20),(x+9,y+20),(x+13,y+26),(x+13,y+29),(x-13,y+29),(x-13,y+26)],NAVY,INK,1.6)
    c.line([(x-9,y+25),(x+9,y+25)],GOLD,1.6)


# Identity overlays. A crown is not "evil" by engine fiat: these names are
# art choices. The authored presets can suggest a personality, not enforce it.
def _heart(c,p,r):
    x,y=p
    draw_curve(c,[(x,y+r*.82),(x-r*1.4,y-r*.06),(x-r*.97,y-r*.9),(x-r*.46,y-r*.72),
                  (x-r*.18,y-r*.68),(x,y-r*.38),(x,y-r*.28),
                  (x,y-r*.38),(x+r*.18,y-r*.68),(x+r*.46,y-r*.72),
                  (x+r*.97,y-r*.9),(x+r*1.4,y-r*.06),(x,y+r*.82)],GOLD,INK,1.5)
    stroke_curve(c,[(x-r*.64,y-r*.22),(x-r*.75,y-r*.52),(x-r*.45,y-r*.65),(x-r*.24,y-r*.43)],GOLD_HI,1.9)
    draw_star(c,(x+r*.28,y-r*.1),r*.27,WHITE,None)


def _crown(c,p,r):
    x,y=p
    pts=[(x-r,y-r*.45),(x-r*.47,y-r*.12),(x,y-r),(x+r*.47,y-r*.12),
         (x+r,y-r*.45),(x+r*.66,y+r*.59),(x-r*.66,y+r*.59)]
    c.poly(pts,GOLD,INK,1.5)
    c.poly([(x,y-r),(x+r*.47,y-r*.12),(x+r*.66,y+r*.59),(x,y+r*.36)],'#d38d35',None)
    c.line([(x-r*.63,y+r*.36),(x+r*.63,y+r*.36)],GOLD_HI,1.5)
    c.disk((x,y+r*.1),r*.18,DEEP,None)


def _crest(c,style,at,r):
    {'star':_badge,'heart':_heart,'crown':_crown}[style](c,at,r)


def _heart_trim(c):
    # Rounded shield-like shoulder pieces wrap the nose: warm protection and
    # a visibly softer silhouette. These are decorative, not colliders.
    for sign in (-1,1):
        def p(x,dy): return (x,105+sign*dy)
        draw_curve(c,[p(214,22),p(216,32),p(228,36),p(239,26),
                      p(248,23),p(252,17),p(254,13),
                      p(240,21),p(227,22),p(214,22)],CREAM,INK,1.4)
        stroke_curve(c,[p(217,25),p(224,32),p(235,29),p(249,18)],GOLD,2)
        draw_star(c,p(228,27),2.8,GOLD_HI,None)


def _crown_trim(c):
    # Sharper split armored prow. All meaningful attachment coordinates remain
    # identical, and this trim does not change the ship's collision contract.
    for sign in (-1,1):
        def p(x,dy): return (x,105+sign*dy)
        c.poly([p(213,25),p(218,39),p(231,34),p(238,28),p(253,25),
                p(264,13),p(246,10),p(231,21),p(220,20)],DEEP,INK,1.8)
        c.poly([p(218,36),p(231,32),p(238,27),p(251,24),p(259,15),p(241,20),p(230,26)],NAVY,INK,.85)
        c.line([p(218,38),p(231,33),p(238,28),p(253,25),p(264,13)],GOLD,1.6)


def _noodle_charm(c):
    x,y=CHARM
    c.tube((x,y),(x,y+14),1.3,DEEP,GOLD,None,INK)
    c.disk((x,y+18),9,TAN,INK,1.4)
    c.disk((x,y+18),6.6,CREAM,INK,.8)
    for i in range(6):
        a=i*math.tau/6
        c.tube((x,y+18),(x+math.cos(a)*6,y+18+math.sin(a)*6),.9,GOLD,None,None,None)
    c.disk((x,y+18),2.1,TAN,INK,.7)


def _cell_charm(c):
    x,y=CHARM
    c.tube((x,y),(x,y+14),1.3,DEEP,GOLD,None,INK)
    c.box((x,y+18),8,8,NAVY,INK,1.5,r=1)
    for dx,dy in ((0,-4),(4,0),(-4,4),(0,4),(4,4)):
        c.box((x+dx,y+18+dy),1.5,1.5,GOLD_HI,None,r=.2)


STYLE_DRAWERS = {
    'magical': {'hull':_magical_hull,'far_fin':_magic_far,'top_fin':_magic_top,
        'bottom_fin':_magic_bottom,'wing':_magic_wing,'antenna':_magic_aerial,'ribbon':_magic_ribbon,
        'hatch_frame':_magic_frame,'door':_magic_door,'nozzle':_magic_nozzle,'exhaust':_magic_exhaust,
        'mote':_magic_mote,'diagram':_magic_diagram,'rear_foot':partial(_magic_foot,rear=True),
        'front_foot':partial(_magic_foot,rear=False)},
    'void': {'hull':_void_hull,'far_fin':_void_far,'top_fin':_void_top,
        'bottom_fin':_void_bottom,'wing':_void_wing,'antenna':_void_aerial,'ribbon':_void_ribbon,
        'hatch_frame':_void_frame,'door':_void_door,'nozzle':_void_nozzle,'exhaust':_void_exhaust,
        'mote':_void_mote,'diagram':_void_diagram,'rear_foot':partial(_void_foot,rear=True),
        'front_foot':partial(_void_foot,rear=False)},
    'automata': {'hull':_automata_hull,'far_fin':_machine_far,'top_fin':_machine_top,
        'bottom_fin':_machine_bottom,'wing':_machine_wing,'antenna':_machine_aerial,'ribbon':_machine_ribbon,
        'hatch_frame':_machine_frame,'door':_machine_door,'nozzle':_machine_nozzle,'exhaust':_machine_exhaust,
        'mote':_machine_mote,'diagram':_machine_diagram,'rear_foot':partial(_machine_foot,rear=True),
        'front_foot':partial(_machine_foot,rear=False)},
    'storybook': {},
}

PART_SLOT = {
    'hull':'hull', 'far_fin':'fins','top_fin':'fins','bottom_fin':'fins','wing':'fins',
    'antenna':'aerial','ribbon':'aerial','hatch_frame':'hatch','door':'hatch',
    'nozzle':'drive','exhaust':'drive','mote':'drive','diagram':'drive',
    'rear_foot':'gear','front_foot':'gear',
    'nose_crest':'crest','door_crest':'crest','bow_trim':'crest','charm':'charm',
}


PARTS = {
    'far_fin': (_far_fin,DORSAL),'top_fin': (_top_fin,DORSAL),
    'bottom_fin': (_bottom_fin,VENTRAL),'nozzle': (_nozzle,NOZZLE),
    'hull': (_hull,CENTER),'wing': (_wing,(128.,125.)),
    'rear_foot': (_rear_foot,FOOT_REAR),'front_foot': (_front_foot,FOOT_FRONT),
    'antenna': (_antenna,ANTENNA),'ribbon': (_ribbon,(129.,43.)),
    'hatch_frame': (_hatch_frame,HATCH),'door': (_door,DOOR_PIVOT),
    'exhaust': (_exhaust,(62.,106.)),'mote': (_mote,CENTER),
    'diagram': (_diagram,CENTER),
    'nose_crest': (None,(240.,105.)), 'door_crest': (None,DOOR_PIVOT),
    'bow_trim': (None,CENTER), 'charm': (None,CHARM),
}


@lru_cache(maxsize=256)
def _part(name, style, palette):
    # Cache the actual slot choice, not the entire look. A hybrid reuses the
    # exact same rasters as the pure kit when palette and module agree.
    drawer,pivot=PARTS[name]
    c=_PaletteCanvas(palette)
    if name in {'nose_crest','door_crest'}:
        _crest(c,style,(240,105) if name=='nose_crest' else (171,99),
               12 if name=='nose_crest' else 10.6)
    elif name=='bow_trim':
        {'heart':_heart_trim,'crown':_crown_trim}[style](c)
    elif name=='charm':
        {'noodle':_noodle_charm,'cell':_cell_charm}[style](c)
    else:
        STYLE_DRAWERS[style].get(name,drawer)(c)
    bounds=c.image.getbbox()
    assert bounds is not None
    x0,y0,x1,y1=bounds
    x0,y0=(x0//S-2)*S,(y0//S-2)*S
    x1,y1=(math.ceil(x1/S)+2)*S,(math.ceil(y1/S)+2)*S
    return c.image.crop((x0,y0,x1,y1)),(pivot[0]*S-x0,pivot[1]*S-y0)


def render_frame(row,index,count,*,look=DEFAULT_LOOK):
    if row not in {name for name, _, _ in ROWS}:
        raise ValueError(row)
    p=frame_phase(index,count,row in LOOPS)
    reveal=row in {'summon','dismiss'}
    q=1-p if row=='dismiss' else p
    boarding=row in {'hatch_open','hatch_close'}
    flight=row=='flight'
    wave=math.sin(math.tau*p)
    bob=0. if reveal or boarding else 1.7*wave
    opening=smoothstep_between(.05,.95,1-p if row=='hatch_close' else p) if boarding else 0.
    growth=.52+.48*smoothstep_between(.14,.72,q) if reveal else 1.
    hull=smoothstep_between(.18,.57,q) if reveal else 1.
    fins=smoothstep_between(.37,.79,q) if reveal else 1.
    hardware=smoothstep_between(.42,.76,q) if reveal else 1.
    aerial=smoothstep_between(.57,.91,q) if reveal else 1.
    frame=Image.new('RGBA',(FRAME_SIZE[0]*S,FRAME_SIZE[1]*S))

    def point(p):
        return (CENTER[0]+(p[0]-CENTER[0])*growth,
                CENTER[1]+(p[1]-CENTER[1])*growth)

    def place(name,opacity=1.,sx=1.,sy=1.,angle=0.,at=None,track=None,world=False):
        if opacity<=0:
            return
        slot=PART_SLOT[name]
        style=getattr(look,slot)
        img,pivot=_part(name,style,look.palette_for(slot))
        a=at if at is not None else PARTS[name][1]
        a=a if world else point(a)
        rigdoc.blit_rotated(frame,img,pivot,(a[0]*S,(a[1]+bob)*S),angle,
                            opacity=round(opacity,4),scale_x=round(sx*growth,4),
                            scale_y=round(sy*growth,4),part_name=track or name,
                            resample_local=True)

    if reveal and 0<q<1:
        diagram=smoothstep_between(.01,.21,q)*(1-smoothstep_between(.35,.72,q))
        place('diagram',diagram)
    if flight:
        place('exhaust',.88+.12*math.cos(math.tau*p),.78+.15*wave,1.+.07*wave)
        # Three individual stars peel out of the exhaust. Stable tracks make
        # them actual runtime parts, rather than unique full-frame rasters.
        for i in range(3):
            t=(p+i/3)%1.
            x=57-43*t
            y=106+(i-1)*6*t+3*math.sin(math.tau*t+i)
            fade=math.sin(math.pi*t)**.8
            place('mote',fade,.8-.38*t,.8-.38*t,angle=t*90,at=(x,y),
                  track=f'exhaust_star_{i}',world=True)
    spread=.35+.65*fins if reveal else 1.
    place('far_fin',fins,1.,spread)
    place('top_fin',fins,1.,spread,angle=(2*wave if flight else 0.))
    place('bottom_fin',fins,1.,spread,angle=(-2*wave if flight else 0.))
    # Flight uses tucked gear; landing and room interaction are runtime logic.
    gear=.35 if flight else (.35+.65*hardware if reveal else 1.)
    place('rear_foot',hardware,1.,gear)
    place('front_foot',hardware,1.,gear)
    place('nozzle',hull)
    place('hull',hull)
    if look.crest!='star':
        place('bow_trim',hull)
    place('nose_crest',hull)
    place('wing',fins,spread,spread)
    place('hatch_frame',hardware)
    door_at=(HATCH[0]-41.*opening,HATCH[1])
    place('door',hardware,at=door_at)
    place('door_crest',hardware,at=door_at)
    if look.charm!='none':
        place('charm',hardware,angle=0. if reveal or boarding else (12. if flight else 6.)*wave)
    place('antenna',aerial,1.,.35+.65*aerial)
    # Ribbon's attachment follows the telescoping antenna, including during
    # assembly; rotate only the fabric around that moving attachment point.
    ribbon_at=(129.,65.+(43.-65.)*(.35+.65*aerial))
    angle=0. if reveal or boarding else (8. if flight else 4.)*wave
    place('ribbon',aerial,.4+.6*aerial,.4+.6*aerial,angle=angle,at=ribbon_at)
    if reveal and 0<q<1:
        for i in range(8):
            a=math.tau*i/8+q*.7
            r=16+88*(1-q)
            at=(CENTER[0]+r*math.cos(a),CENTER[1]+.66*r*math.sin(a))
            fade=math.sin(math.pi*q)*(.8+.2*(i%2))
            place('mote',fade,.65+.18*(i%3),.65+.18*(i%3),at=at,
                  track=f'summon_star_{i}',world=True)
    if reveal and q==0:
        rigdoc.composite_canvas(frame,Image.new('RGBA',(1,1)))
    return rigdoc.downsampled_canvas(frame,FRAME_SIZE,Image.Resampling.LANCZOS)


# Registered preview/publication presets. No Cartesian explosion: the real
# source of truth is ShipLook; presets are convenient examples to install.
PRESETS = {
    '': DEFAULT_LOOK,
    'magical': affinity('magical'),
    'void': affinity('void'),
    'automata': affinity('automata'),
    'compassionate': DEFAULT_LOOK.with_modules(crest='heart'),
    'ruthless': DEFAULT_LOOK.with_modules(crest='crown'),
    'void_compassionate': affinity('void', crest='heart'),
    'magical_ruthless': affinity('magical', crest='crown'),
    'hybrid': affinity('automata', fins='magical', aerial='magical',
                       drive='void', crest='heart', charm='noodle',
                       slot_palettes=(('drive','void'),('charm','storybook'))),
}


def _metadata(target):
    meta=deepcopy(ACTOR_METADATA)
    meta['actor']['character_id']=target
    if target!=TARGET_NAME:
        meta['actor']['display_name'] += ' / '+target[len(TARGET_NAME)+1:].replace('_',' ').title()
    meta['authoring_description']='Composable Scout SotI: shared sockets and clips, independently chosen visual kits; opaque boarding threshold.'
    return meta


def render_look(out_dir,*,target,look,**opts):
    """Publish any authored combination through the normal part-first path."""
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    frame=partial(render_frame,look=look)
    # Each selectable slot should retain its logical draw track, rather than
    # being represented by a near-twin or symmetric half of another module.
    # The normal publisher can still share pixel-identical rasters.
    keep_distinct(target,*PARTS)
    outputs=build_sheet(target=target,rows=ROWS,render_fn=frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=_metadata(target),body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        parts=True,pose_bodies='authored',frame_transform_out=transform,
        row_looping={name:name in LOOPS for name,_,_ in ROWS},tween_rows=TWEEN_ROWS)
    parts=publish_rig_flipbook(target,ROWS,frame,outputs,transform,out_dir,
                              tween_rows=TWEEN_ROWS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)]+list(parts.values())


def _canonical(out_dir,*,target,look,**opts):
    return write_canonical(target,ROWS,partial(render_frame,look=look),out_dir,auto_crop=False)


def render(out_dir,**opts):
    return render_look(out_dir,target=TARGET_NAME,look=DEFAULT_LOOK,**opts)


def render_canonical(out_dir,**opts):
    return _canonical(out_dir,target=TARGET_NAME,look=DEFAULT_LOOK,**opts)


def render_look_portraits(out_dir,*,target,look,**opts):
    portrait=render_canonical_portrait(render_frame('idle',0,1,look=look))
    return write_portrait_sheet(target,{'default':PortraitClip.still(portrait)},out_dir)


def _target_spec(suffix,look):
    target=TARGET_NAME+('_'+suffix if suffix else '')
    keep_distinct(target,*PARTS)
    return target,{'render':partial(render_look,target=target,look=look),
                   'render_canonical':partial(_canonical,target=target,look=look),
                   'render_portraits':partial(render_look_portraits,target=target,look=look),
                   'actor_metadata':_metadata(target)}


TARGETS=dict(_target_spec(suffix,look) for suffix,look in PRESETS.items())
