"""Living tea vessels of the Magic Dimension.

Both characters share the biped gait and the local-raster part-scene
pipeline. Their vessel bodies, handles, spout, facial features and tea
surface are generated geometrically; no imported concept-art pixels.
The asymmetric hardware stays attached in object space in either facing.
These are living grotesques, not possessed household prop variants.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import partial
import math
from pathlib import Path
from types import SimpleNamespace

from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase, smoothstep, smooth_track, two_bone_ik_spatial, yaw_camera
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...core.curves import catmull_rom_path

FRAME_SIZE = (210, 158)
CX, GROUND = 105., 148.
SIDE_YAW = 42.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90), ('walk',16,75), ('talk',20,75),
             ('front_idle',16,90), ('front_talk',20,75), ('profile_idle',16,90),
             ('turnaround',9,65), ('notice',12,65), ('hit',10,55),
             ('death',16,65), ('death_idle',4,150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                     for r,n,ms in BASE_ROWS}, None, alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','death_idle'}
# Facial expressions and moving liquid/steam are deforming parts; publish
# their authored frames rather than interpolating between mismatched rasters.
TWEENS = []
GAIT = Gait(stride=27., stance=.66, lift=8., swing='cosine')
INK = '#49352f'
GOLD_DARK = '#94602f'
GOLD = '#e5b25c'
GOLD_LIGHT = '#ffe4a1'
BLUE = '#557caa'
BLUE_LIGHT = '#85a6c5'
BLUE_DARK = '#3b547a'


@dataclass(frozen=True)
class Vessel:
    name: str
    display: str
    pot: bool
    # y, horizontal radius; surfaces of revolution.
    rings: tuple[tuple[float,float], ...]
    palette: tuple[str,str,str,str]
    leg: tuple[str,str,str]
    body_box: tuple[int,int,int,int]

    @property
    def scene(self):
        return SimpleNamespace(TARGET_NAME=self.name, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


CUP = Vessel('teacup','Teacup',False,
             ((-73,36),(-69,35.5),(-60,34),(-49,30),(-39,24),(-32,16),(-29,11)),
             ('#8d8492','#c6b8ab','#efe2cd','#fff7e3'),
             ('#925237','#cd8650','#efb378'),(69,75,141,149))
POT = Vessel('teapot','Teapot',True,
             ((-89,16),(-83,20),(-78,28),(-68,34),(-56,35),(-44,31),
              (-35,23),(-30,13),(-28,6),(-27,2)),
             ('#85747b','#b79a77','#e6c58e','#f9e6bc'),
             ('#98704a','#cfa25f','#f5ce83'),(70,35,140,149))
VESSELS = (CUP,POT)


@dataclass(frozen=True)
class Pose:
    phase: float = 0.
    walk: float = 0.
    bob: float = 0.
    mouth: float = .1
    blink: float = 0.
    dead: float = 0.
    alarm: float = 0.


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS);a=math.tau*t
    blink={11:.65,12:1.,13:.65}.get(i,0.)
    if row in ('idle','front_idle','profile_idle'):
        return Pose(t,bob=.5*math.sin(a),blink=blink)
    if row=='walk':return Pose(t,1.,-1.5*abs(math.sin(a)))
    if row in ('talk','front_talk'):
        m=smooth_track(t,[(0,.1),(.10,.75),(.18,.18),(.28,1.),(.38,.21),(.49,.87),(.58,.08),(.70,.92),(.79,.29),(.91,.65),(1,.1)])
        return Pose(t,bob=-.5*m,mouth=m,blink=blink)
    if row=='turnaround':return Pose()
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(t,bob=-2.1*k,mouth=.1+.65*k,alarm=k)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(t,bob=2*k,mouth=.1+.7*k,blink=k,alarm=k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(t,bob=12*k,blink=k,dead=k,mouth=.1+.2*k)
    raise ValueError(row)


def mix(a,b,t):return a+(b-a)*t


def shape(c,points,fill,edge=INK,w=1.4):
    c.spline_polygon(points,fill,edge,w,steps=6)


def localize(Q,at):
    def local(q):
        x,y=Q(q);return x-at[0],y-at[1]
    return local


def camera(yaw,p):
    P,depth=yaw_camera(yaw,CX,depth_to_y=.22)
    def Q(q):
        x,y,z=q;return P((x,GROUND+y+p.bob,z))
    def ground(q):
        x,y,z=q;return P((x,GROUND+y,z))
    return Q,ground,depth


def ring_edges(rings,Q):
    left=[];right=[]
    for y,r in rings:
        pts=[Q((r*math.sin(a),y,r*math.cos(a))) for a in (math.tau*i/48 for i in range(48))]
        left.append(min(pts,key=lambda pt:pt[0]));right.append(max(pts,key=lambda pt:pt[0]))
    return left,right


def radius(v,y):
    for (a,ra),(b,rb) in zip(v.rings,v.rings[1:]):
        if a<=y<=b:return mix(ra,rb,(y-a)/(b-a))
    return v.rings[0 if y<v.rings[0][0] else -1][1]


def surface(v,a,y,raise_by=0.):
    r=radius(v,y)+raise_by
    return r*math.sin(a),y,r*math.cos(a)


def ring(c,L,y,r,fill,edge=INK,w=1.3):
    pts=[L((r*math.sin(a),y,r*math.cos(a))) for a in (math.tau*i/48 for i in range(48))]
    c.poly(pts,fill,edge,w)


def surface_mark(c,v,L,depth,a,y,sz,flower):
    root=surface(v,a,y,.3)
    if depth(root)<radius(v,y)*.27:return
    # Draw the decal in angular/surface coordinates, so it follows the ceramic.
    da=sz/max(12.,radius(v,y))
    def P(dx,dy):return L(surface(v,a+dx*da,y+dy*sz,.5))
    if flower:
        for j in range(5):
            ang=j*math.tau/5
            x,y0=math.cos(ang)*.68,math.sin(ang)*.68
            c.disk(P(x,y0),max(.85,sz*.23),BLUE_LIGHT if j%2 else BLUE,None)
        c.disk(P(0,0),max(.65,sz*.15),BLUE_DARK,None)
    else:
        c.spline_line([P(-.55,.85),P(0,.15),P(.3,-.65)],BLUE,.7,steps=4)
        shape(c,[P(0,.22),P(-.65,-.22),P(-.75,-.72),P(-.23,-.48)],BLUE,None)
        shape(c,[P(.06,.0),P(.59,-.07),P(.8,-.56),P(.32,-.38)],BLUE_LIGHT,None)


def draw_body(c,v,p,yaw,Q,depth):
    at=Q((0,-51,0));L=localize(Q,at)
    with c.part('body',at=at,key=('shell',yaw)):
        if c.cached:return
        dark,shade,base,light=v.palette
        left,right=ring_edges(v.rings,L)
        # Flat at the lip, smoothly rounded toward the foot. Paint several
        # contour-following colour masses, leaving a cool lower/right shadow.
        def shell(ls,rs,color,edge=None,w=1.):
            # Open interpolation on each flank prevents the cup lip corners
            # from growing spline spikes across the flat rim.
            c.poly(catmull_rom_path(ls,closed=False,steps=7)+
                   catmull_rom_path(rs[::-1],closed=False,steps=7),color,edge,w)
        shell(left,right,dark,INK,1.8)
        def blend(a,b,t):
            rgb=lambda x:tuple(int(x[i:i+2],16) for i in (1,3,5))
            return '#'+''.join(f'{round(mix(x,y,t)):02x}' for x,y in zip(rgb(a),rgb(b)))
        layers=[(shade,.045,.955,-.9),(blend(shade,base,.52),.065,.91,-1.8),
                (base,.095,.85,-2.6),(blend(base,light,.55),.13,.76,-3.2),
                (light,.18,.65,-3.8)]
        for j,(color,lo,hi,dy) in enumerate(layers):
            ls=[];rs=[]
            for i,(a,b) in enumerate(zip(left,right)):
                k=math.sin(math.pi*i/(len(left)-1))
                ls.append((mix(a[0],b[0],lo*(.35+.65*k)),a[1]+dy*(.25+.75*k)))
                rs.append((mix(a[0],b[0],1-(1-hi)*(.35+.65*k)),b[1]+dy*(.25+.75*k)))
            ls[-1]=(ls[-1][0],ls[-1][1]-2.4-j*.45);rs[-1]=(rs[-1][0],rs[-1][1]-2.4-j*.45)
            shell(ls,rs,color)
        if not v.pot:
            # Transfer-printed sprigs and little blue blossoms, baked into
            # the porcelain shell (not into a billboard floating on the face).
            for row,y in enumerate((-64.,-55.,-46.,-38.)):
                for j in range(11):
                    a=(j+row*.52)*math.tau/11
                    surface_mark(c,v,L,depth,a,y,4.1 if row!=3 else 3.0,(j+row)%3==0)
            ring(c,L,-30.8,15.2,BLUE_DARK,INK,1.1)
            ring(c,L,-29.0,13.4,GOLD,INK,1.2)
            ring(c,L,-30.3,11.8,light,None)
            # Lip and inner ceramic wall; tea gets its own moving part.
            ring(c,L,-72.5,36.,GOLD_DARK,INK,1.5)
            ring(c,L,-73.,34.5,GOLD_LIGHT,GOLD,1.1)
            ring(c,L,-73.0,31.5,'#b09378',INK,.8)
            ring(c,L,-72.6,29.8,'#60422f',None)
        else:
            # Restrained weathering flecks and hairline crazing in old glaze.
            for j in range(37):
                a=(j*2.399963)%math.tau;y=-80+(j*17%43)
                q=surface(v,a,y,.3)
                if depth(q)<radius(v,y)*.30:continue
                x,yy=L(q);r=.5+(j%4)*.2
                c.oval((x,yy),r,r*.65,'#b69b7c' if j%3 else '#9b806a',None,angle=j*31)
                if j%9==0:c.spline_line([(x-1,yy-1),(x+.6,yy+1),(x-.2,yy+2.7)],'#a58a73',.6,steps=4)
            # A glossy highlight follows the upper-left shoulder.
            q=L(surface(v,math.radians(-yaw)-.52,-76.,.5))
            c.oval(q,5.8,2.1,blend(base,light,.84),None,angle=-28)
            ring(c,L,-89,17.5,shade,INK,1.1)


# Handle and spout axes are deliberately a little oblique in object space.
# At both three-quarter headings they remain the same physical attachments.
HANDLE_AXIS=(-.995,-.10)
SPOUT_AXIS=(.995,.10)


def axis_pt(axis,r,y):return axis[0]*r,y,axis[1]*r


def draw_handle(c,v,yaw,Q):
    axis=HANDLE_AXIS;at=Q(axis_pt(axis,25,-52));L=localize(Q,at)
    with c.part('handle',at=at,parent='body',key=('handle',yaw)):
        if c.cached:return
        if v.pot:
            knots=[(29,-48),(43,-44),(57,-51),(63,-67),(61,-84),(50,-94),
                   (37,-93),(30,-85),(31,-78),(38,-77),(41,-82)]
            width=9.;shade='#a37b46';fill='#d7ab67';light='#f9df9e'
        else:
            knots=[(27,-44),(37,-39),(50,-46),(54,-57),(51,-69),(40,-75),(32,-69)]
            width=7.;shade='#a69b98';fill='#e3d3bd';light='#fff2d6'
        pts=[L(axis_pt(axis,r,y)) for r,y in knots]
        c.spline_line(pts,INK,width+2,steps=7)
        c.spline_line(pts,shade,width,steps=7)
        c.spline_line([(x-.8,y-1.1) for x,y in pts],fill,width*.72,steps=7)
        c.spline_line([(x-1.8,y-1.6) for x,y in pts],light,width*.23,steps=7)
        for r,y in (knots[0],knots[-1]):
            q=L(axis_pt(axis,r,y));c.oval(q,width*.67,width*.62,fill,INK,1.0)
            c.oval((q[0]-.9,q[1]-.9),width*.34,width*.25,light,None)


def ribbon(c,points,radii,shade,fill,light):
    normals=[]
    for i in range(len(points)):
        a=points[max(i-1,0)];b=points[min(i+1,len(points)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1];m=max(.01,math.hypot(dx,dy));normals.append((-dy/m,dx/m))
    def edge(i,u):
        x,y=points[i];nx,ny=normals[i];return x+nx*radii[i]*u,y+ny*radii[i]*u
    shape(c,[edge(i,-1) for i in range(len(points))]+[edge(i,1) for i in reversed(range(len(points)))],shade,INK,1.6)
    shape(c,[edge(i,-.81) for i in range(len(points))]+[edge(i,.38) for i in reversed(range(len(points)))],fill,None)
    c.spline_line([edge(i,-.47) for i in range(len(points))],light,2.,steps=6)


def draw_spout(c,yaw,Q):
    at=Q(axis_pt(SPOUT_AXIS,25,-55));L=localize(Q,at)
    with c.part('spout',at=at,parent='body',key=('spout',yaw)):
        if c.cached:return
        points=[L(axis_pt(SPOUT_AXIS,r,y)) for r,y in ((25,-54),(34,-53),(45,-57),(54,-66),(62,-78),(72,-83))]
        # Ceramic collar visually joins the widening root to the pot's belly.
        c.oval(points[0],10.2,12.1,'#ad906e',INK,1.25,angle=-22)
        c.oval((points[0][0]-.8,points[0][1]-1.1),8.6,9.8,'#dfbc83',None,angle=-22)
        ribbon(c,points,[10.,10.,8.5,6.7,5.2,5.3],'#a68b74','#e4c392','#f8e2b7')
        tip=points[-1];a=points[-2];angle=math.degrees(math.atan2(tip[1]-a[1],tip[0]-a[0]))+90
        c.oval(tip,6.2,3.3,'#dfbe8a',INK,1.4,angle=angle)
        c.oval(tip,4.4,1.9,'#554335',None,angle=angle)
        c.oval((tip[0]-.5,tip[1]-.6),3.6,.9,'#897055',None,angle=angle)


def draw_lid(c,p,yaw,Q):
    # A small animated lid settle punctuates a startled expression.
    lift=-2.7*p.alarm;at=Q((0,-89+lift,0));L=localize(Q,at)
    with c.part('lid',at=at,parent='body',key=('lid',yaw)):
        if c.cached:return
        c.oval((0,0),21,4.7,'#a2805a',INK,1.5)
        shape(c,[(-19,-1),(-15,-7),(-8,-11),(0,-12),(9,-10),(16,-6),(19,-1),(0,2)],'#d8b47f',INK,1.4)
        shape(c,[(-14,-3),(-10,-7),(-4,-10),(2,-10),(8,-7),(5,-4)],'#f6dfae',None)
        c.oval((0,0),21,2.8,GOLD,INK,1.0)
        c.spline_line([(-18,-.9),(-5,-1.3),(7,-1.3),(17,-.8)],GOLD_LIGHT,1.1,steps=5)
        c.oval((0,-12.3),5.1,2.7,GOLD_DARK,INK,1.)
        c.oval((0,-18.5),6.7,6.2,GOLD,INK,1.2)
        c.oval((-1.9,-20.),3.0,2.6,GOLD_LIGHT,None)
        c.oval((0,-24.1),3.0,1.8,GOLD,INK,.9)


def draw_tea(c,p,yaw,Q):
    at=Q((0,-72.2,0))
    with c.part('tea',at=at,parent='body'):
        k=math.sin(math.tau*p.phase)
        c.oval((0,0),29.6,6.4,'#85481f','#633a24',.75)
        c.oval((-1.5,0),26.8,4.9,'#b86d30',None)
        c.oval((1.8*k,.35),21.5,3.4,'#d08c45',None)
        c.oval((2.2*k,-.2),17.5,2.7,'#a85f2a',None)
        c.spline_line([(-21,1.5),(-13,-.7),(2,-1.4),(16,.2)],'#f1bd72',1.1,steps=6)
        c.spline_line([(-14,2.4),(-4,3.0),(10,1.8)],'#7b421e',.85,steps=5)
        c.oval((-17,-2.5),3.3,.75,'#ffdc9d',None)


def draw_steam(c,p,Q):
    if p.dead>.3:return
    at=Q((0,-73.,0));a=math.tau*p.phase
    with c.part('steam',at=at,parent='tea'):
        # Two soft, tapering curls remain attached to the liquid surface.
        for j in range(2):
            x=-6+j*10;h=24-j*5;w=2.5-j*.65
            points=[(x,0),(x+2*math.sin(a+j),-5),(x+5+2*math.sin(a+.9+j),-11),
                    (x-2+3*math.sin(a+1.5+j),-17),(x+6+4*math.sin(a+2+j),-h)]
            left=[(px-w*(1-i/len(points)),py) for i,(px,py) in enumerate(points)]
            right=[(px+w*(1-i/len(points)),py) for i,(px,py) in enumerate(points)]
            shape(c,left+right[::-1],(244,220,172,150),None)
            c.spline_line([(px-.5,py) for px,py in points],(255,241,207,175),.8,steps=5)


def eye_width(yaw,angle):
    return max(.30,math.cos(math.radians(yaw)+angle))


def draw_cup_eye(c,p,yaw,Q,side):
    angle=side*.43;f=eye_width(yaw,angle);r=8.3
    # Bulging eyes have more visible width than a flat pattern on the shell.
    at=Q(surface(CUP,angle,-59.,2.5));rx=r*(.48+.52*f)
    with c.part(('left' if side<0 else 'right')+'_eye',at=at,parent='body',key=('cup_eye',yaw,side,round(p.blink,2),round(p.alarm,2))):
        if c.cached:return
        c.oval((0,1.2),rx+1.65,r+2.1,'#b2a4a1',BLUE_DARK,1.05)
        c.spline_line([(-rx,-r*.65),(0,-r-1.4),(rx,-r*.65)],'#6e6266',1.2,steps=5)
        if p.blink>.93:
            c.spline_line([(-rx,0),(0,1.4),(rx,0)],INK,1.3,steps=5);return
        h=r*(1-.87*p.blink+.10*p.alarm)
        c.oval((0,0),rx,h,'#d1c6ae',INK,1.25)
        c.oval((-.3,-.55),rx*.88,h*.84,'#fff2d2',None)
        x=rx*.31*math.sin(math.radians(yaw))+.45
        c.oval((x,-.5),3.2,3.9*(1-.7*p.blink),'#bd8f46',INK,.65)
        c.oval((x,-.6),2.15,2.8*(1-.7*p.blink),'#302b2b',None)
        c.disk((x-.7,-1.7),.9,'#fffdf0',None)


def draw_pot_eye(c,p,yaw,Q):
    # Single almond-shaped eye is inset in the curved front of the pot.
    f=eye_width(yaw,0);rx=17.9*(.56+.44*f);h=11.7*(1-.82*p.blink+.1*p.alarm)
    at=Q((0,-66.,radius(POT,-66.)*.55))
    with c.part('eye',at=at,parent='body',key=('pot_eye',yaw,round(p.blink,2),round(p.alarm,2))):
        if c.cached:return
        c.oval((0,1.8),rx+3.4,14.5,'#ac9179',INK,1.05)
        c.oval((-.1,-1.6),rx+2.4,13.1,'#dfbd88',None)
        c.spline_line([(-rx-2,3),(-rx*.6,11),(0,13),(rx*.7,10),(rx+2,2)],'#927a68',1.05,steps=6)
        if p.blink>.94:
            shape(c,[(-rx,0),(0,-3),(rx,0),(0,2)],'#d4b583',INK,1.1);return
        shape(c,[(-rx,0),(-rx*.55,-h*.78),(0,-h),(rx*.55,-h*.72),(rx,0),
                 (rx*.56,h*.75),(0,h),(-rx*.60,h*.78)],'#e0ad42',INK,1.3)
        shape(c,[(-rx*.88,0),(-rx*.44,-h*.64),(0,-h*.83),(rx*.58,-h*.53),(rx*.83,0),
                 (rx*.55,h*.54),(0,h*.78),(-rx*.58,h*.54)],'#fff0b0',None)
        x=rx*.23*math.sin(math.radians(yaw));ry=max(.9,h*.80);irx=min(7.,rx*.48)
        c.oval((x,-.2),irx,ry,'#58799e',INK,.9)
        c.oval((x+.1,.6),irx*.77,ry*.80,'#8eaeca',None)
        c.oval((x,-.6),irx*.52,ry*.63,'#262e40',None)
        c.disk((x-irx*.22,-ry*.33),max(.7,irx*.25),'#fff9e8',None)
        c.spline_line([(-rx-1,0),(-rx*.53,-h*.82),(0,-h),(rx*.6,-h*.71),(rx+1,0)],INK,1.6,steps=6)
        c.spline_line([(-rx,-h*.6),(0,-h-2.1),(rx,-h*.55)],'#f4dcb0',1.4,steps=6)


def draw_cup_mouth(c,p,yaw,Q):
    f=eye_width(yaw,0);at=Q(surface(CUP,0,-48.,2.4));s=.49+.51*f
    with c.part('mouth',at=at,parent='body',key=('cup_mouth',yaw,round(p.mouth,2))):
        if c.cached:return
        h=1.+p.mouth*4.6
        shape(c,[(-8*s,1),(0,-1),(8*s,1),(5*s,h+2),(0,h+3),(-5*s,h+2)],'#533529',INK,.9)
        if p.mouth>.3:
            c.oval((0,h+1),3.5*s,1.4,'#d98860',None)
        # Tea-coloured moustache, curling up at each end. The right tip's
        # dangling drop is attached to the moustache, never a particle decal.
        for side in (-1,1):
            def P(x,y):return side*x*s,y
            end_y=3.+p.mouth*1.2
            pts=[P(0,-2.3),P(5,-4.1),P(11,-2.8),P(18,1.),P(24,1.6),P(27,-1),
                 P(27,2.4),P(23,5.0),P(16,4.1),P(9,end_y),P(3,1.9)]
            shape(c,pts,'#9a4c22',INK,1.25)
            shape(c,[P(1,-2),P(6,-3),P(12,-1.5),P(19,1.8),P(25,1.1),P(21,3.1),P(14,2.),P(7,.2)],'#d48742',None)
            c.spline_line([P(4,-2),P(12,-.1),P(19,2.)],'#f5b66c',1.2,steps=5)
        x=27*s;y=2.5;h=5+1.5*p.mouth
        shape(c,[(x-.7,y),(x+.7,y),(x+1.1,y+h*.6),(x+2.3,y+h+1.8),(x+1.1,y+h+4.2),
                 (x-1.4,y+h+3.8),(x-2.1,y+h+1.4),(x-.6,y+h*.55)],'#cb7c33',INK,.8)
        c.oval((x-.5,y+h+1.4),.8,1.4,'#f9c87c',None)


def draw_pot_mouth(c,p,yaw,Q):
    f=eye_width(yaw,0);at=Q((0,-45.,radius(POT,-45.)*.61));s=.48+.52*f
    with c.part('mouth',at=at,parent='body',key=('pot_mouth',yaw,round(p.mouth,2))):
        if c.cached:return
        # A subtle crease under the cyclopean eye, not a second dominant face.
        h=.5+3.6*p.mouth
        shape(c,[(-7*s,-.6),(0,.1),(7*s,-.6),(4*s,h),(0,h+.6),(-4*s,h)],'#765641',INK,.9)
        c.spline_line([(-6*s,2+h),(0,3+h),(6*s,2+h)],'#f3d9a8',.8,steps=5)
        if p.mouth>.5:c.oval((0,h*.72),3.0*s,.8,'#bd8665',None)


def segment(c,v,name,a,b,r0,r1,parent,far):
    dx,dy=b[0]-a[0],b[1]-a[1];L=max(.2,math.hypot(dx,dy));angle=math.degrees(math.atan2(dy,dx))
    dark,fill,light=v.leg
    with c.part(name,at=a,degrees=angle,parent=parent,key=(name,round(L,2),far)):
        if c.cached:return
        shape(c,[(-r0*.65,-r0),(L*.36,-r0*.77),(L*.76,-r1*.78),(L,-r1),(L+r1*.65,0),
                 (L,r1),(L*.72,r1*.68),(L*.3,r0*.72),(-r0*.65,r0),(-r0,0)],dark if far else fill,INK,1.25)
        c.spline_line([(0,-r0*.52),(L*.43,-r0*.37),(L,-r1*.36)],fill if far else light,1.5,steps=5)
        c.disk((L,0),r1*.86,dark if far else fill,INK,.8)
        c.oval((L-.55,-.55),r1*.47,r1*.39,fill if far else light,None)


def draw_leg(c,v,p,yaw,Q,ground,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    step,lift=GAIT.foot_offset(p.phase,0 if side<0 else .5)
    hip=(side*13.4,-34.+p.bob,-1.)
    # Gait goal stays ground-relative while the ceramic body bobs.
    goal=(side*(17.+5*p.dead),-4.2-lift*p.walk,step*p.walk+2.+6*p.dead)
    knee,ankle=two_bone_ik_spatial(hip,goal,18.,17.,(side*.36,0.,-1.),fold_margin=.35,extension_margin=.35)
    a,b,d=map(ground,(hip,knee,ankle))
    dark,fill,light=v.leg
    with c.part(name+'_socket',at=a,parent='body',key=('socket',yaw,far)):
        if not c.cached:
            c.oval((0,-.4),5.8,4.5,dark,INK,1.0)
            c.oval((-.5,-1.1),4.4,2.8,fill,None)
    segment(c,v,name+'_upper',a,b,4.8,3.5,name+'_socket',far)
    segment(c,v,name+'_lower',b,d,3.45,2.65,name+'_upper',far)
    with c.part(name+'_foot',at=d,parent=name+'_lower',key=('foot',yaw,far)):
        if c.cached:return
        P,_=yaw_camera(yaw,0.,depth_to_y=.22)
        color=dark if far else fill
        c.oval(P((0,1,2)),4.2,3.2,color,INK,1.05)
        # Three round-toed, organic clawlike digits, not porcelain feet.
        for x,z in ((-4.4,7),(0,10),(4.4,7)):
            pts=[P((0,1,1)),P((x*.58,1.5,z*.55)),P((x,2.1,z)),P((x*.92,1.3,z+1.5))]
            c.spline_line(pts,INK,4.0,steps=5)
            c.spline_line(pts,color,2.6,steps=5)
            c.spline_line([(xx-.2,yy-.65) for xx,yy in pts[:3]],fill if far else light,.7,steps=5)
        c.oval(P((0,-.4,1.5)),2.9,1.7,fill if far else light,None)


def view_frame(v,p,yaw):
    Q,ground,depth=camera(yaw,p);c=PartScene(v.scene,subpixel=True)
    far,near=sorted((-1,1),key=lambda s:depth((s*17,0,0)))
    draw_leg(c,v,p,yaw,Q,ground,far,abs(yaw)>15.)
    draw_leg(c,v,p,yaw,Q,ground,near,False)
    hnear=depth(axis_pt(HANDLE_AXIS,36,0))>4.
    snear=depth(axis_pt(SPOUT_AXIS,36,0))>4.
    if not hnear:draw_handle(c,v,yaw,Q)
    if v.pot and not snear:draw_spout(c,yaw,Q)
    draw_body(c,v,p,yaw,Q,depth)
    if hnear:draw_handle(c,v,yaw,Q)
    if v.pot:
        draw_lid(c,p,yaw,Q)
        draw_pot_eye(c,p,yaw,Q)
        draw_pot_mouth(c,p,yaw,Q)
        if snear:draw_spout(c,yaw,Q)
    else:
        draw_tea(c,p,yaw,Q)
        # Front and three-quarter views show both eyes, while true profile
        # hides the back-side eye behind the curved body.
        if abs(yaw)<76.:draw_cup_eye(c,p,yaw,Q,far)
        draw_cup_mouth(c,p,yaw,Q)
        draw_cup_eye(c,p,yaw,Q,near)
        draw_steam(c,p,Q)
    return c.finish(ground_lock=True)


def render_frame(v,row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        0. if row.startswith('front_') else (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(v,pose(row,i,n),yaw)


def actor_metadata(v):
    face_y=GROUND-(66 if v.pot else 59)
    return {
        'actor':{'character_id':v.name,'display_name':v.display},
        'body':{'body_plan':'Biped','body_kind':'Standard','mass_class':'Light',
                'traits':['grotesque','magical','civilian','ceramic'], 'locomotion_hint':'Walk'},
        'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                        'interactions':{'talk':True,'open_doors':['public']}},
        'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
        'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
                  'face_guide':{'center':{'x':CX,'y':face_y},'size':{'w':76.,'h':64.},
                                'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
        'tags':['magical','grotesque','civilian'],
        'authoring_description': ('A one-eyed, golden ceramic teapot grotesque with an ornate handle and curved spout.' if v.pot else
                                  'A blue floral porcelain teacup grotesque with a tea-coloured moustache, steaming tea and little legs.'),
        'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
            'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
            'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
    }


def track_parents(v):
    parents={'handle':'body','mouth':'body'}
    parents.update({'eye':'body','spout':'body','lid':'body'} if v.pot else
                   {'left_eye':'body','right_eye':'body','tea':'body','steam':'tea'})
    for side in ('left','right'):
        n=side+'_leg';parents.update({n+'_socket':'body',n+'_upper':n+'_socket',n+'_lower':n+'_upper',n+'_foot':n+'_lower'})
    return parents


def render(v,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    fn=partial(render_frame,v);parents=track_parents(v)
    out=build_sheet(target=v.name,rows=ROWS,render_fn=fn,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=actor_metadata(v),
        body_metrics_fn=lambda w,h:body_metrics_for_box(v.body_box,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=parents,tween_rows=TWEENS)
    parts=publish_rig_flipbook(v.name,ROWS,fn,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=parents,require_parts=True,
        gait_cycle_px={r:GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={v.name:{'render':partial(render,v),'actor_metadata':actor_metadata(v)} for v in VESSELS}
