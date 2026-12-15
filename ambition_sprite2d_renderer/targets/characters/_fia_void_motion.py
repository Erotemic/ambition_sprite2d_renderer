"""Fia's two powered looks, posed on the existing shared humanoid skeleton.

Idle/social stance and locomotion presentation are authored separately from
combat contact choreography. Nothing here changes the base body or clip timing.
"""
from dataclasses import replace
import math
from ...chargen.motion import Kit, build_library
from ...chargen.face import face_channels


VOID_ROWS = ('talk_determined', 'talk_angry', 'talk_smug', 'talk_pained', 'taunt')


def void_library(fig, *, descent=False):
    lib = build_library(fig)
    k = Kit(fig)
    R, L = 'right', 'left'
    # Both soles are on the same ground reference. Use stagger and lateral
    # spread, not a raised root, to get the silhouette of a powerful stance.
    rf = k.foot(R, .075 if not descent else .09, out=.075 if not descent else .105)
    lf = k.foot(L, -.085 if not descent else -.10, out=.075 if not descent else .105)

    def stance(t, face='determined'):
        s = math.sin(math.tau*t)
        if descent:
            rh=k.hand(R, .17, .91+.006*s, .33, pole=(.22,.20,-1.), wrist=2)
            lh=k.hand(L, .22, .89-.006*s, .33, pole=(.22,.20,-1.), wrist=-2)
            return k.pose(root=(0,-.005-.0015*s,0),lean=-2,head=(-7+1.2*s,0),
                          rf=rf,lf=lf,rh=rh,lh=lh,face=face,open_right=1.,open_left=1.)
        rh=k.hand(R, -.06,.974+.004*s,.12,pole=(.18,.25,-1.),wrist=-2)
        lh=k.hand(L, .28,.90-.009*s,.14,pole=(.24,.25,-1.),wrist=3)
        return k.pose(root=(-.006,-.005-.0015*s,.009),lean=-1.0,side=-1.0,
                      head=(-2+1.3*s,1.5),rf=rf,lf=lf,rh=rh,lh=lh,face=face,
                      open_left=1.)

    idle=[(i/4, stance(i/4)) for i in range(5)]
    for name in ('idle','idle_side','idle_back'):
        lib[name]=replace(lib[name],keys=idle)
    # Walk keeps the exact original root/feet. Only the arm swing, gaze and
    # posture of the upper body change; contact cadence stays intact.
    for name in ('walk','walk_toward','walk_away'):
        def walking(p):
            hands={side:replace(h,at=(h.at[0]*1.24, h.at[1]*.94,h.at[2]*.62))
                   for side,h in p.hands.items()}
            return replace(p,hands=hands,head=(-4,0),face=face_channels('determined'),
                           extra={**p.extra,'open_left':float(descent),'open_right':float(descent)})
        lib[name]=replace(lib[name],keys=[(t,walking(p)) for t,p in lib[name].keys])
    # Preserve each speech viseme. The shoulders and hands perform the
    # original gesture in a more deliberate, anchored stance.
    for name in ('talk',)+tuple(r for r in VOID_ROWS if r.startswith('talk_')):
        keys=[]
        for t,p in lib[name].keys:
            q=stance(t)
            hands=dict(q.hands); hands[R]=p.hands[R]
            keys.append((t,replace(q,hands=hands,head=(q.head[0]+p.head[0],0),face=p.face,
                                   extra={**q.extra,**p.extra})))
        lib[name]=replace(lib[name],keys=keys)
    # A dramatic non-contact display uses the existing taunt row, so no
    # combat hitboxes or abilities are reauthored here.
    start=stance(0)
    gather=k.pose(root=(0,-.055,0),lean=7,head=(12,0),rf=rf,lf=lf,
                  rh=k.hand(R,.48,.24,.04,pole=(.55,.5,-.4)),
                  lh=k.hand(L,.45,.28,.04,pole=(.55,.5,-.4)),face='determined')
    release=k.pose(root=(0,-.018,0),lean=-8,head=(-13,0),rf=rf,lf=lf,
                   rh=k.hand(R,.42,.12,.66,pole=(.4,.4,-.65)),
                   lh=k.hand(L,.32,.36,.75,pole=(.45,.4,-.6)),
                   face='angry',vis='a',open_right=1.,open_left=1.)
    lib['taunt']=replace(lib['taunt'],keys=[(0,start),(.26,gather),(.52,release),(.77,release),(1,start)])
    return lib
