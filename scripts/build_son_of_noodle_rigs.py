#!/usr/bin/env python3
"""Build Son of Noodle's shared anatomical rig and visual animation library."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/svg_art'))
import son_of_noodle_art as A

OUT=ROOT/'ambition_sprite2d_renderer/targets/characters/rigged/son_of_noodle'


def expr(s): return {'expr':s}
def keys(*pairs): return {'keys':[[t,v] for t,v in pairs]}
def step(*pairs): return {'keys':[[t,v,'hold'] for t,v in pairs]}
def clip(n,ms,channels=None,loop=False):
    return {'frames':n,'duration_ms':ms,'loop':loop,'channels':channels or {}}


def angle(a,b): return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
def rotate(p,a):
    a=math.radians(a); return (p[0]*math.cos(a)-p[1]*math.sin(a),p[0]*math.sin(a)+p[1]*math.cos(a))


def motion(view, J):
    """Shared choreography in anatomical names, not near/far raster order."""
    yaw=A.VIEWS[view]; facing=1 if yaw>=0 else -1
    near='right' if facing>0 else 'left'; far='left' if facing>0 else 'right'
    c={'torso':expr('1.2*sin(tau*t)'), 'head':expr('-1.8*sin(tau*t+.3)'),
       'halo':expr('2*sin(tau*t)'), 'radiance':expr('7*sin(tau*t-.5)'),
       'divine_radiance':expr('.03+.025*sin(tau*t)'),
       'right_aureole':expr('7*sin(tau*t-.4)'), 'left_aureole':expr('-7*sin(tau*t+1.2)'), 'right_stalk':expr('2.4*sin(tau*t+.6)'),
       'left_stalk':expr('-2.4*sin(tau*t-.6)'),
       'right_eye':expr('-1.8*sin(tau*t+.6)'), 'left_eye':expr('1.8*sin(tau*t-.6)'),
       'right_tendril':expr('3*sin(tau*t-.7)'), 'left_tendril':expr('-3*sin(tau*t-.4)'),
       'cape':expr('1.5*sin(tau*t-.8)'), 'skirt_left':expr('1.1*sin(tau*t-.4)'),
       'skirt_right':expr('-1.1*sin(tau*t-.4)')}
    result={'idle':clip(12,120,c,True)}
    # Axial/other views have quiet standing loops. Combat is authored for both
    # forward three-quarter views. The same anatomical shoulder keeps the sash.
    if view not in ('three_quarter','left_three_quarter'):
        return result
    walk=dict(c)
    walk.update({'root_y':expr('-3-3*cos(2*tau*t)'), 'torso':expr(f'{facing}*(3+2*sin(tau*t))'),
                 'cape':expr(f'{facing}*(8+4*sin(tau*t-.8))'),
                 'skirt_left':expr(f'{facing}*(3+5*sin(tau*t-.6))'),
                 'skirt_right':expr(f'{facing}*(3+5*sin(tau*t+2.5))')})
    for side,phase in [(near,0),(far,math.pi)]:
        x=J[side+'_foot'][0]-A.CX
        walk[side+'_foot_x']=expr(f'{x:.4f} + {facing*37}*cos(tau*t+{phase})')
        walk[side+'_foot_lift']=expr(f'35*max(0,-sin(tau*t+{phase}))')
        walk[side+'_foot_pitch']=expr(f'{facing*12}*max(0,-sin(tau*t+{phase}))')
        walk[side+'_arm_u']=expr(f'{facing*12}*cos(tau*t+{phase})')
        walk[side+'_arm_l']=expr(f'{facing*(-10)}*max(0,cos(tau*t+{phase}))')
    result['walk']=clip(12,95,walk,True)
    def action(n,ms,poses,*,loop=False):
        # Keyframes contain a complete pose; fill missing numeric channels
        # with their rest values so release returns cleanly to neutral.
        all_keys=set().union(*(p.keys() for _,p in poses))
        channels={}
        for k in sorted(all_keys):
            default=1 if k in ('eye_normal','mouth_closed','grip_right','grip_left') else (.03 if k=='divine_radiance' else 0)
            if k.endswith('_foot_x'):
                default=J[k[:-2]][0]-A.CX
            ps=tuple((t,p.get(k,default)) for t,p in poses)
            channels[k]=(step if k.startswith(('eye_','mouth_','grip_','open_')) else keys)(*ps)
        return clip(n,ms,channels,loop)
    def P(*,arm=0,elbow=0,other=0,other_elbow=0,lean=0,bob=0,head=0,cloth=0,anger=False,roar=False,open_hand=False,halo=0,**extra):
        p={near+'_arm_u':facing*arm,near+'_arm_l':facing*elbow,far+'_arm_u':facing*other,
           far+'_arm_l':facing*other_elbow,'torso':facing*lean,'root_y':bob,'head':facing*head,
           'cape':facing*cloth,'skirt_left':facing*cloth*.32,'skirt_right':facing*cloth*.43,
           'right_stalk':head*.45,'left_stalk':head*.45,'halo':max(-12,min(12,halo*.37)),
           'right_tendril':cloth*.35,'left_tendril':cloth*.35,
           'divine_radiance':.03, 'radiance':halo*.20,
           'right_aureole':cloth*.8+halo*.32,'left_aureole':-cloth*.8-halo*.32}
        if anger:p.update(eye_normal=0,eye_angry=1,divine_radiance=.60)
        if halo:
            p['divine_radiance']=min(1.,.36+abs(halo)*.024)
            p['floating_noodles']=min(1.,abs(halo)/25)
        if roar:p.update(mouth_closed=0,mouth_open=1)
        if open_hand:p.update({'grip_'+near:0,'open_'+near:1})
        p.update(extra);return p
    # In screen coordinates, a negative turn moves a downward arm forward.
    result['attack_side']=action(12,62,[(0,P()),(.32,P(arm=-12,elbow=-80,other=25,other_elbow=-65,lean=-7,bob=7,anger=True)),
        (.49,P(arm=26,elbow=-42,other=-74,other_elbow=-5,lean=7,head=-6,cloth=10,anger=True)),
        (.65,P(arm=17,elbow=-40,other=-68,other_elbow=-13,lean=6,cloth=12,anger=True)),(1,P())])
    result['pasta_pummel']=action(14,73,[(0,P()),(.3,P(arm=124,elbow=10,other=-118,other_elbow=-15,lean=-6,bob=3,anger=True,roar=True)),
        (.53,P(arm=-12,elbow=-16,other=-18,lean=36,bob=80,cloth=12,anger=True,roar=True)),
        (.76,P(arm=-8,other=-12,lean=26,bob=59,cloth=8,anger=True)),(1,P())])
    result['noodle_lariat']=action(14,72,[(0,P()),(.32,P(arm=66,elbow=-8,other=-74,other_elbow=-4,lean=-10,anger=True,cloth=-8)),
        (.54,P(arm=-52,elbow=-21,other=-82,other_elbow=4,lean=11,anger=True,cloth=16,roar=True)),
        (.75,P(arm=-42,elbow=-30,other=-55,lean=6,cloth=10,anger=True)),(1,P())])
    result['meatball_barrage']=action(14,78,[(0,P()),(.26,P(arm=8,elbow=-90,other=-30,other_elbow=-62,lean=-4,anger=True,**{'grip_'+far:0,'open_'+far:1})),
        (.48,P(arm=17,elbow=-40,other=-74,other_elbow=-3,lean=5,anger=True,halo=14,**{'grip_'+far:0,'open_'+far:1,'cast_'+far:1})),
        (.7,P(arm=5,elbow=-42,other=-61,other_elbow=-18,lean=3,anger=True,halo=25,**{'grip_'+far:0,'open_'+far:1,'cast_'+far:.65})),(1,P())])
    result['noodle_grapple']=action(12,85,[(0,P()),(.32,P(arm=-12,elbow=-72,other=-38,other_elbow=-40,open_hand=True,anger=True)),
        (.56,P(arm=-68,elbow=-12,other=-70,other_elbow=-8,lean=7,open_hand=True,anger=True,**{'grip_'+far:0,'open_'+far:1})),
        (.8,P(arm=-35,elbow=-95,other=-28,other_elbow=-40,lean=-8,anger=True)),(1,P())])
    result['ascend']=action(16,110,[(0,P(bob=24,head=12)),(.35,P(arm=35,elbow=22,other=-35,other_elbow=-22,lean=-3,open_hand=True,halo=15,**{'grip_'+far:0,'open_'+far:1})),
        (.7,P(arm=118,elbow=5,other=-118,other_elbow=-5,head=-8,bob=-12,roar=True,open_hand=True,halo=35,cloth=-8,**{'grip_'+far:0,'open_'+far:1,'right_foot_lift':12,'left_foot_lift':12,'cast_right':1,'cast_left':1})),(1,P())])
    result['wrath']=action(12,115,[(0,P()),(.3,P(arm=30,elbow=62,other=-30,other_elbow=-62,lean=-4,head=-8,anger=True,roar=True,halo=10,cast_right=.6,cast_left=.6)),
        (.7,P(arm=38,elbow=57,other=-38,other_elbow=-57,anger=True,roar=True,halo=25,cast_right=1,cast_left=1)),(1,P())])
    result['talk']=action(8,110,[(0,P()),(.20,P(arm=18,elbow=-30,head=3,roar=True)),(.40,P(arm=25,elbow=-35,head=2)),(.62,P(arm=20,elbow=-38,roar=True)),(.82,P(arm=8,head=-3)),(1,P())],loop=True)
    result['hurt']=action(6,90,[(0,P()),(.28,P(arm=20,elbow=-25,other=-15,lean=-13,bob=10,head=12,anger=True,cloth=-12)),(1,P())])
    result['death']=action(12,110,[(0,P(anger=True)),(.4,P(arm=-25,elbow=-40,other=17,lean=15,bob=28,head=17,roar=True)),
        (1,P(arm=-35,elbow=-18,other=10,lean=24,bob=60,head=26,cloth=-7,divine_radiance=0,floating_noodles=0))])
    result['death_idle']=clip(2,300,result['death']['channels'] and {k:{'const':v['keys'][-1][1]} for k,v in result['death']['channels'].items()},True)
    return result


def build(view):
    text,J,parents,records=A.make_view(view)
    A.OUT.mkdir(parents=True,exist_ok=True); (A.OUT/f'{view}.svg').write_text(text,encoding='utf8')
    # Leg axes use the shared two-bone solver. Arm and secondary bones use FK.
    world_angles={}; lengths={}; legs=[]
    for side in ('right','left'):
        a,b,c=[J[side+'_'+s] for s in ('leg_u','leg_l','foot')]
        for suffix,start,end in [('leg_u',a,b),('leg_l',b,c)]:
            world_angles[side+'_'+suffix]=angle(start,end); lengths[side+'_'+suffix]=math.dist(start,end)
        cross=(c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0])
        legs.append({'upper':side+'_leg_u','lower':side+'_leg_l','foot':side+'_foot',
                     'channel_prefix':side+'_foot','rest_x':c[0]-A.CX,'rest_lift':0,'rest_pitch':0,
                     'bend':1 if cross<0 else -1})
    bones=[]
    # Parent-before-child ordering is explicit, even if the SVG layout dictionary
    # lists a secondary bone before a limb.
    remaining=dict(parents)
    while remaining:
        for name,parent in list(remaining.items()):
            if parent in remaining:continue
            x,y=J[name]; pa=world_angles.get(parent,0)
            offset=rotate((x-J[parent][0],y-J[parent][1]),-pa) if parent else (x-A.CX,y-A.GROUND)
            bones.append({'name':name,'parent':parent,'offset':[round(v,6) for v in offset],
                          'length':round(lengths.get(name,0),6),'rest_angle':round(world_angles.get(name,0)-pa,6)})
            del remaining[name]
    parts=[]
    for pid,name,bone,z,channel,default in records:
        entry={'name':name,'bone':bone,'z':z,'kind':'sprite','include':[pid],
               'pivot':[round(v,6) for v in J[bone]],'rest_angle':round(world_angles.get(bone,0),6)}
        if channel:entry.update(opacity_channel=channel,opacity_default=default)
        parts.append(entry)
    return {'name':'son_of_noodle','frame':{'width':A.SIZE[0],'height':A.SIZE[1],'center_x':A.CX,'ground_y':A.GROUND,
                  'ankle_h':40,'supersample':1,'render_scale':1,'trim':False},
            'svg_source':{'path':f'../../../../data/characters/son_of_noodle/{view}.svg','view':view,'ref_dpi':25.4,'scale':1},
            'bones':bones,'parts':parts,'ik_legs':legs,'ik_chains':[], 'clips':motion(view,J)}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for view in A.VIEWS:
        (OUT/f'{view}.rig.json').write_text(json.dumps(build(view),indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
