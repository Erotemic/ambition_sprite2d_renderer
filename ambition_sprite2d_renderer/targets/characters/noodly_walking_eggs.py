"""Two literal walking eggs of the Noodle dimension.

A rigid, asymmetric ovoid shell rides two birdlike legs. Both variants share
physical joints, foot trajectories, facial surface coordinates and animation
poses. No arms, external equipment, baked ground shadows or gameplay rules.
The shell, face, upper/lower legs and feet publish as named runtime parts.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import partial
import math
from pathlib import Path
from random import Random
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.rig import (add, sub, rotate_point, frame_phase, smoothstep,
                              two_bone_ik_spatial, yaw_camera)
from ...authoring.surface_gait import sample_step
from ...authoring.common_draw import lerp_color
from ...core.measure import body_metrics_for_box
from ._art_cast_kit import enemy_metadata

TARGET_NAME = 'noodly_walking_eggs'
FRAME_SIZE = (144, 144)
CX, GROUND = 71.5, 125.
SIDE_YAW = 42.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/10 for i in range(11))
LEG_LENGTHS = (17., 19.)
BASE_ROWS = [('idle',12,100), ('walk',16,65), ('run',16,46),
             ('turnaround',11,40), ('notice',6,75), ('windup',6,80),
             ('attack_side',13,65), ('hit',5,70), ('death',14,85),
             ('death_idle',1,200)]
MIRROR_OF = {row+'~mirrored':row for row,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored',n,ms) for row,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run'}
TWEENS = [row for row,_,_ in ROWS if MIRROR_OF.get(row,row) in LOOPS]
TRACK_PARENTS = {'face':'shell', 'cracks':'shell'}
for side in ('left','right'):
    TRACK_PARENTS.update({f'{side}_upper':'shell', f'{side}_lower':f'{side}_upper',
                          f'{side}_foot':f'{side}_lower'})

INK = (66,43,36)
EYE = (57,36,30)
YOLK = (250,173,38)
YOLK_LIGHT = (255,224,106)

@dataclass(frozen=True)
class Egg:
    key: str
    title: str
    rx: float
    ry: float
    shell: tuple
    shadow: tuple
    light: tuple
    speck: tuple
    leg: tuple
    leg_light: tuple
    speckles: int

EGGS = (
    Egg('noodly_walking_egg','Walking Egg',27.,36.,(236,224,199),(166,141,119),
        (255,250,230),(184,164,140),(204,133,54),(251,191,98),24),
    Egg('noodly_brown_egg','Brown Walking Egg',29.,36.5,(189,123,76),(112,63,43),
        (245,188,126),(105,61,43),(188,105,45),(242,164,76),95),
)

@dataclass(frozen=True)
class Pose:
    phase: float = 0.
    stride: float = 0.
    lift: float = 0.
    bob: float = 0.
    tilt: float = 0.
    blink: bool = False
    expression: str = 'idle'
    dead: float = 0.
    recoil: float = 0.


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS)
    a=math.tau*t
    if row=='idle':
        return Pose(phase=t,bob=.55*math.cos(a),tilt=1.1*math.sin(a),blink=.78<t<.92)
    if row in ('walk','run'):
        run=row=='run'
        return Pose(phase=t,stride=16. if run else 10.,lift=11. if run else 7.,
                    bob=-1.6*math.cos(2*a),tilt=(7. if run else 3.)+2.8*math.sin(a),
                    expression='angry' if run else 'idle')
    if row=='notice':
        v=math.sin(math.pi*t)
        return Pose(bob=-3*v,tilt=-7*v,expression='alert')
    if row=='windup':
        v=smoothstep(t)
        return Pose(bob=4*v,tilt=-14*v,expression='angry')
    if row=='attack_side':
        # A head-first shell butt, not a bite from an invented beak.
        v=math.sin(math.pi*t)
        return Pose(bob=2*v,tilt=-14*(1-smoothstep(t/.36))+29*v,
                    expression='angry',recoil=5*v)
    if row=='hit':
        v=math.sin(math.pi*(.25+.75*t))
        return Pose(bob=3*v,tilt=-18*v,expression='hurt',recoil=-3*v)
    if row in ('death','death_idle'):
        d=t if row=='death' else 1.
        v=smoothstep(d/.8)
        return Pose(bob=25*v,tilt=72*v,expression='dead',dead=v)
    return Pose()


def _mix(a,b,t):
    return lerp_color(a,b,max(0.,min(1.,t)))


def shell_outline(egg):
    # The broad pole is lower; the narrow pole is rounded, not a pointed oval.
    return [(egg.rx*math.sin(a)*(1+.22*math.cos(a)),egg.ry*math.cos(a))
            for a in (math.tau*j/96 for j in range(96))]


def shell_art(c,egg):
    outline=shell_outline(egg)
    c.poly(outline,egg.shadow,INK,1.65)
    # Nested contours give a matte curved eggshell: broad light from the upper
    # left, a shaded underside and a thin reflected edge, not a plastic gloss.
    for i in range(1,29):
        u=i/29
        s=.974-.76*u
        dx=-8.3*u;dy=-10.7*u
        color=(_mix(egg.shadow,egg.shell,smoothstep(u/.35)) if u<.35 else
               _mix(egg.shell,egg.light,smoothstep((u-.35)/.65)))
        c.poly([(x*s+dx,y*s+dy) for x,y in outline],color,None)
    c.spline_line([(-20.,18.),(-13.,25.),(-2.,30.),(12.,27.)],
                  _mix(egg.shadow,egg.shell,.44),1.1,steps=6)
    rng=Random(47 if egg.speckles<50 else 73)
    for _ in range(egg.speckles):
        x=rng.uniform(-egg.rx,egg.rx); y=rng.uniform(-egg.ry,egg.ry)
        width=egg.rx*math.sqrt(max(0.,1-(y/egg.ry)**2))*(1+.22*y/egg.ry)
        if abs(x)>width-3 or abs(y)>egg.ry-3:
            continue
        r=rng.uniform(.26,.95 if egg.speckles>50 else .55)
        color=_mix(egg.shell,egg.speck,rng.uniform(.35,.74))
        c.oval((x,y),r,r*rng.uniform(.55,1.12),color,None)


def _surface(egg,y,angle):
    radius=egg.rx*math.sqrt(max(0.,1-(y/egg.ry)**2))*(1+.22*y/egg.ry)
    return radius*math.sin(math.radians(angle))


def face_art(c,egg,yaw,expression,blink):
    # Angular attachment to the shell: the far eye naturally narrows as it
    # turns away. The two turn rows use the same facial surface coordinates.
    for side in (-1,1):
        a=yaw+side*23.
        vis=math.cos(math.radians(a))
        if vis<=.04:
            continue
        y=-6.; x=_surface(egg,y,a)
        w=4.55*vis; h=5.5
        if expression=='dead':
            c.line([(x-w,y-3),(x+w,y+3)],EYE,1.4)
            c.line([(x-w,y+3),(x+w,y-3)],EYE,1.4)
        elif blink or expression=='hurt':
            c.spline_line([(x-w,y),(x,y+1.1),(x+w,y)],EYE,1.65,steps=5)
        else:
            h=4.5 if expression=='angry' else 6.2 if expression=='alert' else 5.5
            c.oval((x,y),w,h,_mix(egg.shadow,INK,.62),EYE,.8)
            c.oval((x+.28*w,y+.5),max(.5,w*.69),h*.81,EYE,None)
            c.oval((x-.25*w,y-h*.37),max(.4,w*.32),1.25,(255,247,219),None)
        if expression!='dead':
            slant=2.1*side if expression in ('angry','idle') else 0.
            c.line([(x-w-1,y-h-2+slant),(x+w,y-h-2-slant)],EYE,1.45)
    # Tiny frown/open mouth, not a beak; the silhouette remains a literal egg.
    x=_surface(egg,7.,yaw)
    w=max(1.8,4.6*math.cos(math.radians(yaw)))
    if expression in ('alert','hurt'):
        c.oval((x,7.3),w*.65,2.65,EYE,None)
    elif expression=='angry':
        c.spline_line([(x-w,9),(x,6.7),(x+w,9)],EYE,1.65,steps=5)
    elif expression=='dead':
        c.oval((x,8),w*.62,1.8,EYE,None)
    else:
        c.spline_line([(x-w,8.6),(x,7.5),(x+w,8.6)],EYE,1.35,steps=5)


def crack_art(c,egg,yaw,broken=False):
    # Jagged shell fractures are surface marks. Keep them on the shell even
    # during the fall rather than leaving screen-space strokes behind.
    def p(a,y): return (_surface(egg,y,a+yaw),y)
    path=[p(-20,-29),p(-4,-22),p(-15,-16),p(5,-12),p(13,-21),p(25,-19),p(37,-25)]
    c.line(path,_mix(egg.shadow,INK,.68),1.8)
    c.line([(x-.45,y+.7) for x,y in path],egg.light,.75)
    c.line([p(-15,-16),p(-27,-12),p(-32,-4)],_mix(egg.shadow,INK,.65),1.2)
    if broken:
        # Cracked-away shell chip reveals the white membrane and yellow yolk.
        rim=[p(-20,-29),p(-4,-22),p(-15,-16),p(5,-12),p(13,-21),p(25,-19),p(31,-27),p(8,-31)]
        c.poly(rim,(108,65,37),INK,1.)
        mid=(sum(x for x,y in rim)/len(rim),sum(y for x,y in rim)/len(rim))
        c.poly([(mid[0]+.81*(x-mid[0]),mid[1]+.81*(y-mid[1])) for x,y in rim],(255,239,194),None)
        c.oval(mid,3.5*max(.45,math.cos(math.radians(yaw))),3.3,YOLK,(188,111,30),.6)
        c.disk((mid[0]-.7,mid[1]-1.0),.9,YOLK_LIGHT,None)


def limb(c,egg,name,a,b,length,far,upper):
    dx,dy=sub(b,a); span=math.hypot(dx,dy)
    shade=_mix(egg.leg,INK,.28 if far else .02)
    light=_mix(egg.leg_light,INK,.24 if far else 0.)
    r0,r1=(3.05,2.35) if upper else (2.35,1.85)
    # Art points down in local space, so foreshortening scales only its own
    # longitudinal axis. The two bones keep fixed physical lengths in 3D.
    with c.part(name,key=(egg.key,'bone',far,upper),at=a,
                degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.05,span/length)):
        if not c.cached:
            pts=[(-r0,0),(-r0*.86,length*.6),(-r1,length),(r1,length),(r0*.86,length*.6),(r0,0)]
            c.spline_polygon(pts,shade,INK,1.0,steps=5)
            c.line([(-r0*.52,1),(-r1*.5,length-1.2)],light,1.05)
            if not upper:
                for y in (length*.35,length*.59,length*.80):
                    c.line([(-r1*.85,y),(r1*.65,y+.25)],_mix(shade,INK,.42),.65)


def foot_art(c,egg,yaw,far):
    P,_=yaw_camera(yaw,0.,depth_to_y=.13)
    shade=_mix(egg.leg,INK,.27 if far else 0.)
    light=_mix(egg.leg_light,INK,.25 if far else 0.)
    # Three forward toes fan from a shared plantar pad, with one rear toe.
    c.oval((0.,2.1),3.4,2.6,shade,INK,.85)
    for lateral,forward in ((0,-5.0),(-4.4,7.5),(4.4,7.5),(0,11.0)):
        start=P((lateral*.19,2.2,forward*.16)); bend=P((lateral*.62,3.0,forward*.66)); tip=P((lateral,3.4,forward))
        c.spline_line([start,bend,tip],INK,3.8,steps=5)
        c.spline_line([start,bend,tip],shade,2.45,steps=5)
        c.spline_line([(start[0],start[1]-.55),(bend[0],bend[1]-.55),(tip[0],tip[1]-.45)],light,.8,steps=5)
        c.disk(tip,.85,_mix(egg.leg_light,egg.shell,.43),INK,.45)


def render_pose(egg,p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P,depth=yaw_camera(yaw,0.,depth_to_y=.10)
    facing=math.sin(math.radians(yaw))
    center=(CX+p.recoil*facing, GROUND-60.+p.bob)
    tilt=p.tilt*facing
    def project(v): return add(center,rotate_point(P(v),tilt))
    legs=[]
    # Work in object space before the projection. Plant stance feet at a
    # constant floor height and send swing feet forward while they are lifted.
    for side,label in ((-1,'left'),(1,'right')):
        u=(p.phase+(0.5 if side>0 else 0.))%1.
        dx,lift,_=sample_step(u,0.,p.stride,p.lift,stance=.60) if p.stride else (0.,0.,0.)
        root=(side*10.,21.,0.)
        root_screen=project(root)
        foot_x=side*11.; foot_z=dx
        # Solve the vertical coordinate required by the projected floor.
        target_floor=GROUND-6.0-lift
        lateral,down,forward=foot_x,0.,foot_z
        q=project((lateral,down,forward))
        foot_y=(target_floor-q[1])/max(.18,math.cos(math.radians(tilt)))
        target=(lateral,foot_y,forward)
        if p.dead:
            target=tuple(a*(1-p.dead)+b*p.dead for a,b in zip(target,(side*17.,33.,-12.)))
        knee,ankle=two_bone_ik_spatial(root,target,*LEG_LENGTHS,(side*.35,0.,-1.),
                                       fold_margin=.12,extension_margin=.12)
        legs.append((depth(root),label,root_screen,project(knee),project(ankle)))
    # Both leg roots originate inside the shell; it occludes the hips.
    # Stable physical track names survive the facing/paint-order change.
    for idx,(_,label,root,knee,ankle) in enumerate(sorted(legs)):
        far=idx==0
        limb(c,egg,label+'_upper',root,knee,LEG_LENGTHS[0],far,True)
        limb(c,egg,label+'_lower',knee,ankle,LEG_LENGTHS[1],far,False)
        with c.part(label+'_foot',key=(egg.key,'foot',round(yaw,4),far),at=ankle,
                    degrees=tilt*.5 if p.dead else 0.):
            if not c.cached: foot_art(c,egg,yaw,far)
    with c.part('shell',key=(egg.key,'shell'),at=center,degrees=tilt):
        if not c.cached: shell_art(c,egg)
    with c.part('face',key=(egg.key,'face',round(yaw,4),p.expression,p.blink),at=center,degrees=tilt):
        if not c.cached: face_art(c,egg,yaw,p.expression,p.blink)
    if p.dead>.20:
        with c.part('cracks',key=(egg.key,'crack',round(yaw,4),p.dead>.56),at=center,degrees=tilt):
            if not c.cached: crack_art(c,egg,yaw,p.dead>.56)
    # The broken egg settles on the floor; there is no separate shadow sprite.
    return c.finish(ground_lock=p.dead>0.)


def render_frame(egg,row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (-SIDE_YAW if left else SIDE_YAW)
    return render_pose(egg,pose(row,i,n),yaw)


def target(egg):
    metadata=enemy_metadata(egg.key,egg.title,'BeastBiped','Small','Light','Walk',
        ['enemy','noodle','egg','biped'],
        'A literal walking egg with two birdlike articulated legs. It attacks by leaning into a shell butt. Art only; enemy behavior is selected by the game.')
    metadata['tags']=['enemy','noodle','egg']
    metadata['animation_bindings'].update({semantic:{'animation':row,'events':[]} for semantic,row in (
        ('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side'))})
    def render(out_dir: str | Path,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}; frame=partial(render_frame,egg)
        outputs=build_sheet(target=egg.key,rows=ROWS,render_fn=frame,out_dir=out_dir,
            frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata,
            body_metrics_fn=lambda w,h:body_metrics_for_box((int(CX-egg.rx),int(GROUND-60-egg.ry),int(CX+egg.rx+1),int(GROUND+1)),w,h),
            pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
            mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,
            track_parents=TRACK_PARENTS,tween_rows=TWEENS)
        parts=publish_rig_flipbook(egg.key,ROWS,frame,outputs,transform,out_dir,
                    track_parents=TRACK_PARENTS,tween_rows=TWEENS,require_parts=True)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':metadata}


TARGETS={egg.key:target(egg) for egg in EGGS}
