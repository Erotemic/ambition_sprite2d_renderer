"""Representative renderer contracts for the restaurant prop family."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_restaurant as props


def test_discovery():
    assert {t.name for t in load_module_targets('props', 'noodle_restaurant')} == set(props.ART)


@pytest.mark.parametrize('name', ('table_small', 'woven_basket_full', 'display_case_empty',
                                  'ramen_bowl_stack', 'water_pitcher_glass'))
def test_sheet_roundtrip(name, tmp_path):
    target = 'noodle_restaurant_' + name
    spec = props.ART[target]
    image = spec.assemble()
    pixels = np.asarray(image)
    assert image.tobytes() == spec.assemble().tobytes()
    assert image.getbbox()[3] == spec.size[1]-4
    assert not pixels[[0,-1],:,3].any()
    assert not pixels[:,[0,-1],3].any()
    props.TARGETS[target]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path/f'{target}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height']) == spec.size
    row, = meta['rows']
    assert row['animation'] == 'idle'
    rect, = row['rects']
    x,y,w,h = (rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored = Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(restored)
    mask=pixels[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])
