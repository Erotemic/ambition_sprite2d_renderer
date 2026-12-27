"""Fia, the town mechanic, touched by the void and embraced by it: one woman,
three looks.

Fia Knoss works under Oiler (``docs/storylines/cannon.md``; her arc:
the story repo's ``the_fia_arc.md``; concept art:
``assets/concept_art/character-concepts/Fia``). The void draws her toward it
and changes her; at its fullest she is its form for a while. The game shows
that as three catalog rows, ``npc_fia``, ``npc_fia_touched`` and
``npc_fia_void``, worn by one body (``CharacterForm``; ``<<transform>>`` in a
conversation).

* Her specs: ``data/characters/fia/fia.chargen.yaml``,
  ``fia_touched.chargen.yaml`` and ``fia_void.chargen.yaml``: the same base,
  seed and body numbers, so the same rig and poses. Her clothes are the
  generator's: fingerless gloves, baggy trousers into chunky boots, a duster
  whose skirt flares. The void's look is the chargen family ``void`` (white
  ink on black).
* The independently authored head (``_fia_head_art.py``) supplies
  her face, hair, red cloth headwrap, freckles and expressions in all views.
  ``_fia_head.py`` places that art on the existing head and ponytail
  bones. Her body overlays (``scripts/draw_fia_overlays.py``) supply the belt,
  pouch, rolled sleeves and articulated coat. The touched look adds
  a black left hand and forearm and a white forelock; the Void look keeps the same head
  silhouette in black and white and the disintegrating coat hem.

Each look's sheet has a ``transform`` row: the change INTO that look (the
sheet of the look a body arrives at plays it, ``body::wear``) from the look
before it: Fia to touched, touched to the void, the void back to Fia. It is
drawn from one rig that holds both looks' parts (:func:`hybrid_rig`): each
frame shows each body region in the look it has reached. The void takes her
from the hands (the arm first, as the concept sheets have it), then the
arms, the legs, the body and last the head; leaving, it lets go of the head
first and the hands last.

The change happens inside a swirl of the void (Jon, 2026-11-25: "more like
jeff hinter's transform where it wraps around her, or maybe it sort of
'wooshes' around her like a swirl, almost like cosmic maryo"). Black ribbons
edged in white spiral up from her feet and close on her outline, as Jeff
Hinter's surface does, and the void fills her from the feet up behind them
(:func:`shroud`). Her regions change only while she is all void, so no
change shows; then the swirl and the void fade where they are (a swirl that
flew up and away would leave the frame). The void letting go of her
(:data:`LEAVING`) is its taking played backwards: the swirl fades in on the
void's look, the void drains from her head down as the ribbons unwind to her
feet, and she stands as Fia.

The swirl is effect layers composited around the hybrid rig's frame
(``rigdoc.composite_layer``): behind her, the shroud over her, and in front
of her.
"""

from __future__ import annotations

import copy
import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import yaml
from PIL import Image, ImageChops, ImageFilter

from ...authoring import rigdoc
from ...authoring.part_hierarchy import rig_track_parents
from ...authoring.secondary_motion import lagged_rotation_track
from ...chargen import extras
from ...chargen.body import Figure, build
from ...chargen.geometry import VIEW_BY_KEY
from ...chargen.motion import Clip, Kit, build_library, library_clips, three_quarter_grounded
from ...chargen.overlay import path_of as overlay_path
from ...chargen.face import expression_profile_path
from ...chargen.preview import PosePreview
from ...chargen.rig import PX_PER_CM, CharacterFiles, DrawnView, character_svg, draw_views, mirrored_views, one_sided, view_document, write_character
from ...authoring.facing_rows import MIRRORED_ROW
from ...chargen.sheets import COMPOSED, FIGHTER_REACTION_ROWS, PUBLISH_ROWS, RiggedCharacter, actor_metadata, row_demand, write_idle_canonical
from ...chargen.spec import CharacterSpec, check, complete
from ...core.draw import blending_draw
from ...core.measure import body_metrics_for_box
from ...chargen.svgout import El, SvgFragment
from . import _fia_void_fx as void_fx
from . import _fia_attack_motion_fx as attack_motion_fx
from ._fia_head import fia_head_parts, left_side
from ._fia_stance import GROUNDED_ROWS, LYING_ROWS, WHOLE_ROWS, arms_in_view, clear_face, gather_coat, lie_down, off_the_floor, own_rows
from ._fia_fighter import FIGHTER_ROWS, GROUND_ROLL_ROWS, fighter_library
from ._fia_void_motion import VOID_ROWS, void_library
from ambition_sprite2d_renderer.authoring.rig import smoothstep_between

DATA = Path(__file__).resolve().parents[2] / "data" / "characters" / "fia"


@dataclass(frozen=True)
class FiaLook:
    spec_file: str
    character_id: str
    display_name: str
    transform_from: str
    head: str


LOOKS = {
    "fia": FiaLook("fia.chargen.yaml", "npc_fia", "Fia", "fia_void", "normal"),
    "fia_touched": FiaLook("fia_touched.chargen.yaml", "npc_fia_touched", "Fia (touched)", "fia", "touched"),
    "fia_partial_void": FiaLook("fia_partial_void.chargen.yaml", "npc_fia_partial_void", "Fia (powered)", "fia", "touched"),
    "fia_void": FiaLook("fia_void.chargen.yaml", "npc_fia_void", "Fia (void)", "fia_touched", "void"),
    "fia_descent_void": FiaLook("fia_descent_void.chargen.yaml", "npc_fia_descent_void", "Fia (Descent Void)", "fia_void", "descent"),
}

#: The body regions in the order the void takes them; it gives them back in
#: the reverse order.
REGIONS = ("hands", "arms", "legs", "body", "head")
TRANSFORM_FRAMES = 18
TRANSFORM_FRAME_MS = 75
#: The span of the row (0..1) over which her regions change, one after
#: another, while the void covers all of her (:func:`shroud_reach` is 1 from
#: 0.38 to 0.64).
CHANGE_SPAN = (0.4, 0.6)
#: How much swirl each change has: the void's first touch is a gust, its
#: embrace (and so its letting go, the embrace played backwards) a
#: whirlwind.
SWIRL_STRENGTH = {"fia_touched": 0.6, "fia_partial_void": 0.8, "fia_void": 1.0, "fia_descent_void": 1.18, "fia": 1.0}
#: The looks whose transform row is the void letting go: the row plays the
#: change backwards, so the swirl turns and travels the other way.
LEAVING = frozenset({"fia"})
#: The view and pose the change is drawn in: her idle's.
TRANSFORM_VIEW = "front_3q"
TRANSFORM_POSE = "idle"

SVG_NS = "http://www.w3.org/2000/svg"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"
SOURCE_PREFIX = "src-"


def load_spec(target: str) -> CharacterSpec:
    return complete(yaml.safe_load((DATA / LOOKS[target].spec_file).read_text(encoding="utf8")))


def _neutral_color(color):
    """Void art must not inherit the shared generator's warm shadows."""
    if re.fullmatch(r'#[0-9a-fA-F]{6}',color):
        r,g,b=(int(color[i:i+2],16) for i in (1,3,5))
        v=round(.2126*r+.7152*g+.0722*b)
        return '#'+f'{v:02x}'*3
    return color


def _look_parts(ctx, parts, joints, *, look):
    out=fia_head_parts(ctx,parts,joints,look=look)
    if look not in ('void','descent'):return out
    # Change paint colors, never SVG IDs or coordinates. This includes the
    # authored overlay fragments and all the shared clothing/skin parts.
    def neutral(el, part):
        if isinstance(el, El):
            fill,stroke=_neutral_color(el.fill),_neutral_color(el.stroke)
            # A hierarchy of light: retain the luminous outer contour,
            # reduce small construction seams rather than whitening every
            # separate patch of clothing. Keep eye and head artwork intact.
            if part.name.startswith(("face", "hair", "head")):
                return replace(el,fill=fill,stroke=stroke)
            if stroke in ('#f4f4f4','#f2f2f2','#ffffff') and el.width < 1.45:
                stroke='#bcbcbc' if el.width > .65 else '#8b8b8b'
            if fill in ('#f4f4f4','#f2f2f2') and el.width == 0 and ('legwear' in part.name or 'footwear' in part.name):
                fill='#c3c3c3'
            return replace(el,fill=fill,stroke=stroke)
        if isinstance(el, SvgFragment):
            return replace(el,xml=re.sub(r'((?:fill|stroke)=["\'])(#[0-9a-fA-F]{6})(?=["\'])',
                                         lambda m:m[1]+_neutral_color(m[2]),el.xml))
        return el
    return [replace(part,els=[neutral(el,part) for el in part.els]) for part in out]


def using_art(target: str):
    """Use the head art for this Fia look when drawing its body."""
    return extras.using(head=partial(_look_parts, look=LOOKS[target].head))


def region_of(part: str) -> str:
    """The body region a rig part belongs to (:data:`REGIONS`)."""
    if part.startswith(("hair", "head", "face", "neck_upper")):
        return "head"
    if "_hand" in part or "_arm_l" in part or "_grip" in part:
        return "hands"
    if "_arm_u" in part:
        return "arms"
    if "_leg" in part or "_foot" in part or "_skirt" in part:
        return "legs"
    return "body"


def _merged_svg(dst_svg: Path, src_cell: ET.Element, view: str, out: Path) -> None:
    """Add source shapes to the matching destination cell and scope their IDs."""
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("inkscape", INKSCAPE_NS)
    dst = ET.parse(dst_svg)
    cell_id = f"view-{view}"
    dst_cell = next(el for el in dst.iter(f"{{{SVG_NS}}}g") if el.get("id") == cell_id)
    ids = {el.get("id"): SOURCE_PREFIX + el.get("id")
           for el in src_cell.iter() if el.get("id")}
    for child in list(src_cell):
        child = copy.deepcopy(child)
        for el in child.iter():
            for attr, value in list(el.attrib.items()):
                if attr == "id":
                    el.set(attr, ids[value])
                elif attr.endswith("href") and value.startswith("#"):
                    el.set(attr, "#" + ids.get(value[1:], value[1:]))
                elif "url(#" in value:
                    el.set(attr, re.sub(r"url\(#([^)]*)\)",
                                        lambda m: "url(#" + ids.get(m[1], m[1]) + ")", value))
        dst_cell.append(child)
    dst.write(out, encoding="utf-8", xml_declaration=True)


def hybrid_rig(src_spec: CharacterSpec, src_fig: Figure, src_view: DrawnView, dst_rig: Path, out_dir: Path,
               *, source_target: str, target: str) -> Path:
    """Bind both looks to the destination skeleton and motion.

    Tag each part with its look and region. Keep its track name.
    """
    dst = json.loads(dst_rig.read_text())
    svg = out_dir / f"{dst_rig.stem}.transform.svg"
    view = src_view.view
    if (dst["chargen"]["view"] != view.key or bool(dst["chargen"].get("mirrored")) != view.mirrored
            or dst["svg_source"]["origin"] != [src_view.cell_x, 0.0]):
        raise ValueError(f"{dst_rig.name}: transformation art must use the same view and cell")
    src = view_document(src_spec, src_fig, src_view, svg, out_dir)
    if src["bones"] != dst["bones"]:
        raise ValueError(f"{src_spec.name} and {dst_rig.name} have different bones: the looks must share a body")
    out_dir.mkdir(parents=True, exist_ok=True)
    source_svg = ET.fromstring(character_svg(src_spec, drawn=(src_fig, [src_view])))
    src_cell = next(el for el in source_svg.iter(f"{{{SVG_NS}}}g") if el.get("id") == f"view-{view.key}")
    _merged_svg(dst_rig.parent / dst["svg_source"]["path"], src_cell, view.key, svg)
    doc = copy.deepcopy(dst)
    doc["svg_source"] = dict(dst["svg_source"], path=svg.name)
    parts = []
    for part in dst["parts"]:
        parts.append(dict(part, feature=f"to:{region_of(part['name'])}"))
    for part in src["parts"]:
        parts.append(dict(part, include=[SOURCE_PREFIX + i for i in part.get("include", [])],
                          feature=f"from:{region_of(part['name'])}"))
    doc["parts"] = parts
    doc["features"] = {}
    # The two Void looks now have distinct idle stances. Author their
    # transition in the same spatial motion library instead of switching
    # to the arrival stance on the first transformation frame. The art
    # still changes region-by-region only under the existing shroud.
    if target in void_fx.VOID_LEVELS or source_target in void_fx.VOID_LEVELS:
        dest_fig=build(check(load_spec(target)))
        src_lib=motion_library(source_target,src_fig)
        dst_lib=motion_library(target,dest_fig)
        start=src_lib['idle'].keys[0][1]
        end=dst_lib['idle'].keys[0][1]
        name='form_stance'
        clip=Clip(name,TRANSFORM_FRAMES,TRANSFORM_FRAME_MS,False,
                  [(0.,start),(.26,start),(.74,end),(1.,end)],view=TRANSFORM_VIEW,category='idle')
        # The mirrored authored figure normally receives the same compiled
        # channels as the right-facing rig; use its canonical view here too.
        cv=VIEW_BY_KEY[TRANSFORM_VIEW]
        stance=library_clips(dest_fig,cv,dst,names=(name,),library={name:clip})[name]
        src_idle=fia_clips(src_fig,cv,src,names=('idle',),library=src_lib,target=source_target)['idle']
        dst_idle=dst['clips']['idle']
        # Exact hair/cloth endpoints, including the powered idle bias.
        for k in ('ponytail','near_coat','far_coat','near_coat_hem','far_coat_hem'):
            a=rigdoc.sample_channel_spec(src_idle['channels'].get(k,{'const':0.}),0.,True)
            b=rigdoc.sample_channel_spec(dst_idle['channels'].get(k,{'const':0.}),0.,True)
            stance['channels'][k]={'keys':[[0.,a,'smooth'],[.26,a,'smooth'],[.74,b,'smooth'],[1.,b,'smooth']]}
        # The depth solver can choose a different tie-break for a static
        # hold within a longer clip. Lock the held endpoints to the actual
        # idle paint order so the last transformed frame does not pop.
        for k in set(src_idle['channels']) & set(dst_idle['channels']):
            if not k.startswith('depth_group.') or k not in stance['channels']:
                continue
            tr=stance['channels'][k]
            a=rigdoc.sample_channel_spec(src_idle['channels'][k],0.,True)
            b=rigdoc.sample_channel_spec(dst_idle['channels'][k],0.,True)
            ts=[i/(TRANSFORM_FRAMES-1) for i in range(TRANSFORM_FRAMES)]
            stance['channels'][k]={'keys':[[t,a if t<=.26 else b if t>=.74 else rigdoc.sample_channel_spec(tr,t,False),'hold'] for t in ts]}
        doc['clips'][name]=stance
    path = out_dir / f"{dst_rig.stem}.transform.rig.json"
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf8")
    return path


def stage_features(changed: int, order: Sequence[str]) -> Dict[str, bool]:
    """The rig features of a transform frame in which the first ``changed``
    regions of ``order`` show the arriving look."""
    done = set(order[:changed])
    out = {}
    for region in REGIONS:
        out[f"to:{region}"] = region in done
        out[f"from:{region}"] = region not in done
    return out


def changed_regions(u: float) -> int:
    """How many regions show the arriving look at ``u`` of the change."""
    return round(5 * smoothstep_between(*CHANGE_SPAN, u))


def shroud_reach(u: float) -> Tuple[float, float]:
    """The void over her at ``u``: how far up her it has filled (0..1, just
    behind the ribbons' climb) and how opaque it is (it fades with them)."""
    return smoothstep_between(0.1, 0.38, u), 1.0 - smoothstep_between(0.64, 0.88, u)


#: Swirl colours: the void's black, edged in its white.
SWIRL_CORE = (14, 14, 14, 255)
SWIRL_RIM = (244, 244, 244, 255)
#: The swirl is painted this many times larger and reduced, for clean edges.
SUPERSAMPLE = 3


class Silhouette:
    """Her outline in a frame: the middle of her and her half width at each
    row, so the swirl can wrap her shape (Jeff Hinter's surface is fitted to
    his outline the same way)."""

    def __init__(self, frame: Image.Image) -> None:
        alpha = frame.getchannel("A").point(lambda a: 255 if a > 40 else 0)
        self.mask = alpha
        x0, y0, x1, y1 = alpha.getbbox()
        self.top, self.bottom, self.height = y0, y1, y1 - y0
        w = alpha.width
        data = alpha.tobytes()
        cols = [x for y in range(y0, y1) for x in range(x0, x1) if data[y * w + x]]
        cols.sort()
        self.cx = cols[len(cols) // 2]
        half = []
        for y in range(y0, y1):
            row = data[y * w + x0:y * w + x1]
            xs = [x0 + i for i, a in enumerate(row) if a]
            half.append(max(abs(xs[0] - self.cx), abs(xs[-1] - self.cx)) if xs else 0)
        # The widest of the rows near each row: a ribbon passes outside a
        # hand or a hem as well as the waist beside it.
        win = max(1, self.height // 20)
        self.half = [max(half[max(0, i - win):i + win + 1]) for i in range(len(half))]

    def half_at(self, y: float) -> float:
        i = int(round(y - self.top))
        return float(self.half[max(0, min(len(self.half) - 1, i))])


def _ribbon_runs(sil: Silhouette, u: float, strength: float, phase: float):
    """One ribbon of the swirl at ``u``: runs of (points, widths, in front)
    along a helix that rises up her, closes on her outline, spins, and at the
    end thins away where it is."""
    H = sil.height
    rise = smoothstep_between(0.02, 0.36, u)  # how far up her the ribbon has climbed
    close = smoothstep_between(0.04, 0.34, u)  # how near her outline it is
    fade = smoothstep_between(0.64, 0.94, u)  # it thins to nothing, in place
    spin = 2.0 * math.pi * (3.4 * u + 2.2 * u * u)
    turns = 1.7
    appear = smoothstep_between(0.0, 0.16, u)  # the first frame is her as she was
    thick = H * (0.022 + 0.022 * strength) * (1.0 - fade) * appear
    pad = H * (0.16 * (1.0 - close) + 0.015 + 0.03 * fade)
    span = 0.25 + 0.75 * rise
    points, widths, fronts = [], [], []
    m = 72
    for j in range(m + 1):
        s = j / m
        # The ribbon runs from its tail low on her to its head up at its reach.
        h = span * s
        y = sil.bottom - h * H * 1.02
        theta = phase + spin + turns * 2.0 * math.pi * s
        r = sil.half_at(y) + pad
        x = sil.cx + r * math.sin(theta)
        y += r * 0.24 * math.cos(theta)
        taper = math.sin(math.pi * min(1.0, s * 1.15)) ** 0.7 if s * 1.15 < 1.0 else max(0.0, 1.0 - (s * 1.15 - 1.0) * 6)
        points.append((x, y))
        widths.append(thick * max(0.0, taper))
        fronts.append(math.cos(theta) > 0.0)
    runs, cur = [], [0]
    for j in range(1, m + 1):
        if fronts[j] != fronts[cur[-1]]:
            cur.append(j)  # the run ends where it turns, overlapping by one
            runs.append(cur)
            cur = [j]
        else:
            cur.append(j)
    runs.append(cur)
    return [([points[j] for j in run], [widths[j] for j in run], fronts[run[len(run) // 2]]) for run in runs if len(run) > 1]


def _band(points, widths, grow: float, k: float):
    """The outline of a ribbon of ``widths`` along ``points``, ``grow`` wider
    each side, scaled ``k``."""
    left, right = [], []
    for j, (x, y) in enumerate(points):
        a, b = points[max(0, j - 1)], points[min(len(points) - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        w = widths[j] / 2 + min(grow, widths[j] * 0.35)
        left.append(((x + nx * w) * k, (y + ny * w) * k))
        right.append(((x - nx * w) * k, (y - ny * w) * k))
    return left + right[::-1]


def swirl_layers(sil: Silhouette, size: Tuple[int, int], u: float, strength: float) -> Tuple[Image.Image, Image.Image]:
    """The swirl at ``u``: what passes behind her and what passes in front."""
    k = SUPERSAMPLE
    big = (size[0] * k, size[1] * k)
    back, front = Image.new("RGBA", big, (0, 0, 0, 0)), Image.new("RGBA", big, (0, 0, 0, 0))
    db, df = blending_draw(back), blending_draw(front)
    rim = max(1.0, sil.height * 0.006)
    ribbons = 3 if strength >= 0.8 else 2
    runs = []
    for r in range(ribbons):
        runs += _ribbon_runs(sil, u, strength, 2.0 * math.pi * r / ribbons)
    # A ribbon thinner than a pixel is gone (an empty band still rasterizes
    # as a hairline).
    runs = [run for run in runs if max(run[1]) >= 0.5]
    # Rims first, then cores, layer by layer: a ribbon crossing another in
    # the same layer reads as one band of black edged in white.
    for draw, front_layer in ((db, False), (df, True)):
        for pts, ws, f in runs:
            if f == front_layer:
                draw.polygon(_band(pts, ws, rim, k), fill=SWIRL_RIM)
        for pts, ws, f in runs:
            if f == front_layer:
                draw.polygon(_band(pts, ws, 0.0, k), fill=SWIRL_CORE)
    return back.resize(size, Image.LANCZOS), front.resize(size, Image.LANCZOS)


def shroud(sil: Silhouette, frame: Image.Image, filled: float, amount: float) -> Image.Image:
    """Her outline filled with the void's black and edged in white, from her
    feet up to ``filled`` of her height (with a soft edge), at ``amount``:
    filled and opaque she is all of it, as Jeff Hinter is all light at his
    lock, and her look changes under it."""
    rim = max(2, int(sil.height * 0.01) | 1)
    edge = sil.height * 0.1
    line = sil.bottom - filled * (sil.height + edge)
    ramp = [int(255 * amount * max(0.0, min(1.0, (y - line) / edge + 1.0))) for y in range(frame.height)]
    cover = Image.new("L", (1, frame.height))
    cover.putdata(ramp)
    cover = cover.resize(frame.size, Image.NEAREST)
    alpha = frame.getchannel("A")
    out = Image.new("RGBA", frame.size, SWIRL_RIM[:3] + (0,))
    out.putalpha(ImageChops.multiply(alpha.filter(ImageFilter.MaxFilter(rim)), cover))
    core = Image.new("RGBA", frame.size, SWIRL_CORE[:3] + (0,))
    core.putalpha(ImageChops.multiply(alpha.filter(ImageFilter.MinFilter(rim)), cover))
    out.alpha_composite(core)
    return out


class FiaPoseSheet(RiggedCharacter):
    """Use the same Void field for pose previews and published frames."""
    def __init__(self, rigs, rows, mirrored=None, *, target):
        super().__init__(rigs, rows, mirrored)
        self.target=target

    def _frame(self, animation, frame_idx, frame_count, *, figure_mirrored, raster_input=False):
        cycle = FIA_COMPOSED.get(animation)
        if cycle is None:
            return super()._frame(animation, frame_idx, frame_count,
                                  figure_mirrored=figure_mirrored, raster_input=raster_input)
        docs, other = ((self.mirrored_docs, self.docs) if figure_mirrored
                       else (self.docs, self.mirrored_docs or self.docs))
        view, left = cycle[int(frame_idx) % len(cycle)]
        doc = (other if left else docs)[view]
        still = turn_still(view)
        im = doc.render_frame(still, 0, int(doc.clips[still]["frames"]), raster_input=raster_input)
        return rigdoc.mirrored_canvas(im) if left else im

    def body_frame(self, animation, frame_idx, frame_count, *, raster_input=False):
        return super().render_frame(animation, frame_idx, frame_count, raster_input=raster_input)

    def pose_anchors(self, animation, frame_idx, frame_count):
        return attack_motion_fx.pose_anchors(self, animation, frame_idx, frame_count)

    def preview_frame(self, animation, frame_idx, frame_count, *, aura=True, attack_fx=True):
        body=self.body_frame(animation,frame_idx,frame_count)
        base=self.publication.mirror_of.get(animation,animation)
        level=void_fx.FIELD_LEVELS.get(self.target,0.) if aura else 0.
        # The powered look's turns are drawn from its parts alone: a composed
        # turn is other views' idle frames, and the part-first sheet keeps it
        # only while its frames are exactly those parts.
        if self.target in NO_TRANSFORM_ROW and base in FIA_COMPOSED:
            level = 0.
        amount=void_fx.row_amount(base,frame_idx,frame_count)
        mask=None
        if level > 0. and amount > .001 and not rigdoc.PAINTING:
            mask=self.body_frame(animation,frame_idx,frame_count,raster_input=True)
        frame=void_fx.compose(body,(frame_idx/max(1,frame_count))%1.,level,amount=amount,mask=mask,
                              surge=attack_motion_fx.release_surge(base,frame_idx,frame_count),
                              mirrored=animation!=base)
        return attack_motion_fx.compose(frame,self,animation,frame_idx,frame_count) if attack_fx else frame

    def render_frame(self, animation, frame_idx, frame_count):
        return self.preview_frame(animation, frame_idx, frame_count)


class FiaSheet(FiaPoseSheet):
    """Her rigs as sheet rows, and the ``transform`` row: the hybrid rig
    under a swirl of the void (:func:`swirl_layers`)."""

    def __init__(self, rigs: Dict[str, Path], rows: Sequence[str], transform_rig: Path, order: Sequence[str],
                 target: str = "fia_void", *, mirrored: Optional[Dict[str, Path]] = None,
                 mirrored_transform: Optional[Path] = None) -> None:
        super().__init__(rigs, rows, mirrored, target=target)
        self.transform = rigdoc.RigDocument.load(transform_rig)
        self.mirrored_transform = rigdoc.RigDocument.load(mirrored_transform) if mirrored_transform else None
        if bool(self.mirrored_docs) != bool(self.mirrored_transform):
            raise ValueError("Fia needs both the mirrored body and transformation rigs")
        self.order = tuple(order)
        body_views = [doc.data for doc in (*self.docs.values(), *self.mirrored_docs.values())]
        transform_stages = [
            dict(doc.data, features=stage_features(changed, self.order))
            for doc in (self.transform, self.mirrored_transform) if doc is not None
            for changed in range(len(REGIONS) + 1)
        ]
        self.track_parents = rig_track_parents(body_views + transform_stages)
        self.strength = SWIRL_STRENGTH.get(target, 1.0)
        self.leaving = target in LEAVING
        self._sil: Dict[Tuple[bool, int, int], Silhouette] = {}

    def rows(self) -> List[Tuple[str, int, int]]:
        out = super().rows() + [("transform", TRANSFORM_FRAMES, TRANSFORM_FRAME_MS)]
        if self.mirrored_transform is not None:
            out.append((MIRRORED_ROW.format("transform"), TRANSFORM_FRAMES, TRANSFORM_FRAME_MS))
        return out

    def mirror_of(self) -> Dict[str, str]:
        out = super().mirror_of()
        if self.mirrored_transform is not None:
            out[MIRRORED_ROW.format("transform")] = "transform"
        return out

    def _body(self, changed: int, mirrored: bool = False, frame_idx: int = 0,
              *, raster_input: bool = False) -> Image.Image:
        doc = self.mirrored_transform if mirrored else self.transform
        if doc is None:
            raise ValueError("Missing mirrored transformation rig")
        doc.data["features"] = stage_features(changed, self.order)
        if 'form_stance' in doc.clips:
            return doc.render_frame('form_stance',frame_idx,TRANSFORM_FRAMES,raster_input=raster_input)
        pose = doc.clips[TRANSFORM_POSE]
        return doc.render_frame(TRANSFORM_POSE, 0, int(pose["frames"]), raster_input=raster_input)

    def render_frame(self, animation: str, frame_idx: int, frame_count: int):
        mirrored = animation == MIRRORED_ROW.format("transform")
        if animation != "transform" and not mirrored:
            return super().render_frame(animation, frame_idx, frame_count)
        t = (frame_idx % TRANSFORM_FRAMES) / (TRANSFORM_FRAMES - 1)
        u = t
        if self.leaving:
            # The void's taking, backwards: at ``u`` she is as the taking
            # has her at ``1 - u``, with the regions it has not reached yet
            # already hers again.
            u = 1.0 - u
            changed = len(REGIONS) - changed_regions(u)
        else:
            changed = changed_regions(u)
        body = self._body(changed, mirrored, frame_idx % TRANSFORM_FRAMES)
        mask = body if rigdoc.PAINTING else self._body(changed, mirrored, frame_idx % TRANSFORM_FRAMES,
                                                     raster_input=True)
        key = (mirrored, changed, frame_idx % TRANSFORM_FRAMES)
        if key not in self._sil:
            self._sil[key] = Silhouette(mask)
        sil = self._sil[key]
        back, front = swirl_layers(sil, body.size, u, self.strength)
        canvas = Image.new("RGBA", body.size, (0, 0, 0, 0))
        rigdoc.composite_layer(canvas, back, (0, 0), name="swirl_back")
        rigdoc.composite_canvas(canvas, body, (0, 0))
        filled, amount = shroud_reach(u)
        if filled > 0.0 and amount > 0.01:
            rigdoc.composite_layer(canvas, shroud(sil, mask, filled, amount), (0, 0), name="swirl_shroud")
        rigdoc.composite_layer(canvas, front, (0, 0), name="swirl_front")
        # Aura is a separate composited layer. Ease from the source level to
        # the destination after/before the shroud, rather than popping it on
        # when a runtime swaps the animation row back to idle.
        source = void_fx.FIELD_LEVELS.get(LOOKS[self.target].transform_from,0.)
        dest = void_fx.FIELD_LEVELS.get(self.target,0.)
        if source or dest:
            canvas_out=Image.new('RGBA',canvas.size)
            if source and not dest:
                level, amount = source, 1.-smoothstep_between(0.,.29,t)
            elif dest and not source:
                level, amount = dest, smoothstep_between(.68,1.,t)
            else:
                level, amount = source+(dest-source)*smoothstep_between(.48,.91,t), 1.
            void_fx.surround(canvas_out, lambda under: rigdoc.composite_canvas(under, canvas),
                             mask, t, level, amount=amount)
            canvas=canvas_out
        return rigdoc.mirrored_canvas(canvas) if mirrored else canvas


def _metadata(target: str) -> dict:
    spec = load_spec(target)
    look = LOOKS[target]
    meta = actor_metadata(spec, character_id=look.character_id, description=DESCRIPTIONS[target])
    meta["actor"]["display_name"] = look.display_name
    meta["body"]["traits"] = ["humanoid", "story", "generated"] + (["void"] if target != "fia" else [])
    meta["tags"] = meta["body"]["traits"] + ["svg_rigged"]
    meta["visual"]["canonical_source"] = f"ambition_sprite2d_renderer/data/characters/fia/{look.spec_file}"
    meta["animation_bindings"]["ability.transform"] = {"animation": "transform", "events": []}
    return meta


DESCRIPTIONS = {
    "fia": ("Fia Knoss, the town mechanic who works under Oiler: freckled, dark hair "
            "in a big high ponytail that sweeps back in spiky locks, under a red cloth headwrap; a canvas duster with its sleeves "
            "rolled to the elbow and its skirt flaring, a belt over it with a tool pouch, "
            "fingerless leather gloves, baggy trousers into chunky work boots. No goggles. One of the first people to "
            "treat the player with kindness."),
    "fia_touched": ("Fia with the void's first traces on her: a white forelock, her left hand gone black with white "
                    "contours and the black creeping up that forearm. Her right hand "
                    "keeps its glove. More power, subtle changes."),
    "fia_partial_void": ("Touched Fia drawing on the void: the same woman, clothes and face as her touched look, "
                         "with the void's geometric field rising around her, fainter than in her full void form."),
    "fia_descent_void": "Fia in Descent Void: a stronger luminous monochrome field, expanded swept hair and spatial-collapse rings. An optional visual form; story and combat integration are separate.",
    "fia_void": ("Fia embraced by the void: the same woman drawn in the void's black and white. The same headwrap remains in silhouette. Her skin and clothes "
                 "are black edged in white, her swept black ponytail has white streaks and a luminous forelock, her eyes are "
                 "white, her coat comes apart at the hem, and an animated geometric Void field rises around her. A temporary, dangerous state of great power."),
}


#: The rigs written in this process, by look and output directory.
_RIGS: Dict[Tuple[str, str], CharacterFiles] = {}


def fia_clips(fig, view, doc, names=None, *, library=None, target="fia"):
    """Shared humanoid motion with independent hair and coat articulation.

    The three forms use the same track and pivot so a transformation doesn't
    displace the root. Foreshortened views use a quieter projected swing.
    """
    clips = library_clips(fig, view, doc, names=names, library=library)
    doc["frame"].setdefault("plant", {}).update(
        {row: "each" for row in (*GROUND_ROLL_ROWS, *GROUNDED_ROWS) if row in clips}
    )
    doc["frame"]["plant"].update({row: "row" for row in WHOLE_ROWS if row in clips})
    bones = {b["name"]: b for b in doc["bones"]}
    if "ponytail" not in bones:
        raise ValueError("Fia needs her authored ponytail attachment")
    strength = 0.30 + 0.70 * abs(view.s)
    for name, clip in clips.items():
        # Movement poses already carry torso/head lean and root bob. The hair
        # follows those rather than the limbs. A small trailing bias during
        # locomotion represents the direction of travel not in a local clip.
        bias = 20.0 if name == "fall" else -4.5 if name in {"run", "dash"} else -2.0 if name in {"walk", "fight_walk"} else 0.0
        clip["channels"]["ponytail"] = lagged_rotation_track(
            clip, {"head": strength, "torso": strength, "pelvis": strength,
                   "root_y": 4.5 * strength}, response_seconds=0.12,
            limit=15.0 * strength, bias=bias * strength,
            settle_end=name in {"land", "land_light", "land_hard", "land_recovery", "hurt", "walk_stop", "run_stop"})
        if name in {"jab", "smash_forward", "air_neutral", "special", "fia_rising_palm",
                    "air_up", "air_back", "air_down", "fia_body_drop", "fia_lift",
                    "fia_collar", "fia_dragon_dash", "attack_down", "smash_down", "dash_attack", "air_forward", "fia_set_pin"}:
            # Hair lags the actual load/drive/recovery, not an arbitrary
            # effect timeline. Fast punches settle more quickly.
            clip["channels"]["ponytail"] = lagged_rotation_track(
                clip, {"head":strength,"torso":strength,"pelvis":strength,"root_y":4.5*strength},
                response_seconds=.065 if name=="jab" else .105,
                limit=(19. if name=="jab" else 28.)*strength, settle_end=True)
        if name == "fia_dragon_dash":
            # The hair streams behind her while she flies level.
            clip["channels"]["ponytail"] = lagged_rotation_track(
                clip, {"head": strength, "torso": strength}, response_seconds=.07, limit=18.0 * strength,
                rest_drivers={"pelvis": -.55 * strength}, rest_limit=40.0)
        if name in LYING_ROWS:
            lie_down(clip)
        gather_coat(clip, bones, fig.H * PX_PER_CM)
        if target in void_fx.VOID_LEVELS and name in {"idle", "idle_side", "idle_back", "walk", "walk_away", "walk_toward", "taunt"}:
            # Persistent upward field gently lifts the existing hair and
            # coat tracks. No new bones, preserving all form hybrids.
            level=void_fx.VOID_LEVELS[target]
            clip["channels"]["ponytail"] = lagged_rotation_track(
                clip, {"head":strength, "torso":strength, "pelvis":strength,"root_y":4.5*strength},
                response_seconds=.16, limit=20.*strength, bias=(bias-6.*level)*strength)
    return clips


# Fia plays on a side-view stage, but her default drawing faces the camera
# by a quarter turn. These are art choices, not changes to actor facing.
FIA_DEFAULT_VIEW = "front_3q"
FIA_PROFILE_ROWS = frozenset({
    "idle_side", "fia_dragon_dash", "run", "run_stop", "dash", "dash_startup", "skid", "slide",
    "wall_slide", "wall_jump", "wall_cling", "ledge_hang", "ledge_climb",
    "ledge_roll", "ledge_attack", "crawl", "tumble", "roll", "roll_back", "double_jump",
    "prone_face_up", "prone_face_down", "sleep_start", "sleep", "wake", "getup_roll",
    "death", "death_idle", "getup", "getup_attack", "knockdown", "tech", "tech_roll", "wall_tech", "ceiling_tech", "teeter",
    "ledge_grab", "ledge_getup", "grabbed", "grabbed_pummel", "grab_release", "grab_escape",
    "shield_break_launch", "shield_break_fall", "shield_break_collapse", "shield_break_recover",
})
FIA_REAR_ROWS = {"idle_back": "back_3q", "walk_away": "back_3q",
                 "climb": "back", "ladder_climb": "back"}
# Reserve profile for intentional direction changes, not every contact.
# Normalized keys preserve the move clock and use existing view selection
# for both the visible limb and its attached Void energy.
FIA_PIVOTS = {
    "attack_down": ((0.,45.),(.20,45.),(.41,90.),(.51,90.),(.72,135.),(.89,45.),(1.,45.)),
    "dash_attack": ((0.,90.),(.15,45.),(.30,90.),(.48,90.),(.68,45.),(1.,45.)),
    "air_neutral": ((0.,45.),(.06,45.),(.13,90.),(.32,90.),(.45,45.),(1.,45.)),
    "air_back": ((0.,45.),(.22,45.),(.33,90.),(.65,90.),(.84,45.),(1.,45.)),
    "throw_back": ((0.,45.),(.28,45.),(.44,90.),(.62,90.),(.84,45.),(1.,45.)),
    "fia_redirect": ((0.,45.),(.30,45.),(.42,90.),(.54,135.),(.76,135.),(.88,90.),(1.,45.)),
    "fia_turn_throw": ((0.,45.),(.30,45.),(.42,90.),(.52,135.),(.80,135.),(.90,90.),(1.,45.)),
    "item_swing_back": ((0.,45.),(.28,45.),(.44,90.),(.62,90.),(.84,45.),(1.,45.)),
}
# The walking pivot starts/ends at the default visible stance. Keep the
# existing five-frame, 90-ms composed row contract, including left art.
FIA_COMPOSED = {
    "turnaround": (("front_3q",True),("front_3q",True),("front",False),
                   ("front_3q",False),("front_3q",False)),
    "turn_away": (("front_3q",True),("back_3q",True),("back",False),
                  ("back_3q",False),("front_3q",False)),
}


def turn_still(view):
    """The row whose first frame is the still of ``view`` in a composed turn."""
    return "idle_back" if view.startswith("back") else "idle"


def fia_demand(rows, library, *, keep_idle=True):
    """The clips that each view's rig must hold to draw ``rows``, with the
    stills of her composed turns."""
    demand = row_demand(rows, library, tuple(VIEW_BY_KEY), keep_idle=keep_idle)
    for row in rows:
        for view, _ in FIA_COMPOSED.get(row, ()):
            demand.setdefault(view, set()).add(turn_still(view))
    return demand


# Grounded strikes retain the side-view stage's planted target positions;
# the shoulders and face can still present three-quarter artwork.
FIA_PLANTED_ROWS = frozenset({"fight_idle", "fight_walk", "jab", "smash_forward",
    "special", "fia_set_pin", "fia_rising_palm", "attack_down", "fia_collar", "fia_redirect", "fia_turn_throw",
    "smash_down", "grab", "pummel", "throw_forward", "throw_up", "throw_down"})
FIA_TRAVEL_ROWS = frozenset({"walk", "walk_away", "walk_toward", "walk_stop",
    "run", "run_stop", "dash", "dash_startup", "skid", "fight_idle", "fight_walk"})


def normalize_fia_facing(library):
    """Choose a published view once, for all Fia looks and preview paths.

    Keep the authored poses, key times and contact cues. A previously
    fixed-stage combat turn remains fixed-stage even if it no longer
    visits profile, so the planted base does not follow the art angle.
    Explicit in-place facing cycles keep their own authored choreography.
    """
    result = {}
    for name, clip in library.items():
        if clip.facing_cycle or name in COMPOSED:
            result[name] = clip
            continue
        view = FIA_REAR_ROWS.get(name, "side" if name in FIA_PROFILE_ROWS else FIA_DEFAULT_VIEW)
        if name in FIA_PIVOTS:
            turn = FIA_PIVOTS[name]
            # Use the true starting art as the base frame clock.
            view = "side" if turn[0][1] == 90. else FIA_DEFAULT_VIEW
        elif clip.turn or name in FIA_PLANTED_ROWS:
            yaw = VIEW_BY_KEY[view].yaw
            turn = ((0., yaw), (1., yaw))
        else:
            turn = ()
        result[name] = replace(clip, view=view, turn=turn)
    return result


def motion_library(target, figure):
    def in_view(library):
        return clear_face(off_the_floor(normalize_fia_facing(arms_in_view(library, Kit(figure))), figure))

    # Standing, walking and the grounded actions in 3/4 on every look;
    # attacks, dash and air side-on (chargen.motion.THREE_QUARTER_GROUNDED).
    fighter = three_quarter_grounded(fighter_library(figure))
    own = own_rows(figure, fighter)
    if target in void_fx.VOID_LEVELS:
        # Only the full void changes how she stands. The powered look is
        # touched Fia with the void's field, and she stands as herself.
        own = {"fall": own["fall"]}
    fighter.update(own)
    if target == "fia":
        return in_view(fighter)
    # All looks use the same attack and travel choreography. Retain their
    # authored idle, speech and non-contact power displays.
    library = (void_library(figure, descent=target == "fia_descent_void")
               if target in void_fx.VOID_LEVELS else build_library(figure))
    rows = set(FIGHTER_ROWS) | FIA_TRAVEL_ROWS | {"jump", "attack", "attack_side", "jab", "attack_up",
                                "attack_down", "air_neutral", "special"}
    if target in void_fx.VOID_LEVELS:
        rows.discard("taunt")  # keep the powered display pose
    rows |= set(own)
    library.update({name: fighter[name] for name in rows})
    return in_view(three_quarter_grounded(library))


def _rigs(target: str, out_dir: Path) -> CharacterFiles:
    key = (target, str(out_dir))
    files = _RIGS.get(key)
    if files is None or not all(p.is_file() for p in (*files.rigs.values(), *files.mirrored_rigs.values())):
        with using_art(target):
            spec = load_spec(target)
            library = motion_library(target, build(check(spec)))
            files = write_character(spec, out_dir, clips=partial(fia_clips, library=library, target=target),
                                    library=library, clips_by_view=fia_demand(_rows(target), library))
        _RIGS[key] = files
    return files


#: Looks drawn without a transformation row of their own. The powered look is
#: touched Fia with the void's field: a costume, worn without a change of body
#: (a Smash skin), so it has no arrival to play.
NO_TRANSFORM_ROW = frozenset({"fia_partial_void"})


def _make_sheet(target: str, out_dir: Path):
    files = _rigs(target, out_dir)
    if target in NO_TRANSFORM_ROW:
        sheet = FiaPoseSheet(files.rigs, _rows(target), files.mirrored_rigs, target=target)
        sheet.track_parents = rig_track_parents(
            [doc.data for doc in (*sheet.docs.values(), *sheet.mirrored_docs.values())])
        return sheet
    return _with_transforms(target, files, _rows(target), out_dir)


def _with_transforms(target: str, files: CharacterFiles, rows: Sequence[str], out_dir: Path) -> FiaSheet:
    other = LOOKS[target].transform_from
    spec = load_spec(other)
    view = VIEW_BY_KEY[TRANSFORM_VIEW]
    views = [view]
    if files.mirrored_rigs:
        views.extend(mirrored_views(views))
    with using_art(other):
        fig, drawn = draw_views(spec, views, keep_cells=True)
    main, *mirrored = drawn
    transform_rig = hybrid_rig(spec, fig, main, files.rigs[TRANSFORM_VIEW], out_dir / "_transform",source_target=other,target=target)
    mirrored_transform = (hybrid_rig(spec, fig, mirrored[0], files.mirrored_rigs[TRANSFORM_VIEW],
                                     out_dir / "_transform_mirrored",source_target=other,target=target) if mirrored else None)
    order = tuple(reversed(REGIONS)) if target in LEAVING else REGIONS
    return FiaSheet(files.rigs, rows, transform_rig, order, target,
                    mirrored=files.mirrored_rigs, mirrored_transform=mirrored_transform)


def _rows(target: str) -> Tuple[str, ...]:
    return tuple(dict.fromkeys(PUBLISH_ROWS + ("sleep_start", "wake") + FIGHTER_ROWS + FIGHTER_REACTION_ROWS +
                                (VOID_ROWS if target in void_fx.VOID_LEVELS else ())))


def pose_rows(target: str, spec: CharacterSpec) -> List[str]:
    rows = list(_rows(target))
    mirrored = one_sided(spec)
    if mirrored:
        rows += [MIRRORED_ROW.format(name) for name in rows]
    return rows + ["transform"] + ([MIRRORED_ROW.format("transform")] if mirrored else [])


def prepare_pose(target: str, spec: CharacterSpec, row: str, out_dir: Path) -> RiggedCharacter:
    """Prepare the rigs used by one sheet row."""
    if row not in pose_rows(target, spec):
        raise ValueError(f"{target}: unknown pose row {row!r}")
    base = row.removesuffix(MIRRORED_ROW.format(""))
    figure = build(check(spec))
    library = motion_library(target, figure)
    demand = ({TRANSFORM_VIEW: {TRANSFORM_POSE}} if base == "transform"
              else fia_demand((base,), library, keep_idle=False))
    if base in GROUND_ROLL_ROWS:
        demand[library[base].view].add("idle")
    with using_art(target):
        files = write_character(spec, out_dir, clips=partial(fia_clips, library=library, target=target),
                                library=library, clips_by_view=demand, include_mirror=row != base or base in COMPOSED)
    if base == "transform":
        return _with_transforms(target, files, (), out_dir)
    return FiaPoseSheet(files.rigs, (base,), files.mirrored_rigs, target=target)


def _pose_inputs(target: str, row: str) -> Sequence[Path]:
    if row.removesuffix(MIRRORED_ROW.format("")) != "transform":
        return ()
    previous = LOOKS[target].transform_from
    spec = load_spec(previous)
    paths = (DATA / LOOKS[previous].spec_file,)
    return paths + ((overlay_path(spec.overlay),) if spec.overlay else ())


def _void_body_box(size):
    # Measured from the pre-polish idle in the reconstructed authoring
    # revision, before decorative hair and aura. Keep feet and game-scale
    # body extent fixed while the visual frame grows. Coordinates are in the
    # uncropped 384 x 512 rig frame, and scale with its render resolution.
    w,h=size
    return tuple(round(v*s) for v,s in zip((142,267,224,497),(w/384,h/512,w/384,h/512)))


def _make(target: str):
    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        from ...authoring.part_flipbook import publish_rig_flipbook
        from ...authoring.sheet_build import build_sheet

        out_dir = Path(out_dir)
        sheet = _make_sheet(target, out_dir)
        frame_transform: dict = {}
        outputs = build_sheet(
            parts=True,
            frame_transform_out=frame_transform,
            target=target,
            rows=sheet.rows(),
            render_fn=sheet.render_frame,
            out_dir=out_dir,
            frame_size=sheet.frame_size(),
            auto_crop=True,
            crop_margin=4,
            actor_metadata=_metadata(target),
            body_metrics_fn=(lambda fw,fh: body_metrics_for_box(
                _void_body_box(sheet.frame_size()),*sheet.frame_size())) if target in void_fx.VOID_LEVELS else None,
            sheet_tuning={"collision_scale": 1.7},
            mirror_of=sheet.mirror_of() or None,
            track_parents=sheet.track_parents,
        )
        keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
        parts = publish_rig_flipbook(target, sheet.rows(), sheet.render_frame, outputs, frame_transform, out_dir,
                                     track_parents=sheet.track_parents, gait_cycle_px=sheet.gait_cycles())
        return [Path(outputs[k]) for k in keys if outputs.get(k)] + list(parts.values())

    def render_canonical(out_dir: str | Path, **opts) -> Path:
        del opts
        if target in void_fx.VOID_LEVELS:
            from tempfile import TemporaryDirectory
            from ...authoring.sheet_build import write_canonical
            with TemporaryDirectory(prefix=f'{target}-idle-') as scratch:
                sheet=prepare_pose(target,load_spec(target),'idle',Path(scratch))
                return write_canonical(target,sheet.rows(),sheet.render_frame,Path(out_dir),frame_size=sheet.frame_size())
        with using_art(target):
            return write_idle_canonical(target, load_spec(target), Path(out_dir), clips=fia_clips)

    return {"render": render, "render_canonical": render_canonical, "actor_metadata": lambda: _metadata(target),
            "pose_preview": PosePreview(DATA / LOOKS[target].spec_file, partial(pose_rows, target), partial(prepare_pose, target),
                                        partial(_pose_inputs, target)),
            "data": [DATA / look.spec_file for look in LOOKS.values()] + [overlay_path(load_spec(t).overlay) for t in LOOKS if load_spec(t).overlay]
            + [expression_profile_path("fia"), Path(__file__).with_name("_fia_head_art.py"),
               Path(__file__).with_name("_fia_head.py"), Path(__file__).with_name("_fia_fighter.py"),
               Path(__file__).with_name("_fia_void_fx.py"),
               Path(__file__).with_name("_fia_attack_motion_fx.py")]}


TARGETS = {target: _make(target) for target in LOOKS}

__all__ = ["LOOKS", "REGIONS", "TARGETS", "TRANSFORM_FRAMES", "FiaSheet", "hybrid_rig", "load_spec", "region_of", "stage_features",
           "using_art"]
