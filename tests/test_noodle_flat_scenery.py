"""Head-on scenery: preserve logical frames, planar construction and publication."""
import importlib
import numpy as np
import pytest
import yaml
from PIL import Image

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import _flat_scenery_art as shared
from ambition_sprite2d_renderer.targets.props import _noodle_flat_art as flat
from ambition_sprite2d_renderer.targets.props import noodle_flat_scenery as new

MODULES=('noodle_temple_terrain','noodle_temple_architecture','noodle_scenery_layers','noodle_flora')
MODS=[importlib.import_module('ambition_sprite2d_renderer.targets.props.'+m) for m in MODULES]
REVISED={name:(mod,mod.ART[name]) for mod in MODS for name in mod.ART if name in flat.REVISIONS}


def test_registry_ownership():
    assert REVISED.keys()==flat.REVISIONS.keys()
    assert len(REVISED)==sum(n in flat.REVISIONS for m in MODS for n in m.ART)
    assert {t.name for t in load_module_targets('props','noodle_flat_scenery')}==set(new.ART)
    assert not (set(new.ART)&set(REVISED))
    assert set(new.ROLES)==set(new.ART)


@pytest.mark.parametrize('name', sorted(set(REVISED)|set(new.ART)))
def test_frame_roundtrip(name,tmp_path):
    mod,spec=REVISED[name] if name in REVISED else (new,new.ART[name])
    im=spec.assemble();a=np.asarray(im);alpha=a[...,3]
    assert im.size==spec.size and alpha.max()==255
    assert not alpha[[0,-1],:].any() and not alpha[:,[0,-1]].any()
    shared._frame.cache_clear()
    assert im.tobytes()==spec.assemble().tobytes()
    mod.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows']; rect,=row['rects']
    x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        reconstructed=Image.new('RGBA',spec.size)
        reconstructed.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    b=np.asarray(reconstructed);mask=alpha>=128
    assert np.array_equal(b[...,3]>=128,mask)
    assert np.array_equal(b[mask],a[mask])


@pytest.mark.parametrize('kind', ('cliff','ledge','platform','stairs','bank'))
def test_planar_treads(kind):
    profile,crown=flat.lasagna_profile((240,184),kind)
    assert all(x==u or y==v for (x,y),(u,v) in zip(crown,crown[1:]))
    assert profile[:len(crown)]==crown
    assert all(0<x<240 and 0<y<184 for x,y in profile)


@pytest.mark.parametrize('target', ('noodle_terrain_natural_macaroni_arch','noodle_terrain_grand_gateway','noodle_temple_macaroni_archway'))
def test_arch_openings_are_clear(target):
    im=REVISED[target][1].assemble();w,h=im.size
    assert np.asarray(im)[h//2:h-8,w//2-8:w//2+8,3].max()==0


def test_bridge_shared_walking_line():
    a,b,c=[np.asarray(REVISED['noodle_layer_bridge_'+role][1].assemble())[...,3]>=128 for role in ('rear','middle','front')]
    assert a.shape==b.shape==c.shape
    assert abs(int(np.where(a)[0].max())-int(np.where(c)[0].max()))<=1
    assert np.where(b)[0].min()<=np.where(a)[0].max()<np.where(b)[0].max()
    assert np.where(a)[0].min()<np.where(c)[0].min()


def test_polished_lasagna_walk_edge_and_erosion():
    # All terrain lip endpoints and treads are still aligned to V5.
    for kind,top in [('cliff',10),('ledge',13),('bank',12),('platform',12)]:
        shape,crown=flat.lasagna_profile((240,184),kind)
        assert crown == [(9,top),(231,top)]
        assert max(y for _,y in shape)==177
    shape,crown=flat.lasagna_profile((240,184),'cliff')
    assert len(shape)>20
    a=np.asarray(new.ART['noodle_flat_lasagna_bank'].assemble())
    b=np.asarray(new.ART['noodle_flat_lasagna_bank_variant'].assemble())
    assert np.array_equal(a[...,3]>=128,b[...,3]>=128)
    assert not np.array_equal(a,b)


def test_new_fringe_cards_leave_open_space():
    for name in ('hanging_tangle','root_fringe'):
        a=np.asarray(new.ART['noodle_flat_'+name].assemble())[...,3]
        assert .02 < np.count_nonzero(a>=128)/a.size < .55
        assert not np.any(a[-3:])
    assert new.ROLES['noodle_flat_cavern_recess']=='backdrop'
    assert new.ROLES['noodle_flat_cavern_buttress']=='backdrop'


def test_willow_variants_and_dense_source():
    original=REVISED['noodle_flora_spaghetti_willow'][1]
    trees=[original,new.ART['noodle_flat_willow_slender'],new.ART['noodle_flat_willow_broad']]
    masks=[np.asarray(t.assemble())[...,3]>=128 for t in trees]
    assert all(t.size==(248,216) for t in trees)
    assert all(mask[190:210,100:150].any() for mask in masks)
    assert all(not np.array_equal(a,b) for i,a in enumerate(masks) for b in masks[i+1:])
    for t in [original,REVISED['noodle_layer_bridge_middle'][1]]:
        dense=t.preview_frame(2)
        assert dense.size==tuple(n*2 for n in t.size)
        assert t.preview_frame(1).tobytes()==t.assemble().tobytes()
        assert not np.array_equal(np.asarray(dense),np.asarray(t.assemble().resize(dense.size)))
        with pytest.raises(ValueError):t.preview_frame(0)


def test_shoreline_geology_preserves_frames_and_distinct_profiles():
    for target in ('sugar_crystal_cluster','amber_sugar_cluster','mint_sugar_cluster',
                   'rose_sugar_cluster','hanging_sugar_crystals','sugar_geode'):
        spec=REVISED['noodle_terrain_'+target][1]
        assert isinstance(spec,shared.FlatPropArt)
        dense=spec.preview_frame(2)
        assert dense.size==tuple(n*2 for n in spec.size)
    banks=[new.ART['noodle_flat_'+name] for name in ('lasagna_bank','lasagna_broken_bank','lasagna_overhanging_bank')]
    assert all(s.size==(480,256) for s in banks)
    masks=[np.asarray(s.assemble())[...,3]>=128 for s in banks]
    assert all(not np.array_equal(a,b) for i,a in enumerate(masks) for b in masks[i+1:])
    for kind in ('broken_bank','overhanging_bank'):
        shape,crown=flat.lasagna_profile((480,256),kind)
        assert len({y for _,y in crown})>3
        assert shape[:len(crown)]==crown
        assert max(y for _,y in shape)==249


def test_foam_is_registered_and_bubbles_are_translucent():
    water=new.ART['noodle_flat_soda_bank_front']
    foam=new.ART['noodle_flat_soda_foam_crest']
    assert water.size==foam.size==(640,160)
    a=np.asarray(foam.assemble())[...,3]
    yy,xx=np.where(a>=128)
    assert len(xx)>100
    assert np.max(np.abs(yy-(18+2.5*np.sin(xx*.05)+1.5*np.sin(xx*.19))))<19
    assert not np.any(a[35:])
    bubbles=np.asarray(new.ART['noodle_flat_soda_bubble_cluster'].assemble())[...,3]
    assert np.count_nonzero((bubbles>25)&(bubbles<220))>100


LASAGNA_TARGETS = {
    'noodle_terrain_white_lasagna_cliff':'cliff',
    'noodle_terrain_white_lasagna_ledge':'ledge',
    'noodle_temple_lasagna_platform':'platform',
    'noodle_temple_lasagna_staircase':'stairs',
    'noodle_flat_lasagna_bank':'bank',
    'noodle_flat_lasagna_bank_variant':'bank',
    'noodle_flat_lasagna_broken_bank':'broken_bank',
    'noodle_flat_lasagna_overhanging_bank':'overhanging_bank',
}


@pytest.mark.parametrize('name,kind',LASAGNA_TARGETS.items())
def test_lasagna_ingredient_contrast_and_unchanged_outline(name,kind):
    spec=REVISED[name][1] if name in REVISED else new.ART[name]
    im=spec.assemble()
    shape,_=flat.lasagna_profile(spec.size,kind)
    reference=flat.Canvas(spec.size,super_scale=3)
    reference.poly(shape,'#ffffff',None)
    reference.line(shape,'#ffffff',.85,True)
    assert np.array_equal(np.asarray(im)[...,3],np.asarray(reference.finish())[...,3])
    # This guards the design's material contrast at a distant viewing scale;
    # it is not a semantic image-recognition test.
    for density in (1,3):
        a=np.asarray(im.resize(tuple(max(1,n//density) for n in im.size),Image.Resampling.LANCZOS)).astype(np.int16)
        r,g,b,alpha=a.transpose(2,0,1)
        solid=alpha>=128
        red=solid&(r>g+40)&(g<150)&(r>b+38)
        cream=solid&(r>210)&(g>170)&(b>120)
        assert red.sum()/solid.sum()>.21
        assert cream.sum()/solid.sum()>.24
        # At least two red filling courses with cream between them.
        red_rows=red.sum(axis=1)>solid.sum(axis=1)*.42
        cream_rows=cream.sum(axis=1)>solid.sum(axis=1)*.42
        changes=np.flatnonzero(np.diff(red_rows.astype(np.int8),prepend=0)==1)
        assert len(changes)>=2
        assert any(cream_rows[a:b].any() for a,b in zip(changes,changes[1:]))


@pytest.mark.parametrize('size', ((196,78),(216,160),(240,128),(240,184),(480,256)))
def test_lasagna_shared_course_boundaries_and_local_compression(size):
    w,h=size
    for seed in (31,38,93,211):
        edges=flat._lasagna_course_edges(w,h,seed)
        x=np.linspace(0,w,241)
        profiles=np.asarray([[edge(v) for v in x] for edge in edges])
        heights=-np.diff(profiles,axis=0)
        nominal=(h-13)/(len(edges)-1)
        # Neighboring fillings share a boundary; buckles never cross sheets.
        assert heights.min()>nominal*.30
        assert np.max(np.ptp(heights,axis=1))>nominal*.14
        # Localized curd pockets retain a substantial red course elsewhere.
        for k in range(len(edges)-1):
            split=flat._lasagna_filling_split(w,seed,k)
            t=np.asarray([split(v) for v in x])
            assert t.min()>=.24 and t.max()<=.83
            assert t.min()<.48 and t.max()>.65
