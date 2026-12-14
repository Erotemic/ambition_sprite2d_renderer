"""Draw the Barrows' stonework, castings and keys."""
from math import cos, pi, sin

from ._district_props import Piece, targets
from ._town_kit import box
from .fantasy_country_props import arch_blocks, line, oval, polygon, stone_face
from ._town_kit import scale

STONE = (108, 99, 82)
DARK_STONE = (55, 53, 47)
LIME = (147, 134, 105)
BRONZE = (146, 103, 58)
GOLD = (211, 168, 86)
IRON = (64, 71, 69)
OXIDE = (80, 122, 118)
INLAY = (221, 195, 135)


def rect(c, x0, y0, x1, y1, colour):
    c.put(c.mask(box(x0, y0, x1, y1)), colour)


def ring(c, x, y, radius, thickness, colour):
    c.put(c.mask(lambda pen: pen.ring(x, y, radius, thickness)), colour)


def stone_arch(c, width, height, spring, thickness):
    arch_blocks(c, width / 2, spring, width / 2 - 5, spring - 6,
                thickness, height - 3, STONE, "barrow arch", count=13)


def arch(c, _):
    stone_arch(c, 160, 192, 78, 20)
    # A small bronze ward marks the keystone.
    polygon(c, [(80, 13), (88, 21), (80, 30), (72, 21)], DARK_STONE)
    line(c, [(80, 15), (86, 21), (80, 28), (74, 21), (80, 15)], 1.4, GOLD)
    line(c, [(80, 19), (80, 24)], 1.3, INLAY)


def sarcophagus(c, _):
    # The base, coffin and lid have separate molded edges.
    stone_face(c, [(9, 87), (162, 87), (169, 99), (164, 103), (8, 103), (4, 99)], DARK_STONE, "coffin base")
    stone_face(c, [(17, 65), (157, 65), (156, 94), (18, 94)], STONE, "coffin front", bevel=2)
    polygon(c, [(157, 65), (169, 57), (168, 86), (156, 94)], (70, 65, 54))
    rect(c, 23, 76, 152, 91, (73, 67, 54))
    for i, x in enumerate(range(31, 150, 18)):
        polygon(c, [(x, 78), (x+6, 83.5), (x, 89), (x-6, 83.5)], (143, 125, 88))
        line(c, [(x-4, 83.5), (x, 80), (x+4, 83.5)], .8, INLAY)
    polygon(c, [(6, 64), (24, 49), (151, 46), (170, 57), (164, 69), (17, 73)], DARK_STONE)
    top = [(9, 62), (29, 47), (150, 44), (166, 56), (151, 65), (24, 69)]
    stone_face(c, top, (146, 133, 105), "coffin lid", bevel=1.6)
    line(c, [(17, 71), (155, 68), (166, 62)], 1.6, LIME)
    # A low relief shows the buried king, with a crown and crossed hands.
    polygon(c, [(39, 56), (44, 50), (58, 49), (65, 54), (62, 62), (45, 64)], (178, 159, 116))
    oval(c, 51, 56, 6, 4.3, (193, 173, 126))
    polygon(c, [(39, 51), (40, 46), (44, 49), (47, 45), (50, 49), (54, 46), (57, 51)], (154, 126, 77))
    polygon(c, [(62, 53), (78, 49), (124, 48), (143, 55), (134, 62), (75, 65), (63, 61)], (166, 150, 111))
    line(c, [(70, 53), (88, 59), (94, 54)], 1.3, (112, 101, 76))
    line(c, [(71, 61), (87, 54), (95, 58)], 1.3, (207, 190, 140))
    for x in (103, 112, 121, 130):line(c, [(x, 51), (x+3, 59)], .8, (126, 115, 86))
    line(c, [(143, 46), (137, 51), (142, 57), (137, 63)], 1.05, DARK_STONE)
    line(c, [(31, 80), (33, 85), (28, 89)], .85, DARK_STONE)


def canopy(c, _):
    # Recessed wall and cloth behind the carved stone frame.
    niche = [(25, 272), (25, 146), (38, 103), (70, 66), (114, 35),
             (159, 25), (207, 35), (251, 66), (282, 103), (295, 146), (295, 272)]
    polygon(c, niche, (45, 42, 38))
    m = c.mask(lambda p:p.poly(niche))
    for y in range(53, 266, 21):
        c.put(c.mask(lambda p:p.line([(28,y),(291,y)],1.1))*m,(69,62,51))
        for x in range(42+(y%2)*16,292,32):
            c.put(c.mask(lambda p:p.line([(x,y),(x,y+21)],.75))*m,(65,59,49))
    # The cloth hangs from a transverse rail. Folds end at the weighted hem.
    for x in (78,242):
        rect(c,x-25,105,x+25,115,BRONZE)
        line(c,[(x-24,106),(x+24,106)],1.8,GOLD)
        pts=[(x-21,114),(x+21,114),(x+18,220),(x+7,229),(x-5,224),(x-19,228)]
        polygon(c,pts,(83,50,43))
        for dx,v in [(-16,1.35),(-8,.73),(0,1.15),(9,.7),(15,1.18)]:
            polygon(c,[(x+dx-3,115),(x+dx+3,115),(x+dx+2,224),(x+dx-4,225)],scale((83,50,43),v))
        line(c,[(x-18,221),(x-5,218),(x+7,223),(x+17,216)],2,BRONZE)
        ring(c,x,158,12,1.5,BRONZE);crown(c,x,158,16,GOLD)
        for dx in (-15,0,15):oval(c,x+dx,112,2,2,GOLD)
    stone_arch(c,320,280,147,31)
    # The central crest is fixed to the wall above the burial place.
    polygon(c,[(160,54),(184,65),(181,93),(160,111),(139,93),(136,65)],(71,63,48))
    polygon(c,[(160,59),(179,68),(177,90),(160,104),(143,90),(141,68)],BRONZE)
    polygon(c,[(160,64),(174,71),(172,88),(160,98),(148,88),(146,71)],(55,54,47))
    crown(c,160,81,22,GOLD)
    for x in (42,278):
        stone_face(c,[(x-12,257),(x+12,257),(x+15,276),(x-15,276)],STONE,("canopy plinth",x))
        line(c,[(x-10,262),(x+10,262)],1.2,LIME)


def crown(c, x, y, width, colour):
    r = width / 2
    polygon(c, [(x - r, y - 5), (x - r * 0.45, y), (x, y - 7), (x + r * 0.45, y),
                (x + r, y - 5), (x + r * 0.8, y + 5), (x - r * 0.8, y + 5)], colour)


def emblem(c, key, x, y, colour):
    if key == "crown":
        crown(c, x, y, 18, colour)
    elif key == "water":
        for dy in (-4, 2):
            line(c, [(x - 8, y + dy), (x - 4, y + dy - 2), (x, y + dy),
                     (x + 4, y + dy + 2), (x + 8, y + dy)], 1.5, colour)
    elif key == "weight":
        polygon(c, [(x - 3, y - 7), (x + 3, y - 7), (x + 7, y + 6), (x - 7, y + 6)], colour)
        oval(c, x, y - 3, 1.4, 1.4, DARK_STONE)
    else:
        ring(c, x - 4, y - 1, 3.4, 1.5, colour)
        line(c, [(x, y - 1), (x + 7, y - 1), (x + 7, y + 3)], 1.8, colour)


def _beveled_plate(c, x0, y0, x1, y1, metal, bevel=1.5):
    """Draw a rectangular plate with recessed edges."""
    from ._town_kit import mix

    light = mix(metal, INLAY, .36)
    dark = mix(metal, (27, 29, 28), .51)
    rect(c, x0, y0, x1, y1, dark)
    rect(c, x0 + bevel, y0 + bevel, x1 - bevel, y1 - bevel, metal)
    polygon(c, [(x0, y0), (x1, y0), (x1-bevel, y0+bevel),
                (x0+bevel, y0+bevel), (x0+bevel, y1-bevel),
                (x0, y1)], light)


def _rivet(c, x, y, radius=1.6, metal=BRONZE):
    oval(c, x, y, radius + .45, radius + .45, (31, 33, 31))
    oval(c, x, y, radius, radius, metal)
    oval(c, x-radius*.28, y-radius*.35, radius*.4, radius*.4, INLAY)


def _cast_wheel(c, x, y, r, metal, light, *, handle=False):
    """Draw an open wheel, with a rim, spokes and an axle hub."""
    dark = (34, 37, 35)
    for i in range(6):
        a = i * pi / 3 + pi / 6
        end = (x + (r-2)*cos(a), y + (r-2)*sin(a))
        line(c, [(x+1, y+1), (end[0]+1, end[1]+1)], r*.20, dark)
        line(c, [(x, y), end], r*.135, metal)
        line(c, [(x-.45, y-.45), (end[0]-.45, end[1]-.45)], .85, light)
    ring(c, x+1, y+1.2, r, max(3, r*.23), dark)
    ring(c, x, y, r, max(2.6, r*.19), metal)
    ring(c, x-.25, y-.35, r-.6, .85, light)
    oval(c, x, y, r*.27, r*.27, dark)
    oval(c, x, y, r*.22, r*.22, metal)
    _rivet(c, x, y, r*.115, light)
    if handle:
        a = -pi/4
        hx, hy = x + (r-2)*cos(a), y + (r-2)*sin(a)
        line(c, [(hx, hy), (hx+5, hy+5)], 4.4, dark)
        oval(c, hx+5, hy+5, 3.2, 3.2, metal)
        oval(c, hx+4.3, hy+4.2, 1.1, 1.1, light)


def _embossed_emblem(c, symbol, x, y):
    emblem(c, symbol, x+.7, y+.85, (27, 30, 28))
    emblem(c, symbol, x, y, INLAY)


def seal(symbol, metal):
    def draw(c, _):
        # The solid backing fills the lock wall from lintel to floor.
        _beveled_plate(c, 3, 0, 45, 112, (53, 58, 54), 2)
        rect(c, 7, 5, 41, 107, (30, 35, 34))
        for x in (8, 17, 28, 37):
            _beveled_plate(c, x, 5, x+3.5, 107, metal, .65)
        # The outer guides contain the sliding plate. The ribs have cast joints.
        for x in (3, 40):
            _beveled_plate(c, x, 0, x+5, 112, metal, .85)
        for y in (10, 94):
            _beveled_plate(c, 2, y, 46, y+9, metal)
            for x in (8, 24, 40):
                _rivet(c, x, y+4.5, 1.45, metal)
        # Raised centre casting, with a recessed symbol face.
        outer = [(24, 31), (43, 42), (43, 65), (24, 81), (5, 65), (5, 42)]
        polygon(c, outer, (33, 34, 31))
        polygon(c, [(24, 33), (41, 43), (41, 64), (24, 78),
                    (7, 64), (7, 43)], metal)
        line(c, [(7.5, 64), (7.5, 43), (24, 33.5), (40, 43)], 1.25, INLAY)
        oval(c, 24, 55, 14, 14, (36, 40, 36))
        ring(c, 24, 55, 14, 1.7, GOLD if symbol in ("ward", "crown") else metal)
        ring(c, 24, 55, 11.8, .7, (98, 94, 76))
        _embossed_emblem(c, symbol, 24, 55)
        if symbol in ("ward", "crown"):
            # The key enters the lock below the crest.
            oval(c, 24, 70.3, 3.4, 3.2, (28, 31, 29))
            polygon(c, [(23, 70), (25, 70), (26, 75), (22, 75)], (28, 31, 29))
        else:
            _rivet(c, 24, 73, 2, metal)
        # Wear is on the cast surfaces, not in the opening.
        for x, y in ((5, 27), (41, 25), (8, 88), (39, 83)):
            line(c, [(x, y), (x+2, y-1)], .75, (112, 126, 104))
    return draw


def wheel(c, x, y, r, colour):
    ring(c, x, y, r, 5, colour)
    for i in range(6):
        angle = i * pi / 3
        line(c, [(x, y), (x + r * cos(angle), y + r * sin(angle))], 2.4, colour)
    oval(c, x, y, 6, 6, DARK_STONE)
    oval(c, x - 1, y - 1, 3, 3, INLAY)


def _rope(c, points):
    line(c, points, 3.6, (42, 38, 30))
    line(c, points, 2.5, (148, 126, 83))
    line(c, [(x-.6, y-.35) for x, y in points], .7, (205, 180, 124))


def _weight(c, x, y):
    # The hook joins the stone's cast-in lifting eye.
    ring(c, x, y-4, 4, 2.2, BRONZE)
    pts = [(x-8, y), (x+8, y), (x+13, y+7), (x+15, y+31),
           (x+11, y+35), (x-13, y+35), (x-16, y+31), (x-13, y+7)]
    polygon(c, pts, DARK_STONE)
    polygon(c, [(x-8, y+1), (x+8, y+1), (x+11, y+7),
                (x-10, y+7)], LIME)
    polygon(c, [(x-11, y+8), (x+8, y+8), (x+10, y+30),
                (x-14, y+30)], STONE)
    polygon(c, [(x+8, y+8), (x+12, y+7), (x+14, y+31),
                (x+10, y+34)], (77, 71, 56))
    _beveled_plate(c, x-14, y+26, x+14, y+30, BRONZE, .8)
    for dx in (-10, 10):
        _rivet(c, x+dx, y+28, 1.1)
    _embossed_emblem(c, "weight", x, y+17)


def counterweights(c, _):
    # The stone gantry carries the pulley axle brackets and the crank stand.
    for x in (12, 153):
        _beveled_plate(c, x, 28, x+20, 211, STONE, 2.2)
        for y in range(58, 202, 36):
            line(c, [(x+2, y), (x+18, y)], 1.4, DARK_STONE)
            line(c, [(x+2, y+1.5), (x+18, y+1.5)], .75, LIME)
        _beveled_plate(c, x-4, 198, x+24, 215, (86, 79, 66), 2.5)
    _beveled_plate(c, 5, 24, 179, 42, STONE, 2.6)
    _beveled_plate(c, 17, 19, 169, 26, (135, 122, 97), 1.4)
    for x in (20, 165):
        _beveled_plate(c, x-5, 31, x+5, 52, IRON, 1.1)
        _rivet(c, x, 35, 2.1)
    _beveled_plate(c, 22, 207, 164, 215, (94, 86, 70), 1.6)
    # The rope passes through the two weight guides.
    cy, radius = 54, 11
    for x in (55, 131):
        _beveled_plate(c, x-6, 30, x+6, 59, IRON, 1.3)
        _rivet(c, x, 34, 2)
    points = [(44, 153), (44, cy)]
    points += [(55+radius*cos(pi-i*pi/16), cy-radius*sin(pi-i*pi/16))
               for i in range(9)]
    points += [(131+radius*cos(pi/2-i*pi/16), cy-radius*sin(pi/2-i*pi/16))
               for i in range(9)]
    points += [(142, 153)]
    _rope(c, points)
    # A capstan at the centre of the gantry is driven by a chain and crank.
    _beveled_plate(c, 83, 29, 103, 77, IRON, 1.5)
    _rivet(c, 93, 34, 2.2)
    _beveled_plate(c, 82, 137, 104, 208, IRON, 2.0)
    for y in (192, 201):
        _rivet(c, 93, y, 2.0)
    _beveled_plate(c, 84, 39, 102, 47, BRONZE, 1.1)
    for x in (87, 91, 95, 99):
        line(c, [(x, 40), (x, 46)], 1.1, (103, 80, 48))



def counterweight(c, _):
    _weight(c, 18, 10)


def sheave(c, _):
    _cast_wheel(c, 14, 14, 11, BRONZE, GOLD)


def capstan(c, _):
    _cast_wheel(c, 13, 13, 10, IRON, (155, 162, 144))


def crank(c, _):
    _cast_wheel(c, 32, 32, 26, BRONZE, GOLD, handle=True)


def drive_belt(c, _):
    rect(c, 1.75, 0, 6.25, 90, (29, 32, 31))
    for y in range(3, 90, 6):
        oval(c, 4, y, 1.8, 2.3, (120, 109, 84))


def sluice_handwheel(c, _):
    _cast_wheel(c, 32, 32, 25, (111, 145, 130), (184, 197, 160), handle=True)


def _pipe_offset(points, distance):
    """Offset a pipe stripe along its local normal."""
    result = []
    for i, (x, y) in enumerate(points):
        a = points[max(0, i-1)]
        b = points[min(len(points)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = max(.01, (dx*dx+dy*dy)**.5)
        result.append((x+distance*dy/d, y-distance*dx/d))
    return result


def sluice(c, _):
    # Swept elbows join the vertical and horizontal lengths of the pipe.
    points = [(160, 18), (160, 70)]
    points += [(128+32*cos(i*pi/24), 70+32*sin(i*pi/24)) for i in range(1, 13)]
    points += [(88, 102)]
    points += [(88+41*cos(-pi/2-i*pi/24), 143+41*sin(-pi/2-i*pi/24))
               for i in range(1, 13)]
    points += [(47, 197)]
    # The support brackets sit behind the pipe and hold its weight.
    for x, y in ((160, 50), (47, 177)):
        _beveled_plate(c, x-19, y-15, x+19, y+15, (66, 76, 71), 2)
        for dx in (-15, 15):
            for dy in (-10, 10):
                _rivet(c, x+dx, y+dy, 1.7, IRON)
    line(c, points, 27, (29, 37, 36))
    line(c, points, 24, (65, 88, 84))
    line(c, _pipe_offset(points, 4), 14, (88, 122, 113))
    line(c, _pipe_offset(points, 8), 3.1, (147, 172, 149))
    line(c, _pipe_offset(points, -8), 3, (47, 66, 64))
    # The flanges and bolt heads cross the pipe, normal to its axis.
    for x, y in ((160, 30), (47, 181)):
        _beveled_plate(c, x-18, y-5, x+18, y+5, OXIDE, 1.6)
        for dx in (-13, 13):
            _rivet(c, x+dx, y, 1.7, IRON)
    _beveled_plate(c, 103, 84, 113, 120, OXIDE, 1.6)
    for y in (89, 115):
        _rivet(c, 108, y, 1.7, IRON)
    # Open pipe ends: the lip is thicker than the pipe wall.
    for x, y in ((160, 17), (47, 197)):
        oval(c, x, y, 14.7, 4.9, (41, 53, 50))
        oval(c, x, y, 12.5, 3.8, OXIDE)
        oval(c, x, y+.1, 9.3, 2.6, (25, 35, 34))
        line(c, [(x-12, y-1.5), (x-7, y-3.4), (x+5, y-3.5)], .9, (166, 184, 153))
    # The valve casing surrounds the pipe. The bonnet supports the handwheel.
    oval(c, 47, 148, 20, 19, (32, 45, 43))
    oval(c, 47, 147, 17.5, 16.5, OXIDE)
    ring(c, 47, 147, 16.2, 2.3, (139, 161, 134))
    for a in range(0, 360, 60):
        theta = a*pi/180
        _rivet(c, 47+14*cos(theta), 147+14*sin(theta), 1.55, IRON)
    line(c, [(47, 148), (65, 148)], 13, (35, 44, 42))
    line(c, [(47, 146), (65, 146)], 8, BRONZE)
    _beveled_plate(c, 117, 85, 140, 108, BRONZE, 1.4)
    oval(c, 128.5, 96, 9.8, 9.8, (46, 65, 59))
    _embossed_emblem(c, "water", 128.5, 96)
    for x, y in ((157, 54), (126, 109), (55, 122), (43, 168)):
        line(c, [(x-2, y-1), (x, y), (x+1, y+4)], 1.2, (111, 91, 59))


def salvage(c, _):
    polygon(c, [(4, 153), (23, 136), (46, 129), (77, 132), (110, 119),
                (149, 124), (178, 142), (181, 154)], (63, 61, 52))
    polygon(c, [(8, 151), (25, 140), (46, 136), (61, 148), (42, 154)], (105, 99, 82))
    polygon(c, [(4, 151), (14, 144), (25, 148), (22, 154)], (124, 118, 96))
    polygon(c, [(160, 151), (171, 145), (181, 152), (178, 155)], (113, 107, 89))


def salvage_radio(c, _):
    # The radio has a deep cabinet, a tuning scale and speaker grille.
    polygon(c, [(84, 52), (99, 42), (146, 47), (153, 57), (150, 143),
                (85, 148)], (50, 48, 39))
    polygon(c, [(86, 53), (99, 44), (145, 49), (138, 56)], (168, 154, 116))
    polygon(c, [(138, 56), (150, 55), (148, 143), (138, 147)], (93, 83, 64))
    _beveled_plate(c, 85, 54, 139, 147, (145, 132, 100), 2.5)
    _beveled_plate(c, 90, 59, 134, 73, (72, 78, 65), 1.5)
    rect(c, 93, 62, 131, 69, (44, 53, 47))
    for x in range(96, 131, 5):
        line(c, [(x, 63), (x, 66)], .7, (189, 177, 130))
    line(c, [(112, 61), (112, 70)], 1.4, (210, 108, 65))
    _beveled_plate(c, 90, 78, 134, 122, (78, 76, 63), 1.5)
    for y in range(82, 120, 4):
        line(c, [(94, y), (130, y)], 1.6, (38, 43, 40))
        line(c, [(94, y+1.4), (130, y+1.4)], .65, (142, 134, 105))
    for x, radius in ((99, 5.5), (125, 4.4)):
        oval(c, x, 133, radius+1, radius+1, (43, 43, 36))
        oval(c, x, 133, radius, radius, (121, 109, 82))
        line(c, [(x-1, 133-radius+.8), (x, 132)], .95, INLAY)
    # The aerial's base is fixed to the cabinet and its rod is bent.
    _beveled_plate(c, 104, 43, 115, 50, IRON, 1.0)
    line(c, [(109, 43), (103, 22), (118, 12), (128, 17)], 3.2, (48, 50, 43))
    line(c, [(108, 42), (102, 22), (118, 12), (128, 17)], 1.35, (176, 163, 123))


def salvage_receiver(c, _):
    # The tilted CRT has a cracked glass face and a metal rear shell.
    polygon(c, [(16, 86), (31, 75), (76, 70), (87, 78), (96, 140),
                (81, 149), (17, 150)], (38, 48, 45))
    polygon(c, [(17, 86), (31, 76), (75, 71), (86, 79), (70, 86)], (125, 140, 126))
    polygon(c, [(70, 86), (86, 79), (95, 140), (82, 147)], (54, 73, 68))
    face = [(16, 87), (70, 83), (82, 145), (17, 149)]
    polygon(c, face, (91, 113, 102))
    line(c, [(18, 147), (17, 88), (69, 84)], 2.1, (157, 170, 142))
    polygon(c, [(22, 94), (65, 91), (72, 130), (28, 136), (23, 129)], (32, 45, 42))
    glass = [(25, 96), (62, 94), (69, 127), (30, 133), (26, 126)]
    polygon(c, glass, (48, 77, 71))
    polygon(c, [(25, 96), (44, 95), (28, 119)], (91, 123, 109))
    line(c, [(26, 102), (38, 98), (47, 97)], 1.0, (155, 178, 151))
    for pts in (((51, 111), (44, 103), (41, 95)), ((51, 111), (64, 108)),
                ((51, 111), (48, 122), (55, 131)), ((51, 111), (36, 118), (29, 126))):
        line(c, pts, 1.0, (23, 36, 34))
        line(c, [(x-.6, y+.6) for x, y in pts], .65, (128, 158, 134))
    _rivet(c, 66, 137, 2.3, BRONZE)
    line(c, [(30, 140), (52, 138)], 1.5, (43, 56, 51))
    line(c, [(78, 116), (82, 127), (79, 144), (89, 151), (103, 150),
             (108, 142), (101, 135), (93, 139), (96, 147), (114, 151)], 3.5, (32, 36, 34))
    line(c, [(78, 116), (81, 127), (78, 144), (88, 150), (102, 149),
             (107, 142), (101, 134), (93, 138), (96, 146), (114, 150)], 1.15, (126, 113, 82))
    _rivet(c, 79, 116, 2, IRON)


def salvage_cog(c, _):
    _cast_wheel(c, 156, 121, 18, (112, 91, 65), (177, 145, 92))


def salvage_circuit(c, _):
    polygon(c, [(112, 141), (138, 132), (164, 144), (143, 154), (116, 152)], (39, 54, 43))
    polygon(c, [(115, 141), (138, 134), (160, 143), (142, 151), (117, 150)], (86, 121, 81))
    for x, y in ((124, 143), (137, 139), (146, 143)):
        polygon(c, [(x-3, y-2), (x+4, y-2), (x+5, y+2), (x-2, y+3)], (42, 45, 38))
        line(c, [(x-3, y+3), (x+5, y+4)], .65, (199, 160, 85))


def ward_key(c, _):
    # The shaft and bit use one local diagonal axis. The bow stays open.
    x, y = 10.5, 10.5
    def point(s, t):
        return (x+(s+t)*2**-.5, y+(s-t)*2**-.5)

    outline = [(5, -2.8), (26.5, -2.8), (27.7, -1.4), (27.7, 5.4),
               (24.3, 5.4), (24.3, 2.1), (21.8, 2.1), (21.8, 6.2),
               (18.7, 6.2), (18.7, 2.8), (5, 2.8)]
    pts = [point(s, t) for s, t in outline]
    polygon(c, [(a+.6, b+.7) for a, b in pts], (69, 49, 31))
    polygon(c, pts, BRONZE)
    polygon(c, [point(6, -1.5), point(26, -1.5), point(26, 1), point(6, 1)], GOLD)
    line(c, [point(7, -1.8), point(26.3, -1.8)], .95, INLAY)
    line(c, [point(19.4, 5.5), point(21.1, 5.5)], .85, GOLD)
    line(c, [point(25, 4.7), point(27, 4.7)], .85, GOLD)
    ring(c, x+.55, y+.65, 8.3, 4.0, (66, 47, 30))
    ring(c, x, y, 8.3, 3.8, BRONZE)
    ring(c, x-.25, y-.3, 7.8, 1.45, GOLD)
    ring(c, x, y, 5.5, .85, (205, 157, 79))
    line(c, [(5.3, 5.5), (9, 3.6), (12.5, 3.8)], .9, INLAY)


PIECES = {
    "barrow_arch": Piece((0, 0, 160, 192), arch, px=1.5),
    "barrow_sarcophagus": Piece((0, 0, 174, 106), sarcophagus, px=1.5),
    "barrow_royal_canopy": Piece((0, 0, 320, 280), canopy, px=1.5),
    "barrow_counterweights": Piece((0, 0, 186, 216), counterweights, px=1.5),
    "barrow_mechanism_weight": Piece((0, 0, 36, 48), counterweight, px=2),
    "barrow_mechanism_sheave": Piece((0, 0, 28, 28), sheave, px=2),
    "barrow_mechanism_capstan": Piece((0, 0, 26, 26), capstan, px=2),
    "barrow_mechanism_crank": Piece((0, 0, 64, 64), crank, px=2),
    "barrow_mechanism_belt": Piece((0, 0, 8, 90), drive_belt, px=2),
    "barrow_sluice_handwheel": Piece((0, 0, 64, 64), sluice_handwheel, px=2),
    "barrow_sluice_pipe": Piece((0, 0, 190, 204), sluice, px=1.5),
    "barrow_salvage_stack": Piece((0, 0, 184, 156), salvage, px=1.5),
    "barrow_salvage_radio": Piece((80, 8, 156, 152), salvage_radio, px=1.5),
    "barrow_salvage_receiver": Piece((12, 64, 120, 156), salvage_receiver, px=1.5),
    "barrow_salvage_cog": Piece((136, 100, 176, 144), salvage_cog, px=1.5),
    "barrow_salvage_circuit": Piece((108, 128, 168, 156), salvage_circuit, px=1.5),
    "barrow_ward_key": Piece((0, 0, 36, 36), ward_key, px=2),
    "barrow_bronze_seal": Piece((0, 0, 48, 112), seal("ward", BRONZE), px=1.5),
    "barrow_crown_seal": Piece((0, 0, 48, 112), seal("crown", (153, 123, 61)), px=1.5),
    "barrow_latch_weight": Piece((0, 0, 48, 112), seal("weight", (126, 106, 73)), px=1.5),
    "barrow_latch_water": Piece((0, 0, 48, 112), seal("water", OXIDE), px=1.5),
}

TARGETS = targets(PIECES, {})


# Source-ready static architectural elevations for Scene Composer.
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in PIECES.items() if not piece.sever_parts}

def source_frame(target, row, index, density=1):
    from dataclasses import replace
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1,2,3):
        raise ValueError('Static district prop requires idle frame zero and density 1-3')
    return draw(target, replace(PIECES[target], px=float(density)), {}), SCENE_ASSETS[target]['size']
