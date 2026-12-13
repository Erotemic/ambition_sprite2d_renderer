"""Three-footed civilian walkers with radial leg roots and articulated necks.

Legs are anatomical (front, left-rear, right-rear) and share spatial IK and a
staggered stance/swing gait. The head, task hardware, and body profile belong
to each model. This is sprite authoring; it does not implement actor AI.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.part_scene import PartScene
from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ...chargen.geometry import View
from ._civic_nonhuman_rig import (INK,DARK,SIZE,GROUND,context,shape,line,paint,joint,link,phase,target)

@dataclass(frozen=True)
class Walker:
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
    hip_height:float
    neck:float

ROBOTS=(
    Walker('robot_moss','Moss','Groundskeeper','Tend assigned gardens and maintain healthy public greenery.',
           'garden','#9bbf8c','#62866a','#e6f3c5','#477b58','#d9f4a0',33,20,41,31),
    Walker('robot_beacon','Beacon','Wayfinding patrol','Patrol designated routes and provide clear directions.',
           'survey','#e4c98e','#ae8e56','#fff1b9','#b36b36','#f6ed9a',23,14,54,43),
    Walker('robot_nook','Nook','Shop clerk','Manage counter transactions and keep assigned stock in order.',
           'counter','#d9c9bf','#927e8b','#fff0e1','#8b647b','#f9d7a1',39,19,36,22),
)

LEGS=(('front',0.),('left_rear',120.),('right_rear',240.))


def leg_pose(r, index, t, walking, bob, dead):
    """Three distinct radial anchors; at least two feet in stance each cycle."""
    name,theta=LEGS[index]
    a=math.radians(theta); sa,ca=math.sin(a),math.cos(a)
    hip=(sa*r.width*.54,r.height*.43,ca*r.width*.54)
    stride,lift=(0.,0.)
    if walking:
        stride,lift,_=sample_step(t+index/3,0.,9.,8.,stance=2/3)
    radius=r.width*.79+8+12*dead
    goal=(sa*radius,r.hip_height-bob-16*dead-lift,ca*radius+stride)
    lengths=(r.hip_height*.60+5,r.hip_height*.68+5)
    knee,tip=two_bone_ik_spatial(hip,goal,*lengths,(sa,-.4,ca),extension_margin=.6)
    return name,hip,knee,tip,lengths


def foot(c,r,v,angle):
    # Wide, rounded pads point radially outward; no detached floor shadow.
    p=v.project((math.sin(angle)*7,0.,math.cos(angle)*7))
    x,y=p
    c.oval((x*.42,1.8),7.6,4.6,r.shadow,INK,1.15)
    shape(c,[(-6,-1),(-4,-4),(3,-4),(6,0),(x+3,3),(x-2,5),(-5,4)],r.shell,INK,1.15)
    line(c,[(-4,1),(0,2),(x+2,2)],r.light,1.)
    c.disk((0,0),2.4,r.accent,INK,.7)


def hull(c,r,v):
    w=r.width*(.74+.26*abs(v.c)); h=r.height
    def p(points):return [(x*w,y*h) for x,y in points]
    if r.style=='garden':
        # An old rounded water tank, including the upper cap and vent seam.
        shape(c,p([(-.91,-.15),(-.72,-.70),(-.24,-.98),(.44,-.92),(.83,-.51),(1,.08),(.76,.65),(.30,.85),(-.45,.86),(-.88,.55),(-1,.20)]),r.shell)
        shape(c,p([(-.88,.19),(-.45,.49),(.38,.49),(.84,.17),(.71,.64),(.23,.84),(-.44,.81),(-.84,.51)]),r.shadow,None)
        line(c,p([(-.72,-.41),(-.39,-.73),(.04,-.76)]),r.light,2.)
        if v.c>.1:
            dx=v.s*w*.30
            c.oval((dx,0),9,10,r.accent,INK,1.)
            shape(c,[(dx,-7),(dx-5,1),(dx-3,5),(dx+3,5),(dx+5,1)],r.light,INK,.65)
            c.line([(dx-5,9),(dx+5,9)],r.light,1.)
        # Short sloped cap emerges from the shell, not a floating prop.
        x=-v.s*w*.25
        c.oval((x,-h*.83),8,4,r.shadow,INK,1.0)
        c.oval((x,-h*.90),6,2.5,r.accent,INK,.85)
    elif r.style=='survey':
        # A narrow field-instrument pod. Long legs and neck dominate.
        shape(c,p([(-.76,-.60),(-.21,-.96),(.43,-.88),(.85,-.42),(1,.1),(.63,.64),(0,.93),(-.68,.65),(-1,.1)]),r.shell)
        shape(c,p([(-.82,.16),(-.42,.53),(.42,.53),(.81,.17),(.58,.64),(0,.86),(-.60,.64)]),r.shadow,None)
        line(c,p([(-.64,-.45),(-.28,-.74),(.14,-.78)]),r.light,1.6)
        if v.c>.1:
            dx=v.s*w*.32
            c.oval((dx,0),7,6,r.accent,INK,.9)
            c.line([(dx-3,-2),(dx+3,2)],r.light,1.7)
            c.line([(dx-3,2),(dx+3,-2)],r.light,1.7)
    else:
        # Wide oval service bin with a low shoulder deck and curved drawer.
        shape(c,p([(-.91,-.40),(-.50,-.78),(.48,-.80),(.92,-.42),(1,.12),(.73,.67),(.24,.94),(-.29,.92),(-.76,.63),(-1,.09)]),r.shell)
        shape(c,p([(-.90,.16),(-.44,.48),(.44,.48),(.88,.17),(.73,.63),(.22,.87),(-.32,.86),(-.75,.60)]),r.shadow,None)
        line(c,p([(-.76,-.32),(-.38,-.58),(.38,-.58),(.72,-.34)]),r.light,1.8)
        if v.c>.10:
            dx=v.s*w*.35; fw=22*(.60+.40*v.c)
            shape(c,[(dx-fw,-3),(dx+fw,-3),(dx+fw-3,8),(dx+fw*.5,12),(dx-fw*.5,12),(dx-fw+3,8)],r.accent,INK,1.)
            line(c,[(dx-8,2),(dx+8,2)],r.light,1.8)
            c.oval((dx,8),3,1.5,r.light,None)


def head(c,r,v,blink,talking,power,work):
    dx=v.s*5
    if r.style=='garden':
        # Oval, forward-projecting watering head with a downward rose nozzle.
        shape(c,[(-15,-11),(-6,-17),(8,-15),(16,-8),(19,2),(12,9),(-6,11),(-17,4)],r.shell)
        line(c,[(-11,-8),(-3,-13),(8,-11)],r.light,1.6)
        if v.c>.10:
            x=dx
            shape(c,[(x-9,2),(x+9,2),(x+14,10),(x+12,16),(x-12,16),(x-14,10)],r.accent,INK,1.05)
            c.oval((x,15),12,3.6,r.shadow,INK,.8)
            for a in (-6,0,6):c.disk((x+a,15),.85,DARK,None)
    elif r.style=='survey':
        # Binocular survey head, with split optical barrels rather than a visor.
        shape(c,[(-20,-9),(-14,-15),(11,-15),(20,-8),(21,4),(14,12),(-14,12),(-21,4)],r.shell)
        line(c,[(-14,-10),(0,-12),(14,-10)],r.light,1.7)
        if v.c>.10:
            for sign in (-1,1):
                x=dx+sign*8*(.5+.5*v.c)
                c.oval((x,-1),6.8,8.2,r.accent,INK,1.)
                c.oval((x,-1),4.9,6.2,DARK,INK,.6)
                c.oval((x,-1),3.3,.8 if blink else 4.1,r.lamp if power>.2 else r.shadow,None)
                if not blink:c.disk((x-1.1,-2.8),1.2,r.light,None)
            c.disk((dx,9),1.8,r.accent,INK,.65)
        return
    else:
        # Low cash-register-like pill with a curved display and receipt slot.
        shape(c,[(-21,-8),(-15,-15),(10,-15),(20,-9),(24,2),(18,11),(-18,11),(-23,3)],r.shell)
        line(c,[(-14,-10),(-3,-12),(10,-12)],r.light,1.55)
        if v.c>.10:
            w=15*(.6+.4*v.c)
            shape(c,[(dx-w,-7),(dx+w,-7),(dx+w*.84,4),(dx-w*.84,4)],DARK,INK,.85)
            c.line([(dx-w*.6,7),(dx+w*.6,7)],r.accent,2.0)
            if work>.4:
                c.poly([(dx-4,7),(dx+4,7),(dx+5,13),(dx-3,13)],'#fff7e3',INK,.65)
            for sign in (-1,1):
                x=dx+sign*w*.45
                c.oval((x,-2),2.4,.7 if blink else 2.8,r.lamp if power>.2 else r.shadow,None)
            return
    if v.c>.10:
        x=dx
        c.oval((x,-4),8.4,6.8,DARK,INK,1.15)
        c.oval((x,-4),5.5,.9 if blink else 4.4,r.lamp if power>.2 else r.shadow,None)
        if not blink and power>.2:c.disk((x-1.6,-5.5),1.45,r.light,None)
        if talking>.1:c.disk((x+8,1),1.35,r.accent,None)


def view_frame(r,row='idle',i=0,n=12,yaw=0.):
    t=phase(row,i,n); a=math.tau*t
    strike=strike_pose(row,t)
    work=math.sin(math.pi*t)**2 if row=='interact' else .22*(1+math.sin(a)) if row=='talk' else 0.
    hurt=math.sin(math.pi*t) if row=='hit' else 0.
    dead=t*t*(3-2*t) if row=='death' else 0.
    walk=row=='walk'
    bob=-1.7*math.cos(3*a) if walk else .55*math.sin(a) if row=='idle' else 0.
    cy=GROUND-r.hip_height+bob+16*dead-7
    v=View('tripod',yaw,'Tripod',pitch=12.)
    c=PartScene(context(r),subpixel=True)
    def P(q):
        x,y=v.project(q)
        return SIZE[0]/2+x,cy+y
    legs=[leg_pose(r,j,t,walk,bob,dead) for j in range(3)]
    legs.sort(key=lambda item:v.depth(item[1]))
    def draw_leg(item):
        name,hip,knee,end,lengths=item
        p,q,s=map(P,(hip,knee,end))
        joint(c,name+'_hip',p,5.6,r)
        link(c,name+'_upper',p,q,lengths[0],7.2 if r.style=='counter' else 6.,r)
        joint(c,name+'_knee',q,4.5,r)
        link(c,name+'_lower',q,s,lengths[1],5.8 if r.style=='counter' else 4.8,r)
        ang=math.radians(dict(LEGS)[name])
        paint(c,name+'_foot',s,('foot',name,round(yaw,3)),lambda c:foot(c,r,v,ang))
    # The farthest radial attachment is behind the hull. The other two use
    # their actual roots to avoid a whole-limb layer flip during a walk cycle.
    far=[l for l in legs if v.depth(l[1])<-.01]
    near=[l for l in legs if v.depth(l[1])>=-.01]
    for item in far:draw_leg(item)
    paint(c,'hull',P((0,-r.height*.27,0)),('hull',round(yaw,3)),lambda c:hull(c,r,v))
    for item in near:draw_leg(item)
    # Neck socket on top of the hull. A two-link pivot allows the head to
    # extend forward during work and fold in a disabled pose.
    root=(0,-r.height*.94,0.)
    top=(0,root[1]-r.neck*(.90-.38*dead-.46*strike.extension)+6*work+4*hurt-3*strike.windup,
         7+12*work+10*dead+25*strike.extension-14*strike.windup)
    length=r.neck*.56+4
    elbow,tip=two_bone_ik_spatial(root,top,length,length,(0.,-1.,-1.),extension_margin=.45)
    p,q,s=map(P,(root,elbow,tip))
    joint(c,'neck_socket',p,6.,r)
    link(c,'neck_lower',p,q,length,6.5 if r.style=='counter' else 5.4,r,kind='ribbed')
    joint(c,'neck_joint',q,3.9,r)
    link(c,'neck_upper',q,s,length,5.6,r)
    blink=row=='idle' and i in (5,6) or hurt>.65
    talk=abs(math.sin(2*a)) if row=='talk' else 0.
    angle=(12*work+18*dead-9*hurt+18*strike.extension-10*strike.windup)*math.sin(math.radians(yaw))
    paint(c,'head',s,('head',round(yaw,3),blink,round(talk,3),dead<.8,work>.4),
          lambda c:head(c,r,v,blink,talk,1-dead,work),angle=angle)
    return c.finish(ground_lock=True)


PARENTS={'neck_socket':'hull','neck_lower':'neck_socket','neck_joint':'neck_lower',
         'neck_upper':'neck_joint','head':'neck_upper'}
for name,_ in LEGS:
    for child,parent in [('hip','hull'),('upper',name+'_hip'),('knee',name+'_upper'),
                         ('lower',name+'_knee'),('foot',name+'_lower')]:
        PARENTS[name+'_'+child]=parent

TARGETS={r.target:target(r,view_frame,PARENTS,floating=False) for r in ROBOTS}
