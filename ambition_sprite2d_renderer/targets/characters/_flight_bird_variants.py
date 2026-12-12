"""Species-specific flight morphology and local motion.

The common flight renderer publishes the part hierarchy. These profiles
select different wing planforms, body shapes, and motion strategies.
All wing angles are absolute screen angles; the wrist remains attached
at the end of the humerus. The engine controls world movement.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.rig import add, rotate_point as rot, frame_phase, smoothstep, smooth_track
from ._flight_bird_family import (
    FlightBird, Pose, PARROT as BASE_PARROT, CONDOR as BASE_CONDOR,
    FRIGATE as BASE_FRIGATE, LOOPS, feather, line, shape,
)

PARROT = replace(BASE_PARROT, arm=29., hand=39., chord=25., primary_count=7,
                 body=(27., 27.), head=(19., 19.), tail=33.)
CONDOR = replace(BASE_CONDOR, arm=96., hand=102., chord=61., primary_count=9,
                 body=(51., 34.), head=(18., 18.), tail=48.)
FRIGATE = replace(BASE_FRIGATE, arm=102., hand=119., chord=29., primary_count=8,
                  body=(39., 16.), head=(13., 12.), tail=112.)


@dataclass(frozen=True)
class WingPlan:
    # Normalized local coordinates: x in chord units, y in bone lengths.
    # The leading edge is on the positive-x side of the bone.
    primary_tips: tuple[tuple[float, float], ...]
    primary_widths: tuple[float, ...]
    secondary_tips: tuple[float, ...]
    arm_cover: tuple[tuple[float, float], ...]
    hand_cover: tuple[tuple[float, float], ...]
    pointed: bool = False
    pale_panel: bool = False


PARROT_WING = WingPlan(
    ((-1.05,-.42),(-1.07,-.67),(-.88,-.88),(-.62,-1.04),(-.30,-1.09),(.05,-1.04),(.27,-.90)),
    (.24,.25,.25,.25,.23,.21,.18),
    (.70,.87,1.00,1.07,1.07,.99,.84),
    ((-.46,.22),(.23,.17),(.44,-.24),(.39,-.59),(.24,-1.10),(-.30,-1.12),(-.68,-.79),(-.78,-.35)),
    ((-.50,.18),(.23,.18),(.39,-.21),(.22,-.62),(-.10,-.83),(-.51,-.74),(-.72,-.35)),
)
CONDOR_WING = WingPlan(
    ((-1.20,-.37),(-1.23,-.59),(-1.12,-.82),(-.91,-1.04),(-.60,-1.22),(-.22,-1.29),(.14,-1.25),(.43,-1.10),(.53,-.89)),
    (.23,.22,.20,.18,.15,.14,.13,.13,.12),
    (.83,1.00,1.14,1.22,1.24,1.22,1.16,1.08,1.00),
    ((-.49,.19),(.30,.17),(.40,-.22),(.34,-.58),(.21,-1.09),(-.31,-1.11),(-.78,-.79),(-.88,-.42),(-.76,-.07)),
    ((-.58,.19),(.21,.17),(.33,-.28),(.27,-.57),(.08,-.79),(-.35,-.74),(-.76,-.43)),
    pale_panel=True,
)
FRIGATE_WING = WingPlan(
    ((-1.05,-.37),(-1.03,-.49),(-.92,-.64),(-.73,-.81),(-.49,-.97),(-.23,-1.08),(.02,-1.17),(.24,-1.22)),
    (.20,.18,.17,.15,.14,.12,.10,.085),
    (.48,.65,.85,.99,1.08,1.12,1.09,.96),
    ((-.39,.12),(.29,.10),(.49,-.37),(.47,-.74),(.25,-1.08),(-.24,-1.11),(-.70,-.70),(-.71,-.39),(-.53,-.02)),
    ((-.43,.14),(.25,.12),(.34,-.27),(.20,-.58),(.14,-1.04),(-.11,-.93),(-.52,-.61),(-.65,-.33)),
    pointed=True,
)


def phase(row, i, n):
    t = frame_phase(i,n,row in LOOPS)
    return t, math.tau*t


class PlanformBird(FlightBird):
    """Common two-bone wing construction with authored species planforms."""
    plan: WingPlan
    # (upper, absolute hand angle) in front and three-quarter views.
    # The opposite front wing is its reflection, not a different skeleton.
    front_angles: tuple[float, float]
    quarter_angles: tuple[tuple[float, float], tuple[float, float]]
    # Side offsets model the projected far wing in the side view.
    far_offset: tuple[float, float]
    shoulder: tuple[float, float]

    def wing_geometry(self,p,near,view):
        s=self.s; bx,by=s.body
        mirror = view != 'side' and not near
        if view=='side':
            sx,sy=self.shoulder
            offset=(bx*sx,-by*sy) if near else (bx*(sx+.37),-by*(sy+.23))
            a=p.pitch+p.wing
            b=a+p.wrist
            if not near:
                a+=self.far_offset[0]; b+=self.far_offset[1]
        elif view=='quarter':
            offset=(-bx*.31,-by*.43) if near else (bx*.32,-by*.52)
            a,b=self.quarter_angles[0 if near else 1]
        else:
            offset=(-bx*.40,-by*.43) if near else (bx*.40,-by*.43)
            a,b=self.front_angles
            if not near:a,b=-a,-b
        shoulder=self.point(p,offset)
        wrist=add(shoulder,rot((0,-s.arm),a))
        tip=add(wrist,rot((0,-s.hand),b))
        return shoulder,wrist,tip,a,b,mirror

    def wing(self,c,p,near,view):
        s=self.s; plan=self.plan; name='near' if near else 'far'
        shoulder,wrist,_,a,b,mirror=self.wing_geometry(p,near,view)
        shaded=not near and view!='front'
        main=s.dark if shaded else s.plumage
        cover=s.plumage if shaded else s.mid
        light=s.mid if shaded else s.light
        W,A,H=s.chord,s.arm,s.hand
        def point(q, length):
            return ((-1 if mirror else 1)*q[0]*W,q[1]*length)
        def poly(points,length,col,edge=None,width=1.3):
            shape(c,[point(q,length) for q in points],col,edge,width)
        def vane(start,end,length,width,col,edge=s.ink,shaft=None,pointed=False):
            feather(c,point(start,length),point(end,length),width*W,col,edge,shaft,pointed)
        # Draw the hand first. The upper cover overlaps its root.
        with c.part(name+'_hand',at=wrist,degrees=b,parent=name+'_wing',key=('hand',shaded,mirror)):
            if plan.pointed:
                poly(((.22,.16),(.30,-.35),(.25,-.82),(.19,-1.09),(-.10,-.96),(-.46,-.64),(-.83,-.37),(-.36,-.05)),H,s.flight)
            for j,(tip,width) in enumerate(zip(plan.primary_tips,plan.primary_widths)):
                u=j/(len(plan.primary_tips)-1)
                vane((-.23+.42*u,-.05-.22*u),tip,H,width,s.flight,s.ink,
                     s.dark if self.s.kind!='frigate' else None,pointed=plan.pointed)
            poly(plan.hand_cover,H,main)
            # The coverts follow the outer finger rather than a separate plate.
            for j in range(len(plan.primary_tips)):
                u=j/(len(plan.primary_tips)-1)
                end=plan.primary_tips[j]
                vane((.05+.08*u,-.06),(.61*end[0],.61*end[1]),H,
                     .19 if not plan.pointed else .14,cover if j%3==0 else main,None)
            poly(((.20,.13),(.29,-.22),(.17,-.46),(-.04,-.52),(-.22,-.28),(-.18,.02)),H,cover)
        with c.part(name+'_wing',at=shoulder,degrees=a,parent='torso',key=('wing',shaded,mirror)):
            if plan.pointed:
                poly(((.29,.05),(.48,-.38),(.43,-.78),(.19,-1.10),(-.73,-1.10),(-.89,-.82),(-.77,-.46),(-.38,-.14)),A,s.flight)
            for j,tip in enumerate(plan.secondary_tips):
                u=j/(len(plan.secondary_tips)-1)
                y=-.07-.86*u
                vane((-.06,y),(-tip,y-.18),A,.21 if not plan.pointed else .17,s.flight,
                     s.ink,s.dark if not plan.pointed else None,pointed=plan.pointed)
            poly(plan.arm_cover,A,main)
            # Broad, coherent feather bands. The condor's white band belongs
            # to the upper wing, not the fingered black primaries.
            for j,tip in enumerate(plan.secondary_tips):
                u=j/(len(plan.secondary_tips)-1); y=-.10-.79*u
                if plan.pale_panel:
                    col=('#c2bfb7' if shaded else '#ece9df') if j%3 else ('#a7a49f' if shaded else '#d2cec4')
                    vane((-.04,y),(-tip*.82,y-.13),A,.195,col,None)
                elif self.s.kind=='parrot':
                    vane((.02,y),(-tip*.77,y-.13),A,.22,cover,None)
                    line(c,[point((-.18,y-.055),A),point((-.38,y-.13),A),point((-.59,y-.12),A)],light,1.0)
                else:
                    vane((.10,y),(-tip*.66,y-.16),A,.16,cover,None,pointed=True)
            poly(((.22,.10),(.35,-.22),(.28,-.55),(.19,-.94),(-.02,-1.07),(-.20,-.83),(-.16,-.42),(-.27,-.06)),A,cover)
            # A narrow leading-edge highlight stops before the wrist.
            line(c,[point(q,A) for q in ((.20,.02),(.36,-.24),(.30,-.52),(.20,-.91))],light,1.0)

    def torso_outline(self,view):
        raise NotImplementedError

    def torso(self,c,p,view):
        s=self.s; bx,by=s.body
        def Q(pts): return [(x*bx,y*by) for x,y in pts]
        outline,highlight,belly=self.torso_outline(view)
        with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
            shape(c,Q(outline),s.plumage,s.ink,1.8)
            shape(c,Q(highlight),s.mid)
            shape(c,Q(belly),s.dark)
            self.breast_feathers(c,view)

    def breast_feathers(self,c,view):
        pass


class ParrotBird(PlanformBird):
    plan=PARROT_WING
    front_angles=(-57.,-97.)
    quarter_angles=((-59.,-99.),(42.,82.))
    far_offset=(27.,39.)
    shoulder=(-.30,.39)

    def pose(self,row,i,n):
        if row=='brain_windup':
            row='windup'
        p=super().pose(row,i,n)
        t,a=phase(row,i,n)
        if row in ('idle','walk'):
            # Fast, deep flaps. The body remains upright at low speed.
            stroke=a+.30*math.sin(a)
            p.wing=-72+55*math.cos(stroke)
            p.wrist=-18-27*math.sin(stroke+.35)
            p.pitch=(-12 if row=='idle' else 3)+5*math.sin(a-.3)
            p.root=add(self.s.root,(2*math.sin(a),4*math.sin(a-.8)))
            p.tail=-12+9*math.sin(a-.6)
        elif row=='glide':
            p.wing=-83+4*math.sin(a);p.wrist=-15+3*math.sin(a)
            p.pitch=4.;p.tail=-8.
        elif row=='notice':
            k=math.sin(math.pi*t);p.wing=-61+31*k;p.wrist=-23-20*k;p.pitch=-18*k
            p.foot=.42*k
        elif row=='windup':
            p.wing=-28+11*math.sin(a);p.wrist=-51;p.pitch=-4.
            p.foot=.10;p.tail=-25.
        elif row=='attack_side':
            k=smooth_track(t,[(0,0),(.17,.34),(.375,1),(.50,.86),(.80,0)])
            p.root=add(self.s.root,(15*k,14*k))
            p.wing=-42-74*k;p.wrist=-23-14*k;p.pitch=8+18*k-12*smoothstep(t)
            p.gape=smooth_track(t,[(0,.28),(.25,.82),(.50,.08),(1,0)])
            p.foot=.08;p.tail=-8-12*k
            p.swipe=1. if .375<=t<=.50 else 0.
        return p

    @staticmethod
    def eyes(view):
        if view=='side': return [(.39,-.24)]
        if view=='quarter': return [(.78,-.35),(-.29,-.23)]
        return [(-.48,-.26),(.48,-.26)]

    def head_placement(self,p,view):
        bx,by=self.s.body
        offset=(bx*.62,-by*.77) if view=='side' else (bx*.26,-by*.80) if view=='quarter' else (0.,-by*.87)
        return self.point(p,offset), p.pitch*.35 if view=='side' else 0.

    def torso_outline(self,view):
        if view=='side':
            o=[(-1.02,.22),(-.84,-.56),(-.28,-.96),(.48,-.91),(.99,-.42),(1.06,.29),(.72,.88),(.10,1.03),(-.55,.75)]
            h=[(-.82,-.30),(-.47,-.76),(.18,-.86),(.65,-.54),(.32,-.28),(-.38,-.30)]
            b=[(-.83,.36),(-.30,.70),(.33,.68),(.86,.35),(.71,.86),(.10,.99),(-.52,.73)]
        elif view=='quarter':
            o=[(-.98,.12),(-.72,-.65),(-.14,-.96),(.55,-.85),(.96,-.32),(.97,.37),(.56,.91),(-.11,1.03),(-.73,.64)]
            h=[(-.75,-.37),(-.27,-.77),(.36,-.78),(.70,-.38),(.22,-.20),(-.38,-.23)]
            b=[(-.83,.27),(-.33,.68),(.32,.67),(.83,.32),(.56,.88),(-.11,.97),(-.70,.62)]
        else:
            o=[(-.80,-.37),(-.56,-.82),(0,-.97),(.56,-.82),(.80,-.37),(.82,.39),(.55,.89),(0,1.04),(-.55,.89),(-.82,.39)]
            h=[(-.68,-.34),(-.43,-.71),(0,-.83),(.43,-.71),(.68,-.34),(0,-.17)]
            b=[(-.76,.34),(-.40,.69),(0,.78),(.40,.69),(.76,.34),(.53,.89),(0,1.),(-.53,.89)]
        return o,h,b

    def breast_feathers(self,c,view):
        s=self.s; bx,by=s.body
        for j in range(4):
            for k in range(5 if j<3 else 4):
                x=(-.54+.25*k+.095*(j%2))*bx;y=(-.30+.235*j)*by
                # A small scallop follows the feather's rounded end.
                line(c,[(x-3.2,y-1),(x-1.7,y+1.9),(x+.6,y+2.6),(x+3.6,y+.5)],s.light,.95)


class CondorBird(PlanformBird):
    plan=CONDOR_WING
    front_angles=(-88.,-93.)
    quarter_angles=((-86.,-94.),(69.,83.))
    far_offset=(21.,31.)
    shoulder=(-.40,.42)

    def pose(self,row,i,n):
        p=super().pose(row,i,n)
        t,a=phase(row,i,n)
        if row in ('idle','glide'):
            p.wing=-88+3*math.sin(a);p.wrist=-5+3*math.sin(a+.7)
            p.pitch=1.5*math.sin(a);p.root=add(self.s.root,(0,1.8*math.sin(a)))
            p.foot=0.;p.tail=3*math.sin(a-.5)
        elif row=='walk':
            # Slow, powerful downstroke, not the parrot's hovering posture.
            p.wing=-81+34*math.cos(a);p.wrist=-8-19*math.sin(a)
            p.pitch=3+2*math.sin(a);p.root=add(self.s.root,(0,3*math.sin(a-.4)))
            p.tail=4*math.sin(a-.7)
        elif row=='notice':
            k=math.sin(math.pi*t);p.wing=-87+23*k;p.wrist=-12-11*k;p.pitch=8*k
            p.foot=.14*k;p.gape=.3*k
        elif row=='windup':
            p.wing=-42+5*math.sin(a);p.wrist=-15;p.pitch=4.;p.foot=.48;p.tail=-8
        elif row=='attack_side':
            k=math.sin(math.pi*t)**1.25
            p.wing=-42-57*k;p.wrist=-10-9*k;p.pitch=5+25*k-12*smoothstep(t)
            p.foot=.36+.50*k;p.tail=-9+10*t;p.gape=.2+.32*k
        return p

    def head_placement(self,p,view):
        bx,by=self.s.body
        # The exposed neck reaches forward from the shoulder in a dive.
        offset=(bx*(1.02+.10*p.swipe),-by*.67) if view=='side' else (bx*.45,-by*.76) if view=='quarter' else (0.,-by*.88)
        return self.point(p,offset), p.pitch*.55 if view=='side' else 0.

    def near_feet_above_wing(self,p,view):
        return view=='side' and p.foot>.25

    def torso_outline(self,view):
        if view=='side':
            o=[(-1.08,.14),(-.88,-.50),(-.36,-.92),(.31,-.95),(.82,-.55),(1.01,.02),(.78,.67),(.20,.96),(-.51,.75)]
            h=[(-.83,-.32),(-.33,-.77),(.31,-.83),(.65,-.44),(.12,-.25),(-.47,-.29)]
            b=[(-.86,.35),(-.35,.62),(.37,.64),(.86,.23),(.77,.64),(.20,.91),(-.52,.71)]
        elif view=='quarter':
            o=[(-.98,.11),(-.83,-.50),(-.31,-.90),(.36,-.92),(.89,-.40),(.91,.23),(.57,.83),(-.11,.99),(-.71,.67)]
            h=[(-.78,-.29),(-.35,-.74),(.31,-.79),(.63,-.41),(.16,-.22),(-.43,-.29)]
            b=[(-.79,.35),(-.30,.65),(.37,.61),(.81,.24),(.56,.80),(-.11,.94),(-.68,.63)]
        else:
            o=[(-.72,-.45),(-.50,-.88),(0,-.99),(.50,-.88),(.72,-.45),(.68,.35),(.40,.86),(0,.98),(-.40,.86),(-.68,.35)]
            h=[(-.60,-.43),(-.36,-.77),(0,-.86),(.36,-.77),(.60,-.43),(0,-.27)]
            b=[(-.64,.33),(-.34,.66),(0,.75),(.34,.66),(.64,.33),(.40,.82),(0,.94),(-.40,.82)]
        return o,h,b

    def breast_feathers(self,c,view):
        s=self.s;bx,by=s.body
        for j in range(2):
            for k in range(5):
                x=(-.51+.23*k+.05*j)*bx;y=(-.13+.25*j)*by
                feather(c,(x+2,y-4),(x-3,y+7),4.1,s.mid,None)


class FrigateBird(PlanformBird):
    plan=FRIGATE_WING
    front_angles=(-62.,-111.)
    quarter_angles=((-63.,-111.),(46.,99.))
    far_offset=(25.,24.)
    shoulder=(-.38,.45)

    def pose(self,row,i,n):
        if row=='brain_windup':
            row='windup'
        p=super().pose(row,i,n)
        t,a=phase(row,i,n)
        if row in ('idle','glide'):
            p.wing=-65+4*math.sin(a);p.wrist=-45+4*math.sin(a+.6)
            p.pitch=2*math.sin(a);p.root=add(self.s.root,(0,1.4*math.sin(a)))
            p.tail=-2+8*math.sin(a-.5);p.foot=0.;p.pouch=.04
        elif row=='walk':
            p.wing=-70+28*math.cos(a);p.wrist=-42-24*math.sin(a+.2)
            p.pitch=4+3*math.sin(a);p.root=add(self.s.root,(0,2.5*math.sin(a-.6)))
            p.tail=6*math.sin(a-.5);p.pouch=.04
        elif row=='notice':
            k=math.sin(math.pi*t);p.wing=-62+13*k;p.wrist=-46;p.pitch=-8*k
            p.gape=.46*k;p.pouch=.06+.94*k;p.foot=0.
        elif row=='windup':
            p.wing=-39+7*math.sin(a);p.wrist=-65;p.pitch=13;p.foot=0.;p.pouch=.05;p.tail=16
            p.gape=.22
        elif row=='attack_side':
            k=smooth_track(t,[(0,0),(.18,.45),(.33,1),(.50,.92),(.73,.26),(1,0)])
            p.root=add(self.s.root,(24*k,21*k))
            p.wing=-44-70*k;p.wrist=-55+34*k;p.pitch=10+16*k-18*smoothstep(t)
            p.gape=smooth_track(t,[(0,.17),(.25,.72),(.375,.48),(.50,.04),(1,0)])
            p.foot=0.;p.tail=16-20*k;p.pouch=.035
        return p

    def torso_outline(self,view):
        if view=='side':
            o=[(-1.15,.04),(-.74,-.54),(.02,-.85),(.70,-.66),(1.07,-.18),(.95,.47),(.28,.82),(-.49,.54)]
            h=[(-.79,-.35),(-.14,-.70),(.52,-.56),(.70,-.32),(.05,-.20),(-.45,-.20)]
            b=[(-.87,.22),(-.22,.53),(.44,.49),(.95,.13),(.80,.56),(.28,.78),(-.52,.50)]
        elif view=='quarter':
            o=[(-1.04,.14),(-.65,-.65),(-.05,-.88),(.62,-.63),(.97,-.18),(.87,.47),(.38,.85),(-.18,.88),(-.73,.55)]
            h=[(-.75,-.33),(-.19,-.72),(.45,-.58),(.69,-.29),(.09,-.20),(-.40,-.23)]
            b=[(-.79,.25),(-.29,.57),(.35,.58),(.86,.17),(.73,.52),(.38,.79),(-.18,.83),(-.69,.52)]
        else:
            o=[(-.62,-.36),(-.44,-.78),(0,-.89),(.44,-.78),(.62,-.36),(.55,.43),(0,.88),(-.55,.43)]
            h=[(-.50,-.32),(-.30,-.65),(0,-.72),(.30,-.65),(.50,-.32),(0,-.20)]
            b=[(-.52,.25),(-.24,.57),(0,.69),(.24,.57),(.52,.25),(.46,.45),(0,.82),(-.46,.45)]
        return o,h,b

    def tail(self,c,p,view):
        # A central fan and two separately hinged streamers. The side view
        # shows a narrow fork; the front view shows its full spread.
        s=self.s; bx,by=s.body; L=s.tail
        pos=self.point(p,(-bx*.86,by*.17) if view=='side' else (-bx*.42,by*.47) if view=='quarter' else (0,by*.55))
        angle=p.pitch+p.tail if view=='side' else 0.
        with c.part('tail',at=pos,degrees=angle,parent='torso',key=('tail',view)):
            if view=='front':
                shape(c,[(-8,-2),(8,-2),(11,L*.21),(0,L*.38),(-11,L*.21)],s.dark,s.ink,1.1)
            else:
                shape(c,[(5,-6),(7,5),(-L*.24,9),(-L*.42,0),(-L*.24,-7)],s.dark,s.ink,1.1)
        for sign in (-1,1):
            if view=='front':
                offset=(sign*4,L*.10); yaw=sign*(-16.)
                pts=[(-3,-3),(4,-3),(6,L*.29),(4,L*.66),(0,L*.94),(-2,L*.64),(-6,L*.26)]
            else:
                offset=(-L*.11,sign*3);yaw=sign*((8.5+2.*math.sin(math.radians(p.tail*3))-5.*p.swipe) if view=='side' else 15.)
                l=L*(.91 if view=='side' else .68)
                pts=[(3,-4),(4,4),(-l*.27,6),(-l*.65,3),(-l,0),(-l*.65,-4),(-l*.29,-6)]
            at=add(pos,rot(offset,angle))
            with c.part('tail_streamer_'+str(sign),at=at,degrees=angle+yaw,parent='tail',key=('streamer',view,sign)):
                shape(c,pts,s.dark if sign<0 else s.plumage,s.ink,1.1)
