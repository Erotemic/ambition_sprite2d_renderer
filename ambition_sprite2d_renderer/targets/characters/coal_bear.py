"""Coal Bear. The baron and living hoard share a biped rig and pose clips."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, lerp, rotate_point as rot, frame_phase as phase, smooth_track as track
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...core.curves import bezier_segments
from ._woodland_parts import ImpScene, bone, local, finish
from ._imp_parts import reflect

FRAME_SIZE = (472, 374)
ORIGIN = (224, 327)
BODY_BOX = (124, 66, 324, 332)
ROWS = [('idle', 10, 140), ('walk', 12, 110), ('run', 12, 78),
        ('turnaround', 5, 90), ('talk', 8, 115), ('notice', 6, 90),
        ('windup', 6, 50), ('attack_side', 10, 40), ('hit', 6, 85),
        ('death', 12, 90), ('death_idle', 1, 200), ('transform', 25, 60)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'death_idle'}
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
WALK = Gait(38, .73, 8)
RUN = Gait(58, .60, 14)
INK = '#29242a'
COAL = '#2e2b2b'
COAL_D = '#1c1a1b'
COAL_L = '#514b4b'
COAL_H = '#968781'
EMBER = '#d35e30'
EMBER_L = '#ffb46a'
GOLD = '#c29955'
GOLD_L = '#efcc83'
RED = '#ad3037'
RED_L = '#df5650'
RED_D = '#76262e'
IVORY = '#dfcfb3'


@dataclass(frozen=True)
class Form:
    target: str
    name: str
    elemental: bool
    base: str
    light: str
    dark: str
    far: str
    far_light: str
    muzzle: str
    muzzle_light: str
    scale: float = 1.


BARON = Form('coal_bear', 'Coal Bear', False, '#885139', '#ba8053', '#4a3027',
             '#58392f', '#8b5c42', '#ad7b50', '#dfb783')
ELEMENTAL = Form('coal_bear_elemental', 'Coal Bear — Elemental', True,
                 COAL, COAL_L, COAL_D, '#242123', '#494344', '#413a37', '#756965', 1.02)
TARGET_NAME = BARON.target


def actor_metadata(s):
    tags = ['western', 'bear', 'coal', 'industrialist', 'elemental' if s.elemental else 'npc']
    bindings = {key: {'animation': row, 'events': []} for key, row in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.turnaround', 'turnaround'), ('combat.hurt', 'hit'), ('combat.death', 'death'))}
    bindings['action.melee.primary'] = {'animation': 'attack_side', 'events': [
        {'t': 0., 'event': 'hitbox_active_start', 'source': s.target + '.swipe'},
        {'t': .2, 'event': 'hitbox_active_end', 'source': s.target + '.swipe'}]}
    return {'actor': {'character_id': s.target, 'display_name': s.name},
            'body': {'body_plan': 'Biped', 'body_kind': 'Wide', 'mass_class': 'Heavy',
                     'locomotion_hint': 'Walk', 'traits': tags},
            'capabilities': {'traversal': {'walk': True}, 'interactions': {'talk': True}},
            'brain': {'default_preset': 'melee_brute_brute' if s.elemental else 'patrol_peaceful'},
            'actions': {'default_preset': 'striker_swipe'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': bindings, 'tags': tags,
            'authoring_description': ('A living hoard of fractured coal. The grizzly silhouette and red tie remain.'
                if s.elemental else 'A heavy grizzly coal baron in a strained waistcoat and red tie. Coal grows through the shoulder fur.'),
            'gameplay_description': 'Walks on broad paws, braces, and swipes with heavy claws.'}


ACTOR_METADATA = actor_metadata(BARON)


@dataclass(frozen=True)
class Change:
    coal: float
    brace: float
    heave: float
    flick: float

    @classmethod
    def at(cls, t, forming):
        if forming:
            return cls(track(t, ((0, 0), (.15, 0), (.44, .38), (.70, .86), (.90, 1))),
                       track(t, ((0, 0), (.24, 1), (.51, .73), (.68, 0))),
                       track(t, ((0, 0), (.48, 0), (.69, 1), (.78, .36), (1, 0))),
                       track(t, ((0, 0), (.40, 0), (.68, -16), (.80, 9), (1, 0))))
        return cls(track(t, ((0, 1), (.12, 1), (.38, .58), (.63, .16), (.85, 0))),
                   track(t, ((0, 0), (.18, .68), (.38, .38), (.58, 0))),
                   track(t, ((0, 0), (.21, 0), (.43, .75), (.66, .12), (1, 0))),
                   track(t, ((0, 0), (.29, 0), (.49, 14), (.65, -11), (.82, 5), (1, 0))))


@lru_cache(maxsize=192)
def material_slice(fur_key, coal_key, stage, seam_scale, rising):
    """Align the two rasters at the joint and reveal coal along a fracture."""
    fur = ImpScene._cache[fur_key]
    coal = ImpScene._cache[coal_key]
    pivot = tuple(max(a, b) for a, b in zip(fur[1], coal[1]))
    size = tuple(round(max(a + p - x, b + p - y))
                 for a, b, p, x, y in zip(fur[0].size, coal[0].size, pivot, fur[1], coal[1]))
    canvases = []
    for image, anchor in (fur, coal):
        canvas = Image.new("RGBA", size)
        canvas.paste(image, tuple(round(p - a) for p, a in zip(pivot, anchor)))
        canvases.append(canvas)
    fur_image, coal_image = canvases
    width, height = size
    edge = lerp(-.24, 1.24, stage / 8)
    points = [(round(width * x), round(height * (edge + skew)))
              for x, skew in ((0, .19), (.22, .11), (.44, .18), (.54, -.01),
                              (.69, .05), (.76, -.12), (1, -.22))]
    if rising:
        points = [(x, height - y) for x, y in points]
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon([(0, height if rising else 0), *points,
                                  (width, height if rising else 0)], fill=255)
    result = Image.composite(coal_image, fur_image, mask)
    both = ImageChops.multiply(fur_image.getchannel("A"), coal_image.getchannel("A"))
    seam = Image.new("L", size)
    ImageDraw.Draw(seam).line(points[1:-1], fill=175 if rising else 224, width=seam_scale + 1)
    glow = Image.new("RGBA", size, "#dd7842")
    glow.putalpha(ImageChops.multiply(both, seam))
    result.alpha_composite(glow)
    return result, pivot


def paint_material(c, amount, paint, *, rising=False):
    """Keep one draw track per joint as its local paint changes."""
    def draw(form):
        c.module.TARGET_NAME = (form.target, form)
        paint(form)

    stage = round(8 * amount)
    if stage in (0, 8):
        draw(BARON if stage == 0 else ELEMENTAL)
        return
    draw(BARON)
    fur = c.ops.pop()
    draw(ELEMENTAL)
    coal = c.ops.pop()
    image, pivot = material_slice(fur.raster_key, coal.raster_key, stage, c.s, rising)
    c.ops.append(replace(fur, image=image, pivot=pivot, raster_key=None))


def rock(poly, line, x, y, rx, ry, variant=0, hot=False, far=False):
    """Coal has irregular cleavage, broad near-black faces and vitreous edges.

    Keep the texture deterministic in each anatomical part's local frame.
    """
    rng = random.Random(431 + 307 * variant)
    count = rng.choice((6, 7, 8, 9))
    theta = rng.uniform(-.40, .40)
    pts = []
    for i in range(count):
        t = -math.pi * .92 + math.tau * i / count + theta + rng.uniform(-.12,.12)
        r = rng.uniform(.83,1.08)
        pts.append((r*math.cos(t),r*math.sin(t)))
    def Q(p): return (x+p[0]*rx,y+p[1]*ry)
    base = rng.choice(('#302d2e','#353032','#292729','#3b3433','#252326'))
    top = rng.choice(('#51494a','#5d5351','#49464a','#655b58','#464045'))
    if far: base,top = '#272426','#423b3c'
    poly([Q(p) for p in pts],base,'#211d1f',1.45)
    ridge = (rng.uniform(-.28,.09),rng.uniform(-.25,.10))
    split = (rng.uniform(.23,.48),rng.uniform(.08,.38))
    # Broad cleavage planes, not a tiled bevel on every stone.
    upper = [p for p in pts if p[1] < -.30]
    if len(upper) >= 2:
        poly([Q(p) for p in upper]+[Q(split),Q(ridge)],top,None)
        line([Q(p) for p in upper], '#756968' if far else '#a09288',.90)
        line([Q(upper[0]),Q(ridge),Q(split)],'#272326',.9)
    right = [p for p in pts if p[0] > .22]
    if len(right) >= 2:
        poly([Q(split)]+[Q(p) for p in right]+[Q((.08,.60))], '#201d20',None)
    if rx>12 and ry>9:
        # A few slender reflections follow the cleavage, rather than outlining a grid.
        for _ in range(2):
            u,v=rng.uniform(-.62,-.22),rng.uniform(-.35,.32)
            line([Q((u,v)),Q((u+.17,v-.07)),Q((u+.31,v-.02))], '#5c5150' if far else '#81736b',.78)
        line([Q((-.46,.35)),Q((-.10,.43)),Q((.03,.65))],'#1a191b',1.)
    if hot and variant%5 in (1,4):
        a,b,c=Q(ridge),Q(split),Q((.08,.60))
        line([a,b,c], '#a24627',2.0)
        line([b,c], '#ef9143',.85)


def scaled_local(c,p,sx=1.,sy=1.):
    """Size local artwork without changing the joint or the part recorder."""
    sh,po,li,ov=local(c,p)
    def T(q):return (q[0]*sx,q[1]*sy)
    def shape(a,*segments,**kw):sh(T(a),*[tuple(T(v) for v in seg) for seg in segments],**kw)
    def poly(points,*args,**kw):po([T(q) for q in points],*args,**kw)
    def line(points,*args,**kw):li([T(q) for q in points],*args,**kw)
    def oval(x,y,rx,ry,*args,**kw):ov(x*sx,y*sy,rx*sx,ry*sy,*args,**kw)
    return shape,poly,line,oval


def fur_strokes(poly,line,x,y,w,h,seed,base,light,dark,count=10):
    rng=random.Random(seed)
    for _ in range(count):
        u,v=rng.uniform(-.8,.8),rng.uniform(-.8,.8)
        if u*u+v*v>1:continue
        a,b=x+u*w,y+v*h
        length=rng.uniform(2.5,5.7)
        line([(a,b),(a+length*.35,b+length*.40),(a+length*.10,b+length)],dark,.8)
        if rng.random()<.60:
            line([(a-1.6,b-.8),(a+length*.20-1.6,b+length*.3)],light,.7)


def torso_scale(s):
    return (1.23, 1.04) if s.elemental else (1.15, 1.02)


def neckwear_anchor(s, view):
    # At profile yaw, the sternum projects towards the muzzle, not the
    # centre of the visible ribcage. The tie and collar share this landmark.
    return ((54 if s.elemental else 50) if view == 'side' else
            23 if view == 'quarter' else 0, -117)


def baron_tailoring(shape, poly, line, oval, view, left, right, neck):
    vest, vest_l, vest_d = '#3e3332', '#554643', '#2b2527'
    stripe, seam = '#79645c', '#a38a77'
    shirt, shirt_l = '#d1bc9e', '#ecddc1'
    side, front = view == 'side', view == 'front'
    # Trouser top follows the low belly. Waistcoat points overlap the belt.
    shape((left-5,-27),((left+7,-9),(right-5,-9),(right+8,-28)),
          ((right+7,-4),(right-7,12),(21,14)),
          ((-7,18),(left+4,12),(left-3,-7)),
          ((left-6,-15),(left-7,-20),(left-5,-27)),fill='#493b36',w=2.)
    if side:
        # A side view exposes the broad side seam and a narrow sliver of the
        # shirt front. The shirt's forward edge follows the convex belly.
        shape((31,-134),((44,-139),(54,-131),(58,-113)),
              ((66,-93),(77,-71),(78,-47)),
              ((80,-28),(69,-10),(57,-5)),
              ((45,-6),(40,-31),(37,-56)),
              ((31,-80),(23,-114),(31,-134)),fill=shirt,w=1.65)
        shape((43,-123),((54,-124),(62,-102),(67,-87)),
              ((72,-70),(77,-49),(73,-29)),
              ((71,-17),(65,-14),(62,-11)),
              ((53,-29),(52,-62),(46,-80)),
              ((42,-95),(40,-109),(43,-123)),fill=shirt_l,edge=None)
        # Waistcoat side wraps all the way around the barrel, then terminates
        # at its curved forward seam; no frontal second panel in profile.
        shape((left+4,-120),((left+16,-136),(14,-139),(32,-128)),
              ((32,-109),(40,-92),(49,-75)),
              ((54,-62),(59,-44),(60,-31)),
              ((61,-19),(58,-10),(65,-3)),
              ((48,1),(40,-2),(34,-11)),
              ((12,-4),(left+5,-7),(left-7,-25)),
              ((left-12,-60),(left-8,-99),(left+4,-120)),fill=vest,w=2.1)
        shape((left+10,-112),((left+23,-126),(9,-130),(21,-121)),
              ((19,-99),(27,-76),(29,-60)),
              ((30,-41),(27,-26),(18,-20)),
              ((-5,-13),(left+2,-27),(left+2,-42)),
              ((left-3,-69),(left+2,-97),(left+10,-112)),fill=vest_l,edge=None)
        for x in (-44,-34,-24,-14,-4,6,16,26):
            line([(x+4,-111),(x,-94),(x-3,-69),(x+1,-44),(x+7,-22)],stripe,.62)
        line([(32,-126),(37,-104),(47,-83),(55,-63),(60,-43),(60,-27),(59,-15),(64,-6)],vest_d,2.)
        line([(28,-124),(33,-104),(43,-84),(51,-63),(56,-45),(57,-28),(56,-17)],seam,.9)
        # Visible shirt folds converge towards the front seam, not the flank.
        line([(59,-43),(67,-36),(73,-39)],'#a88c72',1.15)
        line([(58,-25),(64,-19),(69,-20)],'#a88c72',1.1)
        line([(60,-22),(64,-17),(69,-17)],'#f4e5c9',.85)
        # Small button faces, compressed by yaw; a breast pocket and chain
        # sit on the near panel, rather than the shirt.
        for x,y in [(50,-77),(56,-56),(60,-34)]:
            oval(x-2,y,1.75,2.5,GOLD,INK,.72)
            line([(x-3,y-1),(x-2,y-1.5)],GOLD_L,.65)
        poly([(7,-76),(28,-72),(27,-68),(8,-72)],vest_d,None)
        line([(7,-77),(28,-73)],seam,1.25)
        line([(47,-77),(38,-67),(28,-64),(19,-66),(16,-73)],GOLD,1.9)
        line([(47,-78),(38,-68),(28,-65),(19,-67)],GOLD_L,.67)
        # The waist strap curves away in depth. Its buckle is viewed edge-on.
        line([(left+5,-13),(-14,-5),(15,-3),(39,-5)],'#2d2628',3.5)
        line([(left+5,-15),(-14,-7),(15,-5),(39,-7)],'#78543a',1.2)
        poly([(63,-12),(70,-15),(72,-7),(65,-4)],GOLD,INK,1.)
        poly([(65,-11),(68,-12),(69,-8),(66,-7)],'#4b3932',None)
        return

    # Front and three-quarter views: two tailored panels, not two halves of
    # a flat rectangle. The far panel is narrower at three-quarter yaw.
    centre=neck
    lopen=centre-29 if front else centre-33
    ropen=centre+29 if front else centre+23
    hem=centre+(0 if front else 5)
    shape((centre-21,-130),((centre-5,-138),(centre+15,-134),(centre+20,-119)),
          ((ropen+14,-95),(ropen+12,-58),(ropen+8,-32)),
          ((ropen+2,-12),(hem+6,-5),(lopen+5,-11)),
          ((lopen-11,-35),(lopen-8,-85),(centre-21,-130)),fill=shirt,w=1.55)
    shape((centre-13,-119),((centre+3,-115),(centre+16,-108),(ropen+2,-85)),
          ((ropen+10,-61),(ropen+4,-32),(hem+8,-17)),
          ((hem-4,-9),(lopen+5,-24),(lopen+4,-46)),
          ((lopen-2,-76),(centre-15,-99),(centre-13,-119)),fill=shirt_l,edge=None)
    # Shirt placket follows the dome of the belly; buttons are not drawn
    # through the waistcoat. The tie covers the upper portion.
    line([(centre-1,-112),(centre+1,-86),(hem+1,-58),(hem,-34),(hem-1,-15)],'#b09b83',1.3)
    line([(centre+2,-111),(centre+4,-86),(hem+4,-58),(hem+3,-34),(hem+2,-15)],'#f5e8d0',.9)
    for y in (-46,-27):oval(hem+1,y,1.8,1.8,'#98816a',None)
    for y in (-43,-25):
        line([(hem-19,y-4),(hem-12,y),(hem-5,y+2)],'#b19a80',1.15)
        line([(hem+7,y+1),(hem+15,y-1),(hem+20,y-4)],'#b19a80',1.1)
    # Waistcoat left front, curved opening and pointed hem.
    shape((left+5,-119),((left+17,-133),(centre-26,-139),(centre-19,-124)),
          ((centre-17,-104),(lopen-3,-83),(lopen-4,-60)),
          ((lopen-5,-37),(lopen+1,-20),(hem-9,-9)),
          ((hem-17,-1),(hem-23,4),(hem-32,-6)),
          ((left+14,-5),(left+1,-6),(left-7,-23)),
          ((left-11,-48),(left-6,-97),(left+5,-119)),fill=vest,w=2.1)
    shape((left+11,-112),((left+21,-127),(centre-32,-128),(centre-25,-115)),
          ((lopen-7,-92),(lopen-12,-73),(lopen-10,-55)),
          ((lopen-12,-30),(left+13,-17),(left+4,-37)),
          ((left-3,-64),(left+2,-96),(left+11,-112)),fill=vest_l,edge=None)
    # Right (far at three-quarter) panel. Its overlap and hem follow the
    # same belly, but its shoulder-to-opening width is perspective-specific.
    shape((centre+19,-124),((centre+34,-137),(right-10,-124),(right-6,-104)),
          ((right+1,-77),(right+13,-48),(right+2,-24)),
          ((right-8,-9),(hem+29,-6),(hem+28,-5)),
          ((hem+19,4),(hem+13,-2),(hem+9,-9)),
          ((ropen+2,-26),(ropen+5,-44),(ropen+5,-58)),
          ((ropen+5,-84),(centre+24,-103),(centre+19,-124)),fill=vest,w=2.1)
    # Restrict pinstripes to their own panels. Their curvature follows the
    # ribs and belly, and the far side compresses at three-quarter yaw.
    for x in range(left+13,lopen-8,8):
        line([(x+5,-106),(x,-83),(x-2,-60),(x+2,-39),(x+7,-20)],stripe,.72)
    for x in range(ropen+11,right-6,7 if front else 6):
        line([(x-2,-103),(x+3,-79),(x+6,-56),(x+3,-34),(x-2,-19)],stripe,.68)
    line([(centre-19,-122),(lopen-2,-85),(lopen-4,-60),(lopen-1,-36),(hem-10,-10)],vest_d,2.05)
    line([(centre-23,-121),(lopen-6,-85),(lopen-8,-59),(lopen-5,-36),(hem-15,-12)],seam,.9)
    line([(centre+19,-121),(ropen+3,-86),(ropen+5,-59),(ropen+2,-36),(hem+10,-10)],vest_d,1.9)
    line([(centre+23,-120),(ropen+7,-86),(ropen+9,-59),(ropen+6,-36),(hem+15,-12)],seam,.75)
    for x,y in [(lopen-4,-77),(lopen-5,-55),(lopen,-32)]:
        oval(x-2,y,2.35,2.35,GOLD,INK,.8)
        oval(x-2.5,y-.7,.8,.8,GOLD_L,None)
    # A single chain drapes into a welt pocket on the visible front panel.
    px=lopen-18
    poly([(px-11,-76),(px+6,-72),(px+5,-68),(px-11,-72)],vest_d,None)
    line([(px-11,-77),(px+6,-73)],seam,1.2)
    line([(lopen-6,-77),(lopen-12,-67),(px,-64),(px-8,-68),(px-8,-74)],GOLD,1.95)
    line([(lopen-6,-78),(lopen-12,-68),(px,-65),(px-8,-69)],GOLD_L,.7)
    # A short belt segment visible underneath the open waistcoat.
    line([(left+6,-10),(hem-29,-4),(hem,-3),(hem+29,-4),(right-4,-10)],'#2d2628',3.3)
    line([(hem-16,-5),(hem,-4),(hem+16,-5)],'#78543a',1.5)
    poly([(hem-7,-9),(hem+7,-9),(hem+7,0),(hem-7,0)],GOLD,INK,1.05)
    poly([(hem-4,-6),(hem+4,-6),(hem+4,-3),(hem-4,-3)],'#4b3932',None)


def collar(poly, line, s, view, neck):
    # Shirt collar band wraps around the neck; profile shows only one leaf.
    if view == 'side':
        poly([(neck-28,-137),(neck-6,-132),(neck+7,-126),(neck+8,-118),
              (neck-9,-121),(neck-24,-130)],'#a99484' if s.elemental else '#c7b49c',INK,1.3)
        if s.elemental:
            poly([(neck-25,-133),(neck-5,-126),(neck+3,-119),(neck-5,-105),
                  (neck-13,-100),(neck-14,-108),(neck-24,-105),(neck-20,-117)],'#b8a38e',INK,1.3)
            poly([(neck-20,-122),(neck-9,-118),(neck-6,-108),(neck-13,-111)],'#d1bda2',None)
            line([(neck-22,-130),(neck-14,-117),(neck-14,-111)],'#e2cdb0',.95)
        else:
            poly([(neck-25,-134),(neck-7,-128),(neck+2,-119),(neck-12,-105),
                  (neck-16,-118),(neck-26,-127)],IVORY,INK,1.35)
            line([(neck-23,-131),(neck-13,-111)],'#f3e4ca',1.1)
        return
    # Leaves sit either side of the knot. The far leaf narrows in quarter view.
    far=20 if view == 'quarter' else 28
    if s.elemental:
        poly([(neck-31,-136),(neck-7,-129),(neck-3,-115),(neck-14,-101),
              (neck-18,-109),(neck-25,-104),(neck-26,-115),(neck-32,-120)],'#b4a293',INK,1.4)
        poly([(neck-27,-129),(neck-10,-120),(neck-15,-109),(neck-21,-114)],'#d0bba1',None)
        poly([(neck+5,-130),(neck+far,-138),(neck+far+5,-123),(neck+18,-103),
              (neck+13,-111),(neck+8,-109),(neck+10,-120)],'#a99484',INK,1.4)
        line([(neck+far-2,-129),(neck+16,-117),(neck+18,-110)],'#c9b69d',.9)
    else:
        poly([(neck-30,-135),(neck-8,-129),(neck-3,-116),(neck-18,-105),
              (neck-33,-126)],IVORY,INK,1.5)
        poly([(neck+6,-130),(neck+far,-136),(neck+far+4,-125),(neck+15,-109),(neck+4,-117)],
             '#d8c5ac',INK,1.5)
        line([(neck-27,-130),(neck-17,-114)],'#f3e4ca',1.3)


def torso(c, s, p, view, angle):
    with c.part('torso', p, key=view, degrees=angle):
        shape, poly, line, oval = scaled_local(c, p, *torso_scale(s))
        side = view == 'side'; front = view == 'front'
        left, right = (-53, 65) if side else (-73, 73) if front else (-65, 72)
        neck, _ = neckwear_anchor(s, view)
        # Long shoulder hump, very broad waist, and a low belly.
        if s.elemental:
            # Massive dark core: sloping shoulder hump, protruding flank, heavy belly.
            pts = [(left-10,-92),(left-5,-120),(left+15,-143),(left+38,-151),(-12,-147),
                   (14,-151),(right-21,-139),(right-4,-117),(right+2,-83),(right+13,-53),
                   (right+8,-27),(right-1,-6),(right-24,10),(5,16),(-29,12),
                   (left+1,-2),(left-13,-28),(left-16,-61)]
            poly(pts, COAL_D, INK, 2.6)
            # Seams are deep in the hoard, interrupted by overlapping chunks.
            for path in [[(left+2,-109),(-26,-102),(-9,-73),(17,-65),(34,-46),(right+2,-54)],
                         [(left+6,-28),(-19,-28),(-5,-45),(16,-15),(right-3,-19)],
                         [(-13,-126),(-6,-100),(13,-89)]]:
                line(path,'#773c2a',4.0);line(path,'#d87c34',1.45)
            # A few principal masses, some small splinters, all irregularly interlocked.
            chunks=[(left+13,-118,21,25),(left+36,-137,25,17),(4,-130,30,20),(right-20,-122,26,26),
                    (left+5,-79,23,34),(-30,-102,24,27),(9,-95,31,27),(right-6,-82,24,30),
                    (left+7,-39,25,27),(-22,-62,30,33),(22,-56,34,30),(right-4,-36,24,28),
                    (left+20,-8,28,17),(-16,-13,29,25),(24,-13,30,24),(right-19,-7,22,16),
                    (left+1,-112,12,14),(-3,-109,11,9),(right-30,-69,12,14),(-39,-30,13,9),(3,6,22,11),
                    (left+2,-140,13,8),(left+18,-151,12,9),(right-20,-143,10,10),(right+1,-102,11,15)]
            for j,(x,y,rx,ry) in enumerate(chunks):rock(poly,line,x,y,rx,ry,j+14,True)
            # Larger soot shadow below the belly; broken glints along the crest.
            line([(left+8,0),(-24,10),(10,13),(right-21,4)],'#221e21',2.1)
            # Torn tailoring clings to the flank, interrupted by coal growth.
            # Keep the broad mineral planes visible; cloth is a remnant rather
            # than a complete vest superimposed on the final body.
            rag = [(left+5,-98),(left+22,-91),(left+29,-74),(left+17,-65),
                   (left+24,-57),(left+12,-40),(left+19,-31),(left+7,-22),
                   (left-6,-37),(left-8,-59),(left-2,-80)]
            poly(rag,'#453737',INK,1.35)
            line([(left+8,-94),(left+4,-78),(left+1,-60),(left+4,-43),(left+9,-29)],'#7a6257',1.1)
            line([(left+15,-88),(left+11,-76),(left+8,-60),(left+13,-45)],'#6c5852',.8)
            line([(left+20,-73),(left+10,-69),(left+8,-63)],'#a38a70',.85)
            if not side:
                poly([(right-22,-108),(right-8,-114),(right+1,-99),
                      (right-6,-83),(right-18,-90),(right-26,-82),(right-24,-97)],
                     '#403435',INK,1.25)
                line([(right-17,-106),(right-12,-99),(right-15,-90)],'#7a6257',.85)
            # A last strip of the waistcoat front remains under the collar.
            # Its pinstripes end at the tears instead of crossing the rock.
            if side:
                poly([(neck-27,-120),(neck-13,-109),(neck-14,-94),(neck-6,-85),
                      (neck-19,-88),(neck-22,-77),(neck-27,-97),(neck-34,-103)],
                     '#443735',INK,1.25)
                line([(neck-27,-114),(neck-24,-100),(neck-21,-91)],'#8a7061',.85)
            else:
                poly([(neck-36,-121),(neck-21,-113),(neck-19,-99),(neck-13,-87),
                      (neck-23,-92),(neck-29,-82),(neck-35,-98),(neck-40,-105)],
                     '#443735',INK,1.25)
                line([(neck-33,-115),(neck-29,-102),(neck-26,-94)],'#8a7061',.85)
            # Rock protrudes through the ruptured fabric.
            rock(poly,line,left+12,-77,14,13,142,True)
        else:
            shape((left,-107),((left-5,-130),(-31,-147),(-7,-143)),
                  ((28,-148),(right-10,-132),(right-6,-108)),
                  ((right+3,-91),(right+21,-61),(right+15,-31)),
                  ((right+13,-5),(right-4,16),(21,16)),
                  ((-3,19),(left+6,13),(left-3,-7)),
                  ((left-19,-31),(left-10,-70),(left,-107)),fill=s.dark,w=2.8)
            baron_tailoring(shape, poly, line, oval, view, left, right, neck)
            # Coal outcrops above the vest, near the actual shoulder roots.
            for j,(x,y,rx,ry) in enumerate([(left+5,-120,14,15),(left+21,-133,18,14),
                   (left+36,-135,13,11),(left+5,-98,11,14),(left-2,-113,10,9),(left+13,-142,10,8)]):
                rock(poly,line,x,y,rx,ry,j)
            if not side:
                for j,(x,y,rx,ry) in enumerate([(right-7,-118,13,16),(right-22,-132,16,13),(right-5,-98,11,13)]):
                    rock(poly,line,x,y,rx,ry,j+2)

        collar(poly, line, s, view, neck)


def tie(c, s, p, view, angle, sway):
    # Three authored yaw silhouettes. At profile the blade drapes forward
    # over the belly, with a thin edge and knot turned away from the camera.
    # All use one rigid part/pivot; keep idle sway small near the contour.
    with c.part('tie', p, key=view, degrees=angle+sway):
        shape, poly, line, oval = scaled_local(c, p, *torso_scale(s))
        if view == 'side':
            tip = 18 if s.elemental else 19
            # A thin visible face plus dark turned edge, following the convex
            # chest from the knot to the lower sternum.
            blade = [(-3,3),(3,3),(8,15),(14,33),(tip+6,54)]
            if s.elemental:
                blade += [(tip+5,66),(tip+1,60),(tip-1,74),(tip-8,64),(tip-9,53)]
            else:
                blade += [(tip+2,67),(tip-9,57)]
            blade += [(9,37),(3,20),(-3,8)]
            poly(blade, RED, INK, 1.45)
            poly([(-1,8),(2,9),(8,25),(14,44),(tip+3,55),
                  (tip-1,61 if s.elemental else 62),(tip-5,54),(8,34)],RED_L,None)
            line([(4,12),(10,30),(17,49),(tip+3,55)],RED_D,1.2)
            if s.elemental:
                line([(tip-5,53),(tip-2,57),(tip-5,61)],'#e77960',.75)
            poly([(-5,-6),(1,-8),(6,-4),(6,1),(2,8),(-3,5)],RED_D,INK,1.4)
            poly([(-4,-5),(0,-6),(3,-3),(1,3),(-2,3)],RED_L,None)
            line([(4,-3),(3,3)],RED,.8)
            return
        # A quarter view narrows the visible blade and offsets its tip;
        # a front view preserves the broad symmetrical silhouette.
        q=view=='quarter'
        lean=5 if q else 0
        width=.80 if q else 1.
        def P(x,y): return (x*width+lean*max(0.,y)/68,y)
        def cloth(pts, color, edge=None, w=1.5):poly([P(x,y) for x,y in pts],color,edge,w)
        def stitch(pts,color,w):line([P(x,y) for x,y in pts],color,w)
        if s.elemental:
            cloth([(-6,3),(7,3),(14,57),(12,69),(7,63),(3,76),(-13,65),(-9,55)],RED,INK,1.55)
            cloth([(4,8),(13,56),(11,67),(7,61),(3,74),(1,62),(4,49)],RED_D)
            cloth([(-4,9),(-1,10),(-2,46),(-7,61),(-10,62)],RED_L)
            stitch([(-9,59),(-5,63),(-4,66)],'#e77960',.8)
        else:
            cloth([(-6,3),(7,3),(14,55),(2,68),(-13,56)],RED,INK,1.7)
            cloth([(-4,8),(0,10),(-2,49),(-8,55)],RED_L)
            cloth([(4,10),(13,55),(2,68),(3,50)],RED_D)
            stitch([(-9,54),(2,63)],'#ca4b46',1.05)
        cloth([(-8,-5),(-2,-10),(8,-7),(9,0),(3,7),(-5,6)],RED,INK,1.4)
        cloth([(-6,-5),(-1,-8),(5,-6),(1,1),(-4,1)],RED_L)
        stitch([(5,-3),(3,4)],RED_D,.9)


def head(c,s,p,view,angle,expression):
    with c.part('head',p,key=(view,expression),degrees=angle):
        shape,poly,line,oval=scaled_local(c,p,1.15,1.10)
        side=view=='side';front=view=='front';mx=24 if side else 0 if front else 11
        # Neck and cheek ruff merge into the shoulder hump. Small ears, broad skull.
        ears=[(5,-32),(-25,-29)] if side else [(-31,-34),(31,-34)] if front else [(-31,-29),(29,-29)]
        for i,(x,y) in enumerate(ears):
            if s.elemental:
                rock(poly,line,x,y,9 if side and i==0 else 12,9 if side and i==0 else 11,i+31,False,side and i==0)
                poly([(x-4,y+1),(x,y-4),(x+4,y),(x+1,y+6)],'#211e20',None)
            else:
                oval(x,y,11,11,s.dark,INK,1.55);oval(x,y-1,8.5,8,s.base,None)
                oval(x+1,y+1,5.7,5.5,'#57392e',None)
                line([(x-7,y-4),(x-4,y-8),(x+2,y-8)],s.light,1.2)
        if front:
            # The frontal skull is a complete volume, not the profile's
            # back-of-head/muzzle silhouette with its muzzle moved to x=0.
            # Keep both outer cheeks and both sides of the heavy neck ruff.
            if s.elemental:
                outline=[(-42,-10),(-38,-25),(-26,-36),(-8,-40),(8,-40),(27,-36),
                         (39,-24),(43,-9),(45,5),(41,19),(29,30),(15,36),
                         (0,38),(-16,36),(-30,30),(-42,19),(-45,6)]
                poly(outline,COAL_D,INK,2.4)
                chunks=[(-26,-22,16,16),(0,-28,20,13),(26,-22,16,16),
                        (-32,-3,13,17),(32,-3,13,17),(-27,17,17,17),(27,17,17,17),
                        (-14,27,16,10),(14,27,16,10),(-5,-8,16,12)]
                for j,(x,y,rx,ry) in enumerate(chunks):
                    rock(poly,line,x,y,rx,ry,j+42,True)
            else:
                shape((-37,-20),((-28,-34),(-15,-38),(0,-37)),
                      ((17,-39),(32,-34),(38,-19)),
                      ((43,-10),(45,2),(42,12)),
                      ((42,24),(28,32),(14,35)),
                      ((4,39),(-6,39),(-16,35)),
                      ((-30,32),(-42,23),(-43,12)),
                      ((-46,0),(-43,-12),(-37,-20)),fill=s.base,w=2.1)
                # Full cheeks, with asymmetrical warm lighting but complete
                # anatomy. The lower ruff curves underneath the muzzle.
                shape((-40,2),((-35,10),(-25,13),(-19,12)),
                      ((-10,18),(10,20),(21,12)),
                      ((29,14),(36,8),(41,1)),
                      ((44,18),(31,29),(13,34)),
                      ((-6,39),(-28,30),(-37,20)),
                      ((-41,14),(-43,8),(-40,2)),fill=s.dark,edge=None)
                shape((-33,-19),((-24,-32),(-10,-35),(3,-33)),
                      ((19,-34),(33,-27),(35,-15)),
                      ((28,-19),(18,-12),(12,-11)),
                      ((0,-18),(-10,-10),(-20,-10)),
                      ((-30,-5),(-36,-7),(-33,-19)),fill=s.light,edge=None)
                for sign in (-1,1):
                    def M(x,y):return (sign*x,y)
                    poly([M(38,-5),M(35,4),M(28,8),M(30,14),M(23,15),
                          M(26,21),M(17,24),M(14,30),M(30,27),M(39,18),M(41,7)],
                         '#69422f' if sign==1 else '#754a33',None)
                    poly([M(36,-11),M(29,-8),M(25,-1),M(30,0),M(26,6),M(35,4),M(39,-3)],
                         '#a46c47' if sign==-1 else '#97603e',None)
                    for x,y in [(36,5),(31,14),(25,23),(36,15)]:
                        line([M(x-4,y-2),M(x,y),M(x-2,y+4)],s.dark,1.05)
                    fur_strokes(poly,line,sign*27,-5,8,15,14 if sign==-1 else 93,
                                s.base,'#c68c5e',s.dark,7)
                fur_strokes(poly,line,-2,-24,24,7,61,s.base,'#d39863',s.dark,9)
        else:
            if s.elemental:
                poly([(-41,-7),(-34,-26),(-17,-36),(4,-37),(24,-31),(34,-19),(35,-5),
                      (mx+23,3),(mx+25,14),(mx+10,27),(-5,34),(-29,29),(-41,15),(-46,4)],COAL_D,INK,2.4)
                for j,(x,y,rx,ry) in enumerate([(-29,-17,15,19),(-11,-25,20,15),(16,-23,20,17),
                     (-31,8,15,16),(-19,24,20,13),(11,21,21,13),(-7,-10,18,12)]):
                    rock(poly,line,x,y,rx,ry,j+42,True)
            else:
                # A broad grizzly head, a sagging jowl, and a coarse mane, not a teddy face.
                shape((-36,-16),((-29,-34),(-8,-38),(10,-34)),((25,-32),(34,-23),(34,-10)),
                      ((39,-3),(mx+25,4),(mx+23,17)),((mx+20,28),(9,34),(-7,34)),
                      ((-24,33),(-39,23),(-40,12)),((-48,4),(-42,-9),(-36,-16)),fill=s.base,w=2.1)
                poly([(-38,-1),(-46,5),(-39,10),(-42,17),(-33,17),(-35,24),(-25,23),(-26,31),
                      (-14,28),(-13,35),(4,32),(13,26),(-10,17),(-22,7)],s.dark,None)
                shape((-33,-17),((-26,-31),(-8,-35),(9,-30)),((24,-26),(27,-19),(22,-14)),
                      ((9,-10),(4,-12),(-5,-7)),((-18,-8),(-23,-1),(-29,4)),
                      ((-36,0),(-37,-10),(-33,-17)),fill=s.light,edge=None)
                shape((-25,4),((-16,-3),(-9,4),(-8,10)),((0,16),(-10,23),(-17,24)),
                      ((-27,20),(-30,12),(-25,4)),fill='#69422f',edge=None)
                fur_strokes(poly,line,-23,-9,16,20,14,s.base,'#d39863',s.dark,12)
                poly([(-34,-5),(-27,-11),(-16,-14),(-23,-6),(-19,-2),(-28,3),(-25,9),(-34,6)],'#a46c47',None)
                poly([(-32,11),(-26,6),(-18,10),(-15,17),(-20,15),(-22,23),(-28,17)],'#7b5039',None)
                fur_strokes(poly,line,-7,-23,19,8,61,s.base,'#d39863',s.dark,8)
        # Dished grizzly snout, wide soft nose, separate lower jaw and cheek.
        if side:
            muzzle=[(8,-5),(19,-12),(32,-9),(44,-2),(49,7),(45,15),(36,22),(16,19),(7,11)]
        else:
            muzzle=[(mx-23,3),(mx-16,-7),(mx-7,-11),(mx+9,-10),(mx+23,-1),
                    (mx+25,12),(mx+17,23),(mx-15,23),(mx-25,12)]
        if front:
            shape((-24,0),((-19,-9),(-9,-12),(0,-11)),((12,-12),(21,-8),(25,1)),
                  ((30,10),(27,20),(18,24)),((8,29),(-9,29),(-18,24)),
                  ((-28,20),(-31,10),(-24,0)),fill=s.muzzle,w=1.45)
            shape((-23,14),((-16,20),(-7,21),(0,21)),((10,21),(18,19),(25,13)),
                  ((24,23),(12,27),(0,27)),((-12,27),(-23,24),(-23,14)),
                  fill='#302b2a' if s.elemental else '#90613f',edge=None)
        else:
            poly(muzzle,s.muzzle,INK,1.4)
        poly([(mx-15,-1),(mx-5,-8),(mx+12,-7),(mx+17,1),(mx+8,8),(mx-10,6)],s.muzzle_light,None)
        if s.elemental:
            line([(mx-18,2),(mx-12,7),(mx-14,15)],'#211e20',1.1)
            line([(mx-18,2),(mx-12,7)],'#84736a',.75)
        else:
            for x,y in [(mx-16,8),(mx-10,7),(mx-14,12),(mx+8,8),(mx+14,10)]:
                oval(x,y,.85,.8,'#795539',None)
            line([(mx-18,20),(mx-7,25),(mx+8,25)],'#8b603e',1.35)
        nx=mx+15 if side else mx+3 if not front else mx
        shape((nx-11,0),((nx-12,-5),(nx-5,-7),(nx+2,-6)),((nx+11,-7),(nx+13,-2),(nx+10,2)),
              ((nx+8,7),(nx+3,9),(nx,10)),((nx-6,8),(nx-10,5),(nx-11,0)),fill='#221e20',w=1.2)
        poly([(nx-8,-2),(nx-4,-4),(nx+5,-4),(nx+8,-1),(nx,-1)],'#82716a' if s.elemental else '#665453',None)
        line([(nx,8),(nx-1,13)],INK,1.4)
        if expression in ('talk','angry'):
            poly([(mx-16,13),(mx+3,13),(mx+20,10),(mx+17,21),(mx+7,28),(mx-7,25),(mx-16,19)],
                 '#2b1b1c' if not s.elemental else '#6d2d1c',INK,1.35)
            for x in [mx+11,mx-8]:poly([(x-3,13),(x+3,13),(x+1,20)],'#e0c39b' if not s.elemental else COAL_H,None)
            line([(mx-6,22),(mx+3,24),(mx+11,22)],'#b46f56' if not s.elemental else '#f59641',1.4)
        else:
            line([(mx-16,12),(mx-7,17),(mx+5,16),(mx+18,10)],INK,1.65)
            line([(mx-12,17),(mx-7,20),(mx+3,19)],'#79573d' if not s.elemental else '#57504e',1.)
        eyes=[(16,-15,6.0)] if side else [(-15,-15,6.0),(15,-15,6.)] if front else [(-10,-15,6.2),(23,-15,4.0)]
        for x,y,r in eyes:
            if expression=='closed':line([(x-r,y),(x,y+1),(x+r,y-1)],INK,1.9)
            else:
                poly([(x-r,y-1),(x-.5*r,y-3),(x+r,y-2),(x+r-1,y+2),(x-1,y+4),(x-r+1,y+3)],
                    '#fca446' if s.elemental else '#bca16a',INK,1.)
                oval(x+1,y+.2,1.9,2.5,'#231e1c',None)
                oval(x+1.4,y-1.2,.68,.74,'#ffdf9d' if s.elemental else '#ead2a4',None)
            # Heavy expressive brow. Brow mass casts a shadow over the small eye.
            rise=-3 if expression=='angry' else -6 if side else -6 if x>mx else -4
            poly([(x-r-5,y-5),(x-r-1,y-10),(x+1,y-9),(x+r+4,y+rise),
                  (x+r+1,y-1),(x-1,y-3),(x-r-2,y-2)],COAL_D if s.elemental else s.dark,None)
            line([(x-r-2,y-8),(x-1,y-10),(x+r+2,y+rise-2)],COAL_L if s.elemental else '#c48d5c',1.2)
        if s.elemental:
            line([(-16,-28),(-12,-23),(-17,-18)],'#be572d',1.15)
        else:
            # A short hand-rolled cigar held at the corner of the mouth.
            cx=mx+13 if not front else 11; cy=13
            poly([(cx-2,cy-2),(cx+20,cy-6),(cx+24,cy-3),(cx+23,cy+2),(cx,cy+4)],'#71442e',INK,1.0)
            line([(cx+2,cy),(cx+18,cy-3)],'#a57044',1.2)
            poly([(cx+19,cy-6),(cx+24,cy-4),(cx+25,cy),(cx+22,cy+2),(cx+20,cy+1)],'#655552',None)
            line([(cx+23,cy-3),(cx+24,cy)],'#d5753e',1.0)


def baron_arm(c,s,name,a,b,ra,rb,far,upper,view):
    """Soft overlapping fur volumes with a real shoulder and elbow.

    Keep the standard part-local +y bone convention, fixed reference length
    and IK endpoints; only the local artwork differs from the mineral limbs.
    """
    dx,dy=sub(b,a)
    L=48.
    color=s.far if far else s.base
    light=s.far_light if far else s.light
    shade='#4c352c' if far else '#754934'
    mid='#704a35' if far else '#a36a45'
    sign=-1 if view!='side' and name.startswith('far') else 1
    with c.part(name,key=('fur_arm',ra,rb,far,upper,sign),at=a,
                degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.5,math.hypot(dx,dy))/L):
        if c.cached:return
        sh,po,li,_=local(c,(0,0))
        def M(q):return (sign*q[0],q[1])
        def shape(a,*segments,**kw):sh(M(a),*[tuple(M(q) for q in seg) for seg in segments],**kw)
        def poly(points,*args,**kw):po([M(q) for q in points],*args,**kw)
        def line(points,*args,**kw):li([M(q) for q in points],*args,**kw)
        def curve(a,segments,color,w):line(bezier_segments(a,segments,samples=10),color,w)
        if upper:
            # A round deltoid, full triceps, and a soft elbow cap. The
            # exterior contours end before the overlapping distal edge.
            start=(-ra*.69,-8)
            outer=[((-ra*.96,-2),(-ra*.96,12),(-ra*.88,21)),
                   ((-ra*.81,32),(-rb*.93,40),(-rb*.81,L+4))]
            # Use the same Beziers for paint and ink so rotation cannot expose
            # a detached outline at the bent elbow or shoulder.
            cap=((-rb*.40,L+12),(rb*.40,L+12),(rb*.79,L+4))
            inner=[((rb*.91,43),(ra*.77,27),(ra*.81,15)),
                   ((ra*.84,4),(ra*.65,-11),(ra*.28,-14)),
                   ((-ra*.08,-20),(-ra*.48,-17),start)]
            shape(start,*outer,cap,*inner,fill=color,edge=None)
            curve(start,outer,INK,1.8)
            curve((rb*.79,L+4),inner,INK,1.8)
            shape((-ra*.67,3),((-ra*.75,13),(-ra*.64,30),(-rb*.48,40)),
                  ((-rb*.29,42),(-rb*.14,38),(-rb*.25,31)),
                  ((-ra*.36,18),(-ra*.19,11),(ra*.05,6)),
                  ((ra*.13,-6),(-ra*.36,-9),(-ra*.67,3)),fill=light,edge=None)
            shape((ra*.56,0),((ra*.73,10),(ra*.72,23),(rb*.65,35)),
                  ((rb*.66,44),(rb*.50,51),(rb*.37,55)),
                  ((rb*.32,43),(ra*.33,24),(ra*.32,13)),
                  ((ra*.36,7),(ra*.46,4),(ra*.56,0)),fill=shade,edge=None)
            # Mineral deposits form a crown at the shoulder and taper into
            # fur instead of covering the whole arm like a separate sleeve.
            for i,(x,y,rx,ry) in enumerate([(-ra*.28,3,ra*.62,ra*.49),
                    (ra*.22,7,ra*.44,ra*.38),(-ra*.50,17,ra*.31,ra*.28),
                    (-ra*.18,23,ra*.24,ra*.19)]):
                rock(poly,line,x,y,rx,ry,71+i,False,far)
            for x,y in [(-ra*.65,25),(-ra*.47,33),(-ra*.20,30),(ra*.28,25),(ra*.42,34)]:
                line([(x-3,y-2),(x,y+1),(x-2,y+5)],mid,1.05)
        else:
            # Strong forearm tapers into the wrist; the upper piece covers
            # the open proximal cap. There is no black bar across the elbow.
            start=(-ra*.80,-8)
            outer=[((-ra*.98,4),(-ra*.92,16),(-ra*.77,25)),
                   ((-rb*.95,35),(-rb*.76,43),(-rb*.75,L+4))]
            inner=[((rb*.92,40),(ra*.67,28),(ra*.73,16)),
                   ((ra*.83,7),(ra*.85,-1),(ra*.75,-8))]
            top=((ra*.32,-18),(-ra*.40,-18),start)
            shape(start,*outer,((-.34*rb,L+9),(.33*rb,L+9),(.75*rb,L+4)),*inner,top,
                  fill=color,edge=None)
            curve(start,outer,INK,1.7)
            curve((rb*.75,L+4),inner,INK,1.7)
            curve((ra*.75,-8),[top],shade,1.4)
            shape((-ra*.56,-2),((-ra*.73,11),(-ra*.60,26),(-rb*.43,35)),
                  ((-rb*.26,40),(-rb*.04,40),(rb*.08,36)),
                  ((rb*.15,23),(ra*.20,8),(ra*.08,2)),
                  ((-ra*.08,-3),(-ra*.33,-5),(-ra*.56,-2)),fill=light,edge=None)
            shape((ra*.49,1),((ra*.67,11),(ra*.62,25),(rb*.59,36)),
                  ((rb*.57,45),(rb*.45,49),(rb*.11,50)),
                  ((rb*.04,40),(ra*.31,25),(ra*.28,12)),
                  ((ra*.25,6),(ra*.35,2),(ra*.49,1)),fill=shade,edge=None)
            for x,y in [(-ra*.45,8),(-ra*.45,18),(-ra*.26,26),(ra*.16,17),(ra*.29,30)]:
                line([(x-3,y-2),(x,y+1),(x-2,y+5)],mid,1.0)
            rock(poly,line,-rb*.37,35,rb*.43,rb*.43,75,False,far)
            rock(poly,line,rb*.27,42,rb*.33,rb*.29,76,False,far)


def limb_segment(c,s,name,a,b,ra,rb,far,kind,upper):
    color=s.far if far else s.base
    light=s.far_light if far else s.light
    if kind=='leg' and not s.elemental:
        color='#3a3030' if far else '#4e3d37';light='#6c5143' if far else '#866450'
    def details(scene,L):
        shape,poly,line,oval=local(scene,(0,0))
        if s.elemental:
            # Draw the fragments inside the limb. The joint cap remains under its neighbor.
            chunks=[(-ra*.32,L*.13,ra*.68,L*.31),(ra*.36,L*.24,ra*.59,L*.25),
                    (-ra*.18,L*.48,ra*.75,L*.30),(rb*.30,L*.77,rb*.66,L*.25),
                    (-rb*.35,L*.88,rb*.53,L*.22)]
            for j,(x,y,rx,ry) in enumerate(chunks):
                rock(poly,line,x,y,rx,ry,j+(51 if upper else 62),True,far)
        else:
            line([(-ra*.38,L*.12),(-rb*.4,L*.47),(-rb*.2,L*.76)],'#382e2c',1.5)
    bone(c,name,a,b,ra,rb,color,None, '#32282a' if not s.elemental else '#252022',bulk=1.19,reference_length=(48. if kind=='arm' else 30.),
         detail=details,detail_key=(s,kind,far,upper))


def paw(c,s,name,p,view,angle,far,foot=False):
    with c.part(name,p,key=(view,far,foot),degrees=angle):
        shape,poly,line,oval=scaled_local(c,p,1.20 if foot else 1.26,1.0 if foot else 1.10)
        fill=s.far if far else s.base; light=s.far_light if far else s.light
        if foot:
            if view=='front':
                shape((-13,-8),((-6,-14),(9,-12),(14,-7)),((19,-3),(20,8),(14,11)),
                      ((6,14),(-8,14),(-15,11)),((-20,7),(-18,-3),(-13,-8)),fill=fill,w=1.6)
                toes=[(-12,8),(-5,9),(3,9),(11,8)]
                if s.elemental:rock(poly,line,0,-1,15,10,84,True,far)
                else:shape((-13,0),((-9,-6),(9,-6),(13,0)),((14,6),(1,6),(-9,4)),((-11,3),(-13,3),(-13,0)),fill=light,edge=None)
            else:
                shape((-13,-9),((-7,-14),(4,-13),(13,-9)),((18,-6),(30,-1),(30,7)),
                      ((31,12),(20,13),(12,13)),((1,13),(-12,13),(-15,9)),
                      ((-18,5),(-17,-5),(-13,-9)),fill=fill,w=1.6)
                toes=[(10,9),(17,9),(24,8)]
                if s.elemental:
                    rock(poly,line,1,-2,15,10,85,True,far);rock(poly,line,17,4,10,7,86,False,far)
                else:
                    shape((-12,-1),((-6,-7),(2,-7),(11,-2)),((19,1),(20,4),(11,6)),
                          ((2,6),(-7,5),(-12,-1)),fill=light,edge=None)
            for x,y in toes:
                line([(x-3,y-3),(x-4,y+1)],s.dark,.85)
                poly([(x-2,y-2),(x+2,y-2),(x+4,y+2),(x+1,y+5),(x-1,y+4)],
                    COAL_H if s.elemental else '#ceb795',INK,.8)
            return
        if not s.elemental:
            # Fur covers the wrist, so there is no circular glove cuff.
            # Five articulated digits are implied by the thumb and four claws.
            start=(-12,-12)
            outside=[((-16,-8),(-17,5),(-17,14)),
                     ((-17,22),(-10,26),(-4,24)),
                     ((-1,27),(4,27),(7,24)),
                     ((13,26),(17,20),(17,13)),
                     ((17,4),(14,-7),(12,-12))]
            shape(start,*outside,((5,-16),(-6,-16),start),fill=fill,edge=None)
            line(bezier_segments(start,outside,samples=10),INK,1.55)
            shape((-12,-5),((-8,-9),(1,-9),(7,-5)),
                  ((12,-1),(11,8),(5,12)),
                  ((-1,16),(-10,13),(-12,8)),
                  ((-14,4),(-14,-1),(-12,-5)),fill=light,edge=None)
            for i,x in enumerate((-11,-4,3,10)):
                line([(x-3,13),(x-2,19)],s.dark,1.0)
                shape((x-2.5,20),((x-1,17),(x+3,18),(x+3.5,21)),
                      ((x+5,25),(x+3,29),(x+1,31-i*.5)),
                      ((x+1,27),(x-1.5,24),(x-2.5,20)),
                      fill='#bca17f',edge=INK,w=.95)
                line([(x,21),(x+1.5,24),(x+1.7,27)],'#edcfaa',.75)
            thumb=1 if view=='front' and name.startswith('near') else -1
            shape((thumb*10,-4),((thumb*17,-3),(thumb*20,2),(thumb*18,9)),
                  ((thumb*17,13),(thumb*13,15),(thumb*11,10)),
                  ((thumb*10,5),(thumb*8,1),(thumb*10,-4)),fill=fill,w=1.1)
            line([(thumb*13,0),(thumb*16,5),(thumb*15,9)],light,.95)
            for x,y in [(-7,-5),(2,-3),(-8,7),(5,7)]:
                line([(x-2,y-2),(x,y),(x-1,y+3)],s.base,.9)
            return
        # Local +y is along the forearm. The four claws stay on the distal edge.
        shape((-11,-9),((-16,-4),(-18,9),(-16,17)),((-15,25),(-6,27),(0,24)),
              ((8,26),(17,22),(17,11)),((18,2),(14,-6),(10,-9)),
              ((2,-13),(-5,-12),(-11,-9)),fill=fill,w=2.)
        if s.elemental:
            rock(poly,line,-6,4,11,12,1,True,far);rock(poly,line,7,11,10,10,2,True,far)
        else:
            shape((-10,-5),((-1,-9),(9,-5),(11,2)),((10,8),(2,13),(-7,12)),
                  ((-12,7),(-13,0),(-10,-5)),fill=light,edge=None)
        for i,x in enumerate((-10,-3,4,11)):
            line([(x,14),(x-1,20)],s.dark,1.15)
            poly([(x-3,20),(x+2,19),(x+4,24),(x+1,33-i*.7),(x-2,27)],
                 COAL_H if s.elemental else '#ceba96',INK,1.)
            line([(x,22),(x+1,26)],'#a49d94' if s.elemental else '#f0ddba',.75)
        thumb=1 if view=='front' and name.startswith('near') else -1
        # Broad bear paw, little visible thumb rather than a human fist.
        shape((thumb*10,-3),((thumb*18,-2),(thumb*21,4),(thumb*18,10)),
              ((thumb*16,15),(thumb*12,16),(thumb*10,11)),
              ((thumb*7,8),(thumb*8,1),(thumb*10,-3)),fill=fill,w=1.2)
        if not s.elemental:
            line([(thumb*15,2),(thumb*17,6),(thumb*15,10)],light,1.3)



def pose_scene(s,view,anim,t,change=None):
    cy=math.tau*t
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    load=strike=notice=hurt=dead=0.
    if anim=='notice':notice=track(t,[(0,0),(.5,1),(1,.85)])
    if anim=='windup':load=track(t,[(0,0),(.65,1),(1,1)])
    if anim=='attack_side':
        load=0.
        strike=track(t,[(0,.92),(.11,1),(.22,.89),(.50,.48),(1,0)])
    if anim=='hit':hurt=math.sin(math.pi*t)
    if anim=='death':dead=track(t,[(0,0),(.28,.20),(.82,1),(1,1)])
    if anim=='death_idle':dead=1.
    f=s.scale if change is None else lerp(BARON.scale, ELEMENTAL.scale, change.coal)
    pitch=(3+6*(anim=='run')-13*load+17*strike-6*notice-14*hurt+77*dead) if view=='side' else 0.
    bob=(2.0*math.cos(2*cy) if gait else 1.25*math.sin(cy)) if not (load or strike or dead) else 0.
    hip=(-4*load+8*strike,-61*f+bob+5*load+4*strike+3*hurt+37*dead)
    if change is not None:
        pitch += 13 * change.brace - 8 * change.heave
        hip = add(hip, (-4 * change.brace, 15 * change.brace - 1.4 * change.heave))
    c=ImpScene((s.target,s),FRAME_SIZE,ORIGIN)

    def paint(lo, hi, draw, *, rising=False):
        if change is None:
            draw(s)
        else:
            amount = min(1., max(0., (change.coal - lo) / (hi - lo)))
            paint_material(c, amount, draw, rising=rising)

    # Both forms share the same joint contract; the content catalog sets their world-space heights.
    def T(x,y):return add(hip,rot((x,y),pitch))
    front=view=='front'; side=view=='side'
    def leg_goal(near):
        hx=(-35 if near else 35) if front else (-27 if near else 29) if not side else (-18 if near else 19)
        fx=(-43 if near else 43) if front else (-30 if near else 38) if not side else (-20 if near else 22)
        depth=0 if near or front else 8
        dx,dy=gait.foot_offset(t,0 if near else .5) if gait else (0.,0.)
        goal=(fx+dx+(17 if near else -10)*strike+(35 if near else -25)*dead,-12-depth-dy)
        length=25.2*f*(.92 if depth else 1.)
        return hx,depth,dy,goal,length
    if gait:
        # Lower the pelvis just enough for both contact goals to be reachable.
        # The fixed bone lengths and shared gait still determine the knee.
        drop=0.
        for near in (False,True):
            hx,depth,dy,goal,length=leg_goal(near)
            root=T(hx,2)
            dx=goal[0]-root[0]
            reach_y=math.sqrt(max(0.,(2*length-.1)**2-dx**2))
            drop=max(drop,goal[1]-root[1]-reach_y)
        hip=(hip[0],hip[1]+drop)
    def leg(near):
        name=('near' if near else 'far')+'_leg'
        hx,depth,dy,goal,length=leg_goal(near)
        root=T(hx,2)
        mid,tip=two_bone_ik_points(root,goal,length,length,1 if not front else (-1 if near else 1),extension_margin=.1)
        far = not near and not front
        delay = 0. if near else .05
        paint(.51 + delay, .82 + delay,
              lambda form: limb_segment(c,form,name+'_lower',mid,tip,20,17,far,'leg',False))
        paint(.39 + delay, .70 + delay,
              lambda form: limb_segment(c,form,name+'_upper',root,mid,29,20,far,'leg',True))
        paint(.69 + delay, .92 + delay,
              lambda form: paw(c,form,name+'_foot',tip,view,-5*dead-3*(dy>5),far,True))
    def arm(near):
        name=('near' if near else 'far')+'_arm'
        sx=(-66 if near else 66) if front else (-61 if near else 57) if not side else (-37 if near else 35)
        if front or not side:
            gx=(-100 if near else 100) if front else (-88 if near else 92)
            gy=-15
        else:
            gx=(-40 if near else 45)+(-32 if near else 9)*load+(153 if near else -13)*strike
            gy=-15-62*load-47*strike-9*notice+10*hurt
            if gait:gx+=(17 if near else -17)*math.sin(cy)
            if anim=='talk' and near:gx+=20+5*math.sin(cy);gy-=24
            if dead:gx+=24*dead;gy+=16*dead
            if change is not None:
                gx += (26 if near else 20) * change.brace
                gx += (38 if near else -27) * change.heave
                gy -= (51 if near else 32) * change.brace + 18 * change.heave
        root=T(sx+(36*strike if side and near else 0),-120+8*strike);goal=T(gx,gy-4-18*strike)
        mid,tip=two_bone_ik_points(root,goal,55*f,55*f,-1 if near or side else 1,extension_margin=.12)
        far=not near and not front
        def lower(form):
            if form.elemental:
                limb_segment(c,form,name+'_lower',mid,tip,33,25,far,'arm',False)
            else:
                baron_arm(c,form,name+'_lower',mid,tip,29,21,far,False,view)

        def upper(form):
            if form.elemental:
                limb_segment(c,form,name+'_upper',root,mid,40,33,far,'arm',True)
            else:
                baron_arm(c,form,name+'_upper',root,mid,35,29,far,True,view)

        delay = 0. if near else .13
        paint(.26 + delay, .58 + delay, lower)
        paint(.09 + delay, .42 + delay, upper)
        dx,dy=sub(tip,mid)
        paint(.40 + delay, .72 + delay,
              lambda form: paw(c,form,name+'_hand',tip,view,math.degrees(math.atan2(-dx,dy)),far))
    leg(False);leg(True)
    if not front:arm(False)
    paint(.05, .77, lambda form: torso(c,form,hip,view,pitch))
    nx,ny=neckwear_anchor(s,view)
    sx,sy=torso_scale(s)
    tx,ty=nx*sx,ny*sy
    if change is not None:
        bx,by = neckwear_anchor(BARON,view)
        ex,ey = neckwear_anchor(ELEMENTAL,view)
        tx = lerp(bx * torso_scale(BARON)[0], ex * torso_scale(ELEMENTAL)[0], change.coal)
        ty = lerp(by * torso_scale(BARON)[1], ey * torso_scale(ELEMENTAL)[1], change.coal)
    tp=T(tx,ty)
    sway=(-6*strike+3*load+1.6*math.sin(cy)) if gait or anim=='idle' or strike or load else 0.
    if change is not None:
        sway += change.flick
    paint(.62, .89, lambda form: tie(c,form,tp,view,pitch,sway))
    if front:arm(False)
    arm(True)
    expression='closed' if hurt>.65 or dead>.65 or (anim=='idle' and .78<t<.9) else 'angry' if load>.4 or strike>.3 else 'talk' if anim=='talk' and math.sin(cy*2)>0 else 'neutral'
    hp=T(28 if side else 0 if front else 14,-155 if front else -151)
    head_angle = pitch-8*notice-8*hurt+5*strike
    if change is not None:
        head_angle += 6 * change.brace - 11 * change.heave
        expression = 'closed' if change.brace > .73 else 'angry' if change.heave > .56 else 'neutral'
    paint(.23, .67, lambda form: head(c,form,hp,view,head_angle,expression), rising=True)
    return c,dead


def _render(s,view,anim,t):
    c,dead=pose_scene(s,view,anim,t)
    return finish(c,ORIGIN[1]+1,dead)


def shed_coal(c, t, forming):
    """Cast small flakes from the shoulder and chest."""
    rng = random.Random(401)
    for index in range(9):
        left = index % 2 == 0
        direction = -1 if left else 1
        x = rng.uniform(-73, -45) if left else rng.uniform(38, 71)
        y = rng.uniform(-220, -129)
        born = rng.uniform(.44, .60) if forming else rng.uniform(.24, .52)
        travel = rng.uniform(40, 86)
        lift = rng.uniform(24, 66)
        phase = (t - born) / (.28 if forming else .42)
        if not 0. < phase < 1.:
            continue
        size = (3 if forming else 5) - int(3 * phase)
        x += direction * (8 + travel * phase)
        y += -lift * phase + 104 * phase**2
        with c.part(f'shed_{index}', (x,y), key=(size,forming), degrees=direction * 195 * phase):
            _,poly,line,_ = local(c,(x,y))
            rock(poly,line,0,0,size,size*.65,index+91,forming)
            if forming and phase < .55:
                line([(-size*.6,0),(-size*.15,-size*.55),(size*.4,-size*.29)], EMBER_L, .95)


def render_change(s, t):
    change = Change.at(t, s.elemental)
    c,_ = pose_scene(s,'side','transform',0.,change)
    shed_coal(c,t,s.elemental)
    return c.finish()


def render_frame(s,row,i,n):
    if row=='transform':
        return render_change(s, phase(i,n,False))
    if row=='turnaround':
        # The two shoulders have the same coal deposits and clothing geometry.
        # Reflect the right-facing art only where there is no one-sided feature.
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=_render(s,view,'idle',0.)
        return reflect(im,BODY_BOX) if i<2 else im
    return _render(s,'side',row,phase(i,n,row in LOOPS))


def _render_frame(row,i,n):return render_frame(BARON,row,i,n)


PARENTS={'head':'torso','tie':'torso'}
for side in ('near','far'):
    for kind,end in (('arm','hand'),('leg','foot')):
        name=side+'_'+kind
        PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_'+end:name+'_lower'})


def render_variant(s,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    fn=lambda a,i,n:render_frame(s,a,i,n)
    transform={}
    box=BODY_BOX if not s.elemental else (114,62,334,332)
    out=build_sheet(target=s.target,rows=ROWS,render_fn=fn,out_dir=out_dir,frame_size=FRAME_SIZE,
        auto_crop=False,actor_metadata=actor_metadata(s),body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),
        animation_key_map={a:a for a,_,_ in ROWS},pose_bodies='authored',sits_on_ground=True,
        parts=True,frame_transform_out=transform,track_parents=PARENTS,tween_rows=TWEENS,
        row_looping={a:a in LOOPS for a,_,_ in ROWS})
    parts=publish_rig_flipbook(s.target,ROWS,fn,out,transform,out_dir,
        tween_rows=TWEENS,track_parents=PARENTS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


def render(out_dir,**opts):return render_variant(BARON,out_dir,**opts)
