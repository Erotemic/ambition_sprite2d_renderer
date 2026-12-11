"""Three sewn coat cuts, one body and belt. No fake foreground holster.

A discrete bank of open-front shapes keeps the existing native FK panel
attachments. The tail animation still follows the solved leg motion.
"""
from dataclasses import replace

from ...chargen import wear
from ...chargen.draw import zmap_for

CUTS = (0., .48, 1.)
CHANNELS = tuple(f'galwah_coat_cut_{i}_vis' for i in range(len(CUTS)))
WORN = 'galwah_coat_worn_vis'


def is_cut(part):
    return part.name == 'torso__outer' or part.name.startswith('outer_drape_')


def dress(ctx, parts, *, coatless=False):
    """Keep shirt/waistcoat on body; coat-only layers may be hidden.

    Alternatives use the same panel and torso bones, z order and feature.
    No alternate sleeves or duplicated belt are emitted.
    """
    out=[]
    for p in parts:
        if p.feature != 'outer:coat':
            out.append(p)
        elif p.name in ('torso__suit_waistcoat','torso__suit_tie'):
            # The concept shows an open collared cream shirt rather than
            # a waistcoat. Keep the optional original layers in the rig,
            # but default them off, including under the swept coat.
            out.append(replace(p,feature='inner:waistcoat',opacity='galwah_waistcoat_vis',opacity_default=0))
        elif is_cut(p):
            out.append(replace(p,opacity=CHANNELS[0],opacity_default=int(not coatless)))
        else:
            out.append(replace(p,opacity=WORN,opacity_default=int(not coatless)))
    if not coatless:
        zmap=zmap_for(ctx.view,ctx.plan['tucked'])
        for i,sweep in enumerate(CUTS[1:],1):
            for p in wear.outer_parts(ctx,zmap,frock_sweep=sweep):
                if is_cut(p):
                    out.append(replace(p,name=f'{p.name}__sweep{i}',opacity=CHANNELS[i],opacity_default=0))
    return out


def sweep_pose(pose, cut):
    if cut not in range(len(CUTS)):
        raise ValueError('unknown coat cut')
    return replace(pose,extra={**pose.extra,'galwah_coat_cut':float(cut)})


def cut_tracks(clip, *, coatless=False):
    """One cut active on the original authored clock, independent of FK sampling."""
    if coatless:
        return {key:{'const':0.} for key in (*CHANNELS,WORN)}
    value=int(clip.keys[0][1].extra.get('galwah_coat_cut',0.))
    keys=[(0.,value)]
    for (a,_),(b,p) in zip(clip.keys,clip.keys[1:]):
        nxt=int(p.extra.get('galwah_coat_cut',0.))
        if nxt!=value:
            keys.append(((a+b)/2.,nxt));value=nxt
    tracks={key:({'const':float(keys[0][1]==i)} if len(keys)==1 else
                 {'keys':[[t,float(c==i),'hold'] for t,c in keys]})
            for i,key in enumerate(CHANNELS)}
    tracks[WORN]={'const':1.}
    return tracks
