"""Tree-first Treant rig: a continuous trunk, walking roots and branching crown.

TreeStyle presets change silhouette, bark, crown topology and foliage without
changing the pose driver or the authored attack timing.
"""
from __future__ import annotations

import math
import random
from functools import partial
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ...authoring.rig import (
    add, sub, mul, lerp_tuple as mix, rotate_point as rot, frame_phase as phase, smooth_track as track,
)
from ...core.curves import bezier
from ._imp_parts import ImpScene, turn_frame
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'treant'
FRAME_SIZE = (704, 530)
ORIGIN = (351.5, 361.)
GROUND = 490.
# Leaves and extended branches are not part of the solid collision body.
BODY_BOX = (291, 236, 413, 492)
WINDUP, ACTIVE, RECOVERY = .84, .24, .92
TOTAL = WINDUP + ACTIVE + RECOVERY
A, B = WINDUP / TOTAL, (WINDUP + ACTIVE) / TOTAL
# Uproot: fixed grounded lane, in body-local engine pixels. The content move
# uses these same coordinates; its active window starts AFTER the spikes rise.
UPROOT_MS = 40
UPROOT_COUNT = 50
UPROOT_TOTAL = 2.0
UPROOT_TELL = .48
UPROOT_RISE = .88
UPROOT_ACTIVE = 1.0
UPROOT_END = 1.24
UPROOT_RETRACT = 1.60
UPROOT_X = 108.
UPROOT_HALF_W = 19.
UPROOT_HEIGHT = 50.
# The registered standing height is 108. The artist's body box is 256 high.
# Coordinates are authored in sprite pixels about ORIGIN, not about the frame.
WORLD_PER_ART = 108. / (BODY_BOX[3] - BODY_BOX[1])
UPROOT_ART_X = UPROOT_X / WORLD_PER_ART
UPROOT_ART_GROUND = BODY_BOX[3] - 1 - ORIGIN[1]

ROWS = [('idle', 12, 100), ('walk', 16, 85), ('run', 16, 65),
        ('turnaround', 5, 64), ('notice', 8, 65), ('windup', 14, 60),
        ('attack_side', 50, 40), ('hit', 8, 65), ('death', 20, 65),
        ('death_idle', 1, 200), ('uproot', UPROOT_COUNT, UPROOT_MS)]
LOOPS = {'idle', 'walk', 'run', 'death_idle'}
TRAITS = ['enemy', 'fantasy', 'monster', 'treant', 'plant', 'wood', 'multileg', 'rooted']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Treant'},
    'body': {'body_plan': 'Multileg', 'body_kind': 'Standard', 'mass_class': 'Heavy',
             'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'actions': {'default_preset': 'treant_branch_sweep'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': A, 'event': 'hitbox_active_start', 'source': 'treant.branch_sweep'},
            {'t': B, 'event': 'hitbox_active_end', 'source': 'treant.branch_sweep'}]},
        'action.special': {'animation': 'uproot', 'events': []},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
    'tags': TRAITS,
    'authoring_description': ('An animated tree with a continuous flared trunk and a face in its bark, '
                              'forked boughs, five articulated roots and a spreading canopy.'),
    'gameplay_description': ('A slow grounded bruiser. It anchors its roots, draws a branch '
                             'back, sweeps it forward and returns to its resting stance. Uproot drives '
                             'roots downward before a distant patch of dirt erupts.'),
}
@dataclass(frozen=True)
class TreeStyle:
    """Immutable, cache-safe botanical art parameters (not gameplay stats).

    Dimensions are relative to the base oak's authored landmarks. The crown
    habit selects distinct branching and foliage geometry, not just recolors.
    """
    name: str = 'oak'
    habit: str = 'broadleaf'
    bark: tuple[str, str, str, str, str] = ('#36291e','#795334','#4e3626','#a37a4c','#c19a63')
    foliage: tuple[str, str, str, str] = ('#35482c','#536d38','#738b45','#9ca95e')
    trunk_width: float = 1.0
    taper: float = 1.0
    lean: float = 0.0
    root_spread: float = 1.0
    root_bulk: float = 1.0
    branch_reach: float = 1.0
    crown_spread: float = 1.0
    crown_height: float = 1.0
    leaf_density: float = 1.0
    moss: float = .55
    hollow: float = .3
    seed: int = 42

    def __post_init__(self):
        if self.habit not in ('broadleaf','conifer','weeping','snag'):
            raise ValueError(self.habit)
        for key in ('trunk_width','taper','root_spread','root_bulk','branch_reach','crown_spread','crown_height'):
            if not .55 <= getattr(self,key) <= 1.35:
                raise ValueError(f'{key} outside authored range')
        for key in ('leaf_density','moss','hollow'):
            if not 0 <= getattr(self,key) <= 1:
                raise ValueError(key)
        if abs(self.lean)>18: raise ValueError('lean exceeds 18 sprite pixels')


SPECIES = {
    'oak': TreeStyle(),
    'pine': TreeStyle('pine','conifer',
        ('#372b25','#765342','#4b3730','#99745a','#bd9975'),
        ('#253e34','#3f6050','#5c8165','#8a9b72'),
        trunk_width=.78,taper=.72,root_spread=.86,root_bulk=.86,
        branch_reach=.92,crown_spread=.80,crown_height=1.08,leaf_density=.95,moss=.22,seed=19),
    'willow': TreeStyle('willow','weeping',
        ('#403426','#89734d','#574a34','#aa935d','#c8b17a'),
        ('#414e2b','#698344','#91a654','#b9bd72'),
        trunk_width=.88,taper=.9,lean=10,root_spread=1.12,root_bulk=.86,
        branch_reach=1.06,crown_spread=1.08,crown_height=.94,leaf_density=.95,moss=.72,seed=73),
    'dead_snag': TreeStyle('dead_snag','snag',
        ('#3d352f','#796b5c','#4c413a','#a99a81','#c4b398'),
        ('#494a35','#68684a','#858761','#a1a07b'),
        trunk_width=.85,taper=.87,lean=-8,root_spread=1.06,root_bulk=.79,
        branch_reach=1.07,crown_spread=.92,crown_height=.94,leaf_density=0,moss=.12,hollow=1,seed=11),
}


def resolve_style(species):
    return SPECIES[species] if isinstance(species,str) else species


def shape(c,start,*segments,fill,edge=None,w=2.):
    pts=[start]
    for a,b,d in segments:
        pts.extend(bezier(pts[-1],a,b,d,n=10)[1:])
    c.poly(pts,fill,edge,w)


def grain(c,pts,s,width=1.5):
    c.line([add(p,(1.6,.6)) for p in pts],s.bark[3],width)
    c.line(pts,s.bark[2],width)


def segment(c,name,a,b,r0,r1,s,kind='branch',fork=0):
    """One tapered reusable wood segment, rotated about its growing end.

    The terminal root/branch has a continuous taper and optional small
    secondary growth. There are no hands, shoes, knee discs or limb collars.
    """
    ink,bark,dark,mid,light=s.bark
    dx,dy=sub(b,a); length=max(1.,math.hypot(dx,dy))
    L=65.; angle=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=(s,kind,r0,r1,fork),at=a,degrees=angle,scale_y=length/L):
        k=3 if kind=='root' else -4
        tip=0 if r1<2 else r1*.65
        # Keep both proximal seams buried in the carrying wood.
        left=bezier((-r0*.72,-5),(-r0*1.04,4),(-r0*.84,L*.21),(-r0*.76+k,L*.37),n=12)
        left+=bezier(left[-1],(-r0*.58+k,L*.54),(-r1*1.15+k,L*.79),(-tip,L),n=12)[1:]
        right=bezier((r0*.72,-5),(r0*.94,L*.12),(r0*.78+k,L*.32),(r0*.62+k,L*.51),n=12)
        right+=bezier(right[-1],(r1*.9+k,L*.76),(r1*.8,L*.91),(tip,L),n=12)[1:]
        c.poly(left+right[::-1],bark,None,1.)
        # A buried proximal edge has no dark transverse seam.
        c.line(left,ink,1.85);c.line(right,ink,1.85)
        if r1<3:c.line([left[-1],right[-1]],ink,1.4)
        shape(c,(-r0*.56,1),((-r0*.68,L*.19),(-r0*.4+k,L*.38),(-r0*.25+k,L*.52)),
              ((-r1*.4+k,L*.7),(-r1*.26,L*.86),(-tip*.35,L-2)),
              ((r1*.08,L*.78),(r0*.08+k,L*.48),(-r0*.20,3)),
              ((-r0*.3,0),(-r0*.48,-1),(-r0*.56,1)),fill=mid)
        grain(c,[(r0*.46,1),(r0*.35+k,L*.25),(r0*.44+k,L*.36),(r1*.3+k,L*.68),(tip*.35,L-3)],s,1.5)
        if r0>10:
            grain(c,[(-r0*.35,6),(-r0*.45,L*.19),(-r0*.22+k,L*.40),(-r1*.19+k,L*.64)],s,1.25)
            c.line([(-r0*.58,7),(-r0*.49,L*.20),(-r0*.31+k,L*.29)],light,1.45)
        if fork:
            # A small branch forks obliquely from the taper; no palm.
            u=1 if fork>0 else -1
            at=(u*(r1*.9+k),L*.58)
            end=(u*(20 if kind=='root' else 28),L*(.91 if kind=='root' else 1.05))
            shape(c,add(at,(-u*5,-5)),(add(at,(u*4,-4)),add(end,(-u*8,-15)),end),
                  (add(end,(-u*1,2)),add(at,(u*12,13)),add(at,(0,8))),
                  (add(at,(-u*5,8)),add(at,(-u*6,0)),add(at,(-u*5,-5))),fill=bark,edge=ink,w=1.5)
            c.line([at,add(end,(-u*4,-7))],mid,1.25)


def leaf(c,at,rx,ry,ang,s,color,lobed=False):
    def P(x,y):return add(at,rot((x,y),ang))
    if lobed:
        outline=[(-rx,0),(-rx*.67,-ry*.55),(-rx*.54,-ry*.24),(-rx*.22,-ry),
                 (-rx*.02,-ry*.56),(rx*.26,-ry*.96),(rx*.38,-ry*.43),(rx*.71,-ry*.57),
                 (rx,0),(rx*.60,ry*.65),(rx*.33,ry*.30),(rx*.08,ry),(-rx*.14,ry*.48),
                 (-rx*.44,ry*.75),(-rx*.53,ry*.26)]
        c.poly([P(*p) for p in outline],color,s.foliage[0],.8)
    else:
        shape(c,P(-rx,0),(P(-rx*.40,-ry),P(rx*.43,-ry),P(rx,0)),
              (P(rx*.42,ry),P(-rx*.42,ry),P(-rx,0)),fill=color,edge=s.foliage[0],w=.8)
    c.line([P(-rx*.72,0),P(rx*.62,0)],s.foliage[0],.7)


def foliage(c,name,at,angle,s,k,small=False):
    if s.habit=='snag' or not s.leaf_density:return
    ink,bark,dark,mid,light=s.bark
    edge,base,lit,bright=s.foliage
    rng=random.Random(s.seed+97*k+1301*small)
    f=.27 if small else 1.
    with c.part(name,key=(s,k,small),at=at,degrees=angle):
        def P(x,y):return (x*f,y*f)
        if s.habit=='broadleaf':
            # Jagged, overlapping foliage islands with individual lobed leaves
            # around the edge. Flat colors and internal leaf seams.
            centers=[(-37,-1,32,19),(-19,-20,32,23),(8,-25,35,23),(36,-12,29,20),(23,8,31,18),(-14,10,31,19)]
            for j,(x,y,rx,ry) in enumerate(centers):
                x+=rng.uniform(-6,6);y+=rng.uniform(-4,4)
                pts=[]
                for m in range(26):
                    a=math.tau*m/26; r=rng.uniform(.82,1.12)
                    pts.append(P(x+rx*r*math.cos(a),y+ry*r*math.sin(a)))
                c.poly(pts,base if j%3 else lit,edge,1.35)
            for j in range(round(25*s.leaf_density)):
                a=rng.uniform(0,math.tau);r=rng.uniform(.30,1.)
                x=math.cos(a)*r*57;y=math.sin(a)*r*33-8
                leaf(c,P(x,y),rng.uniform(7,12)*f,rng.uniform(3.8,7)*f,rng.uniform(-160,160),s,(base,lit,bright)[j%3],lobed=True)
        elif s.habit=='conifer':
            # A conifer spray fans from a visible woody tip, in tapered
            # needle-bearing branchlets. Tier layout is chosen in crown().
            for j in range(9):
                u=(j-4)/4; tip=(u*65, -12-20*(1-abs(u)))
                c.line([P(0,10),P(tip[0]*.5,tip[1]*.5),P(*tip)],mid,2.1*f)
                for m in range(max(1,round(6*s.leaf_density))):
                    t=(m+1)/(max(1,round(6*s.leaf_density))+1); x=tip[0]*t;y=10+(tip[1]-10)*t
                    h=9*(1-.45*t)
                    c.poly([P(x-3,y+5),P(x-12*(1-.3*t),y-h),P(x-1,y-h*.5),P(x+9,y-h-3),P(x+4,y+5)],(base,lit,bright)[(j+m)%3],edge,.75)
        else:
            # Willow foliage hangs in long separate sprays, not a round oak cap.
            for j in range(9):
                x=(j-4)*13; length=rng.uniform(40,82)
                path=[P(x*.45,-9),P(x*.85,7),P(x+7,length*.6),P(x-2,length)]
                c.line(bezier(*path,n=14),mid,1.5*f)
                for m in range(round(7*s.leaf_density)):
                    t=(m+1)/8; v=bezier(*path,n=16)[min(16,round(t*16))]
                    side=(-1 if m%2 else 1)
                    leaf(c,add(v,(side*5*f,0)),(11-4*t)*f,2.7*f,67 if side>0 else 113,s,(base,lit,bright)[(m+j)%3])


# Different authored outline landmarks, not squeezed side-view artwork.
TRUNK = {
 'side': [(-62,91),(-50,55),(-39,14),(-42,-35),(-51,-77),(-43,-112),(-25,-145),(-8,-139),(8,-157),(21,-140),(36,-121),(40,-90),(35,-64),(45,-32),(37,12),(49,61),(65,91)],
 'quarter': [(-66,92),(-54,61),(-43,20),(-52,-26),(-56,-73),(-47,-112),(-30,-145),(-12,-138),(1,-156),(20,-144),(38,-129),(46,-99),(41,-65),(51,-27),(44,13),(55,60),(72,92)],
 'front': [(-70,93),(-59,60),(-52,15),(-48,-26),(-59,-74),(-50,-113),(-33,-145),(-13,-140),(0,-157),(18,-142),(34,-146),(50,-114),(58,-76),(48,-28),(53,15),(59,60),(70,93)],
}


def trunk_point(p,s):
    x,y=p
    # A broad basal flare continues upward without a waist or hip joint.
    t=max(0.,min(1.,(-y+15)/165))
    return (x*s.trunk_width*(1+(s.taper-1)*t)+s.lean*t,y)


def trunk(c,at,angle,view,s):
    ink,bark,dark,mid,light=s.bark
    def P(p):return trunk_point(p,s)
    def poly(pts,fill,edge=None,w=1.5):c.poly([P(p) for p in pts],fill,edge,w)
    with c.part('trunk',key=(s,view),at=at,degrees=angle):
        # Closed outline follows the same vertical tree growth in each view.
        outline=TRUNK[view]+[(43,103),(23,96),(3,108),(-16,98),(-35,104)]
        # Rounded corners retain the gnarled silhouette without polygonal cuts.
        rounded=[]
        for j,p in enumerate(outline):
            a=mix(p,outline[j-1],.18);b=mix(p,outline[(j+1)%len(outline)],.18)
            rounded.extend(bezier(a,p,p,b,n=6))
        poly(rounded,bark,ink,2.6)
        # Long irregular flutes and buttresses. The face sits within these.
        for k,(x,dx) in enumerate([(-33,14),(-12,17),(9,13),(29,12)]):
            if view=='side' and k==3:continue
            pts=[(x,-119),(x-7,-91),(x+3,-66),(x-3,-38),(x+2,-4),(x-5,31),(x-10,62),(x-20,92),
                 (x+dx,91),(x+dx-3,53),(x+dx+3,18),(x+dx-3,-23),(x+dx,-54),(x+dx-4,-90),(x+dx-3,-123)]
            poly(pts,mid if k%2==0 else bark)
            grain(c,[P(v) for v in pts[:8]],s,1.8)
            c.line([P(v) for v in [(x+4,-112),(x,-89),(x+7,-64),(x+1,-41),(x+7,-13),(x,24),(x-4,58),(x-10,85)]],light,1.3)
        for x,y,l in [(-42,-82,19),(-26,2,31),(18,-31,23),(26,32,28),(-11,-118,19),(5,61,30)]:
            grain(c,[P((x,y)),P((x+3,y+l*.35)),P((x-2,y+l*.72)),P((x+1,y+l))],s,1.2)
        # A genuine burl / hollow, with grain curling around it.
        x=-18 if view=='side' else (-22 if view=='quarter' else -8)
        x,y=P((x,30)); r=8+7*s.hollow
        c.oval((x,y),r+4,20,mid,dark,1.4,-11)
        c.oval((x,y),r,16,dark,ink,1.35,-11)
        c.oval((x+1,y),r*.48,9,ink,None,1.,-11)
        c.line([(x-r-4,y-10),(x-r-6,y),(x-r-3,y+12)],light,1.5)
        if s.moss:
            rng=random.Random(s.seed+11)
            for j in range(round(14*s.moss)):
                x=rng.uniform(-43,44);y=rng.uniform(57,92)
                poly([(x-6,y),(x-2,y-4),(x+3,y-3),(x+6,y+2),(x+2,y+5),(x-4,y+4)],s.foliage[1])
                c.line([P((x-3,y)),P((x+1,y-2))],s.foliage[2],1.2)


def face(c,at,angle,view,s,expression):
    ink,bark,dark,mid,light=s.bark
    def P(p):return trunk_point(p,s)
    def poly(pts,color,edge=None,w=1.3):c.poly([P(p) for p in pts],color,edge,w)
    centers={'side':[(24,-83,10)],'quarter':[(-5,-85,12),(30,-83,8)],'front':[(-22,-84,12),(22,-84,12)]}[view]
    with c.part('face',key=(s,view,expression),at=at,degrees=angle):
        for x,y,r in centers:
            # Deep knots under split grain; no separate human nose or jaw.
            poly([(x-r-4,y-7),(x-r*.65,y-13),(x+3,y-11),(x+r+4,y-4),(x+r,y+7),(x-r*.5,y+8)],dark,ink,1.25)
            c.line([P(v) for v in [(x-r-5,y-8),(x-r*.6,y-14),(x+2,y-13),(x+r+4,y-5)]],light,1.9)
            if expression in ('dead','hurt'):
                c.line([P((x-r*.7,y+1)),P((x,y+3)),P((x+r*.6,y))],ink,2.)
            else:
                slope=3 if (view=='side' or x<0) else -3
                poly([(x-r*.75,y-4-slope),(x+r*.73,y-4+slope),(x+r*.43,y+4),(x-r*.40,y+4)],'#d9b966')
                c.oval(P((x+r*.15,y)),1.8,3.2,ink,None,1.)
                c.oval(P((x-r*.18,y-1)),1.3,1.,'#f0d79b',None,1.)
        x={'side':23,'quarter':12,'front':0}[view]
        # Bark ridge between eye knots leads into a jagged mouth fissure.
        grain(c,[P((x+1,-78)),P((x-4,-66)),P((x+3,-57))],s,2.)
        if expression=='attack':
            poly([(x-17,-48),(x-8,-54),(x+3,-49),(x+15,-53),(x+18,-45),(x+10,-33),(x-5,-35),(x-14,-40)],ink,dark,1.4)
            poly([(x-12,-48),(x-7,-45),(x-3,-49),(x+2,-46),(x+8,-50),(x+13,-47)],light)
        else:
            poly([(x-16,-47),(x-9,-51),(x+1,-48),(x+13,-51),(x+17,-45),(x+7,-41),(x-2,-44),(x-10,-41)],ink,dark,1.2)
        c.line([P((x-14,-39)),P((x-5,-37)),P((x+4,-40)),P((x+12,-38))],mid,1.35)


# Root paths use five distinct sockets and depth rows. No ankle or foot.
ROOTS={
 'side': [('far_back',(-28,57),(-60,96),(-95,116)),('far_front',(27,57),(62,94),(92,116)),('near_back',(-43,65),(-72,107),(-110,128)),('near_front',(36,63),(69,104),(111,128)),('center',(-2,76),(4,109),(19,128))],
 'quarter': [('far_back',(-30,58),(-63,93),(-93,114)),('far_front',(37,57),(66,90),(103,115)),('near_back',(-42,66),(-76,105),(-103,128)),('near_front',(28,66),(59,109),(95,128)),('center',(-5,74),(-4,107),(13,129))],
 'front': [('far_back',(-34,56),(-66,91),(-100,115)),('far_front',(34,56),(66,91),(100,115)),('near_back',(-42,67),(-64,104),(-83,128)),('near_front',(42,67),(65,104),(83,128)),('center',(0,73),(0,109),(0,129))],
}


def root_points(view,s,q,T):
    result={}
    for k,(name,a,b,d) in enumerate(ROOTS[view]):
        a=T(trunk_point(a,s)); b=T((b[0]*s.root_spread,b[1]));
        d=(d[0]*s.root_spread,d[1]-5)
        if q.gait:
            dx,lift=(WALK if q.gait==1 else RUN).foot_offset(q.cycle,(.10,.55,.72,.28,.92)[k])
            d=add(d,(dx,-lift)); b=add(b,(dx*.42,-lift*.7))
        if name in ('near_front','center') and (q.root_raise or q.root_plunge):
            # Two flexible root tips lift and reorient; three other roots stay
            # planted. The buried tips end at the soil surface, never in air.
            lift=50. if name=='near_front' else 38.
            target_x=(55. if name=='near_front' else -8.)*s.root_spread
            d=(d[0]+18*q.root_raise if name=='near_front' else d[0]-12*q.root_raise,
               d[1]-lift*q.root_raise)
            b=add(b,(0,-.48*lift*q.root_raise))
            d=mix(d,(target_x,UPROOT_ART_GROUND-1),q.root_plunge)
            b=mix(b,(target_x+(-14 if name=='near_front' else 9),UPROOT_ART_GROUND-42),q.root_plunge)
        if q.dead:
            d=T((d[0]*.82,95+7*(k%2))); b=mix(b,d,.25*q.dead)
        else:
            b=(b[0],min(b[1],d[1]-12))
        result[name]=(a,b,d)
    return result


def draw_root(c,name,points,s):
    a,b,d=points
    thick=s.root_bulk*(.72 if name=='center' else 1.)
    # Distal root ends in a tapered, split tip. The branch's growing end
    # is drawn last so its bark joins the trunk's basal flare.
    segment(c,'root_'+name+'_tip',b,d,10*thick,1.,s,'root',0 if name=='center' else (1 if d[0]>=b[0] else -1))
    segment(c,'root_'+name+'_base',a,b,17*thick,10*thick,s,'root')


# Anatomically distinct canopy skeletons, from the same trunk sockets.
# Each row is root -> bend -> growing tip, in the reference side projection.
CROWN={
 'broadleaf': [((-23,-110),(-77,-143),(-139,-162)),((-20,-131),(-55,-178),(-89,-211)),((1,-145),(5,-190),(22,-229)),((26,-115),(75,-153),(130,-178)),((31,-95),(99,-111),(158,-128)),((-6,-130),(-14,-166),(-11,-187))],
 'conifer': [((-8,-100),(-63,-115),(-113,-130)),((13,-110),(63,-120),(112,-133)),((-9,-145),(-43,-163),(-78,-170)),((9,-146),(46,-158),(82,-174)),((-5,-179),(-23,-205),(-40,-217)),((6,-175),(25,-199),(39,-220)),((1,-147),(0,-198),(0,-239))],
 'weeping': [((-25,-110),(-72,-156),(-140,-169)),((-16,-133),(-42,-186),(-85,-214)),((0,-145),(4,-196),(17,-226)),((21,-126),(69,-171),(126,-188)),((30,-102),(86,-139),(155,-141)),((-1,-126),(-5,-160),(-21,-193))],
 'snag': [((-27,-112),(-79,-147),(-122,-187)),((-15,-133),(-39,-186),(-69,-226)),((2,-145),(13,-185),(7,-230)),((26,-117),(72,-145),(119,-163)),((30,-98),(96,-108),(134,-137))],
}


def crown_layout(view,s):
    rows=CROWN[s.habit]
    # Explicit alternative azimuth projections of the bough endpoints. The
    # trunk contours, face and root/attack limb landmarks are separately
    # authored as well. The opposing views use the engine's facing reflection.
    out=[]
    for k,(r,e,t) in enumerate(rows):
        if view=='quarter':
            # More of the forward bough is visible; rear tips partly overlap.
            offsets=[(0,-7),(11,-5),(8,0),(-14,-4),(-20,4),(16,5),(0,0)]
            dx,dy=offsets[k]; e=add(e,(dx*.55,dy*.5)); t=add(t,(dx,dy))
            r=add(r,(3 if k%2 else -2,0))
        elif view=='front':
            # Stagger foreground and back canopy clusters across the crown.
            offsets=[(-3,6),(23,-4),(-18,-1),(-9,5),(-12,8),(44,-9),(0,0)]
            dx,dy=offsets[k];e=add(e,(dx*.6,dy*.5));t=add(t,(dx,dy))
            r=add(r,(-4 if k%2==0 else 4,0))
        def C(p):return (p[0]*s.crown_spread+s.lean, -140+(p[1]+140)*s.crown_height)
        out.append((trunk_point(r,s),C(e),C(t)))
    return out


def crown(c,view,s,T,angle,sway):
    for k,(r,e,t) in enumerate(crown_layout(view,s)):
        a=T(r); delta=angle+sway*((k%3)-1)
        b=add(a,rot(sub(e,r),delta));d=add(a,rot(sub(t,r),delta))
        name=f'bough_{k}'
        segment(c,name+'_base',a,b,13 if k<4 else 10,8,s)
        segment(c,name+'_tip',b,d,8,2,s,fork=1 if k%2 else -1)
        # Most foliage sits above and around actual bough endpoints.
        foliage(c,f'crown_{k}',d,angle*.65+sway*((k%3)-1)+(k%3-1)*6,s,k)


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    gait: float = 0.
    load: float = 0.
    cock: float = 0.
    swing: float = 0.
    follow: float = 0.
    notice: float = 0.
    hurt: float = 0.
    dead: float = 0.
    root_raise: float = 0.
    root_plunge: float = 0.
    uproot_tell: float = 0.
    uproot_spikes: float = 0.
    uproot_dirt: float = 0.
    uproot_clock: float = 0.


WALK = Gait(stride=41,stance=.73,lift=13)
RUN = Gait(stride=61,stance=.65,lift=21)


def anticipation(t):
    return Pose(load=track(t,[(0,0),(.28,.78),(.65,1),(1,.90)]),
                cock=track(t,[(0,0),(.25,.18),(.70,1),(1,1)]))


def uproot_pose(seconds):
    """An exact-time driver, shared across all tree styles.

    Three roots support the body; the other two cock upward, plant vertically,
    then remain buried while the separate distant roots emerge and withdraw.
    """
    t=max(0.,min(UPROOT_TOTAL,seconds))
    def curve(keys):return track(t/UPROOT_TOTAL,[(x/UPROOT_TOTAL,y) for x,y in keys])
    return Pose(
        load=curve([(0,0),(.28,.45),(.44,.85),(.64,.66),(1.24,.64),(1.64,.35),(2.,0)]),
        cock=curve([(0,0),(.28,.16),(.44,0),(2.,0)]),
        notice=curve([(0,0),(.22,.65),(.44,0),(2.,0)]),
        root_raise=curve([(0,0),(.12,.35),(.28,1),(.36,1),(.48,0),(2.,0)]),
        root_plunge=curve([(0,0),(.34,0),(.48,1),(1.48,1),(1.76,0),(2.,0)]),
        uproot_tell=curve([(0,0),(.44,0),(.48,.55),(.84,1),(1.24,1),(1.60,.6),(1.92,0),(2.,0)]),
        uproot_spikes=curve([(0,0),(UPROOT_RISE,0),(UPROOT_ACTIVE,1),(UPROOT_END,1),(UPROOT_RETRACT,0),(2.,0)]),
        uproot_dirt=curve([(0,0),(.44,0),(.56,.5),(.84,.72),(.92,1),(1.24,.28),(1.72,0),(2.,0)]),
        uproot_clock=t,
    )


def pose(anim,i,n):
    t=phase(i,n,anim in LOOPS)
    if anim=='idle': return Pose(cycle=t)
    if anim in ('walk','run'):return Pose(cycle=t,gait=1. if anim=='walk' else 1.5)
    if anim=='notice':return Pose(notice=track(t,[(0,0),(.32,.3),(.68,1),(1,.75)]))
    if anim=='uproot':return uproot_pose(i * UPROOT_TOTAL / n)
    if anim=='windup':return anticipation(t)
    if anim=='attack_side':
        if t<=A:return anticipation(t/A)
        if t<=B:
            k=(t-A)/(B-A)
            return Pose(load=track(k,[(0,.90),(.55,0),(1,.25)]),
                        cock=track(k,[(0,1),(.50,0),(1,0)]),
                        swing=track(k,[(0,0),(.45,1),(1,.92)]))
        k=(t-B)/(1-B)
        return Pose(load=track(k,[(0,.25),(.36,.34),(1,0)]),
                    swing=track(k,[(0,.92),(.25,.82),(.66,.15),(1,0)]),
                    follow=track(k,[(0,0),(.26,1),(.68,.30),(1,0)]))
    if anim=='hit':return Pose(hurt=track(t,[(0,.45),(.20,1),(.65,.25),(1,0)]))
    if anim in ('death','death_idle'):
        return Pose(dead=1. if anim=='death_idle' else track(t,[(0,0),(.22,.14),(.70,.85),(1,1)]))
    raise ValueError(anim)



def branch_targets(view,s,q,T):
    if view=='side':
        sockets=[(22,-84),(-36,-57)]
        rest=[(108,-57),(-168,-20)]
        cock=[(72,-92),(-180,-98)]
        strike=[(104,-41),(202,-9)]
    elif view=='quarter':
        sockets=[(35,-86),(-39,-58)]
        rest=[(111,-59),(-168,-22)]
        cock=strike=rest
    else:
        sockets=[(-43,-87),(43,-58)]
        rest=[(-145,-40),(172,-22)]
        cock=strike=rest
    result={}
    for k,name in enumerate(('far_bough','near_bough')):
        socket=trunk_point(sockets[k],s)
        goal=mix(mix(rest[k],cock[k],q.cock),strike[k],q.swing)
        goal=add(goal,(0,-12*q.notice+12*q.follow))
        if q.gait:goal=add(goal,((5 if k else -5)*math.sin(math.tau*q.cycle),7*math.cos(math.tau*q.cycle)))
        if q.dead:goal=(-86 if k else 72,-12 if k else -30)
        a=T(socket);d=T(add(socket,mul(sub(goal,socket),s.branch_reach)))
        # Use the shared IK solver, but bend in a woody fork instead of a
        # human elbow. A wide reach gives the branch a large, slow sweep.
        bend=1. if k==0 else -1.
        if view=='front':bend=-1. if k==0 else 1.
        L1,L2=(65.,58.) if k==0 else (105.,100.)
        b,d=two_bone_ik_points(a,d,L1*s.branch_reach,L2*s.branch_reach,bend,extension_margin=.8)
        result[name]=(a,b,d)
    return result


def draw_attack_branch(c,name,points,s):
    a,b,d=points
    # Unlike a hand, each terminal bough bifurcates along its long axis.
    segment(c,name+'_tip',b,d,11,2.2,s,fork=-1 if name.startswith('near') else 1)
    segment(c,name+'_base',a,b,19,11,s,fork=1)
    # A tiny new shoot at the outer bend emphasizes living wood.
    dx,dy=sub(d,b); at=mix(b,d,.75)
    foliage(c,name+'_shoot',at,math.degrees(math.atan2(dy,dx))*.35,s,8 if name.startswith('near') else 9,True)


def ground_collapse(c):
    # Keep the fallen roots and crown on the same ground plane. Apply the
    # correction to the recorded parts, so the atlas replay matches.
    bottom=-math.inf
    for _,im,pivot,at,deg,sy in c.ops:
        yy,xx=np.nonzero(np.asarray(im.getchannel('A'))>=32)
        if len(yy):
            r=math.radians(deg)
            bottom=max(bottom,at[1]+float(((xx-pivot[0])*math.sin(r)+(yy-pivot[1])*sy*math.cos(r)).max())+1)
    delta=round((GROUND+1)*c.s-bottom)
    c.ops=[(name,im,pivot,(at[0],at[1]+delta),deg,sy) for name,im,pivot,at,deg,sy in c.ops]




def draw_uproot_zone(c,s,q):
    """Separate rigid root-spike parts and quantized dirt shapes at the lane.

    This content-only version shares the stationary owner's body frame with
    the authored hitbox. No damage is generated by the artwork. The geometry
    assumes uninterrupted level ground at the caster's foot elevation.
    """
    if q.uproot_tell <= 0 and q.uproot_spikes <= 0:return
    x,y=UPROOT_ART_X,UPROOT_ART_GROUND
    ground=(x,y)
    ink,bark,dark,mid,light=s.bark
    # Low, jagged ridges and fissures, not an opaque floor tile. Five reusable
    # stages prevent the quake from allocating a new image for every frame.
    stage=max(1,min(4,round(q.uproot_tell*4)))
    dirt='#8b6847'; dirt_lit='#b38a5f'; dirt_dark='#554331'
    with c.part('uproot_fissure',key=stage,at=ground):
        h=stage*1.5
        c.poly([(-49,1),(-40,-4),(-29,-2-h),(-20,-5),(-11,-3-h),(-3,-2),
                (9,-5-h),(20,-4),(30,-2-h),(40,-3),(48,1),(30,4),(10,3),(-14,5),(-34,3)],dirt,dirt_dark,1.8)
        c.line([(-45,0),(-29,-1),(-20,2),(-8,-3),(2,0),(15,-3),(28,1),(42,0)],dirt_dark,2.1)
        c.line([(-29,-1),(-33,-6),(-40,-8)],dirt_dark,1.45)
        c.line([(15,-3),(20,-8),(30,-10)],dirt_dark,1.45)
        c.line([(-39,-4),(-29,-2-h),(-21,-4)],dirt_lit,1.5)
        c.line([(4,-4),(9,-5-h),(19,-4)],dirt_lit,1.4)
    # Each spike has its own authored curvature, bark grooves and growth delay.
    # At full height the three roots occupy the rectangle's actual width.
    grow=q.uproot_spikes
    if grow>0:
        for name,offset,tip,height,radius,delay in [('rear',-27,-36,102,17,.10),('front',27,36,111,18,.13),('middle',0,-2,UPROOT_HEIGHT/WORLD_PER_ART,23,0.)]:
            ext=max(0.,(grow-delay)/(1-delay))
            if ext<.025:continue
            at=(x+offset,y)
            with c.part('uproot_spike_'+name,key=(s,name),at=at,scale_y=ext):
                dx=tip-offset
                # A curved root with a sharp natural taper and layered bark.
                shape(c,(-radius,0),((-radius-2,-height*.22),(dx-14,-height*.64),(dx,-height)),
                      ((dx+9,-height*.75),(radius+5,-height*.34),(radius,0)),
                      ((radius*.3,3),(-radius*.6,3),(-radius,0)),fill=bark,edge=ink,w=2.3)
                shape(c,(-radius*.64,-2),((-radius*.78,-height*.26),(dx-6,-height*.64),(dx,-height+6)),
                      ((dx+2,-height*.65),(radius*.25,-height*.27),(-radius*.13,-3)),
                      ((-radius*.26,1),(-radius*.5,1),(-radius*.64,-2)),fill=mid)
                grain(c,[(radius*.58,-2),(radius*.50,-height*.2),(dx+5,-height*.54),(dx+1,-height*.84)],s,1.7)
                grain(c,[(-radius*.58,-8),(-radius*.43,-height*.28),(dx-5,-height*.48)],s,1.3)
    # Dirt fragments shake locally with increasing amplitude. Each clod is a
    # reusable raster, moved (not repainted) in the sprite's world-facing lane.
    strength=q.uproot_dirt
    if strength>.04:
        for j,(dx,dy,size) in enumerate([(-43,-3,5),(-26,-4,6),(-13,-5,4),(13,-6,5),(31,-4,6),(43,-3,4),(0,-8,5)]):
            rhythm=(q.uproot_clock*11+j*.31)%1
            hop=math.sin(math.pi*rhythm)*strength*(16+4*(j%3))
            if UPROOT_RISE<=q.uproot_clock<1.12:
                hop+=max(0,1-abs(q.uproot_clock-.96)/.16)*22*(.7+(j%3)*.15)
            at=(x+dx+strength*2*math.sin(2*math.pi*rhythm),y+dy-hop)
            with c.part(f'uproot_dirt_{j}',key=(size,j%2),at=at,degrees=25*math.sin(math.tau*rhythm)):
                c.poly([(-size,1),(-size*.7,-size*.7),(size*.4,-size),(size,0),(size*.3,size*.5)],dirt,dirt_dark,1.1)
                c.line([(-size*.6,-size*.45),(size*.3,-size*.65)],dirt_lit,1.)
    with c.part('uproot_foreground_soil',key=stage,at=ground):
        c.poly([(-49,1),(-40,0),(-31,3),(-21,-2),(-11,1),(-2,-1),
                (10,2),(20,-1),(31,2),(42,0),(48,1),(33,5),(4,6),(-23,5),(-40,4)],dirt,dirt_dark,1.2)
        c.line([(-38,0),(-30,2),(-20,-1),(-10,1)],dirt_lit,1.)

def _scene(view,s,q):
    p=math.tau*q.cycle
    pitch=-9*q.load-11*q.cock+18*q.swing+7*q.follow-9*q.hurt+76*q.dead
    bob=(1.2*math.sin(p) if not q.gait else 2.6*q.gait*math.cos(2*p))+3*q.load+3*q.follow-3*q.notice
    base=(-4*q.load+6*q.swing-4*q.hurt-52*q.dead,82+bob-8*q.dead-55*abs(math.sin(math.radians(pitch)))*(1-q.dead))
    def T(v):return add(base,rot(sub(v,(0,82)),pitch))
    c=ImpScene(TARGET_NAME,FRAME_SIZE,ORIGIN)
    roots=root_points(view,s,q,T); arms=branch_targets(view,s,q,T)
    for name in ('far_back','far_front'):draw_root(c,name,roots[name],s)
    draw_attack_branch(c,'far_bough',arms['far_bough'],s)
    crown(c,view,s,T,pitch,2.4*math.sin(p-.7)+3*q.follow)
    trunk(c,T((0,0)),pitch,view,s)
    for name in ('near_back','near_front','center'):draw_root(c,name,roots[name],s)
    draw_attack_branch(c,'near_bough',arms['near_bough'],s)
    face(c,T((0,0)),pitch,view,s,'dead' if q.dead>.5 else 'hurt' if q.hurt>.5 else 'attack' if q.cock>.6 or q.swing>.2 or q.root_plunge>.5 else 'rest')
    if q.dead:ground_collapse(c)
    if q.uproot_tell or q.uproot_spikes:draw_uproot_zone(c,s,q)
    return c.finish()


def _render_frame(anim,i,n,species='oak'):
    s=resolve_style(species)
    if anim=='turnaround':
        return turn_frame(i,n,lambda:_scene('side',s,Pose()),
                          lambda:_scene('front',s,Pose()),lambda:_scene('quarter',s,Pose()),BODY_BOX)
    return _scene('side',s,pose(anim,i,n))


TRACK_PARENTS={'face':'trunk'}
for name, *_ in ROOTS['side']:
    TRACK_PARENTS['root_'+name+'_base']='trunk'
    TRACK_PARENTS['root_'+name+'_tip']='root_'+name+'_base'
for name in ('far_bough','near_bough'):
    TRACK_PARENTS[name+'_base']='trunk'
    TRACK_PARENTS[name+'_tip']=name+'_base'
    TRACK_PARENTS[name+'_shoot']=name+'_tip'
for k in range(max(map(len,CROWN.values()))):
    TRACK_PARENTS[f'bough_{k}_base']='trunk'
    TRACK_PARENTS[f'bough_{k}_tip']=f'bough_{k}_base'
    TRACK_PARENTS[f'crown_{k}']=f'bough_{k}_tip'


def render(out_dir: str | Path, **opts):
    # Only oak is installed in the game catalog; other styles can be rendered
    # into a separate output directory for review. They share the body box.
    species=resolve_style(opts.pop('species','oak'))
    render_fn=partial(_render_frame,species=species)
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_fn,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},
        pose_bodies='authored',sits_on_ground=True,parts=True,frame_transform_out=transform,
        track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_fn,out,transform,out_dir)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
