"""The locomotives of the Frontier: one machine, and a person in each.

All of them are the parts and the joints of `train_robber_transform.py`. A
livery changes the paint, the chimney, what the tender carries, the plow, the
badge, and what the engine wears. What it wears unfolds out of the helmet as the
outlaw's hat does, so each crown stays inside x -32..32 and y -34..8, and each
brim leaf inside the leaf of `hat_brim`.
"""
from __future__ import annotations

from . import _train_robber_parts as parts
from . import _western_mechanics as metal
from ._train_robber_parts import round_box, round_strips
from ._western_mechanics import INK, Livery, box, rivet
from ...authoring.rig import vec as polar


def family(*pairs):
    """The paint of a livery, from the paint of the outlaw."""
    return {getattr(metal, k, None) or getattr(parts, k): v for k, v in pairs}


def shades(dark, mid, lit, glint):
    """The jacket of a boiler, from its top to its belly."""
    return ((0., mid), (.1, lit), (.2, glint), (.3, lit), (.48, mid), (.72, dark), (.9, dark), (1., mid))


# --- what an engine wears ----------------------------------------------------

def _leaf(c, side, pts, fill, line):
    c.poly([(side*x, y) for x, y in pts], fill, INK, 2.)
    c.line([(side*x, y) for x, y in line[1]], line[0], 1.7)
    c.disk((0, 0), 4., '#775538', INK, 1.1)


def cap_brim(c, side):
    # A driver's cap has its peak at the front only.
    if side > 0:
        _leaf(c, side, [(-4,-4),(18,-4),(34,-1),(42,5),(36,6),(18,4),(-4,5)], '#26324a', ('#7f93b8', [(4,-1),(20,-1),(34,2)]))
    else:
        _leaf(c, side, [(-4,-4),(8,-4),(9,4),(-4,5)], '#26324a', ('#7f93b8', [(-2,-1),(6,-1)]))


def cap_crown(c):
    parts.hat_front(c, '#26324a', '#7f93b8', 33)
    c.poly([(-29,2),(-30,-14),(-32,-26),(-26,-32),(24,-34),(32,-28),(31,-14),(29,2)], '#dfe5ea', INK, 2.4)
    for x in range(-24, 30, 8):
        c.line([(x*.96, -12), (x, -30)], '#4d6a99', 2.4)
    c.poly([(-31,-11),(31,-11),(30,3),(-30,3)], '#26324a', INK, 1.5)
    c.line([(-28,-8),(28,-8)], '#7f93b8', 1.5)
    c.disk((6,-4), 6.4, '#b68a4d', INK, 1.2)
    c.disk((6,-4), 3.6, '#ffe2a0', INK, .8)


def bowler_brim(c, side):
    _leaf(c, side, [(-4,-3),(14,-4),(25,-8),(31,-13),(34,-9),(29,-1),(16,4),(-4,5)], '#232a3d', ('#93a7cf', [(4,2),(16,1),(28,-5)]))


def bowler_crown(c):
    parts.hat_front(c, '#232a3d', '#93a7cf')
    c.poly([(-29,2),(-30,-10),(-27,-22),(-19,-30),(-8,-34),(8,-34),(19,-30),(27,-22),(30,-10),(29,2)], '#232a3d', INK, 2.5)
    c.poly([(-24,-13),(-22,-21),(-15,-27),(-6,-30),(3,-30),(-8,-25),(-16,-13)], '#4a5b85', None)
    c.poly([(-30,-10),(30,-10),(30,2),(-30,2)], '#d8dde4', INK, 1.4)
    # A candle flame stands in the band.
    c.poly([(16,-1),(11,-8),(14,-14),(17,-22),(21,-14),(23,-7)], '#f0913c', INK, 1.3)
    c.poly([(17,-2),(14.5,-7),(17,-14),(19.5,-7)], '#ffe9a8', None)


def sunhat_brim(c, side):
    _leaf(c, side, [(-4,-4),(12,-5),(27,-3),(39,2),(43,8),(36,9),(22,5),(8,5),(-4,5)], '#d9b36c', ('#f6e0a6', [(3,-2),(18,-2),(33,3)]))
    for x in (13, 24, 34):
        c.line([(side*x, -3+x*.09), (side*(x+1), 3+x*.09)], '#a97f43', 1.2)


def _bloom(c, x, y, r, petal, heart):
    for a in range(0, 360, 72):
        px, py = polar(r*.62, a-90)
        c.disk((x+px, y+py), r*.5, petal, INK, .9)
    c.disk((x, y), r*.36, heart, INK, .7)


def sunhat_crown(c):
    parts.hat_front(c, '#d9b36c', '#f6e0a6')
    c.poly([(-29,2),(-28,-13),(-22,-24),(-11,-30),(10,-30),(22,-24),(28,-13),(29,2)], '#e2c07c', INK, 2.4)
    for y, h in ((-24,19),(-18,24),(-12,26)):
        c.line([(-h,y),(h,y)], '#b98f50', 1.2)
    c.line([(-19,-23),(-9,-28),(6,-28)], '#fbeabb', 2.)
    c.poly([(-30,-9),(30,-9),(30,2),(-30,2)], '#7d3f6c', INK, 1.4)
    c.poly([(6,-2),(14,-12),(18,-3)], '#5b8a4a', INK, 1.)
    _bloom(c, -1, -9, 11, '#f3ece0', '#e0a93f')
    _bloom(c, 14, -14, 9, '#d9688e', '#ffe2a0')


def helmet_brim(c, side):
    _leaf(c, side, [(-4,-4),(16,-5),(29,-4),(36,1),(33,5),(18,5),(-4,5)], '#a8742c', ('#f2cd6c', [(3,-2),(17,-2),(30,0)]))


def helmet_crown(c):
    # A miner's helmet, with the lamp on its brow.
    parts.hat_front(c, '#a8742c', '#f2cd6c')
    dome = [(-30,2),(-31,-9),(-27,-20),(-18,-28),(-7,-32),(7,-32),(18,-28),(27,-20),(31,-9),(30,2)]
    c.poly(dome, '#c98f35', INK, 2.5)
    c.poly([(-26,-9),(-22,-19),(-14,-25),(-5,-28),(-9,-19),(-13,-8)], '#efc566', None)
    c.poly([(12,0),(17,-10),(18,-23),(26,-16),(28,0)], '#96651f', None)
    c.poly([(-4,-33),(4,-33),(6,0),(-6,0)], '#96651f', INK, 1.3)
    box(c, -31, -5, 31, 3, '#4a3527', bevel=1)
    c.line([(-28,-2),(28,-2)], '#8a6546', 1.4)
    c.disk((9,-14), 10, metal.IRON, INK, 1.8)
    c.disk((9,-14), 7.4, '#b68a4d', INK, 1.1)
    c.disk((9,-14), 5.4, '#fff1c6', None)
    c.disk((7.4,-15.6), 1.8, '#ffffff', None)


def bonnet_brim(c, side):
    _leaf(c, side, [(-4,-5),(12,-7),(25,-7),(34,-2),(36,5),(29,7),(16,5),(-4,5)], '#f3e3e6', ('#ffffff', [(3,-3),(18,-4),(30,0)]))
    for x in (12, 21, 30):
        c.disk((side*x, 4), 3.2, '#ffffff', INK, .9)


def bonnet_crown(c):
    parts.hat_front(c, '#f3e3e6', '#ffffff')
    c.poly([(-29,2),(-31,-10),(-28,-22),(-18,-30),(-4,-33),(12,-32),(24,-26),(30,-13),(29,2)], '#f3e3e6', INK, 2.4)
    c.poly([(-25,-8),(-24,-19),(-15,-27),(-3,-30),(-11,-21),(-14,-8)], '#ffffff', None)
    for x in (-10, 3, 16):
        c.line([(x,-11),(x*1.05+1,-29)], '#cdb2bb', 1.3)
    c.poly([(-30,-10),(30,-10),(30,1),(-30,1)], '#38323f', INK, 1.4)
    # The bow.
    for way in (-1, 1):
        c.poly([(12,-5),(12+way*13,-14),(12+way*15,-2),(12+way*11,4)], '#38323f', INK, 1.3)
        c.line([(12+way*4,-6),(12+way*11,-10)], '#7b7189', 1.4)
    c.disk((12,-5), 3.8, '#5a5267', INK, 1.1)


def pillbox_brim(c, side):
    _leaf(c, side, [(-4,-4),(16,-4),(29,-2),(30,4),(-4,5)], '#3a2230', ('#c98f5a', [(2,-1),(16,-1),(27,1)]))


def pillbox_crown(c):
    # A porter's round cap, with its two rows of braid and a button.
    parts.hat_front(c, '#3a2230', '#c98f5a', 30)
    c.poly([(-28,3),(-29,-24),(-20,-29),(20,-29),(29,-24),(28,3)], '#8e2f3a', INK, 2.4)
    c.poly([(-24,-6),(-25,-21),(-14,-24),(-13,-6)], '#c4545a', None)
    c.oval((0,-26), 27, 5, '#a83e48', INK, 1.6)
    c.disk((0,-29), 3.6, metal.GOLD, INK, 1.1)
    for y in (-13, -2):
        c.poly([(-29,y-3),(29,y-3),(29,y+2),(-29,y+2)], metal.BRASS_D, INK, 1.1)
        c.line([(-26,y-1),(26,y-1)], metal.GOLD, 1.4)


def shell_brim(c, side):
    _leaf(c, side, [(-4,-4),(14,-5),(26,-5),(33,0),(30,5),(16,5),(-4,5)], '#4d86b8', ('#b9dcf2', [(3,-2),(16,-3),(28,-1)]))


def shell_crown(c):
    # The top of an egg, mended along its crack.
    parts.hat_front(c, '#4d86b8', '#b9dcf2')
    c.poly([(-29,2),(-28,-10),(-23,-21),(-14,-29),(0,-34),(14,-29),(23,-21),(28,-10),(29,2)], '#f6ecd6', INK, 2.5)
    c.poly([(-24,-7),(-20,-19),(-12,-26),(-3,-30),(-9,-20),(-12,-7)], '#ffffff', None)
    c.poly([(14,-4),(19,-14),(18,-23),(24,-14),(26,-3)], '#d9c6a2', None)
    c.line([(-2,-33),(3,-26),(-3,-21),(5,-15),(1,-9)], INK, 2.)
    for y, a in ((-24, .5), (-14, -.5)):
        c.poly([(-7,y-3+a*4),(9,y-3-a*4),(9,y+3-a*4),(-7,y+3+a*4)], '#e3a08a', INK, 1.1)
    c.poly([(-30,-7),(30,-7),(30,2),(-30,2)], '#4d86b8', INK, 1.4)
    c.line([(-27,-4),(27,-4)], '#b9dcf2', 1.5)


def nightcap_brim(c, side):
    # A rolled cuff, close to the head.
    _leaf(c, side, [(-4,-5),(6,-6),(10,-4),(12,0),(10,4),(5,6),(-4,6)], '#f4efe2', ('#ffffff', [(0,-3),(8,-3)]))


def nightcap_crown(c):
    # A long striped cap: it folds over, and its tail hangs down with a tassel.
    parts.hat_front(c, '#f4efe2', '#ffffff')
    c.poly([(-28,0),(-25,-12),(-16,-24),(-4,-32),(7,-34),(15,-31),(19,-24),(20,-10),(22,0)], '#f1ebfa', INK, 2.4)
    for stripe in ([(-24,-14),(-18,-22),(-13,-6),(-21,-6)], [(-11,-28),(-4,-32),(1,-6),(-6,-6)], [(5,-33.5),(11,-32.5),(14,-6),(8,-6)]):
        c.poly(stripe, '#8d7fd0', None)
    c.line([(-23,-11),(-15,-22),(-5,-30)], '#ffffff', 1.8)
    c.poly([(-29,-8),(27,-8),(28,4),(-29,4)], '#f4efe2', INK, 1.6)
    for x in range(-23, 26, 7):
        c.line([(x,-6),(x-1,2)], '#c9bfae', 1.4)
    # The tail comes over the fold, in front of the cuff.
    c.poly([(3,-34),(14,-34),(24,-29),(30,-19),(31,-5),(24,-4),(21,-14),(15,-21),(6,-25)], '#f1ebfa', INK, 2.2)
    c.poly([(15,-32.5),(22,-29),(17,-20.5),(12,-23)], '#8d7fd0', None)
    c.poly([(28,-21),(30,-13),(22.5,-10.5),(20.5,-15)], '#8d7fd0', None)
    c.disk((27,0), 5.4, '#ffd77a', INK, 1.4)
    c.disk((25.6,-1.6), 1.9, '#fff4cf', None)


# --- chimneys: the saddle is at y 17, and the mouth is at `mouth` ------------

def _turned(c, half, ramp=None):
    for (y0, h0), (y1, h1) in zip(half, half[1:]):
        round_strips(c, lambda u: ((h0*(2*u-1), y0), (h1*(2*u-1), y1)), ramp or parts.IRON_ROUND, 14)
    c.poly([(-h, y) for y, h in half]+[(h, y) for y, h in reversed(half)], None, INK, 2.2)


def _mouth(c, y, half):
    c.oval((0,y), half, 4.2, metal.BRASS_D, INK, 1.7)
    c.oval((0,y+.4), half-5, 2.7, '#1c1a20', INK, .9)


def capped_stack(c):
    # A plain local engine: a short pipe with a copper cap.
    _turned(c, ((5,19),(0,18),(-14,15),(-42,15)))
    _turned(c, ((-42,15),(-46,21),(-53,24),(-57,21)), parts.BRASS_ROUND)
    _mouth(c, -57, 21)
    round_box(c, -20,-10,20,0, parts.BRASS_ROUND, across=True, w=1.5, count=12)


def candle_stack(c):
    # An express's chimney is a tall candle, with a cup at its foot.
    _turned(c, ((5,18),(0,16),(-12,12),(-78,10.5)), ((0.,'#9aa4b4'),(.22,'#ffffff'),(.4,'#dfe5ec'),(.72,'#97a2b4'),(1.,'#5f6a80')))
    _turned(c, ((-78,10.5),(-81,15),(-86,15),(-89,12)), parts.BRASS_ROUND)
    _mouth(c, -89, 12)
    round_box(c, -20,-9,20,-1, parts.BRASS_ROUND, across=True, w=1.5, count=12)
    for y in (-30,-52):
        round_box(c, -12.5,y-3,12.5,y+3, ((0.,'#1f3a78'),(.25,'#5f8be0'),(1.,'#1f3a78')), across=True, w=1.2)


def bell_stack(c):
    # A bell flower: it flares out in one curve.
    _turned(c, ((5,18),(0,16),(-16,12),(-34,12),(-46,15),(-55,21),(-61,29),(-64,31)))
    for x in (-24,-12,0,12,24):
        c.poly([(x-6,-63),(x,-55),(x+6,-63)], metal.RED_L, INK, 1.)
    _mouth(c, -64, 30)
    round_box(c, -14,-38,14,-31, parts.BRASS_ROUND, across=True, w=1.4)
    round_box(c, -20,-10,20,-1, parts.BRASS_ROUND, across=True, w=1.5, count=12)


def drum_stack(c):
    # Heavy freight: a wide drum that holds back the sparks.
    _turned(c, ((5,22),(0,21),(-12,18),(-26,18)))
    _turned(c, ((-26,18),(-34,32),(-56,32),(-63,22)))
    round_box(c, -33,-49,33,-41, parts.BRASS_ROUND, across=True, w=1.5, count=14)
    _mouth(c, -63, 22)
    round_box(c, -24,-9,24,0, parts.BRASS_ROUND, across=True, w=1.5, count=12)


def muffled_stack(c):
    # A quiet engine: the pipe goes through a fat silencer.
    _turned(c, ((5,19),(0,18),(-12,13),(-22,13)))
    _turned(c, ((-22,13),(-26,25),(-30,27),(-60,27),(-64,25),(-67,13)))
    for y in (-34,-56):
        round_box(c, -28.5,y-3,28.5,y+3, parts.BRASS_ROUND, across=True, w=1.3, count=14)
    for x in (-15,-5,5,15):
        c.line([(x,-49),(x,-41)], '#1c1a20', 3.4)
    _turned(c, ((-67,13),(-74,13),(-77,16)))
    _mouth(c, -77, 16)
    round_box(c, -20,-9,20,0, parts.BRASS_ROUND, across=True, w=1.5, count=12)


def striped_stack(c):
    # A tall stovepipe with the bands of a porter's sleeve.
    _turned(c, ((5,19),(0,18),(-10,16),(-66,16),(-69,21),(-74,21)))
    for y in (-24,-36,-48):
        round_box(c, -17.5,y-3.5,17.5,y+3.5, parts.BRASS_ROUND, across=True, w=1.3, count=12)
    _mouth(c, -74, 21)
    round_box(c, -20,-9,20,0, parts.BRASS_ROUND, across=True, w=1.5, count=12)


def eggcup_stack(c):
    # An egg cup: a foot, a stem, and a round bowl.
    _turned(c, ((5,22),(0,20),(-8,11),(-20,9),(-27,13)))
    _turned(c, ((-27,13),(-34,24),(-44,29),(-56,29),(-62,27)), ((0.,'#9aa7b5'),(.22,'#ffffff'),(.4,'#eef2f5'),(.72,'#a9b8c6'),(1.,'#6b7a8a')))
    round_box(c, -30,-52,30,-46, ((0.,'#2f5f8c'),(.25,'#a4cdea'),(1.,'#2f5f8c')), across=True, w=1.2, count=14)
    _mouth(c, -62, 27)
    round_box(c, -13,-22,13,-16, parts.BRASS_ROUND, across=True, w=1.3)


def lantern_stack(c):
    # A storm lantern: a brass font, a lit globe in its wires, and a vented cap.
    _turned(c, ((5,20),(0,19),(-8,14),(-16,14),(-20,21),(-25,21)), parts.BRASS_ROUND)
    globe = ((-25,15),(-32,22),(-42,24),(-52,20),(-57,15))
    _turned(c, globe, ((0.,'#c9792c'),(.2,'#ffe7a6'),(.45,'#fff8de'),(.75,'#f5b95a'),(1.,'#a85f24')))
    c.poly([(0,-27),(-7,-34),(-4,-41),(0,-52),(5,-41),(7,-33)], '#f0913c', None)
    c.poly([(0,-29),(-3.5,-34),(0,-44),(3.5,-34)], '#fff8de', None)
    for way in (-1, 1):
        c.line([(way*20,-24),(way*27,-41),(way*18,-59)], INK, 4.2)
        c.line([(way*20,-24),(way*27,-41),(way*18,-59)], metal.BRASS_D, 2.)
    round_box(c, -26,-44,26,-40, parts.BRASS_ROUND, across=True, w=1.2, count=12)
    _turned(c, ((-57,20),(-61,23),(-66,15),(-74,14),(-77,18)))
    for x in (-8, 0, 8):
        c.line([(x,-71),(x,-67)], '#1c1a20', 2.8)
    _mouth(c, -77, 18)


# --- what the tender carries, from x -91 to -5 over its rim at y -45 ---------

def logs(c):
    for row, xs in ((0, (-79,-59,-39,-19)), (1, (-69,-49,-29))):
        for x in xs:
            y = -53-row*14
            c.disk((x,y), 10, '#7b4f33', INK, 1.7)
            c.disk((x,y), 7.4, '#c9985c', None)
            c.disk((x,y), 4.4, '#dcb478', '#9c6d3f', 1.)
            c.disk((x,y), 1.4, '#9c6d3f', None)


def speed_tank(c):
    round_box(c, -88,-70,-9,-42, ((0.,'#5f79b4'),(.18,'#dfe8fa'),(.36,'#7d97cd'),(.75,'#2f4274'),(1.,'#202d52')), w=2., count=14)
    for x in (-74,-24):
        round_box(c, x-3,-71,x+3,-42, parts.BRASS_ROUND, w=1.3)
    c.poly([(-56,-70),(-54,-78),(-42,-78),(-40,-70)], metal.BRASS_D, INK, 1.5)
    c.line([(-53,-75),(-43,-75)], metal.GOLD, 1.6)


def garden(c):
    # Silver bells, and cockle shells, and pretty maids all in a row.
    for x, y, r in ((-82,-51,9),(-68,-55,11),(-52,-54,11),(-36,-56,11),(-21,-53,10),(-10,-50,7)):
        c.disk((x,y), r, '#4c7a43', INK, 1.5)
        c.disk((x-2,y-3), r*.55, '#76a659', None)
    for x, y in ((-76,-66),(-43,-69)):
        c.line([(x,-54),(x,y)], '#3a5f36', 2.)
        c.poly([(x-7,y+7),(x-5,y-3),(x,y-7),(x+5,y-3),(x+7,y+7)], '#c9d3dc', INK, 1.3)
        c.line([(x-3,y-1),(x-4,y+5)], '#ffffff', 1.3)
        c.disk((x,y+8), 1.8, metal.GOLD, INK, .7)
    _bloom(c, -59, -64, 10, '#d9688e', '#ffe2a0')
    _bloom(c, -27, -65, 10, '#f3ece0', '#e0a93f')
    c.poly([(-15,-50),(-19,-58),(-14,-63),(-8,-63),(-4,-58),(-7,-50)], '#efc7a8', INK, 1.2)
    for x in (-15,-11,-7):
        c.line([(-11,-51),(x,-61)], '#b47e62', 1.1)


def heaped_coal(c):
    for x, y, r in ((-78,-56,14),(-58,-66,17),(-36,-70,18),(-17,-60,14),(-69,-51,13),(-47,-54,14),(-25,-51,13)):
        c.poly([(x-r,y+11),(x-r*.85,y-r*.1),(x-r*.1,y-r*.62),(x+r*.75,y-r*.3),(x+r,y+11)], '#1d1b22', INK, 1.6)
        c.poly([(x-r*.7,y),(x-r*.1,y-r*.5),(x+r*.2,y-r*.05)], '#5d5a6b', None)
        c.line([(x-r*.1,y-r*.5),(x+r*.55,y-r*.22)], '#a39fb4', 1.4)


def churns(c):
    # Curds and whey, in churns, and the tuffet that they are packed with.
    for x in (-79,-58,-37):
        round_box(c, x-9,-68,x+9,-42, ((0.,'#8793a3'),(.2,'#ffffff'),(.4,'#ccd5de'),(.75,'#7c8898'),(1.,'#55606f')), across=True, w=1.7, count=10)
        round_box(c, x-6,-76,x+6,-67, ((0.,'#8793a3'),(.2,'#ffffff'),(.4,'#ccd5de'),(.75,'#7c8898'),(1.,'#55606f')), across=True, w=1.4, count=8)
        c.oval((x,-77), 8, 3, '#e6ebf0', INK, 1.3)
        c.line([(x-8,-55),(x+8,-55)], '#69758a', 1.6)
    c.poly([(-25,-43),(-27,-54),(-22,-62),(-8,-62),(-3,-54),(-5,-43)], '#b04a6a', INK, 1.7)
    c.poly([(-23,-55),(-20,-60),(-11,-60),(-13,-55)], '#e08aa4', None)
    c.disk((-15,-62), 2.6, metal.GOLD, INK, .9)
    for x in (-22,-15,-8):
        c.line([(x,-49),(x,-43)], metal.GOLD, 1.8)


def luggage(c):
    for x0, y0, x1, y1, hide, light in ((-90,-64,-50,-42,'#7a4a2c','#b87c4a'), (-47,-60,-8,-42,'#3f5a52','#6f9285'),
                                        (-82,-80,-52,-64,'#8c6a3a','#c9a263'), (-42,-74,-16,-60,'#7c3440','#b5606a')):
        c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)], hide, INK, 1.8)
        c.line([(x0+3,y0+3),(x1-3,y0+3)], light, 1.8)
        for x in (x0+(x1-x0)*.24, x0+(x1-x0)*.76):
            c.line([(x,y0+1),(x,y1-1)], '#e0c08a', 2.2)
        c.disk(((x0+x1)/2,(y0+y1)/2-2), 2.2, metal.GOLD, INK, .9)
    c.poly([(-73,-80),(-73,-85),(-61,-85),(-61,-80)], None, INK, 2.)


def salt_heap(c):
    c.poly([(-91,-42),(-84,-55),(-72,-64),(-62,-74),(-52,-79),(-41,-73),(-29,-65),(-15,-55),(-5,-42)], '#e9edf2', INK, 1.9)
    c.poly([(-49,-76),(-41,-71),(-29,-63),(-16,-53),(-8,-43),(-34,-43),(-41,-58)], '#b9c6d6', None)
    c.poly([(-78,-56),(-62,-71),(-53,-76),(-58,-64),(-70,-52)], '#ffffff', None)
    for x, y in ((-72,-49),(-56,-56),(-44,-49),(-27,-52)):
        c.poly([(x-4,y+3),(x,y-4),(x+4,y+3)], '#ffffff', '#91a3b8', 1.)
    # The shovel stands in it.
    c.line([(-28,-60),(-19,-88)], INK, 5.)
    c.line([(-28,-60),(-19,-88)], '#a9774a', 2.6)
    c.line([(-24,-89),(-14,-86)], INK, 5.)
    c.line([(-23,-89),(-15,-86.5)], '#a9774a', 2.6)


def made_bed(c):
    # A brass bed, with the covers turned down.
    c.poly([(-86,-43),(-86,-58),(-9,-58),(-9,-43)], '#efe7da', INK, 1.8)
    c.poly([(-84,-57),(-83,-67),(-77,-71),(-64,-70),(-60,-64),(-61,-57)], '#ffffff', INK, 1.7)
    c.poly([(-80,-60),(-78,-66),(-67,-66),(-70,-60)], '#d7dbe8', None)
    quilt = [(-60,-42),(-61,-62),(-52,-68),(-30,-67),(-12,-63),(-9,-42)]
    c.poly(quilt, '#6d62b5', INK, 1.8)
    for n, x in enumerate((-58,-46,-34,-22)):
        for m, y in enumerate((-60,-51)):
            c.poly([(x,y),(x+11,y),(x+11,y+8),(x,y+8)], ('#e39a5c','#cfc8ee','#4f7f9a','#f1d27c')[(n+2*m) % 4], '#3a3266', 1.)
    c.poly([(-62,-62),(-53,-69),(-47,-68),(-55,-60),(-55,-43),(-62,-43)], '#ffffff', INK, 1.4)
    for x, top in ((-89,-88),(-7,-76)):
        c.line([(x,-42),(x,top)], INK, 6.)
        c.line([(x,-42),(x,top)], metal.BRASS_D, 3.4)
        c.line([(x-.8,-42),(x-.8,top)], metal.GOLD, 1.2)
        c.disk((x,top-2), 4.4, metal.GOLD, INK, 1.3)


# --- badges, about the middle of the forearm's shield ------------------------

def clock_badge(c):
    c.disk((0,0), 13, metal.BRASS_D, INK, 1.4)
    c.disk((0,0), 10, '#fff6dc', INK, 1.)
    for a in range(0, 360, 90):
        c.line([polar(7.4,a), polar(9.2,a)], INK, 1.4)
    c.line([(0,0), polar(5.2,-150)], INK, 1.9)
    c.line([(0,0), polar(7.6,-60)], INK, 1.5)


def flame_badge(c):
    c.poly([(0,14),(-9,6),(-7,-3),(-2,-7),(1,-15),(7,-5),(10,3),(7,10)], '#f0913c', INK, 1.4)
    c.poly([(0,11),(-4,5),(0,-4),(5,4)], '#ffe9a8', None)


def flower_badge(c):
    _bloom(c, 0, 0, 14, '#f3ece0', '#e0a93f')


def pick_badge(c):
    # Two picks, crossed.
    for way in (-1, 1):
        c.line([(-way*9,12),(way*7,-8)], INK, 5.)
        c.line([(-way*9,12),(way*7,-8)], '#a9774a', 2.8)
        c.poly([(-way*4,-14),(way*5,-13),(way*12,-7),(way*14,3),(way*10,-3),(way*4,-8)], metal.GOLD, INK, 1.2)


def web_badge(c):
    for r in (13, 8.5, 4.5):
        c.poly([polar(r,a) for a in range(0,360,45)], None if r < 13 else '#4a4353', '#efe6ee', 1.3)
    for a in range(0, 180, 45):
        c.line([polar(13,a), polar(13,a+180)], '#efe6ee', 1.1)
    # And down came a spider.
    for way in (-1, 1):
        for y in (-3, 0, 3):
            c.line([(3,2),(3+way*5,y),(3+way*7,y+5)], INK, 1.3)
    c.disk((3,2), 3.8, '#d0556f', INK, 1.1)


def pie_badge(c):
    c.poly([(-13,2),(-9,10),(9,10),(13,2)], '#a9b3c0', INK, 1.4)
    c.poly([(-15,2),(-11,-6),(0,-10),(11,-6),(15,2)], '#d99a4a', INK, 1.5)
    c.poly([(-10,-2),(-7,-6),(0,-8),(-3,-2)], '#f4cc82', None)
    for x in (-3, 3, 8):
        c.line([(x,-5),(x+1,-1)], '#7d2f3a', 1.8)


def egg_badge(c):
    c.poly([(0,-14),(7,-9),(10,0),(9,8),(4,13),(-4,13),(-9,8),(-10,0),(-7,-9)], '#fff6e2', INK, 1.5)
    c.line([(-9,2),(-4,-2),(0,4),(4,-1),(9,3)], INK, 1.6)
    c.disk((-3,-7), 1.8, '#ffffff', None)


def moon_badge(c):
    c.disk((0,0), 14, '#2b2758', INK, 1.4)
    c.poly([polar(11,a) for a in range(40,321,20)] + [(polar(8.4,a)[0]+4.6, polar(8.4,a)[1]) for a in range(300,59,-20)], '#ffe08a', INK, 1.1)
    c.poly([(polar(4.4 if n % 2 == 0 else 1.9, n*36-90)[0]+6, polar(4.4 if n % 2 == 0 else 1.9, n*36-90)[1]-1) for n in range(10)], '#fff4cf', None)


TOMAS = Livery(
    'tomas', stack=capped_stack, load=logs, badge=clock_badge, brim=cap_brim, crown=cap_crown,
    squint=-.55, mouth=57.,
    colours=family(('RED','#b8862f'),('RED_D','#6c4b1d'),('RED_L','#eec266'),
                   ('BOILER','#2f5a43'),('BOILER_L','#4d8262'),('BOILER_D','#1f3f31')) | {
        '#5b6270': '#5a9273', '#4a505d': '#437a5c'},
    ramps={parts.JACKET: shades('#1c3a2c','#336a4c','#5a9c74','#a9d8b4')},
)
JACK_NIMBLE = Livery(
    'jack_nimble', stack=candle_stack, load=speed_tank, badge=flame_badge, brim=bowler_brim, crown=bowler_crown,
    squint=.45, mouth=89.,
    colours=family(('RED','#2f5fc0'),('RED_D','#1b3570'),('RED_L','#83adf2'),
                   ('BOILER','#8b97ab'),('BOILER_L','#c3ccd9'),('BOILER_D','#56617a'),
                   ('BRASS','#b9c0cc'),('BRASS_D','#6b7488'),('GOLD','#e6ebf2')) | {
        '#5b6270': '#d3dae4', '#4a505d': '#aeb8c8'},
    ramps={parts.JACKET: shades('#1a2f66','#2c52a8','#5686dc','#cfe0fc'),
           parts.BRASS_ROUND: ((0.,'#7d879a'),(.2,'#ffffff'),(.36,'#c9d1dc'),(.7,'#7f8a9e'),(1.,'#4c566c'))},
)
CONTRARY_MARY = Livery(
    'contrary_mary', stack=bell_stack, load=garden, badge=flower_badge, brim=sunhat_brim, crown=sunhat_crown,
    squint=.7, mouth=64.,
    colours=family(('RED','#8a4576'),('RED_D','#512846'),('RED_L','#cf84b4'),
                   ('BOILER','#2c5a62'),('BOILER_L','#4d8790'),('BOILER_D','#1d3f47'),
                   ('CREAM','#fff6dc'),) | {'#5b6270': '#5c98a0', '#4a505d': '#417a83'},
    ramps={parts.JACKET: shades('#193a42','#2d6771','#5aa2aa','#b4e2df')},
)
ANTHONY_THRACITE = Livery(
    'anthony_thracite', stack=drum_stack, load=heaped_coal, badge=pick_badge, brim=helmet_brim, crown=helmet_crown,
    squint=-.1, mouth=63., solid_plow=True,
    colours=family(('RED','#c08a2c'),('RED_D','#5a2348'),('RED_L','#f2cd6c'),
                   ('BOILER','#2b2933'),('BOILER_L','#4c4959'),('BOILER_D','#1b1a21'),
                   ('CREAM','#ffd98a')) | {'#5b6270': '#45414f', '#4a505d': '#37343f'},
    ramps={parts.JACKET: shades('#15141a','#2a2833','#4f4b5e','#9893ab')},
)
MISS_MUFFLER = Livery(
    'miss_muffler', stack=muffled_stack, load=churns, badge=web_badge, brim=bonnet_brim, crown=bonnet_crown,
    squint=-.4, mouth=77.,
    colours=family(('RED','#4a4353'),('RED_D','#2a2532'),('RED_L','#8f849c'),
                   ('BOILER','#b85673'),('BOILER_L','#e08fa6'),('BOILER_D','#7c3049'),
                   ('CREAM','#fbeef0')) | {'#5b6270': '#e39db1', '#4a505d': '#c9758e'},
    ramps={parts.JACKET: shades('#7c3049','#bf5f7c','#eb9fb4','#ffdfe7')},
)
GEORGIE_PORTER = Livery(
    'georgie_porter', stack=striped_stack, load=luggage, badge=pie_badge, brim=pillbox_brim, crown=pillbox_crown,
    squint=.2, mouth=74.,
    colours=family(('RED','#2c3f6b'),('RED_D','#19243f'),('RED_L','#7288bd'),
                   ('BOILER','#a8552a'),('BOILER_L','#d98a4e'),('BOILER_D','#6b3118')) | {
        '#5b6270': '#d98f58', '#4a505d': '#ba6c39'},
    ramps={parts.JACKET: shades('#6b3118','#ae5a2c','#e39455','#ffd9ab')},
)
HUMPTY_DUMPER = Livery(
    'humpty_dumper', stack=eggcup_stack, load=salt_heap, badge=egg_badge, brim=shell_brim, crown=shell_crown,
    squint=-.6, mouth=62., solid_plow=True,
    colours=family(('RED','#4d86b8'),('RED_D','#2a5279'),('RED_L','#a4cdea'),
                   ('BOILER','#cdbf9f'),('BOILER_L','#f1e6cb'),('BOILER_D','#93845f')) | {
        '#5b6270': '#efe4c8', '#4a505d': '#d8caa8'},
    ramps={parts.JACKET: shades('#9c8c66','#d8caa8','#f6ecd6','#ffffff')},
)
WEE_WILLIE_CLINKER = Livery(
    'wee_willie_clinker', stack=lantern_stack, load=made_bed, badge=moon_badge, brim=nightcap_brim, crown=nightcap_crown,
    squint=-.75, mouth=77., solid_plow=True,
    colours=family(('RED','#d98a4c'),('RED_D','#8a4a2a'),('RED_L','#ffc88a'),
                   ('BOILER','#c9c3e6'),('BOILER_L','#f1eefc'),('BOILER_D','#8b83b4'),
                   ('CREAM','#fff1cc')) | {'#5b6270': '#9187d2', '#4a505d': '#7a70bd'},
    ramps={parts.JACKET: shades('#2f2a63','#4d4694','#837ace','#d9d3f7')},
)
#: Tomas pulls his passenger train both ways. The next two pull one east, and
#: Georgie Porter and Humpty Dumper pull the same two west. Miss Muffler has none. The freight is Anthony Thracite's going east, and
#: Wee Willie Clinker's going west.
LOCOMOTIVES = (TOMAS, JACK_NIMBLE, CONTRARY_MARY, ANTHONY_THRACITE, MISS_MUFFLER, GEORGIE_PORTER, HUMPTY_DUMPER, WEE_WILLIE_CLINKER)
