"""White lasagna as a layered solid, rather than stripes painted on a box.

Local units: X right, Y up, Z toward the reference eye. Every ingredient
course owns part of the exterior mesh. Shared rings join neighboring courses
without gaps or coplanar internal caps. The walking plane and stair treads
are intentionally flat; exposed strata below those surfaces are not.

Albedo maps sample the nominal local material coordinates. They do not
contain an illustrated top, side, drop shadow, or camera-dependent lighting.
"""
from functools import lru_cache
from math import ceil

import numpy as np

from .spatial_noodle import _noise, _rgba
from .spatial_prop import SpatialProp, Triangle

# Bottom-to-top intervals in a 30-unit course. The recesses at the vertices
# of the ring make the pasta lip actually protrude from the filling.
# The last ring of one course is the first ring of the next.
COURSE = (
    (0., 0., 'pasta'),
    (3., .6, 'pasta'),
    (5., 4.3, 'ricotta'),
    (12.8, 5.0, 'ricotta'),
    (14.4, 3.0, 'spinach'),
    (20., 3.8, 'spinach'),
    (22., 4.1, 'ricotta'),
    (25.2, 2.9, 'cheese'),
    (27.5, .8, 'pasta'),
    (30., 0., None),
)

# These are material colors, not lighting. The renderer shades the actual
# faces after projection. The creamy white-lasagna recipe contains no tomato.
PALETTES = {
    'pasta': (236, 204, 133),
    'ricotta': (239, 225, 188),
    'spinach': (117, 151, 76),
    'cheese': (245, 217, 151),
}


def _fields(x, y, z):
    return (_noise(x,y,z,36,9), _noise(x,y,z,10,14),
            _noise(x,y,z,3.6,21), _noise(x,y,z,1.5,33))


def _ingredient_maps(x, y, z):
    broad, medium, small, fine = _fields(x, y, z)
    images = {}
    for key, color in PALETTES.items():
        rgb = np.zeros((*x.shape,3)) + color
        rgb += (17*(broad-.5) + 13*(medium-.5) + 7*(fine-.5))[...,None]
        if key == 'pasta':
            # Subtle porous grain along the pasta sheet; no specular stripe.
            rgb += (3*np.sin(y*2.1 + 3*medium))[...,None]
            rgb[(small<.18)&(fine<.44)] -= [18,16,12]
        elif key == 'ricotta':
            # Irregular curds and flecks of folded-in herbs.
            curd = np.clip((small-.49)*2.1,0,.78)
            rgb += curd[...,None]*[11,15,19]
            holes=(small<.22)&(medium<.60)
            rgb[holes] -= [18,21,20]
            herbs=(medium>.71)&(small>.57)&(fine>.43)
            rgb[herbs] = [145,163,96]
        elif key == 'spinach':
            # Compressed leaves in a pale filling, rather than a solid green bar.
            leaf = np.clip((medium*.65+small*.35-.43)*2.3,0,1)
            rgb = rgb*(1-leaf[...,None]*.55) + np.array([77,114,61])*leaf[...,None]*.55
            curds=(small>.70)&(broad>.48)
            rgb[curds] = [208,210,150]
        else:
            rgb += (8*(small-.5))[...,None]
        images[key] = _rgba(rgb)
    return images


def _cap_map(x0, x1, z0, z1, y, density, *, bottom=False):
    """Flat material only: toasted cheese blisters and scattered herb flecks."""
    x,z=np.meshgrid(x0+(np.arange(ceil((x1-x0)*density))+.5)/density,
                    z0+(np.arange(ceil((z1-z0)*density))+.5)/density)
    yy=np.full_like(x,y); broad, medium, small, fine=_fields(x,yy,z)
    rgb=np.zeros((*x.shape,3))+([214,179,110] if bottom else [246,222,160])
    rgb+=(18*(broad-.5)+12*(medium-.5)+6*(fine-.5))[...,None]
    # Toasted patches have soft irregular borders and smaller internal spots.
    toast=np.clip((medium*.75+broad*.25-.64)*3.8,0,.78)
    rgb=rgb*(1-toast[...,None])+np.array([173,113,51])*toast[...,None]
    bubbles=np.clip((small-.70)*3,0,.65)*(medium>.49)
    rgb=rgb*(1-bubbles[...,None])+np.array([191,133,65])*bubbles[...,None]
    herbs=(small>.77)&(fine>.53)&(broad>.42)
    rgb[herbs]=[114,141,67]
    return _rgba(rgb)


def _side_maps(x0,x1,z0,z1,y0,y1,density):
    """One material atlas per nominal wall, reused by every triangle there."""
    maps={}
    ys=y0+(np.arange(ceil((y1-y0)*density))+.5)/density
    for side in ('front','right','back','left'):
        lo,hi=(x0,x1) if side in ('front','back') else (z0,z1)
        u,v=np.meshgrid(lo+(np.arange(ceil((hi-lo)*density))+.5)/density,ys)
        if side in ('front','back'):
            x,y,z=u,v,np.full_like(u,z1 if side=='front' else z0)
        else:
            x,y,z=np.full_like(u,x1 if side=='right' else x0),v,u
        maps[side]=_ingredient_maps(x,y,z)
    return maps


def _rim(xs,zs):
    """Clockwise viewed from above, each point appears exactly once."""
    return ([(x,zs[-1]) for x in xs[:-1]]+
            [(xs[-1],z) for z in zs[:0:-1]]+
            [(x,zs[0]) for x in xs[:0:-1]]+
            [(xs[0],z) for z in zs[:-1]])


def _edge_side(a,b):
    if a[1]==b[1]:
        return 'front' if a[0]<b[0] else 'back'
    return 'left' if a[1]<b[1] else 'right'


def _grid(lo,hi,spacing):
    return np.linspace(lo,hi,max(1,ceil((hi-lo)/spacing))+1).tolist()


def _slice(x0,x1,z0,z1,y,nominal,*,inset,course,phase,exact=False):
    """A common ring vertex. The surface relief is local 3D geometry.

    The four corners share a single vertex, including the displacement. The
    top/bottom and tread junction rings are exactly rectangular and level.
    """
    x,z=nominal
    if exact:
        return (x,y,z)
    # Folded pasta lips and irregular curds. Long undulations and small
    # local recesses differ across courses, without changing the walk plane.
    a=np.sin(x*.043+z*.058+course*.83)
    b=np.sin(x*.10-z*.083+course*1.72)
    c=np.sin(x*.027+z*.041-course*1.03)
    # Erosion pockets carry through several neighboring sheets.
    erosion=phase*6.5*(.5+.5*np.sin(x*.021+z*.024+course*.65))**2
    relief=max(0.,inset+(.65+.34*inset)*(.60*a+.40*b)+1.2*(c+1)*.5+erosion)
    dy=(.85*a+.49*b+.40*c)*phase
    if x==x0: x+=relief
    elif x==x1: x-=relief
    if z==z0: z+=relief
    elif z==z1: z-=relief
    return (float(x),float(y+dy),float(z))


def _emit(faces,name,points,texture,uv,outward):
    q=np.asarray(points,dtype=float)
    if np.dot(np.cross(q[2]-q[0],q[1]-q[0]),outward)<0:
        q=q[[0,2,1]]; uv=np.asarray(uv)[[0,2,1]]
    faces.append(Triangle(name,tuple(map(tuple,q)),texture,tuple(map(tuple,np.clip(uv,0,1)))))


def _cap(faces,name,xs,zs,y,density,*,bottom=False):
    # Fan uses the exact boundary samples of the adjacent walls; a single
    # quad would leave T-junctions. The cap itself remains perfectly planar.
    outline=_rim(xs,zs); x0,x1=xs[0],xs[-1]; z0,z1=zs[0],zs[-1]
    center=((x0+x1)*.5,y,(z0+z1)*.5)
    tex=_cap_map(x0,x1,z0,z1,y,density,bottom=bottom)
    def uv(p):return ((p[0]-x0)/(x1-x0),(p[2]-z0)/(z1-z0))
    for i,a in enumerate(outline):
        b=outline[(i+1)%len(outline)]
        points=(center,(a[0],y,a[1]),(b[0],y,b[1]))
        _emit(faces,f'{name}/{i}',points,tex,[uv(p) for p in points],(0,-1 if bottom else 1,0))


def _tier(faces,label,xs,zs,y0,y1,density,course_offset):
    """Generate one tier's exterior. Neighboring tiers share exact rings."""
    outline=_rim(xs,zs); x0,x1=xs[0],xs[-1]; z0,z1=zs[0],zs[-1]
    n=len(outline)
    # A tier's full course height is adapted to its exact endpoints. In a
    # staircase each tier can expose a tread without shifting that surface.
    count=max(1,round((y1-y0)/30))
    weights=1+.085*np.sin(np.arange(count)*1.73+course_offset*.52)+.055*np.cos(np.arange(count)*.82+course_offset)
    heights=weights*(y1-y0)/weights.sum()
    starts=np.r_[y0,y0+np.cumsum(heights)]
    knots=[]; ingredients=[]
    for course in range(count):
        for k,(t,inset,_key) in enumerate(COURSE[:-1]):
            y=starts[course]+(t/30)*heights[course]
            exact=(course==0 and k==0)
            # Different layers have gently undulating boundaries, with no
            # overlap: all use the same displacement field in a course.
            phase=min(1.,(y-y0)/5,(y1-y)/5)
            ring=[_slice(x0,x1,z0,z1,y,p,inset=inset,
                         course=course+course_offset+t/30,phase=phase,exact=exact)
                  for p in outline]
            knots.append(ring)
            ingredients.append(COURSE[k+1][2] if COURSE[k+1][2] else 'pasta')
    knots.append([(x,y1,z) for x,z in outline])
    maps=_side_maps(x0,x1,z0,z1,y0,y1,density)
    direction={'front':(0,0,1),'back':(0,0,-1),'left':(-1,0,0),'right':(1,0,0)}
    for k,(lower,upper) in enumerate(zip(knots,knots[1:])):
        key=ingredients[k]
        for i,a in enumerate(outline):
            j=(i+1)%n; b=outline[j]; side=_edge_side(a,b)
            tex=maps[side][key]
            # UVs sample nominal material coordinates, so the texture stays
            # attached even when the actual exterior bends or is recessed.
            lo,hi,axis=(x0,x1,0) if side in ('front','back') else (z0,z1,1)
            def uv(p,nom):return ((nom[axis]-lo)/(hi-lo),(p[1]-y0)/(y1-y0))
            q=(upper[i],upper[j],lower[j],lower[i])
            uvq=(uv(q[0],a),uv(q[1],b),uv(q[2],b),uv(q[3],a))
            for tri,indices in enumerate(((0,1,2),(0,2,3))):
                _emit(faces,f'{label}/{side}/{key}/{k}-{i}-{tri}',[q[l] for l in indices],tex,
                      [uvq[l] for l in indices],direction[side])
    return count


def layered_solid(name,sections,depth,density):
    """A connected, stepped lasagna body with real laminae.

    sections: ascending (left, right, bottom, top) rectangles. All share
    the right edge; successive sections narrow from the left. The exposed
    part of each interface is capped, never the buried overlapping part.
    """
    if not sections or depth<=0:
        raise ValueError('Empty lasagna')
    for i,(l,r,b,t) in enumerate(sections):
        if not l<r or not b<t:
            raise ValueError('Invalid lasagna section')
        if i:
            pl,pr,pb,pt=sections[i-1]
            if not (pl<l and pr==r and pt==b):
                raise ValueError('Sections must ascend and narrow from the left')
    # A common X grid includes every stair boundary. The step above and the
    # exposed tread below share all boundary samples on their meeting edge.
    stops=sorted({s[0] for s in sections}|{sections[0][1]})
    xs=[]
    for a,b in zip(stops,stops[1:]): xs.extend(_grid(a,b,36)[:-1])
    xs.append(stops[-1]); zs=_grid(-depth/2,depth/2,36)
    faces=[]; offset=0
    for i,(l,r,b,t) in enumerate(sections):
        grid=[x for x in xs if l<=x<=r]
        offset+=_tier(faces,f'tier-{i}',grid,zs,b,t,density,offset)
        if i==0:
            _cap(faces,'bottom',grid,zs,b,density,bottom=True)
        next_left=sections[i+1][0] if i+1<len(sections) else r
        exposed=[x for x in grid if x<=next_left]
        _cap(faces,f'tread-{i}',exposed,zs,t,density)
    return SpatialProp(name,tuple(faces))


def make_landing(density=2):
    # Exact V1/V2 envelope: bridge endpoints and existing placements remain
    # valid. This model is the full-scale cliff for the Spring Gallery.
    return layered_solid('lasagna_landing',((-180,180,-270,0),),216,density)


def make_cliff(density=2):
    return layered_solid('white_lasagna_cliff',((-180,180,-270,0),),216,density)


def make_ledge(density=2):
    return layered_solid('white_lasagna_ledge',((-180,180,-90,0),),216,density)


def make_platform(density=2):
    return layered_solid('lasagna_platform',((-76,76,-36,0),),88,density)


def make_staircase(density=2):
    # Same tread intervals and heights as the earlier spatial staircase.
    return layered_solid('lasagna_staircase',((-108,108,-24,0),(-36,108,0,30),(36,108,30,60)),116,density)


MODELS = {'lasagna_landing':make_landing, 'white_lasagna_cliff':make_cliff,
          'white_lasagna_ledge':make_ledge, 'lasagna_platform':make_platform,
          'lasagna_staircase':make_staircase}


@lru_cache(maxsize=6)
def build(name,density=2):
    if type(density) is not int or not 1<=density<=4:
        raise ValueError('Texture density must be an integer from 1 to 4')
    return MODELS[name](density)
