#!/usr/bin/env python3
"""Refresh the max-power Oiler SVG and rig documents from shared Oiler authoring.

Run from the sprite-renderer root with `uv run python scripts/build_oiler_buff_rig.py`.
The canonical normal Oiler is never modified. The side documents take the
brawler's attack rows (`oiler_buff_brawler.py`) over the caster's.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from build_oiler_rig import VIEWS, seed_clips, _set_face, _with_visibility
from oiler_fighter_vocabulary import PLANT
from oiler_buff_brawler import brawler_clips
from ambition_sprite2d_renderer.targets.characters import oiler_buff as target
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


def _side_land(doc, hard: bool) -> dict:
    """Heavy landing with abdominal compression instead of a belt hinge.

    Keep the upper torso proud while lowering the body and tucking the head
    only modestly. The arms absorb impact but do not arc wildly upward.
    """
    frames = 4 if hard else 3
    duration = 90 if hard else 70
    root_seq = [14.0, 16.0, 9.0, 3.0] if hard else [5.0, 2.5, 0.0]
    torso_seq = [15.0, 18.0, 11.0, 4.0] if hard else [6.0, 3.0, 0.0]
    head_seq = [-6.0, -5.0, -2.0, 0.0] if hard else [-2.0, -1.0, 0.0]
    near_x = [31.0, 27.0, 16.0, 5.0] if hard else [11.0, 5.0, -2.0]
    near_y = [-33.0, -28.0, -33.0, -37.0] if hard else [-37.0, -38.0, -40.0]
    far_x = [28.0, 25.0, 15.0, 6.0] if hard else [10.0, 5.0, 1.0]
    far_y = [-28.0, -24.0, -30.0, -36.0] if hard else [-35.0, -37.0, -40.0]
    near_p = [24.0, 36.0, 52.0, 64.0] if hard else [50.0, 60.0, 70.0]
    far_p = [35.0, 47.0, 58.0, 66.0] if hard else [58.0, 64.0, 68.0]
    ch = _with_visibility({
        'root_y': shot(root_seq),
        'torso': shot(torso_seq),
        'head': shot(head_seq),
        'near_hand_x': shot(near_x),
        'near_hand_y': shot(near_y),
        'far_hand_x': shot(far_x),
        'far_hand_y': shot(far_y),
        'near_hand_pitch': shot(near_p),
        'far_hand_pitch': shot(far_p),
    })
    _set_face(ch, 'stern')
    return {'loop': False, 'frames': frames, 'duration_ms': duration, 'channels': ch}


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
        if base=='side':
            doc['clips']['land_light'] = _side_land(doc, hard=False)
            doc['clips']['land_hard'] = _side_land(doc, hard=True)
            frames={name:count for name,count,_ms in target.BASE_ROWS}
            ms={name:row_ms for name,_count,row_ms in target.BASE_ROWS}
            clips,faces,plants=brawler_clips(doc,frames,ms)
            for name,clip in clips.items():
                _set_face(clip['channels'],faces[name])
            doc['clips'].update(clips)
            doc['frame']['plant'].update(plants)
        if base in ('three_quarter','front'):
            # The frames of a brawler row that turn him to this view.
            frames={name:count for name,count,_ms in target.BASE_ROWS}
            ms={name:row_ms for name,_count,row_ms in target.BASE_ROWS}
            clips,faces,plants=brawler_clips(doc,frames,ms,view=base)
            for name,clip in clips.items():
                _set_face(clip['channels'],faces[name])
            doc['clips'].update(clips)
            doc['frame'].setdefault('plant',{}).update(plants)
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
