"""Riffle: a low, radially organized, soft-bodied alien.

Three sensory sails carry distributed eyes; there is no separate head. Six
muscular feet propel the body in a staggered contact wave. Sails, feet and
limb segments are independently published parts. The animation describes a
flat-ground gait; traversal and damage remain the game's responsibility.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, yaw_camera, frame_phase, smoothstep, two_bone_ik_spatial, rotate_point
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'riffle_alien'
FRAME_SIZE = (248, 220)
CX, GROUND = 124., 203.
# The open bottom edge of BODY_BOX is the platform surface.
# Its inclusive feet anchor is GROUND - 1, as in body_metrics_for_box.
BODY_BOX = (45, 38, 203, int(GROUND))
YAW = 57.
BASE_ROWS = [('idle', 8, 170), ('walk', 12, 110), ('run', 12, 73),
             ('turnaround', 7, 100), ('talk', 12, 108), ('notice', 5, 125),
             ('windup', 6, 108), ('attack_side', 9, 92), ('guard', 6, 108),
             ('hit', 5, 112), ('death', 10, 120), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS if r != 'turnaround']
LOOPS = {'idle', 'walk', 'run', 'talk'}
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS]
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_riffle_alien', 'display_name': 'Riffle'},
    'body': {'body_plan': 'Multileg', 'body_kind': 'LowProfile', 'mass_class': 'Medium',
             'locomotion_hint': 'Walk', 'traits': ['alien', 'soft_body', 'six_footed', 'sensory_sails']},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'talk', 'frame': 0}},
    'tags': ['alien', 'townsfolk'],
    'authoring_description': ('A radial, soft-bodied alien with three independently bending '
        'sensory sails. Its distributed eyes look in different directions; six muscular '
        'paddle feet propel it in a staggered ripple. The mouth and grasping lobes '
        'are at the front edge of the mantle. Its biology, not armor, produces the folds.'),
    'animation_bindings': {k: {'animation': v, 'events': []} for k,v in (
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'), ('dialogue.talk','talk'),
        ('interaction.talk','talk'), ('combat.notice','notice'), ('combat.windup','windup'),
        ('action.melee.primary','attack_side'), ('combat.hurt','hit'), ('combat.death','death'))},
}

INK = '#282336'
DEEP = '#39304e'
VIOLET = '#534269'
BLUE = '#7789a9'
SLATE = '#a2b8c2'
PALE = '#d2ded4'
BURGUNDY = '#713d59'
FLESH = '#c86e83'
ROSE = '#eca197'
BLUSH = '#f3c3af'
GOLD = '#d4b960'
LIME = '#ebedaa'
CREAM = '#fff0c8'
DARK_EYE = '#26233e'


def mix(a, b, t):
    t = max(0., min(1., t))
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


def shape(c, pts, fill, edge=INK, width=1.2):
    c.spline_polygon(pts, fill, edge, width, steps=6)


def line(c, pts, fill, width=1.):
    c.spline_line(pts, fill, width, steps=5)


def eye(c, q, rx, ry, angle=0., far=False):
    # Recessed almond-shaped wet sensory organ, with a separate iris and
    # pupil. All highlights are in the organ raster, not a detached light.
    def Q(x,y):return add(q,rotate_point((x,y),angle))
    shape(c,[Q(-rx-1.9,0),Q(-rx*.58,-ry-1.4),Q(0,-ry-1.7),
             Q(rx*.65,-ry),Q(rx+1.5,0),Q(rx*.55,ry+1.1),Q(0,ry+1.8),
             Q(-rx*.63,ry)],BURGUNDY if not far else DEEP,INK,.9)
    c.oval(q,rx,ry,DARK_EYE,INK,.6,angle)
    c.oval(Q(.32,-.05),rx*.78,ry*.88,GOLD if not far else mix(GOLD,VIOLET,.24),None,angle=angle)
    c.oval(Q(.50,.10),rx*.42,ry*.82,'#31243b',None,angle=angle)
    c.oval(Q(-rx*.30,-ry*.33),max(.55,rx*.23),max(.48,ry*.26),CREAM,None)
    line(c,[Q(-rx*.61,ry*.41),Q(-rx*.2,ry*.73),Q(rx*.23,ry*.68)],LIME,.7)


def body_point(theta, r, underside=False):
    # A broad, scalloped mantle. The front is slightly fuller than the rear.
    lobes = 1 + .072*math.cos(6*theta+.3) + .035*math.sin(3*theta)
    x = 38*r*lobes*math.cos(theta)
    z = 44*r*lobes*math.sin(theta)
    y = (22 if underside else -26)*(max(0.,1-r*r)**.58) + (5 if underside else 0)
    y += r*r*(2.3*math.sin(3*theta)+1.2*math.cos(6*theta))
    return x,y,z


def body_art(c,yaw):
    P,D=yaw_camera(yaw,0,depth_to_y=.20)
    angles=[math.tau*i/72 for i in range(72)]
    def Q(t,r=1.,bottom=False):return P(body_point(t,r,bottom))
    # The low muscular underside and rim are a solid volume, not a flat disk.
    lower=[Q(t,.9,True) for t in angles]
    outline=[Q(t) for t in angles]
    c.poly(lower,BURGUNDY,INK,1.7)
    for i,t in sorted(enumerate(angles),key=lambda v:D(body_point(v[1],1))):
        u=angles[(i+1)%len(angles)]
        if D(body_point(t,1))<0:continue
        col=mix(DEEP,FLESH,.37+.17*math.sin(t))
        c.poly([Q(t),Q(u),Q(u,.9,True),Q(t,.9,True)],col,None)
    c.poly(outline,VIOLET,INK,1.6)
    # Curved skin, cool shading and warmer ridges. No plate seams or metal.
    bands=(1.,.91,.74,.52,.29,0.)
    for j,(a,b) in enumerate(zip(bands,bands[1:])):
        for i,t in sorted(enumerate(angles),key=lambda v:D(body_point(v[1],a))):
            u=angles[(i+1)%len(angles)];m=t+math.pi/72
            lum=.35+.22*math.cos(m+2.1)+.33*(1-a)
            color=mix(VIOLET,SLATE,lum)
            if a>.85:color=mix(color,FLESH,.29)
            if a<.29:color=mix(color,PALE,.15)
            c.poly([Q(t,a),Q(u,a),Q(u,b),Q(t,b)],color,None)
    # Six organic grooves run from the locomotor roots to the crown.
    for k in range(6):
        t=k*math.tau/6+.12
        arc=[Q(t+.15*math.sin(r*4),r) for r in (.28,.43,.59,.75,.91,.99)]
        line(c,arc,VIOLET,1.25)
        line(c,[Q(t+.035+.15*math.sin(r*4),r) for r in (.39,.56,.73,.87)],PALE,.65)
        # Small chromatophore spots, clustered rather than machine-like rivets.
        for j in range(5):
            a=t+.17+.065*math.sin(j*2.1);r=.64+j*.059
            q=Q(a,r);c.oval(q,1.4-.095*j,.75,mix(LIME,SLATE,.22),None)
        if D(body_point(t,1))>0:
            line(c,[Q(t+u,.95) for u in (-.21,-.1,0,.1,.21)],BLUSH,.95)
    # Subdermal lateral gills on the near edge. Their narrow lobes read
    # as flexible tissue, without the hard perimeter of a saucer.
    for k in range(12):
        t=k*math.tau/12
        if D(body_point(t,1))<7:continue
        q=Q(t,.99);r=Q(t,.9,True)
        x,y=q;dx,dy=sub(r,q)
        line(c,[(x,y+2),(x+dx*.46-2,y+dy*.52),(r[0]-1,r[1]-2)],DEEP,1.1)
        line(c,[(x+1.3,y+3),(x+dx*.46-.4,y+dy*.52),(r[0]+.5,r[1]-2)],ROSE,.65)
    c.poly(outline,None,INK,.85)


@dataclass(frozen=True)
class Sail:
    theta: float
    height: float
    width: float
    radius: float
    sweep: float


# The three ocular organs are radial, not a bilateral face with spare eyes.
SAILS=(Sail(.5*math.pi,59,26,23,10),
       Sail(.5*math.pi+math.tau/3,70,23,23,18),
       Sail(.5*math.pi+2*math.tau/3,51,29,25,16))


def sail_art(c,k,yaw):
    s=SAILS[k];P,D=yaw_camera(yaw,0,depth_to_y=.20)
    radial=(math.cos(s.theta),0.,math.sin(s.theta))
    tangent=(-math.sin(s.theta),0.,math.cos(s.theta))
    far=D(radial)<0
    # A broad curved biological fin in a radial plane. u is across the
    # membrane, h is up. A twist and bow keep it from reading as a flat decal.
    def Q(u,h):
        bow=max(0.,h/s.height)**1.6*s.sweep + 5*(1-(u/s.width)**2)*(h/s.height)
        return P((tangent[0]*u+radial[0]*bow,-h,tangent[2]*u+radial[2]*bow))
    W,H=s.width,s.height
    rim=[(-.24*W,0),(-.61*W,.22*H),(-.92*W,.49*H),(-.95*W,.72*H),
         (-.69*W,.88*H),(-.48*W,.80*H),(-.26*W,.99*H),(.02*W,.91*H),
         (.27*W,1.04*H),(.49*W,.86*H),(.75*W,.94*H),(.92*W,.69*H),
         (.78*W,.45*H),(.52*W,.23*H),(.22*W,0)]
    pts=[Q(u,h) for u,h in rim]
    base=mix(BURGUNDY,(FLESH,ROSE,'#cf8696')[k],.58 if far else .88)
    shape(c,pts,base,INK,1.6)
    # Each rib is a raised fleshy fold. Their shaded edges converge at the
    # root and the scalloped rim holds the distributed ocular organs.
    for j,(u,h) in enumerate(((-.78,.71),(-.45,.83),(-.13,.92),(.23,.96),(.61,.84),(.83,.69))):
        v=u*W;y=h*H;side=-1 if u<0 else 1
        patch=[Q(v*.12,0),Q(v*.49,y*.31),Q(v*.81,y*.65),Q(v,y),
               Q(v-side*W*.14,y*.96),Q(v*.61,y*.64),Q(v*.25,y*.26)]
        col=mix(base,BLUSH,.60 if j%2==0 else .44)
        if far:col=mix(col,VIOLET,.22)
        shape(c,patch,col,None,0)
        line(c,[Q(v*.13,3),Q(v*.45,y*.36),Q(v*.79,y*.72),Q(v,y-2)],BURGUNDY,.85)
        line(c,[Q(v*.13+1,4),Q(v*.42+1,y*.34),Q(v*.76+1,y*.69)],BLUSH,.7)
    # Dark rim tissue and pale lip, outlining each separate scallop.
    line(c,[Q(u*.96,h*.97) for u,h in rim[2:13]],BURGUNDY,2.5)
    line(c,[Q(u*.92,h*.943) for u,h in rim[2:13]],GOLD,.85)
    # Three eyes per sail. Project both the width and position of their
    # local plane; a foreshortened sail shows narrow eyes rather than a new face.
    across=abs(P(tangent)[0]); rx=max(1.5,5.6*across)
    for j,(u,h) in enumerate(((-.49,.70),(-.02,.83),(.55,.72))):
        q=Q(u*W,h*H)
        eye(c,q,rx*(1.12 if j==1 else .88),4.6 if j==1 else 3.9,angle=9*u,far=far)
        # Dotted sensory tissue trailing the eye down the rib.
        for d in range(3):
            q=Q(u*W*(.92-.12*d),(h-.12-.10*d)*H)
            c.oval(q,max(.55,1.4*across),1.0,LIME if not far else GOLD,None)
    # Fleshy neck at the base, overlapping the mantle when posed.
    shape(c,[Q(-.26*W,-4),Q(-.28*W,4),Q(-.20*W,11),Q(0,16),
             Q(.19*W,11),Q(.28*W,4),Q(.26*W,-4)],mix(VIOLET,base,.43),INK,.85)
    shape(c,[Q(-.16*W,-3),Q(-.17*W,5),Q(-.09*W,11),Q(0,12),
             Q(.08*W,7),Q(.10*W,-3)],mix(base,SLATE,.35),None,0)
    for h in (0,5):
        line(c,[Q(-.19*W,h),Q(0,h+2),Q(.18*W,h)],BURGUNDY,.8)


def limb_art(c,section,far):
    # Fleshy lobes, with no circular mechanical joints. The upper part has
    # a broad root and tapers; the second has a soft, flexible ankle.
    L=26.;w=10.4 if section==0 else 7.2
    # The distal ankle overlaps the pad without protruding through its sole.
    end=3. if section==0 else .8
    bulb=5. if section==0 else 1.6
    color=mix(VIOLET,BLUE,.31 if far else .68)
    outline=[(-w*.50,-5),(-w*.94,1),(-w,8),(-w*.79,17),(-w*.47,L+end),
             (w*.47,L+end),(w*.68,18),(w*.83,8),(w*.71,0),(w*.43,-5)]
    shape(c,outline,color,INK,1.3)
    shape(c,[(-w*.65,0),(-w*.76,7),(-w*.47,16),(-w*.18,L-1),
             (w*.18,L-1),(w*.32,15),(w*.41,6),(w*.13,-2)],mix(color,SLATE,.72),None,0)
    shape(c,[(w*.39,1),(w*.65,9),(w*.44,18),(w*.24,L+1),(-w*.12,L+1),
             (w*.06,17),(w*.22,8)],mix(color,BURGUNDY,.53),None,0)
    # Tiny folded ridges where the skin bends, with one bright longitudinal
    # highlight running through the muscular belly.
    line(c,[(-w*.43,2),(-w*.54,8),(-w*.36,15),(-w*.2,20)],PALE,1.0)
    for y in (9.,17.,22.):
        line(c,[(-w*.70,y),(-w*.30,y+1.8),(w*.18,y+1.3),(w*.53,y-.7)],VIOLET,.85)
        line(c,[(-w*.46,y+2.2),(-w*.12,y+3.1),(w*.17,y+2)],SLATE,.7)
    shape(c,[(-w*.48,L-2),(-w*.47,L+end),(0,L+bulb),(w*.48,L+end),(w*.47,L-2),(0,L+.5)],
          mix(BURGUNDY,FLESH,.45 if far else .75),INK,.65)
    line(c,[(-w*.26,L),(0,L+end),(w*.23,L)],ROSE,.8)


def pad_art(c,yaw,theta,far):
    P,_=yaw_camera(yaw,0,depth_to_y=.12)
    radial=(math.cos(theta),0.,math.sin(theta));tan=(-radial[2],0.,radial[0])
    def Q(u,v,h=0):return P((tan[0]*u+radial[0]*v,-h,tan[2]*u+radial[2]*v))
    # Thick, three-lobed adhesive foot. This is a volume with rounded
    # knuckles and grooves rather than a flat contact marker.
    points=[(-5,-6),(-10,-2),(-13,9),(-10,17),(-5,16),(-2,19),
            (4,19),(7,15),(12,15),(14,8),(9,-1),(5,-7)]
    # Join the lower contour to the upper one. With this shallow camera,
    # drawing two unconnected contours would leave a floating dark sliver
    # beneath the foot. The sidewall is part of the living pad, not a shadow.
    from ...core.curves import catmull_rom_path
    # Keep the sole horizontal in screen space even though the upper
    # surface still shows a little depth. All six pads contact one 2D floor.
    footprint=catmull_rom_path([Q(u,v,0) for u,v in points],steps=6)
    lo=min(x for x,_ in footprint);hi=max(x for x,_ in footprint)
    mid=(lo+hi)/2
    # Round the outer edges but keep a broad, level adhesive contact patch.
    lower=[(x,5.-2.0*max(0.,(abs(x-mid)/(max(.01,(hi-lo)/2))-.7)/.3)**2)
           for x,_ in footprint]
    upper=catmull_rom_path([Q(u*.95,v,3.8) for u,v in points],steps=6)
    for i in range(len(lower)):
        j=(i+1)%len(lower)
        c.poly([lower[i],lower[j],upper[j],upper[i]],
               mix(BURGUNDY,FLESH,.32 if far else .55),None)
    c.poly(lower,None,INK,.85)
    c.poly(upper,mix(FLESH,DEEP,.28 if far else .05),INK,.9)
    for u in (-7.,0.,7.):
        shape(c,[Q(u*.32,-3,4.8),Q(u-3,4,6.1),Q(u-3.7,11,5.5),
                 Q(u,15,4.4),Q(u+3.5,10,5.2),Q(u+3,4,6.0)],
              mix(ROSE,VIOLET,.33 if far else .08),BURGUNDY,.55)
        line(c,[Q(u*.45,0,6.3),Q(u*.83,5,6.9),Q(u,10,6.0)],BLUSH,.95)
        c.oval(Q(u,13,5.3),1.2,.8,LIME if not far else GOLD,None)
    line(c,[Q(-8,1,4.8),Q(-4,0,5.9),Q(1,1,6.2),Q(7,2,5.5)],BLUSH,.9)


def mouth_art(c,yaw,gape):
    P,D=yaw_camera(yaw,0,depth_to_y=.20)
    # Located on the leading face of the mantle, not on a sensory sail.
    width=max(.27,abs(math.cos(math.radians(yaw))))
    def Q(u,v,z=0):return P((u,v,z))
    open_h=2.0+4*gape
    contour=[Q(-13,-1,0),Q(-8,-5,1),Q(2,-6,2),Q(12,-2,0),
             Q(12,4+open_h,0),Q(0,6+open_h,2),Q(-12,4,0)]
    shape(c,contour,BURGUNDY,INK,1.15)
    shape(c,[Q(-10,1,1.5),Q(-4,-1,2),Q(7,0,2),Q(10,3+open_h,1),
             Q(0,4+open_h,3),Q(-8,3,1)],DEEP,INK,.7)
    line(c,[Q(-11,-1,1.8),Q(-4,-3,2),Q(5,-3,2),Q(11,0,1)],BLUSH,1.4)
    for x in (-6,-1,4):
        q=Q(x,2,2);c.oval(q,max(.8,1.55*width),1.5,ROSE,None)



def palp_art(c,section,far):
    """Two small sensory/grasping lobes alongside the vocal opening."""
    L=15. if section==0 else 12.
    w=3.8 if section==0 else 2.7
    col=mix(FLESH,VIOLET,.48 if far else .15)
    shape(c,[(-w,-2),(-w*1.12,4),(-w*.81,L*.64),(-w*.54,L+1.2),
             (w*.55,L+1.2),(w*.72,L*.62),(w*.84,3),(w,-2)],col,INK,.85)
    line(c,[(-w*.50,1),(-w*.63,5),(-w*.36,L*.78)],BLUSH,.95)
    line(c,[(w*.51,4),(w*.30,L*.68),(w*.32,L)],BURGUNDY,.8)
    if section==1:
        # Two curled lips on the tip, capable of gripping very small things.
        for side in (-1,1):
            shape(c,[(side*.3,L-2),(side*3.6,L-.5),(side*4.0,L+4),
                     (side*2.2,L+7),(side*.6,L+4),(side*1.2,L+1)],
                  mix(ROSE,LIME,.42),BURGUNDY,.7)
        c.oval((0,L-1),1.3,1.8,DEEP,None)


@dataclass(frozen=True)
class Pose:
    phase: float=0.
    stride: float=0.
    lift: float=0.
    bob: float=0.
    lean: float=0.
    flare: float=0.
    fold: float=0.
    gape: float=0.
    reach: float=0.
    collapse: float=0.


def pose(row,t):
    a=math.tau*t
    if row=='idle':return Pose(t,bob=1.2*math.sin(a),flare=.08*math.sin(a))
    if row=='walk':return Pose(t,stride=13.,lift=9.,bob=1.6*math.sin(3*a),lean=3.,flare=.1*math.sin(a))
    if row=='run':return Pose(t,stride=20.,lift=13.,bob=2.5*math.sin(3*a),lean=8.,flare=.13*math.sin(a))
    if row=='talk':return Pose(t,bob=1.1*math.sin(a),flare=.28+.19*math.sin(a),gape=.5+.45*math.sin(3*a))
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(t,bob=-3*k,lean=-6*k,flare=.6*k,gape=.4*k)
    if row=='windup':
        k=smoothstep(t);return Pose(t,bob=8*k,lean=-13*k,fold=.65*k,gape=.25*k,reach=-k)
    if row=='attack_side':
        pre=1-smoothstep(t/.25);k=smoothstep(t/.25)*(1-smoothstep((t-.52)/.48))
        return Pose(t,bob=8*pre-6*k,lean=-13*pre+15*k,flare=.55*k,fold=.65*pre,
                    gape=.25*pre+.8*k,reach=-pre+1.25*k)
    if row=='guard':
        k=smoothstep(t/.7);return Pose(t,bob=9*k,fold=.9*k,lean=-4*k)
    if row=='hit':
        k=1-smoothstep(t);return Pose(t,bob=5*k,lean=-15*k,flare=.6*k,gape=.7*k)
    if row in ('death','death_idle'):
        k=smoothstep(t) if row=='death' else 1.;return Pose(t,bob=29*k,fold=k,lean=18*k,gape=.65*k,collapse=k)
    return Pose(t)


# Physical left and right legs have permanent identities; yaw changes only
# their projection and paint order. Six separate phase offsets form a wave.
LEGS=tuple((f'{side}_{i}',sign,i,z,phase) for side,sign,phases in (
    ('left',-1,(0.,1/3,2/3)),('right',1,(.5,5/6,1/6)))
    for i,(z,phase) in enumerate(zip((25.,0.,-25.),phases)))


@lru_cache(maxsize=None)
def pad_floor_offset(name,yaw,theta,far):
    """Visible sole edge relative to its ankle, measured from the actual part."""
    scene=PartScene(sys.modules[__name__],subpixel=True)
    with scene.part('pad',key=('pad',name,round(yaw,5),far),at=(0.,0.)):
        if not scene.cached:pad_art(scene,yaw,theta,far)
    return (scene.visible_y_bounds()[1]+1)/scene.s


# The visual body remains spatial, but the contact goals are defined in the
# platform plane. A leg's invisible camera depth is free to accommodate the
# projected target, so the spatial IK can preserve the bone lengths.
LEG_LENGTHS=(34.,36.)
DEPTH_TO_Y=.20


@dataclass(frozen=True)
class LegPose:
    depth: float
    name: str
    hip: tuple[float,float,float]
    joint: tuple[float,float,float]
    tip: tuple[float,float,float]
    goal: tuple[float,float]
    theta: float
    lift: float


def body_center(p,yaw):
    return (CX+math.sin(math.radians(yaw))*8*p.reach,GROUND-62+p.bob)


def leg_poses(p,yaw):
    P,D=yaw_camera(yaw,0,depth_to_y=DEPTH_TO_Y)
    rad=math.radians(yaw);face=math.sin(rad);center=body_center(p,yaw)
    def unproject(x,y,depth):
        return (x*math.cos(rad)-depth*math.sin(rad),
                y-DEPTH_TO_Y*depth,x*math.sin(rad)+depth*math.cos(rad))
    legs=[]
    for name,sign,i,z,offset in LEGS:
        socket=(sign*(25 if i==1 else 22),10.,z*.84)
        x,y=P(socket)
        hip=unproject(*rotate_point((x,y*(1-.23*p.collapse)),p.lean*face),D(socket))
        travel,lift,_=sample_step(p.phase+offset,0.,p.stride,p.lift,stance=.69)
        if not p.stride:travel=lift=0.
        strike=p.reach if i==0 else 0.
        lift+=10*max(0.,strike)
        # Feet can spread and overlap in x, but depth never moves a support
        # foot vertically. A swing foot is the only reason for clearance.
        lateral=sign*(45+3*(i==1)+8*p.collapse)
        forward=z*1.55+travel+10*strike-8*p.reach+6*p.collapse*(i-1)
        theta=math.atan2((.75,0.,-.75)[i],sign)
        depth=D(socket)
        sole=pad_floor_offset(name,yaw,theta,depth<0)
        nominal=(lateral,0.,forward)
        gx=P(nominal)[0];gy=GROUND-sole-lift-center[1]
        goal=add(center,(gx,gy))
        # Preserve the projected goal and choose the closest reachable depth
        # to the nominal radial foot. In camera coordinates the distance
        # squared is dx^2+(dy-k*dd)^2+dd^2, where dd is the depth difference.
        # Its minimum occurs at dd=k*dy/(1+k^2). Restrict dd to the reach
        # interval around that minimum, leaving a little flex in the knee.
        hx,hy=P(hip);dx,dy=gx-hx,gy-hy;k=DEPTH_TO_Y
        a=1+k*k;closest=k*dy/a
        reach=sum(LEG_LENGTHS)-.4
        radius=math.sqrt(max(0.,(reach*reach-dx*dx-dy*dy/a)/a))
        dd=max(closest-radius,min(closest+radius,D(nominal)-D(hip)))
        target=unproject(gx,gy,D(hip)+dd)
        joint,tip=two_bone_ik_spatial(hip,target,*LEG_LENGTHS,
                                     (sign*.78,-1.,.12 if i==0 else -.14))
        legs.append(LegPose(depth,name,hip,joint,tip,goal,theta,lift))
    return legs


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P,D=yaw_camera(yaw,0,depth_to_y=.20)
    a=math.tau*p.phase;face=math.sin(math.radians(yaw));center=body_center(p,yaw)
    def mount(v):
        x,y=P(v);return add(center,rotate_point((x,y*(1-.23*p.collapse)),p.lean*face))
    legs=leg_poses(p,yaw)
    def leg(entry):
        depth,name,theta=entry.depth,entry.name,entry.theta;far=depth<0
        pts=tuple(add(center,P(v)) for v in (entry.hip,entry.joint,entry.tip))
        for j,(q,r) in enumerate(zip(pts,pts[1:])):
            dx,dy=sub(r,q);L=math.hypot(dx,dy)
            with c.part(f'{name}_limb{j}',key=('limb',j,far),at=q,
                        degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.08,L/26.)):
                if not c.cached:limb_art(c,j,far)
        # These are adhesive pads, so they travel level. No toe pitch that
        # could drive the edge through the platform between keyframes.
        with c.part(f'{name}_pad',key=('pad',name,round(yaw,5),far),at=pts[-1]):
            if not c.cached:pad_art(c,yaw,theta,far)
    # Palps articulate independently of the locomotor organs. Solve in
    # 3D, so turning never swaps which palp is attached to which socket.
    def palp(side):
        root=(side*12.,5.,40.)
        t=math.tau*p.phase+side*.85
        reach=max(0.,p.reach);curl=max(0.,-p.reach)+p.fold*.5
        goal=(side*(19.+5*p.gape),1.+8*curl-7*p.gape+2*math.sin(t),
              58.+11*reach-6*curl)
        joint,tip=two_bone_ik_spatial(root,goal,15.,12.,(side,-.8,-.25))
        far=D(root)<0;name='left' if side<0 else 'right'
        for j,(q,r) in enumerate(zip((root,joint),(joint,tip))):
            q,r=mount(q),mount(r);dx,dy=sub(r,q)
            L=15. if j==0 else 12.
            with c.part(f'{name}_palp{j}',key=('palp',j,far),at=q,
                        degrees=math.degrees(math.atan2(-dx,dy)),
                        scale_y=max(.12,math.hypot(dx,dy)/L)):
                if not c.cached:palp_art(c,j,far)
    for e in sorted(legs,key=lambda e:e.depth):
        if e.depth<0:leg(e)
    for side in (-1,1):
        if D((side*12.,5.,40.))<0:palp(side)
    with c.part('mantle',key=('mantle',round(yaw,5)),at=center,degrees=p.lean*face,scale_y=1-.23*p.collapse):
        if not c.cached:body_art(c,yaw)
    # The mouth and sails follow the body tilt and collapse in the same frame.
    sails=[]
    for k,s in enumerate(SAILS):
        radial=(math.cos(s.theta),0.,math.sin(s.theta))
        base=(radial[0]*s.radius,-16.,radial[2]*s.radius)
        turn=math.sin(a+k*2.1)*(3.8+3*p.gape+2*p.stride/20.)
        outward=P(radial)[0]
        angle=outward*(26+40*p.fold+13*p.flare)+turn+p.lean*face
        sails.append((D(base),k,mount(base),angle))
    for _,k,q,angle in sorted(sails):
        with c.part(f'sail{k}',key=('sail',k,round(yaw,5)),at=q,degrees=angle,scale_y=1-.35*p.fold):
            if not c.cached:sail_art(c,k,yaw)
    if math.cos(math.radians(yaw))>0:
        with c.part('mouth',key=('mouth',round(yaw,5),round(p.gape*5)),at=mount((0.,7.,43.)),degrees=p.lean*face):
            if not c.cached:mouth_art(c,yaw,round(p.gape*5)/5.)
    for e in sorted(legs,key=lambda e:e.depth):
        if e.depth>=0:leg(e)
    for side in (-1,1):
        if D((side*12.,5.,40.))>=0:palp(side)
    return c.finish()


def render_frame(row,i,n):
    left=row in MIRROR_OF;base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,base in LOOPS)
    yaw=-YAW+2*YAW*i/max(1,n-1) if base=='turnaround' else (-YAW if left else YAW)
    return render_pose(pose(base,t),yaw)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
        mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,tween_rows=TWEENS,
        row_looping={r:r in LOOPS for r,_,_ in BASE_ROWS})
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                                tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
