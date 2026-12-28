"""Local clothing, faces and equipment for the historical humanoid rig.

All wearable art is painted in its own joint frame. Equipment is anchored to
solved hand positions, with local rasters that can be reused independently of
animation. The costume choices intentionally preserve the original designs.
"""
from __future__ import annotations

import math
from functools import lru_cache
from PIL import ImageColor, ImageOps

from ... import handgen as HG
from ...authoring import rigdoc

from ...authoring.rig import (smoothstep as smooth, lerp_tuple as mix, add, sub, mul,
                              direction_degrees, rotate_point as rot)
from ...chargen.geometry import add3, scale3
from ._imp_parts import bone
from ._history_humanoid_rig import (Material, GROUND, projection, projected_vector,
    body_geometry, leg_geometry, arms_geometry)
from . import _viking_common as V
from ._history_warrior_designs import (BRONZE, RED, BLUE, LEATHER, DARK_BOOT,
    SEA_BLUE, SEA_FEATHER)
from ._flight_bird_family import feather

#: The ink of the cartoon people.
INK='#2a1428'
IRON=Material('#858b92','#c9d2d4','#535968')
STEEL=Material('#c1c8cb','#f0efdc','#778596')
WOOD=Material('#825a3b','#bb8a56','#533b2d')
FUR=Material('#a47c52','#d2b189','#654933')
GINGER=Material('#b66332','#df9354','#783d29')
INDIGO=Material('#474f8b','#7d88c2','#303760')
GOLD='#e9b861'
PAINT='#25232e'


def shaded(m,far):
    """A far limb has the colours of the near one (Jon, 2026-12-27)."""
    return m


def mix_colour(tone,to,t):
    return '#%02x%02x%02x'%tuple(round(x+(y-x)*t) for x,y in zip(ImageColor.getrgb(tone),to))


def rosy(m):
    """The colour of a cheek on this skin."""
    return mix_colour(m.base,(226,84,84),.42)


def contour(c,pts,m,edge=INK,w=2.0):
    c.spline_polygon(pts,m.base,edge,w,steps=7)


def line(c,pts,col,w=1.2):
    c.spline_line(pts,col,w,steps=6)


def view_width(yaw,depth,width):
    a=math.radians(yaw)
    return math.hypot(depth*math.cos(a),width*math.sin(a))


def orientation(yaw):
    co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
    return (1 if co>=0 else -1),abs(co),abs(si)


def crack(c,pts):
    c.line(pts,'#614437',1.25)
    c.line([(x+.7,y+.6) for x,y in pts],'#d4a680',.7)


def segment(c,name,a,b,r0,r1,m,style='plain',far=False):
    """Distal/proximal overlap with material-specific local details.

    Use a fixed 30-unit reference length. Only local-axis scale and rotation
    change with the projected bone, keeping fabric and armor detail stable.
    """
    m=shaded(m,far)
    # The outer side of a bent elbow or knee has a contour too.
    joint=dict(cap=True) if r0>r1 else {}
    if style=='plain':
        bone(c,name,a,b,r0,r1,m.base,m.light,INK,bulk=1.12,**joint)
        return
    def decorate(c,L):
        if style=='short':
            # A short sleeve ends at the elbow with a hem.
            c.poly([(-r1*1.16,24),(r1*1.16,24),(r1*1.20,32),(-r1*1.20,32)],m.base,INK,2.)
            c.line([(-r1*.9,26.5),(r1*.9,26.5)],m.shade,1.2)
        elif style in ('wrap','clay_wrap'):
            for i in range(4):
                y=4+i*7.; r=r0+(r1-r0)*y/L
                c.line([(-r*.84,y-1),(r*.85,y+1.5)],m.shade,1.25)
                c.line([(-r*.80,y-2.1),(r*.80,y+.3)],m.light,.85)
        elif style=='greave':
            contour(c,[(-r0*.95,0),(0,-2),(r0*.96,0),(r1*.9,25),(0,30),(-r1*.9,25)],m,INK,1.1)
            c.spline_polygon([(-r0*.55,2),(0,0),(-r1*.18,27),(-r1*.55,24)],m.light,None,0,steps=6)
            line(c,[(0,1),(r1*.22,15),(0,28)],m.shade,1.1)
            c.line([(-r1*.9,25),(0,27),(r1*.9,25)],m.shade,1.)
        elif style=='stripe':
            for i in range(4):
                y=3+i*7.; y1=y+3.5
                r=r0+(r1-r0)*y/L;rr=r0+(r1-r0)*y1/L
                c.poly([(-r*.94,y),(r*.94,y),(rr*.95,y1),(-rr*.95,y1)],'#34313e',None)
        elif style=='check':
            for i in range(4):
                y=3+i*8;r=r0+(r1-r0)*y/L
                c.line([(-r*.82,y),(r*.82,y+1)],m.shade,1.35)
            for frac in (-.38,.35):
                c.line([(r0*frac,0),(r1*frac,30)],m.shade,1.3)
        elif style=='clay':
            crack(c,[(-r0*.30,6),(r0*.12,12),(-r1*.19,17),(r1*.35,21)])
        elif style=='baggy':
            line(c,[(-r0*.60,5),(-r1*.25,19),(-r1*.70,28)],m.shade,1.3)
            line(c,[(r0*.60,10),(r1*.21,23)],m.shade,1.1)
        elif style=='cuff':
            r=r1
            c.poly([(-r*1.08,23),(r*1.08,23),(r*1.03,31),(-r*1.03,31)],m.shade,INK,1.0)
            c.line([(-r*.93,24),(r*.93,24)],m.light,1.25)
        elif style=='mail':
            for k in range(4):
                y=4+k*7; r=r0+(r1-r0)*y/L
                for j in (-.55,0,.55):
                    c.spline_line([(r*j-2,y),(r*j,y+3),(r*j+2,y)],m.shade,1.,steps=4)
        else:raise ValueError(style)
    bone(c,name,a,b,r0,r1,m.base,m.light,INK,bulk=1.12,
         reference_length=30.,detail=decorate,detail_key=(m,style),**joint)


def foot(c,d,name,at,yaw,far,lift):
    sign,co,si=orientation(yaw);m=shaded(d.boot,far);q=d.proportions
    toe=view_width(yaw,q.foot_length*.72,7.5);heel=view_width(yaw,6.,7.)
    advance=4.3*co
    def Q(pts):return [(sign*x,y) for x,y in pts]
    with c.part(name,at=at,degrees=-sign*min(14,lift*.9),key=('foot',yaw,far)):
        if c.cached:return
        contour(c,Q([(-heel,-6),(-heel-1,1),(-heel,6),(toe+advance-1,6),
                      (toe+advance,2),(toe+advance-3,-1),(3,-3),(3,-6)]),m)
        c.spline_polygon(Q([(-heel,3),(-heel+3,1),(2,3),(toe+advance-1,3),
                           (toe+advance-1,5),(-heel,5)]),m.shade,None,0,steps=5)
        line(c,Q([(-heel+1,5.6),(toe+advance-2,5.6)]),INK,1.1)
        if d.name=='terracotta_warrior':
            line(c,Q([(1,-4),(4,-1),(toe+advance-3,0)]),m.light,1.)
        elif d.name in ('hoplite','sea_raider'):
            # Leather sandal straps across the exposed toes.
            c.poly(Q([(1,-2),(toe+advance-2,0),(toe+advance-1,3),(1,3)]),d.skin.base,None)
            for x in (4,8,12):
                if x<toe+advance-1: c.line(Q([(x,-1),(x+1,4)]),m.shade,1.7)
        else:
            line(c,Q([(-heel+2,-4),(1,-3),(3,1),(toe+advance-3,1)]),m.light,1.0)


def draw_leg(c,d,p,yaw,side,far):
    q=d.proportions;P=projection(yaw);points,lift=leg_geometry(d,p,side)
    a,b,w=[P(*v) for v in points]
    name=f'leg_{side:+d}';m=d.trousers
    style={'terracotta_warrior':'clay','vandal':'check','hoplite':'plain',
           'desert_bandit':'baggy','viking_raider':'plain','sea_raider':'plain'}.get(d.name,'plain')
    lower={'terracotta_warrior':('clay_wrap',m),'vandal':('wrap',d.boot),
           'hoplite':('greave',BRONZE),'desert_bandit':('baggy',m),'viking_raider':('wrap',Material('#b9a890','#e0d2b6','#786c60')),
           'sea_raider':('plain',d.skin)}.get(d.name,('plain',m))
    if d.name=='hoplite':m=d.skin
    segment(c,name+'_lower',b,w,q.leg_width*.75,q.leg_width*.52,lower[1],lower[0],far)
    foot(c,d,name+'_foot',w,yaw,far,lift)
    segment(c,name+'_upper',a,b,q.leg_width,q.leg_width*.75,m,style,far)


def torso_profile(c,d,yaw,costume=None):
    q=d.proportions;m=d.cloth;sign,co,si=orientation(yaw)
    w=view_width(yaw,q.torso_depth,q.shoulder_width+1.)
    waist=view_width(yaw,q.torso_depth*.79,q.hip_width+2.)
    neck=view_width(yaw,5.5,7.5);h=q.shoulder_height
    pts=[(-waist,5),(-waist-1,-h*.30),(-w,-h*.76),(-w,-h+1),(-neck,-h-6),
         (-neck,-h-10),(neck,-h-10),(neck,-h-6),(w,-h+1),(w,-h*.76),(waist+1,-h*.30),(waist,5)]
    if costume is not None:
        pts=costume.torso_outline(d,yaw,w,waist,neck,h,pts)
    contour(c,pts,m)
    c.spline_polygon([(-w+2,-h+3),(-w+2,-h*.76),(-waist+1,-h*.3),(-waist+1,3),(-waist*.4,3),
                       (-waist*.20,-h*.37),(-w*.25,-h*.82)],m.shade,None,0,steps=6)
    c.spline_polygon([(-w*.05,-h+3),(w*.48,-h+3),(w*.72,-h*.8),(w*.51,-h*.52),(w*.15,-h*.46)],m.light,None,0,steps=7)
    # Neck is uncovered on the human designs, in the same torso frame.
    if d.name not in ('terracotta_warrior','desert_bandit'):
        contour(c,[(-neck,-h-10),(neck,-h-10),(neck,-h-1),(0,-h+3),(-neck,-h-1)],d.skin,INK,.95)
    if costume is not None:
        costume.torso(c,d,yaw,w,waist,neck,h)
        return
    if d.name=='terracotta_warrior':
        # Fitted rows of overlapping armor tiles, not floating dots.
        top=-h+3;bottom=-5;rows=6
        for j in range(rows):
            y0=top+(bottom-top)*j/rows; y1=top+(bottom-top)*(j+1)/rows
            rw=w+(waist-w)*j/rows
            cols=max(3,round(rw/3.6));dx=2*rw/cols
            for k in range(cols):
                x=-rw+k*dx
                paint=('#9d5646','#8e825a','#8c7090')[(j+2*k)%3] if (j*7+k*3)%13==2 else m.base
                c.poly([(x+.5,y0+.4),(x+dx-.5,y0+.6),(x+dx-.7,y1-1),(x+dx*.53,y1+.2),(x+.7,y1-1)],paint,INK,.75)
                c.line([(x+1,y0+1.3),(x+dx-1.3,y0+1.3)],m.light,.85)
                c.disk((x+dx*.5,y0+2.7),.65,m.shade,None)
        crack(c,[(-w*.56,-h+6),(-w*.31,-h*.63),(-w*.47,-h*.48),(-w*.19,-h*.30)])
    elif d.name=='hoplite':
        # Anatomically shaped bronze cuirass with large readable planes.
        contour(c,[(-w+1,-h+5),(-w*.52,-h+1),(0,-h+8),(w*.55,-h+1),(w-1,-h+5),
                    (waist,-5),(0,-1),(-waist,-5)],BRONZE)
        for s in (-1,1):
            c.spline_polygon([(s*2,-h+10),(s*w*.65,-h+6),(s*w*.80,-h*.68),
                               (s*w*.38,-h*.54),(s*1,-h*.59)],BRONZE.light,None,0,steps=7)
            line(c,[(s*w*.76,-h*.67),(s*w*.40,-h*.53),(s*2,-h*.59)],BRONZE.shade,1.65)
        line(c,[(0,-h*.51),(-waist*.2,-h*.31),(0,-h*.16),(waist*.29,-h*.10)],BRONZE.shade,1.15)
        line(c,[(-waist,-6),(0,-2),(waist,-6)],BRONZE.light,1.4)
    elif d.name=='vandal':
        # Two shaggy fur panels with tapered jagged hems; green remains visible.
        for s in (-1,1):
            pts=[(s*neck,-h-3),(s*w,-h+1),(s*w*.91,-h*.60),(s*waist,-8),
                 (s*waist*.77,-4),(s*waist*.55,-8),(s*waist*.39,-4),(s*waist*.28,-h*.55)]
            c.poly(pts,FUR.base,INK,1.15)
            for j in range(4):
                y=-h+5+j*9; x=s*(w*.66-(w-waist)*j/4)
                line(c,[(x-s*2,y-2),(x,y+2),(x+s*2,y-1)],FUR.light,1.1)
        line(c,[(-neck,-h+1),(0,-h+8),(neck,-h+1)],FUR.shade,1.3)
    elif d.name=='desert_bandit':
        # Indigo underlayer and overlapping ochre lapels.
        c.poly([(-neck,-h-6),(neck,-h-6),(w*.58,-h*.65),(0,-h*.39),(-w*.58,-h*.65)],INDIGO.base,INK,1.1)
        for s in (-1,1):
            c.poly([(s*neck,-h-3),(s*w*.82,-h+3),(s*waist*.38,-h*.36),(s*1,-h*.28)],m.light,INK,1.05)
        line(c,[(0,-h*.28),(1,-h*.16),(0,-6)],m.shade,1.4)
    elif d.name=='sea_raider':
        # Horizontal bands of the corselet, wrapped around the projected
        # chest. The straps join the uncovered neck, rather than floating.
        c.spline_polygon([(-w,-h+1),(-w*.65,-h+1),(-w*.38,-h*.28),
                          (-waist*.52,-6),(-waist,-6),(-w*.90,-h*.66)],m.shade,None,0,steps=6)
        for j in range(5):
            t=j/5;rw=w+(waist-w)*t
            y=-h+10+j*(h-15)/5
            line(c,[(-rw+.7,y),(0,y+2.4),(rw-.7,y)],SEA_BLUE.shade,3.2)
            line(c,[(-rw+.8,y-.8),(0,y+1.3),(rw-.8,y-.8)],SEA_BLUE.base,1.5)
            line(c,[(-rw+2,y+2.2),(0,y+4),(rw-2,y+2.2)],m.light,1.0)
        for side in (-1,1):
            line(c,[(side*(neck+1),-h-2),(side*w*.76,-h+1),
                    (side*w*.82,-h+10)],SEA_BLUE.shade,2.8)
            c.disk((side*w*.80,-h+10),2.0,BRONZE.base,INK,.75)
    elif d.name=='viking_raider':
        line(c,[(-neck,-h-3),(0,-h+9),(neck,-h-3)],GOLD,2.7)
        line(c,[(-neck,-h-4),(0,-h+7),(neck,-h-4)],m.shade,1.2)
        line(c,[(0,-h+10),(0,-h*.37)],m.shade,1.25)
        for y in (-h+13,-h+19,-h+25):
            c.line([(-3,y),(3,y+1)],GOLD,.9)
    # Common waist anchoring; individualized sash vs buckled belt.
    belt=RED if d.name in ('desert_bandit','sea_raider') else d.skin if d.name=='terracotta_warrior' else LEATHER
    c.spline_polygon([(-waist-1,-7),(0,-5),(waist+1,-7),(waist+1,1),(0,4),(-waist-1,1)],belt.base,INK,1.1,steps=6)
    line(c,[(-waist,-5),(0,-3),(waist,-5)],belt.light,1.4)
    if d.name=='desert_bandit':
        line(c,[(-waist,-.2),(0,2),(waist,0)],belt.shade,1.1)
        c.oval((sign*waist*.58*co,-2),4,4,RED.light,INK,1.)
    elif d.name!='terracotta_warrior':
        x=sign*waist*.55*co
        c.poly([(x-4,-5),(x+4,-5),(x+4,2),(x-4,2)],GOLD,INK,1.)
        c.poly([(x-2,-3),(x+2,-3),(x+2,0),(x-2,0)],belt.shade,None)


def skirt_art(c,d,yaw):
    sign,co,si=orientation(yaw);q=d.proportions;w=view_width(yaw,q.torso_depth*.78,q.hip_width+2.);m=d.cloth
    length={'terracotta_warrior':32.,'hoplite':24.,'vandal':15.,'viking_raider':22.,'desert_bandit':33.,'sea_raider':30.}[d.name]
    skirt=d.skin if d.name=='terracotta_warrior' else RED if d.name=='hoplite' else m
    if d.name=='hoplite':
        cols=5 if si>.6 else 4
        for i in range(cols):
            x=-w+i*2*w/cols; x2=-w+(i+1)*2*w/cols
            c.poly([(x,0),(x2,0),(x2*1.23,length-3),(x*1.23,length)],skirt.base if i%2 else skirt.shade,INK,1.)
            c.line([(x*1.23+1,length-4),(x2*1.23-1,length-6)],GOLD,1.15)
    else:
        contour(c,[(-w,-1),(w,-1),(w*1.31,length-3),(w*.28,length),(0,length-5),(-w*.36,length),(-w*1.27,length-2)],skirt)
        c.spline_polygon([(-w+1,1),(-w*.55,2),(-w*.42,length-3),(-w*1.13,length-3)],skirt.shade,None,0,steps=6)
        for frac in (-.52,.28,.77):
            line(c,[(w*frac,5),(w*frac*1.13,length*.52),(w*frac*1.23,length-5)],skirt.shade,1.1)
        if d.name=='terracotta_warrior':
            c.poly([(w*.20,4),(w*.64,2),(w*.83,length*.56),(w*.4,length*.61)],'#9d5646',None)
            crack(c,[(w*.58,8),(w*.41,14),(w*.79,21)])
        elif d.name=='viking_raider':
            line(c,[(-w*1.20,length-5),(0,length-2),(w*1.22,length-5)],GOLD,2.2)
            for i in range(5):
                x=-w+i*w*.50;c.line([(x-2,length-6),(x,length-3),(x+2,length-6)],skirt.shade,1.05)
        elif d.name=='sea_raider':
            # Red hanging ties on the leading fold of the short linen kilt.
            # Tie widths vary with the projected frontal area, not facing.
            line(c,[(-w*1.17,length-4),(0,length-2),(w*1.17,length-4)],SEA_BLUE.base,1.8)
            centre=sign*w*.52*co
            for k in range(3):
                x=centre+(k-1)*max(3.,w*.30);end=length-2+(k%2)*4
                contour(c,[(x-1.5,0),(x+1.1,0),(x+2.3,end-4),
                           (x+3.,end),(x-1.8,end+1),(x-1.8,end-5)],RED,INK,.7)
                c.line([(x-.5,2),(x+.9,end-5)],RED.light,.9)
        elif d.name=='desert_bandit':
            line(c,[(-w*1.12,length-6),(0,length-9),(w*1.19,length-6)],m.light,1.5)
            c.line([(0,4),(0,length-6)],m.shade,1.2)


def cape_art(c,d,yaw,p,hip,lean,costume=None):
    if d.cape is None and d.name!='desert_bandit':return
    P=projection(yaw);sign,co,si=orientation(yaw)
    if d.name=='desert_bandit':
        # A separate sash tail, tied at the belt, not a cape.
        root=P(*add3(hip,(-6.,8.,-3.)));m=RED;L=34.;width=4.
    else:
        root=P(*add3(hip,(-7.,0.,-d.proportions.shoulder_height+1)));m=d.cape
        L=70. if d.name=='hoplite' else 51.;width=14.
    lining=m.shade
    if costume is not None:
        L,width,lining=costume.cape_style(d)
    wave=round((p.walk*.7+p.strike*.9+p.load*.25)*4)/4
    fl=round(math.sin(math.tau*p.cycle+.4)*p.walk*3)/3
    reach=(18 if d.name=='desert_bandit' else 10)+wave*26;back=-sign*co*reach
    with c.part('cape',at=root,degrees=lean*sign*co,key=('cape',yaw,wave,fl)):
        if c.cached:return
        end=back+fl*co*3;bottom=L-wave*11
        contour(c,[(-width*.7,-3),(width*.75,-1),(width*.64+end*.38,bottom*.43),
                   (end+width*.82,bottom-4),(end-width*.65,bottom),(end-width*1.06,bottom*.53)],m)
        c.spline_polygon([(-width*.64,0),(-width*.12,2),(end-width*.16,bottom*.47),(end-width*.45,bottom-2),(end-width*.62,bottom)],lining,None,0,steps=6)
        line(c,[(width*.50,2),(end*.52+width*.25,bottom*.57),(end+width*.62,bottom-5)],m.light,1.25)


def eye_landmarks(r,h,co,si,center,*,height_fraction=-.13):
    """Face landmarks in the facing-normalized head frame."""
    y=h*height_fraction
    eyes=[(center+r*.19,y,3.8)]
    if si>.35:eyes.insert(0,(center-r*.38,y,3.8*min(1.,(si-.24)/.55)))
    if si>.93:eyes=[(-r*.34,y,3.9),(r*.34,y,3.9)]
    return eyes


def head_art(c,d,yaw,expression,costume=None):
    q=d.proportions;m=d.skin;sign,co,si=orientation(yaw);r=view_width(yaw,q.head_depth,q.head_width);h=q.head_height/2
    def Q(x,y):return (sign*x,y)
    def shape(pts,mat,edge=INK,w=1.4):contour(c,[Q(*v) for v in pts],mat,edge,w)
    def poly(pts,col,edge=INK,w=1.2):c.poly([Q(*v) for v in pts],col,edge,w)
    def ln(pts,col,w=1.2):line(c,[Q(*v) for v in pts],col,w)
    def ov(x,y,rx,ry,fill,edge=INK,w=1.1,ang=0):c.oval(Q(x,y),rx,ry,fill,edge,w,ang*sign)
    center=r*.42*co
    # The cheek, nose and chin landmarks shift as the face turns. The far
    # eye is only painted when the projected face can actually expose it.
    shape([(-r*.76,-h*.69),(-r*.29,-h),(r*.52,-h*.89),(r*.82,-h*.53),
           (r*.86,-h*.09),(r*.88,h*.10),(r*.84,h*.25),(r*.64,h*.68),
           (r*.20,h*.94),(-r*.48,h*.73),(-r*.88,h*.18)],m)
    shape([(-r*.52,-h*.6),(-r*.32,-h*.77),(r*.21,-h*.65),(r*.35,-h*.18),(r*.12,h*.42),(-r*.45,h*.27)],Material(m.light,m.light,m.shade),None,0)
    if co>.30:
        ov(-r*.76,-h*.02,4.2,5.9,m.base,INK,1.1)
        ov(-r*.80,-h*.02,2.,3.6,m.shade,None)
    else:
        for x in (-r*.85,r*.85):ov(x,-h*.01,3.2,5.1,m.base,INK,1.)
    if costume is not None:
        costume.face(c,d,yaw,expression,r,h,center)
        return
    eyes=eye_landmarks(r,h,co,si,center)
    clay=d.name=='terracotta_warrior'
    if not clay:
        # The colour of the cheeks.
        for x in ([-r*.55,r*.55] if si>.93 else [center-r*.42]):ov(x,h*.27,4.2,3.1,rosy(m),None)
    for x,y,rx in eyes:
        # Open eyes with a large pupil and a light in it.
        rx*=1.18;ry=4.6 if expression!='alert' else 4.2
        if expression=='hurt':ln([(x-rx,y-1.5),(x,y+1.5),(x+rx,y-1.5)],INK,2.2)
        else:
            ov(x,y,rx,ry,m.light if clay else '#fdf6e8',INK,1.4)
            ov(x+co*1.3,y+.3,rx*.52,ry*.62,'#654437' if clay else INK,None)
            if not clay:ov(x+co*1.3+1.,y-1.,1.,1.,'#ffffff',None)
            # The upper lid: with no lid, a person stares.
            cut=y-ry*(.42 if expression=='rest' else .30)
            lid=[(x-rx-.6,cut+.8),(x-rx*.7,y-ry-.9),(x,y-ry-1.6),(x+rx*.7,y-ry-.9),(x+rx+.6,cut+.2)]
            shape(lid,Material(m.base if not clay else m.light,m.light,m.shade),None,0)
            ln([(x-rx-.7,cut+1.),(x,cut-.6),(x+rx+.7,cut+.4)],INK,1.9)
        angry=expression!='rest'
        ln([(x-rx-.5,y-ry-2.4+(-1.2 if angry else .8)),(x,y-ry-3.2+(.6 if angry else -.4)),(x+rx+.5,y-ry-2.2+(2.2 if angry else .4))],m.shade if clay else '#4a2c26',3.0)
    # A round nose.
    ov(center+4.2*co,h*.15,4.4,3.7,mix_colour(m.base,(226,84,84),.14),INK,1.4)
    c.poly([Q(center-3.6+2.*co,-h*.02),Q(center+1.6*co+2.2,-h*.02),Q(center+3.*co+2.,h*.15),Q(center-3.6+3.*co,h*.17)],m.base,None)
    ln([(center-1,h*.25),(center+2.3,h*.29)],m.shade,1.)
    if d.name=='terracotta_warrior':
        hair=Material('#866047','#b48464','#644436')
        shape([(-r,-h*.13),(-r*.98,-h*.73),(-r*.59,-h),(r*.44,-h),(r*.77,-h*.64),(r*.72,-h*.40),
               (r*.14,-h*.62),(-r*.45,-h*.45),(-r*.66,h*.13)],hair)
        for k in range(3):ln([(-r*.82,-h*.57+k*2.3),(-r*.32,-h*.81+k*2.2),(r*.40,-h*.71+k*2.2)],hair.light,.85)
        # The side knot stays on one anatomical side during the turn.
        knotx=-sign*4*co-6*si
        c.oval((knotx,-h-4),6.4,8,hair.base,INK,1.3,angle=-9*sign)
        c.spline_line([(knotx-4,-h-8),(knotx,-h-10),(knotx+3,-h-5)],hair.light,1.,steps=6)
        shape([(center-6,h*.30),(center-2,h*.23),(center+5,h*.27),(center+8,h*.42),(center+3,h*.39),(center-4,h*.41)],hair,None,0)
        ln([(center-4,h*.54),(center+4,h*.54)],m.shade,1.35)
        crack(c,[Q(-r*.51,-h*.27),Q(-r*.36,-h*.12),Q(-r*.53,h*.23),Q(-r*.25,h*.42)])
    elif d.name=='sea_raider':
        # The Sea Peoples headdress: an upright fan of individual pale
        # vanes mounted on a blue band. Use the existing bird feather
        # painter, with a local fan profile rather than another vane mesh.
        hair=Material('#49332a','#76533b','#302820')
        shape([(-r*.89,-h*.31),(-r*.94,-h*.65),(-r*.49,-h*.93),
               (r*.39,-h*.86),(r*.82,-h*.60),(r*.87,-h*.34),
               (r*.34,-h*.37),(-r*.36,-h*.34)],hair)
        # Side locks stay near the ears, even as the frontal view exposes
        # both sides of the headdress.
        for side in (-1,1):
            near=(side==1 and yaw<=90) or (side==-1 and yaw>=90)
            vis=1. if near else smooth((si-.49)/.42)
            if vis<=0:continue
            x,y=projected_vector(projection(yaw),(-r*.36,side*q.head_width*.88,0.))
            width=3.8*vis
            contour(c,[(x-width,-h*.36),(x+width,-h*.36),(x+width*.79,h*.39),
                       (x-width*.71,h*.49)],hair,INK,.85)
        # The mouth and chin remain bare; the profile's ear is exposed.
        ln([(center+1,h*.56),(center+5,h*.57)],m.shade,1.4)
        if expression=='hurt':
            ln([(center+1,h*.54),(center+3,h*.46),(center+5,h*.56)],INK,1.1)
        root_w=r*.89;fan_w=r*1.39
        for j in range(9):
            u=(j-4)/4
            root=Q(root_w*u,-h*.67)
            tip=Q(fan_w*u-2.4*co,-h-30+4.2*abs(u))
            vane=SEA_FEATHER.base if j%2 else SEA_FEATHER.light
            feather(c,root,tip,max(3.4,fan_w*.22),vane,INK,SEA_FEATHER.shade)
        # A solid rim covers the feather sockets. Side ties extend behind
        # the ear and stay on the same head raster during motion.
        shape([(-r*1.03,-h*.69),(0,-h*.65),(r*.99,-h*.69),
               (r*.95,-h*.34),(0,-h*.29),(-r*1.02,-h*.34)],SEA_BLUE)
        ln([(-r*.96,-h*.65),(0,-h*.60),(r*.93,-h*.65)],SEA_BLUE.light,1.5)
        for j in range(5):
            x=r*.76*(j-2)/2
            ov(x,-h*.47,1.6,1.6,GOLD,BRONZE.shade,.65)
        for side in (-1,1):
            near=(side==1 and yaw<=90) or (side==-1 and yaw>=90)
            vis=1. if near else smooth((si-.49)/.42)
            if vis<=0:continue
            x,y=projected_vector(projection(yaw),(-r*.36,side*q.head_width*.88,0.))
            width=1.9*vis
            contour(c,[(x-width,-h*.35),(x+width,-h*.33),(x+width*.7,h*.68+y),
                       (x,h*.83+y),(x-width,h*.57+y)],SEA_BLUE,INK,.8)
            line(c,[(x-.6,-h*.25),(x-.7,h*.60+y)],SEA_BLUE.light,.75)
    elif d.name=='desert_bandit':
        # Diagonal bands meet at the rear knot. Only the eye slit is exposed.
        shape([(-r*.94,-h*.09),(-r*1.04,-h*.54),(-r*.73,-h*.91),(r*.23,-h*1.04),(r*.75,-h*.72),(r*.92,-h*.29),
               (r*.45,-h*.36),(-r*.03,-h*.28),(-r*.65,-h*.32),(-r*.64,h*.2)],INDIGO)
        shape([(-r*.98,-h*.01),(-r*.60,h*.09),(center,h*.20),(r*.91,h*.08),(r*.99,h*.35),(r*.58,h*.90),
               (0,h*1.05),(-r*.73,h*.74)],INDIGO)
        for y in (-h*.72,-h*.48):ln([(-r*.77,y+.8),(0,y-2),(r*.63,y+1)],INDIGO.light,1.4)
        for y in (h*.29,h*.57,h*.79):ln([(-r*.62,y+1),(0,y-1),(r*.64,y-2)],INDIGO.light,1.1)
    elif d.name=='hoplite':
        # Corinthian-inspired cheek plates and central nasal guard. Eyes
        # remain readable in the aperture at each authored yaw.
        shape([(-r*1.04,h*.27),(-r*1.05,-h*.43),(-r*.76,-h*.98),(0,-h*1.12),(r*.74,-h*.90),(r*.97,-h*.46),
               (r*.89,-h*.25),(center,-h*.37),(-r*.38,-h*.32),(-r*.52,h*.40),(-r*.25,h*.80),(-r*.58,h*.86)],BRONZE)
        shape([(r*.78,-h*.25),(r*.99,-h*.08),(r*.82,h*.65),(r*.53,h*.84),(r*.28,h*.55),(r*.53,h*.22)],BRONZE)
        noseguard=center+4.6*co
        poly([(noseguard-2.1,-h*.40),(noseguard+2.5,-h*.40),(noseguard+2.3*co+1.4,h*.24),(noseguard+.1,h*.27)],BRONZE.light,INK,1.1)
        ln([(-r*.74,-h*.67),(0,-h*.94),(r*.67,-h*.68)],BRONZE.light,1.7)
        ln([(center-4,h*.55),(center+4,h*.54)],m.shade,1.1)
        # The transverse crest is a separate silhouette from the helmet.
        crest_w=5.8+16*co;rootx=-4*co
        shape([(rootx-crest_w*.86,-h*.92),(rootx-crest_w*1.22,-h-3),
               (rootx-crest_w*1.02,-h-16),(rootx-crest_w*.45,-h-23),
               (rootx+crest_w*.42,-h-25),(rootx+crest_w*.92,-h-20),
               (rootx+crest_w*.66,-h-12),(rootx+crest_w*.42,-h*.97),
               (rootx-crest_w*.10,-h-3)],RED)
        for j in range(5):
            u=j/4;x=rootx-crest_w*.91+j*crest_w*.38
            ln([(x,-h-17-7*math.sin(math.pi*u)),(rootx-crest_w*.36+u*crest_w*.80,-h-5)],RED.shade,1.15)
        ln([(rootx-crest_w*.97,-h-13),(rootx-crest_w*.40,-h-23),(rootx+crest_w*.73,-h-23)],RED.light,1.6)
        ln([(rootx-crest_w*.66,-h-2),(rootx+crest_w*.45,-h-2)],BRONZE.shade,2.4)
    else:
        # Broad ginger beard on both raiders; the Vandal has a shaggy split
        # beard while the Viking has two long braided locks and no horns.
        viking=d.name=='viking_raider';beard=GINGER
        shape([(-r*.72,-h*.07),(-r*.57,h*.32),(center,h*.36),(r*.72,h*.20),
               (r*.90,h*.61),(r*.59,h*1.09),(r*.18,h*1.34),(-r*.44,h*1.17),(-r*.86,h*.65)],beard)
        for j in range(4):
            x=-r*.52+j*r*.35
            ln([(x,h*.62),(x-1,h*.85),(x+1,h*1.10)],beard.shade,1.5)
        if expression=='alert':ov(center+1,h*.52,4.,3.,'#632e29',beard.shade,1.)
        else:ln([(center-4,h*.47),(center+4,h*.47)],beard.shade,1.2)
        shape([(center-8,h*.24),(center-2,h*.19),(center,h*.26),(center+6,h*.18),(center+9,h*.34),
               (center+4,h*.43),(center,h*.37),(center-6,h*.43)],Material(beard.shade,beard.base,beard.shade),None,0)
        if viking:
            for x in (-r*.31,r*.30):
                shape([(x-3,h*.98),(x-3.5,h*1.38),(x-2.2,h*1.80),(x+2.2,h*1.83),(x+3.6,h*1.42),(x+3,h*.98)],beard)
                for j in range(3):ln([(x-2,h*(1.08+j*.24)),(x+2,h*(1.20+j*.24))],beard.shade,1.3)
                c.line([Q(x-2.5,h*1.68),Q(x+2.5,h*1.68)],GOLD,2.1)
        else:
            for x in (-r*.30,r*.28):ln([(x,h*.90),(x-2,h*1.12),(x+1,h*1.24)],beard.light,1.3)
        # Spangenhelm / deliberately legendary horned cap.
        top=-h-10 if viking else -h-3
        shape([(-r*1.04,-h*.34),(-r*1.02,-h*.64),(-r*.60,top+7),(co*2,top),
               (r*.58,top+7),(r*1.03,-h*.62),(r*1.05,-h*.34)],IRON)
        shape([(-r*.84,-h*.37),(-r*.69,-h*.68),(co*2,top+2),(r*.17,-h*.65),(r*.12,-h*.37)],Material(IRON.shade,IRON.base,IRON.shade),None,0)
        ln([(-r*.96,-h*.35),(0,-h*.39),(r*.98,-h*.35)],IRON.light,2.6)
        ln([(co*2,top+2),(center,-h*.43)],IRON.light,1.6)
        for x in (-r*.73,0,r*.73):ov(x,-h*.35,1.05,1.05,IRON.shade,None)
        if viking:
            noseguard=center+4.2*co
            poly([(noseguard-2,-h*.39),(noseguard+2.2,-h*.39),(noseguard+2.0*co+1.5,h*.23),(noseguard-.6,h*.27)],IRON.light,INK,1.1)
        else:
            horn=Material('#dfcfaa','#f6e6c5','#a59276')
            for s in (-1,1):
                x=s*r*.73;ext=10+4*si
                shape([(x-s*2,-h*.53),(x+s*5,-h*.63),(x+s*ext,-h-7),(x+s*ext,-h-17),
                       (x+s*ext*.53,-h-8),(x+s*2,-h-4),(x-s*4,-h*.69)],horn)
                ln([(x+s*4,-h*.79),(x+s*ext*.66,-h-7),(x+s*ext,-h-15)],horn.light,1.3)


def scarf(c,d,p,yaw,B):
    if d.name!='desert_bandit':return
    P=projection(yaw);sign,co,si=orientation(yaw);q=d.proportions
    root=P(*B(-q.head_depth*.67,5,-q.head_y-2))
    wave=round((p.walk+p.strike*.75+p.load*.2)*4)/4
    back=-sign*co*(22+wave*20);drop=26-wave*14
    with c.part('scarf',at=root,key=('scarf',yaw,wave)):
        if not c.cached:
            for i in (0,1):
                m=INDIGO if not i else Material(INDIGO.shade,INDIGO.base,INDIGO.shade)
                contour(c,[(0,0),(back*.35,4+i*3),(back*.84,drop*.50+i*6),(back,drop+i*7),
                           (back+7*sign,drop+i*7+3),(back*.73,drop*.55+i*5),(0,6)],m)


def rgba(col):
    return ImageColor.getrgb(col)+(255,)


@lru_cache(maxsize=64)
def hand_geometry(scale, radius, left, pose_name='relaxed'):
    spec=HG.SPECS['default']
    if left:spec=spec.mirrored()
    if radius:
        pose,rod=HG.grip(spec,radius/scale)
        return HG.HandGeometry(spec,pose),rod.centre
    return HG.HandGeometry(spec,HG.POSES[pose_name]),None


def hand_mount(d, wrist, fore_angle, far, hold, side, yaw, weapon_axis=None, *,
               pose_name='relaxed', grip_radius=None, angle_override=None,
               roll_override=None, material=None, scale_factor=1.):
    """A grip socket is the IK target for a holding hand; mount the
    generated palm at its actual rod contact rather than its wrist stub.
    The local hand direction follows the forearm where possible.
    """
    scale=round(d.proportions.arm_width*.030*scale_factor,3)
    radius=0.
    if hold:
        if grip_radius is not None:
            radius=grip_radius
        elif side==-1 or d.two_handed:
            radius={'ji':2.55,'spear':1.9,'axe':1.5,'sword':2.9,'bronze_sword':2.6,'brush':2.4}[d.weapon]
        else:radius=1.5
    geo,contact=hand_geometry(scale,radius,side==1,pose_name)
    roll=165. if not far else 30.
    if abs(yaw-90.)<20:roll=100. if side==-1 else 260.
    angle=fore_angle
    if weapon_axis is not None:
        v=projected_vector(projection(yaw),weapon_axis)
        # A grip has a fixed orientation relative to its weapon. Choosing
        # the nearer of two perpendicular directions on every frame flips
        # the entire palm when the elbow crosses a perpendicular boundary.
        angle=direction_degrees((0.,0.),v)+(90. if yaw<=90. else -90.)
    if angle_override is not None:angle=angle_override
    if roll_override is not None:roll=roll_override
    camera=HG.Camera((0.,0.),0.,roll,scale=scale,pitch=0.)
    offset=camera.project(contact) if contact is not None else (0.,0.)
    anatomical_wrist=sub(wrist,rot(offset,angle))
    return geo,scale,roll,offset,angle,anatomical_wrist


def grip_hand(c,d,name,wrist,fore_angle,far,hold,side,yaw,weapon_axis=None,**options):
    m=shaded(options.get('material') or d.skin,far)
    geo,scale,roll,offset,angle,_=hand_mount(d,wrist,fore_angle,far,hold,side,yaw,weapon_axis,**options)
    style=HG.HandStyle(flesh=rgba(m.base),shade=rgba(m.shade),highlight=rgba(m.light),
                       seam=rgba(m.shade),ink=rgba(INK),nail=None,palm_lines=False,ink_width=.85)
    with c.part(name,at=wrist,degrees=angle,key=('handgen',far,hold,side,roll,tuple(sorted(options.items())))):
        if not c.cached:
            camera=HG.Camera(sub(c.center,offset),0.,roll,scale=scale,pitch=0.)
            drawing=HG.paint_hand(geo,camera,c.local_size,style,c.s,wrist='none')
            c.local.image.alpha_composite(drawing.image)


def viking_palette(blade=IRON):
    return {key:rgba(col) for key,col in {
        'outline':INK,'wood':WOOD.base,'wood_light':WOOD.light,
        'leather_dark':LEATHER.shade,'steel':blade.base,'steel_light':blade.light,
        'steel_shade':blade.shade,'gold':GOLD,'gold_shade':BRONZE.shade,
        'shield':'#e0d6be','shield_pattern':RED.base,'shield_dark':'#967d63',
    }.items()}


def local_viking_piece(c, piece, degrees=0., *, scale_x=1., scale_y=1., flip=False):
    """Place the existing Viking local raster into a PartScene part.
    Only the supersample density and the requested projection change.
    """
    image,pivot=piece
    if flip:
        image=ImageOps.flip(image);pivot=(pivot[0],image.height-1-pivot[1])
    density=c.s/V.SUPER
    # This is an input raster of ONE local part, not another scene draw.
    # The recorder deliberately skips paint of nested scene blits during
    # publication; mark this temporary canvas so it always composites.
    layer=rigdoc.raster_input_canvas(c.local.image.size)
    rigdoc.blit_rotated(layer,image,pivot,tuple(x*c.s for x in c.center),
                       degrees,scale_x=density*scale_x,scale_y=density*scale_y)
    c.local.image.alpha_composite(layer)


def weapon_art(c,d,at,axis,yaw,p):
    """Paint the common grip-aligned equipment in local axial coordinates.

    The projection of the spatial weapon axis supplies the length scale.
    Local y is the shaft axis, so the front view is physically foreshortened.
    """
    P=projection(yaw);v=projected_vector(P,axis);scale=max(.10,math.hypot(*v));deg=math.degrees(math.atan2(-v[0],v[1]))
    sign,_,_=orientation(yaw);w=d.weapon
    with c.part('weapon',at=at,degrees=deg,scale_y=scale,key=('weapon',w,sign)):
        if c.cached:return
        def shaft(start,end,r=2.6):
            c.poly([(-r,start),(r,start),(r,end),(-r,end)],WOOD.base,INK,1.1)
            c.line([(-r*.44,start+1),(-r*.44,end-1)],WOOD.light,1.1)
        if w in ('ji','spear'):
            front,back=(119,69) if w=='ji' else (88,67)
            local_viking_piece(c,V.spear_piece(('history',w),viking_palette(BRONZE),back,front-27),90.)
            if w=='ji':
                # During a right-facing overhead chop, local -X is the
                # direction of travel of the blade. Reverse in left art.
                s=-sign
                c.poly([(s*2,front-21),(s*10,front-25),(s*31,front-32),(s*27,front-23),(s*13,front-16),(s*2,front-13)],BRONZE.base,INK,1.4)
                c.line([(s*4,front-20),(s*16,front-24),(s*28,front-29)],BRONZE.light,1.6)
                c.poly([(-3.5,front-24),(3.5,front-24),(3.5,front-18),(-3.5,front-18)],RED.base,INK,1.)
        elif w=='axe':
            local_viking_piece(c,V.hand_axe_piece(('history_raider',),viking_palette(),48.),90.,flip=sign<0)
        elif w=='sword':
            # The sabre curves away from the leading edge. In local shaft
            # coordinates a right-facing clockwise cut leads with -X, so
            # the point curves towards +X and the convex edge faces -X.
            s=-sign
            contour(c,[(s*-3,7),(s*-5,24),(s*-8,42),(s*-16,61),(s*-22,66),(s*-9,62),(s*1,47),(s*5,25),(s*4,9)],STEEL)
            c.spline_polygon([(s*3,10),(s*4,25),(s*.1,46),(s*-8,60),(s*-21,65),(s*-10,58),(s*-2,43),(s*1.5,24)],STEEL.light,None,0,steps=6)
            c.spline_line([(s*-3,9),(s*-5,25),(s*-8,42),(s*-16,61),(s*-22,66)],STEEL.shade,1.15,steps=8)
            c.poly([(-10,3),(10,3),(10,8),(-10,8)],GOLD,INK,1.2)
            shaft(-9,4,2.9);c.disk((0,-10),3.5,GOLD,INK,1.)
        elif w=='bronze_sword':
            # Straight double-edged Bronze Age sword. The symmetric edges
            # cut in either direction; highlight the raised midrib.
            contour(c,[(-3.8,7),(-4.7,16),(-5.1,43),(-4.5,59),(0,74),
                       (4.5,59),(5.1,43),(4.7,16),(3.8,7)],BRONZE)
            c.poly([(-3.2,9),(-4.0,44),(-3.2,59),(0,71),(-.4,9)],BRONZE.light,None)
            c.line([(0,9),(0,68)],BRONZE.shade,1.1)
            c.line([(-4.2,18),(-4.6,42),(-3.8,58),(-.5,71)],GOLD,1.0)
            c.poly([(-7,3),(-6,8),(6,8),(7,3)],BRONZE.shade,INK,1.1)
            c.line([(-5.5,7),(5.5,7)],BRONZE.light,1.3)
            shaft(-10,4,2.6)
            c.oval((0,-11),4.,2.6,BRONZE.base,INK,1.0)
        elif w=='brush':
            shaft(-10,24,2.4)
            c.poly([(-3.9,18),(3.9,18),(4.7,24),(-4.7,24)],BRONZE.base,INK,.9)
            contour(c,[(-4,23),(-6,28),(-4,37),(0,40),(4,37),(6,29),(4,23)],Material(PAINT,'#777183','#16161d'))
            c.line([(-2,26),(-2,35)],'#777183',1.15)
        else:raise ValueError(w)


def shield(c,d,at,yaw,p):
    # Shared round board/bronze bowl. The face projects as a width-changing
    # ellipse; the grip at the shield center never moves independently.
    sign,co,si=orientation(yaw);style=d.offhand
    r=28. if style=='aspis' else 27. if style=='bossed_shield' else 24.
    rx=r*(.69+.26*abs(math.cos(math.radians(yaw-45))))
    if sign<0:rx=r*(.69+.26*abs(math.cos(math.radians(135-yaw))))
    tilt=sign*(-9+10*p.load-6*p.strike+8*p.hurt)
    with c.part('offhand',at=at,degrees=tilt,key=('shield',style,yaw)):
        if c.cached:return
        if style=='aspis':
            c.oval((0,0),rx,r,BRONZE.shade,INK,1.8)
            c.oval((0,0),rx-2.2,r-2.2,BRONZE.light,BRONZE.shade,1.0)
            c.oval((0,0),rx-5.2,r-5.2,BRONZE.base,BRONZE.shade,1.25)
            c.spline_line([(-rx*.69,5),(-rx*.73,-8),(-rx*.45,-r*.62),(0,-r*.71)],BRONZE.light,2.3,steps=8)
            c.line([(-rx*.43,12),(0,-15),(rx*.43,12)],RED.shade,5.3)
            c.line([(-rx*.43,11),(0,-16),(rx*.43,11)],RED.base,3.6)
            for a in range(0,360,45):
                t=math.radians(a);c.disk(((rx-3.5)*math.cos(t),(r-3.5)*math.sin(t)),1.0,BRONZE.shade,None)
        else:
            if style=='bossed_shield':
                # Same round shield and boss painter, with unpainted hide,
                # bronze edging, and a ring of additional decorative bosses.
                pal=viking_palette(BRONZE)
                pal.update(shield=rgba('#b99060'),shield_pattern=rgba('#b99060'),
                           shield_dark=rgba('#b48b5c'))
                local_viking_piece(c,V.round_shield_piece(('history_bronze_age',),pal,r-2.6),
                                   scale_x=rx/r)
                for a in range(0,360,45):
                    t=math.radians(a);x=(rx-8)*math.cos(t);y=(r-8)*math.sin(t)
                    c.oval((x,y),3.0*rx/r,3.0,BRONZE.base,BRONZE.shade,.85)
                    c.disk((x-.55,y-.75),.85,BRONZE.light,None)
            else:
                local_viking_piece(c,V.round_shield_piece(('history_raider',),viking_palette(),r-2.6),
                                   scale_x=rx/r)


def pot(c,at,yaw,p):
    sign,_,_=orientation(yaw)
    with c.part('offhand',at=at,degrees=sign*(3+28*p.hurt+60*p.fall),key='pot'):
        if c.cached:return
        contour(c,[(-11,2),(11,2),(9,19),(5,23),(-6,23),(-9,18)],WOOD)
        for x in (-6,0,6):c.line([(x,5),(x*.73,21)],WOOD.shade,1.)
        c.oval((0,2),11.5,4.6,WOOD.light,INK,1.2)
        c.oval((0,2),8.7,2.9,PAINT,None)
        c.line([(-8,16),(8,16)],IRON.shade,2.1)
        c.spline_line([(-10,1),(-9,-8),(0,-11),(9,-8),(10,1)],IRON.shade,1.6,steps=6)
        c.spline_line([(4,3),(5,8),(6,10)],PAINT,2.6,steps=6)


def arm_material(d,lower):
    if d.name=='terracotta_warrior':return d.skin,'clay' if lower else 'clay_wrap'
    elif d.name=='hoplite':return (d.skin,'plain') if lower else (BRONZE,'greave')
    elif d.name=='vandal':return (d.skin,'plain') if lower else (d.cloth,'short')
    elif d.name=='sea_raider':return d.skin,'plain'
    else:return d.cloth,'cuff' if lower else 'plain'


def draw_arm(c,d,p,yaw,side,far,arms,grip,axis,*,draw_gear=True,draw_hand=True,costume=None):
    q=d.proportions;P=projection(yaw);a,b,w=[P(*v) for v in arms[side]]
    name=f'arm_{side:+d}'
    m,style=arm_material(d,True)
    held=side==-1 or d.two_handed or d.offhand!='none'
    hand_axis=axis if side==-1 or d.two_handed else None
    options={}
    if costume is not None:
        m,style=costume.arm_material(d,True)
        held,hand_axis,options=costume.hand_options(d,p,yaw,side,far,axis)
    fore_angle=direction_degrees(b,w)
    *_,anatomical_wrist=hand_mount(d,w,fore_angle,far,held,side,yaw,hand_axis,**options)
    if d.two_handed:
        # Reverse the same bone painter: the wrist is the fixed end of
        # this forearm when both hands are constrained to a shared shaft.
        segment(c,name+'_lower',anatomical_wrist,b,q.arm_width*.48,q.arm_width*.68,m,style,far)
    else:
        segment(c,name+'_lower',b,anatomical_wrist,q.arm_width*.68,q.arm_width*.48,m,style,far)
    m,style=arm_material(d,False) if costume is None else costume.arm_material(d,False)
    segment(c,name+'_upper',a,b,q.arm_width,q.arm_width*.68,m,style,far)
    if costume is not None:
        if draw_gear:costume.gear(c,d,p,yaw,side,w,axis,far)
    elif side==-1 and draw_gear and not d.two_handed:
        if d.name=='desert_bandit' and p.fall>.5:
            # The dropped sword stands tip-first in the sand.
            pos=mix(P(*grip),P(45.,-8.,GROUND-65),smooth((p.fall-.5)/.45))
            weapon_art(c,d,pos,mix(axis,(0.,0.,1.),smooth((p.fall-.5)/.45)),yaw,p)
        else:weapon_art(c,d,P(*grip),axis,yaw,p)
    if draw_hand:
        grip_hand(c,d,name+'_hand',w,fore_angle,far,held,side,yaw,hand_axis,**options)
    if costume is None and side==1 and draw_gear:
        if d.offhand in ('aspis','round_shield','bossed_shield'):shield(c,d,w,yaw,p)
        elif d.offhand=='pot':pot(c,w,yaw,p)


def effects(c,d,p,yaw,grip,axis,arms):
    P=projection(yaw);sign,co,si=orientation(yaw);tip=P(*add3(grip,scale3(axis,40)))
    if d.name=='vandal' and p.active:
        with c.part('paint_mark',at=tip,key=('moustache',sign)):
            if not c.cached:
                for s in (-1,1):
                    c.spline_polygon([(0,0),(s*6,-3),(s*12,3),(s*20,4),(s*22,-2),(s*26,2),
                                      (s*19,10),(s*11,10),(s*4,5)],PAINT,None,0,steps=8)
                c.disk((-26,11),1.7,PAINT,None);c.disk((29,9),1.5,PAINT,None)
    elif d.name=='desert_bandit' and p.active:
        # Brief residual sweep, attached to the blade's actual projected
        # axis instead of an unrelated floating crescent at the old pose.
        v=projected_vector(P,axis)
        angle=direction_degrees((0.,0.),v)
        with c.part('slash',at=P(*grip),degrees=angle,key=('slash',sign)):
            if not c.cached:
                c.spline_polygon([(31,-sign*44),(54,-sign*32),(69,-sign*13),
                                  (74,sign*6),(64,sign*17),(67,0),
                                  (61,-sign*16),(45,-sign*32)],'#f4e7c3',None,0,steps=8)
    elif d.name=='terracotta_warrior' and (p.hurt or p.fall or p.active or p.walk):
        # Dust and chips are their own short-lived tracks, not baked onto the robe.
        for k in range(4):
            u=p.fall or p.hurt or (p.strike if p.active else .35*abs(math.sin(math.tau*p.cycle)))
            if u<.04:continue
            if p.active:
                # The chop hits the ground at the business end of the ji.
                # Spawn ceramic/earth chips there, not at the warrior's feet.
                contact=add3(grip,scale3(axis,126.))
                w,a,r=d.timing
                age=smooth((p.elapsed*(w+a+r)-w)/a)
                x=contact[0]+(k-1.5)*(5+9*age)
                y=GROUND-3-(k%3)*3-12*math.sin(math.pi*age)
            else:
                x=-(14+k*7+u*13);y=GROUND-4-(k%3)*3-u*7
            with c.part(f'dust_{k}',at=P(x,0,y),degrees=32*k+30*u,key=('chip',k)):
                if not c.cached:c.poly([(-2,-2),(3,-1),(2,2),(-3,1)],d.skin.light,d.skin.shade,.6)
    if d.offhand in ('aspis','round_shield','bossed_shield'):
        bang=p.notice*max(0.,math.sin(math.tau*p.elapsed*2)) if d.weapon=='axe' and not (p.load or p.strike) else 0.
        impact=max(bang,p.hurt)
        if impact>.5:
            wrist=P(*arms[1][-1]);r=28 if d.offhand=='aspis' else 27 if d.offhand=='bossed_shield' else 24
            with c.part('shield_impact',at=add(wrist,(sign*r*.45,-r*.79)),key=('shield_impact',sign)):
                if not c.cached:
                    for a in (-110,-68,-24):
                        t=math.radians(a);u=(sign*math.cos(t),math.sin(t))
                        c.line([mul(u,5),mul(u,13)],'#f8e8b4',2.1)
    if d.name=='terracotta_warrior' and p.fall>.2:
        # Detached ceramic fragments travel separately from the limbs.
        u=smooth((p.fall-.2)/.8)
        for j in range(6):
            pos=P((-28+11*j)*u,0,GROUND-3-(j%3)*4-34*math.sin(math.pi*u))
            with c.part(f'shard_{j}',at=pos,degrees=j*39+140*u,key=('shard',j%3)):
                if not c.cached:
                    c.poly([(-3,-4),(6,-3),(4,3),(-4,5)],d.skin.base,INK,1.)
                    c.line([(-2,-3),(4,-2)],d.skin.light,1.1)
    if d.name=='vandal' and (p.hurt>.1 or p.fall>.3):
        u=max(p.hurt,p.fall)
        with c.part('paint_spill',at=P(14.,0.,GROUND-1),key=('spill',round(u*4)/4)):
            if not c.cached:c.oval((0,0),12*u+3,2.5,PAINT,None)


def paint(c,d,p,yaw,*,costume=None):
    P=projection(yaw);sign,co,si=orientation(yaw);far=-1 if sign>0 else 1;near=-far
    hip,lean,B=body_geometry(d,p);arms,grip,axis=arms_geometry(d,p)
    cape_art(c,d,yaw,p,hip,lean,costume)
    draw_leg(c,d,p,yaw,far,True);draw_leg(c,d,p,yaw,near,False)
    # In a nearly frontal view, a reaching wrist can be closer to the
    # camera than the chest even on the nominal far side. Costume gestures
    # can opt into that occlusion order without changing the skeleton.
    front_far=costume is not None and costume.far_arm_in_front(d,p,yaw,arms[far])
    if not front_far:
        draw_arm(c,d,p,yaw,far,True,arms,grip,axis,draw_gear=not d.two_handed,draw_hand=not d.two_handed,costume=costume)
    # During a clay death the armor and head separate as actual part tracks.
    apart=smooth((p.fall-.15)/.65) if d.name=='terracotta_warrior' else 0.
    if costume is None:
        with c.part('skirt',at=P(*hip),degrees=lean*sign*co,key=('skirt',yaw)):
            if not c.cached:skirt_art(c,d,yaw)
    with c.part('torso',at=add(P(*hip),(sign*apart*-6,apart*15)),degrees=lean*sign*co+sign*20*apart,key=('torso',yaw)):
        if not c.cached:torso_profile(c,d,yaw,costume)
    scarf(c,d,p,yaw,B)
    q=d.proportions;h=P(*B(2.,0.,-q.head_y))
    h=add(h,(sign*apart*26,apart*28))
    expression='hurt' if p.hurt>.5 or p.fall>.45 else 'alert' if max(p.notice,p.load,p.strike)>.5 else 'rest'
    head_angle=(lean*.78+6*p.strike-6*p.hurt+55*apart)*sign*co
    with c.part('head',at=h,degrees=head_angle,key=('head',yaw,expression)):
        if not c.cached:head_art(c,d,yaw,expression,costume)
    if costume is not None:costume.headgear(c,d,p,yaw,h,head_angle)
    if front_far:
        draw_arm(c,d,p,yaw,far,True,arms,grip,axis,draw_gear=not d.two_handed,draw_hand=not d.two_handed,costume=costume)
    draw_arm(c,d,p,yaw,near,False,arms,grip,axis,draw_gear=not d.two_handed,draw_hand=not d.two_handed,costume=costume)
    if d.two_handed:
        if p.fall>.45:
            u=smooth((p.fall-.45)/.55)
            weapon_art(c,d,mix(P(*grip),P(18.,0.,GROUND-11.),u),mix(axis,(1.,0.,0.),u),yaw,p)
        else:
            weapon_art(c,d,P(*grip),axis,yaw,p)
        for side in (far,near):
            _,b,w=[P(*v) for v in arms[side]]
            grip_hand(c,d,f'arm_{side:+d}_hand',w,direction_degrees(b,w),side==far,True,side,yaw,axis)
    if costume is None:effects(c,d,p,yaw,grip,axis,arms)
    else:costume.effects(c,d,p,yaw,grip,axis,arms)
