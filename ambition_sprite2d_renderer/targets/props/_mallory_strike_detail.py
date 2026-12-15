"""Chaos compresses at the strike's tip, then fractures into divergent trails.
Shared by Malice and Heart of Gold, with the latter retaining a gold core and
crimson edge. This follows the existing swing-space alignment contract.
"""
import math
from ._strike_fx_common import swing_point


def detail(c,path,pal,p):
    bx,by=swing_point(path,.76)
    x,y=max(34,min(158,bx)),max(26,min(70,by))
    a=max(0,1-p)**1.45;r=12+11*p
    c.glow((x,y),25.,pal.body,.42*a,aspect=.65)
    for j in range(3):
        ang=(j-1)*.58+p*.8
        ca,sa=math.cos(ang),math.sin(ang)
        pts=[]
        for i in range(35):
            t=i/34*math.tau
            u=r*math.sin(t);v=.46*r*math.sin(2*t)
            pts.append((x+u*ca-v*sa,y+u*sa+v*ca))
        c.ribbon(pts,[1.9*a]*len(pts),pal.edge,a,core=pal.body,core_ratio=.72)
        c.ribbon(pts,[.72*a]*len(pts),pal.core,.9*a)
    for j in (-1,1):
        pts=[(x-16*p,y),(x+3,y+j*5),(x+9+9*p,y+j*11),(x+13+9*p,y+j*15)]
        c.ribbon(pts,[.8*a,2.8*a,1.5*a,.05],pal.body,a,core=pal.core)
    c.glint((x,y),14*(1-.62*p),pal.core,a,aspect=.55)
