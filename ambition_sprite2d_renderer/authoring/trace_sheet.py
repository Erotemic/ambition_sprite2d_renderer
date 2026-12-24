"""Trace a character sheet to an SVG of flat pieces: the first step of a paper
doll such as Peyote Lean (`targets/characters/_peyote_lean_doll.py`).

    sheet = Sheet("concept.png", paper="#eee2d3")
    hat = sheet.piece("hat").take([(484, 152), (500, 112), ...])
    hat.fill([...], "#4f3730")      # paint what another piece hides
    write_svg("assets/someone.svg", [(hat, 12)], sheet.size)

A piece is cut by hand, with a polygon in the pixels of the sheet. `trace` then
finds its flat colours, keeps the pen line, closes the outside with one contour
and gives straight-segment outlines, which a pose can bend point by point.
The other steps are by hand: choose the cuts, paint what is hidden, and give
each piece its joint and its line (the `Piece` table of the doll).

This needs OpenCV and SciPy, and it runs one time for each sheet. The SVG is
the source after that: edit the SVG, and do not trace the sheet again.
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

INK = "#241814"


def _rgb(c):
    c = c.lstrip("#")
    return np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)], np.uint8)


class Sheet:
    """The picture that pieces are cut from, and which of it is bare paper."""

    def __init__(self, path, paper):
        self.rgb = np.array(Image.open(path).convert("RGB"))
        self.size = self.rgb.shape[1], self.rgb.shape[0]
        lab = cv2.cvtColor(self.rgb, cv2.COLOR_RGB2LAB).astype(float)
        bare = cv2.cvtColor(_rgb(paper)[None, None], cv2.COLOR_RGB2LAB)[0, 0].astype(float)
        near = (np.abs(lab - bare).max(2) < 13).astype(np.uint8)
        _, label, stats, _ = cv2.connectedComponentsWithStats(near, connectivity=4)
        # A small light area is a highlight of the figure, not paper.
        paper_mask = np.isin(label, [i for i in range(1, len(stats)) if stats[i, 4] > 700])
        self.paper = cv2.dilate(paper_mask.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0

    def piece(self, name):
        return Cut(self, name)


class Cut:
    """One piece: its pixels, at their place on the sheet."""

    def __init__(self, sheet, name):
        w, h = sheet.size
        self.sheet, self.name = sheet, name
        self.rgb, self.a = np.zeros((h, w, 3), np.uint8), np.zeros((h, w), bool)

    def _inside(self, polygon):
        m = np.zeros(self.a.shape, np.uint8)
        cv2.fillPoly(m, [np.round(np.array(polygon, float) * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
        return m > 127

    def take(self, polygon, holes=(), keep_paper=False):
        """Cut the pixels of the sheet inside ``polygon``."""
        m = self._inside(polygon)
        for hole in holes:
            m &= ~self._inside(hole)
        if not keep_paper:
            m &= ~self.sheet.paper
        self.rgb[m] = self.sheet.rgb[m]
        self.a |= m
        return self

    def fill(self, polygon, color):
        """Paint a part that the sheet does not show."""
        m = self._inside(polygon)
        self.rgb[m] = _rgb(color)
        self.a |= m
        return self

    def shade(self, polygon, color):
        """Paint only on the piece."""
        self.rgb[self._inside(polygon) & self.a] = _rgb(color)
        return self

    def cut(self, polygon):
        self.a &= ~self._inside(polygon)
        return self


def _clean(p):
    a = p.a.astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, cc, st, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    for i in range(1, n):
        if st[i, 4] < 60:
            a[cc == i] = 0
    # small holes
    inv = 1 - a
    n, cc, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    for i in range(1, n):
        if st[i, 4] < 40:
            a[cc == i] = 1
    return a


#: Samples for each pixel of the sheet, in one direction.
U = 2


def _flatten(p, k, ink=3.0, seed=0):
    a = _clean(p)
    ys, xs = np.nonzero(a)
    y0, y1, x0, x1 = max(0, ys.min() - 8), ys.max() + 9, max(0, xs.min() - 8), xs.max() + 9
    a = a[y0:y1, x0:x1]
    pa = p.a[y0:y1, x0:x1].astype(np.uint8)
    # the rim of a cut holds the paper's colour: take the colours from inside it
    ok = cv2.erode(pa, np.ones((3, 3), np.uint8)) > 0
    idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    rgb = p.rgb[y0:y1, x0:x1][tuple(idx)]
    rgb = cv2.resize(rgb, None, fx=U, fy=U, interpolation=cv2.INTER_CUBIC)
    af = cv2.resize(a.astype(np.float32), None, fx=U, fy=U, interpolation=cv2.INTER_LINEAR)
    a = (cv2.GaussianBlur(af, (0, 0), 1.2) > 0.5).astype(np.uint8)
    f = cv2.bilateralFilter(rgb, 9, 26, 4)
    f = cv2.bilateralFilter(f, 7, 20, 3)
    L = cv2.cvtColor(f, cv2.COLOR_RGB2LAB).astype(np.float32)
    # the clusters come from flat areas, not from the blended rims of the lines
    g = cv2.morphologyEx(L[..., 0], cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    flat = (a > 0) & (g < 14)
    s = L[flat]
    rng = np.random.default_rng(seed)
    s = s[rng.choice(len(s), min(len(s), 40000), replace=False)]
    cv2.setRNGSeed(3)
    _, _, C = cv2.kmeans(s, k, None, (3, 60, 0.3), 4, cv2.KMEANS_PP_CENTERS)
    if C[:, 0].min() > 40:
        C = np.vstack([C, [[28, 134, 134]]]).astype(np.float32)
        k += 1
    d = ((L[:, :, None] - C[None, None]) ** 2).sum(-1)
    lb = d.argmin(-1)
    # the pen line: darker than both of its sides
    raw = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)[..., 0]
    hat = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) - raw
    pen = ((hat > 30) & (raw < 92)).astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(pen, connectivity=8)
    for i in range(1, n):
        if st[i, 4] < 40:
            pen[cc == i] = 0
    lb[pen > 0] = int(C[:, 0].argmin())
    # a run thinner than two pixels between two fills is a blended rim; the ink stays
    dark = C[:, 0] < 62
    solid = np.zeros(lb.shape, bool)
    ker = np.ones((3, 3), np.uint8)
    for i in range(k):
        m = (lb == i).astype(np.uint8)
        solid |= (m > 0) if dark[i] else cv2.morphologyEx(m, cv2.MORPH_OPEN, ker) > 0
        n, cc, st, _ = cv2.connectedComponentsWithStats((solid & (lb == i)).astype(np.uint8), connectivity=8)
        sm = np.nonzero(st[:, 4] < 16)[0]
        if len(sm):
            solid &= ~(np.isin(cc, sm) & (lb == i))
    idx = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    lb = lb[tuple(idx)]
    pal = cv2.cvtColor(np.clip(np.round(C), 0, 255).astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0]
    out = pal[lb]
    dist = cv2.distanceTransform(1 - a, cv2.DIST_L2, 5)
    ring = (dist > 0) & (dist <= ink * U)
    out[ring] = _rgb(INK)
    al = (a > 0) | ring
    return out, al, (x0, y0)


def _outlines(mask, eps, minarea, Z=2):
    """Smooth sub-pixel outlines of a mask, holes as further rings."""
    m = cv2.resize(mask.astype(np.float32), None, fx=Z, fy=Z, interpolation=cv2.INTER_LINEAR)
    m = (cv2.GaussianBlur(m, (0, 0), Z * 0.45) > 0.5).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < minarea * Z * Z:
            continue
        q = cv2.approxPolyDP(c, eps * Z, True)[:, 0].astype(float)
        if len(q) >= 3:
            out.append((q + 0.5) / Z)
    return out


def trace(p, k, eps=0.8, speck=24, **kw):
    out, al, (x0, y0) = _flatten(p, k, **kw)
    code = (out[..., 0].astype(int) << 16) | (out[..., 1].astype(int) << 8) | out[..., 2]
    base = _outlines(al, eps, 8)
    paths = [(INK, [c / U + [x0, y0] for c in base])]
    comps = []
    for c in np.unique(code[al]):
        lab_, n = ndi.label((code == c) & al)
        for i, sl in enumerate(ndi.find_objects(lab_), 1):
            m = lab_[sl] == i
            area = m.sum()
            if area < speck:
                continue
            comps.append((int(ndi.binary_fill_holes(m).sum()), c, sl, m))
    comps.sort(key=lambda t: -t[0])
    for area, c, sl, m in comps:
        full = np.zeros((m.shape[0] + 4, m.shape[1] + 4), bool)
        full[2:-2, 2:-2] = ndi.binary_fill_holes(m)
        hole = np.zeros_like(full)
        hole[2:-2, 2:-2] = ~al[sl]
        # spread a little under the neighbours, so no gap shows between fills
        full = ndi.binary_dilation(full) & ~hole
        cs = _outlines(full, eps, 5)
        off = np.array([(sl[1].start - 2) / U + x0, (sl[0].start - 2) / U + y0])
        if cs:
            col = "#%06x" % c
            paths.append((col, [q / U + off for q in cs]))
    return paths


def path_of(subs):
    def n(v):
        return ("%.1f" % v).rstrip("0").rstrip(".")

    return "".join("M" + " ".join(n(x) + "," + n(y) for x, y in s) + "Z" for s in subs)


def write_svg(path, pieces, size):
    """``pieces``: (`Cut`, the number of its flat colours), back to front."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}">']
    for piece, colors in pieces:
        paths = "".join(f'<path fill="{c}" fill-rule="evenodd" d="{path_of(s)}"/>' for c, s in trace(piece, colors))
        out.append(f'<g id="{piece.name}">{paths}</g>')
    with open(path, "w") as file:
        file.write("\n".join([*out, "</svg>"]))
