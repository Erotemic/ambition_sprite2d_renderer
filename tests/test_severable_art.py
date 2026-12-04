"""Published sever_parts must reconstruct the idle raster with source offsets."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import (
    hill_village_props as hill, fantasy_country_props as country,
    jungle_props as jungle, noodle_terraces_props as noodle, severable_signs as signs,
)


TARGETS = (
    (hill, 'hill_wild_grass_tuft', 9),
    (country, 'fantasy_rye_grass', 10),
    (country, 'fantasy_moor_sedge', 14),
    (jungle, 'jungle_fern_clump', 21),
    (noodle, 'noodle_durum_wheat_patch', 4),
    (signs, 'severable_hay_sign', 2),
    (signs, 'severable_stores_sign', 3),
)


@pytest.mark.parametrize('module,name,count', TARGETS)
def test_sever_parts_publication(module, name, count, tmp_path):
    module.TARGETS[name]['render'](tmp_path)
    data = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    size = (data['frame_width'], data['frame_height'])
    piece = module.PIECES[name]
    assert size == (round((piece.frame[2] - piece.frame[0]) * piece.px),
                    round((piece.frame[3] - piece.frame[1]) * piece.px))
    idle, components = data['rows']
    assert (idle['animation'], components['animation']) == ('idle', 'sever_parts')
    assert len(components['rects']) == count == piece.sever_parts
    atlas = Image.open(tmp_path / data['image']).convert('RGBA')

    def restore(rect):
        assert rect.get('fpage', 0) == 0
        x, y, w, h = (rect[k] for k in ('x', 'y', 'w', 'h'))
        layer = Image.new('RGBA', size)
        layer.paste(atlas.crop((x, y, x + w, y + h)), tuple(rect.get('off', (0, 0))))
        return layer

    result = Image.new('RGBA', size)
    root_count = 0
    for index, rect in enumerate(components['rects']):
        layer = restore(rect)
        a = np.asarray(layer)[..., 3]
        assert np.any(a >= 128)
        assert not np.any(a[0, :] >= 128)
        assert not np.any(a[:, [0, -1]] >= 128)
        result.alpha_composite(layer)
        anchors = rect['anchors']
        if 'root' in anchors:
            root_count += 1
            assert idle['rects'][0]['anchors'][f'root:{index}'] == anchors['root']
            assert anchors['root']['y'] == size[1]
        if module is not signs:
            assert 'root' in anchors and 'tip' in anchors
    assert root_count == (count - 1 if module is signs else count)
    expected = np.asarray(restore(idle['rects'][0]))
    actual = np.asarray(result)
    assert np.array_equal(expected[..., 3], actual[..., 3])
    assert np.array_equal(expected[expected[..., 3] > 0], actual[expected[..., 3] > 0])
    if module is signs:
        board = components['rects'][-1]['anchors']
        for index, rect in enumerate(components['rects'][:-1]):
            key = f'joint:post_{index}'
            assert board[key] == rect['anchors'][key]
        assert name in {target.name for target in load_module_targets('props', 'severable_signs')}
