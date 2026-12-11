"""Crocodilian anatomy and motion shared by the three river reptiles.

Keep the species' own skull proportions, armor, stance and attack profiles.
Use the existing continuous quadruped contour and joint primitives. Tail
sections have fixed lengths; the skin and scutes follow the same curve.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, mul, unit, perp, rotate_point as rot, frame_phase, lerp_tuple
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._quadruped_contours import articulated, sweep
from ._rat_parts import limb_segment
from . import _art_cast_kit as K

FRAME_SIZE = (480, 200)
GROUND = 173.
CENTER = 240.
LOOPS = K.LOOPS | {'swim'}
TAIL_N = 12
INK = '#292e24'
TEETH = '#eee5c9'
MOUTH = '#703d37'
GUM = '#b67f70'


@dataclass(frozen=True)
class Species:
    name: str
    half_body: float
    height: float
    head: float
    snout: float
    jaw_depth: float
    nose_width: float
    tail_segment: float
    tail_base: float
    rest_y: float
    walk_raise: float
    fore_lengths: tuple[float, float]
    hind_lengths: tuple[float, float]
    gait: Gait
    attack_gait: Gait
    swim_amp: float
    hide: str
    light: str
    shade: str
    far: str
    band: str
    scute: str
    belly: str
    eye: str
    armor_height: float
    tooth_count: int
    tooth_height: float
    gape: float
    bite_frame: int
    attack_frame_ms: int
    recovery_frames: int


SALTWATER = Species('saltwater_crocodile', 67, 24, 30, 69, 12, 20, 12.0, 22,
    128, 8, (24, 24), (26, 24), Gait(28,.69,7,swing='cosine'),
    Gait(35,.58,9,swing='cosine'), 33,
    '#7e8b5b','#a2aa76','#566142','#48553c','#424e35','#657247','#d4cca1','#ddb052',7,15,5.5,50,
    bite_frame=9, attack_frame_ms=90, recovery_frames=11)
CAIMAN = Species('black_caiman', 60, 25, 32, 46, 14, 25, 12.0, 23,
    134, 3, (22,22), (24,23), Gait(21,.76,4.5,swing='cosine'),
    Gait(27,.66,6,swing='cosine'), 28,
    '#53594f','#7c8372','#363e37','#353d36','#969b7f','#414a40','#c3bfa0','#d3a24b',8,12,4.0,44,
    bite_frame=8, attack_frame_ms=70, recovery_frames=10)
GHARIAL = Species('gharial', 61, 17, 23, 91, 5.5, 7, 12.1, 17,
    148, 1, (15,15), (16,16), Gait(14,.78,2.8,swing='cosine'),
    Gait(19,.72,3.5,swing='cosine'), 40,
    '#879778','#acba97','#5e7058','#576953','#485d48','#70836a','#d9d5ad','#d9b865',4.5,22,3.0,27,
    bite_frame=8, attack_frame_ms=65, recovery_frames=10)


def shape(c, pts, col, edge=None, width=1.5):
    c.poly(catmull_rom_path(pts, steps=7), col, edge, width)


def line(c, pts, col, width=1.1):
    c.line(catmull_rom_path(pts, closed=False, steps=6), col, width)


@dataclass(frozen=True)
class Pose:
    root: tuple[float, float]
    pitch: float = 0.
    head_pitch: float = 0.
    gape: float = 0.
    eye: str = 'open'
    gait: Gait | None = None
    phase: float = 0.
    tail_phase: float = 0.
    tail_amp: float = 2.
    tail_drop: float = 1.
    fold: float = 0.
    swim: bool = False
    sweep: float = 0.
    opacity: float = 1.
    alarm: bool = False
    snap: bool = False
    rush: bool = False


class CrocodilianArt:
    FRAME_SIZE, GROUND, LOOPS = FRAME_SIZE, GROUND, LOOPS

    def __init__(self, species, actor_metadata):
        self.s = species
        self.TARGET_NAME = species.name
        attack_frames = species.bite_frame + 2 + species.recovery_frames
        self.ROWS = [
            ('attack_side', attack_frames, species.attack_frame_ms) if row[0] == 'attack_side' else row
            for row in K.ENEMY_ROWS
            if row[0] != 'windup'
        ] + [('turnaround', 5, 85), ('swim', 12, 85)]
        self.TWEENS = [row for row, _, _ in self.ROWS if row not in ('turnaround', 'attack_side')]
        self.ACTOR_METADATA = actor_metadata
        self.ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {
            'animation': 'turnaround', 'events': []}
        # The tail and jaws are not the body's physical core.
        half = round(species.half_body)
        self.BODY_BOX = (int(CENTER)-half, round(species.rest_y-species.height),
                         int(CENTER)+half+1, int(GROUND)+1)

    def pose(self, anim, i, n):
        s = self.s
        if anim == 'attack_side' and n != 6:
            approach = s.bite_frame - 3
            if i < approach:
                return self.pose('windup', i, approach)
            if i < approach + 6:
                return self.pose('attack_side', i - approach, 6)
            return self.pose('idle', 0, 6)
        t = frame_phase(i,n,anim in LOOPS)
        a = math.tau*t
        p = Pose((CENTER,s.rest_y), tail_phase=a)
        # For the fish eater, the belly remains at the floor on land.
        low = s.name == 'gharial'
        caiman = s.name == 'black_caiman'
        if anim == 'idle':
            return replace(p,root=(CENTER,s.rest_y+.6*math.sin(a)),
                head_pitch=1.3*math.sin(a+.3),gape=.045 if i in (2,3) and not low else 0,
                eye='shut' if i==4 else 'open',tail_amp=2.2)
        elif anim == 'walk':
            return replace(p,root=(CENTER,s.rest_y-s.walk_raise-.9*abs(math.sin(2*a))),
                pitch=1.2*math.sin(a),head_pitch=1.4*math.sin(2*a+.6),
                gait=s.gait,phase=t,tail_amp=5 if low else 7,tail_drop=1.15)
        elif anim == 'notice':
            k=math.sin(math.pi*min(1.,t*1.3))
            return replace(p,root=(CENTER,s.rest_y-2*k),head_pitch=-10*k,
                gape=.17*k,eye='wide',alarm=True,tail_amp=3)
        elif anim == 'windup':
            return replace(p,root=(CENTER-7+math.sin(a),s.rest_y+(1 if low or caiman else -4)),
                pitch=-1 if low else -2,head_pitch=-5,gape=(.38 if low else .50 if caiman else .93)+.04*math.sin(2*a),
                eye='narrow',tail_amp=8,tail_phase=a+.8,tail_drop=.8)
        elif anim == 'attack_side':
            # Close the jaws after the two steps of the lunge.
            dx=(-7,8,18,20,12,3)[i] if caiman else (-6,4,12,14,8,2)[i]
            if low:
                dx=(-6,8,14,14,8,2)[i]
            g=(.6,1,1,0,.15,0)[i] if low else (.4,1,1,0,.1,0)[i] if caiman else (.9,1,.9,0,0,.12)[i]
            lift=(0,3,4,2,1,0)[i] if low else (2,7,6,3,2,1)[i]
            return replace(p,root=(CENTER+dx,s.rest_y-lift),pitch=(-2,-3,-2,2,1,0)[i],
                head_pitch=(-5,-4,-2,1,0,0)[i],gape=g,eye='narrow',
                gait=s.attack_gait if i in (1,2,3) and not low else None,phase=(i-1)/3,
                tail_amp=9,tail_phase=1.1+i*.7,tail_drop=.8,
                sweep=(0,0,.18,.27,.12,0)[i] if low else 0.,snap=i==3,rush=i in (1,2))
        elif anim == 'hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return replace(p,root=(CENTER-7*k,s.rest_y-1*k),head_pitch=-7*k,
                gape=.18*k,eye='shut',tail_amp=6*k)
        elif anim == 'death':
            fold=min(1.,t/.65)
            fold=fold*fold*(3-2*fold)
            return replace(p,root=(CENTER,s.rest_y+max(0,min(GROUND-s.height-2,GROUND-s.tail_base-5)-s.rest_y)*fold),
                head_pitch=3*fold,gape=.13*fold,eye='shut',fold=fold,
                tail_amp=2*(1-fold),tail_drop=1-.8*fold,
                opacity=max(0.,1-max(0.,t-.7)/.3))
        elif anim == 'swim':
            return replace(p,root=(CENTER,s.rest_y-9+1.2*math.sin(a)),pitch=-1.5,
                head_pitch=-3,gait=None,phase=t,swim=True,tail_amp=s.swim_amp,
                tail_phase=a,tail_drop=.12)
        else:
            return p

    def body_point(self,p,pt):
        return add(p.root,rot(pt,p.pitch))

    def swim_tail_geometry(self,p):
        """A fixed-length spatial tail chain, with a travelling lateral wave.

        The y component is height, z is across the animal's long axis.
        The tail sweeps across z; it does not flap up and down.
        """
        s=self.s
        x,y=self.body_point(p,(-s.half_body+7,3))
        points=[(x,y,0.)]
        for j in range(TAIL_N):
            u=(j+1)/TAIL_N
            yaw=math.radians(p.tail_amp*u**1.25*math.sin(p.tail_phase-j*.55))
            pitch=math.radians(3*(1-u))
            dx=-s.tail_segment*math.cos(pitch)*math.cos(yaw)
            dy=s.tail_segment*math.sin(pitch)
            dz=s.tail_segment*math.cos(pitch)*math.sin(yaw)
            x,y,z=points[-1]
            points.append((x+dx,y+dy,z+dz))
        return points

    def tail_geometry(self,p,view):
        s=self.s
        if view=='side' and p.swim:
            # A small vertical depth cue reveals the lateral stroke in
            # side view, while the shortening is from the projection.
            return [(x,y+.18*z) for x,y,z in self.swim_tail_geometry(p)],s.tail_segment
        elif view=='side':
            base=self.body_point(p,(-s.half_body+7,3))
            length=s.tail_segment
            # The first third of the tail descends toward the ground.
            # The following sections trail along it. Motion travels back.
            rest=(156,160,165,170,177,183,186,186,183,180,177,175)
            angles=[180+(r-180)*p.tail_drop + p.tail_amp*(j/TAIL_N)**1.3*math.sin(p.tail_phase-j*.55)
                    for j,r in enumerate(rest)]
        elif view=='quarter':
            base=self.body_point(p,(-s.half_body*.70,0))
            length=s.tail_segment*.68
            angles=(163,171,179,186,191,194,198,202,205,208,210,208)
        else:
            base=self.body_point(p,(0,-1))
            length=s.tail_segment*.35
            angles=(184,189,194,201,207,211,209,201,193,187,181,176)
        points=[base]
        for j,angle in enumerate(angles,1):
            if view=='side' and not p.swim:
                # Stop the ventral tail skin at the floor. Change the
                # segment's angle, never its length or the contact height.
                radius=.45+s.tail_base*(1-j/TAIL_N)**1.45
                max_y=GROUND-radius-1.8
                delta_y=max_y-points[-1][1]
                if length*math.sin(math.radians(angle))>delta_y:
                    angle=180-math.degrees(math.asin(max(-1.,min(1.,delta_y/length))))
            points.append(add(points[-1],rot((length,0),angle)))
        return points,length

    def draw_tail(self,c,p,view):
        s=self.s
        points,_=self.tail_geometry(p,view)
        base=points[0]
        pts=[sub(q,base) for q in points]
        widths=[.45+s.tail_base*(1-j/TAIL_N)**1.45 for j in range(TAIL_N+1)]
        if view=='front':
            widths=[w*.65 for w in widths]
        elif view=='quarter':
            widths=[w*.82 for w in widths]
        # The quadruped contour helper returns the two curved sides in
        # opposing order, with the same subdivisions on each side.
        contour=sweep(pts,widths)
        mid=len(contour)//2
        top=contour[:mid]
        bottom=contour[mid:][::-1]
        if top[1][1]>bottom[1][1]:
            top,bottom=bottom,top
        n=len(top)-1
        key=('tail',view,tuple((round(x,6),round(y,6)) for x,y in pts))
        with c.part('tail',at=base,parent='torso',key=key):
            # Two staggered rows of raised scutes remain attached to the
            # dorsal contour through every undulation.
            if view!='front':
                for j in range(1,TAIL_N):
                    k=j*10-3
                    a,b=top[k-3],top[k+3]
                    across=unit(sub(top[k],bottom[k]))
                    h=(1-j/TAIL_N)*s.armor_height+1
                    tip=add(top[k],mul(across,h))
                    c.poly([a,tip,b],s.shade,INK,.95)
            c.poly(top+bottom[::-1],s.hide,INK,1.6)
            c.poly(top+[lerp_tuple(a,b,.32) for a,b in zip(top,bottom)][::-1],s.light,None)
            c.poly([lerp_tuple(a,b,.66) for a,b in zip(top,bottom)]+bottom[::-1],s.shade,None)
            for j in range(1,TAIL_N):
                k=j*10
                a=max(0,k-2);b=min(n,k+2)
                limit=.85 if s.name!='black_caiman' else .72
                c.poly(top[a:b+1]+[lerp_tuple(top[k],bottom[k],limit) for k in range(b,a-1,-1)],s.band,None)
                if j<9:
                    line(c,[lerp_tuple(top[k],bottom[k],.4),lerp_tuple(top[k],bottom[k],.8)],s.shade,.85)
            c.line(top,INK,1.4);c.line(bottom,INK,1.4)

    def torso(self,c,p,view):
        s=self.s
        h=s.height
        w=s.half_body
        if view=='side':
            points=[(-1,.15),(-.91,-.64),(-.62,-.94),(-.18,-1),(.29,-.91),(.63,-.81),
                    (.96,-.58),(1.05,-.08),(.94,.56),(.57,.83),(.05,.94),(-.52,.88),(-.9,.64)]
        elif view=='quarter':
            w*=.78;h*=1.12
            points=[(-1,.02),(-.9,-.61),(-.61,-.95),(-.14,-1),(.40,-.82),(.75,-.58),
                    (1.04,-.08),(1.02,.55),(.63,.93),(.08,1.07),(-.49,.91),(-.85,.55)]
        else:
            w=s.half_body*.59;h*=1.10
            points=[(-1,.05),(-.87,-.57),(-.58,-.96),(0,-1.10),(.58,-.96),(.87,-.57),
                    (1,.05),(.87,.71),(.48,1.03),(0,1.10),(-.48,1.03),(-.87,.71)]
        def P(seq):return [(x*w,y*h) for x,y in seq]
        with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
            # Round haunch and shoulder masses, with the neck extending
            # continuously toward the skull.
            if view=='front':
                shape(c,P(points),s.hide,INK,2.)
            else:
                # Leave the attachment edge of the rump open. The tail
                # fills it; an outline here would split the skin in two.
                shape(c,P(points),s.hide)
                line(c,P(points[1:]),INK,1.8)
            shape(c,P([(-.85,-.40),(-.60,-.78),(-.18,-.88),(.29,-.80),(.76,-.52),(.54,-.30),(.05,-.33),(-.54,-.33)]),s.light)
            shape(c,P([(-.90,.39),(-.52,.57),(0,.61),(.55,.52),(.92,.25),(.81,.67),(.44,.86),(0,.92),(-.5,.83),(-.82,.61)]),s.belly)
            line(c,P([(-.87,.35),(-.45,.48),(0,.49),(.5,.44),(.91,.19)]),s.shade,1.35)
            # Offset dorsal armor rows. Individual scutes are keeled,
            # not evenly spaced dots or detached triangular spikes.
            rows=2 if view=='front' else 3
            for r in range(rows):
                count=6 if view=='front' else 10
                for j in range(count):
                    u=-.78+1.56*(j+(r%2)*.27)/count
                    x=u*w
                    y=(-.73+r*.27+.17*abs(u)**1.4)*h
                    a=(5.8 if view!='front' else 4.7)*(1+.07*math.cos(j*2.7+r))
                    b=s.armor_height*(.60 if r else 1.)*(.86+.14*math.sin(j*1.45+r))
                    if r==0 and view!='front':
                        y-=h*.07
                    shape(c,[(x-a,y+b*.24),(x-a*.74,y-b*.40),(x-.8,y-b),(x+a*.64,y-b*.38),
                             (x+a,y+b*.24),(x,y+b*.54)],s.scute,s.shade,.75)
                    c.line([(x-a*.37,y-b*.30),(x-.8,y-b*.68),(x+.35,y+b*.07)],s.light,.90)
            if view!='front':
                line(c,P([(-.89,-.13),(-.71,-.06),(-.60,.13),(-.56,.36)]),s.shade,1.25)
                line(c,P([(.63,-.29),(.74,-.07),(.77,.17),(.69,.35)]),s.shade,1.3)
            # Smaller flank plates and belly cross folds.
            for j in range(9):
                x=(-.79+.19*j)*w
                y=(.15+.08*math.cos(j*.7))*h
                c.oval((x,y),4.0,2.4,s.shade,None)
                c.line([(x-2.5,y-1),(x+1.2,y-1.5)],s.light,.7)
                line(c,[(x,y+h*.37),(x-1,y+h*.58)],s.shade,.7)
            if s.name=='black_caiman':
                for u in (-.63,-.22,.23,.66):
                    x=u*w
                    line(c,[(x-3,-.25*h),(x-1,.05*h),(x-4,.28*h)],s.band,2.4)

    def leg_geometry(self,p,fore,near,view):
        s=self.s;w=s.half_body
        lengths=s.fore_lengths if fore else s.hind_lengths
        if view=='side':
            x=(.66 if fore else -.65)*w + (0 if near else -10)
            y=7 if near else 2
            base=self.body_point(p,(x,y))
            fx=p.root[0]+x+(7 if fore else -9)
            fy=GROUND-8-(0 if near else 9)
            bend=1. if fore else -1.
        elif view=='quarter':
            x=(.50 if fore else -.50)*w+(0 if near else 15)
            base=self.body_point(p,(x,7 if near else 0))
            fx=p.root[0]+x+(11 if fore else -13)+(0 if near else 5)
            fy=GROUND-8-(0 if near else 13)
            bend=1. if fore else -1.
        else:
            side=-1 if near else 1
            base=self.body_point(p,(side*(.38 if fore else .49)*w,5 if fore else -4))
            fx=p.root[0]+side*(.66 if fore else .77)*w
            fy=GROUND-9-(0 if fore else 12)
            bend=-side
        if s.name=='gharial':
            fy+=2.
        if p.gait is not None:
            # Crocodilians use a diagonal sequence with overlapping
            # stance; the gharial's short push has very little lift.
            phase=(0 if fore==near else .5)+(.11 if fore else 0.)
            dx,lift=p.gait.foot_offset(p.phase,phase)
            fx+=dx;fy-=lift
        if p.fold:
            fx+=(11 if fore else -10)*p.fold
        if p.swim:
            fx=base[0]-(15 if fore else 20)+3*math.sin(math.tau*p.phase+(0 if near else math.pi))
            fy=p.root[1]+(s.height*.65 if near else s.height*.32)
        if view!='side':
            # The same chains have shorter projected lengths in yaw.
            # Keep the front legs wide rather than simply scaling a side view.
            lengths=tuple(v*(.95 if view=='quarter' else .96) for v in lengths)
        target=(fx,fy)
        distal=(2.,1.) if view!='front' else (0.,2.)
        knee,ankle,foot=articulated(base,target,lengths,distal,bend)
        return base,knee,ankle,foot,lengths,target

    def draw_leg(self,c,p,fore,near,view):
        s=self.s
        base,knee,ankle,foot,lengths,_=self.leg_geometry(p,fore,near,view)
        name=('near' if near else 'far')+('_fore' if fore else '_hind')
        col=s.hide if near else s.far
        lit=s.light if near else s.hide
        factor=(.70 if s.name=='gharial' else 1.05 if s.name=='black_caiman' else 1.)*(1. if near else .82)
        # Use the same seam-free local bone painter as the other
        # articulated quadrupeds. The local foot art is reptile-specific.
        limb_segment(c,name+'_upper',base,knee,(9.5 if fore else 12)*factor,6.8*factor,col,lit,INK,parent='torso')
        limb_segment(c,name+'_lower',knee,ankle,6.7*factor,4.3*factor,col,lit,INK,parent=name+'_upper')
        at=ankle
        angle= -18 if p.swim else 0.
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',fore,near,view)):
            def P(seq):return [(x*factor,y*factor) for x,y in seq]
            shape(c,P([(-6,-4),(0,-6),(6,-3),(9,1),(6,5),(-3,5),(-7,1)]),col,INK,1.2)
            if view=='front':
                tips=[(-12,4),(-7,7),(0,8),(8,7),(13,3)] if fore else [(-11,5),(-4,8),(5,8),(12,4)]
            elif fore:
                tips=[(-7,4),(1,6),(9,6),(16,4),(13,-1)]
            else:
                tips=[(-6,3),(4,6),(13,6),(18,2)]
            if not fore:
                shape(c,P([(-3,0)]+[(x*.82,y*.83) for x,y in tips]+[(5,-1)]),s.shade,INK,.7)
            for j,(x,y) in enumerate(tips):
                start=(-3+j*2.1,1.)
                tip=(x,y)
                c.line(P([start,((start[0]+x)*.5,y-1),tip]),INK,3.4*factor)
                c.line(P([start,((start[0]+x)*.5,y-1),tip]),col,2.25*factor)
                if j<3:
                    c.poly(P([(x-1,y-1.1),(x+1.2,y-1.1),(x+2.8,y+.6),(x+.6,y+1.2)]), '#3a3a30',INK,.65)

    def head_position(self,p,view):
        s=self.s
        if view=='side':
            offset=(s.half_body-5,-2)
        elif view=='quarter':
            offset=(s.half_body*.66,-1)
        else:
            offset=(0,1)
        return self.body_point(p,offset)

    def jaw_angles(self,p):
        # Most of the opening comes from lifting the skull so the long
        # lower mandible stays clear of the floor.
        total=p.gape*self.s.gape
        low=total*(.10 if self.s.name=='gharial' else .18)
        return p.pitch+p.head_pitch-(total-low),p.pitch+p.head_pitch+low

    def bite_hitbox(self):
        """Use the front tooth row for each closed pose."""
        s = self.s
        count = next(n for row, n, _ in self.ROWS if row == 'attack_side')
        frames = []
        for frame in range(count):
            polygon = []
            if s.bite_frame <= frame < s.bite_frame + 2:
                p = self.pose('attack_side', frame, count)
                origin = self.head_position(p, 'side')
                upper, lower = self.jaw_angles(p)
                muzzle = (s.head + s.snout) * (1 - p.sweep)
                first = max(s.head + 8, muzzle * .52)
                top = max(5, s.nose_width * .45)
                bottom = max(5, s.jaw_depth * .64)
                polygon = [
                    add(origin, rot((first, -top), upper)),
                    add(origin, rot((muzzle + 3, -top), upper)),
                    add(origin, rot((muzzle + 3, bottom), lower)),
                    add(origin, rot((first, bottom), lower)),
                ]
            frames.append({'poly': polygon})
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                           (max(xs), max(ys)), (min(xs), max(ys))]}

    def draw_head(self,c,p,view):
        s=self.s
        at=self.head_position(p,view)
        upper,lower=self.jaw_angles(p)
        gh=s.name=='gharial';ca=s.name=='black_caiman'
        if view=='front':
            self.draw_front_head(c,p,at)
            return
        # The quarter skull shows both eye ridges and the dorsal surface
        # of the muzzle. The snout is narrower in depth for the gharial.
        q=view=='quarter'
        length=(s.head+s.snout)*(.64 if q else 1.)*(1-p.sweep)
        skull=s.head*(.76 if q else 1.)
        depth=s.jaw_depth
        dome=17 if gh else 22 if ca else 21
        nose_h=4.5 if gh else 12 if ca else 10.5
        jaw_outline=[(-14,0),(7,0),(skull,1),(length-7,1),(length,2),
                     (length-4,5 if gh else 8),(length*.60,depth*.55),(skull,depth*.82), (6,depth),(-12,depth*.65)]
        upper_outline=[(-15,-2),(-17,-dome*.53),(-8,-dome*.85),(3,-dome),(14,-dome*.93),
            (skull,-nose_h-3),(length*.60,-nose_h*.85),(length-13,-nose_h*.87),
            (length-6,-nose_h-2.8),(length-1,-nose_h*.80),(length+1,-1),
            (length-4,2),(skull,2),(7,1),(-12,3)]
        if q:
            spread=s.nose_width*.50
            upper_outline=[(-19,1),(-20,-dome*.55),(-10,-dome*.95),(2,-dome),(13,-dome*.88),
                (25,-dome*1.04),(34,-dome*.72),(length-10,-nose_h-spread),
                (length+1,-nose_h-spread*.45),(length+4,-2),(length-3,4),
                (skull,5),(5,4),(-14,4)]
            jaw_outline=[(-13,2),(5,4),(skull,5),(length-4,4),(length+1,4),
                         (length-5,9),(skull,depth*.8+4),(3,depth+3),(-13,depth*.72)]
        if p.gape>.03:
            # Paint the inside behind both solid jaws. The jaw edges and
            # all teeth are children of the corresponding rotating part.
            throat=skull*.82
            a=rot((throat,1),upper);b=rot((throat,2),lower)
            with c.part('mouth',at=at,parent='torso',key=('mouth',view,round(upper,5),round(lower,5),round(length,5))):
                c.poly([rot((-11,0),upper),a,lerp_tuple(a,b,.44),b,rot((-10,5),lower)],MOUTH,INK,1.0)
                c.poly([rot((-6,4),lower),lerp_tuple((1,3),b,.65),b,rot((1,9),lower)],GUM,None)
        tooth_count=s.tooth_count if not q else max(9,round(s.tooth_count*.78))
        with c.part('lower_jaw',at=at,degrees=lower,parent='torso',key=('lower',view,round(length,5),p.gape>.03)):
            shape(c,jaw_outline,s.shade,INK,1.55)
            if gh:
                line(c,[(-5,4),(skull,4.2),(length-5,4)],s.belly,2.0)
            elif ca:
                # Banded labial scales, characteristic of black caimans.
                for j in range(6):
                    x=6+j*(length-12)/6
                    y=depth*(1-.36*j/6)
                    shape(c,[(x-1.7,3),(x+2.7,2.8),(x+2.0,y-1.2),(x-1,y-1.7)],s.belly)
            else:
                shape(c,[(-7,5),(skull,4.3),(length-5,3.5),(length-9,6),(skull,depth*.70),(5,depth-1),(-7,depth*.62)],s.belly)
            if p.gape>.03:
                # The tongue lies on the inside of the lower jaw. Do not
                # fill the open air between the teeth.
                shape(c,[(-3,1),(skull*.54,-2.5),(length*.68,-1.8),
                         (length*.79,.5),(length*.48,2.7),(5,3.4)],GUM, MOUTH,.8)
            if p.gape>.03 or not ca:
                for j in range(tooth_count):
                    x=9+(length-17)*(j+.35)/tooth_count
                    h=s.tooth_height*(.62+.35*math.sin(math.pi*(j+.5)/tooth_count))
                    if not gh and j==3 and not ca:h=s.tooth_height*1.45
                    if p.gape<=.03 and not gh and j!=3:continue
                    c.poly([(x-1.45,2),(x+.3,-h+1),(x+1.4,2)],TEETH,INK,.55)
        with c.part('skull',at=at,degrees=upper,parent='torso',key=('skull',view,round(length,5),p.gape>.03)):
            shape(c,upper_outline,s.hide,INK,1.8)
            shape(c,[(-13,-dome*.5),(-4,-dome*.78),(12,-dome*.82),(skull,-nose_h-1),
                     (length-9,-nose_h),(length-5,-nose_h*.66),(skull,-nose_h*.53),
                     (9,-dome*.55),(-9,-dome*.37)],s.light)
            if q:
                shape(c,[(11,-dome*.8),(27,-dome*.8),(length-6,-nose_h-s.nose_width*.32),
                         (length,-nose_h*.55),(skull,-nose_h*.44),(11,-dome*.35)],s.light)
                line(c,[(25,-dome*.63),(length*.67,-nose_h*.88),(length-7,-nose_h*.70)],s.shade,1.)
            # Bony ridge over the eyes, heavier on the caiman. The muzzle
            # has sensory pits along the lip rather than random spots.
            line(c,[(-7,-dome*.76),(4,-dome*.99),(14,-dome*.78),(skull,-nose_h-2)],s.scute,3.2 if ca else 2.3)
            line(c,[(skull,-nose_h*.65),(length*.65,-nose_h*.58),(length-7,-nose_h*.5)],s.shade,1.15)
            for j in range(4 if gh else 6):
                x=skull+(length-skull-5)*(j+.4)/(4 if gh else 6)
                c.oval((x,-2.7 if gh else -4.2),1.0,0.75,s.shade,None)
            for x,y in [(-7,-7),(2,-4),(12,-6)]:
                c.oval((x,y),2.3,1.55,s.shade,None)
            if gh:
                # Adult male ghara at the tip of the narrow rostrum.
                shape(c,[(length-15,-4),(length-13,-10),(length-8,-15),(length-2,-13),
                         (length+2,-8),(length,-3),(length-5,0)],'#877d62',INK,1.25)
                c.oval((length-7,-10),3.5,2.1,'#aeaa88',None)
                c.oval((length-2,-7),1.8,1.05,INK,None)
            else:
                c.oval((length-8,-nose_h*.82),5 if ca else 4.5,3.3,s.scute,None)
                c.oval((length-5,-nose_h*.85),2.5,1.25,INK,None,angle=-12)
                if q:c.oval((length-11,-nose_h-s.nose_width*.22),1.9,1.2,INK,None)
            line(c,[(-7,1),(skull,1.6),(length-5,1.6)],INK,1.1)
            for j in range(tooth_count):
                x=8+(length-14)*j/tooth_count
                h=s.tooth_height*(.62+.38*math.sin(math.pi*(j+.5)/tooth_count))
                if p.gape<=.03:
                    if ca:continue
                    if not gh and j%3!=1:continue
                    h*=.64 if not gh else .84
                c.poly([(x-1.45,1.2),(x+.6,1.2+h),(x+1.4,1.2)],TEETH,INK,.55)
        eyes=[(6,-dome*.80,5.5,3.3)] if not q else [(26,-dome*.94,4.,2.7),(-1,-dome*.75,5.7,3.4)]
        for j,(x,y,rx,ry) in enumerate(eyes):
            self.draw_eye(c,p,at,upper,j,x,y,rx,ry,view)

    def draw_eye(self,c,p,at,angle,j,x,y,rx,ry,view):
        s=self.s
        loc=add(at,rot((x,y),angle))
        with c.part('eye_'+str(j),at=loc,degrees=angle,parent='skull',key=('eye',view,j,p.eye,rx,ry)):
            shape(c,[(-rx-2,1),(-rx-1,-ry*.8),(-rx*.55,-ry-2.8),(rx*.42,-ry-2.2),
                     (rx+2,-ry*.4),(rx+1,ry*.65),(0,ry+1.3)],s.scute,INK,1.25)
            if p.eye=='shut':
                line(c,[(-rx,0),(0,1.0),(rx,0)],INK,1.4)
            else:
                ry*=.70 if p.eye=='narrow' else 1.13 if p.eye=='wide' else 1.
                shape(c,[(-rx,0),(-rx*.55,-ry*.75),(0,-ry),(rx*.65,-ry*.6),(rx,0),
                         (rx*.54,ry*.75),(0,ry),(-rx*.60,ry*.6)],s.eye,INK,.8)
                px=1.0 if view!='front' else 0.
                c.oval((px,0),rx*.22,ry*.96,INK,None)
                c.disk((px-.75,-ry*.40),.85,'#f4ebc5',None)
                line(c,[(-rx-1,-ry*.65),(-1,-ry-1),(rx+1,-ry*.58)],s.light,1.05)

    def draw_front_head(self,c,p,at):
        s=self.s;gh=s.name=='gharial';ca=s.name=='black_caiman'
        wide=30 if ca else 27 if not gh else 23
        n=s.nose_width
        tip_y=13 if gh else 11
        with c.part('lower_jaw',at=at,parent='torso',key=('lower','front')):
            shape(c,[(-wide,-1),(-n-3,9),(-n,tip_y+7),(0,tip_y+10),(n,tip_y+7),(n+3,9),(wide,-1),(0,3)],s.shade,INK,1.55)
            line(c,[(-n,tip_y+5),(0,tip_y+8),(n,tip_y+5)],s.belly,2.2)
        with c.part('skull',at=at,parent='torso',key=('skull','front')):
            shape(c,[(-wide,1),(-wide-1,-9),(-wide*.77,-19),(-wide*.49,-24),(-wide*.18,-19),
                     (0,-16),(wide*.18,-19),(wide*.49,-24),(wide*.77,-19),(wide+1,-9),(wide,1),
                     (wide*.63,9),(0,13),(-wide*.63,9)],s.hide,INK,1.8)
            # Top of the projecting rostrum obscures the center of the
            # skull. The tip width is species-specific, not a shared face.
            shape(c,[(-wide*.58,-7),(-n*.74,0),(-n,tip_y-4),(-n*.87,tip_y+2),(0,tip_y+4),
                (n*.87,tip_y+2),(n,tip_y-4),(n*.74,0),(wide*.58,-7),(0,-12)],s.light,INK,1.35)
            shape(c,[(-n,tip_y-5),(-n*.8,tip_y-9),(0,tip_y-10),(n*.8,tip_y-9),(n,tip_y-5),
                (n*.86,tip_y+1),(0,tip_y+3),(-n*.86,tip_y+1)],s.hide)
            if gh:
                c.oval((0,tip_y-6),7.2,6.2,'#877d62',INK,1.2)
                c.oval((0,tip_y-3.7),2.5,1.5,INK,None)
            else:
                for x in (-n*.48,n*.48):c.oval((x,tip_y-6),2.6,1.45,INK,None)
            line(c,[(-n,tip_y),(0,tip_y+3),(n,tip_y)],INK,1.2)
            if not ca:
                for x in (-n*.72,n*.72):c.poly([(x-1.6,tip_y+1),(x+.4,tip_y+5),(x+1.6,tip_y+1)],TEETH,INK,.55)
        for j,x in enumerate((-wide*.68,wide*.68)):
            self.draw_eye(c,p,at,0,j,x,-16,5.3,3.5,'front')

    def draw_scene(self,anim,i,n,view='side'):
        p=self.pose(anim,i,n)
        if view!='side':
            p=Pose((CENTER,self.s.rest_y))
        c=PartScene(self,subpixel=True)
        self.draw_tail(c,p,view)
        if view=='front':
            self.draw_leg(c,p,False,False,view)
            self.draw_leg(c,p,False,True,view)
        else:
            self.draw_leg(c,p,True,False,view)
            self.draw_leg(c,p,False,False,view)
        self.torso(c,p,view)
        if view=='front':
            self.draw_leg(c,p,True,False,view)
            self.draw_leg(c,p,True,True,view)
        else:
            self.draw_leg(c,p,False,True,view)
            self.draw_leg(c,p,True,True,view)
        self.draw_head(c,p,view)
        if p.alarm:
            x,y=self.head_position(p,view)
            with c.part('notice_mark',at=(x+12,y-52),key='notice'):
                c.poly([(-2.6,-8),(2.6,-8),(1.6,1),(-1.6,1)],'#d05240',INK,1.)
                c.disk((0,5),2.2,'#d05240',INK,.9)
        if p.snap:
            at=self.head_position(p,view)
            upper,_=self.jaw_angles(p)
            tip=add(at,rot(((self.s.head+self.s.snout)*(1-p.sweep),0),upper))
            with c.part('snap_cue',at=tip,key='snap_cue'):
                for j in (-1,0,1):
                    c.line([(4,5*j),(12,10*j)],'#eee5c9',1.5)
        if p.rush:
            with c.part('rush',at=(p.root[0]-self.s.half_body-10,p.root[1]-18),key='rush'):
                for y,l in [(-6,22),(3,29),(12,19)]:
                    c.line([(-l,y),(0,y)],(216,207,172,140),1.25)
        return c,p

    def render_frame(self,anim,i,n):
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            c,_=self.draw_scene('turnaround',i,n,view)
            im=c.finish()
            return reflect(self,im) if i<2 else im
        else:
            c,p=self.draw_scene(anim,i,n)
            im=c.finish()
            return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
            actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            attack_hitboxes={'attack_side': self.bite_hitbox()},
            parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,
            out_dir,tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
            'canonical_transparent') if out.get(k)]+list(parts.values())
