"""Short, tileable soda loops, following Mary-O's separate lava cap/body.

A fixed waterline anchors all surface parts. No simulation, moving collision,
projected top planes or baked shadows: these are ordinary XY flipbooks.
The eight-frame clock is shared by cap and foam; body and free plumes may
be phase shifted independently. All raster samples are in logical units.
"""
from dataclasses import dataclass
from math import pi, tau, sin
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet

FRAMES = 8
FRAME_MS = 120
PERIOD = 128
WATERLINE = 18
CAP_HEIGHT = 32
BODY_HEIGHT = 64


@dataclass(frozen=True)
class LiquidPalette:
    base: tuple[int, int, int]
    dark: tuple[int, int, int]
    light: tuple[int, int, int]
    crest: tuple[int, int, int]
    foam: tuple[int, int, int]
    amplitude: float = 2.6


SODA = LiquidPalette((65, 128, 120), (36, 82, 83), (116, 182, 161),
                     (169, 224, 196), (233, 245, 213))


def coordinates(size, density):
    w, h = size
    y, x = np.mgrid[:h*density, :w*density]
    return (x + .5) / density, (y + .5) / density


def rgba(rgb, alpha):
    rgb = np.broadcast_to(np.asarray(rgb, dtype=float), (*alpha.shape, 3))
    return Image.fromarray(np.rint(np.clip(np.dstack((rgb, alpha*255)), 0, 255)).astype('uint8'), 'RGBA')


def over(image, color, alpha):
    image.alpha_composite(rgba(color, np.clip(alpha, 0, 1)))


def wrap_delta(x, center, period):
    return (x - center + period/2) % period - period/2


def waterline(x, p, palette=SODA):
    u = tau*x/PERIOD
    return WATERLINE + palette.amplitude*(.77*np.sin(u-p) + .23*np.sin(3*u+p+.8))


def _phase(frame):
    return tau*(frame % FRAMES)/FRAMES


def _bubble(image, x, y, xc, yc, radius, life, palette=SODA, *, period=None, density=1):
    dx = x-xc if period is None else wrap_delta(x, xc, period)
    dy = y-yc
    dist = np.hypot(dx, dy)
    # Thin bright rim, clear interior, and a small traveling specular mark.
    aa = max(.34, .72/density)
    rim = np.clip((.57+aa-abs(dist-radius))/aa, 0, 1)
    inside = np.clip((radius-dist)/max(radius,.1), 0, 1)
    glint = np.exp(-((dx+radius*.40)/max(.45,radius*.31))**2
                   -((dy+radius*.45)/max(.45,radius*.25))**2)
    over(image, palette.light, .13*life*inside)
    over(image, palette.crest, .75*life*rim)
    over(image, palette.foam, .95*life*glint)


def wave_cap(frame, density=1, palette=SODA):
    x,y = coordinates((PERIOD,CAP_HEIGHT),density)
    p = _phase(frame)
    d = y-waterline(x,p,palette)
    cover = np.clip(d*density+.5,0,1)
    im = rgba(palette.base, cover)
    # Bands follow the moving wave, not a painted perspective surface.
    over(im,palette.light,cover*.70*np.exp(-((d-2.8)/2.3)**2))
    over(im,palette.crest,cover*.91*np.exp(-((d-.7)/.78)**2))
    over(im,palette.dark,cover*.17*np.exp(-((d-6.8)/2.1)**2))
    # Guarantee an exact compositional join, independent of phase or density.
    arr = np.array(im); arr[-density:,:,:] = (*palette.base,255)
    return Image.fromarray(arr,'RGBA')


def liquid_body(frame, density=1, palette=SODA):
    x,y = coordinates((PERIOD,BODY_HEIGHT),density)
    p = _phase(frame)
    u,v = tau*x/PERIOD,tau*y/BODY_HEIGHT
    edge = np.clip(np.minimum(y-1,BODY_HEIGHT-1-y)/6,0,1)
    im = rgba(palette.base, np.ones_like(x))
    drift = np.sin(3*u+1.7*np.sin(v+p)-p)
    over(im,palette.dark,edge*.24*(.5+.5*np.sin(v+p))**2)
    over(im,palette.light,edge*.19*np.maximum(drift,0)**4*np.maximum(0,np.sin(4*v-p))**2)
    # Small submerged carbonation tracks. Fade before either body seam.
    rng=Random(934)
    for i in range(23):
        xc=rng.uniform(0,PERIOD); base=rng.random(); r=rng.uniform(.65,1.9)
        t=(p/tau+base)%1
        yc=BODY_HEIGHT*(1-t)
        life=sin(pi*t)**2*float(np.clip((min(yc,BODY_HEIGHT-yc)-r-2)/5,0,1))
        _bubble(im,x,y,xc+1.4*sin(tau*t+i),yc,r,life*.62,palette,period=PERIOD,density=density)
    arr=np.array(im);arr[:density]=(*palette.base,255);arr[-density:]=(*palette.base,255)
    return Image.fromarray(arr,'RGBA')


def foam_strip(frame,density=1,palette=SODA):
    x,y=coordinates((PERIOD,CAP_HEIGHT),density)
    p=_phase(frame);im=Image.new('RGBA',(PERIOD*density,CAP_HEIGHT*density))
    # Sparse foam islands travel a little along the crest. Every cell wraps
    # in X and has a periodic birth/death envelope, including at the loop seam.
    rng=Random(271)
    for _ in range(19):
        center=rng.choice((15,49,93,117));xc=(center+rng.uniform(-9,9)+3*sin(p+center))%PERIOD
        t=(p/tau+rng.random())%1; r=rng.uniform(.85,2.8)*(.68+.32*sin(pi*t))
        yc=float(waterline(xc,p,palette))+rng.uniform(-1,2)
        life=.46+.54*sin(pi*t)**2
        dx=wrap_delta(x,xc,PERIOD);dy=y-yc
        disk=np.clip((r-np.hypot(dx,dy*1.15))*density+.5,0,1)
        over(im,palette.crest,.88*life*disk)
        highlight=np.clip((r*.51-np.hypot(dx+r*.18,dy+r*.28))*density+.5,0,1)
        over(im,palette.foam,.95*life*highlight)
    # A few surface bubbles rise, expand, then vanish into a short pop.
    for i,xc in enumerate((22,73,110)):
        t=(p/tau+i/3+.11)%1;r=1.2+1.7*t
        yc=float(waterline(xc,p,palette))-2-6*t
        _bubble(im,x,y,xc,yc,r,sin(pi*t)**1.6,palette,period=PERIOD,density=density)
    return im


def fizz_plume(frame,density=1,palette=SODA):
    size=(144,160); x,y=coordinates(size,density);p=_phase(frame)
    im=Image.new('RGBA',tuple(n*density for n in size));rng=Random(819)
    # Staggered short rising tracks at many heights. No per-frame reseeding.
    for center,height,count in ((40,92,9),(89,127,12),(111,64,7)):
        for j in range(count):
            base=rng.uniform(0,height-25);distance=rng.uniform(17,29)
            offset=rng.random(); side=rng.uniform(-10,10);r=rng.uniform(1.15,3.7)
            t=(p/tau+offset)%1; rise=base+distance*t
            yc=size[1]-10-rise;xc=center+side+3*sin(rise*.10+j)
            _bubble(im,x,y,xc,yc,r*(.85+.35*t),sin(pi*t)**1.35,palette,density=density)
    return im


def foam_patch(frame,density=1,palette=SODA):
    size=(176,80);x,y=coordinates(size,density);p=_phase(frame)
    im=Image.new('RGBA',tuple(n*density for n in size));rng=Random(17)
    for center,span in ((35,38),(90,55),(139,34)):
        for j in range(14):
            a=rng.uniform(-1,1);xc=center+a*span/2+1.6*sin(p+j)
            t=(p/tau+rng.random())%1;r=rng.uniform(1.2,3.8)*(.67+.33*sin(pi*t))
            yc=67-rng.uniform(2,10)*(1-a*a)+.8*sin(p+j)
            dist=np.hypot(x-xc,(y-yc)*1.12)
            over(im,palette.crest,(.62+.34*sin(pi*t)**2)*np.clip((r-dist)*density+.5,0,1))
            glint=np.hypot(x-xc+r*.24,y-yc+r*.22)
            over(im,palette.foam,.89*np.clip((r*.39-glint)*density+.5,0,1))
        for i in range(4):
            xc=center+rng.uniform(-span*.31,span*.31); t=(p/tau+rng.random())%1
            _bubble(im,x,y,xc,55-21*t,rng.uniform(1.25,2.8),sin(pi*t)**1.5,palette,density=density)
    return im


# Fixed canvas publication is essential for tile registration and a fixed
# waterline. Baked flipbooks are intentional: deformations do not need rigs.
SPECS={
    'noodle_soda_wave_cap':((PERIOD,CAP_HEIGHT),wave_cap),
    'noodle_soda_body':((PERIOD,BODY_HEIGHT),liquid_body),
    'noodle_soda_foam_strip':((PERIOD,CAP_HEIGHT),foam_strip),
    'noodle_soda_fizz_plume':((144,160),fizz_plume),
    'noodle_soda_foam_patch':((176,80),foam_patch),
}


def source_frame(target,row,index,density=1):
    if row!='idle' or type(index) is not int or not 0<=index<FRAMES:
        raise ValueError(f'{target}: missing {row}[{index}]')
    if type(density) is not int or density not in (1,2,3):
        raise ValueError('Expected density 1, 2 or 3')
    size,painter=SPECS[target]
    return painter(index,density),size


def target(name):
    size,_=SPECS[name]
    def render(out_dir,**opts):
        def meta(row,i,n):
            w,h=size
            anchors={'foot':{'x':w/2,'y':float(h)}}
            if name in ('noodle_soda_wave_cap','noodle_soda_foam_strip'):
                anchors['surface']={'x':w/2,'y':float(WATERLINE)}
            if name=='noodle_soda_wave_cap':anchors['body_seam']={'x':w/2,'y':float(h)}
            if name=='noodle_soda_body':anchors['stack_top']={'x':w/2,'y':0.}
            return {'anchors':anchors}
        out=build_sheet(target=name,rows=[('idle',FRAMES,FRAME_MS)],
                        render_fn=lambda row,i,n:source_frame(name,row,i)[0],
                        frame_size=size,frame_meta_fn=meta,out_dir=Path(out_dir),
                        auto_crop=False,trim=False,row_looping={'idle':True})
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render}


TARGETS={name:target(name) for name in SPECS}
