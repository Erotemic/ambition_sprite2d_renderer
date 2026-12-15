"""Opt-in authored expression geometry, with a common material-coordinate loft.

Upper head anchors are invariant. A weighted hinge rotates the lower jaw;
localized malar displacement is zero at the eyes, nose and rear skull.
The same deformation is used by mouth landmarks and the head silhouette.
No runtime mesh, new bone, or extra animation channel is needed.
"""
from __future__ import annotations
import math
from bisect import bisect_right
from .geometry import Loft, gauss, smoothstep, wrap180


def laugh_weight(face,e):
    """Open smile, separate from a clench or rounded speech vowel."""
    return (face.laugh_roundness*smoothstep(.55,.95,e.smile)
            *smoothstep(.45,.85,e.open)*smoothstep(.35,.85,e.dental_gap)
            *(1.-smoothstep(.15,.55,e.round)))


def deformation_key(fig,e,lateral=1.):
    s=fig.spec.face
    # A clenched smile exposes teeth without opening the mandible very far.
    clenched=smoothstep(.45,.9,e.teeth)*smoothstep(.4,.9,e.smile)*(1.-e.dental_gap)
    jaw=s.jaw_acting*e.open*(1.-.80*clenched)*(1.+.40*laugh_weight(s,e))
    cheek=s.cheek_deformation*max(0.,e.cheek_raise-.13)
    # Discrete authored surface states are reused across speech slots;
    # lip geometry remains continuous and uses exactly the selected surface.
    return (round(jaw*8)/8, round(cheek*4)/4,
            round(2*lateral*e.grin_width_skew)/2 if cheek>=1/6 else 0.)


class JawSurface(Loft):
    """A deformed loft evaluated at the source material coordinates.

    Rings need not remain horizontal after rotation. All ring points and
    individual projected landmarks use the same deformation. ``section``
    and transverse-angle conversion deliberately describe the rest chart.
    """
    def __init__(self,fig,key,mouth_edges=None):
        self.source=fig.head
        self.jaw,self.cheek,self.skew=key
        self.crown,self.hh=fig.crown,fig.hh
        self.mouth_f=fig.face['mouth_f'];self.eye_f=fig.face['eye_f']
        self.pivot_y=fig.fy(self.mouth_f-.18)
        self.pivot_z=fig.skull.point(106.,self.pivot_y)[2]
        self.theta=math.radians(10.0*self.jaw)
        self.mouth_depth=fig.spec.face.mouth_depth
        self.mouth_edges=None
        if mouth_edges and self.mouth_depth:
            up,lo=mouth_edges
            self.mouth_edges=tuple((fig.skull.point(a,(y+z)*.5)[0],y,z)
                                   for (a,y),(_,z) in zip(up,lo))
            self.mouth_x=tuple(r[0] for r in self.mouth_edges)
        self.cs,self.sn=math.cos(self.theta),math.sin(self.theta)
        self.keys=self.source.keys;self.bumps=self.source.bumps
        self.forward_bumps=self.source.forward_bumps;self.shape_preserving=self.source.shape_preserving
        self._rings={}

    def __getattr__(self,name):
        return getattr(self.source,name)

    def section(self,y): return self.source.section(y)
    def alpha_for_x(self,x,y):
        if hasattr(self.source,'alpha_for_x'):
            return self.source.alpha_for_x(x,y)
        ring=self.source.section(y)
        u=max(-1.,min(1.,(x-ring.cl)/max(1e-6,ring.rx)))
        return math.degrees(math.asin(math.copysign(abs(u)**(ring.sq/2),u)))

    def oral_recess(self,x,y,a):
        """Depth inside the lips, zero at either seam and either corner."""
        if not self.mouth_edges or abs(a)>70 or not self.mouth_x[0]<x<self.mouth_x[-1]:
            return 0.
        i=max(0,min(len(self.mouth_edges)-2,bisect_right(self.mouth_x,x)-1))
        l,r=self.mouth_edges[i:i+2]
        t=(x-l[0])/max(1e-8,r[0]-l[0]);top=l[1]+t*(r[1]-l[1]);bottom=l[2]+t*(r[2]-l[2])
        if bottom-top<1e-6 or not top<y<bottom:return 0.
        v=(y-top)/(bottom-top)
        u=abs(x)/max(1e-8,abs(self.mouth_x[0] if x<0 else self.mouth_x[-1]))
        return (.15*self.hh*self.mouth_depth*smoothstep(.012,.082,(bottom-top)/self.hh)
                *math.sin(math.pi*v)**1.05*(1.-smoothstep(.60,1.,u)))

    def deform(self,a,p,*,recess=True,hinge_y=None):
        x,y,z=p;f=(y-self.crown)/self.hh;a=wrap180(a)
        # Jaw rotation is blended across the mouth and into the lower cheek;
        # the nasal region, ears and posterior cranium do not move.
        if recess:
            z-=self.oral_recess(x,y,a)
        if self.mouth_edges and abs(a)<85.:
            # The buccinator retracts the commissure toward the cheek as
            # the jaw opens. This is a sagittal soft-tissue change, not
            # an increase in the frontal width of the mouth. Both the
            # lip rim and its dental reference arc share this field.
            corner=self.mouth_edges[0 if x<0. else -1]
            u=abs(x)/max(1e-6,abs(corner[0]))
            pull=(gauss(u,.91,.29)*gauss((y-corner[1])/self.hh,0.,.092)
                  *smoothstep(.15,.42,u)*(1.-smoothstep(65.,85.,abs(a))))
            z-=self.hh*.095*self.mouth_depth*pull*smoothstep(.06,.48,self.cheek)
        hinge_f=f if hinge_y is None else (hinge_y-self.crown)/self.hh
        w=smoothstep(self.mouth_f-.028,self.mouth_f+.125,hinge_f)
        w*=1.-smoothstep(55.,145.,abs(a))*(1.-smoothstep(.90,1.,f))
        dy,dz=y-self.pivot_y,z-self.pivot_z
        y+=w*((self.cs-1)*dy+self.sn*dz)
        z+=w*((self.cs-1)*dz-self.sn*dy)
        # Move cheek soft tissue, not the lateral skull. Keep the eye
        # aperture, bridge, and hairline unaffected by the local field.
        malar=gauss(abs(a),42.,18.)*gauss(f,self.eye_f+.13,.062)
        malar*=smoothstep(self.eye_f+.045,self.eye_f+.095,f)*(1.-smoothstep(72.,95.,abs(a)))
        malar*=smoothstep(15.,25.,abs(a))
        local=self.cheek*malar*(1.+.26*self.skew*(1. if a>0 else -1.))
        y-=self.hh*.022*local
        z+=self.hh*.052*local
        return (x,y,z)

    def point(self,a,y,out=0.): return self.deform(a,self.source.point(a,y,out))
    def dental_point(self,a,y,out=0.,hinge_y=None):
        """Unrecessed reference arc: dental geometry is not skin paint."""
        if hinge_y is None:
            return self.deform(a,self.source.point(a,y,out),recess=False)
        # Extrude from the gum arc, rather than resampling the curved skin
        # at the tip of the tooth. Both endpoints share its local hinge.
        x,_,z=self.source.point(a,hinge_y,out)
        return self.deform(a,(x,y,z),recess=False,hinge_y=hinge_y)
    def ring(self,y,n=72):
        key=(y,n)
        if key not in self._rings:
            self._rings[key]=[(a,self.deform(a,p)) for a,p in self.source.ring(y,n)]
        return self._rings[key]
