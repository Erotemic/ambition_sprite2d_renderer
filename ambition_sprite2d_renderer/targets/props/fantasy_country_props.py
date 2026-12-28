"""Draw scenery for the burial chambers and the high road."""

from __future__ import annotations

import math
from dataclasses import replace
from functools import partial


from ._botanical_art import rye_parts, sedge_parts
from ._severable_art import draw_layers, layer_anchors
from ._district_props import INK, Piece, targets
from ._finish import rod
from ._town_kit import box, scale
from .castle_godwin import lettering


STONE_EDGE = (49, 54, 56)
ALPINE_STONE = (100, 119, 126)
BURIAL_STONE = (121, 112, 94)


def polygon(canvas, points, color):
    canvas.put(canvas.mask(lambda pen: pen.poly(points)), color)


def line(canvas, points, width, color):
    canvas.put(canvas.mask(lambda pen: pen.line(points, width)), color)


def oval(canvas, x, y, rx, ry, color):
    canvas.put(canvas.mask(lambda pen: pen.ellipse(x, y, rx, ry)), color)


def rect(canvas, x0, y0, x1, y1, color):
    canvas.put(canvas.mask(box(x0, y0, x1, y1)), color)


def stone_face(c, points, color, tag, *, bevel=1.5, wear=True):
    """Draw a stone with inset edges and light on the upper left face."""
    m = c.mask(lambda p: p.poly(points))
    c.put(m, scale(color, .53))
    cx = sum(x for x, _ in points) / len(points)
    cy = sum(y for _, y in points) / len(points)
    inner = []
    for x, y in points:
        d = math.hypot(x-cx, y-cy)
        t = min(.22, bevel / max(d, .01))
        inner.append((x+(cx-x)*t, y+(cy-y)*t))
    c.put(c.mask(lambda p: p.poly(inner)) * m, color)
    # The winding of the polygon gives the outward edge normal.
    winding = sum(x0*y1-y0*x1 for (x0,y0),(x1,y1) in zip(points,points[1:]+points[:1]))
    for i, (a, b) in enumerate(zip(points, points[1:]+points[:1])):
        dx, dy = b[0]-a[0], b[1]-a[1]
        normal_light = (dx-dy) * (1 if winding > 0 else -1) / max(math.hypot(dx,dy), .01)
        shade = scale(color, 1.32 if normal_light > .15 else .69)
        c.put(c.mask(lambda p: p.poly([a,b,inner[(i+1)%len(inner)],inner[i]]))*m, shade)
    if wear:
        rng = c.rand(tag, "stone wear")
        x0,x1 = min(x for x,_ in points),max(x for x,_ in points)
        y0,y1 = min(y for _,y in points),max(y for _,y in points)
        scratches = [(rng.uniform(x0,x1),rng.uniform(y0,y1),rng.uniform(.8,3.8)) for _ in range(8)]
        c.put(c.mask(lambda p: [p.line([(x,y),(x+d,y-.5)],.55) for x,y,d in scratches])*m, scale(color,.77), .63)
    return m


def rock_surface(c, outline, facets, color, tag):
    """Draw rock faces and a shared pattern of sediment and fractures."""
    m = c.mask(lambda p:p.poly(outline))
    c.put(m, color)
    for pts, value in facets:
        c.put(c.mask(lambda p:p.poly(pts))*m, scale(color,value))
    c.tone(m*(c.noise((tag,"grain"),23,17,3)-.5), .21)
    return m


def crack(c, pts, clip, color=STONE_EDGE, width=1.25):
    c.put(c.mask(lambda p:p.line(pts,width))*clip, color, .89)
    c.put(c.mask(lambda p:p.line([(x-.7,y+.65) for x,y in pts],.65))*clip,(172,180,171),.58)


def lichen(c, x, y, r, clip, tag):
    rng=c.rand(tag,"lichen")
    spots=[(x,y,r)]
    for _ in range(7):
        a=rng.uniform(0,math.tau);d=rng.uniform(.3,1.1)*r
        spots.append((x+math.cos(a)*d,y+math.sin(a)*d*.64,rng.uniform(.24,.65)*r))
    c.put(c.mask(lambda p:[p.ellipse(px,py,s,s*.63) for px,py,s in spots])*clip,(102,119,80),.86)
    c.put(c.mask(lambda p:[p.ellipse(px-s*.18,py-s*.12,s*.63,s*.37) for px,py,s in spots])*clip,(177,183,129),.77)


def rubble(c,x,y,rx,h,tag,color=ALPINE_STONE):
    pts=[(x-rx,y),(x-rx*.9,y-h*.43),(x-rx*.4,y-h),(x+rx*.46,y-h*.88),(x+rx,y-h*.29),(x+rx*.75,y)]
    m=stone_face(c,pts,color,tag,bevel=.9)
    polygon(c,[(x-rx*.4,y-h),(x+rx*.46,y-h*.88),(x+rx*.22,y-h*.4),(x-rx*.65,y-h*.35)],scale(color,1.19))
    polygon(c,[(x+rx*.46,y-h*.88),(x+rx,y-h*.29),(x+rx*.75,y),(x+rx*.22,y-h*.4)],scale(color,.72))
    return m


def arch_blocks(c, cx, spring, rx, ry, thick, bottom, color, tag, *, count=11):
    """Draw the voussoirs and courses around an open passage."""
    rng=c.rand(tag,"masonry")
    def pt(a,xr,yr):return cx+xr*math.cos(a),spring-yr*math.sin(a)
    # Put recessed mortar behind the stones. Keep the passage transparent.
    angles = [math.pi*i/(count*3) for i in range(count*3+1)]
    polygon(c, [pt(a,rx-1,ry-1) for a in angles] +
            [pt(a,rx-thick+.5,ry-thick+.5) for a in reversed(angles)],
            scale(color,.46))
    for side in (-1,1):
        # The courses have slightly different heights and offset joints.
        x0,x1=sorted((cx+side*(rx-thick),cx+side*rx))
        rect(c,x0+.5,spring,x1-.5,bottom,scale(color,.46))
        y=spring; i=0
        while y<bottom:
            y1=min(bottom,y+rng.uniform(13,20));shift=rng.uniform(-.8,.8)
            pts=[(x0+shift,y+.5),(x1-.5+shift,y),(x1+shift,y1-.6),(x0+.5+shift,y1)]
            stone_face(c,pts,scale(color,rng.uniform(.91,1.12)),(tag,side,i));y=y1;i+=1
    for i in range(count):
        a,b=math.pi*i/count,math.pi*(i+1)/count
        pad=.012
        pts=[pt(a+pad,rx,ry),pt((a+b)*.5,rx+.35,ry+.35),pt(b-pad,rx,ry),pt(b-pad,rx-thick,ry-thick),pt(a+pad,rx-thick,ry-thick)]
        stone_face(c,pts,scale(color,rng.uniform(.88,1.13)),(tag,"arch",i),bevel=1.25)
    # The keystone and plinths make the stone support clear.
    stone_face(c,[(cx-thick*.37,spring-ry-1),(cx+thick*.37,spring-ry-1),(cx+thick*.27,spring-ry+thick+2),(cx-thick*.27,spring-ry+thick+2)],scale(color,1.15),(tag,"key"))
    for side in (-1,1):
        a,b=sorted((cx+side*(rx-thick),cx+side*rx))
        stone_face(c,[(a-1.5,bottom-7),(b+1.5,bottom-7),(b+2,bottom),(a-2,bottom)],scale(color,.9),(tag,"foot",side),bevel=1)


def grave_niche(c, _):
    # A stone-lined recess, with a low burial chest under the arch.
    outer=[(4,110),(5,54),(13,33),(28,17),(49,6),(78,5),(99,13),(117,29),(124,54),(124,110)]
    m=rock_surface(c,outer,[( [(5,54),(13,33),(28,17),(49,6),(63,8),(19,47),(13,110),(4,110)],1.2), ([(78,5),(99,13),(117,29),(124,54),(124,110),(108,110),(110,42)],.7)],BURIAL_STONE,"grave")
    polygon(c,[(22,109),(22,53),(33,34),(49,22),(76,21),(92,31),(106,53),(106,109)],(41,43,43))
    polygon(c,[(31,107),(31,57),(43,39),(61,32),(80,36),(97,55),(97,107)],(56,55,51))
    for y in (61,79,97):line(c,[(32,y),(96,y+1)],.8,(44,44,41))
    arch_blocks(c,64,55,56,48,15,110,BURIAL_STONE,"niche")
    # The chest lid has a top, bevel and front plane.
    stone_face(c,[(35,94),(91,94),(91,108),(35,108)],(115,105,83),"niche chest")
    polygon(c,[(32,94),(40,86),(83,84),(95,91),(90,98),(36,98)],(151,139,109))
    line(c,[(33,94),(40,87),(82,85)],1.15,(193,178,139))
    line(c,[(37,99),(90,99)],1.35,(73,65,52))
    for x in (46,64,82):
        line(c,[(x-3,103),(x,100),(x+3,103),(x,106),(x-3,103)],.8,(180,154,102))
    for x,y,r in [(14,94,3.8),(112,95,4),(30,24,2.4)]:lichen(c,x,y,r,m,(x,y))


def strata(c, _):
    outline=[(1,119),(5,72),(20,54),(27,32),(47,23),(76,12),(95,8),(119,18),(132,32),(138,52),(133,76),(142,119)]
    m=rock_surface(c,outline,[([(5,72),(20,54),(27,32),(47,23),(76,12),(95,8),(119,18),(105,40),(53,60),(27,81)],1.23), ([(105,40),(119,18),(132,32),(138,52),(133,76),(142,119),(110,119),(98,85)],.72), ([(1,119),(5,72),(27,81),(53,60),(76,77),(70,119)],.87)],ALPINE_STONE,"strata")
    # The sediment bends at the fracture between the front and side faces.
    for i,(y,col) in enumerate([(37,(144,157,157)),(52,(83,102,113)),(67,(156,151,130)),(83,(79,97,104)),(101,(125,134,132))]):
        pts=[(0,y+21),(22,y+13),(50,y+3),(75,y-4),(105,y-12),(143,y-2)]
        c.put(c.mask(lambda p:p.line(pts,5.2 if i%2==0 else 3.2))*m,col,.8)
        c.put(c.mask(lambda p:p.line([(x,y-2) for x,y in pts],.7))*m,scale(col,1.23),.8)
    for pts in [[(39,28),(34,47),(45,61),(41,83),(53,105)],[(96,10),(92,33),(104,40),(97,67),(110,86),(107,117)],[(12,91),(24,88),(34,99)]]:crack(c,pts,m)
    for i,(x,y,r,h) in enumerate([(11,118,10,8),(30,119,13,12),(58,119,7,6),(121,119,13,13),(135,119,6,6)]):rubble(c,x,y,r,h,("talus",i),scale(ALPINE_STONE,.9+i*.04))
    for x,y,r in [(27,62,3.5),(74,79,4.5),(111,101,4)]:lichen(c,x,y,r,m,(x,y))


def _pine(c,x,top,height,span,tag,color):
    rng=c.rand(tag,"pine");floor=top+height
    # Taper the trunk and join the root flare to the trunk.
    polygon(c,[(x-4,floor),(x-2,top+height*.12),(x+1,top+height*.12),(x+3,floor-3),(x+7,floor),(x+2,floor-1),(x-1,floor)],(78,75,61))
    line(c,[(x-2,floor-2),(x-1,top+height*.26)],.9,(137,124,94))
    # Draw the low boughs first. Upper boughs overlap the branch bases.
    for i in reversed(range(7)):
        t=(i+1)/8;y=top+height*(.11+.79*t);w=span*(.17+.83*t)*rng.uniform(.87,1.1)
        tip=y-height*(.17 if i else .13)
        left=[(x,tip),(x-w*.22,y-height*.065),(x-w*.49,y-height*.035),(x-w*.46,y-height*.018),(x-w*.77,y-height*.004),(x-w*.69,y+1),(x-w,y+height*.025),(x-w*.57,y+height*.039),(x-w*.39,y+height*.024),(x-w*.25,y+height*.047),(x,y+height*.025)]
        right=[(x,tip),(x+w*.22,y-height*.068),(x+w*.53,y-height*.032),(x+w*.48,y-height*.016),(x+w*.77,y),(x+w*.71,y+height*.017),(x+w*.94,y+height*.039),(x+w*.51,y+height*.05),(x+w*.34,y+height*.029),(x+w*.13,y+height*.048),(x,y+height*.025)]
        polygon(c,left+right[::-1],scale(color,.72+i*.022))
        polygon(c,left,scale(color,1.13-i*.022))
        polygon(c,[(x,tip),(x-w*.25,y-height*.04),(x-w*.67,y+height*.02),(x-w*.29,y+height*.007),(x,y-height*.012)],scale(color,1.26-i*.018))
        line(c,[(x-w*.55,y+height*.012),(x-w*.23,y-height*.022),(x,y-height*.063)],.65,scale(color,1.43-i*.018))
        for j in range(3):
            u=rng.uniform(.15,.8);s=rng.choice((-1,1));a=x+s*w*u;b=y-height*.02+u*height*.036
            line(c,[(a,b),(a+s*w*.1,b-height*.025)],.65,scale(color,1.08 if s<0 else .88))
    polygon(c,[(x,top),(x-4,top+height*.115),(x-1,top+height*.097),(x-7,top+height*.17),(x,top+height*.145),(x+7,top+height*.18),(x+3,top+height*.095)],scale(color,1.06))


def pines(c, _):
    _pine(c,99,4,150,32,"far tall",(64,105,100))
    _pine(c,48,24,132,29,"near tall",(58,99,84))
    _pine(c,118,60,96,22,"far short",(74,116,100))
    _pine(c,24,82,74,19,"near short",(77,120,92))


def shelter_face(c, _):
    outline=[(2,131),(9,95),(23,75),(43,58),(56,35),(82,16),(106,7),(145,10),(173,17),(195,46),(221,57),(230,88),(230,131)]
    facets=[([(2,131),(9,95),(23,75),(43,58),(56,35),(82,16),(106,7),(145,10),(140,31),(91,47),(52,76),(26,131)],1.19), ([(145,10),(173,17),(195,46),(221,57),(230,88),(230,131),(194,131),(179,82),(159,45),(140,31)],.72), ([(26,131),(52,76),(91,47),(140,31),(159,45),(179,82),(194,131)],.93)]
    m=rock_surface(c,outline,facets,ALPINE_STONE,"shelter")
    # Rock layers run around the natural opening, not across the cave mouth.
    for y,w,col in [(44,3,(139,150,149)),(65,5,(124,138,141)),(90,3,(83,102,112)),(115,3,(134,144,138))]:
        pts=[(0,y+38),(40,y+16),(78,y+2),(137,y-14),(178,y-8),(233,y+22)]
        c.put(c.mask(lambda p:p.line(pts,w))*m,col,.75)
    for pts in [[(58,35),(63,49),(45,77),(53,101),(39,130)],[(147,12),(140,31),(159,45),(156,68)],[(201,52),(191,74),(207,95),(203,130)]]:crack(c,pts,m)
    mouth=[(66,131),(68,94),(74,77),(81,58),(104,46),(126,44),(143,53),(158,75),(166,99),(171,131)]
    polygon(c,mouth,(38,46,51))
    polygon(c,[(72,130),(76,95),(88,70),(110,57),(129,59),(146,77),(157,105),(160,131)],(24,31,37))
    polygon(c,[(66,131),(68,94),(74,77),(81,58),(104,46),(111,47),(87,66),(78,87),(76,110),(77,131)],(134,149,150))
    polygon(c,[(126,44),(143,53),(158,75),(166,99),(171,131),(160,131),(151,97),(143,77),(130,62),(110,57)],(62,76,85))
    # A wall of old boards shuts the mouth. The door stands in it.
    boards=c.mask(lambda p:p.poly([(74,131),(78,96),(90,72),(110,59),(128,61),(144,78),(155,105),(158,131)]))
    for i,x in enumerate(range(72,160,8)):
        c.put(boards*c.mask(lambda p:p.rect(x,56,x+8,131)),(52,38,31))
        c.put(boards*c.mask(lambda p:p.rect(x+.8,56,x+7.4,131)),((112,82,56),(99,72,51),(121,90,61))[i%3])
    for y in (84,116):
        c.put(boards*c.mask(lambda p:p.rect(70,y,162,y+6)),(74,53,40)); c.put(boards*c.mask(lambda p:p.rect(70,y,162,y+1.3)),(154,117,78))
    line(c,[(77,89),(81,69),(92,56),(108,48)],1.5,(169,179,174))
    for i,(x,y,r,h) in enumerate([(15,130,12,13),(36,131,18,19),(52,130,10,10),(183,131,10,12),(201,131,17,21),(221,131,8,9)]):rubble(c,x,y,r,h,("shelter rubble",i),scale(ALPINE_STONE,.91+i*.025))
    for x,y,r in [(33,88,4),(57,64,4.5),(185,100,5),(117,24,4)]:lichen(c,x,y,r,m,(x,y))


def junk_heap(c, _):
    # The imported wreckage is recognizable even when it is damaged.
    for i,(x,y,r,h) in enumerate([(20,98,17,15),(48,98,23,16),(85,98,29,12),(133,98,25,19)]):rubble(c,x,y,r,h,("junk base",i),(96,91,80))
    # A broken sheet-metal cabinet with a dented side and an open panel.
    polygon(c,[(24,40),(57,32),(81,40),(78,89),(27,94),(15,80)],(50,57,54))
    polygon(c,[(24,40),(57,32),(81,40),(49,50)],(149,148,123))
    polygon(c,[(49,50),(81,40),(78,89),(48,94)],(82,91,84))
    polygon(c,[(24,40),(49,50),(48,94),(17,80)],(109,119,109))
    polygon(c,[(26,47),(43,54),(43,83),(24,77)],(42,51,48))
    for y in (59,65,71):line(c,[(28,y),(40,y+4)],1.4,(158,142,96))
    line(c,[(49,51),(48,92)],1.2,(161,162,142))
    for x,y in [(53,54),(75,47),(72,84),(53,88)]:oval(c,x,y,1.2,1.2,(42,46,43))
    # A salvaged CRT with a cracked screen, depth and ventilation slots.
    polygon(c,[(54,30),(60,19),(103,16),(120,30),(122,66),(109,76),(56,75),(49,62)],(49,53,49))
    polygon(c,[(60,19),(103,16),(120,30),(108,33),(58,32)],(170,159,132))
    polygon(c,[(108,33),(120,30),(122,66),(109,76)],(105,104,88))
    polygon(c,[(54,30),(108,33),(109,76),(56,75),(49,62)],(143,137,110))
    c.put(c.mask(lambda p:p.poly([(60,37),(96,39),(101,44),(101,61),(96,66),(61,65),(56,60),(56,43)])),(34,51,51))
    polygon(c,[(60,39),(94,41),(98,45),(97,59),(64,63),(58,59),(58,44)],(57,83,79))
    line(c,[(60,42),(60,57),(64,60)],1.1,(122,156,139))
    line(c,[(78,41),(75,50),(82,54),(78,65)],.85,(25,39,39));line(c,[(75,50),(66,55)],.7,(25,39,39))
    for x in (63,69,75,81,87):line(c,[(x,70),(x+3,70)],1.0,(72,72,60))
    oval(c,102,70,1.5,1.5,(196,148,73))
    # The disconnected wheel has a visible rim and a dark rubber tire.
    oval(c,132,80,17,17,(44,47,45));oval(c,132,80,12,12,(119,123,113));oval(c,132,80,8,8,(62,72,69));oval(c,132,80,3.4,3.4,(165,159,137))
    for i in range(5):
        a=i*math.tau/5;line(c,[(132+4*math.cos(a),80+4*math.sin(a)),(132+11*math.cos(a),80+11*math.sin(a))],2.0,(142,145,134))
    polygon(c,[(74,82),(102,78),(111,85),(103,97),(75,96)],(126,116,87));line(c,[(76,83),(101,80),(108,85)],1.1,(185,168,116))
    # Cables drape over the damaged cabinet and terminate at the pile.
    for path,col in [([(64,73),(65,83),(58,90),(61,96),(86,96),(91,90)],(43,43,39)), ([(114,62),(119,70),(110,82),(112,94),(125,97)],(86,57,43))]:
        line(c,path,2.7,(42,44,40));line(c,[(x-.4,y-.5) for x,y in path],1,col)
    for x,y in [(91,90),(125,97)]:line(c,[(x,y),(x+4,y-1)],1.8,(180,139,77))


def rye_grass(c, _, part=None):
    """Paint the shared botanical components or one complete component."""
    draw_layers(c, rye_parts, part)


def moor_sedge(c, _, part=None):
    """Paint the shared botanical components or one complete component."""
    draw_layers(c, sedge_parts, part)


def flagstone_ledge(c, _):
    outline = [(0,0),(146,0),(143,11),(134,17),(97,19),(89,25),(42,19),(30,16),(13,18),(1,11)]
    m = rock_surface(c, outline, [([(1,2),(145,1),(135,6),(2,7)],1.33),
                                  ([(0,12),(52,13),(85,21),(144,10),(147,27),(0,28)],.69)],
                     (112,117,100), "ridge ledge")
    for x,y in ((29,4),(58,2),(92,5),(120,3)):
        crack(c, [(x,0),(x+2,y+4),(x-1,y+9),(x+1,26)],m,width=.9)
    for x,y in ((11,6),(52,13),(102,11),(128,8)):
        lichen(c,x,y,4,m,(x,y))


#: The crag's silhouette, clockwise from the ridge road's west end. The road
#: goes on west over the workshop's yard, so its west face is seen whole, against
#: the sky: a brow under the road, and an undercut below it.
CRAG_WEST = [(4,3),(19,24),(11,52),(23,78),(17,104),(26,131),(49,152),(58,186),(83,207),(91,246),(84,281),
             (66,309),(60,345),(40,376),(33,411),(12,441),(4,464)]
CRAG_EAST = [(146,3),(168,22),(178,58),(214,86),(243,96),(258,139),(292,158),(306,204),
             (347,224),(371,262),(379,309),(415,331),(436,371),(474,397),(495,434),(520,464)]


def ridge_buttress(c, _):
    """The crag under the ridge road, in the broad planes of the upland
    spurs behind it: pale faces to the light, slate in the clefts, moss where
    a plane lies back, and turf on what juts out."""
    rng = c.rand("ridge crag", "faces")
    outline = [(12,2),(52,0),(104,4)] + CRAG_EAST + CRAG_WEST[::-1]
    slate, dark, pale, moss = (104,117,107), (80,94,92), (150,151,118), (112,130,86)
    m = c.mask(lambda p: p.poly(outline))
    c.put(m, slate)
    planes = [
        # The brow under the road, and the undercut below it.
        ([(0,0),(74,0),(58,44),(88,84),(40,108),(0,88)], moss),
        ([(74,0),(150,0),(168,22),(140,60),(152,104),(88,84),(58,44)], pale),
        ([(0,84),(40,108),(88,84),(104,146),(76,214),(40,150)], dark),
        ([(150,0),(178,58),(214,86),(196,132),(152,104),(140,60)], slate),
        ([(214,86),(258,139),(292,158),(262,196),(220,176),(196,132)], pale),
        # The middle: one long cleft from the brow to the foot.
        ([(88,84),(152,104),(196,132),(172,196),(136,222),(104,146)], (118,128,106)),
        ([(104,146),(136,222),(122,300),(150,372),(96,350),(76,214)], dark),
        ([(196,132),(220,176),(262,196),(248,262),(196,284),(172,196)], slate),
        ([(136,222),(172,196),(196,284),(178,352),(150,372),(122,300)], pale),
        ([(292,158),(306,204),(347,224),(322,286),(248,262),(262,196)], (118,128,106)),
        # The skirts: two spurs run out east, their tops mossed.
        ([(347,224),(379,309),(415,331),(372,372),(322,286)], pale),
        ([(248,262),(322,286),(372,372),(300,392),(238,350),(196,284)], moss),
        ([(196,284),(238,350),(300,392),(286,470),(196,470),(178,352)], slate),
        ([(372,372),(415,331),(436,371),(474,397),(520,470),(380,470)], (118,128,106)),
        ([(300,392),(372,372),(380,470),(286,470)], dark),
        ([(76,214),(96,350),(60,470),(0,470),(40,376),(60,345),(84,281)], (92,105,98)),
        ([(96,350),(150,372),(178,352),(196,470),(60,470)], (118,128,106)),
    ]
    for pts, col in planes:
        face = c.mask(lambda p: p.poly(pts)) * m
        c.put(face, col)
        # One edge to the light, and a few beds that dip east across it.
        cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        c.put(c.mask(lambda p: p.poly([(cx+(x-cx)*.72+5, cy+(y-cy)*.72+7) for x, y in pts])) * face, scale(col, .93), .4)
        for _k in range(2):
            x0, y0, run = cx + rng.uniform(-38, 10), cy + rng.uniform(-30, 34), rng.uniform(26, 58)
            bed = [(x0, y0), (x0 + run * .5, y0 + run * .10 + rng.uniform(-3, 3)), (x0 + run, y0 + run * .30)]
            c.put(c.mask(lambda p: p.line(bed, 1.5)) * face, scale(col, .66), .8)
        for _k in range(3):
            x, y = cx + rng.uniform(-34, 34), cy + rng.uniform(-30, 30)
            c.put(c.mask(lambda p: p.poly([(x-5, y), (x-1, y-3), (x+5, y-1), (x+3, y+2)])) * face, scale(col, 1.17 if _k else .76))
    for pts in ([(88,84),(104,146),(76,214),(96,350)], [(152,104),(196,132),(172,196),(196,284),(178,352),(196,464)],
                [(262,196),(248,262),(322,286),(372,372),(380,464)], [(136,222),(122,300),(150,372)]):
        c.put(c.mask(lambda p: p.line(pts, 2.6)) * m, (60,71,67), .85)
    c.tone(m * (c.noise(("ridge crag", "grain"), 31, 24, 3) - .5), .10)

    # The west flank turns from the light; the east edge catches it.
    c.put(c.mask(lambda p: p.line(CRAG_WEST, 26)) * m, (48,59,58), .34)
    c.put(c.mask(lambda p: p.line(CRAG_WEST, 3)) * m, (44,53,50), .8)
    c.put(c.mask(lambda p: p.line(CRAG_EAST, 5)) * m, (190,186,146), .5)

    # Turf: the road's edge, and the beds that jut from the east face.
    def turf(points, drop):
        for off, width, col in ((drop, drop * 1.7, (63,86,50)), (drop * .45, drop * 1.2, (98,133,62)), (0, drop * .5, (160,176,86))):
            c.put(c.mask(lambda p: p.line([(x, y + off) for x, y in points], width)) * m, col)
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for _k in range(max(2, int(abs(x1 - x0) / 7))):
                t = rng.uniform(0, 1)
                x, y = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
                c.put(c.mask(lambda p: p.ellipse(x, y + drop * rng.uniform(.4, 1.3), 6, 5)) * m, (112,145,66), .9)

    turf([(0,3),(52,1),(104,5),(146,4),(168,22)], 11)
    for a, b in ((3, 5), (6, 7), (8, 10), (11, 13), (14, 16)):
        turf(CRAG_EAST[a:b], 7)
    # Its foot stands in grass.
    for x in range(8, 516, 9):
        h = rng.uniform(5, 13)
        c.put(c.mask(lambda p: p.poly([(x-5,464),(x+rng.uniform(-3,3),464-h),(x+5,464)])), (92,128,60))


def forest_crag(c, _):
    """The crag over the high road in the raised forest, drawn over its solid
    (x 16 to 560, y 0 to 448) and down to the road (y 608): the road's tunnel
    is the dark rock under y 448. The room's own turf shows along its top."""
    rng = c.rand("forest crag", "faces")
    slate, dark, pale, moss, warm = (104,117,107), (80,94,92), (150,151,118), (112,130,86), (118,128,106)
    west = [(16,8),(9,58),(17,112),(5,170),(14,236),(2,300),(12,368),(4,430),(0,500),(8,560),(0,608)]
    east = [(560,8),(568,70),(557,128),(571,190),(560,262),(573,322),(563,392),(572,452),(576,520),(566,572),(576,608)]
    m = c.mask(lambda p: p.poly(west + east[::-1]))
    c.put(m, slate)
    # Broad faces on a loose grid: pale where they lie to the light, moss near
    # the top, slate in the clefts.
    cols, rows = 7, 6
    grid = [[(16 + 544 * i / cols + (rng.uniform(-26, 26) if 0 < i < cols else (-20 if i == 0 else 20)),
              8 + 452 * j / rows + (rng.uniform(-22, 22) if 0 < j < rows else (-10 if j == 0 else 0)))
             for i in range(cols + 1)] for j in range(rows + 1)]
    seams = []
    for j in range(rows):
        for i in range(cols):
            a, b, d, e = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
            tones = (moss, moss, pale, warm) if j == 0 else (pale, warm, slate, slate, dark, warm)
            cuts = ([a, b, d], [a, d, e]) if rng.random() < .5 else ([a, b, e], [b, d, e])
            if rng.random() < .35:
                cuts = ([a, b, d, e],)
            for pts in cuts:
                col = scale(rng.choice(tones), rng.uniform(.95, 1.06))
                face = c.mask(lambda p: p.poly(pts)) * m
                c.put(face, col)
                cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
                c.put(c.mask(lambda p: p.poly([(cx+(x-cx)*.72+4, cy+(y-cy)*.72+6) for x, y in pts])) * face, scale(col, .93), .4)
                x0, y0, run = cx + rng.uniform(-24, 0), cy + rng.uniform(-14, 18), rng.uniform(20, 44)
                c.put(c.mask(lambda p: p.line([(x0, y0), (x0+run*.5, y0+run*.12), (x0+run, y0+run*.3)], 1.5)) * face, scale(col, .66), .8)
            if rng.random() < .42:
                seams.append([a, e] if rng.random() < .7 else [a, b])
    for pts in seams:
        c.put(c.mask(lambda p: p.line(pts, 2.6)) * m, (60,71,67), .85)
    # The tunnel: the same rock out of the light, under a broken lip.
    lip = [(x, 448 + 9 * math.sin(x / 31.0) + rng.uniform(-4, 5)) for x in range(-4, 581, 24)]
    cave = c.mask(lambda p: p.poly(lip + [(580, 612), (-4, 612)])) * m
    c.put(cave, (50,60,62))
    for i in range(11):
        x = -10 + 56 * i + rng.uniform(-10, 10)
        pts = [(x, 452), (x + rng.uniform(30, 58), 456), (x + rng.uniform(36, 66), 612), (x + rng.uniform(-14, 10), 612)]
        c.put(c.mask(lambda p: p.poly(pts)) * cave, scale((58,69,69), rng.uniform(.82, 1.14)), .8)
    c.put(np_clip(1 - (c.y - 446) / 46.0) * cave, (26,33,36), .7)
    c.put(c.mask(lambda p: p.line(lip, 3)) * m, (44,53,52), .9)
    for x, _y in lip[1:-1:2]:
        c.put(c.mask(lambda p: p.poly([(x-7, 446), (x+8, 446), (x+rng.uniform(-3, 3), 446+rng.uniform(14, 30))])) * m, (88,101,95))
    for side in (west, east):
        c.put(c.mask(lambda p: p.line(side, 14)) * m, (56,67,64), .45)
        c.put(c.mask(lambda p: p.line(side, 2.5)) * m, (44,53,50), .8)
    for n, (x, y, r) in enumerate(((90,30,16),(238,24,20),(402,34,17),(505,26,14),(150,210,12),(452,268,13))):
        lichen(c, x, y, r, m, n)
    c.tone(m * (c.noise(("forest crag", "grain"), 31, 30, 3) - .5), .10)


def np_clip(v):
    return v.clip(0, 1)


WOOD = (99,65,43)
WOOD_LIGHT = (156,108,65)
IRON_BROWN = (54,53,46)
INK_LINE = (36,25,22)


def wood_board(c, x0, y0, x1, y1, color=WOOD):
    rect(c,x0,y0,x1,y1,scale(color,.60))
    rect(c,x0+.7,y0+.55,x1-.65,y1-.8,color)
    line(c,[(x0+.8,y0+.85),(x1-.8,y0+.85)],.75,scale(color,1.26))
    rng=c.rand((x0,y0,x1,y1),"wood")
    for _ in range(6):
        sx=rng.uniform(x0,x1)
        sy=rng.uniform(y0,y1)
        line(c,[(sx,sy),(min(sx+rng.uniform(3,32),x1),sy-.3)],.48,scale(color,.84))


def joinery_walk(c, _, *, width=192):
    """Paint deck boards and the beam under their edge."""
    wood_board(c, 1, 0, width - 1, 6, (137, 95, 54))
    wood_board(c, 1, 6, width - 1, 13, (101, 66, 41))
    for x in (*range(15, width - 20, 45), width - 10):
        line(c, [(x, 0), (x + 2, 5)], .8, (72, 49, 33))
        oval(c, x + 3, 5, 1.2, .9, IRON_BROWN)
    for x in (*range(10, width - 40, 80), width - 20):
        polygon(c, [(x, 11), (x+10, 11), (x+6, 18), (x+1, 18)], (112, 77, 45))
        line(c, [(x+1, 12), (x+2, 17)], .8, WOOD_LIGHT)


def interior_bay(c, _, *, plaster=(170, 154, 128), dado=(76, 58, 48)):
    """Paint one bay of a timber wall. The panels are darker and less
    saturated than the furniture that stands before them."""
    rect(c, 0, 0, 192, 304, plaster)
    field = c.mask(box(0, 0, 192, 304))
    # Broad trowel strokes. Fine noise reads as a dirty or soft texture.
    rng = c.rand("wall", "trowel")
    for i in range(34):
        x, y, w = rng.uniform(0, 170), rng.uniform(16, 214), rng.uniform(22, 64)
        c.tone(c.mask(lambda p: p.poly([(x, y), (x + w * .5, y - 5), (x + w, y - 2), (x + w * .8, y + 7), (x + w * .2, y + 8)])) * field,
               .022 if i % 2 else -.022)
    c.tone(field * (.5 - c.y / 304), .13)
    for x in range(0, 192, 24):
        wood_board(c, x, 228, x + 24, 304, scale(dado, .94 + (x % 13) * .012))
    wood_board(c, 0, 219, 192, 230, (116, 79, 51))
    wood_board(c, 0, 295, 192, 304, (79, 52, 35))
    rect(c, 0, 224, 192, 226, (153, 109, 69))
    wood_board(c, 0, 0, 192, 13, (95, 62, 44))
    wood_board(c, 0, 0, 10, 304, (104, 68, 45))
    for y in (18, 82, 221, 291):
        oval(c, 5, y, 1.4, 1.4, IRON_BROWN)
        oval(c, 4.7, y - .5, .6, .5, WOOD_LIGHT)


def interior_window_bay(c, _, *, sill=156, **wall):
    """A narrow bay of the timber wall with an open window in it. `sill` is
    how far the sill's top is under the ceiling."""
    # One unit more on each side, under the bays beside it.
    rect(c, -1, 0, 2, 304, (62, 41, 27))
    interior_bay(c, _, **wall)
    timber_window(c, 34, sill - 106)


def timber_window(c, x, y):
    """An arched window in a deep timber frame, cut through the wall that is
    painted already: 92 wide and 116 high, from (`x`, `y`)."""
    at = lambda points, grow=0: [(x + px + grow * (1 if px > 46 else -1 if px < 46 else 0), y + py - grow * (py < 60)) for px, py in points]
    outer = [(4, 108), (4, 38), (11, 20), (26, 8), (46, 3), (66, 8), (81, 20), (88, 38), (88, 108)]
    inner = [(15, 104), (15, 41), (22, 25), (33, 16), (46, 12), (59, 16), (70, 25), (77, 41), (77, 104)]
    # The light that comes in: a soft pale area on the wall round it.
    c.light(c.mask(lambda p: p.ellipse(x + 46, y + 60, 72, 74), 16), (255, 236, 196), .16)
    polygon(c, at(outer, 2.2), INK_LINE)
    polygon(c, at(outer), (104, 70, 46))
    line(c, at(outer[:6]), 1.6, WOOD_LIGHT)
    # The wall is thick: its cut face is dark above and left, and lit right.
    polygon(c, at(inner, 1.6), INK_LINE)
    polygon(c, at(inner), (70, 48, 38))
    reveal = [(px + (3.5 if px < 46 else 0), py + (3.5 if py < 60 else 0)) for px, py in inner]
    hole = c.mask(lambda p: p.poly(at(reveal))) * c.mask(lambda p: p.poly(at(inner)))
    c.cut(hole)
    # A thin shine on the glass.
    for left, wide in ((22, 9), (36, 4)):
        c.put(c.mask(lambda p: p.poly(at([(left + 30, 10), (left + 30 + wide, 10), (left + wide, 106), (left, 106)]))) * hole, (255, 250, 228), .17)
    for width, colour in ((5.4, INK_LINE), (3.2, WOOD), (1.0, WOOD_LIGHT)):
        line(c, at([(46, 12), (46, 104)]), width, colour)
        line(c, at([(15, 54), (77, 54)]), width, colour)
    rect(c, x - 3.4, y + 104.6, x + 95.4, y + 116.4, INK_LINE)
    wood_board(c, x - 1.6, y + 106, x + 93.6, y + 115, WOOD_LIGHT)


def joinery_post(c, _, *, width=14, height=128):
    """Paint one oak post. A tall post has scarf joints, not stretched grain."""
    wood_board(c, 0, 0, width, height, (109, 73, 48))
    line(c, [(3, 1), (3, height - 2)], 1.0, (157, 107, 67))
    line(c, [(width - 3, 0), (width - 3, height)], 1.4, (73, 49, 34))
    for top in range(0, height - 40, 128):
        line(c, [(6, top + 8), (6, top + 38), (8, top + 44), (7, top + 86), (7, min(height, top + 112))], .75, (82, 54, 37))
    joints = [4, height - 5] + [y for y in range(128, height - 60, 128)]
    for y in joints:
        wood_board(c, 0, y - 3, width, y + 3, (85, 61, 48))
        oval(c, width / 2, y, 1.5, 1.5, (51, 44, 39))


def joinery_knee(c, _):
    outline = [(0, 0), (28, 0), (26, 5), (16, 8), (8, 18), (4, 31), (0, 32)]
    polygon(c, outline, (109, 72, 45))
    line(c, [(26, 3), (14, 8), (7, 17), (3, 28)], 1.3, (157, 108, 64))
    for x, y in ((4, 22), (19, 4)):
        oval(c, x, y, 1.4, 1.4, IRON_BROWN)


def trestle(c, _):
    wood_board(c, 0, 0, 144, 11, (144, 97, 57))
    wood_board(c, 8, 10, 137, 16, (91, 59, 38))
    wood_board(c, 20, 35, 125, 40, (99, 65, 42))
    for x in (19, 114):
        polygon(c, [(x, 12), (x + 9, 12), (x + 14, 56), (x + 4, 56)], (101, 66, 43))
        line(c, [(x + 2, 14), (x + 6, 54)], 1.4, WOOD_LIGHT)
        oval(c, x + 6, 37, 1.4, 1.4, IRON_BROWN)
        wood_board(c, x - 4, 53, x + 20, 58, (116, 78, 49))


def service_counter(c, _):
    """A shop counter, 36 high, so that its keeper shows over it from the waist."""
    wood_board(c, 5, 6, 187, 39, (88, 57, 38))
    for x in (12, 69, 126):
        wood_board(c, x, 11, x + 54, 32, (119, 77, 50))
        wood_board(c, x + 4, 14, x + 50, 29, (104, 66, 43))
        line(c, [(x + 10, 21), (x + 42, 21)], .65, (131, 85, 52))
    wood_board(c, 8, 33, 184, 40, (106, 72, 47))
    wood_board(c, 0, 0, 192, 9, (151, 106, 63))
    for x in (7, 184):
        oval(c, x, 4.5, 1.35, 1.3, IRON_BROWN)


def wall_chart(c, _):
    wood_board(c, 0, 0, 154, 95, (88, 60, 45))
    rect(c, 6, 6, 148, 89, (122, 95, 66))
    polygon(c, [(12, 10), (141, 11), (143, 84), (9, 85)], (184, 163, 111))
    for points in (
        [(19, 32), (31, 22), (53, 19), (62, 28), (49, 40), (27, 41), (19, 32)],
        [(60, 61), (73, 49), (96, 48), (122, 55), (127, 68), (105, 78), (81, 77), (60, 61)],
    ):
        line(c, points, 1.15, (108, 118, 77))
    line(c, [(63, 13), (65, 30), (75, 42), (65, 52), (52, 73), (54, 83)], 2.0, (88, 126, 128))
    line(c, [(21, 70), (40, 59), (56, 53), (87, 39), (120, 36)], 1.2, (153, 85, 59))
    for x, y in ((21, 70), (40, 59), (87, 39), (120, 36)):
        rect(c, x - 2.5, y - 2.5, x + 2.5, y + 2.5, (109, 57, 45))
    for x, y in ((13, 13), (141, 14), (141, 82), (13, 82)):
        oval(c, x, y, 1.5, 1.5, IRON_BROWN)


def wall_textile(c, _):
    cloth = [(9, 11), (87, 11), (85, 93), (48, 108), (11, 93)]
    polygon(c, cloth, (106, 56, 48))
    polygon(c, [(13, 15), (83, 15), (81, 91), (48, 102), (15, 91)], (139, 78, 61))
    polygon(c, [(19, 22), (77, 22), (76, 86), (48, 96), (20, 86)], (69, 108, 99))
    line(c, [(23, 79), (41, 58), (49, 66), (63, 51), (73, 70)], 2.7, (200, 168, 107))
    oval(c, 39, 43, 7, 7, (203, 163, 92))
    for x in (22, 28, 67, 73):
        line(c, [(x, 26), (x - 1, 83)], .55, (110, 138, 112))
    for x in range(14, 84, 5):
        y = 93 + min(x - 11, 85 - x) * .37
        line(c, [(x, y - 1), (x, y + 3)], .9, (165, 123, 79))
    wood_board(c, 2, 7, 94, 13, (124, 87, 52))
    for x in (6, 90):
        oval(c, x, 10, 2, 2, (161, 117, 60))


def weather_dial(c, _):
    wood_board(c, 8, 60, 80, 73, (121, 76, 44))
    wood_board(c, 39, 40, 49, 60, (137, 96, 58))
    oval(c, 44, 33, 32, 32, (93, 66, 40))
    oval(c, 44, 32, 29, 29, (155, 113, 64))
    oval(c, 44, 32, 24, 24, (204, 187, 129))
    for n in range(11):
        a = math.pi * (1.15 + n * .168)
        ca, sa = math.cos(a), math.sin(a)
        line(c, [(44 + 19 * ca, 32 + 19 * sa), (44 + 22 * ca, 32 + 22 * sa)], .9, (93, 69, 49))
    line(c, [(40, 37), (57, 19)], 2, (139, 68, 51))
    oval(c, 44, 32, 2.3, 2.3, (74, 55, 46))


def tool_rack(c, _, *, cooperage=False):
    wood_board(c, 0, 4, 144, 23, (111, 74, 48))
    for x in (6, 137):
        oval(c, x, 12, 1.6, 1.6, IRON_BROWN)
    steel = (118, 128, 122)
    dark = (71, 79, 77)
    for x in (23, 64, 106):
        line(c, [(x, 14), (x, 20)], 1.7, (180, 140, 86))
    if cooperage:
        polygon(c, [(11, 27), (32, 23), (38, 28), (32, 33), (12, 32)], steel)
        for x in (10, 35):
            wood_board(c, x-3, 26, x+3, 46, (134, 82, 51))
        line(c, [(64, 19), (65, 59)], 4, (138, 91, 54))
        polygon(c, [(54, 54), (75, 54), (75, 63), (54, 65)], dark)
        line(c, [(55, 55), (73, 55)], 1.3, steel)
        line(c, [(102, 19), (95, 48), (103, 62), (120, 58), (123, 41), (110, 24)], 2.3, steel)
    else:
        line(c, [(22, 20), (23, 60)], 3, steel)
        polygon(c, [(17, 21), (16, 30), (22, 34), (28, 31), (29, 23), (24, 27)], steel)
        line(c, [(59, 19), (68, 45), (66, 58)], 2.0, steel)
        line(c, [(69, 19), (62, 44), (61, 58)], 2.0, dark)
        wood_board(c, 103, 22, 110, 59, (125, 79, 45))
        stone_face(c, [(94, 19), (120, 19), (121, 28), (93, 28)], steel, "rack hammer", bevel=1.2)


def cooper_hoops(c, _):
    for x, y, radius in ((20, 23, 17), (37, 27, 13)):
        m = c.mask(lambda p: p.ellipse(x, y, radius * .68, radius))
        inside = c.mask(lambda p: p.ellipse(x, y, radius * .68 - 2, radius - 2))
        rim = m * (1 - inside)
        c.put(rim, (93, 104, 99))
        c.tone(rim * ((x - c.x) / radius), .31)
        line(c, [(x - 2, 39), (x + 2, 39)], 1, (139, 148, 134))


def textile_rack(c, _):
    for x in (5, 178):
        wood_board(c, x, 1, x + 9, 126, (112, 75, 49))
    for y in (12, 74, 106):
        wood_board(c, 0, y, 192, y + 8, (131, 91, 53))
    for x, w, length, color in (
        (23, 32, 76, (104, 139, 133)),
        (63, 36, 86, (158, 89, 70)),
        (111, 40, 66, (171, 141, 84)),
    ):
        polygon(c, [(x, 15), (x + w, 15), (x + w, length - 3), (x + w - 7, length),
                    (x, length - 1)], color)
        for dx in (3, 9, w - 6):
            line(c, [(x + dx, 17), (x + dx, length - 3)], 1, scale(color, .75))
        rect(c, x, length - 10, x + w, length - 6, scale(color, 1.21))
        for dx in range(2, w - 1, 4):
            line(c, [(x + dx, length - 3), (x + dx, length + 2)], .8, scale(color, .86))
    for x, color in ((30, (108, 119, 141)), (83, (147, 121, 89)), (138, (154, 108, 87))):
        rect(c, x, 94, x + 26, 106, color)
        line(c, [(x + 1, 98), (x + 24, 98)], 1, scale(color, 1.22))


def home_bed(c, _, *, quilt=(164, 74, 58), patch=(214, 158, 88)):
    """Paint a wooden bed in side view. All four feet stand on the floor.

    The head is at the left. The mattress top is 22 units over the floor."""
    pale = (176, 124, 76)
    # A straight side view: the headboard is edge on, so only its post shows.
    wood_board(c, 1, 8, 7, 50, pale)
    oval(c, 4, 7, 3.4, 3.5, pale)
    oval(c, 3.2, 6.1, 1.3, 1.2, scale(pale, 1.3))
    # The deep side rail holds the mattress. It meets the mattress along its
    # full length: a dark strip there reads as a hole.
    wood_board(c, 6, 34, 99, 45.5, scale(pale, .86))
    # The mattress, the sheet, and a plump pillow.
    polygon(c, [(7, 29), (98, 29), (98, 36), (7, 36)], (226, 218, 198))
    polygon(c, [(7, 33.5), (98, 33.5), (98, 36), (7, 36)], (186, 176, 158))
    pillow = [(10, 29), (8.6, 25.4), (11, 21.8), (20, 20.4), (29, 21.8), (31.6, 25.4), (30.2, 29)]
    polygon(c, pillow, (198, 194, 188))
    polygon(c, [(11, 27.8), (9.8, 25.4), (12, 22.9), (20, 21.6), (28, 22.9), (30.2, 25.4), (29, 27.8)], (244, 240, 230))
    line(c, [(14, 26.7), (18, 25.3), (23, 26.5)], .7, (204, 198, 188))
    # A patchwork quilt, turned back at the top, hangs over the side rail.
    drape = [(33, 26.6), (60, 25.2), (97, 26.4), (100, 29), (100, 39.6), (92, 41), (84, 39.6), (74, 41), (62, 39.6),
             (51, 41), (41, 39.6), (33, 40.6)]
    cloth = c.mask(lambda p: p.poly(drape))
    c.put(cloth, quilt)
    for i in range(6):
        for j in range(2):
            if (i + j) % 2:
                c.put(c.mask(box(33 + i * 11.4, 24 + j * 9.2, 44.4 + i * 11.4, 33.2 + j * 9.2)) * cloth, patch)
    seams = [[(33 + i * 11.4, 24), (33 + i * 11.4, 43)] for i in range(1, 6)] + [[(33, 33.2), (100, 33.2)]]
    c.put(c.mask(lambda p: [p.line(q, .7) for q in seams]) * cloth, scale(quilt, .62))
    c.tone(cloth * (c.y > 37.4), -.14)
    c.put(c.mask(lambda p: p.line([(33, 27.2), (60, 25.9), (97, 27)], 1.0)) * cloth, scale(patch, 1.14))
    polygon(c, [(32, 26.4), (39, 26), (39.6, 39.8), (32.4, 40.4)], (238, 230, 212))
    line(c, [(39.4, 26.4), (39.9, 39.8)], .8, (190, 178, 158))
    # The footboard is low.
    wood_board(c, 97, 21, 103, 50, pale)
    oval(c, 100, 20, 3.0, 3.1, pale)
    oval(c, 99.3, 19.2, 1.2, 1.1, scale(pale, 1.3))


#: Where a sleeper stands, puts its head, and points its feet.
BED_CONTACTS = (("approach", (52, 50)), ("pillow", (20, 21)), ("foot", (92, 24)))


def interior_window(c, _):
    outer=[(6,111),(6,39),(12,21),(26,10),(46,4),(64,10),(80,24),(86,39),(86,111)]
    inner=[(13,103),(13,40),(21,23),(33,15),(46,11),(60,16),(72,26),(79,39),(79,103)]
    polygon(c,outer,(76,52,35))
    pane=c.mask(lambda p:p.poly(inner))
    c.put(pane,(119,172,186))
    c.put(c.mask(lambda p:p.poly([(12,79),(38,50),(57,65),(70,51),(95,74),(95,110),(5,110)]))*pane,(79,126,98))
    c.put(c.mask(lambda p:p.poly([(10,87),(30,68),(60,75),(83,68),(86,109),(3,111)]))*pane,(110,151,104))
    line(c,[(45,14),(45,103)],3.3,WOOD)
    line(c,[(12,51),(79,51)],3.2,WOOD)
    line(c,outer[:8],1.5,WOOD_LIGHT)
    c.put(c.mask(lambda p:p.poly([(17,28),(24,24),(54,101),(48,101)]))*pane,(241,244,210),.21)
    wood_board(c,1,106,91,115,WOOD_LIGHT)


def cottage_hearth(c, _):
    body=(129,103,79)
    for j in range(5, 12):
        y=2+j*14
        x0,x1 = (25,131)
        for i,x in enumerate(range(x0-16+(j%2)*10,x1,24)):
            left,right = max(x,x0), min(x+23,x1)
            if left+1 < right:
                stone_face(c,[(left,y),(right,y),(right,y+13),(left,y+13)],scale(body,.90+(i%4)*.067),(j,i),bevel=1.2)
    arch_blocks(c,78,121,57,53,11,161,body,"hearth",count=10)
    opening=[(37,160),(37,121),(44,98),(58,84),(79,77),(98,84),(114,104),(118,121),(118,160)]
    polygon(c,opening,(43,34,29))
    # Soot, coals and logs. The fire is the engine's (`data/ignition_looks.ron`).
    back = c.mask(lambda p: p.poly(opening))
    c.paint(back, c.ramp([(80, (30, 22, 20)), (130, (58, 34, 28)), (160, (112, 54, 34))]))
    c.tone(back * c.noise("soot", 7, 9, 3), -0.22)
    polygon(c, [(40, 161), (46, 155), (60, 158), (77, 155.5), (96, 158), (111, 155), (116, 161)], (84, 66, 60))
    for i in range(26):
        x, y = 46 + (i * 23) % 66, 157.4 + (i * 7) % 4 * 0.8
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 2.0, 1.3)), ((70, 52, 48), (236, 112, 46), (134, 60, 40))[i % 3])
    for pts, w, tone in (([(47, 149), (110, 156)], 8, (100, 66, 44)), ([(46, 157), (108, 148)], 8, (120, 80, 52))):
        rod(c, pts, w, tone, ink=(34, 22, 20))
        (x0, y0), (x1, y1) = pts
        for ex, ey in pts:
            c.put(c.mask(lambda p, ex=ex, ey=ey: p.ellipse(ex, ey, 2.8, 4.2)), (206, 158, 104))
            c.put(c.mask(lambda p, ex=ex, ey=ey: p.ring(ex, ey, 1.6, 0.6)), (150, 104, 66))
        for i in range(6):
            u = 0.1 + i * 0.14
            c.put(c.mask(lambda p, u=u, i=i: p.line([(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 1.6 + i % 3 * 1.4), (x0 + (x1 - x0) * (u + 0.09), y0 + (y1 - y0) * (u + 0.09) - 1.6 + i % 3 * 1.4)], 0.9)), (54, 34, 26), 0.8)
    wood_board(c,20,75,137,83,(109,70,41))
    stone_face(c,[(9,159),(145,159),(154,165),(151,172),(4,172),(1,166)],(151,122,94),"fire curb",bevel=2)


def hearth_flue(c, _, *, height=98):
    rect(c, 0, 0, 46, height, (78, 65, 54))
    for j, y in enumerate(range(0, height, 14)):
        for i, x in enumerate(range(-10 * (j % 2), 46, 23)):
            left, right = max(0, x), min(46, x + 22)
            stone_face(c, [(left, y), (right, y), (right, y + 13), (left, y + 13)],
                       (113 + i * 7, 91 + i * 5, 72 + i * 4), ("flue", i, j), bevel=1.2)


def shop_parts(c, _):
    for x in (11,161,312):
        wood_board(c,x,13,x+10,173)
    for y in (19,65,108,157):
        wood_board(c,4,y,326,y+8,WOOD_LIGHT)
    for x,y,w in ((29,43,42),(97,42,36),(180,88,51),(243,85,43),(47,135,42),(115,130,32),(274,137,35)):
        stone_face(c,[(x,y),(x+w,y),(x+w,y+20),(x,y+20)],(127,92,60),(x,y),bevel=1)
        line(c,[(x+5,y+4),(x+w-4,y+16)],1.5,(86,60,44))
        line(c,[(x+w-6,y+4),(x+5,y+16)],1.5,(86,60,44))
    for x, y in ((82,54),(202,49),(272,45),(139,96),(99,146),(234,146)):
        oval(c,x,y,9,7,(54,56,53))
        oval(c,x,y-1,7,5,(123,134,116))
        oval(c,x,y-1,3,2.6,(65,73,64))
    for x in (169,229,287):
        line(c,[(x,28),(x,56)],1.2,(146,156,140))
        oval(c,x,28,2.6,3.2,(143,153,132))


def millstones(c, _):
    for x in (38,314):
        wood_board(c,x,9,x+14,245)
    wood_board(c,34,14,326,27)
    for cx, cy, r in ((113,82,45),(237,156,59)):
        oval(c,cx,cy,r,r,IRON_BROWN)
        oval(c,cx,cy,r-4,r-4,(109,111,100))
        for i in range(10):
            a=i*math.tau/10
            line(c,[(cx,cy),(cx+(r-6)*math.cos(a),cy+(r-6)*math.sin(a))],3.4,(60,59,51))
        oval(c,cx,cy,r*.27,r*.27,WOOD_LIGHT)
        oval(c,cx,cy,r*.10,r*.10,IRON_BROWN)
    for offset in (-1,1):
        line(c,[(112+36*offset,79),(233+53*offset,151)],2.1,(126,103,63))
    stone_face(c,[(190,203),(282,203),(307,218),(294,242),(175,242),(162,220)],BURIAL_STONE,"flour grinding bed",bevel=3)


def cooper_facade(c, _):
    rect(c,11,79,305,204,(152,123,86))
    for x in range(14,305,17):
        wood_board(c,x,79,min(305,x+16),204,(142+x%22,104+x%11,69+x%8))
    for y in (78,111,200):
        wood_board(c,8,y,309,y+8,WOOD)
    polygon(c,[(1,81),(55,17),(225,3),(309,42),(315,81)],(78,87,76))
    for j in range(7):
        y=18+j*9
        left=55-j*7
        right=min(314,235+j*13)
        for x in range(left,right,26):
            line(c,[(x,y),(min(x+22,right),y-1),(min(x+25,right),y+3)],.85,(126,130,102))
    wood_board(c,2,78,315,86,WOOD)
    for x in (59,252):
        rect(c,x-28,107,x+26,151,WOOD)
        rect(c,x-22,113,x+20,145,(95,134,138))
        line(c,[(x-24,128),(x+23,128)],2,WOOD_LIGHT)
        line(c,[(x-2,109),(x-2,147)],2,WOOD_LIGHT)
        wood_board(c,x-31,148,x+30,153)
    wood_board(c,164,98,216,118,WOOD_LIGHT)
    oval(c,191,109,13,8,(87,58,34))
    oval(c,191,109,9,7,(175,114,58))
    oval(c,191,109,2,5,(104,67,40))


def loft_dormer(c, _):
    rect(c,10,35,78,86,(180,151,113))
    polygon(c,[(1,38),(44,3),(87,38)],(77,88,78))
    line(c,[(1,38),(44,3),(87,38)],2.7,(122,126,106))
    wood_board(c,9,38,79,45)
    for x in (10,72):
        wood_board(c,x,45,x+6,86)


def market_canopy(c, _):
    for x in (6,136):
        wood_board(c,x,13,x+6,74)
    for x in range(3,146,16):
        shade=(113,111,67) if (x//16)%2 else (180,143,79)
        polygon(c,[(x,6),(min(146,x+16),6),(min(146,x+18),23),(max(0,x-3),23)],shade)
    line(c,[(1,24),(145,24)],2.3,WOOD)
    wood_board(c,0,53,146,60,WOOD_LIGHT)


def burial_entry(c, _):
    outline=[(1,156),(16,119),(30,93),(63,61),(94,35),(139,18),(166,18),(197,27),
             (239,45),(272,81),(300,114),(327,156)]
    facets=[([(1,156),(30,93),(94,35),(139,18),(163,19),(147,52),(122,77),(89,115),(56,156)],1.22),
            ([(168,18),(197,27),(239,45),(272,81),(300,114),(327,156),
              (250,156),(215,126),(202,68)],.83)]
    m=rock_surface(c,outline,facets,(105,112,74),"burial mound")
    for x,y,r in ((15,149,8),(52,122,12),(76,67,8),(110,46,13),(142,29,12),
                  (164,19,14),(220,53,17),(277,101,17),(299,145,13)):
        lichen(c,x,y,r,m,(x,y))
    burial_portal(c, _, narrow=.78)


def burial_portal(c, _, narrow=1.0):
    """The arch and its threshold, without the turf hill. `narrow` makes it as
    wide as the door that stands in it."""
    at = lambda x: 164 + (x - 164) * narrow
    polygon(c,[(at(x),y) for x,y in ((127,157),(127,99),(134,80),(150,67),(164,63),(182,69),(195,84),(201,100),(201,157))],
            (50,46,35))
    arch_blocks(c,164,102,47*narrow,51,12,156,(139,133,108),"burial entry",count=9)
    for x,r in ((99,16),(118,13),(217,12),(230,16)):
        rubble(c,x,156,r,r*.65,(x,r),(123,119,99))


def bell_frame(c, _):
    for x in (12,198):
        wood_board(c,x,8,x+10,212,(77,55,43))
    wood_board(c,3,7,219,18,WOOD)
    for x in (56,109,161):
        line(c,[(x,14),(x,137)],1.7,(137,118,72))

def burial_bell(c, _):
    polygon(c,[(15,5),(32,5),(38,30),(43,39),(5,39),(10,31)],(137,103,54))
    polygon(c,[(15,7),(19,5),(16,29),(11,36),(7,37)],(204,160,82))
    line(c,[(17,9),(13,28),(7,39)],1.3,(224,187,105))
    line(c,[(5,39),(43,39)],2.8,(74,67,40))
    oval(c,24,41,3.1,3.2,(187,160,83))


def cistern_spout(c, _):
    for y in range(15,160,19):
        stone_face(c,[(29,y),(118,y),(118,y+18),(29,y+18)],(97,111,102),y,bevel=1.5)
    arch_blocks(c,73,90,43,35,11,149,(118,132,118),"cistern mouth")
    oval(c,73,104,28,33,(36,48,45))
    polygon(c,[(60,105),(84,105),(86,159),(65,159)],(76,132,129))
    polygon(c,[(67,106),(79,106),(76,159),(69,159)],(129,178,166))
    line(c,[(64,109),(66,137),(67,158)],1.1,(172,209,187))


def barn_door(c, _):
    """Paint the barn's barred leaf as a separate timber panel."""
    for x in (0, 8, 16, 24):
        wood_board(c, x, 0, x+8, 112, (113+x, 77+x//2, 49+x//3))
    line(c, [(3,97),(28,16)], 6.2, (81,56,39))
    line(c, [(1,97),(26,16)], 1.3, WOOD_LIGHT)
    for y in (13, 87):
        rect(c, 0, y, 32, y+6, IRON_BROWN)
        line(c, [(0,y),(32,y)], .9, (138,139,112))
        for x in (4,27):
            oval(c,x,y+3,1.4,1.5,(184,157,104))
    wood_board(c,0,50,32,58,(99,61,42))
    for x in (4,25):
        rect(c,x,48,x+4,60,(56,55,44))
        oval(c,x+2,54,1.2,1.2,(164,139,92))


def barn_jamb(c, _):
    """Seat the 24 px door between the inner posts of the 64 px frame."""
    for x in (5, 43):
        wood_board(c, x, 5, x+16, 128, (92,59,43))
        wood_board(c, x+3, 5, x+13, 128, (127,82,53))
        line(c, [(x+5,16),(x+5,116)], .9, (169,114,68))
        for y in (26, 101, 121):
            rect(c,x-1,y,x+17,y+6,IRON_BROWN)
            line(c, [(x,y),(x+16,y)], .9, (134,128,99))
            for dx in (2,14):
                oval(c,x+dx,y+3,1.2,1.2,(190,157,103))
    wood_board(c, 0, 1, 64, 12, (110,69,44))
    wood_board(c, 3, 12, 61, 16, (77,48,35))
    for x in (9, 17, 47, 55):
        oval(c,x,6,1.6,1.6,IRON_BROWN)
        oval(c,x,5.6,.85,.85,(181,149,95))


def tasting_sign(c, _):
    """Set a cider board on one oak post."""
    wood_board(c, 36, 19, 46, 84, (120, 81, 50))
    line(c, [(39, 36), (39, 81)], 1.05, (176, 128, 74))
    outline = [(5, 6), (65, 6), (77, 15), (69, 40), (6, 40), (2, 33)]
    polygon(c, outline, (66, 41, 27))
    field = [(7, 9), (65, 9), (73, 16), (66, 37), (8, 37), (5, 32)]
    polygon(c, field, (132, 85, 47))
    line(c, [(8, 13), (63, 13), (69, 17)], 1.1, (173, 122, 67))
    line(c, [(6, 35), (66, 35)], 1.0, (98, 58, 37))
    for x in (10, 63):
        oval(c, x, 22, 1.25, 1.25, IRON_BROWN)
    lettering(c, "CIDER", 40, 18, 10, (239, 215, 159))


def yard_gate(c, _):
    for x in (1,35):
        wood_board(c,x,4,x+7,96,(116,83,50))
    for y in (18,43,69):
        wood_board(c,1,y,43,y+7,(135,93,50))
    line(c,[(7,88),(35,23)],3.7,(103,68,43))
    for x in (4,39):
        for y in (21,47,72):
            oval(c,x,y,1.5,1.4,(58,56,48))


def turf(c, width, rim, depth, tag):
    """Put a light edge on the grass and roots below it."""
    rng = c.rand(tag, "roots")
    bottom = [(x, rim + depth * rng.uniform(.55, 1.0)) for x in range(0, width + 1, 8)]
    for weight, color in ((1.2, (53, 64, 43)), (.91, (83, 111, 53)), (.47, (140, 161, 71))):
        polygon(c, [(0, rim), (width, rim)] + [(x, rim + (y-rim)*weight) for x,y in reversed(bottom)], color)
    line(c, [(0,rim+.6), (width,rim+.6)], 1.1, (213, 198, 113))
    for color in ((88,119,55), (155,170,77), (204,187,98)):
        blades = [(x, rng.uniform(1, 4), rng.uniform(-2, 3)) for x in range(2, width-2, 3)]
        c.put(c.mask(lambda p: [p.line([(x, rim+2), (x+d, rim-h)], .95) for x,h,d in blades]), color)


def turf_shelf(c, _):
    """Keep the broad landing above a thin, broken underside."""
    outline = [(0,5),(160,5),(158,22),(132,26),(118,37),(105,33),(78,44),
               (54,37),(49,30),(18,29),(14,23),(2,22)]
    m = rock_surface(c, outline, [
        ([(0,9),(81,9),(44,23),(0,25)],1.26),
        ([(0,21),(121,27),(156,14),(160,46),(0,46)],.68),
        ([(48,18),(82,25),(78,44),(55,37)],1.19),
        ([(117,10),(157,11),(142,21),(119,27)],1.32),
    ], (104, 98, 82), "field shelf")
    for x in (14,46,87,120,149):
        crack(c, [(x,9),(x+3,17),(x-2,24),(x-7,43)], m)
    lichen(c, 31, 19, 5, m, "west")
    lichen(c, 114, 24, 4, m, "east")
    turf(c, 160, 5, 10, "shelf")
    for x, length in ((9,20),(28,13),(136,22),(141,11)):
        line(c, [(x,11),(x-2,18),(x+1,11+length)], 1.4, (60,75,37))
        for i in range(0, length, 5):
            oval(c, x+(-3 if i%2 else 1), 14+i, 2.8, 2, (112,139,62))


def workshop_roof(c, _):
    """The workshop's roof where the ridge path crosses it. A body walks on
    its ridge board (y 0) from the turf at the west end to the open eave over
    the yard. Drawn over its solid (x 8 to 408, y 0 to 144)."""
    rng = c.rand("workshop roof", "shingles")
    # Courses of split shingles, laid from the eave up.
    slope = c.mask(lambda p: p.poly([(0, 2), (418, 2), (424, 138), (0, 138)]))
    c.put(slope, (69, 48, 41))
    for row in range(7, -1, -1):
        y, x = 4 + row * 16, -rng.uniform(0, 18)
        while x < 424:
            w = rng.uniform(15, 25)
            col = scale(rng.choice(((143, 91, 62), (128, 83, 60), (157, 106, 70), (118, 84, 66), (124, 101, 72))), rng.uniform(.92, 1.08))
            foot = y + 20 + rng.uniform(-2, 2.5)
            c.put(c.mask(box(x, y, x + w, foot + 1.6)) * slope, scale(col, .5))
            c.put(c.mask(box(x + .8, y, x + w - .6, foot)) * slope, col)
            line_y = y + rng.uniform(5, 14)
            c.put(c.mask(lambda p: p.line([(x + w * .3, line_y), (x + w * .34, foot - 2)], .8)) * slope, scale(col, .74))
            x += w
    for x, y, r in ((36, 30, 17), (70, 74, 12), (196, 46, 11), (318, 96, 12), (372, 24, 9)):
        lichen(c, x, y, r, slope, f"roof {x}")
    wood_board(c, 0, 134, 424, 144, (104, 68, 46))
    # The ridge board is the walk.
    wood_board(c, 0, -3, 424, 7, (138, 96, 60))
    for x in range(30, 424, 56):
        oval(c, x, 2, 1.4, 1.4, IRON_BROWN)
    # A stone chimney behind the walk, its foot in a lead apron.
    for row in range(5):
        y = -86 + row * 17
        cuts = [150, 168, 194] if row % 2 else [150, 177, 194]
        for x, u in zip(cuts, cuts[1:]):
            stone_face(c, [(x, y), (u - 1, y), (u - 1, y + 16), (x, y + 16)], (128, 123, 112), f"chimney {row}{x}")
    stone_face(c, [(144, -96), (200, -96), (200, -86), (144, -86)], (112, 108, 101), "chimney cap")
    rect(c, 146, -5, 198, 0, (82, 88, 91))
    # The hill's turf comes over the west end.
    crest = [(0, -5), (18, -3), (40, -1), (52, 6), (44, 16), (34, 30), (37, 47), (22, 62), (25, 88), (10, 107), (13, 129), (0, 144)]
    polygon(c, crest, (74, 98, 52))
    polygon(c, [(0, -4), (17, -2), (37, 0), (43, 6), (33, 16), (24, 30), (25, 46), (12, 60), (13, 85), (0, 104)], (108, 138, 66))
    for x, y in ((8, -4), (18, -3), (29, -2), (40, 1), (47, 6), (38, 22), (35, 40), (24, 60), (22, 84), (12, 104), (10, 126)):
        for d in (-5, -1, 4):
            line(c, [(x + d * .5, y + 4), (x + d, y - rng.uniform(4, 9))], 1.3, rng.choice(((88, 119, 55), (155, 170, 77), (125, 152, 66))))


def slate_rim(c, _):
    """Join long shelves at a vertical joint in the rock."""
    foot = [(0,31),(38,32),(42,42),(69,39),(82,50),(151,57),(177,42),
            (213,38),(226,28),(263,30),(275,39),(335,42),(363,55),
            (410,46),(446,33),(464,35),(470,30),(512,31)]
    m = rock_surface(c, [(0,5),(512,5)] + foot[::-1], [
        ([(0,18),(178,8),(164,27),(74,33),(0,23)],1.21),
        ([(0,36),(209,24),(334,36),(485,23),(512,30),(512,64),(0,64)],.7),
        ([(107,53),(133,29),(161,27),(142,58)],1.3),
        ([(260,24),(310,11),(407,17),(367,28)],1.27),
        ([(383,56),(403,25),(429,23),(420,52)],1.11),
    ], (104,98,82), "rim")
    for x in (1,46,79,132,166,219,276,305,350,399,447,476):
        crack(c, [(x,10),(x+3,19),(x-4,29),(x-13,57)], m)
    for x in (21,89,195,305,318,412,454):
        lichen(c, x, 18, 6, m, f"rim {x}")
    turf(c, 512, 5, 11, "rim")


def fell_bank(c, _):
    """Draw a bank with a grassy crest and exposed beds of slate."""
    rng = c.rand("fell", "strata")
    crest = [(0,446),(55,371),(100,296),(135,277),(186,217),(219,210),
             (263,152),(300,139),(321,88),(363,74),(396,16),(458,10),
             (501,35),(549,84),(587,100),(642,171),(665,216),(723,305),(768,448)]
    outline = crest + [(768,432),(0,432)]
    m = rock_surface(c, outline, [
        ([(46,420),(377,12),(531,33),(232,432)],1.13),
        ([(377,94),(487,60),(546,77),(570,179),(314,212)],.83),
        ([(540,69),(796,287),(768,432),(516,432),(460,312)],.76),
        ([(0,304),(294,259),(536,379),(768,304),(768,432),(0,432)],.78)
    ], (104,117,92), "fell face")
    for row in range(12):
        y = 36 + 37*row
        for x in range(-40 + int(rng.uniform(-70, 0)),768,124):
            dy = rng.uniform(-12, 12)
            face = [(x,y+dy),(x+42,y-7),(x+121,y+dy-9),(x+110,y+dy+19),
                    (x+67,y+24),(x+14,y+dy+24)]
            c.put(c.mask(lambda p:p.poly(face))*m, (77,85,75), .37)
            c.put(c.mask(lambda p:p.line(face[:3], 3))*m, (179,169,129), .39)
            crack(c, [(x+16,y),(x+11,y+13),(x+17,y+24)],m,(65,76,65),1.5)
    for d, w, col in ((14,27,(68,87,52)),(6,21,(100,131,64)),(0,9,(159,170,83))):
        line(c, [(x,y+d) for x,y in crest], w, col)
    for (x,y),(u,v) in zip(crest,crest[1:]):
        for j in range(5):
            t = rng.uniform(.02,.98)
            a,b = x+t*(u-x),y+t*(v-y)
            oval(c,a,b+4,9,7,(119,146,67))
            oval(c,a,b,7,4,(165,174,85))
    c.tone(m*(c.noise("scree",65,44,3)-.5), .2)


def watch_tower(c, _):
    """Build a stone gate tower with a copper roof and a flagpole. The
    pennant moves: use `hill_tower_pennant`, its hoist at (70, 8)."""
    rect(c,66,4,70,90,(66,55,46))
    rect(c,15,98,121,320,(56,59,55))
    for row in range(11):
        y=101+20*row
        cuts=[16,42,92,120] if row%2 else [16,68,120]
        for x,u in zip(cuts,cuts[1:]):
            stone_face(c,[(x,y),(u-1,y),(u-1,y+19),(x,y+19)],(126,125,110),"masonry",bevel=2)
    for x in (17,108):
        rect(c,x,100,x+10,320,(81,76,69))
    rect(c,7,72,129,119,(48,62,63))
    for x in (14,53,92):
        rect(c,x,80,x+30,107,(126,159,153))
        polygon(c,[(x,80),(x+22,80),(x,99)],(189,201,173))
        rect(c,x,103,x+30,107,(210,161,78))
    for y in (110,126,263,302):
        rect(c,9,y,127,y+10,(57,60,54))
        rect(c,10,y,126,y+3,(170,153,118))
    polygon(c,[(0,76),(21,43),(115,43),(136,76)],(46,76,74))
    for x in range(20,116,12):
        line(c,[(x,46),(x+(x-68)*.35,72)],2,(104,137,119))
    rect(c,0,72,136,78,(51,49,44))
    rect(c,19,41,117,46,(186,142,79))
    rect(c,42,149,94,214,(46,78,76))
    line(c,[(50,194),(68,162),(86,194),(50,194)],4,(236,198,104))


PIECES = {
    "fantasy_slate_rim": Piece((0, 0, 512, 64), slate_rim),
    "fantasy_workshop_roof": Piece((0, -96, 424, 144), workshop_roof),
    "fantasy_turf_shelf": Piece((0, 0, 160, 48), turf_shelf),
    "fantasy_fell_bank": Piece((0, 0, 768, 432), fell_bank),
    "fantasy_watch_tower": Piece((0, 0, 136, 320), watch_tower),
    "fantasy_tasting_sign": Piece((0, 0, 80, 84), tasting_sign),
    "fantasy_workshop_barn_door": Piece((0, 0, 32, 112), barn_door),
    "fantasy_workshop_barn_jamb": Piece((0, 0, 64, 128), barn_jamb),
    "fantasy_workshop_yard_gate": Piece((0, 0, 44, 96), yard_gate),
    "fantasy_rye_grass": Piece((0, 0, 48, 54), rye_grass, px=4, sever_parts=10, sever_anchors=layer_anchors(rye_parts)),
    "fantasy_moor_sedge": Piece((0, 0, 56, 30), moor_sedge, px=4, sever_parts=14, sever_anchors=layer_anchors(sedge_parts)),
    "fantasy_forest_crag": Piece((0, 0, 576, 608), forest_crag),
    "fantasy_ridge_buttress": Piece((0, 0, 522, 464), ridge_buttress),
    "fantasy_flagstone_ledge": Piece((0, 0, 146, 26), flagstone_ledge),
    "fantasy_joinery_walk": Piece((0, 0, 192, 18), joinery_walk),
    "fantasy_interior_bay": Piece((0, 0, 192, 304), interior_bay),
    "fantasy_interior_bay_sage": Piece(
        (0, 0, 192, 304),
        lambda c, k: interior_bay(c, k, plaster=(131, 141, 120), dado=(81, 93, 68)),
    ),
    **{
        f"fantasy_interior_window_bay{look}{high}": Piece(
            (-1, 0, 161, 304), partial(interior_window_bay, sill=sill, **wall), body=(0, 0, 160, 304))
        for look, wall in (("", {}), ("_sage", {"plaster": (131, 141, 120), "dado": (81, 93, 68)}))
        for high, sill in (("", 156), ("_high", 130))
    },
    "fantasy_joinery_walk_long": Piece((0, 0, 500, 24), partial(joinery_walk, width=500)),
    "fantasy_joinery_post": Piece((0, 0, 14, 128), joinery_post),
    "fantasy_joinery_post_tall": Piece((0, 0, 18, 384), partial(joinery_post, width=18, height=384)),
    "fantasy_joinery_knee": Piece((0, 0, 28, 32), joinery_knee),
    "fantasy_trestle": Piece((0, 0, 144, 58), trestle),
    "fantasy_service_counter": Piece((0, 0, 192, 40), service_counter),
    "fantasy_wall_chart": Piece((0, 0, 154, 95), wall_chart),
    "fantasy_wall_textile": Piece((0, 0, 96, 112), wall_textile),
    "fantasy_weather_dial": Piece((0, 0, 88, 73), weather_dial),
    "fantasy_trade_tool_rack": Piece((0, 0, 144, 68), tool_rack),
    "fantasy_cooper_tool_rack": Piece((0, 0, 144, 68), lambda c, k: tool_rack(c, k, cooperage=True)),
    "fantasy_cooper_hoops": Piece((0, 0, 53, 40), cooper_hoops),
    "fantasy_textile_rack": Piece((0, 0, 192, 126), textile_rack),
    "fantasy_home_bed_red": Piece((0, 0, 104, 50), home_bed, contacts=BED_CONTACTS),
    "fantasy_home_bed_blue": Piece((0, 0, 104, 50), partial(home_bed, quilt=(66, 96, 134), patch=(206, 196, 160)), contacts=BED_CONTACTS),
    "fantasy_home_bed_green": Piece((0, 0, 104, 50), partial(home_bed, quilt=(82, 112, 72), patch=(212, 176, 96)), contacts=BED_CONTACTS),
    "fantasy_interior_window": Piece((0, 0, 92, 116), interior_window),
    "fantasy_cottage_hearth": Piece((0, 0, 156, 172), cottage_hearth),
    "fantasy_hearth_flue": Piece((0, 0, 46, 98), hearth_flue),
    "fantasy_hearth_flue_tall": Piece((0, 0, 46, 210), partial(hearth_flue, height=210)),
    "fantasy_shop_parts": Piece((0, 0, 328, 174), shop_parts),
    "fantasy_millstones": Piece((0, 0, 360, 246), millstones),
    "fantasy_cooper_facade": Piece((0, 0, 316, 204), cooper_facade),
    "fantasy_loft_dormer": Piece((0, 0, 88, 86), loft_dormer),
    "fantasy_market_canopy": Piece((0, 0, 148, 74), market_canopy),
    "fantasy_burial_entry": Piece((0, 0, 328, 158), burial_entry),
    "fantasy_barrow_embedded_portal": Piece((0, 0, 328, 158), burial_portal),
    "fantasy_burial_bell": Piece((0, 0, 48, 46), burial_bell),
    "fantasy_bell_frame": Piece((0, 0, 222, 212), bell_frame),
    "fantasy_cistern_spout": Piece((0, 0, 148, 160), cistern_spout),
    "fantasy_grave_niche": Piece((0, 0, 128, 112), grave_niche),
    "fantasy_strata": Piece((0, 0, 144, 120), strata),
    "fantasy_pines": Piece((0, 0, 146, 158), pines),
    "fantasy_shelter_face": Piece((0, 0, 232, 132), shelter_face),
    "fantasy_junk_heap": Piece((0, 0, 160, 100), junk_heap),
}

#: Walls and land behind the walk. They have no contour.
BACKDROPS = {"fantasy_fell_bank", "fantasy_strata", "fantasy_pines", "fantasy_interior_bay", "fantasy_interior_bay_sage",
             "fantasy_grave_niche", "fantasy_shelter_face", "fantasy_interior_window_bay", "fantasy_interior_window_bay_high",
             "fantasy_interior_window_bay_sage", "fantasy_interior_window_bay_sage_high"}
#: Art that rooms draw larger than its frame. The factor keeps its samples.
ENLARGED = {"fantasy_joinery_post": 1.25, "fantasy_joinery_knee": 1.25, "fantasy_trestle": 1.5, "fantasy_service_counter": 1.25,
            "fantasy_turf_shelf": 1.5, "fantasy_flagstone_ledge": 1.5, "fantasy_hearth_flue": 1.5}

PIECES = {
    name: p if p.sever_parts else Piece.foreground(
        p.frame, p.draw, enlarged=ENLARGED.get(name, 1), ink=0.0 if name in BACKDROPS else INK,
        contacts=p.contacts, body=p.body)
    for name, p in PIECES.items()
}

TARGETS = targets(PIECES, {})


# Source-ready static architectural elevations for Scene Composer.
SCENE_ASSETS = {name: {'size': (int(piece.frame[2]-piece.frame[0]), int(piece.frame[3]-piece.frame[1]))}
                for name, piece in PIECES.items() if not piece.sever_parts}

def source_frame(target, row, index, density=1):
    from ._district_props import draw
    if row != 'idle' or index != 0 or density not in (1,2,3):
        raise ValueError('Static district prop requires idle frame zero and density 1-3')
    return draw(target, replace(PIECES[target], px=float(density)), {}), SCENE_ASSETS[target]['size']
