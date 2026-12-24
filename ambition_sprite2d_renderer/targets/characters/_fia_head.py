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
#: Her head against the generated one, about the neck: a cartoon's larger head,
#: so that her face reads at the size of the game. The bones do not change.
HEAD_SIZE = 1.10
TAIL_ROOT = {"front": (180, 77), "front_3q": (160, 89), "side": (160, 88),
             "back_3q": (190, 86), "back": (185, 86)}


def left_side(view) -> str:
    """The rig side (near or far) of her left arm: she faces the view's right,
    so her left is the far side, and the near side on her mirrored figure."""
    return "near" if view.mirrored else "far"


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


def _eyes(layers, expr, neutral, *, palette, blink=False):
    node = _layer(layers, "eyes", ("brows",))
    # Local eye groups contain a filled eyelid, clipped iris, and lid lines.
    # Change the opening, not its placement; compensate the iris height so
    # a squint occludes an eyeball rather than flattening it.
    dy = expr.lid - neutral.lid
    squint = expr.squint - neutral.squint
    height = max(.24, min(1.32, 1 - .63 * dy - .42 * squint))
    for eye in list(node.iter(f"{NS}g")):
        gaze_range = eye.get("data-eye-gaze-x")
        if gaze_range is None:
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
            eye.append(ET.Element(f"{NS}path", {"d": eye.get("data-eye-closed"), "fill": "none",
                "stroke": palette.deep if palette.void else palette.ink, "stroke-width": "2", "stroke-linecap": "round"}))
            continue
        if palette.void:
            # The Void removes pupils, not facial expression. Articulate the
            # luminous opening itself: a slanted inner corner for resolve,
            # high round apertures for surprise, compressed for pain. These
            # are the same expression channels the ordinary Fia uses.
            h=max(.17,min(1.50,1.08-1.0*dy-.70*squint))
            offset=2.2*dy-2.5*squint-1.2*(expr.brow_raise-neutral.brow_raise)
            inner=expr.brow_inner-neutral.brow_inner
            sign = int(eye.get("data-eye-nose"))
            angle=sign*(-21.*inner+4.0*(expr.brow_outer-neutral.brow_outer))
            # A smirk can be carried by one eye, even on an erased face.
            face_side = sign if float(gaze_range) > 0 else -sign
            h=max(.17,min(1.5,h*(1.+.22*face_side*expr.skew)))
            children=list(eye)
            for child in children:eye.remove(child)
            lid=ET.SubElement(eye,f"{NS}g",{"transform":f"translate(0 {offset:.4f}) rotate({angle:.4f}) scale(1.06 {h:.4f})"})
            lid.extend(children)
            continue
        if expr == neutral:
            continue
        slide = float(gaze_range) * (expr.gaze[0] - neutral.gaze[0])
        for ellipse in eye.iter(f"{NS}ellipse"):
            ellipse.set("cx", str(float(ellipse.get("cx")) + slide))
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


BROW_CENTERS = {"front": ((159,151), (210,151)), "front_3q": ((198,151), (241,152)), "side": ((231,151),)}
MOUTH = {"front": (185.5, 213, 16, 16), "front_3q": (226.5, 211, 14, 14),
         "side": (246, 213, 11, 11)}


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
        rx = min(rx, 254.6)
        wr = rx-x
    smile = expr.smile - neutral.smile
    yl,yr = y - 4*smile + 1.5*expr.skew, y-1.3-4*smile-1.5*expr.skew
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
        d.path(f'M{lx:.2f} {yl:.2f} Q{x:.2f} {y+2:.2f} {rx:.2f} {yr:.2f}',stroke=p.mouth,width=1.4)
    d.path(f'M{x-wl*.42:.2f} {y+opening+3:.2f} Q{x:.2f} {y+opening+4:.2f} {x+wr*.45:.2f} {y+opening+2:.2f}',stroke=p.lip,width=1.1)
    # Teeth are a simple flat band bounded by the authored cavity; local
    # definitions are retained with the mouth rather than shared globally.
    return ET.fromstring(f'<g xmlns="http://www.w3.org/2000/svg">{d.fragment()}</g>')


def fia_head_parts(ctx, parts, joints, *, look):
    fig, view, canvas = ctx.fig, ctx.view, ctx.cv
    p = art.LOOKS[look]
    defs, layers = _source(look, view.key, view.mirrored)
    neck = joints['neck']; ax, ay = canvas.xy(neck)
    scale = HEAD_SIZE * fig.hh * canvas.unit / HEAD_ART_HEIGHT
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
        add('face_lines',56.1 if view.key == 'front_3q' else 54,
            [_layer(layers,'nose-mouth',('mouth',))])
        expressions = face.expression_palette(fig.spec.face.expression_profile)
        neutral=expressions['neutral']
        for name, expr in expressions.items():
            if view.mirrored and flip == 1:
                expr=replace(expr,gaze=(-expr.gaze[0],expr.gaze[1]))
            en,bn=face.eyes_part(name),face.brows_part(name)
            add(en,54.2,[_eyes(layers,expr,neutral,palette=p)],channel=en+'_vis',default=int(name=='neutral'))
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
