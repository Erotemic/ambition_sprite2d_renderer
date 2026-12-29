"""The game draws a loop between its frames. Each part of a body must then move with the rest, also when it gets a new picture."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.targets.characters import alice_v3, bob_v2, fia_v4, galwah_v2

CAST = {"alice_v3": lambda out: alice_v3.render(out, rows=("idle", "smash_forward")), "bob_v2": lambda out: bob_v2.render(out, rows=("idle", "run")),
        "fia_v4": lambda out: fia_v4.actor("fia_v4").render(out, ("idle", "run")), "galwah_v2": lambda out: galwah_v2.actor().render(out, ("idle", "run"))}


@pytest.mark.parametrize("name", CAST)
def test_no_part_of_a_body_stays_behind(name, tmp_path):
    CAST[name](tmp_path)
    book = PartFlipbook.from_published(tmp_path / f"{name}_parts.ron"); seen = 0
    body = {t for t in book.pose_tracks}
    assert body
    for row in ("smash_forward", "run"):
        if row not in book.clips:
            continue
        book.tweens[row] = "linear"; frames = book.clips[row][1]
        for i, now in enumerate(frames):
            after = {d.track: d for d in frames[(i + 1) % len(frames)]}; half = {d.track: d for d in tween_draws(book, row, i, .5)}
            for d in now:
                to = after.get(d.track)
                if d.track not in body or to is None or any(a * b <= 0 for a, b in zip(d.scale, to.scale)):
                    continue
                middle = [(a + b) / 2 for a, b in zip(d.at, to.at)]; seen += d.part != to.part
                assert math.dist(half[d.track].at, middle) < .01, (row, i, d.track)
    assert seen, "no part changed its picture: the test sees nothing"
