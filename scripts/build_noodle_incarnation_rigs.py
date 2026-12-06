#!/usr/bin/env python3
"""Generate the Holy Ghost and Zeus incarnations from authored SVG geometry."""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/svg_art'))
import noodle_incarnations_art as A
from build_son_of_noodle_rigs import clip, expr, keys, step

RIGS=ROOT/'ambition_sprite2d_renderer/targets/characters/rigged'
DATA=ROOT/'ambition_sprite2d_renderer/data/characters'


def ghost_motion(view):
    si=math.sin(math.radians(A.A.VIEWS[view])); direction=1 if si>=0 else -1
    def drift(rate=1.,amplitude=1.):
        # Phase offsets keep the loose strands moving independently. All
        # loops close exactly at the cycle boundary.
        channels={'root_y':expr(f'{-12*amplitude}*sin(tau*t)'),
                  'root_x':expr(f'{5*direction*amplitude}*sin(tau*t+.4)'),
                  'head':expr(f'{2.5*amplitude}*sin(tau*t+.8)'),
                  'halo':expr('2*sin(tau*t-.6)'), 'aura':expr('3*sin(tau*t)')}
        for i in range(18):
            channels[f'strand_{i:02}']=expr(f'{amplitude*(4+i%4)*rate:.3f}*sin(tau*t+{i*.47:.3f})')
        for side,sign in [('left',-1),('right',1)]:
            for j in range(3):channels[f'{side}_curl_{j}']=expr(f'{sign*(4+j*2)*amplitude*rate}*sin(tau*t+{.9*j+sign*.7})')
        for j in range(4):channels[f'mote_{j}']=expr(f'{4+2*j}*sin(tau*t+{j*.9})')
        return channels
    idle=drift();idle.update(eyes_open=step((0,1),(.74,1),(.79,0),(.87,1),(1,1)),
        eyes_blink=step((0,0),(.74,0),(.79,1),(.87,0),(1,0)),aura_power={'const':.10},motes={'const':.2})
    rows={'idle':clip(16,100,idle,True)}
    if view not in ('three_quarter','left_three_quarter'):return rows
    glide=drift(1.3,1.2);glide['head']=expr(f'{direction*7}+2*sin(tau*t)')
    for i in range(18):glide[f'strand_{i:02}']=expr(f'{direction*9}+{5+i%4}*sin(tau*t+{i*.47:.3f})')
    rows['glide']=clip(14,85,glide,True)
    talk=drift(.65,.7);talk.update(mouth_closed=step((0,1),(.14,0),(.35,1),(.53,0),(.72,1),(.85,0),(1,1)),
         mouth_open=step((0,0),(.14,1),(.35,0),(.53,1),(.72,0),(.85,1),(1,0)))
    rows['talk']=clip(14,100,talk,True)
    manifest=drift(1.65,1.6);manifest.update(root_y=keys((0,32),(.52,-30),(1,0)),aura_power=keys((0,0),(.4,1),(.76,.8),(1,.10)),
          motes=keys((0,0),(.35,1),(.8,.7),(1,.2)))
    rows['manifest']=clip(16,95,manifest)
    pulse=drift(1.8,1.2);pulse.update(root_y=keys((0,0),(.44,-22),(1,0)),aura_power=keys((0,.1),(.28,.25),(.52,1),(1,.1)),
             motes=keys((0,.2),(.52,1),(1,.2)),pulse_power=keys((0,0),(.28,0),(.52,1),(.82,.25),(1,0)),mouth_closed=step((0,1),(.35,0),(.8,1)),mouth_open=step((0,0),(.35,1),(.8,0)))
    for i in range(18):pulse[f'strand_{i:02}']=keys((0,0),(.52,(i%9-4)*-7),(1,0))
    rows['spirit_pulse']=clip(14,75,pulse)
    hurt=drift(.6,.65);hurt.update(head=keys((0,0),(.35,-12*direction),(1,0)),eyes_open=step((0,1),(.16,0),(.8,1)),
          eyes_concerned=step((0,0),(.16,1),(.8,0)))
    rows['hurt']=clip(8,90,hurt)
    # Ghost disperses as strands, not a humanoid falling over. Opacity is
    # animated independently of the eye shape to keep a single visible face.
    death=drift(1.,1.);death.update(root_y=keys((0,0),(.45,-38),(1,-67)),aura_power=keys((0,.10),(.38,1),(1,0)),
               motes=keys((0,.2),(.6,1),(1,0)),ghost_opacity=keys((0,1),(.3,1),(1,0)),
               eyes_open={'const':0},eyes_concerned={'const':1})
    for i in range(18): death[f'strand_{i:02}']=keys((0,0),(.45,-(i%9-4)*8),(1,-(i%9-4)*12))
    rows['death']=clip(18,100,death)
    rows['death_idle']=clip(2,300,{'ghost_opacity':{'const':0},'aura_power':{'const':0},'motes':{'const':0}},True)
    return rows


def ghost(view):
    text,J,parents,parts=A.ghost_art(view)
    # The rig's channels are multiplicative through the part opacity system.
    # For ghost dispersal, give non-expression art a common opacity channel;
    # facial shape channels are driven separately in death below.
    for p in parts:
        if 'opacity_channel' not in p:p.update(opacity_channel='ghost_opacity',opacity_default=1)
    clips=ghost_motion(view)
    if 'death' in clips:
        channels=clips['death']['channels']
        channels['eyes_concerned']=keys((0,1),(.3,1),(1,0))
        channels['mouth_closed']=keys((0,1),(.3,1),(1,0))
        for n in ('eyes_open','eyes_blink','mouth_open'):channels[n]={'const':0}
        clips['death_idle']['channels'].update({n:{'const':0} for n in ('eyes_open','eyes_blink','eyes_concerned','mouth_open','mouth_closed')})
    bones=[]
    for name,parent in parents.items():
        x,y=J[name]; px,py=J[parent] if parent else (A.GHOST_CX,A.GHOST_GROUND)
        bones.append({'name':name,'parent':parent,'offset':[round(x-px,6),round(y-py,6)],'length':0,'rest_angle':0})
    return text,{'name':'ghost_noodle','frame':{'width':A.GHOST_SIZE[0]+100,'height':A.GHOST_SIZE[1]+80,
               'center_x':A.GHOST_CX+50,'ground_y':A.GHOST_GROUND+40,'ankle_h':0,'supersample':1,'render_scale':1,'trim':False},
            'svg_source':{'path':f'../../../../data/characters/ghost_noodle/{view}.svg','view':view,'ref_dpi':25.4,'scale':1},
            'bones':bones,'parts':parts,'ik_legs':[],'ik_chains':[],'clips':clips}


def zeus(view):
    base=json.loads((RIGS/'son_of_noodle'/f'{view}.rig.json').read_text())
    text,parts=A.zeus_art(view,DATA/'son_of_noodle'/f'{view}.svg',base)
    base.update(name='zeus_noodle',parts=parts)
    base['svg_source']['path']=f'../../../../data/characters/zeus_noodle/{view}.svg'
    # Drop unused stalk and aureole bones and their channels. Hair uses the
    # original tendril pivots and shares the elder body's head motion.
    gone={side+'_'+s for side in ('right','left') for s in ('stalk','eye','aureole')}
    base['bones']=[b for b in base['bones'] if b['name'] not in gone]
    for c in base['clips'].values():
        c['channels']={k:v for k,v in c['channels'].items() if k not in gone and k != 'floating_noodles'}
    if view in ('three_quarter','left_three_quarter'):
        clips=base['clips']
        # Start with the existing articulated martial poses. Each storm move
        # changes its own power envelope; no damage/spawn semantics here.
        clips['thunderbolt']=clips.pop('meatball_barrage')
        clips['thunderbolt']['channels']['divine_radiance']=keys((0,.05),(.26,.4),(.48,1),(.72,.75),(1,.05))
        clips['storm_call']=clips.pop('ascend')
        clips['storm_call']['channels']['cast_right']=keys((0,0),(.3,.3),(.7,1),(1,0))
        clips['storm_call']['channels']['cast_left']=copy.deepcopy(clips['storm_call']['channels']['cast_right'])
        clips['judgment']=clips.pop('pasta_pummel')
        for side in ('right','left'):
            clips['judgment']['channels']['cast_'+side]=keys((0,0),(.3,1),(.54,.8),(.77,0),(1,0))
        clips['judgment']['channels']['divine_radiance']=keys((0,.05),(.3,.85),(.54,1),(1,.05))
        clips['lightning_lariat']=clips.pop('noodle_lariat')
        near='right' if A.A.VIEWS[view]>=0 else 'left'
        clips['lightning_lariat']['channels']['cast_'+near]=keys((0,0),(.32,.3),(.54,1),(.75,.4),(1,0))
        clips['lightning_lariat']['channels']['divine_radiance']=keys((0,.05),(.32,.25),(.54,.9),(1,.05))
        # He still fights physically as well as summoning lightning.
        clips['grasp']=clips.pop('noodle_grapple')
    # Preserve native pixel scale while allowing the longest bolts to extend.
    base['frame'].update(width=1200,height=1000,center_x=A.A.CX+140,ground_y=A.A.GROUND+110)
    import xml.etree.ElementTree as ET
    svg=ET.fromstring(text)
    markers=svg[1]
    for marker in list(markers):
        if marker.get('data-joint') in gone:markers.remove(marker)
    return ET.tostring(svg,encoding='unicode',xml_declaration=True)+'\n',base


def main():
    for name,fn in [('ghost_noodle',ghost),('zeus_noodle',zeus)]:
        (DATA/name).mkdir(parents=True,exist_ok=True);(RIGS/name).mkdir(parents=True,exist_ok=True)
        for view in A.A.VIEWS:
            text,doc=fn(view)
            (DATA/name/f'{view}.svg').write_text(text,encoding='utf8')
            (RIGS/name/f'{view}.rig.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
