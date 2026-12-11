"""Grounded, shoulder-led Plague Rat attack poses on the existing part rig."""
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import plague_rat as rat


def _tracks(monkeypatch, anim, index):
    count = next(n for name, n, _ in rat.ROWS if name == anim)
    tracks = {}
    original = rat.PartScene.finish

    def finish(self, *args, **kwargs):
        tracks.update({op.name: (op.at[0]/self.s, op.at[1]/self.s, op.degrees)
                       for op in self.ops})
        return original(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(rat.PartScene, 'finish', finish)
        rat._render_frame(anim, index, count)
    return tracks


def test_brace_thrust_and_jaw_closure(monkeypatch):
    idle = _tracks(monkeypatch, 'idle', 0)
    load = _tracks(monkeypatch, 'windup', 6)
    ready = _tracks(monkeypatch, 'windup', 10)
    strike = _tracks(monkeypatch, 'attack_side', 11)
    contact = _tracks(monkeypatch, 'attack_side', 14)
    end = _tracks(monkeypatch, 'attack_side', 26)
    assert load['torso'][0] < idle['torso'][0] - 10
    assert load['torso'][1] > idle['torso'][1] + 5
    assert ready['near_fore_paw'][0] > idle['near_fore_paw'][0]
    assert ready['near_hind_paw'][0] < idle['near_hind_paw'][0]
    assert strike['skull'][0] > ready['skull'][0] + 30
    assert strike['jaw'][2] - strike['skull'][2] > 30
    assert contact['jaw'][2] - contact['skull'][2] < 5
    assert contact['torso'][2] > strike['torso'][2]
    assert contact['near_fore_paw'][1] == rat.GROUND-4
    for part in ('torso', 'skull', 'near_fore_paw', 'near_hind_paw', 'far_fore_paw', 'far_hind_paw'):
        assert end[part] == idle[part]


def test_grounded_attack_and_staggered_steps(monkeypatch):
    paws = ('near_fore_paw', 'near_hind_paw', 'far_fore_paw', 'far_hind_paw')
    rest = (rat.GROUND-4, rat.GROUND-4, rat.GROUND-17, rat.GROUND-17)
    for anim in ('walk', 'run', 'windup', 'attack_side'):
        count = next(n for name, n, _ in rat.ROWS if name == anim)
        steps = []
        for i in range(count):
            frame = _tracks(monkeypatch, anim, i)
            grounded = tuple(frame[p][1] == y for p, y in zip(paws, rest))
            assert any(grounded), (anim, i)
            if anim == 'attack_side':
                assert grounded[1], i  # load-bearing near hind paw
            steps.append(grounded)
        assert len(set(steps)) > 1, anim


def test_attack_timing_and_reusable_parts():
    rows = [r for r in rat.ROWS if r[0] in ('windup', 'attack_side')]
    assert rows == [('windup', 11, 50), ('attack_side', 27, 50)]
    assert 'windup' not in rat.LOOPS
    events = rat.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert events[0]['t'] == pytest.approx(.55/1.35)
    assert events[1]['t'] == pytest.approx(.75/1.35)
    x0, _, x1, y1 = rat.BODY_BOX
    book = build_rig_flipbook(rat.TARGET_NAME, rows, rat._render_frame, None,
                              ((x0+x1-1)/2, y1-1), rat.FRAME_SIZE, (), paint=False)
    book.pack()
    assert book.frame_count() == 38
    assert not book.baked_clips
    assert book.packed_texels() < 38*rat.FRAME_SIZE[0]*rat.FRAME_SIZE[1]
    _, attack = book.clips['attack_side']
    jaws = [d for frame in attack for d in frame if d.track == 'jaw']
    assert len({d.rotation for d in jaws}) > 3
    assert len({d.part for d in jaws}) < len(jaws)/2
