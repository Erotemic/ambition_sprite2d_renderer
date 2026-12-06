"""Publication contract for intact cellular fixtures."""
from PIL import Image
import numpy as np
import pytest
import yaml

from ambition_sprite2d_renderer.targets.props import automaton_dissolve_props as fx
from ambition_sprite2d_renderer.registry.discovery import load_module_targets


@pytest.mark.parametrize('name', fx.ART)
def test_fixture_publishes_only_its_source_frame(name, tmp_path):
    art = fx.ART[name]
    source = art.assemble()
    assert source.tobytes() == art.assemble().tobytes()
    alpha = np.asarray(source.getchannel('A'))
    assert alpha.max() == 255
    assert not np.any(alpha[[0, -1], :] >= 128)
    assert not np.any(alpha[:, [0, -1]] >= 128)
    fx.TARGETS[name]['render'](tmp_path)
    meta = yaml.safe_load((tmp_path / f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'], meta['frame_height']) == art.size
    # Automatic fracture consumes the intact texture, not a debris flipbook.
    assert [row['animation'] for row in meta['rows']] == ['idle']
    rect = meta['rows'][0]['rects'][0]
    x,y,w,h = (rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path / meta['image']) as atlas:
        rebuilt = Image.new('RGBA', art.size)
        rebuilt.paste(atlas.convert('RGBA').crop((x,y,x+w,y+h)), tuple(rect.get('off',(0,0))))
    a,b = np.asarray(source),np.asarray(rebuilt)
    assert np.array_equal(a[...,3],b[...,3])
    assert np.array_equal(a[a[...,3]>0],b[b[...,3]>0])


def test_all_fixtures_discovered():
    assert {t.name for t in load_module_targets('props','automaton_dissolve_props')} == set(fx.ART)
