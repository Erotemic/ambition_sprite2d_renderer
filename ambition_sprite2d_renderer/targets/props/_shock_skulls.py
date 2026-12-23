"""Paint skulls for the chargen head species."""

import math

from ..characters import _humanoid_bone_art as bones


# Each profile gives the upper muzzle ridge, upper jaw tip, and tooth row.
MUZZLES = {
    "dog": ((6, -8), (19, -4), (22, 4), (15, 9), (5, 6)),
    "cat": ((6, -7), (12, -3), (14, 3), (10, 8), (4, 7)),
    "horse": ((5, -8), (14, 0), (23, 9), (19, 15), (9, 10)),
    "sea_lion": ((7, -7), (16, -3), (19, 3), (14, 9), (4, 7)),
    "rabbit": ((6, -7), (13, -4), (16, 2), (11, 7), (4, 7)),
    "bear": ((8, -8), (17, -5), (20, 2), (17, 9), (5, 8)),
    "ram": ((6, -7), (13, 0), (17, 7), (11, 12), (3, 8)),
    "alligator": ((4, -5), (24, -5), (26, 0), (22, 5), (2, 7)),
    "kangaroo": ((5, -8), (13, -4), (21, 2), (16, 7), (4, 7)),
}

BEAKS = {
    "bird": ((6, -6), (19, -3), (24, 1), (23, 7), (18, 2), (7, 3)),
    "pigeon": ((7, -5), (13, -4), (22, 2), (11, 4), (6, 3)),
    "finch": ((6, -6), (15, -4), (22, 1), (12, 7), (6, 4)),
    "owl": ((7, -6), (18, -4), (22, 1), (20, 8), (15, 4), (7, 3)),
    "goose": ((6, -8), (13, -5), (24, -1), (25, 3), (15, 5), (6, 4)),
}


class _Pen:
    """Draws in skull coordinates: the neck joint sits below ``center``."""

    def __init__(self, canvas, center):
        self.canvas, self.center = canvas, center

    def at(self, point):
        return (self.center[0] + point[0], self.center[1] + point[1])

    def poly(self, points, color, edge=None, width=1.0):
        self.canvas.poly([self.at(point) for point in points], color, edge, width)

    def line(self, points, color, width):
        self.canvas.line([self.at(point) for point in points], color, width)

    def disk(self, x, y, r, color):
        self.canvas.disk(self.at((x, y)), r, color, None)


def _human(pen, species, p):
    """The human skull ``_humanoid_bone_art`` draws for every biped."""
    bones.skull(pen.canvas, pen.center, palette=p)


def _nautilus(pen, species, p):
    """No skull: the coiled shell, its hard part, with the beak in the aperture."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    ring = [(-4 + 14 * math.cos(a / 16 * math.tau), -4 + 13 * math.sin(a / 16 * math.tau)) for a in range(16)]
    poly(ring, p.bone, p.ink, 1.3)
    whorl = [(-4 + r * math.cos(a), -4 + r * math.sin(a)) for r, a in
             ((10.5, 0.4), (9.0, 1.4), (7.0, 2.4), (5.0, 3.4), (3.4, 4.4), (2.2, 5.4))]
    line(whorl, p.shade, 1.6)
    disk(-4, -4, 2.0, p.cavity)
    poly([(9, -1), (16, 1), (18, 4), (14, 7), (9, 5)], p.bone, p.ink, 1.0)
    line([(-12, -12), (-6, -15), (1, -14)], p.light, 1.4)


def _cephalopod(pen, species, p):
    """No skull: the cartilage capsule round the eyes, and the two-part beak."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    capsule = [(-6 + 11 * math.cos(a / 16 * math.tau), -4 + 9 * math.sin(a / 16 * math.tau)) for a in range(16)]
    poly(capsule, p.bone, p.ink, 1.3)
    poly([(-17, -3), (-13, 3), (-5, 5), (-9, 0), (-13, -6)], p.shade)
    disk(-3, -5, 3.6, p.cavity)
    poly([(4, -3), (12, -6), (19, -2), (20, 4), (15, 1), (7, 3)], p.bone, p.ink, 1.0)
    poly([(5, 4), (14, 3), (18, 8), (13, 12), (6, 10)], p.shade, p.ink, 1.0)
    line([(-13, -9), (-7, -12), (0, -11)], p.light, 1.4)


def _elephant(pen, species, p):
    """A domed cranium, the nasal opening high up, and tusks."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    poly([(-14, -4), (-15, -14), (-10, -21), (-1, -23), (8, -20), (13, -13),
          (14, -5), (12, 2), (6, 6), (-4, 8), (-12, 5)], p.bone, p.ink, 1.3)
    poly([(-14, -4), (-12, 5), (-4, 8), (-6, 0), (-10, -6)], p.shade)
    poly([(5, -15), (11, -13), (11, -7), (6, -6)], p.cavity)
    disk(0, -5, 3.0, p.cavity)
    poly([(-10, 6), (-8, 13), (0, 15), (7, 12), (6, 7), (-4, 9)], p.shade, p.ink, 1.1)
    poly([(6, -3), (13, -4), (15, 4), (9, 7)], p.bone, p.ink, 1.1)
    tusk = [(11, 3), (15, 9), (19, 12), (24, 13)]
    line(tusk, p.ink, 4.6)
    line(tusk, p.bone, 3.0)
    line(tusk[1:], p.light, 1.0)
    line([(-9, -18), (-2, -21), (5, -19)], p.light, 1.4)


def _tortoise(pen, species, p):
    """A low toothless skull with a hooked horny beak."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    poly([(-18, -2), (-16, -8), (-9, -12), (1, -13), (9, -11), (15, -7),
          (18, -2), (19, 3), (15, 6), (5, 6), (-6, 5), (-14, 4)], p.bone, p.ink, 1.3)
    poly([(-18, -2), (-14, 4), (-6, 5), (-9, 0), (-13, -4)], p.shade)
    disk(8, -4, 4.2, p.cavity)
    disk(16, -4, 1.3, p.cavity)
    poly([(-8, 5), (-4, 10), (8, 11), (17, 8), (16, 5), (5, 7)], p.shade, p.ink, 1.1)
    poly([(15, 0), (20, 1), (21, 6), (18, 10), (16, 5)], p.bone, p.ink, 1.0)
    line([(-10, -9), (-2, -11), (5, -10)], p.light, 1.4)


def _beaked(pen, species, p):
    """A round bird skull, its orbit, and the species' beak profile."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    poly([(-18, -7), (-14, -14), (-7, -17), (3, -16), (9, -11),
          (12, -5), (11, 1), (6, 8), (-2, 12), (-13, 9), (-17, 3)],
         p.bone, p.ink, 1.3)
    poly([(-16, -6), (-13, 2), (-4, 6), (4, 4), (-2, 12), (-13, 9)],
         p.shade)
    disk(1, -5, 6.4 if species == "owl" else 5.2, p.cavity)
    if species == "owl":
        disk(9, -7, 3.2, p.cavity)
    poly(BEAKS[species], p.bone, p.ink, 1.0)
    line([(-10, -12), (-4, -14), (3, -13)], p.light, 1.4)


def _muzzled(pen, species, p):
    """A mammal or reptile skull built on the species' muzzle profile."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    if species == "ram":
        horn = [(-12, -2), (-20, -5), (-23, -13), (-21, -20),
                (-14, -23), (-8, -21), (-5, -16), (-7, -10), (-12, -8)]
        line(horn, p.ink, 6.1)
        line(horn, p.shade, 4.5)
        line(horn[:7], p.bone, 2.0)
    jaw = MUZZLES[species]
    tip_x, tip_y = jaw[2]
    chin = jaw[3][1] + 5
    poly([(-12, 1), (-10, 9), (-3, chin), (tip_x - 2, chin),
          (tip_x, tip_y + 4), (tip_x - 4, tip_y + 3), (-4, chin - 4),
          (-7, 6), (-7, 0)], p.shade, p.ink, 1.1)

    crown = {
        "cat": [(-15, -5), (-13, -12), (-7, -16), (2, -15), (7, -11)],
        "rabbit": [(-15, -4), (-13, -11), (-8, -15), (0, -14), (7, -10)],
        "bear": [(-17, -5), (-15, -12), (-9, -17), (1, -17), (9, -12)],
        "alligator": [(-16, -3), (-15, -8), (-9, -11), (-2, -10), (2, -12), (6, -9)],
        "kangaroo": [(-15, -5), (-12, -11), (-7, -14), (0, -13), (6, -10)],
    }.get(species, [(-16, -5), (-13, -11), (-8, -15), (0, -15), (6, -11)])
    poly([*crown, *jaw, (0, 10), (-7, 10), (-13, 5)], p.bone, p.ink, 1.3)
    poly([crown[0], (-10, -1), (-5, 5), (-7, 10), (-13, 5)], p.shade)
    poly([(-7, -7), (-1, -9), (4, -6), (2, -1), (-3, 2), (-7, -1)], p.cavity)
    poly([(-12, 0), (-8, 2), (-6, 6), (-11, 5)], p.cavity)
    poly([(tip_x - 6, tip_y - 4), (tip_x - 2, tip_y - 4),
          (tip_x - 1, tip_y - 1), (tip_x - 4, tip_y)], p.cavity)
    line([(-10, crown[1][1] + 1), (-4, crown[2][1] + 2), (2, crown[2][1] + 3)], p.light, 1.15)
    line([(-6, 2), (-2, 3), (3, 0)], p.light, 1.2)

    if species in ("rabbit", "kangaroo"):
        poly([(tip_x - 3, tip_y + 1), (tip_x, tip_y + 1),
              (tip_x - 1, tip_y + 8), (tip_x - 4, tip_y + 7)], p.light, p.ink, 0.85)
    else:
        count = 7 if species == "alligator" else 4
        for index in range(count):
            t = (index + 1) / (count + 1)
            x = 4 + (tip_x - 4) * t
            y = 6 + (tip_y - 4) * t
            length = 3.6 if species != "horse" and index == count - 1 else 2.2
            poly([(x - 1, y), (x + 1, y), (x, y + length)], p.light, p.ink, 0.72)


def _walrus(pen, species, p):
    """A deep, blunt skull with two long tusks from the upper jaw."""
    poly, line, disk = pen.poly, pen.line, pen.disk
    poly([(-12, 2), (-9, 10), (0, 13), (11, 12), (12, 8), (0, 8), (-6, 3)], p.shade, p.ink, 1.1)
    poly([(-16, -4), (-15, -12), (-9, -17), (1, -17), (8, -12), (14, -9), (19, -4),
          (19, 4), (13, 8), (3, 8), (-7, 9), (-14, 4)], p.bone, p.ink, 1.3)
    poly([(-16, -4), (-11, -1), (-6, 5), (-7, 9), (-14, 4)], p.shade)
    disk(1, -7, 4.6, p.cavity)
    poly([(13, -7), (17, -4), (16, -1), (12, -3)], p.cavity)
    for x in (9, 15):
        tusk = [(x, 4), (x + 1, 11), (x, 18), (x - 2, 23)]
        line(tusk, p.ink, 4.6)
        line(tusk, p.bone, 3.0)
        line(tusk[1:], p.light, 1.0)
    line([(-10, -13), (-4, -15), (2, -14)], p.light, 1.4)


#: The skull each chargen head species flashes. ⛔ A species registered in
#: ``chargen`` needs a row here: ``shock_bones`` publishes one skull cell per
#: species and the game refuses a sheet missing one
#: (``tests/test_shock_skulls.py`` checks every registered species).
SKULLS = {
    "human": _human,
    "nautilus": _nautilus,
    "cephalopod": _cephalopod,
    "elephant": _elephant,
    "tortoise": _tortoise,
    "walrus": _walrus,
    **{species: _beaked for species in BEAKS},
    **{species: _muzzled for species in MUZZLES},
}


def paint(canvas, species, center, palette=bones.FLASH):
    """Paint one skull with its neck joint below the center."""
    if species not in SKULLS:
        raise KeyError(f"no shock skull for chargen species {species!r}: draw one in {__name__}.SKULLS")
    SKULLS[species](_Pen(canvas, center), species, palette)
