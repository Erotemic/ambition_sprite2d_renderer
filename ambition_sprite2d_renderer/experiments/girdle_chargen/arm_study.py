"""Opt-in constrained gesture, not a change to Girdle's approved idle."""
from dataclasses import replace

from ...chargen.arm_constraints import ArmGoal, ArmModel, Box, loft_bounds, plan_arm_path
from ...chargen.drawkit import make_ctx
from ...chargen.garment import outer_shell
from ...chargen.svgout import Canvas
from ...chargen.geometry import VIEWS, add3
from ...chargen.motion import Kit
from . import cartoon_head


def model(fig, side='right'):
    # The native anatomical scaffold is not the painted legacy head. Use
    # an enclosing box based on the widest front and side silhouettes,
    # including nose, spectacles and an outline allowance. This study keeps
    # the head still; a turning head needs transformed/union bounds.
    x,y,z=fig.joints['neck']; s=cartoon_head.design_scale(fig)
    head=Box('authored head', (x-12*s,y-26*s,z-13*s),
                             (x+12*s,y+3*s,z+13*s))
    ctx=make_ctx(fig,VIEWS[0],Canvas(1.,(0.,0.)))
    torso=loft_bounds(outer_shell(ctx),'jacket',step=5*fig.k,pad=.35*fig.k)
    m=ArmModel.from_figure(fig,side,torso=torso,views=VIEWS)
    return replace(m,head=(head,)+tuple(p for p in m.head if p.name=='neck'))


def study_path(fig, rest):
    """Exterior wrist waypoints and a distal target below the face.

    A free-hand demonstration, not a claim of exact glasses contact.
    The intermediate elbow branches are chosen by the shared planner.
    """
    m=model(fig); k=Kit(fig); s=m.shoulder
    h=rest.hands['right']; goals=[ArmGoal(add3(s,h.at),h.pole)]
    for fwd,down,out in [(-.24,.82,.10),(-.16,.85,.22),(-.05,.88,.25),
                         (.12,.84,.22),(.24,.77,.21),(.34,.62,.20),
                         (.37,.48,.21),(.37,.40,.16),(.33,.26,.18)]:
        h=k.hand('right',fwd,down,out,pole=(.5,.45,-.8))
        goals.append(ArmGoal(add3(s,h.at),h.pole))
    # Scale the demonstrator landmark with his anatomy. The nominal distal
    # point is well below and in front of the bespoke head art.
    goals.append(ArmGoal(add3(s,(-6.12*fig.k,-8.45*fig.k,30.61*fig.k)),
                         (-.4,.85,-.1),(.2,-.9,.4),tip=True))
    path=plan_arm_path(m,goals,subdivisions=16)
    return m, path, goals


def study_clip(fig, idle):
    rest=idle.keys[0][1]
    m,path,_=study_path(fig,rest)
    poses=[replace(rest,hands={**rest.hands,'right':sol.hand(m)},
                   extra={**rest.extra,'open_right':1.}) for sol in path]
    # Slow, separate study with a short hold. Idle, talk, walk and think in
    # the ordinary library are untouched. Use the actual return path.
    ascend=[(.10+.34*i/(len(poses)-1),pose) for i,pose in enumerate(poses)]
    keys=[(0.,poses[0]),*ascend,(.56,poses[-1]),
          *[(1.-t,p) for t,p in reversed(ascend[:-1])],(1.,poses[0])]
    return replace(idle,name='arm_study',frames=40,ms=75,keys=keys)
