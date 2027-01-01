"""Captain Badely's ship (`pvn_voyage_ship`, PvN dimension): a large wooden
pirate ship that flies because she burns.

Drawn in room coordinates (`_district_props`) on the numbers of the room's
generator (`generators/voyage/make_specs.py`, `ship`): the main deck (y 832),
the quarterdeck over the great cabin (y 688, x ..704), the forecastle (y 736,
x 1952..2256), the yards, the stays and the bowsprit. She flies east.

- `voyage_ship_hull_aft`, `_mid` and `_bow` are three windows on one drawing.
- `voyage_ship_cabin`: the great cabin, cut open.
- `voyage_ship_rig_mizzen`, `_main` and `_fore`: a mast, its yards, sails and
  shrouds. `voyage_ship_jibs`: the sails and the ropes between them.
- `voyage_ship_wing_far` is up behind the masts, and `voyage_ship_wing_near` is
  in front of the hull. The fire on them, and in the hull's fire troughs, is
  the engine's (`ignition_looks.ron`): the art has none.
- `voyage_ship_flag` moves. The other pieces are still.
- `port_sky_ship` and `port_sky_ship_near`: the same drawings, small and shut, over the pirate docks.

No drop shadows.
"""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import arch, blend, box, oval, path, poly, spiral, toon
from .castle_godwin import GLYPHS
from .pirate_port_props import PAL

#: What the board on her bow says. The name can change: it is only here and
#: on the area card (`area_cards.ron`), and no id holds it.
SHIP_NAME = "THE THRASHER"

INK, COOL, WARM = (42, 24, 32), (78, 44, 96), (255, 236, 176)
OAK, OAK_DARK, OAK_LIGHT = (168, 98, 56), (112, 62, 44), (214, 146, 84)
DECK_WOOD, SPAR = (208, 152, 94), (146, 86, 50)
GOLD, RED, NAVY, IRON = (244, 190, 74), (198, 58, 46), (44, 62, 104), (74, 70, 86)
SAIL, SAIL_PATCH, ROPE = (252, 238, 206), (236, 196, 140), (196, 156, 98)
EMBER, SOOT, GLASS = (232, 104, 44), (66, 46, 50), (255, 214, 122)

DECK, QUARTERDECK, FORECASTLE = 832, 688, 736
QD_END, FC_START, BOW = 704, 1952, 2256
MIZZEN, MAINMAST, FOREMAST = 400, 1200, 1776
NEST = 288


def art(draw):
    return toon(draw, INK, COOL, WARM)


class _Window:
    """A canvas that shows another piece's coordinates: `at` is where their
    0, 0 is on the real canvas, and `scale` is the size of one of their units."""

    def __init__(self, c, at, scale):
        self.W, self.H, self.paint = c.W, c.H, c.paint
        self.k = c.k * scale
        self.o = ((c.o[0] - at[0]) / scale, (c.o[1] - at[1]) / scale)


# --- small parts ------------------------------------------------------------

def board(p, x0, x1, y, thick=9, colour=DECK_WOOD):
    """The walked edge of a deck: its top is at `y`."""
    p.shape(box(x0, y, x1, y + thick, 2), colour, 2.2, (0, 3), (0, 2.4))


def rail(p, x0, x1, deck, high=30, step=26):
    """The far bulwark rail: turned posts under a cap."""
    for i in range(int((x1 - x0) // step) + 1):
        x = x0 + i * step
        p.shape(path([(x - 3.5, deck), (x - 4.6, deck - high * .35), (x - 2, deck - high * .6), (x - 3, deck - high), (x + 3, deck - high),
                      (x + 2, deck - high * .6), (x + 4.6, deck - high * .35), (x + 3.5, deck)]) + " Z", OAK_LIGHT, 1.8, (2, 0), 1)
    p.shape(box(x0 - 7, deck - high - 7, x1 + 7, deck - high + 1, 3), RED, 2.2, (0, 2.6), (0, 1.8))


def barrel(p, x, foot, w=34, h=44, colour=OAK):
    p.shape(path([(x - w * .4, foot), (x - w * .5, foot - h / 2), (x - w * .4, foot - h), (x + w * .4, foot - h), (x + w * .5, foot - h / 2), (x + w * .4, foot)]) + " Z",
            colour, 2.4, (7, 0), 2, lambda: [p.line(f"M {x + k * w * .22},{foot} V {foot - h}", 1.2, OAK_DARK) for k in (-1, 0, 1)])
    for y in (foot - h * .8, foot - h * .2):
        p.shape(box(x - w * .49, y - 3, x + w * .49, y + 3, 1.5), IRON, 1.6, (6, 0), 1)


def lantern(p, x, y, s=1.0):
    p.line(f"M {x},{y - 10 * s} V {y}", 2.2)
    p.shape(poly([(x - 8 * s, y + 3 * s), (x + 8 * s, y + 3 * s), (x + 6 * s, y + 22 * s), (x - 6 * s, y + 22 * s)]), GLASS, 2.2 * s, (3 * s, 0), 2 * s)
    p.line(f"M {x},{y + 3 * s} V {y + 22 * s}", 1.6 * s)
    p.shape(poly([(x - 10 * s, y + 4 * s), (x, y - 5 * s), (x + 10 * s, y + 4 * s)]), GOLD, 2.0 * s, 2, 1)
    p.shape(box(x - 8 * s, y + 21 * s, x + 8 * s, y + 26 * s, 1.5), GOLD, 2.0 * s, 1.5, 1)


def skull(p, x, y, s, colour=(250, 240, 214)):
    """The captain's mark: a wallaroo's skull with long ears and a flame."""
    for d in (-1, 1):
        p.shape(path([(x + d * 5 * s, y - 9 * s), (x + d * 10 * s, y - 30 * s), (x + d * 17 * s, y - 27 * s), (x + d * 13 * s, y - 6 * s)]) + " Z", colour, 1.8 * s, 0, 0)
    p.shape(path([(x - 13 * s, y - 3 * s), (x - 9 * s, y - 13 * s), (x + 9 * s, y - 13 * s), (x + 13 * s, y - 3 * s), (x + 7 * s, y + 6 * s), (x + 6 * s, y + 15 * s),
                  (x - 6 * s, y + 15 * s), (x - 7 * s, y + 6 * s)], True), colour, 1.8 * s, 0, 0)
    for d in (-1, 1):
        p.fill(oval(x + d * 5.6 * s, y - 2 * s, 3.4 * s, 4 * s), INK)
    p.fill(poly([(x - 2 * s, y + 8 * s), (x + 2 * s, y + 8 * s), (x, y + 5 * s)]), INK)
    p.line(f"M {x - 4 * s},{y + 12 * s} H {x + 4 * s}", 1.3 * s)


# --- the hull ---------------------------------------------------------------

SHEER = [(6, 700), (4, 760), (20, 872), (58, 962), (150, 1026), (330, 1056), (900, 1070), (1700, 1066), (1980, 1046), (2140, 996), (2232, 920), (2262, 832), (2272, 742)]
PORTS = tuple(range(300, 2100, 164))


def _hull(p, ports=PORTS, troughs=None):
    outline = path(SHEER) + f" L {BOW + 14},{FORECASTLE} L {FC_START},{FORECASTLE} L {FC_START},{DECK} L 0,{DECK} L 0,{QUARTERDECK + 12} Z"

    def planks():
        for y in range(754, 840, 17):
            p.line(f"M {FC_START},{y} Q 2120,{y + 2} 2300,{y - 4}", 1.5, OAK_DARK)
        for k, y in enumerate(range(846, 1070, 17)):
            sag = 16 * (1 - (y - 840) / 230)
            p.line(f"M -10,{y - sag} Q 1100,{y + sag + 8} 2300,{y - sag * 2}", 1.5, OAK_DARK)
            rng = random.Random(f"butt{k}")
            for _ in range(13):
                x = rng.uniform(20, 2230)
                p.line(f"M {x},{y - 1} v 17", 1.5, OAK_DARK)
        # The bottom is tarred, and dark with soot over the fire trough.
        p.fill("M -10,1000 Q 1100,1022 2300,980 V 1100 H -10 Z", SOOT, .92)
        for k in range(30):
            x = 60 + k * 75
            p.fill(path([(x - 34, 1010), (x - 20, 984), (x - 6, 952 + (k * 37) % 26), (x + 8, 982), (x + 30, 1010)]) + " Z", SOOT, .55)

        # The wales: a red one and a gold one over the ports, a gold one under.
        for y0, y1, tone in ((852, 866, RED), (869, 875, GOLD), (944, 954, GOLD)):
            lift = 14 if y0 < 900 else 10
            p.shape(f"M -10,{y0 - lift} Q 1100,{y0 + lift + 6} 2290,{y0 - lift * 2} V {y1 - lift * 2} Q 1100,{y1 + lift + 6} -10,{y1 - lift} Z", tone, 2.2, (0, 3), (0, 2))

    p.shape(outline, OAK, 4.2, (0, 16), (0, 4), planks)
    for x in ports:
        y = 906 + 6 * math.sin(math.pi * x / 2256)
        p.shape(box(x - 25, y - 21, x + 25, y + 21, 3), RED, 2.8, 3, 2)
        p.fill(box(x - 18, y - 14, x + 18, y + 15), (30, 18, 26))
        # The gun looks out at us.
        p.shape(oval(x, y + 1, 14), IRON, 2.6, 4, 2.4)
        p.shape(oval(x, y + 1, 8.6), (38, 32, 44), 2.0, 0, 0)
        # The lid, up.
        p.shape(poly([(x - 25, y - 23), (x + 25, y - 23), (x + 20, y - 38), (x - 20, y - 38)]), OAK_LIGHT, 2.4, (0, 4), (0, 2))
        for d in (-1, 1):
            p.line(f"M {x + d * 11},{y - 36} V {y - 24}", 2.6, IRON)
    # The fire troughs: iron, on brackets, full of coal.
    for x0, x1 in troughs or TROUGHS:
        for i in range(int((x1 - x0 - 24) // 70) + 1):
            x = x0 + 16 + i * 70
            p.line(f"M {x},{TROUGH_Y + 4} l 0,26 l 16,8", 5.0)
            p.line(f"M {x},{TROUGH_Y + 4} l 0,26", 2.2, IRON)
        rng = random.Random(f"coal{x0}")
        p.puffs([(x, TROUGH_Y - 1 - rng.uniform(0, 5), rng.uniform(6, 10)) for x in range(int(x0) + 8, int(x1) - 4, 11)], (96, 46, 44), 2, 0, .4)
        p.shape(poly([(x0, TROUGH_Y), (x1, TROUGH_Y), (x1 - 12, TROUGH_Y + 18), (x0 + 12, TROUGH_Y + 18)]), IRON, 3.0, (0, 6), (0, 2.6))


TROUGH_Y = 1000
TROUGHS = ((180, 500), (560, 880), (1400, 1720), (1780, 2040))


def hull_aft(p):
    _hull(p)
    quarter_gallery(p)


def quarter_gallery(p):
    # The quarter gallery and the great lantern over the stern.
    p.shape(path([(6, 846), (0, 890), (22, 932), (72, 950), (170, 946), (210, 926), (218, 846)]) + " Z", OAK_LIGHT, 3.2, (0, 9), 2.4)
    for i in range(3):
        x = 26 + i * 62
        p.shape(arch(x, x + 46, 878, 920, 18), GLASS, 2.8, (9, 0), 3, lambda x=x: p.line(f"M {x + 23},850 V 922 M {x},890 H {x + 46} M {x},906 H {x + 46}", 2.0, INK))
    p.shape(box(-4, 924, 214, 933, 3), GOLD, 2.4, (0, 3), 2)
    p.shape(box(-4, 842, 224, 853, 3), RED, 2.4, (0, 4), 2)


def name_board(p, cx, y, h=17):
    """A gold board with the ship's name in its middle."""
    unit = h / 6
    steps = [unit * 5.6 for ch in SHIP_NAME]
    half = sum(steps) / 2
    p.shape(box(cx - half - 12, y - 7, cx + half + 10, y + h + 7, 5), GOLD, 3.0, (0, 5), 2.4)
    x = cx - half
    for ch, step in zip(SHIP_NAME, steps):
        for stroke in (GLYPHS[ch] if ch != " " else ()):
            p.line("M " + " L ".join(f"{x + a * unit:.2f},{y + b * unit:.2f}" for a, b in stroke), 2.9, INK)
        x += step


def hull_bow(p, ports=PORTS, troughs=None):
    # Her figurehead is a carved flame, on the beakhead behind the ladder.
    p.shape(path([(2236, 764), (2290, 776), (2352, 754), (2392, 716), (2372, 776), (2316, 822), (2250, 846)]) + " Z", OAK_LIGHT, 3.2, (0, 9), 2.4)
    for i, (x, y, r) in enumerate(((2388, 712, 1.0), (2360, 742, .8), (2328, 762, .66))):
        p.shape(path([(x - 22 * r, y + 18 * r), (x - 14 * r, y - 14 * r), (x + 6 * r, y - 40 * r), (x + 10 * r, y - 16 * r), (x + 26 * r, y - 22 * r), (x + 22 * r, y + 10 * r), (x + 2 * r, y + 26 * r)], True),
                (GOLD, EMBER, GOLD)[i], 2.8, 5 * r, 2.4)
        p.line(spiral(x + 2 * r, y + 6 * r, 9 * r, 1.5), 2.2, RED)
    _hull(p, ports, troughs)
    name_board(p, 2126, 768)
    # Her anchor hangs at the bow.
    p.line("M 2170,790 V 836", 5.0)
    p.line("M 2170,790 V 836", 2.0, ROPE)
    p.shape(oval(2170, 838, 8), IRON, 2.6, 2, 1)
    p.shape(oval(2170, 838, 3.4), OAK, 1.6, 0, 0)
    p.line("M 2170,846 V 920 M 2146,858 H 2194 M 2128,896 Q 2140,926 2170,926 Q 2200,926 2212,896", 12)
    p.line("M 2170,846 V 920 M 2146,858 H 2194 M 2128,896 Q 2140,926 2170,926 Q 2200,926 2212,896", 6.4, IRON)


def deck_dressing(p):
    """The far rail, the steps and the things that are part of the deck."""
    rail(p, 846, 1880, DECK)
    # The front of the great cabin: its bulkhead and door.
    p.shape(box(684, 697, 708, DECK, 2), OAK_LIGHT, 2.6, (7, 0), 2)
    # The steps up to the quarterdeck. A body stands on each.
    for x0, x1, y in ((712, 760, 736), (760, 808, 784)):
        p.shape(poly([(x0, y + 6), (x1, y + 6), (x1, DECK), (x0, DECK)]), OAK, 2.4, (0, 6), 0,
                lambda x0=x0, x1=x1, y=y: [p.line(f"M {x0},{yy} H {x1}", 1.5, OAK_DARK) for yy in range(int(y) + 22, DECK, 16)])
        board(p, x0 - 2, x1 + 3, y)
    p.line("M 712,700 L 712,690 L 812,752 V 832", 6.6)
    p.line("M 712,700 L 712,690 L 812,752 V 832", 2.8, GOLD)
    # The gangway's gate in the rail.
    for x in (872, 936):
        p.shape(box(x - 6, 744, x + 6, DECK, 2), OAK_LIGHT, 2.6, (4, 0), 1.6)
        p.shape(oval(x, 738, 9), GOLD, 2.4, 3, 2)
    p.shape(path([(872, 756), (904, 742), (936, 756), (936, 768), (904, 756), (872, 768)]) + " Z", RED, 2.4, 3, 1.6)
    p.shape(box(880, 792, 928, DECK, 0), DECK_WOOD, 2.2, (0, 5), 2, lambda: [p.line(f"M 880,{y} H 928", 1.6, OAK_DARK) for y in (804, 814, 824)])
    # The main hatch and its grating.
    p.shape(box(1390, 812, 1466, DECK, 3), OAK_DARK, 2.8, (0, 6), 2, lambda: [p.line(f"M {x},812 V 832", 2.0, DECK_WOOD) for x in range(1402, 1460, 12)])
    board(p, 1384, 1472, 806, 8, OAK_LIGHT)
    for x, w, h in ((1010, 34, 46), (1590, 36, 48), (1628, 32, 42)):
        barrel(p, x, DECK, w, h)
    # In case of no fire: a torch behind glass.
    p.shape(box(1316, 742, 1352, 800, 3), RED, 2.8, 4, 2)
    p.fill(box(1322, 750, 1346, 792), (250, 232, 190))
    p.line("M 1334,788 V 770", 5, OAK_DARK)
    p.shape(path([(1328, 770), (1326, 760), (1334, 752), (1342, 760), (1340, 770)]) + " Z", ROPE, 1.8, 2, 1)
    p.line("M 1324,786 L 1330,752 M 1332,790 L 1336,774", 1.6, (255, 255, 255))
    # The forecastle's face, and its step.
    p.shape(box(FC_START, FORECASTLE + 6, FC_START + 60, DECK, 0), OAK, 2.8, (0, 8), 0,
            lambda: [p.line(f"M {FC_START},{y} h 60", 1.6, OAK_DARK) for y in range(758, 832, 16)])
    p.shape(box(1888, 792, 1952, DECK, 0), OAK, 2.4, (0, 6), 0, lambda: p.line("M 1888,812 H 1952", 1.6, OAK_DARK))
    board(p, 1884, 1954, 784)
    p.shape(arch(FC_START + 14, FC_START + 48, 782, DECK, 20), OAK_DARK, 2.6, 4, 2)
    p.shape(oval(FC_START + 40, 806, 3), GOLD, 1.6, 0, 0)
    board(p, FC_START - 4, BOW + 16, FORECASTLE, 10)
    board(p, QD_END, FC_START, DECK, 10)
    # The forecastle's rail.
    rail(p, 2030, 2210, FORECASTLE)


# --- the great cabin --------------------------------------------------------

def cabin(p):
    p.shape(box(0, 692, 700, DECK, 0), (122, 66, 48), 0, 0, 0, lambda: [p.line(f"M {x},692 V 832", 1.6, OAK_DARK) for x in range(24, 700, 28)])
    p.shape(box(0, 796, 700, DECK), OAK_DARK, 2.0, (0, 6), 1.6, lambda: [p.line(f"M {x},796 V 832", 2.0, INK) for x in range(50, 700, 74)])
    # The stern windows, and the sky in them.
    for x in (40, 104, 168):
        p.shape(arch(x, x + 48, 734, 790, 22), (150, 214, 236), 3.4, (8, 0), 3, lambda x=x: p.line(f"M {x + 24},700 V 792 M {x},748 H {x + 48} M {x},768 H {x + 48}", 2.4, OAK_LIGHT))
    # The chart, with a route that turns back for a detour.
    p.shape(box(262, 712, 392, 784, 2), (244, 222, 168), 2.8, 4, 2, lambda: (
        p.fill(path([(276, 760), (290, 738), (316, 744), (308, 772)], True), (150, 178, 110)), p.fill(path([(346, 736), (368, 722), (384, 740), (362, 752)], True), (150, 178, 110))))
    p.line("M 300,752 C 326,716 352,776 330,768 S 350,730 366,738", 2.6, RED)
    p.line("M 361,733 l 10,10 M 371,733 l -10,10", 2.8, RED)
    # The bunk, with a wanted poster of himself over it.
    p.shape(box(438, 786, 556, 806, 3), OAK_LIGHT, 2.8, (0, 6), 2)
    p.shape(path([(442, 788), (446, 772), (500, 770), (552, 774), (552, 788)]) + " Z", NAVY, 2.6, 4, 2)
    p.shape(box(444, 766, 474, 780, 5), SAIL, 2.2, 3, 1.4)
    for x in (444, 548):
        p.shape(box(x - 5, 768, x + 5, DECK, 2), OAK_LIGHT, 2.4, 3, 1.4)
    p.shape(box(480, 710, 520, 760, 1), (244, 222, 168), 2.4, 3, 1.4)
    skull(p, 500, 736, .8, (120, 72, 56))
    p.line("M 488,716 H 512", 3.2, RED)
    # The desk: a book of tales, a quill, a purse.
    p.shape(box(588, 782, 672, 792, 2), OAK_LIGHT, 2.8, (0, 3), 2)
    p.shape(box(596, 792, 664, DECK, 0), OAK, 2.6, (0, 8), 0, lambda: p.line("M 596,810 H 664 M 630,792 V 832", 1.8, OAK_DARK))
    p.shape(path([(602, 782), (604, 772), (622, 774), (640, 772), (642, 782)]) + " Z", SAIL, 2.2, 2, 1)
    p.line("M 622,774 V 782", 1.6)
    p.line("M 656,782 Q 654,762 668,748", 2.8, SAIL)
    for x in (236, 424, 576):
        lantern(p, x, 708, .8)
    board(p, 0, QD_END + 4, QUARTERDECK, 11)
    # Deck beams.
    for x in range(30, 700, 90):
        p.shape(box(x, 699, x + 14, 708, 1), OAK_DARK, 1.8, 0, 1)


def quarterdeck_dressing(p):
    """The stern rail, the wheel and the binnacle."""
    rail(p, 60, 690, QUARTERDECK)
    x = 224
    p.shape(poly([(x - 14, QUARTERDECK), (x - 8, 636), (x + 8, 636), (x + 14, QUARTERDECK)]), OAK, 2.8, (6, 0), 2)
    for k in range(8):
        a = k * math.tau / 8
        p.line(f"M {x},{632} L {x + 40 * math.cos(a)},{632 + 40 * math.sin(a)}", 7.4)
        p.line(f"M {x},{632} L {x + 39 * math.cos(a)},{632 + 39 * math.sin(a)}", 3.6, OAK_LIGHT)
    p.line(oval(x, 632, 27), 10)
    p.line(oval(x, 632, 27), 5.4, GOLD)
    p.shape(oval(x, 632, 8), RED, 2.6, 2, 2)
    # The stern lantern on its bracket.
    p.line("M 60,650 V 590 Q 60,572 40,572", 7)
    p.line("M 60,650 V 590 Q 60,572 40,572", 3, GOLD)
    lantern(p, 38, 580, 1.5)
    # A stern chaser on its carriage.
    p.shape(poly([(110, 686), (116, 664), (170, 664), (176, 686)]), OAK, 2.6, (0, 6), 2)
    for w in (124, 162):
        p.shape(oval(w, 682, 7), OAK_LIGHT, 2.4, 2, 1.4)
    p.shape(path([(178, 652), (176, 668), (110, 670), (92, 672), (92, 648), (110, 650)]) + " Z", IRON, 2.8, (0, 7), (0, 2.6))
    p.shape(box(86, 645, 96, 675, 2), IRON, 2.6, (0, 6), 2)
    p.shape(oval(183, 660, 6), IRON, 2.4, 2, 1)


# --- the rigging ------------------------------------------------------------

def mast(p, x, top, foot, w=20):
    p.shape(poly([(x - w / 2, foot), (x - w * .36, top), (x + w * .36, top), (x + w / 2, foot)]), SPAR, 3.0, (w * .34, 0), 2)
    for y in range(int(top) + 60, int(foot) - 20, 92):
        p.shape(box(x - w * .54, y, x + w * .54, y + 11, 2), ROPE, 2.0, (5, 0), 1, lambda y=y: p.line(f"M {x - w},{y + 5.5} H {x + w}", 1.2, OAK_DARK))
    p.shape(oval(x, top - 5, w * .42), GOLD, 2.6, 3, 2)


def shrouds(p, x, foot, top, half, thin=14):
    for d in (-1, 1):
        for k in (1.0, .72):
            p.line(f"M {x + d * half * k},{foot} L {x + d * thin * k},{top}", 4.4)
            p.line(f"M {x + d * half * k},{foot} L {x + d * thin * k},{top}", 2.0, ROPE)
        for n in range(1, int((foot - top) // 22)):
            t = n * 22 / (foot - top)
            w = half + (thin - half) * t
            p.line(f"M {x + d * w},{foot - n * 22} L {x + d * w * .72},{foot - n * 22 + 1}", 1.8, OAK_DARK)
        p.shape(oval(x + d * half, foot - 7, 6), OAK_LIGHT, 2.2, 2, 1)


def yard(p, x0, x1, y):
    """A yard whose top edge is walked on at `y`."""
    p.shape(path([(x0, y), (x0, y + 8), (x0 + 30, y + 13), (x1 - 30, y + 13), (x1, y + 8), (x1, y)]) + " Z", SPAR, 3.0, (0, 5), (0, 2.6))
    p.shape(box(x0 - 7, y - 1, x0 + 5, y + 10, 3), GOLD, 2.2, 2, 1)
    p.shape(box(x1 - 5, y - 1, x1 + 7, y + 10, 3), GOLD, 2.2, 2, 1)


def square_sail(p, x0, x1, top, foot, tag, patches=2):
    """A sail that the wind fills toward the bow."""
    rng, w, h = random.Random(tag), x1 - x0, foot - top
    d = (f"M {x0 + 12},{top} L {x1 - 12},{top} C {x1 + w * .10},{top + h * .4} {x1 + w * .12},{top + h * .75} {x1 + w * .03},{foot} "
         f"Q {(x0 + x1) / 2 + w * .06},{foot - h * .20} {x0 - 4},{foot} C {x0 + w * .10},{top + h * .7} {x0 + w * .08},{top + h * .35} {x0 + 12},{top} Z")

    def cloth():
        for k in range(1, 6):
            x = x0 + w * k / 6
            p.line(f"M {x},{top} C {x + w * .07},{top + h * .4} {x + w * .08},{top + h * .7} {x + w * .02},{foot}", 1.6, blend(SAIL, OAK, .32))
        p.fill(f"M {x0},{top} C {x0 + w * .2},{top + h * .35} {x0 + w * .2},{top + h * .7} {x0},{foot} L {x0 - 40},{foot} L {x0 - 40},{top} Z", blend(SAIL, COOL, .22), .8)
        # Scorched along the foot, and mended.
        for k in range(7):
            x = x0 + w * (k + .5) / 7
            p.fill(path([(x - w * .08, foot + 8), (x - w * .03, foot - h * (.20 + .07 * (k % 3))), (x + w * .02, foot - h * .16), (x + w * .08, foot + 8)]) + " Z", blend(SAIL_PATCH, SOOT, .35), .75)
        for _ in range(patches):
            x, y, r = rng.uniform(x0 + w * .2, x1 - w * .28), rng.uniform(top + h * .12, foot - h * .5), rng.uniform(15, 22)
            p.shape(poly([(x, y), (x + r * 1.4, y + 3), (x + r * 1.3, y + r), (x - 2, y + r * .9)]), rng.choice([SAIL_PATCH, (226, 128, 96), (140, 168, 190)]), 1.8, 0, 0)

    p.shape(d, SAIL, 3.4, (13, 0), 3, cloth)
    for t in range(8):
        x = x0 + 20 + (w - 40) * t / 7
        p.line(f"M {x},{top - 5} v 9", 3.4, ROPE)


def rig_main(p):
    square_sail(p, 1040, 1360, 652, 792, "main course", 3)
    square_sail(p, 1072, 1328, 476, 622, "main top", 1)
    square_sail(p, 1110, 1290, 332, 450, "main gallant", 1)
    mast(p, MAINMAST, 172, DECK, 26)
    shrouds(p, MAINMAST, DECK, 650, 96, 40)
    shrouds(p, MAINMAST, 640, 476, 44, 26)
    p.shape(box(1112, 322, 1288, 333, 4), SPAR, 2.8, (0, 4), 2)
    yard(p, 1040, 1360, 640)
    yard(p, 1072, 1328, 464)
    # The crow's nest: its floor is walked on.
    p.shape(path([(1146, NEST + 4), (1158, NEST + 34), (1242, NEST + 34), (1254, NEST + 4)]) + " Z", OAK, 3.0, (9, 5), 2,
            lambda: [p.line(f"M {x},{NEST} L {1200 + (x - 1200) * .82},{NEST + 36}", 1.6, OAK_DARK) for x in range(1158, 1250, 14)])
    for x in (1150, 1250):
        p.shape(box(x - 4, NEST - 34, x + 4, NEST + 4, 2), OAK_LIGHT, 2.4, 2, 1)
    p.line(f"M 1150,{NEST - 28} H 1250 M 1150,{NEST - 14} H 1250", 5)
    p.line(f"M 1150,{NEST - 28} H 1250 M 1150,{NEST - 14} H 1250", 2.2, ROPE)
    board(p, 1142, 1258, NEST, 9)


def rig_fore(p):
    square_sail(p, 1632, 1920, 620, 768, "fore course", 2)
    square_sail(p, 1672, 1880, 460, 592, "fore top", 2)
    mast(p, FOREMAST, 330, DECK, 24)
    shrouds(p, FOREMAST, DECK, 620, 84, 38)
    shrouds(p, FOREMAST, 606, 460, 42, 24)
    yard(p, 1632, 1920, 608)
    yard(p, 1672, 1880, 448)


def rig_mizzen(p):
    # The driver: a fore-and-aft sail on a boom and a gaff.
    d = "M 386,384 L 176,300 C 120,420 104,540 84,618 Q 230,592 386,614 Z"
    p.shape(d, (232, 94, 60), 3.4, (12, 0), 3, lambda: (
        [p.line(f"M {386 - 40 * k},{384 - 16 * k} C {360 - 46 * k},460 {350 - 50 * k},540 {346 - 52 * k},618", 1.8, (170, 56, 52)) for k in range(1, 6)],
        p.shape(poly([(212, 520), (246, 524), (242, 552), (208, 548)]), SAIL_PATCH, 1.8, 0, 0)))
    skull(p, 262, 452, 2.1, (255, 226, 150))
    p.line("M 398,392 L 160,292", 13)
    p.line("M 398,392 L 160,292", 7, SPAR)
    p.line("M 398,620 L 66,626", 13)
    p.line("M 398,620 L 66,626", 7, SPAR)
    mast(p, MIZZEN, 250, QUARTERDECK, 22)
    shrouds(p, MIZZEN, QUARTERDECK, 556, 60, 30)
    yard(p, 272, 528, 544)


def jibs(p):
    for (a, b, c), tone in ((((1792, 350), (2560, 660), (2120, 640)), SAIL), (((1792, 420), (2360, 706), (1990, 672)), (232, 94, 60))):
        p.shape(f"M {a[0]},{a[1]} L {b[0]},{b[1]} Q {(b[0] + c[0]) / 2},{(b[1] + c[1]) / 2 - 22} {c[0]},{c[1]} Q {(a[0] + c[0]) / 2 + 46},{(a[1] + c[1]) / 2 - 10} {a[0]},{a[1]} Z",
                tone, 3.2, (0, 12), 3, lambda a=a, b=b, c=c: [p.line(f"M {c[0] + (b[0] - c[0]) * t},{c[1] + (b[1] - c[1]) * t} L {a[0] + (b[0] - a[0]) * t * .8},{a[1] + (b[1] - a[1]) * t * .8}", 1.7, OAK) for t in (.2, .4, .6, .8)])
    # The bowsprit is walked on: its top is the line of the room.
    p.shape(poly([(2200, 736), (2256, 736), (2592, 656), (2600, 662), (2596, 672), (2256, 760), (2200, 760)]), SPAR, 3.2, (0, 8), (0, 3))
    for x in (2330, 2430, 2520):
        y = 736 - (x - 2256) * 80 / 336
        p.shape(poly([(x, y - 1), (x + 12, y - 4), (x + 12, y + 18), (x, y + 21)]), ROPE, 2.2, 2, 1)
    p.shape(oval(2598, 664, 8), GOLD, 2.6, 3, 2)


def _rope(p, a, b, drop=0.0):
    d = f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 + drop} {b[0]},{b[1]}"
    p.line(d, 5.4)
    p.line(d, 2.6, ROPE)


STAYS = (((528, 544), (1040, 640), (RED, GOLD, SAIL, NAVY)), ((1328, 464), (1672, 448), (GOLD, NAVY, RED, SAIL)))


def frost(p):
    """A thin cap of snow and clear ice between the flags."""
    for a, b, _ in STAYS:
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = int(dx // 40)
        for i in range(n):
            x, y = a[0] + dx * (i + .5) / n, a[1] + dy * (i + .5) / n
            length = (16, 10, 21, 12, 14)[i % 5]
            p.shape(poly([(x - 6, y + 3), (x + 5, y + 3), (x + 1, y + length)]), (145, 201, 233), 1.6, 1, .4)
            p.line(f"M {x - 3},{y + 4} l 3,{length - 7}", 1.8, (234, 252, 255))
            if i % 3 != 1:
                p.line(f"M {x + 8},{y + 3} l -1,7", 3, (183, 223, 246))
        p.line(f"M {a[0]},{a[1] + 2} l {dx},{dy}", 6.2, (153, 212, 241))
        p.line(f"M {a[0]},{a[1]} l {dx},{dy}", 4, (242, 254, 255))


def stays(p):
    """The two ropes that are walked on, with pennants."""
    for a, b, tones in STAYS:
        n = int((b[0] - a[0]) // 40)
        for i in range(1, n):
            x = a[0] + (b[0] - a[0]) * i / n
            y = a[1] + (b[1] - a[1]) * i / n
            p.shape(poly([(x - 11, y + 5), (x + 11, y + 6), (x + 1, y + 32)]), tones[i % 4], 2.2, 3, 1.4)
        p.line(f"M {a[0]},{a[1] + 4} L {b[0]},{b[1] + 4}", 10.4)
        p.line(f"M {a[0]},{a[1] + 3.6} L {b[0]},{b[1] + 3.6}", 6.0, ROPE)
        for i in range(n * 4):
            x = a[0] + (b[0] - a[0]) * i / (n * 4)
            y = a[1] + (b[1] - a[1]) * i / (n * 4)
            p.line(f"M {x},{y + 1.4} l 6,5", 1.4, OAK_DARK)


def stays_back(p):
    """The standing rigging behind all of it."""
    for a, b in (((400, 258), (1190, 420)), ((1200, 190), (1770, 360)), ((1200, 186), (430, 676)), ((1776, 344), (1400, 820)), ((1200, 190), (780, 818)),
                 ((400, 258), (70, 660))):
        _rope(p, a, b, 10)


# --- the wings --------------------------------------------------------------

def _wing(p, root, elbow, tips, cloth, dark, ribs, bone=16.0):
    """A wing of sailcloth on spars. `tips` go from the leading one to the
    last; the cloth is cut in a curve from each to the next."""
    d = f"M {root[0][0]},{root[0][1]} L {elbow[0]},{elbow[1]} L {tips[0][0]},{tips[0][1]}"
    for a, b in zip(tips, tips[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        d += f" Q {mx + (elbow[0] - mx) * .34},{my + (elbow[1] - my) * .34} {b[0]},{b[1]}"
    last = tips[-1]
    mx, my = (last[0] + root[1][0]) / 2, (last[1] + root[1][1]) / 2
    d += f" Q {mx + (elbow[0] - mx) * .26},{my + (elbow[1] - my) * .26} {root[1][0]},{root[1][1]} Z"

    def seams():
        for a, b in zip(tips, tips[1:]):
            p.fill(poly([elbow, a, ((a[0] * 2 + b[0]) / 3, (a[1] * 2 + b[1]) / 3)]), dark, .55)
        for r in ribs:
            pts = [(elbow[0] + (t[0] - elbow[0]) * r, elbow[1] + (t[1] - elbow[1]) * r) for t in tips]
            p.line(path(pts), 2.0, dark)
        # The burnt edge.
        for t in tips:
            p.fill(oval(t[0], t[1], 46), blend(dark, SOOT, .6), .5)

    p.shape(d, cloth, 4.2, (10, 6), 4, seams)
    for t in tips:
        w = bone * .62
        p.line(f"M {elbow[0]},{elbow[1]} L {t[0]},{t[1]}", w + 6)
        p.line(f"M {elbow[0]},{elbow[1]} L {t[0]},{t[1]}", w, SPAR)
        # An iron fire basket at the end of each spar.
        p.shape(poly([(t[0] - 13, t[1] - 5), (t[0] + 13, t[1] - 5), (t[0] + 8, t[1] + 10), (t[0] - 8, t[1] + 10)]), IRON, 2.8, 4, 2)
    p.line(f"M {root[0][0]},{root[0][1] + 8} L {elbow[0]},{elbow[1]}", bone + 8)
    p.line(f"M {root[0][0]},{root[0][1] + 8} L {elbow[0]},{elbow[1]}", bone, OAK_LIGHT)
    p.shape(oval(elbow[0], elbow[1], bone * .95), GOLD, 3.2, 5, 3)
    p.shape(oval(elbow[0], elbow[1], bone * .36), IRON, 2.2, 0, 0)


FAR_TIPS = ((650, 176), (584, 300), (640, 420), (742, 520))
NEAR_TIPS = ((560, 1150), (700, 1196), (850, 1200), (1000, 1180))


def wing_far(p):
    _wing(p, ((1010, 832), (900, 832)), (900, 330), FAR_TIPS, (226, 106, 74), (176, 62, 66), (.45, .74), 17)


def wing_near(p):
    _wing(p, ((1290, 968), (1220, 1030)), (1080, 1036), NEAR_TIPS, (240, 118, 66), (188, 66, 58), (.42, .72), 20)
    p.shape(oval(1296, 976, 22), IRON, 3.4, 7, 3)
    p.shape(oval(1296, 976, 9), GOLD, 2.6, 3, 2)


# --- things on the deck -----------------------------------------------------

def cannon(p):
    """A deck gun on its carriage, 90 wide: it points right."""
    f = 52
    p.shape(poly([(6, f - 4), (12, f - 22), (60, f - 22), (66, f - 4)]), OAK, 2.6, (0, 6), 2)
    for x in (18, 54):
        p.shape(oval(x, f - 7, 7), OAK_LIGHT, 2.6, 2.4, 1.6)
        p.fill(oval(x, f - 7, 2), INK)
    p.shape(path([(6, 12), (4, 24), (10, 33), (70, 30), (84, 30), (84, 11), (70, 12), (12, 8)]) + " Z", IRON, 3.0, (0, 8), (0, 3))
    for x in (26, 50):
        p.shape(box(x, 8, x + 5, 33, 1.5), GOLD, 2.0, (0, 4), 1.4)
    p.shape(box(80, 8, 89, 33, 2.5), IRON, 2.8, (0, 6), 2)
    p.shape(oval(4, 20, 4), IRON, 2.4, 1, 1)


def shot_rack(p):
    p.puffs([(12, 30, 9), (30, 30, 9), (48, 30, 9), (21, 16, 9), (39, 16, 9)], IRON, 2.4, 0, .5)
    p.shape(box(1, 34, 59, 44, 2), OAK, 2.6, (0, 4), 2)


def oil_buckets(p):
    """The fire marshal's buckets: they hold oil, to put on the fire."""
    p.shape(box(0, 4, 118, 12, 2), OAK_LIGHT, 2.6, (0, 3), 1.6)
    for x in (6, 112):
        p.shape(box(x - 5, 0, x + 5, 74, 2), OAK, 2.6, 3, 1.6)
    for x in (30, 59, 88):
        p.line(f"M {x - 11},36 Q {x},12 {x + 11},36", 4.4)
        p.line(f"M {x - 11},36 Q {x},12 {x + 11},36", 1.6, IRON)
        p.shape(poly([(x - 13, 34), (x + 13, 34), (x + 9, 60), (x - 9, 60)]), RED, 2.6, (5, 0), 2)
        p.shape(oval(x, 34, 13, 3.6), (40, 28, 40), 2.2, 0, 0)
        # The mark of a flame, not of a drop.
        p.fill(path([(x - 5, 54), (x - 5, 47), (x, 41), (x + 5, 47), (x + 5, 54)]) + " Z", GOLD)


def capstan(p):
    p.line("M 0,18 H 84", 9)
    p.line("M 0,18 H 84", 4.6, OAK_LIGHT)
    p.shape(path([(28, 62), (32, 34), (24, 22), (60, 22), (52, 34), (56, 62)]) + " Z", OAK, 3.0, (8, 0), 2)
    p.shape(box(20, 9, 64, 24, 4), OAK_LIGHT, 3.0, (0, 5), 2)
    p.shape(box(22, 40, 62, 52, 4), ROPE, 2.4, (0, 4), 1.4, lambda: p.line("M 22,44 H 62 M 22,48 H 62", 1.2, OAK_DARK))
    p.shape(oval(42, 9, 9, 6), GOLD, 2.6, 2, 2)


def flag(p, t):
    """The colours at the main truck. The wind is from ahead."""
    def edge(x, top):
        k = x / 128
        return top + math.sin(k * 7.0 - t * math.tau) * 9 * k
    xs = [i * 8 for i in range(17)]
    left = lambda x: 146 - x
    up = [(left(x), edge(x, 14)) for x in xs]
    low = [(left(x), edge(x, 78)) for x in xs]
    p.line("M 148,0 V 104", 8)
    p.line("M 148,0 V 104", 3.6, GOLD)
    p.shape(path(up) + " L " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in low[::-1]) + " Z", (40, 34, 48), 3.2, (0, 10), 3)
    y = edge(66, 46)
    skull(p, left(66), y, 1.25)
    p.shape(oval(148, 5, 6), GOLD, 2.4, 2, 1)


# --- the same ship, over the pirate docks -------------------------------------

#: In `pirate_port_docks` she lies over the warehouse, small, and seen from
#: outside. These are the numbers of that room (`generators/pirate_port`): her
#: scale, where her own 0, 0 is, the sill and the sides of her entry port, and
#: her gangway down to the roof.
DOCKS_SCALE, DOCKS_AT = 0.34, (880.0, 28.0)
DOCKS_PORT, DOCKS_SILL = (1330, 1378), 384
DOCKS_GANGWAY = ((1318, 384), (1390, 384), (1494, 448))
#: No gun port and no trough is where the entry port is, and no gun port is
#: half behind it.
DOCKS_PORTS = tuple(x for x in PORTS if x not in (1284, 1448))
DOCKS_TROUGHS = ((180, 500), (560, 880), (1540, 1720), (1780, 2040))


def _cabin_shut(p):
    """The great cabin from outside: her planks, and lit windows."""
    p.shape(box(0, 692, 706, DECK + 4, 0), OAK, 3.2, (0, 8), 3, lambda: [p.line(f"M 0,{y} H 706", 1.5, OAK_DARK) for y in range(712, 832, 17)])
    for x in range(60, 660, 96):
        p.shape(arch(x, x + 56, 732, 800, 22), GLASS, 5.0, (9, 0), 3, lambda x=x: p.line(f"M {x + 28},700 V 802 M {x},766 H {x + 56}", 3.0, INK))
    board(p, 0, QD_END + 4, QUARTERDECK, 11)


def _docks_ship(p):
    stays_back(p)
    wing_far(p)
    jibs(p)
    for rig in (rig_mizzen, rig_main, rig_fore, stays):
        rig(p)
    _cabin_shut(p)
    quarterdeck_dressing(p)
    hull_bow(p, DOCKS_PORTS, DOCKS_TROUGHS)
    quarter_gallery(p)
    deck_dressing(p)


def _docks_gangway(p):
    """Her entry port, the plank down to the roof, and two mooring lines: she
    would leave if they let her. In the coordinates of the docks."""
    x0, x1 = DOCKS_PORT
    p.shape(box(x0 - 6, 322, x1 + 6, DOCKS_SILL, 2), RED, 1.8, 2, 1)
    p.shape(box(x0, 328, x1, DOCKS_SILL, 0), (30, 18, 26), 1.4, 0, 0)
    p.fill(poly([(x0 + 8, DOCKS_SILL), (x0 + 16, 344), (x1 - 16, 344), (x1 - 8, DOCKS_SILL)]), (112, 62, 44), .8)
    p.shape(box(x0 - 8, 318, x1 + 8, 324, 2), GOLD, 1.6, 1.4, 1)
    lantern(p, x0 + 24, 332, .5)
    a, b, d = DOCKS_GANGWAY
    p.shape(box(a[0], a[1], b[0], a[1] + 6, 1), DECK_WOOD, 1.6, (0, 2), 1)
    p.shape(poly([b, d, (d[0] - 8, d[1]), (b[0], b[1] + 7)]), DECK_WOOD, 1.6, (0, 2), 1)
    at = lambda t: (b[0] + (d[0] - b[0]) * t, b[1] + (d[1] - b[1]) * t)
    for i in range(1, 9):
        x, y = at(i / 9)
        p.line(f"M {x},{y} v 4", 2.2, OAK_DARK)
    posts = [at(t) for t in (.02, .34, .66, .97)]
    for x, y in posts:
        p.shape(box(x - 1.6, y - 24, x + 1.6, y, .6), OAK_LIGHT, 1.2, 0, 0)
    for (px, py), (qx, qy) in zip(posts, posts[1:]):
        d_ = f"M {px},{py - 22} Q {(px + qx) / 2},{(py + qy) / 2 - 17} {qx},{qy - 22}"
        p.line(d_, 2.8)
        p.line(d_, 1.4, ROPE)
    for hx, hy, bx in ((936, 366, 902), (1560, 366, 1478)):
        d_ = f"M {hx},{hy} Q {(hx + bx) / 2 + 3},{(hy + 440) / 2 + 6} {bx},438"
        p.line(d_, 2.8)
        p.line(d_, 1.4, ROPE)
        p.shape(box(bx - 5, 436, bx + 5, 448, 1.5), IRON, 1.4, 2, 1)


def docks_ship(c, k):
    art(_docks_ship)(_Window(c, DOCKS_AT, DOCKS_SCALE), k)


def docks_flag(c, k, t):
    """Her flag at the main truck, where the voyage's room has it (1050, 66)."""
    fly = (DOCKS_AT[0] + 1050 * DOCKS_SCALE, DOCKS_AT[1] + 66 * DOCKS_SCALE)
    art(flag)(_Window(c, fly, DOCKS_SCALE), k, t)


def docks_ship_near(c, k):
    """What is in front of her hull: the near wing, then the gangway. It is
    its own picture, because a picture has at most eight fires."""
    art(wing_near)(_Window(c, DOCKS_AT, DOCKS_SCALE), k)
    art(_docks_gangway)(c, k)


PIECES: Dict[str, Piece] = {
    "voyage_ship_wing_far": Piece((540, 130, 1040, 832), art(wing_far)),
    "voyage_ship_stays_back": Piece((40, 170, 1800, 832), art(stays_back)),
    "voyage_ship_jibs": Piece((1770, 330, 2612, 776), art(jibs)),
    "voyage_ship_rig_mizzen": Piece((50, 230, 540, 688), art(rig_mizzen)),
    "voyage_ship_rig_main": Piece((1020, 150, 1404, 832), art(rig_main)),
    "voyage_ship_rig_fore": Piece((1616, 310, 1960, 832), art(rig_fore)),
    "voyage_ship_frost": Piece((520, 430, 1680, 690), art(frost)),
    "voyage_ship_stays": Piece((520, 430, 1680, 690), art(stays)),
    "voyage_ship_cabin": Piece((0, 684, 712, 832), art(cabin)),
    "voyage_ship_quarterdeck": Piece((14, 552, 704, 690), art(quarterdeck_dressing)),
    "voyage_ship_hull_aft": Piece((0, 730, 760, 1071), art(hull_aft)),
    "voyage_ship_hull_mid": Piece((760, 826, 1520, 1080), art(_hull)),
    "voyage_ship_hull_bow": Piece((1520, 660, 2424, 1080), art(hull_bow)),
    "voyage_ship_deck": Piece((680, 684, 2280, 844), art(deck_dressing)),
    "voyage_ship_wing_near": Piece((536, 940, 1324, 1216), art(wing_near)),
    "voyage_ship_cannon": Piece((-2, 0, 92, 54), art(cannon)),
    "voyage_ship_shot_rack": Piece((-2, 0, 62, 46), art(shot_rack)),
    "voyage_ship_oil_buckets": Piece((-2, -2, 120, 76), art(oil_buckets)),
    "voyage_ship_capstan": Piece((-4, 0, 88, 64), art(capstan)),
    "voyage_ship_flag": Piece((0, -4, 156, 104), art(flag), frames=8, frame_ms=110),
    # pirate_port_docks: all of her in two pictures, and the flag.
    "port_sky_ship": Piece((872, 40, 1772, 450), docks_ship),
    "port_sky_ship_flag": Piece((1234, 46, 1294, 90), docks_flag, frames=8, frame_ms=110),
    "port_sky_ship_near": Piece((890, 304, 1580, 450), docks_ship_near),
}

TARGETS = targets(PIECES, PAL)
