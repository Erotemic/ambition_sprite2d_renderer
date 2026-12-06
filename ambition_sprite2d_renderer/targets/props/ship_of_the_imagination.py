"""Carl Stargan and Anne Druid's magic spacecraft.

The seed pod is opaque from outside. Its boarding hatch leads through a
magical threshold; the interior is not part of this exterior sprite.
The pappus is a deployable field array. The game owns movement, summoning,
boarding, collision, and the interior scene.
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
from .carl_stargan_vfx import PALE_BLUE, PALE_BLUE_HI, STAR_GOLD, STAR_WHITE

TARGET_NAME = 'ship_of_the_imagination'
FRAME_SIZE = (336, 208)
ROWS = [('idle', 8, 125), ('flight', 8, 90), ('summon', 21, 65), ('dismiss', 19, 65),
        ('hatch_open', 9, 65), ('hatch_close', 9, 65)]
LOOPS = {'idle', 'flight'}
TWEEN_ROWS = ['idle', 'flight', 'hatch_open', 'hatch_close']
# The cabin defines the body. The field array and motes do not.
BODY_BOX = (145, 47, 319, 155)
HUB = (136., 104.)
CENTER = (216., 104.)
HATCH_CENTER = (234., 91.)
HATCH_LEFT = (216., 91.)
HATCH_RIGHT = (252., 91.)
S = 3
INK = '#253044'
DARK = '#303b54'
IVORY = '#eee4c9'
LIGHT = '#fff7df'
GOLD = '#d5a358'
GOLD_D = '#795838'
GOLD_L = '#ffe1a0'
CYAN = '#97e4ee'

ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Ship of the Imagination'},
    'body': {'body_plan': 'Prop', 'body_kind': 'Device', 'locomotion_hint': 'Static',
             'traits': ['prop', 'spacecraft', 'magic']},
    'brain': {'default_preset': 'stand_still'},
    'actions': {'default_preset': 'peaceful'},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
    },
    'tags': ['prop', 'spacecraft', 'magic'],
    'authoring_description': 'A seed-shaped magical observatory spacecraft, with a radial feathered pappus sail, an opaque pressure hull and an animated boarding hatch.',
}


def _pappus_layer(c, near):
    """One half of a radial seed parachute, projected in a side view."""
    # Stagger the front/back hairs on the same elliptical crown. The bowl
    # flares smoothly away from its central axle, like a real pappus.
    count = 19
    for i in range(count):
        a = math.pi * (i + (.40 if near else .0)) / count
        side = 1 if near else -1
        u = -math.cos(a)
        v = math.sin(a)
        x = 56 + side * 14 * v + 14*u*u
        y = 104 + 71*u
        # Golden structural ribs are interleaved with fine filaments;
        # far hairs recede into the same color family, not a second sail.
        rib = i % 3 == 0
        stem = ('#e3c88b' if rib else '#d5d5b7') if near else '#8aa4ad'
        tip = '#fff4d2' if near else '#c5dad7'
        base = [HUB, (112,104+8*u), (x+34,104+41*u), (x+12,y-9*u)]
        if rib:
            stroke_curve(c, base, '#314256', 2.3 if near else 1.5)
        stroke_curve(c, base, stem, (1.45 if rib else .85) if near else .8)
        # Fine fibers split gradually and sweep into one soft outer fringe.
        # They end along the crown, not on identical little forked tips.
        for k in range(-2,3):
            drift = k * 2.7
            end = (x-11-2.2*(2-abs(k)) + 2*abs(u),y+drift+7*u)
            branch = [(x+21, y-14*u),(x+8,y-5*u+drift*.4),
                      (end[0]+5,end[1]-4*u),end]
            stroke_curve(c, branch, tip, .82 if near else .65)
        if rib and near:
            c.disk((x+9,y-8*u),1.2,'#e5c079',None)


def _pappus_far(c):
    _pappus_layer(c, False)


def _pappus_near(c):
    _pappus_layer(c, True)
    # Pale blue field nodes mark the rim of the otherwise airy array.
    # Sparse accents rather than a hard outline keep its organic feel.
    for u in (-.81,-.32,.31,.81):
        x = 56+14*math.sqrt(1-u*u)+14*u*u-14
        y = 104+78*u
        draw_star(c,(x,y),2.6,PALE_BLUE_HI,None)


def _drive(c):
    # Recessed drive with two swept mechanical petal fins and a pressure
    # bulkhead; the magical sail extends from the visible central axle.
    draw_curve(c, [(139,92),(150,79),(160,72),(180,66),
                   (177,81),(174,90),(183,99),
                   (174,108),(161,103),(148,100),
                   (143,98),(140,95),(139,92)], '#6c8d8e', INK, 2.2)
    stroke_curve(c, [(147,91),(159,80),(171,74),(177,71)], '#dbdec6', 1.4)
    draw_curve(c, [(139,116),(150,129),(160,136),(180,142),
                   (177,127),(174,118),(183,109),
                   (174,100),(161,105),(148,108),
                   (143,110),(140,113),(139,116)], '#4c6976', INK, 2.2)
    stroke_curve(c, [(147,117),(158,127),(171,134),(177,137)], '#c29c62', 1.5)
    draw_curve(c, [(127,91),(139,85),(158,85),(171,89),
                   (184,91),(187,96),(187,104),
                   (187,113),(179,120),(167,121),
                   (151,126),(135,122),(127,116),
                   (120,111),(120,97),(127,91)], DARK, INK, 2.4)
    # Copper collar, visible dark interior, bright annular field aperture.
    c.oval((137,104), 10, 23, GOLD_D, INK, 2)
    c.oval((133,104), 7, 20, GOLD, INK, 1.4)
    c.oval((130,104), 5.6, 16.7, '#365669', INK, 1.2)
    c.oval((129,104), 3.3, 13.4, '#81c8d5', '#c5eee6', 1.25)
    stroke_curve(c, [(137,85),(140,93),(140,113),(137,122)], GOLD_L, 1.3)
    for y in (91,117):
        c.box((154,y), 9, 3, GOLD_D, INK, .9, r=1.5)
        c.line([(149,y-1),(161,y-1)], GOLD_L, 1)
    c.oval((125,104), 6, 8, '#364e62', INK, 1.5)
    c.oval((122,104), 3, 5, CYAN, None)


HULL_OUTLINE = [(151,92),(163,84),(171,62),(191,53),
             (215,39),(252,46),(275,64),
             (292,77),(304,93),(319,105),
             (304,111),(293,124),(277,137),
             (254,156),(222,161),(195,147),
             (178,139),(169,123),(151,116),
             (144,111),(144,96),(151,92)]


def _hull(c):
    # A seed/teardrop pressure vessel with an extended pointed bow,
    # a tall pressure shell and a distinct lower equipment keel.
    draw_curve(c, HULL_OUTLINE, IVORY, INK, 2.7)
    # Lower equipment keel is blue-black enamel, edged by a thick brass lip.
    draw_curve(c, [(148,110),(176,119),(202,130),(227,130),
                   (265,132),(291,116),(319,105),
                   (304,111),(293,124),(277,137),
                   (254,156),(222,161),(195,147),
                   (178,139),(169,123),(151,116),
                   (148,114),(147,112),(148,110)], '#4a5970', INK, 1.4)
    draw_curve(c, [(180,132),(198,142),(229,147),(249,143),
                   (263,141),(276,136),(286,130),
                   (273,142),(256,151),(239,153),
                   (219,157),(196,144),(180,132)], '#29374e', None)
    stroke_curve(c, [(150,110),(176,119),(202,130),(227,130),
                     (265,132),(291,116),(316,106)], INK, 4.4)
    stroke_curve(c, [(150,110),(176,119),(202,130),(227,130),
                     (265,132),(291,116),(316,106)], GOLD, 2.5)
    stroke_curve(c, [(154,110),(177,118),(203,128),(227,128),
                     (264,130),(290,115),(314,106)], GOLD_L, .9)
    # Porcelain upper lip and an ivory highlight along the curved pressure shell.
    stroke_curve(c, [(153,92),(163,84),(171,62),(191,53),
                     (215,39),(252,46),(275,64),
                     (292,77),(304,93),(316,103)], LIGHT, 2.0)


def _shell_panels(c):
    # Opaque ceramic plating. Broad faceted values communicate curvature,
    # not transparent glass; no cabin furniture or sightlines are drawn.
    draw_curve(c, [(165,94),(177,74),(185,63),(205,58),
                   (229,50),(253,55),(273,71),
                   (285,80),(295,94),(303,103),
                   (272,110),(254,114),(224,114),
                   (201,114),(185,109),(166,103),
                   (162,100),(163,96),(165,94)], '#b5a483', INK, 1.7)
    draw_curve(c, [(171,94),(183,76),(190,67),(207,62),
                   (230,55),(252,60),(269,74),
                   (281,83),(290,93),(297,101),
                   (270,108),(253,110),(224,110),
                   (203,110),(186,106),(171,100),
                   (168,99),(168,97),(171,94)], '#e4d7b8', GOLD_L, 1.15)
    # Enamel side panels wrap around the raised boarding collar.
    draw_curve(c, [(173,94),(181,83),(193,68),(207,64),
                   (203,75),(202,92),(205,106),
                   (194,106),(181,101),(173,97),
                   (172,96),(172,95),(173,94)], '#779996', INK, 1.05)
    draw_curve(c, [(261,66),(273,72),(287,85),(296,100),
                   (285,103),(271,106),(262,107),
                   (265,94),(264,78),(261,66)], '#779996', INK, 1.05)
    draw_curve(c, [(178,90),(187,77),(195,71),(203,68),
                   (201,74),(201,77),(200,80),
                   (191,81),(185,87),(178,90)], '#b5cbb9', None)
    draw_curve(c, [(265,70),(275,77),(285,87),(290,93),
                   (282,89),(276,84),(267,81),
                   (267,77),(266,73),(265,70)], '#b5cbb9', None)
    # Thin curved panel joints and a pair of short recessed sensor slits.
    stroke_curve(c, [(206,63),(203,76),(202,95),(206,107)], GOLD_D, .9)
    stroke_curve(c, [(261,66),(265,79),(265,94),(262,108)], GOLD_D, .9)
    for x, y in ((187,101),(278,99)):
        c.box((x,y),4.2,1.5,'#465d68',INK,.6,r=1.2,angle=0)
        c.line([(x-2.8,y),(x+2.8,y)],'#bce3df',.75)
    # Golden Record homage is embossed on the exterior, not a second door.
    c.disk((190,88),8.5,'#40535a',INK,1.0)
    c.disk((190,88),7.2,GOLD,INK,.65)
    c.disk((190,88),5.3,None,GOLD_L,.7)
    c.disk((190,88),3.3,None,GOLD_D,.65)
    c.disk((190,88),1.25,GOLD_D,None)
    c.line([(190,81),(193,82)],LIGHT,.85)


def _hatch_frame(c):
    # A prominent upright hatch, recessed into the side of the pressure hull.
    # The opening is a nontransparent magical threshold even when unsealed.
    c.box(HATCH_CENTER,23,34,'#8a6a47',INK,2.1,r=18)
    c.box(HATCH_CENTER,20.5,31.5,GOLD,INK,1.05,r=16.5)
    c.box(HATCH_CENTER,18.4,29.2,'#182b40',INK,1.0,r=14.5)
    c.box(HATCH_CENTER,16.7,27.5,'#142339','#84c6cf',1.25,r=13)
    # An opaque, quiet threshold (no perspective on the room beyond).
    c.oval((234,91),10,18,'#203a51',None)
    c.oval((234,91),7.5,15,'#17273c',None)
    draw_star(c,(234,89),3.1,'#b9e5e8',None,points=4)
    c.disk((229,101),.9,'#81c8d5',None)
    c.disk((238,80),.75,STAR_WHITE,None)
    # Raised sill and a pair of illuminated hatch indicators.
    c.box((234,124),17.8,2.8,'#8f704d',INK,1.05,r=2)
    c.line([(219,122.6),(249,122.6)],GOLD_L,1.1)
    for x in (212.5,255.5):
        c.disk((x,91),2.1,INK,None)
        c.disk((x,91),1.3,CYAN,None)


def _hatch_leaf(c, left):
    # Two pressure leaves on independent tracks. Fold inward about their
    # outer hinges by compressing their projected width; never show the room.
    sign = -1 if left else 1
    def pt(x,y):
        return (234+sign*x,y)
    outline = [pt(0,62),pt(11,62),pt(18,68),pt(18,77),
               pt(18,87),pt(18,99),pt(18,105),
               pt(18,114),pt(11,120),pt(0,120),
               pt(0,103),pt(0,79),pt(0,62)]
    draw_curve(c,outline,'#415d70' if left else '#527285',INK,1.15)
    inset = [pt(2.5,65.5),pt(10,65.5),pt(15.3,70),pt(15.3,77),
             pt(15.3,87),pt(15.3,99),pt(15.3,105),
             pt(15.3,112),pt(10,116.5),pt(2.5,116.5),
             pt(2.5,102),pt(2.5,80),pt(2.5,65.5)]
    draw_curve(c,inset,'#6e9297' if left else '#91aca8',None)
    stroke_curve(c,[pt(3,66),pt(11,67),pt(15,71),pt(15,77)],'#d5dfc6',1.05)
    c.line([pt(3,112),pt(12,112)],'#365363',1.0)
    # Opposing central locking tabs form a clear seam and latch.
    c.box(pt(3.5,91),2,5.2,GOLD_D,INK,.8,r=1)
    c.line([pt(3.5,87.5),pt(3.5,94.5)],GOLD_L,1.1)


def _hatch_left(c):
    _hatch_leaf(c, True)


def _hatch_right(c):
    _hatch_leaf(c, False)


def _trim(c):
    # Shell shoulder and forward paneling, an enamel highlight and a
    # delicate seam show the curvature of the enclosure.
    stroke_curve(c, [(151,96),(159,90),(167,78),(178,66)], '#c3b49b', 1.1)
    stroke_curve(c, [(249,48),(269,56),(287,76),(299,91)], '#fff5da', 1.1)
    c.line([(301,96),(306,101),(313,104)], '#a68d65', 1)
    c.line([(291,112),(298,110),(303,107)], '#e9c68a', 1.1)
    # Swept ventral fins, formed like the two sides of a seed husk.
    draw_curve(c, [(191,125),(212,129),(244,134),(285,115),
                   (275,127),(263,142),(244,147),
                   (226,148),(206,137),(191,125)], '#6b9692', INK, 1.6)
    draw_curve(c, [(197,127),(225,136),(254,135),(278,121),
                   (264,133),(250,139),(236,141),
                   (221,141),(206,133),(197,127)], '#a2c6b2', None)
    stroke_curve(c, [(197,127),(224,140),(254,139),(279,121)], GOLD_L, 1.3)
    # A swept maneuvering nacelle under the cabin: the main pappus is
    # magical, but the little thruster makes the object read as a spaceship.
    draw_curve(c, [(164,119),(180,119),(205,130),(226,136),
                   (212,146),(192,149),(177,139),
                   (170,134),(161,132),(157,127),
                   (157,124),(160,121),(164,119)], '#38495d', INK, 2)
    draw_curve(c, [(164,121),(182,121),(202,132),(218,136),
                   (204,139),(190,137),(175,131),
                   (168,129),(164,126),(164,121)], '#c2a46c', INK, .9)
    stroke_curve(c, [(166,121),(182,122),(202,131),(214,135)], GOLD_L, 1.25)
    c.oval((161,126),4.7,7.2,GOLD_D,INK,1.2,angle=-18)
    c.oval((159,126),3,5.6,'#79ccd5',INK,.7,angle=-18)
    c.oval((158.5,125.7),1.3,3.4,'#e3fbef',None,angle=-18)
    for x,y in ((177,128),(184,131),(191,134)):
        c.line([(x,y-1.4),(x-1.0,y+1.1)],INK,1.1)
    # Small articulated shutters in the keel and a bright bow sensor.
    for i in range(3):
        x=226+i*8
        y=149-1.0*i
        c.box((x,y),2.7,1.3,'#89bfc6',INK,.7,r=.6,angle=22-6*i)
    c.disk((307,104),2.6,GOLD,INK,.85)
    c.disk((307,104),1.35,LIGHT,None)


def _field_light(c):
    c.oval((129,104), 2.6, 12.2, PALE_BLUE_HI, None)
    c.oval((129,104), 1.2, 8.8, STAR_WHITE, None)
    c.disk((122,104),2.4,STAR_WHITE,None)

def _spell_ring(c):
    # An armillary-like guide, in Carl's orbital VFX language.
    c.oval(CENTER, 94, 58, None, PALE_BLUE, 1.4, angle=-12)
    c.oval(CENTER, 87, 38, None, PALE_BLUE_HI, .7, angle=24)
    for x,y in ((-91,19),(91,-19)):
        draw_star(c, (CENTER[0]+x,CENTER[1]+y), 4., STAR_GOLD, None)


def _constellation(c):
    # The spacecraft is mapped out as a celestial diagram before it
    # becomes a physical pressure vessel. The outline is shared.
    stroke_curve(c, HULL_OUTLINE, PALE_BLUE, 1.7)
    for x,y in HULL_OUTLINE[::3][:-1]:
        draw_star(c,(x,y),3.,STAR_GOLD,None)
        c.disk((x,y),1.25,STAR_WHITE,None)
    for x,y in ((191,53),(275,64),(277,137),(195,147)):
        c.line([(x,y),CENTER],(119,192,218,110),.8)


def _mote(c):
    draw_star(c, CENTER, 4.3, STAR_GOLD, None, points=4)
    draw_star(c, CENTER, 2.7, STAR_WHITE, None, points=4)


@lru_cache(maxsize=16)
def _part(name):
    drawer, pivot = {
        'pappus_far': (_pappus_far, HUB), 'pappus_near': (_pappus_near, HUB),
        'drive': (_drive, HUB), 'hull': (_hull, CENTER),
        'shell_panels': (_shell_panels, CENTER), 'trim': (_trim, CENTER),
        'hatch_frame': (_hatch_frame, HATCH_CENTER),
        'hatch_left': (_hatch_left, HATCH_LEFT),
        'hatch_right': (_hatch_right, HATCH_RIGHT),
        'field_light': (_field_light, HUB), 'constellation': (_constellation,CENTER),
        'mote': (_mote, CENTER), 'spell_ring': (_spell_ring, CENTER),
    }[name]
    c = Canvas(FRAME_SIZE, S)
    drawer(c)
    box = c.image.getbbox()
    assert box is not None
    x0, y0, x1, y1 = box
    # Keep complete supersample blocks and a filter margin.
    x0, y0 = (x0//S-2)*S, (y0//S-2)*S
    x1, y1 = (math.ceil(x1/S)+2)*S, (math.ceil(y1/S)+2)*S
    return c.image.crop((x0,y0,x1,y1)), (pivot[0]*S-x0,pivot[1]*S-y0)


def render_frame(row, index, count):
    if row not in {name for name, _, _ in ROWS}:
        raise ValueError(row)
    p = frame_phase(index, count, row in LOOPS)
    q = 1-p if row == 'dismiss' else p
    reveal = row in {'summon', 'dismiss'}
    boarding = row in {'hatch_open', 'hatch_close'}
    opening = smoothstep_between(.08,.92,1-p if row == 'hatch_close' else p) if boarding else 0.
    hull = smoothstep_between(.22,.59,q) if reveal else 1.
    drive = smoothstep_between(.20,.52,q) if reveal else 1.
    shell = smoothstep_between(.36,.71,q) if reveal else 1.
    trim = smoothstep_between(.49,.78,q) if reveal else 1.
    array = smoothstep_between(.50,.96,q) if reveal else 1.
    array_far = smoothstep_between(.45,.90,q) if reveal else 1.
    bob = 0. if reveal or boarding else 1.8*math.sin(math.tau*p)
    fan = (.25+.75*array) if reveal else (
        .83 if row == 'flight' else 1.) + (0. if boarding else .035*math.sin(math.tau*p))
    frame = Image.new('RGBA', (FRAME_SIZE[0]*S,FRAME_SIZE[1]*S))

    def place(name, at, opacity=1., sx=1., sy=1., track=None):
        if opacity <= 0:
            return
        img,pivot = _part(name)
        rigdoc.blit_rotated(frame,img,pivot,(at[0]*S,(at[1]+bob)*S),0.,
                           opacity=round(opacity,4),scale_x=round(sx,4),scale_y=round(sy,4),
                           part_name=track or name,resample_local=True)

    # Keep the pressure vessel and drive socket aligned as the seed
    # grows. Each layer resolves at its own authored time on that frame.
    scale = .50+.50*smoothstep_between(.12,.67,q) if reveal else 1.
    hub = (CENTER[0]+(HUB[0]-CENTER[0])*scale,CENTER[1])
    if reveal and 0. < q < 1.:
        ring = math.sin(math.pi*q)**2
        ring_scale = .72+.28*smoothstep_between(0.,.60,q)
        place('spell_ring',CENTER,.82*ring,ring_scale,ring_scale)
        diagram = smoothstep_between(.02,.20,q)*(1.-smoothstep_between(.41,.66,q))
        place('constellation',CENTER,diagram,scale,scale)
    # Both halves are mounted to the same axle; the far half opens first.
    far_fan = (.25+.75*array_far) if reveal else fan
    reach = (.28+.72*array) if reveal else (1.06 if row=='flight' else 1.)
    far_reach = (.28+.72*array_far) if reveal else reach
    place('pappus_far',hub,array_far,scale*far_reach,scale*far_fan)
    place('pappus_near',hub,array,scale*reach,scale*fan)
    place('drive',hub,drive,scale,scale)
    place('hull',CENTER,hull,scale,scale)
    place('shell_panels',CENTER,shell,scale,scale)
    place('trim',CENTER,trim,scale,scale)

    def hull_point(p):
        return (CENTER[0]+(p[0]-CENTER[0])*scale,
                CENTER[1]+(p[1]-CENTER[1])*scale)

    # Hatch hardware is tied to the pressure shell during summoning. Its
    # opening is an independent visual clip, never an automatic room entry.
    place('hatch_frame',hull_point(HATCH_CENTER),shell,scale,scale)
    folded = 1.-.85*opening
    place('hatch_left',hull_point(HATCH_LEFT),shell,scale*folded,scale)
    place('hatch_right',hull_point(HATCH_RIGHT),shell,scale*folded,scale)
    power = 1. if reveal or boarding else (.76+.24*math.cos(math.tau*p))
    place('field_light',hub,drive*power,scale,scale*(1.20 if row=='flight' else 1.))
    if reveal and 0. < q < 1.:
        # Sparse stellar points gather and disappear as the solid parts form.
        envelope = math.sin(math.pi*q)
        for i in range(9):
            angle = math.tau*i/9 + .5*q
            r = 12+90*(1-q)
            at = (CENTER[0]+r*math.cos(angle),CENTER[1]+.66*r*math.sin(angle))
            place('mote',at,envelope*(.7+.3*(i%2)),.65+.35*(i%3)/2,
                  .65+.35*(i%3)/2,track=f'mote_{i}')
    if q == 0. and reveal:
        # Record the empty endpoint through the standard part seam.
        rigdoc.composite_canvas(frame,Image.new('RGBA',(1,1)))
    return rigdoc.downsampled_canvas(frame,FRAME_SIZE,Image.Resampling.LANCZOS)


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform = {}
    outputs = build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        parts=True,pose_bodies='authored',frame_transform_out=transform,
        row_looping={name:name in LOOPS for name,_,_ in ROWS},tween_rows=TWEEN_ROWS)
    parts = publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
                                tween_rows=TWEEN_ROWS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)]+list(parts.values())


def render_canonical(out_dir, **opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,out_dir,auto_crop=False)
