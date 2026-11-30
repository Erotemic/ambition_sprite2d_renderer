"""Changing a rig's canvas preserves its authored coordinate relationships."""
import copy

import pytest

from ambition_sprite2d_renderer.authoring.pose_audit import audit_document
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, reframe_document


def fixture():
    doc=RigDocument.new_empty("framing")
    x,y=doc.solve("",0,sampled_channels={})[0]["torso"].origin
    doc.data["continuity"]=[{"name":"joint", "carried":{"bone":"torso","points":[[x,y]]},
        "within":{"bone":"pelvis","polygons":[[[x-2,y-2],[x+2,y-2],[x+2,y+2],[x-2,y+2]]]},"tolerance":.1}]
    doc.data["clips"]={"attached":{"frames":1,"loop":False,"channels":{}},
        "broken":{"frames":1,"loop":False,"channels":{"bone.torso.y":{"const":12.}}}}
    return doc


def continuity_results(doc):
    return [(f.animation,v.code) for f in audit_document(doc).frames for v in f.findings if v.code=="part_continuity_gap"]


def test_reframing_carries_rest_annotations_without_changing_pose_or_diagnostics():
    doc=fixture()
    before=copy.deepcopy(doc.data)
    findings=continuity_results(doc)
    assert findings==[("broken","part_continuity_gap")]
    world=doc.solve("attached",0)[0]
    reframe_document(doc.data,width=224,height=192,center_x=112.,ground_y=153.,render_scale=3)
    assert doc.data["bones"]==before["bones"] and doc.clips==before["clips"]
    assert continuity_results(doc)==findings
    moved=doc.solve("attached",0)[0]
    for name,value in world.items():
        assert moved[name].origin==pytest.approx((value.origin[0]+48.,value.origin[1]+52.))
    # A later size/resolution-only update must not translate a second time.
    annotations=copy.deepcopy(doc.data["continuity"])
    reframe_document(doc.data,width=256,render_scale=2)
    assert doc.data["continuity"]==annotations


def test_reframe_translates_existing_shapes_without_migrating_or_double_moving_aliases():
    doc=fixture()
    rect={"kind":"rect","x":10.,"y":20.,"w":8.,"h":9.}
    polygon={"kind":"polygon","points":[[1.,2.],[3.,4.],[5.,2.]]}
    doc.data["gameplay_geometry"]={"space":"rig_frame_pixels","collision":{"shape":rect},
        "hurtboxes":{"profiles":{"body":{"shapes":[rect]}},"clips":{"attack":{"override":{"shape":polygon}}}},
        "hitboxes":{"clips":{"attack":{"shapes":[{"kind":"circle","cx":2.,"cy":3.,"r":4.}]}}}}
    reframe_document(doc.data,center_x=74.,ground_y=121.)
    assert rect=={"kind":"rect","x":20.,"y":40.,"w":8.,"h":9.}
    assert polygon["points"]==[[11.,22.],[13.,24.],[15.,22.]]
    assert "shape" in doc.data["gameplay_geometry"]["collision"]
    assert doc.data["gameplay_geometry"]["hitboxes"]["clips"]["attack"]["shapes"][0]["cx"]==12.


def test_implicit_origin_tracks_size_and_unknown_geometry_space_is_not_partly_mutated():
    data={"frame":{"width":64,"height":80},"continuity":[]}
    reframe_document(data,width=128,height=120)
    assert data["frame"]=={"width":128,"height":120}
    data["gameplay_geometry"]={"space":"different_basis"}
    before=copy.deepcopy(data)
    with pytest.raises(ValueError,match="unknown coordinate space"):
        reframe_document(data,width=256)
    assert data==before
