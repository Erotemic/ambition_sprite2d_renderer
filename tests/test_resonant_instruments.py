"""Check the motion, attachment points, and published instrument frames."""
import math

import numpy as np
from PIL import Image, ImageFilter
import pytest

from ambition_sprite2d_renderer.authoring.sheet_build import clipped_frame_edges
from ambition_sprite2d_renderer.registry.discovery import load_module_targets
from ambition_sprite2d_renderer.targets.props import resonant_instruments as r
from ambition_sprite2d_renderer.yaml_io import safe_load


def _same(a,b):
    a,b=np.asarray(a),np.asarray(b)
    assert np.array_equal(a[...,3],b[...,3])
    assert np.array_equal(a[a[...,3]>0],b[b[...,3]>0])


def test_discovery():
    assert {t.name for t in load_module_targets('props','resonant_instruments')} == set(r.INSTRUMENTS)


@pytest.mark.parametrize('name',r.INSTRUMENTS)
def test_publish(name,tmp_path):
    spec=r.INSTRUMENTS[name]
    r.render(name,tmp_path)
    meta=safe_load((tmp_path/f'{name}_spritesheet.yaml').read_text())
    assert (meta['frame_width'],meta['frame_height'])==spec.size
    atlas=Image.open(tmp_path/meta['image']).convert('RGBA')
    for row,(animation,n,ms) in zip(meta['rows'],spec.rows,strict=True):
        assert (row['animation'],len(row['rects']),row['duration_ms'])==(animation,n,ms)
        for i,rect in enumerate(row['rects']):
            source=spec.draw(animation,i,n)
            assert source.getbbox()
            assert not clipped_frame_edges(source)
            a=np.asarray(source.getchannel('A'))
            assert not a[[0,-1],:].any() and not a[:,[0,-1]].any(), (name,animation,i)
            assert rect['anchors']=={k:{'x':round(x,2),'y':round(y,2)}
                                   for k,(x,y) in spec.anchors(animation,i,n).items()}
            x,y,w,h=(rect[k] for k in ('x','y','w','h'))
            restored=Image.new('RGBA',spec.size)
            restored.paste(atlas.crop((x,y,x+w,y+h)),tuple(rect.get('off',(0,0))))
            _same(restored,source)
        if animation=='ring':
            _same(spec.draw('idle',0,1),spec.draw('ring',0,n))
            _same(spec.draw('idle',0,1),spec.draw('ring',n-1,n))
            assert row['looping'] is False


def test_bell_pivots_and_damping():
    peak=0.
    last=0.
    relative=[]
    for p in np.linspace(0,1,101):
        bell,clapper=r.bell_pose(p),r.clapper_pose(p)
        assert bell.origin==r.PIVOT
        assert math.dist(clapper.origin,bell.point((0,28)))<1e-9
        assert math.dist(clapper.point((0,88)),clapper.origin)==pytest.approx(88)
        assert math.dist(bell.point((0,113)),r.PIVOT)==pytest.approx(113)
        relative.append(clapper.angle-bell.angle)
        if p<.35: peak=max(peak,abs(bell.angle))
        if p>.65: last=max(last,abs(bell.angle))
    assert peak>math.radians(10) and last<peak/3
    assert min(relative)<-.15 and max(relative)>.15


def test_gong_fixed_hooks_and_moving_eyes():
    spec=r.INSTRUMENTS['temple_gong']
    n=spec.rows[1][1]
    points=[spec.anchors('ring',i,n) for i in range(n)]
    assert all(p['mount_left']==r.GONG_HOOKS[0] and p['mount_right']==r.GONG_HOOKS[1] for p in points)
    assert max(p['contact'][0] for p in points)-min(p['contact'][0] for p in points)>6
    for i,p in enumerate(points):
        pose=r.gong_pose(r.progress('ring',i,n))
        assert math.dist(p['eye_left'],p['eye_right'])==pytest.approx(70*pose.sx)
        assert math.dist(p['contact'],(104,36))==pytest.approx(80)


@pytest.mark.parametrize('kind,base,stand,assembly',[
    ('bell','suspended_bell','bell_stand','bell_with_stand'),
    ('cerebellum','cerebellum_bell','bell_stand','cerebellum_bell_with_stand'),
    ('gong','temple_gong','gong_stand','gong_with_stand'),
])
def test_separate_parts_align(kind,base,stand,assembly):
    a,b,c=(r.INSTRUMENTS[name] for name in (base,stand,assembly))
    assert a.size==b.size==c.size
    for key,point in b.anchors('idle',0,1).items():
        assert a.anchors('idle',0,1)[key]==point==c.anchors('idle',0,1)[key]
    n=a.rows[1][1]
    for i in (0,n//4,n//2,n-1):
        moving=a.draw('ring',i,n)
        frame=b.draw('idle',0,1)
        result=c.draw('ring',i,n)
        # Compare solid pixels outside the other part's resampling footprint.
        x,y,z=map(np.asarray,(moving,frame,result))
        solid=(x[...,3]==255)&(np.asarray(frame.getchannel('A').filter(ImageFilter.MaxFilter(9)))==0)
        assert np.array_equal(x[solid],z[solid])
        solid=(y[...,3]==255)&(np.asarray(moving.getchannel('A').filter(ImageFilter.MaxFilter(9)))==0)
        assert np.array_equal(y[solid],z[solid])


def test_cerebellum_reuses_bell_motion_and_is_distinct():
    ordinary=r.INSTRUMENTS['suspended_bell']
    variant=r.INSTRUMENTS['cerebellum_bell']
    assert ordinary.rows==variant.rows and ordinary.size==variant.size
    n=variant.rows[1][1]
    for i in range(n):
        brain=variant.anchors('ring',i,n)
        standard=ordinary.anchors('ring',i,n)
        for name in ('origin','pivot','foot'):
            assert brain[name]==standard[name]
        t=r.progress('ring',i,n)
        pose=r.brain_bell_pose(t)
        cp=r.brain_clapper_pose(t)
        assert brain['mouth']==pose.point((0,r._BRAIN_MOUTH_Y))
        assert brain['clapper']==cp.point((0,r._BRAIN_CLAPPER_LENGTH))
        assert brain['contact']==pose.point((0,89))
    assert variant.draw('idle',0,1).tobytes()!=ordinary.draw('idle',0,1).tobytes()
    # The cerebrum widens beyond the ordinary bell's waist.
    assert max(x for x,y in r._CEREBELLUM_CONTOUR if 25<y<80)>50
    assert min(x for x,y in r._CEREBELLUM_CONTOUR if 25<y<80)<-50
    # The tissue pedicle connects the moving shell to its existing yoke.
    img=variant.draw('idle',0,1).getchannel('A')
    assert all(img.getpixel((104,y))>=128 for y in range(37,36+105))


def test_brain_bell_has_continuous_cortex_and_asymmetric_posterior_lobule():
    # A single broad upper dome, rather than two dangling hemispheres.
    shell=r._cerebellum_shell_image().resize(r.SIZE,Image.Resampling.LANCZOS)
    mask=np.asarray(shell.getchannel('A'))>=128
    px,py=map(int,r.PIVOT)
    for dy in (24,29,34,44,54,64,74,84):
        xs=np.flatnonzero(mask[py+dy])
        assert xs[0]<px<xs[-1]
        assert mask[py+dy,xs[0]:xs[-1]+1].all()
    # The posterior bulge is asymmetric, but no lobe or stem dangles below
    # the shared mouth plane.
    assert not mask[py+int(r._BRAIN_MOUTH_Y)+2:].any()
    assert not np.array_equal(mask,np.fliplr(mask))


def test_cerebral_sulci_follow_curves_instead_of_periodic_bands():
    # The sculpted central sulcus follows the authored non-periodic curve.
    x,y=r._local(r.Canvas(r.SIZE,super_scale=r.SUPER),r.Pose(r.PIVOT))
    width,depth,knots=r._CEREBRAL_SULCI[0]
    field=r._sulcus_field(x,y,knots,width)
    for a,b in knots:
        ix=int((r.PIVOT[0]+a)*r.SUPER)
        iy=int((r.PIVOT[1]+b)*r.SUPER)
        assert field[iy,ix]>.94
    assert field[int((r.PIVOT[1]+49)*r.SUPER),int((r.PIVOT[0]+30)*r.SUPER)]<.01
    assert len(r._CEREBRAL_SULCI)>=18


def test_brain_bell_tissue_ends_at_the_mouth_and_cavity_is_clear():
    pose=r.Pose(r.PIVOT)
    x,y=r._local(r.Canvas(r.SIZE,super_scale=r.SUPER),pose)
    rx,ry=r._CEREBELLUM_MOUTH_RX,r._CEREBELLUM_MOUTH_RY
    cy=r._BRAIN_MOUTH_Y
    tissue=np.asarray(r._cerebellum_shell_image().getchannel('A'))
    back,front=r._brain_bell_layers()
    back_alpha=np.asarray(back.getchannel('A'))
    front_alpha=np.asarray(front.getchannel('A'))
    # The inside of the opening has a bronze back wall, not tissue or
    # front-rim pixels. Leave a small rasterization allowance at the edge.
    interior=(x/(rx-5))**2+((y-cy)/(ry-4.5))**2<1
    assert interior.sum()>12000
    assert not np.any(tissue[interior])
    assert not np.any(front_alpha[interior])
    assert np.all(back_alpha[interior]==255)
    # Tissue reaches the lip continuously across the opening's breadth.
    for xx in np.linspace(-.9*rx,.9*rx,37):
        edge=cy-ry*math.sqrt(1-(xx/rx)**2)
        ix=int((r.PIVOT[0]+xx)*r.SUPER)
        iy=int((r.PIVOT[1]+edge-2)*r.SUPER)
        assert tissue[iy,ix]>=128


def test_brain_bell_clapper_clears_near_lip_throughout_swing():
    x,y=r._local(r.Canvas(r.SIZE,super_scale=r.SUPER),r.Pose(r.PIVOT))
    _,front=r._brain_bell_layers()
    front_alpha=np.asarray(front.getchannel('A'))
    radius=r._BRAIN_CLAPPER_RADIUS
    n=r.BELL_ROWS[1][1]
    # Sample between authored frames too, not just the visible extremes.
    for t in np.linspace(0,1,4*n+1):
        pose=r.brain_bell_pose(t)
        cp=r.brain_clapper_pose(t)
        center=pose.coordinates(*cp.point((0,r._BRAIN_CLAPPER_LENGTH)))
        cx,cy=center
        assert abs(cx)+radius<r._CEREBELLUM_MOUTH_RX-3.4
        # A circle represents the projected clapper ball. It must remain
        # entirely in front of the near edge, never inside the tissue layer.
        disk=(x-cx)**2+(y-cy)**2 <= (radius+.6)**2
        assert not front_alpha[disk].any(), (t,center)
        assert math.dist(cp.origin,pose.point((0,28)))<1e-9


def test_brain_bell_clears_stand_below_mount():
    a=r.INSTRUMENTS['cerebellum_bell']
    stand=np.asarray(r.INSTRUMENTS['bell_stand'].draw('idle',0,1).getchannel('A'))>=128
    n=a.rows[1][1]
    for i in range(n):
        shell=np.asarray(a.draw('ring',i,n).getchannel('A'))>=128
        # The bearing and moving saddle intentionally share a mount.
        assert not np.any(shell[54:] & stand[54:]),i
