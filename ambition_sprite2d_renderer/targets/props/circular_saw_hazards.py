"""Axle-centred circular saw looks for authored damage volumes.

All are face-on rotors with the same outer envelope and no baked mount. The
idle loop is presentation-only: existing PropVisual animation plays it without
introducing another damage or motion rule. A future physical rotor can sample
frame zero and rotate about the same axle instead. The styles differ in actual
cutting geometry, face construction and material, not just tint.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ...authoring.sheet_build import build_sheet, write_canonical
from ._character_vfx_common import Canvas

FRAME_SIZE = (128, 128)
CENTER = (64., 64.)
RADIUS = 61.
# Each revolution is sampled more finely than half a tooth pitch, preventing
# the repeated cutting tips from appearing to spin backwards at native speed.
ROWS = [("idle", 48, 30)]
RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Saw:
    teeth: int
    root: float
    profile: str
    ink: RGB
    face: RGB
    shade: RGB
    edge: RGB
    accent: RGB
    detail: str


STYLES = {
    "circular_saw_steel": Saw(20, .83, "hook", (33, 38, 45), (139, 153, 165), (68, 84, 98), (235, 244, 247), (76, 105, 126), "steel"),
    "circular_saw_fantasy": Saw(12, .75, "hook", (43, 30, 28), (114, 109, 105), (63, 50, 46), (225, 216, 191), (159, 110, 56), "forged"),
    "circular_saw_western": Saw(16, .80, "hook", (48, 30, 24), (149, 111, 82), (84, 55, 45), (229, 219, 192), (201, 151, 78), "sawmill"),
    "circular_saw_authority": Saw(22, .86, "fine", (33, 34, 42), (154, 164, 175), (61, 68, 80), (245, 246, 240), (241, 181, 47), "authority"),
    "circular_saw_automaton": Saw(16, .82, "fine", (34, 27, 53), (125, 115, 157), (57, 48, 85), (229, 219, 252), (255, 114, 68), "circuit"),
    "circular_saw_science": Saw(18, .85, "facet", (28, 48, 65), (100, 160, 183), (48, 88, 115), (225, 253, 255), (72, 231, 238), "lab"),
    "circular_saw_math": Saw(12, .76, "facet", (30, 35, 74), (79, 120, 194), (40, 63, 130), (221, 249, 255), (124, 210, 255), "polygon"),
    # The saw of Smash's sawmill stage, in the steel and the amber of its drift platform.
    "smash_saw": Saw(16, .80, "hook", (40, 40, 58), (150, 154, 178), (86, 90, 114), (238, 240, 250), (255, 186, 72), "steel"),
    "circular_saw_void": Saw(10, .70, "hook", (10, 10, 12), (31, 31, 34), (6, 6, 8), (240, 240, 240), (178, 178, 178), "void"),
}


def rgba(rgb, alpha=255):
    return (*rgb, alpha)


def mix(a, b, t):
    return tuple(round(x + (y-x)*t) for x,y in zip(a,b))


def point(r, a):
    return CENTER[0] + RADIUS*r*math.cos(a), CENTER[1] + RADIUS*r*math.sin(a)


def path(coords, a=0.):
    """Polar paths in units of the outer radius."""
    return [point(r, a+t) for r,t in coords]


def ring(c, r, color, width=1.):
    c.ellipse(CENTER, RADIUS*r, outline=rgba(color), width=width)


def bolt(c, r, a, s, radius=2.25):
    p = point(r,a)
    c.ellipse(p,radius,fill=rgba(s.ink))
    c.ellipse((p[0]-.25,p[1]-.35),radius*.71,fill=rgba(s.accent))
    c.line([(p[0]-.65,p[1]+.65),(p[0]+.65,p[1]-.65)],rgba(s.shade),.8)


def slot(c, r, a, s, length=.38):
    pts = path([(r,a0) for a0 in np.linspace(-length/2,length/2,14)], a)
    c.line(pts,rgba(s.edge,160),3.7)
    c.line(pts,rgba(s.ink),2.65)


def sector(c, r0, r1, start, end, color):
    pts = [point(r1,a) for a in np.linspace(start,end,12)]
    pts += [point(r0,a) for a in np.linspace(end,start,12)]
    c.polygon(pts,rgba(color))


def tooth(s):
    """Leading cutting face, relieved back, and a deep chip-clearance gullet.

    Coordinates are (fraction of tooth pitch, radial fraction). The short
    face near the tip, long relieved back and narrow tip distinguish a saw
    blade from a gear even when the face detail disappears at game scale.
    """
    b = s.root
    if s.profile == "fine":
        return [(-.5,b),(-.32,b),(-.10,b+.035),(.16,1.),(.26,.99),(.23,b+.045),(.39,b),(.5,b)]
    if s.profile == "facet":
        return [(-.5,b),(-.36,b),(-.17,b+.065),(.10,1.),(.23,.968),(.23,b+.045),(.39,b),(.5,b)]
    return [(-.5,b),(-.29,b+.014),(-.08,b+.055),(.20,1.),(.28,.985),(.19,b+.10),(.32,b+.018),(.5,b)]


@lru_cache(maxsize=16)
def plate(s: Saw, supersample: int):
    """Broad face-on material shading, fixed in room light while teeth spin."""
    w,h = FRAME_SIZE
    yy,xx = np.mgrid[:h*supersample,:w*supersample].astype(np.float32)
    x = ((xx+.5)/supersample-CENTER[0])/RADIUS
    y = ((yy+.5)/supersample-CENTER[1])/RADIUS
    r = np.hypot(x,y)
    limit = s.root-.025
    light = np.clip(.52-.28*x-.39*y+.13*np.cos(18*r+2*x),0,1)
    if s.detail in {"forged", "sawmill"}:
        light += .065*np.sin(47*x+21*y)*np.sin(31*y-13*x) + .047*np.cos(59*r+6*x)
    elif s.detail != "void":
        light += .025*np.sin(315*r) + .022*np.sin(97*r+6*y)
    rgb = np.array(s.shade)[None,None,:]+np.clip(light,0,1)[:,:,None]*(np.array(s.face)-np.array(s.shade))[None,None,:]
    lip = np.clip((r-(limit-.055))/.055,0,1)*np.clip(.4-.65*x-.8*y,0,1)
    rgb += lip[:,:,None]*(np.array(s.edge)-np.array(s.face))[None,None,:]*.72
    out = np.empty((*r.shape,4),dtype=np.uint8)
    out[:,:,:3] = np.clip(rgb,0,255)
    out[:,:,3] = np.rint(255*np.clip(.5+(limit-r)*RADIUS*supersample,0,1)).astype(np.uint8)
    return Image.fromarray(out,"RGBA")


def detail(c, s, a):
    d = s.detail
    if d in {"steel","sawmill","forged"}:
        n = 5 if d == "steel" else 4 if d == "sawmill" else 6
        for j in range(n):
            t=a+j*math.tau/n
            if d != "forged":
                slot(c,s.root-.16,t,s,.37 if d=="steel" else .49)
            else:
                # Forged reinforcement plates instead of laser-cut slots.
                c.polygon(path([(.24,-.11),(.53,-.18),(.64,0),(.53,.18),(.24,.11)],t),rgba(s.face),rgba(s.ink),.8)
            bolt(c,.32 if d=="steel" else .37,t,s,2.3 if d=="steel" else 3.)
        ring(c,s.root-.10,s.shade,1.1)
        ring(c,.44,mix(s.face,s.edge,.38),.9)
        if d == "sawmill":
            ring(c,.28,s.accent,2.2)
    elif d == "authority":
        # Recessed hazard-yellow collar with black slanted blocks.
        ring(c,.61,s.ink,2.2)
        for j in range(16):
            t=a+j*math.tau/16
            c.polygon([point(.43,t),point(.60,t+.11),point(.60,t+.25),point(.43,t+.14)],rgba(s.accent))
        ring(c,.42,s.ink,1.5)
        ring(c,.62,s.edge,.8)
        for j in range(4):
            bolt(c,.32,a+j*math.tau/4,s,2.8)
    elif d == "circuit":
        for j in range(6):
            t=a+j*math.tau/6
            pts=path([(.24,0),(.41,0),(.47,.16),(.62,.16),(.67,.06)],t)
            c.line(pts,rgba(s.ink),4.)
            c.line(pts,rgba(s.accent),1.65)
            p=point(.67,t+.06)
            c.ellipse(p,2.5,fill=rgba(s.ink)); c.ellipse(p,1.3,fill=rgba(s.edge))
            sector(c,.51,.58,t-.22,t-.07,s.face)
        ring(c,.70,s.shade,1.8)
    elif d == "lab":
        ring(c,.62,s.ink,2.6)
        for j in range(6):
            t=a+j*math.tau/6
            sector(c,.55,.62,t+.08,t+.72,s.accent)
            c.polygon(path([(.27,0),(.43,-.10),(.48,0),(.43,.10)],t),rgba(s.edge),rgba(s.shade),.8)
        ring(c,.68,s.edge,.95)
        ring(c,.35,s.shade,1.4)
    elif d == "polygon":
        for j in range(6):
            t=a+j*math.tau/6
            c.polygon(path([(.21,0),(.60,-math.pi/6),(.60,math.pi/6)],t),rgba(mix(s.face,s.edge,.14 if j%2==0 else .37)),rgba(s.ink),1.2)
            c.line(path([(.60,-math.pi/6),(.60,math.pi/6)],t),rgba(s.edge),1.3)
            p=point(.60,t-math.pi/6)
            c.ellipse(p,1.7,fill=rgba(s.edge))
        ring(c,.68,s.accent,.9)
    elif d == "void":
        # White slivers inside a negative-space rotor, never a coloured aura.
        ring(c,.61,(90,90,90),.8)
        for j in range(5):
            t=a+j*math.tau/5
            c.polygon(path([(.20,-.13),(.48,-.30),(.59,-.04),(.46,-.17),(.30,.05)],t),rgba(s.edge))
        ring(c,.29,(152,152,152),.8)


def draw_saw(s: Saw, angle: float) -> Image.Image:
    c = Canvas(FRAME_SIZE, supersample=3)
    pitch = math.tau/s.teeth
    profile = tooth(s)
    def tooth_points(a, scale=1.):
        return [point(r*scale,a+t*pitch) for t,r in profile]
    # A continuous plate, rather than disconnected individual cutting teeth.
    silhouette = [p for j in range(s.teeth) for p in tooth_points(angle+j*pitch)]
    c.polygon(silhouette,rgba(s.ink))
    for j in range(s.teeth):
        a = angle+j*pitch
        lit = .5-.28*math.cos(a)-.29*math.sin(a)
        material = mix(s.face,s.edge,.27+.43*lit)
        c.polygon(tooth_points(a,.982),rgba(material))
        tip_t,tip_r=profile[3]
        # Bright hard cutting insert and a darker relief facet: the motion
        # direction remains legible even on a dark room background.
        p1=point(s.root+.026,a+profile[2][0]*pitch)
        p2=point(tip_r*.975,a+tip_t*pitch)
        p3=point(profile[4][1]*.975,a+profile[4][0]*pitch)
        p4=point(s.root+.06,a+profile[5][0]*pitch)
        c.polygon([p1,p2,p3,p4],rgba(mix(s.edge,s.face,.17 if s.detail!="void" else 0.)))
        c.line([p3,p4],rgba(s.shade),1.05)
    c.image.alpha_composite(plate(s,c.super))
    ring(c,s.root-.038,s.ink,.85)
    detail(c,s,angle)
    # Arbor collar. Use actual transparent bore, not a painted black hole.
    collar=.20 if s.detail in {"forged","sawmill","authority"} else .175
    c.ellipse(CENTER,RADIUS*collar,fill=rgba(s.ink))
    c.ellipse(CENTER,RADIUS*(collar-.025),fill=rgba(s.accent if s.detail in {"forged","sawmill","authority"} else s.face))
    c.arc(CENTER,RADIUS*(collar-.035),RADIUS*(collar-.035),194,288,rgba(s.edge),1.5)
    c.ellipse(CENTER,RADIUS*.075,fill=rgba(s.ink))
    cx,cy=CENTER; hole=RADIUS*.057; ss=c.super
    ImageDraw.Draw(c.image).ellipse(tuple(round(v*ss) for v in (cx-hole,cy-hole,cx+hole,cy+hole)),fill=(0,0,0,0))
    return c.image.resize(FRAME_SIZE,Image.Resampling.LANCZOS)


def _target(name, s):
    family=name.removeprefix("circular_saw_")
    tags=["prop","hazard","circular_saw",family]
    metadata={
        "actor":{"character_id":f"prop_{name}","display_name":f"{family.title()} circular saw"},
        "body":{"body_plan":"Prop","body_kind":"Device","traits":tags},
        "sockets":{"axle":{"source":f"{name}.geometry","point":{"x":CENTER[0],"y":CENTER[1]}}},
        "tags":tags,
    }
    def frame(_anim,i,n):
        return draw_saw(s,math.tau*i/n)
    def meta(*_):
        return {"anchors":{key:{"x":CENTER[0],"y":CENTER[1]} for key in ("origin","center","axle")}}
    def render(out_dir: str | Path, **_):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        out=build_sheet(target=name,rows=ROWS,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=FRAME_SIZE,frame_meta_fn=meta,auto_crop=False,trim=False,
                        actor_metadata=metadata,row_looping={"idle":True})
        return [out[k] for k in ("canonical","canonical_transparent","spritesheet","yaml","ron","actor","preview")]
    def canonical(out_dir: str | Path, **_):
        return write_canonical(name,ROWS,frame,Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False)
    return {"render":render,"render_canonical":canonical,"actor_metadata":metadata}


TARGETS={name:_target(name,s) for name,s in STYLES.items()}

# Scene Composer previews reuse the same axle-centred publication painter.
SCENE_ASSETS = {name: {"size": FRAME_SIZE, "idle_frames": ROWS[0][1],
                       "frame_ms": ROWS[0][2]} for name in STYLES}


def source_frame(target, row, index, density=1):
    if row != "idle" or not 0 <= index < ROWS[0][1] or density not in (1, 2, 3):
        raise ValueError("Unsupported circular-saw preview frame")
    image = draw_saw(STYLES[target], math.tau * index / ROWS[0][1])
    if density != 1:
        image = image.resize(tuple(v * density for v in FRAME_SIZE), Image.Resampling.LANCZOS)
    return image, FRAME_SIZE
