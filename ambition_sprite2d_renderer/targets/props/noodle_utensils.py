"""Handheld Noodle-dimension utensils, drawn in their own coordinate space.

The fork and the two rigid tong arms are formed from continuous contours.
The colander is an orthographic rendering of a perforated hemispherical
shell: both inner and outer surfaces participate in visibility. Holes are
holes in the shell, not painted black dots. No scenery base or drop shadow.

All held poses use the existing +X convention and publish their actual
attachment points. The tongs have a fixed hinge, not a morphing silhouette.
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
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.curves import bezier_path
from ...core.draw import rgba
from . import _held_prop_common as hp

Point = tuple[float, float]
STEEL = ("#45515c", "#788a95", "#bacbd1", "#f4f7eb")
BRASS = ("#73502c", "#b78a48", "#e8bf69", "#fff0b2")
WALNUT = ("#4a3028", "#81513a", "#b98050", "#deb080")
INK = "#28323b"
CY = 32.0
FORK_SIZE = (160, 64)
COLANDER_SIZE = (132, 94)
TONG_SIZE = (160, 112)
TONG_PIVOT = (21.0, 56.0)
TONG_GRIP = (49.0, 56.0)
TONG_OPEN = math.radians(14)
TONG_CLOSED = 0.0


def _curve(a, b, c, d):
    return bezier_path((a, b, c, d), samples=18)


def _join(*segments):
    points = []
    for seg in segments:
        points.extend(seg if not points or points[-1] != seg[0] else seg[1:])
    return points


@lru_cache(maxsize=8)
def _grid(size, scale):
    yy, xx = np.mgrid[:size[1]*scale, :size[0]*scale].astype(np.float32)
    return (xx+.5)/scale, (yy+.5)/scale


def _palette(value, stops):
    rgb = np.asarray([rgba(color)[:3] for color in stops], dtype=np.float32)
    return np.stack([np.interp(np.clip(value, 0, 1), np.linspace(0, 1, len(rgb)), rgb[:, i])
                     for i in range(3)], axis=-1).astype(np.uint8)


def _coat(c: Canvas, contour, stops, value, *, outline=INK, width=1.0):
    """Paint a material field within the exact contour, in source coordinates."""
    mask = Canvas(c.size, super_scale=c.s, transform=c.transform)
    mask.poly(contour, (255, 255, 255, 255), None)
    pixels = np.empty((*value.shape, 4), dtype=np.uint8)
    pixels[..., :3] = _palette(value, stops)
    pixels[..., 3] = np.asarray(mask.image.getchannel("A"))
    c.image.alpha_composite(Image.fromarray(pixels))
    if outline:
        c.line(contour, outline, width, closed=True)


def _metal_light(y):
    """Broad reflection and a narrow highlight on a rounded metal section."""
    return np.clip(.35 + .58*np.exp(-((y+.30)/.48)**2)
                   + .22*np.exp(-((y-.76)/.12)**2) - .13*np.maximum(y, 0), 0, 1)


def _fork_contour():
    # The tine slots are open to the outside and have rounded roots. All
    # four tines belong to the same forged head, not separate overlaid rods.
    centers = (16.0, 26.7, 37.3, 48.0)
    tips = (150.0, 152.0, 152.0, 150.0)
    path = _join([(49, 27), (77, 27)],
                 _curve((77, 27), (91, 27), (96, 12.2), (111, 12.2)))
    for i, (y, tip) in enumerate(zip(centers, tips)):
        top, bottom = y-3.8, y+3.8
        path.extend([(111, top), (tip-5, top+.9)])
        path.extend(_curve((tip-5, top+.9), (tip+1, top+1.5),
                           (tip+1, bottom-1.5), (tip-5, bottom-.9))[1:])
        path.append((114, bottom))
        if i < len(centers)-1:
            next_top = centers[i+1]-3.8
            path.extend(_curve((114, bottom), (106, bottom),
                               (106, next_top), (114, next_top))[1:])
    path.extend(_curve((111, 51.8), (96, 51.8), (91, 37), (77, 37)))
    path.extend([(49, 37), (49, 27)])
    return path, centers


def draw_fork() -> Image.Image:
    c = Canvas(FORK_SIZE, super_scale=hp.SUPER)
    x, y = _grid(c.size, c.s)
    contour, centers = _fork_contour()
    nearest = np.argmin(np.abs(y[..., None]-np.array(centers)), axis=-1)
    tine_y = (y-np.asarray(centers)[nearest])/3.8
    # Neck shading blends into separate rounded tine surfaces at the slots.
    head_half = 5 + 14.8*np.clip((x-77)/34, 0, 1)
    mix = np.clip((x-104)/10, 0, 1)
    light = (1-mix)*_metal_light((y-CY)/head_half) + mix*_metal_light(tine_y)
    light += .055*np.sin((x-70)*.065)
    _coat(c, contour, STEEL, light, width=1.05)
    c.line(_curve((79, 29), (89, 28), (99, 17), (110, 15.5)), "#e7f0e9", .95)
    c.line(_curve((80, 35), (94, 35), (98, 47), (109, 48.5)), "#536672", .85)
    for center, end in zip(centers, (150,152,152,150)):
        c.line([(117,center-1.7),(end-6,center-1.5)], "#f2f7ee", .85)
    # A contoured walnut handle with metal tang, brass collar, and real rivets.
    handle = _join(_curve((8,32),(8,24),(13,22.5),(23,23.4)),
                   _curve((23,23.4),(38,25),(49,25.2),(59,25.8)),
                   [(63,27),(63,37)],
                   _curve((59,38.2),(48,38.8),(30,41),(18,40.5)),
                   _curve((18,40.5),(10,40.4),(8,37),(8,32)))
    grain = .035*np.sin(.27*x+1.6*y)+.02*np.sin(.56*x-.7*y)
    _coat(c, handle, WALNUT, _metal_light((y-CY)/9)*.88 + grain, width=1.1)
    c.line(_curve((13,26.7),(27,25.5),(43,28),(53,27.6)), "#dbad79", .9)
    c.line(_curve((14,37.2),(27,38.8),(44,35.8),(53,36.5)), "#533326", .85)
    c.line(_curve((13,33),(25,30),(31,32),(50,31)), "#8d5c3f", .65)
    collar = [(54,25.4),(63,26.1),(65,28),(65,36),(63,37.9),(54,38.6)]
    _coat(c, collar, BRASS, _metal_light((y-CY)/6.7), width=.9)
    for xx in (20,44):
        c.disk((xx,32),2.55,"#68502d",INK,.65)
        c.disk((xx-.28,31.65),1.72,"#dfba70",None)
        c.disk((xx-.8,31.1),.6,"#fff0b2",None)
    return c.finish()


# ----- Colander: analytically projected hollow metal shell -----------------

COLANDER_CENTER_X = 66.0
COLANDER_RADIUS = 35.5
COLANDER_ELEVATION = math.radians(24)
# Polar rows measured from the rim toward the pole. Angular stagger is fixed.
HOLE_ROWS = ((15,22,0.0), (31,20,.5), (47,16,0.0), (63,11,.5), (77,6,0.0))
HOLE_ANGLE = math.radians(3.3)


def _perforations(x, axial, z, radius):
    az = np.arctan2(z,x)
    lat = np.arcsin(np.clip(axial/radius,0,1))
    cos_lat = np.cos(lat)
    sin_lat = np.sin(lat)
    holes = np.zeros(x.shape, dtype=bool)
    for degrees, count, stagger in HOLE_ROWS:
        ring_lat = math.radians(degrees)
        sector = math.tau/count
        # Distance to the closest hole in this staggered azimuthal row.
        delta = (az-stagger*sector+sector/2)%sector-sector/2
        dot = sin_lat*math.sin(ring_lat) + cos_lat*math.cos(ring_lat)*np.cos(delta)
        holes |= dot > math.cos(HOLE_ANGLE)
    return holes


def _shell_pixels(c: Canvas, rim_y: float, inverted: bool):
    """Intersect four sphere surfaces, back to front, with real shell holes.

    The camera is orthographic and pitched down 24 degrees. Cutting the
    same angular perforations in the inner and outer walls lets the far
    wall show where a front hole is backed by metal; elsewhere alpha is zero.
    """
    xx, yy = _grid(c.size,c.s)
    x, y = xx-COLANDER_CENTER_X, yy-rim_y
    sine, cosine = math.sin(COLANDER_ELEVATION), math.cos(COLANDER_ELEVATION)
    sign = -1 if inverted else 1
    result = np.zeros((*x.shape,4),dtype=np.uint8)
    outer, inner = COLANDER_RADIUS, COLANDER_RADIUS-1.4
    for radius, near, is_inner in ((outer,False,False),(inner,False,True),
                                  (inner,True,True),(outer,True,False)):
        r2=x*x+y*y
        depth=np.sqrt(np.maximum(0,radius*radius-r2))*(1 if near else -1)
        axial=y*cosine-depth*sine
        z=y*sine+depth*cosine
        valid=(r2<=radius*radius)&(axial*sign>=0)
        valid &= ~_perforations(x,axial*sign,z,radius)
        # Reflected bright strip and cool lower reflection, evaluated on the
        # visible face normal. The hollow inner wall faces the opposite way.
        normal = -1 if is_inner else 1
        nx,ny,nz = normal*x/radius,normal*y/radius,normal*depth/radius
        light = .38 + .22*np.clip(-.52*nx-.70*ny+.45*nz, -1,1)
        light += .46*np.exp(-((nx+.44+.12*ny)/.20)**2)
        light += .24*np.exp(-((nx-.72)/.12)**2)
        light += .14*np.exp(-((ny+.50)/.11)**2)
        if is_inner:
            light = light*.76+.06
        result[valid,:3]=_palette(light,STEEL)[valid]
        result[valid,3]=255
    return Image.fromarray(result)


def _handle(c, side, rim_y, inverted):
    sign=-1 if inverted else 1
    cx=COLANDER_CENTER_X
    def p(x,y): return cx+side*x,rim_y+sign*y
    points=_curve(p(31,2),p(62,-1),p(62,20),p(29,17))
    c.line(points,INK,7.2)
    c.line(points,"#8d9da5",5.3)
    c.line([(x-side*.7,y-1.3) for x,y in points],"#dce6e6",1.55)


def draw_colander(inverted=False) -> Image.Image:
    c=Canvas(COLANDER_SIZE,super_scale=hp.SUPER)
    cx=COLANDER_CENTER_X
    rim_y=58.0 if inverted else 36.0
    sign=-1 if inverted else 1
    # Foot is a rolled, hollow standing ring, not a pedestal. It stays
    # attached to the bowl when it is used upside down as a helmet.
    fy=rim_y+sign*33.7
    c.oval((cx,fy+sign*3.4),14.2,4.9,"#667983",INK,1.15)
    c.oval((cx,fy+sign*3.0),11.5,3.0,"#a9bbc1",None)
    c.poly([(cx-12,fy-2),(cx+12,fy-2),(cx+13.5,fy+sign*3.0),
            (cx-13.5,fy+sign*3.0)],"#8d9fa6",None)
    c.line([(cx-10,fy+sign*4.5),(cx+9,fy+sign*4.5)],"#d9e3df",1.)
    for side in (-1,1):
        _handle(c,side,rim_y,inverted)
    # The rear and front half of the rolled rim are depth-ordered separately.
    ry=COLANDER_RADIUS*math.sin(COLANDER_ELEVATION)
    def rim_arc(a,b):
        return [(cx+COLANDER_RADIUS*math.cos(a+(b-a)*i/64),
                 rim_y+ry*math.sin(a+(b-a)*i/64)) for i in range(65)]
    def rim(pts):
        c.line(pts,INK,4.5)
        c.line(pts,"#b6c7ca",3.15)
        c.line([(x,y-1.05) for x,y in pts],"#f3f5e7",1.0)
    rim(rim_arc(math.pi,math.tau))
    c.image.alpha_composite(_shell_pixels(c,rim_y,inverted))
    # A rolled lip faces the viewer. Inverted bowl occludes the rear lip.
    rim(rim_arc(0,math.pi))
    for side in (-1,1):
        x=cx+side*31.5
        c.oval((x,rim_y+sign*7.3),2.1,2.6,"#8fa2aa",INK,.6)
        c.disk((x-.35,rim_y+sign*7.3-.55),.8,"#e8efea",None)
    return c.finish()


# ----- Articulated serving tongs -------------------------------------------


def tong_angle(row: str, i: int, n: int) -> float:
    if row=="idle": return TONG_OPEN
    if row=="closed": return TONG_CLOSED
    p=smoothstep(i/max(1,n-1))
    if row=="open": p=1-p
    if row not in {"close","open"}: raise ValueError(row)
    return TONG_OPEN+(TONG_CLOSED-TONG_OPEN)*p


def tong_transform(side: int, angle: float):
    """Rigid transform of the same upper-jaw contour about the shared hinge."""
    a=side*angle
    ca,sa=math.cos(a),math.sin(a)
    px,py=TONG_PIVOT
    # side=-1 is the upper arm; local artwork is drawn above its own axis.
    # side=+1 reflects that geometry across the local hinge axis.
    def tr(point):
        u,v=point
        v=-side*v
        return px+ca*u-sa*v,py+sa*u+ca*v
    return tr


def _tong_contour():
    # Pressed channel broadens into a scalloped serving jaw. Its inside edge
    # is the gripping face, with shallow round scallops cut out of the rim.
    shape=_join(_curve((-6,-2),(-7,-8),(0,-10),(8,-9)),
                [(76,-8.5)],_curve((76,-8.5),(87,-8.5),(89,-16.4),(100,-16.6)),
                _curve((100,-16.6),(114,-19),(128,-15.2),(128,-6.2)),
                _curve((128,-6.2),(128,-2.4),(125,-.5),(121,-.5)))
    for x in (121,114,107,100,93):
        shape.extend(_curve((x,-.5),(x-1.3,-5),(x-5.7,-5),(x-7,-.5))[1:])
    shape.extend(_curve((86,-.5),(81,-.5),(81,-.8),(75,-.8))[1:])
    shape.extend([(9,-.8),(-6,-2)])
    return shape


def _draw_tong_arm(c: Canvas, side: int, angle: float):
    tr=tong_transform(side,angle)
    arm=Canvas(c.size,super_scale=c.s,transform=tr)
    xx,yy=_grid(c.size,c.s)
    x,y=xx-TONG_PIVOT[0],yy-TONG_PIVOT[1]
    a=side*angle
    ca,sa=math.cos(a),math.sin(a)
    u=ca*x+sa*y
    v=(-sa*x+ca*y)*(-side)
    width=4.5+3.8*np.clip((u-78)/20,0,1)
    middle=-width-.6
    # The opposing arms receive different screen-space reflections, while
    # their geometry is identical and remains rigid through articulation.
    n=(v-middle)/width
    light=_metal_light(n if side==-1 else -n)
    light+=.025*np.sin(u*.13)
    _coat(arm,_tong_contour(),STEEL,light,width=1.0)
    arm.line([(12,-7.1),(73,-7.1)],"#e2edeb",.85)
    arm.line([(16,-2.3),(73,-2.3)],"#51616c",.75)
    # Recessed, dark teal grip panels with ribbed ends (no detached parts).
    grip=_join(_curve((12,-7.9),(13,-9.4),(19,-9.6),(24,-9.2)),
               [(55,-9.2)],_curve((55,-9.2),(60,-9.2),(62,-8),(62,-5.0)),
               _curve((62,-5.0),(62,-3.1),(60,-2.6),(55,-2.6)),
               [(22,-2.6)],_curve((22,-2.6),(14,-2.6),(12,-3.8),(12,-7.9)))
    _coat(arm,grip,("#233c40","#3f6c67","#72a397","#c0c8a3"),
          np.clip(.28+.57*np.exp(-((v+7.0)/2.2)**2),0,1),width=.75)
    for pos in (18,23,51,56):
        arm.line([(pos,-7.5),(pos,-4.1)],"#34514e",.8)
    # The jaw is formed with a shallow dished depression. Highlight follows
    # its curved outer lip instead of adding a painted stripe across the gap.
    arm.line(_curve((88,-10.0),(102,-15.7),(119,-16),(124,-9)),"#eef2e7",1.05)
    arm.line(_curve((94,-8.0),(104,-10.8),(118,-12),(121,-7.3)),"#6a7a83",1.15)
    arm.line(_curve((96,-7.2),(104,-5.7),(116,-6.9),(120,-6.5)),"#c9d6d7",.7)
    c.image.alpha_composite(arm.image)


def draw_tongs(angle: float) -> Image.Image:
    c=Canvas(TONG_SIZE,super_scale=hp.SUPER)
    # Same geometry rendered twice, with the fixed pin above both arms.
    _draw_tong_arm(c,1,angle)
    _draw_tong_arm(c,-1,angle)
    px,py=TONG_PIVOT
    c.disk((px,py),6.0,"#5a6b76",INK,1.05)
    c.disk((px-.2,py-.2),4.4,"#c1cccd",None)
    c.disk((px,py),2.85,"#947044",INK,.6)
    c.disk((px-.4,py-.45),2.0,"#e9c17b",None)
    c.line([(px-1.2,py+.7),(px+1.1,py-.8)],"#80623c",.65)
    return c.finish()


@dataclass(frozen=True)
class Utensil:
    size: tuple[int,int]
    rows: tuple[tuple[str,int,int],...]
    draw: Callable[[str,int,int],Image.Image]
    anchors: Callable[[str,int,int],dict[str,Point]]
    title: str


def _fork_anchors(*_):
    return {"grip":(35.,32.),"tip":(152.,32.),"butt":(8.,32.),"neck":(77.,32.)}


def _colander_anchors(row,*_):
    # Both upright and inverted poses hold the same two handle locations.
    return {"grip":(14.,47.),"off_grip":(118.,47.),"tip":(118.,47.),
            "butt":(10.,47.),"rim":(66.,58. if row=="helmet" else 36.),
            "head":(66.,58. if row=="helmet" else 36.)}


def _tong_anchors(row,i,n):
    angle=tong_angle(row,i,n)
    upper=tong_transform(-1,angle)((127.,-6.))
    lower=tong_transform(1,angle)((127.,-6.))
    return {"grip":TONG_GRIP,"pivot":TONG_PIVOT,"butt":(14.,56.),
            "tip":((upper[0]+lower[0])*.5,(upper[1]+lower[1])*.5),
            "jaw_upper":upper,"jaw_lower":lower,
            "grip_upper":tong_transform(-1,angle)((28.,-6.)),
            "grip_lower":tong_transform(1,angle)((28.,-6.))}


UTENSILS={
    "noodle_colander":Utensil(COLANDER_SIZE,(("idle",1,200),("helmet",1,200)),
                             lambda row,i,n:draw_colander(row=="helmet"),_colander_anchors,"Colander"),
    "noodle_spaghetti_fork":Utensil(FORK_SIZE,(("idle",1,200),),
                                   lambda row,i,n:draw_fork(),_fork_anchors,"Spaghetti Fork"),
    "noodle_pasta_tongs":Utensil(TONG_SIZE,(("idle",1,200),("close",7,45),("closed",1,200),("open",7,45)),
                               lambda row,i,n:draw_tongs(tong_angle(row,i,n)),_tong_anchors,"Pasta Tongs"),
}


def _actor(name,spec):
    return {"actor":{"character_id":f"prop_{name}","display_name":spec.title},
            "body":{"body_plan":"Prop","body_kind":"Weapon","mass_class":"Light",
                    "locomotion_hint":"Held","traits":["prop","utensil","held"]},
            "brain":{"default_preset":"stand_still"},"actions":{"default_preset":"peaceful"},
            "animation_bindings":{"default":{"animation":"idle","events":[]}},
            "sockets":{key:{"source":f"{name}.geometry","point":{"x":round(x,2),"y":round(y,2)}}
                       for key,(x,y) in spec.anchors("idle",0,1).items()},
            "tags":["prop","utensil","noodle"]}


def render(name, out_dir: str|Path, **opts):
    del opts
    spec=UTENSILS[name]
    outputs=build_sheet(target=name,rows=list(spec.rows),render_fn=spec.draw,
                        out_dir=Path(out_dir),frame_size=spec.size,auto_crop=False,trim=True,
                        frame_meta_fn=lambda row,i,n:hp.anchor_meta(spec.anchors(row,i,n)),
                        actor_metadata=_actor(name,spec))
    return [outputs[k] for k in ("canonical","canonical_transparent","spritesheet","yaml","ron","actor","preview")]


TARGETS={name:{"render":partial(render,name),"actor_metadata":_actor(name,spec)}
         for name,spec in UTENSILS.items()}
