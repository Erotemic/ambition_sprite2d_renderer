"""The shared local parts, attachment landmarks, and runtime turn rows agree."""
from pathlib import Path
from math import dist, radians
import pytest
from PIL import Image, ImageChops
from ambition_sprite2d_renderer.authoring import rigdoc, shape_rig
from ambition_sprite2d_renderer.authoring.facing_rows import FacingRows
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.core.measure import measure_body_metrics
from ambition_sprite2d_renderer.registry import CharacterJob
from ambition_sprite2d_renderer.targets.characters import _goblin_direction as direction, _goblin_look as look, _goblin_moves as moves
from ambition_sprite2d_renderer.targets.characters.goblin_side import GoblinEnemyGenerator, GoblinPose, SideGoblinGenerator, _rot
from ambition_sprite2d_renderer.authoring.rig import add, vec

CONFIG=Path(__file__).resolve().parents[1]/'ambition_sprite2d_renderer/configs'


@pytest.mark.parametrize('name',sorted(look.LOOKS))
def test_directional_bank_and_eye_variants(name):
    p=look.Painter(name)
    S=2.
    # All 12 costumes have actual view-specific geometry and local rasters.
    t=[p.torso(S,yaw=y) for y in (-.5,0.,.5,1.)]
    assert len({im.getchannel('A').tobytes() for im,_ in t})==4
    heads=[p.head(S,False,0.,False,0.),*[direction.head(p,S,y,False,0.,False,0.) for y in (.5,1.)]]
    assert len({im.getchannel('A').tobytes() for im,_ in heads})==3
    variant=look.Painter(name,eye_inset=.95,eye_socket_darkness=.95)
    for yaw in (.5,1.):
        h=direction.head(p,S,yaw,False,0.,False,0.)
        assert direction.head(p,S,yaw,False,0.,False,0.)[0] is h[0]
        assert direction.head(variant,S,yaw,False,0.,False,0.)[0].tobytes()!=h[0].tobytes()
        assert p.torso(S,yaw=yaw)[0] is variant.torso(S,yaw=yaw)[0]
        t += [direction.ear(p,S,yaw,far) for far in (False,True)]
        t += [direction.head(p,S,yaw,False,.8,False,1.)]
        t += [direction.foot(p,S,near,yaw) for near in (False,True)]
        t += [direction.hand(p,S,near,yaw) for near in (False,True)]
    for im,_ in t+heads:
        a,b,c,d=im.getchannel('A').getbbox()
        assert min(a,b,im.width-c,im.height-d)>0


@pytest.mark.parametrize('heavy',[False,True])
def test_chest_joints_share_anatomical_landmarks(heavy):
    gen=GoblinEnemyGenerator(heavy)
    spec=gen.sample_spec(CharacterJob.load(CONFIG/('review/goblin_brute_hammer.yaml' if heavy else 'goblin_intro_raider.yaml')))
    for twist in (-1.,-.5,0.,.5,1.):
        p=GoblinPose.from_moves(moves.S(twist=twist,spine=17,tilt=-9))
        lay=gen._layout(spec,p,1.)
        g=direction.chest_geometry(look.LOOKS[spec.look],lay['yaw'])
        for side in ('near','far','neck'):
            want=add(lay['body'],_rot(tuple(v*lay['Sk'] for v in g[side]),lay['torso_angle']))
            got=lay['neck_base'] if side=='neck' else lay[side+'_arm'][0]
            assert got==pytest.approx(want)
    # Every hammer key (including projected yaw) retains a rigid grip.
    if heavy:
        for i in range(71):
            p=gen.pose_at('attack_side',i/70)
            lay=gen._layout(spec,p,1.)
            assert lay['far_arm'][2]==pytest.approx(add(lay['near_arm'][2],vec(11.*lay['Sk'],lay['wa'])))


@pytest.mark.parametrize('target,cfg', [('smash','goblin.yaml'),('raider','goblin_intro_raider.yaml'),('brute','review/goblin_brute_hammer.yaml')])
def test_turn_row_publishes_parts(target,cfg):
    gen=SideGoblinGenerator() if target=='smash' else GoblinEnemyGenerator(target=='brute')
    job=CharacterJob.load(CONFIG/cfg);spec=gen.sample_spec(job)
    size=(job.render.frame_width,job.render.frame_height)
    anim=gen.animations()['turnaround'];n=anim['frames'];assert n==5
    poses=[gen.pose_for_animation('turnaround',i,n) for i in range(n)]
    assert [p.yaw for p in poses]==[0.,.5,1.,.5,0.]
    assert [p.head_yaw for p in poses]==[0.,.5,1.,.5,0.]
    assert [p.turn_mirror for p in poses]==[True,True,False,False,False]
    gen.publishes_alternate_facing = True
    publication = gen.publication_rows(['idle', 'turnaround'])
    paired = publication.animations['turnaround']
    assert paired['frames'] * paired['duration_ms'] == n * anim['duration_ms']
    n = paired['frames']
    draw, reference = gen.sheet_frames(spec, job, size, publication)

    def render(a,i,count):
        im = draw(a, i)
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,size[0]-r,size[1]-b)>0,(target,a,i)
        return im
    frames=[render('turnaround',i,n) for i in range(n)]
    assert len({im.tobytes() for im in frames}) == n
    alternate = [render('turnaround~mirrored', i, n) for i in range(n)]
    right_idle = draw('idle', 0)
    left_idle = draw('idle~mirrored', 0)
    assert reference.tobytes() == right_idle.tobytes()
    left_to_right = round(2 * measure_body_metrics(reference)['feet_pixel']['x'] - size[0])

    def rebase(frame, offset):
        canvas = Image.new('RGBA', size)
        rigdoc.composite_canvas(canvas, frame, (offset, 0))
        return canvas.tobytes()

    assert frames[0].tobytes() == rebase(left_idle, left_to_right)
    assert frames[-1].tobytes() == right_idle.tobytes()
    assert alternate[0].tobytes() == rebase(right_idle, -left_to_right)
    assert alternate[-1].tobytes() == left_idle.tobytes()
    assert [rebase(frame, 0) for frame in alternate] == [
        rebase(frame, -left_to_right) for frame in reversed(frames)
    ]
    rows = [(name, n, paired['duration_ms']) for name in ('turnaround', 'turnaround~mirrored')]
    book=build_rig_flipbook(gen.name,rows,render,None,gen._figure(spec,1.)[1],size,(),paint=True)
    book.pack();assert not book.baked_clips
    assert book.frame_count() == 2 * n
    _,draws=book.clips['turnaround']
    assert len({d.part for frame in draws[1:4] for d in frame if d.track=='head'})>=2
    assert all(any(d.track=='torso' for d in frame) for frame in draws)
    assert all(any(d.track=='weapon' for d in frame) for frame in draws)
    assert any(d.track == 'near_ear' for d in draws[n // 2])
    for row, _, _ in rows:
        for frame in book.clips[row][1]:
            by_track = {draw.track: draw for draw in frame}
            if target != 'brute':  # Both fists are behind the maul's grip point.
                assert by_track['right_hand'].at == pytest.approx(by_track['weapon'].at)
            assert 'left_hand' in by_track
            for side in ('right', 'left'):
                assert {f'{side}_foot', f'{side}_leg_upper', f'{side}_arm_upper'} <= by_track.keys()
    opposite_draws = book.clips['turnaround~mirrored'][1]
    for a, b in zip(draws, reversed(opposite_draws)):
        feet = {draw.track: draw.at for draw in a if draw.track in ('right_foot', 'left_foot')}
        for draw in b:
            if draw.track in feet:
                assert feet[draw.track] == pytest.approx((draw.at[0] + left_to_right, draw.at[1]))

    def foot_pivots(frame):
        return {draw.track: draw.at for draw in frame if draw.track in ('right_foot', 'left_foot')}

    # Both feet settle before the body finishes turning into its profile.
    assert foot_pivots(draws[-2]) == foot_pivots(draws[-1])
    assert foot_pivots(opposite_draws[0]) == foot_pivots(opposite_draws[1])


@pytest.mark.parametrize('cfg,gen', [
    ('goblin.yaml', SideGoblinGenerator()),
    ('goblin_forest_spear.yaml', GoblinEnemyGenerator(spear=True)),
])
def test_look_rows_pitch_the_head_in_both_facings(cfg, gen):
    job = CharacterJob.load(CONFIG/cfg)
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    gen.publishes_alternate_facing = True
    publication = gen.publication_rows(['idle', 'idle_look_up'])
    draw, _ = gen.sheet_frames(spec, job, size, publication)
    rows = [(name, clip['frames'], clip['duration_ms'])
            for name, clip in publication.animations.items()]
    book = build_rig_flipbook(gen.name, rows, lambda name, i, count: draw(name, i),
                              None, gen._figure(spec, 1.)[1], size, (), paint=False)

    for suffix, direction in [('', -1.), ('~mirrored', 1.)]:
        rest = book.clips['idle'+suffix][1][0]
        first, *_, last = book.clips['idle_look_up'+suffix][1]
        assert rest == first
        start_head = next(part for part in first if part.track == 'head')
        end_head = next(part for part in last if part.track == 'head')
        assert start_head.at == end_head.at
        assert end_head.rotation - start_head.rotation == pytest.approx(radians(direction * 22.))
        head_and_neck = {'head', 'near_ear', 'far_ear', 'neck', 'neck_ink'}
        # The dark edge of a part moves with it.
        still = lambda frame: [part for part in frame if part.track.removesuffix('_edge') not in head_and_neck]
        assert still(first) == still(last)


def test_wall_land_keeps_its_brace_into_wall_grab():
    gen = SideGoblinGenerator()
    job = CharacterJob.load(CONFIG/'goblin.yaml')
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    gen.publishes_alternate_facing = True
    publication = gen.publication_rows(['idle', 'wall_land', 'wall_grab'])
    draw, _ = gen.sheet_frames(spec, job, size, publication)
    rows = [(name, clip['frames'], clip['duration_ms'])
            for name, clip in publication.animations.items()]
    book = build_rig_flipbook(gen.name, rows, lambda name, i, count: draw(name, i),
                              None, gen._figure(spec, 1.)[1], size, (), paint=False)

    for suffix in ('', '~mirrored'):
        landing = book.clips['wall_land'+suffix][1]
        brace = book.clips['wall_grab'+suffix][1][0]
        assert landing[-1] == brace
        brace_by_track = {part.track: part for part in brace}
        for frame in landing:
            by_track = {part.track: part for part in frame}
            assert by_track['left_hand'].at[0] == brace_by_track['left_hand'].at[0]
            assert by_track['left_foot'].at == brace_by_track['left_foot'].at
            assert by_track['right_hand'].at == by_track['weapon'].at

    for i in range(25):
        pose = gen.pose_at('wall_climb', i / 24)
        layout = gen._layout(spec, pose, 1.)
        assert layout['far_arm'][2][0] > layout['body'][0]
        for side in ('near', 'far'):
            hip, knee, ankle, _ = layout[side+'_leg']
            assert dist(hip, knee) == pytest.approx(spec.leg_upper * layout['Sk'], abs=.002)
            assert dist(knee, ankle) == pytest.approx(spec.leg_lower * layout['Sk'], abs=.002)


def test_turn_keeps_one_foot_in_place_through_each_step():
    home = moves.idle(0.)
    axis = 8.5
    rest = {side: home[key] for side, key in (('right', 'nleg'), ('left', 'fleg'))}
    previous = None
    for i in range(101):
        t = i / 100
        pose = moves.paired_turnaround(t, home, axis)
        near, far = pose['nleg'], pose['fleg']
        if pose['turn_mirror']:
            feet = {'right': (2 * axis - far[1], far[2]), 'left': (2 * axis - near[1], near[2])}
        else:
            feet = {'right': (near[1], near[2]), 'left': (far[1], far[2])}
        assert any(feet[side][1] == rest[side][2] for side in feet)
        if previous:
            for side, (x, lift) in feet.items():
                px, previous_lift = previous[side]
                if lift == previous_lift == rest[side][2]:
                    assert x == pytest.approx(px)
        previous = feet


def test_front_limb_depth_is_not_skin_identity():
    pal=look.Painter('brute').pal
    assert direction.limb_tones(pal,True,1.) == direction.limb_tones(pal,False,1.)
    assert direction.limb_tones(pal,True,0.) == (pal['skin'],pal['skin_sh'])
    assert direction.limb_tones(pal,False,0.) == (pal['skin_far'],pal['skin_far_sh'])
    near=direction.limb_tones(pal,True,.5)[0]
    far=direction.limb_tones(pal,False,.5)[0]
    assert 0 < dist(near,far) < dist(pal['skin'],pal['skin_far'])


def test_the_bards_earring_moves_to_the_far_ear_from_the_other_side():
    painter = look.Painter('bard')
    gold = painter.pal['gold']

    def has_ring(piece):
        image, _ = piece
        return any(color == gold for _, color in image.getcolors(image.width * image.height))

    assert not has_ring(painter.far_ear(4))
    assert has_ring(painter.far_ear(4, opposite=True))
    for far in (False, True):
        assert has_ring(direction.ear(painter, 4, .5, far)) == (not far)
        assert has_ring(direction.ear(painter, 4, .5, far, opposite=True)) == far


@pytest.mark.parametrize('heavy', [False, True])
def test_opposite_profile_places_the_same_weapon_hand_on_the_far_plane(heavy):
    gen = GoblinEnemyGenerator(heavy)
    job = CharacterJob.load(CONFIG / ('review/goblin_brute_hammer.yaml' if heavy else 'goblin_intro_raider.yaml'))
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    for row in ('walk', 'attack_side'):
        count = gen.animations()[row]['frames']
        for index in range(count):
            pose = gen.pose_for_animation(row, index, count)
            layout = gen._layout(spec, pose, 1.0)
            opposite = gen._layout(spec, pose, 1.0, other_side=True)
            assert opposite['weapon_side'] == 'far' and opposite['support_side'] == 'near'
            assert opposite['far_arm'] == layout['near_arm']
            assert opposite['near_arm'] == layout['far_arm']
            assert opposite['near_leg'] == layout['far_leg']
            assert opposite['chest']['far'] == layout['chest']['near']
            assert gen._strike_points(spec, row, pose, 1.0, layout=opposite) == gen._strike_points(spec, row, pose, 1.0)
        front = gen.render_frame(spec, row, count // 2, size, job)
        back = gen.render_alternate_frame(spec, row, count // 2, size, job)
        assert back.getchannel('A').getbbox()
        assert back.tobytes() != front.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()


def test_blink_strips_keep_their_painted_source_in_a_parts_only_build():
    gen = SideGoblinGenerator()
    job = CharacterJob.load(CONFIG / 'goblin.yaml')
    spec = gen.sample_spec(job)
    size = (job.render.frame_width, job.render.frame_height)
    publication = FacingRows.from_animations(gen.animations(), ['blink_out', 'blink_in'], alternate=True)
    draw, _ = gen.sheet_frames(spec, job, size, publication)
    rows = [(name, info['frames'], info['duration_ms']) for name, info in publication.animations.items()]
    book = build_rig_flipbook('goblin', rows, lambda row, i, _count: draw(row, i),
                              None, (0, 0), size, (), paint=False)
    assert not book.baked_clips
    for name, count, _ in rows:
        frames = book.clips[name][1]
        assert all(any(draw.track == 'strip' for draw in frame) for frame in frames)
        assert len({book.recompose(name, i).tobytes() for i in range(count)}) == count


@pytest.mark.parametrize('heavy',[False,True])
def test_turn_weapon_hand_and_lateral_arms(monkeypatch,heavy):
    gen=GoblinEnemyGenerator(heavy)
    spec=gen.sample_spec(CharacterJob.load(CONFIG/('review/goblin_brute_hammer.yaml' if heavy else 'goblin_intro_raider.yaml')))
    painter=look.Painter(spec.look)
    calls=[]
    monkeypatch.setattr(shape_rig,'place',lambda img,part,at,deg,name:calls.append((name,at,deg)))
    for i in range(5):
        p=gen.pose_for_animation('turnaround',i,5)
        lay=gen._layout(spec,p,1.)
        primary=lay['weapon_side'];support='near' if primary=='far' else 'far'
        assert primary==('far' if i<2 else 'near')
        calls.clear()
        gen._draw_goblin(Image.new('RGBA',(176,176)),spec,painter,p,lay)
        tracks={name:(at,deg) for name,at,deg in calls}
        assert len(tracks)==len(calls)
        assert tracks['weapon'][0]==pytest.approx(lay['grip_at'])
        assert tracks[primary+'_hand'][0]==pytest.approx(lay[primary+'_arm'][2])
        behind=18.5*p.grip*lay['Sk'] if heavy else 0.
        assert lay['grip_at']==pytest.approx(add(lay[primary+'_arm'][2],vec(behind,lay['wa'])))
        assert [name for name,*_ in calls].index('weapon') < [name for name,*_ in calls].index(primary+'_hand')
        if 'pauldron' in painter.L['gear']:
            assert tracks['pauldron'][0]==pytest.approx(lay[primary+'_arm'][0])
        if i in (1,2,3):
            # The projected right arm (weapon hand) stays on the viewer's
            # left at the front of the canonical turn. A reflection changes
            # screen position but not the anatomical identity.
            sx=lay['body'][0]
            hand=lay[primary+'_arm'][2]
            # At the three-quarter view, the weapon hand may reach across
            # the waist, but the shoulder must remain on the correct side.
            shoulder=lay[primary+'_arm'][0]
            assert (shoulder[0]-sx)*(-1 if p.turn_mirror else 1)<0
            if i==2:
                assert hand[0]<lay['body'][0]<lay[support+'_arm'][2][0]
                for side in ('near','far'):
                    shoulder,elbow,hand=lay[side+'_arm']
                    hip=lay[side+'_leg'][0]
                    assert abs(hand[0]-sx)>abs(hip[0]-sx)
                    assert abs(hand[0]-shoulder[0]) < .5*spec.arm_upper*lay['Sk']
                    assert hand[1]>elbow[1]>shoulder[1]
                    assert dist(shoulder,elbow)==pytest.approx(spec.arm_upper*lay['Sk'])
                    assert dist(elbow,hand)==pytest.approx(spec.arm_lower*lay['Sk'])
                if heavy:assert p.grip==0.
        if heavy and p.grip:
            assert lay[support+'_arm'][2]==pytest.approx(add(lay[primary+'_arm'][2],vec(11.*lay['Sk'],lay['wa'])))
