"""Shared spatial skeleton and animation contract for historical humanoids.

A design supplies proportions, palette, equipment poses and costume painters.
The rig owns contact trajectories, solved joints and attachments. The action
clock follows the catalog move, including the separately pinned windup row.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from typing import Callable

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (lerp_tuple as mix, rotate_point as rot, smoothstep as smooth,
                              frame_phase as phase, yaw_camera, sub as sub2)
from ...authoring.facing_rows import FacingRows
from ...chargen.geometry import add3 as add, sub3 as sub, scale3 as mul, norm3
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (400, 320)
CX, GROUND = 199.5, 288.
SIDE_YAW = 16.
TURN_YAWS = (164., 146., 128., 110., 90., 70., 52., 34., 16.)
LOOPS = {'idle', 'walk', 'windup', 'death_idle'}


@dataclass(frozen=True)
class Material:
    base: str
    light: str
    shade: str


@dataclass(frozen=True)
class Proportions:
    thigh: float
    shin: float
    upper: float
    fore: float
    shoulder_height: float
    shoulder_width: float
    hip_width: float
    torso_depth: float
    head_height: float
    head_width: float
    head_depth: float
    arm_width: float
    leg_width: float
    head_y: float
    foot_length: float = 17.


@dataclass(frozen=True)
class Stance:
    # Wrist offsets from hip, in sagittal, coronal, vertical coordinates.
    grip: tuple[float, float, float]
    off: tuple[float, float, float]
    angle: float
    lean: float = 0.
    crouch: float = 0.
    spread: float = 6.


@dataclass(frozen=True)
class Design:
    name: str
    proportions: Proportions
    skin: Material
    cloth: Material
    trousers: Material
    boot: Material
    gait: Gait
    walk_ms: int
    walk_lean: float
    idle: Stance
    ready: Stance
    load: Stance
    strike: Stance
    timing: tuple[int, int, int]
    sample_ms: int
    weapon: str
    offhand: str
    body_box: tuple[int, int, int, int]
    cape: Material | None = None
    two_handed: bool = False
    rest_cant: float = 0.
    # Optional (raise duration, release duration), in milliseconds. A move
    # that supplies these timings animates through startup, not just a tell.
    windup_motion: tuple[int, int] | None = None
    # Mid-swing displacement of the grip, keeping a heavy weapon clear of
    # the chest and giving its hands a curved rather than straight path.
    strike_arc: tuple[float, float, float] = (0., 0., 0.)
    # Optional gesture choreography in the same skeletal/stance space. This
    # is for a character's acting, not a second solver or renderer.
    stance_adjust: Callable[[Design, Pose, Stance], Stance] | None = None
    # The brain pins the ranged tell on a global clock; the release row is
    # sampled from the actual projectile-release animation timer.
    ranged_release_ms: int = 0


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    walk: float = 0.
    notice: float = 0.
    load: float = 0.
    strike: float = 0.
    hurt: float = 0.
    fall: float = 0.
    fade: float = 1.
    elapsed: float = 0.
    active: bool = False
    ranged: bool = False


def projection(yaw):
    # Convert this family's (forward, lateral, down) coordinates to the
    # common camera's (lateral, down, forward) coordinate convention.
    project, _ = yaw_camera(90.-yaw, CX, depth_to_y=.11)
    return lambda x,z,y: project((-z,y,x))


def projected_vector(P, v):
    return sub2(P(*v), P(0., 0., 0.))


def facing_plan(d):
    w, a, r = d.timing
    base = [('idle', 8, 110), ('walk', 12, d.walk_ms), ('turnaround', 9, 55),
            ('notice', 7, 70), ('windup', 4, 100),
            ('attack_side', (w+a+r)//d.sample_ms, d.sample_ms),
            ('hit', 6, 65), ('death', 14, 80), ('death_idle', 1, 200)]
    assert (w+a+r) % d.sample_ms == 0
    if d.windup_motion is not None:
        lift, release = d.windup_motion
        assert 0 < lift <= w - release and release > 0
        # The engine pins startup using elapsed seconds and a looping clock.
        # Pad past its end with duplicate contact poses, so neither the last
        # interpolated sample nor floating-point rounding can wrap to idle.
        n = math.ceil(w/d.sample_ms) + 2
        base[4] = ('windup', n, d.sample_ms)
        # The brain's preceding tell is on a global clock, not swing time.
        # Hold a separate ready stance there rather than looping the chop.
        base.append(('brain_windup', 1, 100))
    if d.ranged_release_ms:
        base.append(('shoot', math.ceil(d.ranged_release_ms/d.sample_ms), d.sample_ms))
        if not any(name == 'brain_windup' for name,_,_ in base):
            base.append(('brain_windup', 1, 100))
    return FacingRows.from_animations({name:{'frames':n,'duration_ms':ms}
                                       for name,n,ms in base},None,alternate=True)


def rows(d):
    return facing_plan(d).rows()


def attack_pose(d, ms):
    w, a, r = d.timing
    if ms < w and d.windup_motion is not None:
        lift, release = d.windup_motion
        # Lift from the ready stance, brace overhead, then accelerate the
        # weapon towards contact. The load/strike values are weights, so
        # the armor, cape and hand effects also leave the loaded pose
        # continuously instead of popping at the active boundary.
        loaded = smooth(ms / lift)
        striking = smooth((ms - (w - release)) / release)
        return Pose(notice=1., load=loaded*(1.-striking), strike=striking,
                    elapsed=ms/(w+a+r))
    elif ms < w:
        # This part is normally hidden by the pinned windup clip. End the
        # anticipatory trajectory at the same pose that clip holds.
        release = smooth((ms - (w - d.sample_ms))/d.sample_ms)
        return Pose(load=1.-release, strike=release, elapsed=ms/(w+a+r))
    elif ms < w+a:
        return Pose(strike=1., active=True, elapsed=ms/(w+a+r))
    else:
        u = smooth((ms-w-a)/r)
        return Pose(strike=1.-u, elapsed=ms/(w+a+r))


def pose(d, row, i, n):
    t = phase(i, n, row in LOOPS)
    if row == 'idle': return Pose(cycle=t)
    elif row == 'walk': return Pose(cycle=t, walk=1.)
    elif row == 'turnaround': return Pose()
    elif row == 'notice': return Pose(notice=smooth(t/.35), elapsed=t)
    elif row == 'brain_windup':
        return Pose(notice=1., load=1., ranged=True) if d.ranged_release_ms else Pose(notice=1.)
    elif row == 'shoot' and d.ranged_release_ms:
        return Pose(strike=1.-smooth(t), ranged=True, elapsed=t)
    elif row == 'windup':
        if d.windup_motion is None:
            return Pose(load=1., cycle=t)
        else:
            return attack_pose(d, min(i*d.sample_ms, d.timing[0]))
    elif row == 'attack_side':
        ms=i*d.sample_ms
        # A frame spanning the active-start boundary must already show the
        # hit pose. Startup is pinned separately, so this cannot show early.
        if ms < d.timing[0] < ms+d.sample_ms:
            ms=d.timing[0]
        return attack_pose(d,ms)
    elif row == 'hit': return Pose(hurt=math.sin(math.pi*t), elapsed=t)
    elif row == 'death': return Pose(fall=smooth(t/.76), fade=1.-smooth((t-.76)/.24), elapsed=t)
    elif row == 'death_idle': return Pose(fall=1., fade=0., elapsed=1.)
    else: raise ValueError(row)


def blend(a, b, u):
    return Stance(mix(a.grip,b.grip,u), mix(a.off,b.off,u), a.angle+(b.angle-a.angle)*u,
                  a.lean+(b.lean-a.lean)*u, a.crouch+(b.crouch-a.crouch)*u,
                  a.spread+(b.spread-a.spread)*u)


def stance(d, p):
    s = blend(d.idle, d.ready, p.notice)
    # Load and strike are simultaneous weights during release, not two
    # successive blend fractions. Renormalize the non-strike contribution
    # before the final blend, so a loaded chop does not detour via idle.
    if p.strike < 1.:
        s = blend(s, d.load, min(1., p.load/(1.-p.strike)))
    s = blend(s, d.strike, p.strike)
    if p.load and p.strike:
        s = replace(s, grip=add(s.grip, mul(d.strike_arc, math.sin(math.pi*p.strike))))
    return d.stance_adjust(d,p,s) if d.stance_adjust else s


def body_geometry(d, p):
    q = d.proportions
    s = stance(d,p)
    cyc = math.tau*p.cycle
    lean = s.lean + d.walk_lean*p.walk - 20*p.hurt - 78*p.fall
    breath=0. if d.two_handed else .45
    bob = (2.6*abs(math.sin(2*cyc))*p.walk + breath*math.sin(cyc)*(1-p.walk)*(1-p.load))
    normal_y=GROUND-9-(q.thigh+q.shin)+2.7+s.crouch+bob+3*p.walk
    hip = (4*p.strike-5*p.hurt-11*p.fall, 0.,
           normal_y+(GROUND-14.-normal_y)*p.fall)
    def B(x,z,y):
        xx,yy = rot((x,y), lean)
        return add(hip,(xx,z,yy))
    return hip, lean, B


def leg_geometry(d,p,side):
    q = d.proportions
    s = stance(d,p)
    _,_,B = body_geometry(d,p)
    root = B(0.,side*q.hip_width,0.)
    dx,lift = d.gait.foot_offset(p.cycle,0. if side==1 else .5)
    # The locomotion system moves the whole actor. Do not bake the gameplay
    # lunge displacement into the animation a second time.
    rest_x=side*s.spread+p.walk*dx
    fallen_x=(q.thigh+q.shin)*.79+side*7.-11.
    goal = (rest_x+(fallen_x-rest_x)*p.fall,side*(q.hip_width+1.),GROUND-9.-p.walk*lift-2*p.fall)
    knee,ankle = two_bone_ik_spatial(root,goal,q.thigh,q.shin,(1.,side*.10,0.),extension_margin=.3)
    return (root,knee,ankle),p.walk*lift


def fit_shared_grip(centre, axis, anchors, offsets, reach):
    """Project the common shaft pivot into both reachable balls.

    Each wrist is centre + offset*axis. Project the pivot, not the wrists
    independently, so a two-handed weapon cannot slide out of either fist.
    """
    balls = [sub(a,mul(axis,o)) for a,o in zip(anchors,offsets)]
    for _ in range(32):
        for ball in balls:
            v = sub(centre,ball)
            length = math.sqrt(sum(x*x for x in v))
            if length > reach:
                centre = add(ball,mul(v,reach/length))
    return centre


def arms_geometry(d,p):
    q = d.proportions
    s = stance(d,p)
    hip,lean,B = body_geometry(d,p)
    shoulders = {side:B(0.,side*q.shoulder_width,-q.shoulder_height) for side in (-1,1)}
    cyc=math.tau*p.cycle
    swing = math.sin(cyc)*p.walk
    # Weapon directions live in the actor's sagittal plane. The same shaft
    # projects into a front view; depth is not recovered by mirroring a sprite.
    deg = s.angle + 4*swing + 12*p.hurt
    deg += (7.-deg)*p.fall
    a = math.radians(deg)
    cant=d.rest_cant*(1-max(p.load,p.strike,p.fall,p.hurt,p.notice))
    planar=math.sqrt(1-cant*cant)
    axis = (math.cos(a)*planar,cant,math.sin(a)*planar)
    grip = add(hip,add(s.grip,(2*swing,0.,-2*p.hurt)))
    off = add(hip,add(s.off,(-5*swing,0.,-4*p.hurt)))
    if d.weapon=='brush' and not max(p.walk,p.load,p.strike,p.notice,p.hurt,p.fall):
        dip=smooth((1-math.cos(cyc))*.5)
        # Solve the pot hand first; the brush's tip follows its opening.
        _,pot=two_bone_ik_spatial(shoulders[1],off,q.upper,q.fore,(-.45,.55,1.),extension_margin=.3)
        dip_axis=(.24,.60,math.sqrt(1-.24**2-.60**2))
        grip=mix(grip,sub(add(pot,(0.,0.,2.)),mul(dip_axis,36.)),dip)
        axis=mix(axis,dip_axis,dip)
        axis=norm3(axis)
    elif d.weapon=='axe' and p.notice and not (p.load or p.strike):
        # Knock the axe haft against the shield rim twice.
        bang=p.notice*max(0.,math.sin(math.tau*p.elapsed*2))
        _,shield_wrist=two_bone_ik_spatial(shoulders[1],off,q.upper,q.fore,(-.45,.55,1.),extension_margin=.3)
        hit_axis=(.22,.80,-math.sqrt(1-.22**2-.80**2))
        hit_grip=sub(add(shield_wrist,(0.,-2.,-20.)),mul(hit_axis,48.))
        grip=mix(grip,hit_grip,bang)
        axis=mix(axis,hit_axis,bang)
        axis=norm3(axis)
    if d.two_handed:
        offsets = (-8.,8.)
        grip = fit_shared_grip(grip,axis,[shoulders[-1],shoulders[1]],offsets,q.upper+q.fore-.8)
        goals = {-1:add(grip,mul(axis,offsets[0])),1:add(grip,mul(axis,offsets[1]))}
    else:
        goals = {-1:grip,1:off}
    result={}
    for side in (-1,1):
        root=shoulders[side]
        # A two-handed overhead arc needs an outward elbow plane. The
        # downward pole used by a loose one-handed stance becomes almost
        # parallel to the upper arm when the shaft passes the face.
        pole=(.4,side, .4) if d.two_handed else (-.45,side*.55,1.)
        elbow,wrist=two_bone_ik_spatial(root,goals[side],q.upper,q.fore,pole,extension_margin=.3)
        result[side]=(root,elbow,wrist)
    if not d.two_handed:
        grip=result[-1][-1]
    return result,grip,axis


TRACK_PARENTS={'head':'torso','collar':'torso','skirt':'torso','cape':'torso','scarf':'head',
               'weapon':'arm_-1_hand','offhand':'arm_+1_hand'}
for side in (-1,1):
    for limb,end in [('leg','foot'),('arm','hand')]:
        prefix=f'{limb}_{side:+d}'
        TRACK_PARENTS[prefix+'_upper']='torso'
        TRACK_PARENTS[prefix+'_lower']=prefix+'_upper'
        TRACK_PARENTS[prefix+'_'+end]=prefix+'_lower'


def track_parents(d):
    if not d.two_handed:
        return TRACK_PARENTS
    # This is a closed kinematic chain, not two independent open FK arms.
    # The shaft is the shared parent of both gripping hands. Forearms are
    # painted wrist-first so their wrist end stays welded to each hand even
    # during runtime tweening. Upper arms remain attached to the torso.
    parents=dict(TRACK_PARENTS, weapon='torso')
    for side in (-1,1):
        name=f'arm_{side:+d}'
        parents[name+'_hand']='weapon'
        parents[name+'_lower']=name+'_hand'
    return parents


def actor_metadata(meta,d,preset):
    w,a,r=d.timing
    meta['actions']={'default_preset':preset}
    meta['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
    meta['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[
        {'t':w/(w+a+r),'event':'hitbox_active_start','source':d.name+'.melee'},
        {'t':(w+a)/(w+a+r),'event':'hitbox_active_end','source':d.name+'.melee'}]}
    return meta


def render_frame(module,d,row,i,n):
    from ._history_humanoid_art import paint
    left=row.endswith('~mirrored')
    base=row.removesuffix('~mirrored')
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    p=pose(d,base,i,n)
    c=PartScene(module,subpixel=True)
    if p.fade<=0:
        return c.finish()
    paint(c,d,p,yaw,costume=getattr(module,'COSTUME',None))
    if p.fall:
        c.align_ground(GROUND+1,weight=smooth(p.fall))
    frame=c.finish()
    return rigdoc.faded_canvas(frame,p.fade) if p.fade<1 else frame


def publish(module,d,out_dir,**opts):
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    plan=facing_plan(d)
    animation_rows=plan.rows()
    mirror=plan.mirror_of
    parents={**track_parents(d), **getattr(module,'EXTRA_TRACK_PARENTS',{})}
    tweens=plan.tween_rows(('idle','walk','windup','attack_side','hit','death','shoot'))
    outputs=build_sheet(target=d.name,rows=animation_rows,render_fn=module._render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=module.ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(d.body_box,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in animation_rows if r not in mirror},mirror_of=mirror,parts=True,
        frame_transform_out=transforms,track_parents=parents,tween_rows=tweens)
    parts=publish_rig_flipbook(d.name,animation_rows,module._render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=parents,require_parts=True)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
