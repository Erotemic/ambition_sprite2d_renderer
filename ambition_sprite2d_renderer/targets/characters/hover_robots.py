"""Legless civic hover robots: saucer, droplet and open-arch chassis.

The optical module is part of the chassis. Two folding manipulators share
object-space sockets and IK; the hull shape and task hardware are authored
per model. No humanoid torso, pelvis, neck or legs are inherited.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.part_scene import PartScene
from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...chargen.geometry import View
from ._civic_nonhuman_rig import (INK,DARK,SIZE,GROUND,context,shape,line,paint,joint,link,phase,target)

@dataclass(frozen=True)
class Hover:
    target:str
    name:str
    role:str
    objective:str
    style:str
    shell:str
    shadow:str
    light:str
    accent:str
    lamp:str
    width:float
    height:float

ROBOTS=(
    Hover('robot_parcel','Parcel','Courier','Deliver entrusted parcels to their intended recipients.',
          'saucer','#e9c49a','#a77b63','#fff0ca','#b95d42','#8ef4de',43,23),
    Hover('robot_tonic','Tonic','Clinic aide','Bring approved supplies and provide authorized first-line assistance.',
          'drop','#d4ede0','#73a49c','#f9fff1','#397f7c','#8ff7e7',25,38),
    Hover('robot_glyph','Glyph','Archivist','Retrieve, preserve and reshelve entrusted records.',
          'arch','#dcd3eb','#9687b6','#fcf5ff','#6d589a','#f7e1a0',35,35),
)


def hull(c,r,v):
    # Continuous painted contours with a visible rear panel. The ring model
    # is truly open: the top bridge and lower spine don't fill the aperture.
    w=r.width*(.72+.28*abs(v.c)); h=r.height
    def p(points): return [(x*w,y*h) for x,y in points]
    if r.style=='saucer':
        shape(c,p([(-.98,.05),(-.86,-.34),(-.48,-.58),(-.36,-.94),(.32,-.96),(.52,-.54),(.92,-.30),(1,.04),(.84,.41),(.42,.72),(0,.81),(-.48,.72),(-.86,.39)]),r.shell)
        shape(c,p([(-.91,.19),(-.50,.34),(0,.45),(.55,.32),(.92,.12),(.76,.48),(.35,.73),(-.35,.73),(-.78,.48)]),r.shadow,None)
        line(c,p([(-.88,-.10),(-.53,-.30),(-.20,-.34)]),r.light,2.)
        line(c,p([(-.83,.33),(-.38,.49),(.36,.49),(.84,.30)]),r.accent,2.5)
        # Recessed cargo bay below the saucer's optic hood.
        if v.c>.1:
            dx=v.s*w*.28
            shape(c,[(dx-15,4),(dx+15,4),(dx+14,14),(dx+8,17),(dx-10,17),(dx-15,12)],r.accent,INK,1.0)
            line(c,[(dx-9,7),(dx+9,7)],r.light,1.3)
    elif r.style=='drop':
        shape(c,p([(-.48,-.96),(.18,-1),(.62,-.83),(.92,-.47),(1,-.04),(.78,.34),(.40,.62),(.23,.95),(0,1),(-.32,.84),(-.50,.58),(-.88,.29),(-1,-.12),(-.84,-.58)]),r.shell)
        shape(c,p([(-.80,.10),(-.44,.27),(.32,.31),(.78,.06),(.68,.41),(.29,.64),(.18,.91),(-.12,.91),(-.37,.66),(-.66,.46)]),r.shadow,None)
        line(c,p([(-.68,-.48),(-.44,-.77),(-.08,-.84)]),r.light,2.)
        if v.c>.12:
            dx=v.s*w*.28; y=h*.43
            c.oval((dx,y),10,7,r.light,INK,.9)
            c.line([(dx-5,y),(dx+5,y)],r.accent,2.6)
            c.line([(dx,y-4),(dx,y+4)],r.accent,2.6)
    else:
        # Horseshoe shell: build it as a ribbon with a physical cutout, not
        # an ellipse with an opaque dark hole. Two side columns reach down.
        angles=[math.radians(26+308*i/40) for i in range(41)]
        outer=[(w*math.sin(a),-h*.90*math.cos(a)) for a in angles]
        inner=[(w*.56*math.sin(a),-h*.49*math.cos(a)+h*.03) for a in reversed(angles)]
        # Rotate the path so the opening faces down.
        c.poly([(x,-y) for x,y in outer+inner],r.shell,INK,1.55)
        a=[math.radians(42+276*i/30) for i in range(31)]
        line(c,[(w*.86*math.sin(q),h*.74*math.cos(q)) for q in a],r.accent,2.6)
        line(c,[(-w*.77,-h*.44),(-w*.55,-h*.72),(-w*.12,-h*.79)],r.light,1.6)
        # Central suspended optic pod with a visible real supporting bridge.
        c.line([(-w*.55,-2),(w*.55,-2)],DARK,5.)
        c.oval((0,-3),w*.34,h*.36,r.shadow,INK,1.5)
        c.oval((-2,-5),w*.24,h*.24,r.shell,None)
        for sign in (-1,1):
            x=sign*w*.74
            c.oval((x,h*.62),5.5,4,r.accent,INK,.9)


def optic(c,r,v,blink,talk,power):
    # One large lens on a swiveling head unit, not the common Scout-like visor.
    w,h = (19,12) if r.style=='saucer' else (13,15) if r.style=='drop' else (11,11)
    w*=.54+.46*max(0,v.c)
    c.oval((0,0),w+2,h+2,r.shadow,INK,1.5)
    c.oval((0,0),w,h,DARK,INK,1.3)
    x=v.s*w*.24
    c.oval((x,0),w*.72,h*.77,r.accent,INK,1.0)
    c.oval((x,0),w*.52,h*.58,'#223c46',None)
    lamp=r.lamp if power>.15 else '#475a60'
    if blink:
        c.oval((x,0),w*.39,.9,lamp,None)
    else:
        c.oval((x,0),w*.39,h*(.43+.06*talk),lamp,None)
        c.oval((x-w*.13,-h*.16),w*.15,h*.15,'#ffffed',None)
    if talk>.12:
        for i in (-1,0,1):
            c.disk((i*3,h*.80),1.0,lamp,None)


def nozzle(c,r,v,power):
    # This is attached thruster hardware, not a baked ground shadow or plume.
    w=15 if r.style=='saucer' else 9 if r.style=='drop' else 7
    c.oval((0,-2),w,6,r.shadow,INK,1.3)
    shape(c,[(-w*.76,-2),(w*.76,-2),(w*.57,5),(0,7),(-w*.57,5)],DARK,INK,1.1)
    c.oval((0,4),w*.56,2.9,r.accent,INK,.7)
    c.oval((0,4),w*.39,1.6,r.lamp if power>.15 else '#414e56',None)


def manipulator_pose(r,side,work,t,*,strike=0.,windup=0.):
    """Shared two-link folding arms; tips remain outside the hull."""
    root=(side*r.width*.82,r.height*.13,0.)
    reach=(side*(r.width+5+8*work-3*strike+3*windup),r.height*.64+9-21*work-14*strike-8*windup,4+13*work+29*strike-13*windup)
    elbow,tip=two_bone_ik_spatial(root,reach,19.,20.,(side*.52,.15,-1.),extension_margin=.6)
    return root,elbow,tip


def claw(c,r,opened):
    c.oval((0,0),5.2,4.8,r.shadow,INK,1.2)
    for s in (-1,1):
        x=s*(5.4 if opened else 3.9)
        shape(c,[(s*2,1),(x,3),(x,8),(s*2,9),(s*1.4,5)],r.shell,INK,1.05)
    c.disk((0,-.5),1.6,r.accent,None)


def view_frame(r,row='idle',i=0,n=12,yaw=0.):
    t=phase(row,i,n); a=math.tau*t
    strike=strike_pose(row,t)
    work=math.sin(math.pi*t)**2 if row=='interact' else .22*(1+math.sin(a)) if row=='talk' else 0.
    hurt=math.sin(math.pi*t) if row=='hit' else 0.
    dead=t*t*(3-2*t) if row=='death' else 0.
    power=1-dead
    bob=2.3*math.sin(a) if row in ('idle','walk','talk') else 0.
    bank=(4+2*math.sin(a))*math.sin(math.radians(yaw)) if row=='walk' else -8*hurt
    bank+=13*dead+math.sin(math.radians(yaw))*(9*strike.extension-7*strike.windup)
    v=View('hover',yaw,'Hover',pitch=8.)
    c=PartScene(context(r),subpixel=True)
    theta=math.radians(bank); cx=SIZE[0]/2; cy=88+bob+5*hurt+20*dead
    def P(q):
        x,y=v.project(q)
        return cx+x*math.cos(theta)-y*math.sin(theta),cy+x*math.sin(theta)+y*math.cos(theta)
    arms=[]
    for side in (-1,1):
        g=work if side<0 else work*.28
        active=(side<0)
        root,elbow,tip=manipulator_pose(r,side,g,t,strike=strike.extension if active else 0.,windup=strike.windup if active else 0.)
        arms.append((side,root,elbow,tip,max(g,strike.windup if active else 0.)))
    arms.sort(key=lambda a:v.depth(a[1]))
    def draw_arm(a):
        side,root,elbow,tip,g=a; label='port' if side>0 else 'starboard'
        u,j,e=map(P,(root,elbow,tip))
        joint(c,label+'_socket',u,4.4,r)
        link(c,label+'_upper',u,j,19.,5.,r)
        joint(c,label+'_elbow',j,3.5,r)
        link(c,label+'_lower',j,e,20.,4.5,r,kind='ribbed')
        angle=math.degrees(math.atan2(-(e[0]-j[0]),e[1]-j[1]))
        paint(c,label+'_claw',e,('claw',g>.25),lambda c:claw(c,r,g>.25),angle=angle)
    draw_arm(arms[0])
    # Integral nozzles go behind the carapace. The arch has two pods.
    if r.style=='arch':
        jets=(('port_nozzle',r.width*.72),('starboard_nozzle',-r.width*.72))
    else:
        jets=(('nozzle',0.),)
    for label,x in jets:
        paint(c,label,P((x,r.height*(.69 if r.style=='arch' else .86),0)),
              ('nozzle',round(yaw,3),power>.15),lambda c:nozzle(c,r,v,power),angle=bank)
    paint(c,'hull',P((0,0,0)),('hull',round(yaw,3)),lambda c:hull(c,r,v),angle=bank)
    if v.c>0.10:
        pos=(0,-r.height*.42 if r.style=='saucer' else -r.height*.20 if r.style=='drop' else -3,
             r.width*.34 if r.style!='arch' else r.width*.19)
        blink=(row=='idle' and i in (5,6)) or hurt>.7
        talking=abs(math.sin(a*2)) if row=='talk' else 0.
        paint(c,'optic',P(pos),('optic',round(yaw,3),blink,round(talking,3),power>.15),
              lambda c:optic(c,r,v,blink,talking,power),angle=bank)
    draw_arm(arms[1])
    return c.finish(ground_lock=False)


def parents(r):
    result={'optic':'hull'}
    for label in ('port','starboard'):
        for child,parent in [('socket','hull'),('upper',label+'_socket'),('elbow',label+'_upper'),
                             ('lower',label+'_elbow'),('claw',label+'_lower')]:
            result[label+'_'+child]=parent
    for name in ('port_nozzle','starboard_nozzle') if r.style=='arch' else ('nozzle',):
        result[name]='hull'
    return result

TARGETS={r.target:target(r,view_frame,parents(r),floating=True) for r in ROBOTS}
