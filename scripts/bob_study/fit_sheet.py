"""From a clean character sheet to few, editable points.  fit_sheet.py SHEET x0,y0,x1,y1 chin_x,chin_y OUT

The bold ink line of the sheet separates its parts. Each area inside the ink is one piece: its outline goes to the middle of the
ink, and becomes the fewest points (with corners marked) from which the pen of the character code draws the same curve.
"""
import sys, io, json, math
import numpy as np, cv2, resvg_py
from PIL import Image
from ambition_sprite2d_renderer.targets.characters._alice_v3.head import smooth, c
sheet, box, origin, out = sys.argv[1:]; x0, y0, x1, y1 = map(int, box.split(',')); ox, oy = map(float, origin.split(','))
im = np.array(Image.open(sheet).convert('RGB'))[y0:y1, x0:x1]; K = 3; INK_BELOW, NOTCH, TOL = 40, 9, 2.0; big = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); ink = big.astype(int).max(2) < INK_BELOW
paper = big[4, 4].astype(int); n, lab, st, _ = cv2.connectedComponentsWithStats((~ink).astype('uint8'), connectivity=4); HALF = 3.2 * K; pieces = []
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
pieces.sort(key=lambda p: -p['area']); json.dump(pieces, open(out + '.json', 'w'))
print(len(pieces), 'pieces,', sum(len(p['points']) for p in pieces), 'points; worst error', max(p['err'] for p in pieces), 'px')
for p in pieces[:16]: print(p['colour'], p['area'], len(p['points']), 'points', p['err'])
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0 - ox} {y0 - oy} {x1 - x0} {y1 - y0}" width="{(x1 - x0) * 2}" height="{(y1 - y0) * 2}"><rect x="-999" y="-999" width="3000" height="3000" fill="#dee3ef"/><g stroke-linejoin="round">' + ''.join(f'<path d="{smooth([tuple(q) for q in p["points"]])}" fill="{p["colour"]}" stroke="#14132a" stroke-width="6.4"/>' for p in pieces) + '</g></svg>'
r = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert('RGB'); o = Image.new('RGB', (r.width * 2 + 8, r.height)); o.paste(Image.fromarray(im).resize(r.size, Image.LANCZOS), (0, 0)); o.paste(r, (r.width + 8, 0)); o.save(out + '.png')
