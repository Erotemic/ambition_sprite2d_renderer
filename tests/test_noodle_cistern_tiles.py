"""Grid tiles must fill their logical cells, including published edges."""
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.targets.props import noodle_cistern_tiles as kit

@pytest.mark.parametrize('name',sorted(kit.ART))
def test_tile_publication(name,tmp_path):
    art=kit.ART[name]
    opaque = name.endswith(('_tile', '_entrance_pier', '_entrance_lintel'))
    for density in (1,2):
        im,size=kit.source_frame(name,'idle',0,density)
        assert tuple(size)==art.size
        assert im.size==tuple(n*density for n in art.size)
        if opaque:
            assert im.getchannel('A').getextrema()==(255,255)
    kit.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    density = kit.TARGETS[name].get('texels_per_unit', 1)
    expected = kit._frame(name, density)
    assert (meta['frame_width'],meta['frame_height']) == expected.size
    row,=meta['rows'];r,=row['rects'];x,y,w,h=(r[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        pixels = atlas.crop((x,y,x+w,y+h)).convert('RGBA')
        if opaque:
            assert pixels.size == expected.size
            assert pixels.tobytes() == expected.tobytes()
        else:
            # The atlas can omit a transparent border.
            assert pixels.getbbox()
            actual_mask = pixels.getchannel('A').crop(pixels.getbbox())
            source_mask = expected.getchannel('A').crop(expected.getbbox())
            assert actual_mask.size == source_mask.size
            assert actual_mask.tobytes() == source_mask.tobytes()
