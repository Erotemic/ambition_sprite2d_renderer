"""Small breakable teaching models, with true orthographic solid geometry."""
from itertools import combinations, product
from math import sqrt, sin, cos
from functools import partial
import numpy as np
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import tint, surface
from ._incidental_prop_art import PropArt, targets

INK='#574940'


def icosahedron():
    phi=(1+sqrt(5))/2
    v=np.array([(0,a,b*phi) for a,b in product((-1,1),repeat=2)]+
               [(a,b*phi,0) for a,b in product((-1,1),repeat=2)]+
               [(b*phi,0,a) for a,b in product((-1,1),repeat=2)],float)
    faces=[tuple(ids) for ids in combinations(range(len(v)),3)
           if all(abs(np.linalg.norm(v[a]-v[b])-2)<1e-6 for a,b in combinations(ids,2))]
    return v,faces


def dodecahedron():
    v,faces=icosahedron(); dv=np.array([v[list(f)].mean(axis=0) for f in faces])
    out=[]
    for i,p in enumerate(v):
        ids=[j for j,f in enumerate(faces) if i in f]
        n=p/np.linalg.norm(p); e=dv[ids[0]]-dv[ids].mean(axis=0); e/=np.linalg.norm(e)
        b=np.cross(n,e); center=dv[ids].mean(axis=0)
        ids.sort(key=lambda j:np.arctan2(np.dot(dv[j]-center,b),np.dot(dv[j]-center,e)))
        out.append(tuple(ids))
    return dv,out


def projected(v,faces,ry):
    # Rotate one rigid polyhedron, project onto the screen plane. z is depth.
    # Rest on a real face: the lowest vertices all lie in its support plane.
    a=v[list(faces[0])]; y=a.mean(axis=0);y/=np.linalg.norm(y)
    x=a[1]-a[0];x/=np.linalg.norm(x);z=np.cross(x,y)
    basis=np.stack((x,y,z))
    Y=np.array([[cos(ry),0,sin(ry)],[0,1,0],[-sin(ry),0,cos(ry)]])
    return v@(Y@basis).T


def solid(size,geometry,palette,ry,diameter,foot,center):
    c=Canvas(size);v,faces=geometry();v=projected(v,faces,ry)
    scale=diameter/max(np.ptp(v[:,0]),np.ptp(v[:,1]));v*=scale
    ox=center-(v[:,0].max()+v[:,0].min())/2;oy=foot-v[:,1].max()
    visible=[]
    for face in faces:
        a=v[list(face)];normal=np.cross(a[1]-a[0],a[2]-a[0]);normal/=np.linalg.norm(normal)
        if np.dot(normal,a.mean(axis=0))<0:normal=-normal
        if normal[2]<=1e-6:continue
        visible.append((a[:,2].mean(),a,normal))
    for _,a,n in sorted(visible,key=lambda f:f[0]):
        pts=[(float(x+ox),float(y+oy)) for x,y,_ in a]
        light=max(0.,float(np.dot(n,[-.51,-.49,.70])))
        color=tint(palette[0],palette[1],.18+.79*light)
        c.poly(pts,color,INK,1.0)
        # Narrow bevels convey a physical cast model rather than a line diagram.
        mx=sum(x for x,y in pts)/len(pts);my=sum(y for x,y in pts)/len(pts)
        ins=[(x+(mx-x)*.075,y+(my-y)*.075) for x,y in pts]
        for i,(x,y) in enumerate(pts):
            j=(i+1)%len(pts);q=pts[j];ex,ey=q[0]-x,q[1]-y
            bright=(ex*(my-y)-ey*(mx-x))*(ex+ey)>0
            c.poly([pts[i],q,ins[j],ins[i]],tint(color,palette[2] if bright else INK,.23 if bright else .14),None)
        c.line([ins[0],ins[1]],tint(color,palette[2],.26),.65)
    return (c.finish(),)


def gasket(size):
    """A three-level open triangular ceramic teaching sculpture."""
    c=Canvas(size);w,h=size
    top=(w/2,7.);left=(8.,h-8.);right=(w-8.,h-8.)
    def mid(a,b):return ((a[0]+b[0])/2,(a[1]+b[1])/2)
    # Cast a single continuous slab with cut-out triangular holes. Small
    # bridges at the vertices join the levels: it is not nine loose triangles.
    holes=[]
    def collect(a,b,d,n):
        if n==0:return
        ab,ad,bd=mid(a,b),mid(a,d),mid(b,d)
        q=(ab,bd,ad);center=tuple(sum(p[i] for p in q)/3 for i in range(2))
        holes.append([(x+(center[0]-x)*.17,y+(center[1]-y)*.17) for x,y in q])
        collect(a,ab,ad,n-1);collect(ab,b,bd,n-1);collect(ad,bd,d,n-1)
    collect(top,left,right,2)
    delta=(3.,3.);outer=[top,left,right]
    def offset(pts):return [(x+delta[0],y+delta[1]) for x,y in pts]
    back=Canvas(size);back.poly(offset(outer),'#557970',INK,.8)
    for q in holes:back.poly(offset(q),(0,0,0,0),None)
    c.image.alpha_composite(back.image)
    # Only visible inside walls; leave the remaining hole genuinely open.
    for q in holes:
        r=offset(q)
        for i in range(3):
            j=(i+1)%3
            c.poly([q[i],q[j],r[j],r[i]],'#60877d' if i==1 else '#79978a',None)
    front=Canvas(size)
    surface(front,outer,('#658a82','#98bbaa','#bed5bf','#e2e8ce'),kind='shell',seed=3420)
    for q in holes:
        front.poly(q,(0,0,0,0),None)
        front.line(q,INK,.95,closed=True)
        front.line([q[0],q[2]],'#dbe9cc',.8)
    front.line(outer,INK,1.2,closed=True);front.line([top,left],'#e5edd5',1.35)
    c.image.alpha_composite(front.image)
    return (c.finish(),)

ART={
 'math_incidental_dodecahedral_cast':PropArt((82,82),partial(solid,(82,82),dodecahedron,('#8c7860','#e9dec2','#fff4d8'),.37,66,77,41),'plaster'),
 'math_incidental_sierpinski_cast':PropArt((96,91),partial(gasket,(96,91)),'ceramic'),
}
TARGETS=targets(ART)
