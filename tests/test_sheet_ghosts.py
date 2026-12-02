"""Check sheet attachments, equine anatomy reuse, and saddle alignment."""
import math
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.targets.characters import horse, sheet_ghost as ghost, sheet_ghost_horse as mount
from ambition_sprite2d_renderer.targets.characters._equine_family import SADDLE


def test_saddle_sockets_and_rider_anchor():
    for target in (horse, mount):
        point = target.ACTOR_METADATA['sockets']['saddle']['point']
        assert (point['x'], point['y']) == SADDLE
        assert target.BODY_BOX == horse.BODY_BOX
    assert ghost.SEAT == (112., 164.)
    # The ride pose hangs down the flank, rather than stopping at the seat.
    normal = ghost.render_frame('idle', 0, 12)
    ride = ghost.render_frame('ride_idle', 0, 12)
    assert ride.getbbox()[3] > normal.getbbox()[3] + 15
    assert normal.getbbox()[3] < ghost.SEAT[1] + 5


@pytest.mark.parametrize('row,count', [('idle',12), ('walk',12), ('run',16), ('swim',16), ('rear',12), ('kick',12)])
def test_cloth_horse_reuses_equine_joint_positions(row, count):
    def points(target, i):
        with recorded_paint(paint=False) as record:
            frame = target.render_frame(row,i,count)
        return {d.name:d.world for d in record.ops_for(frame)}
    for i in range(count):
        ordinary, cloth = points(horse,i), points(mount,i)
        for side in ('near','far'):
            for end in ('fore','hind'):
                name=f'{side}_{end}'
                for piece in ('upper','middle','cannon'):
                    key=f'{name}_{piece}'
                    assert cloth[key] == pytest.approx(ordinary[key])
                assert cloth[name+'_hem'] == pytest.approx(ordinary[name+'_hoof'])


@pytest.mark.parametrize('target', [ghost,mount])
def test_published_parts(tmp_path,target):
    target.render(tmp_path)
    f=PartFlipbook.from_published(tmp_path/f'{target.TARGET_NAME}_parts.ron')
    assert f.realize == 'parts' and not f.baked_clips
    assert set(f.tweens) == set(target.TWEENS)
    assert len(f.pages) == 1
    for row,(_,frames) in f.clips.items():
        for i in range(len(frames)):
            im=f.recompose(row,i); x0,y0,x1,y1=im.getbbox()
            assert 0<x0<x1<im.width and 0<y0<y1<im.height, (row,i,im.getbbox())
    if target is ghost:
        assert f.feet == ghost.SEAT
        # The face and corners remain in the cloth frame at in-between times.
        for row in ('idle','ride_idle','walk'):
            frames=f.clips[row][1]
            base={d.track:d for d in frames[0]}
            expected={name:rotate_point(sub(base[name].at,base['body'].at),-math.degrees(base['body'].rotation))
                      for name in ('face','near_corner','far_corner')}
            for i,a in enumerate(frames):
                b=frames[(i+1)%len(frames)]
                for t in (.25,.5,.75):
                    draw={d.track:d for d in blend_draws(a,b,t,f.track_parents)}
                    for name,reference in expected.items():
                        local=rotate_point(sub(draw[name].at,draw['body'].at),-math.degrees(draw['body'].rotation))
                        assert math.dist(local,reference)<.7
    else:
        assert f.track_parents['near_fore_hem']=='near_fore_cannon'
        assert f.track_parents['head']=='neck'
