"""The prize and boss artwork share physical geometry and runtime parts."""
from PIL import Image
from ambition_sprite2d_renderer.targets.characters import math_show_car as car
from ambition_sprite2d_renderer.targets.characters import math_show_prizes
from ambition_sprite2d_renderer.targets.props import math_ballroom_props as props
from ambition_sprite2d_renderer.targets.props._town_kit import Canvas
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_prize_and_ordinary_prop():
    assert math_show_prizes.car_at_rest is car.car_at_rest
    assert car.TARGET_NAME not in math_show_prizes.TARGETS
    pics=[]
    for name,draw in [('prize',props.car),('plain',lambda c,k:car.car_at_rest(c,89.2,gift=False))]:
        c=Canvas(name,210,90,(0,0),2)
        draw(c,None)
        im=c.image(); box=visible_bbox(im)
        assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height
        pics.append(im)
    assert pics[0].tobytes()!=pics[1].tobytes()
    assert car.view_frame(car.Pose(),car.SIDE_YAW,gift=True).tobytes()!=car.view_frame(car.Pose(),car.SIDE_YAW,gift=False).tobytes()


def test_published_car(tmp_path):
    car.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'math_show_car_parts.ron')
    assert fb.realize=='parts'
    assert len(fb.clips)==len(car.ROWS)
    def check(im):
        b=visible_bbox(im)
        assert b and 0<b[0]<b[2]<im.width and 0<b[1]<b[3]<im.height
    for row,n,ms in car.ROWS:
        duration,frames=fb.clips[row]
        assert len(frames)==n
        assert abs(duration-ms/1000)<1e-6
        for i in range(n):
            check(fb.recompose(row,i))
            if row in car.TWEENS:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5));check(im)
    for suffix in ('','~mirrored'):
        idle=fb.clips['idle'+suffix][1][0]
        names={d.track for d in idle}
        # The cockpit moves with the chassis at rest, so the publication's rigid
        # merge draws them as one track.
        assert {'front_left_tire','rear_left_tire','front_right_tire','rear_right_tire','chassis','bow','ribbon'}<=names
        for row in ('death','death_idle'):
            names={d.track for d in fb.clips[row+suffix][1][-1]}
            assert {'chassis','damage','hood'}<=names
            assert 'bow' not in names
        assert any(d.track=='tire_smoke' for d in fb.clips['windup'+suffix][1][-1])
    for row in ('turnaround','boss_turnaround','boss_turnaround_damaged','boss_turnaround_critical'):
        n=len(car.TURN_YAWS)
        for i in range(n):
            assert fb.recompose(row,i).tobytes()==fb.recompose(row+'~mirrored',n-1-i).tobytes()
    for suffix in ('', '_damaged', '_critical'):
        for row in ('boss_idle','windup','attack_side','recover','brake','hit','donut'):
            for mirror in ('','~mirrored'):
                frames=fb.clips[row+suffix+mirror][1]
                assert any(d.track=='grille_expression' for d in frames[0])
                if suffix:
                    assert all(any(d.track=='damage' for d in f) for f in frames)
                if suffix=='_critical':
                    assert all(any(d.track=='hood' for d in f) for f in frames)
        for mirror in ('','~mirrored'):
            frames=fb.clips['donut'+suffix+mirror][1]
            assert any(any(d.track.startswith('tail_') for d in f) for f in frames)
            assert any(not any(d.track.startswith('lamp_') for d in f) for f in frames)


def test_expressions_rev_and_damage_are_separate_from_ordinary_car():
    assert car.pose('idle',0,12).face==0
    assert car.pose('walk',4,12).face==0
    assert car.pose('notice',0,8).face==0
    assert car.pose('notice',7,8).face==1
    assert car.pose('boss_idle',0,12).face==1
    q=car.pose('windup',17,18)
    assert q.roll==0 and q.rear_roll>1000 and q.rev==1 and q.squint>.9
    assert car.pose('recover',0,16).mouth>0 and car.pose('recover',0,16).squint<0
    assert car.pose('windup',17,18).mouth<0
    assert car.pose('donut',6,24).steer!=0
    for name,n,ms in car.BASE_ROWS:
        if name not in car.BOSS_ROWS: continue
        for suffix,amount in car.DAMAGE_LEVELS.items():
            assert (name+suffix,n,ms) in car.BASE_ROWS
            for i in (0,n//2,n-1):
                q=car.pose(name+suffix,i,n)
                assert q.damage==amount and q.flat==0 and q.face==1
                assert (q.hood>0)==(amount>.6)
    for yaw in (0,car.BOSS_YAW,-car.BOSS_YAW):
        a=car.view_frame(car.Pose(),yaw)
        b=car.view_frame(car.Pose(face=1,squint=1,mouth=-.9),yaw)
        assert a.tobytes()!=b.tobytes()
        assert car.view_frame(car.Pose(face=1,squint=-.7,mouth=.9),yaw).tobytes()!=b.tobytes()
