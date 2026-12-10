"""Eve's complete two-state hood wardrobe on one native rig per facing.

State-qualified ordinary clips share the same compiled body motion. The
transition clips select the very same endpoint head/garment drawings as idle
and talk. Only intermediate sculpts use dedicated visibility tracks.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

from ...chargen import extras, face, hood, mantle, wardrobe_motion as wm
from ...chargen.geometry import VIEWS
from ...chargen.limb_projection import PREVIEW_CLIPS
from . import eve_chargen, hood_motion
from .rig_art import write_sculpted_character

ORDINARY=('idle','talk','walk','run','crouch','jump','interact','think')
SLOT='hood'
STATES=('up','down')
ACTIONS=(('hood_lower','up','down'),('hood_raise','down','up'))
# The projected solver may refine the clock in one view only. At 25 ms it
# cannot refine further without exceeding its 16 ms sample-density limit.
ACTION_FRAMES=64
ACTION_MS=25


def layout(clips=ORDINARY, *, initial='up'):
    clips=tuple(clips)
    if 'idle' not in clips or not set(clips)<=set(ORDINARY) & PREVIEW_CLIPS:
        raise ValueError('wardrobe requires idle and supported ordinary motion clips')
    return wm.WardrobeRows(SLOT,STATES,initial,clips,ACTIONS)


def head_parts(ctx,parts,joints):
    for state in STATES:
        bank=eve_chargen.head_parts_for_state(ctx,[],state)
        parts.extend(wm.bank_parts(bank,SLOT,state,initial=state==ctx.fig.spec.outfit.hood))
    # Endpoints use the ordinary bank, including native facial alternatives.
    # Do not render a second copy of the endpoint head.
    return hood_motion.head_parts(ctx,parts,joints,stages=range(1,hood_motion.STAGES-1))


def garment_parts(ctx,zmap):
    style=mantle.Mantle(neck_opening=.075)
    cloth=hood.Hood(color='#773c84',lining=style.lining,trim=style.trim)
    parts=mantle.parts(ctx,zmap,style)
    for state,fn in (('up',hood.raised_nape_parts),('down',hood.folded_parts)):
        for part in fn(ctx,zmap,cloth,state=state):
            part.opacity='hood_nape_vis' if state=='up' else 'hood_folded_vis'
            part.opacity_default=int(state==ctx.fig.spec.outfit.hood)
            parts.append(part)
    return parts


def using_art():
    return extras.using(garment_parts,head=head_parts)


def library(fig):
    lib=hood_motion.library(fig)
    # Start and finish at the native idle phase zero, not a separate rest
    # drawing. The hood stage is the only changed endpoint parameter.
    idle=lib['idle'].keys[0][1]
    lower=lib['hood_lower']
    keys=list(lower.keys)
    for index,progress in ((0,0.),(-1,1.)):
        t,_=keys[index]
        keys[index]=(t,replace(idle,extra={**idle.extra,'hood_progress':progress}))
    lib['hood_lower']=replace(lower,frames=ACTION_FRAMES,ms=ACTION_MS,keys=keys)
    lib['hood_raise']=replace(lib['hood_raise'],frames=ACTION_FRAMES,ms=ACTION_MS,
                            keys=[(1.-t,p) for t,p in reversed(keys)])
    return lib


def _default(channel):
    return 1. if channel=='base_vis' else face.face_channel_default(channel)


def compile_wardrobe(doc, rows):
    """Expand ordinary rows after FK compilation, without solving twice."""
    banks=wm.bank_bindings(doc['parts'],rows)
    original=doc['clips']
    out={}
    views=doc['chargen']['publish_views']
    expanded_views={}
    for name in rows.motions:
        for state in STATES:
            row=rows.row(name,state)
            clip=deepcopy(original[name])
            channels=clip['channels']
            channels.update(wm.ordinary_tracks(clip,banks,state,default=_default))
            channels.update({hood_motion.stage_channel(i):{'const':0.}
                             for i in range(1,hood_motion.STAGES-1)})
            channels['hood_nape_vis']={'const':float(state=='up')}
            channels['hood_folded_vis']={'const':float(state=='down')}
            out[row]=clip
            expanded_views[row]=views[name]
    for name,source,target in rows.actions:
        clip=deepcopy(original[name])
        times,stages=hood_motion.stage_samples(clip)
        states=['up' if i==0 else 'down' if i==hood_motion.STAGES-1 else None for i in stages]
        if states[0]!=source or states[-1]!=target:
            raise ValueError(f'{name}: compiled endpoints disagree with wardrobe action')
        tracks=wm.action_tracks(clip,banks,times,states,default=_default)
        hood_motion.stage_tracks(clip)
        # No stage-0/stage-last art in this rig; those are native bank parts.
        clip['channels'].pop(hood_motion.stage_channel(0))
        clip['channels'].pop(hood_motion.stage_channel(hood_motion.STAGES-1))
        clip['channels'].update(tracks)
        out[name]=clip
        expanded_views[name]='front_3q'
    doc['clips']=out
    doc['chargen']['publish_views']=expanded_views
    doc['chargen']['wardrobe_motion']=rows.record()
    return doc


def write_wardrobe(out_dir,*,hood='up',clips=ORDINARY,projection='readable',views=VIEWS,include_mirror=True):
    if projection=='legacy':raise ValueError('wardrobe motion requires projected FK')
    rows=layout(clips,initial=hood)
    files=write_sculpted_character(eve_chargen.character_spec(hood),using_art,out_dir,
        rigs=True,clips=(*rows.motions,*hood_motion.CLIPS),projection=projection,
        views=views,include_mirror=include_mirror,library_factory=library)
    # Validate the action clock in every facing before writing any expansion.
    # This also catches future changes to the projected compiler's refinement.
    documents=[];reference={}
    for paths in (files.rigs,files.mirrored_rigs):
        for path in paths.values():
            path=Path(path);doc=json.loads(path.read_text())
            for name in hood_motion.CLIPS:
                clip=doc['clips'][name]
                clock=(clip['frames'],clip['duration_ms'],hood_motion.stage_samples(clip))
                if clock != reference.setdefault(name,clock):
                    raise ValueError(f'{name}: mismatched wardrobe clock across views')
            documents.append((path,doc))
    for path,doc in documents:
        doc=compile_wardrobe(doc,rows)
        path.write_text(json.dumps(doc,indent=1)+'\n')
    (Path(out_dir)/'wardrobe_rows.json').write_text(json.dumps(rows.record(),indent=2)+'\n')
    return files
