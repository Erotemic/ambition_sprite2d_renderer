"""Directional fur locks on an authored mammal silhouette.

Keep the existing contour landmarks and limb rig. Add small tapered locks
on the selected arcs of the actual outer contour, rather than drawing
isolated triangles or an outlined patch over the body.
"""
from ...core.curves import catmull_rom_path
from ...authoring.rig import add, sub, mul, unit


def fur_outline(points, segments, length):
    steps=12
    path=catmull_rom_path(points,steps=steps)
    area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(path,path[1:]+path[:1]))
    sign=1 if area>0 else -1
    out=[]
    for i,p in enumerate(path):
        j, k = divmod(i, steps)
        if j in segments and 1 <= k <= 10:
            tangent=unit(sub(path[(i+1)%len(path)],path[i-1]))
            normal=(sign*tangent[1],-sign*tangent[0])
            # Gradual rise, swept tip, short return. Vary each lock to
            # preserve the main body contour and avoid a row of spines.
            profile=(0.,.12,.27,.43,.60,.76,.92,1.,.73,.28,0.,0.)
            width=length*(.80+.12*(j%3))
            p=add(add(p,mul(normal,width*profile[k])),
                  mul(tangent,width*.52*profile[k]))
        out.append(p)
    return out
