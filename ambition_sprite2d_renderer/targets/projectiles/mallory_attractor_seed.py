"""Mallory's proposed neutral-special projectile. Art only, no flight policy.

Both forms share a fixed origin and five charge tiers. The opaque hot nucleus
marks the shot; orbital ribbons and the fading wake are presentation, not hits.
All travel loops are periodic. No character, engine or move file imports this
module to decide a collision.
"""
from pathlib import Path
import math

import numpy as np

from ...authoring.fx_motion import Effect, _grid, _palette
from ...authoring.array_curves import smoothstep_between as smooth
from ...authoring.sheet_build import build_sheet, write_canonical
from ..props.mallory_chaos_vfx import PALETTES, ribbon, sample

TARGET_NAME = 'mallory_attractor_seed'
FRAME_SIZE = (112, 112)
ORIGIN = (56., 56.)
FORMS = ('malice', 'heart')
RADII = (6., 9., 12., 15., 18.)
ROWS = [(f'{form}_travel_tier{tier}', 12, 48) for form in FORMS for tier in range(1, 6)]
ROWS += [(f'{form}_held_tier{tier}', 16, 45) for form in FORMS for tier in range(1, 6)]


def seed(e, center, radius, phase, form, *, alpha=1., wake=True, orbit_count=3):
    """Body, two-lobed confinement paths and trailing material, one palette."""
    shadow, edge, body, core, debris = PALETTES[form]
    rough = 1. if form == 'malice' else .32
    cx, cy = center
    x, y = _grid(e.size, e.scale)
    u, v = (x-cx)/radius, (y-cy)/radius
    a = np.arctan2(v,u)
    rr = np.hypot(u,v)/(1+rough*(.055*np.sin(3*a-phase)+.035*np.sin(7*a+2*phase)))
    # Continuous flowing, luminous matter with a bounded nucleus. Use a
    # separate low-opacity corona so the bright core remains readable.
    heat = np.clip(.16+.62*np.exp(-2.3*rr**2)+.24*(.5+.5*np.sin(5*a-8*rr+phase+rough*.6*np.sin(3*a+phase)))**5+.22*np.exp(-((rr-.79)/.13)**2),0,1)
    e.glow(center, radius*2.3, body, .45*alpha)
    if wake:
        d = np.clip(-u/2.6,0,1)
        width = .61*(1-d)**.7+.035
        q = (v-rough*.18*np.sin(phase-7*d)*d)/width
        density = (1-smooth(.3,1.02,np.abs(q)))*smooth(.55,.98,-u)*(1-smooth(.72,1.,d))
        e.field(_palette(np.clip(.62*(1-np.abs(q))+.2*np.sin(10*q-12*d+phase),0,1), (shadow,edge,body,core)),density*.72*alpha)
        for j in range(3):
            sign = -1 if j%2 else 1
            pts = sample(lambda t: (cx-radius*(.55+2.0*t), cy+radius*(sign*(.31+.1*j)*(1-t)+rough*.22*math.sin(phase-6*t+j)*t)),32)
            ribbon(e,pts,[.04+radius*.13*math.sin(math.pi*k/32)**.8 for k in range(33)],PALETTES[form],.75*alpha)
    e.field(_palette(heat,(shadow,edge,body,debris,core)),(1-smooth(.80,1.07,rr))*.97*alpha)
    # A family of partially open figure-eight filaments, oriented around the
    # same nucleus. The phase is periodic; energy travels along the paths.
    for j in range(orbit_count):
        angle = .38*(j-(orbit_count-1)/2)+.20*math.sin(phase+j)
        ca,sa = math.cos(angle),math.sin(angle)
        def path(t):
            b = math.tau*(.84*t)+phase+j*.7
            xx = radius*(1.25+.16*j)*math.sin(b)
            yy = radius*(.64+.075*j)*math.sin(2*b)+rough*radius*.11*math.sin(5*b+phase)
            return cx+xx*ca-yy*sa,cy+xx*sa+yy*ca
        pts = sample(path,64)
        widths = [.025+radius*.115*math.sin(math.pi*k/64)**.7*(.55+.45*math.sin(phase+k*.17+j)**2) for k in range(65)]
        ribbon(e,pts,widths,PALETTES[form],alpha*(.95-.10*j),heat=.52)
    e.glint(center,radius*.64,core,alpha*.80,angle=.28,aspect=.56)


def held_seed(e, center, radius, phase, form, *, alpha=1., orbit_count=3):
    """No travel wake: orbiting compression packets around a stationary core.

    The radial motion is continuous at the loop seam and preserves the exact
    nucleus scale of the matching travel tier. Opacity fades each packet
    before its wrap; no artificial jump from the core to the outer orbit.
    """
    seed(e,center,radius,phase,form,wake=False,alpha=alpha,orbit_count=orbit_count)
    cx,cy=center; pal=PALETTES[form]; rough=1. if form=='malice' else .32
    for j in range(6):
        age=(phase/math.tau+j/6)%1.
        a=j*math.tau/6-phase
        strength=math.sin(math.pi*age)**.75*alpha
        if strength<.001:continue
        r=radius*(2.15-1.22*age)
        pts=sample(lambda t:(cx+(r+radius*.52*(1-t))*math.cos(a+.83*(t-1)+rough*.12*math.sin(math.tau*t)),
                             cy+(r+radius*.52*(1-t))*.86*math.sin(a+.83*(t-1)+rough*.12*math.sin(math.tau*t))),24)
        widths=[.025+radius*.065*math.sin(math.pi*k/24)**.72 for k in range(25)]
        ribbon(e,pts,widths,pal,.72*strength,heat=.68)
        e.glint(pts[-1],radius*.20,pal[3],.72*strength,aspect=.57)


def render_frame(row, i, n):
    form, kind, tier = row.split('_')
    tier = int(tier.removeprefix('tier'))
    if form not in FORMS or kind not in ('travel','held') or not 1<=tier<=len(RADII):
        raise ValueError(row)
    e = Effect(FRAME_SIZE, scale=3)
    draw = seed if kind=='travel' else held_seed
    draw(e,ORIGIN,RADII[tier-1],math.tau*(i%n)/n,form,orbit_count=1+(tier+1)//2)
    return e.finish()


ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Mallory Attractor Seed'},
    'authoring_description': {'concept': 'Hot chaos nucleus with moving two-lobed filaments; separate inward held loops and traveling wakes in five red and gold tiers.'},
    'gameplay_description': {'role': 'Candidate ranged-special projectile; not yet connected to gameplay.'},
    'tags': ['projectile','charge_shot','chaos'],
}


def render(out_dir, **opts):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame,
                          out_dir=Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False,
                          actor_metadata=ACTOR_METADATA, trim=False,
                          row_looping={row:True for row,_,_ in ROWS})
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview') if outputs.get(k)]


def render_canonical(out_dir, **opts):
    return write_canonical(TARGET_NAME, ROWS, render_frame, Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False)
