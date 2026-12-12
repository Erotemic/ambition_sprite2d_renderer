"""Produce and seafood for Noodle markets and kitchens.

Static silhouettes and preparation states; no collision or cooking rules.
Shared contours, material lighting and shell anatomy are independent of the
other food overlays. No source-image pixels or ground shadows.
"""
from functools import partial
from math import cos, hypot, pi, sin
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, curve, cubic, clipped

INK = '#3c3530'
LEAF = ('#2c563e','#507f43','#91b85d','#cee68c')
DARK_LEAF = ('#234b3b','#376e48','#679a57','#a8d076')
PALE_LEAF = ('#6c8a49','#a6bd6e','#d3dfa1','#f0edc4')
STALK = ('#82945e','#c4d0a0','#e4ebc6','#fff4db')
SKIN = ('#183f2d','#2e6540','#538c4e','#99c26e')
CUKE = ('#83a15f','#b6cb84','#dbe8b8','#f5f4d6')
ZUC = ('#2c5342','#608b54','#94b278','#cbd9a1')
SQUASH_FLESH = ('#8fa371','#c7d69a','#e5e8b6','#f8f2cc')
AUB = ('#37263f','#62406d','#97629b','#c99bc6')
FLESH = ('#b5ae81','#d7d0a3','#eee5bf','#fff8db')
ROOT = ('#b6b49a','#d8dac0','#efeed8','#fff8e7')
BAMBOO = ('#88703f','#b69c65','#ddc68d','#f4e3b7')
SPROUT = ('#a8a58b','#d9d6b7','#f3edd2','#fffbe5')
CAP = ('#64422f','#986c4c','#c6976a','#e7c6a2')
GILL = ('#937454','#b49b78','#e4d1b1','#fff2d6')
SEAWEED = ('#263b34','#365e42','#719450','#a6bd75')
WAKAME = ('#244e40','#397d59','#6bb37b','#b1d99c')
SWEET_SKIN = ('#733d45','#a15a58','#c97b6b','#e1a38b')
SWEET_FLESH = ('#b36a33','#df994e','#f6c370','#ffe4a1')
RAW_LOBSTER = ('#364447','#50665f','#829274','#c0ae86')
COOKED = ('#87352c','#bc4d35','#e37946','#ffb378')
RAW_CRAB = ('#4a4f43','#7a8764','#b5b18a','#ded4a0')
CLAM = ('#625b57','#9e8b78','#cbb59a','#f1ddbb')
MUSSEL = ('#202a38','#3e5066','#63768e','#a3b0b7')
OYSTER = ('#626461','#91918a','#c8c4ad','#e6dfc8')
NACRE = ('#959c8d','#c6c8b8','#e6ded0','#fffae4')
MEAT = ('#a48865','#cbb18b','#ead2a8','#fff1cc')
ORANGE_MEAT = ('#94492e','#d07e44','#edaa66','#ffe0a2')
SCALLOP = ('#80534b','#b27c68','#e3b49c','#f5d6ba')
OCTOPUS = ('#724254','#a66b78','#d394a1','#f1c0bd')
SUCKER = ('#9b6b73','#c9949c','#eac1b9','#ffe6d4')


def arc(x,y,rx,ry,a=0,b=2*pi,n=48):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def paint(c,pts,pal,seed=0,edge=INK,w=1.05):
    mask=surface(c,pts,pal,kind='shell',seed=seed)
    if edge:
        c.line(pts,edge,w,closed=True)
    return mask


def smooth(c,pts,pal,seed=0,edge=INK,w=1.05):
    return paint(c,curve(pts,closed=True),pal,seed,edge,w)


def oval(c,x,y,rx,ry,pal,seed=0,angle=0,edge=INK,w=1.05):
    pts=arc(0,0,rx,ry)
    return paint(c,[(x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle)) for a,b in pts],pal,seed,edge,w)


def grain(c,mask,bounds,seed,count,colors,r=(.35,1.0)):
    rng=Random(seed); x0,y0,x1,y1=bounds
    d=Canvas(c.size,super_scale=c.s)
    for _ in range(count):
        x=rng.uniform(x0,x1); y=rng.uniform(y0,y1); a=rng.uniform(*r)
        d.oval((x,y),a,a*rng.uniform(.45,1),rng.choice(colors),None,angle=rng.uniform(-pi,pi))
    clipped(c,d,mask)


def line(c,pts,col,width=1):
    c.line(pts,col,width)


def tube(c,pts,width,pal,edge=INK):
    if edge: line(c,pts,edge,width+1.5)
    line(c,pts,pal[1],width)
    line(c,[(x-width*.12,y-width*.18) for x,y in pts],pal[2],max(.65,width*.24))


def local(origin,end):
    """Local +x along the long axis, +y across it; units are logical pixels."""
    x,y=origin; dx=end[0]-x; dy=end[1]-y; length=hypot(dx,dy)
    ux,uy=dx/length,dy/length
    return length, lambda a,b:(x+ux*a-uy*b,y+uy*a+ux*b)


def leaf(c,base,tip,width,pal=LEAF,seed=0,ruffle=.13):
    length,q=local(base,tip)
    # A broad asymmetric leaf, with tapered serrations and a raised midrib.
    points=[q(0,0)]
    for sign in (1,-1):
        inds=range(1,25) if sign==1 else range(24,0,-1)
        for i in inds:
            t=i/25; r=width*sin(pi*t)**.83*(1+ruffle*sin(i*2.4+seed))
            points.append(q(length*t,sign*r))
        if sign==1: points.append(q(length,0))
    mask=paint(c,points,pal,seed,edge=pal[0],w=.9)
    d=Canvas(c.size,super_scale=c.s)
    d.line([q(length*t,.9*sin(pi*t)) for t in (0,.24,.5,.76,.96)],pal[2],1.35)
    for t in (.22,.38,.54,.7,.82):
        r=width*sin(pi*t)**.83
        for s in (-1,1):
            d.line([q(length*t,0),q(length*(t+.09),s*r*.48),q(length*min(.97,t+.17),s*r*.76)],pal[1] if s==1 else pal[2],.75)
    clipped(c,d,mask)


def bok_choy(c):
    # Fan of spoon-shaped leaves with broad, distinct pale petioles.
    for i,(base,tip,w) in enumerate((((76,111),(37,26),20),((73,111),(73,13),23),((79,110),(117,30),21),((69,111),(24,54),16),((83,110),(126,55),15))):
        leaf(c,base,tip,w,DARK_LEAF if i%2==0 else LEAF,10+i,.11)
    for i,(b,t) in enumerate((((73,123),(42,55)),((76,124),(72,41)),((80,123),(109,58)),((70,122),(52,81)),((83,122),(99,80)))):
        length,q=local(b,t)
        pts=[q(0,-8),q(length*.25,-12),q(length*.68,-7),q(length,0),q(length*.68,6),q(length*.25,10),q(0,7)]
        smooth(c,pts,STALK,22+i,edge=STALK[0])
        line(c,[q(4,-2),q(length*.4,-1.5),q(length*.78,0)],STALK[3],1.6)
    oval(c,76,125,15,4,ROOT,9,edge=STALK[0])


def napa(c):
    # Upright oblong head, pale overlapping ribs and crinkled green ends.
    smooth(c,[(49,127),(35,110),(33,70),(41,35),(59,17),(81,13),(105,24),(117,52),(117,91),(102,121),(81,130)],PALE_LEAF,4)
    for i,(base,tip,w) in enumerate((((70,123),(42,30),19),((77,123),(79,15),23),((83,124),(110,37),20),((66,123),(36,60),18),((90,123),(113,66),18))):
        leaf(c,base,tip,w,PALE_LEAF if i%2 else LEAF,12+i,.24)
    for i,(base,tip,w) in enumerate((((68,125),(43,55),12),((79,126),(77,34),16),((89,124),(106,58),13))):
        length,q=local(base,tip)
        pts=[q(0,-w*.45),q(length*.35,-w),q(length*.7,-w*.45),q(length,0),q(length*.7,w*.4),q(length*.35,w*.8),q(0,w*.45)]
        smooth(c,pts,STALK,8+i,edge=STALK[0],w=.8)
        line(c,[q(4,0),q(length*.45,0),q(length*.9,0)],STALK[3],1.4)


def long_veg(c,kind):
    # Longitudinal silhouette, rather than rotating a generic ellipse.
    if kind=='eggplant':
        a,b=(27,119),(112,34); pal=AUB; width=26
        profile=[(0,0),(8,-16),(24,-25),(43,-26),(63,-21),(83,-12),(104,-9),(115,0),(102,10),(78,16),(58,25),(31,30),(12,20)]
    elif kind=='cucumber':
        a,b=(21,113),(122,37); pal=SKIN; width=17
        profile=[(0,0),(7,-12),(25,-16),(56,-17),(92,-15),(115,-11),(126,0),(117,11),(88,16),(56,18),(20,16),(6,10)]
    elif kind=='zucchini':
        a,b=(21,112),(120,36); pal=ZUC; width=19
        profile=[(0,0),(8,-15),(28,-19),(57,-18),(87,-14),(112,-12),(125,0),(116,10),(89,13),(61,17),(28,19),(7,13)]
    else: # Daikon tapers into a narrow root with a leafy crown.
        a,b=(24,124),(101,38); pal=ROOT; width=21
        profile=[(0,0),(16,-5),(32,-11),(53,-16),(74,-21),(96,-22),(112,-13),(115,0),(108,17),(85,22),(62,18),(35,10),(15,4)]
    _,q=local(a,b)
    mask=smooth(c,[q(x,y) for x,y in profile],pal,3)
    d=Canvas(c.size,super_scale=c.s)
    if kind=='eggplant':
        d.line(cubic(q(18,-13),q(41,-22),q(65,-17),q(85,-8)),AUB[3],3.0)
        d.line(cubic(q(20,-9),q(39,-15),q(54,-14),q(60,-12)),AUB[2],1.3)
    else:
        for off in (-.62,-.30,.3,.61):
            pts=[q(t,width*off*(.64+.36*sin(pi*t/125))) for t in range(12,115,8)]
            if kind=='cucumber':
                d.line(pts,pal[2] if off<0 else pal[0],.9)
            elif kind=='zucchini':
                # Pale longitudinal flecking is finer than cucumber's warty skin.
                d.line(pts,pal[3] if off<0 else pal[1],1.1)
        rng=Random(41)
        for i in range(110 if kind=='cucumber' else 50):
            x=rng.uniform(13,119); y=rng.uniform(-width,width)
            if kind=='daikon':
                d.line([q(x,y),q(x+2,y+.4)],'#b6af92',.65)
            elif kind=='cucumber':
                r=rng.uniform(.6,1.25)
                d.disk(q(x,y),r,pal[0],None)
                d.disk(q(x-.45,y-.45),r*.55,pal[3],None)
            else:
                d.line([q(x,y),q(x+2.2,y+.15)],pal[3] if i%2 else pal[1],.65)
    clipped(c,d,mask)
    if kind=='eggplant':
        smooth(c,[q(91,-12),q(106,-12),q(116,-8),q(122,0),q(115,10),q(92,18),q(101,5),q(85,1),q(100,-4)],LEAF,2,edge=LEAF[0])
        tube(c,[q(117,0),q(126,-3),q(131,-8)],5,LEAF)
    elif kind in ('zucchini','cucumber'):
        if kind=='zucchini':
            # Squash stems have a broad angular collar and a short ribbed stalk.
            smooth(c,[q(115,-8),q(123,-6),q(129,-4),q(131,4),q(123,7),q(116,7)],LEAF,6,edge=LEAF[0])
            for i in (-3,0,3): line(c,[q(119,i),q(130,i*.7)],LEAF[2],.9)
        else:
            tube(c,[q(121,0),q(128,-1)],3,LEAF)
    else:
        for i,t in enumerate(((79,9),(108,9),(134,24),(128,46))):
            leaf(c,q(111,0),t,8,LEAF,17+i,.18)
        tube(c,[q(4,1),q(-4,1),q(-9,3)],1.4,ROOT,edge=ROOT[0])


def veg_slice(c,kind):
    pal,inside,rx,ry={'cucumber':(SKIN,CUKE,39,29),'zucchini':(ZUC,SQUASH_FLESH,43,32),
                      'eggplant':(AUB,FLESH,45,34),'daikon':(ROOT,ROOT,40,31)}[kind]
    x,y=76,69
    oval(c,x,y+12,rx,ry,pal,13)
    oval(c,x,y,rx,ry,pal,14)
    oval(c,x,y,rx-4,ry-3,inside,15,edge=pal[1],w=.75)
    if kind in ('cucumber','zucchini'):
        oval(c,x,y,(rx-4)*.59,(ry-3)*.61,inside,21,edge=inside[1],w=.7)
        for k in range(3):
            a=2*pi*k/3+.3
            for j in range(4):
                b=a+(j-1.5)*.23; r=10+(j%2)*7
                c.oval((x+r*cos(b),y+r*.75*sin(b)),3.0,1.2,inside[3],inside[1],.5,angle=b)
    elif kind=='eggplant':
        rng=Random(7)
        for k in range(24):
            a=rng.uniform(0,2*pi); r=rng.uniform(.23,.74)
            c.oval((x+rx*r*cos(a),y+ry*r*sin(a)),1.9,1.0,'#bfa978','#9c895c',.4,angle=a+.7)
    else:
        line(c,arc(x,y,rx*.71,ry*.71,.2,2*pi-.2),ROOT[1],.65)
        for a in range(0,360,30):
            t=a*pi/180; line(c,[(x+rx*.23*cos(t),y+ry*.23*sin(t)),(x+rx*.81*cos(t),y+ry*.81*sin(t))],ROOT[2],.7)
    line(c,arc(x,y,rx-2,ry-1,pi+.25,1.65*pi),inside[3],1.35)


def bamboo_shoot(c):
    # Overlapping tapered husks; alternate facing folds, with a pale cut base.
    smooth(c,[(36,123),(30,109),(39,78),(55,47),(76,14),(91,40),(110,77),(122,109),(117,123),(76,134)],BAMBOO,1)
    for i,(y,xl,xr,tip) in enumerate(((30,62,93,76),(52,48,106,73),(77,38,115,62),(104,31,121,94))):
        pts=[(xl,y+9),(tip-7,y-18),(tip+6,y-24),(xr,y+9),(xr-3,y+22),(76,y+27),(xl+3,y+20)]
        smooth(c,pts,BAMBOO if i<3 else STALK,8+i,edge=BAMBOO[0],w=.85)
        line(c,cubic((xl+4,y+10),(tip-7,y+7),(tip+3,y-8),(tip+6,y-15)),BAMBOO[3],1.0)
        line(c,cubic((xl+3,y+18),(70,y+30),(92,y+30),(xr-3,y+19)),BAMBOO[0],.9)
    oval(c,76,124,41,11,FLESH,8,edge=BAMBOO[0])
    line(c,arc(76,124,33,7,.15,pi-.15),FLESH[3],1.0)


def bamboo_slices(c):
    for i,(x,y) in enumerate(((57,52),(92,74),(54,99))):
        pts=[(x-28,y+8),(x-17,y-18),(x-6,y-29),(x+13,y-15),(x+28,y+8),(x+13,y+15),(x-11,y+15)]
        smooth(c,[(a,b+5) for a,b in pts],BAMBOO,30+i)
        smooth(c,pts,FLESH,32+i,edge=BAMBOO[0])
        for off in (6,13,21):
            line(c,curve([(x-off,y+7),(x-off*.7,y-4),(x-5,y-24),(x+off*.6,y-3),(x+off,y+8)]),BAMBOO[1],.8)
        line(c,[(x-20,y+7),(x+21,y+7)],FLESH[3],1)


def bean_sprouts(c):
    rng=Random(73)
    for i in range(25):
        x=rng.uniform(37,116); y=rng.uniform(43,102); a=rng.uniform(0,2*pi)
        length=rng.uniform(21,36); dx=cos(a)*length; dy=sin(a)*length*.8
        pts=cubic((x,y),(x+dx*.35-5,y+dy*.1-6),(x+dx*.8+5,y+dy*.7),(x+dx,y+dy))
        tube(c,pts,2.6,SPROUT,edge='#8c9179')
        end=pts[-1]
        c.oval(end,3.8,2.5,'#e0c768','#99874d',.6,angle=a)
        if i%4==0: c.oval((end[0]+1.5,end[1]-1.8),2.1,1.5,'#a3b365',None,angle=a)


def shiitake(c,sliced=False):
    if sliced:
        # Vertical section with pale flesh and radiating gills beneath the cap.
        smooth(c,[(32,67),(40,43),(58,28),(78,24),(102,34),(119,60),(115,72),(91,75),(88,111),(76,123),(62,111),(63,75),(41,76)],CAP,3)
        smooth(c,[(38,64),(50,42),(75,34),(101,44),(111,65),(84,67),(82,111),(73,116),(68,109),(70,67)],FLESH,4,edge=CAP[0],w=.85)
        for i in range(9):
            x=41+i*8; line(c,[(x,66),(74+(x-74)*.45,57)],GILL[0],.9)
        line(c,[(76,78),(76,107)],FLESH[3],1.4)
    else:
        smooth(c,[(59,66),(91,66),(87,95),(92,119),(76,129),(59,123),(62,93)],GILL,9)
        oval(c,76,70,48,18,GILL,1)
        for i in range(20):
            a=.1+(pi-.2)*i/19
            line(c,[(76+13*cos(a),70+4*sin(a)),(76+44*cos(a),70+16*sin(a))],GILL[0],.85)
        pts=curve([(27,67),(29,48),(47,27),(72,19),(101,27),(118,46),(125,65),(111,74),(78,78),(48,74)],closed=True)
        mask=paint(c,pts,CAP,8)
        grain(c,mask,(26,20,126,78),12,160,(CAP[1],CAP[3]),(.4,1.1))
        # Shiitake cap has irregular cream-colored fissures, not white spots.
        for x,y,dx,dy in ((50,40,16,12),(81,28,-7,18),(102,45,-16,8),(65,64,8,-13)):
            line(c,[(x,y),(x+dx*.45,y+dy*.35+2),(x+dx,y+dy)],GILL[2],1.4)
            line(c,[(x+dx*.45,y+dy*.35+2),(x+dx*.15,y+dy*.8)],GILL[1],.75)


def enoki(c):
    rng=Random(20)
    for i in range(20):
        x=76+rng.uniform(-38,38); y=rng.uniform(22,57)
        b=(76+rng.uniform(-15,15),125+rng.uniform(-3,3))
        pts=cubic(b,(b[0]-5,103),(x+5,72),(x,y+2))
        tube(c,pts,rng.uniform(2.6,4.1),GILL,edge=GILL[0])
        r=rng.uniform(4,7)
        c.oval((x,y),r,r*.57,'#e8d5b7',GILL[0],.7)
        c.oval((x-1,y-1.5),r*.48,r*.22,'#fff2d8',None)
    smooth(c,[(58,123),(64,115),(84,115),(94,124),(88,132),(62,133)],GILL,5,edge=GILL[0])


def edamame(c,beans=False):
    if beans:
        for i,(x,y,a) in enumerate(((48,43,.1),(86,40,-.5),(111,65,.7),(54,77,-.4),(87,83,.2),(39,111,.5),(76,113,-.3),(109,111,.35))):
            # Kidney bean outline in a local rotated frame.
            q=lambda u,v:(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
            smooth(c,[q(-14,1),q(-10,-9),q(2,-12),q(13,-5),q(12,6),q(4,10),q(-1,5),q(-8,8)],LEAF,21+i,edge=LEAF[0],w=.8)
            line(c,[q(-8,-4),q(0,-7),q(6,-5)],LEAF[3],.95)
    else:
        pts=curve([(22,105),(35,86),(42,70),(59,66),(70,47),(90,46),(104,32),(121,37),(127,51),(116,70),(103,78),(89,92),(70,99),(54,111),(35,115)],closed=True)
        mask=paint(c,pts,LEAF,31)
        for i,(x,y,a) in enumerate(((48,91,-.6),(77,73,-.6),(104,51,-.65))):
            oval(c,x,y,17,12,LEAF,32+i,angle=a,edge=None)
            line(c,arc(x,y,9,6,pi+.3,1.7*pi),LEAF[3],1.2)
        line(c,curve([(23,105),(48,106),(70,92),(95,80),(116,60),(125,44)]),LEAF[0],1.2)
        tube(c,[(121,39),(132,27)],3,LEAF)
        grain(c,mask,(22,32,128,117),10,120,(LEAF[2],LEAF[3]),(.25,.6))


def kombu(c):
    pts=curve([(41,127),(24,112),(33,88),(22,66),(34,45),(25,23),(51,17),(67,25),(92,17),(110,29),(103,55),(122,76),(110,92),(125,116),(102,129),(83,124),(60,133)],closed=True)
    mask=paint(c,pts,SEAWEED,27,edge=SEAWEED[0])
    d=Canvas(c.size,super_scale=c.s)
    for i in range(8):
        x=35+i*11
        d.line(curve([(x,22),(x+7,47),(x-4,70),(x+9,96),(x,129)]),SEAWEED[2] if i%2 else SEAWEED[0],1.1)
    clipped(c,d,mask)
    grain(c,mask,(22,17,125,133),19,180,('#82946e','#b1b59a','#3b5744'),(.3,.8))
    line(c,curve([(40,127),(36,100),(39,71),(38,46),(47,20)]),SEAWEED[3],.95)


def wakame(c):
    for i,(b,t,w) in enumerate((((74,129),(32,45),17),((75,129),(55,18),18),((75,130),(84,17),21),((77,130),(118,39),16),((79,130),(127,76),14),((72,130),(26,85),12))):
        leaf(c,b,t,w,WAKAME,34+i,.35)
    tube(c,[(74,133),(77,110),(78,82),(83,57)],3.5,WAKAME,edge=WAKAME[0])


def sweet_potato(c,half=False):
    pts=curve([(23,94),(33,67),(59,41),(87,29),(109,39),(125,60),(116,86),(89,109),(62,119),(38,115)],closed=True)
    mask=paint(c,pts,SWEET_SKIN,29)
    grain(c,mask,(23,29,125,119),9,165,(SWEET_SKIN[0],SWEET_SKIN[3]),(.3,1.0))
    for x,y in ((49,77),(79,47),(91,82),(55,108),(110,61)):
        line(c,[(x-3,y+1),(x,y-2),(x+3,y)],SWEET_SKIN[0],.85)
    if half:
        oval(c,87,61,38,31,SWEET_SKIN,3,angle=-.35)
        oval(c,87,60,34,27,SWEET_FLESH,4,angle=-.35,edge=SWEET_SKIN[1])
        line(c,arc(87,60,25,19,pi+.15,1.75*pi),SWEET_FLESH[3],1.0)
        for a in (.3,1.8,3.4,4.9):
            line(c,[(87+10*cos(a),60+9*sin(a)),(87+23*cos(a+.15),60+16*sin(a+.15))],SWEET_FLESH[2],.65)


# --- Seafood: family-specific shell and anatomical geometry ----------------


def limb(c,points,width,pal):
    # Jointed legs and arms with a real tapered last segment.
    for i,(a,b) in enumerate(zip(points,points[1:])):
        w=width*(1-.28*i)
        tube(c,[a,b],w,pal)
        if i<len(points)-2:
            c.disk(b,w*.58,pal[1],INK,.65)
            c.disk((b[0]-.7,b[1]-.7),w*.20,pal[3],None)


def claw(c,base,tip,pal,large=True):
    length,q=local(base,tip); l=length; w=11 if large else 9
    # Palm and two curved fingers, with an open notch (not a black line).
    points=[q(0,-w*.45),q(l*.22,-w*.85),q(l*.49,-w),q(l*.74,-w*.75),q(l,-w*.52),
            q(l*.91,-w*.17),q(l*.68,-w*.23),q(l*.57,0),q(l*.76,w*.16),q(l*.98,w*.5),
            q(l*.74,w*.93),q(l*.48,w*.93),q(l*.20,w*.62),q(0,w*.38)]
    smooth(c,points,pal,11,edge=INK)
    line(c,cubic(q(l*.14,-w*.4),q(l*.36,-w*.82),q(l*.62,-w*.7),q(l*.78,-w*.52)),pal[3],1.15)
    line(c,[q(l*.24,-w*.8),q(l*.32,0),q(l*.24,w*.6)],pal[0],1.1)


def lobster(c,cooked=False,tail_only=False):
    pal=COOKED if cooked else RAW_LOBSTER
    # View from above, head at the upper left, tail curving towards lower right.
    if not tail_only:
        # Antennae curve away from the eyes. Four leg pairs on each side.
        for pts in (((58,40),(29,24),(19,8),(8,17)),((78,39),(103,15),(128,9),(141,22))):
            tube(c,cubic(*pts),1.9,pal)
        for i in range(4):
            y=63+i*9; x=69+i*2
            limb(c,[(x-12,y),(x-29,y+4),(x-43,y+18)],4.0-i*.28,pal)
            limb(c,[(x+12,y),(x+30,y+5),(x+40,y+18)],4.0-i*.28,pal)
        limb(c,[(57,61),(34,48),(30,36)],8,pal)
        limb(c,[(86,61),(111,46),(116,32)],8,pal)
        claw(c,(30,40),(22,15),pal,True)
        claw(c,(113,38),(126,14),pal,True)
    # Fanned tail flippers behind the overlapping abdominal segments.
    for i,(x,y) in enumerate(((65,134),(82,137),(100,131))):
        smooth(c,[(81,115),(x-12,y-8),(x-10,y+2),(x+1,y+5),(x+11,y-2),(89,116)],pal,5+i)
        line(c,[(83,119),(x,y+1)],pal[2],1.0)
    # Segment rings flare outward near their leading edge.
    for i in reversed(range(5)):
        x=74+i*2; y=79+i*9; r=18-i*1.7
        pts=curve([(x-r,y-7),(x-r-2,y+1),(x-r*.78,y+8),(x,y+11),(x+r*.78,y+8),(x+r+2,y+1),(x+r,y-7),(x,y-9)],closed=True)
        paint(c,pts,pal,7+i)
        line(c,arc(x,y+1,r*.87,7,.14,pi-.14),pal[0],1.3)
        line(c,arc(x-1,y-1,r*.8,6,pi+.24,1.65*pi),pal[3],1.15)
    if tail_only:
        oval(c,74,70,19,11,MEAT,2,edge=pal[0])
        oval(c,74,69,15,8,MEAT,3,edge=MEAT[1],w=.7)
        line(c,arc(74,69,10,5,.1,pi-.1),MEAT[0],.7)
    else:
        pts=curve([(57,46),(65,37),(78,37),(90,47),(94,62),(87,80),(74,85),(60,81),(51,64)],closed=True)
        mask=paint(c,pts,pal,7)
        grain(c,mask,(50,36,95,85),11,70,(pal[0],pal[3]),(.3,.8))
        line(c,cubic((74,42),(72,57),(75,69),(74,79)),pal[0],1.1)
        line(c,cubic((58,49),(52,59),(57,67),(60,70)),pal[3],1.35)
        for x in (62,83):
            tube(c,[(x,43),(x-1,36)],3,pal)
            c.disk((x-1,35),3.1,'#242829',INK,.65)
            c.disk((x-1.7,34.2),.8,'#fff1ce',None)
        smooth(c,[(68,43),(72,30),(77,43)],pal,8,edge=pal[0],w=.8)


def crab(c,cooked=False):
    pal=COOKED if cooked else RAW_CRAB
    for side in (-1,1):
        for i in range(4):
            x=76+side*(27-i*2); y=78+i*9
            limb(c,[(x,y),(76+side*(44+i*1.2),y-4),(76+side*(57+i*.6),y+7),(76+side*(63-i*.9),y+18)],6-i*.7,pal)
        limb(c,[(76+side*25,71),(76+side*48,57),(76+side*51,44)],10,pal)
        claw(c,(76+side*48,53),(76+side*42,22),pal,True)
    pts=curve([(43,63),(49,53),(63,47),(76,49),(89,47),(103,53),(111,64),(113,78),(106,97),(92,106),(76,109),(58,105),(44,94),(39,78)],closed=True)
    mask=paint(c,pts,pal,42)
    grain(c,mask,(40,47,113,109),5,125,(pal[0],pal[3]),(.3,1))
    line(c,cubic((46,69),(58,52),(94,52),(106,69)),pal[3],2)
    for side in (-1,1):
        line(c,cubic((76+side*5,64),(76+side*15,70),(76+side*11,87),(76+side*22,95)),pal[0],1.05)
        tube(c,[(76+side*15,54),(76+side*16,45)],4,pal)
        c.disk((76+side*16,44),3.7,'#252629',INK,.7)
        c.disk((75+side*16,43),1,'#fff0d1',None)
    line(c,[(69,59),(76,62),(83,59)],pal[0],1.1)


def clam_shape(x,y,rx,ry):
    # Hinge at the top; broad curved ventral edge.
    return curve([(x,y-ry),(x+rx*.55,y-ry*.77),(x+rx*.91,y-ry*.32),(x+rx,y+ry*.24),
                  (x+rx*.75,y+ry*.77),(x,y+ry),(x-rx*.75,y+ry*.77),(x-rx,y+ry*.24),(x-rx*.91,y-ry*.32),(x-rx*.55,y-ry*.77)],closed=True)


def clam_valve(c,x,y,rx,ry,inside=False):
    pts=clam_shape(x,y,rx,ry)
    mask=paint(c,pts,NACRE if inside else CLAM,13)
    d=Canvas(c.size,super_scale=c.s)
    if inside:
        p=clam_shape(x,y,rx*.84,ry*.82)
        paint(d,p,NACRE,14,edge=CLAM[1],w=.7)
        d.line(arc(x,y+1,rx*.68,ry*.67,.18,pi-.18),NACRE[3],1.65)
        d.oval((x+rx*.26,y-ry*.12),rx*.20,ry*.25,NACRE[1],None)
    else:
        for i in range(1,8):
            t=i/8
            p=clam_shape(x,y-ry*(1-t),rx*t,ry*t)
            d.line(p[1:-1],CLAM[0],.7,closed=True)
            d.line([(a,b+1.1) for a,b in p[4:]],CLAM[3],.8)
        for a in (-.8,-.4,.4,.8):
            d.line(cubic((x,y-ry),(x+rx*a*.6,y-ry*.4),(x+rx*a*.8,y+ry*.55),(x+rx*a,y+ry*.95)),CLAM[2],.48)
        grain(c,mask,(x-rx,y-ry,x+rx,y+ry),2,90,(CLAM[1],CLAM[3]),(.3,.75))
    clipped(c,d,mask)


def clam(c,opened=False):
    if opened:
        clam_valve(c,77,48,45,29,True)
        clam_valve(c,76,93,48,34,True)
        smooth(c,[(43,94),(48,79),(68,73),(91,78),(109,90),(101,107),(80,117),(57,111)],MEAT,7,edge=MEAT[0])
        smooth(c,[(62,91),(76,83),(89,86),(97,99),(83,105),(69,104)],ORANGE_MEAT,8,edge=MEAT[0],w=.8)
        line(c,cubic((48,100),(60,109),(76,110),(89,105)),MEAT[3],1.5)
    else:
        clam_valve(c,76,81,51,37)
        line(c,curve([(28,93),(47,111),(75,119),(101,112),(125,94)]),CLAM[0],1.45)
        line(c,curve([(34,99),(52,114),(76,121),(99,115),(119,101)]),CLAM[3],.85)


def mussel_shape(x,y,scale=1):
    return [(x+u*scale,y+v*scale) for u,v in curve([(-38,36),(-46,20),(-38,-1),(-12,-26),(12,-43),(35,-38),(44,-22),(39,1),(22,24),(-10,36)],closed=True)]


def mussel_valve(c,x,y,scale=1,inside=False):
    pts=mussel_shape(x,y,scale); mask=paint(c,pts,NACRE if inside else MUSSEL,15,edge=MUSSEL[0])
    q=lambda u,v:(x+u*scale,y+v*scale)
    if inside:
        paint(c,mussel_shape(x,y,scale*.86),NACRE,19,edge=MUSSEL[2],w=.7)
        line(c,cubic(q(-30,25),q(-12,19),q(25,6),q(31,-25)),NACRE[3],1.5)
    else:
        d=Canvas(c.size,super_scale=c.s)
        for i in range(6):
            t=i/6
            d.line(cubic(q(-37,32),q(-35+30*t,-1-10*t),q(8+23*t,-39+15*t),q(34+3*t,-28+13*t)),MUSSEL[2] if i%2 else MUSSEL[0],.85)
        d.line(cubic(q(-29,19),q(-11,-10),q(10,-26),q(24,-30)),MUSSEL[3],1.65)
        clipped(c,d,mask)


def mussel(c,opened=False):
    if not opened:
        mussel_valve(c,76,76,1.13)
        line(c,cubic((35,114),(58,122),(110,81),(122,43)),MUSSEL[0],1.6)
    else:
        mussel_valve(c,58,67,.94,True)
        mussel_valve(c,88,89,.98,True)
        smooth(c,[(62,119),(60,106),(77,78),(91,64),(108,64),(119,75),(114,93),(91,113),(76,125)],ORANGE_MEAT,3,edge=MEAT[0])
        line(c,cubic((70,112),(84,105),(101,87),(104,76)),ORANGE_MEAT[3],1.6)
        line(c,cubic((65,112),(80,90),(85,83),(91,78)),ORANGE_MEAT[0],1.2)


def oyster_outline(x,y,rx,ry,seed=4):
    rng=Random(seed); pts=[]
    for i in range(80):
        a=2*pi*i/80
        r=1+.075*sin(5*a+.7)+.055*cos(9*a)+rng.uniform(-.035,.035)
        # Irregular elongated shell with a narrow hinge.
        f=.83+.17*sin(a)
        pts.append((x+rx*f*r*cos(a)+5*sin(a),y+ry*r*sin(a)))
    return pts


def oyster(c,opened=False):
    x,y=76,77; rx,ry=43,55
    pts=oyster_outline(x,y,rx,ry); mask=paint(c,pts,OYSTER,6)
    d=Canvas(c.size,super_scale=c.s)
    if not opened:
        for i in range(1,8):
            t=i/8
            p=[(x+(a-x)*t,y-ry*(1-t)+(b-y)*t) for a,b in pts]
            d.line(p,OYSTER[0],1.15,closed=True)
            d.line([(a,b+1.6) for a,b in p],OYSTER[3],.8,closed=True)
        for a in (-1.0,-.62,-.23,.25,.63,1.0):
            d.line(curve([(x-3,y-ry+4),(x+rx*a*.55,y-20),(x+rx*a*.9,y+22),(x+rx*a*.56,y+ry-6)]),OYSTER[1],1.1)
        grain(c,mask,(30,18,122,137),17,220,(OYSTER[0],OYSTER[3]),(.45,1.25))
    else:
        inner=[(x+(a-x)*.84,y+(b-y)*.84) for a,b in pts]
        paint(d,inner,NACRE,7,edge=OYSTER[1],w=.8)
        smooth(d,[(64,37),(86,45),(97,62),(94,78),(106,95),(94,112),(77,119),(55,111),(46,93),(54,77),(47,61)],MEAT,8,edge=MEAT[0])
        smooth(d,[(66,52),(82,49),(88,63),(79,79),(91,88),(87,103),(69,108),(58,94),(65,78),(58,66)],NACRE,9,edge=MEAT[1],w=.7)
        d.line(cubic((54,85),(50,102),(67,117),(85,110)),MEAT[3],1.6)
        d.line(cubic((62,54),(71,47),(80,53),(82,61)),NACRE[3],1.4)
    clipped(c,d,mask)
    line(c,[(a,b-1) for a,b in pts[20:43]],OYSTER[3],1.3)


def scallop_valve(c,x,y,rx,ry,inside=False):
    # Fan starts at a narrow hinge, with paired auricles and fluted radial ribs.
    pts=[(x-rx*.20,y-ry),(x-rx*.53,y-ry*.94),(x-rx*.53,y-ry*.60)]
    for i in range(65):
        a=pi-i*pi/64
        r=1+.035*cos(18*a)
        pts.append((x+rx*r*cos(a),y-ry*.33+ry*1.33*r*sin(a)))
    pts.extend([(x+rx*.53,y-ry*.60),(x+rx*.53,y-ry*.94),(x+rx*.20,y-ry)])
    mask=paint(c,pts,NACRE if inside else SCALLOP,9)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(11):
        a=pi*(i+.5)/11
        end=(x+rx*.95*cos(a),y-ry*.33+ry*1.26*sin(a))
        start=(x+(i-5)*rx*.035,y-ry*.78)
        d.line(cubic(start,(x+(end[0]-x)*.48,y-ry*.15),(end[0]*.93+x*.07,end[1]-8),end),SCALLOP[1] if not inside else NACRE[1],1.8)
        d.line(cubic((start[0]-1,start[1]),(x+(end[0]-x)*.48-1,y-ry*.15),(end[0]*.93+x*.07-1,end[1]-8),(end[0]-1,end[1])),SCALLOP[3] if not inside else NACRE[3],.85)
    clipped(c,d,mask)


def scallop(c,opened=False):
    if opened:
        # Two valves splayed with the hinge between them; flesh in lower valve.
        top=Canvas(c.size,super_scale=c.s)
        scallop_valve(top,76,47,44,28,True)
        # Flip the upper valve around its own center so the hinges meet.
        c.image.alpha_composite(top.image.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0,-57*c.s))
        scallop_valve(c,76,95,49,33,True)
        oval(c,74,96,21,17,MEAT,2,edge=MEAT[0])
        oval(c,73,91,19,14,FLESH,3,edge=MEAT[0],w=.8)
        smooth(c,[(91,89),(110,84),(112,96),(104,109),(94,106)],ORANGE_MEAT,1,edge=MEAT[0],w=.75)
        line(c,arc(73,91,14,10,pi+.3,1.6*pi),FLESH[3],1.5)
    else:
        scallop_valve(c,76,82,52,43)
        line(c,arc(76,68,50,55,.22,pi-.22),SCALLOP[0],.8)


def octopus(c):
    # Eight distinct tapering curling arms. Suckers follow the inside of each.
    paths=[((64,78),(43,70),(21,66),(18,47),(28,40)),((60,84),(39,84),(19,95),(18,111),(31,116)),
           ((65,88),(52,110),(39,129),(51,138),(62,125)),((73,92),(68,115),(77,135),(87,138),(96,129)),
           ((82,89),(96,112),(117,127),(129,117),(117,107)),((90,83),(114,86),(137,78),(139,63),(127,58)),
           ((89,76),(104,60),(112,42),(105,28),(95,34)),((70,74),(59,54),(44,38),(38,26),(48,19))]
    for i,p in enumerate(paths):
        pts=curve(p); left=[]; right=[]
        for k,(x,y) in enumerate(pts):
            a=pts[max(0,k-1)]; b=pts[min(len(pts)-1,k+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; norm=max(.1,hypot(dx,dy)); r=7.4*(1-k/(len(pts)-1))**.7+.7
            left.append((x-dy/norm*r,y+dx/norm*r)); right.append((x+dy/norm*r,y-dx/norm*r))
        paint(c,left+right[::-1],OCTOPUS,15+i)
        for k in range(8,len(pts)-5,5):
            x,y=pts[k]; a=left[k]; r=3.0*(1-k/len(pts))+.65
            sx=x*.62+a[0]*.38; sy=y*.62+a[1]*.38
            c.oval((sx,sy),r,r*.75,SUCKER[2],SUCKER[0],.55)
            c.oval((sx,sy),r*.44,r*.32,SUCKER[0],None)
    smooth(c,[(55,82),(49,58),(53,37),(66,23),(86,20),(101,32),(105,53),(96,79),(83,92),(67,92)],OCTOPUS,31)
    line(c,cubic((61,36),(52,51),(57,65),(62,72)),OCTOPUS[3],1.7)
    for x,y in ((61,76),(91,76)):
        oval(c,x,y,7,5.8,SUCKER,3,edge=OCTOPUS[0],w=.8)
        c.oval((x,y),3.3,2.4,'#36292d',None)
        c.disk((x-1,y-1),.9,'#fff1d8',None)


def make_prop(size,draw):
    def layers():
        c=Canvas((152,152),super_scale=3)
        draw(c)
        im=c.finish(); bounds=im.getbbox()
        if bounds is None or bounds[0]<=0 or bounds[1]<=0 or bounds[2]>=152 or bounds[3]>=152:
            raise ValueError(f'Empty or clipped produce source: {draw}: {bounds}')
        im=im.crop(bounds); w,h=size
        factor=min((w-8)/im.width,(h-9)/im.height,1.)
        if factor<1:
            im=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
            im=im.crop(im.getbbox())
        result=Image.new('RGBA',size)
        result.alpha_composite(im,((w-im.width)//2,h-4-im.height))
        return (result,)
    return PropArt(size,layers,'food')


ROSTER=(
    ('bok_choy',(112,128),bok_choy),('napa_cabbage',(112,128),napa),
    ('eggplant',(128,128),partial(long_veg,kind='eggplant')),('eggplant_slice',(96,88),partial(veg_slice,kind='eggplant')),
    ('cucumber',(136,112),partial(long_veg,kind='cucumber')),('cucumber_coin',(82,76),partial(veg_slice,kind='cucumber')),
    ('zucchini',(136,112),partial(long_veg,kind='zucchini')),('zucchini_coin',(88,80),partial(veg_slice,kind='zucchini')),
    ('daikon',(136,136),partial(long_veg,kind='daikon')),('daikon_coin',(88,80),partial(veg_slice,kind='daikon')),
    ('bamboo_shoot',(112,128),bamboo_shoot),('bamboo_shoot_slices',(112,112),bamboo_slices),('bean_sprouts',(128,112),bean_sprouts),
    ('shiitake',(112,112),shiitake),('shiitake_slice',(96,104),partial(shiitake,sliced=True)),('enoki',(112,128),enoki),
    ('edamame_pod',(128,112),edamame),('edamame_beans',(128,112),partial(edamame,beans=True)),
    ('kombu',(112,128),kombu),('wakame',(128,128),wakame),('sweet_potato',(112,104),sweet_potato),('sweet_potato_half',(112,104),partial(sweet_potato,half=True)),
    ('lobster_whole',(144,144),lobster),('lobster_cooked',(144,144),partial(lobster,cooked=True)),('lobster_tail',(88,96),partial(lobster,cooked=True,tail_only=True)),
    ('crab_whole',(144,112),crab),('crab_cooked',(144,112),partial(crab,cooked=True)),
    ('clam_closed',(112,96),clam),('clam_open',(112,128),partial(clam,opened=True)),
    ('mussel_closed',(112,120),mussel),('mussel_open',(128,128),partial(mussel,opened=True)),
    ('oyster_closed',(104,128),oyster),('oyster_open',(104,128),partial(oyster,opened=True)),
    ('scallop_shell',(112,112),scallop),('scallop_open',(112,128),partial(scallop,opened=True)),
    ('octopus_whole',(144,144),octopus),
)
ART={f'noodle_ingredient_{name}':make_prop(size,draw) for name,size,draw in ROSTER}
TARGETS=targets(ART)
