"""Power Creep's authored combat sample clock and visual cues."""
from ambition_sprite2d_renderer.targets.characters.power_creep import (
    ARTS, STRIKES, RUSHES, combat_pose, storm_path,
)


def test_combat_sample_clock():
    for art in ARTS:
        level = art.f.level
        rows = {name: (count, ms) for name, count, ms in art.rows}
        assert 'windup' not in rows
        clocks = [('attack_side', STRIKES[level])]
        if level > 1:
            clocks.append(('attack_dash', RUSHES[level]))
        else:
            assert 'attack_dash' not in rows
        for anim, (step, spans) in clocks:
            assert rows[anim] == (24, round(step * 1000))
            for i in range(24):
                pose = combat_pose(level, anim, i)
                expected = next((j + 1 for j, (a, b) in enumerate(spans)
                                 if a <= i < b), 0)
                assert pose.impact == expected
            assert combat_pose(level, anim, 23).impact == 0


def test_heavy_attacks_plant_before_impact():
    for level in (4, 5):
        first = STRIKES[level][1][0][0]
        before = combat_pose(level, 'attack_side', first - 1)
        strike = combat_pose(level, 'attack_side', first)
        assert before.rear > 0 and before.lift > 0
        assert strike.rear == 0 and strike.lift == 0
        assert strike.impact == 1


def test_ranged_tell_never_disappears_on_global_clock():
    for i in range(12):
        p = combat_pose(5, 'brain_windup', i)
        assert p.charged and p.gape > .5
    assert combat_pose(5, 'shoot', 0).charged
    assert not combat_pose(5, 'shoot', 7).charged


def test_upper_tier_rush_has_distinct_launch_and_recovery():
    for level in (4, 5):
        a, b = RUSHES[level][1][0]
        crouch = combat_pose(level, 'attack_dash', a - 1)
        air = combat_pose(level, 'attack_dash', a + 2)
        land = combat_pose(level, 'attack_dash', b)
        ready = combat_pose(level, 'attack_dash', 23)
        assert crouch.crouch >= .3 and crouch.lean < 0
        assert air.lean > .5 and air.hind_tuck > .3 and air.lift > .2
        assert air.impact and air.wing_beat < 0
        assert land.impact == land.hind_tuck == land.lift == 0
        assert land.crouch > .2 and land.brace > .3
        assert ready == combat_pose(level, 'idle', 0)


def test_final_escalation_has_a_second_distinct_tell():
    first = combat_pose(5, 'attack_side', 10)
    warning = combat_pose(5, 'attack_side', 14)
    discharge = combat_pose(5, 'attack_side', 15)
    assert first.impact == 1 and first.lift == 0
    assert warning.impact == 0 and warning.charged and warning.gape > .9
    assert warning.head_up > 0 and warning.wings > .8
    assert discharge.impact == 2 and discharge.lift == 0 and discharge.brace > .4


def test_breath_charge_and_recoil():
    for i in range(12):
        p = combat_pose(5, 'brain_windup', i)
        assert p.mouth_energy >= .68 and p.lean < 0 and p.gape > .7
    release = combat_pose(5, 'shoot', 0)
    assert release.lean > .5 and release.mouth_energy == 1.
    assert combat_pose(5, 'shoot', 7) == combat_pose(5, 'idle', 0)


def test_lightning_refinement_preserves_anatomical_anchors():
    anchors = [(0., 0.), (36., 7.), (36., 7.), (71., -10.)]
    first = storm_path(anchors, phase=0.25)
    assert first == storm_path(anchors, phase=0.25)
    assert first != storm_path(anchors, phase=1.25)
    assert first[0] == anchors[0] and first[-1] == anchors[-1]
    assert anchors[1] in first
    assert len(first) > len(anchors)
    assert storm_path([]) == []
    assert storm_path([(1., 2.), (1., 2.)]) == [(1., 2.)]
