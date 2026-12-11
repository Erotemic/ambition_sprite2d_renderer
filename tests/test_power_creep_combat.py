"""Power Creep's authored combat sample clock and visual cues."""
from ambition_sprite2d_renderer.targets.characters.power_creep import (
    ARTS, STRIKES, RUSHES, combat_pose,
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
