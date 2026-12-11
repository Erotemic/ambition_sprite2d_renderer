"""Authoring helpers for a one-knee pose and fixed-stage hand reaches.

These produce ordinary body-specific poses for the projected FK compiler.
No physics, collision geometry, or runtime constraints are implied.
"""
from dataclasses import replace
import math

from .geometry import add3, sub3, scale3, norm3
from .pose3d import WorldHand, solve_reachable3


def kneeling_pose(kit, *, front='right', front_step=.48, rear_step=-.44,
                  spread=.07, toe=48., knee_clearance=None, forward=.04, **kw):
    """Lower the pelvis until the trailing knee is just above the sole plane.

    Scale the stance by the actual leg lengths, and lift the rear ankle for
    its tilted shoe. The front ankle remains on its normal ground plane.
    This is a symmetric sagittal authoring construction, not dynamic balance.
    """
    if front not in ('right','left'):
        raise ValueError('invalid leading leg')
    rear='left' if front=='right' else 'right'
    f=kit.fig; j=f.joints
    clearance=.10*kit.L if knee_clearance is None else knee_clearance
    if not math.isfinite(clearance) or clearance<=0.:
        raise ValueError('knee clearance must be positive')
    t=sub3(j[rear+'_toe'],j[rear+'_ankle']); a=math.radians(toe)
    lift=max(0., (t[1]*math.cos(a)+t[2]*math.sin(a)-t[1])/kit.L)
    feet={front:kit.foot(front,front_step,out=spread),
          rear:kit.foot(rear,rear_step,lift,out=spread,toe=toe)}
    ankle=add3(j[rear+'_ankle'],feet[rear].at)
    def knee_y(drop):
        hip=add3(j[rear+'_hip'],(0.,drop*kit.H,forward*kit.H))
        knee,_=solve_reachable3(hip,ankle,kit.rest.th[rear],kit.rest.sh[rear],feet[rear].pole)
        return knee[1]
    target=f.sole_y-clearance
    # A very deep crouch can fold the knee back up again. Find the
    # first descending crossing instead of assuming global monotonicity.
    bracket=next(((i*.01,(i+1)*.01) for i in range(40)
                  if knee_y(i*.01)<=target<=knee_y((i+1)*.01)),None)
    if bracket is None:
        raise ValueError('kneeling stance cannot reach knee clearance')
    lo,hi=bracket
    for _ in range(28):
        mid=(lo+hi)/2
        if knee_y(mid)<target:lo=mid
        else:hi=mid
    return kit.pose(root=(forward,-(lo+hi)/2,0.),rf=feet['right'],lf=feet['left'],**kw)


def reach_world(pose, side, wrist, *, weight=1.):
    """Blend a wrist toward a fixed stage point rather than the moving trunk."""
    if side not in ('right','left'):
        raise ValueError('invalid reaching hand')
    return replace(pose,world_hands={**pose.world_hands,side:WorldHand(tuple(wrist),weight)})


def fit_contact_ray(view, shoulder, target, reach):
    """Nearest reachable depth on the same projected contact ray, if possible.

    A painted, rotated/squashed torso approximates the true 3D shoulder.
    Compensating its 2D position can make the nominal contact too far away.
    Change only the unobservable depth needed to fit within the real arm
    reach. If even the closest point on the ray is outside that reach, the
    normal limb solver will clamp it; do not stretch either segment.
    """
    ray=norm3((view.s,view.sp,-view.c))  # exactly in View.project's null space
    delta=sub3(target,shoulder)
    along=sum(a*b for a,b in zip(delta,ray))
    perpendicular=sub3(delta,scale3(ray,along))
    depth_limit=math.sqrt(max(0.,reach*reach-sum(v*v for v in perpendicular)))
    adjusted=max(-depth_limit,min(depth_limit,along))
    return add3(target,scale3(ray,adjusted-along))
