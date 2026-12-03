"""A continuous, material-mapped axial skin for the monitor family.

The spine and its section radii are authored in body space. A single
outline is applied to the projected skin, not to its individual sections.
The axial surface is sampled together with the independently authored head
and jaw; the limbs remain separate runtime parts. This uses the existing
orthographic cartoon projection, not perspective or geometric lighting.
"""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter

from ...core.curves import catmull_rom


RING_SIDES = 32


def material_length(s, tail_n):
    return tail_n*s.tail_segment + 1.59*s.half_body + sum(s.neck_lengths) + .28*s.skull_length


def skin_sections(art, pose):
    """(center, dorsal radius, lateral radius, material distance).

    The skeletal neck and tail are unchanged. There are no independent
    closed torso, neck or tail caps at their junctions. A short tapered
    overlap under the skull accommodates its separately posed jaw/head.
    """
    s = art.s
    tail = art.tail_geometry(pose)
    neck, pitch = art.neck_geometry(pose)
    n = len(tail)-1
    tail_length = n*s.tail_segment
    controls = []
    for j in range(n, -1, -1):
        u = j/n
        # Give the proximal tail a broad muscular base, with a gradual
        # continuation into the pelvic cross sections, not an inserted tube.
        r = .35+s.tail_height*(1-u)**1.38
        w = .35+s.tail_width*(1-u)**1.38
        if j == 0:
            r = max(r, .79*s.body_height)
            w = max(w, .70*s.body_width)
        controls.append((*tail[j], r, w, (n-j)*s.tail_segment))
    for u, height, width, center_y in [
        (-.64, .90, .88, .13), (-.42, .99, .98, .035),
        (-.18, 1.035, 1.04, 0.), (.08, 1.045, 1.05, 0.),
        (.32, .99, 1.00, -.035), (.54, .92, .93, -.10),
    ]:
        center = art.root_point(pose, 0, center_y*s.body_height, u*s.half_body)
        controls.append((*center, height*s.body_height, width*s.body_width,
                         tail_length+(u+.83)*s.half_body))
    neck_start = tail_length+1.59*s.half_body
    d = neck_start
    for j, (center, r, w) in enumerate(zip(neck,
            (s.neck_width*1.24, s.neck_width*.91, s.neck_width*.68),
            (s.neck_width*1.04, s.neck_width*.85, s.neck_width*.69))):
        if j:
            d += s.neck_lengths[j-1]
        controls.append((*center, r, w, d))
    # An internal overlap under the head, without adding to the skeleton's
    # measured neck length. It fills the skull connection without a seam.
    a = math.radians(pitch)
    for f, radius in ((.15, .53), (.28, .06)):
        length = f*s.skull_length
        center = (neck[-1][0], neck[-1][1]+length*math.sin(a),
                  neck[-1][2]+length*math.cos(a))
        controls.append((*center, radius*s.neck_width, radius*s.neck_width, d+length))

    # Uniformly sampled control intervals (no gaps or independent seam
    # normals); material distance stays monotone even at tight bends.
    sections = []
    for j, (a,b) in enumerate(zip(controls, controls[1:])):
        steps = max(2, math.ceil((b[-1]-a[-1])/3.0))
        before = controls[max(0,j-1)]
        after = controls[min(len(controls)-1,j+2)]
        for k in range(steps):
            t = k/steps
            v = [catmull_rom(before[l],a[l],b[l],after[l],t) for l in range(5)]
            # Avoid overshoot of taper and maintain a positive radius.
            for l in (3,4):
                v[l] = max(.25,min(max(a[l],b[l]),max(min(a[l],b[l]),v[l])))
            sections.append((*v, a[-1]+(b[-1]-a[-1])*t))
    sections.append(controls[-1])
    return np.array(sections, dtype=float)


def _unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-8)


def skin_mesh(sections):
    """One shared ring at each cross section, including both junctions."""
    centers = sections[:,:3]
    tangent = _unit(np.gradient(centers,axis=0))
    lateral = _unit(np.cross((0.,1.,0.),tangent))
    dorsal = _unit(np.cross(lateral,tangent))
    theta = np.linspace(0,math.tau,RING_SIDES+1)
    return (centers[:,None,:] +
            (dorsal*sections[:,3:4])[:,None,:]*np.cos(theta)[None,:,None] +
            (lateral*sections[:,4:5])[:,None,:]*np.sin(theta)[None,:,None])


def _rgb(c):
    return np.asarray(ImageColor.getrgb(c),dtype=float)


@lru_cache(maxsize=16)
def skin_texture(s, tail_n):
    """The same pigment and belly stripe cross the neck and tail roots.

    U measures distance along the rest anatomy, V the circumferential angle.
    This means spots and bands move with the skin rather than slide across
    it when the tail bends or the lizard turns.
    """
    length = material_length(s,tail_n)
    w,h = math.ceil(length*4)+1, 257
    tail = tail_n*s.tail_segment
    body = 1.59*s.half_body
    u = np.linspace(0,length,w)
    # V=0 is the dorsal midline, V=1 wraps to the same line.
    theta = np.minimum(np.linspace(0,math.tau,h),np.linspace(math.tau,0,h))
    pixels = np.broadcast_to(_rgb(s.hide),(h,w,3)).copy()
    pixels[theta<.73] = _rgb(s.light)
    pixels[theta>1.84] = _rgb(s.shade)
    # Continue the light underside over the throat and into the tail base,
    # gradually suppress it on the distal tail.
    fade = np.clip((u-(tail-35))/29,0,1)
    pixels[theta>2.16] = _rgb(s.shade)*(1-fade[None,:,None])+_rgb(s.belly)*fade[None,:,None]
    # Deliberately keep transverse bands away from the anatomical junction.
    band_spacing = 12.8 if s.pattern=='ocelli' else 15.5
    band_color = _rgb('#a69d6a' if s.pattern=='ocelli' else s.shade)
    for x in np.arange(6,tail-19,band_spacing):
        inside = (u>=x)&(u<x+(2.6 if s.pattern=='ocelli' else 2.2))
        mix = .70 if s.pattern=='ocelli' else .48
        pixels[:,inside] = pixels[:,inside]*(1-mix)+band_color*mix
    im = Image.fromarray(np.uint8(np.clip(pixels,0,255)), 'RGB')
    draw = ImageDraw.Draw(im)
    # Markings span the pelvic and shoulder joins, with the same material
    # coordinates and no region boundary. Smaller spots on the neck.
    x0=tail-13
    step=9.3 if s.pattern=='ocelli' else 11.3
    for j,x in enumerate(np.arange(x0,tail+body+sum(s.neck_lengths)-2,step)):
        neck_frac=np.clip((x-(tail+body))/sum(s.neck_lengths),0,1)
        for k,th in enumerate((.42,.85,1.28,1.69)):
            offset=1.9*math.sin(k*1.7+j*.43)
            xx=(x+offset)/length*(w-1)
            a=th+.095*math.sin(j*2.2+k)
            r=(1.35+.48*(.5+.5*math.sin(j*2.9+k*2.2))) if s.pattern=='ocelli' else (1.9+.55*math.sin(j*3+k*2))
            r*=1-.20*neck_frac
            rx=r/length*(w-1)
            ry=r/(s.body_width*(1-.36*neck_frac))*h/math.tau*.84
            for v in (a,math.tau-a):
                yy=v/math.tau*(h-1)
                draw.ellipse((xx-rx,yy-ry,xx+rx,yy+ry),fill=s.markings)
                if s.pattern=='ocelli' and (j+k)%3==0:
                    draw.ellipse((xx-.35*rx,yy-.35*ry,xx+.35*rx,yy+.35*ry),fill=s.shade)
    return np.asarray(im)


def _triangle(vertices, uv, depth, rgba, z, texture):
    """Rasterize a small projected triangle with a local depth test.

    Orthographic projection makes affine interpolation of the material
    coordinates sufficient. No lighting, perspective, or new dependency.
    """
    x0,y0=np.maximum(0,np.floor(vertices.min(axis=0)).astype(int))
    x1,y1=np.minimum((z.shape[1]-1,z.shape[0]-1),np.ceil(vertices.max(axis=0)).astype(int))
    if x0>x1 or y0>y1:
        return
    a,b,c=vertices
    ab=b-a; ac=c-a
    denom=ab[0]*ac[1]-ab[1]*ac[0]
    if abs(denom)<1e-8:
        return
    yy,xx=np.ogrid[y0:y1+1,x0:x1+1]
    dx=xx+.5-a[0]; dy=yy+.5-a[1]
    wb=(dx*ac[1]-dy*ac[0])/denom
    wc=(ab[0]*dy-ab[1]*dx)/denom
    wa=1-wb-wc
    zz=wa*depth[0]+wb*depth[1]+wc*depth[2]
    zs=z[y0:y1+1,x0:x1+1]
    inside=(wa>=-1e-7)&(wb>=-1e-7)&(wc>=-1e-7)&(zz>=zs)
    if not inside.any():
        return
    uu=wa*uv[0,0]+wb*uv[1,0]+wc*uv[2,0]
    vv=wa*uv[0,1]+wb*uv[1,1]+wc*uv[2,1]
    ti=np.clip(np.rint(uu[inside]*(texture.shape[1]-1)).astype(int),0,texture.shape[1]-1)
    tj=np.clip(np.rint(vv[inside]*(texture.shape[0]-1)).astype(int),0,texture.shape[0]-1)
    region=rgba[y0:y1+1,x0:x1+1]
    region[inside,:3]=texture[tj,ti]
    region[inside,3]=255
    zs[inside]=zz[inside]


def raster_skin(art, pose, view, anchor, scale, ink):
    """Render just the connected axial skin into a cropped local raster."""
    sections=skin_sections(art,pose)
    xyz=skin_mesh(sections)
    project, depth_of = art.camera(view,with_depth=True)
    # The shared camera also accepts array-valued coordinates.
    coordinates = tuple(np.moveaxis(xyz,-1,0))
    depth = depth_of(coordinates)
    xy = np.stack(project(coordinates),axis=-1)-anchor
    xy*=scale
    low=np.floor(xy.min(axis=(0,1))).astype(int)-4*scale
    high=np.ceil(xy.max(axis=(0,1))).astype(int)+4*scale
    xy-=low
    width,height=high-low+1
    rgba=np.zeros((height,width,4),dtype=np.uint8)
    z=np.full((height,width),-np.inf)
    tex=skin_texture(art.s,len(art.tail_geometry(pose))-1)
    u=sections[:,-1]/sections[-1,-1]
    v=np.linspace(0,1,RING_SIDES+1)
    # Two triangles per cell, with a shared seam vertex and depth-tested
    # visibility. No outline around the rings or around the material bands.
    for j in range(len(sections)-1):
        for k in range(RING_SIDES):
            for indices in (((j,k),(j+1,k),(j+1,k+1)),
                            ((j,k),(j+1,k+1),(j,k+1))):
                ii,kk=zip(*indices)
                _triangle(xy[ii,kk],np.column_stack((u[list(ii)],v[list(kk)])),
                          depth[ii,kk],rgba,z,tex)
    im=Image.fromarray(rgba,'RGBA')
    # Only the outside of the union of all visible surface cells gets ink.
    # This is what removes the old circumferential shoulder/hip seams.
    alpha=im.getchannel('A')
    outside=alpha.filter(ImageFilter.MaxFilter(2*max(1,round(.60*scale))+1))
    outline=Image.new('RGBA',im.size,ink)
    outline.putalpha(outside)
    outline.alpha_composite(im)
    return outline,tuple(int(v) for v in low)
