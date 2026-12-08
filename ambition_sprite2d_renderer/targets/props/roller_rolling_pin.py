"""A classic turned wooden rolling pin, in side elevation.

The smooth maple barrel rotates about its long axis. The turned handles
remain stationary relative to the axle. Publish the barrel and handle pair
separately for mounted damage volumes, and the complete utensil for a
translating hazard or ordinary kitchen scenery. No detached shadows.
"""
from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import random

from PIL import Image, ImageColor

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical

BARREL_SIZE = (160, 60)
PIN_SIZE = (244, 60)
OFFSET = (PIN_SIZE[0] - BARREL_SIZE[0]) // 2
N = 48
FRAME_MS = 50
INK = '#563823'
WOOD_DARK = '#9b6339'
WOOD_MID = '#d5a168'
WOOD_LIGHT = '#f9dda5'
HANDLE_INK = '#4d2924'
HANDLE_DARK = '#783c2d'
HANDLE_MID = '#b65d42'
HANDLE_LIGHT = '#e59866'


def mix(a, b, t):
    a = ImageColor.getrgb(a) if isinstance(a, str) else a
    b = ImageColor.getrgb(b) if isinstance(b, str) else b
    t = max(0., min(1., t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def surface_color(z):
    """The light stays in the world while the wood grain turns."""
    z = max(-1., min(1., z))
    color = mix(WOOD_MID, WOOD_LIGHT, .86 * math.exp(-((z + .40) / .53)**2))
    return mix(color, WOOD_DARK, .79 * max(0., z)**1.25 + .55 * max(0., -z - .88) / .12)


def bevel_inset(dy, r):
    # The nearly flat ends have a small turned roundover, not a capsule.
    corner = 5.
    z = max(0., abs(dy) - (r-corner))
    return corner - math.sqrt(max(0., corner*corner-z*z))


@lru_cache(maxsize=N)
def barrel(index=0):
    w,h = BARREL_SIZE
    cy, r = h/2, 27.5
    left,right = 2.,w-2.
    phase = math.tau * (index % N) / N
    c = Canvas(BARREL_SIZE, 4)
    # Continuous cylindrical contour, gently rolled off at the end faces.
    ys = [cy-r+i*2*r/100 for i in range(101)]
    left_edge = [(left+bevel_inset(y-cy,r),y) for y in ys]
    right_edge = [(right-bevel_inset(y-cy,r),y) for y in reversed(ys)]
    contour = left_edge + right_edge
    c.poly(contour, WOOD_MID, None)
    for i in range(110):
        y = cy-r+i*.5
        dy = y+.25-cy
        inset = bevel_inset(dy,r)
        c.poly([(left+inset,y),(right-inset,y),(right-inset,y+.55),(left+inset,y+.55)],surface_color(dy/r),None)
    # Grain is attached to actual circumferential surface coordinates, not
    # translated along the axle. Foreshortening and occlusion follow the turn.
    rng = random.Random(5261)
    for k in range(48):
        a0 = math.tau*(k+rng.uniform(-.38,.38))/48
        start = rng.uniform(8,35) if k%3 else rng.uniform(48,95)
        stop = min(w-8,start+rng.uniform(38,140))
        drift = rng.uniform(.008,.037)
        bend = rng.uniform(.3,1.4)
        q0 = rng.uniform(0,math.tau)
        tone = rng.uniform(.18,.34)
        if k%7==0: tone += .12
        if stop<=start: continue
        points=[]
        for j in range(1+math.ceil((stop-start)/3)):
            x=min(stop,start+j*3)
            a=a0+phase+.024*bend*math.sin(x*drift+q0)+.012*math.sin(x*.12+k)
            if math.cos(a)<=.04:
                points=[]
                break
            points.append((x,cy+r*math.sin(a)))
        if len(points)<2: continue
        a=a0+phase; z=max(.02,math.cos(a)); yy=math.sin(a)
        color=mix(surface_color(yy),WOOD_DARK if k%5 else WOOD_LIGHT,tone)
        c.line(points,color,max(.45,1.15*z))
    # Fine elongated knots in the grain; not rivets or repeating grooves.
    for x,a0,length in ((46,.4,11),(119,2.2,9),(81,4.5,13)):
        a=a0+phase; z=math.cos(a)
        if z<.10: continue
        y=cy+r*math.sin(a)
        base=surface_color(math.sin(a)); dark=mix(base,WOOD_DARK,.49)
        pts=[(x-length,y),(x-length*.48,y-1.6*z),(x+length*.25,y-2.1*z),(x+length,y-.4*z)]
        c.line(pts,dark,max(.5,z*.94))
        c.line([(x-length*.73,y+.6*z),(x-length*.1,y+1.6*z),(x+length*.66,y+.7*z)],mix(base,WOOD_DARK,.33),max(.45,z*.8))
    # Soft polished end bevels remain on the cylinder, with no metal bands.
    for side in (1,-1):
        xx=lambda x: x if side==1 else w-x
        c.line([(xx(left+5),cy-r+1.8),(xx(left+2),cy-r+6),(xx(left+1.2),cy+r-6),(xx(left+5),cy+r-1.8)],
               mix(WOOD_DARK,WOOD_LIGHT,.30 if side==1 else .13),1.4)
        c.line([(xx(left+7),cy-r+2.8),(xx(left+7),cy-r+13)],mix(WOOD_MID,WOOD_LIGHT,.62),.8)
    c.line(contour,INK,1.45,closed=True)
    c.line([(left+7,cy-r+1.8),(right-7,cy-r+1.8)],mix(WOOD_MID,WOOD_LIGHT,.64),.9)
    return c.finish()


@lru_cache(maxsize=1)
def handles():
    """Two turned grips and small wooden necks, not industrial mount blocks."""
    w,h=PIN_SIZE; cy=h/2
    c=Canvas(PIN_SIZE,4)
    # Profile from the outside rounded finial toward the barrel socket.
    # A classic waist and bulging grip give the utensil its distinctive shape.
    profile=[(3,2.4),(4,5.4),(6,7.7),(9,9.7),(13,11.1),(18,11.7),
             (23,11.5),(28,10.3),(32,8.1),(35,5.9),(38,5.1),
             (40,5.4),(42,6.7),(46,6.7),(47,5.4)]
    for side in (1,-1):
        def xy(x,y): return (x if side==1 else w-x,y)
        outline=[xy(x,cy-r) for x,r in profile]+[xy(x,cy+r) for x,r in reversed(profile)]
        c.poly(outline,HANDLE_MID,None)
        # Turned wood shading across the continuously changing cross section.
        for i in range(40):
            z=-1+i*.05; Z=z+.054
            color=mix(HANDLE_MID,HANDLE_LIGHT,.72*math.exp(-((z+.40)/.45)**2))
            color=mix(color,HANDLE_DARK,.76*max(0,z)+.25*max(0,-z-.8)/.2)
            c.poly([xy(x,cy+r*z) for x,r in profile]+[xy(x,cy+r*Z) for x,r in reversed(profile)],color,None)
        c.line(outline,HANDLE_INK,1.4,closed=True)
        # Turned rings at the neck; small rather than industrial-looking.
        for x,r in ((8,8.8),(35.5,5.6),(41.7,6.5)):
            c.line([xy(x,cy-r+.75),xy(x,cy+r-.75)],mix(HANDLE_DARK,HANDLE_INK,.22),.9)
            c.line([xy(x+1.1,cy-r+1.1),xy(x+1.1,cy-.4)],mix(HANDLE_MID,HANDLE_LIGHT,.58),.7)
        c.line([xy(x,cy-r*.49) for x,r in profile if 10<=x<=32],mix(HANDLE_LIGHT,HANDLE_MID,.24),1.2)
        c.line([xy(13,cy+2),xy(20,cy+2.8),xy(27,cy+2.2)],mix(HANDLE_MID,HANDLE_DARK,.48),.6)
    return c.finish()


def part_size(part,vertical=False):
    size=BARREL_SIZE if part in ('drum','reverse') else PIN_SIZE
    return size[::-1] if vertical else size


def part_image(part,index=0,vertical=False):
    reverse=part in ('reverse','complete_reverse')
    if part=='bearings':
        im=handles()
    else:
        im=barrel((-index if reverse else index)%N)
        if part in ('complete','complete_reverse'):
            combined=handles().copy()
            combined.alpha_composite(im,(OFFSET,0))
            im=combined
    return im.transpose(Image.Transpose.ROTATE_90) if vertical else im


def target(part,vertical):
    name=f'roller_rolling_pin{"_vertical" if vertical else ""}_{part}'
    size=part_size(part,vertical)
    rows=[('idle',1,1000)] if part=='bearings' else [('idle',N,FRAME_MS)]
    tags=['prop','roller_hazard','noodle','kitchen','scenery' if part=='bearings' else 'hazard']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'Wooden rolling pin {part.replace("_"," ")}'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(row,i,n): return part_image(part,i,vertical)
    def anchors(*_):
        w,h=size; dw=BARREL_SIZE[0]
        points={'center':(w/2,h/2),'origin':(w/2,h/2)}
        if vertical: points.update(axle_start=(w/2,h/2+dw/2),axle_end=(w/2,h/2-dw/2))
        else: points.update(axle_start=(w/2-dw/2,h/2),axle_end=(w/2+dw/2,h/2))
        return {'anchors':{k:{'x':x,'y':y} for k,(x,y) in points.items()}}
    def render(out_dir,**_):
        # A turn is one long row of wide frames. Packed (`trim=True`), its
        # frames go onto 4096 px pages a device draws; as a grid row it
        # was a page up to 11812 px wide, past wgpu's default 8192 limit.
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=True,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(part,vertical) for vertical in (False,True)
             for part in ('drum','reverse','bearings','complete','complete_reverse'))
