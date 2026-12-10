"""A first reusable poised social acting profile on the native 3D library.

Only ordinary social clips change. All travel, combat and contact poses keep
exactly their shared authored keys. Angles and reach are body-relative.
"""
from dataclasses import replace

from ...chargen.motion import Kit, build_library, _cycle


def social_library(fig):
    k=Kit(fig)
    clips=build_library(fig)
    r,l='right','left'
    def rest(side):
        return k.hand(side,.025 if side==r else -.025,.985,.045,
                      pole=(.06,.15,-1.))
    def pose(*,rh=None,lh=None,open_r=False,open_l=False,**kwargs):
        return k.pose(rh=rh or rest(r),lh=lh or rest(l),
                      relaxed_right=1.,relaxed_left=1.,
                      open_right=float(open_r),open_left=float(open_l),**kwargs)
    idle=pose(head=(-1.,.8),side=-.8)
    keys=_cycle([idle,pose(head=(-1.5,1.8),side=-1.1),
                 pose(head=(-.8,.5),side=-.8,blink=1.),idle])
    for name in ('idle','idle_side','idle_back'):
        if name in clips:clips[name]=replace(clips[name],keys=keys)
    for name,clip in list(clips.items()):
        if name!='talk' and not name.startswith('talk_'):continue
        emotion=name.removeprefix('talk_') if name!='talk' else 'neutral'
        # The gesture is lateral AND forward in world space, rather than
        # a view-dependent cheat; the other arm remains calmly at rest.
        poses=[]
        for g,vis in zip((0.,.38,.82,1.,.64,.20),('rest','a','e','o','m','a')):
            target=k.hand(r,.07+.42*g,.97-.55*g,.05+.23*g,
                          pole=(.17,.9,-.60),wrist=-12*g)
            poses.append(pose(rh=target,head=(-1.-2.6*g,1.+2.3*g),
                              side=-.8,face=emotion,vis=vis,open_r=g>.28))
        clips[name]=replace(clip,keys=_cycle(poses))
    if 'think' in clips:
        thought=pose(rh=k.hand(r,.40,.03,.02,pole=(.30,.85,-.35),wrist=-7),
                     head=(6.,2.),face='smug')
        clips['think']=replace(clips['think'],keys=_cycle([thought,replace(thought,head=(7.,3.)),thought]))
    return clips
