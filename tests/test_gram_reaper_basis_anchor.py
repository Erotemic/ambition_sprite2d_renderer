from ambition_sprite2d_renderer.targets.characters import gram_reaper_basis_anchor as anchor
from ambition_sprite2d_renderer.targets.characters import gram_reaper_basis_node as node


def _opaque_box(image, threshold=24):
    return image.getchannel("A").point(lambda a: 255 if a>threshold else 0).getbbox()


def test_basis_anchor_art_is_fixed_size_and_contained():
    assert [row[:2] for row in anchor.ROWS] == [row[:2] for row in node.ROWS]
    for name, count, _ in anchor.ROWS:
        for i in range(count):
            image = anchor._render_frame(name, i, count)
            assert image.size == anchor.FRAME_SIZE
            box = _opaque_box(image)
            if box:
                assert 1 <= box[0] <= box[2] <= 63
                assert 1 <= box[1] <= box[3] <= 63
    assert anchor._render_frame("idle", 0, 8).getpixel((32,32))[3] == 255
    assert anchor._render_frame("death", 7, 8).getchannel("A").getbbox() is None


def test_basis_anchor_stays_on_the_centre_pivot_and_reads_sideways():
    # The solid body and its bright centre sit on (32, 32) every live frame,
    # and the rail fins make the silhouette wider than it is tall.
    for name, count, _ in anchor.ROWS:
        if name == "death":
            continue
        for i in range(count):
            image = anchor._render_frame(name, i, count)
            r, g, b, a = image.getpixel((32,32))
            assert a == 255 and min(r, g, b) > 200
            left, top, right, bottom = _opaque_box(image, 200)
            assert abs((left+right)/2-32) <= 1.5 and abs((top+bottom)/2-32) <= 1.5
            assert right-left > bottom-top


def test_basis_anchor_hurt_does_not_crack():
    # The node's hurt row draws a warm crack; the anchor is unbreakable.
    for i in range(4):
        image = anchor._render_frame("hurt", i, 4)
        r, _, b, a = (image.getchannel(c).tobytes() for c in "RGBA")
        warm = [i for i in range(len(a)) if a[i] > 128 and r[i] > b[i]+40]
        assert not warm
