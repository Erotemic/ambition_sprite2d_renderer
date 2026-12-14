"""Grid tiles must fill their logical cells, including published edges."""
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.targets.props import noodle_cistern_tiles as kit

@pytest.mark.parametrize('name',sorted(kit.ART))
def test_tile_publication(name,tmp_path):
    art=kit.ART[name]
    for density in (1,2):
        im,size=kit.source_frame(name,'idle',0,density)
        assert tuple(size)==art.size
        assert im.size==tuple(n*density for n in art.size)
        assert im.getchannel('A').getextrema()==(255,255)
    kit.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==art.size
    row,=meta['rows'];r,=row['rects'];x,y,w,h=(r[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        assert atlas.crop((x,y,x+w,y+h)).convert('RGBA').tobytes()==art.assemble().tobytes()
