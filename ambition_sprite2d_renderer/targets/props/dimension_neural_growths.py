"""Living Cortex growths: terminal buds and myelinated fibre sprouts."""
from functools import partial
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import curve, surface, clipped, tint
from ._incidental_prop_art import PropArt, targets
from .neural_props import FLESH, FLESH_LIGHT, FLESH_DARK, DENDRITE_DARK, GLOW, FLUID

INK='#49233e'
PALETTE=(DENDRITE_DARK,FLESH_DARK,FLESH,FLESH_LIGHT)


def tube_outline(points,radii):
    # Smooth centerline and tapered radii, with shared contour for shading.
    pts=curve(points);left=[];right=[]
    for i,(x,y) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(i+1,len(pts)-1)];dx=b[0]-a[0];dy=b[1]-a[1]
        n=max(.001,(dx*dx+dy*dy)**.5);t=i/(len(pts)-1)*(len(radii)-1);j=min(int(t),len(radii)-2)
        r=radii[j]+(radii[j+1]-radii[j])*(t-j)
        left.append((x-dy/n*r,y+dx/n*r));right.append((x+dy/n*r,y-dx/n*r))
    return left+right[::-1],left


def branch(c,points,radii,seed):
    outline,left=tube_outline(points,radii)
    surface(c,outline,PALETTE,seed=seed)
    c.line(outline,INK,1.0,closed=True)
    c.line(left[2:-2],tint(FLESH,FLESH_LIGHT,.55),.9)


def bud(size,root,tip,r,seed):
    c=Canvas(size);x,y=root;tx,ty=tip
    side=1 if tx>x else -1
    branch(c,[(x-6*side,y+.1),(x+side,y-2),(x+side*3,y-11),(x+(tx-x)*.45,y+(ty-y)*.48),(tx-3*side,ty+9),(tx,ty)],(2.1,5.0,3.5,2.8,2.2,3.8),seed)
    # Tapered small root fibres knit the trunk into the tissue beneath it.
    branch(c,[(x+7*side,y+.2),(x+3*side,y-1.7),(x+side,y-8)],(1.0,1.8,2.9),seed+22)
    # Irregular terminal membrane, inflated around the translucent vesicles.
    contour=curve([(tx-r*.95,ty-r*.10),(tx-r*.96,ty-r*.45),(tx-r*.64,ty-r*.65),
                   (tx-r*.27,ty-r*.50),(tx+r*.07,ty-r*.85),(tx+r*.53,ty-r*.76),
                   (tx+r*.82,ty-r*.46),(tx+r*.97,ty-r*.05),(tx+r*.68,ty+r*.28),
                   (tx+r*.15,ty+r*.43),(tx,ty+r*.60),(tx-r*.38,ty+r*.37),(tx-r*.74,ty+r*.25)],closed=True)
    mask=surface(c,contour,PALETTE,seed=seed+1)
    d=Canvas(size)
    for i,(u,v,rr) in enumerate(((-.43,-.20,.16),(.05,-.47,.20),(.48,-.16,.15),(.1,.15,.14),(-.35,.18,.105))):
        p=(tx+r*u,ty+r*v);rad=r*rr
        d.oval(p,rad*1.1,rad,tint(FLESH_DARK,FLESH,.27),None)
        d.oval((p[0]-.35,p[1]-.55),rad*.76,rad*.74,GLOW if i%2==0 else tint(FLESH_LIGHT,FLUID,.35),None)
        d.disk((p[0]-.75,p[1]-.9),max(.4,rad*.28),'#fff6d5',None)
    for u in (-.55,.55):
        d.line(curve([(tx,ty+r*.45),(tx+r*u*.40,ty+r*.18),(tx+r*u,ty-r*.37)]),tint(FLESH_DARK,FLESH,.50),.85)
    clipped(c,d,mask);c.line(contour,INK,1.1,closed=True)
    c.line(contour[3:24],tint(FLESH_LIGHT,'#ffe4da',.23),1.1)
    return c.finish()


def bulbs(size,specs):
    return tuple(bud(size,*s,3800+i) for i,s in enumerate(specs))


def sprout(size):
    c=Canvas(size);w,h=size
    # Short, branching axon with a thicker myelinated trunk and exposed nodes.
    main=[(w*.50,h-5),(w*.47,h*.76),(w*.56,h*.55),(w*.53,h*.33),(w*.50,12)]
    branch(c,main,(5.2,4.4,3.4,2.8,2.0),3920)
    for i,(a,b,r) in enumerate((((40,51),(17,29),3.1),((42,42),(66,24),3.5),((40,30),(29,10),2.5))):
        x,y=a;tx,ty=b
        branch(c,[(x,y),((x+tx)/2+4,(y+ty)/2+2),b],(r,2.3,1.8),3925+i)
        c.oval(b,4.8,5.5,FLESH,INK,.9,angle=-28 if tx<x else 28)
        c.disk((tx-1,ty-1.7),1.8,GLOW,None)
    c.oval((w*.50,12),4.1,5.0,FLESH,INK,.9,angle=12)
    c.disk((w*.50-1,10.5),1.8,GLOW,None)
    for i,(x,y,ang) in enumerate(((40,63,-4),(42,47,15),(42,32,-8))):
        c.oval((x,y),5.5,8.4,tint(FLESH_LIGHT,'#e7d7e7',.28),INK,1.0,angle=ang)
        c.oval((x-1.3,y-1),2.8,5.5,'#f2c4dc',None,angle=ang)
        c.line([(x-3,y-4),(x+2,y-6)],'#ffdeed',.85)
    return (c.finish(),)

ART={
 'neural_incidental_terminal_buds':PropArt((94,78),partial(bulbs,(94,78),(((43,73),(46,24),16),((28,73),(19,44),12),((61,73),(72,42),13))),'organic',True),
 'neural_incidental_fibre_sprout':PropArt((84,82),partial(sprout,(84,82)),'organic'),
}
TARGETS=targets(ART)
