"""Nautilus is a reusable chargen species, not a separate actor generator."""
import math

from PIL import ImageChops

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen import species
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, VISEMES, face_channels, mouth_part, eyes_part
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.nautilus import aperture, tentacle_axes, _hood_point
from ambition_sprite2d_renderer.chargen.rig import draw_views, character_svg, view_document
from ambition_sprite2d_renderer.chargen.sheets import render_view


def example():
    return S.generate('average_male',4,{'head':{'species':'nautilus'},
        'hair':{'style':'bald'},'outfit':{'hat':'none','accessories':[]}})


def test_species_registration_and_spec_roundtrip():
    assert S.SPECIES == species.SPECIES
    assert 'nautilus' in S.SPECIES
    for base in ('average_male','slim_female','heavy_male'):
        s=S.generate(base,4,{'head':{'species':'nautilus'}})
        assert s.palette.skin in species.COATS['nautilus']
        assert S.validate(s)==[]
        assert S.CharacterSpec.from_json(s.to_json())==s
        assert build(s).model.ears=='none'
        assert build(s).model.hair=='none'


def test_oral_crown_is_bilateral_and_attached():
    fig=build(example())
    axes=list(tentacle_axes(fig,EMOTIONS['neutral']))
    assert len(axes)==19
    for ring,u,pts in axes:
        f=(.735 if ring==0 else .84)+(.042 if ring==0 else -.018)*abs(u)
        a=u*(71 if ring==0 else 46)
        # Roots belong to the soft animal, not the shell's aperture mask.
        assert math.dist(pts[0],fig.head.point(a,fig.fy(f),.025*fig.hh))<1e-8
        assert pts[-1][2] > pts[0][2]
        other=next(q for r,v,q in axes if r==ring and abs(u+v)<1e-7)
        for (x,y,z),(X,Y,Z) in zip(pts,other):
            assert math.isclose(x,-X,abs_tol=1e-8)
            assert math.isclose(y,Y,abs_tol=1e-8)
            assert math.isclose(z,Z,abs_tol=1e-8)


def test_directional_rig_and_expression_channels(tmp_path):
    s=example(); fig,views=draw_views(s)
    path=tmp_path/'nautilus.svg'
    path.write_text(character_svg(s,drawn=(fig,views)))
    assert len(views)==5
    for dv in views:
        parts={p.name:p for p in dv.parts}
        assert parts['head'].bone=='head'
        if dv.view.c >= -.01:
            for emotion in EMOTIONS:
                for vis in VISEMES:
                    name=mouth_part(emotion,vis)
                    assert parts[name].opacity==name+'_vis'
        if dv.view.c >= -.01:
            for emotion in EMOTIONS:
                name=eyes_part(emotion)
                assert parts[name].opacity==name+'_vis'
            assert parts['face_blink'].opacity=='face_blink_vis'
        doc=view_document(s,fig,dv,path,tmp_path)
        assert any(p['name']=='head' for p in doc['parts'])
    assert not any(p.name.startswith('face_mouth') for p in views[-1].parts)


def test_viseme_and_blink_render_differently():
    s=example(); view=VIEW_BY_KEY['front_3q']
    a=render_view(s,view,px_per_cm=1.2)
    b=render_view(s,view,px_per_cm=1.2,state=face_channels('surprised','o'))
    c=render_view(s,view,px_per_cm=1.2,state=face_channels('neutral',blink=1.0))
    for im in (a,b,c):
        box=im.getchannel('A').getbbox()
        assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
    assert ImageChops.difference(a,b).getbbox(alpha_only=False) is not None
    assert ImageChops.difference(a,c).getbbox(alpha_only=False) is not None


def test_shell_whorl_and_separate_animal_geometry():
    fig=build(example()); h=fig.hh
    assert fig.skull.top < fig.head.top
    assert fig.skull.bottom > fig.head.bottom
    def front(f): return fig.skull.point(0,fig.fy(f))[2]
    # The indentation and lower return are physical silhouette features.
    assert front(.30)-front(.435) > .20*h
    assert front(.755)-front(.435) > .20*h
    assert fig.skull.point(180,fig.fy(.50))[2] < -.85*h
    assert fig.head.point(0,fig.fy(.65))[2] > front(.65)+.15*h
    assert aperture(0,.50)>0 and aperture(90,.50)<0
    # Hood lip projects forward of its rear attachment; its ridge is above
    # the side lobes and the two lobes share symmetric spatial coordinates.
    assert _hood_point(fig,0,1)[2]-_hood_point(fig,0,0)[2] > .5*h
    for t in (0.,.25,.5,.75,1.):
        a,b=_hood_point(fig,-.75,t),_hood_point(fig,.75,t)
        assert math.isclose(a[0],-b[0]) and a[1:]==b[1:]
        assert _hood_point(fig,0,t)[1]<b[1]
