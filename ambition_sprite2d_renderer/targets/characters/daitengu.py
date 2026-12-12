"""Daitengu, a long-nosed mountain master with a feather fan.

A separate character target, sharing the tengu family rig and motion tracks
with karasu_tengu. The red face is a face, not a removable crow mask. The
fan is attached to the hand in the sweep and cast.
"""
from __future__ import annotations

import math
from . import karasu_tengu as family
from ._woodland_parts import local
from ... import handgen as HG

TARGET_NAME = 'daitengu'
FRAME_SIZE = family.FRAME_SIZE
BODY_BOX = (139, 58, 221, 266)
BASE_ROWS = [row for row in family.BASE_ROWS if row[0] != 'windup']
BASE_ROWS.append(('fan_cast', 18, 55))
ROWS = BASE_ROWS + [(row+'~mirrored',n,ms) for row,n,ms in BASE_ROWS]
INK='#29252b'
RED='#b54d42'; RED_D='#793a38'; RED_L='#e18264'
HAIR='#38343a'; WHITE='#e8e0cc'; WHITE_D='#b6ac9b'
INDIGO='#38475c'; INDIGO_D='#283344'; INDIGO_L='#677c90'
GOLD='#c4a06a'; CREAM='#e7d9b8'; OCHRE='#a87c4b'
FAN='#839872'; FAN_D='#536b54'; FAN_L='#b3bf91'

HAND_STYLE = HG.HandStyle(flesh=(181,77,66,255),shade=(123,55,53,255),
    highlight=(225,129,100,255),seam=(121,53,51,255),ink=(43,32,34,255),
    nail=(224,178,150,255),ink_width=.8,palm_lines=False)


def head(c,p,view,angle,hurt):
    with c.part('head',p,key=(view,hurt),degrees=angle):
        shape,poly,line,oval=local(c,p)
        # The long nose is actual face geometry: profile, quarter and
        # foreshortened frontal forms, not a horizontally scaled mask.
        if view=='side':
            shape((-23,12),((-32,1),(-30,-24),(-15,-34)),
                  ((-2,-43),(20,-34),(25,-21)),((31,-12),(28,6),(23,15)),
                  ((19,27),(0,31),(-12,24)),((-24,24),(-25,18),(-23,12)),fill=RED,w=2.1)
            # Ear, hairline and pulled-back hair.
            oval(-21,0,7,11,RED_D,INK,1.3); oval(-20,0,3,6,RED_L,None)
            shape((-26,-10),((-34,-26),(-20,-43),(1,-39)),
                  ((16,-40),(24,-34),(24,-27)),((12,-29),(4,-26),(-1,-20)),
                  ((-5,-8),(-12,-8),(-15,1)),((-22,-3),(-22,-9),(-26,-10)),fill=HAIR,w=1.9)
            # High bridged, heavy nose in the familiar tengu profile.
            shape((17,-15),((29,-12),(35,-8),(43,-7)),((52,-7),(55,-4),(55,1)),
                  ((54,7),(49,8),(41,6)),((30,4),(24,8),(20,9)),
                  ((16,5),(16,-6),(17,-15)),fill=RED,w=1.8)
            line([(22,-11),(35,-6),(48,-4)],RED_L,2.2)
            line([(22,7),(29,4),(37,4)],RED_D,1.4)
            oval(25,6,2.8,1.4,RED_D,None)
            eyes=[(14,-12,7.)]
            # Sideburn, curled moustache and tapered beard follow jaw.
            poly([(-16,4),(-10,8),(-7,19),(-12,26),(-19,19),(-18,11)],WHITE_D,INK,1.3)
            shape((10,10),((19,7),(22,11),(30,10)),((29,16),(20,18),(14,17)),
                  ((9,20),(5,19),(1,17)),((5,14),(7,12),(10,10)),fill=WHITE,w=1.1)
            shape((-8,22),((3,21),(8,17),(17,19)),((20,28),(12,39),(5,42)),
                  ((2,35),(-6,35),(-10,28)),((-12,25),(-10,24),(-8,22)),fill=WHITE,w=1.2)
            line([(13,19),(20,19)],RED_D,1.3)
        elif view=='quarter':
            shape((-25,10),((-34,-8),(-27,-32),(-8,-37)),((11,-43),(30,-29),(30,-10)),
                  ((35,9),(20,26),(8,28)),((-6,34),(-28,24),(-25,10)),fill=RED,w=2.1)
            oval(-24,0,6,10,RED_D,INK,1.2)
            shape((-29,-11),((-34,-29),(-19,-42),(1,-39)),((18,-41),(29,-31),(29,-24)),
                  ((17,-29),(10,-29),(4,-25)),((-4,-24),(-13,-16),(-19,-5)),
                  ((-24,-3),(-27,-9),(-29,-11)),fill=HAIR,w=1.8)
            shape((10,-15),((17,-13),(23,-8),(29,-5)),((38,-1),(43,2),(41,7)),
                  ((38,13),(28,11),(21,9)),((16,11),(10,9),(10,5)),((7,-1),(8,-8),(10,-15)),fill=RED,w=1.7)
            line([(14,-11),(23,-5),(36,2)],RED_L,2.0)
            oval(22,8,2.8,1.5,RED_D,None)
            eyes=[(-6,-12,7.),(24,-14,4.)]
            poly([(-21,3),(-15,7),(-11,20),(-16,25),(-23,19)],WHITE_D,INK,1.2)
            shape((10,10),((3,8),(-3,12),(-10,13)),((-7,20),(3,20),(12,16)),
                  ((22,21),(29,15),(29,11)),((24,13),(16,9),(10,10)),fill=WHITE,w=1.2)
            shape((-11,22),((1,21),(10,17),(22,22)),((20,34),(10,40),(7,42)),
                  ((3,35),(-8,35),(-11,22)),fill=WHITE,w=1.3)
            line([(7,19),(17,19)],RED_D,1.3)
        else:
            shape((-28,6),((-34,-13),(-26,-33),(-11,-37)),((0,-41),(11,-41),(22,-35)),
                  ((34,-27),(34,-8),(28,6)),((28,23),(12,30),(0,30)),
                  ((-12,30),(-28,23),(-28,6)),fill=RED,w=2.1)
            for sign in (-1,1):
                oval(sign*28,0,6,10,RED_D,INK,1.2)
                poly([(sign*28,-7),(sign*21,-3),(sign*18,10),(sign*22,21),(sign*29,15)],WHITE_D,INK,1.2)
            shape((-29,-13),((-32,-30),(-18,-42),(0,-39)),((18,-42),(32,-30),(29,-13)),
                  ((22,-17),(18,-25),(13,-27)),((7,-25),(-7,-25),(-13,-27)),
                  ((-18,-25),(-22,-17),(-29,-13)),fill=HAIR,w=1.8)
            # The foreshortened nose has a narrow ridge and wide red tip.
            shape((0,-17),((-5,-16),(-7,-7),(-8,1)),((-12,9),(-8,14),(0,15)),
                  ((8,14),(12,9),(8,1)),((7,-7),(5,-16),(0,-17)),fill=RED,w=1.8)
            line([(-2,-12),(-3,-3),(-4,5)],RED_L,2.2)
            oval(-5,11,2.6,1.4,RED_D,None);oval(5,11,2.6,1.4,RED_D,None)
            eyes=[(-16,-10,7.),(16,-10,7.)]
            for sign in (-1,1):
                shape((0,15),((sign*7,11),(sign*13,13),(sign*23,11)),
                      ((sign*20,19),(sign*11,23),(sign*3,20)),
                      ((sign*1,19),(0,17),(0,15)),fill=WHITE,w=1.2)
            shape((-16,23),((-8,22),(-5,19),(0,21)),((5,19),(8,22),(16,23)),
                  ((14,32),(8,38),(0,43)),((-8,38),(-14,32),(-16,23)),fill=WHITE,w=1.3)
            line([(-5,21),(5,21)],RED_D,1.3)
        for x,y,r in eyes:
            if hurt:line([(x-r,y),(x,y+2),(x+r,y)],INK,1.9)
            else:
                oval(x,y,r,4.4,'#ebc7a6',INK,1.1)
                oval(x+(.8 if view!='front' else 0),y,2.2,3.3,'#52352b',None)
                oval(x+.2,y-1.1,.8,.8,'#fff1d5',None)
            # Thick white eyebrows and a severe brow. Both eyes remain
            # visible in the quarter/front views.
            slope=1 if x<0 or view=='side' else -1
            poly([(x-r-3,y-8+slope*2),(x-3,y-10),(x+r+2,y-5-slope*2),
                  (x+r+1,y-3-slope*2),(x-3,y-6),(x-r-3,y-4+slope*2)],WHITE,INK,.95)
        line([(-7,-24),(0,-26),(8,-24)],RED_D,1.15)
        line([(-6,26),(-3,32)],WHITE_D,.9)
        # Tokin, deliberately matching the younger tengu's tradition.
        x=-4 if view!='front' else 0
        poly([(x-11,-34),(x-9,-46),(x-3,-49),(x+7,-47),(x+10,-34),(x+4,-30),(x-6,-30)],'#26252e',INK,1.5)
        line([(x-7,-45),(x-2,-47),(x+5,-45)],'#676575',1.3)
        line([(x-9,-35),(x+9,-35)],GOLD,1.6)


def torso(c,p,view):
    with c.part('torso',p,key=view):
        shape,poly,line,oval=local(c,p)
        w=29 if view=='side' else 34 if view=='quarter' else 37
        shape((-w,-53),((-w-4,-40),(-w+1,-19),(-w+5,-6)),
              ((-w+6,1),(-13,8),(0,9)),((13,8),(w-6,5),(w-4,-8)),
              ((w+3,-24),(w+4,-43),(w,-53)),((14,-69),(-14,-69),(-w,-53)),fill=INDIGO,w=2.1)
        # Layered ivory vestments and a contrasting red-orange inner collar.
        poly([(-w+3,-53),(-15,-64),(17,-25),(8,-11),(-7,-30)],CREAM,INK,1.3)
        poly([(w-3,-53),(15,-64),(-9,-34),(-17,-26),(-5,-19),(18,-39)],CREAM,INK,1.3)
        line([(-15,-62),(4,-38),(10,-27)],OCHRE,2.4)
        line([(15,-62),(-7,-36),(-13,-29)],RED_D,2.6)
        line([(-w+7,-37),(-w+11,-20),(-w+13,-10)],INDIGO_L,1.5)
        line([(w-6,-38),(w-10,-22),(w-11,-12)],INDIGO_D,1.8)
        # Six decorative yamabushi pom-poms attached to the chest cords.
        for x in (-w*.59,w*.52):
            line([(x,-50),(x*.83,-26),(x*.73,-8)],OCHRE,2.1)
            for y in (-45,-31,-16):
                xx=x*(.94-(y+45)*.006)
                oval(xx,y,4.2,3.8,WHITE,WHITE_D,1.0)
                line([(xx-2,y-1),(xx,y+2),(xx+2,y-1)],WHITE_D,.8)
        poly([(-w+4,-8),(w-4,-8),(w-3,6),(-w+3,6)],'#6f5140',INK,1.4)
        line([(-w+5,-4),(w-5,-4)],GOLD,2.4)
        line([(-w+5,1),(w-5,1)],OCHRE,1.9)
        oval(4 if view!='front' else 0,-1,5.4,3.7,GOLD,INK,1.15)
        poly([(-w+5,6),(w-5,6),(w-2,31),(5,34),(0,20),(-5,34),(-w-2,31)],INDIGO,INK,1.8)
        for x in (-w+12,-9,9,w-12):line([(x,8),(x*1.12,28)],INDIGO_L,1.3)
        # Small geometric border at the hem, not arbitrary perspective.
        line([(-w+1,27),(-6,30)],OCHRE,1.2);line([(6,30),(w-1,27)],OCHRE,1.2)


def geta(c,label,ankle,view):
    with c.part(label+'_foot',ankle,key=view):
        shape,poly,line,oval=local(c,ankle)
        x0,x1=(-10,10) if view=='front' else (-10,19)
        poly([(x0,6),(x1,6),(x1,10),(x0,10)],'#ae8051',INK,1.1)
        for x in (x0+3,x1-6):poly([(x,10),(x+4,10),(x+4,15),(x,15)],'#8a633f',INK,1.0)
        if view=='front':
            shape((-6,-4),((-5,-6),(5,-6),(6,-4)),((9,0),(10,4),(9,6)),
                  ((5,8),(-5,8),(-9,6)),((-10,4),(-9,0),(-6,-4)),fill=WHITE,w=1.2)
            line([(0,2),(0,7)],WHITE_D,1.1)
            line([(-8,3),(0,-1),(8,3)],RED_D,2.1)
        else:
            shape((-6,-4),((-2,-6),(6,-5),(7,0)),((11,0),(18,3),(18,5)),
                  ((14,8),(1,8),(-7,6)),((-11,3),(-9,-1),(-6,-4)),fill=WHITE,w=1.2)
            line([(1,-1),(7,4),(13,3)],RED_D,2.3)
            line([(14,4),(15,7)],WHITE_D,1.0)


def feather_fan(c, placement):
    with c.part(placement.name, placement.at, key='feather_fan'):
        shape,poly,line,oval=local(c,placement.at)
        # Seven tapering overlapping feathers fan from the handle. Each
        # is drawn along its own curved shaft, with barbs and a clean tip.
        poly([(-17,-3),(25,-3),(25,3),(-17,3)],'#795338',INK,1.2)
        for a in (-58,58,-39,39,-20,20,0):
            r=math.radians(a)
            ux,uy=math.cos(r),math.sin(r);vx,vy=-uy,ux
            length=57-abs(a)*.12
            def P(x,y):return (18+ux*x+vx*y,uy*x+vy*y)
            shape(P(0,0),(P(13,-6),P(length*.42,-10),P(length*.75,-8)),
                  (P(length-5,-5),P(length,-2),P(length+1,0)),
                  (P(length,3),P(length*.80,9),P(length*.61,9)),
                  (P(length*.33,9),P(9,5),P(0,0)),fill=FAN_D if abs(a)>40 else FAN,w=1.25)
            line([P(2,0),P(length*.5,0),P(length-4,0)],FAN_L,1.35)
            for x in (22,34,44):
                if x<length-6:
                    line([P(x-6,-5),P(x,0),P(x-6,5)],FAN_L,.8)
        oval(18,0,8,7,GOLD,INK,1.35)
        oval(18,0,3.7,3.6,'#6f754d',INK,.9)
        for x in (-13,-8,-3,2,7):line([(x,-3),(x+2,3)],CREAM,1.1)
        oval(-18,0,2.5,3.7,GOLD,INK,1.)


DESIGN=family.TenguDesign(TARGET_NAME,head,torso,geta,feather_fan,HAND_STYLE,
                          INDIGO,INDIGO_D,INDIGO_L,master=True)
TRAITS=['pvn','yokai','tengu','winged','npc','mountain_master']
ACTOR_METADATA={**family.ACTOR_METADATA,
    'actor': {'character_id':TARGET_NAME,'display_name':'Daitengu'},
    'body': {**family.ACTOR_METADATA['body'],'mass_class':'Heavy','traits':TRAITS},
    'tags':TRAITS,
    'authoring_description':('A red-faced, long-nosed mountain master with white brows and beard, '
                              'indigo vestments, geta, dark wings and a feather fan.'),
    'gameplay_description':('An independent mountain ascetic, potentially a mentor or opponent. '
                              'The fan makes a low sweep and sends a gust forward.'),
}


def render_frame(row,i,n):
    return family.render_frame(row,i,n,design=DESIGN)


def render(out_dir,**opts):
    del opts
    return family.publish_tengu(out_dir,DESIGN,ACTOR_METADATA,BODY_BOX,BASE_ROWS)
