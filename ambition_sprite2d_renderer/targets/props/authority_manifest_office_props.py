"""Draw the waiting chairs, counters and filing equipment in the Manifest Office."""

import numpy as np

from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GOLD, GOLD_LIGHT, IRON, MAROON, NAVY, NAVY_LIGHT, PAL, PAPER,
    PLAZA_INK, STEEL, STEEL_DARK, STEEL_LIGHT, STONE_LIGHT, STONE_SHADE, WOOD,
    WOOD_DARK, outline, paint_layer, rivet, triangle,
)
from ._district_props import Piece, targets
from ._town_kit import box


# Local frames let other rooms place these furnishings.
OFFICE_CHAIR_FRAME = (0, 0, 58, 92)
OFFICE_CHAIR_LEFT = 4
OFFICE_CHAIR_WIDTH = 50
OFFICE_CHAIR_SEAT_Y = 48
OFFICE_CHAIR_FOOT_Y = 84
OFFICE_TICKET_FRAME = (0, 0, 72, 166)
OFFICE_TICKET_X = 36
OFFICE_TICKET_FOOT_Y = 158
OFFICE_BOARD_FRAME = (0, 0, 268, 148)
OFFICE_PIGEONHOLES_FRAME = (0, 0, 296, 148)
OFFICE_STAMP_FRAME = (0, 0, 76, 88)
OFFICE_COUNTER_FRAME = (0, 0, 344, 184)
OFFICE_COUNTER_LEFT = 4
OFFICE_COUNTER_TOP = 124
#: Of a height that its clerk stands behind: 104 cm.
OFFICE_COUNTER_FOOT = 180
OFFICE_CABINET_LOW_FRAME = (0, 0, 168, 136)
OFFICE_CABINET_TALL_FRAME = (0, 0, 192, 264)
OFFICE_CABINET_LEFT = 4
OFFICE_CABINET_TOP = 4
OFFICE_TRAY_FRAME = (0, 0, 88, 52)
OFFICE_TRAY_LEFT = 4
OFFICE_TRAY_TOP = 4


def office_chair(c, k):
    """A compact, right-facing upholstered waiting chair; seat at y=48."""
    def draw(p):
        y, foot = OFFICE_CHAIR_SEAT_Y, OFFICE_CHAIR_FOOT_Y
        # Four legs, rear pair inset to suggest depth. No floor shadow.
        for x, dx in ((13, -1), (45, 1)):
            p.line([(x+4,y+4),(x+4+dx,foot-4)],3.4,STEEL_DARK)
            p.rect(x+1+dx,foot-6,x+7+dx,foot-3,BRONZE_DARK)
        p.line([(12,y+9),(46,y+9)],3.5,IRON)
        for x, dx in ((9,-2),(47,2)):
            p.line([(x,y+7),(x+dx,foot-3)],4.2,IRON)
            p.line([(x-.8,y+9),(x+dx-.8,foot-4)],1,STEEL_LIGHT)
            p.rect(x+dx-3,foot-3,x+dx+3,foot,BRONZE_DARK)
        # Rear uprights visibly meet the seat and support a curved back.
        p.line([(11,y+8),(9,18)],4,IRON)
        p.line([(19,y+4),(17,15)],3.8,BRONZE_DARK)
        outline(p,[(7,8),(12,5),(23,7),(25,12),(23,35),(20,41),(9,43),(6,38)],NAVY,PLAZA_INK,1.5)
        outline(p,[(10,10),(19,10),(22,14),(20,33),(17,38),(10,39)],(69,85,137),STEEL_DARK,.8)
        p.line([(10,12),(9,26),(11,35)],1.2,NAVY_LIGHT)
        p.line([(20,12),(19,34),(16,37)],.8,BRONZE)
        p.line([(14,15),(14,34)],.8,(44,59,108))
        # Thin metal seat shell, sprung blue cushion. Top is the old ledge.
        p.rect(4,y+3,54,y+11,IRON)
        p.poly([(4,y+2),(8,y),(50,y),(54,y+2),(53,y+7),(7,y+7)],NAVY)
        p.rect(8,y,50,y+1.7,NAVY_LIGHT)
        p.line([(8,y+5),(50,y+5)],1,BRONZE)
        for x in (11,48): rivet(p,x,y+9,1.2)
    paint_layer(c,draw)


def office_ticket_dispenser(c, k):
    """Maroon enamel take-a-number machine, with an accessible paper slot."""
    def draw(p):
        x, g = OFFICE_TICKET_X, OFFICE_TICKET_FOOT_Y
        outline(p,[(x-19,g),(x-19,g-5),(x-11,g-10),(x+11,g-10),(x+19,g-5),(x+19,g)],STEEL_DARK,PLAZA_INK,1)
        p.rect(x-18,g-5,x+18,g-3,BRONZE)
        p.rect(x-6,49,x+6,g-9,IRON)
        p.rect(x-4,51,x-1,g-12,STEEL_LIGHT)
        p.rect(x-8,65,x+8,72,BRONZE_DARK)
        p.rect(x-8,g-17,x+8,g-11,BRONZE)
        outline(p,[(8,20),(13,9),(21,5),(52,5),(64,15),(64,51),(58,63),(15,63),(8,56)],MAROON,PLAZA_INK,1.8)
        p.poly([(52,7),(62,16),(62,51),(56,61),(49,61),(51,17)],(83,30,54))
        p.poly([(12,20),(17,11),(47,9),(52,15),(51,53),(14,55)],(147,52,70))
        p.line([(15,20),(20,13),(43,13)],1.5,(193,86,96))
        p.ellipse(32,28,13,13,BRONZE_DARK)
        p.ellipse(32,28,11.5,11.5,GOLD)
        p.ellipse(32,28,8.3,8.3,NAVY)
        triangle(p,32,28,5.5,GOLD_LIGHT)
        p.rect(16,43,49,53,IRON)
        p.rect(18,44,47,47,BRONZE)
        # A roll of numbered slips, with a visible perforation and tear edge.
        outline(p,[(24,47),(42,47),(41,71),(37,73),(33,70),(29,73),(24,70)],PAPER,BRONZE_DARK,.7)
        p.line([(26,52),(39,52)],.8,STONE_SHADE)
        for x0 in (27,30,33,36,39): p.rect(x0,62,x0+1,63,STONE_SHADE)
        for x0 in (17,49): rivet(p,x0,57,1.3)
    paint_layer(c,draw)


def office_serving_board(c, k):
    """Suspended display bezel. The number itself remains the map sign."""
    def draw(p):
        for x in (34,234):
            p.rect(x-3,4,x+3,48,IRON)
            p.rect(x-1.5,4,x,46,STEEL_LIGHT)
            p.rect(x-7,4,x+7,8,BRONZE_DARK)
            p.rect(x-5,40,x+5,49,BRONZE)
        outline(p,[(4,51),(12,44),(256,44),(264,51),(264,137),(256,144),(12,144),(4,137)],NAVY,PLAZA_INK,1.7)
        p.rect(12,49,256,55,BRONZE)
        p.rect(12,133,256,139,BRONZE_DARK)
        p.line([(13,50),(255,50)],1.2,GOLD_LIGHT)
        p.rect(16,59,252,129,STEEL_DARK)
        p.rect(21,64,247,124,(31,37,51))
        p.line([(22,123),(22,65),(246,65)],1.4,(82,92,111))
        for y in (69,75,81,87,93,99,105,111,117):
            p.line([(24,y),(244,y)],.4,(39,45,60))
        # Leave the centre empty and dark for the existing NOW SERVING label.
        for x in (17,251):
            for y in (55,133): rivet(p,x,y,2)
        p.ellipse(134,55,4,3.4,BRONZE_DARK)
        p.ellipse(134,54.6,2.1,1.7,(255,205,110))
    paint_layer(c,draw)


def office_pigeonholes(c, k):
    """Wall-mounted mail sorting grid, separate from the service desk."""
    def draw(p):
        outline(p,[(4,8),(12,4),(284,4),(292,10),(292,140),(4,140)],WOOD_DARK,PLAZA_INK,1.5)
        p.rect(8,8,288,12,(190,137,92))
        for row in range(4):
            for col in range(8):
                x,y = 10+35*col,13+31*row
                p.rect(x,y,x+33,y+29,(64,47,48))
                p.rect(x+2,y+2,x+31,y+27,(87,59,51))
                if (row*8+col)%5!=0:
                    for j in range(2+(row+col)%3):
                        a=x+4+j*4; h=8+(row*7+col*3+j*5)%11
                        outline(p,[(a,y+25-h),(a+13,y+23-h),(a+16,y+27),(a,y+27)],PAPER if j%2 else (205,190,170),WOOD_DARK,.6)
                        p.line([(a+2,y+28-h),(a+9,y+27-h)],.65,STONE_SHADE)
                p.rect(x,y+26,x+33,y+29,WOOD)
                p.rect(x+11,y+26,x+22,y+28,BRONZE)
        p.rect(5,136,291,142,WOOD)
        p.line([(6,137),(290,137)],1.1,(186,130,81))
    paint_layer(c,draw)


def office_counter(c, k):
    """Local service desk; transparent partition with a real open slot."""
    x0, x1, top, g = 4, 340, OFFICE_COUNTER_TOP, OFFICE_COUNTER_FOOT
    # Glass behind the framing. The original 60x30 slot remains transparent.
    pane = c.mask(box(8,4,328,top))-c.mask(box(148,top-30,208,top))
    c.put(np.clip(pane,0,1),(181,211,231),.17)
    def draw(p):
        # The desk's old walkable cap is exactly top=124, width=336.
        outline(p,[(8,top+5),(328,top+5),(328,g-6),(322,g),(14,g),(8,g-6)],WOOD,PLAZA_INK,1.7)
        p.rect(10,top+12,22,g-7,(170,116,76))
        p.rect(316,top+12,326,g-7,WOOD_DARK)
        for a,b in ((30,113),(123,209),(219,306)):
            p.rect(a,top+14,b,g-11,WOOD_DARK)
            p.rect(a+2,top+16,b-2,g-13,NAVY)
            p.rect(a+5,top+19,b-5,top+21.5,NAVY_LIGHT)
            p.line([(a+4,g-15),(a+4,top+18),(b-4,top+18)],1.1,BRONZE)
            p.line([(b-4,top+22),(b-4,g-15),(a+4,g-15)],1,STEEL_DARK)
        p.ring(166,top+30,10,1.2,GOLD)
        triangle(p,166,top+30,6.5,GOLD_LIGHT)
        p.rect(14,g-8,322,g,WOOD_DARK)
        p.rect(14,g-8,322,g-6,BRONZE)
        # Recessed wooden worktop and bronze edge.
        p.rect(x0,top,x1,top+10,WOOD_DARK)
        p.rect(x0,top,x1,top+3,(200,154,105))
        p.rect(x0+2,top+3,x1-2,top+6,WOOD)
        p.line([(x0+2,top+7),(x1-2,top+7)],1.2,GOLD)
        # Partition mullions, edge seals and the metal frame around the hatch.
        for x in (8,328):
            p.rect(x-3,4,x+3,top,STEEL_DARK)
            p.rect(x-1,5,x+1,top-1,BRONZE)
        p.rect(8,4,328,9,STEEL_DARK)
        p.rect(9,5,327,6.6,BRONZE)
        p.rect(166,9,170,top-30,STEEL_DARK)
        p.line([(167,10),(167,top-31)],.9,BRONZE)
        p.line([(148,top),(148,top-30),(208,top-30),(208,top)],2.6,BRONZE_DARK)
        p.line([(149,top-28),(207,top-28)],.9,GOLD)
        # Reflections are thin, inside the two panes, not opaque fill.
        for x,y in ((28,31),(251,24)):
            p.line([(x,y+30),(x+28,y)],1.4,(201,220,236))
            p.line([(x+8,y+31),(x+30,y+8)],.8,(165,195,218))
        # Two small stacks of paperwork belong to the desk dressing.
        for x in (48,99):
            p.poly([(x,top-2),(x+7,top-10),(x+35,top-10),(x+40,top-2)],PAPER)
            p.line([(x+6,top-3),(x+35,top-3)],.8,STONE_SHADE)
    paint_layer(c,draw)


def office_stamp(c, k):
    """The oversized rubber stamp, detachable from the counter."""
    def draw(p):
        x,g=38,80
        outline(p,[(9,g-7),(13,g-18),(63,g-18),(67,g-7),(67,g),(9,g)],MAROON,PLAZA_INK,1.5)
        p.rect(11,g-5,65,g-1,(175,47,54))
        p.rect(14,g-16,62,g-13,BRONZE)
        p.poly([(21,g-18),(30,32),(30,24),(46,24),(46,32),(55,g-18)],WOOD_DARK)
        p.poly([(30,29),(34,27),(34,g-19),(25,g-19)],(165,108,66))
        outline(p,[(20,12),(26,7),(50,7),(56,13),(56,24),(49,31),(27,31),(20,24)],MAROON,PLAZA_INK,1.4)
        p.line([(24,13),(29,10),(47,10)],1.5,(193,86,96))
        p.rect(28,29,48,33,BRONZE_DARK)
        p.rect(29,29,47,30.5,GOLD)
    paint_layer(c,draw)


def _file_drawer(p,x0,y0,x1,y1,*,rear=False,variant=0):
    face=(67,79,109) if rear else (94,111,147)
    edge=(44,49,71) if rear else STEEL_DARK
    hi=(110,121,150) if rear else (162,174,197)
    p.rect(x0,y0,x1,y1,edge)
    p.rect(x0+1.5,y0+1.5,x1-1.5,y1-1.5,face)
    p.line([(x0+2,y1-3),(x0+2,y0+2),(x1-2,y0+2)],1.1,hi)
    cx=(x0+x1)/2;cy=(y0+y1)/2
    p.rect(cx-7,cy-8,cx+7,cy-2,BRONZE_DARK)
    p.rect(cx-5,cy-7,cx+5,cy-3,(181,176,165) if rear else PAPER)
    p.line([(cx-3,cy-5),(cx+3-variant,cy-5)],.6,STONE_SHADE)
    p.rect(cx-9,cy+2,cx+9,cy+7,edge)
    p.line([(cx-7,cy+3),(cx+7,cy+3)],1.7,BRONZE if rear else GOLD)
    p.ellipse(x1-5,cy,1.2,1.2,edge)


def filing_cabinets(c,k):
    """Fixed background drawer wall; the two climbable cabinets are separate."""
    def draw(p):
        outline(p,[(1236,40),(1583,40),(1583,639),(1236,639)],(42,51,79),PLAZA_INK,1.5)
        for row in range(17):
            y=44+34*row
            for col in range(9):
                x=1240+38*col
                _file_drawer(p,x,y,x+36,y+32,rear=True,variant=(row+col)%3)
        for x in (1236,1353,1467,1580):
            p.rect(x,40,x+3,639,STEEL_DARK)
            p.line([(x+1,43),(x+1,637)],1,(91,105,138))
        p.rect(1236,40,1584,44,BRONZE_DARK)
    paint_layer(c,draw)


def _office_cabinet(c,width,height):
    """Standalone climbable cabinet with cap at local y=4, no hidden ledges."""
    def draw(p):
        x0,x1,top,g=4,width+4,4,height+4
        p.rect(x0,top,x1,g,STEEL_DARK)
        p.rect(x0+3,top+3,x1-12,g-3,STEEL)
        p.poly([(x1-12,top+5),(x1,top+2),(x1,g),(x1-12,g-6)],(53,65,94))
        cols=3 if width==160 else 4
        rows=3 if height==128 else 7
        dx=(width-20)/cols;dy=(height-20)/rows
        for row in range(rows):
            for col in range(cols):
                a=x0+5+col*dx;b=top+9+row*dy
                _file_drawer(p,a,b,a+dx-2,b+dy-2,variant=(row+col)%3)
        p.rect(x0,g-7,x1,g,STEEL_DARK)
        p.line([(x0+3,g-6),(x1-3,g-6)],1.1,BRONZE)
        # Solid top, bright upper face equals the collision line.
        p.rect(x0,top,x1,top+7,STEEL_DARK)
        p.rect(x0,top,x1,top+2,STONE_LIGHT)
        p.rect(x0+2,top+2,x1-2,top+4,STEEL_LIGHT)
        p.rect(x0+2,top+5,x1-2,top+6,BRONZE)
    paint_layer(c,draw)


def office_cabinet_low(c,k):
    _office_cabinet(c,160,128)


def office_cabinet_tall(c,k):
    _office_cabinet(c,184,256)


def office_file_tray(c,k):
    """A projecting drawer on rails, the middle step in the filing route."""
    def draw(p):
        a,b,y=4,84,4
        # Metal drawer slides visibly reach the wall beneath the tray.
        for x in (a+7,b-12):
            p.line([(x,y+14),(x+8,y+36)],5,STEEL_DARK)
            p.line([(x+1,y+16),(x+8,y+34)],1.1,STEEL_LIGHT)
            p.rect(x+5,y+35,x+11,y+42,BRONZE_DARK)
        p.rect(a,y,b,y+16,STEEL_DARK)
        p.rect(a+2,y+3,b-2,y+13,STEEL)
        p.rect(a,y,b,y+2,STONE_LIGHT)
        p.rect(a+3,y+3,b-3,y+5,STEEL_LIGHT)
        p.rect(a+28,y+7,b-28,y+12,STEEL_DARK)
        p.line([(a+30,y+8),(b-30,y+8)],1.8,GOLD)
        for x in (a+5,b-5): rivet(p,x,y+11,1.4)
    paint_layer(c,draw)


PIECES: dict[str, Piece] = {
    "authority_office_counter": Piece(OFFICE_COUNTER_FRAME, office_counter, traits=("furniture", "counter")),
    "authority_filing_cabinets": Piece((1210, 32, 1588, 644), filing_cabinets),
    "authority_office_chair": Piece(OFFICE_CHAIR_FRAME, office_chair, traits=("furniture", "chair"), contacts=(("seat", (29, 49)), ("front", (58, 49)),)),
    "authority_ticket_dispenser": Piece(OFFICE_TICKET_FRAME, office_ticket_dispenser, traits=("fixture", "dispenser")),
    "authority_serving_board": Piece(OFFICE_BOARD_FRAME, office_serving_board, traits=("fixture", "display")),
    "authority_office_pigeonholes": Piece(OFFICE_PIGEONHOLES_FRAME, office_pigeonholes, traits=("furniture", "shelf")),
    "authority_office_stamp": Piece(OFFICE_STAMP_FRAME, office_stamp, traits=("office", "stamp")),
    "authority_filing_cabinet_low": Piece(OFFICE_CABINET_LOW_FRAME, office_cabinet_low, traits=("furniture", "cabinet")),
    "authority_filing_cabinet_tall": Piece(OFFICE_CABINET_TALL_FRAME, office_cabinet_tall, traits=("furniture", "cabinet")),
    "authority_file_tray": Piece(OFFICE_TRAY_FRAME, office_file_tray, traits=("furniture", "drawer")),
}

TARGETS = targets(PIECES, PAL)
