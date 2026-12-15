"""Reusable one-shot Void release effects for authored move-event cues.

These are independent sprites, never baked into the actor and never part of
collision. Centered local origin; the existing FxRequest handles placement,
rotation, scale and follow behavior. All rows end transparent.
"""
from __future__ import annotations

import math
from pathlib import Path
from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ._void_combat_art import WHITE, BLACK, blade, facet, broken_ring, compression, fragment_spray

TARGET_NAME='void_combat_fx'
FRAME_SIZE=(160,160)
ORIGIN=(80.,80.)
ROWS=[('void_compression_burst',9,30),('void_collapse_ring',11,35),('void_lift_jet',10,30),('void_compression_gather',8,30)]
FX={'cue_family':'void_combat','residency':'Core','fade':'InItsFrames'}
SHEET_FILES=tuple(f'{TARGET_NAME}{s}' for s in ('_spritesheet.png','_spritesheet.yaml','_spritesheet.ron','_actor.ron'))
ACTOR_METADATA={
    'actor':{'character_id':'fx_void_combat_fx','display_name':'Void Combat Releases'},
    'body':{'body_plan':'Effect','body_kind':'Burst','mass_class':'Light',
            'locomotion_hint':'Stationary','traits':['fx','void','overlay']},
    'brain':{'default_preset':'stand_still'},'actions':{'default_preset':'peaceful'},
    'animation_bindings':{'default':{'animation':ROWS[0][0],'events':[]}},
    'sockets':{'origin':{'source':f'{TARGET_NAME}.geometry','point':{'x':80.,'y':80.}}},
    'tags':['fx','void','overlay'],
}


def render_frame(row,i,n):
    p=i/max(1,n-1); c=Effect(FRAME_SIZE,scale=3)
    if p>=1:return c.finish()
    x,y=ORIGIN; q=smoothstep(p)
    if row=='void_compression_gather':
        # Inward motion, then a tight black core just before the punch.
        # No contact flash here: the existing discharge is the release.
        a=min(1.,.28+p*3.8)*fade(p,.73,1.)
        radius=22.-13.*smoothstep(p)
        c.glow(ORIGIN,28.,WHITE,.28*a,aspect=.96)
        c.ellipse(ORIGIN,9.+5.*q,9.+5.*q,BLACK,a)
        broken_ring(c,ORIGIN,radius+4.,radius+1.,-p*1.8,a,width=2.2,segments=4)
        for j,part in enumerate(particles(119,9)):
            theta=part.angle+.58*p
            dist=(37.+12.*part.speed)*(1.-.68*q)
            at=polar(ORIGIN,theta,dist,.88)
            facet(c,at,theta+math.pi,9.+6.*part.size,2.2,a,hollow=j%3==0)
            tail=polar(ORIGIN,theta,dist+7.,.88)
            blade(c,[tail,at],[.2,1.1],a*.65,dark_core=False)
        c.glint(ORIGIN,10.+4.*q,WHITE,a*.88,angle=.30+p*.6,aspect=.72,arms=4)
    elif row=='void_compression_burst':
        # An energy punch releases a compressed, directional spatial shell.
        compression(c,ORIGIN,p,radius=36.,aspect=.82)
        broken_ring(c,ORIGIN,22+34*q,18+23*q,p*.65,fade(p,.18,.90),
                    angle=.24,width=2.9*(1-.67*p),segments=4)
        fragment_spray(c,ORIGIN,p,radius=64.,count=16,seed=293)
    elif row=='void_collapse_ring':
        # The ground slam spreads sideways, then fissures lift off the ring.
        a=fade(p,.23,.96)
        rx=20+47*q; ry=6+10*q
        broken_ring(c,ORIGIN,rx,ry,.16*p,a,width=3*(1-.7*p),segments=5)
        broken_ring(c,ORIGIN,rx*.69,ry*.68,-.35*p,a*.75,width=1.6,segments=3)
        c.glow(ORIGIN,rx,WHITE,.28*a,aspect=.25)
        for j,part in enumerate(particles(178,9)):
            sx=(-1,1)[j%2]; root=(x+sx*(10+part.tone*rx*.74),y+3)
            height=(18+37*part.speed)*(1-.43*q)
            pts=[root,(root[0]+sx*4,y-height*.45),(root[0]+sx*(7+part.size*7),y-height)]
            w=(3+4*part.size)*(1-.73*p)
            blade(c,pts,[.2,w,.02],fade(p,.15,.73))
        fragment_spray(c,ORIGIN,p,radius=60.,aspect=.34,count=14,seed=318,upward=True)
    elif row=='void_lift_jet':
        # Kickstart's local impulse (146,-790): exhaust along (-146,790).
        # The emitter is at the sole; the plume expands AWAY from her feet.
        a=fade(p,.17,.95)
        def at(across,along):
            return (x+across-.185*along,y+along)
        c.glow(at(0,17),35.,WHITE,.43*a,aspect=1.25)
        for j,part in enumerate(particles(881,7)):
            sx=(-1,1)[j%2];off=sx*(3+part.tone*23)
            root=at(off*.42,-6+9*q)
            mid=at(off*.80,15+10*q)
            end=at(off*1.25,32+25*part.speed*q+9*part.speed)
            blade(c,[root,mid,end],[.1,(4+4*part.size)*(1-.66*p),.03],a)
        broken_ring(c,at(0,4+12*q),16+14*q,5+5*q,.4*p,a*.9,
                    angle=.185,width=2.7*(1-.65*p))
        for j,part in enumerate(particles(902,10)):
            xy=at((-1,1)[j%2]*(8+part.tone*27),8+43*q*part.speed)
            l=(6+7*part.size)*(1-.64*p)
            facet(c,xy,math.pi/2+.185+part.spin*.12,l,l*.2,a,hollow=j%3==0)
    else:raise ValueError(row)
    return c.finish()


def _frame_meta(row,i,n):
    return {'anchors':{'origin':{'x':80.,'y':80.},'core':{'x':80.,'y':80.}},
            'effect':{'kind':row,'progress':round(i/max(1,n-1),4)}}


def render(out_dir,**opts):
    del opts
    out=build_sheet(target=TARGET_NAME,fx=FX,rows=ROWS,render_fn=render_frame,
                    out_dir=Path(out_dir),frame_size=FRAME_SIZE,frame_meta_fn=_frame_meta,
                    auto_crop=False,actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
