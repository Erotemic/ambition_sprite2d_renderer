"""Representative contracts for static dungeon mechanisms and detached parts."""
import numpy as np
from PIL import Image
import pytest
import yaml

from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import noodle_dungeon as props


def test_registry():
    assert {target.name for target in load_module_targets('props', 'noodle_dungeon')} == set(props.ART)


@pytest.mark.parametrize('names', [('fork_lift_low','fork_lift_high'),
                                  ('dough_spring_extended','dough_spring_compressed'),
                                  ('cleaver_gate_raised','cleaver_gate_lowered'),
                                  ('basket_hoist_high','basket_hoist_low')])
def test_state_registration(names):
    a,b=(np.asarray(props.ART['noodle_dungeon_'+name].assemble()) for name in names)
    assert a.shape == b.shape
    assert not np.array_equal(a,b)
    assert np.array_equal(a[-12:],b[-12:])


def test_sheet_roundtrip(tmp_path):
    name='noodle_dungeon_strainer_gate_segment'
    spec=props.ART[name]
    pixels=np.asarray(spec.assemble())
    props.TARGETS[name]['render'](tmp_path)
    meta=yaml.safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    row,=meta['rows']; assert row['animation']=='idle'
    rect,=row['rects']; x,y,w,h=(rect[k] for k in ('x','y','w','h'))
    with Image.open(tmp_path/meta['image']) as atlas:
        restored=Image.new('RGBA',spec.size)
        restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
    actual=np.asarray(restored); mask=pixels[...,3]>=128
    assert np.array_equal(actual[...,3]>=128,mask)
    assert np.array_equal(actual[mask],pixels[mask])
    # A perforation is transparent, not an opaque painted black dot.
    holes=0
    for row in pixels[...,3]:
        opaque=np.flatnonzero(row>=128)
        if len(opaque)>1 and np.any(row[opaque[0]:opaque[-1]+1]==0): holes+=1
    assert holes>0
