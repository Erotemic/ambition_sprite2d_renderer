"""Shared adult human limb profiles and their projected outlines.

The joint centers and lengths stay in Figure. A profile defines the cross
section along a bone. Garments add ease to the same profile, and cut it at
an authored fraction of the bone. This keeps the shape at a garment hem
independent of sleeve length.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import cached_property
from typing import TYPE_CHECKING

from .family import family_of
from .geometry import Point, Vec3, View, cross3, interp_knots, lerp, norm3, smoothstep, sub3

if TYPE_CHECKING:
    from .body import Figure


def _dot(a, b):
    return sum(x*y for x,y in zip(a,b))


@dataclass(frozen=True)
class LimbProfile:
    a: Vec3
    b: Vec3
    r0: float
    r1: float
    kind: str
    strength: float = 1.0
    ease0: float = 0.0
    ease1: float = 0.0
    calf_radius: float = 0.0
    axilla_end: float = .38
    #: Construction of a garment on this profile (empty for bare skin).
    cloth: str = ""
    #: Anatomical shoulder saddle; classic rigs keep their old caps.
    shoulder_saddle: bool = False

    def shell(self, start: float, end: float) -> LimbProfile:
        """Add cloth ease in cm, without moving the bone."""
        return replace(self, ease0=self.ease0+start, ease1=self.ease1+end)

    def _calf_bump(self, t: float) -> float:
        return interp_knots(t, ((0.,0.),(.30,1.),(1.,0.))) * self.strength

    def _upper_arm_root(self, t: float) -> float:
        """How strongly the proximal deltoid should blend into the torso."""
        if self.kind != "upper_arm":
            return 0.0
        if self.shoulder_saddle:
            return 1.-smoothstep(0.,self.axilla_end,t)
        return interp_knots(t / self.axilla_end, ((0.,1.),(.27,.82),(.58,.28),(1.,0.)))

    def medial_web(self, t: float) -> float:
        """Half of the additional medial reach of the proximal deltoid.

        The lateral cross-section grows by this amount while its center
        shifts the same distance inward. This creates an axillary fold
        into the ribcage without inflating the outside of the shoulder.
        It vanishes below the armpit and remains independent of cloth ease.
        """
        if self.kind != "upper_arm":
            return 0.
        f = t / self.axilla_end
        if self.shoulder_saddle:
            web = (.68+.32*smoothstep(0.,.40,f))*(1.-smoothstep(.40,1.,f))
        else:
            web = interp_knots(f, ((0.,.68),(.40,1.),(.73,.46),(1.,0.)))
        return self.r0 * (.18 + .055*self.strength)*web

    def radii(self, t: float) -> tuple[float, float]:
        """Lateral and sagittal half-widths at a bone fraction."""
        t = max(0., min(1., t))
        ease = lerp(self.ease0,self.ease1,t)
        if self.kind == "calf":
            bump = self._calf_bump(t)
            r = lerp(self.r0,self.r1,t) + max(0.,self.calf_radius-lerp(self.r0,self.r1,.30))*bump
            return r+ease, r*(1.+.10*bump)+ease
        upper = self.kind == "upper_arm"
        # Broad proximal muscle, then a smooth taper toward the joint.
        # Endpoints remain compatible with the existing elbow and wrist.
        shape = (math.sin(math.pi*t)**2 * (1.35-t) if upper else
                 6.2*t*(1-t)**3)
        amplitude = (.19 if upper else .28)*max(self.r0,self.r1)*self.strength
        r = lerp(self.r0,self.r1,t) + amplitude*shape
        # The deltoid and forearm are not circular in cross section.
        ratio = 1.0 + self.strength*((-.13*(1-t)**2 + .09*shape) if upper else -.12*shape)
        root = 1. - (.10 + .07*self.strength)*self._upper_arm_root(t)
        # Woven and knitted cloth hangs off the deltoid and relaxes over
        # the biceps rather than following every muscular contour. The
        # extra ease is zero at both hinges, so adjoining pieces still fit.
        fullness = {"jersey": .06, "woven": .17, "knit": .22,
                    "tailored": .09, "canvas": .10, "draped": .25}.get(self.cloth, 0.)
        drape = fullness * max(0., ease) * math.sin(math.pi*t)**2
        return r*root+self.medial_web(t)+ease+drape, r*ratio*root+ease+drape

    @cached_property
    def frame(self) -> tuple[Vec3,Vec3]:
        axis = norm3(sub3(self.b,self.a))
        # Use a stable reference for a horizontal bone as well as a hanging one.
        ref = (0.,0.,1.) if abs(axis[0]) > .95 else (1.,0.,0.)
        depth = norm3(cross3(ref,axis))
        return norm3(cross3(axis,depth)),depth

    def center(self, view: View, t: float) -> Point:
        x,y,z=(lerp(a,b,t) for a,b in zip(self.a,self.b))
        if self.kind == "calf":
            # The calf belly grows behind the tibia, not into the shin.
            _,depth=self.frame
            shift=-.12*self.calf_radius*self._calf_bump(t)
            x,y,z=(x+shift*depth[0],y+shift*depth[1],z+shift*depth[2])
        if self.kind == "upper_arm":
            lateral,_ = self.frame
            # The local lateral axis points roughly toward body-left on
            # both arms. Explicitly choose its inward direction.
            sign = -math.copysign(1., self.a[0]*lateral[0])
            shift = sign*self.medial_web(t)
            axis = norm3(sub3(self.b,self.a))
            down = (.08 + .04*self.strength)*min(self.r0,self.r1)*self._upper_arm_root(t)
            x,y,z = (x+shift*lateral[0]+down*axis[0],
                     y+shift*lateral[1]+down*axis[1],
                     z+shift*lateral[2]+down*axis[2])
        return view.project((x,y,z))

    def projected_radius(self, view: View, t: float) -> float:
        """Support of the section ellipse normal to the projected bone."""
        if ((self.kind == "upper_arm" and t == 1.) or
                (self.kind == "forearm" and t == 0.)):
            # A common hinge support, irrespective of projected bone angle.
            return self.radii(t)[0]
        lateral,depth=self.frame
        A,B = view.project(self.a),view.project(self.b)
        dx,dy=B[0]-A[0],B[1]-A[1]
        length=math.hypot(dx,dy)
        if length < 1e-8:
            return max(self.radii(t))
        n=(-dy/length,dx/length)
        r,d=self.radii(t)
        support = math.hypot(r*_dot(n,view.project(lateral)),d*_dot(n,view.project(depth)))
        if self.kind == "upper_arm":
            support = lerp(support, r, smoothstep(.85,1.,t))
        elif self.kind == "forearm":
            support = lerp(r, support, smoothstep(0.,.15,t))
        return support

    def outline(self, view: View, t0: float = 0., t1: float = 1., *,
                round_a: bool = True, round_b: bool = True) -> LimbOutline:
        """Project a cut of the full profile, with separate rails and caps."""
        A,B=view.project(self.a),view.project(self.b)
        dx,dy=B[0]-A[0],B[1]-A[1]
        length=math.hypot(dx,dy) or 1.
        u=(dx/length,dy/length)
        if abs(dx)+abs(dy)<1e-8:
            u=(0.,1.)
        n=(-u[1],u[0])
        def section(t):
            return (*self.center(view,t),self.projected_radius(view,t))

        # The anatomical upper arm starts at an oblique shoulder saddle,
        # not a level circular cross-section. Its medial root reaches up
        # under the clavicle; the lateral root runs down into the deltoid.
        # Project the same body-side direction in every view. Both cloth
        # and skin use the same axial offsets, so the sleeve cannot acquire
        # a different shoulder socket just because it has more ease.
        slope = 0.
        if self.shoulder_saddle and self.kind == "upper_arm":
            lateral, _ = self.frame
            outward = math.copysign(1., self.a[0]*lateral[0])
            slope = .70*self.r0*outward*_dot(n,view.project(lateral))

        def point(sec, side, axial=0., *, t=0.):
            x,y,r=sec
            axial += side*slope*(1.-smoothstep(0.,self.axilla_end,t))
            return (x+side*r*n[0]+axial*u[0],y+side*r*n[1]+axial*u[1])
        ts=[lerp(t0,t1,i/16) for i in range(17)]
        if self.kind == "upper_arm" and t0 < self.axilla_end < t1:
            # The boundary between backed silhouette and exposed ink must
            # be exactly the same point on both rails, including short sleeves.
            ts=sorted(set(ts+[self.axilla_end]))
        sections=[section(t) for t in ts]
        negative=[point(sec,-1.,t=t) for sec,t in zip(sections,ts)]
        positive=[point(sec,1.,t=t) for sec,t in zip(sections,ts)]
        def cap(t, proximal, rounded):
            start=1. if proximal else -1.
            sec=sections[0] if proximal else sections[-1]
            if not rounded:
                return [point(sec,start,t=t),point(sec,-start,t=t)]
            r,d=self.radii(t)
            root = self._upper_arm_root(t) if proximal else 0.0
            scale=(.88-.24*self.strength if self.kind == "upper_arm" and proximal and t==0. else .88)
            scale *= 1.0 - .10 * root
            # Medial overlap is lateral reach, not extra height above the
            # shoulder. Do not let the new web inflate the cap axially.
            extent=(r-self.medial_web(t)+d)*.5*scale
            if self.shoulder_saddle and proximal and t == 0.:
                # Lift the medial crown beneath the clavicle. The extra
                # overlap diminishes as the camera turns to the side;
                # it is the projected lateral reach of the saddle, not a
                # taller shoulder ball in profile.
                extent += .32*abs(slope)
            if self.cloth and proximal and self.kind == "upper_arm" and t == 0.:
                # The sleeve crown needs room around the deltoid, not a
                # second inflated shoulder ball. Keep the anatomical cap
                # height and spend most added ease across the shoulder.
                extra = max(0., self.ease0)*scale
                retain = {"jersey": .32, "woven": .42, "knit": .46,
                          "tailored": .64, "canvas": .57, "draped": .48}[self.cloth]
                if self.shoulder_saddle:
                    # The higher medial crown must remain inside the
                    # enclosing sleeve, even when the sleeve is wider
                    # than the skin. Keep enough axial ease for that join.
                    retain = max(.64,retain)
                extent -= (1.-retain)*extra
            # Both parts at the elbow use the same circular hinge in the
            # projected plane. A rotating half-ellipse leaves a step (and
            # can uncover a wedge) when the two axes diverge.
            if ((self.kind == "upper_arm" and not proximal and t == 1.)
                    or (self.kind == "forearm" and proximal and t == 0.)):
                extent = sec[2]
            # Continue the rails tangentially into the shoulder crown.
            # A pure semicircle meets the sloping deltoid at a corner.
            # The correction is local to the proximal cap, vanishes at
            # both endpoints and its middle, and is independent of cut
            # length (short and long sleeves have identical roots).
            tangents = None
            if self.shoulder_saddle and proximal and t == 0.:
                next_sec = section(.002)
                tangents = {}
                for sign in (-1.,1.):
                    a = point(sec,sign,t=0.)
                    b = point(next_sec,sign,t=.002)
                    delta = (b[0]-a[0],b[1]-a[1])
                    tangents[sign] = max(-.65,min(.65,_dot(delta,n)/max(.0001,_dot(delta,u))))
            pts=[]
            for i in range(13):
                theta = math.pi*i/12
                side = start*math.cos(theta)
                axial = (-1. if proximal else 1.)*extent*math.sin(theta)
                # A shoulder cap reads better as a flattened deltoid than as a
                # symmetric ball joint: it climbs the torso broadly but does
                # not project as far past the clavicle.
                if root > 0.0:
                    side *= 1.0 - .10*root*math.sin(theta)**2
                    axial *= 1.0 - .18*root*(1.0-abs(math.cos(theta)))
                q = point(sec,side,axial,t=t)
                if tangents is not None and 0 < i < 12:
                    correction = axial*tangents[math.copysign(1.,side)]*abs(math.cos(theta))**3
                    q = (q[0]+correction*n[0],q[1]+correction*n[1])
                pts.append(q)
            return pts
        return LimbOutline(negative,positive,cap(t0,True,round_a),cap(t1,False,round_b),ts)


@dataclass(frozen=True)
class LimbOutline:
    negative: list[Point]
    positive: list[Point]
    start_cap: list[Point]
    end_cap: list[Point]
    fractions: list[float]

    @property
    def polygon(self) -> list[Point]:
        return self.negative + self.end_cap[1:-1] + self.positive[::-1] + self.start_cap[1:-1]

    def band(self, frac: float, *, right: bool = False, root_fade: float = 0.) -> list[Point]:
        """Shade inside the actual silhouette, not a second linear tube."""
        a,b=self.negative,self.positive
        if (a[0][0]>b[0][0]) != right:
            a,b=b,a
        f=max(0.,min(.45,frac))
        interior=[(lerp(x,X,f*w),lerp(y,Y,f*w)) for (x,y),(X,Y),w in
                  zip(a,b,(smoothstep(0.,root_fade,t) if root_fade else 1. for t in self.fractions))]
        return a+interior[::-1]


def arm_profile(fig: Figure, side: str, upper: bool) -> LimbProfile | None:
    """Use human anatomy for human rigs. Keep other species' authored limbs."""
    if fig.species != 'human':
        return None
    j=fig.joints
    rs,re,rw=fig.arm_r
    start,end=('shoulder','elbow') if upper else ('elbow','wrist')
    r0,r1=(rs*.86,re) if upper else (re,rw)
    # The crew family deliberately uses stockier, less tapered limbs.
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    a,b = j[f'{side}_{start}'],j[f'{side}_{end}']
    # The axilla is related to the height of the ribcage rather than a
    # screen-space guess or a constant distance down the sleeve.
    axilla = max(.25,min(.43,(fig.y_chest+.045*fig.T-a[1])/max(b[1]-a[1],1e-6))) if upper else .38
    return LimbProfile(a,b,r0,r1,"upper_arm" if upper else "forearm",strength,axilla_end=axilla,
                       shoulder_saddle=upper and fig.anatomical_neck)


def calf_profile(fig: Figure, side: str) -> LimbProfile | None:
    """Keep the knee and ankle joint widths; put calf fullness below the knee."""
    if fig.species != "human":
        return None
    _,rk,rc,ra=fig.leg_r
    j=fig.joints
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    return LimbProfile(j[f"{side}_knee"],j[f"{side}_ankle"],rk*1.05,ra,"calf",strength,calf_radius=rc)
