"""Contracts for the vector backend of legacy Kit drawing recipes."""
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen.legacy_vector import VectorKit

WHITE=(255,255,255,255)
SKIN=(234,204,178,255)


def test_solid_preserves_union_and_namespaces_clip_ids():
    kit=VectorKit('test')
    def shape(d):
        kit.oval(d,kit.at(0,0),4,3,WHITE)
        kit.poly(d,[(2,-1),(6,0),(2,1)],WHITE)
    def detail(d):
        kit.line(d,[(-1,0),(1,1)],(20,30,40,255),.5)
    roots=[ET.fromstring('<g>'+kit.solid(('test',),shape,SKIN,detail)+'</g>') for _ in range(2)]
    seen=set()
    for root in roots:
        ids={e.get('id') for e in root.iter() if e.get('id')}
        assert ids and not seen.intersection(ids)
        seen.update(ids)
        assert len(root.findall('./defs/clipPath'))==5
        # Two outlines, then two fills, then the clipped lighting/detail.
        marks=root.findall('./path')
        assert len(marks)==4
        assert [m.get('stroke') for m in marks]==['#221630','#221630','none','none']
        assert root.find('./g').get('clip-path') in {f'url(#{i})' for i in ids}
        assert root.find('.//image') is None


def test_painter_supports_translucent_fill_and_inset_oval_ink():
    kit=VectorKit('test')
    root=ET.fromstring('<g>'+kit.piece(('lens',),lambda d:kit.oval(d,(0,0),4,3,(230,240,250,104),(0,0,0,255),.8))+'</g>')
    fill,ink=root.findall('path')
    assert float(fill.get('fill-opacity'))==pytest.approx(104/255,abs=1e-6)
    assert ink.get('stroke-width')=='0.8'
    assert 'A3.6 2.6' in ink.get('d')


def test_solid_rejects_unsupported_translucent_silhouette():
    kit=VectorKit('test')
    with pytest.raises(ValueError,match='opaque unstroked'):
        kit.solid(('invalid',),lambda d:kit.oval(d,(0,0),3,2,(255,255,255,100)),SKIN)
