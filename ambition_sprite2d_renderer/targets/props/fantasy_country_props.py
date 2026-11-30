"""Draw scenery for the burial chambers and the high road."""

from __future__ import annotations

import math

from ._district_props import Piece, targets
from ._town_kit import box, scale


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


PIECES = {
    "fantasy_grave_niche": Piece((0, 0, 128, 112), grave_niche, px=1.5),
    "fantasy_strata": Piece((0, 0, 144, 120), strata, px=1.5),
    "fantasy_pines": Piece((0, 0, 146, 158), pines, px=1.5),
    "fantasy_shelter_face": Piece((0, 0, 232, 132), shelter_face, px=1.5),
    "fantasy_junk_heap": Piece((0, 0, 160, 100), junk_heap, px=1.5),
}

TARGETS = targets(PIECES, {})
