"""Shared object-space projection and electrical lead art for appliances."""
import math

from ...authoring.rig import add, sub, lerp_tuple as mix, norm
from ...core.curves import bezier

INK = '#302b2a'
RUBBER, RUBBER_L = '#3f3e3a','#777267'
METAL_L = '#d1d8c9'

def projection(yaw, depth_rise=.35):
    a=math.radians(yaw)
    co,si=math.cos(a),math.sin(a)
    return lambda x,z,y:(x*co-z*si,y+depth_rise*(x*si+z*co))


SIDE_ON_RISE = .08


def side_on_projection(yaw):
    """Shallow orthographic yaw for objects in a side-scrolling world."""
    return projection(yaw, SIDE_ON_RISE)


def surface(c, P, pts, fill, edge=INK, w=1.4):
    c.poly([P(*v) for v in pts],fill,edge,w)


def seam(c,P,pts,fill,w=1):
    c.line([P(*v) for v in pts],fill,w)


def draw_power_cord(c,P,base,p,yaw,center_x,*,socket,ground):
    root=base(P(*socket)); f=math.cos(math.radians(yaw))
    end=(center_x-56*f,ground-3-2*abs(p.cord))
    mid=(center_x-42*f,ground-1)
    points=bezier(root,add(root,(-14*f,12)),add(mid,(7*f,-5)),mid,n=12)
    points+=bezier(mid,add(mid,(-8*f,3)),add(end,(-4*f,-8)),end,n=10)[1:]
    with c.part('cord',at=root):
        pts=[sub(v,root) for v in points];c.line(pts,INK,3.5);c.line(pts,RUBBER_L,1.3)
    with c.part('plug',key=('plug',),at=end,degrees=0 if f>=0 else 180):
        if not c.cached:
            c.poly([(-5,-3),(2,-3),(4,1),(1,3),(-5,3)],RUBBER,INK,1.)
            for y in (-1.5,1.5):c.line([(-5,y),(-8,y)],METAL_L,1.1)




def depth(v,yaw):
    a=math.radians(yaw);return v[0]*math.sin(a)+v[1]*math.cos(a)


def appliance_foot_goal(x,z,yaw,t,stride,cx,*,mounts,ground,project=projection,level_floor=False):
    P=project(yaw); f=math.cos(math.radians(yaw)); dx,dy=P(x,z,0)
    # Two diagonal pairs: planted feet sweep rearward; raised feet swing
    # forward. Same physical leg identities in either facing direction.
    u=(t+(0 if x*z>0 else .5))%1
    travel=1-4*u if u<.5 else -1+4*(u-.5)
    lift=0 if u<.5 else math.sin(math.tau*(u-.5))*5*stride
    # Side-on appliances opt into one common floor plane; legacy art may
    # still retain the depth offset.
    floor=ground-3 if level_floor else ground-3+dy-max(P(a,b,0)[1] for a,b in mounts)
    return (cx+dx+travel*5*stride*f,floor-lift)


def telescoping_feet(c,p,yaw,t,origin,body,prop_form,*,mounts,ground,ink,rubber,rubber_l,metal_d,metal_l,
                     project=projection,level_floor=False,prop_support=False):
    P=project(yaw)
    near=max(P(x,z,0)[1] for x,z in mounts)
    for x,z in sorted(mounts,key=lambda v:depth((*v,0),yaw)):
        label=f'foot_{x}_{z}'; hip=body(P(x,z,-1))
        parked=body((P(x,z,0)[0],near+4)) if level_floor else body(P(x,z,4))
        foot=parked if prop_form else appliance_foot_goal(
            x,z,yaw,t,p.stride,origin[0],mounts=mounts,ground=ground,project=project,level_floor=level_floor)
        if p.dead:foot=mix(foot,parked,p.dead)
        if not prop_form:
            # Single telescoping stem: no two-link IK is needed. It rotates
            # and scales about its mount while the rubber foot stays level.
            v=sub(foot,hip); length=norm(v); a=math.degrees(math.atan2(-v[0],v[1]))
            with c.part(label+'_stem',key=('stem',),at=hip,degrees=a,scale_y=max(.1,length/12)):
                if not c.cached:
                    c.line([(0,0),(0,12)],ink,6.2);c.line([(0,0),(0,12)],metal_d,3.8)
                    c.line([(-1,1),(-1,11)],metal_l,.8)
        # Ordinary furniture feet retain their short physical mounts even
        # when the cabinet's far edge is above the shared sole plane.
        support=round(foot[1]-hip[1],2) if prop_form and level_floor and prop_support else 0
        with c.part(label,key=('rubber_foot',yaw,level_floor,support),at=foot):
            if not c.cached:
                if level_floor:
                    # The sole is on the side-scrolling floor plane, not a
                    # second, recessed isometric floor.
                    if support>2.4:
                        c.poly([(-2.5,-support),(2.5,-support),(2.9,-1.4),(-2.9,-1.4)],rubber,ink,.7)
                        c.line([(-1.6,-support+1),(-1.6,-2.4)],rubber_l,.7)
                    c.poly([(-3.3,-2.4),(3.3,-2.4),(4.5,.5),(4.5,2),(-4.5,2),(-4.5,.5)],rubber,ink,.9)
                    c.line([(-2.7,-1.6),(2.7,-1.6)],rubber_l,1.)
                else:
                    c.poly([P(-4,-3,-2),P(4,-3,-2),P(4,3,-2),P(-4,3,-2)],rubber_l,ink,.8)
                    c.poly([P(-4,3,-2),P(4,3,-2),P(5,3,2),P(-5,3,2)],rubber,ink,1.)
                    c.line([P(-3,3,0),P(3,3,0)],rubber_l,.75)

