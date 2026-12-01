"""Shared local-raster scene for procedural part-first character authoring."""
from __future__ import annotations

import math
from contextlib import contextmanager

from PIL import Image

from ..core.measure import transformed_visible_bottom
from . import rigdoc
from .common_draw import Canvas
from .rig import add, rotate_point


class PartScene:
    """Record reusable local rasters, in the same order as the preview paint.

    Part placement uses world pixels; art is painted about a local pivot.
    The scene handles recording, caching, rotation and local-axis scaling.
    It does not solve joints or define any character-specific geometry.
    """
    _cache = {}
    s = 3
    # Enough space to draw an entire anatomical part about its local pivot.
    local_size = (512, 360)
    center = (256, 170)

    def __init__(self, module, *, subpixel=False):
        self.module = module
        self.subpixel = subpixel
        self.ops = []
        self._placements = {}
        self.local = None
        self.anchor = None
        self.cached = False

    def bind(self, name, at, *, degrees=0., parent=None):
        """Set a track's evaluated frame before it is painted. Use world pixels."""
        if name in self._placements:
            raise ValueError(f"part {name!r} is already bound")
        self._placements[name] = (at, degrees, parent)

    def attach(self, name, parent, *, offset=(0., 0.), degrees=None):
        """Bind a child in its parent's frame. Angles use screen degrees.

        The parent's paint scale does not change the attachment frame.
        """
        at, parent_degrees, _ = self._placements[parent]
        if offset != (0., 0.):
            at = add(at, rotate_point(offset, parent_degrees))
        world_degrees = parent_degrees if degrees is None else parent_degrees + degrees
        self.bind(name, at, degrees=world_degrees, parent=parent)

    @contextmanager
    def part(self, name, anchor=(0.,0.), *, key=None, at=None,
             degrees=None, scale_y=1., parent=None):
        """Paint a bound track, or supply an evaluated world placement here."""
        bound = name in self._placements
        if bound:
            if at is not None or degrees is not None or parent is not None:
                raise ValueError(f"paint also places bound part {name!r}")
            at, degrees, parent = self._placements[name]
        else:
            at = anchor if at is None else at
            degrees = 0. if degrees is None else degrees
        assert self.anchor is None, name
        self.anchor = anchor
        key = (self.module.TARGET_NAME, key) if key is not None else None
        cache = self._cache.get(key) if key is not None else None
        self.cached = cache is not None
        self.local = None if self.cached else Canvas(self.local_size, self.s)
        try:
            yield
            if cache is None:
                im = self.local.image
                bbox = im.getbbox()
                if bbox is None:
                    return
                x0,y0,x1,y1 = bbox
                assert x0>0 and y0>0 and x1<im.width and y1<im.height, name
                x0 = (x0-6)//self.s*self.s
                y0 = (y0-6)//self.s*self.s
                x1 = math.ceil((x1+6)/self.s)*self.s
                y1 = math.ceil((y1+6)/self.s)*self.s
                pivot = (self.center[0]*self.s-x0, self.center[1]*self.s-y0)
                cache = (im.crop((x0,y0,x1,y1)),pivot)
                if key is not None:
                    self._cache[key] = cache
            dest = tuple(round(v*self.s) if self.subpixel else round(v)*self.s for v in at)
            binding = {"part_parent": parent} if bound or parent is not None else {}
            self.ops.append((name,*cache,dest,degrees,scale_y,binding))
        finally:
            self.local = self.anchor = None
            self.cached = False

    def _pt(self, p):
        return (p[0]-self.anchor[0]+self.center[0],
                p[1]-self.anchor[1]+self.center[1])

    def poly(self, pts, color, edge="#292327", w=1.8):
        if not self.cached:
            self.local.poly([self._pt(v) for v in pts], color, edge, w)

    def line(self, pts, color, w=1.5):
        if not self.cached:
            self.local.line([self._pt(v) for v in pts], color, w)

    def oval(self, p, rx, ry, fill, edge="#292327", w=1.5, angle=0):
        if not self.cached:
            self.local.oval(self._pt(p),rx,ry,fill,edge,w,angle)

    def disk(self, p, r, fill, edge="#292327", w=1.5):
        self.oval(p,r,r,fill,edge,w)

    def finish(self, ground_lock=False):
        frame = Image.new('RGBA', tuple(v*self.s for v in self.module.FRAME_SIZE))
        # A deliberately empty frame (e.g. a dissolved corpse) is still an
        # authored part frame. Register it at the existing composite seam.
        if not self.ops:
            rigdoc.composite_canvas(frame, Image.new('RGBA', (1, 1)))
            return rigdoc.downsampled_canvas(frame,self.module.FRAME_SIZE,Image.Resampling.LANCZOS)
        dy = 0
        if ground_lock:
            bottom = -math.inf
            for _,im,pivot,at,deg,sy,_ in self.ops:
                support = transformed_visible_bottom(im, pivot, deg, sy)
                if support is not None:
                    bottom = max(bottom, at[1] + support + 1)
            if math.isfinite(bottom):
                dy = round((self.module.GROUND + 1) * self.s - bottom)
        for name,im,pivot,at,deg,sy,binding in self.ops:
            rigdoc.blit_rotated(frame,im,pivot,(at[0],at[1]+dy),deg,
                                part_name=name,scale_y=sy,**binding)
        return rigdoc.downsampled_canvas(frame,self.module.FRAME_SIZE,Image.Resampling.LANCZOS)


def reflect(module, frame):
    out=Image.new('RGBA',module.FRAME_SIZE)
    rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(frame),
                           (module.BODY_BOX[0]+module.BODY_BOX[2]-module.FRAME_SIZE[0],0))
    return out

