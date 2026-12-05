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
        w = math.tau*t
        # Gentle breathing from the hips; both soles remain planted. Do not
        # rotate the hands independently of their rigid instruments.
        y = 1.0*(1-math.cos(w))
        lean = .65*math.sin(w)
        semantic = {'y':y,'lean':lean,'head':-.55*math.sin(w),
                    'nf':B.g(body.rest_x('near')), 'ff':B.g(body.rest_x('far')),
                    'eye':'shut' if not back and i==10 else 'open',
                    'mouth':'closed'}
        for side in ('near','far'):
            k=side[0]
            ru=H.heading(body.J[side+'_shoulder'],body.J[side+'_elbow'])
            rl=H.heading(body.J[side+'_elbow'],body.J[side+'_wrist'])
            semantic[k+'u']=ru+lean+.45*math.sin(w)
            semantic[k+'e']=ru-rl+.7*math.sin(w)
            semantic[k+'w']=-90+lean
        channels=body.channels(semantic)
        channels.update({'tail_far':.65*math.sin(w), 'tail_near':-.65*math.sin(w),
                         'wig_queue':.9*math.sin(w-.3), 'prop.book':1., 'prop.quill':1.})
        return channels
    spec=H.humanoid_spec(name=name,svg_path=source,rig_path=B.RIG.with_name(name+'.rig.json'),
        view_label='GNU-ton Scholar - '+view.title(),scale=B.SCALE,
        svg_center_x=B.CX,svg_ground_y=B.GROUND,frame_size=(240,300),supersample=3,
        rows=[(row,16,100,True)],clips={row:idle},
        knee_bend=1.0 if back else -1.0,far_knee_bend=-1.0 if back else 1.0)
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
