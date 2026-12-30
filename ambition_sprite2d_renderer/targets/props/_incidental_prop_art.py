"""Standalone scenery, optionally assembled from reusable physical pieces.

No game-side fracture settings here. Each component is painted in the source
canvas, including any occluded region, and may be published as a complete
piece in the existing authored-presentation fracture row.
"""
from dataclasses import dataclass
from typing import Callable

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...authoring.texel_density import foreground_density


@dataclass(frozen=True)
class PropArt:
    prop_role = None
    size: tuple[int, int]
    layers: Callable[[], tuple[Image.Image, ...]]
    material: str
    authored: bool = False

    def assemble(self, layers=None):
        result = Image.new('RGBA', self.size)
        for layer in self.layers() if layers is None else layers:
            if layer.size != self.size:
                raise ValueError('Component must use the original logical frame')
            result.alpha_composite(layer)
        return result


#: Samples per unit for scenery that stands close to the walk. The camera of
#: Medium shows two samples per unit, and depth makes this art smaller.
NEAR_DENSITY = 2


def targets(art, *, foreground=None, near=()):
    """Map each scalable foreground name to a painter that takes an integer density.

    ``near`` names flat art that rooms place just behind or before the walk.
    It is repainted at ``NEAR_DENSITY``, and Medium keeps those samples."""
    unknown = set(near) - set(art)
    if unknown:
        raise ValueError(f"No near art with these names: {sorted(unknown)}")

    def recipe(name, spec):
        paint = foreground.get(name) if foreground else None
        density = int(foreground_density((0, 0, *spec.size))) if paint else 1
        if not paint and name in near:
            paint, density = spec.preview_frame, NEAR_DENSITY
        frame = tuple(n * density for n in spec.size)
        if paint and spec.authored:
            raise ValueError("A fracture sheet needs a painter for each layer")

        def render(out_dir, **_):
            if paint:
                idle = paint(density)
                if idle.size != frame:
                    raise ValueError(f"{name} needs a {frame} raster")
            else:
                layers = spec.layers()
                idle = spec.assemble(layers)
            rows = [('idle', 1, 400)]
            # Authored presentation uses whole pieces rather than pixel cuts.
            # A quality tier may admit only a prefix, so show large pieces first.
            debris = ()
            if spec.authored:
                debris = sorted(layers, key=lambda im: -sum(i*n for i,n in
                                enumerate(im.getchannel('A').histogram())))
                rows.append(('fracture', len(debris), 100))
            def meta(*_):
                w, h = frame
                return {'anchors': {'foot': {'x': w/2, 'y': h-4.0*density}},
                        'forward': {'x': 0.0, 'y': -1.0}, 'angle_deg': 0.0}
            out = build_sheet(target=name, rows=rows,
                              render_fn=lambda row,i,n: idle if row == 'idle' else debris[i],
                              frame_meta_fn=meta, frame_size=frame,
                              out_dir=out_dir, auto_crop=False, trim=True)
            return [out[k] for k in ('canonical', 'canonical_transparent',
                    'spritesheet', 'yaml', 'ron', 'actor', 'preview')]
        result = {'render': render, 'prop_role': spec.prop_role}
        if paint:
            result['texels_per_unit'] = density
        return result
    return {name: recipe(name, spec) for name,spec in art.items()}
