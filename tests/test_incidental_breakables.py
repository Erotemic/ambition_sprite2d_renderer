"""Publication contract for incidental scenery and authored constituent art."""
from pathlib import Path

import numpy as np
from PIL import Image
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import (
    incidental_crystals, incidental_fungi, incidental_baskets, incidental_votive_figures,
)

MODULES = (incidental_crystals, incidental_fungi, incidental_baskets, incidental_votive_figures)


def restore(atlas, size, rect):
    x,y,w,h = (rect[k] for k in ('x','y','w','h'))
    im=Image.new('RGBA',size)
    im.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    return im


def test_incidental_publication(tmp_path):
    names=set()
    for mod in MODULES:
        stem=mod.__name__.split('.')[-1]
        assert {t.name for t in load_module_targets('props',stem)} == set(mod.ART)
        for name,spec in mod.ART.items():
            assert name not in names
            names.add(name)
            parts=spec.layers()
            for im in parts:
                assert im.size == spec.size
                alpha=np.asarray(im)[...,3]
                assert np.any(alpha>=128)
                assert not np.any(alpha[[0,-1],:]>=128)
                assert not np.any(alpha[:,[0,-1]]>=128)
            source=spec.assemble(parts)
            mod.TARGETS[name]['render'](tmp_path)
            meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
            assert (meta['frame_width'],meta['frame_height']) == spec.size
            with Image.open(tmp_path/meta['image']) as im:
                atlas=im.convert('RGBA')
            idle=restore(atlas,spec.size,meta['rows'][0]['rects'][0])
            def assert_visible_equal(a,b):
                a,b=np.asarray(a),np.asarray(b)
                mask=a[...,3]>=128
                assert np.array_equal(mask,b[...,3]>=128),name
                assert np.array_equal(a[mask],b[mask]),name
            assert_visible_equal(source,idle)
            assert [r['animation'] for r in meta['rows']] == (['idle','fracture'] if spec.authored else ['idle'])
            if spec.authored:
                rows=meta['rows'][1]['rects']
                assert len(rows)==len(parts)
                parts=sorted(parts,key=lambda im:-sum(i*n for i,n in enumerate(im.getchannel('A').histogram())))
                for part,rect in zip(parts,rows):
                    assert_visible_equal(part,restore(atlas,spec.size,rect))
