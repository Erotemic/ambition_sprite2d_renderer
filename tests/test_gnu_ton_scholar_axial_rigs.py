"""The front/rear views share the established scale and attachment identities."""
from pathlib import Path
import math

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.authoring.part_hierarchy import rig_track_parents
from ambition_sprite2d_renderer.targets.characters.gnu_ton_scholar_fighter import (
    RIG, AXIAL_RIGS, scholar_view_documents, scholar_row_documents,
)


def test_axial_views_use_same_scale_and_anatomical_attachments():
    base, front, back = scholar_view_documents(RigDocument.load(RIG))
    assert len({d.svg_source['path'] for d in (base, front, back)}) == 3
    for d in (front, back):
        assert d.svg_source['scale'] == base.svg_source['scale']
        assert all(d.frame[k] == base.frame[k] for k in ('width','height','center_x','ground_y','ankle_h'))
        assert {b['name']: b['parent'] for b in d.bones} == {b['name']: b['parent'] for b in base.bones}
        parts = {p['name']: p for p in d.parts}
        for prop, hand in [('principia_book','far_hand'),('quill','near_hand')]:
            assert parts[prop]['bone'] == parts[hand+'_fist']['bone'] == hand
            assert parts[prop]['pivot'] == parts[hand+'_fist']['pivot']
            assert parts[prop]['z'] < parts[hand+'_fist']['z']
        assert all(next(b for b in d.bones if b['name']==name)['parent']=='pelvis' for name in ('tail_near','tail_far'))
    assert 'head_face' in {p['name'] for p in front.parts}
    assert 'head_face' not in {p['name'] for p in back.parts}
    parents = rig_track_parents([d.data for d in (base,front,back)])
    assert parents['principia_book'] == 'far_hand_fist'
    assert parents['quill'] == 'near_hand_fist'


def test_axial_idle_keeps_props_on_their_anatomical_sides_and_feet_planted():
    for path, view, sign in zip(AXIAL_RIGS,('front','back'),(1,-1)):
        d=RigDocument.load(path)
        row='idle_'+view
        for i in range(65):
            w,p=d.solve(row,i/64)
            assert sign*(w['near_hand'].origin[0]-w['far_hand'].origin[0]) > 25
            assert p['prop.book']==p['prop.quill']==1
            assert abs(w['near_foot'].origin[1]-w['far_foot'].origin[1])<.01
            for side in ('near','far'):
                assert abs(w[side+'_foot'].origin[1]-(d.frame['ground_y']-d.frame['ankle_h']))<.01
            if view=='front':
                assert p['eye.open'] in (0,1) and p['eye.open']+p['eye.shut']==1


def test_axial_rows_do_not_replace_any_combat_row():
    for name in ('fighter','boss','villain'):
        base=RigDocument.load(RIG.with_name('gnu_ton_scholar_'+name+'.rig.json'))
        owners=scholar_row_documents(base)
        assert set(owners)==set(base.clips)|{'idle_front','idle_back'}
        assert all(owners[r] is base for r in base.clips)
        assert owners['idle_front'] is not owners['idle_back']


def test_front_face_remains_an_opaque_head_attachment_through_blinks():
    front, back = (RigDocument.load(path) for path in AXIAL_RIGS)
    parts = {p['name']: p for p in front.parts}
    face = parts['head_face']
    for name in ('eye_open', 'eye_shut', 'mouth_closed'):
        part = parts[name]
        assert part['bone'] == face['bone'] == 'head'
        assert part['pivot'] == face['pivot']
        assert part['z'] > face['z']
    assert 'opacity_channel' not in face
    for i in range(129):
        _, p = front.solve('idle_front', i / 128)
        assert p['mouth.closed'] == 1
        assert p['eye.open'] in (0, 1)
        assert p['eye.open'] + p['eye.shut'] == 1
    assert not {'head_face', 'eye_open', 'eye_shut', 'mouth_closed'} & {
        p['name'] for p in back.parts
    }


def test_sleeve_cap_ink_remains_on_arm_below_jacket():
    """A shoulder contour is an underlay, not a separately moving garment.

    All three views use the same two-track sleeve construction. The guard's
    depth changes and other combat poses must not move the cap above the
    fabric or detach it from the actual sleeve's pivot.
    """
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts, visible_parts

    views = scholar_view_documents(RigDocument.load(RIG))
    parents = rig_track_parents([d.data for d in views])
    for side in ('near', 'far'):
        assert parents[side+'_shoulder_ink'] == side+'_arm_upper'
    documents = (*views, *(RigDocument.load(RIG.with_name(f'gnu_ton_scholar_{name}.rig.json'))
                           for name in ('boss', 'villain')))
    for doc in documents:
        parts = {p['name']: p for p in doc.parts}
        for side in ('near', 'far'):
            cap, cloth = parts[side+'_shoulder_ink'], parts[side+'_arm_upper']
            for field in ('bone', 'pivot', 'rest_angle'):
                assert cap[field] == cloth[field]
            assert cap['bone'] == side+'_arm_u'
            assert 'opacity_channel' not in cap
        for row in doc.clips:
            for i in range(17):
                params = doc.sample(row, i/16)
                ranks = {p['name']: j for j,p in enumerate(
                    ordered_parts(visible_parts(doc.parts, doc.features), params))}
                for side in ('near', 'far'):
                    assert ranks[side+'_shoulder_ink'] < ranks['torso_coat'], (doc.name,row,i,side)
                    assert ranks[side+'_shoulder_ink'] < ranks[side+'_arm_upper'], (doc.name,row,i,side)


def test_rear_depth_places_implements_behind_sleeves_and_elbows_in_front():
    """Rear view sees the backs of the sleeves, not the front of the book."""
    from xml.etree import ElementTree as ET
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts, visible_parts

    for path, view in zip(AXIAL_RIGS, ('front', 'back')):
        doc = RigDocument.load(path)
        row = 'idle_' + view
        # Keep the editor drawing and runtime rig in the same paint order.
        source = (path.parent / doc.svg_source['path']).resolve()
        layer = ET.parse(source).find(f'.//*[@id="scholar-{view}"]')
        svg_parts = [p for p in layer if p.get('data-rig-part')]
        svg_ranks = {p.get('data-rig-part'): i for i, p in enumerate(svg_parts)}
        svg_z = {p.get('data-rig-part'): float(p.get('data-rig-z')) for p in svg_parts}
        assert all(svg_z[p['name']] == p['z'] for p in doc.parts)

        def check(ranks):
            for side, prop in (('far', 'principia_book'), ('near', 'quill')):
                upper, lower, cuff, hand = (side + suffix for suffix in (
                    '_arm_upper', '_arm_lower', '_cuff', '_hand_fist'))
                if view == 'back':
                    assert ranks[prop] < ranks['torso_coat'] < ranks[lower]
                    assert ranks[lower] < ranks[cuff] < ranks[hand] < ranks[upper]
                else:
                    assert ranks['torso_coat'] < ranks[upper] < ranks[lower]
                    assert ranks[lower] < ranks[cuff] < ranks[prop] < ranks[hand]

        check(svg_ranks)
        for i in range(129):
            params = doc.sample(row, i / 128)
            ranks = {p['name']: j for j, p in enumerate(
                ordered_parts(visible_parts(doc.parts, doc.features), params))}
            check(ranks)


def test_axial_idle_has_stable_body_and_implements():
    # The articulated stance is a fixed hold. Only head acting may vary.
    # This also keeps the supersampled raster phases of the held parts fixed.
    for path, view in zip(AXIAL_RIGS, ('front', 'back')):
        doc = RigDocument.load(path)
        row = 'idle_' + view
        rest, _ = doc.solve(row, 0.)
        for i in range(129):
            worlds, _ = doc.solve(row, i/128)
            for name, bone in worlds.items():
                if name in ('head', 'wig_queue', 'star_halo'):
                    continue
                assert math.dist(bone.origin, rest[name].origin) < 1e-6, (view, name)
                assert abs(bone.angle - rest[name].angle) < 1e-6, (view, name)
            assert abs(worlds['head'].angle - rest['head'].angle) <= 1.801
            assert math.dist(worlds['head'].origin, rest['head'].origin) < 1e-6


def test_peruke_rolls_have_view_specific_occlusion_and_share_head_pivot():
    """The temple curls are in front of skin but on the far side in rear view."""
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts, visible_parts
    from xml.etree import ElementTree as ET

    for path, view in zip(AXIAL_RIGS, ('front', 'back')):
        doc = RigDocument.load(path)
        parts = {p['name']: p for p in doc.parts}
        rolls = [p for name,p in parts.items() if name.startswith('wig_curl_')]
        assert len(rolls) == 6
        crown = parts['wig_crown']
        source = (path.parent / doc.svg_source['path']).resolve()
        layer = ET.parse(source).find(f'.//*[@id="scholar-{view}"]')
        editor_ranks = {p.get('data-rig-part'): i for i,p in enumerate(layer)
                        if p.get('data-rig-part')}
        for roll in rolls:
            assert roll['bone'] == crown['bone'] == 'head'
            assert roll['pivot'] == crown['pivot']
            assert 'opacity_channel' not in roll

        def check(ranks):
            for roll in rolls:
                name = roll['name']
                if view == 'back':
                    assert ranks[name] < ranks['neck_base'] < ranks['wig_back_mass']
                    assert ranks[name] < ranks['torso_coat']
                    assert ranks[name] < ranks['wig_crown'] < ranks['wig_queue']
                else:
                    assert ranks['head_face'] < ranks['eye_open'] < ranks[name]
                    assert ranks['head_face'] < ranks['eye_shut'] < ranks[name]
                    assert ranks['wig_crown'] < ranks[name]
        check(editor_ranks)
        for i in range(129):
            params = doc.sample('idle_' + view, i / 128)
            ranks = {p['name']: j for j,p in enumerate(
                ordered_parts(visible_parts(doc.parts, doc.features), params))}
            check(ranks)
