"""Refrigerator and microwave: common cabinet rig, different doors and attacks.

+x is the front. The door hinge and controls are fixed in object space.
A refrigerator door changes its projected shape about its hinge. The microwave
uses a fixed mesh window and a separate luminous pulse. The ordinary forms
use the same cabinet, feet, handles, controls and electrical fittings.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track
from ._appliance_art import projection, surface, seam, draw_power_cord, telescoping_feet

FRAME_SIZE = (320, 224)
CENTER_X, GROUND = 160, 198
SIDE_YAW = 42
# Swing the door clear of the projected cavity in both facings.
OPEN_DOOR = 164
TURN_YAWS = (138, 114, 90, 66, 42)
FRIDGE_SIDE_YAW = 60
FRIDGE_TURN_YAWS = (120, 105, 90, 75, 60)
FRIDGE_DEPTH_RISE = .035
MICROWAVE_SIDE_YAW = 60
MICROWAVE_TURN_YAWS = (120,105,90,75,60)
MICROWAVE_DEPTH_RISE = .06
INK = '#2b3635'
METAL, METAL_L, METAL_D = '#8d9e9b', '#dde1d5', '#536461'
RUBBER, RUBBER_L = '#414846', '#78827b'
GHOST, GHOST_L, GHOST_D = '#8fbda5', '#d7efd5', '#406a5d'
LOOPS = {'idle', 'walk', 'run', 'windup', 'death_idle'}


@dataclass(frozen=True)
class Variant:
    name: str
    title: str
    depth: int
    width: int
    height: int
    colors: tuple[str, str, str]
    fridge: bool
    startup: int
    active: int
    recovery: int
    reach: int

    @property
    def side_yaw(self):
        return FRIDGE_SIDE_YAW if self.fridge else MICROWAVE_SIDE_YAW

    @property
    def turn_yaws(self):
        return FRIDGE_TURN_YAWS if self.fridge else MICROWAVE_TURN_YAWS

    def project(self,yaw):
        return projection(yaw, FRIDGE_DEPTH_RISE if self.fridge else MICROWAVE_DEPTH_RISE)

    @property
    def mounts(self):
        return tuple((x, z) for x in (-self.depth+6, self.depth-6)
                     for z in (-self.width+6, self.width-6))

    @property
    def cord(self):
        return (-self.depth, -self.width+7, -5)

    @property
    def hinge(self):
        return (self.depth+1, -self.width+2, -self.height+4)

    @property
    def body_box(self):
        # Preserve the established gameplay bounds of the refrigerator.
        # Its cabinet is taller in object space to compensate for the
        # removed top/underside projection, not to enlarge the actor.
        if self.fridge:
            return (122,39,198,GROUND+1)
        P = projection(SIDE_YAW)
        radius = math.ceil(self.depth*math.cos(math.radians(SIDE_YAW)) +
                           self.width*math.sin(math.radians(SIDE_YAW)))
        floor = max(P(x,z,0)[1] for x,z in self.mounts)
        top = round(GROUND-14-floor-self.height-9)
        return CENTER_X-radius, top, CENTER_X+radius, GROUND+1

    @property
    def rows(self):
        return [('idle',8,140), ('walk',12,90), ('run',12,70), ('turnaround',5,45),
                ('notice',6,95), ('windup',self.startup,65),
                ('attack_side',self.startup+self.active+self.recovery,65),
                ('hit',6,70), ('death',12,85), ('death_idle',4,200)]

    @property
    def preset(self):
        return self.name + ('_cold_blast' if self.fridge else '_pulse')


FRIDGE = Variant('barrow_refrigerator', 'Haunted Refrigerator', 26, 27, 138,
                 ('#a4c9b5','#e1e9ce','#648b80'), True, 12, 8, 10, 126)
MICROWAVE = Variant('barrow_microwave', 'Haunted Microwave', 20, 38, 53,
                    ('#afaaa0','#e1d6c0','#7b7772'), False, 9, 5, 9, 120)
VARIANTS = (FRIDGE, MICROWAVE)


@dataclass(frozen=True)
class Pose:
    tilt: float = 0.
    bob: float = 0.
    stride: float = 0.
    door: float = 0.
    spirit: float = 1.
    charge: float = 0.
    blast: float = 0.
    cord: float = 0.
    dead: float = 0.


def idle(v):
    return Pose(door=16 if v.fridge else 0)


def keyed(t, keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(v,row,i,n):
    t=phase(i,n,row in LOOPS and not (v.fridge and row=='windup')); s=math.sin(math.tau*t)
    rest=idle(v)
    ready=replace(rest,door=148 if v.fridge else 0,charge=1,tilt=-3,spirit=1.05,cord=.3)
    fire=replace(ready,door=OPEN_DOOR if v.fridge else 0,tilt=2,blast=1)
    spent=replace(rest,door=136 if v.fridge else 0,charge=.15,tilt=1)
    dead=replace(rest,door=38 if v.fridge else 0,spirit=0,dead=1,tilt=75)
    if row=='idle':return replace(rest,tilt=.5*s,spirit=1+.04*s,cord=.1*s)
    if row in ('walk','run'):
        fast=row=='run'
        return replace(rest,tilt=(2 if fast else 1)+1.1*s,bob=-1.5*abs(s),
                       stride=1.3 if fast else 1,cord=.25*s)
    if row=='notice':return keyed(t,[(0,rest),(.5,replace(rest,tilt=-2.5 if v.fridge else -5,charge=0 if v.fridge else .35)),(1,rest)])
    if row=='windup':
        if v.fridge:
            ajar=replace(rest,door=42,charge=.25,tilt=-1)
            open_door=replace(ready,door=132,charge=.65)
            return keyed(t,[(0,rest),(.22,ajar),(.65,open_door),(1,ready)])
        return replace(ready,tilt=-3+.7*s,charge=.8+.15*s)
    if row=='attack_side':
        a,b=v.startup,v.startup+v.active
        p=keyed(i/n,[(0,rest),((a-1)/n,ready),(a/n,fire),((b-1)/n,fire),
                      (b/n,spent),((n-2)/n,rest),(1,rest)])
        return replace(p,blast=float(a<=i<b))
    if row=='hit':return keyed(t,[(0,rest),(.3,replace(rest,tilt=-10,spirit=.65,charge=.1,cord=-.5)),(1,rest)])
    if row=='death':return keyed(t,[(0,rest),(.2,ready),(.85,dead),(1,dead)])
    if row=='death_idle':return dead
    raise ValueError(row)


def depth(p,yaw):
    x,z,_=p;a=math.radians(yaw)
    return x*math.sin(a)+z*math.cos(a)


def cabinet_art(c,v,yaw):
    P=v.project(yaw);d,w,h=v.depth,v.width,v.height;mid,light,dark=v.colors
    r=5 if v.fridge else 3
    plan=[(-d,-w+r),(-d+r,-w),(d-r,-w),(d,-w+r),(d,w-r),(d-r,w),(-d+r,w),(-d,w-r)]
    low=[(x,z,0) for x,z in plan];top=[(x,z,-h) for x,z in plan]
    if v.fridge:
        # Rounded pressed-steel shoulders in the silhouette, with a shallow
        # cap rather than a broad roof. The front gasket is drawn separately.
        shoulder=[(x,z,-h+6) for x,z in plan]
        top=[(x*.94,z*.94,-h) for x,z in plan]
    for i in sorted(range(8),key=lambda i:depth(low[i],yaw)+depth(low[(i+1)%8],yaw)):
        j=(i+1)%8;x=(plan[i][0]+plan[j][0])/2;z=(plan[i][1]+plan[j][1])/2
        if depth((x,z,0),yaw)<=0:continue
        front=i==3
        fill=mid if front else dark if abs(z)>w-r else mid
        if v.fridge:
            surface(c,P,[low[i],low[j],shoulder[j],top[j],top[i],shoulder[i]],fill,INK,1.35)
            surface(c,P,[shoulder[i],shoulder[j],top[j],top[i]],mid if front else '#87ac99',None)
            seam(c,P,[top[i],top[j]],light,.85)
        else:
            surface(c,P,[low[i],low[j],top[j],top[i]],fill,INK,1.4)
        surface(c,P,[low[i],low[j],(plan[j][0],plan[j][1],-4),(plan[i][0],plan[i][1],-4)],dark,INK,.7)
        if i in (1,5):
            z=plan[i][1]
            seam(c,P,[(-d+7,z,-h+7),(d-7,z,-h+7),(d-7,z,-10)],light,1.2)
            if not v.fridge:
                for j in range(5):seam(c,P,[(-d+4+j*3,z,-h+15),(-d+4+j*3,z,-h+29)],INK,1.15)
            else:
                # Recessed compressor/service panel near the bottom, with
                # a beveled enamel shoulder on the broad side of the cabinet.
                seam(c,P,[(-d+7,z,-12),(d-7,z,-12)],mid,.9)
                for j in range(3):
                    seam(c,P,[(-d+7,z,-9+j*2.1),(-d+15,z,-9+j*2.1)],INK,.65)
                seam(c,P,[(-d+5,z,-h+5),(-d+5,z,-h+45)],mid,.95)
    surface(c,P,top,light,INK,1.25 if v.fridge else 1.5)
    if v.fridge:
        # A compressor toe kick below the door and a broad painted side.
        # The grille remains part of the cabinet, not the swinging slab.
        F=lambda z,y:P(d+.35,z,y)
        rect(c,F,-w+6,-8,w-6,-1.8,'#425c55',INK,.8)
        for z in range(-w+9,w-7,4):
            c.line([F(z,-6.3),F(z,-3.2)],'#a5b6a4',.8)
    else:
        seam(c,P,[(-d+6,-w+3,-h),(d-6,-w+3,-h),(d-2,-w+7,-h)],'#f3edda',1.1)
        F=lambda z,y:P(d+.4,z,y)
        rect(c,F,-w+2,-3.6,w-2,-.6,'#666e65',INK,.7)
    if depth(v.cord,yaw)>-12:c.disk(P(*v.cord),2.4,RUBBER,INK,.8)


def rect(c,F,z0,y0,z1,y1,fill,edge=INK,w=.9):
    c.poly([F(z0,y0),F(z1,y0),F(z1,y1),F(z0,y1)],fill,edge,w)


def ellipse_plane(c,F,z,y,rz,ry,fill,edge=INK,w=.8):
    c.poly([F(z+rz*math.cos(i*math.tau/40),y+ry*math.sin(i*math.tau/40)) for i in range(40)],fill,edge,w)


def cavity_art(c,v,yaw,charge):
    P=v.project(yaw);d,w,h=v.depth,v.width,v.height
    F=lambda z,y:P(d+.2,z,y)
    if v.fridge:
        rect(c,F,-w+3,-h+6,w-3,-8,'#38564f',INK,1.3)
        rect(c,F,-w+7,-h+10,w-7,-12,'#8facaa',INK,.8)
        # Recessed liner, shelf supports, and a pale reflected strip from the
        # interior light. Draw the cold lining separately from the enamel.
        rect(c,F,-w+7,-h+10,-w+11,-12,'#527972',None)
        rect(c,F,w-10,-h+10,w-7,-12,'#edf0d9',None)
        for y in (-89,-62,-34):
            c.line([F(-w+11,y),F(-w+8,y+2)],METAL_D,1.15)
            c.line([F(w-11,y),F(w-8,y+2)],METAL_D,1.15)
        rect(c,F,-w+9,-h+13,w-9,-h+34,'#688b88',METAL_D,1.)
        rect(c,F,-w+8,-h+32,w-8,-h+37,'#cfdfd0',METAL_D,.8)
        c.line([F(-4,-h+33.5),F(4,-h+33.5)],'#42665d',1.2)
        seam(c,P,[(d+.5,-w+7,-h+37),(d+.5,w-7,-h+37)],METAL_L,1.5)
        for y in (-62,-34):
            c.line([F(-w+7,y),F(w-7,y)],METAL_D,2.5)
            c.line([F(-w+7,y-1),F(w-7,y-1)],METAL_L,.85)
            for z in (-w+12,0,w-12):
                c.line([F(z,y+1),F(z,y+2.4)],METAL_D,.65)
        rect(c,F,-w+8,-22,w-8,-10,'#a5bdb3',METAL_D,.75)
        rect(c,F,-7,-19,7,-16,METAL_L,None)
        if charge>.1:
            rect(c,F,-w+10,-h+12,-w+15,-h+18,'#ccf8e8',None)
    else:
        # Window cavity and the plate. The control panel remains outside.
        rect(c,F,-w+4,-h+5,w-19,-5,'#394e50',INK,1.1)
        rect(c,F,-w+8,-h+9,w-23,-9,'#597875',METAL_D,.8)
        c.poly([P(d+.5,-w+10,-12),P(d+.5,w-25,-12),P(d-7,w-27,-15),P(d-7,-w+12,-15)],METAL_L,METAL_D,.8)
        rect(c,F,-w+10,-h+11,-w+16,-h+15,'#d6e0c8' if charge>.1 else '#869892',None)


def door_transform(v,yaw,angle):
    """Projection of points on the moving door, relative to its hinge."""
    P=v.project(yaw);hx,hz,hy=v.hinge;root=P(hx,hz,hy)
    a=math.radians(angle)
    def F(z,y,normal=0.):
        return sub(P(hx+z*math.sin(a)+normal*math.cos(a),
                     hz+z*math.cos(a)-normal*math.sin(a),hy+y),root)
    return root,F


def fridge_door(c,v,yaw,angle):
    _,F=door_transform(v,yaw,angle);w=2*v.width-4;h=v.height-13
    mid,light,dark=v.colors
    # Draw the two faces of the same slab. Its hinge is always at z=0.
    a=math.radians(angle);view=math.sin(math.radians(yaw)-a)
    profile=[(0,7),(1.5,3),(5,0),(w-6,0),(w-2,2),(w,6),(w,h-6),(w-2,h-2),(w-6,h),(5,h),(1.5,h-2),(0,h-6)]
    for normal,fill in ((0,'#b9cfc2'),(3,mid)) if view>=0 else ((3,mid),(0,'#b9cfc2')):
        c.poly([F(z,y,normal) for z,y in profile],fill,INK,1.25)
    c.poly([F(w,6,0),F(w,6,3),F(w,h-6,3),F(w,h-6,0)],dark,INK,.9)
    if view>=0:
        # A chrome latch handle fixed on the free side, not on the screen side.
        # Enamel highlights and inset perimeter: softened corners on the
        # slab, not a separately floating highlight.
        # Broad soft enamel highlight: follows the slab, not the camera.
        c.poly([F(z,y,3.12) for z,y in [(5,8),(8,5),(w-9,5),(w-5,9),(w-5,14),(10,12),(7,h-11),(5,h-15)]], '#bdd9be',None)
        c.line([F(5,4,3.15),F(w-6,4,3.15)],light,1.6)
        c.line([F(5,7,3.15),F(3,12,3.15),F(3,h-13,3.15),F(6,h-6,3.15)],light,1.0)
        c.line([F(6,h-5,3.15),F(w-6,h-5,3.15),F(w-3,h-10,3.15)],dark,1.0)
        # Small metal nameplate and horizontal embossing on the door.
        # Chrome badge and decorative pressed-in trim, typical of a
        # single-door vintage refrigerator (not a fake second door).
        rect(c,lambda z,y:F(z,y,3.2),w*.29,13,w*.63,19,METAL_D,INK,.65)
        c.line([F(w*.33,15,3.25),F(w*.59,15,3.25)],METAL_L,.85)
        c.line([F(w*.35,17,3.25),F(w*.55,17,3.25)],light,.55)
        c.line([F(7,25,3.15),F(w-7,25,3.15)],'#88ac97',.85)
        c.line([F(7,24,3.15),F(w-7,24,3.15)],light,.9)
        c.line([F(w-4,9,3.1),F(w-4,h-10,3.1)],dark,.9)
        handle=[(w-11,32,3.4),(w-8,35,6),(w-8,51,6),(w-11,55,3.4)]
        c.line([F(*q) for q in handle],INK,6.2)
        c.line([F(*q) for q in handle],METAL_D,4.8)
        c.line([F(z-.6,y,n+.5) for z,y,n in handle],METAL_L,2.8)
        c.line([F(w-9.5,36,6.5),F(w-9.5,50,6.5)],'#f4efdc',.9)
        c.line([F(4,h-8,3.1),F(w-5,h-8,3.1)],light,1.)
    else:
        # Molded door liner and shallow racks on the inside face.
        rect(c,lambda z,y:F(z,y,-.2),5,6,w-5,h-6,'#e1e6d0',METAL_D,.9)
        for y in (h*.48,h*.78):
            rect(c,lambda z,y:F(z,y,-1),8,y,w-8,y+12,'#acc9be',METAL_D,.8)
            c.line([F(9,y+2,-1),F(w-9,y+2,-1)],METAL_L,1.)
            c.line([F(10,y+10,-1),F(w-10,y+10,-1)],'#729891',.8)
        c.line([F(6,9,-.3),F(6,h-9,-.3)],'#9bb3a6',.85)
    # The hinge pin is fixed at the physical pivot; two hinge knuckles are
    # visible at either end of the door even while its face turns away.
    for y in (9,h-10):
        c.line([F(0,y-3,0),F(0,y+3,0)],METAL_D,3.6)
        c.line([F(0,y-2,0),F(0,y+2,0)],METAL_L,1.6)


def microwave_front(c,v,yaw,charge):
    P=v.project(yaw);d,w,h=v.depth,v.width,v.height
    F=lambda z,y:P(d+1,z,y)
    # Outer door frame, tinted glass and fine mesh. No mesh across the control panel.
    rect(c,F,-w+2,-h+2,w-16,-2,'#3e4848',INK,1.3)
    rect(c,F,-w+6,-h+6,w-20,-6,'#405859' if not charge else '#536d7b',METAL_D,.85)
    # Darker smoked glass makes the ghost and the lit charge state readable.
    rect(c,F,-w+8,-h+8,w-22,-8,'#56716e' if not charge else '#747399',None)
    for y in range(-h+9,-8,4):
        c.line([F(-w+8,y),F(w-22,y)],(28,43,46,53),.5)
    for z in range(-w+9,w-22,4):
        c.line([F(z,-h+8),F(z,-8)],(28,43,46,47),.5)
    c.line([F(-w+8,-h+9),F(-w+8,-h+23),F(-w+2+15,-h+8)],(220,234,220,150),1.25)
    c.line([F(w-18,-h+11),F(w-18,-11)],METAL_D,4.8)
    c.line([F(w-18,-h+12),F(w-18,-12)],METAL_L,2.5)
    rect(c,F,w-14,-h+2,w-2,-2,'#d1c4ab',INK,1.)
    rect(c,F,w-12,-h+6,w-4,-h+15,'#273d38',INK,.7)
    # Two miniature seven-segment digits, with only charged units glowing.
    for k in range(2):
        z=w-11+k*3.8; y=-h+8.2
        col='#dcf9cf' if charge else '#627b68'
        for a,b in (((0,0),(2,0)),((2,0),(2,2)),((2,2),(2,4)),((0,4),(2,4)),((0,2),(0,4)),((0,0),(0,2))):
            c.line([F(z+a[0],y+a[1]),F(z+b[0],y+b[1])],col,.6)
    for i in range(3):
        for j in range(2):
            z=w-12+j*4.2; y=-h+19+i*6
            rect(c,F,z,y,z+3,y+3,'#7b8176',INK,.55)
            c.line([F(z+.4,y+.5),F(z+2.6,y+.5)],METAL_L,.5)
    ellipse_plane(c,F,w-8,-10,4.5,4.8,METAL_D,INK,.7)
    ellipse_plane(c,F,w-8,-10,3.5,3.8,METAL_L,INK,.7)
    c.line([F(w-8,-13),F(w-8,-10)],METAL_D,.9)


def spirit_art(c,v,yaw,charge,spirit):
    P=v.project(yaw);d,w,h=v.depth,v.width,v.height
    z0=0 if v.fridge else -8;y0=-h*.55
    # The face follows the cabinet. Its body fits the opening or window.
    rx,ry=(13,17) if v.fridge else (16,13)
    F=lambda x,y:P(d+2.6,z0+x*rx,y0+y*ry*spirit)
    c.poly([F(-1,.35),F(-1,-.2),F(-.65,-.8),F(0,-1),F(.7,-.75),F(1,-.15),
            F(.9,.5),F(.5,.75),F(.1,.5),F(-.15,1),F(-.55,.65)],GHOST,GHOST_D,1.15)
    c.line([F(-.75,-.3),F(-.6,-.65),F(-.2,-.83)],GHOST_L,1.2)
    for x in (-.38,.38):
        ellipse_plane(c,F,x,-.18,.19,.24,GHOST_D,None)
        ellipse_plane(c,F,x-.04,-.22,.065,.09,GHOST_L,None)
    c.line([F(-.68,-.46),F(-.12,-.30 if charge else -.46)],GHOST_D,1.2)
    c.line([F(.12,-.30 if charge else -.46),F(.68,-.46)],GHOST_D,1.2)
    c.line([F(-.2,.37),F(0,.21 if charge else .42),F(.2,.37)],GHOST_D,1.05)


def microwave_glass(c,v,yaw):
    P=v.project(yaw);F=lambda z,y:P(v.depth+3,z,y)
    rect(c,F,-v.width+7,-v.height+7,v.width-21,-7,(105,154,159,27),None)
    for y in range(-v.height+10,-9,4):
        c.line([F(-v.width+8,y),F(v.width-22,y)],(35,55,52,37),.5)
    c.line([F(-v.width+9,-v.height+10),F(-v.width+15,-v.height+8)],(225,239,220,170),1.3)


def frost_art(c,v,yaw,level):
    """Hoarfrost on the fixed opening, beneath the moving door.

    Attached to the cabinet, not a screen-space aura. The icy buildup
    telegraphs the cold attack even before the damaging plume appears.
    """
    P=v.project(yaw);w,h=v.width,v.height
    F=lambda z,y:P(v.depth+2.2,z,y)
    a=round(195*level); pale=(231,250,255,a); blue=(121,194,229,a)
    # Frost rim has broken, angular patches rather than a uniform glow.
    for sign in (-1,1):
        z=sign*(w-5)
        for k in range(8):
            y=-h+10+k*13.3
            reach=2.3+2.5*(.5+.5*math.sin(k*2.4+sign))
            c.poly([F(z,y-3),F(z-sign*reach,y-1),F(z-sign*2,y+1),F(z,y+6)],pale,None)
            c.line([F(z,y),F(z-sign*reach,y-1)],blue,.7)
    # Top freezer lip and a few hanging icicles on the lower edge of it.
    y=-h+37
    c.line([F(-w+8,y),F(w-8,y)],pale,1.9)
    for k,z in enumerate((-16,-9,1,10,16)):
        r=3.5+2*(k%3)
        c.poly([F(z-1.6,y),F(z+1.8,y),F(z+.4,y+r)],pale,blue,.65)
        c.line([F(z-.65,y+.6),F(z+.35,y+r-1)],(253,255,255,a),.65)


def snowflake(c,x,y,r,alpha,angle):
    """Six-armed ice crystal, with forks that survive downsampling."""
    pale=(238,251,255,alpha); shadow=(102,178,228,round(alpha*.72))
    def pt(a,d):return (x+math.cos(a)*d,y+math.sin(a)*d)
    for k in range(6):
        a=angle+k*math.tau/6
        c.line([(x,y),pt(a,r)],shadow,1.85)
        c.line([(x,y),pt(a,r)],pale,.9)
        b=pt(a,r*.64)
        for turn in (-1,1):
            tip=(b[0]+math.cos(a+turn*1.05)*r*.31,b[1]+math.sin(a+turn*1.05)*r*.31)
            c.line([b,tip],pale,.8)


def blast_art(c,v,side,index):
    """Cold aerosol or microwave pressure pulse, localized flipbook art.

    Advected overlapping cloud lobes give the refrigerator volume and
    irregular turbulent edges. The palette, hoarfrost and ice crystals
    distinguish it from the hair dryer's hot jet and the microwave rings.
    """
    s=c.s;length=v.reach;hh=36 if v.fridge else 29
    xx=np.arange(-4*s,(length+1)*s)/s;yy=np.arange(-hh*s,hh*s)/s
    x,y=np.meshgrid(xx,yy);u=np.clip(x/length,0,1)
    smooth=lambda a:np.clip(a,0,1)**2*(3-2*np.clip(a,0,1))
    if v.fridge:
        # Nonperiodic cloud structure, with an advecting deterministic set
        # of puff centers rather than a regular interference/checker pattern.
        width=12+20*u
        density=np.zeros_like(x); highlights=np.zeros_like(x)
        # The rear stream continues emitting while larger puffs roll forward.
        for k in range(19):
            z=(k*19.13+index*9.0)% (length+16)-5
            r=7.5+.085*max(0,z)
            shift=math.sin(k*2.39996)*(.28*r+4.5)+math.sin(k*1.61+index*.43)*3
            dx=(x-z)/(r*1.38); dy=(y-shift)/(r*.83)
            blob=np.exp(-1.36*(dx*dx+dy*dy))
            density=1-(1-density)*(1-blob*(.55+.20*math.sin(k*1.7)**2))
            highlights=np.maximum(highlights,np.exp(-2.1*((dx+.12)**2+(dy+.27)**2))*.83)
        # Slight irregularity along the periphery, but a connected pale core.
        q=np.abs(y)/(width+.01)
        edge=smooth((1.12-q)/.45)
        core=np.exp(-2.5*q*q)*(.88-.26*u)
        density=np.maximum(density*.95,core*.78)
        alpha=242*edge*smooth((length-x)/17)*smooth((x+4)/7)*density
        tone=np.clip(.36+.32*core+.31*highlights,0,1)
        a=np.array([73,150,215]);b=np.array([242,252,255])
    else:
        width=7+19*u;q=np.abs(y)/(width+.01)
        # Traveling concentric wavefronts, sharpened core and violet halo.
        distance=x+.035*y*y
        rings=np.exp(-((np.mod(distance-index*9+12,29)-14.5)/2.65)**2)
        halo=np.exp(-((np.mod(distance-index*9+12,29)-14.5)/6.1)**2)
        edge=smooth((1.04-q)/.26)
        alpha=247*edge*smooth((length-x)/12)*smooth((x+4)/5)*(.07+.29*halo+.64*rings)
        tone=np.clip(.12+.78*rings+.09*np.exp(-q*q*4),0,1)
        a=np.array([107,100,194]);b=np.array([239,237,255])
    rgb=a*(1-tone[...,None])+b*tone[...,None]
    img=Image.fromarray(np.uint8(np.dstack((rgb,alpha)).clip(0,255)),'RGBA')
    if side<0:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    cx,cy=c.center;c.local.image.alpha_composite(img,(round((cx+(-4 if side>0 else -length-1))*s),round((cy-hh)*s)))
    if v.fridge:
        # Advect a small number of legible six-arm flakes and faceted ice
        # splinters through the cloud. Fade them near either end of the jet.
        for k in range(9):
            xp=9+(k*21.7+index*9.0)%(length-15)
            yp=math.sin(k*2.39996+index*.24)*(5+xp*.14)
            opacity=round(245*min(1,xp/13,(length-xp)/13))
            x=side*xp
            if k%3==0:
                snowflake(c,x,yp,4.7+(k%2)*1.2,opacity,side*(k*.61+index*.14))
            else:
                r=2.0+(k%3)*.55
                c.poly([(x-side*r*1.5,yp+r*.5),(x-side*r*.4,yp-r*1.3),(x+side*r*1.45,yp-r*.45),(x+side*r*.6,yp+r*1.1)],
                       (180,226,250,opacity),(101,174,225,round(opacity*.8)),.7)
                c.poly([(x-side*r*.4,yp-r*1.3),(x+side*r*1.45,yp-r*.45),(x,yp+.1)],(244,253,255,opacity),None)


def view_frame(v,p,t,yaw,*,mirrored=False,prop_form=False):
    m=SimpleNamespace(TARGET_NAME=v.name,FRAME_SIZE=FRAME_SIZE,GROUND=GROUND)
    c=PartScene(m,subpixel=True);P=v.project(yaw);side=1 if yaw<90 else -1
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    # Tip around the lower cabinet rather than its center.
    origin=(cx,GROUND-(5 if prop_form else 14)-max(P(x,z,0)[1] for x,z in v.mounts)+p.bob-9*p.dead)
    angle=p.tilt*side;body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,cx,socket=v.cord,ground=GROUND)
    telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=v.mounts,ground=GROUND,
                     ink=INK,rubber=RUBBER,rubber_l=RUBBER_L,metal_d=METAL_D,metal_l=METAL_L,
                     project=v.project,level_floor=True,prop_support=not v.fridge)
    with c.part('cabinet',key=('cabinet',yaw),at=origin,degrees=angle):
        if not c.cached:cabinet_art(c,v,yaw)
    charge=round(p.charge*4)/4
    door=round(p.door/4)*4
    with c.part('cavity',key=('cavity',yaw,charge>0),at=origin,degrees=angle):
        if not c.cached:cavity_art(c,v,yaw,charge)
    if not v.fridge:
        with c.part('door',key=('front',yaw,charge>0),at=origin,degrees=angle):
            if not c.cached:microwave_front(c,v,yaw,charge)
    if not prop_form and p.spirit>.02 and (not v.fridge or door>=64):
        spirit=round(p.spirit*8)/8
        with c.part('spirit',key=('spirit',yaw,charge>.5,spirit),at=origin,degrees=angle):
            if not c.cached:spirit_art(c,v,yaw,charge>.5,spirit)
    if v.fridge:
        if not prop_form and door>=56 and charge>=.25 and not p.dead:
            with c.part('frost',key=('frost',yaw,charge),at=origin,degrees=angle):
                if not c.cached:frost_art(c,v,yaw,charge)
        root,_=door_transform(v,yaw,door)
        with c.part('door',key=('door',yaw,door),at=body(root),degrees=angle):
            if not c.cached:fridge_door(c,v,yaw,door)
        # A small spirit peers out from the latch gap on the same physical side.
        if not prop_form and p.spirit>.02 and door<64:
            # Emerge through the gap at the free edge of the door.
            _,F=door_transform(v,yaw,door)
            free=add(root,F(2*v.width-4,v.height*.39-4))
            latch=P(v.depth+2,v.width-2,-v.height*.61)
            pt=body(tuple((a+b)/2 for a,b in zip(free,latch)))
            with c.part('peek',key=('peek',side,charge>.5),at=pt,degrees=angle):
                if not c.cached:
                    # A curled tail leads back into the latch gap. The
                    # head protrudes beyond the door rather than looking
                    # like a ghost-shaped magnet stuck on the enamel.
                    c.poly([(3,12),(0,8),(-5,8),(-9,4),(-11,-2),(-9,-8),
                            (-5,-11),(1,-12),(7,-9),(9,-4),(8,1),(5,5),
                            (5,8),(8,11)],GHOST,GHOST_D,1.)
                    c.line([(-9,-3),(-7,-8),(-2,-10),(2,-10)],GHOST_L,1.2)
                    for x in (-5,2.5):
                        c.oval((x,-3),2.0,2.8,GHOST_D,None)
                        c.disk((x-.5,-4),.65,GHOST_L,None)
                    c.line([(-7,-7),(-3,-5 if charge>.5 else -7)],GHOST_D,1.1)
                    c.line([(0,-5 if charge>.5 else -7),(4,-7)],GHOST_D,1.1)
                    c.oval((-1.1,3),1.7,1.15,GHOST_D,None)
    else:
        with c.part('glass',key=('glass',yaw),at=origin,degrees=angle):
            if not c.cached:microwave_glass(c,v,yaw)
    if p.blast and not prop_form:
        # The refrigerator emits cold air from the lower shelf.
        shelf=.37 if v.fridge else .55
        root=body(P(v.depth+4,0 if v.fridge else -8,-v.height*shelf))
        index=round(t*40)%v.active
        with c.part('blast',key=('blast',side,index),at=root):
            if not c.cached:blast_art(c,v,side,index)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(v,yaw=None,*,opened=False):
    yaw=v.side_yaw if yaw is None else yaw
    return view_frame(v,Pose(spirit=0,door=OPEN_DOOR if opened and v.fridge else 0),0,yaw,prop_form=True)


def prop_source(v,*,opened=False):
    return SimpleNamespace(SIDE_YAW=v.side_yaw,FRAME_SIZE=FRAME_SIZE,
                           prop_frame=lambda yaw:prop_frame(v,yaw,opened=opened))


def render_frame(v,row,i,n):
    suffix='~mirrored';left=row.endswith(suffix);row=row.removesuffix(suffix)
    if row=='turnaround':return view_frame(v,idle(v),0,v.turn_yaws[n-1-i if left else i],mirrored=left)
    return view_frame(v,pose(v,row,i,n),phase(i,n,row in LOOPS),180-v.side_yaw if left else v.side_yaw,mirrored=left)


def target(v):
    metadata={'actor':{'character_id':v.name,'display_name':v.title},
              'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Heavy' if v.fridge else 'Medium','locomotion_hint':'Walk'},
              'actions':{'default_preset':v.preset},
              'animation_bindings':{k:{'animation':a,'events':[]} for k,a in {
                  'default':'idle','locomotion.walk':'walk','locomotion.run':'run','locomotion.turnaround':'turnaround',
                  'action.melee.primary':'attack_side','combat.hurt':'hit','combat.death':'death'}.items()},
              'tags':['enemy','undead','barrow','construct']}
    base=v.rows;mirror={f'{r}~mirrored':r for r,_,_ in base}
    rows=base+[(f'{r}~mirrored',n,ms) for r,n,ms in base]
    parents={k:'cabinet' for k in ('cavity','door','spirit','peek','glass','cord','frost','blast')}
    for x,z in v.mounts:
        name=f'foot_{x}_{z}';parents[name+'_stem']='cabinet';parents[name]=name+'_stem'
    def render(out_dir:str|Path,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        frame=lambda row,i,n:render_frame(v,row,i,n)
        outputs=build_sheet(target=v.name,rows=rows,render_fn=frame,out_dir=out_dir,
            frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata,sits_on_ground=True,
            body_metrics_fn=lambda w,h:body_metrics_for_box(v.body_box,w,h),
            animation_key_map={r:r for r,_,_ in base},mirror_of=mirror,parts=True,
            frame_transform_out=transform,track_parents=parents)
        parts=publish_rig_flipbook(v.name,rows,frame,outputs,transform,out_dir,track_parents=parents)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':metadata}


TARGETS={v.name:target(v) for v in VARIANTS}
