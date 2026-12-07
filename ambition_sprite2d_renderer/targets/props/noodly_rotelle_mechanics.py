"""Extruded wagon-wheel pasta and illustrative pulley assemblies.

The six spokes, outer rim and bored central hub are one piece of pasta.
The openings are actual transparent pixels, not dark painted recesses.
The standalone wheels have no baked mounting hardware and share a fixed
axle origin. Pulley rows are decorative loops; gameplay-driven rotation
can instead use the independently published noodly_rotelle_wheel prop.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ._character_vfx_common import (
    Canvas, make_spec, publish_canonical, publish_catalog, sheet_files,
)

TARGET_NAME = "noodly_rotelle_mechanics"
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (176, 176)
CENTER = (88., 88.)
ROWS = [
    ("rotelle_wheel_small_spin", 36, 55),
    ("rotelle_wheel_large_spin", 36, 55),
    ("rotelle_pulley_spin", 36, 55),
    ("rotelle_double_pulley_spin", 36, 55),
]
# Decoded on demand, not at boot: no move or room names these rows yet.
FX = {"cue_family": "dimension_noodle", "residency": "OwnedByCharacter", "fade": "InItsFrames"}

INK = (75, 45, 28, 255)
WOOD_DARK = (91, 54, 31, 255)
WOOD = (149, 94, 48, 255)
WOOD_HI = (204, 150, 84, 255)
BRONZE = (155, 112, 63, 255)
BRONZE_HI = (231, 194, 131, 255)
ROPE_DARK = (68, 54, 33, 255)
ROPE = (146, 117, 65, 255)
ROPE_HI = (211, 181, 115, 255)


def _smooth_min(a, b, k):
    h = np.maximum(k-np.abs(a-b), 0.)/k
    return np.minimum(a,b)-h*h*k*.25


def _distance(x, y, angle):
    """Signed distance (negative inside) in units of wheel outer radius.

    A gently rounded extrusion, not a toothed gear. Smooth unions give each
    spoke a tiny fillet where it meets the annular rim and hub.
    """
    r = np.hypot(x,y)
    theta = np.arctan2(y,x)-angle
    # Subtle die marks. The outer tread stays essentially circular.
    # Fine longitudinal die fluting, rather than coarse gear teeth. The
    # corrugation is less than half a percent of the nominal radius.
    outer = 1. + .002*np.cos(6*theta) + .003*np.cos(36*theta)
    rim = np.maximum(r-outer, .793-r)
    hub = r-.235
    shape = _smooth_min(rim,hub,.025)
    for j in range(6):
        a = angle + j*math.tau/6
        u = x*math.cos(a)+y*math.sin(a)
        v = -x*math.sin(a)+y*math.cos(a)
        # Each web is a straight extruded spoke with a rounded end, slightly
        # thickened toward the hub. The ends overlap the rim and hub.
        t = np.clip(u,.19,.84)
        width = .075 + .009*(1.-np.clip((t-.19)/.65,0.,1.))
        spoke = np.hypot(u-t,v)-width
        shape = _smooth_min(shape,spoke,.032)
    return np.maximum(shape,.105-r)


def draw_rotelle(c: Canvas, center, radius, angle=0.):
    """Almost orthographic cut-face view of an extruded semolina wheel.

    All six windows and the bore are cut through the entire extrusion.
    A shallow lower-right lip suggests depth without tilting or turning the
    circular wheel into an ellipse. Die fluting is attached to the material,
    while lighting stays fixed for the decorative spin rows.
    """
    ss = c.super
    cx,cy = center
    half = math.ceil((radius+3)*ss)
    ix,iy = round(cx*ss),round(cy*ss)
    yy,xx = np.mgrid[-half:half+1,-half:half+1].astype(np.float32)
    x,y = xx/(radius*ss),yy/(radius*ss)
    # Keep the face centred on the axle and reserve a narrow lip within the
    # intended rolling envelope. No perspective or elliptical projection.
    face_scale = .982
    dx,dy = .011,.022
    def distance(a,b):
        return _distance(a/face_scale,b/face_scale,angle)*face_scale
    d = distance(x,y)
    # Union of cross sections through the short visible extrusion. The holes
    # remain transparent instead of being painted with a recess colour.
    rear = distance(x-dx,y-dy)
    mid = distance(x-dx*.5,y-dy*.5)
    wall = np.minimum(np.minimum(d,rear),mid)
    u = x*math.cos(angle)+y*math.sin(angle)
    v = -x*math.sin(angle)+y*math.cos(angle)
    theta = np.arctan2(v,u)
    r = np.hypot(x,y)/face_scale
    # Broad matte diffuse light and a very small rounded cut edge. The face
    # is pale straw semolina, not polished wood or a metallic bevel.
    edge = np.clip(-d/.035,0.,1.)
    height = edge*edge*(3.-2.*edge)
    gy,gx = np.gradient(height,1./(radius*ss))
    nx,ny = -.021*gx,-.021*gy
    illumination = (-.44*nx-.61*ny+.78)/np.sqrt(1.+nx*nx+ny*ny)
    shade = np.clip((illumination-.78)*.65,-.37,.22)
    grain = (.50*np.sin(149*u+53*v)*np.cos(113*v-21*u)
             +.31*np.sin(57*u-49*v)+.19*np.cos(97*u+81*v))
    # Subtle, irregular floury cut-face mottling, fixed in material space.
    mottling = np.sin(24*u+5*np.sin(17*v))*np.cos(31*v-8*u)
    texture = 3.7*grain+2.1*mottling
    base = np.array([242.,210.,143.],dtype=np.float32)
    rgb = base[None,None,:]+shade[:,:,None]*np.array([66.,80.,79.])+texture[:,:,None]
    # The fluted die leaves fine longitudinal grooves in the outer wall.
    # Carry a small trace of those grooves onto the rounded face edge so
    # they survive downsampling; they never turn into teeth or broad spokes.
    groove = .5+.5*np.cos(36*theta)
    rim_edge = np.clip((r-.895)/.075,0.,1.)
    flute = rim_edge*(groove**3-.38)
    rgb -= flute[:,:,None]*np.array([22.,30.,32.])
    # The adjacent shoulder is a tiny diffuse highlight, not a shiny bevel.
    shoulder = rim_edge*(.5+.5*np.cos(36*theta+.96))**5
    rgb += shoulder[:,:,None]*np.array([4.,7.,8.])
    rgb -= np.clip(1.+d/.012,0.,1.)[:,:,None]*np.array([9.,13.,15.])
    # Sidewall is slightly warmer than the cut face, not a thick brown ring.
    # Its flutes stay on the wheel even as it spins.
    side_r = np.hypot(x-dx,y-dy)/face_scale
    side_theta = np.arctan2(y-dy,x-dx)-angle
    side_flute = (.5+.5*np.cos(36*side_theta))**2
    side_flute *= np.clip((side_r-.90)/.085,0.,1.)
    side_rgb = np.array([218.,179.,109.])[None,None,:] - side_flute[:,:,None]*np.array([25.,32.,30.])
    side_rgb += (3.*grain)[:,:,None]
    def layer(colors, field):
        alpha = np.clip(.5-field*radius*ss,0.,1.)
        pixels = np.empty((*field.shape,4),dtype=np.uint8)
        pixels[:,:,:3] = np.clip(colors,0,255).astype(np.uint8)
        pixels[:,:,3] = np.rint(alpha*255).astype(np.uint8)
        return Image.fromarray(pixels)
    # Keep the two layers local; no shadow, no opaque backing or axle pin.
    art = layer(side_rgb,wall)
    art.alpha_composite(layer(rgb,d))
    c.image.alpha_composite(art,(ix-half,iy-half))


def _point(center,r,a):
    return center[0]+r*math.cos(a),center[1]+r*math.sin(a)


def _rope(c, points, p, radius, *, closed=False):
    """A continuous rounded cord; surface markings never leave the path."""
    if closed:
        points = points + [points[0]]
    c.line(points,ROPE_DARK,5.4)
    c.line(points,ROPE,3.9)
    c.line([(x-.45,y-.65) for x,y in points],ROPE_HI,1.1)
    # Arclength sampling of the same path, so the moving braid remains on
    # the cord even at the curved return and at the loop seam.
    segments = [math.dist(a,b) for a,b in zip(points,points[1:])]
    length = sum(segments)
    count = max(1,round(length/6.))
    step = length/count
    # One full revolution moves about one wheel circumference; round to
    # an integral number of braid repeats to close the decorative loop.
    advance = round(math.tau*radius/step)
    for j in range(count):
        d = (j+p*advance)%count*step
        if not closed and (d<2 or d>length-2):
            continue
        for i,s in enumerate(segments):
            if d <= s and s>0:
                a,b = points[i:i+2]
                t=d/s
                x,y=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
                nx,ny=-(b[1]-a[1])/s,(b[0]-a[0])/s
                c.line([(x-1.25*nx,y-1.25*ny),(x+1.25*nx,y+1.25*ny)],ROPE_HI,.85)
                break
            d -= s


def _mount(c,center,top):
    """A narrow wooden hanger behind the wheel, not a solid backing disc."""
    x,y = center
    c.polygon([(x-6,top),(x+6,top),(x+5,y),(x-5,y)],WOOD,INK,1.2)
    c.line([(x-3,top+1),(x-2.5,y)],WOOD_HI,1.4)
    c.rect((x-15,top-4,x+15,top+4),WOOD,INK,1.2)
    c.line([(x-13,top-2),(x+13,top-2)],WOOD_HI,1.1)
    for dx in (-10,10):
        c.ellipse((x+dx,top),1.6,fill=BRONZE,outline=INK,width=.6)


def _pin(c,center,r):
    c.ellipse(center,r*.13,fill=WOOD_DARK,outline=INK,width=1.)
    c.ellipse(center,r*.095,fill=BRONZE,outline=INK,width=.6)
    c.ellipse((center[0]-.7,center[1]-.8),r*.037,fill=BRONZE_HI)


def _small(c,p):
    draw_rotelle(c,CENTER,38.,math.tau*(p%1.))


def _large(c,p):
    draw_rotelle(c,CENTER,58.,math.tau*(p%1.))


def _single(c,p):
    center,r = CENTER,35.
    x,y=center
    _mount(c,center,15.)
    rr=r+1.2
    # A single cord passes up one side, around the upper half of the wheel,
    # and down the other. Both straight runs are tangent to the round rim.
    pts = [(x-rr,158.)]+[_point(center,rr,math.pi+i*math.pi/48) for i in range(49)]+[(x+rr,158.)]
    _rope(c,pts,p,rr)
    draw_rotelle(c,center,r,math.tau*(p%1.))
    _pin(c,center,r)


def _double(c,p):
    a,b=(48.,88.),(128.,88.)
    r=30.; rr=r+1.2
    for center in (a,b):
        _mount(c,center,22.)
    # Open belt around two nonintersecting wheels. Tangents are straight,
    # return arcs are concentric, and the backing stays transparent.
    pts = [_point(b,rr,-math.pi/2+i*math.pi/48) for i in range(49)]
    pts += [_point(a,rr,math.pi/2+i*math.pi/48) for i in range(49)]
    _rope(c,pts,p,rr,closed=True)
    for center in (a,b):
        draw_rotelle(c,center,r,math.tau*(p%1.))
        _pin(c,center,r)


DRAWERS = dict(zip((name for name,_,_ in ROWS),(_small,_large,_single,_double)))
SPECS = {
    name: make_spec("rotelle", intent, loop=True, placement="source",
                    extra_anchor="axle", attachment="follow_source", size=size,
                    relationship="sustain")
    for (name,_,_), intent, size in zip(ROWS,(
        "Small unmounted dry wagon-wheel pasta; rotate about its bore.",
        "Large unmounted dry wagon-wheel pasta; rotate about its bore.",
        "Decorative single mounted pulley with a continuous cord.",
        "Decorative pair of pulleys with one closed belt; origin is the midpoint.",
    ),(76,116,144,160))
}
# The double assembly has a midpoint origin, not a physical axle. The separate
# wheel prop is the reusable part for physics-driven mechanisms.
SPECS[ROWS[-1][0]]["extra_anchor"] = "assembly_center"
ORIGINS = {name:CENTER for name,_,_ in ROWS}


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(fx=FX,target_name=TARGET_NAME,
        display_name="Noodly rotelle mechanics",character_context_id="dimension_noodle",
        rows=ROWS,drawers=DRAWERS,specs=SPECS,origins=ORIGINS,out_dir=out_dir,
        frame_size=FRAME_SIZE,whole_frames=True)


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,
        specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE)
