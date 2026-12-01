"""Draw the mine equipment and exposed mineral deposits."""
from math import cos, pi, sin

from ._district_props import Piece, targets
from .barrow_masonry import rect, ring, wheel
from .fantasy_country_props import line, oval, polygon

INK = (31, 39, 42)
STEEL = (69, 91, 94)
LIGHT = (128, 153, 150)
RUST = (128, 76, 46)
OCHRE = (191, 133, 59)
LAMP = (248, 212, 131)
ROCK = (49, 61, 66)


def beam(c, a, b, w=10, colour=STEEL):
    line(c, [a, b], w + 3, INK)
    line(c, [a, b], w, colour)
    line(c, [(a[0] - 2, a[1] - 1), (b[0] - 2, b[1] - 1)], 1.5, LIGHT)


def rivets(c, points):
    for x, y in points:
        oval(c, x, y, 2.4, 2.4, INK)
        oval(c, x - 0.7, y - 0.8, 0.9, 0.9, LIGHT)


def headframe(c, _):
    # The two braced legs support the bearing deck at its original height.
    for a, b in (((34, 282), (99, 51)), ((286, 282), (221, 51)),
                 ((66, 176), (253, 176)), ((43, 257), (252, 178)),
                 ((66, 178), (276, 260)), ((69, 166), (226, 64)),
                 ((94, 65), (251, 165))):
        beam(c, a, b, 12, RUST)
    # A flange at each end of the beam carries the load into a gusset.
    for x, y in ((99, 55), (221, 55), (67, 176), (253, 176),
                 (43, 257), (277, 260)):
        polygon(c, [(x-12,y-6),(x+10,y-6),(x+10,y+10),(x-10,y+10)], INK)
        rect(c,x-9,y-4,x+8,y+7,STEEL)
        rivets(c, [(x-5,y),(x+5,y+3)])
    # Flat bearing deck and two sheaves. The vertical ropes leave the rims.
    rect(c, 83, 46, 238, 62, INK)
    rect(c, 86, 49, 235, 59, RUST)
    rect(c, 84, 46, 237, 49, OCHRE)
    for x in (115, 201):
        line(c, [(x + 29, 39), (x + 29, 290)], 3.2, INK)
        line(c, [(x + 28.6, 40), (x + 28.6, 289)], .9, (163,145,112))
        polygon(c, [(x-17,56),(x-9,36),(x+9,36),(x+17,56)], INK)
        polygon(c, [(x-12,53),(x-6,39),(x+6,39),(x+12,53)], STEEL)
        ring(c,x,39,33,9,INK)
        ring(c,x,39,30,5,STEEL)
        ring(c,x,39,31,1.7,LIGHT)
        for i in range(6):
            a = i*pi/3
            b = (x+25*cos(a),39+25*sin(a))
            line(c,[(x,39),b],5,INK)
            line(c,[(x,39),b],2.8,STEEL)
        oval(c,x,39,9,9,INK)
        oval(c,x,39,6,6,OCHRE)
        oval(c,x-1,38,2.1,2.1,LAMP)
        rivets(c, [(x-13,55),(x+13,55)])
    # Foot plates and foundation bolts do not extend below the old base.
    for x in (34, 286):
        polygon(c, [(x-16,286),(x-11,272),(x+11,272),(x+16,286)], INK)
        rect(c,x-11,274,x+11,283,ROCK)
        rect(c,x-16,283,x+16,287,STEEL)
        rivets(c,[(x-9,277),(x+9,277)])
    # Identification plate on the upper deck.
    rect(c,145,51,172,59,INK)
    rect(c,147,52,170,58,OCHRE)
    for x in (150,167):
        oval(c,x,55,.8,.8,INK)


def hopper(c, _):
    # Keep the original legs and put their cross-bracing behind the bin.
    for x in (34, 170):
        beam(c, (x, 83), (x, 151), 11)
        rect(c, x-12, 150, x+12, 156, INK)
        rect(c, x-10, 150, x+10, 153, LIGHT)
    beam(c, (42, 148), (166, 96), 7)
    beam(c, (42, 96), (166, 148), 7)
    # The gated discharge is visible below the sloped bin.
    rect(c, 79, 99, 141, 116, INK)
    rect(c, 84, 108, 136, 115, RUST)
    polygon(c, [(84,115),(136,115),(130,127),(90,127)], INK)
    rect(c, 90, 117, 130, 122, STEEL)
    rect(c, 87, 123, 133, 127, LIGHT)
    beam(c, (140, 112), (157, 112), 4, RUST)
    oval(c, 159, 112, 5, 5, INK)
    oval(c, 159, 112, 3, 3, OCHRE)
    # Broad steel panels lead into a single discharge throat.
    polygon(c, [(16,22),(203,22),(185,78),(148,111),(63,111),(33,75)], INK)
    polygon(c, [(22,27),(197,27),(180,75),(145,106),(66,106),(38,73)], STEEL)
    polygon(c, [(25,30),(194,30),(178,73),(143,103),(68,103),(42,72)], (82,105,105))
    for x in (47, 88, 129, 170):
        end = (105+(x-106)*.42, 102)
        beam(c,(x,32),end,5)
        rivets(c, [(x,36),(end[0],end[1]-4)])
    # A reinforced lip and a bolted seam at the throat.
    rect(c, 12, 18, 207, 30, INK)
    rect(c, 15, 20, 204, 28, OCHRE)
    rect(c, 15, 20, 204, 22, LAMP)
    for x in range(22, 202, 22):
        rivets(c,[(x,25)])
    rect(c, 63, 103, 148, 111, INK)
    rect(c, 66, 104, 145, 108, STEEL)
    rivets(c, [(72,106),(138,106)])
    # Small wear marks are confined to the steel panels.
    for a,b in (((51,60),(56,68)),((70,82),(77,88)),((145,45),(142,53)),
                ((162,76),(155,84))):
        line(c,[a,b],1.2,LIGHT)


def rail(c, _):
    for x in range(4, 316, 23):
        polygon(c, [(x, 29), (x + 7, 3), (x + 15, 3), (x + 11, 29)], RUST)
    for y in (10, 22):
        line(c, [(0, y), (320, y)], 5, INK)
        line(c, [(0, y - 2), (320, y - 2)], 1.7, LIGHT)


def rack(c, _):
    for x in (17, 153):
        beam(c, (x, 4), (x, 119), 6)
    rng = c.rand("assay samples")
    for y in (37, 74, 112):
        rect(c, 8, y - 3, 162, y + 3, RUST)
        for x in range(27, 148, 24):
            w, h = rng.randint(12, 21), rng.randint(11, 22)
            polygon(c, [(x, y - 4), (x + 2, y - h), (x + w - 4, y - h - 2),
                        (x + w, y - 4)], (60 + x % 36, 78 + x % 39, 88))
            rect(c, x + 3, y - 11, x + w - 2, y - 7, (166, 146, 112))


def brace(c, _):
    # Preserve the opening and the top beam location.
    for a,b in (((16,216),(16,25)),((144,216),(144,25)),
                ((16,97),(76,24)),((143,97),(83,24))):
        beam(c,a,b,12)
    # Bolt the diagonal members to plates at the ends of the portal.
    for x, y, direction in ((16,91,1),(144,91,-1)):
        polygon(c, [(x-7,y+12),(x+7,y+12),(x+direction*19,y-12),
                    (x-direction*7,y-12)], INK)
        polygon(c, [(x-4,y+8),(x+4,y+8),(x+direction*14,y-9),
                    (x-direction*4,y-9)], STEEL)
        rivets(c, [(x,y+6),(x+direction*7,y-5)])
    rect(c, 7, 14, 153, 31, INK)
    rect(c, 9, 17, 151, 28, STEEL)
    rect(c, 9, 17, 151, 19, LIGHT)
    rect(c, 9, 26, 151, 28, ROCK)
    for x in (16,144):
        rect(c,x-10,207,x+10,217,INK)
        rect(c,x-8,209,x+8,215,STEEL)
        rivets(c, [(x,23),(x,211)])
    for x in (65,95):
        rivets(c, [(x,23)])
    # Hang the existing small inspection lamp from the crossbeam.
    line(c,[(80,30),(80,43)],2,INK)
    polygon(c,[(70,48),(74,42),(86,42),(90,48)],INK)
    rect(c,72,48,88,59,INK)
    rect(c,75,49,85,57,LAMP)
    line(c,[(80,49),(80,57)],1.3,OCHRE)
    rect(c,71,58,89,61,STEEL)


def fan(c, _):
    # A bolted motor stand replaces the plain triangular support.
    beam(c, (91,80), (91,151), 28)
    for x in (28,153):
        beam(c,(x,152),(91,111),9)
        rect(c,x-9,150,x+9,156,INK)
        rect(c,x-7,150,x+7,153,STEEL)
    rect(c,75,145,107,155,INK)
    rect(c,77,145,105,151,STEEL)
    rivets(c,[(82,148),(100,148)])
    # Use the original shroud diameter and center. The rotor has broad,
    # swept blades and a single central hub.
    oval(c,90,68,62,62,INK)
    oval(c,90,68,59,59,STEEL)
    oval(c,90,68,51,51,INK)
    for i in range(5):
        a = i*2*pi/5
        def point(angle, r):
            return (90+cos(a+angle)*r,68+sin(a+angle)*r)
        blade = [point(t,r) for t,r in ((-.22,8),(-.18,25),(.02,41),(.28,49),
                                       (.66,47),(.78,39),(.62,23),(.32,8))]
        polygon(c,blade,LIGHT)
        polygon(c,[point(t,r) for t,r in ((-.22,8),(-.18,25),(.02,41),(.28,49),
                                         (.36,48),(.18,34),(.08,19),(.15,8))],STEEL)
        line(c,[point(.28,48),point(.60,46),point(.71,39)],1.5,(183,200,192))
    # A light wire guard protects the blades without hiding their shape.
    for r in (24, 42):
        ring(c,90,68,r,1.25,(90,113,112))
    for i in range(4):
        a = pi/4+i*pi/2
        line(c,[(90+12*cos(a),68+12*sin(a)),(90+50*cos(a),68+50*sin(a))],1.2,(90,113,112))
    ring(c,90,68,53,3,INK)
    ring(c,90,68,57,1.8,LIGHT)
    oval(c,90,68,12,12,INK)
    oval(c,90,68,9.5,9.5,RUST)
    oval(c,90,68,5.5,5.5,STEEL)
    oval(c,88.7,66.7,2.0,2.0,LIGHT)
    rivets(c,[(90+56*cos(i*pi/4),68+56*sin(i*pi/4)) for i in range(8)])
    # A junction box and conduit belong to the motor assembly.
    rect(c,105,127,118,141,INK)
    rect(c,107,129,116,139,RUST)
    rect(c,109,131,114,134,OCHRE)
    line(c,[(111,127),(111,120),(104,117)],2.1,INK)


class _MineralPainter:
    """Adapt the district canvas to the existing hopper-crystal painter."""

    def __init__(self, canvas):
        self.canvas = canvas

    def poly(self, points, color, edge=None, w=1.0):
        if isinstance(color, str):
            color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
        polygon(self.canvas, points, color)
        if edge:
            self.line(points, edge, w, closed=True)

    def line(self, points, color, w=1.0, closed=False):
        if isinstance(color, str):
            color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
        if closed:
            points = [*points, points[0]]
        line(self.canvas, points, w, color)


def crystals(c, _):
    # The elemental and the deposit should look like the same mineral. Use
    # its actual square hopper ledges, not a stack of solid pyramid blocks.
    from ..characters.bismuth_elemental import crystal

    # Discrete intergrown specimens embedded in a rough dark matrix. The
    # original four growth sites and their floor line remain the reference.
    matrix = [(17.5, 145), (22, 134), (40, 126), (57, 128), (67, 118),
              (82, 122), (102, 108), (129, 115), (146, 133),
              (166, 127), (185, 138), (201, 135), (217, 143),
              (230, 153), (223, 159.8), (28, 159.8)]
    polygon(c, matrix, (43, 51, 59))
    polygon(c, [(17.5,145),(40,126),(57,128),(68,140),(45,148)], (70,76,82))
    polygon(c, [(57,128),(67,118),(82,122),(91,137),(68,140)], (56,67,75))
    polygon(c, [(129,115),(146,133),(166,127),(169,142),(148,149)], (67,73,80))
    polygon(c, [(185,138),(201,135),(217,143),(230,153),(211,153)], (85,88,95))
    polygon(c, [(28,151),(53,150),(68,140),(89,151),(107,145),
                (140,151),(161,144),(181,153),(211,153),(223,159.8),(28,159.8)], (33,41,50))
    p = _MineralPainter(c)
    # Large tilted parent crystals first, then the smaller overlapping
    # growths. Individual terrace counts and orientations vary.
    for center, rx, ry, angle, seed, levels, shade in (
        ((105, 94.7), 24, 27, -9, 2, 3, .92),
        ((137, 119), 19, 19, 18, 4, 2, .79),
        ((79, 119), 15, 15, -18, 5, 2, .78),
        ((46, 133), 19, 16, -12, 0, 3, .93),
        ((164, 137), 18, 17, 11, 3, 2, .87),
        ((205, 146), 18, 11, -15, 6, 2, .92),
        ((114, 143), 14, 11, 12, 1, 2, .81),
        ((63, 151), 8, 6, 24, 7, 0, .84),
        ((187, 154), 7, 4, -8, 2, 0, .92),
    ):
        crystal(p, center, rx, ry, angle=angle, seed=seed, levels=levels, shade=shade)


def silver(c, _):
    # Native silver is the metal filling a fracture, not a string of
    # floating pebbles. The dark mineral matrix follows the same seam.
    rock = [(11, 129), (19, 115), (39, 109), (53, 101), (76, 103),
            (96, 96), (114, 100), (130, 91), (150, 86), (165, 73),
            (183, 64), (198, 51), (215, 36), (224, 32), (217, 50),
            (206, 65), (201, 80), (181, 88), (164, 102), (144, 105),
            (130, 115), (110, 114), (92, 121), (76, 118), (61, 123),
            (39, 123), (25, 134), (16, 132)]
    m = c.mask(lambda pen: pen.poly(rock))
    c.put(m, (55, 64, 73))
    strata = (
        ([(11,129),(19,115),(39,109),(53,101),(62,111),(37,116)],(76,85,93)),
        ([(53,101),(76,103),(96,96),(113,103),(92,112),(62,111)],(87,95,101)),
        ([(114,100),(130,91),(150,86),(157,93),(139,105),(118,110)],(74,85,92)),
        ([(165,73),(183,64),(198,51),(201,60),(189,78),(170,86)],(93,103,108)),
        ([(198,51),(215,36),(224,32),(217,50),(201,60)],(111,117,119)),
        ([(25,134),(39,123),(61,123),(76,118),(92,121),(110,114),(103,108),(76,109),(40,117)],(41,49,58)),
        ([(130,115),(144,105),(164,102),(181,88),(201,80),(190,76),(164,90),(143,98)],(39,49,59)),
    )
    for pts, color in strata:
        c.put(c.mask(lambda pen: pen.poly(pts))*m, color)
    # A connected, angular fracture fill, with smaller splays entering the
    # surrounding rock. The narrow strokes represent veins on exposed faces.
    seam = [(13,129),(30,119),(46,117),(55,109),(74,112),(93,105),
            (110,108),(126,100),(141,98),(157,88),(174,81),(187,69),
            (201,61),(214,43),(223,34)]
    # A variable-width seam, pinching out between thicker mineral pockets.
    # Use the normal of the local tangent to keep both edges connected.
    from math import hypot
    widths = (1.4,3.1,1.8,4.5,2.4,3.6,1.5,4.1,1.8,3.6,1.6,4.1,2.4,3.4,.8)
    left, right = [], []
    for i, ((x,y),w) in enumerate(zip(seam,widths)):
        ax,ay=seam[max(0,i-1)]; bx,by=seam[min(len(seam)-1,i+1)]
        d=hypot(bx-ax,by-ay)
        nx,ny=-(by-ay)/d,(bx-ax)/d
        left.append((x+nx*w,y+ny*w))
        right.append((x-nx*w*.78,y-ny*w*.78))
    c.put(c.mask(lambda p: p.line(seam,8.0))*m, (35,44,54))
    c.put(c.mask(lambda p: p.poly(left+right[::-1]))*m, (141,158,168))
    for i,(a,b) in enumerate(zip(seam,seam[1:])):
        c.put(c.mask(lambda p:p.poly([a,b,right[i+1],right[i]]))*m,
              (188,203,203) if i%3 else (100,123,139))
        if i%3!=2:
            c.put(c.mask(lambda p:p.line([right[i],right[i+1]],.9))*m, (230,238,233))
    splays = [([(47,117),(43,112),(32,110)],3.4),
              ([(74,112),(67,106),(60,103)],2.6),
              ([(94,105),(99,112),(96,119)],2.4),
              ([(125,101),(120,95),(114,100)],2.8),
              ([(141,98),(148,104),(164,100)],3.6),
              ([(174,81),(168,76),(165,73)],2.5),
              ([(187,69),(193,79),(201,80)],2.2),
              ([(201,61),(197,54),(198,51)],2.5)]
    for pts,w in splays:
        c.put(c.mask(lambda p:p.line(pts,w))*m,(173,186,187))
        c.put(c.mask(lambda p:p.line(pts,max(.65,w*.28)))*m,(226,235,231))
    # Irregular metallic grains with planar specular faces. Unlike the old
    # disconnected scatter, each grain touches a vein or a mineral pocket.
    for x,y,w,h in ((29,119,5,3),(52,111,6,4),(81,109,4,3),
                    (109,108,5,4),(131,101,6,4),(153,91,5,5),
                    (174,81,5,4),(193,66,5,3),(213,44,4,5)):
        pts=[(x-w,y),(x-w*.25,y-h),(x+w*.7,y-h*.55),
             (x+w,y+h*.3),(x+.15*w,y+h)]
        c.put(c.mask(lambda p:p.poly(pts))*m,(109,126,139))
        c.put(c.mask(lambda p:p.poly([pts[0],pts[1],pts[2],(x,y)]))*m,(219,230,227))
        c.put(c.mask(lambda p:p.poly([pts[2],pts[3],pts[4],(x,y)]))*m,(133,153,167))
        c.put(c.mask(lambda p:p.line([pts[1],pts[2]],.8))*m,(246,249,238))


def _lode_prism(c, root, tip, width, colors):
    """Terminated crystal with a broad front face and two narrow facets."""
    from math import hypot
    bx,by=root;tx,ty=tip
    dx,dy=tx-bx,ty-by
    length=hypot(dx,dy)
    ux,uy=dx/length,dy/length
    nx,ny=-uy,ux
    # The termination is cut into different plane widths, not an identical
    # thin highlight stripe on a repeated pentagon.
    def pt(t,w):
        return (bx+ux*length*t+nx*width*w, by+uy*length*t+ny*width*w)
    a,b,d=pt(0,-.66),pt(0,.04),pt(.025,.56)
    e,f,g=pt(.80,-.66),pt(.87,.04),pt(.79,.56)
    outline=[a,e,tip,g,d,b]
    polygon(c,outline,(29,40,57))
    polygon(c,[a,e,f,b],colors[0])
    polygon(c,[b,f,g,d],colors[1])
    polygon(c,[e,tip,f],colors[2])
    polygon(c,[f,tip,g],colors[3])
    # Irregular growth zones and partially translucent streaks are confined
    # to their own facets. Broad subtle zones replace repeated bright bands.
    from ._town_kit import mix
    shift=((int(tx)*17+int(ty)*11)%13)*.009
    for t,h in ((.15+shift,.045),(.46-shift,.11)):
        tone=mix(colors[0],colors[4],.34)
        polygon(c,[pt(t,-.65),pt(t+h,-.65),pt(t+h+.04,.04),pt(t+.04,.04)],tone)
        polygon(c,[pt(t+.04,.04),pt(t+h+.04,.04),pt(t+h,.55),pt(t,.55)],mix(colors[1],colors[3],.15))
    # A fracture or glint terminates at a facet boundary, not a full-width
    # decorative stripe across the crystal.
    q=.29+shift
    line(c,[pt(q,-.62),pt(q+.025,-.30),pt(q+.08,-.13)],.7,mix(colors[0],colors[4],.7))
    line(c,[e,tip,g],.85,colors[4])
    line(c,[pt(.50,.04),f],.9,colors[3])
    line(c,[pt(.11,.04),pt(.29,.04)],.65,colors[3])
    line(c,[a,e],.75,(33,48,61))
    # A small break near the root links the crystal to its rocky matrix.
    polygon(c,[pt(0,-.64),pt(.08,-.64),pt(.04,.04),pt(.10,.55),d,b],(51,63,78))


def listening_seam(c, _):
    # Same cavern mound footprint, with broken rock planes and overlapping
    # crystals growing from fractures rather than four copies on a triangle.
    rock = [(7,187),(17,163),(23,149),(40,137),(48,118),(61,101),
            (74,115),(93,87),(107,77),(129,31),(142,22),(158,10),
            (165,35),(171,68),(183,117),(203,132),(218,160),(231,187)]
    polygon(c,rock,(49,61,66))
    for pts,color in (
        ([(7,187),(23,149),(40,137),(58,158),(39,181)],(77,91,97)),
        ([(40,137),(48,118),(61,101),(74,115),(88,146),(58,158)],(61,80,91)),
        ([(74,115),(93,87),(107,77),(111,112),(88,146)],(81,98,109)),
        ([(107,77),(129,31),(142,22),(158,10),(146,75),(125,104),(111,112)],(75,91,103)),
        ([(158,10),(165,35),(171,68),(183,117),(160,127),(146,75)],(36,49,64)),
        ([(111,112),(125,104),(146,75),(160,127),(140,156),(109,147)],(63,77,91)),
        ([(183,117),(203,132),(218,160),(231,187),(197,178),(182,150)],(62,77,89)),
        ([(7,187),(39,181),(58,158),(88,146),(109,147),(140,156),(160,127),(182,150),(197,178),(231,187)],(41,52,62)),
    ):
        polygon(c,pts,color)
    for path in ([(48,118),(58,132),(58,158),(75,176)],
                 [(129,31),(133,53),(125,104),(140,156)],
                 [(171,68),(163,89),(160,127),(182,150)],
                 [(23,149),(36,159),(39,181)],
                 [(93,87),(99,100),(88,146)]):
        line(c,path,1.1,(27,40,51))
    # A coherent family of prisms, with different mineral colors, growth
    # angles and widths. Longer crowns are partly occluded by smaller fans.
    teal=((68,133,147),(43,83,119),(159,211,209),(112,183,202),(142,202,208))
    blue=((71,109,158),(46,65,116),(155,200,234),(113,154,210),(160,196,224))
    violet=((106,103,156),(65,61,115),(195,183,227),(140,139,191),(186,173,221))
    for root,tip,w,colors in (
        ((144,130),(155,20),27,blue),
        ((121,158),(105,67),21,teal),
        ((161,148),(191,82),17,violet),
        ((63,177),(43,122),17,blue),
        ((70,181),(76,110),24,teal),
        ((86,181),(113,140),14,violet),
        ((139,177),(148,108),22,blue),
        ((181,181),(197,124),20,teal),
        ((195,182),(216,152),13,violet),
        ((116,183),(101,149),13,teal),
    ):
        _lode_prism(c,root,tip,w,colors)
    # Rock chips wrap the foot of the mineral clusters, keeping the original
    # ground line and suggesting real attachment to the host rock.
    for pts,color in (
        ([(17,187),(29,173),(46,171),(56,181),(65,187)],(66,83,94)),
        ([(53,187),(64,180),(84,176),(98,187)],(45,62,75)),
        ([(96,187),(110,176),(124,181),(132,187)],(76,89,104)),
        ([(154,187),(166,178),(181,180),(193,187)],(57,76,87)),
        ([(193,187),(204,177),(219,178),(231,187)],(80,94,102)),
    ):
        polygon(c,pts,color)


def screen(c, _):
    for x in (4, 16, 28, 40):
        rect(c, x, 0, x + 5, 112, STEEL)
        line(c, [(x + 1, 2), (x + 1, 110)], 1, LIGHT)
    for y in (9, 52, 95):
        rect(c, 2, y, 46, y + 9, INK)
        for x in (4, 18, 32):
            polygon(c, [(x, y + 7), (x + 7, y + 1), (x + 12, y + 1), (x + 5, y + 7)], OCHRE)


def cage(c, _):
    for x in (18, 238):
        beam(c, (x, 140), (x, 27), 6)
    for a, b in (((17, 27), (237, 27)), ((17, 27), (128, 8)), ((238, 27), (128, 8))):
        beam(c, a, b, 5)
    rect(c, 16, 140, 240, 155, INK)
    rect(c, 16, 140, 240, 143, LIGHT)
    for x in range(25, 235, 20):
        polygon(c, [(x, 153), (x + 10, 144), (x + 17, 144), (x + 7, 153)], OCHRE)


def cart(c, _):
    for x in (52, 172):
        wheel(c, x, 72, 13, STEEL)
    polygon(c, [(16, 30), (208, 30), (191, 69), (33, 69)], INK)
    polygon(c, [(19, 37), (205, 37), (187, 65), (36, 65)], RUST)
    for x in (48, 109, 166):
        beam(c, (x, 40), (x + 7, 63), 3)
    rect(c, 15, 28, 209, 35, LIGHT)
    rivets(c, [(26, 41), (111, 42), (197, 42)])


def falling_crystal(c, _):
    points = [(13, 9), (29, 4), (42, 18), (33, 40), (23, 59), (12, 44), (8, 23)]
    polygon(c, points, (59, 28, 79))
    polygon(c, [(13, 11), (28, 6), (39, 18), (24, 23)], (216, 153, 241))
    polygon(c, [(39, 18), (31, 39), (23, 55), (24, 23)], (115, 73, 185))
    polygon(c, [(11, 23), (14, 12), (24, 23), (23, 55), (14, 42)], (164, 112, 216))
    polygon(c, [(12, 22), (23, 26), (34, 22), (30, 28), (23, 32)], (132, 209, 204))
    line(c, [(16, 11), (28, 7), (38, 18)], 1.4, (243, 213, 249))
    line(c, [(24, 23), (23, 51)], 1.55, (221, 203, 248))


def lamp(c, _):
    # Retain the ceiling attachment and the bottom of the old fixture.
    line(c,[(24,0),(24,34)],3.1,INK)
    line(c,[(23.5,0),(23.5,34)],.8,LIGHT)
    rect(c,20,33,28,40,INK)
    rect(c,22,34,26,39,OCHRE)
    # Enamel hood with a rolled lower lip.
    polygon(c,[(6,51),(11,47),(15,38),(33,38),(37,47),(42,51),
               (42,54),(6,54)],INK)
    polygon(c,[(9,50),(14,47),(17,40),(31,40),(34,47),(39,50)],RUST)
    line(c,[(16,41),(31,41),(33,46)],1.1,OCHRE)
    rect(c,8,50,40,53,STEEL)
    rect(c,9,50,39,51,LIGHT)
    # Amber glass and a visible incandescent center behind a metal cage.
    polygon(c,[(11,53),(37,53),(34,67),(14,67)],INK)
    polygon(c,[(14,54),(34,54),(32,65),(16,65)],OCHRE)
    oval(c,24,59.5,8,5.5,LAMP)
    oval(c,24,59.5,3.2,4.5,(255,239,180))
    for x, bottom in ((13,16),(20,21),(28,27),(35,32)):
        line(c,[(x,53),(bottom,67)],1.65,INK)
        line(c,[(x+.65,54),(bottom+.65,66)],.55,LIGHT)
    rect(c,7,66,41,71,INK)
    rect(c,9,67,39,69,STEEL)
    rect(c,10,67,38,68,LIGHT)


def air_line(c, _):
    line(c, [(10, 68), (10, 34), (25, 16), (295, 16), (312, 34), (312, 68)], 17, INK)
    line(c, [(10, 69), (10, 34), (25, 16), (295, 16), (312, 34), (312, 69)], 11, STEEL)
    line(c, [(8, 66), (8, 35), (23, 13), (298, 13), (309, 33)], 2.3, LIGHT)
    for x in (45, 104, 166, 224, 280):
        rect(c, x, 6, x + 7, 26, RUST)
    for x in (73, 195):
        line(c, [(x, 40), (x, 17)], 4, INK)
        oval(c, x, 53, 10, 10, STEEL)
        oval(c, x, 53, 7, 7, INK)
        line(c, [(x, 54), (x + 3, 49)], 1.0, LAMP)


PIECES = {
    "mine_lamp": Piece((0, 0, 48, 76), lamp, px=1.5),
    "mine_air_line": Piece((0, 0, 320, 76), air_line, px=1.5),

    "mine_falling_crystal": Piece((0, 0, 48, 64), falling_crystal, px=1.5),

    "mine_headframe": Piece((0, 0, 320, 292), headframe, px=1.5),
    "mine_hopper": Piece((0, 0, 220, 160), hopper, px=1.5),
    "mine_rail": Piece((0, 0, 320, 32), rail, px=1.5),
    "mine_rack": Piece((0, 0, 170, 120), rack, px=1.5),
    "mine_brace": Piece((0, 0, 160, 220), brace, px=1.5),
    "mine_fan": Piece((0, 0, 180, 158), fan, px=1.5),
    "mine_bismuth": Piece((0, 0, 240, 160), crystals, px=1.5),
    "mine_silver_vein": Piece((0, 0, 240, 144), silver, px=1.5),
    "mine_lode_echo": Piece((0, 0, 240, 190), listening_seam, px=1.5),
    "mine_lock_screen": Piece((0, 0, 48, 112), screen, px=1.5),
    "mine_cage": Piece((0, 0, 256, 160), cage, px=1),
    "mine_ore_cart": Piece((0, 0, 224, 88), cart, px=1),
}

TARGETS = targets(PIECES, {})
