"""Chest yaw must rotate material coordinates, not slide arm roots."""
import math
from pathlib import Path

import pytest
from PIL import ImageChops

from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_direction as D, _goblin_look as L
from ambition_sprite2d_renderer.targets.characters.goblin_side import SideGoblinGenerator, _rot
from ambition_sprite2d_renderer.authoring.rig import add

CONFIG = Path(__file__).resolve().parents[1] / 'ambition_sprite2d_renderer/configs'


@pytest.mark.parametrize('name', sorted(L.LOOKS))
def test_projected_sockets_stay_in_chest(name):
    look = L.LOOKS[name]
    for i in range(121):
        yaw = -.5 + 1.5 * i / 120
        chest = D.chest_geometry(look, yaw)
        for side in ('near', 'far'):
            point = D._CHEST_SOCKETS[side]
            x, y = D.project_chest_point(point, yaw, chest['w'], chest['h'])
            if look['torso'] == 'barrel':
                y -= .5
            assert chest[side] == pytest.approx((x, y))
            assert D.shoulder_clearance(chest, side) > .4
        # Material on the chest actually moves with yaw. Surface polygons
        # clipped to the visible hemisphere never wrap across the back.
        panel = D._surface_polygon(chest, [(35,-7),(85,-7),(85,-2),(35,-2)])
        for x, y in panel:
            lo, hi = D._surface_span(chest, y / chest['h'])
            assert lo - 1e-6 <= x <= hi + 1e-6


def test_continuous_yaw_and_visible_turning():
    p = L.Painter('classic')
    values = [-.25, -.17, -.08, 0., .08, .17, .25]
    assert [D.chest_yaw(0., v) for v in values] == values
    # Distinct intermediate paintings, not a frozen side-view body.
    images = [p.torso(4., yaw=v)[0] for v in values]
    assert len({im.tobytes() for im in images}) == len(values)
    g = D.chest_geometry(p.L, 0.)
    g2 = D.chest_geometry(p.L, .001)
    assert 0 < math.dist(g['near'], g2['near']) < .03
    assert D._surface_point(D.chest_geometry(p.L, .25), 0., -4.)[0] < D._surface_point(g, 0., -4.)[0]


@pytest.mark.parametrize('clip', ['walk','run','dash'])
def test_gait_yaw_and_fk_attachment(clip):
    gen = SideGoblinGenerator()
    spec = gen.sample_spec(CharacterJob.load(CONFIG/'goblin.yaml'))
    yaws = []
    for i in range(65):
        p = gen.pose_at(clip, i/64)
        lay = gen._layout(spec, p, 1.)
        chest = D.chest_geometry(L.LOOKS[spec.look], lay['yaw'])
        yaws.append(lay['yaw'])
        for side in ('near', 'far'):
            shoulder, elbow, hand = lay[side+'_arm']
            expect = add(lay['body'], _rot(tuple(v*lay['Sk'] for v in chest[side]),lay['torso_angle']))
            assert shoulder == pytest.approx(expect)
            assert math.dist(shoulder, elbow) == pytest.approx(spec.arm_upper*lay['Sk'])
            assert math.dist(elbow, hand) == pytest.approx(spec.arm_lower*lay['Sk'])
    assert max(yaws)-min(yaws) >= .4
    assert yaws[0] == pytest.approx(yaws[-1])
    assert max(abs(b-a) for a,b in zip(yaws,yaws[1:])) < .04


def test_shoulder_join_only_softens_proximal_ink():
    p = L.Painter('classic')
    args=(4., 12., 2.3, 1.7, p.pal['skin'], p.pal['skin_sh'])
    (ink,pivot),(fill,_) = p.segment(*args, kind='upper_arm')
    (joined,other_pivot),(other_fill,_) = p.segment(*args, kind='upper_arm', root_join_radius=3.5)
    assert pivot == other_pivot
    assert fill.tobytes() == other_fill.tobytes()
    assert joined.getchannel('A').tobytes() != ink.getchannel('A').tobytes()
    difference = ImageChops.difference(ink.getchannel('A'), joined.getchannel('A'))
    x0,y0,x1,y1 = difference.getbbox()
    assert x1 <= pivot[0] + 4
    assert x0 >= pivot[0] - 3.5*4 - 1
    assert y0 >= pivot[1] - 3.5*4 - 1
    assert y1 <= pivot[1] + 3.5*4 + 1
