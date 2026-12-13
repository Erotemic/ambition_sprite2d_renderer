"""Spatial Temple masonry, macaroni vaults and springs for scene authoring.

The artwork is generated in local coordinates. No part of an architectural
model is an image of a projected 3D object. Ground anchors are local Y=0;
water surfaces, trim, lantern brackets and arch thickness are geometry.
"""
from functools import lru_cache
from math import pi

import numpy as np
from PIL import Image

from .spatial_prop import SpatialProp, Surface, cuboid, sweep_tube
from .spatial_architecture import extrude_profile, revolve_profile
from .spatial_noodle import _coordinates, _noise, _rgba


def material(color, density=1, *, seed=5, grain=1., bread=False):
    """A view-independent local material field, continuous at solid corners."""
    color=np.array(color,dtype=float)
    def sample(face,corners):
        x,y,z=_coordinates(corners,density).transpose(2,0,1)
        broad=_noise(x,y,z,23,seed); small=_noise(x,y,z,4.2,seed+7)
        detail=_noise(x,y,z,1.5,seed+14)
        rgb=color+grain*(15*(broad-.5)+8*(small-.5)+4*(detail-.5))[...,None]
        if bread:
            pores=(small<.24)&(detail<.56)
            rgb[pores]-=[38,35,28]
            if face=='top': rgb+=np.array([12,8,2])
        return _rgba(rgb)
    return sample


def tile(color,density=1):
    """Subtle albedo for curved surfaces; no baked directional highlights."""
    n=48*density
    u,v=np.meshgrid(np.arange(n)/n,np.arange(n)/n)
    noise=2.8*np.cos(2*pi*u*4+v*2)+2*np.sin(v*21)+1.5*np.cos(2*pi*u*13-v*8)
    return _rgba(np.asarray(color,dtype=float)+noise[...,None])


def flat(color):
    im=Image.new('RGBA',(2,2),tuple(color))
    return lambda face,corners: im


def scale_faces(faces, scale, offset=(0,0,0)):
    """Uniform positive transform of already-authored faces."""
    from dataclasses import replace
    return tuple(replace(f,corners=tuple(map(tuple,np.asarray(f.corners)*scale+offset))) for f in faces)


def arch_ring(name, rx, ry, ix, iy, y, half_depth, material_factory, *, segments=20):
    """An elliptical arch with a genuine open intrados and extruded depth.

    Wedges meet at common vertices. Their internal radial faces are omitted;
    the outside, inside, front, back and spring end faces enclose the ring.
    """
    t=np.linspace(0,pi,segments+1)
    c,s=np.cos(t),np.sin(t); s[[0,-1]]=0
    outer=np.column_stack((rx*c,y+ry*s)); inner=np.column_stack((ix*c,y+iy*s))
    faces=[]
    for i in range(segments):
        # Counterclockwise: outer right, outer left, inner left, inner right.
        poly=(outer[i],outer[i+1],inner[i+1],inner[i])
        omit=tuple(k for k,internal in ((1,i<segments-1),(3,i>0)) if internal)
        faces.extend(extrude_profile(f'{name}/stone-{i}',poly,-half_depth,half_depth,
                                     material_factory(i),omit_edges=omit))
    return tuple(faces)


def _ring_trim(name, rx, ry, y, depth, color, density, radius=1.7, samples=25, sides=6):
    pts=[(rx*np.cos(a),y+ry*np.sin(a),depth) for a in np.linspace(0,pi,samples)]
    return sweep_tube(name,pts,radius,tile(color,density),sides=sides)


def make_macaroni_arch(density=2):
    # Wide, thick ribbon of macaroni, its ground contacts at the two feet.
    pal=[211,177,111]
    def factory(i):
        delta=2*np.sin(i*1.7)
        return material(np.array(pal)+delta,density,seed=31,grain=.55)
    faces=list(arch_ring('macaroni',104,151,69,117,0,27,factory,segments=28))
    # A narrow extruded rib is a material-specific detail, not a painted edge.
    for z in (-27,27):
        for j,t in enumerate((.28,.70)):
            faces.extend(_ring_trim(f'rib-{z}-{j}',69+35*t,117+34*t,0,z,
                                    (224,190,124),density,radius=1.25,samples=17,sides=6))
    return SpatialProp('natural_macaroni_arch',tuple(faces))


def _column(density, name='column', *, height=212, lantern=False):
    """Square stepped plinth and capital with a genuinely rounded shaft."""
    stone=material((129,145,139),density,seed=11)
    edge=material((163,174,158),density,seed=12)
    glaze=material((76,130,129),density,seed=13,grain=.45)
    gold=material((219,172,89),density,seed=14,grain=.3)
    faces=[]
    # The original visual vocabulary: stone base, glazed trim, gold collar.
    # Every component is bounded by its actual horizontal section.
    for label,r,a,b,mat in (
        ('foot',24,0,5,stone),('plinth',21,5,12,edge),
        ('plinth-glaze',18,12,21,glaze),('base-trim',17,21,24,gold),
        ('neck',16,height-23,height-18,glaze),('capital',21,height-18,height-9,edge),
        ('capital-glaze',23,height-9,height-4,glaze),('cornice',25,height-4,height,gold)):
        faces.extend(cuboid(f'{name}/{label}',(-r,a,-r),(r,b,r),mat))
    # The shaft is a closed lathed section. The profile creates true bevels,
    # a slight taper, and two sets of narrow golden collars.
    base=24.; top=height-23.; span=top-base
    profile=[(0,base),(13.9,base),(13.9,base+2)]
    bands=[]
    for t in (.13,.81):
        y=base+t*span; radius=13.5-2*t
        profile.extend([(radius,y-2),(radius+1.5,y-1),(radius+1.5,y+3),(radius,y+4)])
        bands.append((y-2,y+4))
    profile.extend([(11.6,top-2),(12.5,top),(0,top)])
    shaft=tile((125,142,138),density); collar=tile((222,175,91),density)
    def tex(i):
        a,b=profile[i][1],profile[i+1][1]
        return collar if any(lo<=a and b<=hi for lo,hi in bands) else shaft
    faces.extend(revolve_profile(f'{name}/shaft',profile,tex,sides=16))
    # Shallow longitudinal ribs are actual rounded strips at regular angles.
    for i in range(8):
        t=i*2*pi/8
        r0,r1=13.5,11.6
        q=[(r0*np.cos(t),base+9,r0*np.sin(t)),(r1*np.cos(t),top-8,r1*np.sin(t))]
        faces.extend(sweep_tube(f'{name}/flute-{i}',q,.85,tile((154,169,159),density),sides=6))
    if lantern:
        # Sconce is fastened to the front of the shaft; no freestanding plate
        # or illustrated face. Opaque amber window approximates unlit glass.
        y=base+span*.60
        faces.extend(cuboid(f'{name}/sconce-mount',(-6,y-7,10),(6,y+7,16),gold))
        faces.extend(sweep_tube(f'{name}/sconce-hook',[(0,y,15),(0,y+7,22),(0,y+7,32),(0,y+2,35)],1.8,
                               tile((213,167,86),density),sides=8))
        lamp_y=y-18
        frame=[(0,lamp_y),(5.8,lamp_y),(7,lamp_y+3),(7,lamp_y+20),(5,lamp_y+24),(0,lamp_y+24)]
        amber=tile((251,217,139),density); brass=tile((182,132,64),density)
        faces.extend(revolve_profile(f'{name}/lantern',frame,lambda i:amber if i==2 else brass,center=(0,35),sides=8))
        for j,t in enumerate(np.arange(4)*pi/2):
            x,z=7*np.cos(t),35+7*np.sin(t)
            faces.extend(sweep_tube(f'{name}/lantern-bar-{j}',[(x,lamp_y+2,z),(x,lamp_y+21,z)],.85,brass,sides=6))
    return tuple(faces)


def make_column(density=2, *, lantern=False):
    return SpatialProp('temple_column_lit' if lantern else 'temple_column',_column(density,lantern=lantern))


def make_gateway(density=2):
    # Arch springs at the top of two load-bearing columns. No flat backing
    # across the opening; the camera can see the interior and rear edges.
    faces=[]
    for j,x in enumerate((-89,89)):
        faces.extend(scale_faces(_column(density,f'pier-{j}',lantern=True),.66,(x,0,0)))
    spring=212*.66
    def factory(i):
        base=np.array((145,169,157))+np.array((4,4,3))*((i%3)-1)
        stone=material(base,density,seed=21+i%3,grain=.7)
        def sample(face,corners):
            im=stone(face,corners)
            if face not in ('front','back'):
                return im
            # The joints are specified in local XY. They follow the same
            # radial edges of the voussoirs on both sides of the arch.
            xy=_coordinates(corners,density)[...,:2]
            distance=np.full(xy.shape[:2],np.inf)
            for theta in (pi*i/13,pi*(i+1)/13):
                a=np.array((75*np.cos(theta),spring+49*np.sin(theta)))
                b=np.array((103*np.cos(theta),spring+72*np.sin(theta)))
                edge=b-a
                v=xy-a
                d=np.abs(edge[0]*v[...,1]-edge[1]*v[...,0])/np.linalg.norm(edge)
                distance=np.minimum(distance,d)
            rgba=np.array(im)
            groove=np.exp(-(distance/.72)**2)
            rgba[...,:3]=np.uint8(np.clip(rgba[...,:3].astype(float)-groove[...,None]*32,0,255))
            return Image.fromarray(rgba)
        return sample
    faces.extend(arch_ring('gateway',103,72,75,49,spring,16,factory,segments=13))
    for z in (-16,16):
        for j,(rx,ry) in enumerate(((77,51),(101,70))):
            faces.extend(_ring_trim(f'border-{z}-{j}',rx,ry,spring,z,(226,183,104),density,1.6))
    # Raised keystone in the middle; geometry on both sides.
    for sign in (-1,1):
        a,b=sorted((sign*16,sign*19))
        faces.extend(extrude_profile(f'keystone-{sign}',((-8,spring+51),(8,spring+51),(10,spring+73),(-10,spring+73)),
                                     a,b,material((218,178,99),density,seed=17)))
    # A low relief medallion projects from each keystone. Its image only
    # contains the pattern on that flat face, not a projected solid.
    center_y=spring+62
    def medallion(face,corners):
        x,y,z=_coordinates(corners,density*2).transpose(2,0,1)
        r=np.hypot(x,y-center_y)
        rgb=np.zeros((*x.shape,3))+[228,191,112]
        rgb[np.abs(r-6.6)<.45]=[166,122,63]
        for dy in (-2.6,0,2.6):
            line=(np.abs(y-center_y-dy-1.0*np.sin(x*1.0))<.48)&(np.abs(x)<4.4)
            rgb[line]=[142,103,58]
        return _rgba(rgb)
    poly=tuple((8*np.cos(t),center_y+8*np.sin(t)) for t in np.arange(20)*2*pi/20)
    for sign in (-1,1):
        z0,z1=sorted((sign*19,sign*20.5))
        faces.extend(extrude_profile(f'emblem-{sign}',poly,z0,z1,medallion))
    return SpatialProp('grand_gateway',tuple(faces))


def make_bread_bank(density=2):
    """A broad rear foundation. Convex broken silhouette, real side and top."""
    # Ground plane is top Y=0. A flat crown supports the distant vaults.
    profile=((-120,-128),(120,-128),(120,-14),(110,0),(-110,0),(-120,-14))
    mat=material((186,163,116),density,seed=47,bread=True)
    return SpatialProp('bread_bank',extrude_profile('bank',profile,-62,62,mat))


def water_texture(density):
    n=112*density
    u,v=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n))
    r=np.hypot(u,v); ripples=np.sin(r*53+1.5*np.sin(u*9+v*6))
    rgb=np.array((100,177,165))+ripples[...,None]*np.array((5,11,10))
    rgb[(ripples>.93)&(np.cos(u*23-v*9)>.62)]+=[22,33,26]
    return _rgba(rgb)


def make_spring_terraces(density=2):
    """Three grounded, descending mineral bowls with horizontal soda planes."""
    faces=[]; rock=tile((129,164,149),density); rim=tile((179,200,171),density)
    water=water_texture(density)
    specs=((0,84,43,18),(0,0,39,48),(0,-77,35,81))
    for i,(x,z,r,h) in enumerate(specs):
        # Base reaches lake plane; top profile turns inward to make a real rim.
        profile=((0,0),(r-5,0),(r,5),(r,h-5),(r-1,h),(r-5,h),(r-6,h-3),
                 (r-6,h-9),(0,h-9))
        faces.extend(revolve_profile(f'basin-{i}',profile,lambda j:rim if j in (3,4,5) else rock,
                                      center=(x,z),sides=32))
        # A second closed profile forms the liquid surface, just below the lip.
        faces.extend(revolve_profile(f'water-{i}',((0,h-8),(r-6,h-8),(r-6,h-3.6),(0,h-3.6)),
                                      water,center=(x,z),sides=32))
    # Small cascades between rims and lower pool surfaces. The inclined
    # quads have real positions, alpha and a view-independent ripple texture.
    arr=np.zeros((72*density,22*density,4),dtype=np.uint8)
    v,u=np.mgrid[0:arr.shape[0],0:arr.shape[1]]
    wav=np.sin(u*.65+v*.11)
    arr[...,:3]=np.clip(np.array((143,214,196))+wav[...,None]*16,0,255).astype(np.uint8)
    arr[...,3]=np.uint8(150+35*wav)
    flow=Image.fromarray(arr)
    for i in (1,2):
        _,z,r,h=specs[i]; _,lower_z,lower_r,lower_h=specs[i-1]
        # Starts just beyond the higher lip, ends inside the lower water.
        q=((-8,h-1,z+r-1),(8,h-1,z+r-1),
           (8,lower_h-3.4,lower_z-lower_r+9),(-8,lower_h-3.4,lower_z-lower_r+9))
        faces.append(Surface(f'cascade-{i}',q,flow,two_sided=True))
    return SpatialProp('soda_spring_terraces',tuple(faces))


def make_arch_pedestal(density=2):
    faces=[]
    for label,lower,upper,color in (
        ('foot',(-30,0,-39),(30,8,39),(121,147,135)),
        ('shaft',(-25,8,-35),(25,132,35),(136,157,142)),
        ('collar',(-28,132,-38),(28,137,38),(196,168,104)),
        ('crown',(-32,137,-41),(32,142,41),(92,137,130))):
        faces.extend(cuboid(label,lower,upper,material(color,density,seed=52)))
    return SpatialProp('arch_pedestal',tuple(faces))


def make_soda_cascade(density=2):
    """Mineral fountain with a true pool, raised source and falling sheet."""
    rock=tile((126,158,144),density); rim=tile((185,201,171),density)
    water=water_texture(density); faces=[]
    for label,z,r,h in (('catch',26,37,14),('source',-22,21,99)):
        profile=((0,0),(r-4,0),(r,4),(r,h-5),(r,h),(r-4,h),(r-5,h-3),(r-5,h-7),(0,h-7))
        faces.extend(revolve_profile(label,profile,lambda i:rim if i in (3,4,5) else rock,center=(0,z),sides=20))
        faces.extend(revolve_profile(label+'-water',((0,h-6),(r-5,h-6),(r-5,h-3.6),(0,h-3.6)),water,center=(0,z),sides=20))
    n=96*density
    v,u=np.mgrid[0:n,0:20*density]
    wave=np.sin(u*.75+v*.08)
    rgba=np.zeros((*wave.shape,4),dtype=np.uint8)
    rgba[...,:3]=np.uint8(np.clip(np.array([142,210,194])+18*wave[...,None],0,255))
    rgba[...,3]=np.uint8(153+35*wave)
    q=((-8,98,-2),(8,98,-2),(8,10,22),(-8,10,22))
    faces.append(Surface('falling-soda',q,Image.fromarray(rgba),two_sided=True))
    return SpatialProp('soda_cascade',tuple(faces))


MODELS={'natural_macaroni_arch':make_macaroni_arch,'temple_column':make_column,
        'temple_column_lit':lambda density:make_column(density,lantern=True),
        'grand_gateway':make_gateway,'bread_bank':make_bread_bank,
        'soda_spring_terraces':make_spring_terraces,'arch_pedestal':make_arch_pedestal,
        'soda_cascade':make_soda_cascade}


@lru_cache(maxsize=12)
def build(name,density=2):
    if type(density) is not int or not 1<=density<=4:
        raise ValueError('Texture density must be an integer from 1 to 4')
    return MODELS[name](density)
