"""Stack Overflow: an armored pill bug with a rolling corruption attack.

The nine shell sections follow a fixed-length chain. Seven pairs of legs
fold under their own plates. Warning copies and death fragments use local
part draws, not edits to the composite sprite.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys
import zlib

import numpy as np
from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._appliance_art import projection, depth
from ._clockwork_enemy_art import add, sub, rot, norm, smooth, track, phase, mix
from ._part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'stack_overflow'
FRAME_SIZE = (160, 128)
CX, GROUND = 80., 100
BODY_BOX = (52, 66, 109, GROUND+1)
SIDE_YAW = 16.
TURN_YAWS = (164., 145.5, 127., 108.5, 90., 71.5, 53., 34.5, 16.)
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 640, 320, 640
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVER_MS
SAMPLE_MS = 20
RUSH_PX = 160.
LINK = 8.5
PLATES = 9
BASE_ROWS = [('idle',8,125), ('walk',12,75), ('run',12,55),
             ('turnaround',9,45), ('notice',6,90),
             ('windup',WINDUP_MS//SAMPLE_MS,SAMPLE_MS),
             ('attack_side',MOVE_MS//SAMPLE_MS,SAMPLE_MS),
             ('hit',6,70), ('death',16,75), ('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run'}
INK = '#211d29'; DARK = '#302936'; SHELL = '#514858'; RIDGE = '#aa9aac'
MID = '#756579'; MAGENTA = '#a65391'; PINK = '#ce8fbb'; WHITE = '#f6d8ee'
CURL_RADIUS = LINK / (2*math.sin(math.pi/PLATES))
OUTER_RADIUS = CURL_RADIUS + 13.5
CLOSED_HALF_WIDTH = 20.0


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    curl: float = 0.
    spin: float = 0.
    charge: float = 0.
    overflow: float = 0.
    stacking: bool = False
    clock: float = 0.
    hit: float = 0.
    dead: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        u=ms/WINDUP_MS
        return Pose(curl=track(u,[(0,0),(.12,.05),(.59,1),(1,1)]),
                    charge=track(u,[(0,0),(.22,.19),(.60,.62),(.88,1),(1,1)]),stacking=True,clock=u)
    if ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        # A full turn over the authored rush. The actor owns translation.
        return Pose(curl=1.,spin=360*u,charge=1.,overflow=1.-u,clock=u)
    u=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(curl=1.-smooth((u-.12)/.78),spin=360.,charge=1.-smooth(u/.5),
                hit=.25*math.sin(math.pi*u))


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row in LOOPS:return Pose(gait=t,stride=0. if row=='idle' else .65 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(curl=.27*math.sin(math.pi*t),charge=.3*math.sin(math.pi*t))
    if row=='windup':return attack_pose(i*WINDUP_MS/n)
    if row=='attack_side':return attack_pose(i*MOVE_MS/n)
    if row=='hit':return Pose(curl=.42*math.sin(math.pi*t),hit=math.sin(math.pi*t))
    if row=='death':return Pose(curl=.85*smooth(t/.3),spin=35*smooth(t/.42),dead=t)
    if row=='death_idle':return Pose(curl=.85,spin=35.,dead=1.)
    raise ValueError(row)


def chain(p):
    """Tail-to-head rigid centers and tangents, in local x/down coordinates."""
    # The open body has a shallow arch. A full curl closes the ventral seam.
    d=3.2+36.8*p.curl
    pts=[(0.,0.)]
    for i in range(PLATES-1):
        a=(i+.5-(PLATES-1)/2)*d
        pts.append(add(pts[-1],rot((LINK,0.),a)))
    cx=(min(x for x,y in pts)+max(x for x,y in pts))/2
    cy=(min(y for x,y in pts)+max(y for x,y in pts))/2
    return tuple((rot((x-cx,y-cy),p.spin), (i-(PLATES-1)/2)*d+p.spin)
                 for i,(x,y) in enumerate(pts))


def local_geometry(p,yaw):
    P=projection(yaw)
    base=math.degrees(math.atan2(P(1,0,0)[1],P(1,0,0)[0]))
    out=[]
    origin=(CX,GROUND-18.-11*p.curl+1.2*math.sin(math.tau*p.gait)*(1-p.curl)*p.stride)
    # The scripted charge rotates the assembled projected rig as one rigid
    # object in screen space. Do not reproject each rotating link (which
    # distorted the circle and made neighboring plates slide over one another).
    roll=p.spin*(1 if math.cos(math.radians(yaw))>=0 else -1)
    for pt,a in chain(replace(p,spin=0.)):
        dx,dy=rot((1,0),a)
        v=P(dx,0,dy)
        ang=math.degrees(math.atan2(v[1],v[0]))-base
        center=add(origin,rot(P(pt[0],0,pt[1]),roll))
        out.append((center,ang+roll))
    return out


def dimensions(i):
    if i==0:return (5.1,8.,8.3)
    if i==8:return (6.8,10.5,9.8)
    return (5.8,14.5 if 2<=i<=6 else 11.8,14.5 if 2<=i<=6 else 11.5)


def plate_point(i,q,th,curl):
    """One physical shell surface, parameterized from dorsal rim to pleura.

    q is the longitudinal position across a plate; th wraps its cross section.
    During conglobation the lateral skirts close over the folded legs. The
    curled limit is a spherical wedge, with the same center and tangent as the
    fixed-length nine-link chain. Neighboring wedge edges meet at the seam.
    """
    rx,rz,ry=dimensions(i)
    sn,co=math.sin(th),math.cos(th)
    edge=1.-(.26 if i in (0,8) else .12)*abs(q)**3
    # Longer lateral skirts than the previous barrel profile. In the open
    # animal the pleura protect the hip while leaving the foot free to walk.
    y=sn*(ry if sn<0 else 5.2)
    z=rz*co*edge
    width=rx+(max(0.,-sn)*3.8-max(0.,sn)*1.4)*curl
    open_point=(q*width,z,y*edge)
    # In the curled limit the two side poles form the ventral closure. Keep
    # the dorsal arc curved, rather than drawing a radial fan of tube ends.
    if sn<=0:
        latitude=math.asin(co)
        radius=OUTER_RADIUS*math.cos(latitude)
        z=CLOSED_HALF_WIDTH*math.sin(latitude)
    else:
        radius=0.
        z=CLOSED_HALF_WIDTH*co
    # Tiny overlap at the intersegment seam is intentional.
    # Pleural plates sweep backward toward each pole; each neighboring
    # plate uses the same longitude offset so the curved seams still meet.
    longitude=q*math.radians(20.35) + math.radians(12.)*abs(co)**1.5
    closed_point=(radius*math.sin(longitude),z,CURL_RADIUS-radius*math.cos(longitude))
    blend=smooth((curl-.30)/.70)
    return mix(open_point,closed_point,blend)


def shell(c,i,yaw,curl,hot,bend,screen_bend):
    """Curved graphite armor with a smaller missing-texture inlay."""
    project=projection(yaw);a=math.radians(yaw);b=math.radians(bend)
    cb,sb=math.cos(b),math.sin(b)
    # Bend the actual material surface before projecting it. Undo the
    # screen angle inside this local raster because the part draw supplies
    # it again. The same plate can then rotate freely during the roll.
    def P(x,z,y):
        return rot(project(x*cb-y*sb,z,x*sb+y*cb),-screen_bend)
    view=(math.sin(a)*cb-.35*sb,math.cos(a),-math.sin(a)*sb-.35*cb)
    rx,rz,ry=dimensions(i)
    n=24
    # Six bands separate dark rolled lips, broad armor and checker inlay.
    rings=[[plate_point(i,q,math.tau*j/n,curl) for j in range(n)]
           for q in (-1.,-.81,-.38,0.,.38,.81,1.)]
    def normal(face):
        # Polygon area normal also handles triangular faces with coincident
        # vertices at a pole. A first-three-points cross product discarded
        # one ring at the closure and left a hole in the center of the ball.
        x=z=y=0.
        for (ax,az,ay),(bx,bz,by) in zip(face,face[1:]+face[:1]):
            x+=az*by-ay*bz; z+=ay*bx-ax*by; y+=ax*bz-az*bx
        return (x,z,y)
    def visible(face):return sum(x*y for x,y in zip(normal(face),view))>1e-6
    def dist(face):return sum(sum(x*y for x,y in zip(v,view)) for v in face)/len(face)
    def tinted(color,face):
        # Shared incident light across all plates, plus the inlaid material.
        nx,nz,ny=normal(face)
        den=math.sqrt(nx*nx+nz*nz+ny*ny)
        if den<1e-8:return color
        x,y=(nx*cb-ny*sb)/den,(nx*sb+ny*cb)/den
        z=nz/den
        light=max(0.,min(1.,.50+.50*(-.24*x+.52*z*(1 if math.cos(a)>=0 else -1)-.82*y)))
        # Preserve dark outlines and a restrained palette, avoid alternating
        # unrelated brightness on each segment of the closed shell.
        rgb=tuple(int(color[j:j+2],16) for j in (1,3,5))
        f=.73+.40*light
        return tuple(max(0,min(255,round(q*f+9*light))) for q in rgb)
    faces=[]
    for k,(left,right) in enumerate(zip(rings,rings[1:])):
        for j in range(n):
            m=(j+1)%n;face=[left[j],left[m],right[m],right[j]]
            if not visible(face):continue
            th=math.tau*(j+.5)/n;top=math.sin(th)
            col=MID if top<.20 else SHELL
            if k==0:col=SHELL
            if k==5:col=RIDGE
            # A restrained checker strip follows the dorsal curve. Keep the
            # skirt graphite so the rounded shell silhouette is readable.
            if 0<i<8 and k in (1,2,3,4) and -.985<top<-.22:
                if (i+(k-1)//2+j//3)%2==0:
                    col=(PINK if top<-.65 else MAGENTA) if hot<2 else PINK
                else:col=DARK if not hot else SHELL if hot==1 else MAGENTA
            if hot==2 and k==4 and -.86<top<-.70:col=WHITE
            faces.append((dist(face),face,tinted(col,face)))
    # The open end caps are physical surfaces; in the closed limit the
    # coincident pole geometry closes instead of painting a flat end disc.
    if curl<1.:
        for ring,reverse in ((rings[0],True),(rings[-1],False)):
            face=list(reversed(ring)) if reverse else ring
            if visible(face):faces.append((dist(face),face,DARK))
    for _,face,col in sorted(faces,key=lambda v:v[0]):c.poly([P(*v) for v in face],col,col,.40)
    # Beveled leading lip, thin rolled seam. No outline on internal facets.
    for k in (0,6):
        ring=rings[k]
        for j in range(n):
            m=(j+1)%n
            face=[rings[0][j],rings[0][m],rings[1][m],rings[1][j]] if k==0 else [rings[5][j],rings[5][m],rings[6][m],rings[6][j]]
            if visible(face):
                # Near the curled pole, the skirts meet in a broad solid
                # surface; do not pile nine dark outlines into one pixel.
                top=math.sin(math.tau*(j+.5)/n)
                if curl>.75 and top>-.27:continue
                if k==0 or curl<.6:c.line([P(*ring[j]),P(*ring[m])],INK,.65 if curl>.75 else .85)
    for j in range(n):
        m=(j+1)%n;face=[rings[4][j],rings[4][m],rings[5][m],rings[5][j]]
        top=math.sin(math.tau*(j+.5)/n)
        if visible(face) and top<(-.35 if curl>.75 else -.16):
            c.line([P(*rings[5][j]),P(*rings[5][m])],WHITE if hot==2 else RIDGE,.65)
    if curl<.65 and 0<i<8:
        for side in (-1,1):
            if side*math.cos(a)<-.25:continue
            # Epimeral side flange: a short bevel on the armor above the
            # hip, not an independent limb or an extra checker stripe.
            th=0.18 if side>0 else math.pi-.18
            edge=[P(*plate_point(i,q,th,curl)) for q in (-.78,-.40,0.,.4,.78)]
            c.line(edge,SHELL,.9)
    # Facial shield is distinct from the trunk, and the eyes disappear into
    # the protective seam when the head closes against the tail.
    if i==8 and curl<.8:
        k=1.-smooth(curl/.8)
        for side in (-1,1):
            if side*math.cos(a)<-.15:continue
            pts=[P(1.0,side*rz*.98,-5.4),P(5.5,side*rz*.77,-4.7),P(5.8,side*rz*.72,-.6),P(1.0,side*rz*.97,.15)]
            c.poly(pts,INK,None)
            c.line([P(1.7,side*rz*.99,-3.25),P(1.7+3.8*k,side*rz*(.99-.20*k),-2.7)],WHITE if hot else PINK,1.45)
            c.line([P(1.,side*rz,-5.4),P(5.5,side*rz*.80,-4.7)],RIDGE,.75)
        if math.sin(a)>.48 and curl<.45:
            # Eyes curve onto the front face, so the animal remains legible
            # during a head-on turn instead of becoming a stack of arcs.
            for side in (-1,1):
                if side*math.cos(a)<-.50:continue
                c.poly([P(rx+.12,side*rz*z,y) for z,y in ((.13,-5.4),(.49,-5.0),(.58,-2.2),(.22,-1.1))],INK,None)
                c.line([P(rx+.18,side*rz*.23,-3.6),P(rx+.18,side*rz*.45,-3.3)],WHITE if hot else PINK,1.2)
            c.line([P(rx+.1,0,-5.),P(rx+.1,0,1.0)],RIDGE,.75)


def leg_geometry(i,side,p,yaw,cs):
    center,a=cs[i];P=projection(yaw);_,rz,_=dimensions(i)
    root=add(center,rot(P(0,side*rz*.66,2.1),a))
    u=(p.gait+.15*i+(0 if side>0 else .5))%1
    stride=(1-4*u if u<.5 else -1+4*(u-.5))*5*p.stride
    lift=0. if u<.5 else math.sin(math.tau*(u-.5))*4.5*p.stride
    walk=add(center,P(-1.5+stride,side*(rz+3.8),11.-lift))
    tuck=add(root,rot(P(-2.0,side*.4,6.8),a))
    goal=mix(walk,tuck,smooth(p.curl/.72))
    bend=1. if math.cos(math.radians(yaw))>=0 else -1.
    if abs(math.cos(math.radians(yaw)))<.2:bend=-side
    mid,tip=two_bone_ik_points(root,goal,6.,7.,bend=bend,fold_margin=.1,extension_margin=.1)
    return root,mid,tip


def limb(c,name,root,end,length,upper,far):
    dx,dy=sub(end,root);ang=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=('limb',upper,far),at=root,degrees=ang,scale_y=norm((dx,dy))/length):
        if not c.cached:
            color=DARK if far else SHELL
            if upper:c.disk((0,0),1.7,color,INK,.6)
            c.poly([(-1.6,0),(-1.35,length*.54),(-.85,length*.83),(-.7,length),(1.1,length),(1.2,length*.55),(1.6,0)],color,INK,.65)
            c.line([(-.4,1),(-.35,length-1)],MID if far else RIDGE,.7)
            if upper:c.disk((0,length),1.25,color,INK,.6)
            else:c.poly([(-.7,length-1.4),(-1.65,length-.1),(-1.25,length+.6),(1.0,length+.35),(1.1,length-1.)],color,INK,.55)


def draw_leg(c,i,side,p,yaw,cs,far):
    a,b,d=leg_geometry(i,side,p,yaw,cs);name=f'leg_{i}_{side:+d}'
    limb(c,name+'_upper',a,b,6.,True,far);limb(c,name+'_lower',b,d,7.,False,far)


def antenna(c,side,p,yaw,cs,far):
    center,a=cs[-1];P=projection(yaw)
    root=add(center,rot(P(4.2,side*6.4,-2),a))
    # Fold the feeler under the head before the plates lock shut.
    wave=math.sin(math.tau*p.gait+side*.6)*(1-p.curl)*1.2
    d=P(6.-7*p.curl,side*2.,-6.+8*p.curl+wave)
    e=P(6.-8*p.curl,side*2.7,-2.+5*p.curl+wave*.65)
    mid=add(root,rot(d,a));tip=add(mid,rot(e,a))
    for k,(x,y,L) in enumerate(((root,mid,8.),(mid,tip,6.))):
        v=sub(y,x);angle=math.degrees(math.atan2(-v[0],v[1]))
        if norm(v)<.1:continue
        with c.part(f'antenna_{side:+d}_{k}',key=('antenna',k,far),at=x,degrees=angle,scale_y=norm(v)/L):
            if not c.cached:
                c.line([(0,0),(0,L)],INK,2.1 if not k else 1.5)
                c.line([(0,.6),(0,L-.3)],MID if far else RIDGE,.8)


def ground_parts(c):
    """Set the support point before drawing warning copies or fragments."""
    bottom=-math.inf;top=math.inf
    for _,im,pivot,at,deg,sy in c.ops:
        yy,xx=np.nonzero(np.asarray(im.getchannel('A'))>=32)
        if len(yy):
            r=math.radians(deg)
            support=(xx-pivot[0])*math.sin(r)+(yy-pivot[1])*sy*math.cos(r)
            bottom=max(bottom,at[1]+float(support.max())+1)
            top=min(top,at[1]+float(support.min()))
    if bottom>-math.inf:
        dy=round((GROUND+1)*c.s-bottom)
        c.ops=[(n,im,pv,(at[0],at[1]+dy),a,sy) for n,im,pv,at,a,sy in c.ops]
        return (top+dy)/c.s
    return GROUND-52


def stack_layout(p,yaw,top):
    """Grow physical-looking data frames; the failed top push spills them.

    At release the same four tracks depart from their charge positions. The
    first strike frame does not teleport the warning stack behind the shell.
    All fragments remain cosmetic; the actor owns the world-space rush.
    """
    f=1 if math.cos(math.radians(yaw))>=0 else -1
    if not (p.overflow or p.stacking and p.charge>.15 and p.curl>.45):return
    u=1-p.overflow if p.overflow else 0.
    count=4 if p.overflow else min(4,int(p.charge*5))
    for i in range(count):
        base_x=CX+f*(i%2)*1.7
        base_y=top-5.5-8.2*i
        # The last write cannot settle: it tips and pulses as the overflow
        # approaches. Lower entries remain aligned like real stack frames.
        full=count==4
        warn=smooth((p.clock-.80)/.20) if p.stacking else 1.
        tilt=f*(10*warn if i==3 else 0.)
        base_x+=f*(2.8*warn if i==3 else 0.)
        if p.overflow:
            v=smooth(u*(1.1+.15*i))
            if u>.57+.10*i:continue
            x=base_x-f*v*(32+6*i)
            y=base_y-v*(5+2*i)+v*v*(27+4*i)
            angle=tilt+f*v*(-50+32*i)
            fragment=u>.18+.035*i
        else:
            x,y,angle=base_x,base_y,tilt
            fragment=False
        yield i,(x,y),angle,full,fragment


def stack_copies(c,p,yaw,top):
    for i,at,angle,full,fragment in stack_layout(p,yaw,top):
        with c.part(f'overflow_{i}',key=('word',i%2,full,fragment),at=at,degrees=angle):
            if not c.cached:memory_word(c,i%2,full,fragment=fragment)


def memory_word(c,parity,full,fragment=False):
    # Beveled stack frame with a dark housing, a lit top rim and four bytes.
    width=8. if fragment else 13.5
    c.poly([(-width,-2.5),(-width+2.5,-4),(width-1.6,-4),(width+1,-1.7),
            (width-1,3),(-width+1,3)],DARK,INK,.85)
    c.poly([(-width+2.5,-4),(width-1.6,-4),(width+1,-1.7),(-width,-2.5)],MID,None)
    for i in range(2 if fragment else 4):
        x=(-4 if fragment else -9.5)+5.2*i
        col=WHITE if full and (i+parity)%2==0 else PINK if (i+parity)%2==0 else MAGENTA
        c.poly([(x,-1.7),(x+3.8,-1.7),(x+3.8,1.7),(x,1.7)],col,None)
        c.line([(x,-1.7),(x+3.8,-1.7)],RIDGE,.5)
    if fragment:c.poly([(width+2,1),(width+4,1),(width+4,3),(width+2,3)],PINK,None)


def dissolve_parts(c,t):
    """Drop stable pixel tiles from each part. The recorded draws are authoritative."""
    if t<.13:return
    if t>=.98:c.ops=[];return
    out=[];s=c.s;tile=3*s;pad=5*s
    for name,im,pivot,at,angle,sy in c.ops:
        delay=0. if name.startswith(('antenna','leg')) else .08
        u=smooth((t-.13-delay)/(.90-.13-delay))
        if u>=.995:continue
        if u<=0:out.append(('fragment_'+name,im,pivot,at,angle,sy));continue
        seed=zlib.crc32(name.encode());dst=Image.new('RGBA',(im.width+2*pad,im.height+2*pad))
        for y in range(0,im.height,tile):
            for x in range(0,im.width,tile):
                rank=((seed+73*(x//tile)+157*(y//tile)+19*(x//tile)*(y//tile))%997)/997
                if rank<u:continue
                patch=im.crop((x,y,min(x+tile,im.width),min(y+tile,im.height)))
                if patch.getchannel('A').getbbox() is None:continue
                dx=round(u*pad*((seed+x*31+y*17)%5-2)/2)
                dst.alpha_composite(patch,(x+pad+dx,y+pad))
        if dst.getchannel('A').getbbox() is not None:
            out.append(('fragment_'+name,dst,(pivot[0]+pad,pivot[1]+pad),(at[0],at[1]+round(14*s*u*u)),angle,sy))
    c.ops=out


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True);cs=local_geometry(p,yaw)
    far=-1 if math.cos(math.radians(yaw))>=0 else 1;near=-far
    # Hide folded legs and feelers behind the armored shell, not in a new atlas.
    unspun=chain(replace(p,spin=0.))
    order=sorted(range(PLATES),key=lambda i:depth((unspun[i][0][0],0.,0.),yaw))
    for i in order:
        if 0<i<8:draw_leg(c,i,far,p,yaw,cs,True)
    antenna(c,far,p,yaw,cs,True)
    if p.curl>.60:
        for i in order:
            if 0<i<8:draw_leg(c,i,near,p,yaw,cs,False)
        antenna(c,near,p,yaw,cs,False)
    for i in order:
        center,a=cs[i];cur=round(p.curl*10)/10
        hot=2 if p.charge>.85 and (i%3==int(p.clock*12)%3 or p.overflow) else 1 if p.charge>.35 or p.hit>.6 else 0
        name=f'plate_{i}'
        # Curl variants keep a finite reusable atlas. The angle is derived
        # from that same variant, so neither lighting nor local projection
        # includes the continuously varying roll itself.
        bend=(i-(PLATES-1)/2)*(3.2+36.8*cur)
        P=projection(yaw)
        base=math.degrees(math.atan2(P(1,0,0)[1],P(1,0,0)[0]))
        dx,dy=rot((1,0),bend); v=P(dx,0,dy)
        screen_bend=math.degrees(math.atan2(v[1],v[0]))-base
        with c.part(name,key=('plate',i,yaw,cur,hot),at=center,degrees=a):
            if not c.cached:shell(c,i,yaw,cur,hot,bend,screen_bend)
    if p.curl<=.60:
        for i in order:
            if 0<i<8:draw_leg(c,i,near,p,yaw,cs,False)
        antenna(c,near,p,yaw,cs,False)
    top=ground_parts(c)
    if p.dead:dissolve_parts(c,p.dead)
    else:stack_copies(c,p,yaw,top)
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Stack Overflow','Multileg','Standard','Medium','Walk',
    ['bug','pill_bug','glitch'],'An armored pill bug. It curls up and stacks duplicate shell data before a rolling charge.')
ACTOR_METADATA['tags']=['enemy','automaton','bug','pill_bug']
ACTOR_METADATA['actions']={'default_preset':'stack_overflow_roll'}
for semantic,row in [('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']=[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'stack_overflow.roll'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'stack_overflow.roll'}]
TRACK_PARENTS={f'plate_{i}':f'plate_{i-1}' for i in range(1,PLATES)}
for side in (-1,1):
    for i in range(1,8):
        n=f'leg_{i}_{side:+d}';TRACK_PARENTS[n+'_upper']=f'plate_{i}';TRACK_PARENTS[n+'_lower']=n+'_upper'
    n=f'antenna_{side:+d}_';TRACK_PARENTS[n+'0']='plate_8';TRACK_PARENTS[n+'1']=n+'0'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    # One list for the recording and the publish: the part flipbook refuses
    # tween rows the sheet's recording did not share parts for.
    tween_rows=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,tween_rows=tween_rows,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=tween_rows,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
