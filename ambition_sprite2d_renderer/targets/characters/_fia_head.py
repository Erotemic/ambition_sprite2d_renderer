"""Bind Fia's head art to the chargen rig.

Use the generated neck joint and a uniform scale to place the authored
silhouette and facial landmarks.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from functools import lru_cache
from xml.etree import ElementTree as ET
import re

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.svgout import SvgFragment
from . import _fia_head_art as art

NS = "{http://www.w3.org/2000/svg}"
# The original study's lower neck anchor is at (185,284). In the body rig,
# the head rotates at the upper neck, just inside the jaw instead. No
# procedural landmarks are used to place the face, eyes or nose.
HEAD_ANCHOR = (185.0, 230.0)
HEAD_ART_HEIGHT = 154.0  # art crown-to-chin; uniform scale, not a view warp
TAIL_ROOT = {"front": (180, 77), "front_3q": (160, 89), "side": (160, 88),
             "back_3q": (190, 86), "back": (185, 86)}


@lru_cache(maxsize=32)
def _source(look, view, mirrored):
    root = ET.fromstring(art.svg_document(art.draw_head(look, view, prefix="local", mirrored_figure=mirrored)))
    defs = root.find(f".//{NS}defs")
    layers = {g.get("data-part"): g for g in root.iter(f"{NS}g") if g.get("data-part")}
    return defs, layers


def _layer(layers, name, remove=()):
    g = deepcopy(layers[name])
    for parent in g.iter():
        for child in list(parent):
            if child.get("data-part") in remove:
                parent.remove(child)
    return g


def _fragment(defs, nodes, prefix, transform):
    """Copy only referenced local definitions, scope IDs per bound part."""
    root = ET.Element(f"{NS}g")
    local_defs = ET.SubElement(root, f"{NS}defs")
    refs = set()
    for node in nodes:
        for element in node.iter():
            for value in element.attrib.values():
                refs.update(re.findall(r"url\(#([^)]*)\)", value))
    for definition in defs:
        if definition.get("id") in refs:
            local_defs.append(deepcopy(definition))
    for node in nodes:
        root.append(node)
    for element in root.iter():
        for attr, value in list(element.attrib.items()):
            if attr == "id":
                element.set(attr, prefix + "-" + value)
            elif "url(#" in value:
                element.set(attr, re.sub(r"url\(#([^)]*)\)", lambda m: f"url(#{prefix}-{m[1]})", value))
    return SvgFragment(ET.tostring(root, encoding="unicode"), transform)


def _eyes(layers, expr, neutral, *, blink=False, palette=None, view=None):
    node = _layer(layers, "eyes", ("brows",))
    # Local eye groups contain a filled eyelid, clipped iris, and lid lines.
    # Change the opening, not its placement; compensate the iris height so
    # a squint occludes an eyeball rather than flattening it.
    dy = expr.lid - neutral.lid
    squint = expr.squint - neutral.squint
    height = max(.24, min(1.32, 1 - .63 * dy - .42 * squint))
    for eye in list(node.iter(f"{NS}g")):
        if not eye.get("transform", "").startswith("translate("):
            continue
        if blink:
            shape = eye.find(f"{NS}path")
            if shape is None:
                continue
            for child in list(eye):
                eye.remove(child)
            # Mask the open eye and its crease, then draw the closed lid.
            eye.append(ET.Element(f"{NS}path", {"d": shape.get("d"), "fill": palette.skin,
                "stroke": palette.skin, "stroke-width": "11" if palette.void else "5", "stroke-linejoin": "round"}))
            nums = re.findall(r"-?\d+(?:\.\d+)?", shape.get("d"))
            left = float(nums[0]); right = {-18.0: 17.0, -13.0: 12.0}.get(left, -left)
            eye.append(ET.Element(f"{NS}path", {"d": f"M{left} 0 Q0 5 {right} 1", "fill": "none",
                "stroke": palette.deep if palette.void else palette.ink, "stroke-width": "2", "stroke-linecap": "round"}))
            continue
        if palette is not None and palette.void:
            # The Void removes pupils, not facial expression. Articulate the
            # luminous opening itself: a slanted inner corner for resolve,
            # high round apertures for surprise, compressed for pain. These
            # are the same expression channels the ordinary Fia uses.
            h=max(.17,min(1.50,1.08-1.0*dy-.70*squint))
            offset=2.2*dy-2.5*squint-1.2*(expr.brow_raise-neutral.brow_raise)
            inner=expr.brow_inner-neutral.brow_inner
            # Eye coordinates in the source point toward the nose from
            # opposite directions on a frontal face. For profile and 3q,
            # the near eye's inner corner is toward the nose (right).
            nums=re.findall(r"-?\d+(?:\.\d+)?",eye.get("transform",""))
            center=float(nums[0]) if nums else 185.
            # All eyes on one side of the face retain their own aperture;
            # use source location to distinguish the opposing corners.
            sign=1. if view=='side' or center < (185 if view=='front' else 220) else -1.
            angle=sign*(-21.*inner+4.0*(expr.brow_outer-neutral.brow_outer))
            # A smirk can be carried by one eye, even on an erased face.
            h=max(.17,min(1.5,h*(1.+.22*sign*expr.skew)))
            children=list(eye)
            for child in children:eye.remove(child)
            lid=ET.SubElement(eye,f"{NS}g",{"transform":f"translate(0 {offset:.4f}) rotate({angle:.4f}) scale(1.06 {h:.4f})"})
            lid.extend(children)
            continue
        if expr == neutral:
            continue
        for ellipse in eye.iter(f"{NS}ellipse"):
            ellipse.set("cx", str(float(ellipse.get("cx")) + 4.2 * (expr.gaze[0] - neutral.gaze[0])))
            ellipse.set("cy", str((float(ellipse.get("cy")) - 2.4 * (expr.gaze[1] - neutral.gaze[1])) / height))
            ellipse.set("ry", str(float(ellipse.get("ry")) / height))
            if ellipse.get("fill") == palette.pupil:
                ellipse.set("rx", str(float(ellipse.get("rx")) * expr.pupil / neutral.pupil))
                ellipse.set("ry", str(float(ellipse.get("ry")) * expr.pupil / neutral.pupil))
        children = list(eye)
        for child in children:
            eye.remove(child)
        lid = ET.SubElement(eye, f"{NS}g", {"transform": f"translate(0 {2.7 * dy - 1.5 * squint:.4f}) scale(1 {height:.4f})"})
        lid.extend(children)
    return node


BROW_CENTERS = {"front": ((159,156), (210,156)), "front_3q": ((196,155), (240,155)), "side": ((230,155),)}
MOUTH = {"front": (185,215,18,18), "front_3q": (230,211,18,14), "side": (246,213,14,11)}


def _brows(layers, view, expr, neutral):
    g = _layer(layers, "brows")
    if expr == neutral:
        return g
    for i, (path, (x,y)) in enumerate(zip(g, BROW_CENTERS[view])):
        inner = expr.brow_inner - neutral.brow_inner
        outer = expr.brow_outer - neutral.brow_outer
        direction = -1 if i == 0 else 1
        lift = -4.5 * (expr.brow_raise - neutral.brow_raise) - 1.2 * (inner + outer)
        angle = direction * 12 * (inner - outer)
        path.set("transform", f"translate(0 {lift:.3f}) rotate({angle:.3f} {x} {y})")
    return g


def _mouth(layers, view, p, expr, neutral):
    if expr == neutral:
        return _layer(layers, "mouth")
    x,y,wl,wr = MOUTH[view]
    wide = max(.6, 1 + expr.wide - .4 * expr.round)
    wl *= wide; wr *= wide
    lx,rx = x-wl,x+wr
    if view == 'side':
        # The visible corner moves along the cheek; the other corner turns
        # out of view at the lip silhouette, rather than expanding past it.
        # The caller clips the expression against the authored face.
        rx = min(rx, 257.0)
        wr = rx-x
    smile = expr.smile - neutral.smile
    yl,yr = y - 4*smile + 1.5*expr.skew, y-2-4*smile-1.5*expr.skew
    opening = max(0, 11 * expr.open)
    d = art.Drawing()
    if opening > .6:
        cavity = (f"M{lx:.2f} {yl:.2f} Q{x:.2f} {y-2:.2f} {rx:.2f} {yr:.2f} "
                  f"Q{x+wr*.4:.2f} {y+opening:.2f} {x:.2f} {y+opening:.2f} "
                  f"Q{x-wl*.55:.2f} {y+opening:.2f} {lx:.2f} {yl:.2f} Z")
        d.path(cavity, '#101010' if p.void else '#562c29','#ababab' if p.void else p.mouth,1.5)
        if expr.teeth > .2:
            key = d.clip('teeth',cavity); d.begin_clip(key)
            d.path(f'M{lx} {y-3} L{rx} {y-3} L{rx} {y+opening*.34} Q{x} {y+opening*.48} {lx} {y+opening*.25} Z',p.sclera)
            d.end()
    else:
        d.path(f'M{lx:.2f} {yl:.2f} Q{x:.2f} {y+2:.2f} {rx:.2f} {yr:.2f}',stroke='#929292' if p.void else p.mouth,width=1.9 if p.void else 1.65)
    d.path(f'M{x-wl*.42:.2f} {y+opening+3:.2f} Q{x:.2f} {y+opening+4:.2f} {x+wr*.45:.2f} {y+opening+2:.2f}',stroke=p.lip,width=1.1)
    # Teeth are a simple flat band bounded by the authored cavity; local
    # definitions are retained with the mouth rather than shared globally.
    return ET.fromstring(f'<g xmlns="http://www.w3.org/2000/svg">{d.fragment()}</g>')


def fia_head_parts(ctx, parts, joints, *, look):
    fig, view, canvas = ctx.fig, ctx.view, ctx.cv
    p = art.LOOKS[look]
    defs, layers = _source(look, view.key, view.mirrored)
    neck = joints['neck']; ax, ay = canvas.xy(neck)
    scale = fig.hh * canvas.unit / HEAD_ART_HEIGHT
    flip = -1 if view.mirrored and view.key in ('front', 'back') else 1
    transform = f'translate({ax:.6f} {ay:.6f}) scale({scale*flip:.8f} {scale:.8f}) translate({-HEAD_ANCHOR[0]} {-HEAD_ANCHOR[1]})'
    # Retain the procedural neck sleeve (motion continuity) and replace
    # everything above it. Old head/face overlays cannot leak through.
    out = [part for part in parts if part.bone not in ('head','ponytail') or part.name == 'neck_upper']
    def add(name, z, nodes, *, bone='head', attachment=None, channel=None, default=None):
        prefix = f'{view.key}-{name}-art'
        fragment = _fragment(defs, nodes, prefix, transform)
        out.append(Part(name,bone,z,[fragment],name.replace('_',' '),channel,default,attachment=attachment))
    tx,ty = TAIL_ROOT[view.key]
    pivot = (neck[0]+(tx-HEAD_ANCHOR[0])*scale*flip/canvas.unit,
             neck[1]+(ty-HEAD_ANCHOR[1])*scale/canvas.unit)
    rear = view.key.startswith('back')
    add('hair_back', 58 if rear else 45, [_layer(layers,'ponytail')], bone='ponytail', attachment=('head',pivot))
    add('hair_tie',57.5 if rear else 46,[_layer(layers,'headband-tails')])
    add('head',50,[_layer(layers,'face')])
    crown = [_layer(layers,k) for k in ('hair-crown','signature-lock','headband') if k in layers]
    add('hair',57,crown)
    if 'eyes' in layers:
        add('face_lines',54,[_layer(layers,'nose-mouth',('mouth',))])
        expressions = face.expression_palette(fig.spec.face.expression_profile)
        neutral=expressions['neutral']
        for name, expr in expressions.items():
            if view.mirrored and flip == 1:
                expr=replace(expr,gaze=(-expr.gaze[0],expr.gaze[1]))
            en,bn=face.eyes_part(name),face.brows_part(name)
            add(en,54.2,[_eyes(layers,expr,neutral,palette=p,view=view.key)],channel=en+'_vis',default=int(name=='neutral'))
            # Keep the far brow inside the same authored face clip as the eyes.
            brows=_brows(layers,view.key,expr,neutral)
            if view.key in ('front_3q','side'):
                clipped=ET.Element(f'{NS}g',{'clip-path':'url(#local-face)'})
                clipped.append(brows); brows=clipped
            add(bn,54.3,[brows],channel=bn+'_vis',default=int(name=='neutral'))
        for name in face.TALKING:
            for vis in face.VISEMES:
                mn=face.mouth_part(name,vis)
                mouth=_mouth(layers,view.key,p,face.with_viseme(expressions[name],vis),neutral)
                if view.key in ('front_3q','side'):
                    clipped=ET.Element(f'{NS}g',{'clip-path':'url(#local-face)'})
                    clipped.append(mouth); mouth=clipped
                add(mn,54.6,[mouth],channel=mn+'_vis',default=int((name,vis)==('neutral','rest')))
        add('face_blink',55.9,[_eyes(layers,neutral,neutral,blink=True,palette=p)],channel='face_blink_vis',default=0)
    return out
