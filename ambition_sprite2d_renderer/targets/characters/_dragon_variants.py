"""Additional dragon body plans: independent hydra necks and quadrupedal wyvern gait.

The existing dragon family supplies scale, axial, skull and leg art; these
variants own the additional anatomical topology and pose authoring. No damage,
regrowth, flight physics or hitbox logic is encoded in the artwork.
"""
from __future__ import annotations

import math

from ...authoring.part_scene import PartScene
from ...authoring.rig import (
    add, direction_degrees as angle, frame_phase, lerp, lerp_point, lerp_tuple, mul,
    rotate_point as rot, smooth_track, smoothstep, sub,
)
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...core.curves import bezier
from ...core.slash_envelope import convex_hull
from ._dragon_family import (DragonArt, DragonPalette, WingedDragonPalette, GROUND_ROWS, LOOPS, STANCE,
                             TAIL_LENGTHS, TAIL_RADII, NECK_LENGTHS, NECK_RADII,
                             shape, line, chain, reflect_local_y)

HYDRA = DragonPalette(ink='#263532',
                skin='#52765a', light='#8dac73', shade='#345347',
                far='#3b5b4b', far_light='#71936e', belly='#c3b879',
                belly_dark='#8f8650', horn='#e5d5a4', horn_dark='#8b7754',
                eye='#efa74a')
WYVERN = WingedDragonPalette(ink='#303042',
                 skin='#596980', light='#8d9eb0', shade='#3e495f',
                 far='#414e67', far_light='#6c809b', belly='#b9aa91',
                 belly_dark='#857b74', horn='#e5d8bd', horn_dark='#9b8a7b',
                 membrane='#a98161', membrane_light='#d6b18b',
                 membrane_dark='#705668', eye='#f4b24e')


def _tail(art,c,root,pitch,w,view,recoil,dead,barb=False):
    f=view=='front'; q=view=='quarter'
    origin=add(root,rot((0,8) if f else (-65 if q else -72,3),pitch))
    directions=(175,182,195,209,222,228,241) if f else (
        (186,193,215,238,255,269,286) if q else (165,170,182,197,211,224,233))
    directions=[a+pitch+5*math.sin(w-j*.55)+recoil*(22-6*j)+dead*(-12+3*j)
                for j,a in enumerate(directions)]
    lengths=tuple(x*.48 for x in TAIL_LENGTHS) if f else TAIL_LENGTHS
    points=chain(origin,lengths,directions)
    for j in reversed(range(len(lengths))):
        art.axial(c,f'tail_{j}',points[j],points[j+1],TAIL_RADII[j],TAIL_RADII[j+1],
                  f'tail_{j-1}' if j else 'torso',True)
    if barb:
        p=art.p
        with c.part('tail_barb',at=points[-1],degrees=directions[-1],parent='tail_6',key='tail_barb'):
            reflect_local_y(c)
            shape(c,[(-11,-5),(2,-7),(7,-13),(19,-14),(30,-4),(24,-2),
                     (9,2),(4,10),(-3,6),(-11,4)],p.horn_dark,p.ink,1.7)
            line(c,[(-5,-3),(8,-4),(18,-10),(25,-5)],p.horn,1.6)


def _leg_specs(view):
    if view=='front':
        return [('far_hind',(-43,7),-50,-18,False,False),('near_hind',(43,7),50,-18,False,True),
                ('far_fore',(-30,8),-34,0,True,False),('near_fore',(30,8),34,0,True,True)]
    q=view=='quarter'
    return [('far_hind',(-59 if not q else -52,7),-65,-11,False,False),
            ('far_fore',(57 if not q else 59,0),68,-11,True,False),
            ('near_hind',(-58 if not q else -38,4),-63 if not q else -41,0,False,True),
            ('near_fore',(55 if not q else 27,1),64 if not q else 34,0,True,True)]


def _draw_leg(art,c,spec,root,pitch,t,anim,view,airborne,dead,attack=0.):
    name,top,x,depth,fore,near=spec
    sh=add(root,rot(top,pitch)); cx=art.FRAME_SIZE[0]/2
    lift=pa=0.
    if anim in ('walk','run'):
        off=(.5 if fore else 0.)+(.5 if not near else 0.)
        x,lift,pa=sample_step(t+off,x,20. if anim=='walk' else 32.,
                              19. if anim=='walk' else 30.,stance=STANCE,pitch_per_lift=.4)
    target=(cx+x,art.GROUND-12.+depth-lift)
    if airborne:
        target=add(sh,(-19 if fore else 8,40 if fore else 34));pa=-22 if fore else 13
    elif dead:
        target=(cx+x+(30 if fore else -25)*dead,art.GROUND-12.+depth-2*dead);pa=8*dead
    elif anim=='attack_side' and fore and near:
        target=add(target,(35*attack,-30*attack));pa=12*attack
    art.leg(c,name,sh,target,fore,near,view,pa)


# Each head owns its own fixed-length neck and independently posed jaw.
HYDRA_NECKS = (
    ((-46,-33),(48.,52.,50.,42.),(-151.,-145.,-90.,-54.)),
    ((-20,-43),(59.,62.,58.,49.),(-133.,-93.,-113.,-45.)),
    ((2,-45),(65.,65.,65.,50.),(-108.,-73.,-102.,-40.)),
    ((29,-38),(58.,61.,58.,46.),(-61.,-86.,-57.,-34.)),
    ((56,-26),(47.,53.,48.,45.),(-31.,-26.,-63.,-20.)),
)
HYDRA_RADII = (20.,17.,14.,11.,9.5)
HYDRA_DRAW_ORDER = (0,4,1,3,2)
HYDRA_CONTACT = (8, 11, 14, 17, 20)
HYDRA_SWEEP = (
    ((40., -20., 38., 48.), 34.),
    ((15., -35., 15., 37.), 17.),
    ((-94., -48., -28., 17.), -4.),
    ((-57., -14., 31., 39.), 22.),
    ((35., -35., 41., 39.), 31.),
)


class HydraArt(DragonArt):
    TARGET_NAME = 'hydra'
    DISPLAY_NAME = 'Hydra'
    FRAME_SIZE = (760, 540)
    GROUND = 493.
    BODY_BOX = (280, 312, 480, 494)
    ATTACK_FRAMES = 32
    FRAME_MS = 65

    def __init__(self):
        timings = {'windup': (8, self.FRAME_MS), 'attack_side': (self.ATTACK_FRAMES, self.FRAME_MS)}
        rows = tuple((row, *timings.get(row, (count, ms))) for row, count, ms in GROUND_ROWS)
        super().__init__(HYDRA, ground_rows=rows)
        self.ACTOR_METADATA['body']['traits'] = ['fantasy','beast','dragon','hydra','quadruped','no_hands']
        self.ACTOR_METADATA['tags'] = self.ACTOR_METADATA['body']['traits']
        self.ACTOR_METADATA['authoring_description'] = 'A five-headed swamp hydra with four clawed legs. Each serpentine neck and jaw is independently articulated.'
        self.ACTOR_METADATA['gameplay_description'] = 'Each head bites in turn. The first and fifth heads strike low, and the center head strikes high.'
        self.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events'] = [
            {'t': f / self.ATTACK_FRAMES, 'event': event, 'source': f'hydra.head{i}'}
            for i, start in enumerate(HYDRA_CONTACT)
            for f, event in ((start, 'hitbox_active_start'), (start + 2, 'hitbox_active_end'))
        ]

    def bite_hitbox(self):
        frames = [{'poly': []} for _ in range(self.ATTACK_FRAMES)]
        for j, first in enumerate(HYDRA_CONTACT):
            for i in (first, first + 1):
                t = frame_phase(i, self.ATTACK_FRAMES, False)
                pose = self.state('attack_side', t)
                root = (self.FRAME_SIZE[0] / 2, self.GROUND - 82. + pose.bob)
                points, pitch, jaw = self.neck_pose(j, root, pose.pitch, t, 'attack_side', 'side', 0.)
                at = points[-1]
                jaw_at = add(at, rot((-4, 8), pitch))
                upper = ((15, -16), (38, -14), (48, 2), (38, 13), (14, 12))
                lower = ((14, -6), (43, 0), (36, 12), (12, 15))
                frames[i]['poly'] = convex_hull([add(at, rot(p, pitch)) for p in upper] +
                                                 [add(jaw_at, rot(p, pitch + jaw)) for p in lower])
        return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}

    def hydra_head(self,c,name,at,d,view,jaw,blink,parent):
        p=self.p; front=view=='front'; q=view=='quarter'
        H=lambda pt:add(at,rot(pt,d))
        if front:
            jaw_at=H((0.,8.))
            with c.part(name+'_jaw',at=jaw_at,degrees=d+jaw*.25,parent=name,key=('hydra_jaw','front')):
                shape(c,[(-19,-5),(-19,10),(-11,18),(0,19),(11,18),(19,10),(19,-5)],p.belly,p.ink,1.45)
                c.poly([(-17,0),(-10,0),(-13,8)],p.horn,p.ink,.6)
                c.poly([(17,0),(10,0),(13,8)],p.horn,p.ink,.6)
            with c.part(name,at=at,degrees=d,parent=parent,key=('hydra_head',view,blink)):
                for s in (-1,1):
                    shape(c,[(s*18,-10),(s*26,-17),(s*25,-32),(s*17,-27),(s*11,-13)],p.horn_dark,p.ink,1.1)
                shape(c,[(-24,-10),(-18,-25),(-7,-29),(0,-24),(7,-29),(18,-25),(24,-10),
                         (26,4),(16,16),(0,19),(-16,16),(-26,4)],p.skin,p.ink,1.7)
                shape(c,[(-16,-21),(0,-17),(16,-21),(11,-9),(0,-6),(-11,-9)],p.light)
                for s in (-1,1):
                    self.eye(c,(s*13,-7),s*20,blink,small=True)
                    c.poly([(s*22,-17),(s*8,-13),(s*5,-6),(s*22,-10)],p.shade,p.ink,.8)
                    c.oval((s*7,9),2.8,1.7,p.ink,None)
                line(c,[(-17,16),(0,12),(17,16)],p.ink,1.3)
                for s in (-1,1):c.poly([(s*16,15),(s*21,14),(s*19,23)],p.horn,p.ink,.65)
            return
        end=36 if q else 43
        with c.part(name+'_jaw',at=H((-4,8)),degrees=d+jaw,parent=name,key=('hydra_jaw',view)):
            shape(c,[(-15,-5),(-7,-8),(end-8,-5),(end,0),(end-7,10),(7,15),(-12,11)],p.belly,p.ink,1.4)
            shape(c,[(-9,-5),(end-4,-1),(end-12,6),(5,9),(-7,5)],'#512f35',p.ink,.8)
            for x in (9,25):c.poly([(x-3,2),(x+3,2),(x,-5)],p.horn,p.ink,.65)
        with c.part(name,at=at,degrees=d,parent=parent,key=('hydra_head',view,blink)):
            # Swept cheek crests and small backward-facing horns keep the
            # neck silhouettes distinct without the full dragon's crown.
            shape(c,[(-19,-10),(-29,-18),(-34,-37),(-23,-31),(-10,-20)],p.horn_dark,p.ink,1.1)
            shape(c,[(-22,-1),(-32,-9),(-37,-7),(-27,7),(-13,10)],p.shade,p.ink,1.25)
            shape(c,[(-24,-7),(-21,-22),(-7,-27),(8,-24),(20,-15),(end-5,-13),
                     (end+2,-6),(end+4,2),(end-4,9),(12,10),(-1,16),(-20,10)],p.skin,p.ink,1.75)
            shape(c,[(-18,-18),(-6,-23),(7,-20),(19,-12),(end-8,-9),(end-1,-5),
                     (18,-6),(3,-13),(-10,-11)],p.light)
            shape(c,[(-18,4),(-6,7),(12,4),(end-4,4),(end-8,9),(11,10),(-2,14),(-16,10)],p.belly)
            self.eye(c,(-1,-10),14,blink,small=True)
            # Heavy brow partly covers the eye for a predatory expression.
            shape(c,[(-12,-20),(-2,-22),(13,-16),(11,-10),(1,-12),(-10,-13)],p.shade,p.ink,.9)
            line(c,[(-10,-19),(-1,-20),(11,-15)],p.light,.9)
            if q:self.eye(c,(20,-10),15,blink,small=True)
            c.oval((end-8,-5),3.,1.9,p.ink,None,angle=-14)
            line(c,[(-8,8),(11,10),(end-6,7)],p.ink,1.3)
            for x in (14,end-9):c.poly([(x-3,8),(x+3,8),(x,17)],p.horn,p.ink,.65)
            self.scales(c,[(-18,-4),(-11,3),(12,-17),(27,-10)],2.6)

    def neck_pose(self,j,root,pitch,t,anim,view,dead):
        base,lengths,rest=HYDRA_NECKS[j]
        f=view=='front';q=view=='quarter'
        if f:
            base=((j-2)*21.,-35.)
            # Project the five heads into a symmetrical frontal fan.
            rest=tuple(a for a in ((-145,-132,-120,-117),(-115,-109,-105,-104),
                                  (-90,-90,-90,-90),(-65,-71,-75,-76),(-35,-48,-60,-63))[j])
        elif q:
            base=(base[0]*.84,base[1]);rest=tuple(-90+(a+90)*.83 for a in rest)
        w=math.tau*t
        reach=0.; jaw=-7.+1.1*math.sin(w+j*1.3)
        if anim=='windup':
            load = smoothstep(t)
            reach = -13 * load
            jaw = 24 * load
        elif anim=='notice':
            reach=-8*math.sin(math.pi*t);jaw=7*math.sin(math.pi*t)
        elif anim=='hit':
            reach=-17*math.sin(math.pi*t);jaw=12*math.sin(math.pi*t)
        angles=[a+pitch+4.5*math.sin(w+j*1.2-k*.55)+reach*(.30+.23*k) for k,a in enumerate(rest)]
        head_angle = 0. if f else -5. + reach*.46 + 4*math.sin(w+j)
        if anim == 'attack_side':
            frame = t * (self.ATTACK_FRAMES - 1)
            hit = HYDRA_CONTACT[j]
            bend = smooth_track(frame, [(hit-4, 0.), (hit-2, .26), (hit, 1.), (hit+1, .94), (hit+4, 0.)])
            sweep, aim = HYDRA_SWEEP[j]
            angles = lerp_tuple(angles, sweep, bend)
            head_angle = lerp(head_angle, aim, bend)
            jaw = smooth_track(frame, [(hit-4, -7.), (hit-1, 40.), (hit, 25.), (hit+1, 3.), (hit+4, -7.)])
        if dead:
            # Collapse into folded S shapes; no full-body scaling or sliding neck joints.
            fallen=((-160,-180,-15,12),(-135,-164,-25,18),(-84,-170,8,18),
                    (-55,-8,165,162),(-15,5,166,170))[j]
            angles=lerp_tuple(angles,fallen,dead)
            jaw=12*dead
        points=chain(add(root,rot(base,pitch)),lengths,angles)
        return points,head_angle+dead*15,jaw

    def front_throat_link(self,c,name,a,b,r0,r1,parent):
        p=self.p;L=round(math.dist(a,b),4);e=min(8.,r0*.5)
        with c.part(name,at=a,degrees=angle(a,b),parent=parent,key=('hydra_throat',L,r0,r1)):
            outline=[(-e,-r0*.65),(0,-r0),(L,-r1),(L+e,-r1*.7),
                     (L+e,r1*.7),(L,r1),(0,r0),(-e,r0*.65)]
            c.poly(outline,p.skin,None)
            c.poly([(-e,-r0*.43),(0,-r0*.60),(L,-r1*.60),(L+e,-r1*.42),
                    (L+e,r1*.42),(L,r1*.60),(0,r0*.60),(-e,r0*.43)],p.belly,None)
            for sign in (-1,1):
                c.line([(0,sign*r0),(L,sign*r1)],p.ink,1.5)
                c.line([(0,sign*r0*.62),(L,sign*r1*.62)],p.shade,.9)
            for t in (.20,.52,.84):
                x=L*t;r=lerp(r0,r1,t)*.59
                line(c,[(x+2,-r),(x-2,0),(x+2,r)],p.belly_dark,1.25)

    def draw_neck(self,c,j,points,d,jaw,view,blink):
        name=f'neck{j}'
        for k in reversed(range(4)):
            painter=self.front_throat_link if view=='front' else self.axial
            painter(c,f'{name}_{k}',points[k],points[k+1],HYDRA_RADII[k],HYDRA_RADII[k+1],
                    f'{name}_{k-1}' if k else 'torso')
        self.hydra_head(c,f'head{j}',points[-1],d,view,jaw,blink,f'{name}_3')

    def scene(self,anim,i,n,view='side'):
        t=frame_phase(i,n,anim in LOOPS);w=math.tau*t
        pose=self.state(anim,t);pitch=pose.pitch;dead=pose.dead
        cx=self.FRAME_SIZE[0]/2;root=(cx,self.GROUND-82.+pose.bob)
        c=PartScene(self,subpixel=True)
        _tail(self,c,root,pitch,w,view,pose.recoil,dead)
        necks=[self.neck_pose(j,root,pitch,t,anim,view,dead) for j in range(5)]
        # Rear two neck roots sit behind the barrel. The other roots overlap it.
        for j in HYDRA_DRAW_ORDER[:2]:
            self.draw_neck(c,j,*necks[j],view,anim=='hit' or bool(dead))
        legs=_leg_specs(view)
        for spec in legs[:2]:_draw_leg(self,c,spec,root,pitch,t,anim,view,anim in ('jump','fall'),dead)
        self.torso(c,root,pitch,view)
        for spec in legs[2:]:_draw_leg(self,c,spec,root,pitch,t,anim,view,anim in ('jump','fall'),dead)
        for j in HYDRA_DRAW_ORDER[2:]:
            self.draw_neck(c,j,*necks[j],view,anim=='hit' or bool(dead) or anim=='idle' and i==(j*2+3)%n)
        return c


WING_LENGTHS = (62., 67.)


def wing_paint_reflected(view, far):
    # Wing tips point backward in profile; local +Y is the trailing
    # edge, which must face downward rather than toward the dorsal side.
    # Frontal wings are a true left/right pair, not rotated copies.
    return view != 'front' or not far


def draw_wyvern_web(c, name, shoulder, elbow, wrist, fan_angle, spread,
                    far, view, flank, palette, *, inner_tip=(83.,101.), void=False):
    """A continuous skin from the actual spars and inner finger to the flank.

    Construct in the projected joint frame, not an approximate IK bucket.
    No additional joints or gameplay collision geometry are introduced.
    """
    reflected=wing_paint_reflected(view,far)
    inner=add(wrist,rot((inner_tip[0],inner_tip[1]*spread*(-1 if reflected else 1)),fan_angle))
    # Quantize to the same supersample grid as part placements. This keeps
    # the membrane attached to the painted spars within a subpixel.
    def local(pt):return tuple(round(v*c.s)/c.s for v in sub(pt,shoulder))
    E,W,T,F=map(local,(elbow,wrist,inner,flank))
    shadow=far and view!='front'
    fill=palette.membrane_dark if shadow else palette.membrane
    # The curved trailing boundary is anchored at the innermost finger
    # and rump. Its control points pull inward during folding.
    C=lerp_point(T,F,.48)
    C=lerp_point(C,W,.32+.26*(1.-spread))
    trail=bezier(T,lerp_point(T,C,.60),lerp_point(F,C,.65),F,n=12)
    with c.part(name+'_web',at=shoulder,parent='torso',
                key=('continuous_wing_web',E,W,T,F,round(spread,5),shadow,void)):
        if c.cached:return
        # The two filled triangles share their wrist/shoulder edge.
        # Paint them without an internal outline so the arm is not a
        # separate triangular sail.
        c.poly([(0.,0.),E,W],fill,None)
        c.poly([(0.,0.),W]+list(trail),fill,None)
        # Show the folded inner membrane as a softly shaded panel,
        # not a second wing growing from the wrist.
        if not void:
            c.poly([(0.,0.),W,lerp_point(W,F,.65),lerp_point(F,(0.,0.),.38)],
                   palette.membrane_dark,None)
        line(c,trail,palette.membrane_light if void else palette.ink,1.15)
        line(c,[(0.,0.),E,W],palette.ink,1.1)
        if void:
            line(c,[lerp_point(W,F,.12),lerp_point(W,F,.52),lerp_point(W,F,.85)],palette.membrane_light,.85)
        else:
            line(c,[lerp_point(W,F,.12),lerp_point(W,F,.48),lerp_point(W,F,.82)],palette.membrane_dark,.9)


def _angle_lerp(a,b,t):
    return a+((b-a+180.)%360.-180.)*t


def _unwrap_at(a, reference):
    return reference+(a-reference+180.)%360.-180.


class WyvernArt(DragonArt):
    TARGET_NAME = 'wyvern'
    DISPLAY_NAME = 'Wyvern'
    FRAME_SIZE=(700, 480)
    GROUND=432.
    BODY_BOX=(250, 245, 450, 433)
    BITE_CONTACT = (6, 7, 8)
    DIVE_CONTACT = (3, 4, 5)

    def __init__(self):
        rows = tuple((row, count, 75 if row == 'attack_side' else ms) for row, count, ms in GROUND_ROWS)
        super().__init__(WYVERN, flight=True, ground_rows=rows)
        traits=['fantasy','beast','dragon','wyvern','winged','no_hands']
        self.ACTOR_METADATA['body']['traits']=traits
        self.ACTOR_METADATA['tags']=traits
        self.ACTOR_METADATA['authoring_description']='A two-legged slate-blue wyvern with clawed weight-bearing wing wrists, folding membrane fans, and a barbed tail.'
        self.ACTOR_METADATA['gameplay_description']='The wyvern walks on its hind paws and wing knuckles. It opens its wings before descending with a bite.'

    def bite_hitbox(self, row, contacts):
        count = next(n for name, n, _ in self.base_rows if name == row)
        frames = [{'poly': []} for _ in range(count)]
        for i in contacts:
            t = frame_phase(i, count, False)
            pose = self.state(row, t)
            root = (self.FRAME_SIZE[0]/2, self.GROUND - 87 + pose.bob)
            points, pitch, jaw = self.head_pose(root, pose, t, row, 'side')
            at = points[-1]
            jaw_at = add(at, rot((-5., 9.), pitch))
            upper = ((13, -18), (42, -15), (50, -4), (43, 10), (14, 12))
            lower = ((13, -6), (44, 0), (37, 11), (13, 15))
            frames[i]['poly'] = convex_hull([add(at, rot(p, pitch)) for p in upper] +
                                             [add(jaw_at, rot(p, pitch + jaw)) for p in lower])
        return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}

    def head_pose(self, root, pose, t, anim, view):
        front, quarter = view == 'front', view == 'quarter'
        pitch, dead = pose.pitch, pose.dead
        wave = math.tau * t
        origin = add(root, rot((0, -24) if front else (31 if quarter else 46, -23), pitch))
        rest = (-92, -89, -82) if front else (-47, -63, -24)
        angles = [a + pitch + pose.head * (.28 + .34*j) + 2 * math.sin(wave - j*.45) + dead * (21+12*j)
                  for j, a in enumerate(rest)]
        head_pitch = 0. if front else pitch + pose.head * .55 + dead * 21 - pose.attack * 3
        jaw = pose.jaw
        if anim == 'attack_side':
            down = smooth_track(t, [(0., 0.), (.27, 0.), (.40, 1.), (.54, 1.), (.78, 0.)])
            stretch = smooth_track(t, [(.40, 0.), (.48, 1.), (.56, 1.), (.72, 0.)])
            low = lerp_tuple((44., 65., 3.), (8., 39., 28.), stretch)
            angles = lerp_tuple(angles, low, down)
            head_pitch = lerp(head_pitch, 28. - 8. * stretch, down)
            jaw = smooth_track(t, [(0., 12.), (.36, 41.), (.40, 34.), (.47, 7.), (.53, 2.), (.7, 6.), (1., -4.)])
        elif anim == 'dive':
            reach = smooth_track(t, [(0., .45), (.22, 1.), (.48, 1.), (.85, 0.)])
            angles = lerp_tuple(angles, (73., 76., 33.), reach)
            head_pitch = lerp(head_pitch, 44., reach)
            jaw = smooth_track(t, [(0., 34.), (.23, 37.), (.36, 4.), (.48, 0.), (.82, -4.)])
        return chain(origin, NECK_LENGTHS, angles), head_pitch, jaw

    def torso(self,c,root,pitch,view):
        p=self.p
        with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
            if view=='front':
                outline=[(-38,-34),(-21,-46),(0,-50),(21,-46),(38,-34),(43,-8),
                         (31,26),(12,39),(0,41),(-12,39),(-31,26),(-43,-8)]
                shape(c,outline,p.skin,p.ink,2.1)
                shape(c,[(-22,-31),(0,-39),(22,-31),(21,13),(12,35),(0,39),(-12,35),(-21,13)],p.belly,p.ink,1.)
                for y in (-25,-11,4,19,31):line(c,[(-18,y),(0,y+4),(18,y)],p.belly_dark,1.4)
                return
            q=view=='quarter'; back=-60 if q else -78; fore=53 if q else 67
            for x,y,h in [(-52,-25,14),(-29,-34,16),(-7,-41,18),(16,-47,23),(40,-43,16)]:
                self.spine(c,x,y,h,10)
            shape(c,[(back,-9),(back+5,-25),(back+22,-33),(-14,-40),(19,-48),
                     (fore-14,-46),(fore,-26),(fore+4,-4),(fore-2,19),(29,34),(-15,30),
                     (back+20,24),(back,12)],p.skin,p.ink,2.1)
            shape(c,[(back+5,-22),(back+22,-28),(-12,-34),(18,-42),(fore-17,-40),
                     (fore-3,-25),(fore-12,-15),(19,-20),(-9,-15),(back+15,-9)],p.light)
            shape(c,[(back+9,8),(-20,18),(19,18),(fore-3,9),(fore-6,20),(28,31),(-15,27),(back+20,22)],p.belly)
            for x in (-37,-22,-7,8,23,38):line(c,[(x,19),(x+5,24),(x+3,29)],p.belly_dark,1.25)
            self.scales(c,[(x,y) for y in (-18,-6,7) for x in (-46,-30,-14,2,18,34,49)],4.)

    def wing_chain(self,c,name,shoulder,elbow,wrist,fan_angle,spread,far,view,knuckle_angle,*,flank):
        """Two rigid bones end at a real wrist; finger fan folds at that joint."""
        p=self.p; shadow=far and view!='front'; skin=p.far if shadow else p.skin
        light=p.far_light if shadow else p.light; membrane=p.membrane_dark if shadow else p.membrane
        L1,L2=WING_LENGTHS
        reflected=wing_paint_reflected(view,far)
        draw_wyvern_web(c,name,shoulder,elbow,wrist,fan_angle,spread,far,view,flank,p)
        # Two rigid spars trace the leading edge over the proximal membrane.
        for label,a,b,L,r0,r1,parent in ((name+'_upper',shoulder,elbow,L1,9.,6.5,'torso'),
                (name+'_lower',elbow,wrist,L2,6.5,4.6,name+'_upper')):
            with c.part(label,at=a,degrees=angle(a,b),parent=parent,key=('wing_bone',label.endswith('upper'),shadow)):
                shape(c,[(-7,-r0*.7),(0,-r0),(L*.43,-(r0+r1)*.51),(L,-r1),(L+4,-r1*.6),
                         (L+4,r1*.6),(L,r1),(L*.48,(r0+r1)*.5),(0,r0),(-7,r0*.7)],skin,p.ink,1.65)
                line(c,[(0,-r0*.55),(L*.46,-(r0+r1)*.3),(L,-r1*.55)],light,1.7)
                self.scales(c,[(L*.25,0),(L*.48,0),(L*.72,0)],2.5,p.shade,light)
        # A fan with five tapered fingers. Compressing in the local y direction
        # is the authored projection of the folded membrane, not a bone stretch.
        with c.part(name+'_fan',at=wrist,degrees=fan_angle,scale_y=spread,
                    parent=name+'_lower',key=('wyvern_fan',shadow,reflected)):
            if reflected:reflect_local_y(c)
            tips=[(150,-32),(174,13),(138,67),(83,101),(17,80)]
            pts=[(0,0),(13,-11),tips[0]]
            for a,b in zip(tips,tips[1:]):pts.extend(bezier(a,mul(a,.57),mul(b,.65),b,n=16)[1:])
            pts.extend([(-9,22),(0,0)])
            c.poly(pts,membrane,p.ink,2.2)
            for k,(a,b) in enumerate(zip(tips,tips[1:])):
                c.poly([(0,0),mul(a,.84),mul(add(a,b),.32),mul(b,.82)],p.membrane_light if not shadow and k%2==0 else p.membrane_dark,None)
                c.line([(0,0),mul(a,.48),a],p.ink,3.2)
                c.line([(0,0),mul(a,.48),a],skin,2.3)
                line(c,[mul(a,.1),mul(a,.48),mul(a,.94)],light,.8)
                line(c,[mul(a,.43),mul(add(a,b),.28),mul(b,.49)],p.membrane_dark,.9)
            c.line([(0,0),tips[-1]],skin,2.8)
        # Thumb and wrist actually reach the ground, independently of the
        # distal fingers. Keep this same part in both grounded and flying poses.
        with c.part(name+'_knuckle',at=wrist,degrees=knuckle_angle,parent=name+'_lower',key=('wing_knuckle',shadow,view)):
            shape(c,[(-7,-5),(-8,1),(-3,7),(5,7),(10,5),(13,0),(7,-5)],skin,p.ink,1.4)
            for x in (3,10):c.poly([(x-4,4),(x+2,3),(x+4,8),(x+1,11)],p.horn,p.ink,.8)
            line(c,[(-5,-3),(0,-4),(6,-2)],light,1.3)

    def wing_pose(self,root,pitch,t,anim,view,far,dead):
        w=math.tau*t;f=view=='front';q=view=='quarter';cx=self.FRAME_SIZE[0]/2
        shoulder=add(root,rot(((27 if far else -27),-29) if f else ((21 if far else (12 if q else 38)),-31),pitch))
        side=1 if far else -1
        airborne=anim in ('fly','fly_idle','dive','jump','fall')
        takeoff=smooth_track(t,[(0,0),(.34,0),(1,1)]) if anim=='takeoff' else 0.
        flight=1. if airborne else takeoff
        if anim=='windup':
            flight=smooth_track(t,[(0,0),(.67,.85),(1,1)])
        elif anim=='dive':
            flight=smooth_track(t,[(0,.6),(.18,.26),(.47,.26),(.82,1)])
        # Pair each wing wrist with the contralateral hind foot during stance.
        centre=54. if far else 66.
        if f:centre=side*48
        x,lift,pa=centre,0.,0.
        if anim in ('walk','run'):
            off=0. if far else .5
            x,lift,pa=sample_step(t+off,centre,24. if anim=='walk' else 31.,
                                  19. if anim=='walk' else 28.,stance=STANCE,pitch_per_lift=.3)
        target=(cx+x,self.GROUND-12.-(11 if far and not f else 0)-lift)
        if dead:target=(cx+x+28*dead,self.GROUND-12.-(11 if far and not f else 0))
        # Solve the planted pose exactly. Open the wing using articulated
        # angular tracks instead of interpolating a wrist target through
        # the shoulder (which makes a two-bone IK elbow whip around).
        bend=(-1. if f and far else 1.)
        elbow,wrist=two_bone_ik_points(shoulder,target,*WING_LENGTHS,bend=bend,
                                       fold_margin=6.,extension_margin=.8)
        phase=math.sin(w)*(1./3. if anim=='fall' else 1.)
        if flight:
            if f:
                upper=-22.-30.*phase
                lower=-42.-25.*phase
                if not far:upper,lower=180.-upper,180.-lower
            elif far:
                upper=-112.+24.*phase
                lower=-70.+27.*phase
            else:
                upper=-135.+28.*phase
                lower=-105.+35.*phase
            # Choose a fixed anatomical unfolding branch, not the shortest
            # arc on each frame: the latter changes branch at 180 degrees
            # when the flap phase varies, causing an instantaneous flip.
            if f:
                ua,la=(115.,45.) if far else (65.,135.)
            else:
                ua,la=35.,110.
                lower+=360.
            a=lerp(_unwrap_at(angle(shoulder,elbow),ua+pitch),upper+pitch,flight)
            b=lerp(_unwrap_at(angle(elbow,wrist),la+pitch),lower+pitch,flight)
            elbow=add(shoulder,rot((WING_LENGTHS[0],0.),a))
            wrist=add(elbow,rot((WING_LENGTHS[1],0.),b))
        ground_angle=(-153. if not f else (-38. if far else -142.))
        if f:
            fly_angle=-22.*phase if far else 180.+22.*phase
        else:
            # Both wings sweep backward together, with a modest projected
            # angle difference; their trailing web remains below the spar.
            fly_angle=(-150.+18.*phase if far else -165.+22.*phase)+pitch
        fan_angle=_angle_lerp(ground_angle,fly_angle,flight)
        fan_angle+=dead*(12 if not f else 0)
        return shoulder,elbow,wrist,fan_angle,.19+.81*flight,lerp(pa,-30.,flight)

    def scene(self,anim,i,n,view='side'):
        t=frame_phase(i,n,anim in LOOPS);w=math.tau*t
        pose=self.state(anim,t);pitch=pose.pitch;dead=pose.dead
        cx=self.FRAME_SIZE[0]/2;root=(cx,self.GROUND-87.+pose.bob)
        f=view=='front';q=view=='quarter';c=PartScene(self,subpixel=True)
        _tail(self,c,root,pitch,w,view,pose.recoil,dead,barb=True)
        far=self.wing_pose(root,pitch,t,anim,view,True,dead)
        near=self.wing_pose(root,pitch,t,anim,view,False,dead)
        # Far wing and hind leg behind torso; near wing is above it.
        def flank(is_far):
            x=(34 if is_far else -34) if f else (-48 if q else -61)
            return add(root,rot((x,14.),pitch))
        self.wing_chain(c,'far_wing',*far[:5],True,view,far[5],flank=flank(True))
        legs=[spec for spec in _leg_specs(view) if not spec[4]]
        airborne=anim in ('fly','fly_idle','dive','jump','fall') or anim=='takeoff' and t>.35
        _draw_leg(self,c,legs[0],root,pitch,t,anim,view,airborne,dead)
        self.torso(c,root,pitch,view)
        _draw_leg(self,c,legs[1],root,pitch,t,anim,view,airborne,dead)
        self.wing_chain(c,'near_wing',*near[:5],False,view,near[5],flank=flank(False))
        np, head_pitch, jaw = self.head_pose(root, pose, t, anim, view)
        for j in reversed(range(len(NECK_LENGTHS))):
            self.axial(c,f'neck_{j}',np[j],np[j+1],NECK_RADII[j]*.85,NECK_RADII[j+1]*.85,
                       f'neck_{j-1}' if j else 'torso')
        blink=anim in ('hit','death','death_idle') or anim=='idle' and i==8
        self.head(c,np[-1],head_pitch,view,jaw,blink,'neck_2')
        return c
