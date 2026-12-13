"""Regression tests for local strand compositing and static elevation output."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.authoring.common_draw import Canvas
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_pasta_tangles as kit


def test_self_crossing_strand_has_opaque_center_and_no_detached_alpha():
    # Two long diagonal strokes intersect at the center, joined by a curve.
    # The earlier whole-outline approach left a hole at the intersection.
    points=[(32,32),(74,74),(118,118),(130,76),(118,32),(74,74),(32,118)]
    c=Canvas((160,160),super_scale=4)
    kit.strand(c,points,20,seed=5,ruffle=0,taper=0,grain=False)
    a=np.asarray(c.finish())[...,3]
    assert a[71:78,71:78].min()==255
    assert a[10:22,10:22].max()==0
    assert not a[[0,-1],:].any() and not a[:,[0,-1]].any()


def test_single_ring_has_transparent_opening():
    c=Canvas((180,180),super_scale=3)
    kit.ring_pasta(c,(90,90),45,42,.15,4)
    alpha=np.asarray(c.finish())[...,3]
    assert alpha[87:94,87:94].max()==0
    assert alpha[89,133]>200
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()


def test_registration():
    assert {t.name for t in load_module_targets('props','noodle_pasta_tangles')}==set(kit.ART)==set(kit.ROLES)


@pytest.mark.parametrize('name', ['noodle_karst_elbow_reef','noodle_karst_offset_aperture','noodle_karst_tortellini_bank'])
def test_representative_sheet_publication(name,tmp_path):
    a=kit.ART[name];im=a.assemble();src=np.asarray(im);alpha=src[...,3]
    assert im.size==a.size and alpha.max()==255
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()
    assert im.tobytes()==a.assemble().tobytes()
    dense=a.preview_frame(2);da=np.asarray(dense)[...,3]
    assert dense.size==tuple(2*n for n in a.size)
    assert not da[[0,-1],:].any() and not da[:,[0,-1]].any()
    kit.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==a.size
    row,=meta['rows'];r,=row['rects'];x,y,w,h=(r[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        rebuilt=Image.new('RGBA',a.size)
        rebuilt.paste(atlas.crop((x,y,x+w,y+h)),tuple(r.get('off',(0,0))))
    mask=alpha>=128;actual=np.asarray(rebuilt)
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],src[mask])
