"""From a clean character sheet to few, editable points.  trace() proposes the pieces, apply() edits them, label() draws them with their numbers

The bold ink line of the sheet separates its parts. Each area inside the ink is one piece: its outline goes to the middle of the
ink, and becomes the fewest points (with corners marked) from which the pen of the character code draws the same curve.
"""
import sys, io, json, math
import numpy as np, cv2, resvg_py
from PIL import Image
from ambition_sprite2d_renderer.targets.characters._alice_v3.head import smooth, c
K = 3; INK_BELOW, NOTCH, TOL = 40, 9, 2.0; HALF = 3.2 * K


def curve(pts):
    """The dense points of the pen's curve."""
    d = smooth(pts); v = [float(t) for t in d.replace('M', ' ').replace('C', ' ').replace('Z', ' ').replace(',', ' ').split() if t not in 'LM']; p = np.array(v).reshape(-1, 2); o = []
    for i in range(0, len(p) - 1, 3):
        if i + 3 < len(p): t = np.linspace(0, 1, 9)[:, None]; a, b, e, f = p[i:i + 4]; o.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * e + t ** 3 * f)
    return np.concatenate(o) if o else p
def off(dense, q):
    d = np.sqrt(((dense[:, None] - q[None]) ** 2).sum(2)); return d.min(1)
def fit(cn, tol):
    """Add a point where the curve is furthest from the outline, until it is close everywhere."""
    N = len(cn); step = max(4, N // 90); w = 7 * K
    def bend(i): a, b = cn[(i - w) % N] - cn[i], cn[(i + w) % N] - cn[i]; return math.degrees(math.acos(np.clip((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6), -1, 1)))
    ang = np.array([bend(i) for i in range(N)]); corners = [i for i in range(N) if ang[i] < 105 and ang[i] == ang[np.arange(i - w, i + w) % N].min()]; idx = sorted(set(corners)) or [0]
    while len(idx) < 3: idx = sorted(set(idx + [(idx[0] + N // 3) % N, (idx[0] + 2 * N // 3) % N]))
    for _ in range(46):
        pts = [c(*cn[i]) if i in corners else tuple(cn[i]) for i in idx]; e = off(cn[::step].astype(float), curve(pts)); k = int(e.argmax())
        if e[k] < tol: break
        j = k * step
        if min(min(abs(j - i), N - abs(j - i)) for i in idx) < 2 * K: e[k] = 0; k = int(e.argmax()); j = k * step
        idx = sorted(set(idx + [j]))
    return pts, float(e.max())


def trace(sheet, box, origin):
    x0, y0, x1, y1 = box; ox, oy = origin
    im = np.array(Image.open(sheet).convert('RGB'))[y0:y1, x0:x1]; big = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); ink = big.astype(int).max(2) < INK_BELOW
    paper = big[4, 4].astype(int); n, lab, st, _ = cv2.connectedComponentsWithStats((~ink).astype('uint8'), connectivity=4); pieces = []
    for i in range(1, n):
        if st[i, 4] < 60 * K * K: continue
        m = lab == i; col = np.median(big[m], 0).astype(int)
        if np.abs(col - paper).sum() < 24: continue
        disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r) | 1,) * 2); pad = int(NOTCH * K * 2)
        g = cv2.dilate(cv2.copyMakeBorder(m.astype('uint8'), pad, pad, pad, pad, cv2.BORDER_CONSTANT), disk(HALF))
        # one simple shape for each part: a brow, a fold or a shadow that cuts into it is another shape on top, so the cut is filled
        small = min(NOTCH, math.sqrt(st[i, 4]) / K * .16) * K; whole = cv2.morphologyEx(g, cv2.MORPH_CLOSE, disk(small)); bare = cv2.copyMakeBorder(((lab == 0) | (np.abs(big.astype(int) - paper).sum(2) > 40)).astype('uint8'), pad, pad, pad, pad, cv2.BORDER_CONSTANT)
        g = (g | (whole & bare))[pad:-pad, pad:-pad]; g = cv2.morphologyEx(g, cv2.MORPH_OPEN, disk(2.2 * K)) if st[i, 4] > 400 * K * K else g; cs, _ = cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cn = max(cs, key=len)[:, 0, :]
        pts, err = fit(cn, TOL * K); un = lambda q: (round(q[0] / K + x0 - ox, 1), round(q[1] / K + y0 - oy, 1)) + tuple(q[2:]); pieces.append(dict(colour='#%02x%02x%02x' % tuple(col), area=int(st[i, 4] / K / K), points=[un(q) for q in pts], err=round(err / K, 2)))
    pieces.sort(key=lambda p: -p['area'])
    for i, p in enumerate(pieces): p['name'] = str(i)
    return pieces


# ---- edits, from coarse to fine -----------------------------------------------------------------------------------------------------

def _mask(p, frame, grow=0):
    x0, y0, w, h = frame; q = ((curve([tuple(a) for a in p['points']]) - [x0, y0]) * K).round().astype(np.int32); m = np.zeros((h * K, w * K), np.uint8); cv2.fillPoly(m, [q], 1)
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * grow * K) | 1,) * 2)) if grow else m

def _frame(ps, pad=30):
    a = np.concatenate([np.array([q[:2] for q in p['points']]) for p in ps]); lo, hi = np.floor(a.min(0)) - pad, np.ceil(a.max(0)) + pad; return int(lo[0]), int(lo[1]), int(hi[0] - lo[0]), int(hi[1] - lo[1])

def _refit(p, m, frame, tol):
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); pts, _ = fit(max(cs, key=len)[:, 0, :], tol * K); p['points'] = [(round(q[0] / K + frame[0], 1), round(q[1] / K + frame[1], 1)) + tuple(q[2:]) for q in pts]

def apply(pieces, text):
    """One edit a line. The first words are the largest edits.

        name 3 vest                 call it by a name
        drop 12 13                  leave it out
        merge hair 4 7 9 gap 14     one part from several; gaps up to 14 are filled
        under face beard goggles    the part goes on beneath the others, with a simple edge there
        close trousers 12           fill cuts up to 12 wide
        simplify vest 4             fewer points: up to 4 away from the outline
        colour face #d98540
        order face hair             draw these first, in this order (the back is first)
        front hand sleeve           draw these last
        point vest 5 +3 -2          move point 5
        corner vest 5  /  round vest 5
        delete vest 5
    """
    find = lambda n: next(p for p in pieces if p['name'] == n); disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r * K) | 1,) * 2)
    for line in text.splitlines():
        w = line.split('#!')[0].split()
        if not w: continue
        op, a = w[0], w[1:]
        if op == 'name': find(a[0])['name'] = a[1]
        elif op == 'drop': pieces[:] = [p for p in pieces if p['name'] not in a]
        elif op == 'merge':
            gap = float(a[a.index('gap') + 1]) if 'gap' in a else 8; ids = a[1:a.index('gap')] if 'gap' in a else a[1:]; ps = [find(i) for i in ids]; f = _frame(ps, 40); m = np.zeros((f[3] * K, f[2] * K), np.uint8)
            alone = np.zeros_like(m); close = lambda x: cv2.morphologyEx(x, cv2.MORPH_CLOSE, disk(gap))
            for p in ps: q = _mask(p, f); m |= q; alone |= close(q)
            # fill only what is BETWEEN the parts: a cut that one part has by itself (a curl, a thumb) stays
            m = cv2.morphologyEx(m | (close(m) & ~alone & 1), cv2.MORPH_CLOSE, disk(4)); big = max(ps, key=lambda p: p['area']); big['name'] = a[0]; _refit(big, m, f, TOL); big['area'] = sum(p['area'] for p in ps); pieces[:] = [p for p in pieces if p is big or not any(p is q for q in ps)]
        elif op == 'under':
            p = find(a[0]); over = [find(i) for i in a[1:]]; f = _frame([p, *over], 40); m = _mask(p, f); cover = np.zeros_like(m)
            for q in over: cover |= _mask(q, f)
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); hull = np.zeros_like(m); cv2.fillPoly(hull, [cv2.convexHull(np.concatenate(cs))], 1); inside = cv2.erode(cover, disk(3))
            m = m | ((hull | cv2.dilate(m, disk(12))) & inside); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, disk(6)), cv2.MORPH_OPEN, disk(4)); _refit(p, m, f, TOL)
        elif op == 'close': p = find(a[0]); f = _frame([p], 60); _refit(p, cv2.morphologyEx(_mask(p, f), cv2.MORPH_CLOSE, disk(float(a[1]) / 2)), f, TOL)
        elif op == 'simplify': p = find(a[0]); f = _frame([p]); _refit(p, _mask(p, f), f, float(a[1]))
        elif op == 'colour': find(a[0])['colour'] = a[1]
        elif op == 'front': ps = [find(i) for i in a]; pieces[:] = [p for p in pieces if not any(p is q for q in ps)] + ps
        elif op == 'order': ps = [find(i) for i in a]; pieces[:] = ps + [p for p in pieces if not any(p is q for q in ps)]
        elif op in ('point', 'corner', 'round', 'delete'):
            pts = find(a[0])['points']; i = int(a[1]); q = pts[i]
            if op == 'point': pts[i] = (round(q[0] + float(a[2]), 1), round(q[1] + float(a[3]), 1)) + tuple(q[2:])
            elif op == 'corner': pts[i] = c(*q[:2])
            elif op == 'round': pts[i] = tuple(q[:2])
            else: del pts[i]
        else: raise ValueError(f'unknown edit: {line}')
    return pieces

def draw(pieces, view, s=2, numbers=False, points=()):
    x, y, w, h = view; body = ''.join(f'<path d="{smooth([tuple(q) for q in p["points"]])}" fill="{p["colour"]}" stroke="#14132a" stroke-width="6.4"/>' for p in pieces)
    if numbers:
        for p in pieces: a = np.array([q[:2] for q in p['points']]); m = _mask(p, (f := _frame([p]))); d = cv2.distanceTransform(m, cv2.DIST_L2, 5); j, i = np.unravel_index(d.argmax(), d.shape); body += f'<text x="{i / K + f[0]:.0f}" y="{j / K + f[1] + 5:.0f}" font-size="14" font-weight="bold" text-anchor="middle" fill="#fff" stroke="#c0006a" stroke-width="3.4" paint-order="stroke" font-family="DejaVu Sans">{p["name"]}</text>'
    for p in pieces:
        if p['name'] in points: body += ''.join(f'<circle cx="{q[0]}" cy="{q[1]}" r="3" fill="#0f0"/><text x="{q[0] + 4}" y="{q[1]}" font-size="9" font-family="DejaVu Sans">{i}</text>' for i, q in enumerate(p['points']))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w * s}" height="{h * s}"><rect x="-999" y="-999" width="3000" height="3000" fill="#dee3ef"/><g stroke-linejoin="round">{body}</g></svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert('RGB')
