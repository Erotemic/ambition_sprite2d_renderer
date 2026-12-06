#!/usr/bin/env python3
"""Refresh the max-power Oiler SVG and rig documents from shared Oiler authoring.

Run from the sprite-renderer root with `uv run python scripts/build_oiler_buff_rig.py`.
The canonical normal Oiler is never modified.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from build_oiler_rig import VIEWS, seed_clips, _set_face, _with_visibility
from oiler_fighter_vocabulary import PLANT
from ambition_sprite2d_renderer.authoring.humanoid_svg_rig import build_humanoid_view_document
from ambition_sprite2d_renderer.authoring.rig_clip_keys import rest, rest_pitch, const, expr, shot
from svg_art import oiler_buff_art as art

ROOT = Path(__file__).resolve().parents[1]
RIG_DIR = ROOT / 'ambition_sprite2d_renderer/targets/characters/rigged/oiler_buff'


def neutral(doc):
    """Heavy breathing with fists held out from the body, not the apron gesture."""
    channels = _with_visibility({
        'root_y': expr('-0.45*sin(tau*t)'),
        'torso': expr('0.45*sin(tau*t)'),
        'head': expr('-0.35*sin(tau*t)'),
    })
    for side in ('near','far'):
        prefix=f'{side}_hand'
        x,y=rest(doc,prefix,'x'),rest(doc,prefix,'y')
        channels[f'{prefix}_x']=expr(f'{x:.5f} + 0.3*sin(tau*t)')
        channels[f'{prefix}_y']=expr(f'{y:.5f} - 0.5*sin(tau*t)')
        channels[f'{prefix}_pitch']=const(rest_pitch(doc,prefix))
    _set_face(channels,'knowing')
    return {'loop':True,'frames':8,'duration_ms':120,'channels':channels}


def power_pose(doc):
    """The final form's roar/flex; used after the game changes body form.

    This is not an engine transform or fabric-debris effect. It is a clip on
    the expanded body. The normal form's existing animations remain intact.
    """
    # Square the chest to camera and drive both wrists above the shoulder.
    ch=_with_visibility({'root_y':shot([1.8,2.2,-0.4,-0.4,0,0]),
        'torso':shot([1,0,0,0,0,0]),'head':shot([4,6,-5,-5,-1,0])})
    for side,sgn in [('near',-1),('far',1)]:
        name=f'{side}_hand'; x,y=rest(doc,name,'x'),rest(doc,name,'y');p=rest_pitch(doc,name)
        ch[f'{name}_x']=shot([x+sgn*1,x+sgn*7,sgn*32,sgn*32,x+sgn*4,x])
        ch[f'{name}_y']=shot([y-6,y-15,-87,-87,y-11,y])
        ch[f'{name}_pitch']=shot([p,p-30*sgn,-90,-90,p-15*sgn,p])
        ch[f'{name}_bend']=shot([sgn,sgn,-sgn,-sgn,sgn,sgn],ease='linear')
    _set_face(ch,'stern')
    ch['talk_vis']=shot([0,0,1,1,0,0],ease='linear')
    return {'loop':False,'frames':6,'duration_ms':90,'channels':ch}


def main():
    source=art.make_svg();RIG_DIR.mkdir(parents=True,exist_ok=True)
    for name,normal in VIEWS.items():
        # Keep the normal Oiler frame/pose coordinate system, with expanded
        # proportions. Runtime catalog owns actual world standing height.
        spec=replace(normal, target_height=105.0, collision_scale=1.72)
        doc=build_humanoid_view_document(source,RIG_DIR,spec)
        doc['name']=normal.name+'_buff'
        doc['clips']=seed_clips(name,doc)
        base=name.removesuffix('_left')
        if base=='side':doc['frame']['plant']=dict(PLANT)
        if base=='three_quarter':doc['clips']['idle']=neutral(doc)
        if base=='front':doc['clips']['power_up']=power_pose(doc)
        # Use the widened neutral rest on all five turnaround views. No old
        # apron-hand pose, or narrower stance inherited from normal Oiler.
        doc['clips']['turnaround']={'loop':False,'frames':1,'duration_ms':44,
            'channels':_set_face(_with_visibility({}),'knowing')}
        path=RIG_DIR/(normal.name+'.rig.json')
        path.write_text(json.dumps(doc,indent=1)+'\n')
        print(path.name, len(doc['parts']), 'parts',len(doc['clips']),'clips',flush=True)

if __name__=='__main__':main()
