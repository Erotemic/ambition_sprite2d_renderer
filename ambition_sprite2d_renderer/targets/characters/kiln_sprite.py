"""A living kiln flame in a thrown, blue-green glazed terracotta vessel.

The vessel is rigid, the flame is an anchored deforming material, and the
embers are independent moving parts. A death fracture uses the *same* pot
art, partitioned along its painted crack. No baked projectile or generic
notice punctuation: the engine owns the shot and any alert indicator.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageChops

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (add, rotate_point, frame_phase, smoothstep, smooth_track,
                              lerp_tuple, clamp)
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from ._elemental_enemy_family import Pose as FlowPose, fluid_transform, shape, stroke

TARGET_NAME = 'kiln_sprite'
FRAME_SIZE = (128, 128)
ORIGIN = (64., 82.)
# Match the legacy canonical visible body (49 x 60); decorative drifting
# sparks, death debris, and animated flame excursions must not set hurtboxes.
BODY_BOX = (40, 39, 89, 99)
GROUND = 98.
MELEE_WINDUP, MELEE_ACTIVE, MELEE_RECOVERY = 200, 80, 300
RANGED_WINDUP, RANGED_FIRING, RANGED_RECOVERY = 600, 200, 1200
DT = 20
ROWS = [('idle',24,50), ('walk',24,40), ('notice',10,50),
        ('windup',MELEE_WINDUP//DT+2,DT), ('brain_windup',12,50),
        ('aim',12,50), ('shoot',RANGED_FIRING//DT,DT), ('coal_spit',20,DT),
        ('attack_side',(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY)//DT,DT),
        ('hit',10,45), ('death',22,50), ('death_idle',1,200)]
LOOPS = {'idle','walk','notice','brain_windup','aim','death_idle'}
ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Kiln Sprite', 'Blob', 'Floating', 'Light', 'Float',
    ['fire','pottery','floating','glowing'],
    'A floating spirit of kiln fire in a blue-green glazed terracotta pot. '
    'It draws its flame down until its vessel glows, then spits a coal.')
ACTOR_METADATA['actions'] = {'default_preset':'kiln_sprite_spit'}
ACTOR_METADATA['animation_bindings'].update({
    'action.ranged.primary': {'animation':'shoot','events':[]},
    'action.melee.primary': {'animation':'attack_side','events':[
        {'t':MELEE_WINDUP/(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY),'event':'hitbox_active_start','source':'kiln_sprite.bite'},
        {'t':(MELEE_WINDUP+MELEE_ACTIVE)/(MELEE_WINDUP+MELEE_ACTIVE+MELEE_RECOVERY),'event':'hitbox_active_end','source':'kiln_sprite.bite'}]},
})

INK = '#4b302d'
CLAY = (183,99,63)
CLAY_LIGHT = (230,146,91)
CLAY_DARK = (132,62,44)
GLAZE = (43,132,132)
GLAZE_LIGHT = (115,194,183)
GLAZE_DARK = (25,75,86)
HOT_CLAY = (248,133,57)
RED = '#d74c32'
ORANGE = '#fa8a34'
GOLD = '#ffce60'
CORE = '#fff0b6'
CINDER = '#683530'
FRACTURE = [(-2.,-16.),(1.,-11.),(-3.,-4.),(2.,1.),(-.5,6.),(4.,11.),(1.,18.)]


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    bob: float = 0.
    tilt: float = 0.
    flow: float = 0.
    charge: float = 0.
    spit: float = 0.
    notice: float = 0.
    hurt: float = 0.
    death: float = 0.
    blink: float = 0.


def melee_pose(ms):
    if ms < MELEE_WINDUP:
        # Finish the forward snap at contact, not after damage is active.
        load = smoothstep(ms/(MELEE_WINDUP-60.))
        strike = smoothstep((ms-(MELEE_WINDUP-40.))/40.)
        u = load*(1-strike)
        return Pose(tilt=10*strike-9*u,flow=24*strike-9*u,charge=u,spit=strike)
    elif ms < MELEE_WINDUP+MELEE_ACTIVE:
        return Pose(tilt=10.,flow=24.,spit=1.)
    else:
        u = 1-smoothstep((ms-MELEE_WINDUP-MELEE_ACTIVE)/MELEE_RECOVERY)
        return Pose(tilt=10*u,flow=24*u,spit=u)


def pose(row,i,n):
    t = frame_phase(i,n,row in LOOPS)
    cycle = math.tau*t
    if row == 'idle':
        blink = smooth_track(t,[(0,0),(.64,0),(.70,1),(.77,0),(1,0)])
        return Pose(cycle=cycle,bob=2.2*math.sin(cycle),blink=blink)
    elif row == 'walk':
        return Pose(cycle=cycle,bob=1.8*math.sin(cycle),tilt=10.,flow=-15.)
    elif row == 'notice':
        # Notice is pinned with a global looping clock. Stay attentive
        # throughout the loop rather than replaying a rise from idle.
        return Pose(cycle=cycle,bob=-3+.6*math.sin(cycle),tilt=-4.,notice=1.)
    elif row in ('brain_windup','aim'):
        # The brain uses a global looping clock, not elapsed windup time.
        # Keep the warning loaded; its fire still breathes within the pot.
        return Pose(cycle=cycle,bob=-.6+math.sin(cycle)*.7,tilt=-8.,flow=-8.,charge=.9+.1*math.cos(cycle))
    elif row == 'shoot':
        u = 1-smoothstep(t)
        return Pose(cycle=cycle,tilt=-14*u,flow=27*u,spit=u,bob=2*u)
    elif row == 'coal_spit':
        release = 6
        if i < release:
            u = smoothstep(i/release)
            return Pose(tilt=-8.-6*u,flow=-8.-2*u,charge=1.-.16*u)
        u = 1-smoothstep((i-release)/(n-1-release))
        return Pose(cycle=cycle,tilt=-14*u,flow=27*u,spit=u,bob=2*u)
    elif row == 'windup':
        return melee_pose(min(i*DT,MELEE_WINDUP))
    elif row == 'attack_side':
        return melee_pose(i*DT)
    elif row == 'hit':
        u = math.sin(math.pi*t)
        return Pose(cycle=cycle,tilt=-17*u,flow=-28*u,hurt=u)
    elif row in ('death','death_idle'):
        return Pose(cycle=cycle,death=1. if row=='death_idle' else t)
    else:
        raise ValueError(row)


def vessel_pose(p):
    return add(ORIGIN,(0,p.bob)), p.tilt


def palette(base, heat, hot=HOT_CLAY):
    return tuple(round(v) for v in lerp_tuple(base,hot,heat))


def vessel(c, heat=0., crack=False):
    """Art in the pot's frame, including the dark opening behind the fire."""
    P = lambda x,y:(x,y)
    clay = palette(CLAY,heat*.7)
    shade = palette(CLAY_DARK,heat*.55)
    light = palette(CLAY_LIGHT,heat*.65,(255,196,97))
    glaze = palette(GLAZE,heat*.16,(157,112,60))
    dark = palette(GLAZE_DARK,heat*.12,(132,76,46))
    glint = palette(GLAZE_LIGHT,heat*.40,(255,190,92))
    for sign in (-1,1):
        def H(x,y): return (sign*x,y)
        # Ring handles with a real negative-space hole; the pot overlaps the
        # ends, so the loops read as fired clay rather than floating handles.
        stroke(c,H,(15,-10),[((28,-14),(29,1),(17,3))],INK,5.)
        stroke(c,H,(15,-10),[((28,-14),(29,1),(17,3))],dark,3.5)
        stroke(c,H,(20,-10),[((25,-9),(26,-6),(24,-3))],glint,.9)
    # Small foot ring and rounded body profile; no artificial centre seam.
    c.oval((0,13.2),10.8,3.6,shade,INK,1.1)
    shape(c,P,(-11,-14),[((-11,-8),(-20,-7),(-20,2)),
        ((-20,8),(-15,14),(-8,14.4)),((0,16),(8,15),(11,13.6)),
        ((18,10),(20,5),(20,0)),((20,-6),(14,-8),(11,-14)),
        ((5,-16),(-5,-16),(-11,-14))],clay,INK,1.25)
    shape(c,P,(8,-11),[((13,-8),(18,-4),(18.6,1.5)),
        ((19,7),(12,12),(8,13.2)),((0,15),(-7,14),(-10,12)),
        ((3,12),(11,7),(11,2)),((13,-4),(12,-7),(8,-11))],shade,None)
    stroke(c,P,(-17,4),[((-15,10),(-9,13),(3,13))],light,1.15)
    # Throwing rings visible in the exposed fired clay.
    stroke(c,P,(-14,9),[((-8,12),(5,13),(14,9))],shade,.7)
    stroke(c,P,(-10,13),[((-5,14),(5,14),(10,13))],light,.65)
    # A single glaze mantle with asymmetrical runs. The upper outline
    # follows the bowl, and drips curl around its volume.
    shape(c,P,(-11,-14),[((-12,-8),(-19,-6),(-19.5,0)),
        ((-19.4,2),(-17,2.6),(-16.4,1.6)),
        ((-14,-1),(-14.7,7.5),(-11.8,7.1)),
        ((-9.1,6.7),(-12,2),(-8.5,3.5)),
        ((-5.5,3),(-5,9),(-2.9,8.1)),
        ((0,8),( -2,3.1),(1.6,3.0)),
        ((4,2.5),(6,7),(7.8,6.8)),
        ((10,6.6),(7.3,1.8),(11,2)),
        ((14,2.1),(16,4),(18,2.9)),
        ((20,1),(19,-5),(15,-8)),((12,-11),(11,-14),(11,-14)),
        ((4,-15),(-5,-15),(-11,-14))],glaze,INK,.75)
    shape(c,P,(10,-11),[((14,-8),(19,-5),(18.8,.5)),
        ((16,3),(14,1),(11,1.6)),((10,4),(8.8,6),(7.9,6.1)),
        ((8.1,4),(8.1,1),(6.8,-.8)),((13,-4),(10,-8),(10,-11))],dark,None)
    # Restrained, curved glaze highlights and a few kiln speckles.
    stroke(c,P,(-13.8,-7),[((-16,-5),(-17,-2),(-15.7,1))],glint,1.5)
    stroke(c,P,(-11.7,2.8),[((-12.1,4),(-11.9,5),(-11.5,5.4))],glint,.75)
    c.oval((-11.2,-9.1),1.8,.7,glint,None,angle=-35)
    c.disk((-9.4,-10.6),.6,CORE,None)
    for x,y,r in ((-10,-2,.35),(-5,-7,.45),(5,-5,.4),(12,-2,.5),(2,1,.34),(-6,9,.4),(5,11,.45)):
        c.disk((x,y),r,dark if y<5 else shade,None)
    if heat>.2:
        glow = palette(shade,heat,(255,193,99))
        stroke(c,P,(-14,8),[((-9,12),(6,13),(14,8))],glow,1.25)
    # Rim is an ellipse, not a line painted across the flame's root.
    c.oval((0,-14),12.6,4.8,dark,INK,1.15)
    c.oval((0,-14.3),10.2,3.1,'#462d2e',None)
    if crack:
        c.line(FRACTURE,INK,1.1)
        c.line([(2,-4),(6,-6),(8,-5)],INK,.75)


def front_rim(c,heat=0.,crack=False):
    P=lambda x,y:(x,y)
    fill=palette(GLAZE,heat*.19,(217,133,55))
    light=palette(GLAZE_LIGHT,heat*.45,(255,206,112))
    shape(c,P,(-12.5,-14),[((-8,-10),(8,-10),(12.5,-14)),
        ((13,-11),(9,-9),(0,-9)),((-8,-9),(-13,-11),(-12.5,-14))],fill,INK,.9)
    stroke(c,P,(-10.2,-12.1),[((-5,-10),(4,-10),(8.8,-11.7))],light,1.0)
    if crack: c.line([(1,-11),(-.5,-9.1)],INK,.9)


def flame_transform(p):
    # Use the fire elemental's spatially varying material deformation at a
    # smaller scale. Remove displacement at its root, which remains on the
    # vessel's opening even during a pitch or recoil.
    scale=3.5
    flow=fluid_transform(FlowPose(cycle=p.cycle,lean=p.flow),origin=(0.,0.),material='fire')
    root=flow(0.,0.)
    h=(1.-.50*p.charge+.25*p.spit+.22*p.notice-.13*p.hurt)*(1.-smoothstep(p.death/.48))
    w=(1.-.20*p.charge+.15*p.spit+.07*p.notice)*(1.-.34*p.death)
    def P(x,y):
        dx,dy=flow(x*w*scale,y*h*scale)
        return ((dx-root[0])/scale,(dy-root[1])/scale)
    return P


def flame(c,p):
    P=flame_transform(p)
    wave=math.sin(p.cycle); other=math.sin(p.cycle+1.7)
    # Curved, branching tongues of fire with a continuous broad core.
    shape(c,P,(-9,2),[((-16,-4),(-17,-15),(-10,-23)),
        ((-12,-17),(-4,-18),(-5,-26)),
        ((-6,-32),(-3,-34),(1.4+2*wave,-36.5)),
        ((-1,-27),(11,-26),(7,-17)),
        ((12,-18),(14,-22),(14.7,-26+2*other)),
        ((20,-15),(15,-5),(9,2)),((4,5),(-3,5),(-9,2))],RED,'#963f31',.85)
    shape(c,P,(-8,2),[((-14,-5),(-11,-15),(-6,-19)),
        ((-6,-15),(-1,-17),(-2,-24)),
        ((-2,-28),(1,-30),(3+wave,-31)),
        ((1,-23),(9,-19),(6,-13)),
        ((11,-14),(12,-17),(13,-19)),((17,-10),(11,-3),(8,2)),
        ((3,4),(-4,4),(-8,2))],ORANGE,None)
    shape(c,P,(-7,1),[((-12,-4),(-8,-13),(-4,-17)),
        ((-1,-20),(2,-22),(2,-25)),((8,-18),(8,-11),(10,-10)),
        ((11,-6),(7,2),(4,3)),((0,4),(-5,3),(-7,1))],GOLD,None)
    shape(c,P,(-5.4,1),[((-8,-4),(-4,-9),(-3,-13)),
        ((-1,-18),(2,-16),(4,-13)),((8,-9),(7,-3),(4,2)),
        ((0,3),(-3,3),(-5.4,1))],CORE,None)
    # Small warm internal lick, moving through the body rather than outside it.
    if p.charge < .7 and p.death<.25:
        stroke(c,P,(-7,-8),[((-9,-11),(-8,-14),(-6,-15))],GOLD,.9)


def face(c,p):
    # The expression rides the central flow, not the tip of a flickering flame.
    P=flame_transform(p)
    center=P(1.5,-12.5)
    cx,cy=center
    squint=max(p.charge*.75,p.hurt,p.blink)
    eye_w=1.55+.28*p.notice; eye_h=2.7+.7*p.notice
    sep=3.65*(1-.15*p.charge)
    for side in (-1,1):
        x=cx+side*sep
        y=cy+.4*side
        if squint>.9:
            c.spline_line([(x-eye_w,y),(x,y+.45),(x+eye_w,y-.2)],CINDER,1.15,steps=6)
        else:
            c.oval((x,y),eye_w,max(.65,eye_h*(1-squint)),CINDER,None,angle=side*5)
            if squint<.5: c.disk((x-.4,y-.85),.44,CORE,None)
    my=cy+5.9*(1-.22*p.charge)
    if p.spit>.08:
        c.oval((cx+1.4,my),1.2+3.2*p.spit,1.0+2.7*p.spit,CINDER,None,angle=-10)
        c.spline_line([(cx-1,my+1.2*p.spit),(cx+1.5,my+2.3*p.spit),(cx+3,my+1.2*p.spit)],'#b65938',.7,steps=6)
    elif p.charge>.5:
        c.oval((cx+1,my),1.6,1.3,CINDER,None)
    else:
        c.spline_line([(cx-2.1,my-.5),(cx,my+.7),(cx+2.4,my-.6)],CINDER,1.,steps=8)


def vessel_piece(c,side):
    """Partition the fully painted vessel at the same crack used for hits."""
    vessel(c,crack=True)
    front_rim(c,crack=True)
    # At zero separation, the two masks partition the raster exactly. The
    # little zigzag edge is the exposed fired clay surface, not a new pot.
    mask=Image.new('L',c.local.image.size)
    points=[(-45.,-30.),(FRACTURE[0][0],-30.),*FRACTURE,(1.,25.),(-45.,25.)]
    ImageDraw.Draw(mask).polygon(c.local._pixels([c._pt(q) for q in points]),fill=255)
    if side>0:
        mask=ImageChops.invert(mask)
    c.local.image.putalpha(ImageChops.multiply(c.local.image.getchannel('A'),mask))


def paint_particles(c,p,at,angle):
    # Fixed identities and smooth lifetime envelopes. Quantize the tiny
    # raster sizes to reuse local glyphs; positions remain continuous.
    energy=(1.-.70*p.charge)*(1.-smoothstep(p.death/.55))
    for i in range(4):
        u=(p.cycle/math.tau+i/4.)%1.
        size=round(3*math.sin(math.pi*u)*energy)/3
        if size<.1: continue
        x=(i-1.5)*6+3*math.sin(math.tau*u+i)-p.flow*u*.36
        y=-18-18*(1.-.45*p.charge)-16*u
        point=add(at,rotate_point((x,y),angle))
        with c.part(f'ember_{i}',at=point,key=('ember',size,u>.62)):
            if not c.cached:
                c.oval((0,0),.85*size,1.8*size,RED if u>.62 else GOLD,None,angle=12)
                if u<=.62:c.disk((0,-.4),.5*size,CORE,None)
    if p.death>.06:
        for i in range(3):
            u=clamp((p.death-.06-i*.12)/.60)
            size=round(math.sin(math.pi*u)*6)/6
            if size<.1: continue
            point=add(at,(-3+5*math.sin(i*2+u*3),-20-35*u))
            with c.part(f'smoke_{i}',at=point,key=('smoke',size)):
                if not c.cached:
                    c.oval((0,0),5.4*size,4.*size,(130,118,124,125),None)
                    c.oval((-2*size,-2*size),3.6*size,3*size,(160,145,145,125),None)


def render_pose(p):
    c=PartScene(sys.modules[__name__],subpixel=True)
    at,angle=vessel_pose(p)
    paint_particles(c,p,at,angle)
    heat=round(max(p.charge,.55*p.spit)*5)/5
    fracture=p.hurt>.45 or p.death>.22
    split=smoothstep((p.death-.38)/.42)
    if p.death>=.38:
        for side in (-1,1):
            point=add(at,(side*14*split,12*split))
            with c.part(f'pot_shard_{side:+d}',at=point,degrees=side*48*split,key=('shard',side)):
                if not c.cached: vessel_piece(c,side)
    else:
        with c.part('vessel',at=at,degrees=angle,key=('vessel',heat,fracture)):
            if not c.cached: vessel(c,heat,fracture)
        if p.death<.44:
            root=add(at,rotate_point((0,-14),angle))
            # Deformation and the face are local rasters, parented to the
            # rigid pot; the same cached pot is used throughout locomotion.
            with c.part('flame',at=root,degrees=angle,parent='vessel'):
                flame(c,p)
            if p.death<.26:
                with c.part('face',at=root,degrees=angle,parent='flame'):
                    face(c,p)
        with c.part('lip',at=at,degrees=angle,key=('lip',heat,fracture),parent='vessel'):
            if not c.cached: front_rim(c,heat,fracture)
    frame=c.finish()
    opacity=1-smoothstep((p.death-.78)/.22)
    return rigdoc.faded_canvas(frame,opacity) if opacity<1. else frame


def _render_frame(row,i,n):
    return render_pose(pose(row,i,n))


TRACK_PARENTS={'flame':'vessel','face':'flame','lip':'vessel'}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    # This fire spirit has no anatomical chirality: ordinary runtime
    # reflection gives the opposite facing, including the forward spit.
    tweens=[r for r,_,_ in ROWS if r!='death_idle']
    outputs=build_sheet(target=TARGET_NAME, rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in ROWS},parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS,require_parts=True)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
