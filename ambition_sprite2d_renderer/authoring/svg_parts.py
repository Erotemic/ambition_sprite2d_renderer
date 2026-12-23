"""Rasterize labelled subsets of a hand-authored SVG into per-part sprites.

The bone toolkit's other part kinds (``polygon``/``capsule``/``circle``) draw
procedural shapes from a palette. ``svg_parts`` instead lets a rig bind the
*actual* vector art a human drew in Inkscape: each rig ``sprite`` part names a
set of SVG element ids, and this module renders just those elements — with the
document's gradients, transforms and stacking intact — to a transparent raster
that the rig then pins to a bone and rotates.

The only source of truth is the SVG plus the ``.rig.json``; nothing binary is
written to disk. Re-author the SVG, re-render the sheet, and the rig follows.

Isolation works by *hiding everything else*: we keep ``<defs>`` (so gradient
fills resolve) and every ancestor ``transform`` (so the kept elements land in
their true document position), and set ``display:none`` on every other drawable
leaf and on sibling view layers. Every part is placed in the frame of the full
document viewBox, so a part's pivot is simply its joint position in SVG user
units; the render itself covers only a window about the part
(``_render_kept``).
"""

from __future__ import annotations

import copy
import io
import inspect
import math
import re
import warnings
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image

from ..profiling import profile

SVG_NS = "http://www.w3.org/2000/svg"
INK_NS = "http://www.inkscape.org/namespaces/inkscape"
SODIPODI_NS = "http://sodipodi.sourceforge.net/DTD/sodipodi-0.0.dtd"
XLINK_NS = "http://www.w3.org/1999/xlink"

# resvg renders mm-sized documents; 1 user unit == 1mm for these Inkscape files,
# so user-units -> pixels is dpi / MM_PER_INCH.
MM_PER_INCH = 25.4

#: Every SVG tag that PUTS INK ON THE CANVAS.
#:
#: ⛔⛔ A TAG MISSING HERE IS DRAWN INTO EVERY PART. The subset renderer keeps
#: what a part includes and HIDES every other drawable; a shape whose tag it
#: does not recognise is never hidden, so it survives into all fifteen parts and
#: is composited fifteen times, once per bone, each at that bone's transform.
#: `polyline` was missing, and the Projectile Polygon's mouth line is the only
#: polyline in the shipped art — which is why he grew a fan of dark strokes
#: across his face that got worse the more his bones rotated.
#:
#: ⇒ ADD A TAG HERE WHEN THE ART STARTS USING IT. The failure is silent, it
#: looks like an animation artifact rather than a missing entry, and it costs
#: nothing to be generous: hiding a tag that draws nothing is free.
_DRAWABLE = {
    "path",
    "polygon",
    "polyline",
    "rect",
    "ellipse",
    "circle",
    "line",
    "image",
    "use",
    "text",
}

for _prefix, _uri in (("", SVG_NS), ("inkscape", INK_NS),
                      ("sodipodi", SODIPODI_NS), ("xlink", XLINK_NS)):
    ET.register_namespace(_prefix, _uri)


_FALLBACK_WARNING_EMITTED = False


def _native_resvg_callable(module: object):
    """Return the compiled resvg entry point, never a Python compatibility shim."""
    svg_to_bytes = getattr(module, "svg_to_bytes", None)
    # `read_record` wraps the compiled function to see which fonts it can use.
    if callable(svg_to_bytes) and inspect.isbuiltin(inspect.unwrap(svg_to_bytes)):
        return svg_to_bytes
    return None


@profile
def _svg_to_png_bytes(svg_string: str, dpi: float) -> bytes:
    """Rasterize SVG, preferring native resvg and falling back to CairoSVG.

    CairoSVG is intentionally a compatibility path for authoring/review
    environments that do not have the ``resvg-py`` wheel installed.  Its
    antialiasing and SVG edge-case behavior can differ from resvg, so callers
    must not mistake fallback pixels for canonical publication output.
    """
    try:
        import resvg_py
    except (ImportError, ModuleNotFoundError):
        resvg_py = None

    svg_to_bytes = (
        _native_resvg_callable(resvg_py) if resvg_py is not None else None
    )
    if svg_to_bytes is not None:
        return bytes(svg_to_bytes(svg_string=svg_string, dpi=float(dpi)))

    try:
        import cairosvg
    except ModuleNotFoundError as ex:
        raise RuntimeError(
            "SVG sprite rendering requires native resvg-py; CairoSVG can be used "
            "as a review-only fallback when it is installed"
        ) from ex

    global _FALLBACK_WARNING_EMITTED
    if not _FALLBACK_WARNING_EMITTED:
        warnings.warn(
            "SVG RASTERIZER FALLBACK: native resvg_py is unavailable or is only "
            "a Python shim; using CairoSVG for authoring/review. Pixel bounds, "
            "antialiasing, and some SVG semantics may differ. Install resvg-py "
            "before treating generated pixels or rebuilt rig geometry as "
            "canonical.",
            RuntimeWarning,
            stacklevel=3,
        )
        _FALLBACK_WARNING_EMITTED = True
    return bytes(
        cairosvg.svg2png(
            bytestring=svg_string.encode("utf8"),
            dpi=float(dpi),
        )
    )

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _label(elem: ET.Element) -> Optional[str]:
    return elem.get(f"{{{INK_NS}}}label")


def _hide(elem: ET.Element) -> None:
    style = elem.get("style", "") or ""
    elem.set("style", (style + ";" if style else "") + "display:none")


@lru_cache(maxsize=16)
def _parse(svg_path: str, mtime_ns: int, size: int) -> bytes:
    """Cached raw SVG bytes, invalidated by source-file identity changes."""
    del mtime_ns, size
    return Path(svg_path).read_bytes()


def view_layers(root: ET.Element) -> List[str]:
    """Inkscape ``label``s of the top-level layers (the per-viewpoint groups)."""
    return [lbl for g in root if (lbl := _label(g)) is not None]


def _descendant_drawables(elem: ET.Element) -> List[ET.Element]:
    out: List[ET.Element] = []
    for child in elem.iter():
        if _local(child.tag) in _DRAWABLE:
            out.append(child)
    return out


@profile
def rasterize_subset(
    svg_path: Path,
    view: str,
    include_ids: Sequence[str],
    dpi: float,
    origin: Optional[Tuple[float, float]] = None,
) -> Tuple[Optional[Image.Image], Tuple[int, int], float]:
    """Render only ``include_ids`` (within layer ``view``) to a cropped RGBA.

    ``include_ids`` may name leaf elements or groups (a group keeps all its
    drawable descendants). Returns ``(image_or_None, (off_x, off_y), px_per_unit)``
    where the offset is the cropped image's top-left in full-canvas pixels and
    ``px_per_unit`` converts SVG user units to those pixels. ``None`` when the
    subset renders empty (e.g. a fully off-screen or transparent selection).

    ``origin`` (root user units, see ``view_pixel_origin``) is where pixel
    (0, 0) is: the offset is from it and the pixels are on its grid. With no
    origin it is the canvas's top-left corner.

    The expensive resvg result is cached process-wide by source-file identity,
    view, subset, and DPI. ``RigDocument`` also has a per-document prepared-part
    cache; this outer cache bridges sheet/canonical/portrait documents that use
    the same immutable SVG subset during one regeneration process. A copy is
    returned so callers cannot mutate the shared cache entry.
    """
    svg_path = Path(svg_path)
    stat = svg_path.stat()
    image, offset, px_per_unit = _rasterize_subset_cached(
        str(svg_path),
        int(stat.st_mtime_ns),
        int(stat.st_size),
        str(view),
        tuple(str(i) for i in include_ids),
        float(dpi),
        None if origin is None else (float(origin[0]), float(origin[1])),
    )
    return (image.copy() if image is not None else None), offset, px_per_unit


#: A view layer's ``data-rig-pixel-origin="X Y"``: where the view's pixel grid
#: starts, in the layer's OWN coordinates. A layer moved on the canvas (a cell
#: of a grid of views, dragged in Inkscape) takes its grid with it, so its art
#: is drawn on the same pixels wherever the cell is. Without it a part's
#: pixels follow the canvas, and moving a view by a distance that is not a
#: whole number of output pixels shifts its art by a fraction of a pixel.
PIXEL_ORIGIN_ATTR = "data-rig-pixel-origin"


def _affine(transform: Optional[str]) -> Tuple[float, float, float, float, float, float]:
    """The ``(a, b, c, d, e, f)`` matrix of an SVG ``transform`` (translate,
    scale, matrix and rotate, composed left to right)."""
    import re

    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    def mul(p, q):
        a, b, c, d, e, f = p
        A, B, C, D, E, F = q
        return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)

    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", transform or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "translate":
            q = (1.0, 0.0, 0.0, 1.0, v[0], v[1] if len(v) > 1 else 0.0)
        elif name == "scale":
            q = (v[0], 0.0, 0.0, v[1] if len(v) > 1 else v[0], 0.0, 0.0)
        elif name == "matrix":
            q = tuple(v[:6])
        elif name == "rotate":
            r = math.radians(v[0])
            cx, cy = (v[1], v[2]) if len(v) > 2 else (0.0, 0.0)
            q = mul(mul((1.0, 0.0, 0.0, 1.0, cx, cy), (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0.0, 0.0)), (1.0, 0.0, 0.0, 1.0, -cx, -cy))
        else:
            raise ValueError(f"unsupported SVG transform {name!r}")
        m = mul(m, q)
    return m


def view_pixel_origin(svg_path: Path, view: str) -> Optional[Tuple[float, float]]:
    """The root-space point of the ``view`` layer's ``data-rig-pixel-origin``
    (``PIXEL_ORIGIN_ATTR``), or ``None`` when the layer has none."""
    root = ET.fromstring(Path(svg_path).read_bytes())
    parent = {child: node for node in root.iter() for child in node}
    layer = next((e for e in root.iter() if _label(e) == view), None)
    if layer is None or not layer.get(PIXEL_ORIGIN_ATTR):
        return None
    x, y = (float(v) for v in layer.get(PIXEL_ORIGIN_ATTR).replace(",", " ").split())
    node = layer
    while node is not None and node is not root:
        a, b, c, d, e, f = _affine(node.get("transform"))
        x, y = a * x + c * y + e, b * x + d * y + f
        node = parent.get(node)
    return (x, y)


#: Tags that draw nothing by themselves. A document of only these and
#: `_DRAWABLE` tags is drawn a part at a time by `_selective_subset`.
_INERT = {"svg", "g", "defs", "title", "desc", "metadata", "namedview", "clipPath", "mask", "linearGradient",
          "radialGradient", "stop", "pattern", "filter", "marker", "symbol", "tspan", "textPath"}


class _Document:
    """A parsed rig document, shared by every part drawn from it. It is never
    changed: a part is drawn from a copy of the elements it needs."""

    def __init__(self, raw: bytes) -> None:
        self.root = ET.fromstring(raw)
        self.by_id: Dict[str, ET.Element] = {}
        self.parent: Dict[ET.Element, ET.Element] = {}
        for node in self.root.iter():
            for child in node:
                self.parent[child] = node
            eid = node.get("id")
            if eid is not None:
                self.by_id[eid] = node
        local = {_local(node.tag) for node in self.root.iter()}
        #: Whether `_selective_subset` may draw its parts: every tag draws
        #: nothing by itself or is one that the subset hides when it is not
        #: kept (a `<style>`, whose selectors depend on the elements around
        #: them, is neither).
        self.selective = all(tag in _DRAWABLE or tag in _INERT or tag.startswith("fe") for tag in local)
        #: Every id that an attribute refers to (`url(#id)`, `href="#id"`).
        self.referenced: set = set()
        for node in self.root.iter():
            for value in node.attrib.values():
                if "#" in value:
                    self.referenced.update(a or b for a, b in _REFERENCE.findall(value))
        #: The elements (by `id()`) that are, or hold, an element referred to.
        self.holds: set = set()
        for node in self.root.iter():
            if node.get("id") in self.referenced:
                cur: Optional[ET.Element] = node
                while cur is not None and id(cur) not in self.holds:
                    self.holds.add(id(cur))
                    cur = self.parent.get(cur)


@lru_cache(maxsize=8)
def _document(svg_path: str, mtime_ns: int, size: int) -> _Document:
    return _Document(_parse(svg_path, mtime_ns, size))


def _selective_subset(doc: _Document, view: str, include_ids: Tuple[str, ...]) -> Tuple[ET.Element, set]:
    """The document of one part, and its kept elements (by `id()`): the
    same picture as the whole document with every other shape hidden, built
    without copying what cannot draw.

    It copies the kept elements, their ancestors, and each subtree that
    something refers to (a gradient, a clip path, the target of a `use`),
    and hides what it copies by the rules of the whole-document path: a view
    layer that hosts no kept art, and each drawable that is not kept. What it
    leaves out is the art of the other parts and views, which that path
    hides, and elements that draw nothing."""
    keep_src: set = set()
    for iid in include_ids:
        elem = doc.by_id.get(iid)
        if elem is None or id(elem) in keep_src:
            continue
        cur: Optional[ET.Element] = elem
        while cur is not None:
            keep_src.add(id(cur))
            cur = doc.parent.get(cur)
        for child in elem.iter():
            keep_src.add(id(child))

    keep: set = set()
    kept_uses: List[ET.Element] = []

    def copy_of(node: ET.Element, whole: bool) -> Optional[ET.Element]:
        # `keep_src` has the kept elements, their subtrees and their
        # ancestors; an ancestor is copied, but not the rest of its subtree.
        kept = id(node) in keep_src
        whole = whole or node.get("id") in doc.referenced
        if not (kept or whole or id(node) in doc.holds):
            return None
        dup = ET.Element(node.tag, dict(node.attrib))
        dup.text, dup.tail = node.text, node.tail
        if kept:
            keep.add(id(dup))
            if _local(node.tag) == "use":
                kept_uses.append(dup)
        for child in node:
            sub = copy_of(child, whole)
            if sub is not None:
                dup.append(sub)
        return dup

    root = ET.Element(doc.root.tag, dict(doc.root.attrib))
    root.text = doc.root.text
    if id(doc.root) in keep_src:
        keep.add(id(root))
    for child in doc.root:
        sub = copy_of(child, False)
        if sub is None and _local(child.tag) == "defs":
            sub = ET.Element(child.tag, dict(child.attrib))
            sub.tail = child.tail
        if sub is not None:
            root.append(sub)

    defs = next((node for node in root if _local(node.tag) == "defs"), None)
    if defs is None:
        defs = ET.Element(f"{{{SVG_NS}}}defs")
        root.insert(0, defs)
    copied_targets: Dict[str, str] = {}

    def clone_ref_target(target_id: str) -> str:
        existing = copied_targets.get(target_id)
        if existing is not None:
            return existing
        target = doc.by_id.get(target_id)
        if target is None:
            return target_id
        new_id = f"subset_ref_{len(copied_targets)}_{target_id}"
        copied_targets[target_id] = new_id
        dup = copy.deepcopy(target)
        dup.set("id", new_id)
        for node in dup.iter():
            if node is not dup and node.get("id") is not None:
                node.attrib.pop("id", None)
            if _local(node.tag) == "use":
                href = node.get("href") or node.get(f"{{{XLINK_NS}}}href") or ""
                if href.startswith("#"):
                    ref_id = clone_ref_target(href[1:])
                    node.set("href", f"#{ref_id}")
                    node.set(f"{{{XLINK_NS}}}href", f"#{ref_id}")
        defs.append(dup)
        for node in dup.iter():
            keep.add(id(node))
        keep.add(id(defs))
        return new_id

    for use in kept_uses:
        href = use.get("href") or use.get(f"{{{XLINK_NS}}}href") or ""
        if href.startswith("#"):
            ref_id = clone_ref_target(href[1:])
            use.set("href", f"#{ref_id}")
            use.set(f"{{{XLINK_NS}}}href", f"#{ref_id}")
    _show_editor_only(root, keep)
    _hide_the_rest(root, keep, view)
    return root, keep


def _show_editor_only(root: ET.Element, keep: set) -> None:
    """An artist can switch mutually exclusive expression sublayers in
    Inkscape by toggling their display style. When the rig explicitly
    selects any editor-visibility-marked part, restore that part's paint
    without revealing its siblings. Otherwise hiding the default expression
    to inspect another one would accidentally delete sprite source pixels."""
    for elem in root.iter():
        if (id(elem) in keep and elem.get("data-rig-editor-visibility") == "editor-only"):
            style = elem.get("style", "")
            remaining = [entry.strip() for entry in style.split(";")
                         if entry.strip() and entry.strip().split(":", 1)[0].strip().lower() != "display"]
            if remaining:
                elem.set("style", ";".join(remaining))
            else:
                elem.attrib.pop("style", None)


def _hide_the_rest(root: ET.Element, keep: set, view: str) -> None:
    """Hide sibling view layers wholesale when they do not host any kept art,
    then every drawable leaf we don't keep."""
    for layer in root:
        if _label(layer) is not None and _label(layer) != view and not any(id(node) in keep for node in layer.iter()):
            _hide(layer)
    for elem in root.iter():
        if _local(elem.tag) in _DRAWABLE and id(elem) not in keep:
            _hide(elem)


@lru_cache(maxsize=1024)
@profile
def _rasterize_subset_cached(
    svg_path: str,
    mtime_ns: int,
    size: int,
    view: str,
    include_ids: Tuple[str, ...],
    dpi: float,
    origin: Optional[Tuple[float, float]] = None,
) -> Tuple[Optional[Image.Image], Tuple[int, int], float]:
    doc = _document(svg_path, mtime_ns, size)
    if doc.selective:
        root, keep = _selective_subset(doc, view, include_ids)
        image, offset = _render_kept(root, keep, float(dpi), origin)
        return image, offset, dpi / MM_PER_INCH
    raw = _parse(svg_path, mtime_ns, size)
    root = ET.fromstring(raw)

    by_id: Dict[str, ET.Element] = {}
    parent: Dict[ET.Element, ET.Element] = {}
    for node in root.iter():
        for child in node:
            parent[child] = node
        eid = node.get("id")
        if eid is not None:
            by_id[eid] = node

    keep: set[int] = set()
    kept_uses: list[ET.Element] = []

    def mark_kept(elem: ET.Element) -> None:
        if id(elem) in keep:
            return
        keep.add(id(elem))
        cur = elem
        while cur in parent:
            cur = parent[cur]
            keep.add(id(cur))
        for child in elem.iter():
            keep.add(id(child))
            if _local(child.tag) == "use":
                kept_uses.append(child)

    for iid in include_ids:
        elem = by_id.get(iid)
        if elem is not None:
            mark_kept(elem)

    defs = next((node for node in root if _local(node.tag) == "defs"), None)
    if defs is None:
        defs = ET.Element(f"{{{SVG_NS}}}defs")
        root.insert(0, defs)

    copied_targets: Dict[str, str] = {}

    def clone_ref_target(target_id: str) -> str:
        existing = copied_targets.get(target_id)
        if existing is not None:
            return existing
        target = by_id.get(target_id)
        if target is None:
            return target_id
        new_id = f"subset_ref_{len(copied_targets)}_{target_id}"
        copied_targets[target_id] = new_id
        dup = copy.deepcopy(target)
        dup.set("id", new_id)
        for node in dup.iter():
            if node is not dup and node.get("id") is not None:
                node.attrib.pop("id", None)
            if _local(node.tag) == "use":
                href = node.get("href") or node.get(f"{{{XLINK_NS}}}href") or ""
                if href.startswith("#"):
                    ref_id = clone_ref_target(href[1:])
                    node.set("href", f"#{ref_id}")
                    node.set(f"{{{XLINK_NS}}}href", f"#{ref_id}")
        defs.append(dup)
        for node in dup.iter():
            keep.add(id(node))
        keep.add(id(defs))
        return new_id

    for use in kept_uses:
        href = use.get("href") or use.get(f"{{{XLINK_NS}}}href") or ""
        if href.startswith("#"):
            ref_id = clone_ref_target(href[1:])
            use.set("href", f"#{ref_id}")
            use.set(f"{{{XLINK_NS}}}href", f"#{ref_id}")

    _show_editor_only(root, keep)
    _hide_the_rest(root, keep, view)
    _drop_hidden(root, keep)
    image, offset = _render_kept(root, keep, float(dpi), origin)
    return image, offset, dpi / MM_PER_INCH


def _hidden(elem: ET.Element) -> bool:
    """True when ``elem`` has ``display:none`` (its style wins over its
    ``display`` attribute, and the last declaration in the style wins)."""
    shown = elem.get("display")
    for entry in (elem.get("style") or "").split(";"):
        name, _, value = entry.partition(":")
        if name.strip().lower() == "display":
            shown = value.strip()
    return (shown or "").lower() == "none"


_REFERENCE = re.compile(r"url\(\s*['\"]?#([^)'\"\s]+)|^#(.+)$")


def _drop_hidden(root: ET.Element, keep: set) -> None:
    """Remove each hidden subtree that draws nothing for the subset.

    A part is drawn from the whole document with every other shape hidden,
    and the document goes to resvg as text. Most of that text is hidden art
    (the other views and the other parts), and writing it was most of the
    cost of a part. A ``display:none`` subtree draws nothing (nor does any
    element under it), so removing it changes no pixel, unless something refers to an id in it (a gradient, a
    clip path, a ``use``): such a subtree stays, and an element that is
    referred to stays whole. A kept element always stays
    (the coarse pass looks for it). A document with a ``<style>`` is left
    whole, because a CSS selector can depend on the elements around it."""
    if any(_local(node.tag) == "style" for node in root.iter()):
        return
    referenced = set()
    for node in root.iter():
        for value in node.attrib.values():
            if "#" in value:
                referenced.update(a or b for a, b in _REFERENCE.findall(value))

    def droppable(elem: ET.Element) -> bool:
        return all(id(node) not in keep and node.get("id") not in referenced for node in elem.iter())

    def prune(node: ET.Element, under_hidden: bool) -> None:
        # Under a hidden element nothing draws, hidden or not.
        for child in list(node):
            if child.get("id") in referenced:
                continue  # its content is what it refers to: a gradient's stops
            hidden = under_hidden or _hidden(child)
            if hidden and droppable(child):
                node.remove(child)
            else:
                prune(child, hidden)

    prune(root, False)


def _render_png(root: ET.Element, dpi: float) -> Image.Image:
    png = _svg_to_png_bytes(ET.tostring(root, encoding="unicode"), dpi)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def _render_full(root: ET.Element, dpi: float) -> Tuple[Optional[Image.Image], Tuple[int, int]]:
    """The kept art over the whole canvas, cropped to its paint."""
    img = _render_png(root, dpi)
    bbox = img.getbbox()
    if bbox is None:
        return None, (0, 0)
    return img.crop(bbox), (bbox[0], bbox[1])


#: The coarse pass that finds where a subset's paint is: this many output
#: pixels to the user unit. A canvas at no more than two times this is drawn
#: whole, because the coarse pass would cost as much as the render.
_COARSE_PX_PER_UNIT = 0.5


def _canvas_geometry(root: ET.Element) -> Optional[Tuple[float, float, float, float, float, float]]:
    """``(vb_x, vb_y, vb_w, vb_h, width_mm, height_mm)`` of a document sized in
    mm with a viewBox, or ``None`` for any other sizing."""
    vb = (root.get("viewBox") or "").replace(",", " ").split()
    width, height = root.get("width") or "", root.get("height") or ""
    if len(vb) != 4 or not width.endswith("mm") or not height.endswith("mm"):
        return None
    if root.get("preserveAspectRatio") not in (None, "xMidYMid", "xMidYMid meet"):
        return None
    try:
        vb_x, vb_y, vb_w, vb_h = (float(v) for v in vb)
        width_mm, height_mm = float(width[:-2]), float(height[:-2])
    except ValueError:
        return None
    if vb_w <= 0 or vb_h <= 0 or width_mm <= 0 or height_mm <= 0:
        return None
    return vb_x, vb_y, vb_w, vb_h, width_mm, height_mm


def _render_kept(
    root: ET.Element, keep: set, dpi: float, origin: Optional[Tuple[float, float]] = None
) -> Tuple[Optional[Image.Image], Tuple[int, int]]:
    """The kept art, cropped to its paint, with its offset in pixels from
    ``origin`` (root user units; the canvas's top-left corner when ``None``).

    The art is drawn only in a window about it, not over the whole canvas: a
    part of a sheet with many views is a small piece of a large canvas, and a
    full-canvas render paid for all of it on every part. A coarse pass, with
    each kept shape opaque, finds the window, with a margin of two coarse
    pixels; its origin is on a whole output pixel, so the pixels are those of
    a full-canvas render (to the rounding of resvg's single-precision
    transform: an edge pixel can differ by a few levels). A document that is
    not sized in mm with a viewBox, or a small canvas, is drawn whole.

    ⛔ The coarse pass must never make paint SMALLER: it raised the stroke of
    each shape to a fixed width, which shrank a leg drawn as an 18-unit
    stroke, and the window cut the leg off.
    """
    geometry = _canvas_geometry(root)
    if geometry is None:
        if origin is not None:
            raise ValueError("a pixel origin needs a document sized in mm with a viewBox")
        return _render_full(root, dpi)
    vb_x, vb_y, vb_w, vb_h, width_mm, height_mm = geometry
    px_per_unit = dpi / MM_PER_INCH * width_mm / vb_w
    if origin is None and px_per_unit <= 2.0 * _COARSE_PX_PER_UNIT:
        return _render_full(root, dpi)
    origin_x, origin_y = (vb_x, vb_y) if origin is None else origin
    # The canvas, in pixels from the origin.
    lo_x, lo_y = math.floor((vb_x - origin_x) * px_per_unit + 1e-6), math.floor((vb_y - origin_y) * px_per_unit + 1e-6)
    hi_x = lo_x + max(1, math.floor(width_mm * dpi / MM_PER_INCH + 0.5))
    hi_y = lo_y + max(1, math.floor(height_mm * dpi / MM_PER_INCH + 0.5))

    # Coarse pass: every kept shape opaque, so nothing faint is lost.
    coarse_px_per_unit = min(px_per_unit, _COARSE_PX_PER_UNIT)
    boosted: List[Tuple[ET.Element, Optional[str]]] = []
    for elem in root.iter():
        if id(elem) in keep and _local(elem.tag) in _DRAWABLE and _local(elem.tag) != "use":
            style = elem.get("style")
            boosted.append((elem, style))
            elem.set(
                "style",
                (style + ";" if style else "")
                + "opacity:1;fill-opacity:1;stroke-opacity:1",
            )
    try:
        coarse = _render_png(root, dpi * coarse_px_per_unit / px_per_unit)
    finally:
        for elem, style in boosted:
            if style is None:
                elem.attrib.pop("style", None)
            else:
                elem.set("style", style)
    coarse_box = coarse.getbbox()
    if coarse_box is None:
        return None, (0, 0)

    # The coarse box in pixels from the origin, with a margin of two coarse pixels.
    scale = px_per_unit / coarse_px_per_unit
    pad = 2 * math.ceil(scale) + 2
    shift_x, shift_y = (vb_x - origin_x) * px_per_unit, (vb_y - origin_y) * px_per_unit
    x0 = max(lo_x, math.floor(coarse_box[0] * scale + shift_x) - pad)
    y0 = max(lo_y, math.floor(coarse_box[1] * scale + shift_y) - pad)
    x1 = min(hi_x, math.ceil(coarse_box[2] * scale + shift_x) + pad)
    y1 = min(hi_y, math.ceil(coarse_box[3] * scale + shift_y) + pad)
    if x1 <= x0 or y1 <= y0:
        return None, (0, 0)

    # The window: the same scale, its corner on a whole pixel from the origin.
    saved = {key: root.get(key) for key in ("viewBox", "width", "height")}
    root.set(
        "viewBox",
        f"{origin_x + x0 / px_per_unit!r} {origin_y + y0 / px_per_unit!r} "
        f"{(x1 - x0) / px_per_unit!r} {(y1 - y0) / px_per_unit!r}",
    )
    root.set("width", f"{x1 - x0}px")
    root.set("height", f"{y1 - y0}px")
    try:
        img = _render_png(root, dpi)
    finally:
        for key, value in saved.items():
            if value is None:
                root.attrib.pop(key, None)
            else:
                root.set(key, value)
    bbox = img.getbbox()
    if bbox is None:
        return None, (0, 0)
    return img.crop(bbox), (x0 + bbox[0], y0 + bbox[1])
