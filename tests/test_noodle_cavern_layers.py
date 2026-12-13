"""Flat cavern cards: registration, clipping, clear openings and publication."""
import numpy as np
import pytest
import yaml
from PIL import Image
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_cavern_layers as cavern


def test_ownership_and_roles():
    assert {t.name for t in load_module_targets('props','noodle_cavern_layers')}==set(cavern.ART)
    assert set(cavern.ART)==set(cavern.ROLES)
    assert cavern.ROLES['noodle_cavern_canopy_rim']=='foreground'
    assert cavern.ROLES['noodle_cavern_vault_mantle']=='backdrop'


@pytest.mark.parametrize('name',sorted(cavern.ART))
def test_publication_and_source_density(name,tmp_path):
    spec=cavern.ART[name]
    im=spec.assemble();a=np.asarray(im); alpha=a[...,3]
    assert im.size==spec.size and alpha.max()==255
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()
    assert im.tobytes()==spec.assemble().tobytes()
    dense=spec.preview_frame(2)
    assert dense.size==tuple(n*2 for n in spec.size)
    assert not np.asarray(dense)[[0,-1],:,3].any()
    assert not np.asarray(dense)[:,[0,-1],3].any()
    cavern.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows'];rect,=row['rects'];x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        reconstructed=Image.new('RGBA',spec.size)
        reconstructed.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    b=np.asarray(reconstructed);mask=alpha>=128
    assert np.array_equal(b[...,3]>=128,mask)
    assert np.array_equal(b[mask],a[mask])


@pytest.mark.parametrize('name',('vault_mantle','vault_ragged','canopy_rim'))
def test_rims_have_clear_openings(name):
    alpha=np.asarray(cavern.ART['noodle_cavern_'+name].assemble())[...,3]
    h,w=alpha.shape
    assert alpha[h//8,w//2]>=250
    assert alpha[int(h*.8):,int(w*.40):int(w*.60)].max()==0
    assert np.count_nonzero(alpha>=128)/alpha.size<.75


def test_independent_silhouette_variants():
    def alpha(name):return np.asarray(cavern.ART['noodle_cavern_'+name].assemble())[...,3]>=128
    for a,b in (('mineral_shelf_low','mineral_shelf_high'),('stalagmite_bank','stalactite_bank'),('pasta_drapery','pasta_drapery_fine')):
        aa,bb=alpha(a),alpha(b)
        assert aa.shape==bb.shape and np.mean(aa!=bb)>.08
    assert alpha('stalagmite_bank')[-17:-13,15:-15].mean()>.8
    assert alpha('stalactite_bank')[13:17,15:-15].mean()>.8
