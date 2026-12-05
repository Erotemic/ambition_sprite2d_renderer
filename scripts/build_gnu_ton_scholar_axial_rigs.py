#!/usr/bin/env python3
"""Build front/rear idle views alongside the existing scholar rig.

No combat rows are resampled or rewritten. The axial views use the same
bone topology, scale, baseline and named hand attachments as the 3/4 rig.
The renderer selects these documents only for idle_front / idle_back.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_gnu_ton_scholar_villain_rig as B
from ambition_sprite2d_renderer.rigbuild import creature_rig as CR
from ambition_sprite2d_renderer.rigbuild import humanoid as H
from gnu_ton_scholar_actor import actor_metadata


def make_spec(view: str):
    if view not in ('front','back'):
        raise ValueError(view)
    back = view == 'back'
    source = B.ART.with_name(f'gnu_ton_scholar_{view}.svg')
    body = H.Body.from_svg(source,B.CX,B.GROUND)
    row = f'idle_{view}'
    name = f'gnu_ton_scholar_{view}'
    def idle(i,n,t):
        # The axial stance is a planted hold, not a mini squat. Even a
        # one-unit pelvis bob produces a large knee-angle swing close to
        # full extension. Keep the entire coat/limb/prop assembly still;
        # a deliberate small head nod and blink supply the idle acting.
        w = math.tau*t
        semantic = {'head': 1.8 * (1.0 - math.cos(w)) / 2.0,
                    'nf':B.g(body.rest_x('near')), 'ff':B.g(body.rest_x('far')),
                    'eye':'shut' if not back and i==10 else 'open',
                    'mouth':'closed'}
        channels=body.channels(semantic)
        channels.update({'tail_far':0., 'tail_near':0., 'wig_queue':0.,
                         'prop.book':1., 'prop.quill':1.})
        return channels
    spec=H.humanoid_spec(name=name,svg_path=source,rig_path=B.RIG.with_name(name+'.rig.json'),
        view_label='GNU-ton Scholar - '+view.title(),scale=B.SCALE,
        svg_center_x=B.CX,svg_ground_y=B.GROUND,frame_size=(240,300),supersample=3,
        rows=[(row,16,100,True)],clips={row:idle},
        knee_bend=-1.0 if back else 1.0,far_knee_bend=1.0 if back else -1.0)
    return replace(spec,skeleton=B.skeleton,
                   angle_channels=spec.angle_channels|frozenset({'tail_far','tail_near','wig_queue'}))


def build(view):
    spec=make_spec(view)
    doc=CR.build(spec)
    doc['actor_metadata']=actor_metadata(doc['clips'])
    for clip in doc['clips'].values():
        for name in ('eye.open','eye.shut'):
            channel=clip['channels'].get(name,{})
            if 'keys' in channel:
                channel['keys']=[[t,v,'hold'] for t,v in channel['keys']]
    spec.rig_path.write_text(CR.compact_keys(json.dumps(doc,indent=1))+'\n',encoding='utf8')
    CR.install_svg_catalog(spec)
    print('wrote',spec.rig_path.relative_to(ROOT))
    return spec


if __name__=='__main__':
    for v in ('front','back'):
        build(v)
