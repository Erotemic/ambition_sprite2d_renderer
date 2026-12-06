"""Quiet, precise social gestures for an inventor.

The shared 3D pose library remains the source of all traversal and combat.
These poses use body-relative wrist targets, so all views see the same motion.
"""
from dataclasses import replace
from .motion import _seq, _cycle, _even


def apply_profile(k, clips):
    r, l = "right", "left"

    def rest(side, fwd=.015, out=.065):
        # A long reach prevents the IK elbow from flaring to the side.
        return k.hand(side, fwd, .995, out, pole=(.02, .1, -1.))

    def pose(*, rh=None, lh=None, open_r=False, open_l=False, **kw):
        return k.pose(rh=rh or rest(r), lh=lh or rest(l, -.02, .045),
                      relaxed_right=1., relaxed_left=1.,
                      open_right=float(open_r), open_left=float(open_l), **kw)

    neutral = pose()
    idle = _cycle([neutral, pose(head=(.6, .8)), pose(head=(1.1, .2), blink=1.),
                   pose(head=(.4, -.5))])
    for name in ("idle", "idle_side", "idle_back"):
        clips[name] = replace(clips[name], keys=idle, frames=12, ms=150)
    # Talk with an open hand near the waist. The other arm stays at rest.
    for name, clip in list(clips.items()):
        if name != "talk" and not name.startswith("talk_"):
            continue
        emotion = name.removeprefix("talk_") if name != "talk" else "neutral"
        poses = []
        for g, vis in zip((0., .45, .85, .75, .35, 0.), ("a", "rest", "e", "o", "m", "a")):
            poses.append(pose(rh=k.hand(r, .12+.39*g, .96-.49*g, .09+.10*g,
                                       pole=(.08, .85, -.7), wrist=-8*g),
                              head=(-2*g, 1.4*g), face=emotion, vis=vis, open_r=g>.35))
        clips[name] = replace(clip, keys=_cycle(poses), frames=12, ms=80)
    thought = pose(rh=k.hand(r,.32,-.12,.01,pole=(.25,.85,-.25),wrist=-12),
                   head=(5.,2.), face="look_up")
    clips["think"] = _seq("think", 12, 140, True, _cycle([thought, replace(thought,head=(6.,3.)),thought]), view="front_3q", cat="social")
    # The two wrists meet at the cuff. It is a gesture, not an item grip.
    cuff = pose(rh=k.hand(r,.38,.64,-.19,pole=(.08,.85,-.7)),
                lh=k.hand(l,.18,.63,-.38,pole=(.08,.85,-.7)), head=(13.,0.))
    clips["adjust_cuffs"] = _seq("adjust_cuffs", 12, 90, False,
        _even([neutral,cuff,replace(cuff,head=(15.,1.)),cuff,neutral]), view="front_3q",cat="social")
    inspect = pose(rh=k.hand(r,.66,.36,.11,pole=(.08,.85,-.7),wrist=-18),
                   head=(8.,-2.),face="surprised",open_r=True,inventor_spark_vis=1.)
    clips["inspect_palm"] = _seq("inspect_palm", 16, 90, False,
        _even([neutral,inspect,replace(inspect,head=(10.,0.),extra={**inspect.extra,"inventor_spark_vis":.45}),inspect,neutral]),view="front_3q",cat="social")
    behind = pose(lh=k.hand(l,-.25,.88,-.17,pole=(.08,.45,-.85)), head=(-1.,1.))
    clips["contemplative_idle"] = _seq("contemplative_idle", 12, 150, True,
        _cycle([behind,replace(behind,head=(1.,2.)),behind]),view="front_3q",cat="idle")
    excited = pose(rh=k.hand(r,.64,.31,.22,pole=(.12,.85,-.7)),
                   lh=k.hand(l,.48,.51,.18,pole=(.12,.85,-.7)),face="happy",vis="a",open_r=True,open_l=True, head=(-5.,0.))
    clips["explain_excited"] = _seq("explain_excited", 12, 90, False,
        _even([neutral,excited,replace(excited,head=(-7.,2.)),excited,neutral]),view="front_3q",cat="social")
