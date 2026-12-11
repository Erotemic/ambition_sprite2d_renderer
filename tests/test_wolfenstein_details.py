"""Keep Wolfenstein's neck hardware and jaw attached through all poses."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import wolfenstein as w


@pytest.mark.parametrize("mouth", ["grit", "flat", "open", "big", "gape", "loll", "o"])
def test_mandible_preserves_gum_line_and_rotates_chin(mouth):
    angle = w._open(mouth)
    jaw = w._jaw_points(angle)
    for actual, expected in zip(w._jaw_transform(jaw, -angle)[:2], w.JAW_OUTLINE[:2]):
        assert actual == pytest.approx(expected)
    assert jaw[0] == pytest.approx(w.HINGE)
    assert w.UPPER_LIP[0] == w.HINGE
    for shape in (w.JAW_OUTLINE, w.JAW_CHIN):
        result = w._jaw_transform(shape, angle)
        for a, b in zip(shape, result):
            assert math.dist(a, w.HINGE) == pytest.approx(math.dist(b, w.HINGE))
        for a, b in zip(shape, w._jaw_transform(result, -angle)):
            assert a == pytest.approx(b)


def test_bolts_and_effect_anchor_follow_visible_neck():
    for row, count, _ in w.ROWS:
        if row not in w.X.poses:
            continue
        for i in range(count):
            ctx = w.X.frame_context(row, i, count)
            at, angle = w._bolt_mount(ctx)
            throat = w.turned(w.BUILD.throat, ctx.turn)
            top = (ctx.head[0] + throat[0], ctx.head[1] + throat[1])
            assert at == pytest.approx(tuple(w.lerp(a, b, w.BOLT_NECK_FRACTION) for a,b in zip(ctx.neck, top)))
            a, b = w._bolt_terminal(ctx, True), w._bolt_terminal(ctx, False)
            assert w._bolt_point(ctx) == a
            # Both lateral projections fit within the neck radius; the
            # near bolt faces the viewer instead of forming a long crossbar.
            assert math.dist(a, at) < w.X.neck.spec.width / 2
            assert math.dist(b, at) < w.X.neck.spec.width / 2
            assert math.dist(a, b) == pytest.approx((w.BOLT_CAPS[1] - w.BOLT_CAPS[0]) * w.BOLT_SIZE)
            assert sum((a[k] - b[k]) * (top[k] - ctx.neck[k]) for k in range(2)) == pytest.approx(0., abs=1e-8)


def test_shared_head_renders_in_both_inks():
    from ambition_sprite2d_renderer.targets.characters import wolfenstein_inugami as spirit

    for head in (spirit.LIVING_HEAD, spirit.SPIRIT_HEAD):
        with head.k.drafted():
            assert head.skull()[0].getchannel('A').getbbox()
            for mouth in ('grit', 'flat', 'gape', 'loll'):
                angle = w._open(mouth)
                assert head.jaw(angle, loll=mouth == 'loll')[0].getchannel('A').getbbox()
                skull, anchor = head.skull(angle)
                alpha = skull.getchannel('A')
                jaw = w._jaw_points(angle)
                # The shared head silhouette covers the attached lower
                # jaw, including a point inside the mouth opening.
                points = [w.HINGE, w._mix_point(jaw[1], jaw[4], .4),
                          w._mix_point(w.UPPER_LIP[2], w._mix_point(jaw[0], jaw[1], .6), .65)]
                for x, y in points:
                    px = round(anchor[0] + head.k.scale*x)
                    py = round(anchor[1] + head.k.scale*y)
                    assert alpha.getpixel((px,py)) > 200, (mouth, x, y)


def test_neck_bolts_have_separate_depth_layers():
    with w.K.drafted():
        ctx = w.X.frame_context('idle', 0, 10)
        near = w._neck_bolts(ctx, True)[0]
        far = w._neck_bolts(ctx, False)[0]
        assert near[2] == 'near_bolt' and far[2] == 'far_bolt'
        assert near[1] == far[1]
        assert near[0][0].getchannel('A').getbbox()
        assert far[0][0].getchannel('A').getbbox()
        assert any(any(stamp[2] == 'far_bolt' for stamp in fn(ctx))
                   for fn in w.X.layers['back'])
        assert w._neck_bolts in w.X.layers['over_torso']
