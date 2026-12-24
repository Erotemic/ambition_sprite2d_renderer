"""A goblin that is on the floor is not in the floor."""
import math
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_look as LOOK
from ambition_sprite2d_renderer.targets.characters.goblin_side import (
    GoblinEnemyGenerator, SideGoblinGenerator, _rot,
)

CONFIG = Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'
CASES = [
    ('goblin.yaml', SideGoblinGenerator()),
    ('goblin_intro_raider.yaml', GoblinEnemyGenerator()),
    ('goblin_forest_spear.yaml', GoblinEnemyGenerator(False, True)),
    ('review/goblin_brute_hammer.yaml', GoblinEnemyGenerator(True)),
    ('review/goblin_bruiser_club.yaml', GoblinEnemyGenerator(True, variant='bruiser')),
]


@pytest.mark.parametrize('cfg,gen', CASES)
def test_no_part_goes_into_the_floor(cfg, gen):
    job = CharacterJob.load(CONFIG/cfg)
    spec = gen.sample_spec(job)
    weapon = LOOK.weapon_extent(LOOK.LOOKS[spec.look], spec.held_item.lower())
    limb = LOOK.LOOKS[spec.look]['limb']
    checked = 0
    for row in job.animations or gen.animations():
        # This row drops through a platform.
        if row == 'platform_drop':
            continue
        n = gen.animations()[row]['frames']
        for i in range(n):
            p = gen.pose_for_animation(row, i, n)
            if not gen._on_floor(p):
                continue
            lay = gen._layout(spec, p, 1.)
            k, ground = lay['Sk'], lay['ground']
            low = [lay[side+'_leg'][1][1]+1.9*limb*k for side in ('near', 'far') if lay[side+'_leg'][3]]
            if p.wpn > .5:
                low += [lay['grip_at'][1]+_rot((x*k, y*k), lay['wa'])[1] for x, y in weapon]
            torso, head = LOOK.body_outline(spec.look)
            low += [lay['body'][1]+_rot((x*k, y*k), lay['torso_angle'])[1] for x, y in torso]
            low += [lay['head'][1]+_rot((x*k, y*k), p.head+p.spin)[1] for x, y in head]
            assert max(low) <= ground+1.2*k, (row, i)
            checked += 1
    assert checked > 50


def test_two_hand_grip_leads_with_the_far_hand():
    """Both fists are on the maul, and the near arm holds the end of the haft."""
    gen = GoblinEnemyGenerator(True)
    spec = gen.sample_spec(CharacterJob.load(CONFIG/'review/goblin_brute_hammer.yaml'))
    for i in range(8):
        lay = gen._layout(spec, gen.pose_for_animation('walk', i, 8), 1.)
        near, far, grip = lay['near_arm'][2], lay['far_arm'][2], lay['grip_at']
        # The fists are side by side, not one on the other.
        assert math.dist(near, far) == pytest.approx(gen.LEAD_HAND_SPACING*lay['Sk'])
        assert near[0] < far[0] < grip[0]
        assert math.dist(near, grip) < -LOOK.HAFT_BUTT['maul']*lay['Sk']
