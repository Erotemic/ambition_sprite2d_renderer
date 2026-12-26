"""Shared smooth-human nasal volume and nostril landmarks.

Coordinates are actual loft azimuth and fractional crown-to-chin height.
The root, dorsum, lobule, alae, columella and paired vestibules share one
continuous surface, with paired sculpted vestibules. Displacement is along
the anterior axis, not radially away from the skull. The recessed entrances
are shaded by the head renderer; they are not through-holes.
"""
from dataclasses import dataclass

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


#: The least roundness of a nose tip. At zero the bridge runs straight to a
#: point, and a point in profile reads as a spike at sprite size.
LEAST_ROUNDNESS = .5


def tip_roundness(face) -> float:
    """How round the tip of a smooth face's nose is drawn."""
    return max(LEAST_ROUNDNESS, face.nose_tip_roundness)


#: A cartoon nose, by kind: how far the bridge stands out and the ball of the
#: tip beyond it (parts of the projection), the ball's half height (parts of
#: the head) and half width (degrees), its rise, and a hump in the bridge.
_CARTOON = {
    'straight': (.44, .52, .074, 7.4, .022, .00),
    'button': (.18, .70, .076, 8.2, .030, .00),
    'long': (.54, .44, .072, 6.8, .008, .00),
    'hooked': (.56, .38, .070, 6.8, .004, .20),
    'broad': (.36, .56, .078, 9.6, .022, .00),
    'upturned': (.24, .62, .070, 7.4, .040, .00),
}


@dataclass(frozen=True)
class CartoonNose:
    """The nose of a caricature family: a bridge that dips between the eyes
    and swells into a round ball with a wing on each side."""

    kind: str
    brow: float
    tip: float
    width: float
    projection: float

    @property
    def ball(self):
        """The ball of the tip: its height on the head, its half height and half width."""
        _, _, r, half, rise, _ = _CARTOON[self.kind]
        return self.tip-rise, r, half*self.width

    def relief(self, alpha, f):
        """Anterior displacement in head-height units."""
        a = abs(wrap180(alpha))
        bridge, out, _, _, _, hump = _CARTOON[self.kind]
        middle, r, half = self.ball
        root = self.brow+.02
        if a > 42. or not root < f < middle+r:
            return 0.
        t = min(1., (f-root)/(middle-root))
        ridge = bridge*t**1.5 + hump*max(0., 1.-((t-.55)/.38)**2)
        # The bridge ends inside the ball, so the underside is only the ball's.
        ridge *= 1.-smoothstep(middle, middle+.7*r, f)
        v = (f-middle)/r
        dome = max(0., 1.-v*v)**.5
        # An ellipse round the head too: a ball, not a ridge with a round end.
        across = max(0., 1.-(a/(half*1.9))**2)**.5
        w = (f-middle-.25*r)/(.62*r)
        wing = .24*max(0., 1.-w*w)**.5*gauss(a, half*1.25, half*.5)
        return self.projection*(ridge*gauss(a, 0., 5.5+.30*half*t)+out*dome*across+wing)
