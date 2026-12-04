"""Small cellular-material specimens for the Life field and the Works.

Cells are the dimension's characteristic substance, not mechanical robot parts.
The patterns are valid Life patterns, assembled from reusable cell rasters.
"""
from functools import partial
from ...authoring.common_draw import Canvas
from .automaton_props import CUBE, CUBE_LIGHT, CELL, LIME
from ._scenery_surface_art import tint, surface
from ._incidental_prop_art import PropArt, targets

INK='#25263d'


def cell(size,x,y,s,lit,kind):
    c=Canvas(size);f=s*.5;d=3.2
    # Orthographic material block, with a small upper and right face; the
    # light cell material is visible within a slightly darker boundary.
    q=[(x-f+.4,y-f+3.3),(x+f-d-.3,y-f+3.3),(x+f-d-.3,y+f-.4),(x-f+.4,y+f-.4)]
    top=[(q[0][0],q[0][1]),(q[0][0]+d,q[0][1]-d),(q[1][0]+d,q[1][1]-d),q[1]]
    right=[q[1],(q[1][0]+d,q[1][1]-d),(q[2][0]+d,q[2][1]-d),q[2]]
    c.poly(top,tint(lit,CUBE_LIGHT,.35),INK,.8)
    c.poly(right,tint(lit,CUBE,.68),INK,.8)
    c.poly(q,tint(lit,CUBE,.73),INK,.9)
    x0,y0=q[0];x1,y1=q[2];u=x1-x0;v=y1-y0
    inner=[(x0+1.8,y0+1.9),(x1-1.8,y0+1.9),(x1-1.8,y1-1.8),(x0+1.8,y1-1.8)]
    surface(c,inner,(tint(lit,CUBE,.53),tint(lit,CUBE,.18),lit,tint(lit,'#fff9e5',.48)),kind='shell',seed=1+int(x+y))
    c.line([inner[0],inner[1]],tint(lit,'#fff8e4',.62),.9)
    c.line([inner[1],inner[2]],tint(lit,CUBE,.42),.75)
    if kind=='fine':
        for a in (.25,.50,.75):
            c.line([(x0+u*a,y0+2),(x0+u*a,y1-2)],tint(lit,CUBE,.35),.6)
            c.line([(x0+2,y0+v*a),(x1-2,y0+v*a)],tint(lit,CUBE,.35),.6)
        c.disk((x0+u*.5,y0+v*.5),1.3,tint(lit,'#fffdf2',.55),None)
    else:
        c.poly([(x0+u*.20,y0+v*.23),(x0+u*.73,y0+v*.23),(x0+u*.47,y0+v*.80),(x0+u*.20,y0+v*.64)],tint(lit,'#e4fbfc',.24),None)
    return c.finish()


def specimen(size,pattern,step,lit,kind):
    w,h=size;rows=len(pattern);cols=max(map(len,pattern))
    # A little specimen plinth and unobtrusive lattice mount keep the still
    # life physically grounded. They form one actual support component.
    x0=w*.5-(cols-1)*step*.5;y0=h-13-step*.5-(rows-1)*step
    c=Canvas(size);live=[(i,j) for i,row in enumerate(pattern) for j,ch in enumerate(row) if ch=='1']
    for i,j in live:
        x=x0+j*step;y=y0+i*step
        for k,l in live:
            if max(abs(i-k),abs(j-l))==1 and (i,j)<(k,l):
                end=(x0+l*step,y0+k*step)
                c.line([(x,y),end],INK,6.4);c.line([(x,y),end],CUBE_LIGHT,3.4)
        if i==rows-1:c.line([(x,y),(x,h-10)],CUBE_LIGHT,5.0)
    c.box((w/2,h-9),min(w/2-5,cols*step*.49+3),4.6,CUBE,INK,1.0,r=1.8)
    c.line([(w/2-cols*step*.44,h-12),(w/2+cols*step*.44,h-12)],tint(CUBE_LIGHT,lit,.32),1.2)
    c.line([(w/2-cols*step*.42,h-6),(w/2+cols*step*.42,h-6)],'#45405b',.9)
    return (c.finish(),)+tuple(cell(size,x0+j*step,y0+i*step,step+.25,lit,kind) for i,j in live)

ART={
 'automaton_incidental_boat_cells':PropArt((84,82),partial(specimen,(84,82),('110','101','010'),20,CELL,'coarse'),'cellular',True),
 'automaton_incidental_beehive_cells':PropArt((104,82),partial(specimen,(104,82),('0110','1001','0110'),20,LIME,'fine'),'cellular',True),
}
TARGETS=targets(ART)
