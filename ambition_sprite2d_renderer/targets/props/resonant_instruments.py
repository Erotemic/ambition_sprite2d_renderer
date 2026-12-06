"""Ringable bronze instruments and their separate supports.

The bell body and clapper turn about different pivots. The gong hangs from
fixed support points; its cords follow the eyes on the moving disc. The
``ring`` clips start and end at the idle pose. Sound and clip requests are
owned by the game. Do not paint sound waves or ground shadows into the art.
The separate parts use the same logical frame as their assembled prop.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache, partial
import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet
from ...core.curves import bezier_path, catmull_rom_path
from ...core.draw import rgba
from . import _held_prop_common as hp

Point = tuple[float, float]
SIZE = (208, 216)
MALLET_SIZE = (144, 48)
SUPER = 3
PIVOT = (104., 36.)
FOOT = (104., 206.)
GONG_HOOKS = ((68., 36.), (140., 36.))
INK = '#352722'
BRONZE = ('#432e24', '#80502c', '#ba803d', '#e1b65d', '#fff0b6')
CEREBELLUM_TISSUE = ('#4c273b', '#864455', '#b96c79', '#e7a3a6', '#ffd2c4')
GONG_BRONZE = ('#49352b', '#896034', '#c2944a', '#e4bf70', '#fff1b9')
WOOD = ('#432e28', '#74432f', '#a46b44', '#d19b61', '#e3ba85')
LACQUER = ('#39282b', '#673435', '#a34b3e', '#ce7852', '#e5a373')
IRON = ('#28282c', '#505157', '#81838a', '#bdc1bb')
CLOTH = ('#625044', '#a18b72', '#dbc7a2', '#fff0d0')
STILL = (('idle', 1, 200),)
BELL_ROWS = STILL + (('ring', 36, 55),)
GONG_ROWS = STILL + (('ring', 42, 55),)


@dataclass(frozen=True)
class Pose:
    origin: Point = (0., 0.)
    angle: float = 0.0
    sx: float = 1.0

    def point(self, p: Point) -> Point:
        x, y = p
        co, si = math.cos(self.angle), math.sin(self.angle)
        return (self.origin[0] + co*x*self.sx - si*y,
                self.origin[1] + si*x*self.sx + co*y)

    def coordinates(self, x, y):
        dx, dy = x-self.origin[0], y-self.origin[1]
        co, si = math.cos(self.angle), math.sin(self.angle)
        return (co*dx+si*dy)/self.sx, -si*dx+co*dy


@lru_cache(maxsize=4)
def _grid(size):
    y, x = np.mgrid[:size[1]*SUPER, :size[0]*SUPER].astype(np.float32)
    return (x+.5)/SUPER, (y+.5)/SUPER


def _curve(a, b, c, d):
    return bezier_path((a, b, c, d), samples=18)


def _oval(center, rx, ry, start=0., end=math.tau, n=80):
    return [(center[0]+rx*math.cos(a), center[1]+ry*math.sin(a))
            for a in np.linspace(start, end, n)]


def _local(c, pose):
    return pose.coordinates(*_grid(c.size))


def _coat(c, pts, value, colors, *, outline=INK, width=1.25):
    mask = Canvas(c.size, super_scale=c.s, transform=c.transform)
    mask.poly(pts, '#ffffff', None)
    rgb = np.asarray([rgba(color)[:3] for color in colors])
    result = np.empty((*value.shape, 4), dtype=np.uint8)
    for i in range(3):
        result[..., i] = np.interp(np.clip(value, 0, 1), np.linspace(0, 1, len(rgb)), rgb[:, i])
    result[..., 3] = np.asarray(mask.image.getchannel('A'))
    c.image.alpha_composite(Image.fromarray(result))
    if outline:
        c.line(pts, outline, width, closed=True)


def _reflect(u):
    return .27 + .51*np.exp(-((u+.38)/.48)**2) + .20*np.exp(-((u-.73)/.16)**2)


def _sphere(c, center, r, colors, x, y):
    dx, dy = (x-center[0])/r, (y-center[1])/r
    z = np.sqrt(np.clip(1-dx*dx-dy*dy, 0, 1))
    lambert = np.clip(-.44*dx-.51*dy+.74*z, 0, 1)
    shine = np.clip(-.28*dx-.38*dy+.88*z, 0, 1)**26
    _coat(c, _oval(center, r, r), .15+.62*lambert+.24*shine, colors, width=.95)


def _beam(c, a, b, half, colors, seed):
    """Draw wood along its grain, with beveled edges and no external shadow."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    ux, uy = dx/length, dy/length
    pose = Pose(a, math.atan2(uy, ux))
    u, v = _local(c, pose)
    c.transform = pose.point
    pts = [(0,-half+2),(3,-half),(length-3,-half),(length,-half+2),
           (length,half-2),(length-3,half),(3,half),(0,half-2)]
    grain = .043*np.sin(v*1.5+.34*np.sin(u*.12+seed))+.025*np.sin(v*3.8+u*.1+seed)
    light = .47 + .20*(1-np.clip(v/half,-1,1)) + grain
    light -= .22*np.clip((np.abs(v)-half+2)/2,0,1)*(v>0)
    _coat(c, pts, light, colors)
    c.line([(4,-half+1.9),(length-4,-half+1.9)], colors[3], .85)
    for q in (-.52,.02,.50):
        pts = [(t, half*q+.6*math.sin(t*.08+seed+q*2)) for t in np.linspace(6,length-6,30)]
        c.line(pts, colors[1], .65)
    # The knot is a closed grain line, not a hole in the beam.
    if length>50:
        k = length*(.35+.08*math.sin(seed))
        c.line(_oval((k,half*.24),5.7,half*.24,n=28), colors[1], .65, closed=True)
    c.transform = None


def _plate(c, center, rx, ry, palette=IRON):
    x, y = _grid(c.size)
    cx, cy = center
    pts = [(cx-rx+2,cy-ry),(cx+rx-2,cy-ry),(cx+rx,cy-ry+2),
           (cx+rx,cy+ry-2),(cx+rx-2,cy+ry),(cx-rx+2,cy+ry),
           (cx-rx,cy+ry-2),(cx-rx,cy-ry+2)]
    _coat(c,pts,_reflect((x-cx)/rx),palette,width=1)
    c.line([(cx-rx+2,cy-ry+2),(cx+rx-2,cy-ry+2)],palette[-1],.8)
    for yy in (cy-ry+4,cy+ry-4):
        _sphere(c,(cx,yy),2.1,BRONZE,x,y)


def _stand(c, gong):
    colors = LACQUER if gong else WOOD
    # Feet and posts: all surfaces are in the same front elevation.
    for x in (20.,188.):
        c.poly([(x-15,206),(x+15,206),(x+12,195),(x+9,191),(x-9,191),(x-12,195)],
               '#493b35' if gong else '#565651', INK, 1.3)
        c.poly([(x-12,195),(x+12,195),(x+9,191),(x-9,191)],'#8c7760' if gong else '#a09a83',None)
        c.line([(x-12,202),(x+11,202)],'#65584c' if gong else '#8a8a7d',.8)
        c.line([(x-9,197),(x-12,204)],'#b29c7a' if gong else '#b8b5a2',.8)
        _beam(c,(x,27),(x,194),9.0,colors,x)
        _plate(c,(x,182),9,7,BRONZE if gong else IRON)
    for x,other in ((20,52),(188,156)):
        _beam(c,(x,64),(other,27),6.6,colors,x+1)
        c.bolt((x,60),2.6,'#d9ae69')
    if gong:
        # Raised ends and lacquered crossbeam. No suspended banners to hide the disc.
        _beam(c,(14,18),(194,18),8.5,colors,8)
        for x,side in ((14,-1),(194,1)):
            c.poly([(x-side*4,11),(x+side*7,6),(x+side*7,19),(x-side*4,25)],'#b48845',INK,1.15)
        c.line([(35,24),(173,24)],'#e3b86b',1.35)
        for x in (45,163):
            c.poly([(x-9,17),(x,12),(x+9,17),(x,21)],'#ae7844','#6c4131',.75)
            c.line([(x-7,17),(x,13.3),(x+7,17)],'#e7bc72',.9)
        c.poly([(104,8),(115,17),(104,26),(93,17)],'#d4a358',INK,1)
        c.poly([(104,11),(111,17),(104,23),(97,17)],'#78452f',None)
        for x,y in GONG_HOOKS:
            _plate(c,(x,23),5.5,10,BRONZE)
            c.oval((x,y-1),4.1,5.3,'#b3884e',INK,.9)
            c.oval((x,y-1),1.9,2.8,(0,0,0,0),None)
    else:
        _beam(c,(8,20),(200,20),10.5,colors,9)
        for x in (20,104,188):
            _plate(c,(x,21),6.8,12.5)
        # The bearing has a fixed pin on the same point as the moving yoke.
        c.box((104,33),10,4.5,'#535057',INK,1,r=1.5)
        c.disk(PIVOT,4.2,'#bc9b69',INK,1)
        c.disk(PIVOT,1.65,'#5a4d41',None)


def progress(row, i, n):
    if row == 'idle':
        return 0.
    if row != 'ring':
        raise ValueError(row)
    return i/max(1,n-1)


def _damped(p, cycles, decay):
    if p<=0 or p>=1:
        return 0.
    return math.exp(-decay*p)*(1-p**4)*math.sin(math.tau*cycles*p)


def bell_pose(p):
    return Pose(PIVOT, math.radians(19)*_damped(p,2.7,2.5))


def clapper_pose(p):
    bell = bell_pose(p)
    return Pose(bell.point((0.,28.)), bell.angle-math.radians(24)*_damped(p,3.55,2.1))


# A cast bell profile from its crown through shoulder, waist and flared skirt.
# The mouth lies in a plane tilted slightly toward the viewer.
_RIGHT = (_curve((9,12),(26,12),(30,23),(30,38))
          + _curve((30,38),(30,64),(33,83),(39,96))[1:]
          + _curve((39,96),(42,103),(47,109),(47,113))[1:])
_MOUTH = _oval((0,113),47,10,math.pi,math.tau,48)
_BELL_CONTOUR = [(-x,y) for x,y in _RIGHT]+_MOUTH+list(reversed(_RIGHT))



# Lateral-view brain shell (frontal lobe left, cerebellum at lower right).
# The tissue terminates on the same projected mouth curve as the metal rim.
# This is a hollow instrument, not a conventional brain with a bell pasted
# onto its face. No tissue or stem is allowed to extend into the opening.
_BRAIN_MOUTH_Y = 120.
_CEREBELLUM_MOUTH_RX = 48.
_CEREBELLUM_MOUTH_RY = 16.
_BRAIN_CLAPPER_LENGTH = 101.
_BRAIN_CLAPPER_RADIUS = 7.5
_CEREBELLUM_MOUTH = _oval((0,_BRAIN_MOUTH_Y),_CEREBELLUM_MOUTH_RX,
                        _CEREBELLUM_MOUTH_RY,math.pi,math.tau,96)

# From the right rim shoulder around the posterior and upper dome to the
# left rim shoulder. The open curve is closed by the exact front mouth arc.
_CEREBRUM_KNOTS = (
    (48,120),(54,111),(59,103),(60,93),(55,85),(60,80),
    (64,69),(65,59),(63,48),(57,38),(47,30),(35,24),
    (22,20),(8,17),(-7,17),(-22,18),(-36,21),(-48,27),
    (-57,36),(-63,47),(-65,59),(-65,70),(-62,83),
    (-57,96),(-51,109),(-48,120),
)
_CEREBELLUM_CONTOUR = (catmull_rom_path(_CEREBRUM_KNOTS,closed=False,steps=12)
                       + _CEREBELLUM_MOUTH[1:])
# The posterior folia occupy the rear of the shared bell shell. Their lower
# extent is clipped by the very same tissue silhouette, not a separate lobe
# hanging below the rim.
_POSTERIOR_LOBULE = catmull_rom_path((
    (65,78),(54,80),(45,79),(35,82),(27,88),(25,96),
    (30,104),(40,114),(52,127),(69,119),(73,93),
),steps=12)


def brain_bell_pose(p):
    # This shell is wider than the ordinary cast bell. Limit its pendulum
    # amplitude so that it clears the existing stand's inner faces.
    return Pose(PIVOT,math.radians(9)*_damped(p,2.7,2.5))


def brain_clapper_pose(p):
    bell=brain_bell_pose(p)
    return Pose(bell.point((0.,28.)),bell.angle-math.radians(23)*_damped(p,3.55,2.1))


# Sulci trace the surface rather than being separate outlined ovals. Each
# entry is a curved fissure, with a width and depth in logical pixels. Long
# primary sulci separate lobes; short secondary sulci turn back or branch
# from the primary paths. They meet at actual shared knots.
_CEREBRAL_SULCI = (
    # Central sulcus and lateral (Sylvian) fissure.
    (1.65,5.1, ((4,18),(6,31),(-2,42),(2,53),(-5,61),(-3,69))),
    (1.75,5.8, ((-43,91),(-35,84),(-24,82),(-15,74),(-3,69),(11,68),(23,59),(31,60))),
    # Frontal lobe: hooked superior and middle frontal gyri.
    (1.25,4.5, ((-35,25),(-30,36),(-18,40),(-13,49),(-21,57),(-33,52),(-43,57))),
    (1.15,4.0, ((-57,46),(-48,44),(-39,35),(-30,36))),
    (1.25,4.2, ((-65,65),(-55,60),(-47,66),(-46,74),(-36,78),(-27,72),(-29,64),(-21,57))),
    (1.05,3.5, ((-59,88),(-53,82),(-45,82),(-39,76))),
    (1.05,3.5, ((-18,19),(-19,30),(-11,35),(-2,42))),
    (1.00,3.3, ((-33,52),(-36,45),(-43,40))),
    (1.05,3.5, ((-24,82),(-20,91),(-29,98),(-27,104))),
    # Parietal lobe: broad curved branches; avoid mirror symmetry.
    (1.35,4.8, ((20,22),(16,33),(20,43),(15,52),(9,55),(0,54))),
    (1.15,4.0, ((39,27),(34,38),(38,46),(31,60),(23,59))),
    (1.10,3.8, ((57,39),(49,42),(45,51),(40,56))),
    (1.00,3.2, ((20,43),(28,46),(29,53))),
    (1.00,3.1, ((4,31),(11,35),(12,41))),
    (1.05,3.4, ((-5,61),(-16,60),(-22,64))),
    # Occipital and temporal gyri.
    (1.25,4.2, ((66,55),(56,56),(49,63),(51,72),(42,77),(35,73),(35,66))),
    (1.10,3.8, ((58,78),(49,77),(44,85))),
    (1.20,4.3, ((-15,74),(-6,82),(5,79),(12,86),(24,81),(31,72),(40,71))),
    (1.10,3.8, ((-41,104),(-33,99),(-22,101),(-13,95),(-4,97),(5,91),(12,86))),
    (1.00,3.3, ((-8,82),(-12,88),(-19,88))),
    (1.00,3.3, ((6,108),(5,99),(12,97),(20,94))),
    (1.00,3.2, ((24,81),(31,84),(36,87))),
    (1.00,3.2, ((41,71),(46,67),(52,68))),
)

def _sulcus_field(x,y,knots,width):
    """Gaussian distance to a smooth, open groove, in its local bounds.

    Segment distance rather than periodic stripes gives round-ended and
    genuinely branching gyri. The same scalar field drives both relief
    and crevice color, so the shaded folds cannot drift from the grooves.
    """
    path=catmull_rom_path(knots,closed=False,steps=8)
    d2=np.full_like(x,np.inf)
    spacing=1/SUPER
    for (ax,ay),(bx,by) in zip(path,path[1:]):
        pad=width*4
        ix0=max(0,math.floor((min(ax,bx)-pad-x[0,0])/spacing))
        ix1=min(x.shape[1],math.ceil((max(ax,bx)+pad-x[0,0])/spacing)+1)
        iy0=max(0,math.floor((min(ay,by)-pad-y[0,0])/spacing))
        iy1=min(x.shape[0],math.ceil((max(ay,by)+pad-y[0,0])/spacing)+1)
        if ix0>=ix1 or iy0>=iy1:
            continue
        sl=np.s_[iy0:iy1,ix0:ix1]
        dx,dy=bx-ax,by-ay
        q=np.clip(((x[sl]-ax)*dx+(y[sl]-ay)*dy)/max(dx*dx+dy*dy,1e-9),0,1)
        distance=(x[sl]-ax-q*dx)**2+(y[sl]-ay-q*dy)**2
        np.minimum(d2[sl],distance,out=d2[sl])
    return np.exp(-.5*d2/width**2)


def _tissue_shade(height,groove,dome,x,y):
    """Lit surface of the folded tissue, evaluated once in the rest pose."""
    dy,dx=np.gradient(height,1/SUPER,1/SUPER)
    norm=np.sqrt(dx*dx+dy*dy+1)
    light=np.clip((.44*dx+.56*dy+.70)/norm,0,1)
    spec=np.clip((.22*dx+.35*dy+.91)/norm,0,1)**18
    return (.19+.57*light+.14*dome+.12*spec-.19*groove
            +.012*np.sin(x*.91+y*.61)+.008*np.cos(y*1.31-x*.43))


def _cerebellum_shell(c,x,y):
    """A continuous cortical shell with a distinct posterior cerebellum."""
    # The saddle covers this short attachment; there is no dangling stem.
    _coat(c,[(-12,8),(12,8),(15,18),(13,27),(-13,27),(-15,18)],
          _reflect(x/16),CEREBELLUM_TISSUE,outline='#542d3d',width=1.0)
    dome=np.sqrt(np.clip(1-((x+1)/72)**2-((y-64)/59)**2,0,1))
    depth=np.zeros_like(x)
    groove=np.zeros_like(x)
    for width,amplitude,knots in _CEREBRAL_SULCI:
        cut=_sulcus_field(x,y,knots,width)
        np.maximum(depth,amplitude*cut,out=depth)
        np.maximum(groove,cut,out=groove)
    height=28*dome-depth
    value=_tissue_shade(height,groove,dome,x,y)
    value+=.03*np.exp(-((x+24)/20)**2)*np.exp(-((y-40)/27)**2)
    value-=.04*np.exp(-((x-34)/18)**2)*np.exp(-((y-87)/17)**2)
    _coat(c,_CEREBELLUM_CONTOUR,value,CEREBELLUM_TISSUE,outline=None)

    # A separately lit cerebellar patch, clipped to the outer shell. Curved
    # folia differ from the main cortex's meandering sulci in scale and flow.
    patch=Canvas(c.size,super_scale=c.s,transform=c.transform)
    u=(x-43)/25
    v=(y-99)/24
    cdome=np.sqrt(np.clip(1-u*u-v*v,0,1))
    phase=(y+5.4*u*u-3.2*u+1.6*np.sin(2.6*u))*math.tau/5.4
    furrow=np.exp(-((np.cos(phase)+1)/.36)**2)
    cval=_tissue_shade(13.5*cdome-2.6*furrow,furrow,cdome,x,y)-.09
    _coat(patch,_POSTERIOR_LOBULE,cval,CEREBELLUM_TISSUE,outline='#542d3d',width=1.2)
    mask=Canvas(c.size,super_scale=c.s,transform=c.transform)
    mask.poly(_CEREBELLUM_CONTOUR,'#ffffff',None)
    alpha=np.asarray(patch.image.getchannel('A'),dtype=np.uint16)
    alpha=alpha*np.asarray(mask.image.getchannel('A'),dtype=np.uint16)//255
    patch.image.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    c.image.alpha_composite(patch.image)
    c.line(_CEREBELLUM_CONTOUR,'#542d3d',1.15,closed=True)


@lru_cache(maxsize=1)
def _cerebellum_shell_image():
    """Cache the rigid, supersampled tissue layer, not animation frames."""
    c=Canvas(SIZE,super_scale=SUPER)
    pose=Pose(PIVOT)
    c.transform=pose.point
    _cerebellum_shell(c,*_local(c,pose))
    return c.image


@lru_cache(maxsize=1)
def _brain_bell_layers():
    """Rigid back bowl and front shell, baked once in the bell's rest pose.

    The clapper goes between these two layers. The far lip and cavity stay
    behind it; the tissue and near lip hide the upper part of the rod.
    """
    pose=Pose(PIVOT)
    back=Canvas(SIZE,super_scale=SUPER,transform=pose.point)
    front=Canvas(SIZE,super_scale=SUPER,transform=pose.point)
    x,y=_local(back,pose)
    rx,ry=_CEREBELLUM_MOUTH_RX,_CEREBELLUM_MOUTH_RY
    center=(0,_BRAIN_MOUTH_Y)
    u=x/rx
    v=(y-_BRAIN_MOUTH_Y)/ry
    # Full bronze ellipse, with a deep curved interior and a thicker lip.
    _coat(back,_oval(center,rx,ry,n=120),
          .38+.31*_reflect(u)+.13*np.clip(v,-1,1),BRONZE,width=1.25)
    inner_rx,inner_ry=rx-3.4,ry-3.0
    ir=np.hypot(x/inner_rx,(y-_BRAIN_MOUTH_Y)/inner_ry)
    bowl=.06+.16*np.clip(ir,0,1)+.19*np.clip(v,0,1)
    bowl+=.07*np.exp(-((u+.36)/.48)**2)*np.clip(v+.5,0,1)
    _coat(back,_oval(center,inner_rx,inner_ry,n=120),bowl,BRONZE,outline='#573521',width=.85)
    # Far lip: continuous curved metal edge, behind the free clapper.
    back.line(_oval(center,rx-1.3,ry-1.1,0,math.pi,80),'#d5a35a',1.0)
    back.line(_oval(center,inner_rx,inner_ry,0,math.pi,80),'#9e693c',.8)

    front.image.alpha_composite(_cerebellum_shell_image())
    # One continuous curved collar. Its lower edge is the front half of the
    # projected mouth; its upper edge extends into the tissue to seat it.
    lip=_CEREBELLUM_MOUTH
    upper=[(a,b-5.3*math.sin(math.pi*i/(len(lip)-1))-.9)
           for i,(a,b) in enumerate(lip)]
    collar=upper+list(reversed(lip))
    metal=.32+.42*_reflect(u)+.10*np.clip((y-_BRAIN_MOUTH_Y+18)/20,0,1)
    _coat(front,collar,metal,BRONZE,width=.95)
    front.line(upper,'#e7c47f',.9)
    front.line(lip,'#a7753d',1.0)
    # Solid suspension saddle, seated on the top of the cortical dome.
    cap=[(-15,16),(-12,10),(-5,7),(5,7),(12,10),(15,16),
         (12,19),(-12,19)]
    _coat(front,cap,.28+.44*_reflect(x/15),BRONZE,width=1.05)
    front.line([(-11,17.8),(11,17.8)],'#efd08a',.9)
    for bx in (-10,10):
        _sphere(front,(bx,14.5),1.9,BRONZE,x,y)
    front.box((0,6.5),6.0,6.5,'#926035',INK,1.0,r=2)
    front.line([(-4,2),(-4,10)],'#e8bc73',1.0)
    front.disk((0,3.3),3.0,'#e4c583',INK,.9)
    return back.image,front.image


def _rotate_bell_layer(image,pose):
    if not pose.angle:
        return image
    return image.rotate(-math.degrees(pose.angle),resample=Image.Resampling.BICUBIC,
                        center=(PIVOT[0]*SUPER,PIVOT[1]*SUPER))


def _brain_bell(c,p):
    pose=brain_bell_pose(p)
    back,front=_brain_bell_layers()
    c.image.alpha_composite(_rotate_bell_layer(back,pose))
    cp=brain_clapper_pose(p)
    u,v=_local(c,cp)
    c.transform=cp.point
    length=_BRAIN_CLAPPER_LENGTH
    c.tube((0,0),(0,length),1.8,'#8b6038','#e0b773','#4c3327',INK)
    _sphere(c,(0,length),_BRAIN_CLAPPER_RADIUS,BRONZE,u,v)
    c.transform=None
    c.image.alpha_composite(_rotate_bell_layer(front,pose))


def _bell(c,p,*,cerebellum=False):
    if cerebellum:
        _brain_bell(c,p)
        return
    pose=bell_pose(p)
    x,y=_local(c,pose)
    c.transform=pose.point
    # The yoke and crown rotate with the cast shell.
    c.box((0,6),12.5,5.6,'#784e32',INK,1.1,r=2.2)
    c.line([(-8,3.7),(8,3.7)],'#d9a369',1.1)
    c.box((0,13),10,4.8,'#b68a4e',INK,1,r=2)
    c.disk((0,4),3.2,'#e4c583',INK,.9)
    # Interior is visible below the front lip. Draw it before the clapper.
    r=np.sqrt((x/47)**2+((y-113)/10)**2)
    _coat(c,_oval((0,113),47,10), .20+.18*np.clip(r,0,1)+.08*(x/47), BRONZE, width=1.4)
    _coat(c,_oval((0,113),42.9,7.8), .06+.13*np.clip((y-109)/11,0,1), BRONZE,outline=None)
    cp=clapper_pose(p)
    u,v=_local(c,cp)
    c.transform=cp.point
    c.tube((0,0),(0,88),2.15,'#8b6038','#e0b773','#4c3327',INK)
    _sphere(c,(0,88),7.7,BRONZE,u,v)
    c.line(_oval((0,88),6.9,2.8,0,math.pi,24),'#7d4c2c',.8)
    # The front shell occludes the upper part of the independent clapper.
    c.transform=pose.point
    radii=np.interp(y,[12,20,30,42,65,83,96,105,113],[9,23,28.5,30,32,34,39,44,47])
    u=x/np.maximum(radii,1)
    patina=.025*np.sin(y*.67+x*.17)+.012*np.sin(x*1.3+y*.37)
    light=_reflect(u)+patina-.11*np.clip((y-94)/20,0,1)
    light+=.075*np.exp(-((u+.40)/.16)**2)*np.exp(-((y-57)/32)**2)
    light-=.065*np.exp(-((u-.22)/.26)**2)
    _coat(c,_BELL_CONTOUR,light,BRONZE,width=1.35)
    # Cast moldings follow the bell section, including the curved sound bow.
    for yy,rr,ry in ((25,25,2.7),(34,29.5,3.3),(81,34,3.8),(88,36,4.2),(105,44,7.0)):
        c.line(_oval((0,yy),rr,ry,0,math.pi,48),'#6a442a',1.9)
        c.line(_oval((0,yy-1.6),rr-.8,ry,0,math.pi,48),'#ebc579',1.45)
    # Simple cast relief, recessed into the face rather than floating above it.
    for sx in (-1,1):
        motif=[(sx*px,py) for px,py in _curve((4,57),(11,43),(23,50),(19,65))]
        c.line(motif,'#81522e',2.7)
        c.line([(a,b-1.0) for a,b in motif],'#d8aa5b',1.25)
    diamond=[(0,48),(5.4,58),(0,68),(-5.4,58)]
    c.poly(diamond,'#c69952','#8c5d35',1.0)
    c.line([(0,49),(-4.3,58),(0,66)],'#edd08a',.8)
    # Rim edge is the near half of the mouth and moves with the bell.
    c.line(_MOUTH,'#6d4329',3.8)
    c.line([(a,b-1.5) for a,b in _MOUTH],'#e9c47d',1.4)
    c.line(_oval((0,113),46.5,9.5,0,math.pi,48),'#b18249',1.55)
    c.transform=None


def gong_pose(p):
    swing=math.radians(6.5)*_damped(p,2.25,2.5)
    yaw=math.radians(19)*_damped(p,4.6,2.0)
    return Pose((104+80*math.sin(swing),36+80*math.cos(swing)),
                -.25*swing, math.cos(yaw))


def _cord(c,a,b):
    c.line([a,b],'#462b28',4.8)
    c.line([a,b],'#9d5140',3.1)
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    ux,uy=dx/length,dy/length
    for t in np.arange(2,length-1,3.3):
        x,y=a[0]+ux*t,a[1]+uy*t
        c.line([(x-uy*1.3-ux*.8,y+ux*1.3-uy*.8),
                (x+uy*1.3+ux*.8,y-ux*1.3+uy*.8)],'#db9473',.8)


def _gong(c,p):
    if p >= 1.0:
        p = 0.0
    pose=gong_pose(p)
    eyes=[pose.point((x,-49)) for x in (-35.,35.)]
    for a,b in zip(GONG_HOOKS,eyes):
        _cord(c,a,b)
    x,y=_local(c,pose)
    c.transform=pose.point
    r=np.hypot(x,y)
    angle=np.arctan2(y,x)
    # Broad directional metal reflection, turned grooves and hammer marks.
    hammer=.023*np.sin(x*1.31+y*.48)*np.sin(y*1.08-x*.31)
    hammer+=.016*np.sin(x*.56+y*.83)
    light=.43+.22*np.cos(angle+2.2)+.16*np.exp(-((r-43)/15)**2)+hammer
    light+=.075*np.exp(-((x+22)/15)**2)*np.exp(-((y+24)/37)**2)
    light+=.035*np.cos(r*1.7)
    light+=.11*np.exp(-((r-61.2)/1.6)**2)-.16*np.exp(-((r-57.7)/1.8)**2)
    # A shallow moving radial reflection suggests disc vibration, not a glow.
    light+=.10*math.exp(-3*p)*math.sin(math.pi*p)*np.cos(r*.31-p*math.tau*4)
    _coat(c,_oval((0,0),64,64),light,GONG_BRONZE,width=1.5)
    for rad in (58.5,53.2,38.5):
        c.line(_oval((0,0),rad,rad,n=100),'#815a34',.85,closed=True)
        c.line(_oval((0,-.5),rad-.85,rad-.85,n=100),'#ddba76',.7,closed=True)
    # Engraved leaf medallions repeat round the broad annular surface.
    # Keep the upper suspension eyes clear.
    for i in range(8):
        a=math.tau*(i+.5)/8
        if math.sin(a)<-.7:
            continue
        def at(u,v):
            return ((46+v)*math.cos(a)-u*math.sin(a),(46+v)*math.sin(a)+u*math.cos(a))
        leaf=_curve(at(-7,0),at(-4,-5),at(5,-5),at(8,0))+_curve(at(8,0),at(3,5),at(-4,5),at(-7,0))[1:]
        c.line(leaf,'#8d663c',1.25,closed=True)
        c.line([at(-5,.1),at(5,.1)],'#e2bf78',.9)
    _coat(c,_oval((0,0),22,22),.27+.13*np.cos(angle+2.2),GONG_BRONZE,width=1.3)
    _sphere(c,(0,0),19.7,GONG_BRONZE,x,y)
    for cx in (-35.,35.):
        c.oval((cx,-49),4.6,4.1,'#b48a50',INK,1.0)
        c.oval((cx,-49),2.5,2.3,'#4a2f27',None)
    c.transform=None
    # Cord end passes through the eye. The attachment is on the moving disc.
    for a,b in zip(GONG_HOOKS,eyes):
        end=(b[0]+(a[0]-b[0])*.19,b[1]+(a[1]-b[1])*.19)
        _cord(c,end,b)


@lru_cache(maxsize=2)
def _stand_image(kind):
    c=Canvas(SIZE,super_scale=SUPER)
    _stand(c,kind=='gong')
    return c.image


def draw_instrument(kind, mode, row, i, n):
    c=Canvas(SIZE,super_scale=SUPER)
    p=progress(row,i,n)
    if mode in ('assembled','stand'):
        c.image.alpha_composite(_stand_image('gong' if kind=='gong' else 'bell'))
    if mode in ('assembled','instrument'):
        if kind=='gong':
            _gong(c,p)
        else:
            _bell(c,p,cerebellum=kind=='cerebellum')
    return c.finish()


def _mallet(row,i,n):
    c=Canvas(MALLET_SIZE,super_scale=SUPER)
    x,y=_grid(c.size)
    # Handle follows the held-item +X convention; padding is a separate head.
    _coat(c,[(9,21),(111,19),(118,21),(118,27),(111,29),(9,27)],
          _reflect((y-24)/4),WOOD,width=1)
    c.box((27,24),18,5.7,'#674036',INK,1,r=3)
    for xx in range(13,42,4):
        c.line([(xx,19.6),(xx+2,28.4)],'#ae7759',.8)
    c.box((96,24),5,6.8,'#ba8848',INK,1,r=1.5)
    h=(117,24)
    r=np.sqrt(((x-h[0])/17)**2+((y-h[1])/17)**2)
    light=.53+.25*np.exp(-((y-17)/10)**2)-.31*np.clip(r,0,1)+.018*np.sin(x*2.1+y*1.2)
    _coat(c,_oval(h,17,17),light,CLOTH,width=1.2)
    for dx in (-6,5):
        c.line(_curve((h[0]+dx,9),(h[0]+dx-4,17),(h[0]+dx+4,31),(h[0]+dx,39)), '#b6a084',.85)
    c.line(_oval(h,14.8,14.8,math.pi,math.tau,28),'#f7e5c7',.9)
    return c.finish()


def anchors(kind,mode,row,i,n):
    p=progress(row,i,n)
    if kind in ('bell','cerebellum'):
        a={'origin':PIVOT,'pivot':PIVOT,'foot':FOOT}
        if mode!='stand':
            if kind=='cerebellum':
                pose=brain_bell_pose(p)
                a.update(contact=pose.point((0,89)),mouth=pose.point((0,_BRAIN_MOUTH_Y)),
                         clapper=brain_clapper_pose(p).point((0,_BRAIN_CLAPPER_LENGTH)))
            else:
                pose=bell_pose(p)
                a.update(contact=pose.point((0,89)), mouth=pose.point((0,113)),
                         clapper=clapper_pose(p).point((0,88)))
        return a
    a={'origin':(104.,36.),'mount_left':GONG_HOOKS[0],'mount_right':GONG_HOOKS[1],'foot':FOOT}
    if mode!='stand':
        pose=gong_pose(p)
        a.update(contact=pose.origin,eye_left=pose.point((-35,-49)),eye_right=pose.point((35,-49)))
    return a


@dataclass(frozen=True)
class Instrument:
    size: tuple[int,int]
    rows: tuple[tuple[str,int,int],...]
    draw: Callable
    anchors: Callable
    title: str
    held: bool=False


INSTRUMENTS={}
for kind,base,stand,assembly,title,rows in (
    ('bell','suspended_bell','bell_stand','bell_with_stand','Bronze Bell',BELL_ROWS),
    ('gong','temple_gong','gong_stand','gong_with_stand','Temple Gong',GONG_ROWS),
):
    for name,mode,label in ((base,'instrument',title),(stand,'stand',title+' Stand'),(assembly,'assembled',title+' with Stand')):
        INSTRUMENTS[name]=Instrument(SIZE,STILL if mode=='stand' else rows,
                                     partial(draw_instrument,kind,mode),partial(anchors,kind,mode),label)
for name,mode,title in (('cerebellum_bell','instrument','Cerebellum Bell'),
                        ('cerebellum_bell_with_stand','assembled','Cerebellum Bell with Stand')):
    INSTRUMENTS[name]=Instrument(SIZE,BELL_ROWS,partial(draw_instrument,'cerebellum',mode),
                                 partial(anchors,'cerebellum',mode),title)
INSTRUMENTS['gong_mallet']=Instrument(MALLET_SIZE,STILL,_mallet,
    lambda *_:{'origin':(27.,24.),'grip':(27.,24.),'tip':(134.,24.),'contact':(134.,24.)},'Padded Gong Mallet',True)


def _actor(name,spec):
    return {'actor':{'character_id':f'prop_{name}','display_name':spec.title},
            'body':{'body_plan':'Prop','body_kind':'Weapon' if spec.held else 'Scenery',
                    'mass_class':'Light' if spec.held else 'Heavy',
                    'locomotion_hint':'Held' if spec.held else 'Stationary',
                    'traits':['prop','instrument']},
            'brain':{'default_preset':'stand_still'},'actions':{'default_preset':'peaceful'},
            'animation_bindings':{'default':{'animation':'idle','events':[]}},
            'sockets':{key:{'source':f'{name}.geometry','point':{'x':round(x,2),'y':round(y,2)}}
                       for key,(x,y) in spec.anchors('idle',0,1).items()},
            'tags':['prop','instrument','music']}


def render(name,out_dir:str|Path,**opts):
    del opts
    spec=INSTRUMENTS[name]
    outputs=build_sheet(target=name,rows=list(spec.rows),render_fn=spec.draw,
                        out_dir=Path(out_dir),frame_size=spec.size,auto_crop=False,trim=True,
                        row_looping={row: row == "idle" for row,_,_ in spec.rows},
                        frame_meta_fn=lambda row,i,n:hp.anchor_meta(spec.anchors(row,i,n)),
                        actor_metadata=_actor(name,spec))
    return [outputs[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]


TARGETS={name:{'render':partial(render,name),'actor_metadata':_actor(name,spec)}
         for name,spec in INSTRUMENTS.items()}
