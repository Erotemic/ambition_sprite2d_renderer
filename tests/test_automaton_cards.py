"""The cellular displays are actual automaton states, not invented dots."""
from ambition_sprite2d_renderer.backgrounds.automaton import BLINKER, GLIDER
from ambition_sprite2d_renderer.backgrounds.automaton_cards import life_generations


def test_glider_translates_after_four_generations():
    frames = list(life_generations(GLIDER, 4))
    assert len(frames) == 5
    assert all(len(frame) == 5 for frame in frames)
    assert frames[4] == {(x + 1, y + 1) for x, y in frames[0]}


def test_blinker_period_and_still_life():
    frames = list(life_generations(BLINKER, 2))
    assert len(frames[1]) == 3 and frames[1] != frames[0]
    assert frames[2] == frames[0]
    block = list(life_generations(('11', '11'), 4))
    assert all(frame == block[0] for frame in block)
