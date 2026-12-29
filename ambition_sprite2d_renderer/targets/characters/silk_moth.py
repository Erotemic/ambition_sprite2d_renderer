"""Silk Road moth. Four wing surfaces with a shared thorax and six legs.

Wing camber changes during the stroke. Local wing surfaces can change
raster; the body, antennae and legs use reusable part placements.
The gameplay system owns flight and the dive's world-space movement.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.rig import (
    add, sub, rotate_point, direction_degrees, frame_phase, smoothstep,
)
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ...core.slash_envelope import convex_hull
from ._appliance_art import projection
from . import _history_cast_kit as H

TARGET_NAME = 'silk_moth'
FRAME_SIZE = (128, 128)
CENTER = (64., 60.)
BODY_BOX = (42, 43, 86, 77)
SIDE_YAW = 24.
TURN_YAWS = (156., 139.5, 123., 106.5, 90., 73.5, 57., 40.5, 24.)
RAM_FRAMES = 9
RAM_CONTACT = (3, 4)
BASE_ROWS = [('idle', 12, 70), ('walk', 16, 45), ('notice', 4, 110),
             ('brain_windup', 8, 45), ('attack_side', RAM_FRAMES, 65), ('hit', 6, 45),
             ('death', 12, 55), ('turnaround', len(TURN_YAWS), 55)]
MIRROR_OF = {name + '~mirrored': name for name, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(name+'~mirrored', n, ms) for name, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'brain_windup'}
TWEENS = [name for name, _, _ in ROWS if MIRROR_OF.get(name, name) != 'turnaround']

INK = '#59463c'
FUR = '#fff1d7'
FUR_L = '#fff8e8'
FUR_M = '#e9d7b7'
FUR_D = '#bba48b'
WING = '#f3e7d0'
WING_L = '#fff6e0'
WING_D = '#d1bea5'
BAND = '#bc987b'
VEIN = '#d6bda0'
EYE = '#31252c'
EYE_L = '#765c5b'
ANTENNA = '#a17a50'
ANTENNA_L = '#d1ac77'
LEG = '#9e8066'

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, 'Silk Moth', 'Flyer', 'Small', 'Light', 'Float',
    ['moth', 'floating', 'silk', 'feathered_antennae'],
    'A big pale moth of the Silk Road in the History dimension: a furry cream body, hooked wings and feathered '
    'antennae. It flutters, then dives at you nose first; at its death it wraps itself in silk.', 'silk',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}


@dataclass(frozen=True)
class Pose:
    phase: float = 0.
    flap: float = 18.
    sweep: float = 0.
    flex: float = 0.
    bob: float = 0.
    pitch: float = 0.
    recoil: float = 0.
    tuck: float = .2
    antenna: float = 0.
    blink: bool = False
    notice: float = 0.
    dust: float = 0.
    wrap: float = 0.
    drop: float = 0.
    fade: float = 1.


def pose(row, i, n):
    t = frame_phase(i, n, row in LOOPS)
    q = math.tau*t
    if row in ('idle', 'walk'):
        fast = row == 'walk'
        b = q*(2 if fast else 1)
        # The wing bends back on recovery, then extends on the power stroke.
        return Pose(phase=b, flap=18+57*math.sin(b), sweep=.12+.09*math.cos(b),
                    flex=13*math.cos(b), bob=2.2*math.sin(b-.5),
                    pitch=(7 if fast else 0)+3*math.cos(b), tuck=.45 if fast else .18,
                    antenna=.12*math.sin(b-.8))
    if row == 'turnaround':
        return Pose(flap=37, flex=4, tuck=.23)
    if row == 'notice':
        u = smoothstep(t/.65)
        return Pose(flap=18+39*u, bob=-3*u, antenna=.8*u, notice=u, tuck=.08)
    if row == 'brain_windup':
        return Pose(phase=q, flap=69+6*math.sin(2*q), sweep=.08, flex=7*math.cos(2*q),
                    bob=-1.4+math.sin(q), pitch=-24, recoil=-3, tuck=.6, antenna=.3)
    if row == 'attack_side':
        e = math.sin(math.pi*t)
        return Pose(flap=63-94*e, sweep=.12+.88*e, flex=-13*e,
                    pitch=-13+43*e, bob=7*e, recoil=10*e, tuck=.95*e,
                    antenna=-.9*e, dust=.65*e)
    if row == 'hit':
        e = math.sin(math.pi*t)
        return Pose(flap=18-53*e, flex=19*e, pitch=-22*e, recoil=-6*e,
                    antenna=-.55*e, blink=e>.3, dust=e, tuck=.5*e)
    if row == 'death':
        wrap = smoothstep(t/.52)
        fall = smoothstep((t-.40)/.60)
        return Pose(flap=40-55*wrap, sweep=.86*wrap, flex=9*wrap, pitch=62*fall,
                    tuck=wrap, antenna=-wrap, blink=True, wrap=wrap, drop=40*fall,
                    fade=1-smoothstep((t-.76)/.24))
    raise ValueError(row)


def project_body(p, yaw):
    """Return an object-space point in frame coordinates. Y increases down."""
    P = projection(yaw)
    origin = add(CENTER, (p.recoil*math.cos(math.radians(yaw)), p.bob+p.drop))
    def project(x, z, y):
        x, y = rotate_point((x, y), p.pitch)
        return add(origin, P(x, z, y))
    return project


def wing_point(u, v, side, flap, sweep, flex):
    """Map span/chord coordinates into a hinged, slightly curved surface.

    Keep the root at zero. Bend only the distal span, not the whole wing.
    """
    a = math.radians(flap)
    b = math.radians(flap+flex)
    base = min(u, 17.)
    tip = max(0., u-base)
    # Twist the chord about the span during recovery. This presents a
    # broad wing face to the front view instead of a permanent edge.
    twist = math.radians(24. + .55*flex - 10.*sweep)
    chord = v*math.cos(twist)
    span = base*math.cos(a)+tip*math.cos(b) + v*math.sin(twist)*math.sin(a)
    y = -(base*math.sin(a)+tip*math.sin(b)) + v*math.sin(twist)*math.cos(a)
    # Sweep is a rotation, not a shear or a change in wing length.
    s = math.radians(65.*sweep)
    return chord*math.cos(s)-span*math.sin(s), side*(span*math.cos(s)+chord*math.sin(s)), y


# Span/chord coordinates of the hooked forewing and broad hindwing.
FORE = ((0, 0), (5, 6), (14, 10), (24, 11), (33, 8), (35, 4),
        (31, 3), (31, -1), (26, -7), (16, -10), (7, -8), (0, -3))
HIND = ((0, 0), (8, 3), (19, 1), (25, -5), (25, -10), (20, -15),
        (12, -17), (5, -13), (0, -4))


def draw_wing(c, p, yaw, side, hind, far, P):
    name = f'wing_{side:+d}_{"hind" if hind else "fore"}'
    root = (-4.8 if hind else 0.8, 4.4*side, -4.5)
    # The hindwing follows the forewing with a small phase delay.
    flap = p.flap + (7*math.cos(p.phase-.5)-9 if hind else 0)
    flap += side*2.5*math.cos(p.phase+.3)
    sweep = p.sweep + (.12 if hind else 0)
    flex = p.flex*(.7 if hind else 1.)
    at = P(*root)
    def wp(uv):
        return sub(P(*[r+v for r,v in zip(root, wing_point(*uv, side, flap, sweep, flex))]), at)
    def path(points, closed=True):
        return [wp(q) for q in catmull_rom_path(points, closed=closed, steps=7)]
    # Project the continuous surface in the local raster; the thorax and
    # hinge placement remain separate runtime tracks. Do not stretch veins
    # independently of the membrane.
    shape = HIND if hind else FORE
    fill = ('#d6c6b0' if far else '#e3d4ba') if hind else ('#dfcfb8' if far else WING)
    key = ('wing', yaw, side, hind, round(flap, 5), round(sweep, 5), round(flex, 5), p.pitch, far)
    with c.part(name, at=at, key=key, parent='thorax'):
        if c.cached:
            return
        c.poly(path(shape), fill, INK, 1.15)
        if hind:
            c.poly(path([(2,-3),(9,-6),(18,-10),(22,-12),(19,-14),(12,-15),(5,-11)]),
                   '#cbb597' if far else '#d4bea0', None)
            c.line(path([(1,-2),(10,-4),(18,-7),(23,-9)],False), VEIN, .8)
            c.line(path([(3,-3),(10,-10),(15,-14)],False), VEIN,.65)
        else:
            c.poly(path([(2,1),(9,5),(18,8),(26,9),(31,7),(26,4),(15,1),(7,-2)]),
                   '#ece0c9' if far else WING_L, None)
            # Two broken, soft brown transverse markings in wing space.
            c.poly(path([(10,7),(13,8),(16,3),(17,-1),(15,-5),(13,-8),
                         (10,-7),(12,-2),(12,2)]), '#c4aa8c' if far else BAND, None)
            c.poly(path([(23,10),(26,10),(28,5),(27,0),(24,-5),(22,-6),
                         (24,-1),(25,3)]), '#c4aa8c' if far else '#bfa084', None)
            c.line(path([(1,0),(10,1),(20,4),(31,5)], False), VEIN, .7)
            c.line(path([(3,-1),(12,-3),(21,-4),(27,-5)], False), VEIN, .7)
            c.line(path([(14,1),(20,6),(25,9)], False), VEIN, .65)
            c.line(path([(31,7),(34,4),(31,3)], False), '#9f7d63', .9)


def furry_outline(rx, ry, n, amount):
    """A rounded silhouette with small, irregular locks of fur."""
    return [(rx*math.cos(a)*(1+amount*math.sin(2.4*j+.7)),
             ry*math.sin(a)*(1+amount*math.sin(2.4*j+.7)))
            for j in range(n) for a in (math.tau*j/n,)]


def draw_body(c, p, yaw, P):
    co = abs(math.cos(math.radians(yaw)))
    si = abs(math.sin(math.radians(yaw)))
    direction = direction_degrees(P(-1,0,0), P(1,0,0))
    # Length and thickness are the longitudinal and lateral projections.
    w = math.hypot(12.8*co, 7.2*si)
    angle = (direction+90)%180-90 if co>.3 else 0
    with c.part('abdomen', at=P(-12.,0,1.4), degrees=angle,
                key=('abdomen', yaw), parent='thorax'):
        if not c.cached:
            c.spline_polygon(furry_outline(w,7.9,32,.055), FUR_M, INK, 1.35, steps=3)
            c.spline_polygon([(-w*.91,-.1),(-w*.73,-4.6),(-w*.2,-6.6),
                              (w*.64,-5.8),(w*.87,-2.7),(w*.4,1.6),(-w*.55,3.3)], FUR, None, 0, steps=6)
            for f in (-.57,-.23,.14,.52):
                h = 6.3*math.sqrt(1-f*f)
                c.spline_line([(f*w,-h),(f*w-.9,-h*.23),(f*w-.5,h*.48),(f*w+1,h)], FUR_D, .75, steps=5)
            c.spline_line([(-w*.76,4),(-w*.38,6.2),(w*.34,6.5)], FUR_D,1.,steps=6)
    with c.part('thorax', at=P(0,0,0), degrees=angle, key=('thorax', yaw)):
        if not c.cached:
            w = math.hypot(9.2*co, 9.4*si)
            c.spline_polygon(furry_outline(w,9.4,30,.105), FUR_M, INK, 1.25, steps=3)
            c.spline_polygon([(-w*.85,-1),(-w*.64,-5.8),(-w*.12,-8.1),
                              (w*.54,-6.9),(w*.86,-3.2),(w*.5,2.5),(0,4.4),(-w*.68,2.7)], FUR, None,0,steps=6)
            for x,y in [(-5,-4),(-1,-5),(3,-4),(-5,1),(1,1)]:
                c.spline_line([(x-1.8,y+1.1),(x,y-1.4),(x+1.6,y+.3)], FUR_L, .85, steps=4)


def draw_head(c,p,yaw,P):
    co = math.cos(math.radians(yaw)); si = math.sin(math.radians(yaw))
    at = P(11.4,0,-1.2)
    with c.part('head', at=at, key=('head',yaw,p.pitch,p.blink,p.notice>.45), parent='thorax'):
        if c.cached:
            return
        c.spline_polygon(furry_outline(7.1+1.3*abs(si),7.1,26,.075), FUR, INK, 1.3, steps=3)
        c.spline_polygon([(-5,-3),(-2,-6.1),(2,-5.8),(5,-3.3),(3.6,-.3),(-2.8,1.5)],FUR_L,None,0,steps=5)
        far = -1 if co>=0 else 1
        for side in (far,-far):
            # The far eye turns into view on the three-quarter pose.
            if side==far and abs(si)<.64:
                continue
            eye = sub(P(14.9,side*4.7,-1.75),at)
            rx = (2.15+1.45*(abs(si) if side==far else 1.))
            ry = 3.65 + .3*(p.notice>.45)
            if p.blink:
                c.spline_line([(eye[0]-rx,eye[1]),eye,(eye[0]+rx,eye[1]-.45)],EYE,1.35,steps=5)
            else:
                c.oval(eye, rx, ry, EYE, INK,.85, angle=10*side*si)
                c.oval(add(eye,(-.7,-.85)),rx*.47,ry*.55,EYE_L,None)
                c.disk(add(eye,(-.9,-1.3)),1.05,'#fff7de',None)
                c.disk(add(eye,(.85,.8)),.38,'#e7c5a5',None)
        mouth=sub(P(17.1,0,2.8),at)
        c.spline_line([add(mouth,(-1.2,-.4)),add(mouth,(-.15,.5)),add(mouth,(1.1,-.4))],INK,.8,steps=4)


def ram_hitbox():
    frames = [{} for _ in range(RAM_FRAMES)]
    for i in RAM_CONTACT:
        project = project_body(pose('attack_side', i, RAM_FRAMES), SIDE_YAW)
        x, y = project(11.4, 0, -1.2)
        frames[i] = {'poly': [(x + 7.5*math.cos(a), y + 7.1*math.sin(a))
                              for a in (math.tau*j/12 for j in range(12))]}
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame.get('poly', []))}


def draw_antenna(c,p,yaw,side,P,far):
    root=P(11.8,side*3.3,-6.3)
    tip=P(15.5+5*p.antenna,side*(12.8+1.4*p.antenna),-25.-1.1*p.antenna)
    length=max(.2,math.dist(root,tip))
    a=direction_degrees(root,tip)-90
    with c.part(f'antenna_{side:+d}', at=root, degrees=a, scale_y=length/19.,
                key=('antenna',far), parent='head'):
        if c.cached:
            return
        # Local +y is along the shaft. Each barb is swept toward the base.
        shade='#7e573b' if far else '#9a6944'
        shaft=[(0,0),(-.6,5),(-.35,11),(1,19)]
        c.spline_line(shaft,INK,1.6,steps=6)
        c.spline_line(shaft,shade,.85,steps=6)
        for j in range(2,10):
            y=j*1.75
            w=3.65*math.sin(math.pi*j/11)+.55
            x=-.6+.004*(y-6)**2
            for s in (-1,1):
                c.spline_line([(x,y),(x+s*w*.64,y-.9),(x+s*w,y-2.2)],shade,1.05,steps=4)
                if not far:
                    c.line([(x+s*w*.65,y-.9),(x+s*w*.95,y-2.0)],ANTENNA_L,.55)


def draw_leg(c,p,side,i,P,far):
    x=(-4.,0.,4.2)[i]
    root=(x,4.4)
    swing=.7*math.sin(p.phase+i*.8+side*.4)
    target=(x+(i-1)*3.8+2.8*p.tuck, 12.1-3.8*p.tuck+swing)
    knee,foot=two_bone_ik_points(root,target,5.,5.6,bend=1 if i==2 else -1)
    a,b,d=[P(q[0],side*(5.5+j*1.3),q[1]) for j,q in enumerate((root,knee,foot))]
    label=f'leg_{side:+d}_{i}'
    for name,start,end,width,parent in ((label+'_upper',a,b,1.9,'thorax'),
                                        (label+'_lower',b,d,1.45,label+'_upper')):
        with c.part(name,at=start,degrees=direction_degrees(start,end)-90,
                    scale_y=max(.05,math.dist(start,end)/6),key=('leg',width,far),parent=parent):
            if not c.cached:
                c.line([(0,0),(0,6)],INK,width+.65)
                c.line([(0,0),(0,6)],'#a48c76' if far else LEG,width)
    with c.part(label+'_foot',at=d,degrees=direction_degrees(b,d)-90,key=('foot',far),parent=label+'_lower'):
        if not c.cached:
            c.spline_line([(0,-1),(0,1.3),(1.5,2.6)],INK,1.,steps=4)


def draw_cocoon(c,p,P):
    if p.wrap <= .001:
        return
    at=P(-3.,0,.6)
    angle=direction_degrees(P(-1,0,0),P(1,0,0))
    u=p.wrap
    with c.part('cocoon',at=at,degrees=angle,key=('cocoon',round(u,5))):
        if c.cached:
            return
        # Silk bands close from the abdomen toward the head. The completed
        # cocoon is a single rigid local part during the drop.
        left=-23.; right=-23.+43*u
        rx=(right-left)/2; mid=left+rx; ry=10.8
        c.oval((mid,0),rx,ry,'#e8dcc6',INK,1.15)
        c.oval((mid-.9,-2.1),max(.2,rx*.85),ry*.65,'#fff5e0',None)
        for j in range(1,12):
            x=left+(right-left)*j/12
            h=ry*math.sqrt(max(0,1-((x-mid)/max(rx,.01))**2))
            c.spline_line([(x-1.4,-h*.92),(x+.5,-h*.24),(x+1.2,h*.88)],FUR_D,.7,steps=5)
        if u>.9:
            c.spline_line([(-19,0),(-22,-3),(-25,-1),(-26,-6)],'#f3e5ce',1.2,steps=5)


def draw_dust(c,p,P):
    if p.dust<=.001:
        return
    for j in range(8):
        a=j*2.399963
        r=(8+12*p.dust)*(1+.18*math.sin(j*4))
        at=P(-12-6*p.dust+r*.62*math.cos(a),0,r*.65*math.sin(a))
        color=(239,223,191,round(165*p.dust*(.65+.35*math.sin(j*1.8)**2)))
        with c.part(f'scale_dust_{j}',at=at,key=('dust',color,j%2)):
            if not c.cached:
                c.oval((0,0),1.4+j%2*.45,.85+j%2*.3,color,None,angle=j*27)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.contour=CARTOON
    P=project_body(p,yaw)
    far=-1 if math.cos(math.radians(yaw))>=0 else 1
    near=-far
    draw_dust(c,p,P)
    if p.wrap<.995:
        # Keep anatomical side identities through the turn. Paint the far
        # wing pair behind the body and the near pair behind the face.
        for hind in (True,False):
            draw_wing(c,p,yaw,far,hind,True,P)
        for i in range(3):
            draw_leg(c,p,far,i,P,True)
        draw_body(c,p,yaw,P)
        for i in range(3):
            draw_leg(c,p,near,i,P,False)
        for hind in (True,False):
            draw_wing(c,p,yaw,near,hind,False,P)
        draw_head(c,p,yaw,P)
        if p.wrap<.74:
            draw_antenna(c,p,yaw,far,P,True)
            draw_antenna(c,p,yaw,near,P,False)
    draw_cocoon(c,p,P)
    if p.notice>.35:
        with c.part('alarm',at=(P(17,0,-27)[0]+(10 if yaw<90 else -10),10.),key='alarm'):
            if not c.cached:
                c.line([(0,-5),(0,2)],'#ad3b2a',2.1)
                c.disk((0,5),1.2,'#ad3b2a',None)
    frame=c.finish()
    return rigdoc.faded_canvas(frame,p.fade) if p.fade<1 else frame


def _render_frame(row,i,n):
    left=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    if row=='turnaround':
        yaw=TURN_YAWS[n-1-i if left else i]
    else:
        yaw=180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'abdomen':'thorax','head':'thorax'}
for side in (-1,1):
    TRACK_PARENTS[f'antenna_{side:+d}']='head'
    for wing in ('fore','hind'):
        TRACK_PARENTS[f'wing_{side:+d}_{wing}']='thorax'
    for i in range(3):
        name=f'leg_{side:+d}_{i}'
        TRACK_PARENTS.update({name+'_upper':'thorax',name+'_lower':name+'_upper',name+'_foot':name+'_lower'})


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        attack_hitboxes={'attack_side': ram_hitbox()}, frame_transform_out=transforms,
        track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
