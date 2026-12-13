"""First spatial Noodle assets. Textures contain material detail, not perspective."""
from functools import lru_cache
from random import Random

import numpy as np
from PIL import Image

from .spatial_prop import SpatialProp, Surface, Triangle, cuboid, beam, sweep_tube


def _coordinates(corners, density):
    q=np.asarray(corners,dtype=float)
    w,h=(max(2,round(np.linalg.norm(v)*density)) for v in (q[1]-q[0],q[3]-q[0]))
    u=(np.arange(w)+.5)/w; v=(np.arange(h)+.5)/h
    return q[0]+u[None,:,None]*(q[1]-q[0])+v[:,None,None]*(q[3]-q[0])


def _rgba(rgb):
    return Image.fromarray(np.uint8(np.clip(rgb,0,255))).convert('RGBA')


def _noise(x, y, z, size, seed):
    """Sample a continuous, seeded value field in local world coordinates."""
    a,b,c = x/size,y/size,z/size
    i,j,k = np.floor(a),np.floor(b),np.floor(c)
    u,v,w = a-i,b-j,c-k
    u,v,w = (t*t*(3-2*t) for t in (u,v,w))
    value = np.zeros_like(x)
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                h = np.sin((i+dx)*127.1+(j+dy)*311.7+(k+dz)*74.7+seed*19.3)*43758.5453
                value += (h-np.floor(h))*(u if dx else 1-u)*(v if dy else 1-v)*(w if dz else 1-w)
    return value


def lasagna(density=2):
    """World-space baked pasta, cheese, ricotta and spinach strata."""
    def material(face,corners):
        xyz=_coordinates(corners,density); x,y,z=xyz.transpose(2,0,1)
        broad=_noise(x,y,z,38,3); medium=_noise(x,y,z,9,7)
        grain=_noise(x,y,z,1.65,11); pores=_noise(x,y,z,3.5,16)
        if face in ('top','bottom'):
            rgb=np.zeros((*x.shape,3))+[239,212,148]
            rgb+=(25*(broad-.5)+11*(medium-.5)+8*(grain-.5))[...,None]
            toasted=np.clip((medium+.32*broad-.8)*4,0,.75)
            rgb=rgb*(1-toasted[...,None])+np.array([169,115,60])*toasted[...,None]
            herbs=(pores>.77)&(grain>.49)
            rgb[herbs]=[116,139,68]
            pits=(pores<.20)&(grain<.45)
            rgb[pits]-=[32,30,22]
            return _rgba(rgb)
        # Uneven strata meet at corners because their phase is a world field.
        # The filling has broad pockets and smaller curds, not just stripes.
        phase=np.mod(-y+2.2*np.sin(x*.035+z*.037)+5*(broad-.5)+2*(medium-.5),29)
        colors=np.array([[229,192,116],[245,218,152],[250,231,185],
                         [109,133,73],[192,194,124],[238,213,155],[191,139,73]],dtype=float)
        ix=np.searchsorted([2.4,6.3,14.1,19.1,22.1,27.2],phase)
        rgb=colors[ix].copy()
        rgb+=(20*(broad-.5)+14*(medium-.5)+10*(grain-.5))[...,None]
        filling=ix==2
        curds=filling&(pores>.59); rgb[curds]+=np.array([5,10,18])
        holes=filling&(pores<.24); rgb[holes]-=np.array([29,33,24])
        leaves=(ix==3)&(medium>.58); rgb[leaves]-=[21,14,13]
        edge=np.minimum.reduce([np.abs(phase-t) for t in (2.4,6.3,14.1,19.1,22.1,27.2)])
        rgb-= (np.exp(-edge*edge/0.6)*9)[...,None]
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
    """Transverse fettuccine strips, gently irregular and pale gold."""
    def material(face,corners):
        xyz=_coordinates(corners,density);x,y,z=xyz.transpose(2,0,1)
        phase=np.mod(x+280+1.3*np.sin(z*.08+x*.017),11.2)
        color=np.zeros((*x.shape,3))+[246,220,157]
        edge=np.exp(-np.minimum(phase,11.2-phase)**2/.38)
        color-=edge[...,None]*[34,30,23]
        color+=(5*np.sin(phase*np.pi/11.2)+5*(_noise(x,y,z,9,12)-.5))[...,None]
        return _rgba(color)
    return material


def _strand_texture(color, density):
    """Subtle lengthwise color variation, without a painted highlight."""
    n=64*density
    v=np.linspace(0,1,n)
    rgb=np.zeros((n,4,3))+color
    rgb+=(2.5*np.sin(v*12)+1.5*np.sin(v*37))[:,None,None]
    return _rgba(rgb)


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
    rail_texture=_strand_texture([250,216,142],density)
    for z, height in ((-49,43),(49,19)):
        for i,x in enumerate(range(-270,271,90)):
            faces.extend(sweep_tube(f'post-{z}-{i}',[(x,-3,z),(x,height+4,z)],3.2,rail_texture,sides=8))
            faces.extend(cuboid(f'collar-{z}-{i}',(x-4.5,0,z-4.5),(x+4.5,4,z+4.5),_flat('#c69e56'),omit=('bottom',)))
        for rail_h in ((height,height-13) if z<0 else (height,)):
            xs=np.linspace(-270,270,25)
            points=[(x,rail_h-3.8*np.sin(np.pi*(x+270)/90)**2,z) for x in xs]
            faces.extend(sweep_tube(f'rail-{z}-{rail_h}',points,2.3,rail_texture,sides=6))
    return SpatialProp('spaghetti_bridge',tuple(faces))


def make_landing(density=2):
    """Keep the walking surface flat. Recess the cliff faces below it."""
    material=lasagna(density)
    faces=[]
    for face in cuboid('strata',(-180,-270,-108),(180,0,108),material):
        if face.name.endswith(('/top','/bottom')):
            faces.append(face)
            continue
        q=np.asarray(face.corners); normal=face.normal
        rows,cols=8,10
        vertices={}
        for j in range(rows+1):
            v=j/rows
            for i in range(cols+1):
                u=i/cols
                pos=q[0]+u*(q[1]-q[0])+v*(q[3]-q[0])
                if i not in (0,cols) and j not in (0,rows):
                    x,y,z=pos
                    recess=14*_noise(x,y,z,45,31)+5*_noise(x,y,z,17,22)
                    # Keep the top lip and corners at the authored bounds.
                    pos=pos-normal*recess*min(1,v*6)
                vertices[i,j]=(tuple(pos),(u,v))
        for j in range(rows):
            for i in range(cols):
                for k,inds in enumerate((((i,j),(i+1,j),(i+1,j+1)),
                                         ((i,j),(i+1,j+1),(i,j+1)))):
                    corners,uv=zip(*(vertices[ind] for ind in inds))
                    faces.append(Triangle(f'{face.name}/{i}-{j}-{k}',corners,face.texture,uv))
    return SpatialProp('lasagna_landing',tuple(faces))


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


def make_pasta_arch(density=2):
    """A bundle of curved noodles. Individual strands have actual depth."""
    faces=[]
    for i in range(7):
        rng=Random(112+i)
        tex=_strand_texture([246+i%3*3,216+i%3*3,145+i%3*3],density)
        theta=np.linspace(0,np.pi,36)
        rx=207+11*(i%4-1.5); ry=295+10*(i%4-1.5)
        z=-20+7*i
        pts=[(rx*np.cos(t)+3*np.sin(t*5+i),ry*np.sin(t),z+6*np.sin(3*t+i*.9)) for t in theta]
        faces.extend(sweep_tube(f'arch-{i}',pts,5.8+rng.uniform(-.5,.5),tex,sides=10))
    return SpatialProp('pasta_arch',tuple(faces))


def make_hanging_noodles(density=2, *, mirror=False):
    """An irregular corner canopy of long, independently curved strands."""
    faces=[]; rng=Random(822 if mirror else 831)
    for i in range(9):
        x=rng.uniform(-67,67); length=rng.uniform(105,255); z=rng.uniform(-42,42)
        sway=rng.uniform(12,44); phase=rng.uniform(0,6.28)
        t=np.linspace(0,1,19)
        points=[(x+sway*np.sin(phase+v*4.4)*v, -length*v,
                 z+18*np.sin(v*4.1+phase)*v) for v in t]
        radius=rng.uniform(2.2,4.5)*(1-.15*t**4)
        color=[rng.randint(239,251),rng.randint(204,225),rng.randint(132,158)]
        faces.extend(sweep_tube(f'hanging-{i}',points,radius,_strand_texture(color,density),sides=8))
    return SpatialProp('hanging_noodles_right' if mirror else 'hanging_noodles_left',tuple(faces))


def make_draped_noodles(density=2):
    """A loose draped bundle, with varied sag and cross-plane curvature."""
    faces=[]; rng=Random(114)
    for i in range(8):
        sag=rng.uniform(24,85); z=rng.uniform(-25,25)
        points=[(-155+310*t, -sag*np.sin(np.pi*t)+7*np.sin(5*t+i),
                 z+13*np.sin(t*4+i)) for t in np.linspace(0,1,22)]
        faces.extend(sweep_tube(f'drape-{i}',points,rng.uniform(2.1,3.6),
                               _strand_texture([248,218,151],density),sides=6))
    return SpatialProp('draped_noodles',tuple(faces))


def make_soda_lake(density=2):
    """A broad horizontal water surface with world-space ripples and foam."""
    def water(_,corners):
        xyz=_coordinates(corners,density*.45); x,y,z=xyz.transpose(2,0,1)
        broad=_noise(x,y,z,86,8); ripple=np.sin(z*.19+3*_noise(x,y,z,58,12)+.35*np.sin(x*.08))
        rgb=np.zeros((*x.shape,3))+[67,135,130]
        rgb+=(23*(broad-.5)+5*ripple)[...,None]
        glint=(ripple>.94)&(_noise(x,y,z,29,18)>.58)
        rgb[glint]+=[24,40,34]
        return _rgba(rgb)
    q=((-750,0,-650),(750,0,-650),(750,0,220),(-750,0,220))
    return SpatialProp('soda_lake',(Surface('water',q,water('top',q),two_sided=True),))


MODELS={'spaghetti_bridge':make_bridge,'lasagna_landing':make_landing,'lasagna_staircase':make_stairs,
        'pasta_arch':make_pasta_arch,'hanging_noodles_left':make_hanging_noodles,
        'hanging_noodles_right':lambda density:make_hanging_noodles(density,mirror=True),
        'draped_noodles':make_draped_noodles,'soda_lake':make_soda_lake}


@lru_cache(maxsize=12)
def build(name, density=2):
    if not 1 <= density <= 4 or type(density) is not int:
        raise ValueError('Texture density must be an integer from 1 to 4')
    return MODELS[name](density)
