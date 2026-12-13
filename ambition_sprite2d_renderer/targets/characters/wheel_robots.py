"""Civilian wheeled machines: monowheel, luggage trolley, and survey crawler.

Each chassis has its own wheel layout and body contour. Wheels/treads are
separate visual parts; animation does not rotate the actor or drive physics.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

from ...authoring.part_scene import PartScene
from ._robot_defense import strike_pose
from ...chargen.geometry import View
from ._civic_nonhuman_rig import INK,DARK,SIZE,GROUND,context,shape,line,paint,phase,target

@dataclass(frozen=True)
class WheelRobot:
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

ROBOTS=(
    WheelRobot('robot_spool','Spool','Cable installer','Route and maintain designated cables without damaging their surroundings.', 'mono','#dfc785','#96764a','#fff2bf','#a45a43','#a9eddb'),
    WheelRobot('robot_porter','Porter','Baggage attendant','Deliver entrusted luggage to the requested destination.', 'trolley','#9abcc8','#587d94','#e3f4ef','#b86b43','#fff2a0'),
    WheelRobot('robot_plumb','Plumb','Infrastructure surveyor','Measure and report the condition of assigned infrastructure.', 'track','#c3c8b2','#858b77','#f4f1da','#537f6a','#d0f2a8'),
)


def wheels(r):
    # Object coordinates: lateral, down, forward; radius. Wheel axis is lateral.
    if r.style=='mono': return [('drive',(0,0,0),27.)]
    if r.style=='trolley':
        return [('left_drive',(-25.,8.,-6.),19.),('right_drive',(25.,8.,-6.),19.),('caster',(0,19.,22.),8.)]
    return [('left_track',(-21.,13.,0.),14.),('right_track',(21.,13.,0.),14.)]


def tire(c,r,v,radius,t):
    # An oblique wheel face stays elliptical; rotating spokes are projected
    # inside the rim, rather than rotating the flattened raster as a whole.
    w=radius*(.18+.82*abs(v.s)); thickness=radius*.34*abs(v.c)
    c.oval((-thickness*.48,0),w+thickness*.52,radius,DARK,INK,1.4)
    c.oval((0,0),w,radius,'#46515a',INK,1.15)
    c.oval((0,0),w*.71,radius*.71,r.shadow,INK,1.0)
    c.oval((0,0),w*.58,radius*.58,r.shell,INK,.8)
    for j in range(5):
        a=math.tau*(j/5+t)
        c.line([(math.cos(a)*w*.19,math.sin(a)*radius*.19),
                (math.cos(a)*w*.53,math.sin(a)*radius*.53)],DARK,1.4)
    for j in range(12):
        a=math.tau*(j/12+t)
        c.line([(math.cos(a)*w*.83,math.sin(a)*radius*.85),
                (math.cos(a)*w*.98,math.sin(a)*radius*.96)],'#252f38',1.2)
    c.oval((0,0),max(1.6,w*.22),radius*.20,r.accent,INK,.85)


def track(c,r,v,t):
    w=16+19*abs(v.s); h=13
    shape(c,[(-w,-h*.28),(-w*.75,-h),(.72*w,-h),(w,-h*.25),(w,h*.35),(.72*w,h),(-.73*w,h),(-w,h*.30)],DARK)
    shape(c,[(-.81*w,-h*.24),(-.66*w,-h*.68),(.62*w,-h*.68),(.80*w,0),(.63*w,.68*h),(-.63*w,.68*h),(-.81*w,.18*h)],r.shadow,INK,.8)
    for x in (-.53*w,0,.53*w):
        c.oval((x,0),max(3.1,5.5*abs(v.s)),6.5,r.shell,INK,.85)
        c.disk((x,0),1.8,r.accent,None)
    for j in range(7):
        x=-w*.82+1.64*w*((j/7+t)%1)
        c.line([(x,-h*.97),(x+1.4,-h*.74)],'#849094',1.)
        c.line([(x,h*.75),(x+1.4,h*.96)],'#849094',1.)


def chassis(c,r,v):
    dx=v.s
    if r.style=='mono':
        # A tall curved fork and cable-reel housing wrap the single drive wheel.
        w=24*(.79+.21*abs(v.c))
        shape(c,[(-w,-5),(-w,-38),(-w*.78,-58),(-w*.32,-70),(w*.27,-70),(w*.85,-55),(w,-29),(w*.72,-7),(w*.35,3),(-w*.50,2)],r.shell)
        shape(c,[(-w*.92,-11),(-w*.40,-16),(w*.30,-13),(w*.87,-24),(w*.71,-5),(w*.27,4),(-w*.54,4)],r.shadow,None)
        line(c,[(-w*.75,-32),(-w*.66,-51),(-w*.30,-62)],r.light,2.)
        # The wheel remains visible below the fork; a small cable spindle sits on the body.
        x=dx*11
        c.oval((x,-30),10,12,r.shadow,INK,1.2)
        c.oval((x,-30),7,9,DARK,INK,.85)
        for j in (-1,0,1): c.line([(x-4,-30+j*3),(x+4,-30+j*3)],r.light,1.)
        c.line([(x+7,-28),(x+13,-22),(x+12,-15)],DARK,2.2)
    elif r.style=='trolley':
        # A real open rack behind the carried baggage, not a robot wearing a backpack.
        w=34*(.78+.22*abs(v.c)); x=dx*8
        c.line([(-w*.78,-17),(-w*.78,-69),(-w*.48,-79),(w*.48,-79),(w*.78,-69),(w*.78,-17)],INK,6.)
        c.line([(-w*.78,-19),(-w*.78,-69),(-w*.48,-79),(w*.48,-79),(w*.78,-69),(w*.78,-19)],r.shell,3.5)
        shape(c,[(-w,-18),(-w*.82,-28),(w*.85,-28),(w,-18),(w*.90,5),(-w*.90,5)],r.shell)
        line(c,[(-w*.8,-11),(0,-8),(w*.8,-11)],r.light,1.5)
        # Integrated luggage bins, handles, and low platform bumper.
        shape(c,[(x-24,-23),(x-24,-49),(x-18,-55),(x+5,-55),(x+10,-49),(x+10,-23)],'#9c7151',INK,1.2)
        line(c,[(x-19,-48),(x-10,-50),(x-5,-47)],'#e4b583',1.4)
        c.line([(x-12,-55),(x-12,-60),(x-3,-60),(x-3,-55)],DARK,2.5)
        shape(c,[(x+1,-23),(x+1,-40),(x+6,-46),(x+23,-46),(x+27,-40),(x+27,-23)],r.accent,INK,1.2)
        c.line([(x+9,-46),(x+9,-51),(x+18,-51),(x+18,-46)],DARK,2.1)
        line(c,[(x+5,-27),(x+22,-27)],r.light,1.)
    else:
        # Wedge-shaped, low survey platform with a visible elevated scanning mast.
        w=33*(.78+.22*abs(v.c))
        shape(c,[(-w,-1),(-w*.86,-18),(-w*.41,-30),(w*.22,-28),(w*.83,-17),(w,-3),(w*.82,10),(-w*.80,10)],r.shell)
        shape(c,[(-w*.96,1),(-w*.45,5),(w*.48,4),(w*.95,-2),(w*.80,10),(-w*.8,10)],r.shadow,None)
        line(c,[(-w*.65,-17),(-w*.30,-23),(w*.20,-22)],r.light,1.9)
        x=dx*9
        shape(c,[(x-14,-9),(x+15,-9),(x+12,3),(x-12,3)],r.accent,INK,.95)
        for j in (-1,0,1): c.disk((x+j*7,-3),1.7,r.lamp,None)


def head(c,r,v,blink,talk,power):
    lamp=r.lamp if power>.2 else r.shadow
    if r.style=='mono':
        shape(c,[(-15,-12),(-9,-17),(9,-17),(15,-10),(16,7),(10,11),(-10,11),(-16,5)],r.shell)
        line(c,[(-10,-11),(-4,-14),(7,-13)],r.light,1.6)
        # Two instrument-like indicator eyes, not a full visor.
        x=v.s*4
        if v.c>.05:
            for s in (-1,1):
                c.oval((x+s*5.8*v.c,-2),3.9,5.5,DARK,INK,.7)
                c.oval((x+s*5.8*v.c,-2),2.3,.8 if blink else 3.2,lamp,None)
            c.line([(x-4,6),(x+4,6)],r.accent,1.4+talk)
    elif r.style=='trolley':
        # Friendly face mounted on the rack's crossbar, broad and flat.
        shape(c,[(-19,-9),(-15,-15),(15,-15),(19,-9),(17,5),(10,10),(-10,10),(-17,5)],r.shell)
        if v.c>.05:
            x=v.s*4
            shape(c,[(x-12,-7),(x+12,-7),(x+11,4),(x-11,4)],DARK,INK,.8)
            for s in (-1,1):c.oval((x+s*5,-2),2.3,.6 if blink else 2.7,lamp,None)
            line(c,[(x-4,2),(x,3+talk),(x+4,2)],lamp,.9)
    else:
        # Twin surveying barrels and a small bubble-level between them.
        shape(c,[(-23,-7),(-16,-13),(16,-13),(23,-7),(21,7),(-21,7)],r.shell)
        for s in (-1,1):
            x=s*13*(.6+.4*abs(v.c))+v.s*3
            c.oval((x,-1),6.3,8.0,r.accent,INK,1.)
            c.oval((x,-1),4.4,6,DARK,INK,.7)
            c.oval((x,-1),2.7,.7 if blink else 3.5,lamp,None)
        c.oval((0,-9),5.2,2.0,r.light,INK,.65)
        c.disk((math.sin(talk)*2,-9),1.1,r.accent,None)


def view_frame(r,row='idle',i=0,n=12,yaw=0.):
    t=phase(row,i,n); a=math.tau*t
    strike=strike_pose(row,t)
    walking=row=='walk'; work=math.sin(math.pi*t)**2 if row=='interact' else 0.
    hurt=math.sin(math.pi*t) if row=='hit' else 0.; dead=t*t*(3-2*t) if row=='death' else 0.
    bob=.6*math.sin(2*a) if walking else .3*math.sin(a) if row=='idle' else 0.
    v=View('wheel',yaw,'Wheel robot',pitch=9.)
    c=PartScene(context(r),subpixel=True)
    cy=GROUND-27
    def P(q):
        x,y=v.project(q);return SIZE[0]/2+x,cy+y
    def draw_wheel(item):
        name,p,rad=item; spin=(t if walking else .40*strike.extension-.13*strike.windup)*(1 if v.s>=0 else -1)
        paint(c,name,P(p),('wheel',name,round(yaw,3),round(spin,5)),
              lambda c:track(c,r,v,spin) if r.style=='track' else tire(c,r,v,rad,spin))
    parts=sorted(wheels(r),key=lambda item:v.depth(item[1]))
    # Place the far wheels behind the shell. The monowheel remains under its fork.
    for item in parts:
        if v.depth(item[1])<0 or r.style=='mono':draw_wheel(item)
    # Suspension preload and forward pitch, not baked world translation.
    suspension=2.5*strike.windup-1.4*strike.extension
    pitch=v.s*(8*strike.extension-6*strike.windup)
    paint(c,'chassis',P((0,bob+5*dead+suspension,0)),('chassis',round(yaw,3)),lambda c:chassis(c,r,v),angle=pitch)
    if r.style=='trolley':
        # Front caster is mounted to the platform through a real swivel fork.
        p,q=P((0,4+bob+5*dead,22.)),P((0,19.,22.))
        span=math.dist(p,q)
        paint(c,'caster_fork',p,('caster_fork',round(span,4)),
              lambda c:(c.line([(0,0),(0,span)],INK,6.),c.line([(0,0),(0,span)],r.shadow,3.5)),
              angle=math.degrees(math.atan2(-(q[0]-p[0]),q[1]-p[1])))
    for item in parts:
        if v.depth(item[1])>=0 and r.style!='mono':draw_wheel(item)
    if r.style=='mono': root=(0,-67+bob+5*dead,2); top=(0,-73+bob+10*dead-3*work,8+work*3)
    elif r.style=='trolley': root=(0,-76+bob+5*dead,0); top=(0,-82+bob+9*dead-3*work,5+work*4)
    else: root=(0,-22+bob+5*dead,0); top=(0,-61+bob+24*dead-12*work,10+work*12)
    # Mast is distinct from the hull and optical instrument; no free-floating head.
    root=(root[0],root[1]+suspension,root[2])
    top=(top[0],top[1]+suspension+3*strike.extension,top[2]+6*strike.extension-4*strike.windup)
    p,q=P(root),P(top)
    span=math.dist(p,q)
    paint(c,'mast',p,('mast',round(span,4)),lambda c:(c.line([(0,0),(0,span)],INK,7),c.line([(0,0),(0,span)],r.shadow,4.4)),angle=math.degrees(math.atan2(-(q[0]-p[0]),q[1]-p[1])))
    talk=abs(math.sin(2*a)) if row=='talk' else 0.
    blink=row=='idle' and i in (5,6) or hurt>.6
    paint(c,'head',q,('head',round(yaw,3),blink,round(talk,4),dead<.8),lambda c:head(c,r,v,blink,talk,1-dead),angle=v.s*(6*work+13*dead-10*hurt+12*strike.extension-6*strike.windup))
    return c.finish(ground_lock=True)


def parents(r):
    result={**{name:'chassis' for name,_,_ in wheels(r)},'mast':'chassis','head':'mast'}
    if r.style=='trolley': result.update({'caster_fork':'chassis','caster':'caster_fork'})
    return result

TARGETS={r.target:target(r,view_frame,parents(r),family='wheel_robot',body={
    'body_plan':'vehicle','body_kind':'Wide' if r.style!='mono' else 'Standard',
    'mass_class':'Medium','locomotion_hint':'Roll'}) for r in ROBOTS}
