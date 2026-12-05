"""Check real source-local part publication and named structural joints."""
from collections import defaultdict

import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import (
    incidental_infrastructure as infrastructure,
    incidental_cuttable_vegetation as vegetation,
)

MODULES = (infrastructure, vegetation)
TARGETS = [(module, name) for module in MODULES for name in module.PIECES]


def restore(atlas, size, rect):
    x,y,w,h=(rect[key] for key in ('x','y','w','h'))
    image=Image.new('RGBA',size)
    image.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    return image


def test_discovery():
    for module in MODULES:
        stem=module.__name__.split('.')[-1]
        assert {t.name for t in load_module_targets('props',stem)} == set(module.PIECES)


@pytest.mark.parametrize('module,name',TARGETS,ids=[name for _,name in TARGETS])
def test_infrastructure_publication(module,name,tmp_path):
    piece=module.PIECES[name]
    module.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    size=(meta['frame_width'],meta['frame_height'])
    assert size==(round((piece.frame[2]-piece.frame[0])*piece.px),round((piece.frame[3]-piece.frame[1])*piece.px))
    with Image.open(tmp_path/meta['image']) as im:atlas=im.convert('RGBA')
    idle,parts=meta['rows']
    assert (idle['animation'],parts['animation'])==('idle','sever_parts')
    assert len(parts['rects'])==piece.sever_parts
    assembled=Image.new('RGBA',size)
    joints=defaultdict(list)
    for i,rect in enumerate(parts['rects']):
        assert rect.get('fpage',0)==0
        layer=restore(atlas,size,rect)
        a=np.asarray(layer)[...,3]
        assert np.any(a>=128)
        # Check each isolated part, including the ends hidden by other parts.
        assert not np.any(a[[0,-1],:]>=128), (name,i,'top/bottom')
        assert not np.any(a[:,[0,-1]]>=128), (name,i,'sides')
        assembled.alpha_composite(layer)
        for key,pt in rect['anchors'].items():
            if key=='root':
                assert idle['rects'][0]['anchors'][f'root:{i}']==pt
            if key.startswith('joint:'):
                joints[key].append((pt,a))
    expected=np.asarray(restore(atlas,size,idle['rects'][0]))
    actual=np.asarray(assembled)
    assert np.array_equal(expected[...,3],actual[...,3])
    assert np.array_equal(expected[expected[...,3]>0],actual[expected[...,3]>0])
    # Anchors alone do not establish a connection: require the two actual
    # component rasters to have overlapping opaque pixels at the joint.
    for key,values in joints.items():
        assert len(values)==2,(name,key)
        (p,a),(q,b)=values
        assert p==q,(name,key)
        x,y=round(p['x']),round(p['y'])
        sl=np.s_[max(0,y-3):y+4,max(0,x-3):x+4]
        assert np.any((a[sl]>=128)&(b[sl]>=128)),(name,key)
