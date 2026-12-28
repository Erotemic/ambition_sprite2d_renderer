"""Ask the sheet about one part: its outline, or its width along a limb. The answer is numbers for the hand-built figure."""
import numpy as np, sheetfit as S
from ambition_sprite2d_renderer.targets.characters._bob_v2.drawing import VIEWS
CX = dict(front=265, quarter=632, side=960, back=1270); BOX = dict(front=(60, 20, 440, 912), quarter=(440, 20, 768, 912), side=(800, 20, 1040, 912), back=(1090, 20, 1440, 912)); _c = {}
def pieces(view):
    if view not in _c: _c[view] = S.trace('turnaround.webp', BOX[view], (CX[view], 236))
    return _c[view]
def at(view, x, y):
    """The smallest piece that covers a place."""
    ok = [p for p in pieces(view) if (lambda f, m: 0 <= (y - f[1]) * S.K < m.shape[0] and 0 <= (x - f[0]) * S.K < m.shape[1] and m[int((y - f[1]) * S.K), int((x - f[0]) * S.K)])(f := S._frame([p]), S._mask(p, f))]
    return min(ok, key=lambda p: p['area'])
def widths(view, x, ys):
    """Left and right edge of the piece at x, at each height."""
    out = []
    for y in ys:
        p = at(view, x if not callable(x) else x(y), y); f = S._frame([p]); r = np.where(S._mask(p, f)[int((y - f[1]) * S.K)])[0] / S.K + f[0]; k = x if not callable(x) else x(y); r = r[(r > k - 90) & (r < k + 90)]; out.append((y, round(float(r.min())), round(float(r.max()))))
    return out
if __name__ == '__main__':
    for v in ('front', 'quarter', 'side', 'back'):
        for i, J in enumerate(VIEWS[v]['legs']):
            if v == 'side' and i: continue
            H, K_, A = J['hip'], J['knee'], J['ankle']; axis = lambda y: H[0] + (K_[0] - H[0]) * (y - H[1]) / (K_[1] - H[1]) if y < K_[1] else K_[0] + (A[0] - K_[0]) * (y - K_[1]) / (A[1] - K_[1])
            try: print(v, 'leg', i, [(y, round(a - axis(y)), round(b - axis(y))) for y, a, b in widths(v, axis, (330, 360, 392, 420, 450, 480, 496))])
            except Exception as e: print(v, i, repr(e)[:80])
    for v, x, y in (('front', -90, 275), ('quarter', -40, 280), ('side', 14, 262), ('back', 60, 285)): p = at(v, x, y); print('bag', v, p['colour'], [q[:2] for q in p['points']])
