"""A living violet ink drop from the Inkfall Caverns.

The crown, cheeks and curling tail form one continuous liquid contour. The
water elemental's shared material transform advects that contour, the reflected
light and the face together. Local glow and splash droplets have independent
tracks; the flying shot belongs to the game's ranged action, not this sprite.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import (add, frame_phase, lerp, rotate_point,
                              smooth_track, smoothstep)
from ...authoring.sheet_build import build_sheet
from ...core.draw import blur_transparent_sprite
from ...core.measure import body_metrics_for_box
from ...core.slash_envelope import convex_hull
from . import _art_cast_kit as K
from ._elemental_enemy_family import Pose as FlowPose, fluid_transform, path, shape, stroke

TARGET_NAME = 'ink_wisp'
FRAME_SIZE = (128, 128)
ORIGIN = (64., 60.)
# The old canonical visible box was (26,16,66,83) in a 96 px frame.
# Translate it with the old drop center (46,42) -> (64,60). Preserve
# the catalog scale and feet anchor without counting the soft glow or splashes.
BODY_BOX = (44, 34, 84, 101)
GROUND = 100.
MELEE_WINDUP, MELEE_ACTIVE, MELEE_RECOVERY = 200, 80, 300
RANGED_WINDUP, RANGED_ACTIVE, RANGED_RECOVERY = 550, 200, 1100
SHOT_FRAME = 4
DT = 20
ROWS = [('idle',24,50), ('walk',24,40), ('notice',12,50),
        ('brain_windup',11,50), ('aim',11,50),
        ('windup',MELEE_WINDUP//DT,DT), ('shoot',RANGED_ACTIVE//DT,DT),
        ('attack_side',(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY)//DT,DT),
        ('hit',12,40), ('death',24,45), ('death_idle',1,200)]
LOOPS = {'idle','walk','notice','brain_windup','aim','death_idle'}

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Ink Wisp', 'Blob', 'Floating', 'Light', 'Float',
    ['ink','floating','glowing'],
    'A drop of living violet ink with white eyes and a curling liquid tail. '
    'It swells with ink before it spits, and falls into a puddle when extinguished.')
ACTOR_METADATA['actions'] = {'default_preset':'ink_wisp_spit'}
ACTOR_METADATA['animation_bindings'].update({
    'action.ranged.primary': {'animation':'shoot','events':[]},
    'action.melee.primary': {'animation':'attack_side','events':[
        {'t':MELEE_WINDUP/(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY),
         'event':'hitbox_active_start','source':'ink_wisp.bite'},
        {'t':(MELEE_WINDUP+MELEE_ACTIVE)/(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY),
         'event':'hitbox_active_end','source':'ink_wisp.bite'}]},
})

EDGE = '#321a50'
DEEP = '#492371'
BASE = '#8048b8'
MIDDLE = '#a05ac9'
LIT = '#c676df'
RIM = '#e389df'
GLINT = '#f8c1eb'
EYE = '#fff3fd'
MOUTH = '#291638'

# A single closed outline, including the negative-space hook of the tail.
# The upper crown points backwards; the lower tip curls back up towards the
# face. There is no separate neck or overlapping tube seam.
START = (-4.,-25.)
# Not `CONTOUR`: `PartScene` reads that name of a module as its outline style.
BODY_PATH = (
    ((-8,-18),(-19,-11),(-19,1)),
    ((-20,10),(-15,16),(-8,18)),
    ((-2,20),(-4,25),(-8,30)),
    ((-13,38),(-6,44),(1,40)),
    ((6,38),(9,31),(7,29)),
    ((6,34),(2,37),(-1,36)),
    ((-4,35),(1,29),(5,25)),
    ((9,21),(10,18),(14,15)),
    ((21,9),(21,0),(17,-7)),
    ((13,-15),(0,-17),(-4,-25)),
)
CONTOUR_POINTS = tuple(path(START,*BODY_PATH))


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    bob: float = 0.
    offset: float = 0.
    tilt: float = 0.
    flow: float = 0.
    charge: float = 0.
    spit: float = 0.
    release: float = 0.
    notice: float = 0.
    blink: float = 0.
    hurt: float = 0.
    death: float = 0.


def melee_pose(ms):
    if ms < MELEE_WINDUP:
        load = smoothstep(ms/140.)
        snap = smoothstep((ms-140.)/60.)
        charge = load*(1-snap)
        return Pose(offset=-3*charge+5*snap,tilt=-9*charge+12*snap,
                    flow=18*snap-8*charge,charge=charge,spit=snap)
    elif ms < MELEE_WINDUP+MELEE_ACTIVE:
        return Pose(offset=5.,tilt=12.,flow=18.,spit=1.)
    else:
        u = 1-smoothstep((ms-MELEE_WINDUP-MELEE_ACTIVE)/MELEE_RECOVERY)
        return Pose(offset=5*u,tilt=12*u,flow=18*u,spit=u)


def pose(row,i,n):
    t = frame_phase(i,n,row in LOOPS)
    cycle = math.tau*t
    if row == 'idle':
        blink = smooth_track(t,[(0,0),(.68,0),(.73,1),(.81,0),(1,0)])
        return Pose(cycle=cycle,bob=2.1*math.sin(cycle),blink=blink)
    elif row == 'walk':
        return Pose(cycle=cycle,bob=1.7*math.sin(cycle),tilt=11.,flow=20.)
    elif row == 'notice':
        return Pose(cycle=cycle,bob=-2.2+.5*math.sin(cycle),tilt=-3.,notice=1.)
    elif row in ('brain_windup','aim'):
        # The brain pins this clip against a global clock; hold the loaded
        # cheeks throughout the loop, rather than restarting a one-shot tell.
        return Pose(cycle=cycle,bob=.6*math.sin(cycle),offset=-2.,tilt=-8.,
                    flow=-7.,charge=.93+.07*math.cos(cycle))
    elif row == 'shoot':
        if i < SHOT_FRAME:
            push = smoothstep(i/SHOT_FRAME)
            return Pose(cycle=cycle, offset=-2+4*push, tilt=-8+5*push,
                        flow=-7+8*push, charge=1-.35*push)
        u = 1-smoothstep((i-SHOT_FRAME)/max(1, n-SHOT_FRAME-1))
        return Pose(cycle=cycle, offset=-3*u, bob=1.2*u, tilt=-10*u,
                    flow=20*u, spit=u, release=1. if i==SHOT_FRAME else 0.)
    elif row in ('windup','attack_side'):
        return melee_pose(i*DT)
    elif row == 'hit':
        u = math.sin(math.pi*t)
        return Pose(cycle=cycle,offset=-4*u,tilt=-15*u,hurt=u,flow=-20*u)
    elif row in ('death','death_idle'):
        return Pose(cycle=cycle,death=1. if row=='death_idle' else t)
    else:
        raise ValueError(row)


def collapse(p):
    return smoothstep((p.death-.10)/.62)


def ink_transform(p):
    """Advect ink in local coordinates, with the flow strongest at the tail.

    The same transform is used for the silhouette, the rim highlights, and
    facial features. Evaluate the shared water flow in its native scale and
    map it back to this much smaller character. Remove its root displacement
    so material motion never moves the authored gameplay anchor.
    """
    c = collapse(p)
    stretch = 1+.22*p.charge+.15*p.hurt-.09*p.notice-.13*p.spit
    height = 1-.16*p.charge-.18*p.hurt+.13*p.notice+.10*p.spit
    sx, sy = stretch*lerp(1.,1.65,c), height*lerp(1.,.085,c)
    scale = 3.3
    flow = fluid_transform(FlowPose(cycle=p.cycle,lean=p.flow),
                           origin=(0.,0.),material='water')
    root = flow(0.,0.)
    def P(x,y):
        dx,dy = flow(x*scale,y*scale)
        weight = (.38+.62*smoothstep((y-6.)/31.))*(1-c)
        return (sx*(x+weight*((dx-root[0])/scale-x)),
                sy*(y+weight*((dy-root[1])/scale-y)))
    return P


def body_placement(p):
    at = add(ORIGIN,(p.offset,p.bob))
    if p.death:
        # Compute actual contact of the deforming contour. Once the tail
        # touches down, compress the ink against the same floor anchor.
        P = ink_transform(p)
        bottom = max(P(*q)[1] for q in CONTOUR_POINTS)+1.
        touch = smoothstep(p.death/.22)
        at = (at[0],lerp(at[1],GROUND-bottom,touch))
    return at


def body(c,p):
    P = ink_transform(p)
    # As the ink spreads, the outline relaxes into an irregular elliptical
    # pool. Draw it into the *same* body raster so there is no separate puddle
    # boundary or a double outline when the tail collapses into it.
    puddle = smoothstep((collapse(p)-.35)/.65)
    if puddle > 0.:
        bottom = max(P(*q)[1] for q in CONTOUR_POINTS)
        # Begin beneath the tail contact and widen as the bulb settles.
        rx = 34.*puddle
        ry = 3.8*puddle
        def Q(x,y):
            return (x*rx,bottom-ry+y*ry)
        shape(c,Q,(-1.,0.),[((-1.02,-.55),(-.76,-.91),(-.28,-.93)),
            ((.12,-1.04),(.61,-.77),(.86,-.51)),
            ((1.10,-.25),(1.09,.48),(.73,.69)),
            ((.23,1.02),(-.08,.82),(-.43,.90)),
            ((-.81,.96),(-1.09,.45),(-1.,0.))],DEEP,EDGE,.85)
    shape(c,P,START,BODY_PATH,BASE,EDGE,1.35)
    # One broad shadow flows from the lower cheek down through the tail.
    shape(c,P,(-18,3),[((-17,13),(-10,14),(-6,18)),
        ((0,21),(-4,26),(-7,31)),((-11,38),(-5,42),(0,39)),
        ((4,37),(6,34),(6.5,32)),((2,39),(-5,40),(-4,35)),
        ((-3,31),(3,25),(6,21)),((11,15),(18,11),(18.4,5)),
        ((19,1),(17,-1),(16,-3)),((15,4),(10,9),(3,10)),
        ((-7,12),(-14,8),(-18,3))],DEEP,None)
    # Colored reflected light on the skin, curved around the bulb rather
    # than a disk pasted across the lower half of the face.
    shape(c,P,(-5,-21),[((-9,-14),(-17,-9),(-17,1)),
        ((-17,5),(-15,8),(-13,9)),((-14,1),(-10,-8),(-4,-11)),
        ((1,-13),(8,-11),(13,-8)),((9,-16),(0,-16),(-5,-21))],MIDDLE,None)
    stroke(c,P,(-5,-21),[((-10,-15),(-16,-10),(-17,-3)),
        ((-18,2),(-17,5),(-15,7))],RIM,1.35)
    stroke(c,P,(-13,-9),[((-11,-12),(-8,-14),(-5,-15))],GLINT,1.6)
    # The small counter-reflection follows the lower rim into the tail.
    stroke(c,P,(15,9),[((12,13),(8,16),(5,18)),
        ((2,22),(-2,27),(-4,30))],LIT,.95)
    stroke(c,P,(-6,34),[((-8,38),(-4,40),(0,38))],MIDDLE,1.1)
    # A tiny drifting specular lobe, bounded to the upper left of the head.
    x=-10.8+.65*math.sin(p.cycle); y=-5.4+.7*math.cos(p.cycle)
    c.poly([P(*q) for q in K.ellipse_points(x,y,1.5,2.25,20)],GLINT,None)


def face(c,p):
    P = ink_transform(p)
    close = max(p.blink,p.hurt,smoothstep((p.death-.03)/.16))
    squint = max(close,p.charge*.47,p.spit*.55)
    for x,y,w,h in ((-3.9,-1.4,3.0,4.5),(7.0,-.7,2.7,4.2)):
        if close>.92:
            stroke(c,P,(x-w,y),[((x-w*.3,y+.65),(x+w*.3,y+.65),(x+w,y))],EYE,1.15)
        else:
            w *= 1+.10*p.notice
            h *= (1+.23*p.notice)*(1-.86*squint)
            # Small ivory eye shapes, without pupils or outlines. Their
            # inward tilt expresses concentration in the attack tell.
            angle = (-1 if x<0 else 1)*p.charge*12
            points = [add((x,y),rotate_point(q,angle)) for q in K.ellipse_points(0,0,w,h,30)]
            c.poly([P(*q) for q in points],EYE,None)
    if p.spit>.035:
        x,y = 8.1+3.9*p.release,8.0
        w,h = 1.6+3.9*p.spit, .9+4.2*p.spit
        points = K.ellipse_points(x,y,w,h,32)
        c.poly([P(*q) for q in points],MOUTH,None)
        stroke(c,P,(x-w*.65,y+h*.58),[((x-w*.2,y+h),(x+w*.45,y+h),(x+w*.72,y+h*.5))],LIT,.95)
        if p.release:
            stroke(c,P,(x+w*.68,y),[((x+w,y-.4),(x+w+1.6,y-.4),(x+w+3,y))],GLINT,1.2)
    elif p.charge>.55:
        # Pursed opening, visible only while storing up the spit.
        c.poly([P(*q) for q in K.ellipse_points(10.2,7.5,1.3,1.1,20)],DEEP,None)


def paint_glow(c,p,at):
    energy = 1-collapse(p)
    if energy<.1:
        return
    level = round((.55+.28*p.charge+.17*p.spit)*energy*8)/8
    if level<=0:
        return
    with c.part('aura',at=at,degrees=p.tilt,key=('aura',level),parent='body'):
        if not c.cached:
            # The shared transparent-layer blur, kept subtle enough that
            # the purple ink stays dark on a light background.
            c.oval((0.,-1.),21.,24.,(224,78,198,round(73*level)),None)
            c.local.image = blur_transparent_sprite(c.local.image,4.1*c.s,premultiplied=False)


def paint_splashes(c,p,at):
    if p.hurt>0:
        progress = p.cycle/math.tau
        for j in range(4):
            a = math.radians(-155+j*86)
            r = 15+17*smoothstep(progress)
            size = round((1.6+.45*(j%2))*p.hurt*4)/4
            if size<=.25: continue
            point = add(at,(r*math.cos(a),r*math.sin(a)+7*progress**2))
            with c.part(f'splash_{j}',at=point,degrees=math.degrees(a)-90,
                        key=('splash',size)):
                if not c.cached:
                    shape(c,lambda x,y:(x,y),(0.,-size*1.75),
                          [((-size,-size*.8),(-size,size*.8),(0.,size)),
                           ((size,size*.8),(size,-size*.8),(0.,-size*1.75))],BASE,EDGE,.65)
                    c.disk((-.25*size,-.25*size),max(.3,size*.32),LIT,None)


def render_pose(p):
    c = PartScene(sys.modules[__name__],subpixel=True)
    at = body_placement(p)
    paint_glow(c,p,at)
    with c.part('body',at=at,degrees=p.tilt):
        body(c,p)
    if p.death<.26:
        with c.part('face',at=at,degrees=p.tilt,parent='body'):
            face(c,p)
    paint_splashes(c,p,at)
    frame = c.finish()
    opacity = 1-smoothstep((p.death-.70)/.30)
    return rigdoc.faded_canvas(frame,opacity) if opacity<1 else frame


def _render_frame(row,i,n):
    return render_pose(pose(row,i,n))


def bite_hitbox():
    p = melee_pose(MELEE_WINDUP)
    at = body_placement(p)
    project = ink_transform(p)
    outline = [(6, 2), (14, -1), (20, 3), (21, 8), (17, 14), (10, 13), (6, 8)]
    points = [add(at, rotate_point(project(x,y), p.tilt)) for x,y in outline]
    return {'poly': convex_hull(points)}


TRACK_PARENTS = {'face':'body','aura':'body'}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    # Liquid material changes use densely authored local rasters. The
    # runtime can tween unchanged parts, but never pretends a raster morph
    # is a rigid transform. No anatomical chirality needs a second atlas.
    tweens=[row for row,_,_ in ROWS if row!='death_idle']
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={row:row for row,_,_ in ROWS},parts=True,
        attack_hitboxes={'attack_side': bite_hitbox()}, frame_transform_out=transforms,
        track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS,require_parts=True)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS = {TARGET_NAME: {'render':render,'actor_metadata':ACTOR_METADATA}}
