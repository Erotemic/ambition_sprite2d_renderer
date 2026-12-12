"""Representative static prop contracts for the sweets material helpers."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_sweets as sweets


def test_sweets_discovery():
    assert {target.name for target in load_module_targets('props', 'noodle_sweets')} == set(sweets.ART)


@pytest.mark.parametrize('name', ('glazed_doughnut', 'gelatin_mold', 'ice_cube', 'bubble_tea'))
def test_static_sheet_roundtrip(name, tmp_path):
    target = 'noodle_sweet_' + name
    spec = sweets.ART[target]
    image = spec.assemble()
    pixels = np.asarray(image)
    assert image.tobytes() == spec.assemble().tobytes()
    assert image.getbbox()[3] == spec.size[1] - 4
    assert not pixels[[0, -1], :, 3].any()
    assert not pixels[:, [0, -1], 3].any()
    sweets.TARGETS[target]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{target}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x, y, w, h = (rect[key] for key in ('x', 'y', 'w', 'h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        restored = Image.new('RGBA', spec.size)
        restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
    actual = np.asarray(restored)
    mask = pixels[..., 3] >= 128
    assert np.array_equal(actual[..., 3] >= 128, mask)
    assert np.array_equal(actual[mask], pixels[mask])


def test_gel_material_transmits_light_interior():
    # This is a material contract rather than a snapshot of artistic pixels.
    for name in ('gelatin_mold', 'compressed_gelatin', 'ice_cube'):
        alpha = np.asarray(sweets.ART['noodle_sweet_' + name].assemble())[..., 3]
        assert np.any((alpha > 80) & (alpha < 220))
        assert np.any(alpha == 0)
