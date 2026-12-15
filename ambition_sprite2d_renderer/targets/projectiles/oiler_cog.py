"""Oiler's solid brass projectile, separate from its world-locked cog_spin trail.

The seeker owns flight and collision. The held and flight sprites use the same
face diameter, a real transparent center bore and independently shaded teeth.
"""
from pathlib import Path
import math
from PIL import Image, ImageDraw
from ...authoring.fx_motion import Effect, polar
from ...authoring.sheet_build import build_sheet, write_canonical
from ..props._oiler_fx_parts import gear_points, INK, BRASS, BRASS_HI, BRASS_DARK

TARGET_NAME = 'oiler_cog'
FRAME_SIZE = (64, 64)
ORIGIN = (32., 32.)
RADIUS = 15.
ROWS = [('travel', 16, 32), ('held', 16, 50)]


def render_frame(row, i, n):
    if row not in ('travel', 'held'):
        raise ValueError(row)
    theta = math.tau * i / n
    e = Effect(FRAME_SIZE, scale=4)
    o = ORIGIN; r = RADIUS
    if row == 'travel':
        # A short, low-contrast wake; the persistent cog_spin marks are separate.
        for j in range(3):
            y = o[1] + (j-1)*7
            e.ribbon([(6+j*2,y),(18,y-.5),(23,y)], [.03,1.1,.08], BRASS_HI, .55)
    gear = Effect(FRAME_SIZE, scale=4)
    # Offset dark back face + solid front face. Highlights use world light,
    # while teeth, spokes and rivets revolve with the gear.
    gear.poly(gear_points((o[0]+1.2,o[1]+2.1),r+1,10,theta), INK)
    gear.poly(gear_points((o[0]+.6,o[1]+1.4),r,10,theta), BRASS_DARK)
    gear.poly(gear_points(o,r+.7,10,theta), INK)
    gear.poly(gear_points(o,r,10,theta), BRASS)
    for j in range(10):
        a = theta+math.tau*j/10
        light = .35+.65*max(0.,math.cos(a+2.3))
        gear.line([polar(o,a-.085,r*.86),polar(o,a-.085,r*.98),polar(o,a+.085,r*.98)],BRASS_HI,.85,light)
    gear.ellipse(o,10.1,10.1,BRASS_DARK)
    gear.ellipse(o,8.8,8.8,(226,174,77))
    gear.arc(o,9.3,-2.9,2.2,1.3,BRASS_HI,.95)
    gear.arc(o,9.3,.05,2.4,1.2,INK,.55)
    for j in range(4):
        a=theta+j*math.pi/2
        gear.line([polar(o,a,3.9),polar(o,a,8.7)],BRASS_DARK,2.0)
        gear.line([polar(o,a-.085,4.2),polar(o,a-.045,8.4)],BRASS_HI,.7)
        gear.ellipse(polar(o,a+math.pi/4,7.1),1.1,1.1,BRASS_DARK)
    gear.ellipse(o,4.8,4.8,INK)
    gear.ellipse(o,4.1,4.1,BRASS_HI)
    # A hole, not a black disk: clear the front and rear faces together.
    s=gear.scale; d=ImageDraw.Draw(gear.image); bore=2.85
    d.ellipse(tuple(round(v*s) for v in (o[0]-bore,o[1]-bore,o[0]+bore,o[1]+bore)),fill=(0,0,0,0))
    e.image.alpha_composite(gear.image)
    e.glint(polar(o,-2.25,r*.91),3.6, (255,246,211), .38+.27*math.sin(theta)**2, angle=.15)
    return e.finish()


ACTOR_METADATA={'actor':{'character_id':TARGET_NAME,'display_name':'Oiler Brass Cog'},
                'tags':['projectile','mechanical','oiler']}


def render(out_dir,**opts):
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    products=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out,
        frame_size=FRAME_SIZE,auto_crop=False,trim=False,actor_metadata=ACTOR_METADATA,
        row_looping={r:True for r,_,_ in ROWS})
    return [Path(products[k]) for k in ('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview') if products.get(k)]


def render_canonical(out_dir,**opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False)
