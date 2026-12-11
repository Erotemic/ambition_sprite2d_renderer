"""The Gram Reaper's *physical* basis satellites, not his baked cast graph.

A cold, faceted crystal with a three-pronged cage and bright centre. Its
opaque body is a simple, attackable diamond; the outer light is not a hitbox.
All frames share a fixed pivot so the runtime energy tethers do not swim.
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "gram_reaper_basis_node"
FRAME_SIZE = (64, 64)
SUPER = 4
ROWS = [("idle", 8, 100), ("walk", 8, 100), ("hurt", 4, 75), ("death", 8, 75)]
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Basis Node"},
    "body": {"body_plan": "Amorphous", "body_kind": "Floating", "mass_class": "Light",
             "traits": ["spectral", "math", "floating"], "locomotion_hint": "Float"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "boss_part"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}


def _render_frame(animation: str, index: int, count: int) -> Image.Image:
    t = index / max(1, count-1)
    pulse = .5+.5*math.sin(index*math.tau/max(1,count))
    image = Image.new("RGBA", (64*SUPER,64*SUPER))
    glow = Image.new("RGBA", image.size)
    g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(image)
    def pt(x,y): return (round(x*SUPER),round(y*SUPER))
    def poly(points,color): d.polygon([pt(*p) for p in points],fill=color)
    def line(points,color,width): d.line([pt(*p) for p in points],fill=color,width=round(width*SUPER),joint="curve")
    def polar(angle,r): return (32+r*math.cos(angle),32+r*math.sin(angle))
    if animation == "death":
        alpha = round(255*(1-t))
        for i in range(9):
            a = i*math.tau/9
            x,y = polar(a,4+21*t)
            r = 3.4*(1-t)+.5
            poly([(x,y-r*1.8),(x+r,y),(x,y+r*1.8),(x-r,y)],(177,231,255,alpha))
        return image.resize(FRAME_SIZE,Image.Resampling.LANCZOS)
    hurt = animation == "hurt"
    g.ellipse([pt(9,9),pt(55,55)],fill=(82,183,255,round(60+30*pulse)))
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4*SUPER)))
    # Three visibly distinct supporting prongs, with gaps between them.
    for i in range(3):
        a = -math.pi/2+i*math.tau/3
        points = [polar(a-.30,18),polar(a-.17,24),polar(a+.17,24),polar(a+.30,18)]
        line(points,(22,32,67,255),5)
        line(points,(97,164,224,255),2.2)
        x,y=polar(a,23)
        poly([(x,y-2.8),(x+2.8,y),(x,y+2.8),(x-2.8,y)],(228,249,255,255))
    # Hard outer edge and angular facets: readable even without glow.
    w = 13.2; h = 18.4
    top=(32,32-h); right=(32+w,32); bottom=(32,32+h); left=(32-w,32)
    poly([top,right,bottom,left],(13,19,44,255))
    poly([(32,15.4),(43.3,32),(32,48.6),(20.7,32)],(109,199,246,255))
    poly([(32,15.4),(32,32),(20.7,32)],(214,244,255,255))
    poly([(32,15.4),(43.3,32),(32,32)],(88,157,225,255))
    poly([(20.7,32),(32,32),(32,48.6)],(72,124,203,255))
    poly([(32,32),(43.3,32),(32,48.6)],(36,74,145,255))
    r=4.8+.65*pulse
    poly([(32,32-r*1.5),(32+r,32),(32,32+r*1.5),(32-r,32)],(255,255,255,255) if hurt else (224,251,255,255))
    line([top,right,bottom,left,top],(209,237,255,255),1.1)
    if hurt:
        line([(25,22),(33,29),(29,34),(37,42)],(252,213,137,255),2)
    return image.resize(FRAME_SIZE,Image.Resampling.LANCZOS)


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
        out_dir=out_dir,frame_size=opts.get("frame_size",FRAME_SIZE),auto_crop=False,
        actor_metadata=ACTOR_METADATA,animation_key_map={name:name for name,_,_ in ROWS})
    return [outputs[k] for k in ("spritesheet","yaml","ron","actor","preview","canonical","canonical_transparent")]


TARGETS = {TARGET_NAME: {"render":render,"actor_metadata":ACTOR_METADATA}}
