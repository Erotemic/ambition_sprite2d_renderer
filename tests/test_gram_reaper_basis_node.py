from ambition_sprite2d_renderer.targets.characters import gram_reaper_basis_node as node


def test_basis_node_art_is_fixed_size_and_contained():
    for name, count, _ in node.ROWS:
        for i in range(count):
            image = node._render_frame(name, i, count)
            assert image.size == node.FRAME_SIZE
            box = image.getchannel("A").point(lambda a: 255 if a>24 else 0).getbbox()
            if box:
                assert 1 <= box[0] <= box[2] <= 63
                assert 1 <= box[1] <= box[3] <= 63
    assert node._render_frame("idle", 0, 8).getpixel((32,32))[3] == 255
    assert node._render_frame("death", 7, 8).getchannel("A").getbbox() is None
