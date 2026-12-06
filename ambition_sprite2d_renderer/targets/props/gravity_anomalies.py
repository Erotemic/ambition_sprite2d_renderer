"""Hardware and field cues for gravity and force anomalies.

GravityZone already draws its simulation-owned moving rectangle and direction
band. Its direction colors are copied here only for matching *authored* signs
and collectors, not for a second zone renderer. Force field art is optional
scenery for a uniform acceleration region; the radial field is a future look,
not an implementation of central attraction or repulsion.

Fixed machinery and looping, deforming field overlays are ordinary prop sheets.
The separate components can be positioned by the simulation when integrated.
No detached drop shadows or baked movement of the physical assembly.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import math

from PIL import Image

from ...authoring.common_draw import Canvas, mix_color
from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import bezier
from .orbital_station import HULL, HULL_DARK, HULL_LIGHT, STEEL, STEEL_DARK, STEEL_LIGHT, INK, SCREEN

# Match ambition_render/rendering/gravity_visuals.rs zone_hue.
GRAVITY_COLOR = {'up': (158, 102, 242), 'down': (76, 204, 204),
                 'left': (250, 168, 61), 'right': (117, 224, 92)}
FORCE_COLOR = {'tractor': (104, 211, 240), 'repulsor': (255, 167, 83)}
BRASS = (182, 125, 56)
BRASS_LIGHT = (239, 199, 124)
COPPER = (169, 94, 59)
COPPER_LIGHT = (234, 157, 105)
CREAM = (244, 250, 246)
PLATE_SIZE = (128, 48)
SIGN_SIZE = (48, 48)
EMITTER_SIZE = (84, 100)
FIELD_SIZE = (192, 100)
CORE_SIZE = (88, 88)
RADIAL_SIZE = (192, 192)
N = 12
MS = 85
# Canonical orientation is right; rotations preserve an authored logical frame.
TURNS = {'right': 0, 'up': 1, 'left': 2, 'down': 3}
DIR = {'right': (1, 0), 'up': (0, -1), 'left': (-1, 0), 'down': (0, 1)}
OPPOSITE = {'right': 'left', 'left': 'right', 'up': 'down', 'down': 'up'}


def rotated(image, source, destination):
    turns = (TURNS[destination] - TURNS[source]) % 4
    return image if not turns else image.transpose((Image.Transpose.ROTATE_90,
                         Image.Transpose.ROTATE_180, Image.Transpose.ROTATE_270)[turns-1])


def polygon_arrow(center, direction, length, width):
    """An unmistakable arrow, with a shaft and tapered head, in local space."""
    x,y = center; dx,dy = direction
    def at(u,v): return x+dx*u-dy*v, y+dy*u+dx*v
    return [at(-length/2,-width*.20), at(length*.04,-width*.20),
            at(length*.04,-width/2), at(length/2,0),
            at(length*.04,width/2), at(length*.04,width*.20),
            at(-length/2,width*.20)]


def arrow(c, center, direction, length, width, color, edge=None):
    c.poly(polygon_arrow(center,direction,length,width), color, edge, .8)


def plate(c, center, rx, ry, fill=STEEL, *, radius=3):
    """Recessed industrial face, dark edge, brushed upper bevel."""
    x,y = center
    c.box(center,rx,ry,STEEL_DARK,INK,1.2,r=radius)
    c.box(center,rx-1.5,ry-1.5,fill,None,r=max(1,radius-1))
    c.line([(x-rx+radius,y-ry+2),(x+rx-radius,y-ry+2)],STEEL_LIGHT,1.0)
    c.line([(x-rx+radius,y+ry-2),(x+rx-radius,y+ry-2)],STEEL_DARK,1.4)


def jewel(c, center, r, color, active=True):
    x,y=center
    c.disk(center,r+1,INK,None)
    c.disk(center,r,color if active else mix_color(color,INK,.72),None)
    if active:
        c.oval((x-.5,y-.65),r*.50,r*.38,mix_color(color,CREAM,.7),None)


def arrow_display(c, center, direction, color, active=True, size=1.):
    x,y=center
    c.box(center,16*size,12*size,SCREEN,INK,1.,r=3*size)
    c.line([(x-12*size,y-9*size),(x+12*size,y-9*size)],STEEL_LIGHT,.8)
    arrow(c,center,direction,19*size,13*size,color if active else mix_color(color,SCREEN,.72))


def collector(direction, active):
    # The field is ABOVE the down-facing collector; gravity falls TOWARD it.
    color=GRAVITY_COLOR[direction]; c=Canvas(PLATE_SIZE,3)
    c.box((64,38),61,7,HULL_DARK,INK,1.2,r=2)
    for x in (11,117): c.bolt((x,38),3,HULL_LIGHT)
    # Sloped ends and inset central control panel.
    outline=[(4,16),(11,9),(117,9),(124,16),(124,34),(114,41),(14,41),(4,34)]
    c.poly(outline,STEEL_DARK,INK,1.4)
    c.poly([(7,17),(14,12),(114,12),(121,17),(121,32),(112,37),(16,37),(7,32)],HULL,None)
    c.line([(12,13),(116,13)],HULL_LIGHT,1.5)
    for x in (19,37,91,109):
        # Copper-wound iron pole shoes and flush ceramic terminals.
        plate(c,(x,24),8,12,STEEL,radius=2)
        for y in (18,22,26,30):
            c.box((x,y),6.5,1.5,COPPER,INK,.45,r=.6)
            c.line([(x-5.7,y-.7),(x+5.7,y-.7)],COPPER_LIGHT,.75)
        c.box((x,9),8.5,4.5,HULL_LIGHT,INK,.85,r=1.5)
        c.box((x,7.5),5.5,1.8,color if active else HULL_DARK,None,r=.7)
    arrow_display(c,(64,24),DIR['down'],color,active,1.)
    for x in (46,82): jewel(c,(x,34),1.6,color,active)
    c.line([(13,39),(115,39)],STEEL_LIGHT,1.)
    return rotated(c.finish(),'down',direction)


def sign(direction):
    # A direction marker independently placeable at an entrance, not a volume.
    c=Canvas(SIGN_SIZE,3); color=GRAVITY_COLOR[direction]
    c.box((24,24),20.5,20.5,STEEL_DARK,INK,1.2,r=5)
    c.box((24,24),17.5,17.5,HULL,INK,.8,r=3)
    c.box((24,24),14.5,14.5,SCREEN,INK,.8,r=2)
    for x in (9,39):
        for y in (9,39): c.bolt((x,y),1.6,HULL_LIGHT)
    # Border and arrow carry redundant direction information.
    c.line([(13,12),(35,12)],mix_color(color,CREAM,.40),.9)
    c.line([(12,35),(36,35)],color,1.)
    arrow(c,(24,24),DIR[direction],23,18,color)
    return c.finish()


def force_emitter(mode, direction, active):
    # A side-mounted electromagnet with two pole shoes facing the field.
    c=Canvas(EMITTER_SIZE,3); color=FORCE_COLOR[mode]
    c.box((11,50),7,44,HULL_DARK,INK,1.2,r=3)
    for y in (15,85): c.bolt((11,y),3,HULL_LIGHT)
    for y in (27,73):
        c.tube((15,y),(35,y),7,STEEL,STEEL_LIGHT,STEEL_DARK,INK)
    body=[(23,24),(37,15),(59,15),(70,27),(70,73),(59,85),(37,85),(23,76)]
    c.poly(body,STEEL_DARK,INK,1.3)
    c.poly([(26,25),(39,18),(57,18),(66,29),(66,71),(57,82),(39,82),(26,74)],HULL,None)
    # Large copper winding around a solid ferrite core. Fixed geometry.
    for y in (24,76):
        c.box((46,y),17,6,STEEL_DARK,INK,.9,r=2)
        for x in range(34,60,5):
            c.box((x,y),2.1,5.5,COPPER,INK,.55,r=.8)
            c.line([(x-1,y-4),(x-1,y+3)],COPPER_LIGHT,.85)
    # The two prongs are substantial and connect to the core; no aperture.
    for y in (17,83):
        c.poly([(57,y-7),(74,y-7),(80,y-2),(80,y+8),(63,y+8),(57,y+4)],STEEL,INK,1.2)
        c.line([(59,y-5),(73,y-5),(77,y-1)],STEEL_LIGHT,1.2)
        c.box((77,y+2),4.3,4.6,color if active else HULL_DARK,INK,.8,r=1.2)
    c.box((45,50),17,16,STEEL_DARK,INK,1,r=3)
    c.box((45,50),14,13,SCREEN,None,r=2)
    arrow(c,(45,50),DIR['left' if mode=='tractor' else 'right'],23,15,
          color if active else mix_color(color,SCREEN,.73))
    for x in (30,60): jewel(c,(x,65),1.7,color,active)
    for x in (31,59): c.bolt((x,35),1.8,HULL_LIGHT)
    return rotated(c.finish(),'right',direction)


def force_field(mode, direction, frame):
    """Open, translucent force ribbons with longitudinal, not radial, motion."""
    c=Effect(FIELD_SIZE,2); t=frame/N; color=FORCE_COLOR[mode]
    sense=-1 if mode=='tractor' else 1
    w,h=FIELD_SIZE
    # Field lines broaden from the pole shoes then run parallel. They are
    # visual cues, not promises that the force is stronger on those curves.
    for j in range(7):
        v=(j-3)/3
        line=bezier((3,50+v*33),(43,50+v*45),(121,50+v*43),(w-4,50+v*43),n=42)
        c.line(line,color,2.5,.09)
        c.line(line,color,.7,.29 if j%2==0 else .19)
        for k in range(3):
            u=(k/3+sense*t*2/3+j*.041)%1
            a=math.sin(math.pi*u)**.8
            x=8+(w-16)*u; y=50+v*(33+10*min(1.,u*3))
            c.line([(x-sense*9,y),(x,y)],color,3,.17*a)
            c.poly(polygon_arrow((x,y),(sense,0),13,8),color,.83*a)
            c.line([(x-sense*2,y),(x+sense*3,y)],CREAM,.75,.80*a)
    # Distinct bracket corners, indicating the optional authored region.
    for x,dx in ((2,1),(w-2,-1)):
        for y,dy in ((2,1),(h-2,-1)):
            c.line([(x+dx*11,y),(x,y),(x,y+dy*9)],color,1.2,.65)
    return rotated(c.finish(),'right',direction)


def radial_core(mode):
    c=Canvas(CORE_SIZE,3); color=FORCE_COLOR[mode]; x=y=44
    c.disk((x,y),32,STEEL_DARK,INK,1.4)
    # Eight facets and mounting tabs hold a solid spherical mass, avoiding a
    # gateway silhouette. No empty portal-shaped interior.
    for j in range(8):
        a=j*math.tau/8
        def at(r,v): return x+r*math.cos(a)-v*math.sin(a),y+r*math.sin(a)+v*math.cos(a)
        c.poly([at(24,-6),at(34,-9),at(40,-5),at(40,5),at(34,9),at(24,6)],STEEL,INK,1.2)
        c.line([at(34,-6),at(38,-3),at(38,3)],STEEL_LIGHT,.9)
        c.poly([at(30,-3),at(36,-3),at(36,3),at(30,3)],color,INK,.7)
    c.disk((x,y),27,HULL_DARK,INK,1.1)
    c.disk((x,y),24,STEEL,INK,1.)
    c.oval((x-4,y-6),18,15,HULL,None)
    c.oval((x-7,y-8),12,8,HULL_LIGHT,None)
    c.line([(25,51),(32,61),(44,64),(56,61),(62,53)],STEEL_DARK,1.4)
    c.disk((44,44),12,SCREEN,INK,.9)
    for j in range(4):
        a=j*math.pi/2; sign=1 if mode=='repulsor' else -1
        dx,dy=math.cos(a),math.sin(a)
        arrow(c,(44+6*dx,44+6*dy),(sign*dx,sign*dy),8,5,color)
    jewel(c,(44,44),2,color)
    return c.finish()


def radial_field(mode, frame):
    c=Effect(RADIAL_SIZE,2); color=FORCE_COLOR[mode]; t=frame/N
    x=y=RADIAL_SIZE[0]/2; center=(x,y); sense=-1 if mode=='tractor' else 1
    # Fixed radial lanes with traveling wavefronts. Only arrows/rings are drawn;
    # there is no implied solid or damaging disc inside the radius.
    for j in range(12):
        a=math.tau*j/12; dx,dy=math.cos(a),math.sin(a)
        def at(r): return x+dx*r,y+dy*r
        c.line([at(39),at(89)],color,.8,.22)
        for k in range(2):
            u=(k/2+sense*t/2+(j%3)*.047)%1
            r=41+46*u; opacity=math.sin(math.pi*u)**.65
            c.poly(polygon_arrow(at(r),(sense*dx,sense*dy),11,8),color,.9*opacity)
            c.line([at(r-sense*10),at(r-sense*5)],color,1.4,.58*opacity)
    for k in range(3):
        u=(k/3+sense*t/3)%1
        r=44+44*u; opacity=math.sin(math.pi*u)**.7
        c.ring(center,r,1.8,color,.46*opacity,count=8,phase=0)
    # Faint outer design radius. Not a live collision boundary.
    c.ring(center,91,.8,color,.36,count=12,phase=0)
    return c.finish()


@lru_cache(maxsize=256)
def part_image(family,mode,part,direction='right',i=0):
    if family=='gravity':
        return sign(direction) if part=='sign' else collector(direction,part=='plate')
    if family=='force':
        return force_field(mode,direction,i%N) if part=='field' else force_emitter(mode,direction,part=='emitter')
    return radial_field(mode,i%N) if part=='field' else radial_core(mode)


def target(family,mode,part,direction='right'):
    name=(f'gravity_{direction}_{part}' if family=='gravity' else
          f'gravity_force_{mode}_{direction}_{part}' if family=='force' else
          f'gravity_radial_{mode}_{part}')
    def frame(anim,i,n): return part_image(family,mode,part,direction,i if part=='field' else 0)
    w,h=frame('idle',0,1).size
    rows=[('idle',N,MS)] if part=='field' else [('idle',1,1000)]
    tags=['prop','gravity_anomaly',family,'field_appearance' if part=='field' else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':name.replace('_',' ').title()},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def anchors(*_):
        points={'center':{'x':w/2,'y':h/2}}
        if family=='force':
            # Emitter's facing edge, field's near edge. Native frames join at
            # these points; the pole shoes sit 4 px inside the emitter frame.
            d=direction if part!='field' else OPPOSITE[direction]
            dx,dy=DIR[d]; points['port']={'x':w*(1+dx)/2,'y':h*(1+dy)/2}
        elif family=='gravity' and part!='sign':
            dx,dy=DIR[OPPOSITE[direction]]
            points['field_edge']={'x':w*(1+dx)/2,'y':h*(1+dy)/2}
        return {'anchors':points}
    def render(out_dir,**_):
        Path(out_dir).mkdir(parents=True,exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=(w,h),frame_meta_fn=anchors,auto_crop=False,trim=False,actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=(w,h),auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(
    [target('gravity','',p,d) for d in DIR for p in ('plate','off','sign')]
    + [target('force',m,p,d) for m in FORCE_COLOR for d in DIR for p in ('emitter','off','field')]
    + [target('radial',m,p) for m in FORCE_COLOR for p in ('core','field')])
