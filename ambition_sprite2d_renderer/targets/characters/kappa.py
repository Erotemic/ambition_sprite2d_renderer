"""Kappa: a river yokai with a shell and a water-filled crown.

The rig uses fixed-length limb segments, a separate shell, and a head dish
with separate water states. The five views have their own local art. The bow
spills the water; weakness, wrestling and swimming behavior are gameplay tasks.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    direction_degrees, yaw_camera,
    frame_phase as phase, smooth_track as track, smoothstep as smooth, rotate_point as rot, add,
)
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'kappa'
FRAME_SIZE = (240, 208)
CX, GROUND = 112., 180.
BODY_BOX = (76, 42, 149, 181)
TURN_YAWS = (-90, -45, 0, 45, 90)
WALK = Gait(26, .64, 12)
ARM_LENGTHS = (25., 23.)
LEG_LENGTHS = (23., 22.)
SAMPLE_MS = 80
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 400, 320, 480
BASE_ROWS = [('idle',8,120),('walk',10,90),('turnaround',5,90),
             ('notice',5,80),('attack_side',15,80),('swim_sweep',14,70),
             ('swim',10,90),('bow',10,100),('dry_idle',4,140),
             ('hit',5,80),('death',8,100),('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','swim','dry_idle'}

INK='#23372c'
SKIN='#719d58'
LIGHT='#acc580'
SHADE='#477448'
DEEP='#365e42'
FAR='#4a754a'
BELLY='#c1c88b'
BELLY_SHADE='#899f66'
SHELL='#687c4b'
SHELL_DARK='#42573b'
SHELL_EDGE='#9aa16b'
HAIR='#354b36'
HAIR_LT='#546c43'
BEAK='#c7a34f'
BEAK_LT='#e2c678'
BEAK_DK='#8e7036'
WATER='#69c3c8'
WATER_DARK='#34888d'
WATER_LT='#e0f6dc'


@dataclass(frozen=True)
class Pose:
    bob: float=0.
    lean: float=0.
    head: float=0.
    gait: float=0.
    stride: float=0.
    reach: float=0.
    grasp: float=0.
    swim: float=0.
    stroke: float=0.
    bow: float=0.
    water: int=3
    blink: bool=False
    spill: int=0
    slump: float=0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        u=smooth(ms/WINDUP_MS)
        return Pose(bob=5*u,lean=-12*u,head=-5*u,reach=-.8*u,grasp=.6*u)
    if ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        return Pose(bob=track(u,[(0,5),(.3,0),(1,4)]),
                    lean=track(u,[(0,-12),(.3,28),(1,23)]),
                    head=track(u,[(0,-5),(.3,5),(1,8)]),
                    reach=track(u,[(0,-.8),(.3,1),(1,.8)]),
                    grasp=track(u,[(0,.6),(.35,0),(1,1)]))
    k=1-smooth((ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(bob=4*k,lean=23*k,head=8*k,reach=.8*k*k,grasp=k)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); q=math.tau*t
    if row=='idle': return Pose(bob=1.4*math.cos(q), head=2*math.sin(q),blink=i==n-2)
    if row=='walk': return Pose(bob=2*math.cos(2*q), lean=9, gait=t,stride=1,head=-3)
    if row=='turnaround': return Pose()
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(bob=-4*k,head=-10*k,reach=.2*k)
    if row=='attack_side': return attack_pose(i*SAMPLE_MS)
    if row=='swim_sweep':
        load = track(t, [(0, 0), (.33, 1), (.43, 1), (.53, 0), (1, 0)])
        sweep = track(t, [(0, 0), (.41, 0), (.53, 1), (.62, 1), (.86, 0), (1, 0)])
        return Pose(swim=1., bob=4*load-5*sweep, lean=63+10*load-37*sweep,
                    head=-16+9*sweep, gait=.10+.46*sweep, stride=.45,
                    stroke=1.10*sweep-.75*load, grasp=.65*load+.18*sweep)
    if row=='swim': return Pose(bob=2*math.sin(q),lean=64+5*math.sin(q),head=-16,
                                gait=t,swim=1,stride=1,reach=.4*math.sin(q),grasp=.2)
    if row=='bow':
        k=track(t,[(0,0),(.35,1),(.65,1),(1,0)])
        if t>=1: return Pose(bob=6,lean=12,head=7,water=0)
        water=3 if t<.30 else 2 if t<.42 else 1 if t<.53 else 0
        return Pose(bob=5*k,lean=31*k,head=20*k,bow=k,water=water,
                    reach=-.18*k,spill=0 if t<.30 or t>.76 else 1+min(3,int((t-.30)*8)))
    if row=='dry_idle': return Pose(bob=5+math.cos(q),lean=12,head=7,water=0,blink=i==2)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(bob=3*k,lean=-20*k,head=-12*k,grasp=.8*k,blink=k>.3)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=25*k,lean=58*k,head=16*k,grasp=.6*k,water=max(0,3-int(4*k)),blink=k>.35,slump=k)
    raise ValueError(row)


def direction(yaw): return 1 if yaw>=0 else -1


def proj(yaw):
    a=math.radians(yaw)
    return math.sin(a),math.cos(a)


def shape(c,pts,fill,edge=INK,w=1.6): curve(c,pts,fill,edge,w)


# The shell is the back half of an ellipsoid, with a raised ventral rim.
# u is lateral, z points toward the head, and v runs down the shell.
SHELL_RX, SHELL_RY, SHELL_DEPTH, SHELL_RIM = 35., 41., 45., 9.


def shell_projection(yaw):
    """Orthographic projection of the dome, not a turned flat shield."""
    f=abs(proj(yaw)[0]); co=math.sqrt(max(0.,1-f*f)); sign=direction(yaw)
    # A dorsal normal faces the camera only on this angular interval.
    # At zero yaw the front of the rim hides all dorsal scutes.
    limit=-math.degrees(math.atan2(SHELL_RX*co,SHELL_DEPTH*f))
    def P(phi,v,z_offset=0.):
        a=math.radians(phi); r=math.sqrt(max(0.,1-v*v))
        u=SHELL_RX*r*math.sin(a)
        z=SHELL_RIM-SHELL_DEPTH*r*math.cos(a)+z_offset
        return (sign*(u*co+z*f), SHELL_RY*v)
    return P,limit


def _clip_scute(poly,limit):
    """Clip a surface cell at the view's tangent meridian."""
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ina,inb=a[0]<=limit,b[0]<=limit
        if ina:out.append(a)
        if ina!=inb:
            t=(limit-a[0])/(b[0]-a[0]);out.append((limit,a[1]+t*(b[1]-a[1])))
    return out


def _surface_path(P,points,closed=False):
    """Sample straight surface-coordinate edges as curves on the dome."""
    result=[]
    pairs=zip(points,points[1:]+points[:1] if closed else points[1:])
    for a,b in pairs:
        n=max(3,math.ceil(abs(b[0]-a[0])/4),math.ceil(abs(b[1]-a[1])*18))
        result.extend(P(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n))
    if not closed:result.append(P(*points[-1]))
    return result


def shell(c,yaw):
    """Draw curved scutes on the exposed side of a convex carapace."""
    P,limit=shell_projection(yaw)
    co=abs(proj(yaw)[1])
    # Sample vertically by angle to keep the rounded ends smooth.
    vs=[math.sin(-math.pi/2+math.pi*i/64) for i in range(65)]
    back=[P(limit,v) for v in vs]
    rim=[P(-90,v) for v in vs]
    front=[P(90,v,5.) for v in reversed(vs)]
    # The front cap has no dorsal markings. It is mostly behind the torso.
    outline=back+front
    c.poly(outline,SHELL_DARK,None)
    if limit>-89.99:
        c.poly(back+list(reversed(rim)),SHELL,None)
        # The zigzag meridians form interlocking scutes. All cells use the
        # same boundaries in surface coordinates, including clipped cells.
        def meridian(v,knots):
            for (a,x),(b,y) in zip(knots,knots[1:]):
                if v<=b:return x+(y-x)*(v-a)/(b-a)
            return knots[-1][1]
        marginal_knots=[(-1.,-68.),(-.83,-71.),(-.67,-65.),(-.48,-71.),(-.31,-65.),
                        (-.12,-71.),(.05,-65.),(.25,-71.),(.42,-65.),(.62,-71.),(.79,-65.),(1.,-68.)]
        spine_knots=[(-1.,-36.),(-.81,-45.),(-.64,-34.),(-.45,-45.),(-.28,-34.),
                     (-.08,-45.),(.16,-34.),(.38,-45.),(.64,-34.),(.82,-44.),(1.,-36.)]
        boundaries=[lambda v:-90.,lambda v:meridian(v,marginal_knots),
                    lambda v:meridian(v,spine_knots),lambda v:0.]
        rows_by_band=[
            [(-1.,-1.),(-.79,-.73),(-.54,-.48),(-.27,-.22),(.02,.04),(.31,.28),(.56,.52),(.79,.75),(1.,1.)],
            [(-1.,-1.),(-.73,-.64),(-.22,-.28),(.28,.16),(.75,.64),(1.,1.)],
            [(-1.,-1.),(-.64,-.72),(-.28,-.20),(.16,.25),(.64,.69),(1.,1.)],
        ]
        def boundary(fn,lo,hi):
            # Include all corners, so adjacent scutes share the exact edge.
            ys=[lo,hi]+[v for v,_ in marginal_knots+spine_knots if lo<v<hi]
            return [(fn(v),v) for v in sorted(set(ys))]
        def seam(a,b,lo,hi,offset=0.):
            pts=[]
            for i in range(13):
                u=i/12.;v=lo+(hi-lo)*u+.035*math.sin(math.pi*u)+offset
                v=max(-1.,min(1.,v))
                pts.append((a(v)+(b(v)-a(v))*u,v))
            return pts
        def visible_line(points,col,width):
            # Clip each curve segment to the visible hemisphere.
            run=[]
            for a,b in zip(points,points[1:]):
                ina,inb=a[0]<=limit,b[0]<=limit
                if ina and not run:run=[a]
                if ina!=inb:
                    t=(limit-a[0])/(b[0]-a[0]);q=(limit,a[1]+t*(b[1]-a[1]))
                    if ina:
                        run.append(q);c.line(_surface_path(P,run),col,width);run=[]
                    else:run=[q]
                if inb:run.append(b)
            if len(run)>1:c.line(_surface_path(P,run),col,width)
        for band,rows in enumerate(rows_by_band):
            a,b=boundaries[band:band+2]
            for i,((lo,lo2),(hi,hi2)) in enumerate(zip(rows,rows[1:])):
                top=seam(a,b,lo,lo2);bottom=seam(a,b,hi,hi2)
                poly=top+boundary(b,lo2,hi2)[1:]+list(reversed(bottom))[1:]+list(reversed(boundary(a,lo,hi)))[1:]
                visible=_clip_scute(poly,limit)
                if len(visible)<3:continue
                # A bright upper shoulder and a darker underside follow the
                # actual surface; adjacent plates have subtle tone changes.
                v=(lo+hi+lo2+hi2)/4
                light=1.-.18*v-.09*band+.025*(i%2)
                col=tuple(round(k*light) for k in (137,149,89))+(255,)
                c.poly(_surface_path(P,visible,True),col,None)
            for lo,hi in rows[1:-1]:
                visible_line(seam(a,b,lo,hi),SHELL_DARK,1.35)
                if abs(lo)<.85:
                    visible_line(seam(a,b,lo,hi,.042)[2:-2],'#b0b67a',.85)
        for fn in boundaries[1:-1]:
            visible_line(boundary(fn,-1.,1.),SHELL_DARK,1.5)
        # A narrow shaded strip follows the tangent, emphasizing curvature.
        tangent_near=max(-90.,limit-7.)
        c.poly(back+[P(tangent_near,v) for v in reversed(vs)],'#5b6d42',None)
    # The front-facing rim has a distinct raised lip, with its near edge
    # following the ellipse. In profile it reads as a thick curved seam.
    lip_near=[P(-90,v,5.) for v in vs]
    c.poly(rim+list(reversed(lip_near)),SHELL_EDGE,None)
    c.line(rim,SHELL_DARK,1.8)
    c.line(lip_near,'#b2b37c',1.15)
    if co>.02:
        # The inner cap is the front of the shell, not another scute dome.
        cap=[P(-90,v,5.) for v in vs]+[P(90,v,5.) for v in reversed(vs)]
        c.poly(cap,'#576b42',None)
        c.line(lip_near,'#a0a66c',2.3)
        c.line([P(90,v,5.) for v in vs],'#9ca36c',2.0)
    for v in (-.78,-.54,-.27,.02,.31,.56,.79):
        c.line([P(-90,v),P(-90,v,4.)],SHELL_DARK,1.15)
    c.line(outline+[outline[0]],INK,2.0)


def torso(c,yaw):
    f=abs(proj(yaw)[0]); s=direction(yaw)
    rx=23-5*f
    def P(x,y):return (s*x,y)
    def C(pts,col,edge=INK,w=1.5):shape(c,[P(x,y) for x,y in pts],col,edge,w)
    C([(-rx,-24),(-rx-7,-8),(-rx-4,8),(-rx+2,19),(-14,28),(12,28),(rx,17),
       (rx+8,3),(rx+2,-21),(13,-28),(0,-33),(-rx+3,-31),(-rx,-24)],SKIN,INK,2.0)
    C([(-rx,-13),(-rx-3,0),(-rx,13),(-12,21),(-5,24),(7,23),(10,20),
       (-3,16),(-12,9),(-12,-4),(-11,-16),(-16,-21),(-rx,-13)],SHADE,None)
    # The plastron turns around the front, not the center of the shell.
    x=8*f; r=17-5*f
    c.oval(P(x,1),r,24,BELLY,DEEP,1.2)
    c.oval(P(x+3*f,-4),r*.77,18,'#d0d29b',None)
    for j,y in enumerate((-13,-3,8,18)):
        w=r*math.sqrt(max(0,1-(y/25)**2))*.90
        c.line([P(x-w,y),P(x,y+2),P(x+w,y)],BELLY_SHADE,1.3)
    c.line([P(x,-21),P(x+1,-8),P(x,12),P(x+1,22)],BELLY_SHADE,1.0)
    for x,y in ((-rx+4,-17),(-rx+3,-9),(-rx+6,5),(rx-3,-11)):
        c.disk(P(x,y),1.5,DEEP,None)


def beak(c,yaw):
    """A projecting, two-piece keratin bill with a hooked upper edge.

    The front is broad and short. The profile exposes the length of the bill
    and a tucked lower mandible. The intermediate view shows both planes.
    """
    f=abs(proj(yaw)[0]); s=direction(yaw)
    def pt(front,profile):
        return (s*(front[0]+f*(profile[0]-front[0])),front[1]+f*(profile[1]-front[1]))
    def poly(front,profile,color,edge=INK,w=1.5):
        c.poly([pt(a,b) for a,b in zip(front,profile)],color,edge,w)
    def line(front,profile,color,w=1.2):
        c.line([pt(a,b) for a,b in zip(front,profile)],color,w)
    # The smaller lower jaw sits behind the overhanging upper beak.
    poly([(-11,10),(-9,16),(-4,19),(3,20),(9,16),(12,10),(0,12)],
         [(9,10),(12,16),(20,20),(27,19),(30,15),(32,11),(20,12)],
         '#9c7b3d',INK,1.45)
    poly([(-7,13),(-4,17),(3,18),(7,15),(0,14)],
         [(15,13),(20,17),(26,17),(29,15),(22,14)],'#c8a85d',None)
    # Broad root, raised nasal ridge and a sharp downward hook at the tip.
    upper=[(-13,7),(-11,3),(-6,1),(0,1),(6,1),(11,3),(14,7),
           (12,10),(5,12),(0,15),(-5,12),(-11,10)]
    profile=[(8,8),(10,4),(16,2),(23,3),(29,5),(36,7),(40,10),
             (38,15),(35,18),(31,12),(22,12),(12,11)]
    poly(upper,profile,BEAK,INK,1.65)
    # Dorsal plane and the side plane meet along the beak's ridge, rather
    # than a band outlining the mouth like lips.
    poly([(-10,6),(-5,3),(0,2),(6,3),(11,6),(3,7),(0,10),(-3,7)],
         [(12,6),(17,3.8),(23,4),(29,6),(36,8),(29,9),(25,10),(18,8)],
         BEAK_LT,None)
    poly([(0,10),(5,8),(12,8),(11,10),(5,12),(0,14)],
         [(24,10),(31,8),(38,10),(36,14),(35,16),(31,12)],'#ac873f',None)
    line([(-10,10),(-5,12),(0,14),(5,12),(11,10)],
         [(12,11),(22,12),(31,12),(35,17),(38,14)],BEAK_DK,1.05)
    # Small nasal pits on the top of the bill; not a pair of lip dimples.
    for side in (-1,1):
        if side<0 and f>.85:continue
        x,y=pt((side*4.5,5.1),(19+side*1.6,6.2))
        c.oval((x,y),1.2-.3*f,.7,BEAK_DK,None)


def head(c,yaw,blink):
    f=abs(proj(yaw)[0]); s=direction(yaw)
    def P(x,y):return (s*x,y)
    def C(pts,col,ed=INK,w=1.5):shape(c,[P(x,y) for x,y in pts],col,ed,w)
    # Low sloped skull with a flat crown. The ears are small fin-like lobes.
    if f<.9:
        for z in (-1,1):
            x=z*(22-5*f)+5*f
            c.poly([P(x,-7),P(x+z*10,-13),P(x+z*8,-3),P(x+z*4,6),P(x,8)],SHADE,INK,1.5)
            c.line([P(x+z*2,-4),P(x+z*6,-9)],LIGHT,1.2)
    else:
        c.poly([P(-19,-8),P(-27,-16),P(-25,-4),P(-20,8),P(-16,7)],SKIN,INK,1.5)
    C([(-24,-19),(-21,-28),(-9,-31),(0,-30),(13,-31),(25,-23),(25+2*f,-8),
       (29-4*f,4),(24-1*f,17),(12+5*f,21),(-1,25),(-16,23),(-22,13),
       (-28,2),(-28,-10),(-24,-19)],SKIN,INK,2.1)
    C([(-24,-16),(-26,-3),(-22,12),(-12,18),(-5,22),(8,23),(14,20),
       (0,17),(-10,8),(-13,-2),(-13,-14),(-19,-19),(-24,-16)],SHADE,None)
    C([(-15,-20),(-8,-26),(8,-25),(17,-21),(20,-18),(19,-13),(12,-12),
       (1,-15),(-10,-12),(-15,-11),(-18,-14),(-17,-17),(-15,-20)],LIGHT,None)
    eyes=[(-11,-4,7),(11,-4,7)] if f<.1 else [(-9+18*f,-4,7.5)]
    if .1<=f<.9:eyes.append((15+7*f,-5,4.4))
    for x,y,rx in eyes:
        c.oval(P(x,y),rx+2.5,7.6,SHADE,None)
        if blink:c.line([P(x-rx,y+1),P(x,y+2),P(x+rx,y)],INK,1.9)
        else:
            c.oval(P(x,y),rx,4.5,'#e1dda8',INK,1.25)
            c.oval(P(x+2*f,y+.3),2.1,4.0,'#273529',None)
            c.disk(P(x+2*f-1,y-1.9),1.2,'#fbf8d8',None)
            c.line([P(x-rx-1,y-3.6),P(x-2,y-5.4),P(x+rx,y-2.8)],DEEP,2.4)
    beak(c,yaw)
    # Freckles and skin creases.
    for xx,yy,r in ((-18,8,1.4),(-16,12,1),(-12,14,1),(20,5,1.2)):
        c.disk(P(xx+3*f,yy),r,DEEP,None)


def crown(c,yaw,water):
    """A natural basin with a hair fringe and recessed water surface."""
    f=abs(proj(yaw)[0]); s=direction(yaw); ry=8-2*f
    def P(x,y):return (x*s,y)
    c.oval(P(-2,-24),26,10,HAIR,INK,1.5)
    # Unequal wet strands around the circumference; no separate hat.
    for x,h in ((-24,12),(-20,18),(-15,13),(17,8),(21,11),(25,6)):
        c.poly([P(x-4,-25),P(x+3,-25),P(x+2,-19+h*.45),P(x-2,-19+h*.67),P(x-6,-18)],HAIR,INK,.95)
        c.line([P(x-2,-24),P(x-3,-18+h*.3)],HAIR_LT,1.)
    c.oval(P(0,-28),21.5,ry+1.2,SKIN,INK,1.4)
    c.oval(P(0,-28.5),17.8,ry,DEEP,None)
    c.oval(P(0,-27),15.2,ry*.64,SHADE,None)
    if water:
        fill=water/3
        c.oval(P(0,-29+2*(1-fill)),16.5*(.62+.38*fill),ry*(.38+.45*fill),WATER_DARK,None)
        c.oval(P(0,-29.5+2*(1-fill)),15.8*(.62+.38*fill),ry*(.30+.40*fill),WATER,None)
        c.line([P(-10*fill,-31),P(-3,-32.2),P(5*fill,-31.4)],WATER_LT,1.1)
    c.line([P(-18,-26),P(-9,-22),P(4,-21.5),P(17,-25)],LIGHT,1.5)
    c.line([P(-18,-31),P(-9,-35),P(6,-35),P(17,-32)],SHADE,1.2)


def segment(c,length,upper,leg,far):
    """Rounded muscle shapes with overlapping, unlined joint ends."""
    r=(11.2 if upper else 7.8) if leg else (9.1 if upper else 7.0)
    end=(7.4 if upper else 5.1) if leg else (6.7 if upper else 5.0)
    fill=FAR if far else SKIN
    shade=DEEP if far else SHADE
    # The upper haunch and shoulder have a broad rounded root. The lower
    # segment starts inside the joint, so neither piece has a cut edge.
    cap=r*.74 if upper else r*.93
    bulge=r*(1.16 if upper else 1.05)
    left=bezier((-r,-1),(-bulge,length*.20),(-end-1,length*.66),(-end,length),n=18)
    right=bezier((r,-1),(bulge,length*.22),(end+1,length*.68),(end,length),n=18)
    tip=bezier(left[-1],(-end,length+end*.85),(end,length+end*.85),right[-1],n=14)
    root=bezier(right[0],(r,-cap*1.30),(-r,-cap*1.30),left[0],n=16)
    outline=left+tip[1:]+list(reversed(right))[1:]+root[1:]
    c.poly(outline,fill,None)
    # The flank shade narrows with the limb and joins the next piece at
    # the same color. Do not outline the joint across its width.
    shade_edge=bezier((-r*.30,-cap*.68),(-r*.70,length*.25),(-end*.50,length*.78),(-end*.28,length+end*.46),n=20)
    c.poly(left+tip[1:7]+list(reversed(shade_edge)),shade,None)
    c.line(left,INK,1.5)
    c.line(right,INK,1.5)
    if upper:
        c.line(root[1:-1],SHADE if not far else DEEP,1.15)
    # A short highlight follows the muscle, not the joint boundary.
    c.line(bezier((r*.46,1),(r*.84,length*.20),(end*.80,length*.49),(end*.56,length*.71),n=12),
           BELLY_SHADE if far else LIGHT,1.3)
    if upper:
        for x,y in ((-2,5),(1,9),(-3,13)):
            c.disk((x,y),1.25,shade,None)

def web_hand(c,side,grasp,far):
    """A webbed hand with four tapering digits and an opposing thumb."""
    skin=FAR if far else SKIN; shade=DEEP if far else SHADE
    def P(x,y):return (x*side,y)
    fingers=[]
    for j,x in enumerate((-8,-2.5,3,8)):
        length=(12,17,19,14)[j]; spread=(1-grasp)*.56
        tx=x*(1+spread)+2*grasp; ty=12+length*(1-.37*grasp)
        fingers.append((x,tx,ty))
    # A web joins the proximal two thirds of each pair of digits.
    for (x,a,y),(xx,b,yy) in zip(fingers,fingers[1:]):
        c.poly([P(x,7),P(a,y*.72),P((a+b)*.5,min(y,yy)*.62),P(b,yy*.74),P(xx,7)],BELLY_SHADE if far else BELLY,INK,.9)
    for x,tx,ty in fingers:
        c.poly([P(x-2.8,5),P(tx-2.6,ty-6),P(tx-1.1,ty),P(tx+1.4,ty+1),P(tx+3,ty-4),P(x+3,5)],skin,INK,1.3)
        c.line([P(x+1,10),P(tx+1,ty-6)],LIGHT if not far else SHADE,1.)
    c.poly([P(-5.0,-5),P(-8.5,1),P(-17,9),P(-17,14),P(-14,15),P(-9,10),P(-6,13),P(6,14),P(10,6),P(5.0,-5)],skin,None)
    c.line([P(-5.0,-5),P(-8.5,1),P(-17,9),P(-17,14),P(-14,15),P(-9,10)],INK,1.5)
    c.line([P(5.0,-5),P(10,6),P(9,12)],INK,1.5)
    c.line([P(-6,9),P(-1,12),P(5,9)],shade,1.2)


def web_foot(c,yaw,side,far):
    f=abs(proj(yaw)[0]); s=direction(yaw)
    fill=FAR if far else SKIN
    # Forward toes fan in the frontal view and overlap in profile.
    tips=[(-13+22*f,7),(-5+24*f,9),(5+20*f,9),(13+11*f,6)]
    def P(x,y):return (x*s,y)
    contour=[(-5.0,-8),(5.0,-8),(7.5,-5),(10+3*f,-2)]
    for j,(x,y) in reversed(list(enumerate(tips))):
        contour.extend([(x+2,y-2),(x+1,y),(x-2,y-1)])
        if j:contour.append(((x+tips[j-1][0])*.5,(y+tips[j-1][1])*.34))
    contour.extend([(-8,0),(-7,-5),(-5.0,-8)])
    c.poly([P(*q) for q in contour],fill,None)
    c.line([P(*q) for q in contour[1:]],INK,1.5)
    for (x,y),(xx,yy) in zip(tips,tips[1:]):
        c.poly([P(1,-1),P(x,y-3),P((x+xx)*.5,(y+yy)*.34),P(xx,yy-3)],BELLY_SHADE,None)
        c.line([P(1,-1),P((x+xx)*.5,(y+yy)*.34)],SHADE,.9)
    for x,y in tips:
        c.line([P(x-1,y-2.5),P(x+1,y-2)],LIGHT,1.15)
    c.line([P(-7,-3),P(0,-1),P(7,-3)],SHADE,1.4)


def geometry(p,yaw):
    f,co=proj(yaw); sign=direction(yaw)
    # Local body pitch is distinct from a projection of the facing angle.
    tilt=p.lean*f if abs(f)>.01 else 0.
    center=(CX+f*p.slump*3,GROUND-57+p.bob-(12 if p.swim else 0))
    def at(x,y):return add(center,rot((x,y),tilt))
    return center,tilt,at


def _body_point(p,u,y,z):
    """A socket on the torso in lateral, vertical, forward coordinates."""
    z,y=rot((z,y),p.lean)
    cy=GROUND-57+p.bob-(12 if p.swim else 0)
    return u,cy+y,z+p.slump*3


def _project_chain(chain,yaw):
    project, _ = yaw_camera(yaw, CX)
    return tuple(map(project, chain))


def leg_chain(p,side):
    # The legs emerge from the lower lateral openings of the shell. A
    # sagittal knee pole keeps the thighs from bending sideways in front.
    hip=_body_point(p,side*14,15,-5)
    dx,lift=WALK.foot_offset(p.gait,0. if side<0 else .5)
    target=(side*17,GROUND-6-lift*p.stride,3+side*8+dx*p.stride)
    if p.swim:
        q=math.tau*p.gait+side*math.pi/2
        target=(side*19,hip[1]+6+8*math.cos(q),hip[2]-32+9*math.sin(q))
    if p.slump:target=(side*18,GROUND-6,-11+side*8)
    return hip, *two_bone_ik_spatial(hip,target,*LEG_LENGTHS,(side*.32,0.,1.),
                                    fold_margin=.4,extension_margin=.4)


def arm_chain(p,side):
    # These sockets sit in the forward flank, just below the neck. Solve
    # the actual arm once, then project it into each authored view.
    shoulder=_body_point(p,side*19,-20,6)
    gait=math.sin(math.tau*p.gait+(math.pi if side<0 else 0))*p.stride
    target=(side*(24+3*max(0.,p.reach)),shoulder[1]+40-20*max(0.,p.reach)-10*p.bow,
            shoulder[2]+10+side*3+gait*13+31*p.reach)
    if p.swim:
        q=math.tau*p.gait+(math.pi if side<0 else 0)
        target=(side*25,shoulder[1]+12+18*math.cos(q)-9*p.stroke,
                shoulder[2]+20+25*gait+29*p.stroke)
    if p.slump:target=(side*24,GROUND-23,shoulder[2]+12)
    return shoulder, *two_bone_ik_spatial(shoulder,target,*ARM_LENGTHS,(side*.42,0.,-1.),
                                         fold_margin=.4,extension_margin=.4)


def leg_geometry(p,yaw,side):return _project_chain(leg_chain(p,side),yaw)
def arm_geometry(p,yaw,side):return _project_chain(arm_chain(p,side),yaw)

def angle(a,b):return direction_degrees(a, b)-90


def limb(c,p,yaw,side,far,leg,*,project):
    shaded=far and abs(yaw)>1.
    kind='leg' if leg else 'arm'
    prefix=f'{kind}_{side:+d}'
    a,b,d=map(project,(leg_chain if leg else arm_chain)(p,side))
    lengths=LEG_LENGTHS if leg else ARM_LENGTHS
    upper, lower = prefix+'_upper', prefix+'_lower'
    for j,(name,parent,origin,end) in enumerate(((upper,'torso',a,b),(lower,upper,b,d))):
        with c.part(name,key=('segment',leg,j,shaded),at=origin,degrees=angle(origin,end),
                    scale_y=max(.15,math.dist(origin,end)/lengths[j]),parent=parent):
            segment(c,lengths[j],j==0,leg,shaded)
    if leg:
        with c.part(prefix+'_foot',key=('foot',yaw,side,shaded),at=d,
                    degrees=direction(yaw)*(-30 if p.swim else 0),parent=lower):
            web_foot(c,yaw,side,shaded)
    else:
        k=round(p.grasp*4)/4
        # Thumb orientation follows anatomical side, including the left view.
        hand_angle=angle(b,d)
        if not p.swim and not p.slump:
            rest=-direction(yaw)*15 if abs(yaw)>0 else side*8
            blend=min(1.,.35+.65*max(abs(p.reach),p.bow))
            hand_angle=rest+(hand_angle-rest)*blend
        with c.part(prefix+'_hand',key=('hand',side,k,shaded),at=d,degrees=hand_angle,parent=lower):
            web_hand(c,side,k,shaded)


def limb_layer_sides(yaw):
    """Get the far and near sides for the authored view.

    Projection uses x = u*cos(yaw) + z*sin(yaw). Camera-facing depth
    is z*cos(yaw) - u*sin(yaw), so the near lateral socket has the
    opposite sign to yaw in a three-quarter view. Keep the authored
    front and profile layer choices unchanged.
    """
    sign=direction(yaw)
    near=-sign if 1.<abs(yaw)<89. else sign
    return -near,near


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    f,_=proj(yaw); sign=direction(yaw)
    project,_=yaw_camera(yaw,CX)
    center,tilt,at=geometry(p,yaw)
    front=abs(yaw)<1.
    far,near=limb_layer_sides(yaw)
    if not front:
        limb(c,p,yaw,far,True,True,project=project)
        limb(c,p,yaw,far,True,False,project=project)
    with c.part('shell',key=('shell',yaw),at=at(-20*f,-10),degrees=tilt,parent='torso'):shell(c,yaw)
    with c.part('torso',key=('torso',yaw),at=center,degrees=tilt):torso(c,yaw)
    neck=at(7*f,-30)
    with c.part('neck',key=('neck',yaw),at=neck,degrees=tilt,parent='torso'):
        c.oval((0,-3),12,15,SKIN,INK,1.4)
        c.line([(-7,0),(-3,7),(4,8)],SHADE,1.5)
    h=at(11*f,-49)
    # A bow tilts the actual crown; water state and drops are separate draws.
    ha=tilt+f*p.head+(p.bow*18 if abs(f)<.1 else 0)
    with c.part('head',key=('head',yaw,p.blink),at=h,degrees=ha,parent='neck'):head(c,yaw,p.blink)
    with c.part('crown',key=('crown',yaw,p.water),at=h,degrees=ha,parent='head'):crown(c,yaw,p.water)
    if front:
        limb(c,p,yaw,far,True,True,project=project)
        limb(c,p,yaw,far,True,False,project=project)
    limb(c,p,yaw,near,False,True,project=project)
    limb(c,p,yaw,near,False,False,project=project)
    if p.stroke > 1.:
        hand = min((arm_geometry(p,yaw,side)[-1] for side in (-1,1)), key=lambda pt: pt[1])
        drift = max(0., p.gait-.55)*40.
        with c.part('sweep_bubbles', at=add(hand,(sign*(9.+drift),-4.)),
                    parent='torso', key=('sweep_bubbles',sign)):
            c.line([(0,3),(5*sign,0),(10*sign,-1)],WATER_LT,1.35)
            c.disk((13*sign,-4),2.2,None,WATER_LT,.95)
            c.disk((19*sign,-1),1.45,None,WATER_LT,.8)
            c.disk((23*sign,-6),1.,WATER_LT,None)
    if p.spill:
        # Drops fall in world Y. They do not rotate with the head.
        start=add(h,rot((16*sign,-28),ha))
        for j in range(3):
            pt=(start[0]+sign*(4+4*j+4*p.spill),start[1]+5+j*7+p.spill*8)
            with c.part('drop_'+str(j),key=('drop',j),at=pt,degrees=-sign*24):
                shape(c,[(0,-4),(-1,-1),(-3,1),(-2,3),(0,5),(3,3),(2,0),(1,-2),(1,-3),(0,-4)],WATER,WATER_DARK,.8)
                c.line([(-.5,-1),(-.7,1)],WATER_LT,.8)
    return c.finish(ground_lock=not p.swim)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    return view_frame(pose(base,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Kappa','Humanoid','Small','Light','Walk',
    ['amphibious','yokai','shell'], 'A river yokai with a turtle shell, webbed hands and feet, and a water-filled basin in its crown. It grapples and swims. Bowing spills its water.')
ACTOR_METADATA['tags']=['enemy','yokai','amphibious']
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
        tween_rows=tweens)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
