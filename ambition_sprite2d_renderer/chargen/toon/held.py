"""Things to hold, in the cartoon pen: one drawing for the item of the game
(``targets/props/hand_items.py``) and for a thing painted in a fist (``gear``).

A drawing gets the pen, ``at(s, w)`` and the size of a centimetre. ``at`` is
the place ``s`` cm along the thing from the middle of the fist, and ``w`` cm
across it. The far end is at positive ``s``.
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import oval, path, poly
from .heirlooms import THINGS as _heirlooms
from .stage import FINE, IN, INK, LIT, OUT, mix, shade_of

BRASS, LEATHER = (240, 190, 84), (134, 84, 52)


def laser_sword(p, at, k: float) -> None:
    """A bar of light on a steel tube, that a smith of the valley fitted with a
    brass guard, a leather grip and a pommel."""
    p.fill(poly([at(9, 5.4), at(80, 4.8), at(84, 3.0), at(86, 0), at(84, -3.0), at(80, -4.8), at(9, -5.4)]), (110, 226, 255), .42)
    blade = poly([at(9, 2.6), at(79, 2.3), at(82.5, 0), at(79, -2.3), at(9, -2.6)])
    p.shape(blade, (110, 226, 255), 0, 0, 0, lambda: p.line("M {},{} L {},{}".format(*at(9, 0), *at(79, 0)), 2.3 * k, (250, 255, 255)))
    # Light has no ink: its line is a deeper colour of the light.
    p.line(blade, IN * .8, (24, 122, 168))
    p.shape(poly([at(-9, 2.0), at(8, 2.2), at(8, -2.2), at(-9, -2.0)]), LEATHER, IN, 0, 0)
    p.shape(path([at(7, 8), at(10, 7.4), at(10.4, 0), at(10, -7.4), at(7, -8), at(6.6, 0)], True), BRASS, IN, 0, 0)
    p.shape(oval(*at(-10.5, 0), 3.0 * k), BRASS, IN, 0, 0)


def flashlight(p, at, k: float) -> None:
    """A yellow flashlight, lit. The game draws its beam (``LightBeam``): a beam
    in the picture has hard ends. It came through the gate; no one in this world
    has a smartphone (``tech.no_smartphones`` in the story repository), and a
    light on a tube is not read as one."""
    yellow, dark = (250, 196, 52), (62, 64, 80)

    def ribs():
        for s in (-7.0, -4.4, -1.8, .8, 3.4):
            p.line("M {},{} L {},{}".format(*at(s, 4), *at(s, -4)), .9 * k, (206, 140, 36))
    p.shape(path([at(24, 5.6), at(26.4, 2.6), at(26.4, -2.6), at(24, -5.6)], True), (255, 252, 226), IN, 0, 0)
    p.shape(poly([at(-11, 3.5), at(12, 3.5), at(12, -3.5), at(-11, -3.5)]), yellow, IN, shade_of(7 * k), LIT, ribs)
    p.shape(poly([at(-13.6, 3.0), at(-10.6, 3.7), at(-10.6, -3.7), at(-13.6, -3.0)]), dark, IN, 0, 0)
    p.shape(poly([at(11, 3.7), at(20, 6.8), at(20, -6.8), at(11, -3.7)]), yellow, IN, shade_of(12 * k), LIT)
    p.shape(poly([at(19.4, 7.4), at(24, 7.4), at(24, -7.4), at(19.4, -7.4)]), dark, IN, 0, LIT)
    p.shape(oval(*at(7.4, -3.4), 1.9 * k), (232, 84, 60), FINE, 0, 0)


def top_hat(p, at, k: float) -> None:
    """The mayor's hat of Mara Town: a tall felt hat with a red band, and a
    brass cog on the band. The hand has it by the brim, and the crown is at the
    far end."""
    felt, band = (84, 72, 112), (190, 62, 70)

    def ribbon():
        p.fill(poly([at(2.5, 18), at(9.5, 18), at(9.5, -18), at(2.5, -18)]), band)
        p.line("M {},{} L {},{}".format(*at(9.8, 18), *at(9.8, -18)), FINE)
    crown = path([at(2, 14.0), at(14, 13.2), at(29, 15.6), at(31.5, 13), at(32.4, 0), at(31.5, -13), at(29, -15.6), at(14, -13.2), at(2, -14.0)], True)
    p.shape(crown, felt, OUT * .9, shade_of(28 * k), LIT, ribbon)
    p.shape(path([at(3.2, 22.6), at(1.2, 24.4), at(-2.2, 21), at(-4.2, 10), at(-4.6, 0), at(-4.2, -10), at(-2.2, -21), at(1.2, -24.4), at(3.2, -22.6), at(1.4, -12), at(.8, 0), at(1.4, 12)], True), felt, OUT * .9, 0, LIT)
    teeth = [at(6 + r * math.cos(a), 6 + r * math.sin(a)) for i in range(8)
             for r, a in ((4.0, (i - .28) * math.pi / 4), (6.3, (i - .18) * math.pi / 4), (6.3, (i + .18) * math.pi / 4), (4.0, (i + .28) * math.pi / 4))]
    p.shape(poly(teeth), BRASS, FINE, 0, 0)
    p.shape(oval(*at(6, 6), 1.5 * k), LEATHER, FINE * .8, 0, 0)


def _stroke(p, a, b, width: float, tone=None) -> None:
    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", width, *([tone] if tone else []))


PAPER, WOOD, SCRIBBLE = (250, 243, 222), (150, 92, 54), (112, 82, 70)

# The things of the artists. What has an upper side has it at negative ``w``.


def magnifying_glass(p, at, k: float) -> None:
    """A large lens in a brass ring, on a handle of dark wood."""
    p.shape(poly([at(-9, 2.2), at(9, 1.6), at(9, -1.6), at(-9, -2.2)]), WOOD, IN, 0, 0)
    p.shape(oval(*at(-9.4, 0), 2.5 * k), BRASS, IN * .9, 0, 0)
    c = at(20.5, 0)
    p.shape(oval(*c, 10.6 * k), BRASS, OUT * .85, 0, 0)
    p.shape(oval(*c, 8.2 * k), (188, 226, 238), IN * .8, 0, 0)
    a, b, q = at(16, -3.5), at(20, -6.2), at(17.2, -5.6)
    p.line(f"M {a[0]},{a[1]} Q {q[0]},{q[1]} {b[0]},{b[1]}", 1.9 * k, (255, 255, 255))
    p.shape(poly([at(7.6, 2.4), at(10.6, 2.4), at(10.6, -2.4), at(7.6, -2.4)]), BRASS, IN * .8, 0, 0)


def robot_remote(p, at, k: float) -> None:
    """Dr. Tad Small's remote control for his giant robot: one box, one long
    antenna and ONE button, which is as large as the box permits.
    His fist is under the button."""
    steel, dark, yellow = (142, 148, 158), (38, 41, 49), (226, 182, 48)
    p.line("M {},{} L {},{}".format(*at(23, 4.6), *at(54, 7.6)), 2.6 * k, INK)
    p.line("M {},{} L {},{}".format(*at(23, 4.6), *at(54, 7.6)), 1.2 * k, (207, 212, 218))
    p.shape(oval(*at(55, 7.7), 2.5 * k), (255, 90, 20), IN * .9, 0, 0)
    p.shape(oval(*at(24.6, 4.7), 2.1 * k), steel, IN * .8, 0, 0)

    def hazard():
        p.fill(poly([at(-9, 7.6), at(-5.4, 7.6), at(-5.4, -7.6), at(-9, -7.6)]), yellow)
        for w in (-6.0, -1.0, 4.0):
            _stroke(p, at(-9.4, w), at(-5.0, w + 3.4), IN * 1.3)
    p.shape(path([at(-9, 6.4), at(-7.8, 7.4), at(22.4, 8.4), at(24, 7.0), at(24, -7.0), at(22.4, -8.4), at(-7.8, -7.4), at(-9, -6.4)], True), dark, OUT * .85, shade_of(14 * k), LIT, hazard)
    p.shape(oval(*at(14.6, 0), 6.6 * k), steel, IN * .9, 0, 0)
    p.shape(oval(*at(14.6, 0), 5.0 * k), (216, 48, 36), IN * .9, 0, 0)
    p.shape(oval(*at(15.8, -1.4), 1.4 * k), (255, 150, 120), 0, 0, 0)


# The weapons of the rival captains of Roo Badely (``captains``).


def castaway_spoon(p, at, k: float) -> None:
    """All that Captain Musgrave had on the island. He says that it is a spoon,
    and Roo says that it is a spatula. The picture is on both sides."""
    wood = (186, 126, 74)
    p.shape(path([at(-12, 1.9), at(30, 1.5), at(38, 3.0), at(38, -3.0), at(30, -1.5), at(-12, -1.9)], True), wood, IN, 0, LIT)
    p.shape(path([at(34, 2.2), at(39, 7.6), at(50, 9.0), at(60, 8.2, ), at(62, 0), at(60, -8.2), at(50, -9.0), at(39, -7.6), at(34, -2.2)], True), wood, OUT * .9, shade_of(15 * k), LIT)
    for w in (-4.2, 0, 4.2):
        _stroke(p, at(43, w * .9), at(56, w), 2.0 * k, mix(wood, INK, .62))


def cornet(p, at, k: float) -> None:
    """A brass horn for a fanfare. No one is there to play it for him."""
    a, b = at(-14, 0), at(30, 0)
    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 3.0 * k + IN * 1.6)
    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 3.0 * k, BRASS)
    loop = path([at(16, 0), at(20, 7.5), at(10, 9.6), at(-2, 9.6), at(-9, 6.0), at(-4, 1.0)])
    p.line(loop, 2.8 * k + IN * 1.6)
    p.line(loop, 2.8 * k, mix(BRASS, INK, .16))
    p.shape(path([at(26, 1.6), at(37, 3.4), at(44, 9.8), at(46.5, 10.6), at(46.5, -10.6), at(44, -9.8), at(37, -3.4), at(26, -1.6)], True), BRASS, OUT * .9, shade_of(18 * k), LIT)
    for s in (1.0, 5.4, 9.8):
        _stroke(p, at(s, 0), at(s, -5.0), 2.6 * k + IN)
        _stroke(p, at(s, 0), at(s, -5.0), 2.6 * k, (250, 243, 222))
    p.shape(path([at(-18, 2.6), at(-13, 1.2), at(-13, -1.2), at(-18, -2.6)], True), BRASS, IN, 0, 0)


def long_match(p, at, k: float) -> None:
    """A match as long as an oar. It is not lit. It was for a docking fine."""
    p.shape(poly([at(-24, 1.8), at(62, 1.8), at(62, -1.8), at(-24, -1.8)]), (232, 200, 140), IN, 0, LIT)
    p.shape(path([at(58, 2.6), at(66, 4.6), at(74, 3.4), at(77, 0), at(74, -3.4), at(66, -4.6), at(58, -2.6)], True), (204, 48, 44), IN * 1.1, shade_of(7 * k), LIT)
    p.fill(path([at(-24, 1.8), at(-15, 1.8), at(-18, .6), at(-13, -.4), at(-17, -1.8), at(-24, -1.8)], True), (54, 42, 46))


def monkey_fist(p, at, k: float) -> None:
    """A length of rope with a weight in a ball of knots at its end."""
    hemp = (222, 184, 120)
    line = path([at(-10, 0), at(6, 0), at(16, 2.6), at(27, 1.0), at(34, 0)])
    p.line(line, 3.4 * k + IN * 1.7)
    p.line(line, 3.4 * k, hemp)
    c, r = at(42, 0), 9.4 * k
    p.shape(oval(*c, r), hemp, OUT * .9, shade_of(r * 2), LIT)
    dark = mix(hemp, INK, .5)
    for d in (-4.2, 0, 4.2):
        p.line(path([at(42 + d, 7.6), at(42 + d + 1.6, 0), at(42 + d, -7.6)]), FINE * 1.3, dark)
    p.line(path([at(35, 3.4), at(42, 5.0), at(49, 3.4)]), FINE * 1.3, dark)
    p.line(path([at(35, -3.4), at(42, -5.0), at(49, -3.4)]), FINE * 1.3, dark)


def mooring_post(p, at, k: float) -> None:
    """The post that Captain Neap was tied to at low tide, and he kept it."""
    wood, wet = (150, 108, 74), (92, 88, 70)
    p.shape(path([at(-14, 4.2), at(56, 6.2), at(58, 0), at(56, -6.2), at(-14, -4.2), at(-17, -1.0), at(-13, .4), at(-18, 2.0)], True), wood, OUT * .9, shade_of(11 * k), LIT,
            lambda: p.fill(poly([at(-20, 9), at(18, 9), at(14, 3), at(19, -3), at(15, -9), at(-20, -9)]), wet))
    p.shape(path([at(54, 7.4), at(61, 7.0), at(62.5, 0), at(61, -7.0), at(54, -7.4)], True), (98, 100, 112), IN, 0, LIT)
    for s in (30, 34.5, 39):
        _stroke(p, at(s, 7.0), at(s + 2.0, -7.0), 3.0 * k + IN * 1.5)
        _stroke(p, at(s, 7.0), at(s + 2.0, -7.0), 3.0 * k, (222, 184, 120))


def cursed_cutlass(p, at, k: float) -> None:
    """A really good cutlass. The cord on its guard is from the last person who
    pulled at it, and it broke."""
    steel = (206, 214, 226)
    p.shape(path([at(7, 3.0), at(26, 4.2), at(46, 8.6), at(62, 17.0), at(56, 5.6), at(44, -1.6), at(26, -4.6), at(7, -3.6)], True), steel, OUT * .85, shade_of(9 * k), LIT,
            lambda: p.line(path([at(10, 1.2), at(28, 1.8), at(46, 5.6), at(56, 11.0)]), FINE * 1.2, (120, 132, 156)))
    p.shape(poly([at(-9, 2.0), at(7, 2.2), at(7, -2.2), at(-9, -2.0)]), LEATHER, IN, 0, 0)
    guard = path([at(7, 6.0), at(9.4, -1), at(6, -7.4), at(-4, -8.6), at(-10.5, -3.0)])
    p.line(guard, 2.8 * k + IN * 1.6)
    p.line(guard, 2.8 * k, BRASS)
    p.shape(oval(*at(-10.8, 0), 2.8 * k), (88, 206, 150), IN, 0, 0)
    cord = path([at(3, -8.6), at(1, -14), at(5, -19), at(2, -24)])
    p.line(cord, 1.8 * k + IN)
    p.line(cord, 1.8 * k, (222, 184, 120))


def ear_trumpet(p, at, k: float) -> None:
    """A horn of brass: its thin end is for the ear, and its bell is as wide
    as a face."""
    horn = [(-13, 1.5), (2, 2.1), (13, 3.2), (22, 5.6), (28, 9.6), (32, 14.5)]
    p.shape(path([at(s, w) for s, w in horn]) + " L " + path([at(s, -w) for s, w in reversed(horn)])[2:] + " Z", BRASS, OUT * .85, shade_of(16 * k), LIT)
    edge = [at(32 + 3.6 * math.cos(t), 14.8 * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))]
    p.shape(path(edge, True), (148, 98, 42), IN, 0, 0)
    p.shape(poly([at(-16, 2.6), at(-12.4, 2.2), at(-12.4, -2.2), at(-16, -2.6)]), (72, 56, 62), IN * .9, 0, 0)
    _stroke(p, at(10, 3.4), at(10, -3.4), IN * .9)


def punched_roll(p, at, k: float) -> None:
    """A roll of punched paper: a fugue, as a job for a machine. Its end hangs
    under the hand."""
    rows = [(0, 7), (12.4, 4), (18.6, 10), (24.8, 6), (31, 12), (31, 1)]

    def holes():
        for w, s in (*rows, (12.4, 11), (6.2, 2), (24.8, 0), (18.6, 3.4)):
            p.fill(poly([at(s, w + 1.1), at(s + 2.6, w + 1.1), at(s + 2.6, w - 1.1), at(s, w - 1.1)]), (74, 58, 76))
    p.shape(path([at(-4, 0), at(-5, 12), at(-3, 24), at(-5.6, 37), at(4, 35), at(15.4, 38), at(17, 24), at(15, 12), at(16, 0)], True), PAPER, OUT * .8, (-2.0, 0), 0, holes)
    p.shape(poly([at(-6, 4.4), at(18, 4.4), at(18, -4.4), at(-6, -4.4)]), PAPER, OUT * .8, 0, LIT)
    p.shape(oval(*at(18, 0), 2.0 * k, 4.4 * k), mix(PAPER, (90, 60, 60), .22), IN * .9, 0, 0)
    for s in (-8.6, 21.4):
        p.shape(oval(*at(s, 0), 2.2 * k), WOOD, IN * .8, 0, 0)


def notebook(p, at, k: float) -> None:
    """An open notebook on its cover of leather, with a machine that flies on
    one page and mirror writing on the other."""
    p.shape(poly([at(-3, 2.6), at(30, 2.6), at(30, -21), at(-3, -21)]), LEATHER, OUT * .85, 0, 0)
    left, right = [at(-1.4, .4), at(13.5, 1.4), at(13.5, -18.6), at(-1.4, -19.6)], [at(13.5, 1.4), at(28.4, .4), at(28.4, -19.6), at(13.5, -18.6)]
    for page in (left, right):
        p.shape(poly(page), PAPER, IN * .8, 0, 0)
    for i in range(5):
        w = -16 + i * 3.4
        _stroke(p, at(1.2 + (i % 2) * 2, w), at(11.2, w), FINE * 1.1, SCRIBBLE)
    # The wings of a bat, on a frame.
    p.shape(path([at(21, -8), at(16.4, -14), at(15.4, -9), at(18, -7.4), at(21, -5.4), at(24, -7.4), at(26.6, -9), at(25.6, -14)], True), (214, 170, 110), FINE, 0, 0)
    _stroke(p, at(21, -12), at(21, -2), FINE * 1.2, SCRIBBLE)


def cathedral_model(p, at, k: float) -> None:
    """A model of a cathedral on a board, all waves and spires, that is not
    ready: one spire has a crane."""
    stone, tiles = (240, 216, 168), ((232, 96, 84), (66, 156, 190), (120, 178, 92), (244, 190, 74))
    for i, (s, high, wide) in enumerate(((4, -30, 3.0), (25, -27, 3.0), (10, -41, 3.4), (18.5, -36, 3.2))):
        spire = [at(s - wide, -4), at(s - wide * 1.1, high * .45), at(s - wide * .45, high * .84), at(s, high), at(s + wide * .45, high * .84), at(s + wide * 1.1, high * .45), at(s + wide, -4)]

        def windows(s=s, high=high):
            for t in (.34, .50, .66):
                p.fill(oval(*at(s, high * t), 1.0 * k, 1.6 * k), (120, 78, 72))
        p.shape(path(spire) + " Z", stone, IN, (-1.4, 0), 0, windows)
        if i != 3:
            p.shape(oval(*at(s, high - .8), 1.9 * k), tiles[i], FINE, 0, 0)
    # The crane.
    _stroke(p, at(18.5, -35), at(18.5, -43), IN * 1.3)
    _stroke(p, at(14.5, -43), at(28, -41), IN * 1.3)
    _stroke(p, at(27, -41), at(27, -35), FINE)
    front = [at(1, -3), at(2, -12), at(7, -15), at(14.5, -20), at(22, -15), at(27, -12), at(28, -3)]
    p.shape(path(front) + " Z", stone, IN, 0, 0)
    p.shape(path([at(11.4, -3), at(11.6, -9), at(14.5, -12), at(17.4, -9), at(17.6, -3)]) + " Z", (120, 78, 72), IN * .8, 0, 0)
    for s, tone in ((5.4, tiles[1]), (23.6, tiles[0])):
        p.shape(oval(*at(s, -8), 2.0 * k), tone, FINE, 0, 0)
    p.shape(poly([at(-9, 1.4), at(31, 1.4), at(31, -3), at(-9, -3)]), WOOD, OUT * .8, 0, LIT)


def toy_satellite(p, at, k: float) -> None:
    """A model of a satellite on a rod: a gold box with two blue wings and a
    dish."""
    _stroke(p, at(-10, 0), at(16, 0), 2.6 * k)
    _stroke(p, at(-10, 0), at(16, 0), 1.5 * k, (176, 188, 204))
    blue = (70, 116, 206)
    for way in (-1, 1):
        def cells(way=way):
            for w in (14, 19.5):
                _stroke(p, at(15, way * w), at(27, way * w), FINE, (176, 208, 250))
            _stroke(p, at(21, way * 8), at(21, way * 25), FINE, (176, 208, 250))
        _stroke(p, at(21, 0), at(21, way * 9), IN * 1.4)
        p.shape(poly([at(15.5, way * 8.6), at(26.5, way * 8.6), at(26.5, way * 25), at(15.5, way * 25)]), blue, IN, 0, 0, cells)
    p.shape(poly([at(14.5, 6), at(27, 6), at(27, -6), at(14.5, -6)]), BRASS, OUT * .8, 0, LIT)
    _stroke(p, at(27, 0), at(33, 0), IN * 1.2)
    p.shape(path([at(31, -7.5), at(35.6, -5), at(37, 0), at(35.6, 5), at(31, 7.5), at(32.8, 0)], True), (244, 242, 236), IN, 0, 0)


def shepherds_crook(p, at, k: float) -> None:
    """A tall crook of bent wood, to herd a film crew."""
    shaft = [at(-84, 0), at(52, 0), at(62, 1.5), at(68, 7), at(68, 14), at(62.5, 18.6), at(56, 17), at(54.5, 12)]
    d = path(shaft)
    p.line(d, 3.4 * k + OUT * 1.5)
    p.line(d, 3.4 * k, WOOD)
    _stroke(p, at(-80, -.8), at(50, -.8), FINE, mix(WOOD, (255, 226, 170), .5))
    p.shape(poly([at(-86, 2.2), at(-78, 2.2), at(-78, -2.2), at(-86, -2.2)]), (176, 188, 204), IN * .8, 0, 0)
    p.shape(poly([at(8, 2.4), at(13, 2.4), at(13, -2.4), at(8, -2.4)]), (206, 58, 66), IN * .8, 0, 0)


def typed_page(p, at, k: float) -> None:
    """The three laws, typed on one page. A robot has put a thumb on it."""
    p.shape(path([at(-2, 3), at(12, 2.2), at(22, 3.4), at(23, -14), at(22, -31), at(10, -30), at(-2, -31.4), at(-3, -14)], True), PAPER, OUT * .8, (-1.8, 0), 0)
    _stroke(p, at(4, -27.4), at(16, -27.4), IN * 1.1, SCRIBBLE)
    for i in range(3):
        w = -22.6 + i * 7.6
        p.fill(poly([at(.6, w - .9), at(2.8, w - .9), at(2.8, w + 1.5), at(.6, w + 1.5)]), (196, 62, 66))
        for j, end in enumerate((19.4, 14 + 2 * i)):
            _stroke(p, at(5, w + j * 2.9), at(end, w + j * 2.9), FINE * 1.1, SCRIBBLE)


def film_camera(p, at, k: float) -> None:
    """A film camera with two reels on its top, a long lens and a grip."""
    dark, mid = (62, 60, 78), (98, 100, 122)
    p.shape(poly([at(-3.2, 5), at(3.4, 5), at(3.0, -7), at(-3.0, -7)]), (44, 40, 54), IN, 0, 0)
    for s, r in ((-7.5, 8.6), (9.0, 8.6)):
        p.shape(oval(*at(s, -30), r * k), mid, OUT * .8, 0, LIT)
        for i in range(5):
            t = math.tau * i / 5 + .3
            p.fill(oval(*at(s + 4.7 * math.cos(t), -30 + 4.7 * math.sin(t)), 1.7 * k), dark)
        p.fill(oval(*at(s, -30), 1.4 * k), BRASS)
    p.shape(poly([at(17, -10.5), at(29, -9.5), at(29, -18.5), at(17, -17.5)]), dark, IN, 0, LIT)
    p.shape(poly([at(28, -7.4), at(35, -5.4), at(35, -22.6), at(28, -20.6)]), dark, OUT * .8, 0, 0)
    p.shape(path([at(34, -6.4), at(37, -9), at(37.6, -14), at(37, -19), at(34, -21.6)], True), (150, 206, 236), IN, 0, 0)
    p.shape(poly([at(-15, -5.5), at(18, -5.5), at(18, -23), at(-15, -23)]), mid, OUT * .85, shade_of(20 * k), LIT)
    p.shape(poly([at(-21, -15.4), at(-14.6, -14.4), at(-14.6, -20.6), at(-21, -21.6)]), dark, IN, 0, 0)
    p.shape(poly([at(-10, -9), at(6, -9), at(6, -19.6), at(-10, -19.6)]), mix(mid, dark, .5), IN * .8, 0, 0)
    p.shape(oval(*at(12, -19), 1.7 * k), (228, 66, 60), FINE, 0, 0)


def clapperboard(p, at, k: float) -> None:
    """A slate with its striped stick up. The take has three digits."""
    slate, white = (56, 56, 72), (248, 244, 232)

    def words():
        for w, a, b in ((-22, 9, 19), (-15.5, 9, 26), (-9, 9, 15)):
            _stroke(p, at(a, w), at(b, w), FINE * 1.4, white)
        for i, s in enumerate((20, 24, 28)):
            _stroke(p, at(s, -11.4), at(s, -6.4), IN * .8, (250, 206, 84))
    p.shape(poly([at(3, 1), at(33, 1), at(33, -27), at(3, -27)]), slate, OUT * .85, 0, 0, words)
    p.line("M {},{} L {},{}".format(*at(4, -18.8), *at(32, -18.8)), FINE, white)

    def stripes(a, b):
        """A stick from ``a`` to ``b``, with slanted stripes."""
        (s0, w0), (s1, w1) = a, b
        n, t = math.hypot(s1 - s0, w1 - w0), lambda u, v: at(s0 + (s1 - s0) * u + (w1 - w0) * v, w0 + (w1 - w0) * u - (s1 - s0) * v)
        h = 5.0 / n
        p.shape(poly([t(0, 0), t(1, 0), t(1, h), t(0, h)]), white, IN, 0, 0, lambda: [p.fill(poly([t(u, 0), t(u + .11, 0), t(u + .20, h), t(u + .09, h)]), slate) for u in (.0, .24, .48, .72)])
    stripes((3, -27), (33, -27))
    stripes((3, -32), (30, -45))
    p.shape(oval(*at(4.4, -31), 1.7 * k), BRASS, FINE, 0, 0)


def gate_analyzer(p, at, k: float) -> None:
    """The instrument of a gatewright: a steel frame, a lit screen with a gate
    on it, and two dials."""
    p.shape(poly([at(-9, 2.6), at(6, 2.6), at(6, -2.6), at(-9, -2.6)]), LEATHER, IN, 0, 0)
    p.shape(poly([at(4, 9), at(30, 9), at(33, 6), at(33, -14), at(30, -17), at(4, -17), at(2, -14), at(2, 6)]), (84, 98, 134), OUT * .85, shade_of(20 * k), LIT)
    glow = (110, 236, 240)
    p.shape(poly([at(6.4, 4.4), at(28.6, 4.4), at(28.6, -13.4), at(6.4, -13.4)]), (26, 60, 84), IN, 0, 0)
    p.line(oval(*at(17.5, -4.6), 6.6 * k), 1.8 * k, glow)
    p.line(path([at(8, -2), at(12, -7), at(16, -1), at(20, -9), at(24, -4), at(27, -6)]), 1.1 * k, (255, 206, 96))
    for s, tone in ((10, (232, 84, 60)), (15, (250, 206, 84))):
        p.shape(oval(*at(s, 6.8), 1.5 * k), tone, FINE, 0, 0)
    _stroke(p, at(28, -17), at(33, -27), IN * 1.4)
    p.shape(oval(*at(33.4, -28), 1.8 * k), glow, FINE, 0, 0)


def manifest_folio(p, at, k: float) -> None:
    """The register of the High Registrar: a blue cover with red corners, and
    tabs in its edge."""
    for i, tone in enumerate(((232, 98, 84), (250, 206, 84), (110, 190, 140))):
        p.shape(poly([at(24, -20 + i * 7), at(31, -20 + i * 7), at(31, -15 + i * 7), at(24, -15 + i * 7)]), tone, FINE, 0, 0)
    p.shape(poly([at(-2.4, 4), at(27.4, 4), at(27.4, -29), at(-2.4, -29)]), PAPER, IN, 0, 0)
    p.shape(poly([at(-4, 2), at(25, 2), at(25, -30.4), at(-4, -30.4)]), (56, 76, 138), OUT * .85, shade_of(20 * k), LIT)
    p.fill(poly([at(-4, 2), at(.6, 2), at(.6, -30.4), at(-4, -30.4)]), (150, 48, 62))
    for (s, w), (a, b) in (((25, -30.4), (-6, 6)), ((25, 2), (-6, -6))):
        p.shape(poly([at(s, w), at(s + a, w), at(s, w + b)]), BRASS, FINE, 0, 0)
    p.shape(poly([at(5, -21), at(20, -21), at(20, -26), at(5, -26)]), PAPER, FINE, 0, 0)
    from ...gate_administration_mark import Mark, shapes
    for piece in shapes(Mark()):
        p.fill(poly([at(12.6 + x * 6.4, -9 + y * 6.4) for x, y in piece]), BRASS)


THINGS = {fn.__name__: fn for fn in (gate_analyzer, manifest_folio, toy_satellite, shepherds_crook, typed_page, film_camera, clapperboard,
                                     laser_sword, flashlight, top_hat, magnifying_glass, robot_remote, ear_trumpet, punched_roll, notebook, cathedral_model,
                                     castaway_spoon, cornet, long_match, monkey_fist, mooring_post, cursed_cutlass)}
THINGS.update(_heirlooms)

__all__ = ["THINGS"]
