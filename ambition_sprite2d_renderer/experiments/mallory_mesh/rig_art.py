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
                 skin=0, hair_materials=(), outline=.032):
        self.size=size
        self.pitch=pitch
        self.skin=skin
        self.ink=ink
        self.mesh=meshes[0][0]
        self.surface=Surface(self.mesh)
        self.mask,n,world,mat,self.right,self.cam,self.scale=geo.raster(
            meshes,yaw,size=size,ss=1,pitch=pitch)
        self.world=world
        self.mat=mat
        self.origin=(size*.5,size*.055)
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

    def svg(self, image, ctx, *, anchor_y, scale_cm, mirror=False):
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
        return fragment(image,transform)
