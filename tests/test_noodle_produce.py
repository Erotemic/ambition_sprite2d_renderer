"""Representative publication contracts for procedural produce and seafood."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_produce as props


def test_produce_discovery():
    assert {target.name for target in load_module_targets('props', 'noodle_produce')} == set(props.ART)


@pytest.mark.parametrize('name', ('bok_choy', 'eggplant_slice', 'lobster_cooked', 'oyster_open', 'scallop_open'))
def test_static_sheet_roundtrip(name, tmp_path):
    target = 'noodle_ingredient_' + name
    spec = props.ART[target]
    image = spec.assemble()
    pixels = np.asarray(image)
    assert image.tobytes() == spec.assemble().tobytes()
    assert image.getbbox()[3] == spec.size[1] - 4
    assert not pixels[[0, -1], :, 3].any()
    assert not pixels[:, [0, -1], 3].any()
    props.TARGETS[target]['render'](tmp_path)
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


@pytest.mark.parametrize('animal', ('lobster', 'crab'))
def test_cooked_palette_preserves_silhouette(animal):
    raw = props.ART[f'noodle_ingredient_{animal}_whole'].assemble()
    cooked = props.ART[f'noodle_ingredient_{animal}_cooked'].assemble()
    assert raw.size == cooked.size
    assert raw.getchannel('A').tobytes() == cooked.getchannel('A').tobytes()
    assert raw.tobytes() != cooked.tobytes()
