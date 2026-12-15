"""Analytic face, experiment 2. Standard library only; x lateral, y up, z forward."""
import bisect, json, math
from functools import lru_cache
from pathlib import Path
HERE=Path(__file__).resolve().parent

def clamp(t): return max(0.,min(1.,t))
def smooth(t):
    t=clamp(t); return t*t*(3-2*t)
def g(q): return math.exp(-.5*q*q)
def interpolate(knots, vals, y):
    i=max(0,min(len(knots)-2,bisect.bisect_right(knots,y)-1))
    h=knots[i+1]-knots[i];t=clamp((y-knots[i])/h)
    def slope(k):
        if k==0: return (vals[1]-vals[0])/(knots[1]-knots[0])
        if k==len(knots)-1: return (vals[-1]-vals[-2])/(knots[-1]-knots[-2])
        a=(vals[k]-vals[k-1])/(knots[k]-knots[k-1]);b=(vals[k+1]-vals[k])/(knots[k+1]-knots[k]);return 0. if a*b<=0 else 2*a*b/(a+b)
    return (2*t**3-3*t*t+1)*vals[i]+(t**3-2*t*t+t)*h*slope(i)+(-2*t**3+3*t*t)*vals[i+1]+(t**3-t*t)*h*slope(i+1)

def spline(knots, vals, y):
    """Linear-in-control-values cubic Hermite. Used for fitted front corrections."""
    i=max(0,min(len(knots)-2,bisect.bisect_right(knots,y)-1));h=knots[i+1]-knots[i];t=clamp((y-knots[i])/h)
    def m(k):
        a=max(0,k-1);b=min(len(knots)-1,k+1);return (vals[b]-vals[a])/(knots[b]-knots[a])
    return (2*t**3-3*t*t+1)*vals[i]+(t**3-2*t*t+t)*h*m(i)+(-2*t**3+3*t*t)*vals[i+1]+(t**3-t*t)*h*m(i+1)

def basis(x,y,f):
    _,cx,cy,sx,sy,*_=f
    return g((y-cy)/sy)*(g(x/sx) if cx==0 else g((x-cx)/sx)+g((x+cx)/sx))

NAMES=['glabella','brow_ridge','eye_socket','eye_opening','upper_lid','lower_lid','under_eye','cheekbone','cheek_fullness','temple','nose_bridge','nose_tip','nasal_wings','nostril_recess','columella','philtrum','philtrum_columns','nasolabial_fold','muzzle','upper_lip','mouth_seam','lower_lip','mouth_corners','mental_crease','chin']
DEFAULT_SHAPES={'eye_center_x':.321,'eye_center_y':7.280,'eye_halfwidth':.113,'eye_upper':.050,'eye_lower':.028,'eye_tilt':.012,'mouth_y':6.686,'mouth_halfwidth':.237,'mouth_corner_rise':.007,'nose_width':1.,'nose_height':1.}

def feature_vector(x,y,s=None):
    s=DEFAULT_SHAPES if s is None else s
    a=abs(x)
    def ga(cx,cy,sx,sy):return (g((x-cx)/sx)+g((x+cx)/sx))*g((y-cy)/sy) if cx else g(x/sx)*g((y-cy)/sy)
    # Eye aperture is a lens bounded by two different curved eyelids. The
    # rim and orbital basin are separate structures, not Gaussian eye blobs.
    ex=s['eye_center_x'];ey=s['eye_center_y'];ew=s['eye_halfwidth'];u=(a-ex)/ew
    taper=max(0.,1-u*u);arc=taper**.67
    mid=ey+s['eye_tilt']*u;upper=mid+s['eye_upper']*arc;lower=mid-s['eye_lower']*arc
    ends=smooth((1.07-abs(u))/.17);rim=taper**.52
    aperture=ends*smooth((upper-y)/.022+.5)*smooth((y-lower)/.022+.5)
    brow=ga(ex,ey+.147,.16,.065)
    upper_lid=ends*rim*g((y-upper-.010)/.016)
    lower_lid=ends*rim*g((y-lower+.007)/.014)
    under_eye=ga(ex,ey-.12,.15,.046)
    # Independent tip, tapering bridge, wings, two oblique recesses, column.
    nx=a/max(.2,s['nose_width']);ny=6.92+(y-6.92)/max(.2,s['nose_height'])
    bridge_w=.052+.043*smooth((7.14-ny)/.22)
    bridge=g(nx/bridge_w)*g((ny-7.145)/.167)
    tip=g(nx/.088)*g((ny-6.930)/.073)
    wings=g((nx-.115)/.050)*g((ny-6.900)/.043)
    nostril=g((nx-.093)/.035)*g((ny-(6.848+.10*nx))/.020)
    column=g(nx/.033)*g((ny-6.851)/.050)
    # Lip centerline + independently shaped vermilion volumes. The lips taper
    # into corners and the upper lip has a two-lobed cupid's bow.
    mu=a/s['mouth_halfwidth'];mt=max(0.,1-mu*mu)**1.20
    seam_y=s['mouth_y']+s['mouth_corner_rise']*min(1.,mu*mu)
    cupid=.74+.29*g((a-.062)/.036)
    upperlip=mt*cupid*g((y-seam_y-.024*mt*cupid)/(.009+.016*mt))
    lowerlip=mt*g((y-seam_y+.028*mt)/(.010+.022*mt))
    seam=mt**.55*g((y-seam_y)/.010)
    foldx=.185+.24*max(0.,6.86-y)
    return [ga(0,7.40,.103,.106),brow,ga(ex,ey,.154,.103),aperture,upper_lid,lower_lid,under_eye,
            ga(.47,7.10,.17,.145),ga(.36,6.88,.20,.20),ga(.55,7.43,.13,.20),bridge,tip,wings,nostril,column,
            ga(0,6.775,.033,.057),ga(.051,6.775,.020,.058),ga(foldx,6.78,.043,.105),ga(0,6.75,.26,.165),
            upperlip,seam,lowerlip,ga(s['mouth_halfwidth'],s['mouth_y']+s['mouth_corner_rise'],.028,.029),ga(0,6.600,.16,.030),ga(0,6.505,.22,.090)]

class Face:
    def __init__(self,data=None):
        self.data=data if data is not None else json.loads((HERE.parent/'data'/'chargen'/'fitted_face_v2.json').read_text())
        self._shapes=self.data.get('shapes',DEFAULT_SHAPES)
    @lru_cache(maxsize=4096)
    def section(self,y):
        d=self.data;k=d['knots'];cap=d['jaw_cap'];ck=cap['knots'][:-1]+k
        if y<k[0]:
            kk=cap['knots'];w,b,f=(math.sqrt(max(0.,interpolate(kk,[v*v for v in cap[n]],y))) for n in ['width','back','front'])
            c=interpolate(kk,cap['center'],y)
        elif y>=k[-2]:
            # Interpolate squared radii to zero: rounded, vertical-tangent cap.
            kk=k[-3:]+[d['crown_cap']['y_max']]
            w,b,f=(math.sqrt(max(0.,interpolate(kk,[v*v for v in d[n][-3:]]+[0.],y))) for n in ['width','back','front'])
            c=interpolate(kk,d['center'][-3:]+[d['crown_cap']['apex_z']],y)
        else:
            w,c,b,f=(interpolate(ck,cap[n][:-1]+d[n],y) for n in ['width','center','back','front'])
        return w,c,b,f
    def point(self,theta,y,*,features=None,morph=0.,stylization=None):
        d=self.data;opts=stylization or {};features=features or {};w,c,b,f=self.section(y)
        x=w*math.sin(theta);cos=math.cos(theta);z=c+(f if cos>=0 else b)*cos;z_base=z
        if cos>0:
            fade=smooth(cos/.35)*smooth((y-d['jaw_cap']['y_min'])/.23)*smooth((d['crown_cap']['y_max']-y)/.22)
            correction=spline(d['correction_knots'],d['front_correction'],y)*cos
            s=self._shapes
            if opts.get('nose_width',0.) or opts.get('eye_width',0.) or opts.get('mouth_width',0.):
                s=dict(s);s['nose_width']*=1+opts.get('nose_width',0.);s['eye_halfwidth']*=1+opts.get('eye_width',0.);s['mouth_halfwidth']*=1+opts.get('mouth_width',0.)
            a=feature_vector(x,y,s)
            z+=fade*(correction+sum(q*features.get(n,1.)*v for n,q,v in zip(NAMES,d['amplitudes'],a))+morph*sum(q[5]*basis(x,y,q) for q in d['morph_features']))
        # Tilt the lower rings upward behind the chin, using spatial position
        # rather than a radial angle so the pole is continuous. Jaw closure
        # is artistic, not a reconstruction of the reference neck.
        rear=smooth((.73-z_base)/1.32)
        bottom=1-smooth((y-6.25)/1.02)
        lift=d['jaw_lift']*rear*bottom
        z+=d.get('rear_rounding',.17)*rear*bottom
        h=(y-d['jaw_cap']['y_min'])/(d['crown_cap']['y_max']-d['jaw_cap']['y_min'])
        cranium=g((h-.80)/.22);jaw=g((h-.13)/.20)
        x*=1.+opts.get('cranial_width',0.)*cranium+opts.get('jaw_width',0.)*jaw
        z+=(z-c)*opts.get('cranial_depth',0.)*cranium
        y+=lift+opts.get('cranial_height',0.)*(d['crown_cap']['y_max']-d['jaw_cap']['y_min'])*max(0.,(h-.45)/.55)**2
        return x,y,z
