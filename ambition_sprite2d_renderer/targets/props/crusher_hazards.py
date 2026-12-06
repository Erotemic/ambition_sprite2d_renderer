"""Modular press hazards: art for the EXISTING translating DamageVolume.

Each family is two static props. The guide frame is scenery behind the
moving head; the head alone is the DamageVolume look. The room's authored
path, not a flipbook clock, drives the motion. No transparent stroke area is
included in the head's hurtbox, and no independently animated piston can drift
out of sync. A rail-mounted carriage hides its drive behind the guide channels.
See the authoring recipe shipped with the overlay for placement dimensions.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import random

from PIL import Image

from ...authoring.sheet_build import build_sheet, write_canonical
from ._character_vfx_common import Canvas

HEAD_SIZE = (128, 48)
FRAME_SIZE = (160, 192)
# Local coordinates in the DOWN-facing guide frame. The 128 x 48 head is
# centered horizontally; it travels from flush beneath the crosshead to flush
# with the bottom of the guide. Transform these together for sideways presses.
REST = (80, 80)
EXTENDED = (80, 168)
ROWS = [("idle", 1, 1000)]

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Finish:
    ink: RGB
    dark: RGB
    mid: RGB
    light: RGB
    edge: RGB
    accent: RGB
    accent_dark: RGB
    label: str


STYLES = {
    "steel": Finish((30,36,44), (60,73,86), (110,128,143), (170,186,194), (223,233,233), (235,177,55), (115,77,25), "Steel guide press"),
    "stone": Finish((48,40,36), (86,77,70), (134,123,109), (177,162,141), (224,211,183), (155,107,56), (82,51,35), "Dungeon stone crusher"),
    "ore": Finish((46,29,24), (93,58,38), (147,102,65), (194,147,96), (240,204,149), (187,138,72), (92,59,32), "Western ore stamp"),
    "rail": Finish((31,40,39), (47,69,65), (77,118,104), (137,164,141), (214,228,202), (216,112,56), (118,52,38), "Railway workshop press"),
    "authority": Finish((29,35,45), (58,68,83), (118,132,145), (186,195,201), (243,245,232), (243,190,47), (133,94,22), "Authority security compactor"),
    "automaton": Finish((33,27,52), (66,56,93), (107,96,145), (159,148,193), (225,216,245), (117,229,243), (35,107,133), "Automaton cell press"),
    "stamp": Finish((57,30,30), (110,43,41), (168,65,54), (220,115,85), (251,205,161), (239,218,176), (140,112,81), "Business approval stamp"),
    "stapler": Finish((39,29,45), (89,38,57), (155,62,83), (218,109,122), (255,198,189), (190,199,206), (79,88,102), "Business stapler press"),
}


def rgba(c, alpha=255):
    return (*c, alpha)


def mix(a, b, t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def poly(c, pts, fill, outline=None, width=1.3):
    c.polygon(pts, rgba(fill), rgba(outline) if outline else None, width)


def rect(c, box, fill, outline=None, width=1.3):
    c.rect(box, rgba(fill), rgba(outline) if outline else None, width)


def line(c, pts, fill, width=1.):
    c.line(pts, rgba(fill), width)


def clipped_box(x0,y0,x1,y1,k):
    return [(x0+k,y0),(x1-k,y0),(x1,y0+k),(x1,y1-k),
            (x1-k,y1),(x0+k,y1),(x0,y1-k),(x0,y0+k)]


def block(c, b, p, *, k=3., bevel=3., color=None):
    """Flat orthographic face with a machined rim, not an isometric cube."""
    x0,y0,x1,y1=b
    face=p.mid if color is None else color
    poly(c,clipped_box(*b,k),p.dark,p.ink,1.6)
    d=bevel
    poly(c,clipped_box(x0+d,y0+d,x1-d,y1-d,max(0,k-d*.6)),face)
    poly(c,[(x0+k,y0+1),(x1-k,y0+1),(x1-d,y0+d),(x0+d,y0+d),
            (x0+d,y1-d),(x0+1,y1-k),(x0+1,y0+k)],mix(face,p.light,.74))
    line(c,[(x0+k,y1-1),(x1-k,y1-1),(x1-1,y1-k),(x1-1,y0+k)],p.ink,1.0)


def bolt(c,x,y,p,r=2.3,slot=True):
    c.ellipse((x,y),r,fill=rgba(p.ink))
    c.ellipse((x-.2,y-.25),r-.65,fill=rgba(p.light))
    if slot:
        line(c,[(x-r*.50,y+r*.48),(x+r*.48,y-r*.48)],p.dark,.85)
    else:
        c.ellipse((x-.55,y-.6),.6,fill=rgba(p.edge))


def plate(c,b,p,color=None):
    x0,y0,x1,y1=b
    rect(c,b,p.ink)
    rect(c,(x0+1.5,y0+1.5,x1-1.5,y1-1.5),color or p.dark)
    line(c,[(x0+2,y0+2),(x1-2,y0+2)],p.light,.65)


def stripes(c,b,p,*,step=14):
    """Bounded warning tape, black diagonal stripes in a flat yellow panel."""
    x0,y0,x1,y1=b
    rect(c,b,p.ink)
    x0+=1; y0+=1; x1-=1; y1-=1
    rect(c,(x0,y0,x1,y1),p.accent)
    h=y1-y0
    for x in range(math.floor(x0-h), math.ceil(x1+h), step):
        # Clip the diagonals analytically to the tape rectangle.
        pts=[(x,y1),(x+step*.48,y1),(x+step*.48+h,y0),(x+h,y0)]
        for bound, keep in [(x0,lambda v,b:v>=b),(x1,lambda v,b:v<=b)]:
            out=[]
            for a,z in zip(pts,pts[1:]+pts[:1]):
                ia,iz=keep(a[0],bound),keep(z[0],bound)
                if ia: out.append(a)
                if ia!=iz:
                    t=(bound-a[0])/(z[0]-a[0]); out.append((bound,a[1]+t*(z[1]-a[1])))
            pts=out
            if not pts: break
        if len(pts)>=3: poly(c,pts,p.ink)
    line(c,[(x0,y0),(x1,y0)],mix(p.accent,p.edge,.35),.65)


def stonework(c,b,p,seed,rows=2):
    x0,y0,x1,y1=b
    rng=random.Random(seed)
    rh=(y1-y0)/rows
    for j in range(rows):
        y=y0+j*rh
        x=x0
        while x<x1-.1:
            w=min(rng.uniform(19,35),x1-x)
            if x1-(x+w)<8: w=x1-x
            color=mix(p.mid,p.light,rng.uniform(.06,.57))
            poly(c,[(x+1,y+1),(x+w-1,y+1),(x+w-1,y+rh-1),(x+1,y+rh-1)],color)
            line(c,[(x+2,y+rh-1.7),(x+w-1.8,y+rh-1.7)],p.dark,1.2)
            line(c,[(x+2,y+2),(x+w-2,y+2)],mix(color,p.edge,.38),.8)
            if w>14:
                xx=x+rng.uniform(5,w-6); yy=y+rng.uniform(4,rh-3)
                line(c,[(xx-2,yy),(xx+1,yy-.7),(xx+3,yy+.2)],mix(color,p.dark,.40),.7)
            x+=w


def woodgrain(c,b,p,seed):
    x0,y0,x1,y1=b; rng=random.Random(seed)
    for j in range(8):
        y=y0+(j+.6)*(y1-y0)/8
        pts=[(x0+(x1-x0)*t/9,y+math.sin(t*.68+j*1.31)*.75) for t in range(10)]
        line(c,pts,mix(p.mid,p.dark,rng.uniform(.27,.58)),.6)


def scratches(c,b,p,seed,count=9):
    x0,y0,x1,y1=b; rng=random.Random(seed)
    for _ in range(count):
        x=rng.uniform(x0,x1-4); y=rng.uniform(y0,y1-2)
        line(c,[(x,y),(min(x1,x+rng.uniform(2,7)),y-1)],mix(p.mid,p.light,.45),.65)


def lamp(c,x,y,p):
    c.ellipse((x,y),5.2,fill=rgba(p.ink))
    c.ellipse((x,y),3.7,fill=rgba(p.accent_dark))
    c.ellipse((x-.35,y-.4),2.5,fill=rgba(p.accent))
    c.ellipse((x-1,y-1),.9,fill=rgba(p.edge))


def guide(c,p,theme,x):
    # These are stationary channels, not exposed piston rods. Their inboard
    # bearing edges overlap the moving head by 4 px in the nominal assembly.
    if theme=="stone":
        block(c,(x-8,43,x+8,190),p,k=2,bevel=2)
        stonework(c,(x-5,49,x+5,184),p,f"guide-{x}",rows=9)
        for y in (55,115,182):
            block(c,(x-9,y-4,x+9,y+4),p,k=1,bevel=1.6,color=p.accent_dark)
    else:
        block(c,(x-7,43,x+7,190),p,k=2,bevel=2,color=p.dark)
        rect(c,(x-3,48,x+3,185),p.ink)
        rect(c,(x-2,48,x+.5,185),p.light)
        line(c,[(x+1.8,49),(x+1.8,184)],p.mid,1)
        for y in range(58,185,12):
            line(c,[(x+2,y),(x+5,y)],p.ink,1.4)
        for y in (51,183):
            block(c,(x-8,y-5,x+8,y+5),p,k=2,bevel=1.4)
            bolt(c,x,y,p,2.0)


def housing(theme):
    p=STYLES[theme]; c=Canvas(FRAME_SIZE,3)
    for x in (12,148): guide(c,p,theme,x)
    # Wide crosshead / ceiling attachment, with feet for each guide rail.
    block(c,(3,3,157,18),p,k=3,bevel=2)
    block(c,(5,14,155,56),p,k=4,bevel=3)
    if theme=="stone":
        stonework(c,(9,19,151,49),p,"stone-crosshead",rows=2)
        # Iron reinforcing bands wrapped round individual stone courses.
        for x in (19,141):
            block(c,(x-6,9,x+6,56),p,k=1,bevel=2,color=p.accent_dark)
            for y in (22,46): bolt(c,x,y,p,2.5,False)
        poly(c,[(70,22),(80,17),(90,22),(87,37),(80,43),(73,37)],p.dark,p.ink)
        line(c,[(80,23),(80,36),(86,30)],p.edge,1.5)
    elif theme=="ore":
        block(c,(9,16,151,47),p,k=2,bevel=2,color=p.mid)
        woodgrain(c,(14,20,146,43),p,"ore")
        for x in (17,143):
            block(c,(x-5,12,x+5,56),p,k=1,bevel=2,color=p.dark)
            for y in (21,45): bolt(c,x,y,p,2.5,False)
        for x in (44,116):
            c.ellipse((x,32),12,fill=rgba(p.ink)); c.ellipse((x,32),10,fill=rgba(p.accent))
            c.ellipse((x,32),7,fill=rgba(p.dark))
            for a in range(0,360,90):
                t=math.radians(a); line(c,[(x,32),(x+8*math.cos(t),32+8*math.sin(t))],p.light,2.5)
            bolt(c,x,32,p,3.)
        plate(c,(60,24,100,40),p,p.dark); c.pixel_text((80,32),"ORE",rgba(p.edge),scale=1.5)
    elif theme=="rail":
        # Green enamel cabinet, copper fluid lines and analogue pressure dial.
        for x in (25,135):
            plate(c,(x-12,21,x+12,46),p,p.dark)
            for y in range(24,44,5): line(c,[(x-9,y),(x+9,y)],p.mid,2)
        block(c,(45,18,115,49),p,k=3,bevel=2,color=p.mid)
        for x in (52,108):
            line(c,[(x,28),(x,12),(x+(10 if x<80 else -10),12)],p.ink,6)
            line(c,[(x,28),(x,12),(x+(10 if x<80 else -10),12)],p.accent,3)
        c.ellipse((80,33),13,fill=rgba(p.ink)); c.ellipse((80,33),10.5,fill=rgba(p.edge))
        for a in range(200,341,35):
            t=math.radians(a); line(c,[(80+7*math.cos(t),33+7*math.sin(t)),(80+9*math.cos(t),33+9*math.sin(t))],p.dark,1)
        line(c,[(80,33),(85,27)],p.accent_dark,1.7); bolt(c,80,33,p,1.5)
    elif theme=="automaton":
        plate(c,(12,21,148,47),p,p.ink)
        # A row of state cells and copper traces; square modules emphasize
        # the automaton manufacturing vocabulary instead of generic stripes.
        pattern=(1,0,1,1,0,1,0,0,1)
        for j,on in enumerate(pattern):
            x=20+15*j
            rect(c,(x-5,25,x+5,35),p.accent_dark if on else p.dark,p.mid,.7)
            if on: rect(c,(x-3,27,x+3,33),p.accent)
            line(c,[(x,36),(x,42),(x+4,42)],p.accent_dark,1)
        for x in (16,144): bolt(c,x,17,p,2)
    elif theme in {"stamp","stapler"}:
        color=p.accent if theme=="stamp" else p.dark
        plate(c,(34,21,126,47),p,color)
        c.pixel_text((80,34),"FORMS" if theme=="stamp" else "STAPLES",rgba(p.dark if theme=="stamp" else p.edge),scale=1.65)
        for x in (18,142):
            block(c,(x-7,21,x+7,47),p,k=3,bevel=2,color=p.dark)
            bolt(c,x,27,p,2.2); bolt(c,x,41,p,2.2)
    elif theme=="authority":
        # Armored modular security drive. White ceramic covers, black
        # louvers and a protected central warning indicator.
        for x in (38,122):
            block(c,(x-26,17,x+26,45),p,k=5,bevel=2.4,color=p.light)
            plate(c,(x-14,23,x+14,39),p,p.dark)
            for dx in (-8,0,8): line(c,[(x+dx,26),(x+dx,36)],p.mid,2.8)
            bolt(c,x-20,29,p,1.8); bolt(c,x+20,34,p,1.8)
        block(c,(67,18,93,45),p,k=4,bevel=2,color=p.dark)
        lamp(c,80,31,p)
        stripes(c,(7,47,153,55),p,step=14)
    else:
        # Steel hydraulic equipment: bolted cylinder bank,
        # pressure hoses tucked into the crosshead and an inset hazard strip.
        for x in (42,118):
            block(c,(x-18,19,x+18,47),p,k=5,bevel=2.4,color=p.dark)
            for j,t in enumerate((.15,.38,.65,.88)):
                xx=x-14+28*t; line(c,[(xx,24),(xx,42)],mix(p.mid,p.edge,.20+j*.09),2)
            bolt(c,x-12,23,p,1.8); bolt(c,x+12,43,p,1.8)
        plate(c,(64,21,96,46),p,p.dark)
        lamp(c,80,31,p)
        line(c,[(72,40),(88,40)],p.light,1.4)
        for x in (13,147): bolt(c,x,34,p,3.)
    return c.image.resize(FRAME_SIZE,Image.Resampling.LANCZOS)


def head(theme):
    p=STYLES[theme]; c=Canvas((132,52),3)
    # 1 px silhouette margin; the head nearly fills its authored damage box.
    # Broad lower contact face, no teeth separated by large invisible gaps.
    if theme=="stone":
        pts=[(1,7),(7,1),(120,1),(127,7),(127,43),(122,47),
             (89,46),(65,47),(36,46),(5,47),(1,41)]
        poly(c,pts,p.dark,p.ink,1.7)
        stonework(c,(5,6,123,38),p,"stone-head",2)
        for x in (21,107):
            block(c,(x-5,2,x+5,40),p,k=1,bevel=1.8,color=p.accent_dark)
            bolt(c,x,13,p,2.5); bolt(c,x,31,p,2.5)
        line(c,[(6,41),(29,40),(46,43),(68,40),(92,42),(123,40)],p.light,2)
        line(c,[(6,45),(122,45)],p.ink,2)
    elif theme=="stamp":
        block(c,(1,1,127,40),p,k=6,bevel=3)
        # Fat rubber stamp block, off-white engraved face, inked contact pad.
        plate(c,(8,9,120,32),p,p.accent)
        c.pixel_text((64,20.5),"APPROVED",rgba(p.dark),scale=2.8)
        for x in (5,123): bolt(c,x,20,p,1.7)
        rect(c,(1,37,127,46),p.ink)
        rect(c,(3,39,125,44),p.dark)
        line(c,[(4,40),(124,40)],p.mid,1.2)
        line(c,[(3,45),(125,45)],p.ink,1.6)
    elif theme=="stapler":
        # Face-on stapler magazine: rounded enamel upper case and loaded
        # rectangular staple cassette. Continuous steel lower jaw.
        poly(c,[(2,9),(8,2),(108,2),(123,9),(127,15),(127,34),(1,34),(1,15)],p.dark,p.ink,1.7)
        poly(c,[(5,12),(12,5),(107,5),(120,12),(122,19),(5,19)],p.mid)
        line(c,[(12,5),(106,5),(119,12)],p.light,2)
        plate(c,(10,19,117,34),p,p.ink)
        for x in range(15,113,8):
            line(c,[(x,30),(x,23),(x+5,23),(x+5,30)],p.accent,1.7)
        block(c,(1,34,127,47),p,k=1,bevel=2,color=p.accent_dark)
        line(c,[(3,37),(125,37)],p.accent,1.5)
        line(c,[(3,45),(125,45)],p.ink,1.6)
    else:
        block(c,(2,1,126,39),p,k=5,bevel=3)
        # Replaceable shoe / full-width strike face. Its bottom is the
        # intended crushing edge; the whole head is a contact-damage volume.
        block(c,(1,36,127,47),p,k=1.8,bevel=2,color=p.dark)
        line(c,[(3,38),(125,38)],p.light,1.65)
        if theme=="ore":
            for x in (22,64,106):
                block(c,(x-15,7,x+15,35),p,k=2,bevel=3,color=p.dark)
                line(c,[(x-10,12),(x-10,29)],p.light,2)
                bolt(c,x,21,p,3,False)
            for x in (43,85): line(c,[(x,37),(x,46)],p.ink,1.5)
            scratches(c,(6,39,122,45),p,"ore-shoe",8)
        elif theme=="rail":
            block(c,(16,7,112,32),p,k=3,bevel=2,color=p.dark)
            for x in range(23,107,9):
                line(c,[(x,12),(x,28)],p.mid,2.2)
            for x in (8,120): bolt(c,x,20,p,3)
            plate(c,(44,13,84,27),p,p.mid)
            c.pixel_text((64,20),"PRESS",rgba(p.edge),scale=1.3)
        elif theme=="automaton":
            plate(c,(9,8,119,32),p,p.ink)
            for i in range(11):
                for j in range(2):
                    x=15+i*9.8; y=13+j*11
                    on=(i+j*3)%5 in (0,1)
                    rect(c,(x-3,y-3,x+3,y+3),p.accent if on else p.dark,p.mid,.55)
            for x in (5,123): bolt(c,x,20,p,1.6)
            for x in range(10,125,16):
                rect(c,(x-2,41,x+2,44),p.accent_dark)
        elif theme=="authority":
            stripes(c,(9,8,119,33),p,step=20)
            # Central machine serial plate in front of the caution field.
            plate(c,(47,12,81,29),p,p.dark)
            c.pixel_text((64,20),"GA",rgba(p.edge),scale=2)
            for x in (5,123): bolt(c,x,20,p,1.7)
        else:
            plate(c,(8,8,120,33),p,p.dark)
            for x in (17,111):
                bolt(c,x,14,p,2.3); bolt(c,x,27,p,2.3)
            stripes(c,(27,12,101,28),p,step=14)
            scratches(c,(5,39,123,45),p,"steel-shoe",9)
    # Keep the thick outline and antialiasing entirely inside the logical
    # damage rectangle, rather than cutting off a flat lower edge.
    img=Image.new("RGBA",HEAD_SIZE)
    art=c.image.crop((0,0,129*c.super,49*c.super)).resize((126,46),Image.Resampling.LANCZOS)
    img.alpha_composite(art,(1,1))
    return img


# Hazards themselves have no authored rotation, so publish the sideways steel
# jaws explicitly. Opposing left/right guides form a twin-jaw compactor.
ORIENTATIONS = {"down": None, "right": Image.Transpose.ROTATE_90,
                "left": Image.Transpose.ROTATE_270}


def part_image(theme, part, direction="down"):
    img = head(theme) if part=="head" else housing(theme)
    rotate=ORIENTATIONS[direction]
    return img if rotate is None else img.transpose(rotate)


def target(theme,part,direction):
    suffix="" if direction=="down" else "_"+direction
    name=f"crusher_{theme}{suffix}_{part}"
    base=HEAD_SIZE if part=="head" else FRAME_SIZE
    size=base if direction=="down" else base[::-1]
    center=(size[0]/2,size[1]/2)
    tags=["prop","crusher",theme,"hazard" if part=="head" else "scenery"]
    metadata={"actor":{"character_id":f"prop_{name}","display_name":f"{STYLES[theme].label} {part} ({direction})"},
              "body":{"body_plan":"Prop","body_kind":"Device","traits":tags},"tags":tags}
    def frame(*_): return part_image(theme,part,direction)
    def meta(*_): return {"anchors":{"origin":{"x":center[0],"y":center[1]},"center":{"x":center[0],"y":center[1]}}}
    def render(out_dir: str|Path,**_):
        out=build_sheet(target=name,rows=ROWS,render_fn=frame,out_dir=Path(out_dir),frame_size=size,
                        frame_meta_fn=meta,auto_crop=False,trim=False,actor_metadata=metadata)
        return [out[k] for k in ("canonical","canonical_transparent","spritesheet","yaml","ron","actor","preview")]
    def canonical(out_dir: str|Path,**_):
        return write_canonical(name,ROWS,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{"render":render,"render_canonical":canonical,"actor_metadata":metadata}


TARGETS=dict(target(theme,part,direction)
             for theme in STYLES
             for direction in (("down","left","right") if theme=="steel" else ("down",))
             for part in ("head","housing"))
