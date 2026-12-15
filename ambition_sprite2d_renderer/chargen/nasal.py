"""Shared smooth-human nasal volume and nostril landmarks.

Coordinates are actual loft azimuth and fractional crown-to-chin height.
The root, dorsum, lobule, alae, columella and paired vestibules share one
continuous surface, with paired sculpted vestibules. Displacement is along
the anterior axis, not radially away from the skull. The recessed entrances
are shaded by the head renderer; they are not through-holes.
"""
from dataclasses import dataclass
import math

from .geometry import gauss, lerp, monotone_segment, smoothstep, wrap180


# Dorsum profile (relative to maximum projection), root/bridge/tip widths,
# alar fullness, nostril height/width and height below the tip. A long nose
# differs from a hooked nose in profile as well as its vertical landmark.
_PROFILES = {
    'straight': ((0., .08, .30, .62, .92, 1.), (9., 5.6, 9.3), 1., .010, 3.4, .034),
    'button': ((0., .035, .12, .36, .83, 1.), (10., 6.7, 10.6), 1.12, .012, 3.6, .027),
    'long': ((0., .09, .32, .65, .94, 1.), (9., 5.1, 8.7), .88, .009, 3.1, .038),
    'hooked': ((0., .17, .55, .91, 1.04, .98), (9.4, 5.7, 8.6), .92, .008, 3.2, .038),
    'broad': ((0., .07, .27, .58, .90, 1.), (11., 7.5, 10.4), 1.22, .011, 3.8, .033),
    'upturned': ((0., .04, .16, .42, .86, 1.), (10., 6., 9.6), 1.04, .014, 3.5, .021),
}


@dataclass(frozen=True)
class NasalForm:
    kind: str
    brow: float
    tip: float
    width: float
    projection: float
    roundness: float = 0.0

    @property
    def root(self):
        return self.brow - .062

    @property
    def base(self):
        return self.tip + {'upturned': .061, 'button': .069}.get(self.kind, .082)

    @property
    def opening(self):
        """One nostril's centre (unsigned azimuth, height), and half axes."""
        _, _, _, h, w, offset = _PROFILES[self.kind]
        return (6.5*self.width, self.tip+offset+.003, w*.83*self.width, h*1.46)

    def aperture_distance(self, alpha, f, sign):
        """Asymmetric teardrop-like entrance; lateral end is higher.

        A common coordinate field drives the vestibule and the painted
        rim. Keep the medial and lateral ends distinct rather than drawing
        a pair of screen-space dots.
        """
        a0, f0, rx, ry = self.opening
        u = (sign*wrap180(alpha)-a0)/rx
        v = (f-f0 + .007*u)/ry
        # More rounded medially, more tapered toward the alar attachment.
        return u*u + (v/(1.-.18*max(-1., min(1., u))))**2

    def _dorsum(self, f):
        values, _, _, _, _, _ = _PROFILES[self.kind]
        # Explicit flat tangents where the root enters the glabella and
        # the base joins the upper lip. Keep the tip/underside transition
        # differentiable, including the hooked profile's earlier peak.
        h = self.tip-self.root
        xs = (self.root, self.root+.20*h, self.root+.43*h,
              self.root+.66*h, self.root+.87*h, self.tip,
              self.tip+.026, self.tip+.052, self.base)
        tail = {'upturned': (.47,.035), 'button': (.59,.12),
                'hooked': (.76,.29)}.get(self.kind, (.67,.22))
        rounded= self.roundness
        if rounded:
            values=tuple(lerp(v, target, rounded) for v,target in zip(values,(0.,.065,.26,.66,.97,1.)))
            tail=(lerp(tail[0],.90,rounded),lerp(tail[1],.40,rounded))
        ys = (*values, *tail, 0.)
        for i, (a,b) in enumerate(zip(xs,xs[1:])):
            if f <= b:
                x0,y0 = (xs[i-1],ys[i-1]) if i else (a-.03,0.)
                x3,y3 = (xs[i+2],ys[i+2]) if i+2<len(xs) else (b+.03,0.)
                return monotone_segment(x0,a,b,x3,y0,ys[i],ys[i+1],y3,(f-a)/(b-a))
        return 0.

    def relief(self, alpha, f):
        """Anterior displacement in head-height units.

        The lobule, alae and columella are separately shaped, blended into
        the dorsum; the two vestibules are subtracted from the lower lobes.
        A narrow bridge does not turn into a wide radial shelf at the tip.
        Keep the coordinate field shared with the vector detail painter.
        """
        a = wrap180(alpha)
        if not self.root < f < self.base or abs(a)>=38.:
            return 0.
        _, (root, bridge, tip), fullness, _, _, _ = _PROFILES[self.kind]
        w = self.width
        t = (f-self.root)/(self.tip-self.root)
        q = self.roundness
        # The bridge tapers into the central lobule rather than supplying
        # all of the projection all the way down to the nasal floor.
        sig = lerp(root*.72,bridge*.76*w,smoothstep(0.,.45,t))
        sig = lerp(sig,tip*.45*w,smoothstep(.6,1.,t))
        dorsum = (.50-.14*q)*self._dorsum(f)*gauss(a,0.,sig)
        dorsum *= 1.-smoothstep(self.tip+.006,self.tip+.061,f)
        # Rounded cartilage at the tip, with a fast but smooth turn under.
        tf = self.tip-.010*q
        v = (f-tf)/(.055-.006*q if f<tf else .032+.016*q)
        bulb = (.50+.23*q)*gauss(a,0.,tip*(.44+.20*q)*w)*gauss(v*abs(v)**(.30*q),0.,1.)
        a0,f0,rx,ry = self.opening
        # Separate, rounded wings around the nostrils. Their outside edges
        # blend into the face, and their centres sit lower than the tip.
        wing_a = a0+1.65*w
        wing_f = f0-.012
        wings = (.32+.035*q)*fullness*gauss(f,wing_f,.029+.003*q)*(
            gauss(a,wing_a,4.1*w)+gauss(a,-wing_a,4.1*w))
        column = .22*gauss(a,0.,2.6*w)*gauss(f,f0+.010,.029)
        # Two concave bowls with soft rims, separated by the columella.
        # Their depth is relative to the actual projection, not a fixed
        # nearly-flat indentation. A slight falloff surrounds each entrance.
        pit = 0.
        for sign in (-1.,1.):
            d = self.aperture_distance(a,f,sign)
            pit += .25*max(0.,1.-d/1.44)**2
        # Gently pinch the outer alar attachment; do not carve the cheek.
        groove = .025*gauss(f,f0,.027)*(gauss(a,wing_a+4.1*w,1.45*w)+gauss(a,-wing_a-4.1*w,1.45*w))
        gate = smoothstep(self.root,self.root+.045,f)*(1.-smoothstep(self.base-.020,self.base,f))
        return self.projection*gate*(dorsum+bulb+wings+column-pit-groove)*(1.-smoothstep(28.,38.,abs(a)))


    def ink_contour(self, near_sign=-1., level=.22):
        """Open U-shaped contour of the actual anterior relief field.

        Trace the outermost crossing of a relative projection threshold
        along rays from the lobule. Include the nearer bridge, alar base
        and part of the opposite wing; leave the nasal root open.
        """
        result = []
        cf = self.tip-.018
        for i in range(73):
            theta = math.radians(lerp(-150.,106.,i/72.))
            da = -near_sign*math.sin(theta)*max(24.,24.*self.width)
            df = math.cos(theta)*.23
            def value(t):
                return self.relief(t*da,cf+t*df)-level*self.projection
            outer = 1.
            inner = None
            for j in range(1,33):
                t = 1.-j/32.
                if value(t)>=0.:
                    inner=t
                    break
                outer=t
            if inner is None:
                continue
            for _ in range(12):
                t=(inner+outer)*.5
                if value(t)>=0.: inner=t
                else: outer=t
            t=(inner+outer)*.5
            result.append((t*da,cf+t*df))
        return result
