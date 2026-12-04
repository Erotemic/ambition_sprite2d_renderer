"""Standalone scenery, optionally assembled from reusable physical pieces.

No game-side fracture settings here. Each component is painted in the source
canvas, including any occluded region, and may be published as a complete
piece in the existing authored-presentation fracture row.
"""
from dataclasses import dataclass
from typing import Callable

from PIL import Image

from ...authoring.sheet_build import build_sheet


@dataclass(frozen=True)
class PropArt:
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


def targets(art):
    def recipe(name, spec):
        def render(out_dir, **_):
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
                w, h = spec.size
                return {'anchors': {'foot': {'x': w/2, 'y': h-4.0}},
                        'forward': {'x': 0.0, 'y': -1.0}, 'angle_deg': 0.0}
            out = build_sheet(target=name, rows=rows,
                              render_fn=lambda row,i,n: idle if row == 'idle' else debris[i],
                              frame_meta_fn=meta, frame_size=spec.size,
                              out_dir=out_dir, auto_crop=False, trim=True)
            return [out[k] for k in ('canonical', 'canonical_transparent',
                    'spritesheet', 'yaml', 'ron', 'actor', 'preview')]
        return {'render': render}
    return {name: recipe(name, spec) for name,spec in art.items()}
