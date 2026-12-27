"""Alice's staff moves, as key poses.
The near (right) hand holds the pole near its end, at the hip, and drives it. The far (left) hand is in front and guides it.
The feet stand on fixed places of the floor. The hips move over them, and a foot moves only in a step."""
import sys
from multiprocessing import Pool
from poses3 import *
TAIL = 92                      # the pole that always stays behind the near hand, along her forearm: she never pushes it out to its end
APART = 66                     # her hands stay this far apart, or she has no leverage
def staff(rear, angle, behind, grip, hips=(0, 0), back=(-68, 0, 0), front=(66, 0, 0), lean=4, head=0, tails=0):
    return Pose(rear_hand=rear, pole=(angle, max(behind, TAIL)), far_grip=max(grip, APART), root=hips, stance=(back, front), lean=lean, head=head, tails=tails, hands=('grasp', 'grasp'), rolls=(165, 20))
def side(pose): return replace(pose, rolls=(None, 20)), 'side'          # she has turned side-on
GUARD = staff((-30, -44), -13, 96, 108, hips=(0, 20))
# each move: (time, pose), then its face
MOVES = dict(
    guard=([(0, GUARD), (.5, replace(GUARD, root=(1, 25), rear_hand=(-34, -40))), (1, GUARD)], 'calm'),
    jab=([(0, GUARD), (.18, staff((-52, -46), -9, 52, 118, hips=(-8, 24), lean=0)),
          (.36, staff((26, -78), -3, 40, 74, hips=(20, 26), back=(-68, 14, 0), lean=12, tails=8)), (.52, staff((22, -77), -3, 40, 76, hips=(18, 26), back=(-68, 12, 0), lean=11, tails=4)), (1, GUARD)], 'determined'),
    # the thrust: she loads on the back foot, steps, and turns side-on, so the back shoulder goes in behind the pole
    step_thrust=([(0, GUARD), (.22, staff((-54, -52), -8, 104, 116, hips=(-18, 30), lean=-5)), (.34, staff((-36, -60), -6, 42, 108, hips=(18, 34), front=(116, -12, 14), lean=6, tails=8)),
          (.42, side(staff((66, -92), -3, 94, 78, hips=(64, 50), back=(-68, 10, 0), front=(170, 0, 0), lean=16, head=-6, tails=24))), (.48, side(staff((104, -97), -1, 92, 74, hips=(82, 60), back=(-68, 14, 0), front=(170, 0, 0), lean=22, head=-10, tails=26))),
          (.66, side(staff((100, -96), -1, 92, 74, hips=(80, 62), back=(-68, 13, 0), front=(170, 0, 0), lean=21, head=-10, tails=12))),
          (.8, staff((-14, -52), -10, 50, 104, hips=(26, 28), front=(112, -8, 10), lean=7)), (1, GUARD)], 'determined'),
    overhead_smash=([(0, GUARD), (.18, staff((30, -112), -64, 60, 64, hips=(-10, 22), lean=-3)), (.34, staff((34, -172), -122, 48, 46, hips=(-22, 28), back=(-72, 0, 0), front=(58, 0, 0), lean=-9, head=4)), (.44, staff((34, -174), -125, 48, 46, hips=(-24, 32), front=(62, 0, 0), lean=-10, head=4)),
          (.52, staff((40, -146), -62, 46, 60, hips=(22, 26), front=(110, -8, 8), lean=6, tails=10)), (.6, staff((30, -70), 10, 92, 78, hips=(48, 48), back=(-72, 20, 0), front=(132, 0, 0), lean=20, tails=26)),
          (.76, staff((28, -62), 18, 92, 78, hips=(48, 54), back=(-72, 18, 0), front=(132, 0, 0), lean=21, tails=10)), (1, GUARD)], 'angry'),
    rising_sweep=([(0, GUARD), (.22, staff((2, -66), 27, 62, 84, hips=(-6, 46), lean=12)), (.42, staff((12, -84), -42, 54, 84, hips=(10, 14), lean=-2, tails=-8)), (.54, staff((26, -132), -80, 52, 70, hips=(10, 2), lean=-7, head=-6, tails=-10)), (.68, staff((26, -134), -84, 52, 70, hips=(8, 4), lean=-7, head=-6)), (1, GUARD)], 'determined'),
    low_thrust=([(0, GUARD), (.24, staff((-34, -66), 11, 50, 112, hips=(-6, 72), back=(-82, 12, 0), front=(76, 0, 0), lean=12)), (.42, staff((20, -58), 21, 38, 78, hips=(22, 84), back=(-82, 26, 0), front=(90, 0, 0), lean=24, head=-8, tails=10)), (.58, staff((18, -57), 21, 38, 78, hips=(20, 84), back=(-82, 25, 0), front=(90, 0, 0), lean=23, head=-8)), (1, GUARD)], 'determined'),
)
def at(name, t):
    """The pose and the view at t. She turns in the middle of the way between two key poses."""
    keys = MOVES[name][0]; split = lambda x: x if isinstance(x, tuple) else (x, 'quarter')
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            (p, v), (q, w) = split(x), split(y); k = (t - a) / (b - a); k = k * k * (3 - 2 * k); u = v if k < .5 else w; return replace(blend(p, q, k), rolls=(None if u == 'side' else 165, 20)), u
B = (-190, -250, 800, 672)
Q0 = VIEWS['quarter']['crotch'][0]
def frame(a):
    n, t = a; (q, view) = at(n, t); al = mood(MOVES[n][1]); v = Placed(al, view, q)
    hold = math.dist(v.far_grip_at, far_along(v.arms[1]['wrist'], way(v.arms[1]['elbow'], v.arms[1]['wrist']), 17)); soles = []
    for J, R in zip(v.legs, v.rest_legs):
        a_ = R['ankle']; soles.append(max(turn((J['ankle'][0] + R[k][0] - a_[0], J['ankle'][1] + v.s.floor - a_[1]), J['ankle'], math.radians(J['pitch']))[1] for k in ('heel', 'toe')) - v.s.floor)
    return picture(f'<g transform="translate({Q0 - v.crotch[0]} 0)">{figure(al, view, q)}</g>', B, .5), hold, soles, q.stance
if __name__ == '__main__':
    N = 14; names = list(MOVES)
    with Pool(6) as p: r = p.map(frame, [(n, i / (N - 1)) for n in names for i in range(N)])
    for k, n in enumerate(names):
        f = r[k * N:(k + 1) * N]; print(n, 'hand off pole', round(max(x[1] for x in f), 1), 'planted foot off floor', round(max([abs(s) for x in f for s, g in zip(x[2], x[3]) if g[2] == 0] or [0]), 1))
    w, h = r[0][0].size; o = Image.new('RGB', (w * 7, h * len(names)))
    for k in range(len(names)):
        for x in range(7): o.paste(r[k * N + min(13, [0, 3, 5, 6, 7, 9, 11][x])][0], (x * w, k * h))
    o.save(sys.argv[1] + '.png')
    out = []
    for i in range(N):
        c_ = Image.new('RGB', (w * 3, h * 2))
        for k in range(len(names)): c_.paste(r[k * N + i][0], (k % 3 * w, k // 3 * h))
        out.append(c_)
    out[0].save(sys.argv[1] + '.gif', save_all=True, append_images=out[1:], duration=80, loop=0); print(o.size)
