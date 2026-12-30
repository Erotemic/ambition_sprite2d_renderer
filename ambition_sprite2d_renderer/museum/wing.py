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


def glass_bay(w, h, radius, center, count):
    """Draw the glass at twice the map scale. Keep the middle clear for the exhibits."""
    im, d = sky(w, h, (15, 23, 43), (59, 34, 58))
    x, y = w // 2, center
    r = radius
    for inset, color, stroke in [(0, INK, 35), (5, BRASS, 18), (9, LIGHT, 4), (18, GOLD, 4)]:
        a = r - inset
        d.arc((x-a, y-a, x+a, y+a), 180, 360, color, stroke)
        for u in (x-a, x+a):
            d.line((u, y, u, h), color, stroke)
    a = r - 26
    d.rectangle((x-a, y, x+a, h), "#10263c")
    for k in range(count):
        angle = 360 / count
        d.pieslice((x-a, y-a, x+a, y+a), k*angle, (k+1)*angle,
                   ("#175569", "#236c79", "#184961", "#266575")[k % 4], INK, 4)
    for size in (.19, .48, .76, .95):
        disc(d, x, y, size*a, None, "#cf9058", 3)
    for k in range(count):
        t = tau * (k + .5) / count
        def at(f, offset=0):
            return (x + a*f*cos(t + offset), y + a*f*sin(t + offset))
        d.polygon([at(.51), at(.77, -2.45/count), at(.94), at(.77, 2.45/count)],
                  "#519996" if k % 2 else "#74b4a6", INK, 4)
        disc(d, *at(.76), 8, LIGHT, BRASS, 2)
        d.line([at(.22), at(.43)], "#72aba4", 4)
    disc(d, x, y, a*.19, "#562442", GOLD, 5)
    star(d, x, y, a*.16, LIGHT)
    for side in (-1, 1):
        u = x + side * (r+32)
        for dx, ink, width in [(0, INK, 24), (0, BRASS, 14), (-4, GOLD, 3)]:
            d.line((u+dx, 0, u+dx, h), ink, width)
        for v in range(38, h, 96):
            d.polygon([(u, v-22), (u+12, v), (u, v+22), (u-12, v)], GOLD, INK, 3)
    d.rectangle((0, h-114, w, h), "#24192d")
    for u in range(0, w, 96):
        d.rounded_rectangle((u+4, h-100, u+92, h-14), 12, "#402435", BRASS, 4)
        star(d, u+48, h-57, 18, GOLD)
    for v in (h-114, h-106, h-8):
        d.line((0, v, w, v), GOLD, 4)
    return im


def gallery_wall():
    """Keep the picture field dark. Put the metal trim above and below it."""
    im, d = sky(640, 944, (32, 76, 86), (19, 25, 48))
    for x in range(0, 640, 80):
        for y in range(88, 812, 96):
            for u, v in [(x, y), (x+40, y+48)]:
                d.polygon([(u, v-14), (u+6, v), (u, v+14), (u-6, v)], outline="#285060", width=2)
                disc(d, u, v, 2, "#386171")
    d.rectangle((0, 832, 640, 944), "#1f1326")
    for x in range(0, 640, 160):
        d.rectangle((x+6, 846, x+154, 924), "#502939", "#996042", 3)
        d.rectangle((x+14, 854, x+146, 916), "#392037", "#25172b", 4)
        for u in (x+24, x+136):
            disc(d, u, 885, 4, GOLD)
        d.polygon([(x+48,885), (x+80,861), (x+112,885), (x+80,909)], INK, BRASS, 3)
        star(d, x+80, 885, 15, GOLD)
    for y in (46, 830, 932):
        for dy, c, width in [(0, INK, 22), (0, BRASS, 14), (-4, LIGHT, 4), (3, GOLD, 3)]:
            d.line((0, y+dy, 640, y+dy), c, width)
    return im


def vestibule():
    # Include the 24 unit overlap at the top and at both ends of the hall.
    im = Image.new("RGBA", (3552, 944))
    for x in range(0, im.width, 640):
        im.paste(gallery_wall(), (x, 0))
    for x in (0, 2968):
        im.paste(glass_bay(584, 944, 238, 432, 16), (x, 0))
    d = ImageDraw.Draw(im)
    for x in (948, 2604):
        d.polygon([(x-238, 202), (x+238, 202), (x+238, 568), (x, 674), (x-238, 568)],
                  "#401c36", GOLD, 6)
        for y in (204, 218):
            d.line((x-252, y, x+252, y), GOLD, 6)
        star(d, x, 608, 34, LIGHT)
    # A sunburst surrounds the featured picture. Leave a recess for the door.
    x, y = im.width // 2, 404
    for r, color in [(364, INK), (357, GOLD), (353, "#18283f"), (335, "#33576a"), (330, "#1a384b")]:
        disc(d, x, y, r, color)
    for k in range(64):
        t = tau*k/64
        def point(r, angle=t):
            return (x+r*cos(angle), y+r*sin(angle))
        d.polygon([point(168), point(329, t-.026), point(329, t+.026)], "#295265")
        disc(d, *point(344), 4, GOLD)
    for side in (-1, 1):
        star(d, x+side*277, y, 32, GOLD)
        star(d, x+side*277, y, 16, LIGHT)
    for r, ink in [(106, INK), (100, BRASS), (94, GOLD), (90, "#211930"), (76, "#593048")]:
        d.rounded_rectangle((x-r, 801-r, x+r, 1080), r, ink)
    return im


def pillar():
    im = Image.new("RGBA", (288, 1568))
    d = ImageDraw.Draw(im)
    d.rectangle((60, 88, 228, 1450), "#dfb780", INK, 9)
    for x in range(76, 216, 28):
        d.rounded_rectangle((x, 156, x+24, 1394), 12, "#ffebbb")
        d.rounded_rectangle((x+7, 174, x+21, 1386), 7, "#b88867")
        d.rounded_rectangle((x+12, 178, x+21, 1380), 5, "#dbb78e")
    for top, direction in [(0, 1), (1567, -1)]:
        for offset, half, height, color in [(0,142,44,"#ffedbe"), (40,124,64,"#cc956b"),
                                             (98,105,28,LIGHT), (122,94,30,GOLD)]:
            a = top + direction*offset
            b = a + direction*height
            d.rectangle((144-half, min(a,b), 144+half, max(a,b)), color, INK, 7)
            d.line((150-half, min(a,b)+9, 138+half, min(a,b)+9), "#fff4da", 5)
        for x in range(54, 264, 45):
            y = top + direction*72
            disc(d, x, y, 17, INK)
            star(d, x, y, 15, LIGHT)
    return im


def register():
    im = Image.new("RGBA", (256, 352))
    d = ImageDraw.Draw(im)
    for side in (-1, 1):
        def points(coords):
            return [(128+side*x, y) for x, y in coords]
        d.polygon(points([(0,116), (88,120), (36,168), (28,270), (88,334), (0,334)]),
                  "#733649", INK, 8)
        d.line(points([(46,138), (19,160), (15,272), (56,318)]), GOLD, 6)
    for y, half in [(116, 122), (158, 44), (268, 42), (330, 94)]:
        d.rectangle((128-half,y,128+half,y+21), BRASS, INK, 5)
        d.line((132-half,y+6,124+half,y+6), LIGHT, 4)
    star(d, 128, 218, 20, GOLD)
    for side in (-1, 1):
        d.polygon([(128,118), (128+side*122,88), (128+side*106,22), (128,44)],
                  GOLD, INK, 6)
        for y in (49, 38, 27):
            page = [(0,y), (26,y-16), (54,y-20), (98,y-16), (110,y+40),
                    (66,y+36), (36,y+40), (0,y+60)]
            d.polygon([(128+side*x,v) for x,v in page], "#fff0c2", "#9c654a", 4)
        for y in (30, 42, 54):
            d.line([(128+side*x,y+v) for x,v in [(18,16), (42,5), (78,4)]], "#b58a65", 3)
    d.polygon([(152,76), (168,69), (182,147), (172,140), (164,153)], "#d74158", INK, 3)
    return im


def tablet():
    im, d = sky(960, 200, (44, 46, 65), (16, 17, 36))
    for inset, color, width in [(0, INK, 12), (9, GOLD, 6), (20, BRASS, 4)]:
        d.rectangle((inset, inset, 959-inset, 199-inset), outline=color, width=width)
    for x in (38, 922):
        disc(d, x, 100, 10, GOLD, INK, 3)
        disc(d, x-2, 98, 3, LIGHT)
    return im


def balcony():
    im = glass_bay(640, 640, 258, 334, 20)
    d = ImageDraw.Draw(im)
    for x in range(0, 640, 64):
        d.line((x, 488, x, 636), INK, 12)
        d.line((x, 488, x, 636), GOLD, 3)
        disc(d, x+32, 531, 29, None, BRASS, 6)
        disc(d, x+32, 531, 22, None, GOLD, 3)
    for y, c, n in [(487, INK, 18), (483, GOLD, 6), (490, BRASS, 5)]:
        d.line((0, y, 640, y), c, n)
    return im


def shelf():
    im, d = sky(256, 40, (107, 50, 46), (34, 19, 40))
    d.rectangle((0, 0, 255, 39), outline=INK, width=4)
    for y, width, ink in [(3, 6, LIGHT), (9, 5, GOLD), (31, 3, BRASS)]:
        d.line((0, y, 256, y), ink, width)
    for x in (14, 128, 242):
        disc(d, x, 22, 6, GOLD, INK, 2)
    return im


def inlay():
    im, d = sky(768, 256, (86, 47, 51), (24, 14, 34))
    for x in range(0, 768, 192):
        d.polygon(((x, 112), (x+96, 48), (x+192, 112), (x+96, 176)), INK, BRASS, 7)
        star(d, x+96, 112, 38, GOLD)
        star(d, x+96, 112, 19, LIGHT)
    for y in (0, 192):
        for offset, c, width in [(0, INK, 10), (8, LIGHT, 8), (18, GOLD, 12), (28, BRASS, 8)]:
            d.line((0, y+offset, 768, y+offset), c, width)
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
    "museum_vestibule": still("Entrance rotunda", (3552, 944), vestibule),
    "museum_wall": still("Gallery wall", (640, 944), gallery_wall),
    "museum_pillar": still("Fluted pillar", (288, 1568), pillar),
    "museum_tablet": still("Enamel plaque", (960, 200), tablet),
    "museum_register": still("Visitors book", (256, 352), register),
    "museum_balcony": still("Gallery rail", (640, 640), balcony),
    "museum_shelf": still("Brass tread", (256, 40), shelf),
    "museum_inlay": still("Marquetry", (768, 256), inlay),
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
