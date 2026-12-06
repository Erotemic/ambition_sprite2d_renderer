"""The runtime can map a 4:3 picture onto every published CRT prop view."""
import math
from pathlib import Path

import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.targets.characters import barrow_crt_tv as tv
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


@pytest.mark.parametrize('name,yaw', [
    ('household_crt_tv', tv.SIDE_YAW),
    ('household_crt_tv_left', 180-tv.SIDE_YAW),
    ('household_crt_tv_front', 90),
])
def test_screen_anchors_survive_publication(tmp_path, name, yaw):
    TARGETS[name]['render'](tmp_path)
    stem = tmp_path / name
    m = yaml.safe_load(stem.with_name(name+'_spritesheet.yaml').read_text())
    frame = m['rows'][0]['rects'][0]
    anchors = frame['anchors']
    point = lambda key: (anchors[key]['x'], anchors[key]['y'])
    tl, tr, br, bl = [point('screen_'+p) for p in ('tl','tr','br','bl')]
    assert tr[0] > tl[0]
    assert bl[1] > tl[1]
    assert (tr[0]+bl[0],tr[1]+bl[1]) == pytest.approx((tl[0]+br[0],tl[1]+br[1]),abs=.03)
    assert (tr[0]-tl[0])/(bl[1]-tl[1]) == pytest.approx(4/3*math.sin(math.radians(yaw)),abs=.001)
    # Every aperture point must move by the same crop translation as its quad.
    raw = tv.prop_metadata(yaw)['anchors']
    delta = tuple(point('screen_center')[i]-raw['screen_center'][k] for i,k in enumerate(('x','y')))
    assert len(anchors) == 5+tv.SCREEN_SAMPLES
    for name_, pos in anchors.items():
        assert point(name_) == pytest.approx((raw[name_]['x']+delta[0],raw[name_]['y']+delta[1]),abs=.03)
        assert 0<=pos['x']<m['frame_width'] and 0<=pos['y']<m['frame_height']
    ron = stem.with_name(name+'_spritesheet.ron').read_text()
    assert all(f'"{key}": (x:' in ron for key in anchors)
    # The canonical and packed frame use the same logical coordinates.
    im = Image.open(stem.with_name(name+'_canonical_transparent.png'))
    page = Image.open(stem.with_name(name+'_spritesheet.png'))
    rect = page.crop((frame['x'],frame['y'],frame['x']+frame['w'],frame['y']+frame['h']))
    logical = Image.new('RGBA', im.size)
    logical.paste(rect,tuple(frame.get('off',(0,0))))
    assert logical.getpixel(tuple(round(v) for v in point('screen_center'))) == im.getpixel(tuple(round(v) for v in point('screen_center')))
    assert im.getpixel(tuple(round(v) for v in point('screen_center')))[3] == 255
