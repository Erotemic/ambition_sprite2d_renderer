"""Part-local data corruption for the Automaton bugs."""
from __future__ import annotations
import zlib
from PIL import Image
from ...authoring.rig import smoothstep as smooth


def dissolve_parts(scene, t, delay_for, *, start=.12, end=.94, fall=12., tile_px=3):
    """Remove stable local tiles and drop their remaining pixels.

    Keep the original pivots and record the changed part images. No changes
    to the composited frame are necessary. Delay is in normalized time.
    """
    if t < start:
        return
    if t >= end:
        scene.ops = []
        return
    out = []
    s = scene.s
    tile = tile_px*s
    pad = 5*s
    for name, im, pivot, at, angle, scale_y in scene.ops:
        delay = delay_for(name)
        u = smooth((t-start-delay)/max(.01,end-start-delay))
        if u >= .995:
            continue
        if u <= 0:
            out.append(('fragment_'+name,im,pivot,at,angle,scale_y))
            continue
        seed = zlib.crc32(name.encode())
        dst = Image.new('RGBA',(im.width+2*pad,im.height+2*pad))
        for y in range(0,im.height,tile):
            for x in range(0,im.width,tile):
                a,b = x//tile,y//tile
                rank = ((seed+73*a+157*b+19*a*b)%997)/997
                if rank < u:
                    continue
                patch = im.crop((x,y,min(x+tile,im.width),min(y+tile,im.height)))
                if patch.getchannel('A').getbbox() is None:
                    continue
                dx = round(u*pad*((seed+x*31+y*17)%5-2)/2)
                dst.alpha_composite(patch,(x+pad+dx,y+pad))
        if dst.getchannel('A').getbbox() is not None:
            out.append(('fragment_'+name,dst,(pivot[0]+pad,pivot[1]+pad),
                        (at[0],at[1]+round(fall*s*u*u)),angle,scale_y))
    scene.ops = out
