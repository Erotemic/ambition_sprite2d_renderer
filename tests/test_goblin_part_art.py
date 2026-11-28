"""Check shared component art without generating entire sheets."""
import pytest
from ambition_sprite2d_renderer.targets.characters import _goblin_look as look


def test_muscle_contours_keep_joint_caps():
    plain=look.taper(12,2.7,1.9)
    for kind in ('upper_arm','forearm','thigh','shin'):
        pts=look.anatomy_segment(12,2.7,1.9,kind)
        assert pts[:7]==plain[:7]
        assert pts[9:16]==plain[7:]
        assert pts!=plain


@pytest.mark.parametrize('name', sorted(look.LOOKS))
def test_component_bank_renders_and_reuses_parts(name):
    painter=look.Painter(name)
    scale=2
    pal=painter.pal
    pieces=[painter.head(scale,False,0.,False,mouth) for mouth in (0.,.5,1.)]
    pieces += [painter.head(scale,True,0.,False,0.),painter.head(scale,False,1.,True,0.),painter.far_ear(scale)]
    pieces += [painter.torso(scale,t) for t in (-1.,0.,1.)]
    pieces += [painter.hand(scale,near) for near in (True,False)]
    pieces += [painter.foot(scale,near) for near in (True,False)]
    pieces += [painter.weapon(scale,item) for item in ('sword','dagger','hammer')]
    if 'pauldron' in painter.L['gear']:
        pieces.append(painter.pauldron(scale))
    for kind in ('upper_arm','forearm','thigh','shin'):
        args=(scale,12.,3.,2.,pal['skin'],pal['skin_sh'])
        ink,fill=painter.segment(*args,kind=kind)
        assert painter.segment(*args,kind=kind)[0][0] is ink[0]
        pieces += [ink,fill]
    for im,pivot in pieces:
        x,y,r,b=im.getchannel('A').getbbox()
        assert min(x,y,im.width-r,im.height-b)>0,(name,pivot,(x,y,r,b))
    assert painter.head(scale,False,0.,False,0.)[0] is pieces[0][0]
    assert pieces[0][0].tobytes()!=pieces[2][0].tobytes()


def test_head_profiles_keep_distinct_silhouettes():
    from PIL import Image
    # Distinct head profiles, independent of the palette or costume.
    masks = []
    for name in ('classic', 'raider', 'squat', 'brute', 'fretjaw'):
        p = look.Painter(name)
        g = p._head_geometry()
        assert max(x[0] for x in g['nose']) > g['eye'][0]
        assert min(x[0] for x in g['ear']) < min(x[0] for x in g['cran'])
        im = Image.new('L', (176, 176))
        from PIL import ImageDraw
        for part in ('cran', 'nose', 'ear'):
            ImageDraw.Draw(im).polygon([((x[0]+44)*2,(x[1]+44)*2) for x in look.smooth(g[part])],fill=255)
        masks.append(im.tobytes())
    assert len(set(masks)) == len(masks)


def test_eye_controls_are_independent_and_cache_only_heads():
    # Two variants of one look can be rendered in the same process.
    neutral = look.Painter('raider', eye_inset=.25, eye_socket_darkness=.5)
    darker = look.Painter('raider', eye_inset=.25, eye_socket_darkness=1.)
    deeper = look.Painter('raider', eye_inset=1., eye_socket_darkness=.5)
    g = neutral._head_geometry()
    assert neutral._eye_geometry(g) == darker._eye_geometry(g)
    assert deeper._eye_geometry(g) != neutral._eye_geometry(g)
    args = (3., False, 0., False, 0.)
    heads = [p.head(*args)[0] for p in (neutral, darker, deeper)]
    assert len({im.tobytes() for im in heads}) == 3
    # Darkness changes color, not the silhouette or position of the eye.
    assert heads[0].getchannel('A').tobytes() == heads[1].getchannel('A').tobytes()
    assert neutral.head(*args)[0] is heads[0]
    assert darker.head(*args)[0] is heads[1]
    assert deeper.head(*args)[0] is heads[2]
    assert neutral.torso(3., 0.)[0] is deeper.torso(3., 0.)[0]
    assert neutral.far_ear(3.)[0] is darker.far_ear(3.)[0]
    assert neutral.pal == darker.pal == deeper.pal


@pytest.mark.parametrize('target,archetype', [('goblin','raider'), ('goblin_enemy','raider'), ('goblin_heavy_enemy','brute')])
def test_eye_spec_overrides_reach_renderer(target, archetype):
    from ambition_sprite2d_renderer.registry import CharacterJob
    from ambition_sprite2d_renderer.targets.characters.goblin_side import SideGoblinGenerator, GoblinEnemyGenerator
    gen = SideGoblinGenerator() if target == 'goblin' else GoblinEnemyGenerator(target == 'goblin_heavy_enemy')
    data = dict(target=target, archetype=archetype, seed=11, held_item='hammer' if archetype=='brute' else 'sword')
    plain = gen.sample_spec(CharacterJob.from_dict(data))
    variant = gen.sample_spec(CharacterJob.from_dict(dict(data, spec={'eye_inset':.8, 'eye_socket_darkness':.9})))
    assert (variant.eye_inset, variant.eye_socket_darkness) == (.8, .9)
    # Neither the layout nor the joint positions depend on the eye settings.
    pose = gen.pose_for_animation('idle', 0, 8)
    assert gen._layout(plain, pose, 1.) == gen._layout(variant, pose, 1.)
    size = (176,176) if archetype=='brute' else (128,128)
    a = gen.render_animation_frame(plain,'idle',0,8,size=size,supersample=2)
    b = gen.render_animation_frame(variant,'idle',0,8,size=size,supersample=2)
    assert a.tobytes() != b.tobytes()


@pytest.mark.parametrize('value', [-.1, 1.1, float('nan'), True, 'dark'])
def test_eye_controls_reject_invalid_values(value):
    with pytest.raises(ValueError, match='eye_inset'):
        look.Painter('classic', eye_inset=value)
    with pytest.raises(ValueError, match='eye_socket_darkness'):
        look.Painter('classic', eye_socket_darkness=value)
