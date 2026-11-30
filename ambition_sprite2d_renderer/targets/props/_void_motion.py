"""Phase-driven, part-first Void scenery animations.

Fixed room-coordinate art is painted once per publication; separate ink
filaments, highlights and fragments are placed through the existing rigdoc
recording seams. The sheet publisher chooses the cheaper representation.
No persistent frame caches, new runtime systems or changes to room geometry.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import alpha_bbox_metrics, build_sheet
from ._district_props import frame_size
from ._town_kit import Canvas, Kit


def envelope(t, ramp=.16):
    """Fade at both ends of a wrapped particle's lifetime."""
    t %= 1.0
    return min(1.0, t/ramp, (1-t)/ramp)


def paint(name, bounds, px, fn, pal=None):
    x0,y0,x1,y1 = bounds
    c = Canvas(name, x1-x0, y1-y0, origin=(x0,y0), ppu=px)
    fn(c, Kit(c,pal or {}))
    return c.image()


class Motion:
    """World-coordinate placements on a fixed logical prop frame."""
    def __init__(self, name, piece, pal):
        self.name = name
        self.piece = piece
        self.pal = pal
        self.size = frame_size(piece)
        self.px = piece.px
        self.x0,self.y0,_,_ = piece.frame

    def raster(self, bounds, fn, tag=None):
        return paint(tag or self.name, bounds, self.px, fn, self.pal)

    def base(self, fn=None):
        return self.raster(self.piece.frame, fn or self.piece.draw)

    def frame(self):
        return Image.new('RGBA', self.size, (0,0,0,0))

    def pixel(self, x, y):
        return ((x-self.x0)*self.px, (y-self.y0)*self.px)

    def layer(self, frame, img, x=None, y=None, *, name='base'):
        # Crop the stable raster once at authoring time where useful, or let
        # the existing part packer trim its empty margins.
        pos = self.pixel(self.x0 if x is None else x, self.y0 if y is None else y)
        rigdoc.composite_layer(frame, img, tuple(round(v) for v in pos), name=name)

    def tiled(self, img, *, tile_height=384):
        """Cut tall immutable rasters into exact, non-overlapping pixel rows.

        A single very tall skinny texture can leave most of a packed page
        empty. These reusable slices keep the same pixel coordinates.
        """
        return [(img.crop((0,y,img.width,min(y+tile_height,img.height))),
                 self.x0,self.y0+y/self.px)
                for y in range(0,img.height,tile_height)]

    def layers(self, frame, tiles):
        for i,(img,x,y) in enumerate(tiles):
            self.layer(frame,img,x,y,name=f'base_{i}')

    def place(self, frame, img, x, y, *, name, opacity=1.0, angle=0., scale_y=1., pivot=None):
        if opacity <= 0.0:
            return
        pivot = pivot if pivot is not None else (img.width/2, img.height/2)
        # Match the four-decimal RON draw precision before painting; a
        # fraction of a degree can otherwise change an antialiased edge.
        angle = math.degrees(round(math.radians(angle), 4))
        opacity = round(min(1., opacity), 4)
        rigdoc.blit_rotated(frame, img, pivot, self.pixel(x,y), angle,
                            opacity=opacity, part_name=name, scale_y=scale_y)

    def fragment(self, pts, edge=(246,246,246), width=1.4):
        """An authored polygon becomes a small reusable independently moving part."""
        cx=sum(x for x,_ in pts)/len(pts); cy=sum(y for _,y in pts)/len(pts)
        x0=math.floor(min(x for x,_ in pts)-3); y0=math.floor(min(y for _,y in pts)-3)
        x1=math.ceil(max(x for x,_ in pts)+3); y1=math.ceil(max(y for _,y in pts)+3)
        def draw(c,k):
            c.put(c.mask(lambda p:p.poly(pts)),(0,0,0))
            c.put(c.mask(lambda p:p.line(pts+[pts[0]],width)),edge)
        img=self.raster((x0,y0,x1,y1),draw)
        return img,(cx,cy),((cx-x0)*self.px,(cy-y0)*self.px)


def animated_target(targets, pieces, pal, name, rows, prepare):
    """Install one idle loop without replacing unrelated registry entries.

    `prepare(Motion(...))` returns a phase->frame callable. Preparation is
    scoped to a single render, shared by recording, previews and fallback.
    """
    piece=pieces[name]
    entry=targets[name]

    def render(out_dir, **opts):
        del opts
        out_dir=Path(out_dir)
        out_dir.mkdir(parents=True,exist_ok=True)
        motion=Motion(name,piece,pal)
        # Retain the previous static drawing's body/feet measurements. The
        # ambient effects must not change the placement basis when a frame
        # happens to contain a different number of visible particles.
        metrics=alpha_bbox_metrics(motion.base())
        phase_frame=prepare(motion)
        def frame(anim,i,n):
            if anim!='idle':
                raise ValueError(f'unknown animation: {anim}')
            return phase_frame((i%n)/n)
        def metadata(anim,i,n):
            fw,fh=motion.size
            return {'anchors':{'foot':{'x':fw/2,'y':float(fh)}},
                    'forward':{'x':0.,'y':-1.},'angle_deg':0.}
        transform={}
        outputs=build_sheet(target=name, rows=rows, render_fn=frame,
                            out_dir=out_dir, frame_size=motion.size,
                            frame_meta_fn=metadata, auto_crop=False,
                            actor_metadata=entry['actor_metadata'], parts=True,
                            body_metrics_fn=lambda fw,fh:metrics, pose_bodies="authored",
                            frame_transform_out=transform, tween_rows=[])
        parts=publish_rig_flipbook(name,rows,frame,outputs,transform,out_dir,tween_rows=[])
        keys=('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')
        return [outputs[k] for k in keys if outputs.get(k)]+list(parts.values())

    entry.update(render=render, rows=rows)
