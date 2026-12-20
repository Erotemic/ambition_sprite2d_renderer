"""Civic robot dogs: three quadruped chassis on a shared four-contact rig.

The inspection dog has a low sensor nose and armored hip drives. The pet
has a distinct head, muzzle, ears and wagging tail. The rescue walker has a
longer stance and an instrument mast. All attachments live in body space;
walk targets use the shared stance/swing sampler and spatial two-bone IK.
Only the authored visuals and objectives are supplied here, not AI or physics.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.part_scene import PartScene
from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ...chargen.geometry import View, hull
from ._civic_nonhuman_rig import (
    INK, DARK, SIZE, GROUND, context, line, paint, joint, link, phase, target,
)


@dataclass(frozen=True)
class RobotDog:
    target: str
    name: str
    role: str
    objective: str
    style: str
    shell: str
    shadow: str
    light: str
    accent: str
    lamp: str
    half_length: float
    half_width: float
    half_height: float
    height: float
    stride: float
    upper_width: float
    lower_width: float
    mass: str
    booties: bool = False


ROBOTS = (
    RobotDog('robot_bolt', 'Bolt', 'Inspection quadruped',
             'Inspect assigned equipment and report detected faults.', 'inspection',
             '#e6bd48', '#a98739', '#fff0a0', '#cf9631', '#9ee9e8',
             36, 14, 12, 48, 10, 8.5, 5.4, 'Medium'),
    RobotDog('robot_fetch', 'Fetch', 'Companion dog',
             'Accompany the assigned companion and respond to approved requests.', 'pet',
             '#e8e6d7', '#9aa8a4', '#fff9ea', '#479c96', '#acffe1',
             25, 12, 11, 32, 7, 6.4, 4.8, 'Light'),
    RobotDog('robot_trek', 'Trek', 'Search and rescue walker',
             'Locate people needing assistance and relay their positions to responders.', 'rescue',
             '#d88959', '#93604f', '#ffe0ad', '#e5d8af', '#c5f4fd',
             40, 15, 12, 58, 12, 9.4, 6.2, 'Heavy'),
)

# Lateral, down, forward. Preserve the same anatomical tracks at either yaw.
# A lateral-sequence walk with 75% stance gives three supports, not a running trot.
LEGS = (('right_hind', -1, -1, 0.), ('right_front', -1, 1, .25),
        ('left_hind', 1, -1, .5), ('left_front', 1, 1, .75))


def leg_pose(r, index, t, walking, bob=0., collapse=0., *, paw_strike=0., paw_windup=0.):
    name, side, front, offset = LEGS[index]
    w, l = r.half_width, r.half_length
    root = (side * w * .94, r.half_height * .43, front * l * .75)
    stride, lift, _ = sample_step(t + offset, 0., r.stride, r.stride * .68,
                                  stance=.75) if walking else (0., 0., 0.)
    # Feet are slightly outside the body and fore/hind contacts are separate.
    goal = (side * (w + 3.5 + 5 * collapse),
            r.height - bob - collapse * r.height * .48 - lift,
            front * (l * .82 + 3 * collapse) + stride)
    if index==1 and (paw_strike or paw_windup):
        goal=(goal[0],goal[1]-17*paw_strike-12*paw_windup,goal[2]+24*paw_strike-5*paw_windup)
    length = (r.height * .54, r.height * .55)
    knee, tip = two_bone_ik_spatial(root, goal, *length,
                                   (side * .12, 0., -front), extension_margin=.4)
    return name, root, knee, tip, length


def volume(c, v, sections, fill, edge=INK, width=1.5):
    """Silhouette of cross-sections along the forward axis, in local coordinates.

    Section rows are (z, centre-y, lateral radius, vertical radius). This is
    direct graphic paint with no mesh lighting; the same outline turns with yaw.
    """
    points = [v.project((rx * math.cos(a), y + ry * math.sin(a), z))
              for z, y, rx, ry in sections
              for a in (math.tau * i / 20 for i in range(20))]
    c.poly(hull(points), fill, edge, width)


def panel(c, v, points, fill, edge=INK, width=1.):
    c.poly([v.project(p) for p in points], fill, edge, width)


def seam(c, v, points, color, width=1.2):
    line(c, [v.project(p) for p in points], color, width)


def body_art(c, r, v):
    l, w, h = r.half_length, r.half_width, r.half_height
    # Dark structural belly rail underneath the shell.
    volume(c, v, [(-l*.9, h*.40, w*.75, h*.49),
                  (l*.9, h*.40, w*.75, h*.49)], DARK)
    if r.style == 'inspection':
        # Long, low armored deck with a rounded nose and squared-off rear.
        volume(c, v, [(-l, 0, w*.65, h*.62), (-l*.88,-1,w,h),
                      (l*.66,-1,w,h), (l*.97,1,w*.80,h*.70)], r.shell)
        if abs(v.s) > .08:
            x = -math.copysign(w*.94, v.s)
            panel(c,v,[(x,-h*.28,-l*.83),(x,-h*.28,l*.72),
                       (x,h*.48,l*.61),(x,h*.48,-l*.78)],r.shadow,None)
            seam(c,v,[(x,-h*.54,-l*.77),(x,-h*.54,l*.63)],r.light,1.7)
            for z in (-l*.25,-l*.12,l*.01):
                seam(c,v,[(x,h*.0,z),(x,h*.35,z+2)],DARK,1.3)
        # Back-mounted carry rail remains in body space.
        for side in (-1,1):
            x=side*w*.57
            seam(c,v,[(x,-h*.82,-l*.55),(x,-h-4,-l*.50),
                      (x,-h-4,-l*.10),(x,-h*.82,-l*.05)],INK,3.2)
            seam(c,v,[(x,-h*.82,-l*.55),(x,-h-4,-l*.50),
                      (x,-h-4,-l*.10),(x,-h*.82,-l*.05)],DARK,1.7)
    elif r.style == 'pet':
        # Short rounded rump, slim chest, visible soft-colored saddle shell.
        volume(c,v,[(-l,0,w*.5,h*.62),(-l*.63,-1,w,h),
                    (l*.34,-1,w*.83,h*.90),(l*.91,1,w*.64,h*.78)],r.shell)
        volume(c,v,[(-l*.76,-h*.52,w*.79,h*.47),(-l*.20,-h*.53,w*.91,h*.49),
                    (l*.39,-h*.51,w*.75,h*.35)],r.accent,INK,.95)
        if abs(v.s)>.08:
            x=-math.copysign(w*.87,v.s)
            seam(c,v,[(x,0,-l*.61),(x,1,-l*.14),(x,0,l*.25)],r.shadow,1.35)
            p=v.project((x,2,-l*.38))
            c.disk(p,2.5,r.accent,INK,.65)
    else:
        # Rescue chassis with a broad spine and narrow raised nose.
        volume(c,v,[(-l,1,w*.65,h*.65),(-l*.81,-1,w,h),
                    (l*.39,-2,w*.90,h*.95),(l*.96,-1,w*.68,h*.64)],r.shell)
        if abs(v.s)>.08:
            x=-math.copysign(w*.93,v.s)
            panel(c,v,[(x,-h*.34,-l*.76),(x,-h*.42,l*.47),
                       (x,h*.28,l*.62),(x,h*.46,-l*.66)],r.shadow,None)
            seam(c,v,[(x,-h*.55,-l*.77),(x,-h*.65,l*.44)],r.light,1.9)
        # Rescue pack strapped over the back, with a pale equipment band.
        volume(c,v,[(-l*.79,-h-5,w*.83,6),(-l*.65,-h-8,w*.89,8),
                    (-l*.14,-h-8,w*.89,8),(-l*.04,-h-5,w*.78,6)],'#b4bca6',INK,1.25)
        for z in (-l*.59,-l*.24):
            seam(c,v,[(-w*.72,-h-8,z),(-w*.45,-h-15,z),
                      (w*.45,-h-15,z),(w*.72,-h-8,z)],DARK,2.6)


def head_art(c,r,v,blink,power,talking):
    light = r.lamp if power>.18 else r.shadow
    if r.style == 'inspection':
        # Squat faceplate: no humanoid neck or screen helmet.
        volume(c,v,[(-7,0,10,7),(0,0,12,8),(9,0,11,6)],DARK,INK,1.3)
        volume(c,v,[(3,-4,11,3),(8,-3,10,3)],r.shell,INK,.8)
        if v.c>.02:
            for side in (-1,1):
                x,y=v.project((side*5.6,0,9))
                c.oval((x,y),max(1.25,4.0*v.c),4.1,'#1e2b32',INK,.65)
                c.oval((x,y),max(.7,2.6*v.c),.65 if blink else 2.65,light,None)
                if not blink:c.disk((x-.6,y-.9),.75,r.light,None)
        if abs(v.s)>.22:
            x,y=v.project((-math.copysign(11,v.s),0,2))
            c.disk((x,y),3.2,r.accent,INK,.75);c.disk((x,y),1.7,light,None)
    elif r.style == 'pet':
        # Real dog silhouette: rounded skull and a projecting muzzle.
        volume(c,v,[(-10,-1,5,6),(-8,-2,9,10),(-3,-2,12,12),
                    (3,-1,12,11),(8,1,9,8),(10,2,6,5)],r.shell)
        volume(c,v,[(4,4,8,6),(12,4,7,4.7),(16,3,5,3.4),(18,3,3.4,2.2)],'#c1d2cd',INK,1.15)
        # Physical nose cap visible in profile as well as in front.
        if v.c>-.5 or abs(v.s)>.6:
            volume(c,v,[(15,1.8,4.2,2.6),(18,1.9,4.0,2.5),(19,2.0,2.8,1.6)],DARK,INK,.8)
        if v.c>-.05 or abs(v.s)>.4:
            # Only show front-facing or near-side eyes. They are inset lenses.
            for side in (-1,1):
                if v.depth((side*8,-4,5))<0 and abs(v.s)>.65:continue
                x,y=v.project((side*8,-4,5))
                c.oval((x,y),3.65,4.2,DARK,INK,.9)
                c.oval((x,y),2.3,.6 if blink else 2.7,light,None)
                if not blink:c.disk((x-.65,y-.9),.85,r.light,None)
        if v.c>.05 or abs(v.s)>.3:
            x,y=v.project((0,7.5,13));c.oval((x,y),max(1.2,3.5*v.c),.65+1.5*talking,DARK,None)
    else:
        # Narrow forward camera pod with a bright protective brow.
        volume(c,v,[(-10,0,8,6),(-5,-2,10,8),(7,-2,10,7),(12,0,8,5)],DARK)
        volume(c,v,[(-4,-6,10,3),(9,-6,10,3)],r.shell,INK,.9)
        if v.c>.02:
            x,y=v.project((0,-1,12));c.oval((x,y),max(1.2,5.8*v.c),4.8,'#172731',INK,.8)
            c.oval((x,y),max(.7,3.6*v.c),.6 if blink else 3.2,light,None)
        if abs(v.s)>.20:
            x,y=v.project((-math.copysign(9.5,v.s),-1,2))
            c.disk((x,y),3.7,r.accent,INK,.85);c.disk((x,y),2.0,light,None)


def paw_art(c,r,v):
    # A short, rubberized pad with an actual metal ankle socket.
    w = 4.8 if r.style=='pet' else 5.7 if r.style=='inspection' else 6.6
    if r.booties:
        volume(c,v,[(-5,0,w*.8,3),(0,0,w,4),(8,1,w*.86,2.8)],'#b62b46',INK,1.)
        volume(c,v,[(-4,-4,w*.8,2),(3,-4,w*.9,2)],'#ffcb67',INK,.8)
        volume(c,v,[(-5,3,w*.8,1),(8,3,w*.9,1)],DARK,INK,.6)
        return
    volume(c,v,[(-4,0,w*.74,2.9),(0,.8,w,3.5),(7,.8,w*.80,2.8)],DARK,INK,1.)
    volume(c,v,[(-3,-1.7,w*.60,2.5),(3,-1.8,w*.73,2.1)],r.shadow,INK,.75)
    p=v.project((0,-2,1));c.disk(p,1.6,r.accent,INK,.6)


def ear_art(c,r,v,side):
    # The ear is a rigid triangular shell on a head-mounted hinge.
    points=[(0,1,-4),(side*2,-13,-5),(side*6,-17,-2),(side*5,-6,5),(0,1,6)]
    # Small thickness on the folded shell prevents edge-on ears disappearing.
    outline=hull([v.project((x+d,y,z)) for x,y,z in points for d in (-.9,.9)])
    c.poly(outline,r.shell,INK,1.15)
    panel(c,v,[(side*1,-3,4),(side*4,-13,-1),(side*3,-5,4.5)],r.accent,INK,.65)


def view_frame(r,row='idle',i=0,n=12,yaw=45.):
    t=phase(row,i,n); a=math.tau*t
    strike=strike_pose(row,t)
    pet=math.sin(math.pi*t)**2 if row=='petted' else 0.
    walk=row=='walk'; work=math.sin(math.pi*t)**2 if row=='interact' else 0.
    hurt=math.sin(math.pi*t) if row=='hit' else 0.
    dead=t*t*(3-2*t) if row=='death' else 0.
    bob=-1.1*math.cos(4*a) if walk else .45*math.sin(a) if row=='idle' else 0.
    cy=GROUND-r.height-5+bob+dead*r.height*.48
    v=View('robot_dog',yaw,'Robot dog',pitch=8.)
    c=PartScene(context(r),subpixel=True)
    key=round(yaw,3)
    def P(p):
        x,y=v.project(p);return (SIZE[0]/2+x,cy+y)
    l,h=r.half_length,r.half_height
    legs=sorted([leg_pose(r,j,t,walk,bob,dead,
                          paw_strike=strike.extension if r.style=='rescue' else 0.,
                          paw_windup=strike.windup if r.style=='rescue' else 0.) for j in range(4)],
                key=lambda p:v.depth(p[1]))
    def draw_leg(item):
        name,root,knee,tip,lengths=item
        p,q,s=map(P,(root,knee,tip))
        # All four shoulder/hip motors belong to the chassis. Hinge discs
        # overlap the link ends; they are not disconnected little circles.
        joint(c,name+'_hip',p,r.upper_width*.82,r)
        link(c,name+'_upper',p,q,lengths[0],r.upper_width,r)
        joint(c,name+'_knee',q,r.lower_width*.80,r)
        link(c,name+'_lower',q,s,lengths[1],r.lower_width,r,kind='ribbed' if r.style=='inspection' else 'plate')
        paint(c,name+'_paw',s,('paw',key),lambda c:paw_art(c,r,v))
    # At side/3q the far lateral legs are behind the shell; front and hind
    # retain their relative anatomical depth. At head-on yaw the hind legs
    # go behind the chassis and the front pair in front.
    for item in legs:
        if v.depth(item[1])<0:draw_leg(item)
    if r.style=='pet':
        root=(0,-h*.23,-l*.92)
        tip=((6+5*pet)*math.sin(a*(4 if row=='petted' else 2)+work*2),-h-11+6*dead,-l-17)
        elbow,end=two_bone_ik_spatial(root,tip,13.,14.,(0.,-1.,0.),extension_margin=.3)
        p,q,s=map(P,(root,elbow,end))
        joint(c,'tail_socket',p,3.5,r)
        link(c,'tail_lower',p,q,13.,4.,r)
        link(c,'tail_upper',q,s,14.,3.,r)
    paint(c,'body',P((0,0,0)),('body',key),lambda c:body_art(c,r,v))
    for item in legs:
        if v.depth(item[1])>=0:draw_leg(item)
    # Head hinges and work gestures are in the sagittal plane, with the
    # same front socket in either direction. Keep the camera well clear of legs.
    root=(0,-h*.22,l*.82)
    if r.style=='inspection':
        head=(0,-h*.10+4*work+5*dead,l+7)
    elif r.style=='pet':
        head=(0,-h-9+6*work+10*dead,l+5+3*work)
    else:
        head=(0,-h-2+7*work+10*dead,l+9)
    # Inspection: guarded nose shove. Companion: muzzle thrust. Rescue:
    # planted three-foot brace while its front paw pushes away a threat.
    head=(head[0],head[1]+5*pet+3*strike.windup+2*strike.extension,
          head[2]+(10 if r.style=='inspection' else 16 if r.style=='pet' else 3)*strike.extension-6*strike.windup)
    p,s=map(P,(root,head));neck_len=20. if r.style!='inspection' else 12.
    # One telescoping neck/camera mount rather than an invented humanoid neck.
    joint(c,'head_socket',p,4.2 if r.style=='pet' else 5.0,r)
    link(c,'neck',p,s,neck_len,6.5 if r.style!='pet' else 5.2,r,kind='ribbed')
    if r.style=='pet':
        def draw_ear(side):
            pos=(side*8,head[1]-7,head[2]-3)
            flick=(4*math.sin(a+side)*math.sin(math.pi*t) if row=='talk' else 2*math.sin(a)*work)
            flick+=side*(9*pet+10*strike.windup-7*strike.extension)
            paint(c,('left' if side>0 else 'right')+'_ear',P(pos),('ear',key,side),
                  lambda c:ear_art(c,r,v,side),angle=flick+12*dead*side)
        far,near=sorted((-1,1),key=lambda side:v.depth((side,0,0)))
        draw_ear(far)
    blink=row=='idle' and i in (5,6) or hurt>.65 or pet>.28
    talking=abs(math.sin(2*a)) if row=='talk' else 0.
    paint(c,'head',s,('head',key,blink,dead<.82,round(talking,3)),
          lambda c:head_art(c,r,v,blink,1-dead,talking))
    if r.style=='pet':draw_ear(near)
    if r.style=='rescue':
        root=(0,-h-2,l*.15); tip=(0,-h-22-9*work+14*dead,l*.20)
        p,q=map(P,(root,tip));joint(c,'mast_socket',p,4.4,r)
        link(c,'mast',p,q,30.,4.8,r,kind='ribbed')
        def scanner(c):
            volume(c,v,[(-6,0,6.5,3.2),(6,0,6.5,3.2)],r.accent,INK,1.)
            for side in (-1,1):
                x,y=v.project((side*4.5,0,6));c.disk((x,y),1.4,r.lamp if dead<.82 else r.shadow,None)
        paint(c,'scanner',q,('scanner',key,dead<.82),scanner)
    return c.finish(ground_lock=True)


PARENTS={'head_socket':'body','neck':'head_socket','head':'neck'}
for name,*_ in LEGS:
    for part,parent in [('hip','body'),('upper',name+'_hip'),('knee',name+'_upper'),
                        ('lower',name+'_knee'),('paw',name+'_lower')]:
        PARENTS[name+'_'+part]=parent


def parents_for(r):
    out=dict(PARENTS)
    if r.style=='pet':
        out.update(tail_socket='body',tail_lower='tail_socket',tail_upper='tail_lower',
                   left_ear='head',right_ear='head')
    if r.style=='rescue':out.update(mast_socket='body',mast='mast_socket',scanner='mast')
    return out


TARGETS={r.target:target(r,view_frame,parents_for(r),family='robot_dog',
                         body={'body_plan':'Quadruped','body_kind':'Standard',
                               'mass_class':r.mass,'locomotion_hint':'Walk'},
                         extra_rows=(('petted',20,100),)) for base in ROBOTS
                         for r in (base, replace(base, target=base.target+"_booties", booties=True))}
