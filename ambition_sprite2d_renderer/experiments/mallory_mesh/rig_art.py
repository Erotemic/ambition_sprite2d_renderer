"""Bind a sculpted head to the existing chargen vector/rig art contract.

Depth is resolved once per authored view. Facial regions are independent
transparent vector parts, not full-frame raster swaps. The pose library
continues to own expression/viseme/blink channels and head transforms.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageFilter

from ...chargen.flat_art import fragment
from . import geometry as geo
from .surface_ink import Surface, paint_marks


class HeadFrame:
    def __init__(self, meshes, palette, ink, *, yaw, pitch=6., size=420,
                 skin=0, hair_materials=(), outline=.032, paint=None,
                 scale_fraction=.77, origin_fraction=(.5,.055)):
        self.size=size
        self.pitch=pitch
        self.skin=skin
        self.ink=ink
        self.mesh=meshes[0][0]
        self.surface=Surface(self.mesh)
        self.mask,n,world,mat,self.right,self.cam,self.scale=geo.raster(
            meshes,yaw,size=size,ss=1,pitch=pitch,scale_fraction=scale_fraction,
            origin_fraction=origin_fraction)
        self.world=world
        self.mat=mat
        self.origin=tuple(size*f for f in origin_fraction)
        light=self.right*.45-np.array([0,.45,0])+self.cam*.78
        light/=np.linalg.norm(light)
        dot=n@light
        colors=palette[mat,np.digitize(dot,[-.09,.43])].copy()
        x,y,z=world.T
        is_skin=mat==skin
        # Broad cel planes, rather than a patchwork of cheek-normal islands.
        broad=np.column_stack((x/.35,(y-.48)/.72,(z+.045)/.36))
        broad/=np.maximum(np.linalg.norm(broad,axis=1,keepdims=True),1e-10)
        colors[is_skin]=palette[skin,np.digitize((broad@light)[is_skin],[-.08,.43])]
        if paint is not None:
            paint(colors, world, n, mat, light, dot)
        rgba=np.zeros((size,size,4),np.uint8)
        rgba[self.mask,:3]=colors;rgba[self.mask,3]=255
        self.skinmask=np.zeros((size,size),bool)
        self.skinmask[self.mask]=is_skin
        if hair_materials:
            hair=np.zeros((size,size),np.uint8)
            hair[self.mask]=np.isin(mat,hair_materials)*255
            r=max(1,round(.012*self.scale))
            edge=np.asarray(Image.fromarray(hair).filter(ImageFilter.MaxFilter(2*r+1)))>0
            rgba[edge & self.skinmask,:3]=ink
            self.skinmask &= ~(edge & self.skinmask)
        self.base=geo.joined_outline(Image.fromarray(rgba),max(1,round(outline*self.scale)),ink)
        self.depth=np.full((size,size),-np.inf)
        self.depth[self.mask]=world@self.cam
        self.front=is_skin&(n[:,2]>.04)&(z>.10)

    def layer(self, texture, marks):
        """Project authored front-space color and constant-width ink."""
        rgba=np.zeros((self.size,self.size,4),np.uint8)
        x,y,_=self.world.T
        h,w=texture.shape[:2]
        ix=np.clip(((x+.5)*w).astype(int),0,w-1)
        iy=np.clip((y*h).astype(int),0,h-1)
        col=texture[iy,ix].copy()
        col[~self.front]=0
        rgba[self.mask]=col
        rgba[~self.skinmask]=0
        body=Image.fromarray(rgba)
        paint_marks(body,self.surface,marks,depth=self.depth,skinmask=self.skinmask,
                    right=self.right,cam=self.cam,scale=self.scale,
                    origin=self.origin,pitch=self.pitch)
        return body

    def split_materials(self, image, materials):
        """Partition visible inked artwork into a material group and the rest.

        Both parts share the same depth-resolved silhouette and anchor. The
        outline belongs to the adjacent visible material; no second outline
        is drawn along the interior join. This is for parts on the same bone.
        """
        from PIL import ImageFilter
        group=np.zeros((self.size,self.size),bool)
        group[self.mask]=np.isin(self.mat,materials)
        # Assign the exterior ink to the closest adjacent material group.
        # All actual surface pixels retain their depth-buffer classification.
        alpha=np.asarray(image.getchannel('A'))>0
        remaining=alpha & ~self.mask
        selected=group.copy()
        other=self.mask & ~group
        gd=Image.fromarray(group.astype(np.uint8)*255)
        od=Image.fromarray(other.astype(np.uint8)*255)
        while remaining.any():
            gd=gd.filter(ImageFilter.MaxFilter(3));od=od.filter(ImageFilter.MaxFilter(3))
            near_group=np.asarray(gd)>0;near_other=np.asarray(od)>0
            selected |= remaining & near_group & ~near_other
            reached=remaining & (near_group|near_other)
            if not reached.any():
                break
            remaining &= ~reached
        rgba=np.asarray(image)
        a=rgba.copy();b=rgba.copy()
        a[selected]=0;b[~selected]=0
        return Image.fromarray(a),Image.fromarray(b)

    def svg(self, image, ctx, *, anchor_y, scale_cm, mirror=False, opaque_head=False):
        """Bind model units to a single shared centimetre scale at the neck.

        The mesh's origin is aligned with the actual projected neck pivot;
        the same scale is used in every view, no view-dependent resizing.
        """
        ax,ay=ctx.cv.xy(ctx.p(ctx.fig.joints['neck']))
        k=ctx.cv.unit*scale_cm/self.scale
        ox,oy=self.origin
        transform=(f'translate({ax:.6f} {ay:.6f}) '
                   f'scale({-k if mirror else k:.8f} {k:.8f}) '
                   f'translate({-ox:.6f} {-oy-anchor_y*self.scale:.6f})')
        # Only the opaque head gets a continuous ink foundation. Facial
        # alternatives must keep their transparent cutouts for visibility.
        return fragment(image,transform,seam=.95 if opaque_head else .30,
                        backing=('#%02x%02x%02x' % tuple(self.ink)) if opaque_head else None)


def facial_layers(frame, yaw, expressions, facial_art):
    """Use the native expression and viseme parts for any sculpted head."""
    from ...chargen import face
    neutral = expressions['neutral']
    base = frame.base.copy()
    base.alpha_composite(frame.layer(*facial_art(neutral, 'fixed')))
    result = [('head', 50., base, None, None)]
    if abs(yaw) > 100 and abs(yaw) < 260:
        return result
    eye_union = np.zeros((frame.size, frame.size), bool)
    for name, e in expressions.items():
        for region, make_name, z in [('eyes', face.eyes_part, 54.2),
                                      ('brows', face.brows_part, 54.3)]:
            layer = frame.layer(*facial_art(e, region))
            part = make_name(name)
            if region == 'eyes':
                eye_union |= np.asarray(layer.getchannel('A')) > 0
            result.append((part, z, layer, part+'_vis', int(name == 'neutral')))
    for name in face.TALKING:
        for vis in face.VISEMES:
            part = face.mouth_part(name, vis)
            layer = frame.layer(*facial_art(face.with_viseme(expressions[name], vis), 'mouth'))
            result.append((part, 54.6, layer, part+'_vis', int((name,vis) == ('neutral','rest'))))
    cover = np.asarray(base).copy()
    cover[:,:,3] = eye_union.astype(np.uint8)*255
    blink = Image.fromarray(cover)
    blink.alpha_composite(frame.layer(*facial_art(neutral, 'eyes', blink=True)))
    result.append(('face_blink', 55.9, blink, 'face_blink_vis', 0))
    return result


def append_head_parts(ctx, parts, get_frame, get_layers):
    """Keep the sculpt's physical scale and neck alignment in every view."""
    from ...chargen.drawkit import Part
    view = ctx.view
    yaw = -view.yaw if view.mirrored else view.yaw
    frame = get_frame(yaw, view.pitch)
    ys = frame.mesh.vertices[:,1]
    scale_cm = ctx.fig.hh / (ys.max()-ys.min())
    anchor_y = ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/scale_cm
    for name,z,img,channel,default in get_layers(yaw,view.pitch,ctx.fig.spec.face.expression_profile):
        if img.getbbox() is None:
            continue
        art = frame.svg(img,ctx,anchor_y=anchor_y,scale_cm=scale_cm,mirror=view.mirrored,opaque_head=name in ('head','hood_raised','rear_locks'))
        if art.xml:
            parts.append(Part(name,'head',z,[art],name.replace('_',' '),channel,default))
    return parts


def write_sculpted_character(spec, using_art, out_dir, *, rigs, clips,
                             projection, views, include_mirror, library_factory=None):
    """Native clip compilation and true mirrored artwork for a custom sculpt.

    A custom head's asymmetry is not discoverable from the generated hair
    or outfit spec. Build the opposite-facing art explicitly, retaining
    the existing native clip and bone binding contracts.
    """
    from functools import partial
    from pathlib import Path
    from ...chargen import limb_projection, rig
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if projection not in limb_projection.MODES:
        raise ValueError(projection)
    views = tuple(views)
    demand = {v.key:tuple(clips) for v in views} if rigs else None
    callback = None if projection == 'legacy' else partial(limb_projection.compile_clips,mode=projection)
    if library_factory is not None:
        from ...chargen.body import build
        from ...chargen.motion import library_clips
        library = library_factory(build(spec))
        callback = (partial(library_clips,library=library) if projection == 'legacy' else
                    partial(limb_projection.compile_clips,mode=projection,library=library))
    with using_art():
        files = rig.write_character(spec,out_dir,rigs=rigs,include_mirror=False,
                                    clips_by_view=demand,clips=callback)
        if include_mirror:
            opposite = rig.mirrored_views(views)
            drawn = rig.draw_views(spec,opposite)
            svg = out_dir/(rig.slug(spec.name)+'.mirrored.svg')
            svg.write_text(rig.character_svg(spec,opposite,drawn=drawn),encoding='utf8')
            if rigs:
                files.mirrored_rigs.update(rig.build_rigs(spec,svg,out_dir,opposite,
                                                          clips_of=files.rigs,drawn=drawn))
    if rigs and projection != "legacy":
        limb_projection.prepare_art(files.svg_path,files.rigs,mode=projection)
        if include_mirror:
            limb_projection.prepare_art(svg,files.mirrored_rigs,mode=projection)
    return files
