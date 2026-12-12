"""Representative static publication and transparent-container contracts."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_pantry as props


def test_pantry_discovery():
    assert {t.name for t in load_module_targets('props', 'noodle_pantry')} == set(props.ART)


@pytest.mark.parametrize('name', ('olive_oil_bottle', 'peppercorn_jar', 'paprika_powder',
                                  'handled_earthenware_jar', 'empty_open_jar'))
def test_static_sheet_roundtrip(name, tmp_path):
    target = 'noodle_pantry_' + name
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


def test_empty_glass_transmits_background():
    for name in ('empty_glass_jar', 'empty_open_jar'):
        image = props.ART['noodle_pantry_' + name].assemble()
        alpha = np.asarray(image.getchannel('A'))
        # Broad interior translucency, not merely anti-aliased outer edges.
        x, y = image.width // 2, image.height // 2
        assert np.all((alpha[y-5:y+5, x-5:x+5] > 0) & (alpha[y-5:y+5, x-5:x+5] < 200))


def test_open_close_states_differ():
    for left, right in (('empty_glass_jar','empty_open_jar'),('miso_tub_closed','miso_tub_open')):
        a = props.ART['noodle_pantry_' + left].assemble()
        b = props.ART['noodle_pantry_' + right].assemble()
        assert a.size == b.size
        assert a.tobytes() != b.tobytes()
