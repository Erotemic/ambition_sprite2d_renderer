"""Chlorine, a low bank of cartoon gas with eyes in its shadow.

Chlorine (Cl, 17) is a yellow-green gas that is heavier than air, so it lies
along the ground and pools. It has no mouth and no hands. Each layer is a flat,
scalloped cloud: the union of rounds, with one ink outline, flat tones and a
few drawn curls. The rounds have places in three dimensions, so the cloud
turns with the view.

The rounds churn in every frame, so this target publishes composed frames and
not a rig: no part of the cloud keeps its shape.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from ...authoring.rig import frame_phase as phase, lerp, smooth_track as track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.toon_rig import turn_yaw
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'chlorine_elemental'
DISPLAY_NAME = 'Chlorine Elemental'
FRAME_SIZE = (420, 200)
CX, GROUND = 196., 176.
BODY_BOX = (118, 78, 262, 178)
YAW = 50.
SCALE = 3
WINDUP_S, ACTIVE_S, RECOVER_S = .66, .24, .78
TOTAL_S = WINDUP_S + ACTIVE_S + RECOVER_S
A, B = WINDUP_S / TOTAL_S, (WINDUP_S + ACTIVE_S) / TOTAL_S
ROWS = [('idle', 24, 75), ('walk', 24, 50), ('run', 24, 36),
        ('turnaround', 11, 30), ('notice', 9, 60), ('windup', 20, 33),
        ('attack_side', 51, 33), ('hit', 9, 60), ('death', 40, 60),
        ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'death_idle'}
TRAITS = ['enemy', 'science', 'elemental', 'chemical_element', 'chlorine',
          'halogen', 'gas', 'no_hands']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': DISPLAY_NAME},
    'body': {'body_plan': 'Crawler', 'body_kind': 'Standard',
             'mass_class': 'Light', 'locomotion_hint': 'Slither', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'actions': {'default_preset': 'chlorine_elemental_surge'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'combat.notice': {'animation': 'notice', 'events': []},
        'combat.windup': {'animation': 'windup', 'events': []},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': A, 'event': 'hitbox_active_start', 'source': 'chlorine_elemental.surge'},
            {'t': B, 'event': 'hitbox_active_end', 'source': 'chlorine_elemental.surge'},
        ]},
    },
    'tags': TRAITS,
    'authoring_description': ('A low bank of cartoon chlorine gas. Scalloped yellow-green '
        'billows roll over each other, and two eyes look out of the shadow between them. It has no '
        'mouth, hands or solid parts.'),
    'gameplay_description': ('A ground-based enemy that gathers its cloud before '
        'a forward surge. Its vapor disperses on defeat. The peripheral vapor '
        'is visual only and does not have a separate damage area.'),
}

INK = (48, 58, 30)
HOLLOW, HOLLOW_LIP = (40, 50, 28), (66, 82, 38)
SHADE, BASE, LIGHT = (134, 156, 66), (186, 204, 92), (222, 232, 140)
CURL = (112, 132, 54)
EYE = (250, 252, 176)

# The billows: (lateral, height, forward, radius). A layer paints as one cloud.
HEAP = ((4,62,-10,25),(-26,55,-16,24),(30,54,-18,23),(-6,46,-44,29),(24,42,-52,23),(-30,36,-54,22),(4,34,-82,23),
        (-20,25,-94,18),(22,24,-100,17),(0,18,-122,15),(-14,12,-140,11),(2,8,-156,7),(-46,40,-12,18),(48,40,-14,17))
BROW = ((-4,72,12,18),(-24,67,8,17),(17,70,8,19),(-41,58,0,13),(37,62,0,15),(50,52,-6,9))
SKIRT = ((-6,13,36,16),(-30,17,26,18),(20,16,32,18),(43,15,14,18),(-50,13,8,16),(-56,14,-24,15),(54,12,-22,14),
         (-44,13,-58,16),(42,12,-64,15),(-28,10,-96,13),(26,9,-104,12),(-16,7,-132,9),(-20,8,50,11),(8,7,52,10),
         (33,8,44,11),(-38,6,44,8),(-66,6,6,8),(64,6,12,8),(-12,4,64,6),(24,4,60,6))
GAP = ((0,44,20,22),(-17,44,16,19),(18,45,16,19),(-32,42,8,14),(34,43,8,14))


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    ready: float = 0.
    strike: float = 0.
    recover: float = 0.
    notice: float = 0.
    hurt: float = 0.
    death: float = 0.
    # 1 is shut. Below 0 is wide.
    lid: float = 0.
    look: float = 0.


def pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    if anim == 'idle':
        # It watches: a slow look aside, and one blink on the way back.
        return Pose(t, look=track(t, [(0,0),(.20,0),(.28,1),(.52,1),(.60,0),(1,0)]),
                    lid=track(t, [(0,0),(.52,0),(.56,1),(.62,0),(1,0)]))
    if anim in ('walk', 'run'):
        return Pose(t, move=.62 if anim == 'walk' else 1., lid=.12)
    if anim == 'turnaround':
        return Pose()
    if anim == 'notice':
        k = track(t, [(0,0),(.45,1),(1,.5)])
        return Pose(notice=k, lid=-k)
    if anim in ('windup', 'attack_side'):
        s = t*WINDUP_S*.97/TOTAL_S if anim == 'windup' else t
        return Pose(t=s % 1., ready=track(s, [(0,0),(.74*A,1),(A-.03,1.05),(A+.02,0),(1,0)]),
                    strike=track(s, [(0,0),(A-.03,0),(A+.02,1),(B,1),(B+.18,.30),(1,0)]),
                    recover=track(s, [(0,0),(B,0),(B+.17,1),(1,0)]),
                    lid=track(s, [(0,0),(.4*A,.32),(A-.03,.32),(A+.02,-1),(B,-.6),(B+.2,.3),(1,0)]))
    if anim == 'hit':
        k = math.sin(math.pi*t)
        return Pose(t, hurt=k, lid=k)
    if anim in ('death', 'death_idle'):
        return Pose(t=.6*t if anim == 'death' else .6, death=1. if anim == 'death_idle' else t)
    raise ValueError(anim)


def billows(layer, p, seed):
    """Move the rounds of one layer: churn, crawl, gather, break, and sink."""
    out = []
    w = math.tau*p.t
    sink = smoothstep(p.death/.72)
    for i, (x, h, z, r) in enumerate(layer):
        a = 2.4*i+seed
        tall = h/85.
        # Each round goes about its place, so the outline boils slowly.
        x += 1.7*math.sin(w+a)
        h += 1.5*math.cos(w+1.7*a)
        size = 1+.045*math.sin(w+.9*a)
        if p.move:
            # A swell goes from the tail to the front: that is the crawl.
            swell = math.sin(w*(1 if p.move < .9 else 2)-z*.040)
            h += p.move*(5.5*swell*(.35+tall)+2)
            z += p.move*(5*math.cos(w*(1 if p.move < .9 else 2)-z*.040)+16*tall)
        # Gather: the tail comes in and the mass piles up behind the eyes.
        z = z*(1-.34*p.ready)-20*p.ready*tall
        h *= 1+.30*p.ready
        x *= 1-.16*p.ready
        # Break: the crest goes over and runs out along the floor.
        lead = max(0., min(1., (z+115)/125))
        z += p.strike*lead*(52+44*tall)
        h *= 1-.40*p.strike*tall
        if seed == 1.:
            # The crest lifts off the eyes as it goes over.
            h += 15*p.strike
        x *= 1+.10*p.strike
        h *= (1+.13*p.notice)*(1-.13*p.recover)
        z -= 16*p.hurt*tall
        size *= 1+.10*p.hurt*math.sin(5*a)
        x *= 1+.10*p.hurt+.05*p.recover
        if sink:
            h = h*(1-.86*sink)
            x *= 1+.42*sink
            z = (z+20)*(1+.26*sink)-20
            size *= lerp(1., .50+.12*math.sin(3*a), sink)
            # The thin cloud comes apart: some rounds are used up before others.
            gone = smoothstep((p.death-.55-.018*((i*7) % 11))/.22)
            stays = seed == 2. and i % 3 == 0
            size *= 1-gone*(.12 if stays else 1.)
            h = lerp(h, min(h, .35*r*size), sink)
        if r*size > 1.2:
            out.append((x, h, z, r*size, i, r))
    return out


class Page:
    """Flat masks at the supersample scale, and the camera of one frame."""

    def __init__(self, yaw):
        self.size = tuple(v*SCALE for v in FRAME_SIZE)
        self.image = Image.new('RGBA', self.size)
        a = math.radians(yaw)
        self.c, self.s = math.cos(a), math.sin(a)
        # A flip turns the figure about the center of its box.
        axis = (BODY_BOX[0]+BODY_BOX[2])/2
        self.face = self.c, self.s, 0.
        self.cx = axis+(CX-axis)*self.s/math.sin(math.radians(YAW))

    def look_at(self, yaw):
        """Turn the eyes apart from the cloud."""
        a = math.radians(yaw)
        self.face = math.cos(a), math.sin(a), 27*(self.s-math.sin(a))

    def eye(self, x, h, z):
        c, s, shift = self.face
        near = z*c-x*s
        return self.cx+x*c+z*s+shift, GROUND-h+.10*near

    def at(self, x, h, z):
        near = z*self.c-x*self.s
        return self.cx+x*self.c+z*self.s, GROUND-h+.10*near, near

    def mask(self, rounds, grow=0., dx=0., dy=0., floor=True):
        out = Image.new('L', self.size)
        d = ImageDraw.Draw(out)  # raw-draw-ok: paint one coverage mask.
        k = SCALE
        for x, y, r in rounds:
            r += grow
            if r > 0:
                d.ellipse([(x+dx-r)*k, (y+dy-r*.94)*k, (x+dx+r)*k, (y+dy+r*.94)*k], fill=255)
        if floor:
            d.rectangle([0, (GROUND+grow*.7)*k, *self.size], fill=0)
        return out

    def flat(self, color, mask):
        # A mask is hard here. The final reduction smooths it.
        self.image.paste((*color, 255), mask=mask)

    def cloud(self, rounds, ink=2.3):
        if not rounds:
            return
        q = sorted((self.at(*v[:3])+(v[3], v[4], v[5]) for v in rounds), key=lambda v: v[2])
        c = [(x, y, r) for x, y, _, r, _, _ in q]
        # The outline is heavier on the lower right, away from the light.
        self.flat(INK, ImageChops.lighter(self.mask(c, ink*.55), self.mask(c, ink*.75, .7, 1.)))
        body = self.mask(c, -ink*.45)
        self.flat(SHADE, body)
        self.flat(BASE, ImageChops.multiply(body, self.mask([(x-r*.10, y-r*.26, r*.98) for x, y, r in c], -ink*.4)))
        crown = [(x-r*.20, y-r*.34, r*.62) for x, y, _, r, _, r0 in q if r0 > 13]
        self.flat(LIGHT, ImageChops.multiply(body, self.mask(crown)))
        d = ImageDraw.Draw(self.image)  # raw-draw-ok: ink the tapered curls.
        for x, y, _, r, i, r0 in q:
            if r0 < 15.5 or i % 3 == 1 or r < 9 or y > GROUND-9:
                continue
            for t in np.linspace(0, 1, 40):
                an = math.radians(20+37*i % 50+t*105)
                px, py, w = x+.80*r*math.cos(an), y+.74*r*math.sin(an), 1.25*math.sin(math.pi*t)**.7+.1
                if py < GROUND-3:
                    d.ellipse([(px-w)*SCALE, (py-w)*SCALE, (px+w)*SCALE, (py+w)*SCALE], fill=CURL)

    def eyes(self, p, gap, lift, push):
        rounds = [self.at(*v[:3])[:2]+(v[3],) for v in gap]
        opened = 1-smoothstep((p.death-.62)/.16)
        if opened > .02:
            self.flat(INK, self.mask(rounds, 1.))
            self.flat(HOLLOW_LIP, self.mask(rounds, -1.2))
            self.flat(HOLLOW, ImageChops.multiply(self.mask(rounds, -1.2),
                                                  self.mask([(x, y-7, r) for x, y, r in rounds])))
        d = ImageDraw.Draw(self.image)  # raw-draw-ok: paint the crisp eyes.
        k = SCALE
        shut = max(0., min(1., p.lid))
        if p.death:
            # The cloud goes first. The eyes stay, blink twice, and go out.
            shut = track(p.death, [(0,0),(.55,0),(.60,1),(.65,0),(.74,0),(.78,1),(.82,.35),(.88,.35),(.92,1),(1,1)])
            if p.death > .93:
                return
        wide = max(0., -p.lid)
        middle = 43.6
        for side in (-1, 1):
            outline = [(4.5,42),(10,46),(17,51),(26,54.5),(26.5,48),(22,41),(14,37),(8,38)]
            pts = []
            for x, h in outline:
                h = middle+(h-middle)*(1+.28*wide)*(1-.90*shut)-(.14*(x-15)*wide)
                pts.append(self.eye(side*x, h+lift, push+26-.010*x*x))
            if p.death:
                # Without the cloud, the eyes need their own ink.
                rim = [(q[0]*k, q[1]*k) for q in pts]
                d.line(rim+rim[:2], fill=INK, width=round(3.2*k), joint='curve')
            d.polygon([(x*k, y*k) for x, y in pts], fill=EYE)
            if shut < .7:
                q = self.eye(side*15.5+3.2*p.look, 43.6+lift, push+27)
                rx, ry = 2.3*(1-.25*wide), 3.8*(1-.80*shut)*(1-.15*wide)
                d.ellipse([(q[0]-rx)*k, (q[1]-ry)*k, (q[0]+rx)*k, (q[1]+ry)*k], fill=HOLLOW)

    def finish(self):
        # Keep the ink color in the clear pixels, or the edge gets a dark fringe.
        clear = Image.new('RGBA', self.size, (*INK, 0))
        clear.alpha_composite(self.image)
        return clear.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _render_frame(anim, i, n):
    p = pose(anim, i, n)
    page = Page(turn_yaw(YAW, i, n) if anim == 'turnaround' else YAW)
    page.cloud(billows(HEAP, p, 0.))
    gap = billows(GAP, replace(p, move=0.), 1.)
    # The eyes ride on the middle of the hollow.
    _, h0, z0, _ = GAP[0]
    calm = billows((GAP[0],), replace(p, move=p.move), 1.)
    lift, push = (calm[0][1]-h0, calm[0][2]-z0) if calm else (0., 0.)
    if p.death:
        sink = smoothstep(p.death/.72)
        lift, push = lerp(lift, -17, sink), 0.
        # The eyes turn to the viewer while the cloud goes down round them.
        page.look_at(lerp(YAW, 8., smoothstep(p.death/.5)))
    if p.move:
        gap = [(x, h+lift, z+push, r, i, r0) for x, h, z, r, i, r0 in gap]
    late = p.death > .40
    if not late:
        page.eyes(p, gap, lift, push)
    page.cloud(billows(BROW, p, 1.))
    page.cloud(billows(SKIRT, p, 2.))
    if late:
        page.eyes(p, [], lift, push)
    return page.finish()


def _body_metrics(w,h):
    return body_metrics_for_box(BODY_BOX,w,h)


def render(out_dir: str | Path, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    result = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame,
                         out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
                         actor_metadata=ACTOR_METADATA, body_metrics_fn=_body_metrics,
                         animation_key_map={a:a for a,_,_ in ROWS}, pose_bodies='authored')
    return [result[k] for k in ('spritesheet','yaml','ron','actor','preview',
                                'canonical','canonical_transparent')]
