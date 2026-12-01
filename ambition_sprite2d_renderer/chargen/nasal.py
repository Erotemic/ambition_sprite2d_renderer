"""Shared smooth-human nasal relief and nostril landmarks.

Coordinates are actual loft azimuth and fractional crown-to-chin height.
The root, dorsum, lobule, alae, columella and paired vestibules share one
continuous surface. The shallow vestibules are relief, not through-holes
in a mesh; their visible entrances are painted by the head renderer.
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
        return (9.4*self.width, self.tip+offset, w*self.width, h)

    def aperture_distance(self, alpha, f, sign):
        """Asymmetric teardrop-like entrance; lateral end is higher.

        A common coordinate field drives the vestibule and the painted
        rim. Keep the medial and lateral ends distinct rather than drawing
        a pair of screen-space dots.
        """
        a0, f0, rx, ry = self.opening
        u = (sign*wrap180(alpha)-a0)/rx
        v = (f-f0 + .008*u)/ry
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
              self.tip+.024, self.tip+.050, self.base)
        tail = {'upturned': (.47,.035), 'button': (.59,.12),
                'hooked': (.76,.29)}.get(self.kind, (.67,.22))
        ys = (*values, *tail, 0.)
        for i, (a,b) in enumerate(zip(xs,xs[1:])):
            if f <= b:
                x0,y0 = (xs[i-1],ys[i-1]) if i else (a-.03,0.)
                x3,y3 = (xs[i+2],ys[i+2]) if i+2<len(xs) else (b+.03,0.)
                return monotone_segment(x0,a,b,x3,y0,ys[i],ys[i+1],y3,(f-a)/(b-a))
        return 0.

    def relief(self, alpha, f):
        """Radial displacement in head-height units (same as the skull loft)."""
        a = wrap180(alpha)
        if not self.root < f < self.base or abs(a)>=44.:
            return 0.
        _, (root, bridge, tip), fullness, _, _, _ = _PROFILES[self.kind]
        t = (f-self.root)/(self.tip-self.root)
        sig = lerp(root,bridge,smoothstep(0.,.43,t))
        sig = lerp(sig,tip*self.width,smoothstep(.47,1.,t))
        sig = lerp(sig,5.8*self.width,smoothstep(self.tip+.01,self.base,f))
        ridge = self.projection*self._dorsum(f)*gauss(a,0.,sig)
        a0,f0,_,_ = self.opening
        gate = smoothstep(self.root,self.tip-.07,f)*(1.-smoothstep(self.tip+.031,self.base,f))
        # The lateral alar lobules continue into the cheek; their groove
        # lies outside the nostril. The centre column continues below tip.
        wing = .036*fullness*self.width*gauss(f,f0-.015,.033) * (
            gauss(a, a0+.9*self.width,5.3*self.width)+gauss(a,-a0-.9*self.width,5.3*self.width))
        columella = .012*gauss(a,0.,3.7*self.width)*gauss(f,f0+.009,.022)
        pit = sum(max(0.,1.-self.aperture_distance(a,f,s))**2 for s in (-1.,1.))
        recess = .010*pit
        return (ridge+gate*(wing+columella-recess))*(1.-smoothstep(30.,44.,abs(a)))
