"""Paint the west wing and its mechanical exhibits in room coordinates."""

from math import cos, sin, tau
from random import Random

from PIL import Image, ImageDraw

from ..registry import CharacterJob
from ..targets.characters.robot_side import SideRobotGenerator
from .goblin import SideGoblinGenerator
from .zeta import AISlopZetaGenerator

INK = "#150f26"
GOLD = "#e8ac55"
LIGHT = "#ffe5a0"
BRASS = "#885037"
JADE = "#6effda"


def sky(width, height, top, bottom):
    image = Image.new("RGBA", (width, height))
    d = ImageDraw.Draw(image)
    for y in range(height):
        color = tuple(round(a + (b - a) * y / height) for a, b in zip(top, bottom))
        d.line((0, y, width, y), color)
    return image, d


def disc(d, x, y, r, color, edge=None, width=1):
    d.ellipse((x - r, y - r, x + r, y + r), color, edge, width)


def star(d, x, y, r, color):
    d.polygon(
        [
            (x, y - r),
            (x + r / 5, y - r / 5),
            (x + r * 0.7, y),
            (x + r / 5, y + r / 5),
            (x, y + r),
            (x - r / 5, y + r / 5),
            (x - r * 0.7, y),
            (x - r / 5, y - r / 5),
        ],
        color,
    )


def stars(d, w, h):
    rng = Random(19)
    for i in range(w * h // 1200):
        x, y = rng.randrange(w), rng.randrange(h)
        if i % 9:
            disc(
                d,
                x,
                y,
                rng.choice((1, 1, 2)),
                rng.choice(("#51829c", "#bdcedc", "#8090aa")),
            )
        else:
            star(d, x, y, rng.randrange(4, 10), LIGHT)


def rail(d, x, y, w):
    for offset, color in enumerate((INK, LIGHT, GOLD, GOLD, BRASS, INK, INK, GOLD)):
        d.line((x, y + offset, x + w, y + offset), color)


def wheel(d, x, y, r, angle=0):
    disc(d, x, y, r, "#2c2338", GOLD, 4)
    disc(d, x, y, r - 7, None, BRASS, 3)
    for k in range(6):
        t = tau * k / 6 + angle
        disc(d, x + cos(t) * r * 0.58, y + sin(t) * r * 0.58, r * 0.20, INK, BRASS, 2)
    disc(d, x, y, r * 0.19, GOLD, BRASS, 3)
    disc(d, x, y, r * 0.07, INK)


def goblin(i):
    target = SideGoblinGenerator()
    return target.render_animation_frame(
        target.sample_spec(11, held_item="sword"),
        "walk",
        i,
        8,
        (128, 128),
        supersample=6,
    )


def light_table():
    im, d = sky(1536, 576, (16, 27, 48), (37, 96, 101))
    for x in range(0, 1536, 24):
        d.line((x, 0, x, 576), "#275061")
    for y in range(0, 576, 24):
        d.line((0, y, 1536, y), "#275061")
    for x in (108, 1428):
        wheel(d, x, 104, 58)
        d.line((x - 56, 106, x - 56, 322), GOLD, 4)
    d.rounded_rectangle((32, 164, 1504, 386), 18, INK, BRASS, 6)
    for x in range(54, 1488, 24):
        for y in (179, 358):
            d.rounded_rectangle((x, y, x + 13, y + 12), 2, "#d7ab6d")
    for i in range(8):
        x = 68 + 176 * i
        d.rounded_rectangle((x, 202, x + 166, 347), 7, "#ffe9b9", GOLD, 4)
        for y in (231, 265, 329):
            d.line((x + 5, y, x + 161, y), "#ccac85")
        d.line((x + 82, 207, x + 82, 341), "#ccac85")
        im.alpha_composite(goblin(i), (x + 8, 209))
        for j in range(8):
            disc(d, x + 14 + 8 * j, 216, 3, "#ab3944" if i == j else "#cfb692")
    for x in (320, 1216):
        for y in (44, 475):
            star(d, x, y, 28, GOLD)
        for k in range(-3, 4):
            d.line((x + k * 20, 502, x + k * 20, 530 - abs(k) * 5), GOLD, 4)
    rail(d, 0, 550, 1536)
    return im


def theatre():
    im, d = sky(1280, 576, (29, 17, 56), (245, 124, 106))
    stars(d, 1280, 476)
    rng = Random(13)
    for r, color in [
        (152, "#a56082"),
        (144, "#e99078"),
        (136, "#ffd58b"),
        (126, "#ffe9af"),
    ]:
        disc(d, 759, 282, r, color)
    for k in range(16):
        x, y = rng.randint(200, 1050), rng.randint(204, 404)
        d.rounded_rectangle((x, y, x + rng.randint(65, 190), y + 6), 3, "#ef9b87")
    for row, color in enumerate(("#864966", "#542849", "#231b38")):
        for x in range(0, 1280, 40):
            y = rng.randrange(320, 402) + row * 42
            d.rectangle((x, y, x + 42, 510), color)
            d.polygon(
                ((x - 4, y), (x + 20, y - rng.randrange(10, 65)), (x + 46, y)), color
            )
            for j in range(3):
                for h in range(y + 10, 481, 20):
                    if rng.random() < 0.3:
                        d.rectangle(
                            (x + j * 11 + 6, h, x + j * 11 + 9, h + 8), "#ffa85c"
                        )
    # Fold the velvet back from the stage on both sides.
    for side in (1, -1):
        edge = 0 if side == 1 else 1280
        for i in range(23):
            pts = [
                (edge + side * (22 - i) * (7 + 6 * ((y - 345) / 340) ** 2), y)
                for y in range(0, 577, 8)
            ]
            d.polygon(
                [(edge, 0), *pts, (edge, 576)],
                ("#400e2e", "#831335", "#bf2443", "#ea4451", "#991635")[i % 5],
            )
        for y in (333, 340, 347):
            d.line((edge, y + 22, edge + side * 160, y), GOLD, 5)
        x = edge + side * 155
        d.line((x, 335, x, 406), LIGHT, 4)
        d.polygon(((x, 384), (x - 12, 419), (x + 12, 419)), GOLD)
        disc(d, x, 380, 9, LIGHT)
    for x in range(0, 1281, 320):
        for i, color in enumerate((GOLD, "#570e32", "#a21939", "#d23042", "#750e32")):
            d.ellipse((x - 200, -168, x + 200, 130 - i * 13), color)
        star(d, x, 105, 22, LIGHT)
    d.rectangle((0, 493, 1280, 576), "#39162a")
    for y in (491, 532, 561):
        rail(d, 0, y, 1280)
    for x in range(36, 1280, 48):
        disc(d, x, 512, 10, BRASS)
        disc(d, x, 510, 7, LIGHT)
    return im


def observatory():
    im, d = sky(1536, 960, (10, 13, 43), (14, 75, 91))
    stars(d, 1536, 960)
    x, y = 768, 510
    for r in (310, 324, 415, 435, 444, 636, 646):
        disc(d, x, y, r, None, "#a2754c" if r in (324, 435, 646) else "#4e666d", 3)
    for k in range(120):
        t = tau * k / 120
        dx, dy = cos(t), sin(t)
        r = 388 if k % 5 == 0 else 404
        d.line((x + dx * r, y + dy * r, x + dx * 414, y + dy * 414), GOLD, 3)
        if k % 10 == 0:
            star(d, x + dx * 376, y + dy * 376, 17, LIGHT)
    for k in range(3):
        t = k * tau / 6
        points = []
        for j in range(241):
            a, b = 548 * cos(j * tau / 240), 145 * sin(j * tau / 240)
            points.append((x + a * cos(t) - b * sin(t), y + a * sin(t) + b * cos(t)))
        d.line(points, "#a87552", 3)
    for px, py, r, base, lit in [
        (258, 480, 62, "#704272", "#d68492"),
        (1253, 456, 89, "#245b85", "#61c9c5"),
        (370, 195, 31, "#99513e", "#ffc463"),
        (1123, 770, 34, "#704272", "#e590ad"),
    ]:
        disc(d, px, py, r, base, INK, 4)
        disc(d, px - r * 0.16, py - r * 0.16, r * 0.8, lit)
        d.arc(
            (px - r * 1.6, py - r * 0.25, px + r * 1.6, py + r * 0.25),
            -15,
            195,
            LIGHT,
            5,
        )
    for r in range(140, 64, -5):
        disc(d, x, y, r, (148 + (140 - r), 69 + (140 - r), 48))
    for k in range(24):
        t = k * tau / 24
        d.line(
            (x + cos(t) * 128, y + sin(t) * 128, x + cos(t) * 156, y + sin(t) * 156),
            LIGHT,
            3,
        )
    disc(d, x, y, 89, "#ffa847", GOLD, 8)
    disc(d, x, y, 73, "#ffe798", LIGHT, 6)
    for px in (56, 1480):
        d.line((px, 0, px, 960), BRASS, 10)
        for py in range(80, 920, 154):
            wheel(d, px, py, 37)
    rail(d, 0, 932, 1536)
    return im


def vestibule():
    """Make the centre of each rose window coincide with a chandelier."""
    im, d = sky(1728, 576, (19, 14, 43), (42, 99, 108))
    for x in (70, 1658, 450, 1278, 864):
        r = 248 if x == 864 else 155
        y = r + 53
        d.rectangle((x - r, y, x + r, 576), INK)
        disc(d, x, y, r, INK)
        for k in range(32):
            d.pieslice(
                (x - r + 12, y - r + 12, x + r - 12, y + r - 12),
                k * 11.25,
                (k + 1) * 11.25,
                ("#195164", "#31818a", "#338f93", "#145068")[k % 4],
                INK,
                3,
            )
        for radius in (r - 6, r - 17, r * 0.76, r * 0.64, r * 0.32):
            disc(d, x, y, radius, None, GOLD, 2)
        for k in range(16):
            t = tau * k / 16
            px, py = x + r * 0.7 * cos(t), y + r * 0.7 * sin(t)
            disc(d, px, py, 8, "#a44050", INK, 2)
            star(d, px, py, 7, LIGHT)
        disc(d, x, y, r * 0.26, "#7c314a", GOLD, 4)
        star(d, x, y, r * 0.24, LIGHT)
        for side in (-1, 1):
            for j in (6, 17):
                u = x + side * (r - j)
                d.line((u, y, u, 576), GOLD, 2)
    for x in (450, 1278):
        d.polygon(
            [(x - 121, 268), (x + 121, 268), (x + 121, 419), (x, 470), (x - 121, 419)],
            "#461c3b",
            GOLD,
            4,
        )
        rail(d, x - 134, 260, 268)
        star(d, x, 431, 23, LIGHT)
    d.rectangle((0, 506, 1728, 576), "#24192d")
    for x in range(0, 1728, 72):
        d.rounded_rectangle((x + 2, 515, x + 70, 566), 6, "#39243b", BRASS, 3)
        star(d, x + 36, 541, 13, GOLD)
    for y in (33, 502, 568):
        rail(d, 0, y, 1728)
    for side in (-1, 1):
        for x in (660, 1068):
            for i in range(9):
                y = 176 + i * 26
                u = x + side * 8
                d.polygon(
                    (
                        (x, y),
                        (u + side * 9, y - 13),
                        (u + side * 13, y - 28),
                        (u, y - 20),
                    ),
                    GOLD,
                )
    return im


def inlay():
    im, d = sky(192, 64, (86, 47, 51), (24, 14, 34))
    rail(d, 0, 0, 192)
    for x in range(0, 192, 48):
        d.polygon(((x, 28), (x + 24, 12), (x + 48, 28), (x + 24, 44)), INK, BRASS, 2)
        star(d, x + 24, 28, 10, GOLD)
    for y in (48, 51):
        d.line((0, y, 192, y), BRASS, 2)
    return im


def plinth():
    im = Image.new("RGBA", (160, 48))
    d = ImageDraw.Draw(im)
    d.polygon(((3, 4), (157, 4), (125, 30), (80, 47), (35, 30)), INK, GOLD, 3)
    for x in (34, 52, 108, 126):
        disc(d, x, 18, 4, JADE)
    star(d, 80, 25, 15, GOLD)
    rail(d, 0, 0, 160)
    return im


def cabinet():
    im = Image.new("RGBA", (208, 200))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((9, 12, 199, 198), 46, "#18172f", GOLD, 6)
    d.rounded_rectangle((17, 21, 191, 187), 40, "#234058", BRASS, 4)
    for x in (25, 174):
        d.rounded_rectangle((x, 62, x + 8, 155), 4, "#557285")
    for y in (161, 190):
        rail(d, 0, y, 208)
    star(d, 104, 18, 18, JADE)
    return im


def scout(archetype):
    def draw(_row, i, n):
        bot = SideRobotGenerator()
        spec = bot.build_spec(CharacterJob(target="robot", seed=7, archetype=archetype))
        return bot.render_animation_frame(spec, "idle", i, n)

    return draw


def phantom(_row, i, n):
    target = AISlopZetaGenerator()
    frame = target.render_animation_frame(
        target.sample_spec(19), "rest", i, n, supersample=3
    )
    return frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def projection(title, ms, frame):
    # Keep the square pixels of the film when the quality profile reduces the sheet.
    size = (512, 512)

    def draw(row, i, n):
        return frame(row, i, n).resize(size, Image.Resampling.NEAREST)

    return title, 8, ms, size, draw


def projector(_row, i, n):
    im = Image.new("RGBA", (160, 160))
    d = ImageDraw.Draw(im)
    for x in (26, 120):
        d.line((80, 87, x, 158), INK, 10)
        d.line((80, 87, x, 158), GOLD, 4)
    d.rounded_rectangle((30, 48, 124, 110), 8, INK, GOLD, 4)
    d.polygon(((119, 68), (151, 56), (151, 102), (119, 89)), BRASS, GOLD, 4)
    d.rectangle((150, 57, 155, 101), LIGHT)
    for x in (40, 111):
        wheel(d, x, 37, 35, tau * i / (6 * n))
    star(d, 76, 84, 17, JADE)
    return im


def still(title, size, paint):
    return title, 1, 1000, size, lambda *_: paint()


EXHIBITS = {
    "museum_vestibule": still("Rose windows", (1728, 576), vestibule),
    "museum_inlay": still("Marquetry", (192, 64), inlay),
    "museum_light_table": still("Eight Steps", (1536, 576), light_table),
    "museum_proscenium": still("The Matinee", (1280, 576), theatre),
    "museum_orrery": still("The Missing Model", (1536, 960), observatory),
    "museum_plinth": still("Brass step", (160, 48), plinth),
    "museum_case": still("Display case", (208, 200), cabinet),
    "museum_goblin": projection("First walk", 95, lambda _, i, n: goblin(i)),
    "museum_zeta": projection("AI Slop Zeta", 120, phantom),
    "museum_projector": ("Projection lamp", 8, 95, (160, 160), projector),
    "museum_zero": ("Scout", 8, 120, (128, 128), scout("cute_scout")),
    "museum_two": ("Compact", 8, 120, (128, 128), scout("player_compact")),
}
