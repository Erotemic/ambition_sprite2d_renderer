"""Small flat ambient flipbooks; no fluid solver, camera, or collision state.

Reuse the castle-style liquid cap/body seam. Only the artwork changes with
phase. Falling sheets tile in Y; existing runtime repeat_width is X-only.
Architecture variants retain fixed frontal frames. Legacy V13 sway IDs
remain valid, but now publish single-frame static copies of the original art.
"""
from dataclasses import dataclass
from functools import partial
from math import pi, tau, sin
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet
from . import noodle_liquid_loops as liquid
from . import _noodle_flat_art as flat
from . import noodle_flat_scenery, noodle_cavern_layers

FRAMES = 8
PALETTES = {
    'broth': liquid.LiquidPalette((158,105,50),(104,65,36),(220,166,77),(250,206,126),(255,234,183),1.8),
    'butter': liquid.LiquidPalette((223,163,60),(166,105,34),(247,207,101),(255,238,158),(255,247,202),1.3),
    'oil': liquid.LiquidPalette((119,119,43),(69,81,38),(173,164,62),(224,221,118),(247,240,173),.9),
    'lava': liquid.LiquidPalette((204,57,24),(83,31,30),(247,111,27),(255,188,55),(255,231,129),2.9),
    'water': liquid.LiquidPalette((47,107,155),(23,61,110),(88,164,194),(159,219,230),(226,248,246),2.0),
    'soda': liquid.SODA,
}


def body(frame, density=1, *, material):
    """Periodic surface currents; different visual motion for each material."""
    pal=PALETTES[material]
    x,y=liquid.coordinates((liquid.PERIOD,liquid.BODY_HEIGHT),density)
    p=liquid._phase(frame); u=tau*x/liquid.PERIOD; v=tau*y/liquid.BODY_HEIGHT
    edge=np.clip(np.minimum(y-1,liquid.BODY_HEIGHT-1-y)/7,0,1)
    im=liquid.rgba(pal.base,np.ones_like(x))
    if material=='lava':
        # The moving crust cells are dark, with molten seams between them.
        a=np.sin(3*u+.9*np.sin(2*v+p)+.35*np.sin(u+v)+p)
        b=np.sin(2*v+1.05*np.sin(2*u-p)+.5*np.sin(3*u+v)+.9)
        crust=np.minimum(abs(a),abs(b)); hot=np.exp(-(crust/.18)**2)
        liquid.over(im,pal.dark,edge*.83*np.clip((crust-.16)/.50,0,1))
        liquid.over(im,pal.light,edge*.85*hot)
        liquid.over(im,pal.crest,edge*.68*np.exp(-(crust/.075)**2))
    elif material=='broth':
        # A few simmering bubbles and broad thermal currents, not soda fizz.
        liquid.over(im,pal.dark,edge*.19*(.5+.5*np.sin(v+1.3*np.sin(u)-p)))
        liquid.over(im,pal.light,edge*.30*np.maximum(0,np.sin(2*u+v-p))**6)
        rng=Random(381)
        for j in range(10):
            xc=rng.uniform(0,liquid.PERIOD); t=(p/tau+rng.random())%1
            yc=liquid.BODY_HEIGHT*(1-t);r=rng.uniform(.9,2.5)
            life=sin(pi*t)**2*float(np.clip((min(yc,liquid.BODY_HEIGHT-yc)-r-2)/5,0,1))
            liquid._bubble(im,x,y,xc+2*sin(tau*t+j),yc,r,life*.82,pal,period=liquid.PERIOD,density=density)
    elif material=='oil':
        phase=2*u+.8*np.sin(v)-p
        stripe=np.maximum(0,np.cos(phase))**18
        liquid.over(im,pal.dark,edge*.27*(.5+.5*np.sin(v+u))**2)
        liquid.over(im,pal.light,edge*.40*stripe)
        liquid.over(im,(195,200,128),edge*.35*stripe*np.maximum(0,np.sin(3*v+p))**2)
        liquid.over(im,(180,155,113),edge*.19*np.maximum(0,np.cos(phase+.26))**22)
    else:
        # Wide, slow ribbons in butter; fine, brighter ripples in water.
        n=2 if material=='butter' else 4
        band=v*n+.35*np.sin(2*u-p)+.14*np.sin(3*u+p)
        liquid.over(im,pal.dark,edge*.25*(.5+.5*np.sin(band+p))**2)
        liquid.over(im,pal.light,edge*.52*np.maximum(0,np.cos(band-p))**7)
        liquid.over(im,pal.crest,edge*.25*np.maximum(0,np.cos(band-p+.4))**20)
    a=np.array(im);a[:density]=(*pal.base,255);a[-density:]=(*pal.base,255)
    return Image.fromarray(a,'RGBA')


def cistern_waterline(frame,density=1):
    """Frontal water cap with intermittent glints and small reflected ripples."""
    pal=PALETTES['water']
    im=liquid.wave_cap(frame,density,palette=pal)
    x,y=liquid.coordinates((liquid.PERIOD,liquid.CAP_HEIGHT),density)
    p=liquid._phase(frame); u=tau*x/liquid.PERIOD
    d=y-liquid.waterline(x,p,pal)
    cover=np.clip(d*density+.5,0,1)
    # Broken highlights move along the same cap, never onto a top plane.
    glint=np.maximum(0,np.sin(3*u-p+.35*np.sin(2*u+p)))**8
    liquid.over(im,pal.foam,cover*.78*glint*np.exp(-((d-.8)/.72)**2))
    liquid.over(im,pal.light,cover*.42*np.maximum(0,np.cos(2*u+p))**5
                *np.exp(-((d-5.7-.6*np.sin(u-p))/1.1)**2))
    # A few fine streaks dissolve before reaching the body join.
    rng=Random(914)
    for i in range(5):
        xc=(rng.uniform(0,liquid.PERIOD)+4*sin(p+i))%liquid.PERIOD
        dx=liquid.wrap_delta(x,xc,liquid.PERIOD)
        life=.5+.5*sin(p+i)**2
        streak=np.exp(-(dx/rng.uniform(4,11))**4-((d-3-i*.8)/.65)**2)
        liquid.over(im,pal.crest,.55*life*cover*streak)
    arr=np.array(im);arr[-density:]=(*pal.base,255)
    return Image.fromarray(arr,'RGBA')


def cistern_water_body(frame,density=1):
    """Sparse light ribbons beneath the waterline, with exact tile seams."""
    pal=PALETTES['water']; im=body(frame,density,material='water')
    x,y=liquid.coordinates((liquid.PERIOD,liquid.BODY_HEIGHT),density)
    p=liquid._phase(frame); u=tau*x/liquid.PERIOD; v=tau*y/liquid.BODY_HEIGHT
    edge=np.clip(np.minimum(y-1,liquid.BODY_HEIGHT-1-y)/9,0,1)
    # Wandering refracted streaks remain in the illustrated elevation.
    ribbon=np.sin(2*u+.55*np.sin(v+p)+.2*np.sin(3*v-p))
    liquid.over(im,pal.light,edge*.34*np.exp(-(ribbon/.17)**2)*(.5+.5*np.cos(v-p)))
    liquid.over(im,pal.dark,edge*.18*(.5+.5*np.cos(2*u+v-p)))
    arr=np.array(im);arr[:density]=(*pal.base,255);arr[-density:]=(*pal.base,255)
    return Image.fromarray(arr,'RGBA')


def water_surface(frame,density=1):
    """Tileable overhead ripples. Projection comes from the scene plane."""
    size=(128,64); x,y=liquid.coordinates(size,density)
    u=tau*x/size[0]; v=tau*y/size[1]; p=liquid._phase(frame)
    pal=PALETTES['water']
    im=liquid.rgba((43,105,143),np.ones_like(x))
    a=np.sin(2*u+2*v+.8*np.sin(3*u-v+p)-p)
    b=np.sin(3*u-2*v+.6*np.sin(u+2*v-p)+p)
    liquid.over(im,pal.dark,.26*(.5+.5*np.sin(u-v+p)))
    liquid.over(im,pal.light,.40*np.exp(-(a/.22)**2))
    liquid.over(im,pal.crest,.27*np.exp(-(b/.16)**2)*(.5+.5*np.cos(a)))
    liquid.over(im,pal.foam,.15*np.exp(-(a/.15)**2-(b/.18)**2))
    return im


def falling_sheet(frame,density=1,*,material='water',size=(64,128)):
    """A narrow downward-moving curtain with a fixed, feathered side profile.

    Functions are periodic in y and time, so adjoining vertical rows can be
    stacked without a visible discontinuity. No convergence or painted top.
    """
    pal=PALETTES[material]; w,h=size;x,y=liquid.coordinates(size,density)
    p=liquid._phase(frame); u=x/w;v=tau*y/h
    envelope=np.clip(np.minimum(u-.06,.94-u)*w*density,0,1)
    envelope*=.80+.20*np.cos((u-.5)*pi)
    im=liquid.rgba(pal.base,envelope*.86)
    strand=np.sin(tau*u*5+.25*np.sin(v-p))
    dash=np.maximum(0,np.sin(3*v-p+tau*u*3+.4*np.sin(tau*u*6)))**7
    liquid.over(im,pal.dark,envelope*.24*np.maximum(0,-strand)**2)
    liquid.over(im,pal.light,envelope*.64*np.maximum(0,strand)**4)
    liquid.over(im,pal.crest,envelope*.82*dash*(.4+.6*np.maximum(0,strand)))
    # Periodic falling beads, staggered so the column does not blink.
    if material=='soda':
        rng=Random(140)
        for _ in range(14):
            xx=rng.uniform(.16,.84)*w; yy=(rng.random()+p/tau)%1*h
            dy=liquid.wrap_delta(y,yy,h); dx=x-xx;r=rng.uniform(.8,1.7)
            rim=np.clip(1-abs(np.hypot(dx,dy)-r)*density,0,1)
            liquid.over(im,pal.foam,envelope*.68*rim)
    return im


def steam(frame,density=1):
    size=(112,128);x,y=liquid.coordinates(size,density);p=liquid._phase(frame)
    im=Image.new('RGBA',tuple(n*density for n in size))
    # Three soft, independently staggered puffs rise and dissipate.
    for j in range(9):
        t=(frame%FRAMES/FRAMES+j*.371)%1
        xc=56+(j%3-1)*18+5*sin(t*3+j);yc=116-99*t
        rx=5+9*t;ry=8+13*t
        a=np.exp(-((x-xc)/rx)**2-((y-yc)/ry)**2)*sin(pi*t)**1.6
        a*=np.clip(np.minimum(y-3,125-y)/8,0,1)
        liquid.over(im,(239,225,193),.27*a)
    return im


def _stream(c,frame,x,y0,y1,width,*,spout=False):
    size=(round(width),round(y1-y0));s=c.s
    tile=falling_sheet(frame,s,material='soda',size=size)
    if spout:
        # Physical spreading from a narrow nozzle, not perspective taper.
        xx,yy=liquid.coordinates(size,s)
        width_fraction=.34+.66*np.clip(yy/26,0,1)**.7
        alpha=np.asarray(tile.getchannel('A'),dtype=float)
        mask=np.clip((width_fraction*size[0]/2-abs(xx-size[0]/2))*s+.5,0,1)
        tile.putalpha(Image.fromarray(np.rint(alpha*mask).astype('uint8')))
    c.image.alpha_composite(tile,(round((x-size[0]/2)*s),round(y0*s)))


def _splash(c,frame,x,y,width):
    # Bubbles are born at the receiving lip and fade before respawn.
    rng=Random(632);p=liquid._phase(frame)
    for j in range(17):
        t=(p/tau+rng.random())%1;dx=rng.uniform(-width*.42,width*.42)
        r=rng.uniform(.7,2.1)*(.7+.3*sin(pi*t));dy=3+9*sin(pi*t)
        c.disk((x+dx*(.8+.2*t),y-dy),r,(193,240,211,round(170*sin(pi*t))),None)


def architecture(frame,density=1,*,kind):
    size={'cascade':(188,216),'terraces':(224,168),'fountain':(192,192),'vent':(160,192)}[kind]
    c=Canvas(size,super_scale=2*density);w,h=size;x=w/2;b=h-7
    if kind=='cascade':
        flat.rect(c,x-w*.11,38,x+w*.11,b-23,flat.STONE[1],flat.STONE[0],1)
        flat.basin(c,x,20,w*.72,25);_stream(c,frame,x,26,b-26,w*.40)
        _splash(c,frame,x,b-26,w*.62);flat.basin(c,x,b-26,w*.83,26)
    elif kind=='terraces':
        for top,bot,ww in ((46,77,w*.19),(96,b-29,w*.26)):
            flat.rect(c,x-ww/2,top,x+ww/2,bot,flat.STONE[1],flat.STONE[0],1)
        for i,(y,ww) in enumerate(((27,w*.43),(77,w*.61),(b-29,w*.84))):
            if i:_splash(c,frame+i,x,y,ww*.65)
            flat.basin(c,x,y,ww,24 if i<2 else 28)
            if i<2:_stream(c,frame+i,x,y+4,(77,b-29)[i],ww*.33)
    elif kind=='fountain':
        # Flat niche, spout, and receiving trough. No receding basin ellipse.
        flat.rect(c,35,24,w-35,b-12,flat.STONE[1],flat.STONE[0],1)
        flat.rect(c,28,15,w-28,30,flat.STONE[2],flat.STONE[0],1)
        for yy in range(41,b-23,18):c.line([(38,yy),(w-38,yy)],flat.STONE[0],.9)
        for xx in (37,w-37):flat.rect(c,xx-7,30,xx+7,b-10,flat.STONE[2],flat.STONE[0],1)
        c.disk((x,53),13,flat.GOLD[1],flat.GOLD[0],1.2);c.disk((x,53),7,flat.STONE[0],None)
        _stream(c,frame,x,56,b-32,44,spout=True);_splash(c,frame,x,b-32,93)
        flat.basin(c,x,b-32,w*.84,32)
    else:
        flat.soda(c,kind='vent',active=False)
        # A fountain jet with moving droplets along a fixed parabolic path.
        rim=b-77; p=liquid._phase(frame)
        for j in range(25):
            t=(frame%FRAMES/FRAMES+j*.371)%1; side=-1 if j%2 else 1
            xx=x+side*(4+34*t); yy=rim-3-(rim-29)*4*t*(1-t)
            r=1.0+1.2*(.5+.5*sin(j*2.3))
            c.disk((xx,yy),r,(157,227,204,round(215*sin(pi*t)**.7)),None)
        _splash(c,frame,x,rim,w*.66)
    return c.image.resize(tuple(n*density for n in size),Image.Resampling.LANCZOS)


@dataclass(frozen=True)
class Spec:
    size:tuple[int,int]
    painter:object
    frame_ms:int=120
    repeat_width:float|None=None
    role:str='middle'
    frame_count:int=FRAMES
    anchor:str='foot'


SPECS={}
for material,palette in PALETTES.items():
    if material=='soda':continue  # V12 stays unchanged.
    ms=240 if material in ('butter','oil') else 120
    SPECS[f'noodle_{material}_wave_cap']=Spec((128,32),partial(liquid.wave_cap,palette=palette),ms,128.)
    SPECS[f'noodle_{material}_body']=Spec((128,64),partial(body,material=material),ms,128.)
SPECS.update({
    'noodle_cistern_water_wave_cap':Spec((128,32),cistern_waterline,120,128.),
    'noodle_cistern_water_body':Spec((128,64),cistern_water_body,120,128.),
    'noodle_water_surface':Spec((128,64),water_surface),
    'noodle_waterfall_sheet':Spec((64,128),falling_sheet),
    'noodle_soda_falling_sheet':Spec((64,128),partial(falling_sheet,material='soda')),
    'noodle_broth_steam':Spec((112,128),steam,240),
})
for kind,size in (('cascade',(188,216)),('terraces',(224,168)),('fountain',(192,192)),('vent',(160,192))):
    SPECS[f'noodle_soda_{kind}_animated']=Spec(size,partial(architecture,kind=kind))

# Preserve the IDs, logical frames, catalog roles and anchors from V13. This
# is intentionally a compatibility migration, not a second foliage art kit.
STATIC_COMPAT = {
    'noodle_sway_willow_broad': (noodle_flat_scenery, 'noodle_flat_willow_broad', 'middle', 'foot'),
    'noodle_sway_willow_slender': (noodle_flat_scenery, 'noodle_flat_willow_slender', 'middle', 'foot'),
    'noodle_sway_curtain_front': (noodle_flat_scenery, 'noodle_flat_curtain_front', 'foreground', 'top'),
    'noodle_sway_curtain_rear': (noodle_flat_scenery, 'noodle_flat_curtain_rear', 'backdrop', 'top'),
    'noodle_sway_hanging_tangle': (noodle_flat_scenery, 'noodle_flat_hanging_tangle', 'foreground', 'top'),
    'noodle_sway_hanging_bough': (noodle_flat_scenery, 'noodle_flat_hanging_bough', 'foreground', 'top'),
    'noodle_sway_drapery': (noodle_cavern_layers, 'noodle_cavern_pasta_drapery', 'foreground', 'top'),
    'noodle_sway_drapery_fine': (noodle_cavern_layers, 'noodle_cavern_pasta_drapery_fine', 'foreground', 'top'),
}


def static_vegetation(frame, density=1, *, art):
    """Old frame requests resolve to the same image; only one frame is published."""
    return art.assemble() if density == 1 else art.preview_frame(density)


for name, (module, base, role, anchor) in STATIC_COMPAT.items():
    art = module.ART[base]
    SPECS[name] = Spec(art.size, partial(static_vegetation, art=art), 240,
                       role=role, frame_count=1, anchor=anchor)


def source_frame(target,row,index,density=1):
    if row!='idle' or type(index) is not int or not 0<=index<FRAMES:raise ValueError(f'{target}: missing {row}[{index}]')
    if type(density) is not int or density not in (1,2,3):raise ValueError('Expected density 1, 2 or 3')
    spec=SPECS[target];return spec.painter(index,density),spec.size


def target(name):
    spec=SPECS[name];w,h=spec.size
    def render(out_dir,**opts):
        def meta(row,i,n):
            anchors={'foot':{'x':w/2,'y':float(h)}}
            if name.endswith('_wave_cap'):
                anchors['surface']={'x':w/2,'y':float(liquid.WATERLINE)}
                anchors['body_seam']={'x':w/2,'y':float(h)}
            if name.endswith('_body') or name.endswith('_sheet'):anchors['stack_top']={'x':w/2,'y':0.}
            if spec.anchor=='top':anchors['attachment']={'x':w/2,'y':0.}
            return {'anchors':anchors}
        out=build_sheet(target=name,rows=[('idle',spec.frame_count,spec.frame_ms)],render_fn=lambda row,i,n:source_frame(name,row,i)[0],frame_size=spec.size,frame_meta_fn=meta,out_dir=Path(out_dir),auto_crop=False,trim=False,row_looping={'idle':spec.frame_count > 1})
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render}


TARGETS={name:target(name) for name in SPECS}
