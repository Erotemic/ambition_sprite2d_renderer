"""Check the shared primate painters, contact geometry, and part publication."""
from dataclasses import replace
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import (
    _primate_anatomy as anatomy, _primate_family as family,
    japanese_macaque as japanese, rhesus_macaque as rhesus,
    howler_monkey as howler,
)


def test_shared_anatomy():
    assert japanese.paint_macaque_head is anatomy.paint_macaque_head
    assert japanese.paint_macaque_body is anatomy.paint_macaque_body
    assert japanese.paint_primate_hand is anatomy.paint_primate_hand
    assert japanese.paint_primate_foot is anatomy.paint_primate_foot
    assert family.A is anatomy


@pytest.mark.parametrize('module', (rhesus, howler))
def test_contacts_and_tail(module):
    rig = module.ART
    for row, count, _ in module.ROWS:
        for i in range(count):
            p = rig.pose(row, i, count)
            view = ('front' if i == 2 else 'quarter' if i in (1, 3) else 'side') if row == 'turnaround' else 'side'
            for fore in (False, True):
                for near in (False, True):
                    root, joint, tip, _, lengths, target = rig.limb_geometry(p, fore, near, view)
                    assert math.dist(root, joint) == pytest.approx(lengths[0])
                    assert math.dist(joint, tip) == pytest.approx(lengths[1])
                    assert tip == pytest.approx(target)
            tail = rig.tail_geometry(p, view)
            assert sum(math.dist(a, b) for a, b in zip(tail, tail[1:])) == pytest.approx(rig.p.tail_length)
            assert math.dist(p.hip, rig.shoulder(p)) == pytest.approx(rig.p.back)
            frame = module.render_frame(row, i, count)
            box = visible_bbox(frame)
            if box is not None:
                assert min(box[0], box[1], frame.width-box[2], frame.height-box[3]) >= 2, (row, i, box)
            else:
                assert row == 'death' and i == count-1


@pytest.mark.parametrize('module', (rhesus, howler))
def test_walk_support(module):
    art = module.ART
    for i in range(256):
        p = art.pose('walk', i, 256)
        supported = 0
        for fore in (False, True):
            for near in (False, True):
                _, _, tip, _, _, _ = art.limb_geometry(p, fore, near)
                gait = art.p.gait_fore if fore else art.p.gait_hind
                phase = (.72 if fore else 0.) + (.5 if not near else 0.)
                dx, lift = gait.foot_offset(p.walk, phase)
                assert tip[1] == pytest.approx(module.GROUND-6-(0 if near else 7)-lift)
                supported += lift < 1.e-8
        assert supported >= 2


def test_independent_tail_and_attack():
    profile = replace(family.RHESUS, prehensile=True, tail_length=112.)
    art = family.PrimateArt(profile, rhesus)
    p = art.pose('attack_side', 2, 6)
    assert p.attack_frame == 2 and p.throw_angle is None
    assert math.isclose(sum(math.dist(a,b) for a,b in zip(art.tail_geometry(p,'side'),art.tail_geometry(p,'side')[1:])),112.)
    p = howler.ART.pose('brain_windup', 0, 4)
    assert p.hold and p.throw_angle is not None
    assert howler.ART.pose('shoot', 2, 8).hold
    p = howler.ART.pose('shoot', 3, 8)
    assert not p.hold and p.throw_angle is not None


@pytest.mark.parametrize('module', (rhesus, howler))
def test_publication(module, tmp_path):
    module.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / (module.TARGET_NAME+'_parts.ron'))
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {r for r,_,_ in module.ROWS}
    for row in module.TWEENS:
        frames = book.clips[row][1]
        n = len(frames)
        for i in range(n if row in family.K.LOOPS else n-1):
            if row == 'death' and i == n-2:
                continue
            draws = blend_draws(frames[i], frames[(i+1)%n], .5, book.track_parents)
            tracks = {d.track:d for d in draws}
            for prefix, lengths in [('near_arm',module.ART.p.arm),('far_arm',module.ART.p.arm),
                                    ('near_leg',module.ART.p.leg),('far_leg',module.ART.p.leg)]:
                for a,b,l in [('upper','lower',lengths[0]),('lower','digits',lengths[1])]:
                    assert math.dist(tracks[prefix+'_'+a].at,tracks[prefix+'_'+b].at) == pytest.approx(l,abs=.7)
            for flip in (False, True):
                frame = Image.new('RGBA',book.frame_size)
                book.draw_frame(frame,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(frame)
                if box:
                    assert min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2, (row,i,flip,box)


def test_japanese_turnaround_preserves_native_side():
    from PIL import ImageOps
    side=japanese._render_frame('idle',0,6)
    turns=[japanese._render_frame('turnaround',i,5) for i in range(5)]
    assert japanese.FRAME_SIZE==(128,112)
    assert japanese.ROWS[:-1]==family.K.ENEMY_ROWS
    assert japanese.ROWS[-1]==('turnaround',5,90)
    assert turns[4].tobytes()==side.tobytes()
    assert turns[0].tobytes()==ImageOps.mirror(side).tobytes()
    assert turns[1].tobytes()==ImageOps.mirror(turns[3]).tobytes()
    assert len({im.tobytes() for im in turns})==5
    for im in turns:
        assert im.size==side.size
        x0,y0,x1,y1=im.getbbox()
        assert min(x0,y0,im.width-x1,im.height-y1)>=2
        assert y1==side.getbbox()[3]


def test_japanese_projected_contacts():
    art=japanese._yaw_art()
    for view in ('quarter','front'):
        pose=art.pose('turnaround',2,5)
        for fore in (False,True):
            for near in (False,True):
                a,b,c,_,lengths,target=art.limb_geometry(pose,fore,near,view)
                assert math.dist(a,b)==pytest.approx(lengths[0])
                assert math.dist(b,c)==pytest.approx(lengths[1])
                assert c==pytest.approx(target)


def test_japanese_publication(tmp_path):
    japanese.render(tmp_path)
    sheet=Image.open(tmp_path/'japanese_macaque_spritesheet.png')
    assert sheet.width>=japanese.FRAME_SIZE[0]
    assert sheet.height>=japanese.FRAME_SIZE[1]
    assert 'turnaround' in (tmp_path/'japanese_macaque_spritesheet.ron').read_text()
