"""Round ravioli spinning-saw hazard for the Noodle dimension.

A round, face-on ravioli with a raised filling pocket and a sharp crimped rim.
Use the idle frame for rotation from the physics system. The spin rows are
optional flipbooks for presentation only. The blade rotates as one rigid
piece, so the idle frame is sufficient for a physics-driven hazard. The
flipbooks give a preview of the rotating outline and the fast motion smear.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet, write_canonical

TARGET_NAME = "noodly_ravioli_saw"
SHEET_FILES = tuple(
    TARGET_NAME + suffix
    for suffix in (
        "_spritesheet.png",
        "_spritesheet.yaml",
        "_spritesheet.ron",
        "_actor.ron",
    )
)
FRAME_SIZE = (128, 128)
CENTER = (64.0, 64.0)
RADIUS = 50.0
TEETH = 18
SUPERSAMPLE = 2
ROWS = [
    ("idle", 1, 1000),
    ("spin", 48, 40),
    ("spin_fast", 48, 20),
]
ACTOR_METADATA = {
    "actor": {
        "character_id": "hazard_noodly_ravioli_saw",
        "display_name": "Ravioli saw",
    },
    "body": {
        "body_plan": "Prop",
        "body_kind": "Device",
        "traits": ["hazard", "prop", "wheel", "pasta", "saw"],
    },
    "sockets": {
        "axle": {
            "source": "noodly_ravioli_saw.geometry",
            "point": {"x": CENTER[0], "y": CENTER[1]},
        }
    },
    "tags": ["hazard", "noodly", "saw", "ravioli", "blade", "wheel"],
}


def _smoothstep(value: np.ndarray | float) -> np.ndarray | float:
    value = np.clip(value, 0.0, 1.0)
    return value * value * (3.0 - 2.0 * value)


def _disc_mask(distance: np.ndarray, feather: float) -> np.ndarray:
    return np.clip(0.5 - distance / max(feather, 1e-6), 0.0, 1.0)


def _gaussian(u: np.ndarray, v: np.ndarray, x: float, y: float, sx: float, sy: float) -> np.ndarray:
    return np.exp(-(((u - x) / sx) ** 2 + ((v - y) / sy) ** 2))


def _ravioli_rgba(angle: float) -> np.ndarray:
    """Render in material coordinates with light fixed in world coordinates."""
    ss = SUPERSAMPLE
    width, height = FRAME_SIZE
    yy, xx = np.mgrid[0:height*ss, 0:width*ss].astype(np.float32)
    x = ((xx + .5) / ss - CENTER[0]) / RADIUS
    y = ((yy + .5) / ss - CENTER[1]) / RADIUS
    r = np.hypot(x, y)
    u = x * math.cos(angle) + y * math.sin(angle)
    v = -x * math.sin(angle) + y * math.cos(angle)
    theta = np.arctan2(v, u)
    tooth = (theta * TEETH / math.tau) % 1.
    # Each pressed flute ends in a sharp, swept tip. All of the outline,
    # crimp and filling details rotate in the same material coordinates.
    profile = np.interp(tooth, [0., .14, .38, .70, .76, .90, 1.],
                        [0., .10, .42, 1., .69, .10, 0.])
    outer = .92 + .14*profile
    distance = r - outer
    alpha = _disc_mask(distance, 1.5/(RADIUS*ss))

    # A broad raised pocket, with a thin pressed seal and radial fork marks.
    pocket_r = .665 + .009*np.cos(5*theta+.6) + .005*np.sin(9*theta)
    q = np.clip(r/pocket_r, 0., 1.)
    dome = np.maximum(0., 1.-q*q)**.72
    crimp_zone = _smoothstep((r-.70)/.08) * _smoothstep((outer-r)/.035)
    flutes = (.5+.5*np.cos(math.tau*(tooth-.10)))**5
    # Rounded relief produces diffuse shading. No perspective projection.
    relief = .14*dome - .012*crimp_zone*flutes
    gy, gx = np.gradient(relief, 1./(RADIUS*ss))
    nx, ny = -gx, -gy
    light = (-.48*nx-.62*ny+.75)/np.sqrt(1.+nx*nx+ny*ny)
    shading = np.clip(light-.75,-.55,.22)
    seal = np.exp(-((r-pocket_r-.026)/.026)**2)
    seal_hi = np.exp(-((r-pocket_r-.063)/.017)**2)
    grain = (np.sin(151*u+43*v)*np.cos(113*v-25*u)
             +.5*np.sin(61*u-53*v)+.35*np.cos(97*u+83*v))
    mottling = np.sin(23*u+3*np.sin(18*v))*np.cos(29*v-8*u)
    texture = 2.3*grain + 2.4*mottling
    rgb = np.broadcast_to(np.array([235.,198.,123.]), (*r.shape,3)).copy()
    rgb += dome[:,:,None]*np.array([17.,24.,29.])
    rgb += shading[:,:,None]*np.array([75.,92.,99.])
    rgb += texture[:,:,None]
    rgb -= seal[:,:,None]*np.array([24.,30.,32.])
    rgb += seal_hi[:,:,None]*np.array([8.,9.,8.])
    rgb -= (crimp_zone*flutes)[:,:,None]*np.array([24.,33.,34.])
    crest = (.5+.5*np.cos(math.tau*(tooth-.25)))**6
    rgb += (crimp_zone*crest)[:,:,None]*np.array([12.,16.,17.])
    # A few irregular darker flecks under the dough and pale flour patches.
    # These make the motion of the filled center visible as well as the rim.
    for hx,hy,sx,sy in [(-.23,-.10,.035,.025),(.27,.19,.039,.026),(.08,-.33,.030,.024),(-.16,.31,.022,.018)]:
        rgb -= _gaussian(u,v,hx,hy,sx,sy)[:,:,None]*np.array([38.,38.,29.])
    for hx,hy,sx,sy in [(-.31,-.25,.13,.08),(.15,.26,.11,.07),(.31,-.14,.09,.055)]:
        rgb += _gaussian(u,v,hx,hy,sx,sy)[:,:,None]*np.array([8.,10.,12.])
    # Dark cut edge and a very shallow inner lip. Keep the silhouette crisp.
    edge = np.clip(1.+distance/.024,0.,1.)
    lip = np.exp(-((distance+.030)/.019)**2)
    rgb -= edge[:,:,None]*np.array([51.,51.,44.])
    rgb += lip[:,:,None]*np.array([9.,12.,14.])
    rgba = np.empty((*r.shape,4), dtype=np.uint8)
    rgba[:,:,:3] = np.clip(rgb,0,255).astype(np.uint8)
    rgba[:,:,3] = np.rint(alpha*255).astype(np.uint8)
    rgba[:,:,:3] *= rgba[:,:,3:4]>0
    return rgba


def frame(anim: str, idx: int = 0, count: int = 1) -> Image.Image:
    """The fast row has a short, alpha-correct angular exposure."""
    angle = 0. if anim == "idle" else math.tau*(idx % count)/count
    if anim == "spin_fast":
        # Sample a fraction of the interval. Leave the blade solid and the
        # tooth tips legible. Average premultiplied colors at the edges.
        exposure = .42 * math.tau/count
        accum = None
        for offset, weight in [(-exposure,.20),(0.,.60),(exposure,.20)]:
            sample = _ravioli_rgba(angle+offset).astype(np.float32)/255.
            sample[:,:,:3] *= sample[:,:,3:4]
            accum = sample*weight if accum is None else accum+sample*weight
        accum[:,:,:3] /= np.maximum(accum[:,:,3:4],1e-8)
        rgba = np.rint(np.clip(accum,0.,1.)*255).astype(np.uint8)
    else:
        rgba = _ravioli_rgba(angle)
    return Image.fromarray(rgba).resize(FRAME_SIZE,Image.Resampling.LANCZOS)


def _meta(*_):
    return {
        "anchors": {
            name: {"x": CENTER[0], "y": CENTER[1]}
            for name in ("origin", "center", "axle")
        }
    }


def render(out_dir: str | Path, **opts):
    del opts
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=frame,
        out_dir=Path(out_dir),
        frame_size=FRAME_SIZE,
        frame_meta_fn=_meta,
        auto_crop=False,
        trim=False,
        actor_metadata=ACTOR_METADATA,
    )
    return [
        out[k]
        for k in (
            "canonical",
            "canonical_transparent",
            "spritesheet",
            "yaml",
            "ron",
            "actor",
            "preview",
        )
    ]


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
        auto_crop=False,
    )
