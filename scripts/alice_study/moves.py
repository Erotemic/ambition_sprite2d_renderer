"""Alice's staff moves, as key poses.
The near (right) hand holds the pole near its end, at the hip, and drives it. The far (left) hand is in front and guides it.
The feet stand on fixed places of the floor. The hips move over them, and a foot moves only in a step."""
import sys
from multiprocessing import Pool
from poses3 import *
TAIL = 124                     # the pole that always stays behind the near hand, along her forearm: she never pushes it out to its end
APART = 66                     # her hands stay this far apart, or she has no leverage
def staff(rear, angle, behind, grip, hips=(0, 0), back=(-96, 0, 0), front=(86, 0, 0), lean=4, head=0, tails=0, shrug=0, elbow=1):
    return Pose(rear_hand=rear, pole=(angle, max(behind, TAIL)), far_grip=max(grip, APART), shrug=shrug, elbow=elbow, root=hips, stance=(back, front), lean=lean, head=head, tails=tails, hands=('grasp', 'grasp'), rolls=(165, 20))
def side(pose): return replace(pose, rolls=(None, 20)), 'side'          # she has turned side-on
GUARD = staff((-30, -46), -13, 96, 108, hips=(-4, 44))
B0, F0 = (-96, 0, 0), (86, 0, 0)          # where her feet stand on guard
# Stances from staff forms: on guard she sits between her feet; a thrust or a chop ends in a bow stance (front knee bent, back leg
# nearly straight); a low move sits on the back leg with the front leg stretched out. Each move: (time, pose), then its face.
MOVES = dict(
    guard=([(0, GUARD), (.5, replace(GUARD, root=(-3, 49), rear_hand=(-30, -44))), (1, GUARD)], 'calm'),
    jab=([(0, GUARD), (.18, staff((-52, -50), -9, 104, 118, hips=(-20, 50), lean=-1)),
          (.36, staff((26, -80), -3, 92, 78, hips=(34, 52), back=(-96, 6, 0), lean=12, tails=8)), (.52, staff((22, -79), -3, 92, 78, hips=(32, 53), back=(-96, 5, 0), lean=11, tails=4)), (1, GUARD)], 'determined'),
    # the thrust: she loads on the back foot, steps, and turns side-on, so the back shoulder goes in behind the pole
    step_thrust=([(0, GUARD), (.22, staff((-56, -54), -8, 104, 116, hips=(-34, 60), lean=-6)), (.34, staff((-34, -62), -6, 96, 108, hips=(20, 56), front=(140, -12, 14), lean=6, tails=8)),
          (.42, side(staff((66, -92), -3, 94, 78, hips=(74, 70), back=(-96, 4, 0), front=(196, 0, 0), lean=14, head=-5, tails=24))), (.48, side(staff((104, -97), -1, 92, 74, hips=(98, 84), back=(-96, 10, 0), front=(196, 0, 0), lean=20, head=-9, tails=26))),
          (.66, side(staff((100, -96), -1, 92, 74, hips=(96, 86), back=(-96, 9, 0), front=(196, 0, 0), lean=19, head=-9, tails=12))),
          (.8, staff((-14, -56), -10, 96, 104, hips=(28, 48), front=(130, -8, 10), lean=6)), (1, GUARD)], 'determined'),
    # the chop: her shoulders lift, so both hands go over the top of her head and the pole never crosses her face. Then her hands
    # lead and the tip comes after them in a big arc
    overhead_smash=([(0, GUARD), (.1, staff((-22, -92), -24, 124, 100, hips=(-10, 40), lean=0)), (.2, staff((-66, -184), -30, 124, 92, hips=(-20, 34), lean=-3, shrug=14, elbow=-.5)),
          (.3, staff((-70, -238), -26, 124, 90, hips=(-26, 32), lean=-4, head=3, shrug=30, elbow=-1)), (.42, staff((-74, -240), -30, 124, 88, hips=(-32, 38), lean=-6, head=4, shrug=30, elbow=-1)),
          (.5, staff((-16, -176), -66, 124, 76, hips=(18, 40), front=(130, -8, 12), lean=2, tails=10, shrug=12, elbow=-.4)), (.57, staff((28, -84), 4, 124, 84, hips=(62, 72), back=(-96, 8, 0), front=(160, 0, 0), lean=20, tails=26)),
          (.74, staff((26, -68), 19, 124, 84, hips=(62, 80), back=(-96, 8, 0), front=(160, 0, 0), lean=22, tails=10)), (.88, staff((-6, -56), -2, 124, 100, hips=(28, 50), front=(118, -6, 8), lean=9)), (1, GUARD)], 'angry'),
    rising_sweep=([(0, GUARD), (.22, staff((-6, -62), 30, 92, 84, hips=(-22, 74), lean=14)), (.4, staff((8, -86), -32, 92, 84, hips=(20, 44), lean=0, tails=-8)), (.5, staff((14, -146), -76, 92, 72, hips=(26, 22), back=(-96, 14, 0), lean=-8, head=-6, tails=-12)), (.68, staff((12, -150), -86, 92, 72, hips=(24, 22), back=(-96, 14, 0), lean=-9, head=-7, tails=-4)), (1, GUARD)], 'determined'),
    low_thrust=([(0, GUARD), (.26, staff((-46, -66), 6, 100, 110, hips=(-48, 92), front=(128, 0, 0), lean=12)), (.42, staff((14, -62), 13, 92, 80, hips=(-26, 112), front=(150, 0, 0), lean=30, head=-14, tails=10)), (.6, staff((12, -61), 13, 92, 80, hips=(-28, 112), front=(150, 0, 0), lean=29, head=-14, tails=4)), (.8, staff((-24, -56), -4, 96, 104, hips=(-18, 72), front=(114, -6, 8), lean=12)), (1, GUARD)], 'determined'),
)
def at(name, t):
    """The pose and the view at t. She turns in the middle of the way between two key poses."""
    keys = MOVES[name][0]; split = lambda x: x if isinstance(x, tuple) else (x, 'quarter')
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            (p, v), (q, w) = split(x), split(y); k = (t - a) / (b - a); k = k * k * (3 - 2 * k); u = v if k < .5 else w; return replace(blend(p, q, k), rolls=(None if u == 'side' else 165, 20)), u
B = (-250, -330, 940, 752)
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
