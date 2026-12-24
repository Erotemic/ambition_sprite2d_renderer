"""Check movement contact and the existing goblin part rig."""
import math
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.authoring.rig import add, vec
from ambition_sprite2d_renderer.targets.characters import _goblin_moves as M
from ambition_sprite2d_renderer.targets.characters.goblin_side import (
    GoblinEnemyGenerator, SideGoblinGenerator, _rot,
)
from ambition_sprite2d_renderer.targets.characters import _goblin_look as LOOK

CONFIG = Path(__file__).resolve().parents[1] / 'ambition_sprite2d_renderer/configs'
MOVEMENT = ('walk', 'run', 'dash', 'dash_startup', 'run_stop', 'walk_stop',
            'jump_squat', 'jump', 'double_jump', 'fall', 'land', 'land_hard')
CASES = [('goblin.yaml', False, False, False),
         ('goblin_raider.yaml', False, False, False),
         ('goblin_squat.yaml', False, False, False),
         ('goblin_intro_raider.yaml', True, False, False),
         ('goblin_forest_spear.yaml', True, False, True),
         ('review/goblin_brute_hammer.yaml', True, True, False)]


def assert_same_pose(left, right):
    """A key pose passes through interpolation, so compare with a tolerance."""
    left, right = vars(left), vars(right)
    assert left.keys() == right.keys()
    for name, value in left.items():
        if isinstance(value, tuple):
            assert value[0] == right[name][0]
            assert value[1:] == pytest.approx(right[name][1:]), name
        else:
            assert value == pytest.approx(right[name]), name


def test_stride_has_rearward_support_and_forward_swing():
    for duty in (.41, .44, .64):
        def foot(t):
            return M.stride_foot(t, 0., 12., 8., duty, 24.)
        assert foot(.1)[0][1] > foot(duty-.01)[0][1]
        assert foot(duty-.01)[0][2] == 0.
        assert foot(duty+.001)[0][2] > 0.
        assert foot(duty+.01)[0][1] < foot(.99)[0][1]
        assert foot(0.)[0] == foot(1.)[0]
        assert foot(duty-.000001)[1] == pytest.approx(foot(duty)[1], abs=.001)
        assert foot(.999999)[1] == pytest.approx(foot(0.)[1], abs=.001)


@pytest.mark.parametrize('cfg,enemy,heavy,spear', CASES)
def test_movement_preserves_reach_and_grip(cfg, enemy, heavy, spear):
    gen = GoblinEnemyGenerator(heavy,spear) if enemy else SideGoblinGenerator()
    spec = gen.sample_spec(CharacterJob.load(CONFIG/cfg))
    for clip in MOVEMENT:
        for i in range(65):
            p = gen.pose_at(clip,i/64)
            lay = gen._layout(spec,p,1.)
            k = lay['Sk']
            for side in ('near','far'):
                hip,knee,ankle,_ = lay[side+'_leg']
                assert math.dist(hip,knee)/k == pytest.approx(spec.leg_upper,abs=.002)
                assert math.dist(knee,ankle)/k == pytest.approx(spec.leg_lower,abs=.002), (clip,i,side)
                heel = lay[side+'_heel']
                leg = p.nleg if side=='near' else p.fleg
                kneels = knee[1] > lay['ground']-1.95*LOOK.LOOKS[spec.look]['limb']*k
                if leg[0]=='g' and not kneels:
                    origin=gen._figure(spec,1.)[1]
                    flat,_=gen._ankle_for(spec,hip,leg,k,*origin)
                    toe=(16.8*(1+.3*(LOOK.LOOKS[spec.look]['limb']-1))*k,3.6*k)
                    assert add(ankle,_rot(toe,heel)) == pytest.approx(add(flat,toe))
            if heavy:
                assert p.grip == 1.
                assert lay['far_arm'][2] == pytest.approx(add(lay['near_arm'][2],vec(11.*k,lay['wa'])))
    assert gen.pose_at('jump_squat',1.).by > gen.pose_at('jump_squat',0.).by
    assert gen.pose_at('jump',0.).nleg[0] == 'a'
    assert gen.pose_at('land',0.).nleg[0] == 'g'
    assert gen.pose_at('land_hard',.4).by > gen.pose_at('land_hard',1.).by
    assert_same_pose(gen.pose_at('dash_startup',1.), gen.pose_at('dash',0.))
    assert_same_pose(gen.pose_at('run_stop',0.), gen.pose_at('run',0.))


@pytest.mark.parametrize('cfg,enemy,heavy,spear', CASES)
def test_gait_travel_holds_the_sole_on_the_ground(cfg, enemy, heavy, spear):
    """The game moves the clip by ``gait_cycles``. The support toe must then
    stay at one place on the ground."""
    gen = GoblinEnemyGenerator(heavy,spear) if enemy else SideGoblinGenerator()
    spec = gen.sample_spec(CharacterJob.load(CONFIG/cfg))
    canvas = LOOK.LOOKS[spec.look]['canvas']
    travel = gen.gait_cycles(spec, (128*canvas,128*canvas))
    for row in ('walk','run'):
        duty = M.GAITS[heavy,row][0]
        for side, phase in (('near',0.),('far',.5)):
            places = []
            for i in range(33):
                t = duty*.999*i/32-phase
                lay = gen._layout(spec,gen.pose_at(row,t),1.)
                toe = _rot((16.8*(1+.3*(LOOK.LOOKS[spec.look]['limb']-1))*lay['Sk'],3.6*lay['Sk']),lay[side+'_heel'])
                x, y = add(lay[side+'_leg'][2],toe)
                places.append((x+travel[row]*t, y))
            assert all(place == pytest.approx(places[0],abs=.01) for place in places), (row,side)


def test_walk_carries_the_arms_against_the_legs():
    """At each contact the arm of the forward leg is behind the other arm.
    The body is lowest after the contact and highest before the next one."""
    for heavy in (False, True):
        near, far = M.gait(0.,'walk',heavy=heavy), M.gait(.5,'walk',heavy=heavy)
        assert near['nleg'][1] > near['fleg'][1] and far['nleg'][1] < far['fleg'][1]
        assert near['nu'] > far['nu']
        assert near['hips'] > 0. > near['twist']
        height = [M.gait(i/32,'walk',heavy=heavy)['by'] for i in range(16)]
        assert height.index(max(height)) == 4
        assert height.index(min(height)) == 12


def test_selected_movement_rows_pack_as_parts():
    gen=SideGoblinGenerator()
    job=CharacterJob.load(CONFIG/'goblin.yaml');spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    rows=[(a,gen.animations()[a]['frames'],gen.animations()[a]['duration_ms'])
          for a in ('dash_startup','dash','jump_squat','jump','land')]
    def render(a,i,n):
        return gen.render_animation_frame(spec,a,i,n,size,supersample=3)
    book=build_rig_flipbook(gen.name,rows,render,None,gen._figure(spec,1.)[1],size,(),paint=False)
    book.pack()
    assert not book.baked_clips
    assert book.frame_count()==sum(n for _,n,_ in rows)
