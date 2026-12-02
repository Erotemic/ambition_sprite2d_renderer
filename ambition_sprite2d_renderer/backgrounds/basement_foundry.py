"""Repeating infrastructure for the basement's foundry complex.

This is scenery, not a picture of a specific casting station. Large vessels,
cranes, and loads belong to independently placed scenery props. Horizontal
members continue off-panel, while the small service bays use different
repetition rates on each depth card. Both direct and mirrored horizontal
repetition are supported by the authored edges (the scrolling runtime
currently alternates mirrored panels).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .artkit import Art, scale

FOUNDRY = {
    'soot': (28, 24, 23), 'brick': (91, 56, 43), 'air': (104, 61, 43),
    'fire': (255, 145, 49), 'hot': (255, 223, 152), 'iron': (40, 35, 33),
    'iron_light': (102, 84, 67),
}


class _Paint:
    """Draw solid material on a normalized-coordinate supersampled card."""

    def __init__(self, art):
        self.art = art
        self.n = art.n - 1
        self.im = Image.new('RGBA', (art.n, art.n))
        self.d = ImageDraw.Draw(self.im)

    def point(self, p):
        return tuple(round(v * self.n) for v in p)

    def px(self, width):
        return max(1, round(width * self.n))

    def rect(self, x0, y0, x1, y1, color, edge=None, width=.001):
        self.d.rectangle((*self.point((x0, y0)), *self.point((x1, y1))),
                         fill=color, outline=edge, width=self.px(width))

    def line(self, points, color, width=.001):
        self.d.line([self.point(p) for p in points], fill=color,
                    width=self.px(width), joint='curve')

    def oval(self, x, y, rx, ry, color, edge=None):
        self.d.ellipse((*self.point((x-rx, y-ry)), *self.point((x+rx, y+ry))),
                       fill=color, outline=edge, width=self.px(.001))

    def rail(self, y, h, color, *, rim=None, shadow=None):
        """An unbroken horizontal member with no end caps at the tile edges."""
        self.rect(-.05, y, 1.05, y+h, color)
        if rim is not None:
            self.line([(-.05, y+.002), (1.05, y+.002)], rim, .002)
        if shadow is not None:
            self.line([(-.05, y+h-.002), (1.05, y+h-.002)], shadow, .002)

    def layer(self):
        out = np.asarray(self.im, dtype=np.float32)
        out[:, :, 3] /= 255.
        return out


def _bay_centres(count):
    """The boundary is a gap between bays, even when the panel is mirrored."""
    return [(i + .5) / count for i in range(count)]


def _finish(art, layer, tag, *, warmth=.10, grain=.75):
    """Diffuse furnace light, periodic soot variation and fine surface grain.

    The horizontal field is periodic (integer spatial frequencies); there is
    no non-wrapping random noise at the edge and no translucent fog surface.
    """
    rng = art.rand(('periodic material', tag))
    waves = np.zeros((1, art.n), np.float32)
    x = art.u[:1, :]
    for k, weight in ((2, .50), (5, .30), (11, .20)):
        waves += weight * np.cos(math.tau*k*x + rng.uniform(0, math.tau))
    soot = (.07 + .045*waves) * (.55 + .45*art.band(.24, .42, 1.2))
    layer[:, :, :3] *= 1. - soot[:, :, None]
    # Warm illumination rises from the casting floor; only existing solid
    # pixels receive it, and its strength does not identify any single bay.
    art.light(layer, art.band(.64, .28, 1.3)*layer[:, :, 3], (209, 117, 53), warmth)
    art.grain(layer, ('foundry grain', tag), grain)
    return layer


def firebrick(art):
    """Low-contrast running-bond firebrick behind all of the service bays."""
    c = _Paint(art)
    rng = art.rand('brickwork')
    mortar = (53, 37, 32)
    c.rect(0, 0, 1, 1, mortar)
    columns = 29
    w, h = 1./columns, .020
    for row in range(50):
        y = row*h
        # A brick that crosses the edge uses the same material at both ends.
        tones = [rng.uniform(.90, 1.10) for _ in range(columns)]
        row_tone = .76 + .24*max(0., 1.-abs(y-.64)/.55)
        for col in range(-1, columns+1):
            x = (col + .5*(row % 2))*w
            tone = scale((103, 68, 51), row_tone*tones[col % columns])
            c.rect(x+.0008, y+.001, x+w-.0008, y+h-.001, tone)
            c.line([(x+.0015, y+.0019), (x+w-.0015, y+.0019)], scale(tone, 1.10), .001)
            c.line([(x+.0015, y+h-.0017), (x+w-.0015, y+h-.0017)], scale(tone, .79), .001)
    # Continuous darker courses provide the large-scale industrial rhythm.
    c.rail(.205, .012, (62, 44, 37), rim=(86, 58, 43), shadow=mortar)
    c.rail(.774, .019, (69, 47, 36), rim=(99, 66, 45), shadow=mortar)
    return _finish(art, c.layer(), 'brick', warmth=.075)


def _fasteners(c, x0, x1, y, count, *, radius=.0017, color=(102, 83, 66)):
    for x in np.linspace(x0, x1, count):
        c.oval(x, y, radius, radius, (43, 36, 32))
        c.oval(x-radius*.22, y-radius*.25, radius*.53, radius*.53, color)


def _vent(c, x, y, half, h, count, *, hot=False):
    """Recessed louvers, with subtle hot slots only near the service floor."""
    c.rect(x-half, y, x+half, y+h, (72, 57, 46), (42, 34, 30))
    c.rect(x-half+.003, y+.004, x+half-.003, y+h-.004, (37, 30, 28))
    for i in range(count):
        yy = y+.006+(i+.5)*(h-.012)/count
        if hot:
            c.line([(x-half+.006, yy+.001), (x+half-.006, yy+.001)], (199, 103, 40), .0032)
        c.line([(x-half+.005, yy-.001), (x+half-.005, yy-.001)], (103, 77, 53), .0022)
    _fasteners(c, x-half+.003, x+half-.003, y+.0025, 2, radius=.0013)


def service_bays(art):
    """A continuous bank of refractory service recesses and wall ducts.

    Small variations describe a long complex without a hero machine. The
    continuous headers and the small fixtures connected to them are on this
    card, not on separately scrolling depth planes.
    """
    c = _Paint(art)
    rng = art.rand('refractory bays')
    count = 7
    for i, x in enumerate(_bay_centres(count)):
        masonry = rng.uniform(.94, 1.06)
        half = .049 + rng.uniform(-.003, .003)
        if i in (0, count-1):
            # Give the publication filter room at both panel edges.
            half = min(half, .043)
        top = .325
        spring = .386
        bottom = .749
        # Refractory lining, with brickwork visible around the openings.
        c.rect(x-half-.007, spring, x+half+.007, bottom, scale((111, 72, 49), masonry))
        c.oval(x, spring, half+.007, spring-top, scale((111, 72, 49), masonry))
        c.rect(x-half, spring, x+half, bottom, (61, 43, 35))
        c.oval(x, spring, half, spring-top-.011, (61, 43, 35))
        c.rect(x-half+.006, spring, x+half-.006, bottom, scale((73, 49, 38), masonry))
        c.oval(x, spring, half-.006, spring-top-.018, scale((73, 49, 38), masonry))
        for j in range(1, 11):
            a = math.pi + j*math.pi/11
            c.line([(x+(half+.007)*math.cos(a), spring+(spring-top)*math.sin(a)),
                    (x+half*math.cos(a), spring+(spring-top-.011)*math.sin(a))], (65, 42, 32), .0015)
        # Firebrick inside the recess. Small plates rather than tall lockers
        # leave substantial stretches of quiet masonry between the fixtures.
        for row in range(14):
            y = spring+.021*row
            c.line([(x-half+.006, y), (x+half-.006, y)], (53, 38, 32), .0011)
            for u in (-.030, .004, .038) if row%2 else (-.014, .020):
                if abs(u) < half-.010:
                    c.line([(x+u,y), (x+u,y+.021)], (56, 40, 33), .001)
        # A bank of heat grates, with warm light seen only through the slots.
        # All bays have the same visual weight; panel types vary quietly.
        kind = rng.randrange(3)
        y = .548 + rng.uniform(-.013, .013)
        hh = (.075, .087, .065)[kind]
        if kind == 2:
            # Split service grille, a second ordinary construction type.
            span = half-.010
            for side in (-1, 1):
                _vent(c, x+side*span*.54, y+.004, span*.44, hh-.004, 4,
                      hot=True)
        else:
            _vent(c, x, y, half-.013, hh, (5,6,4)[kind], hot=True)
        # A dark refractory sill and a layer of heat discoloration above it.
        c.rect(x-half+.003, y+hh+.004, x+half-.003, y+hh+.014, (92, 60, 40), (51, 34, 29))
        # Small wall maintenance access cover above the grate.
        q = x + rng.choice((-.021, .0, .021))
        c.rect(q-.014, .454, q+.014, .481, (82, 62, 46), (51, 39, 31))
        _fasteners(c, q-.009, q+.009, .461, 2, radius=.0014)
        c.line([(q-.007, .471), (q+.007, .471)], (104, 78, 52), .0016)
        # Small descending branch of the continuous overhead duct.
        q = x + .025*rng.choice((-1, 1))
        c.rect(q-.007, .239, q+.007, .435, (71, 54, 42), (46, 34, 29))
        c.line([(q-.003, .253), (q-.003, .432)], (102, 76, 53), .0025)
        c.rect(q-.011, .417, q+.011, .435, (95, 69, 47), (52, 37, 29))
        c.rect(q-.015, .434, q+.015, .449, (71, 53, 41), (48, 35, 29))
    c.rail(.243, .036, (67, 53, 43), rim=(110, 82, 54), shadow=(42, 33, 28))
    c.rail(.250, .008, (92, 69, 50))
    c.rail(.758, .025, (72, 52, 40), rim=(101, 69, 46), shadow=(47, 35, 29))
    for x in _bay_centres(count):
        c.rect(x-.015, .237, x+.015, .284, (84, 65, 49), (46, 36, 29))
        _fasteners(c, x-.009, x+.009, .246, 2)
    # Continuous heat-stained refractory wall base; no individual fire or
    # large lamp that a player could use to identify the tile boundary.
    c.rail(.713, .020, (80, 48, 32), rim=(121, 69, 37), shadow=(49, 34, 28))
    return _finish(art, c.layer(), 'refractory', warmth=.22)


def steel_framing(art):
    """Repetitive steel framing, cable trunking and insulated service mains."""
    c = _Paint(art)
    # Five slender I-columns span the card vertically, so they do not look
    # suspended at a low camera angle. Their foundation is out of the view.
    for x in _bay_centres(5):
        c.rect(x-.009, -.02, x+.009, 1.02, (41, 36, 34))
        c.rect(x-.006, -.02, x+.006, 1.02, (60, 52, 46))
        c.line([(x-.004, -.02), (x-.004, 1.02)], (85, 69, 53), .0017)
        c.line([(x+.004, -.02), (x+.004, 1.02)], (33, 29, 28), .0018)
        for y in (.286, .626, .805):
            c.rect(x-.016, y, x+.016, y+.012, (67, 54, 43), (38, 31, 29))
            _fasteners(c, x-.011, x+.011, y+.007, 3, radius=.0015)
        # No diagonal crosses the character's main play band.
        for side in (-1, 1):
            c.line([(x, .328), (x+side*.036, .272)], (35, 30, 28), .008)
            c.line([(x, .328), (x+side*.036, .272)], (66, 55, 45), .0038)
    c.rail(.263, .019, (53, 45, 39), rim=(91, 73, 54), shadow=(31, 28, 27))
    c.rail(.322, .012, (46, 40, 35), rim=(78, 63, 47), shadow=(29, 26, 25))
    # Two continuous insulated pipes, with staggered couplings and supports.
    # Uniform size at the ends allows either kind of tiling.
    for y, h, color in ((.626, .024, (64, 52, 42)), (.674, .014, (56, 46, 39))):
        c.rail(y-.003, h+.006, (34, 29, 27))
        c.rail(y, h, color, rim=(95, 72, 50), shadow=(40, 32, 28))
        c.rail(y+h*.28, h*.14, scale(color, 1.18))
    for x in _bay_centres(11):
        for y, h in ((.626, .024), (.674, .014)):
            c.rect(x-.005, y-.005, x+.005, y+h+.005, (78, 62, 46), (37, 31, 28))
            c.line([(x-.002, y-.002), (x-.002, y+h+.002)], (108, 79, 53), .0016)
    return _finish(art, c.layer(), 'steel', warmth=.09)


def foreground(art):
    """Sparse edge framing, not hanging landmarks or an atmosphere veil."""
    c = _Paint(art)
    c.rail(.305, .017, (33, 29, 27), rim=(57, 47, 39), shadow=(23, 22, 21))
    # Small brackets repeat as infrastructure and stay out of the play band.
    for x in _bay_centres(5):
        c.rect(x-.012, .295, x+.012, .344, (39, 33, 29), (24, 23, 22))
        c.rect(x-.007, .301, x+.007, .339, (57, 46, 37))
        _fasteners(c, x-.007, x+.007, .336, 2, radius=.002, color=(77, 61, 46))
    return c.layer()


def furnace_recesses(art: Art) -> np.ndarray:
    """A varied bank of ordinary fireboxes, air intakes and inspection bays.

    Connected ducts and their fixtures live on this card. No centerpiece
    machine recurs at each tile. Closed and open sections alternate irregularly.
    """
    c=_Paint(art)
    rng=art.rand('unequal furnace bays')
    iron=(59,45,36); edge=(41,31,26); rim=(113,76,49)
    # Uneven, modest-width equipment recesses. A quieter wall gap separates
    # two groups, and the equipment floor continues beyond the panel.
    for x,half,top,kind in ((.101,.057,.395,0),(.242,.046,.488,1),
                            (.392,.080,.343,2),(.608,.047,.464,1),
                            (.735,.064,.390,0),(.886,.050,.432,2)):
        spring=top+.075
        col=scale((115,76,52),rng.uniform(.92,1.08))
        if kind==0:
            c.oval(x,spring,half+.009,.085,col,edge)
            c.rect(x-half-.009,spring,x+half+.009,.754,col,edge)
            c.oval(x,spring,half,.070,(61,42,33),edge)
            c.rect(x-half,spring,x+half,.744,(61,42,33),edge)
            for a in np.linspace(math.pi,math.tau,15):
                c.line([(x+(half+.009)*math.cos(a),spring+.085*math.sin(a)),
                        (x+half*math.cos(a),spring+.070*math.sin(a))],edge,.0014)
        elif kind==1:
            c.rect(x-half-.006,top,x+half+.006,.752,col,edge)
            c.rect(x-half,top+.012,x+half,.742,(61,43,35),edge)
        else:
            # Square, reinforced steel furnace hood, instead of another arch.
            c.rect(x-half-.007,top,x+half+.007,.751,(90,60,42),edge)
            c.rect(x-half+.004,top+.014,x+half-.004,.740,(53,40,34),edge)
            c.rect(x-half-.002,top+.015,x+half+.002,top+.040,(106,72,47),edge)
            for side in (-1,1):
                xx=x+side*half*.90
                c.rect(xx-.004,top+.037,xx+.004,.737,(80,60,45),edge)
            _fasteners(c,x-half*.80,x+half*.80,top+.028,5,radius=.0018)
        # Brick courses around the equipment, no individual molten stream.
        for yy in np.arange(spring,.74,.026):
            c.line([(x-half,yy),(x+half,yy)],(49,35,30),.0013)
        # Air and heat branches terminate on the visible common header.
        bx=x+(half*.43 if kind==2 else -half*.37)
        c.rect(bx-.008,.279,bx+.008,top+.040,iron,edge)
        c.line([(bx-.004,.281),(bx-.004,top+.040)],rim,.0022)
        for yy in (.291,top+.020):
            c.rect(bx-.012,yy,bx+.012,yy+.009,(85,62,44),edge)
        if kind==0:
            # Twin low fire doors with small hot inspection slots.
            for side in (-1,1):
                cx=x+side*half*.46
                c.rect(cx-half*.38,.515,cx+half*.38,.688,(96,62,42),edge)
                c.rect(cx-half*.32,.525,cx+half*.32,.576,(35,29,26))
                c.rect(cx-half*.27,.535,cx+half*.27,.565,(210,106,42))
                c.rect(cx-half*.23,.551,cx+half*.23,.563,(244,158,66))
                c.line([(cx-half*.25,.605),(cx+half*.24,.605)],rim,.003)
                for yy in (.522,.680):
                    _fasteners(c,cx-half*.30,cx+half*.30,yy,2,radius=.0017)
        elif kind==1:
            # Cool shuttered inspection access and louvers.
            _vent(c,x,.535,half*.74,.105,7)
            c.rect(x-half*.62,.652,x+half*.62,.712,(82,62,45),edge)
            _fasteners(c,x-half*.43,x+half*.43,.666,2)
        else:
            # Broad bank of split intakes with a reinforced ash-access door.
            _vent(c,x,.435,half*.78,.067,5)
            c.rect(x-half*.78,.520,x+half*.78,.697,(92,64,46),edge)
            c.rect(x-half*.66,.532,x+half*.66,.602,(30,27,24),edge)
            c.rect(x-half*.58,.541,x+half*.58,.587,(164,71,29))
            for j in range(4):
                yy=.543+.010*j
                c.rect(x-half*.54,yy,x+half*.54,yy+.004, (227,125+8*j,46))
            for xx in (x-half*.30,x+half*.30):
                c.rect(xx-.002,.535,xx+.002,.599,(59,40,31))
            c.line([(x,.616),(x,.687)],edge,.002)
            _fasteners(c,x-half*.62,x+half*.62,.628,4)
        c.rect(x-half-.005,.721,x+half+.005,.747,(86,59,39),edge)
    c.rail(.266,.026,iron,rim=rim,shadow=edge)
    c.rail(.754,.021,(70,49,36),rim=(101,66,43),shadow=edge)
    layer=c.layer()
    for x,y,r in ((.101,.555,.14),(.392,.563,.18),(.735,.555,.15),(.886,.563,.13)):
        art.light(layer,art.spot(x,y,r,1.8,squash=.65)*layer[:,:,3],(230,111,40),.23)
    return _finish(art,layer,'varied furnace recesses',warmth=.14)


def pipe_galleries(art: Art) -> np.ndarray:
    """Open-web steelwork with quiet spans and grouped service conduits."""
    c=_Paint(art)
    dark=(37,31,28); steel=(62,51,42); rim=(102,77,54)
    # A continuous upper truss, with supports spanning all the way down.
    c.rail(.246,.020,steel,rim=rim,shadow=dark)
    c.rail(.333,.012,steel,rim=rim,shadow=dark)
    for x in (.074,.288,.555,.830,.944):
        c.rect(x-.009,-.02,x+.009,1.02,dark)
        c.rect(x-.005,-.02,x+.005,1.02,steel)
        c.line([(x-.003,0),(x-.003,1)],rim,.0018)
        c.rect(x-.016,.326,x+.016,.350,steel,dark)
        _fasteners(c,x-.011,x+.011,.339,3,radius=.0014)
    for a,b in ((.074,.288),(.288,.555),(.555,.830),(.830,.944)):
        count=max(2,round((b-a)/.060))
        for i in range(count):
            x=a+(b-a)*i/count;y=a+(b-a)*(i+1)/count
            pts=[(x,.334),((x+y)*.5,.266),(y,.334)]
            c.line(pts,dark,.008)
            c.line(pts,steel,.0038)
    # Pipes run on their own support system. One thin supply and a lower
    # insulated return; the visible branches return out of view.
    for y,h in ((.681,.020),(.724,.032)):
        c.rail(y-.003,h+.006,dark)
        c.rail(y,h,steel,rim=rim,shadow=dark)
        for x in (.073,.174,.330,.465,.584,.751,.914):
            c.rect(x-.006,y-.006,x+.006,y+h+.006,(83,65,48),dark)
            c.line([(x-.003,y-.003),(x-.003,y+h+.003)],rim,.0015)
    for x,y,h in ((.174,.681,.020),(.465,.724,.032),(.751,.681,.020)):
        c.rect(x-.006,y+h,x+.006,1.02,steel,dark)
        c.rect(x-.012,y+h-.008,x+.012,y+h+.006,steel,dark)
    return _finish(art,c.layer(),'pipe galleries',warmth=.075)
