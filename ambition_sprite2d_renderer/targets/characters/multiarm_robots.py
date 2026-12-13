"""Four-manipulator civic machines with their own workbench-like body plans.

The four arms have stable anatomical track names, joint-to-tip spatial IK,
and side-specific sockets. Legs and chassis are separate from the work arms.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

from ...authoring.part_scene import PartScene
from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ...chargen.geometry import View
from ._civic_nonhuman_rig import INK,DARK,SIZE,GROUND,context,shape,line,paint,joint,link,phase,target

@dataclass(frozen=True)
class Multiarm:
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
    arm_length:float

ROBOTS=(
    Multiarm('robot_loom','Loom','Textile worker','Repair and weave assigned fabric to specification.', 'ring','#cdb6dc','#8b779d','#f8edff','#7b537d','#fae2a0',28,30,38,19),
    Multiarm('robot_sift','Sift','Materials sorter','Separate discarded materials into their assigned recovery streams.', 'bin','#d4b58a','#a68b61','#fff0c9','#5f827d','#b7f4d1',33,18,34,17),
    Multiarm('robot_quill','Quill','Document processor','Check, stamp, and collate assigned documents.', 'desk','#aabccf','#6c839f','#edf5ff','#97655c','#b7f2ef',22,34,43,19),
)


def arm_pose(r,side,level,work,t,*,strike=0.,windup=0.):
    # Upper arms hold or inspect; lower arms manipulate material independently.
    # Their poles point outward so neither pair folds through the chassis.
    x=r.width*(.77 if level==0 else .90)
    y=-r.height*(.55 if level==0 else -.12)
    root=(side*x,y,1. if level==0 else 3.)
    spread=17+5*work if level==0 else 15-3*work
    wave=math.sin(math.tau*t+(0 if side<0 else math.pi))
    goal=(side*(x+spread), y+(-1-13*work if level==0 else 14-5*work)+2*work*wave,
          9+8*work if level==0 else 15+8*work)
    if strike or windup:
        goal=(side*(x+spread-7*strike+3*windup), y+(-2 if level==0 else 5)-8*windup-6*strike,
              8+29*strike-15*windup)
    lengths=(r.arm_length,r.arm_length+2)
    elbow,tip=two_bone_ik_spatial(root,goal,*lengths,(side,.25 if level==0 else .75,-.45),extension_margin=.6)
    return root,elbow,tip,lengths


def leg_anchors(r):
    if r.style=='bin':
        return [(f'{side}_{end}',s*r.width*.60,r.height*.48,z*12.)
                for side,s in [('left',-1),('right',1)] for end,z in [('front',1),('rear',-1)]]
    return [('left',-r.width*.47,r.height*.76,0.),('right',r.width*.47,r.height*.76,0.)]


def leg_pose(r,index,t,walking,bob,dead):
    name,x,y,z=leg_anchors(r)[index]
    side=-1 if x<0 else 1
    # Alternating diagonal pairs for Sift, alternating feet for the others.
    offset= ((index//2+index%2)%2)*.5 if r.style=='bin' else index*.5
    stride,lift,_=sample_step(t+offset,0.,7.,6.,stance=.66) if walking else (0.,0.,0.)
    root=(x,y,z)
    goal=(x+side*(5+5*dead),r.hip_height-bob-lift-8*dead,z+stride+1)
    lengths=(r.hip_height*.50+3,r.hip_height*.46+3)
    knee,tip=two_bone_ik_spatial(root,goal,*lengths,(side,.1,1.),extension_margin=.55)
    return name,root,knee,tip,lengths


def body(c,r,v):
    w=r.width*(.80+.20*abs(v.c)); h=r.height
    if r.style=='ring':
        # Oval loom frame with a genuine open center and spindle bridge.
        outer=[(w*math.sin(math.tau*i/48),h*math.cos(math.tau*i/48)) for i in range(49)]
        inner=[(w*.53*math.sin(math.tau*i/48),h*.58*math.cos(math.tau*i/48)) for i in range(48,-1,-1)]
        c.poly(outer+inner,r.shell,INK,1.5)
        line(c,[(-w*.75,-h*.46),(-w*.45,-h*.78),(0,-h*.86)],r.light,2.)
        line(c,[(-w*.78,h*.23),(-w*.45,h*.76),(w*.29,h*.82)],r.shadow,2.4)
        # Slender physical axle with a spool, preserving the aperture on both sides.
        c.line([(-w*.54,0),(w*.54,0)],DARK,4.)
        c.oval((0,0),8,11,r.accent,INK,1.)
        c.oval((0,-7),8,3,r.light,INK,.8)
        c.oval((0,7),8,3,r.shadow,INK,.8)
        for j in (-3,0,3):c.line([(-5,j),(5,j)],r.light,.9)
        shape(c,[(-w*.53,h*.69),(w*.53,h*.69),(w*.41,h*.97),(-w*.41,h*.97)],r.shadow)
    elif r.style=='bin':
        # Low wide hopper with a toothed lip. The silhouette is a crab-like work platform.
        shape(c,[(-w,-h*.37),(-w*.75,-h*.94),(w*.72,-h*.94),(w,-h*.36),(w*.91,h*.46),(w*.46,h*.86),(-w*.48,h*.86),(-w*.91,h*.43)],r.shell)
        shape(c,[(-w*.96,-h*.12),(-w*.56,h*.34),(w*.53,h*.34),(w*.93,-h*.1),(w*.82,h*.53),(w*.43,h*.84),(-w*.43,h*.84),(-w*.82,h*.53)],r.shadow,None)
        line(c,[(-w*.76,-h*.49),(-w*.45,-h*.75),(w*.46,-h*.75)],r.light,2.)
        if v.c>.10:
            x=v.s*w*.21
            shape(c,[(x-21,-7),(x+21,-7),(x+16,6),(x-16,6)],DARK,INK,1.0)
            for j in range(5):c.line([(x-14+j*7,-5),(x-14+j*7,3)],r.accent,2.)
            for s in (-1,1):c.disk((x+s*19,12),2.6,r.lamp,INK,.65)
    else:
        # Tall narrow desk tower with an asymmetric sloping paper tray.
        shape(c,[(-w*.82,-h*.92),(-w*.20,-h),(.60*w,-h*.80),(w*.88,-h*.42),(w*.78,h*.49),(w*.40,h*.97),(-w*.54,h*.94),(-w*.83,h*.48)],r.shell)
        shape(c,[(-w*.77,h*.23),(-w*.27,h*.53),(w*.65,h*.39),(w*.46,h*.86),(-w*.53,h*.87)],r.shadow,None)
        line(c,[(-w*.60,-h*.76),(-w*.20,-h*.84),(w*.22,-h*.68)],r.light,1.7)
        if v.c>.1:
            x=v.s*w*.23
            shape(c,[(x-11,-13),(x+11,-13),(x+12,-1),(x-12,-1)],DARK,INK,.85)
            c.poly([(x-9,-10),(x+9,-10),(x+15,9),(x-7,9)],'#fff6e5',INK,.85)
            for j in (-4,0,4): c.line([(x-5+j*.18,j),(x+7+j*.18,j)],r.shadow,.9)
            c.disk((x,21),3.2,r.accent,INK,.7)


def head(c,r,v,blink,talk,power):
    lamp=r.lamp if power>.18 else r.shadow
    if r.style=='ring':
        # Small mushroom-like optic atop the loom frame.
        shape(c,[(-19,-5),(-14,-14),(0,-17),(14,-14),(19,-5),(13,7),(-13,7)],r.shell)
        c.oval((v.s*4,-3),11,7,DARK,INK,.85)
        c.oval((v.s*4,-3),6.6,1 if blink else 4.5,lamp,None)
        if not blink:c.disk((v.s*4-2,-5),1.4,r.light,None)
    elif r.style=='bin':
        # Instrument plate sits close to the sorting hopper, not on a long neck.
        shape(c,[(-24,-5),(-17,-12),(17,-12),(24,-5),(20,8),(-20,8)],r.shell)
        for s in (-1,1):
            x=v.s*4+s*10*(.65+.35*abs(v.c))
            c.oval((x,-1),6.5,6.3,r.accent,INK,.85)
            c.oval((x,-1),4.8,4.8,DARK,None)
            c.oval((x,-1),3.1,.65 if blink else 3.2,lamp,None)
        c.line([(-4,4),(4,4)],r.accent,1.3+talk)
    else:
        # Sloped retro dictation microphone/eye housing; no familiar visor helmet.
        shape(c,[(-14,-13),(4,-17),(15,-10),(17,2),(9,11),(-14,7),(-18,-2)],r.shell)
        x=v.s*4
        c.oval((x,-3),8,7,DARK,INK,.8)
        c.oval((x,-3),4.9,.85 if blink else 4.2,lamp,None)
        for j in (-1,0,1):c.disk((j*3+1,7),1.1,r.accent if talk<.1 else lamp,None)
        c.line([(-9,-13),(-11,-21)],DARK,2.)
        c.disk((-11,-21),2.5,r.accent,INK,.8)


def tool(c,r,level,opened):
    c.oval((0,0),5.2,4.8,r.shadow,INK,1.)
    if r.style=='desk' and level==1:
        # Stamping tool, with a flat rubber contact pad.
        c.line([(0,2),(0,9)],DARK,3.5)
        shape(c,[(-6,8),(6,8),(6,13),(-6,13)],r.accent,INK,.85)
        line(c,[(-4,10),(4,10)],r.light,.8)
    else:
        # The broad sorting pincers contrast with the delicate loom hooks.
        width=7. if r.style=='bin' else 4.5
        end=9. if level==0 else 12.
        for s in (-1,1):
            x=s*width*(1.0 if opened else .62)
            shape(c,[(s*2,1),(x,4),(x,end-2),(s*1.4,end),(s*2,end-4)],r.shell,INK,.85)
        c.disk((0,-.3),1.6,r.accent,None)


def foot(c,r,v):
    rx=7.4 if r.style=='bin' else 8.5
    shape(c,[(-rx,-1),(-rx*.48,-5),(rx*.5,-5),(rx,-1),(rx*.84,4),(-rx*.83,4)],r.shell,INK,1.)
    line(c,[(-rx*.64,2),(0,3),(rx*.64,2)],r.accent,1.4)


def view_frame(r,row='idle',i=0,n=12,yaw=0.):
    t=phase(row,i,n); a=math.tau*t
    strike=strike_pose(row,t)
    work=math.sin(math.pi*t)**2 if row=='interact' else .22*(1+math.sin(a)) if row=='talk' else 0.
    hurt=math.sin(math.pi*t) if row=='hit' else 0.; dead=t*t*(3-2*t) if row=='death' else 0.
    walk=row=='walk'; bob=-1.1*math.cos(2*a) if walk else .4*math.sin(a) if row=='idle' else 0.
    cy=GROUND-r.hip_height+bob+8*dead-6
    v=View('fourarm',yaw,'Four-arm robot',pitch=10.)
    c=PartScene(context(r),subpixel=True)
    def P(q):
        x,y=v.project(q);return SIZE[0]/2+x,cy+y
    legs=[leg_pose(r,j,t,walk,bob,dead) for j in range(len(leg_anchors(r)))]; legs.sort(key=lambda l:v.depth(l[1]))
    def draw_leg(l):
        name,root,knee,tip,lengths=l; name='leg_'+name
        p,q,s=map(P,(root,knee,tip))
        joint(c,name+'_hip',p,4.8,r)
        link(c,name+'_upper',p,q,lengths[0],6.,r)
        joint(c,name+'_knee',q,3.5,r)
        link(c,name+'_lower',q,s,lengths[1],5.1,r)
        paint(c,name+'_foot',s,('foot',round(yaw,3)),lambda c:foot(c,r,v))
    for l in legs:draw_leg(l)
    arms=[]
    for side in (-1,1):
        for level in (0,1):
            active=level==1
            pose=arm_pose(r,side,level,work*(1-dead),t,
                          strike=strike.extension if active else 0.,windup=strike.windup if active else 0.)
            name=('left' if side<0 else 'right')+('_upper' if level==0 else '_lower')
            arms.append((name,level,*pose))
    # Split shoulder attachment sides at the shell; each pair stays coherent.
    arms.sort(key=lambda arm:v.depth(arm[2]))
    def draw_arm(arm):
        name,level,root,elbow,tip,lengths=arm
        p,q,s=map(P,(root,elbow,tip))
        joint(c,name+'_socket',p,5.2,r)
        link(c,name+'_link_a',p,q,lengths[0],5.7 if r.style=='bin' else 4.5,r,kind='ribbed' if r.style=='ring' else 'plate')
        joint(c,name+'_elbow',q,3.7,r)
        link(c,name+'_link_b',q,s,lengths[1],5. if r.style=='bin' else 4.2,r)
        angle=math.degrees(math.atan2(-(s[0]-q[0]),s[1]-q[1]))
        opened=work>.25 or (level==1 and strike.windup>.25)
        paint(c,name+'_tool',s,('tool',level,opened),lambda c:tool(c,r,level,opened),angle=angle)
    for arm in arms:
        if v.depth(arm[2])<-.01:draw_arm(arm)
    paint(c,'body',P((0,0,0)),('body',round(yaw,3)),lambda c:body(c,r,v))
    for arm in arms:
        if v.depth(arm[2])>=-.01:draw_arm(arm)
    root=(0,-r.height*.85,0.); top=(0,-r.height-12+6*dead+4*hurt,6+4*work)
    p,q=P(root),P(top)
    joint(c,'neck_socket',p,5.,r)
    link(c,'neck',p,q,20.,5.,r,kind='ribbed')
    blink=row=='idle' and i in (5,6) or hurt>.55
    talk=abs(math.sin(2*a)) if row=='talk' else 0.
    paint(c,'head',q,('head',round(yaw,3),blink,round(talk,4),dead<.82),lambda c:head(c,r,v,blink,talk,1-dead),angle=v.s*(6*work+15*dead-9*hurt))
    return c.finish(ground_lock=True)


def parents(r):
    out={'neck_socket':'body','neck':'neck_socket','head':'neck'}
    for leg,*_ in leg_anchors(r):
        name='leg_'+leg
        out.update({name+'_hip':'body',name+'_upper':name+'_hip',name+'_knee':name+'_upper',name+'_lower':name+'_knee',name+'_foot':name+'_lower'})
    for side in ('left','right'):
        for level in ('upper','lower'):
            name=side+'_'+level
            out.update({name+'_socket':'body',name+'_link_a':name+'_socket',name+'_elbow':name+'_link_a',name+'_link_b':name+'_elbow',name+'_tool':name+'_link_b'})
    return out

TARGETS={r.target:target(r,view_frame,parents(r),family='multiarm_robot',body={
    'body_plan':'Multileg' if r.style=='bin' else 'Biped',
    'body_kind':'Wide' if r.style=='bin' else 'Standard',
    'mass_class':'Medium','locomotion_hint':'Walk'}) for r in ROBOTS}
