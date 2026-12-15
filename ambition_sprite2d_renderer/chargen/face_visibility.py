"""Project the existing head loft for vector accessory occlusion.

This temporary triangle field is an authoring calculation, not a published
mesh. Lens fills and rims share the same depth query, including camera pitch.
"""
from __future__ import annotations
import math
from collections import defaultdict
from .geometry import Run, lerp, runs_to_polygons


def interp(a,b,t):
    return tuple(lerp(x,y,t) for x,y in zip(a,b))


class FaceVisibility:
    def __init__(self,fig,view):
        self.view=view; self.hh=fig.hh; self.cell=fig.hh/18.
        self.bins=defaultdict(list)
        head=fig.head; n=96
        rows=[[self.projected(p) for _,p in head.ring(lerp(head.top,head.bottom,j/80),n)] for j in range(81)]
        for a,b in zip(rows,rows[1:]):
            for i in range(n):
                k=(i+1)%n
                for A,B,C in ((a[i],b[i],a[k]),(a[k],b[i],b[k])):
                    ux,uy=B[0]-A[0],B[1]-A[1]; vx,vy=C[0]-A[0],C[1]-A[1]
                    det=ux*vy-uy*vx
                    if abs(det)<1e-8: continue
                    x0,x1=min(A[0],B[0],C[0]),max(A[0],B[0],C[0]); y0,y1=min(A[1],B[1],C[1]),max(A[1],B[1],C[1])
                    item=(A,ux,uy,vx,vy,1./det,B[2]-A[2],C[2]-A[2],x0,x1,y0,y1)
                    for ix in range(math.floor(x0/self.cell),math.floor(x1/self.cell)+1):
                        for iy in range(math.floor(y0/self.cell),math.floor(y1/self.cell)+1): self.bins[ix,iy].append(item)

    def depth(self,x,y):
        front=-math.inf
        for A,ux,uy,vx,vy,inv,du,dv,x0,x1,y0,y1 in self.bins.get((math.floor(x/self.cell),math.floor(y/self.cell)),()):
            if not x0-1e-7<=x<=x1+1e-7 or not y0-1e-7<=y<=y1+1e-7: continue
            dx,dy=x-A[0],y-A[1];u=(dx*vy-dy*vx)*inv;v=(ux*dy-uy*dx)*inv
            if u>=-1e-6 and v>=-1e-6 and u+v<=1.+1e-6: front=max(front,A[2]+du*u+dv*v)
        return front

    def projected(self,p): return (*self.view.project(p),self.view.depth(p))
    def visible(self,q): return q[2]>=self.depth(q[0],q[1])-.002*self.hh

    def boundary(self,a,b,va):
        for _ in range(9):
            m=interp(a,b,.5)
            if self.visible(m)==va: a=m
            else: b=m
        return interp(a,b,.5)

    def _runs(self,samples):
        """Visible spans, refined at the head silhouette/occlusion boundary."""
        a=samples[0];va=self.visible(a); run=[a[:2]] if va else [];out=[];clipped=not va
        for b in samples[1:]:
            vb=self.visible(b);clipped |= not vb
            if va!=vb:
                p=self.boundary(a,b,va)[:2]
                if va: run.append(p);out.append(run);run=[]
                else: run=[p]
            if vb: run.append(b[:2])
            a,va=b,vb
        if run: out.append(run)
        return out,clipped

    def line(self,points):
        points=[self.projected(p) for p in points]
        if len(points)<2: return []
        samples=[points[0]]
        for a,b in zip(points,points[1:]):
            count=max(1,math.ceil(math.hypot(b[0]-a[0],b[1]-a[1])/(.009*self.hh)))
            samples.extend(interp(a,b,i/count) for i in range(1,count+1))
        return [r for r in self._runs(samples)[0] if len(r)>1]

    def lens(self,points):
        """Clip a convex planar lens without adding a rim at the cut edge."""
        poly=[self.projected(p) for p in points];lo,hi=min(p[1] for p in poly),max(p[1] for p in poly)
        if hi-lo<1e-6: return []
        n=max(12,math.ceil((hi-lo)/(.006*self.hh)))
        levels=sorted({lerp(lo,hi,i/n) for i in range(n+1)} | {q[1] for q in poly})
        rows=[];clipped=False
        for y in levels:
            intersections=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                if min(a[1],b[1])<=y<=max(a[1],b[1]) and abs(a[1]-b[1])>1e-8: intersections.append(interp(a,b,(y-a[1])/(b[1]-a[1])))
            if not intersections: rows.append([]);continue
            a,b=min(intersections,key=lambda q:q[0]),max(intersections,key=lambda q:q[0]);count=max(1,math.ceil((b[0]-a[0])/(.007*self.hh)))
            runs,cut=self._runs([interp(a,b,i/count) for i in range(count+1)])
            rows.append([Run(r) for r in runs]);clipped |= cut
        return runs_to_polygons(rows) if clipped else [[p[:2] for p in poly]]


def visibility_for(ctx):
    """Reuse one head surface across the facial parts of a drawn view."""
    if 'projected_face_visibility' not in ctx.extra:
        ctx.extra['projected_face_visibility']=FaceVisibility(ctx.fig,ctx.view)
    return ctx.extra['projected_face_visibility']
