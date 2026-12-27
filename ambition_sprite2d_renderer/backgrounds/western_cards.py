"""Independent Frontier scenery cards for room backdrop recipes.

Keep the existing Frontier town, railway and smelter scenes unchanged. Reuse
sandstone, settlement and gas-giant geometry where appropriate. The planet
belongs to the optional sky card; use the disc-free sky on long scrolling runs.
All fixtures and their supporting terrain share a depth card.
"""
from __future__ import annotations

import math
import numpy as np

from .artkit import mix, scale, smoothstep
from .forest_grove import _profile
from ..authoring import western_toon as west
from .frontier_landscape import _Paint, _rock, _building
from .frontier_smelter import _lattice, _slag_heap

AIR = (225, 193, 157)
SAND = (184, 137, 98)
RUST = (152, 94, 68)
DARK = (105, 74, 60)
BUFF = (221, 176, 122)
SAGE = (104, 113, 79)
WOOD = (121, 88, 64)
IRON = (91, 89, 86)


def _sky(art, planet, land=False):
    """A clean turquoise sky that goes to butter and coral at the horizon, with
    long flat clouds. The two sides of the panel are the same."""
    n = 1000.0
    p = west.Toon(west.blend(west.INK, west.TURQUOISE, .52), (96, 120, 170), (255, 255, 246), "sky")
    p.fill(west.box(0, 0, n, n), p.fall((22, 128, 166), (38, 158, 180), (92, 194, 190), (176, 222, 190), (255, 226, 160), (255, 190, 134), (250, 150, 118), (236, 126, 110)))
    # Bands of warm dust with hard edges, as a poster has them.
    for k, (y, tone, a) in enumerate(((520, (255, 238, 190), .5), (566, (255, 212, 150), .55), (612, (255, 184, 134), .5))):
        crest = [(x, y + (9 + 3 * k) * math.sin(x * math.tau / n + 1.7 * k) + 5 * math.sin(3 * x * math.tau / n + k)) for x in range(0, 1001, 20)]
        p.fill(west.poly(crest + [(n, n), (0, n)]), tone, a)
    if planet:
        west.planet(p, 700, 300, 74, 5.2)
        for x, y, r in ((236, 196, 17), (322, 268, 9)):
            p.shape(west.oval(x, y, r), (255, 238, 206), 3.2, (r * .5, r * .2), 1.4)
        _far_belt(p)
    for x, y, w, seed in ((150, 392, 210, 1), (470, 176, 170, 2), (430, 452, 260, 3), (868, 470, 180, 4), (904, 150, 130, 5)):
        west.cloud(p, x, y, w, seed, 2.8)
    if land:
        # Far mesas, pale with distance.
        far = west.Toon(west.blend(west.INK, (250, 190, 170), .5), west.blend(west.COOL, (250, 190, 170), .4), west.WARM, "land")
        beds = tuple((west.blend(tone, (255, 206, 170), .45), share) for tone, share in west.SANDSTONE)
        for k, (x, w, top) in enumerate(((60, 250, 470), (380, 150, 500), (590, 270, 486), (905, 90, 520))):
            west.rock(far, [(x, 640), (x + w * .1, 600), (x + w * .16, top + 26), (x + w * .24, top), (x + w * .72, top + 4), (x + w * .8, top + 34), (x + w * .92, 604), (x + w, 640)], 700, 77 + k, beds, 2.6)
        p.out += far.out
        p.fill(west.box(0, 636, n, n), (238, 132, 104))
        p.line(f"M 0,636 H {n}", 2.4, west.blend(west.INK, (250, 190, 170), .4))
    layer = np.asarray(p.image(0, 0, n, n, (art.n, art.n)), np.float32).copy()
    layer[:, :, 3] = 1.0
    return layer


def _far_belt(p):
    """The High Belt (`targets/props/frontier_high_belt.py`) from the ground: a
    thin line of iron with its lamps, across all of the sky. It is as low as it
    can be and still go over the towns, for a view on the rails to show it. Its two ends join."""
    at = lambda x: 264 - 22 * math.cos((x - 500) * math.tau / 1000)
    row = west.poly([(x, at(x)) for x in range(0, 1001, 10)])[:-2]
    p.line(row, 7.5, west.blend(west.INK, west.TURQUOISE, .35))
    p.line(row, 3.6, (226, 206, 214))
    for x in range(25, 1000, 50):
        p.line(f"M {x},{at(x)} v 7", 2.0, west.blend(west.INK, west.TURQUOISE, .35))
        p.fill(west.oval(x, at(x) + 8, 2.6), (255, 236, 160))


def frontier_orbit_sky(art):
    """The sky from the High Belt: night above the air, with the giant near."""
    n = 1000.0
    p = west.Toon(west.INK, (52, 26, 84), (255, 246, 226), "orbit")
    p.fill(west.box(0, 0, n, n), p.fall((22, 14, 52), (30, 20, 70), (44, 30, 94), (66, 42, 118), (96, 58, 136)))
    rng = np.random.default_rng(1909)
    for k in range(210):
        x, y = rng.uniform(8, 992), rng.uniform(4, 800)
        r = rng.uniform(.9, 1.7) if k % 9 else rng.uniform(2.0, 2.9)
        tone = [(255, 246, 220), (186, 226, 240), (255, 196, 190)][k % 3]
        p.fill(west.oval(x, y, r), tone, .55 + .45 * rng.random())
        if k % 27 == 0:
            p.fill(west.poly([(x, y - r * 6), (x + r, y - r), (x + r * 6, y), (x + r, y + r), (x, y + r * 6), (x - r, y + r), (x - r * 6, y), (x - r, y - r)]), tone)
    west.planet(p, 690, 330, 104, 5.6)
    for x, y, r in ((214, 250, 24), (318, 356, 11)):
        p.shape(west.oval(x, y, r), (255, 238, 206), 3.6, (r * .5, r * .2), 1.6)
    p.shape(west.oval(208, 244, 5), (226, 196, 180), 1.6, 0, 0)
    layer = np.asarray(p.image(0, 0, n, n, (art.n, art.n)), np.float32).copy()
    layer[:, :, 3] = 1.0
    return layer


def frontier_orbit_land(art):
    """The planet under the High Belt: its edge, its air, and the desert from
    above. The two sides of the panel join."""
    n = 1000.0
    p = west.Toon(west.INK, west.COOL, west.WARM, "land")

    def edge(up, amp=1.0):
        return [(x, 646 - up + 15 * amp * (1 - math.cos((x - 500) * math.tau / n))) for x in range(0, 1001, 20)]

    def fill(up, tone, a=1.0, amp=1.0):
        p.fill(west.poly(edge(up, amp) + [(n, n), (0, n)]), tone, a)
    for up, tone, a in ((58, (70, 150, 190), .22), (38, (92, 194, 200), .35), (21, (176, 230, 206), .55), (9, (255, 240, 196), .9)):
        fill(up, tone, a)
    fill(0, west.CORAL)
    p.line(west.poly(edge(0))[:-2], 4.4)
    # Belts of desert. Each is nearer than the one over it, so it is wider.
    for k, (down, tone) in enumerate(((16, west.CREAM), (34, west.ROSE), (62, west.CORAL), (104, west.SAND), (150, west.CORAL), (214, west.ROSE), (290, west.PLUM))):
        row = [(x, y + down + (3 + 2.4 * k) * math.sin(x * math.tau * (2 + k % 2) / n + 1.3 * k)) for x, y in edge(0, 1 - .12 * k)]
        p.fill(west.poly(row + [(n, n), (0, n)]), tone)
        if k:
            p.line(west.poly(row)[:-2], 2.2, west.blend(tone, west.COOL, .55))
    # Salt pans, a canyon and its branches, and craters, all flat with distance.
    for x, y, w, h in ((180, 700, 62, 7), (610, 688, 48, 5), (800, 760, 90, 13)):
        p.shape(west.oval(x, y, w, h), west.SALT, 2.6, 0, (0, 2))
    # Its two walls, further apart as it comes nearer.
    run = [(330, 672), (366, 684), (350, 698), (412, 716), (398, 738), (486, 766), (462, 804), (580, 850), (560, 920)]
    wide = [2, 4, 5, 8, 10, 14, 19, 26, 34]
    walls = [(x - w, y) for (x, y), w in zip(run, wide)] + [(x + w, y + w * .3) for (x, y), w in reversed(list(zip(run, wide)))]
    p.shape(west.poly(walls), west.PLUM, 3.4, 0, (3, 0))
    for x, y, r in ((90, 760, 20), (700, 716, 12), (884, 706, 9), (250, 800, 26)):
        p.shape(west.oval(x, y, r, r * .3), west.blend(west.CORAL, west.COOL, .35), 2.6, 0, (0, 2.4))
    for x, y, w, seed in ((560, 662, 130, 11), (120, 676, 110, 12), (880, 684, 120, 13), (300, 738, 200, 14), (720, 800, 230, 15)):
        west.cloud(p, x, y, w, seed, 2.4)
    return np.asarray(p.image(0, 0, n, n, (art.n, art.n)), np.float32).copy()


def frontier_planet_sky(art):
    return _sky(art, True)


def frontier_open_sky(art):
    return _sky(art, False)


def western_day(scene):
    """`scene` of the Frontier under this sky, with its colours in the look of
    `authoring.western_toon`."""
    def run(layer_key, art):
        if layer_key == "sky":
            return _sky(art, True, land=True)
        return graded(lambda art: scene(layer_key, art))(art)
    return run


def graded(card):
    """A card with its colours in the look of `authoring.western_toon`."""
    def run(art):
        layer = card(art).copy()
        layer[..., :3] = west.grade(layer[..., :3])
        return layer
    return run


def _surface(b, base, amp, phase, colors):
    """Land with level, identical shoulders at either edge of the panel."""
    def surface(x):
        return _profile(np.clip((x-.028)/.944,0.,1.),base,amp,phase)
    xs = np.linspace(0.,1.,401)
    crest = list(zip(xs,surface(xs)))
    b.poly(crest+[(1,1.02),(0,1.02)],colors[0])
    for depth,color in zip((.022,.055,.12),colors[1:]):
        b.poly([(x,y+depth) for x,y in crest]+[(1,1.02),(0,1.02)],color)
    return surface


def _finish(art, b):
    layer=art.blank()
    b.put(layer)
    return layer


def _broken_ridge(b,rng,x,w,top,foot,base,light,dark,*,spire=False):
    """An irregular sedimentary escarpment with connected cap and talus faces."""
    h=foot-top
    if spire:
        profile=[(0,1),(.12,.76),(.24,.50),(.32,.17),(.43,.13),(.47,.02),
                 (.58,0),(.66,.16),(.72,.19),(.76,.60),(.88,.80),(1,1)]
    else:
        profile=[(0,1),(.07,.73),(.12,.63),(.18,.39),(.25,.36),(.27,.17),
                 (.39,.10),(.48,.11),(.52,0),(.69,.04),(.75,.19),(.84,.25),
                 (.88,.55),(.94,.68),(1,1)]
    cap=[(x+w*u,top+h*v) for u,v in profile]
    b.poly(cap+[(x+w,foot+.012),(x,foot+.012)],base)
    # Each rib is an attached rock face; bedding follows the cap and ends at
    # the fracture rather than making horizontal stripes across empty air.
    for i, (a,z) in enumerate(zip(cap,cap[1:])):
        ax,ay=a;zx,zy=z
        left=x+w*(profile[i][0]*.77+.115)
        right=x+w*(profile[i+1][0]*.77+.115)
        c=mix(base,light,rng.uniform(.07,.36)) if i%3 else mix(base,dark,rng.uniform(.12,.38))
        a2=(left,foot-.01);z2=(right,foot-.01)
        b.poly([a,z,z2,a2],c)
        for j,f in enumerate((.17,.32,.49,.64,.81)):
            y1=ay+(a2[1]-ay)*f; y2=zy+(z2[1]-zy)*f
            x1=ax+(left-ax)*f; x2=zx+(right-zx)*f
            thickness=h*(.018 if j%2 else .032)
            b.poly([(x1,y1),(x2,y2),(x2,y2+thickness),(x1,y1+thickness)],
                   mix(c,light,.33) if j%2==0 else mix(c,dark,.29))
        if i>1 and i<len(cap)-3:
            b.line([a,(ax+(left-ax)*.52,ay+(foot-ay)*.48),a2],.0013,mix(c,dark,.41))
    b.line(cap[2:-2],.0019,mix(base,light,.65))
    for i in range(1,7):
        u=x+w*i/7; spread=w*rng.uniform(.10,.17);peak=foot-h*rng.uniform(.06,.17)
        c=mix(base,light,rng.uniform(.11,.38))
        b.poly([(u-spread,foot+.008),(u-spread*.35,peak+.018),(u,peak),
                (u+spread*.3,peak+.012),(u+spread,foot+.009)],c)
        b.poly([(u,peak),(u+spread*.3,peak+.012),(u+spread,foot+.009),(u,foot+.008)],mix(c,dark,.27))


def _ridge(art, *, mesas):
    b=_Paint(art)
    rng=art.rand('sandstone ridges')
    base=mix(RUST,AIR,.47); light=mix(BUFF,AIR,.39); dark=mix(DARK,AIR,.46)
    # Low, connected badlands behind isolated cap-rock formations.
    _surface(b,.601,.037 if mesas else .052,1.3,
             [mix(base,light,.28),base,mix(base,dark,.16),mix(base,dark,.28)])
    forms=([(.079,.25,.424,.647),(.398,.078,.496,.646),(.55,.30,.455,.65),(.895,.056,.535,.65)]
           if mesas else [(.067,.115,.558,.655),(.25,.20,.534,.655),(.53,.15,.575,.664),(.76,.17,.549,.66)])
    for i,(x,w,top,foot) in enumerate(forms):
        if mesas and i==0:
            _rock(b,rng,x,w,top,foot,base,light,dark)
        else:
            _broken_ridge(b,rng,x,w,top,foot,base,light,dark,spire=i in (1,3) and mesas)
    # Discontinuous alluvial fans on the same plane as their rock source.
    for x,w,h in ((.16,.12,.044),(.47,.09,.028),(.69,.15,.048),(.88,.07,.035)):
        foot=.683
        c=mix(base,light,.23)
        b.poly([(x-w*.5,foot),(x-w*.17,foot-h*.56),(x,foot-h),
                (x+w*.23,foot-h*.38),(x+w*.5,foot)],c)
        b.poly([(x,foot-h),(x+w*.23,foot-h*.38),(x+w*.5,foot),
                (x+w*.08,foot)],mix(c,dark,.25))
    return _finish(art,b)


def frontier_mesa_country(art):
    return _ridge(art,mesas=True)


def frontier_badland_ridges(art):
    return _ridge(art,mesas=False)


def _stone(b,rng,x,y,w,h,color):
    p=[(x-w*.52,y-h*.13),(x-w*.39,y-h*.70),(x-w*.14,y-h),
       (x+w*.24,y-h*rng.uniform(.73,.93)),(x+w*.46,y-h*.47),(x+w*.52,y),
       (x-w*.24,y+h*.04)]
    b.poly(p,color)
    k=(x+w*.03,y-h*.49)
    b.poly([p[1],p[2],p[3],k],mix(color,BUFF,.32))
    b.poly([p[3],p[4],p[5],k],mix(color,DARK,.47))
    b.line([p[1],k,p[5]],.0009,mix(color,DARK,.30))


def _scrub(b,rng,x,y,h,color,*,grass=False):
    """Tapered blades or a woody desert shrub with compact leaf clusters."""
    for i in range(11 if grass else 7):
        t=rng.uniform(-1,1)
        length=h*rng.uniform(.38,1.)
        dx=t*h*.72
        root=(x+t*h*.12,y)
        elbow=(x+dx*.47,y-length*.53)
        tip=(x+dx,y-length)
        if grass:
            b.poly([(root[0]-h*.028,root[1]),(root[0]+h*.026,root[1]),
                    (elbow[0]+h*.024,elbow[1]),tip,(elbow[0]-h*.032,elbow[1])],
                   scale(color,rng.uniform(.77,1.17)))
        else:
            b.line([root,elbow,tip],max(.0008,h*.038),mix(color,DARK,.22))
            for a in (.54,.78,1.):
                xx=elbow[0]+(tip[0]-elbow[0])*a
                yy=elbow[1]+(tip[1]-elbow[1])*a
                b.oval(xx,yy,h*.105,h*.048,scale(color,rng.uniform(.84,1.17)))


def _plain(art,b,rng,base=.676,amp=.027):
    surface=_surface(b,base,amp,2.5,[SAND,(176,129,89),(164,113,77),(146,97,69)])
    for a,z,d in ((.06,.27,.033),(.34,.63,.072),(.73,.94,.024),(.11,.45,.119),(.54,.90,.137)):
        xs=np.linspace(a,z,29)
        crest=[(x,surface(x)+d+.008*math.sin(math.pi*i/28)) for i,x in enumerate(xs)]
        b.poly(crest+[(x,y+.016+.013*math.sin(math.pi*i/28)) for i,(x,y) in reversed(list(enumerate(crest)))],
               mix(SAND,BUFF,rng.uniform(.15,.40)))
    for i in range(63):
        x=rng.uniform(.024,.976);y=surface(x)+rng.uniform(.006,.115)
        w=rng.uniform(.003,.016)
        _stone(b,rng,x,y,w,w*rng.uniform(.21,.51),mix(RUST,SAND,rng.uniform(.21,.68)))
    return surface


def frontier_sagebrush_flats(art):
    b=_Paint(art);rng=art.rand('sagebrush flats');surface=_plain(art,b,rng,.634,.025)
    for a,z,n in ((.067,.24,6),(.36,.49,4),(.63,.91,9)):
        for i in range(n):
            x=a+(z-a)*(i+.5+rng.uniform(-.3,.3))/n
            y=surface(x)+rng.uniform(.005,.046)
            _scrub(b,rng,x,y,rng.uniform(.018,.043),SAGE,grass=i%3==0)
    return _finish(art,b)


def frontier_canyon_shelves(art):
    b=_Paint(art);rng=art.rand('canyon ledges')
    surface=_plain(art,b,rng,.692,.026)
    # Tall, staggered cliffs with narrower openings between formations.
    for i,(x,w,t,f) in enumerate(((.070,.21,.500,.698),(.36,.12,.559,.69),(.55,.30,.475,.70))):
        _broken_ridge(b,rng,x,w,t,f,RUST,BUFF,DARK,spire=i==1)
    for x,y,w,h in ((.12,.716,.08,.051),(.32,.705,.055,.045),(.52,.722,.075,.046),(.83,.721,.105,.057)):
        _stone(b,rng,x,y,w,h,mix(RUST,SAND,.23))
    for x in (.09,.26,.43,.52,.71,.91):
        _scrub(b,rng,x,surface(x)+.045,.025,SAGE,grass=True)
    return _finish(art,b)


def _pole(b,x,top,foot):
    b.poly([(x-.004,top),(x+.003,top),(x+.006,foot),(x-.006,foot)],WOOD)
    b.line([(x-.002,top),(x-.004,foot)],.0017,mix(WOOD,BUFF,.48))
    b.line([(x-.027,top+.014),(x+.027,top+.014)],.005,DARK)
    for side in (-1,1):
        xx=x+side*.018
        b.line([(x,top+.038),(xx,top+.014)],.0026,DARK)
        b.oval(xx,top+.009,.0039,.004,mix(SAGE,AIR,.33))


def frontier_rail_corridor(art):
    """Continuous background railway: rails, ballast, ties and telegraph."""
    b=_Paint(art);rng=art.rand('rail corridor');surface=_plain(art,b,rng,.663,.019)
    # Flat side elevation of a raised parallel line, not a forced perspective.
    b.rect(-.01,.665,1.01,.697,(151,112,91))
    b.rect(-.01,.677,1.01,.689,(133,111,96))
    for i in range(37):
        x=.024+i*.0264
        b.rect(x-.006,.662,x+.006,.677,WOOD)
        b.rect(x-.006,.662,x+.006,.665,mix(WOOD,BUFF,.36))
        b.oval(x,.665,.0014,.0014,IRON)
    for y in (.657,.671):
        b.rect(-.01,y,1.01,y+.005,IRON)
        b.rect(-.01,y,1.01,y+.0017,(177,165,143))
    for i in range(97):
        x=rng.uniform(.025,.975);y=rng.uniform(.683,.694)
        _stone(b,rng,x,y,rng.uniform(.003,.009),.003,mix(IRON,SAND,rng.uniform(.10,.58)))
    poles=(.12,.40,.67,.88);top=.511
    for offset,sag in ((-.018,.015),(.018,.024)):
        points=[0.]+[x+offset for x in poles]+[1.]
        for i,(a,z) in enumerate(zip(points,points[1:])):
            curve=[]
            for j in range(41):
                t=j/40
                q=(1-t*t) if i==0 else (2*t-t*t) if i==len(points)-2 else 4*t*(1-t)
                curve.append((a+(z-a)*t,top+.009+sag*q))
            b.line(curve,.0013,DARK)
    for x in poles:
        _pole(b,x,top,surface(x)+.018)
    return _finish(art,b)


def frontier_siding_houses(art):
    b=_Paint(art);rng=art.rand('siding houses');surface=_plain(art,b,rng,.678,.023)
    for x,w,h,kind,color in ((.055,.11,.091,'gable',(171,136,98)),(.19,.087,.115,'step',(155,109,86)),
                             (.43,.12,.099,'gable',(179,151,115)),(.595,.075,.073,'flat',(141,126,109)),
                             (.78,.115,.118,'step',(159,121,89))):
        y=surface(x+w*.5)+.009
        _building(b,rng,x,w,y,h,kind,color)
        b.rect(x-.005,y-.005,x+w*1.23,y+.009,mix(color,DARK,.32))
    for x in (.34,.73):
        _scrub(b,rng,x,surface(x)+.019,.031,SAGE,grass=True)
    return _finish(art,b)


def _headframe(b,x,y,h,w):
    top=y-h
    for side in (-1,1):
        b.line([(x+side*w*.27,top),(x+side*w*.52,y)],.008,WOOD)
        b.line([(x+side*w*.27-.0015,top),(x+side*w*.52-.0015,y)],.002,BUFF)
    for i in range(4):
        a=top+h*i/4;z=top+h*(i+1)/4
        r=w*(.27+.25*i/4);s=w*(.27+.25*(i+1)/4)
        b.line([(x-r,a),(x+r,a)],.005,IRON)
        b.line([(x-r,a),(x+s,z)],.0035,IRON)
        b.line([(x+r,a),(x-s,z)],.0035,IRON)
    b.rect(x-w*.39,top-.004,x+w*.39,top+.008,IRON)
    b.oval(x,top-.011,w*.22,w*.22,DARK)
    b.oval(x,top-.011,w*.16,w*.16,SAND)
    for i in range(6):
        a=i*math.tau/6
        b.line([(x,top-.011),(x+w*.16*math.cos(a),top-.011+w*.16*math.sin(a))],.0028,IRON)
    b.oval(x,top-.011,.004,.004,WOOD)
    b.line([(x-w*.16,top-.012),(x-w*.16,y-.008)],.0015,DARK)
    b.rect(x-w*.60,y-.009,x+w*.60,y+.004,DARK)


def frontier_mine_yards(art):
    b=_Paint(art);rng=art.rand('mine yards');surface=_plain(art,b,rng,.683,.020)
    for x,w,h in ((.07,.17,.059),(.57,.19,.083),(.78,.15,.046)):
        _slag_heap(b,rng,x,w,surface(x+w*.5)+.012,h)
    for x,h,w in ((.30,.192,.082),(.72,.127,.059)):
        y=surface(x)+.012
        _headframe(b,x,y,h,w)
        _lattice(b,x+w*.45,x+w*1.25,y-h*.36,y,3,width=.004)
        b.poly([(x+w*.40,y-h*.36),(x+w*1.29,y-h*.36),(x+w*1.17,y-h*.29),
                (x+w*.47,y-h*.29)],IRON)
        b.line([(x+w*.40,y-h*.36),(x+w*1.29,y-h*.36)],.002,BUFF)
    _building(b,rng,.433,.106,surface(.49)+.01,.067,'gable',(139,114,95))
    return _finish(art,b)


def frontier_scrub_edge(art):
    b=_Paint(art);rng=art.rand('foreground dry brush')
    for x,y,h in ((.115,.654,.064),(.37,.663,.051),(.67,.655,.066),(.87,.669,.056)):
        _scrub(b,rng,x,y,h,(80,87,64),grass=True)
        _stone(b,rng,x+.028,y,.044,.025,(104,79,60))
    return _finish(art,b)


def frontier_capital_skyline(art):
    """Draw the stacked roofs, chimneys, and rail viaduct behind the streets."""
    from ._scenery_canvas import SceneryCanvas

    c = SceneryCanvas(art)
    rng = art.rand("western capital skyline")
    for layer, (base, light, dark, foot, scale_y) in enumerate((
        ((155, 123, 116), (192, 154, 133), (135, 109, 109), .67, .112),
        ((128, 102, 103), (173, 126, 110), (104, 89, 97), .84, .15),
    )):
        for i in range(22):
            x = i * .05 - .025 + rng.uniform(-.012, .014)
            w = rng.uniform(.030, .071)
            roof = foot - rng.uniform(.5, 1.45) * scale_y
            step = rng.uniform(.009, .024)
            c.rect(x, roof, x + w, foot, base)
            c.rect(x + .74 * w, roof, x + w, foot, dark)
            c.poly([(x - .004, roof), (x + step / 2, roof - step),
                    (x + w - step / 2, roof - step), (x + w + .004, roof)], light)
            for r, y in enumerate(np.arange(roof + .018, foot - .012, .028)):
                for j in range(1, 4):
                    xx = x + j * w / 5
                    col = (206, 160, 113) if (i + 2 * j + 3 * r) % 7 == 0 else dark
                    c.rect(xx, y, xx + w / 10, y + .008, col)
                c.line([(x, y + .016), (x + w, y + .016)], dark, .001)
            if (i + layer) % 4 == 0:
                height = step * (2 if i % 3 else 4)
                c.rect(x + w * .62, roof - height - step, x + w * .75, roof - step, dark)
                c.rect(x + w * .60, roof - height - step, x + w * .78, roof - height - step + .008, light)
    c.rect(0., .85, 1., 1., (116, 88, 91))
    for i in range(13):
        x = i * .082
        c.poly([(x, .99), (x + .010, .805), (x + .024, .805),
                (x + .036, .99)], (110, 99, 102))
        c.line([(x + .019, .827), (x + .082, .918)], (124, 101, 101), .004)
    c.rect(0., .790, 1., .823, (144, 114, 107))
    c.rect(0., .791, 1., .797, (169, 135, 116))
    layer = c.layer()
    art.grain(layer, "western capital roofs", .42)
    return layer
