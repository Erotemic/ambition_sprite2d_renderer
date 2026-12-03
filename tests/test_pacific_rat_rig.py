"""Regression checks for the small rat on the shared rat-part renderer."""
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox, body_metrics_for_box
from ambition_sprite2d_renderer.targets.characters import pacific_rat as rat
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters import _rat_parts


def test_original_size_and_clock():
    assert rat.FRAME_SIZE == (96, 64)
    assert rat.ROWS[:len(K.ENEMY_ROWS)] == K.ENEMY_ROWS
    assert body_metrics_for_box(rat.BODY_BOX, *rat.FRAME_SIZE)['feet_pixel'] == {'x':44.5,'y':59.}
    assert rat.limb_segment is _rat_parts.limb_segment


def test_small_rat_tracks():
    def recorded(i):
        with recorded_paint(paint=False) as recorder:
            im = rat._render_frame('walk',i,8)
        return {op.name:op for op in recorder.ops_for(im)}
    a,b = recorded(0),recorded(2)
    for name in ('far_fore','far_hind','near_fore','near_hind'):
        for suffix in ('upper','lower','wrist','paw'):
            assert name+'_'+suffix in a
        assert a[name+'_upper'].parent=='torso'
        assert a[name+'_lower'].parent==name+'_upper'
        assert a[name+'_wrist'].parent==name+'_lower'
        assert a[name+'_paw'].parent==name+'_wrist'
    assert a['jaw'].parent=='skull'
    assert a['near_ear'].parent=='skull'
    assert a['tail'].parent=='torso'
    assert a['near_fore_lower'].degrees != b['near_fore_lower'].degrees
    # Recorded textures can be re-sampled for a subpixel destination.
    # Check the shared source raster before that operation.
    scenes=[rat.draw_scene(rat.pose('walk',i,8),'side') for i in (0,2)]
    skulls=[next(op for op in scene.ops if op.name=='skull') for scene in scenes]
    assert skulls[0].image is skulls[1].image


def test_authored_frames_and_turnaround():
    for row,count,_ in rat.ROWS:
        for i in range(count):
            im=rat._render_frame(row,i,count)
            box=visible_bbox(im)
            if row=='death' and i==count-1:
                assert box is None
            else:
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=2,(row,i,box)
    turns=[rat._render_frame('turnaround',i,5) for i in range(5)]
    assert len({im.tobytes() for im in turns})==5
    for left,right in ((0,4),(1,3)):
        assert turns[left].tobytes()==_rat_parts.reflect(rat,turns[right]).tobytes()


def test_runtime_publication(tmp_path):
    rat.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'pacific_rat_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={name for name,_,_ in rat.ROWS}
    for row in rat.TWEENS:
        n=len(book.clips[row][1])
        for i in range(n):
            for flip in (False,True):
                im=Image.new('RGBA',book.frame_size)
                book.draw_frame(im,row,i,book.feet,draws=tween_draws(book,row,i,.5),flip=flip)
                box=visible_bbox(im)
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=2,(row,i,flip,box)
