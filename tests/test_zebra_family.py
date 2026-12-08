"""Check zebra-family articulation, species distinction and publication."""
import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws, recorded_paint
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import grevys_zebra, plains_zebra, horse


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra, horse])
def test_authored_frames_fit(target):
    for row, count, _ in target.ROWS:
        for i in range(count):
            frame = target.render_frame(row, i, count)
            box = visible_bbox(frame)
            assert box is not None, (target.TARGET_NAME, row, i)
            assert min(box[0], box[1], frame.width - box[2], frame.height - box[3]) >= 2, (target.TARGET_NAME, row, i, box)


def test_species_render_distinctly_and_turnaround_reflects():
    grevy = grevys_zebra.render_frame('idle', 0, 12)
    plains = plains_zebra.render_frame('idle', 0, 12)
    assert grevy.tobytes() != plains.tobytes()
    turns = [grevys_zebra.render_frame('turnaround', i, 5) for i in range(5)]
    assert turns[0].tobytes() == rig_reflect(turns[4]).tobytes()
    assert turns[1].tobytes() == rig_reflect(turns[3]).tobytes()


def rig_reflect(image):
    return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def recorded_parts(target):
    with recorded_paint(paint=False) as record:
        image = target.render_frame('idle', 0, 12)
    return {op.name: op for op in record.ops_for(image)}


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra, horse])
def test_recorded_runtime_parts(target):
    parts = recorded_parts(target)
    for name in ('torso', 'neck', 'head', 'mane_0', 'tail_root', 'tail_tip'):
        assert name in parts
    assert not any('stripes' in name for name in parts)
    assert parts['mane_0'].parent == 'neck'
    assert parts['tail_tip'].parent == 'tail_root'
    for leg in ('far_fore','near_fore','far_hind','near_hind'):
        assert parts[leg+'_upper'].parent == 'torso'
        assert parts[leg+'_middle'].parent == leg+'_upper'
        assert parts[leg+'_cannon'].parent == leg+'_middle'
        assert parts[leg+'_hoof'].parent == leg+'_cannon'
        expected = target.GROUND-9-(5 if leg.startswith('far') else 0)
        assert parts[leg+'_hoof'].world[1] == pytest.approx(expected,abs=1.5)


def dark_runs(part):
    """Count dark coat runs through 70 logical pixels at the flank center."""
    image=part.sprite.convert('RGBA')
    y=round(part.pivot[1])
    x0=round(part.pivot[0]-35)
    x1=round(part.pivot[0]+35)
    last=False
    runs=0
    for x in range(x0,x1):
        r,g,b,a=image.getpixel((x,y))
        dark=a>128 and max(r,g,b)<65
        runs+=dark and not last
        last=dark
    return runs


def test_grevys_flank_bands_are_finer():
    fine=dark_runs(recorded_parts(grevys_zebra)['torso'])
    coarse=dark_runs(recorded_parts(plains_zebra)['torso'])
    assert fine >= 2*coarse
    assert coarse >= 3


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra, horse])
def test_runtime_publication(target, tmp_path):
    target.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / f'{target.TARGET_NAME}_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {name for name, _, _ in target.ROWS}
    for row in target.TWEENS:
        n = len(book.clips[row][1])
        for i in range(n):
            draws = tween_draws(book, row, i, .5)
            im = Image.new('RGBA', book.frame_size)
            book.draw_frame(im, row, i, book.feet, draws=draws)
            box = visible_bbox(im)
            assert box is not None
            assert min(box[0], box[1], im.width - box[2], im.height - box[3]) >= 2


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra])
def test_zebra_jaw_is_articulated_at_cheek(target):
    """The jaw shares the head frame at rest, but opens independently."""
    from ambition_sprite2d_renderer.authoring.rig import rotate_point
    for row, i, n in [('idle', 0, 12), ('attack_side', 5, 12)]:
        with recorded_paint(paint=False) as record:
            image = target.render_frame(row, i, n)
        parts = {op.name: op for op in record.ops_for(image)}
        head, jaw = parts['head'], parts['jaw']
        assert jaw.parent == 'head'
        assert head.parent == 'neck'
        assert parts['neck'].parent == 'torso'
        dx, dy = (a-b for a,b in zip(jaw.world, head.world))
        hinge = rotate_point((dx, dy), -head.degrees)
        assert hinge == pytest.approx((-9., 4.), abs=.6)
        if row == 'idle':
            assert jaw.degrees == pytest.approx(head.degrees)
        else:
            assert jaw.degrees > head.degrees + 5


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra])
@pytest.mark.parametrize('view', ['side', 'quarter'])
def test_zebra_neck_is_opaque_at_source_resolution(target, view):
    """No opacity ramp in the buried shoulder attachment.

    Test the source raster before rotation/downsampling; normal edge
    antialiasing in the final composite is still expected.
    """
    from ambition_sprite2d_renderer.authoring.part_scene import PartScene
    art = target.ART
    scene = PartScene(art)
    art.neck(scene, (200., 170.), 20., view, 0.)
    neck = next(op for op in scene.ops if op.name == 'neck')
    hist = neck.image.getchannel('A').histogram()
    assert hist[0] > 0 and hist[255] > 0
    assert sum(hist[1:255]) == 0


@pytest.mark.parametrize('target', [grevys_zebra, plains_zebra])
@pytest.mark.parametrize('view', ['side', 'quarter'])
def test_zebra_mouth_has_bounded_gape_and_recessed_cavity(target, view):
    from ambition_sprite2d_renderer.authoring.part_scene import PartScene
    art = target.ART
    for gape in (0., 12., 35.):
        scene = PartScene(art)
        art.head(scene, (200., 120.), 25., view, gape, False, 0.)
        parts = {op.name: op for op in scene.ops}
        head, jaw = parts['head'], parts['jaw']
        assert jaw.parent == 'head'
        assert jaw.degrees - head.degrees == pytest.approx(min(21., gape*.60))
        assert ('mouth_interior' in parts) == (gape > 0.)
        if gape:
            cavity = parts['mouth_interior']
            assert cavity.parent == 'head'
            assert cavity.at == head.at and cavity.degrees == head.degrees
            assert scene.ops.index(cavity) < scene.ops.index(jaw) < scene.ops.index(head)
            # Source art is fully opaque; no alpha-faded mouth membrane.
            assert sum(cavity.image.getchannel('A').histogram()[1:255]) == 0
