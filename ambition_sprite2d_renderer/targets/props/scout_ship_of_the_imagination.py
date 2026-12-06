"""Scout's personal Ship of the Imagination, a storybook rocket made real.

Opaque shell, magical boarding threshold, articulated fins/antenna/landing
gear. This is exterior authoring only; the game owns room entry, flight,
collision and summoning. Carl's and Scout's ships are independent targets.
"""
from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path

from PIL import Image

from ...authoring import rigdoc
from ...authoring.common_draw import Canvas, draw_curve, draw_star, stroke_curve
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase, smoothstep_between
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.measure import body_metrics_for_box
from .carl_stargan_vfx import STAR_GOLD, STAR_WHITE, PALE_BLUE_HI

TARGET_NAME = 'scout_ship_of_the_imagination'
FRAME_SIZE = (304, 208)
ROWS = [('idle', 8, 125), ('flight', 12, 80), ('summon', 21, 65),
        ('dismiss', 21, 65), ('hatch_open', 9, 65), ('hatch_close', 9, 65)]
LOOPS = {'idle', 'flight'}
TWEEN_ROWS = ['idle', 'flight', 'hatch_open', 'hatch_close']
# Pressure hull only: no fins, feet, antenna, or magical exhaust in the box.
BODY_BOX = (76, 64, 266, 148)
S = 3
CENTER = (169., 106.)
NOZZLE = (78., 106.)
DORSAL = (125., 72.)
VENTRAL = (123., 139.)
ANTENNA = (137., 65.)
HATCH = (172., 105.)
DOOR_PIVOT = HATCH
FOOT_REAR = (120., 138.)
FOOT_FRONT = (209., 138.)
INK = '#292b41'
DEEP = '#252a43'
NAVY = '#465478'
BLUE = '#748eab'
RED = '#cb5260'
RED_HI = '#ed807b'
RED_D = '#8c354c'
CREAM = '#f6e5bd'
WHITE = '#fff5da'
TAN = '#c9a782'
GOLD = '#f0b94e'
GOLD_HI = '#ffe19a'
LILAC = '#b9a7ef'
VIOLET = '#7661ba'

ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': "Scout's Ship of the Imagination"},
    'body': {'body_plan': 'Prop', 'body_kind': 'Device', 'locomotion_hint': 'Static',
             'traits': ['prop', 'spacecraft', 'magic']},
    'brain': {'default_preset': 'stand_still'},
    'actions': {'default_preset': 'peaceful'},
    'animation_bindings': {'default': {'animation': 'idle', 'events': []}},
    'tags': ['prop', 'spacecraft', 'magic'],
    'authoring_description': 'A compact retro rocket with a paper-fold silhouette, star antenna, opaque pressure shell and an animated magical boarding hatch.',
}

# Broad five-point star for enamel badges. The existing draw_star helper is
# used for the thinner, four-point magical glints.
def _badge(c, p, r, angle=-90):
    x,y = p
    pts = [(x+math.cos(math.radians(angle+i*36))*r*(1 if i%2==0 else .52),
            y+math.sin(math.radians(angle+i*36))*r*(1 if i%2==0 else .52))
           for i in range(10)]
    c.poly(pts,GOLD,INK,1.6)
    c.poly([p,pts[0],pts[1],pts[2]],GOLD_HI,None)
    c.poly([p,pts[4],pts[5],pts[6]],'#d38d35',None)
    c.poly([p,pts[8],pts[9],pts[0]],'#fff0b9',None)


HULL = [(82,86),(98,72),(128,65),(161,65),
        (207,63),(241,76),(260,96),
        (266,102),(266,110),(260,116),
        (239,137),(202,147),(161,147),
        (127,147),(98,140),(82,126),
        (76,120),(76,92),(82,86)]


def _far_fin(c):
    # Far horizontal fin is visible above the tail in the slight side-on
    # projection; the main fin is a much larger folded paper shape.
    c.poly([(92,80),(75,53),(98,56),(139,80)], '#9a849e',INK,2.3)
    c.poly([(78,57),(99,60),(128,77),(96,74)],'#d8b2ad',None)


def _top_fin(c):
    c.poly([(91,78),(78,37),(91,38),(146,74)],CREAM,INK,2.5)
    c.poly([(78,37),(106,60),(146,74),(91,78)],TAN,None)
    c.poly([(81,40),(91,40),(139,71),(106,60)],WHITE,None)
    c.poly([(84,56),(99,65),(116,74),(91,78)],RED,INK,1.0)
    c.line([(82,42),(106,60),(143,73)],INK,1.1)
    c.line([(91,40),(137,69)],WHITE,1.2)


def _bottom_fin(c):
    c.poly([(90,129),(79,164),(95,163),(145,138)],CREAM,INK,2.5)
    c.poly([(79,164),(105,148),(145,138),(90,129)],TAN,None)
    c.poly([(83,160),(95,160),(138,140),(105,148)],WHITE,None)
    c.poly([(85,151),(100,146),(117,135),(90,129)],RED_D,INK,1.0)
    c.line([(82,160),(105,148),(143,139)],INK,1.1)


def _nozzle(c):
    # Ceramic collar and compact, visible rocket bell, not a turbine or sail.
    draw_curve(c,[(82,87),(74,87),(69,88),(63,91),
                  (60,99),(60,113),(63,121),
                  (69,124),(74,125),(82,125),
                  (88,119),(88,93),(82,87)],NAVY,INK,2.4)
    c.oval((65,106),7.5,17.7,DEEP,INK,1.8)
    c.oval((63,106),4.8,13.2,VIOLET,INK,1.1)
    c.oval((61.9,106),2.8,10.2,'#bfa9f1',None)
    c.oval((61.6,106),1.6,6.4,WHITE,None)
    stroke_curve(c,[(75,90),(78,99),(78,113),(75,122)],BLUE,2.2)
    c.line([(68,89),(79,90)],WHITE,1.1)


def _hull(c):
    draw_curve(c,HULL,CREAM,INK,2.7)
    # The hull is a continuous rounded capsule, with an unglazed pointed nose.
    draw_curve(c,[(82,86),(98,72),(128,65),(142,65),
                  (132,82),(130,105),(140,126),
                  (145,137),(149,144),(152,147),
                  (120,146),(98,140),(82,126),
                  (76,120),(76,92),(82,86)],NAVY,INK,1.4)
    draw_curve(c,[(88,86),(105,75),(122,71),(133,69),
                  (128,77),(126,84),(125,90),
                  (111,89),(95,92),(85,99),
                  (85,93),(86,89),(88,86)],BLUE,None)
    # A real red nose cone bounded by a curved circumferential seam.
    draw_curve(c,[(215,69),(237,76),(251,86),(260,96),
                  (266,102),(266,110),(260,116),
                  (249,127),(234,136),(215,141),
                  (223,121),(222,90),(215,69)],RED,INK,1.6)
    draw_curve(c,[(219,73),(235,79),(247,87),(255,96),
                  (246,91),(233,88),(222,87),
                  (221,82),(220,77),(219,73)],RED_HI,None)
    # A broad underside shadow follows the *body*, not the ground.
    draw_curve(c,[(79,113),(101,128),(127,131),(161,132),
                  (197,132),(233,125),(262,112),
                  (247,132),(210,146),(161,147),
                  (127,147),(98,140),(82,126),
                  (79,123),(78,118),(79,113)],'#66566c',INK,1.15)
    stroke_curve(c,[(86,84),(103,73),(131,67),(160,67),
                    (200,65),(235,75),(257,94)],WHITE,2.1)
    stroke_curve(c,[(84,126),(111,142),(138,145),(162,145),
                    (199,145),(236,135),(260,116)],'#a07868',1.1)
    # A quiet upper facet gives the ceramic pressure shell a rounded shoulder.
    draw_curve(c,[(146,73),(164,68),(193,69),(211,74),
                  (211,80),(195,79),(181,78),
                  (168,78),(156,79),(142,83),
                  (143,79),(145,75),(146,73)],WHITE,None)
    # Narrow navy belt and red trim follow the continuous belly curve.
    stroke_curve(c,[(133,133),(157,140),(191,140),(218,133)],INK,3.9)
    stroke_curve(c,[(133,133),(157,140),(191,140),(218,133)],RED,2.2)
    # Side seam and subtle service panel away from the boarding hatch.
    stroke_curve(c,[(141,67),(128,88),(130,125),(152,146)],INK,1.3)
    c.box((109,107),10,7,'#344360',INK,1.0,r=2,angle=-8)
    c.line([(102,105),(115,103)],'#8ea7b7',1.1)
    c.line([(104,110),(114,108)],'#8ea7b7',1.0)
    # One chunky embossed star on the nose rather than scattered ornament.
    _badge(c,(240,105),12,-90)
    for x,y in [(142,77),(207,77),(144,130),(206,130)]:
        c.disk((x,y),1.6,TAN,INK,.65)


def _wing(c):
    # The near lateral fin is a folded-paper delta, distinct from the tail.
    c.poly([(112,117),(89,140),(119,151),(150,128)],CREAM,INK,2.2)
    c.poly([(89,140),(119,151),(150,128),(121,135)],'#ba967c',None)
    c.poly([(92,139),(112,120),(146,128),(121,135)],WHITE,None)
    c.line([(91,140),(121,135),(148,128)],INK,1.2)
    c.poly([(98,140),(111,137),(121,135),(115,144)],RED,None)


def _foot(c, rear):
    x,y = FOOT_REAR if rear else FOOT_FRONT
    # Short retracting landing skid with an obvious structural attachment.
    c.tube((x,y),(x+(-5 if rear else 4),y+19),4,DEEP,BLUE,None,INK)
    d=-5 if rear else 4
    c.box((x+d,y+18),6,3.5,GOLD,INK,1.2,r=2)
    draw_curve(c,[(x+d-7,y+18),(x+d-10,y+20),(x+d-12,y+24),(x+d-12,y+28),
                  (x+d-4,y+30),(x+d+7,y+30),(x+d+12,y+27),
                  (x+d+11,y+23),(x+d+8,y+20),(x+d+5,y+18),
                  (x+d+1,y+17),(x+d-3,y+17),(x+d-7,y+18)],NAVY,INK,2)
    c.line([(x+d-8,y+25),(x+d+9,y+25)],GOLD,1.7)
    c.line([(x+d-8,y+28),(x+d+9,y+28)],DEEP,1.5)


def _rear_foot(c):
    _foot(c,True)


def _front_foot(c):
    _foot(c,False)


def _antenna(c):
    # One antenna (on the visible, character-right side), reminiscent of Scout.
    c.box(ANTENNA,7,3.5,DEEP,INK,1.1,r=2,angle=-8)
    c.tube((137,64),(128,34),2.5,DEEP,BLUE,None,INK)
    c.box((130,40),4,3,GOLD,INK,1.1,r=2,angle=-16)
    _badge(c,(127,29),11,-90)
    c.disk((127,29),2.1,WHITE,None)


def _ribbon(c):
    # A small signal pennant, not a sail. Its root stays at the antenna collar.
    draw_curve(c,[(129,42),(119,36),(113,45),(101,44),
                  (93,43),(90,47),(86,49),
                  (94,54),(100,54),(106,51),
                  (115,48),(122,52),(129,46),
                  (130,45),(130,43),(129,42)],RED,INK,1.15)
    stroke_curve(c,[(128,43),(115,39),(105,50),(94,48)],RED_HI,1.25)


def _hatch_frame(c):
    # The threshold remains visually opaque even when the door is open.
    for y in (79,131):
        c.box((130,y),23,2.0,DEEP,INK,.85,r=1.5)
        c.line([(111,y),(151,y)],BLUE,.85)
    c.box(HATCH,25,32,RED_D,INK,2.1,r=10)
    c.box(HATCH,22.3,29.4,CREAM,INK,1.4,r=8)
    c.box(HATCH,19.7,26.6,DEEP,INK,1.2,r=6)
    c.box(HATCH,17.8,24.5,'#292f51','#9b8bc7',1.0,r=5)
    c.oval((172,105),10,17,'#33355d',None)
    c.oval((172,105),7,13,'#252943',None)
    draw_star(c,(172,103),5.5,GOLD_HI,None)
    draw_star(c,(165,94),1.8,STAR_WHITE,None)
    c.disk((178,115),1.2,LILAC,None)
    c.box((172,136),20,2.4,DEEP,INK,1.2,r=1.3)
    c.line([(154,134.8),(190,134.8)],GOLD_HI,1.1)
    c.disk((198,94),2.9,DEEP,INK,.9)
    c.disk((198,94),1.6,'#a8dfc9',None)


def _door(c):
    # A single pressure leaf slides aft along its guides. The fixed frame
    # and opaque threshold remain unchanged.
    c.box(HATCH,19.0,26.4,TAN,INK,1.55,r=6.5)
    c.box((171.5,103.8),17,23.8,CREAM,INK,.85,r=5.8)
    c.line([(158,86),(158,82),(182,82)],WHITE,1.25)
    c.line([(159,124),(182,124),(185,120)],TAN,1.1)
    _badge(c,(171,99),10.6,-90)
    c.box((183,110),3.5,2.4,NAVY,INK,.85,r=1)
    c.line([(181,109),(185,109)],BLUE,1)
    for yy in (82,126):
        c.box((155.5,yy),2.3,1.5,NAVY,INK,.8,r=1.)


def _exhaust(c):
    # Bright graphic comet trail, not a smoke plume. Source raster terminates
    # at the engine aperture and is stretched independently in the flight clip.
    draw_curve(c,[(62,96),(43,91),(28,104),(12,106),
                  (28,108),(43,121),(62,116),
                  (65,111),(65,101),(62,96)],(160,130,235,165),None)
    draw_curve(c,[(62,100),(48,95),(37,104),(22,106),
                  (37,108),(48,117),(62,112),
                  (64,109),(64,103),(62,100)],'#e6cbff',None)
    draw_curve(c,[(62,102),(50,99),(45,105),(36,106),
                  (45,107),(50,113),(62,110),
                  (64,107),(64,105),(62,102)],WHITE,None)


def _mote(c):
    draw_star(c,CENTER,5.,STAR_GOLD,None)
    draw_star(c,CENTER,2.5,STAR_WHITE,None)


def _diagram(c):
    # Scout's first outline resembles a folded drawing, rather than Carl's
    # observational armillary. Lines use the same actual hull and fin geometry.
    stroke_curve(c,HULL,PALE_BLUE_HI,1.6)
    c.line([(91,78),(78,37),(146,74),(91,78)],LILAC,1.5)
    c.line([(90,129),(79,164),(145,138),(90,129)],LILAC,1.5)
    c.line([(137,65),(127,29)],LILAC,1.5)
    c.line([(82,86),(172,105),(260,96),(172,105),(82,126)],LILAC,.9)
    for p in [(78,37),(127,29),(260,106),(79,164),(172,105)]:
        draw_star(c,p,3.6,STAR_GOLD,None)


PARTS = {
    'far_fin': (_far_fin,DORSAL),'top_fin': (_top_fin,DORSAL),
    'bottom_fin': (_bottom_fin,VENTRAL),'nozzle': (_nozzle,NOZZLE),
    'hull': (_hull,CENTER),'wing': (_wing,(128.,125.)),
    'rear_foot': (_rear_foot,FOOT_REAR),'front_foot': (_front_foot,FOOT_FRONT),
    'antenna': (_antenna,ANTENNA),'ribbon': (_ribbon,(129.,43.)),
    'hatch_frame': (_hatch_frame,HATCH),'door': (_door,DOOR_PIVOT),
    'exhaust': (_exhaust,(62.,106.)),'mote': (_mote,CENTER),
    'diagram': (_diagram,CENTER),
}


@lru_cache(maxsize=None)
def _part(name):
    drawer,pivot=PARTS[name]
    c=Canvas(FRAME_SIZE,S)
    drawer(c)
    bounds=c.image.getbbox()
    assert bounds is not None
    x0,y0,x1,y1=bounds
    x0,y0=(x0//S-2)*S,(y0//S-2)*S
    x1,y1=(math.ceil(x1/S)+2)*S,(math.ceil(y1/S)+2)*S
    return c.image.crop((x0,y0,x1,y1)),(pivot[0]*S-x0,pivot[1]*S-y0)


def render_frame(row,index,count):
    if row not in {name for name, _, _ in ROWS}:
        raise ValueError(row)
    p=frame_phase(index,count,row in LOOPS)
    reveal=row in {'summon','dismiss'}
    q=1-p if row=='dismiss' else p
    boarding=row in {'hatch_open','hatch_close'}
    flight=row=='flight'
    wave=math.sin(math.tau*p)
    bob=0. if reveal or boarding else 1.7*wave
    opening=smoothstep_between(.05,.95,1-p if row=='hatch_close' else p) if boarding else 0.
    growth=.52+.48*smoothstep_between(.14,.72,q) if reveal else 1.
    hull=smoothstep_between(.18,.57,q) if reveal else 1.
    fins=smoothstep_between(.37,.79,q) if reveal else 1.
    hardware=smoothstep_between(.42,.76,q) if reveal else 1.
    aerial=smoothstep_between(.57,.91,q) if reveal else 1.
    frame=Image.new('RGBA',(FRAME_SIZE[0]*S,FRAME_SIZE[1]*S))

    def point(p):
        return (CENTER[0]+(p[0]-CENTER[0])*growth,
                CENTER[1]+(p[1]-CENTER[1])*growth)

    def place(name,opacity=1.,sx=1.,sy=1.,angle=0.,at=None,track=None,world=False):
        if opacity<=0:
            return
        img,pivot=_part(name)
        a=at if at is not None else PARTS[name][1]
        a=a if world else point(a)
        rigdoc.blit_rotated(frame,img,pivot,(a[0]*S,(a[1]+bob)*S),angle,
                            opacity=round(opacity,4),scale_x=round(sx*growth,4),
                            scale_y=round(sy*growth,4),part_name=track or name,
                            resample_local=True)

    if reveal and 0<q<1:
        diagram=smoothstep_between(.01,.21,q)*(1-smoothstep_between(.35,.72,q))
        place('diagram',diagram)
    if flight:
        place('exhaust',.88+.12*math.cos(math.tau*p),.78+.15*wave,1.+.07*wave)
        # Three individual stars peel out of the exhaust. Stable tracks make
        # them actual runtime parts, rather than unique full-frame rasters.
        for i in range(3):
            t=(p+i/3)%1.
            x=57-43*t
            y=106+(i-1)*6*t+3*math.sin(math.tau*t+i)
            fade=math.sin(math.pi*t)**.8
            place('mote',fade,.8-.38*t,.8-.38*t,angle=t*90,at=(x,y),
                  track=f'exhaust_star_{i}',world=True)
    spread=.35+.65*fins if reveal else 1.
    place('far_fin',fins,1.,spread)
    place('top_fin',fins,1.,spread,angle=(2*wave if flight else 0.))
    place('bottom_fin',fins,1.,spread,angle=(-2*wave if flight else 0.))
    # Flight uses tucked gear; landing and room interaction are runtime logic.
    gear=.35 if flight else (.35+.65*hardware if reveal else 1.)
    place('rear_foot',hardware,1.,gear)
    place('front_foot',hardware,1.,gear)
    place('nozzle',hull)
    place('hull',hull)
    place('wing',fins,spread,spread)
    place('hatch_frame',hardware)
    place('door',hardware,at=(HATCH[0]-41.*opening,HATCH[1]))
    place('antenna',aerial,1.,.35+.65*aerial)
    # Ribbon's attachment follows the telescoping antenna, including during
    # assembly; rotate only the fabric around that moving attachment point.
    ribbon_at=(129.,65.+(43.-65.)*(.35+.65*aerial))
    angle=0. if reveal or boarding else (8. if flight else 4.)*wave
    place('ribbon',aerial,.4+.6*aerial,.4+.6*aerial,angle=angle,at=ribbon_at)
    if reveal and 0<q<1:
        for i in range(8):
            a=math.tau*i/8+q*.7
            r=16+88*(1-q)
            at=(CENTER[0]+r*math.cos(a),CENTER[1]+.66*r*math.sin(a))
            fade=math.sin(math.pi*q)*(.8+.2*(i%2))
            place('mote',fade,.65+.18*(i%3),.65+.18*(i%3),at=at,
                  track=f'summon_star_{i}',world=True)
    if reveal and q==0:
        rigdoc.composite_canvas(frame,Image.new('RGBA',(1,1)))
    return rigdoc.downsampled_canvas(frame,FRAME_SIZE,Image.Resampling.LANCZOS)


def render(out_dir,**opts):
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        parts=True,pose_bodies='authored',frame_transform_out=transform,
        row_looping={name:name in LOOPS for name,_,_ in ROWS},tween_rows=TWEEN_ROWS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
                              tween_rows=TWEEN_ROWS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)]+list(parts.values())


def render_canonical(out_dir,**opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,out_dir,auto_crop=False)
