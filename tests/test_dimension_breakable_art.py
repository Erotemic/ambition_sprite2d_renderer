"""Source and packed-atlas contracts for dimension-specific incidental props."""
from importlib import import_module

import numpy as np
import pytest
import yaml
from PIL import Image
from scipy.ndimage import label

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import dimension_math_models as math_art
from ambition_sprite2d_renderer.targets.props import dimension_automaton_props as automaton_art

MODULES=tuple(import_module('ambition_sprite2d_renderer.targets.props.dimension_'+stem)
              for stem in ('pasta_props','math_models','automaton_props','neural_growths',
                           'science_apparatus','business_clutter'))
CASES=[(mod,name) for mod in MODULES for name in mod.ART]


def restore(atlas,size,rect):
    x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    im=Image.new('RGBA',size)
    im.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    return im


def equal_visible(a,b):
    a,b=np.asarray(a),np.asarray(b)
    mask=a[...,3]>=128
    assert np.array_equal(mask,b[...,3]>=128)
    assert np.array_equal(a[mask],b[mask])


@pytest.mark.parametrize('mod,name',CASES,ids=[name for _,name in CASES])
def test_published_art(mod,name,tmp_path):
    spec=mod.ART[name];parts=spec.layers();again=spec.layers()
    assert len(parts)==len(again)
    for part,repeated in zip(parts,again):
        assert part.size==spec.size
        assert part.tobytes()==repeated.tobytes()
        alpha=np.asarray(part)[...,3]>=128
        assert label(alpha,np.ones((3,3)))[1]==1
        assert not np.any(alpha[[0,-1],:])
        assert not np.any(alpha[:,[0,-1]])
    mod.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    with Image.open(tmp_path/meta['image']) as page:
        atlas=page.convert('RGBA')
    equal_visible(spec.assemble(parts),restore(atlas,spec.size,meta['rows'][0]['rects'][0]))
    assert [row['animation'] for row in meta['rows']]==(['idle','fracture'] if spec.authored else ['idle'])
    if spec.authored:
        rows=meta['rows'][1]['rects']
        parts=sorted(parts,key=lambda im:-sum(i*n for i,n in enumerate(im.getchannel('A').histogram())))
        assert len(parts)==len(rows)
        for part,rect in zip(parts,rows):equal_visible(part,restore(atlas,spec.size,rect))


def test_discovery_and_unique_ids():
    names=[]
    for mod in MODULES:
        stem=mod.__name__.split('.')[-1]
        assert {t.name for t in load_module_targets('props',stem)}==set(mod.ART)
        names.extend(mod.ART)
    assert len(names)==len(set(names))==12


def test_dodecahedron_is_regular_and_supported():
    v,faces=math_art.dodecahedron()
    assert len(v)==20 and len(faces)==12 and all(len(f)==5 for f in faces)
    edges=[np.linalg.norm(v[f[i]]-v[f[(i+1)%5]]) for f in faces for i in range(5)]
    assert np.ptp(edges)<1e-6
    transformed=math_art.projected(v,faces,.37)
    assert np.count_nonzero(np.isclose(transformed[:,1],transformed[:,1].max()))==5


def test_sierpinski_cast_has_open_holes():
    spec=math_art.ART['math_incidental_sierpinski_cast']
    a=np.asarray(spec.assemble())[...,3]
    assert a[58,48]==0  # interior of largest opening
    assert a[22,48]>=128  # solid tip


def test_cellular_specimens_are_still_lifes():
    # The pattern is the actual specimen painter's input, not an independent
    # description of it. This also prevents a mislabeled pattern after edits.
    for spec in automaton_art.ART.values():
        pattern=spec.layers.args[1]
        live={(i,j) for i,row in enumerate(pattern) for j,c in enumerate(row) if c=='1'}
        adjacent={(i+di,j+dj) for i,j in live for di in (-1,0,1) for dj in (-1,0,1)}
        def count(p):
            return sum((p[0]+di,p[1]+dj) in live for di in (-1,0,1) for dj in (-1,0,1) if di or dj)
        assert {p for p in adjacent if count(p)==3 or (p in live and count(p)==2)}==live
