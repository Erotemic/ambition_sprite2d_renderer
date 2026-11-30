"""Bezoar's photo-reference art retains the house dog's rig contract."""
import numpy as np
import pytest
from ambition_sprite2d_renderer.targets.characters import _house_dog as dogs


def test_bezoar_hinge_and_resting_tongue():
    doc = dogs.doc('dog_bezoar')
    parts = {p['name']: p for p in doc.data['parts']}
    assert not {'rest_mouth', 'bark_mouth', 'parted_mouth'} & parts.keys()
    assert parts['jaw']['include'] == ['lower-jaw']
    assert parts['tongue']['include'] == ['tongue']
    assert parts['jaw']['z'] == parts['tongue']['z'] < parts['head']['z']
    scale = doc.data['svg_source']['scale']
    for row, _, _ in doc.rows():
        for t in np.linspace(0, 1, 25):
            world, params = doc.solve(row, float(t))
            for child, parent in [('jaw', 'head'), ('tongue', 'jaw')]:
                offset = [(x-y)*scale for x,y in zip(parts[child]['pivot'], parts[parent]['pivot'])]
                assert world[child].origin == pytest.approx(world[parent].to_world(offset))
                assert params.get(f'bone.{child}.scale_y', 1.) == 1.
            assert world['jaw'].angle-world['head'].angle == pytest.approx(params['jaw'])
            assert world['tongue'].angle == pytest.approx(world['jaw'].angle)
            assert 0 <= params['jaw'] <= 24.000001
    def pink(row,t):
        im = np.asarray(doc.render_at(row,t,scale=4))
        return np.sum(np.all(np.abs(im[...,:3].astype(int)-[217,141,147])<5,axis=-1)&(im[...,3]>240))
    assert pink('idle',0) == pink('bark',0) == pink('bark',1) == 0
    assert pink('bark',.5)>40 and pink('happy',.25)>5


def test_bezoar_seated_and_lying_paws():
    doc = dogs.doc('dog_bezoar')
    for row in ('sit_down','sit_idle','stand_up','petted'):
        for t in np.linspace(0,1,49):
            world,_ = doc.solve(row,float(t))
            for side in ('near','far'):
                for limb in ('hind','fore'):
                    assert world[f'{side}_{limb}_paw'].angle == pytest.approx(0.,abs=2e-4)
    for a,t,b,u in [('sit_down',1.,'sit_idle',0.),('sit_idle',0.,'stand_up',0.)]:
        wa,_=doc.solve(a,t);wb,_=doc.solve(b,u)
        for side in ('near','far'):
            for part in ('hind_lower','hind_paw','fore_paw'):
                k=f'{side}_{part}'
                assert wa[k].origin == pytest.approx(wb[k].origin)
                assert wa[k].angle == pytest.approx(wb[k].angle)


def test_bezoar_neck_and_collar_follow_head_hinge():
    doc = dogs.doc('dog_bezoar')
    parts = {p['name']: p for p in doc.parts}
    assert parts['neck']['bone'] == 'neck'
    assert parts['neck']['pivot'] == parts['head']['pivot']
    companion = __import__('json').loads(dogs.COMPANION_RIG_PATH.read_text())
    from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
    for row, _, _ in doc.rows():
        original = companion['clips'][row]
        for t in np.linspace(0, 1, 25):
            world, params = doc.solve(row, float(t))
            neck, head, body = (world[k] for k in ('neck', 'head', 'body'))
            angle = sample_channel_spec(original['channels'].get('head', {'const': 0.}),
                                        float(t), original.get('loop', False))
            assert head.origin == pytest.approx(neck.origin)
            assert neck.angle - body.angle == pytest.approx(.35*angle)
            assert head.angle - body.angle == pytest.approx(angle)


def test_bezoar_published_all_attachments(tmp_path):
    """Check the actual runtime tween/blend graph, not just authoring FK.

    Previously the petted transition separated a forepaw from its shin.
    Every solid attachment now retains its authored parent-local offset.
    """
    import math
    from PIL import Image
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
    from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
    from ambition_sprite2d_renderer.targets.characters import dog_bezoar
    dog_bezoar.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path/'dog_bezoar_parts.ron')
    doc = dogs.doc('dog_bezoar')
    parts = {p['name']: p for p in doc.parts}
    bones = {b['name']: b for b in doc.data['bones']}
    parents = {k: (bones[p['bone']]['parent'] if k == p['bone'] else p['bone'])
               for k,p in parts.items() if k != 'body'}
    assert fb.track_parents == parents
    assert not fb.baked_clips
    unit = doc.data['svg_source']['scale']

    def check(row, i, draws):
        by = {d.track: d for d in draws}
        for k,p in parents.items():
            if k not in by:
                continue
            a,b = by[k],by[p]
            c,s = math.cos(b.rotation),math.sin(b.rotation)
            x,y = a.at[0]-b.at[0],a.at[1]-b.at[1]
            expected = np.subtract(parts[k]['pivot'],parts[p]['pivot'])*unit
            assert (x*c+y*s,-x*s+y*c) == pytest.approx(expected, abs=.6), (row,i,k)
            assert a.scale == (1.,1.)
        im = Image.new('RGBA', fb.frame_size)
        fb.draw_frame(im,row,i,fb.feet,draws=draws)
        box = im.getchannel('A').getbbox()
        assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height

    for row, (_, frames) in fb.clips.items():
        for i in range(len(frames)):
            for t in (0., .25, .5, .75) if row in fb.tweens else (0.,):
                check(row,i,tween_draws(fb,row,i,t))
    # Clip blends go through the same parent graph, including a changing
    # eye texture and the large folded-leg transition.
    for a,ai,b,bi in [('idle',0,'petted',6), ('walk',2,'run',6),
                       ('sit_idle',2,'stand_up',2), ('idle',0,'bark',3)]:
        for t in (.25,.5,.75):
            draws = blend_draws(fb.clips[a][1][ai],fb.clips[b][1][bi],t,parents)
            check(b,bi,draws)
