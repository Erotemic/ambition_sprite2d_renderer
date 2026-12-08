"""Shared adult human limb profiles and their projected outlines.

The joint centers and lengths stay in Figure. A profile defines the cross
section along a bone. Garments add ease to the same profile, and cut it at
an authored fraction of the bone. This keeps the shape at a garment hem
independent of sleeve length.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from functools import cached_property
from typing import TYPE_CHECKING

from ..core.curves import bezier
from .family import family_of
from .geometry import Loft, Point, Vec3, View, cross3, lerp, norm3, ring_runs, smoothstep, sub3

if TYPE_CHECKING:
    from .body import Figure


def _dot(a, b):
    return sum(x*y for x,y in zip(a,b))


@dataclass
class GirdleGuide:
    """Projected upper-torso edge shared by skin and all sleeve cuts."""

    surface: Loft
    _edges: dict[tuple[View, float, bool], list[Point]] = field(default_factory=dict, init=False, repr=False)

    def edge(self, view: View, shoulder_y: float, right: bool) -> list[Point]:
        key = (view, shoulder_y, right)
        if key not in self._edges:
            edge = []
            for i in range(33):
                y = lerp(self.surface.top, shoulder_y, i/32.)
                run = ring_runs(view, self.surface, y)[0]
                edge.append(run.right if right else run.left)
            self._edges[key] = edge
        return self._edges[key]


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
    thigh_depth: float = 0.0
    #: Additional fullness in the thigh or shin of a loose trouser leg.
    trouser_fullness: float = 0.0
    #: A gathered trouser hem reaches its narrow allowance before the ankle.
    gather_at: float = 0.0
    axilla_end: float = .38
    #: Construction of a garment on this profile (empty for bare skin).
    cloth: str = ""
    girdle: GirdleGuide | None = field(default=None, compare=False, repr=False)

    def shell(self, start: float, end: float) -> LimbProfile:
        """Add cloth ease in cm, without moving the bone."""
        return replace(self, ease0=self.ease0+start, ease1=self.ease1+end)

    def _calf_bump(self, t: float) -> float:
        # A rounded calf belly instead of a kink at the maximum width.
        # The two smooth segments share a horizontal tangent at the peak.
        return (smoothstep(0.,.30,t) if t <= .30 else
                1.-smoothstep(.30,1.,t)) * self.strength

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
        return self.r0 * (.18 + .035*self.strength) * (1.-smoothstep(0.,1.,f))

    def radii(self, t: float) -> tuple[float, float]:
        """Lateral and sagittal half-widths at a bone fraction."""
        t = max(0., min(1., t))
        ease = lerp(self.ease0,self.ease1,t)
        if self.gather_at:
            ease = lerp(self.ease0,self.ease1,smoothstep(max(0.,self.gather_at-.32),self.gather_at,t))
        if self.kind == "calf":
            bump = self._calf_bump(t)
            taper = lerp(t, smoothstep(0.,1.,t), .60)
            base = lerp(self.r0,self.r1,taper)
            peak_base = lerp(self.r0,self.r1,lerp(.30,smoothstep(0.,1.,.30),.60))
            r = base + max(0.,self.calf_radius-peak_base)*bump
            bare_r = r
            if self.cloth == "trousers":
                # Fabric hangs more nearly straight below the knee and
                # does not grip the calf like a second skin.
                r = lerp(r, base, .36)
            fullness = math.sin(math.pi*t)**2
            if self.gather_at:
                fullness *= 1.-smoothstep(self.gather_at-.18,self.gather_at,t)
            extra = self.trouser_fullness*fullness
            d = r*(1.+.10*bump)
            if self.cloth:
                # The cloth can bridge the calf, but must not expose the
                # skin. Preserve the common cross-section center.
                r = max(r,bare_r-ease*.65)
                d = max(d,bare_r*(1.+.10*bump)-ease*.65)
            return r+ease+extra, d+ease+extra
        if self.kind == "thigh":
            # A full proximal quadriceps, tapering smoothly into the knee.
            shape = math.sin(math.pi*t)**2 * (1.3-t)
            taper = lerp(t,smoothstep(0.,1.,t),.72)
            # Woven cloth smooths the underlying thigh's local bulge.
            base_r, base_d = lerp(self.r0,self.r1,taper), lerp(self.thigh_depth,self.r1,taper)
            bulge_r = .20*self.r0*self.strength*shape
            bulge_d = .14*self.r0*self.strength*shape
            form = .56 if self.cloth else 1.
            r = base_r + bulge_r*form
            d = base_d + bulge_d*form
            extra = self.trouser_fullness*math.sin(math.pi*t)**2
            if self.cloth:
                r = max(r,base_r+bulge_r-ease*.65)
                d = max(d,base_d+bulge_d-ease*.65)
            return r+ease+extra,d+ease+extra
        upper = self.kind == "upper_arm"
        # Broad proximal muscle, then a smooth taper toward the joint.
        # Endpoints remain compatible with the existing elbow and wrist.
        shape = (math.sin(math.pi*t)**2 * (1.35-t) if upper else
                 6.2*t*(1-t)**3)
        amplitude = (.19 if upper else .28)*max(self.r0,self.r1)*self.strength
        r = lerp(self.r0,self.r1,t) + amplitude*shape
        # The deltoid and forearm are not circular in cross section.
        ratio = 1.0 + self.strength*((-.035*(1-t)**2 + .055*shape) if upper else -.12*shape)
        # Woven and knitted cloth hangs off the deltoid and relaxes over
        # the biceps rather than following every muscular contour. The
        # extra ease is zero at both hinges, so adjoining pieces still fit.
        fullness = {"jersey": .06, "woven": .17, "knit": .22,
                    "tailored": .09, "canvas": .10, "draped": .25}.get(self.cloth, 0.)
        drape = fullness * max(0., ease) * math.sin(math.pi*t)**2
        return r+self.medial_web(t)+ease+drape, r*ratio+ease+drape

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
            x,y,z = (x+shift*lateral[0], y+shift*lateral[1], z+shift*lateral[2])
        return view.project((x,y,z))

    def projected_radius(self, view: View, t: float) -> float:
        """Support of the section ellipse normal to the projected bone."""
        if ((self.kind in ("upper_arm", "thigh") and t == 1.) or
                (self.kind in ("forearm", "calf") and t == 0.)):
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
        if self.kind in ("upper_arm", "thigh"):
            support = lerp(support, r, smoothstep(.85,1.,t))
        elif self.kind in ("forearm", "calf"):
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

        def point(sec, side, axial=0.):
            x,y,r=sec
            return (x+side*r*n[0]+axial*u[0],y+side*r*n[1]+axial*u[1])
        ts=[lerp(t0,t1,i/16) for i in range(17)]
        if self.kind == "upper_arm" and t0 < self.axilla_end < t1:
            # The boundary between backed silhouette and exposed ink must
            # be exactly the same point on both rails, including short sleeves.
            ts=sorted(set(ts+[self.axilla_end]))
        sections=[section(t) for t in ts]
        negative=[point(sec,-1.) for sec in sections]
        positive=[point(sec,1.) for sec in sections]
        def cap(t, proximal, rounded):
            start=1. if proximal else -1.
            sec=sections[0] if proximal else sections[-1]
            if not rounded:
                return [point(sec,start),point(sec,-start)]
            r,d=self.radii(t)
            scale=(1.02 if self.kind == "upper_arm" and proximal and t==0. else .88)
            # Medial overlap is lateral reach, not extra height above the
            # shoulder. Do not let the new web inflate the cap axially.
            extent=(r-self.medial_web(t)+d)*.5*scale
            if proximal and self.kind == "upper_arm" and t == 0.:
                # The sleeve crown needs room around the deltoid, not a
                # second inflated shoulder ball. Keep the anatomical cap
                # height and spend most added ease across the shoulder.
                extra = max(0., self.ease0)*scale
                retain = {"jersey": .15, "woven": .18, "knit": .20,
                          "tailored": .24, "canvas": .22, "draped": .20}.get(self.cloth,.15)
                extent -= (1.-retain)*extra
            # Both parts at the elbow use the same circular hinge in the
            # projected plane. A rotating half-ellipse leaves a step (and
            # can uncover a wedge) when the two axes diverge.
            if ((self.kind in ("upper_arm", "thigh") and not proximal and t == 1.)
                    or (self.kind in ("forearm", "calf") and proximal and t == 0.)):
                extent = sec[2]
            if self.girdle is not None and proximal and t == 0.:
                shaped = self._girdle_cap(view, sec, u, n, start, extent)
                if shaped is not None:
                    return shaped
            pts=[]
            for i in range(13):
                theta = math.pi*i/12
                side = start*math.cos(theta)
                axial = (-1. if proximal else 1.)*extent*math.sin(theta)
                pts.append(point(sec,side,axial))
            return pts
        return LimbOutline(negative,positive,cap(t0,True,round_a),cap(t1,False,round_b),ts)


    def _girdle_cap(self, view: View, sec, u: Point, n: Point,
                    start: float, extent: float) -> list[Point] | None:
        """Connect the proximal arm to the projected clavicle tangentially.

        The arc is still owned by the upper arm. The reference point is
        sampled from the same torso loft, rather than a second shoulder
        joint or a fixed patch drawn over the articulated part.
        """
        lateral, _ = self.frame
        outward = math.copysign(1., self.a[0]*lateral[0])
        projected = outward*_dot(n,view.project(lateral))
        # The anatomical lateral direction is edge-on in side views.
        if abs(projected) < .32:
            return None
        sign = math.copysign(1.,projected)
        cx, cy, radius = sec
        dx,dy = sign*n[0],sign*n[1]
        # Determine the cap shape on bare anatomy. Cloth expands the same
        # normalized contour instead of choosing a new join and uncovering
        # a wedge of the skin below it.
        bare = replace(self, ease0=0., ease1=0., cloth="")
        skin_radius = bare.projected_radius(view,0.)
        r,d = bare.radii(0.)
        skin_extent = (r-bare.medial_web(0.)+d)*.51

        def local(q):
            p = (q[0]-cx,q[1]-cy)
            return (_dot(p,(dx,dy))/skin_radius, _dot(p,u)/skin_extent)

        edge = [local(q) for q in self.girdle.edge(view,self.a[1],dx>0.)]

        # Choose an intersection on the upper shoulder, not on the collar
        # or the very narrow outer edge. Prefer a tangent close to the
        # slope of the remaining shoulder roll.
        candidates = []
        for i in range(2,len(edge)-2):
            x,y = edge[i]
            if not (-.83 <= x <= .50 and -1.8 <= y <= -.48):
                continue
            X,Y = edge[i+2][0]-edge[i-2][0],edge[i+2][1]-edge[i-2][1]
            if X <= .03 or Y <= 0.:
                continue
            slope = Y/X
            chord = -y/(1.-x)
            score = abs(slope-chord)+.5*abs(x+.30)
            candidates.append((score,x,y,slope))
        if not candidates:
            return None
        _,x,y,slope = min(candidates)
        # A tiny inset keeps the buried start of the seam inside the torso.
        # Its outgoing tangent follows the girdle instead of turning sharply
        # at a cap/torso intersection.
        p = (x,y+.018)
        slope = min(2.2,slope)
        reach = min(.28*(1.-x),-.27*y/max(slope,.1))
        # The lateral cap ends in the direction of the first arm rail.
        # At the medial edge the return arc is deliberately under the trunk.
        back = min(.065, reach*.35)
        medial = ((-1.,0.),(-1.,-.48), (x-back,p[1]-back*slope),p)
        outer = (p,(x+reach,p[1]+reach*slope),(1.,-.48*abs(y)),(1.,0.))

        samples = bezier(*medial,n=12)[:-1] + bezier(*outer,n=12)
        if sign*start > 0.:
            samples.reverse()
        blend = smoothstep(.32,.68,abs(projected))
        pts = []
        for i,(x,y) in enumerate(samples):
            theta = math.pi*i/(len(samples)-1)
            side = lerp(start*math.cos(theta),sign*x,blend)
            axial = extent*lerp(-math.sin(theta),y,blend)
            pts.append((cx+side*radius*n[0]+axial*u[0],
                        cy+side*radius*n[1]+axial*u[1]))
        return pts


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

    def band(self, frac: float, *, right: bool = False, root_fade: float = 0., tip_fade: float = 0.) -> list[Point]:
        """Shade inside the actual silhouette, not a second linear tube."""
        a,b=self.negative,self.positive
        if (a[0][0]>b[0][0]) != right:
            a,b=b,a
        f=max(0.,min(.45,frac))
        def weight(t):
            root = smoothstep(0.,root_fade,t) if root_fade else 1.
            tip = 1.-smoothstep(1.-tip_fade,1.,t) if tip_fade else 1.
            return root*tip
        interior=[(lerp(x,X,f*weight(t)),lerp(y,Y,f*weight(t)))
                  for (x,y),(X,Y),t in zip(a,b,self.fractions)]
        return a+interior[::-1]


def has_modeled_arms(fig: Figure) -> bool:
    """Humanoid arms that can share the articulated hand's wrist section.

    Finches, elephants, cephalopods and tortoises have human-like tool-using arms, not wings or paws. Other
    species retain their existing authored limb profiles until reviewed.
    """
    return fig.species in ("human", "finch", "elephant", "cephalopod", "tortoise")


def arm_profile(fig: Figure, side: str, upper: bool) -> LimbProfile | None:
    """Build the common humanoid arm where the species supports it."""
    if not has_modeled_arms(fig):
        return None
    j=fig.joints
    rs,re,rw=fig.arm_r
    start,end=('shoulder','elbow') if upper else ('elbow','wrist')
    r0,r1=(rs*1.04,re) if upper else (re,rw)
    # The crew family deliberately uses stockier, less tapered limbs.
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    a,b = j[f'{side}_{start}'],j[f'{side}_{end}']
    # The axilla is related to the height of the ribcage rather than a
    # screen-space guess or a constant distance down the sleeve.
    axilla = max(.25,min(.43,(fig.y_chest+.045*fig.T-a[1])/max(b[1]-a[1],1e-6))) if upper else .38
    return LimbProfile(a,b,r0,r1,"upper_arm" if upper else "forearm",strength,axilla_end=axilla,
                       girdle=GirdleGuide(fig.torso) if upper and fig.anatomical_neck else None)


def calf_profile(fig: Figure, side: str) -> LimbProfile | None:
    """Keep the knee and ankle joint widths; put calf fullness below the knee."""
    if fig.species != "human":
        return None
    _,rk,rc,ra=fig.leg_r
    j=fig.joints
    strength=family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    return LimbProfile(j[f"{side}_knee"],j[f"{side}_ankle"],rk*1.05,ra,"calf",strength,calf_radius=rc)


def thigh_profile(fig: Figure, side: str) -> LimbProfile | None:
    """The same thigh surface for bare legs, shorts and trousers."""
    if fig.species != "human":
        return None
    rt,rk,_,_ = fig.leg_r
    j = fig.joints
    strength = family_of(fig.spec).body.limb_form*fig.spec.body.limb_definition
    return LimbProfile(j[f"{side}_hip"],j[f"{side}_knee"],rt,rk*1.05,
                       "thigh",strength,thigh_depth=fig.thigh_depth)
