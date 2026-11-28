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
from .geometry import Point, Vec3, View, cross3, interp_knots, lerp, norm3, sub3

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

    def shell(self, start: float, end: float) -> LimbProfile:
        """Add cloth ease in cm, without moving the bone."""
        return replace(self, ease0=self.ease0+start, ease1=self.ease1+end)

    def _calf_bump(self, t: float) -> float:
        return interp_knots(t, ((0.,0.),(.30,1.),(1.,0.))) * self.strength

    def _upper_arm_root(self, t: float) -> float:
        """How strongly the proximal deltoid should blend into the torso."""
        if self.kind != "upper_arm":
            return 0.0
        return interp_knots(t, ((0.,1.),(.10,.82),(.22,.28),(.34,0.),(1.,0.)))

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
        shape = math.sin(math.pi*t)**2 * (1.35-t if upper else 1.65-1.35*t)
        amplitude = (.19 if upper else .28)*max(self.r0,self.r1)*self.strength
        r = lerp(self.r0,self.r1,t) + amplitude*shape
        # The deltoid and forearm are not circular in cross section.
        ratio = 1.0 + self.strength*((-.13*(1-t)**2 + .09*shape) if upper else -.12*shape)
        return r+ease, r*ratio+ease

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
        return view.project((x,y,z))

    def projected_radius(self, view: View, t: float) -> float:
        """Support of the section ellipse normal to the projected bone."""
        lateral,depth=self.frame
        A,B = view.project(self.a),view.project(self.b)
        dx,dy=B[0]-A[0],B[1]-A[1]
        length=math.hypot(dx,dy)
        if length < 1e-8:
            return max(self.radii(t))
        n=(-dy/length,dx/length)
        r,d=self.radii(t)
        return math.hypot(r*_dot(n,view.project(lateral)),d*_dot(n,view.project(depth)))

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
            root = self._upper_arm_root(t)
            radius = self.projected_radius(view,t)
            # Bury the first section of the deltoid into the shoulder girdle,
            # rather than letting the arm begin as a free-standing cylinder.
            # The bone stays fixed; only the rendered root narrows and tucks
            # slightly down the arm before easing back to the normal shaft.
            if root > 0.0:
                radius *= 1.0 - (.10 + .07*self.strength) * root
            return (*self.center(view,t),radius,root)

        def point(sec, side, axial=0.):
            x,y,r,root=sec
            if root > 0.0:
                axial += (.16 + .06*self.strength) * min(self.r0, self.r1) * root
            return (x+side*r*n[0]+axial*u[0],y+side*r*n[1]+axial*u[1])
        ts=[lerp(t0,t1,i/16) for i in range(17)]
        sections=[section(t) for t in ts]
        negative=[point(sec,-1.) for sec in sections]
        positive=[point(sec,1.) for sec in sections]
        def cap(t, proximal, rounded):
            start=1. if proximal else -1.
            sec=sections[0] if proximal else sections[-1]
            if not rounded:
                return [point(sec,start),point(sec,-start)]
            r,d=self.radii(t)
            root = self._upper_arm_root(t) if proximal else 0.0
            scale=(.88-.24*self.strength if self.kind == "upper_arm" and proximal and t==0. else .88)
            scale *= 1.0 - .10 * root
            extent=(r+d)*.5*scale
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
                pts.append(point(sec,side,axial))
            return pts
        return LimbOutline(negative,positive,cap(t0,True,round_a),cap(t1,False,round_b))


@dataclass(frozen=True)
class LimbOutline:
    negative: list[Point]
    positive: list[Point]
    start_cap: list[Point]
    end_cap: list[Point]

    @property
    def polygon(self) -> list[Point]:
        return self.negative + self.end_cap[1:-1] + self.positive[::-1] + self.start_cap[1:-1]

    def band(self, frac: float, *, right: bool = False) -> list[Point]:
        """Shade inside the actual silhouette, not a second linear tube."""
        a,b=self.negative,self.positive
        if (a[0][0]>b[0][0]) != right:
            a,b=b,a
        f=max(0.,min(.45,frac))
        interior=[(lerp(x,X,f),lerp(y,Y,f)) for (x,y),(X,Y) in zip(a,b)]
        return a+interior[::-1]


def arm_profile(fig: Figure, side: str, upper: bool) -> LimbProfile | None:
    """Use human anatomy for human rigs. Keep other species' authored limbs."""
    if fig.species != 'human':
        return None
    j=fig.joints
    rs,re,rw=fig.arm_r
    start,end=('shoulder','elbow') if upper else ('elbow','wrist')
    r0,r1=(rs*.86,re) if upper else (re*.97,rw)
    # The crew family deliberately uses stockier, less tapered limbs.
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    return LimbProfile(j[f'{side}_{start}'],j[f'{side}_{end}'],r0,r1,"upper_arm" if upper else "forearm",strength)


def calf_profile(fig: Figure, side: str) -> LimbProfile | None:
    """Keep the knee and ankle joint widths; put calf fullness below the knee."""
    if fig.species != "human":
        return None
    _,rk,rc,ra=fig.leg_r
    j=fig.joints
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    return LimbProfile(j[f"{side}_knee"],j[f"{side}_ankle"],rk*1.05,ra,"calf",strength,calf_radius=rc)
