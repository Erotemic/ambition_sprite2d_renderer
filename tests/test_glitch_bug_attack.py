"""The missing-texture bite follows the catalog action's move clock."""
import math

from ambition_sprite2d_renderer.targets.characters import glitch_bug as bug


def test_bite_reads_at_runtime_active_boundary():
    rows = {name: (n, ms) for name, n, ms in bug.ROWS}
    nw, dw = rows['windup']
    n, _ = rows['attack_side']
    assert nw*dw == bug.WINDUP_MS == 400
    assert (bug.ACTIVE_MS, bug.RECOVERY_MS) == (120, 450)
    first = math.floor(bug.WINDUP_MS / bug.MOVE_MS * n)
    after = math.ceil((bug.WINDUP_MS+bug.ACTIVE_MS) / bug.MOVE_MS * n)
    assert (first, after) == (16, 21)
    start = bug._attack_pose('windup', 0, nw)
    loaded = bug._attack_pose('windup', nw-1, nw)
    assert loaded.x < start.x
    assert loaded.tilt < -12
    assert loaded.jaw > .9 and loaded.charge > .9
    assert loaded.wave > start.wave
    assert bug._attack_pose('attack_side', first-1, n).load > .9
    strike = bug._attack_pose('attack_side', first, n)
    assert strike.reach == 1 and strike.jaw == 1 and strike.trail == 1
    assert strike.x > loaded.x+5
    active = [bug._attack_pose('attack_side', i, n) for i in range(first,after)]
    assert min(p.jaw for p in active) == 0
    assert max(p.snap for p in active) > .8
    end = bug._attack_pose('attack_side', n-1, n)
    assert end.x == start.x and end.bob == end.tilt == 0
    assert end.charge == end.tear == end.trail == end.jaw == 0
    events = bug.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert events[0]['t'] == bug.WINDUP_MS/bug.MOVE_MS
    assert events[1]['t'] == (bug.WINDUP_MS+bug.ACTIVE_MS)/bug.MOVE_MS


def test_attack_frames_fit_original_canvas_and_are_deterministic():
    for name, n, _ in bug.ROWS:
        if name not in ('windup', 'attack_side'):
            continue
        for i in range(n):
            im = bug._render_frame(name, i, n)
            assert im.size == bug.FRAME_SIZE
            x0, y0, x1, y1 = im.getchannel('A').getbbox()
            assert 0 < x0 < x1 < im.width, (name, i, (x0,y0,x1,y1))
            assert 0 < y0 < y1 < im.height, (name, i, (x0,y0,x1,y1))
    n = dict((name,n) for name,n,_ in bug.ROWS)['attack_side']
    i = math.floor(bug.WINDUP_MS*n/bug.MOVE_MS)
    assert bug._render_frame('attack_side',i,n).tobytes() == bug._render_frame('attack_side',i,n).tobytes()
    assert bug._render_frame('attack_side',n-1,n).tobytes() == bug._render_frame('idle',0,6).tobytes()
