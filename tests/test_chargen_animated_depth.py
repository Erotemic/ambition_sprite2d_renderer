"""Depth tracks must describe actual motion, not just rest-figure geometry."""
from copy import deepcopy
from pathlib import Path

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, ordered_parts, visible_parts
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.depth import CHANNEL_PREFIX, channel, stable_depth_order
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.motion import Clip, Kit, solve_clip
from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver
from ambition_sprite2d_renderer.chargen.rig import draw_views, character_svg, view_document, PX_PER_CM
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import calculator


def test_depth_tolerance_keeps_near_ties_without_violating_clear_order():
    prev = ['c', 'b', 'a']
    assert stable_depth_order(prev, {'a': 0., 'b': .4, 'c': .8}, 1.) == prev
    depths = {'a': 0., 'b': .8, 'c': 1.6}
    order = stable_depth_order(prev, depths, 1.)
    assert order.index('a') < order.index('c')
    assert stable_depth_order(order, depths, 1.) == order


def test_group_order_and_legacy_bone_overrides():
    parts = [dict(name='backing', bone='upper', z=2, depth_backing_group='a'),
             dict(name='skin', bone='upper', z=3, depth_group='a'),
             dict(name='torso', bone='torso', z=4),
             dict(name='sleeve', bone='upper', z=5, depth_group='a'),
             dict(name='held', bone='grip', z=6, depth_group='b')]
    def names(params):
        return [p['name'] for p in ordered_parts(parts, params)]
    assert names({}) == [p['name'] for p in parts]
    assert names({channel('a'): 1, channel('b'): 8}) == ['backing', 'skin', 'sleeve', 'torso', 'held']
    assert names({channel('a'): 7, channel('b'): 1}) == ['held', 'backing', 'torso', 'skin', 'sleeve']
    assert names({channel('a'): 7, channel('b'): 1, 'bone.grip.z': 9})[-1] == 'held'


def make_rig(tmp_path, key):
    spec = generate('average_female', 4, {'outfit': {'top': 'shirt', 'sleeves': 'long',
                    'tucked': True, 'outer': 'coat', 'outer_length': 'ankle'}})
    view = VIEW_BY_KEY[key]
    with extras.using(calculator):
        drawn = draw_views(spec, [view])
    fig, views = drawn
    path = tmp_path / 'body.svg'
    path.write_text(character_svg(spec, [view], drawn=drawn))
    raw = view_document(spec, fig, views[0], path, tmp_path)
    raw['frame']['height'] += 32
    raw['frame']['supersample'] = 2
    return fig, view, raw


def test_animated_rear_reach_keeps_clothing_and_prop_order(tmp_path):
    fig, view, raw = make_rig(tmp_path, 'back')
    k = Kit(fig)
    a = k.pose(rh=k.hand('right', .65, .15, -.3))
    b = k.pose(rh=k.hand('right', -.55, .15, -.3))
    clip = Clip('reach', 6, 90, False, [(0,a), (1,b)], view='back')
    solver = ViewSolver(fig, view, raw, PX_PER_CM)
    solved = solve_clip(clip, solver)
    assert solve_clip(clip, solver) == solved
    # Depth-only addition: legacy rig transforms and frame clock do not change.
    legacy = deepcopy(raw)
    for p in legacy['parts']:
        p.pop('depth_group', None)
        p.pop('depth_backing_group', None)
    old = solve_clip(clip, ViewSolver(fig, view, legacy, PX_PER_CM))
    assert old['frames'] == solved['frames']
    assert old['channels'] == {k:v for k,v in solved['channels'].items() if not k.startswith(CHANNEL_PREFIX)}
    raw['clips'] = {'reach': solved}
    doc = RigDocument(raw, source_path=tmp_path/'body.rig.json')
    def order(t):
        return [p['name'] for p in ordered_parts(visible_parts(doc.parts, doc.features), doc.sample('reach', t))]
    first, last = order(0.), order(1.)
    assert first.index('near_hand') < first.index('torso')
    assert last.index('near_hand') > last.index('torso')
    for seq in (first, last):
        assert seq.index('calculator') < seq.index('near_hand')
    track = solved['channels'][channel('near_grip')]['keys']
    for (t,v,ease),(next_t,_,_) in zip(track,track[1:]):
        assert ease == 'hold'
        assert doc.sample('reach', (t+next_t)/2)[channel('near_grip')] == v
    # Exercise the same recording/recomposition path used for runtime part publication.
    n = solved['frames']
    size = doc.render_frame('reach', 0, n).size
    fr = doc.frame
    scale = int(fr.get('render_scale', 1))
    book = build_rig_flipbook('depth_reach_test', [('reach', n, solved['duration_ms'])],
                              doc.render_frame, None, (fr['center_x']*scale, fr['ground_y']*scale), size)
    for index, seq in [(0,first),(n-1,last)]:
        tracks = [d.track for d in book.clips['reach'][1][index]]
        # Joining may coalesce paint tracks; retained tracks must still follow paint order.
        retained = [name for name in seq if name in tracks]
        assert len(retained) >= 2
        assert retained == [name for name in tracks if name in retained]
        assert book.recompose('reach', index).size == size


def test_crossing_legs_and_coat_shells_swap(tmp_path):
    fig, view, raw = make_rig(tmp_path, 'front')
    k = Kit(fig)
    a = k.pose(rf=k.foot('right', .21,.08,-.20), lf=k.foot('left', -.18,0,-.12))
    b = k.pose(rf=k.foot('right', -.18,0,-.12), lf=k.foot('left', .21,.08,-.20))
    clip = Clip('crossing', 6, 90, False, [(0,a),(1,b)], view='front')
    raw['clips'] = {'crossing': solve_clip(clip, ViewSolver(fig, view, raw, PX_PER_CM))}
    doc = RigDocument(raw, source_path=tmp_path/'body.rig.json')
    a,b = (doc.sample('crossing', t) for t in (0.,1.))
    for segment in ('leg_u','leg_l','leg_foot','leg_u:skirt_outer'):
        near, far = channel('near_'+segment), channel('far_'+segment)
        assert (a[near] - a[far]) * (b[near] - b[far]) < 0, segment
    for params in (a,b):
        order = ordered_parts(visible_parts(doc.parts,doc.features), params)
        names = [p['name'] for p in order]
        shells = [i for i,p in enumerate(order) if ':skirt_outer' in p.get('depth_group','')]
        legs = [i for i,p in enumerate(order) if '_leg_' in p.get('depth_group','') and ':' not in p.get('depth_group','')]
        assert shells and legs and min(shells) > max(legs)
