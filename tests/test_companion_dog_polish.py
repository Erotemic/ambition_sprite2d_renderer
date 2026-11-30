"""The companion dog's rig preserves solid attachments and a single rigid jaw."""
import math
import numpy as np
import pytest
from PIL import Image
from ambition_sprite2d_renderer.targets.characters import _house_dog as dogs
from ambition_sprite2d_renderer.targets.characters import companion_dog
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws


def test_companion_mouth_and_neck():
    doc = dogs.doc('companion_dog')
    parts = {p['name']:p for p in doc.parts}
    assert not {'rest_mouth','bark_mouth','parted_mouth'} & parts.keys()
    assert parts['neck']['bone'] == 'neck'
    assert parts['neck']['pivot'] == parts['head']['pivot']
    assert parts['jaw']['z'] == parts['tongue']['z'] < parts['head']['z']
    unit = doc.data['svg_source']['scale']
    for row, _, _ in doc.rows():
        for t in np.linspace(0,1,25):
            world, params = doc.solve(row,float(t))
            assert world['head'].origin == pytest.approx(world['neck'].origin)
            for child,parent in [('jaw','head'),('tongue','jaw')]:
                offset = np.subtract(parts[child]['pivot'],parts[parent]['pivot'])*unit
                assert world[child].origin == pytest.approx(world[parent].to_world(offset))
                assert params.get(f'bone.{child}.scale_y',1.) == 1.
            assert world['jaw'].angle-world['head'].angle == pytest.approx(params['jaw'])
            assert world['tongue'].angle == pytest.approx(world['jaw'].angle)
    def pink(row,t):
        im = np.asarray(doc.render_at(row,t,scale=4))
        return np.sum(np.all(np.abs(im[...,:3].astype(int)-[217,141,147])<5,axis=-1)&(im[...,3]>240))
    assert pink('idle',0) == pink('bark',0) == pink('bark',1) == 0
    assert pink('bark',.5)>20


def test_companion_paws_stay_flat():
    doc=dogs.doc('companion_dog')
    for row in ('sit_down','sit_idle','stand_up','petted'):
        for t in np.linspace(0,1,49):
            world,_=doc.solve(row,float(t))
            for side in ('near','far'):
                for limb in ('hind','fore'):
                    assert world[f'{side}_{limb}_paw'].angle == pytest.approx(0.,abs=2e-4)
                if row!='petted':
                    # Front and rear soles occupy the same plane up to the
                    # stylized front/back offset and interpolation tolerance.
                    assert abs(world[f'{side}_hind_paw'].origin[1]-world[f'{side}_fore_paw'].origin[1])<2.6


def test_companion_runtime_hierarchy(tmp_path):
    companion_dog.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'companion_dog_parts.ron')
    doc=dogs.doc('companion_dog');parts={p['name']:p for p in doc.parts};bones={b['name']:b for b in doc.data['bones']}
    parents={k: (bones[p['bone']]['parent'] if k==p['bone'] else p['bone']) for k,p in parts.items() if k!='body'}
    assert fb.track_parents == parents
    assert not fb.baked_clips
    unit=doc.data['svg_source']['scale']
    def check(row,i,draws):
        by={d.track:d for d in draws}
        for k,p in parents.items():
            if k not in by:continue
            a,b=by[k],by[p];c,s=math.cos(b.rotation),math.sin(b.rotation)
            x,y=a.at[0]-b.at[0],a.at[1]-b.at[1]
            expected=np.subtract(parts[k]['pivot'],parts[p]['pivot'])*unit
            assert (x*c+y*s,-x*s+y*c)==pytest.approx(expected,abs=.6),(row,i,k)
        im=Image.new('RGBA',fb.frame_size);fb.draw_frame(im,row,i,fb.feet,draws=draws)
        box=im.getchannel('A').getbbox()
        assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
    for row,(_,frames) in fb.clips.items():
        for i in range(len(frames)):
            for t in (0.,.25,.5,.75) if row in fb.tweens else (0.,):
                check(row,i,tween_draws(fb,row,i,t))
    for a,ai,b,bi in [('idle',0,'petted',6),('walk',2,'run',6),('sit_idle',2,'stand_up',2),('idle',0,'bark',3)]:
        for t in (.25,.5,.75):
            check(b,bi,blend_draws(fb.clips[a][1][ai],fb.clips[b][1][bi],t,parents))


def test_companion_shared_template_round_trip():
    """Companion-specific head attachments must not leak into the other rigs."""
    import copy
    import json
    from scripts import build_house_dog_rigs as builder

    source = json.loads(dogs.COMPANION_RIG_PATH.read_text())
    base = builder.shared_template(source)
    assert base['clips'] == source['clips']
    for name, view in builder.DOGS.items():
        sides = [(False, f'{name}_side', view)]
        if name in dogs.LEFT_SIDE:
            sides.append((True, dogs.LEFT_SIDE[name], builder.LEFT_VIEWS[name]))
        for left, svg_name, label in sides:
            doc = copy.deepcopy(base)
            doc['name'] = name
            doc['svg_source']['path'] = f'../../../../data/characters/{name}/{svg_name}.svg'
            doc['svg_source']['view'] = label
            doc['clips'] = {}
            builder.fit_legs(doc, dogs.LEG_SCALE[name])
            builder.give_a_mouth_at_rest(doc)
            builder.fit_neck(doc)
            if name in dogs.LEFT_SIDE:
                doc['frame']['width'] = 176
                doc['frame']['center_x'] = 88
            assert doc == json.loads(dogs.rig_path(name, left).read_text()), name
