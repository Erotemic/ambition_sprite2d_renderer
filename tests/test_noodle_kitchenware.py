"""Smoke tests for Noodle-dimension kitchen props."""
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_kitchenware as props


CATALOG_FILES = (
    'game/ambition_content/assets/data/prop_sheets.ron',
    'game/ambition_demo_mary_o/assets/data/prop_sheets.ron',
    'game/ambition_demo_sanic/assets/data/prop_sheets.ron',
)


def test_kitchenware_registry():
    registered = load_module_targets('props', 'noodle_kitchenware')
    assert {target.name for target in registered} == set(props.ART)
    root = Path(__file__).resolve().parents[3]
    for rel in CATALOG_FILES:
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text()
        for name in props.ART:
            occurrences = text.count(f'"{name}"')
            if path.name == 'prop_sheets.ron' and 'ambition_content' in str(path):
                assert occurrences == 1
            else:
                assert occurrences in {0, 1}


@pytest.mark.parametrize('name', sorted(props.ART))
def test_kitchenware_publication(name, tmp_path):
    spec = props.ART[name]
    source = spec.assemble()
    pixels = np.asarray(source)
    alpha = pixels[..., 3]
    assert source.size == spec.size
    assert source.getbbox()[3] == spec.size[1] - 4
    assert np.array_equal(pixels, np.asarray(spec.assemble()))
    assert np.any(alpha >= 128)
    assert not alpha[[0, -1], :].any()
    assert not alpha[:, [0, -1]].any()
    props.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == spec.size
    assert [row['animation'] for row in meta['rows']] == ['idle']
    rect, = meta['rows'][0]['rects']
    x, y, w, h = (rect[key] for key in ('x', 'y', 'w', 'h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        restored = Image.new('RGBA', spec.size)
        restored.paste(atlas.crop((x, y, x + w, y + h)), tuple(rect.get('off', (0, 0))))
    actual = np.asarray(restored)
    mask = alpha >= 128
    assert np.array_equal(actual[..., 3] >= 128, mask)
    assert np.array_equal(actual[mask], pixels[mask])


def test_lit_burner_differs():
    unlit = props.ART['noodle_kitchen_burner'].assemble()
    lit = props.ART['noodle_kitchen_burner_lit'].assemble()
    assert unlit.size == lit.size
    assert unlit.tobytes() != lit.tobytes()


def test_tools_have_varied_silhouettes():
    knife = props.ART['noodle_tool_chef_knife'].assemble()
    whisk = props.ART['noodle_tool_whisk'].assemble()
    assert knife.size != whisk.size or knife.tobytes() != whisk.tobytes()
