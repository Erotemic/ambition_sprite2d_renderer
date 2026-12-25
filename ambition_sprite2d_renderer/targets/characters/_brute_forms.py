"""Additional authored head and garment forms for the brute family.

The form selectors describe artwork, not species.  The caller supplies the
same local painter, skin/material palette, expression and anatomical facing
used by the original head.  Joint placement and publication stay in BruteArt.
"""
from __future__ import annotations

import math


INK = '#36262b'
IVORY = '#f8e6bc'


def paint_craggy_head(art, painter, view, expression, opposite):
    """Deep-set eyes, a substantial brow and a continuous sculpted jaw.

    Both forms have explicit front, quarter and profile envelopes.  Eye
    layout, ears, nose, horn slots, tusks and hair remain independent.
    """
    shape, poly, line, oval = painter
    f = art.spec.face
    giant = f.skull == 'giant'
    # Eye and mouth landmarks belong to the head envelope; no transformed
    # frontal decal is placed on top of a profile.
    if view == 'front':
        ears = [(-33, 2, -1), (33, 2, 1)]
        horns = [(-23, -30, -1), (23, -30, 1)]
        mx, my, mw = 0., 24., 24.
        nx, ny = 0., 8.
        if giant:
            start = (-31, -24)
            segs = [((-27,-42),(-14,-46),(0,-46)),((20,-46),(32,-38),(34,-23)),
                    ((41,-14),(38,4),(34,12)),((38,31),(26,41),(12,43)),
                    ((-8,47),(-29,40),(-34,26)),((-41,12),(-39,-8),(-31,-24))]
        else:
            start = (-30,-27)
            segs = [((-20,-41),(12,-44),(27,-30)),((39,-24),(31,-11),(29,-4)),
                    ((27,7),(40,18),(36,31)),((33,45),(18,51),(0,49)),
                    ((-22,54),(-37,44),(-39,29)),((-43,15),(-28,6),(-31,-2)),
                    ((-38,-10),(-38,-20),(-30,-27))]
            mx,my,mw=0.,31.,27.
            nx,ny=0.,9.
        paired = [(-15,-10,10.,-1),(15,-10,10.,1)]
        central = (0.,-13.,23.)
    elif view == 'quarter':
        ears = [(-34,1,-1),(26,-3,1)]
        horns = [(-23,-31,-1),(17,-34,1)]
        mx,my,mw=12.,25.,23.
        nx,ny=15.,8.
        if giant:
            start=(-34,-26)
            segs=[((-28,-44),(-9,-48),(8,-44)),((25,-44),(32,-34),(32,-22)),
                  ((40,-14),(34,-5),(35,3)),((45,12),(41,31),(28,39)),
                  ((15,48),(-13,45),(-25,35)),((-40,24),(-44,-9),(-34,-26))]
        else:
            start=(-35,-26)
            segs=[((-23,-45),(6,-47),(23,-31)),((35,-26),(29,-13),(29,-4)),
                  ((27,7),(43,15),(44,30)),((40,47),(22,52),(7,49)),
                  ((-14,50),(-31,40),(-35,26)),((-43,11),(-43,-12),(-35,-26))]
            mx,my,mw=15.,32.,25.
            nx,ny=18.,8.
        paired=[(-7,-10,11.,-1),(23,-12,5.4,1)]
        central=(9.,-13.,20.)
    else:
        ears=[(-25,1,-1)]
        horns=[(9,-35,-1),(-12,-29,-1)]
        mx,my,mw=20.,26.,20.
        nx,ny=30.,7.
        if giant:
            start=(-33,-22)
            segs=[((-35,-41),(-12,-49),(5,-44)),((23,-43),(32,-33),(32,-23)),
                  ((41,-19),(40,-10),(33,-4)),((31,1),(41,8),(43,14)),
                  ((49,28),(35,43),(17,45)),((-2,48),(-26,38),(-31,24)),
                  ((-41,10),(-40,-7),(-33,-22))]
        else:
            start=(-35,-25)
            segs=[((-28,-46),(-7,-47),(10,-40)),((29,-36),(34,-29),(31,-17)),
                  ((40,-11),(28,-3),(28,7)),((35,18),(48,24),(46,36)),
                  ((41,48),(24,54),(8,49)),((-13,48),(-29,36),(-34,23)),
                  ((-44,7),(-39,-8),(-35,-25))]
            mx,my,mw=24.,34.,23.
            nx,ny=28.,7.
        paired=[(20,-10,10.,-1)]
        central=(24.,-13.,13.)
    if not giant:
        ears=[(x,y-8,d) for x,y,d in ears]
    # Long hair is behind the head and neck, not a helmet-like outline.
    if f.hair_style in ('shaggy','wild'):
        shape((-33,-26),((-43,-40),(-20,-53),(1,-49)),
              ((19,-55),(40,-40),(38,-20)),((43,-3),(38,9),(33,18)),
              ((39,31),(33,43),(24,50)),((22,41),(16,53),(12,55)),
              ((7,44),(-4,57),(-14,56)),((-18,45),(-27,58),(-38,56)),
              ((-33,45),(-47,43),(-48,29)),((-42,9),(-49,-5),(-43,-15)),
              ((-42,-21),(-37,-26),(-33,-26)),fill=art.HAIR,w=2.2)
        for x,y in ((-39,-5),(-39,15),(-27,35),(25,18)):
            line([(x,y),(x-3,y+10),(x+1,y+20)],art.HAIR_L,1.8)
    for x,y,d in ears:
        if f.ear_form=='round':
            oval(x+d*3,y,9*f.ear_length,11,art.SKIN,INK,1.8,angle=d*15)
            oval(x+d*5,y+1,4.6*f.ear_length,6.5,art.SHADE,None)
        else:
            k=f.ear_length
            shape((x,y-9),((x+d*9*k,y-9),(x+d*17*k,y-8),(x+d*20*k,y-13)),
                  ((x+d*19*k,y+2),(x+d*10*k,y+12),(x,y+13)),
                  ((x-d*7,y+10),(x-d*7,y-3),(x,y-9)),fill=art.SKIN,w=1.7)
            shape((x,y-4),((x+d*7*k,y-4),(x+d*12*k,y-4),(x+d*14*k,y-8)),
                  ((x+d*9*k,y+5),(x+d*3*k,y+8),(x,y-4)),fill=art.SHADE,edge=None)
    layout=art.horn_layout(view,opposite)
    back=1 if view=='quarter' and f.left_horn!=f.right_horn else 0
    def draw_horn(index):
        x,y,d=horns[index]
        h=getattr(f,layout[index]+'_horn')
        if h is not None:
            art.horn(shape,poly,line,x,y+{'brow':0.,'crown':-7.,'temple':9.}[h.placement],d,h)
    draw_horn(back)
    shape(start,*segs,fill=art.SKIN,w=2.3)
    # Large planes of light follow the skull instead of an isolated cheek
    # sticker.  The shadow under the zygoma merges into the jaw.
    shape((-29,-24),((-23,-37),(-7,-40),(7,-38)),((15,-36),(21,-33),(23,-27)),
          ((6,-28),(-8,-24),(-14,-17)),((-21,-14),(-26,-17),(-29,-24)),fill=art.LIGHT,edge=None)
    if view=='front':
        shape((-33,9),((-28,17),(-23,26),(-15,30)),((-6,35),(11,35),(22,29)),
              ((27,26),(33,21),(36,17)),((35,34),(22,40),(8,42)),
              ((-11,45),(-29,39),(-33,9)),fill=art.SHADE,edge=None)
    else:
        shape((-32,5),((-27,15),(-19,27),(-5,30)),((7,35),(19,35),(28,32)),
              ((27,41),(13,45),(1,43)),((-17,43),(-33,25),(-32,5)),fill=art.SHADE,edge=None)
    if f.hair_style in ('cropped','shaggy','wild','mohawk'):
        if f.hair_style=='mohawk':
            poly([(-18,-35),(-23,-47),(-11,-43),(-4,-57),(4,-44),(17,-49),(20,-34)],art.HAIR,INK,1.5)
        elif f.hair_style=='cropped':
            # The original giant and bridge troll use coarse irregular locks.
            poly([(-34,-26),(-36,-37),(-25,-44),(-19,-43),(-12,-53),(-4,-46),
                  (3,-49),(10,-44),(19,-48),(30,-39),(36,-23),(27,-27),
                  (21,-34),(8,-36),(-5,-37),(-18,-32),(-26,-21)],art.HAIR,INK,1.65)
            line([(-26,-38),(-15,-44),(-8,-41)],art.HAIR_L,1.6)
            line([(3,-43),(15,-42),(25,-35)],art.HAIR_L,1.5)
        else:
            shape((-35,-26),((-30,-48),(-9,-53),(5,-47)),((22,-51),(35,-40),(33,-25)),
                  ((24,-27),(20,-33),(15,-36)),((15,-26),(6,-25),(3,-22)),
                  ((2,-31),(-4,-35),(-12,-36)),((-12,-27),(-23,-19),(-27,-12)),
                  ((-30,-18),(-31,-24),(-35,-26)),fill=art.HAIR,w=1.7)
            line([(-25,-37),(-15,-43),(-8,-41)],art.HAIR_L,2.)
            line([(3,-43),(14,-40),(22,-35)],art.HAIR_L,1.7)
    draw_horn(1-back)
    if f.center_horn is not None:
        art.horn(shape,poly,line,{'front':0.,'quarter':7.,'side':20.}[view],
                 -30+{'brow':0.,'crown':-7.,'temple':9.}[f.center_horn.placement],
                 -1 if view=='side' else 1,f.center_horn)
    # A deep orbital rim, then the eye itself.  A smaller visible eye in
    # profile is a deliberate authored projection, not a mirrored second eye.
    eyes=[(*central,0)] if f.eyes==1 else paired
    for x,y,r,d in eyes:
        r*=f.eye_scale
        h=(14 if f.eyes==1 else 5.8)*f.eye_scale
        shape((x-r-4,y+1),((x-r-5,y-h-6),(x-r*.45,y-h-8),(x,y-h-8)),
              ((x+r*.55,y-h-8),(x+r+5,y-h-4),(x+r+4,y+1)),
              ((x+r*.7,y+h+5),(x-r*.6,y+h+5),(x-r-4,y+1)),fill=art.SHADE,edge=None)
        if expression=='closed':
            line([(x-r,y),(x,y+2),(x+r,y-1)],INK,2.6)
        else:
            shape((x-r,y),((x-r*.65,y-h),(x+r*.5,y-h),(x+r,y-1)),
                  ((x+r*.57,y+h),(x-r*.62,y+h),(x-r,y)),fill=IVORY,w=1.5)
            iris='#9b8853' if giant else '#b5a064'
            ir=(6.4 if f.eyes==1 else 3.4)*f.eye_scale
            ix=x+(1.8 if view!='front' else 0.)
            oval(ix,y,ir*(.74 if view=='side' else 1),h*.72,iris,INK,.75)
            oval(ix+.7,y+.1,ir*.40,h*.53,'#302329',None)
            oval(ix-1.5,y-2,1.15,1.2,'#fff7de',None)
        # The forehead folds over the eyes.  The top and lower lip are
        # separate curves; no detached eyebrow floating above a huge skull.
        b=y-h-1+(3 if expression=='angry' else 0)
        shape((x-r-6,b+5),((x-r*.6,b-9),(x+r*.42,b-10),(x+r+4,b+3)),
              ((x+r*.56,b-1),(x-r*.40,b+1),(x-r-6,b+5)),fill=art.HAIR if f.brow_style=='hair' else art.SKIN,w=1.35)
        line([(x-r*.73,b-1),(x,b-4),(x+r*.68,b-2)],art.HAIR_L if f.brow_style=='hair' else art.LIGHT,1.8)
        if f.surface=='weathered':
            line([(x-r*.5,b-11),(x,b-13),(x+r*.4,b-11)],art.SHADE,1.2)
    # Nose options remain usable independently of the eye layout.
    def N(u,v):return nx+u*f.nose_length,ny+v
    if f.nose_form=='hooked' and view!='front':
        reach=25 if view=='quarter' else 29
        shape(N(-7,-13),(N(-1,-16),N(3,-9),N(7,-6)),
              (N(12,-2),N(reach,-4),N(reach,5)),
              (N(reach+2,15),N(reach-8,19),N(reach-12,13)),
              (N(reach-15,9),N(2,15),N(-5,10)),
              (N(-13,4),N(-8,-4),N(-7,-13)),fill=art.SKIN,w=1.65)
        line([N(-4,-10),N(2,-6),N(reach-6,2),N(reach-4,7)],art.LIGHT,2.)
        oval(*N(6,9),3.3,1.9,art.SHADE,None)
    elif f.nose_form=='hooked':
        shape(N(-6,-10),(N(-3,-14),N(4,-14),N(7,-10)),
              (N(9,-2),N(13,8),N(9,14)),(N(5,21),N(-6,21),N(-10,13)),
              (N(-15,5),N(-7,-3),N(-6,-10)),fill=art.SKIN,w=1.6)
        line([N(-4,-7),N(-3,1),N(0,12)],art.LIGHT,2.)
        oval(*N(-7,12),2.7,1.8,art.SHADE,None);oval(*N(7,12),2.7,1.8,art.SHADE,None)
    else:
        # Broad, squashed giant's nose, or a rounder bulb on other heads.
        k=1. if f.nose_form=='flat' else 1.35
        shape(N(-8,-7),(N(-4,-11*k),N(5,-11*k),N(9,-6)),
              (N(17,-3),N(16,6),N(10,8)),(N(2,11),N(-10,10),N(-13,5)),
              (N(-16,-1),N(-11,-4),N(-8,-7)),fill=art.SKIN,w=1.45)
        line([N(-7,-4),N(1,-6*k),N(9,-3)],art.LIGHT,2.1)
        oval(*N(7,5),3.2,1.9,art.SHADE,None)
        if view!='side':oval(*N(-7,5),3.2,1.9,art.SHADE,None)
    # The mouth is inset in a weighty chin; tusk roots sit on the lower lip.
    gap=9 if expression=='talk' else 5 if expression=='angry' else 2.0
    shape((mx-mw*.72,my+1),((mx-7,my-4),(mx+6,my-4),(mx+mw*.72,my)),
          ((mx+mw*.59,my+gap),(mx-mw*.48,my+gap),(mx-mw*.72,my+1)),fill='#4a2d30',w=1.3)
    if gap>4:
        shape((mx-mw*.5,my),( (mx-3,my-1),(mx+4,my-1),(mx+mw*.5,my)),
              ((mx+5,my+3),(mx-5,my+3),(mx-mw*.5,my)),fill=IVORY,edge=None)
    line([(mx-mw*.50,my+gap+3),(mx,my+gap+5),(mx+mw*.45,my+gap+3)],art.LIGHT,1.7)
    near='left' if opposite else 'right'
    slots=[(-1,near,mx-mw*.52,1.)] if view=='side' else [
        (-1,'right' if view=='front' else near,mx-mw*.54,1.),
        (1,'left' if view=='front' else ('right' if opposite else 'left'),mx+mw*.54,.72 if view=='quarter' else 1.)]
    for d,side,x,k in slots:
        length=getattr(f,side+'_tusk')
        if not length:continue
        y=my+gap+1
        def T(u,v):return x+d*u*k,y+v*k*length
        shape(T(-5,2),(T(-6,-2),T(-3,-6),T(0,-10)),
              (T(3,-14),T(5,-18),T(5,-21)),(T(12,-13),T(10,-3),T(6,2)),
              (T(2,5),T(-2,5),T(-5,2)),fill=art.TUSK,w=1.25)
        line([T(2,-2),T(5,-8),T(6,-14)],art.HORN_D,1.2)
    if f.beard and giant:
        shape((mx-mw*.96,my+4),((mx-mw*.70,my+11),(mx-8,my+10),(mx,my+12)),
              ((mx+9,my+10),(mx+mw*.70,my+11),(mx+mw*.96,my+3)),
              ((mx+mw*.84,my+18),(mx+10,my+25),(mx+1,my+27)),
              ((mx-12,my+26),(mx-mw*.85,my+17),(mx-mw*.96,my+4)),fill=art.HAIR,w=1.45)
        line([(mx-10,my+14),(mx-6,my+20),(mx-2,my+23)],art.HAIR_L,1.4)
        line([(mx+11,my+13),(mx+7,my+19),(mx+3,my+23)],art.HAIR_L,1.2)
    elif f.beard:
        shape((mx-17,my+11),((mx-8,my+17),(mx+7,my+17),(mx+17,my+11)),
              ((mx+17,my+20),(mx+7,my+25),(mx+1,my+28)),
              ((mx-5,my+24),(mx-18,my+19),(mx-17,my+11)),fill=art.HAIR,w=1.2)
    if f.surface=='weathered':
        for x,y,r in ((-24,9,2.6),(-19,15,1.5),(-29,5,1.8)):
            oval(x,y,r,r*.62,art.SHADE,None)
            line([(x-r*.5,y-.6),(x+.3,y-1)],art.LIGHT,.9)
        if view=='front':
            for x,y in ((23,10),(19,14),(28,6)):
                oval(x,y,1.9,1.3,art.SHADE,None)
    if art.spec.outfit.earrings:
        for x,y,d in ears:
            oval(x+d*7,y+9,4.8,5.7,'#c4a46d',INK,1.3)
            oval(x+d*7,y+9,2.4,3.2,art.SHADE,None)


def fur_edge(x0,x1,y,depth=8.,count=11):
    """A few broad irregular fur locks rather than a sawtooth hem."""
    points=[]
    for i in range(count+1):
        t=i/count
        x=x0+(x1-x0)*t
        cy=y-9*math.sin(math.pi*t)
        points.append((x,cy))
        if i<count:
            step=(x1-x0)/count
            tip=depth*(.68+.32*(i%3)/2)
            points.extend([(x+step*.32,cy+tip*.52),(x+step*.54,cy+tip),
                           (x+step*.82,cy+tip*.37)])
    return points


def paint_mantle(art,painter,w,view):
    """Fur covers the back and shoulders and opens onto the chest."""
    shape,poly,line,oval=painter
    m=art.spec.mantle
    # Two separate shoulder panels open onto the chest, like the
    # standalone cyclops's sheepskin mantle. The arm cap follows the deltoid.
    panels=(-1,1) if view=='front' else (-1,)
    for side in panels:
        def P(x,y): return (side*x,y)
        pts=[(w+3,-73),(w+5,-85),(w-8,-96),(w-22,-98),(15,-91),
             (12,-81),(21,-72),(23,-62),(32,-66),(w-11,-55),(w-5,-62)]
        poly([P(x,y) for x,y in pts],m.base,INK,1.8)
        poly([P(x,y) for x,y in [(w,-83),(w-8,-92),(w-20,-94),(20,-88),
             (19,-80),(w-15,-76),(w-5,-74)]],m.light,None)
        poly([P(x,y) for x,y in [(w-8,-68),(w-16,-75),(24,-69),(23,-62),(32,-66),(w-11,-55)]],m.dark,None)
        line([P(w-7,-88),P(w-17,-87),P(w-22,-82)],m.light,1.1)


def paint_fur_cap(art,painter):
    """The mantle overlaps the deltoid and follows its anatomical pivot."""
    shape,poly,line,oval=painter
    m=art.spec.mantle
    shape((-18,4),((-21,-10),(-10,-18),(4,-18)),((17,-17),(23,-8),(20,4)),
          ((21,10),(17,16),(13,16)),((11,11),(8,15),(5,20)),
          ((2,14),(-1,13),(-6,19)),((-8,12),(-12,12),(-17,15)),
          ((-17,11),(-20,8),(-18,4)),fill=m.base,w=1.7)
    shape((-15,-1),((-13,-13),(-4,-15),(5,-14)),((12,-13),(17,-8),(16,-2)),
          ((8,-7),(-7,-6),(-15,-1)),fill=m.light,edge=None)
    for x,y in ((-11,2),(-4,-1),(4,1),(12,2)):
        line([(x-2,y),(x,y+4),(x+2,y+7)],m.dark,1.3)


def paint_patchwork(art,painter,l,r,f,view):
    """A sewn hide kilt with large panels and an irregular hem."""
    shape,poly,line,oval=painter
    w=r-l
    top=[(l,6),(l+w*.3,9),(l+w*.7,9),(r,6)]
    bottom=[(l-3,38),(l+w*.21,44),(l+w*.37,41),(l+w*.54,47),
            (l+w*.72,42),(l+w*.86,46),(r+4,39)]
    poly(top+bottom[::-1],art.TIGER,INK,1.8)
    poly([(l,17),(l+w*.2,20),(l+w*.17,42),(l-3,38)],art.TIGER_D,None)
    poly([(l+w*.55,9),(l+w*.78,9),(l+w*.76,43),(l+w*.54,47)],art.spec.cloth.dark,INK,1.1)
    poly([(l+w*.18,16),(l+w*.41,13),(l+w*.43,29),(l+w*.20,32)],art.CLOTH,INK,1.0)
    for t in (.18,.43,.55,.76):
        x=l+w*t
        for y in (18,25,32,38):
            line([(x-2.6,y+1.2),(x+2.6,y-1.2)],art.TIGER_L,1.25)
    line([(l+w*.32,11),(l+w*.35,22),(l+w*.32,34)],art.TIGER_L,1.55)


def paint_stone_club(painter, *, handle_radius=5.):
    """A rough stone hammer lashed to a wood haft; same grip as the clubs."""
    shape,poly,line,oval=painter
    r=handle_radius
    shape((-24,-r),((-29,-r*.8),(-29,r*.8),(-24,r)),((8,r),(37,6),(72,7)),
          ((76,3),(76,-4),(72,-7)),((38,-6),(8,-r),(-24,-r)),fill='#80563d',w=2.)
    line([(-21,-2),(16,-2),(38,-3),(67,-4)],'#b98c5d',1.8)
    for x in (-21,-15,-9,-3,3,9):line([(x,-r+.6),(x+3,r-.6)],'#b7a487',1.7)
    # A single faceted stone head with a wrapped lashing around the neck.
    poly([(48,-9),(54,-20),(76,-25),(103,-19),(115,-5),(111,17),(92,27),(64,20),(52,11)],'#777772',INK,2.2)
    poly([(54,-20),(76,-25),(103,-19),(93,-6),(70,-9),(48,-9)],'#a5a49a',None)
    poly([(93,-6),(103,-19),(115,-5),(111,17),(92,27),(88,11)],'#545653',None)
    poly([(64,20),(92,27),(88,11),(69,6),(52,11)],'#646762',None)
    line([(70,-9),(65,2),(69,6),(88,11)],'#555955',1.45)
    line([(96,-12),(90,-7),(93,-1)],'#ded8c1',1.15)
    for x in (53,58,63):
        line([(x,-14),(x+8,16)],'#4f3a2c',5.3)
        line([(x,-14),(x+8,16)],'#bba071',3.4)
    line([(51,-11),(68,13)],'#ddc28a',1.2)


def paint_bare_foot(art,painter,view,far):
    """Heavy or long-toed feet share the ankle pivot and ground datum."""
    shape,poly,line,oval=painter
    clawed=art.spec.body.foot_form=='clawed'
    base=art.FAR if far else art.SKIN
    light=art.FAR_L if far else art.LIGHT
    shade=art.spec.skin.far_shade if far else art.SHADE
    nail=art.spec.skin.nail
    if view=='front':
        shape((-13,-9),((-15,-4),(-20,0),(-18,6)),((-18,10),(-13,12),(-10,11)),
              ((-5,13),(0,12),(3,11)),((7,13),(11,12),(13,10)),((18,12),(21,7),(18,3)),
              ((16,-2),(15,-7),(10,-9)),((1,-13),(-6,-12),(-13,-9)),fill=base,w=1.75)
        for x,y in ((-12,6),(-5,8),(2,8),(10,6)):
            line([(x-2,y-2),(x-1,y+2)],shade,1.1)
            oval(x+1,y,2.7,1.9,nail,None)
        line([(-11,-6),(-4,-8),(7,-6)],light,1.6)
    else:
        toe=(29 if view=='side' else 24)+(5 if clawed else 0)
        shape((-13,-8),((-16,-4),(-18,1),(-16,7)),((-14,11),(-3,12),(7,11)),
              ((15,12),(toe-5,12),(toe,9)),((toe+5,8),(toe+5,3),(toe+2,1)),
              ((toe-5,-3),(17,-3),(10,-6)),((5,-12),(-6,-13),(-13,-8)),fill=base,w=1.75)
        shape((-12,4),((-2,6),(14,8),(toe+1,6)),((toe+1,11),(11,12),(3,11)),
              ((-6,12),(-15,10),(-12,4)),fill=shade,edge=None)
        for x,y in ((toe-10,2),(toe-4,3)):
            line([(x-2,y-3),(x+1,y+2)],shade,1.1)
            oval(x+3,y-1.2,3.2,1.6,nail,None)
        if clawed:
            poly([(toe-2,1),(toe+2,0),(toe+5,3),(toe+1,4)],nail,INK,.6)
        line([(-10,-5),(1,-7),(14,-2)],light,1.7)


def paint_muscle_segment(art,c,name,a,b,ra,rb,color,light,far,kind,bulk):
    """Anatomical contour family derived from the standalone troll's muscle art.

    The radii belong to shared IK endpoints; the envelope is authored in a
    fixed local bone frame, with open ends at the overlapping joints. The
    four profiles distinguish deltoid/biceps, forearm, thigh and calf rather
    than reusing the same tapered tube on every segment.
    """
    from ...core.curves import catmull_rom_path
    from ...authoring.rig import direction_degrees

    L={'upper_arm':art.ARMS[0], 'forearm':art.ARMS[1],
       'thigh':art.LEGS[0], 'calf':art.LEGS[1]}[kind]
    # The shared bone bulk is a Bezier control-point multiplier, not an
    # actual cross-section multiplier. Preserve the intended joint width.
    wide=ra*(.94+.24*(bulk-1.))
    profiles={
        'upper_arm': ((.69,-.20),(1.,.02),(1.03,.22),(.91,.46),(.79,.72),(.76,.94)),
        'forearm': ((.76,-.13),(.91,.04),(1.05,.28),(.95,.51),(.76,.73),(.62,.94)),
        'thigh': ((.73,-.12),(1.,.13),(1.04,.32),(.92,.56),(.75,.79),(.69,.94)),
        'calf': ((.76,-.13),(.93,.07),(1.04,.31),(.88,.53),(.67,.78),(.57,.94)),
    }
    contour=profiles[kind]
    lower=kind in ('forearm','calf')
    # The last two points land on the same endpoint radius as the other
    # segment, including when the body has independently sized muscles.
    left=[(-wide*x,L*y) for x,y in contour[:-1]]+[(-rb*.95,L*.94),(-rb*.80,L+rb*(.38 if lower else .28))]
    right=[(wide*x*(.88 if kind in ('upper_arm','thigh') else .94),L*y) for x,y in contour[:-1]]+[(rb*.95,L*.94),(rb*.80,L+rb*(.38 if lower else .28))]
    shade=art.spec.skin.far_shade if far else art.SHADE
    with c.part(name,at=a,degrees=direction_degrees(a,b)-90,
                scale_y=math.dist(a,b)/L,key=('muscle',kind,ra,rb,bulk,color,light,far)):
        def patch(points,fill):
            c.poly(catmull_rom_path(points,steps=8),fill,None)
        if lower:
            # The upper segment covers this end. Its outer side shows as the
            # elbow or the kneecap.
            c.disk((0,0),ra*.96+2.,INK,None);c.disk((0,0),ra*.96,color,None)
        c.poly(catmull_rom_path(left+right[::-1],steps=8),color,None)
        # Soft inner muscle planes, tapering into the distal joint.
        patch([(-ra*.45,-.10*L),(-wide*.76,.12*L),(-wide*.73,.30*L),
               (-wide*.52,.52*L),(-rb*.40,.78*L),(-rb*.12,.68*L),
               (-wide*.18,.30*L),(-wide*.17,.06*L)],light)
        patch([(wide*.54,.04*L),(wide*.74,.25*L),(wide*.63,.53*L),
               (rb*.78,.80*L),(rb*.64,1.02*L),(rb*.28,.96*L),
               (wide*.34,.52*L),(wide*.35,.25*L)],shade)
        c.line(catmull_rom_path(left[1:-1],closed=False,steps=8),INK,2.)
        c.line(catmull_rom_path(right[1:-1],closed=False,steps=8),INK,2.)
        if kind=='upper_arm':
            c.line(catmull_rom_path([(-ra*.48,.36*L),(-ra*.26,.49*L),(-ra*.23,.60*L)],closed=False,steps=8),shade,1.4)
        elif kind=='forearm':
            c.line([(-rb*.27,.68*L),(-rb*.21,.79*L),(-rb*.28,.91*L)],shade,1.25)
            if art.spec.body.limb_form=='craggy':
                # A broad elbow callus, analogous to the original bridge troll.
                c.poly([(-ra*.59,-.03*L),(-ra*.82,.10*L),(-ra*.77,.24*L),(-ra*.48,.29*L),(-ra*.30,.16*L),(-ra*.39,.03*L)],shade,None)
                c.line([(-ra*.66,.04*L),(-ra*.72,.13*L),(-ra*.67,.20*L)],light,1.2)


def paint_calluses(art,painter,w,view):
    """Irregular shoulder calluses from the bridge-troll design vocabulary."""
    _,poly,line,_=painter
    sites=((-w*.70,-82),(w*.70,-82)) if view=='front' else ((-w*.55,-87),(-w*.18,-92))
    for x,y in sites:
        poly([(x-7,y),(x-4,y-5),(x+2,y-6),(x+7,y-2),(x+4,y+5),(x-3,y+3)],art.SHADE,None)
        line([(x-5,y-1),(x-3,y-3),(x+1,y-4)],art.LIGHT,1.)


def paint_pendant(art,painter,w,view):
    """A small stone pendant, positioned on the visible chest meridian."""
    _,poly,line,_=painter
    x=0. if view=='front' else 12. if view=='quarter' else 19.
    line([(x-18,-83),(x-11,-70),(x,-60),(x+11,-70),(x+16,-83)],'#604a37',2.)
    poly([(x,-65),(x+6,-61),(x+3,-51),(x-4,-50),(x-7,-59)],'#a5a59a',INK,1.3)
    line([(x-4,-59),(x,-62),(x+3,-60)],'#d5d1b9',1.2)
