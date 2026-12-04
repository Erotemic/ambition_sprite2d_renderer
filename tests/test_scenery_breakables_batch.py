"""Publication contract for a conflict-free batch of incidental breakable scenery."""
from pathlib import Path

import numpy as np
from PIL import Image
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import (
    incidental_paper_lanterns,
    incidental_cloth_sacks,
    incidental_eggshells,
    incidental_metal_containers,
)

MODULES = (
    incidental_paper_lanterns,
    incidental_cloth_sacks,
    incidental_eggshells,
    incidental_metal_containers,
)


def restore(atlas, size, rect):
    x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
    im = Image.new('RGBA', size)
    im.paste(atlas.crop((x, y, x + w, y + h)), tuple(rect.get('off', (0, 0))))
    return im


def test_incidental_scenery_publication(tmp_path: Path):
    names = set()
    for mod in MODULES:
        stem = mod.__name__.split('.')[-1]
        assert {t.name for t in load_module_targets('props', stem)} == set(mod.ART)
        for name, spec in mod.ART.items():
            assert name not in names
            names.add(name)
            parts = spec.layers()
            for im in parts:
                assert im.size == spec.size
                alpha = np.asarray(im)[..., 3]
                assert np.any(alpha >= 128)
                assert not np.any(alpha[[0, -1], :] >= 128)
                assert not np.any(alpha[:, [0, -1]] >= 128)
            source = spec.assemble(parts)
            mod.TARGETS[name]['render'](tmp_path)
            meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
            assert (meta['frame_width'], meta['frame_height']) == spec.size
            with Image.open(tmp_path / meta['image']) as im:
                atlas = im.convert('RGBA')
            idle = restore(atlas, spec.size, meta['rows'][0]['rects'][0])
            a, b = np.asarray(source), np.asarray(idle)
            mask = a[..., 3] >= 128
            assert np.array_equal(mask, b[..., 3] >= 128), name
            assert np.array_equal(a[mask], b[mask]), name
            assert [row['animation'] for row in meta['rows']] == ['idle']
