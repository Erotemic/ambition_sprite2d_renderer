"""Authoring-time swept hair volumes with local occlusion.

The same skull-relative curves used by the legacy ribbons carry elliptical
cross-sections. A small orthographic depth buffer resolves intersections
between individual clumps and the scalp. Its visible material regions are
traced into ordinary compound SVG paths (no embedded raster, no runtime
mesh, no new dependency beyond NumPy). This is opt-in for sculpted cuts.
"""
from __future__ import annotations

import math
from collections import defaultdict
import numpy as np

from .svgout import El, light, mix, shade, simplify, style
from .hairlocks import Lock, lock_pigment
from .geometry import smoothstep


def _unit(v):
    return v / max(float(np.linalg.norm(v)), 1.e-10)


def _tube(path, radii, crown, hh, volume, sides=14):
    """Sweep a radial frame along the curve; retain a round, tapered tip."""
    p=np.asarray(path, dtype=float)
    theta=np.arange(sides)*2*math.pi/sides
    center=np.array([0.,crown+.38*hh,0.])
    rings=[]; normals=[]; previous=None
    for i,q in enumerate(p):
        tangent=_unit(p[min(i+1,len(p)-1)]-p[max(i-1,0)])
        radial=q-center
        radial-=tangent*np.dot(radial,tangent)
        if np.linalg.norm(radial)<1.e-6:
            axis=np.eye(3)[np.argmin(np.abs(tangent))]
            radial=axis-tangent*np.dot(axis,tangent)
        n=_unit(radial)
        if previous is not None and np.dot(previous,n)<0:n=-n
        previous=n
        b=_unit(np.cross(tangent,n))
        # Keep width in the tangent plane of the scalp and independently
        # raise the elliptical cross-section perpendicular to it.
        r=max(.008,radii[i])*1.01
        d=r*(.40+.43*volume)
        if i in (0,len(p)-1):
            # Closed rounded end caps; roots stay inside the supporting mass.
            r=0.;d=0.
        a=np.cos(theta)[:,None]*n; c=np.sin(theta)[:,None]*b
        rings.append(q+d*a+r*c)
        normals.append(a/max(d,1.e-8)+c/max(r,1.e-8))
    ns=np.asarray(normals);ns/=np.maximum(np.linalg.norm(ns,axis=2,keepdims=True),1.e-8)
    return np.asarray(rings),ns


def _project(view,p):
    x,y,z=np.moveaxis(p,-1,0)
    depth=z*view.c-x*view.s
    return np.stack((x*view.c+z*view.s,y+depth*view.sp,depth),axis=-1)


class _Depth:
    def __init__(self,lo,hi,scale):
        self.lo=np.asarray(lo);self.scale=scale
        self.w,self.h=np.ceil((hi-lo)*scale).astype(int)+2
        self.z=np.full((self.h,self.w),-np.inf,dtype=np.float32)
        self.owner=np.full((self.h,self.w),-1,dtype=np.int16)
        self.tone=np.zeros((self.h,self.w),dtype=np.float32)

    def projected(self,view,p):
        q=_project(view,p);q[...,:2]=(q[...,:2]-self.lo)*self.scale
        return q

    def triangle(self,p,owner,tone=None):
        # Pixel-centre barycentrics; interpolate depth before any material
        # decision. Adjacent triangles can share edges with no sorting seam.
        a,b,c=p
        x0=max(0,int(np.floor(p[:,0].min())));x1=min(self.w,int(np.ceil(p[:,0].max()))+1)
        y0=max(0,int(np.floor(p[:,1].min())));y1=min(self.h,int(np.ceil(p[:,1].max()))+1)
        if x1<=x0 or y1<=y0:return
        ab=b-a;ac=c-a;det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1.e-8:return
        x=np.arange(x0,x1)[None,:]+.5-a[0];y=np.arange(y0,y1)[:,None]+.5-a[1]
        u=(x*ac[1]-y*ac[0])/det;v=(ab[0]*y-ab[1]*x)/det
        z=a[2]+u*ab[2]+v*ac[2]
        patch=self.z[y0:y1,x0:x1]
        good=(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)&(z>patch)
        if not np.any(good):return
        patch[good]=z[good]
        self.owner[y0:y1,x0:x1][good]=owner
        if tone is not None:
            t=tone[0]+u*(tone[1]-tone[0])+v*(tone[2]-tone[0])
            self.tone[y0:y1,x0:x1][good]=t[good]

    def grid(self,points,owner,tone=None,*,closed=True):
        for i in range(len(points)-1):
            for j in range(points.shape[1] if closed else points.shape[1]-1):
                k=(j+1)%points.shape[1]
                for ix in (((i,j),(i+1,j),(i+1,k)),((i,j),(i+1,k),(i,k))):
                    p=np.array([points[a,b] for a,b in ix]); t=None if tone is None else [tone[a,b] for a,b in ix]
                    self.triangle(p,owner,t)


def _loft_grid(loft,margin=None,angles=64,levels=42):
    """Sample the actual loft with its angular hairline as the bottom rim."""
    aa=np.linspace(-180,180,angles,endpoint=False)
    ends=[]
    for a in aa:
        lo,hi=loft.top,loft.bottom
        if margin is not None and margin(float(a),hi)<0:
            for _ in range(16):
                m=(lo+hi)/2
                if margin(float(a),m)>=0:lo=m
                else:hi=m
            hi=(lo+hi)/2
        ends.append(hi)
    return np.array([[loft.point(float(a),float(loft.top+t*(end-loft.top))) for a,end in zip(aa,ends)]
                     for t in np.linspace(0,1,levels)])


def _contours(mask):
    """Trace oriented boundary grid edges, preserving islands and holes.

    The filled pixel is always to the right of its boundary. At a diagonal
    contact choose the right turn first, avoiding a figure-eight contour.
    """
    mask=np.pad(mask,1)
    core=mask[1:-1,1:-1]
    edges=defaultdict(set)
    for dy,dx,a,b in ((-1,0,(0,0),(1,0)),(0,1,(1,0),(1,1)),
                       (1,0,(1,1),(0,1)),(0,-1,(0,1),(0,0))):
        neighbor=mask[1+dy:mask.shape[0]-1+dy,1+dx:mask.shape[1]-1+dx]
        yy,xx=np.nonzero(core&~neighbor)
        for x,y in zip(xx.tolist(),yy.tolist()):
            edges[(x+a[0],y+a[1])].add((x+b[0],y+b[1]))
    dirs=((1,0),(0,1),(-1,0),(0,-1))
    while edges:
        start=next(iter(edges));cur=start;prev=None;points=[]
        while True:
            points.append(cur)
            choices=edges.get(cur)
            if not choices:break
            if prev is None:nxt=min(choices)
            else:
                v=(cur[0]-prev[0],cur[1]-prev[1]);d=dirs.index(v)
                order=[dirs[(d+j)%4] for j in (1,0,-1,2)]
                nxt=next((cur[0]+x,cur[1]+y) for x,y in order if (cur[0]+x,cur[1]+y) in choices)
            choices.remove(nxt)
            if not choices:del edges[cur]
            prev,cur=cur,nxt
            if cur==start:break
        if cur==start and len(points)>=4:yield points


def _compound(paint,mask,buffer,color,stroke=0.):
    if not np.any(mask):return
    paths=[]
    for loop in _contours(mask):
        if len(loop)<6:continue
        pts=[(buffer.lo[0]+x/buffer.scale,buffer.lo[1]+y/buffer.scale) for x,y in loop]
        pts=simplify(pts,tol=.065,closed=True)
        # Round the tiny grid stair steps without displacing the whole edge.
        if len(pts)>6:
            refined=[]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                if math.dist(a,b)<.35:
                    refined.extend(((.85*a[0]+.15*b[0],.85*a[1]+.15*b[1]),
                                    (.15*a[0]+.85*b[0],.15*a[1]+.85*b[1])))
                else:refined.extend((a,b))
            pts=refined
        if len(pts)>=3:paths.append(paint.cv.poly_d(pts))
    if paths:
        paint.els.append(El(' '.join(paths),fill=color,stroke=color if stroke else 'none',width=paint.cv.w(stroke)))


def _edge_ink(owner,z,scale):
    """A fine contact line at real depth discontinuities, not lock midpoints."""
    present=owner>=0;edge=np.zeros_like(present)
    for axis in (0,1):
        a=(slice(1,None),slice(None)) if axis==0 else (slice(None),slice(1,None))
        b=(slice(None,-1),slice(None)) if axis==0 else (slice(None),slice(None,-1))
        oa,ob=owner[a],owner[b];za,zb=z[a],z[b]
        different=(oa!=ob)&(oa>=0)&(ob>=0)
        # Put internal ink on the occluding surface only. Ignore shallow
        # contact between two smoothly meeting lock surfaces.
        edge[a]|=different&(za>zb+.09)
        edge[b]|=different&(zb>za+.09)
    return edge&present


def _flow_mask(buf,points,radii,offset,width):
    """Thin stylized pigment accent, clipped against the tube depth result.

    A screen-oriented accent is permitted as linework, but never paints on
    another lock or the cap. No separate view drawing or depth sort.
    """
    xy=np.asarray(points);t=np.gradient(xy,axis=0)
    length=np.maximum(np.linalg.norm(t,axis=1),1.e-8)
    n=np.stack((-t[:,1]/length,t[:,0]/length),axis=1)
    r=np.asarray(radii);u=np.linspace(0,1,len(xy));w=width*np.sin(math.pi*u)**.55
    a=(xy+n*((offset+w)*r)[:,None]-buf.lo)*buf.scale
    b=(xy+n*((offset-w)*r)[:,None]-buf.lo)*buf.scale
    # Fill one tapered strip with simple triangles. Work directly in the
    # existing depth grid; this is a pigment mask, not another surface.
    mask=np.zeros_like(buf.owner,dtype=bool)
    for i in range(len(xy)-1):
        for p in ((a[i],a[i+1],b[i+1]),(a[i],b[i+1],b[i])):
            p=np.asarray(p);q,r0,r1=p
            x0=max(0,int(np.floor(p[:,0].min())));x1=min(buf.w,int(np.ceil(p[:,0].max()))+1)
            y0=max(0,int(np.floor(p[:,1].min())));y1=min(buf.h,int(np.ceil(p[:,1].max()))+1)
            if x1<=x0 or y1<=y0:continue
            ab=r0-q;ac=r1-q;det=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(det)<1.e-8:continue
            x=np.arange(x0,x1)[None,:]+.5-q[0];y=np.arange(y0,y1)[:,None]+.5-q[1]
            u0=(x*ac[1]-y*ac[0])/det;v0=(ab[0]*y-ab[1]*x)/det
            mask[y0:y1,x0:x1]|=(u0>=0)&(v0>=0)&(u0+v0<=1)
    return mask


def _underlocks(fig,view,scalp,margin,color,lamp,cam):
    """Overlapping lock-shaped surface patches over the covered scalp.

    Parameterize the actual hair shell by azimuth and fractional distance
    to its hairline. Two staggered rows overlap; the lower row follows the
    meridians down toward the nape, while the crown fans from a swept whorl.
    Each patch has a curved crest, cross-sectional relief, pigment and
    depth-tested surface. Free locks can still cross over it. Nothing is
    drawn on exposed skin or in screen space.
    """
    h=fig.spec.hair; hh=fig.hh; amount=h.scalp_lock_coverage
    lateral=view.lateral
    cache={}
    def rim(a):
        a=(a+180.)%360.-180.
        key=round(a,6)
        if key not in cache:
            lo,hi=scalp.top,scalp.bottom
            if margin(a,hi)<0.:
                for _ in range(15):
                    mid=(lo+hi)*.5
                    if margin(a,mid)>=0.:lo=mid
                    else:hi=mid
                hi=(lo+hi)*.5
            cache[key]=hi
        return cache[key]
    def surface(a,t):
        a=(a*lateral+180.)%360.-180.
        y=scalp.top+t*(rim(a)-scalp.top)
        q=np.array(scalp.point(a,y))
        sec=scalp.section(y)
        n=_unit(np.array([q[0]-sec.cl, (y-(scalp.top+.38*hh))*.90,q[2]-sec.cz]))
        return q,n
    result=[]
    # Offset the rows by half a sector. Upper locks begin at a common whorl
    # and broaden away from it. Lower locks bend down toward the nape.
    for row,count,start,stop in ((0,10,0.,.64),(1,12,.32,1.0)):
        step=360./count
        for i in range(count):
            center=-180.+step*(i+(.52 if row else .05))
            phase=math.sin(math.radians(center*3.0+row*79.0))
            rings=[]; spine=[]; widths=[]
            for j,u in enumerate(np.linspace(0,1,27)):
                t=start+(stop-start)*float(u)
                rear=smoothstep(65.,120.,abs(center))
                turn=(26.-15.*rear if row==0 else 18.-10.*rear)
                a0=center+turn*math.sin(math.pi*u*.85)+phase*(4.+4.*row)*math.sin(math.pi*u)
                if row==0:
                    factor=.68+.11*math.sin(math.pi*u)-.16*smoothstep(.77,1.,u)
                else:
                    factor=.48+.23*smoothstep(0.,.28,u)-.08*smoothstep(.80,1.,u)
                half=step*factor
                crest=(.020+.025*math.sin(math.pi*u)**.8)*amount
                edge_fade=1.-.78*smoothstep(.90,1.,t)
                ring=[]
                for v in np.linspace(-1,1,13):
                    a=a0+half*v
                    q,n=surface(a,t)
                    cross=max(0.,1.-float(v)**2)**.75
                    pole=smoothstep(0.,.075,t)
                    d=hh*amount*(.010+crest*cross*pole)*edge_fade
                    ring.append(q+d*n)
                rings.append(ring); spine.append(ring[6]); widths.append(max(.03,math.dist(ring[0],ring[-1])*.5))
            rings=np.asarray(rings)
            du=np.gradient(rings,axis=0);dv=np.gradient(rings,axis=1)
            ns=np.cross(du,dv);ns/=np.maximum(np.linalg.norm(ns,axis=-1,keepdims=True),1.e-9)
            radial=rings-np.array([0.,scalp.top+.38*hh,0.])
            ns=np.where((np.sum(ns*radial,axis=-1)<0)[...,None],-ns,ns)
            tone=np.sum(ns*lamp,axis=-1)*.44+np.maximum(0,np.sum(ns*cam,axis=-1))*.56
            a=math.radians(center);root=(.35*math.sin(a),.13+.34*row,.35*math.cos(a))
            k=Lock((root,),.05,False)
            base,_,_=lock_pigment(h,k,color,True,h.lock_definition)
            base=shade(mix(base,color,.52),.025)
            result.append((rings,tone,base,[view.project(q) for q in spine],widths,False))
    return result


def paint_volumes(ctx,pt,far,items,scalp,margin,color,swept):
    h=ctx.fig.spec.hair;view=ctx.view;fig=ctx.fig;hh=fig.hh
    tubes=[]
    # World-space key light (upper/front), with a small camera-relative fill.
    lamp=_unit(np.array([-.40,-.76,.48]));cam=np.array([-view.s,0.,view.c])
    if swept and h.scalp_lock_coverage>0.:
        tubes.extend(_underlocks(fig,view,scalp,margin,color,lamp,cam))
    for depth,k,points,radii,path in items:
        rings,normals=_tube(path,radii,fig.crown,hh,h.lock_volume)
        base,gray,silver=lock_pigment(h,k,color,swept,h.lock_definition)
        if silver:base=mix(base,h.streak_color,.70)
        tone=np.sum(normals*lamp,axis=-1)*.58+np.maximum(0,np.sum(normals*cam,axis=-1))*.42
        tubes.append((rings,tone,base,points,radii,True))
    if not tubes:return
    fitted_backing=swept and (h.crown_lock_split>0. or h.rear_lock_fill>0. or h.scalp_lock_coverage>0.)
    scalp_grid=(_loft_grid(scalp,margin,angles=96,levels=64) if fitted_backing
                else _loft_grid(scalp,margin))
    all_xy=np.concatenate([_project(view,r)[...,:2].reshape(-1,2) for r,_,_,_,_,_ in tubes]
                          +([_project(view,scalp_grid)[...,:2].reshape(-1,2)] if fitted_backing else []))
    lo=all_xy.min(axis=0)-.8;hi=all_xy.max(axis=0)+.8
    # Scale with head size to keep complexity bounded across families.
    scale=max(8.,min(25.,560./hh));buf=_Depth(lo,hi,scale)
    # The actual head and supporting scalp compete in the same depth space
    # as the hair. No back-facing root can punch through the forehead.
    if fitted_backing:
        # The analytic SVG scalp and the rasterized depth surface can have
        # different silhouettes on an oblique view. Derive the backing
        # from the exact same tessellation used to occlude the swept locks.
        # First project the complete scalp behind the face, then its actual
        # visible surface in front of the face. Keep the authored scalp
        # shading above this backing, rather than replacing its cel planes.
        buf.grid(buf.projected(view,scalp_grid), -3)
        cap=buf.owner==-3
        if far is not None:
            old=list(far.els);far.els.clear()
            _compound(far,cap,buf,style().ink,stroke=.20*style().fine)
            _compound(far,cap,buf,shade(color,.12))
            far.els.extend(old)
        buf.grid(buf.projected(view,_loft_grid(fig.head)), -2)
        visible_cap=buf.owner==-3
        old=list(pt.els);pt.els.clear()
        _compound(pt,visible_cap,buf,color,stroke=.045)
        pt.els.extend(old)
    else:
        buf.grid(buf.projected(view,_loft_grid(fig.head)), -2)
        buf.grid(buf.projected(view,scalp_grid), -2)
    scene=buf.z.copy()
    for i,(rings,tone,_,_,_,closed) in enumerate(tubes):
        buf.grid(buf.projected(view,rings),i,tone,closed=closed)
    owner=buf.owner;visible=owner>=0
    if not np.any(visible):return
    # Keep the existing hair_back track for free ends behind the head;
    # inside the head silhouette local occlusion already resolved the depth.
    back=visible&~np.isfinite(scene)&(buf.z<-.045*hh) if far is not None else np.zeros_like(visible)
    front=visible&~back
    contact=_edge_ink(owner,buf.z,scale)
    # Paint a dark united silhouette and then locally visible cel bands.
    # The outline is outside the volume; internal ink is much finer.
    for dest,layer in ((far,back),(pt,front)):
        if dest is None or not np.any(layer):continue
        # Keep a strong exterior edge but let buried roots emerge from the
        # supporting scalp with a finer contact line.
        _compound(dest,layer&~np.isfinite(scene),buf,style().ink,stroke=.29*style().fine)
        _compound(dest,layer,buf,style().ink,stroke=.13*style().fine)
        for i,(_,_,base,points,radii,closed) in enumerate(tubes):
            region=layer&(owner==i)
            if not np.any(region):continue
            _compound(dest,region,buf,base,stroke=.045)
            # Three broad bands follow cross-section normals, instead of a
            # fixed highlight ribbon turning over with the screen direction.
            _compound(dest,region&(buf.tone<.03),buf,shade(base,.17))
            _compound(dest,region&(buf.tone>=.03)&(buf.tone<.32),buf,shade(base,.09))
            _compound(dest,region&(buf.tone>.64),buf,light(base,.15))
            _compound(dest,region&(buf.tone>.83),buf,light(base,.21))
            # Fine flowing accents remain attached to the visible lock.
            # The broad cel planes are still actual surface-normal shading.
            flow=_flow_mask(buf,points,radii,-.22,.11 if closed else .17)
            _compound(dest,region&flow,buf,light(base,.20 if closed else .25))
            groove=_flow_mask(buf,points,radii,.40,.062)
            _compound(dest,region&groove,buf,shade(base,.15))
        _compound(dest,layer&contact,buf,style().ink,stroke=.035)
