"""Shared local-raster scene for procedural part-first character authoring."""
from __future__ import annotations

import math
from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass, replace

from PIL import Image, ImageColor

from ..core.curves import catmull_rom_path
from ..core.measure import transformed_visible_y_bounds, visible_bbox
from . import rigdoc
from .common_draw import Canvas
from .part_hierarchy import PartPlacement
from .rig import rotate_point, sub


@dataclass(frozen=True, slots=True)
class SceneDraw:
    """A local raster and its placement in supersampled canvas pixels."""

    name: str
    image: Image.Image
    pivot: tuple[float, float]
    at: tuple[int, int]
    degrees: float
    scale_y: float
    parent: str | None = None
    bound: bool = False
    raster_key: tuple | None = None
    floor_parts: tuple[SceneDraw, ...] = ()
    resample_local: bool = False


def _visible_y_bounds(draws) -> tuple[float, float] | None:
    top, bottom = math.inf, -math.inf
    for draw in draws:
        bounds = (_visible_y_bounds(draw.floor_parts) if draw.floor_parts else
                  transformed_visible_y_bounds(draw.image, draw.pivot, draw.degrees, draw.scale_y))
        if bounds is not None:
            top = min(top, draw.at[1] + bounds[0])
            bottom = max(bottom, draw.at[1] + bounds[1])
    return (top, bottom) if math.isfinite(bottom) else None


class RasterCache:
    """The last used part rasters, up to ``max_bytes`` of them."""

    def __init__(self, max_bytes: int):
        self.max_bytes, self.bytes = max_bytes, 0
        self._items: OrderedDict[tuple, tuple] = OrderedDict()

    @staticmethod
    def _size(item) -> int:
        image = item[0]
        return image.width * image.height * len(image.getbands())

    def get(self, key):
        item = self._items.get(key)
        if item is not None:
            self._items.move_to_end(key)
        return item

    def __getitem__(self, key):
        item = self.get(key)
        if item is None:
            raise KeyError(key)
        return item

    def clear(self) -> None:
        self._items.clear()
        self.bytes = 0

    def __setitem__(self, key, item) -> None:
        if key in self._items:
            self.bytes -= self._size(self._items.pop(key))
        self._items[key] = item
        self.bytes += self._size(item)
        while self.bytes > self.max_bytes and len(self._items) > 1:
            self.bytes -= self._size(self._items.popitem(last=False)[1])


#: The contour of the cartoon people, for art that has a thin brown one.
CARTOON = (None, '#2a1428', 1.4)


class PartScene:
    """Record reusable local rasters, in the same order as the preview paint.

    Part placement uses scene pixels. Paint the art about a local pivot.
    The scene handles recording, caching, rotation and local-axis scaling.
    It does not solve joints or define any character-specific geometry.
    """
    _cache = RasterCache(384 << 20)
    s = 3
    # Enough space to draw an entire anatomical part about its local pivot.
    local_size = (512, 360)
    center = (256, 170)
    ink_margin = 0

    def __init__(self, module, *, subpixel=False):
        self.module = module
        self.subpixel = subpixel
        self.ops: list[SceneDraw] = []
        self._placements = {}
        self.local = None
        self.anchor = None
        self.cached = False
        # A module can state its contour: (the colour that its art says, or
        # None for each dark one; the colour to draw; how much wider). One
        # line makes a character bolder.
        self.contour = getattr(module, 'CONTOUR', None)

    def bind(self, name, at, *, degrees=0., parent=None) -> PartPlacement:
        """Set and return a track's frame in scene coordinates."""
        return self._bind(PartPlacement(name, at, degrees, parent))

    def _bind(self, placement: PartPlacement) -> PartPlacement:
        if placement.name in self._placements:
            raise ValueError(f"part {placement.name!r} is already bound")
        self._placements[placement.name] = placement
        return placement

    def attach(self, name, parent, *, offset=(0., 0.), degrees=None) -> PartPlacement:
        """Bind a child in its parent's frame. Angles use screen degrees.

        The parent's paint scale does not change the attachment frame.
        """
        return self._bind(self._placements[parent].attach(name, offset=offset, degrees=degrees))

    def _world_pose(self, at, degrees):
        """Apply the scene transform after the attachments are evaluated."""
        return at, degrees

    @contextmanager
    def part(self, name, anchor=(0.,0.), *, key=None, at=None,
             degrees=None, scale_y=1., parent=None):
        """Paint a bound track, or supply a scene placement here."""
        placement = self._placements.get(name)
        if placement is not None:
            if at is not None or degrees is not None or parent is not None:
                raise ValueError(f"paint also places bound part {name!r}")
            at, degrees, parent = placement.at, placement.degrees, placement.parent
        else:
            at = anchor if at is None else at
            degrees = 0. if degrees is None else degrees
        at, degrees = self._world_pose(at, degrees)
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
                margin = self.ink_margin
                assert (x0 > margin and y0 > margin
                        and x1 < im.width - margin and y1 < im.height - margin), name
                x0 = (x0-6)//self.s*self.s
                y0 = (y0-6)//self.s*self.s
                x1 = math.ceil((x1+6)/self.s)*self.s
                y1 = math.ceil((y1+6)/self.s)*self.s
                pivot = (self.center[0]*self.s-x0, self.center[1]*self.s-y0)
                cache = (im.crop((x0,y0,x1,y1)),pivot)
                if key is not None:
                    self._cache[key] = cache
            x, y = at
            dest = (round(x * self.s), round(y * self.s)) if self.subpixel else (
                round(x) * self.s, round(y) * self.s
            )
            image, pivot = cache
            self.ops.append(SceneDraw(
                name, image, pivot, dest, degrees, scale_y, parent,
                bound=placement is not None or parent is not None,
                raster_key=key,
            ))
        finally:
            self.local = self.anchor = None
            self.cached = False

    def lock_rigid_run(self, start: int, anchor: str) -> None:
        """Store the trailing bound parts as one raster at the anchor.

        Call when the joints in this run lock. Keep every placement and the
        anchor's parent. Replace the run in its original paint order.
        """
        runs = self.ops[start:]
        fixed = self._placements[anchor]
        relative = []
        for draw in runs:
            placed = self._placements[draw.name]
            dx, dy = rotate_point(sub(placed.at, fixed.at), -fixed.degrees)
            offset = (round(dx*self.s), round(dy*self.s))
            degrees = round(placed.degrees - fixed.degrees, 9) % 360.
            relative.append((draw, offset, degrees))
        key = None
        if all(draw.raster_key is not None for draw in runs):
            key = ('rigid_run', anchor, tuple((draw.raster_key, offset, degrees, draw.scale_y)
                                             for draw, offset, degrees in relative))

        del self.ops[start:]
        with self.part(anchor, key=key):
            if not self.cached:
                canvas = rigdoc.raster_input_canvas(self.local.image.size)
                cx, cy = (coordinate*self.s for coordinate in self.center)
                for draw, (dx, dy), degrees in relative:
                    rigdoc.blit_rotated(canvas, draw.image, draw.pivot, (cx+dx, cy+dy),
                                        degrees, scale_y=draw.scale_y)
                self.local.image.alpha_composite(canvas)
        merged = self.ops[-1]
        # Keep the authored floor measurements from each part.
        floor_parts = tuple(replace(draw, at=sub(draw.at, merged.at)) for draw in runs)
        self.ops[-1] = replace(merged, floor_parts=floor_parts, resample_local=True)

    def _stroke(self, edge, w):
        if self.contour is None or edge is None:
            return edge, w
        of, ink, wider = self.contour
        if edge != of and not (of is None and sum((ImageColor.getrgb(edge) if isinstance(edge, str) else edge)[:3]) < 240):
            return edge, w
        return ink, w * wider

    def _pt(self, p):
        return (p[0]-self.anchor[0]+self.center[0],
                p[1]-self.anchor[1]+self.center[1])

    def poly(self, pts, color, edge="#292327", w=1.8):
        if not self.cached:
            self.local.poly([self._pt(v) for v in pts], color, *self._stroke(edge, w))

    def line(self, pts, color, w=1.5):
        if not self.cached:
            self.local.line([self._pt(v) for v in pts], *self._stroke(color, w))

    def spline_polygon(self, points, fill, outline, width, *, steps):
        if not self.cached:
            self.poly(catmull_rom_path(points, steps=steps), fill, outline, width)

    def spline_line(self, points, fill, width, *, steps):
        if not self.cached:
            self.line(catmull_rom_path(points, closed=False, steps=steps), fill, width)

    def oval(self, p, rx, ry, fill, edge="#292327", w=1.5, angle=0):
        if not self.cached:
            self.local.oval(self._pt(p),rx,ry,fill,*self._stroke(edge,w),angle)

    def disk(self, p, r, fill, edge="#292327", w=1.5):
        self.oval(p,r,r,fill,edge,w)

    def visible_y_bounds(self) -> tuple[float, float] | None:
        """Get inclusive visible y bounds in supersampled canvas pixels."""
        return _visible_y_bounds(self.ops)

    def _ground_delta(self, ground, bottom, weight=1.):
        return round((ground * self.s - (bottom + 1)) * weight)

    def align_ground(self, ground: float, *, weight: float = 1.) -> float | None:
        """Move painted parts to a floor edge. Return their top in frame pixels."""
        bounds = self.visible_y_bounds()
        if bounds is None:
            return None
        top, bottom = bounds
        delta = self._ground_delta(ground, bottom, weight)
        if delta:
            self.ops = [replace(draw, at=(draw.at[0], draw.at[1] + delta)) for draw in self.ops]
        return (top + delta) / self.s

    def visible_center_x(self) -> float:
        """Get the horizontal center of the visible pixels at frame size.

        Use a raster input so the scene paints during part recording.
        """
        frame = self._render(ground_lock=False, raster_input=True)
        box = visible_bbox(frame)
        if box is None:
            raise ValueError(f"{self.module.TARGET_NAME}: cannot measure an empty turn pose")
        return (box[0] + box[2] - 1) / 2

    def finish(self, ground_lock=False):
        return self._render(ground_lock, raster_input=False)

    def _render(self, ground_lock, *, raster_input):
        size = tuple(side * self.s for side in self.module.FRAME_SIZE)
        frame = rigdoc.raster_input_canvas(size) if raster_input else Image.new('RGBA', size)
        # A deliberately empty frame (e.g. a dissolved corpse) is still an
        # authored part frame. Register it at the existing composite seam.
        if not self.ops:
            rigdoc.composite_canvas(frame, Image.new('RGBA', (1, 1)))
            return rigdoc.downsampled_canvas(frame,self.module.FRAME_SIZE,Image.Resampling.LANCZOS)
        dy = 0
        if ground_lock and (bounds := self.visible_y_bounds()) is not None:
            dy = self._ground_delta(self.module.GROUND + 1, bounds[1])
        for draw in self.ops:
            binding = {"part_parent": draw.parent} if draw.bound else {}
            rigdoc.blit_rotated(
                frame, draw.image, draw.pivot, (draw.at[0], draw.at[1] + dy),
                draw.degrees, part_name=draw.name, scale_y=draw.scale_y,
                resample_local=draw.resample_local, **binding,
            )
        return rigdoc.downsampled_canvas(frame,self.module.FRAME_SIZE,Image.Resampling.LANCZOS)


def reflect(module, frame):
    out=Image.new('RGBA',module.FRAME_SIZE)
    rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(frame),
                           (module.BODY_BOX[0]+module.BODY_BOX[2]-module.FRAME_SIZE[0],0))
    return out

