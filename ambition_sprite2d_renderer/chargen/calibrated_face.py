"""Opt-in calibrated smooth-human face loft, fitted to CC0 reference data.

No imported mesh or network access. The generated surface uses the existing
CharGen loft interface, and existing eyes, lips, hair and expression channels.
The upper cranium and rounded lower jaw blend back to the shared human loft.
"""
from pathlib import Path
from collections import OrderedDict
import copy
import json
import math
import numpy as np
from .geometry import Loft, RingKey
from .face import expression_palette
from .calibrated_model import Face, feature_vector, NAMES, smooth

DATA = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'chargen' / 'fitted_face_v2.json').read_text())
# Limit retained immutable geometry to a few recipes in long-running authoring sessions.
_GRIDS = OrderedDict()

def mix(a,b,t):return a+(b-a)*t
class CalibratedLoft(Loft):
    """Transient sampled surface, resliced at constant physical height.
    Keep the old upper cranium where hair attaches; use the V2 model below.
    """
    def __init__(self,fig):
        from .headdraw import _eye_geometry
        self.fig=fig;self.old=fig.head;self.hh=fig.hh;self.ny=241;self.na=360;self.cache={}
        d=copy.deepcopy(DATA);self.d=d;self.ymin=d['jaw_cap']['y_min'];self.ymax=d['crown_cap']['y_max']
        eye=fig.face['eye_f'];tip=fig.face['nose_tip_f'];mouth=fig.face['mouth_f']
        self.fn=[0.,eye,tip,mouth,1.];self.yn=[self.ymax,7.28,6.93,6.686,self.ymin]
        self.sx=fig.skull.section(fig.fy(.35)).rx/.75;self.sz=.46*fig.hh;self.zoffset=-.018*fig.hh
        g=_eye_geometry(fig,1.,expression_palette(fig.spec.face.expression_profile)['neutral'])
        sh=d['shapes'];sh['eye_center_x']=fig.skull.point(fig.face['eye_alpha'],fig.fy(eye))[0]/self.sx
        sh['eye_halfwidth']=max(.08,(fig.skull.point(*g['outer'])[0]-fig.skull.point(*g['inner'])[0])/(2*self.sx))
        sh['eye_upper']=max(.035,float(self.source_y((g['top'][1]-fig.crown)/fig.hh))-7.28)
        sh['eye_lower']=max(.025,7.28-float(self.source_y((g['bottom'][1]-fig.crown)/fig.hh)))
        sh['mouth_halfwidth']=max(.18,fig.skull.point(fig.face['mouth_alpha'],fig.fy(mouth))[0]/self.sx)
        # Fixed neutral rims conflict with animated 2D eyelids and lips.
        # Preserve orbital and muzzle volume, attenuate the fixed seams.
        self.features={'eye_opening':.18,'upper_lid':.30,'lower_lid':.30,'eye_socket':.8,'upper_lip':.35,'lower_lip':.35,'mouth_seam':0.,'mouth_corners':.25,'mental_crease':.50,'brow_ridge':1.25,'nose_tip':1.30,'nasal_wings':1.12,'cheekbone':.76,'cheek_fullness':.60,'chin':.55}
        face = fig.spec.face
        self.opts={'jaw_width':.104+.70*(face.jaw_width-1.),
                   'nose_width':.13+.80*(face.nose_size-1.)+.72*(face.nose_width_scale-1.),
                   'cranial_width':face.head_width-1.}
        self.morph=.65
        self.face=Face(d);self.shapes=dict(sh);self.shapes['nose_width']*=1+self.opts['nose_width']
        key = json.dumps(fig.spec.to_dict(), sort_keys=True) if hasattr(fig.spec, 'to_dict') else repr(fig.spec)
        key = (key, fig.crown, fig.hh)
        if key in _GRIDS:
            self.grid = _GRIDS[key]
            _GRIDS.move_to_end(key)
            super().__init__([self._section(fig.fy(i/100)) for i in range(101)],shape_preserving=True)
            return
        sy=np.linspace(self.ymin,self.ymax,321);fs=np.linspace(0.,1.,self.ny);target=self.source_y(fs)
        grid=np.zeros((self.ny,self.na,2),dtype=float)
        if face.jaw_taper:
            side=np.array([self.face.point(math.pi/2,float(y),features=self.features,morph=self.morph,stylization=self.opts) for y in sy])
            ref_lateral=np.interp(target,side[:,1],side[:,0])*self.sx
            skull_widths=np.array([fig.skull.section(fig.fy(float(f))).rx for f in fs])
        for i in range(181):
            a=math.radians(i);p=np.array([self.face.point(a,float(y),features=self.features,morph=self.morph,stylization=self.opts) for y in sy]);
            if np.min(np.diff(p[:,1]))<-1e-6:raise ValueError('fold in height parameterization')
            x=np.interp(target,p[:,1],p[:,0])*self.sx;z=np.interp(target,p[:,1],p[:,2])*self.sz+self.zoffset
            for j,f in enumerate(fs):
                t=smooth((float(f)-.20)/.24);t*=1-(1-smooth((float(f)-.37)/.24))*smooth((i-45)/65)
                # Return gradually to the rounded shared jaw cap, rather than
                # retaining the calibrated jaw's pointed, projecting closure.
                t *= 1. - .92*smooth((float(f)-.76)/.22)
                # Keep the recipe-controlled occiput and its hair attachment.
                # The fitted reference is a facial fit, not a rear skull fit.
                t *= 1. - smooth((i-72)/80)
                ox,_,oz=self.old.point(i,fig.fy(float(f)))
                # Fit-specific geometry honors the shared shaping controls.
                mid=math.exp(-.5*((float(f)-(eye+.15))/.11)**2)
                jaw=math.exp(-.5*((float(f)-.84)/.10)**2)
                x_factor=1.+(face.midface_width-1.)*mid+.15*face.jaw_boxiness*jaw*(1.-face.jaw_taper)
                xx=x[j]*x_factor
                zz=z[j]
                # Preserve the reference relief, but share the jaw envelope
                # with the skull rather than introducing a second widening.
                if face.jaw_taper:
                    lateral=smooth((float(f)-eye)/.15)
                    shared_width=max(.001,skull_widths[j])
                    ref_width=max(.001,ref_lateral[j]*x_factor)
                    xx *= mix(1.,shared_width/ref_width,face.jaw_taper*lateral)
                    zz -= fig.hh*.030*face.jaw_taper*jaw*math.exp(-.5*(i/55.)**2)
                cheek=math.exp(-.5*((i-42.)/17.)**2)
                malar=math.exp(-.5*((float(f)-(eye+.095))/.055)**2)
                hollow=math.exp(-.5*((float(f)-(eye+.20))/.060)**2)
                zz+=fig.hh*face.cheek_plane*cheek*(.022*malar-.026*hollow)
                grid[j,i]=(mix(ox,xx,t),mix(oz,zz,t))
            if i not in (0,180):grid[:,360-i,0]=-grid[:,i,0];grid[:,360-i,1]=grid[:,i,1]
        self.grid=grid.tolist()
        _GRIDS[key]=self.grid
        if len(_GRIDS)>4:_GRIDS.popitem(last=False)
        super().__init__([self._section(fig.fy(i/100)) for i in range(101)],shape_preserving=True)
    def source_y(self,f):return np.interp(f,self.fn,self.yn)
    def fraction(self,y):return float(np.interp(y,self.yn[::-1],self.fn[::-1]))
    def coords(self,y,a):
        t=max(0.,min(self.ny-1,(y-self.fig.crown)/self.hh*(self.ny-1)));j=min(self.ny-2,int(t));v=t-j
        t=a%360;i=int(t);u=t-i;k=(i+1)%360;r=self.grid[j];s=self.grid[j+1];p,q=r[i],r[k];b,c=s[i],s[k]
        return mix(mix(p[0],q[0],u),mix(b[0],c[0],u),v),mix(mix(p[1],q[1],u),mix(b[1],c[1],u),v)
    def _section(self,y):
        x,z=self.coords(y,90.);_,front=self.coords(y,0.);_,rear=self.coords(y,180.)
        return RingKey(y,max(0.,x),max(0.,front-z),max(0.,z-rear),0.,z,2.)
    def section(self,y):
        y=max(self.fig.crown,min(self.fig.chin,y))
        if y not in self.cache:self.cache[y]=self._section(y)
        return self.cache[y]
    def _at(self,k,a,sa,ca,out):
        x,z=self.coords(k.y,a);return x+out*sa,k.y,z+out*ca
    def alpha_for_x(self,x,y):
        lo,hi=0.,90.;sign=-1 if x<0 else 1
        for _ in range(14):
            m=(lo+hi)*.5
            if self.coords(y,m)[0]<abs(x):lo=m
            else:hi=m
        return sign*(lo+hi)*.5
    def nasal_relief(self,a,f):
        if abs(a)>60:return 0.
        x=self.coords(self.fig.fy(f),a)[0]/self.sx;sy=float(self.source_y(f));b=feature_vector(x,sy,self.shapes)
        return self.sz/self.hh*sum(self.d['amplitudes'][i]*self.features.get(NAMES[i],1.)*b[i] for i in range(10,15))
class CalibratedNasal:
    def __init__(self,fig):
        self.fig=fig;self.h=fig.head;self.tip=fig.face['nose_tip_f'];self.root=self.h.fraction(7.43);self.base=self.h.fraction(6.78);self.width=fig.face['nose_width'];self.projection=max(self.h.nasal_relief(0,self.tip),.01)
        nx=.093*self.h.shapes['nose_width'];ny=6.848+.10*.093;f=self.h.fraction(ny);y=fig.fy(f);a0=self.h.alpha_for_x(nx*self.h.sx,y);da=self.h.alpha_for_x((nx+.035*self.h.shapes['nose_width'])*self.h.sx,y)-a0;df=abs(self.h.fraction(ny-.020)-f)
        self.opening=(a0,f,max(1.,da),max(.006,df))
    def aperture_distance(self,a,f,sign):
        a0,f0,rx,ry=self.opening;u=(sign*((a+180)%360-180)-a0)/rx;v=(f-f0+.003*u)/ry;return u*u+v*v
    def relief(self,a,f):return self.h.nasal_relief((a+180)%360-180,f)
    def oblique_ink_contour(self, far_sign):
        """Selective cartoon stroke on the far bridge and lobule.

        The shape is anchored to the measured nasal tip and wing, not to
        fixed screen coordinates. Keep the near bridge free of ink. The
        caller clips the stroke against the projected facial surface.
        """
        from .geometry import catmull_rom
        a0, _, _, _ = self.opening
        length = (self.tip - self.root) / .251
        knots = [(0.46, -.113), (0.55, -.082), (0.72, -.048),
                 (0.94, -.015), (0.97, .007), (0.72, .027),
                 (0.33, .040), (-0.15, .043)]
        result=[]
        for i in range(len(knots)-1):
            p0,p1,p2,p3=knots[max(0,i-1)],knots[i],knots[i+1],knots[min(len(knots)-1,i+2)]
            for j in range(9):
                t=j/9
                a=catmull_rom(p0[0],p1[0],p2[0],p3[0],t)*a0*far_sign
                f=self.tip+catmull_rom(p0[1],p1[1],p2[1],p3[1],t)*length
                result.append((a,f))
        result.append((knots[-1][0]*a0*far_sign,self.tip+knots[-1][1]*length))
        return result

    def ink_contour(self,near_sign=-1.,level=.22):
        result=[];cf=self.tip-.01
        for i in range(73):
            theta=math.radians(mix(-142.,90.,i/72.));da=-near_sign*math.sin(theta)*30.;df=math.cos(theta)*.25
            def value(t):return self.relief(t*da,cf+t*df)-level*self.projection
            outer=1.;inner=None
            for j in range(1,41):
                t=1-j/40
                if value(t)>=0:inner=t;break
                outer=t
            if inner is None:continue
            for _ in range(10):
                t=(inner+outer)*.5
                if value(t)>=0:inner=t
                else:outer=t
            t=(inner+outer)*.5;result.append((t*da,cf+t*df))
        return result
