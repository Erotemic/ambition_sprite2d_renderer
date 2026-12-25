"""The Patent Troll of Capital: the bridge troll's body in a suit that does not fit.

He owns the idea of a bridge, so he does not need the bridge. He claims a thing
with a rubber stamp the size of a hammer. ``troll`` has the rig and the moves.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring.rig import add, rotate_point as rot, smooth_track
from ...core.measure import body_metrics_for_box
from ...core.slash_envelope import convex_hull
from . import troll as T
from ._rat_parts import limb_segment
from .troll import INK, line, shape

TARGET_NAME = 'patent_troll'
FRAME_SIZE, BODY_BOX = T.FRAME_SIZE, T.BODY_BOX
CX, GROUND = T.CX, T.GROUND
ROWS, BASE_ROWS, MIRROR_OF = T.ROWS, T.BASE_ROWS, T.MIRROR_OF

SUIT, SUIT_L, SUIT_D, STRIPE = '#46516f', '#5e6b8d', '#30384f', '#8f9cbd'
SUIT_FAR, SUIT_FAR_L = '#353e56', '#46516c'
TROUSER, TROUSER_L = '#3b4460', '#505b7b'
SHIRT, SHIRT_D = '#efe8d6', '#c9bfa9'
TIE, TIE_D = '#c1443c', '#8b2f31'
HAT, HAT_L, HAT_D = '#33343f', '#565866', '#23242c'
GOLD, GLASS = '#d9b25a', '#dbe6e2'
CASE, CASE_L, CASE_D = '#8c4a38', '#b46b4f', '#62332b'
PAPER, PAPER_D = '#f3ecd9', '#c8bda3'
WOOD, WOOD_L, WOOD_D = '#b0733f', '#d79b60', '#7c4e2e'
RUBBER, INKPAD = '#5d2b2e', '#d8423a'

#: The stamp in its own frame: the grip is at the origin, the face is at +y.
STAMP_FACE = 47.
STAMP_BLOCK = [(-21., 28.), (21., 28.), (23., STAMP_FACE), (-23., STAMP_FACE)]
SWEEP_CONTACT, SLAM_CONTACT = T.SWEEP_CONTACT, T.SLAM_CONTACT
#: The frames that show the mark of the stamp.
MARK_FRAMES = (9, 10, 11, 12)
LETTERS = {
    'M': [[(0,10),(0,0),(4,6),(8,0),(8,10)]], 'I': [[(1,0),(5,0)],[(3,0),(3,10)],[(1,10),(5,10)]],
    'N': [[(0,10),(0,0),(8,10),(8,0)]], 'E': [[(7,0),(0,0),(0,10),(7,10)],[(0,5),(5,5)]],
}

ACTOR_METADATA = {
    **T.ACTOR_METADATA,
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Patent Troll'},
    'body': {**T.ACTOR_METADATA['body'], 'traits': ['business', 'troll', 'humanoid', 'heavy']},
    'tags': ['business', 'troll', 'humanoid', 'heavy'],
    'authoring_description': 'The bridge troll in a tight pinstripe suit, a small bowler hat, pince-nez and spats on '
                             'bare feet. He carries a full briefcase and a rubber stamp as large as a hammer.',
    'gameplay_description': 'A heavy biped. He slams the stamp down in front of him, or thrusts it forward from a run.',
}


def suit_colors(near):
    return (SUIT, SUIT_L) if near else (SUIT_FAR, SUIT_FAR_L)


def stamp_angle(pose):
    """The direction of the stamp's face. 0 is down, 180 is up, 270 is forward."""
    row, t = pose['row'], pose['t']
    if row == 'slam':
        return smooth_track(t, [(0,0),(.36,152),(.50,160),(.60,300),(.66,360),(1,360)])
    if row == 'attack_side':
        return smooth_track(t, [(0,0),(.18,105),(.24,110),(.34,276),(.47,276),(.82,360),(1,360)])
    if row == 'raise_fist':
        return 156.*pose['wind']
    if row == 'talk':
        return 232.+16.*math.sin(math.tau*t)
    if row == 'sit_idle':
        return 164.
    if row == 'block':
        return 236.
    if row in ('jump', 'fall'):
        return 24.
    if row in ('walk', 'run'):
        return 9.*math.cos(math.tau*t) if pose['view'] == 'side' else 0.
    return 0.


def paint_stamp(c):
    """A turned handle, a brass collar and a block with a red rubber face."""
    shape(c, [(-9,20),(9,20),(16,24),(20,30),(-20,30),(-16,24)], WOOD_D, INK, 1.8)
    c.poly([(-21,28),(21,28),(23,41),(-23,41)], WOOD, INK, 2.1)
    c.poly([(-19,30),(-3,30),(-4,39),(-21,39)], WOOD_L, None)
    c.poly([(-23,41),(23,41),(23,STAMP_FACE-2),(-23,STAMP_FACE-2)], RUBBER, INK, 1.7)
    c.poly([(-22,STAMP_FACE-3),(22,STAMP_FACE-3),(22,STAMP_FACE),(-22,STAMP_FACE)], INKPAD, INK, 1.1)
    shape(c, [(-6,-12),(6,-12),(5,-2),(7,8),(6,22),(-6,22),(-7,8),(-5,-2)], WOOD, INK, 1.9)
    c.line([(-2.5,-9),(-2,2),(-3,18)], WOOD_L, 2.2)
    c.poly([(-8,17),(8,17),(8,22),(-8,22)], GOLD, INK, 1.3)
    shape(c, [(-9,-15),(-7,-22),(0,-25),(7,-22),(9,-15),(5,-10),(-5,-10)], WOOD, INK, 1.9)
    c.line([(-5,-17),(-3,-21),(1,-22)], WOOD_L, 1.9)


def paint_case(c):
    """A briefcase that no longer closes over its papers."""
    for pts in ([(-19,3),(-15,-9),(-3,-6),(-5,6)], [(-4,4),(1,-11),(13,-8),(9,6)], [(6,4),(14,-7),(22,-2),(18,7)]):
        c.poly(pts, PAPER, INK, 1.2)
        (x0,y0),(x1,y1) = pts[1], pts[2]
        c.line([(x0,y0+4),(x1-2,y1+4)], PAPER_D, 1.)
    c.line([(-7,4),(-6,-3),(6,-3),(7,4)], CASE_D, 3.4)
    shape(c, [(-25,5),(-10,3),(10,3),(25,5),(26,18),(25,33),(8,35),(-8,35),(-25,33),(-26,18)], CASE, INK, 2.1)
    shape(c, [(-22,8),(-6,6),(4,7),(2,14),(-20,16)], CASE_L, None)
    c.line([(-25,18),(25,18)], CASE_D, 1.6)
    for x in (-13, 13):
        c.poly([(x-3,14),(x+3,14),(x+3,21),(x-3,21)], GOLD, INK, 1.1)


def skin(side):
    return (T.SKIN, T.SKIN_LIGHT, T.SKIN_DEEP) if side else (T.FAR, T.FAR_LIGHT, T.SKIN_DEEP)


def paint_stamp_hand(c, side):
    """The back of a hand on a knob: four fingers down the handle, one thumb."""
    col, light, dark = skin(side)
    shape(c, [(11,0),(19,4),(22,12),(20,21),(15,24),(11,17)], col, INK, 1.8)
    for x, end in ((11.2,25.),(-11.2,25.),(-3.9,30.),(4.1,30.)):
        shape(c, [(x-4.1,9),(x+4.1,9),(x*.90+3.9,end-4),(x*.90+1.8,end),(x*.90-1.8,end),(x*.90-3.9,end-4)], col, INK, 1.7)
        c.line([(x*.95-1.4,15),(x*.92-1.4,end-6)], light, 1.7)
        c.line([(x*.93-2.4,20),(x*.93+2.4,20)], dark, 1.)
    shape(c, [(-11,-8),(11,-8),(15,0),(16,9),(11,14.5),(4,13),(-4,13),(-11,14.5),(-16,9),(-14,0)], col, INK, 2.)
    shape(c, [(-9,-4),(5,-5),(9,1),(5,8),(-8,8),(-11,3)], light, None)
    for x in (-7.5, 0., 7.5):
        c.line([(x,12),(x*.9,6)], dark, 1.2)


def paint_case_hand(c, side):
    """The palm side of a hand hooked under a handle: the fingertips come up."""
    col, light, dark = skin(side)
    shape(c, [(-10,-8),(10,-8),(15,0),(17,10),(14,20),(0,22),(-14,20),(-17,10),(-14,0)], col, INK, 2.)
    shape(c, [(-8,-3),(6,-4),(10,3),(4,8),(-9,7)], light, None)
    for x in (-11.4, -3.8, 3.8, 11.4):
        shape(c, [(x-3.9,24),(x-4,15),(x-2,10),(x+2,10),(x+4,15),(x+3.9,24),(x,27)], col, INK, 1.6)
        c.oval((x,14.5), 2.2, 2.4, T.NAIL, INK, .8)
    shape(c, [(-15,1),(-21,7),(-20,15),(-14,17),(-10,10)], col, INK, 1.8)


def paint_sheet(c, folded):
    c.poly([(-8,-10),(8,-10),(8,10),(-8,10)] if not folded else [(-9,-5),(6,-8),(9,5),(-6,8)], PAPER, INK, 1.2)
    for y in ((-5,-1,3) if not folded else (-2,2)):
        c.line([(-5,y),(4,y-(1 if folded else 0))], PAPER_D, 1.)
    if not folded:
        c.disk((4,7), 2.1, INKPAD, None)


class PatentTroll(T.Dress):
    module = sys.modules[__name__]
    two_fists = False
    near_rest = (-22., 6.)
    sweep_to = (66., -45.)
    slam_height = 59.

    def torso(self, c, root, pitch, view):
        with c.part('torso', at=root, degrees=pitch, key=('torso', view)):
            if view == 'front':
                outline = [(-32,10),(-45,-8),(-44,-39),(-62,-66),(-59,-90),(-40,-105),(-18,-107),(0,-102),
                           (18,-107),(40,-105),(59,-90),(62,-66),(44,-39),(45,-8),(32,10),(0,17)]
                shape(c, outline, SUIT, INK, 2.6)
                for s in (-1, 1):
                    shape(c, [(s*52,-64),(s*43,-41),(s*41,-14),(s*31,-4),(s*27,-26),(s*30,-49)], SUIT_D, None)
                    for x in (26, 36, 46):
                        c.line([(s*x,-100+(x-26)*.5),(s*(x-4),-60),(s*(x-8 if x>30 else x-3),-6)], STRIPE, 1.)
                c.poly([(-19,-104),(19,-104),(13,-70),(4,-40),(0,-32),(-4,-40),(-13,-70)], SHIRT, INK, 1.4)
                self.tie(c, [(-5,-92),(5,-92),(8,-60),(0,-45),(-8,-60)], (0,-96))
                for s in (-1, 1):
                    c.poly([(s*19,-106),(s*31,-92),(s*25,-80),(s*30,-74),(s*3,-33),(s*8,-64)], SUIT_L, INK, 1.5)
                button = (0, -27)
            else:
                q = view == 'quarter'; w = 49 if q else 38
                outline = [(-w*.63,12),(-w*.92,-13),(-w*.90,-35),(-w-7,-66),(-w-9,-89),(-w+6,-107),(-w+32,-111),
                           (14,-103),(35 if q else 34,-91),(w+6,-66),(w+7,-44),(w+12,-22),(w-3,5),(12,17),(-w*.18,17)]
                shape(c, outline, SUIT, INK, 2.6)
                shape(c, [(-w-2,-86),(-w+7,-101),(-w+30,-105),(-w+34,-98),(-w+12,-88),(-w+4,-74)], SUIT_L, None)
                shape(c, [(-w-2,-70),(-w+4,-50),(-w+4,-20),(-w*.50,2),(-w*.25,11),(-w*.20,-24),(-w*.38,-50)], SUIT_D, None)
                for x in range(5):
                    top = -w+9+x*(w*.27)
                    c.line([(top,-100-2*math.sin(x)),(top-4,-66),(top+3,-34),(top+4,8)], STRIPE, 1.)
                # The white shirt and the tie show between tight lapels.
                fx = 8 if q else 0
                c.poly([(12+fx*.4,-104),(33,-92),(w+4,-66),(w+5,-46),(w+4,-30),(w-6,-31),(w-13,-52),(20,-76)], SHIRT, INK, 1.4)
                self.tie(c, [(w-13,-86),(w-6,-86),(w+4,-58),(w,-42),(w-7,-56)], (w-10,-90))
                c.poly([(5,-107),(15,-104),(21,-94),(17,-87),(24,-82),(w-3,-29),(w-15,-35),(8,-72)], SUIT_L, INK, 1.5)
                # A seam of the back has burst.
                c.poly([(-w-6,-60),(-w+2,-56),(-w-3,-51),(-w+4,-46),(-w-1,-40),(-w-3,-36)], SHIRT, INK, 1.1)
                c.poly([(8,-66),(18,-68),(17,-59),(9,-57)], TIE, INK, 1.1)
                button = (w-2, -25)
            x, y = button
            # One button holds, and the cloth pulls at it from all sides.
            for dx, dy in ((-20,-7),(-22,1),(-17,8)):
                c.line([(x-4,y+dy*.2),(x+dx,y+dy)], SUIT_D, 1.7)
                if view == 'front':
                    c.line([(x+4,y+dy*.2),(x-dx,y+dy)], SUIT_D, 1.7)
            c.disk((x,y), 3.6, GOLD, INK, 1.3)

    @staticmethod
    def tie(c, blade, knot):
        c.poly(blade, TIE, INK, 1.5)
        (ax,ay),(bx,by),(dx,dy) = blade[1], blade[2], blade[3]
        c.poly([(ax-2,ay+1),(bx-1,by),(dx,dy-2)], TIE_D, None)
        x, y = knot
        c.poly([(x-6,y-4),(x+6,y-4),(x+4,y+5),(x-4,y+5)], TIE, INK, 1.4)

    def wrap(self, c, root, pitch, view, sway):
        """The skirt of the jacket."""
        w = 45 if view == 'front' else 42 if view == 'quarter' else 36
        with c.part('wrap', at=root, degrees=pitch+sway*.6, parent='torso', key=('wrap', view)):
            shape(c, [(-w+3,-9),(w-3,-9),(w-3,12),(w-8,21),(7,24),(-8,24),(-w+9,20),(-w+2,12)], TROUSER, INK, 2.)
            if view == 'front':
                for s in (-1, 1):
                    shape(c, [(s*4,-12),(s*(w+1),-12),(s*(w+7),8),(s*(w+3),19),(s*22,21),(s*9,8)], SUIT, INK, 2.1)
                    c.poly([(s*20,-1),(s*36,-3),(s*37,3),(s*21,5)], SUIT_L, INK, 1.2)
            else:
                shape(c, [(-w,-12),(w+4,-13),(w+6,2),(w-6,13),(8,18),(-w*.42,22),(-w-7,20),(-w-6,4)], SUIT, INK, 2.1)
                shape(c, [(-w-2,-4),(-w-4,14),(-w*.52,18),(-w*.60,-3)], SUIT_D, None)
                for x in (-w*.25, w*.22, w*.62):
                    c.line([(x,-8),(x-1,13)], STRIPE, 1.)
                c.poly([(-6,-3),(13,-5),(14,2),(-5,4)], SUIT_L, INK, 1.2)

    def leg(self, c, name, hip, target, near, view, angle):
        col, light = (TROUSER, TROUSER_L) if near or view == 'front' else (SUIT_D, SUIT_FAR)
        knee, ankle = T.two_bone_ik_points(hip, target, *T.LEG_LENGTHS, bend=1. if view != 'front' or near else -1.,
                                           extension_margin=.12)
        limb_segment(c, name+'_thigh', hip, knee, 20., 14.5, col, light, INK, parent='torso')
        limb_segment(c, name+'_shin', knee, ankle, 14.5, 12.5, col, light, INK, parent=name+'_thigh')
        T.foot(c, name+'_foot', ankle, angle, near, view, name+'_shin')
        with c.part(name+'_spat', at=ankle, degrees=angle, parent=name+'_foot', key=('spat', view, near)):
            cloth = SHIRT if near or view == 'front' else SHIRT_D
            if view == 'front':
                shape(c, [(-12,-10),(12,-10),(16,-3),(14,3),(0,5),(-14,3),(-16,-3)], cloth, INK, 1.7)
                buttons = [(0,-6),(0,-1)]
            else:
                shape(c, [(-13,-10),(9,-11),(13,-5),(17,2),(8,5),(-5,10),(-14,8)], cloth, INK, 1.7)
                buttons = [(-3,-5),(0,1)]
            for p in buttons:
                c.disk(p, 1.6, GOLD, INK, .8)
        return knee

    @staticmethod
    def sleeve(c, upper, near, view, left, right, L):
        near = near or view == 'front'
        col, light = suit_colors(near)
        if upper:
            shape(c, left+right[::-1], col, None)
            shape(c, [(-13,1),(-17,10),(-16,24),(-12,34),(-7,30),(-5,13),(-8,1)], light, None)
            for x in (0, 8):
                c.line([(x-2,2),(x,24),(x-1,L)], STRIPE if near else SUIT_L, 1.)
            line(c, left[1:], INK, 2.)
            line(c, right[1:], INK, 2.)
        else:
            # The sleeve stops half way down the forearm, and the cuff with it.
            end = 25
            c.poly([(-15,end-3),(17,end-3),(17,end+7),(9,end+9),(-8,end+8),(-16,end+6)],
                   SHIRT if near else SHIRT_D, INK, 1.7)
            c.disk((9,end+3), 2., GOLD, INK, .9)
            shape(c, [(-12,-6),(-18,6),(-21,end-6),(-19,end),(0,end+3),(19,end),(19,end-7),(17,5),(13,-6)], col, None)
            shape(c, [(-10,0),(-15,8),(-17,end-5),(-9,end-3),(-5,8)], light, None)
            for x in (0, 9):
                c.line([(x-1,0),(x,end)], STRIPE if near else SUIT_L, 1.)
            line(c, [(-17,4),(-21,end-6),(-19,end),(0,end+3),(19,end),(19,end-7),(16,4)], INK, 2.)

    def held(self, c, physical_near, wrist, forearm, name, pose):
        near, view = pose['near'], pose['view']
        side = near or view == 'front'
        if pose['dead'] > DROP:
            return False
        if physical_near:
            # The palm is over the knob and the fingers go down the handle, so
            # the stamp continues the hand. The wrist bends only so far.
            bend = (stamp_angle(pose)-forearm+180.) % 360.-180.
            angle = forearm+max(-58., min(58., bend))
            grip = add(wrist, rot((0., 15.), angle))
            # The face of the stamp rests on the floor, not in it.
            low = max(rot(p, angle)[1] for p in STAMP_BLOCK)
            with c.part('stamp', at=(grip[0], min(grip[1], GROUND-low)), degrees=angle, key=('stamp',)):
                paint_stamp(c)
            with c.part(name+'_hand', at=wrist, degrees=angle, parent=name+'_lower', key=('stamp_hand', side)):
                paint_stamp_hand(c, side)
        else:
            swing = -7.*math.cos(math.tau*pose['t']) if pose['row'] in ('walk', 'run') else 0.
            grip = add(wrist, (0., 20.))
            with c.part('case', at=(grip[0], min(grip[1], GROUND-36.)), degrees=swing, key=('case',)):
                paint_case(c)
            with c.part(name+'_hand', at=wrist, degrees=0., parent=name+'_lower', key=('case_hand', side)):
                paint_case_hand(c, side)
        return True

    def head(self, c, at, angle, view, mouth, expression):
        T.head(c, at, angle, view, mouth, expression)
        front, quarter = view == 'front', view == 'quarter'
        with c.part('glasses', at=at, degrees=angle, parent='head', key=('glasses', view)):
            lenses = [(-12,-9),(12,-9)] if front else [(-7,-10),(20,-9)] if quarter else [(9,-11)]
            for x, y in lenses:
                rx = 9.5 if front or x < 10 else 6.5
                c.oval((x,y), rx, 9.5, None, INK, 4.2)
                c.oval((x,y), rx, 9.5, None, GOLD, 2.2)
                c.line([(x-rx*.45,y-5),(x-rx*.1,y-7)], '#ffffff', 1.6)
            if front:
                c.line([(-4,-11),(0,-13),(4,-11)], GOLD, 2.)
            else:
                x = lenses[-1][0]
                c.line([(x+(6 if quarter else 9),-12),(x+13,-14)], GOLD, 2.2)
            cx, cy = lenses[0]
            line(c, [(cx-9,cy+3),(cx-15,cy+16),(cx-13,cy+30)], GOLD, 1.1)
        with c.part('hat', at=at, degrees=angle, parent='head', key=('hat', view)):
            x = 0 if front else -3
            shape(c, [(x-22,-34),(x-23,-49),(x-14,-60),(x,-63),(x+14,-60),(x+23,-49),(x+22,-34)], HAT, INK, 2.2)
            shape(c, [(x-17,-45),(x-13,-55),(x-3,-59),(x-5,-52),(x-12,-44)], HAT_L, None)
            c.poly([(x-22,-42),(x+22,-42),(x+22,-35),(x-22,-35)], TIE_D, INK, 1.2)
            # His own claim number is in the band.
            c.poly([(x+7,-51),(x+17,-49),(x+15,-37),(x+5,-38)], PAPER, INK, 1.1)
            c.line([(x+8,-46),(x+14,-45)], INKPAD, 1.3)
            shape(c, [(x-34,-37),(x-20,-38),(x,-36),(x+20,-38),(x+34,-37),(x+30,-31),(x,-28),(x-30,-31)], HAT, INK, 2.1)
            line(c, [(x-29,-35),(x-12,-34),(x+4,-33)], HAT_L, 1.5)

    def after(self, c, row, i, t, opposite):
        if row == 'slam' and i in MARK_FRAMES:
            k = MARK_FRAMES.index(i)
            at = (T.CX+112., T.GROUND-74.-5.*k)
            with c.part('mark', at=at, degrees=-11.+(0,3,1,0)[k], key=('mark', k == 0, opposite)):
                paint_mark(c, 1.18 if k == 0 else 1., -1. if opposite else 1.)
        if row in ('death', 'death_idle'):
            self.spill(c, 1. if row == 'death_idle' else t)

    @staticmethod
    def spill(c, t):
        """The stamp and the case fall, and the patents go everywhere."""
        if T.smooth_track(t, [(0,0),(1,1)]) <= DROP:
            return
        u = max(0., (t-.36)/.64)
        fall = min(1., u/.34)
        ground = T.GROUND
        with c.part('case', at=(T.CX+52.+14.*fall, ground-62.+27.*fall**2), degrees=24.*fall*(1.-fall)*2.+4.*fall, key=('case',)):
            paint_case(c)
        tip = min(1., max(0., (u-.18)/.34))
        with c.part('stamp', at=(T.CX-74.-22.*fall, ground-60.+(37.*fall**2 if tip == 0. else 37.)), degrees=90.*max(fall*.3, tip), key=('stamp',)):
            paint_stamp(c)
        for j in range(8):
            start = .04*j
            v = min(1., max(0., (u-start)/(1.-start)))
            if v <= 0.:
                continue
            x0, x1 = T.CX+56.+3.*j, T.CX-92.+31.*j
            settle = min(1., v*1.12)
            x = x0+(x1-x0)*settle+15.*math.sin(settle*math.pi*3.+j)*(1.-settle)
            y = ground-52.-(64.+13.*(j%3))*4.*settle*(1.-settle)*(1.-.35*settle)+48.*settle**2
            angle = (1.-settle)*(70.*math.sin(settle*7.+j*2.))+settle*(5. if j%2 else -4.)
            with c.part(f'sheet_{j}', at=(x, min(y, ground-3.)), degrees=angle, scale_y=1.-.72*settle**2, key=('sheet', j%3 == 0)):
                paint_sheet(c, j%3 == 0)


#: The share of the fall at which the hands open.
DROP = .30
DRESS = PatentTroll()


def paint_mark(c, scale, side):
    """MINE, in a red box. ``side`` is -1 for the art that is reflected later."""
    def P(x, y): return (side*x*scale, y*scale)
    c.poly([P(-27,-12),P(27,-12),P(27,12),P(-27,12)], '#fbf1e2', INK, 2.4)
    c.poly([P(-24,-9.5),P(24,-9.5),P(24,9.5),P(-24,9.5)], None, INKPAD, 2.2)
    x = -18.5
    for letter in 'MINE':
        for stroke in LETTERS[letter]:
            c.line([P(x+a, -5+b) for a, b in stroke], INKPAD, 2.9*scale)
        x += 8 if letter == 'I' else 10.5


def render_frame(row, i, n):
    return T.render_frame(row, i, n, DRESS)


def stamp_hitbox(row, contact):
    count = next(n for name, n, _ in BASE_ROWS if name == row)
    frames = [{'poly': []} for _ in range(count)]
    for i in contact:
        c = T.scene(row, i, count, dress=DRESS)
        op = next(op for op in c.ops if op.name == 'stamp')
        at = (op.at[0]/c.s, op.at[1]/c.s)
        frames[i]['poly'] = convex_hull([add(at, rot(p, op.degrees)) for p in STAMP_BLOCK])
    return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}


def render(out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True); transform = {}
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE,
                      auto_crop=False, actor_metadata=ACTOR_METADATA,
                      body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
                      animation_key_map={a: a for a, _, _ in BASE_ROWS}, mirror_of=MIRROR_OF,
                      attack_hitboxes={'attack_side': stamp_hitbox('attack_side', SWEEP_CONTACT),
                                       'slam': stamp_hitbox('slam', SLAM_CONTACT)},
                      pose_bodies='authored', parts=True, frame_transform_out=transform, tween_rows=T.TWEENS)
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, out, transform, out_dir,
                                 tween_rows=T.TWEENS, require_parts=True, gait_cycle_px=T.GAIT_CYCLES)
    return [out[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')
            if out.get(k)]+list(parts.values())
