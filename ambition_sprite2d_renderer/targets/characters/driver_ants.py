"""A low marching column of siafu, with independently moving caste members.

One ant is a local pose raster. Its six legs are solved with the common spatial
IK and tripod foot trajectories before rasterization. At this enemy's tiny
in-game scale, publishing each of its limbs separately would spend many draw
calls on sub-pixel parts. The column instead instantiates reusable ant poses
as named moving tracks; there is no whole-column frame baked into its art.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

from ...authoring import rigdoc
from ...authoring.common_draw import shade_rgb
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (frame_phase, smooth_track, smoothstep,
                              rotate_point, two_bone_ik_spatial, yaw_camera)
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...core.slash_envelope import convex_hull
from . import _history_americas_kit as A

TARGET_NAME = 'driver_ants'
FRAME_SIZE = (256, 96)
# Preserve the original rest-body aspect ratio (roughly 137 x 25 pixels).
# The extra canvas is transparent room for the attack and scattering ants.
BODY_BOX = (60, 52, 197, 77)
GROUND = 74.5
REAR, FRONT = 70., 184.
DEPTH = 10.5
REACH = 19.
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 500, 200, 450
DT = 50
WINDUP_FRAMES = WINDUP_MS // DT
CONTACT_FRAMES = ACTIVE_MS // DT
STRIKE_FRAMES = (WINDUP_MS + ACTIVE_MS + RECOVER_MS) // DT
ROWS = [('idle', 12, 100), ('walk', 24, 40), ('notice', 10, 50),
        ('windup', WINDUP_FRAMES, DT),
        ('attack_side', STRIKE_FRAMES, DT),
        ('hit', 8, 50), ('death', 20, 50)]
LOOPS = {'idle', 'walk'}
GAIT = Gait(stride=2.7, stance=.58, lift=1.25, swing='smoothstep_sine')
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Driver Ants', 'benin_city', 'Multileg', 'Small', 'Light', 'Walk',
    ['ant','swarm','bite','column'],
    'A low column of rust-brown driver ants (siafu), pale brood carried by workers, and large-headed soldiers at the front and edges. '
    'The column bunches, surges and bites, then gathers itself again.',
)
ACTOR_METADATA['actions'] = {'default_preset': 'driver_ants_bite'}
ACTOR_METADATA['animation_bindings']['action.melee.primary'] = {'animation': 'attack_side', 'events': [
    {'t': WINDUP_FRAMES / STRIKE_FRAMES, 'event': 'hitbox_active_start', 'source': 'driver_ants.bite'},
    {'t': (WINDUP_FRAMES + CONTACT_FRAMES) / STRIKE_FRAMES, 'event': 'hitbox_active_end', 'source': 'driver_ants.bite'},
]}

INK = '#3a211c'
LEG = '#784533'
LEG_LIGHT = '#b97951'
WORKER = '#ab5537'
WORKER_LIGHT = '#cf8b55'
WORKER_DARK = '#773720'
SOLDIER = '#95452c'
SOLDIER_HEAD = '#642e23'
SOLDIER_LIGHT = '#ba6940'
JAW = '#49271f'
PUPA = '#f5dcb0'


@dataclass(frozen=True)
class Ant:
    name: str
    x: float
    depth: float
    caste: str
    size: float
    phase: float
    yaw: float
    escape: tuple[float, float]

    @property
    def soldier(self):
        return self.caste == 'soldier'


def column():
    """Stagger three loose files, with major soldiers on the outer edges.

    Fixed identities, stable brood carriers and phases. The dark, larger
    soldiers are not just recolored workers. Their heads and jaws are wider.
    """
    rng = random.Random('driver_ants:column:v2')
    ants = []
    for lane, depth in enumerate((0., .50, 1.)):
        # Fewer, better separated individuals than the old overlapping strip.
        for i in range(6 if lane != 1 else 5):
            x = REAR + lane * 2.4 + i * (17.7 if lane != 1 else 20.9) + rng.uniform(-1.4, 1.4)
            caste = 'soldier' if lane != 1 and i == 2 else 'brood' if lane == 1 and i in (1, 4) else 'worker'
            size = 1.21 if caste == 'soldier' else .96
            ants.append(Ant(f'ant_{lane}_{i}', x, depth+rng.uniform(-.04,.04), caste, size,
                            rng.random(), rng.choice((75.,90.,90.,105.)), (rng.uniform(-38,38),rng.uniform(-16,10))))
    for i, (dx, depth, size) in enumerate(((0.,.52,1.32),(-12.,.03,1.21),(-15.,.98,1.21))):
        ants.append(Ant(f'guard_{i}', FRONT+dx, depth,'soldier',size,rng.random(),(75.,105.,90.)[i],
                        (rng.uniform(18,38),rng.uniform(-12,8))))
    return tuple(ants)


ANTS = column()


@dataclass(frozen=True)
class AntPose:
    x: float
    y: float
    yaw: float
    gait: float
    stride: float
    rear: float
    jaw: float


def colony_pose(a, row, i, n):
    t = frame_phase(i, n, row in LOOPS)
    along = min(1., max(0., (a.x-REAR)/(FRONT-REAR)))
    x, y = a.x, GROUND - DEPTH * a.depth
    gait, stride = a.phase, 0.
    yaw, rear, jaw = a.yaw, 0., .16 if a.soldier else .05
    if row == 'idle':
        gait += .18 * math.sin(math.tau*t + math.tau*a.phase)
        stride = .22
        jaw += .16 * (1.+math.sin(math.tau*t+math.tau*a.phase)) if a.soldier else 0.
    elif row == 'walk':
        # Three complete independent tripod cycles, no drift at the seam.
        gait += 3*t
        stride = 1.
        x += 1.4 * math.sin(math.tau*t+math.tau*a.phase)
    elif row == 'notice':
        alert = smooth_track(t, [(0,0),(.42,1),(1,.85)])
        rear = alert*(1. if along>.67 else .55) if a.soldier else .10*alert
        jaw += .82*rear if a.soldier else .04*alert
        stride = .22
        gait += .3*t
    elif row in ('windup','attack_side'):
        if row == 'windup' or i < WINDUP_FRAMES:
            u = i*DT/WINDUP_MS
            bunch = smooth_track(u, [(0,0),(.45,1),(1,1)])
            reach = 0.
            alert = smooth_track(u, [(0,0),(.54,1),(1,1)])
            gape = smooth_track(u, [(0,.16),(.60,1),(1,1)])
            elapsed = i*DT/1000.
        else:
            ms = (i-WINDUP_FRAMES)*DT
            elapsed = i*DT/1000.
            u = ms/(ACTIVE_MS+RECOVER_MS-DT)
            bunch = smooth_track(u, [(0,.60),(.31,0),(1,0)])
            reach = smooth_track(u, [(0,.32),(.25,1),(.35,1),(1,0)])
            alert = smooth_track(u, [(0,.70),(.25,.12),(1,0)])
            gape = smooth_track(u, [(0,.45),(.16,0),(.40,0),(1,.16)])
        # Mid-column closes up on the point during the load; the rear does
        # not teleport. The staggered front soldiers carry the visual bite.
        x += 10.*bunch*math.sin(math.pi*along) - 3.*bunch*along + REACH*reach*along**1.45
        stride = 1. if reach>.1 or bunch>.1 else .5
        gait += 4.*elapsed
        if a.soldier:
            rear = alert*(.48+.52*along)
            jaw = gape if along>.5 else .16+.38*alert
        else:
            rear = .08*alert
    elif row == 'hit':
        hit = smooth_track(t, [(0,.25),(.28,1),(1,0)])
        x += hit*(-5.+.18*a.escape[0]); y += hit*.16*a.escape[1]
        rear = .40*hit if a.soldier else .12*hit
        yaw += hit*(18. if a.depth>.5 else -18.)
        gait += t; stride = .6*hit
    elif row == 'death':
        # Each ant turns in its direction of escape and runs away. No
        # frame-edge clamp that would make the column bunch up at the border.
        dx, dy = a.escape
        turn = smoothstep(min(1., t/.20))
        direction = math.degrees(math.atan2(dx,dy/.38))
        yaw += ((direction-yaw+180.)%360.-180.)*turn
        run = smoothstep(t)
        x += dx*run; y += dy*run
        gait += t*5.; stride = turn
    else:
        raise ValueError(row)
    return AntPose(x,y,yaw,gait,stride,rear,jaw)


def leg_geometry(soldier, phase, stride, rear, side, index):
    """Six legs in object space. Each tripod has two outer legs on one side
    and the middle leg on the other. All joints remain at fixed lengths.
    Rear changes the root, never the planted contact plane.
    """
    z = (-1.25, .1, 1.30)[index]
    angle = math.radians(30.*rear)
    hip = (side*.82, -4.65 - math.sin(angle)*(z+1.7),
           -1.7+math.cos(angle)*(z+1.7))
    step,lift = GAIT.foot_offset(phase, .5*((index+(side>0))%2))
    # Front legs can lift to feel ahead as the soldier rears, while the
    # other four still support the body. All six walk on the same plane.
    raise_ = 2.4*rear if soldier and index==2 else 0.
    goal = (side*(3.6+(.35 if index==1 else 0.)), -lift*stride-raise_,
            (-4.8,.05,5.0)[index]+step*stride)
    knee,foot = two_bone_ik_spatial(hip,goal,4.35,5.15,
                                  (side*.6,-1.,(-.18,0.,.18)[index]),
                                  extension_margin=.02)
    return hip,knee,foot


def ant_projection(size, yaw, rear):
    project, depth = yaw_camera(yaw, 0., depth_to_y=.57)
    tilt = math.radians(30.*rear)
    def pitch(p):
        x,y,z=p; y+=4.65; z+=1.7
        return x, y*math.cos(tilt)-z*math.sin(tilt)-4.65, z*math.cos(tilt)+y*math.sin(tilt)-1.7
    def q(p, raised=True):
        a,b=project(pitch(p) if raised else p)
        return a*size,b*size
    return q, depth


def mandible_geometry(soldier, side, jaw):
    hr, hz, length = (3.0, 4.4, 4.7) if soldier else (1.52, 3.55, 1.6)
    x, y, z = side * hr * .61, -4.48, hz + (1.75 if soldier else 1.18)
    angle = -side * jaw * (38.0 if soldier else 25.0)

    def point(lateral, down, forward):
        sideways, ahead = rotate_point((side * lateral, forward), angle)
        return x + sideways, y + down, z + ahead

    outline = [point(-.60, -.50, 0.), point(.85, -.36, length * .40),
               point(.75, .04, length * .81), point(-.78, .23, length),
               point(-.32, .22, length * .56), point(-.52, .48, length * .23)]
    detail = [point(.18, -.29, .27), point(.50, -.18, length * .49)]
    return outline, detail


def paint_ant(c, caste, size, yaw, phase, stride, rear, jaw, tone, snap):
    """Paint a local ant pose in units of worker anatomy."""
    soldier = caste=='soldier'
    q, depth = ant_projection(size, yaw, rear)
    def color(col):return shade_rgb(col,1.-.23*tone)
    def line(points,col,width,raised=True):
        c.line([q(p,raised) for p in points],color(col),width*size)
    def shape(points,col,edge=INK,w=.42,raised=True):
        c.spline_polygon([q(p,raised) for p in points],color(col),color(edge) if edge else None,w*size,steps=5)
    def oval(mid,rx,ry,rz,col,edge=INK,w=.45,raised=True):
        # Three projected axes specify a projected ellipsoid. A sample of
        # its support directions gives a smooth outer contour at every yaw.
        center=q(mid,raised)
        axes=[]
        for j,r in enumerate((rx,ry,rz)):
            p=list(mid);p[j]+=r; u=q(tuple(p),raised)
            axes.append((u[0]-center[0],u[1]-center[1]))
        pts=[]
        for j in range(20):
            th=j*math.tau/20; nx,ny=math.cos(th),math.sin(th)
            weights=[nx*x+ny*y for x,y in axes]
            d=math.sqrt(sum(w*w for w in weights)) or 1.
            pts.append((center[0]+sum(a[0]*w for a,w in zip(axes,weights))/d,
                        center[1]+sum(a[1]*w for a,w in zip(axes,weights))/d))
        c.poly(pts,color(col),color(edge) if edge else None,w*size)
    def leg(side,index):
        a,b,d=leg_geometry(soldier,phase,stride,rear,side,index)
        # One fine tapered leg with a small overlap at the knee. The far
        # pair is quieter, and the tarsal tip is narrower than the femur.
        near=depth((side,0.,0.))>0
        leg_col=LEG if near else WORKER_DARK
        line([a,b],leg_col,.88 if near else .68,False)
        line([b,d],leg_col,.61 if near else .52,False)
        if near:line([a,b],LEG_LIGHT,.29,False)
    far,near=sorted((-1,1),key=lambda s:depth((s,0.,0.)))
    for j in range(3):leg(far,j)
    body=SOLDIER if soldier else WORKER
    light=SOLDIER_LIGHT if soldier else WORKER_LIGHT
    # The bulbous gaster stays low, behind the one-segment narrow petiole.
    oval((0.,-4.85,-5.55),2.2,2.22,2.88,body,raised=False)
    oval((0.,-5.80,-6.08),1.4,.83,1.62,light,None,0,False)
    line([(0.,-3.9,-7.7),(0.,-3.45,-5.9),(0.,-3.8,-4.0)],WORKER_DARK,.40,False)
    oval((0.,-4.6,-2.30),.72,.72,.95,WORKER_DARK,raised=False)
    oval((0.,-4.7,.04),1.45,1.48,1.87,body)
    oval((0.,-5.45,.3),.84,.68,1.42,light,None,0)
    # Neck and head: the major soldier's massive head dwarfs the mesosoma.
    hz=4.40 if soldier else 3.55
    hr=3.00 if soldier else 1.52
    oval((0.,-4.7,2.0),.75,.80,.96,WORKER_DARK)
    oval((0.,-4.85,hz),hr,2.48 if soldier else 1.4,2.70 if soldier else 1.50,SOLDIER_HEAD if soldier else body)
    oval((0.,-5.75,hz-.25),hr*.65,.82 if soldier else .62,1.55 if soldier else .94,light,None,0)
    # Mandibles swing in the actual transverse plane, not as two projected
    # scissor-lines. For a side view the visible jaw is the near one.
    for side in (far,near):
        outline, detail = mandible_geometry(soldier, side, jaw)
        shape(outline,JAW,INK,.25)
        line(detail,LEG_LIGHT,.30)
        if snap:
            line(outline[1:4], '#f7c591', .92)
    if caste=='brood':
        oval((0.,-4.35,6.3),1.38,1.48,2.30,PUPA,'#a7835c',.35)
        line([(0.,-5.3,5.2),(0.,-5.65,6.3),(0.,-5.15,7.1)],'#fff0d3',.42)
    # Siafu workers and soldiers have strongly reduced eyes. No cartoon
    # googly eye; the antenna sockets and elbowed feelers read the head.
    for side in (far,near):
        x=side*hr*.57
        root=(x,-5.77,hz+.48)
        elbow=(side*(hr+1.0),-8.15-.5*jaw,hz+1.35)
        tip=(side*(hr+1.75),-8.6-.4*jaw,hz+4.0)
        line([root,elbow,tip],INK,.50 if soldier else .43)
        line([elbow,tip],LEG_LIGHT,.26)
    for j in range(3):leg(near,j)


class ColonyScene(PartScene):
    # Tiny local rasters; avoid allocating the humanoid-size scratch canvas
    # hundreds of times during publication.
    local_size=(64,48)
    center=(32,27)
    s=4

    def __init__(self):
        super().__init__(sys.modules[__name__],subpixel=False)


def bite_hitbox():
    frames = [{'poly': []} for _ in range(STRIKE_FRAMES)]
    for i in range(WINDUP_FRAMES, WINDUP_FRAMES + CONTACT_FRAMES):
        contact_points = []
        for ant in ANTS[-3:]:
            pose = colony_pose(ant, 'attack_side', i, STRIKE_FRAMES)
            project, _ = ant_projection(ant.size, pose.yaw, round(pose.rear * 4.) / 4.)
            for side in (-1, 1):
                outline, _ = mandible_geometry(True, side, round(pose.jaw * 4.) / 4.)
                for x, y in map(project, outline):
                    contact_points.extend((pose.x + x + dx, pose.y + y + dy)
                                          for dx, dy in ((-2,-2),(-2,2),(2,-2),(2,2)))
        frames[i]['poly'] = convex_hull(contact_points)
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame['poly'])}


def _render_frame(row,i,n):
    c=ColonyScene()
    poses=[(a,colony_pose(a,row,i,n)) for a in ANTS]
    # Dynamic depth order matters as individuals cross during a scatter.
    for a,p in sorted(poses,key=lambda ap:ap[1].y):
        # Finite pose families, shared by every ant of a caste and size.
        # The walk has three full eight-pose cycles. The integer-pixel
        # authoring anchors share their ant rasters, while pose tracks
        # interpolate the individual placement at runtime.
        yaw_step=30. if row=='death' and i>0 else 15.
        yaw=yaw_step*round(p.yaw/yaw_step)%360.
        gait=(round(p.gait*8.)%8)/8.
        stride=round(p.stride*4.)/4.
        rear=round(p.rear*4.)/4.
        jaw=round(p.jaw*4.)/4.
        tone=round(a.depth*2.)/2.
        snap = row == 'attack_side' and WINDUP_FRAMES <= i < WINDUP_FRAMES + CONTACT_FRAMES and a in ANTS[-3:]
        key=(a.caste,a.size,yaw,gait,stride,rear,jaw,tone,snap)
        with c.part(a.name,at=(p.x,p.y),key=key):
            if not c.cached:paint_ant(c,*key)
    frame=c.finish()
    if row=='death':
        t=frame_phase(i,n,False)
        frame=rigdoc.faded_canvas(frame,1.-smoothstep(max(0.,(t-.40)/.60)))
    return frame


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True); transforms={}
    # Every track is a small pose raster, not a separately published leg.
    # The colony placement may tween through changes of the ant's pose art.
    tween_rows=['idle','walk','notice','windup','attack_side','hit','death']
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={row:row for row,_,_ in ROWS},parts=True,
        attack_hitboxes={'attack_side': bite_hitbox()},
        frame_transform_out=transforms,tween_rows=tween_rows,pose_tracks=[a.name for a in ANTS])
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,tween_rows=tween_rows)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
