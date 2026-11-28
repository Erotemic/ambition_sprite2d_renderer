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
