"""Cervid coats, heads and spatial antlers on the articulated ungulate rig."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.rig import add, sub, rotate_point as rot, smooth_track, frame_phase
from ...core.curves import catmull_rom_path
from ._antelope_family import Antelope, AntelopeArt, IMPALA, KUDU, ROWS, LOOPS, shape, line, project
from ._quadruped_contours import sweep
from . import _art_cast_kit as K


# Coordinates are forward, down, outward from one antler socket. The opposite
# socket reflects the lateral coordinate. Project the same anatomy in all views.
@dataclass(frozen=True)
class Rack:
    beam: tuple
    radii: tuple
    tines: tuple = ()
    palm: tuple = ()


DEER_RACK = Rack(
    ((0, 0, 0), (-5, -17, 10), (-16, -34, 23), (-9, -50, 34),
     (13, -59, 38), (30, -72, 32)),
    (3.8, 3.6, 3.2, 2.7, 1.8, .2),
    (((-5, -17, 10), (12, -26, 9), (21, -46, 3)),
     ((-16, -34, 23), (-26, -55, 16), (-25, -80, 13)),
     ((-9, -50, 34), (-11, -71, 29), (-3, -93, 27)),
     ((13, -59, 38), (19, -75, 51), (24, -86, 56))))
ELK_RACK = Rack(
    ((0, 0, 0), (-9, -20, 10), (-30, -40, 25), (-58, -59, 44),
     (-83, -85, 61), (-104, -111, 73)),
    (5.5, 5.1, 4.6, 3.9, 2.7, .25),
    (((-9, -20, 10), (17, -31, 8), (38, -58, 3)),
     ((-30, -40, 25), (-8, -60, 16), (5, -90, 13)),
     ((-58, -59, 44), (-35, -81, 34), (-29, -118, 31)),
     ((-83, -85, 61), (-65, -109, 53), (-58, -140, 50)),
     ((-83, -85, 61), (-98, -110, 82), (-95, -137, 90))))
MOOSE_RACK = Rack(
    ((0, 0, 0), (-5, -11, 16), (-16, -25, 33), (-24, -40, 55)),
    (6.1, 5.5, 5., 4.),
    (),
    # Broad fan between the brow and the rear edge. Tips are part of the
    # palm silhouette, not separate solid rods attached to its rim.
    ((-13, -20, 28), (3, -24, 40), (19, -33, 44),
     (31, -49, 39), (30, -56, 41), (13, -48, 54),
     (18, -70, 53), (16, -76, 56), (3, -63, 66),
     (2, -88, 70), (-2, -94, 73), (-14, -77, 79),
     (-23, -102, 87), (-29, -103, 90), (-33, -83, 94),
     (-48, -94, 106), (-55, -91, 112), (-48, -73, 103),
     (-69, -73, 119), (-73, -68, 121), (-62, -59, 108),
     (-76, -53, 121), (-77, -47, 120), (-60, -40, 99),
     (-72, -34, 102), (-68, -29, 97), (-49, -27, 76),
     (-35, -20, 55), (-22, -18, 33)))
REINDEER_RACK = Rack(
    ((0, 0, 0), (-14, -24, 12), (-27, -52, 26), (-23, -80, 40),
     (-4, -99, 46), (24, -110, 50)),
    (4.8, 4.5, 4., 3.4, 2.7, .25),
    (((-14, -24, 12), (13, -23, 7), (36, -38, 1)),
     ((13, -23, 7), (24, -13, 18), (38, -12, 27)),
     ((-27, -52, 26), (-7, -68, 19), (12, -79, 17)),
     ((-23, -80, 40), (-35, -104, 53), (-29, -125, 66)),
     ((-4, -99, 46), (3, -123, 34), (15, -137, 29)),
     ((24, -110, 50), (32, -123, 60), (39, -134, 73))))


# Keep species scale and coat separate from the antler topology. All four
# retain the same inherited joint solver and animation vocabulary.
WHITE_TAILED_DEER = replace(IMPALA, name='white_tailed_deer',
    coat='#b17b50', light='#d3a173', shade='#805738', far='#906344',
    ink='#453126', white='#f5e8d4', horn='#b99c77', horn_light='#e2ccb0',
    hip=51., shoulder=39., rump=30., withers=31., belly=24.,
    chest_width=19., rump_width=20., neck_rise=43., neck_reach=17.,
    neck_base=18., neck_top=11., head_length=30., head_width=13., head_depth=.90,
    ear_length=23., ear_breadth=1.30, tail_length=26., coat_pattern='deer',
    face_pattern='deer', face_markings=True, pale_belly=True,
    stride=19., attack_pitch=44., frame_size=(464, 380))
ELK = replace(KUDU, name='elk', coat='#ad8b65', light='#cfac80', shade='#74543b',
    far='#8a684b', ink='#3d2c22', white='#dfc8a1', horn='#b79972', horn_light='#e0c7a3',
    hip=72., shoulder=53., rump=39., withers=48., belly=35., chest_width=29., rump_width=25.,
    neck_rise=57., neck_reach=18., neck_base=27., neck_top=16., head_length=39., head_width=17.,
    head_depth=1.02, ear_length=24., ear_breadth=1.23, mane=0., tail_length=13.,
    coat_pattern='elk', face_pattern='elk', face_markings=True, pale_belly=False,
    leg_lengths=(49., 48.), hind_lengths=(51., 46.), cannon=30., leg_bulk=1.12,
    hoof_scale=.88, stride=23., attack_pitch=44., frame_size=(550, 480))
MOOSE = replace(ELK, name='moose', coat='#594238', light='#7b6050', shade='#3d3029',
    far='#48352d', ink='#2c2421', white='#a88b76', horn='#bda583', horn_light='#e5cfae',
    hip=80., shoulder=57., rump=37., withers=65., belly=39., chest_width=36., rump_width=30.,
    neck_rise=37., neck_reach=37., neck_base=35., neck_top=22.,
    head_length=52., head_width=24., head_depth=1.24, ear_length=26., ear_breadth=1.14,
    tail_length=12., coat_pattern='moose', face_pattern='moose', leg_lengths=(57., 53.),
    hind_lengths=(56., 54.), cannon=36., leg_bulk=1.32, hoof_scale=1.12,
    stride=24., run_stride=1.43, run_lift=1.65, run_bob=5., attack_pitch=35., frame_size=(580, 485))
REINDEER = replace(ELK, name='reindeer', coat='#8e8070', light='#b2a28b', shade='#61564d',
    far='#73695d', ink='#3a312b', white='#e7dfca', horn='#ad8f72', horn_light='#d5bda1',
    hip=60., shoulder=48., rump=36., withers=43., belly=32., chest_width=29., rump_width=24.,
    neck_rise=40., neck_reach=24., neck_base=29., neck_top=16., head_length=34., head_width=16.,
    head_depth=.96, ear_length=17., ear_breadth=1.38, tail_length=17.,
    coat_pattern='reindeer', face_pattern='reindeer', leg_lengths=(38., 38.), hind_lengths=(39., 37.),
    cannon=25., leg_bulk=1.08, hoof_scale=1.05, stride=19., run_stride=1.46,
    run_lift=1.70, attack_pitch=36., frame_size=(510, 435))
RACKS = {'white_tailed_deer': DEER_RACK, 'elk': ELK_RACK, 'moose': MOOSE_RACK, 'reindeer': REINDEER_RACK}


class CervidArt(AntelopeArt):
    NOTICE_MARK = False
    # More intermediate samples for the head-lowering and charge clips.
    ROWS = [(row, n * 2, ms // 2) if row in ('graze', 'attack_side', 'walk') else (row, n, ms)
            for row, n, ms in ROWS]

    def __init__(self, profile, metadata):
        super().__init__(profile, metadata)
        b = self.b
        # The interaction body includes the standing head but not the antlers.
        # A seasonal antler change must not alter the collision body.
        self.BODY_BOX = (round(self.CENTER - b.hip - 19),
                         round(self.GROUND - sum(b.leg_lengths) - b.cannon - b.withers - b.neck_rise - 8),
                         round(self.CENTER + b.shoulder + b.neck_reach + b.head_length),
                         round(self.GROUND + 1))

    def pose(self, anim, i, n):
        p = super().pose(anim, i, n)
        if anim == 'graze' and self.b.name in ('moose','elk'):
            t = frame_phase(i,n,True)
            k = smooth_track(t,[(0,0),(.24,1),(.73,1),(1,0)])
            p.nod -= (27 if self.b.name=='moose' else 18)*k
        if self.b.name=='white_tailed_deer' and anim in ('run','notice'):
            p.tail += 35 if anim=='run' else 45*math.sin(math.pi*frame_phase(i,n,False))
        return p

    def horn(self, c, at, angle, yaw, sign):
        b = self.b; rack = RACKS[b.name]
        near = sign == 1
        fill = b.horn if near or yaw == 90 else {'white_tailed_deer':'#9e805f', 'elk':'#998061', 'moose':'#9b866a', 'reindeer':'#907660'}[b.name]
        highlight = b.horn_light if near or yaw == 90 else b.horn
        P = lambda p: project(p[0], p[1], sign*p[2], yaw)
        # Keep each full antler as one rigid head child. Paint the outer
        # outlines first, then the fills so branch roots have no ink seams.
        beam = [P(p) for p in rack.beam]
        paths = [(beam, rack.radii)]
        for tine in rack.tines:
            radius = 2.7 if b.name == 'white_tailed_deer' else 3.6
            paths.append(([P(p) for p in tine], (radius, radius*.68, .18)))
        contours = [sweep(pts, widths) for pts, widths in paths]
        palm = catmull_rom_path([P(p) for p in rack.palm], steps=5) if rack.palm else []
        with c.part('horn_near' if near else 'horn_far', at=at, degrees=angle,
                    key=('antler', yaw, sign), parent='head'):
            for contour in contours:
                c.poly(contour, fill, b.ink, 1.35)
            if palm:
                c.poly(palm, fill, b.ink, 1.45)
            for contour in contours:
                c.poly(contour, fill, None)
            if palm:
                c.poly(palm, fill, None)
                # Restrained surface ridges follow the palm into its tines.
                for tip in (rack.palm[4], rack.palm[10], rack.palm[13], rack.palm[16], rack.palm[19]):
                    start = P(rack.beam[-1]); end = P(tip)
                    line(c, [start, ((start[0]+end[0])*.5, (start[1]+end[1])*.5-3),
                             (start[0]*.22+end[0]*.78, start[1]*.22+end[1]*.78)], highlight, .8)
            line(c, [(x-.85, y+.25) for x, y in beam[:-1]], highlight, 1.0)
            for pts, _ in paths[1:]:
                line(c, [(x-.5, y+.35) for x, y in pts[:-1]], highlight, .7)

    def body_markings(self, c, yaw):
        b = self.b; h,s,r,w,v = b.hip,b.shoulder,b.rump,b.withers,b.belly
        if yaw == 90:
            return
        u = math.cos(math.radians(yaw)); x=-h*u; shoulder=s*u
        if b.name in ('white_tailed_deer','elk','reindeer'):
            # Small white tail patch on deer, large buff rump on elk,
            # restrained pale hindquarter on caribou.
            extent = 14 if b.name=='white_tailed_deer' else 31 if b.name=='elk' else 19
            shape(c, [(x-9,-r+10),(x+4,-r+8),(x+extent,-r+16),
                      (x+extent*.65,0),(x+7,v-12),(x-9,8)], b.white)
        if b.name == 'moose':
            # A dark shaggy shoulder contrasts with the lighter flank.
            shape(c, [(shoulder-26,-w+12),(shoulder-6,-w+6),(shoulder+9,-w+15),
                      (shoulder+11,0),(shoulder+3,v-2),(shoulder-14,v-9),
                      (shoulder-25,-4)], b.shade)

    def tail(self,c,p,yaw):
        b=self.b; sc=math.cos(math.radians(yaw)); L=b.tail_length
        at=self.body_point(p,-b.hip-9,-b.rump+12,0,yaw)
        # Flag-shaped deer tail, short rounded elk/moose/reindeer tail.
        width = 8.5 if b.name=='white_tailed_deer' else 6.0
        with c.part('tail',at=at,degrees=(p.tail+(32 if b.name=='white_tailed_deer' else 0))*sc+p.pitch,
                    key=('tail',yaw),parent='torso'):
            shape(c,[(1,-3),(-width*.75,1),(-width,L*.38),(-width*.58,L*.8),
                     (-width*.20,L),(width*.36,L*.78),(width*.60,L*.35),(4,0)], b.coat,b.ink,1.3)
            if b.name!='moose':
                shape(c,[(-width*.30,2),(-width*.66,L*.42),(-width*.32,L*.86),
                         (0,L-1),(width*.31,L*.65),(width*.15,L*.16)],b.white)

    def face_markings(self,c,yaw,scaled):
        b=self.b; L=b.head_length; W=b.head_width
        def patch(pts, col):shape(c,scaled(pts),col)
        if yaw==0:
            if b.name=='white_tailed_deer':
                patch([(-3,-10),(8,-12),(14,-7),(13,0),(5,2),(0,-3)],b.white)
                patch([(-10,8),(5,9),(L*.52,15),(L*.76,18),(L*.64,22),(3,15)],b.white)
            else:
                patch([(-9,-18),(6,-19),(14,-10),(L*.54,4),(L*.85,11),(L*.79,16),
                       (L*.52,10),(6,1),(-6,-5)], b.shade)
        elif yaw==90:
            for side in (-1,1):
                patch([(side*W*.48,-13),(side*W*.95,-10),(side*W,-3),
                       (side*W*.75,3),(side*W*.46,-2)], b.white if b.name=='white_tailed_deer' else b.shade)
            if b.name!='white_tailed_deer':
                patch([(-W*.36,-22),(W*.36,-22),(W*.27,-8),(W*.41,12),(0,24),(-W*.41,12)],b.shade)
        else:
            patch([(-W*.78,-13),(-W*.20,-13),(W*.16,-5),(W*.02,1),(-W*.46,5),(-W*.8,-1)],
                  b.white if b.name=='white_tailed_deer' else b.shade)
            if b.name!='white_tailed_deer':
                patch([(0,-22),(W*.54,-17),(W*.51,-7),(L*.48,10),(L*.58,18),
                       (L*.33,15),(W*.02,1)],b.shade)

    def neck(self,c,p,yaw):
        # Use the common deforming neck and the same head socket. A narrow
        # ruff overlays it only on the species with contrasting neck hair.
        head=super().neck(c,p,yaw)
        b=self.b
        if b.name not in ('elk','reindeer'):return head
        base,_=self.head_pose(p,yaw)
        vx,vy=sub(head,base); L=math.hypot(vx,vy); a=math.degrees(math.atan2(vx,-vy))
        D,T=b.neck_base,b.neck_top
        Q=lambda x,y:rot((x,y),a)
        col=b.shade if b.name=='elk' else b.white
        with c.part('neck_ruff',at=base,key=('neck_ruff',yaw,round(L,4),round(a,4),round(p.pitch,4)),parent='neck'):
            shape(c,[Q(-T*.58,-L+3),Q(T*.59,-L+3),Q(T*.77,-L*.66),
                     Q(D*.64,-L*.34),rot((D*.54,5),p.pitch),rot((D*.37,18),p.pitch),
                     rot((D*.12,13),p.pitch),rot((-D*.16,19),p.pitch),rot((-D*.39,10),p.pitch),
                     Q(-D*.54,-L*.31),Q(-T*.68,-L*.65)],col)
            for i in range(4):
                y=-L*(.21+i*.16); x=(i%2-.5)*T*.9
                line(c,[Q(x-3,y-6),Q(x,y),Q(x-2,y+5)],b.light if b.name=='elk' else '#c5b9a3',1.0)
        return head

    def head(self,c,p,at,yaw):
        if self.b.name!='moose':
            return super().head(c,p,at,yaw)
        b=self.b
        angle=(p.nod*.76+p.pitch+p.head_nod)*math.cos(math.radians(yaw))
        A=lambda x,y:add(at,rot((x,y),angle))
        # The moose has a deep pendulous muzzle, smaller eyes, and a hairy
        # throat bell. Reuse the head socket and rack painter of the family.
        if yaw==0:
            outline=[(-23,-4),(-20,-21),(-6,-29),(11,-25),(23,-14),
                     (37,-7),(51,-2),(59,7),(60,19),(56,28),(43,32),
                     (28,28),(16,22),(0,19),(-16,12)]
            muzzle=[(25,2),(39,-4),(52,0),(58,8),(59,20),(54,27),(43,30),(29,23),(23,14)]
            forehead=[(-16,-18),(-6,-25),(8,-23),(21,-12),(29,-5),(12,-8),(4,-13),(-7,-12)]
            cheek=[(-19,-1),(-7,-6),(7,2),(20,16),(15,22),(0,16),(-13,11)]
            eyes=[(9,-9,3.4)]; noses=[(51,9,4.4,2.3)]
            mouth=[(31,23),(43,26),(54,24),(58,20)]
            ears=[((-12,-15),-1),((-5,-17),-1)]
            horns=[(-8,-24),(6,-26)]
            bell=[(-18,13),(-5,14),(-4,26),(-1,37),(-5,46),(-14,43),(-22,30),(-23,19)]
        elif yaw==90:
            outline=[(-22,-15),(-14,-26),(0,-30),(14,-26),(22,-15),(25,-1),
                     (20,13),(21,27),(14,38),(0,40),(-14,38),(-21,27),(-20,13),(-25,-1)]
            muzzle=[(-19,15),(-15,9),(0,7),(15,9),(19,15),(20,28),(12,36),(0,38),(-12,36),(-20,28)]
            forehead=[(-18,-16),(-9,-25),(0,-27),(9,-25),(18,-16),(12,-11),(0,-14),(-12,-11)]
            cheek=[(-21,0),(-13,8),(0,19),(13,8),(21,0),(18,19),(0,30),(-18,19)]
            eyes=[(-17,-7,3.2),(17,-7,3.2)]; noses=[(-11,20,4.2,2.6),(11,20,4.2,2.6)]
            mouth=[(-15,32),(0,35),(15,32)];ears=[((19,-15),1),((-19,-15),-1)]
            horns=[(15,-24),(-15,-24)]
            bell=[(-9,25),(9,25),(12,40),(5,51),(-3,50),(-12,39)]
        else:
            outline=[(-27,-10),(-18,-26),(-2,-30),(15,-24),(27,-13),(38,-3),
                     (47,8),(47,22),(39,32),(24,36),(9,28),(-8,22),(-23,11)]
            muzzle=[(9,9),(21,2),(34,2),(43,10),(46,22),(38,31),(24,34),(11,27),(7,18)]
            forehead=[(-22,-16),(-13,-25),(0,-26),(15,-20),(24,-11),(12,-13),(1,-17),(-10,-13)]
            cheek=[(-24,0),(-13,-4),(-2,3),(11,15),(14,27),(1,23),(-16,16)]
            eyes=[(-8,-8,3.4),(21,-10,2.5)];noses=[(24,13,4.2,2.5),(38,11,3.4,2.)]
            mouth=[(13,25),(26,30),(39,26),(45,21)];ears=[((17,-16),1),((-19,-16),-1)]
            horns=[(13,-24),(-12,-26)]
            bell=[(-17,15),(-4,17),(5,29),(4,41),(-3,47),(-15,41),(-23,29)]
        self.horn(c,A(*horns[0]),angle,yaw,-1)
        def ear(j):
            root,d=ears[j]; E=b.ear_length*(.86 if j==0 and yaw==0 else 1.)
            with c.part('ear_far' if j==0 else 'ear_near',at=A(*root),degrees=angle+(-1 if j==0 else 1)*p.ear,
                        parent='head',key=('moose_ear',yaw,j)):
                pts=[(0,3),(d*E*.22,-E*.39),(d*E*.76,-E*.68),(d*E*1.02,-E*.60),
                     (d*E*.96,-E*.26),(d*E*.60,1),(d*E*.23,6)]
                shape(c,pts,b.far if j==0 and yaw!=90 else b.coat,b.ink,1.4)
                shape(c,[(d*E*.2,0),(d*E*.42,-E*.30),(d*E*.82,-E*.50),
                         (d*E*.83,-E*.31),(d*E*.50,0)],'#9d8170')
        ear(0)
        if yaw==90:ear(1)
        with c.part('throat_bell',at=at,degrees=angle,key=('bell',yaw),parent='head'):
            shape(c,bell,b.shade,b.ink,1.3)
        with c.part('head',at=at,degrees=angle,key=('moose_head',yaw,p.blink,round(p.jaw,2)),parent='neck'):
            shape(c,outline,b.coat,b.ink,1.8)
            shape(c,forehead,b.light)
            shape(c,cheek,b.shade)
            shape(c,muzzle,'#8d7160')
            for x,y,rx,ry in noses:c.oval((x,y),rx,ry,b.ink,None,angle=-17 if yaw==0 else 0)
            line(c,mouth,b.ink,1.3)
            if p.jaw>.2:
                line(c,[(x,y+min(p.jaw*.25,2.5)) for x,y in mouth],b.shade,.9)
            for x,y,r in eyes:
                if p.blink:line(c,[(x-r,y),(x,y+1),(x+r,y)],b.ink,1.25)
                else:
                    c.oval((x,y),r+1.,r*.87,b.shade,None)
                    c.oval((x,y),r,r*.76,b.ink,None)
                    c.disk((x-.65,y-.6),.65,'#e3d6bc',None)
        if yaw!=90:ear(1)
        self.horn(c,A(*horns[1]),angle,yaw,1)


def make_art(profile, label, size, mass, description):
    meta=K.enemy_metadata(profile.name,label,'Quadruped',size,mass,'Walk',
                          ['animal','cervid','quadruped','antlered','no_hands'],description)
    meta['tags']=['animal','cervid']
    meta['actions']={'default_preset':'peaceful'}
    for row in ('run','turnaround','graze'):
        meta['animation_bindings']['locomotion.'+row]={'animation':row,'events':[]}
    return CervidArt(profile,meta)
