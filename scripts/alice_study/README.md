# Alice study

Review only. The game does not use this.

- `alice.py` draws her from named measures: `Face`, `Hair`, `Body`, `Coat`, `Boots`. To change her, change a measure.
- `body3.py` is the current body: named landmarks for each view (`VIEWS`), and her `Shape` on them. `alice_head.py` draws the head in all three views from `Face` and `Hair`.
- `body.py` is the second body: one solid from named proportions, turned to the front, three-quarter and side views. Not used now.
- `poses.py` puts the first body (`alice.py`) on the skeleton of `alice_v2` (`rig/`, a copy of its three-quarter rig).
- `review.py` makes the review sheet. It also needs a picture of the current sprite, `now_big.png`.

`../alice_b_study/` is an older study with traced outlines. This one replaces it.
- `hands.py` draws her hands. `handgen` places the joints for a named shape (`HANDS`) and an angle.
- `face.py` has her eyes, brows and mouth, and `EXPRESSIONS`. The features are cut to her face (`alice_head.OnFace`).
- `poses3.py` poses her: a `Pose` by hand, or `clip(view, name, time)` from the animations of `alice_v2`.
- `film.py` films walk, run, jab and lunge. `widths.py` compares her widths with the reference sheets.

`farcheck.py OUT` draws each frame of seven moves and counts the pixels of the far hand that show on her coat.
The far arm is behind all of her, unless both hands hold the pole. A few pixels in the wind-up of `smash_forward` are the hand on the pole.

`moves.py OUT` holds her staff moves as key poses: the near hand drives the pole, the far hand guides it, and the feet stand on fixed places of the floor.
`gripscan.py` checks 121 moments of each move: both hands are on the pole and each standing foot is on the floor.

Layer order of every pose (`posed` in `body3.py`): the far arm is behind all of her, the near arm is in front of all of her. There are no exceptions.
`ordercheck.py` checks this on 25 moments of each move.

## All moves

`allmoves.py` holds the 26 fighting moves. `HIT` is the part of each move in which the game's hit is active; the tip lands in it.
`catalog.py OUT` draws the 122 clips of the old rig on the new body. The clips that are not in `allmoves.py` keep the old joint angles.
`ordercheck_all.py` and `gripscan_all.py` check the 26 moves.
The next step is the published target `alice_v3`: parts, effects, hit shapes and portraits.
