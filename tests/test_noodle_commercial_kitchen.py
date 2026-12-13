"""Representative contracts for the commercial kitchen family."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_commercial_kitchen as props


def test_discovery():
    assert {target.name for target in load_module_targets('props', 'noodle_commercial_kitchen')} == set(props.ART)


@pytest.mark.parametrize('name', ('stand_mixer_raised', 'fryer_basket_empty', 'dishwasher_open', 'pre_rinse_station'))
def test_sheet_roundtrip(name, tmp_path):
    target = 'noodle_commercial_' + name
    spec = props.ART[target]
    image = spec.assemble()
    pixels = np.asarray(image)
    assert image.tobytes() == spec.assemble().tobytes()
    assert not pixels[[0, -1], :, 3].any()
    assert not pixels[:, [0, -1], 3].any()
    props.TARGETS[target]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{target}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        restored = Image.new('RGBA', spec.size)
        restored.paste(atlas.crop((x, y, x+w, y+h)), tuple(rect.get('off', (0, 0))))
    actual = np.asarray(restored)
    mask = pixels[..., 3] >= 128
    assert np.array_equal(actual[..., 3] >= 128, mask)
    assert np.array_equal(actual[mask], pixels[mask])


def test_state_registration():
    # The raised head changes the top extent but must not shift the base.
    closed = props.ART['noodle_commercial_stand_mixer'].assemble()
    raised = props.ART['noodle_commercial_stand_mixer_raised'].assemble()
    assert closed.size == raised.size
    a, b = np.asarray(closed), np.asarray(raised)
    assert not np.array_equal(a, b)
    assert np.array_equal(a[-18:], b[-18:])
