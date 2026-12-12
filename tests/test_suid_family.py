"""Guard the natural pig profiles, joint reach, and runtime publication."""
from dataclasses import replace
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import sulawesi_warty_pig, wild_boar, warthog
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters._suidae_family import PigArt, WARTY, ROWS, LOOPS, HOOK_CONTACT, HOOK_FRAMES

ARTS = [sulawesi_warty_pig.ART, wild_boar.ART, warthog.ART]


def test_original_contract():
    assert ROWS[:len(K.ENEMY_ROWS)] == K.ENEMY_ROWS
    assert sulawesi_warty_pig.ACTOR_METADATA['tags'] == ['enemy','history','sulawesi']
    assert WARTY.stripe and WARTY.wart > 0
    assert WARTY.walk_style == 'trot'
    pig=ARTS[0]
    cues=[i for i in range(HOOK_FRAMES) if pig.pose('attack_side',i,HOOK_FRAMES).impact]
    contact=[i for i,frame in enumerate(pig.hook_hitbox()['frames']) if frame['poly']]
    assert cues==contact==list(HOOK_CONTACT)
    for a in ARTS[1:]:
        assert [a.pose('attack_side',i,6).impact for i in range(6)] == [False,False,False,True,False,False]


def test_independent_profile_fields():
    # Upper tusks need not imply a warthog's anatomy or locomotion.
    profile = replace(WARTY,name='suid_extension_probe',upper_tusk=True,
                      lower_tusk_ratio=.5,leg=1.10,face=53,tusk=24.,ear=.72)
    a=PigArt(profile)
    assert a.b.walk_style == 'trot' and not a.b.kneel
    assert a.b.upper_tusk and a.b.mane == 0
    c=a.draw_scene('idle',0,6)
    assert 'upper_tusk_near' in {x.name for x in c.ops}
    assert visible_bbox(c.finish()) is not None


@pytest.mark.parametrize('a',ARTS,ids=lambda a:a.TARGET_NAME)
def test_authored_geometry_and_bounds(a):
    for row,n,_ in a.ROWS:
        for i in range(n):
            p=a.pose(row,i,n)
            view='front' if row=='turnaround' and i==2 else 'quarter' if row=='turnaround' and i in (1,3) else 'side'
            for spec in a.leg_layout(view):
                root,joint,ankle,foot,goal,angle,lengths=a.leg_geometry(p,spec,view)
                assert math.dist(root,joint)==pytest.approx(lengths[0])
                assert math.dist(joint,ankle)==pytest.approx(lengths[1])
                assert foot==pytest.approx(goal), (row,i,spec[0])
            image=a.render_frame(row,i,n)
            box=visible_bbox(image)
            assert box is not None
            assert min(box[0],box[1],image.width-box[2],image.height-box[3])>=3,(row,i,box)
    for spec in a.leg_layout('side'):
        previous=None
        for i in range(128):
            p=a.pose('walk',i,128)
            _,_,_,foot,goal,_,_=a.leg_geometry(p,spec,'side')
            assert foot==pytest.approx(goal)
            is_planted=abs(goal[1]-(a.GROUND-6+spec[-1]))<1e-7
            if previous is not None and previous[1] and is_planted:
                assert goal[0]<=previous[0]+1e-7
            previous=(goal[0],is_planted)


@pytest.mark.parametrize('a',ARTS,ids=lambda a:a.TARGET_NAME)
def test_publication(a,tmp_path):
    a.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/(a.TARGET_NAME+'_parts.ron'))
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={r for r,_,_ in a.ROWS}
    assert book.track_parents.get('jaw')=='head'
    if a.b.upper_tusk:
        assert book.track_parents.get('upper_tusk_near')=='head'
        assert book.track_parents.get('tusk_near')=='jaw'
    for row in a.TWEENS:
        frames=book.clips[row][1]
        for i in range(len(frames) if row in LOOPS else len(frames)-1):
            draws=tween_draws(book,row,i,.5)
            for flip in (False,True):
                image=Image.new('RGBA',book.frame_size)
                book.draw_frame(image,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(image)
                assert box and min(box[0],box[1],image.width-box[2],image.height-box[3])>=2,(row,i,flip,box)


def test_projected_landmarks_and_stance():
    for a in ARTS:
        f=a.head_landmarks('front')
        assert f['eyes'][0][0] == -f['eyes'][1][0]
        assert f['eyes'][0][1] == f['eyes'][1][1]
        assert f['tusks'][0][0] == -f['tusks'][1][0]
        assert f['tusks'][0][1] == f['tusks'][1][1]
        assert f['nose'][0] == 0
        assert f['nose'][1] > f['eyes'][0][1]
        q=a.head_landmarks('quarter')
        far,near=q['eyes']
        assert far[2] and not near[2]
        assert near[0] < far[0] < q['nose'][0]
        assert q['nose'][1] > near[1] > far[1]
        p=a.pose('turnaround',2,5)
        roots={v[0]:a.leg_geometry(p,v,'front') for v in a.leg_layout('front')}
        for suffix in ('fore','hind'):
            l=roots['near_'+suffix];r=roots['far_'+suffix]
            for j in (0,1,2,3):
                assert l[j][0]+r[j][0] == pytest.approx(2*a.CENTER)
                assert l[j][1] == pytest.approx(r[j][1])
        assert roots['near_fore'][3][1] > roots['near_hind'][3][1]
    # The profiles differ in more than color and ornaments.
    assert ARTS[1].b.chest_width > ARTS[0].b.chest_width > ARTS[2].b.chest_width
    assert ARTS[2].b.muzzle_width > ARTS[0].b.muzzle_width > ARTS[1].b.muzzle_width
    assert ARTS[2].b.muzzle_drop > ARTS[1].b.muzzle_drop > ARTS[0].b.muzzle_drop


def test_projected_profile_extension():
    profile=replace(WARTY,name='projected_suid_probe',front_skull_width=29.,
                    chest_width=34.,rump_width=28.,muzzle_width=15.,muzzle_drop=24.)
    a=PigArt(profile)
    assert a.head_landmarks('front')['nose'][2:] == (15.,8.5)
    assert a.head_landmarks('front')['nose'][1] == 24.
    for i in (1,2,3):
        assert visible_bbox(a.render_frame('turnaround',i,5)) is not None
