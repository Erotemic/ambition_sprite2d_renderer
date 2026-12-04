"""Things along the primeval trail (the jungle dimension): small pieces, each
standing on the ground at the foot of its frame, placed in the trail's rooms
by `tools/ambition_ldtk_tools/specs/scenery_overlay.py`.

- `jungle_fern_clump`: giant ferns.
- `jungle_fallen_log`: a mossy fallen trunk with a shelf fungus.
- `jungle_nest`: a nest of speckled eggs in a ring of twigs (one egg hatching).
- `jungle_idol_head`: a toppled stone head, mossed, a fern growing out of it.
- `jungle_ribcage`: the bones of something very big, half sunk.
- `jungle_ranger_hut`: the trail ranger's hut by the gate.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._botanical_art import fern_clump_parts
from ._severable_art import draw_layers, layer_anchors
from ._district_props import Piece, targets
from ._town_kit import box, scale
from .primeval_props import BONE, MOSS, PAL, TEMPLE_LIGHT, fern


def fern_clump(c, _, part=None):
    """Paint the shared botanical components or one complete component."""
    draw_layers(c, fern_clump_parts, part)


def fallen_log(c, k):
    g = 60
    rng = c.rand("bark")
    bark = c.mask(lambda p: p.poly([(18, g - 4), (22, 35), (36, 30), (65, 29), (80, 26), (118, 29), (145, 27), (175, 29), (201, 25), (240, 26), (244, 57), (222, g), (188, 57), (151, g), (122, 56), (94, 59), (48, g)]))
    c.put(bark, (99, 69, 44))
    c.tone(bark * (c.noise("bark_fibres", 15, 6, 3) - .5), .46)
    grooves = [[(x, y + 1.8 * math.sin(x / 19 + phase) + 1.3 * math.sin(x / 7 + phase)) for x in range(21, 242, 5)]
               for y, phase in ((33, 2), (39, .7), (46, 4), (53, 2.7))]
    c.put(bark * c.mask(lambda p: [p.line(pts, 1.8) for pts in grooves]), (54, 39, 27), .85)
    c.put(bark * c.mask(lambda p: [p.line([(x, y - 1.5) for x, y in pts], .9) for pts in grooves]), (155, 111, 67), .8)
    c.put(c.mask(lambda p: p.ellipse(240, 43, 10, 17)), (78, 51, 33))
    c.put(c.mask(lambda p: p.ellipse(240, 43, 7.8, 14.4)), (184, 143, 91))
    rings = [[(240 + rx * math.cos(a), 43 + ry * math.sin(a)) for a in np.linspace(0, math.tau, 45)] for rx, ry in ((2, 3), (4.3, 7.1), (6.4, 11.6))]
    c.put(c.mask(lambda p: [p.line(pts, .7) for pts in rings]), (117, 79, 46))
    c.put(c.mask(lambda p: p.line([(240, 43), (245, 51), (247, 55)], .8)), (111, 76, 48))
    moss = np.clip((c.noise("log_moss", 15, 4, 3) - .41) * 5, 0, 1) * c.mask(box(24, 25, 229, 39))
    c.put(moss * bark, (71, 115, 49))
    c.put(c.mask(lambda p: [p.ellipse(x, y, rng.uniform(1.4, 3.4), rng.uniform(.7, 1.4)) for x, y in [(rng.uniform(35, 225), rng.uniform(29, 34)) for _ in range(110)]]) * bark * moss, (145, 163, 72), .62)
    for x, y, w in ((89, 35, 11), (104, 40, 8), (114, 35, 6)):
        c.put(c.mask(lambda p: p.ellipse(x, y, w, 4)), (112, 61, 37))
        c.put(c.mask(lambda p: p.ellipse(x, y - 1.2, w, 2.7)), (213, 163, 83))
        c.put(c.mask(lambda p: p.line([(x - w * .8, y), (x, y + 1.5), (x + w * .8, y)], .7)), (248, 216, 150))
    fern(c, 37, g, 37, "log_fern")


def nest(c, k):
    g = 70
    rng = c.rand("twigs")
    # Interwoven twigs curve around the cup rather than crossing at random.
    c.put(c.mask(lambda p: p.ellipse(90, g - 12, 79, 19)), (82, 55, 34))
    c.put(c.mask(lambda p: p.ellipse(90, g - 17, 67, 10)), (51, 39, 26))
    sticks = [[], [], []]
    for i in range(95):
        start = rng.uniform(0, math.tau)
        span = rng.uniform(.35, 1.3)
        rx, ry = rng.uniform(58, 81), rng.uniform(9, 18)
        pts = [(90 + rx * math.cos(a), g - 14 + ry * math.sin(a)) for a in np.linspace(start, start + span, 9)]
        sticks[i % 3].append(pts)
    for pts, colour in zip(sticks, ((117, 81, 46), (155, 112, 62), (189, 145, 85))):
        c.put(c.mask(lambda p: [p.line(path, 1.4) for path in pts]), colour)
    for i, (x, y) in enumerate(((60, g - 34), (90, g - 38), (120, g - 33))):
        outline = [(x + 13 * math.cos(a) * (1 + .13 * math.sin(a)), y + 18 * math.sin(a)) for a in np.linspace(0, math.tau, 41)]
        egg = c.mask(lambda p: p.poly(outline))
        c.put(egg, (226, 212, 179))
        c.tone(egg * np.clip((c.x - x) / 13, -1, 1), -.17)
        c.put(egg * c.mask(lambda p: p.ellipse(x - 5, y - 6, 6, 9), blur=2), (250, 242, 216), .6)
        specks = [(x + rng.uniform(-11, 11), y + rng.uniform(-16, 16), rng.uniform(.4, 1.5), rng.uniform(.6, 1.8)) for _ in range(20)]
        c.put(c.mask(lambda p: [p.ellipse(*q) for q in specks]) * egg, (138, 106, 73), .8)
        c.put(egg * c.mask(lambda p: p.line(outline, .75)), (110, 85, 59), .5)
    crack = [(78, 29), (84, 25), (88, 32), (93, 25), (98, 30), (103, 26)]
    c.put(c.mask(lambda p: p.poly([*crack, (100, 35), (94, 37), (89, 34), (83, 36)])), (73, 56, 39))
    c.put(c.mask(lambda p: p.ellipse(91, 31, 4.2, 3.8)), (103, 143, 62))
    c.put(c.mask(lambda p: p.ellipse(91, 31, 1.7, 3)), (20, 25, 17))
    c.put(c.mask(lambda p: p.ellipse(90, 30, .85)), (245, 242, 218))
    # A low foreground weave covers the lower edges of the eggs.
    c.put(c.mask(lambda p: [p.line([(x, g - 11 + 2 * math.sin(x / 11 + i)) for x in range(16, 165, 4)], 1.6) for i in (0, 2, 4)]), (145, 98, 53))


def idol_head(c, k):
    g = 110
    pts = [(20, g), (30, g - 80), (70, g - 100), (130, g - 92), (150, g - 40), (140, g)]
    head = c.mask(lambda p: p.poly(pts))
    c.put(head, TEMPLE_LIGHT)
    c.tone(head * (c.noise("idol_stone", 15, 11, 3) - .5), .28)
    c.put(head * c.mask(lambda p: p.poly([(30, 30), (44, 40), (36, 90), (20, 110)])), (111, 119, 93))
    c.put(head * c.mask(lambda p: p.poly([(36, 29), (70, 10), (130, 18), (137, 38), (93, 31), (52, 42)])), (147, 153, 120))
    c.put(c.mask(lambda p: [p.poly(q) for q in ([(48, 43), (79, 38), (85, 54), (55, 61)], [(97, 38), (127, 42), (130, 58), (99, 56)])]), (64, 72, 53))
    c.put(c.mask(lambda p: [p.poly(q) for q in ([(51, 47), (76, 44), (77, 52), (55, 55)], [(101, 45), (123, 46), (124, 53), (101, 53)])]), (31, 39, 31))
    c.put(c.mask(lambda p: p.poly([(87, 43), (98, 42), (104, 73), (85, 80), (77, 72)])), (148, 153, 118))
    c.put(c.mask(lambda p: p.poly([(98, 42), (104, 73), (85, 80), (91, 72)])), (108, 116, 87))
    c.put(c.mask(lambda p: p.poly([(62, 88), (92, 84), (120, 87), (119, 99), (66, 101)])), (85, 91, 69))
    c.put(c.mask(lambda p: p.line([(65, 92), (88, 91), (115, 92)], 3.2)), (41, 48, 35))
    c.put(c.mask(lambda p: [p.line(q, 1.4) for q in ([(37, 28), (43, 46), (41, 58), (47, 69)], [(129, 22), (117, 29), (118, 35)], [(32, 102), (47, 88), (57, 86)], [(141, 73), (131, 84), (137, 93)])]), (87, 94, 71))
    moss = np.clip((c.noise("idol_moss", 10, 8, 3) - .57) * 5, 0, 1) * head
    c.put(moss, MOSS, .82)
    fern(c, 120, g - 88, 27, "idol_fern")


def ribcage(c, k):
    g = 120
    dark = scale(BONE, .60)
    # Both sides of the skeleton share the same vertebral ridge.
    spine = [(23, 115), (64, 88), (108, 78), (156, 73), (204, 80), (249, 91), (285, 99)]
    for far in (True, False):
        for i, (x, y) in enumerate(spine[1:-1]):
            length = 86 + 32 * math.sin(i * math.pi / 4)
            width = 27 - i * 1.8
            points = [(x + (4 if far else 0) + width * (1 - math.cos(a)) - 8 * math.sin(a),
                       y - length * .64 * math.sin(a) + (g - y - 7) * (a / math.pi)**2)
                      for a in np.linspace(0, math.pi, 25)]
            # A thicker root, rounded shaft, tapered end.
            c.put(c.mask(lambda p: [p.line(points[j:j + 2], 7.5 - j * .18) for j in range(24)]), dark if far else scale(BONE, .85))
            if not far:
                c.put(c.mask(lambda p: p.line([(px - 1.1, py - .9) for px, py in points[:-2]], 1.8)), BONE)
    c.put(c.mask(lambda p: p.line(spine, 8)), dark)
    c.put(c.mask(lambda p: p.line(spine, 4.8)), BONE)
    verts = [(x, y) for (x0, y0), (x1, y1) in zip(spine, spine[1:]) for x, y in [(x0 + t * (x1 - x0), y0 + t * (y1 - y0)) for t in np.linspace(.05, .9, 4)]]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 5.1, 4) for x, y in verts]), scale(BONE, .78))
    c.put(c.mask(lambda p: [p.ellipse(x - .6, y - .8, 3.9, 2.7) for x, y in verts]), BONE)
    # A worn reptilian skull and detached lower jaw, joined at the hinge.
    skull = [(270, 87), (276, 73), (290, 68), (301, 70), (317, 82), (318, 91), (303, 95), (290, 91), (280, 101)]
    c.put(c.mask(lambda p: p.poly(skull)), dark)
    c.put(c.mask(lambda p: p.poly([(273, 86), (278, 75), (290, 70), (300, 73), (316, 83), (315, 89), (302, 92), (290, 88), (280, 98)])), BONE)
    c.put(c.mask(lambda p: p.ellipse(285, 81, 5, 4)), (66, 58, 43))
    c.put(c.mask(lambda p: p.poly([(295, 80), (305, 82), (303, 87), (294, 86)])), (89, 76, 57))
    c.put(c.mask(lambda p: p.ellipse(312, 85, 2, 1.5)), (76, 65, 48))
    c.put(c.mask(lambda p: p.poly([(278, 98), (288, 101), (314, 95), (316, 99), (291, 108), (280, 104)])), scale(BONE, .83))
    c.put(c.mask(lambda p: [p.poly([(x, 91), (x + 3, 92), (x + 1.6, 96)]) for x in (296, 301, 306, 311)]), BONE)
    rng = c.rand("buried")
    c.put(c.mask(lambda p: [p.ellipse(x, g - rng.uniform(2, 5), rng.uniform(6, 18), rng.uniform(2, 5)) for x in range(10, 316, 15)]), (73, 94, 48))


def ranger_hut(c, k):
    """The trailhead shelter: retain the deck and open doorway."""
    g = 150
    wood, wood_dark, thatch = (128, 92, 58), (77, 54, 34), (176, 150, 84)
    c.put(c.mask(lambda p: [p.rect(x, 110, x + 9, g) for x in (20, 185)]), wood_dark)
    c.put(c.mask(lambda p: [p.line([(x, 142), (x + d, 112)], 5) for x, d in ((25, 27), (190, -27))]), wood_dark)
    c.put(c.mask(box(10, 104, 210, 112)), wood_dark)
    c.put(c.mask(box(10, 104, 210, 106)), (186, 145, 88))
    c.put(c.mask(box(30, 38, 190, 104)), wood)
    c.put(c.mask(lambda p: [p.rect(30, y, 190, y + 1.2) for y in range(46, 104, 8)]), wood_dark)
    c.put(c.mask(lambda p: [p.line([(32, y), (188, y)], .7) for y in range(48, 104, 8)]), (170, 124, 77))
    c.put(c.mask(lambda p: [p.rect(x, 40, x + 5, 104) for x in (30, 185)]), wood_dark)
    c.put(c.mask(box(42, 46, 90, 104)), wood_dark)
    c.put(c.mask(box(46, 50, 86, 104)), (40, 34, 28))
    c.put(c.mask(lambda p: (p.rect(46, 50, 49, 104), p.rect(83, 50, 86, 104), p.rect(46, 50, 86, 53))), (156, 115, 69))
    roof = c.mask(lambda p: p.poly([(0, 42), (110, 4), (220, 42), (210, 50), (10, 50)]))
    c.put(roof, thatch)
    c.put(roof * c.mask(lambda p: [p.line([(x, 4 + abs(x - 110) * .345), (x + 4, 50)], 1.3) for x in range(1, 220, 5)]), (127, 101, 54), .9)
    c.put(roof * c.mask(lambda p: [p.line([(x, y + 1.2 * math.sin(x / 4)) for x in range(0, 221, 4)], 1.4) for y in (20, 32, 44)]), (111, 87, 49))
    c.put(roof * c.mask(lambda p: [p.line([(x, y - 1.8 + math.sin(x / 5)) for x in range(0, 221, 4)], 1) for y in (20, 32, 44)]), (219, 192, 113))
    c.put(c.mask(lambda p: p.line([(10, 49), (210, 49)], 2)), wood_dark)
    # Preserve the trail map and its skull-to-crown clues.
    c.put(c.mask(box(97, 47, 179, 97)), wood_dark)
    c.put(c.mask(box(100, 50, 176, 94)), (232, 222, 190))
    c.put(c.mask(lambda p: [p.ellipse(106 + i * 6, 78 - 10 * math.sin(i / 2), 1.2) for i in range(11)]), (150, 60, 50))
    c.put(c.mask(lambda p: (p.ellipse(132, 64, 4), p.rect(130, 66, 134, 69), p.poly([(160, 62), (166, 54), (170, 62), (174, 54), (176, 66), (160, 66)]))), (90, 80, 70))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.1) for x in (102, 174) for y in (52, 92)]), (122, 99, 63))
    c.put(c.mask(lambda p: p.rect(196, 50, 198, 68)), wood_dark)
    c.put(c.mask(lambda p: p.poly([(190, 80), (193, 75), (193.5, 70), (196, 67), (200, 67), (202, 71), (202, 75), (205, 80)])), (205, 158, 69))
    c.put(c.mask(lambda p: (p.rect(190, 79, 205, 81), p.ellipse(197.5, 82, 1.8))), (108, 79, 38))
    c.put(c.mask(box(32, 116, 56, 134)), (228, 227, 213))
    c.put(c.mask(lambda p: (p.rect(42, 118, 46, 130), p.rect(38, 122, 50, 126))), (180, 47, 41))
    c.put(c.mask(lambda p: p.rect(32, 131, 56, 134)), (156, 154, 137))
    # Woven coconut basket, with nuts standing above the rim.
    for x in (156, 168, 180):
        c.put(c.mask(lambda p: p.ellipse(x, 126, 8, 7)), (98, 68, 41))
        c.put(c.mask(lambda p: p.ellipse(x - 2, 124, 3.8, 2.2)), (150, 116, 68))
    basket = c.mask(lambda p: p.poly([(150, g), (190, g), (194, 128), (146, 128)]))
    c.put(basket, (154, 119, 68))
    c.put(basket * c.mask(lambda p: [p.line([(x, 128), (x + 8, 150)], 1.7) for x in range(140, 196, 5)]), (104, 74, 41))
    c.put(basket * c.mask(lambda p: [p.rect(146, y, 194, y + 1) for y in range(130, 150, 4)]), (211, 172, 99))
    c.put(c.mask(box(146, 128, 194, 130)), (99, 73, 43))


RUN_SPINE = ((2200, 368), (2224, 368), (2312, 352), (2416, 336),
             (2496, 344), (2560, 368), (2592, 368))


def run_rib_walk(c, k):
    """Weathered vertebrae on the exact authored walk line."""
    ground = 480
    shade = scale(BONE, .63)
    for x, top, reach in ((2248, 364, 24), (2290, 356, 34), (2332, 349, 46),
                          (2374, 342, 46), (2416, 336, 49), (2458, 340, 46),
                          (2500, 346, 36), (2542, 361, 29)):
        arc = [(x + reach * (1 - math.cos(t)) * .5, top + (ground - top) * math.sin(t * .5)) for t in np.linspace(0, math.pi, 25)]
        c.put(c.mask(lambda p: [p.line(arc[j:j + 2], 12 - j * .30) for j in range(24)]), shade)
        c.put(c.mask(lambda p: [p.line([(px - 1.8, py) for px, py in arc[j:j + 2]], 6 - j * .16) for j in range(24)]), scale(BONE, .92))
        c.put(c.mask(lambda p: p.ellipse(x + reach, ground - 2, 11, 2.8)), MOSS)
    underside = [(x, y + 16) for x, y in reversed(RUN_SPINE)]
    bone = c.mask(lambda p: p.poly([*RUN_SPINE, *underside]))
    c.put(bone, shade)
    c.tone(bone * (c.noise("run_spine", 9, 2, 2) - .5), .32)
    c.put(c.mask(lambda p: p.line(RUN_SPINE, 5)) * bone, BONE)
    verts = [(x0 + t * (x1 - x0), y0 + t * (y1 - y0)) for (x0, y0), (x1, y1) in zip(RUN_SPINE, RUN_SPINE[1:]) for t in np.linspace(.07, .92, max(1, int((x1 - x0) / 17)))]
    c.put(bone * c.mask(lambda p: [p.ellipse(x, y + 7, 8, 6) for x, y in verts]), scale(BONE, .86))
    c.put(bone * c.mask(lambda p: [p.line([(x - 7, y + 2), (x - 8, y + 8), (x - 6, y + 14)], 1.3) for x, y in verts]), shade)
    c.put(bone * c.mask(lambda p: [p.ellipse(x, y + 4.5, 5, 1.6) for x, y in verts]), BONE)
    fern(c, 2270, ground, 44, "west_ribs")
    fern(c, 2584, ground, 36, "east_ribs")


TRAILHEAD_FLOOR = 480
SURVEY_WALK = (1040, 1456, 384)
SURVEY_STEPS = ((1024, 1104, 432), (1424, 1536, 432))


PIECES: Dict[str, Piece] = {
    "jungle_run_rib_walk": Piece((2192, 320, 2624, 480), run_rib_walk),
    "jungle_ranger_hut": Piece((0, 0, 220, 150), ranger_hut),
    "jungle_fern_clump": Piece((0, 0, 230, 120), fern_clump, sever_parts=21, sever_anchors=layer_anchors(fern_clump_parts)),
    "jungle_fallen_log": Piece((0, 0, 260, 60), fallen_log),
    "jungle_nest": Piece((0, 0, 180, 70), nest),
    "jungle_idol_head": Piece((0, 0, 170, 110), idol_head),
    "jungle_ribcage": Piece((0, 0, 320, 120), ribcage),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
