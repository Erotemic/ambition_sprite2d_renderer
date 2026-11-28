"""The ordinary floor lamp is published as a chiral prop pair."""
from PIL import ImageChops, ImageOps
import pytest

from ambition_sprite2d_renderer.targets.characters import barrow_floor_lamp as f
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def test_floor_lamp_prop_registration():
    for name in ('household_floor_lamp', 'household_floor_lamp_left'):
        assert name in TARGETS
        meta = TARGETS[name]['actor_metadata']
        assert meta['body']['body_kind'] == 'Scenery'
        assert meta['body']['locomotion_hint'] == 'Static'


def test_floor_lamp_views_are_authored_not_bitmap_mirrors():
    right = f.prop_frame(f.SIDE_YAW)
    left = f.prop_frame(180 - f.SIDE_YAW)
    # Chiral details (pull-chain / cord exit) should survive the turn, so the
    # opposite view is not just a PNG reflection of the first.
    diff = ImageChops.difference(left, ImageOps.mirror(right))
    assert diff.convert("RGB").getbbox() is not None


@pytest.mark.parametrize("yaw", (18, 162))
def test_floor_lamp_attachments_and_frame(yaw, monkeypatch):
    image = f.prop_frame(yaw)
    l,t,r,b = image.getchannel('A').getbbox()
    assert l > 2 and t > 2 and r < image.width-2 and b < image.height-2
    monkeypatch.setattr(f.PartScene, 'finish', lambda self, **kw: self.ops)
    ops = f.prop_frame(yaw)
    tracks = {name: tuple(v/f.PartScene.s for v in at) for name,_,_,at,_,_ in ops}
    assert set(tracks) == {'cord','plug','base','stem','chain','shade'}
    P = f.projection(yaw)
    for name,socket in [('cord',f.BASE_SOCKET),('chain',f.CHAIN_SOCKET),('shade',f.SHADE_SOCKET)]:
        offset = tuple(a-b for a,b in zip(tracks[name],tracks['base']))
        assert offset == pytest.approx(P(*socket),abs=2/f.PartScene.s)
    assert abs(tracks['plug'][1] - tracks['base'][1]) < 6
