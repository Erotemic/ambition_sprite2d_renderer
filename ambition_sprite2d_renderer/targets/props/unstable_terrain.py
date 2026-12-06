"""Crumbling ledges and detachable ceiling hazards.

The existing breakable system owns support, timing and debris motion. Each
ledge is assembled from the exact same material pieces published in its
trimmed `fracture` row. Stand warnings have separate artwork for future state
binding; they never run as an autonomous animation. Ceiling roots and falling
heads share the attached pose, not a baked fall. All art is face-on.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import math

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ._town_kit import Canvas, scale
from .fantasy_country_props import rock_surface, stone_face, crack, lichen, polygon, line, oval


@dataclass(frozen=True)
class Material:
    base: tuple[int, int, int]
    ink: tuple[int, int, int]
    light: tuple[int, int, int]
    dark: tuple[int, int, int]
    profile: str


MATERIALS = {
    'limestone': Material((151, 140, 112), (62, 57, 49), (208, 194, 154), (101, 92, 75), 'stone'),
    'sandstone': Material((176, 121, 79), (79, 48, 35), (231, 170, 112), (127, 76, 51), 'stone'),
    'basalt': Material((83, 91, 104), (32, 37, 46), (139, 148, 157), (49, 54, 66), 'stone'),
    'ice': Material((104, 179, 200), (37, 82, 109), (211, 247, 246), (65, 124, 165), 'crystal'),
    'timber': Material((144, 96, 58), (64, 41, 34), (210, 151, 89), (100, 63, 43), 'wood'),
    'pasta': Material((222, 167, 74), (117, 72, 33), (255, 222, 137), (174, 109, 43), 'ceramic'),
}

LEDGE_SIZE = (164, 44)
HEAD_SIZE = (84, 124)
ROOT_SIZE = (100, 34)
ATTACHED_SIZE = (100, 142)
ROCK_SIZE = (84, 72)
# The head begins inside the root's mouth. Both images retain their full frame.
HEAD_OFFSET = (8, 18)
LEDGES = ('limestone', 'sandstone', 'ice', 'timber', 'pasta')
HANGING = ('limestone', 'basalt', 'ice')
ROCKS = ('limestone', 'sandstone', 'basalt')


def canvas(tag, size):
    return Canvas(tag, *size, ppu=1)


def clip_poly(c, points, color, clip, alpha=1.):
    c.put(c.mask(lambda p: p.poly(points)) * clip, color, alpha)


def clip_line(c, points, color, width, clip, alpha=1.):
    c.put(c.mask(lambda p: p.line(points, width)) * clip, color, alpha)


def composite(size, pieces):
    result = Image.new('RGBA', size)
    for im, pos in pieces:
        result.alpha_composite(im, pos)
    return result


def paint_ledge_piece(kind, pts, index, warning=False):
    """A continuous top face with material-specific stratification and grain."""
    mat = MATERIALS[kind]
    c = canvas(('ledge', kind, index), LEDGE_SIZE)
    m = stone_face(c, pts, mat.base, 'bevel', bevel=1.35, wear=False)
    rng = c.rand('grain')
    w, h = LEDGE_SIZE
    # Draw long horizontal features across the full source chart, clipped to
    # the exact fragment. No detached shadows or ornament above the walk face.
    if kind in ('limestone', 'sandstone'):
        for i, y in enumerate((11, 19, 28, 34)):
            path = [(x, y + 1.3 * math.sin(x*.073 + i*.9)) for x in range(-4, w+8, 8)]
            clip_line(c, path, mat.dark, 1.4 if i%2 else 2.4, m, .85)
            clip_line(c, [(x, y+1.7) for x,y in path], mat.light, .75, m, .66)
        if kind == 'limestone':
            for x,y in ((18,16),(58,31),(102,14),(144,27)):
                lichen(c,x,y,4.4,m,('lichen',x))
        else:
            for x in range(4, w, 13):
                y = 20 + 3*math.sin(x*.13)
                clip_line(c, [(x,y),(x+9,y-2)],mat.light,.65,m,.6)
    elif kind == 'ice':
        for i in range(7):
            x = 8 + 26*i
            clip_poly(c, [(x,4),(x+19,6),(x+7,39),(x-7,33)], mat.light, m, .42)
            clip_poly(c, [(x+19,6),(x+28,28),(x+7,39)], mat.dark, m, .48)
            clip_line(c, [(x+2,10),(x-1,20),(x+2,26)],mat.light,1.1,m,.9)
        for x,y in ((22,20),(71,15),(113,26),(146,12)):
            c.put(c.mask(lambda p:p.ellipse(x,y,1.8,3.2))*m,mat.light,.65)
    elif kind == 'timber':
        for y in (13,25,33):
            clip_line(c,[(3,y),(w-3,y)],mat.ink,1.65,m,.95)
            clip_line(c,[(3,y+1.7),(w-3,y+1.7)],mat.light,.9,m,.8)
        for i in range(14):
            x,y=rng.uniform(0,w),rng.uniform(8,38)
            path=[(x+t,y+1.2*math.sin(t*.15+i)) for t in range(0,33,4)]
            clip_line(c,path,mat.dark,.7,m,.72)
        for x in (12,50,86,123,151):
            for y in (9,29):
                c.put(c.mask(lambda p:p.ellipse(x,y,1.65,1.65))*m,(59,61,61))
                c.put(c.mask(lambda p:p.line([(x-.6,y-.7),(x+.6,y-.7)],.6))*m,(181,181,161))
    else:  # Dry lasagna: layered ridges and crimped edges, no metal hardware.
        for y in (9,18,27,35):
            wave=[(x,y+1.6*math.cos(x*math.tau/12)) for x in range(0,w+3,2)]
            clip_line(c,wave,mat.dark,2.5,m,.86)
            clip_line(c,[(x, yy-2) for x,yy in wave],mat.light,2.1,m,.96)
        for i in range(32):
            x,y=rng.uniform(4,w-4),rng.uniform(8,37)
            c.put(c.mask(lambda p:p.ellipse(x,y,.75,.45))*m,mat.dark,.5)
    # Continuous top edge and a dark underside make the walkable plane explicit.
    clip_line(c,[(2,4),(w-2,4)],mat.light,2.8,m,.95)
    c.tone(m*(c.noise('surface',28,9,3)-.5), .12 if kind=='ice' else .22)
    # Each fragment has the same cut edge in its intact and separated pose.
    for a,b in zip(pts,pts[1:]+pts[:1]):
        if a[1] != b[1] and abs(a[0]-b[0]) < 12:
            clip_line(c,[a,b],mat.ink,1.7 if warning else .9,m,.98)
    return c.image()


# Shared physical seam boundaries, from the continuous flat top to the ragged
# underside. Pieces are contiguous, not arbitrary tile-shaped rubble.
STONE_SEAMS = (
    ((2,3),(3,20),(2,36)),
    ((33,3),(38,14),(30,25),(35,39)),
    ((70,3),(65,12),(76,22),(69,37)),
    ((103,3),(109,15),(101,27),(105,40)),
    ((135,3),(130,14),(141,24),(133,37)),
    ((161,3),(160,19),(161,36)),
)


# Wood splits along its grain before crossing it; ice cracks are longer and
# more angular. The pasta sheet breaks into irregular brittle shards.
LEDGE_SEAMS = {
    'limestone': STONE_SEAMS,
    'sandstone': (
        ((2,3),(3,20),(2,36)), ((27,3),(35,14),(43,19),(39,37)),
        ((64,3),(60,14),(75,18),(68,38)), ((101,3),(115,14),(111,25),(116,39)),
        ((143,3),(139,17),(145,22),(136,36)), ((161,3),(160,19),(161,36)),
    ),
    'ice': (
        ((2,3),(3,20),(2,36)), ((38,3),(25,25),(32,39)),
        ((62,3),(77,21),(67,38)), ((112,3),(97,24),(110,39)),
        ((141,3),(132,22),(138,37)), ((161,3),(160,19),(161,36)),
    ),
    'timber': (
        ((2,3),(3,20),(2,36)), ((29,3),(33,13),(43,13),(38,17),(32,26),(29,37)),
        ((73,3),(70,12),(61,13),(77,16),(72,26),(74,38)),
        ((104,3),(102,22),(117,25),(108,28),(111,39)),
        ((142,3),(138,12),(147,15),(135,17),(137,37)), ((161,3),(160,19),(161,36)),
    ),
    'pasta': (
        ((2,3),(3,20),(2,36)), ((30,3),(35,13),(25,24),(41,39)),
        ((72,3),(59,19),(70,29),(65,38)), ((98,3),(113,14),(106,26),(119,39)),
        ((144,3),(132,18),(140,25),(135,37)), ((161,3),(160,19),(161,36)),
    ),
}


@lru_cache(maxsize=20)
def ledge_layers(kind, warning=False):
    out=[]
    for i,(left,right) in enumerate(zip(LEDGE_SEAMS[kind],LEDGE_SEAMS[kind][1:])):
        # A small underside chip within each piece, never above the flat top.
        a,b=left[-1],right[-1]
        mid=((a[0]+b[0])/2, min(41,max(a[1],b[1])+1.5))
        pts=list(left)+[mid]+list(reversed(right))
        out.append(paint_ledge_piece(kind,pts,i,warning))
    return tuple(out)


@lru_cache(maxsize=20)
def ledge(kind, warning=False):
    pieces=ledge_layers(kind,warning)
    im=composite(LEDGE_SIZE, ((p,(0,0)) for p in pieces))
    if warning:
        c=canvas(('ledge-warning',kind),LEDGE_SIZE)
        mat=MATERIALS[kind]
        for i, seam in enumerate(LEDGE_SEAMS[kind][1:-1]):
            line(c,list(seam),1.8,mat.ink)
            x,y=seam[1]
            sign=1 if i%2==0 else -1
            line(c,[(x,y),(x+sign*8,y+1),(x+sign*13,y+7)],1.05,mat.ink)
            line(c,[(x+.7,y+1.2),(x+sign*8+.7,y+2.2)],.7,mat.light)
        im.alpha_composite(c.image())
    return im


HEAD_OUTLINES = {
    'limestone': [(12,4),(31,4),(50,5),(68,4),(75,16),(67,34),(66,46),(55,66),(53,79),(46,94),(39,119),(31,99),(28,78),(21,60),(20,45),(12,28),(8,17)],
    'basalt': [(14,4),(36,4),(56,4),(72,7),(76,23),(65,41),(56,45),(57,64),(47,82),(35,119),(25,97),(28,75),(15,56),(15,39),(8,22)],
    'ice': [(10,5),(25,4),(43,4),(60,5),(74,4),(70,21),(65,38),(59,49),(55,70),(46,89),(41,119),(35,97),(31,73),(24,56),(18,44),(15,28)],
}


@lru_cache(maxsize=12)
def falling_head(kind):
    mat=MATERIALS[kind]; c=canvas(('head',kind),HEAD_SIZE)
    pts=HEAD_OUTLINES[kind]
    # Broad face planes run along the growth axis. These facets are clipped
    # to the real outline, and the narrow tip remains visibly narrow.
    facets=[([(9,5),(30,5),(36,41),(33,78),(41,119),(22,81),(9,27)],1.18),
            ([(30,4),(52,5),(51,40),(45,77),(41,119),(33,78),(36,41)],1.02),
            ([(52,4),(80,4),(68,49),(58,75),(41,119),(45,77),(51,40)],.69),
            ([(30,4),(41,15),(37,46),(41,58),(35,75),(31,40)],1.23)]
    m=rock_surface(c,pts,facets,mat.base,'growth')
    # The shared rock painter supplies the facet fill, grain, and clipping.
    for a,b in zip(pts,pts[1:]+pts[:1]):
        clip_line(c,[a,b],mat.ink,2.3,m,.9)
    if kind=='ice':
        clip_poly(c,[(18,7),(29,7),(38,44),(40,101),(31,73),(25,37)],mat.light,m,.7)
        clip_line(c,[(23,13),(27,39),(35,63)],mat.light,1.6,m,.93)
        clip_line(c,[(58,14),(54,31),(54,48),(46,68)],mat.light,1.0,m,.75)
        for x,y in ((31,21),(47,33),(36,55)):
            c.put(c.mask(lambda p:p.ellipse(x,y,1.7,3.1))*m,mat.light,.6)
    elif kind=='limestone':
        for i,y in enumerate((22,42,65,84)):
            path=[(x,y+3*math.sin(x*.095+i)) for x in range(3,84,5)]
            clip_line(c,path,mat.dark,1.7,m,.8)
            clip_line(c,[(x,yy+1.8) for x,yy in path],mat.light,.9,m,.75)
        for x,y in ((21,30),(53,24),(34,59)):
            lichen(c,x,y,3.2,m,('moss',x))
    else:
        for x in (20,35,53,64):
            clip_line(c,[(x,8),(x-2,30),(x+4,51),(x-1,75)],mat.ink,1.1,m,.74)
        for y in (21,41,62):
            clip_line(c,[(9,y),(30,y+5),(56,y-3),(77,y+3)],mat.dark,1.7,m,.7)
    crack(c,[(14,9),(27,14),(33,10),(45,16),(55,11),(69,15)],m,mat.ink,1.2)
    return c.image()


@lru_cache(maxsize=8)
def ceiling_root(kind):
    mat=MATERIALS[kind]; c=canvas(('root',kind),ROOT_SIZE)
    pts=[(3,3),(97,3),(96,14),(86,21),(78,25),(65,29),(52,26),(39,29),(25,25),(14,22),(4,14)]
    facets=[([(3,3),(97,3),(88,11),(56,16),(22,11)],1.23),
            ([(4,14),(25,25),(39,29),(52,26),(65,29),(78,25),(96,14),(73,18),(46,20),(19,15)],.68)]
    m=rock_surface(c,pts,facets,mat.base,'roof')
    for a,b in zip(pts,pts[1:]+pts[:1]):clip_line(c,[a,b],mat.ink,1.8,m,.95)
    clip_line(c,[(13,12),(30,14),(47,12),(69,14),(86,12)],mat.light,1.2,m,.7)
    # The attached head's top lies just behind this chipped lower lip.
    clip_line(c,[(23,23),(35,25),(42,24),(53,27),(63,24),(75,25)],mat.ink,1.8,m,.95)
    return c.image()


@lru_cache(maxsize=12)
def hanging(kind, warning=False):
    im=composite(ATTACHED_SIZE,[(falling_head(kind),HEAD_OFFSET),(ceiling_root(kind),(0,0))])
    if warning:
        c=canvas(('release',kind),ATTACHED_SIZE); mat=MATERIALS[kind]
        pts=[(21,25),(33,30),(42,26),(49,31),(59,27),(67,30),(78,26)]
        line(c,pts,2.0,mat.ink)
        line(c,[(x,y+2) for x,y in pts],.8,mat.light)
        line(c,[(42,26),(39,20),(31,15)],1.1,mat.ink)
        im.alpha_composite(c.image())
    return im


ROCK_OUTLINES = {
    'limestone': [(5,31),(12,15),(30,5),(53,5),(72,16),(80,34),(75,54),(63,65),(32,68),(13,55)],
    'sandstone': [(5,24),(16,10),(43,5),(69,12),(79,26),(77,45),(61,63),(39,67),(13,57),(5,44)],
    'basalt': [(4,29),(15,11),(35,4),(58,9),(79,25),(80,47),(62,67),(34,66),(13,57)],
}


@lru_cache(maxsize=6)
def boulder(kind):
    mat=MATERIALS[kind]; c=canvas(('rockfall',kind),ROCK_SIZE)
    pts=ROCK_OUTLINES[kind]
    # Irregular faces and an offset ridge, using the same terrain painter as
    # the country scenery rather than another standalone boulder renderer.
    facets=[([(5,29),(16,8),(42,5),(52,19),(25,28)],1.31),
            ([(25,28),(52,19),(72,12),(80,28),(63,43),(42,42)],1.05),
            ([(5,29),(25,28),(42,42),(35,67),(13,58)],.87),
            ([(42,42),(63,43),(80,28),(80,48),(62,68),(35,67)],.64)]
    m=rock_surface(c,pts,facets,mat.base,'boulder')
    for a,b in zip(pts,pts[1:]+pts[:1]):clip_line(c,[a,b],mat.ink,2.1,m,.93)
    for i, path in enumerate(([(17,14),(25,28),(37,32)],[(52,19),(48,32),(55,36),(48,48)],[(35,67),(38,54),(45,49)])):
        crack(c,path,m,mat.ink,1.0 if i!=1 else 1.5)
    if kind=='sandstone':
        for y in (20,36,48):
            path=[(x,y+3*math.sin(x*.075)) for x in range(0,85,5)]
            clip_line(c,path,mat.dark,1.3,m,.72)
            clip_line(c,[(x,yy+1.6) for x,yy in path],mat.light,.9,m,.62)
    elif kind=='limestone':
        lichen(c,18,20,5,m,'lichen'); lichen(c,62,17,4,m,'lichen2')
    return c.image()


# All fracture frames retain their original chart coordinates; trim metadata
# makes the existing authored-presentation debris path locate them correctly.
def recipe(name,size,draw,*,fragments=None,anchors=()):
    tags=['prop','scenery','unstable_terrain']
    metadata={'actor':{'character_id':'prop_'+name,'display_name':name.replace('unstable_','').replace('_',' ').title()},
              'body':{'body_plan':'Prop','body_kind':'Scenery','traits':tags},'tags':tags}
    def render(out_dir,**_):
        idle=draw(); parts=() if fragments is None else tuple(sorted(fragments(),key=lambda im:-sum(i*n for i,n in enumerate(im.getchannel('A').histogram()))))
        rows=[('idle',1,1000)]+([('fracture',len(parts),100)] if parts else [])
        def frame(row,i,n):return idle if row=='idle' else parts[i]
        def frame_meta(*_):
            w,h=size
            points={'center':(w/2,h/2),'foot':(w/2,h-3),**dict(anchors)}
            return {'anchors':{k:{'x':float(x),'y':float(y)} for k,(x,y) in points.items()}}
        result=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),frame_size=size,
                           auto_crop=False,trim=True if parts else False,frame_meta_fn=frame_meta,actor_metadata=metadata)
        return [result[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render,'actor_metadata':metadata}


TARGETS={}
for kind in LEDGES:
    name='unstable_ledge_'+kind
    points=(('walk_left',(2,3)),('walk_right',(161,3)))
    TARGETS[name]=recipe(name,LEDGE_SIZE,lambda k=kind:ledge(k),fragments=lambda k=kind:ledge_layers(k),anchors=points)
    TARGETS[name+'_warning']=recipe(name+'_warning',LEDGE_SIZE,lambda k=kind:ledge(k,True),anchors=points)
for kind in HANGING:
    name='unstable_hanging_'+kind
    tip_x={'limestone':39,'basalt':35,'ice':41}[kind]
    for suffix,size,fn,anchors in (
        ('root',ROOT_SIZE,ceiling_root,(('socket',(50,22)),)),
        ('head',HEAD_SIZE,falling_head,(('socket',(42,4)),('tip',(tip_x,119)))),
        ('attached',ATTACHED_SIZE,hanging,(('socket',(50,22)),('tip',(tip_x+8,137)))),
        ('warning',ATTACHED_SIZE,lambda k:hanging(k,True),(('socket',(50,22)),('tip',(tip_x+8,137)))),
    ):
        target=name+'_'+suffix
        TARGETS[target]=recipe(target,size,lambda k=kind,f=fn:f(k),anchors=anchors)
for kind in ROCKS:
    name='unstable_rock_'+kind
    TARGETS[name]=recipe(name,ROCK_SIZE,lambda k=kind:boulder(k))
