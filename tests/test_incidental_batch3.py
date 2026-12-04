"""Compact end-to-end publication witness for the revised third scenery batch."""
import numpy as np
from PIL import Image
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import (
    incidental_book_stacks, incidental_scroll_bundles,
    incidental_bedrolls, incidental_firewood,
)

MODULES = (incidental_book_stacks, incidental_scroll_bundles,
           incidental_bedrolls, incidental_firewood)


def restore(atlas, size, rect):
    x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    out=Image.new('RGBA',size)
    out.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    return out


def assert_visible_equal(a,b):
    a,b=np.asarray(a),np.asarray(b)
    mask=a[...,3]>=128
    assert np.array_equal(mask,b[...,3]>=128)
    assert np.array_equal(a[mask],b[mask])


def test_incidental_batch3_publication(tmp_path):
    for mod in MODULES:
        assert {t.name for t in load_module_targets('props',mod.__name__.split('.')[-1])} == set(mod.ART)
        for name,spec in mod.ART.items():
            parts=spec.layers()
            for im in parts:
                assert im.size == spec.size
                a=np.asarray(im)[...,3]>=128
                assert a.any(),name
                assert not a[[0,-1],:].any() and not a[:,[0,-1]].any(),name
            mod.TARGETS[name]['render'](tmp_path)
            meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
            assert (meta['frame_width'],meta['frame_height']) == spec.size
            assert [r['animation'] for r in meta['rows']] == (['idle','fracture'] if spec.authored else ['idle'])
            with Image.open(tmp_path/meta['image']) as im:
                atlas=im.convert('RGBA')
            assert_visible_equal(spec.assemble(parts),restore(atlas,spec.size,meta['rows'][0]['rects'][0]))
            if spec.authored:
                rects=meta['rows'][1]['rects']
                parts=sorted(parts,key=lambda im:-sum(i*n for i,n in enumerate(im.getchannel('A').histogram())))
                assert len(rects)==len(parts)
                for im,rect in zip(parts,rects):
                    assert_visible_equal(im,restore(atlas,spec.size,rect))
