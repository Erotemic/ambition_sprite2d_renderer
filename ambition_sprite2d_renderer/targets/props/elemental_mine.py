"""Draw the mine equipment and exposed mineral deposits."""
from math import cos, pi, sin
from pathlib import Path

from ...core.curves import bezier_path

from ...authoring.sheet_build import build_sheet
from ._district_props import DoorLeaf, Piece, draw, frame_size, split_door, targets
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


def stair_house(c, _):
    """The head of the pit stair: a hut of iron sheet between the legs of the
    headframe, with a door in it."""
    rect(c, 6, 28, 126, 140, INK)
    rect(c, 9, 30, 123, 140, STEEL)
    for x in range(9, 123, 6):
        rect(c, x, 30, x + 2, 140, LIGHT if x % 12 else ROCK)
    rect(c, 9, 128, 123, 140, ROCK)
    rect(c, 9, 128, 123, 130, LIGHT)
    polygon(c, [(0, 32), (6, 14), (126, 14), (132, 32)], INK)
    polygon(c, [(4, 29), (9, 17), (123, 17), (128, 29)], RUST)
    rect(c, 7, 17, 125, 19, OCHRE)
    # The frame, and the leaf of planks with its iron straps.
    rect(c, 35, 35, 97, 140, INK)
    rect(c, 38, 38, 94, 140, OCHRE)
    rect(c, 42, 42, 90, 140, INK)
    rect(c, 43, 43, 89, 140, (121, 78, 47))
    for x in range(52, 89, 9):
        rect(c, x, 43, x + 1.4, 140, (74, 46, 34))
    for y in (56, 118):
        rect(c, 43, y, 89, y + 7, INK)
        rect(c, 43, y + 1, 89, y + 5.5, STEEL)
        rivets(c, [(x, y + 3.2) for x in (48, 66, 84)])
    oval(c, 82, 92, 3.6, 3.6, INK)
    oval(c, 82, 92, 2.4, 2.4, LAMP)
    for x in (22, 110):
        oval(c, x, 62, 6, 8, INK)
        oval(c, x, 62, 4, 6, LAMP)
        rect(c, x - 7, 52, x + 7, 55, INK)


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
    """Rail heads, steel tie plates and weathered timber sleepers."""
    # The track remains aligned to the original rail and sleeper positions.
    rng = c.rand("sleeper grain")
    for x in range(4, 316, 23):
        polygon(c, [(x,29),(x+7,3),(x+15,3),(x+11,29)], INK)
        polygon(c, [(x+1,28),(x+7.8,4),(x+14,4),(x+10,28)],
                rng.choice(((124,79,48),(137,89,52),(108,77,55))))
        line(c, [(x+8.4,4),(x+2,28)], .85, (184,129,79))
        line(c, [(x+11,4.5),(x+6,25),(x+5.5,28)], .65, (75,49,35))
        # Each rail is fastened through a steel chair onto the sleeper.
        for y in (10,22):
            cx=x+12-(y-3)*.23
            rect(c,cx-5,y-4.7,cx+5,y+4.7,(42,52,54))
            rect(c,cx-4,y-4,cx+4,y+4,STEEL)
            for yy in (y-3.5,y+3.5):
                oval(c,cx,yy,1.2,1.2,INK)
                oval(c,cx-.25,yy-.3,.55,.55,LIGHT)
    # Continuous running surfaces are independent of the bolted rail chairs.
    # Retain the exact original top and bottom of the rail heads.
    for y in (10,22):
        line(c, [(0,y),(320,y)],5,INK)
        line(c, [(0,y+.4),(320,y+.4)],2.5,STEEL)
        line(c, [(0,y-2),(320,y-2)],1.7,LIGHT)
        line(c, [(0,y-1.5),(320,y-1.5)],.65,(192,207,197))
        for x in range(42,300,93):
            rect(c,x-4,y+.15,x+4,y+2,ROCK)
            for dx in (-2.5,2.5):
                oval(c,x+dx,y+1,.6,.6,LIGHT)


def rack(c, _):
    """Open steel assay shelving. Distinct samples, not interchangeable jars."""
    # Keep the original shelf heights and leg ends. The braces are only in
    # the corner joints; the shelves are scenery, not new traversal surfaces.
    for x in (17, 153):
        beam(c, (x, 4), (x, 119), 6)
        rect(c, x-2, 6, x+2, 117, (79, 105, 107))
        line(c, [(x-2, 7), (x-2, 117)], .8, LIGHT)
    for y in (37, 74, 112):
        rect(c, 8, y-3, 162, y+3, INK)
        rect(c, 8, y-3, 162, y-1, LIGHT)
        rect(c, 9, y-1, 161, y+2, RUST)
        for x in (17, 153):
            polygon(c, [(x-3,y+3),(x+3,y+3),(x,min(117,y+9))], STEEL)
            rivets(c, [(x,y)])
    # Each object stands on the upper surface of its own shelf. Small brass
    # accession plates are on the shelf, not painted onto the minerals.
    def tray(x, y, w=18):
        rect(c, x-w/2, y-2.5, x+w/2, y, INK)
        rect(c, x-w/2+.8, y-2.5, x+w/2-.8, y-1.5, LIGHT)

    def specimen(x, y, w, h, color, light, dark, tilt=0):
        pts = [(x-w*.48,y-2),(x-w*.52,y-h*.42),
               (x-w*.30+tilt,y-h*.89),(x+w*.14+tilt,y-h),
               (x+w*.43,y-h*.66),(x+w*.52,y-h*.28),(x+w*.32,y-2)]
        polygon(c, pts, INK)
        cx, cy = x+tilt*.3, y-h*.46
        polygon(c, [pts[1],pts[2],pts[3],(cx,cy)], light)
        polygon(c, [pts[3],pts[4],pts[5],(cx,cy)], color)
        polygon(c, [pts[5],pts[6],pts[0],(cx,cy)], dark)
        line(c, [pts[2],pts[3],pts[4]], .6, light)
        line(c, [(cx,cy),(x-w*.28,y-3)], .65, INK)
        tray(x,y,w+2)

    def jar(x,y,w,h,fill):
        # Flat front elevation with rounded glass shoulders and a screw cap.
        left,right=x-w/2,x+w/2
        pts=bezier_path([(left,y-2),(left-.2,y-5),(left,y-h+5),(left+1,y-h+4),
                         (left+1,y-h+2),(x-w*.26,y-h+2),(x-w*.26,y-h),
                         (x-w*.26,y-h),(x+w*.26,y-h),(x+w*.26,y-h),
                         (x+w*.26,y-h+2),(right-1,y-h+2),(right-1,y-h+4),
                         (right,y-h+5),(right+.2,y-5),(right,y-2)], samples=5)
        polygon(c,pts,INK)
        oval(c,x,y-2,w*.48,1.5,STEEL)
        rect(c,left+1.6,y-h+6,right-1.6,y-3,(127,159,158))
        rect(c,left+1.6,y-h*.47,right-1.6,y-3,fill)
        line(c,[(left+2.4,y-h+7),(left+2.4,y-5)],.85,(207,229,222))
        rect(c,x-w*.29,y-h-1,x+w*.29,y-h+2,INK)
        rect(c,x-w*.29+.4,y-h-1,x+w*.29-.4,y-h, LIGHT)
        rect(c,x-w*.30,y-h*.48,x+w*.30,y-h*.25,(221,204,162))
        line(c,[(x-w*.22,y-h*.39),(x+w*.18,y-h*.39)],.65,(91,80,66))

    # Upper shelf: native metals and quartz, followed by a rock with a silver seam.
    y=34
    specimen(32,y,17,19,(143,151,154),(223,230,218),(80,103,112),-1)
    specimen(56,y,17,14,(163,123,48),(229,198,93),(108,80,43),2)
    colors=((105,148,160),(64,96,124),(204,233,224),(159,199,211),(215,235,224))
    tray(80,y,17)
    for root,tip,w in (((75,y-2),(72,y-15),4),((79,y-2),(81,y-24),6),((85,y-2),(90,y-13),3.5)):
        _lode_prism(c,root,tip,w,colors)
    jar(104,y,13,21,(102,132,116))
    specimen(127,y,18,17,(84,116,100),(145,174,134),(48,72,63),-2)
    # A small extended top-shelf end cap supports the rightmost ore sample.
    # The original overhang established this prop's visible width.
    rect(c,155,33,166.4,39,INK)
    rect(c,155,33,166.4,35,LIGHT)
    rect(c,156,35,165,38,RUST)
    polygon(c,[(145,32),(147,22),(153,14),(158,17),(161,25),(164,32)],INK)
    polygon(c,[(147,31),(149,22),(153,15),(158,18),(159,25)],(102,117,125))
    line(c,[(149,29),(152,25),(156,26),(159,22)],1.5,(214,224,225))
    # Middle shelf: sealed reagent samples and a fractured oxide specimen.
    y=71
    jar(32,y,15,26,(143,77,46)); jar(56,y,13,22,(186,149,61))
    specimen(80,y,19,18,(94,112,120),(163,180,175),(55,74,86),2)
    jar(104,y,14,24,(137,164,190))
    specimen(127,y,18,24,(108,88,138),(172,161,202),(58,49,86),-1)
    jar(147,y,12,20,(93,130,118))
    # Bottom shelf: core samples in individual holders, with a rough ore tray.
    from ._town_kit import scale
    y=109
    for x,h,angle,color in ((31,22,-2,(105,118,120)),(53,18,2,(139,100,72)),
                             (75,25,-1,(116,128,105)),(99,17,3,(99,102,133))):
        # Drilled cylinders have a cut end, curved sides and bedding bands.
        polygon(c,[(x-5,y-3),(x-5+angle,y-h),(x+5+angle,y-h),(x+5,y-3)],INK)
        polygon(c,[(x-4,y-3),(x-4+angle,y-h+1),(x+4+angle,y-h+1),(x+4,y-3)],color)
        polygon(c,[(x+1,y-3),(x+1+angle,y-h+1),(x+4+angle,y-h+1),(x+4,y-3)],scale(color,.67))
        oval(c,x+angle,y-h+.4,5,2.3,INK)
        oval(c,x+angle,y-h+.2,4.1,1.65,scale(color,1.35))
        line(c,[(x+angle-2.5,y-h),(x+angle+.6,y-h+.8),(x+angle+2,y-h-.2)],.55,scale(color,.76))
        for dy in (5,10,15):
            if dy<h-3:
                u=angle*dy/h
                line(c,[(x-3.8+u,y-dy),(x+u,y-dy+.9),(x+3.8+u,y-dy-.5)],.8,scale(color,1.4))
        tray(x,y,15)
    rect(c,113,y-11,160,y,INK)
    rect(c,114,y-9,159,y-2,STEEL)
    for x,h in ((120,11),(132,15),(145,12),(154,8)):
        specimen(x,y-5,10,h,(111,97,89),(170,150,117),(62,68,68))
    rect(c,114,y-5,159,y-1,RUST)
    for y in (37,74,112):
        for x in (32,56,80,104,127,147):
            rect(c,x-4,y-.4,x+4,y+2,(198,175,122))
            line(c,[(x-2.7,y+.8),(x+2.7,y+.8)],.55,INK)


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


FAN_BLADES = 5
# One blade pitch per loop; eight distinct angles give a visible 50 RPM
# screen-space rotation without spending atlas space on identical frames.
FAN_ROWS = [("idle", 8, 30)]


def fan(c, _, phase=0.0):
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
    for i in range(FAN_BLADES):
        a = (i + phase % 1.0) * 2*pi/FAN_BLADES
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
    """The original four-bar service shutter, with captive locking dogs."""
    # Keep the through-openings and the existing door envelope. The
    # end shoes are integral to each bar rather than separate level geometry.
    for x in (4,16,28,40):
        rect(c,x,0,x+5,112,INK)
        rect(c,x+.7,0,x+4.3,112,STEEL)
        line(c,[(x+1,2),(x+1,110)],.9,LIGHT)
        for y in (0,105):
            rect(c,x,y,x+5,y+7,INK)
            rect(c,x+.65,y,x+4.35,y+6.5,(84,107,108))
            line(c,[(x+.8,y+2),(x+4.1,y+2)],.75,LIGHT)
    # Cross-members are narrow boxed locking beams, not solid infill panels.
    for y in (9,52,95):
        rect(c,2,y,46,y+9,INK)
        rect(c,3,y+1,45,y+8,(53,70,72))
        rect(c,3,y+1,45,y+2,LIGHT)
        rect(c,3,y+7,45,y+8,(36,48,50))
        for x in (4,18,32):
            polygon(c,[(x,y+7),(x+7,y+2),(x+12,y+2),(x+5,y+7)],OCHRE)
            line(c,[(x+7,y+2.25),(x+11,y+2.25)],.6,LAMP)
        for x in (5,43):
            oval(c,x,y+4.5,1.65,1.65,INK)
            oval(c,x-.3,y+4.2,.65,.65,LIGHT)
    # Locking mechanism at the middle cross-member: a compact case, a
    # horizontal sliding bolt and its keeper. No added collision surfaces.
    rect(c,16,52,35,61,INK)
    rect(c,17,53,28,60,STEEL)
    rect(c,18,54,27,55,LIGHT)
    oval(c,22,56.5,2.1,2.1,OCHRE)
    oval(c,22,56,0.85,0.85,INK)
    rect(c,28,54.5,34,58.5,(153,169,164))
    rect(c,33,53,36,60,INK)
    rect(c,33.5,54,35.5,59,LIGHT)


def cage(c, _):
    """Open shaft cage with a roof sling and an unobstructed riding deck."""
    # These original members establish the measured footprint. Their inner
    # flanges and gussets carry the load to the roof sling and the deck.
    for x in (18, 238):
        beam(c, (x, 140), (x, 27), 6)
        rect(c,x-2,29,x+2,139,(87,112,112))
        line(c,[(x-1.8,30),(x-1.8,138)],1,LIGHT)
    for a,b in (((17,27),(237,27)),((17,27),(128,8)),((238,27),(128,8))):
        beam(c,a,b,5)
    # A triangulated lifting yoke replaces the empty triangle, with an eye
    # inside the old roof outline rather than an attachment above the frame.
    polygon(c,[(35,26),(128,11),(220,26)],(53,72,76))
    polygon(c,[(47,23),(128,12),(208,23),(128,19)],(91,116,118))
    oval(c,128,17.5,6.1,5.1,INK)
    oval(c,128,17.5,3.2,2.6,LIGHT)
    oval(c,128,17.5,1.6,1.5,INK)
    rect(c,24,28,232,33,INK)
    rect(c,25,28,231,29.5,LIGHT)
    for x,side in ((18,1),(238,-1)):
        polygon(c,[(x-3*side,29),(x+20*side,29),(x+4*side,49),(x-3*side,49)],INK)
        polygon(c,[(x,31),(x+16*side,31),(x+3*side,44),(x,45)],STEEL)
        rivets(c,[(x+side*2,33),(x+side*8,33),(x+side*1,42)])
        # Guide shoes live inside the original uprights. No rungs or gate
        # artwork crosses the passenger opening.
        for y in (63,112):
            rect(c,x-3.5,y-6,x+3.5,y+6,INK)
            rect(c,x-2,y-4,x+2,y+4,RUST)
            rect(c,x-2,y-4,x+2,y-2,OCHRE)
            oval(c,x,y+2,1.2,1.2,LIGHT)
        polygon(c,[(x-3*side,139),(x-3*side,126),(x+3*side,126),(x+19*side,140)],INK)
        polygon(c,[(x,137),(x,129),(x+3*side,129),(x+14*side,138)],STEEL)
        rivets(c,[(x+side*1,134),(x+side*9,137)])
    # The original deck contact line is y=140. All added hardware is below
    # it or at the corner joints; the player can stand on the entire deck.
    rect(c,16,140,240,155,INK)
    rect(c,16,140,240,143,LIGHT)
    rect(c,18,143,238,145,(81,106,110))
    rect(c,18,145,238,152,(53,65,70))
    for x in range(25,235,20):
        polygon(c,[(x,152),(x+8,145),(x+15,145),(x+7,152)],OCHRE)
    rect(c,17,152,239,154,(73,88,90))
    for x in (21,235):
        rivets(c,[(x,149)])
    # Inset ID badge on the deck, rather than a sign in the walk space.
    rect(c,110,144,146,153,INK)
    rect(c,112,145,144,152,(152,133,91))
    # Simple punched chevron emblem on the hoist plate.
    line(c,[(124,149.8),(128,146.8),(132,149.8)],1.25,INK)
    rivets(c,[(115,148.5),(141,148.5)])


def cart(c, _):
    """Ore shuttle with a rolled rim, curved hopper and visible running gear."""
    # Axle and bearing castings sit behind the wheels and under the bin.
    rect(c,36,62,188,75,INK)
    rect(c,40,65,184,72,STEEL)
    rect(c,42,65,182,67,LIGHT)
    for x in (52,172):
        # Reuse the old wheel diameter and spoke extent so contact height is
        # unchanged, but give the wheel a cast rim and proper bearing hub.
        wheel(c,x,72,13,STEEL)
        ring(c,x,72,12.3,2.0,INK)
        ring(c,x,72,10.7,1.1,LIGHT)
        oval(c,x,72,6.5,6.5,INK)
        oval(c,x,72,4.8,4.8,(109,132,132))
        oval(c,x-1.2,70.8,2.1,2.1,LIGHT)
        oval(c,x,72,1.3,1.3,INK)
        rect(c,x-6,61,x+6,67,INK)
        rect(c,x-4,62,x+4,65,RUST)
    # Coupler heads are tucked below the existing side lip.
    for x,side in ((25,-1),(199,1)):
        rect(c,x-5,52,x+5,58,INK)
        rect(c,x-4,53,x+4,56,STEEL)
        oval(c,x+side*3,55,1.3,1.3,LIGHT)
    # Formed sheet metal curves inward at the bottom instead of ending in
    # a sharp polygonal corner. The top lip remains the walking surface.
    shell=bezier_path([(16,30),(21,42),(28,60),(34,65),
                       (37,68),(43,69),(49,69),
                       (87,69),(137,69),(175,69),
                       (182,69),(188,68),(191,64),
                       (199,49),(205,37),(208,30)],samples=9)
    polygon(c,shell,INK)
    face=bezier_path([(20,36),(24,46),(31,60),(37,64),
                      (40,66),(45,66),(51,66),
                      (90,66),(134,66),(174,66),
                      (181,66),(185,64),(187,61),
                      (196,45),(202,38),(204,36)],samples=9)
    polygon(c,face,RUST)
    # Wide enamel faces and a darker folded lower edge, not projected side walls.
    polygon(c,[(23,37),(201,37),(196,45),(29,45)],(164,106,63))
    polygon(c,[(37,61),(187,61),(184,65),(41,65)],(103,66,46))
    for x in (49,111,173):
        polygon(c,[(x-4,38),(x+4,38),(x+7,65),(x-1,65)],INK)
        polygon(c,[(x-2,39),(x+2,39),(x+5,64),(x+1,64)],STEEL)
        line(c,[(x-2,40),(x+1,63)],1,LIGHT)
        rivets(c,[(x,41),(x+3,62)])
    rect(c,15,28,209,35,INK)
    rect(c,15,28,209,30,LIGHT)
    rect(c,17,30,207,33,(93,121,121))
    for x in (24,70,111,152,200):
        oval(c,x,31.8,1.0,1.0,INK)
    # Small mine inventory plate and restrained scuffs on the bin itself.
    rect(c,78,47,98,57,INK)
    rect(c,80,49,96,55,(180,157,110))
    line(c,[(83,52),(92,52)],1,INK)
    for a,b in (((36,49),(38,54)),((60,58),(68,57)),((145,47),(142,50)),
                ((186,46),(182,51)),((116,58),(123,59))):
        line(c,[a,b],.85,(194,134,85))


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
    """Compressed-air header with flanges, shutoffs and connected gauges."""
    # Preserve the two downturned legs and the original outer envelope.
    center = [(10,68),(10,34),(25,16),(295,16),(312,34),(312,68)]
    line(c,center,17,INK)
    line(c,[(10,69),(10,34),(25,16),(295,16),(312,34),(312,69)],11,STEEL)
    line(c,[(8,66),(8,35),(23,13),(298,13),(309,33)],2.3,LIGHT)
    line(c,[(13,68),(13,36),(27,19.5),(292,19.5),(315,35),(315,68)],2.1,(48,67,71))
    line(c,[(11,34),(25,16),(295,16),(312,34)],1.0,(109,139,137))
    # The ends have machined collars within the original vertical extent.
    for x in (10,312):
        rect(c,x-7,59,x+7,68,INK)
        rect(c,x-6,60,x+6,67,STEEL)
        rect(c,x-6,60,x+6,61.3,LIGHT)
        line(c,[(x-5,65.6),(x+5,65.6)],1.0,(35,49,52))
    # Bolted unions break up the long pipe without changing its position.
    for x in (45,104,166,224,280):
        rect(c,x,6,x+7,26,INK)
        rect(c,x+.9,7,x+6.1,25,RUST)
        rect(c,x+.9,7,x+2.5,25,(185,124,78))
        rect(c,x+5.4,8,x+6.5,24,(91,60,42))
        for y in (9,23):
            oval(c,x+3.6,y,1.35,1.35,INK)
            oval(c,x+3.35,y-.3,.5,.5,LIGHT)
    # T-fittings and closed gauge stems. Ivory dial faces are readable at
    # map scale, with a red limit sector and a separately drawn needle.
    for x,angle in ((73,-pi/3),(195,-.68)):
        rect(c,x-5,13,x+5,23,INK)
        rect(c,x-4,14,x+4,22,LIGHT)
        line(c,[(x,21),(x,45)],4.8,INK)
        line(c,[(x,23),(x,45)],2.4,(159,175,169))
        rect(c,x-3.6,40,x+3.6,45,INK)
        rect(c,x-2.8,41,x+2.8,44,RUST)
        oval(c,x,53,10,10,INK)
        oval(c,x,53,8.8,8.8,STEEL)
        ring(c,x,53,8.4,1.1,LIGHT)
        oval(c,x,53,6.8,6.8,(222,219,191))
        for j in range(7):
            a=pi*.78+j*pi*1.44/6
            color=(157,60,45) if j>=5 else INK
            line(c,[(x+5.2*cos(a),53+5.2*sin(a)),
                    (x+6.15*cos(a),53+6.15*sin(a))],.7,color)
        line(c,[(x-1.4*cos(angle),53-1.4*sin(angle)),
                (x+4.5*cos(angle),53+4.5*sin(angle))],.85,INK)
        oval(c,x,53,1.1,1.1,INK)
    # Compact handwheel-operated isolators are attached to the header's
    # valve bodies, not floating underneath the pipe.
    for x in (134,251):
        polygon(c,[(x-9,10),(x+9,10),(x+7,22),(x+4,27),
                   (x-4,27),(x-7,22)],INK)
        polygon(c,[(x-7,11),(x+7,11),(x+5,21),(x+3,25),
                   (x-3,25),(x-5,21)],RUST)
        line(c,[(x-5,12),(x+5,12)],1.4,OCHRE)
        rect(c,x-3,25,x+3,34,INK)
        rect(c,x-1.4,26,x+1.4,34,LIGHT)
        ring(c,x,42,9,3,INK)
        ring(c,x,42,8,1.7,OCHRE)
        for a in (0,pi/2,pi,3*pi/2):
            line(c,[(x,42),(x+7*cos(a),42+7*sin(a))],1.6,RUST)
        oval(c,x,42,2.6,2.6,INK)
        oval(c,x,42,1.4,1.4,LIGHT)
        # A short square drive connects the wheel hub to the stem.
        rect(c,x-1.6,33,x+1.6,42,STEEL)


PIECES = {
    "mine_lamp": Piece((0, 0, 48, 76), lamp, px=1.5),
    "mine_air_line": Piece((0, 0, 320, 76), air_line, px=1.5),

    "mine_falling_crystal": Piece((0, 0, 48, 64), falling_crystal, px=1.5),

    "mine_headframe": Piece((0, 0, 320, 292), headframe, px=1.5),
    "mine_stair_house": Piece((0, 0, 132, 140), stair_house, px=1.5),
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
split_door(PIECES, "mine_stair_house", "mine_stair_door", (DoorLeaf((43, 43, 89, 140)),))

TARGETS = targets(PIECES, {})


def _publish_fan(out_dir, **opts):
    """Publish a small baked idle cycle for the ordinary PropVisual loader.

    The rotor is the only moving geometry. Ordinary scenery currently loads
    baked pages rather than part-only sheets; the existing idle animator
    already advances these frames without additional engine or map code.
    """
    del opts
    name = "mine_fan"
    piece = PIECES[name]
    fw, fh = frame_size(piece)

    def render_frame(anim, i, n):
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return draw(name, Piece(piece.frame, lambda c, k: fan(c, k, i/n),
                                px=piece.px, traits=piece.traits), {})

    def frame_meta(anim, i, n):
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}},
                "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=name, rows=FAN_ROWS, render_fn=render_frame,
                          out_dir=out_dir, frame_size=(fw, fh),
                          frame_meta_fn=frame_meta, auto_crop=False,
                          actor_metadata=TARGETS[name]["actor_metadata"])
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet",
                                     "yaml", "ron", "actor", "preview")]


TARGETS["mine_fan"].update(render=_publish_fan, rows=FAN_ROWS)
