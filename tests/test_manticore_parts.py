"""Check the manticore's braced ranged attack, yaw views and local parts."""
import math
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import manticore as m
from ambition_sprite2d_renderer.targets.characters._imp_parts import reflect


def test_brace_and_release():
    idle = m._pose('idle',0,12)
    aim = m._pose('aim',11,12)
    shot_row = next(row for row in m.ROWS if row[0] == 'shoot')
    frame_count = shot_row[1]
    shot = m.ACTOR_METADATA['animation_bindings']['action.ranged.primary']
    release_frame = round(shot['events'][0]['t'] * frame_count)
    release = m._pose('shoot', release_frame, frame_count)
    end = m._pose('shoot', frame_count - 1, frame_count)
    assert aim == release
    assert end == idle
    a,b=m.tail_joints(idle),m.tail_joints(aim)
    assert b[-1][0] > a[-1][0] + 80
    assert b[-1][1] < -90
    for points in (a,b,m.tail_joints(m._pose('shoot',2,9))):
        assert [math.dist(x,y) for x,y in zip(points,points[1:])] == pytest.approx(m.TAIL_LENGTHS)
    for pose in (aim,release,m._pose('shoot',2,9)):
        for name,limb in m.side_landmarks(pose).items():
            assert limb[3][1] == m.GROUND-9-(13 if name.startswith('far') else 0)
    x0,y0,x1,y1=m.BODY_BOX
    muzzle=(m.ORIGIN[0]+b[-1][0]+32,m.ORIGIN[1]+b[-1][1])
    assert (muzzle[0]-(x0+x1-1)/2)/(y1-y0) == pytest.approx(.56,abs=.02)
    assert (muzzle[1]-(y0+y1-1)/2)/(y1-y0) == pytest.approx(-.52,abs=.02)


def test_yaw_views():
    f=[m._render_frame('turnaround',i,5) for i in range(5)]
    assert len({im.tobytes() for im in f})==5
    assert f[0].tobytes()==reflect(f[4],m.BODY_BOX).tobytes()
    assert f[1].tobytes()==reflect(f[3],m.BODY_BOX).tobytes()
    assert f[2].tobytes()==m._view_frame('front').tobytes()
    assert f[3].tobytes()==m._view_frame('quarter').tobytes()


def test_turnaround_keeps_physical_tracks():
    x0, _, x1, y1 = m.BODY_BOX
    book = build_rig_flipbook(
        m.TARGET_NAME, [('turnaround', 5, 90)], m._render_frame, None,
        ((x0 + x1 - 1) / 2, y1 - 1), m.FRAME_SIZE, paint=False,
        track_parents=m.TRACK_PARENTS,
    )
    _, frames = book.clips['turnaround']
    tracks = [{draw.track: draw.at for draw in frame} for frame in frames]
    for joints in tracks:
        for side in ('near', 'far'):
            for limb in ('fore', 'hind'):
                prefix = f'{side}_{limb}'
                parent = 'torso'
                for joint in ('upper', 'lower', 'wrist', 'paw'):
                    track = f'{prefix}_{joint}'
                    assert track in joints
                    assert book.track_parents[track] == parent
                    parent = track
    front = tracks[2]
    for limb in ('fore', 'hind'):
        assert front[f'near_{limb}_paw'][0] < front[f'far_{limb}_paw'][0]
    for left, right in ((tracks[0], tracks[4]), (tracks[1], tracks[3])):
        mirror_sum = left['torso'][0] + right['torso'][0]
        for joint in ('fore_paw', 'hind_paw', 'wing'):
            for left_side, right_side in (('near', 'far'), ('far', 'near')):
                x, y = right[f'{right_side}_{joint}']
                assert left[f'{left_side}_{joint}'] == pytest.approx((mirror_sum - x, y))


def test_reusable_tail_and_depth():
    rows=[r for r in m.ROWS if r[0] in ('aim','shoot','turnaround')]
    x0,_,x1,y1=m.BODY_BOX
    book=build_rig_flipbook(m.TARGET_NAME,rows,m._render_frame,None,
                           ((x0+x1-1)/2,y1-1),m.FRAME_SIZE,(),paint=False,
                           track_parents=m.TRACK_PARENTS)
    assert not book.baked_clips
    assert book.track_parents['tail_09']=='tail_08'
    assert book.track_parents['stinger']=='tail_09'
    def index(frame,name):
        return next(i for i,d in enumerate(frame) if name in (d.track or '').split('+'))
    _,aim=book.clips['aim']
    for f in aim:
        assert index(f,'far_wing')<index(f,'torso')<index(f,'near_wing')
        assert index(f,'near_wing')<index(f,'stinger')<index(f,'head')
        assert index(f,'tail_00')<index(f,'torso')
    parts=[d for f in aim for d in f if d.track=='tail_07']
    assert len({d.part for d in parts})==1
    assert len({d.rotation for d in parts})>3
    book.pack()
    assert book.packed_texels()<book.frame_count()*m.FRAME_SIZE[0]*m.FRAME_SIZE[1]


def test_all_frames_fit():
    for name,count,_ in m.ROWS:
        for i in range(count):
            f=m._render_frame(name,i,count)
            x,y,r,b=f.getchannel('A').getbbox()
            assert min(x,y,f.width-r,f.height-b)>2,(name,i,(x,y,r,b))
