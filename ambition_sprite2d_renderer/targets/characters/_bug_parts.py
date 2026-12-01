"""Part-local data corruption for the Automaton bugs."""
from __future__ import annotations
from dataclasses import replace
import zlib
from PIL import Image
from ...authoring.rig import smoothstep as smooth


def dissolve_parts(
    scene, t, delay_for, *, start=.12, end=.94, fall=12., tile_px=3, pad_px=5, scatter=0.,
):
    """Remove stable local tiles and drop their remaining pixels.

    Keep the original pivots. Record the remaining pixels as detached
    fragment tracks. Delay is in normalized time.
    """
    if t < start:
        return
    if t >= end:
        scene.ops.clear()
        return
    out = []
    s = scene.s
    tile = tile_px*s
    pad = pad_px*s
    for draw in scene.ops:
        delay = delay_for(draw.name)
        u = smooth((t-start-delay)/max(.01,end-start-delay))
        if u >= .995:
            continue
        fragment = replace(draw, name='fragment_' + draw.name, parent=None, bound=False)
        if u <= 0:
            out.append(fragment)
            continue
        im = draw.image
        seed = zlib.crc32(draw.name.encode())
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
            dx = round(scatter * s * u * ((seed % 5) - 2))
            dy = round(fall * s * u * u)
            out.append(replace(
                fragment, image=dst, pivot=(draw.pivot[0] + pad, draw.pivot[1] + pad),
                at=(draw.at[0] + dx, draw.at[1] + dy),
            ))
    scene.ops = out
