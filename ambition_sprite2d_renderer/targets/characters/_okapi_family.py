"""Shared giraffid rig for okapi and giraffe-family animals.

This family sits between the generalized antelope solver and species targets.
It keeps the articulated quadruped mechanics, but owns the long neck, sloped
back, giraffid head / ossicones / tail, and species-specific coat logic.
"""
from __future__ import annotations

from dataclasses import replace
import math

from ...authoring.rig import add, sub, mul, unit, perp, rotate_point as rot, frame_phase, smooth_track as track
from ...core.curves import catmull_rom_path
from . import _history_africa_kit as H
from ._antelope_family import Antelope, AntelopeArt, LOOPS, ROWS, TWEENS, line, shape, project
from ._coat_patterns import cellular_patches, paint_surface
from ._rat_parts import limb_segment
from ._cloven_hoof import hoof
import numpy as np


OKAPI = Antelope(
    'okapi',
    coat='#593126',
    light='#854c37',
    shade='#44251f',
    far='#4a2a24',
    ink='#2f1b15',
    white='#f2e8d0',
    horn='#5c4436',
    horn_light='#8b6a55',
    hip=66., shoulder=54., rump=32., withers=44., belly=26., chest_width=25., rump_width=23.,
    neck_rise=65., neck_reach=34., neck_base=21., neck_top=12.,
    head_length=31., head_width=15., ear_length=28., mane=3., mane_colour='#44271d',
    leg_lengths=(45., 46.), hind_lengths=(50., 42.), cannon=27., leg_bulk=1.16, hoof_scale=.87,
    horn_rise=9., horn_sweep=6., horn_spread=7., horn_base=3.6, horn_tip_drop=0., horn_ridges=0,
    face_markings=False, pale_belly=False, tail_length=55., stride=17., lift=9., stance=.77,
    attack_pitch=34., horn_form='straight', ear_breadth=1.15, head_depth=.92, coat_pattern='okapi',
    face_pattern='okapi', run_stride=1.56, run_lift=1.72, run_bob=5.0, run_pitch=3.5,
    run_stance=.56, stance_spread=.84, hind_inset=.90, rounded_chest=True, frame_size=(500, 420),
)

MASAI = replace(
    OKAPI,
    name='masai_giraffe',
    coat='#e6c79a',
    light='#f0d6ae',
    shade='#c19a73',
    far='#ba9776',
    ink='#4a3324',
    white='#f6ebd7',
    horn='#6f5442',
    horn_light='#a17d64',
    hip=73., shoulder=59., rump=30., withers=61., belly=24., chest_width=30., rump_width=26.,
    neck_rise=200., neck_reach=53., neck_base=34., neck_top=13.,
    head_length=31., head_width=17., ear_length=22., mane=7., mane_colour='#815033',
    leg_lengths=(76., 70.), hind_lengths=(78., 68.), cannon=51., leg_bulk=1.27, hoof_scale=1.03,
    horn_rise=19., horn_sweep=3., horn_spread=8., horn_base=5.0,
    tail_length=104., coat_pattern='giraffe', face_pattern='giraffe',
    frame_size=(700, 620), stride=25., lift=13., run_stride=1.48, run_lift=1.60, run_bob=5.2,
)

OKAPI_ACTOR_METADATA = H.enemy_metadata(
    'okapi', 'Okapi', 'cradle', 'Quadruped', 'Large', 'Heavy', 'Walk',
    ['okapi', 'browser', 'forest', 'giraffid'],
    "An okapi of the History dimension: a chestnut forest giraffid with a sleek neck, pale face, and zebra-like striping across the hindquarters and upper legs."
)
OKAPI_ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
    'locomotion.run': {'animation': 'run', 'events': []},
    'locomotion.graze': {'animation': 'graze', 'events': []},
})

MASAI_ACTOR_METADATA = H.enemy_metadata(
    'masai_giraffe', 'Masai Giraffe', 'cradle', 'Quadruped', 'Large', 'Heavy', 'Walk',
    ['giraffe', 'browser', 'savanna', 'giraffid'],
    "A towering Masai giraffe of the History dimension's savanna: a long-necked giraffid with ossicones, sloping shoulders, and irregular star-shaped chestnut patches on a pale coat."
)
MASAI_ACTOR_METADATA['animation_bindings'].update({
    'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
    'locomotion.run': {'animation': 'run', 'events': []},
    'locomotion.graze': {'animation': 'graze', 'events': []},
})


class GiraffidArt(AntelopeArt):
    """Shared giraffid anatomy on the existing ungulate gait and IK solver."""

    def __init__(self, profile, metadata):
        super().__init__(profile, metadata)
        # Keep reflection centred on the existing body origin. Include the
        # standing neck, but exclude the mobile ears, ossicones and tail.
        b = self.b
        extent = max(b.hip+18, b.shoulder+20)
        self.BODY_BOX = (round(self.CENTER-extent),
                         round(self.GROUND-sum(b.leg_lengths)-b.cannon-b.withers-b.neck_rise+10),
                         round(self.CENTER+extent), round(self.GROUND+1))

    @property
    def masai(self):
        return self.b.coat_pattern == 'giraffe'

    def pose(self, anim, i, n):
        # Giraffids browse foliage; don't inherit a grazing antelope's
        # impossible neck swing through the ground.
        p = super().pose('idle' if anim == 'graze' else anim, i, n)
        t = frame_phase(i, n, anim in LOOPS)
        if anim == 'graze':
            k = track(t, [(0,0),(.24,1),(.73,1),(1,0)])
            p.nod -= (14 if self.masai else 10)*k
            p.head_nod += 12*k
            p.jaw = k*(2+2*math.sin(t*math.tau*4))
        elif self.masai and anim == 'death':
            p.nod *= .85
        return p

    def foot_goal(self, anim, i, n, p, name):
        goal,angle = super().foot_goal('idle' if anim == 'graze' else anim, i, n, p, name)
        # Distinct support contacts in side view; the legs must not stand
        # on top of one another in the idle silhouette.
        spread = 5. if self.masai else 3.
        x = goal[0] + (spread if name.startswith('near') else -spread)
        return (x,goal[1]),angle

    def _pelage(self, c, spacing, seed, *, coords=None, fade=1., roughness=.13,
                dark='#643a21', light='#925b32', channel=.124):
        if self.masai:
            paint_surface(c, lambda x,y: cellular_patches(x,y, spacing=spacing,
                          channel=channel, roughness=roughness, seed=seed),
                          dark, light, coords=coords, fade=fade)

    def torso(self, c, p, yaw):
        b=self.b; h,s,r,w,v=b.hip,b.shoulder,b.rump,b.withers,b.belly
        u=math.cos(math.radians(yaw))
        if yaw==0:
            # High withers, descending back and rounded ribcage. A much
            # shallower belly than the previous barrel-shaped silhouette.
            outline=[(-h-17,-9),(-h-12,-r+2),(-h+1,-r-6),(-h+23,-r-3),
                     (-10,-r-6),(s-26,-w+9),(s-7,-w),(s+9,-w+5),
                     (s+19,-w+22),(s+17,-11),(s+10,9),(s-5,v),
                     (12,v+9),(-25,v+6),(-h+11,v-3),(-h-12,9)]
            highlight=[(-h-4,-r+5),(-h+19,-r+3),(-10,-r-1),(s-19,-w+13),
                       (s-6,-w+6),(s+8,-w+13),(s+4,-w+24),(-15,-r+14),(-h+1,-r+16)]
            shade=[(-h-9,3),(-h+16,v-10),(-15,v-2),(17,v+2),(s+10,1),
                   (s+4,v),(12,v+9),(-25,v+6),(-h+11,v-3),(-h-12,9)]
        elif yaw==90:
            a=b.chest_width
            outline=[(-a*.65,-w+6),(-a-5,-w+17),(-a-9,-17),(-a-7,5),
                     (-a*.58,v),(0,v+7),(a*.58,v),(a+7,5),(a+9,-17),
                     (a+5,-w+17),(a*.65,-w+6),(0,-w)]
            highlight=[(-a*.75,-w+15),(-a*.85,-15),(-a*.58,1),(0,6),
                       (a*.58,1),(a*.85,-15),(a*.75,-w+15),(0,-w+6)]
            shade=[(-a-4,-2),(-a*.6,v-7),(0,v),(a*.6,v-7),(a+4,-2),
                   (a*.58,v),(0,v+7),(-a*.58,v)]
        else:
            rh=h*u; sh=s*u; a=b.chest_width
            outline=[(-rh-b.rump_width*.95,-10),(-rh-19,-r+2),(-rh-2,-r-5),
                     (-rh+22,-r-1),(-8,-r-7),(sh-17,-w+5),(sh+1,-w),
                     (sh+a*.53,-w+14),(sh+a*.80,-12),(sh+a*.70,8),
                     (sh+a*.25,v),(sh-9,v+7),(-12,v+6),(-rh+5,v-3),(-rh-22,5)]
            highlight=[(-rh-8,-r+8),(-rh+12,-r+2),(-10,-r),(sh-16,-w+12),
                       (sh+2,-w+6),(sh+a*.35,-w+20),(sh+3,-w+26),(-11,-r+18)]
            shade=[(-rh-10,3),(-rh+7,v-9),(-8,v-2),(sh+5,v+2),
                   (sh+a*.68,3),(sh+a*.25,v),(sh-9,v+7),(-12,v+6),(-rh+5,v-3)]
        with c.part('torso', at=p.origin, degrees=p.pitch, key=('giraffid_torso',b.name,yaw)):
            shape(c,outline,b.coat)
            shape(c,highlight,b.light)
            shape(c,shade,b.shade)
            if self.masai:
                self._pelage(c, 20., 33+yaw, coords=lambda x,y:(x/max(.7,u),y),
                              fade=lambda x,y:1-.30*np.clip((y-v*.25)/(v*.9),0,1))
            else:
                # White horizontal rump stripes follow the buttock, tapering
                # to points before the brown flank. They are clipped to skin.
                def bands(x,y):
                    left=-h*u-b.rump_width*.4
                    cutoff=left+32+12*np.cos((y+8)/15)
                    d=y-.16*(x-left)+3*np.sin((x-left)/15)
                    return ((np.cos(d*.64)>.05)&(x<cutoff)&(y>-r*.4)).astype(float),0.
                if yaw!=90:
                    paint_surface(c,bands,b.white,fade=1.)
            line(c,outline+[outline[0]],b.ink,1.8)

    def head_pose(self,p,yaw):
        b=self.b
        base=self.body_point(p,b.shoulder-9,-b.withers+22,0,yaw)
        vx,vy=rot((b.neck_reach,-b.neck_rise),p.nod+p.pitch)
        return base,add(base,project(vx,vy,0,yaw))

    def neck(self,c,p,yaw):
        b=self.b; base,head=self.head_pose(p,yaw)
        vx,vy=sub(head,base); L=math.hypot(vx,vy)
        a=math.degrees(math.atan2(vx,-vy))
        rest=math.hypot(b.neck_reach,b.neck_rise)
        D=b.neck_base*(.79 if yaw==90 else 1.); T=b.neck_top
        # Rigid neck in anatomical space, with a broad, blended root and
        # a slight S curve. Centre the raster on the neck to fit long rigs.
        # Rotation and longitudinal scale are part transforms, not repainting.
        back=[(-D-6,23),(-D-2,3),(-D*.78,-rest*.26),(-T*1.34,-rest*.58),
              (-T*1.16,-rest*.84),(-T,-rest-5)]
        throat=[(T,-rest-4),(T*1.10,-rest*.79),(T*1.38,-rest*.56),
                (D*.60,-rest*.26),(D*.80,2),(D*.48,22)]
        center=(0.,-rest*.50)
        # Scale along the neck axis to account for projection at yaw.
        sc=L/rest
        at=add(base,rot((0,center[1]*sc),a))
        with c.part('neck',anchor=center,at=at,degrees=a,scale_y=sc,
                    key=('giraffid_neck',b.name,yaw),parent='torso'):
            outline=back+throat+[(0,30)]
            shape(c,outline,b.coat)
            shape(c,[(T-2,-rest),(T*.85,-rest*.7),(D*.45,-rest*.3),
                     (D*.65,7),(D*.35,21),(2,22),(D*.13,-rest*.32),(0,-rest*.78)],b.shade)
            shape(c,[(-D*.7,-3),(-D*.55,-rest*.29),(-T*.9,-rest*.59),
                     (-T*.6,-rest*.88),(-T*.26,-rest*.9),(-T*.35,-rest*.55),
                     (-D*.29,-rest*.20),(-D*.34,2)],b.light)
            # Anatomical rest coordinates: the same patches in every pose.
            self._pelage(c, 17., 97+yaw, channel=.123,
                         coords=lambda x,y:(x*(1+.28*np.clip(-y/rest,0,1)),y),
                         dark='#60351e',light='#86502a')
            line(c,back[1:],b.ink,1.65); line(c,throat[:5],b.ink,1.65)
            if yaw!=90 and b.mane:
                # Continuous, short dorsal hair, with restrained serrations.
                edge=catmull_rom_path(back[1:],closed=False,steps=9)
                fringe=[]
                for j,pt in enumerate(edge):
                    tangent=unit(sub(edge[min(j+1,len(edge)-1)],edge[max(j-1,0)]))
                    outward=mul(perp(tangent),-1)
                    height=b.mane*(.55+.45*math.sin(math.pi*j/(len(edge)-1)))*(1+.18*math.sin(j*2.7))
                    fringe.append(add(pt,mul(outward,height)))
                c.poly(edge+fringe[::-1],b.mane_colour or b.shade,None)
                c.line(fringe,b.ink,.85)
        return head

    def horn(self,c,at,angle,yaw,sign):
        b=self.b; near=sign==1; H=b.horn_rise; R=b.horn_base
        lean=(-sign*2 if yaw==90 else -2.)
        with c.part('horn_near' if near else 'horn_far',at=at,degrees=angle,
                    key=('ossicone',b.name,yaw,sign),parent='head'):
            shape(c,[(-R,4),(-R*.78,-H*.54),(lean-R*.8,-H*.86),
                     (lean-R,-H),(lean,-H-2),(lean+R,-H),
                     (lean+R*.7,-H*.78),(R*.69,-H*.40),(R,4)],
                  b.horn if near or yaw==90 else b.shade,b.ink,1.25)
            c.oval((lean,-H),R*.96,R*.67,'#3e2b23',None)
            c.line([(-R*.45,-1),(lean-R*.31,-H*.72)],b.horn_light,.9)

    def head(self,c,p,at,yaw):
        b=self.b; L=b.head_length; W=b.head_width
        angle=(p.pitch+p.nod*.43+p.head_nod)*math.cos(math.radians(yaw))
        def A(q): return add(at,rot(q,angle))
        if yaw==0:
            # A compact sloping skull and heavy upper muzzle, not a horse's
            # horizontal snout. Eyes sit under the ossicone bases.
            skull=[(-14,-10),(-9,-21),(2,-23),(12,-18),(17,-7),
                   (L*.69,2),(L*.98,9),(L+1,18),(L-4,24),(L*.58,25),
                   (9,21),(-2,15),(-13,9),(-17,0)]
            muzzle=[(L*.61,8),(L*.95,9),(L+1,18),(L-4,24),(L*.61,24),(L*.42,18)]
            eyes=[(6,-5,False)]; nose=[(L-3,14)]; ears=[(-7,-16),(-10,-14)]
            horns=[(7,-21),(-5,-21)]
        elif yaw==90:
            skull=[(-W*.75,-18),(-W*.48,-23),(0,-24),(W*.48,-23),(W*.75,-18),
                   (W,-7),(W*.88,5),(W*.62,16),(W*.63,26),(W*.40,32),
                   (0,35),(-W*.40,32),(-W*.63,26),(-W*.62,16),(-W*.88,5),(-W,-7)]
            muzzle=[(-W*.59,19),(-W*.37,15),(0,17),(W*.37,15),(W*.59,19),
                    (W*.63,26),(W*.40,32),(0,35),(-W*.40,32),(-W*.63,26)]
            eyes=[(-W*.77,-5,False),(W*.77,-5,False)]; nose=[(-W*.33,23),(W*.33,23)]
            ears=[(W*.74,-14),(-W*.74,-14)]; horns=[(W*.43,-22),(-W*.43,-22)]
        else:
            skull=[(-W,-11),(-W*.65,-21),(0,-24),(W*.65,-18),(W*.92,-7),
                   (L*.57,4),(L*.74,13),(L*.70,23),(L*.46,29),(L*.14,27),
                   (-W*.42,17),(-W,7)]
            muzzle=[(L*.37,11),(L*.65,12),(L*.74,19),(L*.60,26),
                    (L*.34,29),(L*.12,25),(L*.07,19)]
            eyes=[(W*.78,-5,True),(-W*.34,-5,False)]; nose=[(L*.27,20),(L*.64,19)]
            ears=[(W*.65,-14),(-W*.78,-13)]; horns=[(W*.42,-21),(-W*.43,-22)]
        def ear(j):
            near=j==1; sign=-1 if near or yaw==0 else 1
            E=b.ear_length*(.82 if not near and yaw==0 else 1.)
            turn=p.ear*(1 if near else -1)
            with c.part('ear_near' if near else 'ear_far',at=A(ears[j]),degrees=angle+turn,
                        key=('giraffid_ear',b.name,yaw,j),parent='head'):
                # Sideways, open leaf-shaped pinnae.
                outer=[(0,3),(sign*E*.25,-E*.30),(sign*E*.64,-E*.48),
                       (sign*E,-E*.39),(sign*E*.94,-E*.12),
                       (sign*E*.64,E*.25),(sign*E*.32,E*.27)]
                inner=[(sign*E*.13,1),(sign*E*.47,-E*.25),(sign*E*.84,-E*.28),
                       (sign*E*.68,E*.08),(sign*E*.34,E*.16)]
                shape(c,outer,b.coat if near or yaw==90 else b.far,b.ink,1.5)
                shape(c,inner,'#e2c5a4' if near or yaw==90 else b.light)
                shape(c,[(sign*E*.15,0),(sign*E*.36,-E*.13),(sign*E*.56,-E*.09),
                         (sign*E*.32,E*.10)],b.shade)
        ear(0); self.horn(c,A(horns[0]),angle,yaw,-1)
        if yaw==90: ear(1)
        with c.part('head',at=at,degrees=angle,key=('giraffid_head',b.name,yaw,p.blink,round(p.jaw,2)),parent='neck'):
            shape(c,skull,b.coat)
            if self.masai:
                self._pelage(c,9.5,126+yaw,channel=.13,roughness=.105,dark='#69442c',light='#96613a')
                if yaw==90:
                    shape(c,[(-W*.48,-21),(0,-24),(W*.48,-21),(W*.58,-9),
                             (W*.31,7),(0,14),(-W*.31,7),(-W*.58,-9)],'#70503a')
                else:
                    shape(c,[(-7,-19),(1,-22),(9,-19),(12,-11),(9,-1),(1,3),(-6,-4)],'#70503a')
            else:
                # Okapi face: pale cheeks below dark cap and nasal bridge.
                if yaw==0:
                    shape(c,[(-13,-4),(-5,-8),(3,1),(13,7),(L*.63,13),
                             (L*.57,24),(9,21),(-2,15),(-13,8)],'#e5d7bf')
                elif yaw==90:
                    for sign in (-1,1):
                        shape(c,[(sign*W*.79,-4),(sign*W*.44,0),(sign*W*.30,12),
                                 (sign*W*.52,26),(sign*W*.80,13),(sign*W*.89,4)],'#e5d7bf')
                else:
                    shape(c,[(-W*.88,-5),(-W*.35,-6),(0,5),(L*.29,16),(L*.14,27),
                             (-W*.42,17),(-W,7)],'#e5d7bf')
            shape(c,muzzle,'#ac855d' if self.masai else '#65504a')
            line(c,skull+[skull[0]],b.ink,1.65)
            for x,y in nose:
                c.oval((x,y),2.6,1.9,b.ink,None,angle=-18 if yaw!=90 else 0)
            if yaw==0:
                line(c,[(L*.48,19+p.jaw*.3),(L*.78,22),(L,19)],b.ink,.95)
            else:
                line(c,[(nose[0][0]-3,nose[0][1]+6+p.jaw*.3),
                        (sum(x for x,y in nose)/len(nose),max(y for x,y in nose)+7),
                        (nose[-1][0]+3,nose[-1][1]+6)],b.ink,.95)
            for x,y,far in eyes:
                rx=2.6 if far else 3.5; ry=1.9 if far else 2.5
                # Narrow dark eye and lid. No bright circular eye socket.
                if p.blink:
                    line(c,[(x-rx,y),(x,y+1),(x+rx,y)],b.ink,1.35)
                else:
                    c.oval((x,y),rx+.9,ry+.60,'#bd986d' if self.masai else '#cdbca8',None,angle=-9)
                    c.oval((x,y),rx,ry,'#37241c',b.ink,.85,angle=-9)
                    c.disk((x-.9,y-.65),.65,'#e8d5ba',None)
                    line(c,[(x-rx-1,y-1),(x,y-ry-.6),(x+rx+.5,y-1.3)],b.ink,1.2)
        if yaw!=90: ear(1)
        self.horn(c,A(horns[1]),angle,yaw,1)

    def tail(self,c,p,yaw):
        b=self.b; at=self.body_point(p,-b.hip-11,-b.rump+5,0,yaw)
        L=b.tail_length; sc=math.cos(math.radians(yaw))
        with c.part('tail',at=at,degrees=p.tail*sc,key=('giraffid_tail',b.name,yaw),parent='torso'):
            shape(c,[(2,-2),(-5*sc-1,0),(-8*sc-1,L*.31),(-6*sc,L*.68),
                     (-4*sc,L*.88),(0,L*.86),(0,L*.45),(4,2)],b.coat,b.ink,1.1)
            shape(c,[(-5*sc,L*.76),(-11*sc-3,L*.90),(-9*sc-3,L*1.03),
                     (-3,L*1.14),(4,L*1.08),(4,L*.89)],'#30211a',b.ink,1.1)

    def leg(self,c,anim,i,n,p,name,yaw):
        # Keep the family's existing contact targets and articulated solver.
        b=self.b; fore=name.endswith('fore'); near=name.startswith('near')
        pts,_,_,z,angle=self.leg_geometry(anim,i,n,p,name)
        points=[add(p.origin,project(x-p.origin[0],y-p.origin[1],z*(.77+.13*j),yaw))
                for j,(x,y) in enumerate(pts)]
        col=b.coat if near or yaw==90 else b.far; hi=b.light if near or yaw==90 else b.shade
        width=b.leg_bulk*(1 if near or yaw==90 else .88)
        radii=(13.,6.8,4.5,3.9) if fore else (17.,8.4,4.8,3.9)
        parent='torso'
        for j,label in enumerate(('upper','middle','cannon')):
            namej=name+'_'+label
            color=col if j<2 or not self.masai else '#d3b48c'
            def markings(scene,left,right,L,j=j):
                if self.masai:
                    # Smaller, more muted markings on the distal limb. They
                    # are painted into the same locally scaled limb raster.
                    self._pelage(scene,(12.0,8.5,6.0)[j], 180+17*j+(0 if fore else 53)+(0 if near else 113),
                                  fade=lambda x,y: (1. if j==0 else .89 if j==1 else .64*(1-.80*np.clip(y/L,0,1))),
                                  dark='#8a5732',light='#b17a4b',channel=.13,roughness=.11)
                else:
                    def bands(x,y):
                        # White bars widen toward the upper hind leg and
                        # rotate with the segment. Dark socks at the hooves.
                        wave=np.cos((y+1.7*np.sin(x*.36))*(.54 if j==0 else .78))
                        if j==2:
                            cover=((y<L*.82)&(wave>-.45)).astype(float)
                        elif fore:
                            cover=((y>L*.40)&(wave>-.05)).astype(float)
                        else:
                            cover=(wave>-.12).astype(float)
                        return cover,0.
                    paint_surface(scene,bands,b.white)
            limb_segment(c,namej,points[j],points[j+1],radii[j]*width,radii[j+1]*width,
                         color,hi,b.ink,parent=parent,extension=6 if j==0 else 0,
                         markings=markings,mark_key=('giraffid',b.name,fore,near,j,yaw))
            parent=namej
        hoof(c,name+'_hoof',points[-1],angle*math.cos(math.radians(yaw)),b.hoof_scale,
             near,fore,'#53443c',b.light,b.ink,height=1.05,
             view='front' if yaw==90 else 'quarter' if yaw else 'side',parent=parent)
