"""Local anatomical parts and joint placement for the imp family.

The side rigs keep their original joint trajectories. A finite set of local
wing, tail and expression shapes handles organic deformation. Draw transforms
carry the body pitch, joint angles and bone lengths, not unique frame images.
"""
from __future__ import annotations

import math
from types import SimpleNamespace
from PIL import Image

from ...authoring.part_scene import PartScene
from ...authoring.rig import add, sub, rotate_point as rot, lerp_tuple as mix
from ...core.curves import bezier
from ...authoring import rigdoc


def quant(value, step):
    return round(value / step) * step


class ImpScene(PartScene):
    """Place model-space parts in the frame of the imp or woodland actor."""

    _cache = {}
    center = (220, 190)
    local_size = (440, 380)
    ink_margin = 6

    def __init__(self, target, size, origin, pitch=0.):
        super().__init__(SimpleNamespace(TARGET_NAME=target, FRAME_SIZE=size), subpixel=True)
        self.origin, self.pitch = origin, pitch

    def part(self, name, anchor=(0., 0.), *, key=None, at=None,
             degrees=None, scale_y=1., parent=None):
        return super().part(
            name, anchor, key=(name, key) if key is not None else None,
            at=at, degrees=degrees, scale_y=scale_y, parent=parent,
        )

    def _world_pose(self, at, degrees):
        return add(self.origin, rot(at, self.pitch)), degrees + self.pitch

    def finish(self, opacity=1.):
        frame = super().finish()
        return rigdoc.faded_canvas(frame, opacity) if opacity < 1. else frame


def bone(c, name, a, b, ra, rb, color, light, edge, *, bulk=1.,
         reference_length=None, detail=None, detail_key=None, cap=False, overlap=.66):
    """Overlapping soft contours. A local-axis scale lands the distal joint.

    A clothing/armor painter may decorate the same local raster via
    ``detail(scene, reference_length)``. Give it a cache key containing its
    material and shape parameters. The default anatomy and cache keys are
    unchanged for callers without decoration.

    ``cap`` rounds and inks the proximal end, for a joint whose outer side
    shows when it bends. The segment above it must draw over this one, with
    an ``overlap`` past the joint that is shorter than the cap.
    """
    dx,dy=sub(b,a)
    length=max(.5,math.hypot(dx,dy))
    # A stable rest length per anatomical track avoids per-sample textures.
    L=max(8., 3.2*(ra+rb)) if reference_length is None else reference_length
    angle=math.degrees(math.atan2(-dx,dy))
    key=(ra,rb,color,light,bulk)
    if detail is not None or reference_length is not None:
        key=('decorated_bone',key,edge,L,detail_key)
    if cap or overlap!=.66:
        key=('jointed_bone',key,cap,overlap)
    with c.part(name,key=key,at=a,degrees=angle,scale_y=length/L):
        if c.cached:return
        # Slight overlap hides the joint end cap beneath the proximal piece.
        top=-min(ra*.62,L*.19); bottom=L+min(rb*overlap,L*.22)
        left=bezier((-ra*.68,top),(-ra*bulk,L*.23),(-rb*1.03,L*.73),(-rb*.83,bottom),n=14)
        right=bezier((ra*.68,top),(ra*bulk,L*.23),(rb*1.03,L*.73),(rb*.83,bottom),n=14)
        if cap:
            ink=max(1.3,ra*.19)
            c.disk((0,0),ra*.90+ink,edge,None);c.disk((0,0),ra*.90,color,None)
        c.poly(left+right[::-1],color,None,1.)
        c.line(left[1:-1],edge,max(1.3,ra*.19))
        c.line(right[1:-1],edge,max(1.3,ra*.19))
        if light:
            c.line([mix(x,y,.26) for x,y in zip(left,right)][2:-3],light,max(.8,ra*.18))
        if detail is not None:
            detail(c,L)


def chain(c, name, joints, widths, color, light, edge, bulk=1.):
    # Distal first so the upper muscle overlaps the elbow or knee seam.
    a,b,d=joints
    ra,rb,rd=widths
    bone(c,name+'_lower',b,d,rb,rd,color,light,edge,bulk=1.12)
    bone(c,name+'_upper',a,b,ra,rb,color,light,edge,bulk=bulk)


def reflect(frame, box):
    out=Image.new('RGBA',frame.size)
    rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(frame),
                           (box[0]+box[2]-frame.width,0))
    return out


def turn_frame(i,n,idle,front,quarter,box):
    assert n==5
    if i==2:
        return front()
    frame=quarter() if i in (1,3) else idle()
    return reflect(frame,box) if i<2 else frame


# Parent-relative interpolation keeps a child's pivot on its carrying limb.
# The authored front and quarter views step; the side tracks can be tweened.
TRACK_PARENTS = {'head': 'torso', 'face': 'head', 'tail': 'torso'}
for side in ('near', 'far'):
    TRACK_PARENTS[side+'_wing'] = 'torso'
    for limb, end in (('arm', 'hand'), ('leg', 'foot')):
        prefix=side+'_'+limb
        TRACK_PARENTS[prefix+'_upper']='torso'
        TRACK_PARENTS[prefix+'_lower']=prefix+'_upper'
        TRACK_PARENTS[prefix+'_'+end]=prefix+'_lower'
