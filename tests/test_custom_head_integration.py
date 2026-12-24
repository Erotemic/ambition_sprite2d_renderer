"""The bespoke head uses the existing SVG-part and face-channel contracts."""
from dataclasses import replace
from xml.etree import ElementTree as ET
import json
import re

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import visible_parts
from ambition_sprite2d_renderer.chargen.face import all_face_channel_names, face_channels
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import draw_views, character_svg, view_document
from ambition_sprite2d_renderer.chargen.svgout import SvgFragment
from ambition_sprite2d_renderer.targets.characters.fia import REGIONS, fia_clips, hybrid_rig, load_spec, stage_features, using_art


def assert_refs(root):
    ids = [e.get('id') for e in root.iter() if e.get('id')]
    assert len(ids) == len(set(ids))
    for e in root.iter():
        for v in e.attrib.values():
            assert all(ref in ids for ref in re.findall(r'url\(#([^)]*)\)', v))


@pytest.mark.parametrize('view_key', ['front_3q', 'side'])
def test_custom_head_keeps_face_channel_and_pivot_contract(tmp_path, view_key):
    view = VIEW_BY_KEY[view_key]
    bones = []
    for look in ('fia', 'fia_touched', 'fia_void'):
        spec = load_spec(look)
        with using_art(look):
            fig, (dv,) = draw_views(spec, [view])
        parts = {p.name: p for p in dv.parts}
        assert parts['hair_back'].attachment[0] == 'head'
        assert parts['hair_back'].bone == 'ponytail'
        assert parts['hair_tie'].bone == 'head'
        assert isinstance(parts['head'].els[0], SvgFragment)
        assert set(all_face_channel_names()) <= {p.opacity for p in dv.parts}
        assert parts['face_eyes__neutral'].opacity_default == 1
        assert parts['face_eyes__angry'].opacity_default == 0
        assert parts['face_eyes__neutral'].els != parts['face_eyes__angry'].els
        assert parts['face_mouth__neutral__a'].els != parts['face_mouth__neutral__rest'].els
        assert not any(p.name == 'hair__overlay' for p in dv.parts)
        doc = view_document(spec, fig, dv, tmp_path/'probe.svg', tmp_path)
        bones.append(doc['bones'])
    assert bones[0] == bones[1] == bones[2]
    _, (plain,) = draw_views(spec, [view])
    assert not any(p.name == 'hair_tie' for p in plain.parts)


@pytest.mark.parametrize('view_key', ['front_3q', 'side'])
def test_custom_head_hybrid_scopes_clip_refs(tmp_path, view_key):
    view = replace(VIEW_BY_KEY[view_key], mirrored=True)
    src = load_spec('fia_touched')
    dst = load_spec('fia_void')
    with using_art('fia_touched'):
        src_fig, (src_view,) = draw_views(src, [view], keep_cells=True)
    with using_art('fia_void'):
        dst_fig, drawn = draw_views(dst, [view], keep_cells=True)
    dst_view, = drawn
    svg = tmp_path/'destination.svg'
    svg.write_text(character_svg(dst, state=face_channels('happy', 'a'), drawn=(dst_fig, drawn)))
    assert_refs(ET.parse(svg).getroot())
    doc = view_document(dst, dst_fig, dst_view, svg, tmp_path)
    doc['clips'] = fia_clips(dst_fig, view, doc, names=['idle'])
    rig_path = tmp_path/'destination.rig.json'
    rig_path.write_text(json.dumps(doc))
    hybrid = hybrid_rig(src, src_fig, src_view, rig_path, tmp_path/'hybrid',
                        source_target='fia_touched', target='fia_void')
    data = json.loads(hybrid.read_text())
    # The hybrid adds clips of its own (the stance change); hers stay as they were.
    assert {name: data['clips'][name] for name in doc['clips']} == doc['clips']
    assert data['svg_source']['origin'] == [dst_view.cell_x, 0]
    root = ET.parse(hybrid.parent/data['svg_source']['path']).getroot()
    assert_refs(root)
    assert any(el.get('clip-path','').startswith('url(#src-') for el in root.iter())

    def coat_parts(changed):
        return [part for part in visible_parts(data['parts'], stage_features(changed, REGIONS))
                if part['bone'] == 'near_coat_hem']

    before, after = coat_parts(0), coat_parts(len(REGIONS))
    assert len(before) == len(after) == 1
    assert before[0]['name'] == after[0]['name']
    assert before[0]['include'] != after[0]['include']


def test_the_full_sheet_holds_each_still_of_fias_turns():
    from ambition_sprite2d_renderer.chargen.body import build
    from ambition_sprite2d_renderer.targets.characters import fia

    target = "fia"
    library = fia.motion_library(target, build(fia.check(fia.load_spec(target))))
    demand = fia.fia_demand(fia._rows(target), library)
    for row, stills in fia.FIA_COMPOSED.items():
        for view, _ in stills:
            assert fia.turn_still(view) in demand[view], (row, view)
