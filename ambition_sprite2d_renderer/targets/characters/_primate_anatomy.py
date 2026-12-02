"""Primate art from the Japanese macaque.

These painters retain the original macaque curves and digit anatomy.
Other species can paint them with different dimensions and materials.
The pose and the publication method belong to the target.
"""
from __future__ import annotations

import math
from typing import List, Tuple

from ...core.curves import bezier
from . import _art_cast_kit as K

Point = Tuple[float, float]

FUR = (151, 139, 123, 255)
FUR_SHADE = (96, 86, 77, 255)
FUR_LIGHT = (208, 195, 173, 255)
FACE = (202, 102, 94, 255)
FACE_SHADE = (144, 65, 64, 255)
FACE_LIGHT = (231, 151, 133, 255)
PALM = (120, 84, 74, 255)
MOUTH = (110, 34, 38, 255)
TEETH = (246, 238, 220, 255)
EYE = (70, 44, 26, 255)
DUST = (196, 176, 140, 255)

def paint_macaque_body(f, hip: Point, sh: Point, theta: float) -> None:
    """The snow monkey's pear-shaped trunk and long directional winter coat."""
    cx, cy = (hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2
    ax, ay = math.cos(theta), math.sin(theta)

    def B(points):
        return [(cx + x * ax - y * ay, cy + x * ay + y * ax) for x, y in points]

    # The winter coat hangs from the shoulder and broad haunch, not a
    # capsule around the spine. In a sitting pose the long dorsal hair
    # makes a rounded, hooded silhouette above the folded thigh.
    back = bezier((-19, 1), (-23, -7), (-15, -16), (-5, -14), 14)
    back += bezier((-5,-14),(2,-16),(11,-15),(17,-11),12)[1:]
    back += bezier((17,-11),(22,-9),(23,-4),(21,1),12)[1:]
    belly = bezier((21,1),(19,5),(15,9),(10,10),10)[1:]
    belly += [(7,12),(4,10.5),(1,12),(-3,11),(-6,13),(-9,11)]
    belly += bezier((-9,11),(-17,11),(-22,7),(-19,1),12)[1:]
    f.poly(B(back+belly),FUR)
    # Warm undercoat on the chest and belly. Broad curved shade shapes
    # follow the torso rather than straight stripes across it.
    f.poly(B(bezier((-19,1),(-12,8),(7,4),(20,1),14)+
             bezier((20,1),(15,13),(-13,16),(-19,1),14)[1:]),FUR_SHADE,body=False)
    f.poly(B(bezier((-17,-6),(-10,-15),(8,-15),(17,-10),16)+
             bezier((17,-10),(12,-10),(7,-7),(3,-8),12)[1:]+
             bezier((3,-8),(-2,-7),(-9,-8),(-15,-2),14)[1:]),FUR_LIGHT,body=False)
    f.poly(B(bezier((-15,0),(-10,-5),(1,-5),(8,-3),14)+
             bezier((8,-3),(2,-2),(-2,2),(-8,1),14)[1:]+[(-12,3)]),(178,165,145,255),body=False)
    # Body-locked tapered accents. Their narrow curved shapes describe
    # fur flow rather than disconnected scratches.
    for x,y,l in [(-13,-3,4),(-7,0,5),(2,-3,5),(11,-5,3)]:
        f.poly(B(bezier((x+l,y-.7),(x+1,y),(x-.3,y+1),(x-2,y+2),8)+
                 bezier((x-2,y+2),(x-1,y+.2),(x+1,y-.9),(x+l,y-.7),8)[1:]),FUR_SHADE,body=False)


def paint_primate_foot(f, foot, toe_angle, near):
    px, py = foot
    skin = PALM if near else FUR_SHADE
    def toes(points): return K.turn(points, px, py, toe_angle)
    sole=bezier((px-2.4,py-1.2),(px+.3,py-2.8),(px+5.3,py-2.2),(px+6.5,py-.9),10)
    sole+=bezier((px+6.5,py-.9),(px+8.2,py+1.1),(px+4.4,py+2.6),(px-1.6,py+1.8),10)[1:]
    f.poly(toes(sole),skin)
    f.poly(toes(K.ellipse_points(px+1.3,py-.9,1.9,1.0,24)),skin)
    for k in range(3):
        f.ink(toes([(px+4.1+k*.75,py-.9),(px+4.6+k*.75,py+.7)]),.55,FACE_SHADE if near else (62,53,48,255))


def paint_primate_hand(f, hand, a, grab, near):
    hx, hy = hand
    def fingers(points):
        return K.turn([(hx+x,hy+y) for x,y in points],hx,hy,a)
    skin=PALM if near else FUR_SHADE
    # The palm and the four long fingers articulate as a grasp. No
    # circular mitten at the wrist.
    curl=min(1.0,grab*1.3)
    f.poly(fingers(bezier((-2,-1.7),(0,-2.4),(2.1,-2.5),(3,-1.4),9)+[(3.3,1.5),(1.1,2.2),(-2,1.5)]),skin)
    for k in range(4):
        y=-1.55+k*1.0
        length=(3.5-.42*abs(k-1.5))*(1.0-.54*curl)
        f.limb(fingers([(2.0,y),(2.2+length,y+.2),(2.1+length-.6*curl,y+.8+1.1*curl)]),.95,skin)
        if near:
            f.ink(fingers([(3.1,y+.35),(3.4+length*.3,y+.5)]),.45,FACE_SHADE)
    f.limb(fingers([(0,-1.4),(1.4,-3.1),(2.5,-2.7+curl)]),1.25,skin)


def paint_macaque_head(f, hc, hturn, brow, mouth, eyes, *, coat_depth=1.):
    def Hd(*p: Point) -> List[Point]:
        return K.turn([(hc[0] + x, hc[1] + y) for x, y in p], hc[0], hc[1], hturn)

    # The crown, short ears and swept cheek fur surround the red face.
    # Separate upper face and hinged chin: nothing fills the opening.
    def C(points, fill, body=True):
        f.poly(Hd(*points), fill, body=body)

    def Coat(points, fill, body=True):
        if coat_depth != 1.:
            points = [(x * coat_depth, -2 + (y + 2) * coat_depth)
                      for x, y in points]
        C(points, fill, body)

    # Individual tufts on the cheeks and nape, and a domed crown. A
    # monkey's pink skin is surrounded by a pale, swept-back winter ruff.
    hood=bezier((-11,3),(-14,-3),(-14,-10),(-8,-13),12)
    hood+=bezier((-8,-13),(-4,-17),(4,-17),(9,-13),12)[1:]
    hood+=bezier((9,-13),(11,-12),(11.5,-11.4),(11,-11),6)[1:]
    hood+=bezier((11,-11),(13,-7),(11,-3),(9,0),10)[1:]
    hood += [(8,4),(5,8),(3,11),(1,9),(-2,12),(-4,9),(-7,10),(-8,7),(-11,8),(-11,5),(-13,5)]
    Coat(hood,FUR)
    Coat(bezier((-12,-3),(-11,-10),(-5,-15),(4,-14),12)+
      bezier((4,-14),(7,-13),(7,-11),(6,-10),8)[1:]+
      bezier((6,-10),(1,-10),(-3,-6),(-5,-4),10)[1:]+[(-6,-6),(-9,0),(-12,2)],FUR_LIGHT,False)
    for x,y in [(-8,-8),(-4,-11),(0,-12)]:
        Coat(bezier((x,y),(x+1.5,y-1),(x+2,y-1.2),(x+3.5,y-1.0),8)+bezier((x+3.5,y-1.0),(x+1.6,y+.8),(x+.5,y+1.7),(x-1.1,y+2.2),8)[1:],(174,158,139,255),False)
    Coat([(-12,2),(-8,0),(-6,3),(-2,1),(2,4),(6,6),(3,11),(1,8),(-2,11),(-4,8),(-7,10),(-8,6),(-11,7)],FUR_LIGHT,False)
    Coat([(-11,2),(-8,3),(-6,6),(-3,7),(-4,9),(-7,8),(-9,5)],(178,164,145,255),False)
    # The small ear is nested inside the winter coat; curved inner rim.
    C(bezier((-8,-5),(-12,-6),(-12,2),(-7,3),12)+[(-5,1),(-5,-3)],FUR_SHADE)
    C(bezier((-8,-3),(-10,-4),(-10,1),(-7,1.3),10)+[(-6,-.7),(-6.7,-2.6)],PALM,False)
    f.ink(Hd((-8.2,-2.4),(-8.7,-.5),(-7.5,.5)),.65,FACE_SHADE)
    # The forehead overhangs the orbit; the snout slopes from the nose
    # bridge, with distinct nostrils, cheekbone and upper lip.
    upper=bezier((-1,-5),(1,-10),(8,-11-1.2*brow),(10,-6),12)
    upper+=bezier((10,-6),(10,-3),(8.8,-1.7),(11.4,-.5),10)[1:]
    upper+=bezier((11.4,-.5),(14,-.1),(15.2,2.4),(13.6,4.1),10)[1:]
    upper+=bezier((13.6,4.1),(10.5,5.1),(6.3,4.5),(3.3,4.6),10)[1:]+[(.3,3),(-1.8,-.4)]
    C(upper,FACE)
    C(bezier((.2,-5),(2,-8),(7,-9),(9,-6),10)+[(8,-4.2),(5.2,-4.8),(2.2,-3.1)],FACE_LIGHT,False)
    C(bezier((-.3,-.2),(1,2.4),(4,2.8),(7,1.5),10)+bezier((7,1.5),(9,3),(5,4.5),(2,4.0),10)[1:],FACE_SHADE,False)
    C(bezier((9.8,-2.0),(9.2,-.4),(13.5,-.4),(13.4,1.5),10)+[(11.5,2.5),(9.5,1.9),(8.7,.3)],FACE_LIGHT,False)
    f.ink(Hd((10.6,.7),(12.7,1.3)),.8,MOUTH)
    f.ink(Hd((11.0,-1.2),(12.6,-.6),(13.5,.15)),.65,FACE_SHADE)
    f.dot(*Hd((13.2,1.1))[0],.45,MOUTH)
    # Solid lower jaw hinges at the cheek, with no filled pocket.
    jaw_angle=42.0*mouth
    jaw_shape=bezier((2.8,3.5),(5.7,4.5),(11.3,4.5),(13.6,4.1),10)
    jaw_shape+=bezier((13.6,4.1),(13.8,7.1),(9.4,9.5),(5.2,8.1),12)[1:]+[(2.2,6)]
    C(K.turn(jaw_shape,2.8,3.5,jaw_angle),FACE)
    C(K.turn(bezier((3.5,6.0),(7.0,8.0),(11.0,7.6),(12.5,6.1),10)+[(10.2,8.3),(6.6,8.6)],2.8,3.5,jaw_angle),FACE_SHADE,False)
    if mouth>.25:
        C([(9.0,4.2),(11.0,4.3),(10.5,6.7)],TEETH)
        C(K.turn([(10.1,4.8),(11.4,3.2),(12.2,4.5)],2.8,3.5,jaw_angle),TEETH)
    else:
        f.ink(Hd((6.5,4.6),(10.8,4.9),(13.4,4.1)),.85,MOUTH)
    # The lower eyelid and arched brow are visible even at sprite size.
    ex,ey=6.4,-3.5-.6*brow
    if eyes=='shut':
        f.ink(Hd((ex-2.3,ey),(ex,ey+.55),(ex+2.0,ey-.2)),1.0,MOUTH)
    else:
        r={'open':1.6,'wide':2.1,'narrow':.85}[eyes]
        C(bezier((ex-3.0,ey),(ex-1.4,ey-r-1),(ex+1.9,ey-r-.7),(ex+2.9,ey),10)+bezier((ex+2.9,ey),(ex+1.7,ey+r),(ex-1.3,ey+r),(ex-3,ey),10)[1:],MOUTH,False)
        f.ellipse(*Hd((ex+.45,ey))[0],1.67,r*.81,(139,96,58,255),body=False)
        f.dot(*Hd((ex+.9,ey))[0],.93,EYE)
        f.dot(*Hd((ex+.45,ey-.53))[0],.45,TEETH)
        f.ink(Hd((ex-3.0,ey-r-.1),(ex-.7,ey-r-.8),(ex+2.6,ey-r+.3)),.9,MOUTH)
        f.ink(Hd((ex-2.4,ey+r+.55),(ex+.3,ey+r+.75),(ex+2.2,ey+r+.2)),.55,FACE_SHADE)



def paint_primate_yaw_head(c, p, view, eye, brow, mouth):
    """Paint the projected skull, orbital sockets and muzzle.

    The face follows the original macaque's forehead, cheek fur and
    protruding snout. The near side of a quarter view is wider than the
    far side. The howler has a smaller facial field and a deeper throat.
    """
    from ...core.curves import catmull_rom_path
    from PIL import ImageColor
    def tint(a,b,t):
        aa=ImageColor.getcolor(a,'RGBA') if isinstance(a,str) else a
        bb=ImageColor.getcolor(b,'RGBA') if isinstance(b,str) else b
        return tuple(round(x*(1-t)+y*t) for x,y in zip(aa,bb))
    ink = '#40342d'
    quarter = view == 'quarter'
    howler = p.skull == 'howler'
    snow = p.winter_ruff
    nx = 11 if quarter else 0
    hw = 27 if snow else 24 if howler else 21
    def shape(pts, col, edge=None, w=1.3):
        c.poly(catmull_rom_path(pts, steps=10), col, edge, w)
    def stroke(pts, col, w=1.1):
        c.line(catmull_rom_path(pts, closed=False, steps=8), col, w)
    # Ears are embedded in the fur, behind the face rather than buttons
    # floating in front of the temples. The far one recedes behind the brow.
    for sign in (-1, 1):
        ex = sign*(hw-2)+(2 if quarter else 0)
        ey = -6 if sign==-1 or not quarter else -9
        r = 5.7 if snow or howler else 6.7
        if quarter and sign==1:
            ex -= 5
            r *= .57
        c.oval((ex,ey),r,r*1.22,p.dark,ink,1.2)
        c.oval((ex,ey+.5),r*.57,r*.73,p.palm,None)
    # Swept crown, prominent cheeks, softly pointed winter ruff.
    bottom=31 if snow else 34 if howler else 23
    outline=[(-hw,0),(-hw,-12),(-hw*.62,-25),(-3,-29),
             (hw*.55,-26),(hw*.89,-18),(hw-1,-7),(hw+1,4),
             (hw*.74,15),(hw*.45,bottom-5),(0,bottom),
             (-hw*.48,bottom-4),(-hw*.81,17),(-hw-1,9)]
    if quarter:
        outline=[(x*(1.05 if x<0 else .90)+2,y) for x,y in outline]
    shape(outline,p.fur,ink,1.7)
    shape([(-hw+3,-9),(-hw*.65,-22),(-4,-26),(hw*.48,-23),
           (hw*.62,-19),(5,-18),(-8,-16),(-hw*.52,-10),(-hw+3,1)],p.light)
    if snow:
        shape([(-hw+3,-2),(-hw*.6,-6),(-hw*.38,4),(-hw*.15,10),
               (nx-6,18),(nx+2,23),(nx-7,27),(-11,24),(-16,27),
               (-19,20),(-24,18),(-hw+2,9)],p.light)
        shape([(hw*.44,-7),(hw*.70,-8),(hw-1,1),(hw*.82,12),(hw*.55,20),
               (hw*.32,25),(hw*.09,24),(hw*.38,12)],p.light)
        for x,y in [(-17,-19),(-10,-22),(-3,-23),(-20,5),(-15,13),(18,8)]:
            shape([(x-3,y+3),(x+3,y-4),(x+6,y-5),(x+1,y),(x-1,y+4)],p.fur)
    elif howler:
        shape([(-hw+3,4),(-17,0),(-6,10),(nx+11,11),(hw-4,17),
               (hw*.40,27),(1,33),(-10,30),(-18,22)],p.dark)
        shape([(-16,12),(-9,13),(-4,23),(-7,27),(-13,22)],p.light)
    else:
        shape([(-hw+3,3),(-15,-2),(-9,9),(-4,17),(-11,21),(-17,14)],p.dark)
        shape([(-hw+4,-2),(-14,-5),(-9,5),(-10,12),(-15,8)],p.light)
    if quarter:
        # The camera-side ear sits in the swept cheek fur, as on the side skull.
        ex=-hw*.77
        c.oval((ex,-5),5.5 if snow or howler else 6.1,7.2,p.dark,ink,1.05)
        c.oval((ex,-5),2.9,4.4,p.palm,None)
        stroke([(ex-1.2,-8),(ex-2.2,-5),(ex-.3,-3)],p.face_dark,.9)
    # Broad orbital lobes and narrowing nose bridge, as in side view.
    # The lower facial field is separate from the more projecting muzzle.
    left = 16.0 if snow or not howler else 14.0
    right = left*(.64 if quarter else 1.)
    shape([(nx-left,-7),(nx-left+2,-15),(nx-7,-19),(nx,-16),
           (nx+6,-19),(nx+right-1,-15),(nx+right,-7),
           (nx+right-4,1),(nx+right-1,8),(nx+right-5,15),
           (nx,18),(nx-left+3,14),(nx-left-1,6),(nx-left+2,-1)],p.face,ink,1.25)
    # Cheekbone and muzzle: flat shaded surfaces, not a smiling circle.
    cheek=tint(p.face,p.face_dark,.50 if howler else .44)
    shape([(nx-left+2,-2),(nx-6,1),(nx-5,6),(nx-9,12),
           (nx-left+3,12),(nx-left-1,5)],cheek)
    if not quarter:
        shape([(nx+left-2,-2),(nx+6,1),(nx+5,6),(nx+10,10),
               (nx+left-2,9),(nx+left+1,5)],cheek)
    for sign in (-1,1):
        far=quarter and sign==1
        ex=nx+sign*(9.5 if not far else 6.5)
        ey=-8.5-(1.4 if far else 0)-brow*.9
        rx=4.8*(.62 if far else 1.)
        ry=1.5 if eye=='narrow' else 2.7 if eye=='wide' else 2.0
        shape([(ex-rx-1,ey-2),(ex-2,ey-5),(ex+2,ey-5),(ex+rx,ey-2),
               (ex+rx-1,ey-1),(ex,ey-2),(ex-rx,ey)],tint(p.face,p.face_light,.75))
        if eye=='shut':
            stroke([(ex-rx,ey),(ex,ey+1),(ex+rx,ey)],p.face_dark,1.5)
        else:
            shape([(ex-rx,ey),(ex-rx*.52,ey-ry),(ex+rx*.56,ey-ry),
                   (ex+rx,ey),(ex+rx*.55,ey+ry),(ex-rx*.55,ey+ry)],p.face_dark)
            ix=ex+(.9 if quarter else .15)
            c.oval((ix,ey),1.9 if not far else 1.45,ry*.83,'#92653e',None)
            c.disk((ix+.32,ey),1.2 if not far else .95,'#302322',None)
            c.disk((ix-.38,ey-.55),.52,'#f2ddc0',None)
            stroke([(ex-rx,ey-.5),(ex-1,ey-ry-.7),(ex+rx,ey-.3)],p.face_dark,1.2)
            stroke([(ex-rx*.8,ey+ry+1),(ex,ey+ry+1.6),(ex+rx*.7,ey+ry+.6)],p.face_dark,.8)
    # Nose bridge and snout project farther toward the right in quarter view.
    tip=nx+(7 if quarter else 0)
    nosew=6.2 if howler else 5.4
    shape([(nx-3,-7),(nx+2,-8),(tip+nosew*.68,-1),(tip+nosew,3),
           (tip+4,6),(tip-4,6),(tip-nosew,3),(nx-4,-2)],tint(p.face,p.face_light,.72))
    for sign in (-1,1):
        c.oval((tip+sign*(2.9 if not quarter else 2.3),3.8),1.55 if sign==-1 or not quarter else 1.05,1.05,p.face_dark,None)
    ml=12 if howler else 11.2
    mr=ml*(.66 if quarter else 1.)
    shape([(tip-ml,7),(tip-7,5),(tip,6),(tip+mr-2,5),(tip+mr,8),
           (tip+mr-2,13),(tip,15),(tip-ml+3,13)],p.face,p.face_dark,1.05)
    shape([(tip-ml+3,11),(tip-3,12),(tip+mr-2,11),(tip+mr-4,15),
           (tip-2,17),(tip-ml+4,15)],tint(p.face,p.face_light,.62))
    if mouth>.2:
        shape([(tip-ml+2,10),(tip,11),(tip+mr-2,10),(tip+mr-3,15+5*mouth),
               (tip,18+5*mouth),(tip-ml+3,15+5*mouth)],'#522c2a',p.face_dark,1.1)
    else:
        stroke([(tip-ml+2,10),(tip-4,11),(tip+3,11),(tip+mr-1,10)],p.face_dark,1.35)
