"""First spatial Noodle assets. Textures contain material detail, not perspective."""
from functools import lru_cache
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from .spatial_prop import SpatialProp, Surface, cuboid, beam


def _coordinates(corners, density):
    q=np.asarray(corners,dtype=float)
    w,h=(max(2,round(np.linalg.norm(v)*density)) for v in (q[1]-q[0],q[3]-q[0]))
    u=(np.arange(w)+.5)/w; v=(np.arange(h)+.5)/h
    return q[0]+u[None,:,None]*(q[1]-q[0])+v[:,None,None]*(q[3]-q[0])


def _rgba(rgb):
    return Image.fromarray(np.uint8(np.clip(rgb,0,255))).convert('RGBA')


def lasagna(density=2):
    """White lasagna: continuous strata on all sides, independent top material."""
    def material(face,corners):
        xyz=_coordinates(corners,density); x,y,z=xyz.transpose(2,0,1)
        # Position-based variation makes the layers meet at shared corners.
        wave=2.4*np.sin(x*.055+z*.039)+1.1*np.sin(x*.12-z*.083)
        grain=2.3*np.sin(x*1.63+z*.93+y*1.21)+1.8*np.sin(x*3.3-z*2.3+y*2.19)
        if face in ('top','bottom'):
            rgb=np.zeros((*x.shape,3))+[231,202,132]
            rgb+= (4*np.sin(x*.09)*np.cos(z*.08)+grain)[...,None]
            # Baked cheese with small toasted spots and herb flakes.
            im=_rgba(rgb); d=ImageDraw.Draw(im); rng=Random(209)
            w,h=im.size
            for _ in range(max(1,w*h//180)):
                a,b=rng.randrange(w),rng.randrange(h); r=rng.uniform(.45,2.5)*density
                color=rng.choice(['#c99b52','#e6b866','#f6dba0','#88904d','#a0a55a'])
                d.ellipse((a-r,b-r*.5,a+r,b+r*.5),fill=color)
            return im
        # Vary filling width gently instead of repeating flat stripes.
        phase=np.mod(y+wave+1.6*np.sin(x*.017-z*.04),23)
        colors=np.array([[201,151,78],[236,201,125],[247,228,177],
                         [102,128,70],[180,188,112],[232,212,157]],dtype=float)
        ix=np.searchsorted([2.0,5.8,12.0,16.4,18.8],phase)
        rgb=colors[ix]+grain[...,None]
        rgb+= (2*np.sin(x*.14+z*.11))[...,None]
        return _rgba(rgb)
    return material


def pasta(density=2):
    """Smooth golden dry pasta. No baked highlights that imply a camera."""
    def material(face,corners):
        xyz=_coordinates(corners,density);x,y,z=xyz.transpose(2,0,1)
        rgb=np.zeros((*x.shape,3))+[240,200,116]
        rgb+=(2.1*np.sin(x*.22+y*.15+z*.08)+1.4*np.sin(x*1.6+z*2.2+y*1.1))[...,None]
        return _rgba(rgb)
    return material


def bridge_deck(density=2):
    """A tightly laid bed of transverse flat pasta strips."""
    def material(face,corners):
        xyz=_coordinates(corners,density);x,y,z=xyz.transpose(2,0,1)
        phase=np.mod(x+280,14)
        color=np.zeros((*x.shape,3))+[242,213,149]
        # Narrow grooves trace the real transverse strips on both fascia and top.
        edge=np.exp(-np.minimum(phase,14-phase)**2/1.1)
        color-=edge[...,None]*[42,37,24]
        rounded=5*np.sin(phase*np.pi/14)
        color+=rounded[...,None]
        color+=(3*np.sin(x*.32+z*.19)+2*np.sin(z*1.2+y*.5))[...,None]
        if face in ('front','back'):
            color-=np.mod(-y,7)[...,None]*.7
        return _rgba(color)
    return material


def _flat(color):
    image=Image.new('RGBA',(2,2),color)
    return lambda face,corners:image


def make_bridge(density=2):
    """Local origin is center of the walking surface. The deck is 560 x 104."""
    material=pasta(density); deck=bridge_deck(density)
    faces=list(cuboid('deck',(-280,-14,-52),(280,0,52),deck))
    # Underside longitudinal runners and end sockets attach to both landings.
    # Paired rounded noodles run along each edge of the deck. Their actual
    # cross section turns with the camera. End faces are inside the landings.
    for z in (-46,46):
        for y in (-17,-23):
            faces.extend(beam(f'runner-{z}-{y}',(-280,y,z),(280,y,z),3.5,material,8))
    for z, height in ((-49,43),(49,23)):
        for i,x in enumerate(range(-270,271,90)):
            # Round pasta posts sit in small ceramic sockets.
            faces.extend(beam(f'post-{z}-{i}',(x,-6,z),(x,height+3,z),3.4,material,8))
            faces.extend(cuboid(f'collar-{z}-{i}',(x-5,0,z-5),(x+5,5,z+5),_flat('#c69e56'),omit=('bottom',)))
            faces.extend(cuboid(f'cap-{z}-{i}',(x-3.5,height+2,z-3.5),(x+3.5,height+5,z+3.5),material))
        # Slightly sloped spans form a shallow hanging noodle. Adjacent
        # segments overlap at the bend so there is no gap in the silhouette.
        for rail_h in ((height,height-12) if z<0 else (height,)):
            for i,x in enumerate(range(-270,270,90)):
                pts=[(x,rail_h,z),(x+22.5,rail_h-3.0,z),(x+67.5,rail_h-3.0,z),(x+90,rail_h,z)]
                for j,(a,b) in enumerate(zip(pts,pts[1:])):
                    a=np.array(a);b=np.array(b);v=b-a;v=v/np.linalg.norm(v)
                    faces.extend(beam(f'rail-{z}-{rail_h}-{i}-{j}',a-v*.8,b+v*.8,2.6,material,8))
    return SpatialProp('spaghetti_bridge',tuple(faces))


def make_landing(density=2):
    """Local origin is center of the walk surface, not bottom of a sprite."""
    return SpatialProp('lasagna_landing',cuboid('strata',(-180,-270,-108),(180,0,108),lasagna(density)))


def make_stairs(density=2):
    """Three stairs with real tread and riser surfaces. Origin at first tread."""
    faces=[]; material=lasagna(density)
    # Adjacent boxes share boundaries. Emit only the exposed riser, not
    # duplicate faces inside the adjoining blocks.
    for i in range(3):
        x=-108+72*i; y=i*30
        omit=tuple(face for face,internal in (('left',i>0),('right',i<2)) if internal)
        faces.extend(cuboid(f'step-{i}',(x,-24,-58),(x+72,y,58),material,omit=omit))
        if i:
            q=((x,y,-58),(x,y,58),(x,y-30,58),(x,y-30,-58))
            faces.append(Surface(f'step-{i}/riser',q,material('left',q)))
    return SpatialProp('lasagna_staircase',tuple(faces))


MODELS={'spaghetti_bridge':make_bridge,'lasagna_landing':make_landing,'lasagna_staircase':make_stairs}


@lru_cache(maxsize=12)
def build(name, density=2):
    if not 1 <= density <= 4 or type(density) is not int:
        raise ValueError('Texture density must be an integer from 1 to 4')
    return MODELS[name](density)
