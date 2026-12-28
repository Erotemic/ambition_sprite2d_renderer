"""Compact adult geometry and reusable fantasy appearance contracts."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.dwarf import generate_dwarf
from ambition_sprite2d_renderer.chargen.family import family_of
from ambition_sprite2d_renderer.chargen.facial_details import beard_braids, beard_form
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.motion import build_library, solve_clip
from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, generate, validate
from ambition_sprite2d_renderer.targets.characters.townsfolk import (
    SPECS, TARGETS, _resident_rig_options, load, publication_rows,
)


#: The first look of the five, in the family of the dwarves.
FIRST = SPECS.parent / "lineage_variants" / "fantasy_folk"


def test_dwarf_sampler_is_deterministic_and_editable():
    for seed in range(24):
        s = generate_dwarf(seed)
        assert generate_dwarf(seed) == s
        assert s.family == 'dwarf' and 118 <= s.body.height_cm <= 145
        assert not validate(s)
        assert CharacterSpec.from_json(s.to_json()) == s
        edited = generate_dwarf(seed, overrides={'hair': {'facial': 'none'}})
        assert edited.body == s.body and edited.outfit == s.outfit
        assert edited.hair.facial == 'none'


def test_dwarf_family_changes_anatomy_without_changing_human_seed():
    plain = generate('broad_male', 17, {'body': {'height_cm': 132}})
    dwarf = replace(plain, family='dwarf')
    a, b = build(plain), build(dwarf)
    assert a.H == b.H
    assert b.hh > a.hh
    assert abs(b.y_hip) < abs(a.y_hip)
    assert abs(b.joints['right_hip'][0]) > abs(a.joints['right_hip'][0])
    assert b.torso.section(b.y_chest).rzf > a.torso.section(a.y_chest).rzf
    assert family_of(dwarf).body.walk_stride != family_of(plain).body.walk_stride
    assert generate('broad_male', 17, {'body': {'height_cm': 132}}) == plain


def test_beard_braids_are_symmetric_attached_and_length_is_independent():
    s = generate_dwarf(6, 'broad_male', overrides={'hair': {'facial': 'braided_beard', 'beard_length': 0.}})
    f = build(s)
    long = build(replace(s, hair=replace(s.hair, beard_length=1.)))
    a, b = beard_braids(f, beard_form(f, 'braided_beard'))
    c, d = beard_braids(long, beard_form(long, 'braided_beard'))
    assert f.joints == long.joints
    assert c.loft.bottom > a.loft.bottom
    for x, y in zip(c.loft.keys, d.loft.keys):
        assert x.cl == pytest.approx(-y.cl)
        assert x.y == y.y and x.cz == y.cz and x.rx == y.rx
    assert a.loft.top == pytest.approx(f.fy(.90))
    assert b.loft.top == a.loft.top
    assert beard_form(f, 'braided_beard').coverage(0., f.fy(f.face['mouth_f'])) < 0


@pytest.mark.parametrize('target', ('dwarf_smith','dwarf_miner','dwarf_guard','dwarf_innkeeper','dwarf_wayfarer'))
def test_dwarf_resident_uses_shared_motion_and_registered_target(target, tmp_path):
    spec, game = load(FIRST/(target+'.chargen.yaml'))
    assert target in TARGETS
    assert spec.family == 'dwarf' and game['character_id'] == target
    assert game['rows'] == 'townsfolk'
    with _resident_rig_options(game):
        fig, drawn = draw_views(spec, [VIEWS[2]])
    lib = build_library(fig, game['grip'])
    assert set(publication_rows(game)) - {'turnaround','turn_away'} <= set(lib)
    dv = drawn[0]
    raw = view_document(spec, fig, dv, tmp_path/'probe.svg', tmp_path)
    solver = ViewSolver(fig, dv.view, raw, PX_PER_CM)
    for name in ('idle','walk','talk','fight_idle','attack_side',*game['extra_rows']):
        clip = solve_clip(lib[name], solver)
        for channel in clip['channels'].values():
            values = [key[1] for key in channel['keys']] if 'keys' in channel else [channel['const']]
            assert all(math.isfinite(v) for v in values)


def test_fan_and_braided_beard_width_changes_hanging_mass_only():
    s = generate_dwarf(17, 'broad_male', overrides={'hair': {'facial': 'fan_beard', 'beard_length': .8, 'beard_width': .8}})
    wide = replace(s, hair=replace(s.hair, beard_width=1.3))
    a, b = build(s), build(wide)
    assert a.head.keys == b.head.keys and a.joints == b.joints
    short, broad = beard_form(a, 'fan_beard'), beard_form(b, 'fan_beard')
    assert short.loft.bottom == broad.loft.bottom
    y = a.fy(1.4)
    assert broad.loft.section(y).rx > short.loft.section(y).rx
    assert broad.coverage(0., b.fy(b.face['mouth_f'])) < 0.
    assert beard_braids(b, beard_form(b, 'braided_beard'))[0].loft.section(b.fy(1.4)).rx > beard_braids(a, beard_form(a, 'braided_beard'))[0].loft.section(a.fy(1.4)).rx
    assert not validate(wide)
    assert CharacterSpec.from_json(wide.to_json()) == wide


def test_fantasy_gear_is_attached_to_the_existing_tracks():
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.draw import zmap_for
    from ambition_sprite2d_renderer.chargen.svgout import Canvas
    from ambition_sprite2d_renderer.targets.characters._fantasy_gear import engraved_cuirass, miner_lamp

    guard, _ = load(FIRST/'dwarf_guard.chargen.yaml')
    miner, _ = load(FIRST/'dwarf_miner.chargen.yaml')
    g, m = build(guard), build(miner)
    for view in VIEWS:
        p = engraved_cuirass(make_ctx(g,view,Canvas(2.5,(160,580))), zmap_for(view,True))
        assert {x.bone for x in p} == {'torso','near_arm_u','far_arm_u'}
        assert all(x.els for x in p)
        lamp = miner_lamp(make_ctx(m,view,Canvas(2.5,(160,580))), {})
        if view.c >= -1e-8:
            assert len(lamp)==1 and lamp[0].bone=='head' and lamp[0].els
        else:
            assert not lamp
