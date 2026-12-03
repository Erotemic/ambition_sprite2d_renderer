"""Scurvy ghost retains the enemy clip contract and publishes local parts."""
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws, recorded_paint
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import scurvy_ghost as ghost
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_enemy_contract_and_frames():
    assert ghost.ROWS[:len(K.ENEMY_ROWS)] == K.ENEMY_ROWS
    assert ghost.FRAME_SIZE == (128,128)
    assert ghost.ACTOR_METADATA['body']['locomotion_hint'] == 'Float'
    for row,n,_ in ghost.ROWS:
        for i in range(n):
            im = ghost._render_frame(row,i,n)
            box = visible_bbox(im)
            if row == 'death' and i == n-1:
                assert box is None
            else:
                assert box is not None
                assert min(box[0],box[1],im.width-box[2],im.height-box[3]) >= 2, (row,i,box)


def recorded(row,i,n):
    with recorded_paint(paint=False) as record:
        frame = ghost._render_frame(row,i,n)
    return {op.name:op for op in record.ops_for(frame)}


def test_anatomical_attachments_and_gum_bite():
    idle = recorded('idle',0,6)
    bite = recorded('windup',0,4)
    for name,parent in [('head','torso'),('jaw','head'),('cap','head'),('tail','torso'),
                        ('near_arm_upper','torso'),('near_arm_lower','near_arm_upper'),
                        ('near_arm_hand','near_arm_lower')]:
        assert idle[name].parent == parent
    assert bite['jaw'].degrees - bite['head'].degrees > 25
    assert idle['jaw'].degrees - idle['head'].degrees < 8
    assert idle['torso'].sprite.tobytes() == bite['torso'].sprite.tobytes()


def test_lemon_attachment_and_death():
    assert recorded('death',0,6)['held_lemon'].parent is None
    assert recorded('death',2,6)['held_lemon'].parent == 'near_arm_hand'
    assert 'dream_lemon' in recorded('idle',3,6)
    assert ghost.pose('death',5,6).opacity == 0


def test_runtime_parts(tmp_path):
    ghost.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'scurvy_ghost_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in ghost.ROWS}
    assert book.opacity_of('death',5) == 0
    assert book.opacity_of('idle',0) > .9
    for row in ghost.TWEENS:
        count=len(book.clips[row][1])
        for i in range(count if row in K.LOOPS else count-1):
            for flip in (False,True):
                im=Image.new('RGBA',book.frame_size)
                draws=tween_draws(book,row,i,.5)
                book.draw_frame(im,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(im)
                if row=='death' and i==count-2 and box is None:
                    continue
                assert box is not None,(row,i)
                assert min(box[0],box[1],im.width-box[2],im.height-box[3]) >= 1,(row,i,flip,box)
