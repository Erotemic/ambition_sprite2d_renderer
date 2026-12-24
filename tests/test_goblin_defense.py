"""Defense rows do not deal damage; counterattack volumes use contact windows."""
from dataclasses import replace
from pathlib import Path
import math

import pytest
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.authoring.rig import add, vec
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_defense as D
from ambition_sprite2d_renderer.targets.characters._goblin_motion import COUNTER_ATTACKS
from ambition_sprite2d_renderer.targets.characters.goblin_side import GoblinEnemyGenerator, SideGoblinGenerator

CONFIG = Path(__file__).resolve().parents[1] / 'ambition_sprite2d_renderer/configs'
CASES = [('goblin', False, False, False), ('goblin_raider', False, False, False),
         ('goblin_squat', False, False, False), ('goblin_intro_raider', True, False, False),
         ('goblin_forest_spear', True, False, True), ('review/goblin_brute_hammer', True, True, False)]


@pytest.mark.parametrize('name,enemy,heavy,spear', CASES)
def test_defense_contact_contract(name, enemy, heavy, spear):
    gen = GoblinEnemyGenerator(heavy, spear) if enemy else SideGoblinGenerator()
    job = CharacterJob.load(CONFIG / (name + '.yaml'))
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    assert set(D.CANDIDATES) <= set(job.animations) <= set(gen.animations())
    hits = gen.attack_hitboxes(size)
    assert not hits.keys() & D.PASSIVE
    for name, (n, ms, first, end) in COUNTER_ATTACKS.items():
        assert hits[name]['active_frames'] == list(range(first, end))
        for i in range(n):
            p = gen.pose_for_animation(name, i, n)
            assert gen._strike_frame_active(name, i, replace(p, fx={})) == (first <= i < end)
    for name in (*D.EXISTING, *D.CANDIDATES):
        for i in range(33):
            p = gen.pose_at(name, i / 32)
            assert (p.x, p.y, p.spin) == (0., 0., 0.)
            assert all(p.fx.get(effect, 0.) == 0. for effect in ('hit', 'spark', 'flash'))
            if name in D.PASSIVE:
                assert not gen._strike_frame_active(name, 0, replace(p, fx={'spark': 1.}))
            lay = gen._layout(spec, p, 1.)
            k = lay['Sk']
            for side in ('near', 'far'):
                h, e, w = lay[side + '_arm']
                hp, kn, ak, _ = lay[side + '_leg']
                for a, b, length in ((h, e, spec.arm_upper), (e, w, spec.arm_lower),
                                     (hp, kn, spec.leg_upper), (kn, ak, spec.leg_lower)):
                    assert math.dist(a, b) / k == pytest.approx(length, abs=.002)
            if name != 'air_dodge':
                assert p.nleg[0] == p.fleg[0] == 'g'
                assert min(p.nleg[2], p.fleg[2]) == 0.
                assert max(y for _, y in gen._strike_points(spec, 'riposte', p, 1.)) <= lay['ground'] + 1.
            else:
                assert p.nleg[0] == p.fleg[0] == 'a'
            if heavy:
                assert p.grip == 1.
                assert lay['far_arm'][2] == pytest.approx(add(lay['near_arm'][2], vec(7.5*k, lay['wa'])))


def test_defense_part_recording():
    gen = GoblinEnemyGenerator(True)
    job = CharacterJob.load(CONFIG / 'review/goblin_brute_hammer.yaml')
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    names = ('weapon_parry', 'riposte', 'backstep')
    rows = [(name, gen.animations()[name]['frames'], gen.animations()[name]['duration_ms']) for name in names]
    def render(name, i, n):
        return gen.render_animation_frame(spec, name, i, n, size, supersample=2)
    book = build_rig_flipbook(gen.name, rows, render, None, gen._figure(spec, 1.)[1], size, (), paint=True)
    book.pack()
    assert not book.baked_clips
    assert book.frame_count() == sum(n for _, n, _ in rows)
