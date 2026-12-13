"""Independent depth cards: shared layout, publication, and clear play space."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_scenery_layers as props


def test_registry_and_roles():
    assert {t.name for t in load_module_targets('props','noodle_scenery_layers')} == set(props.ART)
    assert len(props.ART) == 31
    assert set(props.ROLES) == set(props.ART)
    assert set(props.ROLES.values()) == {'backdrop','middle','foreground'}
    assert len(props.STACKS)==9


@pytest.mark.parametrize('name',props.ART)
def test_publication(name,tmp_path):
    spec=props.ART[name]; im=spec.assemble(); a=np.asarray(im)
    assert im.size==spec.size
    assert a[...,3].max()>=150
    assert not a[[0,-1],:,3].any()
    assert not a[:,[0,-1],3].any()
    assert 0 < np.count_nonzero(a[...,3]>=128) < a.shape[0]*a.shape[1]*.7
    props.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows'];assert row['animation']=='idle'
    rect,=row['rects']; x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored=Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(restored); mask=a[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],a[mask])


@pytest.mark.parametrize('name',props.STACKS)
def test_shared_frames_and_separate_components(name):
    ids=props.STACKS[name]; ims=[props.ART[n].assemble() for n in ids]
    assert len({im.size for im in ims})==1
    assert len({im.tobytes() for im in ims})==3
    # Each card contributes pixels not occupied by its peers in the aligned stack.
    masks=[np.asarray(im)[...,3]>=128 for im in ims]
    for i,mask in enumerate(masks):
        peers=np.logical_or.reduce([m for j,m in enumerate(masks) if j!=i])
        assert np.count_nonzero(mask & ~peers)>20
    assert props.ROLES[ids[2]]=='foreground'
    assert props.ROLES[ids[1]]=='middle'


@pytest.mark.parametrize('family',['ceiling_curtain','noodle_web','pasta_vault','spaghetti_reeds','buttercup_bank'])
def test_foreground_preserves_center_view(family):
    im=props.ART[props.STACKS[family][2]].assemble()
    a=np.asarray(im)[...,3]
    h,w=a.shape
    assert np.count_nonzero(a[h//2:h-8,w//3:2*w//3]>=128)==0


def test_bridge_roles_and_actor_occlusion():
    rear,deck,front=props.STACKS['bridge']
    assert [props.ROLES[n] for n in (rear,deck,front)]==['middle','middle','foreground']
    # Parallel flat elevations can coincide at a shared post. Test the full
    # profiles rather than demanding a distinct silhouette at a single x.
    a,b,c=[np.asarray(props.ART[n].assemble())[...,3]>=128 for n in (rear,deck,front)]
    assert np.count_nonzero(c & ~a)>20
    assert np.where(a)[0].min()<np.where(c)[0].min()
    assert abs(int(np.where(a)[0].max())-int(np.where(c)[0].max()))<=1
    assert np.where(b)[0].min()<=np.where(a)[0].max()<np.where(b)[0].max()


def test_translucent_bubbles():
    a=np.asarray(props.ART[props.STACKS['soda_mist'][0]].assemble())[...,3]
    assert np.count_nonzero((a>20)&(a<128))>100


def test_uncached_determinism():
    spec=props.ART[props.STACKS['ceiling_curtain'][2]]
    before=spec.assemble().tobytes();props.frame.cache_clear()
    assert before==spec.assemble().tobytes()
